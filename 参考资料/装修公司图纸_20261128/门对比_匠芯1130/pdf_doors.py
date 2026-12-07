# -*- coding: utf-8 -*-
"""匠芯 11-30 施工图 PDF：平面布置图页上的门（门弧 = 一串短线段）→ 楼层局部坐标。
用法：python -X utf8 pdf_doors.py <fu.py> <out.json>"""
import json
import math
import sys

import numpy as np
import pymupdf

ns = {}
exec(open(sys.argv[1], encoding="utf-8").read(), ns)
FL = ns["FLOORS"]
fl_cols = ns["fl_cols"]
DIR = r"D:\Program Files\xwechat_files\wxid_ew558i51yb5a22_15e4\msg\file\2026-11"
PAGES = {"26栋2F": ("凯颜26栋施工图1130.pdf", 30), "26栋3F": ("凯颜26栋施工图1130.pdf", 53),
         "28栋2F": ("凯颜28栋施工图1130.pdf", 22), "28栋3F": ("凯颜28栋施工图1130.pdf", 39)}
PT = 25.4 / 72 / 1000          # 1 pt 在图纸上是多少 m（再乘比例）


def col_centers_pdf(dr, lo, hi):
    out = []
    for g in dr:
        f = g.get("fill")
        r = g["rect"]
        if f is None or max(f) > 0.4:
            continue
        if lo <= r.width <= hi and lo <= r.height <= hi:
            out.append(((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2))
    # 去重
    res = []
    for p in out:
        if all(abs(p[0] - q[0]) > 1 or abs(p[1] - q[1]) > 1 for q in res):
            res.append(p)
    return res


def lines_of(v, tol):
    v = sorted(v)
    out = [v[0]]
    for x in v[1:]:
        if x - out[-1] > tol:
            out.append(x)
    return out


def fit(pcols, lcols, scale):
    """PDF 点 → 局部 m。PDF 页面缩放过，比例按柱距定：PDF 柱线多的那个方向对局部 ly（长向），中间跨的柱距中位数对上我们的；
    再试 4 种正负，偏移按最多配对定，最后用配上的柱子最小二乘修比例和偏移。"""
    pc = np.array(pcols)
    L = np.array(lcols)
    ax = 0 if np.ptp(pc[:, 0]) > np.ptp(pc[:, 1]) else 1          # PDF 长向
    swap = ax == 0                                                  # PDF x 是长向 → 对 ly
    pl = lines_of(pc[:, ax], 0.5)
    ll = lines_of(L[:, 1], 0.3)
    sp_p = np.median(np.diff(pl)[np.diff(pl) > 1.0])
    sp_l = np.median(np.diff(ll)[np.diff(ll) > 3.0])
    s = sp_l / sp_p
    best = None
    for _ in (0,):
        for sx in (1, -1):
            for sy in (1, -1):
                P = np.array([((py if swap else px) * sx * s, (px if swap else py) * sy * s) for px, py in pcols])
                # 偏移候选：每对 (i, j)
                cands = {}
                for i in range(len(P)):
                    for j in range(len(L)):
                        o = (round(L[j][0] - P[i][0], 1), round(L[j][1] - P[i][1], 1))
                        cands[o] = cands.get(o, 0) + 1
                for o, _ in sorted(cands.items(), key=lambda kv: -kv[1])[:20]:
                    Q = P + np.array(o)
                    d = np.min(np.hypot(Q[:, None, 0] - L[None, :, 0], Q[:, None, 1] - L[None, :, 1]), axis=1)
                    m = d < 0.35
                    if m.sum() < 4:
                        continue
                    # 精修偏移
                    idx = np.argmin(np.hypot(Q[:, None, 0] - L[None, :, 0], Q[:, None, 1] - L[None, :, 1]), axis=1)
                    off = np.array(o) + np.mean(L[idx[m]] - Q[m], axis=0)
                    Q = P + off
                    d = np.min(np.hypot(Q[:, None, 0] - L[None, :, 0], Q[:, None, 1] - L[None, :, 1]), axis=1)
                    score = (int((d < 0.2).sum()), -float(np.mean(d[d < 0.2])) if (d < 0.2).any() else 0)
                    if best is None or score > best[0]:
                        best = (score, swap, sx, sy, s, off)
    # 最小二乘修比例、偏移（两个方向各一套 a·u + b）
    score, swap, sx, sy, s, off = best
    U = np.array([((py if swap else px) * sx, (px if swap else py) * sy) for px, py in pcols])
    Q = U * s + off
    dd = np.hypot(Q[:, None, 0] - L[None, :, 0], Q[:, None, 1] - L[None, :, 1])
    j = np.argmin(dd, axis=1)
    m = dd[np.arange(len(Q)), j] < 0.3
    kx = np.polyfit(U[m, 0], L[j[m], 0], 1)
    ky = np.polyfit(U[m, 1], L[j[m], 1], 1)
    Q = np.c_[np.polyval(kx, U[:, 0]), np.polyval(ky, U[:, 1])]
    d = np.hypot(Q[:, 0] - L[j, 0], Q[:, 1] - L[j, 1])
    print("   fit: matched", int(m.sum()), "of", len(U), "scale", np.round([kx[0], ky[0]], 5), "resid max", round(float(d[m].max()), 3))
    return best, kx, ky


def circle_fit(pts):
    A = np.c_[2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))]
    b = (pts ** 2).sum(1)
    c, *_ = np.linalg.lstsq(A, b, rcond=None)
    r = math.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
    res = np.abs(np.hypot(pts[:, 0] - c[0], pts[:, 1] - c[1]) - r)
    return c[0], c[1], r, float(res.max())


