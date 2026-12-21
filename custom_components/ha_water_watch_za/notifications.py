"""Private, opt-in Companion App delivery. The card never supplies notification text."""

import logging
from datetime import UTC, datetime, timedelta

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import slugify

from .analytics import SAST
from .config_flow import vol
from .const import ALERTS, DOMAIN, GARDEN_TRIGGERS, TRIGGERS
from .household import assess, reserve_text
from .model import instant
from .municipal import ENDPOINTS
from .planning import diagnostics, prepare
from .schedule import due, muted

PREFS = DOMAIN + "_preferences"
MANUAL = DOMAIN + "_manual"
_LOGGER = logging.getLogger(__name__)
TIME = vol.Match(r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")


def phones(hass, user):
    names = {}
    for e in hass.config_entries.async_entries("mobile_app"):
        if name := e.data.get("device_name"):
            names.setdefault(slugify("mobile_app_" + name), []).append(e)
    return {
        e.entry_id: (e.data["device_name"], service)
        for service, rows in names.items()
        if len(rows) == 1
        for e in rows
        if e.data.get("user_id") == user.id
        and not e.disabled_by
        and hass.services.has_service("notify", service)
    }


def allowed(hass, user):
    eid = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, "overview")
    return eid and user and user.is_active and user.permissions.check_entity(eid, POLICY_READ)


def local(value):
    stamp = instant(value)
    return stamp.astimezone(SAST).strftime("%d %b %H:%M SAST") if stamp else "not reported"


def can_read(user, rt, *keys):
    return all(
        user.permissions.check_entity(rt.options[k], POLICY_READ) for k in keys if rt.options.get(k)
    )


def can_monitor(user, rt):
    return rt.monitor and can_read(user, rt, "supply_pressure", "supply_flow")


def tanks_allowed(user, rt):
    return bool(
        rt.reserves
        and all(user.permissions.check_entity(t["entity"], POLICY_READ) for t in rt.reserves.tanks)
    )


def reserve_for(user, rt, now):
    if tanks_allowed(user, rt):
        return rt.reserves.summary(rt.meter if can_read(user, rt, "usage_meter") else None, now)
    return None


def garden_allowed(user, rt):
    return bool(
        rt.garden
        and all(user.permissions.check_entity(eid, POLICY_READ) for eid in rt.garden.sources)
    )


def household_details(user, rt, now):
    reserve = reserve_for(user, rt, now)
    plans = []
    if reserve:
        for row in rt.get("planned") or []:
            if not row["closed"] and row["local"] and (plan := prepare(reserve, row, now)):
                plans.append(plan)
        plans.sort(key=lambda item: instant(item["start"]))
    return dict(
        garden=dict(rt.garden.data, canLog=user.is_admin) if garden_allowed(user, rt) else None,
        reserves=reserve,
        plans=plans,
        billing=rt.billing if can_read(user, rt, "usage_meter") else None,
        timeline=rt.timeline.summary(now)
        if rt.timeline and can_read(user, rt, "supply_pressure", "supply_flow", "irrigation")
        else None,
        checks=diagnostics(
            rt.options,
            rt.hass.states,
            now,
            lambda eid: user.permissions.check_entity(eid, POLICY_READ),
        ),
    )


def reserve_note(reserve, plan=None):
    available = reserve["available"]
    if available is None:
        return "Check household tank readings."
    text = f"Available {available:g} L · Keep {reserve['emergency']:g} L aside."
    if reserve["days"] is not None:
        text += f" About {reserve['days']:g} days of use."
    if plan and plan["shortfall"] is not None:
        text += f" Estimated use {plan['demand']} L over {plan['hours']:g} h."
        if plan["overCapacity"]:
            text += " Required reserve exceeds capacity."
        if plan["shortfall"]:
            text += f" Short by {plan['shortfall']} L."
        else:
            text += " Reserve looks sufficient."
    elif plan:
        text += " Daily use unknown."
    return text


def can_alert(user, rt, kind):
    if not rt.supports(kind):
        return False
    if kind in GARDEN_TRIGGERS:
        return garden_allowed(user, rt)
    if kind == "budget":
        return can_read(user, rt, "usage_meter")
    if kind in ("tank_low", "tank_critical", "preparedness"):
        return tanks_allowed(user, rt)
    if kind in ("household", "recovery"):
        return can_monitor(user, rt)
    if kind == "leak":
        return can_read(user, rt, "supply_flow", "irrigation")
    return True


