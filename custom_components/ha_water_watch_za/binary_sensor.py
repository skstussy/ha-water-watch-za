"""Derived household conditions for native Home Assistant automations."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    rt = entry.runtime_data
    conditions = []
    if rt.supports("watering"):
        conditions.append(Condition(rt, "watering", "Irrigation recommended", "sprinkler"))
    if rt.supports("rain_delay"):
        conditions.append(Condition(rt, "rain_delay", "Rain delay recommended", "weather-rainy"))
    if rt.leaks:
        conditions.append(Condition(rt, "possible_leak", "Possible leak", "pipe-leak"))
    if rt.meter and rt.meter.target:
        conditions.append(Condition(rt, "high_consumption", "High consumption", "water-alert"))
    if rt.monitor:
        conditions.append(
            Condition(rt, "supply_interruption", "Possible supply interruption", "water-pump-off")
        )
    async_add_entities(conditions)


class Condition(BinarySensorEntity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, rt, key, name, icon):
        self.rt = rt
        self._attr_unique_id = key
        self._attr_name = name
        self._attr_icon = "mdi:" + icon
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, DOMAIN)})

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

        @callback
        def refresh():
            self.async_write_ha_state()

        self.async_on_remove(async_dispatcher_connect(self.hass, DOMAIN + "_updated", refresh))

    @property
    def is_on(self):
        if self.unique_id in ("watering", "rain_delay"):
            return self.rt.garden.values.get(self.unique_id)
        if self.unique_id == "possible_leak":
            return self.rt.leaks.alarm if self.rt.leaks.rate is not None else None
        if self.unique_id == "supply_interruption":
            status = self.rt.monitor.status
            return None if status == "Reading unavailable" else status == "Possible interruption"
        meter = self.rt.meter
        return None if meter.current is None else meter.current > meter.target
