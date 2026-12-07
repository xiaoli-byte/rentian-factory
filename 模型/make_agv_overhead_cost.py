# -*- coding: utf-8 -*-
"""楼上送料三方案成本对比（2026-12-02；上午是两方案版，用户「我要三种方案：潜伏车、天车+潜伏车、天车」）：
  方案一 潜伏车：料箱放在料架上、托盘放在托盘架上，全部由潜伏车经货梯送到线头；不装天车、垂直输送机。
  方案二 天车 + 潜伏车：料箱走天车（有垂直输送机的楼经输送机上楼；没有的楼料箱架由潜伏车坐货梯送到天车取箱点的人工接料台），
         托盘、布卷由潜伏车经货梯送到线头。
  方案三 天车：料箱同方案二，但没有垂直输送机的楼料箱用物流台车由人推着坐货梯上楼；托盘、布卷由人用电动搬运车坐货梯送。
  （12-02 晚 26栋 提升机拆过一次，12-03 又用回原井道；哪栋有输送机按 floors_upper.VLIFT_STOPS，12-04 起说明和结论文字跟着数据走。）

价格只用公开成交价 / 挂牌价（出处见「价格出处」页），查不到的写「待询价」，不估价；人工工资没有填（参数页空着，填了才算）。
数量：天车轨道长、接料台数取 网页/campus-src/overhead_routes.json，线头数、垂直输送机停哪几层取 floors_upper.py，
每天来料取生产部《物料周转统计（261201)》，潜伏车台数、搬运工人数按「参数」页的假设算（黄色格子，可改，Excel 会重算）。

用法：python -X utf8 模型/make_agv_overhead_cost.py <输出 xlsx 路径>
（Python 写出的 xlsx 在本机是密文，交付前要用 node → PowerShell 另存明文。）
"""
import json
import math
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import floors_upper as F  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "楼上送料三方案成本对比.xlsx"
TODAY = __import__("datetime").date.today().isoformat()

# ---------------------------------------------------------------- 数据
OHR = json.load(open(os.path.join(HERE, "..", "网页", "campus-src", "overhead_routes.json"), encoding="utf-8"))["floors"]
RAIL = round(sum(math.dist(a, b) for v in OHR.values() for r in v["rails"] for a, b in zip(r, r[1:])), 1)
CARTS = len(OHR)
STATIONS = sum(len(v["stations"]) for v in OHR.values())
N_VL = sum(1 for v in F.VLIFT_STOPS.values() if v)                # 有垂直输送机的楼数（每栋 1 台）
HOLES = sum(len(v) for v in F.VLIFT_STOPS.values())               # 楼板开洞处数 = 停靠的楼层数
LAMPS = 4                                                         # 天车避让要挪的灯（12-04 天车装修调整/adjust.py：26栋3F 1、26栋2F 3、28栋2F 0）
ASM = {k: len([l for l in F.FLOORS[k]["lines"] if not l["name"].startswith("包装")]) for k in ("28栋2F", "26栋3F")}
ASM_HEADS = sum(ASM.values())
TOTE_LIFT = {b: not F.VLIFT_STOPS.get(b) for b in ("26", "28")}   # 没有垂直输送机的楼：料箱坐货梯（方案二、三）
ANY_LIFT = any(TOTE_LIFT.values())
VL_TXT = "、".join("%s栋 1F → %s" % (b, "、".join(F.VLIFT_STOPS[b])) for b in ("26", "28") if F.VLIFT_STOPS.get(b))   # 输送机停哪几层
HOLE_TXT = "，".join("%s栋 %s" % (b, "、".join(F.VLIFT_STOPS[b])) for b in ("26", "28") if F.VLIFT_STOPS.get(b))
LIFT_B = "、".join("%s栋" % b for b in ("26", "28") if TOTE_LIFT[b])                # 料箱要坐货梯的楼
VL_B = "、".join("%s栋" % b for b in ("26", "28") if not TOTE_LIFT[b])
TOTE_ROUTE = ("方案二、三的料箱：%s经垂直输送机上楼%s。" % (VL_B + " " if VL_B else "", "；%s 料箱坐货梯到天车取箱点的人工接料台（方案二潜伏车拉料架、方案三人推物流台车）" % LIFT_B if ANY_LIFT else "，不坐货梯")
              if VL_B else "方案二、三的料箱都坐货梯到天车取箱点的人工接料台（方案二潜伏车拉料架、方案三人推物流台车）。")

# ---------------------------------------------------------------- 样式
F_HEAD = PatternFill("solid", fgColor="2D5566")
F_IN = PatternFill("solid", fgColor="FFF2B3")
F_KEY = PatternFill("solid", fgColor="F6E3E0")
F_TBD = PatternFill("solid", fgColor="EEEEEE")
WHITE = Font(color="FFFFFF", bold=True)
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14)
BLUE = Font(color="0000FF")
GREEN = Font(color="008000")
GREY = Font(color="666666")
THIN = Side(style="thin", color="B0B8BC")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
NUM0 = '#,##0;-#,##0;"-"'
NUM1 = '#,##0.0;-#,##0.0;"-"'
SCH = ("方案一 潜伏车", "方案二 天车 + 潜伏车", "方案三 天车")


def head(ws, row, labels, widths=None):
    for i, t in enumerate(labels, 1):
        c = ws.cell(row, i, t)
        c.fill, c.font, c.alignment, c.border = F_HEAD, WHITE, CENTER, BORDER
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w


def box(ws, r0, r1, c0, c1):
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            ws.cell(r, c).border = BORDER
            if not ws.cell(r, c).alignment.wrap_text:
                ws.cell(r, c).alignment = WRAP


