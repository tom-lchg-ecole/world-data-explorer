"""Environment-backed settings for semantic search."""

from __future__ import annotations

import os
from dataclasses import dataclass


class VectorConfigurationError(ValueError):
    """Raised when vector-search configuration is missing or invalid."""


def _positive_int(name: str, default: int, *, maximum: int | None = None) -> int:
    raw_value = os.getenv(name, str(default))
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise VectorConfigurationError(f"{name} must be an integer") from exc

    if value <= 0 or (maximum is not None and value > maximum):
        suffix = f" between 1 and {maximum}" if maximum is not None else " greater than 0"
        raise VectorConfigurationError(f"{name} must be{suffix}")
    return value


def _non_empty(name: str, default: str) -> str:
    value = os.getenv(name, default).strip()
    if not value:
        raise VectorConfigurationError(f"{name} must not be empty")
    return value


@dataclass(frozen=True, slots=True)
class VectorSettings:
    voyage_api_key: str | None
    voyage_model: str
    dimension: int
    collection: str
    index: str
    batch_size: int

    @classmethod
    def from_environment(cls) -> "VectorSettings":
        return cls(
            voyage_api_key=os.getenv("VOYAGE_API_KEY") or None,
            voyage_model=_non_empty("VOYAGE_MODEL", "voyage-4-lite"),
            dimension=_positive_int("VECTOR_DIMENSION", 1024, maximum=8192),
            collection=_non_empty("VECTOR_COLLECTION", "indicator_catalog"),
            index=_non_empty("VECTOR_INDEX", "indicator_vector_index"),
            batch_size=_positive_int("VECTOR_BATCH_SIZE", 64, maximum=1000),
        )

    def require_voyage_api_key(self) -> str:
        if not self.voyage_api_key:
            raise VectorConfigurationError("VOYAGE_API_KEY n'est pas configurée")
        return self.voyage_api_key
