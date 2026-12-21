"""Parse public water information and match locations entirely on the HA host."""

import math
import re
from datetime import UTC, date, datetime, timedelta
from html import unescape

from .const import CLOSED
from .locations import STATIONS


def point_in_ring(point, ring):
    x, y = point
    inside = False
    a, b = ring[-1]
    for c, d in ring:
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a:
            inside = not inside
        a, b = c, d
    return inside


def contains(point, polygons):
    return any(
        rings
        and point_in_ring(point, rings[0])
        and not any(point_in_ring(point, r) for r in rings[1:])
        for rings in polygons
    )


def suburbs_at(features, point):
    matches = []
    for feature in features:
        g = feature["geometry"]
        polygons = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        if contains(point, polygons):
            matches.append(feature["properties"]["OFC_SBRB_NAME"].strip().upper())
    return matches


def geometry(value):
    """Read 2D WKT polygons. Ignore unsupported geometry without dropping the advisory."""
    if not value:
        return []
    try:
        from json import loads

        kind, raw = value.upper().strip().split("(", 1)
        if kind.strip() not in ("MULTIPOLYGON", "POLYGON") or not re.fullmatch(
            r"[\d.(),\s+-]+", raw
        ):
            return []
        raw = re.sub(r"([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)", r"[\1,\2]", raw)
        rings = loads("[" + raw.replace("(", "[").replace(")", "]"))
        polys = [rings] if kind.strip() == "POLYGON" else rings
        if all(
            p and all(len(r) >= 3 and all(16 < x < 21 and -36 < y < -31 for x, y in r) for r in p)
            for p in polys
        ):
            return polys
    except (ValueError, TypeError, RecursionError):
        pass
    return []


def distance_km(point, polygons):
    """Minimum distance to a polygon boundary, using local equirectangular projection."""
    if not polygons:
        return None
    if contains(point, polygons):
        return 0.0
    lon, lat = point
    scale = 111.195 * math.cos(math.radians(lat))
    minimum = math.inf
    for poly in polygons:
        for ring in poly:
            pts = [((x - lon) * scale, (y - lat) * 111.195) for x, y in ring]
            a, b = pts[-1]
            for x, y in pts:
                dx, dy = x - a, y - b
                t = max(0, min(1, -(a * dx + b * dy) / (dx * dx + dy * dy or 1)))
                minimum = min(minimum, math.hypot(a + dx * t, b + dy * t))
                a, b = x, y
    return round(minimum, 3)


def instant(value):
    try:
        t = datetime.fromisoformat(value)
        return t.astimezone(UTC) if t.tzinfo else None
    except (ValueError, TypeError):
        return None


def text(value, limit=140):
    return " ".join(str(value or "").split())[:limit]


def alerts(rows, planned, options, point):
    if not isinstance(rows, list) or any(
        not isinstance(r, dict) or "service_area" not in r for r in rows
    ):
        raise ValueError("Invalid municipal feed")
    results = {}
    selected = set(options.get("suburbs", []))
    radius = options.get("radius", 0)
    for row in rows:
        if row["service_area"] != "Water & Sanitation":
            continue
        ref = int(row["Id"])
        area = text(row.get("area"))
        names = {text(n).upper() for n in row.get("inferred_suburbs") or [] if n}
        if area:
            names.add(area.upper())
        polys = geometry(row.get("geospatial_footprint"))
        dist = distance_km(point, polys) if radius else None
        matched = sorted(names & selected)
        nearby = dist is not None and dist <= radius
        start = instant(row.get("start_timestamp"))
        end = instant(row.get("forecast_end_timestamp"))
        status = text(row.get("status")) or "Not reported"
        # Bound map data without reducing precision for home matching.
        outlines = []
        for poly in sorted(polys, key=lambda p: len(p[0]), reverse=True)[:5]:
            for ring in poly[:3]:
                outlines.append(
                    [
                        [round(x, 5), round(y, 5)]
                        for x, y in ring[:: max(1, math.ceil(len(ring) / 48))]
                    ]
                )
        places = []
        for place in options.get("places", []):
            if place["city"] != "CPT":
                continue
            near = (
                distance_km(place["point"], polys)
                if place.get("radius") and place.get("point")
                else None
            )
            if names.intersection(n.upper() for n in place["areas"]) or (
                near is not None and near <= place["radius"]
            ):
                places.append(place["key"])
        results[ref] = dict(
            places=places,
            id=ref,
            title=text(row.get("title")) or "Water & Sanitation",
            area=area.title(),
            location=text(row.get("location")),
            detail=text(row.get("description"), 460),
            suburbs=sorted(names)[:32],
            matched=matched,
            local=bool(matched or nearby),
            distance=dist,
            start=start.isoformat() if start else None,
            end=end.isoformat() if end else None,
            planned=planned,
            status=status,
            closed=status in CLOSED,
            rings=outlines,
        )
    return sorted(results.values(), key=lambda r: (not r["local"], r["closed"], r["start"] or ""))


def pct(v):
    num = float(str(v).strip().lstrip("#").replace(",", "."))
    if not 0 <= num <= 250:
        raise ValueError("Invalid storage")
    return num


def optional(v):
    try:
        return pct(v)
    except (ValueError, TypeError):
        return None


