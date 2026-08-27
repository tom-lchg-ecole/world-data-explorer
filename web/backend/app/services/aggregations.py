"""Pipelines MongoDB et transformation des resultats analytiques."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from bson.decimal128 import Decimal128
from pymongo.database import Database
from pymongo.errors import PyMongoError

from ..models.aggregations import (
    AggregationDatum,
    AggregationDetail,
    AggregationSlug,
    AggregationSummary,
    DigitalDivideDatum,
    GdpLifeExpectancyDatum,
    MortalityDatum,
    RenewableElectricityDatum,
)


class AggregationQueryError(RuntimeError):
    """Erreur Atlas renvoyee pendant une analyse."""


@dataclass(frozen=True, slots=True)
class AggregationDefinition:
    slug: AggregationSlug
    title: str
    description: str
    unit: str
    period: str
    methodology_note: str
    chart_type: str
    pipeline: list[dict[str, Any]]
    mapper: Callable[[dict[str, Any]], AggregationDatum]
    faceted: bool = False

    def summary(self) -> AggregationSummary:
        return AggregationSummary(
            slug=self.slug,
            title=self.title,
            description=self.description,
            unit=self.unit,
            period=self.period,
            chartType=self.chart_type,
        )


def _number(value: object) -> float:
    if isinstance(value, Decimal128):
        return float(value.to_decimal())
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    raise ValueError(f"Valeur numerique MongoDB invalide: {value!r}")


def _mortality(document: dict[str, Any]) -> MortalityDatum:
    return MortalityDatum(
        country=document["country"],
        region=document["region"],
        value2000=_number(document["value2000"]),
        value2024=_number(document["value2024"]),
        variation=_number(document["variation"]),
    )


def _digital_divide(document: dict[str, Any]) -> DigitalDivideDatum:
    return DigitalDivideDatum(
        incomeGroup=document["incomeGroup"],
        year=document["year"],
        internetRate=_number(document["internetRate"]),
    )


def _gdp_life_expectancy(document: dict[str, Any]) -> GdpLifeExpectancyDatum:
    return GdpLifeExpectancyDatum(
        country=document["country"],
        region=document["region"],
        incomeGroup=document["incomeGroup"],
        gdpPerCapita=_number(document["gdpPerCapita"]),
        lifeExpectancy=_number(document["lifeExpectancy"]),
    )


def _renewable(document: dict[str, Any]) -> RenewableElectricityDatum:
    return RenewableElectricityDatum(
        country=document["country"],
        region=document["region"],
        value2000=_number(document["value2000"]),
        value2021=_number(document["value2021"]),
        variationPoints=_number(document["variationPoints"]),
    )


MORTALITY_PIPELINE: list[dict[str, Any]] = [
    {"$match": {"indicatorCode": "SH.DYN.MORT"}},
    {"$unwind": "$values"},
    {
        "$match": {
            "$or": [{"values.year": 2000}, {"values.year": 2024}],
            "values.value": {"$ne": None},
        }
    },
    {
        "$group": {
            "_id": "$countryCode",
            "m": {"$push": {"y": "$values.year", "v": "$values.value"}},
        }
    },
    {
        "$project": {
            "a": {
                "$arrayElemAt": [
                    {
                        "$filter": {
                            "input": "$m",
                            "as": "x",
                            "cond": {"$eq": ["$$x.y", 2000]},
                        }
                    },
                    0,
                ]
            },
            "b": {
                "$arrayElemAt": [
                    {
                        "$filter": {
                            "input": "$m",
                            "as": "x",
                            "cond": {"$eq": ["$$x.y", 2024]},
                        }
                    },
                    0,
                ]
            },
        }
    },
    {"$match": {"a": {"$ne": None}, "b": {"$ne": None}}},
    {"$project": {"a": 1, "b": 1, "variation": {"$subtract": ["$a.v", "$b.v"]}}},
    {"$lookup": {"from": "countries", "localField": "_id", "foreignField": "_id", "as": "c"}},
    {"$unwind": "$c"},
    {"$match": {"c.region": {"$nin": ["", None]}}},
    {"$sort": {"variation": -1}},
    {"$limit": 20},
    {
        "$project": {
            "_id": 0,
            "country": "$c.name",
            "region": "$c.region",
            "value2000": "$a.v",
            "value2024": "$b.v",
            "variation": 1,
        }
    },
]

DIGITAL_DIVIDE_PIPELINE: list[dict[str, Any]] = [
    {"$match": {"indicatorCode": {"$in": ["IT.NET.USER.ZS", "SP.POP.TOTL"]}}},
    {"$unwind": "$values"},
    {"$match": {"values.year": {"$in": [2000, 2010, 2020, 2024]}, "values.value": {"$ne": None}}},
    {
        "$group": {
            "_id": {"country": "$countryCode", "year": "$values.year"},
            "m": {"$push": {"ind": "$indicatorCode", "v": "$values.value"}},
        }
    },
    {
        "$project": {
            "_id": 1,
            "internet": {
                "$arrayElemAt": [
                    {"$filter": {"input": "$m", "as": "x", "cond": {"$eq": ["$$x.ind", "IT.NET.USER.ZS"]}}},
                    0,
                ]
            },
            "population": {
                "$arrayElemAt": [
                    {"$filter": {"input": "$m", "as": "x", "cond": {"$eq": ["$$x.ind", "SP.POP.TOTL"]}}},
                    0,
                ]
            },
        }
    },
    {"$match": {"internet": {"$ne": None}, "population": {"$ne": None}, "population.v": {"$gt": 0}}},
    {"$lookup": {"from": "countries", "localField": "_id.country", "foreignField": "_id", "as": "c"}},
    {"$unwind": "$c"},
    {"$match": {"c.region": {"$nin": ["", None]}, "c.incomeGroup": {"$nin": ["", None]}}},
    {
        "$group": {
            "_id": {"incomeGroup": "$c.incomeGroup", "year": "$_id.year"},
            "populationTotale": {"$sum": "$population.v"},
            "tauxPondere": {"$sum": {"$multiply": ["$internet.v", "$population.v"]}},
        }
    },
    {"$match": {"populationTotale": {"$gt": 0}}},
    {
        "$project": {
            "_id": 0,
            "incomeGroup": "$_id.incomeGroup",
            "year": "$_id.year",
            "internetRate": {"$divide": ["$tauxPondere", "$populationTotale"]},
        }
    },
    {"$sort": {"year": 1, "incomeGroup": 1}},
]

GDP_LIFE_EXPECTANCY_PIPELINE: list[dict[str, Any]] = [
    {"$match": {"indicatorCode": {"$in": ["NY.GDP.PCAP.CD", "SP.DYN.LE00.IN"]}}},
    {"$unwind": "$values"},
    {"$match": {"values.year": 2024, "values.value": {"$ne": None}}},
    {
        "$group": {
            "_id": "$countryCode",
            "m": {"$push": {"ind": "$indicatorCode", "v": "$values.value"}},
        }
    },
    {
        "$project": {
            "gdp": {
                "$arrayElemAt": [
                    {"$filter": {"input": "$m", "as": "x", "cond": {"$eq": ["$$x.ind", "NY.GDP.PCAP.CD"]}}},
                    0,
                ]
            },
            "vie": {
                "$arrayElemAt": [
                    {"$filter": {"input": "$m", "as": "x", "cond": {"$eq": ["$$x.ind", "SP.DYN.LE00.IN"]}}},
                    0,
                ]
            },
        }
    },
    {"$match": {"gdp": {"$ne": None}, "vie": {"$ne": None}}},
    {"$lookup": {"from": "countries", "localField": "_id", "foreignField": "_id", "as": "c"}},
    {"$unwind": "$c"},
    {"$match": {"c.region": {"$nin": ["", None]}, "c.incomeGroup": {"$nin": ["", None]}}},
    {
        "$project": {
            "_id": 0,
            "country": "$c.name",
            "region": "$c.region",
            "incomeGroup": "$c.incomeGroup",
            "gdpPerCapita": "$gdp.v",
            "lifeExpectancy": "$vie.v",
        }
    },
    {"$sort": {"region": 1, "country": 1}},
]

RENEWABLE_ELECTRICITY_PIPELINE: list[dict[str, Any]] = [
    {"$match": {"indicatorCode": "EG.ELC.RNEW.ZS"}},
    {"$unwind": "$values"},
    {
        "$match": {
            "$or": [{"values.year": 2000}, {"values.year": 2021}],
            "values.value": {"$ne": None},
        }
    },
    {
        "$group": {
            "_id": "$countryCode",
            "m": {"$push": {"y": "$values.year", "v": "$values.value"}},
        }
    },
    {
        "$project": {
            "v2000": {
                "$arrayElemAt": [
                    {"$filter": {"input": "$m", "as": "x", "cond": {"$eq": ["$$x.y", 2000]}}},
                    0,
                ]
            },
            "v2021": {
                "$arrayElemAt": [
                    {"$filter": {"input": "$m", "as": "x", "cond": {"$eq": ["$$x.y", 2021]}}},
                    0,
                ]
            },
        }
    },
    {"$match": {"v2000": {"$ne": None}, "v2021": {"$ne": None}}},
    {"$lookup": {"from": "countries", "localField": "_id", "foreignField": "_id", "as": "c"}},
    {"$unwind": "$c"},
    {"$match": {"c.region": {"$nin": ["", None]}}},
    {
        "$project": {
            "_id": 0,
            "country": "$c.name",
            "region": "$c.region",
            "value2000": "$v2000.v",
            "value2021": "$v2021.v",
            "variationPoints": {"$subtract": ["$v2021.v", "$v2000.v"]},
        }
    },
    {
        "$facet": {
            "increases": [{"$sort": {"variationPoints": -1}}, {"$limit": 10}],
            "decreases": [{"$sort": {"variationPoints": 1}}, {"$limit": 10}],
        }
    },
]


DEFINITIONS: tuple[AggregationDefinition, ...] = (
    AggregationDefinition(
        slug="under-five-mortality",
        title="Mortalité avant cinq ans",
        description="Les 20 pays ayant enregistré les plus fortes baisses entre 2000 et 2024.",
        unit="Décès pour 1 000 naissances vivantes",
        period="2000-2024",
        methodology_note="La variation correspond à la valeur 2000 moins la valeur 2024. Les estimations peuvent être révisées et certaines années sont absentes.",
        chart_type="bar",
        pipeline=MORTALITY_PIPELINE,
        mapper=_mortality,
    ),
    AggregationDefinition(
        slug="digital-divide",
        title="Fracture numérique par revenu",
        description="Le taux d'utilisation d'Internet par groupe de revenus pour quatre années de référence.",
        unit="Pourcentage de la population",
        period="2000, 2010, 2020 et 2024",
        methodology_note="Chaque moyenne est pondérée par la population. Les changements de classification des revenus et la couverture inégale limitent les comparaisons.",
        chart_type="line",
        pipeline=DIGITAL_DIVIDE_PIPELINE,
        mapper=_digital_divide,
    ),
    AggregationDefinition(
        slug="gdp-life-expectancy",
        title="PIB et espérance de vie",
        description="Association entre le PIB par habitant et l'espérance de vie en 2024.",
        unit="Dollars courants et années",
        period="2024",
        methodology_note="Le PIB doit être affiché sur une échelle logarithmique. Le taux de change influe sur le PIB courant et cette association ne prouve pas une causalité.",
        chart_type="scatter",
        pipeline=GDP_LIFE_EXPECTANCY_PIPELINE,
        mapper=_gdp_life_expectancy,
    ),
    AggregationDefinition(
        slug="renewable-electricity",
        title="Électricité renouvelable",
        description="Les dix plus fortes hausses et les dix plus fortes baisses entre 2000 et 2021.",
        unit="Points de pourcentage",
        period="2000-2021",
        methodology_note="La variation soustrait la part de 2000 à celle de 2021. Une hausse de 20 % à 35 % vaut 15 points de pourcentage.",
        chart_type="bar",
        pipeline=RENEWABLE_ELECTRICITY_PIPELINE,
        mapper=_renewable,
        faceted=True,
    ),
)

DEFINITIONS_BY_SLUG = {definition.slug: definition for definition in DEFINITIONS}


def list_aggregations() -> list[AggregationSummary]:
    """Retourne le catalogue dans l'ordre de la documentation."""

    return [definition.summary() for definition in DEFINITIONS]


def run_aggregation(database: Database[dict[str, Any]], slug: AggregationSlug) -> AggregationDetail:
    """Execute une analyse et valide chaque document renvoye."""

    definition = DEFINITIONS_BY_SLUG[slug]
    try:
        documents = list(database.observations.aggregate(definition.pipeline))
    except PyMongoError as exc:
        raise AggregationQueryError(str(exc)) from exc

    if definition.faceted:
        facet = documents[0] if documents else {}
        documents = [*facet.get("increases", []), *facet.get("decreases", [])]

    try:
        data = [definition.mapper(document) for document in documents]
    except (KeyError, TypeError, ValueError) as exc:
        raise AggregationQueryError("Atlas a renvoye un resultat incompatible avec le schema attendu") from exc

    return AggregationDetail(
        **definition.summary().model_dump(),
        methodologyNote=definition.methodology_note,
        data=data,
    )
