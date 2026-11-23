"""CLI entry: connect to a BLE device and list its services and characteristics.

Run from the repo root:

    python -m swingmon.inspect --address AA:BB:CC:DD:EE:FF
"""

from __future__ import annotations

import argparse
import asyncio

from swingmon.ble.inspect import inspect


async def _main(address: str) -> None:
    print(f"Connecting to {address}...\n")
    services = await inspect(address)
    print(f"Connected. Found {len(services)} service(s):\n")
    for s in services:
        desc = f" ({s.description})" if s.description else ""
        print(f"Service: {s.uuid}{desc}")
        for c in s.characteristics:
            cdesc = f" — {c.description}" if c.description else ""
            props = ", ".join(c.properties) if c.properties else "none"
            print(f"  Characteristic: {c.uuid}{cdesc}")
            print(f"    Properties: {props}")
        print()


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Inspect BLE services of a given device.")
    p.add_argument("--address", required=True, help="BLE MAC address of the device")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    asyncio.run(_main(args.address))
