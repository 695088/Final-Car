import { useEffect, useState } from 'react'
import { fetchCompare } from '../api'
import type { Listing } from '../types'
import { DealScoreBadge } from './DealScoreBadge'
import { RedFlagBadge } from './RedFlagBadge'

function Row({ label, values }: { label: string; values: (string | number | undefined | null)[] }) {
  return (
    <tr className="border-b border-light-gray">
      <th className="sticky left-0 bg-canvas-white py-2 pr-4 text-left text-caption font-medium text-medium-gray">{label}</th>
      {values.map((v, i) => (
        <td key={i} className="px-2 py-2 text-body text-slate-ink">
          {v ?? '—'}
        </td>
      ))}
    </tr>
  )
}

export function CompareView({ keys }: { keys: string[] }) {
  const [listings, setListings] = useState<Listing[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!keys.length) {
      setListings([])
      setLoading(false)
      return
    }
    setLoading(true)
    fetchCompare(keys)
      .then((r) => setListings(r.listings))
      .finally(() => setLoading(false))
  }, [keys])

  if (!keys.length) {
    return (
      <div className="rounded-[var(--radius-3xl)] bg-canvas-white p-8 shadow-subtle-3">
        <h2 className="mt-0 text-heading-lg font-semibold text-slate-ink">Compare up to 3 cars</h2>
        <p className="text-body text-medium-gray">Use the checkboxes on listing cards on Search to add vehicles here.</p>
      </div>
    )
  }

  if (loading) {
    return <p className="text-medium-gray">Loading comparison…</p>
  }

  const cols = listings
  const pad = Array(Math.max(0, 3 - cols.length)).fill(null)

  return (
    <div className="overflow-x-auto rounded-[var(--radius-3xl)] bg-canvas-white p-4 shadow-subtle-3 md:p-8">
      <h2 className="mt-0 text-heading-lg font-semibold text-slate-ink">Side-by-side compare</h2>
      <div className="mb-6 grid gap-4 md:grid-cols-3">
        {[...cols, ...pad].slice(0, 3).map((li, i) =>
          li ? (
            <div key={li.key} className="overflow-hidden rounded-[var(--radius-2xl)] bg-[#fafafa]">
              {li.images?.[0] ? (
                <img src={li.images[0]} alt="" className="h-40 w-full object-cover" />
              ) : (
                <div className="flex h-40 items-center justify-center text-muted-gray">No photo</div>
              )}
              <div className="p-3">
                <p className="m-0 text-heading-sm font-semibold text-slate-ink">
                  {li.year} {li.make_norm || li.make} {li.model_norm || li.model}
                </p>
                {li.deal?.label && (
                  <div className="mt-2">
                    <DealScoreBadge label={li.deal.label} />
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div key={`empty-${i}`} className="rounded-[var(--radius-2xl)] border border-dashed border-light-gray p-6 text-center text-muted-gray">
              Empty slot
            </div>
          ),
        )}
      </div>

      <table className="w-full min-w-[640px] border-collapse text-left">
        <tbody>
          <Row
            label="Price"
            values={cols.map((l) => (l.price != null ? `$${l.price.toLocaleString()}` : '—'))}
          />
          <Row
            label="Est. value"
            values={cols.map((l) =>
              l.deal?.predicted_value != null ? `$${Math.round(l.deal.predicted_value).toLocaleString()}` : '—',
            )}
          />
          <Row
            label="vs market"
            values={cols.map((l) => (l.deal?.delta_pct != null ? `${l.deal.delta_pct > 0 ? '+' : ''}${l.deal.delta_pct}%` : '—'))}
          />
          <Row label="Year" values={cols.map((l) => l.year)} />
          <Row label="Mileage" values={cols.map((l) => (l.odometer_miles != null ? `${l.odometer_miles.toLocaleString()} mi` : '—'))} />
          <Row label="Transmission" values={cols.map((l) => l.transmission)} />
          <Row label="Fuel" values={cols.map((l) => l.fuel)} />
          <Row label="Drive" values={cols.map((l) => l.drive)} />
          <Row label="Title" values={cols.map((l) => l.title_status_clean || l.title_status)} />
          <Row label="Seller" values={cols.map((l) => l.seller_type)} />
          <Row label="Location" values={cols.map((l) => l.location)} />
          <Row label="Posted" values={cols.map((l) => (l.posted_at ? l.posted_at.slice(0, 10) : '—'))} />
          <Row label="Source" values={cols.map((l) => l.source)} />
        </tbody>
      </table>

      <div className="mt-6 grid gap-4 md:grid-cols-3">
        {cols.map((l) => (
          <div key={l.key}>
            <p className="text-caption font-semibold text-medium-gray">Red flags</p>
            <div className="flex flex-wrap gap-1">
              {(l.red_flags ?? []).length === 0 ? (
                <span className="text-caption text-muted-gray">None flagged</span>
              ) : (
                l.red_flags!.map((f) => <RedFlagBadge key={f.code} flag={f} />)
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
