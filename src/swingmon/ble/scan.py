"""BLE device discovery."""

from __future__ import annotations

from dataclasses import dataclass

from bleak import BleakScanner

from swingmon.config import KNOWN_NAME_HINTS, SCAN_TIMEOUT_SECONDS


@dataclass(frozen=True)
class DiscoveredDevice:
    name: str | None
    address: str
    rssi: int | None

    @property
    def looks_like_sensortile(self) -> bool:
        if not self.name:
            return False
        lowered = self.name.lower()
        return any(hint.lower() in lowered for hint in KNOWN_NAME_HINTS)


async def discover(timeout: float = SCAN_TIMEOUT_SECONDS) -> list[DiscoveredDevice]:
    found = await BleakScanner.discover(timeout=timeout, return_adv=True)
    devices: list[DiscoveredDevice] = []
    for address, (device, adv) in found.items():
        devices.append(
            DiscoveredDevice(
                name=device.name or adv.local_name,
                address=address,
                rssi=getattr(adv, "rssi", None),
            )
        )
    return devices
