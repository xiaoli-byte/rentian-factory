# -*- coding: utf-8 -*-
"""叠图：匠芯 11-30 平面布置图（灰线，换到局部坐标）+ 我们的墙（蓝）、门（绿，标名）+ 匠芯门弧（红）。
用法：python -X utf8 overlay.py fu.py pdf_doors.json door_compare.json outdir [key ...]"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib import font_manager
import numpy as np
import pymupdf

font_manager.fontManager.addfont(r"C:\Windows\Fonts\simhei.ttf")
plt.rcParams["font.family"] = "SimHei"
ns = {}
exec(open(sys.argv[1], encoding="utf-8").read(), ns)
FL = ns["FLOORS"]
P = json.load(open(sys.argv[2], encoding="utf-8"))
C = json.load(open(sys.argv[3], encoding="utf-8"))
OUT = sys.argv[4]
keys = sys.argv[5:] or list(P)
DIR = r"D:\Program Files\xwechat_files\wxid_ew558i51yb5a22_15e4\msg\file\2026-11"
PAGES = {"26栋2F": ("凯颜26栋施工图1130.pdf", 30), "26栋3F": ("凯颜26栋施工图1130.pdf", 53),
         "28栋2F": ("凯颜28栋施工图1130.pdf", 22), "28栋3F": ("凯颜28栋施工图1130.pdf", 39)}
for key in keys:
    T = P[key]["T"]
    fx, fy = map(int, C[key]["variant"].split(","))
    cx, cy = T["flip_about"]

    def tr(px, py):
        u = (py if T["swap"] else px) * T["sx"]
        v = (px if T["swap"] else py) * T["sy"]
        x, y = np.polyval(T["kx"], u), np.polyval(T["ky"], v)
        return (x if fx == 1 else cx - x, y if fy == 1 else cy - y)
    fn, pg = PAGES[key]
    dr = pymupdf.open(DIR + "\\" + fn)[pg].get_drawings()
    segs = []
    for g in dr:
        for it in g["items"]:
            if it[0] == "l":
                segs.append([tr(it[1].x, it[1].y), tr(it[2].x, it[2].y)])
            elif it[0] == "re":
                r = it[1]
                pts = [tr(r.x0, r.y0), tr(r.x1, r.y0), tr(r.x1, r.y1), tr(r.x0, r.y1)]
                segs += [[pts[i], pts[(i + 1) % 4]] for i in range(4)]
    segs = np.array(segs)
    keep = (segs[:, :, 0].min(1) > -1) & (segs[:, :, 0].max(1) < 28) & (segs[:, :, 1].min(1) > -1) & (segs[:, :, 1].max(1) < 51)
    fig, ax = plt.subplots(figsize=(30, 54), dpi=60)
    ax.add_collection(LineCollection(segs[keep], colors="#9a9a9a", linewidths=0.6))
    fl = FL[key]
    for h, at, a, b, t, typ in ns["cad_walls"](fl) or []:
        xs, ys = ((a, b), (at, at)) if h else ((at, at), (a, b))
        ax.plot(xs, ys, color="#1f5fbf", lw=3, alpha=0.45)
    for d in ns["cad_doors"](fl):
        x0, y0, x1, y1 = d["seg"]
        ax.plot((x0, x1), (y0, y1), color="#0a9a3a", lw=7, alpha=0.8, solid_capstyle="butt")
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, f"{d.get('id')}\n{d.get('type', '')[:4]} {abs(x1 - x0) + abs(y1 - y0):.2f}", color="#0a7a2a", fontsize=13,
                ha="center", va="center", bbox=dict(fc="white", ec="none", alpha=0.6), clip_on=True)
    for a in P[key]["variants"][C[key]["variant"]]:
        c, r = a["c"], a["r"]
        th = np.linspace(0, 2 * np.pi, 120)
        ax.plot(c[0] + r * np.cos(th), c[1] + r * np.sin(th), color="red", lw=1.2, alpha=0.7)
        ax.plot(*c, "o", color="red", ms=6)
    ax.set_xlim(-0.5, 27.5)
    ax.set_ylim(-0.5, 50.5)
    ax.set_aspect("equal")
    ax.set_xticks(range(0, 28, 1))
    ax.set_yticks(range(0, 51, 1))
    ax.grid(alpha=0.2)
    ax.set_title(f"{key}：灰 = 匠芯 11-30 平面布置图，蓝 = 我们的墙，绿 = 我们的门，红 = 匠芯门弧（圆心 = 门轴、半径 = 门扇宽）", fontsize=20)
    fig.savefig(f"{OUT}/叠图_{key}.png", bbox_inches="tight")
    import os
    for nm, (x0, y0, x1, y1) in json.loads(os.environ.get("ZOOM", "{}")).get(key, {}).items():
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
        fig.set_size_inches((x1 - x0) * 0.9, (y1 - y0) * 0.9)
        fig.savefig(f"{OUT}/z_{key}_{nm}.png", bbox_inches="tight", dpi=80)
    plt.close(fig)
    print("saved", key)
