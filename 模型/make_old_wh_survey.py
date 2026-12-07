# -*- coding: utf-8 -*-
"""旧仓库无人化改造 · 现场勘察与数据收集表（当地填写）→ 稔田新办公楼/旧仓改造/
旧仓库在外地，要改成无人智能仓。用什么机器人、现有货架能不能留、能放多少货、怎么分区改，取决于尺寸、净高、
地面、货架、包装和作业量；这张表让当地同事一次量齐、拍齐、导齐，收回后用来做布局、算规模、发厂家报方案。
输出：旧仓库改造_现场勘察与数据收集表（当地填写）.xlsx，以及可直接发微信群的 旧仓勘察_测量示意图.png。
表里没有任何价格。
运行：python 模型/make_old_wh_survey.py
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = r"D:\稔田新办公楼"
OUT_DIR = os.path.join(ROOT, "旧仓改造")
OUT = os.path.join(OUT_DIR, "旧仓库改造_现场勘察与数据收集表（当地填写）.xlsx")
IMG = os.path.join(OUT_DIR, "旧仓勘察_测量示意图.png")
TTF = r"C:\Windows\Fonts\msyh.ttc"
TTF_B = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size, bold=False):
    return ImageFont.truetype(TTF_B if bold else TTF, size)


# ================================================================ 测量示意图
INK, BLUE, RED, GREY = "#2B2F36", "#1F6FEB", "#C0392B", "#BFC4CA"


def head(d, tip, frm, color, size=13):
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    bx, by = tip[0] - ux * size, tip[1] - uy * size
    d.polygon([tip, (bx - uy * size * 0.5, by + ux * size * 0.5), (bx + uy * size * 0.5, by - ux * size * 0.5)], fill=color)


def dim(d, p0, p1, color=BLUE, w=3):
    d.line([p0, p1], fill=color, width=w)
    head(d, p0, p1, color)
    head(d, p1, p0, color)


def tag(d, xy, text, size=22, color=BLUE, anchor="mm"):
    f = font(size, True)
    box = d.textbbox(xy, text, font=f, anchor=anchor)
    d.rounded_rectangle((box[0] - 6, box[1] - 4, box[2] + 6, box[3] + 4), radius=5, fill="white", outline=color, width=2)
    d.text(xy, text, font=f, fill=color, anchor=anchor)


def ground(d, x0, x1, y):
    d.rectangle((x0, y, x1, y + 22), fill=GREY)
    for x in range(x0 + 6, x1, 22):
        d.line((x, y + 22, x + 14, y + 8), fill="#8D939A", width=2)


def make_image():
    W, H = 2100, 820
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    ft, fc = font(32, True), font(23)
    for x in (620, 1500):
        d.line((x, 30, x, H - 30), fill="#E3E5E8", width=3)

    # ---- ① 净高
    ox = 0
    d.text((ox + 30, 22), "① 净高怎么量", font=ft, fill=INK)
    ground(d, ox + 30, ox + 590, 690)
    d.rectangle((ox + 30, 150, ox + 590, 182), fill="#5B6470")
    d.text((ox + 580, 166), "梁 / 桁架", font=font(20, True), fill="white", anchor="rm")
    d.line((ox + 30, 215, ox + 590, 215), fill=RED, width=6)
    d.text((ox + 40, 222), "喷淋管", font=font(18), fill=RED)
    sx = ox + 300
    d.line((sx, 215, sx, 245), fill=RED, width=4)
    d.polygon([(sx - 12, 245), (sx + 12, 245), (sx, 268)], fill=RED)
    lx = ox + 440
    d.line((lx, 182, lx, 290), fill=INK, width=2)
    d.polygon([(lx - 40, 290), (lx + 40, 290), (lx + 55, 318), (lx - 55, 318)], fill="#E0B13A")
    d.text((lx + 62, 304), "灯 / 风管 / 桥架", font=font(18), fill=INK, anchor="lm")
    for x, top, label in ((ox + 120, 182, "① 梁底"), (sx, 268, "② 喷淋头"), (lx, 318, "③ 灯 / 风管")):
        d.rectangle((x - 16, 668, x + 16, 690), fill=INK)
        for y in range(top + 6, 662, 18):
            d.line((x + 9, y, x + 9, min(y + 9, 662)), fill=RED, width=2)
        dim(d, (x - 4, 666), (x - 4, top + 2))
        tag(d, (x - 4, (top + 666) // 2), label)
    d.text((ox + 30, 728), "测距仪放在地上，竖直往上打，①②③ 分别量", font=fc, fill=INK)
    d.text((ox + 30, 764), "本点净高 = 三个数里最小的；不要爬梯子、爬货架", font=fc, fill=RED)

    # ---- ② 货架
    ox = 620
    d.text((ox + 30, 22), "② 货架尺寸怎么量（单位 mm）", font=ft, fill=INK)
    ground(d, ox + 30, ox + 860, 690)
    ups = [ox + 150, ox + 330, ox + 510]
    levels = [590, 470, 350]
    for lv in levels:
        d.rectangle((ups[0], lv, ups[2], lv + 12), fill="#E8590C")
        for a, b in zip(ups[:-1], ups[1:]):
            for k in range(2):
                bx0 = a + 18 + k * 78
                d.rectangle((bx0, lv - 62, bx0 + 66, lv), fill="#C9A26B", outline="#8A6A3C", width=2)
    for u in ups:
        d.rectangle((u - 7, 250, u + 7, 690), fill="#2F6DB5")
    dim(d, (ox + 105, 688), (ox + 105, 252))
    d.multiline_text((ox + 70, 470), "总\n高", font=font(24, True), fill=BLUE, anchor="mm", spacing=4)
    dim(d, (ups[0] - 7, 228), (ups[1] + 7, 228))
    d.text(((ups[0] + ups[1]) // 2, 205), "单组长（立柱外到外）", font=font(22, True), fill=BLUE, anchor="mm")
    xr = ox + 560
    dim(d, (xr, 688), (xr, 592))
    d.text((xr + 14, 640), "最低层离地", font=font(22, True), fill=BLUE, anchor="lm")
    dim(d, (xr, 590), (xr, 472))
    d.text((xr + 14, 530), "层间距", font=font(22, True), fill=BLUE, anchor="lm")
    d.rectangle((ups[2] - 16, 395, ups[2] + 16, 425), fill="white", outline=INK, width=2)
    d.line((ups[2] + 16, 410, xr + 10, 410), fill=INK, width=2)
    d.text((xr + 14, 410), "承重牌（拍特写）", font=font(22, True), fill=INK, anchor="lm")
    s0, s1 = ox + 780, ox + 850
    for u in (s0, s1):
        d.rectangle((u - 6, 250, u + 6, 690), fill="#2F6DB5")
    for y in range(290, 600, 90):
        d.line((s0, y, s1, y + 80), fill="#2F6DB5", width=3)
    dim(d, (s0 - 6, 228), (s1 + 6, 228))
    d.text(((s0 + s1) // 2, 205), "深", font=font(22, True), fill=BLUE, anchor="mm")
    d.text(((s0 + s1) // 2, 270), "侧面", font=font(18, True), fill=INK, anchor="mm")
    d.text((ox + 30, 728), "最低层离地、层间距：量横梁（层板）的上表面到上表面", font=fc, fill=INK)
    d.text((ox + 30, 764), "通道宽：两排货架之间最窄的地方，填在「前面通道宽」", font=fc, fill=INK)

    # ---- ③ 地面平整度
    ox = 1500
    d.text((ox + 30, 22), "③ 地面平整度（选测）", font=ft, fill=INK)
    pts = [(ox + 30 + i * 5, 540 + 16 * math.sin(math.pi * i * 5 / 540)) for i in range(109)]
    d.polygon(pts + [(ox + 570, 600), (ox + 30, 600)], fill=GREY)
    d.line(pts, fill="#6B7178", width=3)
    d.rectangle((ox + 50, 512, ox + 550, 538), fill="#9AA0A6", outline=INK, width=2)
    d.text((ox + 160, 525), "2 m 靠尺", font=font(20, True), fill="white", anchor="mm")
    mid = ox + 300
    d.polygon([(mid - 6, 541), (mid + 80, 541), (mid + 80, 553)], fill="#E8590C")
    d.line((mid + 80, 547, mid + 140, 478), fill="#E8590C", width=2)
    d.text((mid + 146, 470), "塞尺", font=font(20, True), fill="#E8590C", anchor="lm")
    d.line((mid - 30, 548, mid - 70, 450), fill=BLUE, width=2)
    tag(d, (mid - 70, 432), "最大缝隙 = ? mm")
    for i, t in enumerate(["靠尺平放在地上，找靠尺下面最大的缝",
                           "用塞尺或钢直尺量这条缝有多宽",
                           "每条通道量 3–5 处，填最大的那个数",
                           "没有靠尺可以不测，厂家勘察时会测"]):
        d.text((ox + 30, 640 + i * 36), t, font=fc, fill=INK if i < 3 else "#777C83")
    im.save(IMG)
    return im.size


os.makedirs(OUT_DIR, exist_ok=True)
img_size = make_image()

# ================================================================ 工作簿样式
FONT = "微软雅黑"
f_norm = Font(name=FONT, size=10)
f_bold = Font(name=FONT, size=10, bold=True)
f_title = Font(name=FONT, size=14, bold=True)
f_note = Font(name=FONT, size=9, color="666666")
f_eg = Font(name=FONT, size=10, italic=True, color="808080")
f_warn = Font(name=FONT, size=10, bold=True, color="C00000")
f_star = Font(name=FONT, size=10, bold=True, color="C00000")
fill_head = PatternFill("solid", fgColor="E8EAED")
fill_in = PatternFill("solid", fgColor="FFF2B3")
fill_eg = PatternFill("solid", fgColor="F2F2F2")
fill_sum = PatternFill("solid", fgColor="FDECEE")
fill_sec = PatternFill("solid", fgColor="DCE6F0")
fill_calc = PatternFill("solid", fgColor="E3ECF7")
thin = Side(style="thin", color="C9CCD1")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
center = Alignment(horizontal="center", vertical="center", wrap_text=True)
left = Alignment(horizontal="left", vertical="center", wrap_text=True)
EG_NOTE = "示例行，数据虚构，只示范格式"


def units(s):
    return sum(2 if ord(ch) > 0x2E80 else 1 for ch in s)


def fit_row(ws, r, min_h=22):
    # 每行可排的半角字符数 ≈ 列宽；9 号字多排一些，斜体 / 粗体少排一些（按 Excel 导出 PDF 对过）
    lines = 1
    for c in range(1, ws.max_column + 1):
        x = ws.cell(row=r, column=c)
        v = x.value
        if isinstance(v, str) and not v.startswith("="):
            w = ws.column_dimensions[CL(c)].width or 9
            cap = w * (1.2 if (x.font.sz or 10) < 10 else 1.0) * (0.9 if (x.font.i or x.font.b) else 1.0)
            n = sum(max(1, math.ceil(units(part) / max(cap, 2))) for part in v.split("\n"))
            lines = max(lines, n)
    ws.row_dimensions[r].height = max(min_h, 14 * lines + 6)


DV_CACHE = {}


def add_list(ws, ref, items):
    key = (ws.title, tuple(items))
    dv = DV_CACHE.get(key)
    if dv is None:
        dv = DataValidation(type="list", formula1='"%s"' % ",".join(items), allow_blank=True, showDropDown=False)
        dv.error = "请从下拉选项中选择；都不合适就选最接近的，在备注里写明"
        dv.errorTitle = "输入有误"
        ws.add_data_validation(dv)
        DV_CACHE[key] = dv
    dv.add(ref)


def page(ws, landscape=True, a3=False):
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A3 if a3 else ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def ref(sheet, col, r0, r1):
    return "'%s'!$%s$%d:$%s$%d" % (sheet, col, r0, col, r1)


def sheet_head(ws, title, note):
    ws["A1"] = title
    ws["A1"].font = f_title
    ws["A2"] = note
    ws["A2"].font = f_note


wb = Workbook()
HR = 4      # 所有数据页的表头行

# ================================================================ 单项页（基本信息 / 场地 / 作业与人员）
# 条目：(编号, 项目, 格式/例子, 怎么量/为什么要, 必填, 下拉 | "@" 文本 | None)
YN3 = ["允许", "不允许", "还没问"]
DRAW = ["有 CAD 电子版", "有纸质（已拍照）", "在房东 / 物业处", "没有"]
LIST_COLS = [("编号", 7), ("项目", 30), ("填写内容", 30), ("格式 / 例子", 28), ("怎么量 / 为什么要", 42), ("必填", 6), ("备注", 20)]

BASIC = [
    ("仓库概况", [
        ("J01", "仓库名称 / 简称", "例：龙华成品仓", "", True, None),
        ("J02", "详细地址", "写到门牌号", "", True, None),
        ("J03", "当地联系人", "姓名", "", True, None),
        ("J04", "联系电话", "", "", True, "@"),
        ("J05", "填写人", "姓名；多人都写上", "", True, None),
        ("J06", "填写日期", "例：2026-11-05", "", True, "@"),
        ("J07", "建筑类型", "下拉选", "", True, ["单层厂房", "多层厂房", "钢结构仓库", "地下室", "其他"]),
        ("J08", "仓库在几楼", "例：1F；分几层的写「1F、3F」", "不在 1 楼的，「门洞通道」页要填货梯", True, None),
        ("J09", "仓库使用面积", "m²，估计即可", "", True, None),
        ("J10", "存放什么", "下拉选", "混合的在备注写大概比例", True, ["原材料", "半成品", "成品", "包材", "混合"]),
        ("J11", "有没有待验 / 合格 / 不合格 / 退货分区", "下拉选", "决定系统里要不要做锁库、隔离", True, ["有", "没有", "不清楚"]),
        ("J12", "温湿度要求", "下拉选", "", False, ["常温", "阴凉（≤20℃）", "冷藏（2–8℃）", "有湿度要求", "不清楚"]),
    ]),
    ("还能用几年、能停多久", [
        ("J13", "产权", "下拉选", "", True, ["自有", "租赁"]),
        ("J14", "租约到期", "例：2029-06；自有的填「自有」", "", True, "@"),
        ("J15", "计划还要用几年", "年", "货架、机器人能搬走，地面处理和安装的钱搬不走", True, None),
        ("J16", "房东是否允许地面打孔（固定货架）", "下拉选", "", True, YN3),
        ("J17", "房东是否允许在地上贴码、划线", "下拉选", "二维码导航的机器人要在地上贴码", True, YN3),
        ("J18", "房东是否允许改电、拉网线", "下拉选", "", False, YN3),
        ("J19", "改造期间整仓最多能停几天", "天；一天都不能停填 0", "", True, None),
        ("J20", "能不能分区改造", "下拉选", "先腾出一块改，货挪过去，再改下一块", True, ["能", "不能", "不确定"]),
        ("J21", "附近有没有临时堆货的地方", "例：隔壁空仓约 300 m²；没有填「没有」", "", False, None),
        ("J22", "旺季月份", "例：9–12 月", "施工要避开旺季", False, None),
    ]),
    ("图纸资料（有电子版的请一起发回）", [
        ("J23", "建筑平面图", "下拉选", "", True, DRAW),
        ("J24", "结构图（有楼板 / 地坪荷载）", "下拉选", "机器人和货架压在地上，要知道地面能承多重", True, DRAW),
        ("J25", "消防图", "下拉选", "墙上的疏散图不论有没有消防图都要拍（P02）", True, DRAW),
        ("J26", "电气 / 配电图", "下拉选", "", False, DRAW),
        ("J27", "货架布置图、合格证或承重资料", "下拉选", "当初货架厂给的", False, DRAW),
    ]),
]

SITE = [
    ("柱网与尺寸", [
        ("C01", "仓库内净长 × 净宽", "例：60 × 24 m", "测距仪量墙到墙", True, None),
        ("C02", "柱距（长向）", "例：8 m；不等距写「8、8、9、8」", "量柱中心到柱中心；也画进手绘草图（P05）", True, None),
        ("C03", "柱距（短向）", "m", "", True, None),
        ("C04", "柱子截面", "例：500 × 500 mm", "", True, None),
        ("C05", "屋顶 / 楼板形式", "下拉选", "净高逐点量，填在「净高测点」页", True, ["钢结构坡屋面", "钢结构平屋面", "混凝土楼板", "其他"]),
    ]),
    ("地面", [
        ("C06", "地面材质", "下拉选", "", True, ["水泥压光", "金刚砂耐磨地坪", "环氧地坪", "固化剂地坪", "瓷砖", "其他"]),
        ("C07", "裂缝", "下拉选", "机器人对地面很敏感；拍照放卷尺或硬币做参照（P12）", True, ["没有", "少量细缝", "较多或有宽缝"]),
        ("C08", "坑洼、破损", "下拉选", "", True, ["没有", "少量", "较多"]),
        ("C09", "油污、积水", "下拉选", "", True, ["没有", "局部有", "较多"]),
        ("C10", "伸缩缝 / 分格缝", "例：每 6 m 一道；没有填「没有」", "", False, None),
        ("C11", "地漏、排水沟、坡道", "例：东墙边一条排水沟", "", False, None),
        ("C12", "地面平整度（选测）", "2 m 靠尺下的最大缝隙，mm", "方法见「填写说明」图③；没有靠尺可不填", False, None),
        ("C13", "地面 / 楼板设计荷载", "kN/m²，查结构图；查不到填「不清楚」", "", True, None),
        ("C14", "室内外高差", "mm；门口有坡道的写坡道长度", "", False, None),
    ]),
    ("消防", [
        ("C15", "有没有喷淋", "下拉选", "", True, ["有", "没有"]),
        ("C16", "喷淋形式", "下拉选", "货架加高后可能要加货架内喷淋、重新报消防", True, ["只有顶喷", "顶喷 + 货架内喷淋", "没有喷淋", "不清楚"]),
        ("C17", "防火卷帘", "例：2 樘；没有填 0", "位置在「门洞通道」页标出", False, None),
        ("C18", "消防通道、消火栓大概位置", "例：中间一条 4 m 消防通道", "看疏散图照片写个大概", False, None),
        ("C19", "消防验收情况", "下拉选", "", False, ["验收过", "没验收", "有整改通知", "不清楚"]),
    ]),
    ("电和网络", [
        ("C20", "仓库配电箱位置", "例：北墙中间", "拍外观和铭牌（P16）；开箱由电工", True, None),
        ("C21", "配电总开关容量", "A，电工看铭牌", "", False, None),
        ("C22", "电工判断还能加多少负荷", "kW；不清楚填「不清楚」", "机器人充电桩要用电", False, None),
        ("C23", "仓库内 WiFi", "下拉选", "机器人靠无线网调度；每个测点的信号填在「净高测点」页", True, ["全覆盖", "部分覆盖", "没有"]),
        ("C24", "无线路由 / AP 数量和位置", "例：3 个，挂在柱子上", "", False, None),
        ("C25", "仓库到办公室 / 机房有没有网线", "下拉选", "", False, ["有", "没有", "不清楚"]),
    ]),
    ("环境", [
        ("C26", "夏天最高温 / 冬天最低温", "例：36 ℃ / 8 ℃，大概即可", "", False, None),
        ("C27", "返潮情况", "下拉选", "", False, ["不会", "回南天返潮", "常年潮湿"]),
        ("C28", "粉尘", "下拉选", "", False, ["少", "一般", "多"]),
        ("C29", "阳光能不能直射到地面或货架", "下拉选", "强光会干扰机器人的激光和相机（P15）", True, ["不会", "上午会", "下午会", "全天都有"]),
        ("C30", "照明情况", "例：LED 工矿灯，够亮；有暗区写位置", "", False, None),
        ("C31", "叉车充电区 / 电池间", "例：西南角，4 个充电位；没有填「没有」", "", False, None),
    ]),
]

WORK = [
    ("人员和设备", [
        ("Z01", "每天几班、每班几小时", "例：2 班 × 10 小时", "", True, None),
        ("Z02", "每周工作几天", "天", "", True, None),
        ("Z03", "仓库人员总数（含组长、文员）", "人", "改造前的基准，用来算改造后省了多少", True, None),
        ("Z04", "其中：收货、上架", "人", "", False, None),
        ("Z05", "其中：拣货、打包、发货", "人", "", False, None),
        ("Z06", "其中：叉车司机", "人", "", False, None),
        ("Z07", "其中：文员、系统录入", "人", "", False, None),
        ("Z08", "叉车数量和类型", "例：电动前移式 2 台、内燃平衡重 1 台；没有填 0", "拍铭牌（P18）", True, None),
        ("Z09", "地牛、手推车数量", "例：地牛 4、手推车 6", "", False, None),
        ("Z10", "扫码枪 / PDA 数量", "例：PDA 3 台；没有填 0", "", False, None),
        ("Z11", "现在用什么系统管库存", "例：金蝶云星空；用 Excel 就写 Excel", "", True, None),
        ("Z12", "有没有单独的仓储软件（WMS）", "例：没有 / 有，叫××", "", False, None),
        ("Z13", "库位怎么管", "下拉选", "", True, ["系统管到库位", "系统只管数量", "Excel 记库位", "纸卡", "凭经验找"]),
        ("Z14", "物料、箱子有没有条码", "下拉选", "", True, ["都有", "部分有", "没有"]),
        ("Z15", "条码类型", "下拉选", "拍现有标签（P21）", False, ["一维码", "二维码", "一维码和二维码都有", "RFID", "没有"]),
        ("Z16", "多久盘点一次、最近一次差异率", "例：每月一次，差异约 0.5%", "改造前的基准", False, None),
        ("Z17", "每月错发、漏发大约几次", "次 / 月", "改造前的基准", False, None),
    ]),
    ("作业量（估计值；系统能导出明细的，以「数据导出」为准）", [
        ("Z18", "平均每天入库多少", "例：300 箱、20 托", "", True, None),
        ("Z19", "平均每天出库多少", "例：450 箱、15 托", "", True, None),
        ("Z20", "平均每天出库多少单、多少行", "例：60 单、380 行（一行 = 一种物料）", "", True, None),
        ("Z21", "最忙的一天大约多少", "例：出库 900 箱", "机器人台数按最忙的时候算", True, None),
        ("Z22", "一天里最忙的时段", "例：14:00–17:00", "", False, None),
        ("Z23", "现在库存大约多少", "例：6,000 箱 + 200 托", "", True, None),
        ("Z24", "在库物料种类（SKU 数）", "种", "", True, None),
        ("Z25", "拣货方式", "下拉选", "决定用料箱机器人还是托盘方案、要不要拣选工作站", True,
         ["整箱进整箱出", "少量拆零", "大部分拆零（从箱里拿几件）"]),
        ("Z26", "和生产线怎么衔接", "下拉选", "", False, ["产线送货进仓", "仓库送料到产线", "两种都有", "不涉及"]),
        ("Z27", "未来 3 年业务量预计", "例：增长 30% / 持平", "决定要不要预留扩展", False, None),
    ]),
]


def build_list_sheet(name, title, note, sections):
    ws = wb.create_sheet(name)
    sheet_head(ws, title, note)
    for c, (h, w) in enumerate(LIST_COLS, 1):
        x = ws.cell(row=HR, column=c, value=h)
        x.font, x.fill, x.alignment, x.border = f_bold, fill_head, center, border
        ws.column_dimensions[CL(c)].width = w
    ws.row_dimensions[HR].height = 28
    r = HR + 1
    for sec, items in sections:
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(LIST_COLS))
        x = ws.cell(row=r, column=1, value=sec)
        x.font, x.fill, x.alignment = f_bold, fill_sec, left
        ws.row_dimensions[r].height = 22
        r += 1
        for code, item, fmt, how, req, opt in items:
            vals = [code, item, None, fmt, how, "★" if req else None, None]
            for c, v in enumerate(vals, 1):
                x = ws.cell(row=r, column=c, value=v)
                x.border, x.font = border, f_norm
                x.alignment = center if c in (1, 6) else left
                if c in (3, 7):
                    x.fill = fill_in
            ws.cell(row=r, column=1).font = f_bold
            ws.cell(row=r, column=6).font = f_star
            ws.cell(row=r, column=4).font = f_note
            ws.cell(row=r, column=5).font = f_note
            if opt == "@":
                ws.cell(row=r, column=3).number_format = "@"
            elif opt:
                add_list(ws, "C%d" % r, opt)
            fit_row(ws, r)
            r += 1
    ws.freeze_panes = "C%d" % (HR + 1)
    ws.print_title_rows = "%d:%d" % (HR, HR)
    page(ws, landscape=False)
    return ws, HR + 1, r - 1


# ================================================================ 逐项页
# 列：(键, 表头, 宽, 类型)  类型 id=编号  in=填写  fix=预填  calc=公式
def build_table_sheet(name, title, note, cols, rows, example, drops, nums=None, calc=None, freeze_col=3):
    ws = wb.create_sheet(name)
    sheet_head(ws, title, note)
    cm = {k: CL(i) for i, (k, _, _, _) in enumerate(cols, 1)}
    kinds = {k: t for k, _, _, t in cols}
    for c, (k, h, w, t) in enumerate(cols, 1):
        x = ws.cell(row=HR, column=c, value=h)
        x.font, x.alignment, x.border = f_bold, center, border
        x.fill = fill_calc if t == "calc" else fill_head
        ws.column_dimensions[CL(c)].width = w
    fit_row(ws, HR, 46)
    # 说明行限制在表格宽度内换行，否则溢出的长文字会把打印页撑宽、表格被缩得很小
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(cols))
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[2].height = 13 * math.ceil(units(note) / (sum(w for _, _, w, _ in cols) * 1.2)) + 4
    nums = nums or {}
    calc = calc or {}

    def put_row(r, rec, eg=False):
        for c, (k, _, _, t) in enumerate(cols, 1):
            x = ws.cell(row=r, column=c)
            x.border = border
            x.font = f_eg if eg else f_norm
            x.alignment = center if ws.column_dimensions[CL(c)].width < 13 else left
            if t == "calc":
                x.value = calc[k](r, cm)
                x.fill = fill_eg if eg else fill_calc
            else:
                x.value = rec.get(k)
                if eg:
                    x.fill = fill_eg
                elif t == "in":
                    x.fill = fill_in
            if k in nums:
                x.number_format = nums[k]
        if not eg:
            ws.cell(row=r, column=1).font = f_bold
        fit_row(ws, r, 26)

    put_row(HR + 1, example, eg=True)
    r = HR + 2
    where = {}
    for rec in rows:
        if "§" in rec:
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(cols))
            x = ws.cell(row=r, column=1, value=rec["§"])
            x.font, x.fill, x.alignment = f_bold, fill_sec, left
            ws.row_dimensions[r].height = 22
        else:
            put_row(r, rec)
            where[rec["id"]] = r
        r += 1
    first, last = HR + 2, r - 1
    for k, opts in drops.items():
        for rr in where.values():
            add_list(ws, "%s%d" % (cm[k], rr), opts)
    ws.freeze_panes = ws.cell(row=HR + 1, column=freeze_col)
    ws.print_title_rows = "%d:%d" % (HR, HR)
    page(ws, a3=len(cols) > 12)
    if len(rows) <= 22:
        ws.page_setup.fitToHeight = 1
    return ws, cm, first, last, where


SHOT = ["已拍", "未拍"]

# ---------------------------------------------------------------- 净高测点
H_COLS = [
    ("id", "测点", 6, "id"), ("pos", "位置\n（第几跨 / 靠哪根柱 / 靠哪面墙）", 28, "in"),
    ("beam", "① 梁底 /\n桁架下弦\n(m)", 10, "in"), ("spr", "② 喷淋头\n最低点\n(m)", 10, "in"),
    ("lamp", "③ 灯、风管、\n桥架最低点\n(m)", 11, "in"), ("min", "本点净高 (m)\n自动取①②③\n最小值", 12, "calc"),
    ("wifi", "手机 WiFi\n信号", 10, "in"), ("shot", "照片\n（读数同框）", 11, "in"),
    ("who", "测量人", 9, "in"), ("note", "备注", 26, "in"),
]
H_EG = {"id": "示例", "pos": "北起第 2 跨，3 号柱旁", "beam": 6.2, "spr": 5.85, "lamp": 5.4, "wifi": "2–3 格",
        "shot": "已拍", "who": "张三", "note": EG_NOTE}


def h_min(r, cm):
    rng = "%s%d:%s%d" % (cm["beam"], r, cm["lamp"], r)
    return '=IF(COUNT(%s)=0,"",MIN(%s))' % (rng, rng)


ws_h, HC, H0, H1, _ = build_table_sheet(
    "净高测点", "净高测点（每跨至少 1 个点，四个角和中间都要有）",
    "测距仪放在地上竖直往上打，量到①②③三个位置（没有喷淋或灯的格子留空）；本点净高自动取最小值。不要爬梯子、爬货架。"
    "量法见「填写说明」图①。照片文件名用测点号，如 H03-净高.jpg。",
    H_COLS, [{"id": "H%02d" % i} for i in range(1, 16)], H_EG,
    {"wifi": ["满格", "2–3 格", "1 格", "没信号"], "shot": SHOT},
    nums={"beam": "0.00", "spr": "0.00", "lamp": "0.00", "min": "0.00"}, calc={"min": h_min})

# ---------------------------------------------------------------- 门洞通道
D_COLS = [
    ("id", "编号", 6, "id"), ("pos", "位置", 20, "in"),
    ("use", "用途", 13, "in"), ("type", "门的类型", 11, "in"),
    ("w", "净宽\n(mm)", 8, "in"), ("h", "净高\n(mm)", 8, "in"), ("sill", "门槛 / 高差\n(mm)", 10, "in"),
    ("out", "外侧情况", 11, "in"), ("car", "轿厢 长 × 宽\n(mm)\n货梯才填", 12, "in"),
    ("load", "载重 (kg)\n货梯才填", 9, "in"), ("shot", "照片\n（卷尺同框）", 9, "in"), ("note", "备注", 24, "in"),
]
D_EG = {"id": "示例", "pos": "北墙中间", "use": "进出货共用", "type": "卷帘门", "w": 3800, "h": 4200, "sill": 0,
        "out": "卸货平台", "shot": "已拍", "note": EG_NOTE}
D_ROWS = [{"id": "D%02d" % i} for i in range(1, 11)] + [{"§": "货梯（仓库不在 1 楼才填；净宽、净高填货梯门的尺寸）"}] + \
         [{"id": "T%02d" % i} for i in range(1, 3)]
ws_d, DC, D0, D1, D_AT = build_table_sheet(
    "门洞通道", "门洞通道（所有能进出货的门都填，包括通往车间、其他仓的门和防火卷帘）",
    "卷尺量门洞最窄处的净宽和最矮处的净高，卷尺拉开和门一起拍照；门槛特写一张。照片文件名用编号，如 D02-门.jpg。",
    D_COLS, D_ROWS, D_EG,
    {"use": ["进货", "出货", "进出货共用", "人员", "通往车间 / 其他仓", "消防疏散"],
     "type": ["卷帘门", "平开门", "推拉门", "快速门", "防火卷帘", "无门洞口", "货梯"],
     "out": ["平地", "坡道", "卸货平台", "有台阶", "室内连通"], "shot": SHOT},
    nums={"w": "0", "h": "0", "sill": "0", "load": "0"})
DOOR_R = (D_AT["D01"], D_AT["D10"])
LIFT_R = (D_AT["T01"], D_AT["T02"])

# ---------------------------------------------------------------- 货架规格 + 货架排位
# 货架都是几种规格反复用：每种规格量一组（规格页），每排只记规格编号、组数、通道宽（排位页）。
# 两页互相引用（规格页自动汇总组数，排位页自动算排长），行号是固定的：示例行 HR+1，数据从 HR+2 起，没有分节行。
G_COLS = [
    ("id", "规格\n编号", 6, "id"), ("type", "货架类型", 14, "in"),
    ("len", "单组长\n(mm)", 8, "in"), ("dep", "深\n(mm)", 7, "in"), ("ht", "总高\n(mm)", 7, "in"),
    ("lv", "几层横梁 /\n层板\n（不算地面）", 10, "in"), ("ground", "地面层\n也放货吗", 9, "in"),
    ("low", "最低层\n离地\n(mm)", 8, "in"), ("gap", "层间距\n(mm)", 8, "in"), ("kg", "每层承重\n(kg)\n看承重牌", 9, "in"),
    ("fix", "固定在\n地上吗", 11, "in"), ("cond", "整体状况", 13, "in"), ("what", "主要放什么", 16, "in"),
    ("full", "现在大约\n放满几成", 10, "in"), ("keep", "当地意见：\n想保留吗", 10, "in"),
    ("total", "这种规格\n共几组\n（自动）", 10, "calc"), ("shot", "照片\n（标牌 +\n细节）", 9, "in"), ("note", "备注", 22, "in"),
]
Q_COLS = [
    ("id", "排号", 6, "id"), ("spec", "规格编号", 10, "in"), ("bays", "这一排\n有几组（几列）", 10, "in"),
    ("aisle", "前面通道宽\n(mm)", 11, "in"), ("length", "这一排长约\n(m)\n（自动）", 11, "calc"), ("note", "备注", 34, "in"),
]
G_N, Q_N = 8, 30
G_IDS = ["G%02d" % i for i in range(1, G_N + 1)]
GC = {k: CL(i) for i, (k, _, _, _) in enumerate(G_COLS, 1)}
QC = {k: CL(i) for i, (k, _, _, _) in enumerate(Q_COLS, 1)}
G_ALL = (HR + 1, HR + 1 + G_N)      # 含示例行，供两页互相引用（示例行只和示例行对上）
Q_ALL = (HR + 1, HR + 1 + Q_N)


def g_total(r, cm):
    return "=SUMIF(%s,$A%d,%s)" % (ref("货架排位", QC["spec"], *Q_ALL), r, ref("货架排位", QC["bays"], *Q_ALL))


def q_length(r, cm):
    s, b = "%s%d" % (cm["spec"], r), "%s%d" % (cm["bays"], r)
    look = "INDEX(%s,MATCH(%s,%s,0))" % (ref("货架规格", GC["len"], *G_ALL), s, ref("货架规格", GC["id"], *G_ALL))
    return '=IF(OR(%s="",%s=""),"",IFERROR(%s*%s/1000,""))' % (s, b, b, look)


G_EG = {"id": "示例", "type": "重型横梁式托盘架", "len": 2700, "dep": 1000, "ht": 4500, "lv": 3, "ground": "放",
        "low": 1500, "gap": 1500, "kg": 1000, "fix": "有地脚螺栓", "cond": "良好", "what": "成品纸箱（整托）",
        "full": "6–9 成", "keep": "想保留", "shot": "已拍", "note": EG_NOTE}
ws_g, _, G0, G1, _ = build_table_sheet(
    "货架规格", "货架规格（每种规格只量一组）",
    "尺寸、层数、承重都一样的货架算一种规格，挑一组量就行，编号 G01、G02……；量法见「填写说明」图②，尺寸都填 mm。"
    "层间距不一样的填最常见的，备注写明；没有承重牌的空着、备注写「无标牌」。「共几组」由「货架排位」页自动汇总。"
    "照片文件名用规格编号，如 G02-标牌.jpg、G02-细节.jpg。",
    G_COLS, [{"id": g} for g in G_IDS], G_EG,
    {"type": ["轻型层板架", "中型层板架", "重型横梁式托盘架", "阁楼货架", "驶入式货架", "流利架", "悬臂架", "其他"],
     "ground": ["放", "不放"], "fix": ["有地脚螺栓", "没固定", "看不清"],
     "cond": ["良好", "轻微变形 / 锈蚀", "明显变形或损坏"], "full": ["不到 3 成", "3–6 成", "6–9 成", "基本满"],
     "keep": ["想保留", "可以换", "无所谓"], "shot": SHOT},
    nums=dict({k: "0" for k in ("len", "dep", "ht", "lv", "low", "gap", "kg")}, total="0;-0;"), calc={"total": g_total})

Q_EG = {"id": "示例", "spec": "示例", "bays": 6, "aisle": 3000, "note": "实际填 G01、G02 这样的规格编号；" + EG_NOTE}
ws_q, _, Q0, Q1, _ = build_table_sheet(
    "货架排位", "货架排位（每排只填规格编号、有几组、通道宽，不用逐个量）",
    "排号 R01、R02……自己定从哪排开始，标在手绘草图上（P05）。连在一起、规格相同的若干组算一排；一排里混了两种规格就拆成两行。"
    "前面通道宽：这排取货那一侧的通道，量最窄处；两边都取货的填窄的那边。每排拍一张正面全貌，如 R04-全貌.jpg。",
    Q_COLS, [{"id": "R%02d" % i} for i in range(1, Q_N + 1)], Q_EG,
    {"spec": G_IDS}, nums={"bays": "0", "aisle": "0", "length": "0.0;-0.0;"}, calc={"length": q_length})
page(ws_q, landscape=False)
assert (G0, G1) == (G_ALL[0] + 1, G_ALL[1]) and (Q0, Q1) == (Q_ALL[0] + 1, Q_ALL[1])

# ---------------------------------------------------------------- 存储物料
W_COLS = [
    ("id", "编号", 6, "id"), ("pack", "包装类型", 14, "in"), ("eg", "典型物料举例", 18, "in"),
    ("l", "长\n(mm)", 7, "in"), ("w", "宽\n(mm)", 7, "in"), ("h", "高\n(mm)", 7, "in"), ("kg", "单件\n最重\n(kg)", 7, "in"),
    ("share", "大约占\n库存几成", 10, "in"), ("where", "平时怎么放", 11, "in"), ("stack", "能不能叠放", 13, "in"),
    ("fragile", "怕压 /\n易碎", 8, "in"), ("lot", "批号、效期", 13, "in"), ("code", "有没有\n条码", 8, "in"),
    ("shot", "照片\n（卷尺同框）", 9, "in"), ("note", "备注", 22, "in"),
]
W_EG = {"id": "示例", "pack": "纸箱", "eg": "一次性导管成品", "l": 600, "w": 400, "h": 350, "kg": 12, "share": "3–5 成",
        "where": "托盘架上", "stack": "限叠几层（备注写）", "fragile": "怕压", "lot": "批号 + 效期都管", "code": "有",
        "shot": "已拍", "note": "最多叠 5 层；" + EG_NOTE}
ws_w, WC, W0, W1, _ = build_table_sheet(
    "存储物料", "存储物料（按包装分类填，每类量一个最常见的尺寸）",
    "整托存放的，量整托（含托盘）的长宽高和重量；周转箱量外尺寸。决定用什么机器人、什么货架。"
    "照片放卷尺在旁边，文件名用编号，如 W02-包装.jpg。",
    W_COLS, [{"id": "W%02d" % i} for i in range(1, 11)], W_EG,
    {"pack": ["塑料周转箱", "纸箱", "整托（托盘 + 货）", "散件（不装箱）", "袋装", "卷料", "桶装", "其他"],
     "share": ["1 成以下", "1–3 成", "3–5 成", "5 成以上"], "where": ["货架上", "托盘架上", "地面堆放", "混合"],
     "stack": ["能叠", "限叠几层（备注写）", "不能叠"], "fragile": ["不怕", "怕压", "易碎"],
     "lot": ["批号 + 效期都管", "只管批号", "都不管"], "code": ["有", "部分有", "没有"], "shot": SHOT},
    nums={k: "0" for k in ("l", "w", "h")})

# ---------------------------------------------------------------- 作业流程
L_COLS = [
    ("id", "编号", 6, "id"), ("step", "环节", 22, "fix"), ("rec", "现在用什么记录", 13, "in"),
    ("how", "具体怎么做（一两句话）", 34, "in"), ("tool", "用什么工具", 14, "in"), ("ppl", "一般\n几个人", 8, "in"),
    ("qty", "每天大约多少量", 13, "in"), ("pain", "最头疼的问题", 28, "in"), ("shot", "视频 /\n照片", 9, "in"),
    ("note", "备注", 18, "in"),
]
L_EG = {"id": "示例", "step": "拣货", "rec": "纸单", "how": "文员打印拣货单，拣货员推车按单找货，拣完交复核",
        "tool": "手推车", "ppl": 3, "qty": "380 行", "pain": "找货慢，新人不认识库位", "shot": "已拍", "note": EG_NOTE}
STEPS = ["收货（卸车、点数）", "来料检验 / 待验", "上架（放到库位）", "补货（存储区补到拣货区）", "拣货", "复核、打包",
         "出库发货（装车）", "盘点", "退货、不合格品处理", "和产线交接（送料 / 收成品）"]
ws_l, LC, L0, L1, _ = build_table_sheet(
    "作业流程", "作业流程（现在每个环节怎么干）",
    "照现在的真实做法写，不用写成制度上的样子；这个仓库没有的环节，「现在用什么记录」选「没有这个环节」。"
    "拣货、收货最好拍一段视频（V03、V04）。",
    L_COLS, [{"id": "L%02d" % (i + 1), "step": s} for i, s in enumerate(STEPS)], L_EG,
    {"rec": ["纸单", "Excel", "扫码进系统", "手工录系统", "没有这个环节"], "shot": SHOT})

# ---------------------------------------------------------------- 数据导出
S_COLS = [
    ("id", "编号", 6, "id"), ("data", "数据", 16, "fix"), ("need", "必需", 6, "fix"),
    ("fields", "需要的字段", 48, "fix"), ("span", "时间范围", 20, "fix"), ("sys", "从哪个系统导", 14, "in"),
    ("state", "状态", 12, "in"), ("file", "文件名", 22, "in"), ("note", "备注", 22, "in"),
]
S_EG = {"id": "示例", "data": "出库明细", "need": "★", "fields": "（同下方 S04）", "span": "2025-11 至 2026-10",
        "sys": "金蝶云星空", "state": "已导出", "file": "S04-出库明细.xlsx", "note": EG_NOTE}
S_ROWS = [
    {"id": "S01", "data": "物料主数据", "need": "★",
     "fields": "物料编码、名称、规格、单位、每箱数量、箱子长宽高、单箱重量、物料类别", "span": "在库的和近一年动过的物料"},
    {"id": "S02", "data": "当前库存", "need": "★",
     "fields": "物料编码、批号、库位、数量、单位、入库日期、效期", "span": "导出当天的快照"},
    {"id": "S03", "data": "入库明细", "need": "★",
     "fields": "单号、日期和时间、物料编码、批号、数量、单位、来源（供应商 / 产线）", "span": "最近 12 个月（至少 6 个月）"},
    {"id": "S04", "data": "出库明细", "need": "★",
     "fields": "单号、日期和时间、物料编码、批号、数量、单位、去向、出库类型（销售 / 领料 / 调拨）", "span": "最近 12 个月（至少 6 个月）"},
    {"id": "S05", "data": "库位清单", "need": None,
     "fields": "库位编码、所在区域 / 货架、库位尺寸或能放多少", "span": "现有全部库位；没有库位管理就跳过"},
    {"id": "S06", "data": "盘点记录", "need": None,
     "fields": "盘点日期、物料编码、账面数、实盘数、差异", "span": "最近 2–4 次"},
    {"id": "S07", "data": "退货 / 不合格品记录", "need": None,
     "fields": "日期、物料编码、批号、数量、原因", "span": "最近 12 个月"},
]
ws_s, SC, S0, S1, _ = build_table_sheet(
    "数据导出", "数据导出（最重要：有了真实明细，机器人台数、库位数就能算准）",
    "导成 Excel 或 CSV，一行一条记录，不要合并单元格，不要只导汇总表。金额、单价、客户联系方式不需要，导出前可以删掉。"
    "文件名用编号，如 S04-出库明细.xlsx；导不出的写明原因。",
    S_COLS, S_ROWS, S_EG, {"state": ["已导出", "待导出", "导不出", "没有这类数据"]}, freeze_col=4)
for r in range(S0, S1 + 1):
    ws_s.cell(row=r, column=3).font = f_star

# ---------------------------------------------------------------- 照片清单
P_COLS = [
    ("id", "编号", 6, "id"), ("what", "拍什么", 26, "fix"), ("how", "怎么拍", 46, "fix"), ("qty", "数量", 24, "fix"),
    ("state", "状态", 11, "in"), ("note", "备注", 26, "in"),
]
P_EG = {"id": "示例", "what": "墙上的消防疏散图", "how": "正对着拍整张", "qty": "每张图 1 张", "state": "已拍",
        "note": "共 2 张，文件 P02-疏散图-1.jpg、-2.jpg；" + EG_NOTE}
P_ROWS = [
    {"§": "视频（手机横拍，打开定位）"},
    {"id": "V01", "what": "绕仓库走一圈", "how": "慢走，边走边说「这是北墙」「这是收货区」", "qty": "1 条，5–10 分钟"},
    {"id": "V02", "what": "每条主通道从头走到尾", "how": "镜头平视，两边货架和地面都要拍到", "qty": "每条通道 1 条"},
    {"id": "V03", "what": "一张出库单从拣货到发货", "how": "跟拍一个人做完一单，不用剪辑", "qty": "1 条"},
    {"id": "V04", "what": "收货到上架", "how": "跟拍一批货从卸车到放上货架", "qty": "1 条"},
    {"id": "V05", "what": "叉车 / 地牛过门洞、转弯", "how": "拍最窄、最难走的地方", "qty": "1–2 条"},
    {"§": "全景和图纸"},
    {"id": "P01", "what": "仓库外景", "how": "大门、装卸区、门口道路，退远拍全", "qty": "2–4 张"},
    {"id": "P02", "what": "墙上的消防疏散图", "how": "正对着拍整张，字要看得清，避开反光", "qty": "每张图 1 张"},
    {"id": "P03", "what": "仓库四个角朝里的全景", "how": "站在角落横拍，屋顶和地面都拍进去", "qty": "4 张"},
    {"id": "P04", "what": "屋顶：梁、喷淋管、灯、风管", "how": "仰拍", "qty": "3–5 张"},
    {"id": "P05", "what": "手绘平面草图", "how": "在纸上画柱子、货架、门、通道、配电箱、办公区，标上量到的尺寸、测点号和货架排号，拍照",
     "qty": "1 张（可多张）"},
    {"§": "逐项照片（文件名用各页的编号）"},
    {"id": "P06", "what": "每个净高测点", "how": "测距仪读数和测点位置拍在同一张里", "qty": "每点 1 张，如 H03-净高.jpg"},
    {"id": "P07", "what": "每个门洞", "how": "卷尺拉开量宽和高，与门一起拍；门槛另拍特写", "qty": "每门 1–2 张，如 D02-门.jpg"},
    {"id": "P08", "what": "每排货架正面全貌", "how": "退到通道对面拍整排", "qty": "每排 1 张，如 R04-全貌.jpg"},
    {"id": "P09", "what": "货架承重牌", "how": "特写，字要看得清", "qty": "每种规格 1 张，如 G02-标牌.jpg"},
    {"id": "P10", "what": "立柱、横梁、地脚螺栓", "how": "特写；变形、锈蚀的地方单独拍", "qty": "每种规格 2–3 张，如 G02-细节.jpg"},
    {"id": "P11", "what": "每类典型包装", "how": "旁边放卷尺，正面、侧面各一张；周转箱、托盘也拍", "qty": "每类 2 张，如 W02-包装.jpg"},
    {"§": "地面和环境"},
    {"id": "P12", "what": "地面裂缝、坑洼、伸缩缝", "how": "近拍，旁边放卷尺或硬币做参照", "qty": "每处 1 张，备注写位置"},
    {"id": "P13", "what": "地面整体", "how": "蹲低顺着通道拍，看得出反光和起伏", "qty": "3–5 张"},
    {"id": "P14", "what": "地漏、排水沟、门口坡道", "how": "", "qty": "每处 1 张"},
    {"id": "P15", "what": "窗户和照进来的阳光", "how": "晴天上午、下午各拍一次", "qty": "2–4 张"},
    {"id": "P16", "what": "配电箱外观和铭牌", "how": "不要自己开箱；箱内由电工拍", "qty": "每个箱 1–2 张"},
    {"id": "P17", "what": "无线路由 / AP、网络机柜", "how": "", "qty": "每个 1 张"},
    {"id": "P18", "what": "叉车、地牛、PDA", "how": "叉车拍铭牌（型号、载重、货叉长度）", "qty": "每类 1 张"},
    {"§": "作业区和系统"},
    {"id": "P19", "what": "收货区、待验区、不合格品区", "how": "", "qty": "每区 1 张"},
    {"id": "P20", "what": "打包、发货区", "how": "", "qty": "1–2 张"},
    {"id": "P21", "what": "现有标签和条码", "how": "物料标签、箱标签、库位标签特写", "qty": "各 1 张"},
    {"id": "P22", "what": "系统界面截图", "how": "库存查询、出库单、库位页面；截图前遮掉价格和客户联系方式", "qty": "3–5 张"},
]
ws_p, PC, P0, P1, _ = build_table_sheet(
    "照片清单", "照片和视频清单（拍完把状态改成「已拍」）",
    "照片命名：编号-内容.jpg，同一编号多张加序号，如 G02-标牌-2.jpg；视频同样，如 V01-绕仓一圈.mp4。"
    "现场确实没有的（比如没有窗户），状态选「现场没有」。",
    P_COLS, P_ROWS, P_EG, {"state": ["已拍", "未拍", "现场没有"]})
page(ws_p, landscape=False)

# ================================================================ 填写说明（放最前）
ns = wb.active
ns.title = "填写说明"
ns.column_dimensions["A"].width = 24
ns.column_dimensions["B"].width = 126
notes = [
    ("T", "凯颜集团 · 旧仓库无人化改造 · 现场勘察与数据收集表"),
    ("", ""),
    ("K", "发回给（发表前填）"),
    ("K", "截止日期（发表前填）"),
    ("", ""),
    ("P", "为什么要填：这个仓库准备改成无人智能仓（机器人搬运、存取货）。用什么机器人、现有货架能不能留、能放多少货、怎么分步改，"
          "取决于仓库尺寸、净高、地面、现有货架、货物包装和每天的作业量。这份表把这些一次收齐，之后拿去给机器人厂家报方案、我们自己做布局，"
          "就不用反复跑现场。"),
    ("P", "谁来填：仓库主管牵头；尺寸和照片由仓库同事两人一组量；配电箱由电工看；「数据导出」找管 ERP / 系统的同事。"),
    ("P", "要带的工具：激光测距仪（量净高、柱距、仓库长宽，量程最好 40 m 以上）；5 m 卷尺；手机（拍照、拍视频，打开定位）；纸和笔（画草图）。"
          "选带：2 m 靠尺和塞尺（量地面平整度）。"),
    ("W", "安全：只量、只拍。不爬货架、不爬梯子，净高用测距仪在地上往上打；配电箱只拍外观和铭牌，开箱由电工操作；不搬货、不拆货架；"
          "在叉车作业区拍照注意避让。"),
    ("B", "怎么填"),
    ("P", "· 只填黄色格子；带下拉的从下拉里选；★ 是必填，其余尽量填。"),
    ("P", "· 灰色斜体那一行是示例（数据虚构，只示范格式），不计入汇总；蓝色格子是自动计算的，不用填。"),
    ("P", "· 不知道的写「不清楚」，比空着好：空着我们分不清是没量还是不知道。"),
    ("B", "每页填什么"),
    ("P", "· 基本信息：仓库概况、还能用几年、能停多久、有没有图纸。"),
    ("P", "· 场地：尺寸、地面、消防、电和网络、环境。"),
    ("P", "· 净高测点：每跨至少一个点，四个角和中间都要有，顺便记下手机 WiFi 信号。"),
    ("P", "· 门洞通道：所有能进出货的门；仓库不在 1 楼的还要填货梯。"),
    ("P", "· 货架规格：尺寸、层数、承重都一样的算一种规格，每种只量一组，编号 G01、G02……"),
    ("P", "· 货架排位：每排只填规格编号、有几组、通道宽，不用逐个量；排号 R01、R02……标在手绘草图上。"),
    ("P", "· 存储物料：按包装分类，每类量一个最常见的尺寸。"),
    ("P", "· 作业与人员、作业流程：现在怎么干、几个人、每天多少量。"),
    ("P", "· 数据导出：从系统导出明细。这一页最重要，能导就导。"),
    ("P", "· 照片清单：要拍的照片和视频，拍完把状态改成「已拍」。"),
    ("P", "· 进度汇总：自动统计填了多少，不用填。"),
    ("B", "照片怎么命名、怎么发回"),
    ("P", "· 文件名：编号-内容.jpg。编号就是表里那一行的编号，如 H03-净高.jpg、D02-门.jpg、G02-标牌.jpg、R04-全貌.jpg、W02-包装.jpg、P02-疏散图.jpg；"
          "同一编号多张加序号，如 G02-标牌-2.jpg。视频同样，如 V01-绕仓一圈.mp4。"),
    ("P", "· 按「净高、门洞、货架、物料、视频、其他」建文件夹打包发回最方便；视频太大可以分开发。"),
    ("", ""),
    ("N", "收回后用来：分析出入库明细，算需要多少库位、几台机器人；判断现有货架能不能留；出布局和分区改造计划；"
          "整理成需求文档发给 2–3 家机器人厂家报方案。"),
]
r = 1
for kind, text in notes:
    if kind == "K":
        a = ns.cell(row=r, column=1, value=text)
        a.font, a.alignment = f_bold, left
        b = ns.cell(row=r, column=2)
        b.fill, b.border, b.font = fill_in, border, f_norm
        ns.row_dimensions[r].height = 22
    else:
        ns.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        c = ns.cell(row=r, column=1, value=text)
        c.font = {"T": f_title, "W": f_warn, "B": f_bold, "N": f_note}.get(kind, f_norm)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if kind in ("P", "W", "N"):
            ns.row_dimensions[r].height = 16 * -(-units(text) // 140) + 4
        elif kind == "T":
            ns.row_dimensions[r].height = 24
    r += 1
r += 1
ns.cell(row=r, column=1, value="测量示意图（也有单独的图片，可以直接发群里）").font = f_bold
img = XLImage(IMG)
ratio = 1100 / img.width
img.width, img.height = 1100, int(img.height * ratio)
ns.add_image(img, "A%d" % (r + 1))
page(ns, landscape=False)

# ================================================================ 单项页
ws_j, J0, J1 = build_list_sheet("基本信息", "基本信息", "黄色格子填写，带下拉的从下拉选；★ 必填。", BASIC)
ws_c, C0, C1 = build_list_sheet("场地", "场地（尺寸、地面、消防、电和网络、环境）",
                                "净高逐点量，填在「净高测点」页；门洞填在「门洞通道」页。", SITE)
ws_z, Z0, Z1 = build_list_sheet("作业与人员", "作业与人员", "作业量填估计值即可；系统能导出明细的，以「数据导出」页为准。", WORK)

# 页序：说明 → 基本信息 → 场地 → 净高 → 门洞 → 货架 → 物料 → 作业与人员 → 作业流程 → 数据导出 → 照片清单 → 进度汇总
order = ["填写说明", "基本信息", "场地", "净高测点", "门洞通道", "货架规格", "货架排位", "存储物料", "作业与人员", "作业流程",
         "数据导出", "照片清单"]
wb._sheets = [wb[n] for n in order]

# ================================================================ 进度汇总
ss = wb.create_sheet("进度汇总")
sheet_head(ss, "进度汇总（自动计算，示例行不计入，不用填）", "表收回前看一眼：必填完成率、测点数、照片拍齐没有。")
for c, w in enumerate([24, 12, 12, 12, 12, 12], 1):
    ss.column_dimensions[CL(c)].width = w
ss.column_dimensions["G"].width = 40


def widen(r, c0):
    # 最后一列横跨到 G 列
    for c in range(c0, 8):
        ss.cell(row=r, column=c).border = border
    ss.merge_cells(start_row=r, start_column=c0, end_row=r, end_column=7)


def hdr(r, heads):
    for c, h in enumerate(heads, 1):
        x = ss.cell(row=r, column=c, value=h)
        x.font, x.fill, x.alignment, x.border = f_bold, fill_head, center, border
    ss.row_dimensions[r].height = 32
    if len(heads) < 6:
        for c in range(len(heads), 8):
            ss.cell(row=r, column=c).fill = fill_head
        widen(r, len(heads))


def body(r, vals, pct_col=None):
    for c, v in enumerate(vals, 1):
        x = ss.cell(row=r, column=c, value=v)
        x.border = border
        x.font = f_bold if c == 1 else f_norm
        x.alignment = left if c == 1 or (len(vals) < 6 and c == len(vals)) else center
        if c > 1 and isinstance(v, str) and v.startswith("="):
            x.fill = fill_sum
        if c == pct_col:
            x.number_format = "0%"
    ss.row_dimensions[r].height = 20
    if len(vals) < 6:
        widen(r, len(vals))


r = HR
ss.cell(row=r - 1, column=1, value="一、单项页").font = f_bold
hdr(r, ["工作表", "必填项", "必填已填", "必填完成率", "全部项", "全部已填"])
for name, a, b in (("基本信息", J0, J1), ("场地", C0, C1), ("作业与人员", Z0, Z1)):
    r += 1
    B, C_, F = ref(name, "B", a, b), ref(name, "C", a, b), ref(name, "F", a, b)
    body(r, [name, '=COUNTIF(%s,"★")' % F, '=COUNTIFS(%s,"★",%s,"<>")' % (F, C_),
             '=IF(B%d=0,"",C%d/B%d)' % (r, r, r), "=COUNTA(%s)" % B, '=COUNTIFS(%s,"<>",%s,"<>")' % (B, C_)], pct_col=4)

r += 3
ss.cell(row=r - 1, column=1, value="二、逐项页").font = f_bold
hdr(r, ["内容", "已填", "要求"])
items = [
    ("净高测点（已测点数）", "=COUNT(%s)" % ref("净高测点", HC["min"], H0, H1), "至少 8 个；每跨至少 1 个，四角和中间都要有"),
    ("门洞（已填门数）", "=COUNTA(%s)" % ref("门洞通道", DC["w"], *DOOR_R), "所有能进出货的门"),
    ("货梯（已填部数）", "=COUNTA(%s)" % ref("门洞通道", DC["w"], *LIFT_R), "仓库不在 1 楼才填"),
    ("货架规格（已填种数）", "=COUNTA(%s)" % ref("货架规格", GC["type"], G0, G1), "每种规格量一组"),
    ("货架排位（已填排数）", "=COUNTA(%s)" % ref("货架排位", QC["spec"], Q0, Q1), "所有货架排都要填"),
    ("排位：缺组数的排",'=COUNTIFS(%s,"<>",%s,"")' % (ref("货架排位", QC["spec"], Q0, Q1), ref("货架排位", QC["bays"], Q0, Q1)),
     "应为 0：填了规格编号的排，组数也要填"),
    ("排位：规格还没量的排",'=SUMPRODUCT((%s<>"")*(COUNTIFS(%s,%s,%s,"<>")=0))' % (
        ref("货架排位", QC["spec"], Q0, Q1), ref("货架规格", GC["id"], G0, G1), ref("货架排位", QC["spec"], Q0, Q1),
        ref("货架规格", GC["type"], G0, G1)), "应为 0：排位里写到的规格，规格页都要量过"),
    ("存储物料（已填包装类）", "=COUNTA(%s)" % ref("存储物料", WC["pack"], W0, W1), "库里有的每类包装都填"),
    ("作业流程（已填环节）", "=COUNTA(%s)" % ref("作业流程", LC["rec"], L0, L1), "10 个环节都选一下，没有的选「没有这个环节」"),
    ("数据导出：必需项已导出", '=COUNTIFS(%s,"★",%s,"已导出")' % (ref("数据导出", SC["need"], S0, S1), ref("数据导出", SC["state"], S0, S1)),
     "必需项共 4 项（S01–S04）"),
    ("数据导出：全部已导出", '=COUNTIF(%s,"已导出")' % ref("数据导出", SC["state"], S0, S1), "共 7 项"),
    ("照片 / 视频：已拍", '=COUNTIF(%s,"已拍")' % ref("照片清单", PC["state"], P0, P1), ""),
    ("照片 / 视频：现场没有", '=COUNTIF(%s,"现场没有")' % ref("照片清单", PC["state"], P0, P1), ""),
    ("照片 / 视频：清单总项数", "=COUNTA(%s)" % ref("照片清单", PC["what"], P0, P1), "已拍 + 现场没有 = 总项数，就是拍齐了"),
]
for label, f, req in items:
    r += 1
    body(r, [label, f, req])

r += 3
ss.cell(row=r - 1, column=1, value="三、关键数（自动）").font = f_bold
hdr(r, ["项目", "数值", "单位", "用途"])
hmin = ref("净高测点", HC["min"], H0, H1)
dw, dh = ref("门洞通道", DC["w"], *DOOR_R), ref("门洞通道", DC["h"], *DOOR_R)
rht, wkg = ref("货架规格", GC["ht"], G0, G1), ref("存储物料", WC["kg"], W0, W1)
keys = [
    ("最低净高", '=IF(COUNT(%s)=0,"",MIN(%s))' % (hmin, hmin), "m", "决定货架能做几层、机器人能用多高的"),
    ("最窄门洞净宽", '=IF(COUNT(%s)=0,"",MIN(%s))' % (dw, dw), "mm", "机器人、叉车、货架进场"),
    ("最矮门洞净高", '=IF(COUNT(%s)=0,"",MIN(%s))' % (dh, dh), "mm", "高机身机器人能不能过门"),
    ("现有货架组数合计", "=SUM(%s)" % ref("货架排位", QC["bays"], Q0, Q1), "组", "估算现有存储能力"),
    ("现有货架排长合计", "=SUM(%s)" % ref("货架排位", QC["length"], Q0, Q1), "m", "和手绘草图对一下，看排位填全没有"),
    ("现有货架最高", '=IF(COUNT(%s)=0,"",MAX(%s))' % (rht, rht), "mm", "和最低净高对比"),
    ("单件最重", '=IF(COUNT(%s)=0,"",MAX(%s))' % (wkg, wkg), "kg", "机器人载重、货架承重"),
]
for label, f, unit, use in keys:
    r += 1
    body(r, [label, f, unit, use])
    ss.cell(row=r, column=2).number_format = "0.00" if unit == "m" else "0"
ss.sheet_properties.tabColor = "F4B6BE"
page(ss, landscape=False)

wb.calculation.fullCalcOnLoad = True
wb.active = 0
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print(OUT)
print(IMG, img_size)
print("rows:", {"基本信息": (J0, J1), "场地": (C0, C1), "作业与人员": (Z0, Z1), "净高": (H0, H1), "门洞": DOOR_R, "货梯": LIFT_R,
                "货架规格": (G0, G1), "货架排位": (Q0, Q1), "物料": (W0, W1), "流程": (L0, L1), "数据": (S0, S1), "照片": (P0, P1)})
