"""Local, opt-in supply monitoring. A quiet flow meter alone never signals an outage."""

from datetime import timedelta
from math import isfinite

from .model import instant

BAR = {
    "bar": 1,
    "mbar": 0.001,
    "pa": 1e-5,
    "hpa": 0.001,
    "kpa": 0.01,
    "mpa": 10,
    "psi": 0.06894757,
    "atm": 1.01325,
}
FLOW = {"l/min", "l/s", "l/h", "m³/h", "m³/s", "m3/h", "gal/min", "gpm"}


def reading(state, now):
    if not state or now - state.last_reported > timedelta(minutes=30):
        return None
    try:
        value = float(state.state)
    except (ValueError, TypeError):
        return None
    if not isfinite(value) or value < 0:
        return None
    return value, str(state.attributes.get("unit_of_measurement", "")).strip().lower()


def local_context(rows, now):
    if rows is None:
        return "City incident feed unavailable"
    for row in rows:
        if row["local"] and not row["closed"] and (instant(row["start"]) or now) <= now:
            return f"{row['area']} · Local incident reported"
    return "No active local incident reported"


class SupplyMonitor:
    def __init__(self, options):
        self.limit = options.get("low_bar", 0.5)
        self.hold = timedelta(minutes=options.get("low_minutes", 2))
        self.since = None
        self.stable = timedelta(minutes=options.get("recovery_minutes", 0))
        self.recovering = None
        self.unstable = False
        self.last = None
        self.alerted = False
        self.previous = None
        self.status = "Reading unavailable"

    def sample(self, pressure, flow, now):
        """Return one event after sustained low pressure. Require recovery before rearming."""
        if self.last and now - self.last > timedelta(seconds=125):
            self.recovering = None
        self.last = now
        p = reading(pressure, now)
        if not p or p[1] not in BAR:
            self.status = "Reading unavailable"
            self.since = self.previous = self.recovering = None
            return None
        bar = p[0] * BAR[p[1]]
        if bar >= self.limit and (not self.alerted or bar >= self.limit + 0.1):
            if self.alerted and self.stable:
                self.recovering = self.recovering or now
                if now - self.recovering < self.stable:
                    self.status = "Recovering"
                    return None
            self.recovering = None
            self.unstable = False
            self.previous = bar
            self.since = None
            self.alerted = False
            self.status = "Pressure normal"
            return None
        if self.recovering:
            self.unstable = True
            self.recovering = None
        self.since = self.since or now
        if not self.alerted and now - self.since < self.hold:
            self.status = "Checking low pressure"
            return None
        f = reading(flow, now)
        valid_flow = f and f[1] in FLOW
        self.status = "Low pressure" if valid_flow and f[0] > 0 else "Possible interruption"
        if self.alerted:
            return None
        self.alerted = True
        return {
            "status": self.status,
            "bar": round(bar, 2),
            "previous": self.previous,
            "flowing": (f[0] > 0) if valid_flow else None,
        }


def reserve_text(states, config):
    """Optional notification context using the subscribing card's tank configuration."""

    def value(key, units):
        state = states.get(config[key])
        if not state:
            return None
        unit = str(state.attributes.get("unit_of_measurement") or "").strip().lower()
        try:
            number = float(state.state)
            return number * units[unit] if isfinite(number) and number >= 0 else None
        except (TypeError, ValueError, KeyError):
            return None

    level = value("tank", {"%": 1, "": 1})
    if level is None or level > 100:
        return ""
    text = f"Tank {level:g}%"
    rate = config.get("typical")
    if config.get("average"):
        rate = value(
            "average",
            {
                **dict.fromkeys(("l", "l/d", "l/day", "litres", "liters"), 1),
                **dict.fromkeys(("m³", "m3", "kl", "m³/day", "m³/d", "kl/day"), 1000),
            },
        )
    if rate and config.get("capacity"):
        text += f" · estimated {level * config['capacity'] / (100 * rate):.1f} days remaining"
    return text


def assess(monitor, incidents, planned, now):
    """A property reading and an advisory are independent evidence."""
    active = next(
        (
            r
            for r in incidents or []
            if r["local"] and not r["closed"] and (instant(r["start"]) or now) <= now
        ),
        None,
    )
    work = next(
        (
            r
            for r in planned or []
            if r["local"]
            and not r["closed"]
            and (instant(r["end"]) or now + timedelta(days=1)) > now
        ),
        None,
    )
    state = monitor.status if monitor else "Reading unavailable"
    label = {
        "Pressure normal": "Normal",
        "Low pressure": "Degraded",
        "Checking low pressure": "Degraded",
        "Possible interruption": "Possible outage",
        "Recovering": "Recovering",
    }.get(state, "Unknown")
    reasons = []
    if monitor:
        reasons.append(state)
        if monitor.recovering:
            reasons.append(
                f"Stable for {int((now - monitor.recovering).total_seconds() // 60)} of {int(monitor.stable.total_seconds() // 60)} minutes"
            )
        elif monitor.unstable:
            reasons.append("Pressure fell again during recovery")
    else:
        reasons.append("No household pressure monitor")
    if active:
        reasons.append("Local incident reported · " + active["area"])
    if work:
        reasons.append("Planned work · " + work["area"])
        if (label == "Normal" or monitor is None) and not active:
            label = "Scheduled"
    if label in ("Degraded", "Possible outage") and not active and not work:
        reasons.append(
            "No matching City notice. Check plumbing and supply."
            if incidents is not None and planned is not None
            else "Municipal cause unknown. Check local plumbing too."
        )
    if label == "Possible outage":
        reasons.append("No positive flow confirmed")
    return dict(label=label, evidence=reasons)
