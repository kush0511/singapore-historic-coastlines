# Singapore historic coastlines 2003–2025 (annual land masks from Landsat & Sentinel-2)

[![Data licence: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-blue)](LICENSE)
[![Code licence: MIT](https://img.shields.io/badge/code-MIT-green)](LICENSE-CODE)
[![Frictionless Data Package](https://img.shields.io/badge/datapackage-frictionless-orange)](datapackage.json)

One land polygon per year for Singapore, 2003 to 2025, showing where the coast physically was at about 31 December of each year. Singapore has added tens of square kilometres of land by reclamation since 2003 (Tuas port, Jurong Island, Pulau Tekong, Pasir Panjang, Marina, Semakau), but the government publishes only the current coastline and a yearly land-area total. This dataset fills the gap with yearly GeoJSON polygons derived from every usable Landsat 5/7/8/9 and Sentinel-2 scene, with stable coasts taken from the Singapore Land Authority (SLA) National Map outline. It also includes reclamation patches tagged with the year each became land, the fill that is not yet in the official register, inland-water layers, SVY21 (EPSG:3414) copies, and a year-by-year comparison with SLA's official land area.

![Singapore coastlines for 2003, 2008, 2014, 2019 and 2025 over the 2025 satellite water index (dark = water), with the SLA 2026 coastline dashed](docs/img/qa_overview.jpg)

*Coastlines for 2003 (dark blue), 2008, 2014, 2019 and 2025 (red) over the mean 2025 water index (dark = water); SLA National Map 2026 dashed. Zoomed views: [Tuas](docs/img/qa_zoom_tuas.jpg) · [Jurong Island](docs/img/qa_zoom_jurong_island.jpg) · [Changi/Tekong](docs/img/qa_zoom_changi_tekong.jpg) · [Marina](docs/img/qa_zoom_marina.jpg) · [Pasir Panjang](docs/img/qa_zoom_pasir_panjang.jpg) · [Punggol](docs/img/qa_zoom_punggol.jpg) · [Sentosa/Brani](docs/img/qa_zoom_sentosa_brani.jpg) · [Semakau/southern islands](docs/img/qa_zoom_semakau_south_islands.jpg)*

**Contents:** [Files](#files) · [Quick start](#quick-start) · [Yearly area vs SLA](#yearly-land-area-vs-sla-official-figures) · [Milestones](#reclamation-milestones-visible-in-the-data) · [Method](#method) · [Accuracy](#accuracy-and-known-limitations) · [Reproduce](#reproduce-from-scratch) · [Licence & attribution](#licence--attribution) · [Citation](#citation)

## Files

| path | CRS | content |
|---|---|---|
| `data/geojson/land_YYYY.geojson` (2003–2025) | EPSG:4326 | One dissolved MultiPolygon per year. Reservoirs, estuarine reservoirs and enclosed lagoons count as land, so there are no holes over 1 ha. Simplified at 10 m. |
| `data/geojson/inland_water_YYYY.geojson` | EPSG:4326 | Water to paint on top of the land (each body ≥ 1 ha): inland reservoirs, Marina Reservoir and Kallang Basin from 2008, Punggol and Serangoon reservoirs from 2011, the Tekong polder pond, Semakau landfill cells, wide rivers and enclosed reclamation lagoons. This area is already included in `land_YYYY`. |
| `data/geojson/reclamation_patches.geojson` | EPSG:4326 | 484 patches. `gain` (462): land that appears and stays land through 2025, with the first year it was land. `loss` (22): land in 2003 that is water by 2025. Patches under 0.3 ha are dropped. |
| `data/geojson/unregistered_fill.geojson` | EPSG:4326 | One feature per year: land physically present that year but outside the SLA 2026 coastline, i.e. fill not yet surveyed or still under construction (mostly Tekong south and Tuas port). |
| `data/svy21/*_3414.geojson` | EPSG:3414 (SVY21) | The same layers in Singapore's metric grid. Use these for measuring areas and distances. |
| `data/areas.csv` | – | Yearly area vs SLA, the gap split into its three parts, and the main new-land areas each year. |
| `data/reference/sla_land_area_timeseries.csv` | – | Official SLA/SingStat land-area series used for validation (Singapore Open Data Licence). |
| `data/raw/sla/sla_national_map_coastal_outlines.geojson` | EPSG:4326 | Pipeline input: the coastal-outline layer of SLA's National Map Polygon, Oct 2026 (Singapore Open Data Licence; see [its README](data/raw/sla/README.md)). |
| `datapackage.json` | – | [Frictionless Data Package](https://specs.frictionlessdata.io/data-package/) describing every file, with field schemas, byte sizes and sha256 hashes. |
| `docs/img/` | – | QA images (coastlines over each year's composite). |
| `scripts/` | – | The full processing pipeline (Python). |

### Attributes

| layer | property | meaning |
|---|---|---|
| `land_YYYY` | `year` | reference year (state at about 31 Dec) |
| | `as_at` | `YYYY-12-31 (+/- 6 months composite)` |
| | `area_km2` | area measured in SVY21 |
| | `source` | imagery and composite window used |
| `inland_water_YYYY` | `year`, `kind` | year and a description of what the layer holds |
| `reclamation_patches` | `change` | `gain` or `loss` |
| | `first_year` | gain: first year as land; loss: first year as water |
| | `last_water_year` | gain only: `first_year − 1` (stored as float because loss rows are null) |
| | `last_land_year` | loss only: `first_year − 1` |
| | `area_ha` | patch area in hectares (SVY21) |
| | `in_sla_2026` | share of the patch inside the SLA 2026 coastline, 0–1 |
| `unregistered_fill` | `year`, `kind` | year and description |
| | `area_km2` | raster area of the fill that year (the simplified polygon can differ by up to 0.012 km²) |

`areas.csv` columns are documented in `datapackage.json`.

## Quick start

**Browse without installing anything.** GitHub draws GeoJSON files on a map: open any file under [`data/geojson/`](data/geojson), e.g. [`land_2025.geojson`](data/geojson/land_2025.geojson) or [`reclamation_patches.geojson`](data/geojson/reclamation_patches.geojson).

**Python (geopandas).** Read straight from GitHub:

```python
import geopandas as gpd

base = "https://raw.githubusercontent.com/kush0511/singapore-historic-coastlines/main/data/svy21/"
land_2003 = gpd.read_file(base + "land_2003_3414.geojson")
land_2025 = gpd.read_file(base + "land_2025_3414.geojson")

new_land = land_2025.overlay(land_2003, how="difference")
print(f"Land drawn in 2025 but not in 2003: {new_land.area.sum() / 1e6:.1f} km²")

patches = gpd.read_file(base + "reclamation_patches_3414.geojson")
print(patches[patches.change == "gain"].groupby("first_year").area_ha.sum().round())
```

To draw a map with water bodies, plot `land_YYYY` and then `inland_water_YYYY` on top in your water colour.

**QGIS.** Drag the files from `data/svy21/` (for measurements) or `data/geojson/` into QGIS. For an animated time slider, merge the yearly land layers (*Vector ▸ Data Management Tools ▸ Merge Vector Layers*), then in *Layer Properties ▸ Temporal* choose *Start and End Date/Time from Expressions* with `make_date("year", 1, 1)` and `make_date("year", 12, 31)`, and open the Temporal Controller. To colour reclamation by age, style `reclamation_patches` with a graduated renderer on `first_year`.

**Web maps.** The EPSG:4326 files are small (about 0.2 MB per year) and load directly in Leaflet, MapLibre or OpenLayers from the raw URL, for example:

```js
const url = "https://raw.githubusercontent.com/kush0511/singapore-historic-coastlines/main/data/geojson/land_2025.geojson";
fetch(url).then(r => r.json()).then(data => L.geoJSON(data, { style: { color: "#d62728", weight: 1 } }).addTo(map));
```

You can also paste a raw URL into [geojson.io](https://geojson.io) (*Open ▸ From URL*) for a quick look, or download a zip of all data from the [latest release](https://github.com/kush0511/singapore-historic-coastlines/releases/latest).

## Yearly land area vs SLA official figures

Areas in km². "SLA Dec" is SLA's official land area as at December. The three right-hand columns split the difference.

| year | this dataset | SLA Dec | difference | % | unregistered fill | enclosed water drawn as land | registration lag | main new land since previous year |
|---|---|---|---|---|---|---|---|---|
| 2003 | 720.0 | 693.4 | +26.6 | 3.8 % | 1.1 | 1.5 | 24.0 | Tekong 168 ha, Tuas 70 ha, other 18 ha |
| 2004 | 720.5 | 696.2 | +24.3 | 3.5 % | 1.7 | 1.0 | 21.6 | Tekong 35 ha |
| 2005 | 721.7 | 697.9 | +23.8 | 3.4 % | 1.8 | 1.0 | 21.0 | Jurong Island 91 ha, Tekong 54 ha, Tuas 47 ha |
| 2006 | 722.2 | 699.5 | +22.7 | 3.2 % | 1.7 | 1.1 | 19.9 | Tuas 34 ha, Southern Is./Semakau 26 ha; lost: Tuas 9 ha, Jurong Island 5 ha |
| 2007 | 724.4 | 705.1 | +19.3 | 2.7 % | 1.7 | 1.2 | 16.4 | Jurong Island 117 ha, Tuas 43 ha, Southern Is./Semakau 30 ha |
| 2008 | 726.6 | 710.2 | +16.4 | 2.3 % | 1.7 | 3.4 | 11.3 | Marina 170 ha, Punggol/Seletar 78 ha, Jurong Island 42 ha, Tuas 17 ha |
| 2009 | 726.9 | 710.3 | +16.6 | 2.3 % | 1.6 | 3.4 | 11.6 | Jurong Island 31 ha |
| 2010 | 728.6 | 712.4 | +16.2 | 2.3 % | 1.6 | 3.5 | 11.1 | Pasir Panjang 59 ha, Tuas 55 ha, Jurong Island 25 ha |
| 2011 | 730.5 | 714.3 | +16.2 | 2.3 % | 1.2 | 4.0 | 10.9 | Tuas 92 ha, Punggol/Seletar 70 ha, Pasir Panjang 56 ha, Jurong Island 28 ha |
| 2012 | 731.2 | 715.8 | +15.4 | 2.1 % | 1.1 | 4.0 | 10.2 | Pasir Panjang 43 ha, Tuas 31 ha |
| 2013 | 732.8 | 716.5 | +16.3 | 2.3 % | 1.5 | 4.2 | 10.6 | Tekong 46 ha, Jurong Island 37 ha, Pasir Panjang 19 ha |
| 2014 | 735.5 | 718.9 | +16.6 | 2.3 % | 1.6 | 5.7 | 9.3 | Southern Is./Semakau 147 ha, Tuas 56 ha, Jurong Island 32 ha, Tekong 31 ha; lost: Tuas 21 ha |
| 2015 | 736.9 | 719.1 | +17.8 | 2.5 % | 0.7 | 5.6 | 11.4 | Tuas 141 ha, Tekong 120 ha; lost: Tuas 34 ha |
| 2016 | 739.1 | 719.7 | +19.4 | 2.7 % | 0.7 | 5.6 | 13.1 | Tuas 147 ha, Tekong 86 ha |
| 2017 | 742.6 | 721.5 | +21.1 | 2.9 % | 0.5 | 5.8 | 14.8 | Tekong 205 ha, Tuas 178 ha |
| 2018 | 747.0 | 724.2 | +22.8 | 3.1 % | 1.1 | 5.8 | 15.9 | Tuas 239 ha, Tekong 136 ha, other 38 ha, Jurong Island 29 ha |
| 2019 | 749.0 | 725.7 | +23.3 | 3.2 % | 2.4 | 5.6 | 15.3 | Tuas 157 ha, Tekong 108 ha |
| 2020 | 752.9 | 728.3 | +24.6 | 3.4 % | 4.2 | 6.7 | 13.6 | Tekong 285 ha, Tuas 46 ha, other 28 ha |
| 2021 | 757.1 | 733.1 | +24.0 | 3.3 % | 5.8 | 7.1 | 11.1 | Tuas 242 ha, Tekong 188 ha |
| 2022 | 759.0 | 734.3 | +24.8 | 3.4 % | 7.1 | 7.1 | 10.5 | Tekong 116 ha, Tuas 65 ha |
| 2023 | 760.5 | 735.2 | +25.3 | 3.5 % | 7.5 | 7.4 | 10.4 | Tuas 128 ha, Tekong 21 ha |
| 2024 | 763.1 | 735.7 | +27.4 | 3.7 % | 8.8 | 7.5 | 11.1 | Tuas 117 ha, Tekong 113 ha, other 16 ha |
| 2025 | 764.5 | 744.3 | +20.2 | 2.7 % | 9.9 | 7.5 | 2.7 | Tekong 121 ha, Tuas 29 ha |

### Why the drawn land is 2.1–3.8 % larger than the official figure

The two numbers measure different things. SLA counts land when parcels are surveyed and registered; this dataset draws land as soon as it is physically dry. The difference has three parts:

1. **Unregistered or under-construction fill** outside the SLA 2026 coastline (0.5–9.9 km²; mainly Tekong south and Tuas port).
2. **Enclosed water drawn as land** (1.0–7.6 km²): Marina Reservoir and Kallang Basin, Punggol Reservoir, the Semakau landfill cells, the Tekong polder pond and Tuas basins. SLA's coastline treats these as water. (Inland reservoirs are counted as land by both.)
3. **Registration lag**, the remainder (9–24 km² in 2003–2024, 2.7 km² in 2025): land inside today's SLA coastline that was physically there in year *Y* but entered SLA's register later. Since 2002 SLA's series has been built from land-owned parcels on the 2.515 m high-water mark, so it trails the fill by years. For example, south-east Tekong and Changi East were already dry in 2003 but appear in SLA's 2007–2008 increases, and the Tekong polder was dry by about 2022 but was registered in SLA's 8.6 km² jump in 2025.

As a consistency check, the SLA 2026 outline used here measures 746.9 km², against SLA's own 745.1 km² (June 2026).

## Reclamation milestones visible in the data

All checked against the imagery (see the zoom images in `docs/img/`).

- **Changi East.** Already land in 2003; the reclamation was dry by then.
- **Jurong Island.** The original islands are joined by sand fill step by step: +91 ha in 2005, +117 ha in 2007, +42 ha in 2008, +31 ha in 2009. Small separate pieces remain until 2009, which fits the September 2009 completion.
- **Tuas View extension and Tuas port.** Bunds from 2003. Tuas Terminal phase 1 fill adds 141–239 ha a year in 2015–2018; phase 2 continues to 2025.
- **Pasir Panjang.** Terminals 3/4 are attached by 2003; terminals 5/6 grow from 2010 to 2014.
- **Marina.** Marina South and Marina East are land from 2003. Marina Bay is open sea until 2007 and a reservoir (land plus inland water) from 2008, after the barrage.
- **Punggol/Seletar.** +78 ha in 2008 and +70 ha in 2011, including the Coney Island dams; the estuaries become reservoirs in 2011.
- **Semakau.** Landfill extension cells, +147 ha in 2014.
- **Pulau Tekong.** The south-east lobe from the earlier scheme is land in 2003. The north-west polder dikes show from about 2016 and the polder is fully land by 2021–2022. The southern reclamation adds 285 ha (2020), 188 ha (2021) and 113 ha (2024), mostly outside the SLA outline.

## Method

The pipeline is in [`scripts/`](scripts): `fetch_composites.py` → `build_masks.py` → `export_vectors.py` → `make_areas.py`, plus `qa_plots.py` and `check_islands.py`.

1. **Composites.** Every Landsat 5 TM, 7 ETM+, 8 and 9 OLI Collection 2 Level-2 scene (2002–2026) and every Sentinel-2 L2A scene on tile 48NUG with scene cloud < 90 % (2015–2026) is streamed from the Microsoft Planetary Computer and clipped to a 10 m EPSG:32648 grid; no scenes are stored. The green and SWIR1 bands give MNDWI (Landsat 30 m; Sentinel-2 B03/B11 resampled to 10 m). Clouds are masked with Landsat QA_PIXEL clear bits and Sentinel-2 SCL classes 2, 4, 5, 6, 7 and 11 (with the processing-baseline-04 offset removed). The mask is eroded 20–30 m, which also removes Landsat 7 SLC-off stripe edges. A clear pixel counts as water when MNDWI > 0 (Landsat) or > −0.1 (Sentinel-2, whose sea values run lower). Counts are kept per half-year.
2. **Yearly classification.** A pixel is land when it is water in fewer than 50 % of clear looks in July *Y* – June *Y+1*. With fewer than 4 clear looks the window widens to Jan *Y* – Dec *Y+1*, then to Jul *Y−1* – Jun *Y+2* (mainly 2009–2011, when only Landsat 7 was flying). Remaining gaps are filled from the nearest year. A 3-year per-pixel temporal median removes one-year flips. Combining many dates averages out the tide (giving roughly a mid-tide line) and removes ships.
3. **Clean-up.** 3×3 majority filter, then removal of specks under 0.2 ha. A territory mask keeps pixels nearer the SLA Singapore outline than the SLA Johor outline and within 2.5 km of it, which splits the Causeway and Second Link at mid-strait and excludes Johor, Forest City and the Riau islands.
4. **Hybrid with the SLA 2026 coastline.** Using the satellite edge everywhere made stable coasts jitter by a pixel each year and picked up fish farms and wharf noise. So stable coasts come from SLA's outline, and the satellite decides only where the coast moved:
   `land_Y = (SLA 2026 land − parts that were still sea in Y) + (satellite land outside SLA 2026)`.
   "Still sea" means non-sea in 2025 but sea in *Y*, with a core of ≥ 1 ha after a 50 m opening; thin SLA features within 100 m of that core (piers, bunds) go with it. "Outside SLA" must be ≥ 1 ha after a 50 m opening, must touch SLA land or be ≥ 20 ha, and must not be present in ≥ 80 % of years (this drops permanent mudflat and fish-farm false positives).
5. **Water bodies.** Every enclosed water body is filled as land, following the OpenStreetMap convention. Estuary closures are set by date because the satellite sees barrage gates as water: Marina Barrage 2008, Punggol and Serangoon dams 2011. Before those dates the channel is reopened wherever the satellite saw open sea. `inland_water_YYYY` holds what to paint back as water.
6. **Final tidy-up.** 10 m closing, then dropping plates under 10 ha that the satellite does not see (under 40 % non-sea that year). Vectorised, dissolved and simplified at 10 m in SVY21.

**Fill under construction.** Exposed sand fill and bunds count as land from the first composite in which they are dry more than half the time, so `first_year` is the year fill first shows, not the completion or survey date. Water-filled cells inside bunds stay water while they are open to the sea and become land once enclosed (for example the Tekong polder before pumping and the Tuas port basins).

**Sources searched and not used.** No official historic coastline series exists; SLA and data.gov.sg publish only the current National Map. URA Master Plan footprints show planned, not built, land. The JRC Global Surface Water yearly history is only on Earth Engine and ends in 2021. Published studies of Singapore reclamation (e.g. Bai et al. 2023, Sengupta et al. 2023) provide figures and classes, not annual vectors. OpenStreetMap keeps only the current coastline.

## Accuracy and known limitations

No independent positional accuracy assessment has been done. The figures below are the expected uncertainties from the method and imagery.

- **Edge position.** Edges come from 30 m Landsat before 2016 and 10–20 m Sentinel-2 after, so expect about ±15 m (pre-2016) and ±10 m (later) where the coast moved. Stable coasts are SLA's outline. Bunds narrower than about 50 m may appear and disappear between years.
- **Timing.** `first_year` is the first July–June composite in which the fill is dry more than half the time: about ±1 year.
- **2009–2011.** Only Landsat 7 (with its SLC-off stripes) was operating, so these years rely on 3-year windows and changes in them are less precisely dated.
- **Tide.** Stable coasts follow SLA's high-water-mark outline. New land comes from multi-date satellite composites close to mid-tide, so new edges may sit 10–30 m seaward of a surveyed high-water line, especially on sloping sand fill.
- **Losses.** The 22 `loss` patches (86 ha in total) are temporary works later removed, such as Tuas west in 2014–2015 and Jurong Island in 2006. Coastal erosion is too small to resolve.
- **Tiny islets.** Islets under about 0.5 ha that the satellite cannot see are dropped: Pulau Anak Bukom (0.5 ha) and slivers of Lazarus Island and Pulau Pawai. Pulau Satumu, the Sisters' Islands, Kusu, Semakau, Bukom and the other named southern islands are present in every year.
- **Pedra Branca** lies outside the processing grid and is not included (it is under 1 ha).
- **Not a legal boundary.** This is not a cadastral or official coastline. Use SLA's National Map for that.

## Reproduce from scratch

Everything runs from public data; no accounts or API keys are needed (the Planetary Computer issues anonymous read tokens). You need [uv](https://docs.astral.sh/uv/); each script declares its own dependencies (PEP 723), so `uv run` installs them automatically.

```bash
git clone https://github.com/kush0511/singapore-historic-coastlines.git
cd singapore-historic-coastlines

# 1. Stream and count every Landsat + Sentinel-2 scene, 2002–2026 (writes work/acc/, about 6 GB; slow)
uv run --python 3.12 scripts/fetch_composites.py . 2002 2026 both 8

# 2. Yearly masks (writes work/stage1.npz and work/masks.npz); keep the log for step 4
mkdir -p work && uv run --python 3.12 scripts/build_masks.py . | tee work/build_masks.log

# 3. Vectors into data/geojson/ and data/svy21/
uv run --python 3.12 scripts/export_vectors.py .

# 4. data/areas.csv
uv run --python 3.12 scripts/make_areas.py . work/build_masks.log

# 5. QA images (work/qa/), island check and the package descriptor
uv run --python 3.12 scripts/qa_plots.py .
uv run --python 3.12 scripts/check_islands.py .
uv run --python 3.12 scripts/make_datapackage.py .
```

The `work/` folder is git-ignored. Re-running steps 3–4 on the original masks reproduces the published files exactly. Results from a fresh step 1 can differ slightly if the Planetary Computer catalogue has changed. A newer SLA outline in `data/raw/sla/` will also change the stable coasts.

## Licence & attribution

- **Data** (`data/geojson/`, `data/svy21/`, `data/areas.csv`, `docs/img/`): [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE).
- **Code** (`scripts/`): [MIT](LICENSE-CODE).
- **SLA material** (`data/raw/sla/`, `data/reference/`): Singapore Open Data Licence v1.0 only, not CC BY.

The yearly land polygons take their stable coastline from SLA's National Map, so they adapt SLA data. The [Singapore Open Data Licence v1.0](https://data.gov.sg/open-data-licence) permits copying, redistribution, adaptation and commercial use, provided the source is acknowledged with a link to the licence and nothing suggests official status or SLA endorsement. Our contribution is released under CC BY 4.0, but SLA's material stays under its own licence: **when you reuse the land polygons, keep both the credit for this dataset and the SLA notice below.** Full details are in [NOTICE.md](NOTICE.md).

Required notices:

- Contains information from National Map Polygon accessed on 2 December 2026 from data.gov.sg which is made available under the terms of the Singapore Open Data Licence version 1.0 https://data.gov.sg/open-data-licence
- Contains information from Total Land Area of Singapore (SLA) and Land Area (As At December / As At June), Annual (Singapore Department of Statistics), accessed on 2 December 2026 from data.gov.sg, made available under the terms of the Singapore Open Data Licence version 1.0 https://data.gov.sg/open-data-licence
- Contains modified Copernicus Sentinel data 2015–2026.
- Landsat imagery courtesy of the U.S. Geological Survey (Landsat Collection 2 Level-2; public domain).
- Imagery accessed through the [Microsoft Planetary Computer](https://planetarycomputer.microsoft.com).

This is an independent dataset. It is not produced or endorsed by the Singapore Land Authority, the Singapore Department of Statistics, the U.S. Geological Survey, the European Commission, ESA or Microsoft. It is provided as is, without warranty.

## Citation

GitHub's *Cite this repository* button uses [CITATION.cff](CITATION.cff). Plain text:

> kush0511 (2026). *Singapore historic coastlines 2003–2025 (annual land masks from Landsat & Sentinel-2)*, version 1.0.0. https://github.com/kush0511/singapore-historic-coastlines. CC BY 4.0. Contains information from the SLA National Map Polygon (Singapore Open Data Licence v1.0), modified Copernicus Sentinel data 2015–2026 and Landsat imagery courtesy of the U.S. Geological Survey.

## Contributing and issues

Corrections are welcome. If you know when a particular reclamation was physically completed, spot a missing or wrong area, or find a year where an edge looks off in the QA images, please [open an issue](https://github.com/kush0511/singapore-historic-coastlines/issues) with the place, the year and, if possible, a coordinate or screenshot. Questions and examples of what you built with the data are welcome in [Discussions](https://github.com/kush0511/singapore-historic-coastlines/discussions). Pull requests that improve the pipeline should say how they change `data/areas.csv`.
