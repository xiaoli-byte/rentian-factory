# -*- coding: utf-8 -*-
"""天车（空轨）市场价参考报价：按现行布局的数量，逐项用公开价格算低价 / 高价，和宇钧单价比（2026-12-08，用户「现在出一份市场价的报价」）。

内部用，不发厂家（里面有我方目标价）。
取价分三类，表里每一行都标出来：
  成交价  —— 政府采购中标 / 成交公告、信息价（打开核对过，出处见「价格出处」）
  挂牌价  —— 西域 ehsy.com 搜索列表页的西域价（2026-12-08 打开核对；页面没写含不含税，按含税用）
  估      —— 查不到公开价的部分（结构件、吊码、毛利率、安装人天数、工程师人天单价、运输），写明假设，低 / 高两档
整机（小车、轨道、接料台）没有同类成交价，按「部件挂牌价 + 结构件估价 + 组装人工」÷（1 − 厂家毛利率）算。
低价 = 国产部件 + 毛利 35%；高价 = 进口品牌部件 + 毛利 50%。

数量（现行布局，必选两层 28栋2F、26栋3F）：
  小车 6 台：每层平均 40 趟/时，按宇钧 PPT 的速度和取放时间在我方路线上算每层要 2.6 台 → 3 台（见对话 12-08 cycle 计算）
  轨道 128 m：按环线算（宇钧 12-07 方案这两层环线 64 + 64 m）；我方主干加支线的参考路线是 106 m，环线才不用道岔、多车不堵
  接料位 16（每条线 1 个），取箱点 2（每层 1 个），控制系统 1 套
出：搬迁采购/天车（空轨）市场价参考报价（现行布局）_<日期>.xlsx（本机 DLP：交付前另存明文）
用法：python -X utf8 模型/make_overhead_market_quote.py
"""
import datetime
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TODAY = datetime.date.today()
OUT = os.environ.get("RT_OUT") or os.path.join(ROOT, "搬迁采购", "天车（空轨）市场价参考报价（现行布局）_%s.xlsx" % TODAY.strftime("%Y%m%d"))
EHSY = "https://www.ehsy.com/search?k="

