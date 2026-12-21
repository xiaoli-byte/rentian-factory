# -*- coding: utf-8 -*-
"""箱式仓储机器人系统方案询价单（28栋1F 智能仓储 + 26栋→28栋 料箱转运）：给机器人厂家出方案、报价用（2026-12-21）。

起因：用户 12-21「给我一份方案询价单，我要让极智嘉报价」。此前只有一家报过价，而且是按旧口径报的
（一期 2,034 箱位、22 套机台输送线、7 台车过连廊），和现行布局对不上（12-17 核对过）。这份按现行布局写，换一家也能用。
写法同 make_rfq_overhead.py / make_rfq_crane26.py：给厂家看的不写内部坐标（lx / ly）、不写内部讨论、不写内部参考价和别家的报价；
报价栏留空由厂家填；正文不点名别的品牌，参考布置只写车身、巷道、取箱高度这些尺寸。收件厂家只出现在「致」一栏，RT_VENDOR 可改。
12-17 核对上一份报价时发现的问题，这里直接写成报价要求：软件按套不按人天；人工只列一次、要人天明细；非标输送线拆到部件；
机台侧不带提升机的做法单报；服务器写明每台用途；数量按现行布局。

数从哪来（不写死）：
  模型/_wms_layout_data.py（仓储系统布局导出）：箱位、货架排 / 层、机器人和 AMR 台数（我方仿真暂定）、工作站、入库输送线、连廊输送线、
    注塑机位、AMR 环线和车道、防静电房、物料分区
  模型/make_cad_dxf.py：HEIGHTS（装修公司实测的楼板底、梁底）；用 RT_CAD_ONLY 单出 28栋1F、26栋1F 两张现行平面布置图
作业量：注塑满箱 = 机位数 × 3600 ÷（每箱 20 模 × 平均 35 秒一模），是仿真里的假设；出库取箱 62 / 79 / 100 箱/时是 11 月按金蝶 9–10 月单据折算的
  （同 make_rfq_procurement.py 2 号表）；楼上要料每层 400 标准箱 / 天、每天送 10 小时是生产部《物料周转统计（261201)》（同 make_rfq_overhead.py）。

出：搬迁采购/箱式仓储机器人方案询价_<日期>/ 下
    箱式仓储机器人方案询价单_<日期>.xlsx
    稔田28栋1F平面布置图_<日期>.dxf、稔田26栋1F平面布置图_<日期>.dxf
    平面布置_28栋1F_<日期>.png、平面布置_26栋1F_<日期>.png（微信里直接看）
12-21 合并 github/main 后：出图脚本把 26栋1F 的「百万级洁净区」改叫「注塑防尘区」（空调沿用匠芯），这里的说法跟着图改成防尘区，
  不再写洁净等级（布局数据 CEIL26.cls 仍是百万级，没有动）；项目名改成和图签一致的「深圳市开颜医疗器械有限公司 稔田厂区」。
  同日用户自己改过的那份（开颜医疗 智慧仓储方案询价单）删了「需贵司答复」表和「初估需要」一列、货架按 4,000 箱位，那些没有改进脚本。
本机 DLP：Python 写出的是密文，交付前跑 node 模型/dlp_plain.mjs <输出目录> 写回明文（见用户 CLAUDE.md）。
用法：python -X utf8 模型/make_rfq_acr.py        只出表、不出图：RT_NO_CAD=1
"""
import datetime
import json
import math
import os
import subprocess
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_cad_dxf as MC  # noqa: E402

TODAY = datetime.date.today()
D8 = TODAY.strftime("%Y%m%d")
VENDOR = os.environ.get("RT_VENDOR") or "极智嘉（Geek+）"
OUT_DIR = os.environ.get("RT_OUT") or os.path.join(ROOT, "搬迁采购", "箱式仓储机器人方案询价_%s" % D8)
XLSX = os.path.join(OUT_DIR, "箱式仓储机器人方案询价单_%s.xlsx" % D8)
PLANS = ["28栋1F", "26栋1F"]

