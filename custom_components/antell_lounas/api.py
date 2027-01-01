"""HTTP-haku antell.fi:stä."""

from __future__ import annotations

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import TIMEOUT, USER_AGENT
from .parser import BASE_URL, WeekMenu, parse_cities, parse_menu_html, restaurant_url


class AntellApiError(Exception):
    """Haku epäonnistui."""


class AntellClient:
    """Hakee sivut ja jäsentää ne.

    Jäsennys on hidasta, joten se ajetaan aina säikeessä eikä tapahtumasilmukassa.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._session = async_get_clientsession(hass)

    async def _get(self, url: str) -> str:
        try:
            async with self._session.get(
                url,
                headers={"User-Agent": USER_AGENT, "Accept-Language": "fi"},
                timeout=aiohttp.ClientTimeout(total=TIMEOUT),
            ) as resp:
                if resp.status != 200:
                    raise AntellApiError(f"antell.fi palautti HTTP {resp.status}")
                body = await resp.read()
                return await self._hass.async_add_executor_job(
                    body.decode, resp.charset or "utf-8"
                )
        except (aiohttp.ClientError, TimeoutError, LookupError, ValueError) as err:
            raise AntellApiError(f"antell.fi: {type(err).__name__}") from None

    async def cities(self) -> dict[str, dict]:
        """Kaupungit ja niiden ravintolat Antellin etusivun valikosta."""
        html = await self._get(f"{BASE_URL}/")
        return await self._hass.async_add_executor_job(parse_cities, html)

    async def week_menu(self, restaurant: str) -> WeekMenu:
        html = await self._get(restaurant_url(restaurant))
        return await self._hass.async_add_executor_job(parse_menu_html, html)
