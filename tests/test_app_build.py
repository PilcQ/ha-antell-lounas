"""Puhelinsovelluksen kokoaminen (app/build.py) tallennetuilla sivuilla, ilman verkkoa."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import re
import sys
import urllib.error

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).parent / "fixtures"


def _load_build():
    spec = importlib.util.spec_from_file_location("antell_app_build", ROOT / "app" / "build.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


build = _load_build()

PAGES = {
    "https://antell.fi/": "round_specials.html",
    "https://antell.fi/lounas/helsinki/akavatalo/": "akavatalo_buffet.html",
    "https://antell.fi/lounas/kuopio/round/": "round_specials.html",
}


def fake_get(previous: dict[str, str] | None = None):
    def get(url: str) -> str:
        if url in PAGES:
            return (FIXTURES / PAGES[url]).read_text()
        if previous and url in previous:
            return previous[url]
        raise urllib.error.URLError("ei yhteyttä")

    return get


def test_build_writes_app_and_menus(tmp_path):
    out = tmp_path / "dist"
    stats = build.build(out, delay=0, get=fake_get())
    # Huuvan ja Energeian sivuja ei ole tallennettu: ne puuttuvat, muut tulevat.
    assert stats == {"restaurants": 4, "fresh": 2, "old": 0}

    index = json.loads((out / "data" / "restaurants.json").read_text())
    assert [c["id"] for c in index["cities"]] == ["helsinki", "kausala", "kuopio", "turku"]
    akavatalo = index["cities"][0]["restaurants"][0]
    assert (akavatalo["id"], akavatalo["name"]) == ("helsinki/akavatalo", "Antell Akavatalo")
    # Lounasaika tulee valintalistaan ravintolan sivulta.
    assert akavatalo["hours"] and akavatalo["hours"][0]["hours"]
    huuva = index["cities"][1]["restaurants"][0]
    assert "hours" not in huuva  # sivua ei saatu eikä aiempaa ole

    menu = json.loads((out / "data" / "helsinki" / "akavatalo.json").read_text())
    # Kortti lukee samat avaimet kuin integraation sensorin attribuuteista.
    assert {"restaurant", "url", "week", "week_menu", "lunch_hours_week", "updated"} <= set(menu)
    assert menu["url"] == "https://antell.fi/lounas/helsinki/akavatalo/"
    assert menu["week_menu"][0]["date"] == "2026-12-14"
    assert menu["week_menu"][0]["main_dishes"]
    assert not (out / "data" / "kausala" / "huuva.json").exists()


def test_failed_restaurant_keeps_previous_menu(tmp_path):
    site = "https://example.invalid/app/"
    old = {"key": "kausala/huuva", "updated": "2026-12-14T08:00:00+00:00", "week_menu": []}
    stats = build.build(
        tmp_path / "dist", site=site, delay=0, get=fake_get({f"{site}data/kausala/huuva.json": json.dumps(old)})
    )
    assert stats["old"] == 1
    assert json.loads((tmp_path / "dist" / "data" / "kausala" / "huuva.json").read_text()) == old


def test_no_restaurant_list_and_no_previous_fails(tmp_path):
    with pytest.raises(SystemExit):
        build.build(tmp_path / "dist", delay=0, get=lambda url: (_ for _ in ()).throw(urllib.error.URLError("x")))


def _site_with_five_restaurants():
    site = "https://example.invalid/app/"
    keys = [f"helsinki/r{i}" for i in range(5)]
    index = {
        "updated": "x",
        "cities": [{"id": "helsinki", "name": "Helsinki", "restaurants": [{"id": k, "name": k} for k in keys]}],
    }
    pages = {f"{site}data/restaurants.json": json.dumps(index)}
    pages |= {f"{site}data/{k}.json": json.dumps({"key": k, "week_menu": []}) for k in keys}
    return site, keys, pages


def test_gives_up_when_antell_does_not_answer(tmp_path):
    """Kun antell.fi ei vastaa, joka ravintolan aikakatkaisua ei odoteta, ja edelliset listat säilyvät."""
    site, keys, pages = _site_with_five_restaurants()
    tried = []

    def get(url: str) -> str:
        if url in pages:
            return pages[url]
        tried.append(url)
        raise TimeoutError("timed out")

    stats = build.build(tmp_path / "dist", site=site, delay=0, get=get)
    assert len(tried) == build.GIVE_UP_AFTER
    assert stats == {"restaurants": 5, "fresh": 0, "old": 5}
    for key in keys:
        assert (tmp_path / "dist" / "data" / f"{key}.json").exists()


def test_error_pages_do_not_stop_the_build(tmp_path):
    """Virhesivu tarkoittaa, että palvelin vastaa: kaikkia ravintoloita yritetään."""
    site, _, pages = _site_with_five_restaurants()
    tried = []

    def get(url: str) -> str:
        if url in pages:
            return pages[url]
        tried.append(url)
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)

    build.build(tmp_path / "dist", site=site, delay=0, get=get)
    assert len(tried) == 6  # etusivu ja viisi ravintolaa


def test_single_failures_do_not_add_up():
    """Vain peräkkäiset yhteysvirheet lasketaan."""
    answers = iter([False, False, True, False, False, True])

    def get(url: str) -> str:
        if next(answers):
            return "ok"
        raise TimeoutError

    antell = build.AntellSite(get)
    for _ in range(6):
        try:
            antell.get("x")
        except TimeoutError:
            pass
    assert not antell.down


def test_card_is_the_integration_card(tmp_path):
    """Sovellus käyttää integraation korttia sellaisenaan: muutokset tulevat molempiin."""
    out = tmp_path / "dist"
    build.build(out, offline=True)
    assert (out / "antell-lounas-card.js").read_text() == build.CARD.read_text()
    assert not (ROOT / "app" / "public" / "antell-lounas-card.js").exists()


def test_assets_are_versioned(tmp_path):
    """Tyylit ja koodi saavat julkaisun tunnisteen, jottei uusi sivu saa vanhaa koodia rinnalleen."""
    out = tmp_path / "dist"
    build.build(out, offline=True)
    html = (out / "index.html").read_text()
    assert re.search(r'href="style\.css\?v=[0-9a-f]{8}"', html)
    assert re.search(r'src="app\.js\?v=[0-9a-f]{8}"', html)
    app = (out / "app.js").read_text()
    assert re.search(r'import\("\./antell-lounas-card\.js\?v=[0-9a-f]{8}"\)', app)
    assert re.search(r'from "\./users\.js\?v=[0-9a-f]{8}"', app)
    assert 'register("sw.js")' in app


def test_service_worker_lists_app_files():
    sw = (ROOT / "app" / "public" / "sw.js").read_text()
    shell = json.loads(re.search(r"const SHELL = (\[.*?\]);", sw).group(1).replace("'", '"'))
    public = {p.name for p in (ROOT / "app" / "public").iterdir()}
    for name in shell:
        if name in ("./", "antell-lounas-card.js") or name.startswith("data/"):
            continue
        assert name in public, name
    for name in public:
        if name.endswith((".js", ".css")) and name != "sw.js":
            assert name in shell, f"{name} puuttuu service workerin listasta"


def test_signature_links():
    html = (ROOT / "app" / "public" / "index.html").read_text()
    for url in ("https://www.kulppalabs.fi/", "https://www.kulppalabs.fi/info/", "https://buymeacoffee.com/pilcq"):
        assert f'href="{url}"' in html


def test_build_id_replaces_placeholder(tmp_path):
    """Taustalla auki ollut sovellus tunnistaa uuden julkaisun version.json-tiedostosta."""
    out = tmp_path / "dist"
    build.build(out, offline=True)
    version = json.loads((out / "version.json").read_text())["build"]
    app = (out / "app.js").read_text()
    assert re.fullmatch(r"[0-9a-f]{8}", version)
    assert f'const BUILD = "{version}";' in app
    assert "__BUILD__" not in app.replace('BUILD.startsWith("__")', "")


def test_user_counter_is_allowed_and_anonymous():
    """Käyttäjälaskuri: sivu saa ottaa yhteyttä vain Supabaseen, ja sinne lähtee vain satunnainen tunniste."""
    html = (ROOT / "app" / "public" / "index.html").read_text()
    users = (ROOT / "app" / "public" / "users.js").read_text()
    api = re.search(r'USERS_API = "(https://[a-z0-9]+\.supabase\.co)"', users).group(1)
    assert f"connect-src 'self' {api};" in html
    assert 'id="users" hidden' in html
    assert "body: JSON.stringify({ device })" in users
    assert "rpc/record_antell_visit" in users


def test_restaurants_get_coordinates(tmp_path):
    """Lähimmän ravintolan haku tarvitsee sijainnit. Ravintola ilman sijaintia on silti valittavissa."""
    out = tmp_path / "dist"
    build.build(out, delay=0, get=fake_get())
    index = json.loads((out / "data" / "restaurants.json").read_text())
    akavatalo = index["cities"][0]["restaurants"][0]
    assert (akavatalo["lat"], akavatalo["lon"]) == (60.2012, 24.9372)
    new = {"cities": [{"restaurants": [{"id": "uusi/paikka", "name": "Uusi"}]}]}
    assert build.add_coordinates(new) == ["uusi/paikka"]
    assert "lat" not in new["cities"][0]["restaurants"][0]


def test_coordinates_are_in_finland():
    places = {k: v for k, v in json.loads(build.COORDINATES.read_text()).items() if k != "_"}
    for key, (lat, lon) in places.items():
        assert re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", key)
        assert 59.7 < lat < 70.1 and 19 < lon < 31.6, key
