"""Szenzorok: mért érték, színkód szerinti szint és a mérés időpontja."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from .const import LEVEL_COLORS, LEVELS, UNIT, level_for
from .coordinator import HattersugarzasConfigEntry
from .entity import HattersugarzasEntity

PARALLEL_UPDATES = 0

RADIATION = SensorEntityDescription(
    key="radiation",
    native_unit_of_measurement=UNIT,
    state_class=SensorStateClass.MEASUREMENT,
    suggested_display_precision=0,
)
LEVEL = SensorEntityDescription(
    key="level",
    device_class=SensorDeviceClass.ENUM,
    options=LEVELS,
)
MEASURED_AT = SensorEntityDescription(
    key="measured_at",
    device_class=SensorDeviceClass.TIMESTAMP,
    entity_category=EntityCategory.DIAGNOSTIC,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HattersugarzasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """A választott állomás szenzorainak létrehozása."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            RadiationSensor(coordinator, RADIATION),
            LevelSensor(coordinator, LEVEL),
            MeasuredAtSensor(coordinator, MEASURED_AT),
        ]
    )


class RadiationSensor(HattersugarzasEntity, SensorEntity):
    """A háttérsugárzás dózisteljesítménye."""

    @property
    def native_value(self) -> StateType:
        return self.coordinator.data.value

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        station = self.coordinator.data
        level = level_for(station.value) if station.value is not None else None
        return {
            "station": station.location,
            "operator": station.operator,
            "station_code": station.code,
            "measured_at": (
                station.measured_at.isoformat() if station.measured_at else None
            ),
            "level": level,
            "level_color": LEVEL_COLORS[level] if level else None,
            "stale": self.coordinator.stale,
        }


class LevelSensor(HattersugarzasEntity, SensorEntity):
    """Normál érték / Figyelmeztetés / Riasztás."""

    @property
    def native_value(self) -> StateType:
        value = self.coordinator.data.value
        return None if value is None else level_for(value)


class MeasuredAtSensor(HattersugarzasEntity, SensorEntity):
    """A legutóbbi mérés időpontja; régi adatnál is látszik."""

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.data.measured_at
