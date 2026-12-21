"""Behaviour of the monitor without a running Home Assistant instance."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from custom_components.ha_water_watch_za.household import SupplyMonitor, local_context, reserve_text

now = datetime(2026, 12, 21, 10, tzinfo=UTC)


def sensor(value, unit="bar", at=now):
    return SimpleNamespace(
        state=str(value), last_reported=at, attributes={"unit_of_measurement": unit}
    )


def test_debounce_and_rearm():
    monitor = SupplyMonitor({"low_bar": 0.8, "low_minutes": 3})
    quiet = sensor(0, "L/min")
    assert monitor.sample(sensor(300, "kPa"), quiet, now) is None
    assert monitor.status == "Pressure normal"
    assert monitor.sample(sensor(0.3), quiet, now) is None
    assert monitor.sample(sensor(1.8), quiet, now + timedelta(minutes=2)) is None
    assert monitor.sample(sensor(0.3), quiet, now + timedelta(minutes=3)) is None
    assert monitor.sample(sensor(0.3), quiet, now + timedelta(minutes=5)) is None
    event = monitor.sample(sensor(0.3), sensor(1, "m³/h"), now + timedelta(minutes=6))
    assert event == dict(bar=0.3, previous=1.8, status="Low pressure", flowing=True)
    assert monitor.sample(sensor(0.85), quiet, now + timedelta(minutes=7)) is None
    assert monitor.sample(sensor(0.4), quiet, now + timedelta(minutes=10)) is None
    assert monitor.sample(sensor(1), quiet, now + timedelta(minutes=11)) is None
    assert monitor.sample(sensor(0.1), None, now + timedelta(minutes=12)) is None
    event = monitor.sample(sensor(0.1), None, now + timedelta(minutes=15))
    assert event["status"] == "Possible interruption"
    assert event["flowing"] is None


@pytest.mark.parametrize(
    "bad",
    [
        None,
        sensor(-1),
        sensor("unknown"),
        sensor("NaN"),
        sensor("inf"),
        sensor(0, "V"),
        sensor(0, at=now - timedelta(minutes=31)),
    ],
)
def test_unreliable_reading_cancels_pending(bad):
    monitor = SupplyMonitor({})
    monitor.sample(sensor(0), None, now)
    assert monitor.sample(bad, None, now + timedelta(minutes=2)) is None
    assert monitor.status == "Reading unavailable"
    assert monitor.sample(sensor(0), None, now + timedelta(minutes=3)) is None
    assert monitor.status == "Checking low pressure"


def test_incident_and_tank_context():
    row = dict(start=now.isoformat(), local=True, closed=False, area="Kenridge")
    assert "Kenridge" in local_context([row], now)
    assert "Kenridge" not in local_context([dict(row, closed=True), dict(row, local=False)], now)
    assert "Kenridge" not in local_context([row], now - timedelta(minutes=1))
    assert "unavailable" in local_context(None, now)
    config = dict(tank="tank", average="use", capacity=5000, typical=600)
    states = {"tank": sensor(78, "%"), "use": sensor(0.42, "m³/day")}
    assert "9.3 days" in reserve_text(states, config)
    states["use"] = sensor("unavailable")
    assert reserve_text(states, config) == "Tank 78%"
    states["tank"] = sensor(150, "%")
    assert reserve_text(states, config) == ""
