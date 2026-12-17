"""Constanten."""

from datetime import timedelta

DOMAIN = "open_meteo_zon"
API_URL = "https://api.open-meteo.com/v1/forecast"

CONF_EFFICIENCY = "efficiency"
DEFAULT_EFFICIENCY = 0.85

UPDATE_INTERVAL = timedelta(minutes=30)
# Na een mislukte ophaalbeurt blijven de vorige uren zo lang gelden.
MAX_AGE = timedelta(hours=6)
