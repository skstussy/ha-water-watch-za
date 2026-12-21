"""Bounded, local water meter history and flow anomaly detection."""

from calendar import monthrange
from datetime import timedelta, timezone
from statistics import mean

from .household import reading

SAST = timezone(timedelta(hours=2))
VOLUME = {
    "l": 1,
    "litres": 1,
    "liters": 1,
    "l/day": 1,
    "l/d": 1,
    "m³": 1000,
    "m3": 1000,
    "kl": 1000,
    "m³/day": 1000,
    "kl/day": 1000,
}
LPM = {
    "l/min": 1,
    "l/s": 60,
    "l/h": 1 / 60,
    "m³/h": 1000 / 60,
    "m3/h": 1000 / 60,
    "m³/s": 60000,
    "gal/min": 3.785411784,
    "gpm": 3.785411784,
}


def consumption(days, today, target, partial=()):
    """Aggregate calendar periods. Unknown days remain distinct from measured zeroes."""

    def period(start, stop):
        keys = [(start + timedelta(days=i)).isoformat() for i in range((stop - start).days)]
        values = [days[k] for k in keys if k in days]
        covered = sum(k in days and k not in partial for k in keys)
        return [
            start.isoformat(),
            round(sum(values), 1) if values else None,
            covered,
            (stop - start).days,
        ]

    def months(offset):
        y, m = divmod(today.year * 12 + today.month - 1 - offset, 12)
        return today.replace(year=y, month=m + 1, day=1)

    monday = today - timedelta(days=today.weekday())
    daily = [
        period(today - timedelta(days=i), today - timedelta(days=i - 1))
        for i in reversed(range(30))
    ]
    weekly = [
        period(monday - timedelta(weeks=i), monday - timedelta(weeks=i - 1))
        for i in reversed(range(8))
    ]
    monthly = [period(months(i), months(i - 1)) for i in reversed(range(12))]
    completed = [v for _, v, n, _ in daily[-8:-1] if n]
    estimate = None
    if len(completed) == 7:
        # Only extrapolate a calendar month if every elapsed day is accounted for.
        _, used, count, _ = monthly[-1]
        if count == today.day and daily[-1][2]:
            estimate = round(
                (used or 0)
                - (daily[-1][1] or 0)
                + max(daily[-1][1] or 0, mean(completed))
                + mean(completed) * (monthrange(today.year, today.month)[1] - today.day)
            )
    return dict(daily=daily, weekly=weekly, monthly=monthly, target=target, estimate=estimate)


class Meter:
    def __init__(self, options, store):
        self.target = options.get("daily_target", 0)
        self.total = options.get("meter_total", False)
        scope = [options["usage_meter"], self.total]
        if store.get("scope") != scope:
            store.clear()
            store.update(scope=scope, days={}, partial=[])
        self.store = store
        self.days = store["days"]
        self.current = None

    def sample(self, state, now):
        day = now.astimezone(SAST).date()
        key = day.isoformat()
        value = reading(state, now)
        if (
            not value
            or value[1] not in VOLUME
            or state.last_reported.astimezone(SAST).date() != day
        ):
            self.current = None
            return
        litres = value[0] * VOLUME[value[1]]
        stamp = state.last_reported.timestamp()
        gap = stamp - self.store.get("stamp", stamp)
        previous_day = self.store.get("day")
        if (
            gap > 1800
            and previous_day
            and previous_day != key
            and previous_day not in self.store["partial"]
        ):
            self.store["partial"].append(previous_day)
        last = self.store.get("last")
        if self.total:
            if last is None or litres < last or gap > 1800:
                if key not in self.store["partial"]:
                    self.store["partial"].append(key)
                delta = 0
            else:
                delta = litres - last
            self.days[key] = self.days.get(key, 0) + delta
            self.store["last"] = litres
        else:
            # A daily utility meter may report a reset before its first use.
            self.days[key] = litres
        self.store.update(stamp=stamp, day=key)
        self.current = round(self.days[key], 1)
        if len(self.days) > 400:
            for old in sorted(self.days)[:-400]:
                self.days.pop(old)
            self.store["partial"] = [d for d in self.store["partial"] if d in self.days]

    def summary(self, now):
        return {
            **consumption(
                self.days, now.astimezone(SAST).date(), self.target, self.store["partial"]
            ),
            "current": self.current,
        }


class LeakWatch:
    """One warning per uninterrupted run, with an optional irrigation interlock."""

    def __init__(self, options):
        self.minimum = options.get("leak_rate", 0.5)
        self.duration = options.get("leak_minutes", 60)
        self.night = options.get("night_minutes", 20)
        self.spike = options.get("spike_rate", 25)
        self.exclude = options.get("irrigation")
        self.reset("Waiting for flow")

    def reset(self, status):
        self.status = status
        self.start = self.night_start = self.peak_start = self.last = None
        self.rate = None
        self.litres = 0
        self.alarm = False

    def sample(self, state, irrigation, now):
        if self.exclude:
            mode = irrigation.state if irrigation else None
            if mode not in ("off", "closed"):
                self.reset(
                    "Paused for irrigation"
                    if mode in ("on", "open", "opening")
                    else "Check irrigation sensor"
                )
                return None
        sample = reading(state, now)
        if not sample or sample[1] not in LPM or now - state.last_reported > timedelta(minutes=5):
            self.reset("Flow unavailable")
            return None
        rate = sample[0] * LPM[sample[1]]
        if rate < self.minimum:
            self.reset("No unusual flow")
            self.rate = rate
            return None
        if self.last and not 0 <= (now - self.last).total_seconds() <= 300:
            self.reset("Waiting for flow")
        if self.last:
            self.litres += self.rate * (now - self.last).total_seconds() / 60
        self.last = now
        self.rate = rate
        self.start = self.start or now
        self.night_start = (self.night_start or now) if 0 <= now.astimezone(SAST).hour < 5 else None
        self.peak_start = (self.peak_start or now) if rate >= self.spike else None
        if self.alarm:
            return None
        self.status = "Monitoring flow"
        for start, minutes, reason in (
            (self.peak_start, 2, "High flow spike"),
            (self.night_start, self.night, "Overnight flow"),
            (self.start, self.duration, "Continuous flow"),
        ):
            if start and now - start >= timedelta(minutes=minutes):
                self.alarm = True
                self.status = reason
                return self.summary()
        return None

    def summary(self):
        return dict(
            status=self.status,
            alarm=self.alarm,
            minutes=int((self.last - self.start).total_seconds() / 60) if self.start else 0,
            litres=round(self.litres, 1),
            rate=round(self.rate, 2) if self.rate is not None else None,
        )
