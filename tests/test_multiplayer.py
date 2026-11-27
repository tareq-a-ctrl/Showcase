import asyncio, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aiohttp import web, ClientSession
import worldwide_server as m

async def recv_type(ws, wanted, timeout=2):
    for _ in range(10):
        got = await asyncio.wait_for(ws.receive_json(), timeout)
        if got.get('type') == wanted:
            return got
    raise AssertionError(f'No {wanted} returned')

async def main():
    runner = web.AppRunner(m.build_app())
    await runner.setup()
    site = web.TCPSite(runner, '127.0.0.1', 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    root = f'http://127.0.0.1:{port}'
    headers={'Origin':root}
    async with ClientSession() as client:
        async with client.get(root) as resp:
            assert resp.status == 200
            txt = await resp.text()
            assert 'WORLDWIDE MULTIPLAYER' in txt and 'v33QuickChat' in txt
        async with client.get(root+'/api/health') as resp:
            h=await resp.json();assert h['ok'] and h['connectedPilots']==0
        async with client.get(root+'/service-worker.js') as resp:
            assert resp.status==200
        try:
            await client.ws_connect(root+'/ws',headers={'Origin':'https://evil.invalid'})
        except Exception as ex:
            assert getattr(ex,'status',None)==403
        else:
            raise AssertionError('Cross-site origin was not blocked')
        a=await client.ws_connect(root+'/ws',headers=headers)
        b=await client.ws_connect(root+'/ws',headers=headers)
        assert (await recv_type(a,'rooms'))['rooms']==[]
        assert (await recv_type(b,'rooms'))['rooms']==[]
        await a.send_json({'type':'create','name':'<script>alert(1)</script>'})
        created=await recv_type(a,'joined');rid=created['room']
        assert created['roomName'].startswith('Moon Station')
        assert (await recv_type(b,'rooms'))['rooms'][0]['count']==1
        await b.send_json({'type':'join','room':rid,'name':'Some Stranger'})
        joined=await recv_type(b,'joined');assert joined['room']==rid
        players=await recv_type(b,'players');assert len(players['players'])==1
        assert players['players'][0]['name'].startswith('Pilot-')
        await b.send_json({'type':'pilot','position':[5,45,-2],'map':3,'phase':'flight'})
        remote=None
        for _ in range(5):
            msg=await recv_type(a,'pilot')
            if msg.get('map')==3: remote=msg; break
        assert remote and remote['position']==[5,45,-2]
        await b.send_json({'type':'chat','text':'Hello pilots!'})
        chat=await recv_type(a,'chat');assert chat['text']=='Hello pilots!'
        await b.send_json({'type':'chat','text':'@user please visit unsafe site'})
        err=await recv_type(b,'error');assert 'quick-chat' in err['message']
        async with client.get(root+'/api/rooms') as resp:
            info=await resp.json();assert info['rooms'][0]['count']==2
        await b.close()
        left=await recv_type(a,'left');assert left['id']==joined['playerId']
        await a.close()
    await asyncio.sleep(.04)
    assert not m.hub.rooms and not m.hub.clients
    await runner.cleanup()
    print('PASSED: HTTP game, health, origins, two real WebSockets, create/join, rooms, positions, quick-chat-only, leave/cleanup')

asyncio.run(main())
