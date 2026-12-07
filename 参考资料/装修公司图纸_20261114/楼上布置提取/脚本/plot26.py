# -*- coding: utf-8 -*-
"""按局部坐标画 CAD 线（看细节用）。P26_KEY / P26_WIN=lx0,ly0,lx1,ly1 / P26_OUT / P26_DPI / P26_GRID（网格间距 m）
画法：x 轴 = ly（北在左，和原图一致要反向），y 轴 = lx。P26_ROT=1 时按原图方向（左北、下西）。"""
import os, json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = os.environ.get("P26_KEY", "26-2F-布置")
WIN = [float(v) for v in os.environ.get("P26_WIN", "-0.5,-0.5,27.6,50.6").split(",")]
OUT = os.environ.get("P26_OUT", os.path.join(HERE, "tmp.png"))
DPI = int(os.environ.get("P26_DPI", "150"))
GRID = float(os.environ.get("P26_GRID", "1"))
C = json.load(open(os.path.join(HERE, "cache26_%s.json" % KEY), encoding="utf-8"))
COL = {"01-原建筑墙、柱": "k", "03-平面门": "r", "1-楼梯踏步": "#aaa", "toilet": "#4a4", "1-设备管道": "b", "1-楼梯箭头": "#c80", "0": "m"}

# 原图方向：横轴 = -ly（北在左），纵轴 = lx（东在上）
def P(lx, ly):
    return (-ly, lx)

w = WIN[3] - WIN[1]; h = WIN[2] - WIN[0]
sc = float(os.environ.get("P26_SC", 0.55 if max(w, h) > 20 else 1.0))
fig, ax = plt.subplots(figsize=(max(4, w * sc), max(3, h * sc)))
def iw(x, y, m=0.5):
    return WIN[0] - m <= x <= WIN[2] + m and WIN[1] - m <= y <= WIN[3] + m
for s in C["segs"]:
    if iw(s[0], s[1]) or iw(s[2], s[3]):
        a, b = P(s[0], s[1]), P(s[2], s[3])
        ax.plot([a[0], b[0]], [a[1], b[1]], color=COL.get(s[4], "c"), lw=0.6)
for a in C["arcs"]:
    if iw(a[0], a[1], 2):
        c = P(a[0], a[1])
        # 局部角度 θ：方向 (cosθ, sinθ) 在 (lx, ly)；画面方向 = (-sinθ, cosθ) → 画面角 = θ + 90
        ax.add_patch(Arc(c, 2 * a[2], 2 * a[2], theta1=a[3] + 90, theta2=a[4] + 90, color=COL.get(a[5], "c"), lw=0.6))
for hb in C["hatches"]:
    if iw(hb[0], hb[1], 1):
        a = P(hb[0], hb[3])
        ax.add_patch(Rectangle(a, hb[3] - hb[1], hb[2] - hb[0], color="0.3", alpha=0.6))
for t in C["texts"]:
    if iw(t[0], t[1]) and not t[2].startswith(("CH", "LD")):
        p = P(t[0], t[1])
        ax.text(p[0], p[1], t[2], fontsize=6, color="g")
ax.set_xlim(-WIN[3], -WIN[1]); ax.set_ylim(WIN[0], WIN[2])
ax.set_aspect("equal")
import numpy as np
xt = np.arange(math.ceil(WIN[1] / GRID) * GRID, WIN[3] + 1e-6, GRID)
yt = np.arange(math.ceil(WIN[0] / GRID) * GRID, WIN[2] + 1e-6, GRID)
ax.set_xticks(-xt); ax.set_xticklabels(["%g" % v for v in xt], fontsize=6, rotation=90)
ax.set_yticks(yt); ax.set_yticklabels(["%g" % v for v in yt], fontsize=6)
ax.grid(True, lw=0.3, color="#9cf")
ax.set_xlabel("ly（北在左）"); ax.set_ylabel("lx（东在上）")
ax.set_title(KEY)
fig.tight_layout()
fig.savefig(OUT, dpi=DPI)
print(OUT)
