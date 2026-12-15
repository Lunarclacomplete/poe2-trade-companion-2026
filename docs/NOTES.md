# Developer Notes

Internal implementation notes for **PoE 2 Trade Companion** v3.0.0.

## 1. Compliance Model: One Key Press, One Clipboard Read, One Trade Query

The companion is deliberately read-only and follows the GGG third-party policy:

- **No game memory access.** The companion never opens the game process, never injects code and never inspects memory.
- **No input sending.** The companion never sends keystrokes, mouse events or clicks to the game. The user copies item text manually with `Ctrl+C` using the game UI.
- **One key press -> one clipboard read -> one trade query.**
  1. `Ctrl+D` is registered in the Electron shell as a global shortcut (`electron/main.cjs`).
  2. The shell notifies the renderer, the Price Check view calls `price_check`.
  3. The Electron IPC handler reads `clipboard.readText()` exactly once and passes that snapshot as the `text` parameter.
  4. `BackendService._handle_price_check` parses the snapshot, builds the item hash and checks the seven-day cache.
  5. On a cache miss the backend sends at most one logical trade query: one search request plus one fetch request for the top result ids.
- Raw clipboard text is kept in memory only for the duration of the request and is never written to disk. The cache stores only the item hash, the computed price summary and a timestamp.
- `src/backend/clipboard_reader.py` contains the standalone `read_clipboard()` stub marked `# TODO: replace with actual clipboard read`. The desktop shell performs the real read and injects the text into `price_check`. If you replace the stub (for example with a platform clipboard library), keep it as the single read point so one user action still maps to one read.

## 2. How Clipboard Parsing Works

Path of Exile 2 copies item text in blocks separated by lines of dashes (`--------`). `ClipboardReader.parse_item(text)` performs a deterministic, stateless parse:

1. Normalize line endings (`\r\n` and `\r` to `\n`), strip the BOM and trim surrounding whitespace.
2. Split the text into non-empty blocks on separator lines matching `^\s*-{8,}\s*$`.
3. Read the header block:
   - `Item Class: ...` becomes `item_class`;
   - `Rarity: ...` becomes the normalized title (`Normal`, `Magic`, `Rare`, `Unique`, `Currency`, `Gem`, ...);
   - the remaining header lines become the item name and base type. Two lines mean `name` + `base_type`; a single line is used for all (for example `Chaos Orb`).
4. Walk the remaining blocks:
   - skip property lines whose key is in `PROPERTY_KEYS` (`Quality`, `Physical Damage`, `Elemental Damage`, `Requirements`, `Level`, `Str`, `Dex`, `Int`, `Sockets`, `Item Level`, `Stack Size`, ...);
   - skip status flags such as `Corrupted`, `Unidentified`, `Mirrored`;
   - keep every other line in `mods`.
5. Extract `Item Level` with a regex when present.

`compute_item_hash(item)` builds a canonical JSON object from the lowercased name, base type, rarity and mods, then returns its SHA-256 hex digest. That hash is the cache key.

### Parsing Limitations

- The property key table is English-first. Localized clients need localized property keys added to `PROPERTY_KEYS`, or the parser will treat property lines as mods.
- Rare item names are not unique trade filters on the official API. `build_query` uses the item name only for `Unique` items and always falls back to base type for other rarities.
- Raw modifier text does not map one-to-one to trade stat ids. Exact modifier filtering requires the stat id dataset published alongside the game. The base query intentionally filters by name, base type and rarity only, which keeps a price check to a single query without extra data files.

## 3. Trade API and Rate Limits

Endpoints used (official Path of Exile 2 trade API, base `https://www.pathofexile.com/api/trade2`):

| Purpose | Method and path |
| --- | --- |
| Search | `POST /search/{league}` |
| Fetch listings | `GET /fetch/{ids}?query={query_id}` |
| Currency exchange | `POST /exchange/{league}` |

`TradeApiClient.search_item(item_data)` builds the query, runs the search, fetches up to 10 listings and returns `PriceResult { low, median, high, currency, sample_size, updated_at }`. The summary uses the most common currency among the returned listings; if listings use mixed currencies the minority currencies are ignored rather than converted silently.

`TradeApiClient.search_live(criteria)` returns `List<Listing>` from one search + fetch pair. The UI calls it on a 10-second polling interval while a live search is running and diffs listing ids to highlight new entries as notifications.

### Rate-Limit Behavior

The official trade API enforces per-IP rate limits and can return HTTP 429 with a `Retry-After` header. It can also slow down or become unavailable during league launches.

The client handles this as follows:

