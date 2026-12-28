"""A kiválasztott állomás adatainak időzített frissítése."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    HattersugarzasError,
    InvalidDataError,
    Station,
    async_fetch_stations,
)
from .const import (
    CONF_LANGUAGE,
    CONF_STATION_ID,
    DEFAULT_LANGUAGE,
    DOMAIN,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type HattersugarzasConfigEntry = ConfigEntry[HattersugarzasCoordinator]


def language_of(options: Mapping[str, Any]) -> str:
    """A választott nyelv; az 1.0.3 előtt létrehozott bejegyzésekben még nincs."""
    return options.get(CONF_LANGUAGE, DEFAULT_LANGUAGE)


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
        self.language = language_of(entry.options)

    async def _async_update_data(self) -> Station:
        try:
            stations = await async_fetch_stations(async_get_clientsession(self.hass))
        except InvalidDataError as err:
            raise self._failed("invalid_data") from err
        except HattersugarzasError as err:
            raise self._failed("cannot_connect", error=str(err)) from err
        station = stations.get(self.config_entry.data[CONF_STATION_ID])
        if station is None:
            raise self._failed("station_missing")
        return station

    def _failed(self, key: str, **placeholders: str) -> UpdateFailed:
        """Hibaüzenet a választott nyelven."""
        return UpdateFailed(
            translation_domain=DOMAIN,
            translation_key=f"{key}_{self.language}",
            translation_placeholders=placeholders,
        )
