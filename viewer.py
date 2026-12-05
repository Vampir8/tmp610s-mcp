"""Local web and OBS viewer for the TMP-610S."""
import argparse
import asyncio
import logging
import math
import os
import time
from collections import deque
from contextlib import asynccontextmanager, suppress
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route
from tmp610s.client import TMP610SClient

ASSETS = Path(__file__).with_name("viewer")
STALE_AFTER = 4
HISTORY_SECONDS = 60
log = logging.getLogger("uvicorn.error")


class Display:
    def __init__(self):
        self.status = "connecting"
        self.latest = None
        self.history = deque(maxlen=600)
        self.received = 0

    def add(self, measurement):
        now = time.time()
        series = (measurement["function"], measurement["unit"])
        if self.latest:
            previous = (self.latest["function"], self.latest["unit"])
            if series != previous or now - self.received > STALE_AFTER:
                self.history.clear()
        value = measurement["value"]
        if value is not None and not math.isfinite(value):
            value = None
        self.history.append([now, value])
        self.latest = {**measurement, "value": value}
        self.received = now

    def snapshot(self):
        now = time.time()
        status = self.status
        if status == "live" and now - self.received > STALE_AFTER:
            status = "waiting"
        return {
            "status": status, "reading": self.latest, "now": now,
            "history": [point for point in self.history if point[0] >= now - HISTORY_SECONDS],
        }


async def meter_feed(display, address):
    while True:
        display.status = "connecting"
        meter = TMP610SClient(address=address)

        def receive(measurement):
            display.add(measurement.to_dict())
            display.status = "live"

        meter.on_measurement(receive)
        try:
            async with asyncio.timeout(35):
                await meter.connect()
            if display.status != "live":
                display.status = "waiting"
            # The pinned driver exposes link state through its Bleak client.
            while meter._bleak is not None and meter._bleak.is_connected:
                if (await meter.status()).hold:
                    display.status = "hold"
                elif display.status == "hold":
                    display.status = "waiting"
                await asyncio.sleep(0.5)
            display.status = "disconnected"
        except Exception as error:
            log.info("TMP-610S: %s", error or type(error).__name__)
            display.status = "disconnected"
        finally:
            meter.off_measurement(receive)
            with suppress(Exception):
                async with asyncio.timeout(5):
                    await meter.disconnect()
        await asyncio.sleep(2)


async def demo_feed(display):
    display.status = "demo"
    while True:
        value = 5 + 0.13 * math.sin(time.monotonic() / 3)
        display.add(dict(value=value, unit="V", display=f"{value:.4f} V",
                         function="DC voltage", range="auto", overload=False))
        await asyncio.sleep(0.35)


def make_app(demo, address):
    display = Display()

    @asynccontextmanager
    async def lifespan(app):
        task = asyncio.create_task(demo_feed(display) if demo else meter_feed(display, address))
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    async def page(request):
        return FileResponse(ASSETS / "index.html")

    async def css(request):
        return FileResponse(ASSETS / "viewer.css")

    async def js(request):
        return FileResponse(ASSETS / "viewer.js")

    async def state(request):
        return JSONResponse(display.snapshot(), headers={"Cache-Control": "no-store"})

    return Starlette(lifespan=lifespan, routes=[
        Route("/", page), Route("/obs", page), Route("/api/state", state),
        Route("/viewer.css", css), Route("/viewer.js", js),
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--demo", action="store_true", help="show simulated readings")
    parser.add_argument("--address", default=os.getenv("TMP610S_ADDRESS"))
    args = parser.parse_args()
    uvicorn.run(make_app(args.demo, args.address), host="127.0.0.1", port=args.port,
                access_log=False)
