# -*- coding: utf-8 -*-
"""列出一面外墙带里的线段（转成 s / d 坐标：s 沿墙，d = 离外皮往里的深度，正 = 往里）。
环境变量：WL_SHEET、WL_WALL、WL_DMIN（默认 -0.6）、WL_DMAX（默认 0.8）、WL_MIN（最短长度，默认 0.05）。"""
import os, json, math
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
SHELL = {"26": (27.05, 50.07), "28": (26.69, 49.07)}
key = os.environ["WL_SHEET"]; wall = os.environ["WL_WALL"]
dmin = float(os.environ.get("WL_DMIN", "-0.6")); dmax = float(os.environ.get("WL_DMAX", "0.8"))
mn = float(os.environ.get("WL_MIN", "0.05"))
W, Dp = SHELL[key[:2]]
with open(os.path.join(HERE, "cache", key + ".json"), encoding="utf-8") as f:
    C = json.load(f)


def tr(lx, ly):
    if wall == "W":
        return ly, lx
    if wall == "E":
        return ly, W - lx
    if wall == "S":
        return lx, ly
    return lx, Dp - ly


par = defaultdict(list); perp = []
for s in C["segs"]:
    a = tr(s[0], s[1]); b = tr(s[2], s[3])
    if max(a[1], b[1]) < dmin or min(a[1], b[1]) > dmax:
        continue
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < mn:
        continue
    if abs(a[1] - b[1]) < 0.003:
        par[(round(a[1], 3), s[4])].append((round(min(a[0], b[0]), 3), round(max(a[0], b[0]), 3)))
    elif abs(a[0] - b[0]) < 0.003:
        perp.append((round(a[0], 3), round(min(a[1], b[1]), 3), round(max(a[1], b[1]), 3), s[4]))
    else:
        perp.append(("斜", round(a[0], 3), round(a[1], 3), round(b[0], 3), round(b[1], 3), s[4]))
print("== 平行于墙的线（d, 图层）: 区间")
for k in sorted(par):
    iv = sorted(par[k])
    print("d=%6.3f %-14s n=%3d  %s" % (k[0], k[1], len(iv), " ".join("%.3f~%.3f" % v for v in iv)))
print("== 垂直于墙的线 (s, d0, d1, 图层)")
for p in sorted(perp, key=lambda p: (str(p[0]) if isinstance(p[0], str) else "%09.3f" % p[0])):
    print("  ", p)
