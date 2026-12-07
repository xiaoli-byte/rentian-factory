# -*- coding: utf-8 -*-
"""稔田厂区智能设备清单（2026-11-13：「列出现在所有设备的清单」→「出成表」→「我只要智能仓储和一些自动化、智能化设备、天车这些」）。
只列：28栋智能仓储、RFID 识别、配套系统、26栋注塑单机自动化、楼间 / 楼层间搬运、天车。不列：注塑机、楼上产线设备（缝纫机等）、地牛、人工堆高车。
数量都从现行数据取，不写死：
  模型/_wms_layout_data.py（仓储系统布局导出）、网页/campus-src/overhead_routes.json（天车路线）；
  注塑单机自动化、配套系统的条目名取自《搬迁采购/询价清单（按供应商分组）.xlsx》（那份表 11-13 已按现行方案更新，数量和这里取自同一份布局数据）。
2026-11-13：「我们未来不会采用 PDA 方案，而是使用 RFID」→ 扫码、条码的条目改成 RFID，单独成一组。
没有价格。出：布局规划/稔田厂区智能设备清单_<日期>.xlsx
用法：python -X utf8 模型/make_smart_equipment_xlsx.py
"""
import datetime
import json
import math
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
g = {"json": json}
exec(open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), g)
W = g["WMS"]
OH = json.load(open(os.path.join(ROOT, "网页", "campus-src", "overhead_routes.json"), encoding="utf-8"))["floors"]
TODAY = datetime.date.today()
OUT = os.path.join(ROOT, "布局规划", "稔田厂区智能设备清单_%s.xlsx" % TODAY.strftime("%Y%m%d"))

FONT = "微软雅黑"                         # 和项目里其它表一致
f_n, f_b, f_t = Font(name=FONT, size=10), Font(name=FONT, size=10, bold=True), Font(name=FONT, size=14, bold=True)
f_s = Font(name=FONT, size=9, color="666666")
fill_h, fill_cat, fill_warn = PatternFill("solid", fgColor="E8EAED"), PatternFill("solid", fgColor="F3F4F6"), PatternFill("solid", fgColor="FFF4E5")
thin = Side(style="thin", color="C8CCD0")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="top", wrap_text=True)

R = W["ROBOT_SPEC"]
N_CELL = len(W["cells"])
N_OLD = sum(1 for c in W["cells"] if c.get("status") == "现有")          # 12-04 说明页台数改按布局数据（原写死「现有 11 台、未来增量 5 台」）
N_LATER = N_CELL - N_OLD - sum(1 for c in W["cells"] if c.get("status") == "新增")
N_RACK = len(W["RACK_CX"])
N_DOUBLE = sum(1 for s in W["RACK_SIDES"] if len(s) == 2)
FG = [s for s in W["SHELVES28"] if s["block"] == "FG"]
FG_POS = sum(s["pos"] for s in FG)
# 箱位不够估的需求的类别。成品不比：成品整托现在放西南角的托盘货架，机器人货架里的成品区只放装得进箱的小件，原来按「174 托 × 16 箱」估的 2,800 箱已经不适用
SHORT = ["%s %s / 估要 %s" % (z["name"], format(z["slots"], ","), format(z["need"], ",")) for z in W.get("CAT_ZONES", []) if z["slots"] < z["need"] and z["key"] != "fg"]
CONV_LEN = W["INBOUND"]["x1"] - W["INBOUND"]["x0"]
SRC_L = "仓储系统布局 %s" % "2026-11-21c"
SRC_Q = "询价清单（条目名）"
SRC_RF = "11-13 决定用 RFID；询价清单 7 号表"
TOTES = int(math.ceil((W["SLOT_COUNT"] + 80) / 100.0) * 100)      # 货架装满 + 产线周转约 80 个，取整到百（和询价清单同一算法）


def dims(k):
    return "车身 %d × %d × %d mm" % (round(R[k]["L"] * 1000), round(R[k]["W"] * 1000), round(R[k]["H"] * 1000))


def oh_rows():
    """天车：每层一条轨道、一台小车。轨道长按路线数据量出来"""
    names = {"26-2F": "26栋 2F 治疗垫 / 控制盒", "26-3F": "26栋 3F 塑胶包胶组装 + 包装②", "28-2F": "28栋 2F 面膜组装 + 包装①", "28-3F": "28栋 3F 试产"}
    out = []
    for k in sorted(OH):
        v = OH[k]
        L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for seg in v["rails"] for a, b in zip(seg, seg[1:]))
        out.append(("天车（空中输送小车）", "吊在梁下的轨道约 %.0f m，线头接料位 %d 个" % (L, len(v["stations"])), 1, "台",
                    names.get(k, k) + "：在垂直输送机出箱口上方抓箱，沿轨道送到各条产线线头", "新增",
                    "示意：路线、台数、道岔、空箱怎么回流都待厂家设计", "天车路线数据"))
    return out


