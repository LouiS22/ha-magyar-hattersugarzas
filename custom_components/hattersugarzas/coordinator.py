"""A kiválasztott állomás adatainak ütemezett ellenőrzése.

A legutóbbi mérés és az ellenőrzés ideje tárolva van. Újraindításkor ezek
töltődnek vissza, lekérdezés csak a következő esedékes időpontban indul.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    HattersugarzasError,
    InvalidDataError,
    Station,
    async_fetch_stations,
)
from .const import (
    CONF_LANGUAGE,
    CONF_STATION_ID,
    CONF_UPDATE_HOURS,
    CONF_UPDATE_MINUTES,
    DEFAULT_LANGUAGE,
    DEFAULT_UPDATE_MINUTES,
    DOMAIN,
    MAX_AGE,
    OLD_DEFAULT_UPDATE_HOURS,
)

_LOGGER = logging.getLogger(__name__)

# Ennyi csúszás még nem számít kimaradt ellenőrzésnek.
_GRACE = timedelta(minutes=5)

type HattersugarzasConfigEntry = ConfigEntry[HattersugarzasCoordinator]


def language_of(options: Mapping[str, Any]) -> str:
    """A választott nyelv; az 1.0.3 előtt létrehozott bejegyzésekben még nincs."""
    return str(options.get(CONF_LANGUAGE, DEFAULT_LANGUAGE))


def update_minutes_of(options: Mapping[str, Any]) -> int:
    """Az ellenőrzések közti idő percben.

    Az 1.1.0-ban megadott óraszám megmarad, de a régi alapérték helyére az új lép.
    """
    if CONF_UPDATE_MINUTES in options:
        return int(options[CONF_UPDATE_MINUTES])
    hours = int(options.get(CONF_UPDATE_HOURS, OLD_DEFAULT_UPDATE_HOURS))
    return DEFAULT_UPDATE_MINUTES if hours == OLD_DEFAULT_UPDATE_HOURS else hours * 60


def store_of(
    hass: HomeAssistant, entry: HattersugarzasConfigEntry
) -> Store[dict[str, Any]]:
    """A helyszín utolsó mérésének tárolója."""
    return Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")


class HattersugarzasCoordinator(DataUpdateCoordinator[Station]):
    """Letölti az adatsort, és csak a választott állomást tartja meg."""

    config_entry: HattersugarzasConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HattersugarzasConfigEntry) -> None:
        self.interval = timedelta(minutes=update_minutes_of(entry.options))
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=self.interval,
        )
        self.language = language_of(entry.options)
        self.last_checked: datetime | None = None
        self.last_check_ok = True
        self._store = store_of(hass, entry)
        self._failure_logged = False

    async def async_start(self) -> None:
        """Indulás a tárolt értékkel; lekérdezés csak akkor, ha még nincs ilyen."""
        if not await self._async_restore():
            await self.async_config_entry_first_refresh()

    async def _async_restore(self) -> bool:
        stored = await self._store.async_load()
        if stored is None:
            return False
        try:
            station = Station.from_dict(stored["station"])
            checked = datetime.fromisoformat(stored["last_checked"])
            check_ok = bool(stored["last_check_ok"])
        except (KeyError, TypeError, ValueError):
            return False
        # Helyszíncsere után a régi állomás mérése nem jelenhet meg.
        if station.id != self.config_entry.data[CONF_STATION_ID]:
            return False
        now = dt_util.utcnow()
        # A visszaállított óra ne tolja ki a következő ellenőrzést.
        checked = min(checked, now)
        self.data = station
        self.last_checked = checked
        self.last_check_ok = check_ok
        # Az eredeti ütemezés megy tovább: a leállás alatt elmaradt ellenőrzést nem
        # pótoljuk induláskor, az első a következő esedékes időpontban lesz.
        self.update_interval = self.interval - (now - checked) % self.interval
        return True

    @property
    def next_check(self) -> datetime | None:
        """A következő ellenőrzés várható ideje."""
        if self.last_checked is None:
            return None
        now = dt_util.utcnow()
        passed = max((now - self.last_checked) // self.interval, 0)
        return self.last_checked + (passed + 1) * self.interval

    @property
    def stale(self) -> bool:
        """24 órán túl sem érkezett új mérés.

        Napi ellenőrzésnél a mérés két ellenőrzés közt magától is 24 óránál
        idősebb lesz. Ez csak akkor hiba, ha az utolsó ellenőrzés is régi mérést
        talált, vagy egy ellenőrzés kimaradt.
        """
        measured, checked = self.data.measured_at, self.last_checked
        if measured is None or checked is None:
            return True
        now = dt_util.utcnow()
        return now - measured > MAX_AGE and (
            checked - measured > MAX_AGE or now - checked > self.interval + _GRACE
        )

    async def _async_update_data(self) -> Station:
        self.update_interval = self.interval
        try:
            station = await self._async_fetch()
        except UpdateFailed as err:
            if self.data is None:
                raise
            # Az utolsó ismert mérés marad, a következő ellenőrzés újra próbálja.
            # A kiesés egyszer kerül a naplóba, nem minden ellenőrzéskor.
            if not self._failure_logged:
                _LOGGER.warning("%s: %s", self.config_entry.title, err)
                self._failure_logged = True
            station, self.last_check_ok = self.data, False
        else:
            if self._failure_logged:
                _LOGGER.info("%s: az adatsor újra elérhető", self.config_entry.title)
                self._failure_logged = False
            self.last_check_ok = True
            # Hiányos adatnál az utolsó teljes mérés marad. A mérések idejét nem
            # hasonlítjuk össze: egy hibás időbélyeg miatt beragadna az érték.
            if self.data is not None and (
                station.value is None or station.measured_at is None
            ):
                station = self.data
        self.last_checked = dt_util.utcnow()
        await self._store.async_save(
            {
                "station": station.as_dict(),
                "last_checked": self.last_checked.isoformat(),
                "last_check_ok": self.last_check_ok,
            }
        )
        return station

    async def _async_fetch(self) -> Station:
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
