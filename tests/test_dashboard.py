"""Exercise layout controls, supply priority and the expanded map with the actual card."""

import pytest
from playwright.sync_api import sync_playwright

from tools.preview import render


@pytest.fixture
def page(tmp_path):
    file = tmp_path / "card.html"
    file.write_text(render(), encoding="utf8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        p = browser.new_page(viewport={"width": 380, "height": 820}, reduced_motion="reduce")
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_default_timeout(3200)
        p.goto(file.as_uri())
        yield p
        browser.close()
        assert not errors


def test_smart_overview(page):
    def before(a, b):
        return page.locator(a).first.bounding_box()["y"] < page.locator(b).first.bounding_box()["y"]

    assert before(".supply", ".hero")
    assert before(".item.overdue", ".hero")
    page.select_option("#supply", "clear")
    assert before(".hero", ".supply")
    page.select_option("#supply", "low")
    assert before(".household", ".hero")
    assert "0.3 bar" in page.locator(".household").inner_text()
    page.locator("#priority").uncheck()
    assert before(".hero", ".household")
    page.evaluate("card.setConfig({...card.c,compact:true})")
    assert "Possible interruption" in page.locator(".compact").inner_text()
    page.locator("[data-a=phone]").click()
    page.locator('input[value="household"]').check()
    page.evaluate(
        "() => {const save=card.h.callWS;card.h.callWS=m=>{window.saved=m;return save(m)}}"
    )
    page.locator("[data-a=save]").click()
    assert page.evaluate("saved.events") == ["household"]
    assert page.evaluate("saved.reserve") == dict(
        average="sensor.average", tank="sensor.tank", capacity=5000
    )


def test_visual_layout(page):
    page.locator("#priority").uncheck()
    page.locator("water-watch-za-editor summary").click()
    editor = page.locator("water-watch-za-editor")
    editor.get_by_role("button", name="Move Live map up").click()
    assert page.locator("nav button").first.inner_text() == "Live map"
    editor.get_by_label("Live map", exact=True).uncheck()
    assert page.locator('[data-a="tab:map"]').count() == 0
    editor.get_by_label("Dam levels", exact=True).uncheck()
    assert page.locator(".hero").count() == 0
    editor.get_by_role("button", name="Move Planned work up").click()
    assert "Planned work" in page.locator(".stats button").first.inner_text()
    editor.get_by_label("Local incidents", exact=True).uncheck()
    assert page.locator(".stats button").count() == 2
    editor.get_by_label("Overview", exact=True).uncheck()
    assert page.evaluate("card.tab") == "work"
    page.evaluate("mock.city=false;card.paint()")
    assert page.evaluate("card.tab") == "work"
    assert "Outages" in page.locator("nav").inner_text()
    assert page.evaluate("card.c.capacity") == 5000


def test_consumption_and_leak_watch(page):
    page.select_option("#supply", "leak")
    assert "Possible leak" in page.locator("main > :first-child").inner_text()
    assert "428.4 L" in page.locator(".leak-watch").inner_text()
    page.locator('nav [data-a="tab:home"]').click()
    assert "310 L" in page.locator(".usage-today").inner_text()
    for period, bars in [("week", 7), ("daily", 30), ("weekly", 8), ("monthly", 12)]:
        page.locator(f'[data-a="period:{period}"]').click()
        buttons = page.locator(".volume-chart button")
        assert buttons.count() == bars
        buttons.nth(2).click()
        assert "previous period" in page.locator(".usage-detail").inner_text()
        assert page.locator("ha-card").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    page.evaluate("mock.consumption=null;card.paint()")
    assert page.locator(".volume-chart").count() == 0
    assert "Track consumption" in page.locator("main").inner_text()


def test_water_level_and_forecasts(page):
    page.locator('nav [data-a="tab:dams"]').click()
    assert page.locator(".forecast-grid b").count() == 3
    for percent in (98, 20, 100, 0):
        page.locator("#level").fill(str(percent))
        offset = page.locator(".lake").evaluate(
            "e=>new DOMMatrix(getComputedStyle(e).transform).m42"
        )
        assert offset == pytest.approx((100 - percent) * 1.52, abs=0.001)
        assert page.locator(".wave").evaluate("e=>getComputedStyle(e).animationName") == "none"
    page.locator("[data-a=province]").click()
    assert page.locator(".regional .lake").is_visible()
    page.evaluate("mock.outlook.province={needed:20,points:[]};card.paint()")
    assert "20 more days" in page.locator(".outlook, .hero + .panel").first.inner_text()
    page.evaluate("mock.feeds.province=null;card.paint()")
    assert page.locator(".lake,.forecast-grid").count() == 0


def test_phone_schedule(page):
    page.locator("[data-a=phone]").click()
    page.locator(".schedule summary").click()
    page.locator('input[name="from"]').fill("22:00")
    page.locator("[data-a=save]").click()
    assert "different times" in page.locator(".error").inner_text()
    page.locator('input[name="until"]').fill("06:30")
    page.locator('input[name="briefing"]').fill("07:15")
    page.locator('input[name="lead"]').fill("90")
    page.locator('input[name="urgent"]').check()
    page.locator('input[value="leak"]').check()
    page.locator('input[value="recovery"]').check()
    page.locator("[data-a=save]").click()
    assert page.evaluate("mock.schedule") == {
        "from": "22:00",
        "until": "06:30",
        "briefing": "07:15",
        "lead": 90,
        "urgent": True,
    }
    assert set(page.evaluate("mock.events")) == {"leak", "recovery"}
    page.locator("[data-a=phone]").click()
    assert page.locator('input[name="lead"]').input_value() == "90"
    page.locator("[data-a=off]").click()
    assert page.evaluate("mock.schedule") == {}


def test_map_controls(page):
    page.locator('nav [data-a="tab:map"]').click()
    initial = page.evaluate("card.mapCenter")
    page.get_by_role("button", name="Near me", exact=True).click()
    assert initial != page.evaluate("card.mapCenter")
    page.get_by_role("button", name="Full screen", exact=True).click()
    dialog = page.locator(".map-full")
    assert dialog.is_visible()
    assert dialog.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    search = page.get_by_role("searchbox")
    search.fill("kenri")
    page.locator(".matches button").first.click()
    assert page.evaluate("card.placeName") == "KENRIDGE"
    assert page.locator(".suburb-pin").count() == 1
    assert page.locator(".row").count() == 1
    assert page.evaluate("card.mapCenter") == page.evaluate("card.suburbs.KENRIDGE")
    page.set_viewport_size({"width": 1250, "height": 860})
    page.locator('.row[data-a="item:1001"]').click()
    page.locator('[data-a="phone:1001"]').click()
    assert page.locator("dialog.popup").is_visible()
    page.keyboard.press("Escape")
    assert dialog.is_visible()
    page.get_by_role("button", name="Reset view").click()
    assert initial == page.evaluate("card.mapCenter")
    assert page.locator(".row").count() == 4
    search.fill("durbanville")
    search.press("Enter")
    assert page.evaluate("card.placeName") == "DURBANVILLE"
    page.keyboard.press("Escape")
    assert not dialog.is_visible()
    assert page.locator(".map").is_visible()
    page.evaluate("card.setConfig({...card.c,tab:'map',map_view:'nearby'})")
    assert not page.evaluate("card.wide")
    assert page.locator(".row").count() == 2
    page.evaluate("mock.city=false;card.paint()")
    page.get_by_role("button", name="Full screen", exact=True).click()
    assert page.locator(".stationlist button").count() == 6
    assert search.count() == 0
    page.get_by_role("button", name="Exit full screen").click()
    assert not dialog.is_visible()


def test_water_management(page):
    page.locator('nav [data-a="tab:home"]').click()
    for theme in ["light", "dark", "midnight"]:
        page.select_option("#theme", theme)
        for area in ["costs", "tanks", "history"]:
            page.locator(f'[data-a="water:{area}"]').click()
            assert page.locator("ha-card").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    page.locator('[data-a="water:tanks"]').click()
    assert page.locator(".tank-info").count() == 3
    assert "71.8%" in page.locator(".storage-total").inner_text()
    assert "Reserve looks sufficient" in page.locator(".readiness").inner_text()
    page.locator(".tank-info").first.click()
    assert page.locator(".tank-log svg").is_visible()
    page.select_option("#tanks", "low")
    assert "Refill" in page.locator(".readiness").inner_text()
    page.select_option("#tanks", "offline")
    assert "unavailable" in page.locator(".storage-total").inner_text()
    assert "sufficient" not in page.locator(".readiness").inner_text()
    page.locator('[data-a="feeds"]').click()
    assert "Unavailable" in page.locator(".sensor-checks").inner_text()
    page.locator("[data-a=close]").click()
    page.locator('[data-a="water:costs"]').click()
    assert "Projected total" in page.locator(".costs").first.inner_text()
    page.evaluate("mock.billing.complete=false;mock.billing.projected=null;card.paint()")
    assert "Partial cycle" in page.locator(".costs").first.inner_text()
    page.evaluate("mock.reserves=null;mock.plans=[];card.paint()")
    page.locator('[data-a="water:tanks"]').click()
    assert "9.3 days" in page.locator(".reserve").inner_text()


def test_event_export(page):
    page.locator('nav [data-a="tab:home"]').click()
    page.locator('[data-a="water:history"]').click()
    for days, count in [(7, 2), (90, 4), (30, 3)]:
        page.locator(f'[data-a="window:{days}"]').click()
        assert page.locator(".log-event").count() == count
    with page.expect_download() as download:
        page.locator('[data-a="csv"]').click()
    rows = download.value.path().read_text(encoding="utf8").splitlines()
    assert len(rows) == 4 and "1001" in rows[2] and "179" in rows[1]
    assert "Start UTC" in rows[0]


def test_watch_locations_outages_and_recovery(page):
    for mode, label in [
        ("low", "Possible outage"),
        ("degraded", "Degraded"),
        ("scheduled", "Scheduled"),
        ("unknown", "Unknown"),
        ("recovery", "Recovering"),
        ("normal", "Normal"),
    ]:
        page.select_option("#supply", mode)
        assert label in page.locator(".assessment").inner_text()
    page.locator('[data-a="watchmap"]').click()
    page.locator('.watch-map [data-a="place:office"]').click()
    assert "Planned valve maintenance" in page.locator(".bulletins").inner_text()
    page.locator('[data-a="log_start:office"]').click()
    assert page.locator('[data-a="log_end:office"]').is_visible()
    page.locator('[data-a="outages:timeline"]').click()
    assert "Interruption logged" in page.locator(".chronology").inner_text()
    page.locator('[data-a="log_end:office"]').click()
    assert "Supply restored" in page.locator(".chronology").inner_text()
    page.locator('[data-a="place:home"]').click()
    assert "Recently closed" in page.locator("main").inner_text()
    page.locator('[data-a="outages:timeline"]').click()
    assert "Private log" not in page.locator(".chronology").inner_text()
    page.locator('[data-a="outages:history"]').click()
    assert page.locator(".reliability").is_visible()
    page.locator("[data-a=phone]").click()
    page.locator('input[name="places"][value="office"]').check()
    page.locator("[data-a=save]").click()
    assert page.evaluate("mock.subscriptions") == ["office"]
    page.locator("[data-a=phone]").click()
    assert page.locator('input[name="places"][value="office"]').is_checked()
    assert not page.locator('input[name="places"][value="holiday"]').is_checked()


def test_map_offsets_and_missing_notice_sources(page):
    page.evaluate("mock.places[1].point=mock.places[0].point;card.paint()")
    page.locator('[data-a="watchmap"]').click()
    coords = page.locator(".watch-map g").evaluate_all(
        "nodes=>nodes.map(n=>n.getAttribute('transform'))"
    )
    assert len(set(coords)) == 2
    page.evaluate("mock.feeds.unplanned=null;mock.feeds.planned=null;card.click('tab:work')")
    assert "No open incidents" not in page.locator("main").inner_text()
    assert "City incident feed unavailable" in page.locator("main").inner_text()


def test_rain_garden(page):
    page.locator('nav [data-a="tab:garden"]').click()
    assert page.locator(".rg-chart button").count() == 7
    page.locator('.rg-plot [data-a="rainDay:1"]').click()
    assert "12 mm" in page.locator(".rg-sky").inner_text()
    assert "Possible overflow" in page.locator(".rg-store").inner_text()
    page.locator('[data-a="rainTank:0"]').click()
    assert "5 000 L" in page.locator(".rg-store").inner_text().replace(chr(160), " ")
    for width, theme in ((310, "light"), (370, "dark"), (690, "midnight")):
        page.set_viewport_size({"width": width, "height": 900})
        page.select_option("#theme", theme)
        for section in ("harvest", "zones", "savings"):
            page.locator(f'[data-a="garden:{section}"]').click()
            assert page.locator("ha-card").evaluate("e=>e.scrollWidth<=e.clientWidth+1"), (
                width,
                section,
            )
    page.locator('[data-a="saveMonth:0"]').click()
    assert page.locator(".rg-money button").count() == 12
    page.locator('[data-a="garden:zones"]').click()
    assert page.locator(".rg-zone").count() == 4
    assert page.locator('[data-status="delay"]').count() == 1
    page.locator('[data-a="watered:0"]').click()
    assert "Recently watered" in page.locator(".rg-zone").first.inner_text()
    page.locator("[data-a=phone]").click()
    group = page.get_by_role("group", name="Rain and garden alerts")
    group.get_by_label("Tank overflow forecast").check()
    page.locator("[data-a=save]").click()
    assert page.evaluate("mock.events") == ["overflow"]
    page.evaluate("mock.garden=null;card.paint()")
    assert page.locator("nav button").count() == 5
    assert page.evaluate("card.tab") == "overview"
