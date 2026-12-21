"""Integration lifecycle, device triggers and authenticated card commands on HA Core."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_water_watch_za import device_trigger
from custom_components.ha_water_watch_za.const import DOMAIN


@pytest.mark.usefixtures("enable_custom_integrations")
@pytest.mark.parametrize("region", ["G", "CPT"])
@pytest.mark.parametrize("monitor", [False, True])
async def test_setup(hass, hass_ws_client, hass_admin_user, region, monitor):
    sample = {"date": "2026-12-14", "percent": 61, "dams": []}

    async def read(self, source, options, point):
        if source in ("unplanned", "planned", "history"):
            return []
        if source == "restriction":
            return {"level": "Test"}
        return sample

    package = "custom_components." + DOMAIN
    phone = MockConfigEntry(
        domain="mobile_app", data={"device_name": "Test phone", "user_id": hass_admin_user.id}
    )
    phone.add_to_hass(hass)
    received = []

    async def collect(call):
        received.append(call.data)

    hass.services.async_register("notify", "mobile_app_test_phone", collect)
    with (
        patch(package + ".providers.Client.read", read),
        patch(package + ".providers.Client.get", return_value={"features": []}),
    ):
        entries = hass.config_entries
        result = await entries.flow.async_init(DOMAIN, context={"source": "user"})
        assert result["type"] == FlowResultType.FORM
        form = await entries.flow.async_configure(result["flow_id"], {"region": region})
        assert form["step_id"] == "settings"
        opts = {"threshold": 50, "province": 1440}
        if monitor:
            opts.update(
                supply_pressure="sensor.pressure",
                supply_flow="sensor.flow",
                usage_meter="sensor.daily",
                daily_target=350,
                leak_watch=True,
                leak_minutes=3,
                night_minutes=3,
                low_bar=0.5,
                low_minutes=2,
            )
            hass.states.async_set("sensor.pressure", "3.2", {"unit_of_measurement": "bar"})
            hass.states.async_set("sensor.flow", "0", {"unit_of_measurement": "L/min"})
            hass.states.async_set("sensor.level", "78", {"unit_of_measurement": "%"})
            hass.states.async_set("sensor.daily", "0.36", {"unit_of_measurement": "m³"})
        if region == "CPT":
            opts.update(
                suburbs=["KENRIDGE"],
                radius=0,
                marker=False,
                storage=360,
                unplanned=210,
                planned=60,
                restriction=720,
            )
        flow_id = form["flow_id"]

        def take(keys):
            return {k: opts.pop(k) for k in keys.split() if k in opts}

        consumption = take("usage_meter daily_target")
        supply = take(
            "supply_pressure supply_flow leak_watch leak_minutes night_minutes low_bar low_minutes"
        )
        sources = take("storage unplanned planned restriction province")
        result = await entries.flow.async_configure(
            flow_id, dict(opts, consumption=monitor, supply=monitor, custom_refresh=True)
        )
        if monitor:
            assert result["step_id"] == "consumption"
            result = await entries.flow.async_configure(flow_id, consumption)
            assert result["step_id"] == "supply"
            result = await entries.flow.async_configure(flow_id, supply)
        assert result["step_id"] == "sources"
        result = await entries.flow.async_configure(flow_id, sources)
        assert result["step_id"] == "review"
        result = await entries.flow.async_configure(flow_id, {"action": "save"})
        entry = result["result"]
        await hass.async_block_till_done(wait_background_tasks=True)
        assert entry.state == ConfigEntryState.LOADED
        registry = er.async_get(hass)
        for key in (
            "household",
            "daily_consumption",
            "supply_interruption",
            "high_consumption",
            "possible_leak",
        ):
            platform = "sensor" if key in ("household", "daily_consumption") else "binary_sensor"
            eid = registry.async_get_entity_id(platform, DOMAIN, key)
            assert bool(eid) == monitor
            if monitor:
                assert hass.states.get(eid).state == {
                    "household": "Pressure normal",
                    "daily_consumption": "360.0",
                    "high_consumption": "on",
                }.get(key, "off")
        if region == "CPT":
            assert entry.runtime_data.feeds["unplanned"].update_interval.total_seconds() == 210
            assert entry.runtime_data.feeds["planned"].update_interval.total_seconds() == 3600
        (dev,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        offered = await device_trigger.async_get_triggers(hass, dev.id)
        assert len(offered) == (10 if region == "CPT" else 1) + 3 * int(monitor)
        assert any(t["type"] == "household" for t in offered) == monitor
        client = await hass_ws_client(hass)
        command = {"type": DOMAIN + "/dashboard"}
        await client.send_json({**command, "id": 1})
        response = await client.receive_json()
        assert response["success"], response
        assert response["result"]["feeds"]["province"]["percent"] == 61
        assert response["result"]["city"] == (region == "CPT")
        assert bool(response["result"]["monitor"]) == monitor
        assert ("household" in response["result"]["labels"]) == monitor
        assert ("recovery" in response["result"]["labels"]) == monitor
        assert ("leak" in response["result"]["labels"]) == monitor
        assert bool(response["result"]["consumption"]) == monitor
        if monitor:
            assert response["result"]["consumption"]["current"] == 360
        await client.send_json(
            {**command, "id": 2, "action": "save", "phone": phone.entry_id, "events": ["low"]}
        )
        assert (await client.receive_json())["success"]
        src = "storage" if region == "CPT" else "province"
        entry.runtime_data.feeds[src].async_set_updated_data(dict(sample, percent=45))
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len(received) == 1
        await client.send_json({**command, "id": 3, "action": "test", "phone": "unregistered"})
        assert not (await client.receive_json())["success"]
        for i in (4, 5):
            await client.send_json({**command, "id": i, "action": "test", "phone": phone.entry_id})
            assert (await client.receive_json())["success"] == (i == 4)
        assert len(received) == 2
        if region == "CPT":
            assert "overdue" in {trigger["type"] for trigger in offered}
            await client.send_json(
                {
                    **command,
                    "id": 6,
                    "action": "save",
                    "phone": phone.entry_id,
                    "events": ["overdue", "incident_resolved"],
                }
            )
            result = await client.receive_json()
            assert result["success"]
            assert set(result["result"]["events"]) == {"overdue", "incident_resolved"}
            rt = entry.runtime_data
            now = datetime.now(UTC)
            local = dict(
                id=1,
                title="Burst main",
                status="Crew on Site",
                area="Kenridge",
                closed=False,
                local=True,
                planned=False,
                start=(now - timedelta(hours=2)).isoformat(),
                end=(now + timedelta(minutes=1)).isoformat(),
            )
            other = dict(local, id=2, local=False)
            job = dict(local, id=3, planned=True)
            incidents = rt.feeds["unplanned"]
            planned = rt.feeds["planned"]
            incidents.async_set_updated_data([local, other])
            planned.async_set_updated_data([job])
            rt.tick(now)
            await hass.async_block_till_done(wait_background_tasks=True)
            assert len(received) == 2
            rt.tick(now + timedelta(minutes=3))
            rt.tick(now + timedelta(minutes=4))
            await hass.async_block_till_done(wait_background_tasks=True)
            assert len(received) == 3
            assert "Local incident overdue" in received[-1]["title"]
            assert "Overdue by 2m" in received[-1]["message"]
            assert "SAST" in received[-1]["message"]
            incidents.async_set_updated_data([])
            planned.async_set_updated_data([dict(job, status="Closed", closed=True)])
            await hass.async_block_till_done(wait_background_tasks=True)
            assert len(received) == 3
            closed = dict(local, closed=True, status="Issue Resolved")
            incidents.async_set_updated_data([closed, dict(other, closed=True, status="Closed")])
            incidents.async_set_updated_data([closed])
            await hass.async_block_till_done(wait_background_tasks=True)
            assert len(received) == 4
            assert "Issue Resolved" in received[-1]["message"]
            assert "Kenridge" in received[-1]["message"]
            # A follow plus both closure options must still produce a single push.
            second = dict(local, id=4)
            incidents.async_set_updated_data([second])
            await hass.async_block_till_done(wait_background_tasks=True)
            await client.send_json(
                {
                    **command,
                    "id": 7,
                    "action": "save",
                    "phone": phone.entry_id,
                    "events": ["incident_resolved", "resolved"],
                    "following": [4],
                }
            )
            assert (await client.receive_json())["success"]
            incidents.async_set_updated_data([dict(second, status="Closed", closed=True)])
            await hass.async_block_till_done(wait_background_tasks=True)
            assert len(received) == 5
        if monitor:
            rt = entry.runtime_data
            assert rt.value("household") == "Pressure normal"
            await client.send_json(
                {
                    **command,
                    "id": 8,
                    "action": "save",
                    "phone": phone.entry_id,
                    "events": ["household", "recovery", "leak"],
                    "reserve": {"tank": "sensor.level", "capacity": 5000, "typical": 420},
                }
            )
            result = await client.receive_json()
            assert result["success"], result
            before = len(received)
            hass.states.async_set("sensor.pressure", "40", {"unit_of_measurement": "kPa"})
            await hass.async_block_till_done(wait_background_tasks=True)
            assert rt.value("household") == "Checking low pressure"
            now = datetime.now(UTC)
            rt.tick(now + timedelta(minutes=1))
            assert len(received) == before
            rt.tick(now + timedelta(minutes=2))
            rt.tick(now + timedelta(minutes=3))
            await hass.async_block_till_done(wait_background_tasks=True)
            assert rt.value("household") == "Possible interruption"
            assert (
                hass.states.get(
                    registry.async_get_entity_id("binary_sensor", DOMAIN, "supply_interruption")
                ).state
                == "on"
            )
            assert len(received) == before + 1
            alert = received[-1]["message"]
            assert "3.20" in alert and "0.4 bar" in alert
            assert "78%" in alert and "9.3 days" in alert
            assert ("local incident" in alert.lower()) == (region == "CPT")
            hass.states.async_set("sensor.pressure", "2.3", {"unit_of_measurement": "bar"})
            await hass.async_block_till_done()
            assert rt.value("household") == "Pressure normal"
            await hass.async_block_till_done(wait_background_tasks=True)
            assert "pressure recovered" in received[-1]["title"]
            before = len(received)
            hass.states.async_set("sensor.flow", "4", {"unit_of_measurement": "L/min"})
            await hass.async_block_till_done()
            now = datetime.now(UTC)
            rt.tick(now + timedelta(minutes=3))
            rt.tick(now + timedelta(minutes=4))
            await hass.async_block_till_done(wait_background_tasks=True)
            assert len(received) == before + 1
            assert "Possible household leak" in received[-1]["title"]
            assert (
                hass.states.get(
                    registry.async_get_entity_id("binary_sensor", DOMAIN, "possible_leak")
                ).state
                == "on"
            )
            assert "12 L" in received[-1]["message"]
            schedule = {"briefing": (now + timedelta(hours=2)).strftime("%H:%M")}
            await client.send_json(
                {
                    **command,
                    "id": 9,
                    "action": "save",
                    "phone": phone.entry_id,
                    "events": [],
                    "schedule": schedule,
                }
            )
            saved = await client.receive_json()
            assert saved["success"] and saved["result"]["schedule"] == schedule
            rt.tick(now)
            rt.tick(now)
            await hass.async_block_till_done(wait_background_tasks=True)
            assert len(received) == before + 2
            assert "Daily briefing" in received[-1]["title"]
            await client.send_json(
                {
                    **command,
                    "id": 10,
                    "action": "save",
                    "phone": phone.entry_id,
                    "schedule": {"from": "21:30"},
                }
            )
            assert not (await client.receive_json())["success"]
        options = await entries.options.async_init(entry.entry_id)
        assert options["type"] == FlowResultType.FORM
        assert await entries.async_unload(entry.entry_id)


@pytest.mark.usefixtures("enable_custom_integrations")
async def test_wizard_storage_budget_and_preparedness(hass, hass_ws_client, hass_admin_user):
    from types import SimpleNamespace

    from custom_components.ha_water_watch_za.analytics import SAST
    from custom_components.ha_water_watch_za.notifications import household_details

    async def read(self, source, options, point):
        if source in ("planned", "unplanned", "history"):
            return []
        if source == "restriction":
            return {"level": "Test"}
        return {"date": "2026-12-12", "percent": 61, "dams": []}

    phone = MockConfigEntry(
        domain="mobile_app", data={"device_name": "Phone", "user_id": hass_admin_user.id}
    )
    phone.add_to_hass(hass)
    received = []

    async def collect(call):
        received.append(call.data)

    hass.services.async_register("notify", "mobile_app_phone", collect)

    def state(name, value, unit="%"):
        hass.states.async_set("sensor." + name, str(value), {"unit_of_measurement": unit})

    state("main", 80)
    state("backup", 50, "kg")
    state("daily", 100, "L")
    package = "custom_components." + DOMAIN
    entries = hass.config_entries
    with (
        patch(package + ".providers.Client.read", read),
        patch(package + ".providers.Client.get", return_value={"features": []}),
    ):
        flow = await entries.flow.async_init(DOMAIN, context={"source": "user"})

        async def submit(**kw):
            return await entries.flow.async_configure(flow["flow_id"], kw)

        await submit(region="CPT")
        await submit(suburbs=["KENRIDGE"], tank_count=2, consumption=True)
        assert "tank_critical" in (await submit(tank_low=5, tank_critical=10))["errors"]
        await submit(typical_use=480, emergency=100)
        await submit(name="Primary", entity="sensor.main", capacity=1000)
        assert "entity" in (await submit(entity="sensor.main"))["errors"]
        await submit(name="Garden", entity="sensor.backup", capacity=2000, included=False)
        await submit(usage_meter="sensor.daily", costs=True)
        assert (await submit(blocks=2.1))["errors"]["blocks"] == "whole_number"
        await submit(billing_day=datetime.now(SAST).day, blocks=3, budget=20)
        await submit(rate=0)
        await submit(start=1, rate=10)
        assert "start" in (await submit(start=1, rate=20))["errors"]
        review = await submit(start=2, rate=20)
        assert "Expected %" in review["description_placeholders"]["readings"]
        state("backup", 50)
        assert "Ready" in (await submit(action="refresh"))["description_placeholders"]["status"]
        entry = (await submit(action="save"))["result"]
        await hass.async_block_till_done(wait_background_tasks=True)
        rt = entry.runtime_data
        assert rt.value("combined_storage") == 1800
        assert rt.value("cycle_cost") == 0
        assert rt.supports("preparedness")
        assert len(rt.options["tanks"]) == 2
        now = datetime.now(UTC)
        restricted = SimpleNamespace(permissions=SimpleNamespace(check_entity=lambda *a: False))
        limited = household_details(restricted, rt, now)
        assert not any(limited.values())
        client = await hass_ws_client(hass)
        await client.send_json(
            {
                "id": 1,
                "type": DOMAIN + "/dashboard",
                "action": "save",
                "phone": phone.entry_id,
                "events": ["tank_low", "tank_critical", "budget", "day", "preparedness"],
            }
        )
        response = await client.receive_json()
        assert response["success"], response
        data = response["result"]
        assert data["reserves"]["available"] == 800
        assert data["reserves"]["days"] == 1.5
        assert data["billing"]["complete"]
        state("main", 20)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert "Tank level low" in received[-1]["title"]
        state("main", 5)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert "Tank level critical" in received[-1]["title"]
        state("daily", 3000, "L")
        await hass.async_block_till_done(wait_background_tasks=True)
        assert rt.value("cycle_cost") == 30
        assert "budget" in received[-1]["title"]
        assert len(received) == 3
        row = dict(
            id=1001,
            title="Valve replacement",
            status="Scheduled",
            area="Kenridge",
            planned=True,
            closed=False,
            local=True,
            start=(now + timedelta(hours=24)).isoformat(),
            end=(now + timedelta(hours=36)).isoformat(),
        )
        rt.feeds["planned"].async_set_updated_data([row])
        rt.tick(now + timedelta(seconds=1))
        rt.tick(now + timedelta(seconds=31))
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len(received) == 4
        assert "Short by 290 L" in received[-1]["message"]
        opts = await entries.options.async_init(entry.entry_id)

        async def configure(**kw):
            return await entries.options.async_configure(opts["flow_id"], kw)

        await configure(region="CPT")
        await configure(suburbs=["KENRIDGE"])
        await configure()
        await configure(entity="sensor.main")
        await configure(entity="sensor.backup")
        await configure(usage_meter="sensor.daily")
        await configure()
        await configure(rate=0)
        await configure(start=1, rate=10)
        await configure(start=2, rate=20)
        assert (await configure(action="save"))["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done(wait_background_tasks=True)
        assert entry.options["tanks"] == entry.data["tanks"]
        assert entry.options["tiers"] == entry.data["tiers"]
        opts = await entries.options.async_init(entry.entry_id)
        assert (await configure(region="CPT", section="reserve"))["step_id"] == "reserve"
        assert (await configure(tank_low=30))["step_id"] == "review"
        await configure(action="save")
        await hass.async_block_till_done(wait_background_tasks=True)
        assert entry.options["tank_low"] == 30 and entry.options["tiers"] == entry.data["tiers"]
        assert entry.runtime_data.value("cycle_cost") == 30
        assert len(received) == 4
        assert await entries.async_unload(entry.entry_id)


@pytest.mark.usefixtures("enable_custom_integrations")
async def test_locations_calendar_and_private_logs(hass, hass_ws_client, hass_admin_user):
    now = datetime.now(UTC)
    empty = dict(latest=now.isoformat(), rows=[])

    async def read(self, source, options, point):
        if source in ("planned", "unplanned", "history"):
            return []
        if source == "TSH":
            return empty
        if source == "restriction":
            return {"level": "Test"}
        return {"date": "2026-12-12", "percent": 61, "dams": []}

    phone = MockConfigEntry(
        domain="mobile_app", data={"device_name": "Phone", "user_id": hass_admin_user.id}
    )
    phone.add_to_hass(hass)
    received = []

    async def collect(call):
        received.append(call.data)

    hass.services.async_register("notify", "mobile_app_phone", collect)
    package = "custom_components." + DOMAIN
    hass.states.async_set("sensor.tank", "40", {"unit_of_measurement": "%"})
    entries = hass.config_entries
    with (
        patch(package + ".providers.Client.read", read),
        patch(package + ".providers.Client.get", return_value={"features": []}),
    ):
        flow = await entries.flow.async_init(DOMAIN, context={"source": "user"})

        async def submit(**kw):
            return await entries.flow.async_configure(flow["flow_id"], kw)

        await submit(region="CPT")
        await submit(suburbs=["KENRIDGE"], watch=True, tank_count=1)
        await submit(typical_use=480)
        await submit(entity="sensor.tank", capacity=1000)
        assert (await submit(place_count=2, calendar_reserve=True))["step_id"] == "place"
        assert (
            "radius"
            in (await submit(name="Work", city="TSH", areas="Newlands", radius=1))["errors"]
        )
        await submit(
            name="Work",
            city="TSH",
            areas="Newlands",
            pin={"latitude": -25.8, "longitude": 28.2},
            marker=True,
        )
        await submit(name="Family", city="CPT", areas="Durbanville")
        entry = (await submit(action="save"))["result"]
        await hass.async_block_till_done(wait_background_tasks=True)
        rt = entry.runtime_data
        work, family = entry.data["places"]
        client = await hass_ws_client(hass)

        async def dashboard(i, **kw):
            await client.send_json({"type": DOMAIN + "/dashboard", "id": i, **kw})
            return await client.receive_json()

        result = (await dashboard(1))["result"]
        assert len(result["places"]) == 2 and result["places"][0]["point"] == [28.2, -25.8]
        assert result["places"][1]["point"] is None
        assert not (await dashboard(2, action="save", places=["fake"], phone=phone.entry_id))[
            "success"
        ]
        assert (await dashboard(3, action="save", places=[work["key"]], phone=phone.entry_id))[
            "success"
        ]
        result = await dashboard(4, action="log_start", place=work["key"])
        assert result["result"]["manual"][0]["end"] is None
        assert not (await dashboard(5, action="log_start", place=work["key"]))["success"]
        assert (await dashboard(6, action="log_end", place=work["key"]))["result"]["manual"][0][
            "end"
        ]
        assert (await dashboard(7, action="off"))["result"]["manual"]
        await dashboard(8, action="save", places=[work["key"]], phone=phone.entry_id)
        row = dict(
            id=105,
            title="Service work",
            area="Kenridge",
            planned=True,
            start=(now + timedelta(hours=5)).isoformat(),
            end=(now + timedelta(hours=9)).isoformat(),
            closed=False,
            status="Scheduled",
            local=True,
            detail="Work",
        )
        event = dict(
            row, id="event1", published=now.isoformat(), area="Newlands", place=work["key"]
        )
        rt.feeds["TSH"].async_set_updated_data(dict(empty, rows=[event]))
        rt.feeds["planned"].async_set_updated_data(
            [row, dict(row, id=106, local=False, places=[family["key"]], area="Durbanville")]
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len(received) == 1 and "Work" in received[0]["title"]
        registry = er.async_get(hass)

        def calendar(key):
            return registry.async_get_entity_id("calendar", DOMAIN, "maintenance_" + key)

        home = calendar("home")
        office = calendar(work["key"])
        other = calendar(family["key"])
        assert home and office and other
        assert "Estimated use 80 L" in hass.states.get(home).attributes["description"]
        assert hass.states.get(office).attributes["location"] == "Newlands"
        assert "reserve" not in hass.states.get(office).attributes["description"]
        assert hass.states.get(other).attributes["location"] == "Durbanville"

        async def query(start, end):
            result = await hass.services.async_call(
                "calendar",
                "get_events",
                {
                    "entity_id": home,
                    "start_date_time": start.isoformat(),
                    "end_date_time": end.isoformat(),
                },
                blocking=True,
                return_response=True,
            )
            return result[home]["events"]

        assert len(await query(now, now + timedelta(days=1))) == 1
        assert not await query(now, now + timedelta(hours=5))
        rt.feeds["planned"].async_set_updated_data(
            [dict(row, end=(now + timedelta(hours=12)).isoformat())]
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        assert "Estimated use 140 L" in hass.states.get(home).attributes["description"]
        rt.feeds["planned"].async_set_updated_data([dict(row, closed=True)])
        await hass.async_block_till_done(wait_background_tasks=True)
        assert not await query(now, now + timedelta(days=1))
        assert await entries.async_unload(entry.entry_id)


@pytest.mark.usefixtures("enable_custom_integrations")
async def test_rain_garden(hass, hass_ws_client, hass_admin_user):
    from types import SimpleNamespace

    from homeassistant.core import SupportsResponse

    from custom_components.ha_water_watch_za.analytics import SAST
    from custom_components.ha_water_watch_za.notifications import household_details

    async def read(self, source, options, point):
        return {"date": "2026-12-12", "percent": 61, "dams": []}

    phone = MockConfigEntry(
        domain="mobile_app", data={"device_name": "Garden", "user_id": hass_admin_user.id}
    )
    phone.add_to_hass(hass)
    received = []

    async def notify(call):
        received.append(call.data)

    hass.services.async_register("notify", "mobile_app_garden", notify)
    rain = [2, 12, 0, 0, 0, 0, 0]

    async def local_forecast(call):
        assert call.data["type"] == "daily"
        return {
            "weather.home": {
                "forecast": [
                    dict(
                        datetime=(datetime.now(SAST).date() + timedelta(days=i)).isoformat(),
                        precipitation=n,
                    )
                    for i, n in enumerate(rain)
                ]
            }
        }

    hass.services.async_register(
        "weather", "get_forecasts", local_forecast, supports_response=SupportsResponse.ONLY
    )
    hass.states.async_set("weather.home", "rainy", {"precipitation_unit": "mm"})
    for name, val, unit in [
        ("tank", 50, "%"),
        ("soil", 12, "%"),
        ("mains", 300, "L"),
        ("rain", 100, "L"),
    ]:
        hass.states.async_set("sensor." + name, str(val), {"unit_of_measurement": unit})
    entries = hass.config_entries
    with patch("custom_components." + DOMAIN + ".providers.Client.read", read):
        flow = await entries.flow.async_init(DOMAIN, context={"source": "user"})

        async def submit(**kw):
            return await entries.flow.async_configure(flow["flow_id"], kw)

        await submit(region="G")
        await submit(tank_count=1, consumption=True, edit_garden=True)
        await submit(typical_use=0)
        await submit(entity="sensor.tank", capacity=1000)
        await submit(usage_meter="sensor.mains", costs=True)
        await submit(blocks=1)
        assert (await submit(rate=30))["step_id"] == "garden"
        assert "weather" in (await submit(roof_count=1))["errors"]
        assert "rain_meter" in (await submit(rain_meter="sensor.mains"))["errors"]
        await submit(weather="weather.home", roof_count=1, zone_count=1, rain_meter="sensor.rain")
        await submit(area=200, tank="sensor.tank")
        assert "weekdays" in (await submit(weekdays=[]))["errors"]
        assert (await submit(soil="sensor.soil", name="Herbs"))["step_id"] == "review"
        entry = (await submit(action="save"))["result"]
        await hass.async_block_till_done(wait_background_tasks=True)
        rt = entry.runtime_data
        assert rt.garden.values["overflow"] == 1880
        assert rt.value("collection") == 340
        reg = er.async_get(hass)

        def entity(key, platform="sensor"):
            return hass.states.get(reg.async_get_entity_id(platform, DOMAIN, key))

        for key in (
            "collection",
            "local_rain",
            "headroom",
            "overflow",
            "rain_used",
            "rain_savings",
            "independence",
        ):
            assert entity(key)
        assert entity("watering", "binary_sensor").state == "on"
        assert entity("rain_delay", "binary_sensor").state == "off"
        restricted = SimpleNamespace(permissions=SimpleNamespace(check_entity=lambda *a: False))
        assert household_details(restricted, rt, datetime.now(UTC))["garden"] is None
        client = await hass_ws_client(hass)
        cmd = {"type": DOMAIN + "/dashboard"}
        await client.send_json(dict(cmd, id=1))
        data = (await client.receive_json())["result"]
        assert "overflow" in data["labels"]
        zone = data["garden"]["zones"][0]
        assert zone["name"] == "Herbs"
        await client.send_json(dict(cmd, id=2, action="watered", zone=zone["key"]))
        assert (await client.receive_json())["result"]["garden"]["zones"][0]["action"] == "skip"
        await client.send_json(
            dict(cmd, id=3, action="save", phone=phone.entry_id, events=["overflow"])
        )
        assert (await client.receive_json())["success"]
        rain[0] = 6
        await rt.refresh_weather()
        await rt.refresh_weather()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len(received) == 1 and "520 L" in received[0]["message"]
        rain.clear()
        await rt.refresh_weather()
        assert rt.garden.data["error"] and entity("overflow").state == "unknown"
        opts = await entries.options.async_init(entry.entry_id)

        async def configure(**kw):
            return await entries.options.async_configure(opts["flow_id"], kw)

        await configure(region="G", section="garden")
        await configure(enabled=False)
        await configure(action="save")
        await hass.async_block_till_done(wait_background_tasks=True)
        assert "garden" not in entry.options and entry.options["tiers"] == entry.data["tiers"]
        assert await entries.async_unload(entry.entry_id)
