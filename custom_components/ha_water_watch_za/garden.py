"""Local rainfall, connected tank water balance and advisory watering decisions."""

from datetime import date, datetime, timedelta
from math import isfinite

from .analytics import SAST, Meter
from .planning import average_week, cost, cycle_boundary, cycle_start, sensor_check


def mm(value, unit):
    try:
        result = float(value) * {"mm": 1, "in": 25.4}.get(unit, 0)
    except (ValueError, TypeError, OverflowError):
        return None
    if unit not in ("mm", "in") or not isfinite(result) or not 0 <= result <= 3000:
        return None
    return round(result, 3)


def forecast_days(records, unit, today):
    """Match daily forecasts by local date. A probability is never a rain amount."""
    days = {}
    for row in records if isinstance(records, list) else ():
        if not isinstance(row, dict):
            continue
        try:
            stamp = datetime.fromisoformat(row["datetime"])
            day = stamp.astimezone(SAST).date() if stamp.tzinfo else stamp.date()
        except (ValueError, KeyError, TypeError, OverflowError):
            continue
        if today <= day < today + timedelta(days=7):
            days[day.isoformat()] = mm(row.get("precipitation"), unit)
    return days


def collected(roof, rain):
    if rain is None:
        return None
    return max(0, rain * roof["area"] * roof["efficiency"] / 100 - roof["flush"])


def total(values):
    values = list(values)
    if not values or None in values:
        return None
    return round(sum(values), 1)


def project(roofs, tanks, days, daily, fraction, gauge):
    """Route each surface once. A tank cannot borrow another tank's spare capacity."""
    projections = []
    connected = [t for t in tanks if any(r.get("tank") == t["entity"] for r in roofs)]
    capacity = sum(t["capacity"] for t in connected)
    for tank in connected:
        level = tank["litres"]
        cap = tank["capacity"]
        share = daily * cap / capacity
        surfaces = [r for r in roofs if r.get("tank") == tank["entity"]]
        series = []
        for i, day in enumerate(days):
            rain = day["mm"]
            amount = total(collected(r, rain) for r in surfaces)
            # A daily forecast includes rain already measured since midnight.
            if i == 0 and gauge is not None and amount is not None:
                amount = max(0, amount - total(collected(r, gauge) for r in surfaces))
            overflow = captured = None
            if amount is None or level is None:
                level = None
            else:
                overflow = round(max(0, level + amount - cap), 1)
                captured = round(amount - overflow, 1)
                level = max(0, min(cap, level + amount) - share * (fraction if not i else 1))
            series.append(
                dict(
                    level=None if level is None else round(level, 1),
                    captured=captured,
                    overflow=overflow,
                )
            )
        projections.append(
            dict(
                name=tank["name"],
                capacity=cap,
                level=tank["litres"],
                use=round(share, 1),
                series=series,
            )
        )
    for i, day in enumerate(days):
        for key in ("level", "captured", "overflow"):
            day[key] = total(p["series"][i][key] for p in projections)
    return projections


