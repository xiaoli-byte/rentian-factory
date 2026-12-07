# -*- coding: utf-8 -*-
"""每张原始平面图、每面外墙：自动找窗（墙厚中间的平行线）、外皮线断开处、墙中方框（两端有封口线、不是柱边）、
墙边的门弧 / 门块、贴墙的柱、墙两侧 1.5 m 内的文字。只打印，供人工写 specs.py。
环境变量 DT_SHEETS（默认 6 张原始图）、DT_WALLS（默认 SNWE）。也可被 import（detect_wall）。"""
import os, json, math, re
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
SHELL = {"26": (27.05, 50.07), "28": (26.69, 49.07)}


def load(key):
    with open(os.path.join(HERE, "cache", key + ".json"), encoding="utf-8") as f:
        return json.load(f)


def mk_tr(key, wall):
    W, Dp = SHELL[key[:2]]
    if wall == "W":
        return lambda lx, ly: (ly, lx)
    if wall == "E":
        return lambda lx, ly: (ly, W - lx)
    if wall == "S":
        return lambda lx, ly: (lx, ly)
    return lambda lx, ly: (lx, Dp - ly)


def wall_len(key, wall):
    W, Dp = SHELL[key[:2]]
    return Dp if wall in "WE" else W


def merge(iv, tol=0.005):
    iv = sorted(iv)
    out = []
    for a, b in iv:
        if out and a <= out[-1][1] + tol:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def detect_wall(C, key, wall, tmax=0.45):
    tr = mk_tr(key, wall)
    L = wall_len(key, wall)
    par = defaultdict(list)    # d -> [(s0,s1,layer)]
    perp = []                  # (s, d0, d1, layer)
    for s in C["segs"]:
        a = tr(s[0], s[1]); b = tr(s[2], s[3])
        if max(a[0], b[0]) < -0.3 or min(a[0], b[0]) > L + 0.3:
            continue
        if abs(a[1] - b[1]) < 0.003 and -0.02 <= a[1] <= tmax:
            par[round(a[1], 3)].append((min(a[0], b[0]), max(a[0], b[0]), s[4]))
        elif abs(a[0] - b[0]) < 0.003 and min(a[1], b[1]) > -0.05 and min(a[1], b[1]) < tmax:
            perp.append((a[0], min(a[1], b[1]), max(a[1], b[1]), s[4]))
    # 外皮 d=0；内皮：0.1~0.45 之间总长最大的那个 d
    cover = {d: sum(x[1] - x[0] for x in v) for d, v in par.items()}
    inner = max((d for d in cover if 0.1 <= d <= tmax), key=lambda d: cover[d])
    outer_iv = merge([(x[0], x[1]) for x in par.get(0.0, []) + par.get(-0.0, [])])
    # 窗：0 < d < inner 的平行线
    mids = []
    for d, v in par.items():
        if 0.015 < d < inner - 0.015:
            for x in v:
                if x[1] - x[0] >= 0.25:
                    mids.append((x[0], x[1], d, x[2]))
    wins = []
    for a, b in merge([(m[0], m[1]) for m in mids], tol=0.01):
        ds = sorted({m[2] for m in mids if m[0] >= a - 0.01 and m[1] <= b + 0.01})
        lays = sorted({m[3] for m in mids if m[0] >= a - 0.01 and m[1] <= b + 0.01})
        wins.append(dict(s0=round(a, 3), s1=round(b, 3), ds=ds, layers=lays))
    gaps = []
    prev = 0.0
    for a, b in outer_iv:
        if a - prev > 0.05:
            gaps.append((round(prev, 3), round(a, 3)))
        prev = max(prev, b)
    if L - prev > 0.05:
        gaps.append((round(prev, 3), round(L, 3)))
    # 柱：填充框贴到外皮（d 最小 < 0.05）
    cols = []
    for h in C["hatches"]:
        p = tr(h[0], h[1]); q = tr(h[2], h[3])
        s0, s1 = sorted((p[0], q[0])); d0, d1 = sorted((p[1], q[1]))
        if d0 < 0.05 and d1 > -0.05 and 0.25 < s1 - s0 < 1.0 and d1 - d0 < 1.2:
            cols.append((round(s0, 3), round(s1, 3), round(d0, 3), round(d1, 3)))
    cols.sort()
    # 墙中封口线（跨过整个墙厚，且不在柱边）
    caps = []
    for p in perp:
        if p[1] <= 0.01 and abs(p[2] - inner) <= 0.02:
            if not any(abs(p[0] - c[0]) < 0.01 or abs(p[0] - c[1]) < 0.01 for c in cols):
                caps.append((round(p[0], 3), p[3]))
    caps = sorted(set(caps))
    arcs = []
    for a in C["arcs"]:
        c = tr(a[0], a[1])
        if -1.5 < c[1] < 2.0 and -0.5 < c[0] < L + 0.5:
            arcs.append((round(c[0], 3), round(c[1], 3), a[2], a[5]))
    ins = []
    for i in C["inserts"]:
        c = tr(i["at"][0], i["at"][1])
        if -0.6 < c[1] < 0.8 and -0.5 < c[0] < L + 0.5 and i["name"].startswith("SDM"):
            ins.append((round(c[0], 3), round(c[1], 3), i["name"][:16]))
    texts = []
    for t in C["texts"]:
        c = tr(t[0], t[1])
        if -2.0 < c[1] < 1.6 and -1.0 < c[0] < L + 1.0:
            texts.append((round(c[0], 3), round(c[1], 3), t[2]))
    texts.sort()
    return dict(L=L, inner=inner, outer_iv=[(round(a, 3), round(b, 3)) for a, b in outer_iv], wins=wins, gaps=gaps, cols=cols,
                caps=caps, arcs=arcs, inserts=ins, texts=texts, par=par, perp=perp)


if __name__ == "__main__":
    keys = os.environ.get("DT_SHEETS", "26-1F-原始,26-2F-原始,26-3F-原始,28-1F-原始,28-2F-原始,28-3F-原始").split(",")
    for key in keys:
        C = load(key)
        for wall in os.environ.get("DT_WALLS", "SNWE"):
            R = detect_wall(C, key, wall)
            print("\n=====", key, wall, "墙长 %.2f  内皮 d=%.3f" % (R["L"], R["inner"]))
            print("  柱:", " ".join("%.2f~%.2f(d%.2f)" % (c[0], c[1], c[3]) for c in R["cols"]))
            print("  窗:", " | ".join("%.3f~%.3f w%.2f %s" % (w["s0"], w["s1"], w["s1"] - w["s0"], w["ds"]) for w in R["wins"]))
            print("  外皮断开:", R["gaps"])
            print("  墙中封口:", R["caps"])
            print("  弧:", R["arcs"])
            print("  门块:", R["inserts"])
            for t in R["texts"]:
                print("    T s=%7.3f d=%6.3f %s" % t)
