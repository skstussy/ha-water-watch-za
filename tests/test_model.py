from datetime import UTC, datetime, timedelta

import pytest

from custom_components.ha_water_watch_za import model as m
from custom_components.ha_water_watch_za.providers import Client, Down, delay

NOW = datetime(2026, 12, 17, 9, tzinfo=UTC)
OUTER = "(18 -34,19 -34,19 -33,18 -33,18 -34)"
HOLE = "(18.4 -33.6,18.6 -33.6,18.6 -33.4,18.4 -33.4,18.4 -33.6)"
ROW = {
    "Id": 32,
    "service_area": "Water & Sanitation",
    "area": "Test",
    "status": "Assigned",
    "start_timestamp": (NOW + timedelta(days=1)).isoformat(),
    "inferred_suburbs": ["North"],
    "geospatial_footprint": "POLYGON (" + OUTER + ")",
}


def rows(**updates):
    return m.alerts(
        [{**ROW, **updates}, {"service_area": "Stormwater"}],
        True,
        {"suburbs": ["NORTH"]},
        (18.7, -33.5),
    )


def test_geometry():
    polygons = m.geometry(f"MULTIPOLYGON (({OUTER},{HOLE}))")
    assert not m.contains((18.5, -33.5), polygons)
    assert m.contains((18.8, -33.5), polygons)
    assert 9 < m.distance_km((19.1, -33.5), polygons) < 10
    assert m.distance_km((18.9, -33.5), polygons) == 0
    assert m.geometry("POINT(18 -33)") == []
    f = {
        "properties": {"OFC_SBRB_NAME": "Test "},
        "geometry": {"type": "MultiPolygon", "coordinates": polygons},
    }
    assert m.suburbs_at([f], (18.9, -33.5)) == ["TEST"]
    assert m.suburbs_at([f], (18.5, -33.5)) == []


def test_notices():
    (r,) = rows()
    assert r["local"] and r["matched"] == ["NORTH"]
    assert m.alerts([ROW], False, {"radius": 10}, (19.1, -33.5))[0]["local"]
    assert not m.alerts([ROW], False, {"radius": 8}, (19.1, -33.5))[0]["local"]
    assert not rows(geospatial_footprint=None)[0]["rings"]
    with pytest.raises(ValueError):
        m.alerts([{}], False, {}, (18, -34))


def test_events():
    t = m.Transitions()

    def update(r):
        return [k for k, _ in t.update("planned", r, NOW)]

    assert update(rows()) == []
    assert t.reminders(NOW)[0][0] == "day"
    assert not t.reminders(NOW)
    assert t.reminders(NOW + timedelta(hours=23))[0][0] == "hour"
    assert update(rows(status="Crew on Site", forecast_end_timestamp=NOW.isoformat())) == [
        "crew",
        "forecast",
    ]
    assert update(rows(status="Issue Resolved")) == ["resolved"]
    assert update(rows(status="Closed")) == []
    assert update([]) == []
    assert update(rows()) == ["planned"]
    assert update([]) == []
    assert not t.reminders(NOW)
    assert not t.update("province", {"percent": 50}, NOW)
    assert t.update("province", {"percent": 49}, NOW)[0][0] == "low"
    assert not t.update("province", {"percent": 30}, NOW)
    assert not t.update("restriction", {"level": "A"}, NOW)
    assert t.update("restriction", {"level": "B"}, NOW)[0][0] == "restriction"


def test_reports():
    def tr(cells):
        return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"

    html = (
        "Gauteng Provincial State of Dams on 2026-12-14"
        + tr(["Lake", "River", "x", "y", "z", "#101,8", "90", "-"])
        + tr(["Total", "a", "b", "100.7", "95", "70"])
    )
    result = m.check_age(m.provincial(html), 16, NOW)
    assert result["percent"] == 100.7
    assert result["dams"][0]["latest"]
    assert result["dams"][0]["lastYearPercent"] is None
    with pytest.raises(ValueError):
        m.provincial("<html/>")
    with pytest.raises(ValueError):
        m.check_age(result, 1, NOW)
    d = {"date": "2026-12-15", "name": "Demo", "percent": 70}
    assert m.storage(d, {"dams": [d] * 6})["percent"] == 70
    assert m.history({"readings": [d]}) == [("2026-12-15", 70)]
    with pytest.raises(ValueError):
        m.storage(d, {"dams": [d] * 2})


async def test_provider_backoff():
    from unittest.mock import MagicMock

    assert delay("3600") == 3600 and delay("bad") == 900
    sess = MagicMock()
    result = sess.get.return_value.__aenter__.return_value
    result.status = 429
    result.headers = {"Retry-After": "1500"}
    c = Client(sess)
    for _ in range(2):
        with pytest.raises(Down) as ex:
            await c.get("https://example.org")
        assert ex.value.retry == 1500
    with pytest.raises(Down):
        await c.get("https://example.org/other")
    assert sess.get.call_count == 1
    assert c.usage() == {"example.org": 1}
