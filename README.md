# rootnote

Spotify in your terminal. Play, queue, and customize without opening a browser or app.

![now playing](assets/main.png)

rootnote is a full Spotify controller that lives in your terminal. It registers itself as a Spotify Connect device using [librespot](https://github.com/librespot-org/librespot), so your music plays through your machine the moment you open it.

---

## Features

**Full playback control:** play, pause, skip, shuffle, repeat, and volume, all from the keyboard.

**Built-in Spotify Connect device:**  rootnote registers itself as an audio output via librespot. Open it and it's ready to play. No phone, no desktop app, no web player needed.

**Search in terminal:** search tracks, albums, and playlists instantly. Queue a track or start an album with a single keypress.

![search](assets/search.png)

**Album art:** renders cover art directly in the terminal using [chafa](https://hpjansson.org/chafa/).

**Live visualizer:** an animated bar visualizer that pulses to the tempo and energy of the current track.

**Queue view:** see what's coming up with a live queue browser.

**Device switcher:** switch Spotify Connect output on the fly with `O`, between rootnote and any other active device.

**Themes:** modern and retro styles with multiple presets, switchable live from the settings screen.

| Modern — Dracula | Retro — Phosphor Green | Retro — Amber |
|:---:|:---:|:---:|
| ![dracula](assets/modernDracula.png) | ![phosphor green](assets/retroPhosphorGreen.png) | ![amber](assets/retroAmber.png) |

- Modern: `spotify`, `catppuccin-mocha`, `nord`, `gruvbox`, `dracula`, `tokyo-night`
- Retro: `phosphor-green`, `amber`, `matrix`, `cyberpunk`

---

## Spotify app setup

rootnote uses the Spotify API, which requires a Client ID from a Spotify Developer app. This is free and takes about two minutes.

1. Go to [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) and create a new app (name it anything)
2. In the app settings, add `http://127.0.0.1:8888/callback` as a Redirect URI and save
3. Copy the **Client ID** from the app overview
4. In the rootnote directory, copy `.env.example` to `.env` and fill in your Client ID:

```
SPOTIPY_CLIENT_ID=your_client_id_here
```

> rootnote will be submitted for Spotify's extended quota approval, which will remove this requirement. Until then, each user needs their own Client ID.

---

## Getting started

### Linux / macOS

**Prerequisites:**

- Python 3.11+
- A Spotify **Premium** account
- [`librespot`](https://github.com/librespot-org/librespot) — registers rootnote as a Spotify Connect device
  - Arch: `pacman -S librespot`
  - macOS: `brew install librespot`
  - Debian/Ubuntu: see [librespot releases](https://github.com/librespot-org/librespot/releases)
- [`chafa`](https://hpjansson.org/chafa/) for album art (optional)
  - Arch: `pacman -S chafa`
  - macOS: `brew install chafa`
  - Debian/Ubuntu: `apt install chafa`

**Install and run:**

```bash
git clone https://github.com/Jacob76134/rootnote.git
cd rootnote
pip install -e .
rootnote
```

Or with `uv`:

```bash
git clone https://github.com/Jacob76134/rootnote.git
cd rootnote
uv sync
rootnote
```

---

### Windows

**Prerequisites:**

- Python 3.11+ from [python.org](https://www.python.org/downloads/) — check "Add to PATH" during install
- A Spotify **Premium** account
- `librespot` — download the latest Windows binary from [librespot releases](https://github.com/librespot-org/librespot/releases) and place it somewhere on your PATH (e.g. `C:\Windows\System32\`)
- Windows Terminal is recommended for the best rendering

**Install and run:**

```powershell
git clone https://github.com/Jacob76134/rootnote.git
cd rootnote
pip install -e .
rootnote
```

Or with `uv`:

```powershell
git clone https://github.com/Jacob76134/rootnote.git
cd rootnote
uv sync
rootnote
```

> **Note:** Album art (chafa) is not available on Windows. Everything else works the same.

> **After updating rootnote on Windows**, run `pip install -e . --force-reinstall --no-deps` to clear stale bytecode cache.

---

On first launch, a browser window opens for Spotify login. Once you authorize, your token is cached and you're never asked again.

> **Note:** librespot requires Spotify Premium. Without it, rootnote still works as a controller but needs another active Spotify device (phone, desktop app, or web player).

---

## Keybindings

| Key | Action |
|-----|--------|
| `space` | Play / pause |
| `n` | Next track |
| `p` | Previous track |
| `s` | Toggle shuffle |
| `r` | Cycle repeat |
| `+` / `-` | Volume up / down |
| `/` | Search |
| `tab` | Queue |
| `o` | Output device |
| `,` | Customize theme |
| `?` | Help |
| `q` | Quit |

---

## Configuration

Config is stored at `~/.config/spotify-tui/config.toml` (Linux/macOS) or `%APPDATA%\spotify-tui\config.toml` (Windows) and written automatically when you change themes. You can also edit it by hand:

```toml
[theme]
style = "modern"          # "modern" | "retro"
preset = "spotify"        # see preset lists above
show_album_art = true
show_visualizer = true
compact = false
border_style = "rounded"  # "rounded" | "square" | "none"
```

---

## Roadmap

- Last.fm scrobbling
- Lyrics display (via LRCLIB)
- Playlist management (create, edit, reorder)
- mpris2 integration for desktop media controls
- API retry logic and network loss handling
