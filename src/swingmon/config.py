"""Shared constants for discovery and connection.

Values here are hints, not guarantees. The SensorTile firmware determines the
actual advertised name and characteristic UUIDs, so this file gets updated as
Phase 1 confirms what the device really exposes.
"""

SCAN_TIMEOUT_SECONDS: float = 10.0

# Firmware-dependent name hints the SensorTile has been reported to advertise.
# Match is case-insensitive and a substring is enough.
KNOWN_NAME_HINTS: tuple[str, ...] = ("SensorTile", "BlueMS", "AM1V")
