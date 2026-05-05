# CarRadar

Single-page app + FastAPI backend that aggregates used-car listings from [`backend/data/cars.json`](backend/data/cars.json) (scraped via [`backend/scrape.py`](backend/scrape.py)), applies deal scoring and red-flag detection ([`backend/normalize.py`](backend/normalize.py)), and optionally merges demo rows from [`backend/data/seed_fixtures.json`](backend/data/seed_fixtures.json) for OfferUp, Autotrader, Cars.com, and CarGurus.

## Project layout

```
.
├── backend/         # FastAPI app + scrapers
│   ├── api.py
│   ├── models.py / normalize.py / storage.py / watchlist_store.py
│   ├── scrape.py / craigslist.py / facebook.py / run.py
│   ├── requirements.txt
│   └── data/        # cars.json, seed_fixtures.json, watchlist.json (runtime)
├── frontend/        # Vite + React SPA
└── render.yaml      # Render blueprint for the backend
```

## Prerequisites

- Python 3.11+
- Node 18+

## Local development

```bash
# Backend
python3 -m venv .venv
source .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
cd backend && uvicorn api:app --reload --port 8000
```

```bash
# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. The Vite dev server proxies `/api/*` to `127.0.0.1:8000`, so no env var is needed locally.

## Deployment (split: Vercel frontend + Render backend)

The frontend is a static Vite build (Vercel). The backend is a long-running FastAPI process (Render free tier). They communicate via the `VITE_API_BASE_URL` env var on the frontend and `CORS_ORIGINS` on the backend.

### 1. Push the repo

```bash
git push origin main
```

### 2. Deploy the backend on Render

1. Go to <https://dashboard.render.com> → **New → Blueprint**.
2. Connect GitHub and pick **695088/Final-Car**. Render will read [`render.yaml`](render.yaml) and propose a service named `carradar-api`.
3. Click **Apply**. First build takes ~3 minutes.
4. When it's live, copy the URL — it'll look like `https://carradar-api.onrender.com`.
5. Sanity check in your browser: `https://carradar-api.onrender.com/api/marketplace-coverage` should return JSON.

> Render's free tier sleeps after 15 minutes of inactivity; the first request after a sleep takes ~30s to wake.

### 3. Deploy the frontend on Vercel

1. Go to <https://vercel.com/new> → import **695088/Final-Car**.
2. Project settings:
   - **Root Directory**: `frontend`
   - **Framework Preset**: Vite (auto-detected)
   - **Build Command**: `npm run build` (default)
   - **Output Directory**: `dist` (default)
3. Expand **Environment Variables** and add:
   - Name: `VITE_API_BASE_URL`
   - Value: your Render URL from step 2 (e.g. `https://carradar-api.onrender.com`, no trailing slash)
4. Click **Deploy**.

### 4. Lock down CORS

Once Vercel gives you a domain (e.g. `https://final-car.vercel.app`):

1. Render dashboard → `carradar-api` → **Environment** → add:
   - `CORS_ORIGINS` = `https://final-car.vercel.app`
2. Render auto-redeploys. (Vercel preview URLs `*.vercel.app` are already allowed via regex in [`backend/api.py`](backend/api.py).)

### 5. Test the live site

Open the Vercel URL. Listings should load. If they don't, open browser DevTools → Network tab and check whether `/api/listings` is going to your Render URL and returning 200. Common issues:

- 404 `/api/...` → `VITE_API_BASE_URL` wasn't set on Vercel; redeploy after setting it.
- CORS error → `CORS_ORIGINS` doesn't match your Vercel domain.
- 503 / cold start → Render free tier waking up; refresh in 30s.

## Data files

| File | Purpose |
|------|---------|
| `backend/data/cars.json` | Live scraped listings (`JsonStore` format) |
| `backend/data/seed_fixtures.json` | Sample listings for missing marketplaces (`_sample: true`) |
| `backend/data/watchlist.json` | Saved listing keys (created on first save; not persistent on Render free) |

## Scraping

```bash
cd backend
python scrape.py craigslist --cities tucson --max-per-city 80 --out data/cars.json
python scrape.py facebook --location newyork --query "civic" --max-results 30 --out data/cars.json
```

Design tokens follow [`DESIGN.md`](DESIGN.md).