# -*- coding: utf-8 -*-
"""把一面外墙附近的 CAD 线画成长条图（横轴 = 沿墙 s，纵轴 = 离外皮的距离，外侧朝上），按图层上色，标文字。
环境变量：PS_SHEET、PS_WALL（W/E/S/N）、PS_S0、PS_S1、PS_IN（往里看多深，默认 1.5）、PS_OUT（输出 png）。"""
import os, sys, json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
HERE = os.path.dirname(os.path.abspath(__file__))
FP = FontProperties(fname=r"C:\Windows\Fonts\msyh.ttc")
SHELL = {"26": (27.05, 50.07), "28": (26.69, 49.07)}

key = os.environ["PS_SHEET"]; wall = os.environ["PS_WALL"]
s0 = float(os.environ.get("PS_S0", "-1")); s1 = float(os.environ.get("PS_S1", "51"))
din = float(os.environ.get("PS_IN", "1.5")); dout = float(os.environ.get("PS_OUTD", "1.2"))
out = os.environ["PS_OUT"]
W, Dp = SHELL[key[:2]]
with open(os.path.join(HERE, "cache", key + ".json"), encoding="utf-8") as f:
    C = json.load(f)


def tr(lx, ly):
    """局部 → (s, d)，d = 往外为正"""
    if wall == "W":
        return ly, -lx
    if wall == "E":
        return ly, lx - W
    if wall == "S":
        return lx, -ly
    return lx, ly - Dp


COL = {"01-原建筑墙、柱": "k", "01-原建筑门窗": "tab:blue", "03-平面门": "tab:red", "1-门扇": "tab:red", "1-门开线": "tab:orange",
       "1-楼梯踏步": "0.6", "0": "tab:green", "1-设备管道": "tab:purple"}
fig_w = max(8, (s1 - s0) * 1.6)
fig_h = (din + dout) * 1.6 + 0.6
fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=110)
for s in C["segs"]:
    a = tr(s[0], s[1]); b = tr(s[2], s[3])
    if max(a[0], b[0]) < s0 or min(a[0], b[0]) > s1:
        continue
    if max(a[1], b[1]) < -din or min(a[1], b[1]) > dout:
        continue
    ax.plot([a[0], b[0]], [a[1], b[1]], color=COL.get(s[4], "tab:cyan"), lw=0.7)
for a in C["arcs"]:
    cx, cy = tr(a[0], a[1])
    if not (s0 - 1 < cx < s1 + 1 and -din - 1 < cy < dout + 1):
        continue
    # 局部角度：世界角度 - 90；再转到 (s,d)
    import numpy as np
    st, en = a[3], a[4]
    if en < st:
        en += 360
    th = np.radians(np.linspace(st, en, 30))
    xs = a[0] + a[2] * np.cos(th); ys = a[1] + a[2] * np.sin(th)
    P = [tr(x, y) for x, y in zip(xs, ys)]
    ax.plot([p[0] for p in P], [p[1] for p in P], color=COL.get(a[5], "tab:cyan"), lw=0.6)
for h in C["hatches"]:
    a = tr(h[0], h[1]); b = tr(h[2], h[3])
    xs = sorted([a[0], b[0]]); ys = sorted([a[1], b[1]])
    if xs[1] < s0 or xs[0] > s1:
        continue
    ax.add_patch(plt.Rectangle((xs[0], ys[0]), xs[1] - xs[0], ys[1] - ys[0], color="0.3", alpha=0.5))
for t in C["texts"]:
    p = tr(t[0], t[1])
    if s0 <= p[0] <= s1 and -din - 0.5 <= p[1] <= dout + 0.8:
        ax.text(p[0], p[1], t[2], fontproperties=FP, fontsize=7, color="tab:brown")
ax.set_xlim(s0, s1); ax.set_ylim(-din, dout)
ax.set_aspect("equal")
import numpy as np
ax.set_xticks(np.arange(math.floor(s0), math.ceil(s1) + 0.01, 0.5), minor=True)
ax.set_xticks(np.arange(math.floor(s0), math.ceil(s1) + 0.01, 1.0))
ax.grid(True, which="both", lw=0.2)
ax.set_title("%s %s 墙  s %.1f–%.1f（外侧朝上）" % (key, wall, s0, s1), fontproperties=FP)
plt.tight_layout()
plt.savefig(out)
print("写出", out)
