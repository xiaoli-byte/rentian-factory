"""从变更 04 的 DXF 更新隔墙、连续尺寸、门窗表及关联底图。单位均为 mm。"""

from io import StringIO
from itertools import pairwise

import ezdxf
from ezdxf.enums import TextEntityAlignment as Align
from sewing_schedule import (
    CODES,
    DATE,
    DEPTH,
    FRAME,
    bounds,
    model_rects,
    require,
    rows,
    sheet_box,
    verify_plan,
)

INK = (0, 104, 106)
HEADER = "变更-05会审"
PAGES = {
    "建施-11": 12,
    "建施-17": 18,
    "装施-09": 33,
    "装施-15": 39,
    "装施-21": 45,
    "装施-27": 51,
    "装施-39": 57,
    "电施-07": 69,
    "电施-13": 75,
    "电施-19": 81,
    "暖施-10": 123,
    "暖施-16": 129,
    "水施-08": 142,
    "消施-10": 160,
    "消施-16": 166,
    "XF-03": 174,
    "XF-09": 180,
    "管综-08": 200,
    "RT-PM-02": 0,
}


def inside(e, fr):
    a, b, c, d = fr
    x, y, _ = e.dxf.insert
    return a < x < c and b < y < d


def label(m, text, x, y, height, centered=False, layer=HEADER):
    e = m.add_text(text, height=height, dxfattribs={"layer": layer, "style": "RT_HEI", "width": 0.8})
    e.set_placement((x, y), align=Align.MIDDLE_CENTER if centered else Align.MIDDLE_LEFT)
    e.rgb = INK
    return e


def corners(a, b, c, d):
    return [(a, b), (c, b), (c, d), (a, d)]


def rectangle(m, a, b, c, d, layer):
    return m.add_lwpolyline(corners(a, b, c, d), close=True, dxfattribs={"layer": layer})


def stage(m, fr):
    """只改本次改动图纸的图签，既有报建底图的待审说明不动。"""
    for e in m.query("TEXT"):
        if not inside(e, fr):
            continue
        if e.dxf.text in ("2026-12-17", "2026-12-19"):
            e.dxf.text = DATE
        elif e.dxf.text == "v2026-12-17":
            e.dxf.text = "v" + DATE
        elif e.dxf.text == "施工图":
            e.dxf.text = "会审稿 05"
            e.dxf.height *= 0.92
            e.rgb = INK
        elif e.dxf.text.startswith("消防报建底图（待设计单位"):
            e.dxf.text = "会审底图 05（待设计单位深化、盖章）"


def add_schedule(m, fr):
    """保留 57 行已发数据和原表注，按原表头自动缩放行距，新增 3 个独立窗号。"""
    texts = [e for e in m.query("TEXT") if inside(e, fr)]
    (heading,) = [t for t in texts if t.dxf.text == "编号"]
    header = sorted(
        [e for e in texts if abs(e.dxf.insert.y - heading.dxf.insert.y) < 0.001], key=lambda e: e.dxf.insert.x
    )
    require(len(header) == 8 and header[-1].dxf.text == "备注", "门窗表列定义已变更")
    columns = [t.dxf.insert.x for t in header]
    entries = [
        e
        for e in texts
        if abs(e.dxf.insert.x - columns[0]) < 0.001 and e.dxf.insert.y <= heading.dxf.insert.y
    ]
    entries.sort(key=lambda e: -e.dxf.insert.y)
    require(len(entries) == 58 and not any(e.dxf.text in CODES for e in entries), "门窗表行数异常")
    rh = entries[0].dxf.insert.y - entries[1].dxf.insert.y
    y0 = heading.dxf.insert.y + rh / 2
    bottom = y0 - rh * len(entries)
    scale = len(entries) / (len(entries) + len(CODES))

    def Y(y):
        return y0 + (y - y0) * scale

    def body(x, y):
        return fr[0] < x < fr[2] and bottom - 0.001 <= y <= y0 + 0.001

    old = []
    for e in list(m):
        if e.dxftype() == "LINE":
            p, q = e.dxf.start, e.dxf.end
            if body(p.x, p.y) and body(q.x, q.y):
                e.dxf.start = (p.x, Y(p.y))
                e.dxf.end = (q.x, Y(q.y))
                if abs(max(p.y, q.y) - y0) < 0.001:
                    old.append(p.x)
        if e.dxftype() == "LWPOLYLINE" and len(e) == 4:
            a, b, c, d = bounds(e.get_points("xy"))
            if body(a, b) and body(c, d):
                e.set_points(corners(a, Y(b), c, Y(d)))
                if abs(d - y0) < 0.001:
                    left, right = a, c
    require(len(old) == 7, "门窗表分栏线异常")
    for t in texts:
        p = t.dxf.insert
        if body(p.x, p.y):
            t.translate(0, Y(p.y) - p.y, 0)
            t.dxf.height *= scale
    h = rh * scale
    for i, row in enumerate(rows()):
        top = Y(bottom) - h * i
        rectangle(m, left, top - h, right, top, "稔田-图框细线")
        for x in old:
            m.add_line((x, top - h), (x, top), dxfattribs={"layer": "稔田-图框细线"})
        for x, text in zip(columns, row):
            label(m, text, x, top - h / 2, h * 0.42)
    require(abs(top - h - bottom) < 0.001, "门窗表底部越界")
    label(m, "变更-05    GC-01 至 GC-03 为逐樘编号，各 1 樘。", fr[0] + 277, fr[1] + 282.5, 2.25)


