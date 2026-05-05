import type { RedFlag } from '../types'

export function RedFlagBadge({ flag }: { flag: RedFlag }) {
  const cls =
    flag.severity === 'error'
      ? 'border-accent-pink/40 bg-white text-accent-pink'
      : flag.severity === 'warn'
        ? 'border-warning-yellow/50 bg-white text-medium-gray'
        : 'border-light-gray bg-white text-muted-gray'
  return (
    <span className={`inline-flex rounded-md border px-2 py-0.5 text-caption tracking-caption ${cls}`}>{flag.label}</span>
  )
}