def arcs(dr, T):
    out = []
    for g in dr:
        its = [it for it in g["items"] if it[0] == "l"]
        if len(its) < 5:
            continue
        # 把连续的线段拼成链
        chains, cur = [], [its[0][1], its[0][2]]
        for it in its[1:]:
            if abs(it[1].x - cur[-1].x) < 0.05 and abs(it[1].y - cur[-1].y) < 0.05:
                cur.append(it[2])
            else:
                chains.append(cur)
                cur = [it[1], it[2]]
        chains.append(cur)
        for ch in chains:
            if len(ch) < 6:
                continue
            pts = np.array([T(p.x, p.y) for p in ch])
            seg = np.hypot(*np.diff(pts, axis=0).T)
            if seg.max() > 0.25 or seg.sum() < 0.4:
                continue
            cx, cy, r, err = circle_fit(pts)
            if not (0.25 <= r <= 1.4) or err > 0.03 * r:
                continue
            a0 = math.atan2(pts[0][1] - cy, pts[0][0] - cx)
            a1 = math.atan2(pts[-1][1] - cy, pts[-1][0] - cx)
            sweep = abs((a1 - a0 + math.pi) % (2 * math.pi) - math.pi)
            if not (math.radians(60) <= sweep <= math.radians(110)):
                continue
            out.append(dict(c=(round(cx, 3), round(cy, 3)), r=round(r, 3), p0=tuple(np.round(pts[0], 3)), p1=tuple(np.round(pts[-1], 3)),
                            sweep=round(math.degrees(sweep))))
    # 去重（同一弧画两遍）
    res = []
    for a in out:
        if all(math.hypot(a["c"][0] - b["c"][0], a["c"][1] - b["c"][1]) > 0.05 or abs(a["r"] - b["r"]) > 0.05 for b in res):
            res.append(a)
    return res


result = {}
for key, (fn, pg) in PAGES.items():
    d = pymupdf.open(DIR + "\\" + fn)
    p = d[pg]
    dr = p.get_drawings()
    scale = 160 if fn.startswith("凯颜26") else 120
    s = scale * PT
    pc = col_centers_pdf(dr, 6.0, 14.0)          # 柱子实心块 6–14 pt（两份图都是这个范围；更小的是填充图案、字）
    lc = [((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) for q in fl_cols(FL[key])]
    print(key, "pdf cols", len(pc), "our cols", len(lc))
    best, kx, ky = fit(pc, lc, scale)
    (score, swap, sx, sy, s, off) = best
    print("   match", score, "swap", swap, sx, sy)

    def T(px, py, swap=swap, sx=sx, sy=sy, kx=kx, ky=ky):
        return (float(np.polyval(kx, (py if swap else px) * sx)), float(np.polyval(ky, (px if swap else py) * sy)))
    A = arcs(dr, T)
    # 柱网对称时转 180° 也全配上：另出一套，door_compare 按门对上多少挑
    L = np.array(lc)
    cx, cy = L[:, 0].min() + L[:, 0].max(), L[:, 1].min() + L[:, 1].max()

    variants = {}
    for fx in (1, -1):
        for fy in (1, -1):
            def T2(px, py, T=T, cx=cx, cy=cy, fx=fx, fy=fy):
                x, y = T(px, py)
                return (x if fx == 1 else cx - x, y if fy == 1 else cy - y)
            variants[f"{fx},{fy}"] = arcs(dr, T2)
    print("  arcs", {k: len(v) for k, v in variants.items()})
    result[key] = dict(variants=variants, T=dict(swap=bool(swap), sx=sx, sy=sy, kx=list(map(float, kx)), ky=list(map(float, ky)), flip_about=[cx, cy]))
json.dump(result, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
