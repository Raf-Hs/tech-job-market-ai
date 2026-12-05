"""ILOSTAT employment-by-occupation data via the public R-plumber API.

Only one-digit ISCO-08 groups are available for several countries (including
Mexico), so this source provides structural context and is explicitly not
used to estimate detailed technology roles.
"""

from __future__ import annotations

from io import StringIO

import pandas as pd

from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze

LOG = get_logger(__name__)
API = "https://rplumber.ilo.org/data/indicator/"
INDICATOR = "EMP_TEMP_SEX_OCU_NB_A"
COUNTRIES = ["USA", "MEX", "CAN", "GBR", "DEU", "IND"]
START, END = 2010, 2025


def run(force: bool = False) -> list[WriteResult]:
    del force
    with source_run("ilostat", ["employment_by_occupation"]) as rec:
        client = HttpClient()
        frames = []
        for country in COUNTRIES:
            text = client.get_text(
                API,
                params={
                    "id": INDICATOR,
                    "ref_area": country,
                    "timefrom": START,
                    "timeto": END,
                    "format": ".csv",
                },
                min_interval=0.3,
            )
            if not text.strip():
                LOG.warning("ILOSTAT returned empty response for %s", country)
                continue
            frame = pd.read_csv(StringIO(text.lstrip("\ufeff")))
            if frame.empty:
                continue
            # Total sex only; occupation classification is retained.
            if "sex" in frame.columns:
                frame = frame[frame["sex"].eq("SEX_T")]
            frames.append(frame)
            LOG.info("ILOSTAT %s rows=%s", country, len(frame))
        require(bool(frames), "ILOSTAT returned no usable data")
        data = pd.concat(frames, ignore_index=True).drop_duplicates()
        data = data.rename(
            columns={
                "ref_area": "country_iso3",
                "classif1": "occupation_group",
                "time": "year",
                "obs_value": "employment_thousands",
                "obs_status": "observation_status",
            }
        )
        data["year"] = pd.to_numeric(data["year"], errors="coerce").astype("Int64")
        data["employment_thousands"] = pd.to_numeric(data["employment_thousands"], errors="coerce")
        data["indicator_id"] = INDICATOR
        write = write_bronze(
            data,
            "ilostat",
            "employment_by_occupation",
            source_url=API + "?id=" + INDICATOR,
            key_cols=["country_iso3", "occupation_group", "sex", "year"],
        )
        rec.add_rows(write.rows)
        return [write]


if __name__ == "__main__":  # pragma: no cover
    run()
