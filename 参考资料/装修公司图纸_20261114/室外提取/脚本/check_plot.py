# -*- coding: utf-8 -*-
"""核对图：CAD 原线淡灰打底，叠上 室外.json 的房子、院墙、门柱、大门、门窗。
画法和原图一致：左 = 北、上 = 东（横轴 = -ly，纵轴 = lx），方便和 图\\ 里的 png 对照。"""
import os, json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from common import load, frame_std, frame_back, local

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
D = json.load(open(os.path.join(ROOT, "室外.json"), encoding="utf-8"))


def P(lx, ly):
    return (-ly, lx)


def rect_poly(r, **kw):
    x0, y0, x1, y1 = r
    return Polygon([P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)], closed=True, **kw)


def bg(ax, key, tf, color, box):
    L = local(load(key), tf)
    inb = lambda x, y: box[0] <= x <= box[2] and box[1] <= y <= box[3]
    for s in L["segs"]:
        if inb(s[0], s[1]) and inb(s[2], s[3]):
            a, b = P(s[0], s[1]), P(s[2], s[3])
            ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=0.5, zorder=1)
    for a in L["arcs"]:
        if inb(*a["c"]):
            w = a["world"]
            a0, a1 = w[3], w[4]
            if a1 < a0:
                a1 += 360
            n = max(6, int((a1 - a0) / 6))
            pts = [tf((w[0] + w[2] * math.cos(math.radians(a0 + (a1 - a0) * i / n)), w[1] + w[2] * math.sin(math.radians(a0 + (a1 - a0) * i / n)))) for i in range(n + 1)]
            q = [P(*p) for p in pts]
            ax.plot([p[0] for p in q], [p[1] for p in q], color=color, lw=0.5, zorder=1)
    for h in L["hatches"]:
        if inb(h[0], h[1]) and inb(h[2], h[3]) and (h[2] - h[0]) < 2:
            ax.add_patch(rect_poly(h[:4], fc=color, ec="none", zorder=1))


def wall_seg(rect, wall, s0, s1, t):
    x0, y0, x1, y1 = rect
    tt = (t or 0.15) / 2
    if wall == "W":
        return (x0 + tt, s0), (x0 + tt, s1)
    if wall == "E":
        return (x1 - tt, s0), (x1 - tt, s1)
    if wall == "S":
        return (s0, y0 + tt), (s1, y0 + tt)
    return (s0, y1 - tt), (s1, y1 - tt)


