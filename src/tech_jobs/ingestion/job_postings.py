"""Current job-posting ingestion from public, keyless APIs.

Three complementary boards are ingested:

* Remotive  - remote, global, startup/scale-up skew
* Arbeitnow - Germany/Europe-heavy
* Remote OK - remote, technology-heavy recent window

A shared normaliser applies the taxonomy seeds so postings are directly
comparable.  Descriptions are retained locally for skill extraction but the
repository never commits them; only aggregates are published.
"""

from __future__ import annotations

import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Iterable

import pandas as pd

from tech_jobs.config import get_settings
from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import IngestionError, require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze
from tech_jobs.text import (
    classify_role_traced,
    dedupe_text,
    extract_skills,
    is_remote,
    normalize_country,
    parse_salary,
    strip_html,
)

LOG = get_logger(__name__)
MAX_DESCRIPTION = 40_000


def _utc_date(value: Any) -> pd.Timestamp | None:
    if value in (None, "", 0):
        return None
    if isinstance(value, (int, float)):
        return pd.to_datetime(value, unit="s", utc=True, errors="coerce")
    return pd.to_datetime(value, utc=True, errors="coerce")


def _salary_from_text(text: str, default_currency: str) -> dict[str, Any]:
    parsed = parse_salary(text, default_currency=default_currency)
    if not parsed:
        return {
            "salary_raw": text[:200] if text else None,
            "salary_currency": None,
            "salary_period": None,
            "salary_period_assumed": None,
            "salary_min": None,
            "salary_max": None,
            "annual_salary_min": None,
            "annual_salary_max": None,
            "salary_confidence": None,
        }
    return {
        "salary_raw": parsed.raw_text,
        "salary_currency": parsed.currency,
        "salary_period": parsed.period,
        "salary_period_assumed": parsed.assumed if hasattr(parsed, "assumed") else parsed.period_assumed,
        "salary_min": parsed.min_value,
        "salary_max": parsed.max_value,
        "annual_salary_min": parsed.annual_min,
        "annual_salary_max": parsed.annual_max,
        "salary_confidence": parsed.confidence,
    }


def _normalise(
    *,
    source: str,
    posting_id: str,
    title: str,
    company: str,
    location: str,
    description: str,
    tags: Iterable[str] | str | None,
    url: str,
    posted: Any,
    category: str | None,
    job_type: str | None,
    default_currency: str,
    salary_text: str = "",
) -> dict[str, Any]:
    title = strip_html(str(title or ""), preserve_newlines=False)
    company = strip_html(str(company or ""), preserve_newlines=False)
    description = strip_html(str(description or ""))
    tag_list = tags if isinstance(tags, list) else re.split(r"[,;|]", str(tags or ""))
    tag_text = ", ".join(str(t).strip() for t in tag_list if str(t).strip())
    role_id, priority, matched = classify_role_traced(title)
    country = normalize_country(location)
    parsed = _salary_from_text(salary_text or description, default_currency)
    skills = sorted(set(extract_skills(" ".join([title, tag_text, description[:8000]]))))
    return {
        "posting_id": f"{source}:{posting_id}",
        "source": source,
        "title": title,
        "title_normalized": re.sub(r"\s+", " ", title).strip().lower(),
        "company": company,
        "location_raw": str(location or ""),
        "country_code": country,
        "role_id": role_id,
        "is_tech": role_id not in {"non_tech", "data_entry"},
        "role_match_priority": priority,
        "role_match_pattern": matched,
        "is_remote": is_remote(location, title),
        "posted_at": _utc_date(posted),
        "posted_date": (_utc_date(posted).date().isoformat() if _utc_date(posted) is not None else None),
        "url": url,
        "category": category,
        "job_type": job_type,
        "tags": tag_text,
        "description_text": description[:MAX_DESCRIPTION],
        "description_chars": len(description),
        "skills": skills,
        **parsed,
    }


def _finish(frame: pd.DataFrame, skills_col: str = "skills") -> tuple[pd.DataFrame, pd.DataFrame]:
    if frame.empty:
        raise IngestionError("No postings normalised")
    frame = frame.drop_duplicates("posting_id").reset_index(drop=True)
    rows = []
    for _, row in frame.iterrows():
        for skill in row[skills_col]:
            rows.append({"posting_id": row["posting_id"], "skill_id": skill})
    skills = pd.DataFrame(rows, columns=["posting_id", "skill_id"])
    postings = frame.drop(columns=[skills_col])
    postings["posted_at"] = pd.to_datetime(postings["posted_at"], utc=True, errors="coerce")
    return postings, skills


