import type {
  Aggregation,
  AggregationSlug,
  AggregationSummary,
  VectorSearchRequest,
  VectorSearchResponse,
} from './types'

const API_ROOT = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status?: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response

  try {
    response = await fetch(`${API_ROOT}${path}`, {
      ...init,
      headers: {
        Accept: 'application/json',
        ...init?.headers,
      },
    })
  } catch {
    throw new ApiError("L'API est injoignable. Vérifiez que le service backend fonctionne.")
  }

  if (!response.ok) {
    let detail = ''
    try {
      const body = (await response.json()) as { detail?: string }
      detail = body.detail ?? ''
    } catch {
      // La réponse peut être vide ou ne pas être du JSON.
    }

    throw new ApiError(
      detail || `La requête a échoué avec le code ${response.status}.`,
      response.status,
    )
  }

  return (await response.json()) as T
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function hasStrings(value: Record<string, unknown>, fields: string[]): boolean {
  return fields.every((field) => typeof value[field] === 'string')
}

function hasNumbers(value: Record<string, unknown>, fields: string[]): boolean {
  return fields.every(
    (field) => typeof value[field] === 'number' && Number.isFinite(value[field]),
  )
}

function incompatibleResponse(): never {
  throw new ApiError("L'API a renvoyé des données dans un format incompatible.")
}

function parseAggregation(payload: unknown): Aggregation {
  if (
    !isRecord(payload) ||
    !hasStrings(payload, [
      'slug',
      'title',
      'description',
      'unit',
      'period',
      'methodologyNote',
      'chartType',
    ]) ||
    !Array.isArray(payload.data)
  ) {
    return incompatibleResponse()
  }

  const knownShape =
    (payload.slug === 'under-five-mortality' && payload.chartType === 'bar') ||
    (payload.slug === 'digital-divide' && payload.chartType === 'line') ||
    (payload.slug === 'gdp-life-expectancy' && payload.chartType === 'scatter') ||
    (payload.slug === 'renewable-electricity' && payload.chartType === 'bar')
  if (!knownShape) return incompatibleResponse()

  const rows = payload.data
  const valid = rows.every((row) => {
    if (!isRecord(row)) return false
    if (payload.slug === 'under-five-mortality' && payload.chartType === 'bar') {
      return (
        hasStrings(row, ['country', 'region']) &&
        hasNumbers(row, ['value2000', 'value2024', 'variation'])
      )
    }
    if (payload.slug === 'digital-divide' && payload.chartType === 'line') {
      return hasStrings(row, ['incomeGroup']) && hasNumbers(row, ['year', 'internetRate'])
    }
    if (payload.slug === 'gdp-life-expectancy' && payload.chartType === 'scatter') {
      return (
        hasStrings(row, ['country', 'region', 'incomeGroup']) &&
        hasNumbers(row, ['gdpPerCapita', 'lifeExpectancy'])
      )
    }
    if (payload.slug === 'renewable-electricity' && payload.chartType === 'bar') {
      return (
        hasStrings(row, ['country', 'region']) &&
        hasNumbers(row, ['value2000', 'value2021', 'variationPoints'])
      )
    }
    return false
  })

  if (!valid) return incompatibleResponse()
  return payload as unknown as Aggregation
}

function parseSummaries(payload: unknown): AggregationSummary[] {
  const items = Array.isArray(payload)
    ? payload
    : isRecord(payload) && Array.isArray(payload.aggregations)
      ? payload.aggregations
      : null
  if (!items) return incompatibleResponse()

  const valid = items.every(
    (item) =>
      isRecord(item) &&
      hasStrings(item, ['slug', 'title', 'description', 'unit', 'period', 'chartType']),
  )
  if (!valid) return incompatibleResponse()
  return items as AggregationSummary[]
}

function parseSearchResponse(payload: unknown): VectorSearchResponse {
  if (!isRecord(payload) || typeof payload.query !== 'string' || !Array.isArray(payload.results)) {
    return incompatibleResponse()
  }
  const valid = payload.results.every(
    (item) =>
      isRecord(item) &&
      hasStrings(item, ['code', 'name', 'topic', 'definition', 'unit']) &&
      hasNumbers(item, ['score']) &&
      typeof item.isLoaded === 'boolean',
  )
  if (!valid) return incompatibleResponse()
  return payload as unknown as VectorSearchResponse
}

export async function getAggregations(signal?: AbortSignal): Promise<AggregationSummary[]> {
  return parseSummaries(await request<unknown>('/aggregations', { signal }))
}

export async function getAggregation(slug: AggregationSlug, signal?: AbortSignal) {
  return parseAggregation(await request<unknown>(`/aggregations/${slug}`, { signal }))
}

export async function vectorSearch(payload: VectorSearchRequest, signal?: AbortSignal) {
  const response = await request<unknown>('/vector-search', {
    method: 'POST',
    signal,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  return parseSearchResponse(response)
}
