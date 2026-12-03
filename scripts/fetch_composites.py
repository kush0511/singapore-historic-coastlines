# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "numpy>=1.26",
#   "scipy>=1.11",
#   "affine>=2.4",
#   "rasterio>=1.3",
#   "pystac-client>=0.7",
#   "planetary-computer>=1.0",
# ]
# ///
"""Stream Landsat C2 L2 and Sentinel-2 L2A scenes from Microsoft Planetary Computer, clip to the
Singapore grid (common.py) and accumulate per-pixel clear / water counts per (year, half-year, family).
No scenes are stored: each window is read, classified and discarded.

Usage (from the repo root): uv run scripts/fetch_composites.py . <year_from> <year_to> [landsat|s2|both] [workers]
Writes work/acc/acc_<family>_<year>_<half>.npz with
  n_clear (uint16), n_w[k] (uint16) for MNDWI thresholds THR, sum_mndwi (float32)
and a scene log CSV.
"""
import sys, os, threading, csv, time, traceback
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
import pystac_client, planetary_computer
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as G

ROOT = Path(sys.argv[1]); YA, YB = int(sys.argv[2]), int(sys.argv[3])
WHICH = sys.argv[4] if len(sys.argv) > 4 else "both"; NW = int(sys.argv[5]) if len(sys.argv) > 5 else 8
OUT = G.Paths(ROOT).acc; OUT.mkdir(parents=True, exist_ok=True)
THR = np.array([-0.1, 0.0, 0.1], dtype=np.float32)
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES",
                  GDAL_HTTP_MULTIPLEX="YES", GDAL_HTTP_VERSION="2", VSI_CACHE="TRUE",
                  GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2",
                  GDAL_HTTP_USERAGENT="Mozilla/5.0 (compatible; geodata-client)")
SHAPE = (G.H, G.W)

def read(href, resampling):
    with rasterio.open(href) as src:
        assert str(src.crs).endswith("32648"), src.crs
        win = from_bounds(*G.BOUNDS, transform=src.transform)
        return src.read(1, window=win, out_shape=SHAPE, resampling=resampling, boundless=True, fill_value=0)

def landsat(item):
    qa = read(item.assets["qa_pixel"].href, Resampling.nearest)
    # bits: 0 fill, 1 dilated cloud, 2 cirrus, 3 cloud, 4 shadow, 5 snow
    clear = (qa != 0) & ((qa & 0b111111) == 0) & ((qa & (1 << 6)) | (qa & (1 << 7)) > 0)
    return clear, "green", "swir16", lambda a: a.astype(np.float32) * 0.0000275 - 0.2

def s2(item):
    scl = read(item.assets["SCL"].href, Resampling.nearest)
    clear = np.isin(scl, [2, 4, 5, 6, 7, 11])
    pb = float(item.properties.get("s2:processing_baseline", "0") or 0)
    off = 1000.0 if pb >= 4.0 else 0.0
    return clear, "B03", "B11", lambda a: (a.astype(np.float32) - off) / 10000.0

lock = threading.Lock(); ACC = {}; LOG = []

def process(item, fam):
    t = time.time()
    item = planetary_computer.sign(item)
    clear, gb, sb, scale = (landsat if fam == "L" else s2)(item)
    frac = clear.mean()
    rec = dict(id=item.id, date=item.datetime.date().isoformat(), fam=fam, platform=item.properties.get("platform"),
               clear_frac=round(float(frac), 4), used=0)
    if frac < 0.03:
        return rec
    g = read(item.assets[gb].href, Resampling.bilinear); s = read(item.assets[sb].href, Resampling.bilinear)
    valid = clear & (g > 0) & (s > 0)
    valid = ndimage.binary_erosion(valid, iterations=3 if fam == "L" else 2)  # stripe / cloud-edge bleed
    G_, S_ = scale(g), scale(s)
    m = (G_ - S_) / np.maximum(G_ + S_, 1e-4)
    m = np.clip(m, -1, 1)
    key = (fam, item.datetime.year, 1 if item.datetime.month <= 6 else 2)
    with lock:
        a = ACC.get(key)
        if a is None:
            a = ACC[key] = dict(n_clear=np.zeros(SHAPE, np.uint16), n_w=np.zeros((len(THR),) + SHAPE, np.uint16),
                                sum_mndwi=np.zeros(SHAPE, np.float32))
        a["n_clear"] += valid
        for k, th in enumerate(THR):
            a["n_w"][k] += valid & (m > th)
        a["sum_mndwi"] += np.where(valid, m, 0)
    rec["used"] = 1; rec["valid_frac"] = round(float(valid.mean()), 4); rec["sec"] = round(time.time() - t, 1)
    return rec

def run_year(cat, year):
    bbox = [103.6, 1.2, 104.08, 1.47]
    jobs = []
    dt = f"{year}-01-01/{year}-12-31"
    if WHICH in ("landsat", "both"):
        for it in cat.search(collections=["landsat-c2-l2"], bbox=bbox, datetime=dt).items():
            if it.properties.get("platform") in ("landsat-5", "landsat-7", "landsat-8", "landsat-9"):
                jobs.append((it, "L"))
    if WHICH in ("s2", "both"):
        for it in cat.search(collections=["sentinel-2-l2a"], bbox=bbox, datetime=dt,
                             query={"eo:cloud_cover": {"lt": 90}}).items():
            if it.properties.get("s2:mgrs_tile") == "48NUG":
                jobs.append((it, "S"))
    print(year, len(jobs), "items", flush=True)
    with ThreadPoolExecutor(NW) as ex:
        futs = {ex.submit(process, it, fam): (it.id, fam) for it, fam in jobs}
        for f in as_completed(futs):
            try:
                rec = f.result()
            except Exception as e:
                rec = dict(id=futs[f][0], fam=futs[f][1], error=repr(e)[:200])
                print("ERR", rec, flush=True)
            LOG.append(rec)
    for (fam, y, h), a in list(ACC.items()):
        np.savez_compressed(OUT / f"acc_{fam}_{y}_{h}.npz", thr=THR, **a)
        del ACC[(fam, y, h)]
    print("saved", year, flush=True)

def main():
    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
    for y in range(YA, YB + 1):
        run_year(cat, y)
        keys = sorted({k for r in LOG for k in r})
        with open(OUT / f"scenes_{WHICH}_{YA}_{YB}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(LOG)

main()
