# -*- coding: utf-8 -*-
"""消防系统图的布点和核算（楼内坐标 m）：分区（房间和大厅）、感烟探测器、手动报警按钮、消火栓、喷头、排烟判定。

2026-12-16 用户：「出消防系统图」「不要偷工减料……施工队施工都是要这些的」。现有的《消防报建底图》（make_fire_dxf.py，XF-00～14）只有防火分区、疏散、
应急照明布点、灭火器；喷淋、消火栓、火灾报警、防排烟没有图。这个模块按现行布局把这四样的点位排出来，make_fire_system.py 画图、出表。

原楼的消防设施（喷淋、消火栓、报警主机、消防泵房和水池）现状没有资料，这里一律按新装排，图上注明「现有的核查后能利用的利用」。
数从哪来：
  · 房间、外墙、核心筒：现行模型（make_cad_dxf.floor_data）；安全出口：make_fire_dxf.floor_fire（同报建底图）；外墙窗洞：hvac_layout.windows（实测原始平面）。
  · 探测器保护面积 / 半径、喷头间距、消火栓间距、排烟量、防烟分区：规范表值，由 make_fire_system.STD 传进来（P）。
  · 火灾危险等级怎么定、消火栓放哪：本模块的假设（厂房各层按中危险级 Ⅱ 级，28栋1F 按仓库危险级），都要消防设计单位定。
"""
import math
import os
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
NO_DET = ("卫生间", "洗手间", "男卫", "女卫", "卫生间前室")            # 不设感烟探测器的小间
WET = ("卫生间", "洗手间", "男卫", "女卫")


def regions(fd, cores):
    """一层的分区：砌墙围起来的房间各一块，核心筒各一块，其余（大厅、通道）按连通块 → [dict(name, kind, poly, area, rects)]"""
    from shapely.geometry import box as sbox, Polygon
    from shapely.ops import unary_union
    s = fd["shell"]
    t = s.get("t", 0.2)
    inner = sbox(t, t, s["W"] - t, s["D"] - t)
    out, used = [], []
    for c in cores:
        p = unary_union([sbox(*q) for q in c["rects"]]).intersection(inner)
        if p.area > 1.0:
            out.append(dict(name=c["name"].replace("（现有）", ""), kind="core", poly=p, rects=[list(q) for q in c["rects"]]))
            used.append(p)
    corep = unary_union(used) if used else Polygon()
    for r in fd["rooms"]:
        if not r.get("walled") or r.get("core") or r.get("wallonly") or r.get("sub") or "隔墙" in r["name"]:
            continue
        p = unary_union([sbox(*q) for q in r["rects"]]).intersection(inner).difference(corep)
        if p.is_empty or p.area < 1.0:
            continue
        out.append(dict(name=r["name"], kind="room", poly=p, rects=[list(q) for q in r["rects"]]))
        used.append(p)
    rest = inner.difference(unary_union(used).buffer(0.01)) if used else inner
    k = 0
    for p in getattr(rest.buffer(-0.15).buffer(0.15), "geoms", [rest.buffer(-0.15).buffer(0.15)]):
        if p.geom_type != "Polygon" or p.area < 4.0:
            continue
        k += 1
        out.append(dict(name="大厅 / 通道" + ("" if k == 1 else " %d" % k), kind="hall", poly=p, rects=None))
    for r in out:
        r["area"] = round(r["poly"].area, 1)
        c = r["poly"].representative_point()
        r["c"] = (c.x, c.y)
    return out


def _grid(poly, pitch, edge_max, rects=None):
    """在多边形里均布点：矩形房间逐块按边长等分（离墙半个间距）；不规则的大厅在外包框里按 pitch 打格，留在多边形里的要"""
    from shapely.geometry import Point
    pts = []
    if rects:
        done = []
        for q in rects:
            w, h = q[2] - q[0], q[3] - q[1]
            if w < 0.6 or h < 0.6:
                continue
            nx, ny = max(1, int(math.ceil(w / pitch - 1e-6))), max(1, int(math.ceil(h / pitch - 1e-6)))
            for i in range(nx):
                for j in range(ny):
                    p = (q[0] + (i + 0.5) * w / nx, q[1] + (j + 0.5) * h / ny)
                    if poly.buffer(0.05).contains(Point(*p)) and all(math.dist(p, o) > pitch * 0.45 for o in done):
                        pts.append(p)
                        done.append(p)
        return pts
    x0, y0, x1, y1 = poly.bounds
    nx, ny = max(1, int(math.ceil((x1 - x0) / pitch))), max(1, int(math.ceil((y1 - y0) / pitch)))
    inner = poly.buffer(-min(0.3, edge_max * 0.2))
    for i in range(nx):
        for j in range(ny):
            p = (x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny)
            if inner.contains(Point(*p)):
                pts.append(p)
    if not pts:
        c = poly.representative_point()
        pts = [(c.x, c.y)]
    return pts


