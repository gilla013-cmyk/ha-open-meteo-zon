"""Sensoren."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .berekening import samenvatting
from .const import DOMAIN
from .coordinator import ZonCoordinator


def _energie(key: str, precisie: int, icoon: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key, translation_key=key, icon=icoon,
        device_class=SensorDeviceClass.ENERGY, native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=precisie,
    )


SENSOREN = (
    SensorEntityDescription(
        key="power_now", translation_key="power_now", icon="mdi:solar-power",
        device_class=SensorDeviceClass.POWER, native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
    ),
    _energie("energy_today", 2, "mdi:solar-power-variant"),
    _energie("energy_tomorrow", 2, "mdi:calendar-arrow-right"),
    _energie("energy_remaining_today", 2, "mdi:progress-clock"),
    _energie("energy_current_hour", 3, "mdi:clock-outline"),
    _energie("energy_next_hour", 3, "mdi:clock-fast"),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: ZonCoordinator = entry.runtime_data
    async_add_entities(ZonSensor(coordinator, entry, b) for b in SENSOREN)


def _dagen() -> tuple[float, float, float]:
    vandaag = dt_util.start_of_local_day()
    morgen = dt_util.start_of_local_day(vandaag.date() + timedelta(days=1))
    overmorgen = dt_util.start_of_local_day(vandaag.date() + timedelta(days=2))
    return vandaag.timestamp(), morgen.timestamp(), overmorgen.timestamp()


class ZonSensor(CoordinatorEntity[ZonCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _unrecorded_attributes = frozenset({"forecast"})

    def __init__(self, coordinator: ZonCoordinator, entry: ConfigEntry, beschrijving: SensorEntityDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = beschrijving
        self._attr_unique_id = f"{entry.entry_id}_{beschrijving.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Open-Meteo",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://open-meteo.com",
        )

    @property
    def native_value(self) -> float | None:
        if not self.coordinator.data:
            return None
        return samenvatting(self.coordinator.data, dt_util.utcnow().timestamp(), *_dagen())[self.entity_description.key]

    @property
    def extra_state_attributes(self) -> dict | None:
        # Uurverwachting bij vandaag en morgen, bijvoorbeeld voor een grafiekkaart.
        key = self.entity_description.key
        if key not in ("energy_today", "energy_tomorrow") or not self.coordinator.data:
            return None
        vandaag, morgen, overmorgen = _dagen()
        van, tot = (vandaag, morgen) if key == "energy_today" else (morgen, overmorgen)
        return {
            "forecast": [
                {"start": dt_util.as_local(dt_util.utc_from_timestamp(b)).isoformat(), "kwh": kwh}
                for b, kwh in self.coordinator.data if van <= b < tot
            ]
        }
