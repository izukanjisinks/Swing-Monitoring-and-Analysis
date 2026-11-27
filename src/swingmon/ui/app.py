"""Streamlit dashboard: live accel, gyro, |ω|, and real-time swing detection.

Launch from the repo root:

    streamlit run src/swingmon/ui/app.py -- --address C0:85:47:32:54:36
    streamlit run src/swingmon/ui/app.py -- --address C0:85:47:32:54:36 --window 5
    streamlit run src/swingmon/ui/app.py -- --address C0:85:47:32:54:36 --onset 400

Arguments after `--` are passed to this script; Streamlit's own flags go before.
"""

from __future__ import annotations

import argparse
import sys
import time

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from swingmon.detect import DetectorConfig, DetectorState, SwingDetector, SwingEvent
from swingmon.ui.streamer import SampleStreamer

REFRESH_INTERVAL_S = 0.1
MAX_EVENTS_KEPT = 200


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--address", required=True, help="BLE MAC address of the SensorTile")
    p.add_argument("--window", type=float, default=10.0, help="Seconds of history to show")
    p.add_argument("--onset", type=float, default=300.0, help="Swing onset threshold (dps)")
    p.add_argument("--release", type=float, default=50.0, help="Swing release threshold (dps)")
    return p.parse_args(sys.argv[1:])


def _ensure_state(address: str, window_s: float, onset: float, release: float) -> None:
    if "streamer" not in st.session_state:
        streamer = SampleStreamer(address, buffer_seconds=window_s)
        streamer.start()
        st.session_state.streamer = streamer

    if "detector" not in st.session_state:
        st.session_state.detector = SwingDetector(
            DetectorConfig(onset_dps=onset, release_dps=release)
        )
        st.session_state.events: list[SwingEvent] = []
        st.session_state.last_fed_time: float = float("-inf")


def _drain_into_detector() -> None:
    """Feed any samples newer than last_fed_time into the detector."""
    streamer: SampleStreamer = st.session_state.streamer
    detector: SwingDetector = st.session_state.detector
    events: list[SwingEvent] = st.session_state.events
    last_fed: float = st.session_state.last_fed_time

    for sample in streamer.snapshot():
        if sample.host_time <= last_fed:
            continue
        last_fed = sample.host_time
        event = detector.feed(sample)
        if event is not None:
            events.append(event)
            if len(events) > MAX_EVENTS_KEPT:
                del events[: len(events) - MAX_EVENTS_KEPT]

    st.session_state.last_fed_time = last_fed


def _state_badge(state: DetectorState) -> str:
    colors = {
        DetectorState.IDLE: "#6b7280",      # grey
        DetectorState.ACTIVE: "#dc2626",    # red
        DetectorState.SETTLING: "#d97706",  # amber
    }
    c = colors[state]
    return (
        f"<span style='padding:2px 8px;border-radius:4px;"
        f"background:{c};color:white;font-weight:600;'>{state.value}</span>"
    )


def _line_figure(
    title: str,
    y_label: str,
    t: np.ndarray,
    series: dict[str, np.ndarray],
    threshold: float | None = None,
    threshold2: float | None = None,
    swing_bands: list[tuple[float, float]] | None = None,
) -> go.Figure:
    fig = go.Figure()

    if swing_bands:
        for x0, x1 in swing_bands:
            fig.add_vrect(
                x0=x0, x1=x1,
                fillcolor="#22c55e", opacity=0.18, line_width=0,
                layer="below",
            )

    for name, values in series.items():
        fig.add_trace(go.Scatter(x=t, y=values, mode="lines", name=name))

    if threshold is not None:
        fig.add_hline(y=threshold, line_dash="dash", line_color="#dc2626",
                      annotation_text=f"onset {threshold:g}", annotation_position="top right")
    if threshold2 is not None:
        fig.add_hline(y=threshold2, line_dash="dot", line_color="#d97706",
                      annotation_text=f"release {threshold2:g}", annotation_position="bottom right")

    fig.update_layout(
        title=title,
        xaxis_title="time (s, relative)",
        yaxis_title=y_label,
        height=280,
        margin=dict(l=40, r=20, t=40, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1.0),
    )
    return fig


def _swing_bands_in_window(
    events: list[SwingEvent], now_host: float, window_s: float
) -> list[tuple[float, float]]:
    bands: list[tuple[float, float]] = []
    for ev in events:
        x0 = ev.start_host_time - now_host
        x1 = ev.end_host_time - now_host
        if x1 < -window_s:
            continue  # outside the shown window
        bands.append((max(x0, -window_s), min(x1, 0.0)))
    return bands


def main() -> None:
    args = _parse_args()

    st.set_page_config(page_title="SensorTile live", layout="wide")
    st.markdown(
        "<style>[data-testid='stStatusWidget']{display:none;}</style>",
        unsafe_allow_html=True,
    )
    st.title("SensorTile — live motion")
    st.caption(
        f"Device {args.address} · window {args.window:g} s · "
        f"onset {args.onset:g} dps · release {args.release:g} dps"
    )

    _ensure_state(args.address, args.window, args.onset, args.release)
    streamer: SampleStreamer = st.session_state.streamer
    detector: SwingDetector = st.session_state.detector

    status_slot = st.empty()
    col_a, col_g = st.columns(2)
    accel_slot = col_a.empty()
    gyro_slot = col_g.empty()
    omega_slot = st.empty()
    recent_slot = st.empty()

    while True:
        _drain_into_detector()
        samples = streamer.snapshot()
        events: list[SwingEvent] = st.session_state.events

        status_slot.markdown(
            f"**Status:** `{streamer.status}`  ·  "
            f"**Buffered:** {len(samples)}  ·  "
            f"**Rate:** {streamer.rate_hz:.1f} Hz  ·  "
            f"**Detector:** {_state_badge(detector.state)}  ·  "
            f"**Swings detected:** {len(events)}",
            unsafe_allow_html=True,
        )

        if len(samples) >= 2:
            host_t = np.array([s.host_time for s in samples], dtype=float)
            now_host = host_t[-1]
            t = host_t - now_host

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

            bands = _swing_bands_in_window(events, now_host, args.window)

            accel_slot.plotly_chart(
                _line_figure(
                    "Accelerometer (mg)", "mg", t,
                    {"ax": ax, "ay": ay, "az": az},
                    swing_bands=bands,
                ),
                use_container_width=True,
            )
            gyro_slot.plotly_chart(
                _line_figure(
                    "Gyroscope (dps)", "dps", t,
                    {"gx": gx, "gy": gy, "gz": gz},
                    swing_bands=bands,
                ),
                use_container_width=True,
            )
            omega_slot.plotly_chart(
                _line_figure(
                    "Gyro magnitude |ω| (dps)", "dps", t,
                    {"|ω|": omega},
                    threshold=args.onset,
                    threshold2=args.release,
                    swing_bands=bands,
                ),
                use_container_width=True,
            )

            if events:
                last = events[-5:][::-1]
                rows = "\n".join(
                    f"| {i+1} | {ev.duration_s:.2f} s | {ev.peak_omega_dps:.0f} dps | "
                    f"{ev.sample_count} samples |"
                    for i, ev in enumerate(reversed(last))
                )
                recent_slot.markdown(
                    "**Recent swings (newest last):**\n\n"
                    "| # | duration | peak \\|ω\\| | samples |\n"
                    "|---|---|---|---|\n" + rows
                )

        time.sleep(REFRESH_INTERVAL_S)


main()
