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
        "usage_meter": "Consumption meter (optional)",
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
errors = {
    "choose_area": "Select at least one suburb or enter a non-zero radius.",
    "need_flow": "Select a flow rate sensor for leak detection.",
    "spike_limit": "Choose a spike threshold above the continuous flow threshold.",
}
labels = {
    "title": "Water Watch ZA",
    "config": {
        "step": {"user": region, "settings": settings},
        "error": errors,
        "abort": {
            "already_configured": "Water Watch ZA is configured. Use Configure to change coverage."
        },
    },
    "options": {"step": {"init": region, "settings": settings}, "error": errors},
    "device_automation": {"trigger_type": TRIGGERS},
}
for f in ("strings.json", "translations/en.json"):
    (base / f).write_text(
        json.dumps(labels, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n"
    )
