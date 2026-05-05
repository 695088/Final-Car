import requests
from bs4 import BeautifulSoup
import json
import csv
import time
from pathlib import Path
from urllib.parse import urlencode

DATA_DIR = Path(__file__).resolve().parent / "data"

def scrape_craigslist_cars(location='tucson', purveyor='owner', max_pages=7):
    """
    Scrape Craigslist cars/trucks by owner for Tucson
    Each page shows ~120 results; 7 pages ≈ 800 listings
    """
    all_listings = []
    base_url = f"https://{location}.craigslist.org/search/cta"
    
    for page in range(max_pages):
        # Build URL with pagination (s=0, s=120, s=240...)
        params = {
            'purveyor': purveyor,
            's': page * 120  # Craigslist pagination parameter
        }
        url = f"{base_url}?{urlencode(params)}"
        
        print(f"Scraping page {page+1}: {url}")
        
        try:
            # Use headers to mimic a real browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Craigslist embeds listing data in a JSON-LD script tag
            json_script = soup.select_one("script[id='ld_searchpage_results']")
            if not json_script:
                print("⚠️ No JSON-LD data found - page structure may have changed")
                break
                
            json_data = json.loads(json_script.text)
            items = json_data.get("itemListElement", [])
            
            for entry in items:
                item = entry.get("item", {})
                offers = item.get("offers", {})
                location_info = offers.get("availableAtOrFrom", {})
                address = location_info.get("address", {})
                images = item.get("image", [])
                
                listing = {
                    "title": item.get("name"),
                    "price": offers.get("price"),
                    "currency": offers.get("priceCurrency"),
                    "url": item.get("url"),
                    "image": images[0] if images else None,
                    "city": address.get("addressLocality"),
                    "region": address.get("addressRegion"),
                    "postal_code": address.get("postalCode"),
                    "date_posted": item.get("datePosted"),
                    "description": item.get("description", "")[:200] + "..."  # Truncate long descriptions
                }
                all_listings.append(listing)
            
            print(f"✓ Collected {len(all_listings)} listings so far")
            
            # ⏱️ CRITICAL: Rate limiting to avoid bans
            time.sleep(7)  # Wait 7 seconds between pages
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
            break
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse JSON: {e}")
            break
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            break
    
    return all_listings


def save_to_csv(listings, filename="tucson_cars_by_owner.csv"):
    if not listings:
        print("No data to save")
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    filename = DATA_DIR / filename
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=listings[0].keys())
        writer.writeheader()
        writer.writerows(listings)
    print(f"💾 Saved {len(listings)} listings to {filename}")


def save_to_json(listings, filename="tucson_cars_by_owner.json"):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    filename = DATA_DIR / filename
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(listings, f, indent=2, ensure_ascii=False)
    print(f"💾 Saved {len(listings)} listings to {filename}")


if __name__ == "__main__":
    print("🚗 Starting Craigslist Tucson cars scrape (owner listings)...")
    
    listings = scrape_craigslist_cars(
        location='tucson',
        purveyor='owner', 
        max_pages=7  # ~120 listings/page × 7 pages = ~840 results
    )
    
    print(f"\n✅ Finished! Collected {len(listings)} total listings")
    
    # Save in both formats
    save_to_csv(listings)
    save_to_json(listings)