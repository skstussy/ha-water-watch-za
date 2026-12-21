"""Water Watch ZA. One set of coordinators shared by every card."""

import logging
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path

from .analytics import SAST, LeakWatch, Meter
from .const import DOMAIN, GARDEN_TRIGGERS, INTERVALS, NAME, PROVINCES
from .garden import Garden, forecast_days
from .household import SupplyMonitor, assess, local_context
from .model import Transitions, instant
from .municipal import ENDPOINTS, place_changes, places_view
from .outlook import outlook
from .planning import Reserves, bill
from .providers import Client, Down
from .reliability import Reliability
from .water import RESERVOIRS, observe, overdue_events, summary, supply

_LOGGER = logging.getLogger(__name__)


def _validate_config(config: dict) -> dict:
    """Keep the offline preview importable without Home Assistant installed."""
    from homeassistant.helpers import config_validation as cv

    return cv.config_entry_only_config_schema(DOMAIN)(config)


CONFIG_SCHEMA = _validate_config


async def async_setup(hass, config):
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    from .notifications import setup

    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"/{DOMAIN}", str(Path(__file__).parent / "www"), False)]
    )
    add_extra_js_url(hass, f"/{DOMAIN}/water-watch.js?v=0.8.0")
    hass.data[DOMAIN] = hass.data.pop(DOMAIN + "_setup", None) or Client(
        async_get_clientsession(hass)
    )
    await setup(hass)
    return True


