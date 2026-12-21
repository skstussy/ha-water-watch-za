"""Storage scenarios based on dated observations, in percentage points."""

from datetime import date, timedelta
from statistics import median


def outlook(report, history, threshold):
    """Combine recent pace with comparable periods. Never assume gaps are zero change."""
    if not report or report.get("percent") is None:
        return None
    end = date.fromisoformat(report["date"])
    current = report["percent"]
    readings = {date.fromisoformat(d): p for d, p in history or [] if d < report["date"]}
    readings[end] = current

    def near(day):
        for delta in (0, -1, 1, -2, 2, -3, 3, -4, 4):
            key = day + timedelta(days=delta)
            if key in readings:
                return readings[key]
        return None

    recent = sorted((d, p) for d, p in readings.items() if 0 <= (end - d).days <= 32)
    span = (end - recent[0][0]).days
    if len(recent) < 4 or span < 24:
        return {"asOf": report["date"], "needed": max(1, 28 - span), "points": []}
    # Median pairwise slope reduces the impact of a single short-lived jump.
    slope = median(
        (p2 - p1) / (d2 - d1).days for d1, p1 in recent for d2, p2 in recent if (d2 - d1).days >= 7
    )
    points = []
    crossing = None
    last_day, last_level = 0, current
    for days in (30, 60, 90):
        seasonal = []
        for year in range(1, 6):
            try:
                start = end.replace(year=end.year - year)
            except ValueError:
                start = end.replace(year=end.year - year, day=28)
            before, after = near(start), near(start + timedelta(days=days))
            if before is not None and after is not None:
                seasonal.append(after - before)
        pace = slope * days
        # As the horizon increases, give the seasonal median more weight.
        weight = 30 / (30 + days) if len(seasonal) >= 2 else 1
        change = pace if weight == 1 else weight * pace + (1 - weight) * median(seasonal)
        candidates = [pace, *seasonal, 0]

        def level(delta):
            return round(max(0, min(max(100, current), current + delta)), 1)

        projected = level(change)
        if crossing is None and last_level > threshold >= projected:
            crossing = last_day + round(
                (days - last_day) * (last_level - threshold) / (last_level - projected)
            )
        points.append(
            dict(
                days=days,
                date=(end + timedelta(days=days)).isoformat(),
                percent=projected,
                low=level(min(candidates)),
                high=level(max(candidates)),
                years=len(seasonal),
            )
        )
        last_day, last_level = days, projected
    return {
        "asOf": report["date"],
        "weekly": round(7 * slope, 2),
        "points": points,
        "crossing": crossing,
        "threshold": threshold,
        "recent": [[(d - end).days, p] for d, p in recent],
    }
