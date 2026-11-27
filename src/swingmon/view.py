"""Offline viewer for a saved swing.

Loads a swing CSV, computes metrics, writes a side-by-side Plotly HTML chart
next to the CSV, and prints the metrics to stdout. Useful for the written
report and for reviewing false detections.

Usage (from the repo root):

    python -m swingmon.view data/swing_20261127_143052_123.csv
    python -m swingmon.view data/swing_20261127_143052_123.csv --open
"""

from __future__ import annotations

import argparse
import math
import webbrowser
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from swingmon.analyze import compute
from swingmon.ble.decode import MotionSample
from swingmon.detect import SwingEvent, omega_dps
from swingmon.storage import load_swing


def _accel_mag(s: MotionSample) -> float:
    ax, ay, az = s.accel_mg
    return math.sqrt(ax * ax + ay * ay + az * az)


def render(samples: list[MotionSample], output: Path, title: str) -> None:
    t0 = samples[0].host_time
    t = [s.host_time - t0 for s in samples]

    ax = [s.accel_mg[0] for s in samples]
    ay = [s.accel_mg[1] for s in samples]
    az = [s.accel_mg[2] for s in samples]
    gx = [s.gyro_dps[0] for s in samples]
    gy = [s.gyro_dps[1] for s in samples]
    gz = [s.gyro_dps[2] for s in samples]
    om = [omega_dps(s) for s in samples]
    am = [_accel_mag(s) for s in samples]

    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06,
        subplot_titles=("Accelerometer (mg)", "Gyroscope (dps)",
                        "|ω| (dps) and |a| (mg)"),
    )
    fig.add_trace(go.Scatter(x=t, y=ax, name="ax", mode="lines"), 1, 1)
    fig.add_trace(go.Scatter(x=t, y=ay, name="ay", mode="lines"), 1, 1)
    fig.add_trace(go.Scatter(x=t, y=az, name="az", mode="lines"), 1, 1)

    fig.add_trace(go.Scatter(x=t, y=gx, name="gx", mode="lines"), 2, 1)
    fig.add_trace(go.Scatter(x=t, y=gy, name="gy", mode="lines"), 2, 1)
    fig.add_trace(go.Scatter(x=t, y=gz, name="gz", mode="lines"), 2, 1)

    fig.add_trace(go.Scatter(x=t, y=om, name="|ω|", mode="lines"), 3, 1)
    fig.add_trace(
        go.Scatter(x=t, y=am, name="|a|", mode="lines", yaxis="y4"),
        3, 1,
    )

    peak_om_idx = max(range(len(om)), key=lambda i: om[i])
    peak_am_idx = max(range(len(am)), key=lambda i: am[i])
    fig.add_vline(x=t[peak_om_idx], line_dash="dash", line_color="#dc2626",
                  annotation_text="peak |ω|", annotation_position="top")
    fig.add_vline(x=t[peak_am_idx], line_dash="dot", line_color="#2563eb",
                  annotation_text="peak |a|", annotation_position="bottom")

    fig.update_layout(
        title=title, height=720, showlegend=True,
        xaxis3_title="time from swing start (s)",
    )
    fig.write_html(str(output), include_plotlyjs="cdn")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="View a saved swing offline.")
    p.add_argument("csv", type=Path, help="Path to a swing CSV")
    p.add_argument("--open", action="store_true", help="Open the generated HTML in a browser")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if not args.csv.exists():
        raise SystemExit(f"No such file: {args.csv}")

    samples = load_swing(args.csv)
    if not samples:
        raise SystemExit(f"{args.csv} contains no samples")

    event = SwingEvent(
        start_host_time=samples[0].host_time,
        end_host_time=samples[-1].host_time,
        peak_omega_dps=max(omega_dps(s) for s in samples),
        samples=samples,
    )
    m = compute(event)

    print(f"Swing: {args.csv.name}")
    print(f"  samples          : {m.sample_count}")
    print(f"  total duration   : {m.total_duration_s:.3f} s")
    print(f"  active duration  : {m.active_duration_s:.3f} s")
    print(f"  peak |ω|         : {m.peak_omega_dps:.1f} dps  at t={m.peak_omega_time_s:.3f} s")
    print(f"  peak |a|         : {m.peak_accel_mg:.1f} mg   at t={m.peak_accel_time_s:.3f} s")
    print(f"  dominant axis    : {m.dominant_gyro_axis}")

    html_path = args.csv.with_suffix(".html")
    render(samples, html_path, title=args.csv.stem)
    print(f"\nWrote chart: {html_path}")

    if args.open:
        webbrowser.open(html_path.resolve().as_uri())


if __name__ == "__main__":
    main()
