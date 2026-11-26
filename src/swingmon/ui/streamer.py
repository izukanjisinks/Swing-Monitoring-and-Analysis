"""Background BLE streamer for the Streamlit dashboard.

Runs the Bleak client in a dedicated thread (with its own asyncio loop) so the
Streamlit script can rerun freely without disturbing the BLE connection.
Samples land in a bounded, thread-safe ring buffer the UI drains on each refresh.
"""

from __future__ import annotations

import asyncio
import threading
import time
from collections import deque
from typing import Deque

from bleak import BleakClient

from swingmon.ble.decode import PACKET_SIZE, MotionSample, TickUnwrapper, decode
from swingmon.config import MOTION_CHAR_UUID


class SampleStreamer:
    """Connect to the SensorTile in a background thread and buffer samples."""

    def __init__(
        self,
        address: str,
        buffer_seconds: float = 10.0,
        expected_rate_hz: float = 20.0,
    ) -> None:
        self.address = address
        maxlen = max(64, int(buffer_seconds * expected_rate_hz * 2))
        self._samples: Deque[MotionSample] = deque(maxlen=maxlen)
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._count = 0
        self._start_time: float | None = None
        self.status: str = "idle"

    @property
    def rate_hz(self) -> float:
        if self._start_time is None or self._count == 0:
            return 0.0
        elapsed = time.monotonic() - self._start_time
        return self._count / elapsed if elapsed > 0 else 0.0

    @property
    def total_samples(self) -> int:
        return self._count

    def snapshot(self) -> list[MotionSample]:
        with self._lock:
            return list(self._samples)

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._thread_main, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _thread_main(self) -> None:
        try:
            asyncio.run(self._ble_loop())
        except Exception as exc:
            self.status = f"error: {exc!r}"

    async def _ble_loop(self) -> None:
        self.status = f"connecting to {self.address}"
        unwrap = TickUnwrapper()

        def handler(_sender: object, data: bytearray) -> None:
            if len(data) != PACKET_SIZE:
                return
            now = time.monotonic()
            if self._start_time is None:
                self._start_time = now
            sample = decode(bytes(data), now)
            unwrap.update(sample.tick)
            with self._lock:
                self._samples.append(sample)
            self._count += 1

        async with BleakClient(self.address) as client:
            self.status = "connected"
            await client.start_notify(MOTION_CHAR_UUID, handler)
            try:
                while not self._stop.is_set():
                    await asyncio.sleep(0.2)
            finally:
                try:
                    await client.stop_notify(MOTION_CHAR_UUID)
                except Exception:
                    pass
        self.status = "disconnected"
