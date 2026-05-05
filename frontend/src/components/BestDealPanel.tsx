import type { Listing } from '../types'
import { DealScoreBadge } from './DealScoreBadge'
import { MarketplaceChip } from './MarketplaceChip'

const SHORT: Record<string, string> = {
  facebook: 'FB',
  offerup: 'OU',
  craigslist: 'CL',
  autotrader: 'AT',
  carscom: 'C',
  cargurus: 'CG',
}

export function BestDealPanel({
  best,
  loading,
}: {
  best: Listing | null
  loading: boolean
}) {
  if (loading) {
    return (
      <section className="flex min-h-[320px] flex-col rounded-[var(--radius-3xl)] bg-canvas-white p-6 shadow-subtle-3 md:p-8">
        <p className="text-medium-gray">Loading best pick…</p>
      </section>
    )
  }

  if (!best) {
    return (
      <section className="flex min-h-[320px] flex-col rounded-[var(--radius-3xl)] bg-canvas-white p-6 shadow-subtle-3 md:p-8">
        <p className="m-0 inline-flex w-fit rounded-[9999px] bg-[#fafafa] px-3 py-1 text-caption font-medium uppercase tracking-caption text-muted-gray">
          No best deal yet
        </p>
        <h2 className="mt-4 text-heading-lg font-semibold tracking-heading-lg text-slate-ink">Adjust your mission</h2>
        <p className="mt-2 text-body text-medium-gray">
          No listings match the current filters. Try widening your search or resetting filters to see the strongest deal across all
          marketplaces.
        </p>
      </section>
    )
  }

  const img = best.images?.[0]
  const deal = best.deal

  return (
    <section className="flex flex-col overflow-hidden rounded-[var(--radius-3xl)] bg-canvas-white shadow-subtle-3">
      <p className="m-0 px-6 pt-6 text-caption font-medium uppercase tracking-caption text-success-green">Best pick · Live</p>
      <div className="grid gap-6 p-6 md:grid-cols-[1fr_1.1fr] md:p-8">
        <div className="overflow-hidden rounded-[var(--radius-2xl)] bg-[#fafafa]">
          {img ? (
            <img src={img} alt="" className="h-48 w-full object-cover md:h-full md:min-h-[220px]" />
          ) : (
            <div className="flex h-48 items-center justify-center text-muted-gray md:min-h-[220px]">No photo</div>
          )}
        </div>
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <MarketplaceChip source={best.source} short={SHORT[best.source] ?? best.source.slice(0, 2).toUpperCase()} />
            {best.sample && (
              <span className="rounded-[9999px] bg-warning-yellow/25 px-2 py-0.5 text-caption font-medium text-medium-gray">Sample</span>
            )}
          </div>
          <h2 className="text-heading-lg font-semibold tracking-heading-lg text-slate-ink">
            {best.year ?? '—'} {(best.make_norm || best.make || '').toString()} {(best.model_norm || best.model || '').toString()}
          </h2>
          <p className="text-display text-slate-ink">
            ${best.price?.toLocaleString() ?? '—'}
            {deal?.predicted_value != null && (
              <span className="ml-3 text-heading font-normal text-medium-gray">
                est. ${Math.round(deal.predicted_value).toLocaleString()}
              </span>
            )}
          </p>
          {deal?.label && <DealScoreBadge label={deal.label} />}
          {deal?.delta_pct != null && (
            <p className="m-0 text-body text-medium-gray">
              {deal.delta_pct <= 0 ? `${deal.delta_pct}% vs market` : `+${deal.delta_pct}% vs market`}
            </p>
          )}
          <a
            href={best.url}
            target="_blank"
            rel="noreferrer"
            className="mt-2 inline-flex w-fit rounded-[var(--radius-lg)] bg-radiant-violet px-4 py-2 text-body font-medium text-white shadow-subtle hover:bg-deep-purple"
          >
            View listing
          </a>
        </div>
      </div>
    </section>
  )
}
