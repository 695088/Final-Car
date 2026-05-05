"""
Normalize scraped listings: clean make/model, infer odometer from text,
compute peer median stats, deal scores, and red flags.
"""
from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

# -----------------------------------------------------------------------------
# Known makes / models for stripping noisy scraper output
# -----------------------------------------------------------------------------
KNOWN_MAKES = frozenset(
    {
        "acura", "audi", "bmw", "buick", "cadillac", "chevrolet", "chevy",
        "chrysler", "dodge", "ford", "gmc", "honda", "hyundai", "infiniti",
        "jeep", "kia", "lexus", "lincoln", "mazda", "mercedes", "mercedes-benz",
        "mitsubishi", "nissan", "porsche", "ram", "subaru", "toyota", "volkswagen",
        "vw", "volvo",
    }
)

# canonical_model_token -> set of aliases we strip after matching first token
KNOWN_MODELS: dict[str, frozenset[str]] = {
    "prius": frozenset({"prius"}),
    "camry": frozenset({"camry"}),
    "corolla": frozenset({"corolla"}),
    "civic": frozenset({"civic"}),
    "accord": frozenset({"accord"}),
    "cr-v": frozenset({"cr-v", "crv"}),
    "pilot": frozenset({"pilot"}),
    "rav4": frozenset({"rav4", "rav"}),
    "highlander": frozenset({"highlander"}),
    "f-150": frozenset({"f-150", "f150"}),
    "silverado": frozenset({"silverado"}),
    "mustang": frozenset({"mustang"}),
    "escape": frozenset({"escape"}),
    "explorer": frozenset({"explorer"}),
    "wrangler": frozenset({"wrangler"}),
    "grand-cherokee": frozenset({"grand", "cherokee"}),
    "altima": frozenset({"altima"}),
    "sentra": frozenset({"sentra"}),
    "rogue": frozenset({"rogue"}),
    "versa": frozenset({"versa"}),
    "pathfinder": frozenset({"pathfinder"}),
    "murano": frozenset({"murano"}),
    "elantra": frozenset({"elantra"}),
    "sonata": frozenset({"sonata"}),
    "tucson": frozenset({"tucson"}),
    "santa-fe": frozenset({"santa", "sfe"}),
    "outback": frozenset({"outback"}),
    "forester": frozenset({"forester"}),
    "impreza": frozenset({"impreza"}),
    "3-series": frozenset({"3", "330i", "328i", "325i", "320i"}),
    "5-series": frozenset({"5", "530i", "528i"}),
    "x-1": frozenset({"x-1", "x1", "x3", "x5"}),
    "x3": frozenset({"x3"}),
    "x5": frozenset({"x5"}),
    "c-class": frozenset({"c300", "c250", "c"}),
    "e-class": frozenset({"e350", "e300"}),
    "cruze": frozenset({"cruze"}),
    "malibu": frozenset({"malibu"}),
    "equinox": frozenset({"equinox"}),
    "tahoe": frozenset({"tahoe"}),
    "challenger": frozenset({"challenger"}),
    "charger": frozenset({"charger"}),
    "ram-1500": frozenset({"1500", "ram"}),
    "sierra": frozenset({"sierra"}),
    "compass": frozenset({"compass"}),
    "patriot": frozenset({"patriot"}),
    "outlander": frozenset({"outlander"}),
    "m3": frozenset({"m3"}),
    "crosstrek": frozenset({"crosstrek"}),
}

# CVT concern: (make, model_substring) or model token
CVT_RISKY: list[tuple[Optional[str], str]] = [
    ("nissan", "sentra"),
    ("nissan", "versa"),
    ("nissan", "pathfinder"),
    ("nissan", "murano"),
    ("nissan", "rogue"),
    ("nissan", "altima"),
    ("jeep", "compass"),
    ("jeep", "patriot"),
    ("mitsubishi", "outlander"),
]


_MILES_RE = re.compile(
    r"(?:^|[\s,])(\d{1,3})(?:,)?(\d{3})\s*(?:mi|miles|mile)\b",
    re.I,
)
_ODOM_BARE_RE = re.compile(r"\b(\d{2,3})(?:,)?(\d{3})\b")
_ODOM_K_RE = re.compile(r"\b(\d{2,3})\s*k\b", re.I)


def _median(vals: list[float]) -> Optional[float]:
    if not vals:
        return None
    return float(statistics.median(vals))


