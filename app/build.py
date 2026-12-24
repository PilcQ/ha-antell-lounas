"""Kokoaa puhelinsovelluksen julkaistavaksi kansioon app/dist/.

Sovellus käyttää samaa jäsennintä (parser.py) ja samaa lounaskorttia
(antell-lounas-card.js) kuin Home Assistant -integraatio. Kun niitä korjataan
integraatiossa, korjaus tulee sovellukseen seuraavassa julkaisussa.

Ajo: python app/build.py   (tarvitsee beautifulsoup4:n)

Ympäristömuuttujat:
  SITE_URL  julkaistun sovelluksen osoite. Jos ravintolan sivua ei saada,
            sen edellinen lista luetaan sieltä.
  OFFLINE=1 ei verkkohakuja (testit ja ulkoasun kokeilu).
"""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
from http.client import HTTPException
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
COMPONENT = ROOT / "custom_components" / "antell_lounas"
PUBLIC = Path(__file__).resolve().parent / "public"
OUT = Path(__file__).resolve().parent / "dist"
COORDINATES = Path(__file__).resolve().parent / "coordinates.json"
CARD = COMPONENT / "frontend" / "antell-lounas-card.js"

DELAY = 1.0  # sekuntia ravintolasivujen välissä, ettei antell.fi kuormitu
TIMEOUT = 30
GIVE_UP_AFTER = 3  # näin monen peräkkäisen yhteysvirheen jälkeen antell.fi:tä ei enää yritetä


