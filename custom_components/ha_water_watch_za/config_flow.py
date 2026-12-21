"""One shared installation with a searchable area picker."""

import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector as s
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .municipal import CITIES

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from .const import DOMAIN, GIS, INTERVALS, REGIONS
from .model import suburbs_at
from .planning import diagnostics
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


def valid_name(item, others):
    item["name"] = item["name"].strip()
    return 1 <= len(item["name"]) <= 40 and all(
        r["name"].casefold() != item["name"].casefold() for r in others
    )


class Setup:
    async def region_form(self, step, user_input):
        if user_input is None:
            fields = {
                vol.Required("region", default=self.old.get("region", "CPT")): vol.In(REGIONS)
            }
            if step == "init":
                choices = {
                    "all": "Location and all settings",
                    "locations": "Watch locations and calendars",
                    "garden": "Rain & Garden",
                    "consumption": "Consumption and billing",
                    "supply": "Supply monitoring",
                    "sources": "Data sources",
                    "review": "Diagnostics",
                }
                if self.old.get("tanks"):
                    choices["reserve"] = "Reserve and alert thresholds"
                fields[vol.Required("section", default="all")] = vol.In(choices)
            return self.async_show_form(step_id=step, data_schema=vol.Schema(fields))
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
        part = user_input.get("section", "all")
        if part != "all" and self.region == self.old.get("region"):
            self.draft = dict(self.old)
            if part == "supply":
                for key in ("supply_pressure", "supply_flow", "irrigation"):
                    self.draft.pop(key, None)
            if part == "consumption":
                for key in ("tiers", "billing_day", "fixed_charge", "sewer_rate", "budget"):
                    self.draft.pop(key, None)
            self.steps = [part] + ([] if part == "review" else ["review"])
            return await self.advance()
        self.draft = {"region": self.region}
        return await self.async_step_settings()

    def form(self, step, fields, values=None, errors=None, **params):
        return self.async_show_form(
            step_id=step,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), values or self.old),
            errors=errors or {},
            description_placeholders=params,
        )

    def field(self, key, default):
        return vol.Required(key, default=self.old.get(key, default))

    async def async_step_settings(self, user_input=None):
        city = self.region == "CPT"
        fields = {}
        if city:
            fields[self.field("suburbs", self.detected)] = s.SelectSelector(
                s.SelectSelectorConfig(
                    options=self.choices, multiple=True, mode=s.SelectSelectorMode.DROPDOWN
                )
            )
            fields[self.field("radius", 0)] = number(0, 50, 1)
            fields[self.field("marker", False)] = bool
            fields[self.field("rainfall", False)] = bool
        fields[self.field("threshold", 50)] = number(1, 100, 1)
        fields[vol.Required("tank_count", default=len(self.old.get("tanks", [])))] = number(
            0, 12, 1
        )
        fields[vol.Required("consumption", default=bool(self.old.get("usage_meter")))] = bool
        fields[
            vol.Required(
                "supply",
                default=bool(self.old.get("supply_pressure") or self.old.get("supply_flow")),
            )
        ] = bool
        fields[vol.Required("custom_refresh", default=False)] = bool
        fields[vol.Required("watch", default=False)] = bool
        fields[vol.Required("edit_garden", default=False)] = bool
        errors = {}
        if user_input is not None:
            if not float(user_input["tank_count"]).is_integer():
                errors["tank_count"] = "whole_number"
            elif city and not user_input.get("suburbs") and not user_input.get("radius"):
                errors["suburbs"] = "choose_area"
            else:
                for key in ("suburbs", "radius", "marker", "rainfall", "threshold"):
                    if key in user_input:
                        self.draft[key] = user_input[key]
                self.count = int(user_input["tank_count"])
                self.draft["tanks"] = []
                self.steps = ["reserve"] + ["tank"] * self.count if self.count else []
                if user_input["consumption"]:
                    self.steps.append("consumption")
                if user_input["supply"]:
                    self.steps.append("supply")
                if user_input["custom_refresh"]:
                    self.steps.append("sources")
                else:
                    for k in INTERVALS:
                        if k in self.old and (city or k == "province"):
                            self.draft[k] = self.old[k]
                for key in ("places", "calendar_reserve", "garden"):
                    if key in self.old:
                        self.draft[key] = self.old[key]
                if user_input["watch"]:
                    self.steps.append("locations")
                if user_input.get("edit_garden"):
                    self.steps.append("garden")
                self.steps.append("review")
                return await self.advance()
        advice = (
            ("Home match · " + ", ".join(self.detected))
            if self.detected
            else (
                "Watch suburbs or an area around home."
                if city
                else "Weekly provincial dam reports. Municipal notices are available in Cape Town."
            )
        )
        return self.form(
            "settings", fields, user_input, errors, region=REGIONS[self.region], advice=advice
        )

    async def advance(self):
        return await getattr(self, "async_step_" + self.steps.pop(0))()

    async def async_step_garden(self, user_input=None):
        prior = self.old.get("garden", {})
        fields = {
            vol.Required("enabled", default=True): bool,
            vol.Optional("weather"): s.EntitySelector(s.EntitySelectorConfig(domain="weather")),
            vol.Optional("gauge"): s.EntitySelector(s.EntitySelectorConfig(domain="sensor")),
            vol.Required("roof_count", default=len(prior.get("roofs", []))): number(0, 12, 1),
            vol.Required("zone_count", default=len(prior.get("zones", []))): number(0, 12, 1),
            vol.Required(
                "draw", default=prior.get("draw", self.draft.get("typical_use", 0))
            ): number(0, 1000000, 1),
            vol.Optional("rain_meter"): s.EntitySelector(s.EntitySelectorConfig(domain="sensor")),
            vol.Required("rain_total", default=prior.get("rain_total", False)): bool,
            vol.Required("investment", default=prior.get("investment", 0)): number(0, 100000000, 1),
            vol.Required("monthly_goal", default=prior.get("monthly_goal", 0)): number(
                0, 100000000, 1
            ),
            vol.Required("annual_goal", default=prior.get("annual_goal", 0)): number(
                0, 1000000000, 1
            ),
        }
        errors = {}
        if user_input is not None:
            if not user_input["enabled"]:
                self.draft.pop("garden", None)
                return await self.advance()
            errors = {
                k: "whole_number"
                for k in ("roof_count", "zone_count")
                if not float(user_input[k]).is_integer()
            }
            if user_input["roof_count"] and not user_input.get("weather"):
                errors["weather"] = "need_weather"
            if user_input.get("rain_meter") and user_input["rain_meter"] == self.draft.get(
                "usage_meter"
            ):
                errors["rain_meter"] = "need_separate_meter"
            if not any(user_input.get(k) for k in ("weather", "gauge", "zone_count", "rain_meter")):
                errors["base"] = "need_garden"
            if not errors:
                self.draft["garden"] = dict(user_input, roofs=[], zones=[])
                self.steps[:0] = ["roof"] * int(user_input["roof_count"]) + ["zone"] * int(
                    user_input["zone_count"]
                )
                return await self.advance()
        return self.form("garden", fields, user_input or prior, errors)

    async def async_step_roof(self, user_input=None):
        garden = self.draft["garden"]
        roofs = garden["roofs"]
        i = len(roofs)
        previous = self.old.get("garden", {}).get("roofs", [])
        prior = previous[i] if i < len(previous) else {}
        choices = {"none": "Estimate collection only"}
        choices.update(
            {t["entity"]: f"{t['name']} · {t['entity']}" for t in self.draft.get("tanks", [])}
        )
        default = prior.get("tank", "none")
        fields = {
            vol.Required("name", default=prior.get("name", f"Roof {i + 1}")): str,
            vol.Required("area", default=prior.get("area", 100)): number(0.1, 100000, 0.1),
            vol.Required("efficiency", default=prior.get("efficiency", 85)): number(1, 100, 1),
            vol.Required("flush", default=prior.get("flush", 0)): number(0, 1000000, 0.1),
            vol.Required("tank", default=default if default in choices else "none"): vol.In(
                choices
            ),
        }
        if user_input is not None and valid_name(user_input, roofs):
            roofs.append(user_input)
            return await self.advance()
        return self.form(
            "roof",
            fields,
            user_input,
            {"name": "place_name"} if user_input else {},
            index=str(i + 1),
            count=str(int(garden["roof_count"])),
        )

    async def async_step_zone(self, user_input=None):
        garden = self.draft["garden"]
        zones = garden["zones"]
        i = len(zones)
        previous = self.old.get("garden", {}).get("zones", [])
        prior = previous[i] if i < len(previous) else {}
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        fields = {
            vol.Required("name", default=prior.get("name", f"Zone {i + 1}")): str,
            vol.Required("kind", default=prior.get("kind", "Lawn")): vol.In(
                ["Lawn", "Flowers", "Vegetables", "Trees", "Other"]
            ),
            vol.Optional("soil"): s.EntitySelector(s.EntitySelectorConfig(domain="sensor")),
            vol.Required("target", default=prior.get("target", 35)): number(1, 100, 1),
            vol.Optional("watering"): s.EntitySelector(
                s.EntitySelectorConfig(domain=["switch", "binary_sensor", "input_boolean", "valve"])
            ),
            vol.Required("interval", default=prior.get("interval", 2)): number(1, 14, 1),
            vol.Required("need", default=prior.get("need", 5)): number(0.1, 100, 0.1),
            vol.Required(
                "weekdays", default=prior.get("weekdays", [str(n) for n in range(7)])
            ): s.SelectSelector(
                s.SelectSelectorConfig(
                    options=[{"value": str(n), "label": d} for n, d in enumerate(days)],
                    multiple=True,
                )
            ),
        }
        errors = {}
        if user_input is not None:
            if not valid_name(user_input, zones):
                errors["name"] = "place_name"
            if not user_input["weekdays"]:
                errors["weekdays"] = "need_days"
            if not float(user_input["interval"]).is_integer():
                errors["interval"] = "whole_number"
            if not errors:
                unchanged = all(user_input.get(k) == prior.get(k) for k in ("name", "watering"))
                zones.append(dict(user_input, key=prior["key"] if unchanged else uuid4().hex[:16]))
                return await self.advance()
        return self.form(
            "zone",
            fields,
            user_input or prior,
            errors,
            index=str(i + 1),
            count=str(int(garden["zone_count"])),
        )

    async def async_step_locations(self, user_input=None):
        if user_input is not None and float(user_input["place_count"]).is_integer():
            self.place_count = int(user_input["place_count"])
            self.draft["places"] = []
            self.draft["calendar_reserve"] = user_input.get("calendar_reserve", False)
            self.steps[:0] = ["place"] * self.place_count
            return await self.advance()
        fields = {
            vol.Required("place_count", default=len(self.old.get("places", []))): number(0, 8, 1)
        }
        if self.region == "CPT":
            fields[self.field("calendar_reserve", False)] = bool
        return self.form(
            "locations", fields, user_input, {"place_count": "whole_number"} if user_input else {}
        )

    async def async_step_place(self, user_input=None):
        places = self.draft["places"]
        i = len(places)
        previous = self.old.get("places", [])
        prior = previous[i] if i < len(previous) else {}
        values = {**prior, "areas": ", ".join(prior.get("areas", []))}
        if prior.get("point"):
            values["pin"] = {"longitude": prior["point"][0], "latitude": prior["point"][1]}
        lon, lat = self.hass.config.longitude, self.hass.config.latitude
        suggested = {"G": "JHB", "EC": "NMB", "KN": "ETH", "WC": "CPT"}.get(self.region, "CPT")
        if 28.0 <= lon <= 28.6 and -26.02 <= lat <= -25.4:
            suggested = "TSH"
        elif 28.17 <= lon <= 28.65 and -26.6 <= lat < -26.02:
            suggested = "EKU"
        fields = {
            vol.Required(
                "name",
                default=prior.get(
                    "name",
                    "Office"
                    if self.region == "CPT" and i == 0
                    else "Home"
                    if i == 0
                    else f"Location {i + 1}",
                ),
            ): str,
            vol.Required("city", default=prior.get("city", suggested)): vol.In(CITIES),
            vol.Optional("areas"): str,
            vol.Optional("pin"): s.LocationSelector(),
            vol.Required("radius", default=prior.get("radius", 0)): number(0, 50, 1),
            vol.Required("marker", default=prior.get("marker", False)): bool,
        }
        errors = {}
        if user_input is not None:
            pin = user_input.get("pin")
            city = user_input["city"]
            radius = user_input["radius"]
            name = user_input["name"].strip()
            areas = list(
                dict.fromkeys(
                    x.strip() for x in user_input.get("areas", "").split(",") if x.strip()
                )
            )
            if not 1 <= len(name) <= 40 or any(
                p["name"].casefold() == name.casefold() for p in places
            ):
                errors["name"] = "place_name"
            elif radius and city != "CPT":
                errors["radius"] = "radius_city"
            elif (radius or user_input["marker"]) and not pin:
                errors["pin"] = "need_pin"
            elif pin and not (15 <= pin["longitude"] <= 34 and -36 <= pin["latitude"] <= -21):
                errors["pin"] = "need_pin"
            elif (
                (not areas and not radius and city != "EKU")
                or len(areas) > 20
                or any(not 2 <= len(n) <= 80 for n in areas)
            ):
                errors["areas"] = "place_area"
            else:
                point = [round(pin["longitude"], 4), round(pin["latitude"], 4)] if pin else None
                place = dict(
                    name=name,
                    city=city,
                    areas=areas,
                    radius=radius,
                    point=point,
                    marker=user_input["marker"],
                )
                unchanged = all(
                    prior.get(k) == place[k] for k in ("city", "areas", "radius", "point", "name")
                )
                place["key"] = prior["key"] if unchanged else uuid4().hex[:16]
                places.append(place)
                return await self.advance()
        return self.form(
            "place",
            fields,
            user_input or values,
            errors,
            index=str(i + 1),
            count=str(self.place_count),
        )

    async def async_step_reserve(self, user_input=None):
        fields = {
            self.field("tank_low", 25): number(1, 99, 1),
            self.field("tank_critical", 10): number(0, 98, 1),
            self.field("typical_use", 0): number(0, 1000000, 1),
            self.field("emergency", 0): number(0, 10000000, 1),
        }
        errors = {}
        if user_input is not None:
            if user_input["tank_critical"] >= user_input["tank_low"]:
                errors["tank_critical"] = "tank_limit"
            else:
                self.draft.update(user_input)
                return await self.advance()
        return self.form("reserve", fields, user_input, errors)

    async def async_step_tank(self, user_input=None):
        tanks = self.draft["tanks"]
        i = len(tanks)
        old = self.old.get("tanks", [])
        prior = old[i] if i < len(old) else {}
        fields = {
            vol.Required("name", default=prior.get("name", f"Tank {i + 1}")): str,
            vol.Required("entity"): s.EntitySelector(s.EntitySelectorConfig(domain="sensor")),
            vol.Required("capacity", default=prior.get("capacity", 5000)): number(1, 10000000, 1),
            vol.Required("included", default=prior.get("included", True)): bool,
        }
        errors = {}
        if user_input is not None:
            if any(t["entity"] == user_input["entity"] for t in tanks):
                errors["entity"] = "duplicate"
            elif not 1 <= len(user_input["name"].strip()) <= 60:
                errors["name"] = "tank_name"
            else:
                tanks.append(user_input)
                return await self.advance()
        return self.form(
            "tank", fields, user_input or prior, errors, index=str(i + 1), count=str(self.count)
        )

    async def async_step_consumption(self, user_input=None):
        if user_input is not None:
            self.draft.update(user_input)
            if self.draft.pop("costs"):
                self.steps.insert(0, "billing")
            return await self.advance()
        return self.form(
            "consumption",
            {
                vol.Required("usage_meter"): s.EntitySelector(
                    s.EntitySelectorConfig(domain="sensor")
                ),
                self.field("meter_total", False): bool,
                self.field("daily_target", 0): number(0, 1000000, 1),
                vol.Required("costs", default=bool(self.old.get("tiers"))): bool,
            },
        )

    async def async_step_billing(self, user_input=None):
        errors = {}
        if user_input is not None:
            errors = {
                k: "whole_number"
                for k in ("blocks", "billing_day")
                if not float(user_input[k]).is_integer()
            }
        if user_input is not None and not errors:
            self.draft.update(user_input)
            self.blocks = int(self.draft.pop("blocks"))
            self.draft["tiers"] = []
            self.steps[:0] = ["tier"] * self.blocks
            return await self.advance()
        return self.form(
            "billing",
            {
                self.field("billing_day", 1): number(1, 31, 1),
                self.field("fixed_charge", 0): number(0, 1000000, 0.01),
                self.field("sewer_rate", 0): number(0, 100000, 0.01),
                self.field("budget", 0): number(0, 10000000, 0.01),
                vol.Required("blocks", default=len(self.old.get("tiers", [])) or 1): number(
                    1, 12, 1
                ),
            },
            user_input,
            errors,
        )

    async def async_step_tier(self, user_input=None):
        tiers = self.draft["tiers"]
        i = len(tiers)
        old = self.old.get("tiers", [])
        prior = old[i] if i < len(old) else {}
        fields = {}
        if i:
            fields[vol.Required("start")] = number(0.001, 1000000, 0.001)
        fields[vol.Required("rate")] = number(0, 100000, "any")
        errors = {}
        if user_input is not None:
            if i and user_input["start"] <= tiers[-1]["start"]:
                errors["start"] = "tier_order"
            else:
                tiers.append({"start": 0, **user_input})
                return await self.advance()
        return self.form(
            "tier",
            fields,
            user_input or prior,
            errors,
            index=str(i + 1),
            count=str(self.blocks),
            note=f"Start above {tiers[-1]['start']:g} kL." if i else "This block starts at 0 kL.",
        )

    async def async_step_supply(self, user_input=None):
        errors = {}
        if user_input is not None:
            if user_input.get("leak_watch") and not user_input.get("supply_flow"):
                errors["supply_flow"] = "need_flow"
            elif (
                user_input.get("leak_watch") and user_input["spike_rate"] <= user_input["leak_rate"]
            ):
                errors["spike_rate"] = "spike_limit"
            else:
                self.draft.update(user_input)
                return await self.advance()
        fields = {
            vol.Optional(k): s.EntitySelector(s.EntitySelectorConfig(domain="sensor"))
            for k in ("supply_pressure", "supply_flow")
        }
        fields.update(
            {
                self.field("low_bar", 0.5): number(0.1, 10, 0.1),
                self.field("low_minutes", 2): number(1, 30, 1),
                self.field("recovery_minutes", 0): number(0, 120, 1),
                self.field("leak_watch", False): bool,
                self.field("leak_rate", 0.5): number(0.1, 1000, 0.1),
                self.field("leak_minutes", 60): number(2, 1440, 1),
                self.field("night_minutes", 20): number(2, 300, 1),
                self.field("spike_rate", 25): number(0.5, 5000, 0.1),
                vol.Optional("irrigation"): s.EntitySelector(
                    s.EntitySelectorConfig(
                        domain=["switch", "binary_sensor", "input_boolean", "valve"]
                    )
                ),
            }
        )
        return self.form("supply", fields, user_input, errors)

    async def async_step_sources(self, user_input=None):
        if user_input is not None:
            self.draft.update(user_input)
            return await self.advance()
        return self.form(
            "sources",
            {
                self.field(k, default): number(low, high, step)
                for k, (default, low, high, step) in INTERVALS.items()
                if self.region == "CPT" or k == "province"
            },
        )

    async def async_step_review(self, user_input=None):
        garden = self.draft.get("garden")
        if garden:
            ids = {t["entity"] for t in self.draft.get("tanks", [])} | {"none"}
            if any(r["tank"] not in ids for r in garden["roofs"]) or (
                garden.get("rain_meter") and garden["rain_meter"] == self.draft.get("usage_meter")
            ):
                self.steps = ["review"]
                return await self.async_step_garden()
        if user_input is not None:
            action = user_input["action"]
            if action == "save":
                title = "" if isinstance(self, config_entries.OptionsFlow) else "Water Watch ZA"
                return self.async_create_entry(title=title, data=self.draft)
            if action == "edit":
                self.old = self.draft
                self.draft = {"region": self.region}
                return await self.async_step_settings()
        checks = diagnostics(self.draft, self.hass.states, datetime.now(UTC))
        lines = [f"{c['name']} · {c['value']} · {c['error'] or 'OK'}" for c in checks]
        status = "Review sensor warnings" if any(c["error"] for c in checks) else "Ready to save"
        return self.form(
            "review",
            {
                vol.Required("action", default="save"): vol.In(
                    {
                        "save": "Save settings",
                        "refresh": "Refresh readings",
                        "edit": "Edit settings",
                    }
                )
            },
            status=status,
            readings="\n\n".join(lines) or "No household sensors selected.",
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
