# -*- coding: utf-8 -*-
"""读 cache26_<key>.json 打印：文字、柱子、按图层的水平/竖直线（合并共线）、斜线、圆弧、块。
环境变量：D26_KEY（26-2F-布置）、D26_MODE（texts/cols/lines/arcs/ins/dims/all）、D26_MINLEN、D26_LAYER（只看某图层，可空）、
D26_WIN = lx0,ly0,lx1,ly1 只看窗口内的线"""
import os, json, math
from collections import defaultdict, Counter
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = os.environ.get("D26_KEY", "26-2F-布置")
MODE = os.environ.get("D26_MODE", "all")
MINLEN = float(os.environ.get("D26_MINLEN", "0.3"))
LAY = os.environ.get("D26_LAYER", "")
WIN = [float(v) for v in os.environ.get("D26_WIN", "-2,-2,30,53").split(",")]
C = json.load(open(os.path.join(HERE, "cache26_%s.json" % KEY), encoding="utf-8"))


def inwin(x, y):
    return WIN[0] <= x <= WIN[2] and WIN[1] <= y <= WIN[3]


if MODE in ("texts", "all"):
    for t in sorted(C["texts"], key=lambda t: (-t[1], t[0])):
        if not t[2].startswith(("CH", "LD")) and inwin(t[0], t[1]):
            print("T %7.3f %7.3f  %-30s %s h=%s" % (t[0], t[1], t[2], t[3], t[4]))
if MODE in ("cols", "all"):
    hs = sorted(C["hatches"], key=lambda h: (h[1], h[0]))
    for h in hs:
        print("H %7.3f %7.3f %7.3f %7.3f  %.3f×%.3f %s %s" % (h[0], h[1], h[2], h[3], h[2] - h[0], h[3] - h[1], h[4], h[5]))
if MODE in ("lines", "all"):
    rows = defaultdict(list)
    diag = []
    for s in C["segs"]:
        x0, y0, x1, y1, lay, typ, blk, idx = s
        if LAY and lay != LAY:
            continue
        if not (inwin(x0, y0) or inwin(x1, y1)):
            continue
        L = math.hypot(x1 - x0, y1 - y0)
        if L < MINLEN:
            continue
        if abs(x0 - x1) < 0.004:
            rows[("V", round((x0 + x1) / 2, 3), lay, blk)].append((min(y0, y1), max(y0, y1)))
        elif abs(y0 - y1) < 0.004:
            rows[("H", round((y0 + y1) / 2, 3), lay, blk)].append((min(x0, x1), max(x0, x1)))
        else:
            diag.append(s)
    for k in sorted(rows, key=lambda k: (k[0], k[1])):
        iv = sorted(rows[k])
        m = []
        for a, b in iv:
            if m and a <= m[-1][1] + 0.002:
                m[-1][1] = max(m[-1][1], b)
            else:
                m.append([a, b])
        print("%s %7.3f  %s  %s %s" % (k[0], k[1], " ".join("[%.3f–%.3f]" % (a, b) for a, b in m), k[2], k[3]))
    for s in diag:
        print("D %.3f,%.3f → %.3f,%.3f %s %s" % (s[0], s[1], s[2], s[3], s[4], s[6]))
if MODE in ("arcs", "all"):
    for a in sorted(C["arcs"], key=lambda a: (a[1], a[0])):
        if inwin(a[0], a[1]) and a[2] > 0.3:
            print("A c=(%.3f,%.3f) r=%.3f %.1f→%.1f %s %s" % tuple(a[:7]))
if MODE in ("ins", "all"):
    for i in C["inserts"]:
        print("I", i["name"], i["layer"], i["at"], [round(v, 3) for v in i["bbox"]])
if MODE in ("dims", "all"):
    for d in C["dims"]:
        print("DIM m=%.0f text=%r p=%s p2=%s p3=%s ang=%s" % (d["m"] or 0, d["text"], d["p"], d["p2"], d["p3"], d["ang"]))
