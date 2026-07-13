"""Search screen."""

from __future__ import annotations

from textual import work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Input, Label
from widgets.app_bar import AppBar
from widgets.hint_bar import HintBar, SearchHints

from client import SpotifyClient
from config import get_palette
from widgets.track_list import TrackItem, TrackList

_MODES   = ["tracks", "albums", "playlists"]
_LABELS  = {"tracks": "Tracks", "albums": "Albums", "playlists": "Playlists"}
_KEYS    = {"tracks": "1", "albums": "2", "playlists": "3"}


class SearchScreen(Screen):
    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
        ("1", "mode_tracks",    ""),
        ("2", "mode_albums",    ""),
        ("3", "mode_playlists", ""),
    ]

    def __init__(self, client: SpotifyClient) -> None:
        super().__init__()
        self._client = client
        self._mode   = "tracks"

    def compose(self) -> ComposeResult:
        yield AppBar(subtitle="Search")
        with Vertical(id="search-layout"):
            yield Input(placeholder="Search for a track…", id="search-input")
            yield Label("", id="mode-bar")
            yield Label("", id="search-status")
            yield TrackList(id="search-results")
        yield HintBar(SearchHints, id="hint-bar")

    def on_mount(self) -> None:
        self.query_one("#search-input", Input).focus()
        self.call_after_refresh(self.app.apply_current_theme)
        self.call_after_refresh(self._refresh_mode_bar)

    # ── mode switching ────────────────────────────────────────────────────────

    def action_mode_tracks(self)    -> None: self._set_mode("tracks")
    def action_mode_albums(self)    -> None: self._set_mode("albums")
    def action_mode_playlists(self) -> None: self._set_mode("playlists")

    def _set_mode(self, mode: str) -> None:
        self._mode = mode
        self._refresh_mode_bar()
        inp = self.query_one("#search-input", Input)
        if mode == "playlists":
            inp.placeholder = "Your playlists"
            self._set_status("[dim]Loading playlists…[/]")
            self._load_playlists()
        elif mode == "albums":
            inp.placeholder = "Search for an album…"
            self._set_status("")
            self.query_one(TrackList).clear()
        else:
            inp.placeholder = "Search for a track…"
            self._set_status("")
            self.query_one(TrackList).clear()

    def _refresh_mode_bar(self) -> None:
        palette = get_palette(self.app.config)
        accent  = palette["accent"]
        dim     = palette["dim"]
        retro   = self.app.config.theme.style == "retro"
        parts   = []
        for mode in _MODES:
            key   = _KEYS[mode]
            label = _LABELS[mode].upper() if retro else _LABELS[mode]
            if mode == self._mode:
                parts.append(f"[bold {accent}]{label}[/]")
            else:
                if retro:
                    parts.append(f"[{dim}][[{key}]] {label}[/]")
                else:
                    parts.append(f"[{dim}]{key} {label}[/]")
        self.query_one("#mode-bar", Label).update("  " + "   ".join(parts))

    # ── input ─────────────────────────────────────────────────────────────────

    def on_input_submitted(self, event: Input.Submitted) -> None:
        query = event.value.strip()
        if self._mode == "playlists":
            return
        if not query:
            return
        self._set_status("[dim]Searching…[/]")
        if self._mode == "albums":
            self._search_albums(query)
        else:
            self._search_tracks(query)

    # ── workers ───────────────────────────────────────────────────────────────

    @work(thread=True)
    def _search_tracks(self, query: str) -> None:
        try:
            results = self._client.search(query)
            tracks  = results.get("tracks", {}).get("items", []) if results else []
        except Exception as e:
            self.app.call_from_thread(self._set_status, f"[red]Error:[/] {e}")
            return
        self.app.call_from_thread(self._on_track_results, tracks)

    @work(thread=True)
    def _search_albums(self, query: str) -> None:
        try:
            results = self._client.search_albums(query)
            albums  = results.get("albums", {}).get("items", []) if results else []
        except Exception as e:
            self.app.call_from_thread(self._set_status, f"[red]Error:[/] {e}")
            return
        self.app.call_from_thread(self._on_album_results, albums)

    @work(thread=True)
    def _load_playlists(self) -> None:
        try:
            results   = self._client.user_playlists()
            playlists = results.get("items", []) if results else []
        except Exception as e:
            self.app.call_from_thread(self._set_status, f"[red]Error:[/] {e}")
            return
        self.app.call_from_thread(self._on_playlist_results, playlists)

    # ── callbacks (run on main thread via call_from_thread) ───────────────────

    def _on_track_results(self, tracks: list) -> None:
        self._show_results(tracks, "track")

    def _on_album_results(self, albums: list) -> None:
        self._show_results(albums, "album")

    def _on_playlist_results(self, playlists: list) -> None:
        self._show_results(playlists, "playlist")

    # ── UI helpers ────────────────────────────────────────────────────────────

    def _set_status(self, text: str) -> None:
        self.query_one("#search-status", Label).update(text)

    def _show_results(self, items: list, result_type: str) -> None:
        noun = {"track": "tracks", "album": "albums", "playlist": "playlists"}[result_type]
        if items:
            hint = "enter to play, a to queue" if result_type == "track" else "enter to play"
            self._set_status(f"[dim]{len(items)} {noun} — {hint}[/]")
        else:
            self._set_status(f"[dim]No {noun} found.[/]")
        tl = self.query_one(TrackList)
        tl.load(items, result_type)
        if items:
            tl.focus()
            self.call_after_refresh(lambda: setattr(tl, "index", 0))

    # ── selection ─────────────────────────────────────────────────────────────

    def on_track_list_track_selected(self, event: TrackList.TrackSelected) -> None:
        self._set_status("[dim]Starting playback…[/]")
        if event.result_type in ("album", "playlist"):
            self._play_context(event.track)
        else:
            self._play_track(event.track)

    def on_key(self, event) -> None:
        if event.key == "a" and self._mode == "tracks":
            tl   = self.query_one(TrackList)
            item = tl.highlighted_child
            if isinstance(item, TrackItem) and item.result_type == "track":
                self._queue_track(item.track)

    @work(thread=True)
    def _play_track(self, track: dict) -> None:
        uri = track.get("uri")
        if not uri:
            return
        error = self._client.play_track(uri)
        if error:
            self.app.call_from_thread(self._set_status, f"[red]Error:[/] {error}")
            return
        self.app.call_from_thread(self.app.pop_screen)

    @work(thread=True)
    def _play_context(self, item: dict) -> None:
        uri = item.get("uri")
        if not uri:
            return
        error = self._client.play_context(uri)
        if error:
            self.app.call_from_thread(self._set_status, f"[red]Error:[/] {error}")
            return
        self.app.call_from_thread(self.app.pop_screen)

    @work(thread=True)
    def _queue_track(self, track: dict) -> None:
        uri = track.get("uri")
        if uri:
            self._client.add_to_queue(uri)
        name = track.get("name", "track")
        self.app.call_from_thread(self._set_status, f"[green]Added to queue:[/] {name}")
