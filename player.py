"""librespot subprocess — Spotify Connect playback device."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

DEVICE_NAME = "rootnote"
_LOG_PATH   = Path.home() / ".cache" / "spotify-tui" / "librespot.log"


class LibrespotProcess:
    """Wraps a librespot subprocess registered as a Spotify Connect device.

    librespot handles the Spotify Connect protocol, audio decoding, and
    output. rootnote's existing Web API calls stay the same — they just
    target this device instead of an external one.

    Requires the `librespot` binary on PATH. If it isn't present,
    available() returns False and the caller falls back gracefully.
    """

    def __init__(self) -> None:
        self._process: subprocess.Popen | None = None
        self._external_pid: int | None = None
        self._log_fh = None

    @staticmethod
    def available() -> bool:
        """Return True if the librespot binary is on PATH."""
        return shutil.which("librespot") is not None

    @staticmethod
    def kill_existing() -> None:
        """Kill any librespot processes left over from a previous session."""
        subprocess.run(["pkill", "-x", "librespot"], capture_output=True)

    def attach_existing(self) -> None:
        """Attach to an already-running librespot without spawning a new one."""
        result = subprocess.run(
            ["pgrep", "-x", "librespot"], capture_output=True, text=True
        )
        if result.returncode == 0:
            self._external_pid = int(result.stdout.strip().split()[0])

    def start(self, access_token: str) -> None:
        """Launch librespot authenticated with the given Spotify access token."""
        _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        self._log_fh = open(_LOG_PATH, "w")
        self._process = subprocess.Popen(
            [
                "librespot",
                "--name",            DEVICE_NAME,
                "--access-token",    access_token,
                "--backend",         "rodio",
                "--bitrate",         "320",
                "--initial-volume",  "50",
                "--device-type",     "computer",
                "--disable-audio-cache",
            ],
            stdout=self._log_fh,
            stderr=self._log_fh,
            stdin=subprocess.DEVNULL,
            start_new_session=True,  # detach from our controlling terminal
        )

    def restart(self, access_token: str) -> None:
        """Stop and relaunch with a fresh token (called on token refresh)."""
        self.stop()
        self.start(access_token)

    def stop(self) -> None:
        """Terminate librespot gracefully, with a kill fallback."""
        if self._process is None:
            return
        if self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self._process.kill()
        self._process = None
        if self._log_fh:
            try:
                self._log_fh.close()
            except Exception:
                pass
            self._log_fh = None

    @property
    def running(self) -> bool:
        if self._process is not None and self._process.poll() is None:
            return True
        if self._external_pid is not None:
            try:
                os.kill(self._external_pid, 0)
                return True
            except (ProcessLookupError, PermissionError):
                self._external_pid = None
        return False
