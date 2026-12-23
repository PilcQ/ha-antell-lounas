"""Vakiot Antell lounaslista -integraatiolle."""

from datetime import timedelta

DOMAIN = "antell_lounas"
CONF_CITY = "city"
CONF_RESTAURANT = "restaurant"
CONF_RESTAURANT_NAME = "restaurant_name"
MANUAL = "__manual__"

UPDATE_INTERVAL = timedelta(hours=2)
USER_AGENT = "HomeAssistant-AntellLounas/0.3.4 (+https://www.home-assistant.io)"
