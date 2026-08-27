"""Routes des analyses de World Data Explorer."""

from fastapi import APIRouter, HTTPException, status

from ..database import get_database
from ..models.aggregations import AggregationDetail, AggregationSummary
from ..services.aggregations import (
    DEFINITIONS_BY_SLUG,
    AggregationQueryError,
    list_aggregations,
    run_aggregation,
)

router = APIRouter(prefix="/aggregations", tags=["aggregations"])


@router.get("", response_model=list[AggregationSummary])
def aggregation_catalog() -> list[AggregationSummary]:
    return list_aggregations()


@router.get("/{slug}", response_model=AggregationDetail)
def aggregation_detail(
    slug: str,
) -> AggregationDetail:
    definition = DEFINITIONS_BY_SLUG.get(slug)
    if definition is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aggregation inconnue: {slug}",
        )

    database = get_database()
    try:
        return run_aggregation(database, definition.slug)
    except AggregationQueryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="L'agregation MongoDB a echoue",
        ) from exc