# ---------------------------------------------------------------- 现行布局数据（数量从这里取）
_g = {"json": json}
exec(open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), _g)
LY = _g["WMS"]
ACR = LY["ROBOT_SPEC"]["ACR"]
SLOTS = LY["SLOT_COUNT"]
N_ACR, N_AMR, N_WS = LY["ACR_COUNT"], LY["AMR_COUNT"], len(LY["WORKSTATIONS"])
CELLS = LY["cells"]
N_CELL = len(CELLS)
N_RSV = sum(1 for c in CELLS if c["status"] == "未来增量")              # 预留机位
N_RACK = len(LY["RACK_CX"])
N_DBL = sum(1 for s in LY["RACK_SIDES"] if len(s) == 2)
LEV = LY["LEV"]                                                          # 各层箱底标高
LEVELS = len(LEV)
RACK_HALF = 0.665                                                        # layout.ts 的 HALF（货架中心线到外侧面），布局数据里没有导出
GAPS = [b - a - 2 * RACK_HALF for a, b in zip(LY["RACK_CX"], LY["RACK_CX"][1:])]   # 各条巷道净宽
WIDE, NARROW = [g for g in GAPS if g >= 1.4], [g for g in GAPS if g < 1.4]
MAIN_W = 2 * LY["LANE_HALF"]                                             # 主通道宽（两条车道）
CONV = round(LY["INBOUND"]["x1"] - LY["INBOUND"]["x0"], 1)               # 入库输送线长
LC = LY.get("LINK_CONV")
assert LC, "现行布局不是连廊输送线方案（LINK_CONV 为空），这份询价单的文字要重写"
LC_LEN = round(LC["len"], 1)
TOTE_H = 0.30
LC_TOP = math.ceil((LC["hi"]["up"] + TOTE_H) * 20) / 20.0                # 架高段箱顶（往上取到 0.05）
_lk = LY["LINK_RECTS"][0]
LINK_W, LINK_L = round(_lk[2] - _lk[0], 2), round(_lk[3] - _lk[1], 1)
DOOR_W = round(LY["LINK_X"][1] - LY["LINK_X"][0], 2)
DOOR_H = 3.2                                                             # 连廊两端门洞高，12-15 施工协调会后定（layout.ts LINK_CONV 注释）
_lp = LY["AMR_LOOP"]
LOOP = int(round(sum(math.dist(_lp[i], _lp[(i + 1) % len(_lp)]) for i in range(len(_lp)))))
LANE_W = min(z["rect"][2] - z["rect"][0] for z in LY["ZONES26"] if "车道（AMR）" in (z.get("name") or ""))
N_ACR_CHG, N_AMR_CHG = len(LY["CHARGERS"]), len(LY["AMR_QUEUE"])
STAND_CAP = LY["STAND"]["cap"]
_esd = LY["ESD28"]["rect"]
ESD_AREA = int(round((_esd[2] - _esd[0]) * (_esd[3] - _esd[1]), -1))
CATS = [(c["name"], c["slots"], c["need"]) for c in LY["CAT_ZONES"]]
ESD_SLOTS = next(c["slots"] for c in LY["CAT_ZONES"] if c["key"] == "elec")
NEED = sum(n for _, _, n in CATS)
TOTES = int(math.ceil((SLOTS + 80) / 100.0) * 100)                       # 货架放满 + 产线周转约 80 个，取整到百
SHELL = LY["SHELL28"]
_ys = sorted(c[1] for c in LY["COLS28"] if c[0] == 0)
COL_PITCH = round(_ys[3] - _ys[2], 2)                                    # 柱距（南北向）
_ic = next(c for c in LY["COLS28"] if 5 < c[0] < 12 and c[1] > 8)        # 一根内柱
COL_SIZE = (round(_ic[2] - _ic[0], 2), round(_ic[3] - _ic[1], 2))
SLAB28, BEAM28 = MC.HEIGHTS["28栋1F"][0], min(MC.HEIGHTS["28栋1F"][1:])  # 楼板底、最低梁底（mm）
SLAB26, BEAM26 = MC.HEIGHTS["26栋1F"][0], min(MC.HEIGHTS["26栋1F"][1:])

SHOTS_PER_TOTE, CYCLE_S = 20, 35.0                                       # 每箱几模、平均几秒一模（仿真里的假设）
PER_CELL = 3600 / (SHOTS_PER_TOTE * CYCLE_S)                             # 每台每小时出几个满箱
FULL_PER_H = int(round(N_CELL * PER_CELL))
PICK_H = (62, 79, 100)                                                   # 出库取箱：平常、忙时、不合并（箱/时）
UP_PER_DAY, UP_FLOORS, UP_HOURS = 400, ("28栋2F", "26栋3F"), 10            # 楼上要料：每层标准箱 / 天、每天送料小时

n0 = lambda v: format(int(round(v)), ",")
mm = lambda v: n0(v * 1000)

# ================================================================ Excel
FONT = "微软雅黑"
f_n = Font(name=FONT, size=10)
f_b = Font(name=FONT, size=10, bold=True)
f_t = Font(name=FONT, size=14, bold=True)
f_s = Font(name=FONT, size=9, color="555555")
f_r = Font(name=FONT, size=10, bold=True, color="B42318")
fill_h = PatternFill("solid", fgColor="E8EAED")
fill_in = PatternFill("solid", fgColor="FFF2B3")
fill_sec = PatternFill("solid", fgColor="F3F4F6")
fill_key = PatternFill("solid", fgColor="FDECEE")
thin = Side(style="thin", color="C9CCD1")
bd = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")
ctr = Alignment(horizontal="center", vertical="top", wrap_text=True)
wb = Workbook()


def sheet(name, widths, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = name
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[CL(i)].width = w
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.6
    return ws


def title(ws, text, sub, ncol):
    ws.cell(row=1, column=1, value=text).font = f_t
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    ws.cell(row=2, column=1, value=sub).font = f_s
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)
    ws.row_dimensions[2].height = 34
    ws.cell(row=2, column=1).alignment = wrap


def header(ws, r, names):
    for i, n in enumerate(names, 1):
        c = ws.cell(row=r, column=i, value=n)
        c.font, c.fill, c.border, c.alignment = f_b, fill_h, bd, ctr


def put(ws, r, vals, fills=None, bold_first=False, key=False, center=()):
    for i, v in enumerate(vals, 1):
        c = ws.cell(row=r, column=i, value=v)
        c.font, c.border = f_n, bd
        c.alignment = ctr if isinstance(v, (int, float)) or i in center else wrap
        if isinstance(v, int):
            c.number_format = "#,##0"
        if fills and fills.get(i):
            c.fill = fills[i]
        elif key:
            c.fill = fill_key
    if bold_first:
        ws.cell(row=r, column=1).font = f_b


def section(ws, r, text, ncol):
    c = ws.cell(row=r, column=1, value=text)
    c.font, c.fill = f_b, fill_sec
    for i in range(1, ncol + 1):
        ws.cell(row=r, column=i).fill = fill_sec
        ws.cell(row=r, column=i).border = bd
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)


def note(ws, r, text, ncol, width):
    c = ws.cell(row=r, column=1, value=text)
    c.font, c.alignment = f_n, wrap
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)
    ws.row_dimensions[r].height = hgt((text, width))


def hgt(*pairs):
    """行高（磅）。pairs =（文字, 列宽）。10 磅微软雅黑：一个汉字约 13.4 px、半角字符约 0.58 个汉字宽，一行约 16.5 磅；
    列宽 w 约合 7w px。估少了字会被截掉（12-21 第一版「报价要求」最后两条就看不到），所以每行少算一个字。"""
    def lines(t, w):
        vis = sum(1.0 if ord(ch) > 0x7F else 0.58 for ch in str(t or ""))
        return max(1, math.ceil(vis / max(2.0, (7 * w - 1) / 13.4 - 1)))
    return max(20, 16.5 * max(lines(t, w) for t, w in pairs) + 3)


