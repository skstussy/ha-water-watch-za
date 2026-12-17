# Water Watch ZA • User manual

[Home](../README.md) · [Sources and limitations](SOURCES.md) · [Report an issue](https://github.com/skstussy/ha-water-watch-za/issues)

## First setup

Follow [Install](../README.md#install), then choose **Settings → Devices & services → Add integration → Water Watch ZA**. One shared configuration serves the household. Use **Configure** on that integration to make changes later.

### Choose coverage

- **Cape Town** includes municipal water and sanitation notices, the City's six main dams, restrictions and a separate Western Cape provincial report.
- **A province** includes weekly storage from the Department of Water and Sanitation (DWS) and household readings. Select this for any of the nine provinces. The provincial percentage covers the dams in that report. It may differ from your municipal water supply.

For Cape Town, check the suggested suburb. Matching compares Home Assistant's configured position with official suburb boundaries on your HA server. If detection fails, search the bundled list of 778 names. Select more than one to watch other areas. Suburb and radius matches are combined. Enter **0 km** to rely on names alone, or choose up to 50 km to include notices whose estimated boundaries are nearby.

The home marker starts off. Enabling it shares your approximate position with people who can read the Water Watch overview sensor. Radius matching also shows distances to some notices, which can reveal location information. Use only suburb names for greater privacy.

Set the low storage threshold, initially 50%. For Cape Town this tracks combined city storage. In a provincial profile it tracks provincial storage. Changing settings reloads the entry and starts a new alert baseline. Review your subscriptions after changing coverage.

## Read the dashboard

<img src="mobile.png" width="340" alt="Example phone layout showing simulated water notices">

Choose **Edit dashboard → Add card → Water Watch ZA**. The card registers automatically. The pencil editor lets you choose a title, starting tab and optional household entities.

| View | How to use it |
| --- | --- |
| Overview | Check storage and report date. A change of +2 pp means an increase of two percentage points from last year. Cape Town shows up to three open local notices. Select the Western Cape row for the wider report. |
| Live map | Start with your areas or tap **Show citywide**. Amber marks unplanned incidents and blue marks planned work. Select a marker or list row, then zoom for approximate boundaries. Unmapped notices remain in the list. |
| Maintenance | Compare scheduled starts and estimated ends. Open a row and choose **Locate** when a boundary is available. Times use South African Standard Time. The countdown updates each minute locally. |
| Dams | Compare individual levels against last year. Cape Town includes available readings from the last year and a province switch. Provincial views include last week and river names when reported. An asterisk marks a latest available DWS reading. Values over 100% are preserved. |
| My water | Connect an existing tank percentage sensor, daily consumption, pressure, flow or a binary leak detector. Use a leak entity whose on state means wet. Consumption displays the selected sensor directly, so choose a daily meter if you want daily totals. |

Live map and Maintenance appear in the Cape Town profile only. The card uses published notices. Service areas are approximate and crews may update forecasts late. A forecast that has passed stays visible until the provider closes or removes the notice.

## Set up your phone

1. Sign into the Home Assistant Companion App with your own user account and allow notifications.
2. Tap the bell on the card. Select your phone and any recurring alerts, then **Save alerts**.
3. To track just one notice, open it and tap **Follow**. Confirm your phone, leave the recurring alerts unchecked and save. This also works for citywide notices outside your selected suburbs.
4. Reopen the bell to untick individual notices or **Turn off all**.

Each user can choose one registered mobile device and follow up to 30 notices. Following includes crew arrival, forecast changes, scheduled reminders and explicit closure. A follow expires after 30 days or a successfully delivered closure service call. If a record disappears, a closure is never inferred. Existing notices do not generate a burst of new alerts at startup. Reminders require HA to be running with planned data available when the window opens. There is no missed-alert replay.

If a phone is missing, check the app's account, device name and notification service under **Developer tools → Actions**. Give each phone a unique name. The integration only offers registered devices owned by the signed-in user that have a matching notify action. Notification preferences live on your HA server. Messages use your configured Companion App delivery service.

## Create a visual automation

Under **Settings → Automations & scenes → Create automation → Create new automation**, add a **Device** trigger, choose **Water Watch ZA** and select the event. Add an action and save.

For example, choose **Maintenance in one hour** and add a **Notifications** action reminding the household to fill drinking water containers. The same event can also be enabled in the bell, so choose one delivery route to avoid duplicate messages.

Cape Town offers nine triggers. New local incident, new planned work, maintenance in 24 hours or one hour, crew on site, forecast end changed and City reports resolved or closed apply to your watched areas. Storage falls below threshold and restriction level changed apply across the city. Provincial profiles offer the storage trigger. A threshold trigger fires on a crossing, once, even if several subsequent readings remain low.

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
| City history | 24 hours | Fixed |

The defaults schedule about 412 unplanned and 24 planned requests per day across the whole installation. For fewer checks, choose 420 seconds and 120 minutes, about 218 requests a day combined. Other providers have separate schedules. Adding cards and phones does not add provider requests.

Counts include attempts in the last 24 hours since Core started, grouped by host. They exclude cache hits and other applications. The providers have their own limits. On HTTP 429 or 503 the client pauses that host for at least 15 minutes and honours longer Retry-After guidance. A source can wait longer if its normal interval is slower. Avoid repeated restarts. If other apps share the connection, slow the refresh settings too.

## Troubleshooting and updates

- **Card missing** — Confirm the integration is loaded, then refresh the browser or clear the Companion App frontend cache. Leave the overview sensor enabled and readable. No dashboard resource entry is required.
- **No nearby notices** — Compare **Show citywide**, check the source count and review suburb names. Missing or approximate locations can cause a missed match.
- **Report unavailable** — Check its source directly. The integration rejects Cape Town summaries older than seven days and DWS reports older than sixteen days. A successful check and the date of the reading are separate.
- **Updates** — Download the new version in HACS, restart Core and refresh the dashboard. For manual installs replace the integration folder from the new release first.
- **Removal** — Remove the card and integration, then uninstall through HACS and restart. Deleting the integration clears its stored notification preferences.
