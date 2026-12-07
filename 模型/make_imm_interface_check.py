# -*- coding: utf-8 -*-
"""注塑机联网接口逐台核查表（注塑部填写）→ 稔田新办公楼/搬迁采购/
用来判断每台注塑机能不能直接读出模次、周期、运行 / 停机状态等产能数据：走网口（OPC UA / 厂家联网系统）、
串口网关，还是只能从电箱接开模信号。车间设备清单只有品牌和吨位，没有型号、年份和控制器，所以现有机台要现场拍铭牌、
控制器信息页和接口；新买的机台不用现场核查，把接口要求写进采购技术协议，由采购向厂家确认。
2026-11-16 改成按 29 台布局出（原来是需求调查表规划图上的 20 台）：机台清单、机位编号、状态都取自
模型/_wms_layout_data.py（布局数据，和无人仓储系统同一份；源头 模型/layout_26.py 的 fire()）。
  · 「逐台核查」只列状态为「现有」的机台（要搬过来的，现场能拍），另留几行「补充」给清单外的机器；
  · 「新机接口要求」列其余机台（这一批新购 / 预留位置 / 扩产新增），给采购写技术协议、向厂家确认用；
  · 机位编号图按布局数据画（东排 A、中排 B、西排 C，从北往南编号），现有机台标橙色。
输出：注塑机联网接口逐台核查表（注塑部填写）.xlsx，以及两张可直接发微信群的图：注塑机机位编号图.png、注塑机接口识别图.png。
品牌提示的出处：住友 SE-EV-S 标配 OPC-UA（MONOist 2023-10，monoist.itmedia.co.jp/mn/spv/2310/25/news004.html）；
日精 TACT5 标配 OPC UA、Euromap 77/82 可选（ptonline.com/products/injection-molding-new-electric-presses-are-industry-40-ready）；
震雄 2004 年后 Ai / CDC / B&R / CBmold 控制器标配联网（global.chenhsong.com/technology）。
运行：python -X utf8 模型/make_imm_interface_check.py；试跑：设 RT_OUT_DIR=<临时目录>，三个文件都写到那里。
"""
import json
import os
from collections import OrderedDict
from PIL import Image, ImageDraw, ImageFont
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = r"D:\稔田新办公楼"
OUT_DIR = os.environ.get("RT_OUT_DIR") or os.path.join(ROOT, "搬迁采购")
OUT = os.path.join(OUT_DIR, "注塑机联网接口逐台核查表（注塑部填写）.xlsx")
IMG_PLAN = os.path.join(OUT_DIR, "注塑机机位编号图.png")
IMG_PORT = os.path.join(OUT_DIR, "注塑机接口识别图.png")
TTF = r"C:\Windows\Fonts\msyh.ttc"
TTF_B = r"C:\Windows\Fonts\msyhbd.ttc"

_g = {"json": json}
exec(open(os.path.join(ROOT, "模型", "_wms_layout_data.py"), encoding="utf-8").read(), _g)
WMS = _g["WMS"]
CELLS = WMS["cells"]
ROW_NAME = {"上排": "东排", "下排": "中排", "第三排": "西排"}          # 布局数据里的排名 → 车间里的叫法（从东往西）
BRAND_SHOW = {"预留": "未定", "新购": "未定"}                           # 预留 / 扩产机台还没定品牌
ST_SHOW = {"现有": "现有（搬过来）", "新增": "这一批新购", "未来增量": "预留位置（以后增加）", "扩产新增": "扩产新增"}


def pos_text(c):
    """新厂位置：东排第 3 台（从北数）。"""
    same = [x for x in CELLS if x["row"] == c["row"]]
    k = same.index(c) + 1
    return "%s第 %d 台（从北数，共 %d 台）" % (ROW_NAME.get(c["row"], c["row"]), k, len(same))


OLD = [c for c in CELLS if c.get("status") == "现有"]                  # 要现场核查的
ST_ORDER = ["新增", "扩产新增", "未来增量"]                              # 新机按类别分组：先买的在前
NEW = sorted((c for c in CELLS if c.get("status") != "现有"),           # 写进采购要求的
             key=lambda c: (ST_ORDER.index(c["status"]) if c["status"] in ST_ORDER else 9, CELLS.index(c)))
N_SPARE = 3                                                             # 清单外、现场另有的注塑机
BRANDS = list(OrderedDict.fromkeys(c["brand"] for c in OLD))           # 住友、日精、震雄、百赞立式……（按布局顺序）
assert OLD and len(OLD) + len(NEW) == len(CELLS)


def font(size, bold=False):
    return ImageFont.truetype(TTF_B if bold else TTF, size)


# ================================================================ 图 1：机位编号图（按布局数据画）
COL_ST = {"现有": ("#E8590C", "white"), "新增": ("#5B8DD6", "white"), "未来增量": ("#D5D9DE", "#3A3F47"), "扩产新增": ("#3FA7A0", "white")}


