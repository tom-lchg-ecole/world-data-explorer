export type AggregationSlug =
  | 'under-five-mortality'
  | 'digital-divide'
  | 'gdp-life-expectancy'
  | 'renewable-electricity'

export type ChartType = 'bar' | 'line' | 'scatter'

export interface AggregationSummary {
  slug: AggregationSlug
  title: string
  description: string
  unit: string
  period: string
  chartType: ChartType
}

interface AggregationBase {
  title: string
  description: string
  unit: string
  period: string
  methodologyNote: string
}

export interface MortalityDatum {
  country: string
  region: string
  value2000: number
  value2024: number
  variation: number
}

export interface DigitalDivideDatum {
  incomeGroup: string
  year: number
  internetRate: number
}

export interface GdpLifeExpectancyDatum {
  country: string
  region: string
  incomeGroup: string
  gdpPerCapita: number
  lifeExpectancy: number
}

export interface RenewableElectricityDatum {
  country: string
  region: string
  value2000: number
  value2021: number
  variationPoints: number
}

export type DataRow =
  | MortalityDatum
  | DigitalDivideDatum
  | GdpLifeExpectancyDatum
  | RenewableElectricityDatum

export type Aggregation =
  | (AggregationBase & {
      slug: 'under-five-mortality'
      chartType: 'bar'
      data: MortalityDatum[]
    })
  | (AggregationBase & {
      slug: 'digital-divide'
      chartType: 'line'
      data: DigitalDivideDatum[]
    })
  | (AggregationBase & {
      slug: 'gdp-life-expectancy'
      chartType: 'scatter'
      data: GdpLifeExpectancyDatum[]
    })
  | (AggregationBase & {
      slug: 'renewable-electricity'
      chartType: 'bar'
      data: RenewableElectricityDatum[]
    })

export interface VectorSearchRequest {
  query: string
  limit: number
  topic?: string
  loadedOnly?: boolean
}

export interface SearchResult {
  code: string
  name: string
  topic: string
  definition: string
  unit: string
  score: number
  isLoaded: boolean
}

export interface VectorSearchResponse {
  query: string
  results: SearchResult[]
}
