"""Registry consistency tests for the ingestion adapters."""

from __future__ import annotations

from tech_jobs.config import source_registry
from tech_jobs.ingestion import ADAPTERS, DEFAULT_ORDER


def test_default_order_is_unique_and_matches_registry():
    assert len(DEFAULT_ORDER) == len(set(DEFAULT_ORDER))
    assert set(DEFAULT_ORDER) == set(ADAPTERS)


def test_every_adapter_is_callable():
    for source_id, adapter in ADAPTERS.items():
        assert callable(adapter), f"{source_id} is not callable"


def test_every_adapter_has_a_catalogued_source():
    registry = source_registry()
    missing = [source_id for source_id in ADAPTERS if source_id not in registry]
    assert missing == [], f"adapters without a source catalog entry: {missing}"


def test_ingested_sources_are_marked_usable():
    registry = source_registry()
    for source_id in ADAPTERS:
        status = registry[source_id]["status"]
        assert status in {"validated", "validated_with_limits"}, (
            f"{source_id} is ingested but catalogued as {status}"
        )


def test_inaccessible_sources_have_no_adapter():
    registry = source_registry()
    for source_id, meta in registry.items():
        if meta["status"] == "inaccessible":
            assert source_id not in ADAPTERS, (
                f"{source_id} is inaccessible but has an adapter"
            )
