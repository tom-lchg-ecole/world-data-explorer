"""Configuration de l'API chargee depuis l'environnement."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


def load_project_env() -> None:
    """Charge le `.env` racine lors d'une execution locale."""

    for parent in Path(__file__).resolve().parents:
        if (parent / "docker-compose.yml").is_file():
            load_dotenv(parent / ".env", override=False)
            return

    # Dans Docker, Compose fournit déjà les variables au processus.
    load_dotenv(override=False)


@dataclass(frozen=True, slots=True)
class Settings:
    """Variables necessaires au backend."""

    mongodb_uri: str
    mongodb_database: str
    cors_origins: tuple[str, ...]


@lru_cache
def get_settings() -> Settings:
    """Charge `.env` sans ecraser les variables du processus."""

    load_project_env()
    origins = tuple(
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
        if origin.strip()
    )
    return Settings(
        mongodb_uri=os.getenv("MONGODB_URI", "").strip(),
        mongodb_database=os.getenv("MONGODB_DATABASE", "world-data").strip()
        or "world-data",
        cors_origins=origins,
    )
