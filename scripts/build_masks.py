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
"""Build year-by-year land masks for Singapore (state around 31 December of each year) from the
per-half-year Landsat / Sentinel-2 water-count accumulators written by fetch_composites.py.

Usage (from the repo root): uv run scripts/build_masks.py . [--redo]
Writes rasters to work/masks.npz (land per year, enclosed former-sea water, n_clear)
"""
import sys
from pathlib import Path
import numpy as np
import rasterio.features
import geopandas as gpd
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as G

ROOT = Path(sys.argv[1])
PATHS = G.Paths(ROOT)
ACC = PATHS.acc
WORK = PATHS.work
YEARS = list(range(2002, 2026))     # 2002 only used as temporal context / baseline sea
THR_IDX = {"L": 1, "S": 0}             # water if MNDWI > 0.0 (Landsat) / > -0.1 (Sentinel-2, whose sea MNDWI runs lower)
MIN_OBS = 4
SHAPE = (G.H, G.W)


def load(fam, y, h):
    f = ACC / f"acc_{fam}_{y}_{h}.npz"
    if not f.exists():
        return None
    try:
        d = np.load(f)
        return d["n_clear"].astype(np.int32), d["n_w"][THR_IDX[fam]].astype(np.int32), d["sum_mndwi"]
    except Exception as e:  # file still being written
        print("skip", f.name, e)
        return None


def counts(halves):
    nc = np.zeros(SHAPE, np.int32); nw = np.zeros(SHAPE, np.int32); sm = np.zeros(SHAPE, np.float32)
    for y, h in halves:
        for fam in ("L", "S"):
            r = load(fam, y, h)
            if r is not None:
                nc += r[0]; nw += r[1]; sm += r[2]
    return nc, nw, sm


def raw_land(y):
    """Water-frequency classification centred on 31 Dec of year y (Jul y .. Jun y+1),
    widened to Jan y .. Dec y+1, then Jul y-1 .. Jun y+2 where there are too few clear looks."""
    windows = [[(y, 2), (y + 1, 1)], [(y, 1), (y + 1, 2)], [(y - 1, 2), (y + 2, 1)]]
    nc, nw, sm = counts(windows[0])
    used = np.zeros(SHAPE, np.uint8)
    for k, extra in enumerate(windows[1:], start=1):
        need = nc < MIN_OBS
        if not need.any():
            break
        c2, w2, s2 = counts(extra)
        nc = np.where(need, nc + c2, nc); nw = np.where(need, nw + w2, nw); sm = np.where(need, sm + s2, sm)
        used[need] = k
    with np.errstate(invalid="ignore", divide="ignore"):
        frac = nw / nc
        mean = sm / nc
    land = np.where(nc > 0, (frac < 0.5).astype(np.int8), np.int8(-1)).astype(np.int8)
    return land, np.minimum(nc, 65535).astype(np.uint16), used, np.nan_to_num(mean, nan=-9).astype(np.float16)


def territory():
    """Singapore side of the Johor Strait (nearest SLA outline is Singapore, not Johor) and within
    2.5 km of the current SLA Singapore coastal outline. Also returns the SLA 2026 land raster."""
    g = gpd.read_file(PATHS.sla_outline).to_crs(G.CRS)
    c = g[g.FOLDERPATH == "Layers/Coastal_Outlines"]
    johor = c[c.NAME.fillna("").str.contains("JOHOR")]
    sg = c[~c.NAME.fillna("").str.contains("JOHOR")]
    r_sg = rasterio.features.rasterize(sg.geometry, SHAPE, transform=G.TRANSFORM).astype(bool)
    r_jh = rasterio.features.rasterize(johor.geometry, SHAPE, transform=G.TRANSFORM).astype(bool)
    d_sg = ndimage.distance_transform_edt(~r_sg) * G.RES
    d_jh = ndimage.distance_transform_edt(~r_jh) * G.RES
    terr = (d_sg < d_jh) & (d_sg <= 2500)
    return terr, r_sg, r_jh


