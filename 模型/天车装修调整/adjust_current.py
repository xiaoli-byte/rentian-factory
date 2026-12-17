# -*- coding: utf-8 -*-
"""12-16 天车路线对装修、机电的调整，按「现行设计」核：底图用现行全套图纸（全套图纸_20261216 合订 PDF 里的灯具布置图、暖施空调平面图、
通风及净化风管平面图），要躲的灯、天花机、净化高效送风口、管线用 ceiling_items_现行.json（export_current_items.py 写）。
用户 12-16「你是不是没有参考现有的布局」→ adjust.py 读的是匠芯旧图（11-28 天花图、11-24 空调图），天花机、送风口、风管和现行暖施对不上，这个脚本替它核现行设计。

出：<楼层>_灯具调整.png、<楼层>_空调调整.png、<楼层>_风管调整.png、adjust.json（make_xlsx.py 读）。
运行：RT_OH_ROUTES=<路线 json> python -X utf8 adjust_current.py <输出目录> [对比用的原路线 json（画成灰色虚线）]"""
import json
import math
import os
import sys

import numpy as np
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import adjust as A                                    # noqa: E402  plan_moves / plan_ac_moves / render2 / room_of / BAND / GRID / AC_CLR
from fitlib import ROUTES, FU, Z, fitz               # noqa: E402

OUT = sys.argv[1]
A.OLD = json.load(open(sys.argv[2], encoding="utf-8"))["floors"] if len(sys.argv) > 2 else {}
SET = r"D:\稔田新办公楼\布局规划\全套图纸_20261216\00_稔田厂区全套图纸_20261216.pdf"
ITEMS = json.load(open(os.path.join(HERE, "ceiling_items_现行.json"), encoding="utf-8"))
SET_NAME = "全套图纸_20261216"
# 楼层 → [(图名, 合订 PDF 页码)]：灯具布置图（装施）、空调平面图（暖施）、通风及净化风管平面图（暖施）
PAGES = {"26栋2F": [("26栋二层灯具布置图", 51), ("26栋二层空调平面图", 130), ("26栋二层通风及净化风管平面图", 136)],
         "26栋3F": [("26栋三层灯具布置图", 52), ("26栋三层空调平面图", 131), ("26栋三层通风及净化风管平面图", 137)],
         "28栋2F": [("28栋二层灯具布置图", 54), ("28栋二层空调平面图", 133), ("28栋二层通风及净化风管平面图", 139)]}
SHORT = {"28栋2F": "28-2F", "26栋3F": "26-3F", "26栋2F": "26-2F"}
S0 = 17.708              # 合订 PDF 上 1 m 约多少 pt（1:160 @A3），对位时先按这个比例找柱子，再用配上的柱子最小二乘求准
HEPA_W = 0.6
os.makedirs(OUT, exist_ok=True)


def calib(pg, key):
    """柱子（填充块或描边框）↔ 楼内柱子中心，图上 x = x0 − ly·s、y = y0 − lx·s（图上往上 = 东、往左 = 北）→ (P, Linv, 配上的柱子数)。
    fitlib.transform 只认填充的柱子块，28栋的图柱子是描边框，所以另写"""
    M = pg.rotation_matrix
    cen = set()
    for d in pg.get_drawings():
        fl, co = d.get("fill"), d.get("color")
        if not ((fl and max(fl) <= 0.6) or (not fl and co and max(co) <= 0.3)):
            continue
        r = d["rect"] * M
        r.normalize()
        if 5 < r.width < 22 and 5 < r.height < 22 and 0.6 < r.width / r.height < 1.7:
            cen.add((round((r.x0 + r.x1) / 2, 1), round((r.y0 + r.y1) / 2, 1)))
    cen = sorted(cen)
    grid = {}
    for q in cen:
        grid.setdefault((round(q[0] / 4), round(q[1] / 4)), []).append(q)

    def near(x, y):
        for gx in range(round(x / 4) - 1, round(x / 4) + 2):
            for gy in range(round(y / 4) - 1, round(y / 4) + 2):
                for q in grid.get((gx, gy), []):
                    if abs(q[0] - x) < 3.5 and abs(q[1] - y) < 3.5:
                        return q
        return None
    cc = [((c[0] + c[2]) / 2, (c[1] + c[3]) / 2) for c in FU.CAD_UPPER[key]["columns"]]
    best = []
    for pa in cen:
        for ca in cc:
            x0, y0 = pa[0] + ca[1] * S0, pa[1] + ca[0] * S0
            m = [(c, near(x0 - c[1] * S0, y0 - c[0] * S0)) for c in cc]
            m = [(c, q) for c, q in m if q]
            if len(m) > len(best):
                best = m
    assert len(best) >= 8, "%s 对位失败：只配上 %d 根柱子" % (key, len(best))
    rows, rhs = [], []
    for (lx, ly), (qx, qy) in best:
        rows += [[1, 0, -ly], [0, 1, -lx]]
        rhs += [qx, qy]
    (x0, y0, s), *_ = np.linalg.lstsq(np.array(rows, float), np.array(rhs, float), rcond=None)

    def P(lx, ly):
        return ((x0 - ly * s) * Z, (y0 - lx * s) * Z)

    def Linv(px, py):
        return ((y0 - py / Z) / s, (x0 - px / Z) / s)
    return P, Linv, len(best)


