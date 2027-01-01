"""Háttérsugárzás Magyarország – Home Assistant integráció."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntryState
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

FRONTEND_URL = f"/{DOMAIN}"
FRONTEND_DIR = Path(__file__).parent / "frontend"
CARDS_URL = f"{FRONTEND_URL}/{DOMAIN}-cards.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """A kártyák mappája; újraindításig megmarad, ezért csak egyszer kell felvenni."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, str(FRONTEND_DIR), False)]
    )
    return True


async def _async_cards_url(hass: HomeAssistant) -> str:
    """A verzió a címben: frissítés után a böngésző az új fájlt tölti be."""
    integration = await async_get_integration(hass, DOMAIN)
    return f"{CARDS_URL}?v={integration.version}"


async def _async_remove_cards(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> None:
    """A kártyák szkriptjének levétele, ha más helyszín már nem használja."""
    url = await _async_cards_url(hass)
    if not any(
        other.state in (ConfigEntryState.LOADED, ConfigEntryState.SETUP_RETRY)
        for other in hass.config_entries.async_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ):
        remove_extra_js_url(hass, url)


async def async_setup_entry(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> bool:
    """Egy mérőállomás beállítása."""
    # Az első lekérdezés előtt: a kártyák akkor is betöltődnek, ha a forrás
    # éppen nem érhető el. Külön erőforrást nem kell felvenni.
    add_extra_js_url(hass, await _async_cards_url(hass))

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
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await _async_remove_cards(hass, entry)
    return unloaded


async def async_remove_entry(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> None:
    """A tárolt mérés törlése a mérőállomással együtt."""
    # Sikertelen indulás után nincs leállítás, ezért itt is el kell távolítani.
    await _async_remove_cards(hass, entry)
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
