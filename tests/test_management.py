"""Storage, billing and household availability boundaries."""

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from custom_components.ha_water_watch_za.analytics import SAST
from custom_components.ha_water_watch_za.planning import Reserves, bill, cost, prepare, sensor_check
from custom_components.ha_water_watch_za.reliability import Reliability

NOW = datetime(2026, 3, 2, 12, tzinfo=SAST)
TARIFF = dict(
    billing_day=31,
    tiers=[dict(start=0, rate=0), dict(start=6, rate=10), dict(start=10, rate=20.5)],
    fixed_charge=50.5,
    sewer_rate=5,
    budget=600,
)
TANKS = dict(
    tanks=[
        dict(name="Main", entity="sensor.main", capacity=5000),
        dict(name="Garden", entity="sensor.garden", capacity=1000, included=False),
    ],
    typical_use=400,
    emergency=500,
)


def level(v, now=NOW, unit="%"):
    return SimpleNamespace(
        state=str(v), last_reported=now, attributes={"unit_of_measurement": unit}
    )


def test_progressive_blocks_and_cycle():
    assert cost(6000, TARIFF)["water"] == 0
    assert cost(12000, TARIFF) == dict(water=81, sanitation=60, fixed=50.5, total=191.5)
    days = {(NOW.date() - timedelta(days=i)).isoformat(): 400 for i in range(32)}
    meter = SimpleNamespace(days=days, store={"partial": []}, current=400, target=500)
    b = bill(meter, TARIFF, NOW.date())
    assert b["start"] == "2026-02-28" and b["end"] == "2026-03-30"
    assert b["litres"] == 1200 and b["total"] == 56.5
    assert b["projected"] == cost(31 * 400, TARIFF)["total"]
    assert b["savings"] == pytest.approx(cost(31 * 500, TARIFF)["total"] - b["projected"])
    meter.store["partial"].append("2026-03-01")
    partial = bill(meter, TARIFF, NOW.date())
    assert not partial["complete"] and partial["projected"] is None
    assert bill(meter, TARIFF, NOW.date().replace(month=1, day=1))["start"] == "2025-12-31"


def test_tank_percentages_exclusions_and_history():
    store = {}
    r = Reserves(TANKS, store)

    def read(v, minutes):
        now = NOW + timedelta(minutes=minutes)
        return r.sample({"sensor.main": level(v, now), "sensor.garden": level(50, now)}, now)

    assert read(80, 0) == []
    result = r.summary(None, NOW)
    assert result["percent"] == 75 and result["litres"] == 4500
    assert result["available"] == 4000 and result["days"] == 8.8
    assert read(25, 5)[0][0] == "tank_low" and not read(22, 6)
    assert read(10, 7)[0][0] == "tank_critical" and not read(9, 8)
    assert not read(10, 9) and not read(11, 10)
    read(40, 12)
    assert r.rows[0]["fills"] == [[int(NOW.timestamp()) + 720, 1550]]
    assert not read("unavailable", 60)
    assert r.summary(None, NOW)["available"] is None
    assert not read(70, 65) and len(r.rows[0]["fills"]) == 1
    assert len(r.rows[0]["history"]) == 2
    restored = Reserves(TANKS, store)
    restored.sample({"sensor.main": level(70)}, NOW + timedelta(hours=2))
    result = restored.summary(None, NOW)
    assert result["litres"] is None and result["available"] == 3500
    assert not restored.sample({}, NOW + timedelta(days=32))
    assert not restored.rows[0]["history"] and not restored.rows[0]["fills"]


def test_estimate_uses_consumption_and_remaining_duration():
    r = Reserves(TANKS, {})
    r.sample({"sensor.main": level(12)}, NOW)
    meter = SimpleNamespace(
        days={(NOW.date() - timedelta(days=i)).isoformat(): 480 for i in range(1, 8)},
        store={"partial": []},
    )
    result = r.summary(meter, NOW)
    assert result["measured"] and result["rate"] == 480
    row = dict(
        area="Test",
        id=2,
        start=(NOW - timedelta(hours=2)).isoformat(),
        end=(NOW + timedelta(hours=12)).isoformat(),
    )
    assert prepare(result, row, NOW)["shortfall"] == 140
    assert prepare(result, row, NOW + timedelta(hours=8))["shortfall"] == 0
    assert prepare(result, row, NOW + timedelta(hours=12)) is None
    assert prepare(result, dict(row, end=None), NOW) is None
    assert prepare(dict(result, rate=0), row, NOW)["shortfall"] is None
    assert prepare(dict(result, available=None), row, NOW)["shortfall"] is None
    assert prepare(dict(result, emergency=5100), row, NOW)["overCapacity"]


@pytest.mark.parametrize(
    "state,problem",
    [
        (level(101), "Out of range"),
        (level("nan"), "Out of range"),
        (level(50, unit="L"), "Expected %"),
        (None, "Unavailable"),
        (level(80, NOW - timedelta(hours=25)), "Stale reading"),
    ],
)
def test_health(state, problem):
    assert sensor_check(state, "tank", NOW) == problem


def test_history_excludes_downtime_and_clips_windows():
    store = {}
    log = Reliability({}, store)
    for i in [0, 1, 2, 3, 4, 5, 6, 18, 19, 20]:
        now = NOW + timedelta(minutes=i)
        low = i in (3, 4)
        m = SimpleNamespace(
            alerted=low,
            status="Low pressure" if low else "Pressure normal",
            since=NOW + timedelta(minutes=2),
        )
        if i == 6:
            m.status = "Reading unavailable"
        log.sample(now, m, None, [dict(id=5, local=True, closed=False, start=NOW.isoformat())])
    stats = log.summary(now)["windows"]["7"]
    assert stats["observed"] == 420 and stats["low"] == 180
    assert stats["count"] == 1 and stats["longest"] == 180 and stats["reliability"] == 57.14
    assert log.events[0]["notice"] == "5" and log.events[0]["state"] == "Recovered"
    stats = log.summary(NOW + timedelta(days=7, minutes=4))["windows"]
    assert stats["7"]["low"] == 60 and stats["30"]["low"] == 180
    restored = Reliability({}, store)
    restored.sample(now + timedelta(days=1), m, None, [])
    assert restored.summary(now + timedelta(days=1))["windows"]["7"]["observed"] == 420
    restored.sample(now + timedelta(days=91), m, None, [])
    assert not restored.events


def test_history_separates_leak_and_pressure():
    log = Reliability({}, {})
    watch = SimpleNamespace(alarm=True, rate=3, start=NOW, status="Continuous flow", litres=180)
    log.sample(NOW + timedelta(hours=1), None, watch, [])
    watch.alarm = False
    log.sample(NOW + timedelta(minutes=61), None, watch, [])
    summary = log.summary(NOW + timedelta(minutes=62))
    assert summary["windows"]["7"]["reliability"] is None
    assert summary["events"][0]["litres"] == 180 and summary["events"][0]["state"] == "Flow ended"
