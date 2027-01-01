"""Az integráció tesztjei valódi (2026-12-28-i) adatminta alapján."""

from datetime import timedelta
import json
from pathlib import Path

from aiohttp import ClientError
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.hattersugarzas.api import HattersugarzasError, parse_stations
from custom_components.hattersugarzas.const import (
    DATA_URL,
    DOMAIN,
    level_for,
)
from custom_components.hattersugarzas.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.setup import async_setup_component

RAW = (Path(__file__).parent / "RAD.json").read_text(encoding="utf-8")
VERSION = json.loads(
    (Path(__file__).parents[1] / "custom_components/hattersugarzas/manifest.json").read_text(encoding="utf-8")
)["version"]
NOW = "2026-12-28T09:12:00+00:00"
VALUE = "sensor.veszprem_hm_hattersugarzas"
STALE = "binary_sensor.veszprem_hm_elavult_adat"
THREE_HOURS = {"update_minutes": 180}


@pytest.fixture(autouse=True)
def _setup(hass, freezer, aioclient_mock):
    freezer.move_to(NOW)
    hass.config.language = "hu"
    hass.config.latitude, hass.config.longitude = 47.12, 17.91
    aioclient_mock.get(DATA_URL, text=RAW)


def _scripts(hass):
    """A kártyáknak a felület minden oldalán betöltött szkriptjei."""
    return [url for url in hass.data[DATA_EXTRA_MODULE_URL].urls if DOMAIN in url]


def _changed(**values):
    data = json.loads(RAW)
    next(s for s in data["data"] if s["id"] == "199").update(values)
    return json.dumps(data)


