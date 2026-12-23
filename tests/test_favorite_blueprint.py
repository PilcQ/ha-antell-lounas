"""Lempiruokahälytyksen blueprintin testit."""

from pathlib import Path
import shutil

import pytest

from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

BLUEPRINT = Path(__file__).parents[1] / "blueprints" / "automation" / "antell_lounas" / "favorite_dish.yaml"


def _day(date, *dishes):
    return {"date": date, "groups": [{"name": "Pääruoaksi", "dishes": [{"name": n, "diets": []} for n in dishes]}]}


MENUS = {
    "sensor.akavatalo": {
        "restaurant": "Antell Akavatalo",
        "url": "https://antell.fi/lounas/helsinki/akavatalo/",
        "week_menu": [
            _day("2026-12-14", "Kermaista Lohikeittoa", "Lihapyöryköitä"),
            _day("2026-12-15", "O'Haran \"tulinen\" kana"),
        ],
    },
    "sensor.round": {
        "restaurant": "Antell Round",
        "url": "https://antell.fi/lounas/kuopio/round/",
        "week_menu": [_day("2026-12-14", "Lohikeitto", "Riisiä")],
    },
}


async def _run(hass, freezer, tmp_path, favorites, sensors=("sensor.akavatalo",), day="today"):
    hass.config.config_dir = str(tmp_path)
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-14 08:00:00+02:00")
    dest = tmp_path / "blueprints/automation/antell_lounas"
    dest.mkdir(parents=True)
    shutil.copy(BLUEPRINT, dest)
    for entity_id, attrs in MENUS.items():
        hass.states.async_set(entity_id, "x", attrs)
    calls = async_mock_service(hass, "notify", "puhelin")
    assert await async_setup_component(hass, "automation", {"automation": {
        "use_blueprint": {
            "path": "antell_lounas/favorite_dish.yaml",
            "input": {
                "lunch_sensors": list(sensors),
                "favorites": favorites,
                "check_day": day,
                "notify_action": "notify.puhelin",
            },
        }
    }})
    await hass.async_block_till_done()
    freezer.move_to("2026-12-14 09:00:01+02:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await hass.services.async_call("automation", "turn_off", {"entity_id": "all"}, blocking=True)
    return calls


async def test_notifies_about_favorite(hass, freezer, tmp_path):
    (call,) = await _run(hass, freezer, tmp_path, ["LOHIKEI "])
    assert call.data["title"] == "Lempiruokaa tänään!"
    assert call.data["message"] == "Antell Akavatalo: Kermaista Lohikeittoa"
    assert call.data["data"]["url"] == MENUS["sensor.akavatalo"]["url"]


async def test_many_restaurants_and_dishes(hass, freezer, tmp_path):
    (call,) = await _run(hass, freezer, tmp_path, ["lohikei", "pyöryk"], sensors=MENUS)
    assert call.data["message"] == (
        "Antell Akavatalo: Kermaista Lohikeittoa, Lihapyöryköitä\nAntell Round: Lohikeitto"
    )


async def test_next_day_and_quotes(hass, freezer, tmp_path):
    (call,) = await _run(hass, freezer, tmp_path, ["kana"], day="tomorrow")
    assert call.data["title"] == "Lempiruokaa huomenna!"
    assert call.data["message"] == "Antell Akavatalo: O'Haran \"tulinen\" kana"


@pytest.mark.parametrize("favorites", [["pizza"], ["", "  "], []])
async def test_no_notification_without_match(hass, freezer, tmp_path, favorites):
    assert await _run(hass, freezer, tmp_path, favorites) == []


async def test_missing_sensor_is_ignored(hass, freezer, tmp_path):
    (call,) = await _run(hass, freezer, tmp_path, ["lohi"], sensors=["sensor.poistettu", "sensor.round"])
    assert call.data["message"] == "Antell Round: Lohikeitto"