def clean_make_model(raw: dict[str, Any]) -> tuple[Optional[str], Optional[str]]:
    make = (raw.get("make") or "").strip().lower() or None
    model_raw = (raw.get("model") or "").strip().lower()
    title = (raw.get("title") or "").strip().lower()

    if make and make not in KNOWN_MAKES:
        # Sometimes make is wrong; try title first word
        pass

    if not make and title:
        first = title.split()[0] if title.split() else ""
        if first in KNOWN_MAKES:
            make = first
            model_raw = " ".join(title.split()[1:]) or model_raw

    if not make and model_raw:
        toks = model_raw.split()
        if toks and toks[0] in KNOWN_MAKES:
            make = toks[0]
            model_raw = " ".join(toks[1:])

    model = _collapse_model_string(model_raw, make)
    return make, model


def _collapse_model_string(model_raw: str, make: Optional[str]) -> Optional[str]:
    if not model_raw:
        return None
    toks = re.split(r"[\s/]+", model_raw)
    toks = [t for t in toks if t and t not in ("the", "a", "an")]

    for canon, aliases in KNOWN_MODELS.items():
        for i, t in enumerate(toks):
            tnorm = t.replace(".", "")
            if tnorm in aliases or (len(tnorm) >= 3 and any(tnorm.startswith(a) for a in aliases if len(a) >= 3)):
                return canon
            if t in aliases or tnorm in aliases:
                return canon
    # First token that looks like a model (not a year, not a number with k)
    for t in toks:
        if t.isdigit() and len(t) == 4:
            continue
        if re.match(r"^\d+k$", t, re.I):
            continue
        if t in ("clean", "excellent", "good", "fair", "automatic", "manual", "hatchback", "suv", "sedan", "hybrid", "gas", "4wd", "fwd", "rwd", "awd", "4x4", "cylinders", "cylinder", "black", "white", "red", "blue", "gray", "grey", "owner", "dealer"):
            continue
        if len(t) >= 2 and not t.replace(".", "").isdigit():
            return t.rstrip(".,;")
    return toks[0] if toks else None


def extract_odometer_miles(raw: dict[str, Any]) -> Optional[int]:
    if raw.get("odometer_miles") is not None:
        try:
            return int(raw["odometer_miles"])
        except (TypeError, ValueError):
            pass
    text_parts: list[str] = []
    for k in ("description", "title"):
        v = raw.get(k)
        if v:
            text_parts.append(str(v))
    ar = raw.get("attributes_raw") or {}
    if isinstance(ar, dict):
        for v in ar.values():
            if v:
                text_parts.append(str(v))
    blob = " ".join(text_parts)
    m = _MILES_RE.search(blob)
    if m:
        return int(m.group(1) + m.group(2))
    m2 = _ODOM_K_RE.search(blob)
    if m2:
        return int(m2.group(1)) * 1000
    # last resort: N,NNN not near "miles" (use first reasonable 6-digit pattern in description)
    for m3 in _ODOM_BARE_RE.finditer(blob):
        n = int(m3.group(1) + m3.group(2))
        if 50000 <= n <= 350000:
            return n
    return None


_TITLE_KEYWORDS = [
    ("salvage", "salvage"),
    ("rebuilt", "rebuilt"),
    ("rebuild", "rebuilt"),
    ("flood", "flood"),
    ("lien", "lien"),
    ("clean title", "clean"),
    ("clean", "clean"),
    ("branded", "branded"),
]


def clean_title_status(raw: dict[str, Any]) -> str:
    ts = (raw.get("title_status") or "").strip().lower()
    desc = ((raw.get("description") or "") + " " + (raw.get("title") or "")).lower()
    blob = ts + " " + desc
    for kw, label in _TITLE_KEYWORDS:
        if kw in blob:
            return label if label != "clean" else "clean"
    if not ts and "salvage" not in desc and "rebuilt" not in desc:
        return "unknown"
    return "unknown"


def listing_key(raw: dict[str, Any]) -> str:
    src = raw.get("source") or "unknown"
    lid = raw.get("listing_id") or ""
    return f"{src}:{lid}"


@dataclass
class MarketBucket:
    median_price: Optional[float] = None
    median_year: Optional[float] = None
    median_miles: Optional[float] = None
    count: int = 0
    prices: list[float] = field(default_factory=list)
    years: list[float] = field(default_factory=list)
    miles: list[float] = field(default_factory=list)


def compute_market_stats(
    parsed_rows: list[dict[str, Any]],
) -> dict[tuple[str, str], MarketBucket]:
    """Group by (make, model) lowercase."""
    buckets: dict[tuple[str, str], MarketBucket] = {}
    for row in parsed_rows:
        mk = row.get("make_norm")
        md = row.get("model_norm")
        pr = row.get("price")
        yr = row.get("year")
        mi = row.get("odometer_miles")
        if not mk or not md or pr is None:
            continue
        key = (mk, md)
        b = buckets.setdefault(key, MarketBucket())
        b.prices.append(float(pr))
        if yr is not None:
            b.years.append(float(yr))
        if mi is not None:
            b.miles.append(float(mi))
        b.count += 1
    for b in buckets.values():
        b.median_price = _median(b.prices)
        b.median_year = _median(b.years) if b.years else None
        b.median_miles = _median(b.miles) if b.miles else None
    return buckets


