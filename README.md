<div align="center">

# PoE 2 Trade Companion

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,50:0b3d3a,100:00bfa5&height=200&section=header&text=PoE%202%20Trade%20Companion&fontSize=52&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=One%20key%20press.%20One%20price%20check.%20No%20memory%20reading.&descAlignY=58&descSize=18" width="100%" />

<img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&size=16&duration=3000&pause=1000&color=00BFA5&center=true&vCenter=true&width=720&lines=Ctrl%2BD+%E2%86%92+clipboard+read+%E2%86%92+trade+search;Live+search+with+desktop+notifications;Currency+converter+%2B+7-day+offline+cache;Strict+GGG+overlay+rules+%E2%80%94+no+memory+reading" alt="Typing SVG" />

<br>

<img src="https://img.shields.io/badge/version-3.0.0-00BFA5?style=for-the-badge&logo=semanticrelease&logoColor=white" alt="version">
<img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="windows">
<img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="python">
<img src="https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge&logo=opensourceinitiative&logoColor=white" alt="license">

<br>

<a href="https://github.com/Lunarclacomplete/poe2-trade-companion-2026/releases/tag/3.0.0">
  <img src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20Download%20v3.0.0%20for%20Windows-00BFA5?style=for-the-badge&logo=windows&logoColor=white" alt="download" height="44">
</a>

</div>

---

## ⚡ TL;DR

| | |
|:--|:--|
| **What** | Lightweight trade companion for Path of Exile 2 |
| **Stack** | Python backend · TypeScript/React UI |
| **How** | Ctrl+D → one clipboard read → one trade API search |
| **Does NOT** | Read game memory · inject code · automate input |
| **Why** | Official trade site is slow; EE2 is heavy; Sidekick is C#/.NET |

---

## 🎬 How It Works

1. Hover item in-game → game copies item to clipboard
2. Press Ctrl+D → one clipboard read
3. Companion parses mods → mods + base type
4. Queries official trade API → one search request
5. Overlay shows prices → low / median / high

**One key press. One read. One search.** No polling the game, no hooks, no memory.

---

## 🚀 Feature Tour

### 🔍 Clipboard Price Check
- Hover an item, hit `Ctrl+D`
- Parses name, base type, rarity, and all mods
- Shows **low / median / high** prices + listing count

### 🔔 Live Search
- Set criteria once — get a desktop notification when a match is listed
- Polls the trade API on your interval (min 30s)
- No browser tab, no refreshing

### 💱 Currency Converter
- Chaos ↔ Divine ↔ Exalted ↔ other currencies
- Rates refreshed every 60 seconds
- 7-day historical rate chart

### 💾 Offline Cache
- Last 7 days of price checks stored locally
- Recheck a previous item without internet
- Export history to CSV

---

## 🧩 Why Not Exiled Exchange 2 or Sidekick?

| | **PoE 2 Trade Companion** | Exiled Exchange 2 | Sidekick |
|:--|:--|:--|:--|
| Stack | Python + TypeScript | Electron / JS | C# / .NET |
| Price check | ✅ | ✅ | ✅ |
| Live search | ✅ | ✅ | ✅ |
| Offline cache | ✅ 7 days | Limited | ❌ |
| Currency chart | ✅ | ✅ | Limited |
| Memory reading | ❌ | ❌ | ❌ |

**Different stack, different structure, lighter footprint.**

---

## ⚖️ Compliance With GGG's Rules

GGG's public position: tools that work outside the game are **"allowed, but not encouraged"**. The key rule is **one clipboard read per manual key press**.

This companion follows that rule:

- ✅ Single clipboard read per `Ctrl+D`
- ✅ One trade API request per read
- ✅ No memory reading, no process injection
- ✅ No automated input, no bots
- ❌ No background clipboard monitoring
- ❌ No interaction with the game client

> **Use at your own discretion.**

---

## 📦 Installation

1. Download the archive from the release page
2. Extract with 7-Zip or WinRAR
3. Run `PoE2Trade.exe`

No Python install. No API keys. No setup wizard.

---

## 🖥️ System Requirements

| Component | Minimum | Recommended |
|:--|:--|:--|
| **OS** | Windows 10 (64-bit) | Windows 11 |
| **RAM** | 4 GB | 8 GB |
| **Storage** | 100 MB | 200 MB |
| **Runtime** | Python 3.12+ (bundled) | Python 3.12+ |
| **Game** | Path of Exile 2 | Latest patch |

---

## ❓ FAQ

<details>
<summary><b>Will I get banned?</b></summary>

GGG's policy allows clipboard-reading overlays that trigger once per manual key press. This tool does exactly that — the same mechanism as EE2 and Sidekick. No memory reading, no client interaction, no automation. Use at your own discretion.
</details>

<details>
<summary><b>Does it read game memory?</b></summary>

No. It reads the clipboard only, once per `Ctrl+D`.
</details>

<details>
<summary><b>Does it work offline?</b></summary>

Price checks need internet. The 7-day cache shows historical data without a connection.
</details>

<details>
<summary><b>Why not just use the trade site?</b></summary>

You can — if you enjoy alt-tabbing, pasting, and scrolling past 500 listings.
</details>

<details>
<summary><b>How do I uninstall?</b></summary>

Delete the folder. No registry entries.
</details>

---

## 🗺️ Roadmap

- [ ] Bulk price check
- [ ] Trade history import
- [ ] Discord webhook notifications
- [ ] Multi-language support (EN, RU, ZH)

---

## 📄 License

MIT — see [LICENSE](LICENSE) for details.

---

<div align="center">

<a href="https://github.com/Lunarclacomplete/poe2-trade-companion-2026/releases/tag/3.0.0">
  <img src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20Download%20v3.0.0%20for%20Windows-00BFA5?style=for-the-badge&logo=windows&logoColor=white" alt="download" height="44">
</a>

<br><br>

**Version 3.0.0** — Companion Edition · Price Check · Live Search · MIT

<sub>Built for players who would rather play the game than refresh the trade site.</sub>

</div>
