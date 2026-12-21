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
