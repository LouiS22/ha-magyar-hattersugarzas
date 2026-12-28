"""Állandók a Háttérsugárzás integrációhoz."""

from __future__ import annotations

from datetime import timedelta
from typing import Final
from zoneinfo import ZoneInfo

DOMAIN: Final = "hattersugarzas"

CONF_STATION_ID: Final = "station_id"
CONF_LOCATION: Final = "location"
CONF_OPERATOR: Final = "operator"
CONF_LANGUAGE: Final = "language"
CONF_UPDATE_MINUTES: Final = "update_minutes"
# Az 1.1.0 órában tárolta a gyakoriságot, 3 óra volt az alapérték.
CONF_UPDATE_HOURS: Final = "update_hours"
OLD_DEFAULT_UPDATE_HOURS: Final = 3

# A megjelenés nyelve nem a Home Assistant nyelvét követi, hanem ezt.
LANGUAGES: Final[dict[str, str]] = {"hu": "Magyar", "en": "English"}
DEFAULT_LANGUAGE: Final = "hu"

SOURCE_URL: Final = (
    "https://www.katasztrofavedelem.hu/modules/hattersugarzas/aktualis_adatsor"
)
# Ebből a fájlból épül fel a fenti oldal táblázata.
DATA_URL: Final = (
    "https://www.katasztrofavedelem.hu"
    "/application/uploads/cache/hattersugarzas/RAD.json"
)
ATTRIBUTIONS: Final[dict[str, str]] = {
    "hu": "Adatforrás: BM Országos Katasztrófavédelmi Főigazgatóság",
    "en": "Data source: National Directorate General for Disaster Management, Hungary",
}
MODELS: Final[dict[str, str]] = {
    "hu": "Háttérsugárzás-mérő állomás",
    "en": "Background radiation monitoring station",
}

UNIT: Final = "nSv/h"

# Ennyi percenként nézzük meg, van-e új mérés: 15 perctől 24 óráig.
UPDATE_MINUTES: Final = [15, 30, 45, *(hours * 60 for hours in range(1, 25))]
DEFAULT_UPDATE_MINUTES: Final = 15
MINUTE_LABELS: Final[dict[str, str]] = {"hu": "{} perc", "en": "{} minutes"}
HOUR_LABELS: Final[dict[str, str]] = {"hu": "{} óra", "en": "{} hours"}

# Ennél régebbi mérésnél jelezzük, hogy nem érkezett frissítés.
MAX_AGE: Final = timedelta(hours=24)

# A forrás nem jelöl időzónát; az időpontot magyar időként kezeljük, így
# ugyanaz az óra:perc látszik, mint a hivatalos oldalon.
SOURCE_TZ: Final = ZoneInfo("Europe/Budapest")

LEVEL_NORMAL: Final = "normal"
LEVEL_WARNING: Final = "warning"
LEVEL_ALERT: Final = "alert"
LEVELS: Final = [LEVEL_NORMAL, LEVEL_WARNING, LEVEL_ALERT]

# Határértékek és színek az adatforrás „Magyarázat” táblázatából.
WARNING_ABOVE: Final = 250.0
ALERT_ABOVE: Final = 500.0
LEVEL_COLORS: Final = {
    LEVEL_NORMAL: "#008000",
    LEVEL_WARNING: "#ff8000",
    LEVEL_ALERT: "#ff0000",
}


def level_for(value: float) -> str:
    """A mért értékhez tartozó szint."""
    if value > ALERT_ABOVE:
        return LEVEL_ALERT
    if value > WARNING_ABOVE:
        return LEVEL_WARNING
    return LEVEL_NORMAL
