"""Frozen records used by Labs 1-4."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping


def freeze_payload(payload):
    """Copy a payload so the original dictionary cannot change the record."""
    if isinstance(payload, Mapping):
        return MappingProxyType(
            {key: freeze_payload(value) for key, value in payload.items()}
        )
    if isinstance(payload, (list, tuple)):
        return tuple(freeze_payload(value) for value in payload)
    return payload


@dataclass(frozen=True)
class Zone:
    id: str
    name: str
    parent_id: str | None


@dataclass(frozen=True)
class PlantProfile:
    id: str
    name: str
    temp_range: tuple[float, float]
    hum_air_range: tuple[int, int]
    hum_soil_range: tuple[int, int]
    co2_range: tuple[int, int]
    light_min: int


@dataclass(frozen=True)
class Device:
    id: str
    zone_id: str
    kind: str


@dataclass(frozen=True)
class Sensor:
    id: str
    device_id: str
    kind: str
    unit: str
    zone_id: str


@dataclass(frozen=True)
class Actuator:
    id: str
    device_id: str
    kind: str
    zone_id: str


@dataclass(frozen=True)
class Reading:
    id: str
    sensor_id: str
    ts: str
    value: float
    # These two fields are resolved from the sensor when loading the seed.
    zone_id: str
    kind: str


@dataclass(frozen=True)
class Mode:
    id: str
    zone_id: str
    profile_id: str
    schedule: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Command:
    id: str
    actuator_id: str
    ts: str
    action: str
    payload: Mapping = field(default_factory=dict)

    def __post_init__(self):
        object.__setattr__(self, "payload", freeze_payload(self.payload))


@dataclass(frozen=True)
class Rule:
    id: str
    kind: str
    payload: Mapping

    def __post_init__(self):
        object.__setattr__(self, "payload", freeze_payload(self.payload))


@dataclass(frozen=True)
class Alert:
    id: str
    ts: str
    zone_id: str | None
    sensor_id: str | None
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class Event:
    id: str
    ts: str
    name: str
    payload: Mapping

    def __post_init__(self):
        object.__setattr__(self, "payload", freeze_payload(self.payload))
