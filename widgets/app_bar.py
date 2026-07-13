"""Custom top bar — replaces Textual's built-in Header."""
from __future__ import annotations

from textual.widgets import Static

from config import get_palette


class AppBar(Static):
    """One-line top bar showing the app name, fully styled by the active theme."""

    def __init__(self, subtitle: str = "", **kwargs) -> None:
        super().__init__("", markup=True, **kwargs)
        self._subtitle = subtitle

    def on_mount(self) -> None:
        self.refresh_bar()

    def refresh_bar(self) -> None:
        config  = self.app.config
        palette = get_palette(config)
        a, fg   = palette["accent"], palette["fg"]
        retro   = config.theme.style == "retro"

        self.styles.background = palette["header_bg"]

        if retro:
            name = "ROOTNOTE"
            text = (
                f"  [{a}]{name} :: {self._subtitle.upper()}[/]"
                if self._subtitle else
                f"  [{a}]{name}[/]"
            )
        else:
            name = "rootnote"
            text = (
                f"  [{fg}]{name}[/]   [{a}]{self._subtitle}[/]"
                if self._subtitle else
                f"  [{fg}]{name}[/]"
            )

        self.update(text)
