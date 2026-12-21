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
        p.select_option("#tanks", "card")
        assert "9.3 days" in p.locator(".reserve").inner_text()
        p.evaluate('card.h.states["sensor.average"].state="unavailable";card.paint()')
        assert "Check average" in p.locator(".reserve").inner_text()
        click("tab:overview")
        click("log")
        assert "2 incidents" in p.locator(".journal").inner_text()
        click("log")
        click("tab:map")
        click("layer:0")
        assert p.locator(".map .mapval").count() == 6
        click("pins:dams")
        assert p.locator(".damdot, .mapval").count() == 0
        assert p.locator(".row").count() == 4
        assert p.locator('.map .pin[data-a^="item:"]').count() == 4
        assert p.locator(".late-clock").count() == 1
        click("pins:incidents")
        assert p.locator(".late-label, .late-clock, .late-key").count() == 0
        assert p.locator(".item.overdue").count() == 1
        assert p.locator('.map .pin[data-a^="item:"]').count() == 2
        click("pins:planned")
        assert p.locator(".map .pin").count() == 0
        assert p.locator(".homepin").count() == 1
        click("pins:home")
        assert p.locator(".homepin").count() == 0
        assert "All layers hidden" in p.locator(".map-note").inner_text()
        click("pins:dams")
        click("pins:incidents")
        click("pins:planned")
        click("pins:home")
        assert p.locator(".damdot").count() == 6
        p.locator(".damdot").nth(2).click()
        assert "Voëlvlei" in p.locator(".rainfall").inner_text()
        box = p.locator(".map").bounding_box()
        old = p.evaluate("card.mapCenter")
        p.mouse.move(box["x"] + 80, box["y"] + 90)
        p.mouse.down()
        p.mouse.move(box["x"] + 108, box["y"] + 90, steps=5)
        p.mouse.up()
        assert old != p.evaluate("card.mapCenter")
        click("tab:map")
        click("scope")
        assert p.locator(".row").count() == 2
        click("scope")
        assert p.locator(".row").count() == 4
        p.locator('g[data-a="item:1003"] circle').last.click()
        click("zoom:1.8")
        click("phone:1003")
        click("test")
        assert "Demo only" in p.locator(".testresult").inner_text()
        assert not p.evaluate("mock.following")
        p.locator('input[value="hour"]').check()
        click("save")
        assert p.evaluate("mock.following") == ["1003"]
        assert p.evaluate("mock.events") == ["hour"]
        click("phone")
        click("off")
        assert not p.evaluate("mock.following")
        click("phone")
        group = p.get_by_role("group", name="Incidents in your areas")
        assert "KENRIDGE" in group.inner_text()
        assert not group.locator("input:checked").count()
        group.get_by_label("Local incident overdue").check()
        group.get_by_label("Local incident resolved or closed").check()
        click("save")
        assert p.evaluate("mock.events") == ["overdue", "incident_resolved"]
        click("phone")
        assert group.locator("input:checked").count() == 2
        click("off")
        click("tab:work")
        click("item:1002")
        click("locate:1002")
        assert p.locator(".map").count() == 1
        click("feeds")
        assert p.locator(".entry").count() == 7
        click("close")
        click("tab:dams")
        assert p.locator(".reservoir").count() == 6
        click("province")
        assert "DWS weekly" in p.locator("main").inner_text()
        p.evaluate("""() => {mock.feeds.unplanned=null;card.click("tab:overview")}""")
        assert p.locator(".warning").is_visible()
        p.evaluate("card.setConfig({...card.c,tab:'map',map_view:'city',hidden_layers:['dams']})")
        assert p.locator('[data-a="layer:1"]').get_attribute("aria-pressed") == "true"
        click("layer:0")
        assert p.locator(".damdot").count() == 0
        p.evaluate(
            "card.setConfig({...card.c,tab:'overview',hidden_layers:[],map_view:'combined'})"
        )
        p.evaluate(
            """() => {mock.city=false;mock.provinceName="Gauteng";mock.feeds={province:mock.feeds.province};card.paint()}"""
        )
        assert p.locator("nav button").count() == 5
        click("tab:work")
        assert "Log interruption" in p.locator("main").inner_text()
        click("tab:map")
        assert p.locator(".stationlist button").count() == 6
        click("station:0")
        assert p.locator(".weekly").count() == 1
        assert "Gauteng" in p.locator("main").inner_text()
        p.evaluate("card.setConfig({...card.c,compact:true})")
        assert p.locator(".compact").count() == 1
        click("expand")
        assert p.locator("nav").is_visible()
        assert not errors
        browser.close()


