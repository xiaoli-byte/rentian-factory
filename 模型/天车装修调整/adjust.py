# -*- coding: utf-8 -*-
"""天车轨道对灯具、天花、空调的调整：每盏要挪的灯给出挪到哪里，出标注图 + 数据（adjust.json）。
运行：python -X utf8 adjust.py <输出目录>"""
import sys, os, json, math
from shapely.geometry import box, LineString, Point
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fitlib import *          # noqa: F401,F403  transform / lamps / ac_units / ac_pipes / rail_dist / F / DPI / ROUTES / JOBS / FU / fitz / Image / ImageDraw

MAIN = __name__ == "__main__"     # 12-16 也给 adjust_current.py 当库用（plan_moves、render2 等），只有直接运行时才读参数、出图
OUT = sys.argv[1] if MAIN else None
OLD = json.load(open(sys.argv[2], encoding="utf-8"))["floors"] if MAIN and len(sys.argv) > 2 else {}     # 可选：原来的路线 json，画成灰色虚线对比
SHORT_KEY = {"28栋2F": "28-2F", "26栋3F": "26-3F", "26栋2F": "26-2F"}
if MAIN:
    os.makedirs(OUT, exist_ok=True)
BAND = 0.35                    # 轨道中心线两边各 0.35 m（轨道 + 小车 + 吊挂件）内不放灯
GRID = 0.6                     # 天花模数
AC_CLR = 1.0                   # 12-16 天花机中心离轨道中心线最小距离（同 make_overhead_routes.py）
AC_HALF = 0.42                 #       天花机面板半宽（约 840 见方）


def rails_geom(rails):
    return unary_union([LineString(r) for r in rails])


def lamp_rect(cx, cy, w, h):
    return box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def room_of(key, x, y):
    fl = FU.FLOORS[key]
    best = None
    for r in fl["rooms"]:
        u = unary_union([box(*q) for q in r["rects"]])
        if u.buffer(0.01).contains(Point(x, y)):
            if best is None or u.area < best[1].area:      # 子分区比母车间小，取最小那个的母车间
                best = (r, u)
    if best is None:
        return None, None
    r, u = best
    if r.get("parent"):
        par = next((q for q in fl["rooms"] if q["name"] == r["parent"]), None)
        if par:
            return par["name"], unary_union([box(*q) for q in par["rects"]])
    return r["name"], u


def nearest_dir(p, rails):
    """离 p 最近的轨道段的方向：'x'（沿 lx 走）或 'y'"""
    best = None
    for r in rails:
        for a, b in zip(r, r[1:]):
            d = dist_seg(p, a, b)
            if best is None or d < best[0]:
                best = (d, "x" if abs(b[0] - a[0]) > abs(b[1] - a[1]) else "y")
    return best[1]


def plan_ac_moves(key, acs, rails, lm):
    """12-16 离轨道中心线不到 AC_CLR 的天花机（避开人流方案里用户同意挪的；现行路线没有）：按 600 模数挪，同样挪的格数里取离轨道远的，
    挪后离轨道 ≥ AC_CLR + 0.05，不出原房间、不压柱、不压墙、不压留着的灯，离别的天花机 ≥ 2 m。返回 (挪位清单, 挪后的天花机位置)"""
    RG = rails_geom(rails)
    cols = unary_union([box(*c).buffer(0.1) for c in FU.CAD_UPPER[key]["columns"]])
    wl = []
    for h_, at, a_, b_, t_, k_ in FU.cad_walls(FU.FLOORS[key]):
        wl.append(LineString([(a_, at), (b_, at)] if h_ else [(at, a_), (at, b_)]).buffer(max(t_, 0.1) / 2 + 0.1))
    walls = unary_union(wl)
    keep = [lamp_rect(l[0], l[1], l[3], l[4]) for l in lm if lamp_rect(l[0], l[1], l[3], l[4]).distance(RG) >= BAND - 0.01]
    out, new = [], []
    for i, (x, y) in enumerate(acs):
        d0 = Point(x, y).distance(RG)
        if d0 >= AC_CLR - 1e-6:
            new.append((x, y))
            continue
        rname, room = room_of(key, x, y)
        others = [a for j, a in enumerate(acs) if j != i]
        cand = []
        for k in range(1, 5):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx * k * GRID, y + dy * k * GRID
                cand.append((k, -Point(nx, ny).distance(RG), nx, ny))
        chosen = None
        for k, nd, nx, ny in sorted(cand):
            R = box(nx - AC_HALF, ny - AC_HALF, nx + AC_HALF, ny + AC_HALF)
            if -nd < AC_CLR + 0.05 or (room is not None and not room.buffer(0.01).contains(R)):
                continue
            if R.intersects(cols) or R.intersects(walls) or any(R.intersects(q) for q in keep) or any(math.dist((nx, ny), a) < 2.0 for a in others):
                continue
            chosen = (round(nx, 2), round(ny, 2), round(-nd, 2))
            break
        out.append(dict(x=round(x, 2), y=round(y, 2), dist=round(d0, 2), room=rname, to=chosen))
        new.append((chosen[0], chosen[1]) if chosen else (x, y))
    return out, new


