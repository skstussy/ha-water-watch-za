"""Visual automation triggers for the Water Watch device."""

from homeassistant.components.device_automation import (
    DEVICE_TRIGGER_BASE_SCHEMA,
    InvalidDeviceAutomationConfig,
)
from homeassistant.core import Context, HassJob, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .config_flow import vol
from .const import DOMAIN, TRIGGERS

TRIGGER_SCHEMA = DEVICE_TRIGGER_BASE_SCHEMA.extend({vol.Required("type"): vol.In(TRIGGERS)})


def valid(hass, device_id):
    device = dr.async_get(hass).async_get(device_id)
    return device and (DOMAIN, DOMAIN) in device.identifiers


async def async_get_triggers(hass, device_id):
    if not valid(hass, device_id):
        return []
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    city = bool(entries and entries[0].runtime_data.city)
    return [
        dict(platform="device", domain=DOMAIN, device_id=device_id, type=k)
        for k in TRIGGERS
        if (entries and entries[0].runtime_data.monitor if k == "household" else city or k == "low")
    ]


async def async_attach_trigger(hass, config, action, trigger_info):
    if not valid(hass, config["device_id"]):
        raise InvalidDeviceAutomationConfig("Unknown water monitor")
    job = HassJob(action, "Water Watch ZA")

    @callback
    def match(kind, row):
        if kind != config["type"]:
            return
        payload = {
            **trigger_info["trigger_data"],
            "platform": "device",
            "domain": DOMAIN,
            "type": kind,
            "device_id": config["device_id"],
            "description": TRIGGERS[kind],
            **{k: v for k, v in row.items() if k not in ("dams", "rings")},
        }
        hass.async_run_hass_job(job, {"trigger": payload}, Context())

    return async_dispatcher_connect(hass, DOMAIN + "_event", match)
