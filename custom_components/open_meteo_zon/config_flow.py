"""Instellen via de UI."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import callback
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.selector import NumberSelector, NumberSelectorConfig, NumberSelectorMode

from .berekening import MAX_VLAKKEN, vlakken_uit_config
from .const import CONF_EFFICIENCY, DEFAULT_EFFICIENCY, DOMAIN


def _getal(minimum: float, maximum: float, stap: float, eenheid: str | None = None) -> NumberSelector:
    config = NumberSelectorConfig(min=minimum, max=maximum, step=stap, mode=NumberSelectorMode.BOX)
    if eenheid:  # None weigert HA met een kale 400 bij het openen van het scherm
        config["unit_of_measurement"] = eenheid
    return NumberSelector(config)


def _schema(s: dict[str, Any], met_naam: bool) -> vol.Schema:
    velden: dict = {}
    if met_naam:
        velden[vol.Required(CONF_NAME, default=s.get(CONF_NAME, "Zonverwachting"))] = str
    velden[vol.Required(CONF_LATITUDE, default=s[CONF_LATITUDE])] = cv.latitude
    velden[vol.Required(CONF_LONGITUDE, default=s[CONF_LONGITUDE])] = cv.longitude
    velden[vol.Required(CONF_EFFICIENCY, default=s.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY))] = _getal(0.5, 1, 0.01)
    for i in range(1, MAX_VLAKKEN + 1):
        velden[vol.Required(f"tilt_{i}", default=s.get(f"tilt_{i}", 30))] = _getal(0, 90, 1, "°")
        velden[vol.Required(f"azimuth_{i}", default=s.get(f"azimuth_{i}", 180))] = _getal(0, 360, 1, "°")
        velden[vol.Required(f"kwp_{i}", default=s.get(f"kwp_{i}", 0))] = _getal(0, 100, 0.01, "kWp")
    return vol.Schema(velden)


class ZonConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        fouten: dict[str, str] = {}
        if user_input is not None:
            if vlakken_uit_config(user_input):
                data = dict(user_input)
                titel = data.pop(CONF_NAME)
                return self.async_create_entry(title=titel, data=data)
            fouten["base"] = "no_plane"
        standaard = user_input or {
            CONF_LATITUDE: self.hass.config.latitude,
            CONF_LONGITUDE: self.hass.config.longitude,
        }
        return self.async_show_form(step_id="user", data_schema=_schema(standaard, True), errors=fouten)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ZonOptionsFlow()


class ZonOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        fouten: dict[str, str] = {}
        if user_input is not None:
            if vlakken_uit_config(user_input):
                return self.async_create_entry(data=user_input)
            fouten["base"] = "no_plane"
        standaard = user_input or {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(standaard, False), errors=fouten)
