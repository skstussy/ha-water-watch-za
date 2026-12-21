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
    assert page.evaluate("card.tab") == "dams"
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