wb = Workbook()
wsC = wb.active
wsC.title = "结论"
wsP = wb.create_sheet("参数")
wsV = wb.create_sheet("运量与台数")
wsK = wb.create_sheet("费用对比")
wsS = wb.create_sheet("价格出处")

# ---------------------------------------------------------------- 参数
P = {}
PARAMS = [
    ("H", "每天送料时长", 10, "小时/天", "生产部 12-01 统计：每天来料箱数 ÷ 节拍 ≈ 7–10 小时，按 10 小时（同 12-01 重算表）"),
    ("TPC", "每个旧周转箱折成标准料箱", 2, "个", "旧箱 0.7×0.5×0.4 折 600×400×300 标准料箱约 1.9 个，取 2（12-01 重算表的口径）"),
    ("CAP", "每个料架 / 物流台车放标准料箱", 16, "个", "假设：4 层、每层 4 箱（600×400），以厂家的料架 / 台车为准"),
    ("CYC", "潜伏车一趟周期", 15, "分钟", "估计：1F 装好的架 → 等梯、坐货梯上楼 → 线头放下、带空架回 → 坐货梯下楼；货梯等待是大头，厂家按实测路线算"),
    ("CYCM", "人工一趟周期", 15, "分钟", "估计：人用电动搬运车 / 推物流台车走同一条路，按和潜伏车一样算"),
    ("UTIL", "忙闲上限（车和人）", 0.7, "", "每台车 / 每个人最多忙七成（充电、休息、等梯、早晚高峰），按这个折算台数 / 人数"),
    ("SPARE", "备用潜伏车", 1, "台", "坏一台不停线（方案三的人不加备用）"),
    ("CHG", "每个充电桩带几台车", 2, "台", "假设，以厂家为准"),
    ("RPH", "方案一 每个组装线线头放几个料架", 2, "个", "一个在用、一个满的排着"),
    ("RBUF", "方案一 1F 装架缓冲料架", 8, "个", "1F 齐套区装好等车的架子"),
    ("PICKR", "方案二、三 去天车取箱点的料架 / 物流台车", 6 if ANY_LIFT else 0, "个",
     ("%s 料箱坐货梯到天车取箱点：取箱点 2 个 + 1F 装车 4 个" % LIFT_B) if ANY_LIFT else "两栋料箱都经垂直输送机上楼，不用料架 / 物流台车（有楼没有输送机时按取箱点 2 个 + 1F 装车 4 个）"),
    ("PPT", "托盘送料点", 12, "个", "28栋2F 包装台 2、26栋3F 包装台 3、26栋2F 线 1–5 + 车缝 + 裁切 7"),
    ("SPP", "每个托盘送料点放几个托盘架", 2, "个", "一个在用、一个满的排着（方案三人用电动搬运车直接叉托盘，不要托盘架）"),
    ("SBUF", "1F 托盘架缓冲", 8, "个", ""),
    ("LIFT", "每趟占货梯", 5, "分钟", "估计：满的上楼、空的下楼各一次，含开关门、进出轿厢"),
    ("WAGE", "搬运工每人每年人工成本（请填）", None, "元/人·年", "没有填：工资按贵司标准填进来，「费用对比」「结论」会算出方案三每年的人工"),
    ("HEADS", "组装线线头数（料箱送到的线头）", ASM_HEADS, "个", "floors_upper：28栋2F %d 条、26栋3F %d 条（%s 现行布局）" % (ASM["28栋2F"], ASM["26栋3F"], TODAY)),
    ("RAIL", "天车轨道总长", RAIL, "m", "三维页天车路线：26栋2F、26栋3F、28栋2F 三层，示意，没经过厂家设计"),
    ("CARTS", "天车小车", CARTS, "台", "示意方案每层 1 台；每层组装要约 40 箱/时，1 台够不够待厂家核"),
    ("STN", "线头接料台", STATIONS, "个", "天车放箱点，每条线 1 个"),
    ("NVL", "垂直输送机", N_VL, "台", VL_TXT or "没有"),
    ("HOLES", "垂直输送机楼板开洞", HOLES, "处", "%s 楼板各 1 处" % HOLE_TXT if HOLE_TXT else "没有"),
    ("LAMPS", "天车避让要挪的灯", LAMPS, "盏", "12-04 按 14 / 16 m 线长重排后核对：26栋3F 1、26栋2F 3、28栋2F 0"),
]
wsP.cell(1, 1, "参数（黄色格子可以改，其他页的公式都引用这里）").font = TITLE
wsP.cell(2, 1, "蓝字黄底 = 假设或输入；数量类（天车轨道、接料台、线头数、垂直输送机）是脚本从现行布局数据读的，布局改了要重跑脚本。").font = GREY
head(wsP, 3, ["参数", "值", "单位", "来源 / 说明"], [34, 12, 10, 92])
for i, (k, name, v, unit, note) in enumerate(PARAMS):
    r = 4 + i
    wsP.cell(r, 1, name)
    c = wsP.cell(r, 2, v)
    c.font, c.fill = BLUE, F_IN
    c.number_format = "0.0" if isinstance(v, float) and v != int(v) else ('#,##0' if k == "WAGE" else "0.##")
    wsP.cell(r, 3, unit)
    wsP.cell(r, 4, note)
    P[k] = "参数!$B$%d" % r
box(wsP, 4, 3 + len(PARAMS), 1, 4)

