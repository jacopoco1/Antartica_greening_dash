import json, sys
from pathlib import Path
import numpy as np
import rasterio
import geopandas as gpd
from shapely.geometry import box
from scipy.ndimage import binary_dilation
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rock_src, cambio_dir, out_dir = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
out_dir.mkdir(parents=True, exist_ok=True)

SITES = {"Fildes": (-59.08, -62.26, -58.85, -62.17),
         "Robert": (-59.85, -62.45, -59.45, -62.33),
         "Ryder": (-68.30, -67.62, -67.95, -67.50)}
DILATE = {"Fildes": 1, "Robert": 1, "Ryder": 3}   # ingrandimento dei pixel verdi per leggibilita'
BG, ROCK = "#F2F6F8", "#AEBDC7"
STABLE, NEW = "#2E7D32", "#7CB342"
W_IN, H_IN, DPI = 8, 6, 150   # 1200 x 900 px, 4:3

rock_all = gpd.read_file(rock_src)
info = {}
for name, bb in SITES.items():
    with rasterio.open(cambio_dir / f"CAMBIO_{name}.tif") as r:
        a = r.read(1)
        b = r.bounds
    site_3031 = gpd.GeoSeries([box(*bb)], crs=4326).to_crs(3031).iloc[0]
    rock = rock_all[rock_all.intersects(box(*bb))].to_crs(3031)
    rock = gpd.GeoDataFrame(geometry=rock.geometry.intersection(site_3031), crs=3031)
    rock = rock[~rock.is_empty]

    # extent: outcrops inside the site + 1 km, widened to 4:3
    x0, y0, x1, y1 = rock.total_bounds
    x0, y0, x1, y1 = x0 - 1000, y0 - 1000, x1 + 1000, y1 + 1000
    cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    if w / h < 4 / 3: w = h * 4 / 3
    else: h = w * 3 / 4
    ext = (cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2)

    def mask_of(vals):
        m = np.isin(a, vals)
        return binary_dilation(m, iterations=DILATE[name]) if DILATE[name] else m

    layers = {"stabile": (mask_of([2]), STABLE), "perso": (mask_of([3]), STABLE), "nuovo": (mask_of([1]), NEW)}

    def new_fig(face):
        fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_axis_off()
        fig.patch.set_alpha(0 if face is None else 1)
        if face: fig.patch.set_facecolor(face); ax.set_facecolor(face)
        else: ax.patch.set_alpha(0)
        return fig, ax

    fig, ax = new_fig(BG)
    rock.buffer(60).plot(ax=ax, color=ROCK, linewidth=0)
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
    fig.savefig(out_dir / f"{name}_base.png", facecolor=BG); plt.close(fig)

    for key, (m, col) in layers.items():
        rgba = np.zeros(a.shape + (4,), dtype=float)
        c = matplotlib.colors.to_rgba(col)
        rgba[m] = c
        fig, ax = new_fig(None)
        ax.imshow(rgba, extent=(b.left, b.right, b.bottom, b.top), interpolation="nearest", origin="upper")
        ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
        fig.savefig(out_dir / f"{name}_{key}.png", transparent=True); plt.close(fig)

    px_ha = abs(r.res[0] * r.res[1]) / 1e4
    info[name] = {k: int(np.isin(a, [v]).sum()) for k, v in (("nuovo", 1), ("stabile", 2), ("perso", 3))}
print(json.dumps(info))
