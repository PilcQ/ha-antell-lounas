"""Lounaskortin (Lovelace) jakelu integraation mukana.

Kortti tarjoillaan integraation omasta kansiosta ja lisätään käyttöliittymän
ladattaviin moduuleihin, joten käyttäjän ei tarvitse lisätä resurssia itse.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

CARD_FILE = "antell-lounas-card.js"
URL_BASE = "/antell_lounas"
CARD_PATH = Path(__file__).parent / CARD_FILE
_VERSION = json.loads((Path(__file__).parents[1] / "manifest.json").read_text())["version"]
CARD_URL = f"{URL_BASE}/{CARD_FILE}?v={_VERSION}"


async def async_register_card(hass: HomeAssistant) -> None:
    if getattr(hass, "http", None) is None:
        # Ei web-palvelinta (esim. testit): ei mitään rekisteröitävää.
        return
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(f"{URL_BASE}/{CARD_FILE}", str(CARD_PATH), True)]
        )
    except RuntimeError:
        # Polku on jo rekisteröity (integraation uudelleenlataus).
        _LOGGER.debug("Lounaskortin polku on jo rekisteröity")
    add_extra_js_url(hass, CARD_URL)
