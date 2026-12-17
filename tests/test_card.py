"""Exercise the actual custom element without connecting to Home Assistant."""

from playwright.sync_api import sync_playwright

from tools.preview import render


def test_card(tmp_path):
    file = tmp_path / "index.html"
    file.write_text(render(), encoding="utf8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        p = browser.new_page()
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_default_timeout(3500)
        p.goto(file.as_uri())

        def click(a):
            p.locator(f'button[data-a="{a}"]').first.click()

        for width in [690, 380, 310]:
            p.set_viewport_size({"width": width, "height": 900})
            for tab in ["overview", "map", "work", "dams", "home"]:
                click("tab:" + tab)
                assert p.locator("ha-card").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        assert "310 L" in p.locator("main").inner_text()
        click("tab:map")
        click("scope")
        assert p.locator(".row").count() == 4
        p.locator('g[data-a="item:1003"] circle').last.click()
        click("zoom:1.8")
        click("phone:1003")
        p.locator('input[value="hour"]').check()
        click("save")
        assert p.evaluate("mock.following") == ["1003"]
        assert p.evaluate("mock.events") == ["hour"]
        click("phone")
        click("off")
        assert not p.evaluate("mock.following")
        click("tab:work")
        click("item:1002")
        click("locate:1002")
        assert p.locator(".map").count() == 1
        click("feeds")
        assert p.locator(".entry").count() == 6
        click("close")
        click("tab:dams")
        assert p.locator(".reservoir").count() == 6
        click("province")
        assert "DWS weekly" in p.locator("main").inner_text()
        p.evaluate("""() => {mock.feeds.unplanned=null;card.click("tab:overview")}""")
        assert p.locator(".warning").is_visible()
        p.evaluate(
            """() => {mock.city=false;mock.provinceName="Gauteng";mock.feeds={province:mock.feeds.province};card.paint()}"""
        )
        assert p.locator("nav button").count() == 3
        assert "Gauteng" in p.locator("main").inner_text()
        assert (
            p.evaluate(
                """() => { const editor=card.constructor.getConfigElement(); editor.setConfig(card.c); editor.hass=card.h;return editor.querySelector("ha-form").schema.length }"""
            )
            == 7
        )
        assert not errors
        browser.close()
