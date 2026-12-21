"""构件坐标沿用出图程序，单位米。先在楼层平面裁洞，后生成网格。"""

from dataclasses import dataclass
import math

from shapely.geometry import box
from shapely.ops import unary_union


def union(rects):
    return unary_union([box(*r) for r in rects])


def rectangles(shape):
    """正交多边形（包括孔洞）按竖向分片，无重复铺面。"""
    if shape.is_empty:
        return
    if shape.geom_type != "Polygon":
        for p in getattr(shape, "geoms", []):
            yield from rectangles(p)
        return
    xs = sorted({x for ring in [shape.exterior, *shape.interiors] for x, y in ring.coords})
    _, y, _, v = shape.bounds
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-6:
            continue
        parts = shape.intersection(box(a, y - 1, b, v + 1))
        for p in getattr(parts, "geoms", [parts]):
            if p.area > 1e-8:
                if abs(p.area - p.envelope.area) > 1e-7:
                    raise ValueError("仅允许正交面 " + str(p))
                yield p.bounds


class Part:
    """同一可选构件内按材质合批。梁、地坪等不为每个小单元另建对象。"""

    def __init__(self, name, layer, **attributes):
        self.name = name
        self.props = dict(layer=layer, **attributes)
        self.boxes, self.faces, self.cylinders = [], [], []

    def block(self, r, lo, hi, mat):
        a, b, c, d = r
        if min(c - a, d - b, hi - lo) < -1e-6:
            raise ValueError((self.name, r, lo, hi, mat))
        if min(c - a, d - b, hi - lo) > 1e-6:
            self.boxes.append([mat, a, b, lo, c, d, hi])

    def plate(self, shape, lo, hi, mat):
        for r in rectangles(shape):
            self.block(r, lo, hi, mat)

    def cyl(self, axis, a, b, start, end, radius, mat):
        self.cylinders.append([axis, a, b, start, end, radius, mat])

    def quad(self, vertices, mat):
        self.faces.append([mat, vertices])

    def encode(self):
        return vars(self)


@dataclass(frozen=True)
class Run:
    """局部 s 沿墙递增，n 指向北（横墙）或东（纵墙）。"""

    horizontal: bool
    axis: float
    a: float
    b: float
    t: float

    @classmethod
    def segment(cls, seg, t):
        x, y, u, v = seg
        if min(abs(x - u), abs(y - v)) > 1e-5:
            raise ValueError(seg)
        if abs(y - v) < 1e-5:
            return cls(True, y, min(x, u), max(x, u), t)
        return cls(False, x, min(y, v), max(y, v), t)

    @classmethod
    def rect(cls, r, horizontal):
        x, y, u, v = r
        return cls(True, (y + v) / 2, x, u, v - y) if horizontal else cls(False, (x + u) / 2, y, v, u - x)

    def xy(self, s, n):
        return (s, self.axis + n) if self.horizontal else (self.axis + n, s)

    def rect_at(self, a, b, offset=0, thickness=None):
        t = self.t if thickness is None else thickness
        return (*self.xy(a, offset - t / 2), *self.xy(b, offset + t / 2))

    def band(self, part, a, b, lo, hi, mat, offset=0, thickness=None):
        part.block(self.rect_at(a, b, offset, thickness), lo, hi, mat)

    def fill(self, part, lo, hi, mat, cuts=()):
        """门窗及穿墙洞按立面扣除，可处理同一位置的窗台和过梁。"""
        face = box(self.a, lo, self.b, hi).difference(union(cuts))
        for a, z, b, h in rectangles(face):
            self.band(part, a, b, z, h, mat)

    def frame(self, p, a, b, z, h, mat, w, n=0, depth=None, foot=True):
        self.band(p, a, a + w, z, h, mat, n, depth)
        self.band(p, b - w, b, z, h, mat, n, depth)
        self.band(p, a + w, b - w, h - w, h, mat, n, depth)
        if foot:
            self.band(p, a + w, b - w, z, z + w, mat, n, depth)

    def panel(self, p, lo, hi, cuts=(), side=0, demountable=False):
        """夹芯基体、双面烤漆钢板、压缝。板块分格与圆弧半径仅作样板表达。"""
        face = box(self.a, lo, self.b, hi).difference(union(cuts))
        for a, z, b, h in rectangles(face):
            self.band(p, a, b, z, h, "wool", 0, self.t - 0.003)
        for sign in [side] if side else [-1, 1]:

            def skin(a, b, z, h, mat, off=0.0, depth=0.0015):
                self.band(p, a, b, z, h, mat, sign * (self.t / 2 + off), depth)

            for a, z, b, h in rectangles(face):
                skin(a, b, z, h, "modular" if demountable else "jq", -0.00075)
                if z < 0.001 and h > 0.09:
                    skin(a, b, 0, 0.075, "trim", 0.002, 0.004)
                    if not demountable:
                        # 八段圆弧沿墙地交线挤出，在门洞两侧结束。
                        arc = [
                            (
                                0.004 + 0.048 * (1 - math.cos(i * math.pi / 16)),
                                0.048 * (1 - math.sin(i * math.pi / 16)),
                            )
                            for i in range(9)
                        ]
                        for (n1, h1), (n2, h2) in zip(arc, arc[1:]):
                            pts = [
                                (*self.xy(s, sign * (self.t / 2 + n)), height)
                                for s, n, height in ((a, n1, h1), (b, n1, h1), (b, n2, h2), (a, n2, h2))
                            ]
                            p.quad(pts if (self.horizontal == (sign > 0)) else pts[::-1], "cove")
                if abs(h - hi) < 0.0001:
                    skin(a, b, h - 0.029, h, "trim", 0.002, 0.004)
            count = max(1, round((self.b - self.a) / 1.15))
            half = 0.009 if demountable else 0.002
            for j in range(1, count):
                s = self.a + (self.b - self.a) * j / count
                for a, z, b, h in rectangles(
                    face.intersection(box(s - half, lo + 0.075, s + half, hi - 0.03))
                ):
                    skin(a, b, z, h, "al" if demountable else "seam", 0.0006, 0.0012)


