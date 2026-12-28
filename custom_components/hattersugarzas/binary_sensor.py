"""Jelzés, ha 24 órán túl sem érkezett új mérés."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HattersugarzasConfigEntry
from .entity import HattersugarzasEntity

PARALLEL_UPDATES = 0

STALE = BinarySensorEntityDescription(
    key="stale",
    device_class=BinarySensorDeviceClass.PROBLEM,
    entity_category=EntityCategory.DIAGNOSTIC,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HattersugarzasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """A jelzés létrehozása."""
    async_add_entities([StaleSensor(entry.runtime_data, STALE)])


class StaleSensor(HattersugarzasEntity, BinarySensorEntity):
    """Bekapcsolt, ha a megjelenített mérés elavult."""

    @property
    def is_on(self) -> bool:
        return self.coordinator.stale

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        coordinator = self.coordinator
        return {
            "last_checked": coordinator.last_checked,
            "last_check_ok": coordinator.last_check_ok,
            "next_check": coordinator.next_check,
        }
