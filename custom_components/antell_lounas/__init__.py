"""Antell lounaslista -integraatio Home Assistantiin."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import AntellClient
from .blueprint import async_install_blueprint
from .const import DOMAIN
from .coordinator import AntellCoordinator
from .frontend import async_register_card

PLATFORMS = [Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type AntellConfigEntry = ConfigEntry[AntellCoordinator]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Rekisteröi lounaskortin käyttöliittymään."""
    await async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: AntellConfigEntry) -> bool:
    coordinator = AntellCoordinator(hass, entry, AntellClient(async_get_clientsession(hass)))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_install_blueprint(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AntellConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