def clean(land, terr):
    land = land & terr
    # remove speckle: 3x3 majority
    s = ndimage.uniform_filter(land.astype(np.float32), 3)
    land = s > 0.5
    # drop tiny land specks (ships, buoys, piers) < 0.2 ha
    lab, n = ndimage.label(land)
    sizes = ndimage.sum(land, lab, np.arange(1, n + 1))
    keep = np.zeros(n + 1, bool); keep[1:] = sizes >= 20
    return keep[lab]


def sea_connected(water):
    """Water connected to the open sea. Narrow channels (< ~50 m, i.e. canals and drains) are closed
    first so they do not leak 'sea' into inland reservoirs."""
    opened = ndimage.binary_opening(water, structure=np.ones((3, 3)), iterations=2)
    lab, n = ndimage.label(opened)
    sizes = ndimage.sum(opened, lab, np.arange(1, n + 1))
    big = np.argmax(sizes) + 1  # open sea (Singapore Strait + Johor Strait are one body)
    sea = lab == big
    # add back water pixels touching the sea body directly (restores sea edge lost by opening)
    sea = sea | (water & ndimage.binary_dilation(sea, iterations=2))
    return sea


def stage1():
    terr, sla_sg, sla_jh = territory()
    raw = {}; ncl = {}; used = {}; mean = {}
    for y in YEARS + [2026]:
        if y == 2026:
            break
        l, nc, u, m = raw_land(y)
        raw[y] = l; ncl[y] = nc; used[y] = u; mean[y] = m
        print(y, "no-obs px", int((nc == 0).sum()), "widened px", int((u > 0).sum()), flush=True)
    # temporal gap fill: pixels with no clear look take the nearest year's value
    for y in YEARS:
        miss = raw[y] < 0
        for d in range(1, 6):
            if not miss.any():
                break
            for yy in (y - d, y + d):
                if yy in raw:
                    src = raw[yy]
                    take = miss & (src >= 0)
                    raw[y][take] = src[take]
                    miss &= ~take
        raw[y][raw[y] < 0] = 0
    # 3-year temporal median (removes single-year flips at tidal / turbid edges)
    stack = np.stack([raw[y] > 0 for y in YEARS])
    med = {}
    for i, y in enumerate(YEARS):
        a = stack[max(i - 1, 0)]; b = stack[i]; c = stack[min(i + 1, len(YEARS) - 1)]
        med[y] = (a.astype(np.uint8) + b + c) >= 2
    del stack
    sat = {}; nonsea = {}
    base_sea = None
    for y in YEARS:
        l = clean(med[y], terr)
        water = ~l
        sea = sea_connected(water)
        holes = water & ~sea & terr
        if base_sea is None:
            base_sea = sea.copy()   # 2002 sea (Jul 2002-Jun 2003)
        # Satellite-only land: enclosed water that was open sea at the baseline (Marina Reservoir after
        # 2008, reclamation lagoons, polder pond, landfill cells) stays water; other enclosed water
        # (inland reservoirs, ponds, quarries) is filled as land. Holes < 1 ha are always filled.
        lab, n = ndimage.label(holes)
        sizes = ndimage.sum(holes, lab, np.arange(1, n + 1))
        seafrac = ndimage.mean(base_sea, lab, np.arange(1, n + 1))
        keep_water = np.zeros(n + 1, bool); keep_water[1:] = (sizes >= 100) & (seafrac > 0.5)
        e = keep_water[lab]
        sat[y] = (l | holes) & ~e
        nonsea[y] = terr & ~sea          # land + every enclosed water body
        print(y, "satellite land km2", round(sat[y].sum() * 1e-4, 2), flush=True)

    np.savez_compressed(WORK / "stage1.npz", years=np.array(YEARS), terr=terr, sla_sg=sla_sg, sla_jh=sla_jh,
                        med=np.stack([med[y] for y in YEARS]), sat=np.stack([sat[y] for y in YEARS]),
                        nonsea=np.stack([nonsea[y] for y in YEARS]), nclear=np.stack([ncl[y] for y in YEARS]),
                        used=np.stack([used[y] for y in YEARS]), mean=np.stack([mean[y] for y in YEARS]))