class Runtime:
    def __init__(self, hass, entry):
        self.entry = entry
        self.hass = hass
        self.options = entry.options or entry.data
        self.city = self.options["region"] == "CPT"
        self.point = (hass.config.longitude, hass.config.latitude)
        self.feeds = {}
        self.events = Transitions()
        self.updated = {}
        self.failures = {}
        self.retry = {}
        self.revision = 0
        self.log = {}
        self.last_test = {}
        self.place_samples = {}
        self.analytics = {}
        self.projections = {}
        self.meter = None
        self.reserves = None
        self.timeline = None
        self.billing = None
        self.garden = None
        self.weather_due = None
        self.fetching = False
        self.leaks = (
            LeakWatch(self.options)
            if self.options.get("leak_watch") and self.options.get("supply_flow")
            else None
        )
        self.monitor = SupplyMonitor(self.options) if self.options.get("supply_pressure") else None

    def supports(self, kind):
        if kind in GARDEN_TRIGGERS:
            if not self.garden:
                return False
            cfg = self.garden.cfg
            if kind == "overflow":
                return any(r["tank"] != "none" for r in cfg["roofs"])
            return bool(cfg["zones"] and (kind == "watering" or cfg.get("weather")))
        if kind == "place":
            return bool(self.options.get("places"))
        if kind == "budget":
            return bool(self.meter and self.options.get("tiers") and self.options.get("budget"))
        if kind in ("tank_low", "tank_critical"):
            return bool(self.options.get("tanks"))
        if kind == "preparedness":
            return self.city and any(t.get("included", True) for t in self.options.get("tanks", []))
        if kind in ("household", "recovery"):
            return self.monitor is not None
        if kind == "leak":
            return self.leaks is not None
        return self.city or kind == "low"

    def get(self, src):
        c = self.feeds.get(src)
        return c.data if c and c.last_update_success else None

    def value(self, key):
        if self.garden and key in self.garden.values:
            return self.garden.values[key]
        if key == "assessment":
            return assess(
                self.monitor,
                self.get("unplanned") if self.city else None,
                self.get("planned") if self.city else None,
                datetime.now(UTC),
            )["label"]
        if key == "combined_storage":
            return (
                sum(r["litres"] for r in self.reserves.rows)
                if self.reserves.rows and all(r["litres"] is not None for r in self.reserves.rows)
                else None
            )
        if key == "cycle_cost":
            return self.billing["total"] if self.billing and self.billing["complete"] else None
        if key == "daily_consumption":
            return self.meter.current
        if key == "storage_trend":
            return (self.projections.get("storage" if self.city else "province") or {}).get(
                "weekly"
            )
        if key == "household":
            return self.monitor.status
        if key == "supply":
            return supply(self.get("unplanned"), self.get("planned"), datetime.now(UTC))
        if key in ("incidents_30d", "duration_30d"):
            return summary(self.log, datetime.now(UTC))[
                "count" if key == "incidents_30d" else "minutes"
            ]
        if key == "health":
            return sum(self.get(k) is not None for k in self.feeds)
        if key == "overview":
            if not self.city:
                return "Provincial"
            totals = [self.value(k) for k in ("planned", "unplanned")]
            return (
                "Checking" if None in totals else ("Notices" if sum(totals) else "No local notices")
            )
        if key in ("storage", "province", "restriction"):
            data = self.get(key)
            return data.get("level" if key == "restriction" else "percent") if data else None
        group = "planned" if key == "next_start" else "unplanned" if key == "forecast" else key
        rows = self.get(group)
        if rows is None:
            return None
        rows = [r for r in rows if r["local"] and not r["closed"]]
        if key in ("planned", "unplanned"):
            return len(rows)
        field = "start" if key == "next_start" else "end"
        now = datetime.now(UTC)
        return min((t for r in rows if (t := instant(r[field])) and t > now), default=None)

    def dashboard(self):
        province = "WC" if self.city else self.options["region"]
        return {
            "city": self.city,
            "places": places_view(self, datetime.now(UTC)),
            "outages": summary(self.log, datetime.now(UTC)) if self.city else None,
            "supply": self.value("supply") if self.city else None,
            "sites": RESERVOIRS if self.city else {},
            "provinceName": PROVINCES[province],
            "region": self.options["region"],
            "suburbs": self.options.get("suburbs", []),
            "radius": self.options.get("radius", 0),
            "home": [round(x, 3) for x in self.point] if self.options.get("marker") else None,
            "threshold": self.options.get("threshold", 50),
            "outlook": self.projections,
            "feeds": {
                src: (self.get(src) or [])[-366:]
                if src == "history" and self.get(src) is not None
                else self.get(src)
                for src in self.feeds
                if src not in ENDPOINTS and (self.city or src not in ("planned", "unplanned"))
            },
            "usage": self.hass.data[DOMAIN].usage(),
            "health": {
                src: dict(
                    last=self.updated.get(src),
                    retry=self.retry.get(src),
                    minutes=c.update_interval.total_seconds() / 60,
                    ok=self.get(src) is not None,
                    error=self.failures.get(src),
                )
                for src, c in self.feeds.items()
            },
        }

    async def read(self, src):
        from homeassistant.helpers.update_coordinator import UpdateFailed

        try:
            result = await self.hass.data[DOMAIN].read(src, self.options, self.point)
        except (
            Down,
            TypeError,
            KeyError,
            IndexError,
            ValueError,
            AttributeError,
            OverflowError,
        ) as exc:
            msg = str(exc) if isinstance(exc, Down) else "Unexpected provider data"
            self.failures[src] = msg
            retry = getattr(exc, "retry", None)
            if retry:
                retry = max(retry, self.feeds[src].update_interval.total_seconds())
            self.retry[src] = (
                datetime.now(UTC)
                + timedelta(seconds=retry or self.feeds[src].update_interval.total_seconds())
            ).isoformat()
            raise UpdateFailed(msg, retry_after=retry) from exc
        self.updated[src] = datetime.now(UTC).isoformat()
        self.failures.pop(src, None)
        self.retry.pop(src, None)
        return result

    def dispatch(self, events):
        from homeassistant.helpers.dispatcher import async_dispatcher_send

        from .notifications import send

        if events:
            for kind, row in events:
                if row.get("local", True):
                    async_dispatcher_send(self.hass, DOMAIN + "_event", kind, row)
            self.entry.async_create_background_task(
                self.hass, send(self.hass, self, events), "Water alerts"
            )

    def changed(self, src):
        from homeassistant.helpers.dispatcher import async_dispatcher_send

        data = self.get(src)
        now = datetime.now(UTC)
        if src in ("history", "storage") and self.city:
            self.projections["storage"] = outlook(
                self.get("storage"), self.get("history"), self.options.get("threshold", 50)
            )
        if src == "province":
            region = "WC" if self.city else self.options["region"]
            reports = self.analytics.setdefault("province", {}).setdefault(region, {})
            if data and data.get("percent") is not None:
                reports[data["date"]] = data["percent"]
                for old in sorted(reports)[:-265]:
                    reports.pop(old)
                self.analytics_store.async_delay_save(lambda: self.analytics, 10)
            self.projections["province"] = outlook(
                data, reports.items(), self.options.get("threshold", 50)
            )
        baseline = src not in self.events.samples
        events = []
        if data is not None and not (src == "province" and self.city):
            events = self.events.update(src, data, now, self.options.get("threshold", 50))
        if src == "unplanned" and self.city:
            if data is None:
                self.log["open"] = []
            else:
                # A City record can briefly disappear before its explicit closure.
                # Only recover a previously observed local incident in this scope.
                if not baseline:
                    closed = {row["id"] for kind, row in events if kind == "resolved"}
                    for row in data:
                        record = self.log.get("records", {}).get(str(row["id"]))
                        if (
                            row["local"]
                            and row["closed"]
                            and row["id"] not in closed
                            and record
                            and not record["closed"]
                        ):
                            events.append(("resolved", row))
                observe(self.log, data, now, self.feeds[src].update_interval.total_seconds())
                events.extend(overdue_events(self.log, data, now, baseline=baseline))
            self.journal.async_delay_save(lambda: self.log, 3)
        if src in ENDPOINTS or src in ("planned", "unplanned"):
            if not self.city:
                events = []
            events.extend(place_changes(self, src, now))
        self.dispatch(events)
        self.revision += 1
        async_dispatcher_send(self.hass, DOMAIN + "_updated")

    def check_supply(self, now):
        from homeassistant.helpers.dispatcher import async_dispatcher_send

        monitor = self.monitor
        if not monitor:
            return
        was_alerted = monitor.alerted
        previous = monitor.status
        states = self.hass.states
        event = monitor.sample(
            states.get(self.options["supply_pressure"]),
            states.get(self.options["supply_flow"]) if self.options.get("supply_flow") else None,
            now,
        )
        if event:
            if self.city:
                event["context"] = local_context(self.get("unplanned"), now)
            self.dispatch([("household", event)])
        elif was_alerted and not monitor.alerted:
            self.dispatch(
                [
                    (
                        "recovery",
                        {
                            "bar": round(monitor.previous, 2),
                            "stable": monitor.stable.total_seconds() / 60,
                        },
                    )
                ]
            )
        if previous != monitor.status:
            self.revision += 1
            async_dispatcher_send(self.hass, DOMAIN + "_updated")

    async def refresh_weather(self):
        """Read only the configured Home Assistant provider. Do not block setup."""
        from asyncio import timeout

        from homeassistant.exceptions import HomeAssistantError

        garden = self.garden
        eid = garden.cfg["weather"]
        try:
            async with timeout(30):
                result = await self.hass.services.async_call(
                    "weather",
                    "get_forecasts",
                    {"entity_id": eid, "type": "daily"},
                    blocking=True,
                    return_response=True,
                )
            state = self.hass.states.get(eid)
            if not state or state.state in ("unknown", "unavailable"):
                raise ValueError
            days = forecast_days(
                result[eid]["forecast"],
                state.attributes.get("precipitation_unit"),
                datetime.now(SAST).date(),
            )
            if not any(v is not None for v in days.values()):
                raise ValueError
            garden.forecast = days
            garden.updated = datetime.now(UTC).isoformat()
            garden.error = None
        except (HomeAssistantError, TimeoutError, ValueError, TypeError, KeyError, AttributeError):
            garden.forecast = {}
            garden.error = "Daily rain amounts unavailable. Check your weather entity."
        finally:
            self.fetching = False
        now = datetime.now(UTC)
        self.weather_due = now + timedelta(minutes=10 if garden.error else 60)
        self.check_usage(now, tick=True)

    def check_usage(self, now, *, tick=False):
        from homeassistant.helpers.dispatcher import async_dispatcher_send

        states = self.hass.states
        changed = False
        flow_changed = False
        if self.meter:
            previous = self.meter.current
            self.meter.sample(states.get(self.options["usage_meter"]), now)
            changed = previous != self.meter.current
            if self.options.get("tiers") and (changed or tick):
                self.billing = bill(self.meter, self.options, now.astimezone(SAST).date())
                b = self.billing
                if (
                    b["budget"]
                    and b["complete"]
                    and b["total"] >= b["budget"]
                    and self.analytics["meter"].get("budget_sent") != b["start"]
                ):
                    self.analytics["meter"]["budget_sent"] = b["start"]
                    self.dispatch([("budget", dict(cost=b["total"], limit=b["budget"]))])
        if self.leaks:
            previous = self.leaks.status
            irrigation = self.options.get("irrigation")
            event = self.leaks.sample(
                states.get(self.options["supply_flow"]),
                states.get(irrigation) if irrigation else None,
                now,
            )
            if event:
                self.dispatch([("leak", event)])
            flow_changed = previous != self.leaks.status
        if self.reserves:
            old_levels = [r["percent"] for r in self.reserves.rows]
            self.dispatch(self.reserves.sample(states, now))
            flow_changed = flow_changed or old_levels != [r["percent"] for r in self.reserves.rows]
        if self.timeline:
            self.timeline.sample(now, self.monitor, self.leaks, self.get("unplanned"))
        if self.garden:
            if (
                self.garden.cfg.get("weather")
                and not self.fetching
                and (not self.weather_due or now >= self.weather_due)
            ):
                self.fetching = True
                self.entry.async_create_background_task(
                    self.hass, self.refresh_weather(), "Home rainfall"
                )
            old = self.garden.data
            self.dispatch(self.garden.sample(states, now, self.reserves, self.meter))
            flow_changed = flow_changed or old != self.garden.data
        if tick and (self.timeline or self.reserves or self.meter or self.garden):
            self.analytics_store.async_delay_save(lambda: self.analytics, 30)
        if (
            changed
            or flow_changed
            or (tick and (self.timeline or self.reserves or self.meter or self.garden))
        ):
            # Publish graph and flow progress once per minute, immediately on alarms.
            if tick or flow_changed:
                self.revision += 1
            async_dispatcher_send(self.hass, DOMAIN + "_updated")

    def tick(self, now):
        from homeassistant.helpers.dispatcher import async_dispatcher_send

        from .notifications import schedule

        self.check_supply(now)
        self.check_usage(now, tick=True)
        schedule(self.hass, self, now)
        # The existing minute clock runs independently of the planned-work feed.
        if self.city and (rows := self.get("unplanned")):
            if events := overdue_events(self.log, rows, now):
                self.journal.async_delay_save(lambda: self.log, 3)
                self.dispatch(events)
        if self.city and self.get("planned") is not None:
            self.dispatch(self.events.reminders(now))
        async_dispatcher_send(self.hass, DOMAIN + "_clock")


