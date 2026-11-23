# Phase 1 — Findings

Fill this in as you run `python -m swingmon.scan` and `python -m swingmon.inspect`.
Everything here is evidence that Phases 2+ build on, so record what was *observed*,
not what was expected.

## Host environment

- OS and version:
- Python version:
- `bleak` version:
- Bluetooth adapter / driver:
- Date of test:

## SensorTile device

- Advertised name:
- BLE address:
- RSSI at ~1 m:
- Installed firmware (name and version, if identifiable):
- Power source (battery cradle, USB, etc.):

## BLE services and characteristics

Paste the output of `python -m swingmon.inspect --address <addr>` here, or the
relevant subset. For each candidate motion characteristic, note:

- Service UUID:
- Characteristic UUID:
- Properties (notify / read / write / ...):
- Suspected payload (accelerometer, gyroscope, combined, other):
- Reference in firmware docs (link or document name):

## Blockers or anomalies

- Discovery failed / succeeded:
- Connection stable / drops:
- Any pairing or bonding required:
- Notes:

## Decision for Phase 2

- Which characteristic will be subscribed to:
- Expected packet format and sample rate:
- Open questions to resolve before decoding:
