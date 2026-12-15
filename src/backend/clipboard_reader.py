"""Clipboard reader and Path of Exile 2 item text parser.

Policy note: the companion is read-only. The desktop shell triggers exactly
one clipboard read per user key press (Ctrl+D), and that single snapshot is
passed to the parser and to at most one trade query.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any

SECTION_SEPARATOR_RE = re.compile(r"^\s*-{8,}\s*$")
ITEM_CLASS_RE = re.compile(r"^Item Class:\s*(.+)$", re.IGNORECASE)
RARITY_RE = re.compile(r"^Rarity:\s*(.+)$", re.IGNORECASE)
ITEM_LEVEL_RE = re.compile(r"Item Level:\s*(\d+)", re.IGNORECASE)

# Known property headers from copied item text. Lines in these blocks describe
# the item, not its modifiers.
PROPERTY_KEYS = {
    "quality",
    "physical damage",
    "elemental damage",
    "chaos damage",
    "critical strike chance",
    "attacks per second",
    "weapon range",
    "armour",
    "evasion rating",
    "energy shield",
    "ward",
    "spirit",
    "requirements",
    "level",
    "str",
    "dex",
    "int",
    "sockets",
    "item level",
    "stack size",
    "reload time",
    "charm slots",
    "flask slots",
    "limited to",
    "radius",
    "expires in",
    "requires",
    "level requirement",
    "cooldown time",
    "cast time",
    "mana cost",
    "reservation",
    "experience",
    "note",
    "waystone tier",
    "map tier",
}

FLAG_LINES = {
    "corrupted",
    "unidentified",
    "mirrored",
    "split",
    "sanctified",
    "fractured",
    "desecrated",
}

_RARITY_TITLES = {
    "normal": "Normal",
    "magic": "Magic",
    "rare": "Rare",
    "unique": "Unique",
    "currency": "Currency",
    "gem": "Gem",
    "divination card": "Divination Card",
    "quest": "Quest",
    "relic": "Relic",
    "sanctum": "Sanctum",
}


@dataclass(slots=True)
class ItemData:
    """Normalized representation of a copied item."""

    name: str
    base_type: str
    mods: list[str] = field(default_factory=list)
    rarity: str = "Unknown"
    item_class: str = ""
    item_level: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "base_type": self.base_type,
            "mods": list(self.mods),
            "rarity": self.rarity,
            "item_class": self.item_class,
            "item_level": self.item_level,
        }


class ClipboardReader:
    """Reads clipboard text and converts PoE 2 item text into ``ItemData``."""

    def read_clipboard(self) -> str:
        """Return the current clipboard text.

        The Electron shell reads the system clipboard once per Ctrl+D press and
        injects that text into the ``price_check`` request. This Python method
        is the standalone fallback used outside the desktop shell.

        TODO: replace with actual clipboard read
        """
        # TODO: replace with actual clipboard read
        return ""

    def parse_item(self, text: str) -> ItemData:
        """Parse copied Path of Exile 2 item text into an ``ItemData`` record."""
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("\ufeff", "").strip()
        if not normalized:
            return ItemData(name="", base_type="", mods=[], rarity="Unknown")
        blocks = self._split_blocks(normalized)
        header = blocks[0] if blocks else []
        item_class = ""
        rarity = "Unknown"
        name_lines: list[str] = []
        seen_rarity = False
        for line in header:
            class_match = ITEM_CLASS_RE.match(line)
            if class_match:
                item_class = class_match.group(1).strip()
                continue
            rarity_match = RARITY_RE.match(line)
            if rarity_match:
                raw_rarity = rarity_match.group(1).strip()
                rarity = _RARITY_TITLES.get(raw_rarity.lower(), raw_rarity.title())
                seen_rarity = True
                continue
            if seen_rarity:
                name_lines.append(line)
        if not name_lines:
            # Header-less text (for example a single item name typed by hand).
            name_lines = [
                line
                for line in header
                if not ITEM_CLASS_RE.match(line) and not RARITY_RE.match(line)
            ]
        if len(name_lines) >= 2:
            name, base_type = name_lines[0], name_lines[1]
        elif len(name_lines) == 1:
            name = base_type = name_lines[0]
        else:
            name = base_type = ""
        mods: list[str] = []
        for block in blocks[1:]:
            for line in block:
                if self._is_property_line(line):
                    continue
                if line.strip().lower() in FLAG_LINES:
                    continue
                mods.append(line)
        item_level_match = ITEM_LEVEL_RE.search(normalized)
        item_level = int(item_level_match.group(1)) if item_level_match else None
        return ItemData(
            name=name,
            base_type=base_type,
            mods=mods,
            rarity=rarity,
            item_class=item_class,
            item_level=item_level,
        )

    @staticmethod
    def _split_blocks(text: str) -> list[list[str]]:
        blocks: list[list[str]] = []
        current: list[str] = []
        for raw_line in text.split("\n"):
            line = raw_line.strip()
            if SECTION_SEPARATOR_RE.match(line):
                if current:
                    blocks.append(current)
                    current = []
                continue
            if line:
                current.append(line)
        if current:
            blocks.append(current)
        return blocks

    @staticmethod
    def _is_property_line(line: str) -> bool:
        if ":" not in line:
            return False
        key, _, _value = line.partition(":")
        return key.strip().lower() in PROPERTY_KEYS


def compute_item_hash(item: ItemData) -> str:
    """Return a stable SHA-256 hash for an item, used as the cache key."""
    canonical = {
        "name": item.name.strip().lower(),
        "base_type": item.base_type.strip().lower(),
        "rarity": item.rarity.strip().lower(),
        "mods": [mod.strip().lower() for mod in item.mods],
    }
    encoded = json.dumps(
        canonical,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