async def _start(hass, language=None):
    """Az első lépés (nyelv) kitöltése; az alapértelmezett a magyar."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "user")
    key = next(iter(result["data_schema"].schema))
    assert key.default() == "hu"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"language": language or key.default()}
    )


async def _add(hass, options=None):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="199",
        title="Veszprém (HM)",
        data={"station_id": "199", "location": "Veszprém", "operator": "HM"},
        options=options or {},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def test_parse():
    s = parse_stations(json.loads(RAW))
    assert s["189"].latitude == 47.9241
    assert s["814"].location == "Berettyóújfalu"
    assert s["854"].value is None and s["854"].measured_at is None
    assert not s["216"].active
    for bad in ([], {}, {"data": []}, {"errorMessage": "ERR", "data": [{}]}):
        with pytest.raises(HattersugarzasError):
            parse_stations(bad)


@pytest.mark.parametrize(
    ("value", "level"),
    [(0, "normal"), (250, "normal"), (250.1, "warning"), (500, "warning"), (500.1, "alert")],
)
def test_levels(value, level):
    assert level_for(value) == level


async def test_flow(hass):
    hass.config.language = "en"  # a HA nyelve nem számít
    result = await _start(hass)
    assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "station_hu")
    key, selector = next(iter(result["data_schema"].schema.items()))
    interval, dropdown = list(result["data_schema"].schema.items())[1]
    assert (interval, interval.default()) == ("update_minutes", "15")
    labels = [o["label"] for o in dropdown.config["options"]]
    assert labels[:5] == ["15 perc", "30 perc", "45 perc", "1 óra", "2 óra"]
    assert (labels[-1], len(labels)) == ("24 óra", 27)
    assert key.default() == "199"  # az otthonhoz legközelebbi
    assert selector.config["mode"] == "dropdown"
    assert [o["label"] for o in selector.config["options"]] == [
        "Barcs (BM OKF)",
        "Berettyóújfalu (BM OKF)",
        "Budapest XI. ker. (Őrezred) (HM)",
        "Budapest XIV. ker. OKF (BM OKF)",
        "Debrecen (KIM)",
        "Ózd (BM OKF)",
        "PAKS A1 (PA Zrt.)",
        "Rétság (BM OKF)",
        "Veszprém (BM OKF)",
        "Veszprém (HM)",
        "Veszprém (KIM)",
    ]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"station_id": "352", "update_minutes": "360"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Veszprém (KIM)"
    assert result["description"] == "reload_hu"
    assert result["options"] == {"language": "hu", "update_minutes": 360}
    assert float(hass.states.get("sensor.veszprem_kim_hattersugarzas").state) == 72.3

    # A már felvett helyszín nem választható újra.
    again = await _start(hass)
    options = next(iter(again["data_schema"].schema.values())).config["options"]
    assert "352" not in [o["value"] for o in options]


async def test_flow_offline(hass, aioclient_mock):
    aioclient_mock.clear_requests()
    aioclient_mock.get(DATA_URL, exc=ClientError("x"))
    for language in ("hu", "en"):
        result = await _start(hass, language)
        assert (result["type"], result["reason"]) == (
            FlowResultType.ABORT,
            f"cannot_connect_{language}",
        )


async def test_flow_english(hass):
    result = await _start(hass, "en")
    assert result["step_id"] == "station_en"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"station_id": "352", "update_minutes": "360"}
    )
    await hass.async_block_till_done()
    assert result["description"] == "reload_en"
    state = hass.states.get("sensor.veszprem_kim_background_radiation")
    assert state.name == "Veszprém (KIM) Background radiation"


@pytest.mark.parametrize("ha_language", ["hu", "en"])
async def test_change_language(hass, ha_language):
    """Az 1.0.2-ről frissített bejegyzés magyar; váltáskor az azonosítók maradnak."""
    hass.config.language = ha_language
    entry = await _add(hass)
    assert hass.states.get(VALUE).name == "Veszprém (HM) Háttérsugárzás"
    result = await hass.config_entries.options.async_init(entry.entry_id)
    key = next(iter(result["data_schema"].schema))
    assert key.default() == "hu"
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"language": "en", "update_minutes": "720"}
    )
    await hass.async_block_till_done()
    assert entry.options == {"language": "en", "update_minutes": 720}
    assert entry.runtime_data.update_interval <= timedelta(hours=12)
    state = hass.states.get(VALUE)
    assert state.name == "Veszprém (HM) Background radiation"
    assert state.attributes["attribution"].startswith("Data source")
    assert float(state.state) == 76.4
    assert len(hass.states.async_all("sensor")) == 3


def test_translations_complete():
    folder = Path(__file__).parents[1] / "custom_components/hattersugarzas"
    hu, en = (
        json.loads((folder / f"translations/{code}.json").read_text(encoding="utf-8"))
        for code in ("hu", "en")
    )
    assert hu == en
    icons = json.loads((folder / "icons.json").read_text(encoding="utf-8"))
    assert icons["entity"]["sensor"].keys() == hu["entity"]["sensor"].keys()
    assert icons["entity"]["binary_sensor"].keys() == hu["entity"]["binary_sensor"].keys()
    for keys in (
        hu["entity"]["sensor"],
        hu["entity"]["binary_sensor"],
        hu["issues"],
        hu["options"]["step"],
        hu["exceptions"],
        hu["config"]["abort"],
        hu["config"]["create_entry"],
    ):
        assert {k[:-3] for k in keys if k.endswith("_hu")} == {
            k[:-3] for k in keys if k.endswith("_en")
        }


async def test_sensors(hass, _setup):
    entry = await _add(hass)
    state = hass.states.get(VALUE)
    assert float(state.state) == 76.4
    assert state.attributes["unit_of_measurement"] == "nSv/h"
    assert state.attributes["level_color"] == "#008000"
    assert hass.states.get("sensor.veszprem_hm_sugarzasi_szint").state == "normal"
    assert (
        hass.states.get("sensor.veszprem_hm_meres_idopontja").state
        == "2026-12-28T06:50:00+00:00"
    )
    assert len(hass.states.async_all("sensor")) == 3
    assert _scripts(hass) == [f"/hattersugarzas/hattersugarzas-cards.js?v={VERSION}"]
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert _scripts(hass) == []


async def test_cards_served(hass, hass_client):
    await _add(hass)
    client = await hass_client()
    response = await client.get(_scripts(hass)[0])
    assert response.status == 200
    assert "customCards" in await response.text()
    # Gyorsítótárazás nélkül frissítés után nem maradhat régi fájl a böngészőben.
    assert "max-age" not in response.headers.get("Cache-Control", "")


async def test_cards_stay_until_last_location(hass):
    """A kártyák addig töltődnek be, amíg legalább egy helyszín megvan."""
    first = await _add(hass)
    second = MockConfigEntry(
        domain=DOMAIN,
        unique_id="189",
        title="Második",
        data={"station_id": "189", "location": "Második", "operator": "HM"},
    )
    second.add_to_hass(hass)
    assert await hass.config_entries.async_setup(second.entry_id)
    await hass.async_block_till_done()
    assert len(_scripts(hass)) == 1

    await hass.config_entries.async_remove(first.entry_id)
    assert len(_scripts(hass)) == 1
    await hass.config_entries.async_remove(second.entry_id)
    assert _scripts(hass) == []


async def test_cards_load_during_outage(hass, aioclient_mock):
    """Ha induláskor nem érhető el a forrás, a kártyák akkor is betöltődnek."""
    _source(aioclient_mock, exc=ClientError())
    entry = await _add(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert len(_scripts(hass)) == 1
    await hass.config_entries.async_remove(entry.entry_id)
    assert _scripts(hass) == []


def _source(aioclient_mock, body=None, exc=None):
    aioclient_mock.clear_requests()
    aioclient_mock.get(DATA_URL, text=body or "", exc=exc)


async def _pass(hass, freezer, **time):
    freezer.tick(timedelta(**time))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


def _issues(hass):
    return [i for (domain, _), i in ir.async_get(hass).issues.items() if domain == DOMAIN]


@pytest.mark.parametrize("minutes", ["5", "1500"])
async def test_interval_limits(hass, minutes):
    result = await _start(hass)
    with pytest.raises(InvalidData):
        await hass.config_entries.flow.async_configure(
            result["flow_id"], {"station_id": "352", "update_minutes": minutes}
        )


@pytest.mark.parametrize(
    ("options", "minutes"),
    [
        ({}, 15),
        ({"update_minutes": 180}, 180),
        ({"update_minutes": 1440}, 1440),
        # Az 1.1.0-ból átvett értékek
        ({"update_hours": 3}, 15),
        ({"update_hours": 6}, 360),
    ],
)
async def test_interval(hass, freezer, aioclient_mock, options, minutes):
    await _add(hass, options)
    _source(aioclient_mock, _changed(lastMeasurement="80", lastMeasurementTime="2026-12-28 09:50:00"))
    await _pass(hass, freezer, minutes=minutes - 1)
    assert aioclient_mock.call_count == 0
    await _pass(hass, freezer, minutes=2)
    assert aioclient_mock.call_count == 1
    assert hass.states.get(VALUE).state == "80.0"
    await _pass(hass, freezer, minutes=minutes + 1)
    assert aioclient_mock.call_count == 2


@pytest.mark.parametrize(
    ("measurement", "level"), [("250.4", "warning"), ("812", "alert")]
)
async def test_levels_change(hass, freezer, aioclient_mock, measurement, level):
    await _add(hass)
    _source(aioclient_mock, _changed(lastMeasurement=measurement))
    await _pass(hass, freezer, hours=3, minutes=1)
    assert float(hass.states.get(VALUE).state) == float(measurement)
    assert hass.states.get("sensor.veszprem_hm_sugarzasi_szint").state == level


async def _stop(hass, entry):
    """Leállás; a mérés csak a tárolóban marad meg."""
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_restart(hass, freezer, aioclient_mock):
    """Induláskor nincs lekérdezés, az eredeti ütemezés folytatódik."""
    entry = await _add(hass, THREE_HOURS)
    await _stop(hass, entry)
    _source(aioclient_mock, _changed(lastMeasurement="80", lastMeasurementTime="2026-12-28 14:50:00"))
    freezer.tick(timedelta(hours=4))  # egy ellenőrzés közben elmaradt
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert aioclient_mock.call_count == 0
    assert hass.states.get(VALUE).state == "76.4"
    assert hass.states.get(STALE).state == "off"
    assert hass.states.get(STALE).attributes["next_check"].isoformat().startswith("2026-12-28T15:12")
    await _pass(hass, freezer, hours=1, minutes=58)
    assert aioclient_mock.call_count == 0
    await _pass(hass, freezer, minutes=3)
    assert aioclient_mock.call_count == 1
    assert hass.states.get(VALUE).state == "80.0"


async def test_restart_after_days(hass, freezer, aioclient_mock):
    entry = await _add(hass, THREE_HOURS)
    await _stop(hass, entry)
    _source(aioclient_mock, RAW)
    freezer.tick(timedelta(days=2))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert aioclient_mock.call_count == 0
    assert hass.states.get(VALUE).state == "76.4"
    assert hass.states.get(STALE).state == "on"


@pytest.mark.parametrize(
    "source",
    [
        {"body": RAW},
        {"body": _changed(lastMeasurement=None)},
        {"body": _changed(lastMeasurement=None, lastMeasurementTime=None)},
        {"body": "<html>karbantartás</html>"},
        {"body": _changed(id="x")},
        {"exc": ClientError("x")},
    ],
)
async def test_no_new_data(hass, freezer, aioclient_mock, source):
    """Az utolsó érték végig látszik, 24 óra után jelzéssel."""
    await _add(hass, THREE_HOURS)
    _source(aioclient_mock, **source)
    for _ in range(7):
        await _pass(hass, freezer, hours=3, minutes=1)
    assert hass.states.get(STALE).state == "off" and not _issues(hass)
    await _pass(hass, freezer, hours=3, minutes=1)
    assert aioclient_mock.call_count == 8
    state = hass.states.get(VALUE)
    assert (state.state, state.attributes["stale"]) == ("76.4", True)
    assert hass.states.get(STALE).state == "on"
    (issue,) = _issues(hass)
    assert issue.translation_key == "stale_hu"
    assert issue.translation_placeholders == {
        "station": "Veszprém (HM)",
        "measured_at": "2026-12-28 07:50",
    }

    # Új mérésre a jelzés magától megszűnik.
    _source(aioclient_mock, _changed(lastMeasurement="80", lastMeasurementTime="2026-12-29 11:00:00"))
    await _pass(hass, freezer, hours=3, minutes=1)
    state = hass.states.get(VALUE)
    assert (state.state, state.attributes["stale"]) == ("80.0", False)
    assert hass.states.get(STALE).state == "off" and not _issues(hass)


async def test_daily_check_is_not_stale(hass, freezer, aioclient_mock):
    """Napi ellenőrzésnél a közben 24 óránál idősebbé váló mérés nem hiba."""
    entry = await _add(hass, {"update_minutes": 1440})
    await _pass(hass, freezer, hours=23, minutes=30)
    entry.runtime_data.async_update_listeners()
    assert hass.states.get(STALE).state == "off"


async def test_remove(hass, hass_storage):
    entry = await _add(hass)
    key = f"{DOMAIN}.{entry.entry_id}"
    assert hass_storage[key]["data"]["station"]["value"] == 76.4
    await hass.config_entries.async_remove(entry.entry_id)
    assert key not in hass_storage


async def test_manual_update(hass, freezer, aioclient_mock):
    """Soron kívüli frissítés a homeassistant.update_entity művelettel."""
    await async_setup_component(hass, "homeassistant", {})
    await _add(hass)
    _source(aioclient_mock, _changed(lastMeasurement="80"))
    freezer.tick(timedelta(hours=1))
    await hass.services.async_call(
        "homeassistant", "update_entity", {"entity_id": VALUE}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(VALUE).state == "80.0"


@pytest.mark.parametrize(
    "wrong_time", ["2026-12-28 09:00:00", "2026-12-29 07:50:00", "2027-01-15 08:00:00"]
)
async def test_wrong_timestamp_does_not_block(hass, freezer, aioclient_mock, wrong_time):
    """Hibás, túl késői időbélyeg után is megjelenik a következő mérés."""
    await _add(hass)
    _source(aioclient_mock, _changed(lastMeasurement="108", lastMeasurementTime=wrong_time))
    await _pass(hass, freezer, minutes=16)
    _source(aioclient_mock, _changed(lastMeasurement="80", lastMeasurementTime="2026-12-28 08:20:00"))
    await _pass(hass, freezer, minutes=16)
    state = hass.states.get(VALUE)
    assert state.state == "80.0"
    assert state.attributes["measured_at"].startswith("2026-12-28T08:20")


async def test_failure_logged_once(hass, freezer, aioclient_mock, caplog):
    caplog.set_level("INFO")
    await _add(hass)
    for _ in range(2):
        caplog.clear()
        _source(aioclient_mock, exc=ClientError("x"))
        for _ in range(4):
            await _pass(hass, freezer, minutes=16)
        _source(aioclient_mock, RAW)
        for _ in range(2):
            await _pass(hass, freezer, minutes=16)
        ours = [r.levelname for r in caplog.records if r.name.endswith("hattersugarzas.coordinator") and "Finished" not in r.message]
        assert ours == ["WARNING", "INFO"]


async def test_diagnostics(hass):
    entry = await _add(hass)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["station"]["value"] == 76.4
    assert result["update_minutes"] == 15
    assert result["last_check_ok"] is True and result["stale"] is False
    assert str(hass.config.longitude) not in json.dumps(result, default=str)


async def _reconfigure(hass, entry):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
    )


@pytest.mark.parametrize("language", ["hu", "en"])
async def test_reconfigure(hass, hass_storage, language):
    """A helyszíncsere új szenzorokat ad, a régiek és a tárolt mérés eltűnnek."""
    options = {"language": language, "update_minutes": 60}
    entry = await _add(hass, options)
    result = await _reconfigure(hass, entry)
    assert result["step_id"] == f"reconfigure_{language}"
    assert result["description_placeholders"]["station"] == "Veszprém (HM)"
    key = next(iter(result["data_schema"].schema))
    assert key.default() == "199"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"station_id": "222"}
    )
    await hass.async_block_till_done()
    assert (result["type"], result["reason"]) == (
        FlowResultType.ABORT,
        f"reconfigure_successful_{language}",
    )
    assert (entry.unique_id, entry.title) == ("222", "Budapest XI. ker. (Őrezred) (HM)")
    assert entry.options == options
    (radiation,) = (s for s in hass.states.async_all("sensor") if "station" in s.attributes)
    assert float(radiation.state) == 87
    assert len(hass.states.async_all()) == 4
    assert len(er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)) == 4
    assert len(dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)) == 1
    stored = hass_storage[f"{DOMAIN}.{entry.entry_id}"]["data"]["station"]
    assert (stored["id"], stored["value"]) == ("222", 87)


async def test_reconfigure_same_station(hass, aioclient_mock):
    entry = await _add(hass)
    result = await _reconfigure(hass, entry)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"station_id": "199"}
    )
    assert result["reason"] == "reconfigure_successful_hu"
    assert hass.states.get(VALUE).state == "76.4"


async def test_reconfigure_offline_or_taken(hass, aioclient_mock):
    entry = await _add(hass)
    other = await _start(hass)
    await hass.config_entries.flow.async_configure(
        other["flow_id"], {"station_id": "352", "update_minutes": "15"}
    )
    await hass.async_block_till_done()
    result = await _reconfigure(hass, entry)
    options = next(iter(result["data_schema"].schema.values())).config["options"]
    values = [o["value"] for o in options]
    assert "199" in values and "352" not in values
    _source(aioclient_mock, exc=ClientError("x"))
    result = await _reconfigure(hass, entry)
    assert result["reason"] == "cannot_connect_hu"


def test_all_fields_described():
    folder = Path(__file__).parents[1] / "custom_components/hattersugarzas"
    texts = json.loads((folder / "translations/hu.json").read_text(encoding="utf-8"))
    for section in ("config", "options"):
        for step in texts[section]["step"].values():
            assert step["data"].keys() == step["data_description"].keys()
