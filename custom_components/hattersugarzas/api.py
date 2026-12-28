"""A katasztrófavédelem háttérsugárzási adatsorának letöltése és értelmezése."""

from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
from datetime import datetime
import json
import math
from typing import Any
import unicodedata

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import DATA_URL, MAX_AGE, SOURCE_TZ


class HattersugarzasError(Exception):
    """Az adatsor nem tölthető le."""


class InvalidDataError(HattersugarzasError):
    """Az adatsor letöltődött, de nem értelmezhető."""


@dataclass(frozen=True, slots=True)
class Station:
    """Egy mérőállomás a legutóbbi mérésével."""

    id: str
    code: str | None
    operator: str
    location: str
    latitude: float | None
    longitude: float | None
    active: bool
    measured_at: datetime | None
    value: float | None

    @property
    def label(self) -> str:
        """Egyértelmű név: több településen több üzemeltető is mér."""
        return f"{self.location} ({self.operator})" if self.operator else self.location

    def is_fresh(self, now: datetime) -> bool:
        """Van-e 24 óránál nem régebbi mérése."""
        return (
            self.value is not None
            and self.measured_at is not None
            and now - self.measured_at <= MAX_AGE
        )

    def as_dict(self) -> dict[str, Any]:
        """Tárolható alak."""
        return {
            **asdict(self),
            "measured_at": self.measured_at.isoformat() if self.measured_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Station:
        """Visszaolvasás a tárolt alakból."""
        measured = data["measured_at"]
        return cls(
            **{
                **data,
                "measured_at": datetime.fromisoformat(measured) if measured else None,
            }
        )


def _to_float(raw: Any) -> float | None:
    # A forrás vegyesen használ tizedesvesszőt és tizedespontot.
    if raw is None:
        return None
    try:
        value = float(str(raw).strip().replace(",", "."))
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _to_datetime(raw: Any) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.strptime(str(raw), "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=SOURCE_TZ
        )
    except ValueError:
        return None


def parse_stations(payload: Any) -> dict[str, Station]:
    """A RAD.json tartalmából állomáslista, azonosító szerint."""
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise InvalidDataError("Váratlan adatszerkezet")
    if payload.get("errorMessage", "OK") != "OK":
        raise InvalidDataError(f"A forrás hibát jelez: {payload['errorMessage']}")

    stations: dict[str, Station] = {}
    for item in payload["data"]:
        if not isinstance(item, dict):
            continue
        station_id = str(item.get("id") or "").strip()
        location = str(item.get("location") or "").strip()
        if not station_id or not location:
            continue
        value = _to_float(item.get("lastMeasurement"))
        stations[station_id] = Station(
            id=station_id,
            code=item.get("name"),
            operator=str(item.get("operator") or "").strip(),
            location=location,
            latitude=_to_float(item.get("lat")),
            longitude=_to_float(item.get("long")),
            active=str(item.get("active")).lower() == "true",
            measured_at=_to_datetime(item.get("lastMeasurementTime")),
            value=value if value is not None and value >= 0 else None,
        )
    if not stations:
        raise InvalidDataError("Az adatsor üres")
    return stations


def sort_key(station: Station) -> tuple[str, str]:
    """Ékezettől független ábécésorrend."""
    decomposed = unicodedata.normalize("NFD", station.label.casefold())
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return plain, station.label


async def async_fetch_stations(session: ClientSession) -> dict[str, Station]:
    """Az aktuális adatsor letöltése."""
    try:
        async with session.get(DATA_URL, timeout=ClientTimeout(total=30)) as response:
            response.raise_for_status()
            text = await response.text(encoding="utf-8-sig")
        return parse_stations(json.loads(text))
    except (ClientError, asyncio.TimeoutError) as err:
        raise HattersugarzasError(str(err) or type(err).__name__) from err
    except ValueError as err:
        raise InvalidDataError(str(err)) from err
