# Sentinel Frontier V4.1 — Suno V2 soundtrack installation

The game needs **actual audio files** in this `audio/` directory. Suno account clips, song page links, and soundtrack route configuration alone do not copy MP3s into the website.

Required filenames (all lowercase, exactly as shown):

- `orbit-v2.mp3` — title, home, settings and mode selection
- `signal-v2.mp3` — worldwide waiting room
- `ignition-v2.mp3` — launch preparation
- `ascension-v2.mp3` — cinematic
- `velocity-v2.mp3` — exploration
- `skyline-v2.mp3` — city management
- `evolution-v2.mp3` — garage
- `phoenix-v2.mp3` — Rebirth
- `horizon-v2.mp3` — results

The server also accepts `.wav` files using identical basename; the V4.1 game tries MP3 first and WAV second. These are **your original Suno exports**, not placeholder tracks. Do not rename audio files to `.mp3` without converting the actual audio format.

## Checklist

1. Download/export the *chosen V2 take* for each of the nine tracks from the user's Suno library. Each song may have more than one take, so verify selection.
2. Save each file under `audio/` with the filename above (not `assets/audio/`). Do **not** just upload a ZIP; extract its MP3/WAV files into this directory.
3. Commit binary files in GitHub, merge the V4.1 branch after testing, and deploy the hosting branch.
4. Open the deployed game. V2 music defaults ON except where the player previously turned it off. Click/tap the game once to satisfy browser autoplay rules; listen for Orbit V2.
5. Navigate to lobby/garage/results to test other routes. The status label tells you when a file cannot play.
6. Verify `https://YOUR-GAME-DOMAIN/audio/orbit-v2.mp3` returns audio (not 404) and test the other eight URLs. The Python `web.FileResponse` handler supports browser streaming and range requests.

Missing files return HTTP 404 and will **not** magically stream from Suno. The original fallback synthesized score can continue while V2 files are unavailable. The V4.0 backup branch stays unchanged.
