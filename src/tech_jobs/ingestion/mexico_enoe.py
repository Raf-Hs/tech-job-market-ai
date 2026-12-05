"""INEGI ENOE quarterly microdata ingestion (Mexico).

The open-data ZIP contains four person/household modules.  This adapter reads
the COE1 occupation module and the COE2 income module, joins them on the
official person keys, and publishes *aggregates only* by SINCO occupation and
state.  Raw microdata stays local and is never committed.

Income conversion: p6b2 is the reported amount for the p6b1 pay period.
Periods 1-4 (monthly, biweekly, weekly, daily) are converted to a monthly
figure.  Piece-rate and refused/unknown responses are excluded from income
statistics but retained in employment counts.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import zipfile
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd

from tech_jobs.config import get_settings
from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import IngestionError, require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze

LOG = get_logger(__name__)
SOURCE_ID = "inegi_enoe"
PERIOD = "2026Q2"
KEYS = ["cve_ent", "con", "upm", "d_sem", "n_pro_viv", "v_sel", "n_hog", "h_mud", "n_ent", "per", "n_ren"]

# Candidate download locations.  INEGI rotates microdata paths, so the adapter
# also accepts a manually cached ZIP (see docs/DATA_SOURCES.md) and the
# ENOE_ZIP_URL environment override.
CANDIDATES = [
    "https://www.inegi.org.mx/contenidos/programas/enoe/15ymas/microdatos/2026/2t/conjunto_de_datos_enoe_2026_2t.zip",
    "https://www.inegi.org.mx/contenidos/programas/enoe/15ymas/microdatos/2026/enoe_2026_2t.zip",
    "https://www.inegi.org.mx/contenidos/programas/enoe/15ymas/microdatos/enoe_2026_2t.zip",
]


def _find_cached() -> Path | None:
    settings = get_settings()
    candidates = [
        settings.raw_dir / "inegi_enoe" / "enoe_2026_2t.zip",
        settings.project_root / "data" / "_downloads" / "enoe_2026_2t.zip",
    ]
    for path in candidates:
        if path.exists() and zipfile.is_zipfile(path) and path.stat().st_size > 1_000_000:
            return path
    return None


def _download(force: bool = False) -> Path:
    settings = get_settings()
    dest = settings.raw_dir / "inegi_enoe" / "enoe_2026_2t.zip"
    dest.parent.mkdir(parents=True, exist_ok=True)
    cached = _find_cached()
    if cached and not force:
        if cached != dest:
            shutil.copy2(cached, dest)
        return dest
    urls = [os.environ["ENOE_ZIP_URL"]] if os.environ.get("ENOE_ZIP_URL") else []
    urls.extend(CANDIDATES)
    client = HttpClient()
    last: Exception | None = None
    for url in urls:
        try:
            client.download(url, dest, force=True, max_age_hours=None)
            if zipfile.is_zipfile(dest) and dest.stat().st_size > 1_000_000:
                return dest
        except Exception as exc:  # try the next candidate
            last = exc
            LOG.warning("ENOE download failed for %s: %s", url, exc)
    raise IngestionError(
        "ENOE ZIP unavailable. Download the latest quarterly open-data ZIP from "
        "https://en.www.inegi.org.mx/programas/enoe/15ymas/ and place it at "
        f"{dest} or set ENOE_ZIP_URL. Last error: {last}"
    )


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_module(zf: zipfile.ZipFile, module: str) -> pd.DataFrame:
    prefix = f"conjunto_de_datos_{module}_enoe_2026_2t/conjunto_de_datos/"
    name = next((n for n in zf.namelist() if n.startswith(prefix) and n.endswith(".csv")), None)
    if not name:
        raise IngestionError(f"ENOE ZIP missing {module} data CSV")
    if module == "coe1":
        usecols = KEYS + ["p3", "fac_tri", "eda", "cvegeo"]
    else:
        usecols = KEYS + ["p6b1", "p6b2", "p6c", "fac_tri"]
    with zf.open(name) as fh:
        frame = pd.read_csv(
            BytesIO(fh.read()),
            usecols=lambda c: c in usecols,
            dtype={k: str for k in KEYS},
            low_memory=False,
        )
    return frame


def _catalog(zf: zipfile.ZipFile, module: str, catalog: str) -> pd.DataFrame:
    name = next(
        (n for n in zf.namelist()
         if n.startswith(f"conjunto_de_datos_{module}_enoe_2026_2t/catalogos/")
         and n.endswith(f"/{catalog}.csv")),
        None,
    )
    if not name:
        return pd.DataFrame(columns=["CVE", "DESCRIP"])
    with zf.open(name) as fh:
        return pd.read_csv(BytesIO(fh.read()), encoding="latin-1", dtype=str)


def _period_multiplier(period: str) -> float | None:
    return {"1": 1.0, "2": 2.0, "3": 52.0 / 12.0, "4": 30.4}.get(str(period))


def _weighted_mean(values: np.ndarray, weights: np.ndarray) -> float | None:
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not mask.any():
        return None
    return float(np.average(values[mask], weights=weights[mask]))


def _weighted_quantile(values: np.ndarray, weights: np.ndarray, q: float) -> float | None:
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not mask.any():
        return None
    v = values[mask]
    w = weights[mask]
    order = np.argsort(v)
    v, w = v[order], w[order]
    cum = np.cumsum(w)
    cutoff = q * cum[-1]
    return float(v[np.searchsorted(cum, cutoff)])


def parse_enoe(zip_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    with zipfile.ZipFile(zip_path) as zf:
        coe1 = _read_module(zf, "coe1")
        coe2 = _read_module(zf, "coe2")
        p3_catalog = _catalog(zf, "coe1", "p3")
    require(len(coe1) > 100_000, f"ENOE COE1 too small: {len(coe1)}")
    require(len(coe2) > 50_000, f"ENOE COE2 too small: {len(coe2)}")

    for key in KEYS:
        if key not in coe2.columns:
            raise IngestionError(f"ENOE COE2 missing join key {key}")

    income = coe2[KEYS + ["p6b1", "p6b2", "p6c"]].copy()
    income["income_amount"] = pd.to_numeric(income["p6b2"], errors="coerce")
    income["income_multiplier"] = income["p6b1"].map(_period_multiplier)
    income["monthly_income_mxn"] = income["income_amount"] * income["income_multiplier"]
    # Convert to USD at the 2026 average official rate documented in dbt.  The
    # raw MXN figure is preserved so the conversion can be reproduced.
    income = income[KEYS + ["monthly_income_mxn", "p6c"]]

    person = coe1.merge(income, on=KEYS, how="left")
    person["p3"] = person["p3"].astype(str).str.zfill(4)
    person["fac_tri"] = pd.to_numeric(person["fac_tri"], errors="coerce")

    p3_catalog.columns = ["sinco_code", "sinco_title"]
    p3_catalog["sinco_code"] = p3_catalog["sinco_code"].str.zfill(4)
    titles = p3_catalog.drop_duplicates("sinco_code")

    def aggregate(frame: pd.DataFrame, group: list[str]) -> pd.DataFrame:
        rows = []
        for key, group_frame in frame.groupby(group, dropna=False):
            if not isinstance(key, tuple):
                key = (key,)
            values = group_frame["monthly_income_mxn"].to_numpy(dtype=float)
            weights = group_frame["fac_tri"].to_numpy(dtype=float)
            row = dict(zip(group, key, strict=True))
            row.update(
                {
                    "employed": float(np.nansum(weights)),
                    "income_observed": float(np.nansum(weights[np.isfinite(values)])),
                    "monthly_income_mean_mxn": _weighted_mean(values, weights),
                    "monthly_income_median_mxn": _weighted_quantile(values, weights, 0.50),
                    "monthly_income_p25_mxn": _weighted_quantile(values, weights, 0.25),
                    "monthly_income_p75_mxn": _weighted_quantile(values, weights, 0.75),
                    "sample_persons": int(len(group_frame)),
                }
            )
            rows.append(row)
        return pd.DataFrame(rows)

    occupation = aggregate(person, ["p3"]).rename(columns={"p3": "sinco_code"})
    occupation = occupation.merge(titles, on="sinco_code", how="left")
    occupation["sinco_title"] = occupation["sinco_title"].fillna(occupation["sinco_code"])
    total_employed = occupation["employed"].sum()
    occupation["employment_share"] = occupation["employed"] / total_employed if total_employed else None
    occupation["period"] = PERIOD
    occupation["source_sha256"] = _sha(zip_path)
    occupation = occupation.sort_values("employed", ascending=False)

    state = aggregate(person, ["cve_ent", "p3"]).rename(columns={"p3": "sinco_code"})
    state["period"] = PERIOD
    state = state.sort_values("employed", ascending=False)

    return occupation, state, titles


def run(force: bool = False) -> list[WriteResult]:
    with source_run(SOURCE_ID, ["occupation_summary", "state_summary", "occupation_catalog"]) as rec:
        path = _download(force=force)
        occupation, state, titles = parse_enoe(path)
        writes = [
            write_bronze(occupation, SOURCE_ID, "occupation_summary",
                         source_url="https://en.www.inegi.org.mx/programas/enoe/15ymas/",
                         key_cols=["sinco_code", "period"]),
            write_bronze(state, SOURCE_ID, "state_summary",
                         source_url="https://en.www.inegi.org.mx/programas/enoe/15ymas/",
                         key_cols=["cve_ent", "sinco_code", "period"]),
            write_bronze(titles, SOURCE_ID, "occupation_catalog",
                         source_url="https://en.www.inegi.org.mx/programas/enoe/15ymas/",
                         key_cols=["sinco_code"]),
        ]
        rec.add_rows(sum(w.rows for w in writes))
        return writes


if __name__ == "__main__":  # pragma: no cover
    run()
