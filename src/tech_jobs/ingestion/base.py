"""Shared ingestion adapter contracts."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from tech_jobs.storage import WriteResult


class IngestionError(RuntimeError):
    """Raised when a source cannot be ingested or fails validation."""


@dataclass
class IngestionResult:
    source: str
    status: str
    datasets: list[WriteResult] = field(default_factory=list)
    rows: int = 0
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "status": self.status,
            "rows": self.rows,
            "datasets": [d.as_dict() for d in self.datasets],
            "error": self.error,
            "metadata": self.metadata,
        }


Adapter = Callable[..., list[WriteResult]]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise IngestionError(message)
