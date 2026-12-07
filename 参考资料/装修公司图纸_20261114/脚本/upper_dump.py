# -*- coding: utf-8 -*-
"""楼上各层（2F / 3F）平面布置图：按图层统计，列出文字（房间名、面积）和长线段，转成楼内局部坐标（m）。
局部坐标同 geom.py：lx 从西墙外皮往东，ly 从南墙外皮往北（图上左 = 北、下 = 西）。
运行：UD_SHEETS=28-2F-布置,28-3F-布置 python upper_dump.py（不给就四张都列）"""
import os, sys, math
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheets import SHEETS, TEXTS, inside
from geom import ents, hatch_boxes

KEYS = [k for k in os.environ.get("UD_SHEETS", "26-2F-布置,26-3F-布置,28-2F-布置,28-3F-布置").split(",") if k]
MODE = os.environ.get("UD_MODE", "summary")      # summary / texts / lines / all


def frame(key):
    hb = hatch_boxes(ents(SHEETS[key]))
    cols = [h for h in hb if 300 <= h[2] - h[0] <= 900 and 300 <= h[3] - h[1] <= 900]
    y0 = min(c[1] for c in cols); x1 = max(c[2] for c in cols)
    return y0, x1, cols


def flat(e, depth=0):
    if e.dxftype() == "INSERT" and depth < 4:
        try:
            for v in e.virtual_entities():
                yield from flat(v, depth + 1)
        except Exception:
            return
    else:
        yield e


for key in KEYS:
    y0, x1, cols = frame(key)
    tf = lambda p: ((p[1] - y0) / 1000.0, (x1 - p[0]) / 1000.0)
    es = ents(SHEETS[key])
    print("\n=====", key, "实体", len(es))
    print("图层", Counter(e.dxf.layer for e in es).most_common(30))
    print("类型", Counter(e.dxftype() for e in es).most_common(12))
    blocks = Counter(e.dxf.name for e in es if e.dxftype() == "INSERT")
    print("块", blocks.most_common(25))
    cl = sorted({(round(tf(((c[0] + c[2]) / 2, (c[1] + c[3]) / 2))[0], 2), round(tf(((c[0] + c[2]) / 2, (c[1] + c[3]) / 2))[1], 2)) for c in cols})
    print("柱中心", len(cl), "lx", sorted({a for a, b in cl}), "ly", sorted({b for a, b in cl}))
    if MODE in ("texts", "all"):
        b = SHEETS[key]
        for t in sorted((t for t in TEXTS if inside(t[1], t[2], b)), key=lambda t: (-t[2], t[1])):
            lx, ly = tf((t[1], t[2]))
            if -1 < lx < 28.5 and -1 < ly < 51:
                print("  T %6.2f %6.2f  %-28s %s" % (lx, ly, t[0][:40], t[4]))
    if MODE in ("lines", "all"):
        rows = set()
        for e0 in es:
            for e in flat(e0):
                lay = e0.dxf.layer if e0.dxftype() == "INSERT" else e.dxf.layer
                t = e.dxftype()
                pts = []
                if t == "LINE":
                    pts = [(e.dxf.start[0], e.dxf.start[1]), (e.dxf.end[0], e.dxf.end[1])]
                elif t == "LWPOLYLINE":
                    pts = [(q[0], q[1]) for q in e.get_points("xy")]
                    if e.closed and pts:
                        pts.append(pts[0])
                for a, c in zip(pts, pts[1:]):
                    A, C = tf(a), tf(c)
                    L = math.hypot(C[0] - A[0], C[1] - A[1])
                    if L >= float(os.environ.get("UD_MINLEN", "1.0")):
                        if abs(A[0] - C[0]) < 0.005:
                            rows.add(("V", round(A[0], 3), round(min(A[1], C[1]), 2), round(max(A[1], C[1]), 2), lay))
                        elif abs(A[1] - C[1]) < 0.005:
                            rows.add(("H", round(A[1], 3), round(min(A[0], C[0]), 2), round(max(A[0], C[0]), 2), lay))
        for r in sorted(rows, key=lambda r: (r[4], r[0], r[1], r[2])):
            print("  %s at %7.3f  %6.2f–%6.2f  %s" % r)
