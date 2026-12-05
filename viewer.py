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
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route
from tmp610s.client import TMP610SClient, TMP610SError
from tmp610s.modes import FUNCTION_ALIASES, parse_range, range_label
from tmp610s.protocol import FUNCTION_NAMES
from bleak.exc import BleakError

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
        self.meter = None
        self.controls = {"hold": False, "rel": False, "function": "dcv", "range": "auto"}
        self.reference = None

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
            "controls": self.controls, "can_control": self.meter is not None or status == "demo",
            "reference": self.reference,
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
            display.meter = meter
            # The pinned driver exposes link state through its Bleak client.
            while meter._bleak is not None and meter._bleak.is_connected:
                state = (await meter.status()).to_dict()
                if display.controls["rel"] != state["rel"]:
                    display.history.clear()
                display.controls = {
                    "hold": state["hold"], "rel": state["rel"],
                    "function": state["function_alias"], "range": state["range"],
                }
                display.reference = state["rel_reference"] if state["rel"] else None
                if state["hold"]:
                    display.status = "hold"
                elif display.status == "hold":
                    display.status = "waiting"
                await asyncio.sleep(0.5)
            display.status = "disconnected"
        except Exception as error:
            log.info("TMP-610S: %s", error or type(error).__name__)
            display.status = "disconnected"
        finally:
            display.meter = None
            meter.off_measurement(receive)
            with suppress(Exception):
                async with asyncio.timeout(5):
                    await meter.disconnect()
        await asyncio.sleep(2)


DEMO_UNITS = dict(dcv="V", acv="V", acdcv="V", dca="A", aca="A", acdca="A", ohm="Ω",
                  ohm_online="Ω", cap="µF", diode="V", continuity="Ω", freq="Hz", temp="°C")


async def demo_feed(display):
    display.status = "demo"
    while True:
        if not display.controls["hold"] or display.latest is None:
            function = FUNCTION_ALIASES[display.controls["function"]]
            unit = DEMO_UNITS[display.controls["function"]]
            value = 5 + 0.13 * math.sin(time.monotonic() / 3)
            display.demo_absolute = value
            if display.controls["rel"] and display.reference:
                value -= display.reference["value"]
            display.add(dict(value=value, unit=unit, display=f"{value:.4f} {unit}",
                             function=FUNCTION_NAMES[int(function)], range=display.controls["range"],
                             function_alias=display.controls["function"], overload=False))
        await asyncio.sleep(0.35)


def make_app(demo, address):
    display = Display()
    command_lock = asyncio.Lock()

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

    async def locales(request):
        return FileResponse(ASSETS / "translations.js")

    async def state(request):
        return JSONResponse(display.snapshot(), headers={"Cache-Control": "no-store"})

    async def control(request):
        origin = request.headers.get("origin")
        expected = f"http://{request.headers.get('host')}"
        if origin != expected or request.headers.get("x-tmp610s-control") != "1":
            return JSONResponse({"error": "Wymagane polecenie z lokalnego panelu.", "code": "local_only"}, status_code=403)
        try:
            payload = await request.json()
            action = payload["action"]
            if action == "mode":
                function = payload["function"]
                if not isinstance(function, str) or function not in FUNCTION_ALIASES:
                    raise ValueError
                if not isinstance(payload["range"], str):
                    raise ValueError
                code = parse_range(payload["range"])
            elif action in {"hold", "rel"}:
                enabled = payload["enabled"]
                if type(enabled) is not bool:
                    raise ValueError
            else:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return JSONResponse({"error": "Nieprawidłowe polecenie.", "code": "invalid_command"}, status_code=400)

        async with command_lock:
            meter = display.meter
            if not demo and meter is None:
                return JSONResponse({"error": "Brak połączenia z miernikiem.", "code": "disconnected"}, status_code=503)
            try:
                if demo:
                    if action == "mode":
                        display.controls.update(function=function, range=range_label(code), rel=False)
                        display.reference = None
                        display.history.clear()
                        display.latest = None
                    else:
                        display.controls[action] = enabled
                        if action == "rel":
                            display.history.clear()
                            display.reference = None
                            if enabled and display.latest:
                                value = display.demo_absolute
                                display.reference = {"value": value, "display": f"{value:.4f} {display.latest['unit']}"}
                else:
                    async with asyncio.timeout(7):
                        if action == "mode":
                            await meter.set_mode(function, code)
                        elif action == "hold":
                            await meter.set_hold(enabled)
                        else:
                            await meter.set_rel(enabled)
            except (TMP610SError, BleakError, OSError, TimeoutError) as error:
                log.info("Control command failed: %s", error or type(error).__name__)
                return JSONResponse({"error": "Miernik nie potwierdził polecenia.", "code": "no_ack"}, status_code=503)
        return JSONResponse({"acknowledged": True})

    app = Starlette(lifespan=lifespan, routes=[
        Route("/", page), Route("/obs", page), Route("/api/state", state),
        Route("/viewer.css", css), Route("/viewer.js", js),
        Route("/translations.js", locales), Route("/api/control", control, methods=["POST"]),
    ])
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--demo", action="store_true", help="show simulated readings")
    parser.add_argument("--address", default=os.getenv("TMP610S_ADDRESS"))
    args = parser.parse_args()
    uvicorn.run(make_app(args.demo, args.address), host="127.0.0.1", port=args.port,
                access_log=False)
