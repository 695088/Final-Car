export interface MissionFilters {
  q: string
  max_price: number | ''
  max_mileage: number | ''
  deal_status: string
  sort: string
  seller_type: string
}

export function MissionCard({
  filters,
  onChange,
  onScan,
  onReset,
}: {
  filters: MissionFilters
  onChange: (f: Partial<MissionFilters>) => void
  onScan: () => void
  onReset: () => void
}) {
  return (
    <section className="rounded-[var(--radius-2xl)] bg-canvas-white p-6 shadow-subtle-3 md:p-8">
      <p className="m-0 mb-2 inline-flex rounded-[9999px] bg-whisper-purple px-3 py-1 text-caption font-medium uppercase tracking-caption text-slate-ink">
        Mission · Live scan
      </p>
      <h1 className="mt-2 text-heading-lg font-semibold tracking-heading-lg text-slate-ink">Find the best deal for your next car</h1>
      <p className="mt-2 text-body text-medium-gray">
        Searches Facebook Marketplace, OfferUp, Craigslist, Autotrader, Cars.com, and CarGurus.
      </p>

      <form
        className="mt-6 flex flex-col gap-4"
        onSubmit={(e) => {
          e.preventDefault()
          onScan()
        }}
      >
        <label className="flex flex-col gap-1.5">
          <span className="text-caption font-medium text-medium-gray">Make / model / year</span>
          <input
            type="text"
            placeholder="e.g. 2019 Honda Accord Sport"
            value={filters.q}
            onChange={(e) => onChange({ q: e.target.value })}
            className="rounded-[var(--radius-lg)] border border-light-gray bg-canvas-white px-4 py-2.5 text-body text-slate-ink outline-none ring-radiant-violet focus:ring-2"
          />
        </label>

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="flex flex-col gap-1.5">
            <span className="text-caption font-medium text-medium-gray">Max price</span>
            <input
              type="number"
              min={0}
              placeholder="15000"
              value={filters.max_price === '' ? '' : filters.max_price}
              onChange={(e) =>
                onChange({
                  max_price: e.target.value === '' ? '' : Number(e.target.value),
                })
              }
              className="rounded-[var(--radius-lg)] border border-light-gray px-4 py-2.5 text-body outline-none focus:ring-2 focus:ring-radiant-violet"
            />
          </label>
          <label className="flex flex-col gap-1.5">
            <span className="text-caption font-medium text-medium-gray">Max mileage</span>
            <input
              type="number"
              min={0}
              placeholder="No limit"
              value={filters.max_mileage === '' ? '' : filters.max_mileage}
              onChange={(e) =>
                onChange({
                  max_mileage: e.target.value === '' ? '' : Number(e.target.value),
                })
              }
              className="rounded-[var(--radius-lg)] border border-light-gray px-4 py-2.5 text-body outline-none focus:ring-2 focus:ring-radiant-violet"
            />
          </label>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="flex flex-col gap-1.5">
            <span className="text-caption font-medium text-medium-gray">Seller type</span>
            <select
              value={filters.seller_type}
              onChange={(e) => onChange({ seller_type: e.target.value })}
              className="rounded-[var(--radius-lg)] border border-light-gray bg-canvas-white px-4 py-2.5 text-body outline-none focus:ring-2 focus:ring-radiant-violet"
            >
              <option value="">All</option>
              <option value="owner">Owner</option>
              <option value="dealer">Dealer</option>
            </select>
          </label>
          <label className="flex flex-col gap-1.5">
            <span className="text-caption font-medium text-medium-gray">Deal status</span>
            <select
              value={filters.deal_status}
              onChange={(e) => onChange({ deal_status: e.target.value })}
              className="rounded-[var(--radius-lg)] border border-light-gray bg-canvas-white px-4 py-2.5 text-body outline-none focus:ring-2 focus:ring-radiant-violet"
            >
              <option value="all">All deals</option>
              <option value="great">Great deal</option>
              <option value="fair">Fair deal</option>
              <option value="overpriced">Overpriced</option>
            </select>
          </label>
        </div>

        <label className="flex flex-col gap-1.5">
          <span className="text-caption font-medium text-medium-gray">Sort results</span>
          <select
            value={filters.sort}
            onChange={(e) => onChange({ sort: e.target.value })}
            className="rounded-[var(--radius-lg)] border border-light-gray bg-canvas-white px-4 py-2.5 text-body outline-none focus:ring-2 focus:ring-radiant-violet"
          >
            <option value="best_deal">Best deal</option>
            <option value="price">Lowest price</option>
            <option value="mileage">Lowest mileage</option>
            <option value="distance">Closest distance</option>
            <option value="year">Newest year</option>
          </select>
        </label>

        <div className="flex flex-wrap gap-3 pt-2">
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-[var(--radius-lg)] bg-radiant-violet px-5 py-2.5 text-body font-medium text-white shadow-subtle hover:bg-deep-purple"
          >
            <span aria-hidden>🔍</span>
            Run marketplace scan
          </button>
          <button
            type="button"
            onClick={onReset}
            className="rounded-[var(--radius-lg)] border border-light-gray bg-canvas-white px-5 py-2.5 text-body font-medium text-slate-ink hover:bg-[#fafafa]"
          >
            Reset filters
          </button>
        </div>
      </form>
    </section>
  )
}