# ---------------------------------------------------------------- 价格出处（编号 → 类型, 名称规格, 价格, 单位, 日期, 链接或出处, 备注）
SRC = {
    "E1": ("挂牌价", "禾川 伺服电机 SV-X2MH040A-N2LA（400 W）", 846.72, "元/个", "访问 2026-12-08", EHSY + "禾川 伺服", "西域订货号 KWW802"),
    "E2": ("挂牌价", "三菱 伺服电机 HG-MR43B（400 W，带刹车）", 4199, "元/个", "访问 2026-12-08", EHSY + "伺服电机 400W", "JNG657"),
    "E3": ("挂牌价", "汇川 伺服驱动器 SV660NS2R8I", 1099, "元/个", "访问 2026-12-08", EHSY + "汇川 伺服", "JKQ183"),
    "E4": ("挂牌价", "三菱 伺服驱动器 MR-J4-70A（750 W）", 3399, "元/台", "访问 2026-12-08", EHSY + "伺服驱动器 400W", "RBJ824"),
    "E5": ("挂牌价", "MOTEC 行星减速机 APE60-040", 692.86, "元/台", "访问 2026-12-08", EHSY + "精密行星减速机 60", "UBL756"),
    "E6": ("挂牌价", "APEX 行星减速机 AB060-050-S2-P2", 5539, "元/个", "访问 2026-12-08", EHSY + "精密行星减速机 60", "MAY017"),
    "E7": ("挂牌价", "三菱 PLC FX3G-40MR/DS", 1999, "元/个", "访问 2026-12-08", EHSY + "PLC CPU1214C", "JMZ006"),
    "E8": ("挂牌价", "西门子 S7-1200 CPU1214C 6ES7214-1AG40-0XB0", 3599, "元/件", "访问 2026-12-08", EHSY + "PLC CPU1214C", "ARG043"),
    "E9": ("挂牌价", "海康机器人 工业读码器 MV-IDB005EX-05WU", 1299, "元/台", "访问 2026-12-08", EHSY + "读码器", "QDV638"),
    "E10": ("挂牌价", "倍加福 测距传感器 OMR50M-R1000-SSI-V1V1B", 7899, "元/个", "访问 2026-12-08", EHSY + "激光测距传感器", "QJB642"),
    "E11": ("挂牌价", "松下 对射型光电传感器 CX-441", 139, "元/个", "访问 2026-12-08", EHSY + "光电开关", "HBP962"),
    "E12": ("挂牌价", "IFM 光电开关 OJ5126", 1291.66, "元/个", "访问 2026-12-08", EHSY + "光电开关", "HTJ161"),
    "E13": ("挂牌价", "TP-LINK 工业级无线客户端 TL-CPE1300D", 999, "元/台", "访问 2026-12-08", EHSY + "工业无线AP", "JBC970"),
    "E14": ("挂牌价", "华为 无线AP AirEngine5762-12", 1579, "元/台", "访问 2026-12-08", EHSY + "工业无线AP", "JJS830"),
    "E15": ("挂牌价", "攻城虎 双臂滑触线集电器 3PN-60A", 231.88, "元/个", "访问 2026-12-08", EHSY + "滑触线", "JRF152"),
    "E16": ("挂牌价", "鼎成 滑触线集电器 HJD-1600A", 611.06, "元/个", "访问 2026-12-08", EHSY + "滑触线", "NJX384"),
    "E17": ("挂牌价", "RM增广 双爪微型夹爪 RM-MGBD-11-14-L-A0028-ITG", 3042, "元/个", "访问 2026-12-08", EHSY + "电动夹爪", "NYN306；微型夹爪，借作电动夹爪价"),
    "E18": ("挂牌价", "RM增广 伺服夹爪 RM-GB-17-60-2-1-S0028", 4920, "元/个", "访问 2026-12-08", EHSY + "电动夹爪", "NYN332"),
    "E19": ("挂牌价", "扬州金特尔 滑触线 HXPNR-H-1250A，一根 6 米", 632.50, "元/根", "访问 2026-12-08", EHSY + "滑触线", "NBS279；折 105.4 元/米"),
    "E20": ("挂牌价", "松下 滑触线 5P 600V 90A，80 米/卷", 36866.67, "元/卷", "访问 2026-12-08", EHSY + "滑触线", "NGG189；折 460.8 元/米"),
    "E21": ("挂牌价", "上隆 铝型材 H62080，1 米", 104.9, "元/根", "访问 2026-12-08", EHSY + "铝型材 4080", "GQK494"),
    "E22": ("挂牌价", "上隆 铝型材 F88080，1 米", 348.9, "元/根", "访问 2026-12-08", EHSY + "铝型材 4080", "GQK505"),
    "E23": ("挂牌价", "上隆 铝型材 F64040，1 米", 83.9, "元/根", "访问 2026-12-08", EHSY + "铝型材 4040", "GQK495"),
    "E24": ("挂牌价", "上隆 铝型材 A84040，1 米", 115.9, "元/根", "访问 2026-12-08", EHSY + "铝型材 4040", "GQK501"),
    "E25": ("挂牌价", "典点扣 全牙螺杆 M12×3000 4.8 级 镀锌，10 根/捆", 293.89, "元/捆", "访问 2026-12-08", EHSY + "全牙螺杆", "GQU488；折 29.39 元/根"),
    "E26": ("挂牌价", "典点扣 全牙螺杆 M12×3000 8.8 级 镀锌，10 根/捆", 410.59, "元/捆", "访问 2026-12-08", EHSY + "全牙螺杆", "GQU482；折 41.06 元/根"),
    "E27": ("挂牌价", "友凡 17 寸工控一体机 SK-YF17J1800XY", 2599, "元/台", "访问 2026-12-08", EHSY + "工控一体机", "QIK376"),
    "E28": ("挂牌价", "友凡 13.3 寸工控一体机 SK-YF133J1800XY", 3299, "元/台", "访问 2026-12-08", EHSY + "工控一体机", "XBU649"),
    "E29": ("挂牌价", "华为坤灵 无线AP AP361", 559, "元/台", "访问 2026-12-08", EHSY + "工业无线AP", "YJO577"),
    "P1": ("成交价", "中国医学科学院血液病医院 智能轨道物流传输系统运载小车 13 台（天津智联锐科）", 499850, "元（13 台）", "2026-09-24",
           "https://www.chinablood.com.cn/jyb/social_announcement/12523.html", "折 38,450 元/台；医院轻载小车，不带升降夹具"),
    "P2a": ("成交价", "AGV 拣选机器人配套物流调度控制系统软件（广东开放大学）", 80000, "元/套", "2023-11-03",
            "https://www.eebidding.com/f/view-6-0b874f8af41f44a39368d0f32f863787.html", "调度系统低值（price_潜伏车与天车对比.md）"),
    "P2b": ("成交价", "机器人调度系统 海康 RCS-2000（喀什大学）", 158000, "元/套", "2024-07-03",
            "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202407/t20240703_22539550.htm", "调度系统高值"),
    "P3": ("成交价", "动力辊筒输送线，依瑾，L≈3 m、W≈0.6 m，承载 > 50 kg", 10000, "元", "2024-09-05",
           "http://www.ccgp.gov.cn/cggg/dfgg/gzgg/202409/t20240905_23092802.htm", "折约 3,333 元/米（price_仓储机器人.md）"),
    "P4": ("成交价", "靠边辊筒机，有效长 2,400、宽 800（饶河）", 20652, "元/台", "2025-06-25",
           "http://www.ccgp.gov.cn/cggg/dfgg/cjgg/202506/t20250625_24844962.htm", "折约 8,605 元/米"),
    "P5": ("信息价", "广州 劳务日工资：机械工 290–335、电工 270–335", 335, "元/工日（高值）", "2026 年 9 月",
           "http://zfcj.gz.gov.cn/attachment/8/8097/8097828/11051779.pdf", "穗建造价〔2026〕83 号附件 2；税前（price_搬迁电气.md）"),
    "P6": ("成交价", "云南消防应急物资智能仓：安装调试费 480,000 元，全项目约 749 万元", 480000, "元", "2026-02-11",
           "http://www.ccgp.gov.cn/cggg/zygg/zbgg/202602/t20260211_26171484.htm", "安装调试约占 6.4%，只作对照"),
}
P = lambda k: SRC[k][2]

