"""STL 미리보기 시트 (matplotlib)."""
import json, sys
from pathlib import Path
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
plt.rcParams["font.family"] = ["WenQuanYi Zen Hei", "DejaVu Sans"]

here = Path(__file__).parent
parts = json.loads((here / "parts.json").read_text(encoding="utf-8"))
n = len(parts); cols = 4; rows = (n + cols - 1) // cols
fig = plt.figure(figsize=(cols * 4.2, rows * 4.0), dpi=110)
light = np.array([0.4, -0.5, 0.75]); light /= np.linalg.norm(light)
for i, p in enumerate(parts):
    tm = trimesh.load(here / "stl" / p["file"])
    ax = fig.add_subplot(rows, cols, i + 1, projection="3d")
    tris = tm.triangles
    shade = np.clip(tm.face_normals @ light, 0, 1) * 0.6 + 0.35
    cols_rgb = np.c_[1.0 * shade, 0.55 * shade, 0.15 * shade]
    ax.add_collection3d(Poly3DCollection(tris, facecolors=cols_rgb, edgecolor="none"))
    mn, mx = tm.bounds; c = (mn + mx) / 2; r = (mx - mn).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.view_init(elev=28, azim=-55); ax.set_axis_off()
    s = p["size_mm"]
    ax.set_title(f"{p['name']}  ×{p['qty']}\n{p['desc']}\n{s[0]:.0f}×{s[1]:.0f}×{s[2]:.0f} mm", fontsize=8.5)
plt.tight_layout()
out = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "preview.png"
plt.savefig(out); print("saved", out)