def savings(mains, rain, options, settings, today):
    """Reprice metered substitution at marginal block rates, with real cycle resets."""
    months = {}
    for offset in reversed(range(12)):
        year, month = divmod(today.year * 12 + today.month - 1 - offset, 12)
        key = date(year, month + 1, 1).isoformat()[:7]
        months[key] = dict(
            month=key,
            litres=None,
            municipal=None,
            saved=None,
            days=0,
            paired=0,
            priced=0,
            elapsed=0,
        )
    start = date.fromisoformat(next(iter(months)) + "-01")
    day = cycle_start(start, options)
    missing = set(rain.store["partial"])
    if mains:
        missing.update(mains.store["partial"])
    stop = day
    while day <= today:
        if day == stop:
            stop = cycle_boundary(day, options, 1)
            base = used = previous = 0
            priced = bool(options.get("tiers"))
        key = day.isoformat()
        row = months.get(key[:7])
        r = rain.days.get(key)
        m = mains.days.get(key) if mains else None
        if day == today:
            if rain.current is None:
                r = None
            if mains and mains.current is None:
                m = None
        if row:
            row["elapsed"] += 1
            if r is not None:
                row["litres"] = (row["litres"] or 0) + r
                row["days"] += int(key not in rain.store["partial"])
            if m is not None:
                row["municipal"] = (row["municipal"] or 0) + m
        if m is None or r is None or key in missing:
            priced = False
        else:
            if row:
                row["paired"] += 1
            base += m
            used += r
            if priced:
                if row:
                    row["priced"] += 1
                # Reprice at month and billing boundaries or the last complete reading.
                tomorrow = day + timedelta(days=1)
                nxt = tomorrow.isoformat()
                if (
                    day == today
                    or tomorrow == stop
                    or tomorrow.day == 1
                    or nxt in missing
                    or nxt not in mains.days
                    or nxt not in rain.days
                    or (tomorrow == today and (mains.current is None or rain.current is None))
                ):
                    diff = cost(base + used, options)["water"] - cost(base, options)["water"]
                    if row:
                        row["saved"] = round((row["saved"] or 0) + diff - previous, 2)
                    previous = diff
        day += timedelta(days=1)
    rows = list(months.values())
    current = rows[-1]
    for row in rows:
        for field in ("litres", "municipal"):
            if row[field] is not None:
                row[field] = round(row[field], 1)
    ytd = [r for r in rows if r["month"].startswith(str(today.year))]

    def recorded(field):
        values = [r[field] for r in ytd if r[field] is not None]
        return round(sum(values), 2) if values else None

    volume = total([current["litres"], current["municipal"]])
    complete = current["paired"] == today.day
    priced_days = sum(r["priced"] for r in ytd)
    annual = round(recorded("saved") * 365 / priced_days, 2) if priced_days >= 30 else None
    return dict(
        months=rows,
        annual=annual,
        yearSaved=recorded("saved"),
        yearLitres=recorded("litres"),
        yearDays=sum(r["days"] for r in ytd),
        yearElapsed=today.timetuple().tm_yday,
        yearPriced=priced_days,
        independence=round(100 * current["litres"] / volume, 1) if complete and volume else None,
        payback=round(settings["investment"] / annual, 1)
        if annual and settings.get("investment")
        else None,
        monthGoal=settings.get("monthly_goal"),
        yearGoal=settings.get("annual_goal"),
        mains=bool(mains),
        tariffs=bool(options.get("tiers")),
    )


def advice(zone, log, states, now, days, history, weather, has_gauge):
    local = now.astimezone(SAST)
    today = local.date()
    moisture = None
    if zone.get("soil"):
        state = states.get(zone["soil"])
        if sensor_check(state, "tank", now) is None:
            moisture = float(state.state)
    switch = states.get(zone["watering"]) if zone.get("watering") else None
    active = switch and switch.state in ("on", "open", "opening", "closing")
    if active:
        log["last"] = int(now.timestamp())
    last = log.get("last")
    since = (today - datetime.fromtimestamp(last, SAST).date()).days if last else None
    recent = [
        history.get((today - timedelta(days=i)).isoformat()) for i in range(int(zone["interval"]))
    ]
    wet = sum(x for x in recent if x is not None)
    expected = days[0]["mm"]
    if expected is not None:
        expected = max(0, expected - (recent[0] or 0))

    def decide():
        if active:
            return "active", "Watering now"
        if zone.get("watering") and (not switch or switch.state not in ("closed", "off")):
            return "unknown", "Check watering sensor"
        if str(today.weekday()) not in zone["weekdays"]:
            return "skip", "Outside watering days"
        if since is not None and since < zone["interval"]:
            return "skip", "Recently watered"
        if wet >= zone["need"]:
            return "skip", "Enough rain recorded"
        if zone.get("soil"):
            if moisture is None:
                return "unknown", "Check soil sensor"
            if moisture >= zone["target"]:
                return "skip", "Soil is moist"
        if has_gauge and recent[0] is None:
            return "unknown", "Check rain gauge"
        if weather and expected is None:
            return "unknown", "Check forecast"
        if expected is not None and wet + expected >= zone["need"]:
            return "delay", "Wait for rain"
        return "water", "Water today"

    action, reason = decide()
    return dict(
        key=zone["key"],
        name=zone["name"],
        kind=zone["kind"],
        moisture=moisture,
        target=zone["target"],
        last=last,
        action=action,
        reason=reason,
        interval=zone["interval"],
        weekdays=zone["weekdays"],
        need=zone["need"],
        recent=round(wet, 1) if has_gauge else None,
        suggested=round(max(0, zone["need"] - wet - (expected or 0)), 1)
        if action == "water"
        else None,
    )


