# -*- coding: utf-8 -*-
"""读缓存画参考图（局部坐标 + 网格），用来看清细节。
环境变量：RP_SHEET（缓存名），RP_BOX = lx0,ly0,lx1,ly1（裁剪范围，默认整层），RP_OUT（输出 png），RP_GRID（网格间距 m，默认 1），RP_DPI。
图的方向：横轴 = ly（北在左，和 CAD 图一样）还是 lx？这里画成 横轴 lx、纵轴 ly（北在上），方便和 JSON 对照。"""
import os, json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.abspath(__file__))
key = os.environ.get("RP_SHEET", "28-2F-布置")
D = json.load(open(os.path.join(HERE, "cache", key + ".json"), encoding="utf-8"))
box = [float(v) for v in os.environ.get("RP_BOX", "-0.5,-0.5,27.2,49.6").split(",")]
grid = float(os.environ.get("RP_GRID", "1"))
out = os.environ.get("RP_OUT", os.path.join(HERE, "..", "ref_%s.png" % key))
dpi = int(os.environ.get("RP_DPI", "110"))
W = box[2] - box[0]; H = box[3] - box[1]
scale = float(os.environ.get("RP_SCALE", "1.0"))   # inch per m
fig = plt.figure(figsize=(W * scale + 1, H * scale + 1))
ax = fig.add_axes([0.4 / (W * scale + 1), 0.4 / (H * scale + 1), W * scale / (W * scale + 1), H * scale / (H * scale + 1)])
COL = {"01-原建筑墙、柱": "#000000", "01-原建筑门窗": "#1565c0", "toilet": "#888888", "1-楼梯踏步": "#777", "PDF_P-活动家具": "#2e7d32",
       "1-门开线": "#d32f2f", "1-门扇": "#d32f2f", "0": "#ef6c00", "1-设备管道": "#8e24aa", "1-楼梯箭头": "#777", "7-标注符号": "#00897b"}


def vis(pts):
    return any(box[0] - 1 <= p[0] <= box[2] + 1 and box[1] - 1 <= p[1] <= box[3] + 1 for p in pts)


for p in D["prims"]:
    if not vis(p["pts"]):
        continue
    xs, ys = zip(*p["pts"])
    c = COL.get(p["layer"], "#c2185b")
    if p["k"] == "arc" and p["layer"] != "toilet":
        c = "#d32f2f"
    ax.plot(xs, ys, color=c, lw=0.6 if p["layer"] != "01-原建筑墙、柱" else 0.8)
for c in D["columns"]:
    ax.add_patch(Rectangle((c[0], c[1]), c[2] - c[0], c[3] - c[1], color="#444", alpha=0.6))
for i in D["inserts"]:
    if i["bbox"] and vis([i["bbox"][:2], i["bbox"][2:]]):
        b = i["bbox"]
        ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec="#ff00ff", lw=0.4, ls=":"))
fs = float(os.environ.get("RP_FS", "6"))
for t in D["texts"]:
    if box[0] <= t[0] <= box[2] and box[1] <= t[1] <= box[3] and not t[2].startswith(("CH:", "LD:")):
        ax.text(t[0], t[1], t[2], fontsize=fs, color="#b71c1c")
if os.environ.get("RP_DIMS", "1") == "1":
    for d in D["dims"]:
        pts = [q for q in (d["p"], d["p2"], d["p3"]) if q]
        if d["p2"] and d["p3"] and vis([d["p2"], d["p3"]]):
            (a, b) = d["p2"], d["p3"]
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            ax.plot([a[0], b[0]], [a[1], b[1]], color="#00897b", lw=0.4, ls="--")
            ax.text(mx, my, "%.0f" % (d["m"] or 0), fontsize=fs * 0.8, color="#00897b")
ax.set_xlim(box[0], box[2]); ax.set_ylim(box[1], box[3]); ax.set_aspect("equal")
import numpy as np
ax.set_xticks(np.arange(math.ceil(box[0] / grid) * grid, box[2] + 1e-6, grid))
ax.set_yticks(np.arange(math.ceil(box[1] / grid) * grid, box[3] + 1e-6, grid))
ax.tick_params(labelsize=7)
ax.grid(True, lw=0.3, color="#90caf9")
fig.savefig(out, dpi=dpi)
print("saved", out)
