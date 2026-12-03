# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "affine>=2.4",
#   "geopandas>=1.0",
#   "shapely>=2.0",
#   "pyogrio>=0.7",
#   "pyproj>=3.6",
# ]
# ///
"""data/areas.csv: our area vs SLA with a gap decomposition, plus per-year reclamation notes from the patches.

Usage (from the repo root): uv run scripts/make_areas.py . [build_masks_log.txt]
The "filled enclosed water" term is read from work/areas_raw.json (written by export_vectors.py). If the stdout
of build_masks.py was saved to a log, pass it as the second argument to use the values printed there instead
(that is how the published areas.csv was made; the two differ by at most 0.01 km2 through rounding).
"""
import sys, json, re, csv
from pathlib import Path
import geopandas as gpd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Paths
PATHS = Paths(sys.argv[1])
rows = json.load(open(PATHS.work / "areas_raw.json"))
holes = {r["year"]: r["filled_enclosed_water_km2"] for r in rows if r.get("filled_enclosed_water_km2") is not None}
if len(sys.argv) > 2:
    for line in open(sys.argv[2]):
        m = re.match(r"(\d{4}) land km2 .* holes filled ([\d.]+)", line)
        if m: holes[int(m.group(1))] = float(m.group(2))
REG = [("Tuas", 103.58, 1.20, 103.665, 1.36), ("Jurong Island", 103.665, 1.22, 103.74, 1.31),
       ("Pasir Panjang", 103.74, 1.25, 103.81, 1.30), ("Southern Is./Semakau", 103.70, 1.15, 103.83, 1.25),
       ("Sentosa/Brani", 103.81, 1.23, 103.86, 1.27), ("Marina", 103.84, 1.27, 103.89, 1.31),
       ("East Coast", 103.89, 1.29, 103.97, 1.33), ("Changi", 103.97, 1.30, 104.0, 1.40),
       ("Tekong", 104.0, 1.33, 104.12, 1.46), ("Punggol/Seletar", 103.84, 1.39, 103.97, 1.46),
       ("Kranji/Woodlands", 103.65, 1.40, 103.84, 1.48)]
def region(x, y):
    for n, a, b, c, d in REG:
        if a <= x < c and b <= y < d: return n
    return "other"
p = gpd.read_file(PATHS.geojson / "reclamation_patches.geojson")
pp = p.to_crs(3414); cen = pp.representative_point().to_crs(4326)
p["region"] = [region(q.x, q.y) for q in cen]; p["ha"] = pp.area / 1e4
out = []
for r in rows:
    y = r["year"]
    g = p[(p.change == "gain") & (p.first_year == y)].groupby("region").ha.sum().sort_values(ascending=False)
    l = p[(p.change == "loss") & (p.first_year == y)].groupby("region").ha.sum().sort_values(ascending=False)
    note = "new since %d: " % (y - 1) + ", ".join(f"{k} {v:.0f} ha" for k, v in g.items() if v >= 15)
    if len(l) and l.sum() >= 10:
        note += "; lost: " + ", ".join(f"{k} {v:.0f} ha" for k, v in l.items() if v >= 5)
    h = holes.get(y, 0.0); o = r["outside_sla2026_km2"]
    out.append(dict(year=y, area_km2=r["area_km2"], sla_km2=r["sla_km2"], diff_km2=round(r["area_km2"] - r["sla_km2"], 2),
                    diff_pct=round(100 * (r["area_km2"] - r["sla_km2"]) / r["sla_km2"], 2),
                    of_which_unregistered_fill_outside_sla2026_km2=o, of_which_filled_enclosed_water_km2=h,
                    of_which_registration_lag_km2=round(r["area_km2"] - r["sla_km2"] - o - h, 2),
                    inland_water_drawn_on_land_km2=r["inland_water_km2"], notes=note))
with open(PATHS.areas, "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
for o in out: print(o)
