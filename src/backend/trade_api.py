"""Read-only client for the official Path of Exile 2 trade API.

The client sends one logical trade query per call:
1. ``POST /api/trade2/search/{league}`` returns a query id and matching ids.
2. ``GET /api/trade2/fetch/{ids}?query={query_id}`` returns listing details.

It follows the GGG third-party policy: the companion never reads game memory,
never sends game inputs, and spaces requests out while honoring 429 responses
and the ``Retry-After`` header.
"""

from __future__ import annotations

import os
import statistics
import threading
import time
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

import requests

DEFAULT_LEAGUE = "Standard"
BASE_URL = "https://www.pathofexile.com/api/trade2"
USER_AGENT = (
    "PoE2TradeCompanion/3.0.0 (read-only companion; "
    "https://github.com/poe2-trade-companion/poe2-trade-companion)"
)
MAX_FETCH_IDS = 10  # official fetch endpoint accepts up to 10 result ids per call

_RARITY_OPTIONS = {
    "normal": "normal",
    "magic": "magic",
    "rare": "rare",
    "unique": "unique",
}


class TradeApiError(RuntimeError):
    """Raised when the trade API returns an unexpected response."""


class RateLimitError(TradeApiError):
    """Raised when the trade API returns HTTP 429."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


@dataclass(frozen=True, slots=True)
class PriceResult:
    """Aggregated price summary for one item."""

    low: float
    median: float
    high: float
    currency: str = "chaos"
    sample_size: int = 0
    updated_at: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class Listing:
    """One live search or price check listing."""

    id: str
    item_name: str
    price_amount: float
    price_currency: str
    seller: str
    listed_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class TradeApiClient:
    """Thin read-only wrapper around the PoE 2 trade endpoints."""

    def __init__(
        self,
        league: str | None = None,
        session: requests.Session | None = None,
        timeout: float = 20.0,
        min_request_interval: float = 0.35,
        max_rate_limit_wait: float = 5.0,
    ) -> None:
        self.league = league or os.environ.get("POE2_LEAGUE", DEFAULT_LEAGUE)
        self.timeout = float(timeout)
        self.min_request_interval = float(min_request_interval)
        self.max_rate_limit_wait = float(max_rate_limit_wait)
        self._session = session or requests.Session()
        self._last_request_at = 0.0
        self._throttle_lock = threading.Lock()

    # ------------------------------------------------------------------ HTTP
    def _wait_for_local_slot(self) -> None:
        with self._throttle_lock:
            now = time.monotonic()
            delay = self.min_request_interval - (now - self._last_request_at)
            if delay > 0:
                time.sleep(delay)
            self._last_request_at = time.monotonic()

    def _request(self, method: str, url: str, **kwargs: Any) -> dict[str, Any]:
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        wait_budget = self.max_rate_limit_wait
        while True:
            self._wait_for_local_slot()
            try:
                response = self._session.request(
                    method,
                    url,
                    headers=headers,
                    timeout=self.timeout,
                    **kwargs,
                )
            except requests.RequestException as exc:
                raise TradeApiError(f"Trade API request failed: {exc}") from exc
            if response.status_code == 429:
                retry_after = self._parse_retry_after(response.headers.get("Retry-After"))
                wait_for = retry_after if retry_after is not None else 1.0
                if wait_for <= wait_budget:
                    wait_budget -= wait_for
                    time.sleep(wait_for)
                    continue
                raise RateLimitError(
                    "Trade API rate limit reached. Wait for the limit window to reset before trying again.",
                    retry_after=retry_after,
                )
            if response.status_code != 200:
                detail = response.text[:200].replace("\n", " ").strip()
                raise TradeApiError(f"Trade API returned HTTP {response.status_code}: {detail}")
            try:
                data = response.json()
            except ValueError as exc:
                raise TradeApiError("Trade API returned invalid JSON") from exc
            if not isinstance(data, dict):
                raise TradeApiError("Trade API returned an unexpected payload")
            return data

    @staticmethod
    def _parse_retry_after(value: str | None) -> float | None:
        if not value:
            return None
        try:
            return max(0.0, float(value))
        except ValueError:
            return None

    # ------------------------------------------------------------------ Query
    def build_query(self, item_data: Any) -> dict[str, Any]:
        """Build a trade search payload from parsed item data.

        Raw modifier text does not map one-to-one to trade stat ids; exact stat
        filters require the stat id dataset published with the game. This base
        query uses the display name, base type and rarity, which works without
        extra data files and keeps every price check to a single query.
        """
        name = str(getattr(item_data, "name", "") or "").strip()
        base_type = str(getattr(item_data, "base_type", "") or "").strip()
        rarity = str(getattr(item_data, "rarity", "") or "").strip().lower()
        query: dict[str, Any] = {
            "status": {"option": "online"},
            "stats": [{"type": "and", "filters": []}],
        }
        if rarity in _RARITY_OPTIONS:
            query["filters"] = {
                "type_filters": {"filters": {"rarity": {"option": _RARITY_OPTIONS[rarity]}}}
            }
        if rarity == "unique" and name:
            query["name"] = name
            if base_type:
                query["type"] = base_type
        else:
            display_type = base_type or name
            if display_type:
                query["type"] = display_type
        return {"query": query, "sort": {"price": "asc"}}

    def _search(self, payload: dict[str, Any]) -> tuple[str, list[str], int]:
        url = f"{BASE_URL}/search/{requests.utils.quote(self.league, safe='')}"
        data = self._request("POST", url, json=payload)
        query_id = data.get("id")
        result_ids = data.get("result")
        if not isinstance(query_id, str) or not query_id:
            raise TradeApiError("Trade search response is missing the query id")
        if not isinstance(result_ids, list):
            result_ids = []
        total = int(data.get("total") or len(result_ids))
        return query_id, [str(value) for value in result_ids], total

    def _fetch(self, query_id: str, item_ids: Sequence[str]) -> list[Listing]:
        if not item_ids:
            return []
        ids_path = ",".join(item_ids[:MAX_FETCH_IDS])
        url = f"{BASE_URL}/fetch/{ids_path}"
        data = self._request("GET", url, params={"query": query_id})
        raw_results = data.get("result")
        if not isinstance(raw_results, list):
            raise TradeApiError("Trade fetch response is missing results")
        listings: list[Listing] = []
        for entry in raw_results:
            listing = self._parse_listing(entry)
            if listing is not None:
                listings.append(listing)
        return listings

    @staticmethod
    def _parse_listing(entry: Any) -> Listing | None:
        if not isinstance(entry, Mapping):
            return None
        listing_data = entry.get("listing")
        item_data = entry.get("item")
        if not isinstance(listing_data, Mapping) or not isinstance(item_data, Mapping):
            return None
        price = listing_data.get("price")
        if not isinstance(price, Mapping):
            return None
        try:
            amount = float(price.get("amount") or 0)
        except (TypeError, ValueError):
            return None
        if amount <= 0:
            return None
        currency = str(price.get("currency") or "chaos").lower()
        account = listing_data.get("account")
        seller = ""
        if isinstance(account, Mapping):
            seller = str(account.get("name") or account.get("lastCharacterName") or "")
        item_name = str(item_data.get("name") or "").strip()
        type_line = str(item_data.get("typeLine") or "").strip()
        if item_name and type_line and item_name.lower() != type_line.lower():
            display_name = f"{item_name} {type_line}".strip()
        else:
            display_name = item_name or type_line
        return Listing(
            id=str(entry.get("id") or ""),
            item_name=display_name,
            price_amount=amount,
            price_currency=currency,
            seller=seller,
            listed_at=str(listing_data.get("indexed") or ""),
        )

    # ------------------------------------------------------------- Public API
    def search_item(self, item_data: Any) -> PriceResult:
        """Return low / median / high price for ``item_data`` from one trade query."""
        payload = self.build_query(item_data)
        query_id, item_ids, _total = self._search(payload)
        if not item_ids:
            return PriceResult(
                low=0.0,
                median=0.0,
                high=0.0,
                currency="chaos",
                sample_size=0,
                updated_at=time.time(),
            )
        listings = self._fetch(query_id, item_ids[:MAX_FETCH_IDS])
        return self._summarize_listings(listings)

    @staticmethod
    def _summarize_listings(listings: Sequence[Listing]) -> PriceResult:
        if not listings:
            return PriceResult(
                low=0.0,
                median=0.0,
                high=0.0,
                currency="chaos",
                sample_size=0,
                updated_at=time.time(),
            )
        currency_counts: dict[str, int] = {}
        for listing in listings:
            currency_counts[listing.price_currency] = currency_counts.get(listing.price_currency, 0) + 1
        currency = max(currency_counts, key=lambda key: (currency_counts[key], key == "chaos"))
        prices = sorted(
            listing.price_amount for listing in listings if listing.price_currency == currency
        )
        if not prices:
            return PriceResult(
                low=0.0,
                median=0.0,
                high=0.0,
                currency=currency,
                sample_size=0,
                updated_at=time.time(),
            )
        return PriceResult(
            low=float(prices[0]),
            median=float(statistics.median(prices)),
            high=float(prices[-1]),
            currency=currency,
            sample_size=len(prices),
            updated_at=time.time(),
        )

    def search_live(self, criteria: Any, limit: int = 20) -> list[Listing]:
        """Run a live search snapshot for ``criteria`` and return matching listings.

        ``criteria`` can be an ItemData-like object, a plain search string, or a
        ready trade query mapping. The desktop UI calls this on a fixed polling
        interval and diffs listing ids to surface notifications, so each call
        performs exactly one search request plus one fetch request.
        """
        payload = self._normalize_criteria(criteria)
        query_id, item_ids, _total = self._search(payload)
        if not item_ids:
            return []
        selected = item_ids[: max(1, min(int(limit), MAX_FETCH_IDS))]
        return self._fetch(query_id, selected)

    def _normalize_criteria(self, criteria: Any) -> dict[str, Any]:
        if isinstance(criteria, Mapping):
            if "query" in criteria:
                return dict(criteria)
            query: dict[str, Any] = {
                "status": {"option": "online"},
                "stats": [{"type": "and", "filters": []}],
            }
            for key in ("name", "type", "term"):
                value = criteria.get(key)
                if isinstance(value, str) and value.strip():
                    query[key] = value.strip()
            rarity = str(criteria.get("rarity") or "").strip().lower()
            if rarity in _RARITY_OPTIONS:
                query["filters"] = {
                    "type_filters": {"filters": {"rarity": {"option": _RARITY_OPTIONS[rarity]}}}
                }
            if "term" not in query and "name" not in query and "type" not in query:
                raise ValueError("Live search criteria must include a name, type or term")
            return {"query": query, "sort": {"price": "asc"}}
        if isinstance(criteria, str):
            text = criteria.strip()
            if not text:
                raise ValueError("Live search criteria must not be empty")
            return {
                "query": {
                    "status": {"option": "online"},
                    "term": text,
                    "stats": [{"type": "and", "filters": []}],
                },
                "sort": {"price": "asc"},
            }
        # ItemData-like object.
        return self.build_query(criteria)

    def close(self) -> None:
        self._session.close()

    def __enter__(self) -> "TradeApiClient":
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()
