"""Execute le CRUD complet sur un pays synthetique."""

from __future__ import annotations

import argparse
import sys

from crud import Country, CountryRepository, CountryUpdate
from crud.config import MongoSettings
from crud.database import open_database
from crud.exceptions import CrudError, CountryNotFoundError


DEMO_CODE = "ZZZ"


def print_country(action: str, country: Country) -> None:
    print(
        f"{action}: {country.code} | {country.name} | "
        f"{country.region} | {country.income_group}"
    )


def pause_atlas(message: str, enabled: bool) -> None:
    if enabled:
        input(
            f"\n{message}\n"
            'Dans Atlas, ouvrez world-data > countries et filtrez sur '
            '{ "_id": "ZZZ" }.\n'
            "Appuyez sur Entree pour continuer..."
        )


def run_demo(*, pause: bool = True) -> None:
    settings = MongoSettings.from_env()

    with open_database(settings) as database:
        repository = CountryRepository(database)
        created = False

        try:
            try:
                repository.get(DEMO_CODE)
            except CountryNotFoundError:
                pass
            else:
                raise CrudError(
                    f"Le code de demonstration {DEMO_CODE} existe deja. "
                    "Aucune donnee n'a ete modifiee."
                )

            country = repository.create(
                Country(
                    code=DEMO_CODE,
                    name="Pays de demonstration",
                    region="Region de demonstration",
                    income_group="Revenu de demonstration",
                )
            )
            created = True
            print_country("CREATE", country)
            pause_atlas("Le document ZZZ vient d'être créé.", pause)

            country = repository.get(DEMO_CODE)
            print_country("READ", country)
            pause_atlas("Python vient de relire le document ZZZ.", pause)

            country = repository.update(
                DEMO_CODE,
                CountryUpdate(name="Pays de demonstration modifié"),
            )
            print_country("UPDATE", country)
            pause_atlas("Le nom du document ZZZ vient d'être modifié.", pause)

            country = repository.delete(DEMO_CODE)
            created = False
            print_country("DELETE", country)
            pause_atlas("Le document ZZZ vient d'être supprimé.", pause)
        finally:
            if created:
                try:
                    repository.delete(DEMO_CODE)
                except CrudError as cleanup_error:
                    print(
                        f"Nettoyage manuel requis pour {DEMO_CODE}: {cleanup_error}",
                        file=sys.stderr,
                    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Démonstre le CRUD MongoDB sur le pays synthétique ZZZ."
    )
    parser.add_argument(
        "--no-pause",
        action="store_true",
        help="execute les quatre operations sans attendre entre les étapes",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        run_demo(pause=not args.no_pause)
    except CrudError as error:
        print(f"Erreur CRUD: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
