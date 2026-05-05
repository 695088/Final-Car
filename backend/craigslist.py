"""
Craigslist cars+trucks scraper.

Notes:
  - Hits the JSON SPA endpoint for search (sapi.craigslist.org) and falls back
    to HTML if that ever changes.
  - Detail pages are parsed with BeautifulSoup. CL exposes most structured
    fields (year, make/model, VIN, odometer, fuel, transmission, title status,
    paint, drive, condition, cylinders, body type, size) in the .attrgroup
    blocks and as JSON-LD <script type="application/ld+json">.
  - Be polite: keep `delay` >= 1.5s. CL will 403 you if you hammer them.
"""
from __future__ import annotations

import json
import re
import time
import logging
from typing import Iterator, Optional
from urllib.parse import urlencode, urlparse

import requests
from bs4 import BeautifulSoup
from dateutil import parser as dateparser

from models import Listing

log = logging.getLogger(__name__)

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
SEARCH_API = "https://sapi.craigslist.org/web/v8/postings/search/full"

VIN_RE = re.compile(r"\b[A-HJ-NPR-Z0-9]{17}\b", re.I)
ODO_RE = re.compile(r"([\d,]+)")


class CraigslistScraper:
    def __init__(
        self,
        cities: list[str],
        query: Optional[str] = None,
        min_price: Optional[int] = None,
        max_price: Optional[int] = None,
        min_year: Optional[int] = None,
        max_year: Optional[int] = None,
        max_odometer: Optional[int] = None,
        seller_type: Optional[str] = None,  # "owner" | "dealer" | None
        max_per_city: int = 120,
        delay: float = 1.8,
        timeout: float = 20.0,
    ):
        self.cities = cities
        self.query = query
        self.min_price = min_price
        self.max_price = max_price
        self.min_year = min_year
        self.max_year = max_year
        self.max_odometer = max_odometer
        self.seller_type = seller_type
        self.max_per_city = max_per_city
        self.delay = delay
        self.timeout = timeout

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": UA,
                "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            }
        )

    # ---------- search ----------

    def _search_path(self) -> str:
        if self.seller_type == "owner":
            return "cto"  # cars+trucks - by owner
        if self.seller_type == "dealer":
            return "ctd"  # cars+trucks - by dealer
        return "cta"      # cars+trucks - all

    def _search_params(self, area_id: int, batch_offset: int = 0) -> dict:
        # batch format: <batch_size>-<offset>-<chunk?>-<unknown>-<unknown>
        params = {
            "batch": f"120-{batch_offset}-360-0-0",
            "cc": "US",
            "lang": "en",
            "searchPath": self._search_path(),
            "areaID": area_id,
        }
        if self.query:
            params["query"] = self.query
        if self.min_price is not None:
            params["min_price"] = self.min_price
        if self.max_price is not None:
            params["max_price"] = self.max_price
        if self.min_year is not None:
            params["min_auto_year"] = self.min_year
        if self.max_year is not None:
            params["max_auto_year"] = self.max_year
        if self.max_odometer is not None:
            params["max_auto_miles"] = self.max_odometer
        return params

    def _city_area_id(self, city: str) -> Optional[int]:
        """
        Hit the city subdomain to discover its numeric areaID. The HTML embeds
        a <script> with `var areaID = NN;`. Required by the JSON search API.
        """
        url = f"https://{city}.craigslist.org/"
        try:
            r = self.session.get(url, timeout=self.timeout)
            r.raise_for_status()
            m = re.search(r"areaID\s*[:=]\s*(\d+)", r.text)
            if m:
                return int(m.group(1))
        except Exception as e:
            log.warning("areaID lookup failed for %s: %s", city, e)
        return None

    def _search_html_fallback(self, city: str) -> list[dict]:
        """If the JSON API breaks, parse the public search HTML."""
        url = f"https://{city}.craigslist.org/search/{self._search_path()}"
        params = {}
        if self.query:
            params["query"] = self.query
        if self.min_price is not None:
            params["min_price"] = self.min_price
        if self.max_price is not None:
            params["max_price"] = self.max_price
        if self.min_year is not None:
            params["min_auto_year"] = self.min_year
        if self.max_year is not None:
            params["max_auto_year"] = self.max_year
        if self.max_odometer is not None:
            params["max_auto_miles"] = self.max_odometer
        full = f"{url}?{urlencode(params)}" if params else url
        log.info("CL HTML search: %s", full)
        r = self.session.get(full, timeout=self.timeout)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")

        # Modern CL: listing links look like /{area}/cto/d/{slug}/{id}.html (absolute or relative).
        base = f"https://{city}.craigslist.org"
        results: list[dict] = []
        seen: set[str] = set()
        for a in soup.find_all("a", href=True):
            href = (a.get("href") or "").strip()
            if "/cto/d/" not in href and "/ctd/d/" not in href and "/cta/d/" not in href:
                continue
            full = href if href.startswith("http") else urljoin(base + "/", href)
            if "craigslist.org" not in full or full in seen:
                continue
            if not re.search(r"/(?:cta|cto|ctd)/d/[^/\s]+/\d+\.html", full):
                continue
            seen.add(full)
            title = (a.get_text(strip=True) or "").strip()
            results.append({"url": full, "title": title})
        return results

    def _search_via_api(self, city: str, area_id: int) -> list[dict]:
        offset = 0
        out: list[dict] = []
        while offset < self.max_per_city:
            params = self._search_params(area_id, batch_offset=offset)
            log.info("CL API search %s offset=%d", city, offset)
            referer = f"https://{city}.craigslist.org/search/{self._search_path()}"
            try:
                r = self.session.get(
                    SEARCH_API,
                    params=params,
                    timeout=self.timeout,
                    headers={"Referer": referer},
                )
                r.raise_for_status()
                data = r.json()
            except Exception as e:
                log.warning("CL API request failed (%s); breaking", e)
                break

            decoded = self._decode_sapi_items(data, city)
            if not decoded:
                break
            out.extend(decoded)
            offset += len(decoded)
            if len(decoded) < 120:
                break
            time.sleep(self.delay)
        return out[: self.max_per_city]

    # ---------- detail ----------

    def _listing_url_attempts(self, url: str) -> list[str]:
        """Canonical /.../cto/d/slug/id.html passes through; short /cto/id.html tries ctd too."""
        if re.search(r"/(?:cta|cto|ctd)/d/", url):
            return [url]
        m = re.match(
            r"(https://[\w-]+\.craigslist\.org)/(cto|ctd)/(\d+)\.html/?$",
            url.strip(),
            re.I,
        )
        if m:
            base, cat, pid = m.group(1), m.group(2).lower(), m.group(3)
            alt = "ctd" if cat == "cto" else "cto"
            return [url.strip(), f"{base}/{alt}/{pid}.html"]
        return [url.strip()]

    def fetch_detail(self, url: str) -> Optional[Listing]:
        r = None
        last_err: Optional[Exception] = None
        for attempt in self._listing_url_attempts(url):
            try:
                rr = self.session.get(attempt, timeout=self.timeout, allow_redirects=True)
                if rr.status_code in (404, 410):
                    continue
                rr.raise_for_status()
                r = rr
                break
            except Exception as e:
                last_err = e
                continue
        if r is None:
            if last_err:
                log.warning("detail fetch failed %s: %s", url, last_err)
            else:
                log.info("Listing gone: %s", url)
            return None

        canonical_url = r.url
        soup = BeautifulSoup(r.text, "lxml")
        listing_id = _extract_id_from_url(canonical_url)

        listing = Listing(source="craigslist", listing_id=listing_id, url=canonical_url)

        # title + price
        title_el = soup.select_one("#titletextonly") or soup.select_one("span.postingtitletext")
        if title_el:
            listing.title = title_el.get_text(" ", strip=True)
        price_el = soup.select_one("span.price")
        if price_el:
            listing.price = _parse_price(price_el.get_text(strip=True))

        # JSON-LD often has price/year/make/model/odometer/vin
        for tag in soup.find_all("script", type="application/ld+json"):
            try:
                payload = json.loads(tag.string or "{}")
            except Exception:
                continue
            _apply_json_ld(listing, payload)

        # Attribute groups (key/value pairs)
        attrs: dict[str, str] = {}
        for grp in soup.select(".attrgroup"):
            # newer CL: spans like "<span class="valu">2014</span> <span class="otherpostings">..."
            for span in grp.find_all("span"):
                txt = span.get_text(" ", strip=True)
                if ":" in txt:
                    k, v = txt.split(":", 1)
                    attrs[k.strip().lower()] = v.strip()
                else:
                    # bare attribute (often year+make+model on first row)
                    attrs.setdefault("_bare", "")
                    attrs["_bare"] = (attrs["_bare"] + " " + txt).strip()
        listing.attributes_raw = attrs

        _apply_attrs(listing, attrs)

        # Description
        body = soup.select_one("#postingbody")
        if body:
            for el in body.select(".print-information, .print-qrcode-container"):
                el.decompose()
            listing.description = body.get_text("\n", strip=True)

        # VIN — sometimes only in description
        if not listing.vin and listing.description:
            m = VIN_RE.search(listing.description)
            if m:
                listing.vin = m.group(0).upper()

        # Posted/updated timestamps
        for time_tag in soup.select("time"):
            dt = time_tag.get("datetime")
            if not dt:
                continue
            label = (time_tag.find_previous(string=True) or "").strip().lower()
            try:
                iso = dateparser.parse(dt).isoformat()
            except Exception:
                continue
            if "updated" in label and not listing.updated_at:
                listing.updated_at = iso
            elif not listing.posted_at:
                listing.posted_at = iso

        # Location: lat/lon in #map; city/area name from .postingtitletext > small
        map_el = soup.select_one("#map")
        if map_el:
            try:
                listing.latitude = float(map_el.get("data-latitude")) if map_el.get("data-latitude") else None
                listing.longitude = float(map_el.get("data-longitude")) if map_el.get("data-longitude") else None
            except ValueError:
                pass
        loc_el = soup.select_one(".postingtitletext small") or soup.select_one(".mapaddress")
        if loc_el:
            listing.location = loc_el.get_text(" ", strip=True).strip("()")

        # Images
        imgs: list[str] = []
        for tag in soup.select("#thumbs a, .gallery img, figure img"):
            src = tag.get("href") or tag.get("src")
            if src and src.startswith("http") and src not in imgs:
                imgs.append(src)
        listing.images = imgs[:24]

        # Seller type from URL path (.../cto/... vs .../ctd/...)
        path = urlparse(url).path
        if "/cto/" in path:
            listing.seller_type = "owner"
        elif "/ctd/" in path:
            listing.seller_type = "dealer"

        return listing

    # ---------- driver ----------

    def scrape(self) -> Iterator[Listing]:
        for city in self.cities:
            log.info("=== city: %s ===", city)
            area_id = self._city_area_id(city)
            results: list[dict] = []
            if area_id:
                results = self._search_via_api(city, area_id)
            if not results:
                log.info("falling back to HTML search for %s", city)
                results = self._search_html_fallback(city)
            log.info("city %s: %d candidate URLs", city, len(results))

            for i, r in enumerate(results[: self.max_per_city]):
                url = r.get("url")
                if not url or "craigslist.org" not in url:
                    continue
                detail = self.fetch_detail(url)
                if detail:
                    yield detail
                time.sleep(self.delay)

    def _short_listing_url(self, city: str, posting_id: str | int) -> str:
        """CL redirects /{cto|ctd}/{id}.html to the full /.../d/slug/id.html canonical URL."""
        pid = str(int(posting_id)) if isinstance(posting_id, (int, float)) else str(posting_id)
        if self.seller_type == "dealer":
            cat = "ctd"
        elif self.seller_type == "owner":
            cat = "cto"
        else:
            cat = "cto"
        return f"https://{city}.craigslist.org/{cat}/{pid}.html"

    def _decode_sapi_items(self, data: dict, city: str) -> list[dict]:
        """Decode sapi `items` arrays into {url, title}. URLs use short /cto|ctd/id.html form."""
        try:
            if not isinstance(data, dict):
                return []
            inner = data.get("data") or {}
            items = inner.get("items") or []
            decode_raw = inner.get("decode")
            out: list[dict] = []
            for it in items:
                if not isinstance(it, list) or not it:
                    continue
                posting_id = it[0]
                if not isinstance(posting_id, (int, str)) or (
                    isinstance(posting_id, str) and not posting_id.isdigit()
                ):
                    continue
                title = next((x for x in it if isinstance(x, str) and len(x) > 3), "")
                url: Optional[str] = None
                if isinstance(decode_raw, dict) and decode_raw.get("host"):
                    host = decode_raw["host"]
                    category = decode_raw.get("categoryAbbr") or inner.get("categoryAbbr") or "cta"
                    if category == "cta":
                        category = "cto"
                    pid = int(posting_id) if not isinstance(posting_id, int) else posting_id
                    url = f"https://{host}/{category}/{pid}.html"
                else:
                    url = self._short_listing_url(city, posting_id)
                out.append({"url": url, "title": title})
            return out
        except Exception as e:
            log.warning("sapi decode error: %s", e)
            return []


