import type { Listing } from '../types'
import { ListingCard } from './ListingCard'

export function ListingsGrid({
  listings,
  loading,
  error,
  watchlistedKeys,
  compareKeys,
  onToggleWatch,
  onToggleCompare,
}: {
  listings: Listing[]
  loading: boolean
  error: string | null
  watchlistedKeys: Set<string>
  compareKeys: string[]
  onToggleWatch: (key: string) => void
  onToggleCompare: (key: string) => void
}) {
  if (loading && listings.length === 0) {
    return <p className="text-medium-gray">Scanning marketplaces…</p>
  }
  if (error) {
    return <p className="text-accent-pink">{error}</p>
  }
  if (!listings.length) {
    return (
      <p className="rounded-[var(--radius-2xl)] border border-dashed border-light-gray bg-canvas-white/60 p-8 text-center text-medium-gray">
        No listings match your filters.
      </p>
    )
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {listings.map((li) => (
        <ListingCard
          key={li.key}
          listing={li}
          watchlisted={watchlistedKeys.has(li.key)}
          compareChecked={compareKeys.includes(li.key)}
          onToggleWatch={() => onToggleWatch(li.key)}
          onToggleCompare={() => onToggleCompare(li.key)}
        />
      ))}
    </div>
  )
}
