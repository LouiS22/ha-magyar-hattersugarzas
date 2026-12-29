"""Letölthető hibakeresési adatok."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import DATA_URL
from .coordinator import HattersugarzasConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> dict[str, Any]:
    """A beállítások és az utolsó ellenőrzés állapota; személyes adatot nem tartalmaz."""
    coordinator = entry.runtime_data
    return {
        "source": DATA_URL,
        "entry": {"data": dict(entry.data), "options": dict(entry.options)},
        "update_minutes": coordinator.interval.total_seconds() / 60,
        "last_checked": coordinator.last_checked,
        "last_check_ok": coordinator.last_check_ok,
        "next_check": coordinator.next_check,
        "stale": coordinator.stale,
        "station": coordinator.data.as_dict(),
    }
