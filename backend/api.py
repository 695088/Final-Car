"""
CarRadar FastAPI backend: serves enriched listings from cars.json + seed_fixtures.json,
watchlist persistence, and optional static SPA from frontend/dist.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from normalize import enrich_all
from watchlist_store import WatchlistStore

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
CARS_JSON = DATA_DIR / "cars.json"
SEED_JSON = DATA_DIR / "seed_fixtures.json"
WATCHLIST_JSON = DATA_DIR / "watchlist.json"
FRONTEND_DIST = ROOT.parent / "frontend" / "dist"

# Marketplace metadata for UI (seed sources flagged sample)
MARKETPLACE_META: list[dict[str, Any]] = [
    {"id": "facebook", "label": "Facebook Marketplace", "short": "FB", "sample": False},
    {"id": "offerup", "label": "OfferUp", "short": "OU", "sample": True},
    {"id": "craigslist", "label": "Craigslist", "short": "CL", "sample": False},
    {"id": "autotrader", "label": "Autotrader", "short": "AT", "sample": True},
    {"id": "carscom", "label": "Cars.com", "short": "C", "sample": True},
    {"id": "cargurus", "label": "CarGurus", "short": "CG", "sample": True},
]

SAMPLE_SOURCES = {m["id"] for m in MARKETPLACE_META if m["sample"]}


def _load_raw_listings() -> list[dict[str, Any]]:
    raw: list[dict[str, Any]] = []
    for path in (CARS_JSON, SEED_JSON):
        if not path.is_file():
            continue
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            raw.extend(data.values())
        elif isinstance(data, list):
            raw.extend(data)
    return raw


_dataset_mtime: float = 0.0
_dataset_cache: tuple[list[dict[str, Any]], Any] | None = None


def get_dataset() -> tuple[list[dict[str, Any]], Any]:
    """Reload when cars.json or seed mtime changes."""
    global _dataset_mtime, _dataset_cache
    mtimes = []
    for p in (CARS_JSON, SEED_JSON):
        if p.is_file():
            mtimes.append(p.stat().st_mtime)
    mtime = max(mtimes) if mtimes else 0.0
    if _dataset_cache is None or mtime > _dataset_mtime:
        raw = _load_raw_listings()
        _dataset_cache = enrich_all(raw)
        _dataset_mtime = mtime
    return _dataset_cache


app = FastAPI(title="CarRadar API", version="1.0.0")

# Comma-separated origins; defaults cover local Vite dev. In prod, set CORS_ORIGINS
# to your Vercel URL(s), e.g. "https://final-car.vercel.app".
_default_origins = "http://localhost:5173,http://127.0.0.1:5173"
_cors_origins = [
    o.strip() for o in os.environ.get("CORS_ORIGINS", _default_origins).split(",") if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

watchlist = WatchlistStore(str(WATCHLIST_JSON))


class WatchlistBody(BaseModel):
    key: str


def _matches_text(row: dict[str, Any], q: str) -> bool:
    q = q.strip().lower()
    if not q:
        return True
    parts = q.split()
    year_token = None
    rest: list[str] = []
    for p in parts:
        if p.isdigit() and len(p) == 4:
            year_token = int(p)
        else:
            rest.append(p)
    blob = " ".join(
        filter(
            None,
            [
                str(row.get("title") or ""),
                str(row.get("make_norm") or ""),
                str(row.get("model_norm") or ""),
                str(row.get("make") or ""),
                str(row.get("model") or ""),
                str(row.get("year") or ""),
            ],
        )
    ).lower()
    if year_token is not None and row.get("year") != year_token:
        return False
    if not rest:
        return True
    return all(r in blob for r in rest)


def _apply_filters(
    rows: list[dict[str, Any]],
    *,
    q: Optional[str],
    make: Optional[str],
    model: Optional[str],
    year: Optional[int],
    max_price: Optional[int],
    max_mileage: Optional[int],
    marketplaces: Optional[list[str]],
    seller_type: Optional[str],
    deal_status: Optional[str],
    watchlist_only: bool,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    wl = set(watchlist.list_keys()) if watchlist_only else None
    mk = (make or "").strip().lower() or None
    md = (model or "").strip().lower() or None
    ds = (deal_status or "").strip().lower() or None

    for row in rows:
        if wl is not None and row.get("key") not in wl:
            continue
        if q and not _matches_text(row, q):
            continue
        if mk and mk not in (row.get("make_norm") or "").lower() and mk not in (row.get("make") or "").lower():
            continue
        if md and md not in (row.get("model_norm") or "").lower() and md not in (row.get("model") or "").lower():
            continue
        if year is not None and row.get("year") != year:
            continue
        if max_price is not None:
            p = row.get("price")
            if p is None or int(p) > max_price:
                continue
        if max_mileage is not None:
            mi = row.get("odometer_miles")
            if mi is not None and int(mi) > max_mileage:
                continue
            # exclude unknown mileage when filter set? Plan: filter max mileage — skip rows without miles
            if mi is None:
                continue
        if marketplaces:
            src = row.get("source") or ""
            if src not in marketplaces:
                continue
        if seller_type:
            st = (row.get("seller_type") or "").lower()
            if st != seller_type.lower():
                continue
        if ds and ds != "all":
            label = (row.get("deal") or {}).get("label") or ""
            want = {"great": "Great Deal", "fair": "Fair Deal", "overpriced": "Overpriced"}.get(ds, ds)
            if label != want:
                continue
        out.append(row)
    return out


def _sort_rows(rows: list[dict[str, Any]], sort: str) -> list[dict[str, Any]]:
    sort = (sort or "best_deal").lower()

    def rank_best(r: dict[str, Any]) -> float:
        d = r.get("deal") or {}
        return float(d.get("score_rank") or -1e9)

    if sort == "best_deal":
        return sorted(rows, key=rank_best, reverse=True)
    if sort == "price":
        return sorted(
            rows,
            key=lambda r: (r.get("price") is None, r.get("price") or 0),
        )
    if sort == "mileage":
        return sorted(
            rows,
            key=lambda r: (r.get("odometer_miles") is None, r.get("odometer_miles") or 0),
        )
    if sort == "year":
        return sorted(
            rows,
            key=lambda r: (r.get("year") is None, -(r.get("year") or 0)),
        )
    if sort == "distance":
        return sorted(
            rows,
            key=lambda r: ((r.get("location") or "").lower(), r.get("key") or ""),
        )
    return sorted(rows, key=rank_best, reverse=True)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/marketplace-coverage")
def marketplace_coverage() -> dict[str, Any]:
    rows, _ = get_dataset()
    counts: dict[str, int] = {}
    for row in rows:
        src = row.get("source") or "unknown"
        counts[src] = counts.get(src, 0) + 1
    items = []
    for m in MARKETPLACE_META:
        mid = m["id"]
        is_sample = mid in SAMPLE_SOURCES
        n = counts.get(mid, 0)
        items.append(
            {
                **m,
                "count": n,
                "live": n > 0 and not is_sample,
                "sample_data": is_sample and n > 0,
            }
        )
    return {"marketplaces": items, "total_listings": len(rows)}


@app.get("/api/listings")
def list_listings(
    q: Optional[str] = Query(None, description="Make / model / year free text"),
    make: Optional[str] = None,
    model: Optional[str] = None,
    year: Optional[int] = None,
    max_price: Optional[int] = None,
    max_mileage: Optional[int] = None,
    marketplace: Optional[list[str]] = Query(None),
    seller_type: Optional[str] = None,
    deal_status: Optional[str] = None,
    sort: str = "best_deal",
    watchlist_only: bool = False,
) -> dict[str, Any]:
    rows, _ = get_dataset()
    filtered = _apply_filters(
        rows,
        q=q,
        make=make,
        model=model,
        year=year,
        max_price=max_price,
        max_mileage=max_mileage,
        marketplaces=marketplace,
        seller_type=seller_type,
        deal_status=deal_status,
        watchlist_only=watchlist_only,
    )
    sorted_rows = _sort_rows(filtered, sort)
    return {"listings": sorted_rows, "count": len(sorted_rows)}


@app.get("/api/best-deal")
@app.get("/api/listings/best-deal")
def best_deal_endpoint(
    q: Optional[str] = None,
    make: Optional[str] = None,
    model: Optional[str] = None,
    year: Optional[int] = None,
    max_price: Optional[int] = None,
    max_mileage: Optional[int] = None,
    marketplace: Optional[list[str]] = Query(None),
    seller_type: Optional[str] = None,
    deal_status: Optional[str] = None,
    watchlist_only: bool = False,
) -> dict[str, Any]:
    rows, _ = get_dataset()
    filtered = _apply_filters(
        rows,
        q=q,
        make=make,
        model=model,
        year=year,
        max_price=max_price,
        max_mileage=max_mileage,
        marketplaces=marketplace,
        seller_type=seller_type,
        deal_status=deal_status,
        watchlist_only=watchlist_only,
    )
    sorted_rows = _sort_rows(filtered, "best_deal")
    if not sorted_rows:
        return {"best": None}
    return {"best": sorted_rows[0]}


@app.get("/api/listing")
def get_one(key: str = Query(..., description="Listing key source:listing_id")) -> dict[str, Any]:
    rows, _ = get_dataset()
    for row in rows:
        if row.get("key") == key:
            return row
    raise HTTPException(status_code=404, detail="Listing not found")


@app.get("/api/compare")
def compare(keys: str = Query(..., description="Comma-separated listing keys")) -> dict[str, Any]:
    parts = [k.strip() for k in keys.split(",") if k.strip()][:3]
    if not parts:
        raise HTTPException(status_code=400, detail="Provide at least one key")
    rows, _ = get_dataset()
    by_key = {r.get("key"): r for r in rows}
    found = [by_key[k] for k in parts if k in by_key]
    missing = [k for k in parts if k not in by_key]
    return {"listings": found, "missing": missing}


@app.get("/api/watchlist")
def get_watchlist() -> dict[str, Any]:
    return {"keys": watchlist.list_keys(), "count": len(watchlist)}


@app.post("/api/watchlist")
def post_watchlist(body: WatchlistBody) -> dict[str, Any]:
    watchlist.add(body.key)
    return {"ok": True, "keys": watchlist.list_keys()}


@app.delete("/api/watchlist")
def delete_watchlist(key: str = Query(...)) -> dict[str, Any]:
    watchlist.remove(key)
    return {"ok": True, "keys": watchlist.list_keys()}


# --- Static SPA (production) ---
if FRONTEND_DIST.is_dir():
    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIST / "assets"),
        name="assets",
    )

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        # Avoid swallowing unknown /api/* if route order ever changes
        if full_path.startswith("api"):
            raise HTTPException(404)
        candidate = FRONTEND_DIST / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        index = FRONTEND_DIST / "index.html"
        if index.is_file():
            return FileResponse(index)
        raise HTTPException(404)