def draw(bkey, keys, box, building, out, title, label_pos):
    B = D[bkey]
    w = (box[3] - box[1]); h = (box[2] - box[0])
    fig, ax = plt.subplots(figsize=(18, 18 * h / w + 1.2))
    for key, tf, col in keys:
        bg(ax, key, tf, col, box)
    # 楼
    ax.add_patch(rect_poly([0, 0, building[0], building[1]], fc="none", ec="0.35", lw=1.0, ls="--", zorder=2))
    c = P(building[0] / 2, building[1] / 2)
    ax.text(c[0], c[1], "%s 主楼\n外皮 %.2f × %.2f" % (bkey, building[0], building[1]), ha="center", va="center", fontsize=14, color="0.4")
    # 院墙
    for wl in B["walls"]:
        a, b = P(*wl["a"]), P(*wl["b"])
        lw = 4 if wl["t"] else 2.5
        ax.plot([a[0], b[0]], [a[1], b[1]], color="darkorange", lw=lw, alpha=0.75, zorder=3, solid_capstyle="butt")
        L = math.hypot(wl["b"][0] - wl["a"][0], wl["b"][1] - wl["a"][1])
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        vert = abs(a[0] - b[0]) < 1e-6
        txt = "院墙 %.2f m%s%s" % (L, " t%.2f" % wl["t"] if wl["t"] else " 单线", " 高%.2f?" % wl["height"] if wl.get("height") else "")
        ax.text(m[0] + (0.4 if vert else 0), m[1] + (0 if vert else 0.4), txt, fontsize=8, color="saddlebrown", rotation=90 if vert else 0,
                ha="left" if vert else "center", va="center" if vert else "bottom", zorder=6)
    # 大门 / 门柱
    for g in B["gates"]:
        a, b = P(*g["a"]), P(*g["b"])
        ax.plot([a[0], b[0]], [a[1], b[1]], color="green", lw=3, ls=(0, (2, 1)), zorder=4)
        L = math.hypot(g["b"][0] - g["a"][0], g["b"][1] - g["a"][1])
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 1.2, "大门 净宽 %.2f\nly %.2f–%.2f" % (L, g["a"][1], g["b"][1]), color="green", fontsize=10, ha="center", va="top", zorder=6)
    for p in B["posts"]:
        ax.add_patch(rect_poly(p, fc="k", ec="k", zorder=5))
        ax.text(*P(p[0], (p[1] + p[3]) / 2), " 门柱 %.2f×%.2f" % (p[2] - p[0], p[3] - p[1]), fontsize=7, rotation=90, va="top", ha="center", zorder=6)
    # 房子
    cols = ["tab:blue", "tab:purple", "tab:red", "tab:green", "tab:brown", "tab:cyan"]
    for i, rm in enumerate(B["rooms"]):
        col = cols[i % len(cols)]
        ax.add_patch(rect_poly(rm["rect"], fc=col, ec=col, lw=2, alpha=0.18, zorder=3))
        ax.add_patch(rect_poly(rm["rect"], fc="none", ec=col, lw=1.6, zorder=4))
        for q in rm["inner"]:
            ax.add_patch(rect_poly(q, fc=col, ec=col, lw=0.8, zorder=4))
        for d in rm["doors"]:
            a, b = wall_seg(rm["rect"], d["wall"], d["s0"], d["s1"], rm["t"])
            a, b = P(*a), P(*b)
            ax.plot([a[0], b[0]], [a[1], b[1]], color="red", lw=5, zorder=5, solid_capstyle="butt")
        for wd in rm["windows"]:
            a, b = wall_seg(rm["rect"], wd["wall"], wd["s0"], wd["s1"], rm["t"])
            a, b = P(*a), P(*b)
            ax.plot([a[0], b[0]], [a[1], b[1]], color="blue", lw=5, zorder=5, solid_capstyle="butt")
        x0, y0, x1, y1 = rm["rect"]
        lab = "%s\n外皮 %.2f(东西) × %.2f(南北)\nlx %.2f–%.2f  ly %.2f–%.2f\n高 %s  墙 %.2f%s" % (
            rm["name"], x1 - x0, y1 - y0, x0, x1, y0, y1, ("%.1f" % rm["height"]) if rm["height"] else "—", rm["t"],
            ("\n门 " + "；".join("%s %.2f–%.2f %s" % (d["wall"], d["s0"], d["s1"], d["kind"]) for d in rm["doors"][:3]) + (" 等%d樘" % len(rm["doors"]) if len(rm["doors"]) > 3 else "")) if rm["doors"] else "\n门 图上没画")
        lp = label_pos.get(rm["name"])
        if lp:
            ax.annotate(lab, xy=P((x0 + x1) / 2, (y0 + y1) / 2), xytext=P(*lp), fontsize=9, color=col, ha="center", va="center", zorder=7,
                        arrowprops=dict(arrowstyle="->", color=col, lw=0.8), bbox=dict(fc="white", ec=col, alpha=0.85))
        else:
            ax.text(*P((x0 + x1) / 2, (y0 + y1) / 2), lab, fontsize=9, color=col, ha="center", va="center", zorder=7, bbox=dict(fc="white", ec=col, alpha=0.85))
    # 门廊
    pc = B.get("porch")
    if pc:
        ax.add_patch(rect_poly(pc["outline"], fc="gold", ec="goldenrod", lw=1.6, alpha=0.3, zorder=3))
        for q in pc["columns"]:
            ax.add_patch(rect_poly(q, fc="k", zorder=5))
        for q in pc["beams"] + [pc["wing_wall"]]:
            ax.add_patch(rect_poly(q, fc="goldenrod", ec="goldenrod", alpha=0.8, zorder=4))
        x0, y0, x1, y1 = pc["outline"]
        lp = label_pos.get("porch", ((x0 + x1) / 2 - 4, (y0 + y1) / 2))
        ax.annotate("%s\n%.2f × %.2f  原顶 %.1f\nlx %.2f–%.2f ly %.2f–%.2f" % (pc["name"], x1 - x0, y1 - y0, pc["height"], x0, x1, y0, y1),
                    xy=P((x0 + x1) / 2, (y0 + y1) / 2), xytext=P(*lp), fontsize=9, color="darkgoldenrod", ha="center", va="center", zorder=7,
                    arrowprops=dict(arrowstyle="->", color="goldenrod"), bbox=dict(fc="white", ec="goldenrod", alpha=0.85))
    ax.plot([], [], color="0.7", label="CAD 原线（%s）" % keys[0][0])
    if len(keys) > 1:
        ax.plot([], [], color=keys[1][2], label="CAD 原线（%s）" % keys[1][0])
    ax.plot([], [], color="darkorange", lw=4, label="院墙（提取）")
    ax.plot([], [], color="red", lw=5, label="门（提取）")
    ax.plot([], [], color="green", lw=3, ls="--", label="大门开口")
    ax.legend(loc="lower left", fontsize=10)
    ax.set_xlim(-box[3], -box[1]); ax.set_ylim(box[0], box[2]); ax.set_aspect("equal")
    xt = [v for v in range(int(math.floor(box[1] / 5) * 5), int(box[3]) + 1, 5)]
    ax.set_xticks([-v for v in xt]); ax.set_xticklabels([str(v) for v in xt])
    ax.set_xlabel("ly (m)　← 北　　　南 →", fontsize=11); ax.set_ylabel("lx (m)　上 = 东、下 = 西", fontsize=11)
    ax.grid(True, lw=0.25, color="0.85")
    ax.set_title(title, fontsize=14)
    fig.savefig(out, dpi=110, bbox_inches="tight")
    print("写出", out)


c26 = load("26-1F-布置B")
c26b = load("26-后楼-原始")
draw("26栋", [("26-1F-布置B", frame_std(c26), "0.7"), ("26-后楼-原始", frame_back(c26b), "lightsteelblue")],
     [-2, -8, 36, 58], (27.05, 50.07), os.path.join(ROOT, "26栋_核对.png"),
     "26栋 楼外房子 / 院墙核对（底图：26-1F-布置B 淡灰 + 26-后楼-原始 淡蓝；左 = 北、上 = 东）",
     {"电房": (21.0, 8.0), "仓库": (21.0, 32.0), "室外厕所（8 个厕位）": (14.0, 55.5)})
c28 = load("28-外墙")
draw("28栋", [("28-外墙", frame_std(c28, 3.42, 0.72), "0.7")],
     [-25, -8, 36, 52], (26.69, 49.07), os.path.join(ROOT, "28栋_核对.png"),
     "28栋 院子核对（底图：28-外墙 淡灰；左 = 北、上 = 东）",
     {"保安亭": (-13.0, 41.0), "东侧小房（北间）": (21.5, 13.0), "东侧小房（南间）": (21.5, -2.5), "porch": (-9.0, 2.0)})
