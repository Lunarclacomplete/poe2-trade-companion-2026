# Changelog

All notable changes to PoE 2 Trade Companion are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.0.0] - 2026-12-15

### Added

- Initial public release of the read-only Path of Exile 2 trade companion.
- Clipboard price check with the Ctrl+D shortcut: one key press, one clipboard read, one trade query.
- Item text parser for copied PoE 2 items (`ItemData`: name, base type, mods, rarity, item class, item level).
- Official trade API client with low / median / high price summary and rate-limit handling.
- Live search with in-app notifications for new listings.
- Currency converter with rates refreshed at most once every 60 seconds.
- Offline SQLite price cache with seven-day retention.
- React + TypeScript desktop UI with Price Check, Live Search and Currency tabs.
- Electron shell with a context-isolated preload bridge and a JSON-lines Python backend process.
- Developer notes describing the GGG-compliant workflow, clipboard parsing and API limits.

### Security

- Read-only design: no game memory access, no input sending, no personal data collection.

[3.0.0]: https://github.com/poe2-trade-companion/poe2-trade-companion/releases/tag/v3.0.0
