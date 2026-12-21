"""Self-contained offline card preview with fictional readings and no HA connection."""

import base64
import json
import sys
from datetime import datetime, timedelta
from math import cos, sin
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from custom_components.ha_water_watch_za.analytics import SAST, consumption  # noqa: E402
from custom_components.ha_water_watch_za.const import ALERTS  # noqa: E402
from custom_components.ha_water_watch_za.garden import Garden  # noqa: E402
from custom_components.ha_water_watch_za.outlook import outlook  # noqa: E402
from custom_components.ha_water_watch_za.planning import Reserves, bill, diagnostics  # noqa: E402
from custom_components.ha_water_watch_za.reliability import Reliability  # noqa: E402
from custom_components.ha_water_watch_za.water import RESERVOIRS  # noqa: E402

WEB = ROOT / "custom_components/ha_water_watch_za/www"


def sample_household(days, today):
    now = datetime.combine(today, datetime.min.time(), tzinfo=SAST) + timedelta(hours=12)
    stamp = int(now.timestamp())
    meter = SimpleNamespace(days=days, current=310, target=450, store={"partial": []})
    settings = dict(
        billing_day=1,
        tiers=[dict(start=0, rate=12), dict(start=6, rate=24.5), dict(start=10, rate=36)],
        sewer_rate=8,
        fixed_charge=85,
        budget=500,
        emergency=500,
        tanks=[
            dict(entity=f"sensor.tank_{i}", capacity=capacity, name=name, included=i != 2)
            for i, (name, capacity) in enumerate(
                [("Main JoJo", 5000), ("Backup tank", 2500), ("Rainwater", 2500)]
            )
        ],
    )
    store = {}
    reserves = Reserves(settings, store)
    for i in reversed(range(30 * 24)):
        when = now - timedelta(hours=i)
        states = {
            t["entity"]: SimpleNamespace(
                state=str(round([85, 45, 72][j] + ((i + j * 24) % 168 - j * 24) * 0.23, 1)),
                last_reported=when,
                attributes={"unit_of_measurement": "%"},
            )
            for j, t in enumerate(settings["tanks"])
        }
        for state in states.values():
            state.state = str(min(100, float(state.state)))
        reserves.sample(states, when)
    journal = Reliability({}, {})
    journal.coverage.extend(
        [[stamp - 90 * 86400, stamp - 10 * 86400], [stamp - 10 * 86400 + 5400, stamp]]
    )
    for age, minutes, reason, litres in [
        (2, 63, "Continuous flow", 179),
        (4, 41, "Possible interruption", None),
        (16, 18, "Low pressure", None),
        (48, 95, "Possible interruption", None),
    ]:
        start = stamp - age * 86400
        journal.events.append(
            dict(
                kind="Leak" if litres else "Pressure",
                reason=reason,
                state="Flow ended" if litres else "Recovered",
                start=start,
                end=start + 60 * minutes,
                notice="1001" if age == 4 else None,
                litres=litres,
            )
        )

    def day(i):
        return (today + timedelta(days=i)).isoformat()

    cfg = dict(
        weather="weather.home",
        gauge="sensor.rain",
        rain_meter="sensor.outlet",
        rain_total=False,
        monthly_goal=4500,
        annual_goal=54000,
        investment=11500,
        roofs=[
            dict(name=name, area=area, tank=tank, efficiency=85, flush=flush)
            for name, area, tank, flush in [
                ("House", 145, "sensor.tank_0", 15),
                ("Garage", 55, "sensor.tank_2", 5),
            ]
        ],
        zones=[
            dict(
                name=name,
                kind=kind,
                key=str(i),
                soil=f"sensor.soil{i}",
                need=need,
                target=40,
                interval=2,
                weekdays=list("0123456"),
            )
            for i, (name, kind, need) in enumerate(
                [
                    ("Front garden", "Lawn", 8),
                    ("Raised beds", "Vegetables", 3),
                    ("Courtyard", "Flowers", 5),
                    ("Orchard", "Trees", 9),
                ]
            )
        ],
    )
    garden = Garden(dict(settings, garden=cfg), {})
    garden.forecast = {day(i): v for i, v in enumerate([4, 12, 5, 0, 1.5, 0, 0])}
    garden.updated = now.isoformat()
    garden.history.update({day(-i): v for i, v in enumerate([1, 0, 0, 4.8, 0, 2, 6.2])})
    garden.rain.days.update({day(-i): round(163 + 33 * sin(i * 0.31)) for i in range(370)})
    garden.store["predictions"] = {day(-i): v for i, v in enumerate([430, 0, 0, 1270, 0, 0, 950])}
    garden.logs["3"] = dict(last=stamp - 86400)
    for name, value, unit in [("rain", 1, "mm"), ("outlet", 95, "L")] + [
        (f"soil{i}", n, "%") for i, n in enumerate([28, 25, 64, 32])
    ]:
        states["sensor." + name] = SimpleNamespace(
            state=str(value), attributes={"unit_of_measurement": unit}, last_reported=now
        )
    garden.sample(states, now, reserves, meter)
    return dict(
        garden=dict(garden.data, canLog=True),
        reserves=reserves.summary(meter, now),
        billing=bill(meter, settings, today),
        timeline=journal.summary(now),
        checks=diagnostics(settings, states, now),
    )


