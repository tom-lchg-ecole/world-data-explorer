"""Modeles et validation des donnees du package crud."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .exceptions import CountryValidationError


COUNTRY_CODE_PATTERN = re.compile(r"^[A-Z]{3}$")


def normalize_country_code(value: str) -> str:
    if not isinstance(value, str):
        raise CountryValidationError("Le code pays doit etre une chaine")
    code = value.strip().upper()
    if not COUNTRY_CODE_PATTERN.fullmatch(code):
        raise CountryValidationError("Le code pays doit contenir exactement trois lettres")
    return code


def _clean_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise CountryValidationError(f"{field_name} doit etre une chaine")
    cleaned = value.strip()
    if not cleaned:
        raise CountryValidationError(f"{field_name} ne peut pas etre vide")
    if len(cleaned) > 200:
        raise CountryValidationError(f"{field_name} ne peut pas depasser 200 caracteres")
    return cleaned


@dataclass(frozen=True, slots=True)
class Country:
    code: str
    name: str
    region: str
    income_group: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "code", normalize_country_code(self.code))
        object.__setattr__(self, "name", _clean_text(self.name, "name"))
        object.__setattr__(self, "region", _clean_text(self.region, "region"))
        object.__setattr__(
            self,
            "income_group",
            _clean_text(self.income_group, "income_group"),
        )

    def to_document(self) -> dict[str, str]:
        return {
            "_id": self.code,
            "code": self.code,
            "name": self.name,
            "region": self.region,
            "incomeGroup": self.income_group,
        }

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Country":
        try:
            return cls(
                code=document["_id"],
                name=document["name"],
                region=document["region"],
                income_group=document["incomeGroup"],
            )
        except KeyError as error:
            raise CountryValidationError(
                f"Document MongoDB incomplet, champ absent : {error.args[0]}"
            ) from error


@dataclass(frozen=True, slots=True)
class CountryUpdate:
    name: str | None = None
    region: str | None = None
    income_group: str | None = None

    def to_document(self) -> dict[str, str]:
        fields = {
            "name": self.name,
            "region": self.region,
            "incomeGroup": self.income_group,
        }
        cleaned = {
            mongo_name: _clean_text(value, mongo_name)
            for mongo_name, value in fields.items()
            if value is not None
        }
        if not cleaned:
            raise CountryValidationError("Au moins un champ doit etre modifie")
        return cleaned
