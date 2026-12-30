"""Sensori riepilogo Habix Insights: pochi, puliti, niente spam."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, VERSION


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        BoilerHoursTodaySensor(entry, manager),
        MainProposalSensor(entry, manager),
    ])


class _BaseSensor(SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, manager) -> None:
        self._manager = manager
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Habix Insights",
            manufacturer="Habix",
            sw_version=VERSION,
        )
        self._unsub = None

    async def async_added_to_hass(self) -> None:
        self._unsub = self._manager.add_listener(self._refresh)

    async def async_will_remove_from_hass(self) -> None:
        if self._unsub:
            self._unsub()

    @callback
    def _refresh(self) -> None:
        self.async_write_ha_state()


class BoilerHoursTodaySensor(_BaseSensor):
    _attr_name = "Ore richiesta caldaia oggi"
    _attr_icon = "mdi:fire"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = "h"
    _attr_suggested_object_id = "habix_insights_ore_caldaia_oggi"

    def __init__(self, entry, manager) -> None:
        super().__init__(entry, manager)
        self._attr_unique_id = f"{entry.entry_id}_boiler_hours_today"

    @property
    def native_value(self):
        return self._manager.today_summary()["boiler_hours"]


class MainProposalSensor(_BaseSensor):
    _attr_name = "Proposta principale clima"
    _attr_icon = "mdi:lightbulb-outline"
    _attr_suggested_object_id = "habix_insights_proposta_clima"

    def __init__(self, entry, manager) -> None:
        super().__init__(entry, manager)
        self._attr_unique_id = f"{entry.entry_id}_main_proposal"

    @property
    def native_value(self):
        proposals = self._manager.report("7d")["proposals"]
        return proposals[0]["title"] if proposals else None

    @property
    def extra_state_attributes(self):
        proposals = self._manager.report("7d")["proposals"]
        return {"proposals": proposals}
