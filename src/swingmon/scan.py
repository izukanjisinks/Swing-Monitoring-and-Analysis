"""CLI entry: scan for BLE devices and flag likely SensorTiles.

Run from the repo root:

    python -m swingmon.scan
"""

from __future__ import annotations

import asyncio

from swingmon.ble.scan import discover
from swingmon.config import SCAN_TIMEOUT_SECONDS


async def _main() -> None:
    print(f"Scanning for BLE devices ({SCAN_TIMEOUT_SECONDS:.0f}s)...\n")
    devices = await discover()

    if not devices:
        print("No devices found. Check that the SensorTile is powered on and advertising.")
        return

    devices.sort(key=lambda d: (not d.looks_like_sensortile, -(d.rssi or -999)))
    for d in devices:
        marker = "  [likely SensorTile]" if d.looks_like_sensortile else ""
        rssi = f"{d.rssi} dBm" if d.rssi is not None else "n/a"
        print(f"Name:    {d.name or 'Unknown'}{marker}")
        print(f"Address: {d.address}")
        print(f"RSSI:    {rssi}")
        print("-" * 40)


if __name__ == "__main__":
    asyncio.run(_main())
