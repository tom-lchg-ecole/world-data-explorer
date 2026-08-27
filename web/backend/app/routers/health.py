"""Diagnostic de disponibilite de l'API et de MongoDB."""

from fastapi import APIRouter

from ..database import mongo_health
from ..models.health import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=HealthResponse)
def health() -> HealthResponse:
    mongodb = mongo_health()
    return HealthResponse(
        status="ok" if mongodb["reachable"] else "degraded",
        mongodb=mongodb,
    )

