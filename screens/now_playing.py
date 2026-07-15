"""Now Playing screen."""
from __future__ import annotations

import time

from textual import work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.message import Message
from textual.widgets import Static

from config import get_palette
from client import SpotifyClient
from screens.search import SearchScreen
from screens.queue import QueueScreen
from screens.customize import CustomizeScreen
from screens.device import DeviceScreen
from screens.help import HelpScreen
from widgets.album_art import AlbumArt
from widgets.app_bar import AppBar
from widgets.hint_bar import HintBar, NowPlayingHints
from widgets.progress_bar import TrackProgressBar
from widgets.utils import fmt_ms as _fmt_ms
from widgets.visualizer import Visualizer


class ControlBtn(Static):
    """Clickable icon button for the modern controls row."""

    def __init__(self, icon: str, action_name: str, **kwargs) -> None:
        super().__init__(icon, markup=True, **kwargs)
        self._action_name = action_name

    def on_click(self) -> None:
        fn = getattr(self.screen, f"action_{self._action_name}", None)
        if callable(fn):
            fn()


class VolumeSlider(Static):
    """Clickable, scrollable line-based volume bar."""

    class VolumeSet(Message):
        def __init__(self, volume: int) -> None:
            super().__init__()
            self.volume = volume

    _BAR = 10

    def __init__(self, **kwargs) -> None:
        super().__init__("", markup=True, **kwargs)
        self._volume = 0

    def set_volume(self, volume: int) -> None:
        self._volume = volume
        filled = round(volume * self._BAR / 100)
        bar    = "█" * filled + "░" * (self._BAR - filled)
        self.update(f"[dim]|[/] {bar} [dim]{volume:3d}%[/]")

    def on_click(self, event) -> None:
        # Map click x across widget width → 0-100
        w = self.size.width
        if w > 0:
            vol = max(0, min(100, round(event.x / w * 100)))
            self.post_message(self.VolumeSet(vol))

    def on_mouse_scroll_up(self, event) -> None:
        event.stop()
        self.post_message(self.VolumeSet(min(100, self._volume + 5)))

    def on_mouse_scroll_down(self, event) -> None:
        event.stop()
        self.post_message(self.VolumeSet(max(0, self._volume - 5)))