def plan_moves(key, lm, rails, acs):
    RG = rails_geom(rails)
    cols = unary_union([box(*c).buffer(0.1) for c in FU.CAD_UPPER[key]["columns"]])
    fl = FU.FLOORS[key]
    wl = []
    for h_, at, a_, b_, t_, k_ in FU.cad_walls(fl):
        wl.append(LineString([(a_, at), (b_, at)] if h_ else [(at, a_), (at, b_)]).buffer(max(t_, 0.1) / 2 + 0.1))
    walls = unary_union(wl)
    sh = FU.CAD_UPPER[key]["shell"]
    inner = box(sh.get("t", 0.2) + 0.15, sh.get("t_south", sh.get("t", 0.2)) + 0.15, sh["W"] - sh.get("t", 0.2) - 0.15, sh["D"] - sh.get("t", 0.2) - 0.15)
    step = 0.3 if key == "26栋2F" else GRID          # 26栋2F 不做吊顶，吊装灯按 0.3 挪；吊顶层按 600 模数
    acg = unary_union([box(x - 0.42, y - 0.42, x + 0.42, y + 0.42).buffer(0.3) for x, y in acs]) if acs else None
    hits = [l for l in lm if lamp_rect(*l[:2], l[3], l[4]).distance(RG) < BAND - 0.01]
    # 去重（同一盏灯画了两层）
    uniq = []
    for l in sorted(hits, key=lambda l: (-l[1], l[0])):
        if all(math.dist(l[:2], q[:2]) > 0.3 for q in uniq):
            uniq.append(l)
    hits = uniq
    placed = [lamp_rect(*l[:2], l[3], l[4]) for l in lm if l not in hits]
    moves = []
    for l in hits:
        cx, cy, typ, w, h = l
        rname, room = room_of(key, cx, cy)
        d0 = nearest_dir((cx, cy), rails)
        perp = [(0, 1), (0, -1)] if d0 == "x" else [(1, 0), (-1, 0)]       # 轨道沿 lx 走 → 灯沿 ly 挪
        para = [(1, 0), (-1, 0)] if d0 == "x" else [(0, 1), (0, -1)]
        cand = []
        for k in range(1, int(2.4 / step) + 1):
            for pri, dirs in ((0, perp), (1, para)):
                for dx, dy in dirs:
                    cand.append((k * step + pri * 0.01, cx + dx * k * step, cy + dy * k * step))
        cand.sort()
        chosen = None
        for sh, nx, ny in cand:
            R = lamp_rect(nx, ny, w, h)
            if R.distance(RG) < BAND:
                continue
            if not inner.contains(R) or R.intersects(walls) or LineString([(cx, cy), (nx, ny)]).intersects(walls):
                continue
            if R.intersects(cols):
                continue
            if acg is not None and R.intersects(acg):
                continue
            if any(R.buffer(0.05).intersects(p) for p in placed):
                continue
            chosen = (round(nx, 2), round(ny, 2), round(math.hypot(nx - cx, ny - cy), 2))
            break
        dist0 = lamp_rect(cx, cy, w, h).distance(RG)
        moves.append(dict(x=round(cx, 2), y=round(cy, 2), typ=typ, w=round(w, 2), h=round(h, 2), room=rname,
                          edge=round(dist0, 2), to=chosen))
        if chosen:
            placed.append(lamp_rect(chosen[0], chosen[1], w, h))
    return moves


