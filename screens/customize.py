"""Customize screen — theme, layout, sign-out."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Static
from widgets.app_bar import AppBar

from config import (
    MODERN_PRESET_NAMES,
    RETRO_PRESET_NAMES,
    AppConfig,
    get_palette,
    save_config,
)

_PRETTY: dict[str, str] = {
    "phosphor-green":  "Phosphor Green",
    "amber":           "Amber",
    "matrix":          "Matrix",
    "cyberpunk":       "Cyberpunk",
    "spotify":         "Spotify",
    "catppuccin-mocha":"Catppuccin Mocha",
    "nord":            "Nord",
    "gruvbox":         "Gruvbox",
    "dracula":         "Dracula",
    "tokyo-night":     "Tokyo Night",
}

_BORDER_OPTS = ["rounded", "square", "none"]


class CustomizeScreen(Screen):
    BINDINGS = [
        ("escape", "back",          "Back"),
        ("up",     "move_up",       ""),
        ("down",   "move_down",     ""),
        ("left",   "lateral_left",  ""),
        ("right",  "lateral_right", ""),
        ("enter",  "select",        "Select"),
        ("space",  "select",        ""),
    ]

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self._config = config
        self._page   = "main"
        self._cursor = 0

    def compose(self) -> ComposeResult:
        yield AppBar(subtitle="Customize")
        yield Static("", id="customize-content", markup=True)

    def on_mount(self) -> None:
        self._draw_menu()
        self.call_after_refresh(self.app.apply_current_theme)

    # ── navigation ────────────────────────────────────────────────────────────

    def action_back(self) -> None:
        if self._page == "main":
            self.app.pop_screen()
        else:
            self._page   = "main"
            self._cursor = 0
            self._draw_menu()

    def action_move_up(self) -> None:
        self._cursor = (self._cursor - 1) % self._max_cursor()
        self._draw_menu()

    def action_move_down(self) -> None:
        self._cursor = (self._cursor + 1) % self._max_cursor()
        self._draw_menu()

    def action_lateral_left(self) -> None:
        self._lateral(-1)

    def action_lateral_right(self) -> None:
        self._lateral(1)

    def _lateral(self, delta: int) -> None:
        t = self._config.theme
        if self._page == "theme" and self._cursor == 0:
            t.style  = "modern" if t.style == "retro" else "retro"
            t.preset = RETRO_PRESET_NAMES[0] if t.style == "retro" else MODERN_PRESET_NAMES[0]
            self._commit()
        elif self._page == "layout" and self._cursor == 3:
            idx           = (_BORDER_OPTS.index(t.border_style) + delta) % len(_BORDER_OPTS)
            t.border_style = _BORDER_OPTS[idx]
            self._commit()
        elif self._page == "signout":
            self._cursor = 1 - self._cursor
            self._draw_menu()

    def action_select(self) -> None:
        t = self._config.theme

        if self._page == "main":
            if   self._cursor == 0: self._go("theme")
            elif self._cursor == 1: self._go("layout")
            else:
                self._cursor = 1   # default to Cancel
                self._go("signout")

        elif self._page == "theme":
            if self._cursor == 0:
                t.style  = "modern" if t.style == "retro" else "retro"
                t.preset = RETRO_PRESET_NAMES[0] if t.style == "retro" else MODERN_PRESET_NAMES[0]
                self._commit()
            else:
                presets = RETRO_PRESET_NAMES if t.style == "retro" else MODERN_PRESET_NAMES
                idx     = self._cursor - 1
                if 0 <= idx < len(presets):
                    t.preset = presets[idx]
                    self._commit()

        elif self._page == "layout":
            if   self._cursor == 0: t.show_album_art  = not t.show_album_art
            elif self._cursor == 1: t.show_visualizer = not t.show_visualizer
            elif self._cursor == 2: t.compact         = not t.compact
            elif self._cursor == 3:
                idx            = (_BORDER_OPTS.index(t.border_style) + 1) % len(_BORDER_OPTS)
                t.border_style = _BORDER_OPTS[idx]
            self._commit()

        elif self._page == "signout":
            if self._cursor == 0:   # Yes
                self.app.sign_out()
            else:                   # Cancel
                self._page   = "main"
                self._cursor = 2
                self._draw_menu()

    # ── helpers ───────────────────────────────────────────────────────────────

    def _go(self, page: str) -> None:
        self._page   = page
        self._cursor = 0
        self._draw_menu()

    def _commit(self) -> None:
        save_config(self._config)
        self.app.apply_current_theme()
        self._draw_menu()

    def _max_cursor(self) -> int:
        if self._page == "main":    return 3
        if self._page == "theme":
            n = len(RETRO_PRESET_NAMES if self._config.theme.style == "retro" else MODERN_PRESET_NAMES)
            return 1 + n
        if self._page == "layout":
            return 4 if self._config.theme.style == "modern" else 3
        if self._page == "signout": return 2
        return 1

    # ── rendering ─────────────────────────────────────────────────────────────

    def _draw_menu(self) -> None:
        palette  = get_palette(self._config)
        a, d     = palette["accent"], palette["dim"]
        builders = {
            "main":    self._build_main,
            "theme":   self._build_theme,
            "layout":  self._build_layout,
            "signout": self._build_signout,
        }
        content = builders.get(self._page, lambda a, d: "")(a, d)
        self.query_one("#customize-content", Static).update(content)

    def _cur(self, idx: int, a: str) -> str:
        return f"[{a}]▶[/]" if self._cursor == idx else " "

    def _row(self, idx: int, a: str, text: str) -> str:
        cur = self._cur(idx, a)
        if self._cursor == idx:
            return f"  {cur} [{a}]{text}[/]"
        return f"  {cur} {text}"

    def _build_main(self, a: str, d: str) -> str:
        lines = [f"  [{a}]CUSTOMIZE[/]", f"  [{d}]{'─' * 44}[/]", ""]
        for i, item in enumerate(["Theme", "Layout", "Sign Out"]):
            lines.append(self._row(i, a, item))
        lines += ["", "", "", f"  [{d}]↑↓ navigate    Enter select    Esc close[/]"]
        return "\n".join(lines)

    def _build_theme(self, a: str, d: str) -> str:
        t       = self._config.theme
        presets = RETRO_PRESET_NAMES if t.style == "retro" else MODERN_PRESET_NAMES
        rc      = a if t.style == "retro"  else d
        mc      = a if t.style == "modern" else d

        lines = [
            f"  [{a}]THEME[/]",
            f"  [{d}]{'─' * 44}[/]",
            "",
            f"  [{d}]STYLE[/]",
            f"  {self._cur(0, a)}  [{rc}][[ RETRO ]][/]    [{mc}][[ MODERN ]][/]",
            "",
            f"  [{d}]PRESETS[/]",
        ]
        for i, p in enumerate(presets):
            ci   = i + 1
            dot  = "●" if p == t.preset else " "
            name = _PRETTY.get(p, p)
            lines.append(self._row(ci, a, f"{dot} {name}"))
        lines += ["", "", f"  [{d}]↑↓ presets    ←→ switch style    Enter select    Esc back[/]"]
        return "\n".join(lines)

    def _build_layout(self, a: str, d: str) -> str:
        t      = self._config.theme
        checks = [
            ("Album Art",    t.show_album_art),
            ("Visualizer",   t.show_visualizer),
            ("Compact Mode", t.compact),
        ]
        lines = [f"  [{a}]LAYOUT[/]", f"  [{d}]{'─' * 44}[/]", "", f"  [{d}]PANELS[/]"]
        for i, (label, val) in enumerate(checks):
            check_char = "✓" if val else " "
            cur        = self._cur(i, a)
            if self._cursor == i:
                lines.append(f"  {cur} [{a}][[{check_char}]] {label}[/]")
            else:
                lines.append(f"  {cur} [[{check_char}]] {label}")

        lines += ["", f"  [{d}]BORDER STYLE[/]"]
        if t.style == "modern":
            bd  = t.border_style.capitalize()
            cur = self._cur(3, a)
            if self._cursor == 3:
                lines.append(f"  {cur} [{a}]← {bd} →[/]")
            else:
                lines.append(f"  {cur} ← {bd} →")
        else:
            lines.append(f"  [{d}]  Double  (retro mode — fixed)[/]")

        lines += ["", "", f"  [{d}]↑↓ navigate    Space/Enter toggle    Esc back[/]"]
        return "\n".join(lines)

    def _build_signout(self, a: str, d: str) -> str:
        yc = a if self._cursor == 0 else d
        nc = a if self._cursor == 1 else d
        return "\n".join([
            f"  [{a}]SIGN OUT[/]",
            f"  [{d}]{'─' * 44}[/]",
            "",
            "  Sign out of Spotify?",
            "",
            f"  [{d}]This will clear your saved token.[/]",
            f"  [{d}]You'll need to re-authenticate on next launch.[/]",
            "",
            "",
            f"  [{yc}][ Yes, sign out ][/]    [{nc}][ Cancel ][/]",
            "",
            "",
            f"  [{d}]←→ navigate    Enter confirm    Esc cancel[/]",
        ])
