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
        self.alerted = False
        self.previous = None
        self.status = "Reading unavailable"

    def sample(self, pressure, flow, now):
        """Return one event after sustained low pressure. Require recovery before rearming."""
        p = reading(pressure, now)
        if not p or p[1] not in BAR:
            self.status = "Reading unavailable"
            self.since = self.previous = None
            return None
        bar = p[0] * BAR[p[1]]
        if bar >= self.limit and (not self.alerted or bar >= self.limit + 0.1):
            self.previous = bar
            self.since = None
            self.alerted = False
            self.status = "Pressure normal"
            return None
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
