"""装施天花、灯位及电施回路共用的平面协调。坐标和尺寸为楼内米。"""
import math
import json
from functools import lru_cache
from pathlib import Path
from collections import namedtuple

Terminal = namedtuple("Terminal", "kind x y half label")


@lru_cache(None)
def route(key):
    if key not in ("26栋2F", "26栋3F", "28栋2F"):
        return None
    path = Path(__file__).resolve().parents[1] / "网页/campus-src/overhead_routes.json"
    return json.loads(path.read_text(encoding="utf8"))["floors"][key.replace("栋", "-")]


@lru_cache(None)
def loop_allowance(key):
    """26栋三层截图为环线，套用现行四个末端，圆角暂按 1.3 m 占位，不替代厂商轨道图。"""
    from shapely.geometry import box, LineString
    if key != "26栋3F":
        return LineString()
    x, y = zip(*(s["at"] for s in route(key)["stations"]))
    r = 1.30
    return box(min(x)+r, min(y)+r, max(x)-r, max(y)-r).buffer(r).exterior


@lru_cache(None)
def track(key):
    """将支线、取箱段和末端接料台的占位一起留出。"""
    from shapely.geometry import LineString, box
    from shapely.ops import unary_union
    r = route(key)
    return unary_union([loop_allowance(key)] + [LineString(p) for p in r["rails"]] +
                       [box(*s["stub"]) for s in r["stations"]]) if r else LineString()


def terminals(design, key):
    """暖施现行坐标。壁挂机及低位回风不占天花，另作墙面定位。"""
    for u in design["floors"][key]["units"]:
        if u["decided"] or u["clean"]:
            continue
        wall = u["no"].startswith("G")
        yield Terminal("wall" if wall else "ac", u["x"], u["y"], 0 if wall else 0.42, u["no"])
    for fa in design["fas"]:
        if fa["key"] == key:
            for o in fa["outlets"]:
                yield Terminal("fresh", *o["pos"], 0.20, fa["id"])
    for c in design["clean"]:
        if c["key"] == key:
            cd = design["cducts"][c["id"]]
            for p in cd["hepa"]:
                yield Terminal("hepa", *p, 0.30, c["id"])
            for p in cd["ret"]:
                yield Terminal("return", *p, 0, c["id"])
    for e in design["exh"]:
        if e["key"] == key and e.get("pos") and e.get("path"):
            yield Terminal("exhaust", *e["pos"], 0.25, "E%d" % e["no"])


def obstacles(design, key):
    from shapely.geometry import LineString, Polygon, box
    from shapely.ops import unary_union
    import floors_upper as fu
    import make_cad_dxf as cad

    fd = design["fds"][key]
    cols = fu.fl_cols(fu.FLOORS[key]) if key in fu.FLOORS else design["W"]["COLS" + key[:2]]
    parts = [box(*q) for q in cols]
    walls = fd["walls"] or cad.walls_from_rooms(fd)
    parts += [LineString(w["seg"]).buffer(w["t"] / 2, cap_style="square") for w in walls]
    for layer, pts, closed, *_ in fd.get("plines", []):
        if layer in cad.PLAN_WALL_LAYERS and len(pts) > 1:
            parts.append(Polygon(pts).buffer(0) if closed and len(pts) > 2 else LineString(pts).buffer(0.06))
    return unary_union(parts)


