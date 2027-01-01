"""Vakiot Antell lounaslista -integraatiolle."""

from datetime import timedelta

DOMAIN = "antell_lounas"
CONF_CITY = "city"
CONF_RESTAURANT = "restaurant"
CONF_RESTAURANT_NAME = "restaurant_name"
MANUAL = "__manual__"

UPDATE_INTERVAL = timedelta(hours=2)
RETRY_INTERVAL = timedelta(minutes=15)  # yhteysvirheen jälkeen
# Koko haun yläraja sekunteina. Home Assistant odottaa ensimmäistä hakua käynnistyessään.
TIMEOUT = 10
USER_AGENT = "HomeAssistant-AntellLounas/1.0.0 (+https://www.home-assistant.io)"