def plan_hepa_moves(key, hepa, rails, keep, acs):
    """离轨道太近的净化高效送风口（风口边离轨道中心线 < BAND）：按 600 模数挪，先垂直于轨道挪；不出房间、不压柱 / 墙 / 灯 / 天花机 / 别的风口"""
    RG = A.rails_geom(rails)
    cols = unary_union([box(*c).buffer(0.1) for c in FU.CAD_UPPER[key]["columns"]])
    wl = [LineString([(a_, at), (b_, at)] if h_ else [(at, a_), (at, b_)]).buffer(max(t_, 0.1) / 2 + 0.1)
          for h_, at, a_, b_, t_, k_ in FU.cad_walls(FU.FLOORS[key])]
    walls = unary_union(wl)
    hb = lambda x, y: box(x - HEPA_W / 2, y - HEPA_W / 2, x + HEPA_W / 2, y + HEPA_W / 2)
    busy = list(keep) + [box(x - 0.42, y - 0.42, x + 0.42, y + 0.42) for x, y in acs]
    hits = [h for h in hepa if hb(h["x"], h["y"]).distance(RG) < A.BAND - 0.01]
    placed = [hb(h["x"], h["y"]) for h in hepa if h not in hits]
    out = []
    for h in hits:
        cx, cy = h["x"], h["y"]
        rname, room = A.room_of(key, cx, cy)
        d0 = A.nearest_dir((cx, cy), rails)
        perp = [(0, 1), (0, -1)] if d0 == "x" else [(1, 0), (-1, 0)]
        para = [(1, 0), (-1, 0)] if d0 == "x" else [(0, 1), (0, -1)]
        cand = sorted((k * A.GRID + pri * 0.01, cx + dx * k * A.GRID, cy + dy * k * A.GRID)
                      for k in range(1, 4) for pri, dirs in ((0, perp), (1, para)) for dx, dy in dirs)
        chosen = None
        for _, nx, ny in cand:
            R = hb(nx, ny)
            if R.distance(RG) < A.BAND or (room is not None and not room.buffer(0.01).contains(R)) or R.intersects(cols) or R.intersects(walls):
                continue
            if any(R.buffer(0.05).intersects(q) for q in busy + placed):
                continue
            chosen = (round(nx, 2), round(ny, 2), round(math.hypot(nx - cx, ny - cy), 2))
            break
        out.append(dict(x=round(cx, 2), y=round(cy, 2), w=HEPA_W, h=HEPA_W, room=rname, edge=round(hb(cx, cy).distance(RG), 2), to=chosen))
        if chosen:
            placed.append(hb(chosen[0], chosen[1]))
    return out


def mep_check(mep, rails):
    """现行管线和轨道：平面上顺着走（重合段比管宽 + 0.7 m 长）的逐段列出，横穿的按种类计数"""
    RG = A.rails_geom(rails)
    par, cross = [], {}
    for m in mep:
        g = LineString(m["pts"])
        if g.distance(RG) > m["w"] / 2 + 0.1:
            continue
        ov = RG.intersection(g.buffer(m["w"] / 2 + 0.1))
        for g_ in getattr(ov, "geoms", [ov]):            # 逐段：比管宽 + 0.7 m 长的算顺着走，其余算横穿（一根管线被横穿两次也是两处横穿）
            if g_.is_empty or g_.length < 1e-6:
                continue
            if g_.length > m["w"] + 0.7:
                c = g_.interpolate(0.5, normalized=True)
                par.append(dict(kind=m["kind"], w=round(m["w"] * 1000), len=round(g_.length, 1), x=round(c.x, 2), y=round(c.y, 2)))
            else:
                cross[m["kind"]] = cross.get(m["kind"], 0) + 1
    par.sort(key=lambda p: -p["len"])
    return par, cross


