# -*- coding: utf-8 -*-
"""核对图：CAD 线淡灰打底，叠提取结果。方向和 CAD 原图一致（左 = 北、下 = 西）：横轴 = ly（向左增大），纵轴 = lx。
环境变量 CP_BOX = lx0,ly0,lx1,ly1 可只画局部（自己核对用）。"""
import os, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
PALETTE = ["#ffcc80", "#a5d6a7", "#90caf9", "#ce93d8", "#fff59d", "#80cbc4", "#f48fb1", "#bcaaa4", "#c5e1a5", "#b39ddb", "#ffab91", "#81d4fa", "#e6ee9c", "#f8bbd0"]


def P(lx, ly):
    return (ly, lx)


def rect_patch(r, **kw):
    return Rectangle(P(r[0], r[1]), r[3] - r[1], r[2] - r[0], **kw)


def plot(out, D, fn, box=None, scale=None, dpi=110):
    box = box or [float(v) for v in os.environ.get("CP_BOX", "-1.2,-1.0,27.9,50.1").split(",")]
    W = box[3] - box[1]; H = box[2] - box[0]
    s = scale or (26.0 / W)
    fig = plt.figure(figsize=(W * s + 0.6, H * s + 2.2))
    ax = fig.add_axes([0.3 / (W * s + 0.6), 1.6 / (H * s + 2.2), W * s / (W * s + 0.6), H * s / (H * s + 2.2)])
    # CAD 底图
    for p in D["prims"]:
        pts = p["pts"]
        if not any(box[0] - 1 <= q[0] <= box[2] + 1 and box[1] - 1 <= q[1] <= box[3] + 1 for q in pts):
            continue
        xs = [q[1] for q in pts]; ys = [q[0] for q in pts]
        ax.plot(xs, ys, color="#b0b0b0", lw=0.35, zorder=1)
    # 房间
    big = sorted(out["rooms"], key=lambda r: -r["calc_area"])
    for i, r in enumerate(big):
        col = PALETTE[i % len(PALETTE)]
        for q in r["rects"]:
            ax.add_patch(rect_patch(q, facecolor=col, alpha=0.30 if r["enclosed"] else 0.22, edgecolor=col, lw=0.8,
                                    hatch=None if r["enclosed"] else "..", zorder=2))
    for r in out["rooms"]:
        if r.get("label_at"):
            lx, ly = r["label_at"]
        else:
            q = max(r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
            lx, ly = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
        la = r["label_area"]
        s2 = "%s\n图 %s / 算 %.1f%s" % (r["name"], ("%g" % la) if la else "—", r["calc_area"], "" if r["enclosed"] else "（敞开）")
        ax.text(*P(lx - 0.9, ly), s2, fontsize=7.5, ha="center", va="center", color="#0d47a1", zorder=9,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))
    # 核心
    for c in out["cores"]:
        for q in c["rects"]:
            ax.add_patch(rect_patch(q, facecolor="#e0e0e0", alpha=0.55, edgecolor="#616161", lw=0.8, hatch="//", zorder=2))
        q = c["rects"][-1]
        ax.text(*P((q[0] + q[2]) / 2, (q[1] + q[3]) / 2), c["name"], fontsize=7.5, ha="center", va="center", color="#212121", zorder=9,
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.7))
    # 墙
    for w in out["walls"]:
        col = {"隔墙": "#212121", "玻璃": "#00acc1", "其它": "#8d6e63"}[w["type"]]
        lw = max(1.0, w["t"] * 22)
        ls = "--" if w.get("single_line") else "-"
        ax.plot([w["a"][1], w["b"][1]], [w["a"][0], w["b"][0]], color=col, lw=lw, ls=ls, solid_capstyle="butt", zorder=5)
    # 柱
    for c in out["columns"]:
        ax.add_patch(rect_patch(c, facecolor="black", edgecolor="black", zorder=6))
    # 工作台、家具、设备
    for t in out["tables"]:
        ax.add_patch(rect_patch(t["rect"], facecolor="#a1887f", alpha=0.8, edgecolor="#4e342e", lw=0.6, zorder=4))
    for f in out["furniture"]:
        col = {"办公桌": "#1e88e5", "椅子": "#43a047", "会议桌": "#6d4c41", "前台": "#e65100", "更衣柜": "#5e35b1", "其它": "#757575"}[f["type"]]
        ax.add_patch(rect_patch(f["rect"], facecolor=col, alpha=0.25, edgecolor=col, lw=0.7, zorder=4))
    for e in out["equip"]:
        if "rect" in e:
            ax.add_patch(rect_patch(e["rect"], facecolor="#ab47bc", alpha=0.35, edgecolor="#6a1b9a", lw=1.0, zorder=7))
            q = e["rect"]; cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
        else:
            q = e["seg"]
            ax.plot([q[1], q[3]], [q[0], q[2]], color="#8e24aa", lw=3.5, alpha=0.8, zorder=7)
            cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
        if not e.get("small"):
            ax.text(*P(cx + 0.45, cy), e["name"], fontsize=6.5, color="#6a1b9a", ha="center", zorder=10)
    # 门（红）
    seen = set()
    for grp in [r for r in out["rooms"]] + [c for c in out["cores"]]:
        for k, ds in (("doors", grp.get("doors", [])), ("inner_doors", grp.get("inner_doors", []))):
            for d in ds:
                tdd = tuple(d)
                if tdd in seen:
                    continue
                seen.add(tdd)
                ax.plot([d[1], d[3]], [d[0], d[2]], color="#e53935", lw=3.2, solid_capstyle="butt", zorder=8)
    ax.set_xlim(box[3], box[1]); ax.set_ylim(box[0], box[2]); ax.set_aspect("equal")
    import numpy as np
    ax.set_xticks(np.arange(math.ceil(box[1]), box[3], 1.0)); ax.set_yticks(np.arange(math.ceil(box[0]), box[2], 1.0))
    ax.tick_params(labelsize=6)
    ax.grid(True, lw=0.25, color="#cfd8dc", zorder=0)
    ax.set_xlabel("ly（m，从南墙外皮往北；图左 = 北）", fontsize=8)
    ax.set_ylabel("lx（m，从西墙外皮往东；图下 = 西）", fontsize=8)
    fig.text(0.01, 1 - 0.25 / (H * s + 2.2), "%s 核对图（%s）：色块 = 房间（点状 = 敞开区），灰斜线 = 楼梯/电梯/卫生间，黑线 = 隔墙，青线 = 玻璃隔断，棕线 = 其它（虚线 = 单线），红 = 门洞，"
             "黑块 = 柱，棕块 = 工作台，彩框 = 家具，紫 = 设备/开口；底图淡灰 = CAD 原线" % (out["floor"], out["sheet"]), fontsize=10)
    fig.savefig(fn, dpi=dpi)
    plt.close(fig)
    print("核对图", fn)
