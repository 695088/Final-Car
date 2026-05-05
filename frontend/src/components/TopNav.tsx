const tabs = [
  { href: '#/search', label: 'Search' },
  { href: '#/compare', label: 'Compare' },
  { href: '#/watchlist', label: 'Watchlist' },
]

export function TopNav({
  route,
  savedCount,
  onNavigate,
}: {
  route: string
  savedCount: number
  onNavigate?: (href: string) => void
}) {
  return (
    <header className="sticky top-0 z-50 border-b border-light-gray bg-canvas-white/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1200px] items-center justify-between gap-4 px-4 py-3 md:px-6">
        <button
          type="button"
          onClick={() => onNavigate?.('#/search')}
          className="flex items-center gap-2 border-none bg-transparent text-left"
        >
          <span
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-electric-blue to-radiant-violet text-xs font-bold text-white shadow-subtle"
            aria-hidden
          >
            ◎
          </span>
          <span className="text-heading font-semibold tracking-heading text-slate-ink">CarRadar</span>
        </button>

        <nav className="hidden items-center gap-1 sm:flex" aria-label="Primary">
          {tabs.map((t) => {
            const hrefPath = t.href.replace(/^#\/?/, '') || 'search'
            const normalizedRoute = route.replace(/^\//, '') || 'search'
            const active =
              normalizedRoute === hrefPath ||
              (hrefPath === 'search' && (normalizedRoute === 'search' || normalizedRoute === ''))
            return (
              <a
                key={t.href}
                href={t.href}
                onClick={(e) => {
                  if (onNavigate) {
                    e.preventDefault()
                    onNavigate(t.href)
                  }
                }}
                className={`rounded-full px-3 py-1.5 text-body font-normal tracking-body transition-colors ${
                  active ? 'text-slate-ink font-medium underline decoration-radiant-violet decoration-2 underline-offset-4' : 'text-medium-gray hover:text-slate-ink'
                }`}
              >
                {t.label}
              </a>
            )
          })}
        </nav>

        <a
          href="#/watchlist"
          onClick={(e) => {
            if (onNavigate) {
              e.preventDefault()
              onNavigate('#/watchlist')
            }
          }}
          className="inline-flex items-center gap-2 rounded-[9999px] border border-light-gray bg-canvas-white px-3 py-1.5 text-body font-medium text-slate-ink shadow-subtle"
        >
          <span aria-hidden>🔖</span>
          Saved
          <span className="rounded-full bg-radiant-violet px-2 py-0.5 text-caption font-semibold text-white">
            {savedCount}
          </span>
        </a>
      </div>
    </header>
  )
}
