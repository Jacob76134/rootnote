"""Queue screen — Phase 4."""

from __future__ import annotations

from textual import work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Label
from widgets.app_bar import AppBar
from widgets.hint_bar import HintBar, QueueHints

from client import SpotifyClient
from widgets.track_list import TrackList


class QueueScreen(Screen):
    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
        ("r", "refresh", "Refresh"),
    ]

    def __init__(self, client: SpotifyClient) -> None:
        super().__init__()
        self._client = client

    def compose(self) -> ComposeResult:
        yield AppBar(subtitle="Queue")
        with Vertical(id="queue-layout"):
            yield Label("Up Next", id="queue-title")
            yield Label("", id="queue-status")
            yield TrackList(id="queue-list")
        yield HintBar(QueueHints, id="hint-bar")

    def on_mount(self) -> None:
        self._load_queue()
        self.call_after_refresh(self.app.apply_current_theme)

    def action_refresh(self) -> None:
        self.query_one("#queue-status", Label).update("[dim]Refreshing…[/]")
        self._load_queue()

    @work(thread=True)
    def _load_queue(self) -> None:
        result = self._client.queue()
        tracks = []
        if result:
            tracks = result.get("queue", [])
        self.app.call_from_thread(self._show_queue, tracks)

    def _show_queue(self, tracks: list[dict]) -> None:
        status = self.query_one("#queue-status", Label)
        if tracks:
            status.update(f"[dim]{len(tracks)} tracks[/]")
        else:
            status.update("[dim]Queue is empty.[/]")
        self.query_one(TrackList).load(tracks)
