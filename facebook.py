"""
Facebook Marketplace vehicle scraper via Playwright.

Reality check:
  - FB requires login. We use Playwright with a *persistent* profile dir so
    you log in once interactively, and reuse the session afterward.
  - FB has aggressive anti-automation. Run headed (visible browser) for best
    results, keep delays generous, and prefer a throwaway account — automated
    scraping can get accounts flagged or banned.
  - FB exposes far fewer structured fields than Craigslist. Typically:
    title, price, mileage, location, image. There is no public VIN, posted
    date is fuzzy ("3 days ago"), and seller info is gated behind clicks.
"""
from __future__ import annotations

import logging
import re
import time
from typing import Iterator, Optional
from urllib.parse import urlencode

from models import Listing

log = logging.getLogger(__name__)

MILES_RE = re.compile(r"([\d,]+)\s*(?:mi|miles|k miles|K miles)", re.I)
PRICE_RE = re.compile(r"\$\s*([\d,]+)")
YEAR_RE = re.compile(r"\b(19[5-9]\d|20\d{2})\b")
VIN_RE = re.compile(r"\b[A-HJ-NPR-Z0-9]{17}\b", re.I)


class FacebookScraper:
    def __init__(
        self,
        location: str = "newyork",          # FB location slug, e.g. "newyork", "sfbay" no — see notes
        query: Optional[str] = None,
        min_price: Optional[int] = None,
        max_price: Optional[int] = None,
        min_year: Optional[int] = None,
        max_year: Optional[int] = None,
        max_mileage: Optional[int] = None,
        radius_miles: int = 60,
        max_results: int = 80,
        scroll_rounds: int = 8,
        scroll_pause: float = 2.5,
        headless: bool = False,
        user_data_dir: str = ".fb-profile",
        timeout_ms: int = 45_000,
    ):
        self.location = location
        self.query = query or "car"
        self.min_price = min_price
        self.max_price = max_price
        self.min_year = min_year
        self.max_year = max_year
        self.max_mileage = max_mileage
        self.radius_miles = radius_miles
        self.max_results = max_results
        self.scroll_rounds = scroll_rounds
        self.scroll_pause = scroll_pause
        self.headless = headless
        self.user_data_dir = user_data_dir
        self.timeout_ms = timeout_ms

    def _search_url(self) -> str:
        params = {
            "query": self.query,
            "exact": "false",
            "radius": self.radius_miles,
        }
        if self.min_price is not None:
            params["minPrice"] = self.min_price
        if self.max_price is not None:
            params["maxPrice"] = self.max_price
        if self.min_year is not None:
            params["minYear"] = self.min_year
        if self.max_year is not None:
            params["maxYear"] = self.max_year
        if self.max_mileage is not None:
            params["maxMileage"] = self.max_mileage
        return (
            f"https://www.facebook.com/marketplace/{self.location}/vehicles?"
            + urlencode(params)
        )

    def scrape(self) -> Iterator[Listing]:
        # Imported lazily so users who only want CL don't need Playwright.
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            ctx = pw.chromium.launch_persistent_context(
                user_data_dir=self.user_data_dir,
                headless=self.headless,
                viewport={"width": 1400, "height": 1000},
                args=["--disable-blink-features=AutomationControlled"],
            )
            page = ctx.new_page()
            page.set_default_timeout(self.timeout_ms)

            url = self._search_url()
            log.info("FB search: %s", url)
            page.goto(url, wait_until="domcontentloaded")

            # Detect login wall
            if "login" in page.url or page.locator("input[name='email']").count() > 0:
                print(
                    "\n[Facebook] You need to log in. Complete the login in the "
                    "browser window, then return to the search page. Press Enter "
                    "in this terminal to continue once results are visible..."
                )
                try:
                    input()
                except EOFError:
                    pass
                page.goto(url, wait_until="domcontentloaded")

            # Scroll to load more results
            for i in range(self.scroll_rounds):
                page.mouse.wheel(0, 4000)
                time.sleep(self.scroll_pause)
                log.info("scroll %d/%d", i + 1, self.scroll_rounds)

            # Each card is a link starting with /marketplace/item/<id>/
            cards = page.locator("a[href*='/marketplace/item/']")
            n = cards.count()
            log.info("FB cards on page: %d", n)

            seen: set[str] = set()
            yielded = 0
            for i in range(n):
                if yielded >= self.max_results:
                    break
                try:
                    href = cards.nth(i).get_attribute("href") or ""
                except Exception:
                    continue
                m = re.search(r"/marketplace/item/(\d+)", href)
                if not m:
                    continue
                listing_id = m.group(1)
                if listing_id in seen:
                    continue
                seen.add(listing_id)

                # Pull text content from the card itself for the cheap fields
                try:
                    card_text = cards.nth(i).inner_text(timeout=2000)
                except Exception:
                    card_text = ""

                listing = Listing(
                    source="facebook",
                    listing_id=listing_id,
                    url=f"https://www.facebook.com/marketplace/item/{listing_id}/",
                )
                _parse_card_text(listing, card_text)

                # Visit the detail page for richer fields (mileage, description,
                # seller location). Costs ~3-5s per item.
                try:
                    detail = ctx.new_page()
                    detail.set_default_timeout(self.timeout_ms)
                    detail.goto(listing.url, wait_until="domcontentloaded")
                    time.sleep(1.5)
                    body = detail.inner_text("body")
                    _parse_detail_text(listing, body)
                    detail.close()
                except Exception as e:
                    log.warning("FB detail failed for %s: %s", listing_id, e)

                yield listing
                yielded += 1
                time.sleep(1.0)

            ctx.close()


