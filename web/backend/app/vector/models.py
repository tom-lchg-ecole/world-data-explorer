"""HTTP models for indicator semantic search."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class VectorSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=500)
    limit: int = Field(default=5, ge=1, le=50)
    topic: str | None = Field(default=None, max_length=200)
    loaded_only: bool = Field(default=False, alias="loadedOnly")

    @field_validator("query")
    @classmethod
    def query_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("query must not be blank")
        return value

    @field_validator("topic")
    @classmethod
    def normalize_topic(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class VectorSearchResult(BaseModel):
    code: str
    name: str
    topic: str = ""
    definition: str = ""
    unit: str = ""
    score: float
    is_loaded: bool = Field(alias="isLoaded")


class VectorSearchResponse(BaseModel):
    query: str
    results: list[VectorSearchResult]
