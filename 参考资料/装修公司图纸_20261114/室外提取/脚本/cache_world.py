# -*- coding: utf-8 -*-
"""读一次 DXF，把几张图框内的全部几何（块炸开）按世界坐标 (mm) 存进 cache/<图名>.pkl，后面的分析只读缓存。
不用命令行参数（geom.py import 时会把 argv[1:] 当图名跑）；要只跑几张用环境变量 CW_SHEETS。"""
import os, sys, math, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.normpath(os.path.join(HERE, "..", "..", "脚本"))
sys.path.insert(0, SCR)
sys.argv = sys.argv[:1]
from sheets import SHEETS, TEXTS, DIMS, inside, msp
from geom import ents, hatch_boxes

KEYS = [k for k in os.environ.get("CW_SHEETS", "26-1F-布置B,26-1F-布置,26-1F-原始,26-后楼-原始,26-后楼-布置,28-外墙,28-1F-原始").split(",") if k]
os.makedirs(os.path.join(HERE, "cache"), exist_ok=True)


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
    out = dict(key=key, box=box, segs=[], arcs=[], circles=[], hatches=[], hpolys=[], inserts=[], texts=[], dims=[])
    for h in hb:
        out["hatches"].append([float(v) for v in h[:4]] + [h[4], h[5]])
    for i0, e0 in enumerate(es):
        t0 = e0.dxftype()
        blk = e0.dxf.name if t0 == "INSERT" else ""
        if t0 == "HATCH":
            for path in e0.paths:
                vs = getattr(path, "vertices", None)
                pts = []
                if vs:
                    pts = [(float(v[0]), float(v[1])) for v in vs]
                else:
                    for ed in getattr(path, "edges", []):
                        if hasattr(ed, "start"):
                            pts.append((float(ed.start[0]), float(ed.start[1])))
                out["hpolys"].append(dict(layer=e0.dxf.layer, pat=e0.dxf.get("pattern_name", ""), pts=pts))
            continue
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
            ip = e0.dxf.insert
            bb = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)] if pts else None
            out["inserts"].append(dict(name=blk, layer=e0.dxf.layer, at=(float(ip[0]), float(ip[1])), rot=float(e0.dxf.get("rotation", 0)),
                                       sx=float(e0.dxf.get("xscale", 1)), sy=float(e0.dxf.get("yscale", 1)),
                                       bbox=[float(v) for v in bb] if bb else None, idx=i0))
        for e in flat(e0):
            t = e.dxftype()
            lay = e.dxf.layer
            if t0 == "INSERT" and lay == "0":
                lay = e0.dxf.layer
            try:
                if t == "LINE":
                    a, b = e.dxf.start, e.dxf.end
                    out["segs"].append([float(a[0]), float(a[1]), float(b[0]), float(b[1]), lay, "L", blk, i0])
                elif t == "LWPOLYLINE":
                    p = [(float(q[0]), float(q[1])) for q in e.get_points("xy")]
                    if e.closed and p:
                        p.append(p[0])
                    for a, b in zip(p, p[1:]):
                        out["segs"].append([a[0], a[1], b[0], b[1], lay, "P", blk, i0])
                elif t == "POLYLINE":
                    p = [(float(v.dxf.location[0]), float(v.dxf.location[1])) for v in e.vertices]
                    if e.is_closed and p:
                        p.append(p[0])
                    for a, b in zip(p, p[1:]):
                        out["segs"].append([a[0], a[1], b[0], b[1], lay, "Q", blk, i0])
                elif t == "ARC":
                    c = e.dxf.center
                    out["arcs"].append([float(c[0]), float(c[1]), float(e.dxf.radius), float(e.dxf.start_angle), float(e.dxf.end_angle), lay, blk, i0])
                elif t == "CIRCLE":
                    c = e.dxf.center
                    out["circles"].append([float(c[0]), float(c[1]), float(e.dxf.radius), lay, blk])
                elif t in ("TEXT", "MTEXT") and t0 == "INSERT":
                    p = e.dxf.insert
                    s = e.plain_text() if t == "MTEXT" else e.dxf.text
                    out["texts"].append([float(p[0]), float(p[1]), s, lay, 0.0, "blk:" + blk])
            except Exception as ex:
                print("skip", t, ex)
    for t in TEXTS:
        if inside(t[1], t[2], box):
            out["texts"].append([float(t[1]), float(t[2]), t[0], t[4], float(t[3]), ""])
    for d in DIMS:
        if d["p"] is not None and inside(d["p"][0], d["p"][1], box):
            q = [(float(v[0]), float(v[1])) if v is not None else None for v in (d["p"], d["p2"], d["p3"])]
            out["dims"].append(dict(m=d["m"], text=d["text"], p=q[0], p2=q[1], p3=q[2], type=d["type"], ang=d["ang"], layer=d["layer"]))
    fn = os.path.join(HERE, "cache", "%s.pkl" % key)
    with open(fn, "wb") as f:
        pickle.dump(out, f)
    print(key, "segs", len(out["segs"]), "arcs", len(out["arcs"]), "hatch", len(out["hatches"]),
          "ins", len(out["inserts"]), "texts", len(out["texts"]), "dims", len(out["dims"]))
