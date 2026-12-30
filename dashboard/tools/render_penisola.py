import json, sys
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import Point

src, out_png, out_json = sys.argv[1], sys.argv[2], sys.argv[3]
g = gpd.read_file(src).to_crs(3031)
g["geometry"] = g.geometry.simplify(200).buffer(2500)

sites = {"Fildes": (-58.96, -62.21), "Robert": (-59.65, -62.39), "Ryder": (-68.12, -67.56)}
pts = gpd.GeoSeries([Point(v) for v in sites.values()], crs=4326).to_crs(3031)

# view extent: around the sites with margin, fixed aspect 3:4 (w:h)
xs, ys = pts.x, pts.y
cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
H = (ys.max() - ys.min()) * 1.7
W = H * 3 / 4
W = max(W, (xs.max() - xs.min()) * 1.6)
H = W * 4 / 3
x0, x1, y0, y1 = cx - W / 2, cx + W / 2, cy - H / 2, cy + H / 2

fig = plt.figure(figsize=(6, 8), dpi=150)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_facecolor("#F2F6F8")
fig.patch.set_facecolor("#F2F6F8")
g.cx[x0:x1, y0:y1].plot(ax=ax, color="#AEBDC7", linewidth=0)
ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
ax.set_axis_off()
fig.savefig(out_png, facecolor=fig.get_facecolor())

pos = {}
for (name, _), p in zip(sites.items(), pts):
    pos[name] = {"left": round((p.x - x0) / W * 100, 2), "top": round((y1 - p.y) / H * 100, 2)}
json.dump(pos, open(out_json, "w"), indent=1)
print(pos)
