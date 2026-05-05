export type DealLabel = 'Great Deal' | 'Fair Deal' | 'Overpriced'

export interface RedFlag {
  code: string
  label: string
  severity: 'info' | 'warn' | 'error'
}

export interface DealInfo {
  predicted_value: number | null
  delta_pct: number | null
  label: DealLabel | string
  score_rank: number
}

export interface Listing {
  key: string
  source: string
  listing_id: string
  url: string
  title?: string | null
  price?: number | null
  currency?: string
  year?: number | null
  make?: string | null
  model?: string | null
  make_norm?: string | null
  model_norm?: string | null
  odometer_miles?: number | null
  seller_type?: string | null
  location?: string | null
  latitude?: number | null
  longitude?: number | null
  transmission?: string | null
  fuel?: string | null
  drive?: string | null
  title_status?: string | null
  title_status_clean?: string | null
  description?: string | null
  images?: string[]
  posted_at?: string | null
  scraped_at?: string | null
  sample?: boolean
  deal?: DealInfo
  red_flags?: RedFlag[]
}

export interface MarketplaceMeta {
  id: string
  label: string
  short: string
  sample: boolean
  count: number
  live: boolean
  sample_data: boolean
}

export interface ListingsParams {
  q?: string
  max_price?: number
  max_mileage?: number
  marketplace?: string[]
  seller_type?: string
  deal_status?: string
  sort?: string
  watchlist_only?: boolean
}
