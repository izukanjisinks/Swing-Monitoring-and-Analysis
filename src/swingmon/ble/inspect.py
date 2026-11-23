"""BLE service and characteristic inspection for a known device."""

from __future__ import annotations

from dataclasses import dataclass

from bleak import BleakClient


@dataclass(frozen=True)
class CharacteristicInfo:
    uuid: str
    properties: list[str]
    description: str | None


@dataclass(frozen=True)
class ServiceInfo:
    uuid: str
    description: str | None
    characteristics: list[CharacteristicInfo]


async def inspect(address: str) -> list[ServiceInfo]:
    services: list[ServiceInfo] = []
    async with BleakClient(address) as client:
        for service in client.services:
            chars = [
                CharacteristicInfo(
                    uuid=str(c.uuid),
                    properties=list(c.properties),
                    description=c.description,
                )
                for c in service.characteristics
            ]
            services.append(
                ServiceInfo(
                    uuid=str(service.uuid),
                    description=service.description,
                    characteristics=chars,
                )
            )
    return services
