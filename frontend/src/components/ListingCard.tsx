import type { Listing } from '../types'
import { DealScoreBadge } from './DealScoreBadge'
import { MarketplaceChip } from './MarketplaceChip'
import { RedFlagBadge } from './RedFlagBadge'

const SHORT: Record<string, string> = {
  facebook: 'FB',
  offerup: 'OU',
  craigslist: 'CL',
  autotrader: 'AT',
  carscom: 'C',
  cargurus: 'CG',
}

export function ListingCard({
  listing,
  watchlisted,
  compareChecked,
  onToggleWatch,
  onToggleCompare,
}: {
  listing: Listing
  watchlisted: boolean
  compareChecked: boolean
  onToggleWatch: () => void
  onToggleCompare: () => void
}) {
  const img = listing.images?.[0]
  const deal = listing.deal
  const flags = listing.red_flags ?? []
  const short = SHORT[listing.source] ?? listing.source.slice(0, 2).toUpperCase()

  return (
    <article className="flex flex-col overflow-hidden rounded-[var(--radius-2xl)] border border-light-gray bg-canvas-white shadow-subtle-2 transition-shadow hover:shadow-subtle-3">
      <div className="relative h-44 bg-[#fafafa]">
        {img ? (
          <img src={img} alt="" className="h-full w-full object-cover" loading="lazy" />
        ) : (
          <div className="flex h-full items-center justify-center text-muted-gray">No image</div>
        )}
        <div className="absolute right-2 top-2 flex gap-1">
          <button
            type="button"
            onClick={onToggleWatch}
            className="rounded-full bg-white/90 p-2 text-lg shadow-subtle"
            aria-label={watchlisted ? 'Remove from watchlist' : 'Save to watchlist'}
          >
            {watchlisted ? '♥' : '♡'}
          </button>
        </div>
      </div>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <MarketplaceChip source={listing.source} short={short} />
          {listing.sample && (
            <span className="rounded-[9999px] bg-warning-yellow/30 px-2 py-0.5 text-caption text-medium-gray">Sample</span>
          )}
        </div>
        <h3 className="m-0 line-clamp-2 text-heading-sm font-semibold text-slate-ink">{listing.title || 'Untitled listing'}</h3>
        <p className="m-0 text-heading font-bold text-slate-ink">${listing.price?.toLocaleString() ?? '—'}</p>
        <p className="m-0 text-caption text-medium-gray">
          {listing.year ?? '—'} · {listing.odometer_miles != null ? `${listing.odometer_miles.toLocaleString()} mi` : 'Mileage N/A'}
          {listing.location ? ` · ${listing.location}` : ''}
        </p>
        {deal?.label && <DealScoreBadge label={deal.label} />}
        {flags.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {flags.slice(0, 3).map((f) => (
              <RedFlagBadge key={f.code + f.label} flag={f} />
            ))}
            {flags.length > 3 && <span className="text-caption text-muted-gray">+{flags.length - 3} more</span>}
          </div>
        )}
        <div className="mt-auto flex flex-wrap items-center gap-2 pt-2">
          <label className="inline-flex cursor-pointer items-center gap-2 text-caption text-medium-gray">
            <input type="checkbox" checked={compareChecked} onChange={onToggleCompare} className="rounded border-light-gray" />
            Compare
          </label>
          <a href={listing.url} target="_blank" rel="noreferrer" className="ml-auto text-caption font-semibold text-radiant-violet">
            Open →
          </a>
        </div>
      </div>
    </article>
  )
}
