"""Synthetic municipal formats, area isolation and supply recovery."""

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from custom_components.ha_water_watch_za.analytics import SAST
from custom_components.ha_water_watch_za.household import SupplyMonitor, assess
from custom_components.ha_water_watch_za.model import alerts
from custom_components.ha_water_watch_za.municipal import (
    bay,
    durban_article,
    durban_links,
    parse_posts,
    place_changes,
    places_view,
    schedule,
    wordpress,
)
from custom_components.ha_water_watch_za.reliability import Reliability

NOW = datetime(2026, 12, 2, 11, tzinfo=SAST)
PLACE = dict(city="TSH", key="site", name="Office", areas=["Newlands"])
POST = dict(
    id=123,
    link="https://www.tshwane.gov.za/?p=123",
    date="2026-12-01T11:00:00",
    title=dict(rendered="Planned water maintenance"),
    content=dict(rendered="<p>Newlands: Thursday, 3 December 2026, from 08:00 until 16:00.</p>"),
)


def test_area_specific_schedule_and_no_duplicate_push():
    data = parse_posts(
        "TSH",
        wordpress("TSH", [POST, POST]),
        [PLACE, dict(PLACE, key="road", areas=["Newland"])],
        NOW,
    )
    assert len(data["rows"]) == 1
    row = data["rows"][0]
    assert row["start"] == "2026-12-03T08:00:00+02:00"
    assert row["end"] == "2026-12-03T16:00:00+02:00"
    source = {"TSH": dict(data, rows=[])}
    rt = SimpleNamespace(options=dict(places=[PLACE]), get=source.get, place_samples={})
    assert not place_changes(rt, "TSH", NOW)
    source["TSH"] = data
    assert place_changes(rt, "TSH", NOW)[0][1]["name"] == "Office"
    assert not place_changes(rt, "TSH", NOW)
    assert not places_view(rt, NOW + timedelta(days=2))[0]["rows"]
    old = parse_posts("TSH", wordpress("TSH", [POST]), [PLACE], NOW + timedelta(days=30))
    assert not old["rows"]


@pytest.mark.parametrize(
    "when",
    [
        "3 December 2026 22h00 to 06h00",
        "3 December 2026 08:00 to 12:00 and 14:00 to 18:00",
        "3 December 2026 at 08:00",
        "tomorrow from 08:00 to 10:00",
        "4 December 2026 08:00 to 09:00 on 5 December 2026",
        "31 February 2027 from 12:00 to 16:00",
    ],
)
def test_ambiguous_dates_do_not_create_events(when):
    assert schedule(when, NOW) == (None, None)


def test_formats_and_cancellations():
    url = "https://www.durban.gov.za/press-statement/maintenance"
    links = durban_links(
        f'<a href="{url}">Planned water interruption</a><a href="https://other.example/press-statement/test">Water supply</a>'
    )
    assert list(links) == [url]
    article = durban_article(
        url,
        links[url],
        'Date: 12/01/2026 <div class="article-content">Newlands 3 December 2026 08h00 to 14h00. Work postponed.</div>',
    )
    row = parse_posts("ETH", [article], [dict(PLACE, city="ETH")], NOW)["rows"][0]
    assert not row["planned"] and row["status"] == "Schedule change"
    items = list(
        bay(
            "<b>Published:</b> 1 Dec 2026 <span>CURRENT</span><p>PLANNED WATER SUPPLY SHUTDOWN<br>Newlands 3 December 2026 08h00 to 14h00</p><b>Published:</b> 1 Dec 2026, <span>OLD</span><p>Water supply</p>"
        )
    )
    assert len(items) == 1
    assert parse_posts("NMB", items, [dict(PLACE, city="NMB")], NOW)["rows"][0]["planned"]
    assert not list(wordpress("JHB", [POST]))
    assert not list(wordpress("TSH", [dict(POST, link="http://www.tshwane.gov.za/x")]))
    with pytest.raises(ValueError):
        durban_links("Unexpected format")


def test_cape_radius_does_not_reassign_home():
    row = {
        "service_area": "Water & Sanitation",
        "Id": 1,
        "area": "Test",
        "geospatial_footprint": "POLYGON ((18.6 -33.9,18.7 -33.9,18.7 -33.8,18.6 -33.9))",
    }
    places = [
        dict(PLACE, city="CPT", radius=2, point=[18.6, -33.9]),
        dict(PLACE, city="CPT", key="far", point=[18, -34], radius=1),
    ]
    result = alerts([row], False, {"places": places}, (18, -34))[0]
    assert not result["local"] and result["places"] == ["site"]


def test_pressure_recovery_needs_an_uninterrupted_interval():
    monitor = SupplyMonitor({"low_minutes": 1, "recovery_minutes": 3})
    timeline = Reliability({}, {})
    notice = dict(
        local=True,
        closed=False,
        id=88,
        area="Kenridge",
        start=NOW.isoformat(),
        end=(NOW + timedelta(hours=2)).isoformat(),
    )

    def check(i, value):
        now = NOW + timedelta(minutes=i)
        state = SimpleNamespace(
            state=str(value), last_reported=now, attributes={"unit_of_measurement": "bar"}
        )
        monitor.sample(state, None, now)
        timeline.sample(now, monitor, None, [notice])
        return assess(monitor, [notice], [], now)

    assert check(0, 0.1)["label"] == "Degraded"
    assert check(1, 0.1)["label"] == "Possible outage"
    assert check(2, 1)["label"] == "Recovering"
    assert "fell again" in " ".join(check(3, 0.2)["evidence"])
    for i in [4, 5, 6]:
        assert check(i, 1)["label"] == "Recovering"
    assert check(7, 1)["label"] == "Normal"
    assert timeline.events[0]["estimatedEnd"] == notice["end"]
    assert timeline.events[0]["observedRecovery"] == int((NOW + timedelta(minutes=7)).timestamp())
    assert assess(None, [], [], NOW)["label"] == "Unknown"
    assert assess(monitor, [], [notice], NOW)["label"] == "Scheduled"


def test_separate_postponement_suppresses_old_schedule():
    notices = list(wordpress("TSH", [POST]))
    notices.append(
        (
            "changed",
            NOW,
            "Planned water work postponed",
            "Newlands schedule changed",
            "https://www.tshwane.gov.za/?p=124",
        )
    )
    result = parse_posts("TSH", notices, [PLACE], NOW)
    assert len(result["rows"]) == 2
    assert not any(r["planned"] for r in result["rows"])
    assert not any(r["start"] for r in result["rows"])
