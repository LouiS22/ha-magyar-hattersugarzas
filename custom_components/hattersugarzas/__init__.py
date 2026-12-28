"""Háttérsugárzás Magyarország – Home Assistant integráció."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import DOMAIN
from .coordinator import HattersugarzasConfigEntry, HattersugarzasCoordinator

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR]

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
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> bool:
    """Egy mérőállomás eltávolítása."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