def test_card_theme(tmp_path):
    file = tmp_path / "theme.html"
    file.write_text(render(), encoding="utf8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        p = browser.new_page(reduced_motion="reduce")
        p.goto(file.as_uri())
        assert p.evaluate("card.constructor.getStubConfig().theme") == "ha"
        # Existing configurations omit the theme. Simulate the dashboard changing
        # its CSS variables without sending new sensor data or rebuilding the card.
        p.evaluate("""() => {
            window.editor = card.constructor.getConfigElement()
            editor.setConfig(card.c)
            editor.hass = card.h
            editor.addEventListener("config-changed", e => card.setConfig(e.detail.config))
            window.choose = theme => editor.form.dispatchEvent(new CustomEvent("value-changed", {
                detail: {value: {...editor.form.data, theme}}
            }))
            card.style.cssText = "--card-background-color:#fff;--primary-text-color:#212121"
        }""")
        assert p.evaluate("editor.form.data.theme") == "ha"
        assert p.evaluate("""editor.form.schema.find(s => s.name === "theme")
            .selector.select.options.map(o => o.value)""") == ["ha", "midnight"]
        card = p.locator("ha-card")
        assert card.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(255, 255, 255)"
        assert card.evaluate("e => getComputedStyle(e).color") == "rgb(33, 33, 33)"
        p.evaluate("card.style.cssText = '--ha-card-background:#202123;--primary-text-color:#eee'")
        assert card.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(32, 33, 35)"
        assert card.evaluate("e => getComputedStyle(e).color") == "rgb(238, 238, 238)"
        p.evaluate("choose('midnight')")
        assert p.evaluate("card.c.theme") == "midnight"
        assert p.evaluate("card.c.tank") == "sensor.tank"
        assert card.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(9, 25, 41)"
        assert card.evaluate("e => getComputedStyle(e).color") == "rgb(242, 249, 255)"
        p.evaluate("choose('ha')")
        assert card.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(32, 33, 35)"
        browser.close()


def test_incident_forecasts(tmp_path):
    file = tmp_path / "times.html"
    file.write_text(render(), encoding="utf8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        p = browser.new_page(viewport={"width": 340, "height": 850})
        p.set_default_timeout(3500)
        p.goto(file.as_uri())
        p.evaluate("""() => {
            const now = Date.now()
            Date.now=()=>now
            const [a,b]=mock.feeds.unplanned
            Object.assign(a,{end:ts(0)})
            Object.assign(b,{start:ts(-30),end:ts(-26.25)})
            Object.assign(mock.feeds.planned[0],{start:ts(-5),end:ts(-3)})
            card.click("tab:map")
        }""")
        first = p.locator(".row").first
        assert "Cape Town" in first.inner_text()
        assert "Overdue 1d 2h 15m" in first.inner_text()
        assert "Crew on Site" in first.inner_text()
        assert p.locator(".late-label").text_content() == "+1d 2h 15m"
        assert "1 overdue" in p.locator(".late-key").inner_text()
        assert p.locator(".late-clock").count() == 1
        assert p.locator(".item.blue").count() == 2
        assert p.locator(".mapval").count() == 6
        assert p.locator("ha-card").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        p.locator(".late-label rect").click()
        assert "Overdue by 1d 2h 15m" in p.locator(".detail").inner_text()
        p.evaluate("""() => {
            const [a,b]=mock.feeds.unplanned
            a.end=ts(-0.005)
            b.end=ts(1)
            card.click("layer:0")
        }""")
        assert "Overdue <1m" in p.locator(".late-time").inner_text()
        assert "Kenridge" in p.locator(".pin:has(.late-clock)").get_attribute("aria-label")
        p.evaluate("""() => {
            const [a,b]=mock.feeds.unplanned
            a.end=null
            b.end="invalid"
            card.paint()
        }""")
        assert p.locator(".overdue, .late-key, .late-clock, .late-label").count() == 0
        p.evaluate("""() => {
            const [a,b]=mock.feeds.unplanned
            Object.assign(a,{end:ts(-1),closed:true})
            Object.assign(b,{end:ts(-1),rings:[]})
            card.paint()
        }""")
        assert p.locator(".late-time").inner_text() == "Overdue 1h 0m"
        assert p.locator(".row").count() == 3
        assert p.locator(".late-clock, .late-key").count() == 0
        browser.close()
