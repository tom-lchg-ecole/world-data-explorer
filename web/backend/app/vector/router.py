"""FastAPI route for semantic indicator search."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from .embeddings import EmbeddingServiceError, embed_query
from .models import VectorSearchRequest, VectorSearchResponse
from .search import VectorCatalogueUnavailable, search_catalogue
from .settings import VectorConfigurationError, VectorSettings

router = APIRouter(tags=["vector-search"])


def _get_database() -> Any:
    # The local import keeps the package importable while the backend is assembled.
    from app.database import get_database

    return get_database()


@router.post(
    "/api/vector-search",
    response_model=VectorSearchResponse,
    response_model_by_alias=True,
)
async def vector_search(
    request: VectorSearchRequest,
    database: Any = Depends(_get_database),
) -> VectorSearchResponse:
    try:
        settings = VectorSettings.from_environment()
        settings.require_voyage_api_key()
        query_vector = await embed_query(request.query, settings)
        results = await search_catalogue(
            database,
            query_vector,
            limit=request.limit,
            settings=settings,
            topic=request.topic,
            loaded_only=request.loaded_only,
        )
    except (VectorConfigurationError, EmbeddingServiceError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except VectorCatalogueUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return VectorSearchResponse(query=request.query, results=results)
