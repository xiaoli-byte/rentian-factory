"""卫生间墙内边及过道尺寸。坐标用楼层局部米，数值由两端的图形推导。"""
from dataclasses import dataclass

from ezdxf.enums import TextEntityAlignment as TA


@dataclass(frozen=True)
class Span:
    """along_y 为真时沿局部 Y 量距，在图上水平。at 为取截面的位置。"""
    lo: float
    hi: float
    at: float
    along_y: bool = False

    @property
    def mm(self):
        return round((self.hi - self.lo) * 1000)

    def point(self, val, at):
        return (at, val) if self.along_y else (val, at)


def _bounds(poly):
    xs, ys = zip(*poly)
    return min(xs), min(ys), max(xs), max(ys)


def measurements(key, fd, wc, segments):
    """按墙厚和隔板外边量距。隔间门内开，房间入口门扇的占位另核。"""
    if not wc:
        return {}
    rooms = {r["name"]: r["rects"] for r in wc["rooms"]}
    rects = [q for group in rooms.values() for q in group]
    low, high = min(q[0] for q in rects), max(q[2] for q in rects)
    entry, far = min(q[1] for q in rects), max(q[3] for q in rects)

    def thickness(axis, at):
        # 28 栋首层沿用实测的核心筒边墙，布置模型只提供房间轮廓。
        if not fd["walls"] and key == "28栋1F":
            return fd["shell"]["t"]
        start, stop = (low, high) if axis else (entry, far)
        walls = []
        for w in fd["walls"]:
            if w["kind"] != "隔墙" or not all(abs(p[axis]-at) < .001 for p in w["seg"]):
                continue
            a, b = sorted(p[1-axis] for p in w["seg"])
            if min(stop, b) > max(start, a):
                walls.append(w["t"])
        if not walls:
            raise ValueError(f"{key} 卫生间缺少墙厚，轴向 {axis}，位置 {at}")
        return max(walls)

    left = low + thickness(0, low)/2
    right = high - thickness(0, high)/2
    near = entry + thickness(1, entry)/2
    out = {"墙内总距": Span(left, right, far-.46),
           "进深": Span(near, far, left+.25, True)}
    shapes = [_bounds(p) for p in segments if len(p) >= 2]
    # 只在对面确有围护的截面标墙间净距。开放式厅的分区线不能当墙皮。
    x = left + (1.33 if key == "26栋3F" else .60)
    opp = [y+w["t"]/2 for w in fd["walls"] for (a, y), (u, v) in [w["seg"]]
           if w["kind"] in ("隔墙", "洁净隔墙") and y == v and min(a, u) < x < max(a, u)
           and entry-4 < y < entry-.3]
    if opp and any(r["name"] == "电梯厅" for r in fd["rooms"]):
        out["厅内墙间"] = Span(max(opp), entry-thickness(1, entry)/2, x, True)
    if "女卫" not in rooms:
        # 双排相对厕位。只认门框直线，避免把门扇、盆柜或后墙当成过道边。
        sides = sorted({b for a, b, u, v in shapes if b == v and
                        u-a >= .30 and entry+1 < b < far-1 and u < (low+high)/2+.5})
        middle = (entry+far)/2
        out["双排过道"] = Span(max(b for b in sides if b < middle),
                                min(b for b in sides if b > middle), left+1.6, True)
        # 取门扇下方的截面，从盥洗台前沿量到入口侧实墙。
        wash = max((a, b, u, v) for a, b, u, v in shapes
                   if abs(v-far) < .001 and u-a > 1.5 and .4 < v-b < .8)
        out["台前墙间"] = Span(near, wash[1], wash[0]+.23, True)
        return out

    mid = rooms["女卫"][0][2]
    half = thickness(0, mid)/2
    out.update({"女卫墙间": Span(left, mid-half, far-.46),
                "隔墙": Span(mid-half, mid+half, far-.46),
                "男卫墙间": Span(mid+half, right, far-.46)})

    def front(lo, hi):
        return max(a for a, b, u, v in shapes if a == u and v-b >= .30 and
                   lo < a < hi and b > far-2.25 and a < lo+1.65)

    female = front(left, mid)
    male = front(mid+half, right)
    urinals = [f["box"] for f in wc["fixtures"] if f["kind"] == "小便斗"]
    urinal = max(urinals, key=lambda q: q[1])
    screen = min((a, b, u, v) for a, b, u, v in shapes
                 if a > male and u-a > .32 and abs(u-right) < .01 and .01 < v-b < .03)
    # 从台面自身找最靠近前室入口的外边，不要求台面端点与隔墙分毫不差。
    sinks = [q for q in shapes if mid < q[0] < q[2] <= male and q[2]-q[0] > .8
             and near < q[1] and .3 < q[3]-q[1] < .7]
    if not sinks:
        raise ValueError(f"{key} 未找到前室洗手台轮廓")
    sink = min(sinks, key=lambda q: q[1])
    out.update({"女卫过道": Span(female, mid-half, far-.65),
                "男卫斗前": Span(male, urinal[0], (urinal[1]+urinal[3])/2),
                "男卫屏端": Span(male, screen[0], (screen[1]+screen[3])/2),
                "台前至洞内边": Span(near, sink[1], (sink[0]+sink[2])/2, True)})
    gap = next(d["seg"] for d in fd["doors"] if d["room"] == "女卫门")
    if key == "26栋3F":
        # PM-04 上的 2080 量到折墙内皮，500 量洗手台进深，二者之间还有 100 厚背墙。
        wall, = [w for w in fd["walls"] if w["kind"] == "隔墙" and
                 all(abs(y - sink[3] - w["t"]/2) < .001 for x, y in w["seg"])
                 and min(x for x, y in w["seg"]) < sink[0]+.1]
        out["男卫至台背墙"] = Span(sink[3]+wall["t"], far, male+.65, True)
        out["盥洗台深"] = Span(sink[1], sink[3], male+.65, True)
    out["分隔墙长"] = Span(max(gap[1], gap[3]), far, mid-half, True)
    return out


