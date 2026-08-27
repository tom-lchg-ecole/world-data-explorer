"""Schema du diagnostic public de l'API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class MongoHealth(BaseModel):
    model_config = ConfigDict(extra="forbid")

    configured: bool
    reachable: bool
    database: str


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "degraded"]
    mongodb: MongoHealth