def run_remotive(force: bool = False) -> list[WriteResult]:
    del force
    settings = get_settings()
    with source_run("remotive", ["postings", "posting_skills"]) as rec:
        client = HttpClient()
        raw = client.get_json(
            "https://remotive.com/api/remote-jobs",
            params={"limit": settings.remotive_limit},
        )
        jobs = raw.get("jobs", [])
        require(bool(jobs), "Remotive returned no jobs")
        client.save_raw_json(raw, settings.raw_dir / "remotive" / "jobs.json")
        rows = [
            _normalise(
                source="remotive",
                posting_id=str(job.get("id")),
                title=job.get("title"),
                company=job.get("company_name"),
                location=job.get("candidate_required_location"),
                description=job.get("description"),
                tags=job.get("tags"),
                url=job.get("url"),
                posted=job.get("publication_date"),
                category=job.get("category"),
                job_type=job.get("job_type"),
                default_currency="USD",
                salary_text=job.get("salary"),
            )
            for job in jobs
        ]
        postings, skills = _finish(pd.DataFrame(rows))
        writes = [
            write_bronze(postings, "remotive", "postings",
                         source_url="https://remotive.com/api/remote-jobs",
                         key_cols=["posting_id"]),
            write_bronze(skills, "remotive", "posting_skills",
                         source_url="https://remotive.com/api/remote-jobs",
                         key_cols=["posting_id", "skill_id"]),
        ]
        rec.add_rows(sum(w.rows for w in writes))
        return writes


def run_arbeitnow(force: bool = False) -> list[WriteResult]:
    del force
    settings = get_settings()
    with source_run("arbeitnow", ["postings", "posting_skills"]) as rec:
        client = HttpClient()
        rows: list[dict[str, Any]] = []
        raw_pages: list[dict[str, Any]] = []
        for page in range(1, settings.arbeitnow_pages + 1):
            payload = client.get_json(
                "https://www.arbeitnow.com/api/job-board-api", params={"page": page}
            )
            raw_pages.append(payload)
            data = payload.get("data", [])
            if not data:
                break
            for job in data:
                rows.append(
                    _normalise(
                        source="arbeitnow",
                        posting_id=str(job.get("slug")),
                        title=job.get("title"),
                        company=job.get("company_name"),
                        location=job.get("location"),
                        description=job.get("description"),
                        tags=job.get("tags"),
                        url=job.get("url"),
                        posted=job.get("created_at"),
                        category=", ".join(job.get("job_types", []) or []),
                        job_type=", ".join(job.get("job_types", []) or []),
                        default_currency="EUR",
                    )
                )
            if len(data) < 100:
                break
            time.sleep(0.2)
        require(len(rows) >= 100, f"Arbeitnow returned only {len(rows)} postings")
        client.save_raw_json({"pages": raw_pages}, settings.raw_dir / "arbeitnow" / "jobs.json")
        postings, skills = _finish(pd.DataFrame(rows))
        writes = [
            write_bronze(postings, "arbeitnow", "postings",
                         source_url="https://www.arbeitnow.com/api/job-board-api",
                         key_cols=["posting_id"]),
            write_bronze(skills, "arbeitnow", "posting_skills",
                         source_url="https://www.arbeitnow.com/api/job-board-api",
                         key_cols=["posting_id", "skill_id"]),
        ]
        rec.add_rows(sum(w.rows for w in writes))
        return writes


def run_remoteok(force: bool = False) -> list[WriteResult]:
    del force
    settings = get_settings()
    with source_run("remoteok", ["postings", "posting_skills"]) as rec:
        client = HttpClient()
        raw = client.get_json("https://remoteok.com/api")
        require(isinstance(raw, list) and len(raw) > 1, "Remote OK returned no jobs")
        client.save_raw_json(raw, settings.raw_dir / "remoteok" / "jobs.json")
        rows = []
        for job in raw:
            if not isinstance(job, dict) or "id" not in job:
                continue  # first element is a legal notice
            salary_text = ""
            if job.get("salary_min") or job.get("salary_max"):
                salary_text = f"${job.get('salary_min') or 0} - ${job.get('salary_max') or 0} per year"
            rows.append(
                _normalise(
                    source="remoteok",
                    posting_id=str(job.get("id")),
                    title=job.get("position"),
                    company=job.get("company"),
                    location=job.get("location"),
                    description=job.get("description"),
                    tags=job.get("tags"),
                    url=job.get("url") or job.get("apply_url"),
                    posted=job.get("date") or job.get("epoch"),
                    category=", ".join(job.get("tags", []) or []),
                    job_type=None,
                    default_currency="USD",
                    salary_text=salary_text,
                )
            )
        require(len(rows) >= 20, f"Remote OK returned only {len(rows)} postings")
        postings, skills = _finish(pd.DataFrame(rows))
        writes = [
            write_bronze(postings, "remoteok", "postings",
                         source_url="https://remoteok.com/api",
                         key_cols=["posting_id"]),
            write_bronze(skills, "remoteok", "posting_skills",
                         source_url="https://remoteok.com/api",
                         key_cols=["posting_id", "skill_id"]),
        ]
        rec.add_rows(sum(w.rows for w in writes))
        return writes


