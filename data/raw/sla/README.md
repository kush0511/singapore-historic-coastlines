# SLA National Map coastal outline (reference input)

`sla_national_map_coastal_outlines.geojson` holds the 105 features of the `Layers/Coastal_Outlines` layer of SLA's **National Map Polygon** dataset (EPSG:4326), copied unchanged with their original attributes (`NAME`, `FOLDERPATH`, `FMEL_UPD_D`, …). The other layers of the dataset (hydrography, parks, runway and so on) were left out because the pipeline does not use them. The features include the Johor coast and the Johor halves of the Causeway and Second Link, which SLA draws for context; the pipeline uses them only to split the Johor Strait at mid-channel.

- Publisher: Singapore Land Authority, via data.gov.sg
- Dataset: National Map Polygon, `d_29f066d67df3eae91df8a42f443863c8` (https://data.gov.sg/datasets/d_29f066d67df3eae91df8a42f443863c8/view)
- 104 of 105 features last updated 20 October 2026 (`FMEL_UPD_D`); accessed 2 December 2026
- Licence: Singapore Open Data Licence version 1.0 (https://data.gov.sg/open-data-licence). This file is **not** covered by the repository's CC BY 4.0 licence.

> Contains information from National Map Polygon accessed on 2 December 2026 from data.gov.sg which is made available under the terms of the Singapore Open Data Licence version 1.0 https://data.gov.sg/open-data-licence

To fetch the current version yourself, download the GeoJSON from the dataset page above and keep only the features with `FOLDERPATH == "Layers/Coastal_Outlines"`. A newer outline will change the results slightly.

This is not an official SLA product, and SLA does not endorse this repository.
