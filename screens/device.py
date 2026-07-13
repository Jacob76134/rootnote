"""Device picker screen — choose Spotify Connect output."""
from __future__ import annotations

from textual import work
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Static

from client import SpotifyClient
from config import get_palette
from widgets.app_bar import AppBar
from widgets.hint_bar import HintBar, DeviceHints


class DeviceScreen(Screen):
    BINDINGS = [
        ("escape", "back",      "Back"),
        ("up",     "move_up",   ""),
        ("down",   "move_down", ""),
        ("enter",  "select",    "Select"),
    ]

    def __init__(self, client: SpotifyClient) -> None:
        super().__init__()
        self._client  = client
        self._devices: list[dict] = []
        self._cursor  = 0

    def compose(self) -> ComposeResult:
        yield AppBar(subtitle="Output Device")
        yield Static("", id="device-content", markup=True)
        yield HintBar(DeviceHints, id="hint-bar")

    def on_mount(self) -> None:
        self.call_after_refresh(self.app.apply_current_theme)
        self._load_devices()

    @work(thread=True)
    def _load_devices(self) -> None:
        devices = self._client.list_devices()
        self.app.call_from_thread(self._on_devices, devices)

    def _on_devices(self, devices: list[dict]) -> None:
        # If librespot is running but hasn't surfaced in the API response yet,
        # inject a synthetic entry so the user can still select it.
        player = getattr(self.app, "player", None)
        ids = {d["id"] for d in devices}
        if (
            player and player.running
            and self._client.target_device_id
            and self._client.target_device_id not in ids
        ):
            devices = [
                {
                    "id":   self._client.target_device_id,
                    "name": self._client.target_device_name or "rootnote",
                    "type": "Computer",
                    "_synthetic": True,
                }
            ] + devices

        self._devices = devices
        # Pre-select the currently pinned device
        for i, d in enumerate(devices):
            if d["id"] == self._client.target_device_id:
                self._cursor = i
                break
        self._draw()

    def action_back(self) -> None:
        self.app.pop_screen()

    def action_move_up(self) -> None:
        if self._devices:
            self._cursor = (self._cursor - 1) % len(self._devices)
            self._draw()

    def action_move_down(self) -> None:
        if self._devices:
            self._cursor = (self._cursor + 1) % len(self._devices)
            self._draw()

    def action_select(self) -> None:
        if not self._devices:
            return
        d = self._devices[self._cursor]
        self._client.target_device_id   = d["id"]
        self._client.target_device_name = d["name"]
        self.app.pop_screen()

    def _draw(self) -> None:
        palette = get_palette(self.app.config)
        a, d    = palette["accent"], palette["dim"]
        retro   = self.app.config.theme.style == "retro"

        lines = [
            f"  [{a}]{'OUTPUT DEVICE' if retro else 'Output Device'}[/]",
            f"  [{d}]{'─' * 44}[/]",
            "",
        ]

        if not self._devices:
            lines.append(f"  [{d}]No devices found — make sure Spotify is running[/]")
        else:
            for i, dev in enumerate(self._devices):
                name    = dev.get("name", "Unknown")
                kind    = dev.get("type", "").capitalize()
                active  = "● " if dev["id"] == self._client.target_device_id else "  "
                cur     = f"[{a}]▶[/]" if i == self._cursor else " "
                if i == self._cursor:
                    lines.append(f"  {cur} [{a}]{active}{name}[/]  [{d}]{kind}[/]")
                else:
                    lines.append(f"  {cur} {active}{name}  [{d}]{kind}[/]")

        lines += ["", "", f"  [{d}]↑↓ navigate    Enter select    Esc back[/]"]
        self.query_one("#device-content", Static).update("\n".join(lines))
