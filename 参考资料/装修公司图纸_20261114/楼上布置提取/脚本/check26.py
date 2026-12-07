# -*- coding: utf-8 -*-
"""核对图：CAD 线淡灰打底，叠提取结果（rooms 半透明色块 + 名称 + S:/calc、walls 粗线、门红色、cores、柱、台、家具、设备）。
方向同原图：左 = 北、上 = 东（横轴 -ly，纵轴 lx）。输出 ..\\26栋2F_核对.png、..\\26栋3F_核对.png。"""
import os, json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.normpath(os.path.join(HERE, ".."))
PAL = ["#4e79a7", "#f28e2b", "#59a14f", "#e15759", "#76b7b2", "#edc948", "#b07aa1", "#ff9da7", "#9c755f", "#86bc86", "#d4a6c8", "#a0cbe8", "#ffbe7d"]


def P(lx, ly):
    return (-ly, lx)


def prect(ax, r, **kw):
    a = P(r[0], r[3])
    ax.add_patch(Rectangle(a, r[3] - r[1], r[2] - r[0], **kw))


for floor, key in (("26栋2F", "26-2F-布置"), ("26栋3F", "26-3F-布置")):
    D = json.load(open(os.path.join(OUTDIR, floor + ".json"), encoding="utf-8"))
    C = json.load(open(os.path.join(HERE, "cache26_%s.json" % key), encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(30, 17.5))
    # CAD 底
    for s in C["segs"]:
        if -1 < s[0] < 28.5 and -1 < s[1] < 51.5:
            a, b = P(s[0], s[1]), P(s[2], s[3])
            ax.plot([a[0], b[0]], [a[1], b[1]], color="#bbbbbb", lw=0.5, zorder=1)
    for a in C["arcs"]:
        if -1 < a[0] < 28.5 and -1 < a[1] < 51.5:
            c = P(a[0], a[1])
            ax.add_patch(Arc(c, 2 * a[2], 2 * a[2], theta1=a[3] + 90, theta2=a[4] + 90, color="#bbbbbb", lw=0.5, zorder=1))
    # 房间
    for i, rm in enumerate(D["rooms"]):
        col = PAL[i % len(PAL)]
        sub = "inside" in rm
        for r in rm["rects"]:
            prect(ax, r, facecolor=col, alpha=0.10 if sub else 0.22, edgecolor=col, lw=2.2 if sub else 1.2,
                  ls="--" if (sub or not rm["enclosed"]) else "-", zorder=2)
        lx, ly = rm["label_at"]
        p = P(lx, ly)
        tag = "%s\nS:%s / calc %.1f" % (rm["name"] + ("（" + rm["id"] + "）" if rm["id"] != rm["name"] else ""), rm["label_area"] if rm["label_area"] is not None else "—", rm["calc_area"])
        if not rm["enclosed"]:
            tag += "\n[无墙/敞开]"
        if sub:
            p = (p[0], p[1] - 1.6)
            tag = "（在 " + rm["inside"] + " 内）\n" + tag
        ax.text(p[0], p[1], tag, fontsize=10, color="k", ha="center", va="center", zorder=8,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=col, alpha=0.85))
    # 核心筒
    for c in D["cores"]:
        for r in c["rects"]:
            prect(ax, r, facecolor="#999999", alpha=0.25, edgecolor="#333333", lw=1.5, hatch="//", zorder=3)
        r = c["rects"][0]
        p = P((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
        tag = c["name"] + "\n[%s]" % c["kind"]
        if c.get("label_area") is not None:
            tag += "\nS:%s / calc %.1f" % (c["label_area"], c["calc_area"])
        ax.text(p[0], p[1], tag, fontsize=9, ha="center", va="center", zorder=8, bbox=dict(boxstyle="round,pad=0.15", fc="#eeeeee", ec="#333", alpha=0.85))
    # 柱
    for r in D["columns"]:
        prect(ax, r, facecolor="#222222", edgecolor="none", zorder=6)
    # 墙
    for w in D["walls"]:
        a, b = P(*w["a"]), P(*w["b"])
        col = {"隔墙": "#1f3b73", "玻璃": "#00a0e0", "其它": "#8a5a00"}[w["type"]]
        lw = max(1.0, w["t"] * 40)
        ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=lw, solid_capstyle="butt", zorder=5, alpha=0.9 if w["src"] == "新建" else 0.55)
    # 地面划线
    for z in D.get("zone_lines", []):
        a, b = P(*z["a"]), P(*z["b"])
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#2a9d2a", lw=1.6, ls=(0, (6, 3)), zorder=5)
    # 台、家具、设备
    for t in D["tables"]:
        prect(ax, t["rect"], facecolor="#c49a6c", edgecolor="#6b4a2b", lw=1, alpha=0.8, zorder=6)
    for f in D["furniture"]:
        prect(ax, f["rect"], facecolor="#ffd36b", edgecolor="#a07800", lw=0.8, alpha=0.8, zorder=6)
    for e in D["equip"]:
        if "rect" in e:
            prect(ax, e["rect"], facecolor="#ff66cc", edgecolor="#990066", lw=1.2, alpha=0.6, zorder=6)
            r = e["rect"]
            p = P(r[0], r[3])
        else:
            s = e["seg"]
            a, b = P(s[0], s[1]), P(s[2], s[3])
            if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 1e-6:
                ax.plot([a[0]], [a[1]], marker="*", ms=18, color="#990066", zorder=9)
            else:
                ax.plot([a[0], b[0]], [a[1], b[1]], color="#990066", lw=5, zorder=9)
            p = a
        ax.text(p[0], p[1] + 0.25, e["name"], fontsize=9, color="#990066", zorder=9)
    # 门
    for d in D["door_list"]:
        s = d["seg"]
        a, b = P(s[0], s[1]), P(s[2], s[3])
        ax.plot([a[0], b[0]], [a[1], b[1]], color="red", lw=5, solid_capstyle="butt", zorder=10)
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ax.text(m[0], m[1] - 0.35, "%s %.2f" % (d["type"], d["w"]), fontsize=7, color="red", ha="center", va="top", zorder=10)
    ax.set_xlim(-51, 1); ax.set_ylim(-1, 28.2)
    ax.set_aspect("equal")
    import numpy as np
    ax.set_xticks(-np.arange(0, 51, 2)); ax.set_xticklabels([str(v) for v in range(0, 51, 2)])
    ax.set_yticks(np.arange(0, 28, 2))
    ax.grid(True, lw=0.3, color="#cde")
    ax.set_xlabel("ly（m，从南墙外皮往北；图上左 = 北）"); ax.set_ylabel("lx（m，从西墙外皮往东；图上上 = 东）")
    ax.set_title("%s 提取核对（灰 = CAD 原线；色块 = rooms，虚线框 = 无墙/子区；深蓝粗线 = 隔墙（淡 = 原有）；浅蓝 = 内窗；绿虚线 = 单线地面划线；红 = 门洞；灰斜线 = 楼梯/电梯/卫生间）" % floor, fontsize=13)
    fig.tight_layout()
    fn = os.path.join(OUTDIR, floor + "_核对.png")
    fig.savefig(fn, dpi=90)
    plt.close(fig)
    print(fn)