def sample_analytics():
    today = datetime.now(SAST).date()
    days = {
        (today - timedelta(days=i)).isoformat(): round(394 + 76 * sin(i * 1.37) + 44 * cos(i * 0.7))
        for i in range(370)
    }
    days[today.isoformat()] = 310
    usage = consumption(days, today, 450)
    history = [
        (
            (today - timedelta(days=i)).isoformat(),
            round(78.4 + 11 * sin(i * 0.0172) + 2 * sin(i * 0.1) + 0.003 * i, 1),
        )
        for i in reversed(range(1830))
    ]
    projections = {}
    for key, level in (("storage", 78.4), ("province", 71.3)):
        series = [(day, round(p + level - 78.4, 1)) for day, p in history]
        projections[key] = outlook({"date": today.isoformat(), "percent": level}, series, 50)
    return dict(
        **sample_household(days, today),
        consumption={**usage, "current": 310},
        outlook=projections,
        history=history[-365:],
    )


def render():
    js = (WEB / "water-watch.js").read_text(encoding="utf8")
    css = (WEB / "water.css").read_text(encoding="utf8")
    points = (WEB / "suburbs.json").read_text(encoding="utf8")
    js = js.replace("let suburbRequest;", f"let suburbRequest = Promise.resolve({points});")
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
<style>
body{background:#f5f5f5;color:#212121;margin:0 auto;max-width:690px;font:13px system-ui;
  --card-background-color:#fff;--primary-text-color:#212121;--secondary-text-color:#666;--primary-color:#03a9f4}
body.dark{color-scheme:dark;background:#111;color:#eee;--card-background-color:#1c1c1c;
  --primary-text-color:#eee;--secondary-text-color:#bbb}
water-watch-za{display:block}aside{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:10px;padding:14px}
water-watch-za-editor{display:block;margin:0 10px}water-watch-za-editor summary{cursor:pointer}
select{font:inherit;border:1px solid #8888;border-radius:8px;padding:6px}
</style>
<aside><label>Preview theme <select id="theme">
<option value="light">Home Assistant · Light</option>
<option value="dark">Home Assistant · Dark</option>
<option value="midnight">Midnight</option>
</select></label>
<label>Supply <select id="supply">
<option value="normal">Normal pressure</option>
<option value="low">Possible interruption</option>
<option value="degraded">Degraded</option><option value="recovery">Recovering</option>
<option value="scheduled">Scheduled</option><option value="unknown">Unknown</option>
<option value="clear">No incidents</option>
<option value="leak">Possible leak</option>
</select></label>
<label>Tanks <select id="tanks"><option value="normal">Typical</option><option value="low">Low reserve</option><option value="offline">Sensor offline</option><option value="card">Single card tank</option></select></label>
<label>Dam level <input type="range" min="0" max="100" value="78.4" step="0.1" id="level" aria-label="Simulated dam level"></label>
<label><input type="checkbox" id="priority" checked> Smart overview</label></aside>
<water-watch-za-editor></water-watch-za-editor>
<water-watch-za></water-watch-za><aside>Offline preview · Sample data only · No messages are sent</aside>
<script>"""
        + js.replace(
            '<link rel="stylesheet" href="${root}water.css?v=0.8.0">',
            "<style>" + css + "</style>",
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
        + json.dumps(ALERTS)
        + """};
const samples="""
        + json.dumps(sample_analytics(), separators=(",", ":"))
        + """;
mock.places=[
 {key:"office",name:"Office",areas:["Newlands"],city:"Tshwane",code:"TSH",point:[28.27,-25.78],state:"Recent bulletins",latest:ts(-9),link:"https://www.tshwane.gov.za/?cat=60",rows:[{id:"t1",title:"Planned valve maintenance",detail:"Example maintenance affecting Newlands. Confirm schedules with the municipality.",status:"Scheduled",area:"Newlands",published:ts(-9),planned:true,start:ts(30),end:ts(36)}]},
 {key:"holiday",name:"Holiday home",areas:["Musgrave"],city:"eThekwini",code:"ETH",point:[30.99,-29.85],state:"Recent bulletins",latest:ts(-40),link:"https://www.durban.gov.za/pages/government/media",rows:[]}
];
mock.outages.count=2;
mock.outages.items.push({first:Date.now()/1000-99000,id:982,area:"Durbanville",closed:true,active:false,title:"Water main repair",last:Date.now()/1000-95000});
mock.assessment={label:"Normal",evidence:["Pressure normal","Local incident reported · Kenridge"]};
mock.manual=[];mock.subscriptions=[];
mock.billing=samples.billing;
mock.timeline=samples.timeline;
function scenario(mode){
    mock.garden=structuredClone(samples.garden);
    if(mode!=="normal"){
        mock.garden.space=null;mock.garden.tanks=[];
        for(const r of mock.garden.roofs)r.tank=null;
    }
    if(mode==="card"){
        mock.reserves=null;mock.plans=[];mock.checks=[];
        return;
    }
    mock.reserves=structuredClone(samples.reserves);
    mock.checks=structuredClone(samples.checks);
    const r=mock.reserves;
    if(mode==="low"){
        for(const [i,t] of r.tanks.entries()){
            if(!t.included)continue;
            t.percent=i?5:7;t.litres=t.capacity*t.percent/100;t.status="Critical";
            t.history.at(-1)[1]=t.percent;
            mock.checks[i].value=t.percent+" %";
        }
        r.available=475;r.days=0;r.litres=2275;r.percent=22.8;
    }
    if(mode==="offline"){
        Object.assign(r.tanks[0],{percent:null,litres:null,status:"Unknown",error:"Unavailable"});
        Object.assign(mock.checks[0],{value:"—",error:"Unavailable"});
        r.available=r.litres=r.days=r.percent=null;
    }
    const demand=Math.ceil(r.rate/4);
    mock.plans=[{...feeds.planned[0],hours:6,demand,required:r.emergency+demand,shortfall:r.available==null?null:Math.max(0,r.emergency+demand-r.available)}];
}
scenario("normal");
document.querySelector("#tanks").onchange=e=>{scenario(e.target.value);card.paint()};
mock.outlook=samples.outlook;
mock.consumption=samples.consumption;
mock.feeds.history=samples.history;
mock.leaks={alarm:false,status:"Monitoring flow",rate:1.7,litres:5.1,minutes:3};
document.querySelector("#level").oninput=e=>{
    const value=Number(e.target.value);
    mock.feeds.storage.percent=value;
    const delta=value-78.4;
    const s=structuredClone(samples.outlook.storage);
    s.recent=s.recent.map(([d,n])=>[d,bound(n+delta)]);
    s.crossing=null;
    for(const p of s.points){
        for(const k of ["percent","low","high"])p[k]=bound(p[k]+delta);
        if(value>50&&s.crossing==null&&p.percent<=50)s.crossing=p.days;
    }
    mock.outlook={...samples.outlook,storage:s};
    mock.feeds.history=samples.history.map(([d,n])=>[d,bound(n+delta)]);
    card.paint();
};
mock.monitor={status:"Pressure normal",limit:0.5,minutes:2,pressure:"sensor.pressure",flow:"sensor.flow"};
window.mock=mock;
window.card=card;
document.querySelector("#supply").onchange=e=>{
    const low=e.target.value==="low";
    const mode=e.target.value;
    mock.monitor.status=({low:"Possible interruption",degraded:"Low pressure",recovery:"Recovering",unknown:"Reading unavailable"})[mode]||"Pressure normal";
    mock.assessment={label:({low:"Possible outage",degraded:"Degraded",recovery:"Recovering",scheduled:"Scheduled",unknown:"Unknown"})[mode]||"Normal",evidence:[mock.monitor.status,mode==="recovery"?"Stable for 3 of 10 minutes":mode==="scheduled"?"Planned work · Durbanville":mode==="clear"?"No incident reported":"Local incident reported · Kenridge"]};
    mock.feeds.unplanned.forEach(r=>r.closed=["clear","scheduled"].includes(mode));
    card.h.states["sensor.pressure"].state=mode==="unknown"?"unavailable":low||mode==="degraded"?"0.3":"2.6";
    const leak=e.target.value==="leak";
    mock.leaks=leak?{alarm:true,status:"Continuous flow",rate:4.2,minutes:102,litres:428.4}:
        {alarm:false,status:low?"No unusual flow":"Monitoring flow",rate:low?0:1.7,minutes:low?0:3,litres:low?0:5.1};
    card.h.states["sensor.flow"].state=low?"0":leak?"4.2":"1.7";
    card.paint();
};
const themePicker=document.querySelector("#theme");
themePicker.onchange=()=>{
    document.body.classList.toggle("dark",themePicker.value!=="light");
    card.setConfig({...card.c,theme:themePicker.value==="midnight"?"midnight":"ha",tab:card.tab});
};
card.setConfig({type:"custom:water-watch-za",capacity:5000,average:"sensor.average",tank:"sensor.tank",leak:"binary_sensor.leak",pressure:"sensor.pressure",usage:"sensor.usage",flow:"sensor.flow"});
card.hass={states:{overview:{attributes:{water_watch_za:true}},...Object.fromEntries([["sensor.average","420","L"],["sensor.tank","78","%"],["sensor.usage","310","L"],["sensor.pressure","2.6","bar"],["sensor.flow","1.7","L/min"],["binary_sensor.leak","off",""]].map(([id,state,u])=>[id,{state,attributes:{unit_of_measurement:u}}]))},callWS:async m=>{if(m.action==="watered")Object.assign(mock.garden.zones.find(z=>z.key===m.zone),{reason:"Recently watered",last:Date.now()/1000,action:"skip",suggested:null});if(m.action==="test")return {demo:true};if(m.action==="log_start")mock.manual.unshift({place:m.place,start:Math.floor(Date.now()/1000),end:null});if(m.action==="log_end")mock.manual.find(x=>x.place===m.place&&!x.end).end=Math.floor(Date.now()/1000);if(m.action==="save")Object.assign(mock,{subscriptions:m.places,phone:m.phone,events:m.events,schedule:m.schedule,following:m.following.map(String)});if(m.action==="off")Object.assign(mock,{subscriptions:[],phone:null,events:[],schedule:{},following:[]});return mock}};
const layoutEditor=document.querySelector("water-watch-za-editor");
layoutEditor.hass=card.h;
layoutEditor.setConfig(card.c);
layoutEditor.addEventListener("config-changed",e=>card.setConfig({...card.c,...e.detail.config,tab:card.tab}));
document.querySelector("#priority").onchange=e=>{
  card.setConfig({...card.c,smart:e.target.checked,tab:card.tab});
  layoutEditor.setConfig(card.c);
};
themePicker.addEventListener("change",()=>layoutEditor.setConfig(card.c));
</script></html>"""
    )


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright

    pagefile = ROOT / "dist/water-watch-za.html"
    pagefile.parent.mkdir(exist_ok=True)
    pagefile.write_text(render(), encoding="utf8", newline="\n")
    (ROOT / "docs").mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 690, "height": 950}, reduced_motion="reduce")
        page.on("pageerror", lambda e: print(str(e)))
        page.goto(pagefile.as_uri())
        page.set_default_timeout(3000)
        page.locator("#theme").select_option("midnight")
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
            if name == "dashboard":
                page.set_viewport_size({"width": 390, "height": 860})
                page.locator('nav [data-a="tab:work"]').click()
                page.mouse.move(0, 0)
                page.locator("ha-card").screenshot(path=ROOT / "docs/outages.png")
                page.locator('[data-a="place:office"]').first.click()
                page.locator('[data-a="watchmap"]').click()
                page.mouse.move(0, 0)
                page.locator("ha-card").screenshot(path=ROOT / "docs/places.png")
                page.locator('[data-a="watchmap"]').click()
                page.set_viewport_size({"width": 690, "height": 950})
            if name == "home":
                page.locator('nav [data-a="tab:garden"]').click()
                page.mouse.move(0, 0)
                page.locator("ha-card").screenshot(path=ROOT / "docs/harvest.png")
                page.set_viewport_size({"width": 390, "height": 840})
                for area in ("zones", "savings"):
                    page.locator(f'[data-a="garden:{area}"]').click()
                    page.mouse.move(0, 0)
                    page.locator("ha-card").screenshot(path=ROOT / f"docs/{area}.png")
                page.locator('nav [data-a="tab:home"]').click()
                page.set_viewport_size({"width": 390, "height": 840})
                for section in ("tanks", "costs", "history"):
                    page.locator(f'[data-a="water:{section}"]').click()
                    if section == "tanks":
                        page.locator('[data-a="tanklog:0"]').click()
                    page.mouse.move(0, 0)
                    page.locator("ha-card").screenshot(path=ROOT / f"docs/{section}.png")
        browser.close()