M_LO, M_HI = 0.35, 0.50          # 厂家毛利率（设计摊销、质保、管理、利润），估
W_LO, W_HI = 270, 335            # 工人工日单价（P5）
ENG_LO, ENG_HI = 800, 1500       # 调试工程师人天单价（含食宿差旅），估：没查到成交价
TRAVEL_LO, TRAVEL_HI = 200, 300  # 外地工人食宿差旅（元/人天），估

N_CART, RAIL_M, N_ST, N_PICK = 6, 128, 16, 2
RAIL_REF = 105.7


def price(cost_lo, cost_hi):
    return cost_lo / (1 - M_LO), cost_hi / (1 - M_HI)


# ---------------------------------------------------------------- 小车：部件
CART = [
    # 名称, 数量, 低价出处或值, 高价出处或值, 说明
    ("行走伺服电机 400 W", 1, "E1", "E2", ""),
    ("行走伺服驱动器", 1, "E3", "E4", ""),
    ("行走减速机", 1, "E5", "E6", ""),
    ("升降伺服电机 400 W（带刹车）", 1, "E1", "E2", "低价那款不带刹车，刹车另含在结构件估价里"),
    ("升降伺服驱动器", 1, "E3", "E4", ""),
    ("升降减速机", 1, "E5", "E6", ""),
    ("PLC / 控制器", 1, "E7", "E8", ""),
    ("定位读头（读码定位或激光测距）", 1, "E9", "E10", "±5 mm 定位"),
    ("光电传感器（到位、防撞、有无箱）", 8, "E11", "E12", "数量估"),
    ("无线通讯客户端", 1, "E13", "E14", "高价借用华为 AP 价"),
    ("滑触线集电器", 1, "E15", "E16", ""),
    ("夹具驱动（电动夹爪）", 1, "E17", "E18", "借用电动夹爪价"),
    ("结构件、行走轮、升降钢丝带和卷筒、电控箱、线缆", 1, 6000, 15000, "估：没有挂牌价"),
]


def val(x):
    return P(x) if isinstance(x, str) else x


cart_rows = [(n, q, val(a), val(b), a if isinstance(a, str) else "估", b if isinstance(b, str) else "估", note) for n, q, a, b, note in CART]
cart_mat = (sum(q * a for _, q, a, _, _, _, _ in cart_rows), sum(q * b for _, q, _, b, _, _, _ in cart_rows))
CART_ASM = (8, 12)               # 组装调试人天，估
cart_cost = (cart_mat[0] + CART_ASM[0] * W_LO, cart_mat[1] + CART_ASM[1] * W_HI)
cart_price = price(*cart_cost)

