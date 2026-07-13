"""Spotify OAuth wrapper with token caching."""

from __future__ import annotations

from pathlib import Path

import spotipy
from spotipy.oauth2 import SpotifyPKCE

# Your Spotify Developer app Client ID.
# Create a free app at https://developer.spotify.com/dashboard and add
# http://127.0.0.1:8888/callback as a Redirect URI — one time, by you.
# Users never need their own app or credentials.
CLIENT_ID    = "6ec30a3054d14434a808e8ffc528a176"
REDIRECT_URI = "http://127.0.0.1:8888/callback"

SCOPES = " ".join([
    "streaming",                   # required for librespot --access-token auth
    "user-read-playback-state",
    "user-modify-playback-state",
    "user-read-currently-playing",
    "playlist-read-private",
    "user-read-recently-played",
])

CACHE_DIR  = Path.home() / ".cache" / "spotify-tui"
CACHE_PATH = CACHE_DIR / "token.json"


def get_spotify() -> spotipy.Spotify:
    """Return an authenticated Spotify client, prompting OAuth if needed."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    auth_manager = SpotifyPKCE(
        client_id=CLIENT_ID,
        redirect_uri=REDIRECT_URI,
        scope=SCOPES,
        cache_path=str(CACHE_PATH),
        open_browser=True,
    )
    return spotipy.Spotify(auth_manager=auth_manager, requests_timeout=8)
