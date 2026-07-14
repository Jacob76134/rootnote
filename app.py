"""Textual App entrypoint."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from textual import work
from textual.app import App, ComposeResult
from textual.widgets import Static

from auth import CACHE_PATH, get_spotify
from client import SpotifyClient
from config import AppConfig, apply_theme, load_config
from player import LibrespotProcess
from screens.now_playing import NowPlayingScreen
from widgets.app_bar import AppBar


class SpotifyTUI(App):
    """rootnote — a vibey terminal Spotify controller."""

    CSS_PATH = "theme.tcss"
    TITLE    = "rootnote"

    def __init__(self) -> None:
        super().__init__()
        self.config: AppConfig = load_config()
        self.player: LibrespotProcess | None = None

    def compose(self) -> ComposeResult:
        yield AppBar()
        yield Static("Authenticating with Spotify...", id="status")

    def on_mount(self) -> None:
        self._authenticate()

    @work(thread=True, exclusive=True)
    def _authenticate(self) -> None:
        try:
            sp     = get_spotify()
            client = SpotifyClient(sp)
            user   = client.current_user()
            if user is None:
                # current_user() returns None on any API failure (network,
                # bad token, etc.) — don't push a broken NowPlayingScreen.
                raise Exception(
                    "Could not reach Spotify API. "
                    "Check your credentials, network, and that your .env is set up."
                )
            display = user.get("display_name") or user.get("id", "")
            self.app.call_from_thread(
                self.query_one("#status", Static).update,
                f"Connected as [bold green]{display}[/] — loading...",
            )

            # Start librespot so rootnote registers as a Spotify Connect device.
            # Falls back silently if the binary isn't installed.
            if LibrespotProcess.available():
                self.player = LibrespotProcess()
                already_up  = subprocess.run(
                    ["pgrep", "-x", "librespot"], capture_output=True
                ).returncode == 0

                if already_up:
                    # Reuse the running instance — don't spawn a second one.
                    self.player.attach_existing()
                else:
                    token = client.get_access_token()
                    if token:
                        self.player.start(token)
                        self.app.call_from_thread(
                            self.query_one("#status", Static).update,
                            f"Connected as [bold green]{display}[/] — starting device...",
                        )

                # Either way, pin the rootnote device (up to 20s to appear).
                for _ in range(40):
                    time.sleep(0.5)
                    for d in client.list_devices():
                        if d.get("name") == "rootnote":
                            client.target_device_id   = d["id"]
                            client.target_device_name = d["name"]
                            break
                    if client.target_device_id:
                        break

            self.app.call_from_thread(self.push_screen, NowPlayingScreen(client))
        except EnvironmentError as e:
            self.app.call_from_thread(
                self.query_one("#status", Static).update,
                f"[red]Config error:[/] {e}",
            )
        except Exception as e:
            self.app.call_from_thread(
                self.query_one("#status", Static).update,
                f"[red]{e}[/]",
            )

    def on_unmount(self) -> None:
        if self.player:
            self.player.stop()
            self.player = None

    # ── theme ──────────────────────────────────────────────────────────────────

    def apply_current_theme(self) -> None:
        apply_theme(self, self.config)

    # ── sign out ───────────────────────────────────────────────────────────────

    def sign_out(self) -> None:
        if self.player:
            self.player.stop()
            self.player = None
        cache = Path.home() / ".cache" / "spotify-tui" / "token.json"
        cache.unlink(missing_ok=True)
        self.exit()


def main() -> None:
    if not CACHE_PATH.exists():
        # Spotipy's OAuth flow (browser open + local HTTP server) uses
        # stdin/stdout, which Textual takes over once the TUI starts.
        # Trigger it here in the plain terminal first so the user can log in
        # before the UI launches. The token is cached on disk, then the TUI
        # worker loads it from cache instantly (no second browser prompt).
        print("No Spotify session found — opening browser for authentication...")
        try:
            sp = get_spotify()
            sp.current_user()  # forces the OAuth flow + token exchange
        except EnvironmentError as e:
            print(f"Config error: {e}")
            return
        except Exception as e:
            print(f"Authentication failed: {e}")
            return
        print("Authenticated. Starting rootnote...")
    SpotifyTUI().run()


if __name__ == "__main__":
    main()
