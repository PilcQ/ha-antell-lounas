"""Jäsentimen testit. Fixtuurit on rakennettu antell.fi:n oikeasta HTML-rakenteesta (12/2026)."""

from datetime import date
from pathlib import Path
import importlib.util
import sys

from bs4 import BeautifulSoup
import pytest

_PARSER = Path(__file__).parents[1] / "custom_components" / "antell_lounas" / "parser.py"
_spec = importlib.util.spec_from_file_location("antell_parser", _PARSER)
parser = importlib.util.module_from_spec(_spec)
sys.modules["antell_parser"] = parser
_spec.loader.exec_module(parser)

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_buffet_week():
    week = parser.parse_menu_html(load("akavatalo_buffet.html"))
    assert week.restaurant == "Antell Akavatalo"
    assert week.week_title == "Lounas – viikko 51"
    assert (week.start, week.end) == (date(2026, 12, 14), date(2026, 12, 18))
    monday = week.for_date(date(2026, 12, 14))
    assert monday.style == "buffet"
    assert monday.price == "13,90 €"
    assert monday.main_dishes == [
        "Riistapyöryköitä",
        "Lohipastaa",
        "Itte tehtyjä kukkakaaliwingsejä",
        "Pinaatti-parsakeittoa",
    ]
    assert [g.name for g in monday.groups] == ["Pääruoaksi", "Pääruoan kaveriksi", "Jälkiruoaksi"]
    assert monday.groups[0].dishes[2].diets == ["A", "L", "M", "VEG"]
    tuesday = week.for_date(date(2026, 12, 15))
    assert tuesday.main_dishes[0].startswith("Gochujang-kana")
    assert week.for_date(date(2026, 12, 13)) is None


def test_specials_across_year():
    week = parser.parse_menu_html(load("round_specials.html"))
    assert week.restaurant == "Antell Round"
    tuesday = week.for_date(date(2026, 12, 29))
    assert tuesday.style == "specials"
    assert tuesday.price is None
    assert [g.name for g in tuesday.groups] == ["Kotiruokalounas", "Makumatka", "Salaattilounas"]
    assert tuesday.groups[0].price == "12,50/3,10 €"
    assert tuesday.groups[2].dishes == []
    assert tuesday.main_dishes == ["Chili con carne", "Rapeita chilikalafileitä"]
    assert tuesday.as_dict()["groups"][1]["dishes"][1] == {"name": "Kimchimajoneesia", "diets": ["A", "G", "L", "M"]}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("14. – 18.12.2026", (date(2026, 12, 14), date(2026, 12, 18))),
        ("28.12. – 1.1.2027", (date(2026, 12, 28), date(2027, 1, 1))),
        ("30.3. - 3.4.2026", (date(2026, 3, 30), date(2026, 4, 3))),
        ("29.12.2026 – 2.1.2027", (date(2026, 12, 29), date(2027, 1, 2))),
    ],
)
def test_date_range(text, expected):
    assert parser.parse_date_range(text) == expected


def test_no_menu_block():
    with pytest.raises(parser.AntellParseError):
        parser.parse_menu_html("<html><body>404</body></html>")


def test_restaurant_list():
    assert parser.parse_restaurant_list(BeautifulSoup(load("round_specials.html"), "html.parser")) == {
        "helsinki/akavatalo": "Antell Akavatalo",
        "espoo/energeia": "Antell Energeia",
        "kausala/huuva": "Antell Huuva",
        "kuopio/round": "Antell Round",
    }


def test_cities():
    cities = parser.parse_cities(load("round_specials.html"))
    assert list(cities) == ["helsinki", "kausala", "kuopio", "turku"]
    # Alavalikko voittaa osoitteen kaupunkiosan.
    assert cities["turku"]["restaurants"] == {"espoo/energeia": "Antell Energeia"}
    assert cities["helsinki"] == {"name": "Helsinki", "restaurants": {"helsinki/akavatalo": "Antell Akavatalo"}}
    # Kaupungilla ei ole omaa valikkolinkkiä: nimi slugista.
    assert cities["kausala"]["name"] == "Kausala"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("https://antell.fi/lounas/helsinki/akavatalo/", "helsinki/akavatalo"),
        ("https://www.antell.fi/lounas/oulu/hyve", "oulu/hyve"),
        ("kuopio/round", "kuopio/round"),
        ("https://example.com/lounas/a/b/", None),
        ("helsinki", None),
    ],
)
def test_normalize(value, expected):
    assert parser.normalize_restaurant(value) == expected


def test_lunch_hours():
    week = parser.parse_menu_html(load("akavatalo_buffet.html"))
    assert week.lunch_hours == [
        {"days": "Ma – To", "hours": "10.45 – 13.30", "weekdays": [0, 1, 2, 3]},
        {"days": "Pe", "hours": "10.45 – 13.00", "weekdays": [4]},
    ]
    assert week.hours_for(date(2026, 12, 15)) == "10.45 – 13.30"
    assert week.hours_for(date(2026, 12, 18)) == "10.45 – 13.00"
    assert week.hours_for(date(2026, 12, 19)) is None
    # Sivu ilman lounasaikoja
    assert parser.parse_menu_html(load("round_specials.html")).lunch_hours == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [("Ma – Pe", [0, 1, 2, 3, 4]), ("Pe", [4]), ("Ma, Ke", [0, 2]), ("Ma - To", [0, 1, 2, 3]), ("La – Su", [5, 6])],
)
def test_parse_days(text, expected):
    assert parser._parse_days(text) == expected


def test_front_page_is_parsed_once(monkeypatch):
    calls = []

    def counting(*args, **kwargs):
        calls.append(args)
        return BeautifulSoup(*args, **kwargs)

    monkeypatch.setattr(parser, "BeautifulSoup", counting)
    assert parser.parse_cities(load("round_specials.html"))
    assert len(calls) == 1