def make_plan_image():
    S = 40                                    # 像素 / 米
    X0, X1, Y0, Y1 = 0.0, 27.0, -30.0, 20.0   # 26栋外墙（世界坐标，北 = y 大）
    ML, MR, MT, MB = 190, 190, 175, 210
    W, H = int((X1 - X0) * S) + ML + MR, int((Y1 - Y0) * S) + MT + MB
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    P = lambda x, y: (ML + (x - X0) * S, MT + (Y1 - y) * S)

    def box(r, fill, outline=None, width=1):
        (ax, ay), (bx, by) = P(r[0], r[3]), P(r[2], r[1])
        d.rectangle((ax, ay, bx, by), fill=fill, outline=outline, width=width)
        return (ax + bx) / 2, (ay + by) / 2

    n_old = len(OLD)
    d.text((24, 16), "26栋 1F 注塑机机位编号（共 %d 台）" % len(CELLS), font=font(34, True), fill="#1F2329")
    d.text((24, 64), "橙色 = 现有 %d 台，要到现厂逐台核查；其余 %d 台是新机，不用现场核查（接口要求写进采购技术协议）" % (n_old, len(NEW)),
           font=font(21), fill="#3A3F47")
    d.text((24, 96), "编号从北往南：东排 A01–A%02d、中排 B01–B%02d、西排 C01–C%02d" % tuple(
        sum(1 for c in CELLS if c["row"] == r) for r in ("上排", "下排", "第三排")), font=font(21), fill="#3A3F47")
    box((X0, Y0, X1, Y1), "#F4F5F6", "#2B2F36", 6)
    for z in WMS["ZONES26"]:                                          # 通道、模具周转区、出口净空
        k = z["kind"]
        fill = {"visit": "#E3F1DF", "aisle": "#FBF3C8", "mold": "#E6E0F3", "exit": "#DDF0E4", "corridor": "#E3F1DF"}.get(k, "#EEEEEE")
        cx, cy = box(z["rect"], fill, "#D6453D" if k == "exit" else None, 2 if k == "exit" else 1)
        if k == "corridor":
            d.text((cx, cy), z["name"], font=font(18), fill="#6B7178", anchor="mm")
        if k in ("visit", "aisle"):
            name = z["name"] + ("（兼 AMR）" if k == "visit" else "")
            txt = Image.new("RGBA", (int((z["rect"][3] - z["rect"][1]) * S), 40), (0, 0, 0, 0))
            ImageDraw.Draw(txt).text((txt.width / 2, 20), name, font=font(20), fill="#8A8F96", anchor="mm")
            txt = txt.rotate(90, expand=True)
            im.paste(txt, (int(cx - txt.width / 2), int(cy - txt.height / 2)), txt)
    for r in WMS["ROOMS26"]:                                          # 模仓、修模间、楼梯、电房
        q = r["rects"][0]
        cx, cy = box(q, "#D9DCE0" if r["kind"] == "core" else "#EDEAF5", "#7A7F87", 2)
        d.text((cx, cy), r["name"], font=font(19), fill="#3A3F47", anchor="mm")
    for z in WMS["ZONES26"]:                                          # 模具周转区在修模间里：画在房间上面
        if z["kind"] == "mold":
            cx, cy = box(z["rect"], "#D9CFF0", "#7A7F87", 1)
            txt = Image.new("RGBA", (int((z["rect"][3] - z["rect"][1]) * S), 36), (0, 0, 0, 0))
            ImageDraw.Draw(txt).text((txt.width / 2, 18), z["name"], font=font(17), fill="#5B5F66", anchor="mm")
            txt = txt.rotate(90, expand=True)
            im.paste(txt, (int(cx - txt.width / 2), int(cy - txt.height / 2)), txt)
    YB = WMS["YB"]
    for lx in (9.0, 18.0):                                            # 内柱（布局模型的柱网，示意）
        for ly in YB[2:-2]:
            x, y = lx + WMS["B26"]["ox"], ly + WMS["B26"]["oy"]
            box((x - 0.25, y - 0.25, x + 0.25, y + 0.25), "#2B2F36")
    for c in CELLS:
        x1, x0 = c["wx"], c["wx"] + c["d"] * c["L"]
        r = (min(x0, x1), c["yc"] - c["W"] / 2, max(x0, x1), c["yc"] + c["W"] / 2)
        bg, fg = COL_ST.get(c["status"], ("#BBBBBB", "white"))
        cx, cy = box(r, bg, "#2B2F36", 2)
        lab = "%s %s" % (c["id"], c["ton"])
        fs = 19 if c["L"] > 3 else 15
        d.text((cx, cy), lab, font=font(fs, True), fill=fg, anchor="mm")
    # 门和方位
    ox, oy = WMS["B26"]["ox"], WMS["B26"]["oy"]
    op = [b for b in WMS["buildings"] if b["id"] == "26栋"][0]["open"]
    f_s = font(18)
    for a, b, _h in op.get("W", []):
        y = (a + b) / 2 + oy
        d.line((P(X0, a + oy), P(X0, b + oy)), fill="#D6453D", width=8)
        nm = "西北楼梯口" if a >= 46 else "西北卷帘门" if y > 0 else "西侧装卸口"
        d.text((P(X0, y)[0] - 12, P(X0, y)[1]), nm, font=f_s, fill="#3A3F47", anchor="rm")
    for a, b, _h in op.get("E", []):
        d.line((P(X1, a + oy), P(X1, b + oy)), fill="#D6453D", width=8)
        d.text((P(X1, (a + b) / 2 + oy)[0] + 12, P(X1, (a + b) / 2 + oy)[1]), "东北出口", font=f_s, fill="#3A3F47", anchor="lm")
    for a, b, _h in op.get("N", []):
        d.line((P(a + ox, Y1), P(b + ox, Y1)), fill="#2F6FD0", width=8)
        d.text((P((a + b) / 2 + ox, Y1)[0], P(0, Y1)[1] - 14), "AGV 连廊 → 28栋", font=f_s, fill="#2F6FD0", anchor="mb")
    nx, ny = W - 70, MT + 10                                          # 指北针
    d.polygon([(nx, ny), (nx - 14, ny + 44), (nx, ny + 34), (nx + 14, ny + 44)], fill="#2B2F36")
    d.text((nx, ny + 64), "北", font=font(20, True), fill="#2B2F36", anchor="mm")
    sx, sy = ML, H - MB + 40                                          # 比例尺 10 m
    d.line((sx, sy, sx + 10 * S, sy), fill="#2B2F36", width=4)
    for k in (0, 5, 10):
        d.line((sx + k * S, sy - 8, sx + k * S, sy + 8), fill="#2B2F36", width=3)
        d.text((sx + k * S, sy + 14), "%d m" % k if k == 10 else str(k), font=font(16), fill="#2B2F36", anchor="mt")
    lx_, ly_ = ML, H - MB + 92                                        # 图例
    for st in ("现有", "新增", "未来增量", "扩产新增"):
        n = sum(1 for c in CELLS if c["status"] == st)
        if not n:
            continue
        bg, _ = COL_ST[st]
        d.rectangle((lx_, ly_, lx_ + 34, ly_ + 22), fill=bg, outline="#2B2F36", width=2)
        t = "%s %d 台" % (ST_SHOW[st], n)
        d.text((lx_ + 44, ly_ + 11), t, font=font(19), fill="#2B2F36", anchor="lm")
        lx_ += 44 + int(d.textlength(t, font=font(19))) + 36
    d.text((ML, H - 42), "位置按 11-16 的 29 台布局（结构按消防图，未按装修公司实测尺寸调整）；同品牌同吨位的几台对号时以现厂编号为准。",
           font=font(16), fill="#6B7178")
    im.save(IMG_PLAN)
    return im.size


