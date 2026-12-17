# Sources and attribution

Water Watch ZA is an independent Home Assistant project. The public services below are operated by their respective publishers. Availability, schemas and terms can change. The integration uses HTTPS, needs no API credentials and sends no home coordinates to providers.

## Cape Town

- **Water and sanitation notices** — [City of Cape Town service alerts](https://github.com/cityofcapetown/service-alerts-connector). The integration reads the current [unplanned](https://service-alerts.cct-datascience.xyz/v1.3/service-alerts/current/unplanned) and [planned](https://service-alerts.cct-datascience.xyz/v1.3/service-alerts/current/planned) feeds. It filters to Water & Sanitation and excludes closed and resolved records from open counts. Inferred suburbs, locations and simplified boundaries are indicative. City updates can lag conditions.
- **Suburbs** — [City of Cape Town official suburb layer](https://citymaps.capetown.gov.za/agsext/rest/services/Search_Layers/SL_WGDB_OFC_SBRB/MapServer/layers). The bundled list is derived from the City suburb names, trimmed, uppercased and sorted. During setup, a query for the full boundary layer allows local matching. See the [City open data terms](https://www.capetown.gov.za/General/Terms-of-use-open-data).
- **Six major dams, history and reported restrictions** — City of Cape Town data via the independent [Water Dashboard](https://www.waterdashboard.co.za/widget). The integration reads its [summary](https://www.waterdashboard.co.za/api/v1/summary), [dam breakdown](https://www.waterdashboard.co.za/api/v1/dams) and history. Dates are shown with readings. Check the [official City guidance](https://www.capetown.gov.za/family-and-home/greener-living/water-wise-in-the-home/water-restrictions-explained/) for applicable restrictions.
- **Relief** — The local Cape Town terrain image is from [HA Airport Traffic ZA](https://github.com/skstussy/ha-airport-traffic-za), derived from [Mapzen Terrain Tiles on AWS](https://registry.opendata.aws/terrain-tiles/) accessed on 16 December 2026. Global GMTED2010 and SRTM courtesy of the U.S. Geological Survey. ETOPO1 courtesy of NOAA. [Terrain attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). No external map tiles are requested at runtime.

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

See [refresh and service health](MANUAL.md#refresh-settings-and-service-health) for request intervals and backoff. The MIT licence applies to the project code. External data remains subject to its publishers' terms.
