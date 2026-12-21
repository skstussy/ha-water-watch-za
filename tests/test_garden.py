"""Weather normalization, storage routing, watering decisions and marginal costs."""

from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest

from custom_components.ha_water_watch_za.analytics import SAST
from custom_components.ha_water_watch_za.garden import Garden, forecast_days, mm, project, savings
from custom_components.ha_water_watch_za.planning import Reserves

NOW = datetime(2026, 3, 1, 12, tzinfo=SAST)
DAY = "2026-03-01"


def sensor(value, unit):
    return SimpleNamespace(
        state=str(value), attributes={"unit_of_measurement": unit}, last_reported=NOW
    )


def test_forecasts_sast():
    records = [
        dict(datetime="2026-02-28T22:00:00Z", precipitation=1),
        dict(datetime="2026-03-02", precipitation_probability=80),
        {},
        None,
        dict(datetime="2026-03-08", precipitation=10),
    ]
    assert forecast_days(records, "in", NOW.date()) == {DAY: 25.4, "2026-03-02": None}
    assert mm(0, "mm") == 0
    assert mm(1, "cm") is None
    assert all(mm(n, "mm") is None for n in (-1, "unknown", float("nan"), None))


def test_overflow_stays_local_and_missing_days_stop_projections():
    tanks = [
        dict(entity=t, name=t, capacity=1000, litres=n)
        for t, n in [("one", 990), ("two", 100), ("other", 500)]
    ]
    roofs = [
        dict(area=area, efficiency=80, flush=10, tank=t)
        for area, t in [(100, "one"), (10, "two"), (10, "two")]
    ]
    days = [dict(mm=n) for n in [2, 0, None, 5]]
    result = project(roofs, tanks, days, 100, 0.5, 1)
    assert len(result) == 2
    assert days[0] == dict(mm=2, captured=22, level=1062, overflow=70)
    assert days[1]["level"] == 962
    assert days[3]["overflow"] is None
    assert result[1]["series"][0]["captured"] == 12


def garden_setup(store):
    cfg = dict(
        roofs=[dict(name="Main", area=200, efficiency=85, flush=0, tank="sensor.tank")],
        zones=[
            dict(
                key="z",
                name="Trees",
                kind="Trees",
                interval=2,
                weekdays=list("0123456"),
                target=35,
                soil="sensor.soil",
                watering="switch.line",
                need=5,
            )
        ],
        weather="weather.home",
        gauge="sensor.gauge",
        draw=100,
    )
    options = dict(garden=cfg, tanks=[dict(entity="sensor.tank", name="JoJo", capacity=1000)])
    obj = Garden(options, store)
    obj.forecast = {DAY: 6, "2026-03-02": 0}
    states = {
        "sensor.gauge": sensor(2, "mm"),
        "sensor.tank": sensor(50, "%"),
        "sensor.soil": sensor(12, "%"),
        "switch.line": sensor("off", ""),
    }
    reserves = Reserves(options, {})
    reserves.sample(states, NOW)
    return obj, states, reserves


def test_gauge_and_once_per_date_alerts_survive_reload():
    store = {}
    g, states, reserves = garden_setup(store)
    events = g.sample(states, NOW, reserves, None)
    assert events == [
        ("overflow", dict(date=DAY, litres=180)),
        ("rain_delay", dict(zones=["Trees"])),
    ]
    assert g.data["days"][0]["level"] == 950
    assert g.values["overflow"] is None
    assert g.values["headroom"] == 500
    assert g.values["rain_delay"]
    assert g.data["savings"] is None
    assert store["predictions"]["2026-03-02"] == 0
    g, states, reserves = garden_setup(store)
    assert not g.sample(states, NOW, reserves, None)
    assert g.values["rain_delay"]
    g.forecast[DAY] = 3
    assert g.sample(states, NOW, reserves, None) == [("watering", dict(zones=["Trees"]))]
    assert g.data["zones"][0]["suggested"] == 2
    g.forecast.clear()
    g.sample(states, NOW, reserves, None)
    assert g.values["watering"] is None


@pytest.mark.parametrize(
    ("entity", "value", "unit", "expected"),
    [
        ("sensor.soil", 40, "%", "skip"),
        ("sensor.soil", 101, "%", "unknown"),
        ("sensor.gauge", 6, "mm", "skip"),
        ("switch.line", "on", "", "active"),
        ("sensor.gauge", "unknown", "mm", "unknown"),
        ("switch.line", "unavailable", "", "unknown"),
    ],
)
def test_zone_guardrails(entity, value, unit, expected):
    g, states, reserves = garden_setup({})
    states[entity] = sensor(value, unit)
    g.sample(states, NOW, reserves, None)
    assert g.data["zones"][0]["action"] == expected
    if expected == "active":
        states["switch.line"] = sensor("off", "")
        g.sample(states, NOW, reserves, None)
        assert g.data["zones"][0]["reason"] == "Recently watered"


def test_advisory_only_without_devices():
    g, _, _ = garden_setup({})
    zone = g.cfg["zones"][0]
    for k in ("soil", "watering"):
        zone.pop(k)
    cfg = dict(zones=[zone], roofs=[])
    g = Garden({"garden": cfg}, {})
    assert not g.sample({}, NOW.replace(hour=6), None, None)
    assert g.values["watering"]
    zone["weekdays"] = ["1"]
    g.sample({}, NOW, None, None)
    assert not g.values["watering"]
    assert g.data["zones"][0]["reason"] == "Outside watering days"


def meter(days):
    return SimpleNamespace(days=days, current=days.get(DAY), store={"partial": []})


def test_price_increment_across_month_and_short_billing_cycle():
    options = dict(
        billing_day=31,
        tiers=[dict(start=0, rate=0), dict(start=1, rate=20)],
        sewer_rate=50,
        fixed_charge=200,
    )
    r = meter({"2026-02-28": 500, DAY: 100})
    m = meter({"2026-02-28": 600, DAY: 300})
    result = savings(m, r, options, {}, NOW.date())
    assert result["months"][-2]["saved"] == 2
    assert result["months"][-1]["saved"] == 8
    assert result["yearSaved"] == 10
    assert result["independence"] == 25
    assert result["annual"] is None
    r.store["partial"].append("2026-02-28")
    assert savings(m, r, options, {}, NOW.date())["yearSaved"] is None
    assert savings(None, r, options, {}, NOW.date())["independence"] is None


def test_annualisation_requires_priced_coverage():
    days = {(NOW.date() - timedelta(days=i)).isoformat(): 1000 for i in range(60)}
    m = meter(days)
    options = dict(tiers=[dict(start=0, rate=10)])
    result = savings(m, m, options, dict(investment=7300), date(2026, 3, 1))
    assert result["annual"] == 3650
    assert result["payback"] == 2
    assert result["yearSaved"] == 600
    assert result["yearLitres"] == 60000
    m.current = None
    result = savings(m, m, options, {}, NOW.date())
    assert result["independence"] is None
    assert result["yearSaved"] == 590
    assert result["months"][-1]["litres"] is None
