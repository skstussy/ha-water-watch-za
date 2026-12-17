"""Self-contained offline card preview with fictional readings and no HA connection."""

import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from custom_components.ha_water_watch_za.const import TRIGGERS  # noqa: E402
from custom_components.ha_water_watch_za.water import RESERVOIRS  # noqa: E402

WEB = ROOT / "custom_components/ha_water_watch_za/www"


def render():
    js = (WEB / "water-watch.js").read_text(encoding="utf8")
    css = (WEB / "water.css").read_text(encoding="utf8")
    for asset, mime in (
        ("icon.png", "png"),
        ("cape.webp", "webp"),
        ("za.webp", "webp"),
        ("scene.svg", "svg+xml"),
    ):
        uri = (
            "data:image/"
            + mime
            + ";base64,"
            + base64.b64encode((WEB / asset).read_bytes()).decode()
        )
        js = js.replace("${root}" + asset, uri)
        css = css.replace(asset, uri)
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Water Watch ZA · Offline preview</title>
<style>body{background:#06101b;color:#9fb7cf;margin:0 auto;max-width:690px;font:13px system-ui}water-watch-za{display:block}aside{text-align:center;padding:14px}</style>
<water-watch-za></water-watch-za><aside>Offline preview · Sample data only · No messages are sent</aside>
<script>"""
        + js.replace(
            '<link rel="stylesheet" href="${root}water.css?v=0.2.1">', "<style>" + css + "</style>"
        )
        + """
</script><script>
const card=document.querySelector("water-watch-za");
const ts=h=>new Date(Date.now()+h*3600000).toISOString(), day=ts(0).slice(0,10);
const incident=(id,planned,area,title,x,y,local)=>({id,planned,area,title,local,suburbs:[area],detail:"A sample notice to demonstrate the dashboard. Nearby streets may experience low water pressure.",start:ts(planned?18:-2),end:ts(planned?24:id===1001?-1.25:3),status:planned?"Scheduled":"Crew on Site",rings:[[[x,y],[x+.02,y+.008],[x+.015,y+.02],[x-.015,y+.015],[x,y]]]});
const storage={date:day,percent:78.4,lastYear:74.2,lastWeek:79.7,dams:["Theewaterskloof","Voëlvlei","Berg River","Wemmershoek","Steenbras Lower","Steenbras Upper"].map((name,i)=>({name,date:day,percent:[75.2,84,91.4,72.6,88.9,60.2][i],lastYearPercent:70+i}))};
const feeds={unplanned:[incident(1001,false,"Kenridge","Water supply interruption",18.64,-33.87,true),incident(1003,false,"Cape Town","Water main repair",18.42,-33.93,false)],planned:[incident(1002,true,"Durbanville","Planned valve replacement",18.68,-33.83,true),incident(1004,true,"Claremont","Maintenance",18.47,-33.99,false)],storage,province:{...storage,percent:71.3},history:Array.from({length:160},(_,i)=>[ts(24*(i-159)).slice(0,10),62+Math.sin(i/15)*5+i/7+Math.cos(i/2)*1.2]),restriction:{level:"Level 1",date:day}};
const sites="""
        + json.dumps(RESERVOIRS, ensure_ascii=False)
        + """;
feeds.rain={days:Array.from({length:7},(_,i)=>ts(i*24).slice(0,10)),mm:Object.fromEntries(Object.keys(sites).map((k,i)=>[k,[0,2+i,1,7.2,11.3+i,5.4,1.2]]))};
feeds.province={...feeds.province,dams:storage.dams.map(d=>({...d,point:sites[d.name],station:"Sample",lastWeek:d.percent-1.2}))};
const mock={sites,region:"CPT",outages:{count:1,minutes:117,items:[{id:1001,area:"Kenridge",title:"Supply interruption",active:true,first:Date.now()/1000-7200,last:Date.now()/1000}]},usage:{"service-alerts.cct-datascience.xyz":116,"www.waterdashboard.co.za":4,"www.dws.gov.za":1},city:true,provinceName:"Western Cape",suburbs:["KENRIDGE","DURBANVILLE"],radius:3,home:[18.61,-33.88],threshold:50,feeds,health:Object.fromEntries(Object.keys(feeds).map(k=>[k,{ok:true,minutes:({planned:60,unplanned:3.5,storage:360,restriction:720})[k]||1440,last:ts(0)}])),phones:{demo:"Demo phone"},events:[],following:[],labels:"""
        + json.dumps(TRIGGERS)
        + """};
window.mock=mock;
window.card=card;
card.setConfig({type:"custom:water-watch-za",capacity:5000,average:"sensor.average",tank:"sensor.tank",leak:"binary_sensor.leak",pressure:"sensor.pressure",usage:"sensor.usage",flow:"sensor.flow"});
card.hass={states:{overview:{attributes:{water_watch_za:true}},...Object.fromEntries([["sensor.average","420","L"],["sensor.tank","78","%"],["sensor.usage","310","L"],["sensor.pressure","2.6","bar"],["sensor.flow","1.7","L/min"],["binary_sensor.leak","off",""]].map(([id,state,u])=>[id,{state,attributes:{unit_of_measurement:u}}]))},callWS:async m=>{if(m.action==="test")return {demo:true};if(m.action==="save")Object.assign(mock,{phone:m.phone,events:m.events,following:m.following.map(String)});if(m.action==="off")Object.assign(mock,{phone:null,events:[],following:[]});return mock}};
</script></html>"""
    )


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright

    pagefile = ROOT / "dist/water-watch-za.html"
    pagefile.parent.mkdir(exist_ok=True)
    pagefile.write_text(render(), encoding="utf8")
    (ROOT / "docs").mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 690, "height": 950}, reduced_motion="reduce")
        page.on("pageerror", lambda e: print(str(e)))
        page.goto(pagefile.as_uri())
        page.set_default_timeout(3000)
        for name in ("dashboard", "map", "dams", "home", "mobile", "compact"):
            if name == "compact":
                page.evaluate("card.setConfig({...card.c,compact:true})")
                page.locator("ha-card").screenshot(path=ROOT / "docs/compact.png")
                continue
            if name == "mobile":
                page.set_viewport_size({"width": 380, "height": 940})
            tab = "overview" if name in ("dashboard", "mobile") else name
            page.locator(f'nav [data-a="tab:{tab}"]').click()
            if tab == "map":
                page.locator('[data-a="layer:0"]').click()
            page.locator("ha-card").screenshot(path=ROOT / f"docs/{name}.png")
        browser.close()
