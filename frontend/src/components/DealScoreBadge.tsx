import type { DealLabel } from '../types'

export function DealScoreBadge({ label }: { label: DealLabel | string }) {
  const isGreat = label === 'Great Deal'
  const isOver = label === 'Overpriced'
  return (
    <span
      className={`inline-flex rounded-[9999px] px-2.5 py-0.5 text-caption font-semibold tracking-caption ${
        isGreat ? 'bg-pale-mint text-emerald-900' : isOver ? 'bg-orange-50 text-orange-900' : 'bg-whisper-purple text-slate-ink'
      }`}
    >
      {label}
    </span>
  )
}
