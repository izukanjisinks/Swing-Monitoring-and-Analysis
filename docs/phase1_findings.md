# Phase 1 — Findings

## Host environment

- OS: Windows 11 Pro
- Shell: PowerShell
- Python: 3.1x (venv in `.venv/`)
- `bleak`: >= 0.22
- Bluetooth adapter: laptop's built-in BLE
- Date of test: 2026-11-23

## SensorTile device

- Advertised name: **`AM1V330`**
- BLE address: **`C0:85:47:32:54:36`**
- RSSI at ~1 m: around -77 dBm
- Identified firmware: **FP-SNS-ALLMEMS1** (ST's full-sensor demo, BlueST v1 protocol).
  The `AM1V` prefix is the ALLMEMS1 default advertising name; the trailing digits identify the build.
- Power source: battery cradle.

## BLE services (from `python -m swingmon.inspect`)

Three ST services besides the standard GAP/GATT ones:

- `00000000-0001-11e1-9ab4-0002a5d5c51b` — **Features service.** Each characteristic's leading 32 bits is a
  BlueST feature bitmap identifying what data it carries.
- `00000000-000e-11e1-9ab4-0002a5d5c51b` — Config / Debug (stdin/stdout, feature configuration).
- `00000000-000f-11e1-9ab4-0002a5d5c51b` — Console / secure command channel.

### Feature characteristics (service `...0001-...`)

| UUID prefix | Bits | Feature |
|---|---|---|
| `00140000` | 0x00100000 \| 0x00040000 | Pressure + Temperature |
| **`00e00000`** | **0x00800000 \| 0x00400000 \| 0x00200000** | **Accelerometer + Gyroscope + Magnetometer** |
| `00000400` | 0x00000400 | Accelerometer events |
| `04000000` | 0x04000000 | Microphone level (dB) |
| `00000100` | 0x00000100 | Sensor fusion (compact quaternion) |
| `00000040` | 0x00000040 | Activity recognition |
| `00000010` | 0x00000010 | Memory gesture |
| `00000008` | 0x00000008 | MEMS gesture |
| `00000002` | 0x00000002 | Sensor fusion (full quaternion) |
| `00001000` | 0x00001000 | SD logging |
| `08000000` | 0x08000000 | Audio (ADPCM) |
| `40000000` | 0x40000000 | Audio sync |

## Decision for Phase 2

- **Subscribe to:** `00e00000-0001-11e1-ac36-0002a5d5c51b` (notify only) — combined accel + gyro + mag.
- **Packet layout (BlueST v1, 20 bytes, little-endian):**

  | Offset | Size | Field | Units |
  |---|---|---|---|
  | 0  | 2 | timestamp (uint16) | firmware ticks (~1 ms), wraps every ~65 s |
  | 2  | 6 | accel X, Y, Z (int16 each) | mg (milli-g) |
  | 8  | 6 | gyro X, Y, Z (int16 each) | dps × 10 (divide by 10 for dps) |
  | 14 | 6 | mag X, Y, Z (int16 each) | mGauss |

- Decode with a single `struct.unpack("<H9h", payload)`.
- Attach `time.monotonic()` on arrival for host-side timing.
- Default notification rate on ALLMEMS1 is ~25 Hz; reconfigurable via the Config characteristic later.

## Blockers / anomalies

- First scan returned only distant unnamed devices — resolved by powering on the SensorTile
  cradle and re-running; it then appeared as `AM1V330` at -77 dBm.
- No pairing or bonding required; connection succeeded on the first attempt.
