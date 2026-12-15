"""Currency converter for PoE 2 Trade Companion.

Rates come from the official Path of Exile 2 trade exchange endpoint and are
refreshed at most once every 60 seconds. The converter keeps the last known
good rates as a fallback when the trade API is unavailable or rate-limited.
"""

from __future__ import annotations

import os
import statistics
import threading
import time
from dataclasses import asdict, dataclass
from typing import Any

import requests

DEFAULT_LEAGUE = "Standard"
REFRESH_INTERVAL_SECONDS = 60
EXCHANGE_URL = "https://www.pathofexile.com/api/trade2/exchange/{league}"
USER_AGENT = (
    "PoE2TradeCompanion/3.0.0 (read-only companion; "
    "https://github.com/poe2-trade-companion/poe2-trade-companion)"
)
SUPPORTED_CURRENCIES = ("chaos", "divine", "exalted")


class CurrencyApiError(RuntimeError):
    """Raised when exchange rates cannot be retrieved from the trade API."""


@dataclass(frozen=True, slots=True)
class CurrencyRates:
    """Conversion rates expressed in chaos orbs."""

    chaos_to_divine: float  # chaos orbs per one Divine Orb
    exalted_to_chaos: float  # chaos orbs per one Exalted Orb
    updated_at: float = 0.0

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


class CurrencyConverter:
    """Fetches and caches chaos-based currency rates with a 60-second TTL."""

    def __init__(
        self,
        league: str | None = None,
        session: requests.Session | None = None,
        refresh_interval: int = REFRESH_INTERVAL_SECONDS,
        timeout: float = 12.0,
    ) -> None:
        self.league = league or os.environ.get("POE2_LEAGUE", DEFAULT_LEAGUE)
        self.refresh_interval = int(refresh_interval)
        self.timeout = float(timeout)
        self._session = session or requests.Session()
        self._lock = threading.Lock()
        self._rates: CurrencyRates | None = None
        self.last_error: str | None = None

    def get_rates(self, force: bool = False) -> CurrencyRates:
        """Return current rates, refreshing from the trade API at most once per 60 seconds."""
        now = time.time()
        cached = self._rates
        if not force and cached is not None and now - cached.updated_at < self.refresh_interval:
            return cached
        with self._lock:
            now = time.time()
            cached = self._rates
            if not force and cached is not None and now - cached.updated_at < self.refresh_interval:
                return cached
            try:
                chaos_to_divine = self._fetch_rate("divine", "chaos")
                exalted_to_chaos = self._fetch_rate("exalted", "chaos")
            except (CurrencyApiError, requests.RequestException, ValueError, KeyError, TypeError) as exc:
                self.last_error = str(exc)
                if self._rates is not None:
                    return self._rates
                raise CurrencyApiError(f"Unable to refresh currency rates: {exc}") from exc
            rates = CurrencyRates(
                chaos_to_divine=round(chaos_to_divine, 4),
                exalted_to_chaos=round(exalted_to_chaos, 4),
                updated_at=time.time(),
            )
            self._rates = rates
            self.last_error = None
            return rates

    def convert(
        self,
        amount: float,
        from_currency: str,
        to_currency: str,
        rates: CurrencyRates | None = None,
    ) -> float:
        """Convert ``amount`` between chaos, divine and exalted using cached rates."""
        source = from_currency.strip().lower()
        target = to_currency.strip().lower()
        if source not in SUPPORTED_CURRENCIES or target not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency pair: {from_currency} -> {to_currency}")
        current = rates if rates is not None else self.get_rates()
        if source == target:
            return float(amount)
        chaos_per_unit = self._chaos_per_unit(current)
        return float(amount) * chaos_per_unit[source] / chaos_per_unit[target]

    def invalidate(self) -> None:
        """Drop cached rates so the next call performs a refresh."""
        with self._lock:
            self._rates = None

    def _fetch_rate(self, have: str, want: str) -> float:
        url = EXCHANGE_URL.format(league=requests.utils.quote(self.league, safe=""))
        payload: dict[str, Any] = {
            "exchange": {
                "status": {"option": "online"},
                "have": [have],
                "want": [want],
            },
            "sort": {"have": "asc"},
        }
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        try:
            response = self._session.post(url, json=payload, headers=headers, timeout=self.timeout)
        except requests.RequestException as exc:
            raise CurrencyApiError(f"Exchange request failed: {exc}") from exc
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "unknown")
            raise CurrencyApiError(f"Trade API rate limit reached (Retry-After: {retry_after})")
        if response.status_code != 200:
            raise CurrencyApiError(f"Trade exchange endpoint returned HTTP {response.status_code}")
        try:
            data = response.json()
        except ValueError as exc:
            raise CurrencyApiError("Trade exchange endpoint returned invalid JSON") from exc
        if not isinstance(data, dict):
            raise CurrencyApiError("Trade exchange endpoint returned an unexpected payload")
        ratios = self._extract_ratios(data, have=have, want=want)
        if not ratios:
            raise CurrencyApiError(f"No exchange offers found for {have} -> {want}")
        return float(statistics.median(ratios))

    @staticmethod
    def _extract_ratios(data: dict[str, Any], have: str, want: str) -> list[float]:
        ratios: list[float] = []
        result = data.get("result")
        if not isinstance(result, dict):
            return ratios
        for entry in result.values():
            if not isinstance(entry, dict):
                continue
            listing = entry.get("listing")
            if not isinstance(listing, dict):
                continue
            offers = listing.get("offers")
            if not isinstance(offers, list):
                continue
            for offer in offers:
                if not isinstance(offer, dict):
                    continue
                item = offer.get("item") or {}
                exchange = offer.get("exchange") or {}
                item_amount = float(item.get("amount") or 0)
                exchange_amount = float(exchange.get("amount") or 0)
                if item_amount <= 0 or exchange_amount <= 0:
                    continue
                if str(item.get("currency", "")).lower() != have:
                    continue
                if str(exchange.get("currency", "")).lower() != want:
                    continue
                ratios.append(exchange_amount / item_amount)
        return ratios

    @staticmethod
    def _chaos_per_unit(rates: CurrencyRates) -> dict[str, float]:
        if rates.chaos_to_divine <= 0 or rates.exalted_to_chaos <= 0:
            raise ValueError("Currency rates must be positive")
        return {"chaos": 1.0, "divine": rates.chaos_to_divine, "exalted": rates.exalted_to_chaos}
