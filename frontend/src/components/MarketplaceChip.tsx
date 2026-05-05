const SOURCE_STYLES: Record<string, string> = {
  facebook: 'bg-blue-100 text-blue-800 border-blue-200',
  offerup: 'bg-violet-100 text-violet-800 border-violet-200',
  craigslist: 'bg-amber-50 text-amber-900 border-amber-200',
  autotrader: 'bg-emerald-50 text-emerald-900 border-emerald-200',
  carscom: 'bg-sky-50 text-sky-900 border-sky-200',
  cargurus: 'bg-fuchsia-50 text-fuchsia-900 border-fuchsia-200',
}

export function MarketplaceChip({
  source,
  short,
  selected,
  onClick,
}: {
  source: string
  short: string
  selected?: boolean
  onClick?: () => void
}) {
  const base = SOURCE_STYLES[source] ?? 'bg-white text-slate-ink border-light-gray'
  return (
    <button
      type="button"
      onClick={onClick}
      className={`inline-flex items-center gap-1.5 rounded-lg border px-2 py-1 text-caption font-medium tracking-caption ${base} ${
        selected ? 'ring-2 ring-radiant-violet ring-offset-1' : ''
      }`}
    >
      <span className="font-bold">{short}</span>
      <span className="sr-only">{source}</span>
    </button>
  )
}
