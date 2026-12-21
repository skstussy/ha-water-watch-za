"""Household storage, outage planning and user-supplied tariff estimates."""

from calendar import monthrange
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from math import ceil, isfinite
from statistics import mean

from .analytics import LPM, SAST, VOLUME
from .household import BAR
from .model import instant


def average_week(meter, today):
    if not meter:
        return None
    keys = [(today - timedelta(days=i)).isoformat() for i in range(1, 8)]
    if all(k in meter.days and k not in meter.store["partial"] for k in keys):
        return mean(meter.days[k] for k in keys)
    return None


def cost(litres, options):
    """Charge only the volume in each block. Rates are inclusive, in rand per kL."""
    volume = Decimal(str(litres)) / 1000
    tiers = options["tiers"]
    water = Decimal(0)
    for i, tier in enumerate(tiers):
        lower = Decimal(str(tier["start"]))
        upper = Decimal(str(tiers[i + 1]["start"])) if i + 1 < len(tiers) else volume
        water += max(Decimal(0), min(upper, volume) - lower) * Decimal(str(tier["rate"]))
    fixed = Decimal(str(options.get("fixed_charge", 0)))
    sewer = volume * Decimal(str(options.get("sewer_rate", 0)))

    def money(v):
        return float(v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    return dict(
        water=money(water),
        fixed=money(fixed),
        sanitation=money(sewer),
        total=money(water + sewer + fixed),
    )


def cycle_boundary(today, options, offset):
    year, m = divmod(today.year * 12 + today.month - 1 + offset, 12)
    return today.replace(
        year=year,
        month=m + 1,
        day=min(int(options.get("billing_day", 1)), monthrange(year, m + 1)[1]),
    )


def cycle_start(today, options):
    boundary = cycle_boundary(today, options, 0)
    return cycle_boundary(today, options, -1) if boundary > today else boundary


def bill(meter, options, today):
    if not meter or not options.get("tiers"):
        return None
    start = cycle_start(today, options)
    stop = cycle_boundary(start, options, 1)
    keys = [(today - timedelta(days=i)).isoformat() for i in range((today - start).days + 1)]
    volume = sum(meter.days.get(k, 0) for k in keys)
    complete = meter.current is not None and all(
        k in meter.days and k not in meter.store["partial"] for k in keys
    )
    avg = average_week(meter, today)
    projected = savings = None
    if complete and avg is not None:
        expected = volume + max(0, avg - meter.current) + avg * ((stop - today).days - 1)
        projected = cost(expected, options)["total"]
        if meter.target:
            savings = round(
                cost(meter.target * (stop - start).days, options)["total"] - projected, 2
            )
    return dict(
        start=start.isoformat(),
        end=(stop - timedelta(days=1)).isoformat(),
        litres=round(volume, 1),
        complete=complete,
        projected=projected,
        savings=savings,
        budget=options.get("budget", 0),
        tiers=options["tiers"],
        **cost(volume, options),
    )


def sensor_check(state, kind, now):
    if not state or state.state in ("unknown", "unavailable", ""):
        return "Unavailable"
    if kind == "weather":
        return None
    if kind == "irrigation":
        return (
            None
            if state.state in ("off", "on", "closed", "open", "closing", "opening")
            else "Unexpected state"
        )
    unit = str(state.attributes.get("unit_of_measurement", "")).strip().lower()
    units = {
        "gauge": {"mm", "in"},
        "tank": {"%"},
        "usage_meter": VOLUME,
        "supply_pressure": BAR,
        "supply_flow": LPM,
    }
    if unit not in units[kind]:
        return "Expected %" if kind == "tank" else "Unsupported unit"
    try:
        value = float(state.state)
    except (ValueError, TypeError):
        return "Invalid reading"
    if not isfinite(value) or value < 0 or (kind == "tank" and value > 100):
        return "Out of range"
    limit = {"gauge": 1440, "tank": 1440, "supply_flow": 5}.get(kind, 30)
    if now - state.last_reported > timedelta(minutes=limit):
        return "Stale reading"
    return None


def diagnostics(options, states, now, allowed=lambda eid: True):
    checks = []
    sources = [
        (k, options[k], label)
        for k, label in (
            ("usage_meter", "Consumption"),
            ("supply_pressure", "Pressure"),
            ("supply_flow", "Flow"),
            ("irrigation", "Irrigation"),
        )
        if options.get(k)
    ]
    sources.extend(("tank", t["entity"], t["name"]) for t in options.get("tanks", []))
    garden = options.get("garden", {})
    for key, kind, label in (
        ("weather", "weather", "Home forecast"),
        ("gauge", "gauge", "Rain today"),
        ("rain_meter", "usage_meter", "Rainwater use"),
    ):
        if garden.get(key):
            sources.append((kind, garden[key], label))
    for zone in garden.get("zones", []):
        if zone.get("soil"):
            sources.append(("tank", zone["soil"], zone["name"] + " soil"))
        if zone.get("watering"):
            sources.append(("irrigation", zone["watering"], zone["name"] + " watering"))
    for kind, eid, label in sources:
        if not allowed(eid):
            continue
        state = states.get(eid)
        error = sensor_check(state, kind, now)
        value = (
            f"{state.state} {state.attributes.get('unit_of_measurement', '')}".strip()
            if state
            else "—"
        )
        checks.append(dict(name=label, entity=eid, value=value, error=error))
    return checks


class Reserves:
    """Hourly tank samples, confirmed rises and threshold crossings, scoped by entity."""

    def __init__(self, options, store):
        self.tanks = options.get("tanks", [])
        self.options = options
        self.store = store
        self.rows = []
        for key in list(store):
            if not any(t["entity"] == key for t in self.tanks):
                del store[key]

    def sample(self, states, now):
        stamp = int(now.timestamp())
        rows = []
        events = []
        for tank in self.tanks:
            key = tank["entity"]
            cap = tank["capacity"]
            item = self.store.setdefault(key, {})
            if item.get("capacity") != cap:
                item.clear()
                item.update(capacity=cap, history=[], fills=[])
            state = states.get(key)
            problem = sensor_check(state, "tank", now)
            level = None if problem else float(state.state)
            history = item["history"]
            fills = item["fills"]
            status = "Unknown"
            if level is None:
                item.pop("base", None)
            else:
                status = (
                    "Critical"
                    if level <= self.options.get("tank_critical", 10)
                    else "Low"
                    if level <= self.options.get("tank_low", 25)
                    else "Normal"
                )
                prior = item.get("status")
                if (
                    prior
                    and prior != status
                    and (status == "Critical" or (status == "Low" and prior == "Normal"))
                ):
                    events.append(
                        (
                            "tank_" + status.lower(),
                            dict(name=tank["name"], percent=level, litres=round(cap * level / 100)),
                        )
                    )
                item["status"] = status
                if not history or stamp - history[-1][0] > 86400:
                    item["base"] = level
                base = item.get("base", level)
                if level - base >= 2:
                    added = cap * (level - base) / 100
                    if fills and 0 <= stamp - fills[-1][0] <= 1800:
                        added += fills.pop()[1]
                    fills.append([stamp, round(added, 1)])
                    item["base"] = level
                elif level <= base:
                    item["base"] = level
                if history and history[-1][0] // 3600 == stamp // 3600:
                    history.pop()
                history.append([stamp, level])
            while history and history[0][0] < stamp - 30 * 86400:
                history.pop(0)
            while fills and fills[0][0] < stamp - 30 * 86400:
                fills.pop(0)
            rows.append(
                dict(
                    name=tank["name"],
                    capacity=cap,
                    included=tank.get("included", True),
                    percent=level,
                    litres=round(cap * level / 100, 1) if level is not None else None,
                    status=status,
                    error=problem,
                    history=history,
                    fills=fills,
                )
            )
        self.rows = rows
        return events

    def summary(self, meter, now):
        if not self.rows:
            return None
        avg = average_week(meter, now.astimezone(SAST).date())
        measured = avg is not None and avg > 0
        rate = avg if measured else self.options.get("typical_use", 0)
        included = [r for r in self.rows if r["included"]]

        def total(rows):
            if rows and all(r["litres"] is not None for r in rows):
                return round(sum(r["litres"] for r in rows), 1)
            return None

        available = total(included)
        capacity = sum(r["capacity"] for r in self.rows)
        litres = total(self.rows)
        emergency = self.options.get("emergency", 0)
        return dict(
            tanks=self.rows,
            capacity=capacity,
            litres=litres,
            percent=None if litres is None else round(100 * litres / capacity, 1),
            available=available,
            usableCapacity=sum(r["capacity"] for r in included),
            emergency=emergency,
            rate=round(rate, 2),
            measured=measured,
            days=round(max(0, available - emergency) / rate, 1)
            if rate and available is not None
            else None,
        )


def prepare(reserve, row, now):
    """Assume a complete loss of supply for the remaining scheduled window."""
    start = instant(row.get("start"))
    end = instant(row.get("end"))
    if not reserve or not start or not end or end <= max(start, now):
        return None
    hours = (end - max(start, now)).total_seconds() / 3600
    rate = reserve["rate"]
    available = reserve["available"]
    demand = ceil(rate * hours / 24) if rate else None
    required = demand + reserve["emergency"] if demand is not None else None
    shortfall = (
        ceil(max(0, required - available))
        if required is not None and available is not None
        else None
    )
    return dict(
        id=row["id"],
        area=row["area"],
        start=row["start"],
        end=row["end"],
        hours=round(hours, 1),
        demand=demand,
        required=required,
        shortfall=shortfall,
        overCapacity=required is not None and required > reserve["usableCapacity"],
    )
