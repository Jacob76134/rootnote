"""Spotify OAuth wrapper with token caching."""

from __future__ import annotations

import os
from pathlib import Path

import spotipy
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyPKCE

load_dotenv()

CLIENT_ID    = os.environ.get("SPOTIPY_CLIENT_ID", "")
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
    if not CLIENT_ID:
        raise EnvironmentError(
            "SPOTIPY_CLIENT_ID is not set. "
            "Add it to a .env file in the rootnote directory. "
            "See the README for setup instructions."
        )
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    auth_manager = SpotifyPKCE(
        client_id=CLIENT_ID,
        redirect_uri=REDIRECT_URI,
        scope=SCOPES,
        cache_path=str(CACHE_PATH),
        open_browser=True,
    )
    return spotipy.Spotify(auth_manager=auth_manager, requests_timeout=8)
