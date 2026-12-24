"""Lounaskortin päättelyn testit: kortin JavaScript ajetaan Nodella ilman selainta."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

import pytest

CARD = Path(__file__).parents[1] / "custom_components/antell_lounas/frontend/antell-lounas-card.js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node puuttuu")

STUBS = """
globalThis.HTMLElement = class {};
globalThis.window = globalThis;
globalThis.document = { documentElement: { lang: "fi" }, querySelector() { return null; } };
globalThis.customElements = { get() {}, define(_, c) { globalThis.Card = c; } };
console.info = () => {};
"""


def js(expression: str):
    script = f"{STUBS}\n{CARD.read_text()}\nconsole.log(JSON.stringify({expression}));"
    out = subprocess.run([NODE, "-"], input=script, capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


def test_lunch_phase():
    at = lambda h, m: js(f'lunchPhase("10.45 – 13.30", {h * 60 + m})')  # noqa: E731
    assert at(8, 0) is None
    assert at(10, 25) == {"key": "opens_in", "n": 20}
    assert at(10, 45) == {"key": "open"}
    assert at(12, 45) == {"key": "closes_in", "n": 45}
    assert at(13, 30) == {"key": "ended"}
    assert js('[parseHours("suljettu"), parseHours(undefined), parseHours("9-13")]') == [None, None, [540, 780]]


def test_diet_match():
    match = lambda marks, wanted: js(f"dietMatch({json.dumps(marks)}, {json.dumps(wanted)})")  # noqa: E731
    assert match(["A", "G", "L"], ["G", "L"]) == "yes"
    assert match(["A", "L"], ["G"]) == "no"
    assert match(["M"], ["L"]) == "yes"  # maidoton on myös laktoositon
    assert match(["L"], ["M"]) == "no"
    assert match(["VL"], ["L"]) == "no"
    assert match(["L", "Pyydä glut."], ["G"]) == "ask"
    assert match(["Pyydä glut."], ["G", "VEG"]) == "no"
    assert match([], ["G"]) == "no"
    assert "A" not in js("DIET_CHOICES")  # A = sisältää allergeeneja


def test_shown_day():
    week = [
        {"date": "2026-12-14", "groups": [{"dishes": [{"name": "x"}]}]},
        {"date": "2026-12-15", "groups": []},
        {"date": "2026-12-16", "groups": [{"dishes": [{"name": "y"}]}]},
    ]
    def shown(today, ended, selected=None, selected_on=None):
        me = json.dumps({"_selected": selected, "_selectedOn": selected_on})
        return js(f"Card.prototype._shownDate.call({me}, {json.dumps(week)}, '{today}', {json.dumps(ended)})")

    assert shown("2026-12-14", False) == "2026-12-14"
    assert shown("2026-12-14", True) == "2026-12-16"  # tyhjä päivä ohitetaan
    assert shown("2026-12-14", True, "2026-12-14", "2026-12-14") == "2026-12-14"
    assert shown("2026-12-15", False, "2026-12-14", "2026-12-14") == "2026-12-15"  # eilinen valinta ei jää päälle
    assert shown("2026-12-16", True) == "2026-12-16"
    assert shown("2026-12-19", False) == "2026-12-16"


def test_no_lunch_points_to_next_lunch_day():
    week = [
        {"date": "2026-12-14", "groups": []},
        {"date": "2026-12-15", "groups": []},
        {"date": "2026-12-16", "groups": [{"dishes": [{"name": "y"}]}]},
        {"date": "2026-12-17", "groups": []},
    ]

    def html(day, today):
        me = "Object.assign(Object.create(Card.prototype), { _hass: { language: 'fi', locale: { language: 'fi' } } })"
        return js(f"{me}._renderNoLunch({json.dumps(week[day])}, {json.dumps(week)}, '{today}')")

    assert 'data-date="2026-12-16"' in html(0, "2026-12-14")
    assert "Seuraava lounas: ke 16.12." in html(1, "2026-12-14")
    assert "ei ole vielä listalla" in html(3, "2026-12-17")
    assert "data-date" not in html(0, "2026-12-16")  # menneestä päivästä ei ohjata eteenpäin
