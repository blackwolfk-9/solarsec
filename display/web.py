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


def to_json(sample: Sample, demo=False):
    # Turn the sample into JSON and add the computed state ("live" etc.),
    # because asdict() only copies the fields, not the property.
    data = asdict(sample)
    data["state"] = sample.state
    # demo is not part of Sample: it says where the values come from
    # (expo mode), not what the solar system is doing.
    data["demo"] = demo
    return json.dumps(data)


async def broadcast(app, sample: Sample):
    text = to_json(sample, app["demo"])
    # Send to every connected browser.
    for ws in set(app["clients"]):
        await ws.send_str(text)


async def start(host="127.0.0.1", port=8080, demo=False):
    # Build the app, register routes, start listening.
    app = web.Application()
    app["clients"] = set()
    # True in expo mode, so the page can say that the values are made up.
    app["demo"] = demo
    app.add_routes([web.get("/", index), web.get("/ws", websocket)])
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, host, port).start()
    return app, runner