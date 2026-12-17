"""Export the authored SVG at the three dashboard and HA brand resolutions."""

from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    for file, size in [("brand/icon.png", 256), ("brand/icon@2x.png", 512), ("www/icon.png", 128)]:
        page = browser.new_page(viewport={"width": size, "height": size})
        page.set_content(
            "<style>body{margin:0}svg{width:100%;height:100%}</style>"
            + Path("tools/icon.svg").read_text()
        )
        page.screenshot(
            path=Path("custom_components/ha_water_watch_za") / file, omit_background=True
        )
        page.close()
    browser.close()
