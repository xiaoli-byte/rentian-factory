# -*- coding: utf-8 -*-
"""匠芯天花布置图（11-28）、空调布置图（11-24）上的灯、天花机、空调管，换成楼内坐标，写 ceiling_items.json，给 make_overhead_routes.py 避让用。
运行：python -X utf8 模型/天车装修调整/export_ceiling_items.py"""
import os, json, math, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fitlib import transform, lamps, ac_units, JOBS, fitz, W26, W28, A26, A28, FU   # noqa: E402
from shapely.geometry import box as _box                       # noqa: E402
from shapely.ops import unary_union as _union                  # noqa: E402
# 11-30 三维页也要显示装修公司的灯、空调：28栋3F 没有天车，也一起读（28栋施工图 第 33 页三楼天花布置图、空调图第 3 页）
JOBS = list(JOBS) + [("28-3F", "28栋3F", W28, 33, A28, 3)]
# 11-30 1F 也加（两栋施工图第 11 页一楼天花布置图、空调图第 1 页）；1F 的柱网和 2F 一样，对位借用 2F 的柱子
JOBS += [("26-1F", "26栋1F", W26, 11, A26, 1), ("28-1F", "28栋1F", W28, 11, A28, 1)]
COLKEY = lambda key: key.replace("1F", "2F")

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ceiling_items.json")


def pipe_segs(pg, Linv, M):
    out = []
    for d in pg.get_drawings():
        col = d.get("color")
        if not col or not (col[0] < 0.2 and 0.3 < col[1] < 0.8 and col[2] > 0.8):
            continue
        for it in d["items"]:
            if it[0] != "l":
                continue
            p, q = it[1] * M, it[2] * M
            a, b = Linv(p.x, p.y), Linv(q.x, q.y)
            if math.dist(a, b) >= 0.6:
                out.append([[round(a[0], 2), round(a[1], 2)], [round(b[0], 2), round(b[1], 2)]])
    return out


def grid(lm):
    """600 方板灯 → 天花分格线的余数（lx、ly 各一个）：灯中心 ± 0.3"""
    pan = [l for l in lm if l[2] == "板灯"]
    if len(pan) < 6:
        return None
    def phase(vals):
        ang = [2 * math.pi * ((v - 0.3) % 0.6) / 0.6 for v in vals]
        s, c = sum(math.sin(a) for a in ang), sum(math.cos(a) for a in ang)
        return round((math.atan2(s, c) / (2 * math.pi) * 0.6) % 0.6, 3)
    return dict(x=phase([l[0] for l in pan]), y=phase([l[1] for l in pan]), step=0.6)


data = {}
for fk, key, cpdf, cp, apdf, ap in JOBS:
    pc = fitz.open(cpdf)[cp - 1]
    ck = COLKEY(key)
    _, Lc, _, _, Mc = transform(pc, ck)
    cols = _union([_box(*c).buffer(0.05) for c in FU.CAD_UPPER[ck]["columns"]])
    lm = [l for l in lamps(pc, Lc, Mc, ck) if not cols.intersects(_box(l[0] - l[3] / 2, l[1] - l[4] / 2, l[0] + l[3] / 2, l[1] + l[4] / 2))]   # 柱子填充会被误认成方板灯
    uniq = []
    for l in sorted(lm, key=lambda l: (-l[1], l[0])):
        if all(math.dist(l[:2], q[:2]) > 0.3 for q in uniq):
            uniq.append(l)
    pa = fitz.open(apdf)[ap - 1]
    _, La, _, _, Ma = transform(pa, ck)
    data[key] = dict(
        src=dict(ceiling="%s 第 %d 页" % (os.path.basename(cpdf), cp), ac="%s 第 %d 页" % (os.path.basename(apdf), ap)),
        ceiling=key not in ("26栋2F", "26栋1F", "28栋1F"),
        sheet=fk,
        grid=grid(uniq) if key not in ("26栋2F", "26栋1F", "28栋1F") else None,
        lamps=[dict(x=round(l[0], 2), y=round(l[1], 2), typ=l[2], w=round(l[3], 2), h=round(l[4], 2)) for l in uniq],
        ac=[[round(x, 2), round(y, 2)] for x, y in ac_units(pa, La, Ma)],
        pipes=pipe_segs(pa, La, Ma))
    print(key, "灯", len(uniq), "天花机", len(data[key]["ac"]), "管段", len(data[key]["pipes"]), "分格", data[key]["grid"])
json.dump(data, open(OUT + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.replace(OUT + ".tmp", OUT)
print("saved", OUT)
