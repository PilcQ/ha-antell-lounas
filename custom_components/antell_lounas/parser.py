"""Antell-lounaslistan jäsennin.

Puhdasta Pythonia ilman Home Assistant -riippuvuuksia, jotta sen voi testata
erikseen. Antellilla ei ole avointa rajapintaa, joten lounaslista luetaan
ravintolan verkkosivun HTML:stä (https://antell.fi/lounas/<kaupunki>/<slug>/).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
import re

from bs4 import BeautifulSoup, Tag

BASE_URL = "https://antell.fi"

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

_RESTAURANT_PATH_RE = re.compile(r"^(?:https://antell\.fi)?/lounas/([a-z0-9-]+)/([a-z0-9-]+)/?$")
_DATE_RANGE_RE = re.compile(
    r"(\d{1,2})\.(?:(\d{1,2})\.)?(?:(\d{4}))?\s*[–—-]\s*(\d{1,2})\.(\d{1,2})\.(\d{4})"
)


class AntellParseError(Exception):
    """Sivulta ei löytynyt odotettua lounaslistan rakennetta."""


@dataclass
class Dish:
    name: str
    diets: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"name": self.name, "diets": self.diets}


@dataclass
class MenuGroup:
    name: str
    price: str | None
    dishes: list[Dish] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "price": self.price,
            "dishes": [d.as_dict() for d in self.dishes],
        }


@dataclass
class DayMenu:
    date: date
    weekday: str
    style: str  # "buffet" tai "specials"
    title: str | None
    price: str | None
    groups: list[MenuGroup] = field(default_factory=list)

    @property
    def main_dishes(self) -> list[str]:
        """Päivän pääruoat.

        Buffetissa ryhmä "Pääruoaksi". Annoslounaissa (specials) kunkin
        ryhmän ensimmäinen ruoka, koska muut ovat yleensä lisukkeita.
        """
        if self.style == "buffet":
            for group in self.groups:
                if group.name.lower().startswith("pääruoaksi"):
                    return [d.name for d in group.dishes]
            return [d.name for g in self.groups[:1] for d in g.dishes]
        return [g.dishes[0].name for g in self.groups if g.dishes]

    def as_dict(self) -> dict:
        return {
            "date": self.date.isoformat(),
            "weekday": self.weekday,
            "style": self.style,
            "title": self.title,
            "price": self.price,
            "main_dishes": self.main_dishes,
            "groups": [g.as_dict() for g in self.groups],
        }


@dataclass
class WeekMenu:
    restaurant: str | None
    week_title: str | None
    start: date | None
    end: date | None
    days: list[DayMenu] = field(default_factory=list)
    lunch_hours: list[dict] = field(default_factory=list)

    def hours_for(self, day: date) -> str | None:
        """Lounasaika annettuna päivänä, esim. "10.45 – 13.30"."""
        for entry in self.lunch_hours:
            if day.weekday() in entry["weekdays"]:
                return entry["hours"]
        return None

    def covers_week_of(self, day: date) -> bool:
        """Onko lista sen viikon lista, johon päivä kuuluu (ma–su)."""
        return self.start is not None and self.start.isocalendar()[:2] == day.isocalendar()[:2]

    def for_date(self, day: date) -> DayMenu | None:
        for menu in self.days:
            if menu.date == day:
                return menu
        return None


def _text(node: Tag | None) -> str | None:
    if node is None:
        return None
    text = " ".join(node.get_text(" ", strip=True).split())
    return text or None


def parse_date_range(text: str) -> tuple[date, date]:
    """Jäsentää esim. "14. – 18.12.2026" tai "29.12.2026 – 2.1.2027"."""
    match = _DATE_RANGE_RE.search(text)
    if not match:
        raise AntellParseError(f"Päivämääräväliä ei tunnistettu: {text!r}")
    s_day, s_month, s_year, e_day, e_month, e_year = match.groups()
    try:
        end = date(int(e_year), int(e_month), int(e_day))
        month = int(s_month) if s_month else end.month
        year = int(s_year) if s_year else (end.year if month <= end.month else end.year - 1)
        start = date(year, month, int(s_day))
    except ValueError as err:
        raise AntellParseError(f"Päivämäärää ei ole olemassa: {text!r}") from err
    return start, end


def _parse_group(item: Tag) -> MenuGroup | None:
    title_box = item.select_one(".option-title")
    if title_box is None:
        return None
    name = _text(title_box.find("h5")) or ""
    price = _text(title_box.select_one(".option-price"))
    dishes: list[Dish] = []
    for dish_li in item.select("ul.accordion__list > li"):
        dish_name = _text(dish_li.select_one("button.accordion__button"))
        if not dish_name:
            continue
        diets_text = _text(dish_li.select_one(".accordion__footer__special-diets")) or ""
        diets = [d.strip() for d in diets_text.split(",") if d.strip()]
        dishes.append(Dish(dish_name, diets))
    return MenuGroup(name=name, price=price, dishes=dishes)


_FI_DAYS = ["ma", "ti", "ke", "to", "pe", "la", "su"]


def _parse_days(text: str) -> list[int]:
    """Muuntaa esim. "Ma – To" tai "Ma, Ke" viikonpäivien indekseiksi (ma = 0)."""
    result: list[int] = []
    for part in re.split(r"[,&]|\bja\b", text.lower()):
        names = [n for n in re.findall(r"[a-zåäö]+", part) if n[:2] in _FI_DAYS]
        if not names:
            continue
        first = _FI_DAYS.index(names[0][:2])
        last = _FI_DAYS.index(names[-1][:2]) if re.search(r"[–—-]", part) else first
        result.extend(range(first, last + 1) if last >= first else [first])
    return sorted(set(result))


def parse_lunch_hours(soup: BeautifulSoup) -> list[dict]:
    """Lounasajat ravintolasivun aukioloajoista (lohko .opening-times--lounas)."""
    box = soup.select_one(".opening-times--lounas")
    if box is None:
        return []
    entries = []
    for row in box.select(".post-meta__item--opening-time"):
        days = _text(row.select_one(".dates"))
        hours = _text(row.select_one(".hours"))
        if not days or not hours:
            continue
        entries.append({"days": days, "hours": hours, "weekdays": _parse_days(days)})
    return entries


def parse_menu_html(html: str) -> WeekMenu:
    """Jäsentää ravintolasivun HTML:n viikon lounaslistaksi."""
    soup = BeautifulSoup(html, "html.parser")
    block = soup.select_one(".block--restaurant-lunch-block")
    if block is None:
        raise AntellParseError("Sivulta ei löytynyt lounaslistaa")

    restaurant = None
    og_title = soup.find("meta", property="og:title")
    title_tag = soup.find("title")
    raw_title = (og_title.get("content") if og_title else None) or _text(title_tag)
    if raw_title:
        restaurant = raw_title.split(" - ", 1)[-1].strip()

    week_title = _text(block.select_one(".block--restaurant-lunch-block__lunch__title"))
    range_text = _text(block.select_one(".block--restaurant-lunch-block__lunch__day-range"))
    start = end = None
    monday = None
    if range_text:
        start, end = parse_date_range(range_text)
        monday = start - timedelta(days=start.weekday())

    week = WeekMenu(
        restaurant=restaurant,
        week_title=week_title,
        start=start,
        end=end,
        lunch_hours=parse_lunch_hours(soup),
    )
    if monday is None:
        return week

    for panel in block.select("section.tabpanel"):
        panel_id = panel.get("id", "")
        weekday = panel_id.removeprefix("panel-")
        if weekday not in WEEKDAYS:
            continue
        classes = panel.get("class", [])
        style = "buffet" if "tabpanel--buffet" in classes else "specials"
        title = _text(panel.select_one(".tabpanel__header__title"))
        price = _text(panel.select_one(".tabpanel__header__price"))
        groups = []
        top_list = panel.find("ul")
        for item in top_list.find_all("li", recursive=False) if top_list else []:
            group = _parse_group(item)
            if group is not None:
                groups.append(group)
        week.days.append(
            DayMenu(
                date=monday + timedelta(days=WEEKDAYS.index(weekday)),
                weekday=weekday,
                style=style,
                title=title,
                price=price,
                groups=groups,
            )
        )
    return week


def parse_restaurant_list(soup: BeautifulSoup) -> dict[str, str]:
    """Poimii etusivun valikosta ravintolat: {"kaupunki/slug": "Antell X"}."""
    restaurants: dict[str, str] = {}
    for link in soup.find_all("a", href=True):
        match = _RESTAURANT_PATH_RE.match(link["href"].strip())
        name = _text(link)
        if not match or not name:
            continue
        key = f"{match.group(1)}/{match.group(2)}"
        restaurants.setdefault(key, name)
    return dict(sorted(restaurants.items(), key=lambda kv: kv[1].lower()))


_CITY_PATH_RE = re.compile(r"^(?:https://antell\.fi)?/lounas/([a-z0-9-]+)/?$")


def parse_cities(html: str) -> dict[str, dict[str, str]]:
    """Ryhmittelee ravintolat kaupungeittain.

    Palauttaa {"helsinki": {"name": "Helsinki", "restaurants": {"helsinki/akavatalo": "Antell Akavatalo"}}}.
    Kaupungin nimi otetaan valikon kaupunkilinkistä, tai slugista jos linkkiä ei ole.
    """
    soup = BeautifulSoup(html, "html.parser")
    city_names: dict[str, str] = {}
    for link in soup.find_all("a", href=True):
        match = _CITY_PATH_RE.match(link["href"].strip())
        name = _text(link)
        if match and name:
            city_names.setdefault(match.group(1), name)

    # Valikossa ravintolat ovat kaupungin alavalikossa (id="submenu-<kaupunki>").
    # Se on luotettavampi kuin osoite: esim. Turun Energeian osoite on /lounas/espoo/energeia/.
    menu_city: dict[str, str] = {}
    for submenu in soup.select('[id^="submenu-"]'):
        city = submenu["id"].removeprefix("submenu-")
        if city not in city_names:
            continue
        for link in submenu.find_all("a", href=True):
            match = _RESTAURANT_PATH_RE.match(link["href"].strip())
            if match:
                menu_city.setdefault(f"{match.group(1)}/{match.group(2)}", city)

    cities: dict[str, dict] = {}
    for key, name in parse_restaurant_list(soup).items():
        city = menu_city.get(key, key.split("/", 1)[0])
        entry = cities.setdefault(
            city,
            {"name": city_names.get(city, city.replace("-", " ").title()), "restaurants": {}},
        )
        entry["restaurants"][key] = name
    return dict(sorted(cities.items(), key=lambda kv: kv[1]["name"].lower()))


def normalize_restaurant(value: str) -> str | None:
    """Hyväksyy URL:n tai muodon "kaupunki/slug" ja palauttaa "kaupunki/slug"."""
    value = value.strip()
    if not value.startswith(("http", "/")):
        value = f"/lounas/{value.strip('/')}/"
    match = _RESTAURANT_PATH_RE.match(value.replace("https://www.antell.fi", BASE_URL))
    if not match:
        return None
    return f"{match.group(1)}/{match.group(2)}"


def restaurant_url(key: str) -> str:
    return f"{BASE_URL}/lounas/{key}/"
