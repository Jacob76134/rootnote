"""Album art widget — Phase 3/5."""

from __future__ import annotations

import colorsys
import subprocess
import urllib.request
from pathlib import Path

from colorthief import ColorThief
from rich.text import Text
from textual import work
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


class AlbumArt(Static):
    """Downloads album art, caches it, renders via chafa, emits dominant color."""

    class ColorExtracted(Message):
        def __init__(self, r: int, g: int, b: int) -> None:
            super().__init__()
            self.color = (r, g, b)

    def __init__(self, **kwargs) -> None:
        super().__init__("[dim]♫[/]", **kwargs)
        self._loaded_track_id: str | None = None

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

        w = max(self.size.width - 2, 16)
        h = max(self.size.height - 1, 8)

        try:
            result = subprocess.run(
                ["chafa", "--format=symbols", f"--size={w}x{h}", str(img_path)],
                capture_output=True,
                text=True,
                timeout=10,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
            )
        except FileNotFoundError:
            self.app.call_from_thread(self.update, "[dim]install chafa for album art[/]")
            return
        except subprocess.TimeoutExpired:
            return

        if result.returncode == 0:
            self.app.call_from_thread(self.update, Text.from_ansi(result.stdout))

        # Extract dominant color and emit it
        try:
            r, g, b = ColorThief(str(img_path)).get_color(quality=1)
            r, g, b = _vibrant(r, g, b)
            self.post_message(self.ColorExtracted(r, g, b))
        except Exception:
            pass