# ================================================================ 图 2：接口识别图
def make_port_image():
    W, H = 1800, 480
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    ink, metal, gold, dark = "#2B2F36", "#C9CDD3", "#D4A017", "#3A3F47"
    d.text((30, 18), "现场怎么认接口（拍照时把口和旁边的标字一起拍进去）", font=font(30, True), fill=ink)
    cols = 5
    cw = W // cols
    labels = [
        ("网口 RJ45", "和电脑网线口一样\n方口、里面一排金属片\n插着的水晶头带卡扣"),
        ("串口 RS232", "9 针 D 型口（梯形）\n两侧常有固定螺丝\n旁边可能标 COM / RS232"),
        ("串口 RS485", "多是接线端子\n标 A / B 或 485+ / 485−\n也可能是 9 针 D 型口"),
        ("USB 口", "扁长方口\n一般只用来导出数据\n不能实时采集"),
        ("电箱端子排", "一排带编号的螺丝端子\n开模完成、报警信号可能接在这\n只由电工按图纸查找"),
    ]
    cy = 185
    for i, (name, desc) in enumerate(labels):
        cx = cw * i + cw // 2
        if i == 0:      # RJ45 正视
            d.rounded_rectangle((cx - 80, cy - 70, cx + 80, cy + 70), radius=10, fill=metal, outline=ink, width=3)
            d.polygon([(cx - 55, cy - 45), (cx + 55, cy - 45), (cx + 55, cy + 25), (cx + 22, cy + 25), (cx + 22, cy + 48),
                       (cx - 22, cy + 48), (cx - 22, cy + 25), (cx - 55, cy + 25)], fill=dark)
            for k in range(8):
                x0 = cx - 46 + k * 12
                d.rectangle((x0, cy - 45, x0 + 6, cy - 22), fill=gold)
        elif i == 1:    # DB9 公头
            d.rounded_rectangle((cx - 120, cy - 55, cx + 120, cy + 55), radius=8, fill=metal, outline=ink, width=3)
            for sx in (cx - 100, cx + 100):
                d.ellipse((sx - 10, cy - 10, sx + 10, cy + 10), fill="white", outline=ink, width=3)
            d.polygon([(cx - 75, cy - 35), (cx + 75, cy - 35), (cx + 62, cy + 35), (cx - 62, cy + 35)], fill=dark)
            for k in range(5):
                x = cx - 48 + k * 24
                d.ellipse((x - 6, cy - 18, x + 6, cy - 6), fill=gold)
            for k in range(4):
                x = cx - 36 + k * 24
                d.ellipse((x - 6, cy + 8, x + 6, cy + 20), fill=gold)
        elif i == 2:    # 485 端子
            d.rectangle((cx - 110, cy - 50, cx + 110, cy + 50), fill="#3C8D5A", outline=ink, width=3)
            for k, t in enumerate(["A", "B", "GND"]):
                x = cx - 70 + k * 70
                d.ellipse((x - 22, cy - 34, x + 22, cy + 10), fill=metal, outline=ink, width=3)
                d.line((x - 14, cy - 12, x + 14, cy - 12), fill=ink, width=4)
                d.text((x, cy + 30), t, font=font(20, True), fill="white", anchor="mm")
        elif i == 3:    # USB-A
            d.rectangle((cx - 80, cy - 34, cx + 80, cy + 34), fill=metal, outline=ink, width=3)
            d.rectangle((cx - 62, cy - 20, cx + 62, cy + 20), fill=dark)
            d.rectangle((cx - 62, cy - 20, cx + 62, cy - 2), fill="#F2F3F5")
            for k in range(4):
                x0 = cx - 44 + k * 26
                d.rectangle((x0, cy - 2, x0 + 14, cy + 6), fill=gold)
        else:           # 端子排
            d.rectangle((cx - 152, cy - 60, cx + 152, cy + 60), fill="#E9ECEF", outline=ink, width=3)
            for k in range(7):
                x = cx - 136 + k * 40
                d.rectangle((x, cy - 52, x + 32, cy + 52), fill="#9AA0A6", outline=ink, width=2)
                d.ellipse((x + 4, cy - 44, x + 28, cy - 20), fill=metal, outline=ink, width=2)
                d.line((x + 9, cy - 32, x + 23, cy - 32), fill=ink, width=3)
                d.text((x + 16, cy + 24), str(11 + k), font=font(18, True), fill="white", anchor="mm")
        d.text((cx, cy + 115), name, font=font(28, True), fill=ink, anchor="mm")
        d.multiline_text((cx, cy + 205), desc, font=font(21), fill="#555B63", anchor="mm", align="center", spacing=8)
    im.save(IMG_PORT)
    return im.size