# ---------- helpers ----------


def _extract_id_from_url(url: str) -> str:
    m = re.search(r"/(\d+)\.html?$", url)
    if m:
        return m.group(1)
    return url.rsplit("/", 1)[-1].split(".")[0]


def _parse_price(s: str) -> Optional[int]:
    digits = re.sub(r"[^\d]", "", s or "")
    return int(digits) if digits else None


def _parse_int(s: str) -> Optional[int]:
    if not s:
        return None
    m = ODO_RE.search(s)
    if not m:
        return None
    try:
        return int(m.group(1).replace(",", ""))
    except ValueError:
        return None


def _apply_json_ld(listing: Listing, payload) -> None:
    if isinstance(payload, list):
        for p in payload:
            _apply_json_ld(listing, p)
        return
    if not isinstance(payload, dict):
        return
    t = payload.get("@type") or ""
    if isinstance(t, list):
        t = next(iter(t), "")
    t = str(t).lower()
    if t in {"product", "vehicle", "car", "automobile"}:
        listing.title = listing.title or payload.get("name")
        if not listing.vin and payload.get("vehicleIdentificationNumber"):
            listing.vin = str(payload["vehicleIdentificationNumber"]).upper()
        if not listing.year and payload.get("vehicleModelDate"):
            listing.year = _parse_int(str(payload["vehicleModelDate"]))
        if not listing.make and payload.get("brand"):
            b = payload["brand"]
            listing.make = b.get("name") if isinstance(b, dict) else str(b)
        if not listing.model and payload.get("model"):
            listing.model = str(payload["model"])
        odo = payload.get("mileageFromOdometer")
        if odo and not listing.odometer_miles:
            if isinstance(odo, dict):
                listing.odometer_miles = _parse_int(str(odo.get("value")))
            else:
                listing.odometer_miles = _parse_int(str(odo))
        offers = payload.get("offers")
        if offers and not listing.price:
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            if isinstance(offers, dict):
                listing.price = _parse_int(str(offers.get("price", "")))


