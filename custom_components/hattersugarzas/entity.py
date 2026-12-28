"""Az entitások közös alapja."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTIONS, CONF_STATION_ID, DOMAIN, MODELS, SOURCE_URL
from .coordinator import HattersugarzasCoordinator


class HattersugarzasEntity(CoordinatorEntity[HattersugarzasCoordinator]):
    """Közös alap."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: HattersugarzasCoordinator,
        description: EntityDescription,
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
