"""HTTP-haku antell.fi:stä."""

from __future__ import annotations

import aiohttp

from .const import USER_AGENT
from .parser import BASE_URL, WeekMenu, parse_cities, parse_menu_html, restaurant_url


class AntellApiError(Exception):
    """Haku epäonnistui."""


class AntellClient:
    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _get(self, url: str) -> str:
        try:
            async with self._session.get(
                url,
                headers={"User-Agent": USER_AGENT, "Accept-Language": "fi"},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                if resp.status != 200:
                    raise AntellApiError(f"{url} palautti HTTP {resp.status}")
                return await resp.text()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise AntellApiError(f"{url}: {err}") from err

    async def cities(self) -> dict[str, dict]:
        """Kaupungit ja niiden ravintolat Antellin etusivun valikosta."""
        return parse_cities(await self._get(f"{BASE_URL}/"))

    async def week_menu(self, restaurant: str) -> WeekMenu:
        return parse_menu_html(await self._get(restaurant_url(restaurant)))
