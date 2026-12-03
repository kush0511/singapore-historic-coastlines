# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Write datapackage.json (Frictionless Data Package v1) describing every file under data/.

Usage (from the repo root): uv run scripts/make_datapackage.py .
Re-run after any data file changes so the byte counts and sha256 hashes stay correct.
"""
import sys, json, hashlib
from pathlib import Path

ROOT = Path(sys.argv[1])
VERSION = "1.0.0"
REPO = "https://github.com/kush0511/singapore-historic-coastlines"
SODL = {"name": "SODL-1.0", "path": "https://data.gov.sg/open-data-licence", "title": "Singapore Open Data Licence version 1.0"}
CCBY = {"name": "CC-BY-4.0", "path": "https://creativecommons.org/licenses/by/4.0/", "title": "Creative Commons Attribution 4.0"}
SLA_NOTE = ("Stable coastlines are taken from SLA's National Map coastal outline; reuse also requires the SLA notice "
            "(Singapore Open Data Licence v1.0). See NOTICE.md.")


def fileinfo(rel):
    p = ROOT / rel
    b = p.read_bytes()
    return {"path": rel, "bytes": len(b), "hash": "sha256:" + hashlib.sha256(b).hexdigest()}


def geo(rel, name, title, description, crs, licenses=None):
    r = {"name": name, **fileinfo(rel), "title": title, "description": description,
         "format": "geojson", "mediatype": "application/geo+json", "encoding": "utf-8", "crs": crs}
    if licenses:
        r["licenses"] = licenses
    return r


LAND_ATTR = "Properties: year (int), as_at (str), area_km2 (float, area in SVY21), source (str)."
IW_ATTR = "Properties: year (int), kind (str)."
UNREG_ATTR = "One feature per year. Properties: year (int), kind (str), area_km2 (float, raster pixel area)."
PATCH_ATTR = ("Properties: change ('gain' or 'loss'), first_year (int), last_water_year (gain only; float because of nulls), "
              "last_land_year (loss only), area_ha (float), in_sla_2026 (share of the patch inside the SLA 2026 coastline, 0-1).")

resources = []
for crs_dir, crs, suffix in (("geojson", "EPSG:4326", ""), ("svy21", "EPSG:3414", "_3414")):
    tag = "" if not suffix else "-svy21"
    for y in range(2003, 2026):
        resources.append(geo(f"data/{crs_dir}/land_{y}{suffix}.geojson", f"land-{y}{tag}", f"Singapore land, {y} ({crs})",
                             f"Dissolved land MultiPolygon at about 31 December {y} (composite Jul {y}-Jun {y + 1}). "
                             f"Enclosed water bodies count as land. {LAND_ATTR} {SLA_NOTE}", crs))
    for y in range(2003, 2026):
        resources.append(geo(f"data/{crs_dir}/inland_water_{y}{suffix}.geojson", f"inland-water-{y}{tag}",
                             f"Inland water drawn on the land, {y} ({crs})",
                             "Reservoirs, estuarine reservoirs, lagoons, polder pond, landfill cells and wide rivers (>= 1 ha) "
                             f"to paint over land_{y}; already counted in its area. {IW_ATTR}", crs))
    resources.append(geo(f"data/{crs_dir}/reclamation_patches{suffix}.geojson", f"reclamation-patches{tag}",
                         f"Reclamation patches with first year as land ({crs})",
                         "gain: land that appears and stays land through 2025; loss: land in 2003 that is water by 2025. "
                         f"Patches under 0.3 ha dropped. {PATCH_ATTR}", crs))
    resources.append(geo(f"data/{crs_dir}/unregistered_fill{suffix}.geojson", f"unregistered-fill{tag}",
                         f"Physical land outside the SLA 2026 coastline, per year ({crs})",
                         f"Fill not yet surveyed/registered or under construction (mostly Tekong south and Tuas port). {UNREG_ATTR}", crs))

num = lambda n, d, u=None: {"name": n, "type": "number", "description": d + (f" ({u})" if u else "")}
resources.append({
    "name": "areas", **fileinfo("data/areas.csv"), "title": "Yearly land area vs SLA official figures",
    "description": "Area of each land_YYYY polygon compared with SLA's 'as at December' land area, with the difference split "
                   "into unregistered fill, enclosed water drawn as land, and registration lag (the remainder).",
    "format": "csv", "mediatype": "text/csv", "encoding": "utf-8",
    "schema": {"primaryKey": "year", "fields": [
        {"name": "year", "type": "integer", "description": "Reference year (state at about 31 December)"},
        num("area_km2", "Area of land_YYYY, measured in SVY21", "km2"),
        num("sla_km2", "SLA total land area as at December", "km2"),
        num("diff_km2", "area_km2 - sla_km2", "km2"),
        num("diff_pct", "diff_km2 / sla_km2", "%"),
        num("of_which_unregistered_fill_outside_sla2026_km2", "Part of the difference that lies outside the SLA 2026 coastline", "km2"),
        num("of_which_filled_enclosed_water_km2", "Part of the difference due to enclosed water bodies drawn as land", "km2"),
        num("of_which_registration_lag_km2", "Remainder: land inside today's SLA coastline that SLA registered later", "km2"),
        num("inland_water_drawn_on_land_km2", "Area of inland_water_YYYY (already included in area_km2)", "km2"),
        {"name": "notes", "type": "string", "description": "Main new (and lost) land areas since the previous year, by region"},
    ]},
})
resources.append({
    "name": "sla-land-area-timeseries", **fileinfo("data/reference/sla_land_area_timeseries.csv"),
    "title": "Official Singapore land-area series (validation reference)",
    "description": "SLA / SingStat land area as at December (1960-2025) and as at June (2003-2026), from data.gov.sg.",
    "format": "csv", "mediatype": "text/csv", "encoding": "utf-8", "licenses": [SODL],
    "schema": {"fields": [
        {"name": "year", "type": "integer"}, num("land_area_km2", "Land area", "km2"),
        {"name": "series", "type": "string", "description": "SLA_as_at_December or SingStat_as_at_June_M890621"},
        {"name": "source_url", "type": "string", "description": "data.gov.sg dataset page(s)"}]},
})
resources.append(geo("data/raw/sla/sla_national_map_coastal_outlines.geojson", "sla-coastal-outlines-2026",
                     "SLA National Map Polygon, Coastal_Outlines layer (input)",
                     "Unmodified features of the Layers/Coastal_Outlines layer of SLA's National Map Polygon "
                     "(data.gov.sg d_29f066d67df3eae91df8a42f443863c8), updated 20 Oct 2026, accessed 2 Dec 2026.",
                     "EPSG:4326", licenses=[SODL]))

pkg = {
    "profile": "data-package",
    "name": "singapore-historic-coastlines",
    "id": REPO,
    "title": "Singapore historic coastlines 2003-2025 (annual land masks from Landsat & Sentinel-2)",
    "description": "One land polygon per year for Singapore, 2003-2025, showing the physical coastline at about 31 December. "
                   "Built from Landsat 5/7/8/9 and Sentinel-2 water-frequency composites, hybridised with the SLA 2026 "
                   "coastline for stable coasts. Includes reclamation patches with first year as land, yearly unregistered "
                   "fill, inland water layers and an area comparison with SLA's official land-area series.",
    "version": VERSION,
    "homepage": REPO,
    "keywords": ["Singapore", "coastline", "shoreline", "land reclamation", "land area", "GeoJSON", "Landsat",
                 "Sentinel-2", "remote sensing", "time series", "SVY21"],
    "licenses": [CCBY],
    "contributors": [{"title": "kush0511", "path": "https://github.com/kush0511", "role": "author"}],
    "sources": [
        {"title": "Landsat Collection 2 Level-2 (USGS), via Microsoft Planetary Computer landsat-c2-l2",
         "path": "https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2"},
        {"title": "Sentinel-2 L2A (Copernicus), via Microsoft Planetary Computer sentinel-2-l2a",
         "path": "https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a"},
        {"title": "SLA National Map Polygon (data.gov.sg)", "path": "https://data.gov.sg/datasets/d_29f066d67df3eae91df8a42f443863c8/view"},
        {"title": "Total Land Area of Singapore (SLA, data.gov.sg)", "path": "https://data.gov.sg/datasets/d_f74e5ee9575e98ba439bee67e8f9b097/view"},
        {"title": "Land Area (As At December), Annual (SingStat, data.gov.sg)", "path": "https://data.gov.sg/datasets/d_0b2c034da121ef8efc71949af1694b4d/view"},
        {"title": "Land Area (As At June), Annual (SingStat, data.gov.sg)", "path": "https://data.gov.sg/datasets/d_d5472d7368d6547892138f779872bbff/view"},
    ],
    "created": "2026-12-03T00:00:00Z",
    "resources": resources,
}
(ROOT / "datapackage.json").write_text(json.dumps(pkg, indent=2, ensure_ascii=False) + "\n")
print(len(resources), "resources")
