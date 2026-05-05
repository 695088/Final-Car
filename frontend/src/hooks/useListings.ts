import { useEffect, useState } from 'react'
import { fetchListings } from '../api'
import type { Listing, ListingsParams } from '../types'
import { useDebounced } from './useDebounced'

export function useListings(params: ListingsParams, debounceMs = 400) {
  const debounced = useDebounced(params, debounceMs)
  const [listings, setListings] = useState<Listing[]>([])
  const [count, setCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    fetchListings(debounced)
      .then((res) => {
        if (!cancelled) {
          setListings(res.listings)
          setCount(res.count)
        }
      })
      .catch((e) => {
        if (!cancelled) setError(e instanceof Error ? e.message : 'Failed to load')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [debounced])

  return { listings, count, loading, error }
}