# ---------------------------------------------------------------- 轨道：每米
HANG = 1.8                       # 吊点间距 m（600 的倍数）
BRACKET = (50, 100)              # 每个吊点的吊码、锚栓、连接件，估
RAIL = [
    ("铝合金轨道型材", 1, "E21", "E22", "借 4080 / 8080 工业型材每米价代定制轨道型材"),
    ("滑触线（3 极）", 1, 632.50 / 6, 36866.67 / 80, "E19 折每米 / E20 折每米"),
    ("吊杆 M12（每 %.1f m 1 根）" % HANG, 1 / HANG, 293.89 / 10, 410.59 / 10, "E25 / E26 折每根"),
    ("吊码、锚栓、连接件（每 %.1f m 1 套）" % HANG, 1 / HANG, BRACKET[0], BRACKET[1], "估"),
]
RAIL = [(n, q, val(a), val(b), note) for n, q, a, b, note in RAIL]
rail_mat = (sum(q * a for _, q, a, _, _ in RAIL), sum(q * b for _, q, _, b, _ in RAIL))
BEND = (0.15, 0.20)              # 弯轨、接头、端头另加，估
rail_cost = (rail_mat[0] * (1 + BEND[0]), rail_mat[1] * (1 + BEND[1]))
rail_price = price(*rail_cost)

# ---------------------------------------------------------------- 线头接料台：每个
TABLE = [
    ("铝型材框架 4040（约 8 m）", 8, "E23", "E24", ""),
    ("台面板", 1, 200, 400, "估"),
    ("光电传感器（到位、有无箱）", 2, "E11", "E12", ""),
    ("定位导向块", 1, 100, 300, "估"),
    ("接线盒、端子、线缆", 1, 300, 600, "估"),
]
table_rows = [(n, q, val(a), val(b), note) for n, q, a, b, note in TABLE]
table_mat = (sum(q * a for _, q, a, _, _ in table_rows), sum(q * b for _, q, _, b, _ in table_rows))
TABLE_ASM = (1, 2)
table_cost = (table_mat[0] + TABLE_ASM[0] * W_LO, table_mat[1] + TABLE_ASM[1] * W_HI)
table_price = price(*table_cost)

# 取箱点：按 2.4 m 料箱辊筒线（满箱出、空箱回的缓冲），P3 每米价 ~ P4 整台
pick_price = (P("P3") / 3 * 2.4, P("P4"))

# 控制系统：调度软件 + 每层 1 台工控一体机 + 每层 3 台 AP
ctrl_price = (P("P2a") + 2 * P("E27") + 6 * P("E29"), P("P2b") + 2 * P("E28") + 6 * P("E14"))

# ---------------------------------------------------------------- 安装调试
INST_RATE = (2.5, 3.5)           # 轨道安装 m/人天（含打吊点、吊杆、轨道、滑触线），估；低价用快的
rail_days = (RAIL_M / INST_RATE[1], RAIL_M / INST_RATE[0])
st_days = (N_ST + N_PICK) * 0.5
cart_days = N_CART * 1.0
work_days = (rail_days[0] + st_days + cart_days, rail_days[1] + st_days + cart_days)
ENG_DAYS = (2 * 20, 2 * 30)      # 现场调试、联调（含 WMS、垂直输送机），估
inst_price = (work_days[0] * (W_LO + TRAVEL_LO) + ENG_DAYS[0] * ENG_LO,
              work_days[1] * (W_HI + TRAVEL_HI) + ENG_DAYS[1] * ENG_HI)
TRANSPORT = (5000, 15000)        # 合肥 → 深圳，估

# ---------------------------------------------------------------- 汇总行：项目, 数量, 单位, 单价低, 单价高, 依据, 宇钧单价（未税）, 宇钧说明
YJ_K = 1.15 * 1.13 * 3480000 / 3868286.63      # 宇钧：未税单价 × 管理费利润 15% × 税 13% × 最终九折 → 实付含税
LINES = [
    ("运载小车", N_CART, "台", cart_price[0], cart_price[1], "部件挂牌价 + 结构件估价 + 组装 → ÷（1 − 毛利）；见「小车构成」。对照：医院轨道小车成交价 38,450 元/台（P1）",
     166000, "宇钧 OTS-812-001"),
    ("轨道（含吊杆、吊装件、滑触线）", RAIL_M, "m", rail_price[0], rail_price[1], "型材、滑触线、吊杆挂牌价 + 吊码估价 + 弯轨 15–20% → ÷（1 − 毛利）；见「轨道和接料台」",
     1450, "宇钧 运输轨道"),
    ("线头接料台（带到位检测、定位）", N_ST, "个", table_price[0], table_price[1], "型材、光电挂牌价 + 估价 → ÷（1 − 毛利）；见「轨道和接料台」",
     20500, "宇钧 2.2 m 接驳滚筒线 20,000 + 上下料点 500"),
    ("取箱点（2.4 m 料箱辊筒线）", N_PICK, "处", pick_price[0], pick_price[1], "动力辊筒线成交价每米 3,333（P3）× 2.4 m ~ 2.4 m 靠边辊筒机成交价（P4）",
     25500, "宇钧 2400×800 接驳滚筒线 25,000 + 上下料点 500"),
    ("中央控制系统（调度软件、操作终端、无线网络、接口）", 1, "套", ctrl_price[0], ctrl_price[1], "调度系统成交价 8–15.8 万（P2a / P2b）+ 工控一体机 2 台 + AP 6 台挂牌价",
     320000, "宇钧 OTS-800-001"),
    ("包装运输", 1, "项", TRANSPORT[0], TRANSPORT[1], "估", 40000, "宇钧 包装 + 运输"),
    ("安装、调试、培训", 1, "项", inst_price[0], inst_price[1], "工人按广州信息价工日（P5）+ 食宿估价；工程师人天单价估；见「安装调试」",
     434000 * 2 / 3, "宇钧现场服务 434,000 按三层报，两层按 2/3"),
]


