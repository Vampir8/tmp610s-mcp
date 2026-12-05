# TMP-610S multimeter BLE protocol

This session flow was verified on a physical TMP-610S. The sample frame and measurement come from a BLE session on Windows. The remaining field definitions follow the [pinned driver source](https://gitlab.com/geckopebble/fnirsi-remote/-/blob/b4c26ab786aa70ac6d0fc6d1e97fb18665e2b6bf/tmp610s/protocol.py).

## Connection and first reading

1. Scan for the BLE name `TMP-610S`. The meter advertises service UUID `0xCCFE`.
2. Connect and subscribe to notifications on characteristic `0xFFE4` in service `0xFFCC`.
3. Send a GATT write with response to characteristic `0xFFE9` in service `0xFFE5`. The first request writes the six ASCII bytes `FNIRSI` to register `0x0011`.
4. The driver reads register groups `0015, 0016, 1006` and `1001, 1002, 1008, 1003`. The meter returns its mode and readings. A protocol response with flag `A0` requires an ACK with the same sequence number.
5. The meter pushes subsequent readings as register `0x1002`. Buffer the notification stream and split frames using the length field. One notification can contain multiple frames.

## Wire format

| Field | Size | Meaning |
|---|---|---|
| Sync | 2 bytes | `AA 55` |
| Address, flags, command | 1 byte each | Address `10`. Flags are `20` for host requests, `00` for host ACKs, `80` for meter transmissions, and `A0` for meter responses requiring ACKs. Commands are `01` for ACK, `02` for read/write, and `03` for data. |
| Sequence and payload length | 2 bytes each | Big-endian integers. An ACK echoes the sequence of the frame it acknowledges. |
| Payload | Variable | TLV records with a 2-byte big-endian register number, a 2-byte big-endian length, and the value. |
| CRC | 2 bytes | CRC-16/MODBUS from the address through the end of the payload, stored big-endian. The driver accounts for a meter ACK variant whose CRC covers zero-based bytes 2–11 only. |

The first frame from a successful session writes the handshake register with sequence 1.

```text
AA 55 10 20 02 00 01 00 0A 00 11 00 06 46 4E 49 52 53 49 46 4F
```

## Decoding a measurement

Example register record from the meter:

```text
10 02 00 0A | 01 01 07 00 | 3D BE F1 61 | 02 01
```

Register `1002` carries a 10-byte value. This example reports DC voltage (`01`) in AUTO range (`07`). Zero-based bytes 4–7 contain an IEEE 754 big-endian float32. Byte 8 gives the decimal places and byte 9 gives the unit. Here `02 01` means two decimal places and mV, so the display reads **0.09 mV**. The bit pattern `7F 7F FF FF` indicates overload (OL), for which MCP returns `value: null`.

The driver gets HOLD and REL state from the meter's responses. Zero-length requests for `1005` (HOLD) and `1007` (REL) can change those settings. [Upstream protocol observations](https://gitlab.com/geckopebble/fnirsi-remote/-/blob/b4c26ab786aa70ac6d0fc6d1e97fb18665e2b6bf/docs/PROTOCOL.md)

## Meter controls

| Register | Driver operation |
|---|---|
| `1004` | Writes the function code and range code. DC voltage in AUTO is `01 07`. |
| `1005` | HOLD. Write `01` to freeze the reading or `00` to release it. |
| `1007` | REL. Write `01` to set the reference or `00` to turn relative measurement off. |
| `1003` | Relative reference. Contains a big-endian float32, decimal places, and unit code. |

The host timestamps incoming samples and computes statistics and thresholds from notifications for register `1002`. [Driver implementation](https://gitlab.com/geckopebble/fnirsi-remote/-/blob/b4c26ab786aa70ac6d0fc6d1e97fb18665e2b6bf/tmp610s/client.py)

## Verifying another model

FNIRSI lists the TMP-600 and TMP-610S in the same Bluetooth-enabled family. Reading register `1002` from the TMP-600 with this driver still needs verification. Record the firmware version, check the GATT services and handshake, and compare at least two distinct MCP readings against the meter display, including the unit and decimal position. For a different advertised name, set `TMP610S_ADDRESS` to the meter's BLE address. [Manufacturer specifications](https://www.fnirsi.com/products/tmp-610s)
