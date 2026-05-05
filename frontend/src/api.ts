import type { Listing, ListingsParams, MarketplaceMeta } from './types'

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

function qs(params: Record<string, string | number | boolean | undefined | string[] | null>) {
  const u = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v === undefined || v === null || v === '') return
    if (Array.isArray(v)) {
      v.forEach((x) => u.append(k, String(x)))
    } else {
      u.set(k, String(v))
    }
  })
  const s = u.toString()
  return s ? `?${s}` : ''
}

export async function fetchListings(p: ListingsParams): Promise<{ listings: Listing[]; count: number }> {
  const query = qs({
    q: p.q,
    max_price: p.max_price,
    max_mileage: p.max_mileage,
    marketplace: p.marketplace,
    seller_type: p.seller_type,
    deal_status: p.deal_status,
    sort: p.sort ?? 'best_deal',
    watchlist_only: p.watchlist_only ? true : undefined,
  })
  const r = await fetch(`${API_BASE}/api/listings${query}`)
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function fetchBestDeal(p: Omit<ListingsParams, 'sort'>): Promise<{ best: Listing | null }> {
  const query = qs({
    q: p.q,
    max_price: p.max_price,
    max_mileage: p.max_mileage,
    marketplace: p.marketplace,
    seller_type: p.seller_type,
    deal_status: p.deal_status,
    watchlist_only: p.watchlist_only ? true : undefined,
  })
  const r = await fetch(`${API_BASE}/api/best-deal${query}`)
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function fetchMarketplaceCoverage(): Promise<{
  marketplaces: MarketplaceMeta[]
  total_listings: number
}> {
  const r = await fetch(`${API_BASE}/api/marketplace-coverage`)
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function fetchWatchlist(): Promise<{ keys: string[]; count: number }> {
  const r = await fetch(`${API_BASE}/api/watchlist`)
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function addWatchlist(key: string): Promise<{ keys: string[] }> {
  const r = await fetch(`${API_BASE}/api/watchlist`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ key }),
  })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function removeWatchlist(key: string): Promise<{ keys: string[] }> {
  const r = await fetch(`${API_BASE}/api/watchlist?${new URLSearchParams({ key })}`, {
    method: 'DELETE',
  })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function fetchCompare(keys: string[]): Promise<{ listings: Listing[]; missing: string[] }> {
  const r = await fetch(`${API_BASE}/api/compare?${new URLSearchParams({ keys: keys.join(',') })}`)
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}
