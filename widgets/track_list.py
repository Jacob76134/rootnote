"""Reusable track list widget."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.message import Message
from textual.widgets import Label, ListItem, ListView

from config import hex_to_rgb
from widgets.utils import fmt_ms as _fmt_ms

try:
    from textual.widgets._scrollbar import ScrollBar as _ScrollBar
except Exception:
    _ScrollBar = None


class TrackItem(ListItem):
    def __init__(self, track: dict, result_type: str = "track") -> None:
        super().__init__()
        self.track       = track
        self.result_type = result_type

    def compose(self) -> ComposeResult:
        name = self.track.get("name", "—")
        if self.result_type == "album":
            artists = ", ".join(a["name"] for a in self.track.get("artists", []))
            total   = self.track.get("total_tracks", 0)
            yield Label(f"[bold]{name}[/]  [dim]{artists}[/]  [dim]{total} tracks[/]")
        elif self.result_type == "playlist":
            owner = self.track.get("owner", {}).get("display_name", "—")
            total = self.track.get("tracks", {}).get("total", 0)
            yield Label(f"[bold]{name}[/]  [dim]{owner}[/]  [dim]{total} tracks[/]")
        else:
            artists  = ", ".join(a["name"] for a in self.track.get("artists", []))
            duration = _fmt_ms(self.track.get("duration_ms", 0))
            yield Label(f"[bold]{name}[/]  [dim]{artists}[/]  [dim]{duration}[/]")

    def on_mount(self) -> None:
        # Apply parent palette immediately so items don't flash white on load.
        if isinstance(self.parent, TrackList) and self.parent._palette:
            self.styles.background = self.parent._palette["bg"]
            self.styles.color      = self.parent._palette["fg"]


class TrackList(ListView):
    class TrackSelected(Message):
        def __init__(self, track: dict, result_type: str = "track") -> None:
            super().__init__()
            self.track       = track
            self.result_type = result_type

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._palette: dict = {}

    # ── public API ────────────────────────────────────────────────────────────

    def load(self, items: list[dict], result_type: str = "track") -> None:
        self.clear()
        for item in items:
            self.append(TrackItem(item, result_type))
        # Re-apply palette after items mount so inline styles override CSS.
        if self._palette:
            self.call_after_refresh(lambda: self.update_theme(self._palette))

    def update_theme(self, palette: dict) -> None:
        """Paint all items and the scrollbar with the current palette."""
        self._palette = palette
        bg = palette["bg"]

        self.styles.background = bg
        # Override Textual's default scrollbar colors on the list itself.
        try:
            self.styles.scrollbar_color = palette.get("accent", bg)
            self.styles.scrollbar_background = bg
            self.styles.scrollbar_color_hover = palette.get("accent", bg)
        except Exception:
            pass

        for item in self.query(ListItem):
            item.styles.background = bg

        self._paint_highlight()

        # Pull scrollbar into the palette so it doesn't stay Textual-default blue.
        try:
            selector = _ScrollBar if _ScrollBar is not None else "ScrollBar"
            for sb in self.query(selector):
                sb.styles.background = bg
                sb.styles.scrollbar_color = bg
                sb.styles.scrollbar_background = bg
        except Exception:
            pass

    # ── highlight management ──────────────────────────────────────────────────

    def _paint_highlight(self, highlighted: ListItem | None = None) -> None:
        """Set inline bg/color on the highlighted item; reset the rest to bg."""
        if not self._palette:
            return
        bg     = self._palette["bg"]
        accent = self._palette["accent"]
        fg     = self._palette["fg"]

        # Muted accent for unfocused selection (60 % bg + 40 % accent)
        r,  g,  b  = hex_to_rgb(bg)
        r2, g2, b2 = hex_to_rgb(accent)
        muted = "#{:02x}{:02x}{:02x}".format(
            int(r * 0.6 + r2 * 0.4),
            int(g * 0.6 + g2 * 0.4),
            int(b * 0.6 + b2 * 0.4),
        )

        # Pick a text color for the focused highlight based on accent luminance.
        lum = 0.2126 * r2 / 255 + 0.7152 * g2 / 255 + 0.0722 * b2 / 255
        text_on_accent = "#000000" if lum > 0.4 else fg

        # Fall back to highlighted_child only when not called from the event.
        if highlighted is None:
            highlighted = self.highlighted_child

        for item in self.query(ListItem):
            if item is highlighted:
                if self.has_focus:
                    item.styles.background = accent
                    item.styles.color = text_on_accent
                else:
                    item.styles.background = muted
                    item.styles.color = fg
            else:
                item.styles.background = bg
                item.styles.color = fg

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        # Use event.item directly — highlighted_child may not have updated yet.
        self._paint_highlight(highlighted=event.item)

    def on_focus(self) -> None:
        self._paint_highlight()

    def on_blur(self) -> None:
        self._paint_highlight()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        event.stop()
        if isinstance(event.item, TrackItem):
            self.post_message(self.TrackSelected(event.item.track, event.item.result_type))
