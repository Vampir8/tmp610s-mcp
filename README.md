# FNIRSI TMP-610S MCP

A local MCP server for the FNIRSI TMP-610S multimeter over Bluetooth Low Energy (BLE). Read measurements, log CSV, check thresholds, and control the meter from an MCP client.

## Related repositories

- [TMP-610S Viewer](https://github.com/Vampir8/tmp610s-viewer) contains the separate web dashboard, OBS overlay, screenshot, and browser controls.
- [TMP-610S Arduino library](https://github.com/Vampir8/tmp610s-arduino) provides the BLE client for ESP32 projects.
- [fnirsi-remote](https://gitlab.com/geckopebble/fnirsi-remote) provides the Python BLE driver pinned in `requirements.txt`.

## Installation

You need Python 3.11 or later, Git, and a BLE adapter. Linux also requires BlueZ. Run the following commands from the repository directory.

**Windows (PowerShell)**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
codex mcp add tmp610s -- (Resolve-Path .venv/Scripts/python.exe).Path (Resolve-Path server.py).Path
```

**Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
codex mcp add tmp610s -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

For another MCP client, select stdio transport and provide the full path to the virtual environment's Python executable as the command and the full path to `server.py` as its argument. Set `TMP610S_ADDRESS` to select a specific meter when several are nearby.

## MCP tools

The server handles one meter operation at a time over stdio.

| Tool | What it does |
|---|---|
| `read_measurement()` | Reads a fresh measurement with unit, display text, function, range, REL state, overload flag, and timestamp. The value is `null` on overload (OL). |
| `get_status()` | Returns the last reading, mode, range, HOLD, REL, and the relative reference when available. |
| `record_measurements(duration_s)` | Saves one session to a new CSV. Returns the file path on the server, sample and overload counts, minimum, mean, and maximum. |
| `watch_threshold(duration_s, direction, threshold, unit)` | Waits for the first sample strictly `below` or `above` a threshold in V, A, Ω, or F. Converts metric prefixes automatically. |
| `set_mode(function, range_code="auto")` | Selects a measurement function and range. Use `auto`, `auto+`, or a supported manual index from `0` to `6` as a string. |
| `set_hold(enabled)` | Freezes or releases the reading. HOLD can pause fresh measurements. |
| `set_relative(enabled)` | Sets the current reading as the reference or switches off relative measurement. |

Try asking your MCP client to “Record voltage for 60 seconds and give me the CSV and average” or “Watch for voltage below 4.8 V for two minutes.” For longer recordings or threshold checks, allow enough time in the client for both the BLE connection and the measurement window.

Supported function codes include `dcv`, `acv`, `acdcv`, `dca`, `aca`, `acdca`, `ohm`, `ohm_online`, `cap`, `diode`, `continuity`, `freq`, and `temp`. The frequency and temperature unit codes still need hardware verification. Commands return the meter's acknowledgement. Use `get_status()` to verify the resulting state.

Recording and threshold checks accept 1–3,600 seconds. CSV recordings default to the `recordings` directory beside `server.py`. Set `TMP610S_RECORD_DIR` to override it. The server groups statistics by function, base unit, and REL state and excludes overloads. BLE notifications may repeat a value, and a brief event between samples can be missed. Threshold checks report an error if no comparable sample arrives.

## Compatibility

| Model | Verification |
|---|---|
| FNIRSI TMP-610S | Tested on Windows with an ASUS USB-BT500. Verified MCP DC voltage readings, live browser readings, and HOLD on/off from the dashboard. Linux hardware testing is pending. |
| FNIRSI TMP-600 | FNIRSI lists Bluetooth in the same product family. Frame compatibility and readings with this driver still need a test on a TMP-600. |

The supported BLE features cover the multimeter. [BLE protocol notes and model verification steps](PROTOCOL.md)

## Product photos

![FNIRSI TMP-610S multimeter front view](https://www.fnirsi.com/cdn/shop/files/FNIRSI_TMP-610S_3-in-1_Digital_Multimeter_DSO_DDS_Generator_60_000_Counts_TRMS_Bluetooth_App_Sync_main.webp?v=1781784173&width=800)

![TMP-610S beside a phone displaying the manufacturer's app](https://www.fnirsi.com/cdn/shop/files/FNIRSI_TMP-610S_3-in-1_Digital_Multimeter_DSO_DDS_Generator_60_000_Counts_TRMS_Bluetooth_App_Sync_1.webp?v=1781784173&width=800)

Product photography is from the [FNIRSI product gallery](https://www.fnirsi.com/products/tmp-610s).
