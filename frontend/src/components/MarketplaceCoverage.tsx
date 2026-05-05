import type { MarketplaceMeta } from '../types'

export function MarketplaceCoverage({
  items,
  selected,
  onToggle,
}: {
  items: MarketplaceMeta[]
  selected: string | null
  onToggle: (id: string) => void
}) {
  return (
    <section className="mt-10 rounded-[var(--radius-2xl)] border border-light-gray/80 bg-canvas-white/80 p-4 shadow-subtle-2 md:p-6">
      <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
        <h3 className="m-0 text-heading font-semibold tracking-heading text-slate-ink">Marketplace coverage</h3>
        <p className="m-0 text-caption text-muted-gray">Click a source to filter the scan · click again to clear</p>
      </div>
      <div className="flex flex-wrap gap-3">
        {items.map((m) => {
          const isSel = selected === m.id
          return (
            <button
              key={m.id}
              type="button"
              onClick={() => onToggle(m.id)}
              className={`flex min-w-[140px] flex-1 flex-col rounded-[var(--radius-2xl)] border-2 p-3 text-left transition-colors sm:max-w-[180px] ${
                isSel ? 'border-radiant-violet bg-whisper-purple/40' : 'border-light-gray bg-canvas-white hover:border-whisper-purple'
              }`}
            >
              <div className="flex items-center gap-2">
                <span
                  className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-electric-blue/90 to-radiant-violet text-caption font-bold text-white"
                  aria-hidden
                >
                  {m.short}
                </span>
                <span className="text-caption font-semibold leading-tight text-slate-ink">{m.label}</span>
              </div>
              <span className="mt-2 text-heading-sm font-bold text-slate-ink">{m.count}</span>
              <span className="text-caption text-muted-gray">listings</span>
              <div className="mt-2 flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-success-green" title="Source reachable" />
                <span className="text-caption text-medium-gray">{m.sample_data ? 'sample data' : 'live'}</span>
              </div>
            </button>
          )
        })}
      </div>
    </section>
  )
}
