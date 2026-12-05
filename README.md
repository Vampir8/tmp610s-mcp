# FNIRSI TMP-610S MCP

A local MCP server and web dashboard for the FNIRSI TMP-610S multimeter over Bluetooth Low Energy (BLE). Read measurements from an MCP client, control the meter in your browser, or show live readings in OBS.

![TMP-610S web dashboard in demo mode with a voltage reading, controls, and a live chart](docs/dashboard.jpg)

*Dashboard screenshot with simulated readings.*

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

## Web dashboard and OBS overlay

After installing the dependencies, run the viewer in a separate terminal.

```powershell
.\.venv\Scripts\python.exe viewer.py
```

On Linux, run `.venv/bin/python viewer.py`. Add `--demo` to try the controls with simulated readings, `--port 8766` to change the port, or `--address` to select a meter. The viewer listens on the local computer.

- **[Dashboard](http://127.0.0.1:8765/)** shows the current reading, a dial scaled to the last 60 seconds of readings, and a chart. Changing function or unit starts a new chart series.
- **[OBS overlay](http://127.0.0.1:8765/obs)** shows the reading on a transparent background. In OBS on the same computer, add a **Browser** source with this URL and start with **640 × 220 px**. To show the complete dashboard and chart, use the dashboard URL and **960 × 1050 px** as a starting point.
- **Meter controls** let you select a function and range, toggle HOLD, and set or clear relative measurement (REL). Click **Apply** to send a function or range change. Check the probe jacks and connections before changing the measurement function. Available manual ranges depend on the function.
- **Save and export** adds individual readings to a list in the current tab. **Download CSV** exports the list with UTC timestamps, modes, units, overload flags, and REL state. Download it before closing the tab.

The dashboard and OBS share one BLE connection. Disconnect the FNIRSI phone app and finish any MCP operation before starting the viewer. Stop the viewer with Ctrl+C to use the meter through MCP again. If the dashboard is waiting for data, switch the device to its multimeter screen and release HOLD.

### Dashboard languages

The dashboard defaults to English. Choose **English** or **Polski** in the header. The browser remembers the choice separately for each viewer address. For OBS, append `?lang=en` or `?lang=pl` to the overlay URL to set the language explicitly, for example <http://127.0.0.1:8765/obs?lang=pl>.

To add a language, add a catalog to [viewer/translations.js](viewer/translations.js) using a BCP 47 code such as `de`. Set `name` to the label the language uses for itself and follow the English catalog's keys. Leave placeholders such as `{index}`, `{value}`, and `{unit}` intact. The selector picks up new catalogs automatically and missing strings fall back to English. Mode aliases, BLE units, and CSV column names are shared across languages.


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

Product photography is from the [FNIRSI product gallery](https://www.fnirsi.com/products/tmp-610s). The BLE driver comes from [fnirsi-remote](https://gitlab.com/geckopebble/fnirsi-remote) and is pinned in `requirements.txt`.
