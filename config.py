"""Config management — load/save ~/.config/spotify-tui/config.toml."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from textual.color import Color

CONFIG_DIR = Path.home() / ".config" / "spotify-tui"
CONFIG_FILE = CONFIG_DIR / "config.toml"

# ── palettes ──────────────────────────────────────────────────────────────────

RETRO_PRESETS: dict[str, dict[str, str]] = {
    "phosphor-green": {
        "accent":    "#00ff41",
        "bg":        "#0a0a0a",
        "fg":        "#00ff41",
        "dim":       "#004d18",
        "border":    "#00cc33",
        "header_bg": "#001a0a",
    },
    "amber": {
        "accent":    "#ffb000",
        "bg":        "#0a0800",
        "fg":        "#ffb000",
        "dim":       "#4d3500",
        "border":    "#cc8800",
        "header_bg": "#2a1a00",
    },
    "matrix": {
        "accent":    "#39ff14",
        "bg":        "#000000",
        "fg":        "#00ff41",
        "dim":       "#003d0f",
        "border":    "#00cc33",
        "header_bg": "#001a07",
    },
    "cyberpunk": {
        "accent":    "#00ffff",
        "bg":        "#0a0010",
        "fg":        "#ff00ff",
        "dim":       "#300040",
        "border":    "#00cccc",
        "header_bg": "#15002a",
    },
}

MODERN_PRESETS: dict[str, dict[str, str]] = {
    "spotify": {
        "accent":    "#1db954",
        "bg":        "#0d0d0d",
        "fg":        "#e8e8e8",
        "dim":       "#444444",
        "border":    "#222222",
        "header_bg": "#1db954",
    },
    "catppuccin-mocha": {
        "accent":    "#cba6f7",
        "bg":        "#1e1e2e",
        "fg":        "#cdd6f4",
        "dim":       "#585b70",
        "border":    "#313244",
        "header_bg": "#181825",
    },
    "nord": {
        "accent":    "#88c0d0",
        "bg":        "#2e3440",
        "fg":        "#eceff4",
        "dim":       "#4c566a",
        "border":    "#3b4252",
        "header_bg": "#3b4252",
    },
    "gruvbox": {
        "accent":    "#b8bb26",
        "bg":        "#282828",
        "fg":        "#ebdbb2",
        "dim":       "#504945",
        "border":    "#3c3836",
        "header_bg": "#1d2021",
    },
    "dracula": {
        "accent":    "#bd93f9",
        "bg":        "#282a36",
        "fg":        "#f8f8f2",
        "dim":       "#44475a",
        "border":    "#44475a",
        "header_bg": "#1e1f29",
    },
    "tokyo-night": {
        "accent":    "#7aa2f7",
        "bg":        "#1a1b26",
        "fg":        "#c0caf5",
        "dim":       "#414868",
        "border":    "#24283b",
        "header_bg": "#16161e",
    },
}

RETRO_PRESET_NAMES  = list(RETRO_PRESETS)
MODERN_PRESET_NAMES = list(MODERN_PRESETS)

# ── config dataclasses ────────────────────────────────────────────────────────

@dataclass
class ThemeConfig:
    style:          str  = "modern"   # "retro" | "modern"
    preset:         str  = "spotify"
    show_album_art: bool = True
    show_visualizer:bool = True
    compact:        bool = False
    border_style:   str  = "rounded"  # "rounded" | "square" | "none" (modern)


@dataclass
class AppConfig:
    theme: ThemeConfig = field(default_factory=ThemeConfig)


# ── persistence ───────────────────────────────────────────────────────────────

def load_config() -> AppConfig:
    if not CONFIG_FILE.exists():
        return AppConfig()
    try:
        with open(CONFIG_FILE, "rb") as f:
            data = tomllib.load(f)
        t     = data.get("theme", {})
        valid = ThemeConfig.__dataclass_fields__
        theme = ThemeConfig(**{k: v for k, v in t.items() if k in valid})
        return AppConfig(theme=theme)
    except Exception:
        return AppConfig()


def save_config(config: AppConfig) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    t = config.theme
    CONFIG_FILE.write_text(
        "[theme]\n"
        f'style = "{t.style}"\n'
        f'preset = "{t.preset}"\n'
        f"show_album_art = {str(t.show_album_art).lower()}\n"
        f"show_visualizer = {str(t.show_visualizer).lower()}\n"
        f"compact = {str(t.compact).lower()}\n"
        f'border_style = "{t.border_style}"\n'
    )


# ── palette helpers ───────────────────────────────────────────────────────────

def get_palette(config: AppConfig) -> dict[str, str]:
    t = config.theme
    if t.style == "retro":
        return RETRO_PRESETS.get(t.preset) or RETRO_PRESETS["phosphor-green"]
    return MODERN_PRESETS.get(t.preset) or MODERN_PRESETS["spotify"]


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


# ── runtime theme application ─────────────────────────────────────────────────

def apply_theme(app, config: AppConfig) -> None:  # app: SpotifyTUI
    """Push palette + style mode onto all live widgets."""
    palette  = get_palette(config)
    is_retro = config.theme.style == "retro"

    # Border type
    if is_retro:
        btype = "double"
    else:
        btype = {"rounded": "round", "square": "solid", "none": "none"}.get(
            config.theme.border_style, "round"
        )

    # Screen background (active screen only)
    try:
        app.screen.styles.background = palette["bg"]
    except Exception:
        pass

    # Track lists — inline styles handle highlight/scrollbar; no CSS needed
    try:
        from widgets.track_list import TrackList
        for screen in _all_screens(app):
            for tl in screen.query(TrackList):
                tl.update_theme(palette)
    except Exception:
        pass

    # Containers + text widgets (searched across full screen stack)
    _s(app, "#main-layout",    bg=palette["bg"])
    _s(app, "#now-playing",    bg=palette["bg"])
    _s(app, "#album-art",      bg=palette["bg"])
    _s(app, "#search-layout",  bg=palette["bg"])
    _s(app, "#queue-layout",   bg=palette["bg"])
    _s(app, "#track-name",     color=palette["fg"])
    _s(app, "#artist-album",   color=palette["dim"])
    _s(app, "#elapsed",        color=palette["dim"])
    _s(app, "#duration",       color=palette["dim"])
    _s(app, "#controls-retro", color=palette["fg"])
    _s(app, "#status-bar",     color=palette["dim"])
    _s(app, "#queue-title",    color=palette["fg"])
    _s(app, "#queue-status",   color=palette["dim"])
    _s(app, "#search-status",  color=palette["dim"])

    # Controls bar — show retro text OR modern interactive buttons based on style
    try:
        retro_bar  = _find(app, "#controls-retro")
        modern_bar = _find(app, "#controls-modern")
        retro_bar.display  = is_retro
        modern_bar.display = not is_retro
    except Exception:
        pass

    # ControlBtn + VolumeSlider (modern controls row) — transparent doesn't inherit inline bg
    try:
        from screens.now_playing import ControlBtn, VolumeSlider
        for screen in _all_screens(app):
            for w in list(screen.query(ControlBtn)) + list(screen.query(VolumeSlider)):
                w.styles.background = palette["bg"]
    except Exception:
        pass

    # Album-art panel border
    try:
        aa = _find(app, "#album-art")
        if btype == "none":
            aa.styles.border = ("none", Color.parse("#000000"))
        else:
            aa.styles.border = (btype, Color.parse(palette["border"]))
    except Exception:
        pass

    # App bar — refresh every AppBar across the full screen stack
    try:
        from widgets.app_bar import AppBar
        for screen in _all_screens(app):
            for ab in screen.query(AppBar):
                ab.refresh_bar()
    except Exception:
        pass

    # Progress bar
    try:
        from widgets.progress_bar import TrackProgressBar
        pb = _find(app, TrackProgressBar)
        r, g, b = hex_to_rgb(palette["accent"])
        pb.set_color(r, g, b)
        pb.set_retro(is_retro)
    except Exception:
        pass

    # Visualizer
    try:
        from widgets.visualizer import Visualizer
        viz = _find(app, Visualizer)
        viz.styles.background = palette["bg"]
        r, g, b = hex_to_rgb(palette["accent"])
        viz.update_accent(r, g, b)
        viz.set_retro(is_retro)
        viz.display = config.theme.show_visualizer
    except Exception:
        pass

    # Album art panel visibility
    try:
        _find(app, "#album-art").display = config.theme.show_album_art
    except Exception:
        pass

    # Compact padding
    try:
        np = _find(app, "#now-playing")
        np.styles.padding = (1, 2) if config.theme.compact else (2, 6)
    except Exception:
        pass

    # Customize screen (if open) — re-render its content with updated palette
    try:
        from screens.customize import CustomizeScreen
        cs = _find(app, CustomizeScreen)
        cs._draw_menu()
    except Exception:
        pass

    # Hint bar — refresh every HintBar across the full screen stack
    try:
        from widgets.hint_bar import HintBar
        for screen in _all_screens(app):
            for hb in screen.query(HintBar):
                hb.refresh_hints()
    except Exception:
        pass

    try:
        app.refresh()
    except Exception:
        pass




def _all_screens(app) -> list:
    """Return all mounted screens (active first)."""
    try:
        return list(app.screen_stack)
    except Exception:
        return [app.screen]


def _find(app, selector):
    """Query a widget by CSS selector or type, searching the full screen stack."""
    # Active screen first (fastest path)
    try:
        return app.query_one(selector)
    except Exception:
        pass
    # Fall back to every screen in the stack (handles CustomizeScreen being on top)
    for screen in _all_screens(app):
        try:
            return screen.query_one(selector)
        except Exception:
            continue
    raise Exception(f"Widget not found: {selector}")


def _s(app, selector: str, bg: str | None = None, color: str | None = None) -> None:
    try:
        w = _find(app, selector)
        if bg    is not None: w.styles.background = bg
        if color is not None: w.styles.color = color
    except Exception:
        pass
