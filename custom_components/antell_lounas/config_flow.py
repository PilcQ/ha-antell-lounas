"""Asetusvirta: ensin kaupunki, sitten sen ravintola."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import AntellApiError, AntellClient
from .const import CONF_CITY, CONF_RESTAURANT, CONF_RESTAURANT_NAME, DOMAIN, MANUAL
from .parser import AntellParseError, normalize_restaurant

EXAMPLE_URL = "https://antell.fi/lounas/helsinki/akavatalo/"


def _dropdown(options: list[SelectOptionDict]) -> SelectSelector:
    return SelectSelector(SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN))


class AntellConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._cities: dict[str, dict] = {}
        self._city: str | None = None

    def _client(self) -> AntellClient:
        return AntellClient(async_get_clientsession(self.hass))

    def _restaurant_name(self, key: str) -> str | None:
        for city in self._cities.values():
            if key in city["restaurants"]:
                return city["restaurants"][key]
        return None

    async def _create(self, key: str, errors: dict[str, str]) -> ConfigFlowResult | None:
        await self.async_set_unique_id(key)
        self._abort_if_unique_id_configured()
        try:
            menu = await self._client().week_menu(key)
        except AntellApiError:
            errors["base"] = "cannot_connect"
            return None
        except AntellParseError:
            errors["base"] = "no_menu"
            return None
        name = self._restaurant_name(key) or menu.restaurant or key
        return self.async_create_entry(
            title=name, data={CONF_RESTAURANT: key, CONF_RESTAURANT_NAME: name}
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Vaihe 1: kaupunki."""
        if not self._cities:
            try:
                self._cities = await self._client().cities()
            except AntellApiError:
                self._cities = {}
        if not self._cities:
            # Valikkoa ei saatu luettua: pyydetään sivun osoite suoraan.
            return await self.async_step_manual()

        if user_input is not None:
            if user_input[CONF_CITY] == MANUAL:
                return await self.async_step_manual()
            self._city = user_input[CONF_CITY]
            return await self.async_step_restaurant()

        options = [
            SelectOptionDict(value=slug, label=f"{city['name']} ({len(city['restaurants'])})")
            for slug, city in self._cities.items()
        ]
        options.append(SelectOptionDict(value=MANUAL, label="Muu / Other (URL)"))
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_CITY): _dropdown(options)}),
        )

    async def async_step_restaurant(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Vaihe 2: valitun kaupungin ravintola."""
        errors: dict[str, str] = {}
        city = self._cities[self._city]
        if user_input is not None:
            if result := await self._create(user_input[CONF_RESTAURANT], errors):
                return result

        options = [SelectOptionDict(value=k, label=v) for k, v in city["restaurants"].items()]
        return self.async_show_form(
            step_id="restaurant",
            data_schema=vol.Schema(
                {vol.Required(CONF_RESTAURANT): _dropdown(options)}
            ),
            description_placeholders={"city": city["name"]},
            errors=errors,
        )

    async def async_step_manual(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Varapolku: ravintolan sivun osoite."""
        errors: dict[str, str] = {}
        if user_input is not None:
            key = normalize_restaurant(user_input[CONF_RESTAURANT])
            if key is None:
                errors["base"] = "invalid_url"
            elif result := await self._create(key, errors):
                return result
        return self.async_show_form(
            step_id="manual",
            data_schema=vol.Schema({vol.Required(CONF_RESTAURANT): str}),
            description_placeholders={"example": EXAMPLE_URL},
            errors=errors,
        )
