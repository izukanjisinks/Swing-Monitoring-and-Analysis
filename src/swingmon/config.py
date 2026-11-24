"""Shared constants for discovery, connection and decoding.

Values here are hints, not guarantees. The SensorTile firmware determines the
actual advertised name and characteristic UUIDs, so this file gets updated as
Phase 1 confirms what the device really exposes.
"""

SCAN_TIMEOUT_SECONDS: float = 10.0

# Firmware-dependent name hints the SensorTile has been reported to advertise.
# Match is case-insensitive and a substring is enough.
KNOWN_NAME_HINTS: tuple[str, ...] = ("SensorTile", "BlueMS", "AM1V")

# BlueST v1 feature characteristic that carries accel + gyro + mag together,
# confirmed on FP-SNS-ALLMEMS1 (see docs/phase1_findings.md).
MOTION_CHAR_UUID: str = "00e00000-0001-11e1-ac36-0002a5d5c51b"