def glazing(p, run, sill, head, kind, lining=0, glass="glass"):
    """门窗表的尺寸是洞口尺寸。固定窗无开启五金，洁净窗两侧玻璃与墙面齐平。"""
    a, b = run.a, run.b
    clean = kind == "flush"
    exterior = kind == "exterior"
    glass_wall = kind == "partition"
    frame = "trim" if clean else "anodized" if glass_wall or exterior else "al"
    w = 0.038 if glass_wall else 0.05
    depth = run.t if clean else min(0.074, run.t)
    run.frame(p, a, b, sill, head, frame, w, 0, depth)
    # 洞口内侧收边，砌块侧洞口与彩钢板的开孔重合。
    if lining:
        run.frame(p, a, b, sill, head, "trim", 0.014, (run.t + lining) / 2, lining)
    g = 0.008
    run.frame(p, a + w, b - w, sill + w, head - w, "gasket", g, 0, depth - 0.002)
    margin = w + g
    for off in [-1, 1] if clean else [0]:
        run.band(
            p,
            a + margin,
            b - margin,
            sill + margin,
            head - margin,
            "pane" if clean else glass,
            off * (depth / 2 - 0.003),
            0.006 if clean else 0.01,
        )
    if glass_wall or exterior or kind == "borrowed":
        count = max(1, math.ceil((b - a) / 1.55))
        for j in range(1, count):
            s = a + (b - a) * j / count
            run.band(p, s - 0.018, s + 0.018, sill + w, head - w, frame, 0, depth)
            if kind == "borrowed":
                for edge in (s - 0.022, s + 0.022):
                    run.band(p, edge - 0.004, edge + 0.004, sill + w, head - w, "gasket", 0, depth - 0.002)
        if exterior:
            z = head - (head - sill) * 0.3
            run.band(p, a + w, b - w, z - 0.02, z + 0.02, frame, 0, depth)
            run.band(p, a, b, sill - 0.012, sill + 0.003, "trim", 0, run.t + 0.048)


