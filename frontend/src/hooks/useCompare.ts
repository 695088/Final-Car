import { useCallback, useEffect, useState } from 'react'

const STORAGE_KEY = 'carradar_compare'

function load(): string[] {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const p = JSON.parse(raw)
    return Array.isArray(p) ? p.slice(0, 3) : []
  } catch {
    return []
  }
}

export function useCompare() {
  const [keys, setKeys] = useState<string[]>(load)

  useEffect(() => {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(keys))
  }, [keys])

  const remove = useCallback((key: string) => {
    setKeys((prev) => prev.filter((k) => k !== key))
  }, [])

  const toggle = useCallback((key: string) => {
    setKeys((prev) => {
      if (prev.includes(key)) return prev.filter((k) => k !== key)
      if (prev.length >= 3) return [...prev.slice(1), key]
      return [...prev, key]
    })
  }, [])

  const clear = useCallback(() => setKeys([]), [])

  return { keys, remove, toggle, clear, count: keys.length }
}
