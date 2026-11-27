# 🌎 KIMI Sentinel Frontier V3.3 — Worldwide multiplayer package

This is a **deploy-ready project, not a live deployment**. A Render account (and its authorization) is required for public hosting. Do not claim that a public server is live until a real URL works.

## Publish worldwide on Render

1. Upload these project files to a new GitHub repository, keeping `index.html`, `worldwide_server.py`, `requirements.txt`, `render.yaml`, `manifest.webmanifest`, `service-worker.js`, and `icons/` at the repository root.
2. Open Render → **New → Blueprint** and connect that GitHub repository; the included `render.yaml` defines the Python Web Service. The included configuration uses the Free plan and Frankfurt hosting region; upgrade later if you need better uptime.
3. Once deployment is healthy, Render gives an HTTPS URL such as `https://YOUR-SERVICE.onrender.com` (illustrative placeholder, not a real URL).
4. Open that hosted URL in a browser, select **WORLDWIDE MULTIPLAYER**. The game auto-connects to `wss://YOUR-SERVICE.onrender.com/ws`, and you can **CREATE LOBBY** or join real rooms.
5. Share **the same actual HTTPS game URL** with people in other countries. No tunnelling, LAN IP, or server text field configuration is required on the hosted page.

### Run locally

```bash
python -m pip install -r requirements.txt
python worldwide_server.py
```

Open `http://localhost:8765` and click WORLDWIDE MULTIPLAYER. For Render, the `PORT` environment variable is set by the platform.

## What multiplayer does today

- Real live rooms (max 8 clients per room), room list updates, join/leave, server-generated anonymous pilot aliases, real-time ghost positions, and limited quick-chat phrases.
- Real internet access **after deployment**; users connect to the central hosting region via HTTPS/WSS. There is no guarantee of equal latency everywhere.
- **Not** shared combat, hit detection, city collaboration, cloud-saved progress, server-authoritative Coins, or a global persistent leaderboard. These are substantial future server features.
- No public free-text chat. The public service accepts only six safe quick-chat phrases. The solo NPC text chat still works offline.
- The server does not store personal data, chat history, Coins, cities or upgrades. Room state disappears after all players leave or if the service restarts.
- Your personal game progress remains saved in your browser. Export saves before switching between file:// and hosted origins (different localStorage namespaces).
- Game economy Coins are **virtual in-game Coins**, not real money.

## Hosting considerations

- Render Free Web Services spin down after ~15 minutes without incoming traffic. Waking up can take up to around a minute; reconnect after cold start. Free services have usage limits; see official Render pricing/docs.
- Room lists live in memory, so use **one service instance** for this prototype. Multi-instance scaling would need a central room broker such as Redis and proper distributed sessions.
- One worldwide-reachable server is not multi-region hosting. For low latency, regional servers and advanced matchmaking are needed later.
- Public lobby data is not cryptographically authenticated. Never accept client-reported flight status, Coins or achievements as authoritative for ranked multiplayer.
- Do not share private accounts or API keys in game chat or repository.

## Safety

Server accepts only predefined quick-chat phrases, does not retain messages, rate-limits connections and messages, and generates anonymous pilot names. No unmoderated public chat or personal profile is offered.