# Map CL attribute keys to Listing fields.
_ATTR_MAP = {
    "vin": "vin",
    "odometer": "odometer_miles",
    "condition": "condition",
    "fuel": "fuel",
    "transmission": "transmission",
    "drive": "drive",
    "cylinders": "cylinders",
    "paint color": "paint_color",
    "title status": "title_status",
    "type": "body_type",
    "size": "size",
}


def _apply_attrs(listing: Listing, attrs: dict[str, str]) -> None:
    for k, field_name in _ATTR_MAP.items():
        if k in attrs and getattr(listing, field_name) in (None, ""):
            v = attrs[k]
            if field_name == "odometer_miles":
                setattr(listing, field_name, _parse_int(v))
            elif field_name == "vin":
                setattr(listing, field_name, v.upper().strip())
            else:
                setattr(listing, field_name, v)

    # Pull year + make/model out of the bare row (e.g. "2014 toyota camry")
    bare = attrs.get("_bare", "")
    if bare:
        m = re.match(r"\s*(\d{4})\s+(\S+)(?:\s+(.+))?", bare)
        if m:
            year = int(m.group(1))
            if 1900 <= year <= 2100:
                listing.year = listing.year or year
            listing.make = listing.make or m.group(2)
            if m.group(3):
                listing.model = listing.model or m.group(3).strip()
