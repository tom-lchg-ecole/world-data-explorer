"""Schemas des quatre analyses MongoDB."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

AggregationSlug = Literal[
    "under-five-mortality",
    "digital-divide",
    "gdp-life-expectancy",
    "renewable-electricity",
]
ChartType = Literal["bar", "line", "scatter"]


class ApiModel(BaseModel):
    """Base stricte partagee par les reponses."""

    model_config = ConfigDict(extra="forbid")


class AggregationSummary(ApiModel):
    slug: AggregationSlug
    title: str
    description: str
    unit: str
    period: str
    chartType: ChartType


class MortalityDatum(ApiModel):
    country: str
    region: str
    value2000: float
    value2024: float
    variation: float


class DigitalDivideDatum(ApiModel):
    incomeGroup: str
    year: int
    internetRate: float


class GdpLifeExpectancyDatum(ApiModel):
    country: str
    region: str
    incomeGroup: str
    gdpPerCapita: float
    lifeExpectancy: float


class RenewableElectricityDatum(ApiModel):
    country: str
    region: str
    value2000: float
    value2021: float
    variationPoints: float


AggregationDatum = (
    MortalityDatum
    | DigitalDivideDatum
    | GdpLifeExpectancyDatum
    | RenewableElectricityDatum
)


class AggregationDetail(AggregationSummary):
    methodologyNote: str
    data: list[AggregationDatum]
