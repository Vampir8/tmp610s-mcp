import asyncio
import csv
import math
import os
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from statistics import fmean
from tempfile import NamedTemporaryFile
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field, FiniteFloat
from tmp610s import protocol
from tmp610s.client import TMP610SClient
from tmp610s.modes import FUNCTION_ALIASES, parse_range

server = FastMCP("FNIRSI TMP-610S")
meter_lock = asyncio.Lock()
read_only = ToolAnnotations(readOnlyHint=True)
Duration = Annotated[int, Field(ge=1, le=3600)]


@asynccontextmanager
async def connection():
    async with meter_lock:
        meter = TMP610SClient(address=os.getenv("TMP610S_ADDRESS") or None)
        try:
            async with asyncio.timeout(45):
                await meter.connect()
            yield meter
        finally:
            await meter.disconnect()


@server.tool(annotations=read_only)
async def read_measurement() -> dict:
    """Read a fresh TMP-610S measurement in its current mode and display unit."""
    async with connection() as meter:
        reading = await meter.measure(samples=1)
        status = await meter.status()
        return {
            "value": reading.value, "unit": reading.unit, "display": reading.display,
            "function": reading.function, "range": reading.range, "overload": reading.overload,
            "relative": status.rel, "timestamp": reading.timestamp,
        }


@server.tool(annotations=read_only)
async def get_status() -> dict:
    """Read mode, range, HOLD, REL, relative reference and the latest cached reading."""
    async with connection() as meter:
        return (await meter.status()).to_dict()


@server.tool()
async def set_mode(function: str, range_code: str = "auto") -> dict:
    """Set measurement function and range. Use only with leads wired for the chosen mode.
    Functions: dcv, acv, acdcv, dca, aca, acdca, ohm, ohm_online, cap, diode, continuity, freq, temp.
    Ranges: auto, auto+, or manual index 0..6 depending on the function.
    """
    if function not in FUNCTION_ALIASES:
        raise ValueError(f"Unknown function. Choose from {', '.join(FUNCTION_ALIASES)}.")
    code = parse_range(range_code)
    async with connection() as meter:
        await meter.set_mode(function, code)
        return {"acknowledged": True, "requested_function": function, "requested_range": code}


@server.tool()
async def set_hold(enabled: bool) -> dict:
    """Freeze or release the reading on the physical meter."""
    async with connection() as meter:
        await meter.set_hold(enabled)
        return {"acknowledged": True, "requested_hold": enabled}


@server.tool()
async def set_relative(enabled: bool) -> dict:
    """Enable relative measurement against the current reading, or disable it."""
    async with connection() as meter:
        await meter.set_rel(enabled)
        return {"acknowledged": True, "requested_relative": enabled}


async def samples(meter, duration_s):
    if (await meter.status()).hold:
        raise ValueError("HOLD is active. Release it to receive fresh samples.")
    loop = asyncio.get_running_loop()
    queue = asyncio.Queue()
    deadline = loop.time() + duration_s

    def receive(measurement):
        flag = meter.registers.get(protocol.REG_REL)
        queue.put_nowait((datetime.now(timezone.utc).isoformat(), measurement,
                          bool(flag[0]) if flag else None))

    meter.on_measurement(receive)
    try:
        while loop.time() < deadline:
            try:
                yield_item = await asyncio.wait_for(queue.get(), min(10, deadline - loop.time()))
            except TimeoutError:
                if loop.time() < deadline:
                    raise RuntimeError("No measurement notifications for 10 seconds.")
                break
            yield yield_item
    finally:
        meter.off_measurement(receive)


@server.tool()
async def record_measurements(duration_s: Duration) -> dict:
    """Record all BLE measurement notifications to a local CSV and return grouped statistics."""
    directory = Path(os.getenv("TMP610S_RECORD_DIR") or Path(__file__).with_name("recordings"))
    directory.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    count = overloads = 0
    async with connection() as meter:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=directory,
                                prefix="tmp610s-", suffix=".partial", delete=False) as file:
            partial = Path(file.name)
            writer = csv.writer(file)
            writer.writerow(["received_utc", "function", "range_code", "active_range", "relative",
                             "value", "unit", "display", "overload"])
            try:
                async for stamp, m, relative in samples(meter, duration_s):
                    writer.writerow([stamp, m.function_name, m.mode[1], m.b3, relative,
                                     m.value, m.unit, m.display, m.overload])
                    count += 1
                    overloads += int(m.overload)
                    if m.value is not None and math.isfinite(m.value):
                        unit = m.base_unit or m.unit
                        value = m.si_value if m.base_unit else m.value
                        groups[m.function_name, unit, relative].append(value)
                if not count:
                    raise RuntimeError("No fresh measurements received.")
            except BaseException:
                file.close()
                partial.unlink(missing_ok=True)
                raise
        path = partial.with_suffix(".csv")
        partial.rename(path)
    stats = [{"function": fn, "unit": unit, "relative": rel, "count": len(values),
              "min": min(values), "mean": fmean(values), "max": max(values)}
             for (fn, unit, rel), values in groups.items()]
    return {"csv": str(path.resolve()), "count": count, "overloads": overloads, "statistics": stats}


@server.tool(annotations=read_only)
async def watch_threshold(duration_s: Duration, direction: Literal["below", "above"],
                          threshold: FiniteFloat, unit: str) -> dict:
    """Wait for the first fresh value strictly above/below a threshold in V, A, Ω or F.
    Returns immediately on match. Overloads are excluded.
    """
    if unit not in {"V", "A", "Ω", "F"}:
        raise ValueError("Use V, A, Ω or F.")
    valid = total = 0
    async with connection() as meter:
        async for stamp, m, relative in samples(meter, duration_s):
            total += 1
            if m.base_unit != unit:
                raise ValueError(f"Measurement unit {m.unit} is incompatible with {unit}.")
            value = m.si_value
            if value is None or not math.isfinite(value):
                continue
            valid += 1
            if (direction == "above" and value > threshold) or (direction == "below" and value < threshold):
                return {"matched": True, "value": value, "unit": unit, "timestamp": stamp,
                        "display": m.display, "function": m.function_name, "relative": relative,
                        "samples": total}
    if not valid:
        raise RuntimeError(f"No comparable values received ({total} notifications).")
    return {"matched": False, "samples": total, "comparable_samples": valid}


if __name__ == "__main__":
    server.run(transport="stdio")
