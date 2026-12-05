"""BLS Public Data API v2 ingestion for CES, JOLTS and the unemployment rate.

The API accepts up to 25 series and a 10-year window per request without a
key.  Requests are chunked accordingly.  Series metadata lives in
``dbt_project/seeds/bls_series.csv`` so the same list drives ingestion, dbt
dimensions and tests.
"""

from __future__ import annotations

from datetime import date

import pandas as pd

from tech_jobs.config import get_settings, load_seed
from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze

LOG = get_logger(__name__)

API_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"


def _series_metadata() -> pd.DataFrame:
    rows = load_seed("bls_series.csv")
    frame = pd.DataFrame(rows)
    require(not frame.empty, "bls_series.csv is empty")
    return frame


def _fetch_window(client: HttpClient, series_ids: list[str], start: int, end: int) -> pd.DataFrame:
    payload: dict[str, object] = {
        "seriesid": series_ids,
        "startyear": str(start),
        "endyear": str(end),
    }
    if get_settings().bls_api_key:
        payload["registrationkey"] = get_settings().bls_api_key
    response = client.post_json(API_URL, payload)
    status = response.get("status")
    if status != "REQUEST_SUCCEEDED":
        raise RuntimeError(f"BLS API error: {status} {response.get('message')}")
    rows: list[dict[str, object]] = []
    for series in response.get("Results", {}).get("series", []):
        series_id = series["seriesID"]
        for obs in series.get("data", []):
            rows.append(
                {
                    "series_id": series_id,
                    "year": int(obs["year"]),
                    "period": obs["period"],
                    "period_name": obs.get("periodName"),
                    "value": pd.to_numeric(obs.get("value"), errors="coerce"),
                    "footnotes": "; ".join(
                        str(f.get("text", "")).strip()
                        for f in obs.get("footnotes", [])
                        if f.get("text")
                    ),
                }
            )
    return pd.DataFrame(rows)


def fetch_series(force: bool = False) -> pd.DataFrame:
    del force  # API pulls are always live; raw JSON is persisted for audit.
    meta = _series_metadata()
    ids = meta["series_id"].tolist()
    client = HttpClient()
    frames: list[pd.DataFrame] = []
    # Without a key the API allows a 10-year span per request.
    windows = [(2015, 2024), (2025, date.today().year)]
    for start, end in windows:
        if start > end:
            continue
        frame = _fetch_window(client, ids, start, end)
        if not frame.empty:
            frames.append(frame)
        LOG.info("Fetched BLS window %s-%s rows=%s", start, end, len(frame))
    require(bool(frames), "BLS API returned no observations")
    out = pd.concat(frames, ignore_index=True).drop_duplicates(["series_id", "year", "period"])
    out["series_id"] = out["series_id"].astype(str)
    out["period"] = out["period"].astype(str)
    out["period_month"] = (
        out["period"].str.extract(r"M(\d{2})", expand=False).astype("Int64")
    )
    out["period_date"] = pd.to_datetime(
        dict(year=out["year"], month=out["period_month"], day=1), errors="coerce"
    )
    out = out.merge(
        meta[["series_id", "series_title", "measure", "unit", "industry_code",
              "industry_name", "seasonal_adjustment", "source_dataset"]],
        on="series_id",
        how="left",
    )
    require(out["series_title"].notna().all(), "BLS returned an unknown series id")
    return out.sort_values(["source_dataset", "series_id", "period_date"]).reset_index(drop=True)


def run(force: bool = False) -> list[WriteResult]:
    with source_run("bls_ces", ["timeseries"]) as rec:
        meta = _series_metadata()
        frame = fetch_series(force=force)
        ces = frame[frame["source_dataset"].eq("CES")].copy()
        require(len(ces) > 0, "No CES observations returned")
        result = write_bronze(
            ces,
            "bls_ces",
            "timeseries",
            source_url=API_URL,
            key_cols=["series_id", "year", "period"],
        )
        rec.add_rows(result.rows)
        return [result]


def run_jolts(force: bool = False) -> list[WriteResult]:
    with source_run("bls_jolts", ["timeseries"]) as rec:
        frame = fetch_series(force=force)
        jolts = frame[frame["source_dataset"].isin(["JOLTS", "CPS"])].copy()
        require(len(jolts) > 0, "No JOLTS/CPS observations returned")
        result = write_bronze(
            jolts,
            "bls_jolts",
            "timeseries",
            source_url=API_URL,
            key_cols=["series_id", "year", "period"],
        )
        rec.add_rows(result.rows)
        return [result]


if __name__ == "__main__":  # pragma: no cover
    run()
    run_jolts()
