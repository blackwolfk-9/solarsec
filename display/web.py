import json
from dataclasses import asdict
from pathlib import Path

from aiohttp import web

from display.model import Sample

# Path to index.html, which lives next to this file.
INDEX = Path(__file__).parent / "index.html"


async def index(request):
    # Route "GET /": send the HTML page.
    return web.FileResponse(INDEX)


async def websocket(request):
    # Route "GET /ws": a connection that stays open.
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    # Remember this browser so broadcast() can reach it.
    request.app["clients"].add(ws)
    try:
        # We never expect messages from the browser. This loop only
        # keeps the connection open until the browser leaves.
        async for _ in ws:
            pass
    finally:
        request.app["clients"].discard(ws)
    return ws


async def broadcast(app, sample: Sample):
    # Turn the sample into JSON and add the computed state ("live" etc.),
    # because asdict() only copies the fields, not the property.
    data = asdict(sample)
    data["state"] = sample.state
    text = json.dumps(data)
    # Send to every connected browser.
    for ws in set(app["clients"]):
        await ws.send_str(text)


async def start(host="127.0.0.1", port=8080):
    # Build the app, register routes, start listening.
    app = web.Application()
    app["clients"] = set()
    app.add_routes([web.get("/", index), web.get("/ws", websocket)])
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, host, port).start()
    return app, runner