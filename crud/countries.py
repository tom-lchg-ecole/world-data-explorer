"""Operations MongoDB de la collection countries."""

from __future__ import annotations

from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, PyMongoError

from .exceptions import (
    CountryAlreadyExistsError,
    CountryHasObservationsError,
    CountryNotFoundError,
    DatabaseOperationError,
)
from .models import Country, CountryUpdate, normalize_country_code


class CountryRepository:
    """Regroupe les quatre operations et traduit les erreurs PyMongo."""

    def __init__(self, database: Database) -> None:
        self._countries = database["countries"]
        self._observations = database["observations"]

    def create(self, country: Country) -> Country:
        try:
            self._countries.insert_one(country.to_document())
        except DuplicateKeyError as error:
            raise CountryAlreadyExistsError(
                f"Le pays {country.code} existe deja"
            ) from error
        except PyMongoError as error:
            raise DatabaseOperationError(
                f"Creation du pays {country.code} impossible"
            ) from error
        return country

    def get(self, code: str) -> Country:
        normalized_code = normalize_country_code(code)
        try:
            document = self._countries.find_one({"_id": normalized_code})
        except PyMongoError as error:
            raise DatabaseOperationError(
                f"Lecture du pays {normalized_code} impossible"
            ) from error
        if document is None:
            raise CountryNotFoundError(f"Le pays {normalized_code} n'existe pas")
        return Country.from_document(document)

    def update(self, code: str, changes: CountryUpdate) -> Country:
        normalized_code = normalize_country_code(code)
        update_document = changes.to_document()
        try:
            document = self._countries.find_one_and_update(
                {"_id": normalized_code},
                {"$set": update_document},
                return_document=ReturnDocument.AFTER,
            )
        except PyMongoError as error:
            raise DatabaseOperationError(
                f"Modification du pays {normalized_code} impossible"
            ) from error
        if document is None:
            raise CountryNotFoundError(f"Le pays {normalized_code} n'existe pas")
        return Country.from_document(document)

    def delete(self, code: str) -> Country:
        normalized_code = normalize_country_code(code)
        try:
            linked_observation = self._observations.find_one(
                {"countryCode": normalized_code},
                {"_id": 1},
            )
            if linked_observation is not None:
                raise CountryHasObservationsError(
                    f"Le pays {normalized_code} possede encore des observations"
                )
            document = self._countries.find_one_and_delete({"_id": normalized_code})
        except CountryHasObservationsError:
            raise
        except PyMongoError as error:
            raise DatabaseOperationError(
                f"Suppression du pays {normalized_code} impossible"
            ) from error
        if document is None:
            raise CountryNotFoundError(f"Le pays {normalized_code} n'existe pas")
        return Country.from_document(document)