def mileage_adjusted_predicted(
    median_price: float,
    median_miles: Optional[float],
    listing_miles: Optional[float],
) -> float:
    if median_miles is None or listing_miles is None:
        return median_price
    delta_mi = listing_miles - median_miles
    # -5% per 30k miles above median; +5% per 30k below (clamped)
    adj = 1.0 - 0.05 * (delta_mi / 30000.0)
    adj = max(0.5, min(1.25, adj))
    return median_price * adj


def score_deal(
    row: dict[str, Any],
    stats: dict[tuple[str, str], MarketBucket],
) -> dict[str, Any]:
    mk = row.get("make_norm")
    md = row.get("model_norm")
    price = row.get("price")
    key = (mk, md) if mk and md else None
    bucket = stats.get(key) if key else None
    if price is None or not bucket or bucket.median_price is None or bucket.count < 2:
        return {
            "predicted_value": None,
            "delta_pct": None,
            "label": "Fair Deal",
            "score_rank": 0.0,
        }
    pred = mileage_adjusted_predicted(
        bucket.median_price,
        bucket.median_miles,
        float(row["odometer_miles"]) if row.get("odometer_miles") is not None else None,
    )
    delta_pct = (float(price) - pred) / pred * 100.0 if pred else 0.0
    if delta_pct <= -10:
        label = "Great Deal"
        rank = -delta_pct  # lower price vs pred => higher rank
    elif delta_pct >= 15:
        label = "Overpriced"
        rank = -100 + delta_pct
    else:
        label = "Fair Deal"
        rank = -abs(delta_pct)
    return {
        "predicted_value": round(pred, 2),
        "delta_pct": round(delta_pct, 2),
        "label": label,
        "score_rank": rank,
    }


def red_flags(
    row: dict[str, Any],
    peer_median_price: Optional[float],
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    miles = row.get("odometer_miles")
    if miles is not None and miles > 150000:
        out.append({"code": "high_mileage", "label": "High mileage (>150k)", "severity": "warn"})
    ts = row.get("title_status_clean") or ""
    if ts in ("salvage", "rebuilt", "flood", "lien", "branded"):
        out.append({"code": "branded_title", "label": f"Title: {ts}", "severity": "error"})
    desc = (row.get("description") or "") + " " + (row.get("title") or "")
    price = row.get("price")
    if peer_median_price and price and peer_median_price > 0 and price < 0.4 * peer_median_price:
        out.append({"code": "too_cheap", "label": "Very low vs market median", "severity": "warn"})
    if len((row.get("description") or "").strip()) < 30:
        out.append({"code": "sparse_description", "label": "Sparse description", "severity": "info"})
    make = (row.get("make_norm") or "").lower()
    model = (row.get("model_norm") or "").lower()
    text_low = desc.lower()
    trans = (row.get("transmission") or "").lower()
    cvt_mentioned = "cvt" in text_low or "cvt" in trans
    if cvt_mentioned:
        for m_make, m_sub in CVT_RISKY:
            if m_make and make != m_make:
                continue
            if m_sub in model or m_sub in text_low:
                out.append({"code": "cvt_concern", "label": "CVT + known risk model", "severity": "warn"})
                break
    posted = row.get("posted_at")
    if posted:
        try:
            dt = datetime.fromisoformat(posted.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            age = (datetime.now(timezone.utc) - dt).days
            if age > 60:
                out.append({"code": "stale", "label": f"Listed {age}+ days ago", "severity": "info"})
        except (ValueError, TypeError):
            pass
    return out


def parse_listing(raw: dict[str, Any]) -> dict[str, Any]:
    make, model = clean_make_model(raw)
    odo = extract_odometer_miles(raw)
    title_clean = clean_title_status(raw)
    row: dict[str, Any] = {
        **raw,
        "key": listing_key(raw),
        "make_norm": make,
        "model_norm": model,
        "odometer_miles": odo if odo is not None else raw.get("odometer_miles"),
        "title_status_clean": title_clean,
        "sample": bool(raw.get("_sample")),
    }
    return row


def enrich_all(
    raw_listings: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[tuple[str, str], MarketBucket]]:
    """Parse all, compute stats, then score deals and red flags."""
    parsed = [parse_listing(dict(r)) for r in raw_listings]
    stats = compute_market_stats(parsed)
    for row in parsed:
        mk = row.get("make_norm")
        md = row.get("model_norm")
        b = stats.get((mk, md)) if mk and md else None
        peer_med = b.median_price if b else None
        deal = score_deal(row, stats)
        row["deal"] = deal
        row["red_flags"] = red_flags(row, peer_med)
    return parsed, stats
