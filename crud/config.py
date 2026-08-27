"""Chargement et validation de la configuration MongoDB du CRUD."""

from __future__ import annotations

import os
from dataclasses import dataclass
from os import PathLike

from dotenv import load_dotenv

from .exceptions import ConfigurationError


@dataclass(frozen=True, slots=True)
class MongoSettings:
    """Parametres necessaires pour ouvrir la base MongoDB."""

    uri: str
    database_name: str

    @classmethod
    def from_env(cls, env_file: str | PathLike[str] = ".env") -> "MongoSettings":
        """Charge les parametres sans ecraser les variables du processus."""

        load_dotenv(dotenv_path=env_file, override=False)
        uri = os.getenv("MONGODB_URI", "").strip()
        database_name = os.getenv("MONGODB_DATABASE", "").strip()

        missing = []
        if not uri:
            missing.append("MONGODB_URI")
        if not database_name:
            missing.append("MONGODB_DATABASE")
        if missing:
            names = ", ".join(missing)
            raise ConfigurationError(f"Variables d'environnement absentes : {names}")

        return cls(uri=uri, database_name=database_name)
