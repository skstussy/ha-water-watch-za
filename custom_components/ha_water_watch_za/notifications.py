"""Private, opt-in Companion App delivery. The card never supplies notification text."""

import logging
from datetime import UTC, datetime, timedelta, timezone

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import slugify

from .config_flow import vol
from .const import ALERTS, DOMAIN, TRIGGERS
from .model import instant

PREFS = DOMAIN + "_preferences"
_LOGGER = logging.getLogger(__name__)
SAST = timezone(timedelta(hours=2))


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


def message(k, r):
    title = "Water Watch ZA · " + TRIGGERS[k]
    if k == "low":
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
    if r.get("local", True):
        if k in pref["events"]:
            return True
        if k == "resolved" and not r["planned"] and "incident_resolved" in pref["events"]:
            return True
    return (
        k in ("crew", "resolved", "forecast", "day", "hour")
        and pref["following"].get(str(r.get("id")), 0) > datetime.now(UTC).timestamp()
    )


async def send(hass, runtime, events):
    store, items = hass.data[PREFS]
    for uid, pref in list(items.items()):
        if pref["region"] != runtime.options["region"]:
            continue
        user = await hass.auth.async_get_user(uid)
        if not allowed(hass, user):
            continue
        for kind, row in events:
            if items.get(uid) is not pref or not match(pref, kind, row):
                continue
            phone = phones(hass, user).get(pref["phone"])
            if not phone:
                continue
            try:
                await hass.services.async_call(
                    "notify", phone[1], message(kind, row), blocking=True
                )
            except (HomeAssistantError, TimeoutError):
                _LOGGER.warning("Companion notification failed")
                continue
            if kind == "resolved" and pref["following"].pop(str(row["id"]), None):
                store.async_delay_save(lambda: items, 1)


@websocket_api.websocket_command(
    {
        vol.Required("type"): DOMAIN + "/dashboard",
        vol.Optional("action", default="read"): vol.In(("read", "save", "off", "test")),
        vol.Optional("phone"): str,
        vol.Optional("events"): [vol.In(ALERTS)],
        vol.Optional("following"): [int],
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
    devices = phones(hass, user)
    region = rt.options["region"]
    store, items = hass.data[PREFS]
    pref = items.get(user.id, {})
    if pref.get("region") != region:
        pref = {}
    now = datetime.now(UTC).timestamp()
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
            "phone": msg["phone"],
            "events": sorted(set(msg.get("events", []))),
            "following": following,
        }
        store.async_delay_save(lambda: items, 1)
    connection.send_result(
        msg["id"],
        {
            **rt.dashboard(),
            "phones": {k: v[0] for k, v in devices.items()},
            "phone": pref.get("phone"),
            "events": pref.get("events", []),
            "following": list(following),
            "labels": ALERTS if rt.city else {"low": TRIGGERS["low"]},
        },
    )


async def setup(hass):
    store = Store(hass, 1, DOMAIN + ".preferences")
    hass.data[PREFS] = (store, await store.async_load() or {})
    websocket_api.async_register_command(hass, handle)