def coordinate_fire(regs, key, params):
    """消防平面第一遍避让，使用与暖施相同的送风边界。保护圆检查不含梁和气流影响。"""
    from shapely.geometry import Point, box, MultiPoint
    from shapely.ops import unary_union, nearest_points
    import make_hvac_system as hv

    design = hv.get_design()
    obstacles_ = unary_union([obstacles(design, key)] + [box(*q) for _, q in returns(design, key)])
    rails = track(key)
    air = [(typ, box(x-w, y-w, x+w, y+w)) for typ, x, y, w, _ in terminals(design, key) if w]
    out = unary_union([q for kind, q in air if kind in ("ac", "hepa", "fresh")])
    units = unary_union([q for _, q in air])
    spr_avoid = unary_union([obstacles_.buffer(.16), rails.buffer(.38), units.buffer(.152, join_style=2)])
    det_avoid = unary_union([obstacles_.buffer(.515), rails.buffer(.515), units.buffer(.515),
                             out.buffer(1.52)])
    for r in regs:
        area = r["poly"]
        valid = area.buffer(-.12).difference(spr_avoid)
        if not r["spr"] or valid.is_empty:
            continue
        moved = {}
        for a in r["spr"]:
            old = Point(a)
            if valid.covers(old):
                continue
            pos = nearest_points(old, valid)[1]
            moved[a] = (pos.x, pos.y)
        # 直投影被墙角或轨道节点夹住时，沿侧边搜索另一可用点。
        pitch = params["spr_s_wh" if key == "28栋1F" else "spr_s"]
        for a in list(moved):
            for b in r["spr"]:
                if a == b or math.dist(a, b) > pitch:
                    continue
                pb = moved.get(b, b)
                if math.dist(moved[a], pb) > pitch and b in moved:
                    zone = valid.intersection(Point(pb).buffer(pitch-.005))
                    if not zone.is_empty:
                        pt = nearest_points(Point(a), zone)[1]
                        if pt.distance(Point(a)) < .85:
                            moved[a] = (pt.x, pt.y)
        # 消除让位后新增的超距，按同区原相邻点联动，干管及支管基线不变。
        heads = r["spr"]
        pairs = [(a,b) for i,a in enumerate(heads) for b in heads[i+1:]
                 if math.dist(a,b) <= pitch+.001]
        for _ in range(12):
            changed = False
            for a, b in pairs:
                pa, pb = moved.get(a,a), moved.get(b,b)
                dist = math.dist(pa,pb)
                if 1.8 <= dist <= pitch:
                    continue
                limit = pitch-.005 if dist > pitch else 1.805
                choices = [(pa, pb, a), (pb, pa, b)]
                choices.sort(key=lambda q: math.dist(q[0], q[2]))
                for near, far, orig in choices:
                    candidate = Point(*(v+(u-v)*limit/dist for u,v in zip(near,far)))
                    if valid.covers(candidate):
                        moved[orig] = (candidate.x,candidate.y)
                        changed = True
                        break
            if not changed:
                break
        # 保留原配水支管轴线，下垂管偏移处增画短接管。
        r["spr_taps"] = list(moved.items())
        r["spr"] = [moved.get(pt, pt) for pt in r["spr"]]

    heads = [pt for r in regs for pt in r["spr"]]
    d_forbid = det_avoid.union(MultiPoint(heads).buffer(.32))
    for r in regs:
        if not r["det"]:
            continue
        poly = r["poly"]
        usable = poly.buffer(-.505).difference(d_forbid)
        if usable.is_empty:
            continue
        radius = params["det_r_big" if r["area"] > params["det_s_small"] else "det_r_small"]
        pts = []
        for a in r["det"]:
            pt = nearest_points(Point(a), usable)[1]
            pts.append((pt.x, pt.y))
        # 对位置改变后最远的未覆盖区域补点，不跨分区合并保护面积。
        for _ in range(len(pts) + 4):
            missing = poly.difference(MultiPoint(pts).buffer(radius, quad_segs=48))
            if missing.is_empty or missing.area < .0001:
                break
            region = max(getattr(missing, "geoms", [missing]), key=lambda g: g.area)
            pt = nearest_points(region.representative_point(), usable)[1]
            if pt.distance(MultiPoint(pts)) < .5:
                break
            pts.append((pt.x, pt.y))
        r["det"] = pts


