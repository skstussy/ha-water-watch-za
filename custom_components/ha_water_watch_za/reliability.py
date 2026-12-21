"""Bounded intervals of observed pressure and unusual flow, independent of City logs."""

from .model import instant


class Reliability:
    def __init__(self, options, store):
        scope = [options.get(k) for k in ("supply_pressure", "supply_flow", "irrigation", "region")]
        if store.get("scope") != scope:
            store.clear()
            store.update(scope=scope, coverage=[], events=[])
        self.coverage = store["coverage"]
        self.events = store["events"]
        self.active = {}
        self.last = None
        # An unobserved restart interval must not count as coverage or recovery.
        for event in reversed(self.events):
            if event["state"] == "Active":
                event["state"] = "Monitoring stopped"

    def sample(self, now, monitor, leaks, incidents):
        stamp = int(now.timestamp())
        cutoff = stamp - 90 * 86400
        continuous = self.last is not None and 0 <= stamp - self.last <= 125
        valid = monitor and monitor.status != "Reading unavailable"
        if valid:
            if (
                continuous
                and self.coverage
                and self.coverage[-1][1] == self.last
                and self.pressure_valid
            ):
                self.coverage[-1][1] = stamp
            else:
                self.coverage.append([stamp, stamp])
        self.pressure_valid = bool(valid)
        self.last = stamp
        while self.coverage and self.coverage[0][1] < cutoff:
            self.coverage.pop(0)
        for kind, ongoing, known in (
            ("Pressure", valid and monitor.alerted, valid),
            ("Leak", leaks and leaks.alarm, leaks and leaks.rate is not None),
        ):
            current = self.active.get(kind)
            if current and (not continuous or not ongoing):
                if continuous and known:
                    current["end"] = stamp
                    current["state"] = "Recovered" if kind == "Pressure" else "Flow ended"
                    if kind == "Pressure":
                        current["observedRecovery"] = stamp
                else:
                    current["state"] = "Monitoring stopped"
                self.active.pop(kind)
                current = None
            if not ongoing:
                continue
            if not current:
                start = stamp
                if kind == "Leak" and leaks.start:
                    start = int(leaks.start.timestamp())
                elif kind == "Pressure" and monitor.since:
                    start = max(self.coverage[-1][0], int(monitor.since.timestamp()))
                current = dict(
                    kind=kind,
                    start=start,
                    end=stamp,
                    state="Active",
                    notice=None,
                    litres=None,
                    reason=monitor.status if kind == "Pressure" else leaks.status,
                )
                self.active[kind] = current
                self.events.append(current)
            current["end"] = stamp
            if kind == "Leak":
                current["litres"] = round(leaks.litres, 1)
            elif incidents:
                for row in incidents:
                    if current["notice"] and current["notice"] != str(row["id"]):
                        continue
                    if row["local"] and not row["closed"] and (instant(row["start"]) or now) <= now:
                        current["estimatedEnd"] = row.get("end")
                        current["notice"] = str(row["id"])
                        break
        if self.events and self.events[0]["end"] < cutoff:
            self.events[:] = [e for e in self.events if e["end"] >= cutoff]

    def summary(self, now):
        stamp = int(now.timestamp())
        windows = {}
        for days in (7, 30, 90):
            cutoff = stamp - days * 86400

            def overlap(a, b, cutoff=cutoff):
                return max(0, min(b, stamp) - max(a, cutoff))

            covered = sum(overlap(a, b) for a, b in self.coverage)
            durations = [
                overlap(e["start"], e["end"])
                for e in self.events
                if e["kind"] == "Pressure" and e["end"] >= cutoff and e["start"] <= stamp
            ]
            windows[str(days)] = dict(
                observed=covered,
                low=sum(durations),
                reliability=round(100 * max(0, 1 - sum(durations) / covered), 2)
                if covered
                else None,
                count=len(durations),
                longest=max(durations, default=0),
                average=round(sum(durations) / len(durations)) if durations else 0,
            )
        return dict(
            asOf=stamp,
            windows=windows,
            events=sorted(self.events, key=lambda e: e["start"], reverse=True),
        )
