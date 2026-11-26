"""Streamlit dashboard: live accel, gyro and gyro-magnitude for the SensorTile.

Launch from the repo root:

    streamlit run src/swingmon/ui/app.py -- --address C0:85:47:32:54:36
    streamlit run src/swingmon/ui/app.py -- --address C0:85:47:32:54:36 --window 5

Arguments after `--` are passed to this script; Streamlit's own flags go before.
"""

from __future__ import annotations

import argparse
import math
import sys
import time

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from swingmon.ui.streamer import SampleStreamer

REFRESH_INTERVAL_S = 0.1          # ~10 Hz UI refresh
DEFAULT_OMEGA_THRESHOLD = 100.0   # dps — preview line for Phase 4 detector


def _parse_args() -> argparse.Namespace:
    # Streamlit puts script args after `--` into sys.argv.
    p = argparse.ArgumentParser()
    p.add_argument("--address", required=True, help="BLE MAC address of the SensorTile")
    p.add_argument("--window", type=float, default=10.0, help="Seconds of history to show")
    p.add_argument(
        "--omega-threshold",
        type=float,
        default=DEFAULT_OMEGA_THRESHOLD,
        help="Gyro-magnitude reference line (dps)",
    )
    return p.parse_args(sys.argv[1:])


def _ensure_streamer(address: str, window_s: float) -> SampleStreamer:
    if "streamer" not in st.session_state:
        streamer = SampleStreamer(address, buffer_seconds=window_s)
        streamer.start()
        st.session_state.streamer = streamer
    return st.session_state.streamer


def _line_figure(
    title: str,
    y_label: str,
    t: np.ndarray,
    series: dict[str, np.ndarray],
    y_range: tuple[float, float] | None = None,
    threshold: float | None = None,
) -> go.Figure:
    fig = go.Figure()
    for name, values in series.items():
        fig.add_trace(go.Scatter(x=t, y=values, mode="lines", name=name))
    if threshold is not None:
        fig.add_hline(y=threshold, line_dash="dash", line_color="red",
                      annotation_text=f"threshold {threshold:g}")
    fig.update_layout(
        title=title,
        xaxis_title="time (s, relative)",
        yaxis_title=y_label,
        height=280,
        margin=dict(l=40, r=20, t=40, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1.0),
    )
    if y_range is not None:
        fig.update_yaxes(range=list(y_range))
    return fig


def main() -> None:
    args = _parse_args()

    st.set_page_config(page_title="SensorTile live", layout="wide")
    st.markdown(
    "<style>[data-testid='stStatusWidget']{display:none;}</style>",
    unsafe_allow_html=True,
    )
    st.title("SensorTile — live motion")
    st.caption(f"Device {args.address} · window {args.window:g} s")

    streamer = _ensure_streamer(args.address, args.window)

    status_slot = st.empty()
    col_a, col_g = st.columns(2)
    accel_slot = col_a.empty()
    gyro_slot = col_g.empty()
    omega_slot = st.empty()

    while True:
        samples = streamer.snapshot()
        status_slot.markdown(
            f"**Status:** `{streamer.status}`  ·  "
            f"**Buffered:** {len(samples)}  ·  "
            f"**Total:** {streamer.total_samples}  ·  "
            f"**Rate:** {streamer.rate_hz:.1f} Hz"
        )

        if len(samples) >= 2:
            host_t = np.array([s.host_time for s in samples], dtype=float)
            t = host_t - host_t[-1]  # negative seconds up to 0

            # keep only the window of interest
            mask = t >= -args.window
            t = t[mask]
            kept = [s for s, keep in zip(samples, mask) if keep]

            ax = np.array([s.accel_mg[0] for s in kept], dtype=float)
            ay = np.array([s.accel_mg[1] for s in kept], dtype=float)
            az = np.array([s.accel_mg[2] for s in kept], dtype=float)

            gx = np.array([s.gyro_dps[0] for s in kept], dtype=float)
            gy = np.array([s.gyro_dps[1] for s in kept], dtype=float)
            gz = np.array([s.gyro_dps[2] for s in kept], dtype=float)
            omega = np.sqrt(gx * gx + gy * gy + gz * gz)

            accel_slot.plotly_chart(
                _line_figure(
                    "Accelerometer (mg)",
                    "mg",
                    t,
                    {"ax": ax, "ay": ay, "az": az},
                ),
                use_container_width=True,
            )
            gyro_slot.plotly_chart(
                _line_figure(
                    "Gyroscope (dps)",
                    "dps",
                    t,
                    {"gx": gx, "gy": gy, "gz": gz},
                ),
                use_container_width=True,
            )
            omega_slot.plotly_chart(
                _line_figure(
                    "Gyro magnitude |ω| (dps)",
                    "dps",
                    t,
                    {"|ω|": omega},
                    threshold=args.omega_threshold,
                ),
                use_container_width=True,
            )

        time.sleep(REFRESH_INTERVAL_S)


main()