# ---------------------------------------------------------------- 运量与台数
# (楼层车间, 楼栋, 托低, 托高, 卷低, 卷高, 旧周转箱/日, 说明)
VOL = [
    ("28栋2F 包装", "28", 10, 15, 0, 0, 0, "彩盒、纸箱整托"),
    ("28栋2F 组装（无尘）", "28", 0, 0, 0, 0, 200, "硅胶半成品等，生产部写 10–12 托（约 200 箱 0.7×0.5×0.4）；换标准料箱后按料箱走"),
    ("26栋2F 治疗垫 / 车缝 / 绣花", "26", 9, 12, 5, 10, 0, "布 5–10 卷 + 3 类各 3–4 托（大垫 2.0×1.4、中垫 1.3×1.0、控制盒 / 电池 / 主板 1.2×1.0）"),
    ("26栋3F 包装", "26", 10, 15, 0, 0, 0, "彩盒、纸箱整托"),
    ("26栋3F 组装（无尘）", "26", 0, 0, 0, 0, 200, "包胶后半成品、塑料外壳，生产部写 7–8 托（约 200 箱）；换标准料箱后按料箱走"),
    ("28栋3F 试产", "28", 0, 0, 0, 0, 0, "生产部统计里没有，量小，没算"),
]
wsV.cell(1, 1, "每天送到楼上的量、趟数、潜伏车台数和搬运工人数").font = TITLE
wsV.cell(2, 1, "来料：生产部《物料周转统计（261201)》。方案一 料箱装料架、全部由潜伏车送；方案二、三 料箱走天车：有垂直输送机的楼经输送机，没有的楼坐货梯到天车取箱点"
               "（「料箱坐货梯」= 1；现在 %s），这一段方案二由潜伏车拉料架、方案三由人推物流台车；托盘、布卷方案二由潜伏车、方案三由人用电动搬运车送。"
               "一趟 = 送一个满的上去、带一个空的下来。" % (("%s 坐货梯" % LIFT_B) if ANY_LIFT else "两栋都有输送机，都是 0")).font = GREY
hdr = ["楼层 / 车间", "楼栋", "托/日 低", "托/日 高", "布卷/日 低", "布卷/日 高", "旧周转箱/日", "标准料箱/日", "料箱坐货梯（方案二、三）",
       "方案一 潜伏车 趟/日 低", "方案一 潜伏车 趟/日 高", "方案二 潜伏车 / 方案三 人工 趟/日 低", "方案二 潜伏车 / 方案三 人工 趟/日 高", "方案二、三 天车 箱/时", "说明"]
head(wsV, 4, hdr, [26, 6, 9, 9, 9, 9, 10, 10, 11, 12, 12, 14, 14, 11, 60])
r0 = 5
for i, (nm, b, pl, ph, rl, rh, crate, note) in enumerate(VOL):
    r = r0 + i
    wsV.cell(r, 1, nm)
    wsV.cell(r, 2, b)
    for j, v in enumerate((pl, ph, rl, rh, crate)):
        c = wsV.cell(r, 3 + j, v)
        c.font, c.fill = BLUE, F_IN
    wsV.cell(r, 8, "=G%d*%s" % (r, P["TPC"]))
    c = wsV.cell(r, 9, 1 if TOTE_LIFT[b] else 0)
    c.font, c.fill = BLUE, F_IN
    wsV.cell(r, 10, "=C%d+E%d+ROUNDUP(H%d/%s,0)" % (r, r, r, P["CAP"]))
    wsV.cell(r, 11, "=D%d+F%d+ROUNDUP(H%d/%s,0)" % (r, r, r, P["CAP"]))
    wsV.cell(r, 12, "=C%d+E%d+I%d*ROUNDUP(H%d/%s,0)" % (r, r, r, r, P["CAP"]))
    wsV.cell(r, 13, "=D%d+F%d+I%d*ROUNDUP(H%d/%s,0)" % (r, r, r, r, P["CAP"]))
    wsV.cell(r, 14, "=H%d/%s" % (r, P["H"]))
    wsV.cell(r, 15, note)
    for c in range(3, 15):
        wsV.cell(r, c).number_format = NUM1 if c == 14 else NUM0
rT = r0 + len(VOL)
wsV.cell(rT, 1, "合计").font = BOLD
for c in list(range(3, 9)) + list(range(10, 15)):
    col = get_column_letter(c)
    wsV.cell(rT, c, "=SUM(%s%d:%s%d)" % (col, r0, col, rT - 1)).font = BOLD
    wsV.cell(rT, c).number_format = NUM1 if c == 14 else NUM0
box(wsV, r0, rT, 1, 15)

# 台数
r = rT + 2
wsV.cell(r, 1, "潜伏车、搬运工和配套的数量（按高值算）").font = BOLD
head(wsV, r + 1, ["项目", "", "方案一", "方案二", "方案三", "", "算法"])
a = dict(cyc=P["CYC"], cycm=P["CYCM"], u=P["UTIL"], sp=P["SPARE"], chg=P["CHG"], heads=P["HEADS"], rph=P["RPH"], rbuf=P["RBUF"],
         pickr=P["PICKR"], ppt=P["PPT"], spp=P["SPP"], sbuf=P["SBUF"], H=P["H"], rT=rT)
