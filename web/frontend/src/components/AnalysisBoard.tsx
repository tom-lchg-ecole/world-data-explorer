import type { Aggregation } from '../types'
import { AggregationChart } from './AggregationChart'
import { DataTable } from './DataTable'
import { StatusPanel } from './StatusPanel'

interface AnalysisBoardProps {
  aggregation: Aggregation | null
  loading: boolean
  error: string | null
  onRetry: () => void
}

export function AnalysisBoard({ aggregation, loading, error, onRetry }: AnalysisBoardProps) {
  if (loading) {
    return (
      <section className="rounded-board bg-white p-6 sm:p-10" aria-label="Analyse en chargement">
        <StatusPanel
          kind="loading"
          title="Calcul de l’analyse"
          message="Le backend exécute l’agrégation sur les observations MongoDB Atlas."
        />
      </section>
    )
  }

  if (error) {
    return (
      <section className="rounded-board bg-white p-6 sm:p-10" aria-label="Erreur de l’analyse">
        <StatusPanel
          kind="error"
          title="Impossible de charger l’analyse"
          message={error}
          onRetry={onRetry}
        />
      </section>
    )
  }

  if (!aggregation) return null

  const rows = aggregation.data

  return (
    <section className="min-w-0 rounded-board bg-white p-5 sm:p-8 xl:p-10" aria-labelledby="analysis-title">
      <header className="grid gap-5 border-b border-line pb-7 xl:grid-cols-[minmax(0,1fr)_16rem] xl:gap-10">
        <div>
          <h2
            id="analysis-title"
            className="max-w-[22ch] text-[clamp(1.65rem,3vw,2.6rem)] font-bold leading-[1.08] tracking-[-0.025em] text-ink"
          >
            {aggregation.title}
          </h2>
          <p className="mt-4 max-w-[70ch] leading-relaxed text-muted">{aggregation.description}</p>
        </div>
        <dl className="grid grid-cols-2 gap-x-5 gap-y-4 self-start xl:grid-cols-1">
          <div>
            <dt className="text-xs font-bold text-muted">Unité</dt>
            <dd className="mt-1 font-bold text-ink">{aggregation.unit}</dd>
          </div>
          <div>
            <dt className="text-xs font-bold text-muted">Période</dt>
            <dd className="mt-1 font-bold text-ink">{aggregation.period}</dd>
          </div>
        </dl>
      </header>

      {rows.length === 0 ? (
        <div className="pt-8">
          <StatusPanel
            kind="empty"
            title="Aucune donnée à afficher"
            message="L’agrégation a répondu, mais aucune observation ne respecte ses critères."
            onRetry={onRetry}
          />
        </div>
      ) : (
        <>
          <div className="mt-7 overflow-x-auto" tabIndex={0} aria-label="Graphique défilable horizontalement">
            <AggregationChart aggregation={aggregation} />
          </div>

          <aside className="mt-5 border-t border-line pt-5" aria-labelledby="methodology-title">
            <h3 id="methodology-title" className="text-sm font-bold text-ink">
              Note méthodologique
            </h3>
            <p className="mt-2 max-w-[75ch] text-sm leading-relaxed text-muted">
              {aggregation.methodologyNote}
            </p>
          </aside>

          <DataTable rows={rows} />
        </>
      )}
    </section>
  )
}
