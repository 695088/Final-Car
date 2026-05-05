"""Persist watchlist keys to watchlist.json next to cars.json."""

from __future__ import annotations

import json
import os
import tempfile
from typing import Iterable


class WatchlistStore:
    def __init__(self, path: str):
        self.path = path
        self._keys: set[str] = set()
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            self._keys = set()
            return
        with open(self.path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                data = {}
        keys = data.get("keys")
        if isinstance(keys, list):
            self._keys = {str(k) for k in keys}
        else:
            self._keys = set()

    def __contains__(self, key: str) -> bool:
        return key in self._keys

    def add(self, key: str) -> None:
        self._keys.add(key)
        self.save()

    def remove(self, key: str) -> None:
        self._keys.discard(key)
        self.save()

    def replace(self, keys: Iterable[str]) -> None:
        self._keys = set(keys)
        self.save()

    def list_keys(self) -> list[str]:
        return sorted(self._keys)

    def save(self) -> None:
        d = os.path.dirname(self.path) or "."
        os.makedirs(d, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".watchlist-", suffix=".json", dir=d)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"keys": sorted(self._keys)}, f, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        except Exception:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    def __len__(self) -> int:
        return len(self._keys)