def main():
    f = WORK / "stage1.npz"
    if not f.exists() or "--redo" in sys.argv:
        stage1()
    Z = np.load(f)
    terr, sla_sg, sla_jh = Z["terr"], Z["sla_sg"], Z["sla_jh"]
    med = dict(zip(YEARS, Z["med"])); sat = dict(zip(YEARS, Z["sat"])); nonsea = dict(zip(YEARS, Z["nonsea"]))
    ncl = dict(zip(YEARS, Z["nclear"])); used = dict(zip(YEARS, Z["used"])); mean = dict(zip(YEARS, Z["mean"]))
    # ---- Hybrid with the SLA 2026 coastline --------------------------------------------------
    # Stable coast comes from SLA (cadastral, 2.515 m HWM basis); satellite decides only where the
    # coast has moved:  land_Y = (SLA minus areas that were still sea in year Y) + (fill outside SLA).
    S = sla_sg
    H = ndimage.binary_fill_holes(S) & ~S     # SLA water holes: Marina Reservoir, Punggol Res., Semakau cells, Tuas basins
    ref = nonsea[YEARS[-1]]
    st = np.ones((3, 3), bool)

    def comps(mask, min_px, open_it=2):
        m = ndimage.binary_opening(mask, structure=st, iterations=open_it) if open_it else mask
        lab, n = ndimage.label(m)
        if n == 0:
            return m
        sz = ndimage.sum(m, lab, np.arange(1, n + 1))
        k = np.zeros(n + 1, bool); k[1:] = sz >= min_px
        return k[lab]

    gain_raw = {y: comps(sat[y] & ~S & ~H, 100) for y in YEARS}
    persist = np.sum([gain_raw[y] for y in YEARS], axis=0) >= 0.8 * len(YEARS)
    near_sla = ndimage.binary_dilation(S, structure=st, iterations=3)
    land = {}; encl = {}; outside = {}; notyet = {}; holes = {}
    # Estuaries closed by dams/barrages (the satellite sees the gates as water, so closure is set by date):
    # Marina Barrage (closed 2008), Punggol and Serangoon reservoirs (dammed, 2011).
    from pyproj import Transformer
    tf = Transformer.from_crs(4326, G.CRS, always_xy=True)
    DAMS = [((103.845, 1.275, 103.880, 1.312), 2008), ((103.870, 1.400, 103.900, 1.430), 2011),
            ((103.900, 1.375, 103.930, 1.410), 2011)]
    zones = []
    for (a, b, c, d), yr in DAMS:
        (x0, y0), (x1, y1) = tf.transform(a, b), tf.transform(c, d)
        z = np.zeros(SHAPE, bool)
        z[int((G.Y1 - y1) / G.RES):int((G.Y1 - y0) / G.RES), int((x0 - G.X0) / G.RES):int((x1 - G.X0) / G.RES)] = True
        zones.append((z, yr))

    def closed_zone(y):
        z = np.zeros(SHAPE, bool)
        for zz, yr in zones:
            if y >= yr:
                z |= zz
        return z
    for y in YEARS:
        # SLA land that was still sea in year y (absent in y, present in the 2025 reference)
        # core = robust (>= 1 ha after a 50 m opening); then extend 100 m into the raw difference so thin
        # SLA features (piers, bunds) attached to a not-yet-reclaimed area go with it
        raw_w = S & ref & ~nonsea[y]
        core = comps(raw_w, 100)
        cand = raw_w & ndimage.binary_dilation(core, structure=st, iterations=10)
        lab, n = ndimage.label(cand, structure=st)
        hit = np.zeros(n + 1, bool); hit[np.unique(lab[core])] = True; hit[0] = False
        w = hit[lab] | core
        g = gain_raw[y] & ~persist
        # detached fill outside SLA must be big (>= 20 ha) or touch SLA land (drops fish farms, ships)
        lab, n = ndimage.label(g)
        if n:
            sz = ndimage.sum(g, lab, np.arange(1, n + 1)); touch = ndimage.maximum(near_sla, lab, np.arange(1, n + 1))
            k = np.zeros(n + 1, bool); k[1:] = (sz >= 2000) | (touch > 0)
            g = k[lab]
        L = (S & ~w) | g
        # Re-open channels that SLA land closes but the satellite saw as open sea in year y
        # (e.g. the Marina Channel before the barrage closed it in 2008): enclosed water bodies that the
        # satellite sees as sea-connected get the SLA pixels around them that were sea removed.
        for _ in range(3):
            hole = ~L & ~sea_connected(~L)
            lab, n = ndimage.label(hole)
            if n == 0:
                break
            idx = np.arange(1, n + 1)
            sz = ndimage.sum(hole, lab, idx); seaf = ndimage.mean(~nonsea[y], lab, idx)
            dammed = ndimage.mean(closed_zone(y), lab, idx) > 0.5
            bad = np.zeros(n + 1, bool); bad[1:] = (sz >= 100) & (seaf > 0.5) & ~dammed
            if not bad.any():
                break
            near = ndimage.binary_dilation(bad[lab], structure=st, iterations=15)
            L = L & ~(near & ~nonsea[y] & S)
        # Fill every remaining enclosed water body as land (estuarine reservoirs, Marina Reservoir from
        # 2008, Punggol/Serangoon reservoirs, Tekong polder pond, Semakau landfill cells, lagoons).
        hl = ~L & ~sea_connected(~L) & terr
        L = L | hl
        # close 10 m gaps / diagonal-only contacts, then drop small plates the satellite does not see
        # (< 10 ha and < 40 % non-sea in the year's composite: SLA-only slivers, reef outlines, old bunds)
        L = L | (ndimage.binary_closing(L, structure=st) & terr)
        lab, n = ndimage.label(L, structure=st)
        idx = np.arange(1, n + 1)
        sz = ndimage.sum(L, lab, idx); agree = ndimage.mean(nonsea[y], lab, idx)
        k = np.zeros(n + 1, bool); k[1:] = (sz >= 20) & ((sz >= 1000) | (agree >= 0.4))
        dropped = L & ~k[lab]
        L = k[lab]
        # Inland water layer for the renderer: satellite water inside the land (>= 1 ha) + filled holes.
        iw = comps(~med[y] & L & terr, 100, open_it=1) | comps(hl, 100, open_it=0)
        land[y] = L; encl[y] = iw; outside[y] = g; notyet[y] = w; holes[y] = hl & L
        print(y, "land km2", round(L.sum() * 1e-4, 2), "notyet", round(w.sum() * 1e-4, 2),
              "outside SLA", round(g.sum() * 1e-4, 2), "holes filled", round(hl.sum() * 1e-4, 2),
              "inland water", round(iw.sum() * 1e-4, 2), "small plates dropped", round(dropped.sum() * 1e-4, 2), flush=True)
    np.savez_compressed(WORK / "masks.npz",
                        years=np.array(YEARS),
                        land=np.stack([land[y] for y in YEARS]),
                        encl=np.stack([encl[y] for y in YEARS]),
                        outside=np.stack([outside[y] for y in YEARS]),
                        holes=np.stack([holes[y] for y in YEARS]), notyet=np.stack([notyet[y] for y in YEARS]),
                        sat=np.stack([sat[y] for y in YEARS]),
                        nclear=np.stack([ncl[y] for y in YEARS]),
                        used=np.stack([used[y] for y in YEARS]),
                        mean=np.stack([mean[y] for y in YEARS]),
                        terr=terr, sla_sg=sla_sg, sla_jh=sla_jh, persist=persist)

main()
