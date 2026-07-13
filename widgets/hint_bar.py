"""Slim bottom hint bar — replaces Textual's built-in Footer."""
from __future__ import annotations

from textual.widgets import Static

from config import get_palette


# Each hint is (retro_key, modern_key, label).
# retro_key  → shown as  [KEY]  in accent color
# modern_key → shown as  key    in accent color
# label      → shown in dim color

NowPlayingHints: list[tuple[str, str, str]] = [
    ("SPC", "⎵",  "Play/Pause"),
    ("N",   "N",  "Next"),
    ("P",   "P",  "Prev"),
    ("/",   "/",  "Search"),
    ("TAB", "⇥",  "Queue"),
    ("O",   "O",  "Output"),
    (",",   ",",  "Settings"),
    ("?",   "?",  "Keys"),
]

DeviceHints: list[tuple[str, str, str]] = [
    ("ENTER", "↵",   "Select"),
    ("ESC",   "Esc", "Back"),
]

SearchHints: list[tuple[str, str, str]] = [
    ("ENTER", "↵",   "Play"),
    ("A",     "A",   "Queue"),
    ("1",     "1",   "Tracks"),
    ("2",     "2",   "Albums"),
    ("3",     "3",   "Playlists"),
    ("ESC",   "Esc", "Back"),
]

QueueHints: list[tuple[str, str, str]] = [
    ("R",   "R",   "Refresh"),
    ("ESC", "Esc", "Back"),
]


class HintBar(Static):
    """One-line bar that renders key hints adapted to the active theme."""

    def __init__(
        self,
        hints: list[tuple[str, str, str]],
        **kwargs,
    ) -> None:
        super().__init__("", markup=True, **kwargs)
        self._hints = hints

    def on_mount(self) -> None:
        self.refresh_hints()

    def refresh_hints(self) -> None:
        config  = self.app.config
        palette = get_palette(config)
        a, d    = palette["accent"], palette["dim"]
        retro   = config.theme.style == "retro"

        # Own our background so CSS can never stomp it.
        self.styles.background = palette["bg"]

        parts: list[str] = []
        for retro_key, modern_key, label in self._hints:
            if retro:
                # [[KEY]] renders as literal [KEY]
                parts.append(f"[{a}][[{retro_key}]][/] [{d}]{label.upper()}[/]")
            else:
                parts.append(f"[{a}]{modern_key}[/] [{d}]{label}[/]")

        self.update("  " + "   ".join(parts))
