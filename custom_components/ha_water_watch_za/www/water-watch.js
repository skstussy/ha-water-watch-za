const root = "/ha_water_watch_za/",
  type = "ha_water_watch_za/dashboard";
const icons = {
  garden:
    "M12 22v-9M12 17C4 17 3 12 3 8c6 0 9 3 9 9ZM12 13C12 6 15 3 22 3c0 7-3 10-10 10Z",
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
  expand: "M9 4H4V9M15 4H20V9M20 15V20H15M9 20H4V15",
  reset: "M4 5V10H9M4 10A8 8 0 1 1 6 18",
  search: "M16 16L21 21M18 10A8 8 0 1 1 2 10A8 8 0 0 1 18 10",
  target: "M4 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0M12 1v6m0 10v6M1 12h6m10 0h6",
};
const tabs = {
  overview: "Overview",
  map: "Live map",
  work: "Outages",
  dams: "Dams",
  home: "My water",
  garden: "Garden",
};
const sections = {
  storage: "Dam levels",
  supply: "Local supply notices",
  household: "Household supply",
  reserve: "Household summary",
  places: "Watch locations",
  stats: "Statistics",
  nearby: "Nearby notices",
  province: "Provincial report",
};
const metrics = {
  incidents: "Local incidents",
  planned: "Planned work",
  restrictions: "Restrictions",
  groups: "Dam groups",
  week: "Last week",
  year: "Last year",
};
const layouts = {
  tabs: ["Tabs", tabs],
  sections: ["Overview sections", sections],
  stats: ["Overview statistics", metrics],
};
function ordered(config, group) {
  const keys = Object.keys(layouts[group][1]);
  const order = config[group + "_order"];
  return [...new Set([...(Array.isArray(order) ? order : []), ...keys])].filter(
    (k) => keys.includes(k),
  );
}
function visibleKeys(config, group) {
  const hidden = config["hidden_" + group];
  return ordered(config, group).filter(
    (k) => !Array.isArray(hidden) || !hidden.includes(k),
  );
}
const pinLabels = {
  dams: "Dams",
  incidents: "Incidents",
  planned: "Planned work",
  home: "Home",
};
const sensors = {
  tank: "Tank level (%)",
  usage: "Daily consumption",
  pressure: "Water pressure",
  flow: "Flow rate",
  leak: "Leak detector",
};
const elapsed = (m) => {
  const n = Math.floor(Math.max(0, m));
  return (
    (n >= 1440 ? Math.floor(n / 1440) + "d " : "") +
    (n >= 60 ? (Math.floor(n / 60) % 24) + "h " : "") +
    (n % 60) +
    "m"
  );
};
// Use one clock reading per render so markers and rows cross the deadline together.
function pastEstimate(r, now) {
  const end = Date.parse(r.end),
    start = Date.parse(r.start);
  if (r.closed || !Number.isFinite(end) || end >= now || start > end) return "";
  return now - end < 60000 ? "<1m" : elapsed((now - end) / 60000);
}
const sourceNames = {
  TSH: "Tshwane",
  JHB: "Johannesburg Water",
  ETH: "eThekwini",
  NMB: "Nelson Mandela Bay",
  rain: "Rain forecast",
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
const lit = (n) =>
  n == null ? "—" : Number(n.toFixed(1)).toLocaleString("en-ZA") + " L";
const rand = (n) => (n == null ? "—" : "R" + n.toFixed(2));
const stampDate = (ts) => date(new Date(ts * 1000).toISOString(), true);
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
let suburbRequest;
function loadSuburbs() {
  return (suburbRequest ??= fetch(root + "suburbs.json?v=0.8.0").then((r) =>
    r.json(),
  ));
}
function center(r) {
  return r?.rings[0]?.reduce(
    ([x, y], [a, b], _, s) => [x + a / s.length, y + b / s.length],
    [0, 0],
  );
}
const cardTheme = (config) => (config.theme === "midnight" ? "midnight" : "ha");

class Editor extends HTMLElement {
  setConfig(c) {
    this.c = { smart: true, ...c, theme: cardTheme(c) };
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
      let labels = {
        title: "Card title",
        theme: "Theme",
        smart: "Prioritise active incidents and low pressure",
        tab: "Opening view",
        ...sensors,
        compact: "Compact overview",
        hidden_layers: "Map layers hidden on opening",
        map_view: "Cape Town opening map",
        capacity: "Tank capacity (litres)",
        average: "Average daily use sensor (L or m³ per day)",
        typical: "Typical daily use (L/day if no average sensor)",
      };
      f.computeLabel = (s) => labels[s.name];
      f.schema = [
        { name: "title", selector: { text: {} } },
        {
          name: "theme",
          selector: {
            select: {
              mode: "dropdown",
              options: [
                { value: "ha", label: "Home Assistant (default)" },
                { value: "midnight", label: "Midnight" },
              ],
            },
          },
        },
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
        { name: "smart", selector: { boolean: {} } },
        { name: "compact", selector: { boolean: {} } },
        {
          name: "map_view",
          selector: {
            select: {
              mode: "dropdown",
              options: [
                { value: "combined", label: "City & six dams" },
                { value: "city", label: "City close-up" },
                { value: "nearby", label: "Near me · auto-centre" },
                { value: "province", label: "Western Cape" },
              ],
            },
          },
        },
        {
          name: "hidden_layers",
          selector: {
            select: {
              multiple: true,
              mode: "dropdown",
              options: Object.entries(pinLabels).map(([value, label]) => ({
                value,
                label,
              })),
            },
          },
        },
        {
          name: "capacity",
          selector: { number: { min: 1, max: 10000000, step: 1, mode: "box" } },
        },
        {
          name: "typical",
          selector: { number: { min: 1, max: 1000000, step: 1, mode: "box" } },
        },
        ...[...Object.keys(sensors), "average"].map((name) => ({
          name,
          selector: {
            entity: { domain: name === "leak" ? "binary_sensor" : "sensor" },
          },
        })),
      ];
      f.addEventListener("value-changed", (e) => {
        const config = { ...this.c };
        for (const field of f.schema) delete config[field.name];
        this.change({ ...config, ...e.detail.value, type: this.c.type }, true);
      });
      const container = document.createElement("div");
      this.layout = container.attachShadow({ mode: "open" });
      this.append(f, container);
      this.layout.addEventListener("click", (e) => {
        const b = e.target.closest("button");
        if (!b) return;
        const { group, key, step } = b.dataset;
        const order = ordered(this.c, group);
        const i = order.indexOf(key);
        order.splice(i, 1);
        order.splice(i + Number(step), 0, key);
        this.change({ ...this.c, [group + "_order"]: order });
      });
      this.layout.addEventListener("change", (e) => {
        const { group, key } = e.target.dataset;
        const prop = "hidden_" + group;
        const hidden = new Set(this.c[prop] || []);
        if (e.target.checked) hidden.delete(key);
        else hidden.add(key);
        this.change({ ...this.c, [prop]: [...hidden] });
      });
    }
    this.form.hass = this.h;
    this.form.data = this.c;
    const signature = JSON.stringify(
      Object.keys(layouts).map((g) => [
        ordered(this.c, g),
        visibleKeys(this.c, g),
      ]),
    );
    if (signature === this.signature) return;
    this.signature = signature;
    const open = this.layout.querySelector("details")?.open;
    this.layout.innerHTML = `<style>
      details{margin:12px 0;padding:12px;border:1px solid var(--divider-color,#8885);border-radius:12px}
      summary,button,label,input{cursor:pointer}summary{font-weight:600}
      section{display:flex;gap:6px;align-items:center;padding:3px 0}
      label{flex:1} input{accent-color:var(--primary-color);margin-right:8px}
      button{border:0;border-radius:8px;background:var(--secondary-background-color,#8882);color:inherit;font-size:18px;width:36px;height:36px}
      button:disabled{opacity:.3;cursor:default}p{color:var(--secondary-text-color);font-size:13px}
      h4{margin:14px 0 6px}
    </style><details ${open ? "open" : ""}><summary>Layout and visibility</summary>
    <p>Tick items to show them and use the arrows to change their order. Only items for your coverage appear on the card. Urgent items move first when prioritisation is enabled.</p>
    ${Object.entries(layouts)
      .map(([group, [title, labels]]) => {
        const order = ordered(this.c, group),
          shown = visibleKeys(this.c, group);
        return (
          `<h4>${title}</h4>` +
          order
            .map((key, i) => {
              const data = `data-group="${group}" data-key="${key}"`;
              const checked = shown.includes(key);
              return `<section><label><input type="checkbox" ${data} ${checked ? "checked" : ""} ${checked && shown.length === 1 && group !== "stats" ? "disabled" : ""}>${labels[key]}</label>
        ${[-1, 1].map((step) => `<button type="button" ${data} data-step="${step}" aria-label="Move ${labels[key]} ${step < 0 ? "up" : "down"}" ${!order[i + step] ? "disabled" : ""}>${step < 0 ? "↑" : "↓"}</button>`).join("")}</section>`;
            })
            .join("")
        );
      })
      .join("")}</details>`;
  }
  change(config, fromForm = false) {
    this.c = config;
    if (!fromForm) this.update();
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config },
        bubbles: true,
        composed: true,
      }),
    );
  }
}
class Water extends HTMLElement {
  static getConfigElement() {
    return document.createElement("water-watch-za-editor");
  }
  static getStubConfig() {
    return { tab: "overview", theme: "ha", smart: true };
  }
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<link rel="stylesheet" href="${root}water.css?v=0.8.0"><ha-card></ha-card>`;
    this.el = this.shadowRoot.querySelector("ha-card");
    // Keep the input focused until a suggestion's click has been handled.
    this.el.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".matches button")) e.preventDefault();
    });
    this.el.addEventListener("focusout", (e) => {
      if (
        e.target.matches(".map-search input") &&
        !e.relatedTarget?.closest(".matches")
      ) {
        const box = this.el.querySelector(".matches");
        if (box) box.replaceChildren();
      }
    });
    this.el.addEventListener("focusin", (e) => {
      if (e.target.matches(".map-search input")) this.suggest(e.target);
    });
    this.el.addEventListener("input", (e) => {
      if (e.target.matches(".map-search input")) this.suggest(e.target);
    });
    this.el.addEventListener("keydown", (e) => {
      if (e.target.matches(".map-search input")) {
        if (e.key === "Enter") {
          e.preventDefault();
          this.click("search");
        }
        if (e.key === "Escape" && e.target.value) {
          e.preventDefault();
          e.target.value = "";
          this.suggest(e.target);
        }
      }
      if (e.target.matches("g[data-a]") && ["Enter", " "].includes(e.key)) {
        e.preventDefault();
        this.click(e.target.dataset.a);
      }
    });
    this.el.addEventListener("click", (e) =>
      this.click(e.target.closest("[data-a]")?.dataset.a),
    );
    this.el.addEventListener(
      "cancel",
      (e) => {
        e.preventDefault();
        if (e.target.classList.contains("map-full"))
          return this.click("fullscreen");
        this.overlay = null;
        this.paint();
      },
      true,
    );
    this.zoom = 1;
  }
  setConfig(c) {
    this.c = c;
    this.el.dataset.theme = cardTheme(c);
    this.tab = c.tab || "overview";
    this.fullMap = false;
    this.resetView();
    this.expanded = false;
    this.hiddenPins = new Set(c.hidden_layers || []);
    this.paint();
  }
  resetView() {
    this.regionalMap = this.c.map_view === "province";
    this.closeUp = this.c.map_view === "city";
    this.wide = this.tab === "map" && this.c.map_view !== "nearby";
    this.focusPoint = this.dam = this.station = this.placeName = null;
    this.selected = 0;
    this.zoom = 1;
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
      (this.tab === "home" ||
        this.tab === "overview" ||
        (this.c?.compact && !this.expanded)) &&
      [...Object.keys(sensors), "average"].some((k) => {
        const id = this.data?.monitor?.[k] || this.c?.[k];
        return (
          h.states[id] !== old?.states[id] ||
          h.states[this.c?.[k]] !== old?.states[this.c?.[k]]
        );
      })
    )
      this.paint();
  }
  connectedCallback() {
    if (this.h && this.key) this.request();
    this.onResize = () => {
      if (this.fullMap && !this.overlay) this.paint();
    };
    window.addEventListener("resize", this.onResize);
    this.timer = setInterval(() => {
      if (this.error && this.key) this.request();
      else this.paint();
    }, 60000);
  }
  disconnectedCallback() {
    clearInterval(this.timer);
    window.removeEventListener("resize", this.onResize);
  }
  getCardSize() {
    return this.c?.compact && !this.expanded ? 4 : 10;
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
        if (d.city && !this.suburbs) {
          loadSuburbs()
            .then((points) => {
              this.suburbs = points;
              if (this.tab === "map" && this.isConnected) this.paint();
            })
            .catch(() => {
              suburbRequest = null;
            });
        }
        this.error = null;
        if (extra.action) {
          this.overlay = null;
          this.el.querySelector(".popup")?.close();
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
    const rows = [
      ...(this.f.unplanned || []),
      ...(this.f.planned || []),
    ].filter((r) => !r.closed);
    // Keep the existing order for ordinary notices, with the longest overruns first.
    const rank = (r) =>
      !r.planned && pastEstimate(r, this.now) ? Date.parse(r.end) : this.now;
    return rows.sort((a, b) => rank(a) - rank(b));
  }
  get local() {
    return this.all.filter((r) => r.local);
  }

  getGridOptions() {
    return { columns: "full", rows: "auto", min_columns: 6 };
  }
  tracker(r) {
    let start = Date.parse(r.start),
      end = Date.parse(r.end),
      now = this.now,
      late = pastEstimate(r, now);
    const timing =
      start > now
        ? countdown(r.start)
        : isFinite(start)
          ? elapsed((now - start) / 60000) + " elapsed"
          : "Start unknown";
    let eta = !isFinite(end)
      ? "No end forecast"
      : late
        ? "Overdue by " + esc(late)
        : "Est. " + date(r.end, true);
    return `<div class="tracker ${late ? "red" : ""}">${icon("clock", 15)} ${timing}<span>${eta}</span></div>`;
  }
  status() {
    const rows = this.local,
      urgent = rows.find(
        (r) => !r.planned && !(Date.parse(r.start) > Date.now()),
      );
    const missing = !this.f.planned || !this.f.unplanned;
    const tone = urgent
      ? "red"
      : missing
        ? "gray"
        : rows.length
          ? "amber"
          : "green";
    const title = urgent
      ? "Incident reported"
      : missing
        ? "Coverage incomplete"
        : rows.length
          ? "Work reported"
          : "No open notices";
    const summary = urgent || rows[0];
    const text = summary
      ? [summary.area, summary.title].filter(Boolean).join(" · ")
      : missing
        ? "Waiting for both City feeds"
        : "No open water or sanitation notices for your areas";
    const o = this.data.outages;
    return (
      `<div class="supply ${tone}"><div class="line"><span class="status-title">${icon(urgent ? "alert" : missing ? "pulse" : rows.length ? "clock" : "check")}${title}</span>
    <button class="link" data-a="log" aria-expanded="${!!this.logs}">30 days ${icon("arrow", 14)}</button></div><small>${esc(text)}</small>${summary ? this.tracker(summary) : ""}${urgent && missing ? "<small>Partial coverage</small>" : ""}</div>` +
      (this.logs && o
        ? `<div class="panel journal"><div class="line"><strong>${Number(o.count)} incident${o.count === 1 ? "" : "s"}</strong><b>${elapsed(o.minutes)} observed</b></div>
    <p>Local unplanned notices over 30 days. Overlaps count once. This measures notices seen by HA, not tap downtime.</p>
    ${o.items.map((r) => `<div class="line entry"><span>${esc(r.area)} · ${esc(r.title)}<small>#${r.id} · ${date(new Date(r.first * 1000).toISOString(), true)} – ${date(new Date(r.last * 1000).toISOString(), true)}</small></span><small>${r.closed ? "Closed" : r.active ? "Open" : "Last seen"}</small></div>`).join("")}
    ${o.count > o.items.length ? "<p>Latest 100 shown</p>" : ""}</div>`
        : "")
    );
  }
  reserve() {
    if (!this.c.tank && !this.c.capacity) return "";
    const tank = this.h.states[this.c.tank],
      daily = this.h.states[this.c.average],
      cap = Number(this.c.capacity),
      level = Number(tank?.state);
    if (
      !tank ||
      !tank.state.trim() ||
      !(level >= 0 && level <= 100 && cap > 0) ||
      !isFinite(cap) ||
      !["%", undefined, ""].includes(tank.attributes.unit_of_measurement)
    )
      return '<div class="panel">Select a valid tank percentage and capacity in litres in the card editor.</div>';
    const unit = daily?.attributes.unit_of_measurement?.trim()?.toLowerCase();
    const factor = ["l", "l/d", "l/day", "litres", "liters"].includes(unit)
      ? 1
      : ["m³", "m3", "kl", "m³/d", "m³/day", "kl/day"].includes(unit)
        ? 1000
        : 0;
    const rate = this.c.average
      ? Number(daily?.state) * factor
      : Number(this.c.typical);
    const litres = (level * cap) / 100,
      valid = rate > 0 && isFinite(rate);
    const days = valid ? litres / rate : null;
    const next =
      this.data.city &&
      this.local.find((r) => r.planned && Date.parse(r.start) > Date.now());
    return `<div class="panel reserve"><div class="eyebrow">Water reserve</div><div class="line"><strong>${Math.round(litres).toLocaleString("en-ZA")} L</strong><b>${valid ? "≈ " + days.toFixed(1) + " days" : "—"}</b></div>
    <div class="meter"><i style="width:${level}%"></i></div>
    <small>${pct(level)} of ${esc(cap)} L · ${valid ? "At " + Number(rate.toFixed(2)) + " L/day" : this.c.average ? "Check average sensor and units" : "Set typical daily use or an average sensor"}</small>
    ${next ? `<p>Planned work · ${date(next.start, true)} SAST. Review your reserve before work starts.</p>` : ""}</div>`;
  }
  municipal() {
    const links = {
      G: [
        [
          "Johannesburg Water",
          "https://www.johannesburgwater.co.za/daily-water-notices/",
        ],
        ["Tshwane interruptions", "https://www.tshwane.gov.za/?cat=60"],
        [
          "Ekurhuleni interruptions",
          "https://www.ekurhuleni.gov.za/category/press-releases/service-delivery-interruptions/",
        ],
      ],
      KN: [
        [
          "eThekwini media notices",
          "https://www.durban.gov.za/pages/government/media",
        ],
      ],
      EC: [
        [
          "Nelson Mandela Bay alerts",
          "https://www.nelsonmandelabay.gov.za/alerts",
        ],
      ],
    }[this.data.region];
    return links
      ? `<div class="panel"><strong>Municipal notices</strong><p>Check the official pages for your area. These links open outside Home Assistant.</p>${links.map(([n, u]) => `<a class="link" href="${u}" target="_blank" rel="noopener noreferrer">${n} ↗</a>`).join("")}</div>`
      : "";
  }
  rain(name) {
    if (!this.data.sites?.[name]) return "";
    const f = this.f.rain,
      v = f?.mm[name],
      peak = Math.max(1, ...(v || []));
    return `<div class="panel rainfall"><div class="line"><strong>${esc(name)}</strong><b>${pct(this.f.storage?.dams.find((d) => d.name === name)?.percent)}</b></div>${
      v
        ? `<p>Seven-day rainfall · ${v.reduce((a, b) => a + b, 0).toFixed(1)} mm</p><div class="bars">${v.map((n, i) => `<div><b>${n.toFixed(1)}</b><i style="height:${2 + (n / peak) * 43}px"></i>${date(f.days[i]).split(" ").slice(0, 2).join(" ")}</div>`).join("")}</div>
    <small>Forecast near the dam, in mm · <a target="_blank" rel="noopener" href="https://open-meteo.com/">Open-Meteo ↗</a></small>`
        : this.data.health.rain
          ? "<p>Forecast unavailable</p>"
          : "<p>Enable rainfall under Water Watch ZA → Configure.</p>"
    }</div>`;
  }
  damPicker() {
    let names = Object.keys(this.data.sites || {});
    if (!names.length) return "";
    let selected = this.dam || names[0];
    return `<div class="heading"><strong>Dam outlook</strong></div><div class="chips">${names.map((n, i) => `<button class="pill" data-a="dam:${i}" aria-pressed="${selected === n}">${esc(n)}</button>`).join("")}</div>${this.rain(selected)}${this.views.includes("map") ? `<button class="link" data-a="finddam:${names.indexOf(selected)}">${icon("pin", 15)} Show on map</button>` : ""}`;
  }
  leakStatus() {
    const l = this.data.leaks;
    if (!l || (!l.alarm && this.tab !== "home")) return "";
    return `<div class="supply leak-watch ${l.alarm ? "red" : l.rate == null ? "gray" : ""}">
    <div class="status-title">${icon(l.alarm ? "alert" : "drop", 17)}${l.alarm ? "Possible leak · " : "Leak watch · "}${esc(l.status)}</div>
    ${l.rate == null ? "" : `<small>${l.rate} L/min · ${elapsed(l.minutes)} · ≈ ${l.litres} L observed</small>`}
    ${l.alarm ? "<small>Check taps, irrigation and plumbing.</small>" : ""}</div>`;
  }
  household() {
    const monitor = this.data.monitor;
    const pressure = this.h.states[monitor?.pressure || this.c.pressure];
    const flow = this.h.states[monitor ? monitor.flow : this.c.flow];
    if (!monitor && !pressure && !flow) return this.leakStatus();
    const reading = (s, label) =>
      s &&
      !["unknown", "unavailable", ""].includes(s.state) &&
      Number.isFinite(Number(s.state))
        ? `${label} ${esc(s.state)} ${esc(s.attributes.unit_of_measurement)}`
        : "";
    const details = [
      reading(pressure, "Pressure"),
      reading(flow, "Flow"),
    ].filter(Boolean);
    const tone = this.lowSupply
      ? "red"
      : monitor?.status === "Pressure normal"
        ? ""
        : "gray";
    const info = monitor
      ? monitor.status === "Reading unavailable"
        ? "Check sensor units and updates within 30 minutes"
        : `Alert below ${monitor.limit} bar for ${monitor.minutes} min`
      : "Enable background monitoring in the integration settings";
    return (
      this.leakStatus() +
      `<div class="supply household ${tone}"><div class="line"><span class="status-title">${icon("pulse")}${esc(monitor?.status || "Household readings")}</span>
      ${this.views.includes("home") && this.tab !== "home" ? `<button class="link" data-a="tab:home">My water ${icon("arrow", 14)}</button>` : ""}</div>
      <small>${details.join(" · ") || "Readings unavailable"}</small><small>${info}</small>
      ${this.lowSupply && this.data.reserves?.days != null ? `<small>Household reserve · ${lit(this.data.reserves.available)} · ≈ ${this.data.reserves.days} days above emergency reserve</small>` : ""}
      ${this.lowSupply && this.data.city ? `<small>${this.activeLocal.length ? "Local incident reported · " + esc(this.activeLocal[0].area) : this.f.unplanned ? "No active local incident reported" : "City incident feed unavailable"}</small>` : ""}</div>`
    );
  }
  get lowSupply() {
    return [
      "Low pressure",
      "Possible interruption",
      "Checking low pressure",
    ].includes(this.data.monitor?.status);
  }
  get activeLocal() {
    return this.local.filter(
      (r) => !r.planned && !(Date.parse(r.start) > this.now),
    );
  }
  compact() {
    let report = this.data.city ? this.f.storage : this.f.province;
    const sections = visibleKeys(this.c, "sections");
    const info = sections.includes("supply")
      ? this.data.city
        ? this.status()
        : this.municipal()
      : "";
    const household =
      sections.includes("household") &&
      (this.lowSupply || this.data.leaks?.alarm)
        ? this.household()
        : "";
    return `<main class="compact">${household}${info}<button class="line panel province" data-a="expand">${icon("dams")}<span>${sections.includes("storage") ? (this.data.city ? "Cape Town dams" : esc(this.data.provinceName)) : "Expand dashboard"}<small>${sections.includes("storage") ? date(report?.date) : ""}</small></span><strong>${sections.includes("storage") ? pct(report?.percent) : ""}</strong>${icon("arrow", 15)}</button></main>`;
  }
  async testPhone() {
    const el = this.el.querySelector("[data-a=test]"),
      result = this.el.querySelector(".testresult");
    if (!el || el.disabled) return;
    el.disabled = true;
    result.textContent = "Sending…";
    try {
      const phone = this.el.querySelector('select[name="phone"]').value;
      const reply = await this.h.callWS({ type, action: "test", phone });
      result.textContent = reply?.demo
        ? "Demo only. Nothing was sent."
        : reply?.sent
          ? "Sent to Home Assistant. Check your phone."
          : "Update the integration and reload.";
    } catch (e) {
      result.textContent = e.message || "Could not send test.";
    } finally {
      el.disabled = false;
    }
  }
  suggest(input) {
    const query = input.value.trim().toUpperCase();
    const box = this.el.querySelector(".matches");
    const names = Object.keys(this.suburbs || {});
    this.matches = query
      ? names
          .filter((k) => k.includes(query))
          .sort((a, b) => a.indexOf(query) - b.indexOf(query))
          .slice(0, 6)
      : [];
    box.innerHTML = !query
      ? ""
      : this.matches.length
        ? this.matches
            .map((n, i) => `<button data-a="search:${i}">${esc(n)}</button>`)
            .join("")
        : `<small>${this.suburbs ? "No suburb found" : "Suburb index unavailable"}</small>`;
  }
  enablePan() {
    const map = this.el.querySelector(".map>svg");
    if (this.restoreQuery !== undefined && map) {
      const input = this.el.querySelector(".map-search input");
      if (input) {
        input.value = this.restoreQuery;
        input.focus({ preventScroll: true });
      }
      delete this.restoreQuery;
    }
    if (!map) return;
    let drag;
    map.onpointerdown = (e) => {
      if (!e.isPrimary || e.button !== 0) return;
      drag = { x: e.clientX, y: e.clientY, id: e.pointerId };
    };
    map.onpointermove = (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      let dx = e.clientX - drag.x,
        dy = e.clientY - drag.y;
      if (!drag.moving && Math.hypot(dx, dy) < 5) return;
      drag.moving = true;
      map.setPointerCapture(e.pointerId);
      const scale = 640 / map.clientWidth;
      drag.delta = [dx * scale, dy * scale];
      map.firstElementChild.setAttribute(
        "transform",
        `translate(${drag.delta})`,
      );
    };
    map.onpointerup = (e) => {
      if (drag?.moving && e.pointerId === drag.id) {
        const [x, y] = this.mapCenter,
          [dx, dy] = drag.delta;
        this.focusPoint = [
          x - dx / (this.km * this.scale),
          y + dy / (111.195 * this.scale),
        ];
        this.paint();
      }
      drag = null;
    };
    map.onpointercancel = () => {
      drag = null;
      map.firstElementChild.removeAttribute("transform");
    };
    map.onpointerleave = () => {
      if (!drag?.moving) drag = null;
    };
  }

  click(a) {
    if (!a) return;
    let [cmd, val] = a.split(":");
    if (cmd === "fullscreen") {
      this.fullMap = !this.fullMap;
      if (this.fullMap) this.el.style.minHeight = this.el.clientHeight + "px";
      else this.el.querySelector(".map-full")?.close();
    }
    if (cmd === "reset") this.resetView();
    if (cmd === "search") {
      const name = this.matches?.[Number(val || 0)];
      if (!name) return;
      this.resetView();
      this.wide = true;
      this.regionalMap = false;
      this.closeUp = true;
      this.el.querySelector(".map-search input")?.blur();
      this.placeName = name;
      this.focusPoint = this.suburbs[name];
      this.zoom = 3;
    }
    if (
      [
        "layer",
        "scope",
        "station",
        "locate",
        "finddam",
        "dam",
        "regional",
      ].includes(cmd)
    )
      this.placeName = null;
    if (cmd === "pins") {
      if (this.hiddenPins.has(val)) this.hiddenPins.delete(val);
      else this.hiddenPins.add(val);
      if (val === "dams") {
        this.station = null;
        this.dam = null;
      }
      if (
        this.selected &&
        this.all.some(
          (r) =>
            r.id === this.selected &&
            val === (r.planned ? "planned" : "incidents"),
        )
      )
        this.selected = 0;
    }
    if (cmd === "layer") {
      this.regionalMap = val === "2";
      this.wide = true;
      this.closeUp = val === "1";
      this.zoom = 1;
      this.selected = 0;
      this.focusPoint = null;
      this.station = null;
      this.dam = null;
    }
    if (cmd === "station") {
      this.hiddenPins.delete("dams");
      this.el.querySelector(".map")?.scrollIntoView({ block: "nearest" });
      const v = this.f.province.dams[Number(val)];
      this.station = v.station;
      this.dam = null;
      this.selected = 0;
      this.zoom = 3;
      this.focusPoint = v.point;
    }
    if (cmd === "test") return this.testPhone();
    if (cmd === "log") this.logs = !this.logs;
    if (cmd === "expand") this.expanded = !this.expanded;
    if (cmd === "dam" || cmd === "finddam") {
      let n = Object.keys(this.data.sites || {})[Number(val)];
      this.dam = n;
      if (cmd === "finddam" || this.tab === "map") {
        if (cmd === "finddam") {
          this.hiddenPins.delete("dams");
          this.scrollIntoView({ block: "start" });
        }
        this.tab = "map";
        this.selected = 0;
        this.focusPoint = this.data.sites[n];
        this.zoom = 2;
        this.regionalMap = false;
        this.station = null;
        this.wide = true;
      }
    }
    if (
      ["tab", "scope", "item", "locate"].includes(cmd) ||
      (cmd === "zoom" && val === "reset")
    ) {
      this.focusPoint = null;
      this.dam = null;
      this.station = null;
      if (cmd === "zoom") this.selected = 0;
    }
    if (cmd === "retry") return this.request();
    if (cmd === "place") {
      this.watchKey = val;
      this.outageMode = "current";
      this.tab = "work";
      this.wide = false;
      this.fullMap = false;
      this.eventLimit = 12;
    }
    if (cmd === "outages") {
      this.outageMode = val;
      this.eventLimit = 12;
    }
    if (cmd === "extendlog") this.eventLimit = (this.eventLimit || 12) + 12;
    if (cmd === "watchmap") this.watchMap = !this.watchMap;
    if (["log_end", "log_start"].includes(cmd) && !this.busy)
      return this.request({ action: cmd, place: val });
    if (cmd === "tab") {
      if (val === "work") {
        this.watchKey = "home";
        this.outageMode = "current";
      }
      this.province = false;
      this.tab = val;
      this.resetView();
    }
    if (cmd === "scope") {
      this.wide = !this.wide;
      this.placeName = null;
      if (this.tab === "map") {
        this.regionalMap = false;
        this.closeUp = !this.wide;
      }
      this.selected = 0;
      this.zoom = 1;
    }
    if (cmd === "locate") {
      this.hiddenPins.delete(
        this.all.find((r) => r.id === Number(val))?.planned
          ? "planned"
          : "incidents",
      );
      this.tab = "map";
      this.regionalMap = false;
      this.closeUp = true;
      this.selected = Number(val);
      this.wide = !this.local.some((r) => r.id === this.selected);
      this.zoom = 3;
    }
    if (cmd === "item") {
      if (this.tab === "map") {
        this.closeUp = true;
        this.regionalMap = false;
        this.zoom = 1.6;
      }
      this.selected = Number(val) === this.selected ? 0 : Number(val);
    }
    if (cmd === "zoom" && val === "reset") this.placeName = null;
    if (cmd === "zoom")
      this.zoom =
        val === "reset"
          ? 1
          : Math.max(1, Math.min(24, this.zoom * Number(val)));
    if (cmd === "regional") {
      this.province = true;
      this.tab = "dams";
    }
    if (cmd === "province") this.province = !this.province;
    if (cmd === "garden") this.gardenArea = val;
    if (cmd === "watered")
      return this.request({ action: "watered", zone: val });
    if (["rainDay", "rainTank", "saveMonth"].includes(cmd))
      this[cmd] = Number(val);
    if (cmd === "water") {
      this.waterArea = val;
      this.tankIndex = null;
      this.tab = "home";
    }
    if (cmd === "tanklog")
      this.tankIndex = this.tankIndex === Number(val) ? null : Number(val);
    if (cmd === "window") {
      this.windowDays = Number(val);
      this.logLimit = 10;
    }
    if (cmd === "moreevents") this.logLimit = (this.logLimit || 10) + 10;
    if (cmd === "csv") return this.exportEvents();
    if (cmd === "period") {
      this.period = val;
      this.selectedPeriod = null;
    }
    if (cmd === "usage") this.selectedPeriod = val;
    if (cmd === "more") this.limit = (this.limit || 8) + 12;
    if (cmd === "close") {
      this.overlay = null;
      this.el.querySelector(".popup")?.close();
    }
    if (["phone", "feeds"].includes(cmd)) {
      this.overlay = cmd;
      this.follow = val;
    }
    if (cmd === "off" && !this.busy) return this.request({ action: "off" });
    if (cmd === "save" && !this.busy) {
      const form = this.el.querySelector("form");
      if (!form.reportValidity()) return;
      const fd = new FormData(form);
      const schedule = {};
      for (const field of ["from", "until", "briefing"])
        if (fd.get(field)) schedule[field] = fd.get(field);
      if (fd.get("lead")) schedule.lead = Number(fd.get("lead"));
      if (fd.has("urgent")) schedule.urgent = true;
      if (
        !!schedule.from !== !!schedule.until ||
        (schedule.from && schedule.from === schedule.until)
      ) {
        form.querySelector(".schedule").open = true;
        this.el.querySelector(".error").textContent =
          "Choose two different times for quiet hours or clear both.";
        return;
      }
      return this.request({
        action: "save",
        schedule,
        phone: fd.get("phone") || "",
        events: fd.getAll("events"),
        places: fd.getAll("places"),
        following: fd.getAll("following").map(Number),
        ...(fd.getAll("events").includes("household") && this.c.tank
          ? {
              reserve: {
                tank: this.c.tank,
                ...(this.c.capacity > 0
                  ? { capacity: Number(this.c.capacity) }
                  : {}),
                ...(this.c.average
                  ? { average: this.c.average }
                  : this.c.typical > 0
                    ? { typical: Number(this.c.typical) }
                    : {}),
              },
            }
          : {}),
      });
    }
    this.paint();
  }
  hero(report, city) {
    const level = report?.percent,
      key = city ? "storage" : "province";
    const depth = level == null ? 0 : bound(level);
    const previous = this.levels?.[key] ?? Math.max(0, depth - 18);
    (this.levels ??= {})[key] = depth;
    return `<div class="hero ${city ? "" : "regional"}">
    <svg class="landscape" aria-hidden="true" viewBox="0 0 1000 340" preserveAspectRatio="none">
    <image href="${root}scene.svg" width="1000" height="340"/>
    <defs>
      <linearGradient id="lake-blue" x2="0" y2="1"><stop stop-color="#4ddad1"/><stop offset=".22" stop-color="#208dad"/><stop offset="1" stop-color="#072844"/></linearGradient>
      <pattern id="waves" width="146" height="31" patternUnits="userSpaceOnUse"><path d="M0 4h54m26 0h17m13 7h32M43 18h70m16 4h12M5 26h23" stroke="#a1f7f6" stroke-opacity=".25" stroke-width="1.5"/></pattern>
    </defs>
    ${
      level == null
        ? ""
        : `<g class="lake" style="--depth:${(100 - depth) * 1.52}px;--before:${(100 - previous) * 1.52}px">
      <rect y="188" width="1000" height="155" fill="url(#lake-blue)"/>
      <path fill="#12485c" opacity=".32" d="M365 188h628v14l-64 8-22 18-35 16-16 23-46-28-24-5-13-14-50 39-63-2-57-3-39-28-82 3z"/>
      <rect class="wave" x="-150" y="188" width="1300" height="155" fill="url(#waves)"/>
      <path stroke="#ffe4ab" stroke-linecap="round" stroke-width="3" opacity=".76" d="M745 190h89m-68 5h53m-65 7h48m-23 9h51m-70 8h30m-9 9h21m-28 14h35m-23 10h15"/>
    </g>`
    }
    <path fill="#0a3146" d="M1000 167l-56 12-31 8-47 14-40 13 174 7zM0 125l368 8 176 47 98 13 74 24-206 24-510 8Z"/>
    <path fill="#081f34" d="M1000 227l-66 18-17-3-29 14-59 8 18 5-48 13-26 4-25 15-27 5-20 14-40 20H1000Z"/>
    </svg>
    <div class="eyebrow">${city ? "Cape Town • Six major dams" : esc(this.data.provinceName) + " • DWS"}</div>
    <div class="number">${level != null ? pct(level).slice(0, -1) : "—"}<span>%</span></div>
    <div class="note">${level != null ? trend(report) : "Storage unavailable"}</div>
    <div class="read">${level != null ? "Storage · " + date(report.date) : "Check data sources"}</div></div>`;
  }
  supplyCard() {
    const a = this.data.assessment;
    if (!a) return this.household();
    const levels = {
      Normal: "normal",
      Scheduled: "scheduled",
      "Possible outage": "outage",
      Degraded: "degraded",
      Recovering: "recovering",
    };
    const monitor = this.data.monitor;
    const values = [monitor?.pressure, monitor?.flow]
      .map((k) => this.h.states[k])
      .filter((s) => s && Number.isFinite(parseFloat(s.state)))
      .map((s) => esc(s.state) + " " + esc(s.attributes.unit_of_measurement))
      .join(" · ");
    return (
      this.leakStatus() +
      `<div class="panel assessment household ${levels[a.label] || "unknown"}">
      <div class="line"><span class="status-title"><i></i>${esc(a.label)}</span><small>Household supply</small></div>
      ${values ? `<b>${values}</b>` : ""}
      <small>${a.evidence.map(esc).join(" · ")}</small>
      ${this.lowSupply && this.data.reserves?.days != null ? `<small>${this.data.reserves.days} days above emergency reserve</small>` : ""}
    </div>`
    );
  }
  snapshot() {
    const { reserves: r, billing: b, consumption: c, plans } = this.data;
    if (!this.views.includes("home") || (!r && !b && !c)) return "";
    const tile = (key, label, value, hint) =>
      `<button data-a="water:${key}"><small>${label}</small><b>${value}</b><small>${hint}</small></button>`;
    return `<section class="snapshot">
      ${r ? tile("tanks", "Tank reserve", lit(r.available), plans?.[0]?.shortfall ? `Short by ${lit(plans[0].shortfall)}` : r.days == null ? "Check tanks" : r.days + " days usable") : ""}
      ${c ? tile("use", "Today", lit(c.current), c.target && c.current != null ? Math.round((100 * c.current) / c.target) + "% of target" : "Usage history") : ""}
      ${b ? tile("costs", b.projected == null ? "Bill so far" : "Projected bill", rand(b.projected ?? b.total), !b.complete ? "Partial cycle" : b.budget ? rand(Math.abs(b.budget - (b.projected ?? b.total))) + ((b.projected ?? b.total) > b.budget ? " over" : " left") : "Cycle estimate") : ""}
    </section>`;
  }
  placesPanel(showMap = false) {
    const places = this.data.places || [];
    if (!places.length) return "";
    const colors = [
      "#1884ce",
      "#d67a22",
      "#05957a",
      "#8662d5",
      "#c94868",
      "#0b969f",
      "#b5699a",
      "#80764d",
    ];
    const occupied = [];
    const leaders = [];
    const pins = places
      .map((p, i) => {
        if (!p.point) return "";
        const x = 500 + ((p.point[0] - 25) * 97.25) / 2.3,
          y = 500 - ((p.point[1] + 29) * 111.195) / 2.3;
        let px = x,
          py = y;
        for (
          let n = 0;
          n < 128 && occupied.some(([u, v]) => Math.hypot(px - u, py - v) < 68);
          n++
        ) {
          const angle = n * 2.4,
            offset = 72 + Math.floor(n / 8) * 48;
          px = Math.min(908, Math.max(92, x + Math.cos(angle) * offset));
          py = Math.min(833, Math.max(90, y + Math.sin(angle) * offset));
        }
        occupied.push([px, py]);
        if (px !== x || py !== y)
          leaders.push(
            `<path d="M${x} ${y} L${px} ${py}" stroke="white" stroke-width="3"/><circle cx="${x}" cy="${y}" r="5" fill="white"/>`,
          );
        return `<g data-a="place:${p.key}" role="button" tabindex="0" aria-label="${esc(p.name)}" transform="translate(${px},${py})"><circle r="27" stroke="white" stroke-width="5" fill="${colors[i]}"/><text text-anchor="middle" y="11" fill="white" font-size="32" font-weight="700">${i + 1}</text></g>`;
      })
      .join("");
    return `<section class="panel watch-list">
    <div class="line"><strong>Watch locations</strong>${pins ? `<button class="link" data-a="watchmap">${showMap ? "Hide map" : "Show map"}</button>` : ""}</div>
    ${showMap && pins ? `<svg class="watch-map" viewBox="50 45 900 835" role="group" aria-label="Watch locations in South Africa"><image href="${root}za.webp" width="1000" height="1000"/>${leaders.join("")}${pins}</svg><small>Approximate positions · Mapzen / USGS / NOAA</small>` : ""}
    ${places
      .map((p, i) => {
        const count = p.rows.filter((r) => !r.closed).length;
        const status =
          p.state === "Connected"
            ? count
              ? count + " open"
              : "No open matches"
            : p.state === "Recent bulletins" ||
                (p.state === "Older bulletins" && count)
              ? count
                ? count + " matching"
                : "No recent matches"
              : p.state;
        return `<button class="watch-row" data-a="place:${p.key}" aria-pressed="${this.watchKey === p.key && this.tab === "work"}"><i style="background:${colors[i]}">${i + 1}</i><span><b>${esc(p.name)}</b><small>${esc(p.city)}</small></span><span>${esc(status)}</span>${icon("arrow", 14)}</button>`;
      })
      .join("")}</section>`;
  }
  outageTimeline(place) {
    const entries = [];
    const push = (stamp, title, info) => {
      if (stamp && Number.isFinite(stamp)) entries.push({ stamp, title, info });
    };
    const rows = place
      ? place.rows
      : [...(this.f.unplanned || []), ...(this.f.planned || [])].filter(
          (r) => r.local,
        );
    const closed = new Set();
    for (const r of rows) {
      if (r.closed) closed.add(r.id);
      push(
        Date.parse(r.published || r.start) / 1000,
        r.area + " · " + r.status,
        r.title,
      );
    }
    if (!place) {
      for (const r of this.data.outages?.items || []) {
        if (!closed.has(r.id) && !r.active)
          push(
            r.last,
            (r.closed ? "Closed · " : "Last seen · ") + r.area,
            r.title,
          );
      }
      for (const e of this.data.timeline?.events || []) {
        push(
          e.start,
          e.reason,
          `${e.state} · ${elapsed((e.end - e.start) / 60)}${e.notice ? " · City #" + e.notice : ""}${e.estimatedEnd ? " · Estimated end " + date(e.estimatedEnd, true) : ""}`,
        );
        if (e.observedRecovery)
          push(
            e.observedRecovery,
            "Pressure recovery confirmed",
            e.estimatedEnd
              ? "City estimate " + date(e.estimatedEnd, true)
              : "Household pressure sensor",
          );
      }
    }
    for (const m of (this.data.manual || []).filter(
      (x) => x.place === (place?.key || "home"),
    )) {
      push(
        m.start,
        "Interruption logged",
        "Private log" +
          (m.end ? " · " + elapsed((m.end - m.start) / 60) : " · Ongoing"),
      );
      if (m.end) push(m.end, "Supply restored", "Private log");
    }
    const max = this.eventLimit || 12;
    return `<section class="panel chronology"><div class="line"><strong>Timeline</strong><small>SAST · latest first</small></div>
    ${
      entries.length
        ? entries
            .sort((a, b) => b.stamp - a.stamp)
            .slice(0, max)
            .map(
              (e) =>
                `<div class="chron"><small>${stampDate(e.stamp)}</small><b>${esc(e.title)}</b><small>${esc(e.info)}</small></div>`,
            )
            .join("")
        : "<p>No events recorded for this location.</p>"
    }
    ${entries.length > max ? '<button class="link" data-a="extendlog">Show more events</button>' : ""}</section>`;
  }
  outageCentre() {
    const d = this.data,
      p = d.places?.find((x) => x.key === this.watchKey);
    const mode = this.outageMode || "current",
      key = p?.key || "home";
    const open = d.manual?.find((x) => x.place === key && !x.end);
    const home = d.city ? "Cape Town" : "Home";
    const chips = [
      ["current", "Notices"],
      ["timeline", "Timeline"],
      ...(!p && d.timeline ? [["history", "Reliability"]] : []),
    ];
    let content = "";
    if (mode === "timeline") content = this.outageTimeline(p);
    else if (mode === "history" && !p) content = this.historyPanel();
    else if (p) {
      const current = p.rows.filter((r) => !r.closed);
      content = `<div class="panel bulletins"><strong>${esc(p.city)}</strong>
      <small>${esc(p.areas.join(" · "))}${p.radius ? " · " + p.radius + " km" : ""}</small>
      <p>${esc(p.state)}${p.latest ? " · Latest water post " + date(p.latest) : ""} · ${d.health[p.code]?.last ? "Checked " + date(d.health[p.code].last, true) : p.code === "CPT" ? "City service notices" : "See source for updates"}</p>
      ${p.code !== "CPT" && p.code !== "EKU" ? "<small>Published text matched your area. Confirm affected streets and times at the source. Bulletins do not verify supply.</small>" : ""}
      <a href="${esc(p.link)}" target="_blank" rel="noopener noreferrer">Official source ↗</a>
      ${current.map((r) => `<article><small>${esc(r.status)} · ${esc(r.area)}${r.published ? " · " + date(r.published) : ""}</small><b>${esc(r.title)}</b>${r.start ? `<p>${date(r.start, true)} – ${date(r.end, true)} SAST</p>` : ""}<p>${esc(r.detail)}</p>${r.url ? `<a href="${esc(r.url)}" rel="noopener noreferrer" target="_blank">Read original ↗</a>` : ""}</article>`).join("")}
      ${["Unavailable", "Incomplete"].includes(p.state) ? '<p class="attention">Source incomplete. Check the official page for current notices.</p>' : p.code === "EKU" ? "<p>Automatic notices are unavailable for this municipality.</p>" : !current.length ? "<p>No matching notices to display. Supply status is unconfirmed.</p>" : ""}</div>`;
    } else if (d.city) {
      const rows = this.wide ? this.all : this.local;
      const jobs = rows
        .filter((r) => r.planned)
        .sort((a, b) => Date.parse(a.start) - Date.parse(b.start));
      const incidents = rows.filter((r) => !r.planned);
      const closed = (d.outages?.items || []).filter((r) => r.closed);
      content = `<div class="line heading"><strong>Open incidents · ${this.f.unplanned ? incidents.length : "—"}</strong><button class="pill" data-a="scope">${this.wide ? "Near me" : "Show citywide"}</button></div>
      ${this.f.unplanned ? this.list(incidents, false, "No open incidents") : `<p class="attention">City incident feed unavailable.</p>`}
      <div class="line heading"><strong>Planned work · ${this.f.planned ? jobs.length : "—"}</strong><small>SAST</small></div>
      ${this.f.planned ? this.list(jobs, false, "No planned work") : `<p class="attention">City maintenance feed unavailable.</p>`}
      <div class="line heading"><strong>Recently closed</strong><small>Local · 30 days</small></div>
      ${
        closed.length
          ? closed
              .slice(0, 5)
              .map(
                (r) =>
                  `<div class="panel"><b>${esc(r.area)}</b><small>${esc(r.title)} · ${stampDate(r.last)}</small></div>`,
              )
              .join("")
          : "<p>No recorded local closures.</p>"
      }`;
    } else
      content =
        this.municipal() +
        "<p>Choose a watch location for municipal bulletins. Log household interruptions here.</p>";
    return `<div class="line heading"><strong>${esc(p?.name || home)}</strong>${p ? `<button class="link" data-a="place:home">Back to ${home}</button>` : ""}</div>
    <div class="chips home-menu">${chips.map(([k, v]) => `<button class="pill" aria-pressed="${mode === k}" data-a="outages:${k}">${v}</button>`).join("")}</div>
    <div class="line panel log-controls"><span><b>${open ? "Interruption since " + stampDate(open.start) : "Private log"}</b><small>Only visible to you</small></span>
    <button class="pill" data-a="${open ? "log_end" : "log_start"}:${key}">${open ? "Mark restored" : "Log interruption"}</button></div>
    ${content}${this.placesPanel(this.watchMap)}`;
  }
  overview() {
    const d = this.data,
      f = this.f,
      main = d.city ? f.storage : f.province;
    const active = this.activeLocal;
    const priority = this.c.smart !== false;
    const urgent = this.local.filter((r) => !r.planned);
    const plans = this.local.filter((r) => r.planned);
    const values = d.city
      ? {
          incidents: [
            f.unplanned ? urgent.length : "—",
            "map",
            "alert",
            urgent.length ? "amber" : "",
          ],
          planned: [f.planned ? plans.length : "—", "work", "work", "blue"],
          restrictions: [f.restriction?.level || "—", "feeds", "drop"],
        }
      : {
          groups: [main?.dams.length ?? "—", "dams", "dams"],
          week: [pct(main?.lastWeek), "dams", "clock"],
          year: [pct(main?.lastYear), "dams", "work"],
        };
    const stats = visibleKeys(this.c, "stats")
      .filter((k) => Object.hasOwn(values, k))
      .map((k) => {
        const [value, dest, symbol, tone = ""] = values[k];
        const action =
          dest === "feeds"
            ? "feeds"
            : this.views.includes(dest)
              ? "tab:" + dest
              : null;
        return `<button class="${tone}" ${action ? `data-a="${action}"` : "disabled"}>${icon(symbol)}<b>${esc(value)}</b>${metrics[k]}</button>`;
      });
    const nearby = priority
      ? [...active, ...this.local.filter((r) => !active.includes(r))]
      : [...urgent, ...plans];
    const blocks = {
      storage: this.hero(main, d.city),
      supply: d.city ? this.status() : this.municipal(),
      household: this.supplyCard(),
      reserve: this.snapshot(),
      places: this.views.includes("work")
        ? this.placesPanel(this.watchMap)
        : "",
      stats: stats.length
        ? `<div class="stats" style="--columns:${stats.length}">${stats.join("")}</div>`
        : "",
      nearby: d.city
        ? `<div class="line heading"><strong>Near you</strong>${this.views.includes("map") ? '<button class="link" data-a="tab:map">Open map</button>' : ""}</div>
      <div class="areas">${icon("pin", 15)} ${esc([...d.suburbs, d.radius ? d.radius + " km from home" : ""].filter(Boolean).join(" · ").toLowerCase())}</div>
      ${this.list(nearby.slice(0, 3), !f.unplanned || !f.planned, "No open notices for your areas")}`
        : "",
      province: d.city
        ? `<button class="line panel province" ${this.views.includes("dams") ? 'data-a="regional"' : "disabled"}>${icon("dams")}<span>${esc(d.provinceName)} dams<small>Weekly · ${date(f.province?.date)}</small></span><strong>${pct(f.province?.percent)}</strong>${this.views.includes("dams") ? icon("arrow", 16) : ""}</button>`
        : `<div class="panel"><strong>Provincial coverage</strong><p>Weekly storage and threshold alerts for ${esc(d.provinceName)}. Add watch locations for municipal bulletins where available.</p></div>` +
          this.reservoirs(main?.dams.slice(0, 4)) +
          (this.views.includes("dams")
            ? '<button class="link" data-a="tab:dams">All reported dams</button>'
            : ""),
    };
    const order = visibleKeys(this.c, "sections");
    if (priority) {
      const first = [
        ...(this.lowSupply || this.data.leaks?.alarm ? ["household"] : []),
        ...(d.city && active.length ? ["supply", "nearby"] : []),
      ];
      const rank = (k) => (first.includes(k) ? first.indexOf(k) : first.length);
      order.sort((a, b) => rank(a) - rank(b));
    }
    return (
      order.map((k) => blocks[k]).join("") ||
      '<div class="panel">Choose overview sections in the card editor.</div>'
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
              const late = !r.planned && pastEstimate(r, this.now);
              return `<div class="item ${late ? "overdue" : r.planned ? "blue" : "amber"} ${active ? "active" : ""}">
<button class="row" data-a="item:${r.id}" aria-expanded="${active}"><span class="badge">${icon(late ? "clock" : r.planned ? "work" : "alert")}</span>
<span><b>${esc(r.area || r.title)}</b><small>${esc(r.area ? r.title : r.location)}${late && r.status ? " · " + esc(r.status) : ""}</small></span>
<span class="right">${late ? `<b class="late-time">Overdue ${esc(late)}</b>` : esc(r.planned ? countdown(r.start) : r.status)}<small>${r.planned ? date(r.start, true) : r.end ? "Est. " + date(r.end, true) : "No forecast"}</small></span>${icon("arrow", 15)}</button>
${
  active
    ? `<div class="detail">#${r.id} · ${esc(r.status)} · ${esc(r.location)}<p>${esc(r.detail)}</p>
${r.planned ? this.planPanel(this.data.plans?.find((p) => p.id === r.id)) : ""}${this.tracker(r)}<p>Start ${date(r.start, true)} · Estimated end ${date(r.end, true)} SAST</p>
<div class="areas">${esc(r.suburbs.join(" · ").toLowerCase())} ${r.distance == null ? "" : " · " + r.distance.toFixed(1) + " km from home"}</div>
<div class="actions"><button data-a="phone:${r.id}">${icon("bell", 16)} ${this.data.following.includes(String(r.id)) ? "Following" : "Follow"}</button>
${this.views.includes("map") && this.tab !== "map" && r.rings.length ? `<button data-a="locate:${r.id}">${icon("map", 16)} Locate</button>` : ""}</div></div>`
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
    const map = this.tab === "map",
      regional = this.regionalMap || !this.data.city;
    let rows = (this.wide ? this.all : this.local).filter(
      (r) => map || r.planned,
    );
    if (map && this.placeName)
      rows = rows.filter(
        (r) =>
          r.area.toUpperCase() === this.placeName ||
          r.suburbs.some((s) => s.toUpperCase() === this.placeName),
      );
    const chosen = rows.find((r) => r.id === this.selected);
    if (map && chosen) rows = [chosen, ...rows.filter((r) => r !== chosen)];
    const header = `<div class="line heading map-heading"><strong>${map ? "Water map" : "Planned work · " + rows.length}</strong>
    ${this.data.city ? `<button class="pill" data-a="scope">${this.wide ? "Near me" : "Show citywide"}</button>` : ""}
    ${
      map
        ? `<button data-a="reset" title="Reset view" aria-label="Reset view">${icon("reset")}</button>
    <button data-a="fullscreen" title="${this.fullMap ? "Exit full screen" : "Full screen"}" aria-label="${this.fullMap ? "Exit full screen" : "Full screen"}">${icon(this.fullMap ? "close" : "expand")}</button>`
        : ""
    }</div>`;
    const search =
      map && this.data.city
        ? `<div class="map-search">${icon("search", 16)}
      <input type="search" aria-label="Find a Cape Town suburb" placeholder="Find a Cape Town suburb" autocomplete="off">
      ${this.placeName ? `<button data-a="reset" class="link" aria-label="Clear suburb">${esc(this.placeName)} ${icon("close", 14)}</button>` : ""}
      <div class="matches" aria-live="polite"></div></div>`
        : "";
    const eventList = this.data.city
      ? `<p>${this.placeName ? esc(this.placeName) : this.wide ? "Across Cape Town" : "Your areas"} · ${map ? "Open a pin or notice for details." : "Start times in SAST. Schedules may change."}</p>` +
        this.list(
          rows,
          !this.f.planned || (map && !this.f.unplanned),
          "No matching notices",
        )
      : "";
    if (!map) return header + eventList;
    const dams = regional
      ? this.f.province?.dams || []
      : Object.entries(this.data.sites || {}).map(([name, point]) => ({
          ...this.f.storage?.dams.find((v) => v.name === name),
          name,
          point,
        }));
    const active = dams.find((v) => v.station === this.station && this.station);
    const nav = this.data.city
      ? `<div class="chips layers">
    ${["City & six dams", "City close-up", this.data.provinceName].map((t, i) => `<button class="pill" data-a="layer:${i}" aria-pressed="${regional ? i === 2 : i === (this.closeUp ? 1 : 0)}">${esc(t)}</button>`).join("")}</div>`
      : "";
    return (
      '<section class="map-stage">' +
      header +
      search +
      nav +
      this.map(rows, chosen, dams, regional) +
      '</section><aside class="map-details">' +
      (this.views.includes("work") && !this.fullMap
        ? this.placesPanel(this.watchMap)
        : "") +
      (active
        ? this.reservoirs([active])
        : this.dam
          ? this.rain(this.dam)
          : "") +
      (regional && !this.f.province
        ? '<div class="warning">Provincial dam data unavailable</div>'
        : "") +
      eventList +
      (regional
        ? `<div class="line heading"><strong>${esc(this.data.provinceName)} · ${dams.length}</strong><small>${date(this.f.province?.date)}</small></div><div class="stationlist">${dams.map((v, i) => `<button class="line" data-a="station:${i}" ${v.point ? "" : "disabled"}><span>${esc(v.name)}<small>${esc(v.station)} ${v.point ? "" : "· Unmapped"}</small></span><b>${pct(v.percent)}</b></button>`).join("")}</div>`
        : "") +
      "</aside>"
    );
  }
  map(rows, chosen, dams, regional) {
    const home = this.data.home,
      mid = regional ? [25, -29] : [18.78, -33.85],
      km = regional ? 97.25 : 92.35,
      span = regional ? 2300 : 156;
    let view = this.closeUp ? [18.60433, -33.97403] : [18.78, -33.76],
      scale = this.closeUp ? 7.1 : 4.2;
    if (regional) {
      const points = dams.filter((v) => v.point).map((v) => v.point);
      if (this.data.city) points.push([18.25, -34.35], [18.88, -33.65]);
      if (points.length) {
        const extent = (i) => {
          const a = points.map((p) => p[i]);
          return [Math.min(...a), Math.max(...a)];
        };
        const [left, right] = extent(0),
          [south, north] = extent(1);
        scale = Math.min(
          520 / Math.max(20, (right - left) * km),
          320 / Math.max(20, (north - south) * 111.195),
        );
        view = [(left + right) / 2, (north + south) / 2];
      } else {
        view = mid;
        scale = 0.28;
      }
    }
    if (!regional && !this.wide) {
      const points = [
        home,
        ...this.data.suburbs.map((k) => this.suburbs?.[k]),
        ...rows.map(center),
      ].filter(Boolean);
      if (points.length) {
        const xs = points.map((p) => p[0]),
          ys = points.map((p) => p[1]);
        const dx = Math.max(...xs) - Math.min(...xs),
          dy = Math.max(...ys) - Math.min(...ys);
        view = [Math.min(...xs) + dx / 2, Math.min(...ys) + dy / 2];
        scale = Math.max(
          4.2,
          Math.min(24, 500 / (dx * km), 340 / (dy * 111.195)),
        );
      }
    }
    const height =
      this.fullMap && window.innerWidth < 700
        ? Math.max(
            480,
            Math.min(
              820,
              Math.floor(
                ((window.innerHeight - 324) * 640) /
                  Math.max(280, window.innerWidth - 20),
              ),
            ),
          )
        : 480;
    let [x, y] =
      this.focusPoint ||
      center(chosen) ||
      this.suburbs?.[this.placeName] ||
      view;
    const s = Math.max(scale, height / span) * this.zoom;
    this.scale = s;
    this.km = km;
    const limitX = Math.max(0, span / 2 - 320 / s) / km,
      limitY = Math.max(0, span / 2 - height / 2 / s) / 111.195;
    x = Math.max(mid[0] - limitX, Math.min(mid[0] + limitX, x));
    y = Math.max(mid[1] - limitY, Math.min(mid[1] + limitY, y));
    this.mapCenter = [x, y];
    const xy = ([a, b]) => [
      320 + (a - x) * km * s,
      height / 2 - (b - y) * 111.195 * s,
    ];
    const visible = ([a, b]) => a >= 0 && b >= 0 && a <= 640 && b <= height;
    const boxes = [
        [568, height - 178, 640, height],
        [0, 0, 146, 44],
      ],
      pins = [],
      tags = [],
      lines = [];
    function place(a, b, w, h, offsets, connect = false) {
      for (let [dx, dy] of offsets) {
        const u = a + dx,
          v = b + dy,
          L = u - w / 2,
          R = u + w / 2,
          T = v - h / 2,
          B = v + h / 2;
        if (
          L < 3 ||
          T < 3 ||
          R > 637 ||
          B > height - 3 ||
          boxes.some(([l, t, r, b]) => l < R && r > L && t < B && b > T)
        )
          continue;
        if (connect) {
          // Keep the leader clear of other pins and labels, then reserve its path.
          const length = Math.hypot(dx, dy),
            path = [];
          for (let d = 14; d < length; d += 4) {
            const x = a + (d * dx) / length,
              y = b + (d * dy) / length;
            if (x > L && x < R && y > T && y < B) break;
            path.push([x - 2, y - 2, x + 2, y + 2]);
          }
          if (
            path.some(([x1, y1, x2, y2]) =>
              boxes.some(
                ([l, t, r, bottom]) =>
                  !(l <= a && a <= r && t <= b && b <= bottom) &&
                  l < x2 &&
                  r > x1 &&
                  t < y2 &&
                  bottom > y1,
              ),
            )
          )
            continue;
          boxes.push(...path);
        }
        boxes.push([L, T, R, B]);
        return [u, v];
      }
      return null;
    }
    const offsets = [[0, 0]];
    for (let r = 27; r < 190; r += 25)
      for (let a = 0; a < 6.27; a += 24 / r)
        offsets.push([Math.cos(a) * r, Math.sin(a) * r]);
    if (!this.hiddenPins.has("home") && home && visible(xy(home))) {
      const [a, b] = xy(home);
      boxes.push([a - 14, b - 14, a + 14, b + 14]);
      pins.push(
        `<g class="homepin" transform="translate(${a} ${b})"><circle r="14" fill="#062238" stroke="#7effde" stroke-width="1.6"/><path d="M0 -8 9 0H6V7H-6V0H-9Z" fill="#86ffe8"/></g>`,
      );
    }
    if (this.placeName && this.suburbs?.[this.placeName]) {
      const [a, b] = xy(this.suburbs[this.placeName]);
      boxes.push([a - 13, b - 13, a + 13, b + 13]);
      pins.push(
        `<g class="suburb-pin" transform="translate(${a} ${b})"><title>${esc(this.placeName)}</title><circle r="10" fill="#272054" stroke="white" stroke-width="2"/><circle r="5" fill="#c7afff"/></g>`,
      );
    }
    const marker = (p, action, title, shape) => {
      const [a, b] = xy(p);
      if (!visible([a, b])) return null;
      const [u, v] = place(a, b, 26, 26, offsets) || [a, b];
      if (u !== a || v !== b)
        lines.push(
          `<path d="M${a} ${b}L${u} ${v}" stroke="#c0e1f7" opacity=".62"/><circle cx="${a}" cy="${b}" r="2.2" fill="white"/>`,
        );
      pins.push(
        `<g class="pin ${action.startsWith("dam:") ? "damdot" : ""}" role="button" aria-label="${esc(title)}" tabindex="0" data-a="${action}" transform="translate(${u} ${v})"><title>${esc(title)}</title><circle r="13" fill="transparent"/>${shape}</g>`,
      );
      return [u, v];
    };
    const labels = [];
    dams.forEach((v, i) => {
      if (!v.point || this.hiddenPins.has("dams")) return;
      const action = (regional ? "station:" : "dam:") + i,
        title = v.name + " · " + pct(v.percent);
      const hit = marker(
        v.point,
        action,
        title,
        `<circle r="11" fill="#0e3740" stroke="#42e0c7" stroke-width="1.4"/><path d="M0 -8Q-12 7 0 7Q12 7 0 -8" fill="${this.dam === v.name || (this.station && this.station === v.station) ? "white" : "#63ffdc"}"/>`,
      );
      if (hit) labels.push([hit, v, action]);
    });
    const bounds = [],
      overruns = [];
    for (const r of rows) {
      const p = center(r);
      if (!p || this.hiddenPins.has(r.planned ? "planned" : "incidents"))
        continue;
      const late = !r.planned && pastEstimate(r, this.now);
      const color = late ? "#ff707c" : r.planned ? "#81caff" : "#ffc071";
      bounds.push(
        `<path fill="${color}" fill-rule="evenodd" fill-opacity=".2" stroke="${color}" stroke-width="1.8" d="${r.rings.map((ring) => "M" + ring.map(xy).join(" ") + "Z").join("")}" data-a="item:${r.id}"/>`,
      );
      const action = "item:" + r.id;
      const hit = marker(
        p,
        action,
        r.area + " · " + r.title + (late ? " · Overdue " + late : ""),
        late
          ? `<circle class="late-clock" r="11.5" fill="${color}" stroke="${chosen === r ? "white" : "#471823"}" stroke-width="2"/><path d="M0 -6V0L4 3" fill="none" stroke="#340d1a" stroke-linecap="round" stroke-width="2.4"/>`
          : `<circle r="10.5" fill="${color}" stroke="${chosen === r ? "white" : "#0c2030"}" stroke-width="2"/>${r.planned ? '<path fill="none" stroke="#113757" stroke-width="2" d="M-5 -4H5V5H-5ZM-5 -1H5M-3 -6V-3M3 -6V-3"/>' : '<path d="M0 -5V1M0 4V4.5" stroke="#402811" stroke-linecap="round" stroke-width="2.5"/>'}`,
      );
      if (hit && late) overruns.push({ hit, late, action });
    }
    for (const [[a, b], v, action] of labels) {
      const wide = !regional || this.zoom >= 3;
      const w = wide ? Math.max(90, v.name.length * 7.7 + 16) : 62,
        h = wide ? 42 : 24;
      let pos = place(a, b, w + 4, h + 4, [
        [w / 2 + 17, 0],
        [-w / 2 - 17, 0],
        [0, h / 2 + 18],
        [0, -h / 2 - 18],
        [w / 2 + 12, -32],
        [-w / 2 - 12, 32],
        [w / 2 + 12, 32],
        [-w / 2 - 12, -32],
      ]);
      if (!pos && !regional) {
        pos = place(a, b, w + 4, h + 4, offsets);
        if (pos)
          lines.push(
            `<path d="M${a} ${b}L${pos.join(" ")}" stroke="#7bcecc" stroke-width="1.4"/>`,
          );
      }
      if (!pos) continue;
      const [u, vv] = pos;
      tags.push(
        `<g data-a="${action}" transform="translate(${u} ${vv})"><rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" rx="8" fill="#071d30" fill-opacity=".94" stroke="#317278"/>${wide ? `<text class="mapname" y="-4">${esc(v.name)}</text>` : ""}<text class="mapval" y="${wide ? 13 : 5}">${pct(v.percent)}</text></g>`,
      );
    }
    // Reserve room for all pins and dam levels before placing optional time labels.
    for (const {
      hit: [a, b],
      late,
      action,
    } of overruns) {
      const w = 22 + late.length * 8,
        h = 23,
        dx = w / 2 + 16;
      const candidates = [
        [-dx, 0],
        [dx, 0],
        [0, 28],
        [0, -28],
        [-dx, 17],
        [dx, 17],
        [-dx, -17],
        [dx, -17],
      ];
      const pos =
        place(a, b, w + 3, h + 3, candidates, true) ||
        place(
          a,
          b,
          w + 3,
          h + 3,
          offsets.filter(([x, y]) => Math.hypot(x, y) < 130),
          true,
        );
      if (!pos) continue;
      const [u, v] = pos;
      lines.push(
        `<path d="M${a} ${b}L${u} ${v}" stroke="#ff98a2" stroke-width="1.6"/>`,
      );
      tags.push(
        `<g class="late-label" data-a="${action}" transform="translate(${u} ${v})"><rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" rx="7" fill="#401727" stroke="#ff8290"/><text y="5">${late.startsWith("<") ? "" : "+"}${esc(late)}</text></g>`,
      );
    }
    const towns = regional
      ? [
          ["Cape Town", 18.42, -33.93],
          ["Gqeberha", 25.6, -33.95],
          ["Johannesburg", 28.05, -26.2],
          ["Pretoria", 28.19, -25.75],
          ["Durban", 31.02, -29.86],
          ["Polokwane", 29.46, -23.9],
          ["Bloemfontein", 26.2, -29.1],
          ["Mahikeng", 25.64, -25.86],
          ["Kimberley", 24.76, -28.74],
          ["Mbombela", 30.98, -25.47],
          ["George", 22.46, -33.96],
          ["Worcester", 19.44, -33.64],
          ["Ceres", 19.31, -33.36],
          ["East London", 27.91, -33.02],
        ]
      : [
          ["Cape Town", 18.42, -33.93],
          ["Bellville", 18.63, -33.9],
          ["Durbanville", 18.65, -33.83],
          ["Table View", 18.49, -33.82],
          ["Somerset West", 18.84, -34.08],
          ["Muizenberg", 18.47, -34.11],
          ["Mitchells Plain", 18.62, -34.05],
          ["False Bay", 18.65, -34.19],
          ["Paarl", 18.96, -33.73],
          ["Wellington", 19.01, -33.64],
        ];
    for (const [label, lon, lat] of towns) {
      const [a, b] = xy([lon, lat]);
      if (!visible([a, b])) continue;
      const pos = place(a, b, label.length * 8 + 8, 18, [
        [0, 0],
        [0, 22],
        [0, -22],
        [-37, 0],
        [37, 0],
        [-64, -5],
        [-65, 18],
        [65, 18],
      ]);
      if (pos)
        tags.push(`<text transform="translate(${pos})" y="5">${label}</text>`);
    }
    const unmapped =
      rows.filter((r) => !center(r)).length +
      dams.filter((v) => !v.point).length;
    const layers = [
      ["dams", "drop", dams.filter((v) => v.point).length],
      ...(this.data.city
        ? [
            [
              "incidents",
              "alert",
              rows.filter((r) => !r.planned && center(r)).length,
            ],
            [
              "planned",
              "work",
              rows.filter((r) => r.planned && center(r)).length,
            ],
          ]
        : []),
      ...(home ? [["home", "home", null]] : []),
    ];
    const toggles = `<div role="group" aria-label="Map layers" class="pinbar">${layers.map(([k, ic, count]) => `<button data-a="pins:${k}" class="filter ${k === "planned" ? "blue" : k === "incidents" ? "amber" : ""}" aria-pressed="${!this.hiddenPins.has(k)}" aria-label="${pinLabels[k]}" title="Toggle ${pinLabels[k].toLowerCase()}">${icon(ic, 16)}<span>${k === "planned" ? "Planned" : pinLabels[k]}</span>${count == null ? "" : `<b>${count}</b>`}<i>${this.hiddenPins.has(k) ? "" : icon("check", 12)}</i></button>`).join("")}</div>`;
    const key = overruns.length
      ? `<div class="late-key">${icon("clock", 15)} <b>${overruns.length} overdue</b> · Time past estimated end</div>`
      : "";
    return `${toggles}${key}<div class="map"><svg viewBox="0 0 640 ${height}" aria-label="Water service areas and dams"><g>
    <image href="${regional ? `${root}za.webp` : `${root}cape.webp`}" x="${xy(mid)[0] - (span / 2) * s}" y="${xy(mid)[1] - (span / 2) * s}" width="${span * s}" height="${span * s}"/>
    ${bounds.join("")}${lines.join("")}${tags.join("")}${pins.join("")}</g></svg>
    <div class="bearing">↑ N &nbsp; · &nbsp; ${regional ? "DWS WEEKLY" : "CAPE TOWN"}</div><div class="zoom"><button data-a="zoom:1.8" aria-label="Zoom in">+</button><button data-a="zoom:0.55" aria-label="Zoom out">−</button><button data-a="zoom:reset" aria-label="Reset zoom">${icon("target")}</button></div></div>
    <div class="map-note"><small>${layers.every(([key]) => this.hiddenPins.has(key)) ? "All layers hidden · Tap a layer to show pins" : unmapped ? unmapped + " unmapped · See list below" : "Tap layers to filter pins"} · Drag to pan</small><small>Mapzen / USGS / NOAA</small></div>`;
  }
  reservoirs(dams) {
    return `<div class="dams">${(dams || [])
      .map((v) => {
        const weekly = "lastWeek" in v || v.station;
        const previous =
          v.date && weekly && isFinite(Date.parse(v.date))
            ? date(new Date(Date.parse(v.date) - 604800000).toISOString())
            : "Previous week";
        const delta =
          v.lastWeek == null
            ? null
            : Number((v.percent - v.lastWeek).toFixed(1));
        return `<div class="reservoir ${weekly ? "weekly" : ""}">${gauge(v.percent)}<span><strong>${esc(v.name)}</strong>
      ${weekly ? `<small>${esc(v.river)} ${v.station ? `· <a target="_blank" rel="noopener" href="https://www.dws.gov.za/Hydrology/Weekly/percentile.aspx?station=${encodeURIComponent(v.station)}">${esc(v.station)} ↗</a>${v.approx ? " · Approx. site" : ""}` : ""}</small>` : ""}
      <b>${pct(v.percent)}</b>
      <small>${weekly ? (v.latest ? "Latest available · report " : "Report ") : ""}${date(v.date)}</small>
      ${
        weekly
          ? `<div class="weeklyChange ${delta > 0 ? "up" : delta < 0 ? "down" : ""}">${delta == null ? "No weekly comparison" : delta === 0 ? "Unchanged" : (delta > 0 ? "↑ +" : "↓ ") + delta.toFixed(1) + " pp"}${delta != null ? " vs last week" : ""}</div>
      <small>${previous} · ${pct(v.lastWeek)}</small>`
          : ""
      }
      <small>Last year · ${pct(v.lastYearPercent)}</small>
      ${v.alternates?.length ? `<details class="source-note"><summary>Other DWS readings (${v.alternates.length})</summary>${v.alternates.map((a) => `<p>${esc(a.station || "Unknown station")} · ${pct(a.percent)}${a.latest ? " (latest available)" : ""}<br>Previous week · ${pct(a.lastWeek)}<br>Last year · ${pct(a.lastYearPercent)}</p>`).join("")}</details>` : ""}</span></div>`;
      })
      .join("")}</div>`;
  }
  storageOutlook(city, report) {
    const data = this.data.outlook?.[city ? "storage" : "province"];
    if (!report) return "";
    if (!data?.points?.length)
      return `<div class="panel"><strong>Storage outlook</strong><p>${city ? "Waiting for recent dam history." : "Collecting weekly provincial reports locally."} Projections need at least four readings spanning 24 days.${!city && data?.needed ? " Allow about " + data.needed + " more days." : ""}</p></div>`;
    const { points, recent, weekly, threshold, crossing } = data;
    const levels = [
      ...recent.map((r) => r[1]),
      ...points.flatMap((p) => [p.low, p.high]),
    ];
    const low = Math.max(0, Math.floor(Math.min(...levels) - 2)),
      high = Math.ceil(Math.max(...levels) + 2);
    const xy = (days, value) => [
      5 + (590 * (days + 32)) / 122,
      120 - (106 * (value - low)) / (high - low),
    ];
    const start = xy(0, report.percent);
    const line = (key) => points.map((p) => xy(p.days, p[key]));
    const band = [start, ...line("high"), ...line("low").reverse()];
    const years = Math.min(...points.map((p) => p.years));
    const change = (weekly > 0 ? "+" : "") + weekly.toFixed(2);
    return `<div class="panel outlook">
      <div class="line"><strong>Storage outlook</strong><b>${change} pp/week</b></div>
      <div class="trace-key"><span>Observed</span><span>Projected</span><span>Range</span></div>
      <div class="trace"><div><small>${high}%</small><small>${low}%</small></div>
      <svg viewBox="0 0 600 132" preserveAspectRatio="none" role="img" aria-label="Recent levels and projected storage range over 90 days">
      <path d="M0 14H600M0 67H600M0 120H600" stroke="var(--edge)" stroke-dasharray="4 5"/>
      <polygon points="${band.join(" ")}" fill="var(--aqua)" fill-opacity=".15"/>
      <path d="M${start[0]} 4V126" stroke="var(--mute)" stroke-dasharray="3 4"/>
      <polyline points="${recent.map((r) => xy(...r)).join(" ")}" fill="none" stroke="var(--ink)" stroke-width="2.5" vector-effect="non-scaling-stroke"/>
      <polyline points="${[start, ...line("percent")].join(" ")}" fill="none" stroke="var(--aqua)" stroke-dasharray="6 5" stroke-width="2" vector-effect="non-scaling-stroke"/>
      ${[start, ...line("percent")].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="4" fill="var(--aqua)"/>`).join("")}
      </svg></div>
      <div class="forecast-grid">${points.map((p) => `<div><small>${p.days} days</small><b>${pct(p.percent)}</b><small>${p.low.toFixed(1)}–${p.high.toFixed(1)}%</small></div>`).join("")}</div>
      <p>${report.percent <= threshold ? `Already at or below the ${threshold}% threshold.` : crossing != null ? `Projected to reach ${threshold}% about ${crossing} days after the report.` : `Projection stays above ${threshold}% for 90 days.`}</p>
      <details class="source-note"><summary>${years >= 2 ? "Seasonal estimate" : "Recent trend estimate"} · ${date(data.asOf)}</summary>
      <p>Days run from the report date. Recent pace uses the last 32 days. Each horizon with at least two comparable years blends that pace with the median seasonal change. Comparable years for 30 / 60 / 90 days: ${points.map((p) => p.years).join(" / ")}.</p>
      <p>The shaded range covers flat storage, current pace and available historical changes. It is a scenario range, not a probability interval. Rainfall, demand and releases may change the result.</p></details></div>`;
  }
  dams() {
    let city = this.data.city && !this.province,
      report = city ? this.f.storage : this.f.province;
    return (
      (this.data.city
        ? `<div class="line heading"><strong>${city ? "Cape Town" : esc(this.data.provinceName)}</strong><button class="pill" data-a="province">${city ? "Show province" : "Show city"}</button></div>`
        : "") +
      this.hero(report, city) +
      this.storageOutlook(city, report) +
      (city ? this.damPicker() + chart(this.f.history) : "") +
      `<div class="line heading"><strong>${city ? "Reported dams" : "Dam groups"} · ${report?.dams.length || 0}</strong><small>${city ? "City supply" : "DWS weekly"}</small></div>` +
      (report?.conflicts?.length
        ? `<details class="source-note"><summary>${report.conflicts.length} conflicting Ceres rows excluded</summary><p>DWS identifies Ceres as H1R003. The provincial table also labels ${esc(report.conflicts.join(", "))} as Ceres. The provincial total is shown as published.</p></details>`
        : "") +
      this.reservoirs(report?.dams.slice(0, this.limit || 8)) +
      (report?.dams.length > (this.limit || 8)
        ? '<button class="link" data-a="more">Show more dams</button>'
        : "") +
      (report?.dams.some((r) => r.latest)
        ? "<p>Latest available readings may predate the report.</p>"
        : "")
    );
  }
  consumption() {
    const c = this.data.consumption;
    if (!c)
      return `<details class="panel source-note"><summary>Track consumption over time</summary><p>Choose a daily or cumulative meter under Water Watch ZA → Configure to start local history. A card-only sensor displays the current value.</p></details>`;
    const period = this.period || "week";
    const modes = {
      week: "7 days",
      daily: "30 days",
      weekly: "Weeks",
      monthly: "Months",
    };
    const series = period === "week" ? c.daily.slice(-7) : c[period];
    const litres = (v) =>
      v == null ? "—" : Number(v.toFixed(1)).toLocaleString("en-ZA") + " L";
    const label = (when) =>
      new Date(when).toLocaleDateString("en-GB", {
        month: "short",
        ...(period === "monthly" ? { year: "numeric" } : { day: "numeric" }),
        timeZone: "UTC",
      });
    const upper = Math.max(1, ...series.map((r) => r[1] || 0));
    const index = series.findIndex((r) => r[0] === this.selectedPeriod);
    const active = index < 0 ? series.length - 1 : index;
    const [stamp, v, count, total] = series[active];
    const previous = series[active - 1];
    const change =
      v != null &&
      count === total &&
      active !== series.length - 1 &&
      previous?.[1] > 0 &&
      previous[2] === previous[3]
        ? (100 * (v - previous[1])) / previous[1]
        : null;
    const target = c.target > 0 && c.current != null;
    const avg = c.daily.slice(-8, -1).filter((r) => r[2] === 1);
    const average =
      avg.length === 7
        ? avg.reduce((sum, r) => sum + r[1], 0) / avg.length
        : null;
    return `<section class="panel consumption">
      <div class="line"><strong>Consumption</strong><small>Litres · SAST</small></div>
      <div class="usage-today"><b>${litres(c.current)}</b><span>${c.current == null ? "Meter unavailable" : "today"}</span>${target ? `<small>${Math.round((c.current / c.target) * 100)}% of ${litres(c.target)}</small>` : ""}</div>
      ${target ? `<div class="meter ${c.current > c.target ? "above" : ""}"><i style="width:${bound((c.current / c.target) * 100)}%"></i></div>` : ""}
      <div class="chips periods">${Object.entries(modes)
        .map(
          ([key, name]) =>
            `<button class="pill" data-a="period:${key}" aria-pressed="${period === key}">${name}</button>`,
        )
        .join("")}</div>
      <div class="volume-chart" role="group" aria-label="Select a bar for consumption details">
        ${series.map(([day, n, recorded, size], i) => `<button data-a="usage:${day}" aria-label="${label(day)} · ${n == null ? "No readings" : litres(n)}" aria-pressed="${active === i}" class="${n == null ? "gap" : recorded < size ? "partial" : ""}"><i style="height:${n == null ? 3 : Math.max(2, (100 * n) / upper)}%"></i></button>`).join("")}</div>
      <div class="line"><small>${label(series[0][0])}</small><small>${label(series.at(-1)[0])}</small></div>
      <div class="usage-detail" aria-live="polite"><b>${period === "weekly" ? "Week of " : ""}${label(stamp)} · ${v == null ? "No readings" : litres(v)}</b>
      <small>${v == null ? "Missing days are excluded." : count < total ? "Partial period · " + count + " of " + total + " days covered" : active === series.length - 1 ? "Current period so far" : change == null ? "Recorded volume" : (change > 0 ? "+" : "") + change.toFixed(1) + "% vs previous period"}</small></div>
      <div class="usage-summary">
      <div><small>7-day average</small><b>${litres(average)}</b></div>
      <div><small>This month</small><b>${litres(c.monthly.at(-1)[1])}</b></div>
      <div><small>Month estimate</small><b>${litres(c.estimate)}</b></div></div>
      <small>Tap a bar for details. Stripes mark partial periods. ${c.estimate == null ? "A monthly estimate needs seven full days and coverage this month." : "Estimate based on the last seven complete days."}</small>
    </section>`;
  }
  planPanel(plan) {
    const r = this.data.reserves;
    if (!plan || !r) return "";
    const advice =
      plan.shortfall == null
        ? "Check tank readings and daily use"
        : plan.overCapacity
          ? `Short by ${lit(plan.shortfall)} · exceeds tank capacity`
          : plan.shortfall
            ? `Refill ${lit(plan.shortfall)} before work`
            : "Reserve looks sufficient";
    return `<section class="panel readiness">
    <div class="line"><strong>Outage planning</strong>${icon("work")}</div>
    <p>${esc(plan.area)} · ${date(plan.start, true)} – ${date(plan.end, true)} SAST</p>
    <div class="facts"><span><small>Use · ${plan.hours} h</small>${lit(plan.demand)}</span><span><small>Keep aside</small>${lit(r.emergency)}</span><span><small>Available</small>${lit(r.available)}</span></div>
    <b class="${plan.shortfall === 0 ? "good" : "attention"}">${advice}</b>
    <small>Assumes a full interruption for the remaining work window. Recheck levels before work starts.</small>
    </section>`;
  }
  tankPanel() {
    const r = this.data.reserves;
    if (!r)
      return (
        this.reserve() +
        "<p>For shared tanks, refill history and outage planning, open Water Watch ZA → Configure and set the number of shared tanks.</p>"
      );
    const plan = this.data.city ? this.data.plans?.[0] : null;
    const item = (t, i) => {
      const h = t.history;
      const points = h.map(([ts, p]) => [
        ((ts - h[0][0]) / Math.max(1, h.at(-1)[0] - h[0][0])) * 288 + 4,
        60 - p * 0.56,
      ]);
      const path = points
        .map(
          ([x, y], j) =>
            (!j || h[j][0] - h[j - 1][0] > 7200 ? "M" : "L") + x + "," + y,
        )
        .join(" ");
      const open = this.tankIndex === i;
      const fills = t.fills;
      return `<div class="panel vessel">
        <button class="tank-info" data-a="tanklog:${i}" aria-expanded="${open}">
        ${t.percent == null ? icon("alert", 32) : gauge(t.percent)}
        <span><b>${esc(t.name)}</b><small>${lit(t.litres)} of ${lit(t.capacity)}</small>
        <small>${t.included ? "Household" : "Excluded from reserve"} · ${fills.length} refill${fills.length === 1 ? "" : "s"}</small></span>
        <span><b class="${t.status === "Normal" ? "good" : "attention"}">${pct(t.percent)}</b><small>${esc(t.error || t.status)}</small></span>${icon("arrow", 15)}</button>
        ${
          open
            ? `<div class="tank-log"><div class="line"><b>Level history</b><small>Up to 30 days</small></div>
          ${
            h.length > 1
              ? `<svg viewBox="0 0 296 64" preserveAspectRatio="none" role="img" aria-label="Hourly percentage level"><path d="M4 4H292M4 32H292M4 60H292" fill="none" stroke="var(--edge)"/><path d="${path}" stroke="var(--aqua)" stroke-width="2" fill="none" vector-effect="non-scaling-stroke"/></svg>
            <div class="line"><small>${stampDate(h[0][0])} · ${pct(h[0][1])}</small><small>${stampDate(h.at(-1)[0])} · ${pct(h.at(-1)[1])}</small></div>`
              : "<p>Waiting for hourly readings.</p>"
          }
          <p>Estimated refills · ${lit(fills.reduce((sum, f) => sum + f[1], 0))} in the past 30 days</p>
          <div class="scroll-events">${[...fills]
            .reverse()
            .map(
              ([ts, n]) =>
                `<div class="line"><small>${stampDate(ts)}</small><b>+${lit(n)}</b></div>`,
            )
            .join("")}</div>
          </div>`
            : ""
        }</div>`;
    };
    return `<section class="panel storage-total">
    <div class="line"><strong>Combined storage</strong><b>${pct(r.percent)}</b></div>
    <div class="big-reading">${lit(r.litres)} <small>of ${lit(r.capacity)}</small></div>
    ${r.litres == null ? "<p>Combined total unavailable. Check individual tanks below.</p>" : `<div class="meter"><i style="width:${bound(r.percent)}%"></i></div>`}
    <div class="facts"><span><small>Household</small>${lit(r.available)}</span><span><small>Keep aside</small>${lit(r.emergency)}</span><span><small>Remaining</small>${r.days == null ? "—" : r.days + " days"}</span></div>
    <small>${r.rate ? `At ${lit(r.rate)}/day · ${r.measured ? "7-day average" : "Typical use"} · excludes emergency reserve` : "Set typical use or collect seven full days of consumption."}</small>
    </section>${this.planPanel(plan)}
    <div class="line heading"><strong>Your tanks</strong><small>Tap for history</small></div>
    ${r.tanks.map(item).join("")}`;
  }
  billingPanel() {
    const b = this.data.billing;
    if (!b)
      return '<div class="panel"><strong>Estimate your water bill</strong><p>Under Water Watch ZA → Configure, enable Consumption and billing, select your meter and enter the rates on your municipal bill.</p></div>';
    const balance = b.budget - (b.projected ?? b.total);
    const rows = [
      ["Water", b.water],
      ["Sanitation", b.sanitation],
      ["Fixed charges", b.fixed],
    ];
    return `<section class="panel costs"><div class="line"><strong>Estimated bill</strong><small>ZAR</small></div>
    <small>${date(b.start)} – ${date(b.end)}</small>
    <div class="big-reading">${rand(b.total)} <small>${lit(b.litres)} recorded</small></div>
    ${b.complete ? "" : '<p class="attention">Partial cycle. Missing readings are excluded.</p>'}
    ${
      b.budget
        ? `<div class="meter"><i style="width:${bound((100 * b.total) / b.budget)}%"></i></div>
    <div class="line"><small>${Math.round((100 * b.total) / b.budget)}% used</small><small>Budget ${rand(b.budget)}</small></div>`
        : ""
    }
    <div class="facts"><span><small>Projected total</small>${rand(b.projected)}</span>
    ${b.budget ? `<span class="${balance < 0 ? "attention" : "good"}"><small>${b.projected != null ? "Projected" : "Current"} ${balance < 0 ? "overrun" : "balance"}</small>${b.complete ? rand(Math.abs(balance)) : "—"}</span>` : ""}</div>
    ${b.projected == null ? "<p>A projection needs the full cycle so far and seven complete previous days.</p>" : ""}
    ${b.savings == null ? "" : `<p>At the current pace, expect to spend ${rand(Math.abs(b.savings))} ${b.savings <= 0 ? "more" : "less"} than using your daily target every day.</p>`}
    </section>
    <section class="panel costs"><strong>Charges so far</strong>
    ${rows.map(([label, v]) => `<div class="line"><span>${label}</span><b>${rand(v)}</b></div>`).join("")}
    <h4>Water tariff · per kL</h4>
    ${b.tiers.map((t, i) => `<div class="line"><span>${t.start}${b.tiers[i + 1] ? " – " + b.tiers[i + 1].start : "+"} kL</span><b>R${t.rate.toFixed(4).replace(/0{1,2}$/, "")}</b></div>`).join("")}
    <p>Estimates use the rates you entered. Your municipality may apply other adjustments.</p></section>`;
  }
  historyRows() {
    const h = this.data.timeline;
    return (
      h?.events.filter(
        (e) => e.end >= h.asOf - (this.windowDays || 30) * 86400,
      ) || []
    );
  }
  exportEvents() {
    const rows = this.historyRows();
    const iso = (n) => new Date(n * 1000).toISOString();
    const header = [
      "Event",
      "Start UTC",
      "Last observed UTC",
      "Seconds",
      "State",
      "Flow litres",
      "City notice",
    ];
    const csv = [
      header,
      ...rows.map((e) => [
        e.reason,
        iso(e.start),
        iso(e.end),
        e.end - e.start,
        e.state,
        e.litres,
        e.notice,
      ]),
    ]
      .map((row) =>
        row
          .map(
            (v) =>
              '"' +
              String(v ?? "")
                .replace(/^[=+@-]/, "'$&")
                .replaceAll('"', '""') +
              '"',
          )
          .join(","),
      )
      .join("\r\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob([csv], { type: "text/csv;charset=utf-8" }),
    );
    link.download = "water-watch-" + (this.windowDays || 30) + "-days.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }
  historyPanel() {
    const h = this.data.timeline;
    if (!h)
      return '<div class="panel"><strong>Household history</strong><p>Enable pressure monitoring or leak watch under Water Watch ZA → Configure to start recording.</p></div>';
    const days = this.windowDays || 30,
      w = h.windows[days],
      events = this.historyRows();
    const dur = (s) => (s > 0 && s < 60 ? "<1m" : elapsed(s / 60));
    const leaks = events.filter((e) => e.kind === "Leak");
    return `<section class="panel reliability"><div class="line"><strong>Supply reliability</strong><small>Household</small></div>
    <div class="chips periods">${[7, 30, 90].map((n) => `<button class="pill" aria-pressed="${days === n}" data-a="window:${n}">${n} days</button>`).join("")}</div>
    <div class="big-reading">${w.reliability == null ? "—" : w.reliability.toFixed(2) + "%"} <small>without sustained low pressure</small></div>
    <small>${dur(w.observed)} monitored · ${dur(w.low)} low · gaps excluded</small>
    <div class="facts"><span><small>Pressure drops</small>${w.count}</span><span><small>Longest</small>${dur(w.longest)}</span><span><small>Average</small>${dur(w.average)}</span></div>
    <small>${leaks.length} possible leaks · ${lit(leaks.reduce((n, e) => n + e.litres, 0))} estimated flow during flagged runs</small>
    </section>
    <section class="panel event-log"><div class="line"><strong>Event history</strong><button class="pill" data-a="csv" ${events.length ? "" : "disabled"}>Export CSV</button></div>
    <small>City notices show overlap only. Times in SAST.</small>
    ${
      events.length
        ? events
            .slice(0, this.logLimit || 10)
            .map(
              (
                e,
              ) => `<div class="log-event">${icon(e.kind === "Leak" ? "drop" : "pulse")}<div><b>${esc(e.reason)}</b><small>${stampDate(e.start)} – ${e.state === "Active" ? "now" : stampDate(e.end)}</small>
    <small>${esc(e.state)}${e.notice ? " · City notice #" + esc(e.notice) : ""}</small>${e.estimatedEnd ? `<small>City estimate · ${date(e.estimatedEnd, true)}</small>` : ""}${e.observedRecovery ? `<small>Confirmed recovery · ${stampDate(e.observedRecovery)}</small>` : ""}</div>
    <div>${dur(e.end - e.start)}${e.litres != null ? `<small>${lit(e.litres)}</small>` : ""}</div></div>`,
            )
            .join("")
        : "<p>No household events recorded in this period.</p>"
    }
    ${events.length > (this.logLimit || 10) ? '<button class="link" data-a="moreevents">Show more events</button>' : ""}
    </section>`;
  }
  healthPanel() {
    const checks = this.data.checks || [];
    const issues = checks.filter((c) => c.error).length;
    return `<div class="panel sensor-checks"><strong>Configuration health</strong>
    <p>${issues ? issues + (issues === 1 ? " sensor warning" : " sensor warnings") : checks.length ? "All linked sensors reporting" : "No shared sensors configured"}</p>
    ${checks.map((c) => `<div class="line entry"><span>${esc(c.name)}<small>${esc(c.entity)}</small></span><span>${esc(c.value)}<small class="${c.error ? "attention" : "good"}">${esc(c.error || "OK")}</small></span></div>`).join("")}
    <small>Change shared sensors under Water Watch ZA → Configure.</small><button class="link" data-a="phone">Notifications and delivery times ${icon("arrow", 14)}</button></div>`;
  }
  garden() {
    const g = this.data.garden;
    const menu = { harvest: "Harvest", zones: "Zones", savings: "Savings" };
    const area =
      this.gardenArea ||
      (g.weather || g.gauge ? "harvest" : g.zones.length ? "zones" : "savings");
    const body =
      area === "zones"
        ? this.zonePanel(g)
        : area === "savings"
          ? this.savingPanel(g.savings)
          : this.harvestPanel(g);
    return `<div class="garden"><div class="line"><strong>Rain &amp; Garden</strong><small>Home · SAST</small></div>
      <div class="chips home-menu" role="group" aria-label="Rain and garden sections">${Object.entries(
        menu,
      )
        .map(
          ([k, label]) =>
            `<button class="pill" data-a="garden:${k}" aria-pressed="${area === k}">${label}</button>`,
        )
        .join("")}</div>
      ${g.error ? `<p class="warning">${esc(g.error)}</p>` : ""}${body}</div>`;
  }
  gardenSetup(text) {
    return `<div class="panel"><strong>Set up Rain &amp; Garden</strong><p>${text} Open Water Watch ZA → Configure → Rain &amp; Garden.</p></div>`;
  }
  rainChart(rows, action, selected, prop, format) {
    const peak = Math.max(1, ...rows.map((d) => d[prop] || 0));
    return `<div class="rg-chart" style="--cols:${rows.length}">${rows
      .map((row, i) => {
        const v = row[prop],
          label = row.date
            ? date(row.date).slice(0, 6).trim()
            : date(row.month + "-01").slice(2, 5);
        return `<button data-a="${action}:${i}" aria-pressed="${i === selected}" aria-label="${label} · ${format(v)}">
        ${rows.length === 7 ? `<b>${v == null ? "—" : Number(v.toFixed(1))}</b>` : ""}
        <span><i style="height:${v == null ? 0 : v === 0 ? 1 : Math.max(4, (100 * v) / peak)}%"></i></span>
        <small>${label}</small></button>`;
      })
      .join("")}</div>`;
  }
  harvestPanel(g) {
    const i = this.rainDay ?? 0,
      d = g.days[i],
      rain = (v) => (v == null ? "—" : Number(v.toFixed(2)) + " mm");
    const valid = g.days.filter((day) => day.mm != null);
    const sum = (k) =>
      valid.length ? valid.reduce((a, b) => a + b[k], 0) : null;
    const heading =
      valid.length === 7
        ? "Next seven days"
        : valid.length + " of 7 days available";
    const chart = g.weather
      ? `<div class="panel rg-sky"><div class="line"><div><small>${heading} · Rainfall</small><strong>${rain(sum("mm"))}</strong></div>
      <div><small>Potential collection</small><strong>${g.roofs.length ? lit(sum("collection")) : "—"}</strong></div></div>
      ${this.rainChart(g.days, "rainDay", i, "mm", rain)}
      <div class="line"><b>${i === 0 ? "Today" : date(d.date)} · ${rain(d.mm)}</b><b>${lit(d.collection)}</b></div>
      <small>Home forecast · ${g.updated ? date(g.updated, true) : "Waiting for weather"} · Tap a day</small>
      </div>`
      : this.gardenSetup(
          "Select a weather entity with daily rainfall amounts.",
        );
    const routes = g.roofs.length
      ? `<div class="panel"><strong>Roof to tank</strong>
      ${g.roofs
        .map(
          (
            r,
          ) => `<div class="rg-route"><div>${icon("home")}<b>${esc(r.name)}</b></div>${icon("arrow", 16)}<div>${icon("drop")}${esc(r.tank || "Estimate only")}</div><b>${lit(r.amounts[i])}</b>
        <small>${r.area} m² · ${r.efficiency}% efficiency · ${lit(r.flush)} first flush</small></div>`,
        )
        .join("")}</div>`
      : g.weather
        ? this.gardenSetup("Add roof sections to estimate collection.")
        : "";
    const history = g.gauge
      ? `<div class="panel"><strong>Rain gauge</strong><p>Daily totals in mm · Today ${rain(g.actual)}</p><div class="rg-week">${g.history.map((h) => `<div><small>${date(h.date).slice(0, 6)}</small><b>${h.mm == null ? "—" : Number(h.mm.toFixed(1))}</b></div>`).join("")}</div></div>`
      : "";
    if (!g.tanks.length) return chart + routes + history;
    const tank = g.tanks[this.rainTank],
      series = tank ? tank.series : g.days,
      cap = tank?.capacity ?? g.tanks.reduce((s, t) => s + t.capacity, 0);
    const selected = series[i];
    const first = (key) =>
      series.findIndex((p) => (key === "level" ? p.level === 0 : p[key] > 0));
    const when = (k) =>
      first(k) < 0
        ? series.some((p) => p.level == null)
          ? "Unknown"
          : "None in 7 days"
        : date(g.days[first(k)].date).slice(0, 6);
    const plot = series.map((p, n) => ({
      ...p,
      date: g.days[n].date,
      percent: p.level == null ? null : (100 * p.level) / cap,
    }));
    const points = plot
      .map((p, n) =>
        p.percent == null ? null : [(n + 0.5) * 100, 106 - p.percent],
      )
      .filter(Boolean);
    const projection = `<div class="panel rg-store">
      <div class="line"><strong>Tank projection</strong><small>${lit(g.space)} free across tanks</small></div>
      <div class="chips">${["All", ...g.tanks.map((t) => t.name)].map((name, n) => `<button class="pill" data-a="rainTank:${n - 1}" aria-pressed="${n === 0 ? !tank : n - 1 === this.rainTank}">${esc(name)}</button>`).join("")}</div>
      <div class="rg-plot"><svg aria-hidden="true" viewBox="0 0 700 112" preserveAspectRatio="none"><path stroke="var(--edge)" d="M0 6h700M0 56h700M0 106h700" stroke-width="2" stroke-dasharray="5 6"/>
      ${points.length ? `<polygon fill="currentColor" opacity=".12" points="50,106 ${points.join(" ")} ${points.at(-1)[0]},106"/><polyline points="${points.join(" ")}" fill="none" stroke="currentColor" stroke-width="3" vector-effect="non-scaling-stroke"/>` : ""}</svg>
      ${plot.map((p, n) => `<button data-a="rainDay:${n}" aria-pressed="${n === i}" aria-label="${date(p.date)} · ${lit(p.level)}">${p.percent != null ? `<i style="top:${(106 - p.percent) / 1.12}%"></i>` : ""}<small>${p.percent == null ? "—" : Math.round(p.percent) + "%"}</small></button>`).join("")}</div>
      <div class="line"><b>${date(d.date).slice(0, 6)} · End of day</b><b>${lit(selected.level)} / ${lit(cap)}</b></div>
      <div class="rg-pairs"><div><small>Captured</small>${lit(selected.captured)}</div><div><small>Overflow</small>${lit(selected.overflow)}</div>
      <div><small>First refill</small>${when("captured")}</div><div><small>First empty</small>${when("level")}${first("level") < 0 ? "" : first("level") === 0 ? " · Today" : ` · in ${first("level")}d`}</div></div>
      ${first("overflow") >= 0 ? `<p class="rg-warn">Possible overflow · ${when("overflow")} · ${lit(series[first("overflow")].overflow)}</p>` : ""}
      <small>${lit(tank?.use ?? g.rate)}/day · ${g.measured ? "7-day rainwater use" : "Configured use"} · Rain before use. ${g.actual == null ? "Full daily forecast includes any earlier rain." : "Today excludes measured rain."}</small>
      ${series.some((p) => p.level == null) ? "<p>Projection stops at a missing forecast or tank reading.</p>" : ""}</div>`;
    const compare = `<div class="panel rg-compare"><strong>Refill history</strong><p>The previous day’s forecast compared with detected rises across connected tanks. Other fills and simultaneous use can affect readings.</p>
    ${g.comparison.length ? `<div class="rg-three"><small>Day</small><small>Expected</small><small>Observed</small>${g.comparison.map((r) => `<span>${date(r.date).slice(0, 6)}</span><span>${lit(r.expected)}</span><span>${lit(r.observed)}</span>`).join("")}</div>` : "<small>Available after a forecast and a full day of monitoring.</small>"}</div>`;
    return chart + projection + routes + history + compare;
  }
  zonePanel(g) {
    if (!g.zones.length)
      return this.gardenSetup("Add garden zones to get watering advice.");
    const level = this.data.city && this.f.restriction?.level;
    return `<div class="panel"><strong>Watering advice</strong>
      <p>${level ? `Cape Town · ${esc(level)}. ` : ""}Check local restrictions and permitted times. No equipment is controlled.</p>
      <small>${g.weather ? "Rain forecast today · " + (g.days[0].mm == null ? "Unavailable" : g.days[0].mm + " mm") : "No forecast selected"} · ${g.gauge ? "Measured today " + (g.actual == null ? "—" : g.actual + " mm") : "No rain gauge"}</small></div>
      <div class="rg-zones">${g.zones
        .map(
          (z) => `<section class="panel rg-zone" data-status="${z.action}">
      <div class="line"><strong>${esc(z.name)}</strong><small>${esc(z.kind)}</small></div>
      <b>${icon({ water: "drop", skip: "check", unknown: "alert" }[z.action] || "clock")}${esc(z.reason)}${z.suggested == null ? "" : " · " + z.suggested + " mm"}</b>
      ${z.moisture != null ? `<div class="line"><small>Soil moisture</small><b>${pct(z.moisture)}</b></div><div class="rg-meter"><i style="width:${bound(z.moisture)}%"></i><u style="left:${z.target}%"></u></div><small>Skip at ${z.target}% or above</small>` : ""}
      <p>${z.need} mm every ${z.interval === 1 ? "day" : z.interval + " days"}${z.recent == null ? "" : " · " + z.recent + " mm recorded"}<br>${z.weekdays.length === 7 ? "Every day" : z.weekdays.map((k) => ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][k]).join(" · ")}</p>
      <small>Last watered · ${z.last ? stampDate(z.last) : "No record"}</small>
      ${g.canLog && z.action !== "active" ? `<button class="link" data-a="watered:${esc(z.key)}">Log watering now</button>` : ""}</section>`,
        )
        .join("")}</div>`;
  }
  savingPanel(s) {
    if (!s)
      return this.gardenSetup(
        "Choose a meter that measures rainwater used in place of mains water.",
      );
    const i = this.saveMonth ?? 11,
      m = s.months[i],
      metric = s.tariffs ? "saved" : "litres";
    const complete = m.days === m.elapsed,
      priced = m.priced === m.elapsed;
    const progress = (label, amount, goal) =>
      goal
        ? `<p>${label} · ${lit(amount)} of ${lit(goal)}</p><div class="rg-meter"><i style="width:${bound((100 * (amount || 0)) / goal)}%"></i></div>`
        : "";
    return `<div class="panel rg-balance"><div class="rg-gauge" style="--progress:${s.independence ?? 0}%"><strong>${pct(s.independence)}</strong></div>
    <div><strong>Water independence</strong><small>Rainwater share this month</small>
      <p>Rainwater · ${lit(s.months[11].litres)}<br>Mains · ${lit(s.months[11].municipal)}</p></div></div>
    ${!s.mains || !s.tariffs ? "<p>Configure a mains-only consumption meter and tariff blocks to estimate savings.</p>" : ""}
    <div class="panel rg-money"><strong>${s.tariffs ? "Estimated savings · R" : "Rainwater used · L"}</strong>
      ${this.rainChart(s.months, "saveMonth", i, metric, s.tariffs ? rand : lit)}
      <div class="line"><b>${date(m.month + "-01").slice(2)}</b><b>${rand(m.saved)}</b></div>
      <div class="rg-pairs"><div><small>Rainwater used</small>${lit(m.litres)}</div><div><small>Mains used</small>${lit(m.municipal)}</div></div>
      ${complete && priced ? "" : `<small>Partial records · ${m.days}/${m.elapsed} days metered · ${m.priced} priced</small>`}
      ${progress("Monthly target", m.litres, s.monthGoal)}
    </div>
    <div class="panel"><strong>Year to date</strong><div class="rg-pairs">
    <div><small>Rainwater used</small>${lit(s.yearLitres)}</div><div><small>Estimated savings</small>${rand(s.yearSaved)}</div>
    <div><small>Annualised</small>${rand(s.annual)}</div><div><small>Simple payback</small>${s.payback == null ? "—" : s.payback + " years"}</div></div>
    <small>${s.yearDays}/${s.yearElapsed} days metered · ${s.yearPriced} priced</small>
    ${progress("Annual target", s.yearLitres, s.yearGoal)}
    <p>Only metered rainwater replacing mains use counts. Estimates apply current water rates and exclude fixed and sanitation charges. Annual estimates need 30 priced days.</p></div>`;
  }
  home() {
    const area = this.waterArea || "use";
    const options = {
      use: "Usage",
      tanks: "Tanks",
      costs: "Costs",
      history: "History",
    };
    const menu = `<div class="chips home-menu" role="group" aria-label="My water sections">${Object.entries(
      options,
    )
      .map(
        ([k, label]) =>
          `<button class="pill" data-a="water:${k}" aria-pressed="${area === k}">${label}</button>`,
      )
      .join("")}</div>`;
    if (area !== "use")
      return (
        menu +
        (area === "tanks"
          ? this.tankPanel()
          : area === "costs"
            ? this.billingPanel()
            : this.historyPanel())
      );
    return (
      menu +
      this.household() +
      this.consumption() +
      (this.data.reserves ? "" : this.reserve()) +
      `<div class="heading"><strong>Household sensors</strong></div><p>Choose your existing entities in the visual card editor. Readings stay in Home Assistant.</p><div class="dams">${Object.entries(
        sensors,
      )
        .map(([key, label]) => {
          const s = this.h.states[this.c[key] || this.data.monitor?.[key]],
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
        .join("")}</div>`
    );
  }
  popup() {
    let d = this.data,
      notify = this.overlay === "phone";
    const following = new Set([
      ...d.following,
      ...(this.follow ? [this.follow] : []),
    ]);
    const incidentKeys = ["overdue", "incident_resolved"];
    const gardenKeys = ["overflow", "watering", "rain_delay"].filter(
      (k) => d.labels[k],
    );
    const householdKeys = [
      "household",
      "recovery",
      "leak",
      "tank_low",
      "tank_critical",
      "budget",
      "preparedness",
    ].filter((k) => d.labels[k]);
    const s = d.schedule || {};
    const time = (key, label) =>
      `<label>${label}<input type="time" name="${key}" value="${esc(s[key])}"></label>`;
    const choice = ([k, label]) =>
      `<label><input type="checkbox" name="events" value="${esc(k)}" ${d.events.includes(k) ? "checked" : ""}>${esc(label)}${k === "low" ? " (" + Number(d.threshold) + "%)" : ""}</label>`;
    const localAlerts = Object.entries(d.labels).filter(([k]) =>
      incidentKeys.includes(k),
    );
    let form = `<form><p>Choose your own Companion App device and the updates you want.</p><select name="phone" aria-label="Companion device">${Object.entries(
      d.phones,
    )
      .map(
        ([id, n]) =>
          `<option value="${esc(id)}" ${id === d.phone ? "selected" : ""}>${esc(n)}</option>`,
      )
      .join(
        "",
      )}</select><div class="actions"><button type="button" data-a="test">Send test notification</button></div><p role="status" class="testresult"></p>
${
  d.places?.some((p) => p.code !== "EKU")
    ? `<h4>Watch locations</h4><small>New or updated notices in these areas</small>${d.places
        .filter((p) => p.code !== "EKU")
        .map(
          (p) =>
            `<label><input type="checkbox" name="places" value="${p.key}" ${d.subscriptions?.includes(p.key) ? "checked" : ""}>${esc(p.name)} · ${esc(p.city)}</label>`,
        )
        .join("")}`
    : ""
}
<details class="schedule panel"><summary>Delivery schedule · SAST</summary>
${time("briefing", "Daily briefing")}
${d.city ? `<label>Extra reminder (min)<input type="number" name="lead" min="0" max="10080" step="1" value="${s.lead || ""}" placeholder="Off"></label><small>Minutes before local or followed maintenance. Leave blank to disable.</small>` : ""}
${time("from", "Quiet hours start")}${time("until", "Quiet hours end")}
<small>Leave times blank to disable. Alerts during quiet hours are skipped, including the briefing.</small>
${householdKeys.length ? `<label><input type="checkbox" name="urgent" ${s.urgent ? "checked" : ""}>Allow low pressure and leak alerts during quiet hours</label>` : ""}
</details>
${following.size ? `<h4>Following · up to 30 days</h4>${[...following].map((id) => `<label><input type="checkbox" name="following" checked value="${Number(id)}">#${Number(id)} ${esc(this.all.find((r) => r.id === Number(id))?.area)}</label>`).join("")}<p>Includes crew, end time, reminders and closure updates. Untick to stop following.</p>` : ""}
${
  localAlerts.length
    ? `<div class="panel" role="group" aria-label="Incidents in your areas">
<strong>Incidents in your areas</strong>
<small>${esc([...(d.suburbs || []), ...(d.radius ? [d.radius + " km from home"] : [])].join(" · "))}</small>
${localAlerts.map(choice).join("")}
<small>One alert when an open incident passes its estimated end. Closure requires a City update. Planned work is excluded.</small></div>`
    : ""
}
${
  householdKeys.length
    ? `<h4>Household</h4>${householdKeys.map((k) => choice([k, d.labels[k]])).join("")}
<small>Uses the monitors configured in Home Assistant.${d.reserves ? " Shared tanks take priority for reserve estimates." : d.labels.household && this.c.tank ? " Pressure alerts include this card’s tank level and available reserve estimate." : ""}</small>`
    : ""
}
${gardenKeys.length ? `<div class="panel" role="group" aria-label="Rain and garden alerts"><strong>Rain &amp; Garden</strong>${gardenKeys.map((k) => choice([k, d.labels[k]])).join("")}<small>Overflow for today or tomorrow. Zone advice from 07:00 SAST. Quiet hours apply.</small></div>` : ""}
<h4>${d.city ? "Other local and city alerts" : "Provincial alerts"}</h4>
${Object.entries(d.labels)
  .filter(
    ([k]) =>
      !gardenKeys.includes(k) &&
      !householdKeys.includes(k) &&
      !incidentKeys.includes(k),
  )
  .map(choice)
  .join("")}
</form>`;
    return `<dialog class="popup" aria-label="${notify ? "Notifications" : "Data sources"}"><div class="line"><strong>${notify ? "Notifications" : "Data sources"}</strong><button data-a="close" aria-label="Close">${icon("close")}</button></div>
${
  notify
    ? (Object.keys(d.phones).length
        ? form
        : "<p>No eligible phone. Sign in to the Home Assistant Companion App with this account and enable notifications.</p>") +
      `<div class="actions">${Object.keys(d.phones).length ? '<button class="save" data-a="save">Save alerts</button>' : ""}${d.phone ? '<button data-a="off">Turn off all</button>' : ""}</div>`
    : this.healthPanel() +
      Object.entries(d.health)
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
    if (this.overlay && this.el.querySelector(".popup[open]") && d) {
      this.el.querySelector(".error").textContent = this.error || "";
      return;
    }
    if (!d) {
      this.overlay = null;
      this.fullMap = false;
      this.el.style.minHeight = "";
      this.el.innerHTML = `<div class="panel">Water Watch ZA · ${esc(this.error || (this.key ? "Loading…" : "Check the integration and connection"))} ${this.key && this.error ? '<button data-a="retry">Retry</button>' : ""}</div>`;
      return;
    }
    if (
      this.shadowRoot.activeElement?.matches(".map-search input") &&
      this.tab === "map"
    ) {
      this.restoreQuery = this.shadowRoot.activeElement.value;
    }
    this.now = Date.now();
    this.f = d.feeds;
    let views = visibleKeys(this.c, "tabs").filter(
      (k) => k !== "garden" || d.garden,
    );
    if (!views.length) views = ["overview"];
    this.views = views;
    if (!views.includes(this.tab)) {
      this.tab = views[0];
      this.resetView();
    }
    const existing = this.el.querySelector(".map-full");
    if (this.fullMap && this.tab === "map") {
      if (!existing)
        this.el.innerHTML =
          '<dialog class="map-full" aria-label="Full screen water map"></dialog>';
      const full = existing || this.el.querySelector(".map-full");
      const scroll = full.querySelector(".map-details")?.scrollTop || 0;
      full.innerHTML = this.noticeView();
      if (!full.open) full.showModal();
      full.querySelector(".map-details").scrollTop = scroll;
      this.el.querySelector(".popup")?.remove();
      if (this.overlay) {
        this.el.insertAdjacentHTML("beforeend", this.popup());
        this.el.querySelector(".popup").showModal();
      }
      this.enablePan();
      return;
    }
    this.el.style.minHeight = "";
    let health = Object.values(d.health),
      ok = health.filter((x) => x.ok).length;
    let title = this.c.title || "Water Watch";
    this.el.innerHTML = `<div class="shell">
<header><img src="${root}icon.png" alt=""><div><b>${esc(title)} <em>ZA</em></b><small>${d.city ? "Cape Town" : esc(d.provinceName)} · South Africa</small></div>
<button class="pill ${ok === health.length && !d.checks?.some((c) => c.error) ? "" : "amber"}" data-a="feeds" aria-label="Data sources"><i></i>${ok}/${health.length} <span>sources</span></button>
<button class="bell ${d.phone && (d.subscriptions?.length || d.following.length || d.events.length || d.schedule?.briefing || d.schedule?.lead) ? "on" : ""}" data-a="phone" aria-label="Notifications">${icon("bell", 21)}</button></header>
${
  this.c.compact && !this.expanded
    ? this.compact()
    : `${this.c.compact ? '<button class="link" data-a="expand">Collapse</button>' : ""}<nav ${views.length === 1 ? "hidden" : ""}>${views.map((k) => `<button data-a="tab:${k}" aria-pressed="${this.tab === k}">${icon(k)}${tabs[k]}</button>`).join("")}</nav>
<main>${this.tab === "garden" ? this.garden() : this.tab === "overview" ? this.overview() : this.tab === "home" ? this.home() : this.tab === "dams" ? this.dams() : this.tab === "work" ? this.outageCentre() : this.noticeView()}</main>`
}
<footer>${d.city ? 'City of Cape Town · <a target="_blank" rel="noopener" href="https://www.waterdashboard.co.za/">Water Dashboard</a> · ' : ""}<a href="https://www.dws.gov.za/Hydrology/Weekly/SumProvince.aspx" target="_blank" rel="noopener">DWS</a> · SAST</footer>
${this.overlay ? this.popup() : ""}</div>`;
    this.enablePan();
    this.el.querySelector(".popup")?.showModal();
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
