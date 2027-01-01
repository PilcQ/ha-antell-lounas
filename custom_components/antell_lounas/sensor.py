"""Sensori, joka näyttää päivän lounaan."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import AntellConfigEntry
from .const import CONF_RESTAURANT, CONF_RESTAURANT_NAME, DOMAIN
from .coordinator import AntellCoordinator
from .parser import DayMenu, restaurant_url

# Koordinaattori hakee tiedot kaikille entiteeteille.
PARALLEL_UPDATES = 0

MAX_STATE_LENGTH = 255
NO_LUNCH = "Ei lounasta"


async def async_setup_entry(
    hass: HomeAssistant, entry: AntellConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([AntellTodaySensor(entry.runtime_data, entry)])


class AntellTodaySensor(CoordinatorEntity[AntellCoordinator], SensorEntity):
    """Tila: päivän pääruoat pilkulla eroteltuna. Koko lista attribuuteissa."""

    _attr_has_entity_name = True
    _attr_translation_key = "today"
    _attr_icon = "mdi:silverware-fork-knife"

    def __init__(self, coordinator: AntellCoordinator, entry: AntellConfigEntry) -> None:
        super().__init__(coordinator)
        key = entry.data[CONF_RESTAURANT]
        self._attr_unique_id = f"{key}_today"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, key)},
            name=entry.data.get(CONF_RESTAURANT_NAME, key),
            manufacturer="Antell",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=restaurant_url(key),
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Vaihdetaan päivän ruoat heti puolenyön jälkeen, vaikka dataa ei haettaisi.
        self.async_on_remove(
            async_track_time_change(self.hass, self._midnight, hour=0, minute=0, second=5)
        )

    @callback
    def _midnight(self, _now: datetime) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Epäonnistunut haku ei piilota listaa, joka on vielä tämän viikon lista."""
        week = self.coordinator.data
        return super().available or (
            week is not None and week.covers_week_of(dt_util.now().date())
        )

    def _today(self) -> DayMenu | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.for_date(dt_util.now().date())

    @property
    def native_value(self) -> str:
        menu = self._today()
        if menu is None or not menu.main_dishes:
            return NO_LUNCH
        value = ", ".join(menu.main_dishes)
        if len(value) > MAX_STATE_LENGTH:
            value = value[: MAX_STATE_LENGTH - 1].rstrip(", ") + "…"
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        week = self.coordinator.data
        menu = self._today()
        attrs: dict[str, Any] = {
            "restaurant": week.restaurant if week else None,
            "url": restaurant_url(self.coordinator.restaurant),
            "week": week.week_title if week else None,
            "date": menu.date.isoformat() if menu else dt_util.now().date().isoformat(),
            "price": None,
            "main_dishes": [],
            "groups": [],
        }
        if menu:
            attrs["price"] = menu.price or next(
                (g.price for g in menu.groups if g.price), None
            )
            attrs["main_dishes"] = menu.main_dishes
            attrs["groups"] = [g.as_dict() for g in menu.groups]
        attrs["week_menu"] = [d.as_dict() for d in week.days] if week else []
        attrs["lunch_hours"] = week.hours_for(dt_util.now().date()) if week else None
        attrs["lunch_hours_week"] = week.lunch_hours if week else []
        return attrs