os.makedirs(OUT_DIR, exist_ok=True)
plan_size = make_plan_image()
port_size = make_port_image()

# ================================================================ 工作簿
FONT = "微软雅黑"
f_norm = Font(name=FONT, size=10)
f_bold = Font(name=FONT, size=10, bold=True)
f_title = Font(name=FONT, size=14, bold=True)
f_note = Font(name=FONT, size=9, color="666666")
f_eg = Font(name=FONT, size=10, italic=True, color="808080")
f_warn = Font(name=FONT, size=10, bold=True, color="C00000")
fill_head = PatternFill("solid", fgColor="E8EAED")
fill_in = PatternFill("solid", fgColor="FFF2B3")
fill_eg = PatternFill("solid", fgColor="F2F2F2")
fill_sum = PatternFill("solid", fgColor="FDECEE")
fill_back = PatternFill("solid", fgColor="E3ECF7")
thin = Side(style="thin", color="C9CCD1")
thick = Side(style="medium", color="5F6368")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
center = Alignment(horizontal="center", vertical="center", wrap_text=True)
left = Alignment(horizontal="left", vertical="center", wrap_text=True)


def add_list(ws, rng, items):
    dv = DataValidation(type="list", formula1='"%s"' % ",".join(items), allow_blank=True, showDropDown=False)
    dv.error = "请从下拉选项中选择"
    dv.errorTitle = "输入有误"
    ws.add_data_validation(dv)
    dv.add(rng)


def place_image(ws, path, anchor, width_px):
    img = XLImage(path)
    ratio = width_px / img.width
    img.width, img.height = width_px, int(img.height * ratio)
    ws.add_image(img, anchor)
    return img.height


def fit_page(ws, landscape, a3=False):
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A3 if a3 else ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


wb = Workbook()

# ---------------------------------------------------------------- 填写说明
ids = lambda cs: "、".join(c["id"] for c in cs)
old_list = "；".join("%s %s（%s）" % (b, "、".join(OrderedDict.fromkeys(
    "%s%s" % (t, " ×%d" % n if n > 1 else "") for t, n in
    ((t, sum(1 for c in OLD if c["brand"] == b and c["ton"] == t)) for t in OrderedDict.fromkeys(c["ton"] for c in OLD if c["brand"] == b)))),
    ids([c for c in OLD if c["brand"] == b])) for b in BRANDS)
