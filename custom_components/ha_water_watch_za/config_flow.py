"""One shared installation with a searchable area picker."""

import json
from pathlib import Path

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector as s
from homeassistant.helpers.aiohttp_client import async_get_clientsession

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from .const import DOMAIN, GIS, INTERVALS, REGIONS
from .model import suburbs_at
from .providers import Client, Down


async def boundaries(hass):
    client = hass.data.get(DOMAIN) or hass.data.setdefault(
        DOMAIN + "_setup", Client(async_get_clientsession(hass))
    )
    return await client.get(GIS)


def names():
    return list(json.loads((Path(__file__).parent / "www/suburbs.json").read_text(encoding="utf8")))


def number(minimum, maximum, step):
    return s.NumberSelector(
        s.NumberSelectorConfig(min=minimum, max=maximum, step=step, mode=s.NumberSelectorMode.BOX)
    )


class Setup:
    async def region_form(self, step, user_input):
        if user_input is None:
            return self.async_show_form(
                step_id=step,
                data_schema=vol.Schema(
                    {vol.Required("region", default=self.old.get("region", "CPT")): vol.In(REGIONS)}
                ),
            )
        self.region = user_input["region"]
        self.choices = []
        self.detected = []
        if self.region == "CPT":
            self.choices = await self.hass.async_add_executor_job(names)
            point = (self.hass.config.longitude, self.hass.config.latitude)
            if 18 < point[0] < 19.5 and -35 < point[1] < -33:
                try:
                    data = await boundaries(self.hass)
                    found = await self.hass.async_add_executor_job(
                        suburbs_at, data["features"], point
                    )
                    self.detected = [v for v in found if v in self.choices]
                except (Down, KeyError, ValueError, TypeError, IndexError):
                    pass
        return await self.async_step_settings()

    async def async_step_settings(self, user_input=None):
        city = self.region == "CPT"
        errors = {}
        if user_input is not None:
            if city and not user_input.get("suburbs") and not user_input.get("radius"):
                errors["suburbs"] = "choose_area"
            elif user_input.get("leak_watch") and not user_input.get("supply_flow"):
                errors["supply_flow"] = "need_flow"
            elif user_input.get("leak_watch") and user_input.get(
                "spike_rate", 25
            ) <= user_input.get("leak_rate", 0.5):
                errors["spike_rate"] = "spike_limit"
            else:
                settings = {"region": self.region, **user_input}
                if isinstance(self, config_entries.OptionsFlow):
                    return self.async_create_entry(title="", data=settings)
                return self.async_create_entry(title="Water Watch ZA", data=settings)

        def field(key, default):
            return vol.Required(
                key, default=(user_input or {}).get(key, self.old.get(key, default))
            )

        fields = {}
        if city:
            fields[field("suburbs", self.detected)] = s.SelectSelector(
                s.SelectSelectorConfig(
                    options=self.choices, multiple=True, mode=s.SelectSelectorMode.DROPDOWN
                )
            )
            fields[field("radius", 0)] = number(0, 50, 1)
            fields[field("marker", False)] = bool
            fields[field("rainfall", False)] = bool
        fields[field("threshold", 50)] = number(1, 100, 1)
        for key in ("supply_pressure", "supply_flow", "usage_meter"):
            fields[vol.Optional(key)] = s.EntitySelector(s.EntitySelectorConfig(domain="sensor"))
        fields[field("low_bar", 0.5)] = number(0.1, 10, 0.1)
        fields[field("low_minutes", 2)] = number(1, 30, 1)
        fields[field("meter_total", False)] = bool
        fields[field("daily_target", 0)] = number(0, 1000000, 1)
        fields[field("leak_watch", False)] = bool
        fields[field("leak_rate", 0.5)] = number(0.1, 1000, 0.1)
        fields[field("leak_minutes", 60)] = number(2, 1440, 1)
        fields[field("night_minutes", 20)] = number(2, 300, 1)
        fields[field("spike_rate", 25)] = number(0.5, 5000, 0.1)
        fields[vol.Optional("irrigation")] = s.EntitySelector(
            s.EntitySelectorConfig(domain=["switch", "binary_sensor", "input_boolean", "valve"])
        )
        for src, (default, low, high, step) in INTERVALS.items():
            if city or src == "province":
                fields[field(src, default)] = number(low, high, step)
        advice = (
            (
                "Home match: " + ", ".join(self.detected)
                if self.detected
                else "Select your suburbs or a home radius."
            )
            if city
            else "Weekly provincial dam storage and household sensors. City alerts and restrictions are available only for Cape Town."
        )
        return self.async_show_form(
            step_id="settings",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(fields), user_input or self.old
            ),
            errors=errors,
            description_placeholders={"region": REGIONS[self.region], "advice": advice},
        )


class WaterFlow(Setup, config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        self.old = {}
        return await self.region_form("user", user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()


class Options(Setup, config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        self.old = self.config_entry.options or self.config_entry.data
        return await self.region_form("init", user_input)
