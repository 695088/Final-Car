export function SavedBanner({
  count,
  active,
  onShowAll,
}: {
  count: number
  active: boolean
  onShowAll: () => void
}) {
  if (!active) return null
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-whisper-purple bg-pale-mint/80 px-4 py-2.5 text-body text-slate-ink md:px-6">
      <p className="m-0">
        Showing <strong>{count}</strong> saved listings · filters still apply
      </p>
      <button
        type="button"
        onClick={onShowAll}
        className="rounded-[9999px] border border-light-gray bg-canvas-white px-4 py-1.5 text-caption font-medium text-slate-ink shadow-subtle hover:border-radiant-violet"
      >
        Show all listings
      </button>
    </div>
  )
}
