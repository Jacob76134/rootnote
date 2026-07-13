"""Seek bar — modern smooth glyphs or retro LED segments."""
from __future__ import annotations

from textual.widgets import Static

_EIGHTHS = " ▏▎▍▌▋▊▉█"
_EMPTY   = "░"


class TrackProgressBar(Static):
    """Progress bar: smooth 1/8-char precision (modern) or LED segments (retro)."""

    def __init__(self, **kwargs) -> None:
        super().__init__("", **kwargs)
        self._progress: int  = 0
        self._total:    int  = 1
        self._color:    str  = "#1db954"
        self._retro:    bool = False

    def set_color(self, r: int, g: int, b: int) -> None:
        self._color = f"#{r:02x}{g:02x}{b:02x}"
        self._draw_bar()

    def set_retro(self, retro: bool) -> None:
        self._retro = retro
        self._draw_bar()

    def sync(self, progress: int, total: int) -> None:
        self._progress = max(0, progress)
        self._total    = max(1, total)
        self._draw_bar()

    def _draw_bar(self) -> None:
        width = self.size.width or 40
        ratio = min(self._progress / self._total, 1.0)

        if self._retro:
            # LED segments: each is 3 chars wide  ▐█▌ / ▐░▌
            num_segs = max(1, width // 3)
            filled   = int(ratio * num_segs)
            bar = "▐█▌" * filled + "▐░▌" * (num_segs - filled)
        else:
            filled_f = ratio * width
            full     = int(filled_f)
            frac     = filled_f - full
            eighth   = int(frac * 8)
            bar      = "█" * full
            if full < width:
                bar += _EIGHTHS[eighth]
                bar += _EMPTY * (width - full - 1)

        self.update(f"[{self._color}]{bar}[/]")
