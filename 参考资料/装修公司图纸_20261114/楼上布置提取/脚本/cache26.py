# -*- coding: utf-8 -*-
"""26栋 2F / 3F 平面布置图：把框内全部几何转成楼内局部坐标 (m)，存成 cache26_<key>.json，后面的脚本只读缓存。
局部坐标：lx = (Y - y0)/1000（西墙外皮往东），ly = (x1 - X)/1000（南墙外皮往北）。
这个变换是顺时针转 90°（行列式 +1，不镜像），所以局部角度 = 世界角度 - 90°。"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.normpath(os.path.join(HERE, "..", "..", "脚本"))
sys.path.insert(0, SCR)
_argv = sys.argv[:]
sys.argv = sys.argv[:1]          # geom.py 会把 argv[1:] 当图名跑
from sheets import SHEETS, TEXTS, DIMS, inside, msp
from geom import ents, hatch_boxes
sys.argv = _argv

KEYS = [k for k in os.environ.get("C26_SHEETS", "26-2F-布置,26-3F-布置").split(",") if k]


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
    box = SHEETS[key]
    es = ents(box)
    hb = hatch_boxes(es)
    cols = [h for h in hb if 300 <= h[2] - h[0] <= 900 and 300 <= h[3] - h[1] <= 900]
    y0 = min(c[1] for c in cols); x1 = max(c[2] for c in cols)
    tf = lambda p: (round((p[1] - y0) / 1000.0, 4), round((x1 - p[0]) / 1000.0, 4))
    out = dict(key=key, y0=y0, x1=x1, segs=[], arcs=[], hatches=[], inserts=[], texts=[], dims=[], circles=[])
    for h in hb:
        a, b = tf((h[0], h[1])), tf((h[2], h[3]))
        out["hatches"].append([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), h[4], h[5]])
    for i0, e0 in enumerate(es):
        t0 = e0.dxftype()
        blk = e0.dxf.name if t0 == "INSERT" else ""
        if t0 == "INSERT":
            pts = []
            for e in flat(e0):
                try:
                    if e.dxftype() == "LINE":
                        pts += [e.dxf.start, e.dxf.end]
                    elif e.dxftype() == "LWPOLYLINE":
                        pts += list(e.get_points("xy"))
                    elif e.dxftype() in ("ARC", "CIRCLE"):
                        c, r = e.dxf.center, e.dxf.radius
                        pts += [(c[0] - r, c[1] - r), (c[0] + r, c[1] + r)]
                except Exception:
                    pass
            if pts:
                L = [tf(p) for p in pts]
                out["inserts"].append(dict(name=blk, layer=e0.dxf.layer, at=list(tf(e0.dxf.insert)),
                                           bbox=[min(q[0] for q in L), min(q[1] for q in L), max(q[0] for q in L), max(q[1] for q in L)], idx=i0))
        for e in flat(e0):
            t = e.dxftype()
            lay = e0.dxf.layer if t0 == "INSERT" else e.dxf.layer
            try:
                if t == "LINE":
                    a, b = tf(e.dxf.start), tf(e.dxf.end)
                    out["segs"].append([a[0], a[1], b[0], b[1], lay, "L", blk, i0])
                elif t == "LWPOLYLINE":
                    p = [tf(q) for q in e.get_points("xy")]
                    if e.closed and p:
                        p.append(p[0])
                    for a, b in zip(p, p[1:]):
                        out["segs"].append([a[0], a[1], b[0], b[1], lay, "P", blk, i0])
                elif t == "ARC":
                    c = tf(e.dxf.center)
                    out["arcs"].append([c[0], c[1], round(e.dxf.radius / 1000.0, 4), round(e.dxf.start_angle - 90, 2), round(e.dxf.end_angle - 90, 2), lay, blk, i0])
                elif t == "CIRCLE":
                    c = tf(e.dxf.center)
                    out["circles"].append([c[0], c[1], round(e.dxf.radius / 1000.0, 4), lay, blk])
            except Exception as ex:
                print("skip", t, ex)
    for t in TEXTS:
        if inside(t[1], t[2], box):
            lx, ly = tf((t[1], t[2]))
            out["texts"].append([lx, ly, t[0], t[4], round(t[3], 1)])
    for d in DIMS:
        if d["p"] is not None and inside(d["p"][0], d["p"][1], box):
            q = [list(tf(v)) if v is not None else None for v in (d["p"], d["p2"], d["p3"])]
            out["dims"].append(dict(m=d["m"], text=d["text"], p=q[0], p2=q[1], p3=q[2], type=d["type"], ang=d["ang"]))
    fn = os.path.join(HERE, "cache26_%s.json" % key)
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(key, "segs", len(out["segs"]), "arcs", len(out["arcs"]), "hatch", len(out["hatches"]), "ins", len(out["inserts"]), "texts", len(out["texts"]), "dims", len(out["dims"]))
