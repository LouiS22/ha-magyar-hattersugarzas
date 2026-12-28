"""Beállítás a felületről: a mérőállomás kiválasztása legördülő menüből."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from .api import HattersugarzasError, Station, async_fetch_stations, sort_key
from .const import CONF_LOCATION, CONF_OPERATOR, CONF_STATION_ID, DOMAIN

_LOGGER = logging.getLogger(__name__)


class HattersugarzasConfigFlow(ConfigFlow, domain=DOMAIN):
    """Az első indításkor megjelenő varázsló."""

    VERSION = 1

    def __init__(self) -> None:
        self._stations: dict[str, Station] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Állomásválasztás."""
        if user_input is not None:
            station = self._stations[user_input[CONF_STATION_ID]]
            await self.async_set_unique_id(station.id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=station.label,
                # A nyitott oldalak csak újratöltés után ismerik meg biztosan a kártyákat.
                description="reload",
                data={
                    CONF_STATION_ID: station.id,
                    CONF_LOCATION: station.location,
                    CONF_OPERATOR: station.operator,
                },
            )

        try:
            stations = await async_fetch_stations(async_get_clientsession(self.hass))
        except HattersugarzasError as err:
            _LOGGER.warning("Az állomáslista nem tölthető le: %s", err)
            return self.async_abort(reason="cannot_connect")

        # A hivatalos oldalhoz hasonlóan csak a friss adatot küldő állomások
        # választhatók; a már felvettek kimaradnak.
        configured = self._async_current_ids()
        now = dt_util.utcnow()
        self._stations = {
            station.id: station
            for station in stations.values()
            if station.active and station.is_fresh(now) and station.id not in configured
        }
        if not self._stations:
            return self.async_abort(reason="no_stations")

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_STATION_ID, default=self._nearest_station_id()
                    ): SelectSelector(
                        SelectSelectorConfig(
                            mode=SelectSelectorMode.DROPDOWN,
                            options=[
                                SelectOptionDict(value=s.id, label=s.label)
                                for s in sorted(self._stations.values(), key=sort_key)
                            ],
                        )
                    )
                }
            ),
        )

    def _nearest_station_id(self) -> str:
        """Az otthonhoz legközelebbi állomás az előre kiválasztott érték."""

        def meters(station: Station) -> float:
            if station.latitude is None or station.longitude is None:
                return float("inf")
            result = distance(
                self.hass.config.latitude,
                self.hass.config.longitude,
                station.latitude,
                station.longitude,
            )
            return float("inf") if result is None else result

        return min(self._stations.values(), key=meters).id
