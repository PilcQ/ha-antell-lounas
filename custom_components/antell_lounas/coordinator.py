"""Datakoordinaattori: hakee viikon lounaslistan säännöllisesti."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import AntellApiError, AntellClient
from .const import CONF_RESTAURANT, DOMAIN, UPDATE_INTERVAL
from .parser import AntellParseError, WeekMenu

_LOGGER = logging.getLogger(__name__)


class AntellCoordinator(DataUpdateCoordinator[WeekMenu]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: AntellClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} {entry.data[CONF_RESTAURANT]}",
            update_interval=UPDATE_INTERVAL,
            config_entry=entry,
        )
        self.client = client
        self.restaurant = entry.data[CONF_RESTAURANT]

    async def _async_update_data(self) -> WeekMenu:
        try:
            return await self.client.week_menu(self.restaurant)
        except (AntellApiError, AntellParseError) as err:
            raise UpdateFailed(str(err)) from err