def briefing(user, rt, now):
    report = rt.get("storage" if rt.city else "province")
    parts = [
        f"Dam storage {report['percent']:g}% · {report['date']}"
        if report
        else "Storage unavailable"
    ]
    if rt.city:
        parts.append(rt.value("supply"))
        if start := rt.value("next_start"):
            parts.append("Next work " + local(start.isoformat()))
    if rt.meter and can_read(user, rt, "usage_meter"):
        yesterday = now.astimezone(SAST).date() - timedelta(days=1)
        litres = rt.meter.days.get(yesterday.isoformat())
        if litres is not None:
            parts.append(f"Yesterday {litres:.0f} L recorded")
    if (reserve := reserve_for(user, rt, now)) and reserve["usableCapacity"]:
        parts.append(reserve_note(reserve))
    if can_monitor(user, rt):
        parts.append(rt.monitor.status)
    if rt.leaks and rt.leaks.alarm and can_alert(user, rt, "leak"):
        parts.append("Possible leak · " + rt.leaks.status)
    return {"title": "Water Watch ZA · Daily briefing", "message": "\n".join(parts)}


def schedule(hass, rt, now):
    store, items = hass.data[PREFS]
    for uid, pref in list(items.items()):
        if pref.get("region") != rt.options["region"] or not pref.get("schedule"):
            continue
        for key, kind, row in due(pref, rt.get("planned"), now):
            sent = pref.setdefault("sent", {})
            if key in sent:
                continue
            sent[key] = now.timestamp()
            pref["sent"] = {k: t for k, t in sent.items() if t > now.timestamp() - 172800}
            store.async_delay_save(lambda: items, 1)
            if not muted(pref, kind, now):
                rt.entry.async_create_background_task(
                    hass,
                    send(hass, rt, [(kind, row)], recipient=(uid, pref), now=now),
                    "Water Watch schedule",
                )


def message(k, r):
    if k == "place":
        return {
            "title": "Water Watch ZA · " + r["name"],
            "message": f"{r['status']} · {r['area']}\n{r['title']}"
            + ("\nStart " + local(r["start"]) if r["start"] else "")
            + ("\n" + r["url"] if r.get("url") else ""),
        }
    if k == "reminder":
        return {
            "title": "Water Watch ZA · Planned work reminder",
            "message": f"{r['area']} · {r['title']}\nStart {local(r['start'])} · #{r['id']}",
        }
    title = "Water Watch ZA · " + TRIGGERS[k]
    if k == "overflow":
        body = f"{r['date']} · About {r['litres']:g} L may overflow across connected tanks. Check available space."
    elif k in ("rain_delay", "watering"):
        body = ", ".join(r["zones"]) + ". Check local watering rules."
    elif k in ("tank_low", "tank_critical"):
        body = f"{r['name']} · {r['percent']:g}% · {r['litres']} L remaining."
    elif k == "budget":
        body = f"Estimated cycle cost R{r['cost']:.2f} · Budget R{r['limit']:.2f}."
    elif k == "leak":
        body = f"{r['status']} · {r['rate']:g} L/min\nAbout {r['litres']:g} L observed over {r['minutes']} min. Check taps, irrigation and plumbing."
    elif k == "recovery":
        body = f"Pressure back at {r['bar']:g} bar."
        if r.get("stable"):
            body += f" Stable for {r['stable']:g} minutes."
        body += " Check water supply at home."
    elif k == "household":
        title = "Water Watch ZA · " + r["status"]
        before = f"{r['previous']:.2f} → " if r["previous"] is not None else ""
        body = f"Pressure {before}{r['bar']:g} bar"
        if r["flowing"] is not None:
            body += " · Flow detected" if r["flowing"] else " · No flow detected"
        if r.get("context"):
            body += "\n" + r["context"]
    elif k == "low":
        body = f"Storage at {r['percent']}% on {r['date']}."
    elif k == "restriction":
        body = f"Cape Town · {r['level']}. Check City guidance."
    else:
        body = f"{r['area']} · {r['title']} · #{r['id']}\n{r['status']}"
        if k == "overdue":
            minutes = r["overdue_minutes"]
            hours, rest = divmod(minutes, 60)
            late = f"{hours}h {rest}m" if hours else f"{rest}m" if rest else "<1m"
            body += f"\nOverdue by {late} · Estimated end {local(r['end'])}"
        elif k != "resolved":
            body += f"\nStart {local(r['start'])} · Estimated end {local(r['end'])}"
        else:
            body += " · Check supply at home."
    return {"title": title, "message": body}


def match(pref, k, r):
    if k == "place":
        return r["place"] in pref.get("places", [])
    if r.get("local", True):
        if k in pref["events"]:
            return True
        if k == "resolved" and not r["planned"] and "incident_resolved" in pref["events"]:
            return True
    return (
        k in ("crew", "resolved", "forecast", "day", "hour")
        and pref["following"].get(str(r.get("id")), 0) > datetime.now(UTC).timestamp()
    )