rb = r + 2
a.update(r=rb, r1=rb + 1, r2=rb + 2, r3=rb + 3)
rows = [
    ("每小时趟数", "=K{rT}/{H}", "=M{rT}/{H}", "=M{rT}/{H}", "趟/日（高）÷ 送料时长", NUM1),
    ("要几台车 / 几个人在跑", "=C{r}*{cyc}/60/{u}", "=D{r}*{cyc}/60/{u}", "=E{r}*{cycm}/60/{u}", "每小时趟数 × 一趟分钟数 ÷ 60 ÷ 忙闲上限", "0.00"),
    ("潜伏车台数", "=ROUNDUP(C{r1},0)+{sp}", "=ROUNDUP(D{r1},0)+{sp}", "0", "上一行往上取整 + 备用", NUM0),
    ("搬运工人数", "0", "0", "=ROUNDUP(E{r1},0)", "上一行往上取整（方案三）；1F 装车、取箱点把料箱放上接料台的人三个方案都要，没算", NUM0),
    ("充电桩", "=ROUNDUP(C{r2}/{chg},0)", "=ROUNDUP(D{r2}/{chg},0)", "0", "台数 ÷ 每桩带车数，往上取整", NUM0),
    ("电动搬运车", "0", "0", "=E{r3}", "方案三每个搬运工 1 台", NUM0),
    ("料架 / 物流台车（装料箱）", "={heads}*{rph}+{rbuf}", "={pickr}", "={pickr}", "方案一 组装线线头数 × 每线头架数 + 1F 缓冲；方案二料架、方案三物流台车只跑 26栋 天车取箱点", NUM0),
    ("托盘架", "={ppt}*{spp}+{sbuf}", "={ppt}*{spp}+{sbuf}", "0", "托盘送料点 × 每点架数 + 1F 缓冲；方案三不要", NUM0),
]
QTY = {}
for i, (nm, fa, fb, fc, how, fmt) in enumerate(rows):
    rr = rb + i
    wsV.cell(rr, 1, nm)
    for c, f in ((3, fa), (4, fb), (5, fc)):
        v = f.format(**a)
        wsV.cell(rr, c, int(v) if v.isdigit() else v).number_format = fmt
    wsV.cell(rr, 7, how)
    QTY[nm] = tuple("'运量与台数'!$%s$%d" % (col, rr) for col in "CDE")
box(wsV, rb, rb + len(rows) - 1, 1, 7)

# 货梯占用
r = rb + len(rows) + 1
wsV.cell(r, 1, "货梯被送料占用（分钟/小时，按高值；方案三是人推车 / 拉搬运车坐货梯）").font = BOLD
head(wsV, r + 1, ["货梯", "", "方案一", "方案二", "方案三", "", "说明"])
LIFTROW = {}
for i, b in enumerate(("26", "28")):
    rr = r + 2 + i
    wsV.cell(rr, 1, "%s栋货梯" % b)
    for c, col in ((3, "K"), (4, "M"), (5, "M")):
        wsV.cell(rr, c, '=SUMIF($B$%d:$B$%d,"%s",$%s$%d:$%s$%d)/%s*%s' % (r0, rT - 1, b, col, r0, col, rT - 1, P["H"], P["LIFT"])).number_format = NUM0
    wsV.cell(rr, 7, "每小时趟数 × 每趟占梯分钟数；员工、成品托下楼还要用货梯，这里没算" if b == "26" else "28栋3F 试产没算")
    LIFTROW[b] = tuple("'运量与台数'!$%s$%d" % (col, rr) for col in "CDE")
box(wsV, r + 2, r + 3, 1, 7)

