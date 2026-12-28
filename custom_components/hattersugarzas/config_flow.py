"""Beállítás a felületről: előbb a nyelv, majd a mérőállomás és a gyakoriság.

A Home Assistant a saját nyelvén keresi ki a szövegeket. Hogy a választott
nyelv ettől függetlenül érvényesüljön, a további lépéseknek nyelvenként külön
azonosítójuk van, és mindkét fordítási fájl mindkét nyelvet tartalmazza.
"""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from .api import HattersugarzasError, Station, async_fetch_stations, sort_key
from .const import (
    CONF_LANGUAGE,
    CONF_LOCATION,
    CONF_OPERATOR,
    CONF_STATION_ID,
    CONF_UPDATE_HOURS,
    DEFAULT_LANGUAGE,
    DEFAULT_UPDATE_HOURS,
    DOMAIN,
    LANGUAGES,
    MAX_UPDATE_HOURS,
    MIN_UPDATE_HOURS,
)
from .coordinator import HattersugarzasConfigEntry, language_of, update_hours_of

_LOGGER = logging.getLogger(__name__)


def _language_field(default: str) -> dict[vol.Marker, Any]:
    return {
        vol.Required(CONF_LANGUAGE, default=default): SelectSelector(
            SelectSelectorConfig(
                mode=SelectSelectorMode.LIST,
                options=[
                    SelectOptionDict(value=code, label=name)
                    for code, name in LANGUAGES.items()
                ],
            )
        )
    }


def _hours_field(default: int) -> dict[vol.Marker, Any]:
    return {
        vol.Required(CONF_UPDATE_HOURS, default=default): vol.All(
            NumberSelector(
                NumberSelectorConfig(
                    min=MIN_UPDATE_HOURS,
                    max=MAX_UPDATE_HOURS,
                    step=1,
                    unit_of_measurement="h",
                    mode=NumberSelectorMode.SLIDER,
                )
            ),
            vol.Coerce(int),
        )
    }


class HattersugarzasConfigFlow(ConfigFlow, domain=DOMAIN):
    """Az első indításkor megjelenő varázsló."""

    VERSION = 1

    def __init__(self) -> None:
        self._stations: dict[str, Station] = {}
        self._language = DEFAULT_LANGUAGE

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: HattersugarzasConfigEntry,
    ) -> HattersugarzasOptionsFlow:
        """A nyelv és a gyakoriság későbbi módosítása."""
        return HattersugarzasOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Nyelvválasztás."""
        if user_input is not None:
            self._language = user_input[CONF_LANGUAGE]
            return await self._station_step()
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema(_language_field(DEFAULT_LANGUAGE))
        )

    async def async_step_station_hu(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Állomásválasztás magyarul."""
        return await self._station_step(user_input)

    async def async_step_station_en(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Állomásválasztás angolul."""
        return await self._station_step(user_input)

    async def _station_step(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            station = self._stations[user_input[CONF_STATION_ID]]
            await self.async_set_unique_id(station.id)
            self._abort_if_unique_id_configured(
                error=f"already_configured_{self._language}"
            )
            return self.async_create_entry(
                title=station.label,
                # A nyitott oldalak csak újratöltés után ismerik meg biztosan a kártyákat.
                description=f"reload_{self._language}",
                data={
                    CONF_STATION_ID: station.id,
                    CONF_LOCATION: station.location,
                    CONF_OPERATOR: station.operator,
                },
                options={
                    CONF_LANGUAGE: self._language,
                    CONF_UPDATE_HOURS: user_input[CONF_UPDATE_HOURS],
                },
            )

        try:
            stations = await async_fetch_stations(async_get_clientsession(self.hass))
        except HattersugarzasError as err:
            _LOGGER.warning("Az állomáslista nem tölthető le: %s", err)
            return self.async_abort(reason=f"cannot_connect_{self._language}")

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
            return self.async_abort(reason=f"no_stations_{self._language}")

        return self.async_show_form(
            step_id=f"station_{self._language}",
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
                    ),
                    **_hours_field(DEFAULT_UPDATE_HOURS),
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


class HattersugarzasOptionsFlow(OptionsFlowWithReload):
    """A nyelv és a gyakoriság módosítása az integráció fogaskerék ikonjával."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """A jelenleg beállított nyelvű űrlap megnyitása."""
        return self._settings_step()

    async def async_step_settings_hu(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Beállítások magyarul."""
        return self._settings_step(user_input)

    async def async_step_settings_en(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Beállítások angolul."""
        return self._settings_step(user_input)

    def _settings_step(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        options = self.config_entry.options
        return self.async_show_form(
            step_id=f"settings_{language_of(options)}",
            data_schema=vol.Schema(
                {
                    **_language_field(language_of(options)),
                    **_hours_field(update_hours_of(options)),
                }
            ),
        )
