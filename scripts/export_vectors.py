# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "numpy>=1.26",
#   "scipy>=1.11",
#   "affine>=2.4",
#   "rasterio>=1.3",
#   "geopandas>=1.0",
#   "shapely>=2.0",
#   "pyogrio>=0.7",
#   "pyproj>=3.6",
# ]
# ///
"""Vectorise the yearly land masks (work/masks.npz) into the deliverables in data/geojson/ and data/svy21/.

Usage (from the repo root): uv run scripts/export_vectors.py .
"""
import sys, csv, json
from pathlib import Path
import numpy as np
import rasterio.features
import geopandas as gpd
import shapely
from shapely.geometry import shape
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as G

ROOT = Path(sys.argv[1])
PATHS = G.Paths(ROOT)
OUT = PATHS.geojson; SV = PATHS.svy21; OUT.mkdir(parents=True, exist_ok=True); SV.mkdir(parents=True, exist_ok=True)
M = np.load(PATHS.work / "masks.npz")
YEARS = [int(y) for y in M["years"]]
LAND = M["land"]; ENCL = M["encl"]; OUTS = M["outside"]; SLA = M["sla_sg"]; HOLES = M["holes"] if "holes" in M else None
SIMPLIFY = 10.0  # metres, in SVY21
OUT_YEARS = list(range(2003, 2026))


def polys(mask, min_px=0):
    geoms = [shape(g) for g, v in rasterio.features.shapes(mask.astype(np.uint8), mask=mask, transform=G.TRANSFORM, connectivity=8) if v == 1]
    if min_px:
        geoms = [g for g in geoms if g.area >= min_px * G.RES * G.RES]
    return geoms


def to_svy21(geoms):
    s = gpd.GeoSeries(geoms, crs=G.CRS).to_crs(3414)
    return s


def dissolve_simplify(geoms):
    s = to_svy21(geoms)
    u = shapely.union_all(s.values)
    u = shapely.simplify(u, SIMPLIFY, preserve_topology=True)
    u = shapely.make_valid(u)
    parts = [p for p in getattr(u, "geoms", [u]) if p.geom_type == "Polygon" and p.area > 50]
    return shapely.MultiPolygon(parts)


def polygonal(g):
    """Polygon/MultiPolygon part of a geometry (drops stray lines or points left by make_valid)."""
    if g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    parts = [p for p in getattr(g, "geoms", []) if p.geom_type in ("Polygon", "MultiPolygon")]
    return shapely.union_all(parts) if parts else shapely.Polygon()


def valid_at_precision(gdf, grid):
    """Snap-round only the features that the writer's coordinate rounding would make invalid."""
    out = gdf.copy()
    out["geometry"] = [g if shapely.set_precision(g, grid, mode="pointwise").is_valid else shapely.set_precision(g, grid)
                       for g in gdf.geometry]
    return out


def write(gdf, name):
    valid_at_precision(gdf.to_crs(4326), 1e-6).to_file(OUT / f"{name}.geojson", driver="GeoJSON", engine="pyogrio", COORDINATE_PRECISION=6)
    valid_at_precision(gdf, 0.01).to_file(SV / f"{name}_3414.geojson", driver="GeoJSON", engine="pyogrio", COORDINATE_PRECISION=2)


