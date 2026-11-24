"""Decode BlueST v1 motion packets from FP-SNS-ALLMEMS1.

Packet layout for characteristic 00e00000-0001-11e1-ac36-0002a5d5c51b
(accel + gyro + mag combined), 20 bytes, little-endian:

    offset  size  field                 units
    0       2     timestamp (uint16)    firmware ticks, wraps at 65536
    2       6     accel X,Y,Z (int16)   mg
    8       6     gyro  X,Y,Z (int16)   dps * 10
    14      6     mag   X,Y,Z (int16)   mGauss
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

_PACKET_FORMAT = "<H9h"
PACKET_SIZE: int = struct.calcsize(_PACKET_FORMAT)  # 20


@dataclass(frozen=True, slots=True)
class MotionSample:
    tick: int                              # raw firmware timestamp, 0..65535
    host_time: float                       # time.monotonic() at reception
    accel_mg: tuple[int, int, int]         # milli-g
    gyro_dps: tuple[float, float, float]   # degrees per second
    mag_mgauss: tuple[int, int, int]       # milli-Gauss


def decode(payload: bytes, host_time: float) -> MotionSample:
    if len(payload) != PACKET_SIZE:
        raise ValueError(f"Expected {PACKET_SIZE}-byte payload, got {len(payload)}")
    ts, ax, ay, az, gx, gy, gz, mx, my, mz = struct.unpack(_PACKET_FORMAT, payload)
    return MotionSample(
        tick=ts,
        host_time=host_time,
        accel_mg=(ax, ay, az),
        gyro_dps=(gx / 10.0, gy / 10.0, gz / 10.0),
        mag_mgauss=(mx, my, mz),
    )


class TickUnwrapper:
    """Promote the 16-bit firmware tick counter to a monotonic 64-bit count.

    The firmware timestamp wraps every ~65 seconds. Feed every arriving tick
    through this and read `.total` for a counter that keeps growing.
    """

    def __init__(self) -> None:
        self._last_raw: int | None = None
        self._wraps: int = 0

    def update(self, raw_tick: int) -> int:
        if self._last_raw is not None and raw_tick < self._last_raw:
            self._wraps += 1
        self._last_raw = raw_tick
        return self._wraps * 65536 + raw_tick

    @property
    def total(self) -> int:
        if self._last_raw is None:
            return 0
        return self._wraps * 65536 + self._last_raw
