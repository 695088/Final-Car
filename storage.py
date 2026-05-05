import json
import os
import tempfile
from typing import Iterable

from models import Listing


class JsonStore:
    """Append-or-update JSON file keyed by 'source:listing_id'."""

    def __init__(self, path: str):
        self.path = path
        self._data: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            self._data = {}
            return
        with open(self.path, "r", encoding="utf-8") as f:
            try:
                loaded = json.load(f)
            except json.JSONDecodeError:
                loaded = {}
        if isinstance(loaded, list):
            self._data = {f"{r.get('source')}:{r.get('listing_id')}": r for r in loaded}
        elif isinstance(loaded, dict):
            self._data = loaded
        else:
            self._data = {}

    def __contains__(self, key: str) -> bool:
        return key in self._data

    def upsert(self, listing: Listing) -> bool:
        """Returns True if newly added, False if it was already present (still updates fields)."""
        key = listing.key()
        existed = key in self._data
        if existed:
            merged = {**self._data[key], **{k: v for k, v in listing.to_dict().items() if v not in (None, [], {})}}
            self._data[key] = merged
        else:
            self._data[key] = listing.to_dict()
        return not existed

    def upsert_many(self, listings: Iterable[Listing]) -> tuple[int, int]:
        added = updated = 0
        for li in listings:
            if self.upsert(li):
                added += 1
            else:
                updated += 1
        return added, updated

    def save(self) -> None:
        d = os.path.dirname(self.path) or "."
        os.makedirs(d, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".cars-", suffix=".json", dir=d)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False, sort_keys=True)
            os.replace(tmp, self.path)
        except Exception:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    def __len__(self) -> int:
        return len(self._data)