def heights(m, fr):
    """拆分原 26 栋二、三层共用单元格，保留三层洁净窗标高。"""
    (t,) = [
        e
        for e in m.query("TEXT")
        if inside(e, fr) and e.dxf.text.startswith("洁净隔墙观察窗") and e.dxf.insert.x < fr[0] + 148
    ]
    x, y, _ = t.dxf.insert
    (cell,) = [
        q
        for q in [bounds(e.get_points("xy")) for e in m.query("LWPOLYLINE") if len(e) == 4]
        if q[0] < x < q[2] and q[1] < y < q[3] and 90 < q[2] - q[0] < 100
    ]
    a, b, c, d = cell
    m.add_line(((a + c) / 2, b), ((a + c) / 2, d), dxfattribs={"layer": "稔田-图框细线"})
    t.translate((c - a) / 2, 0, 0)
    label(m, "车缝隔墙固定观察窗", x, y, 2.3)
    label(m, "GC-01 至 GC-03", x, y - 3.45, 2.3)
    label(m, "900 / 2500", x, y - 6.90, 2.3)
    label(m, "详见变更-05", x, y - 10.35, 2.15)


def front(m):
    frames = {}
    for i, n in enumerate((0, 1, 2, 3, 22)):
        fr = (460 * i, 0, 460 * i + 420, 297)
        name = f"建施-{n:02}"
        require(any(e.dxf.text == name and inside(e, fr) for e in m.query("TEXT")), "图号错误", name)
        stage(m, fr)
        frames[n + 1] = (name, fr)
    label(m, "变更-05    26 栋二层车缝隔墙观察窗", 61, 82, 3.5)
    label(m, "修订图纸   建施-01、02、03、11、17、22。三跨定位及窗立面另见卷末变更-05。", 61, 73, 2.8)
    label(m, "配套图纸沿用原图号。图签为会审稿的图纸，须经设计复核后方可用于施工。", 61, 66, 2.6)
    label(m, "补充说明    26 栋二层车缝隔墙观察窗    变更-05", 685, 191, 3.1)
    for i, s in enumerate(
        (
            "本处以建施-03、11、17、22 的 GC 窗标注为准。每跨一樘，共三樘固定窗。",
            "洞口 3600×1600，窗台 H+0.900，窗顶 H+2.500。H 为本层楼地面完成面。",
            "核对隔墙的防火分隔要求及允许开口条件，整窗耐火性能、玻璃、洞口加固",
            "和收口由设计单位核定。核定前不得开洞、下单或施工。",
        )
    ):
        label(m, s, 685, 182 - i * 5.2, 2.5)
    label(m, "建施-11、17    26 栋二层车缝与裁切／绣花车间    变更-05", 1145, 244, 2.9)
    for i, s in enumerate(
        (
            "从南端 DK3421 通行洞口向北依次为 GC-01、GC-02、GC-03。按柱内边定位，",
            "墙厚 100，窗下和窗上保留墙体。北跨避让高周波机位，不改变原柱和通行洞口。",
            "窗位及洞口尺寸见建施-11，设备关系见建施-17。结构及防火条件须先复核。",
        )
    ):
        label(m, s, 1145, 235 - i * 5.2, 2.5)
    add_schedule(m, frames[4][1])
    heights(m, frames[23][1])
    return frames


def wall_chain(m, locations):
    # 既有尺寸按填充边留白。开窗后明确改为原结构柱内边量至洞口，保留贯通总长。
    y = locations[0][4]
    a, c = locations[-1][0], locations[0][3]
    previous = [
        e
        for e in m.query('DIMENSION[layer=="报建-墙体尺寸"]')
        if abs(e.dxf.defpoint2.y - y) < 0.1
        and abs(e.dxf.defpoint3.y - y) < 0.1
        and a - 1 < e.dxf.defpoint2.x < c + 1
        and a - 1 < e.dxf.defpoint3.x < c + 1
    ]
    require(len(previous) == 6, "二层隔墙尺寸链与基准不符", len(previous))
    style = previous[0].dxf.dimstyle
    for e in previous:
        m.delete_entity(e)

    def measure(x1, x2, off):
        m.add_linear_dim(
            base=(x1, y + off), p1=(x1, y), p2=(x2, y), dimstyle=style, dxfattribs={"layer": "报建-墙体尺寸"}
        ).render()

    chain = sorted(x for loc in locations for x in loc[:4])
    for start, end in pairwise(chain):
        measure(start, end, 520)
    measure(a, c, 1120)