ns = wb.active
ns.title = "填写说明"
notes = [
    ("凯颜集团 · 稔田厂区 · 注塑机联网接口逐台核查表（29 台布局）", f_title),
    ("", f_norm),
    ("为什么要填：想从注塑机直接读出模次、成型周期、运行 / 停机 / 报警时间，用来算产能和稼动率，也要接自动装箱和 RFID 读写器。"
     "能不能读、怎么读，取决于每台机的型号、出厂年份、控制器和接口；车间设备清单里只有品牌和吨位，所以现有机台要到现场逐台拍照、抄写。", f_norm),
    ("这张表管哪些机：新厂 26栋 1F 按 %d 台排（东排 A01–A13、中排 B01–B12、西排 C01–C04，都从北往南编号，见下方机位编号图）。"
     "其中现有 %d 台要从现厂搬过来，在「逐台核查」页现场核查；其余 %d 台是新机（这一批新购、预留位置、扩产新增），"
     "现场没有，不用核查，接口要求写进采购技术协议，在「新机接口要求」页由采购向厂家确认。" % (len(CELLS), len(OLD), len(NEW)), f_norm),
    ("要现场核查的现有 %d 台：%s。" % (len(OLD), old_list), f_bold),
    ("谁来填：注塑部班组长或技术员拍铭牌、屏幕和操作屏背面；电箱内部由持证电工打开和查看。一台机大约 10 分钟，现有 %d 台约 2 小时。" % len(OLD), f_norm),
    ("安全要求：只拍照、只抄写，不拔插任何网线、插头，不改屏幕上的任何参数和设置；打开电箱必须由电工操作或在场。", f_warn),
    ("每台机要拍的照片：", f_bold),
    ("① 机身铭牌：型号、出厂编号、出厂年月、电压和功率。铭牌一般在操作侧机身或电箱门上，拍正、拍清楚，字能看清。", f_norm),
    ("② 控制器信息页：在操作屏上找「系统」「设定」「关于」「版本」「系统信息」一类页面，拍到控制器型号和软件版本。"
     "再翻一下有没有「通讯」「网络」「联网」「OPC UA」「Euromap」「MES」「i-Connect」「iChen」字样的菜单，有就打开拍下来（只看不改）；"
     "网络设置页如果显示 IP 地址，抄到表里。屏幕上找不到信息页，就请电工拍电箱里控制器主机上的标签。", f_norm),
    ("③ 接口：拍操作屏背面 / 侧面和电箱里控制器主机上的接口，对照下面的接口识别图认网口、串口、USB。已经插了线的口也拍，并写下这根线接到哪里（机械手、打印机、电脑……）。", f_norm),
    ("④ 电箱端子排（选拍，电工判断）：电工按电气图纸看能不能取到「开模完成」「报警 / 三色灯」信号，在表里选结果。这是机器不开放数据时的兜底采集方法。", f_norm),
    ("照片命名：新厂机位号-序号-内容，例如 A03-1铭牌.jpg、A03-2控制器.jpg、A03-3接口.jpg、A03-4电箱.jpg。发微信群时先发机位号再发照片也可以。", f_norm),
    ("机位号怎么对：表里已按品牌、吨位预填了新厂机位号；现厂的机台编号填在「现厂机台编号」列。同品牌同吨位有几台的（如住友 180T 三台），"
     "按现厂顺序依次对上即可，现厂编号写清楚就行。现场有清单里没有的注塑机，填在表最后的「补充」行。", f_norm),
    ("怎么填表：只填黄色格子；带下拉的格子从下拉里选；灰色斜体第一行是示例（数据虚构，只示范格式），不计入汇总；蓝色列「采集方式评估」现场不用填，表收回后再填。", f_norm),
    ("品牌提示（只帮助认屏幕上的字，以现场看到的为准）：", f_bold),
    ("· 住友：留意 i-Connect、OPC UA 菜单。2023 年以后的 SE-EV-S 系列标配 OPC UA；更早的机型要看控制器和是否买过通讯选配。", f_norm),
    ("· 日精：控制器叫 TACT（如 TACT5）。TACT5 标配 OPC UA，Euromap 77 可选；更老的控制器要问日精。", f_norm),
    ("· 震雄：控制器常见系列名 Ai、CDC、B&R、CBmold；屏幕上留意 iChen 字样。震雄官网称 2004 年以后生产的机器标配联网。", f_norm),
    ("· 百赞立式机：控制器品牌没有资料，重点把控制器品牌、型号和接口拍清楚。", f_norm),
    ("", f_norm),
    ("填好后连同照片发回，用来：逐台判断采集方式（网口 / 串口网关 / 电箱信号），列出要向原厂或代理确认的事项（通讯授权、协议文档、费用），再做产能采集方案。", f_note),
]
for i, (t, f) in enumerate(notes, 1):
    c = ns.cell(row=i, column=1, value=t)
    c.font = f
    c.alignment = Alignment(wrap_text=True, vertical="top")
