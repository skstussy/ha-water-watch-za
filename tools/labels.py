"""Generate the matching English UI strings."""

import json
from pathlib import Path

from custom_components.ha_water_watch_za.const import TRIGGERS

base = Path("custom_components/ha_water_watch_za")
region = {
    "title": "Choose coverage",
    "description": "Choose Cape Town for municipal alerts and six main dams. Provincial views show the DWS weekly storage report. Household readings work in every region.",
    "data": {"region": "Coverage"},
}
settings = {
    "title": "{region}",
    "description": "{advice} Slower refresh settings reduce public service requests.",
    "data": {
        "suburbs": "Watch suburbs",
        "radius": "Also include incidents within this many km of home",
        "rainfall": "Seven-day dam rainfall outlook",
        "marker": "Show approximate home on the map",
        "threshold": "Low storage alert below (%)",
        "supply_pressure": "Monitor household pressure (optional)",
        "supply_flow": "Household flow rate (optional)",
        "low_bar": "Low pressure below (bar)",
        "low_minutes": "Minutes of sustained low pressure",
        "recovery_minutes": "Minutes of stable pressure before recovery (0 for immediate)",
        "usage_meter": "Consumption meter",
        "meter_total": "Meter reports a running total",
        "daily_target": "Daily target in litres (0 disables)",
        "leak_watch": "Detect unusual flow and possible leaks",
        "leak_rate": "Minimum continuous flow (L/min)",
        "leak_minutes": "Continuous flow duration (minutes)",
        "night_minutes": "Overnight duration (minutes, midnight to 05:00 SAST)",
        "spike_rate": "High flow for two minutes (L/min)",
        "irrigation": "Pause leak detection during irrigation (optional)",
        "planned": "Planned work refresh (minutes)",
        "unplanned": "Unplanned incident refresh (seconds)",
        "storage": "Cape Town dam refresh (minutes)",
        "restriction": "Restriction refresh (minutes)",
        "province": "DWS report refresh (minutes)",
    },
    "data_description": {
        "rainfall": "Optional Open-Meteo forecast for six public dam locations every six hours. Free for non-commercial use.",
        "marker": "Users who can read the overview sensor can see this marker. Coordinates are never sent to providers.",
        "radius": "Set to 0 for suburb matching only. Distances use estimated affected areas.",
        "suburbs": "Select multiple suburbs to include work, school or family. Review the suggested location.",
        "threshold": "Triggers when the selected region crosses below the threshold.",
        "supply_pressure": "Select a mains pressure sensor for background monitoring and optional phone alerts. The household status is a shared sensor. Clear this field to disable pressure monitoring.",
        "supply_flow": "Select a flow rate sensor for pressure context or leak detection. Leak detection needs updates at least every five minutes.",
        "usage_meter": "Choose a daily water meter that resets at midnight SAST, or enable running total below for a cumulative meter. Litres, kL and m³ are supported. History starts here and is stored locally.",
        "leak_watch": "Requires a flow rate sensor. Review the thresholds below for your plumbing. The alert is advisory and does not operate valves.",
        "irrigation": "Select a switch, binary sensor or valve. Detection pauses while active or unavailable. Consumption still counts.",
        "low_bar": "Adjust for your supply. Monitoring rearms 0.1 bar above this threshold.",
    },
}


def section(title, description, keys, extra=None):
    labels = {k: settings["data"][k] for k in keys.split()}
    info = {k: v for k, v in settings["data_description"].items() if k in labels}
    return {
        "title": title,
        "description": description,
        "data": {**labels, **(extra or {})},
        **({"data_description": info} if info else {}),
    }


