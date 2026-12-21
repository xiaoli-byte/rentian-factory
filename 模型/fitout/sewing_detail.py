"""变更 05 的 A3 会审附图。按保存后的 CAD 柱内边和洞口位置反算定位。"""

import ezdxf
from ezdxf.enums import TextEntityAlignment as Align
from sewing_cad import corners
from sewing_schedule import CODES, DATE, DEPTH, HEAD, SILL, WIDTH, require

DARK = (26, 47, 54)
MUTED = (68, 88, 95)
TEAL = (0, 101, 102)
TINT = (222, 242, 241)
PALE = (241, 246, 245)
EDGE = (153, 174, 176)
RUST = (148, 65, 29)


def detail_sheet(path, locations, windows):
    require(len(locations) == 3, "定位应有三跨")
    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.styles.add("RT_HEI", font="simhei.ttf")
    for n, w in [("图框", 25), ("窗框", 35), ("尺寸", 15), ("说明", 18), ("填色", 9)]:
        doc.layers.add("GC-" + n, color=7, lineweight=w)
    m = doc.modelspace()

    def text(s, x, y, h=2.6, ink=DARK, align="l"):
        e = m.add_text(str(s), height=h, dxfattribs={"style": "RT_HEI", "layer": "GC-说明", "width": 0.83})
        e.set_placement(
            (x, y), align={"l": Align.MIDDLE_LEFT, "c": Align.MIDDLE_CENTER, "r": Align.MIDDLE_RIGHT}[align]
        )
        e.rgb = ink

    def line(x1, y1, x2, y2, ink=EDGE, lay="尺寸"):
        e = m.add_line((x1, y1), (x2, y2), dxfattribs={"layer": "GC-" + lay})
        e.rgb = ink

    def rect(a, b, c, d, ink=DARK, fill=None, layer="图框"):
        pts = corners(a, b, c, d)
        if fill:
            q = m.add_hatch(dxfattribs={"layer": "GC-填色"})
            q.set_solid_fill(rgb=fill)
            q.paths.add_polyline_path(pts, is_closed=True)
        if ink:
            e = m.add_lwpolyline(pts, close=True, dxfattribs={"layer": "GC-" + layer})
            e.rgb = ink

    def window(x, y, w, h):
        rect(x, y, x + w, y + h, TEAL, TINT, "窗框")
        gap = min(w * 0.014, 1.75)
        rect(x + gap, y + gap, x + w - gap, y + h - gap, TEAL, None, "尺寸")
        for j in (1, 2):
            at = x + w * j / 3
            rect(at - gap * 0.34, y + gap, at + gap * 0.34, y + h - gap, TEAL, TEAL, "尺寸")
        for j in range(3):
            at = x + w * (j + 0.5) / 3
            for shift in (-0.022, 0.022):
                line(
                    at - h * 0.075 + shift * h,
                    y + h * 0.40,
                    at + h * 0.075 + shift * h,
                    y + h * 0.60,
                    (114, 175, 176),
                )

    def tick(x, y, sz=1.0):
        line(x - sz, y - sz, x + sz, y + sz, DARK)

    def dim(a, b, y, mm, height=2.35):
        line(a, y, b, y, MUTED)
        for x in [a, b]:
            line(x, y - 1.8, x, y + 1.8, MUTED)
            tick(x, y, 0.8)
        text(str(round(mm)), (a + b) / 2, y + 3.5, height, DARK, "c")

    def vert(x, y1, y2, value, right=False):
        line(x, y1, x, y2, MUTED)
        for y in [y1, y2]:
            tick(x, y)
            line(x - 2, y, x + 2, y, MUTED)
        text(value, x + (3 if right else -3), (y1 + y2) / 2, 2.7, DARK, "l" if right else "r")

    # A3 横幅。按图纸空间毫米绘制，不改变原套图中其他图纸的单位及比例。
    rect(0, 0, 420, 297, EDGE)
    rect(12, 9, 410, 288, DARK)
    rect(12, 271, 15, 288, None, TEAL)
    text("稔田厂区     26 栋二层车缝隔墙观察窗", 22, 279.5, 5.45)
    text("建筑会审稿     /     变更-05", 400, 279.5, 3.8, TEAL, "r")
    line(12, 271, 410, 271)
    text("01   三跨定位", 23, 263, 3.65, TEAL)
    text("车缝车间向东看     /     图左为北     /     1:75", 73, 263, 2.75, MUTED)
    text("单位 mm    标高 m    竖向从本层楼地面完成面起量", 399, 263, 2.65, MUTED, "r")
    scale = 75
    base = 202
    start = locations[-1][0]

    def X(v):
        return 68 + (v - start) / scale

    end = locations[0][3]
    line(50, base, 361, base, DARK, "图框")
    line(X(start), base + 41, X(end), base + 41, EDGE)
    spans = []
    for ref, (l, a, b, r, _) in zip(CODES, locations):
        gaps = tuple(round(u - v) for v, u in [(l, a), (a, b), (b, r)])
        require(sum(gaps) == round(r - l) and gaps[1] == WIDTH, ref, "尺寸不闭合")
        spans.append(gaps)
        window(X(a), base + SILL / scale, (b - a) / scale, (HEAD - SILL) / scale)
        text(ref, (X(a) + X(b)) / 2, base + 6, 3.4, TEAL, "c")
        for x1, x2 in [(l, a), (a, b), (b, r)]:
            dim(X(x1), X(x2), 248, x2 - x1)
        for cut in (l, a, b, r):
            line(X(cut), base + (HEAD / scale if cut in (a, b) else 41) + 0.7, X(cut), 246)
    pier = locations[0][0] - locations[1][3]
    for a, b in [
        (start - pier, start),
        (locations[2][3], locations[1][0]),
        (locations[1][3], locations[0][0]),
        (end, end + pier),
    ]:
        rect(X(a), base, X(b), base + 43, DARK, (197, 208, 209))
    text("北", 35, 224, 4.2, TEAL, "c")
    text("高周波机位侧", 35, 216, 2.5, MUTED, "c")
    text("南", 376, 224, 4.2, TEAL, "c")
    text("保留 DK3421 洞口", 376, 216, 2.5, MUTED, "c")
    text("尺寸从相邻结构柱的内侧边量至窗洞边。柱子及墙体上部仅作定位示意。", 23, 195, 2.65, MUTED)
    north = windows[-1]
    offset = round(1000 * north["external"][1] - 500 * (north["seg"][1] + north["seg"][3]))
    require(offset >= 0, "北侧窗与东侧外窗相对位置变化")
    text(f"GC-03 中线较东侧外窗中线向南偏 {offset}，避让高周波机位。", 398, 195, 2.65, TEAL, "r")
    line(22, 188, 400, 188)
    text("02   典型固定窗立面", 23, 180, 3.65, TEAL)
    text("三分格     /     1:30", 189, 180, 2.7, MUTED, "r")
    x0, y0 = 45, 67
    x1 = x0 + WIDTH / 30
    yt = y0 + HEAD / 30
    ys = y0 + SILL / 30
    window(x0, ys, x1 - x0, yt - ys)
    line(24, y0, 190, y0, DARK, "图框")
    for x in (x0, x1):
        line(x, yt + 0.4, x, 171)
        line(x, ys, x, y0)
    for y in (ys, yt):
        line(x0, y, 33, y)
        line(x1, y, 176, y)
    vert(36, y0, ys, SILL)
    vert(36, ys, yt, HEAD - SILL)
    vert(174, y0, yt, HEAD, True)
    dim(x0, x1, 168, WIDTH, 2.75)
    for j in range(3):
        dim(x0 + (x1 - x0) * j / 3, x0 + (x1 - x0) * (j + 1) / 3, 158, WIDTH / 3)
    for h, y in [(HEAD, yt), (SILL, ys)]:
        text("H+%.3f" % (h / 1000), 105, y - 6 if h == HEAD else y + 6, 2.8, TEAL, "c")
    text("窗下保留实体墙", 105, (ys + y0) / 2, 3.05, MUTED, "c")
    text("完成面 H±0.000", 25, 62, 2.5, MUTED)
    text("1200 为名义分格，玻璃净尺寸按深化图。", 188, 62, 2.35, MUTED, "r")
    line(199, 54, 199, 181)
    text("03   洞口尺寸及会审事项", 209, 180, 3.65, TEAL)
    cols = [210, 248, 279, 310, 341, 372, 399]
    rect(cols[0], 160, cols[-1], 171, None, PALE)
    lines = [("窗号", "北侧墙段", "洞口宽", "南侧墙段", "柱间净距", "数量")]
    for ref, ss in zip(reversed(CODES), reversed(spans)):
        lines.append((ref, *ss, sum(ss), "1"))
    for i, row in enumerate(lines):
        cy = 165.5 - i * 10.5
        for a, b, s in zip(cols, cols[1:], row):
            text(s, (a + b) / 2, cy, 2.8 if i else 2.6, TEAL if not i or s in CODES else DARK, "c")
        line(cols[0], cy - 5.25, cols[-1], cy - 5.25)
    text("共 3 樘    /    洞口总面积 17.28 ㎡    /    实际透光面积需扣除窗框", 210, 121, 2.75, TEAL)
    for i, (h, rows) in enumerate(
        (
            (
                "定位",
                [
                    f"车缝与裁切／绣花车间共用的 {DEPTH} 厚隔墙，每跨一樘。",
                    "原柱、设备及南端通行洞口保留，复测柱面与完成面后放线。",
                ],
            ),
            (
                "构造",
                [
                    "三分格固定窗，模型按铝合金框、透明玻璃表达。窗框、玻璃、",
                    "加固、过梁、封边和密封做法由设计单位及厂家复核。",
                ],
            ),
            (
                "图纸",
                [
                    "见建施-03、11、17、22。配套图仅更新墙窗底图，机电、消防",
                    "布置和疏散路线未调整。注塑一层沿用原顶明装，不设吊顶。",
                ],
            ),
        )
    ):
        y = 110 - i * 18
        text(h, 210, y, 2.85, TEAL)
        for j, s in enumerate(rows):
            text(s, 229, y - j * 5.6, 2.75)
    rect(22, 39, 400, 53, None, (253, 242, 232))
    text("开洞前核定", 27, 46, 3.2, RUST)
    text(
        "须先核实防火分隔及允许开口条件，确定整窗耐火性能、安全玻璃和结构做法。未经设计单位确认，不得据此开洞、下单或施工。",
        73,
        46,
        2.85,
        RUST,
    )
    line(12, 33, 410, 33, DARK, "图框")
    for x in [138, 270, 346]:
        line(x, 9, x, 33)
    for x, a, b in [
        (22, "项目", "稔田厂区（26 栋、28 栋）装修工程"),
        (146, "修订基准", "2026-12-20 发图包，含变更-04"),
        (277, "日期", DATE),
        (353, "图号", "变更-05"),
    ]:
        text(a, x, 26.6, 2.5, MUTED)
        text(b, x, 16.9, 3.5, DARK)
    doc.set_modelspace_vport(312, (210, 148.5))
    doc.modelspace().dxf.extmin = (0, 0, 0)
    doc.modelspace().dxf.extmax = (420, 297, 0)
    doc.saveas(path)
    require(not ezdxf.readfile(path).audit().errors, "变更附图保存失败")
