<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/ha_water_watch_za/brand/dark_logo.png">
    <img src="custom_components/ha_water_watch_za/brand/logo.png" alt="Water Watch ZA" width="470">
  </picture>
</h1>
<p align="center">South African water information for Home Assistant</p>

<p align="center">
<a href="https://github.com/skstussy/ha-water-watch-za/releases/latest"><img src="https://img.shields.io/github/v/release/skstussy/ha-water-watch-za?color=087f85" alt="Latest release"></a>
<a href="https://github.com/skstussy/ha-water-watch-za/actions/workflows/validate.yml"><img src="https://github.com/skstussy/ha-water-watch-za/actions/workflows/validate.yml/badge.svg" alt="Validation"></a>
<a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=skstussy&repository=ha-water-watch-za&category=integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5" alt="Open in HACS"></a>
</p>

<p align="center">
  <strong>☕ Tip Me</strong> · <a href="https://ko-fi.com/skstussy43571">Ko-fi</a> · <a href="https://www.paypal.com/donate/?hosted_button_id=G2PU9CH6A53HU">PayPal</a>
</p>

Check the dams that supply your region, follow Cape Town maintenance and see your own tank and meter readings in one dashboard. Free to use, with a visual setup flow, a bundled card and no API keys or YAML.

[Installation](#install) · [User manual](docs/MANUAL.md) · [Data sources](docs/SOURCES.md) · [Releases](https://github.com/skstussy/ha-water-watch-za/releases)

<p align="center"><img src="docs/dashboard.png" alt="Cape Town overview with example reservoir levels and service notices" width="690"></p>

*Screenshots show Midnight with simulated readings. Download the [interactive offline preview](https://github.com/skstussy/ha-water-watch-za/releases/download/0.8.0/water-watch-za-preview.html) and open it in a browser to explore the dashboard.*

## New in 0.8.0

Open **Settings → Devices & services → Water Watch ZA → Configure → Rain & Garden**. The optional **Garden** tab works with Cape Town and every provincial profile. [Setup and examples](docs/MANUAL.md#rain-and-garden)

- **Harvest** estimates daily collection for up to 12 roof sections using a Home Assistant weather entity, catchment area, efficiency and first-flush losses.
- **Tank projections** show seven days of possible refills, empty tanks and overflow. Tap a day or select a tank. Compare previous forecasts with detected rises.
- **Zones** give watering advice for up to 12 areas using permitted days, water needs, recent watering, soil moisture and rainfall. No pumps or valves are operated.
- **Savings** compare metered rainwater use with mains use. Track independence, water saved against monthly and yearly targets, estimated tariff savings and simple payback.
- **Home Assistant** gets up to seven sensors, two binary sensors and three opt-in alert types. Existing themes, household settings and alerts carry over.

<p align="center"><img src="docs/harvest.png" width="58%" alt="Forecast rain, tank projection and roof collection"> <img src="docs/savings.png" width="37%" alt="Water independence and estimated monthly savings"></p>

## New in 0.7.0

- **Municipal bulletins** match published text from Tshwane, eThekwini, Johannesburg Water and Nelson Mandela Bay. Each location shows its source and dates. Ekurhuleni has an official link only. [Coverage and limitations](docs/SOURCES.md#municipal-coverage-outside-cape-town)
- **Watch locations** let you follow up to eight additional places. Name each one, choose areas, optionally show a coloured map pin and subscribe from the bell.
- **Maintenance calendars** show matched work with usable start and end times in Home Assistant. Choose whether the main Cape Town calendar includes household reserve estimates.
- **Supply assessment** explains readings and notices together. Set a stable pressure interval to avoid premature recovery alerts.
- **Overview and Outages** bring household figures, planned work, incidents and recovery history together. Log an interruption privately for any location.

Open **Settings → Devices & services → Water Watch ZA → Configure → Watch locations and calendars**. Your main profile and existing subscriptions stay in place. [Setup guide](docs/MANUAL.md#watch-multiple-locations)

<p align="center"><img src="docs/outages.png" width="39%" alt="Cape Town outage centre with incidents and planned maintenance"> <img src="docs/places.png" width="39%" alt="Office bulletin and named watch locations on the national map"></p>

## New in 0.6.0

- **Shared tanks** combine up to 12 level sensors. Track storage, estimated refills, low and critical levels and days of household water remaining.
- **Water costs** calculate the current bill and likely cycle total from your own tariff blocks, fixed charges, sanitation rate and billing date. Set a budget for alerts.
- **Outage planning** compares your usable reserve with expected demand during local Cape Town maintenance. Exclude irrigation tanks and keep emergency water aside.
- **Household history** shows pressure drops, recovery times and possible leaks over 7, 30 or 90 days. Download events as CSV.
- **Guided setup** groups settings by feature and previews sensor readings and unit warnings before saving. Existing dashboards and phone preferences carry over.

Open **Settings → Devices & services → Water Watch ZA → Configure** to enable the new features. See [shared tanks](docs/MANUAL.md#manage-shared-tanks), [billing](docs/MANUAL.md#estimate-water-costs) and [household history](docs/MANUAL.md#review-household-history).

<p align="center"><img src="docs/tanks.png" width="31%" alt="Shared tank levels, refill history and outage planning"> <img src="docs/costs.png" width="31%" alt="Estimated bill and tariff blocks"> <img src="docs/history.png" width="31%" alt="Household reliability and pressure events"></p>

## New in 0.5.0

- **Consumption history** shows daily, weekly and monthly use, daily targets and an estimate for the end of the month. [Connect a water meter](docs/MANUAL.md#track-consumption) to start collecting readings.
- **Leak watch** checks for continuous flow, overnight use and sustained spikes. [Exclude irrigation](docs/MANUAL.md#detect-unusual-flow) and tune the thresholds for your home.
- **Storage outlook** estimates combined dam levels in 30, 60 and 90 days. See the range of scenarios and when storage might reach your threshold. [How estimates work](docs/SOURCES.md#storage-outlook)
- **Animated reservoir** follows the reported level and respects your device’s reduced motion setting.
- **Personal schedules** add daily briefings, quiet hours, maintenance reminders and pressure recovery alerts. [Choose delivery times](docs/MANUAL.md#choose-delivery-times) in the bell menu.

Existing card settings stay in place. Background household monitoring and scheduled notifications are opt-in.

## New in 0.4.1

Water Watch ZA now declares its existing UI-only setup and lists **Water** and **Local services** as integration categories. Your dashboard settings and alerts stay the same.

## New in 0.4.0

- **Home Assistant theme** follows your dashboard colours by default. Choose **Midnight** in the card editor for the original dark blue look.
- **Smart overview** brings active local incidents and low household pressure above dam levels. Turn off prioritisation for a fixed layout.
- **Full-screen map** puts notices alongside the map on desktop. Search 778 Cape Town suburbs offline, choose **Near me** to centre on watched areas or reset to the opening view.
- **Layout and visibility** lets each card show, hide and reorder tabs, overview sections and statistics.
- **Household supply** adds an optional pressure monitor, flow context, a device trigger and Companion App alerts. [Configure monitoring](docs/MANUAL.md#monitor-household-supply) to use it with the dashboard closed.

## New in 0.3.0

Use the bell to get Companion App alerts for **Local incident overdue** and **Local incident resolved or closed**. Choose either or both under **Incidents in your areas**. They use your Cape Town suburbs and radius, exclude planned work and need no extra provider requests. [Set up your phone](docs/MANUAL.md#incident-alerts-for-your-areas).

## Overdue incidents

Open Cape Town incidents that pass the City's estimated end get a **red clock** on the map and a highlighted row with the time overdue. Tap the clock or its time label for details. The longest overdue incidents appear first. The timer updates locally every minute. An overdue notice alone cannot confirm the current water supply.

## Dashboard features

- See water notices and six dam levels together on the Cape Town map. Toggle dams, incidents, planned work and your optional home marker independently. Save a starting view and hidden layers in the visual editor. All nine provincial profiles include a dam map.
- Compare dated weekly readings and changes in percentage points. For repeated dam names, inspect the station IDs and secondary readings.
- Check recent incidents and observed notice time, send a test alert to your own phone and turn on an optional seven-day rainfall outlook near the six city dams.
- Calculate litres and days remaining from your own tank sensor. Switch on the compact layout for a smaller dashboard.

<p align="center"><img src="docs/compact.png" alt="Compact status card with simulated readings" width="380"></p>

## Coverage

| Feature | Cape Town | All nine provincial profiles |
| --- | --- | --- |
| Weekly DWS storage, individual reported dams and comparisons | Western Cape included | Selected province |
| Low storage trigger and Companion App alerts | Six major dams combined | Provincial total |
| Reservoir map and station comparisons | Yes | Yes |
| Storage outlook | Six main dams and Western Cape | Selected province after about four weeks of reports |
| Shared tanks, consumption, tariff estimates and household history | Optional | Optional |
| Rain & Garden, tank projections and rainwater savings | Optional | Optional |
| Reserve estimates for planned work | Local maintenance | Cape Town profile only |
| Cape Town notice boundaries and interactive incident map | Yes | Cape Town profile only |
| Named locations, bulletins, calendars and private logs | Yes | Yes, subject to source coverage |
| Maintenance countdowns, crew and estimated end updates | Yes | Cape Town profile only |
| Six-dam history and reported restriction level | Yes | Cape Town profile only |

Choose one primary profile per Home Assistant instance. Named locations can span municipalities. The provincial options are Eastern Cape, Free State, Gauteng, KwaZulu-Natal, Limpopo, Mpumalanga, Northern Cape, North West and Western Cape. To see City service alerts, choose **Cape Town**.

## Install

Use Home Assistant Core 2026.4 or later. Internet access is needed for the public feeds.

1. [Open the repository in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=skstussy&repository=ha-water-watch-za&category=integration) or open HACS → **⋮ → Custom repositories**. Add `https://github.com/skstussy/ha-water-watch-za` as an **Integration**.
2. Download **Water Watch ZA** and restart Home Assistant Core.
3. Open **Settings → Devices & services → Add integration → Water Watch ZA**. Choose coverage and confirm settings.
4. Refresh the browser. Edit a dashboard, choose **Add card → By card → Water Watch ZA** and save. The integration wizard enables shared monitoring. Use the card editor for additional display-only sensors.

Upgrading from 0.1.0? Update in HACS, restart Core and reload the dashboard. Your existing card is retained. Rainfall starts off. For a dedicated sidebar dashboard, follow the [visual walkthrough](docs/MANUAL.md#read-the-dashboard).

For a manual installation, extract the integration ZIP from [Releases](https://github.com/skstussy/ha-water-watch-za/releases/latest) into your configuration directory. Check that `custom_components/ha_water_watch_za/manifest.json` exists there, restart Core and continue from step 3.

## Make it yours

- Watch several suburbs or include an area around your Home Assistant location. The map and location matching run locally.
- Tap a notice to follow that incident on your own Companion App phone. Use the bell for recurring alerts and the source count for feed status.
- In the automation editor, select the Water Watch ZA device and choose a trigger such as **Maintenance in one hour** or **Storage falls below threshold**.
- The card shares one set of provider requests across dashboards. Adjust polling through the integration's **Configure** screen.

<p align="center"><img src="docs/map.png" width="46%" alt="Example map of municipal notices"> <img src="docs/dams.png" width="46%" alt="Sample history and reservoir gauges"></p>

## Data and reliability

Independent community project. Cape Town notices and suburb names come from the [City of Cape Town](https://github.com/cityofcapetown/service-alerts-connector). Cape Town storage and restriction data are provided via [Water Dashboard](https://www.waterdashboard.co.za/) with credit to the **City of Cape Town**. Provincial readings come from the [Department of Water and Sanitation](https://www.dws.gov.za/Hydrology/Weekly/SumProvince.aspx). Optional rainfall comes from [Open-Meteo](https://open-meteo.com/) under its free non-commercial terms. See [sources, attribution and limitations](docs/SOURCES.md).

An open notice can include sanitation work. A missing notice, elapsed forecast or City closure cannot establish whether a specific tap has water. Confirm restrictions with the City and use physical sensors and independent safeguards for equipment.

## Contribute

[Report a problem](https://github.com/skstussy/ha-water-watch-za/issues) with the version, profile, source status and steps to reproduce. Remove coordinates, device IDs, addresses and tokens. To propose another municipality, include its public notice feed and terms of use.

Run the local suite with Python 3.13 or 3.14 in a virtual environment.

```sh
python -m pip install -r requirements-test.txt
python -m playwright install chromium --only-shell
python -m pytest -q --ignore=tests/test_homeassistant.py
python tools/preview.py
```

CI also runs integration tests on Home Assistant Core, Hassfest and HACS validation. Code is [MIT licensed](LICENSE). Data and terrain retain their respective terms.

All features are free.

<p align="center">
  <strong>☕ Tip Me</strong> · <a href="https://ko-fi.com/skstussy43571">Ko-fi</a> · <a href="https://www.paypal.com/donate/?hosted_button_id=G2PU9CH6A53HU">PayPal</a>
</p>
