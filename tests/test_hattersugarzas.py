"""Az integráció tesztjei valódi (2026-12-28-i) adatminta alapján."""

import json
from pathlib import Path
from unittest.mock import patch

from aiohttp import ClientError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.hattersugarzas.api import HattersugarzasError, parse_stations
from custom_components.hattersugarzas.const import (
    DATA_URL,
    DOMAIN,
    UPDATE_INTERVAL,
    level_for,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType

RAW = (Path(__file__).parent / "RAD.json").read_text(encoding="utf-8")
VERSION = json.loads(
    (Path(__file__).parents[1] / "custom_components/hattersugarzas/manifest.json").read_text(encoding="utf-8")
)["version"]
NOW = "2026-12-28T09:12:00+00:00"
VALUE = "sensor.veszprem_hm_hattersugarzas"


@pytest.fixture(autouse=True)
def _setup(hass, freezer, aioclient_mock):
    freezer.move_to(NOW)
    hass.config.language = "hu"
    hass.config.latitude, hass.config.longitude = 47.12, 17.91
    aioclient_mock.get(DATA_URL, text=RAW)
    with (
        patch("custom_components.hattersugarzas.add_extra_js_url") as js,
        patch("homeassistant.setup._async_process_dependencies", return_value=[]),
        patch.object(hass, "http", create=True) as http,
    ):

        async def _register(paths):
            assert Path(paths[0].path).is_file()

        http.async_register_static_paths = _register
        yield js


def _changed(**values):
    data = json.loads(RAW)
    next(s for s in data["data"] if s["id"] == "199").update(values)
    return json.dumps(data)


async def _add(hass):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="199",
        title="Veszprém (HM)",
        data={"station_id": "199", "location": "Veszprém", "operator": "HM"},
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
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    key, selector = next(iter(result["data_schema"].schema.items()))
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
        result["flow_id"], {"station_id": "352"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Veszprém (KIM)"
    assert result["description"] == "reload"
    assert float(hass.states.get("sensor.veszprem_kim_hattersugarzas").state) == 72.3

    # A már felvett helyszín nem választható újra.
    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    options = next(iter(again["data_schema"].schema.values())).config["options"]
    assert "352" not in [o["value"] for o in options]


async def test_flow_offline(hass, aioclient_mock):
    aioclient_mock.clear_requests()
    aioclient_mock.get(DATA_URL, exc=ClientError("x"))
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert (result["type"], result["reason"]) == (FlowResultType.ABORT, "cannot_connect")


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
    _setup.assert_called_once_with(
        hass, f"/hattersugarzas/hattersugarzas-cards.js?v={VERSION}"
    )
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


@pytest.mark.parametrize(
    ("body", "value", "level", "measured"),
    [
        (_changed(lastMeasurement="321.5"), "321.5", "warning", "2026-12-28T06:50:00+00:00"),
        (_changed(lastMeasurement="812"), "812.0", "alert", "2026-12-28T06:50:00+00:00"),
        (_changed(lastMeasurementTime="2026-12-26 07:50:00"), "unavailable", "unavailable", "2026-12-26T06:50:00+00:00"),
        (_changed(lastMeasurement=None), "unavailable", "unavailable", "2026-12-28T06:50:00+00:00"),
        ("<html>karbantartás</html>", "unavailable", "unavailable", "unavailable"),
        (_changed(id="x"), "unavailable", "unavailable", "unavailable"),
    ],
)
async def test_updates(hass, freezer, aioclient_mock, body, value, level, measured):
    await _add(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(DATA_URL, text=body)
    freezer.tick(UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(VALUE).state == value
    assert hass.states.get("sensor.veszprem_hm_sugarzasi_szint").state == level
    assert hass.states.get("sensor.veszprem_hm_meres_idopontja").state == measured
