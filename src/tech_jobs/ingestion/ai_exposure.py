"""AI exposure research datasets.

Two published occupation-level measures are ingested:

* Eloundou et al. (2023) "GPTs are GPTs" - alpha (no exposure), beta
  (direct exposure) and gamma (direct or indirect exposure) task shares,
  plus human ratings.
* Felten, Raj and Seamans (2021) AI Occupational Exposure (AIOE), a
  standardised relative index.

Neither measure is a probability of job loss.  They are exposure indicators
and are combined transparently in the dbt marts.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from tech_jobs.config import get_settings
from tech_jobs.http import HttpClient
from tech_jobs.ingestion.base import require
from tech_jobs.logging_utils import get_logger
from tech_jobs.storage import WriteResult, source_run, write_bronze

LOG = get_logger(__name__)

ELOUNDOU_URL = "https://raw.githubusercontent.com/openai/GPTs-are-GPTs/main/data/occ_level.csv"
FELTEN_URL = "https://raw.githubusercontent.com/AIOE-Data/AIOE/main/AIOE_DataAppendix.xlsx"


def _add_soc(frame: pd.DataFrame, column: str = "O*NET-SOC Code") -> pd.DataFrame:
    out = frame.copy()
    base = out[column].astype(str).str.split(".").str[0]
    out["soc_code_dashed"] = base
    out["soc_code"] = base.str.replace("-", "", regex=False)
    return out


def run_eloundou(force: bool = False) -> list[WriteResult]:
    settings = get_settings()
    with source_run("eloundou_gpt_exposure", ["exposure"]) as rec:
        dest = settings.raw_dir / "eloundou_gpt_exposure" / "occ_level.csv"
        client = HttpClient()
        result = client.download(ELOUNDOU_URL, dest, force=force, max_age_hours=24 * 30)
        frame = pd.read_csv(result.path)
        require(len(frame) >= 900, f"Eloundou file has only {len(frame)} rows")
        frame = _add_soc(frame)
        # Sanity: gamma is the broadest exposure rating and must bound beta.
        bad = (frame["dv_rating_gamma"] < frame["dv_rating_beta"] - 1e-9).sum()
        require(bad == 0, f"{bad} Eloundou rows violate gamma >= beta")
        frame["direct_exposure_e1"] = frame["dv_rating_beta"]
        frame["complementary_exposure_e2"] = (
            frame["dv_rating_gamma"] - frame["dv_rating_beta"]
        ).clip(lower=0)
        frame["eloundou_version"] = "2023-08"
        write = write_bronze(
            frame,
            "eloundou_gpt_exposure",
            "exposure",
            source_url=ELOUNDOU_URL,
            key_cols=["O*NET-SOC Code"],
        )
        rec.add_rows(write.rows)
        return [write]


def run_felten(force: bool = False) -> list[WriteResult]:
    settings = get_settings()
    with source_run("felten_aioe", ["aioe", "aiie_industry"]) as rec:
        dest = settings.raw_dir / "felten_aioe" / "AIOE_DataAppendix.xlsx"
        client = HttpClient()
        result = client.download(FELTEN_URL, dest, force=force, max_age_hours=24 * 30)
        sheets = pd.ExcelFile(result.path)
        require("Appendix A" in sheets.sheet_names, "Felten Appendix A sheet missing")

        aioe = pd.read_excel(sheets, "Appendix A")
        aioe.columns = [str(c).strip() for c in aioe.columns]
        aioe = aioe.rename(
            columns={
                "SOC Code": "soc_code_dashed",
                "Occupation Title": "occupation_title",
                "AIOE": "aioe",
            }
        )
        aioe["soc_code_dashed"] = aioe["soc_code_dashed"].astype(str).str.strip()
        aioe["soc_code"] = aioe["soc_code_dashed"].str.replace("-", "", regex=False)
        aioe["aioe"] = pd.to_numeric(aioe["aioe"], errors="coerce")
        aioe = aioe.dropna(subset=["aioe"]).drop_duplicates("soc_code_dashed")
        aioe["aioe_percentile"] = aioe["aioe"].rank(pct=True, method="average")
        aioe["aioe_zscore"] = (aioe["aioe"] - aioe["aioe"].mean()) / aioe["aioe"].std(ddof=0)
        require(len(aioe) >= 700, f"Felten AIOE has only {len(aioe)} occupations")

        writes = [
            write_bronze(
                aioe,
                "felten_aioe",
                "aioe",
                source_url=FELTEN_URL,
                key_cols=["soc_code_dashed"],
            )
        ]

        if "Appendix B" in sheets.sheet_names:
            aiie = pd.read_excel(sheets, "Appendix B")
            aiie.columns = [str(c).strip() for c in aiie.columns]
            rename = {}
            for col in aiie.columns:
                low = col.lower()
                if "industry" in low and "title" in low:
                    rename[col] = "industry_name"
                elif "naics" in low:
                    rename[col] = "naics_code"
                elif low == "aiie":
                    rename[col] = "aiie"
            aiie = aiie.rename(columns=rename)
            if "aiie" in aiie.columns:
                aiie["aiie"] = pd.to_numeric(aiie["aiie"], errors="coerce")
                writes.append(
                    write_bronze(
                        aiie,
                        "felten_aioe",
                        "aiie_industry",
                        source_url=FELTEN_URL,
                        key_cols=[c for c in ["naics_code", "industry_name"] if c in aiie.columns],
                    )
                )
        rec.add_rows(sum(w.rows for w in writes))
        return writes


if __name__ == "__main__":  # pragma: no cover
    run_eloundou()
    run_felten()
