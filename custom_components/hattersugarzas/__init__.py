"""Háttérsugárzás Magyarország – Home Assistant integráció."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    issue_registry as ir,
)
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CONF_STATION_ID, DOMAIN, SOURCE_TZ, SOURCE_URL
from .coordinator import (
    HattersugarzasConfigEntry,
    HattersugarzasCoordinator,
    store_of,
)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]

CARDS_URL = f"/{DOMAIN}/{DOMAIN}-cards.js"
CARDS_FILE = Path(__file__).parent / "frontend" / f"{DOMAIN}-cards.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """A kártyák elérhetővé tétele; külön erőforrást nem kell felvenni."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARDS_URL, str(CARDS_FILE), True)]
    )
    integration = await async_get_integration(hass, DOMAIN)
    # A verzió az URL-ben frissítéskor érvényteleníti a böngésző gyorsítótárát.
    add_extra_js_url(hass, f"{CARDS_URL}?v={integration.version}")
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> bool:
    """Egy mérőállomás beállítása."""
    coordinator = HattersugarzasCoordinator(hass, entry)
    await coordinator.async_start()
    entry.runtime_data = coordinator
    _remove_previous_station(hass, entry)

    @callback
    def update_issue() -> None:
        _update_issue(hass, coordinator)

    update_issue()
    entry.async_on_unload(coordinator.async_add_listener(update_issue))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> bool:
    """Egy mérőállomás leállítása."""
    ir.async_delete_issue(hass, DOMAIN, _issue_id(entry))
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> None:
    """A tárolt mérés törlése a mérőállomással együtt."""
    await store_of(hass, entry).async_remove()


@callback
def _remove_previous_station(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> None:
    """Helyszíncsere után a korábbi állomás eszközének és szenzorainak törlése."""
    registry = dr.async_get(hass)
    current = (DOMAIN, entry.data[CONF_STATION_ID])
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if current not in device.identifiers:
            registry.async_remove_device(device.id)


def _issue_id(entry: HattersugarzasConfigEntry) -> str:
    return f"stale_{entry.entry_id}"


@callback
def _update_issue(hass: HomeAssistant, coordinator: HattersugarzasCoordinator) -> None:
    """Figyelmeztetés a Javítások között, amíg nem érkezik új mérés."""
    entry = coordinator.config_entry
    if not coordinator.stale:
        ir.async_delete_issue(hass, DOMAIN, _issue_id(entry))
        return
    measured = coordinator.data.measured_at
    ir.async_create_issue(
        hass,
        DOMAIN,
        _issue_id(entry),
        is_fixable=False,
        learn_more_url=SOURCE_URL,
        severity=ir.IssueSeverity.WARNING,
        translation_key=f"stale_{coordinator.language}",
        translation_placeholders={
            "station": entry.title,
            "measured_at": (
                measured.astimezone(SOURCE_TZ).strftime("%Y-%m-%d %H:%M")
                if measured
                else "–"
            ),
        },
    )
