"""Thin wrapper around spotipy calls used by widgets."""

from __future__ import annotations

from typing import Any

import spotipy
from requests import ConnectionError as RequestsConnectionError
from spotipy.exceptions import SpotifyException


class SpotifyClient:
    def __init__(self, sp: spotipy.Spotify) -> None:
        self._sp = sp
        # Pinned output device; set on startup (defaults to rootnote if
        # available) and updated via the device picker. None = use whatever
        # Spotify considers the active device.
        self.target_device_id:   str | None = None
        self.target_device_name: str | None = None

    def _call(self, fn, *args, **kwargs) -> Any | None:
        """Execute a spotipy call, swallowing 204 / empty responses gracefully."""
        try:
            return fn(*args, **kwargs)
        except SpotifyException as e:
            if e.http_status == 429:
                pass  # TODO: surface back-off
            return None
        except (RequestsConnectionError, OSError):
            return None

    # read

    def current_playback(self) -> dict | None:
        return self._call(self._sp.current_playback)

    def current_user(self) -> dict | None:
        return self._call(self._sp.current_user)

    def search(self, query: str, limit: int = 10) -> dict | None:
        return self._call(self._sp.search, q=query, limit=limit, type="track")

    def search_albums(self, query: str, limit: int = 10) -> dict | None:
        return self._call(self._sp.search, q=query, limit=limit, type="album")

    def user_playlists(self, limit: int = 50) -> dict | None:
        return self._call(self._sp.current_user_playlists, limit=limit)

    def get_access_token(self) -> str | None:
        """Return a valid access token, refreshing if needed."""
        try:
            result = self._sp.auth_manager.get_access_token()
            # SpotifyOAuth returns a dict; SpotifyPKCE returns the token string directly.
            if isinstance(result, dict):
                return result.get("access_token")
            return result or None
        except Exception:
            return None

    def list_devices(self) -> list[dict]:
        """Return all available Spotify Connect devices."""
        result = self._call(self._sp.devices)
        return (result or {}).get("devices", [])

    def _active_device_id(self) -> str | None:
        """Return the pinned target device if set, else search for rootnote, else first available."""
        if self.target_device_id:
            return self.target_device_id
        devices = self.list_devices()
        # Prefer rootnote if it just registered but wasn't pinned yet.
        for d in devices:
            if d.get("name") == "rootnote":
                self.target_device_id   = d["id"]
                self.target_device_name = d["name"]
                return d["id"]
        return devices[0]["id"] if devices else None

    def play_track(self, uri: str) -> str | None:
        """Start playback of a track URI. Returns an error string, or None on success."""
        device_id = self._active_device_id()
        if device_id is None:
            return "No active device found — rootnote may still be starting up, try again in a moment"
        try:
            self._sp.start_playback(device_id=device_id, uris=[uri])
            return None
        except SpotifyException as e:
            return str(e)
        except (RequestsConnectionError, OSError) as e:
            return str(e)

    def play_context(self, uri: str) -> str | None:
        """Start playback of a context URI (album/playlist). Returns error string or None."""
        device_id = self._active_device_id()
        if device_id is None:
            return "No active device found — rootnote may still be starting up, try again in a moment"
        try:
            self._sp.start_playback(device_id=device_id, context_uri=uri)
            return None
        except SpotifyException as e:
            return str(e)
        except (RequestsConnectionError, OSError) as e:
            return str(e)

    def transfer_playback(self, device_id: str, play: bool = True) -> None:
        self._call(self._sp.transfer_playback, device_id, force_play=play)

    def queue(self) -> dict | None:
        return self._call(self._sp.queue)

    def audio_features(self, track_id: str) -> dict | None:
        results = self._call(self._sp.audio_features, [track_id])
        if results:
            return results[0]
        return None

    # write

    def play_pause(self, is_playing: bool) -> None:
        if is_playing:
            self._call(self._sp.pause_playback)
        else:
            self._call(self._sp.start_playback)

    def next_track(self) -> None:
        self._call(self._sp.next_track)

    def previous_track(self) -> None:
        self._call(self._sp.previous_track)

    def set_volume(self, volume_percent: int) -> None:
        volume_percent = max(0, min(100, volume_percent))
        self._call(self._sp.volume, volume_percent)

    def toggle_shuffle(self, state: bool) -> None:
        self._call(self._sp.shuffle, state)

    def cycle_repeat(self, current: str) -> None:
        """Cycle through off -> context -> track -> off."""
        states = ["off", "context", "track"]
        next_state = states[(states.index(current) + 1) % len(states)]
        self._call(self._sp.repeat, next_state)

    def add_to_queue(self, uri: str) -> None:
        self._call(self._sp.add_to_queue, uri)
