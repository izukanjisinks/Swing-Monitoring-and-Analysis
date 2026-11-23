# Sports Swing Monitoring and Analysis — Development Roadmap

**Project:** Sensor-Based Golf Swing Monitoring and Analysis  
**Course:** Master's Year Project 1 (YP1)  
**Institution:** Faculty of Information Technology, Brno University of Technology  
**Supervisor:** David Mihola  
**Hardware selected:** ST SensorTile (working prototype); a second SensorTile is expected for later synchronization work.

## 1. Project objective

Build a host application (initially on a laptop) that communicates with the ST SensorTile, receives accelerometer and gyroscope measurements, detects potential sports swings, saves relevant movement windows rather than all continuous readings, and visualizes the results. Later, support two SensorTile units and synchronize their data through the host.

## 2. Proposed technology stack

| Component | Technology | Purpose |
| --- | --- | --- |
| Motion sensor | ST SensorTile | Measure acceleration and angular velocity |
| Communication | Bluetooth Low Energy (BLE) | Transfer sensor measurements to the host, subject to installed firmware |
| Host application | Python | Connect, timestamp, process and manage data |
| BLE library | Bleak | Discover devices, connect and subscribe to characteristics |
| Signal processing | NumPy and SciPy | Filtering, motion magnitude and swing detection |
| Visualization | Streamlit and Plotly | Live and recorded motion graphs |
| Initial storage | CSV files | Save detected swing windows for evaluation |
| Possible later extensions | Database, Vue frontend, Go backend | Optional; not needed for the first prototype |

**Important:** BLE characteristic UUIDs, data formats and available sampling rates depend on the firmware installed on the SensorTile. They must be verified on the actual device before implementing data decoding.

## 3. Development phases

### Phase 1 — Connect to SensorTile

- Set up the Python project and install `bleak`.
- Scan for nearby BLE devices.
- Identify the SensorTile by its advertised name/address.
- Connect and inspect available BLE services and characteristics.
- Confirm whether the current firmware exposes motion measurements.

**Exit criterion:** A repeatable successful connection and documented motion-data characteristics (or a documented firmware/configuration blocker).

### Phase 2 — Read motion measurements

- Subscribe to relevant notifications or use the supported sensor-data transport.
- Decode accelerometer X/Y/Z and gyroscope X/Y/Z.
- Attach host timestamps and identify units and sample rate.
- Validate readings by moving and rotating the sensor.

**Exit criterion:** Verified time-stamped motion samples on the host.

### Phase 3 — Display live graphs

- Show acceleration and angular velocity over time.
- Add connection status, device identity and basic measurement diagnostics.
- Use Streamlit and Plotly for an initial dashboard.

**Exit criterion:** Live graphs visibly respond to sensor movement.

### Phase 4 — Detect swings

- Compute motion intensity, initially from gyroscope magnitude:

  `omega = sqrt(wx^2 + wy^2 + wz^2)`

- Use a calibrated threshold to identify potential swing onset.
- End the event after motion settles; add a short pre-trigger buffer.
- Refine the detector with real recordings and avoid treating every movement as a swing.

**Exit criterion:** Candidate swing intervals are marked with plausible start/end times.

### Phase 5 — Save and analyze swings

- Store only detected event windows in separate CSV files.
- Compute selected parameters (e.g., duration and peak angular speed).
- Visualize individual events and assess false detections and limitations.

**Exit criterion:** Saved, reproducible swing recordings and basic analysis.

### Phase 6 — Support two sensors

- Connect two SensorTile devices to the host.
- Timestamp streams and align measurements while accounting for BLE transport delays.
- Test synchronization accuracy and document limitations.

**Dependency:** A second SensorTile, which the supervisor plans to request.

## 4. Phase 1 — Work outlined so far

### Status

**Planning and example scripts prepared in the discussion; not yet confirmed executed on the user's laptop.** We have not verified BLE discovery, connection, firmware, or characteristic UUIDs.

### 4.1 Project setup (proposed commands for Windows PowerShell)

```powershell
mkdir sports-swing-monitor
cd sports-swing-monitor
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install bleak
```

### 4.2 BLE device discovery — `scan.py`

```python
import asyncio
from bleak import BleakScanner

async def main():
    print("Scanning for Bluetooth devices...\n")
    devices = await BleakScanner.discover(timeout=10.0)
    for device in devices:
        print(f"Name: {device.name or 'Unknown'}")
        print(f"Address: {device.address}")
        print("-" * 40)

asyncio.run(main())
```

Run with:

```powershell
python scan.py
```

**Expected result:** A list of BLE devices. SensorTile might advertise as `BlueMS`, `SensorTile`, or another firmware-dependent name. Do not assume the name without checking.

### 4.3 Inspect BLE services — `inspect.py`

```python
import asyncio
from bleak import BleakClient

DEVICE_ADDRESS = "REPLACE_WITH_DEVICE_ADDRESS"

async def main():
    async with BleakClient(DEVICE_ADDRESS) as client:
        print("Connected:", client.is_connected)
        for service in client.services:
            print(f"\nService: {service.uuid}")
            for char in service.characteristics:
                print(
                    f"  Characteristic: {char.uuid}"
                    f" | Properties: {char.properties}"
                )

asyncio.run(main())
```

**Expected result:** Connection confirmation plus the device's BLE service and characteristic UUIDs. This is a discovery step, not yet a motion-data reader.

### 4.4 What has been established vs. what remains

| Item | Status |
| --- | --- |
| ST SensorTile hardware tested by student | Reported working |
| Laptop host and Python/Bleak selected | Proposed |
| Project setup commands prepared | Prepared, execution unconfirmed |
| BLE scanning script drafted | Prepared, execution unconfirmed |
| BLE service inspection script drafted | Prepared, execution unconfirmed |
| SensorTile discovered from laptop | Not yet verified |
| BLE connection established from laptop | Not yet verified |
| Motion characteristic and packet format identified | Not yet verified |
| Live motion stream decoded | Future Phase 2 |

### 4.5 Immediate next actions

1. Power on the battery-equipped SensorTile cradle and ensure it is advertising BLE (if its firmware supports BLE).
2. Run `scan.py` on the laptop and record the device name and address.
3. Insert the detected address into `inspect.py` and run it.
4. Record the service/characteristic UUIDs and properties.
5. Identify the installed firmware and consult its protocol documentation before implementing notifications and decoding.
6. If BLE discovery fails, verify power, advertising mode and firmware before changing the software architecture.

## 5. Project reporting notes

Include a hardware evaluation chapter comparing **ST SensorTile**, **Hexiwear**, and **SensiBLE 2.1**, including pros/cons and observed issues:

- **ST SensorTile:** Components reportedly function as expected.
- **Hexiwear:** Powers on but its display was observed malfunctioning.
- **SensiBLE 2.1:** Connected but reported 0% charge, `LowBattery`, and approximately 1.058 V; battery replacement or further diagnosis may be needed.

These observations motivate choosing SensorTile for initial development. Record test procedures and evidence, not just conclusions.

## 6. Definition of the first usable prototype

A laptop application connects to one SensorTile, shows verified real-time accelerometer and gyroscope measurements, identifies candidate swing windows, and saves them with timestamps to CSV for review. Two-sensor synchronization is a later extension.