# ---------------------------------------------------------------- 价格出处
EHSY_PT = "https://www.ehsy.com/search?k=%E7%94%B5%E5%8A%A8%E6%90%AC%E8%BF%90%E8%BD%A6"
EHSY_CART = "https://www.ehsy.com/search?k=%E7%89%A9%E6%B5%81%E5%8F%B0%E8%BD%A6"
EEB = "https://www.eebidding.com/f/view-6-0b874f8af41f44a39368d0f32f863787.html"
SRC = [
    ("S1", "潜伏式搬运机器人 浩鲸 Q3-600CE（600 kg 级）", 50000, "元/台", "中国政府采购网 中标公告（实训项目，2 台）", "2025-04-25", "2026-10-19",
     "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202504/t20250425_24502817.htm", "单价低值。同类还有 运通 MR-Q3-600LE 59,125（2026-07-16）、灵鹰 LY-QFAS 70,000（2026-05-12）"),
    ("S2", "潜伏式 AGV 搬运机器人 海康 MR-Q3-600CB", 140000, "元/台", "中国政府采购网 中标公告（喀什大学，3 台）", "2024-07-03", "2026-10-19",
     "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202407/t20240703_22539550.htm", "600 kg 级，海康"),
    ("S3", "潜伏式机器人 海康 MR-Q7-1000CE（1 t 级）", 160000, "元/台", "中国政府采购网 中标公告（1 台）", "2026-07-20", "2026-10-19",
     "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202607/t20260720_26968838.htm", "单价高值；整托（包材托、大垫）要不要 1 t 级待厂家定"),
    ("S4", "潜伏机器人充电桩 海康 MR-RA-CH-48/30B-C7(N) 等", 11705, "元/台", "中国政府采购网 成交公告", "2026-07-16", "2026-10-19",
     "https://www.ccgp.gov.cn/cggg/dfgg/cjgg/202607/t20260716_26945650.htm", "单价低值（同页 11,705 / 11,708）"),
    ("S5", "海康充电桩 MR-RA-CH-48/30B-C7(N)（潜伏 AGV 用）", 15000, "元/台", "中国政府采购网 中标公告（喀什大学）", "2024-07-03", "2026-10-19",
     "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202407/t20240703_22539550.htm", "单价高值"),
    ("S6", "AGV 货架", 700, "元/组", "南方招标与采购交易平台 中标公告（广东开放大学 智慧物流实训基地，50 组）", "2023-11-03", TODAY, EEB,
     "料架单价低值。规格页面上写「见标书分项报价表」，看不到尺寸、层数；2023 年"),
    ("S7", "料箱货架", 3300, "元/组", "同上（8 组）", "2023-11-03", TODAY, EEB,
     "料架单价高值。这是料箱货架、不是潜伏车料架，借作上限；同页还有 AGV 拣选机器人 104,000 元/台 ×7、AGV 充电设备 13,000 元/台"),
    ("S8", "AGV 拣选机器人配套物流调度控制系统软件", 80000, "元/套", "同上", "2023-11-03", TODAY, EEB, "调度系统单价低值"),
    ("S9", "机器人调度系统 海康 RCS-2000", 158000, "元/套", "中国政府采购网 中标公告（喀什大学）", "2024-07-03", "2026-10-19",
     "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202407/t20240703_22539550.htm", "调度系统单价高值"),
    ("S10", "往复式垂直提升机（料箱自动升降传送，非标定制），无锡一番", 42000, "元/台", "百度爱采购 搜索列表页挂牌起价", "页面无日期", "2026-11-13",
     "https://b2b.baidu.com/s?q=%E5%BE%80%E5%A4%8D%E5%BC%8F%E5%9E%82%E7%9B%B4%E6%8F%90%E5%8D%87%E6%9C%BA%20%E6%96%99%E7%AE%B1",
     "垂直输送机单价低值。挂牌价没写提升高度、层数，不对口"),
    ("S11", "高速提升机 规格智能 HGCS-TS", 175000, "元/台", "中国政府采购网 中标公告（青岛幼专，2 台）", "2025-04-02", "2026-11-13",
     "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202504/t20250402_24388944.htm", "垂直输送机单价高值。是多层穿梭车货架配套的料箱提升机，不是穿楼板的，不对口"),
    ("S12", "诺力 全电动搬运车 凌动2代 PTE15Q2-A，1.5 t，685×1150，24V20AH，不含辅助轮", 6519, "元/台", "西域 搜索列表页（西域价）", "页面无日期", TODAY, EHSY_PT,
     "电动搬运车单价低值；列表页没写含不含税"),
    ("S13", "西林 迷你电动搬运车 CBD15W-E-550，步行式，1.5 t，50Ah", 11076.90, "元/台", "同上", "页面无日期", TODAY, EHSY_PT,
     "电动搬运车单价高值（同页 1.5 t 步行式里最贵的一款；2 t 的 1.1–1.9 万没用）"),
    ("S14", "Raxwell 折叠物流台车 常规三面 H，RMCG0052，载重 500 kg，1200×1000×1700", 2089.09, "元/台", "西域 搜索列表页（西域价）", "页面无日期", TODAY, EHSY_CART,
     "物流台车单价低值；列表页没写含不含税"),
    ("S15", "Raxwell 折叠物流台车 常规双门 H，RMCG0058，载重 500 kg，1200×1000×1700", 2402.59, "元/台", "同上", "页面无日期", TODAY, EHSY_CART, "物流台车单价高值"),
    ("S16", "天车（空中输送小车、轨道、接料台、控制）", None, "", "没查到公开价", "", TODAY, "",
     "2026-11-13 查过成交公告和网页，没有带单价的；12-02 再查医院「轨道小车物流传输系统」：庐江县中医院（2021-07-21，总价 1,463.8 万元）页面只列了 7 寸站点控制器 13,075 元/个，"
     "其余在附件里；另一份河南的分项报价是交叉带分拣机，不是同类。都没有用。要天车厂家报价"),
    ("S17", "货梯对接（潜伏车自动乘梯、梯控）", None, "", "没查到成交价", "", TODAY, "",
     "网上只有厂商 / 自媒体文章里的说法，不是成交价，没有用"),
]
wsS.cell(1, 1, "价格出处（只收打开过的页面；搜索摘要不算；不估价）").font = TITLE
head(wsS, 3, ["编号", "名称 / 规格", "价格", "单位", "来源", "公告日期", "核对日期", "链接", "备注"], [6, 44, 11, 7, 34, 11, 11, 50, 70])
SROW = {}
for i, row in enumerate(SRC):
    r = 4 + i
    for j, v in enumerate(row):
        c = wsS.cell(r, 1 + j, v)
        if j == 2 and v is not None:
            c.number_format = '#,##0.##'
    if row[7]:
        wsS.cell(r, 8).hyperlink = row[7]
        wsS.cell(r, 8).font = Font(color="0563C1", underline="single")
    SROW[row[0]] = "价格出处!$C$%d" % r
box(wsS, 4, 3 + len(SRC), 1, 9)

