"""上层洁净车间的内隔墙及固定观察窗。平面坐标用 m，选点表用 mm。

在楼层镜像、楼梯替换、门洞切分后分类，保持原墙轴和完成面预留宽度。
彩钢板断面与防火要求分开表达，不能把板芯的燃烧等级当成整墙耐火极限。
"""
from shapely.geometry import LineString, box
from shapely.ops import unary_union

PANEL = "洁净隔墙"
LINED = "原墙洁净覆板"
SILL, HEAD, WIDTH = 1.0, 2.2, 2.0
MIN_PIER_MM = 800
# 自西向东、自南向北量至洞口起边。两层柱距和回风柱不同，不缩放窗宽。
# 长边按所在跨选位，避开柱、R 立柱、门边、老化架及点胶机。
EAST_STARTS = {
    "26栋3F": (13600, 20750, 27100, 32900, 36400),
    "28栋2F": (11350, 19350, 27250, 31800, 34650),
}


def classify(key, fl, rooms):
    if key not in rooms:
        return
    workshop, change = rooms[key]
    shapes = {r["name"]: unary_union([box(*q) for q in r["rects"]])
              for r in fl["rooms"] if r["name"] in (workshop, change)}
    edges = unary_union([shapes[n].boundary for n in (workshop, change)])
    # 核心筒原墙、楼梯防火分隔和井道不得按相邻洁净墙替换。
    core = unary_union([box(*q) for c in fl["cores"] for q in c["rects"]])
    walls = []
    for h, at, a, b, t, kind in fl["walls"]:
        line = LineString([(a, at), (b, at)] if h else [(at, a), (at, b)])
        mid = line.interpolate(.5, normalized=True)
        if (kind == "隔墙" and edges.distance(mid) < .002 and
                edges.intersection(line).length >= line.length - .11 and
                core.distance(mid) > .11):
            # 28 栋原卫生间的西墙在整块拆除范围之外。保留原墙，洁净侧覆板，禁止开窗。
            retained = key == "28栋2F" and not h and abs(at-17.75) < .001 and b < 4
            kind = LINED if retained else PANEL
        walls.append((h, at, a, b, t, kind))
    fl["walls"] = walls
    # 与非洁净区相接的四樘双扇门与本次固定窗配套提资，门位、门宽和原疏散方向不改。
    for door in fl["doors_cad"]:
        if door.get("id") == workshop and door["type"] == "双开":
            door["type"] = "双开（乙级防火门）"

    # 墙轴从最终墙段取得。洞口在端部、相邻门洞或柱上时停止出图。
    columns = unary_union([box(*q) for q in fl["col_rects"]])
    glazings = []
    def group(h, at, starts, where):
        for mm in starts:
            a, b = mm / 1000, (mm + round(WIDTH*1000)) / 1000
            match = [(axis, t) for hor, axis, lo, hi, t, material in walls
                     if material == PANEL and hor == h and abs(axis-at) < .002
                     and lo+.15 <= a and b <= hi-.15]
            if len(match) != 1:
                raise ValueError(f"{key} {where} 窗起边 {mm} 找不到唯一的洁净墙段")
            axis, thickness = match[0]
            seg = [a, axis, b, axis] if h else [axis, a, axis, b]
            if LineString([seg[:2], seg[2:]]).distance(columns) < .15:
                raise ValueError(f"{key} {where} 观察窗压柱")
            for other in glazings:
                x, y, u, v = other["seg"]
                if (h == (y == v) and (y if h else x) == axis and
                        round(1000 * max(a - (u if h else v), (x if h else y) - b)) <= MIN_PIER_MM):
                    raise ValueError(f"{key} 相邻观察窗洞边净距须大于 {MIN_PIER_MM} mm")
            glazings.append(dict(seg=seg, kind="防火观察窗", fire="乙级", sill=SILL,
                                 top=HEAD, where=where, t=thickness,
                                 ref="J%02d" % (len(glazings)+1),
                                 note="洁净彩钢板墙，固定双面齐平，周边密封，整窗耐火按消防核定"))

    rs = {r["name"]: r["rects"] for r in fl["rooms"]}
    main = max(rs[workshop], key=lambda q: (q[2]-q[0])*(q[3]-q[1]))
    group(True, main[3], (7150 if key == "26栋3F" else 7100, 11900, 15400), "电梯厅侧")
    group(False, main[2], EAST_STARTS[key], "包装车间侧")
    if key == "26栋3F":
        group(False, min(q[0] for q in rs["老化房"]), (1550,), "老化房侧")
    else:
        group(False, main[2], (39400,), "包装车间侧")
    group(True, main[1], (950, 6350), "刷胶房侧")
    fl["clean_windows"] = glazings


def panel_parts(fl, h, at, a, b):
    """同一面墙分段给三维建模使用，窗上下实体与中间玻璃分别生成。"""
    pos = a
    for w in sorted(fl["clean_windows"], key=lambda v: v["seg"][0 if h else 1]):
        x, y, u, v = w["seg"]
        lo, hi = (x, u) if h else (y, v)
        if h != (y == v) or (y if h else x) != at or not a <= lo < hi <= b:
            continue
        if pos < lo:
            yield pos, lo, None
        yield lo, hi, w
        pos = hi
    if pos < b:
        yield pos, b, None


def dimension_chain(fl, horizontal, at):
    """沿板墙面量至墙轴、柱面、洞口。拆掉的旧墙线不能在新板上产生假洞口。"""
    panels = [(lo, hi) for h, axis, lo, hi, t, kind in fl["walls"]
              if kind == PANEL and h == horizontal and abs(axis-at) < .002]
    if not panels:
        return None
    i = 0 if horizontal else 1
    j = 1-i
    lo, hi = min(a for a,b in panels), max(b for a,b in panels)
    stations = set()
    # 房间矩形用实际的墙轴或内面闭合；只有两头才取相邻垂直墙轴。
    ends = [v for room in fl["rooms"] for r in room["rects"]
            if r[j]-.1 <= at <= r[j+2]+.1 for v in (r[i], r[i+2])]
    lo, hi = [min([p for p in ends if abs(p-u) < .105], key=lambda x: abs(x-u), default=u)
              for u in (lo,hi)]
    for q in fl["col_rects"]:
        if q[j]-.03 <= at <= q[j+2]+.03 and q[i] < hi+.06 and q[i+2] > lo-.06:
            if abs(q[i+2]-lo) <= .12:
                lo = q[i+2]
            elif abs(q[i]-hi) <= .12:
                hi = q[i]
            else:
                stations.update(v for v in (q[i],q[i+2]) if lo < v < hi)
    for d in fl["doors_cad"]:
        seg = d["seg"]
        if abs(seg[j]-at)<.002 and abs(seg[j+2]-at)<.002:
            stations.update(v for v in (seg[i],seg[i+2]) if lo<v<hi)
    for w in fl["clean_windows"]:
        seg = w["seg"]
        if seg[j] == seg[j+2] and abs(seg[j]-at) < .002:
            stations.update((seg[i],seg[i+2]))
    # 风淋按设备整宽，镜像层墙段间的空隙包含端头重叠，不能算作洞宽。
    for name, q, *_ in fl["entries"]:
        if name == "风淋" and horizontal and abs(q[3]-at)<.10 and lo < q[0]<q[2]<hi:
            stations.update((q[0],q[2]))
    for (_,a),(b,_) in zip(sorted(panels),sorted(panels)[1:]):
        if b-a > .3 and not any(a-.1 < v < b+.1 for v in stations):
            stations.update((a,b))
    return sorted({round(p,3) for p in [lo,hi,*stations]})