doc = fitz.open(SET)
data = {}
LEG0 = [("天车轨道（中心高 2.85 m）", (214, 96, 0)), ("轨道带 0.7 m", (240, 200, 160)), ("接料台", (40, 120, 200)), ("12-04 原方案的轨道（已换掉）", (110, 110, 110))]
for key, pages in PAGES.items():
    route = ROUTES[SHORT[key]]
    rails = route["rails"]
    RG = A.rails_geom(rails)
    it = ITEMS[key]
    lm = [(l["x"], l["y"], l["typ"], l["w"], l["h"]) for l in it["lamps"]]
    acs_all = [(a["x"], a["y"]) for a in it["ac"]]
    st_of = {(a["x"], a["y"]): (a["no"], a["st"]) for a in it["ac"]}
    ac_moves, acs_new = A.plan_ac_moves(key, acs_all, rails, lm)
    for i, m in enumerate(ac_moves, 1):
        no, st = st_of.get((m["x"], m["y"]), ("", "保留"))
        m.update(no="K%d" % i, ac_no=no, st=st)
    moves = A.plan_moves(key, lm, rails, acs_new)
    for i, m in enumerate(moves, 1):
        m["no"] = "L%d" % i
    keep = [A.lamp_rect(l[0], l[1], l[3], l[4]) for l in lm if A.lamp_rect(l[0], l[1], l[3], l[4]).distance(RG) >= A.BAND - 0.01]
    keep += [A.lamp_rect(m["to"][0], m["to"][1], m["w"], m["h"]) for m in moves if m["to"]]
    hmoves = plan_hepa_moves(key, it.get("hepa", []), rails, keep, acs_new)
    for i, m in enumerate(hmoves, 1):
        m["no"] = "F%d" % i
    par, cross = mep_check(it.get("mep", []), rails)
    for i, p in enumerate(par, 1):
        p["no"] = "G%d" % i
    acl = sorted([(x, y, round(Point(x, y).distance(RG), 2)) for x, y in acs_new], key=lambda u: u[2])
    names = ["%s《%s》（合订 PDF 第 %d 页）" % (SET_NAME, t, p) for t, p in pages]
    data[key] = dict(rail_len=round(sum(LineString(r).length for r in rails), 1), stations=len(route["stations"]), pick=route["pick"],
                     lamps_total=len(lm), moves=moves, ac=acl, ac_moves=ac_moves, hepa_total=len(it.get("hepa", [])), hepa_moves=hmoves,
                     mep_par=par, mep_cross=cross, pipes=[], page_ceiling=names[0], page_ac=names[1], page_duct=names[2], basis="现行设计")
    (tl, pl), (ta, pa_), (td, pd) = pages
    for (title, pno), kind in (((tl, pl), "灯具"), ((ta, pa_), "空调"), ((td, pd), "风管")):
        pg = doc[pno - 1]
        P, Linv, n = calib(pg, key)
        print("%s %s 第 %d 页：配上 %d 根柱子" % (key, kind, pno, n))
        base = "（底图：%s《%s》）" % (SET_NAME, title)
        if kind == "灯具":
            A.render2(pg, P, rails, route, moves, [], [], "%s · 天车轨道 × 灯具：要挪的灯和挪到哪里%s" % (key, base),
                      LEG0 + [("要挪的灯", (220, 30, 30)), ("挪到的位置", (0, 150, 60))], os.path.join(OUT, "%s_灯具调整.png" % key))
        elif kind == "空调":
            marks = [(m["no"] + "（%s%s）" % (m["ac_no"], "·待定" if m["st"] == "待定" else ""), m["x"], m["y"]) for m in ac_moves]
            marks += [(m["no"] + " 挪到", m["to"][0], m["to"][1]) for m in ac_moves if m["to"]]
            A.render2(pg, P, rails, route, [], marks, [], "%s · 天车轨道 × 空调天花机：离轨道不到 1 m 的%s" % (key, base),
                      LEG0 + [("离轨道不到 1 m 的天花机 / 要保留时挪到的位置", (0, 110, 230))], os.path.join(OUT, "%s_空调调整.png" % key))
        else:
            A.render2(pg, P, rails, route, hmoves, [], [(p["no"], p["x"], p["y"]) for p in par],
                      "%s · 天车轨道 × 净化送风口、风管和其他管线%s" % (key, base),
                      LEG0 + [("要挪的送风口", (220, 30, 30)), ("挪到的位置", (0, 150, 60)), ("和轨道顺着走的管线", (150, 40, 200))],
                      os.path.join(OUT, "%s_风管调整.png" % key))
json.dump(data, open(os.path.join(OUT, "adjust.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in data.items():
    print("==", k, "灯要挪 %d（挪不了 %d）" % (len(v["moves"]), sum(1 for m in v["moves"] if not m["to"])),
          "天花机", [(m["no"], m["ac_no"], m["st"], m["dist"], m["to"]) for m in v["ac_moves"]],
          "送风口要挪", [(m["no"], m["x"], m["y"], m["to"]) for m in v["hepa_moves"]],
          "顺着走的管线", [(p["no"], p["kind"], p["w"], p["len"]) for p in v["mep_par"]], "横穿", v["mep_cross"])
