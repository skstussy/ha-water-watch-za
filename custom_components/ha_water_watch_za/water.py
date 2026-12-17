"""Water Watch local reporting, based only on matched municipal notices."""

import math
from datetime import timedelta

from .model import instant

# Public dam locations, in Open-Meteo response order (longitude, latitude).
RESERVOIRS = {
    "Steenbras Lower": [18.853, -34.187],
    "Steenbras Upper": [18.901, -34.168],
    "Voëlvlei": [19.034, -33.338],
    "Wemmershoek": [19.089, -33.834],
    "Theewaterskloof": [19.289, -34.078],
    "Berg River": [19.057, -33.902],
}
RAIN_URL = (
    "https://api.open-meteo.com/v1/forecast?latitude="
    + ",".join(str(v[1]) for v in RESERVOIRS.values())
    + "&longitude="
    + ",".join(str(v[0]) for v in RESERVOIRS.values())
    + "&daily=rain_sum,showers_sum&timezone=Africa%2FJohannesburg&forecast_days=7"
)


def rainfall(payload, now):
    today = (now + timedelta(hours=2)).date()
    days = [(today + timedelta(days=i)).isoformat() for i in range(7)]
    result = {}
    for name, site in zip(RESERVOIRS, payload, strict=True):
        data = site["daily"]
        if data["time"] != days or any(
            site["daily_units"][key] != "mm" for key in ("rain_sum", "showers_sum")
        ):
            raise ValueError("Unexpected forecast")
        values = []
        for _, rain, showers in zip(days, data["rain_sum"], data["showers_sum"], strict=True):
            if not (0 <= rain < 3000 and 0 <= showers < 3000):
                raise ValueError("Invalid forecast")
            values.append(round(rain + showers, 1))
        result[name] = values
    return {"days": days, "mm": result}


def supply(unplanned, planned, now):
    def active(rows):
        return [r for r in rows or [] if r["local"] and not r["closed"]]

    if any(not (start := instant(r["start"])) or start <= now for r in active(unplanned)):
        return "Incident reported"
    if unplanned is None or planned is None:
        return "Coverage incomplete"
    if active(planned) or active(unplanned):
        return "Work reported"
    return "No open notices"


def observe(log, rows, now, interval):
    """Count only consecutive observations. Merge overlaps and never bridge a feed gap."""
    stamp = int(now.timestamp())
    cutoff = stamp - 30 * 86400
    prior = log.get("checked", 0)
    records = log.setdefault("records", {})
    spans = log.setdefault("spans", [])
    prev = set(log.get("open", []))
    active = []
    for row in rows:
        key = str(row["id"])
        start = instant(row["start"])
        if not row["local"] or (start and start > now) or (row["closed"] and key not in records):
            continue
        item = records.setdefault(key, {"first": stamp})
        if key in prev and prior and 0 < stamp - prior <= interval + 60 and not row["closed"]:
            if not spans or spans[-1][1] < prior:
                spans.append([prior, stamp])
            else:
                spans[-1][1] = stamp
        if not row["closed"]:
            active.append(key)
        if not item.get("closed") or not row["closed"]:
            item.update(
                {k: row[k] for k in ("id", "title", "area", "closed", "start", "status")},
                last=stamp,
            )
    log.update(
        checked=stamp,
        open=active,
        spans=[[max(cutoff, a), b] for a, b in spans if b > cutoff],
        records={k: v for k, v in records.items() if v["last"] > cutoff},
    )


def overdue_events(log, rows, now, *, baseline=False):
    """Mark each local incident once, including silent initial overdue readings."""
    events = []
    for row in rows:
        if row.get("planned") or row["closed"] or not row["local"]:
            continue
        end = instant(row.get("end"))
        start = instant(row["start"])
        if not end or end >= now or (start and start > end):
            continue
        record = log.get("records", {}).get(str(row["id"]))
        if not record or record.get("overdue_seen"):
            continue
        record["overdue_seen"] = True
        if not baseline:
            minutes = int((now - end).total_seconds() // 60)
            events.append(("overdue", dict(row, overdue_minutes=minutes)))
    return events


def summary(log, now):
    cutoff = now.timestamp() - 30 * 86400
    items = sorted(
        (
            dict(v, active=k in log.get("open", []))
            for k, v in log.get("records", {}).items()
            if v["last"] > cutoff
        ),
        key=lambda r: -r["last"],
    )
    seconds = sum(max(0, b - max(cutoff, a)) for a, b in log.get("spans", []))
    return {"count": len(items), "minutes": math.floor(seconds / 60), "items": items[:100]}