def _parse_card_text(listing: Listing, text: str) -> None:
    if not text:
        return
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for ln in lines:
        if listing.price is None:
            m = PRICE_RE.search(ln)
            if m:
                try:
                    listing.price = int(m.group(1).replace(",", ""))
                except ValueError:
                    pass
        if not listing.title:
            ym = YEAR_RE.search(ln)
            if ym and len(ln) > 8:
                listing.title = ln
                listing.year = listing.year or int(ym.group(1))
        if not listing.location and re.match(r"^[A-Z][\w .,'-]+,\s*[A-Z]{2}$", ln):
            listing.location = ln
        if listing.odometer_miles is None:
            mm = MILES_RE.search(ln)
            if mm:
                num = mm.group(1).replace(",", "")
                try:
                    miles = int(num)
                    if "k" in ln.lower():
                        miles *= 1000
                    listing.odometer_miles = miles
                except ValueError:
                    pass


def _parse_detail_text(listing: Listing, text: str) -> None:
    if not text:
        return
    if listing.odometer_miles is None:
        mm = MILES_RE.search(text)
        if mm:
            num = mm.group(1).replace(",", "")
            try:
                listing.odometer_miles = int(num)
            except ValueError:
                pass
    if not listing.year:
        ym = YEAR_RE.search(listing.title or text)
        if ym:
            listing.year = int(ym.group(1))

    # "Listed 3 days ago" -> rough posted_at
    m = re.search(r"Listed\s+([\w\s]+?)\s+ago", text, re.I)
    if m and not listing.posted_at:
        try:
            from datetime import datetime, timezone, timedelta
            phrase = m.group(1).lower()
            n = int(re.search(r"\d+", phrase).group(0)) if re.search(r"\d+", phrase) else 1
            now = datetime.now(timezone.utc)
            if "minute" in phrase:
                listing.posted_at = (now - timedelta(minutes=n)).isoformat()
            elif "hour" in phrase:
                listing.posted_at = (now - timedelta(hours=n)).isoformat()
            elif "day" in phrase:
                listing.posted_at = (now - timedelta(days=n)).isoformat()
            elif "week" in phrase:
                listing.posted_at = (now - timedelta(weeks=n)).isoformat()
        except Exception:
            pass

    # Description block tends to follow the heading "Description"
    desc_m = re.search(r"Description\s*\n+(.+?)(?:\nSeller information|\Z)", text, re.S | re.I)
    if desc_m and not listing.description:
        listing.description = desc_m.group(1).strip()[:4000]

    if not listing.vin:
        blob = " ".join(filter(None, [listing.description, text]))
        m = VIN_RE.search(blob)
        if m:
            listing.vin = m.group(0).upper()
