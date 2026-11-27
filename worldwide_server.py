#!/usr/bin/env python3
"""Sentinel Frontier V3.3: one-instance worldwide lobby + static site server.

Run with `python worldwide_server.py` and visit http://localhost:8765.
Render uses the PORT environment variable. Real global access requires deployment.
Players have anonymous, server-assigned aliases. Public chat is quick-chat only.
No cloud coins, real-money currency, player credentials, or cross-server state.
"""
import asyncio
import json
import os
import secrets
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

from aiohttp import web, WSMsgType

BASE = Path(__file__).resolve().parent
MAX_PLAYERS = 8
MAX_ROOMS = 80
MAX_CONNECTIONS = 200
RATE_PER_SECOND = 12
QUICK_CHAT = frozenset({
    'Hello pilots!', 'Ready to fly!', 'Nice flight!',
    'Good game!', 'Meet at the island!', 'Need backup!',
})


class Hub:
    def __init__(self):
        self.clients = {}   # websocket => dict(id, name, room, phase, position, map)
        self.rooms = {}     # id => dict(name, members=set(websockets))

    def summaries(self):
        return [
            {'id': room_id, 'name': room['name'], 'count': len(room['members']), 'max': MAX_PLAYERS}
            for room_id, room in sorted(self.rooms.items())
        ]

    async def send(self, socket, payload):
        if socket.closed:
            return
        try:
            await socket.send_json(payload)
        except (ConnectionResetError, RuntimeError):
            pass

    async def to_room(self, room_id, data, skip=None):
        room = self.rooms.get(room_id)
        if not room:
            return
        for socket in list(room['members']):
            if socket is not skip:
                await self.send(socket, data)

    async def list_all(self):
        payload = {'type': 'rooms', 'rooms': self.summaries()}
        for socket in list(self.clients):
            await self.send(socket, payload)

    async def leave(self, socket):
        st = self.clients.get(socket)
        if not st or not st['room']:
            return
        rid = st['room']
        st['room'] = None
        if rid in self.rooms:
            room = self.rooms[rid]
            room['members'].discard(socket)
            await self.to_room(rid, {'type': 'left', 'id': st['id']})
            if not room['members']:
                self.rooms.pop(rid, None)
        await self.list_all()

    async def join(self, socket, rid):
        st = self.clients[socket]
        room = self.rooms.get(rid)
        if room is None:
            await self.send(socket, {'type': 'error', 'message': 'That lobby has closed. Refresh the room list.'})
            return
        if len(room['members']) >= MAX_PLAYERS and socket not in room['members']:
            await self.send(socket, {'type': 'error', 'message': 'That lobby is full.'})
            return
        if st['room'] == rid:
            return
        await self.leave(socket)
        st.update(room=rid, phase='ready', position=[0, 0, 0], map=0)
        room['members'].add(socket)
        await self.send(socket, {'type': 'joined', 'room': rid,
                                 'roomName': room['name'], 'playerId': st['id']})
        other_players = [
            {'id': self.clients[ws]['id'], 'name': self.clients[ws]['name'],
             'phase': self.clients[ws]['phase'],
             'position': self.clients[ws]['position'], 'map': self.clients[ws]['map']}
            for ws in room['members'] if ws is not socket
        ]
        await self.send(socket, {'type': 'players', 'players': other_players})
        await self.to_room(rid, {'type': 'pilot', 'id': st['id'],
                                  'name': st['name'], 'position': st['position'],
                                  'phase': 'ready', 'map': 0}, skip=socket)
        await self.list_all()

    async def receive(self, socket, msg):
        kind = msg.get('type')
        st = self.clients[socket]
        if kind == 'list':
            await self.send(socket, {'type': 'rooms', 'rooms': self.summaries()})
        elif kind == 'create':
            if len(self.rooms) >= MAX_ROOMS:
                await self.send(socket, {'type': 'error', 'message': 'The room limit is reached.'})
                return
            if st['room'] is not None:
                await self.send(socket, {'type': 'error', 'message': 'You are already in a room.'})
                return
            code = secrets.token_hex(3).upper()
            self.rooms[code] = {'name': f'Moon Station {code}', 'members': set()}
            await self.join(socket, code)
        elif kind == 'join':
            code = msg.get('room')
            if isinstance(code, str) and len(code) <= 12:
                await self.join(socket, code)
        elif kind == 'chat':
            if st['room'] is None:
                return
            text = msg.get('text')
            if isinstance(text, str) and text in QUICK_CHAT:
                await self.to_room(st['room'], {'type': 'chat', 'id': st['id'],
                                   'name': st['name'], 'text': text}, skip=socket)
            else:
                await self.send(socket, {'type': 'error', 'message': 'Use the quick-chat buttons.'})
        elif kind == 'pilot':
            if st['room'] is None:
                return
            pos = msg.get('position')
            if not (isinstance(pos, list) and len(pos) == 3 and
                    all(type(v) in (float, int) and abs(v) <= 100000 for v in pos)):
                return
            phase = msg.get('phase')
            phases = {'ready', 'loading', 'loaded', 'launch', 'flight', 'hunt', 'burst', 'results'}
            phase = phase if isinstance(phase, str) and phase in phases else 'ready'
            map_value = msg.get('map')
            map_id = map_value if type(map_value) is int and 0 <= map_value <= 7 else 0
            st.update(position=[round(float(v), 1) for v in pos], phase=phase, map=map_id)
            await self.to_room(st['room'], {'type': 'pilot', 'id': st['id'],
                              'name': st['name'], 'position': st['position'],
                              'phase': phase, 'map': map_id}, skip=socket)


