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
"""Coverage of named small islands (SLA outlines) by the land of selected years.

Usage (from the repo root): uv run scripts/check_islands.py . [years...]
"""
import sys
from pathlib import Path
import geopandas as gpd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Paths
PATHS = Paths(sys.argv[1])
sla = gpd.read_file(PATHS.sla_outline)
sla = sla[(sla.FOLDERPATH == "Layers/Coastal_Outlines")].to_crs(3414)
names = ["SATUMU", "SUBAR", "KUSU", "SEMAKAU", "BUKOM", "SUDONG", "SENANG", "PAWAI", "HANTU", "SEBAROK", "JONG", "SAKIJANG", "LAZARUS", "BIOLA", "SELETAR", "UBIN"]
pick = sla[sla.NAME.fillna("").str.contains("|".join(names))]
for y in [int(a) for a in sys.argv[2:]] or [2003, 2014, 2025]:
    land = gpd.read_file(PATHS.svy21 / f"land_{y}_3414.geojson").geometry.union_all()
    miss = []
    for _, r in pick.iterrows():
        cov = r.geometry.intersection(land).area / r.geometry.area
        if cov < 0.5:
            miss.append(f"{r.NAME} ({r.geometry.area/1e4:.1f} ha, {cov:.0%} covered)")
    print(y, f"{len(pick)} named islands checked; under 50% covered:", miss or "none")
