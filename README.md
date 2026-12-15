::: {align="center"}
# PoE 2 Trade Companion

![Version](https://img.shields.io/badge/version-3.0.0-00BFA5?style=flat-square)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6?style=flat-square)
![Python](https://img.shields.io/badge/python-3.12-3776AB?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-22c55e?style=flat-square)

**One key press. One price check. No memory reading.**

[![Download v3.0.0 for
Windows](https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20Download%20v3.0.0%20for%20Windows-00BFA5?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Lunarclacomplete/poe2-trade-companion-2026/releases/tag/3.0.0)
:::

------------------------------------------------------------------------

## ⚡ TL;DR

  ----------------------------------- -----------------------------------
  **What**                            Lightweight trade companion for
                                      Path of Exile 2

  **Stack**                           Python backend · TypeScript/React
                                      UI

  **How**                             `Ctrl+D` → one clipboard read → one
                                      trade API search

  **Does NOT**                        Read game memory · inject code ·
                                      automate input

  **Why**                             Official trade site is slow; EE2 is
                                      heavy; Sidekick is C#/.NET
  ----------------------------------- -----------------------------------

------------------------------------------------------------------------

## 🎬 How It Works

``` text
1. Hover item in-game          →  game copies item to clipboard
2. Press Ctrl+D                →  one clipboard read
3. Companion parses mods       →  mods + base type
4. Queries official trade API  →  one search request
5. Overlay shows prices        →  low / median / high
```

**One key press. One read. One search.** No polling the game, no hooks,
no memory.

------------------------------------------------------------------------

## 🚀 Features

### 🔍 Clipboard Price Check

-   Hover an item, hit `Ctrl+D`
-   Parses name, base type, rarity, and all mods
-   Shows **low / median / high** prices + listing count

### 🔔 Live Search

-   Set criteria once --- get a desktop notification when a match is
    listed
-   Polls the trade API on your interval (min 30s)
-   No browser tab, no refreshing

### 💱 Currency Converter

-   Chaos ↔ Divine ↔ Exalted ↔ other currencies
-   Rates refreshed every 60 seconds
-   7-day historical chart

### 💾 Offline Cache

-   Last 7 days of price checks stored locally
-   Recheck a previous item without internet
-   Export to CSV

------------------------------------------------------------------------

## ⚖️ Compliance With GGG's Rules

GGG's public position: tools that work outside the game are **"allowed,
but not encouraged"**. The key rule is **one clipboard read per manual
key press**.

This companion follows that rule:

-   ✅ Single clipboard read per `Ctrl+D`
-   ✅ One trade API request per read
-   ✅ No memory reading, no process injection
-   ✅ No automated input, no bots
-   ❌ No background clipboard monitoring
-   ❌ No interaction with the game client

> Use at your own discretion.

------------------------------------------------------------------------

## 📦 Installation

1.  Download the archive from the [release
    page](https://github.com/Lunarclacomplete/poe2-trade-companion-2026/releases/tag/3.0.0).
2.  Extract with 7-Zip or WinRAR.
3.  Run `PoE2Trade.exe`.

No Python install. No API keys. No setup wizard.

------------------------------------------------------------------------

## 🖥️ System Requirements

  **Component**   **Minimum**              **Recommended**
  --------------- ------------------------ -----------------
  **OS**          Windows 10 (64-bit)      Windows 11
  **RAM**         4 GB                     8 GB
  **Storage**     100 MB                   200 MB
  **Runtime**     Python 3.12+ (bundled)   Python 3.12+
  **Game**        Path of Exile 2          Latest patch

------------------------------------------------------------------------

## ❓ FAQ

**Will I get banned?**

GGG's policy allows clipboard-reading overlays that trigger once per
manual key press. This tool does exactly that. No memory reading, no
client interaction, no automation. Use at your own discretion.

**Does it read game memory?**

No. It reads the clipboard only, once per `Ctrl+D`.

**Does it work offline?**

Price checks need internet. The 7-day cache shows historical data
without a connection.

**Why not just use the trade site?**

You can --- if you enjoy alt-tabbing, pasting, and scrolling past 500
listings.

**How do I uninstall?**

Delete the folder. No registry entries.

------------------------------------------------------------------------

## 🗺️ Roadmap

-   [ ] Bulk price check
-   [ ] Trade history import
-   [ ] Discord webhook notifications
-   [ ] Multi-language support (EN, RU, ZH)

------------------------------------------------------------------------

## 📄 License

MIT --- see [LICENSE](LICENSE) for details.

------------------------------------------------------------------------

::: {align="center"}
[![Download v3.0.0 for
Windows](https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20Download%20v3.0.0%20for%20Windows-00BFA5?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Lunarclacomplete/poe2-trade-companion-2026/releases/tag/3.0.0)

**Version 3.0.0** --- Companion Edition · Price Check · Live Search ·
MIT
:::
