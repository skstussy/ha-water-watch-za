"""Regression coverage for local analytics, forecasts, flow alarms and delivery times."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from custom_components.ha_water_watch_za.analytics import LeakWatch, Meter, consumption
from custom_components.ha_water_watch_za.outlook import outlook
from custom_components.ha_water_watch_za.schedule import due, muted

NOW = datetime(2026, 3, 12, 10, tzinfo=UTC)


def measurement(n, when=NOW, unit="L/min"):
    return SimpleNamespace(
        state=str(n), last_reported=when, attributes={"unit_of_measurement": unit}
    )


def test_sast_calendar_and_partial_periods():
    today = NOW.date()
    days = {(today - timedelta(days=i)).isoformat(): 100 for i in range(1, 40)}
    days[today.isoformat()] = 40
    data = consumption(days, today, 300)
    assert data["monthly"][-1] == ["2026-03-01", 1140, 12, 31]
    assert data["weekly"][-1] == ["2026-03-09", 340, 4, 7]
    assert data["estimate"] == 3100
    assert len(data["daily"]) == 30 and len(data["monthly"]) == 12
    del days["2026-03-10"]
    data = consumption(days, today, 0)
    assert data["estimate"] is None
    assert data["daily"][-3][1] is None
    assert data["monthly"][-1][2] == 11


def test_running_meter_baseline_rollover_and_reset():
    store = {}
    settings = {"usage_meter": "sensor.water", "meter_total": True}
    meter = Meter(settings, store)
    before = NOW.replace(hour=21, minute=58)
    meter.sample(measurement(10, before, "m³"), before)
    meter.sample(measurement(10.025, before, "m³"), before)
    assert meter.current == 25
    after = before + timedelta(minutes=3)
    restored = Meter(settings, store)
    restored.sample(measurement(10040, after, "L"), after)
    assert restored.current == 15
    assert restored.summary(after)["daily"][-2][1] == 25
    restored.sample(measurement(0, after, "L"), after)
    assert restored.current == 15
    restored.sample(measurement(8, after, "L"), after)
    assert restored.current == 23
    later = after + timedelta(hours=2)
    restored.sample(measurement(300, later, "L"), later)
    assert restored.current == 23
    restored.sample(measurement(800, later, "unknown"), later)
    assert restored.current is None
    assert not Meter({"usage_meter": "sensor.another"}, store).days


def test_daily_meter_does_not_carry_yesterdays_value_forward():
    meter = Meter({"usage_meter": "sensor.daily"}, {})
    at = NOW.replace(hour=21, minute=59)
    meter.sample(measurement(0.456, at, "kL"), at)
    assert meter.current == 456
    after = at + timedelta(minutes=2)
    meter.sample(measurement(0.456, at, "kL"), after)
    assert meter.current is None
    meter.sample(measurement(0, after, "L"), after)
    assert meter.current == 0 and meter.summary(after)["daily"][-1][1] == 0


@pytest.mark.parametrize(
    "start,rate,minutes,reason",
    [
        (NOW, 4.2, 60, "Continuous flow"),
        (NOW.replace(hour=22), 1, 20, "Overnight flow"),
        (NOW, 28, 2, "High flow spike"),
    ],
)
def test_flow_cases(start, rate, minutes, reason):
    leak = LeakWatch({})
    events = []
    for minute in range(minutes + 3):
        when = start + timedelta(minutes=minute)
        if event := leak.sample(measurement(rate, when), None, when):
            events.append(event)
    assert len(events) == 1 and events[0]["status"] == reason
    assert events[0]["litres"] == pytest.approx(rate * minutes)
    leak.sample(measurement(0, when), None, when)
    assert not leak.alarm and leak.summary()["minutes"] == 0


def test_irrigation_gaps_and_stale_flow_reset_watch():
    leak = LeakWatch({"irrigation": "switch.water", "leak_minutes": 4})
    off = SimpleNamespace(state="off")
    for minute in range(10):
        at = NOW + timedelta(minutes=minute)
        irrigation = SimpleNamespace(state="on") if minute == 3 else (None if minute == 6 else off)
        assert leak.sample(measurement(0.12, at, "m³/h"), irrigation, at) is None
    assert leak.summary()["rate"] == 2
    assert leak.summary()["minutes"] == 2
    leak.sample(measurement(3, NOW), off, at)
    assert leak.rate is None and not leak.alarm
    later = at + timedelta(minutes=9)
    assert leak.sample(measurement(5, later), off, later) is None
    assert leak.summary()["minutes"] == 0


def test_projection_and_comparable_years():
    end = NOW.date()
    report = {"date": end.isoformat(), "percent": 65}
    readings = [((end - timedelta(days=i)).isoformat(), 65 + i * 0.1) for i in range(32)]
    result = outlook(report, readings, 60)
    assert result["crossing"] == 50 and result["weekly"] == -0.7
    assert [r["percent"] for r in result["points"]] == [62, 59, 56]
    for year in (2025, 2024, 2023):
        for days in (0, 30, 60, 90):
            readings.append(
                ((end.replace(year=year) + timedelta(days=days)).isoformat(), 50 + days * 0.2)
            )
    result = outlook(report, readings, 60)
    assert all(p["years"] == 3 and p["low"] <= p["percent"] <= p["high"] for p in result["points"])
    assert result["crossing"] is None
    assert result["points"][0]["percent"] == 66.5
    assert not outlook(report, readings[:3], 60)["points"]
    assert outlook(None, readings, 60) is None


def test_quiet_hours_and_delivery_windows():
    pref = {
        "events": [],
        "following": {},
        "schedule": {"from": "22:00", "until": "06:30", "briefing": "12:00", "lead": 90},
    }
    assert muted(pref, "leak", NOW.replace(hour=20))
    assert muted(pref, "incident", NOW.replace(hour=3))
    assert not muted(pref, "incident", NOW.replace(hour=4, minute=30))
    pref["schedule"]["urgent"] = True
    assert not muted(pref, "household", NOW.replace(hour=1))
    assert muted(pref, "recovery", NOW.replace(hour=1))
    row = {
        "id": 22,
        "start": (NOW + timedelta(minutes=90)).isoformat(),
        "closed": False,
        "local": True,
    }
    events = list(due(pref, [row, dict(row, closed=True), dict(row, local=False)], NOW))
    assert [e[1] for e in events] == ["briefing", "reminder"]
    assert not list(due(pref, [row], NOW + timedelta(minutes=2)))
    pref["schedule"]["lead"] = 60
    pref["events"] = ["hour"]
    assert not list(due(pref, [row], NOW + timedelta(minutes=30)))
    pref["schedule"].update({"from": "09:00", "until": "17:00"})
    assert muted(pref, "incident", NOW)
