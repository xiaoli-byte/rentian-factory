# -*- coding: utf-8 -*-
"""从缓存里把双线墙自动配对成中心线段（局部坐标 m）。供 build_floor.py 调用，也可单独跑看候选：WA_SHEET=28-2F-布置 python walls_auto.py"""
import os, json, math
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
WALL_LAYERS = ("01-原建筑墙、柱",)
SHELL = dict(x0=0.0, x1=26.69, y0=0.0, y1=49.07, t=0.2)


def load(key):
    return json.load(open(os.path.join(HERE, "cache", key + ".json"), encoding="utf-8"))


def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def near_box(b, ex, tol=0.012):
    return all(abs(b[i] - ex[i]) <= tol for i in range(4))


def in_any(p, boxes, tol=0.005):
    return any(b[0] - tol <= p[0] <= b[2] + tol and b[1] - tol <= p[1] <= b[3] + tol for b in boxes)


def merge_iv(iv, gap=0.002):
    iv = sorted(iv)
    out = []
    for a, b in iv:
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def inter_iv(A, B):
    out = []
    i = j = 0
    while i < len(A) and j < len(B):
        a = max(A[i][0], B[j][0]); b = min(A[i][1], B[j][1])
        if b > a:
            out.append([a, b])
        if A[i][1] < B[j][1]:
            i += 1
        else:
            j += 1
    return out


def segments(D, exclude_boxes=(), keep_blocks=()):
    """轴向线段：('V', x, y0, y1) / ('H', y, x0, x1)。exclude_boxes：外包框与之吻合的多段线整条丢掉（家具、门扇、工作台…）。"""
    cols = D["columns"]
    segs = []
    for p in D["prims"]:
        if p["layer"] not in WALL_LAYERS:
            continue
        if p["blk"] and p["blk"] not in keep_blocks:
            continue
        if p["k"] not in ("line", "pline"):
            continue
        pts = p["pts"]
        if p["k"] == "pline" and len(pts) >= 2:
            b = bbox(pts)
            if any(near_box(b, ex) for ex in exclude_boxes):
                continue
        for a, c in zip(pts, pts[1:]):
            if abs(a[0] - c[0]) < 0.003 and abs(a[1] - c[1]) >= 0.02:
                x = round((a[0] + c[0]) / 2, 3)
                y0, y1 = sorted((a[1], c[1]))
                segs.append(("V", x, y0, y1))
            elif abs(a[1] - c[1]) < 0.003 and abs(a[0] - c[0]) >= 0.02:
                y = round((a[1] + c[1]) / 2, 3)
                x0, x1 = sorted((a[0], c[0]))
                segs.append(("H", y, x0, x1))
    # 丢掉柱子轮廓线（线段两端都在某个柱框边上）
    out = []
    for s in segs:
        if s[0] == "V":
            A, B = (s[1], s[2]), (s[1], s[3])
        else:
            A, B = (s[2], s[1]), (s[3], s[1])
        if any(in_any(A, [c]) and in_any(B, [c]) for c in cols):
            continue
        out.append(s)
    return out


def pair(segs, tmin=0.015, tmax=0.33, minlen=0.04):
    byV = defaultdict(list); byH = defaultdict(list)
    for s in segs:
        (byV if s[0] == "V" else byH)[s[1]].append([s[2], s[3]])
    cands = []
    for kind, by in (("V", byV), ("H", byH)):
        keys = sorted(by)
        ivs = {k: merge_iv(by[k]) for k in keys}
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                if b - a < tmin:
                    continue
                if b - a > tmax:
                    break
                for lo, hi in inter_iv(ivs[a], ivs[b]):
                    if hi - lo >= minlen:
                        cands.append([kind, a, b, lo, hi])
    # 去掉被更厚的候选完全包住的（同一方向、带宽在里面、区间有重叠的部分）
    res = []
    for c in cands:
        pieces = [[c[3], c[4]]]
        for d in cands:
            if d is c or d[0] != c[0]:
                continue
            if d[1] <= c[1] + 1e-6 and d[2] >= c[2] - 1e-6 and (d[2] - d[1]) > (c[2] - c[1]) + 1e-6:
                new = []
                for lo, hi in pieces:
                    if d[4] <= lo or d[3] >= hi:
                        new.append([lo, hi]); continue
                    if d[3] > lo:
                        new.append([lo, d[3]])
                    if d[4] < hi:
                        new.append([d[4], hi])
                pieces = new
        for lo, hi in pieces:
            if hi - lo >= 0.04:
                res.append([c[0], c[1], c[2], lo, hi])
    return res


def is_shell(w, tol=0.26):
    k, a, b, lo, hi = w
    m = (a + b) / 2
    if k == "V":
        return m < SHELL["x0"] + tol or m > SHELL["x1"] - tol
    return m < SHELL["y0"] + tol or m > SHELL["y1"] - tol


def to_wall(w):
    k, a, b, lo, hi = w
    m = round((a + b) / 2, 3); t = round(b - a, 3)
    if k == "V":
        return dict(a=[m, round(lo, 3)], b=[m, round(hi, 3)], t=t)
    return dict(a=[round(lo, 3), m], b=[round(hi, 3), m], t=t)


if __name__ == "__main__":
    key = os.environ.get("WA_SHEET", "28-2F-布置")
    D = load(key)
    segs = segments(D)
    ws = [w for w in pair(segs) if not is_shell(w)]
    for w in sorted(ws):
        print("%s  %7.3f/%7.3f (t=%.3f)  %7.3f – %7.3f  L=%.2f" % (w[0], w[1], w[2], w[2] - w[1], w[3], w[4], w[4] - w[3]))
    print(len(ws))
