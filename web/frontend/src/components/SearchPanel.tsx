import { FormEvent, useId, useState } from 'react'
import type { SearchResult } from '../types'
import { StatusPanel } from './StatusPanel'

interface SearchPanelProps {
  results: SearchResult[] | null
  resultQuery: string
  loading: boolean
  error: string | null
  onSearch: (query: string, loadedOnly: boolean) => void
  onRetry: () => void
}

export function SearchPanel({
  results,
  resultQuery,
  loading,
  error,
  onSearch,
  onRetry,
}: SearchPanelProps) {
  const [query, setQuery] = useState('')
  const [loadedOnly, setLoadedOnly] = useState(false)
  const hintId = useId()

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const cleanQuery = query.trim()
    if (cleanQuery) onSearch(cleanQuery, loadedOnly)
  }

  return (
    <section className="border-y border-line bg-white" aria-labelledby="semantic-search-title">
      <div className="mx-auto max-w-[1600px] px-5 py-7 sm:px-8 lg:px-12">
        <div className="grid gap-5 lg:grid-cols-[18rem_minmax(0,1fr)] lg:gap-10">
          <div>
            <h2 id="semantic-search-title" className="text-lg font-bold">
              Recherche sémantique
            </h2>
            <p className="mt-2 max-w-[32ch] text-sm leading-relaxed text-muted">
              Décrivez un sujet. Atlas cherche les indicateurs dont la définition s’en approche.
            </p>
          </div>

          <form onSubmit={submit} className="min-w-0">
            <div className="flex flex-col gap-3 sm:flex-row">
              <label htmlFor="semantic-query" className="sr-only">
                Sujet ou question à rechercher
              </label>
              <input
                id="semantic-query"
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Ex. accès des habitants au numérique"
                minLength={2}
                required
                aria-describedby={hintId}
                className="min-h-12 min-w-0 flex-1 rounded-control border border-line bg-white px-4 text-ink placeholder:text-muted focus:border-atlas"
              />
              <button
                type="submit"
                disabled={loading || query.trim().length < 2}
                className="min-h-12 rounded-control bg-atlas px-5 font-bold text-white hover:bg-atlas-deep disabled:cursor-not-allowed disabled:opacity-55"
              >
                {loading ? 'Recherche…' : 'Rechercher'}
              </button>
            </div>
            <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
              <p id={hintId} className="text-xs text-muted">
                Recherche multilingue dans le catalogue des indicateurs.
              </p>
              <label className="flex cursor-pointer items-center gap-2 text-sm text-ink">
                <input
                  type="checkbox"
                  checked={loadedOnly}
                  onChange={(event) => setLoadedOnly(event.target.checked)}
                  className="h-4 w-4 accent-atlas"
                />
                Données locales uniquement
              </label>
            </div>
          </form>
        </div>

        {loading && (
          <div className="mt-6 border-t border-line pt-6">
            <StatusPanel
              kind="loading"
              title="Recherche dans le catalogue"
              message="La requête est transformée en vecteur puis comparée aux définitions indexées."
            />
          </div>
        )}

        {error && !loading && (
          <div className="mt-6 border-t border-line pt-6">
            <StatusPanel
              kind="error"
              title="Recherche indisponible"
              message={error}
              onRetry={onRetry}
            />
          </div>
        )}

        {results && !loading && !error && (
          <div className="search-results-enter mt-7 border-t border-line pt-6">
            <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
              <h3 className="text-lg font-bold">
                Résultats pour « {resultQuery} »
              </h3>
              <span className="text-sm text-muted">
                {results.length} résultat{results.length > 1 ? 's' : ''}
              </span>
            </div>

            {results.length === 0 ? (
              <StatusPanel
                kind="empty"
                title="Aucun indicateur trouvé"
                message="Essayez une formulation plus générale ou désactivez le filtre sur les données locales."
              />
            ) : (
              <ol className="divide-y divide-line border-y border-line">
                {results.map((result) => (
                  <li
                    key={result.code}
                    className="grid gap-3 py-5 md:grid-cols-[minmax(0,1fr)_9rem] md:gap-8"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2 text-xs font-bold">
                        <code className="rounded bg-paper px-2 py-1 text-ink">{result.code}</code>
                        <span className="rounded bg-paper px-2 py-1 text-muted">{result.topic}</span>
                        <span
                          className={`rounded px-2 py-1 ${
                            result.isLoaded ? 'bg-atlas-pale text-atlas-deep' : 'bg-paper text-muted'
                          }`}
                        >
                          {result.isLoaded ? 'Données chargées' : 'Catalogue uniquement'}
                        </span>
                      </div>
                      <h4 className="mt-3 text-base font-bold leading-snug">{result.name}</h4>
                      <p className="mt-2 max-w-[75ch] text-sm leading-relaxed text-muted">
                        {result.definition}
                      </p>
                    </div>
                    <dl className="grid grid-cols-2 gap-3 self-start text-sm md:grid-cols-1">
                      <div>
                        <dt className="text-xs font-bold text-muted">Unité</dt>
                        <dd className="mt-1 text-ink">{result.unit || 'Non renseignée'}</dd>
                      </div>
                      <div>
                        <dt className="text-xs font-bold text-muted">Proximité</dt>
                        <dd className="mt-1 font-bold tabular-nums text-atlas-deep">
                          {(result.score * 100).toLocaleString('fr-FR', {
                            maximumFractionDigits: 1,
                          })}{' '}
                          %
                        </dd>
                      </div>
                    </dl>
                  </li>
                ))}
              </ol>
            )}
          </div>
        )}
      </div>
    </section>
  )
}
