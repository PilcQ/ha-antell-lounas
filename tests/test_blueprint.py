"""Lounasilmoitus-blueprintin testit."""

from pathlib import Path
import shutil
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from custom_components.antell_lounas.blueprint import BLUEPRINTS, async_install_blueprints

BLUEPRINT = Path(__file__).parents[1] / "blueprints" / "automation" / "antell_lounas" / "lunch_notification.yaml"

ATTRS = {
    "restaurant": "Antell Akavatalo",
    "price": "13,90 €",
    "url": "https://antell.fi/lounas/helsinki/akavatalo/",
    "main_dishes": ["Riistapyöryköitä", "Lohipastaa"],
    "groups": [
        {"name": "Pääruoaksi", "price": None, "dishes": [
            {"name": "Riistapyöryköitä", "diets": ["A", "L", "M"]},
            {"name": "Lohipastaa", "diets": ["A", "L"]},
        ]},
        {"name": "Jälkiruoaksi", "price": None, "dishes": [{"name": "Kuningatarrahkaa", "diets": []}]},
    ],
}


async def _setup(hass: HomeAssistant, freezer: FrozenDateTimeFactory, in_zone: list[str], attrs=ATTRS, side=False):
    hass.config.config_dir = str(Path(__import__("tempfile").mkdtemp()))
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-14 10:00:00+02:00")
    dest = Path(hass.config.path("blueprints/automation/antell_lounas"))
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy(BLUEPRINT, dest / BLUEPRINT.name)
    hass.states.async_set("sensor.antell_akavatalo_lounas_tanaan", "Riistapyöryköitä, Lohipastaa", attrs)
    hass.states.async_set("zone.tyo", "1", {"persons": in_zone})
    calls = async_mock_service(hass, "notify", "mobile_app_puhelin")
    assert await async_setup_component(hass, "automation", {"automation": {
        "use_blueprint": {
            "path": "antell_lounas/lunch_notification.yaml",
            "input": {
                "lunch_sensor": "sensor.antell_akavatalo_lounas_tanaan",
                "persons": ["person.jukka"],
                "zone": "zone.tyo",
                "notify_action": "notify.mobile_app_puhelin",
                "show_side_dishes": side,
            },
        }
    }})
    await hass.async_block_till_done()
    freezer.move_to("2026-12-14 11:00:01+02:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    # Pysäytetään automaatio, ettei seuraavan päivän ajastin jää päälle testin jälkeen.
    await hass.services.async_call("automation", "turn_off", {"entity_id": "all"}, blocking=True)
    return calls


async def test_notifies_when_in_zone(hass, freezer):
    calls = await _setup(hass, freezer, ["person.jukka"])
    assert len(calls) == 1
    data = calls[0].data
    assert data["title"] == "Lounas tänään – Antell Akavatalo"
    assert data["message"] == "• Riistapyöryköitä\n• Lohipastaa\nHinta: 13,90 €"
    assert data["data"]["url"] == ATTRS["url"]


async def test_side_dishes(hass, freezer):
    calls = await _setup(hass, freezer, ["person.jukka"], side=True)
    msg = calls[0].data["message"]
    assert "Pääruoaksi:\n• Riistapyöryköitä (A, L, M)\n• Lohipastaa (A, L)" in msg
    assert "Jälkiruoaksi:\n• Kuningatarrahkaa" in msg
    assert msg.endswith("Hinta: 13,90 €")


async def test_no_notification_outside_zone(hass, freezer):
    assert len(await _setup(hass, freezer, ["person.joku_muu"])) == 0


async def test_no_notification_without_lunch(hass, freezer):
    attrs = {**ATTRS, "main_dishes": [], "groups": []}
    assert len(await _setup(hass, freezer, ["person.jukka"], attrs=attrs)) == 0


@pytest.fixture
def install_dir(hass, tmp_path) -> Path:
    hass.config.config_dir = str(tmp_path)
    return Path(hass.config.path("blueprints/automation/antell_lounas"))


async def _install(hass: HomeAssistant) -> int:
    """Ajaa asennuksen kuten käynnistyksessä ja palauttaa ilmoitusten määrän."""
    with patch("custom_components.antell_lounas.blueprint.persistent_notification.async_create") as notify:
        await async_install_blueprints(hass)
    return notify.call_count


async def test_first_install_copies_blueprints(hass, install_dir):
    assert await _install(hass) == len(BLUEPRINTS)
    for source in BLUEPRINTS:
        assert (install_dir / source.name).read_bytes() == source.read_bytes()


@pytest.mark.parametrize("deleted", BLUEPRINTS, ids=lambda source: source.stem)
async def test_deleted_blueprint_is_not_copied_again(hass, install_dir, deleted):
    await _install(hass)
    (install_dir / deleted.name).unlink()

    assert await _install(hass) == 0
    assert not (install_dir / deleted.name).exists()
    for source in BLUEPRINTS:
        if source != deleted:
            assert (install_dir / source.name).read_bytes() == source.read_bytes()
