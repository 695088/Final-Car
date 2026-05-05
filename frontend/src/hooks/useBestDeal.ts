import { useEffect, useState } from 'react'
import { fetchBestDeal } from '../api'
import type { Listing, ListingsParams } from '../types'
import { useDebounced } from './useDebounced'

export function useBestDeal(params: Omit<ListingsParams, 'sort'>, debounceMs = 400) {
  const debounced = useDebounced(params, debounceMs)
  const [best, setBest] = useState<Listing | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    fetchBestDeal(debounced)
      .then((res) => {
        if (!cancelled) setBest(res.best)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [debounced])

  return { best, loading }
}