def open_leaf_spans(spans, leaves):
    """从 CAD 的全开扇线量局部余量。输入为局部米坐标，排除隔间门及工具间门。"""
    out = {}
    for (x, y), (u, v) in leaves:
        if "双排过道" in spans:
            out["门端至台前"] = Span(v, spans["台前墙间"].hi, u, True)
        elif abs(x-u) < .001:
            # 取男卫扇面内侧约 200 mm 处的实隔板，避开隔间门洞。
            out["男卫扇侧"] = Span(spans["男卫屏端"].lo, u, y+.20)
        elif abs(y-v) < .001:
            out["女卫扇端"] = Span(spans["女卫过道"].lo, u, y)
        else:
            raise ValueError("入口门扇未开至 90 度")
    return out


def add_view(sh, key, fd, wc, *, water=False):
    """命名视图只定位局部，保留原始模型空间坐标和总览。"""
    if not wc:
        return
    rects = [q for r in wc["rooms"] for q in r["rects"]]
    mid = (min(q[0] for q in rects) + max(q[2] for q in rects))/2
    center = sh.P(mid+.22, fd["shell"]["D"]-(3.76 if water else 2.59))
    height = 9550 if water else 8100
    name = "WC-" + key.replace("栋", "-")
    views = sh.msp.doc.views
    if not views.has_entry(name):
        views.new(name, dxfattribs={"center": center, "height": height, "width": height*1.7})


DIM_LAYER = "稔田-墙间及过道净距"


