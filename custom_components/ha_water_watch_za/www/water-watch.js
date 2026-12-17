const root = "/ha_water_watch_za/",
  type = "ha_water_watch_za/dashboard";
const icons = {
  overview: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  map: "m2 5 7-3 6 3 7-3v17l-7 3-6-3-7 3zM9 2v17M15 5v17",
  work: "M3 6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM3 10h18M8 2v4m8-4v4M8 15h3m3 0h2",
  dams: "M2 8l6-6 5 6 4-4 5 5M2 13q3 3 7 0t7 0q3 2 6 0M2 19q3 3 7 0t7 0q3 2 6 0",
  home: "m2 11 10-9 10 9M5 9v12h5v-6h4v6h5V9",
  bell: "M4 17h16l-2-4V9a6 6 0 0 0-12 0v4zM10 20q2 3 4 0M12 2v1",
  pin: "M20 10q0 5-8 12-8-7-8-12a8 8 0 0 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  alert: "M12 3 1 21h22zM12 10v4m0 3v.4",
  drop: "M12 2Q4 12 4 15a8 8 0 1 0 16 0Q20 11 12 2M8 15q0 3 3 3",
  arrow: "m9 6 6 6-6 6",
  close: "M6 6l12 12M18 6 6 18",
  clock: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2",
  check: "m4 12 5 5L20 6",
  pulse: "M2 12h5l3-9 4 18 3-9h5",
  target: "M4 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0M12 1v6m0 10v6M1 12h6m10 0h6",
};
const tabs = {
  overview: "Overview",
  map: "Live map",
  work: "Maintenance",
  dams: "Dams",
  home: "My water",
};
const sensors = {
  tank: "Tank level (%)",
  usage: "Daily consumption",
  pressure: "Water pressure",
  flow: "Flow rate",
  leak: "Leak detector",
};
const sourceNames = {
  unplanned: "City incidents",
  planned: "City maintenance",
  province: "DWS weekly report",
  restriction: "Restrictions",
  history: "Storage history",
  storage: "Cape Town dams",
};
const esc = (x) =>
  String(x ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
const icon = (k, size = 19) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${icons[k]}"/></svg>`;
const pct = (x) => (x == null ? "—" : Number(x).toFixed(1) + "%");
const bound = (x) => Math.max(0, Math.min(100, x));
const date = (x, time = false) =>
  !x || isNaN(Date.parse(x))
    ? "—"
    : new Date(x).toLocaleString("en-GB", {
        timeZone: "Africa/Johannesburg",
        day: "numeric",
        month: "short",
        ...(time
          ? { hour: "2-digit", minute: "2-digit" }
          : { year: "numeric" }),
      });
function countdown(x) {
  if (!x) return "Start pending";
  let n = Math.ceil((Date.parse(x) - Date.now()) / 60000);
  if (n <= 0) return "Start time passed";
  return (
    "In " +
    (n >= 1440 ? Math.floor(n / 1440) + "d " : "") +
    (n >= 60 ? (Math.floor(n / 60) % 24) + "h " : "") +
    (n % 60) +
    "m"
  );
}
function trend(d) {
  if (d?.lastYear == null) return "";
  let delta = d.percent - d.lastYear;
  return `<span class="trend">${delta > 0 ? "↗ +" : delta < 0 ? "↘ " : ""}${delta.toFixed(1)} pp</span> vs last year`;
}
function gauge(x) {
  return `<span class="tank" aria-hidden="true"><i style="height:${bound(x)}%"></i></span>`;
}
function chart(data) {
  if (!data?.length) return "";
  let a = data.map(([, x]) => x),
    lo = Math.min(...a) - 2,
    hi = Math.max(...a) + 2;
  let pts = a.map((x, i) => [
    4 + (i * 592) / Math.max(a.length - 1, 1),
    100 - ((x - lo) * 96) / (hi - lo),
  ]);
  return `<div class="panel"><div class="line"><strong>Storage history</strong><small>${pct(lo + 2)} – ${pct(hi - 2)}</small></div>
<svg class="chart" viewBox="0 0 600 108" preserveAspectRatio="none" role="img" aria-label="Cape Town storage trend">
<defs><linearGradient id="waterline" x2="0" y2="1"><stop stop-color="#42ded3" stop-opacity=".48"/><stop offset="1" stop-color="#42ded3" stop-opacity=".02"/></linearGradient></defs>
<path d="M0 25H600M0 53H600M0 81H600" stroke="#345168" stroke-dasharray="4 6"/>
<path d="M4 108 L${pts.join(" ")}V108Z" fill="url(#waterline)"/>
<polyline fill="none" stroke="#60efda" stroke-width="2.4" points="${pts.join(" ")}" vector-effect="non-scaling-stroke"/>
<circle cx="${pts.at(-1)[0]}" cy="${pts.at(-1)[1]}" r="4" fill="#fff"/></svg>
<div class="line"><small>${date(data[0][0])}</small><small>${date(data.at(-1)[0])}</small></div></div>`;
}
class Editor extends HTMLElement {
  setConfig(c) {
    this.c = c;
    this.update();
  }
  set hass(h) {
    this.h = h;
    this.update();
  }
  update() {
    if (!this.c || !this.h) return;
    if (!this.form) {
      const f = (this.form = document.createElement("ha-form"));
      let labels = { title: "Card title", tab: "Opening view", ...sensors };
      f.computeLabel = (s) => labels[s.name];
      f.schema = [
        { name: "title", selector: { text: {} } },
        {
          name: "tab",
          selector: {
            select: {
              mode: "dropdown",
              options: Object.entries(tabs).map(([value, label]) => ({
                value,
                label,
              })),
            },
          },
        },
        ...Object.keys(sensors).map((name) => ({
          name,
          selector: {
            entity: { domain: name === "leak" ? "binary_sensor" : "sensor" },
          },
        })),
      ];
      f.addEventListener("value-changed", (e) => {
        this.c = { ...e.detail.value, type: this.c.type };
        this.dispatchEvent(
          new CustomEvent("config-changed", {
            detail: { config: this.c },
            bubbles: true,
            composed: true,
          }),
        );
      });
      this.append(f);
    }
    this.form.hass = this.h;
    this.form.data = this.c;
  }
}
class Water extends HTMLElement {
  static getConfigElement() {
    return document.createElement("water-watch-za-editor");
  }
  static getStubConfig() {
    return { tab: "overview" };
  }
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<link rel="stylesheet" href="${root}water.css?v=0.1.0"><ha-card></ha-card>`;
    this.el = this.shadowRoot.querySelector("ha-card");
    this.el.addEventListener("click", (e) =>
      this.click(e.target.closest("[data-a]")?.dataset.a),
    );
    this.el.addEventListener(
      "cancel",
      () => {
        this.overlay = null;
        this.paint();
      },
      true,
    );
    this.zoom = 1;
  }
  setConfig(c) {
    this.c = c;
    this.tab = c.tab || "overview";
    this.paint();
  }
  set hass(h) {
    const old = this.h;
    this.h = h;
    let entity =
      old &&
      this.key?.entity_id &&
      h.states[this.key.entity_id]?.attributes?.water_watch_za
        ? h.states[this.key.entity_id]
        : Object.values(h.states).find((x) => x.attributes?.water_watch_za);
    if (!entity || entity.state === "unavailable" || h.connected === false) {
      this.data = null;
      this.key = null;
      this.paint();
      return;
    }
    if (
      entity !== this.key ||
      old?.connected !== h.connected ||
      h.user?.id !== old?.user?.id
    ) {
      this.key = entity;
      this.request();
    } else if (
      this.tab === "home" &&
      Object.keys(sensors).some(
        (k) => h.states[this.c?.[k]] !== old?.states[this.c?.[k]],
      )
    )
      this.paint();
  }
  connectedCallback() {
    if (this.h && this.key) this.request();
    this.timer = setInterval(() => {
      if (this.error && this.key) this.request();
      else this.paint();
    }, 60000);
  }
  disconnectedCallback() {
    clearInterval(this.timer);
  }
  getCardSize() {
    return 10;
  }
  async request(extra = {}) {
    if (this.busy) {
      this.pending = true;
      return;
    }
    this.busy = true;
    let user = this.h.user?.id;
    try {
      let d = await this.h.callWS({ type, ...extra });
      if (this.key && this.h.user?.id === user) {
        this.data = d;
        this.error = null;
        if (extra.action) {
          this.overlay = null;
          this.el.querySelector("dialog")?.close();
        }
      }
    } catch (e) {
      this.error = e.message || "Unable to connect";
      if (!extra.action) this.data = null;
    } finally {
      this.busy = false;
      if (this.pending) {
        this.pending = false;
        this.request();
      }
      this.paint();
    }
  }
  get all() {
    return [...(this.f.unplanned || []), ...(this.f.planned || [])].filter(
      (r) => !r.closed,
    );
  }
  get local() {
    return this.all.filter((r) => r.local);
  }
  click(a) {
    if (!a) return;
    let [cmd, val] = a.split(":");
    if (cmd === "retry") return this.request();
    if (cmd === "tab") {
      this.province = false;
      this.tab = val;
      this.selected = 0;
      this.zoom = 1;
      this.wide = false;
    }
    if (cmd === "scope") {
      this.wide = !this.wide;
      this.selected = 0;
      this.zoom = 1;
    }
    if (cmd === "locate") {
      this.tab = "map";
      this.selected = Number(val);
      this.wide = !this.local.some((r) => r.id === this.selected);
      this.zoom = 3;
    }
    if (cmd === "item") {
      if (this.tab === "map") this.zoom = 1;
      this.selected = Number(val) === this.selected ? 0 : Number(val);
    }
    if (cmd === "zoom")
      this.zoom =
        val === "reset"
          ? 1
          : Math.max(1, Math.min(18, this.zoom * Number(val)));
    if (cmd === "regional") {
      this.province = true;
      this.tab = "dams";
    }
    if (cmd === "province") this.province = !this.province;
    if (cmd === "more") this.limit = (this.limit || 8) + 12;
    if (cmd === "close") {
      this.overlay = null;
      this.el.querySelector("dialog")?.close();
    }
    if (["phone", "feeds"].includes(cmd)) {
      this.overlay = cmd;
      this.follow = val;
    }
    if (cmd === "off" && !this.busy) return this.request({ action: "off" });
    if (cmd === "save" && !this.busy) {
      const fd = new FormData(this.el.querySelector("form"));
      return this.request({
        action: "save",
        phone: fd.get("phone") || "",
        events: fd.getAll("events"),
        following: fd.getAll("following").map(Number),
      });
    }
    this.paint();
  }
  hero(report, city) {
    return `<div class="hero ${city ? "" : "regional"}"><div class="eyebrow">${city ? "Cape Town • Six major dams" : esc(this.data.provinceName) + " • DWS"}</div>
<div class="number">${report ? pct(report.percent).slice(0, -1) : "—"}<span>%</span></div>
<div class="note">${report ? trend(report) : "Storage unavailable"}</div>
<div class="read">${report ? "Storage · " + date(report.date) : "Check data sources"}</div></div>`;
  }
  overview() {
    let d = this.data,
      f = this.f,
      main = d.city ? f.storage : f.province;
    let html = this.hero(main, d.city);
    if (!d.city)
      return (
        html +
        `<div class="stats">${[
          ["dams", "Reported dams", main?.dams.length],
          ["clock", "Last week", pct(main?.lastWeek)],
          ["work", "Last year", pct(main?.lastYear)],
        ]
          .map(
            ([i, label, v]) =>
              `<button data-a="tab:dams">${icon(i)}<b>${v ?? "—"}</b>${label}</button>`,
          )
          .join(
            "",
          )}</div><div class="panel"><strong>Provincial coverage</strong><p>Weekly storage and threshold alerts for ${esc(d.provinceName)}. Municipal service notices are available in Cape Town only.</p></div>` +
        this.reservoirs(main?.dams.slice(0, 4)) +
        `<button class="link" data-a="tab:dams">All reported dams ${icon("arrow", 15)}</button>`
      );
    const urgent = this.local.filter((r) => !r.planned),
      plans = this.local.filter((r) => r.planned),
      restr = f.restriction;
    return (
      html +
      `<div class="stats">
<button class="${urgent.length ? "amber" : ""}" data-a="tab:map">${icon("alert")}<b>${f.unplanned ? urgent.length : "—"}</b>Local incidents</button>
<button class="blue" data-a="tab:work">${icon("work")}<b>${f.planned ? plans.length : "—"}</b>Planned work</button>
<button data-a="feeds">${icon("drop")}<b>${esc(restr?.level || "—")}</b>Restrictions</button></div>
<div class="line heading"><strong>Near you</strong><button class="link" data-a="tab:map">Open map ${icon("arrow", 15)}</button></div>
<div class="areas">${icon("pin", 15)} ${esc([...d.suburbs, d.radius ? d.radius + " km from home" : ""].filter(Boolean).join(" · ").toLowerCase())}</div>
${this.list([...urgent, ...plans].slice(0, 3), !f.unplanned || !f.planned, "No open notices for your areas")}
<button class="line panel province" data-a="regional">${icon("dams")}<span>${esc(d.provinceName)} dams<small>Weekly · ${date(f.province?.date)}</small></span><strong>${pct(f.province?.percent)}</strong>${icon("arrow", 16)}</button>`
    );
  }
  list(rows, missing, empty) {
    return (
      (missing
        ? `<div class="warning">Some City notices are unavailable. Check data sources.</div>`
        : "") +
      (rows.length
        ? rows
            .map((r) => {
              const active = r.id === this.selected;
              return `<div class="item ${r.planned ? "blue" : "amber"} ${active ? "active" : ""}">
<button class="row" data-a="item:${r.id}" aria-expanded="${active}"><span class="badge">${icon(r.planned ? "work" : "alert")}</span>
<span><b>${esc(r.area || r.title)}</b><small>${esc(r.area ? r.title : r.location)}</small></span>
<span class="right">${esc(r.planned ? countdown(r.start) : r.status)}<small>${r.planned ? date(r.start, true) : r.end ? "Est. " + date(r.end, true) : "No forecast"}</small></span>${icon("arrow", 15)}</button>
${
  active
    ? `<div class="detail">#${r.id} · ${esc(r.status)} · ${esc(r.location)}<p>${esc(r.detail)}</p>
<p>Start ${date(r.start, true)} · Estimated end ${date(r.end, true)} SAST${Date.parse(r.end) < Date.now() ? " · Forecast passed" : ""}</p>
<div class="areas">${esc(r.suburbs.join(" · ").toLowerCase())} ${r.distance == null ? "" : " · " + r.distance.toFixed(1) + " km from home"}</div>
<div class="actions"><button data-a="phone:${r.id}">${icon("bell", 16)} ${this.data.following.includes(String(r.id)) ? "Following" : "Follow"}</button>
${this.tab !== "map" && r.rings.length ? `<button data-a="locate:${r.id}">${icon("map", 16)} Locate</button>` : ""}</div></div>`
    : ""
}</div>`;
            })
            .join("")
        : missing
          ? ""
          : `<div class="panel muted">${icon("check")} ${empty}</div>`)
    );
  }
  noticeView() {
    let map = this.tab === "map",
      rows = (this.wide ? this.all : this.local).filter(
        (r) => map || r.planned,
      );
    let chosen = rows.find((r) => r.id === this.selected);
    if (map && chosen) rows = [chosen, ...rows.filter((r) => r !== chosen)];
    return (
      `<div class="line heading"><strong>${map ? "Service notices" : "Planned work"} · ${rows.length}</strong><button class="pill" data-a="scope">${this.wide ? "Show local" : "Show citywide"}</button></div>
${map ? this.map(rows, chosen) : ""}<p>${this.wide ? "Across Cape Town" : "Your areas"} · ${map ? "Select a marker or notice for details." : "Start times in SAST. Schedules may change."}</p>` +
      this.list(
        rows,
        !this.f.planned || (map && !this.f.unplanned),
        "No matching notices",
      )
    );
  }
  map(rows, chosen) {
    const center = (r) =>
      r?.rings[0]?.reduce(
        ([x, y], [a, b], _, s) => [x + a / s.length, y + b / s.length],
        [0, 0],
      );
    const mid = [18.60433, -33.97403],
      home = this.data.home;
    let [x, y] = center(chosen) || (this.zoom > 1 && home) || mid,
      s = 7.1 * this.zoom;
    let xy = ([a, b]) => [
        320 + (a - x) * 92.2 * s,
        200 - (b - y) * 111.195 * s,
      ],
      at = (p) => "translate(" + xy(p) + ")";
    return `<div class="map"><svg viewBox="0 0 640 400" aria-label="Approximate notice areas in Cape Town">
<image href="${root}cape.webp" x="${xy(mid)[0] - 64 * s}" y="${xy(mid)[1] - 64 * s}" width="${128 * s}" height="${128 * s}"/>
${[
  ["Cape Town", 18.42, -33.93],
  ["Bellville", 18.63, -33.9],
  ["Durbanville", 18.65, -33.83],
  ["Table View", 18.49, -33.82],
  ["Somerset West", 18.84, -34.08],
  ["Muizenberg", 18.47, -34.11],
  ["Mitchells Plain", 18.62, -34.05],
  ["False Bay", 18.65, -34.19],
]
  .map(
    ([label, a, b]) =>
      `<text dy="${label === "Cape Town" || label === "Bellville" ? 25 : label === "Durbanville" ? -24 : 0}" text-anchor="middle" transform="${at([a, b])}">${label}</text>`,
  )
  .join("")}
${rows
  .slice()
  .reverse()
  .map((r) =>
    !center(r)
      ? ""
      : `<g data-a="item:${r.id}" class="${r.planned ? "blue" : "amber"}"><title>${esc(r.area)}</title><path fill="currentColor" fill-rule="evenodd" fill-opacity=".28" stroke="currentColor" stroke-width="2" d="${r.rings.map((ring) => "M" + ring.map(xy).join(" ") + "Z").join("")}"/>
<g transform="${at(center(r))}"><circle r="${r === chosen ? 22 : 15}" opacity=".26" fill="currentColor"/><circle r="8" fill="currentColor" stroke="#082335" stroke-width="3"/>${r === chosen ? '<circle r="17" stroke="white" stroke-width="2" fill="none"/>' : ""}</g></g>`,
  )
  .join("")}
${home ? `<g transform="${at(home)}" pointer-events="none"><path d="M0 -12 12 0H9V10H-9V0H-12Z" fill="#52efdc" stroke="#022033" stroke-width="3"/></g>` : ""}</svg>
<div class="zoom"><button data-a="zoom:1.8" aria-label="Zoom in">+</button><button data-a="zoom:0.55" aria-label="Zoom out">−</button><button data-a="zoom:reset" aria-label="Reset zoom">${icon("target")}</button></div></div>
<div class="legend"><span class="amber">● Incident</span><span class="blue">● Planned</span>${home ? "<span>◆ Home</span>" : ""} ${rows.filter((r) => !r.rings.length).length} unmapped</div>
<small>Approximate boundaries · Mapzen terrain, USGS / NOAA</small>`;
  }

  reservoirs(dams) {
    return `<div class="dams">${(dams || []).map((v) => `<div class="reservoir">${gauge(v.percent)}<span>${esc(v.name)}<b>${pct(v.percent)}${v.latest ? " *" : ""}</b><small>${v.river ? esc(v.river) : date(v.date)}</small>${v.lastWeek == null ? "" : `<small>Week ago ${pct(v.lastWeek)}</small>`}<small>Last year ${pct(v.lastYearPercent)}</small></span></div>`).join("")}</div>`;
  }
  dams() {
    let city = this.data.city && !this.province,
      report = city ? this.f.storage : this.f.province;
    return (
      (this.data.city
        ? `<div class="line heading"><strong>${city ? "Cape Town" : esc(this.data.provinceName)}</strong><button class="pill" data-a="province">${city ? "Show province" : "Show city"}</button></div>`
        : "") +
      this.hero(report, city) +
      (city ? chart(this.f.history) : "") +
      `<div class="line heading"><strong>Reported dams · ${report?.dams.length || 0}</strong><small>${city ? "City supply" : "DWS weekly"}</small></div>` +
      this.reservoirs(report?.dams.slice(0, this.limit || 8)) +
      (report?.dams.length > (this.limit || 8)
        ? '<button class="link" data-a="more">Show more dams</button>'
        : "") +
      (report?.dams.some((r) => r.latest)
        ? "<p>* Latest available reading</p>"
        : "")
    );
  }
  home() {
    return `<div class="heading"><strong>Household sensors</strong></div><p>Choose your existing entities in the visual card editor. Readings stay in Home Assistant.</p><div class="dams">${Object.entries(
      sensors,
    )
      .map(([key, label]) => {
        const s = this.h.states[this.c[key]],
          ok = s && !["unknown", "unavailable"].includes(s.state);
        let value = ok
          ? key === "leak"
            ? s.state === "on"
              ? "Leak detected"
              : "Dry"
            : s.state + " " + (s.attributes.unit_of_measurement || "")
          : s || this.c[key]
            ? "Unavailable"
            : "Not linked";
        return `<div class="reservoir ${key === "leak" && s?.state === "on" ? "amber" : ""}">${key === "tank" && ok && isFinite(+s.state) ? gauge(+s.state) : icon(key === "pressure" ? "pulse" : "drop", 24)}<span>${label}<b>${esc(value)}</b><small>${esc(s?.attributes.friendly_name)}</small></span></div>`;
      })
      .join("")}</div>`;
  }
  popup() {
    let d = this.data,
      notify = this.overlay === "phone";
    const following = new Set([
      ...d.following,
      ...(this.follow ? [this.follow] : []),
    ]);
    let form = `<form><p>Choose your own Companion App device and the updates you want.</p><select name="phone" aria-label="Companion device">${Object.entries(
      d.phones,
    )
      .map(
        ([id, n]) =>
          `<option value="${esc(id)}" ${id === d.phone ? "selected" : ""}>${esc(n)}</option>`,
      )
      .join("")}</select>
${following.size ? `<h4>Following · up to 30 days</h4>${[...following].map((id) => `<label><input type="checkbox" name="following" checked value="${Number(id)}">#${Number(id)} ${esc(this.all.find((r) => r.id === Number(id))?.area)}</label>`).join("")}<p>Includes crew, end time, reminders and closure updates. Untick to stop following.</p>` : ""}
<h4>${d.city ? "Local and city alerts" : "Provincial alerts"}</h4>
${Object.entries(d.labels)
  .map(
    ([k, label]) =>
      `<label><input type="checkbox" name="events" value="${esc(k)}" ${d.events.includes(k) ? "checked" : ""}>${esc(label)}${k === "low" ? " (" + Number(d.threshold) + "%)" : ""}</label>`,
  )
  .join("")}
</form>`;
    return `<dialog aria-label="${notify ? "Notifications" : "Data sources"}"><div class="line"><strong>${notify ? "Notifications" : "Data sources"}</strong><button data-a="close" aria-label="Close">${icon("close")}</button></div>
${
  notify
    ? (Object.keys(d.phones).length
        ? form
        : "<p>No eligible phone. Sign in to the Home Assistant Companion App with this account and enable notifications.</p>") +
      `<div class="actions">${Object.keys(d.phones).length ? '<button class="save" data-a="save">Save alerts</button>' : ""}${d.phone ? '<button data-a="off">Turn off all</button>' : ""}</div>`
    : Object.entries(d.health)
        .map(
          ([k, v]) =>
            `<div class="line entry"><span>${sourceNames[k]}<small>Every ${k === "unplanned" ? v.minutes * 60 + " s" : v.minutes + " min"} · Last success ${date(v.last, true)}${v.retry ? " · Retry around " + date(v.retry, true) : ""}</small></span><span class="${v.ok ? "" : "amber"}">${v.ok ? "Online" : esc(v.error || "Waiting")}</span></div>`,
        )
        .join("") +
      `<h4>Requests · last 24 hours</h4>${Object.entries(d.usage || {})
        .map(
          ([host, count]) =>
            `<div class="line"><small>${esc(host)}</small><b>${Number(count)}</b></div>`,
        )
        .join(
          "",
        )}<p>Local count since Core started. Other apps may share the same connection.</p><p>All times SAST. Threshold ${d.threshold}%.</p>${d.city ? `<p>Reported restrictions · ${esc(this.f.restriction?.level || "Unknown")} · ${date(this.f.restriction?.date)}</p><a href="https://www.capetown.gov.za/family-and-home/greener-living/water-wise-in-the-home/water-restrictions-explained/" target="_blank" rel="noopener">Check official City guidance ↗</a>` : ""}`
}
<div class="error" role="alert">${esc(this.error)}</div></dialog>`;
  }
  paint() {
    if (!this.c || !this.h) return;
    let d = this.data;
    if (this.overlay && this.el.querySelector("dialog[open]") && d) {
      this.el.querySelector(".error").textContent = this.error || "";
      return;
    }
    if (!d) {
      this.overlay = null;
      this.el.innerHTML = `<div class="panel">Water Watch ZA · ${esc(this.error || (this.key ? "Loading…" : "Check the integration and connection"))} ${this.key && this.error ? '<button data-a="retry">Retry</button>' : ""}</div>`;
      return;
    }
    this.f = d.feeds;
    let views = Object.keys(tabs).filter(
      (k) => d.city || !["map", "work"].includes(k),
    );
    if (!views.includes(this.tab)) this.tab = "overview";
    let health = Object.values(d.health),
      ok = health.filter((x) => x.ok).length;
    let title = this.c.title || "Water Watch";
    this.el.innerHTML = `<div class="shell">
<header><img src="${root}icon.png" alt=""><div><b>${esc(title)} <em>ZA</em></b><small>${d.city ? "Cape Town" : esc(d.provinceName)} · South Africa</small></div>
<button class="pill ${ok === health.length ? "" : "amber"}" data-a="feeds" aria-label="Data sources"><i></i>${ok}/${health.length} <span>sources</span></button>
<button class="bell ${d.phone && (d.following.length || d.events.length) ? "on" : ""}" data-a="phone" aria-label="Notifications">${icon("bell", 21)}</button></header>
<nav>${views.map((k) => `<button data-a="tab:${k}" aria-pressed="${this.tab === k}">${icon(k)}${tabs[k]}</button>`).join("")}</nav>
<main>${this.tab === "overview" ? this.overview() : this.tab === "home" ? this.home() : this.tab === "dams" ? this.dams() : this.noticeView()}</main>
<footer>${d.city ? 'City of Cape Town · <a target="_blank" rel="noopener" href="https://www.waterdashboard.co.za/">Water Dashboard</a> · ' : ""}<a href="https://www.dws.gov.za/Hydrology/Weekly/SumProvince.aspx" target="_blank" rel="noopener">DWS</a> · SAST</footer>
${this.overlay ? this.popup() : ""}</div>`;
    this.el.querySelector("dialog")?.showModal();
  }
}
if (!customElements.get("water-watch-za")) {
  customElements.define("water-watch-za-editor", Editor);
  customElements.define("water-watch-za", Water);
  (window.customCards ??= []).push({
    type: "water-watch-za",
    name: "Water Watch ZA",
    description:
      "South African dam levels, Cape Town service notices and household sensors",
    preview: true,
  });
}
