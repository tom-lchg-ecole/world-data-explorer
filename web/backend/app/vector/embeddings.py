"""Voyage AI embedding client shared by the API and indexing command."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any

from .settings import VectorSettings


class EmbeddingServiceError(RuntimeError):
    """Raised when Voyage AI cannot produce a usable embedding."""


def _create_client(api_key: str) -> Any:
    try:
        import voyageai
    except ImportError as exc:
        raise EmbeddingServiceError("Le paquet voyageai n'est pas installé") from exc
    return voyageai.Client(api_key=api_key)


def embed_texts(
    texts: Sequence[str],
    settings: VectorSettings,
    *,
    input_type: str,
) -> list[list[float]]:
    if not texts:
        return []

    api_key = settings.require_voyage_api_key()
    try:
        response = _create_client(api_key).embed(
            list(texts),
            model=settings.voyage_model,
            input_type=input_type,
            output_dimension=settings.dimension,
        )
        embeddings = response.embeddings
    except Exception as exc:
        if isinstance(exc, EmbeddingServiceError):
            raise
        raise EmbeddingServiceError("La génération d'embedding Voyage AI a échoué") from exc

    if len(embeddings) != len(texts):
        raise EmbeddingServiceError("Voyage AI a renvoyé un nombre inattendu d'embeddings")
    if any(len(embedding) != settings.dimension for embedding in embeddings):
        raise EmbeddingServiceError(
            f"Voyage AI a renvoyé un embedding dont la dimension n'est pas {settings.dimension}"
        )
    return [[float(value) for value in embedding] for embedding in embeddings]


async def embed_query(query: str, settings: VectorSettings) -> list[float]:
    embeddings = await asyncio.to_thread(
        embed_texts,
        [query],
        settings,
        input_type="query",
    )
    return embeddings[0]