# (设备, 型号 / 规格, 数量, 单位, 用在哪里, 现有 / 新增, 备注 / 待确认, 数据来源)
GROUPS = [
    ("一、智能仓储（28栋 1F）", [
        ("箱式仓储机器人（ACR）", "%s（%s），%s" % (R["ACR"]["name"], R["ACR"]["model"], dims("ACR")), W["ACR_COUNT"], "台",
         "机器人货架 ↔ 工作站、入库输送线：出库取箱、拣完回库、注塑满箱上架", "新增",
         "按两班约 16 小时定的 6 台；仿真里 6 台同时接每小时约 110 箱出库加约 63 箱入库会积压，最终台数请厂家用实际出入库数据核", SRC_L + "、需求表"),
        ("仓储机器人充电桩", "型号待厂家定", len(W["CHARGERS"]), "个", "北主通道北边、成品仓东墙和叉车通道之间，车头朝西开进去充电" if W["CHARGERS"][0].get("via") is not None else "南头原 AMR 间西段（北墙西段拆掉），贴南外墙，车头朝南从南侧通道开进去充电" if W["CHARGERS"][0]["dockLy"] < 3.9 else "南侧通道南边，贴 AMR 间北墙，车头朝南充电", "新增",
         "旁边另有待命位 %d 个（不带充电桩）" % len(W["IDLE"]), SRC_L),
        ("机器人货架（周转箱）", "%d 排（双面 %d 排、单面 %d 排）× %d 层，放 600 × 400 周转箱" % (N_RACK, N_DOUBLE, N_RACK - N_DOUBLE, len(W["LEV"])),
         W["SLOT_COUNT"], "箱位", "28栋 1F 中部和东部，按成品、包材、电子等类别分区", "新增",
         ("箱位少于估的需求的类别：" + "；".join(SHORT) + "（按金蝶料号数估的，估法见需求表）。成品整托放托盘货架，这里的成品区只放小件，不比") if SHORT else "", SRC_L),
        ("拣选 / 备料工作站", "货到人，每台 2 个箱位，含屏幕；箱位上装 RFID 读写器，不用手持 PDA", len(W["WORKSTATIONS"]), "台", "检验区东边一排：1 号出货码托、2 号备料拣选、3 号来料 / 包材上架", "新增",
         "", SRC_L),
        ("入库输送线", "长约 %.1f m，上层进满箱、下层回空箱，2 个取箱口" % CONV_LEN, 1, "条", "贴电房北墙：西头接连廊输送线（顶升移载），仓储机器人从北面取" if W.get("LINK_CONV") else "贴电房北墙：AMR 在西头放满箱，仓储机器人从北面取", "新增", "", SRC_L),
        ("空箱回流架", "存 %d 个空周转箱" % W["STAND"]["cap"], 1, "个", "输送线东头：仓储机器人放空箱，经入库线下层、连廊输送线下层送回 26栋 对接台" if W.get("LINK_CONV") else "输送线东头：仓储机器人放空箱，回到西头给 AMR 带回注塑机", "新增", "", SRC_L),
        ("叉车机器人", "%s，额定 1 t、举升 3.0 m、最小通道 1.8 m，%s" % (R["AGV"]["name"], dims("AGV")), 1, "台",
         "成品托盘货架上架、下架；在西南门里给厢式货车装卸（不出门）；把 1 号工作站码好的托盘送上架", "新增",
         "只有 1 台，故障或保养时要有人工堆高车顶上（见需求表「仓储搬运设备」）；没有单独的充电位", SRC_L + "，参数来自海康官网截图"),
        ("横梁式托盘货架（成品）", "3 层，每格 2 托，巷道 2.05 m；共 %d 托位" % FG_POS, len(FG), "格", "28栋 1F 西南角成品仓", "待确认",
         "现有的托盘货架能不能利旧没有核过；托盘按 1.2 × 1.0 m 画", SRC_L),
    ]),
    ("二、RFID 识别（周转箱、托盘；不用手持 PDA）", [
        ("RFID 出入库门", "型号、读写方案待定", 2, "套", "西北卷帘门（只进，入库门）、西南门（只出，出库门）各 1 套：托盘、周转箱过门自动读取，和出入库单核对", "新增",
         "平面图上标了位置，还没有选型，也没有做进系统", "平面图标注；" + SRC_RF),
        ("工作站 RFID 读写器", "每台工作站 2 个箱位，各读自己箱位上的周转箱", len(W["WORKSTATIONS"]), "套", "读到的箱号给 WMS 做拣选、上架确认，代替手持 PDA 扫码", "新增",
         "相邻箱位不能串读，要现场测；读写器还没有接进自建的 WMS", SRC_RF),
        ("注塑机装箱位 RFID 读写器", "装在自动计数换箱装置上", N_CELL, "套", "每台注塑机 1 套：换箱时读箱号，和机台、批次、件数绑定后报给 WMS", "新增", "", SRC_RF),
        ("周转箱 RFID 标签", "每个周转箱 1 张永久标签，一箱一码", "约 %s" % format(TOTES, ","), "张", "进机器人货架和在产线周转的周转箱", "新增",
         "货架装满 %s 个，加产线周转约 80 个；箱式仓储机器人取箱校验要不要另外印条码或二维码，要问海柔" % format(W["SLOT_COUNT"], ","), SRC_RF),
        ("托盘 RFID 标签", "成品托盘每托 1 张", "待定", "张", "成品托盘货架 %d 托位，另加周转的托盘" % FG_POS, "新增", "托盘总数还没有核", SRC_RF),
        ("RFID 标签打印 / 写入设备", "型号待定", "待定", "台", "收货检验区给来料周转箱、码托位给成品托盘发标签", "新增", "台数按厂家方案", SRC_RF),
        ("RFID 读写器管理软件（中间件）", "把各读写器的读取结果过滤、去重后统一给 WMS", 1, "套", "对接自建的仓储管理系统", "新增", "", SRC_RF),
    ]),
    ("三、配套系统", [
        ("机器人调度系统", "厂家提供；统一调度仓储机器人、搬运 AMR，联动连廊输送线和两头防火卷帘" if W.get("LINK_CONV") else "厂家提供；统一调度仓储机器人、搬运 AMR，联动两道自动门和输送线", 1, "套", "对接自建的仓储管理系统", "新增",
         "仓储机器人、AMR 选的是海柔，叉车机器人选的是海康：两家的车能不能进同一套调度、怎么对接，要问厂家", SRC_Q),
        ("仓储管理系统 WMS", "自建（项目里的「无人仓储系统」）", 1, "套", "库位、周转箱、出入库单、任务、工作站确认", "自建",
         "现在是仿真模式：机器人调度用内置仿真代替，还没有接真实设备", "无人仓储系统"),
        ("服务器、UPS", "—", 1, "套", "WMS 正式部署", "新增", "", SRC_Q),
    ]),
    ("四、注塑单机自动化（26栋 1F，%d 台注塑机每台一套）" % N_CELL, [
        ("视觉检测工位", "逐模检测，单次检测时间不超过成型周期", N_CELL, "套", "每台注塑机 1 套", "新增", "检测项目（缺料、飞边、缩痕、色差、尺寸等）按产品定", SRC_Q + "、" + SRC_L),
        ("不良品剔除装置", "气动推杆或翻板，配不良品箱", N_CELL, "套", "每台注塑机 1 套，和视觉检测联动", "新增", "", SRC_Q),
        ("自动计数换箱装置", "合格品计数装进周转箱，满箱推到缓存架并补上空箱", N_CELL, "套", "每台注塑机 1 套", "新增", "装箱位留 RFID 读写器的安装位（读写器在第二组）", SRC_Q),
        ("输送带", "机械手落料点到装箱，长约 1.5–5 m，带挡边", N_CELL, "台", "每台注塑机 1 台", "新增 / 利旧", "现有输送带能用的机台利旧，新增几台待现场核", SRC_Q),
        ("满箱缓存架", "放 2 个周转箱，朝 AMR 通道", N_CELL, "个", "每台注塑机 1 个，AMR 从这里取满箱、放空箱", "新增", "对接高度以 AMR 厂家为准", SRC_Q + "、" + SRC_L),
        ("取件机械手", "三轴或五轴伺服", N_CELL, "台", "每台注塑机 1 台", "现有为主", "只给缺的机台补，补几台等生产部填《现有设备登记表》", SRC_Q + "、" + SRC_L),
    ]),
    ("五、楼间、楼层间搬运", [
        ("搬运 AMR", "%s（%s），%s" % (R["AMR"]["name"], R["AMR"]["model"], dims("AMR")), W.get("AMR_COUNT", len(W["AMR_QUEUE"])), "台",
         "只在 26栋 1F 跑：注塑机缓存架取满箱、换空箱，送到北头对接台放上连廊输送线；没有满箱可运时给缺空箱的机台补箱" if W.get("LINK_CONV") else "26栋 注塑机 → 连廊 → 28栋 入库输送线放满箱，带空箱回注塑机；没有满箱可运时给缺空箱的机台补箱", "新增",
         "11-12 由 5 台改 3 台，11-21 注塑机加到 %d 台后加到 %d 台（仿真）" % (N_CELL, W.get("AMR_COUNT", 0)) if W.get("AMR_COUNT", 0) != 3 else "11-12 由 5 台改 3 台", SRC_L + "、需求表"),
        ("AMR 充电桩", "型号待厂家定", len(W["AMR_QUEUE"]), "个", "26栋 东南角，东侧通道东边一排，车头朝东充电" if W.get("LINK_CONV") else "28栋 南墙 AMR 间，车头朝墙充电", "新增",
         "" if W.get("LINK_CONV") else "西头另留 %d 个空车位（预留，没有充电桩）" % len(W.get("AMR_BAYS_SPARE", [])), SRC_L),
        *([("连廊双层辊道输送线", "约 %.1f m、宽约 0.8 m，上层满箱、下层空箱和齐套料箱" % W["LINK_CONV"]["len"], 1, "条",
            "26栋 北头 AMR 对接台 → 连廊 → 28栋 入库输送线西头（顶升移载接入）", "新增",
            "两头门洞的防火卷帘下做断开段、火警联动（以消防设计为准）；速度、顶升移载待输送线厂家", SRC_L),
           ("连廊两端防火卷帘", "兼防火分隔，平时收起", len(W["DOORS"]), "道", "26栋 北墙、28栋 南墙各 1 道，门洞宽 %.2f m（输送线贴东侧，西边走地牛和人）" % (W["LINK_X"][1] - W["LINK_X"][0]), "新增",
            "火警时输送线先清空卷帘下那一段再落下", SRC_L)] if W.get("LINK_CONV") else [
        ("AGV 连廊自动门", "兼防火分隔", len(W["DOORS"]), "道", "26栋 北墙、28栋 南墙各 1 道，门洞宽 %.2f m，连廊进、出两条 AMR 车道 + 西边一条地牛 / 人行道" % (W["LINK_X"][1] - W["LINK_X"][0]), "新增", "和调度系统联动开关；防火做法待消防设计", SRC_L)]),
        ("垂直输送机", "型号待厂家定，1F 到 3F", len(W.get("VLIFTS", [])), "台", "两栋各 1 台：1F 备料区装箱，送到 2F / 3F 出箱口", "新增", "规格、速度、每层出箱口做法待厂家设计", SRC_L),
    ]),
    ("六、天车（楼上，空中输送小车）", oh_rows()),
]
HEAD = ["序号", "设备", "型号 / 规格", "数量", "单位", "用在哪里", "现有 / 新增", "备注 / 待确认", "数据来源"]
WIDTH = [6, 22, 40, 9, 7, 44, 12, 56, 24]

