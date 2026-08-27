"""Ouverture et fermeture de la connexion MongoDB du CRUD."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError
from pymongo.server_api import ServerApi

from .config import MongoSettings
from .exceptions import DatabaseConnectionError


@contextmanager
def open_database(settings: MongoSettings) -> Iterator[Database]:
    """Verifie la connexion, fournit la base puis ferme le client."""

    client: MongoClient | None = None
    try:
        client = MongoClient(
            settings.uri,
            server_api=ServerApi("1"),
            serverSelectionTimeoutMS=5_000,
            connectTimeoutMS=5_000,
        )
        client.admin.command("ping")
    except (PyMongoError, ValueError) as error:
        if client is not None:
            client.close()
        raise DatabaseConnectionError("Connexion a MongoDB impossible") from error

    try:
        yield client[settings.database_name]
    finally:
        client.close()