def main():
    sla = {}
    with open(PATHS.sla_series) as fh:
        for r in csv.DictReader(fh):
            if r["series"] == "SLA_as_at_December":
                sla[int(r["year"])] = float(r["land_area_km2"])
    rows = []; encl_rows = []; out_rows = []
    for y in OUT_YEARS:
        i = YEARS.index(y)
        mp = dissolve_simplify(polys(LAND[i]))
        enc = ENCL[i]
        px_km2 = LAND[i].sum() * 1e-4
        enc_km2 = enc.sum() * 1e-4
        gdf = gpd.GeoDataFrame([dict(year=y, as_at=f"{y}-12-31 (+/- 6 months composite)", area_km2=round(mp.area / 1e6, 2),
                                     source="Landsat 5/7/8/9 C2 L2 + Sentinel-2 L2A water-frequency composite (Jul %d-Jun %d)" % (y, y + 1))],
                               geometry=[mp], crs=3414)
        write(gdf, f"land_{y}")
        if enc.any():
            write(gpd.GeoDataFrame([dict(year=y, kind="inland water drawn on the land (reservoirs, estuarine reservoirs, "
                                                       "lagoons, polder pond, landfill cells, wide rivers), >= 1 ha; already counted as land")],
                                   geometry=[dissolve_simplify(polys(enc))], crs=3414), f"inland_water_{y}")
        o = OUTS[i]
        if o.any():
            out_rows.append(dict(year=y, kind="physical land outside the SLA 2026 coastline (fill not yet registered / under construction)",
                                 area_km2=round(o.sum() * 1e-4, 2), geometry=dissolve_simplify(polys(o))))
        rows.append(dict(year=y, area_km2=round(mp.area / 1e6, 2), pixel_area_km2=round(px_km2, 2),
                         sla_km2=sla.get(y), diff_km2=round(mp.area / 1e6 - sla[y], 2),
                         outside_sla2026_km2=round(o.sum() * 1e-4, 2),
                         filled_enclosed_water_km2=round(HOLES[i].sum() * 1e-4, 2) if HOLES is not None else None,
                         inland_water_km2=round(enc_km2, 2)))
        print(rows[-1], flush=True)
    write(gpd.GeoDataFrame(out_rows, crs=3414), "unregistered_fill")
    with open(PATHS.work / "areas_raw.json", "w") as fh:
        json.dump(rows, fh, indent=1)

    # reclamation patches: first year a pixel becomes land and stays land through 2025
    idx = [YEARS.index(y) for y in [2002] + OUT_YEARS]
    S = LAND[idx]                                   # 2002..2025
    yrs = np.array([2002] + OUT_YEARS)
    end = S[-1]
    # stable-suffix start: last index where it was water, +1
    water_rev = ~S[::-1]
    first_water_from_end = np.argmax(water_rev, axis=0)            # 0 if 2025 is water
    has_water = water_rev.any(axis=0)
    start_idx = np.where(has_water, len(yrs) - first_water_from_end, 0)
    gain = end & has_water & (start_idx > 0)
    first_year = np.where(gain, yrs[np.clip(start_idx, 0, len(yrs) - 1)], 0).astype(np.int32)
    # losses: land in 2002/2003 baseline, water in 2025 and after the last land year
    land_rev = S[::-1]
    lf = np.argmax(land_rev, axis=0)
    loss = S[1] & ~end
    loss_year = np.where(loss, yrs[np.clip(len(yrs) - lf, 0, len(yrs) - 1)], 0).astype(np.int32)
    feats = []
    for g, v in rasterio.features.shapes(first_year, mask=first_year > 0, transform=G.TRANSFORM, connectivity=8):
        geom = shape(g)
        if geom.area < 3000:   # < 0.3 ha: edge noise
            continue
        feats.append(dict(change="gain", first_year=int(v), last_water_year=int(v) - 1, geometry=geom))
    # share of each gain patch inside the SLA 2026 coastline (registered land) is added below
    for g, v in rasterio.features.shapes(loss_year, mask=loss_year > 0, transform=G.TRANSFORM, connectivity=8):
        geom = shape(g)
        if geom.area < 3000:
            continue
        feats.append(dict(change="loss", first_year=int(v), last_water_year=None, last_land_year=int(v) - 1, geometry=geom))
    pg = gpd.GeoDataFrame(feats, crs=G.CRS).to_crs(3414)
    pg["geometry"] = pg.geometry.simplify(SIMPLIFY, preserve_topology=True)
    pg = pg[~pg.geometry.is_empty]
    # raster-traced rings can self-touch; repair and keep only the polygonal part
    pg["geometry"] = [polygonal(shapely.make_valid(g)) for g in pg.geometry]
    pg = pg[~pg.geometry.is_empty]
    pg["area_ha"] = (pg.area / 1e4).round(2)
    sla_ras = gpd.GeoSeries([shapely.union_all([shape(g) for g, v in rasterio.features.shapes(SLA.astype(np.uint8), mask=SLA, transform=G.TRANSFORM)])], crs=G.CRS).to_crs(3414).iloc[0]
    pg["in_sla_2026"] = [round(g.intersection(sla_ras).area / g.area, 2) if g.area else 0 for g in pg.geometry]
    pg = pg.sort_values(["change", "first_year"]).reset_index(drop=True)
    write(pg, "reclamation_patches")
    print(pg.groupby(["change", "first_year"]).area_ha.sum().round(1).to_string())


main()
