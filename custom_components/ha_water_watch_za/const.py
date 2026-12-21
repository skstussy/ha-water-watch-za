"""Water Watch ZA. Source codes are the region identifiers used by DWS."""

DOMAIN = "ha_water_watch_za"
NAME = "Water Watch ZA"
PROVINCES = {
    "EC": "Eastern Cape",
    "FS": "Free State",
    "G": "Gauteng",
    "KN": "KwaZulu-Natal",
    "LP": "Limpopo",
    "M": "Mpumalanga",
    "NW": "North West",
    "NC": "Northern Cape",
    "WC": "Western Cape",
}
REGIONS = {"CPT": "Cape Town · City alerts & dams", **PROVINCES}
GARDEN_TRIGGERS = {
    "overflow": "Tank overflow forecast",
    "watering": "Garden watering recommended",
    "rain_delay": "Delay watering for rain",
}
TRIGGERS = {
    **GARDEN_TRIGGERS,
    "tank_low": "Tank level low",
    "tank_critical": "Tank level critical",
    "budget": "Water budget reached",
    "recovery": "Household pressure recovered",
    "leak": "Possible household leak",
    "household": "Sustained low household pressure",
    "overdue": "Local incident overdue",
    "incident": "New local incident",
    "planned": "New planned work",
    "day": "Maintenance in 24 hours",
    "hour": "Maintenance in one hour",
    "crew": "Crew on site",
    "forecast": "Forecast end changed",
    "resolved": "City reports resolved or closed",
    "low": "Storage falls below threshold",
    "restriction": "Restriction level changed",
}
# The narrower closure preference uses the same event as the existing general alert.
ALERTS = {
    **TRIGGERS,
    "preparedness": "Check reserve before local work (24 h)",
    "incident_resolved": "Local incident resolved or closed",
}
# Incident frequency is in seconds. All other settings use minutes.
INTERVALS = {
    "unplanned": (210, 210, 900, 30),
    "planned": (60, 60, 180, 30),
    "storage": (360, 60, 1440, 60),
    "restriction": (720, 60, 1440, 60),
    "province": (1440, 360, 2880, 360),
}
CLOSED = {"Closed", "Issue Resolved"}
GIS = "https://citymaps.capetown.gov.za/agsext/rest/services/Search_Layers/SL_WGDB_OFC_SBRB/MapServer/0/query?where=1%3D1&outFields=OFC_SBRB_NAME&returnGeometry=true&outSR=4326&geometryPrecision=5&maxAllowableOffset=0.00015&f=geojson"
CITY = "https://service-alerts.cct-datascience.xyz/v1.3/service-alerts/current/"
DAMS = "https://www.waterdashboard.co.za/api/v1/"
DWS = "https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region="
GARDEN_SENSORS = {
    "local_rain": ("Forecast rainfall today", "weather-rainy"),
    "collection": ("Expected rainwater collection today", "water-plus"),
    "headroom": ("Available tank capacity", "storage-tank"),
    "overflow": ("Predicted overflow in seven days", "water-alert"),
    "rain_used": ("Rainwater used this month", "water-check"),
    "rain_savings": ("Estimated monthly rainwater savings", "cash"),
    "independence": ("Water independence", "percent"),
}
SENSORS = {
    **GARDEN_SENSORS,
    "assessment": ("Supply assessment", "water-check"),
    "combined_storage": ("Combined tank storage", "storage-tank"),
    "cycle_cost": ("Estimated cycle cost", "cash"),
    "daily_consumption": ("Daily consumption", "water"),
    "storage_trend": ("Storage trend", "chart-line"),
    "household": ("Household water supply", "water-pump"),
    "supply": ("Local supply notices", "water-check"),
    "incidents_30d": ("Local incidents in 30 days", "calendar-month"),
    "duration_30d": ("Observed incident time in 30 days", "timer-outline"),
    "overview": ("Water Watch", "water-circle"),
    "storage": ("Dam storage", "waves"),
    "province": ("Provincial storage", "terrain"),
    "unplanned": ("Local incidents", "pipe-leak"),
    "planned": ("Local maintenance", "wrench-clock"),
    "next_start": ("Next maintenance", "calendar-clock"),
    "forecast": ("Next forecast end", "clock-outline"),
    "restriction": ("Water restrictions", "water-alert"),
    "health": ("Data sources", "access-point-network"),
}
