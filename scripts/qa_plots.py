# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "numpy>=1.26",
#   "scipy>=1.11",
#   "affine>=2.4",
#   "geopandas>=1.0",
#   "shapely>=2.0",
#   "pyogrio>=0.7",
#   "pyproj>=3.6",
#   "matplotlib>=3.8",
# ]
# ///
"""QA overlays: coastlines for 2003/2008/2014/2019/2025 on the composite MNDWI backgrounds.

Usage (from the repo root): uv run scripts/qa_plots.py . [years...]
Writes PNGs to work/qa/ (docs/img/ holds downsized JPEG copies).
"""
import sys
from pathlib import Path
import numpy as np
import geopandas as gpd
from pyproj import Transformer
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as G

ROOT = Path(sys.argv[1]); PATHS = G.Paths(ROOT); QA = PATHS.qa; QA.mkdir(parents=True, exist_ok=True)
YRS = [int(a) for a in sys.argv[2:]] or [2003, 2008, 2014, 2019, 2025]
M = np.load(PATHS.work / "masks.npz")
YEARS = [int(y) for y in M["years"]]
MEAN = M["mean"]
COL = ["#2b1a6b", "#2f6fb0", "#1e9e8a", "#e0a400", "#d62728"]
EXT = (G.X0, G.X1, G.Y0, G.Y1)
T = Transformer.from_crs(4326, G.CRS, always_xy=True)
lines = {y: gpd.read_file(PATHS.svy21 / f"land_{y}_3414.geojson").to_crs(G.CRS).boundary for y in YRS}
sla = gpd.read_file(PATHS.sla_outline)
sla = sla[(sla.FOLDERPATH == "Layers/Coastal_Outlines") & ~sla.NAME.fillna("").str.contains("JOHOR")].to_crs(G.CRS).boundary
ZOOMS = {
    "tuas": (103.60, 1.24, 103.69, 1.34),
    "jurong_island": (103.655, 1.225, 103.745, 1.30),
    "changi_tekong": (103.95, 1.33, 104.10, 1.44),
    "marina": (103.835, 1.255, 103.885, 1.30),
    "pasir_panjang": (103.73, 1.255, 103.80, 1.30),
    "punggol": (103.87, 1.39, 103.94, 1.435),
    "sentosa_brani": (103.80, 1.235, 103.86, 1.27),
    "semakau_south_islands": (103.72, 1.17, 103.81, 1.24),
}


def bg(ax, y):
    m = MEAN[YEARS.index(y)].astype(np.float32)
    m = np.where(m < -5, np.nan, m)
    ax.imshow(m, extent=EXT, cmap="gray_r", vmin=-0.5, vmax=0.5, interpolation="nearest")


def box(z):
    x0, y0 = T.transform(z[0], z[1]); x1, y1 = T.transform(z[2], z[3])
    return x0, x1, y0, y1


def overview():
    fig, ax = plt.subplots(figsize=(22, 14))
    bg(ax, YRS[-1])
    for y, c in zip(YRS, COL):
        lines[y].plot(ax=ax, color=c, lw=0.7)
    sla.plot(ax=ax, color="k", lw=0.5, ls="--")
    ax.set_xlim(G.X0, G.X1); ax.set_ylim(G.Y0, G.Y1)
    ax.legend([Line2D([], [], color=c) for c in COL] + [Line2D([], [], color="k", ls="--")],
              [str(y) for y in YRS] + ["SLA National Map 2026"], loc="lower left")
    ax.set_title("Singapore coastline (background: mean MNDWI %d composite, dark = water)" % YRS[-1])
    ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout(); fig.savefig(QA / "qa_overview.png", dpi=110); plt.close(fig)


def zoom(name, z):
    x0, x1, y0, y1 = box(z)
    n = len(YRS) + 1
    fig, axs = plt.subplots(2, 3, figsize=(21, 12.5))
    for ax, y, c in zip(axs.flat, YRS, COL):
        bg(ax, y)
        lines[y].plot(ax=ax, color=c, lw=1.2)
        ax.set_title(f"{y} (composite Jul {y}-Jun {y+1})")
    ax = axs.flat[n - 1]
    bg(ax, YRS[-1])
    for y, c in zip(YRS, COL):
        lines[y].plot(ax=ax, color=c, lw=1.0)
    sla.plot(ax=ax, color="k", lw=0.8, ls="--")
    ax.set_title("all years + SLA 2026 (dashed)")
    for ax in axs.flat:
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle(name)
    fig.tight_layout(); fig.savefig(QA / f"qa_zoom_{name}.png", dpi=80); plt.close(fig)


overview()
for k, v in ZOOMS.items():
    zoom(k, v)
print("ok")
