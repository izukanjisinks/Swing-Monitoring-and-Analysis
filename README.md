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
