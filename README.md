# CarRadar

Single-page app + FastAPI backend that aggregates used-car listings from `cars.json` (scraped via [`scrape.py`](scrape.py)), applies deal scoring and red-flag detection ([`normalize.py`](normalize.py)), and optionally merges demo rows from [`seed_fixtures.json`](seed_fixtures.json) for OfferUp, Autotrader, Cars.com, and CarGurus.

## Prerequisites

- Python 3.11+ with venv (project includes `.venv`)
- Node 18+ for the React frontend

## Install

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cd frontend
npm install
```

## Development

Terminal 1 — API (reloads on change):

```bash
source .venv/bin/activate
uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend (proxies `/api` → port 8000):

```bash
cd frontend
npm run dev
```

Open **http://localhost:5173**. Hash routes: `#/search`, `#/compare`, `#/watchlist`.

## Production (single server)

Build the SPA, then serve API + static assets:

```bash
cd frontend && npm run build && cd ..
uvicorn api:app --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** — same-origin `/api/*` and bundled JS/CSS.

## Data files

| File | Purpose |
|------|---------|
| `cars.json` | Live scraped listings (`JsonStore` format) |
| `seed_fixtures.json` | Sample listings for missing marketplaces (`_sample: true`) |
| `watchlist.json` | Saved listing keys (created on first save) |

## Scraping (existing CLI)

```bash
python scrape.py craigslist --cities tucson --max-per-city 80 --out cars.json
python scrape.py facebook --location newyork --query "civic" --max-results 30 --out cars.json
```

Design tokens follow [`DESIGN.md`](DESIGN.md) (Visitors / analytical purple canvas).
