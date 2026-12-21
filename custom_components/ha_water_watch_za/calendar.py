"""Read-only Home Assistant calendars for matched, timed maintenance."""

from datetime import UTC, datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN
from .model import instant
from .municipal import ENDPOINTS, places_view
from .notifications import reserve_note
from .planning import prepare

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    rt = entry.runtime_data
    calendars = [Maintenance(rt)] if rt.city else []
    calendars.extend(
        Maintenance(rt, p)
        for p in rt.options.get("places", [])
        if p["city"] == "CPT" or p["city"] in ENDPOINTS
    )
    async_add_entities(calendars)


class Maintenance(CalendarEntity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, rt, place=None):
        self.rt = rt
        self.place = place
        self._attr_unique_id = "maintenance_" + (place["key"] if place else "home")
        self._attr_name = "Water maintenance" + (" · " + place["name"] if place else "")
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, DOMAIN)})
        self.items = []

    @property
    def available(self):
        code = self.place["city"] if self.place else "CPT"
        return self.rt.get("planned" if code == "CPT" else code) is not None

    @property
    def event(self):
        now = datetime.now(UTC)
        return next((e for e in self.items if e.end > now), None)

    async def async_get_events(self, hass, start_date, end_date):
        return [e for e in self.items if e.start < end_date and e.end > start_date]

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(self.hass, DOMAIN + "_updated", self.refresh))
        self.async_on_remove(async_dispatcher_connect(self.hass, DOMAIN + "_clock", self.refresh))
        self.refresh()

    @callback
    def refresh(self):
        now = datetime.now(UTC)
        rt = self.rt
        reserve = None
        if self.place:
            rows = next(p["rows"] for p in places_view(rt, now) if p["key"] == self.place["key"])
        else:
            rows = [r for r in rt.get("planned") or [] if r["local"]]
            if rt.options.get("calendar_reserve") and rt.reserves:
                reserve = rt.reserves.summary(rt.meter, now)
        items = []
        for row in rows:
            start, end = instant(row["start"]), instant(row["end"])
            if not row["planned"] or row["closed"] or not start or not end or start >= end:
                continue
            info = [row["title"], row["status"]]
            if row.get("url"):
                info.append(row["url"])
            if reserve and (plan := prepare(reserve, row, now)):
                info.append(reserve_note(reserve, plan))
            items.append(
                CalendarEvent(
                    start=start,
                    end=end,
                    summary=f"Water maintenance · {row['area']}",
                    description="\n".join(info),
                    location=row["area"],
                    uid=f"{self.unique_id}-{row['id']}",
                )
            )
        items.sort(key=lambda e: e.start)
        changed = items != self.items
        self.items = items
        self.async_write_ha_state()
        if changed and hasattr(self, "async_update_event_listeners"):
            self.async_update_event_listeners()
