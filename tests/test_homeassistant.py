"""Integration lifecycle, device triggers and authenticated card commands on HA Core."""

from unittest.mock import patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_water_watch_za import device_trigger
from custom_components.ha_water_watch_za.const import DOMAIN


@pytest.mark.usefixtures("enable_custom_integrations")
@pytest.mark.parametrize("region", ["G", "CPT"])
async def test_setup(hass, hass_ws_client, hass_admin_user, region):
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
        result = await entries.flow.async_configure(form["flow_id"], opts)
        entry = result["result"]
        await hass.async_block_till_done(wait_background_tasks=True)
        assert entry.state == ConfigEntryState.LOADED
        if region == "CPT":
            assert entry.runtime_data.feeds["unplanned"].update_interval.total_seconds() == 210
            assert entry.runtime_data.feeds["planned"].update_interval.total_seconds() == 3600
        (dev,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        offered = await device_trigger.async_get_triggers(hass, dev.id)
        assert len(offered) == (9 if region == "CPT" else 1)
        client = await hass_ws_client(hass)
        command = {"type": DOMAIN + "/dashboard"}
        await client.send_json({**command, "id": 1})
        response = await client.receive_json()
        assert response["success"], response
        assert response["result"]["feeds"]["province"]["percent"] == 61
        assert response["result"]["city"] == (region == "CPT")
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
        options = await entries.options.async_init(entry.entry_id)
        assert options["type"] == FlowResultType.FORM
        assert await entries.async_unload(entry.entry_id)