ns.column_dimensions["A"].width = 150
for i in range(3, len(notes) + 1):
    t = notes[i - 1][0]
    units = sum(2 if ord(ch) > 0x2E80 else 1 for ch in t)     # 列宽 150 约排 140 个半角字符
    ns.row_dimensions[i].height = 18 if not t else 16 * -(-units // 140) + 4
r_img = len(notes) + 2
ns.cell(row=r_img, column=1, value="接口识别图").font = f_bold
r_img += 1
ph = place_image(ns, IMG_PORT, "A%d" % r_img, 1000)
r_img += int(ph / 20) + 2
ns.cell(row=r_img, column=1, value="机位编号图（橙色 = 现有机台，要现场核查）").font = f_bold
r_img += 1
place_image(ns, IMG_PLAN, "A%d" % r_img, 640)
fit_page(ns, landscape=False)

# ---------------------------------------------------------------- 逐台核查（现有机台）
ws = wb.create_sheet("逐台核查")
ws["A1"] = "现有注塑机联网接口逐台核查（现有 %d 台，按新厂机位编号；新机见「新机接口要求」页）" % len(OLD)
ws["A1"].font = f_title
ws["A2"] = "黄色格子填写，带下拉的从下拉选；第 5 行为示例（虚构）；蓝色「采集方式评估」列现场不用填。照片按「机位号-序号-内容」命名。"
ws["A2"].font = f_note
cols = [
    ("新厂\n机位", 6), ("新厂位置", 21), ("品牌", 9), ("吨位", 6),
    ("现厂\n机台编号", 9), ("机身型号\n（抄铭牌）", 14), ("出厂编号", 12), ("出厂年月\n（如 2018-06）", 10),
    ("控制器品牌 / 型号", 15), ("控制器\n软件版本", 10), ("屏幕上有\n通讯 / 联网菜单", 10),
    ("菜单里看到的字样\n/ 网络页 IP 地址", 18),
    ("网口 RJ45", 10), ("串口\nRS232 / RS485", 10), ("USB 口", 10),
    ("接口在哪里\n（操作屏背面 / 电箱内…）", 16), ("已插线的口\n接的是什么", 14),
    ("机械手品牌\n（没有填「无」）", 11), ("电箱能否取到\n开模完成 / 报警信号\n（电工判断）", 13),
    ("照片①\n铭牌", 7), ("照片②\n控制器\n信息页", 8), ("照片③\n接口", 7), ("照片④\n电箱\n（选拍）", 8),
    ("填写人", 8), ("日期", 11), ("备注", 22), ("采集方式评估\n（回收后填，\n现场不用填）", 18),
]
HR = 4
for c, (h, w) in enumerate(cols, 1):
    x = ws.cell(row=HR, column=c, value=h)
    x.font = f_bold
    x.fill = fill_head if c < len(cols) else fill_back
    x.alignment = center
    x.border = border
    ws.column_dimensions[CL(c)].width = w
ws.row_dimensions[HR].height = 58
NC = len(cols)
EVAL_C = NC
EG = HR + 1
eg = ["示例", "示例", "住友", "180T", "8 号机", "SE180EV-A", "S12345", "2018-06", "住友 NC9300T", "V3.2", "不确定",
      "网络设置页 IP 192.168.1.18", "有·空闲", "有·已占用", "有·空闲", "操作屏背面下方", "串口接机械手", "无", "电工未查",
      "已拍", "已拍", "已拍", "未拍", "张三", "2026-11-18", "示例行，数据虚构，只示范格式", None]
for c, v in enumerate(eg, 1):
    x = ws.cell(row=EG, column=c, value=v)
    x.font = f_eg
    x.fill = fill_eg
    x.border = border
    x.alignment = left if c in (2, 12, 16, 17, 26) else center
ws.row_dimensions[EG].height = 30

R0 = EG + 1
rows = [(c["id"], pos_text(c), c["brand"], c["ton"], c["row"]) for c in OLD] + \
       [("补充%d" % (k + 1), "清单里没有的机器", None, None, "补充") for k in range(N_SPARE)]
LAST = R0 + len(rows) - 1
prev_row = None
for i, (code, pos, brand, ton, grp) in enumerate(rows):
    r = R0 + i
    spare = brand is None
    for c in range(1, NC + 1):
        x = ws.cell(row=r, column=c)
        x.border = Border(left=thin, right=thin, bottom=thin, top=thick if (prev_row is not None and grp != prev_row) else thin)
        x.font = f_norm
        x.alignment = left if c in (2, 12, 16, 17, 26) else center
        if c == EVAL_C:
            x.fill = fill_back
        elif c >= 5 or (spare and c in (3, 4)):
            x.fill = fill_in
    ws.cell(row=r, column=1, value=code).font = f_bold
    ws.cell(row=r, column=2, value=pos)
    ws.cell(row=r, column=3, value=brand)
    ws.cell(row=r, column=4, value=ton)
    ws.row_dimensions[r].height = 30
    prev_row = grp
PORT = ["有·空闲", "有·已占用", "没有", "不确定"]
add_list(ws, "K%d:K%d" % (R0, LAST), ["有", "没有", "不确定"])
add_list(ws, "M%d:O%d" % (R0, LAST), PORT)
add_list(ws, "S%d:S%d" % (R0, LAST), ["能", "不能", "电工未查"])
add_list(ws, "T%d:W%d" % (R0, LAST), ["已拍", "未拍"])
add_list(ws, "C%d:C%d" % (LAST - N_SPARE + 1, LAST), BRANDS + ["其他"])
for c in (8, 25):
    for r in range(R0, LAST + 1):
        ws.cell(row=r, column=c).number_format = "@"
ws.freeze_panes = ws.cell(row=HR + 1, column=5)
ws.print_title_rows = "%d:%d" % (HR, HR)
fit_page(ws, landscape=True, a3=True)
ws.print_options.horizontalCentered = True

# ---------------------------------------------------------------- 新机接口要求（不用现场核查）
nw = wb.create_sheet("新机接口要求")
nw["A1"] = "新机联网接口要求（%d 台：这一批新购 %d、预留位置 %d、扩产新增 %d；不用现场核查）" % (
    len(NEW), sum(1 for c in NEW if c["status"] == "新增"), sum(1 for c in NEW if c["status"] == "未来增量"),
    sum(1 for c in NEW if c["status"] == "扩产新增"))
nw["A1"].font = f_title
REQ_TXT = [
    "建议在每台新机的采购技术协议里写明（采购向厂家确认后，在黄色格子里填结果）：",
    "① 控制器带网口，支持 OPC UA（EUROMAP 77），能读出模次、成型周期、运行 / 停机 / 报警状态；如果要另买通讯授权或选配，报价里单列。",
    "② 机械手接口按 EUROMAP 67（取件机械手随机配或另配都要能接）。",
    "③ 留出「开模完成」「报警」两路干接点信号，接自动装箱、不良剔除和装箱位 RFID 读写器。",
    "④ 交机时提供通讯协议文档、变量地址表和电气图纸。",
]
for i, t in enumerate(REQ_TXT, 2):
    nw.cell(row=i, column=1, value=t).font = f_bold if i == 2 else f_norm
NH = 2 + len(REQ_TXT) + 1
ncols = [("新厂\n机位", 6), ("新厂位置", 21), ("类别", 14), ("品牌", 7), ("吨位", 6),
         ("供应商 / 机型", 18), ("控制器品牌 / 型号", 15), ("OPC UA\n（EUROMAP 77）", 11), ("通讯授权\n要不要另付费", 11),
         ("机械手接口\nEUROMAP 67", 11), ("开模完成 / 报警\n干接点", 11), ("协议文档、\n地址表", 10),
         ("确认人", 8), ("日期", 11), ("备注", 26)]
for c, (h, w) in enumerate(ncols, 1):
    x = nw.cell(row=NH, column=c, value=h)
    x.font = f_bold
    x.fill = fill_head
    x.alignment = center
    x.border = border
    nw.column_dimensions[CL(c)].width = w
nw.row_dimensions[NH].height = 44
N0 = NH + 1
prev = None
for i, c in enumerate(NEW):
    r = N0 + i
    vals = [c["id"], pos_text(c), ST_SHOW.get(c["status"], c["status"]), BRAND_SHOW.get(c["brand"], c["brand"]), c["ton"]]
    for k in range(1, len(ncols) + 1):
        x = nw.cell(row=r, column=k, value=vals[k - 1] if k <= len(vals) else None)
        x.border = Border(left=thin, right=thin, bottom=thin, top=thick if (prev is not None and c["status"] != prev) else thin)
        x.font = f_bold if k == 1 else f_norm
        x.alignment = left if k in (2, 6, 15) else center
        if k >= 6:
            x.fill = fill_in
    if c["status"] == "未来增量":
        nw.cell(row=r, column=15, value="吨位没定，按 180T 留位置；定下来再确认")
    nw.row_dimensions[r].height = 26
    prev = c["status"]
NL = N0 + len(NEW) - 1
YES = ["标配", "选配·已含在报价", "选配·另付费", "不支持", "待厂家回复"]
add_list(nw, "H%d:H%d" % (N0, NL), YES)
add_list(nw, "I%d:I%d" % (N0, NL), ["不用", "要", "待厂家回复"])
add_list(nw, "J%d:L%d" % (N0, NL), ["有", "没有", "待厂家回复"])
for r in range(N0, NL + 1):
    nw.cell(row=r, column=14).number_format = "@"
nw.freeze_panes = nw.cell(row=N0, column=6)
nw.print_title_rows = "%d:%d" % (NH, NH)
fit_page(nw, landscape=True, a3=True)

# ---------------------------------------------------------------- 进度汇总
ss = wb.create_sheet("进度汇总")
ss["A1"] = "进度汇总（自动计算，示例行不计入）"
ss["A1"].font = f_title
ss["A2"] = "现有机台：「必拍照片拍齐」= 照片①②③都选了「已拍」；有网口 / 串口 = 选了「有·空闲」或「有·已占用」；补充行按所选品牌计入。"
ss["A2"].font = f_note
sh = ["品牌", "台数", "必拍照片\n拍齐", "型号已填", "控制器\n已填", "屏幕有通讯 /\n联网菜单", "有网口", "其中\n网口空闲", "有串口", "电箱能取信号"]
sw = [19, 8, 10, 9, 9, 12, 8, 9, 8, 12]
for c, (h, w) in enumerate(zip(sh, sw), 1):
    x = ss.cell(row=HR, column=c, value=h)
    x.font = f_bold
    x.fill = fill_head
    x.alignment = center
    x.border = border
    ss.column_dimensions[CL(c)].width = w
ss.row_dimensions[HR].height = 40
D = "逐台核查!%s$" + str(R0) + ":%s$" + str(LAST)


def rng(col):
    return D % ("$" + col, "$" + col)


def cnt(brand_ref, *conds):
    parts = [rng("C"), brand_ref] if brand_ref else []
    for col, crit in conds:
        parts += [rng(col), crit]
    return "COUNTIFS(%s)" % ",".join(parts)


def brand_formulas(B):
    return [
        "COUNTIF(%s,%s)" % (rng("C"), B),
        cnt(B, ("T", '"已拍"'), ("U", '"已拍"'), ("V", '"已拍"')),
        "COUNTIFS(%s,%s,%s,\"<>\")" % (rng("C"), B, rng("F")),
        "COUNTIFS(%s,%s,%s,\"<>\")" % (rng("C"), B, rng("I")),
        cnt(B, ("K", '"有"')),
        cnt(B, ("M", '"有·空闲"')) + "+" + cnt(B, ("M", '"有·已占用"')),
        cnt(B, ("M", '"有·空闲"')),
        cnt(B, ("N", '"有·空闲"')) + "+" + cnt(B, ("N", '"有·已占用"')),
        cnt(B, ("S", '"能"')),
    ]


for i, b in enumerate(BRANDS):
    r = HR + 1 + i
    ss.cell(row=r, column=1, value=b)
    for c, v in enumerate(brand_formulas("$A%d" % r), 2):
        ss.cell(row=r, column=c, value="=" + v)
RT = HR + 1 + len(BRANDS)
ss.cell(row=RT, column=1, value="合计（含其他品牌）")
ss.cell(row=RT, column=2, value='=COUNTA(%s)' % rng("C"))
other = brand_formulas('"其他"')
for c in range(3, len(sh) + 1):            # 合计 = 各品牌之和 + 「其他」品牌
    col = CL(c)
    ss.cell(row=RT, column=c, value="=SUM(%s%d:%s%d)+%s" % (col, HR + 1, col, RT - 1, other[c - 2]))
ss.cell(row=RT + 1, column=1, value="其中「其他」品牌").font = f_note
ss.cell(row=RT + 1, column=2, value='=COUNTIF(%s,"其他")' % rng("C")).font = f_note
for r in range(HR + 1, RT + 1):
    for c in range(1, len(sh) + 1):
        x = ss.cell(row=r, column=c)
        x.border = border
        x.alignment = center
        x.font = f_bold if (c == 1 or r == RT) else f_norm
        if c > 1:
            x.fill = fill_sum
# 新机确认进度
RN = RT + 3
ss.cell(row=RN, column=1, value="新机（%d 台）确认进度" % len(NEW)).font = f_bold
NR = lambda col: "新机接口要求!$%s$%d:$%s$%d" % (col, N0, col, NL)
new_rows = [
    ("新机台数", "=COUNTA(%s)" % NR("A")),
    ("已填供应商 / 机型", "=COUNTA(%s)" % NR("F")),
    ("OPC UA 标配或已含在报价", '=COUNTIF(%s,"标配")+COUNTIF(%s,"选配·已含在报价")' % (NR("H"), NR("H"))),
    ("OPC UA 要另付费", '=COUNTIF(%s,"选配·另付费")' % NR("H")),
    ("不支持 OPC UA", '=COUNTIF(%s,"不支持")' % NR("H")),
    ("待厂家回复", '=COUNTIF(%s,"待厂家回复")' % NR("H")),
]
for i, (t, f) in enumerate(new_rows, 1):
    a, b = ss.cell(row=RN + i, column=1, value=t), ss.cell(row=RN + i, column=2, value=f)
    for x in (a, b):
        x.border = border
        x.font = f_norm
        x.alignment = center
    b.fill = fill_sum
fit_page(ss, landscape=True)

wb.calculation.fullCalcOnLoad = True
wb.active = 1
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print(OUT)
print(IMG_PLAN, plan_size)
print(IMG_PORT, port_size)
print("现有 %d 台（%s）+ 补充 %d 行；新机 %d 台" % (len(OLD), ids(OLD), N_SPARE, len(NEW)))
