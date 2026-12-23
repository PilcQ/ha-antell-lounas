"""Home Assistant -tason testit (vaativat pytest-homeassistant-custom-component)."""

import json
from pathlib import Path

import pytest
from freezegun.api import FrozenDateTimeFactory

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.antell_lounas.const import DOMAIN, MANUAL
from custom_components.antell_lounas.diagnostics import async_get_config_entry_diagnostics
from custom_components.antell_lounas.parser import parse_cities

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


# (kaupunki, ravintolan avain, nimi) jokaisesta valikon ravintolasta
RESTAURANTS = [
    (city, key, name)
    for city, data in parse_cities(LIST).items()
    for key, name in data["restaurants"].items()
]


async def _setup_entry(hass, aioclient_mock):
    aioclient_mock.get(URL, text=BUFFET)
    entry = MockConfigEntry(domain=DOMAIN, unique_id="helsinki/akavatalo", data={"restaurant": "helsinki/akavatalo", "restaurant_name": "Antell Akavatalo"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_blueprint_installed_with_notification(hass: HomeAssistant, aioclient_mock) -> None:
    from custom_components.antell_lounas.blueprint import FAVORITE_SOURCE, SOURCE

    from unittest.mock import patch

    with patch("custom_components.antell_lounas.blueprint.persistent_notification.async_create") as notify:
        await _setup_entry(hass, aioclient_mock)
    target_dir = Path(hass.config.path("blueprints/automation/antell_lounas"))
    for source in (SOURCE, FAVORITE_SOURCE):
        assert (target_dir / source.name).read_bytes() == source.read_bytes()
    assert notify.call_count == 2
    assert len({call.kwargs["notification_id"] for call in notify.call_args_list}) == 2
    for call in notify.call_args_list:
        assert "/config/blueprint/dashboard" in call.args[1]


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
    bundled = {p.name: p.read_bytes() for p in (root / "custom_components/antell_lounas/blueprints").iterdir()}
    published = {p.name: p.read_bytes() for p in (root / "blueprints/automation/antell_lounas").iterdir()}
    assert set(bundled) == {"lunch_notification.yaml", "favorite_dish.yaml"}
    assert bundled == published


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


async def test_reconfigure_keeps_entity_id(hass: HomeAssistant, aioclient_mock) -> None:
    entry = await _setup_entry(hass, aioclient_mock)
    registry = er.async_get(hass)
    (before,) = er.async_entries_for_config_entry(registry, entry.entry_id)
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    cities = RESTAURANTS
    city, new_key, new_name = next(
        (city, key, name) for city, key, name in cities if key != "helsinki/akavatalo"
    )
    aioclient_mock.get("https://antell.fi/", text=LIST)
    aioclient_mock.get(f"https://antell.fi/lounas/{new_key}/", text=BUFFET)

    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"city": city})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"restaurant": new_key})
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"
    assert hass.config_entries.async_entries(DOMAIN) == [entry]
    assert entry.state is config_entries.ConfigEntryState.LOADED
    assert entry.unique_id == new_key and entry.title == new_name
    assert dict(entry.data) == {"restaurant": new_key, "restaurant_name": new_name}
    (after,) = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert after.entity_id == before.entity_id and after.unique_id == f"{new_key}_today"
    (moved,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert moved.id == device.id and moved.name == new_name
    assert hass.states.get(after.entity_id).attributes["url"] == f"https://antell.fi/lounas/{new_key}/"


async def test_reconfigure_same_and_taken(hass: HomeAssistant, aioclient_mock) -> None:
    entry = await _setup_entry(hass, aioclient_mock)
    aioclient_mock.get("https://antell.fi/", text=LIST)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"city": "helsinki"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"restaurant": "helsinki/akavatalo"})
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"

    city, taken, _ = next(c for c in RESTAURANTS if c[1] != "helsinki/akavatalo")
    MockConfigEntry(domain=DOMAIN, unique_id=taken, data={"restaurant": taken}).add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"city": city})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"restaurant": taken})
    assert result["reason"] == "already_configured"
    assert entry.unique_id == "helsinki/akavatalo"


async def test_diagnostics(hass: HomeAssistant, aioclient_mock) -> None:
    entry = await _setup_entry(hass, aioclient_mock)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["restaurant"] == "helsinki/akavatalo"
    assert result["last_error"] is None and len(result["days"]) == 2
    json.dumps(result)


def test_translations_have_the_same_keys() -> None:
    def keys(value, prefix=""):
        if not isinstance(value, dict):
            return {prefix}
        return {k for name, item in value.items() for k in keys(item, f"{prefix}.{name}")}

    folder = Path(__file__).parent.parent / "custom_components" / DOMAIN / "translations"
    english, finnish = (keys(json.loads((folder / f"{x}.json").read_text(encoding="utf-8"))) for x in ("en", "fi"))
    assert english == finnish