def linear(sh, span, offset=None, height=168, label=None, color=94):
    """写原生 DIMENSION。保留精确毫米值，兼容只显示单行文字的 DXF 看图器。"""
    if span.mm <= 0:
        raise ValueError("非正净距 %r" % (span,))
    doc = sh.msp.doc
    if DIM_LAYER not in doc.layers:
        doc.layers.add(DIM_LAYER, color=color, lineweight=18)
    style = "RT_WDIM" if "RT_WDIM" in doc.dimstyles else "RT_DIM"
    at = span.at if offset is None else offset
    base = sh.P(*span.point((span.lo+span.hi)/2, at))
    a, b = (sh.P(*span.point(p, span.at)) for p in (span.lo, span.hi))
    size = min(height*.34, span.mm*.22)
    dim = sh.msp.add_linear_dim(
        base=base, p1=a, p2=b, angle=0 if span.along_y else 90, dimstyle=style,
        location=sh.P(*label) if label is not None else None,
        override=dict(dimrnd=0, dimdec=0, dimtxt=height, dimtsz=size, dimasz=size,
                      dimexe=size, dimexo=size/2, dimgap=height*.21,
                      dimclrt=color, dimclrd=color, dimclre=color),
        dxfattribs=dict(layer=DIM_LAYER))
    dim.render()
    # 改展示块内的文字载体，不改测量端点、尺寸值或 CAD 的可编辑性。
    block = dim.dimension.get_geometry_block()
    for e in list(block.query("MTEXT")):
        if e.dxf.attachment_point == 5 and e.plain_text() == str(span.mm):
            block.add_text(e.plain_text(), height=e.dxf.char_height, rotation=e.get_rotation(),
                           dxfattribs=dict(style=e.dxf.style, color=e.dxf.color,
                                           layer=e.dxf.layer)).set_placement(
                                               e.dxf.insert, align=TA.MIDDLE_CENTER)
            block.delete_entity(e)
    return dim.dimension


def hall_section(room, rect, key):
    """有墙面净距的厅段另标实距，避免同一过道还按功能区边界出数。"""
    return (room["name"] == "电梯厅" and rect == room["rects"][0]
            and key in ("28栋2F", "26栋3F"))


def aisle_position(room, rect, key, default):
    """开放厅的分区宽度用原通道图层，数字避开入口和洁具表。"""
    if room["name"] == "电梯厅" and rect == room["rects"][0]:
        return {"26栋2F": 14.02, "28栋3F": 13.13}.get(key, default)
    return default


def draw(sh, key, fd, wc, segments, *, wall_plan=False):
    """墙间分段、总长放外墙外，过道就在取宽的截面标。总图保留洁具数量。"""
    spans = measurements(key, fd, wc, segments)
    if not spans:
        return 0
    add_view(sh, key, fd, wc)
    outer = fd["shell"]["D"]
    short = key.startswith("26")
    col1, col2 = ((.25, .63) if short else (.55, 1.24))
    count = 0

    def put(name, offset=None, height=168, label=None):
        nonlocal count
        linear(sh, spans[name], offset, height, label)
        count += 1

    def note(text, x, y, h=148):
        sh.text(text, *sh.P(x, y), h, DIM_LAYER)

    if "厅内墙间" in spans:
        put("厅内墙间", height=179)
    if wall_plan:
        # 紧靠电梯井上方的空带。尺寸两端都在墙内皮，不混用原底图的轴线。
        edge = spans["墙内总距"].lo
        depth = spans["进深"]
        if short:
            x = edge-.326
            put("进深", x, 145, (x, (depth.lo+depth.hi)/2))
        else:
            put("进深", edge-.423, 161)
    if "双排过道" in spans:
        put("墙内总距", outer+col1)
        put("双排过道", height=178)
        put("台前墙间", height=151)
        return count

    put("女卫墙间", outer+col1)
    put("男卫墙间", outer+col1)
    split = spans["隔墙"]
    # 短段文字错到尺寸界线外侧，切勿把 100 挤在两支斜线内。
    put("隔墙", outer+col1, 143, (split.hi+.30, outer+col1-.155))
    put("墙内总距", outer+col2, 179)
    aisle = spans["女卫过道"]
    put("女卫过道", height=152, label=(aisle.lo+.418, aisle.at+.108))
    for name in ("男卫斗前", "男卫屏端"):
        section = spans[name]
        label = ((section.lo+.997, section.at+.11)
                 if wall_plan and "男卫至台背墙" in spans else None)
        put(name, height=151, label=label)
    put("台前至洞内边", height=148)
    if wall_plan:
        put("分隔墙长", split.lo-.295, 143)
        if "男卫至台背墙" in spans:
            wall_gap = spans["男卫至台背墙"]
            put("男卫至台背墙", height=139, label=(wall_gap.at-.103, wall_gap.lo+.43))
            put("盥洗台深", height=139)
    note("男卫", spans["男卫斗前"].lo+.217,
         spans["男卫屏端"].at-.308, 141)
    note("女卫", split.lo-.745, spans["女卫过道"].at-1.09, 156)
    return count
