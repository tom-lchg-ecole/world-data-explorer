"""MongoDB aggregation used by the semantic-search endpoint."""

from __future__ import annotations

import asyncio
from typing import Any

from .settings import VectorSettings


class VectorCatalogueUnavailable(RuntimeError):
    """Raised when the catalogue or its Atlas index cannot serve queries."""


def build_vector_pipeline(
    query_vector: list[float],
    *,
    limit: int,
    settings: VectorSettings,
    topic: str | None = None,
    loaded_only: bool = False,
) -> list[dict[str, Any]]:
    vector_search: dict[str, Any] = {
        "index": settings.index,
        "path": "embedding",
        "queryVector": query_vector,
        "numCandidates": min(max(limit * 20, limit), 1000),
        "limit": limit,
    }

    filters: list[dict[str, Any]] = []
    if topic:
        filters.append({"topic": {"$eq": topic}})
    if loaded_only:
        filters.append({"isLoaded": {"$eq": True}})
    if len(filters) == 1:
        vector_search["filter"] = filters[0]
    elif filters:
        vector_search["filter"] = {"$and": filters}

    return [
        {"$vectorSearch": vector_search},
        {
            "$project": {
                "_id": 0,
                "code": 1,
                "name": 1,
                "topic": {"$ifNull": ["$topic", ""]},
                "definition": {"$ifNull": ["$definition", ""]},
                "unit": {"$ifNull": ["$unit", ""]},
                "score": {"$meta": "vectorSearchScore"},
                "isLoaded": {"$ifNull": ["$isLoaded", False]},
            }
        },
    ]


def _search_catalogue_sync(
    database: Any,
    query_vector: list[float],
    *,
    limit: int,
    settings: VectorSettings,
    topic: str | None,
    loaded_only: bool,
) -> list[dict[str, Any]]:
    collection = database[settings.collection]
    try:
        if collection.count_documents({}, limit=1) == 0:
            raise VectorCatalogueUnavailable(
                f"Le catalogue vectoriel '{settings.collection}' est absent ou vide"
            )
        cursor = collection.aggregate(
            build_vector_pipeline(
                query_vector,
                limit=limit,
                settings=settings,
                topic=topic,
                loaded_only=loaded_only,
            )
        )
        return list(cursor)
    except VectorCatalogueUnavailable:
        raise
    except Exception as exc:
        raise VectorCatalogueUnavailable(
            f"L'index Atlas Vector Search '{settings.index}' n'est pas disponible"
        ) from exc


async def search_catalogue(
    database: Any,
    query_vector: list[float],
    *,
    limit: int,
    settings: VectorSettings,
    topic: str | None,
    loaded_only: bool,
) -> list[dict[str, Any]]:
    # The shared backend uses synchronous PyMongo. Keep its network I/O away from
    # the event loop while preserving a regular FastAPI async route.
    return await asyncio.to_thread(
        _search_catalogue_sync,
        database,
        query_vector,
        limit=limit,
        settings=settings,
        topic=topic,
        loaded_only=loaded_only,
    )
