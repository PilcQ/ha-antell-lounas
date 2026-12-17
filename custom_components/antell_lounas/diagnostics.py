"""Vianmääritystiedot. Ravintola on mukana, koska lista luetaan sen sivulta."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import AntellConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: AntellConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    week = coordinator.data
    error = coordinator.last_exception
    return {
        "restaurant": coordinator.restaurant,
        "last_update_success": coordinator.last_update_success,
        "last_error": repr(error) if error else None,
        "update_interval": str(coordinator.update_interval),
        "week": week.week_title if week else None,
        "lunch_hours": week.lunch_hours if week else [],
        "days": [day.as_dict() for day in week.days] if week else [],
    }
