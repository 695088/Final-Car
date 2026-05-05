#!/usr/bin/env python3
"""
Run me. Examples:

  # Craigslist, a few cities, used cars under $15k, 2010+, max 100k miles, by owner
  python scrape.py craigslist \\
      --cities sfbay losangeles seattle \\
      --query "honda OR toyota" \\
      --max-price 15000 --min-year 2010 --max-odometer 100000 \\
      --seller-type owner \\
      --max-per-city 80

  # Facebook Marketplace (opens a browser; log in once if prompted)
  python scrape.py facebook \\
      --location newyork --query "civic" \\
      --min-year 2012 --max-mileage 120000 --max-results 50

  # Both sources into the same file (Craigslist first, then Facebook)
  python scrape.py both --cities sfbay --max-per-city 40 \\
      --location newyork --max-results 30 --out cars.json

Output: cars.json (deduped, keyed by 'source:listing_id').
"""
from __future__ import annotations

import argparse
import logging
import sys
from typing import Iterator

from models import Listing
from storage import JsonStore


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--out", default="data/cars.json", help="output JSON path")
    p.add_argument("--query", default=None)
    p.add_argument("--min-price", type=int, default=None)
    p.add_argument("--max-price", type=int, default=None)
    p.add_argument("--min-year", type=int, default=None)
    p.add_argument("--max-year", type=int, default=None)
    p.add_argument("-v", "--verbose", action="count", default=0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="scrape", description="Scrape used-car listings into JSON.")
    sub = parser.add_subparsers(dest="source", required=True)

    cl = sub.add_parser("craigslist", help="Craigslist cars+trucks")
    _common(cl)
    cl.add_argument("--cities", nargs="+", required=True,
                    help="CL city subdomains, e.g. sfbay losangeles newyork")
    cl.add_argument("--max-odometer", type=int, default=None)
    cl.add_argument("--seller-type", choices=["owner", "dealer"], default=None)
    cl.add_argument("--max-per-city", type=int, default=120)
    cl.add_argument("--delay", type=float, default=1.8)

    fb = sub.add_parser("facebook", help="Facebook Marketplace vehicles (Playwright)")
    _common(fb)
    fb.add_argument("--location", default="newyork",
                    help="FB marketplace location slug, e.g. newyork, la, seattle")
    fb.add_argument("--radius", type=int, default=60)
    fb.add_argument("--max-mileage", type=int, default=None)
    fb.add_argument("--max-results", type=int, default=80)
    fb.add_argument("--scroll-rounds", type=int, default=8)
    fb.add_argument("--headless", action="store_true",
                    help="run browser headless (NOT recommended; FB blocks more)")
    fb.add_argument("--profile-dir", default=".fb-profile",
                    help="Playwright persistent profile dir (login is reused)")

    both = sub.add_parser(
        "both",
        help="Run Craigslist for --cities, then Facebook for --location; same filters and --out",
    )
    _common(both)
    both.add_argument(
        "--cities",
        nargs="+",
        required=True,
        help="CL city subdomains, e.g. sfbay losangeles",
    )
    both.add_argument("--max-odometer", type=int, default=None)
    both.add_argument("--seller-type", choices=["owner", "dealer"], default=None)
    both.add_argument("--max-per-city", type=int, default=120)
    both.add_argument("--delay", type=float, default=1.8)
    both.add_argument(
        "--location",
        default="newyork",
        help="FB marketplace location slug, e.g. newyork, la",
    )
    both.add_argument("--radius", type=int, default=60)
    both.add_argument("--max-mileage", type=int, default=None)
    both.add_argument("--max-results", type=int, default=80)
    both.add_argument("--scroll-rounds", type=int, default=8)
    both.add_argument(
        "--headless",
        action="store_true",
        help="run browser headless (NOT recommended for Facebook)",
    )
    both.add_argument("--profile-dir", default=".fb-profile")

    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose >= 2 else logging.INFO if args.verbose == 1 else logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    store = JsonStore(args.out)
    print(f"loaded {len(store)} existing listings from {args.out}")

    def _iter_listings() -> Iterator[Listing]:
        if args.source == "craigslist":
            from craigslist import CraigslistScraper

            scraper = CraigslistScraper(
                cities=args.cities,
                query=args.query,
                min_price=args.min_price,
                max_price=args.max_price,
                min_year=args.min_year,
                max_year=args.max_year,
                max_odometer=args.max_odometer,
                seller_type=args.seller_type,
                max_per_city=args.max_per_city,
                delay=args.delay,
            )
            yield from scraper.scrape()
            return
        if args.source == "facebook":
            from facebook import FacebookScraper

            scraper = FacebookScraper(
                location=args.location,
                query=args.query,
                min_price=args.min_price,
                max_price=args.max_price,
                min_year=args.min_year,
                max_year=args.max_year,
                max_mileage=args.max_mileage,
                radius_miles=args.radius,
                max_results=args.max_results,
                scroll_rounds=args.scroll_rounds,
                headless=args.headless,
                user_data_dir=args.profile_dir,
            )
            yield from scraper.scrape()
            return
        if args.source == "both":
            from craigslist import CraigslistScraper
            from facebook import FacebookScraper

            cl = CraigslistScraper(
                cities=args.cities,
                query=args.query,
                min_price=args.min_price,
                max_price=args.max_price,
                min_year=args.min_year,
                max_year=args.max_year,
                max_odometer=args.max_odometer,
                seller_type=args.seller_type,
                max_per_city=args.max_per_city,
                delay=args.delay,
            )
            yield from cl.scrape()
            print("\n--- facebook (same JSON) ---\n")
            fb = FacebookScraper(
                location=args.location,
                query=args.query,
                min_price=args.min_price,
                max_price=args.max_price,
                min_year=args.min_year,
                max_year=args.max_year,
                max_mileage=args.max_mileage,
                radius_miles=args.radius,
                max_results=args.max_results,
                scroll_rounds=args.scroll_rounds,
                headless=args.headless,
                user_data_dir=args.profile_dir,
            )
            yield from fb.scrape()
            return
        raise SystemExit(f"unknown source: {args.source}")

    added = updated = 0
    try:
        for li in _iter_listings():
            if store.upsert(li):
                added += 1
                tag = "NEW"
            else:
                updated += 1
                tag = "upd"
            print(f"  [{tag}] {li.source} {li.listing_id} | "
                  f"{li.year or '----'} {li.make or ''} {li.model or ''} | "
                  f"${li.price if li.price is not None else '?'} | "
                  f"{li.odometer_miles or '?'} mi | {li.location or ''}")
            # Save incrementally so a crash doesn't lose work.
            if (added + updated) % 10 == 0:
                store.save()
    except KeyboardInterrupt:
        print("\ninterrupted; saving what we have...")
    finally:
        store.save()

    print(f"\ndone. added={added} updated={updated} total_in_db={len(store)}  -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
