"""装施天花、灯位及电施回路共用的平面协调。坐标和尺寸为楼内米。"""
import math
import json
from functools import lru_cache
from pathlib import Path
from collections import namedtuple

Terminal = namedtuple("Terminal", "kind x y half label")


from height_table import TRACK_HALF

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
    air = design.get("industrial")
    if air and key == air["key"]:
        for code, pos in air["mouths"]:
            yield Terminal("exhaust", *pos, .475, code)
        for group in air["banks"]:
            yield Terminal("exhaust", *group["tap"], .20, group["jf"])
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
    det_avoid = unary_union([obstacles_.buffer(.515), rails.buffer(.515), units.buffer(.515),
                             out.buffer(1.52)])
    d_forbid = det_avoid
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


def lamp_level(sp, lamp, shape):
    """灯面标高。跨边界时注塑行车上空从高控制。"""
    from shapely.geometry import box
    key=sp["key"]
    for z,rects in sp["ceil"].values():
        if any(box(*q).covers(shape.centroid) for q in rects):
            return z
    if key=="26栋1F":
        if lamp["room"]=="注塑防尘区" or any(shape.intersects(box(*q)) for q in sp.get("over",(0,[]))[1]):
            return 4350
        return 4000 if lamp["room"].startswith("公共") else 3000
    if key=="28栋1F" and (lamp["room"].startswith(("公共","成品仓")) or
                         any(shape.intersects(box(*q))for q in sp["racks"])):
        return 4000
    return 3000


def lamp_obstacles(services,key):
    """灯体及接线暂按面上150，另留50。桥架下方及检修侧不布灯。"""
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    from shapely.prepared import prep
    sp=services["space"][key]
    masks={}
    for z in (2800,3000,4000,4350):
        masks[z]=prep(unary_union([
            LineString(i["pts"]).buffer(i["w"]/2+.075,cap_style=3,join_style=2)
            for i in services["items"][key] if i["grp"]=="桥架" or
            (i["under"]<=z+200 and i["top"]>=z-50)]))
    return lambda lamp,shape:masks[lamp_level(sp,lamp,shape)].intersects(shape)


def align_lamps(design, key, lamps, services=None):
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
    fixed = prep(unary_union([obstacles(design, key).buffer(0.04), track(key).buffer(TRACK_HALF+.01)] + air))
    clean = [q for c in design["clean"] if c["key"] == key for q in c["rects"]]

    def where(x, y):
        room, walled = ep.room_of(fd, x, y)
        return room if walled else "", any(a <= x <= c and b <= y <= d for a, b, c, d in clean)

    def footprint(l, x, y):
        a, b = l["w"] / 2, l["h"] / 2
        return box(x-a, y-b, x+a, y+b)

    blocked=lamp_obstacles(services,key) if services else lambda lamp,g:False
    # 底图有符号小于实物。按标称灯体外框及原方向检查。
    for l in lamps:
        w,h=l["w"],l["h"]
        dw,dh=(.6,.6) if l["typ"]=="板灯" else ((1.2,.3) if w>h else (.3,1.2))
        l.update(w=max(dw,w),h=max(dh,h))
    placed = [footprint(l, l["x"], l["y"]) for l in lamps]
    offsets = sorted(((i, j) for i in range(-25, 26) for j in range(-25, 26)
                      if 0 < i*i + j*j <= 625), key=lambda v: (math.hypot(*v), all(v)))
    for i, lamp in enumerate(lamps):
        if not fixed.intersects(placed[i]) and not blocked(lamp,placed[i]) and not any(placed[i].distance(g) < .05 for g in placed[:i]):
            continue
        x, y = lamp["x"], lamp["y"]
        room = where(x, y)
        near = [g for j, g in enumerate(placed) if i != j and placed[i].distance(g) < 2.7]
        for dx, dy in offsets:
            a, b = round(x + dx / 10, 4), round(y + dy / 10, 4)
            g = footprint(lamp, a, b)
            if not inner.covers(g) or fixed.intersects(g) or where(a, b) != room or blocked(lamp,g):
                continue
            if any(g.distance(q) < 0.1 for q in near):
                continue
            lamp.update(x=a, y=b, shifted=(x, y))
            placed[i] = g
            break
        else:
            lamp["conflict"] = True
    if services:
        for lamp,shape in zip(lamps,placed):
            lamp["face_mm"]=lamp_level(services["space"][key],lamp,shape)
    return lamps


@lru_cache(None)
def fire_points(key):
    import make_fire_system as fire
    return [p for r in fire.get_design()["floors"][key]["regs"] for p in r["det"]]


def returns(design, key):
    """上层回风柱平面占位。柱面朝室内，首层不设空调回风柱。"""
    for c in design["clean"]:
        if c["key"] != key or not c["rooms"]:
            continue
        for i, (x, y) in enumerate(design["cducts"][c["id"]]["ret"], 1):
            yield "R%02d" % i, (x-.20, y-.60, x+.20, y+.60)


def heights(key):
    """图例建议标高。非吊顶区管线与管综表三同步核对。"""
    from height_table import CLEAN_KEYS, CLEAN_MM, OFFICE_MM, WC_MM
    floor = {
        "26栋1F": "注塑灯≥4350，排热4790，集气4560，小间灯3000",
        "26栋2F": "车间灯3000，机面2800，避轨。卫浴灯及排风口%d" % WC_MM,
        "28栋1F": "高架灯4000，低架灯及机面3000，卫浴灯及排风口%d" % WC_MM,
        "28栋3F": "吊顶灯、机面及风口%d，卫生间%d，明装灯3000" % (OFFICE_MM, WC_MM),
    }
    if key in CLEAN_KEYS:
        floor[key] = "净区灯及风口%d，卫生间%d，明装灯3000，机面2800" % (CLEAN_MM, WC_MM)
    from service_levels import LEVELS
    duct, tray, pipe = LEVELS[key]
    return ["标高 mm  " + floor[key],
            "一般区基准  风管底%d  桥架底%d  小管顶%d  原喷淋保留复测" % (duct, tray, pipe)]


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
    area = track(key).buffer(TRACK_HALF, quad_segs=6)
    for g in getattr(area, "geoms", [area]):
        for edge in [g.exterior, *g.interiors]:
            sh.poly([sh.P(*p) for p in edge.coords], dashed, closed=False)


def ac_height(key, no):
    """天花机完成面底标高，明装机与吊顶嵌机分区定位。"""
    if key == "26栋1F":
        return 4400 if no in ("N01", "N03", "N05") else 3000
    if key == "28栋1F":
        return 4000 if no in ("N01", "N02") else 3000
    return 2800
