"""Help overlay — full keybinding reference."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Static

from config import get_palette
from widgets.app_bar import AppBar

_SECTIONS = [
    ("Playback", [
        ("Space",   "Play / Pause"),
        ("N",       "Next track"),
        ("P",       "Previous track"),
        ("S",       "Toggle shuffle"),
        ("R",       "Cycle repeat"),
        ("+  /  -", "Volume up / down"),
    ]),
    ("Navigation", [
        ("/",   "Search"),
        ("Tab", "Queue"),
        (",",   "Customize"),
        ("?",   "This help"),
        ("Q",   "Quit"),
    ]),
    ("Search screen", [
        ("Enter", "Play selected track"),
        ("A",     "Add to queue"),
        ("Esc",   "Back"),
    ]),
    ("Customize screen", [
        ("↑ ↓",   "Navigate options"),
        ("← →",   "Change value"),
        ("Enter",  "Toggle / select"),
        ("Esc",    "Back"),
    ]),
]


class HelpScreen(Screen):
    BINDINGS = [
        ("escape",         "app.pop_screen", "Close"),
        ("question_mark",  "app.pop_screen", ""),
    ]

    def compose(self) -> ComposeResult:
        yield AppBar(subtitle="Keys")
        yield Static("", id="help-content", markup=True)

    def on_mount(self) -> None:
        self._draw()

    def _draw(self) -> None:
        config  = self.app.config
        palette = get_palette(config)
        a, d    = palette["accent"], palette["dim"]
        retro   = config.theme.style == "retro"

        title = "KEYBOARD SHORTCUTS" if retro else "Keyboard Shortcuts"
        lines = [
            f"  [{a}]{title}[/]",
            f"  [{d}]{'─' * 44}[/]",
            "",
        ]

        for section, pairs in _SECTIONS:
            heading = section.upper() if retro else section
            lines.append(f"  [{d}]{heading}[/]")
            for key, desc in pairs:
                if retro:
                    lines.append(f"  [{a}]{key:<12}[/][{d}]{desc.upper()}[/]")
                else:
                    lines.append(f"  [{a}]{key:<12}[/]{desc}")
            lines.append("")

        lines.append(f"  [{d}]Esc or ?   close[/]")
        self.query_one("#help-content", Static).update("\n".join(lines))