# ---------------------------------------------------------------- 费用对比
# (项目, 说明, 单位, (方案一, 方案二, 方案三 数量), 低价出处, 高价出处, 备注)；数量可以是公式字符串
Q = lambda nm: tuple("=" + x for x in QTY[nm])
ITEMS = [
    ("潜伏式 AGV（顶升，600 kg–1 t 级）", "托料架、托盘架经货梯送", "台", Q("潜伏车台数"), "S1", "S3", "台数见「运量与台数」"),
    ("AGV 充电桩", "", "个", Q("充电桩"), "S4", "S5", ""),
    ("料架（装标准料箱，潜伏车钻底顶升）", ("方案二只跑 %s 天车取箱点" % LIFT_B) if ANY_LIFT else "方案二料箱走输送机，不用", "个", (Q("料架 / 物流台车（装料箱）")[0], Q("料架 / 物流台车（装料箱）")[1], 0), "S6", "S7",
     "价格借用：低值 AGV 货架、高值料箱货架"),
    ("托盘架（托盘放在架上，潜伏车钻底顶升）", "", "个", Q("托盘架"), None, None, "没查到公开价；方案一、二数量一样"),
    ("调度系统（RCS）和对接 WMS", "", "套", (1, 1, 0), "S8", "S9", ""),
    ("货梯对接（潜伏车自动乘梯、梯控）", "两栋各 1 台货梯", "台", (2, 2, 0), None, None, "没查到成交价；方案一、二都要"),
    ("地面导航标识、地面平整度处理", "二维码 / 反光板等，按厂家导航方式", "项", (1, 1, 0), None, None, "方案一还要进两层无尘车间组装区，范围更大"),
    ("电动搬运车（1.5 t 步行式，锂电）", "方案三人工送托盘、布卷", "台", Q("电动搬运车"), "S12", "S13", ""),
    ("物流台车（1200×1000，装料箱坐货梯）", ("方案三 %s 料箱推上楼" % LIFT_B) if ANY_LIFT else "方案三料箱走输送机，不用", "台", (0, 0, Q("料架 / 物流台车（装料箱）")[2]), "S14", "S15", ""),
    ("垂直输送机", VL_TXT, "台", (0, "=" + P["NVL"], "=" + P["NVL"]), "S10", "S11", "两条价格都不对口，必须询价"),
    ("垂直输送机楼板开洞（加固、防火封堵）", "", "处", (0, "=" + P["HOLES"], "=" + P["HOLES"]), None, None, "要结构复核"),
    ("天车轨道（吊在梁下）", "示意路线总长", "m", (0, "=" + P["RAIL"], "=" + P["RAIL"]), None, None, "没查到公开价"),
    ("天车小车", "每层 1 台（示意）", "台", (0, "=" + P["CARTS"], "=" + P["CARTS"]), None, None, "没查到公开价"),
    ("线头接料台", "每条组装线线头 1 个", "个", (0, "=" + P["STN"], "=" + P["STN"]), None, None, "没查到公开价"),
    ("天车控制系统和对接 WMS、垂直输送机", "", "套", (0, 1, 1), None, None, "没查到公开价"),
    ("天车避让挪灯", "装修公司做", "盏", (0, "=" + P["LAMPS"], "=" + P["LAMPS"]), None, None, "装修公司报价"),
    ("安装调试、培训、质保后维保", "", "项", (1, 1, 1), None, None, "按各自设备报"),
]
wsK.cell(1, 1, "三方案费用对比（元；设备只算查得到公开价的项，其余待询价；人工单列）").font = TITLE
wsK.cell(2, 1, "方案一 潜伏车：全部由潜伏车经货梯送，不装天车和垂直输送机。方案二 天车 + 潜伏车：料箱走天车，托盘、布卷由潜伏车送。"
               "方案三 天车：料箱走天车，托盘、布卷由人用电动搬运车送" + ("、%s 料箱由人推物流台车上楼。" % LIFT_B if ANY_LIFT else "。") +
               "单价取「价格出处」的低值、高值，三个方案都用同一档比。灰底 = 待询价，金额空着。").font = GREY
hdr = ["序号", "项目", "说明", "单位", "方案一 数量", "方案二 数量", "方案三 数量", "单价 低", "单价 高",
       "方案一 低", "方案一 高", "方案二 低", "方案二 高", "方案三 低", "方案三 高", "价格", "备注"]
head(wsK, 4, hdr, [5, 34, 30, 6, 9, 9, 9, 10, 10, 12, 12, 12, 12, 12, 12, 11, 36])
k0 = 5
for i, (nm, note, unit, qs, slo, shi, rem) in enumerate(ITEMS):
    r = k0 + i
    wsK.cell(r, 1, i + 1)
    wsK.cell(r, 2, nm)
    wsK.cell(r, 3, note)
    wsK.cell(r, 4, unit)
    for j, q in enumerate(qs):
        cell = wsK.cell(r, 5 + j, q)
        cell.number_format = NUM1 if unit == "m" else NUM0
        if isinstance(q, str) and q.startswith("="):
            cell.font = GREEN
    if slo:
        wsK.cell(r, 8, "=" + SROW[slo]).font = GREEN
        wsK.cell(r, 9, "=" + SROW[shi]).font = GREEN
        for j, qc in enumerate("EFG"):
            wsK.cell(r, 10 + 2 * j, "=%s%d*H%d" % (qc, r, r))
            wsK.cell(r, 11 + 2 * j, "=%s%d*I%d" % (qc, r, r))
        wsK.cell(r, 16, "计入（%s / %s）" % (slo, shi))
    else:
        wsK.cell(r, 16, "待询价")
        for c in range(8, 16):
            wsK.cell(r, c).fill = F_TBD
    for c in range(8, 16):
        wsK.cell(r, c).number_format = NUM0
    wsK.cell(r, 17, rem)
kT = k0 + len(ITEMS)
box(wsK, k0, kT - 1, 1, 17)
wsK.cell(kT, 2, "设备已知部分合计").font = BOLD
for c in range(10, 16):
    col = get_column_letter(c)
    cell = wsK.cell(kT, c, "=SUM(%s%d:%s%d)" % (col, k0, col, kT - 1))
    cell.font, cell.number_format, cell.fill = BOLD, NUM0, F_KEY
wsK.cell(kT + 1, 2, "待询价的项数")
for j, qc in enumerate("EFG"):
    wsK.cell(kT + 1, 10 + 2 * j, '=COUNTIFS(P%d:P%d,"待询价",%s%d:%s%d,">0")' % (k0, kT - 1, qc, k0, qc, kT - 1))
wsK.cell(kT + 2, 2, "搬运工每年人工（参数页填了工资才算）").font = BOLD
for j in range(3):
    f = '=IF(ISNUMBER(%s),%s*%s,"填工资")' % (P["WAGE"], QTY["搬运工人数"][j], P["WAGE"])
    wsK.cell(kT + 2, 10 + 2 * j, f).number_format = NUM0
    wsK.cell(kT + 2, 11 + 2 * j, f).number_format = NUM0