async def send(hass, runtime, events, *, recipient=None, now=None):
    now = now or datetime.now(UTC)
    store, items = hass.data[PREFS]
    for uid, pref in [recipient] if recipient else list(items.items()):
        if pref["region"] != runtime.options["region"]:
            continue
        user = await hass.auth.async_get_user(uid)
        if not allowed(hass, user):
            continue
        for kind, row in events:
            readiness = (
                kind == "day"
                and row.get("local")
                and "preparedness" in pref["events"]
                and can_alert(user, runtime, "preparedness")
            )
            if (
                items.get(uid) is not pref
                or (not recipient and not readiness and not match(pref, kind, row))
                or muted(pref, kind, now)
            ):
                continue
            phone = phones(hass, user).get(pref["phone"])
            if not phone:
                continue
            if not recipient and not can_alert(user, runtime, kind):
                continue
            payload = briefing(user, runtime, now) if kind == "briefing" else message(kind, row)
            tank = pref.get("reserve")
            if readiness or kind in ("household", "hour", "reminder"):
                reserve = reserve_for(user, runtime, now)
                if reserve and reserve["usableCapacity"]:
                    tank = None
                    plan = prepare(reserve, row, now) if kind != "household" else None
                    payload["message"] += "\n" + reserve_note(reserve, plan)
                    if kind != "household" and not plan:
                        payload["message"] += " Duration unknown."
            if (
                kind == "household"
                and tank
                and all(
                    user.permissions.check_entity(tank[k], POLICY_READ)
                    for k in ("tank", "average")
                    if tank.get(k)
                )
            ):
                if details := reserve_text(hass.states, tank):
                    payload["message"] += "\n" + details
            try:
                await hass.services.async_call("notify", phone[1], payload, blocking=True)
            except (HomeAssistantError, TimeoutError):
                _LOGGER.warning("Companion notification failed")
                continue
            if kind == "resolved" and pref["following"].pop(str(row["id"]), None):
                store.async_delay_save(lambda: items, 1)