wb = Workbook()
ws = wb.active
ws.title = "设备清单"
ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(HEAD))
ws.cell(1, 1, "凯颜集团稔田厂区 智能设备清单（智能仓储、自动化设备、天车）").font = f_t
ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(HEAD))
ws.cell(2, 1, "数量取自现行布局（版本 2026-11-21c）和天车路线数据，%s 出表。只有数量，没有价格。不含注塑机、楼上产线设备、地牛、人工堆高车，见「说明」页。" % TODAY.isoformat()).font = f_s
r = 4
for j, h in enumerate(HEAD, 1):
    c = ws.cell(r, j, h)
    c.font, c.fill, c.border, c.alignment = f_b, fill_h, BORDER, CENTER
ws.freeze_panes = ws.cell(r + 1, 3)
n = 0
for title, rows in GROUPS:
    r += 1
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(HEAD))
    c = ws.cell(r, 1, title)
    c.font, c.fill = f_b, fill_cat
    for row in rows:
        r += 1
        n += 1
        for j, v in enumerate([n, *row], 1):
            c = ws.cell(r, j, v)
            c.font, c.border = f_n, BORDER
            c.alignment = CENTER if j in (1, 4, 5, 7) else WRAP
            if j == 4 and isinstance(v, int):
                c.number_format = "#,##0"
        if row[5] in ("待确认", "可选", "新增 / 利旧", "现有为主") or not isinstance(row[2], int):
            ws.cell(r, 7).fill = fill_warn
        longest = max(len(str(row[1])) / (WIDTH[2] / 2.0), len(str(row[4])) / (WIDTH[5] / 2.0), len(str(row[6])) / (WIDTH[7] / 2.0), 1)
        ws.row_dimensions[r].height = 16 * math.ceil(longest) + 4