CMP = [
    ("方案二 − 方案一（设备已知部分）", "L", "M", "J", "K", "负数 = 方案二已知部分更便宜（少潜伏车、少料架，多垂直输送机）"),
    ("方案三 − 方案一（设备已知部分）", "N", "O", "J", "K", "负数 = 方案三已知部分更便宜（没有潜伏车）；方案三还要加天车全套和搬运工人工"),
    ("方案二 − 方案三（设备已知部分）", "L", "M", "N", "O", "方案二多花在潜伏车、调度、充电桩、托盘架上，换掉方案三的搬运工；两方案的天车一样"),
]
CMPROW = {}
for i, (nm, b1, b2, a1, a2, note) in enumerate(CMP):
    rr = kT + 3 + i
    wsK.cell(rr, 2, nm).font = BOLD
    wsK.cell(rr, 12, "=%s%d-%s%d" % (b1, kT, a1, kT)).number_format = NUM0
    wsK.cell(rr, 13, "=%s%d-%s%d" % (b2, kT, a2, kT)).number_format = NUM0
    wsK.cell(rr, 17, note)
    CMPROW[i] = ("'费用对比'!$L$%d" % rr, "'费用对比'!$M$%d" % rr)
for r in range(kT, kT + 3 + len(CMP)):
    for c in (2, 10, 11, 12, 13, 14, 15, 17):
        wsK.cell(r, c).border = BORDER
TOT = [("'费用对比'!$%s$%d" % (lo, kT), "'费用对比'!$%s$%d" % (hi, kT)) for lo, hi in (("J", "K"), ("L", "M"), ("N", "O"))]
LAB = "'费用对比'!$N$%d" % (kT + 2)

# ---------------------------------------------------------------- 结论
for col, w in zip("ABCDE", (30, 22, 24, 24, 64)):
    wsC.column_dimensions[col].width = w
wsC.cell(1, 1, "凯颜集团稔田厂区 楼上送料三方案成本对比").font = TITLE
wsC.cell(2, 1, "%s 出表。价格只用公开成交价 / 挂牌价（见「价格出处」），查不到的写待询价，不估价；潜伏车台数、搬运工人数是按「参数」页的假设算的。" % TODAY).font = GREY
head(wsC, 4, ["", SCH[0], SCH[1], SCH[2], "说明"])
wsC.cell(5, 1, "怎么送")
wsC.cell(5, 2, "料箱、托盘全部由潜伏车经货梯送到线头")
wsC.cell(5, 3, "料箱走天车；托盘、布卷由潜伏车送")
wsC.cell(5, 4, "料箱走天车；托盘、布卷由人用电动搬运车送")
wsC.cell(5, 5, TOTE_ROUTE)
OHTXT = '=TEXT(%s,"0")&" m 轨道、"&%s&" 台小车、"&%s&" 个接料台 / "&%s&" 台"' % (P["RAIL"], P["CARTS"], P["STN"], P["NVL"])
txt = lambda lo, hi: '=TEXT(%s/10000,"0.0")&"–"&TEXT(%s/10000,"0.0")' % (lo, hi)
CROWS = [
    ("潜伏车（台，含 1 台备用）", ["=" + QTY["潜伏车台数"][i] for i in range(3)], "按每天来料高值、一趟 15 分钟、忙七成算", NUM0),
    ("搬运工（人）", ["=" + QTY["搬运工人数"][i] for i in range(3)], "只算送托盘、布卷%s上楼的人；1F 装车、取箱点放箱的人三个方案都要，没算" % ("和推料箱台车" if ANY_LIFT else ""), NUM0),
    ("料架 / 物流台车 / 托盘架（个）", ['=%s&" / "&%s' % (QTY["料架 / 物流台车（装料箱）"][i], QTY["托盘架"][i]) for i in range(3)],
     "方案一、二是潜伏车料架，方案三是物流台车", None),
    ("天车 / 垂直输送机", ["无"] + [OHTXT] * 2, "", None),
    ("设备已知部分（万元，低–高）", [txt(*TOT[i]) for i in range(3)], "只含查得到公开价的项：潜伏车、充电桩、料架、调度系统、电动搬运车、物流台车、垂直输送机", None),
    ("待询价", ["托盘架、货梯对接、地面导航、安装", "同左 + 天车全套、楼板开洞、挪灯", "天车全套、楼板开洞、挪灯、安装"], "", None),
    ("每年人工（元）", ["0", "0", "=" + LAB], "方案三的搬运工；参数页填了每人每年人工成本才算", NUM0),
    ("货梯被送料占用（26栋 / 28栋，分钟/小时）", ['=TEXT(%s,"0")&" / "&TEXT(%s,"0")' % (LIFTROW["26"][i], LIFTROW["28"][i]) for i in range(3)],
     ("方案一所有料箱都坐货梯；方案二、三只有 %s 的料箱和托盘坐货梯（方案三是人推着坐）" % LIFT_B) if ANY_LIFT
     else "方案一所有料箱都坐货梯；方案二、三料箱走垂直输送机，只有托盘、布卷坐货梯", None),
]
for i, (nm, vals, note, fmt) in enumerate(CROWS):
    r = 6 + i
    wsC.cell(r, 1, nm)
    for j, v in enumerate(vals):
        v = int(v) if isinstance(v, str) and v.isdigit() else v
        cell = wsC.cell(r, 2 + j, v)
        if fmt:
            cell.number_format = fmt
        if isinstance(v, str) and v.startswith("="):
            cell.font = GREEN
    wsC.cell(r, 5, note)
