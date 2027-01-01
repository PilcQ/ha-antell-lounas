"""Haun häiriöt: mikään niistä ei saa jumittaa Home Assistantia eikä piilottaa voimassa olevaa listaa."""

from pathlib import Path

import pytest
from homeassistant import config_entries
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.antell_lounas.const import DOMAIN, RETRY_INTERVAL, UPDATE_INTERVAL

BUFFET = (Path(__file__).parent / "fixtures" / "akavatalo_buffet.html").read_text(encoding="utf-8")
URL = "https://antell.fi/lounas/helsinki/akavatalo/"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations, hass, tmp_path):
    hass.config.config_dir = str(tmp_path)
    yield


@pytest.fixture
async def entry(hass, aioclient_mock, freezer):
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-14 08:00:00+02:00")
    aioclient_mock.get(URL, text=BUFFET)
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="helsinki/akavatalo", data={"restaurant": "helsinki/akavatalo"}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _refresh(hass, entry, aioclient_mock, **response):
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, **response)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    return hass.states.async_all("sensor")[0].state


@pytest.mark.parametrize("response", [{"exc": TimeoutError()}, {"status": 503}, {"text": "<html></html>"}])
async def test_failed_update_keeps_this_weeks_menu(hass, entry, aioclient_mock, response) -> None:
    assert (await _refresh(hass, entry, aioclient_mock, **response)).startswith("Riistapyöryköitä")
    assert entry.runtime_data.last_update_success is False


async def test_old_menu_is_not_shown_next_week(hass, entry, aioclient_mock, freezer) -> None:
    await _refresh(hass, entry, aioclient_mock, exc=TimeoutError())
    freezer.move_to("2026-12-20 12:00:00+02:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.async_all("sensor")[0].state == "Ei lounasta"
    freezer.move_to("2026-12-21 00:00:06+02:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.async_all("sensor")[0].state == "unavailable"


async def test_connection_failure_is_retried_sooner(hass, entry, aioclient_mock) -> None:
    coordinator = entry.runtime_data
    await _refresh(hass, entry, aioclient_mock, exc=TimeoutError())
    assert coordinator.update_interval == RETRY_INTERVAL
    await _refresh(hass, entry, aioclient_mock, text=BUFFET)
    assert coordinator.update_interval == UPDATE_INTERVAL
    # Muuttunut sivu ei korjaannu tiheämmällä haulla.
    await _refresh(hass, entry, aioclient_mock, text="<html></html>")
    assert coordinator.update_interval == UPDATE_INTERVAL


@pytest.mark.parametrize(
    ("response", "error"),
    [
        ({"text": BUFFET.replace("18.12.2026", "31.2.2026")}, "no_menu"),
        ({"text": BUFFET, "headers": {"Content-Type": "text/html; charset=ei-ole"}}, "cannot_connect"),
    ],
)
async def test_config_flow_survives_a_broken_page(hass, aioclient_mock, response, error) -> None:
    aioclient_mock.get("https://antell.fi/", status=503)
    aioclient_mock.get(URL, **response)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"restaurant": URL})
    assert result["errors"] == {"base": error}
