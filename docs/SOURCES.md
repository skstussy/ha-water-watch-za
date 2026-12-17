# Sources and attribution

Water Watch ZA is an independent Home Assistant project. The public services below are operated by their respective publishers. Availability, schemas and terms can change. The integration uses HTTPS, needs no API credentials and sends no home coordinates to providers.

## Cape Town

- **Water and sanitation notices** — [City of Cape Town service alerts](https://github.com/cityofcapetown/service-alerts-connector). The integration reads the current [unplanned](https://service-alerts.cct-datascience.xyz/v1.3/service-alerts/current/unplanned) and [planned](https://service-alerts.cct-datascience.xyz/v1.3/service-alerts/current/planned) feeds. It filters to Water & Sanitation and excludes closed and resolved records from open counts. Inferred suburbs, locations and simplified boundaries are indicative. City updates can lag conditions.
- **Suburbs** — [City of Cape Town official suburb layer](https://citymaps.capetown.gov.za/agsext/rest/services/Search_Layers/SL_WGDB_OFC_SBRB/MapServer/layers). The bundled list is derived from the City suburb names, trimmed, uppercased and sorted. During setup, a query for the full boundary layer allows local matching. See the [City open data terms](https://www.capetown.gov.za/General/Terms-of-use-open-data).
- **Six major dams, history and reported restrictions** — City of Cape Town data via the independent [Water Dashboard](https://www.waterdashboard.co.za/widget). The integration reads its [summary](https://www.waterdashboard.co.za/api/v1/summary), [dam breakdown](https://www.waterdashboard.co.za/api/v1/dams) and history. Dates are shown with readings. Check the [official City guidance](https://www.capetown.gov.za/family-and-home/greener-living/water-wise-in-the-home/water-restrictions-explained/) for applicable restrictions.
- **Relief** — Both local terrain images are derived from [Mapzen Terrain Tiles on AWS](https://registry.opendata.aws/terrain-tiles/) accessed on 16–17 December 2026. Global GMTED2010 and SRTM courtesy of the U.S. Geological Survey. ETOPO1 courtesy of NOAA. [Terrain attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). No external map tiles are requested at runtime.

- **Rainfall** — [Open-Meteo](https://open-meteo.com/) data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Optional for non-commercial use under the [free API terms](https://open-meteo.com/en/terms). A single request covers six public dam points. Each day's value adds the forecast rain and showers in millimetres. Grid cells can be shared between nearby dams. This is a point forecast, not a runoff model. The public locations are based on the published positions of [Steenbras Lower](https://en.wikipedia.org/wiki/Steenbras_Dam), [Steenbras Upper](https://en.wikipedia.org/wiki/Steenbras_Upper_Dam), [Voëlvlei](https://en.wikipedia.org/wiki/Vo%C3%ABlvlei_Dam), [Theewaterskloof](https://en.wikipedia.org/wiki/Theewaterskloof_Dam), [Berg River](https://en.wikipedia.org/wiki/Berg_River_Dam) and [Wemmershoek](https://en.wikipedia.org/wiki/Wemmershoek_Dam).

## South Africa

The [Department of Water and Sanitation](https://www.dws.gov.za/Hydrology/Weekly/SumProvince.aspx) publishes weekly tables for each province. The integration uses the reported total, individual percentages, previous week and last year. It preserves the latest-available marker and readings above full capacity. The reports cover selected dams and dates may differ. A provincial figure cannot predict supply to an individual property.

| Province | Weekly table |
| --- | --- |
| Eastern Cape | [DWS report](https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region=EC) |
| Free State | [DWS report](https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region=FS) |
| Gauteng | [DWS report](https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region=G) |
| KwaZulu-Natal | [DWS report](https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region=KN) |
| Limpopo | [DWS report](https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region=LP) |
| Mpumalanga | [DWS report](https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region=M) |
| Northern Cape | [DWS report](https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region=NC) |
| North West | [DWS report](https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region=NW) |
| Western Cape | [DWS report](https://www.dws.gov.za/Hydrology/Weekly/ProvinceWeek.aspx?region=WC) |

### Station matching

Locations are drawn from the [DWS hydrological station catalogues](https://www.dws.gov.za/Hydrology/Verified/HyCatalogue.aspx). The repository bundles station IDs and positions for offline plotting. The Elands Drift entry Q5L001 uses the approximate site of its newer station Q5R001 on the same river. Stations without a verified location stay in the list. The map does not guess locations from names.

The weekly table of 14 December 2026 contained 224 rows across nine provinces. [DWS identifies Ceres as H1R003](https://www.dws.gov.za/Hydrology/Verified/dwafapp2_wma/WMA6_Breede-Olifants_Reservoir.pdf#page=8). The Western Cape table also labelled S7R001, S7R002 and S7R003 as Ceres. These three codes belong to Eastern Cape dams in the [national register](https://www.dws.gov.za/drought/docs/Weekly20251215.pdf#page=9). The integration flags and excludes them when mislabelled as Ceres.

The same dam name and river can appear under multiple station codes. The integration groups these, keeping secondary readings inspectable. For Boesmanskrantz, Glen Melville and Macubeni the primary IDs match the newer DWS catalogue. Other groups prefer a current row, then sort by ID. The 14 December sample produced 218 groups, including 44 in the Western Cape and 44 in the Eastern Cape. Counts can change. No readings from separate stations are averaged or added, and the DWS provincial total remains as published.

### Municipal coverage outside Cape Town

The Gauteng, Eastern Cape and KwaZulu-Natal profiles link to [Johannesburg Water](https://www.johannesburgwater.co.za/daily-water-notices/), [Tshwane](https://www.tshwane.gov.za/?cat=60), [Nelson Mandela Bay](https://www.nelsonmandelabay.gov.za/alerts) and [eThekwini](https://www.durban.gov.za/pages/government/media) where relevant. These pages vary in format and freshness. They open only on request. Water Watch does not infer a live municipal supply state from these pages.

See [refresh and service health](MANUAL.md#refresh-settings-and-service-health) for request intervals and backoff. The MIT licence applies to the project code. External data remains subject to its publishers' terms.
