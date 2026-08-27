"""Connexion MongoDB partagee par les routes FastAPI."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from fastapi import HTTPException, status
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .config import get_settings


@lru_cache
def get_mongo_client() -> MongoClient[dict[str, Any]]:
    """Cree le client a la premiere requete qui en a besoin."""

    settings = get_settings()
    if not settings.mongodb_uri:
        raise RuntimeError("MONGODB_URI n'est pas configuree")
    return MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5_000)


def get_database() -> Database[dict[str, Any]]:
    """Dependance FastAPI reutilisable par les routeurs de l'application."""

    settings = get_settings()
    try:
        return get_mongo_client()[settings.mongodb_database]
    except (RuntimeError, PyMongoError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MongoDB n'est pas disponible",
        ) from exc


def close_mongo_client() -> None:
    """Ferme le client s'il a ete initialise."""

    if get_mongo_client.cache_info().currsize:
        get_mongo_client().close()
        get_mongo_client.cache_clear()


def mongo_health() -> dict[str, object]:
    """Teste Atlas sans exposer l'URI ni les identifiants."""

    settings = get_settings()
    if not settings.mongodb_uri:
        return {
            "configured": False,
            "reachable": False,
            "database": settings.mongodb_database,
        }

    try:
        get_mongo_client().admin.command("ping")
    except (RuntimeError, PyMongoError):
        return {
            "configured": True,
            "reachable": False,
            "database": settings.mongodb_database,
        }

    return {
        "configured": True,
        "reachable": True,
        "database": settings.mongodb_database,
    }

