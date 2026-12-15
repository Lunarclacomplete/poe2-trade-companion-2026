"""Entry point for the PoE 2 Trade Companion backend.

The backend speaks newline-delimited JSON over stdin/stdout so the Electron
desktop shell can call it without opening network ports:

    {"id": 1, "method": "price_check", "params": {"text": "..."}}
    {"id": 1, "result": {...}}

Supported methods: ping, parse_item, price_check, live_search, get_rates,
convert. Logs go to stderr only, stdout carries protocol frames.

Design rule: one key press -> one clipboard read -> one trade query.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from cache import PriceCache
    from clipboard_reader import ClipboardReader, compute_item_hash
    from currency_converter import CurrencyApiError, CurrencyConverter
    from trade_api import RateLimitError, TradeApiClient, TradeApiError
else:
    from .cache import PriceCache
    from .clipboard_reader import ClipboardReader, compute_item_hash
    from .currency_converter import CurrencyApiError, CurrencyConverter
    from .trade_api import RateLimitError, TradeApiClient, TradeApiError

VERSION = "3.0.0"
LOGGER = logging.getLogger("poe2_trade_companion.backend")

Handler = Callable[[dict[str, Any]], Any]


class BackendService:
    """Wire clipboard parsing, cache, trade API and currency conversion together."""

    def __init__(
        self,
        league: str | None = None,
        cache_path: str | os.PathLike[str] | None = None,
        clipboard: ClipboardReader | None = None,
        trade_client: TradeApiClient | None = None,
        converter: CurrencyConverter | None = None,
        cache: PriceCache | None = None,
    ) -> None:
        self.league = league or os.environ.get("POE2_LEAGUE", "Standard")
        self.clipboard = clipboard or ClipboardReader()
        self.trade = trade_client or TradeApiClient(league=self.league)
        self.converter = converter or CurrencyConverter(league=self.league)
        self.cache = cache or PriceCache(cache_path)
        self._handlers: dict[str, Handler] = {
            "ping": self._handle_ping,
            "parse_item": self._handle_parse_item,
            "price_check": self._handle_price_check,
            "live_search": self._handle_live_search,
            "get_rates": self._handle_get_rates,
            "convert": self._handle_convert,
        }

    def call(self, method: str, params: dict[str, Any] | None = None) -> Any:
        handler = self._handlers.get(method)
        if handler is None:
            raise ValueError(f"Unknown backend method: {method!r}")
        return handler(params or {})

    def close(self) -> None:
        for resource in (self.trade, self.cache):
            close = getattr(resource, "close", None)
            if callable(close):
                close()

    def _handle_ping(self, params: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "poe2-trade-companion",
            "version": VERSION,
            "league": self.league,
            "read_only": True,
        }

    def _handle_parse_item(self, params: dict[str, Any]) -> dict[str, Any]:
        text = params.get("text", "")
        if not isinstance(text, str):
            raise ValueError("text must be a string")
        item = self.clipboard.parse_item(text)
        return {"item": item.to_dict(), "item_hash": compute_item_hash(item)}

    def _handle_price_check(self, params: dict[str, Any]) -> dict[str, Any]:
        text = params.get("text")
        if text is None:
            # Single clipboard read per key press: this is the only read point.
            text = self.clipboard.read_clipboard()
        if not isinstance(text, str):
            raise ValueError("text must be a string")
        if not text.strip():
            raise ValueError(
                "Clipboard is empty. Copy an item in game with Ctrl+C, then press Ctrl+D."
            )
        item = self.clipboard.parse_item(text)
        item_hash = compute_item_hash(item)
        use_cache = bool(params.get("use_cache", True))
        if use_cache:
            cached = self.cache.get_price(item_hash)
            if isinstance(cached, dict):
                cached_price = dict(cached)
                cached_price["source"] = "cache"
                return {"item": item.to_dict(), "price": cached_price, "item_hash": item_hash}
        result = self.trade.search_item(item)
        payload = result.to_dict()
        self.cache.save_price(item_hash, payload, time.time())
        live_price = dict(payload)
        live_price["source"] = "live"
        return {"item": item.to_dict(), "price": live_price, "item_hash": item_hash}

    def _handle_live_search(self, params: dict[str, Any]) -> dict[str, Any]:
        criteria = params.get("criteria", params.get("query", ""))
        limit = int(params.get("limit", 20))
        limit = max(1, min(limit, 20))
        listings = self.trade.search_live(criteria, limit=limit)
        return {"listings": [listing.to_dict() for listing in listings]}

    def _handle_get_rates(self, params: dict[str, Any]) -> dict[str, Any]:
        rates = self.converter.get_rates(force=bool(params.get("force", False)))
        return rates.to_dict()

    def _handle_convert(self, params: dict[str, Any]) -> dict[str, Any]:
        try:
            amount = float(params.get("amount", 0))
        except (TypeError, ValueError) as exc:
            raise ValueError("amount must be a number") from exc
        from_currency = str(params.get("from_currency", params.get("from", "chaos")))
        to_currency = str(params.get("to_currency", params.get("to", "chaos")))
        rates = self.converter.get_rates()
        value = self.converter.convert(amount, from_currency, to_currency, rates=rates)
        return {
            "amount": amount,
            "from_currency": from_currency.lower(),
            "to_currency": to_currency.lower(),
            "value": round(value, 4),
            "rates": rates.to_dict(),
        }


def _error_payload(request_id: Any, exc: Exception) -> dict[str, Any]:
    if isinstance(exc, RateLimitError):
        return {
            "id": request_id,
            "error": {
                "type": "rate_limit",
                "message": str(exc),
                "retry_after": exc.retry_after,
            },
        }
    if isinstance(exc, CurrencyApiError):
        return {"id": request_id, "error": {"type": "currency_api", "message": str(exc)}}
    if isinstance(exc, TradeApiError):
        return {"id": request_id, "error": {"type": "trade_api", "message": str(exc)}}
    if isinstance(exc, (ValueError, TypeError)):
        return {"id": request_id, "error": {"type": "invalid_request", "message": str(exc)}}
    LOGGER.exception("Unhandled backend error")
    return {"id": request_id, "error": {"type": "internal", "message": "Internal backend error"}}


def handle_request(service: BackendService, request: Any) -> dict[str, Any]:
    if not isinstance(request, dict):
        return {
            "id": None,
            "error": {"type": "invalid_request", "message": "Request must be a JSON object"},
        }
    request_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}
    try:
        if not isinstance(method, str) or not method:
            raise ValueError("Request must include a method name")
        if not isinstance(params, dict):
            raise ValueError("Request params must be a JSON object")
        result = service.call(method, params)
        return {"id": request_id, "result": result}
    except Exception as exc:  # noqa: BLE001 - protocol boundary converts all errors to frames
        return _error_payload(request_id, exc)


def main() -> int:
    logging.basicConfig(
        level=os.environ.get("POE2_LOG_LEVEL", "INFO").upper(),
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    service = BackendService()
    LOGGER.info("PoE 2 Trade Companion backend %s ready (read-only)", VERSION)
    try:
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                request = json.loads(line)
            except json.JSONDecodeError as exc:
                response = {
                    "id": None,
                    "error": {"type": "invalid_json", "message": f"Invalid JSON: {exc.msg}"},
                }
            else:
                response = handle_request(service, request)
            sys.stdout.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
            sys.stdout.flush()
    except KeyboardInterrupt:
        LOGGER.info("Backend interrupted")
    finally:
        service.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