- `min_request_interval` (default 0.35 s) spaces out requests locally.
- Short rate-limit waits up to `max_rate_limit_wait` (default 5 s) are honored once; larger waits raise `RateLimitError` with the parsed `retry_after` value.
- The backend serializes `RateLimitError` as `{ "type": "rate_limit", "message": ..., "retry_after": ... }` so the UI can show a clear message.
- There are no parallel bursts and no retry loops. A cache hit sends zero trade requests; currency rates allow at most one refresh per 60 seconds.
- The `User-Agent` identifies the companion as a read-only tool. No session cookies or account credentials are stored or sent; only public trade endpoints are queried.

If the API responds with an unexpected status or payload, `TradeApiError` is raised and surfaced in the UI. Check the league name (`POE2_LEAGUE`) and whether the trade API is reachable.

## 4. Currency Converter

`CurrencyConverter.get_rates()` returns `CurrencyRates { chaos_to_divine, exalted_to_chaos, updated_at }`:

- `chaos_to_divine` is the number of Chaos Orbs per one Divine Orb.
- `exalted_to_chaos` is the number of Chaos Orbs per one Exalted Orb.

The method is lazy and thread-safe: results are cached in memory for 60 seconds (`refresh_interval`), guarded by a lock, and fetched from `POST /api/trade2/exchange/{league}`. For each pair the converter reads the offers in the response, keeps offers where `item` is the source currency and `exchange` is the target currency, computes the ratio for each offer and takes the median. On a network or API failure the last known good rates are returned when available; otherwise `CurrencyApiError` is raised.

`convert(amount, from_currency, to_currency)` converts through Chaos as the base unit and supports `chaos`, `divine` and `exalted`.

## 5. Offline Cache

`PriceCache` is a thread-safe SQLite cache with a fixed seven-day retention (`CACHE_TTL_SECONDS = 7 * 24 * 60 * 60`):

```sql
CREATE TABLE IF NOT EXISTS prices (
    item_hash TEXT PRIMARY KEY,
    price_json TEXT NOT NULL,
    timestamp REAL NOT NULL
);
```

- `save_price(item_hash, price, timestamp)` inserts or replaces an entry. `price` is stored as compact JSON.
- `get_price(item_hash)` returns the stored price or `None` when the entry is missing or older than seven days; expired rows are deleted lazily on read.
- `purge_expired()` removes all expired rows and returns the count.
- Default database path: `%LOCALAPPDATA%\poe2-trade-companion\price-cache.sqlite3` on Windows, `$XDG_CACHE_HOME/poe2-trade-companion/price-cache.sqlite3` or `~/.cache/poe2-trade-companion/price-cache.sqlite3` elsewhere. Override with `POE2_COMPANION_CACHE`.
- Only item hashes, price summaries and timestamps are stored. There is no telemetry and no personal data.

## 6. Backend Protocol

The backend process reads newline-delimited JSON from stdin and writes one JSON response per request to stdout. Logs go to stderr only.

Request:

```json
{"id": 1, "method": "price_check", "params": {"text": "..."}}
```

Success response:

```json
{"id": 1, "result": {"item": {}, "price": {}, "item_hash": "..."}}
```

Error response:

```json
{"id": 1, "error": {"type": "rate_limit", "message": "...", "retry_after": 42}}
```

| Method | Params | Result |
| --- | --- | --- |
| `ping` | none | service status, version, league, `read_only: true` |
| `parse_item` | `text` | parsed `ItemData` and item hash |
| `price_check` | optional `text`, `use_cache` | item, price summary with `source` (`live` or `cache`), item hash |
| `live_search` | `criteria`, optional `limit` (1-20) | `listings` array |
| `get_rates` | optional `force` | `CurrencyRates` |
| `convert` | `amount`, `from` / `from_currency`, `to` / `to_currency` | converted value and rates |

When `text` is omitted from `price_check`, the backend falls back to `ClipboardReader.read_clipboard()`. The Electron shell always supplies `text` from its single clipboard read, so the fallback only matters for standalone backend runs.

## 7. Manual Verification Checklist

- Copy a rare item in game, press `Ctrl+D`: the Price Check tab shows the parsed item, low / median / high and the `live trade API` badge.
- Press `Ctrl+D` again within seven days for the same item: the `offline cache` badge appears and no trade request is sent.
- Start a Live Search with a common item name: listings appear, new ids are highlighted as notifications, and stopping the search ends the interval.
- Open the Currency tab: two rate cards appear, conversion updates while typing, and the backend sends at most one exchange request per 60 seconds.
- Simulate a rate limit (HTTP 429 with `Retry-After`): the UI displays the backend message instead of retrying in a loop.