cEnd = 6 + len(CROWS)
box(wsC, 5, cEnd - 1, 1, 5)
r = cEnd + 1
wsC.cell(r, 1, "两两比（设备已知部分，万元，按低值–高值）").font = BOLD
head(wsC, r + 1, ["比较", "差额", "", "", "怎么看"])
PAIRS = [
    ("方案二 − 方案一", CMPROW[0], "天车门槛：天车全套 + 楼板开洞 + 挪灯 超过这个差额的绝对值，方案二就比方案一贵"),
    ("方案三 − 方案一", CMPROW[1], "方案三省掉全部潜伏车，但要加天车全套和搬运工人工；天车 + 人工超过这个差额的绝对值，方案三就比方案一贵"),
    ("方案二 − 方案三", CMPROW[2], "两方案天车一样，差别 = 潜伏车那一套换搬运工：这笔钱够付几年人工，就是潜伏车回本的年数"),
]
for i, (nm, (lo, hi), how) in enumerate(PAIRS):
    rr = r + 2 + i
    wsC.cell(rr, 1, nm)
    c = wsC.cell(rr, 2, '=TEXT(%s/10000,"0.0")&" 至 "&TEXT(%s/10000,"0.0")' % (lo, hi))
    c.font = GREEN
    wsC.cell(rr, 5, how)
box(wsC, r + 2, r + 1 + len(PAIRS), 1, 5)
r = r + 2 + len(PAIRS)
# 12-04 起 1、2、3、5 条用公式拼（数字跟着参数页和布局数据变，原来是写死的 12-02 数字）
_wan = lambda lo, hi: 'TEXT(MIN(ABS(%s),ABS(%s))/10000,"0")&"–"&TEXT(MAX(ABS(%s),ABS(%s))/10000,"0")' % (lo, hi, lo, hi)
_t0 = lambda ref: 'TEXT(%s,"0")' % ref
_TRIP23 = ("'运量与台数'!$L$%d" % rT, "'运量与台数'!$M$%d" % rT)
TXT = [
    "怎么看（按默认参数）：",
    '="1. 方案二（天车 + 潜伏车）查得到价的设备比方案一（潜伏车）"&IF(%s<0,"便宜","贵")&"约 "&%s&" 万元，差在天车：天车全套 + 开洞 + 挪灯 低于这个数，方案二才不比方案一贵。天车没有公开价，要天车厂家报价才能定。"'
    % (CMPROW[0][1], _wan(*CMPROW[0])),
    '="2. 方案三（天车）设备最省，但楼上送托盘、布卷%s要约 "&%s&" 个人，每天坐货梯约 "&%s&"–"&%s&" 趟；潜伏车那一套（方案二比方案三多约 "&%s&" 万元）就是用来换掉这几个人的。"'
    % ("和推料箱台车" if ANY_LIFT else "", _t0(QTY["搬运工人数"][2]), _t0(_TRIP23[0]), _t0(_TRIP23[1]), _wan(*CMPROW[2])),
    '="3. 货梯被送料占用（每小时，分钟）：26栋 方案一约 "&%s&"、方案二 / 三约 "&%s&"；28栋 方案一约 "&%s&"、方案二 / 三约 "&%s&"。%s"'
    % (_t0(LIFTROW["26"][0]), _t0(LIFTROW["26"][1]), _t0(LIFTROW["28"][0]), _t0(LIFTROW["28"][1]),
       ("%s 没有垂直输送机，方案二、三的料箱也坐货梯，货梯坏了楼上停料。" % LIFT_B) if ANY_LIFT
       else "两栋都有垂直输送机，方案二、三的料箱不坐货梯，货梯只送托盘、布卷；方案一所有料箱都坐货梯，货梯坏了楼上停料。"),
    "4. 方案一潜伏车要进 28栋2F、26栋3F 两层无尘组装车间（门口要做物料缓冲间、车和料架要清洁，要品质确认）；方案二、三潜伏车 / 人只到包装车间、26栋2F%s，不进无尘组装区。" % ("和天车取箱点" if ANY_LIFT else ""),
    '="5. 方案二、三要装天车：天花吊轨道、挪 "&%s&" 盏灯、楼板开 "&%s&" 个洞（%s，结构复核）；方案一天花、楼板都不动。"' % (P["LAMPS"], P["HOLES"], HOLE_TXT or "无"),
    "要厂家确认 / 报价：潜伏车型号和载重（整托包材、大垫、布卷）、料架和托盘架尺寸及单价、一趟周期和台数、货梯对接方式和费用；天车全套报价（轨道、小车台数、接料台、控制）。",
    "没算：28栋3F 试产线的料（生产部统计里没有）；成品托下楼（现在是人拉地牛）；1F 去 26栋的路线（潜伏车走连廊还是室外，没核）；三个方案都要的 1F 装车、取箱点放箱的人工。",
]
for i, t in enumerate(TXT):
    c = wsC.cell(r + 1 + i, 1, t)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    wsC.merge_cells(start_row=r + 1 + i, start_column=1, end_row=r + 1 + i, end_column=5)
    wsC.row_dimensions[r + 1 + i].height = 18 if i == 0 else 34
    if i == 0:
        c.font = BOLD
for ws in (wsC, wsP, wsV, wsK, wsS):
    ws.sheet_view.showGridLines = False
wb.calculation.fullCalcOnLoad = True
wb.save(OUT)
print("saved", OUT, "rail", RAIL, "carts", CARTS, "stations", STATIONS, "VL", N_VL, "holes", HOLES, "asm heads", ASM, "tote via lift", TOTE_LIFT)
