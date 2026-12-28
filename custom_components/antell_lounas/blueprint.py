"""Asentaa integraation blueprintit Home Assistantin blueprints-kansioon.

HACS ei asenna blueprinttejä, joten integraatio kopioi ne
config/blueprints/automation/antell_lounas/-kansioon ensimmäisellä
käynnistyskerralla. Olemassa olevaa tiedostoa ei ylikirjoiteta, jos
käyttäjä on muokannut sitä, eikä käyttäjän poistamaa tiedostoa palauteta.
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

SOURCE_DIR = Path(__file__).parent / "blueprints"
SOURCE = SOURCE_DIR / "lunch_notification.yaml"
FAVORITE_SOURCE = SOURCE_DIR / "favorite_dish.yaml"

# Blueprint -> (tiedosto, johon asennetun version tiiviste tallennetaan, ilmoituksen id, otsikko, teksti)
BLUEPRINTS = {
    SOURCE: (
        ".antell_lounas_installed",
        f"{DOMAIN}_blueprint",
        "Antell: lounasilmoitus",
        "Antell lounaslista asensi automaatiopohjan **Antell – päivän lounas "
        "ilmoituksena**. Se lähettää valittuna kellonaikana ilmoituksen päivän "
        "lounaasta, kun olet valitulla alueella.\n\n"
        "Ota se käyttöön: [Asetukset → Automaatiot → Blueprintit]"
        "(/config/blueprint/dashboard) → *Antell – päivän lounas ilmoituksena* "
        "→ Luo automaatio.",
    ),
    FAVORITE_SOURCE: (
        ".antell_lounas_favorite_installed",
        f"{DOMAIN}_favorite_blueprint",
        "Antell: lempiruokahälytys",
        "Antell lounaslista asensi automaatiopohjan **Antell – lempiruoka "
        "listalla**. Se lähettää ilmoituksen, kun jokin lempiruoistasi on "
        "lounaslistalla.\n\n"
        "Ota se käyttöön: [Asetukset → Automaatiot → Blueprintit]"
        "(/config/blueprint/dashboard) → *Antell – lempiruoka listalla* "
        "→ Luo automaatio.",
    ),
}


def _target_dir(hass: HomeAssistant) -> Path:
    return Path(hass.config.path("blueprints", "automation", DOMAIN))


def _install(source: Path, target_dir: Path, hash_file: str) -> str:
    """Palauttaa "installed", "updated" tai "unchanged"."""
    target = target_dir / source.name
    marker = target_dir / hash_file
    source_bytes = source.read_bytes()
    source_hash = hashlib.sha256(source_bytes).hexdigest()

    if not target.exists():
        # Merkkitiedosto kertoo, että pohja on jo asennettu kerran: käyttäjä on poistanut sen.
        if marker.exists():
            return "unchanged"
        target_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        marker.write_text(source_hash)
        return "installed"

    current_hash = hashlib.sha256(target.read_bytes()).hexdigest()
    if current_hash == source_hash:
        return "unchanged"
    # Päivitetään vain, jos tiedosto on sama, jonka itse asensimme aiemmin.
    if marker.exists() and marker.read_text().strip() == current_hash:
        shutil.copyfile(source, target)
        marker.write_text(source_hash)
        return "updated"
    return "unchanged"


async def async_install_blueprints(hass: HomeAssistant) -> None:
    for source, (hash_file, notification_id, title, message) in BLUEPRINTS.items():
        try:
            result = await hass.async_add_executor_job(
                _install, source, _target_dir(hass), hash_file
            )
        except OSError as err:
            _LOGGER.warning("Blueprintin %s asennus epäonnistui: %s", source.name, err)
            continue
        if result == "installed":
            persistent_notification.async_create(
                hass, message, title=title, notification_id=notification_id
            )