def update_plan(m, no, windows, glass_symbol):
    fr = sheet_box(m)
    stage(m, fr)
    locations = model_rects(m, fr, windows)
    primary = no in ("建施-11", "建施-17", "RT-PM-02")
    newwall = no == "建施-11"
    if newwall:
        wall_chain(m, locations)
    for code, (left, lo, hi, right, y) in zip(CODES, locations):
        y0, y1 = y - DEPTH / 2, y + DEPTH / 2
        (edge,) = [
            e
            for e in m.query('LWPOLYLINE[layer=="稔田-新建隔墙"]')
            if all(
                abs(a - b) < 0.1 for a, b in zip(bounds(e.get_points("xy")), (left - 50, y0, right + 50, y1))
            )
        ]
        m.delete_entity(edge)
        for a, c in [(left, lo), (hi, right)]:
            rectangle(m, a, y0, c, y1, "稔田-新建隔墙")
        if newwall:
            (fill,) = [
                e
                for e in m.query('HATCH[layer=="报建-新建墙填充"]')
                if len(e.paths) == 1
                and hasattr(e.paths[0], "vertices")
                and all(
                    abs(a - b) < 0.1
                    for a, b in zip(bounds(e.paths[0].vertices), (left + 150, y0, right - 150, y1))
                )
            ]
            fill.paths.clear()
            for a, c in [(left, lo), (hi, right)]:
                fill.paths.add_polyline_path(corners(a, y0, c, y1), is_closed=True)
        glass_symbol(m, corners(lo, y0, hi, y1))
        rectangle(m, lo, y0, hi, y1, FRAME)
        for delta in (-16, 16):
            m.add_line((lo, y + delta), (hi, y + delta), dxfattribs={"layer": FRAME})
        for j in (1, 2):
            x = lo + (hi - lo) * j / 3
            m.add_line((x, y0), (x, y1), dxfattribs={"layer": FRAME})
        if primary:
            mid = (lo + hi) / 2
            if newwall:
                label(m, code + "   3600×1600", mid, y - 430, 262, True)
                label(m, "窗台 H+0.900   窗顶 H+2.500", mid, y - 860, 205, True)
            else:
                label(m, code + "  3600×1600", mid, y + 326, 193, True)
                label(m, "窗台 H+0.900   窗顶 H+2.500", mid, y - 274, 157, True)
    if newwall:
        label(m, "变更-05   车缝隔墙固定观察窗", fr[0] + 36600, fr[3] - 1940, 430)
        label(
            m,
            "GC-01 至 GC-03 各 1 樘，按柱内边定位。图左为北，洞口构造及防火要求待核。",
            fr[0] + 36600,
            fr[3] - 2650,
            312,
        )
    elif no == "建施-17":
        label(m, "变更-05    车缝隔墙增设 3 樘固定观察窗，定位见建施-11。", fr[0] + 31800, fr[3] - 2140, 340)
    return {PAGES[no]: (no, fr)}


def identify(m):
    # 专业系统图及目录也引用图号，只匹配 1:160 原尺寸平面图的图签。
    ids = {e.dxf.text for e in m.query("TEXT") if e.dxf.height > 100} & set(PAGES)
    require(len(ids) <= 1, "图号识别不唯一", ids)
    return next(iter(ids), None)


def convert_entry(src, filename, target, windows, glass_symbol):
    if not filename.endswith(".dxf"):
        return {}
    doc = ezdxf.read(StringIO(src.decode("utf-8-sig")))
    m = doc.modelspace()
    isfront = "门窗表" in filename
    no = None if isfront else identify(m)
    if not (isfront or no):
        target.write_bytes(src)
        return {}
    for name, color in [(FRAME, 154), (HEADER, 154), ("报建-观察窗底色", 154)]:
        if name not in doc.layers:
            doc.layers.add(name, color=color, lineweight=18)
    doc.layers.get(FRAME).rgb = INK
    jobs = front(m) if isfront else update_plan(m, no, windows, glass_symbol)
    doc.saveas(target)
    saved = ezdxf.readfile(target)
    audit = saved.audit()
    require(not audit.errors, filename, "CAD 审查错误", audit.errors[:1])
    if no:
        verify_plan(saved.modelspace(), windows, no in ("建施-11", "建施-17", "RT-PM-02"))
    return jobs
