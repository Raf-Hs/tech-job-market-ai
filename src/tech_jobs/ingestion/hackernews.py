"""Hacker News "Ask HN: Who is hiring?" ingestion through the Algolia API.

Monthly threads are discovered with the public search endpoint, then
top-level comments are pulled per story.  Each comment is treated as one
posting observation.  The resulting 2019-present series is the project's
consistent long-run demand signal; it is self-selected and not
representative of the whole labour market.
"""

from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from tech_jobs.config import get_settings
from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze
from tech_jobs.text import (
    classify_role_traced,
    extract_skills,
    normalize_country,
    parse_salary,
    strip_html,
)

LOG = get_logger(__name__)
SEARCH = "https://hn.algolia.com/api/v1/search"
SEARCH_BY_DATE = "https://hn.algolia.com/api/v1/search_by_date"
THREAD_RE = re.compile(r"^Ask HN:\s*Who is hiring\?", re.IGNORECASE)
MONTH_RE = re.compile(r"\(([A-Za-z]+)\s+(\d{4})\)")

MONTHS = {m.lower(): i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], start=1)}


def _thread_period(title: str, created_at_i: int) -> tuple[int, int]:
    match = MONTH_RE.search(title or "")
    if match and match.group(1).lower() in MONTHS:
        return int(match.group(2)), MONTHS[match.group(1).lower()]
    dt = datetime.fromtimestamp(created_at_i, tz=timezone.utc)
    return dt.year, dt.month


def _discover_threads(client: HttpClient, start_year: int, max_per_year: int) -> pd.DataFrame:
    hits: list[dict[str, Any]] = []
    page = 0
    while page < 20:
        payload = client.get_json(
            SEARCH_BY_DATE,
            params={
                "query": "Ask HN: Who is hiring?",
                "tags": "story",
                "hitsPerPage": 1000,
                "page": page,
            },
            min_interval=0.15,
        )
        page_hits = payload.get("hits", [])
        if not page_hits:
            break
        hits.extend(page_hits)
        oldest = min(int(h.get("created_at_i", 0)) for h in page_hits)
        if datetime.fromtimestamp(oldest, tz=timezone.utc).year < start_year:
            break
        if page >= int(payload.get("nbPages", 1)) - 1:
            break
        page += 1

    rows = []
    for hit in hits:
        title = hit.get("title") or ""
        if not THREAD_RE.search(title):
            continue
        created = int(hit.get("created_at_i") or 0)
        year, month = _thread_period(title, created)
        if year < start_year:
            continue
        rows.append(
            {
                "thread_id": str(hit.get("objectID")),
                "thread_title": title,
                "thread_year": year,
                "thread_month": month,
                "thread_period": f"{year}-{month:02d}",
                "created_at": pd.to_datetime(created, unit="s", utc=True),
                "num_comments": int(hit.get("num_comments") or 0),
                "url": f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
            }
        )
    frame = pd.DataFrame(rows)
    if frame.empty:
        raise RuntimeError("No HN hiring threads discovered")
    # One official thread per month: keep the one with most comments.
    frame = (
        frame.sort_values(["thread_period", "num_comments"], ascending=[True, False])
        .drop_duplicates("thread_period")
        .sort_values("thread_period")
    )
    counts = frame.groupby("thread_year").size()
    keep = []
    for year, group in frame.groupby("thread_year"):
        keep.append(group.tail(max_per_year) if counts[year] > max_per_year else group)
    frame = pd.concat(keep).sort_values("thread_period").reset_index(drop=True)
    LOG.info("Discovered %s HN hiring threads from %s to %s",
             len(frame), frame["thread_period"].min(), frame["thread_period"].max())
    return frame


def _fetch_comments(client: HttpClient, thread: dict[str, Any], sleep: float) -> list[dict[str, Any]]:
    thread_id = thread["thread_id"]
    out: list[dict[str, Any]] = []
    page = 0
    while True:
        payload = client.get_json(
            SEARCH,
            params={
                "tags": f"comment,story_{thread_id}",
                "hitsPerPage": 1000,
                "page": page,
                "attributesToRetrieve": "objectID,comment_text,author,created_at,created_at_i,parent_id,story_id",
            },
            min_interval=sleep,
        )
        hits = payload.get("hits", [])
        if not hits:
            break
        for hit in hits:
            # Top-level comments only; replies are usually discussions.
            if str(hit.get("parent_id")) != str(thread_id):
                continue
            text = strip_html(hit.get("comment_text") or "")
            if len(text) < 20:
                continue
            out.append(
                {
                    "comment_id": str(hit.get("objectID")),
                    "thread_id": thread_id,
                    "thread_period": thread["thread_period"],
                    "thread_title": thread["thread_title"],
                    "author": hit.get("author"),
                    "created_at": pd.to_datetime(int(hit.get("created_at_i") or 0), unit="s", utc=True),
                    "text": text,
                    "url": f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                }
            )
        if page >= int(payload.get("nbPages", 1)) - 1:
            break
        page += 1
    return out


