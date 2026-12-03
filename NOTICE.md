# Licences and attribution notices

## What is licensed how

| content | licence |
|---|---|
| Our derived data: `data/geojson/`, `data/svy21/`, `data/areas.csv`, `docs/img/` | [CC BY 4.0](LICENSE), **plus** the SLA notice below for the parts that come from the SLA coastline |
| Code: `scripts/` | [MIT](LICENSE-CODE) |
| `data/raw/sla/sla_national_map_coastal_outlines.geojson` (unmodified features, subset of one layer) | Singapore Open Data Licence v1.0 only |
| `data/reference/sla_land_area_timeseries.csv` (official land-area figures) | Singapore Open Data Licence v1.0 only |

The yearly land polygons take their stable coastline from SLA's National Map coastal outline and add or remove only the areas where the satellite record shows the coast moved. They are therefore an adaptation of SLA data. The Singapore Open Data Licence v1.0 allows copying, redistribution, adaptation and commercial use, provided the source is acknowledged with a link to the licence and nothing suggests official status or endorsement. Our own contribution is released under CC BY 4.0, but we cannot grant more rights in SLA's material than the Singapore Open Data Licence gives. If you reuse the land polygons, keep **both** the CC BY credit for this dataset and the SLA notice.

## Required notices

**This dataset**

> Singapore historic coastlines 2003–2025 (v1.0.0), https://github.com/kush0511/singapore-historic-coastlines, licensed under CC BY 4.0.

**Singapore Land Authority (National Map Polygon)**

> Contains information from National Map Polygon accessed on 2 December 2026 from data.gov.sg which is made available under the terms of the Singapore Open Data Licence version 1.0 https://data.gov.sg/open-data-licence

**Official land-area series** (used only for validation, in `data/reference/` and the `sla_km2` column of `areas.csv`)

> Contains information from Total Land Area of Singapore (Singapore Land Authority), Land Area (As At December), Annual and Land Area (As At June), Annual (Singapore Department of Statistics) accessed on 2 December 2026 from data.gov.sg which is made available under the terms of the Singapore Open Data Licence version 1.0 https://data.gov.sg/open-data-licence

**Sentinel-2** (Copernicus legal notice, adapted data)

> Contains modified Copernicus Sentinel data 2015–2026.

**Landsat** (USGS, public domain; credit requested)

> Landsat imagery courtesy of the U.S. Geological Survey. Landsat 4-5 TM, 7 ETM+ and 8-9 OLI/TIRS Collection 2 Level-2 data, available from the U.S. Geological Survey.

**Access platform**

> Imagery accessed through the Microsoft Planetary Computer (https://planetarycomputer.microsoft.com).

## Not an official product

This dataset is not produced, endorsed or checked by the Singapore Land Authority, the Singapore Department of Statistics, the U.S. Geological Survey, the European Commission, ESA or Microsoft. It is not a cadastral or legal boundary. Use the SLA National Map for anything that needs the official coastline.

## No warranty

The data are provided "as is", without warranty of any kind (see the disclaimers in CC BY 4.0, section 5, and in the Singapore Open Data Licence).
