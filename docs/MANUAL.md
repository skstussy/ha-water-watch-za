# Water Watch ZA • User manual

[Home](../README.md) · [Sources and limitations](SOURCES.md) · [Report an issue](https://github.com/skstussy/ha-water-watch-za/issues)

## First setup

Follow [Install](../README.md#install), then choose **Settings → Devices & services → Add integration → Water Watch ZA**. One shared configuration serves the household. Use **Configure** on that integration to make changes later.

### Use the setup wizard

Choose your region and the features you use. The wizard only asks about selected features. New storage and billing features start off. Existing dashboard cards, single-tank settings and phone preferences continue working after the upgrade.

- **Location and all settings** lets you change coverage, add or remove tanks and turn features on or off. Keep the features you still use selected.
- On an existing installation, choose a single section to change consumption and billing, supply monitoring, reserve thresholds or data source intervals. Switching regions always opens the full wizard.
- **Diagnostics** shows sensor readings and warns about unavailable sensors, missing units and stale values. Choose **Refresh readings** to repeat the check, **Edit settings** to revisit your choices or **Save settings** to apply them. You can save while a sensor is offline.
- Open the dashboard’s source count to check configuration health again. Use the bell for private phone and schedule settings.

### Choose coverage

- **Cape Town** includes municipal water and sanitation notices, the City's six main dams, restrictions and a separate Western Cape provincial report.
- **A province** includes weekly storage from the Department of Water and Sanitation (DWS) and household readings. Select this for any of the nine provinces. The provincial percentage covers the dams in that report. It may differ from your municipal water supply.

For Cape Town, check the suggested suburb. Matching compares Home Assistant's configured position with official suburb boundaries on your HA server. If detection fails, search the bundled list of 778 names. Select more than one to watch other areas. Suburb and radius matches are combined. Enter **0 km** to rely on names alone, or choose up to 50 km to include notices whose estimated boundaries are nearby.

The home marker starts off. Enabling it shares your approximate position with people who can read the Water Watch overview sensor. Radius matching also shows distances to some notices, which can reveal location information. Use only suburb names for greater privacy.

Set the low storage threshold, initially 50%. For Cape Town this tracks combined city storage. In a provincial profile it tracks provincial storage. Changing settings reloads the entry and starts a new alert baseline. Review your subscriptions after changing coverage.

## Watch multiple locations

Open **Settings → Devices & services → Water Watch ZA → Configure**. Keep your primary region and select **Watch locations and calendars**. During first setup choose **Set up watch locations and maintenance calendars**. Add up to eight places. Your primary region still determines dam coverage and household monitoring.

1. Give the location a distinct name and confirm the suggested municipality. Suggestions use your main profile and approximate Home Assistant position. Choose another city for a remote property.
2. Enter up to 20 comma-separated suburb or reservoir names. For Cape Town, use official suburb names. You can also choose a map position and a radius of up to 50 km for Cape Town notice boundaries. Other municipalities publish text without reliable boundaries, so only area names are matched.
3. To show a numbered map pin, enable **Show this pin to dashboard users**. Only use this for places you are comfortable sharing. Location names, area names and alerts are shared with people who can read the dashboard. Pin visibility starts off. Map positions and area names are not sent to bulletin providers.
4. Tap **Show map** in **Watch locations**. Numbered buttons and pins open the corresponding location under **Outages**. Nearby pins may be offset with a line to their approximate position.
5. In the dashboard bell, select a phone, tick the locations to follow and save. Each account has its own selection and quiet hours. Checks start with a silent baseline. A new match or changed report can then generate a notification. Recheck subscriptions after changing a location’s name, area, municipality or position. Those changes create a new location identity, with a new calendar and log. Reducing the count removes places from the end of the list.

Tshwane, eThekwini, Johannesburg Water and Nelson Mandela Bay use dated municipal bulletins. Check publication dates and open the original for details. **Older bulletins** means the newest relevant post found is over seven days old. **Unavailable** means the latest check failed. **Official link** opens the municipality directly. Neither missing posts nor a closed notice can confirm that your taps have water. See [source limitations](SOURCES.md#municipal-coverage-outside-cape-town).

<img src="places.png" width="340" alt="Office water bulletin and numbered locations on the national map">

## Use maintenance calendars

Open **Calendar** in Home Assistant. Look for **Water maintenance** for the primary Cape Town profile and a named maintenance calendar for each monitored location with an automatic source. Calendars are read-only. Use these entities in a Calendar dashboard card or a calendar-triggered automation.

Only matching scheduled work with usable start and end times appears. An updated time changes the event, and closure removes it. For text bulletins the parser requires one explicit date and one unambiguous same-day time range. An unrelated or unlinked update can still change the details. Check the municipal notice before acting. Ekurhuleni is link-only.

**Share home reserve estimates with calendar readers** adds projected use and storage information to the primary Cape Town calendar when available. This is off by default. Anyone who can read that calendar can see these figures. Extra properties never use your home’s tanks.

## Use the outage centre

**Outages** replaces Maintenance, keeping the same dashboard setting. The main Cape Town view lists open incidents, planned work and recent local closures. Select **Show citywide** to expand the open lists. Choose a watch location for its own notices. Select **Timeline** for dated notices, logged interruptions and household events. **Reliability** shows the household pressure and leak history when enabled.

Select **Log interruption** when an outage begins and **Mark restored** when supply returns. These actions create a private log under your Home Assistant account, separate from municipal reports and sensor statistics. One interruption can be open per location. The timeline shows up to 300 recent entries from the past 90 days plus ongoing entries. Alerts and public reports stay unchanged.

<img src="outages.png" width="340" alt="Outage centre showing a private log, current notices and recent closures">

## Understand supply assessments

The **Supply assessment** sensor and overview explain the household reading alongside the local Cape Town notice context. A municipal notice cannot identify the cause of a pressure drop.

| Assessment | Evidence |
| --- | --- |
| Normal | The monitored pressure is within the configured range. A notice can still be open. |
| Scheduled | Local planned work is reported, with no active local unplanned incident or pressure warning. |
| Degraded | Pressure is being checked, or it is low with positive flow. |
| Possible outage | Pressure stayed low and positive flow could not be confirmed. Check plumbing, pump and sensors. |
| Recovering | Pressure is back above the recovery threshold and the confirmation timer is running. |
| Unknown | Current household evidence is insufficient. |

In **Configure → Supply monitoring**, set **Minutes of stable pressure before recovery**. Zero retains immediate recovery. With a positive value, pressure must stay at least 0.1 bar above the configured threshold for the chosen time. A renewed drop or missing reading interrupts confirmation. The household timeline records a matching City estimate when available and the time Home Assistant confirmed recovery separately.

## Read the dashboard

<img src="mobile.png" width="340" alt="Example phone layout showing simulated water notices">

To add a dedicated sidebar page, open **Settings → Dashboards → Add dashboard → New dashboard from scratch**. Name it **Water Watch ZA**, select a water icon, choose visibility and enable **Add to sidebar**. An existing dashboard works too.

Open that page. Select **Edit dashboard → Add card → By card**, search for **Water Watch ZA** and save. If the card is missing, reload the browser after adding the integration. The dashboard template search and the entity search do not list custom cards.

For a large desktop view, set the section width to **Double** and use the card's **Full width** layout with **Fit height to content**. For a small tile, enable **Compact overview** in the card editor. Tap the storage row to expand it. The editor also offers a title, starting tab and household entities.

Under **Edit card → Theme**, **Home Assistant (default)** follows your dashboard colours, including light and dark mode. This also applies to existing cards without a theme setting. Choose **Midnight** to keep the original dark blue design on that card. In YAML, use `theme: midnight` or `theme: ha`.

Open **Layout and visibility** below the form. Tick the tabs, overview sections and statistics you want, then use the arrows to reorder them. If you hide your opening tab, the first available tab opens. A single tab needs no navigation bar. The coverage profile determines which items have data. The primary Cape Town profile includes dedicated local incident and maintenance views. These settings affect this card only.

**Prioritise active incidents and low pressure** is on by default. Active local unplanned notices, possible leaks and pressure warnings move ahead of the dam reading. Scheduled work alone leaves the usual order in place. Hidden sections stay hidden. Turn off prioritisation to keep your chosen order.

| View | How to use it |
| --- | --- |
| Overview | Check storage and report date. A change of +2 pp means an increase of two percentage points from last year. Cape Town shows up to three open local notices. Select the Western Cape row for the wider report. |
| Live map | Cape Town starts with all mapped open notices and six major dam levels. Choose **Near me** to filter notices. Red clocks mark overdue incidents, amber marks other incidents, blue marks planned work and mint droplets mark dams. Choose **City close-up** to see more detail or **Western Cape** for the province. Drag to pan. Tap a marker or list row to inspect it. Thin lines connect displaced pins to their actual points. Notices without coordinates remain in the list. |
| Outages | Compare open incidents, scheduled work, closures and household history. Open a row and choose **Locate** when a boundary is available. Times use South African Standard Time. The countdown updates each minute locally. |
| Dams | Compare individual levels against last year. Cape Town includes available readings from the last year and a province switch. Provincial views include last week and river names when reported. The report date, previous week and percentage-point change are shown together. A latest-available flag means a reading may predate that report. Click a station code to open DWS indicators. Expand **Other DWS readings** when a dam and river have several station records. Values over 100% are preserved. |
| My water | Switch between **Usage**, **Tanks**, **Costs** and **History**. The visual card editor can display extra sensors, including a leak detector where on means wet. To collect history or receive alerts, configure shared sensors in the integration. |

### Read the storage outlook

The reservoir illustration follows the reported storage percentage. To stop movement, turn on reduced motion on your device. The illustration represents the combined level and does not show a surveyed shoreline.

Open **Dams → Storage outlook** to compare recent readings with 30, 60 and 90-day estimates. The shaded area shows how widely the scenarios vary. A projected crossing is an estimate from the report date. Only actual readings trigger low storage alerts. Provincial history builds from weekly reports, so allow roughly four weeks after setup. See [how the scenarios are calculated](SOURCES.md#storage-outlook).

### Read an overdue incident

A **red clock** marks an open, unplanned incident once the City's estimated end has passed. A label such as **+1h 15m** means the estimate passed an hour and 15 minutes ago. The count above the map covers overdue markers in view. Where space is tight, tap the pin for the exact duration. The notice list includes unmapped reports and keeps the longest overdue incidents first unless you have selected a pin. Hiding **Incidents** hides the clocks and map count while keeping the list available.

Highlighted rows retain the City's status and estimated end in SAST. The card updates the elapsed time every minute using your device clock. A revised estimate changes the timer, and a closed or removed notice disappears on the next successful update. Planned work stays blue. Missing estimates and future estimates do not trigger a red clock.

An overdue notice means the last reported estimate has passed. Repairs may already be complete. Check **Data sources** for the last successful update if the City feed is unavailable.

### Choose what appears on the map

Use the expand button for **Full screen**. On a wide display, open notices or dam readings alongside the map. On a phone, scroll below the map for details. The close button or Escape returns to the dashboard with your current view.

In Cape Town, type a suburb and select a suggestion or press Enter. A purple dot marks an approximate point inside that suburb. Search shows notices naming the suburb, including unmapped ones in the list. A suburb can have no matching notices. **Near me** fits the watched suburbs and mapped local notices, plus the home point if enabled. Choose **Near me · auto-centre** as the opening map to start there. No browser location permission is needed.

**Reset view** clears search, pan and selections, restoring your opening map and scope while keeping your current pin toggles. **Reset zoom** resets pan and zoom within the current map layer.

Tap **Dams**, **Incidents**, **Planned** or **Home** above the map. A check mark means the layer is visible. Hiding a layer also hides its labels or affected areas. Counts refer to mapped items in the current selection, including those outside the visible area. Home appears only if you have enabled the optional home marker in the integration settings. Hiding the marker on the card does not remove its coordinates from the sensor. Filtering pins leaves the notice list, notifications and polling unchanged. Choosing a specific dam or using **Show on map** reveals its layer.

To save a default, edit the dashboard card and choose **Cape Town opening map** and **Map layers hidden on opening**. Save the card. For an incidents view, choose **City close-up** and hide **Dams** and **Planned work**. For a reservoir view, choose **Western Cape** and hide **Incidents** and **Planned work**. You can use two copies of the card with different defaults on the same dashboard. Set **Opening view** to **Live map** to open directly on the map.

Every profile has a map. Provincial maps show the selected report's dams and a selectable index below it. Zoom to reveal more labels. Cape Town has mapped municipal incident boundaries. Other supported cities use text bulletins in Watch locations. The Gauteng, Eastern Cape and KwaZulu-Natal overviews link to official municipal pages. The card uses published notices. Service areas are approximate and crews may update forecasts late. A forecast that has passed stays visible until the provider closes or removes the notice.

## Local supply status and history

**Red** means an active local unplanned notice. **Amber** indicates reported work, **green** means both City feeds returned without an open match and **grey** warns of incomplete coverage. A reported incident takes priority over an incomplete feed. Colours describe service notices, which also include sanitation. Expand a notice for its elapsed time, estimated end and overdue status.

Choose **30 days** to check local unplanned incident frequency and observed time. The integration stores incident identifiers, brief descriptions, areas and timestamps locally. It starts with the first successful observation after installing 0.2.0. Overlapping observations count once. Gaps after failed polls, missing notices and extended offline periods do not add duration. The list shows the latest 100 records. A closed or missing notice cannot verify supply at your property. Changing the watched areas starts a fresh history. The **Local supply notices**, **Local incidents in 30 days** and **Observed incident time in 30 days** sensors work with the visual automation editor.

## Monitor household supply

1. In **Settings → Devices & services → Water Watch ZA → Configure**, choose **Supply monitoring**. Select a mains pressure sensor under **Monitor household pressure**. Optionally select a flow rate sensor on the same supply. Clear the pressure field to stop pressure monitoring. The flow sensor can also be used independently for leak detection.
2. Set a threshold and duration for your property. The defaults are below **0.5 bar for 2 minutes**. Home Assistant checks on sensor changes and every minute, so the alert can arrive up to a minute after the duration has elapsed.
3. Check **Household water supply** on the device or **My water** on the card. To receive a push, open the bell, choose your phone, tick **Sustained low household pressure** and save. The same event is available as a device trigger for visual automations in every province.

The integration runs one shared monitor even when no dashboard is open. The card editor's pressure and flow fields alone display readings. The monitor uses the sensors selected in **Configure**. Its status is a shared Home Assistant sensor. The card and phone alerts require read access to the monitored entities.

**Checking low pressure** is the waiting period. After it elapses, **Low pressure** means flow is still detected. **Possible interruption** means pressure is low and flow is zero or cannot be checked. Zero flow alone never triggers an alert. A low reading can also come from plumbing, a pump or a sensor fault. Check the property before drawing conclusions about municipal supply.

One alert is sent per sustained drop. Pressure must recover to at least 0.1 bar above the threshold to rearm. Missing, invalid or older-than-30-minute pressure readings interrupt the waiting period. Supported pressure units are bar, mbar, Pa, hPa, kPa, MPa, psi and atm. Flow accepts L/min, L/s, L/h, m³/h, m³/s, gal/min and gpm. Choose sensors that report regularly.

Cape Town alerts include the latest local incident context when available. Shared tanks selected for household use take priority for pressure alerts. With no shared reserve, save the alert from a card with a tank sensor to include the tank level and, when possible, estimated days remaining. This saves the card's tank and consumption settings in your notification preferences on Home Assistant. Save again after changing those settings. The integration checks access before including readings in a message.

## Track consumption

1. Go to **Settings → Devices & services → Water Watch ZA → Configure**. Choose **Consumption and billing**, then select **Consumption meter**. Use a daily volume sensor that resets at midnight South African Standard Time (SAST), or turn on **Meter reports a running total** for a cumulative meter. Choose a sensor in litres, kL or m³.
2. Optionally set **Daily target in litres**. For example, with a target of 400 L, **High consumption** turns on above 400 L. Set the target to zero to disable it.
3. Open **My water**. Switch between 7 or 30 days, 8 weeks and 12 months. Weeks begin on Monday. Select a bar for its value and comparison. Today's reading covers the day so far.

Home Assistant stores up to 400 days locally, starting when you enable monitoring. Changing the meter or switching between daily and cumulative readings starts a new history. A cumulative meter needs an initial baseline. A reset or a gap over 30 minutes starts a new baseline and marks the day as partial. Missing days stay blank. Choose a meter that reports at least every 30 minutes, including when there is no flow.

The month-end estimate needs seven complete preceding days and coverage from the start of this month. It uses the recent daily average for the remaining days, so changes like a holiday or new irrigation schedule can affect accuracy.

## Detect unusual flow

In **Configure → Supply monitoring**, select **Household flow rate** and enable **Detect unusual flow and possible leaks**. Choose a sensor that reports at least every five minutes. Check **My water** for current status or enable **Possible household leak** in the bell. The defaults flag any of these patterns.

| Pattern | Default rule |
| --- | --- |
| Continuous flow | At least 0.5 L/min for 60 minutes |
| Overnight flow | At least 0.5 L/min for 20 minutes between midnight and 05:00 SAST |
| High flow spike | At least 25 L/min for two minutes |

Adjust the thresholds and durations to suit your home. To exclude watering, choose the irrigation switch, binary sensor, input boolean or valve. Active or unavailable irrigation pauses detection. The consumption meter still counts the water.

One warning is sent per continuous run. Falling below the minimum, pausing for irrigation or losing fresh readings resets the timer. Litres are estimated from the flow samples. A long shower or a pool fill can trigger an alert. Inspect the property to confirm the cause. Water Watch never operates valves.

The integration checks access to source sensors for detailed card readings and alerts. Derived entities such as **Daily consumption** and **Possible leak** are shared Home Assistant entities. Review their visibility if household readings are private.

## Manage shared tanks

1. Choose **Configure → Location and all settings**. Set **Shared tanks** to the number of separate level sensors you have, up to 12. Each must report 0–100 with a % unit. Readings older than 24 hours are marked stale.
2. Set the low and critical thresholds, initially 25% and 10%. In the bell, choose **Tank level low** and **Tank level critical**. The first valid reading sets the baseline. A drop straight to critical generates the critical event only.
3. Enter each tank’s name, sensor and capacity. Clear **Include in outage planning** for tanks that cannot supply the household. They still contribute to combined storage and retain their individual alerts.
4. In **My water → Tanks**, tap a tank to inspect up to 30 days of hourly percentage readings and estimated refills. A rise of at least two percentage points counts as a refill. Increases within 30 minutes are grouped. Simultaneous use and sensor noise can affect estimates.

The combined percentage is total litres divided by total capacity. A missing level makes the combined reading unknown. Household estimates can still work if only an excluded tank is unavailable. Replacing a level sensor or changing its capacity starts a fresh history for that tank. Reducing the count removes the last tanks and their shared history.

### Plan for water interruptions

Enter typical daily use and the litres you want to keep aside. With seven complete days of meter history the integration uses the measured average when positive. Otherwise it uses your fallback. Zero disables the fallback. Choose a meter that represents demand on these tanks. Days remaining exclude the emergency reserve and assume no refills.

For example, 1,000 L available with 200 L kept aside and use of 400 L/day gives two days. For 12 hours of planned work, the model expects 200 L of use and requires 400 L including the emergency reserve. With 300 L available, the suggested refill is 100 L.

Cape Town shows the next local work window in **Tanks**. Expand a planned notice to see its own estimate. Each window is evaluated independently, assuming a full interruption for the remaining scheduled hours. Estimates cannot anticipate prior usage, extensions or refills. Missing start or end times prevent a duration estimate. During low pressure the household status shows the estimated remaining supply when available.

Choose **Check reserve before local work (24 h)** in the bell. Selecting the standard 24-hour reminder as well sends one combined message. Home Assistant must be running with the notice available at that time. Personal quiet hours apply.

<img src="tanks.png" width="340" alt="Example of three tanks, an outage estimate and a refill chart">

## Estimate water costs

Open **Configure → Consumption and billing** and select **Estimate municipal water costs**. Enter tax-inclusive rates in rand. Choose a billing start day from 1 to 31. The cycle runs through the day before the next start date. Days beyond the end of a shorter month move to its last day. Dates use SAST.

Use one block for a flat rate, or up to 12 increasing start volumes in kL. The first block starts at zero and the last has no upper limit. Only litres in each block are charged at its rate. For example, with a free first 6 kL, R10/kL from 6 kL and R20/kL from 10 kL, the water charge for 12 kL is R80. Add fixed charges once per cycle and a flat sanitation rate per kL if applicable.

**My water → Costs** shows charges for recorded consumption. Partial cycles are marked. A projection requires all elapsed days in the cycle, a current reading and seven complete preceding days. With a daily target, the card also compares projected spending with using the target each day. A positive cycle budget enables **Water budget reached** in the bell. It fires once per cycle when recorded costs reach the budget with complete coverage.

Rates apply to the entire current cycle. The integration does not fetch official prices, calculate discounts, prorate tariff changes or model special sanitation caps. Compare estimates with your municipal statement.

<img src="costs.png" width="340" alt="Example charge breakdown in rand">

## Review household history

Enable pressure monitoring or leak watch. Open **My water → History** and select 7, 30 or 90 days. Recording starts with this version. Reliability measures the share of observed pressure time without sustained low pressure. Gaps, unavailable readings and downtime are excluded. Without valid pressure coverage the percentage stays blank.

The event list shows pressure drops and possible leaks separately. It records start, last observation, recovery or monitoring stop, unusual flow volume and any overlapping local unplanned notice reference. An overlap cannot establish a cause. Low pressure does not prove a complete interruption. The estimated volume includes all flow during a flagged run.

**Export CSV** downloads events overlapping the selected window with UTC timestamps, durations in seconds, status, flow litres and City notice IDs. The summary clips pressure durations to the selected period. Event rows show the full recorded event. Changing region, monitored pressure or flow entities or the irrigation exclusion starts a new timeline. Household history is separate from the 30-day City log.

<img src="history.png" width="340" alt="Example pressure reliability and household events">

## Estimate your tank reserve

For a single card without shared tanks, in **Edit card** select your tank percentage sensor and enter the tank capacity in litres. Select an average daily use sensor or specify a typical number of litres per day. A selected sensor takes priority. Use litres or cubic metres per day, with supported units such as L, L/day, m³ or kL. Keep the daily consumption display separate so a meter that resets at midnight does not inflate your estimate. If your average sensor is missing, zero or invalid, the estimate is unavailable.

The **My water** panel multiplies capacity by the tank fraction and divides by daily use. For example, 78% of 5,000 L gives 3,900 L, about 9.3 days at 420 L/day. This assumes a linear level sensor, usable capacity and constant use, with no refills. It does not control pumps or valves.

<img src="home.png" width="560" alt="Example household water reserve and sensor readings">

## Rain and Garden

In **Settings → Devices & services → Water Watch ZA → Configure**, select **Rain & Garden**. On first setup, select **Set up or edit Rain & Garden**. All features are optional across South Africa. After saving, open **Garden** in the dashboard. Home Assistant colours remain the default. The card editor also offers Midnight.

### Estimate roof collection

1. Select a Home Assistant weather entity that provides daily precipitation amounts. Probability alone cannot tell you how much water to expect. This is separate from the Cape Town dam forecast.
2. Optionally choose a rain gauge reporting the total since midnight SAST in mm or inches. The Harvest panel keeps the last seven daily readings. A dash means the reading was unavailable.
3. Set the number of roof sections, up to 12. Choose **Estimate collection only** or route each section to one [shared tank](#manage-shared-tanks). To split a roof, use a separate section for each gutter catchment. Multiple sections may feed one tank.
4. Choose the horizontal area in m², efficiency as a percentage, and first flush in litres. A 200 m² roof at 85% with 12 mm of rain yields 2,040 L before first flush. Diverting 20 L leaves 2,020 L of potential collection. The model deducts this loss once per wet day and never goes below zero.

**Garden → Harvest** shows up to seven days. Tap a bar or chart point to see the selected day’s roof contributions and end-of-day levels. Potential collection covers the full day, including roofs without a tank. For today’s tank projection, the gauge deducts the estimated amount already collected. Without a current gauge reading, earlier rain could be counted again.

<img src="harvest.png" width="520" alt="Interactive rain and tank projections with roof destinations">

### Read a tank projection

Choose a tank or **All**. Only tanks connected to roof sections appear. Each tank takes rain up to its own capacity before estimated daily use. Excess counts as potential overflow. The model assumes no transfers between tanks. Today uses the fraction of the day remaining. The first refill and empty dates are estimates within this forecast window.

Set **Expected use from connected tanks** in L/day. Seven complete days from the rainwater outlet meter take precedence over this setting. The model splits demand in proportion to tank capacity. Enter zero for a collection-only estimate before a usage history is available. A missing forecast or tank level stops the affected projection. Forecast rain never increases the emergency reserve used for interruption planning.

**Refill history** compares the last prediction made the preceding day with measured increases across connected tanks. It needs a tank reading in every hour of the observed day. The same two percentage point threshold as the Tanks panel applies. Other supply sources, small refills and use during rain affect this comparison.

### Get watering advice

Choose up to 12 zones. For each, set a name, planting type, permitted weekdays, minimum interval and water required in mm. These are your targets. Choose an optional moisture sensor reporting a percentage and set the threshold to skip watering. The watering indicator can be a switch, binary sensor, input boolean or valve. Water Watch only reads it. An administrator can also choose **Log watering now** to record a completed watering for the shared zone.

**Garden → Zones** checks the allowed days, last watering, measured rain over the chosen interval and soil moisture. It subtracts rain already measured today from the daily forecast before allowing for expected rain. If the remaining rain covers the need, the zone shows **Wait for rain**. Missing configured inputs can pause advice. Without a gauge only forecast rain is considered. Without weather, advice uses the available schedule and readings. Review municipal rules and times yourself. The Cape Town restriction level appears when available.

<img src="zones.png" width="340" alt="Garden zones with different watering recommendations and last watering">

### Track rainwater savings

- Under **Consumption and billing**, select a meter measuring municipal water only. Enter your inclusive water tariff blocks and cycle start for rand estimates.
- Under **Rain & Garden**, choose a separate outlet meter measuring harvested water that replaces mains use. It must exclude mains top-ups and water that would otherwise go unused. Choose a daily reset at midnight SAST or enable running total. Both meters accept litres, kL or m³. Changing a meter or its mode starts a new series.
- Optionally set monthly and annual water-saving targets in litres, and enter the installation cost in rand. Zero disables each option.

**Garden → Savings** shows the metered rainwater share of total use for the current calendar month. Tap a month in the 12-month chart to review its recorded amounts. The calculation compares the water charge for mains use with the charge if that month's rainwater use had also come from the mains, tracking each billing cycle across month boundaries. It uses the current tariff for the whole history and excludes fixed and sanitation charges. Forecasts, tank rises and stored water earn no savings.

Gaps in either meter suspend pricing until the next complete billing period begins. The dashboard labels partial records. Full-month sensors need coverage from the first day through today. Annualised savings use at least 30 priced days this calendar year and assume similar use across 365 days. Simple payback divides the installation cost by that estimate. It excludes operating costs, maintenance and seasonal variation.

<img src="savings.png" width="340" alt="Monthly savings, targets and simple payback">

### Use Rain and Garden alerts and entities

Use the bell to subscribe to **Tank overflow forecast**, **Garden watering recommended** or **Delay watering for rain**. Overflow considers today and tomorrow, once per forecast date. The two zone alerts group qualifying zones once per type per day from 07:00 SAST. Personal quiet hours apply. The same conditions are available as device triggers.

| Entity | Reading |
| --- | --- |
| Forecast rainfall today | mm at home |
| Expected rainwater collection today | L after efficiency and first flush |
| Available tank capacity | L free in connected tanks |
| Predicted overflow in seven days | L when all seven days are known |
| Rainwater used this month | L metered |
| Estimated monthly rainwater savings | ZAR |
| Water independence | % of demand supplied by rainwater |
| Irrigation recommended | On if any zone needs watering |
| Rain delay recommended | On if any zone should wait for rain |

The two binary sensors can both be on for different zones. View individual recommendations before acting. Entities appear as their inputs are configured. Review permissions for these shared entities. Dashboard details and phone delivery require read access to the configured inputs. To remove Rain & Garden and its local history, clear **Enable Rain & Garden** and save. Lowering counts removes the last items.

## Rainfall

For Cape Town, choose **Configure → Cape Town → Seven-day dam rainfall outlook**. This optional feature is off by default. It requests six public coordinates together every six hours. Use **Dams** or tap a dam on the local map. Each column shows the forecast for a calendar day in SAST. These are model estimates near each dam. Catchment-wide rainfall, runoff and changes to storage require additional data.

## Set up your phone

1. Sign into the Home Assistant Companion App with your own user account and allow notifications.
2. Tap the bell on the card. Select your phone and tap **Send test notification**. Check the phone for delivery. This leaves subscriptions unchanged and allows one test per minute per account. Choose recurring alerts, then **Save alerts**.
3. To track just one notice, open it and tap **Follow**. Confirm your phone, leave the recurring alerts unchecked and save. This also works for citywide notices outside your selected suburbs.
4. Reopen the bell to untick individual notices or **Turn off all**.

Each user can choose one registered mobile device and follow up to 30 notices. Following includes crew arrival, forecast changes, scheduled reminders and explicit closure. A follow expires after 30 days or a successfully delivered closure service call. If a record disappears, a closure is never inferred. Existing notices do not generate a burst of new alerts at startup. Reminders require HA to be running with planned data available when the window opens. There is no missed-alert replay.

If a phone is missing, check the app's account, device name and notification service under **Developer tools → Actions**. Give each phone a unique name. The integration only offers registered devices owned by the signed-in user that have a matching notify action. Notification preferences live on your HA server. Messages use your configured Companion App delivery service.

### Choose delivery times

Open the bell, choose your phone and expand **Delivery schedule · SAST**. Each account has its own schedule. Use **Save alerts** to apply changes.

- **Daily briefing** sends a summary at your chosen time. Depending on coverage and sensor access, this includes storage, local notices, upcoming work, yesterday’s water use and household warnings.
- **Extra reminder** gives advance notice of local or followed Cape Town maintenance. Enter 1 to 10,080 minutes. For example, 120 gives two hours’ notice. Matching one-hour and 24-hour reminders are combined.
- **Quiet hours** can span midnight. Enter both times or leave both blank. Messages due during quiet hours are skipped, including briefings. You can allow low pressure and leak warnings through. Test notifications still work.
- With pressure monitoring enabled, select **Household pressure recovered** to hear when pressure stays at least 0.1 bar above the threshold for your configured confirmation period after a sustained drop.

### Incident alerts for your areas

Open the **bell** in the Cape Town card. Select your Companion App device, check the area names under **Incidents in your areas**, choose either or both options and tap **Save alerts**. You can close the dashboard after saving. Home Assistant runs the checks.

- **Local incident overdue** sends one alert per tracked incident when the City's estimated end passes and the latest successful feed still lists the incident as open. It includes the area, reference, status, time overdue and estimated end in SAST. The integration checks its local copy every minute and when the feed updates. An extension before the deadline moves the alert. A later change after an alert does not send a second one.
- **Local incident resolved or closed** sends an alert when the City explicitly changes a watched incident to **Issue Resolved** or **Closed**, even if it was never overdue. A missing notice or missed estimate cannot trigger it. Verify supply at your property separately.

Both options are off by default. They cover unplanned water and sanitation notices matching any selected suburb or the configured radius. A map filter does not change your alerts. Leave **City reports resolved or closed** unchecked if you only want incident closures. That broader option also covers planned work. Overlapping choices and following the same notice produce a single closure message.

The initial feed after startup is a baseline. Incidents already overdue on that first reading do not send a backlog of alerts. Overdue checks pause on feed failure. Closure timing depends on the City's updates and the normal incident polling interval (210 seconds by default). A closure that never appears in the feed cannot generate an alert.

## Create a visual automation

Under **Settings → Automations & scenes → Create automation → Create new automation**, add a **Device** trigger, choose **Water Watch ZA** and select the event. Add an action and save.

For example, choose **Maintenance in one hour** and add a **Notifications** action reminding the household to fill drinking water containers. The same event can also be enabled in the bell, so choose one delivery route to avoid duplicate messages.

Cape Town offers ten standard triggers. Local incident overdue, new local incident, new planned work, maintenance in 24 hours or one hour, crew on site, forecast end changed and City reports resolved or closed apply to your watched areas. Storage falls below threshold and restriction level changed apply across the city. Provincial profiles offer the storage trigger. A threshold trigger fires on a crossing, once, even if several subsequent readings remain low.

All profiles offer extra triggers for sustained low pressure and pressure recovery when a pressure sensor is configured, and possible leaks when leak detection is enabled. Use **Possible supply interruption**, **Possible leak** and **High consumption** as binary conditions when configured. **Storage trend** shows percentage points per week once enough observations are available.

Configured shared tanks add **Combined tank storage** in litres and device triggers for low and critical tank levels. Billing adds **Estimated cycle cost** in ZAR and a budget trigger when a budget is set. These derived entities are shared. Review who can read them. Detailed dashboard and alert data also require access to the source sensors.

The device also exposes overview, data sources and provincial storage sensors. Cape Town adds dam storage, local incident and planned work counts, next future maintenance start, next future incident forecast end and water restrictions. Use these in ordinary visual state or numeric triggers. An unavailable source produces an unavailable reading. A missing future time appears as unknown.

## Refresh settings and service health

Tap the source count next to the bell for the last successful checks, polling intervals, errors, retry estimates and recent request counts. **Configure** on the integration controls polling.

| Source | Default | Allowed settings |
| --- | --- | --- |
| Unplanned incidents | 210 seconds | 210–900 seconds in 30-second steps |
| Planned work | 60 minutes | 60–180 minutes in 30-minute steps |
| Cape Town dams | 6 hours | 1–24 hours |
| Restrictions | 12 hours | 1–24 hours |
| DWS weekly report | 24 hours | 6–48 hours |
| Home weather for Rain & Garden | 1 hour | Retry after 10 minutes on failure |
| Optional dam rain forecast | 6 hours | Fixed when enabled |
| City history | 24 hours | Fixed |
| Additional municipal bulletins | 1 hour | Per enabled provider. eThekwini reads the index and up to four articles. |

The defaults schedule about 412 unplanned and 24 planned requests per day across the whole installation. For fewer checks, choose 420 seconds and 120 minutes, about 218 requests a day combined. Other providers have separate schedules. Adding cards and phones does not add provider requests.

Counts include attempts in the last 24 hours since Core started, grouped by host. They exclude cache hits and other applications. The providers have their own limits. On HTTP 429 or 503 the client pauses that host for at least 15 minutes and honours longer Retry-After guidance. A source can wait longer if its normal interval is slower. Avoid repeated restarts. If other apps share the connection, slow the refresh settings too.

## Troubleshooting and updates

- **Card missing** — Confirm the integration is loaded, then refresh the browser or clear the Companion App frontend cache. Leave the overview sensor enabled and readable. No dashboard resource entry is required.
- **No nearby notices** — Compare **Show citywide**, check the source count and review suburb names. Missing or approximate locations can cause a missed match.
- **Report unavailable** — Check its source directly. The integration rejects Cape Town summaries older than seven days and DWS reports older than sixteen days. A successful check and the date of the reading are separate.
- **Updates** — Download the new version in HACS, restart Core and refresh the dashboard. For manual installs replace the integration folder from the new release first.
- **Removal** — Remove the card and integration, then uninstall through HACS and restart. Deleting the integration clears its stored notification preferences, incident log, consumption history, local provincial reports, tank data, private interruption logs and household history.
