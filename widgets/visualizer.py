"""Animated bar visualizer — modern smooth bars or retro block chars."""
from __future__ import annotations

import math
import time

from textual.widgets import Static

NUM_BARS   = 24
_MODERN    = " ▁▂▃▄▅▆▇█"
_RETRO     = " ░▒▓█"


class Visualizer(Static):
    """Fake visualizer pulsing to audio_features tempo/energy."""

    def __init__(self, **kwargs) -> None:
        super().__init__("", **kwargs)
        self._tempo      = 120.0
        self._energy     = 0.5
        self._is_playing = False
        self._accent     = "#1db954"
        self._retro      = False

    def on_mount(self) -> None:
        self.set_interval(1 / 20, self._tick)

    def update_track(self, tempo: float, energy: float) -> None:
        self._tempo  = tempo
        self._energy = energy

    def update_playing(self, is_playing: bool) -> None:
        self._is_playing = is_playing

    def update_accent(self, r: int, g: int, b: int) -> None:
        self._accent = f"#{r:02x}{g:02x}{b:02x}"

    def set_retro(self, retro: bool) -> None:
        self._retro = retro

    def _tick(self) -> None:
        chars     = _RETRO if self._retro else _MODERN
        idle_char = "░" if self._retro else "▂"
        idle_col  = "#002200" if self._retro else "#333333"

        if not self._is_playing:
            self.update(f"[{idle_col}]{idle_char * NUM_BARS}[/]")
            return

        t    = time.monotonic()
        freq = self._tempo / 60.0
        bars = []
        for i in range(NUM_BARS):
            phase = 2 * math.pi * freq * t + (i / NUM_BARS) * 2 * math.pi
            h     = (math.sin(phase) * 0.6 + math.sin(phase * 1.7 + 1.2) * 0.4 + 1) / 2
            h     = max(0.05, h * self._energy)
            idx   = min(int(h * (len(chars) - 1)), len(chars) - 1)
            bars.append(chars[idx])
        self.update(f"[{self._accent}]{''.join(bars)}[/]")
