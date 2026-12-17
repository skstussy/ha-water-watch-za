"""Render original vector artwork for Home Assistant, the dashboard and README."""

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components/ha_water_watch_za"
ICON = (ROOT / "tools/icon.svg").read_text(encoding="utf8")
SYMBOL = ICON.split(">", 1)[1].rsplit("</svg>", 1)[0]
WORDMARK = (
    (ROOT / "tools/wordmark.svg").read_text(encoding="utf8").replace('<g id="symbol"></g>', SYMBOL)
)
DARK = (
    WORDMARK.replace("#0b243e", "#f3faff")
    .replace("#007961", "#54e7c2")
    .replace('fill="#fff" fill-rule', 'fill="#092438" fill-rule')
)


def export():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        for name, source, width in (
            ("brand/icon", ICON, 128),
            ("brand/logo", WORDMARK, 822),
            ("brand/dark_logo", DARK, 822),
            ("www/icon", ICON, 128),
        ):
            sizes = [(1, "")] if name.startswith("www") else [(2, ""), (4, "@2x")]
            page.set_content(
                "<style>body{margin:0}svg{display:block;width:100%;height:100vh}</style>" + source
            )
            for scale, suffix in sizes:
                page.set_viewport_size({"width": width * scale, "height": 128 * scale})
                page.screenshot(path=COMPONENT / f"{name}{suffix}.png", omit_background=True)
        page.set_viewport_size({"width": 840, "height": 386})
        page.set_content(
            """<style>body{margin:0}section{display:flex;height:193px;align-items:center;justify-content:center;gap:26px}section+section{background:#091929}i{width:1px;height:64px;background:#94a4bb55}</style>"""
            + "".join(
                "<section>"
                + logo.replace('width="822" height="128"', 'width="536" height="84"')
                + "<i></i>"
                + "".join(
                    ICON.replace('width="128" height="128"', f'width="{s}" height="{s}"')
                    for s in (64, 40, 24)
                )
                + "</section>"
                for logo in (WORDMARK, DARK)
            )
        )
        (ROOT / "dist").mkdir(exist_ok=True)
        page.screenshot(path=ROOT / "dist/brand-preview.png")
        browser.close()


if __name__ == "__main__":
    export()
