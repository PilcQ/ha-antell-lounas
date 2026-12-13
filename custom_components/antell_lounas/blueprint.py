"""Asentaa lounasilmoitus-blueprintin Home Assistantin blueprints-kansioon.

HACS ei asenna blueprinttejä, joten integraatio kopioi omansa
config/blueprints/automation/antell_lounas/-kansioon ensimmäisellä
käynnistyskerralla. Olemassa olevaa tiedostoa ei ylikirjoiteta, jos
käyttäjä on muokannut sitä.
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
import shutil

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

BLUEPRINT_NAME = "lunch_notification.yaml"
SOURCE = Path(__file__).parent / "blueprints" / BLUEPRINT_NAME
NOTIFICATION_ID = f"{DOMAIN}_blueprint"
HASH_FILE = ".antell_lounas_installed"


def _target_dir(hass: HomeAssistant) -> Path:
    return Path(hass.config.path("blueprints", "automation", DOMAIN))


def _install(target_dir: Path) -> str:
    """Palauttaa "installed", "updated" tai "unchanged"."""
    target = target_dir / BLUEPRINT_NAME
    marker = target_dir / HASH_FILE
    source_bytes = SOURCE.read_bytes()
    source_hash = hashlib.sha256(source_bytes).hexdigest()

    if not target.exists():
        target_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE, target)
        marker.write_text(source_hash)
        return "installed"

    current_hash = hashlib.sha256(target.read_bytes()).hexdigest()
    if current_hash == source_hash:
        return "unchanged"
    # Päivitetään vain, jos tiedosto on sama, jonka itse asensimme aiemmin.
    if marker.exists() and marker.read_text().strip() == current_hash:
        shutil.copyfile(SOURCE, target)
        marker.write_text(source_hash)
        return "updated"
    return "unchanged"


async def async_install_blueprint(hass: HomeAssistant) -> None:
    try:
        result = await hass.async_add_executor_job(_install, _target_dir(hass))
    except OSError as err:
        _LOGGER.warning("Blueprintin asennus epäonnistui: %s", err)
        return
    if result == "installed":
        persistent_notification.async_create(
            hass,
            "Antell lounaslista asensi automaatiopohjan **Antell – päivän lounas "
            "ilmoituksena**. Se lähettää valittuna kellonaikana ilmoituksen päivän "
            "lounaasta, kun olet valitulla alueella.\n\n"
            "Ota se käyttöön: [Asetukset → Automaatiot → Blueprintit]"
            "(/config/blueprint/dashboard) → *Antell – päivän lounas ilmoituksena* "
            "→ Luo automaatio.",
            title="Antell: lounasilmoitus",
            notification_id=NOTIFICATION_ID,
        )
