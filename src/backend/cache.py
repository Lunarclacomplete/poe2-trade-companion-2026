"""SQLite-backed offline price cache for PoE 2 Trade Companion.

Price summaries are keyed by a stable item hash and kept for seven days.
Expired entries are removed lazily on read and by ``purge_expired``.
The cache stores only item hashes and computed prices: no personal data,
no account names, no session identifiers.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CACHE_TTL_SECONDS = 7 * 24 * 60 * 60  # seven days
DEFAULT_APP_DIR_NAME = "poe2-trade-companion"


def default_cache_path() -> Path:
    """Return the default cache database location for the current user."""
    override = os.environ.get("POE2_COMPANION_CACHE")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / DEFAULT_APP_DIR_NAME / "price-cache.sqlite3"
    xdg_cache = os.environ.get("XDG_CACHE_HOME")
    if xdg_cache:
        return Path(xdg_cache) / DEFAULT_APP_DIR_NAME / "price-cache.sqlite3"
    return Path.home() / ".cache" / DEFAULT_APP_DIR_NAME / "price-cache.sqlite3"


@dataclass(frozen=True, slots=True)
class CachedPrice:
    """A single cached price entry."""

    item_hash: str
    price: Any
    timestamp: float

    def is_expired(self, now: float | None = None, ttl_seconds: int = CACHE_TTL_SECONDS) -> bool:
        current = time.time() if now is None else now
        return current - self.timestamp > ttl_seconds


class PriceCache:
    """Thread-safe SQLite cache with a fixed seven-day retention window."""

    def __init__(
        self,
        db_path: str | os.PathLike[str] | None = None,
        ttl_seconds: int = CACHE_TTL_SECONDS,
    ) -> None:
        self.path = Path(db_path) if db_path is not None else default_cache_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.ttl_seconds = int(ttl_seconds)
        self._lock = threading.Lock()
        self._connection = sqlite3.connect(str(self.path), check_same_thread=False)
        self._connection.execute("PRAGMA journal_mode=WAL")
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock, self._connection:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS prices (
                    item_hash TEXT PRIMARY KEY,
                    price_json TEXT NOT NULL,
                    timestamp REAL NOT NULL
                )
                """
            )
            self._connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_prices_timestamp ON prices(timestamp)"
            )

    def save_price(self, item_hash: str, price: Any, timestamp: float | None = None) -> None:
        """Insert or replace a price entry for ``item_hash``."""
        if not item_hash:
            raise ValueError("item_hash must not be empty")
        stamp = time.time() if timestamp is None else float(timestamp)
        payload = json.dumps(price, ensure_ascii=False, separators=(",", ":"))
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO prices (item_hash, price_json, timestamp)
                VALUES (?, ?, ?)
                ON CONFLICT(item_hash) DO UPDATE SET
                    price_json = excluded.price_json,
                    timestamp = excluded.timestamp
                """,
                (item_hash, payload, stamp),
            )

    def get_price(self, item_hash: str) -> Any | None:
        """Return the cached price or ``None`` when missing or older than seven days."""
        now = time.time()
        with self._lock, self._connection:
            row = self._connection.execute(
                "SELECT price_json, timestamp FROM prices WHERE item_hash = ?",
                (item_hash,),
            ).fetchone()
            if row is None:
                return None
            payload, stamp = row
            if now - float(stamp) > self.ttl_seconds:
                self._connection.execute("DELETE FROM prices WHERE item_hash = ?", (item_hash,))
                return None
        try:
            return json.loads(payload)
        except json.JSONDecodeError:
            return None

    def get_entry(self, item_hash: str) -> CachedPrice | None:
        """Return the cached price together with its timestamp."""
        now = time.time()
        with self._lock, self._connection:
            row = self._connection.execute(
                "SELECT price_json, timestamp FROM prices WHERE item_hash = ?",
                (item_hash,),
            ).fetchone()
            if row is None:
                return None
            payload, stamp = row
            stamp_float = float(stamp)
            if now - stamp_float > self.ttl_seconds:
                self._connection.execute("DELETE FROM prices WHERE item_hash = ?", (item_hash,))
                return None
        try:
            return CachedPrice(item_hash=item_hash, price=json.loads(payload), timestamp=stamp_float)
        except json.JSONDecodeError:
            return None

    def purge_expired(self, now: float | None = None) -> int:
        """Delete expired entries and return how many rows were removed."""
        current = time.time() if now is None else now
        cutoff = current - self.ttl_seconds
        with self._lock, self._connection:
            cursor = self._connection.execute("DELETE FROM prices WHERE timestamp < ?", (cutoff,))
            return int(cursor.rowcount)

    def count(self) -> int:
        """Return the number of stored entries."""
        with self._lock:
            row = self._connection.execute("SELECT COUNT(*) FROM prices").fetchone()
            return int(row[0]) if row else 0

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def __enter__(self) -> "PriceCache":
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()
