"""Simple thread-safe in-memory TTL cache."""

import threading
import time
from typing import Any, Optional


class TTLCache:
    """Lightweight in-memory key-value cache with time-to-live expiration."""

    def __init__(self, default_ttl: int = 300, max_items: int = 256):
        self.default_ttl = max(0, int(default_ttl))
        self.max_items = max(16, int(max_items))
        self._store = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        if self.default_ttl <= 0:
            return None
        now = time.time()
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            expires_at, value = entry
            if now >= expires_at:
                self._store.pop(key, None)
                return None
            return value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        effective_ttl = self.default_ttl if ttl is None else max(0, int(ttl))
        if effective_ttl <= 0:
            return
        with self._lock:
            if len(self._store) >= self.max_items:
                # Evict oldest entry
                oldest_key = min(self._store.items(), key=lambda item: item[1][0])[0]
                self._store.pop(oldest_key, None)
            self._store[key] = (time.time() + effective_ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
