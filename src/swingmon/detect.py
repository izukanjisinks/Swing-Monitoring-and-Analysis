"""Stateful swing detector over a stream of MotionSamples.

Operates on gyro magnitude ``|ω| = sqrt(wx² + wy² + wz²)``. Four-state machine:

    IDLE       -> ACTIVE       when |ω| >= onset_dps
    ACTIVE     -> SETTLING     when |ω| <  release_dps
    SETTLING   -> ACTIVE       when |ω| >= onset_dps (motion resumed)
    SETTLING   -> IDLE + emit  after settle_samples quiet samples

A sliding pre-trigger buffer always holds the last N samples so emitted events
include the takeaway, not just the fast part. Pure Python, no BLE or UI deps —
easy to unit-test and to tune without replugging hardware.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Deque

from swingmon.ble.decode import MotionSample


class DetectorState(str, Enum):
    IDLE = "IDLE"
    ACTIVE = "ACTIVE"
    SETTLING = "SETTLING"


@dataclass(frozen=True)
class DetectorConfig:
    """Thresholds tuned for a ~20 Hz stream and vigorous hand motion.

    Golf swings reach 1000+ dps at peak, so the defaults are conservative —
    they'll fire on an energetic arm swing while ignoring setup fidgets.
    """
    onset_dps: float = 300.0
    release_dps: float = 50.0
    settle_samples: int = 10          # ~0.5 s at 20 Hz
    pre_trigger_samples: int = 10     # ~0.5 s of context before onset
    min_duration_samples: int = 4     # discard blips shorter than ~0.2 s
    max_duration_samples: int = 60    # safety ceiling, ~3.0 s


@dataclass(frozen=True)
class SwingEvent:
    start_host_time: float
    end_host_time: float
    peak_omega_dps: float
    samples: list[MotionSample] = field(default_factory=list)

    @property
    def duration_s(self) -> float:
        return self.end_host_time - self.start_host_time

    @property
    def sample_count(self) -> int:
        return len(self.samples)


def omega_dps(sample: MotionSample) -> float:
    gx, gy, gz = sample.gyro_dps
    return math.sqrt(gx * gx + gy * gy + gz * gz)


class SwingDetector:
    def __init__(self, config: DetectorConfig | None = None) -> None:
        self.config = config or DetectorConfig()
        self._state = DetectorState.IDLE
        self._pretrigger: Deque[MotionSample] = deque(
            maxlen=self.config.pre_trigger_samples
        )
        self._active: list[MotionSample] = []
        self._settle_count = 0

    @property
    def state(self) -> DetectorState:
        return self._state

    def feed(self, sample: MotionSample) -> SwingEvent | None:
        """Push one sample through the detector; return a SwingEvent when complete."""
        self._pretrigger.append(sample)
        omega = omega_dps(sample)

        if self._state is DetectorState.IDLE:
            if omega >= self.config.onset_dps:
                # pretrigger already includes this sample (appended above)
                self._active = list(self._pretrigger)
                self._state = DetectorState.ACTIVE
                self._settle_count = 0
            return None

        # ACTIVE or SETTLING — keep collecting
        self._active.append(sample)

        if len(self._active) >= self.config.max_duration_samples:
            return self._emit_and_reset()

        if self._state is DetectorState.ACTIVE:
            if omega < self.config.release_dps:
                self._state = DetectorState.SETTLING
                self._settle_count = 1
        else:  # SETTLING
            if omega >= self.config.onset_dps:
                self._state = DetectorState.ACTIVE
                self._settle_count = 0
            else:
                self._settle_count += 1
                if self._settle_count >= self.config.settle_samples:
                    return self._emit_and_reset()

        return None

    def _emit_and_reset(self) -> SwingEvent | None:
        captured = self._active
        self._active = []
        self._settle_count = 0
        self._state = DetectorState.IDLE

        if len(captured) < self.config.min_duration_samples:
            return None

        peak = max(omega_dps(s) for s in captured)
        return SwingEvent(
            start_host_time=captured[0].host_time,
            end_host_time=captured[-1].host_time,
            peak_omega_dps=peak,
            samples=captured,
        )
