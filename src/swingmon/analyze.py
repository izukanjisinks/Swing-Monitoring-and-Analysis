"""Per-swing metrics computed from a SwingEvent.

All times here are seconds from the swing's first sample, so they're meaningful
regardless of when the swing happened. Everything is derived from the captured
window — no BLE or state required.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from swingmon.ble.decode import MotionSample
from swingmon.detect import SwingEvent, omega_dps


def _accel_magnitude_mg(sample: MotionSample) -> float:
    ax, ay, az = sample.accel_mg
    return math.sqrt(ax * ax + ay * ay + az * az)


@dataclass(frozen=True, slots=True)
class SwingMetrics:
    sample_count: int
    total_duration_s: float          # first sample to last sample
    active_duration_s: float         # cumulative time with |ω| above release
    peak_omega_dps: float
    peak_omega_time_s: float         # offset from swing start
    peak_accel_mg: float             # magnitude of accel vector at impact
    peak_accel_time_s: float         # offset from swing start
    dominant_gyro_axis: str          # "x" / "y" / "z" by mean absolute value


def compute(event: SwingEvent, release_dps: float = 50.0) -> SwingMetrics:
    samples = event.samples
    assert samples, "SwingEvent must contain at least one sample"

    t0 = samples[0].host_time

    peak_omega = 0.0
    peak_omega_t = 0.0
    peak_accel = 0.0
    peak_accel_t = 0.0

    sum_abs = [0.0, 0.0, 0.0]
    active_time = 0.0
    prev_t: float | None = None
    prev_above = False

    for s in samples:
        t = s.host_time - t0

        om = omega_dps(s)
        if om > peak_omega:
            peak_omega, peak_omega_t = om, t

        am = _accel_magnitude_mg(s)
        if am > peak_accel:
            peak_accel, peak_accel_t = am, t

        for i, g in enumerate(s.gyro_dps):
            sum_abs[i] += abs(g)

        above = om >= release_dps
        if prev_t is not None and prev_above and above:
            active_time += s.host_time - prev_t
        prev_t = s.host_time
        prev_above = above

    axis = "xyz"[max(range(3), key=lambda i: sum_abs[i])]

    return SwingMetrics(
        sample_count=len(samples),
        total_duration_s=samples[-1].host_time - t0,
        active_duration_s=active_time,
        peak_omega_dps=peak_omega,
        peak_omega_time_s=peak_omega_t,
        peak_accel_mg=peak_accel,
        peak_accel_time_s=peak_accel_t,
        dominant_gyro_axis=axis,
    )
