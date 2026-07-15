"""Album art widget."""

from __future__ import annotations

import colorsys
import urllib.request
from pathlib import Path

from colorthief import ColorThief
from PIL import Image, ImageOps
from rich.text import Text
from textual import events, work
from textual.message import Message
from textual.widgets import Static

CACHE_DIR = Path("/tmp/spotify-tui")


def _vibrant(r: int, g: int, b: int) -> tuple[int, int, int]:
    """Boost saturation and brightness so the accent is always punchy."""
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    s = max(s, 0.55)
    v = max(v, 0.65)
    r2, g2, b2 = colorsys.hsv_to_rgb(h, s, v)
    return int(r2 * 255), int(g2 * 255), int(b2 * 255)


def _render_ansi(img_path: Path, w: int, h: int) -> str:
    """Render an image as half-block ANSI art sized exactly w x h cells.

    Each character cell shows two vertical pixels via the ▀ glyph (foreground
    = top pixel, background = bottom pixel), so the source image is fit to
    w x (h * 2) pixels. ImageOps.fit crops to cover that box exactly, rather
    than letterboxing, so the art fills the frame with no gaps.
    """
    with Image.open(img_path) as raw:
        img = ImageOps.fit(raw.convert("RGB"), (w, h * 2), Image.LANCZOS)

    px = img.load()
    lines = []
    for y in range(0, h * 2, 2):
        row = []
        for x in range(w):
            r1, g1, b1 = px[x, y]
            r2, g2, b2 = px[x, y + 1]
            row.append(f"\x1b[38;2;{r1};{g1};{b1}m\x1b[48;2;{r2};{g2};{b2}m▀")
        lines.append("".join(row) + "\x1b[0m")
    return "\n".join(lines)


class AlbumArt(Static):
    """Downloads album art, caches it, renders as half-block ANSI art, emits dominant color."""

    class ColorExtracted(Message):
        def __init__(self, r: int, g: int, b: int) -> None:
            super().__init__()
            self.color = (r, g, b)

    def __init__(self, **kwargs) -> None:
        super().__init__("[dim]♫[/]", **kwargs)
        self._loaded_track_id: str | None = None
        self._img_path: Path | None = None

    def on_resize(self, event: events.Resize) -> None:
        if self._img_path is not None:
            self._render_art()

    @work(thread=True)
    def load(self, url: str, track_id: str) -> None:
        if track_id == self._loaded_track_id:
            return
        self._loaded_track_id = track_id

        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        img_path = CACHE_DIR / f"{track_id}.jpg"

        if not img_path.exists():
            try:
                with urllib.request.urlopen(url, timeout=10) as resp:
                    img_path.write_bytes(resp.read())
            except Exception:
                return

        self._img_path = img_path
        self._render_art()

        # Extract dominant color and emit it
        try:
            r, g, b = ColorThief(str(img_path)).get_color(quality=1)
            r, g, b = _vibrant(r, g, b)
            self.post_message(self.ColorExtracted(r, g, b))
        except Exception:
            pass

    @work(thread=True, exclusive=True)
    def _render_art(self) -> None:
        if self._img_path is None:
            return

        # self.size is already the content box (border/padding excluded), so
        # render exactly to it — no extra margin — to fill the frame fully.
        w = max(self.size.width, 16)
        h = max(self.size.height, 8)

        try:
            ansi = _render_ansi(self._img_path, w, h)
        except Exception:
            return

        self.app.call_from_thread(self.update, Text.from_ansi(ansi))
