import asyncio
import os

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from tmp610s.client import TMP610SClient

server = FastMCP("FNIRSI TMP-610S")
meter_lock = asyncio.Lock()


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
async def read_measurement() -> dict:
    """Read a fresh TMP-610S measurement in its current mode and display unit."""
    async with meter_lock:
        meter = TMP610SClient(address=os.getenv("TMP610S_ADDRESS") or None)
        try:
            async with asyncio.timeout(45):
                await meter.connect()
                reading = await meter.measure(samples=1)
                status = await meter.status()
                return {
                    "value": reading.value,
                    "unit": reading.unit,
                    "display": reading.display,
                    "function": reading.function,
                    "range": reading.range,
                    "overload": reading.overload,
                    "relative": status.rel,
                    "timestamp": reading.timestamp,
                }
        except TimeoutError as error:
            raise RuntimeError("Timed out waiting for the TMP-610S.") from error
        finally:
            await meter.disconnect()


if __name__ == "__main__":
    server.run(transport="stdio")