def _parse_header(text: str) -> tuple[str, str, str]:
    first = text.splitlines()[0] if text else ""
    parts = [p.strip() for p in first.split("|")]
    company = parts[0] if parts else ""
    title = parts[1] if len(parts) > 1 and parts[1] else first
    location = ""
    for part in parts[1:]:
        low = part.lower()
        if any(tok in low for tok in ["remote", "onsite", "on-site", "hybrid", "usa", "europe", "city", "nyc", "sf", "london", "berlin", "mexico", "canada", "india"]):
            location = part
            break
    if not location and len(parts) > 2:
        location = parts[2]
    return company[:200], title[:300], location[:300]


def normalize(comments: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    for _, c in comments.iterrows():
        text = c["text"]
        company, title, location = _parse_header(text)
        role_id, priority, pattern = classify_role_traced(f"{title} {text[:300]}")
        parsed = parse_salary(text, default_currency="USD")
        rows.append(
            {
                "posting_id": f"hackernews:{c['comment_id']}",
                "source": "hackernews",
                "comment_id": c["comment_id"],
                "thread_id": c["thread_id"],
                "thread_period": c["thread_period"],
                "title": title,
                "company": company,
                "location_raw": location,
                "country_code": normalize_country(location or text[:500]),
                "role_id": role_id,
                "is_tech": role_id not in {"non_tech", "data_entry"},
                "role_match_priority": priority,
                "role_match_pattern": pattern,
                "is_remote": "remote" in text[:800].lower(),
                "posted_at": c["created_at"],
                "posted_date": c["created_at"].date().isoformat(),
                "url": c["url"],
                "description_text": text[:40000],
                "description_chars": len(text),
                "salary_raw": parsed.raw_text if parsed else None,
                "salary_currency": parsed.currency if parsed else None,
                "salary_period": parsed.period if parsed else None,
                "salary_period_assumed": parsed.period_assumed if parsed else None,
                "salary_min": parsed.min_value if parsed else None,
                "salary_max": parsed.max_value if parsed else None,
                "annual_salary_min": parsed.annual_min if parsed else None,
                "annual_salary_max": parsed.annual_max if parsed else None,
                "salary_confidence": parsed.confidence if parsed else None,
                "skills": sorted(set(extract_skills(text[:12000]))),
            }
        )
    postings = pd.DataFrame(rows)
    skills = pd.DataFrame(
        [(r["posting_id"], s) for _, r in postings.iterrows() for s in r["skills"]],
        columns=["posting_id", "skill_id"],
    )
    postings = postings.drop(columns=["skills"])
    return postings, skills


def run(force: bool = False) -> list[WriteResult]:
    del force
    settings = get_settings()
    with source_run("hackernews_whoishiring", ["threads", "postings", "posting_skills"]) as rec:
        client = HttpClient()
        threads = _discover_threads(client, settings.hn_start_year, settings.hn_max_threads_per_year)
        all_comments: list[dict[str, Any]] = []
        for i, thread in enumerate(threads.to_dict("records"), start=1):
            comments = _fetch_comments(client, thread, settings.hn_request_sleep_seconds)
            all_comments.extend(comments)
            if i % 10 == 0:
                LOG.info("HN threads fetched %s/%s comments=%s", i, len(threads), len(all_comments))
        require(len(all_comments) >= 1000, f"HN comments too few: {len(all_comments)}")
        comments = pd.DataFrame(all_comments).drop_duplicates("comment_id")
        postings, skills = normalize(comments)
        postings = postings.drop_duplicates("posting_id")
        require(len(postings) >= 1000, f"HN postings too few: {len(postings)}")
        writes = [
            write_bronze(threads, "hackernews", "threads",
                         source_url=SEARCH, key_cols=["thread_id"]),
            write_bronze(postings, "hackernews", "postings",
                         source_url=SEARCH, key_cols=["posting_id"]),
            write_bronze(skills, "hackernews", "posting_skills",
                         source_url=SEARCH, key_cols=["posting_id", "skill_id"]),
        ]
        rec.add_rows(sum(w.rows for w in writes))
        return writes


if __name__ == "__main__":  # pragma: no cover
    run()
