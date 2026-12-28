"""A kiválasztott állomás adatainak időzített frissítése."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import HattersugarzasError, Station, async_fetch_stations
from .const import CONF_STATION_ID, DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type HattersugarzasConfigEntry = ConfigEntry[HattersugarzasCoordinator]


class HattersugarzasCoordinator(DataUpdateCoordinator[Station]):
    """Letölti az adatsort, és csak a választott állomást tartja meg."""

    config_entry: HattersugarzasConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HattersugarzasConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=UPDATE_INTERVAL,
        )

    async def _async_update_data(self) -> Station:
        try:
            stations = await async_fetch_stations(async_get_clientsession(self.hass))
        except HattersugarzasError as err:
            raise UpdateFailed(f"Az adatsor nem elérhető: {err}") from err
        station = stations.get(self.config_entry.data[CONF_STATION_ID])
        if station is None:
            raise UpdateFailed("A választott állomás nem szerepel az adatsorban")
        return station