hub = Hub()


def headers(res):
    res.headers['X-Content-Type-Options'] = 'nosniff'
    res.headers['Referrer-Policy'] = 'no-referrer'
    return res


async def home(request):
    return headers(web.FileResponse(BASE / 'index.html'))


async def manifest(request):
    return headers(web.FileResponse(BASE / 'manifest.webmanifest', headers={'Content-Type': 'application/manifest+json'}))


async def sw(request):
    return headers(web.FileResponse(BASE / 'service-worker.js', headers={'Service-Worker-Allowed': '/'}))


async def icon(request):
    size = request.match_info['size']
    if size not in ('192', '512'):
        raise web.HTTPNotFound()
    return headers(web.FileResponse(BASE / 'icons' / f'icon-{size}.png'))


async def health(request):
    return headers(web.json_response({'ok': True, 'service': 'Sentinel Frontier worldwide rooms',
                                      'rooms': len(hub.rooms), 'connectedPilots': len(hub.clients),
                                      'quickChatOnly': True, 'cloudSaves': False}))


async def rooms_api(request):
    return headers(web.json_response({'rooms': hub.summaries()}))


async def websocket(request):
    # Reject cross-site WebSocket pages. Users should open the game on this host,
    # not on untrusted third-party websites.
    origin = request.headers.get('Origin')
    if origin:
        host = urlparse(origin).netloc.lower()
        if not host or host != request.host.lower():
            raise web.HTTPForbidden(text='Please open the game on its official host.')
    if len(hub.clients) >= MAX_CONNECTIONS:
        raise web.HTTPServiceUnavailable(text='Server is busy, please retry later.')

    ws = web.WebSocketResponse(heartbeat=25, max_msg_size=1500, compress=False)
    await ws.prepare(request)
    pid = secrets.token_hex(3).upper()
    hub.clients[ws] = {'id': pid, 'name': f'Pilot-{pid}', 'room': None,
                       'phase': 'ready', 'position': [0, 0, 0], 'map': 0}
    await hub.send(ws, {'type': 'rooms', 'rooms': hub.summaries()})
    start = asyncio.get_running_loop().time()
    count = 0
    try:
        async for message in ws:
            if message.type != WSMsgType.TEXT:
                if message.type in (WSMsgType.ERROR, WSMsgType.CLOSED):
                    break
                continue
            now = asyncio.get_running_loop().time()
            if now - start >= 1:
                start, count = now, 0
            count += 1
            if count > RATE_PER_SECOND or len(message.data) > 1500:
                continue
            try:
                payload = json.loads(message.data)
                if not isinstance(payload, dict):
                    continue
            except (json.JSONDecodeError, ValueError):
                continue
            await hub.receive(ws, payload)
    finally:
        await hub.leave(ws)
        hub.clients.pop(ws, None)
    return ws


async def noindex(request):
    return web.Response(text='User-agent: *\nDisallow: /\n', content_type='text/plain')


AUDIO_TRACKS = frozenset(('orbit', 'signal', 'ignition', 'ascension', 'velocity', 'skyline', 'evolution', 'phoenix', 'horizon'))

async def audio_asset(request):
    name = request.match_info['filename']
    allowed = {f'{track}-v2.{ext}' for track in AUDIO_TRACKS for ext in ('mp3', 'wav')}
    if name not in allowed:
        raise web.HTTPNotFound()
    root = (BASE / 'audio').resolve()
    path = (root / name).resolve()
    if path.parent != root or not path.is_file():
        raise web.HTTPNotFound()
    return headers(web.FileResponse(path))


def build_app():
    app = web.Application(client_max_size=2048)
    app.router.add_get('/', home)
    app.router.add_get('/index.html', home)
    app.router.add_get('/manifest.webmanifest', manifest)
    app.router.add_get('/service-worker.js', sw)
    app.router.add_get('/icons/icon-{size}.png', icon)
    app.router.add_get('/api/health', health)
    app.router.add_get('/api/rooms', rooms_api)
    app.router.add_get('/ws', websocket)
    app.router.add_get('/audio/{filename}', audio_asset)
    app.router.add_get('/assets/audio/{filename}', audio_asset)
    app.router.add_get('/robots.txt', noindex)
    return app


if __name__ == '__main__':
    port = int(os.environ.get('PORT', os.environ.get('SENTINEL_PORT', '8765')))
    print(f'Sentinel Frontier world server: http://0.0.0.0:{port} (rooms in memory, no public text chat)')
    web.run_app(build_app(), host='0.0.0.0', port=port, access_log=None)