def leaf(p, r, a, b, height, hinge_hi, toward, material, fire=False, glazed=False):
    """单独保留门轴，开闭时五金与门扇一同旋转，门框及顺序器留在洞口。"""
    pivot = b if hinge_hi else a
    p.props.update(
        pivot=list(r.xy(pivot, toward * 0.022)),
        swing=(-1 if hinge_hi else 1) * (1 if r.horizontal else -1) * toward,
    )
    top = height - 0.05
    if glazed:
        r.frame(p, a, b, 0.012, top, "anodized", 0.064, 0, 0.042)
        r.band(p, a + 0.064, b - 0.064, 0.076, top - 0.064, "glass", 0, 0.01)
    else:
        r.band(p, a, b, 0.012, top, material, 0, 0.044)
    # 执手、底板、合页和防火门闭门器示意。
    lock = a + 0.095 if hinge_hi else b - 0.095
    lever = lock + (0.115 if hinge_hi else -0.115)
    for sign in (-1, 1):
        r.band(p, lock - 0.025, lock + 0.025, 0.89, 1.066, "al", 0.025 * sign, 0.006)
        r.band(p, lock - 0.012, lock + 0.012, 0.981, 1.005, "steel", 0.044 * sign, 0.036)
        r.band(
            p, min(lock, lever) - 0.01, max(lock, lever) + 0.01, 0.982, 1.004, "steel", 0.062 * sign, 0.021
        )
        if fire:
            r.band(p, a + 0.026, b - 0.026, 0.03, 0.21, "steel", 0.023 * sign, 0.002)
    for z in (0.22, 1.55, 1.81):
        x, y = r.xy(pivot, 0.024 * toward)
        p.cyl("z", x, y, z, z + 0.105, 0.011, "steel")
    if fire:
        # 铭牌与封边只示意外观，不代替防火认证。
        for side in (-1, 1):
            center = lock + (0.018 if hinge_hi else -0.018)
            r.band(p, center - 0.060, center + 0.060, top - 0.184, top - 0.138, "steel", side * 0.0235, 0.003)
            for dz in (0.17, 0.16):
                r.band(
                    p,
                    center - 0.046,
                    center + 0.046,
                    top - dz,
                    top - dz + 0.002,
                    "jamb",
                    side * 0.0255,
                    0.001,
                )
        center = pivot + (-0.16 if hinge_hi else 0.16)
        r.band(p, center - 0.108, center + 0.108, top - 0.094, top - 0.034, "closer", toward * 0.046, 0.047)
        r.band(p, center - 0.14, center + 0.14, top - 0.025, top - 0.014, "steel", toward * 0.049, 0.014)


def same_line(r, s, tol=0.002):
    return r.horizontal == s.horizontal and abs(r.axis - s.axis) < tol


def borrowed_light(f):
    """车缝与裁切/绣花之间的借光方案。以南端洞口确定墙线，避开高周波工位。"""
    (door,) = [d for d in f.doors if d["code"] == "DK3421"]
    opening = Run.segment(door["seg"], 0.12)
    hosts = sorted(
        [
            r
            for r, t in f.walls
            if t == "隔墙"
            and same_line(r, opening)
            and r.a > opening.b
            and r.b < f.depth * 0.51
            and abs(r.t - 0.1) < 0.001
        ],
        key=lambda r: r.a,
    )
    if len(hosts) != 3 or opening.horizontal:
        raise ValueError("未匹配车缝侧的三段隔墙，需重新定位开窗")
    limit = min(q[1] for name, q in f.fl["equip"] if "高周波" in name and q[2] < opening.axis)
    result = []
    for i, r in enumerate(hosts):
        # 对向外窗的轴线。北端保留机位前的实墙，窗边向南退 700 mm。
        (east,) = [q for q in f.daylight if q[5] == 1 and r.a < q[1] < r.b]
        half = 1.8
        cy = min(east[1], limit - 0.7 - half)
        a, b = round(cy - half, 3), round(cy + half, 3)
        if min(a - r.a, r.b - b) < 0.6:
            raise ValueError(("拟增窗距柱过近", r, a, b))
        result.append(
            dict(
                ref=f"GC-{i + 1:02}", seg=[r.axis, a, r.axis, b], sill=0.9, top=2.5, depth=r.t, external=east
            )
        )
    return result
