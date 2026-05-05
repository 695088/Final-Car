import { useCallback, useEffect, useState } from 'react'
import { addWatchlist, fetchWatchlist, removeWatchlist } from '../api'

export function useWatchlist() {
  const [keys, setKeys] = useState<string[]>([])
  const [loading, setLoading] = useState(true)

  const refresh = useCallback(() => {
    return fetchWatchlist().then((r) => {
      setKeys(r.keys)
      return r.keys
    })
  }, [])

  useEffect(() => {
    setLoading(true)
    refresh().finally(() => setLoading(false))
  }, [refresh])

  const add = useCallback(async (key: string) => {
    const r = await addWatchlist(key)
    setKeys(r.keys)
  }, [])

  const remove = useCallback(async (key: string) => {
    const r = await removeWatchlist(key)
    setKeys(r.keys)
  }, [])

  const toggle = useCallback(
    async (key: string) => {
      if (keys.includes(key)) await remove(key)
      else await add(key)
    },
    [keys, add, remove],
  )

  return { keys, loading, refresh, add, remove, toggle, count: keys.length }
}
