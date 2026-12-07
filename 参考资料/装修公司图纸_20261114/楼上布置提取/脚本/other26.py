# -*- coding: utf-8 -*-
"""查 ents() 没收的实体类型（LEADER / SPLINE / POLYLINE / ELLIPSE / SOLID ...）以及起点不在框内、但穿过框的长线。"""
import os, sys, math
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "脚本")))
sys.argv = sys.argv[:1]
from sheets import SHEETS, msp, inside
import json

for key in os.environ.get("O26_SHEETS", "26-2F-布置,26-3F-布置").split(","):
    b = SHEETS[key]
    C = json.load(open(os.path.join(HERE, "cache26_%s.json" % key), encoding="utf-8"))
    y0, x1 = C["y0"], C["x1"]
    tf = lambda p: ((p[1] - y0) / 1000.0, (x1 - p[0]) / 1000.0)
    cnt = Counter()
    for e in msp:
        t = e.dxftype()
        try:
            bb = None
            if t in ("LINE", "LWPOLYLINE", "HATCH", "INSERT", "TEXT", "MTEXT", "CIRCLE", "ARC", "DIMENSION"):
                if t == "LINE":
                    s, en = e.dxf.start, e.dxf.end
                    # 起点在框外、终点在框内
                    if not inside(s[0], s[1], b) and inside(en[0], en[1], b):
                        print(key, "LINE 起点在框外", e.dxf.layer, [round(v, 3) for v in tf(s)], [round(v, 3) for v in tf(en)])
                elif t == "LWPOLYLINE":
                    pts = list(e.get_points("xy"))
                    if pts and not inside(pts[0][0], pts[0][1], b) and any(inside(p[0], p[1], b) for p in pts):
                        print(key, "LWPOLY 起点在框外", e.dxf.layer, [[round(v, 2) for v in tf(p)] for p in pts][:6])
                continue
            from ezdxf import bbox as B
            ex = B.extents([e])
            if ex.has_data and inside(ex.center.x, ex.center.y, b):
                cnt[(t, e.dxf.layer)] += 1
                print(key, t, e.dxf.layer, [round(v, 2) for v in tf(ex.extmin)], [round(v, 2) for v in tf(ex.extmax)])
        except Exception as exn:
            pass
    print(key, cnt)
