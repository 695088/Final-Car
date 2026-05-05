import { useCallback, useEffect, useMemo, useState } from 'react'
import { fetchMarketplaceCoverage } from './api'
import { BestDealPanel } from './components/BestDealPanel'
import { ListingsGrid } from './components/ListingsGrid'
import { CompareView } from './components/CompareView'
import { MissionCard, type MissionFilters } from './components/MissionCard'
import { MarketplaceCoverage } from './components/MarketplaceCoverage'
import { SavedBanner } from './components/SavedBanner'
import { TopNav } from './components/TopNav'
import { useBestDeal } from './hooks/useBestDeal'
import { useCompare } from './hooks/useCompare'
import { useListings } from './hooks/useListings'
import { useWatchlist } from './hooks/useWatchlist'
import type { ListingsParams, MarketplaceMeta } from './types'

function parseRoute(): string {
  const h = window.location.hash.replace(/^#/, '') || '/search'
  return h.startsWith('/') ? h : '/search'
}

const defaultFilters: MissionFilters = {
  q: '',
  max_price: 15000,
  max_mileage: '',
  deal_status: 'all',
  sort: 'best_deal',
  seller_type: '',
}

function App() {
  const [route, setRoute] = useState(parseRoute)
  const [filters, setFilters] = useState<MissionFilters>(defaultFilters)
  const [marketplaceSelected, setMarketplaceSelected] = useState<string | null>(null)
  const [showSavedOnly, setShowSavedOnly] = useState(false)
  const [coverage, setCoverage] = useState<MarketplaceMeta[]>([])

  const { keys: watchKeys, toggle: toggleWatch, count: savedCount } = useWatchlist()
  const { keys: compareKeys, toggle: toggleCompare, clear: clearCompare } = useCompare()

  useEffect(() => {
    if (!window.location.hash) {
      window.location.hash = '#/search'
    }
    const onHash = () => setRoute(parseRoute())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  useEffect(() => {
    fetchMarketplaceCoverage()
      .then((d) => setCoverage(d.marketplaces))
      .catch(() => setCoverage([]))
  }, [route])

  const listParams: ListingsParams = useMemo(() => {
    const watchlistOnly = route === '/watchlist' || showSavedOnly
    return {
      q: filters.q || undefined,
      max_price: filters.max_price === '' ? undefined : Number(filters.max_price),
      max_mileage: filters.max_mileage === '' ? undefined : Number(filters.max_mileage),
      deal_status: filters.deal_status === 'all' ? undefined : filters.deal_status,
      sort: filters.sort,
      seller_type: filters.seller_type || undefined,
      marketplace: marketplaceSelected ? [marketplaceSelected] : undefined,
      watchlist_only: watchlistOnly,
    }
  }, [filters, marketplaceSelected, route, showSavedOnly])

  const { listings, count, loading, error } = useListings(listParams)
  const { best, loading: bestLoading } = useBestDeal(
    {
      q: listParams.q,
      max_price: listParams.max_price,
      max_mileage: listParams.max_mileage,
      deal_status: listParams.deal_status,
      seller_type: listParams.seller_type,
      marketplace: listParams.marketplace,
      watchlist_only: listParams.watchlist_only,
    },
    400,
  )

  const watchSet = useMemo(() => new Set(watchKeys), [watchKeys])

  const onNavigate = useCallback((href: string) => {
    const clean = href.replace(/^#\/?/, '').replace(/^\//, '')
    window.location.hash = `#/${clean || 'search'}`
  }, [])

  const changeFilters = useCallback((p: Partial<MissionFilters>) => {
    setFilters((f) => ({ ...f, ...p }))
  }, [])

  const resetFilters = useCallback(() => {
    setFilters(defaultFilters)
    setMarketplaceSelected(null)
  }, [])

  const onMarketplaceToggle = useCallback((id: string) => {
    setMarketplaceSelected((m) => (m === id ? null : id))
  }, [])

  return (
    <div className="min-h-screen pb-16">
      <TopNav route={route} savedCount={savedCount} onNavigate={onNavigate} />

      <SavedBanner
        count={count}
        active={showSavedOnly && route === '/search'}
        onShowAll={() => setShowSavedOnly(false)}
      />

      {route === '/compare' && (
        <div className="mx-auto max-w-[1200px] px-4 pt-8 md:px-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <p className="m-0 text-body text-medium-gray">
              {compareKeys.length} / 3 selected
            </p>
            <button
              type="button"
              onClick={clearCompare}
              className="text-caption font-medium text-radiant-violet"
            >
              Clear compare
            </button>
          </div>
          <CompareView keys={compareKeys} />
        </div>
      )}

      {(route === '/search' || route === '/watchlist') && (
        <main className="mx-auto max-w-[1200px] px-4 pt-8 md:px-6">
          {route === '/watchlist' && (
            <div className="mb-6 flex items-center justify-between">
              <h1 className="m-0 text-heading-lg font-semibold text-slate-ink">Watchlist</h1>
              <button
                type="button"
                onClick={() => onNavigate('#/search')}
                className="text-caption font-medium text-radiant-violet"
              >
                Back to search
              </button>
            </div>
          )}

          {route === '/search' && (
            <div className="mb-4 flex items-center justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowSavedOnly((s) => !s)}
                className={`rounded-[9999px] border px-4 py-1.5 text-caption font-medium ${
                  showSavedOnly ? 'border-radiant-violet bg-whisper-purple text-slate-ink' : 'border-light-gray bg-canvas-white text-medium-gray'
                }`}
              >
                {showSavedOnly ? 'Showing saved only' : 'View saved only'}
              </button>
            </div>
          )}

          <div className="grid gap-8 lg:grid-cols-[1fr_1.05fr]">
            <MissionCard
              filters={filters}
              onChange={changeFilters}
              onScan={() => {}}
              onReset={resetFilters}
            />
            <BestDealPanel best={best} loading={bestLoading} />
          </div>

          <MarketplaceCoverage items={coverage} selected={marketplaceSelected} onToggle={onMarketplaceToggle} />

          <section className="mt-10">
            <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
              <h2 className="m-0 text-heading font-semibold text-slate-ink">
                Results <span className="text-medium-gray font-normal">({count})</span>
              </h2>
            </div>
            <ListingsGrid
              listings={listings}
              loading={loading}
              error={error}
              watchlistedKeys={watchSet}
              compareKeys={compareKeys}
              onToggleWatch={toggleWatch}
              onToggleCompare={toggleCompare}
            />
          </section>
        </main>
      )}
    </div>
  )
}

export default App