def detectors(regs, P):
    """感烟探测器：每个分区按保护面积 A、保护半径 R 均布（K = 1.0）；卫生间不设。返回总数"""
    n = 0
    for r in regs:
        if any(t in r["name"] for t in NO_DET):
            r["det"], r["det_need"] = [], 0
            continue
        big = r["area"] > P["det_s_small"]
        A, R = (P["det_a_big"], P["det_r_big"]) if big else (P["det_a_small"], P["det_r_small"])
        need = int(math.ceil(r["area"] / float(A)))
        pitch = min(math.sqrt(A), R * math.sqrt(2.0))                # 方格边长：既不超保护面积，也不超保护半径
        pts = _grid(r["poly"], pitch, R, r["rects"])
        while len(pts) < need and pitch > 2.0:                       # 不规则房间打格后不够数：把格子缩小
            pitch *= 0.9
            pts = _grid(r["poly"], pitch, R, r["rects"])
        r["det"], r["det_need"], r["det_a"] = pts, need, A
        n += len(pts)
    return n


def sprinklers(regs, P, warehouse=False):
    """喷头：每个分区按最大间距均布；返回总数。warehouse = 本层按仓库危险级"""
    s_max, a_max = (P["spr_s_wh"], P["spr_a_wh"]) if warehouse else (P["spr_s"], P["spr_a"])
    n = 0
    for r in regs:
        if r["kind"] == "core" and ("楼梯" in r["name"] or "货梯" in r["name"] or "电梯" in r["name"] or "电房" in r["name"]):
            r["spr"], r["spr_rows"] = [], []                          # 楼梯间、电梯井不设；电房不能用水
            continue
        pts = _grid(r["poly"], s_max, s_max / 2.0, r["rects"])
        need = int(math.ceil(r["area"] / float(a_max)))
        pitch = s_max
        while len(pts) < need and pitch > 1.9:
            pitch *= 0.93
            pts = _grid(r["poly"], pitch, s_max / 2.0, r["rects"])
        rows = OrderedDict()                                         # 配水支管：按 ly 相同的一排连起来（东西向）
        for p in sorted(pts, key=lambda p: (round(p[1], 1), p[0])):
            rows.setdefault(round(p[1], 1), []).append(p)
        r["spr"], r["spr_need"], r["spr_rows"] = pts, need, [v for v in rows.values() if len(v) >= 2]
        n += len(pts)
    return n


def coverage(poly, pts, R, k=1, step=1.0):
    """多边形里有多少比例的地方离 pts 里至少 k 个点不超过 R（直线距离）；返回 (比例, 最不利点)"""
    from shapely.geometry import Point
    x0, y0, x1, y1 = poly.bounds
    tot = bad = 0
    worst = None
    y = y0 + step / 2
    while y < y1:
        x = x0 + step / 2
        while x < x1:
            if poly.contains(Point(x, y)):
                tot += 1
                ds = sorted(math.dist((x, y), p) for p in pts)
                d = ds[k - 1] if len(ds) >= k else 1e9
                if d > R:
                    bad += 1
                if worst is None or d > worst[0]:
                    worst = (d, (x, y))
            x += step
        y += step
    return (1.0 - bad / float(tot)) if tot else 1.0, worst


def hydrants(shell, cores, floor_poly, P):
    """室内消火栓：两个楼梯口各一个，再沿东侧补，直到每个地方都有 2 个栓够得着（直线距离不超过保护半径）；相邻两栓间距不超过规范上限"""
    Wd, D = shell["W"], shell["D"]
    pts = []
    for c in cores:
        if "楼梯" in c["name"]:
            q = c["rects"][0]
            y = q[3] + 0.6 if (q[1] + q[3]) / 2 < D / 2 else q[1] - 0.6         # 楼梯间进大厅那一侧的门边
            pts.append((min(q[2] - 0.6, Wd - 1.0), y))
    cand = [(Wd - 0.6, D * 0.5), (Wd - 0.6, D * 0.2), (Wd - 0.6, D * 0.8), (0.6, D * 0.5), (0.6, D * 0.3), (0.6, D * 0.7), (Wd / 2, D * 0.5)]   # 楼梯都在西侧，先补东墙
    R = P["hyd_r"]
    for c in cand:
        cov, worst = coverage(floor_poly, pts, R, k=2, step=1.5)
        if cov >= 0.999:
            break
        pts.append(c)
    cov, worst = coverage(floor_poly, pts, R, k=2, step=1.0)
    gaps = [min(math.dist(p, q) for q in pts if q != p) for p in pts]
    return pts, cov, worst, max(gaps) if gaps else 0.0


