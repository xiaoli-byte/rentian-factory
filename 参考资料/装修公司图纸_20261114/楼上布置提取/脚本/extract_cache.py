# -*- coding: utf-8 -*-
"""把 28栋 2F / 3F 布置图（及原始图）框内的实体全部转成楼内局部坐标（m），存成缓存 JSON，后面的脚本只读缓存。
局部坐标：lx = (Y - y0)/1000（从西墙外皮往东），ly = (x1 - X)/1000（从南墙外皮往北）；y0 = 柱填充框最小 y，x1 = 柱填充框最大 x。
用环境变量 EC_SHEETS 指定图（逗号分隔），默认 28-2F-布置,28-3F-布置。不用命令行参数（geom.py 会吃掉 argv）。"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "脚本"))
sys.path.insert(0, SCRIPT_DIR)
sys.argv = sys.argv[:1]
from sheets import SHEETS, TEXTS, DIMS, inside, msp, doc  # noqa
from geom import ents, hatch_boxes  # noqa

KEYS = [k for k in os.environ.get("EC_SHEETS", "28-2F-布置,28-3F-布置").split(",") if k]
OUT_DIR = os.path.join(HERE, "cache")
os.makedirs(OUT_DIR, exist_ok=True)


def frame(key):
    hb = hatch_boxes(ents(SHEETS[key]))
    cols = [h for h in hb if 300 <= h[2] - h[0] <= 900 and 300 <= h[3] - h[1] <= 900]
    y0 = min(c[1] for c in cols)
    x1 = max(c[2] for c in cols)
    return y0, x1, cols, hb


def flat(e, depth=0):
    if e.dxftype() == "INSERT" and depth < 5:
        try:
            for v in e.virtual_entities():
                yield from flat(v, depth + 1)
        except Exception:
            return
    else:
        yield e


from ezdxf import path as ezpath
from ezdxf.math import Matrix44


def explode(ins, m=None, depth=0):
    """自己按矩阵炸块（镜像块 virtual_entities 会失败）。产出 (实体类型, 图层, CAD 点列, 圆弧圆心或 None, 半径或 None)"""
    mm = ins.matrix44() if m is None else ins.matrix44() * m
    blk = doc.blocks.get(ins.dxf.name)
    if blk is None:
        return
    for e in blk:
        t = e.dxftype()
        lay = e.dxf.layer
        if t == "INSERT" and depth < 5:
            yield from explode(e, mm, depth + 1)
            continue
        if t in ("TEXT", "MTEXT", "ATTDEF", "HATCH", "DIMENSION", "POINT", "SOLID"):
            continue
        try:
            if t == "LINE":
                a = mm.transform(e.dxf.start); b = mm.transform(e.dxf.end)
                yield ("line", lay, [(a.x, a.y), (b.x, b.y)], None, None)
                continue
            if t in ("ARC", "CIRCLE"):
                c0 = e.dxf.center; r0 = e.dxf.radius
                a0, a1 = (e.dxf.start_angle, e.dxf.end_angle) if t == "ARC" else (0, 360)
                ext = e.dxf.get("extrusion", (0, 0, 1))
                raw = arc_pts((c0[0], c0[1]), r0, a0, a1)
                if ext[2] < 0:      # OCS 反向
                    raw = [(-x, y) for x, y in raw]; c0 = (-c0[0], c0[1])
                pts = []
                for q in raw:
                    v = mm.transform((q[0], q[1], 0)); pts.append((v.x, v.y))
                c = mm.transform((c0[0], c0[1], 0))
                sx = math.hypot(*mm.transform_direction((1, 0, 0))[:2])
                yield ("arc" if t == "ARC" else "circle", lay, pts, (c.x, c.y), r0 * sx)
                continue
            p = ezpath.make_path(e)
            p = p.transform(mm)
            pts = [(v.x, v.y) for v in p.flattening(2)]
            if not pts:
                continue
            yield ("pline", lay, pts, None, None)
        except Exception as ex:
            print("  explode skip", ins.dxf.name, t, ex)


def arc_pts(c, r, a0, a1, n=None):
    if a1 < a0:
        a1 += 360
    n = n or max(4, int((a1 - a0) / 5))
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


for key in KEYS:
    y0, x1, cols, hb = frame(key)
    tf = lambda p: (round((p[1] - y0) / 1000.0, 4), round((x1 - p[0]) / 1000.0, 4))
    box = SHEETS[key]
    es = ents(box)
    prims = []   # 每个：{k: line|arc|circle, layer, blk, pts / c,r,a0,a1}
    inserts = []
    for idx, e0 in enumerate(es):
        t0 = e0.dxftype()
        blk = e0.dxf.name if t0 == "INSERT" else ""
        lay0 = e0.dxf.layer
        if t0 in ("TEXT", "MTEXT", "HATCH"):
            continue
        allpts = []
        if t0 == "INSERT":
            sub = list(explode(e0))
            for (k, lay, pts_cad, c, r) in sub:
                lay2 = lay if lay != "0" else lay0
                pts = [tf(q) for q in pts_cad]
                d = dict(k=k, layer=lay2, blk=blk, ins=idx, pts=pts)
                if c is not None:
                    d["c"] = tf(c); d["r"] = round(r / 1000.0, 4)
                prims.append(d)
                allpts += pts
            good = [p for p in allpts if -5 < p[0] < 35 and -5 < p[1] < 60]
            bb = None
            if good:
                xs = [p[0] for p in good]; ys = [p[1] for p in good]
                bb = [min(xs), min(ys), max(xs), max(ys)]
            sx = e0.dxf.get("xscale", 1); sy = e0.dxf.get("yscale", 1)
            inserts.append(dict(idx=idx, name=blk, layer=lay0, ins=tf(e0.dxf.insert), rot=e0.dxf.get("rotation", 0),
                                scale=[sx, sy], bbox=bb, n=len(sub)))
            continue
        sub = list(flat(e0))
        for e in sub:
            t = e.dxftype()
            lay = e.dxf.layer if (t0 != "INSERT" or e.dxf.layer not in ("0",)) else lay0
            try:
                if t == "LINE":
                    pts = [tf(e.dxf.start), tf(e.dxf.end)]
                    prims.append(dict(k="line", layer=lay, blk=blk, ins=idx if blk else -1, pts=pts))
                elif t in ("LWPOLYLINE", "POLYLINE"):
                    if t == "LWPOLYLINE":
                        raw = [(q[0], q[1], q[4] if len(q) > 4 else 0) for q in e.get_points("xyseb")]
                    else:
                        raw = [(v.dxf.location[0], v.dxf.location[1], v.dxf.get("bulge", 0)) for v in e.vertices]
                    if e.closed and raw:
                        raw.append(raw[0])
                    pts = []
                    for (a, b) in zip(raw, raw[1:]):
                        pts.append(tf(a))
                        if abs(a[2]) > 1e-6:   # 带凸度的弧段
                            ang = 4 * math.atan(a[2])
                            dx, dy = b[0] - a[0], b[1] - a[1]
                            ch = math.hypot(dx, dy)
                            if ch > 0:
                                r = ch / (2 * math.sin(abs(ang) / 2))
                                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                                h = r * math.cos(abs(ang) / 2)
                                nx, ny = -dy / ch, dx / ch
                                s = 1 if ang > 0 else -1
                                cx, cy = mx + s * nx * h, my + s * ny * h
                                aa = math.degrees(math.atan2(a[1] - cy, a[0] - cx))
                                bb = math.degrees(math.atan2(b[1] - cy, b[0] - cx))
                                if ang > 0:
                                    seg = arc_pts((cx, cy), r, aa, bb)
                                else:
                                    seg = arc_pts((cx, cy), r, bb, aa)[::-1]
                                pts += [tf(q) for q in seg[1:-1]]
                    if raw:
                        pts.append(tf(raw[-1]))
                    prims.append(dict(k="pline", layer=lay, blk=blk, ins=idx if blk else -1, pts=pts))
                elif t == "ARC":
                    c, r = e.dxf.center, e.dxf.radius
                    pts = [tf(q) for q in arc_pts(c, r, e.dxf.start_angle, e.dxf.end_angle)]
                    prims.append(dict(k="arc", layer=lay, blk=blk, ins=idx if blk else -1, pts=pts, c=tf(c), r=round(r / 1000.0, 4)))
                elif t == "CIRCLE":
                    c, r = e.dxf.center, e.dxf.radius
                    pts = [tf(q) for q in arc_pts(c, r, 0, 360, 36)]
                    prims.append(dict(k="circle", layer=lay, blk=blk, ins=idx if blk else -1, pts=pts, c=tf(c), r=round(r / 1000.0, 4)))
                elif t == "ELLIPSE":
                    pts = [tf(q) for q in e.flattening(5)]
                    prims.append(dict(k="pline", layer=lay, blk=blk, ins=idx if blk else -1, pts=pts))
                elif t == "SPLINE":
                    pts = [tf(q) for q in e.flattening(5)]
                    prims.append(dict(k="pline", layer=lay, blk=blk, ins=idx if blk else -1, pts=pts))
                else:
                    continue
                allpts += prims[-1]["pts"]
            except Exception as ex:
                print("skip", t, ex)
        if t0 == "INSERT":
            good = [p for p in allpts if -5 < p[0] < 35 and -5 < p[1] < 60]
            if good:
                xs = [p[0] for p in good]; ys = [p[1] for p in good]
                inserts.append(dict(idx=idx, name=blk, layer=lay0, ins=tf(e0.dxf.insert), rot=e0.dxf.get("rotation", 0),
                                    bbox=[min(xs), min(ys), max(xs), max(ys)], n=len(sub)))
            else:
                inserts.append(dict(idx=idx, name=blk, layer=lay0, ins=tf(e0.dxf.insert), rot=e0.dxf.get("rotation", 0), bbox=None, n=len(sub)))
    texts = []
    for t in TEXTS:
        if inside(t[1], t[2], box):
            lx, ly = tf((t[1], t[2]))
            texts.append([lx, ly, t[0], t[4], t[3]])
    dims = []
    for d in DIMS:
        if d["p"] is not None and inside(d["p"][0], d["p"][1], box):
            dims.append(dict(m=d["m"], text=d["text"], p=tf(d["p"]), p2=tf(d["p2"]) if d["p2"] is not None else None,
                             p3=tf(d["p3"]) if d["p3"] is not None else None, layer=d["layer"]))
    colboxes = []
    for c in cols:
        a, b = tf((c[0], c[1])), tf((c[2], c[3]))
        colboxes.append([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])])
    hatches = []
    for h in hb:
        a, b = tf((h[0], h[1])), tf((h[2], h[3]))
        hatches.append([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), h[4], h[5]])
    out = dict(key=key, y0=y0, x1=x1, columns=colboxes, hatches=hatches, prims=prims, inserts=inserts, texts=texts, dims=dims)
    fn = os.path.join(OUT_DIR, key + ".json")
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    from collections import Counter
    print(key, "prims", len(prims), Counter((p["k"], p["layer"]) for p in prims).most_common(20))
    print("  inserts", Counter(i["name"] for i in inserts), "texts", len(texts), "dims", len(dims), "cols", len(colboxes))
