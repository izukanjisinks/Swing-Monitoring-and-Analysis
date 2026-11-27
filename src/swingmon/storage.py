"""Persist detected swings to CSV, with an index of all saved swings.

Layout under the data/ directory:

    data/
      swing_20261127_143052_123.csv   # one file per detected swing
      swing_20261127_143058_441.csv
      ...
      index.csv                        # one row per saved swing (metrics summary)

Per-swing CSV columns:
    host_time, tick, ax_mg, ay_mg, az_mg, gx_dps, gy_dps, gz_dps,
    mx_mgauss, my_mgauss, mz_mgauss, omega_dps
"""

from __future__ import annotations

import csv
import math
from datetime import datetime
from pathlib import Path

from swingmon.analyze import SwingMetrics
from swingmon.ble.decode import MotionSample
from swingmon.detect import SwingEvent, omega_dps

SAMPLE_HEADER = [
    "host_time", "tick",
    "ax_mg", "ay_mg", "az_mg",
    "gx_dps", "gy_dps", "gz_dps",
    "mx_mgauss", "my_mgauss", "mz_mgauss",
    "omega_dps",
]

INDEX_HEADER = [
    "filename", "saved_at_iso",
    "sample_count", "total_duration_s", "active_duration_s",
    "peak_omega_dps", "peak_omega_time_s",
    "peak_accel_mg", "peak_accel_time_s",
    "dominant_gyro_axis",
]


def _timestamp_filename(now: datetime | None = None) -> str:
    now = now or datetime.now()
    return f"swing_{now.strftime('%Y%m%d_%H%M%S')}_{now.microsecond // 1000:03d}.csv"


def save_swing(event: SwingEvent, data_dir: Path) -> Path:
    """Write the full sample window to a timestamped CSV. Returns the file path."""
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / _timestamp_filename()

    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(SAMPLE_HEADER)
        for s in event.samples:
            ax, ay, az = s.accel_mg
            gx, gy, gz = s.gyro_dps
            mx, my, mz = s.mag_mgauss
            w.writerow([
                f"{s.host_time:.6f}", s.tick,
                ax, ay, az,
                f"{gx:.2f}", f"{gy:.2f}", f"{gz:.2f}",
                mx, my, mz,
                f"{omega_dps(s):.2f}",
            ])
    return path


def append_to_index(path: Path, metrics: SwingMetrics, data_dir: Path) -> None:
    """Append a one-line summary to data/index.csv, writing the header if new."""
    index_path = data_dir / "index.csv"
    is_new = not index_path.exists()
    with index_path.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if is_new:
            w.writerow(INDEX_HEADER)
        w.writerow([
            path.name,
            datetime.now().isoformat(timespec="milliseconds"),
            metrics.sample_count,
            f"{metrics.total_duration_s:.3f}",
            f"{metrics.active_duration_s:.3f}",
            f"{metrics.peak_omega_dps:.1f}",
            f"{metrics.peak_omega_time_s:.3f}",
            f"{metrics.peak_accel_mg:.1f}",
            f"{metrics.peak_accel_time_s:.3f}",
            metrics.dominant_gyro_axis,
        ])


def load_swing(path: Path) -> list[MotionSample]:
    """Read a swing CSV back into MotionSample objects."""
    samples: list[MotionSample] = []
    with path.open("r", newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            samples.append(MotionSample(
                tick=int(row["tick"]),
                host_time=float(row["host_time"]),
                accel_mg=(int(row["ax_mg"]), int(row["ay_mg"]), int(row["az_mg"])),
                gyro_dps=(float(row["gx_dps"]), float(row["gy_dps"]), float(row["gz_dps"])),
                mag_mgauss=(int(row["mx_mgauss"]), int(row["my_mgauss"]), int(row["mz_mgauss"])),
            ))
    return samples
