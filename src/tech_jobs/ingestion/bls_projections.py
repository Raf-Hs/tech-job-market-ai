"""BLS Employment Projections 2025-2035 HTML ingestion.

The projections application renders a single server-side table.  The page
markup is slightly malformed (links sit outside table cells), so the parser
normalises column labels and then selects rows whose occupation code looks
like ``NN-NNNN``.  Example job titles appended to the title cell are removed.
"""

from __future__ import annotations

from io import StringIO
from pathlib import Path

import pandas as pd

from tech_jobs.config import get_settings
from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze

LOG = get_logger(__name__)

SOURCE_ID = "bls_projections"
URL = "https://data.bls.gov/projections/occupationProj"

RENAMES = {
    "Occupation Title": "occupation_title",
    "Occupation Code": "occupation_code",
    "Employment 2025": "employment_2025",
    "Employment 2035": "employment_2035",
    "Employment Change, 2025-2035": "employment_change",
    "Employment Percent Change, 2025-2035": "employment_percent_change",
    "Occupational Openings, 2025-2035 Annual Average": "annual_openings",
    "Median Annual Wage 2025": "median_annual_wage_2025",
    "Typical Entry-Level Education": "entry_education",
    "Education Code": "education_code",
    "Work Experience in a Related Occupation": "related_work_experience",
    "Workex Code": "work_experience_code",
    "Typical on-the-job Training": "on_the_job_training",
    "trCode": "training_code",
}


def _download(force: bool = False) -> Path:
    settings = get_settings()
    dest = settings.raw_dir / "bls_projections" / "occupationProj.html"
    client = HttpClient()
    result = client.download(
        URL,
        dest,
        force=force,
        expected_sha256=None,
        min_interval=1.0,
    )
    require(result.bytes > 100_000, "Projections HTML is implausibly small")
    return result.path


def _flatten_columns(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    names = []
    for col in out.columns:
        if isinstance(col, tuple):
            # pandas repeats the top-level label for multi-index columns.
            label = next((str(x) for x in col if not str(x).startswith("Unnamed")), str(col[0]))
        else:
            label = str(col)
        names.append(label.split(" | ")[0].strip())
    out.columns = names
    return out


def _to_number(series: pd.Series) -> pd.Series:
    cleaned = (
        series.astype(str)
        .str.replace(r"[\$,]", "", regex=True)
        .str.replace("%", "", regex=False)
        .str.strip()
        .replace({"": None, "-": None, "nan": None, "N/A": None})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def parse_projections_html(path: Path) -> pd.DataFrame:
    html = path.read_text(encoding="utf-8", errors="replace")
    tables = pd.read_html(StringIO(html))
    require(bool(tables), "No tables found in projections HTML")
    frame = max(tables, key=len)
    frame = _flatten_columns(frame)

    code_col = "Occupation Code"
    require(code_col in frame.columns, f"Missing {code_col!r} column in projections table")
    mask = frame[code_col].astype(str).str.strip().str.match(r"^\d{2}-\d{4}$")
    frame = frame.loc[mask].copy()
    require(len(frame) >= 700, f"Projections table has only {len(frame)} occupation rows")

    frame = frame.rename(columns=RENAMES)
    title = frame["occupation_title"].astype(str)
    title = title.str.split(r"\s*Show/hide", regex=True).str[0]
    title = title.str.replace(r"\s+", " ", regex=True).str.strip()
    frame["occupation_title"] = title

    numeric = [
        "employment_2025",
        "employment_2035",
        "employment_change",
        "employment_percent_change",
        "annual_openings",
        "median_annual_wage_2025",
    ]
    for col in numeric:
        frame[col] = _to_number(frame[col])

    keep = ["occupation_code", "occupation_title", *numeric, "entry_education",
            "education_code", "related_work_experience", "work_experience_code",
            "on_the_job_training", "training_code"]
    frame = frame[[c for c in keep if c in frame.columns]].copy()
    frame["soc_code"] = frame["occupation_code"].str.replace("-", "", regex=False)
    frame["soc_major_group"] = frame["occupation_code"].str[:2]
    frame["projection_base_year"] = 2025
    frame["projection_end_year"] = 2035
    frame["is_tech_soc"] = frame["soc_major_group"].eq("15") | frame["soc_code"].eq("113021")
    frame = frame.drop_duplicates("occupation_code").sort_values("occupation_code")
    return frame.reset_index(drop=True)


def run(force: bool = False) -> list[WriteResult]:
    with source_run(SOURCE_ID, ["projections"]) as rec:
        path = _download(force=force)
        frame = parse_projections_html(path)
        results = [
            write_bronze(
                frame,
                SOURCE_ID,
                "projections",
                source_url=URL,
                key_cols=["occupation_code"],
            )
        ]
        rec.add_rows(sum(r.rows for r in results))
        return results


if __name__ == "__main__":  # pragma: no cover
    run()