async def async_setup_entry(hass, entry):
    from homeassistant.core import callback
    from homeassistant.helpers.event import (
        async_track_state_change_event,
        async_track_time_interval,
    )
    from homeassistant.helpers.storage import Store
    from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

    runtime = entry.runtime_data = Runtime(hass, entry)
    sources = list(INTERVALS) + ["history"] if runtime.city else ["province"]

    codes = {p["city"] for p in runtime.options.get("places", [])}
    sources.extend(sorted(codes.intersection(ENDPOINTS)))
    if not runtime.city and "CPT" in codes:
        sources.extend(["planned", "unplanned"])
    runtime.analytics_store = Store(hass, 1, DOMAIN + ".analytics")
    runtime.analytics = await runtime.analytics_store.async_load() or {}
    if runtime.options.get("garden"):
        runtime.garden = Garden(runtime.options, runtime.analytics.setdefault("garden", {}))
    else:
        runtime.analytics.pop("garden", None)
    if runtime.options.get("tanks"):
        runtime.reserves = Reserves(runtime.options, runtime.analytics.setdefault("tanks", {}))
    else:
        runtime.analytics.pop("tanks", None)
    if runtime.monitor or runtime.leaks:
        runtime.timeline = Reliability(
            runtime.options, runtime.analytics.setdefault("timeline", {})
        )
    if runtime.options.get("usage_meter"):
        runtime.meter = Meter(runtime.options, runtime.analytics.setdefault("meter", {}))
    if runtime.city:
        runtime.journal = Store(hass, 1, DOMAIN + ".incidents")
        previous = await runtime.journal.async_load() or {}
        scope = [sorted(runtime.options.get("suburbs", [])), runtime.options.get("radius", 0)]
        if scope[1]:
            scope.append([round(x, 3) for x in runtime.point])
        runtime.log = previous if previous.get("scope") == scope else {"scope": scope}
        if runtime.options.get("rainfall"):
            sources.append("rain")

    @callback
    def on_change(src):
        runtime.changed(src)

    @callback
    def minute(now):
        runtime.tick(now)

    for src in sources:
        default, minimum, *_ = INTERVALS.get(src, (360, 360) if src == "rain" else (1440, 1440))
        if src in ENDPOINTS:
            default = minimum = 60
        interval = max(minimum, runtime.options.get(src, default))
        coord = runtime.feeds[src] = DataUpdateCoordinator(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{NAME} {src}",
            update_method=partial(runtime.read, src),
            update_interval=timedelta(seconds=interval)
            if src == "unplanned"
            else timedelta(minutes=interval),
        )
        entry.async_on_unload(coord.async_add_listener(partial(on_change, src)))
    await hass.config_entries.async_forward_entry_setups(
        entry, ["sensor", "binary_sensor", "calendar"]
    )
    if runtime.monitor or runtime.meter or runtime.leaks or runtime.reserves or runtime.garden:

        @callback
        def household_changed(event):
            now = datetime.now(UTC)
            runtime.check_supply(now)
            runtime.check_usage(now)

        monitored = {
            runtime.options[k]
            for k in ("supply_pressure", "supply_flow", "usage_meter", "irrigation")
            if runtime.options.get(k)
        }
        monitored.update(t["entity"] for t in runtime.options.get("tanks", []))
        if runtime.garden:
            monitored.update(runtime.garden.sources)
        if monitored:
            entry.async_on_unload(
                async_track_state_change_event(hass, monitored, household_changed)
            )
        now = datetime.now(UTC)
        runtime.check_supply(now)
        runtime.check_usage(now, tick=True)
    entry.async_on_unload(async_track_time_interval(hass, minute, timedelta(minutes=1)))
    for src, c in runtime.feeds.items():
        entry.async_create_background_task(hass, c.async_refresh(), f"Water Watch {src}")
    return True


async def async_unload_entry(hass, entry):
    if entry.runtime_data.city:
        await entry.runtime_data.journal.async_save(entry.runtime_data.log)
    await entry.runtime_data.analytics_store.async_save(entry.runtime_data.analytics)
    return await hass.config_entries.async_unload_platforms(
        entry, ["sensor", "binary_sensor", "calendar"]
    )


async def async_remove_entry(hass, entry):
    from homeassistant.helpers.storage import Store

    from .notifications import MANUAL, PREFS

    if MANUAL in hass.data:
        journal, logs = hass.data[MANUAL]
        logs.clear()
        await journal.async_remove()

    await Store(hass, 1, DOMAIN + ".incidents").async_remove()
    await Store(hass, 1, DOMAIN + ".analytics").async_remove()
    if PREFS in hass.data:
        store, items = hass.data[PREFS]
        items.clear()
        await store.async_remove()
