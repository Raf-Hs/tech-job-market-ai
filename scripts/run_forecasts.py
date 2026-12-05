"""Backtested forecasts for posting demand and skill mentions.

Only the Hacker News "Who is hiring?" series is modelled because it is the one
posting source with a consistent multi-year history. Mixing in current-only
feeds would create an artificial jump in 2026.

Outputs:
    main_gold.mart_posting_forecast   history + 12-month forecast per series
    data/exports/forecast_summary.csv  one row per series with backtest error

Usage:
    python scripts/run_forecasts.py
    python scripts/run_forecasts.py --horizon 12 --min-role-postings 300
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tech_jobs.config import get_settings  # noqa: E402
from tech_jobs.forecast import forecast_series  # noqa: E402
from tech_jobs.logging_utils import configure_logging, get_logger  # noqa: E402

LOG = get_logger("forecast")
SOURCE = "hackernews"


def _complete_months(frame: pd.DataFrame, month_col: str = "month") -> pd.DataFrame:
    """Drop the current (partial) month and fill missing months with zero."""
    frame = frame.copy()
    frame[month_col] = pd.to_datetime(frame[month_col]).dt.to_period("M").dt.to_timestamp()
    latest = frame[month_col].max()
    now = pd.Timestamp.now(tz="UTC").tz_localize(None).to_period("M").to_timestamp()
    if latest >= now:
        frame = frame[frame[month_col] < latest]
    full = pd.DataFrame({month_col: pd.date_range(frame[month_col].min(), frame[month_col].max(), freq="MS")})
    return full.merge(frame, on=month_col, how="left").fillna({"n": 0})


def _monthly_totals(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(f"""
        select date_trunc('month', posted_month) as month, count(*) as n
        from main_gold.fct_job_postings
        where source = '{SOURCE}' and is_tech and posted_month is not null
        group by 1 order by 1
    """).fetchdf()


def _monthly_roles(con: duckdb.DuckDBPyConnection, min_postings: int) -> pd.DataFrame:
    return con.execute(f"""
        with monthly as (
            select date_trunc('month', posted_month) as month, role_key, count(*) as n
            from main_gold.fct_job_postings
            where source = '{SOURCE}' and is_tech and posted_month is not null
            group by 1, 2
        ), totals as (
            select role_key, sum(n) as total from monthly group by 1
        )
        select m.month, m.role_key, m.n
        from monthly m join totals t using (role_key)
        where t.total >= {int(min_postings)}
    """).fetchdf()


def _monthly_skills(con: duckdb.DuckDBPyConnection, top_n: int) -> pd.DataFrame:
    return con.execute(f"""
        with monthly as (
            select date_trunc('month', p.posted_month) as month, ps.skill_id,
                   count(distinct p.posting_id) as n
            from main_silver.stg_postings p
            join main_silver.stg_posting_skills ps
              on p.posting_id = ps.posting_id and p.source = ps.source
            where p.source = '{SOURCE}' and p.is_tech and p.posted_month is not null
            group by 1, 2
        ), ranked as (
            select skill_id, sum(n) as total from monthly group by 1 order by total desc limit {int(top_n)}
        )
        select m.month, m.skill_id, m.n
        from monthly m join ranked r using (skill_id)
    """).fetchdf()


def _forecast_frame(
    series: pd.DataFrame,
    series_type: str,
    series_id: str,
    series_name: str,
    horizon: int,
    sliding_window: int | None = None,
) -> tuple[pd.DataFrame, dict]:
    clean = _complete_months(series.rename(columns={"n": "value"}))
    values = clean["value"].to_numpy(dtype=float)
    try:
        result = forecast_series(values, horizon=horizon, sliding_window=sliding_window)
    except ValueError:
        LOG.warning("Skipping %s/%s: not enough history (%s months)", series_type, series_id, len(values))
        return None, None
    last_month = clean["month"].max()
    future_months = pd.date_range(last_month + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    base = {
        "series_type": series_type,
        "series_id": series_id,
        "series_name": series_name,
        "method": result.method,
        "backtest_mae": round(result.backtest_mae, 3),
        "backtest_mape": round(result.backtest_mape, 4) if result.backtest_mape == result.backtest_mape else None,
        "backtest_smape": round(result.backtest_smape, 4) if result.backtest_smape == result.backtest_smape else None,
        "backtest_mase": round(result.backtest_mase, 4) if result.backtest_mase == result.backtest_mase else None,
        "naive_mae": round(result.naive_mae, 3),
        "trained_through": last_month.date(),
    }
    history = pd.DataFrame({
        "month": clean["month"], "actual": clean["value"], "forecast": np.nan,
        "lower_95": np.nan, "upper_95": np.nan,
    })
    future = pd.DataFrame({
        "month": future_months, "actual": np.nan, "forecast": result.forecast,
        "lower_95": result.lower, "upper_95": result.upper,
    })
    frame = pd.concat([history, future], ignore_index=True)
    for key, value in base.items():
        frame[key] = value
    summary = {
        **base,
        "last_actual": float(values[-1]),
        "forecast_12m": float(result.forecast[-1]),
        "forecast_change": round(float(result.forecast[-1]) / values[-1] - 1, 4) if values[-1] else None,
    }
    return frame, summary


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Run backtested posting forecasts")
    parser.add_argument("--database", default=str(settings.warehouse))
    parser.add_argument("--horizon", type=int, default=12)
    parser.add_argument("--min-role-postings", type=int, default=300)
    parser.add_argument("--top-skills", type=int, default=10)
    parser.add_argument("--sliding-window", type=int, default=None,
                        help="Cap the training window in months (default: expanding window)")
    parser.add_argument("--out", default=str(settings.export_dir / "forecast_summary.csv"))
    args = parser.parse_args(argv)

    configure_logging()
    con = duckdb.connect(args.database)
    try:
        frames, summaries = [], []
        total = _complete_months(_monthly_totals(con).rename(columns={"n": "value"}))
        frame, summary = _forecast_frame(
            total.rename(columns={"value": "n"}), "total", "tech_postings", "All technology postings",
            args.horizon, args.sliding_window,
        )
        frames.append(frame)
        summaries.append(summary)

        roles = _monthly_roles(con, args.min_role_postings)
        role_names = con.execute("select role_id, role_name from main_gold.dim_role").fetchdf()
        role_names = dict(zip(role_names["role_id"], role_names["role_name"], strict=True))
        for role_id, group in roles.groupby("role_key"):
            frame, summary = _forecast_frame(
                group[["month", "n"]], "role", role_id, role_names.get(role_id, role_id),
                args.horizon, args.sliding_window,
            )
            if frame is not None:
                frames.append(frame)
                summaries.append(summary)

        skills = _monthly_skills(con, args.top_skills)
        skill_names = con.execute("select skill_id, skill_name from main_gold.dim_skill").fetchdf()
        skill_names = dict(zip(skill_names["skill_id"], skill_names["skill_name"], strict=True))
        for skill_id, group in skills.groupby("skill_id"):
            frame, summary = _forecast_frame(
                group[["month", "n"]], "skill", skill_id, skill_names.get(skill_id, skill_id),
                args.horizon, args.sliding_window,
            )
            if frame is not None:
                frames.append(frame)
                summaries.append(summary)

        forecast = pd.concat(frames, ignore_index=True)
        forecast = forecast[[
            "series_type", "series_id", "series_name", "month", "actual", "forecast",
            "lower_95", "upper_95", "method", "backtest_mae", "backtest_mape",
            "backtest_smape", "backtest_mase", "naive_mae", "trained_through",
        ]]
        con.execute("create or replace table main_gold.mart_posting_forecast as select * from forecast")
        summary_frame = pd.DataFrame(summaries)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        summary_frame.to_csv(args.out, index=False)
        print(summary_frame[["series_type", "series_id", "method", "backtest_mae",
                             "naive_mae", "backtest_mase", "backtest_smape",
                             "forecast_change"]].to_string(index=False))
        print(json.dumps({"series": len(summary_frame), "output": args.out}, indent=2))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
