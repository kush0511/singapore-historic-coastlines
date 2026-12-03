"""Shared grid definition (EPSG:32648, 10 m) and repository paths for the Singapore coastline pipeline.

Every script takes the repository root as its first argument (use `.` when running from the repo root).
"""
from pathlib import Path
from affine import Affine

CRS = "EPSG:32648"
RES = 10.0
# lon 103.585-104.095, lat 1.145-1.475 snapped outward to 30 m
X0, X1 = 342540.0, 399360.0
Y0, Y1 = 126570.0, 163080.0
W = int(round((X1 - X0) / RES)); H = int(round((Y1 - Y0) / RES))
TRANSFORM = Affine(RES, 0, X0, 0, -RES, Y1)
BOUNDS = (X0, Y0, X1, Y1)


class Paths:
    """Repository layout, relative to the root passed on the command line."""

    def __init__(self, root):
        self.root = Path(root)
        self.data = self.root / "data"
        self.geojson = self.data / "geojson"              # EPSG:4326 deliverables
        self.svy21 = self.data / "svy21"                  # EPSG:3414 copies
        self.areas = self.data / "areas.csv"
        self.sla_outline = self.data / "raw" / "sla" / "sla_national_map_coastal_outlines.geojson"
        self.sla_series = self.data / "reference" / "sla_land_area_timeseries.csv"
        self.work = self.root / "work"                    # intermediates (git-ignored, several GB)
        self.acc = self.work / "acc"
        self.qa = self.work / "qa"