class Garden:
    def __init__(self, options, store):
        self.options = options
        self.cfg = cfg = options["garden"]
        self.store = store
        self.forecast = {}
        self.updated = None
        self.error = None
        self.data = {}
        self.values = {}
        self.rain = None
        self.cached = self.signature = None
        self.sources = {cfg[k] for k in ("weather", "gauge", "rain_meter") if cfg.get(k)}
        self.sources.update(z[k] for z in cfg["zones"] for k in ("soil", "watering") if z.get(k))
        self.sources.update(t["entity"] for t in options.get("tanks", []))
        if options.get("usage_meter"):
            self.sources.add(options["usage_meter"])
        if cfg.get("rain_meter"):
            self.rain = Meter(
                dict(usage_meter=cfg["rain_meter"], meter_total=cfg["rain_total"]),
                store.setdefault("meter", {}),
            )
        else:
            store.pop("meter", None)
        if store.get("gauge") != cfg.get("gauge"):
            store.update(gauge=cfg.get("gauge"), history={})
        self.history = store.setdefault("history", {})
        self.logs = store.setdefault("logs", {})
        for key in list(self.logs):
            if key not in {z["key"] for z in cfg["zones"]}:
                self.logs.pop(key)
        scope = [
            cfg["roofs"],
            cfg.get("weather"),
            [[t["entity"], t["capacity"]] for t in options.get("tanks", [])],
        ]
        if store.get("scope") != scope:
            store.update(scope=scope, predictions={})

    def sample(self, states, now, reserves, meter):
        local = now.astimezone(SAST)
        today = local.date()
        key = today.isoformat()
        cfg = self.cfg
        roofs = cfg["roofs"]
        actual = None
        if cfg.get("gauge"):
            state = states.get(cfg["gauge"])
            if state and state.last_reported.astimezone(SAST).date() == today:
                actual = mm(state.state, state.attributes.get("unit_of_measurement"))
            if actual is not None:
                self.history[key] = actual
        history = dict(self.history)
        history[key] = actual
        used = None
        if self.rain:
            self.rain.sample(states.get(cfg["rain_meter"]), now)
            used = average_week(self.rain, today)
            signature = (key, self.rain.current, meter.current if meter else None)
            if signature != self.signature:
                self.signature = signature
                self.cached = savings(meter, self.rain, self.options, cfg, today)
        rate = used if used is not None else cfg.get("draw", 0)
        days = []
        for i in range(7):
            day = (today + timedelta(days=i)).isoformat()
            amount = self.forecast.get(day)
            days.append(
                dict(date=day, mm=amount, collection=total(collected(r, amount) for r in roofs))
            )
        tanks = (
            [
                dict(row, entity=t["entity"])
                for t, row in zip(reserves.tanks, reserves.rows, strict=True)
            ]
            if reserves
            else []
        )
        fraction = 1 - (local.hour * 60 + local.minute) / 1440
        series = project(roofs, tanks, days, rate, fraction, actual)
        names = {t["entity"]: t["name"] for t in tanks}
        routes = [
            dict(
                name=r["name"],
                area=r["area"],
                efficiency=r["efficiency"],
                flush=r["flush"],
                tank=names.get(r.get("tank")),
                amounts=[total([collected(r, d["mm"])]) for d in days],
            )
            for r in roofs
        ]
        comparison = self.compare(tanks, days, today)
        zones = [
            advice(
                z,
                self.logs.setdefault(z["key"], {}),
                states,
                now,
                days,
                history,
                bool(cfg.get("weather")),
                bool(cfg.get("gauge")),
            )
            for z in cfg["zones"]
        ]
        available = total(
            p["capacity"] - p["level"] if p["level"] is not None else None for p in series
        )
        self.data = dict(
            days=days,
            roofs=routes,
            tanks=series,
            space=available,
            rate=round(rate, 1),
            measured=used is not None,
            zones=zones,
            savings=self.cached,
            comparison=comparison,
            weather=bool(cfg.get("weather")),
            updated=self.updated,
            error=self.error,
            gauge=bool(cfg.get("gauge")),
            actual=actual,
            history=[
                dict(
                    date=(today - timedelta(days=i)).isoformat(),
                    mm=history.get((today - timedelta(days=i)).isoformat()),
                )
                for i in reversed(range(7))
            ],
        )
        self.values = dict(
            local_rain=days[0]["mm"],
            collection=days[0]["collection"],
            headroom=available,
            overflow=total(d["overflow"] for d in days),
        )
        if self.cached:
            month = self.cached["months"][-1]
            self.values.update(
                rain_used=month["litres"] if month["days"] == today.day else None,
                rain_savings=month["saved"] if month["priced"] == today.day else None,
                independence=self.cached["independence"],
            )
        for kind, action in (("watering", "water"), ("rain_delay", "delay")):
            self.values[kind] = (
                True
                if any(z["action"] == action for z in zones)
                else (None if any(z["action"] == "unknown" for z in zones) else False)
            )
        return self.alerts(days, zones, key, local.hour)

    def compare(self, tanks, days, today):
        predictions = self.store["predictions"]
        cutoff = (today - timedelta(days=30)).isoformat()
        for store in (predictions, self.history):
            for day in list(store):
                if day < cutoff:
                    del store[day]
        # Keep yesterday's prediction for today, never replace it with the observed level.
        if days[1]["captured"] is not None:
            predictions[days[1]["date"]] = days[1]["captured"]
        linked = [t for t in tanks if any(r.get("tank") == t["entity"] for r in self.cfg["roofs"])]
        result = []
        for day in sorted(predictions, reverse=True):
            if day >= today.isoformat():
                continue
            start = datetime.fromisoformat(day).replace(tzinfo=SAST).timestamp()

            def covered(t, start=start):
                hours = {
                    int((ts - start) // 3600)
                    for ts, _ in t["history"]
                    if start <= ts < start + 86400
                }
                return len(hours) == 24

            observed = (
                round(
                    sum(v for t in linked for ts, v in t["fills"] if start <= ts < start + 86400), 1
                )
                if all(covered(t) for t in linked)
                else None
            )
            result.append(dict(date=day, expected=predictions[day], observed=observed))
        return result[:7]

    def alerts(self, days, zones, key, hour):
        events = []
        sent = self.store.setdefault("sent", {})
        for kind in ("overflow", "watering", "rain_delay"):
            if kind == "overflow":
                hit = next(
                    (
                        d
                        for d in days[:2]
                        if (d["overflow"] or 0) > 0 and d["date"] not in sent.get(kind, [])
                    ),
                    None,
                )
                if not hit:
                    continue
                stamp = hit["date"]
                payload = dict(date=stamp, litres=hit["overflow"])
            else:
                if hour < 7 or not self.values[kind]:
                    continue
                stamp = key
                action = "water" if kind == "watering" else "delay"
                payload = dict(zones=[z["name"] for z in zones if z["action"] == action])
            if stamp not in sent.get(kind, []):
                events.append((kind, payload))
                sent[kind] = [d for d in sent.get(kind, []) if d >= key] + [stamp]
        return events
