# -*- coding: utf-8 -*-
"""把缓存的某张图（世界坐标）画出来看：线、弧、填充框、文字、尺寸。环境变量：
PR_SHEET 图名；PR_BOX x0,y0,x1,y1（世界 mm，可省）；PR_OUT 输出 png；PR_TXT=1 画文字；PR_DIM=1 画尺寸值；PR_W 图宽英寸。"""
import os, pickle, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.abspath(__file__))
key = os.environ["PR_SHEET"]
C = pickle.load(open(os.path.join(HERE, "cache", key + ".pkl"), "rb"))
B = [float(v) for v in os.environ["PR_BOX"].split(",")] if os.environ.get("PR_BOX") else list(C["box"])
ins = lambda x, y: B[0] <= x <= B[2] and B[1] <= y <= B[3]
W = float(os.environ.get("PR_W", "20"))
fig, ax = plt.subplots(figsize=(W, W * (B[3] - B[1]) / (B[2] - B[0])))
cols = {}
pal = ["k", "tab:blue", "tab:red", "tab:green", "tab:orange", "tab:purple", "tab:brown", "tab:pink", "tab:olive", "tab:cyan", "m", "y"]
for s in C["segs"]:
    if ins(s[0], s[1]) or ins(s[2], s[3]):
        c = cols.setdefault(s[4], pal[len(cols) % len(pal)])
        ax.plot([s[0], s[2]], [s[1], s[3]], color=c, lw=0.5)
for a in C["arcs"]:
    if ins(a[0], a[1]):
        a0, a1 = a[3], a[4]
        if a1 < a0:
            a1 += 360
        n = max(6, int((a1 - a0) / 6))
        xs = [a[0] + a[2] * math.cos(math.radians(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        ys = [a[1] + a[2] * math.sin(math.radians(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        c = cols.setdefault(a[5], pal[len(cols) % len(pal)])
        ax.plot(xs, ys, color=c, lw=0.5)
for h in C["hatches"]:
    if ins(h[0], h[1]):
        ax.add_patch(Rectangle((h[0], h[1]), h[2] - h[0], h[3] - h[1], fc="0.6", ec="r", lw=0.4, alpha=0.5))
if os.environ.get("PR_TXT", "1") == "1":
    for t in C["texts"]:
        if ins(t[0], t[1]):
            ax.text(t[0], t[1], t[2][:30], fontsize=6, color="darkgreen")
if os.environ.get("PR_DIM", "1") == "1":
    for d in C["dims"]:
        if d["p"] and ins(d["p"][0], d["p"][1]):
            ax.plot([d["p2"][0], d["p3"][0]], [d["p2"][1], d["p3"][1]], "c:", lw=0.6)
            mx, my = (d["p2"][0] + d["p3"][0]) / 2, (d["p2"][1] + d["p3"][1]) / 2
            ax.text(mx, my, "%.0f" % d["m"], fontsize=6, color="c")
for lay, c in cols.items():
    ax.plot([], [], color=c, label=lay)
ax.legend(fontsize=6, loc="upper right")
ax.set_xlim(B[0], B[2]); ax.set_ylim(B[1], B[3]); ax.set_aspect("equal")
ax.grid(True, lw=0.2)
fig.savefig(os.environ.get("PR_OUT", os.path.join(HERE, "..", "_raw_%s.png" % key)), dpi=110, bbox_inches="tight")
print("ok", cols)