def render2(pg, P, rails, route, lamp_moves, ac_marks, pipe_marks, title, legend, out):
    pix = pg.get_pixmap(dpi=DPI)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    s = abs(P(0, 1)[0] - P(0, 0)[0])
    for r in rails:
        for a, b in zip(r, r[1:]):
            d.line([P(*a), P(*b)], fill=(227, 139, 44, 80), width=int(2 * BAND * s))
    for r in rails:
        for a, b in zip(r, r[1:]):
            d.line([P(*a), P(*b)], fill=(214, 96, 0, 255), width=5)
    for r in OLD.get(SHORT_KEY.get(title.split(" ")[0], ""), {}).get("rails", []):     # 原来的轨道：灰色虚线
        for a, b in zip(r, r[1:]):
            pa, pb = P(*a), P(*b)
            n = max(1, int(math.dist(pa, pb) / 24))
            for i in range(0, n, 2):
                t0, t1 = i / n, min(1, (i + 1) / n)
                d.line([(pa[0] + (pb[0] - pa[0]) * t0, pa[1] + (pb[1] - pa[1]) * t0), (pa[0] + (pb[0] - pa[0]) * t1, pa[1] + (pb[1] - pa[1]) * t1)], fill=(110, 110, 110, 230), width=4)
    for st in route["stations"]:                                             # 接料台（线头外接的延伸辊道）+ 放箱点
        if st.get("stub"):
            x0, y0, x1, y1 = st["stub"]
            pa, pb = P(x0, y0), P(x1, y1)
            d.rectangle([min(pa[0], pb[0]), min(pa[1], pb[1]), max(pa[0], pb[0]), max(pa[1], pb[1])], fill=(40, 120, 200, 90), outline=(40, 120, 200, 255), width=3)
        x, y = P(*st["at"])
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(214, 96, 0, 255))
    x, y = P(*route["pick"])
    d.rectangle([x - 14, y - 14, x + 14, y + 14], outline=(214, 96, 0, 255), width=5)
    for m in lamp_moves:
        x0, y0 = P(m["x"], m["y"])
        R = 24
        d.ellipse([x0 - R, y0 - R, x0 + R, y0 + R], outline=(220, 30, 30, 255), width=5)
        d.text((x0 + R + 2, y0 - R - 10), m["no"], font=F(26, True), fill=(220, 30, 30, 255))
        if m["to"]:
            x1, y1 = P(m["to"][0], m["to"][1])
            hw, hh = m["h"] * s / 2, m["w"] * s / 2          # 图上横向 = ly，竖向 = lx
            d.rectangle([x1 - hw, y1 - hh, x1 + hw, y1 + hh], outline=(0, 150, 60, 255), width=5)
            d.line([x0, y0, x1, y1], fill=(0, 150, 60, 255), width=4)
            ang = math.atan2(y1 - y0, x1 - x0)
            for da in (2.6, -2.6):
                d.line([x1 + 18 * math.cos(ang + da) - 0, y1 + 18 * math.sin(ang + da), x1, y1], fill=(0, 150, 60, 255), width=4)
    for no, lx, ly in ac_marks:
        x0, y0 = P(lx, ly)
        d.ellipse([x0 - 30, y0 - 30, x0 + 30, y0 + 30], outline=(0, 110, 230, 255), width=5)
        d.text((x0 + 32, y0 - 38), no, font=F(26, True), fill=(0, 110, 230, 255))
    for no, lx, ly in pipe_marks:
        x0, y0 = P(lx, ly)
        d.ellipse([x0 - 26, y0 - 26, x0 + 26, y0 + 26], outline=(150, 40, 200, 255), width=5)
        d.text((x0 + 28, y0 - 36), no, font=F(26, True), fill=(150, 40, 200, 255))
    im = Image.alpha_composite(im, ov).convert("RGB")
    bar = Image.new("RGB", (im.width, 150), (30, 34, 44))
    bd = ImageDraw.Draw(bar)
    bd.text((30, 14), title, font=F(44, True), fill="white")
    x = 30
    for txt, col in legend:
        bd.rectangle([x, 98, x + 44, 126], fill=col)
        bd.text((x + 54, 90), txt, font=F(28), fill=(220, 224, 232))
        x += 54 + int(F(28).getlength(txt)) + 40
    res = Image.new("RGB", (im.width, im.height + 150), "white")
    res.paste(bar, (0, 0))
    res.paste(im, (0, 150))
    res.thumbnail((3600, 3600))
    res.save(out)