def provincial(html):
    stamp = re.search(r"State of Dams on\s+(\d{4}-\d{2}-\d{2})", html, re.I)
    if not stamp:
        raise ValueError("Missing DWS date")
    result = {"date": date.fromisoformat(stamp[1]).isoformat(), "dams": []}
    conflicts = []
    for raw in re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, re.I | re.S):
        cells = [
            text(unescape(re.sub("<[^>]+>", "", c)))
            for c in re.findall(r"<td\b[^>]*>(.*?)</td>", raw, re.I | re.S)
        ]
        if len(cells) < 5:
            continue
        if cells[0].strip().lower() == "total":
            result.update(
                percent=pct(cells[-3]), lastWeek=optional(cells[-2]), lastYear=optional(cells[-1])
            )
        elif len(cells) == 8 and optional(cells[-3]) is not None:
            match = re.search(r"[?&]station=([a-z0-9]{5,12})\b", unescape(raw), re.I)
            station = match[1].upper() if match else None
            # DWS H1R003 is Ceres. The Western Cape page has also listed
            # unrelated Eastern Cape stations under the same dam and river.
            if cells[0].casefold() in ("ceres", "ceres dam") and station in (
                "S7R001",
                "S7R002",
                "S7R003",
            ):
                conflicts.append(station or "unknown")
                continue
            approx = (
                station == "Q5L001"
                and cells[0] == "Elands Drift Dam"
                and cells[1] == "Great Fish River"
            )
            result["dams"].append(
                dict(
                    name=cells[0],
                    station=station,
                    approx=approx,
                    point=STATIONS.get("Q5R001" if approx else station),
                    date=result["date"],
                    river=cells[1],
                    percent=pct(cells[-3]),
                    lastYearPercent=optional(cells[-1]),
                    lastWeek=optional(cells[-2]),
                    latest=cells[-3].startswith("#"),
                )
            )
    # Preserve alternate station series without inflating the reservoir count.
    # Preferred IDs are from the DWS 15 December 2025 national register.
    preferred = {"S3R005", "Q9R002", "S1R002", "H1R003"}
    groups = {}
    for dam in result["dams"]:
        key = (dam["name"].casefold(), dam["river"].casefold())
        group = groups.setdefault(key, [])
        if dam not in group:
            group.append(dam)
    result["dams"] = []
    for group in groups.values():
        group.sort(key=lambda r: (r["station"] not in preferred, r["latest"], r["station"] or "~"))
        main, *extra = group
        if extra:
            main["alternates"] = extra
        result["dams"].append(main)
    if conflicts:
        result["conflicts"] = conflicts
    if "percent" not in result or not result["dams"]:
        raise ValueError("Missing provincial readings")
    return result


def storage(summary, dams):
    stamp = date.fromisoformat(summary["date"]).isoformat()
    rows = [
        dict(
            name=text(d["name"]),
            percent=pct(d["percent"]),
            lastYearPercent=optional(d.get("lastYearPercent")),
            date=d["date"],
        )
        for d in dams["dams"]
    ]
    if len(rows) != 6:
        raise ValueError("Missing major dams")
    return dict(
        date=stamp,
        percent=pct(summary["percent"]),
        lastYear=optional(summary.get("lastYear", {}).get("percent")),
        dams=rows,
    )


def history(payload):
    values = [
        (date.fromisoformat(x["date"]).isoformat(), pct(x["percent"])) for x in payload["readings"]
    ]
    if not values:
        raise ValueError("No historical readings")
    return sorted(values)[-1831:]


def check_age(data, days, now):
    if not -1 <= (now.date() - date.fromisoformat(data["date"])).days <= days:
        raise ValueError("Stale report")
    return data


class Transitions:
    """Baseline on startup. Never infer restoration from disappearance or an elapsed ETA."""

    def __init__(self):
        self.samples = {}
        self.fired = set()

    def update(self, name, data, now, threshold=50):
        old = self.samples.get(name)
        events = []
        self.samples[name] = data
        if name in ("storage", "province"):
            if old and data["percent"] < threshold <= old["percent"]:
                events.append(("low", data))
        elif name == "restriction":
            if old and old["level"] != data["level"]:
                events.append(("restriction", data))
        elif name in ("planned", "unplanned"):
            previous = {r["id"]: r for r in old or []}
            for row in data:
                prior = previous.get(row["id"])
                if old is not None:
                    if not row["closed"] and (not prior or (row["local"] and not prior["local"])):
                        events.append(("planned" if row["planned"] else "incident", row))
                    if prior and row["closed"] and not prior["closed"]:
                        events.append(("resolved", row))
                    if (
                        not row["closed"]
                        and row["status"] == "Crew on Site"
                        and (not prior or prior["status"] != row["status"])
                    ):
                        events.append(("crew", row))
                    if prior and not row["closed"] and row["end"] != prior["end"]:
                        events.append(("forecast", row))
        return events

    def reminders(self, now):
        rows = self.samples.get("planned", [])
        events = []
        keep = set()
        for r in rows:
            start = instant(r["start"])
            if not start or r["closed"]:
                continue
            for name, hours in (("day", 24), ("hour", 1)):
                key = (r["id"], r["start"], name)
                keep.add(key)
                left = start - now
                if timedelta(0) < left <= timedelta(hours=hours) and key not in self.fired:
                    self.fired.add(key)
                    if left > timedelta(hours=hours, minutes=-2):
                        events.append((name, r))
        self.fired.intersection_update(keep)
        return events
