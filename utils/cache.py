"""
Simple async-safe in-memory cache with TTL support.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any, Optional

import config

log = logging.getLogger(__name__)


class SimpleCache:
    """Thread-safe in-memory cache with optional disk persistence."""

    def __init__(self, default_ttl: int = 300) -> None:
        self._default_ttl = default_ttl
        self._store: dict[str, tuple[Any, float]] = {}  # key -> (value, expires_at)
        self._lock = asyncio.Lock()
        self._disk_dir = config.CACHE_DIR
        self._disk_dir.mkdir(parents=True, exist_ok=True)

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            value, expires_at = entry
            if time.monotonic() > expires_at:
                del self._store[key]
                return None
            return value

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        ttl = ttl if ttl is not None else self._default_ttl
        async with self._lock:
            self._store[key] = (value, time.monotonic() + ttl)

    async def delete(self, key: str) -> None:
        async with self._lock:
            self._store.pop(key, None)

    async def clear(self) -> None:
        async with self._lock:
            self._store.clear()

    # ── Disk helpers ──────────────────────────────────────────────────────────

    def _disk_path(self, key: str) -> Path:
        safe = key.replace("/", "_").replace(":", "_")
        return self._disk_dir / f"{safe}.json"

    async def save_to_disk(self, key: str, value: Any) -> None:
        """Persist a value to disk (JSON). Non-fatal on failure."""
        try:
            path = self._disk_path(key)
            path.write_text(json.dumps({"ts": time.time(), "data": value}))
        except Exception as exc:
            log.warning("Cache disk write failed for '%s': %s", key, exc)

    async def load_from_disk(self, key: str, max_age: int = 3600) -> Optional[Any]:
        """Load a value from disk if it exists and is fresh enough."""
        try:
            path = self._disk_path(key)
            if not path.exists():
                return None
            payload = json.loads(path.read_text())
            if time.time() - payload["ts"] > max_age:
                return None
            return payload["data"]
        except Exception as exc:
            log.warning("Cache disk read failed for '%s': %s", key, exc)
            return None
