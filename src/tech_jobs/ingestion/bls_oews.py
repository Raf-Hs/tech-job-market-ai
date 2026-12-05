"""BLS Occupational Employment and Wage Statistics (OEWS) bulk ingestion.

The public bulk file ``oe.data.1.AllData`` is a long, tab-separated series
file.  It is filtered to the national, cross-industry slice
(``OEUN`` + area ``0000000`` + industry ``000000``), reshaped to one row per
occupation and written as two bronze datasets:

* ``oews_national`` - tidy long form (occupation x datatype)
* ``oews_wide``     - analysis-ready one row per occupation

Occupation titles are joined from the BLS Employment Projections table
because the small metadata files on download.bls.gov are intermittently
blocked by BLS' bot protection.  The series layout and datatype mapping are
documented in ``docs/DATA_SOURCES.md``.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from tech_jobs.config import get_settings
from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import IngestionError, require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze

LOG = get_logger(__name__)

SOURCE_ID = "bls_oews"
BASE_URL = "https://download.bls.gov/pub/time.series/oe/"
ALL_DATA = "oe.data.1.AllData"

# BLS OEWS datatype codes. Source: BLS OEWS "Datatype" reference file.
DATATYPES: dict[str, str] = {
    "01": "employment",
    "02": "employment_rse",
    "03": "hourly_mean_wage",
    "04": "annual_mean_wage",
    "05": "wage_rse",
    "06": "hourly_p10_wage",
    "07": "hourly_p25_wage",
    "08": "hourly_median_wage",
    "09": "hourly_p75_wage",
    "10": "hourly_p90_wage",
    "11": "annual_p10_wage",
    "12": "annual_p25_wage",
    "13": "annual_median_wage",
    "14": "annual_p75_wage",
    "15": "annual_p90_wage",
    "16": "employment_per_1000_jobs",
    "17": "location_quotient",
}

WIDE_COLUMNS = {
    "employment": "employment",
    "employment_rse": "employment_rse",
    "hourly_mean_wage": "hourly_mean_wage",
    "annual_mean_wage": "annual_mean_wage",
    "annual_median_wage": "annual_median_wage",
    "hourly_median_wage": "hourly_median_wage",
    "annual_p10_wage": "annual_p10_wage",
    "annual_p25_wage": "annual_p25_wage",
    "annual_p75_wage": "annual_p75_wage",
    "annual_p90_wage": "annual_p90_wage",
    "employment_per_1000_jobs": "employment_per_1000_jobs",
    "location_quotient": "location_quotient",
}


def _occupation_level(code: str) -> str:
    if code == "000000":
        return "total"
    if code.endswith("0000"):
        return "major"
    if code.endswith("000"):
        return "minor"
    return "detailed"


def _download(force: bool = False) -> Path:
    settings = get_settings()
    dest = settings.raw_dir / "bls_oews" / ALL_DATA
    client = HttpClient()
    result = client.download(
        BASE_URL + ALL_DATA,
        dest,
        force=force,
        max_age_hours=48.0,
        min_interval=1.0,
    )
    require(result.path.exists() and result.bytes > 1_000_000, "OEWS bulk file is implausibly small")
    return result.path


def _titles_from_projections() -> pd.DataFrame:
    """Reuse the projections HTML when available; fall back to empty titles."""
    settings = get_settings()
    path = settings.raw_dir / "bls_projections" / "occupationProj.html"
    if not path.exists():
        return pd.DataFrame(columns=["occupation_code", "occupation_title"])
    try:
        from tech_jobs.ingestion.bls_projections import parse_projections_html

        proj = parse_projections_html(path)
        out = proj[["occupation_code", "occupation_title"]].drop_duplicates("occupation_code")
        out["occupation_code"] = out["occupation_code"].str.replace("-", "", regex=False)
        return out
    except Exception as exc:  # titles are an enrichment, not a hard dependency
        LOG.warning("Could not read occupation titles from projections HTML: %s", exc)
        return pd.DataFrame(columns=["occupation_code", "occupation_title"])


def parse_oews(path: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    LOG.info("Reading OEWS bulk file %s", path)
    raw = pd.read_csv(
        path,
        sep="\t",
        names=["series_id", "year", "period", "value", "footnote_codes"],
        dtype=str,
        engine="c",
        na_filter=False,
    )
    raw["series_id"] = raw["series_id"].str.strip()
    # National cross-industry slice: OEUN + area 0000000 + industry 000000.
    national = raw[
        raw["series_id"].str[4:11].eq("0000000")
        & raw["series_id"].str[11:17].eq("000000")
    ].copy()
    national["occupation_code"] = national["series_id"].str[17:23]
    national["datatype_code"] = national["series_id"].str[23:25]
    national["value"] = pd.to_numeric(national["value"], errors="coerce")
    national["year"] = pd.to_numeric(national["year"], errors="coerce").astype("Int64")
    national["datatype_name"] = national["datatype_code"].map(DATATYPES)
    national = national.loc[:, [
        "series_id", "year", "period", "occupation_code", "datatype_code",
        "datatype_name", "value", "footnote_codes",
    ]]
    national["occupation_level"] = national["occupation_code"].map(_occupation_level)

    titles = _titles_from_projections()
    occupations = (
        national[["occupation_code", "occupation_level"]]
        .drop_duplicates()
        .merge(titles, on="occupation_code", how="left")
    )
    occupations["occupation_title"] = occupations["occupation_title"].fillna(
        occupations["occupation_code"]
    )
    national = national.merge(
        occupations[["occupation_code", "occupation_title"]],
        on="occupation_code",
        how="left",
    )

    # Validate the layout before reshaping.
    require(len(national) >= 10_000, f"OEWS national slice too small: {len(national)} rows")
    require(national["datatype_name"].notna().all(), "Unknown OEWS datatype code encountered")

    wide = (
        national[national["datatype_name"].isin(WIDE_COLUMNS)]
        .pivot_table(
            index=["occupation_code", "occupation_title", "occupation_level", "year"],
            columns="datatype_name",
            values="value",
            aggfunc="first",
        )
        .reset_index()
    )
    wide.columns.name = None
    for col in WIDE_COLUMNS.values():
        if col not in wide.columns:
            wide[col] = pd.NA
    wide = wide.rename(columns={"occupation_code": "soc_code"})
    wide["soc_code_dashed"] = wide["soc_code"].str[:2] + "-" + wide["soc_code"].str[2:]
    wide["is_tech_soc"] = wide["soc_code"].str.startswith(
        ("15", "11-3021", "113021", "43-9021", "439021")
    )
    wide = wide.sort_values(["occupation_level", "employment"], ascending=[True, False])

    return national, wide, occupations.sort_values("occupation_code")


def run(force: bool = False) -> list[WriteResult]:
    source_url = BASE_URL + ALL_DATA
    with source_run(SOURCE_ID, ["oews_national", "oews_wide", "occupations"]) as rec:
        path = _download(force=force)
        national, wide, occupations = parse_oews(path)
        results = [
            write_bronze(
                national,
                SOURCE_ID,
                "oews_national",
                source_url=source_url,
                key_cols=["series_id", "year"],
            ),
            write_bronze(
                wide,
                SOURCE_ID,
                "oews_wide",
                source_url=source_url,
                key_cols=["soc_code", "year"],
            ),
            write_bronze(
                occupations,
                SOURCE_ID,
                "occupations",
                source_url=source_url,
                key_cols=["occupation_code"],
            ),
        ]
        rec.add_rows(sum(r.rows for r in results))
        return results


if __name__ == "__main__":  # pragma: no cover
    run()
