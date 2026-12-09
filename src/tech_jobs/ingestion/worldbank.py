"""World Bank Open Data macro indicators for the six comparison countries.

Used for context and for currency/PPP-aware salary comparison.  Values are
official harmonised indicators; missing years are preserved as null rather
than imputed.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze

LOG = get_logger(__name__)
BASE = "https://api.worldbank.org/v2"
COUNTRIES = "US;MX;CA;GB;DE;IN"
START, END = 2010, 2025

INDICATORS = {
    "NY.GDP.PCAP.CD": "GDP per capita (current US$)",
    "NY.GDP.MKTP.PP.CD": "GDP, PPP (current international $)",
    "SL.UEM.TOTL.ZS": "Unemployment, total (% of labour force)",
    "SL.TLF.CACT.ZS": "Labour force participation rate (%)",
    "IT.NET.USER.ZS": "Individuals using the Internet (% of population)",
    "GB.XPD.RSDV.GD.ZS": "Research and development expenditure (% of GDP)",
    "SE.TER.ENRR": "School enrolment, tertiary (% gross)",
    "PA.NUS.FCRF": "Official exchange rate (LCU per US$)",
    "PA.NUS.PPP": "PPP conversion factor, GDP (LCU per international $)",
    "SP.POP.TOTL": "Population, total",
    "NE.GDI.TOTL.ZS": "Gross capital formation (% of GDP)",
    "NV.IND.TOTL.ZS": "Industry value added (% of GDP)",
    # Human capital and technology capacity (added for the country comparison).
    "IT.NET.BBND.P2": "Fixed broadband subscriptions (per 100 people)",
    "SE.XPD.TOTL.GD.ZS": "Government expenditure on education, total (% of GDP)",
    "SP.POP.1564.TO": "Population ages 15-64, total",
    "SL.EMP.TOTL.SP.ZS": "Employment to population ratio, 15+, total (%)",
    "TX.VAL.TECH.MF.ZS": "High-technology exports (% of manufactured exports)",
    "SP.POP.SCIE.RD.P6": "Researchers in R&D (per million people)",
    "IP.PAT.RESD": "Patent applications, residents",
    "IT.CEL.SETS.P2": "Mobile cellular subscriptions (per 100 people)",
}


def _fetch_indicator(client: HttpClient, code: str) -> pd.DataFrame:
    payload = client.get_json(
        f"{BASE}/country/{COUNTRIES}/indicator/{code}",
        params={"format": "json", "per_page": 2000, "date": f"{START}:{END}"},
        min_interval=0.1,
    )
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        raise RuntimeError(f"World Bank returned no data for {code}")
    rows: list[dict[str, Any]] = []
    for item in payload[1]:
        rows.append(
            {
                "country_code": item["countryiso3code"],
                "country_name": item["country"]["value"],
                "indicator_code": code,
                "indicator_name": item["indicator"]["value"],
                "year": int(item["date"]),
                "value": item["value"],
            }
        )
    return pd.DataFrame(rows)


def run(force: bool = False) -> list[WriteResult]:
    del force
    with source_run("worldbank", ["indicators", "country_metadata"]) as rec:
        client = HttpClient()
        frames = []
        for code in INDICATORS:
            try:
                frame = _fetch_indicator(client, code)
                frames.append(frame)
                LOG.info("World Bank %s rows=%s", code, len(frame))
            except Exception as exc:
                LOG.warning("World Bank indicator %s failed: %s", code, exc)
        require(bool(frames), "World Bank returned no indicators")
        data = pd.concat(frames, ignore_index=True)
        data["year"] = pd.to_numeric(data["year"], errors="coerce").astype("Int64")
        data["value"] = pd.to_numeric(data["value"], errors="coerce")
        data = data.drop_duplicates(["country_code", "indicator_code", "year"])

        metadata = client.get_json(
            f"{BASE}/country/{COUNTRIES}",
            params={"format": "json", "per_page": 100},
        )
        country_rows = []
        if isinstance(metadata, list) and len(metadata) > 1:
            for item in metadata[1]:
                country_rows.append(
                    {
                        "country_code": item.get("id"),
                        "country_name": item.get("name"),
                        "region": (item.get("region") or {}).get("value"),
                        "income_level": (item.get("incomeLevel") or {}).get("value"),
                        "lending_type": (item.get("lendingType") or {}).get("value"),
                        "capital_city": item.get("capitalCity"),
                        "longitude": item.get("longitude"),
                        "latitude": item.get("latitude"),
                    }
                )
        countries = pd.DataFrame(country_rows)

        writes = [
            write_bronze(data, "worldbank", "indicators",
                         source_url=f"{BASE}/country/{COUNTRIES}/indicator",
                         key_cols=["country_code", "indicator_code", "year"]),
        ]
        if not countries.empty:
            writes.append(
                write_bronze(countries, "worldbank", "country_metadata",
                             source_url=f"{BASE}/country/{COUNTRIES}",
                             key_cols=["country_code"])
            )
        rec.add_rows(sum(w.rows for w in writes))
        return writes


if __name__ == "__main__":  # pragma: no cover
    run()
