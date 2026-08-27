/*
THESIS: Un registre statistique à consulter, pas un tableau de bord de cartes interchangeables.
OWN-WORLD: Papier froid, encre vert-noir, traits minéraux, vert Atlas fonctionnel, index numéroté et grande planche blanche.
STORY: L’utilisateur formule d’abord un sujet, repère les indicateurs proches, puis choisit une analyse et vérifie données, unité, période et limite.
FIRST VIEWPORT: Titre compact en haut, recherche sémantique sur toute la largeur, puis index de 18rem à gauche et graphique dominant à droite. L’action principale se trouve au bout du champ de recherche.
FORM: Registre statistique international, première direction retenue, monde visuel déjà fixé par DESIGN.md, sans tirage de concept requis.
*/
import { useCallback, useEffect, useRef, useState } from 'react'
import { getAggregation, getAggregations, vectorSearch } from './api'
import { AnalysisBoard } from './components/AnalysisBoard'
import { AnalysisIndex } from './components/AnalysisIndex'
import { SearchPanel } from './components/SearchPanel'
import type {
  Aggregation,
  AggregationSlug,
  AggregationSummary,
  SearchResult,
  VectorSearchRequest,
} from './types'

const initialSlug: AggregationSlug = 'under-five-mortality'

function errorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : 'Une erreur inattendue a interrompu la requête.'
}

export default function App() {
  const [selectedSlug, setSelectedSlug] = useState<AggregationSlug>(initialSlug)
  const [aggregation, setAggregation] = useState<Aggregation | null>(null)
  const [aggregationLoading, setAggregationLoading] = useState(true)
  const [aggregationError, setAggregationError] = useState<string | null>(null)
  const [aggregationReload, setAggregationReload] = useState(0)

  const [aggregationIndex, setAggregationIndex] = useState<AggregationSummary[]>([])
  const [indexLoading, setIndexLoading] = useState(true)
  const [indexError, setIndexError] = useState<string | null>(null)
  const [indexReload, setIndexReload] = useState(0)

  const [searchResults, setSearchResults] = useState<SearchResult[] | null>(null)
  const [resultQuery, setResultQuery] = useState('')
  const [searchLoading, setSearchLoading] = useState(false)
  const [searchError, setSearchError] = useState<string | null>(null)
  const lastSearch = useRef<VectorSearchRequest | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    let active = true

    getAggregations(controller.signal)
      .then((items) => {
        if (active) setAggregationIndex(items)
      })
      .catch((error: unknown) => {
        if (active) setIndexError(errorMessage(error))
      })
      .finally(() => {
        if (active) setIndexLoading(false)
      })

    return () => {
      active = false
      controller.abort()
    }
  }, [indexReload])

  useEffect(() => {
    const controller = new AbortController()
    let active = true

    getAggregation(selectedSlug, controller.signal)
      .then((payload) => {
        if (active) setAggregation(payload)
      })
      .catch((error: unknown) => {
        if (active) setAggregationError(errorMessage(error))
      })
      .finally(() => {
        if (active) setAggregationLoading(false)
      })

    return () => {
      active = false
      controller.abort()
    }
  }, [selectedSlug, aggregationReload])

  const runSearch = useCallback(async (payload: VectorSearchRequest) => {
    lastSearch.current = payload
    setSearchLoading(true)
    setSearchError(null)
    setSearchResults(null)

    try {
      const response = await vectorSearch(payload)
      setSearchResults(response.results)
      setResultQuery(response.query)
    } catch (error) {
      setSearchError(errorMessage(error))
    } finally {
      setSearchLoading(false)
    }
  }, [])

  function handleSearch(query: string, loadedOnly: boolean) {
    void runSearch({ query, limit: 5, loadedOnly })
  }

  function retrySearch() {
    if (lastSearch.current) void runSearch(lastSearch.current)
  }

  function selectAggregation(slug: AggregationSlug) {
    setAggregationLoading(true)
    setAggregationError(null)
    setAggregation(null)
    setSelectedSlug(slug)
  }

  function retryAggregation() {
    setAggregationLoading(true)
    setAggregationError(null)
    setAggregation(null)
    setAggregationReload((value) => value + 1)
  }

  function retryIndex() {
    setIndexLoading(true)
    setIndexError(null)
    setIndexReload((value) => value + 1)
  }

  return (
    <div className="min-h-screen bg-paper text-ink">
      <a
        href="#analysis-board"
        className="fixed left-4 top-3 z-50 -translate-y-20 rounded-control bg-ink px-4 py-3 font-bold text-white focus:translate-y-0"
      >
        Aller à l’analyse
      </a>

      <header className="mx-auto max-w-[1600px] px-5 pb-8 pt-8 sm:px-8 lg:px-12 lg:pb-10 lg:pt-11">
        <div className="flex flex-col justify-between gap-6 border-b border-line pb-7 sm:flex-row sm:items-end">
          <div>
            <p className="mb-3 text-sm font-bold text-atlas-deep">World Development Indicators</p>
            <h1 className="max-w-[12ch] text-[clamp(2.35rem,6vw,4.75rem)] font-bold leading-[0.98] tracking-[-0.035em] text-ink">
              World Data Explorer
            </h1>
          </div>
          <p className="max-w-[38ch] text-sm leading-relaxed text-muted sm:text-right">
            Quatre analyses calculées depuis MongoDB Atlas, avec leurs unités et leurs limites.
          </p>
        </div>
      </header>

      <SearchPanel
        results={searchResults}
        resultQuery={resultQuery}
        loading={searchLoading}
        error={searchError}
        onSearch={handleSearch}
        onRetry={retrySearch}
      />

      <main
        id="analysis-board"
        className="mx-auto grid max-w-[1600px] scroll-mt-5 gap-7 px-5 py-8 sm:px-8 lg:grid-cols-[18rem_minmax(0,1fr)] lg:gap-10 lg:px-12 lg:py-10"
      >
        <AnalysisIndex
          aggregations={aggregationIndex}
          selected={selectedSlug}
          loading={indexLoading}
          error={indexError}
          onSelect={selectAggregation}
          onRetry={retryIndex}
        />
        <AnalysisBoard
          aggregation={aggregation}
          loading={aggregationLoading}
          error={aggregationError}
          onRetry={retryAggregation}
        />
      </main>

      <footer className="mx-auto max-w-[1600px] px-5 pb-8 sm:px-8 lg:px-12">
        <div className="border-t border-line py-5 text-xs leading-relaxed text-muted">
          Source : World Development Indicators. Les analyses sont descriptives et ne prouvent pas
          de relation causale.
        </div>
      </footer>
    </div>
  )
}