class NowPlayingScreen(Screen):
    BINDINGS = [
        ("space",         "play_pause",     ""),
        ("n",             "next_track",     ""),
        ("p",             "prev_track",     ""),
        ("s",             "toggle_shuffle", ""),
        ("r",             "cycle_repeat",   ""),
        ("+",             "volume_up",      ""),
        ("-",             "volume_down",    ""),
        ("q",             "quit",           ""),
        ("/",             "search",         ""),
        ("tab",           "queue",          ""),
        ("o",             "output",         ""),
        ("comma",         "customize",      ""),
        ("question_mark", "help",           ""),
    ]

    def __init__(self, client: SpotifyClient) -> None:
        super().__init__()
        self._client          = client
        self._is_playing      = False
        self._shuffle         = False
        self._repeat          = "off"
        self._volume          = 50
        self._current_track_id: str | None = None
        self._api_progress_ms = 0
        self._api_sync_time   = 0.0
        self._duration_ms     = 1
        self._last_state: dict | None = None
        self._last_tempo      = 120.0
        self._last_energy     = 0.5

    def compose(self) -> ComposeResult:
        yield AppBar()
        with Horizontal(id="main-layout"):
            yield AlbumArt(id="album-art")
            with Vertical(id="now-playing"):
                yield Static("", id="track-name")
                yield Static("", id="artist-album")
                with Horizontal(id="progress-row"):
                    yield Static("0:00", id="elapsed")
                    yield TrackProgressBar(id="progress")
                    yield Static("0:00", id="duration")
                # Both bars always in the DOM; apply_theme toggles display.
                yield Static("", id="controls-retro")
                with Horizontal(id="controls-modern"):
                    yield ControlBtn("⏮", "prev_track",     id="ctrl-prev")
                    yield ControlBtn("▶", "play_pause",     id="ctrl-play")
                    yield ControlBtn("⏭", "next_track",     id="ctrl-next")
                    yield Static("",                         id="ctrl-gap")
                    yield ControlBtn("⇄", "toggle_shuffle", id="ctrl-shuffle")
                    yield ControlBtn("↻", "cycle_repeat",   id="ctrl-repeat")
                    yield VolumeSlider(                      id="ctrl-volume")
                yield Visualizer(id="visualizer")
                yield Static("", id="status-bar")
        yield HintBar(NowPlayingHints, id="hint-bar")

    def on_mount(self) -> None:
        self._poll()
        self.set_interval(1.0,  self._poll)
        self.set_interval(0.1,  self._tick_progress)
        # Spotify access tokens expire after 60 min. Refresh librespot's token
        # at 50 min so it never loses its Connect registration mid-session.
        self.set_interval(50 * 60, self._refresh_player_token)
        # Apply saved theme after first layout pass
        self.call_after_refresh(self.app.apply_current_theme)

    def on_screen_resume(self) -> None:
        """Called when this screen becomes active again (e.g. after Customize closes)."""
        if self._last_state:
            self._update_ui(self._last_state)
        # Defer so Textual finishes re-applying CSS before we override with palette colors.
        self.call_after_refresh(self.app.apply_current_theme)

    # smooth progress interpolation

    def _tick_progress(self) -> None:
        if not self._is_playing or self._duration_ms <= 1:
            return
        elapsed   = (time.monotonic() - self._api_sync_time) * 1000
        estimated = min(int(self._api_progress_ms + elapsed), self._duration_ms)
        self.query_one("#elapsed", Static).update(_fmt_ms(estimated))
        self.query_one(TrackProgressBar).sync(estimated, self._duration_ms)

    # API poll

    @work(thread=True, exclusive=True)
    def _poll(self) -> None:
        state = self._client.current_playback()
        self.app.call_from_thread(self._update_ui, state)

    def _update_ui(self, state: dict | None) -> None:
        self._last_state = state
        is_retro         = self.app.config.theme.style == "retro"

        if not state or not state.get("item"):
            player      = getattr(self.app, "player", None)
            target_name = self._client.target_device_name
            if player and player.running:
                idle   = "[ READY ]" if is_retro else "[dim]rootnote ready[/]"
                sub    = "" if is_retro else "[dim]search for something to play[/]"
            else:
                idle = "[ NO SIGNAL ]" if is_retro else "[dim]Nothing playing[/]"
                sub  = ""
            device_line = f"[dim]→ {target_name}[/]" if target_name else ""
            self.query_one("#track-name",   Static).update(idle)
            self.query_one("#artist-album", Static).update(sub)
            self.query_one("#controls-retro", Static).update("")
            self.query_one("#status-bar",   Static).update(device_line)
            self.query_one(Visualizer).update_playing(False)
            return

        item        = state["item"]
        track       = item.get("name", "—")
        artists     = ", ".join(a["name"] for a in item.get("artists", []))
        album       = item.get("album", {}).get("name", "—")
        progress_ms = state.get("progress_ms", 0) or 0
        duration_ms = item.get("duration_ms", 1) or 1

        self._is_playing = state.get("is_playing", False)
        self._shuffle    = state.get("shuffle_state", False)
        self._repeat     = state.get("repeat_state", "off")
        device           = state.get("device") or {}
        self._volume     = device.get("volume_percent") or self._volume
        device_name      = device.get("name", "—")

        self._api_progress_ms = progress_ms
        self._api_sync_time   = time.monotonic()
        self._duration_ms     = duration_ms

        # Album art + audio features on track change
        track_id = item.get("id")
        if track_id and track_id != self._current_track_id:
            self._current_track_id = track_id
            images = item.get("album", {}).get("images", [])
            if images:
                self.query_one(AlbumArt).load(images[0]["url"], track_id)
            self._fetch_audio_features(track_id)

        # retro bar (always updated; display toggled by apply_theme)
        if is_retro:
            track_line = f"[bold]>> {track.upper()}[/]"
            info_line  = f"ARTIST: {artists.upper()}  ─  ALBUM: {album.upper()}"
            bpm_part   = f"  │  BPM: {int(self._last_tempo):03d}  NRG: {self._last_energy:.2f}"
            status_line = f"DEVICE: {device_name.upper()}{bpm_part}"
        else:
            track_line  = f"[bold]{track}[/]"
            info_line   = f"{artists}  [dim]•[/]  [dim]{album}[/]"
            status_line = f"[dim]{device_name}[/]"

        play_word = "PAUSE" if self._is_playing else "PLAY "
        shuf_word = "ON " if self._shuffle else "OFF"
        rpt_word  = self._repeat.upper()[:3]
        retro_ctrl = (
            f"[SPC] {play_word}  [N] NEXT  [P] PREV  │  "
            f"SHUF: {shuf_word}  REPT: {rpt_word}  │  VOL: {self._volume:03d}%"
        )
        self.query_one("#controls-retro", Static).update(retro_ctrl)

        # modern bar (always updated; display toggled by apply_theme)
        accent    = get_palette(self.app.config)["accent"]
        play_icon = "⏸" if self._is_playing else "▶"
        rpt_icon  = "↻¹" if self._repeat == "track" else "↻"
        shuf_markup = f"[bold {accent}]⇄[/]" if self._shuffle else "[dim]⇄[/]"
        rpt_markup  = f"[bold {accent}]{rpt_icon}[/]" if self._repeat != "off" else f"[dim]{rpt_icon}[/]"
        self.query_one("#ctrl-play",    ControlBtn).update(play_icon)
        self.query_one("#ctrl-shuffle", ControlBtn).update(shuf_markup)
        self.query_one("#ctrl-repeat",  ControlBtn).update(rpt_markup)
        self.query_one(VolumeSlider).set_volume(self._volume)

        self.query_one("#track-name",   Static).update(track_line)
        self.query_one("#artist-album", Static).update(info_line)
        self.query_one("#duration",     Static).update(_fmt_ms(duration_ms))
        self.query_one(TrackProgressBar).sync(progress_ms, duration_ms)
        self.query_one(Visualizer).update_playing(self._is_playing)
        self.query_one("#status-bar",   Static).update(status_line)

    # librespot token refresh

    @work(thread=True)
    def _refresh_player_token(self) -> None:
        """Restart librespot with a fresh access token before the old one expires."""
        player = getattr(self.app, "player", None)
        if player is None or not player.running:
            return
        token = self._client.get_access_token()
        if not token:
            return
        was_playing = self._is_playing
        player.restart(token)
        # Re-pin the device ID; librespot gets a new session after restart.
        self._client.target_device_id = None
        for _ in range(40):
            time.sleep(0.5)
            for d in self._client.list_devices():
                if d.get("name") == "rootnote":
                    self._client.target_device_id   = d["id"]
                    self._client.target_device_name = d["name"]
                    break
            if self._client.target_device_id:
                break
        # The restart tears down the old Connect session without telling
        # Spotify to pause, so it can keep reporting is_playing/progress
        # against a device that's no longer there. Explicitly hand playback
        # to the new session so it actually keeps going.
        if was_playing and self._client.target_device_id:
            self._client.transfer_playback(self._client.target_device_id, play=True)

    # audio features

    @work(thread=True)
    def _fetch_audio_features(self, track_id: str) -> None:
        features = self._client.audio_features(track_id)
        if not features:
            return
        tempo  = float(features.get("tempo",  120.0))
        energy = float(features.get("energy", 0.5))
        self._last_tempo  = tempo
        self._last_energy = energy
        self.app.call_from_thread(self.query_one(Visualizer).update_track, tempo, energy)

    # playback actions

    @work(thread=True)
    def action_play_pause(self) -> None:
        self._client.play_pause(self._is_playing)

    @work(thread=True)
    def action_next_track(self) -> None:
        self._client.next_track()

    @work(thread=True)
    def action_prev_track(self) -> None:
        self._client.previous_track()

    @work(thread=True)
    def action_toggle_shuffle(self) -> None:
        self._client.toggle_shuffle(not self._shuffle)

    @work(thread=True)
    def action_cycle_repeat(self) -> None:
        self._client.cycle_repeat(self._repeat)

    @work(thread=True)
    def action_volume_up(self) -> None:
        new_vol      = min(100, self._volume + 5)
        self._volume = new_vol
        self._client.set_volume(new_vol)
        self.app.call_from_thread(self._sync_volume_slider)

    @work(thread=True)
    def action_volume_down(self) -> None:
        new_vol      = max(0, self._volume - 5)
        self._volume = new_vol
        self._client.set_volume(new_vol)
        self.app.call_from_thread(self._sync_volume_slider)

    def on_volume_slider_volume_set(self, event: VolumeSlider.VolumeSet) -> None:
        self._volume = event.volume
        self._sync_volume_slider()
        self._apply_volume(event.volume)

    def _sync_volume_slider(self) -> None:
        try:
            self.query_one(VolumeSlider).set_volume(self._volume)
        except Exception:
            pass

    @work(thread=True)
    def _apply_volume(self, volume: int) -> None:
        self._client.set_volume(volume)

    def action_quit(self) -> None:
        self.app.exit()

    def action_search(self) -> None:
        self.app.push_screen(SearchScreen(self._client))

    def action_output(self) -> None:
        self.app.push_screen(DeviceScreen(self._client))

    def action_queue(self) -> None:
        self.app.push_screen(QueueScreen(self._client))

    def action_customize(self) -> None:
        self.app.push_screen(CustomizeScreen(self.app.config))

    def action_help(self) -> None:
        self.app.push_screen(HelpScreen())