def run_jobicy(force: bool = False) -> list[WriteResult]:
    del force
    settings = get_settings()
    with source_run("jobicy", ["postings", "posting_skills"]) as rec:
        client = HttpClient()
        raw = client.get_json(
            "https://jobicy.com/api/v2/remote-jobs",
            params={"count": settings.jobicy_count},
        )
        jobs = raw.get("jobs", [])
        require(len(jobs) >= 20, f"Jobicy returned only {len(jobs)} jobs")
        client.save_raw_json(raw, settings.raw_dir / "jobicy" / "jobs.json")
        rows = []
        for job in jobs:
            salary_text = ""
            if job.get("salaryMin") or job.get("salaryMax"):
                salary_text = (
                    f"{job.get('salaryCurrency') or 'USD'} "
                    f"{job.get('salaryMin') or 0} - {job.get('salaryMax') or 0} "
                    f"per {job.get('salaryPeriod') or 'year'}"
                )
            industries = job.get("jobIndustry") or []
            job_types = job.get("jobType") or []
            rows.append(
                _normalise(
                    source="jobicy",
                    posting_id=str(job.get("id")),
                    title=job.get("jobTitle"),
                    company=job.get("companyName"),
                    location=job.get("jobGeo"),
                    description=job.get("jobDescription"),
                    tags=list(industries) + list(job_types),
                    url=job.get("url"),
                    posted=job.get("pubDate"),
                    category=", ".join(str(i) for i in industries),
                    job_type=", ".join(str(t) for t in job_types),
                    default_currency="USD",
                    salary_text=salary_text,
                )
            )
        postings, skills = _finish(pd.DataFrame(rows))
        writes = [
            write_bronze(postings, "jobicy", "postings",
                         source_url="https://jobicy.com/api/v2/remote-jobs",
                         key_cols=["posting_id"]),
            write_bronze(skills, "jobicy", "posting_skills",
                         source_url="https://jobicy.com/api/v2/remote-jobs",
                         key_cols=["posting_id", "skill_id"]),
        ]
        rec.add_rows(sum(w.rows for w in writes))
        return writes


def run_himalayas(force: bool = False) -> list[WriteResult]:
    del force
    settings = get_settings()
    with source_run("himalayas", ["postings", "posting_skills"]) as rec:
        client = HttpClient()
        jobs: list[dict[str, Any]] = []
        pages: list[dict[str, Any]] = []
        cursor = None
        for _ in range(settings.himalayas_pages):
            params: dict[str, Any] = {"limit": settings.himalayas_limit}
            if cursor:
                params["cursor"] = cursor
            payload = client.get_json("https://himalayas.app/jobs/api", params=params)
            pages.append(payload)
            page_jobs = payload.get("jobs", [])
            jobs.extend(page_jobs)
            cursor = payload.get("nextCursor")
            if not page_jobs or not cursor:
                break
            time.sleep(0.2)
        require(len(jobs) >= 20, f"Himalayas returned only {len(jobs)} jobs")
        client.save_raw_json({"pages": pages}, settings.raw_dir / "himalayas" / "jobs.json")
        rows = []
        for job in jobs:
            salary_text = ""
            if job.get("minSalary") or job.get("maxSalary"):
                salary_text = (
                    f"{job.get('currency') or 'USD'} "
                    f"{job.get('minSalary') or 0} - {job.get('maxSalary') or 0} "
                    f"per {job.get('salaryPeriod') or 'year'}"
                )
            locations = job.get("locationRestrictions") or []
            categories = job.get("categories") or []
            rows.append(
                _normalise(
                    source="himalayas",
                    posting_id=str(job.get("guid")),
                    title=job.get("title"),
                    company=job.get("companyName"),
                    location=", ".join(str(location) for location in locations),
                    description=job.get("description") or job.get("excerpt"),
                    tags=categories,
                    url=job.get("applicationLink"),
                    posted=job.get("pubDate"),
                    category=", ".join(str(c) for c in categories),
                    job_type=job.get("employmentType"),
                    default_currency="USD",
                    salary_text=salary_text,
                )
            )
        postings, skills = _finish(pd.DataFrame(rows))
        writes = [
            write_bronze(postings, "himalayas", "postings",
                         source_url="https://himalayas.app/jobs/api",
                         key_cols=["posting_id"]),
            write_bronze(skills, "himalayas", "posting_skills",
                         source_url="https://himalayas.app/jobs/api",
                         key_cols=["posting_id", "skill_id"]),
        ]
        rec.add_rows(sum(w.rows for w in writes))
        return writes


if __name__ == "__main__":  # pragma: no cover
    run_remotive()
    run_arbeitnow()
    run_remoteok()
    run_jobicy()
    run_himalayas()
