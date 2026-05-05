from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Listing:
    source: str                       # "craigslist" or "facebook"
    listing_id: str                   # source-specific id
    url: str
    title: Optional[str] = None
    price: Optional[int] = None
    currency: str = "USD"

    year: Optional[int] = None
    make: Optional[str] = None
    model: Optional[str] = None
    trim: Optional[str] = None

    vin: Optional[str] = None
    odometer_miles: Optional[int] = None

    condition: Optional[str] = None
    fuel: Optional[str] = None
    transmission: Optional[str] = None
    drive: Optional[str] = None
    cylinders: Optional[str] = None
    paint_color: Optional[str] = None
    title_status: Optional[str] = None
    body_type: Optional[str] = None
    size: Optional[str] = None

    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    seller_type: Optional[str] = None  # "owner" | "dealer"

    description: Optional[str] = None
    images: list[str] = field(default_factory=list)
    attributes_raw: dict = field(default_factory=dict)

    posted_at: Optional[str] = None    # ISO8601
    updated_at: Optional[str] = None   # ISO8601
    scraped_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def key(self) -> str:
        return f"{self.source}:{self.listing_id}"

    def to_dict(self) -> dict:
        return asdict(self)