# ---------------------------------------------------------------- Excel
FONT = "微软雅黑"
f_n = Font(name=FONT, size=10)
f_b = Font(name=FONT, size=10, bold=True)
f_t = Font(name=FONT, size=14, bold=True)
f_s = Font(name=FONT, size=9, color="555555")
f_red = Font(name=FONT, size=10, bold=True, color="B42318")
fill_h = PatternFill("solid", fgColor="E8EAED")
fill_sec = PatternFill("solid", fgColor="F3F4F6")
fill_est = PatternFill("solid", fgColor="FFF2B3")
fill_tot = PatternFill("solid", fgColor="E2EFDA")
thin = Side(style="thin", color="C9CCD1")
bd = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")
num = Alignment(horizontal="right", vertical="top")
NF = "#,##0"
wb = Workbook()


def sheet(title, widths, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[CL(i)].width = w
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


def title(ws, text, sub, ncol):
    ws.cell(row=1, column=1, value=text).font = f_t
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    c = ws.cell(row=2, column=1, value=sub)
    c.font, c.alignment = f_s, wrap
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)
    ws.row_dimensions[2].height = 48


def header(ws, r, names):
    for i, n in enumerate(names, 1):
        c = ws.cell(row=r, column=i, value=n)
        c.font, c.fill, c.border = f_b, fill_h, bd
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[r].height = 32


def put(ws, r, vals, fill=None, bold=False, height=None):
    for i, v in enumerate(vals, 1):
        c = ws.cell(row=r, column=i, value=v)
        c.font, c.border = (f_b if bold else f_n), bd
        if isinstance(v, (int, float)):
            c.number_format, c.alignment = NF, num
        else:
            c.alignment = wrap
        if fill:
            c.fill = fill
    if height:
        ws.row_dimensions[r].height = height