# 各表列宽。总宽不超过约 143：A4 横向、左右边距 0.4 in 时按 100% 放得下。本机默认打印机是 WPS PDF 虚拟打印机，
# Excel 的「缩到一页宽」在它上面不生效，超宽的列、排不下的行会被直接裁掉（12-21 用 Excel 导出 PDF 核对时发现）
W1, W2, W3 = [20, 118], [28, 14, 14, 86], [5, 18, 60, 60]
W4, W5 = [5, 20, 44, 6, 8, 8, 12, 11, 12, 14], [5, 84, 54]


def aisle_text():
    a = "%d 条约 %.2f m" % (len(WIDE), sum(WIDE) / len(WIDE)) if WIDE else ""
    b = "%d 条约 %.2f m" % (len(NARROW), sum(NARROW) / len(NARROW)) if NARROW else ""
    return "、".join(x for x in (a, b) if x)


def build_xlsx(plans):
    # ------------------------------------------------ 1. 询价说明
    ws = sheet("询价说明", W1, first=True)
    title(ws, "箱式仓储机器人系统 方案询价单",
          "发出日期：%s。尺寸按我方布置图和装修公司实测图，单位 mm（另注明的除外）；请贵司到现场复测后出方案、报价。黄色格由贵司或我方填写。" % TODAY.strftime("%Y-%m-%d"), 2)
    ref = "车身约 %s × %s、整机高 %s、取箱高度 %s–%s、最小巷道 %s" % (mm(ACR["L"]), mm(ACR["W"]), mm(ACR["H"]), mm(ACR["pick"][0]), mm(ACR["pick"][1]), mm(ACR["aisle"]))
    att = "；".join("稔田%s平面布置图" % k for k in PLANS)
    rows = [
        ("致", VENDOR),
        ("项目", "深圳市开颜医疗器械有限公司 稔田厂区（深圳市宝安区福海街道稔田社区工业区 28 号园区）工厂搬迁。28栋首层建料箱「货到人」智能仓储，存放五金、电子、线材、硅胶、塑胶件和包材；"
               "26栋首层是注塑车间，%d 个机位下料后自动装箱，满箱送进 28栋 入库，空箱送回机台；工作站拣好的齐套料箱再送楼上组装线。请贵司按本询价单出方案并报价。" % N_CELL),
        ("询价范围（必选）", "① 28栋1F 箱式仓储：箱式仓储机器人和充电桩、料箱货架（参考布置 %s 箱位）、货到人工作站、入库输送线和空箱回流、定位码和标识、安全围栏；"
                       "② 26栋 → 28栋 料箱转运：搬运机器人（AMR）和充电桩、机台侧交接位、连廊双层输送线；③ 机器人调度系统，以及和我方 WMS 的接口；"
                       "④ 服务器等 IT 硬件；⑤ 包装运输、安装调试、培训、上线陪产、质保。按「报价表」分项报价。" % n0(SLOTS)),
        ("选项（单列，不计入合计）", "周转箱；防静电配置；贵司的 WMS（只作对比）；延长质保和质保期满后的年度维保；扩容单价；AMR 直接过连廊（不做连廊输送线）的对比方案；"
                              "租赁或分期方案；贵司推荐的其他技术路线。"),
        ("不在本次范围", "我方自建的 WMS；成品托盘仓和叉车机器人；垂直输送机和楼上空轨；注塑机旁的自动装箱装置；RFID 标签和读写器；地坪、强弱电、WiFi、消防、连廊土建。"
                     "这些由我方另行实施，请贵司写明对它们的要求和对接方式。"),
        ("参考布置的性质", "附图里的货架、通道、工作站、输送线和 AMR 路线，是我方按一款低机身抱取式箱式机器人（%s）排的，用来说明场地和流程，不是指定做法。"
                      "贵司可以按自己的机型重排，也可以提别的技术路线。要求是：不超出附图的机器人区；箱位不少于参考布置；作业量满足「需求和作业量」；"
                      "其余功能区（成品仓、检验、收货、备料、电池仓、防静电房、疏散通道）位置不动。" % ref),
        ("关键限制", "① 净高：28栋1F 最低梁底 %s，机器人、货架、工作站都要在梁下，还要让开喷淋管和灯具；货物顶面到喷头不少于 450。"
                 "② 柱子：两列内柱落在货架区，货物离柱 ≥ 300、离墙 ≥ 500。③ 我方用自己的 WMS：贵司调度系统必须开放接口，不以购买贵司 WMS 为前提。"
                 "④ 料箱用 RFID 识别（标签可带印刷码），工作站不用手持 PDA、扫码枪。⑤ 电子料放在防静电房里。⑥ 26栋 注塑车间是防尘区，AMR 车道旁边就是人行道。"
                 "做不到的请在「需贵司答复」里说明并给替代做法。" % n0(BEAM28)),
        ("报价要求", "① 按「报价表」逐项填品牌型号、数量、单价、合价；报含税价，设备、软件、服务的税率分别写明。"
                 "② 表里的「参考数量」是我方按参考布置和仿真得出的，请贵司核算后填「贵司数量」，两者不同的在备注里写原因。"
                 "③ 软件按「套」报，写明授权方式（买断或订阅，是否按机器人台数计费）和包含的实施人天；不要用「人天」作软件的计价单位。"
                 "④ 人工只在「实施服务」里列一次：安装、贴码、调试、联调、培训、陪产都写岗位、人数、天数、人天单价；设备单价里已含运输或安装的，实施服务里不再计。"
                 "⑤ 输送线、交接位、提升机这类非标设备拆到部件报：输送段（米数，电动滚筒的品牌和数量）、提升或移载机构、读码或 RFID、电控。"
                 "⑥ 服务器写明每台的用途、配置、型号，全新原厂；贵司调试自用的电脑和工具不列入报价。"
                 "⑦ 写明报价不含哪些内容，以及要我方准备的条件和技术要求。⑧ 报价有效期不少于 60 天。"),
        ("请随报价提供", "① 按附图范围出的布局图（DWG）：货架、巷道、工作站、充电位、输送线、AMR 路线和交接位；② 仿真报告；③ 各设备规格书；④ 调度系统接口文档；"
                     "⑤ 「需贵司答复」的逐条答复；⑥ 项目实施计划；⑦ 同类项目案例。"),
        ("商务（我方希望）", "质保 2 年；付款：签合同 30%、到货 30%、验收合格 30%、质保金 10%（质保期满付）。请写明签约主体；由集成商或代理商报价的，写明原厂质保由谁承担。"
                       "不能接受的请在报价里说明。"),
        ("附件", att + "（DXF，AutoCAD 可直接打开；另有同内容的 PNG 共 %d 张，方便在手机上看）。图上有柱网、墙体、门洞、参考布置的货架和箱位数、工作站、"
               "入库输送线、连廊输送线、注塑机位和 AMR 车道。喷淋图、梁位图需要时另行提供。" % len(plans)),
        ("报价截止", ""),
        ("联系人", ""),
        ("现场勘察", "请提前预约。厂房在装修，进场按现场安全要求。"),
    ]
    r = 4
    for k, v in rows:
        put(ws, r, [k, v], fills={2: fill_in} if not v else None, bold_first=True)
        ws.row_dimensions[r].height = hgt((k, W1[0]), (v, W1[1]))
        r += 1

    # ------------------------------------------------ 2. 需求和作业量
    ws = sheet("需求和作业量", W2)
    title(ws, "需求和作业量", "作业量是我方目前掌握的数，标「假设」「初估」的在签技术协议前由我方给实测值。请贵司按这些数做仿真。", 4)
    r = 4
    section(ws, r, "一、料箱", 4)
    r += 1
    header(ws, r, ["项目", "数值", "单位", "说明"])
    r += 1
    for row in [
        ("料箱规格", "600 × 400", "mm", "标准周转箱，高 280–300（以样箱为准）；连货不超过 30 kg / 箱。每箱一张 RFID 标签（可带印刷的条码或二维码），一箱一码。"),
        ("料箱数量", "约 %s" % n0(TOTES), "个", "货架放满加产线周转。我方现有周转箱能不能用，请贵司看样箱后答复；要换新箱的列在报价表选项里。"),
    ]:
        put(ws, r, list(row), bold_first=True, center=(2, 3))
        ws.row_dimensions[r].height = hgt((row[0], W2[0]), (row[3], W2[3]))
        r += 1
    r += 1
    section(ws, r, "二、存储（28栋1F）", 4)
    r += 1
    header(ws, r, ["物料类别", "参考布置箱位", "初估需要（箱）", "说明"])
    r += 1
    for name, slots, need in CATS:
        memo = "放在防静电房里" if name == "电子仓" else ("假设数；大件包材另放托盘货架" if name == "包材" else "")
        put(ws, r, [name, slots, need, memo], bold_first=True)
        r += 1
    put(ws, r, ["合计", SLOTS, NEED, "初估需要是按料号数折算的（呆滞料不搬），不是按库存量。参考布置排不下全部，请贵司在同一范围内想办法多排（加层、缩巷道、双深位等），"
                              "并报出能做到的箱位数。"], key=True, bold_first=True)
    ws.row_dimensions[r].height = hgt((ws.cell(row=r, column=4).value, W2[3]))
    r += 1
    note(ws, r, "参考布置：%d 排货架（两头 2 排单面、中间 %d 排双面）× %d 层，分南北两段；箱位中心距 %s，最下层箱底离地 %s、层距 %s、最上层箱底 %s。"
                "层距和能做几层请贵司按自己的货架和取箱机构核。"
         % (N_RACK, N_DBL, LEVELS, mm(LY["SLOT_PITCH"]), mm(LEV[0]), mm(LEV[1] - LEV[0]), mm(LEV[-1])), 4, sum(W2))
    r += 2
    section(ws, r, "三、作业量（两班，每天约 16 小时）", 4)
    r += 1
    header(ws, r, ["作业", "数量", "单位", "依据和说明"])
    r += 1
    flows = [
        ("注塑满箱入库（26栋 → 28栋）", FULL_PER_H, "箱 / 时",
         "%d 个机位全开（含 %d 个预留机位）。假设每箱 %d 模、平均 %d 秒一模，每台约 %.1f 箱 / 时；不同产品会有出入。" % (N_CELL, N_RSV, SHOTS_PER_TOTE, CYCLE_S, PER_CELL)),
        ("空箱回流（28栋 → 26栋 机台）", FULL_PER_H, "箱 / 时", "每运走 1 个满箱要补回 1 个空箱。空箱来自工作站拣空的料箱，不够时从货架取存着的空箱。"),
        ("出库取箱到工作站（备料、拣选）", "%d / %d" % PICK_H[:2], "箱 / 时",
         "平常约 %d、忙时约 %d（按 ERP 两个月的出入库单据折算，同一料号当天的多次领料合并成一次取箱）；不合并约 %d。取出的箱拣完后，余箱回库、空箱回流。" % PICK_H),
        ("来料、包材上架", "待统计", "箱 / 时", "在工作站把来料换进周转箱，再由机器人上架。数量我方统计后书面通知；请先写明每个工作站的上架能力。"),
        ("齐套料箱送楼上", "约 %d" % (UP_PER_DAY * len(UP_FLOORS)), "箱 / 天",
         "工作站拣好的齐套箱经垂直输送机送 %s 产线，各约 %d 箱 / 天（每天送料约 %d 小时，合计约 %d 箱 / 时）；去 26栋 的走连廊输送线下层，由 AMR 送到 26栋 的垂直输送机。"
         "楼上用完的空箱原路回来。" % ("、".join(UP_FLOORS), UP_PER_DAY, UP_HOURS, UP_PER_DAY * len(UP_FLOORS) // UP_HOURS)),
    ]
    for row in flows:
        put(ws, r, list(row), bold_first=True, center=(2, 3))
        ws.row_dimensions[r].height = hgt((row[0], W2[0]), (row[3], W2[3]))
        r += 1
    r += 1
    section(ws, r, "四、我方参考配置（按上面的作业量仿真暂定，仅供参考）", 4)
    r += 1
    header(ws, r, ["设备", "数量", "单位", "说明"])
    r += 1
    for row in [
        ("箱式仓储机器人", N_ACR, "台", "按低机身抱取式机型算，一次最多带 %d 箱。" % ACR["trays"]),
        ("搬运机器人（AMR）", N_AMR, "台", "只在 26栋1F 的环线上跑，一次带 2 箱（一满一空）。"),
        ("货到人工作站", N_WS, "个", "机器人直接停靠，每站 2 个箱位。"),
        ("充电桩", "%d + %d" % (N_ACR_CHG, N_AMR_CHG), "个", "箱式机器人 %d 个（28栋 南头），AMR %d 个（26栋 西北角）。" % (N_ACR_CHG, N_AMR_CHG)),
    ]:
        put(ws, r, list(row), bold_first=True, center=(2, 3))
        ws.row_dimensions[r].height = hgt((row[3], W2[3]))
        r += 1
    note(ws, r, "台数请贵司按自己的机型仿真核定后填进报价表，并附仿真报告：输入假设、每类设备的利用率、充电安排（同一时间离线几台）、高峰能力和余量、1 台故障时的能力。", 4, sum(W2))
    ws.freeze_panes = "B4"

    # ------------------------------------------------ 3. 现场条件
    ws = sheet("现场条件", W3)
    title(ws, "现场条件", "以装修公司实测图和我方布置图为准，请贵司到现场复测。", 4)
    header(ws, 4, ["序号", "项目", "28栋1F（仓库）", "26栋1F（注塑车间）和连廊"])
    rows = [
        ("建筑", "外轮廓约 %.1f × %.1f m，南北长。箱式机器人货架在东侧约三分之二，分南北两段，中间是主通道；西侧是成品托盘仓。" % (SHELL["w"], SHELL["d"]),
         "注塑车间在南北附房之间，约 42.4 × 26.6 m，%d 个机位分 A、B 两排（图上 A01–A08、B01–B08）。两栋之间新建连廊：两栋净距约 %.1f m，连廊宽约 %.2f m，两端门洞净宽 %s、高 %s。"
         % (N_CELL, LINK_L, LINK_W, mm(DOOR_W), mm(DOOR_H))),
        ("净高", "最低梁底 %s（实测），楼板底约 %s。机器人、货架、工作站连同料箱都要在梁底以下，并给喷淋管、灯具、风管留位置。" % (n0(BEAM28), n0(SLAB28)),
         "最低梁底 %s（实测），楼板底约 %s。" % (n0(BEAM26), n0(SLAB26))),
        ("柱子", "内柱两列（南北向，柱距 %s，截面约 %s × %s），落在货架区里；参考布置把货架排压在柱列上，柱边的箱位空着。货物离柱 ≥ 300、离墙 ≥ 500。"
         % (mm(COL_PITCH), mm(COL_SIZE[0]), mm(COL_SIZE[1])), "柱网同 28栋。机位和车道已避开柱子，见附图。"),
        ("喷淋", "自动喷淋，喷头和管道位置以消防施工图为准（另供）；货物顶面到喷头不少于 450。", "同左"),
        ("地面", "装修时重做环氧地坪。机器人区我方暂按 2.25 m² 范围内高差 ±3 控制；请贵司给书面的地面要求（平整度、坡度、缝宽、台阶、承载）和验收方法，我方交给装修单位。",
         "AMR 车道同样重做；连廊地面和两栋室内平接。AMR 车道的地面要求请单独写。"),
        ("通道（参考布置）", "货架巷道净宽：%s；南、北主通道各宽 %s（双车道）。贵司机型不同可以重排。" % (aisle_text(), mm(MAIN_W)),
         "AMR 单向环线一圈约 %d m：东、西两条车道和北横通道各宽 %s，南头一条横通道；车道旁边是人行道，路口人车共用，要限速和声光提示。" % (LOOP, mm(LANE_W))),
        ("机台侧", "—", "每个机位旁留了一个满箱、空箱交接位（A 排朝东车道，B 排朝西车道），位置和可用空间见附图。注塑机下料后由自动装箱装置装箱（我方另行采购），满箱在交接位交给 AMR。"),
        ("防尘、防静电", "电子料放在防静电房里（约 %d m²，参考布置 %s 箱位）：货架接地，料箱和工作站台面防静电，房间单独控温控湿。其余是普通仓库。" % (ESD_AREA, n0(ESD_SLOTS)),
         "注塑车间是防尘区（约 790 m²，彩钢板隔墙封到梁底，不吊顶），人和货经风淋、货淋进出：车和对接设备要少发尘、不滴油。连廊输送线从隔墙高处穿进来，穿墙处有货淋门，输送线在这里分段。"),
        ("连廊输送线（参考布置）", "28栋 里面走低位，在入库输送线西头用顶升移载接入（上层台面约 %s、下层约 %s）。入库输送线长约 %.1f m，双层，上层进满箱、下层回空箱，北侧 2 个取箱口，东头是空箱回流口（存 %d 箱）。"
         % (mm(LC["hUp"]), mm(LC["hDn"]), CONV, STAND_CAP),
         "双层辊道，宽约 %s，全长约 %d m：上层送满箱去 28栋，下层送空箱和齐套箱回 26栋。26栋 端头是 AMR 对接台（低位交接），经提升机升到高位，架高穿过 26栋 北端通道和连廊"
         "（机架底离地不低于 %s，人和地牛从下面过；箱顶不超过约 %s，门洞高 %s），到连廊北头再经提升机降到低位进 28栋。两端门洞有防火卷帘，卷帘下做断开段，火警时先清空再落帘。"
         % (mm(LC["w"]), round(LC_LEN), mm(LC["hi"]["clear"]), mm(LC_TOP), mm(DOOR_H))),
        ("电源", "我方把电源（AC 380 V / 220 V）引到贵司指定的充电桩、控制柜位置。请提供每个用电点的功率和总装机功率。", "同左"),
        ("网络", "WiFi 由我方覆盖两栋首层和连廊，请给出要求（频段、漫游、时延、信号强度、AP 布置建议）。服务器放 28栋，位置待定。", "同左"),
        ("我方已有的系统", "我方自建了仓储管理系统 WMS（库位、批次、先进先出、按箱号追溯、出入库单、工作站拣选确认），现在接的是仿真调度。贵司调度系统接在它下面："
                      "WMS 下发搬运任务，调度系统回传执行结果。", "注塑机满箱由装箱装置上报 WMS，WMS 生成转运任务下发给调度系统。"),
        ("要对接的其他设备", "垂直输送机 1 台（西北角，1F → 2F）；堆高式叉车机器人 1 台（成品托盘仓，有一段通道和箱式机器人共用，两套调度要互锁）；RFID 出入库门。都不在本次范围。",
         "垂直输送机 1 台（北端，1F → 2F、3F），AMR 在它旁边的对接口送齐套箱、取空箱。不在本次范围。"),
    ]
    KEY = ("净高", "柱子")
    r = 5
    for k, row in enumerate(rows, 1):
        put(ws, r, [k] + list(row), key=row[0] in KEY)
        ws.cell(row=r, column=2).font = f_r if row[0] in KEY else f_b
        ws.row_dimensions[r].height = hgt((row[0], W3[1]), (row[1], W3[2]), (row[2], W3[3]))
        r += 1
    ws.freeze_panes = "C5"

    # ------------------------------------------------ 4. 报价表
    NC = 10
    ws = sheet("报价表", W4)
    title(ws, "报价表（黄色格由贵司填写）", "报含税价，税率写在表尾；单价含管理费、利润，不另列。整套里已含的项目在备注里写「已含在第几项」，不要留空。"
                                  "「参考数量」是我方的数，「贵司数量」按贵司方案填。", NC)
    header(ws, 4, ["序号", "项目", "规格和要求", "单位", "参考数量", "贵司数量", "品牌 / 型号", "单价（元）", "合价（元）", "备注"])
    Y = {6: fill_in, 7: fill_in, 8: fill_in, 9: fill_in, 10: fill_in}
    r = 5

    def block(name, items, prefix):
        nonlocal r
        section(ws, r, name, NC)
        r += 1
        for k, (a, b, u, n) in enumerate(items, 1):
            put(ws, r, ["%s%d" % (prefix, k), a, b, u, n, None, None, None, None, None], fills=Y, center=(1, 4, 5))
            ws.cell(row=r, column=2).font = f_b
            ws.row_dimensions[r].height = hgt((a, W4[1]), (b, W4[2]))
            r += 1

    lev_txt = "%s–%s" % (mm(LEV[0]), mm(LEV[-1]))
    block("一、28栋1F 箱式仓储（必选）", [
        ("箱式仓储机器人", "整机（含升到最高时）在最低梁底 %s 以下，并让开喷淋管和灯具；取箱范围覆盖贵司货架的全部层（参考布置箱底 %s）；600 × 400 料箱，单箱 ≤ 30 kg；"
                      "含电池、车载控制。写明机身高度、一次带几箱、每台每小时存取箱数。" % (n0(BEAM28), lev_txt), "台", N_ACR),
        ("机身高度定制（如有）", "标准机型进不了场、要定制时单列；不收费也请写 0。", "台", N_ACR),
        ("箱式机器人充电桩", "写明功率、充电方式（自动对接）、车桩比。", "个", N_ACR_CHG),
        ("料箱货架", "按箱位报。含立柱、横梁、层板或托条、背拉、地脚、防撞护角；写明材质、表面处理、每层承重、层距。防静电房里的约 %s 箱位要接地。"
                 "运输、安装、贴码是否含在单价里请写明。" % n0(ESD_SLOTS), "箱位", SLOTS),
        ("货到人工作站", "每站至少 2 个箱位；含站体、屏幕支架、安全光幕、急停；台面留 RFID 读写器的安装位和走线。输送线式的请拆开报输送段、移载、电控。", "套", N_WS),
        ("工作站电脑等配套", "主机、显示屏、标签打印机等，逐件列品牌型号和单价。扫码枪只作备用。", "套", N_WS),
        ("入库输送线", "双层，长约 %.1f m：上层进满箱、下层回空箱；北侧 2 个取箱口给箱式机器人取箱；西头接连廊输送线。拆开报：输送段、顶升移载、读码或 RFID、电控。" % CONV, "m", CONV),
        ("空箱回流口", "在入库输送线东头，能存 %d 个空箱；箱式机器人把拣空的箱放上来，经下层送回 26栋。" % STAND_CAP, "套", 1),
        ("定位码和标识", "地面码、货架码、料箱码等，按贵司导航和识别方式列数量和单价；不需要的写「不需要」。", "项", 1),
        ("安全围栏、安全门", "机器人作业区和人工区之间，高约 2,000；安全门带联锁。按贵司布局算长度。", "m", None),
        ("充电区安全设施（如需要）", "灭火、隔离等，按贵司要求列。", "项", None),
    ], "A")
    block("二、26栋 → 28栋 料箱转运（必选）", [
        ("搬运机器人（AMR）", "在 26栋1F 单向环线上跑（一圈约 %d m，车道宽 %s），对接 %d 个机台交接位、北头的输送线对接台和垂直输送机对接口；一次至少带 2 箱（一满一空）；"
                        "在防尘区里用，要少发尘、不滴油。写明载重、对接高度、导航方式、最小通道宽度、续航和充电时间。" % (LOOP, mm(LANE_W), N_CELL), "台", N_AMR),
        ("AMR 充电桩", "写明功率、车桩比。", "个", N_AMR_CHG),
        ("机台侧交接位", "每个机位 1 套，放 1 个满箱和 1 个空箱。我方希望是简单的缓存架或单段辊道，不要每台机配提升机。"
                    "请报两种做法的单价：① 不带提升机；② 贵司推荐的做法（如不同）。都拆开报：机架或输送段、提升或移载（如有）、读码或 RFID 安装位、电控。", "套", N_CELL),
        ("连廊双层输送线：输送段", "宽约 %s，全长约 %d m，其中架高段机架底离地不低于 %s；上层满箱、下层空箱和齐套箱；节拍不低于「需求和作业量」的入库量并留余量。"
                           "按米报，写明电动滚筒的品牌和数量、速度。" % (mm(LC["w"]), round(LC_LEN), mm(LC["hi"]["clear"])), "m", LC_LEN),
        ("连廊双层输送线：提升机", "架高段两头各 1 台，双层同时换层。写明结构、行程、节拍。", "台", 2),
        ("连廊双层输送线：AMR 对接台", "26栋 端头，AMR 在这里放满箱、取空箱和齐套箱。", "套", 1),
        ("连廊双层输送线：顶升移载", "28栋 端接入库输送线。", "套", 1),
        ("连廊双层输送线：卷帘下断开段和联动", "两端门洞各 1 处；火警信号来时先清空再让卷帘落下。", "处", 2),
        ("输送线电控", "控制柜、传感器、和调度系统的通讯。", "套", 1),
    ], "B")
    block("三、软件和接口（必选）", [
        ("机器人调度系统", "箱式机器人和 AMR 统一调度：任务分配、路径和交通管理、充电管理、设备监控和告警；联动输送线、提升机、防火卷帘。"
                      "写明授权方式和包含的实施人天；不买贵司 WMS 也能独立运行。", "套", 1),
        ("和我方 WMS 的接口", "我方 WMS 下发搬运任务（箱号、起点、终点、优先级）和取消任务；调度系统回传任务开始、完成、失败，箱子位置变化，设备状态和告警。"
                         "含接口开发、联调；写明人天和人天单价。", "项", 1),
        ("和其他设备的对接", "垂直输送机对接口、叉车机器人共用通道的互锁、消防信号。", "项", 1),
    ], "C")
    block("四、IT 硬件（必选）", [
        ("服务器", "逐台写用途、配置、品牌型号；说明为什么要这个台数，能否合并或虚拟化。", "台", None),
        ("交换机、机柜、UPS", "逐件列。", "套", 1),
    ], "D")
    block("五、实施服务（必选；人工只在这里列一次）", [
        ("包装运输", "运到厂内指定位置；写明是否含卸货、吊装。", "项", 1),
        ("安装", "货架、输送线、充电桩、围栏、贴码等。备注里写岗位、人数 × 天数 × 人天单价。", "项", 1),
        ("调试、联调", "单机调试，和我方 WMS、输送线、垂直输送机联调。备注里写人数 × 天数 × 人天单价。", "项", 1),
        ("培训", "操作、日常维护、常见故障处理。", "项", 1),
        ("上线陪产", "写明人数 × 天数 × 人天单价。", "项", 1),
        ("备品备件", "附清单和单价。", "套", 1),
    ], "E")
    put(ws, r, ["", "合计（必选）", "", "", "", None, None, None, None, None], fills={9: fill_in, 10: fill_in})
    ws.cell(row=r, column=2).font = f_b
    r += 2
    block("选项（单列，不计入合计）", [
        ("周转箱", "600 × 400 × 300，连货 30 kg，适配贵司机器人；现有周转箱不能用时才买。", "个", TOTES),
        ("防静电周转箱", "防静电房用，和普通箱的差价也请写明。", "个", int(math.ceil(ESD_SLOTS / 100.0) * 100)),
        ("防静电配置", "防静电房里的货架接地、工作站防静电台面等，相对普通配置的加价。", "项", 1),
        ("贵司 WMS", "只作对比。和调度系统打包销售的请分开报。", "套", 1),
        ("延长质保", "质保从 2 年延到 3 年的加价。", "年", 1),
        ("质保期满后的年度维保", "服务内容、响应时间、是否含备件和电池。", "年", 1),
        ("扩容单价", "以后每增加 1 台箱式机器人、1 台 AMR、100 个箱位、1 个工作站各多少钱，分别写在备注里；软件授权是否加收。", "项", 1),
        ("对比方案：AMR 直接过连廊", "不做连廊输送线，AMR 把满箱直接送到 28栋 入库口。写明 AMR 台数、对连廊地面和卷帘的要求，以及和主方案的总价差。", "项", 1),
        ("租赁或分期", "如有，写明方式和价格。", "项", 1),
        ("贵司推荐的其他技术路线", "如贵司认为别的方案更合适（存储和搬运分开、挂轨或爬架式等），另附清单和总价。", "项", 1),
    ], "选")
    r += 1
    for lab in ["税率（设备 / 软件 / 服务）", "交货期（合同签订后天数）", "现场安装调试工期（天）", "质保期和范围", "付款方式", "报价有效期", "签约主体"]:
        put(ws, r, ["", lab, None], fills={3: fill_in})
        ws.cell(row=r, column=2).font = f_b
        r += 1
    ws.freeze_panes = "C5"

    # ------------------------------------------------ 5. 需贵司答复
    ws = sheet("需贵司答复", W5)
    title(ws, "需贵司答复", "请逐条在右栏回复（可另附说明）。", 3)
    header(ws, 4, ["序号", "问题", "贵司答复"])
    QS = [
        "机型：贵司用哪一款箱式机器人？整机高度、最高和最低取箱高度、一次带几箱、单箱载重、最小巷道宽度、回转直径各是多少？最低梁底 %s，还要让开喷淋管和灯具，"
        "贵司怎么保证？要不要定制，定制对价格和交期有什么影响？" % n0(BEAM28),
        "存储：请按附图范围重排，给出货架布置图和箱位数。按货物顶面到喷头不少于 450 算，最多能做几层？有没有办法（加层、缩巷道、双深位等）"
        "排到我方初估的约 %s 箱？各种做法对机器人效率的影响是什么？" % n0(round(NEED, -2)),
        "柱子：两列内柱落在货架区，货架立柱、背拉怎么让柱？柱边损失多少箱位？",
        "仿真：按「需求和作业量」做仿真，给出箱式机器人、AMR、工作站、充电桩的数量，各自的利用率，高峰能力和余量；充电怎么安排；1 台故障时还剩多少能力。",
        "工作站：用什么形式（机器人直接停靠、输送线式或别的）？每站每小时出多少箱，缓存几个箱位？拣选和上架两种作业能不能在同一个站做？RFID 读写器装在哪里？",
        "入库和空箱：入库口每小时能接多少满箱，最多排多少箱？空箱不够或太多时系统怎么处理？",
        "机台侧交接：每台注塑机旁满箱、空箱怎么交接，占多大地方？不带提升机能不能做，车要做什么配合？和我方自动装箱装置的接口（高度、信号）怎么定？",
        "搬运机器人：车型、带箱数、对接高度范围、导航方式（激光或二维码）、最小通道宽度、能否原地掉头、速度、续航和充电时间？"
        "车道宽 %s、旁边就是人行道，安全上怎么做（避障、限速、声光）？在洁净或防尘车间里用过吗？" % mm(LANE_W),
        "连廊输送线：贵司自己做还是外协（哪家）？节拍和速度？防火卷帘处怎么断开、怎么联动？提升机坏了有没有应急办法？"
        "如果贵司认为 AMR 直接过连廊更合适，请给出对比：台数、对连廊地面和卷帘的要求、总价差。",
        "和我方 WMS 的接口：用什么方式（HTTP、WebSocket、消息队列）？请附接口文档。接口开放要不要另收费？不买贵司 WMS 时，调度系统的功能有没有缺失？",
        "别的设备：调度系统能不能接别的品牌的设备（叉车机器人、垂直输送机、楼上空轨）？不能的话怎么互锁和对接？",
        "识别：机器人取箱时怎么识别料箱？我方料箱贴 RFID 标签（可带印刷码），够不够用？货架码、地面码要多少，日常怎么维护？",
        "地面：仓库机器人区、AMR 车道、连廊三处的要求分别是什么（平整度、坡度、缝宽、台阶、承载）？怎么验收？环氧地坪行不行？",
        "用电：每个充电桩的功率、总装机功率、配电点位置？充电区对消防和间距有什么要求？",
        "网络：对 WiFi 的要求（频段、漫游、时延、信号强度、AP 密度）？断网时机器人怎么处理？",
        "服务器：要几台，每台做什么用，什么配置？能不能合并或虚拟化，能不能装在我方的服务器上？数据怎么备份？",
        "防静电：防静电房里的货架接地、防静电料箱、工作站防静电怎么做，加多少钱？",
        "消防和安全：火警时机器人、输送线、卷帘怎么联动？急停、围栏、安全门怎么联锁？人进机器人区检修的流程是什么？设备有哪些安全认证？",
        "实施：进场要具备什么条件（地面、电、网络做到什么程度）？安装调试要多久？能不能分阶段上线？按什么指标验收（每小时箱数、可用率、取放成功率）？",
        "质保和售后：质保范围是什么？电池、驱动轮、万向轮、皮带算不算耗材，质保期内坏了是否免费换？响应时间多长，深圳有没有常驻的服务人员？"
        "质保期后每年维保多少钱、含什么？软件升级收不收费？",
        "扩展：以后启用预留机位、加箱位或加机器人，怎么扩、要多少钱？这套系统最多能带多少台车？",
        "案例和团队：有没有净高 4.5 m 以下、制造业线边仓或注塑厂的同类项目，能否安排参观？签约主体是谁，项目经理和实施团队是谁？",
        "我方参考布置里有哪些不合理、可以省钱或提高能力的地方，请直接提出。",
    ]
    r = 5
    for k, q in enumerate(QS, 1):
        put(ws, r, [k, q, None], fills={3: fill_in})
        ws.row_dimensions[r].height = max(36, hgt((q, W5[1])))
        r += 1
    ws.freeze_panes = "B5"

    tmp = XLSX + ".tmp.xlsx"
    wb.save(tmp)
    os.replace(tmp, XLSX)


# ================================================================ 附图：两张现行平面布置图（DXF + PNG）
def build_plans():
    import ezdxf
    from ezdxf import bbox
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    out = []
    for key in PLANS:
        dxf = os.path.join(OUT_DIR, "稔田%s平面布置图_%s.dxf" % (key, D8))
        env = dict(os.environ, RT_CAD_ONLY=key, RT_CAD_OUT=dxf)
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "make_cad_dxf.py")], env=env, check=True, stdout=subprocess.DEVNULL)
        doc = ezdxf.readfile(dxf)
        msp = doc.modelspace()
        bb = bbox.extents(msp)
        x0, y0, x1, y1 = bb.extmin.x, bb.extmin.y, bb.extmax.x, bb.extmax.y
        fig = plt.figure(figsize=(20, 20 * (y1 - y0) / (x1 - x0)))
        ax = fig.add_axes([0, 0, 1, 1])
        ctx = RenderContext(doc)
        ctx.set_current_layout(msp)
        ctx.current_layout_properties.set_colors("#1E2227")              # 深色底：图上的黄、青、绿在白底上看不清
        Frontend(ctx, MatplotlibBackend(ax)).draw_layout(msp, finalize=False)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect("equal")
        ax.axis("off")
        png = os.path.join(OUT_DIR, "平面布置_%s_%s.png" % (key, D8))
        fig.savefig(png, dpi=150, facecolor="#1E2227")
        plt.close(fig)
        out.append((dxf, png))
    return out


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    plans = [] if os.environ.get("RT_NO_CAD") else build_plans()
    build_xlsx(plans or [(None, None)] * len(PLANS))
    print(XLSX)
    for dxf, png in plans:
        print(dxf)
        print(png)
    print("箱位 %d（%d 排 × %d 层），初估需要 %d；机位 %d（预留 %d），满箱约 %d 箱/时；箱式机器人 %d、AMR %d、工作站 %d；入库线 %.1f m，连廊线 %.1f m；巷道 %s"
          % (SLOTS, N_RACK, LEVELS, NEED, N_CELL, N_RSV, FULL_PER_H, N_ACR, N_AMR, N_WS, CONV, LC_LEN, aisle_text()))
