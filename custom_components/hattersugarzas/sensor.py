"""Szenzorok: mért érték, színkód szerinti szint és a mérés időpontja."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import (
    ATTRIBUTIONS,
    CONF_STATION_ID,
    DOMAIN,
    LEVEL_COLORS,
    LEVELS,
    MODELS,
    SOURCE_URL,
    UNIT,
    level_for,
)
from .coordinator import HattersugarzasConfigEntry, HattersugarzasCoordinator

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


class HattersugarzasEntity(CoordinatorEntity[HattersugarzasCoordinator], SensorEntity):
    """Közös alap."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: HattersugarzasCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        language = coordinator.language
        # Nyelvenként külön fordítási kulcs: így a név és a szint a választott
        # nyelven jelenik meg, akármilyen nyelvű a Home Assistant.
        self._attr_translation_key = f"{description.key}_{language}"
        self._attr_attribution = ATTRIBUTIONS[language]
        entry = coordinator.config_entry
        station_id = entry.data[CONF_STATION_ID]
        self._attr_unique_id = f"{station_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, station_id)},
            name=entry.title,
            manufacturer=coordinator.data.operator or None,
            model=MODELS[language],
            serial_number=coordinator.data.code,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=SOURCE_URL,
        )


class FreshEntity(HattersugarzasEntity):
    """Csak 24 óránál nem régebbi mérésnél elérhető."""

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.is_fresh(dt_util.utcnow())


class RadiationSensor(FreshEntity):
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
            "level_color": LEVEL_COLORS.get(level),
        }


class LevelSensor(FreshEntity):
    """Normál érték / Figyelmeztetés / Riasztás."""

    @property
    def native_value(self) -> StateType:
        value = self.coordinator.data.value
        return None if value is None else level_for(value)


class MeasuredAtSensor(HattersugarzasEntity):
    """A legutóbbi mérés időpontja; régi adatnál is látszik."""

    @property
    def native_value(self):
        return self.coordinator.data.measured_at
