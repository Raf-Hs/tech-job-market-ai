"""Ingestion adapter registry.

Each adapter returns a list of ``WriteResult`` and is safe to re-run.  The CLI
and the Airflow DAG both use this registry so orchestration stays declarative.
"""

from __future__ import annotations

from collections.abc import Callable

from tech_jobs.ingestion import (
    ai_exposure,
    bls_oews,
    bls_projections,
    bls_timeseries,
    hackernews,
    ilostat,
    job_postings,
    mexico_enoe,
    onet,
    worldbank,
)
from tech_jobs.storage import WriteResult

ADAPTERS: dict[str, Callable[..., list[WriteResult]]] = {
    "bls_oews": bls_oews.run,
    "bls_projections": bls_projections.run,
    "bls_ces": bls_timeseries.run,
    "bls_jolts": bls_timeseries.run_jolts,
    "onet": onet.run,
    "eloundou_gpt_exposure": ai_exposure.run_eloundou,
    "felten_aioe": ai_exposure.run_felten,
    "remotive": job_postings.run_remotive,
    "arbeitnow": job_postings.run_arbeitnow,
    "remoteok": job_postings.run_remoteok,
    "jobicy": job_postings.run_jobicy,
    "himalayas": job_postings.run_himalayas,
    "hackernews_whoishiring": hackernews.run,
    "worldbank": worldbank.run,
    "ilostat": ilostat.run,
    "inegi_enoe": mexico_enoe.run,
}

# Deterministic order: official statistics and taxonomies before postings.
DEFAULT_ORDER = [
    "bls_projections",
    "bls_oews",
    "bls_ces",
    "bls_jolts",
    "onet",
    "eloundou_gpt_exposure",
    "felten_aioe",
    "worldbank",
    "ilostat",
    "inegi_enoe",
    "remotive",
    "arbeitnow",
    "remoteok",
    "jobicy",
    "himalayas",
    "hackernews_whoishiring",
]

__all__ = ["ADAPTERS", "DEFAULT_ORDER"]
