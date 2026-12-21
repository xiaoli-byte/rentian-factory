"""车缝区借光观察窗。图纸、建模和回读共用的编号、尺寸及校核。"""

from math import isclose

CODES = ("GC-01", "GC-02", "GC-03")
SILL, HEAD, WIDTH, DEPTH = 900, 2500, 3600, 100
FRAME = "建施-车缝观察窗"
NOTE = "变更-05"
DATE = "2026-12-21"
FIRE = "待核"
KEY = "26-2F"


def rows():
    return [
        [
            code,
            "固定借光观察窗",
            f"{WIDTH}×{HEAD - SILL}",
            f"窗台H+{SILL / 1000:.3f}，窗顶H+{HEAD / 1000:.3f}",
            FIRE,
            "1",
            "26栋2F×1",
            f"车缝与裁切／绣花隔墙{where}跨，三分格。{NOTE}会审稿，防火、玻璃及洞口构造核定后施工。",
        ]
        for code, where in zip(CODES, ("南", "中", "北"))
    ]


def require(ok, *detail):
    if not ok:
        raise ValueError(detail)


def validate(windows):
    require(tuple(q["ref"] for q in windows) == CODES, "车缝窗缺失或编号顺序有误")
    prev = -1
    for q in windows:
        x, y, u, v = q["seg"]
        require(
            abs(x - u) < 1e-6 and y > prev and abs(x - windows[0]["seg"][0]) < 1e-6,
            q["ref"],
            "位置或墙轴异常",
        )
        measured = [round(t * 1000, 3) for t in (v - y, q["sill"], q["top"], q["depth"])]
        require(measured == [WIDTH, SILL, HEAD, DEPTH], q["ref"], "模型与门窗表尺寸不符", measured)
        prev = v


def bounds(points):
    xx, yy = zip(*[(float(p[0]), float(p[1])) for p in points])
    return min(xx), min(yy), max(xx), max(yy)


def origin_and_columns(msp, frame):
    """按原建筑结构柱确定图框内坐标原点，与发图程序 Sheet.P 一致。"""
    left, bottom, right, top = frame
    cols = []
    for e in msp.query('HATCH[layer=="01-原建筑墙、柱填充"]'):
        for path in e.paths:
            pts = getattr(path, "vertices", None) or [
                point for edge in getattr(path, "edges", []) for point in (edge.start, edge.end)
            ]
            if pts:
                x, y, u, v = bounds(pts)
                if (
                    left < x < u < right
                    and bottom < y < v < top
                    and 300 <= u - x <= 900
                    and 300 <= v - y <= 900
                ):
                    cols.append((x, y, u, v))
    require(len(cols) >= 20, "结构柱数量异常", len(cols))
    return max(b[2] for b in cols), min(b[1] for b in cols), cols


def model_rects(msp, frame, windows):
    validate(windows)
    xr, yb, columns = origin_and_columns(msp, frame)
    result = []
    for q in windows:
        x, a, _, b = q["seg"]
        h = yb + 1000 * x
        low, high = xr - b * 1000, xr - a * 1000
        valid = [c for c in columns if c[1] < h < c[3]]
        north = max((c for c in valid if c[2] < low), key=lambda c: c[2])
        south = min((c for c in valid if c[0] > high), key=lambda c: c[0])
        require(not any(c[2] > low and c[0] < high for c in valid), q["ref"], "洞口碰柱")
        require(low - north[2] >= 599.99 and south[0] - high >= 599.99, q["ref"], "洞口与柱面间距变化")
        result.append((north[2], low, high, south[0], h))
    return result


def sheet_box(msp):
    """以图签定位二层，避免把另一个楼层同轴的隔墙误作宿主。"""
    titles = [e.dxf.insert for e in msp.query("TEXT") if e.dxf.text.startswith("26栋二层")]
    frames = []
    for e in msp.query("LWPOLYLINE"):
        if len(e) != 4 or "图框" not in e.dxf.layer:
            continue
        a, b, c, d = bounds(e.get_points("xy"))
        if (
            abs(c - a - 67200) < 0.1
            and abs(d - b - 47520) < 0.1
            and any(a < x < c and b < y < d for x, y, _ in titles)
        ):
            frames.append((a, b, c, d))
    require(len(frames) == 1, "无法唯一确定 26 栋二层 A3 图框", frames)
    return frames[0]


def verify_plan(msp, windows, labels=True):
    """从保存的 CAD 回读窗框、标注和隔墙断口，精度 0.1 mm。"""
    locations = model_rects(msp, sheet_box(msp), windows)
    drawn = [bounds(e.get_points("xy")) for e in msp.query("LWPOLYLINE") if e.dxf.layer == FRAME and e.closed]
    require(len(drawn) == len(CODES), "新窗框数量不符", len(drawn))
    walls = [bounds(e.get_points("xy")) for e in msp.query('LWPOLYLINE[layer=="稔田-新建隔墙"]')]
    for ref, (left, lo, hi, right, y) in zip(CODES, locations):
        expected = (lo, y - DEPTH / 2, hi, y + DEPTH / 2)
        require(
            any(all(isclose(a, b, abs_tol=0.1) for a, b in zip(box, expected)) for box in drawn),
            ref,
            "窗框和模型位置不符",
        )
        require(
            not any(a < hi - 0.1 and c > lo + 0.1 and b < y < d for a, b, c, d in walls),
            ref,
            "洞口内仍有实墙",
        )
        for a, c in [(left, lo), (hi, right)]:
            require(
                any(abs(x - a) < 0.1 and abs(u - c) < 0.1 and b < y < d for x, b, u, d in walls),
                ref,
                "窗间墙断开",
            )
        if labels:
            tags = [
                t
                for t in msp.query("TEXT")
                if t.dxf.text.startswith(ref) and lo < t.dxf.insert.x < hi and abs(t.dxf.insert.y - y) < 2000
            ]
            require(len(tags) == 1, ref, "缺编号或错位")
    return locations
