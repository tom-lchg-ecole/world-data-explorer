"""Load WDI indicator metadata and embeddings into an Atlas catalogue.

Run from ``web/backend`` with::

    python -m app.vector.index_catalog --csv /data/WDISeries.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import sys
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pymongo import MongoClient, UpdateOne
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.operations import SearchIndexModel

from ..config import load_project_env
from .embeddings import EmbeddingServiceError, embed_texts
from .settings import VectorConfigurationError, VectorSettings


@dataclass(frozen=True, slots=True)
class CatalogueEntry:
    code: str
    name: str
    topic: str
    definition: str
    unit: str
    search_text: str
    content_hash: str


def _clean(value: str | None) -> str:
    return " ".join((value or "").split())


def _search_text(*, code: str, name: str, topic: str, definition: str, unit: str) -> str:
    return "\n".join(
        (
            f"Code: {code}",
            f"Name: {name}",
            f"Topic: {topic}",
            f"Definition: {definition}",
            f"Unit: {unit}",
        )
    )


def read_catalogue(csv_path: Path) -> list[CatalogueEntry]:
    entries: list[CatalogueEntry] = []
    seen_codes: set[str] = set()
    with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        required = {"Series Code", "Indicator Name", "Topic", "Long definition", "Unit of measure"}
        missing = required.difference(reader.fieldnames or ())
        if missing:
            raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing))}")

        for row_number, row in enumerate(reader, start=2):
            code = _clean(row["Series Code"])
            name = _clean(row["Indicator Name"])
            if not code or not name:
                print(f"Skipping CSV row {row_number}: missing code or name", file=sys.stderr)
                continue
            if code in seen_codes:
                raise ValueError(f"Duplicate indicator code '{code}' at CSV row {row_number}")
            seen_codes.add(code)

            topic = _clean(row["Topic"])
            definition = _clean(row["Long definition"]) or _clean(row.get("Short definition"))
            unit = _clean(row["Unit of measure"])
            search_text = _search_text(
                code=code,
                name=name,
                topic=topic,
                definition=definition,
                unit=unit,
            )
            entries.append(
                CatalogueEntry(
                    code=code,
                    name=name,
                    topic=topic,
                    definition=definition,
                    unit=unit,
                    search_text=search_text,
                    content_hash=hashlib.sha256(search_text.encode("utf-8")).hexdigest(),
                )
            )
    return entries


def _chunks(items: Sequence[CatalogueEntry], size: int) -> Iterator[Sequence[CatalogueEntry]]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


def _loaded_indicator_codes(database: Database[Any]) -> set[str]:
    codes: set[str] = set()
    for document in database["indicators"].find({}, {"_id": 1, "code": 1}):
        value = document.get("code", document.get("_id"))
        if isinstance(value, str):
            codes.add(value)
    return codes


def _current_metadata(collection: Collection[Any]) -> dict[str, dict[str, Any]]:
    projection = {
        "_id": 0,
        "code": 1,
        "contentHash": 1,
        "embeddingModel": 1,
        "embeddingDimension": 1,
        "isLoaded": 1,
    }
    return {
        document["code"]: document
        for document in collection.find({}, projection)
        if isinstance(document.get("code"), str)
    }


def _unchanged(document: dict[str, Any] | None, entry: CatalogueEntry, settings: VectorSettings) -> bool:
    return bool(
        document
        and document.get("contentHash") == entry.content_hash
        and document.get("embeddingModel") == settings.voyage_model
        and document.get("embeddingDimension") == settings.dimension
    )


def _write_embedded_batch(
    collection: Collection[Any],
    entries: Sequence[CatalogueEntry],
    embeddings: Sequence[list[float]],
    loaded_codes: set[str],
    settings: VectorSettings,
) -> int:
    operations: list[UpdateOne] = []
    for entry, embedding in zip(entries, embeddings, strict=True):
        operations.append(
            UpdateOne(
                {"code": entry.code},
                {
                    "$set": {
                        "code": entry.code,
                        "name": entry.name,
                        "topic": entry.topic,
                        "definition": entry.definition,
                        "unit": entry.unit,
                        "searchText": entry.search_text,
                        "embedding": embedding,
                        "embeddingModel": settings.voyage_model,
                        "embeddingDimension": settings.dimension,
                        "contentHash": entry.content_hash,
                        "isLoaded": entry.code in loaded_codes,
                    }
                },
                upsert=True,
            )
        )
    if operations:
        collection.bulk_write(operations, ordered=False)
    return len(operations)


def _refresh_loaded_flags(
    collection: Collection[Any],
    entries: Iterable[CatalogueEntry],
    loaded_codes: set[str],
    current: dict[str, dict[str, Any]],
) -> int:
    operations = [
        UpdateOne({"code": entry.code}, {"$set": {"isLoaded": entry.code in loaded_codes}})
        for entry in entries
        if current[entry.code].get("isLoaded") != (entry.code in loaded_codes)
    ]
    if operations:
        collection.bulk_write(operations, ordered=False)
    return len(operations)


def ensure_vector_index(collection: Collection[Any], settings: VectorSettings) -> str:
    definition = {
        "fields": [
            {
                "type": "vector",
                "path": "embedding",
                "numDimensions": settings.dimension,
                "similarity": "cosine",
            },
            {"type": "filter", "path": "topic"},
            {"type": "filter", "path": "isLoaded"},
        ]
    }
    existing = list(collection.list_search_indexes(settings.index))
    if existing:
        current_definition = existing[0].get("latestDefinition") or existing[0].get("definition")
        if current_definition == definition:
            return "unchanged"
        collection.update_search_index(settings.index, definition)
        return "updated"

    model = SearchIndexModel(
        definition=definition,
        name=settings.index,
        type="vectorSearch",
    )
    collection.create_search_index(model=model)
    return "created"


def index_catalogue(database: Database[Any], csv_path: Path, settings: VectorSettings) -> dict[str, int | str]:
    entries = read_catalogue(csv_path)
    if not entries:
        raise ValueError("CSV contains no usable indicators")

    collection = database[settings.collection]
    loaded_codes = _loaded_indicator_codes(database)
    current = _current_metadata(collection)
    unchanged = [entry for entry in entries if _unchanged(current.get(entry.code), entry, settings)]
    pending = [entry for entry in entries if entry not in unchanged]

    refreshed = _refresh_loaded_flags(collection, unchanged, loaded_codes, current)
    indexed = 0
    for batch_number, batch in enumerate(_chunks(pending, settings.batch_size), start=1):
        embeddings = embed_texts(
            [entry.search_text for entry in batch],
            settings,
            input_type="document",
        )
        indexed += _write_embedded_batch(collection, batch, embeddings, loaded_codes, settings)
        print(f"Embedded batch {batch_number}: {indexed}/{len(pending)} documents")

    csv_codes = {entry.code for entry in entries}
    stale = collection.count_documents({"code": {"$nin": list(csv_codes)}})
    index_status = ensure_vector_index(collection, settings)
    return {
        "read": len(entries),
        "indexed": indexed,
        "skipped": len(unchanged),
        "loadedFlagsUpdated": refreshed,
        "stale": stale,
        "index": index_status,
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Index WDI indicator metadata in Atlas Vector Search")
    parser.add_argument("--csv", required=True, type=Path, help="Path to WDISeries.csv")
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    load_project_env()
    mongo_uri = os.getenv("MONGODB_URI")
    database_name = os.getenv("MONGODB_DATABASE", "world-data")
    if not mongo_uri:
        print("MONGODB_URI is not configured", file=sys.stderr)
        return 2
    if not args.csv.is_file():
        print(f"CSV file does not exist: {args.csv}", file=sys.stderr)
        return 2

    client: MongoClient[Any] | None = None
    try:
        settings = VectorSettings.from_environment()
        settings.require_voyage_api_key()
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=10_000)
        result = index_catalogue(client[database_name], args.csv, settings)
    except (VectorConfigurationError, EmbeddingServiceError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Indexing failed: {exc}", file=sys.stderr)
        return 1
    finally:
        if client is not None:
            client.close()

    print(
        "Catalogue indexing complete: "
        f"{result['indexed']} embedded, {result['skipped']} unchanged, "
        f"{result['loadedFlagsUpdated']} loaded flags updated, {result['stale']} stale. "
        f"Index {result['index']}."
    )
    if result["stale"]:
        print("Stale catalogue documents were reported but not deleted.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