def buttons(exits, floor_poly, P):
    """手动火灾报警按钮：每个安全出口旁一个；离最近按钮直线距离超过限值的地方再补（步行距离要按实际路线复核）"""
    from shapely.geometry import Point
    pts = [((e["seg"][0] + e["seg"][2]) / 2, (e["seg"][1] + e["seg"][3]) / 2) for e in exits]
    pts = [p for i, p in enumerate(pts) if all(math.dist(p, q) > 3.0 for q in pts[:i])]
    inner = floor_poly.buffer(-0.5)
    pts = [(min(max(p[0], inner.bounds[0]), inner.bounds[2]), min(max(p[1], inner.bounds[1]), inner.bounds[3])) for p in pts]
    R = P["btn_r"]
    for _ in range(8):
        cov, worst = coverage(floor_poly, pts, R, k=1, step=1.5)
        if cov >= 0.999 or worst is None:
            break
        pts.append(worst[1])
    return pts, coverage(floor_poly, pts, R, k=1, step=1.0)


def smoke(regs, shell, win, Hof, P, sealed=()):
    """排烟判定：哪些分区要排烟、自然排烟行不行、机械排烟量、要分几个防烟分区。Hof(分区) = 净高 m；sealed = 外窗封死的房间名（洁净室）"""
    from shapely.geometry import LineString
    Wd, D = shell["W"], shell["D"]
    wlines = []
    for wall in "WESN":
        for a, b in win.get(wall) or []:
            if wall == "W":
                wlines.append((LineString([(0, a), (0, b)]), b - a))
            elif wall == "E":
                wlines.append((LineString([(Wd, a), (Wd, b)]), b - a))
            elif wall == "S":
                wlines.append((LineString([(a, 0), (b, 0)]), b - a))
            else:
                wlines.append((LineString([(a, D), (b, D)]), b - a))
    ch = (win.get("ch") or 2000) / 1000.0
    out = []
    for r in regs:
        nm = r["name"]
        H = Hof(r)
        d_nat = min(P["smoke_d"], P["smoke_d_h"] * H)                  # 自然排烟：离排烟窗不超过 30 m，工业建筑还不超过净高的 2.8 倍
        za, zl = next((a_, l_) for hmax_, a_, l_ in P["zones"] if H <= hmax_)   # 防烟分区的面积、长边上限随净高变
        need, why = False, ""
        if r["kind"] == "core" or any(t in nm for t in WET):
            pass
        elif r["area"] > P["smoke_a"]:
            need, why = True, "建筑面积大于 %d ㎡ 的丙类生产场所 / 库房" % P["smoke_a"]
        wins = [] if nm in sealed else [(ln, w) for ln, w in wlines if r["poly"].buffer(0.45).intersects(ln)]
        has_win = bool(wins)
        if not need and not has_win and r["kind"] != "core" and not any(t in nm for t in WET) and r["area"] > P["smoke_a_nowin"]:
            need, why = True, ("没有可开启外窗的走道、大厅（大于 %d ㎡）" if r["kind"] == "hall" else "没有可开启外窗、大于 %d ㎡ 的房间") % P["smoke_a_nowin"]
        r["smoke_need"], r["smoke_why"] = need, why
        if not need:
            continue
        w_tot = sum(w for _ln, w in wins)
        a_win = w_tot * ch * P["smoke_open"]                            # 有效开启面积：窗宽 × 窗高 × 开启比例（推拉窗约一半）
        a_req = r["area"] * P["smoke_pct"]
        far = 0.0
        if wins:
            from shapely.geometry import Point
            x0, y0, x1, y1 = r["poly"].bounds
            y = y0 + 0.5
            while y < y1:
                x = x0 + 0.5
                while x < x1:
                    if r["poly"].contains(Point(x, y)):
                        far = max(far, min(ln.distance(Point(x, y)) for ln, _w in wins))
                    x += 1.0
                y += 1.0
        nat = has_win and a_win >= a_req and far <= d_nat
        x0, y0, x1, y1 = r["poly"].bounds
        long_side = max(x1 - x0, y1 - y0)
        n_zone = max(int(math.ceil(r["area"] / float(za))), int(math.ceil(long_side / float(zl))))
        q = max(P["smoke_q"] * r["area"] / n_zone, P["smoke_qmin"])
        r["smoke"] = dict(H=H, za=za, zl=zl, sealed=nm in sealed, win_w=round(w_tot, 1), a_win=round(a_win, 1), a_req=round(a_req, 1), far=round(far, 1), d_nat=round(d_nat, 1), natural=nat, n_zone=n_zone,
                          q=int(math.ceil(q / 500.0) * 500), long=round(long_side, 1),
                          why_not="" if nat else (("洁净室外窗封闭" if nm in sealed else "没有外窗") if not has_win else "；".join(t for t in (
                              "窗的有效面积 %.1f ㎡ 不够 %.1f ㎡" % (a_win, a_req) if a_win < a_req else "",
                              "最远点离外窗 %.1f m，超过 %.1f m" % (far, d_nat) if far > d_nat else "") if t)))
        out.append(r)
    return out
