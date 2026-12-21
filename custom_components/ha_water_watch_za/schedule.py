"""Per-user schedules use South African time independently of the browser."""

from datetime import timedelta

from .analytics import SAST
from .model import instant


def muted(pref, kind, now):
    schedule = pref.get("schedule", {})
    if kind in ("leak", "household") and schedule.get("urgent"):
        return False
    start, end = schedule.get("from"), schedule.get("until")
    if not start or not end or start == end:
        return False
    clock = now.astimezone(SAST).strftime("%H:%M")
    return start <= clock < end if start < end else clock >= start or clock < end


def due(pref, rows, now):
    """Yield stable delivery keys. Never replay a missed window on a later day."""
    schedule = pref.get("schedule", {})
    local = now.astimezone(SAST)
    if schedule.get("briefing") == local.strftime("%H:%M"):
        yield f"daily-{local.date()}", "briefing", {}
    lead = schedule.get("lead", 0)
    if not lead:
        return
    for row in rows or []:
        start = instant(row["start"])
        followed = pref["following"].get(str(row["id"]), 0) > now.timestamp()
        if row["closed"] or not start or not (row["local"] or followed):
            continue
        existing = {60: "hour", 1440: "day"}.get(lead)
        if existing and (
            followed
            or existing in pref["events"]
            or (lead == 1440 and row["local"] and "preparedness" in pref["events"])
        ):
            continue
        delta = now - (start - timedelta(minutes=lead))
        if timedelta(0) <= delta < timedelta(minutes=2) and now < start:
            yield f"work-{row['id']}-{start.isoformat()}-{lead}", "reminder", row
