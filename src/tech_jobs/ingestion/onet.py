"""O*NET 29.3 database ingestion.

The official text ZIP is version-pinned and checksum-verified.  Files are read
directly from the archive; only tabular files needed for task, skill and
automation analysis are written to bronze.  Ratings stay at their native
O*NET scale and are normalised later in dbt.
"""

from __future__ import annotations

import zipfile
from io import BytesIO
from pathlib import Path

import pandas as pd

from tech_jobs.config import get_settings
from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze

LOG = get_logger(__name__)

SOURCE_ID = "onet"
URL = "https://www.onetcenter.org/dl_files/database/db_29_3_text.zip"
EXPECTED_SHA256 = "457a5e33555151648c421bb998743c1bd73f5a6b4d2feac677fa38d38af62c73"
VERSION = "29.3"

# archive file -> (bronze dataset, key columns)
FILES: dict[str, tuple[str, list[str]]] = {
    "Occupation Data.txt": ("occupations", ["O*NET-SOC Code"]),
    "Task Statements.txt": ("tasks", ["O*NET-SOC Code", "Task ID"]),
    "Emerging Tasks.txt": ("emerging_tasks", ["O*NET-SOC Code", "Task"]),
    "Skills.txt": ("skills", ["O*NET-SOC Code", "Element ID", "Scale ID"]),
    "Work Activities.txt": ("work_activities", ["O*NET-SOC Code", "Element ID", "Scale ID"]),
    "Work Context.txt": ("work_context", ["O*NET-SOC Code", "Element ID", "Scale ID"]),
    "Technology Skills.txt": ("technology_skills", ["O*NET-SOC Code", "Example"]),
    "Alternate Titles.txt": ("alternate_titles", ["O*NET-SOC Code", "Alternate Title"]),
    "Tools Used.txt": ("tools_used", ["O*NET-SOC Code", "Example"]),
    "Job Zones.txt": ("job_zones", ["O*NET-SOC Code"]),
    "Abilities.txt": ("abilities", ["O*NET-SOC Code", "Element ID", "Scale ID"]),
    "Knowledge.txt": ("knowledge", ["O*NET-SOC Code", "Element ID", "Scale ID"]),
    "Interests.txt": ("interests", ["O*NET-SOC Code", "Element ID", "Scale ID"]),
}

NUMERIC_COLUMNS = {
    "Data Value", "N", "Standard Error", "Lower CI Bound", "Upper CI Bound",
    "Incumbents Responding", "Job Zone",
}


def _download(force: bool = False) -> Path:
    settings = get_settings()
    dest = settings.raw_dir / "onet" / "onet_db_29_3.zip"
    client = HttpClient()
    result = client.download(
        URL,
        dest,
        force=force,
        expected_sha256=EXPECTED_SHA256,
        max_age_hours=24 * 30,
    )
    return result.path


def _clean(frame: pd.DataFrame, dataset: str) -> pd.DataFrame:
    frame = frame.copy()
    frame.columns = [c.strip() for c in frame.columns]
    for col in frame.columns:
        if frame[col].dtype == object:
            frame[col] = frame[col].astype(str).str.strip().replace({"nan": None})
    for col in NUMERIC_COLUMNS.intersection(frame.columns):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    if "O*NET-SOC Code" in frame.columns:
        base = frame["O*NET-SOC Code"].str.split(".").str[0]
        frame["soc_code_dashed"] = base
        frame["soc_code"] = base.str.replace("-", "", regex=False)
    if dataset == "emerging_tasks":
        source = frame.get("Domain Source", pd.Series("", index=frame.index)).astype(str)
        frame["is_ai_or_sme_source"] = source.str.contains(
            r"AI|SME|Subject|Expert", case=False, regex=True, na=False
        )
        frame["is_new_task"] = frame.get("Category", "").astype(str).str.contains(
            "New", case=False, na=False
        )
    if dataset == "technology_skills":
        frame["hot_technology"] = frame["Hot Technology"].eq("Y")
        frame["in_demand"] = frame["In Demand"].eq("Y")
    frame["onet_version"] = VERSION
    return frame


def parse_zip(path: Path) -> dict[str, pd.DataFrame]:
    out: dict[str, pd.DataFrame] = {}
    with zipfile.ZipFile(path) as zf:
        names = {n.split("/")[-1]: n for n in zf.namelist()}
        for filename, (dataset, _) in FILES.items():
            if filename not in names:
                LOG.warning("O*NET archive missing %s", filename)
                continue
            with zf.open(names[filename]) as fh:
                frame = pd.read_csv(
                    BytesIO(fh.read()),
                    sep="\t",
                    dtype=str,
                    keep_default_na=False,
                    encoding="utf-8",
                )
            out[dataset] = _clean(frame, dataset)
            LOG.info("Parsed O*NET %s rows=%s", dataset, len(out[dataset]))
    require("occupations" in out and len(out["occupations"]) > 800, "O*NET occupations missing")
    return out


def run(force: bool = False) -> list[WriteResult]:
    datasets = [d for d, _ in FILES.values()]
    with source_run(SOURCE_ID, datasets) as rec:
        path = _download(force=force)
        frames = parse_zip(path)
        results: list[WriteResult] = []
        for dataset, frame in frames.items():
            key_cols = FILES[[k for k, v in FILES.items() if v[0] == dataset][0]][1]
            results.append(
                write_bronze(
                    frame,
                    SOURCE_ID,
                    dataset,
                    source_url=URL,
                    key_cols=[c for c in key_cols if c in frame.columns],
                )
            )
        rec.add_rows(sum(r.rows for r in results))
        return results


if __name__ == "__main__":  # pragma: no cover
    run()