steps = {
    "garden": section(
        "Rain & Garden",
        "Choose a local daily forecast for roof estimates. Optional meters and zones work independently. Use a separate rainwater outlet meter and a mains-only consumption meter for savings. Disable to remove this section and its history.",
        "",
        {
            "enabled": "Enable Rain & Garden",
            "weather": "Home weather with daily rainfall amounts",
            "gauge": "Rain today, resetting at midnight SAST (mm or in)",
            "roof_count": "Roof sections (0–12)",
            "zone_count": "Garden zones (0–12)",
            "draw": "Expected use from connected tanks (L/day, 0 for no draw)",
            "rain_meter": "Rainwater used in place of mains water (L, kL or m³)",
            "rain_total": "Rainwater meter reports a running total",
            "investment": "Installation cost (R, 0 disables payback)",
            "monthly_goal": "Monthly mains water saving target (L, 0 disables)",
            "annual_goal": "Annual mains water saving target (L, 0 disables)",
        },
    ),
    "roof": section(
        "Roof {index} of {count}",
        "Enter the horizontal catchment area. Each section can drain into one shared tank. Split the area if gutters lead to different tanks. First flush is deducted once per wet day after efficiency losses.",
        "",
        {
            "name": "Section name",
            "area": "Area (m²)",
            "efficiency": "Collection efficiency (%)",
            "flush": "First flush (L)",
            "tank": "Destination",
        },
    ),
    "zone": section(
        "Garden zone {index} of {count}",
        "Select locally permitted days and set your own targets. Water Watch reads the watering indicator to remember the last run. It never operates equipment.",
        "",
        {
            "name": "Zone name",
            "kind": "Planting",
            "soil": "Soil moisture sensor (%)",
            "target": "Skip watering from this moisture level (%)",
            "watering": "Watering indicator (optional)",
            "interval": "Minimum days between watering and rain lookback (1–14)",
            "need": "Water needed per interval (mm)",
            "weekdays": "Permitted watering days",
        },
    ),
    "locations": section(
        "Watch locations and calendars",
        "Add places beyond your main profile. Reducing the count removes the last places. Names, areas and enabled pins are shared with dashboard users. For home maintenance, optionally include household demand and storage in the shared Cape Town calendar.",
        "",
        {
            "place_count": "Named locations (0–8)",
            "calendar_reserve": "Share home reserve estimates with calendar readers",
        },
    ),
    "place": section(
        "Location {index} of {count}",
        "Enter comma-separated suburb or reservoir names. Cape Town also supports radius matching around a pin. Other cities match published text only. Ekurhuleni offers an official link only. Subscribe using the dashboard bell.",
        "",
        {
            "name": "Location name",
            "city": "Municipality",
            "areas": "Areas to watch",
            "pin": "Map position (optional)",
            "radius": "Cape Town radius in km (0 disables)",
            "marker": "Show this pin to dashboard users",
        },
    ),
    "settings": section(
        "{region} · Location and features",
        "{advice} Select the sections to configure. Leave existing features enabled to keep them. Reducing the tank count removes the last tanks. Card-only tanks stay on the dashboard.",
        "suburbs radius rainfall marker threshold",
        {
            "tank_count": "Shared tanks (0–12)",
            "consumption": "Consumption and billing",
            "supply": "Supply monitoring and leak watch",
            "custom_refresh": "Edit data source refresh intervals",
            "watch": "Set up watch locations and maintenance calendars",
            "edit_garden": "Set up or edit Rain & Garden",
        },
    ),
    "reserve": section(
        "Water storage",
        "Thresholds apply to each shared tank. Reserve estimates use your last seven complete days of consumption when available. Leave typical use at zero to wait for history.",
        "",
        {
            "tank_low": "Low level (%)",
            "tank_critical": "Critical level (%)",
            "typical_use": "Fallback use (L/day)",
            "emergency": "Emergency reserve to keep aside (L)",
        },
    ),
    "tank": section(
        "Tank {index} of {count}",
        "Select a sensor reporting 0–100%. Include only tanks that can supply the household during an interruption.",
        "",
        {
            "name": "Tank name",
            "entity": "Level sensor",
            "capacity": "Capacity in litres",
            "included": "Include in outage planning",
        },
    ),
    "consumption": section(
        "Consumption and targets",
        "Daily readings stay on this Home Assistant instance. Changing meter or meter type starts a new history.",
        "usage_meter meter_total daily_target",
        {"costs": "Estimate municipal water costs"},
    ),
    "billing": section(
        "Billing cycle and budget",
        "Use tax-inclusive rand amounts from your own tariff. Use one block for a flat rate. Day 29–31 moves to the last day of shorter months.",
        "",
        {
            "billing_day": "Cycle starts on day",
            "fixed_charge": "Fixed charges per cycle (R)",
            "sewer_rate": "Sanitation per kL (R)",
            "budget": "Cycle budget (R, 0 disables)",
            "blocks": "Number of tariff blocks (1–12)",
        },
    ),
    "tier": section(
        "Tariff block {index} of {count}",
        "{note} Only consumption in this block uses its rate. Enter zero for a free allowance. The last block has no upper limit.",
        "",
        {"start": "Block begins at (kL)", "rate": "Water rate per kL (R)"},
    ),
    "supply": section(
        "Supply monitoring",
        "Pressure and leak detection can run independently.",
        "supply_pressure supply_flow low_bar low_minutes recovery_minutes leak_watch leak_rate leak_minutes night_minutes spike_rate irrigation",
    ),
    "sources": section(
        "Data sources",
        "Slower refresh settings reduce requests to public services.",
        "planned unplanned storage restriction province",
    ),
    "review": section(
        "Diagnostics and notifications",
        "**{status}**\n\n{readings}\n\nReview units and unavailable sensors before saving. To set up private phone alerts, quiet hours and delivery times, open the bell on your dashboard after saving.",
        "",
        {"action": "Finish setup"},
    ),
}
errors = {
    "need_weather": "Select a weather entity with daily rainfall amounts for roof estimates.",
    "need_separate_meter": "Choose a separate meter for rainwater use.",
    "need_days": "Choose at least one permitted watering day.",
    "need_garden": "Choose a forecast, gauge, rainwater meter or garden zone.",
    "place_name": "Enter a distinct name of up to 40 characters.",
    "place_area": "Choose up to 20 area names, each 2–80 characters, or use a Cape Town radius.",
    "radius_city": "Only Cape Town has mapped notice boundaries. Set the radius to zero.",
    "need_pin": "Choose a South African map position for radius matching or a visible pin.",
    "whole_number": "Enter a whole number.",
    "tank_limit": "Critical level must be below the low level.",
    "duplicate": "Select a different sensor for each tank.",
    "tank_name": "Enter a name of 1 to 60 characters.",
    "tier_order": "Each block must begin above the previous one.",
    "choose_area": "Select at least one suburb or enter a non-zero radius.",
    "need_flow": "Select a flow rate sensor for leak detection.",
    "spike_limit": "Choose a spike threshold above the continuous flow threshold.",
}
labels = {
    "title": "Water Watch ZA",
    "config": {
        "step": {"user": region, **steps},
        "error": errors,
        "abort": {
            "already_configured": "Water Watch ZA is configured. Use Configure to change coverage."
        },
    },
    "options": {
        "step": {
            "init": {
                **region,
                "description": "Choose one section to edit or review all settings. Changing coverage opens the full wizard. Set up your own phone in the dashboard bell.",
                "data": {**region["data"], "section": "Section"},
            },
            **steps,
        },
        "error": errors,
    },
    "device_automation": {"trigger_type": TRIGGERS},
}
for f in ("strings.json", "translations/en.json"):
    (base / f).write_text(
        json.dumps(labels, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n"
    )
