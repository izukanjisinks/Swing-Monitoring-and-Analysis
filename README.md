# Sports Swing Monitoring

Master's YP1 project — sensor-based golf swing monitoring using an ST SensorTile over BLE,
with a Python host application for capture, swing detection, and analysis.

See [docs/roadmap.md](docs/roadmap.md) for the full plan and [docs/phase1_findings.md](docs/phase1_findings.md) for recorded device details.

## Setup (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

The editable install (`-e .`) makes the `swingmon` package importable from anywhere
inside the virtualenv, without needing to set `PYTHONPATH`.

## Phase 1 — BLE discovery

Scan for nearby BLE devices and identify the SensorTile:

```powershell
python -m swingmon.scan
```

Then inspect its services and characteristics (replace the address with the one found above):

```powershell
python -m swingmon.inspect --address AA:BB:CC:DD:EE:FF
```

Record what you find in [docs/phase1_findings.md](docs/phase1_findings.md).

## Phase 2 — Live motion stream

Subscribe to the accel + gyro + mag characteristic and print decoded samples
(move or rotate the SensorTile and watch the numbers change):

```powershell
python -m swingmon.stream --address C0:85:47:32:54:36
python -m swingmon.stream --address C0:85:47:32:54:36 --duration 10
```

Press Ctrl+C to stop. Units: accel in mg, gyro in dps, mag in mGauss.

## Phase 3 — Live dashboard

A Streamlit page with Plotly charts for accel X/Y/Z, gyro X/Y/Z, and the gyro
magnitude `|ω| = sqrt(wx² + wy² + wz²)` with a reference threshold line (preview
for the Phase 4 swing detector):

```powershell
streamlit run src/swingmon/ui/app.py -- --address C0:85:47:32:54:36
streamlit run src/swingmon/ui/app.py -- --address C0:85:47:32:54:36 --window 5
```

Everything after `--` is forwarded to the script. Streamlit opens
`http://localhost:8501` in your browser; shake and rotate the SensorTile to see
the charts respond.
