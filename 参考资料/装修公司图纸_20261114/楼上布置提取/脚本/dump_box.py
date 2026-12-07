# -*- coding: utf-8 -*-
"""列出缓存里某个范围内的图元（局部坐标 m）。DB_SHEET, DB_BOX=lx0,ly0,lx1,ly1, DB_LAYERS（可选，逗号分隔，前缀匹配）, DB_SKIP（跳过的图层前缀）"""
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
key = os.environ.get("DB_SHEET", "28-2F-布置")
D = json.load(open(os.path.join(HERE, "cache", key + ".json"), encoding="utf-8"))
b = [float(v) for v in os.environ["DB_BOX"].split(",")]
lays = [s for s in os.environ.get("DB_LAYERS", "").split(",") if s]
skip = [s for s in os.environ.get("DB_SKIP", "toilet,PDF_P").split(",") if s]


def inb(p):
    return b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]


for p in D["prims"]:
    if lays and not any(p["layer"].startswith(l) for l in lays):
        continue
    if any(p["layer"].startswith(s) for s in skip):
        continue
    if not any(inb(q) for q in p["pts"]):
        continue
    if p["k"] in ("line",):
        (a, c) = p["pts"]
        print("L %-14s %7.3f,%7.3f -> %7.3f,%7.3f  %s" % (p["layer"][:14], a[0], a[1], c[0], c[1], p["blk"][:20]))
    elif p["k"] in ("arc", "circle"):
        print("%s %-14s c=%7.3f,%7.3f r=%.3f  from %7.3f,%7.3f to %7.3f,%7.3f %s" % (p["k"][0].upper(), p["layer"][:14], p["c"][0], p["c"][1], p["r"],
              p["pts"][0][0], p["pts"][0][1], p["pts"][-1][0], p["pts"][-1][1], p["blk"][:20]))
    else:
        pts = p["pts"]
        s = " ".join("%.3f,%.3f" % (q[0], q[1]) for q in pts[:12])
        print("P %-14s n=%d %s%s %s" % (p["layer"][:14], len(pts), s, " ..." if len(pts) > 12 else "", p["blk"][:20]))
for i in D["inserts"]:
    if i["bbox"] and (inb(i["bbox"][:2]) or inb(i["bbox"][2:])):
        print("INS %s layer=%s ins=%s rot=%.0f bbox=%s" % (i["name"][:40], i["layer"], i["ins"], i["rot"], [round(v, 3) for v in i["bbox"]]))
for t in D["texts"]:
    if inb(t):
        print("T %7.3f,%7.3f %s [%s]" % (t[0], t[1], t[2], t[3]))
for d in D["dims"]:
    pts = [q for q in (d["p2"], d["p3"]) if q]
    if pts and all(inb(q) for q in pts):
        print("DIM %.0f  %s -> %s" % (d["m"] or 0, d["p2"], d["p3"]))
