"""Exposure vs outcomes: descriptive statistical evidence at SOC level.

Question: do occupations with higher measured AI exposure show different
projected employment growth or wages?

Design:
  * Unit: detailed 6-digit SOC occupations with both exposure and outcome.
  * Outcomes: BLS projected change 2025-2035 (%), log OEWS median wage, and
    annual openings per 1,000 employed.
  * Predictors: overall exposure, automation and augmentation indices.
  * Methods: Pearson and Spearman correlations with a percentile bootstrap
    interval, and OLS with HC1 robust standard errors including wage and
    O*NET job zone as controls.

This is an observational cross-section. It cannot identify a causal effect of
AI exposure: exposure is correlated with education, wage and occupation size,
and the outcomes are BLS model projections, not future realisations.

Outputs:
    main_gold.mart_exposure_outcomes       one row per correlation
    main_gold.mart_exposure_outcomes_ols   one row per OLS coefficient
    data/exports/exposure_outcomes.csv    correlation summary

Usage:
    python scripts/run_exposure_analysis.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tech_jobs.config import get_settings  # noqa: E402
from tech_jobs.logging_utils import configure_logging, get_logger  # noqa: E402
from tech_jobs.stats import bootstrap_ci, ols, pearson, spearman  # noqa: E402

LOG = get_logger("exposure-analysis")

CAVEAT = (
    "Observational association; exposure is correlated with wage, education and "
    "occupation size, and projected growth is a BLS scenario, not a realised outcome."
)


def load_occupations(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    frame = con.execute("""
        select
            occupation_key as soc_code,
            occupation_title,
            is_tech_soc,
            oews_employment_2025,
            oews_annual_median_wage,
            projected_change_pct,
            projected_annual_openings,
            job_zone,
            cognitive_profile,
            routine_intensity,
            overall_exposure_index,
            automation_index,
            augmentation_index,
            analytical_ability,
            communication_ability,
            technical_knowledge,
            investigative_interest,
            social_interest,
            conventional_interest
        from main_gold.dim_occupation
        where occupation_level = 'detailed'
          and oews_employment_2025 is not null
    """).fetchdf()
    frame["log_wage"] = np.where(
        frame["oews_annual_median_wage"] > 0, np.log(frame["oews_annual_median_wage"]), np.nan
    )
    frame["openings_per_1000"] = np.where(
        frame["oews_employment_2025"] > 0,
        1000.0 * frame["projected_annual_openings"] / frame["oews_employment_2025"],
        np.nan,
    )
    return frame


def correlation_rows(frame: pd.DataFrame, n_boot: int) -> list[dict]:
    analyses = [
        ("exposure_vs_projected_growth", "projected_change_pct", "overall_exposure_index"),
        ("automation_vs_projected_growth", "projected_change_pct", "automation_index"),
        ("augmentation_vs_projected_growth", "projected_change_pct", "augmentation_index"),
        ("exposure_vs_log_wage", "log_wage", "overall_exposure_index"),
        ("automation_vs_log_wage", "log_wage", "automation_index"),
        ("augmentation_vs_log_wage", "log_wage", "augmentation_index"),
        ("exposure_vs_openings_intensity", "openings_per_1000", "overall_exposure_index"),
        ("exposure_vs_investigative_interest", "investigative_interest", "overall_exposure_index"),
        ("exposure_vs_technical_knowledge", "technical_knowledge", "overall_exposure_index"),
        ("automation_vs_conventional_interest", "conventional_interest", "automation_index"),
        ("wage_vs_analytical_ability", "log_wage", "analytical_ability"),
    ]
    rows = []
    for analysis_id, outcome, predictor in analyses:
        y = frame[outcome].to_numpy(dtype=float)
        x = frame[predictor].to_numpy(dtype=float)
        r = pearson(x, y)
        rho = spearman(x, y)
        r_ci = bootstrap_ci(x, y, pearson, n_boot=n_boot)
        rho_ci = bootstrap_ci(x, y, spearman, n_boot=n_boot)
        n = int((np.isfinite(x) & np.isfinite(y)).sum())
        for method, estimate, (low, high) in (
            ("pearson", r, r_ci),
            ("spearman", rho, rho_ci),
        ):
            rows.append({
                "analysis_id": f"{analysis_id}_{method}",
                "outcome": outcome,
                "predictor": predictor,
                "method": method,
                "n": n,
                "estimate": None if not np.isfinite(estimate) else round(float(estimate), 4),
                "ci_low": None if not np.isfinite(low) else round(float(low), 4),
                "ci_high": None if not np.isfinite(high) else round(float(high), 4),
                "notes": CAVEAT,
            })
    return rows


def ols_rows(frame: pd.DataFrame) -> list[dict]:
    models = [
        (
            "growth_controls",
            "Projected change 2025-2035 ~ exposure + log wage + job zone",
            "projected_change_pct",
            ["overall_exposure_index", "log_wage", "job_zone"],
        ),
        (
            "wage_controls",
            "Log median wage ~ exposure + job zone",
            "log_wage",
            ["overall_exposure_index", "job_zone"],
        ),
        (
            "growth_auto_aug",
            "Projected change 2025-2035 ~ automation + augmentation + log wage",
            "projected_change_pct",
            ["automation_index", "augmentation_index", "log_wage"],
        ),
    ]
    rows = []
    for model_id, description, outcome, terms in models:
        y = frame[outcome].to_numpy(dtype=float)
        X = frame[terms].to_numpy(dtype=float)
        result = ols(y, X, terms)
        for coefficient in result.coefficients:
            rows.append({
                "model_id": model_id,
                "model_description": description,
                "term": coefficient.term,
                "estimate": round(coefficient.estimate, 4),
                "std_error": round(coefficient.std_error, 4),
                "ci_low": round(coefficient.ci_low, 4),
                "ci_high": round(coefficient.ci_high, 4),
                "n": result.n,
                "r_squared": round(result.r_squared, 4),
                "adj_r_squared": round(result.adj_r_squared, 4),
            })
    return rows


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Exposure vs outcomes analysis")
    parser.add_argument("--database", default=str(settings.warehouse))
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--out", default=str(settings.export_dir / "exposure_outcomes.csv"))
    args = parser.parse_args(argv)

    configure_logging()
    con = duckdb.connect(args.database)
    try:
        frame = load_occupations(con)
        LOG.info("Occupations loaded: %s", len(frame))
        correlations = pd.DataFrame(correlation_rows(frame, args.n_boot))
        coefficients = pd.DataFrame(ols_rows(frame))

        con.execute(
            "create or replace table main_gold.mart_exposure_outcomes as select * from correlations"
        )
        con.execute(
            "create or replace table main_gold.mart_exposure_outcomes_ols as select * from coefficients"
        )
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        correlations.to_csv(args.out, index=False)

        print(correlations[["analysis_id", "n", "estimate", "ci_low", "ci_high"]].to_string(index=False))
        print()
        print(coefficients[["model_id", "term", "estimate", "ci_low", "ci_high", "n", "r_squared"]]
              .to_string(index=False))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