def _load_parser():
    """Lataa parser.py suoraan, ilman integraation __init__.py:tä (joka tarvitsee Home Assistantin)."""
    spec = importlib.util.spec_from_file_location("antell_parser", COMPONENT / "parser.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclassit tarvitsevat moduulin rekisteriin
    spec.loader.exec_module(module)
    return module


parser = _load_parser()


def version() -> str:
    return json.loads((COMPONENT / "manifest.json").read_text())["version"]


def user_agent() -> str:
    return f"AntellLounas-App/{version()} (+https://github.com/PilcQ/ha-antell-lounas)"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent(), "Accept-Language": "fi"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 (vain https-osoitteita)
        return resp.read().decode(resp.headers.get_content_charset() or "utf-8")


class AntellSite:
    """Hakee antell.fi:n sivuja ja luovuttaa, kun yhteyttä ei saada.

    Ilman tätä jokainen ravintola odottaisi aikakatkaisua erikseen, ja julkaisu kestäisi lähes 20 minuuttia.
    Virhesivu (esim. 404) ei ole yhteysvirhe: palvelin vastasi, joten muita ravintoloita kannattaa yrittää.
    """

    def __init__(self, get) -> None:
        self._get = get
        self._failures = 0

    @property
    def down(self) -> bool:
        return self._failures >= GIVE_UP_AFTER

    def get(self, url: str) -> str:
        if self.down:
            raise ConnectionError("antell.fi ei vastaa, ei yritetä")
        try:
            text = self._get(url)
        except urllib.error.HTTPError:
            self._failures = 0
            raise
        except (OSError, HTTPException):
            self._failures += 1
            if self.down:
                print(f"::warning::antell.fi ei vastannut {GIVE_UP_AFTER} kertaa peräkkäin: loput listat otetaan edellisestä julkaisusta.")
            raise
        self._failures = 0
        return text


def fetch_json(url: str, get=None) -> dict | None:
    try:
        return json.loads((get or fetch)(url))
    except (OSError, HTTPException, ValueError) as err:
        print(f"::warning::{url}: {err}")
        return None


def menu_path(key: str) -> str:
    """Ravintolan tiedosto: "helsinki/akavatalo" -> "data/helsinki/akavatalo.json"."""
    return f"data/{key}.json"


def menu_data(key: str, week, now: datetime) -> dict:
    """Samat tiedot, jotka integraation sensori antaa kortille attribuutteina."""
    return {
        "key": key,
        "updated": now.isoformat(timespec="seconds"),
        "restaurant": week.restaurant,
        "url": parser.restaurant_url(key),
        "week": week.week_title,
        "week_menu": [d.as_dict() for d in week.days],
        "lunch_hours_week": week.lunch_hours,
    }


def restaurant_index(cities: dict, now: datetime) -> dict:
    return {
        "updated": now.isoformat(timespec="seconds"),
        "cities": [
            {
                "id": city_id,
                "name": city["name"],
                "restaurants": [{"id": k, "name": n} for k, n in city["restaurants"].items()],
            }
            for city_id, city in cities.items()
        ],
    }


def add_coordinates(index: dict) -> list[str]:
    """Lisää ravintoloiden sijainnit "Lähin ravintola" -valintaa varten. Palauttaa ne, joiden sijainti puuttuu."""
    places = json.loads(COORDINATES.read_text())
    missing = []
    for city in index["cities"]:
        for r in city["restaurants"]:
            if place := places.get(r["id"]):
                r["lat"], r["lon"] = place
            else:
                missing.append(r["id"])
    return missing


def build_id(files: dict[str, str]) -> str:
    """Julkaisun tunniste sovelluksen tiedostojen sisällöstä. Ei muutu, kun vain listat päivittyvät."""
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(name.encode())
        digest.update(files[name].encode())
    return digest.hexdigest()[:8]


def version_assets(files: dict[str, str]) -> dict[str, str]:
    """Lisää tyylien ja koodin osoitteisiin julkaisun tunnisteen (style.css?v=ab12cd34).

    GitHub Pages sallii selaimen käyttää tiedostoa 10 minuuttia kysymättä: ilman
    tunnistetta uusi index.html voisi saada rinnalleen vanhan tyylin tai koodin.
    Service workerin osoite pysyy samana, jotta selain löytää sen päivitykset.
    """
    v = build_id(files)
    pattern = re.compile(r"""(["'])((?:\./)?[\w-]+\.(?:js|css))\1""")

    def repl(m: re.Match) -> str:
        url = m.group(2).removeprefix("./")
        if url in files and url != "sw.js":
            return f"{m.group(1)}{m.group(2)}?v={v}{m.group(1)}"
        return m.group(0)

    return {name: pattern.sub(repl, text) for name, text in files.items()}


def copy_app(out: Path) -> str:
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(PUBLIC, out)
    shutil.copy(CARD, out / CARD.name)
    names = [p.name for p in out.iterdir() if p.suffix in {".html", ".js", ".css"}]
    files = {n: (out / n).read_text() for n in names}
    build = build_id(files)
    for name, text in version_assets(files).items():
        (out / name).write_text(text.replace("__BUILD__", build))
    # Taustalla auki ollut sovellus vertaa tätä omaansa ja latautuu uudelleen, kun julkaisu on vaihtunut.
    write_json(out / "version.json", {"build": build})
    return build


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def build(
    out: Path = OUT, offline: bool = False, site: str | None = None, delay: float = DELAY, get=fetch
) -> dict:
    now = datetime.now(UTC)
    copy_app(out)
    if offline:
        return {"restaurants": 0, "fresh": 0, "old": 0}

    antell = AntellSite(get)
    previous_index = fetch_json(f"{site}data/restaurants.json", get) if site else None
    try:
        cities = parser.parse_cities(antell.get(f"{parser.BASE_URL}/"))
        if not cities:
            raise parser.AntellParseError("ravintolalista on tyhjä")
        index = restaurant_index(cities, now)
    except (OSError, HTTPException, parser.AntellParseError) as err:
        if not previous_index:
            raise SystemExit(f"Ravintolalistaa ei saatu eikä aiempaa ole: {err}") from err
        print(f"::warning::Ravintolalistaa ei saatu ({err}): käytetään edellistä.")
        index = previous_index

    if missing := add_coordinates(index):
        # Uusi ravintola toimii muuten, mutta lähintä hakiessa sitä ei ehdoteta.
        print(f"::warning::Sijainti puuttuu tiedostosta app/coordinates.json: {', '.join(missing)}")

    stats = {"restaurants": 0, "fresh": 0, "old": 0}
    for city in index["cities"]:
        for r in city["restaurants"]:
            key = r["id"]
            stats["restaurants"] += 1
            skipped = antell.down
            try:
                week = parser.parse_menu_html(antell.get(parser.restaurant_url(key)))
                data = menu_data(key, week, now)
                stats["fresh"] += 1
            except (OSError, HTTPException, parser.AntellParseError, ValueError) as err:
                if not skipped:
                    print(f"::warning::{key}: {err}")
                data = fetch_json(f"{site}{menu_path(key)}", get) if site else None
                if not data:
                    continue
                stats["old"] += 1
            write_json(out / menu_path(key), data)
            # Lounasaika näytetään ravintolan valinnassa nimen perässä.
            r["hours"] = data.get("lunch_hours_week") or []
            if not skipped:
                time.sleep(delay)
    write_json(out / "data" / "restaurants.json", index)
    return stats


if __name__ == "__main__":
    site = os.environ.get("SITE_URL") or None
    if site and not site.endswith("/"):
        site += "/"
    result = build(offline=os.environ.get("OFFLINE") == "1", site=site)
    print(json.dumps(result))
    if result["restaurants"] and not result["fresh"]:
        print("::warning::Yhtään lounaslistaa ei saatu antell.fi:stä.")