def hgt(*t, per=30):
    return max(20, 15 * max(len(str(x or "")) // per + 1 for x in t))


def build():
    tot_lo = sum(q * a for _, q, _, a, _, _, _, _ in LINES)
    tot_hi = sum(q * b for _, q, _, _, b, _, _, _ in LINES)
    yj = sum(q * y for _, q, _, _, _, _, y, _ in LINES)
    yj_paid = yj * YJ_K

    # 1. 汇总
    ws = sheet("报价汇总", [30, 7, 6, 12, 12, 13, 13, 13, 15, 52], first=True)
    title(ws, "天车（空轨）市场价参考报价 —— 现行布局 28栋2F、26栋3F（内部用，不发厂家）",
          "日期 %s。含税价，元。低价 = 国产部件 + 厂家毛利 %d%%；高价 = 进口品牌部件 + 厂家毛利 %d%%。小车、轨道、接料台查不到同类整机成交价，按部件挂牌价拼成本再加毛利；"
          "黄底 = 估（没有公开价，写明假设）。宇钧一栏 = 宇钧 12-08 报价的未税单价 × 现行数量。不含：维修站、26栋2F、垂直输送机、楼板开洞、挪灯、吊顶配合。"
          % (TODAY.isoformat(), round(M_LO * 100), round(M_HI * 100)), 10)
    header(ws, 4, ["项目", "数量", "单位", "市场单价 低", "市场单价 高", "市场合价 低", "市场合价 高", "宇钧未税单价", "宇钧未税合价", "依据"])
    r = 5
    for name, q, u, lo, hi, basis, y, ynote in LINES:
        est = basis.startswith("估") or "估" in basis
        put(ws, r, [name, q, u, round(lo), round(hi), round(q * lo), round(q * hi), round(y), round(q * y), basis + "。宇钧：" + ynote],
            height=hgt(basis + ynote, per=46))
        if basis == "估":
            for i in (4, 5, 6, 7):
                ws.cell(row=r, column=i).fill = fill_est
        r += 1
    put(ws, r, ["合计（含税）", "", "", "", "", round(tot_lo), round(tot_hi), "", round(yj), "宇钧一栏是未税、不含管理费利润"], fill=fill_tot, bold=True)
    r += 1
    put(ws, r, ["宇钧同口径实付（含税）", "", "", "", "", "", "", "", round(yj_paid),
                "= 未税合价 ×（1 + 管理费 8% + 利润 7%）× 1.13 × 最终九折（3,480,000 ÷ 3,868,286.63）"], bold=True, height=32)
    ws.cell(row=r, column=9).font = f_red
    r += 2
    for t in [
        "市场价合计约 %.0f–%.0f 万元（含税），中间值约 %.0f 万元；宇钧单价套现行数量、按它的算法实付约 %.0f 万元，是市场价中间值的 %.1f 倍。"
        % (tot_lo / 1e4, tot_hi / 1e4, (tot_lo + tot_hi) / 2e4, yj_paid / 1e4, yj_paid / ((tot_lo + tot_hi) / 2)),
        "差得最多的：小车（宇钧 16.6 万/台，市场 %.1f–%.1f 万）、线头放箱位（宇钧按 2.2 m 滚筒线 2 万/个，简易接料台 %.2f–%.2f 万/个）、控制系统（宇钧 32 万，市场 %.1f–%.1f 万）、现场服务（宇钧两层约 28.9 万，市场 %.1f–%.1f 万）。"
        % (cart_price[0] / 1e4, cart_price[1] / 1e4, table_price[0] / 1e4, table_price[1] / 1e4, ctrl_price[0] / 1e4, ctrl_price[1] / 1e4,
           inst_price[0] / 1e4, inst_price[1] / 1e4),
        "轨道每米宇钧 1,450 元，市场 %d–%d 元，在范围内。" % (rail_price[0], rail_price[1]),
        "数量：小车 6 台 = 每层 3 台（每层平均 40 趟/时，按宇钧自己的速度和取放时间在我方路线上算要 2.6 台）；轨道按环线 %d m（我方主干加支线参考路线 %.0f m，用它要加道岔）。"
        % (RAIL_M, RAIL_REF),
        "这不是成交价：整机没有公开成交价，结构件、毛利率、安装人天和工程师单价是估的，范围宽。用来定谈判目标和比较几家报价，不能当合同价。",
    ]:
        c = ws.cell(row=r, column=1, value=t)
        c.font, c.alignment = f_n, wrap
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=10)
        ws.row_dimensions[r].height = hgt(t, per=150)
        r += 1
    ws.freeze_panes = "B5"

    # 2. 小车构成
    ws = sheet("小车构成", [40, 7, 12, 12, 9, 9, 12, 12, 34])
    title(ws, "运载小车（每台）成本构成", "部件按西域挂牌价，低价取国产 / 便宜型号，高价取进口品牌；结构件没有挂牌价，按估价。", 9)
    header(ws, 4, ["部件", "数量", "单价 低", "单价 高", "出处 低", "出处 高", "小计 低", "小计 高", "说明"])
    r = 5
    for n, q, a, b, sa, sb, note in cart_rows:
        put(ws, r, [n, q, round(a, 2), round(b, 2), sa, sb, round(q * a), round(q * b), note], fill=fill_est if sa == "估" else None)
        r += 1
    for lab, lo, hi in [("部件和结构件合计", cart_mat[0], cart_mat[1]),
                        ("组装调试（%d–%d 人天 × 工日 %d–%d，P5）" % (CART_ASM[0], CART_ASM[1], W_LO, W_HI), CART_ASM[0] * W_LO, CART_ASM[1] * W_HI),
                        ("成本", cart_cost[0], cart_cost[1]),
                        ("厂家售价 = 成本 ÷（1 − 毛利 %d%% / %d%%）" % (M_LO * 100, M_HI * 100), cart_price[0], cart_price[1])]:
        put(ws, r, [lab, "", "", "", "", "", round(lo), round(hi), ""], bold=True, fill=fill_tot if "售价" in lab else None)
        r += 1
    r += 1
    put(ws, r, ["对照：医院轨道小车成交价（P1）", "", "", "", "", "", 38450, 38450, "轻载、不带升降夹具，只能当下限"])
    r += 1
    put(ws, r, ["对照：宇钧报价（未税）", "", "", "", "", "", 166000, 166000, "含税、加管理费利润后约 %.1f 万" % (166000 * YJ_K / 1e4)])

    # 3. 轨道和接料台
    ws = sheet("轨道和接料台", [40, 9, 12, 12, 12, 12, 40])
    title(ws, "轨道（每米）和线头接料台（每个）成本构成", "挂牌价见「价格出处」；黄底 = 估。", 7)
    header(ws, 4, ["项目", "数量", "单价 低", "单价 高", "小计 低", "小计 高", "说明"])
    r = 5
    section = lambda t: (ws.cell(row=r, column=1, value=t), setattr(ws.cell(row=r, column=1), "font", f_b))
    section("轨道，每米")
    r += 1
    for n, q, a, b, note in RAIL:
        put(ws, r, [n, round(q, 3), round(a, 2), round(b, 2), round(q * a, 1), round(q * b, 1), note], fill=fill_est if note == "估" else None)
        r += 1
    for lab, lo, hi in [("材料", rail_mat[0], rail_mat[1]), ("加弯轨、接头、端头 %d%% / %d%%（估）" % (BEND[0] * 100, BEND[1] * 100), rail_cost[0], rail_cost[1]),
                        ("厂家售价（÷（1 − 毛利））", rail_price[0], rail_price[1])]:
        put(ws, r, [lab, "", "", "", round(lo), round(hi), ""], bold=True, fill=fill_tot if "售价" in lab else None)
        r += 1
    put(ws, r, ["对照：宇钧（未税，含吊装支架）", "", "", "", 1450, 1450, "安装另在现场服务里"])
    r += 2
    section("线头接料台，每个（约 700 × 650，带到位检测、定位）")
    r += 1
    for n, q, a, b, note in table_rows:
        put(ws, r, [n, q, round(a, 2), round(b, 2), round(q * a), round(q * b), note], fill=fill_est if note == "估" else None)
        r += 1
    for lab, lo, hi in [("材料", table_mat[0], table_mat[1]),
                        ("组装（%d–%d 人天）" % TABLE_ASM, TABLE_ASM[0] * W_LO, TABLE_ASM[1] * W_HI),
                        ("厂家售价（÷（1 − 毛利））", table_price[0], table_price[1])]:
        put(ws, r, [lab, "", "", "", round(lo), round(hi), ""], bold=True, fill=fill_tot if "售价" in lab else None)
        r += 1
    put(ws, r, ["对照：若线头要 2.2 m 动力滚筒线", "", "", "", round(P("P3") / 3 * 2.2), round(P("P4") / 2.4 * 2.2), "按 P3 每米价 ~ P4 每米价折 2.2 m；宇钧 20,000"])

    # 4. 安装调试
    ws = sheet("安装调试", [44, 12, 12, 12, 12, 40])
    title(ws, "安装、调试、培训", "工人工日单价按广州信息价（P5）；食宿差旅、工程师人天单价、安装速度是估的。对照：云南消防智能仓安装调试费约占合同 6.4%（P6）。", 6)
    header(ws, 4, ["项目", "人天 低", "人天 高", "金额 低", "金额 高", "说明"])
    r = 5
    rows = [
        ("轨道安装（%d m，每人天 %.1f–%.1f m，含打吊点、吊杆、轨道、滑触线）" % (RAIL_M, INST_RATE[1], INST_RATE[0]), rail_days[0], rail_days[1],
         rail_days[0] * (W_LO + TRAVEL_LO), rail_days[1] * (W_HI + TRAVEL_HI), "工日 %d–%d + 食宿 %d–%d（估）" % (W_LO, W_HI, TRAVEL_LO, TRAVEL_HI)),
        ("接料台、取箱点安装（%d 个 × 0.5 人天）" % (N_ST + N_PICK), st_days, st_days, st_days * (W_LO + TRAVEL_LO), st_days * (W_HI + TRAVEL_HI), "同上"),
        ("小车上轨（%d 台 × 1 人天）" % N_CART, cart_days, cart_days, cart_days * (W_LO + TRAVEL_LO), cart_days * (W_HI + TRAVEL_HI), "同上"),
        ("现场调试、联调（WMS、垂直输送机）、培训：2 人", ENG_DAYS[0], ENG_DAYS[1], ENG_DAYS[0] * ENG_LO, ENG_DAYS[1] * ENG_HI,
         "工程师人天 %d–%d 元（含食宿差旅，估：没查到成交价）" % (ENG_LO, ENG_HI)),
    ]
    for n, d0, d1, a, b, note in rows:
        put(ws, r, [n, round(d0, 1), round(d1, 1), round(a), round(b), note], fill=fill_est, height=hgt(n, note, per=38))
        r += 1
    put(ws, r, ["合计", round(work_days[0] + ENG_DAYS[0], 1), round(work_days[1] + ENG_DAYS[1], 1), round(inst_price[0]), round(inst_price[1]), ""], bold=True, fill=fill_tot)
    r += 1
    put(ws, r, ["对照：宇钧现场服务（三层，未税）", 260, 260, 434000, 434000, "技术 5 人 × 40 天 × 1,500；调试 2 人 × 30 天 × 2,000；交通 14,000"])

    # 5. 价格出处
    ws = sheet("价格出处", [7, 9, 52, 12, 14, 16, 60, 30])
    title(ws, "价格出处", "成交价、信息价打开公告核对过；挂牌价是西域搜索列表页的西域价（2026-12-08 打开，页面没写含不含税，按含税用）。", 8)
    header(ws, 4, ["编号", "类型", "名称 / 规格", "价格", "单位", "日期", "链接", "备注"])
    r = 5
    for k, (typ, n, p, u, d, url, note) in SRC.items():
        put(ws, r, [k, typ, n, p, u, d, url, note], height=hgt(n, url, per=44))
        r += 1

    # 6. 假设
    ws = sheet("估价假设", [36, 20, 70])
    title(ws, "估价假设（黄底项的来历）", "这些没有公开价，按常见做法估，范围放宽；拿到几家厂家报价后用实际数替换。", 3)
    header(ws, 4, ["项目", "取值（低 / 高）", "说明"])
    r = 5
    for row in [
        ("厂家毛利率", "%d%% / %d%%" % (M_LO * 100, M_HI * 100), "非标自动化设备含设计摊销、质保、管理、利润；售价 = 成本 ÷（1 − 毛利率）"),
        ("小车结构件等", "6,000 / 15,000 元/台", "车架、行走轮、升降钢丝带和卷筒、电控箱、线缆，西域没有对应挂牌价"),
        ("小车组装调试", "%d / %d 人天" % CART_ASM, "厂内组装和单机调试"),
        ("轨道吊码、锚栓", "%d / %d 元/吊点" % BRACKET, "吊点间距 %.1f m（吊顶分格 600 的倍数）" % HANG),
        ("弯轨、接头、端头", "+%d%% / +%d%%" % (BEND[0] * 100, BEND[1] * 100), "环线四角 R1000 弯轨"),
        ("接料台面板、定位块、接线盒", "600 / 1,300 元", "合计"),
        ("轨道安装速度", "%.1f / %.1f m/人天" % (INST_RATE[1], INST_RATE[0]), "含打吊点、装吊杆、轨道、滑触线；吊顶封板前施工"),
        ("外地工人食宿差旅", "%d / %d 元/人天" % (TRAVEL_LO, TRAVEL_HI), ""),
        ("调试工程师人天", "%d / %d 元（含食宿差旅）" % (ENG_LO, ENG_HI), "没查到成交价；高值和宇钧技术人员单价相同"),
        ("调试人天", "%d / %d" % ENG_DAYS, "2 人 × 20–30 天，含和 WMS、垂直输送机联调、培训"),
        ("包装运输", "5,000 / 15,000 元", "合肥 → 深圳"),
        ("小车台数", "6 台（每层 3）", "每层平均 40 趟/时；按宇钧 PPT 的速度（直线 0.8 m/s、弯道 0.3 m/s）和取放时间（取满 30 s、空满置换 50 s、下空 30 s）、利用率 80%，在我方路线上算每层 2.6 台"),
        ("轨道长度", "%d m" % RAIL_M, "按环线（宇钧 12-07 方案这两层 64 + 64 m）；我方主干加支线参考路线 %.0f m，用它要加道岔" % RAIL_REF),
    ]:
        put(ws, r, list(row), fill=fill_est, height=hgt(row[2], per=60))
        r += 1

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp.xlsx"
    wb.save(tmp)
    os.replace(tmp, OUT)
    return tot_lo, tot_hi, yj, yj_paid


if __name__ == "__main__":
    lo, hi, yj, paid = build()
    print(OUT)
    print("小车 材料 %.0f–%.0f 售价 %.0f–%.0f；轨道 %.0f–%.0f 元/m；接料台 %.0f–%.0f；取箱点 %.0f–%.0f；控制 %.0f–%.0f；安装 %.0f–%.0f（工人 %.0f–%.0f 人天）"
          % (cart_mat + cart_price + rail_price + table_price + pick_price + ctrl_price + inst_price + work_days))
    print("市场价合计 %.0f–%.0f 含税；宇钧同口径未税 %.0f，实付 %.0f" % (lo, hi, yj, paid))
    for name, q, u, a, b, *_ in LINES:
        print("  %s %s%s：%.0f–%.0f → %.0f–%.0f" % (name, q, u, a, b, q * a, q * b))