def align_lamps(design, key, lamps):
    """只在原房间内就近试移，保留原编号、功率。水平投影检查不代替安装净高复核。"""
    from shapely.geometry import box
    from shapely.ops import unary_union
    from shapely.prepared import prep
    import elec_points as ep

    fd = design["fds"][key]
    shell = fd["shell"]
    t = shell.get("t", 0.2)
    inner = box(t, t, shell["W"] - t, shell["D"] - t)
    air = [box(x-r, y-r, x+r, y+r) for _, x, y, r, _ in terminals(design, key) if r]
    air.extend(box(*q) for _, q in returns(design, key))
    air.extend(box(x-.15, y-.15, x+.15, y+.15) for x, y in fire_points(key))
    fixed = prep(unary_union([obstacles(design, key).buffer(0.04), track(key).buffer(0.36)] + air))
    clean = [q for c in design["clean"] if c["key"] == key for q in c["rects"]]

    def where(x, y):
        room, walled = ep.room_of(fd, x, y)
        return room if walled else "", any(a <= x <= c and b <= y <= d for a, b, c, d in clean)

    def footprint(l, x, y):
        a, b = l["w"] / 2, l["h"] / 2
        return box(x-a, y-b, x+a, y+b)

    placed = [footprint(l, l["x"], l["y"]) for l in lamps]
    offsets = sorted(((i, j) for i in range(-15, 16) for j in range(-15, 16)
                      if 0 < i*i + j*j <= 225), key=lambda v: (math.hypot(*v), all(v)))
    for i, lamp in enumerate(lamps):
        if not fixed.intersects(placed[i]) and not any(placed[i].distance(g) < .05 for g in placed[:i]):
            continue
        x, y = lamp["x"], lamp["y"]
        room = where(x, y)
        near = [g for j, g in enumerate(placed) if i != j and placed[i].distance(g) < 1.65]
        for dx, dy in offsets:
            a, b = round(x + dx / 10, 4), round(y + dy / 10, 4)
            g = footprint(lamp, a, b)
            if not inner.covers(g) or fixed.intersects(g) or where(a, b) != room:
                continue
            if any(g.distance(q) < 0.1 for q in near):
                continue
            lamp.update(x=a, y=b, shifted=(x, y))
            placed[i] = g
            break
        else:
            lamp["conflict"] = True
    return lamps


@lru_cache(None)
def fire_points(key):
    import make_fire_system as fire
    return [p for r in fire.get_design()["floors"][key]["regs"] for p in r["det"] + r["spr"]]


def returns(design, key):
    """上层回风柱平面占位。柱面朝室内，首层沿用原包柱和墙面百叶。"""
    for c in design["clean"]:
        if c["key"] != key or not c["rooms"]:
            continue
        for i, (x, y) in enumerate(design["cducts"][c["id"]]["ret"], 1):
            yield "R%02d" % i, (x-.20, y-.60, x+.20, y+.60)


def heights(key):
    """图例建议标高。非吊顶区管线与管综表三同步核对。"""
    floor = {
        "26栋1F": "行车及洁净区灯、风口底≥4350。厅灯4000，小间灯及机面3000",
        "26栋2F": "无吊顶。灯底3000，天花机面2800，均避轨",
        "28栋1F": "高架巷道灯底4000、管底≥3900。低架灯及机面3000，避机器人",
    }.get(key, "吊顶灯、风口及机面齐平3000。明装灯底3000，机面2800")
    duct, tray, pipe, sprinkler = {
        "26栋1F": (3460, 3000, 4360, 4260), "26栋2F": (2940, 2600, 3290, 3190),
        "26栋3F": (2870, 2600, 3290, 3190), "28栋1F": (3885, 3450, 4235, 4135),
        "28栋2F": (2695, 2600, 3115, 3015), "28栋3F": (2950, 2600, 3250, 3150)
    }[key]
    return ["建议 H（完成面起 mm） " + floor,
            "普通明装区  风管底%d  桥架底%d  小管顶%d  喷淋干管中心%d" % (duct, tray, pipe, sprinkler)]


def draw_rail(sh, key, layer, dashed):
    r = route(key)
    if not r:
        return
    for path in r["rails"]:
        sh.poly([sh.P(*p) for p in path], layer, closed=False)
    for sta in r["stations"]:
        sh.poly(sh.rect_pts(sta["stub"]), layer)
    loop = loop_allowance(key)
    if not loop.is_empty:
        sh.poly([sh.P(*p) for p in loop.coords], dashed, closed=False)
    area = track(key).buffer(.35, quad_segs=6)
    for g in getattr(area, "geoms", [area]):
        for edge in [g.exterior, *g.interiors]:
            sh.poly([sh.P(*p) for p in edge.coords], dashed, closed=False)


def injection_outlet(x, y):
    """首层避让喷头、探测器，建筑底图与暖施共用楼内坐标。"""
    if abs(x - 15.1) < .01 and abs(y - 2.1) < .01:
        x -= .10
    return x, y + {6.0: .20, 25.0: -.20, 28.8: .30}.get(round(y, 2), 0)
