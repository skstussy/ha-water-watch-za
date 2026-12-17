"""Local incident history, dam identifiers and free forecast regressions."""

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.ha_water_watch_za.model import provincial
from custom_components.ha_water_watch_za.water import (
    RESERVOIRS,
    observe,
    overdue_events,
    rainfall,
    summary,
    supply,
)

now = datetime(2026, 12, 17, 10, tzinfo=UTC)
row = dict(
    id=1,
    title="Water main",
    area="Test",
    closed=False,
    local=True,
    start=now.isoformat(),
    status="Open",
)


def test_observation_windows():
    log = {}
    pair = [row, dict(row, id=2)]
    observe(log, pair, now, 210)
    observe(log, pair, now + timedelta(minutes=4), 210)
    observe(log, pair, now + timedelta(minutes=34), 210)
    observe(log, [dict(row, closed=True)], now + timedelta(minutes=38), 210)
    report = summary(log, now + timedelta(minutes=39))
    assert report["count"] == 2 and report["minutes"] == 4
    assert not any(r["active"] for r in report["items"])
    assert summary(log, now + timedelta(days=31))["count"] == 0
    assert supply([], [], now) == "No open notices"
    assert supply(None, [], now) == "Coverage incomplete"
    assert supply(pair, [], now) == "Incident reported"
    assert supply([], pair, now) == "Work reported"


def test_ceres():
    def tr(cells):
        return "<tr>" + "".join(f"<td>{x}</td>" for x in cells) + "</tr>"

    html = "State of Dams on 2026-12-14" + tr(["Total", 0, 67.9, 70, 78])
    for code, value in [("S7R001", 104.8), ("S7R002", 100), ("S7R003", 89.4), ("H1R003", 76.6)]:
        html += tr(
            [
                "Ceres Dam",
                "Koekedou River",
                "",
                f"<a href='percentile.aspx?station={code}'>Indicators</a>",
                17.3,
                value,
                78.8,
                89.6,
            ]
        )
    result = provincial(html)
    (dam,) = result["dams"]
    assert result["percent"] == 67.9 and dam["percent"] == 76.6
    assert dam["station"] == "H1R003" and dam["date"] == result["date"]
    assert len(result["conflicts"]) == 3


def test_forecast():
    times = [(now.date() + timedelta(days=i)).isoformat() for i in range(7)]
    site = dict(
        daily_units=dict(rain_sum="mm", showers_sum="mm"),
        daily=dict(time=times, rain_sum=[2] * 7, showers_sum=[0.3] * 7),
    )
    data = [site for _ in RESERVOIRS]
    assert rainfall(data, now)["mm"]["Voëlvlei"] == [2.3] * 7
    with pytest.raises(ValueError):
        rainfall(data[:-1], now)
    with pytest.raises(ValueError):
        rainfall(data, now + timedelta(days=1))
    site["daily"]["showers_sum"][3] = None
    with pytest.raises(TypeError):
        rainfall(data, now)


@pytest.mark.parametrize(
    "name,code,old",
    [
        ("Glen Melville Dam", "Q9R002", "Q9L001"),
        ("Macubeni Dam", "S1R002", "S1L001"),
        ("Boesmanskrantz Dam", "S3R005", "S3L001"),
        ("Future Dam", "Z3R001", "Z3R002"),
    ],
)
def test_duplicate_stations(name, code, old):
    def tr(cells):
        return "<tr>" + "".join(f"<td>{x}</td>" for x in cells) + "</tr>"

    html = "State of Dams on 2026-12-14" + tr(["Total", 0, 70, 65, 78])
    for station, river in [(old, "North"), (code, "North"), (code, "North"), ("Z4R005", "South")]:
        html += tr(
            [
                name,
                river,
                "",
                f"<a href='percentile.aspx?station={station}'>Indicators</a>",
                17.3,
                75 if station == code else 79,
                78.8,
                89.6,
            ]
        )
    result = provincial(html)
    first, second = result["dams"]
    assert first["station"] == code and first["percent"] == 75
    assert [d["station"] for d in first["alternates"]] == [old]
    assert second["river"] == "South"


def test_local_overdue_once():
    log = {}
    incident = dict(row, planned=False, end=(now + timedelta(minutes=2)).isoformat())
    records = [
        incident,
        dict(incident, id=2, local=False),
        dict(incident, id=3, closed=True),
        dict(incident, id=4, end=None),
        dict(incident, id=5, end="invalid"),
        dict(incident, id=6, planned=True),
        dict(incident, id=7, end=(now - timedelta(hours=1)).isoformat()),
    ]
    observe(log, records, now, 210)
    assert not overdue_events(log, records, now, baseline=True)
    assert not overdue_events(log, records, now + timedelta(minutes=2))
    later = now + timedelta(minutes=3)
    assert not overdue_events(
        log, [dict(incident, end=(later + timedelta(hours=1)).isoformat())], later
    )
    assert overdue_events(log, records, later) == [("overdue", dict(incident, overdue_minutes=1))]
    observe(log, [], later, 210)
    observe(log, records, later, 210)
    assert not overdue_events(log, records, later + timedelta(minutes=1))
    log = {}
    observe(log, records, later, 210)
    assert not overdue_events(log, records, later, baseline=True)
    assert not overdue_events(log, records, later + timedelta(minutes=1))