for j, w in enumerate(WIDTH, 1):
    ws.column_dimensions[get_column_letter(j)].width = w
ws.row_dimensions[1].height = 26
ws.page_setup.orientation = "landscape"
ws.page_setup.paperSize = ws.PAPERSIZE_A4
ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_title_rows = "4:4"

wn = wb.create_sheet("说明")
NOTES = [
    ("这张表列什么", "智能仓储（28栋 1F）、RFID 识别、配套系统、注塑单机自动化（26栋 1F）、楼间和楼层间的自动搬运、楼上的天车。"),
    ("识别方式", "2026-11-13 定：不用手持 PDA，周转箱、托盘统一用 RFID。所以工作站、注塑机装箱位装固定的 RFID 读写器，两扇门装 RFID 出入库门；"
                 "原来写的扫码、条码打印机、读码器都去掉了。箱式仓储机器人自己取箱时靠什么认箱（很多机型是读箱上的条码或二维码），要问海柔，必要时用带印刷码的 RFID 标签。"),
    ("不列什么", "注塑机 %d 台（现有 %d 台搬迁，其余是要买和以后再买的；两排，以后再买的 %d 台留位）；楼上产线和生产设备（缝纫机、裁切机等）；地牛、人工驾驶的电动堆高车（在《各部门需求分配》的「仓储搬运设备」页）；"
              "三维演示里的厢式货车（只是演示）；周转箱（现有的不适配机器人才买，约 %s 个，在询价清单里是可选项）。" % (N_CELL, N_OLD, N_LATER, format(TOTES, ","))),
    ("数量从哪来", "仓储和搬运设备：仓储系统的现行布局数据（版本 2026-11-21c），和三维页、平面图是同一份数据。天车：三维页的天车路线数据，轨道长是按路线量的。"
              "注塑单机自动化和配套系统：条目名取自《询价清单（按供应商分组）》，数量按 %d 台注塑机每台一套。RFID：读写器按工作站、注塑机、门的个数，标签按周转箱数。" % N_CELL),
    ("「现有 / 新增」怎么看", "新增 = 现行方案里要新上的；待确认、利旧、现有为主 = 要等现场或生产部核过才知道买多少（底色标黄，数量写「约…」「待定」的也标黄）；自建 = 我方自己做的软件。"),
    ("哪些定了型号", "只有三样：箱式仓储机器人（海柔 A42）、搬运 AMR（海柔 A3-G）、叉车机器人（海康 F4U-1000）。其余只有数量和位置，型号待厂家定。"),
    ("要注意", "① 《询价清单（按供应商分组）》2026-11-23 已按现行方案更新（机器人货架 %s 箱位、叉车机器人和托盘货架、垂直输送机和天车、RFID，连廊双层辊道输送线和两端防火卷帘），和这张表的数量取自同一份布局数据。"
            "② 天车是示意，路线和台数没有经过厂家设计。③ 两栋 1F 的外壳和柱网按装修公司实测图（2026-11-14），楼上按装修平面布置图；梁下净高（楼面到最低的梁底）是 2026-11-13 提供的：一层 %.1f m、二层 %.1f m、三层 %.1f m，"
            "机器人、货架、叉车门架、天车都要按这个高度核（海柔 A42 标准高 4.32 m 进不了一层，要定制）。④ 这张表没有价格。"
            % (format(W["SLOT_COUNT"], ","), W["BEAM_CLEAR"]["F1"], W["BEAM_CLEAR"]["F2"], W["BEAM_CLEAR"]["F3"])),
    ("怎么更新", "布局改了以后重新运行 模型/make_smart_equipment_xlsx.py，数量会跟着现行数据变。"),
]
wn.cell(1, 1, "说明").font = f_t
for i, (k, v) in enumerate(NOTES, 3):
    a, b = wn.cell(i, 1, k), wn.cell(i, 2, v)
    a.font, b.font = f_b, f_n
    a.alignment = b.alignment = WRAP
    wn.row_dimensions[i].height = 16 * math.ceil(len(v) / 52.0) + 6
wn.column_dimensions["A"].width, wn.column_dimensions["B"].width = 18, 110

tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print("saved", OUT, n, "行")