@websocket_api.websocket_command(
    {
        vol.Required("type"): DOMAIN + "/dashboard",
        vol.Optional("action", default="read"): vol.In(
            ("read", "save", "off", "test", "log_start", "log_end", "watered")
        ),
        vol.Optional("zone"): str,
        vol.Optional("phone"): str,
        vol.Optional("places"): [str],
        vol.Optional("place"): str,
        vol.Optional("events"): [vol.In(ALERTS)],
        vol.Optional("following"): [int],
        vol.Optional("schedule"): {
            vol.Optional("from"): TIME,
            vol.Optional("until"): TIME,
            vol.Optional("briefing"): TIME,
            vol.Optional("lead"): vol.All(int, vol.Range(min=0, max=10080)),
            vol.Optional("urgent"): bool,
        },
        vol.Optional("reserve"): {
            vol.Required("tank"): cv.entity_id,
            vol.Optional("average"): cv.entity_id,
            vol.Optional("capacity"): vol.All(vol.Coerce(float), vol.Range(min=1, max=10000000)),
            vol.Optional("typical"): vol.All(vol.Coerce(float), vol.Range(min=1, max=1000000)),
        },
    }
)
@websocket_api.async_response
async def handle(hass, connection, msg):
    user = connection.user
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries or not allowed(hass, user):
        connection.send_error(
            msg["id"], "unavailable", "Water Watch unavailable or permission denied."
        )
        return
    rt = entries[0].runtime_data
    monitor = can_monitor(user, rt)
    labels = {k: v for k, v in ALERTS.items() if can_alert(user, rt, k)}
    devices = phones(hass, user)
    region = rt.options["region"]
    store, items = hass.data[PREFS]
    pref = items.get(user.id, {})
    if pref.get("region") != region:
        pref = {}
    now = datetime.now(UTC).timestamp()
    place_ids = {p["key"] for p in rt.options.get("places", [])}
    subscriptions = {
        p["key"]
        for p in rt.options.get("places", [])
        if p["city"] in ENDPOINTS or p["city"] == "CPT"
    }
    journal, logs = hass.data[MANUAL]
    manual = [
        r
        for r in logs.get(user.id, [])
        if r["place"] in place_ids | {"home"} and (r["end"] is None or r["end"] >= now - 90 * 86400)
    ]
    if msg["action"] == "watered":
        zone = msg.get("zone")
        if not user.is_admin or not garden_allowed(user, rt) or zone not in rt.garden.logs:
            connection.send_error(
                msg["id"], "invalid_choice", "Check zone and administrator access."
            )
            return
        rt.garden.logs[zone]["last"] = int(now)
        rt.check_usage(datetime.now(UTC), tick=True)
        rt.analytics_store.async_delay_save(lambda: rt.analytics, 1)
    if msg["action"] in ("log_start", "log_end"):
        key = msg.get("place", "home")
        active = next((r for r in manual if r["place"] == key and r["end"] is None), None)
        if msg["action"] == "log_start" and not active and key in place_ids | {"home"}:
            manual.insert(0, dict(place=key, start=int(now), end=None))
        elif msg["action"] == "log_end" and active:
            active["end"] = int(now)
        else:
            connection.send_error(
                msg["id"], "invalid_choice", "Review the location and active log."
            )
            return
        manual = logs[user.id] = [r for i, r in enumerate(manual) if i < 300 or r["end"] is None]
        journal.async_delay_save(lambda: logs, 1)
    if msg["action"] == "test":
        target = devices.get(msg.get("phone"))
        if not target:
            connection.send_error(msg["id"], "invalid_choice", "Select your registered phone.")
            return
        if now - rt.last_test.get(user.id, 0) < 60:
            connection.send_error(msg["id"], "cooldown", "Wait one minute between tests.")
            return
        rt.last_test[user.id] = now
        try:
            await hass.services.async_call(
                "notify",
                target[1],
                {
                    "title": "Water Watch ZA · Test",
                    "message": "Your test notification arrived. No alert settings were changed.",
                },
                blocking=True,
            )
        except (HomeAssistantError, TimeoutError):
            connection.send_error(msg["id"], "failed", "Home Assistant could not send the test.")
            return
        connection.send_result(msg["id"], {"sent": True})
        return
    following = {k: v for k, v in pref.get("following", {}).items() if v > now}
    if msg["action"] == "off":
        items.pop(user.id, None)
        pref = {}
        following = {}
        store.async_delay_save(lambda: items, 1)
    elif msg["action"] == "save":
        settings = msg.get("schedule", pref.get("schedule", {}))
        if (
            bool(settings.get("from")) != bool(settings.get("until"))
            or ("from" in settings and settings["from"] == settings["until"])
            or (not rt.city and settings.get("lead"))
        ):
            connection.send_error(
                msg["id"], "invalid_choice", "Check quiet hours and reminder times."
            )
            return
        if set(msg.get("events", [])) - labels.keys() or set(msg.get("places", [])) - subscriptions:
            connection.send_error(msg["id"], "invalid_choice", "Review the available alerts.")
            return
        refs = {str(i) for i in msg.get("following", [])}
        active = {
            str(r["id"])
            for src in ("unplanned", "planned")
            for r in rt.get(src) or []
            if not r["closed"]
        }
        if msg.get("phone") not in devices or len(refs) > 30 or refs - set(following) - active:
            connection.send_error(
                msg["id"], "invalid_choice", "Review your phone and active incidents."
            )
            return
        following = {k: following.get(k, now + 30 * 86400) for k in refs}
        pref = items[user.id] = {
            "region": region,
            "places": msg.get("places", sorted(subscriptions.intersection(pref.get("places", [])))),
            "phone": msg["phone"],
            "events": sorted(set(msg.get("events", []))),
            "following": following,
            "schedule": settings,
            "sent": pref.get("sent", {}),
        }
        if "household" in pref["events"] and "reserve" in msg:
            pref["reserve"] = msg["reserve"]
        store.async_delay_save(lambda: items, 1)
    connection.send_result(
        msg["id"],
        {
            **rt.dashboard(),
            "manual": manual,
            "subscriptions": sorted(subscriptions.intersection(pref.get("places", []))),
            "assessment": assess(
                rt.monitor if monitor else None,
                rt.get("unplanned") if rt.city else None,
                rt.get("planned") if rt.city else None,
                datetime.now(UTC),
            ),
            **household_details(user, rt, datetime.now(UTC)),
            "phones": {k: v[0] for k, v in devices.items()},
            "phone": pref.get("phone"),
            "events": pref.get("events", []),
            "following": list(following),
            "labels": labels,
            "schedule": pref.get("schedule", {}),
            "consumption": rt.meter.summary(datetime.now(UTC))
            if rt.meter and can_read(user, rt, "usage_meter")
            else None,
            "leaks": rt.leaks.summary() if rt.leaks and can_alert(user, rt, "leak") else None,
            "monitor": {
                "status": rt.monitor.status,
                "limit": rt.monitor.limit,
                "minutes": rt.monitor.hold.total_seconds() / 60,
                "pressure": rt.options["supply_pressure"],
                "flow": rt.options.get("supply_flow"),
            }
            if monitor
            else None,
        },
    )


async def setup(hass):
    store = Store(hass, 1, DOMAIN + ".preferences")
    hass.data[PREFS] = (store, await store.async_load() or {})
    journal = Store(hass, 1, DOMAIN + ".manual")
    hass.data[MANUAL] = (journal, await journal.async_load() or {})
    websocket_api.async_register_command(hass, handle)
