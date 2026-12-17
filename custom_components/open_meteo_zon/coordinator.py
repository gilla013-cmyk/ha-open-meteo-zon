"""Ophalen bij Open-Meteo."""

from __future__ import annotations

import asyncio
import logging

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .berekening import azimut_naar_open_meteo, combineer, vlakken_uit_config
from .const import API_URL, CONF_EFFICIENCY, DEFAULT_EFFICIENCY, DOMAIN, MAX_AGE, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class ZonCoordinator(DataUpdateCoordinator[list[tuple[int, float]]]):
    """Haalt elk half uur de instraling per dakvlak op en zet die om naar kWh per uur."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=UPDATE_INTERVAL, config_entry=entry)
        self._sessie = async_get_clientsession(hass)
        self.opgehaald = None

    async def _async_update_data(self) -> list[tuple[int, float]]:
        cfg = {**self.config_entry.data, **self.config_entry.options}
        vlakken = vlakken_uit_config(cfg)
        try:
            antwoorden = []
            for helling, richting, _kwp in vlakken:
                params = {
                    "latitude": cfg[CONF_LATITUDE],
                    "longitude": cfg[CONF_LONGITUDE],
                    "hourly": "global_tilted_irradiance",
                    "tilt": helling,
                    "azimuth": azimut_naar_open_meteo(richting),
                    "timeformat": "unixtime",
                    "timezone": "UTC",
                    "past_days": 1,
                    "forecast_days": 3,
                }
                async with asyncio.timeout(20):
                    async with self._sessie.get(API_URL, params=params) as resp:
                        resp.raise_for_status()
                        antwoorden.append(await resp.json())
            uren = combineer(antwoorden, [v[2] for v in vlakken], float(cfg.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY)))
            if len(uren) < 48:
                raise ValueError(f"maar {len(uren)} bruikbare uren")
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError) as err:
            if self.data and self.opgehaald and dt_util.utcnow() - self.opgehaald < MAX_AGE:
                _LOGGER.warning("Open-Meteo ophalen mislukt (%s); vorige verwachting blijft staan", err)
                return self.data
            raise UpdateFailed(f"Open-Meteo ophalen mislukt: {err}") from err
        self.opgehaald = dt_util.utcnow()
        return uren