PG_NAME = {("28栋2F", 22): "28栋施工图1128 第 22 页「二楼天花布置图」", ("26栋3F", 43): "26栋施工图1128 第 43 页「三楼天花布置图」",
           ("26栋2F", 27): "26栋施工图1128 第 27 页「二楼天花布置图」"}
AC_NAME = {"28栋2F": "凯颜空调布置图261124 第 2 页（28栋二层）", "26栋3F": "26栋凯颜空调布置图261124 第 3 页（26栋三层）",
           "26栋2F": "26栋凯颜空调布置图261124 第 2 页（26栋二层）"}
SHORT = {"28栋2F": "28-2F", "26栋3F": "26-3F", "26栋2F": "26-2F"}
if MAIN:
    data = {}
    for fk, key, cpdf, cp, apdf, ap in JOBS:
        route = ROUTES[fk]
        rails = route["rails"]
        RG = rails_geom(rails)
        # 空调
        pa = fitz.open(apdf)[ap - 1]
        Pa, Linva, _, _, Ma = transform(pa, key)
        acs = ac_units(pa, Linva, Ma)
        pipes = sorted(ac_pipes(pa, Linva, Ma, rails), key=lambda u: (-u[1], u[0]))
        # 天花 / 灯
        pc = fitz.open(cpdf)[cp - 1]
        Pc, Linvc, _, _, Mc = transform(pc, key)
        lm = lamps(pc, Linvc, Mc, key)
        ac_moves, acs = plan_ac_moves(key, acs, rails, lm)      # 12-16 先挪天花机（现行路线没有要挪的），灯再按挪后的机位避让
        for i, m in enumerate(ac_moves, 1):
            m["no"] = "K%d" % i
        moves = plan_moves(key, lm, rails, acs)
        for i, m in enumerate(moves, 1):
            m["no"] = "L%d" % i
        acl = sorted([(x, y, round(Point(x, y).distance(RG), 2)) for x, y in acs], key=lambda u: u[2])
        pipel = [dict(no="G%d" % i, x=round(x, 2), y=round(y, 2)) for i, (x, y) in enumerate(pipes, 1)]
        data[key] = dict(rail_len=round(sum(LineString(r).length for r in rails), 1), stations=len(route["stations"]),
                         pick=route["pick"], lamps_total=len(lm), moves=moves, ac=acl, ac_moves=ac_moves, pipes=pipel,
                         page_ceiling=PG_NAME[(key, cp)], page_ac=AC_NAME[key])
        render2(pc, Pc, rails, route, moves, [], [], "%s · 天车轨道 × 天花灯具：要挪的灯和挪到哪里" % key,
                [("天车轨道（中心高 2.85 m）", (214, 96, 0)), ("轨道带 0.7 m，不放灯", (240, 200, 160)), ("接料台", (40, 120, 200)),
                 ("原来的轨道", (110, 110, 110)), ("要挪的灯", (220, 30, 30)), ("挪到的位置", (0, 150, 60))],
                os.path.join(OUT, "%s_天花灯具调整.png" % key))
        render2(pa, Pa, rails, route, [], [(m["no"], m["x"], m["y"]) for m in ac_moves] + [(m["no"] + " 挪到", m["to"][0], m["to"][1]) for m in ac_moves if m["to"]],
                [(p["no"], p["x"], p["y"]) for p in pipel], "%s · 天车轨道 × 空调：要调整的%s管线" % (key, "天花机和" if ac_moves else ""),
                [("天车轨道（中心高 2.85 m）", (214, 96, 0)), ("轨道带 0.7 m", (240, 200, 160)), ("接料台", (40, 120, 200)),
                 ("原来的轨道", (110, 110, 110)), ("空调管和轨道交叉", (150, 40, 200))] + ([("要挪的天花机 / 挪到的位置", (0, 110, 230))] if ac_moves else []),
                os.path.join(OUT, "%s_空调调整.png" % key))
    json.dump(data, open(os.path.join(OUT, "adjust.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, v in data.items():
        print("==", k, "灯", v["lamps_total"], "要挪", len(v["moves"]), "挪不了", sum(1 for m in v["moves"] if not m["to"]),
              "空调最近", v["ac"][0], "管交叉", len(v["pipes"]), "要挪的天花机", [(m["no"], m["x"], m["y"], m["dist"], m["to"]) for m in v["ac_moves"]])
        for m in v["moves"]:
            print("  ", m["no"], m["typ"], (m["x"], m["y"]), m["w"], m["h"], m["room"], "边距", m["edge"], "->", m["to"])
