"""Home Assistant -tason testit (vaativat pytest-homeassistant-custom-component)."""

from pathlib import Path

import pytest
from freezegun.api import FrozenDateTimeFactory

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.antell_lounas.const import DOMAIN, MANUAL

FIXTURES = Path(__file__).parent / "fixtures"
BUFFET = (FIXTURES / "akavatalo_buffet.html").read_text(encoding="utf-8")
LIST = (FIXTURES / "round_specials.html").read_text(encoding="utf-8")
URL = "https://antell.fi/lounas/helsinki/akavatalo/"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations, hass, tmp_path):
    # Blueprint kirjoitetaan konfiguraatiokansioon: pidetään se testikohtaisena.
    hass.config.config_dir = str(tmp_path)
    yield


async def test_config_flow_select(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get("https://antell.fi/", text=LIST)
    aioclient_mock.get(URL, text=BUFFET)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"city": "helsinki"})
    assert result["step_id"] == "restaurant"
    assert result["description_placeholders"] == {"city": "Helsinki"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"restaurant": "helsinki/akavatalo"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Antell Akavatalo"
    assert result["data"]["restaurant"] == "helsinki/akavatalo"


async def test_config_flow_manual_invalid_then_ok(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get("https://antell.fi/", text=LIST)
    aioclient_mock.get(URL, text=BUFFET)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"city": MANUAL})
    assert result["step_id"] == "manual"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"restaurant": "https://example.com/x"})
    assert result["errors"] == {"base": "invalid_url"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"restaurant": URL})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_sensor_today_and_midnight(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-14 08:00:00+02:00")
    aioclient_mock.get(URL, text=BUFFET)
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="helsinki/akavatalo",
        data={"restaurant": "helsinki/akavatalo", "restaurant_name": "Antell Akavatalo"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    states = hass.states.async_all("sensor")
    assert len(states) == 1
    state = states[0]
    assert state.state == "Riistapyöryköitä, Lohipastaa, Itte tehtyjä kukkakaaliwingsejä, Pinaatti-parsakeittoa"
    assert state.attributes["price"] == "13,90 €"
    assert state.attributes["date"] == "2026-12-14"
    assert len(state.attributes["week_menu"]) == 2
    assert state.attributes["lunch_hours"] == "10.45 – 13.30"
    assert state.attributes["lunch_hours_week"][1]["days"] == "Pe"

    freezer.move_to("2026-12-15 00:00:06+02:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    state = hass.states.get(state.entity_id)
    assert state.state.startswith("Gochujang-kana")

    freezer.move_to("2026-12-19 12:00:00+02:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(state.entity_id).state == "Ei lounasta"


async def test_config_flow_menu_unreachable_goes_manual(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get("https://antell.fi/", status=503)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["step_id"] == "manual"


async def test_config_flow_duplicate_aborts(hass: HomeAssistant, aioclient_mock) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id="helsinki/akavatalo", data={"restaurant": "helsinki/akavatalo"}).add_to_hass(hass)
    aioclient_mock.get("https://antell.fi/", text=LIST)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"city": "helsinki"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"restaurant": "helsinki/akavatalo"})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def _setup_entry(hass, aioclient_mock):
    aioclient_mock.get(URL, text=BUFFET)
    entry = MockConfigEntry(domain=DOMAIN, unique_id="helsinki/akavatalo", data={"restaurant": "helsinki/akavatalo", "restaurant_name": "Antell Akavatalo"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_blueprint_installed_with_notification(hass: HomeAssistant, aioclient_mock) -> None:
    from custom_components.antell_lounas.blueprint import SOURCE

    from unittest.mock import patch

    with patch("custom_components.antell_lounas.blueprint.persistent_notification.async_create") as notify:
        await _setup_entry(hass, aioclient_mock)
    target = Path(hass.config.path("blueprints/automation/antell_lounas/lunch_notification.yaml"))
    assert target.read_bytes() == SOURCE.read_bytes()
    assert notify.call_count == 1
    assert "/config/blueprint/dashboard" in notify.call_args.args[1]


async def test_blueprint_user_edits_kept(hass: HomeAssistant, aioclient_mock) -> None:
    target = Path(hass.config.path("blueprints/automation/antell_lounas/lunch_notification.yaml"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# oma versio\n")
    await _setup_entry(hass, aioclient_mock)
    assert target.read_text() == "# oma versio\n"


async def test_blueprint_updated_when_unmodified(hass: HomeAssistant, aioclient_mock) -> None:
    import hashlib
    from custom_components.antell_lounas.blueprint import SOURCE

    target = Path(hass.config.path("blueprints/automation/antell_lounas/lunch_notification.yaml"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# vanha versio\n")
    (target.parent / ".antell_lounas_installed").write_text(hashlib.sha256(b"# vanha versio\n").hexdigest())
    await _setup_entry(hass, aioclient_mock)
    assert target.read_bytes() == SOURCE.read_bytes()


def test_bundled_blueprint_matches_repo_copy() -> None:
    root = Path(__file__).parents[1]
    bundled = root / "custom_components/antell_lounas/blueprints/lunch_notification.yaml"
    published = root / "blueprints/automation/antell_lounas/lunch_notification.yaml"
    assert bundled.read_bytes() == published.read_bytes()


async def test_card_registered(hass: HomeAssistant) -> None:
    from unittest.mock import AsyncMock, MagicMock, patch

    from custom_components.antell_lounas.frontend import CARD_PATH, CARD_URL, async_register_card

    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with patch("homeassistant.components.frontend.add_extra_js_url") as add_js:
        await async_register_card(hass)
    paths = hass.http.async_register_static_paths.call_args.args[0]
    assert paths[0].url_path == "/antell_lounas/antell-lounas-card.js"
    assert paths[0].path == str(CARD_PATH) and CARD_PATH.exists()
    add_js.assert_called_once_with(hass, CARD_URL)
    assert CARD_URL.startswith("/antell_lounas/antell-lounas-card.js?v=")
