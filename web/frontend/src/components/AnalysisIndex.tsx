import type { AggregationSlug, AggregationSummary } from '../types'

const fallbackLabels: Record<AggregationSlug, string> = {
  'under-five-mortality': 'Mortalité avant cinq ans',
  'digital-divide': 'Fracture numérique',
  'gdp-life-expectancy': 'PIB et espérance de vie',
  'renewable-electricity': 'Électricité renouvelable',
}

const aggregationOrder = Object.keys(fallbackLabels) as AggregationSlug[]

interface AnalysisIndexProps {
  aggregations: AggregationSummary[]
  selected: AggregationSlug
  loading: boolean
  error: string | null
  onSelect: (slug: AggregationSlug) => void
  onRetry: () => void
}

export function AnalysisIndex({
  aggregations,
  selected,
  loading,
  error,
  onSelect,
  onRetry,
}: AnalysisIndexProps) {
  const bySlug = new Map(aggregations.map((item) => [item.slug, item]))

  return (
    <aside aria-labelledby="analysis-index-title">
      <div className="mb-4 flex items-baseline justify-between gap-3">
        <h2 id="analysis-index-title" className="text-sm font-bold">
          Index des analyses
        </h2>
        <span className="text-xs text-muted">4 analyses prévues</span>
      </div>

      <label htmlFor="analysis-select" className="sr-only">
        Choisir une analyse
      </label>
      <select
        id="analysis-select"
        value={selected}
        onChange={(event) => onSelect(event.target.value as AggregationSlug)}
        className="min-h-12 w-full rounded-control border border-line bg-white px-4 text-ink lg:hidden"
      >
        {aggregationOrder.map((slug) => (
          <option key={slug} value={slug}>
            {bySlug.get(slug)?.title ?? fallbackLabels[slug]}
          </option>
        ))}
      </select>

      <nav className="hidden lg:block" aria-label="Analyses disponibles">
        <ol className="border-t border-line">
          {aggregationOrder.map((slug, index) => {
            const active = selected === slug
            return (
              <li key={slug} className="border-b border-line">
                <button
                  type="button"
                  onClick={() => onSelect(slug)}
                  aria-current={active ? 'page' : undefined}
                  className={`grid w-full grid-cols-[2rem_1fr] gap-3 rounded-control px-3 py-4 text-left transition-colors ${
                    active
                      ? 'bg-atlas-pale text-ink'
                      : 'text-muted hover:bg-white hover:text-ink'
                  }`}
                >
                  <span className={`text-xs font-bold ${active ? 'text-atlas' : ''}`}>
                    {String(index + 1).padStart(2, '0')}
                  </span>
                  <span className="font-bold leading-snug">
                    {bySlug.get(slug)?.title ?? fallbackLabels[slug]}
                  </span>
                </button>
              </li>
            )
          })}
        </ol>
      </nav>

      {loading && (
        <p className="mt-4 text-sm text-muted" role="status">
          Chargement de l’index…
        </p>
      )}
      {error && (
        <div className="mt-4 text-sm text-danger" role="alert">
          <p>{error}</p>
          <button type="button" onClick={onRetry} className="mt-2 font-bold underline">
            Recharger l’index
          </button>
        </div>
      )}
    </aside>
  )
}
