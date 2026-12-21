"""Recorder-friendly entity states. Detailed maps are served only on request."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import PERCENTAGE
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, GARDEN_SENSORS, NAME, SENSORS

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    runtime = entry.runtime_data
    keys = (
        set(SENSORS) - {"daily_consumption", "household"}
        if runtime.city
        else {"overview", "health", "province", "storage_trend"}
    )
    keys.difference_update(GARDEN_SENSORS)
    if runtime.garden:
        cfg = runtime.garden.cfg
        if cfg.get("weather"):
            keys.add("local_rain")
        if cfg["roofs"]:
            keys.add("collection")
        if runtime.supports("overflow"):
            keys.update(("headroom", "overflow"))
        if runtime.garden.rain:
            keys.add("rain_used")
            if runtime.meter:
                keys.add("independence")
                if runtime.options.get("tiers"):
                    keys.add("rain_savings")
    keys.add("assessment")
    keys.difference_update({"combined_storage", "cycle_cost"})
    if runtime.reserves:
        keys.add("combined_storage")
    if runtime.meter and runtime.options.get("tiers"):
        keys.add("cycle_cost")
    if runtime.monitor:
        keys.add("household")
    if runtime.meter:
        keys.add("daily_consumption")
    async_add_entities(WaterSensor(runtime, k) for k in SENSORS if k in keys)


class WaterSensor(SensorEntity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, runtime, key):
        self.rt = runtime
        self.key = key
        self._attr_unique_id = key
        self._attr_name, icon = SENSORS[key]
        self._attr_icon = "mdi:" + icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, DOMAIN)},
            name=NAME,
            manufacturer="skstussy",
            model="Water monitor",
            entry_type=DeviceEntryType.SERVICE,
        )
        if key == "local_rain":
            self._attr_native_unit_of_measurement = "mm"
        if key in ("cycle_cost", "rain_savings"):
            self._attr_native_unit_of_measurement = "ZAR"
            self._attr_device_class = SensorDeviceClass.MONETARY
        if key in (
            "daily_consumption",
            "combined_storage",
            "rain_used",
            "collection",
            "headroom",
            "overflow",
        ):
            self._attr_native_unit_of_measurement = "L"
        if key == "storage_trend":
            self._attr_native_unit_of_measurement = "pp/week"
        if key == "duration_30d":
            self._attr_native_unit_of_measurement = "min"
            self._attr_device_class = SensorDeviceClass.DURATION
        if key in ("storage", "province", "independence"):
            self._attr_native_unit_of_measurement = PERCENTAGE
        if key in ("next_start", "forecast"):
            self._attr_device_class = SensorDeviceClass.TIMESTAMP

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

        @callback
        def refresh():
            self.async_write_ha_state()

        self.async_on_remove(async_dispatcher_connect(self.hass, DOMAIN + "_updated", refresh))
        if self.key in ("next_start", "forecast", "supply", "duration_30d", "incidents_30d"):
            self.async_on_remove(async_dispatcher_connect(self.hass, DOMAIN + "_clock", refresh))

    @property
    def native_value(self):
        return self.rt.value(self.key)

    @property
    def available(self):
        src = {"next_start": "planned", "forecast": "unplanned"}.get(self.key, self.key)
        return src not in self.rt.feeds or self.rt.get(src) is not None

    @property
    def extra_state_attributes(self):
        if self.key == "overview":
            return {
                "water_watch_za": True,
                "region": self.rt.options["region"],
                "revision": self.rt.revision,
                "updated": max(self.rt.updated.values(), default=None),
            }
        if self.key == "health":
            return {
                "providers": list(self.rt.feeds),
                "unavailable": [s for s in self.rt.feeds if self.rt.get(s) is None],
            }
        data = self.rt.get(self.key)
        if isinstance(data, dict):
            return {k: v for k, v in data.items() if k != "dams"}
        if isinstance(data, list):
            return {"local_ids": [r["id"] for r in data if r["local"] and not r["closed"]][:60]}
        return {}
