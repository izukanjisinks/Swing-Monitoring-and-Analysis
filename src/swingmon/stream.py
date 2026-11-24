"""CLI entry: subscribe to the motion characteristic and print decoded samples.

Run from the repo root:

    python -m swingmon.stream --address C0:85:47:32:54:36
    python -m swingmon.stream --address C0:85:47:32:54:36 --duration 10
"""

from __future__ import annotations

import argparse
import asyncio
import time

from bleak import BleakClient

from swingmon.ble.decode import PACKET_SIZE, TickUnwrapper, decode
from swingmon.config import MOTION_CHAR_UUID

PRINT_INTERVAL_SECONDS = 0.1  # throttle console output to ~10 Hz


async def _run(address: str, duration: float | None) -> None:
    unwrap = TickUnwrapper()
    count = 0
    last_print = 0.0
    first_host_time: float | None = None

    def handler(_sender: object, data: bytearray) -> None:
        nonlocal count, last_print, first_host_time
        if len(data) != PACKET_SIZE:
            print(f"[warn] ignoring {len(data)}-byte packet (expected {PACKET_SIZE})")
            return

        now = time.monotonic()
        sample = decode(bytes(data), now)
        count += 1
        unwrap.update(sample.tick)

        if first_host_time is None:
            first_host_time = now

        if now - last_print >= PRINT_INTERVAL_SECONDS:
            elapsed = now - first_host_time
            rate = count / elapsed if elapsed > 0 else 0.0
            ax, ay, az = sample.accel_mg
            gx, gy, gz = sample.gyro_dps
            print(
                f"t={unwrap.total:6d}  "
                f"accel[mg]=({ax:+5d},{ay:+5d},{az:+5d})  "
                f"gyro[dps]=({gx:+7.1f},{gy:+7.1f},{gz:+7.1f})  "
                f"n={count}  rate={rate:4.1f} Hz"
            )
            last_print = now

    print(f"Connecting to {address}...")
    async with BleakClient(address) as client:
        print(f"Subscribing to motion characteristic {MOTION_CHAR_UUID}")
        print("Press Ctrl+C to stop.\n")
        await client.start_notify(MOTION_CHAR_UUID, handler)
        try:
            if duration is not None:
                await asyncio.sleep(duration)
            else:
                await asyncio.Event().wait()
        finally:
            try:
                await client.stop_notify(MOTION_CHAR_UUID)
            except Exception:
                pass

    elapsed = (time.monotonic() - first_host_time) if first_host_time else 0.0
    rate = count / elapsed if elapsed > 0 else 0.0
    print(f"\nStopped. {count} samples in {elapsed:.1f}s (avg {rate:.1f} Hz).")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Stream and decode live motion samples from the SensorTile."
    )
    p.add_argument("--address", required=True, help="BLE MAC address of the SensorTile")
    p.add_argument(
        "--duration",
        type=float,
        default=None,
        help="Seconds to stream (default: until Ctrl+C)",
    )
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    try:
        asyncio.run(_run(args.address, args.duration))
    except KeyboardInterrupt:
        pass
