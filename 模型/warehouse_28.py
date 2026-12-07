# -*- coding: utf-8 -*-
"""28栋1F 仓库分区与货位（2026-11-06，按 11-05 工厂布局会议纪要 + 金蝶 KY 数据重排）。

依据
- 会议纪要：搬运能耗 = 重量 × 路线长度；高频、轻的料放前面（靠货梯和发料口），重的、低频的放后面；螺丝等散件用平面货架；
  每个货位贴 NFC；参考医院药房（长条货架 + 点位编号 + 自动调货）和智能售货柜；货物两级流转；比较横向、竖向两种排法。
- 数据：模型/wh28_kd.json（wh28_kd_extract.py 从金蝶单据重算；范围 = KY 开头的仓 + 电子类、电池类仓，11-06）。
  金蝶没有单重和尺寸（填写率 0%），先按出库次数排；重量 × 距离的列留空，仓库同事补单重后自动算出来。
- 11-06：组装物料仓、成品 / 半成品仓、ACR 立体库三类都调，全部放 28栋1F。
- 结构（11-07）：只有承重墙（柱网，同 layout.ts 的 XS / YB）、楼梯间、货梯不能动，其余墙、附房、门洞都能拆砌；ACR 货架、AMR 入库口不动（WMS 仿真沿用）。
- 11-07：药房式拣选区不要（并入成品仓）；工作站南北一列、操作员面朝西；北进南出（西北卷帘门 RFID 入库、西南门重新打开做 RFID 出库）；
  电池仓挪进原电房。
- 11-09 晚（截图「按这样分区调整」）：东西分——机器人货架挪到东半边（5 排加长到 46 列），成品仓放西半边一直到西南出货门；
  原工作站位置改来料检测；工作站排到货架北头；退货区、不合格品区不隔断，地面画线。
- 11-10：检验区做隔断，门要大一些（北门、东门各 3.0 m 宽）。
- 11-10（截图）：「不需要主通道给人，那里还能再做两排成品仓，成品的货物间隔 2 m 就好了」——主通道取消改放成品货架，巷道 2.6 → 2.0 m；
  检验区东门外（成品仓北头）留物流通道接工作站和备料区。
- 11-10（重排）：「现在包材需要 200 个平方的面积，压缩工作站操作区，以及为什么需要两条的 ACR 缓冲区」「我允许你重排现有所有设计，
  不要浪费空间，并且同时满足那个最新的 xlsx 需求，要搞清楚哪些是刚需哪些是可选再分配空间」。需求表 = 新厂房各部门需求调查（总表261029）「2仓库」页：
  成品仓 200、电子仓 50、半成品仓 80、电池仓 30、塑胶 / 五金 / 线材 / 包材 / 硅胶 / 布料 / 不良品仓合计 800、收货 50、检验 50、备料 50、办公 15（合计 1,325 ㎡，
  比 28栋1F 扣掉楼梯、货梯、洗手间后的约 1,220 ㎡ 还大，不可能每项都按地面面积给）。
  刚需（按面积给足）：成品仓 200、包材仓 200（11-10）、检验区 50（28栋用电需求表：IQC 4 台电脑 + 10 台来料检设备）、收货 50、备料 50、
    电池仓 30（防爆、防火分隔）、退货 / 不合格品分区（规范第 29、88 条）、两个外门和南墙 AMR 门前的通道。
  可选 / 换形式：电子仓 50、半成品仓 80、塑胶 / 五金 / 线材 / 硅胶 → 进 ACR 料箱（立体存，不占 730 ㎡ 地面；电子料用防静电箱放 A 区）；
    办公 15 → 并进工作站；布料 → 包材仓里 2 格层板；ACR 第二条横通道（南主通道）→ 取消；洗手间按楼上位置缩到 lx 13.8–18.0。
  做法：ACR 南主通道只留东边三条巷道那一段（入库口、空箱架挪到东头），西边三条巷道改尽头式、货架排到南头（三种做法的比较见 SOUTH_FROM）；
    两头各加一排单面货架（7 排 12 面）、整体南移，北头腾给包材仓；
    检验区放大回 50 ㎡、挪到收货区正南（成品仓北头）；工作站三台并排（间距 2 m）、办公桌排在东边。
  11-10 看过对比后定：南主通道「只留东半段」；电子仓「不隔，进 ACR」（机器人货架区要按电子料控温湿度、防静电）。
- 11-11：「两栋楼的电房都不能够拆除，都需要还原回去」。东南角电房 [18.0, 0.2, 26.8, 3.8] 恢复，电池仓仍在东北角；AMR 排队充电收进南墙门洞那一间，
  入库输送线贴电房北墙，东边南主通道北移 0.9 m（货架从第 12 列起），输送线挡住的两条尽头式巷道南头 3 列不用（数值在 layout.ts）。
- 11-10：「仓库布局要考虑到承重柱，尽量利用空间」。柱子 0.5 m 见方，在 lx 0 / 9 / 18 / 27 × ly 0 / 3.6 / 10.73 / 17.87 / 25.0 / 32.13 / 39.27 / 46.4 / 50。
  做法：货架排、隔墙压在柱列上（R1 压 lx 9、R4 压 lx 18，检验区东墙、洗手间 / 电池仓隔墙压柱列），柱子落在货架里或巷道边，不落在巷道、车道中间；
  R4 的柱子只占东半边，西面那几列箱位照用；货架北头收到 ly 24.7，让开 ly 25.0 那排柱子。check() 逐个箱位、逐排货架、逐条巷道和车道核对柱子。

存放
- 小件料（电子、线材、硅胶、五金、塑胶、半成品）全部进 ACR 料箱，按 ABC 分区；包材、布料上层板；成品上托盘货架；层板货位、托盘位贴 NFC。

坐标：28栋局部 (lx, ly)，lx 从西墙往东 0–27，ly 从南墙往北 0–50（同 layout.ts）。
用法：python -X utf8 模型/warehouse_28.py
  → 无人仓储系统/server/src/layout/wh28.ts（生成文件，勿手改；layout.ts 引用）
  → 模型/wh28_plan.json（平面图标注、网页用）
  → 布局规划/28栋仓库分区与货位方案_<日期>.xlsx
之后：重建后端 → node 模型/export_wms_layout.mjs → Blender（factory_layout_v2）→ make_layout_plans_v2.py → make_plans_pdf.py。
"""
import collections
import datetime
import heapq
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TS_OUT = os.path.join(ROOT, "无人仓储系统", "server", "src", "layout", "wh28.ts")
JSON_OUT = os.path.join(HERE, "wh28_plan.json")
DATE = "20261106"
XLSX_OUT = os.path.join(ROOT, "布局规划", "28栋仓库分区与货位方案_%s.xlsx" % DATE)


def load_wms():
    src = open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read()
    g = {"json": json}
    exec(src, g)
    return g["WMS"]


WMS = load_wms()
KD = json.load(open(os.path.join(HERE, "wh28_kd.json"), encoding="utf-8"))
XS, YB = WMS["XS"], WMS["YB"]
INNER = (0.2, 0.2, 26.8, 49.8)

# ====================================================================== 分区（局部 [lx0, ly0, lx1, ly1]）
# kind：wall 隔墙房间 | open 开敞区（地面画线）| walk 通道 | core 现有楼梯、货梯、电房
ROOMS = [
    # 沿革（11-07 到 11-10 上午）见文件头；下面是 11-10 重排后的分区。结构（柱、楼梯间、货梯）、北进南出、东北角没有出口、东西分这几条不变
    dict(name="楼梯（现有）", kind="core", rects=[[0.2, 0.2, 9.2, 3.8]]),
    dict(name="AMR 通道", kind="walk", rects=[[9.2, 0.2, 14.2, 3.8]],
         note="南墙门洞接连廊：AMR 进出车道（lx 12.0 进、13.4 出）和人、地牛去 26栋 共用，横穿处画斑马线"),
    # 11-11「两栋楼的电房都不能够拆除，都需要还原回去」：东南角电房恢复（11-09 方案 C 拆掉的那间）。AMR 区只剩南墙门洞这一间（lx 9.2–18.0），
    # 入库输送线改成贴电房北墙的一条长线 ly 3.95–4.85（数值在 layout.ts：INBOUND / STAND / AMR_LOOP / AMR_QUEUE；这里的两个分区和 wh28.ts 里的是手工同步的）
    dict(name="AMR 排队充电 / 入库输送线", kind="open", rects=[[14.2, 0.2, 18.0, 3.8], [12.385, 3.8, 26.8, 4.85]],
         note="11-11 电房恢复后：AMR 只在南墙门洞这一间里转（进门到放箱车道放满箱、取空箱，东头掉头，回程车道出门），排队充电位 4 个；入库输送线贴电房北墙（lx 12.45–24.4，上层进满箱、下层回空箱），仓储机器人在东边南主通道上取箱、放空箱；机器人区，人员不进"),
    dict(name="电房（现有）", kind="core", rects=[[18.0, 0.2, 26.8, 3.8]],
         note="配电房，消防图上的现有房间，不能拆（11-11）；11-09 方案 C 拆过，现在恢复原位。门不在北墙（11-11），输送线可以贴北墙走；门具体在哪一面待现场确认"),
    dict(name="出货通道", kind="walk", rects=[[0.2, 3.8, 3.4, 10.8]],
         note="西南出货门（原封住的门洞重新打开，RFID 出库门）前：成品、退供应商、报废都从这里出"),
    dict(name="出货待发区", kind="open", rects=[[3.4, 3.8, 8.2, 6.2]], note="装车前的托盘（6 个）；RFID 出库门读到再出"),
    dict(name="南侧通道", kind="walk", rects=[[3.4, 6.2, 11.0, 7.9], [8.2, 3.8, 11.0, 6.2]],
         note="出货通道 → 南墙门 → 连廊去 26栋（地牛、堆高车）；成品仓东巷道、西巷道的南口都接在这条线上；东边是机器人货架 R2 的背面（11-10 重排）"),
    # 成品仓（11-10 重排）：西墙一排单面（朝东 8 格）、中间一排双面（各 6 格）、东边一排单面（朝西 9 格，背靠 lx 9 柱列和机器人货架 R1），巷道 2.0 m；
    # 东巷道一直通到南侧通道（原来要绕过退货区）；北头留 2.1 m 横通道（ly 32.4–34.5）接物流通道
    dict(name="成品仓", kind="open", need=200, rects=[[0.2, 10.8, 3.4, 34.5], [3.4, 16.1, 5.6, 34.5], [5.6, 7.9, 8.7, 34.5]],
         note="横梁式托盘货架 3 层，南北向排（11-09），西墙一排单面 + 中间一排双面 + 东边一排单面共 174 托位，巷道 2.0 m（11-10，堆高车按 2.0 m 直角堆垛通道选型）；"
              "11-10 重排：面积按需求表给到 200 ㎡，东巷道直通南侧通道，北头 2.1 m 横通道接物流通道；成品从货梯下来经物流通道进来，出货往南到西南出货门"),
    # 退货区、不合格品区（11-09 晚：不隔断，地面画线 + 标牌）：11-10 重排挪到中间双面排的南头，两条巷道都够得着
    dict(name="退货区", kind="open", rects=[[3.4, 7.9, 5.6, 12.0]],
         note="退货、召回品单独存放（医疗器械规范第 29 条分区）；11-09 晚：不隔断，地面画线标出；挨着西南出货门，退供应商的直接出"),
    dict(name="不合格品区", kind="open", rects=[[3.4, 12.0, 5.6, 16.1]],
         note="来料、成品不合格品和报废品（金蝶报废仓、生产不良品仓、客退仓的货）；11-09 晚：不隔断，地面画线标出，挂标识牌（规范第 88 条）；报废从西南出货门出"),
    dict(name="物流通道", kind="walk", rects=[[9.0, 31.8, 11.5, 40.4], [8.7, 32.4, 9.0, 34.5]],
         note="货梯、备料区 → 成品仓北头横通道（地牛、电动堆高车）；检验区东门（合格出）→ 工作站上架、包材仓；宽 2.5 m（柱子处 2.25 m）；11-10 重排后在检验区东墙外"),
    # 检验区（11-10 重排）：按需求表放回 50 ㎡（当天上午要求缩到 24 ㎡，下午要求按需求表重排；28栋用电需求表里 IQC 有 4 台电脑 + 10 台来料检设备）。
    # 收货区正南、成品仓北头，西面外墙，新砌南、北、东三面；东墙压在 lx 9 柱列上。北门对收货区（待检进），东门对物流通道（合格出），各 3.0 m（11-10「门要大一些」）
    dict(name="检验区", kind="wall", need=50, rects=[[0.2, 34.5, 9.0, 40.2]],
         doors=[[3.0, 40.2, 6.0, 40.2], [9.0, 35.6, 9.0, 38.6]],
         note="来料检测 / IQC，隔断围起来（11-10），11-10 重排按需求表放回 50 ㎡（用电需求表：4 台电脑 + 10 台来料检设备）：北门对收货区（待检进）、"
              "东门对物流通道（合格出，去工作站上架、包材仓），两个门都 3.0 m 宽，地牛拉整托进出；南面不开门，检验区不当过道"),
    dict(name="工作站操作区", kind="open", need=15, rects=[[9.4, 29.25, 19.7, 31.8]],
         note="兼仓库办公（11-07）：11-10 重排压缩——三个工作站并排（间距 2.0 m）在货架北头，机器人从北主通道往北停靠，操作员面朝南；3 张办公桌排在工作站东边；背后是包材仓第一条巷道"),
    dict(name="收货区", kind="open", need=50, rects=[[0.2, 40.2, 9.0, 46.2]], note="西北卷帘门（RFID 入库门）；待检"),
    dict(name="备料 / 发料区", kind="open", need=50, rects=[[9.0, 40.4, 17.6, 46.2]],
         note="发料口：正对货梯门，垂直输送机进箱口在西边 2 m；配好的料从这里上 28栋楼上，去 26栋 的走物流通道、成品仓巷道、南侧通道；洗手间门也开在这一区"),
    # 包材仓（11-10「包材需要 200 个平方」）：原包材拣选区 71 ㎡ + 原通道 + 机器人区北头腾出来的地方。重型层板横向排（排沿东西），
    # 巷道 2.0 m、西头敞开接物流通道 / 备料区、东头靠墙；lx 18 的两根柱子（ly 32.13、39.27）落在巷道边上
    dict(name="包材仓", kind="open", need=200, rects=[[11.5, 31.8, 26.8, 40.4], [17.6, 40.4, 26.8, 46.4], [19.7, 29.7, 26.8, 31.8]],
         note="包材出库占 15%，第二多；轻、体积大，进不了料箱，用重型层板一料一位（11-10：需要 200 ㎡）。横向 5 排 41 格约 490 个货位，A 类包材 468 个料号都有位；"
              "西头 2 格放布料；B / C 类要一位多料或加高到 5 层，待仓库定"),
    dict(name="楼梯 / 货梯（现有）", kind="core", rects=[[0.2, 46.2, 13.8, 49.8]]),
    # 洗手间（11-10「加，放货梯东边」）：11-10 重排东墙收到 lx 18.0（和楼上洗手间 lx 13.8–18.0 上下对齐，墙压在 lx 18 柱列上），让电池仓够 30 ㎡
    dict(name="洗手间", kind="wall", rects=[[13.8, 46.4, 18.0, 49.8]], doors=[[14.4, 46.4, 15.4, 46.4]],
         note="新建（11-10）：货梯东边、楼上洗手间正下方（lx 13.8–18.0，排水立管直通），门朝南对备料区"),
    dict(name="电池仓", kind="wall", need=30, rects=[[18.0, 46.4, 26.8, 49.8]], doors=[[20.0, 46.4, 21.5, 46.4]],
         note="东北角（11-09 方案 C）：北、东是外墙，南、西两面防火隔墙，防火门开南墙对包材仓北巷道；防爆空调；11-10 重排西墙挪到 lx 18 柱列，面积够需求 30 ㎡；锂电池在尽端角落，要消防设计确认"),
]
for r in ROOMS:
    r.setdefault("doors", [])

# ====================================================================== 货架类型（尺寸是常用规格，待仓库按现有货架实量）
TYPES = {
    "pick_e": dict(name="中型层板货架（电子）", depth=0.6, bay=2.0, h=2.0, levels=6, per_level=4, nfc=True),
    "pick": dict(name="中型层板货架", depth=0.6, bay=2.0, h=2.0, levels=5, per_level=4, nfc=True),
    "flat": dict(name="平面货架（零件盒）", depth=0.6, bay=2.0, h=2.0, levels=6, per_level=10, nfc=True),
    "heavy": dict(name="重型层板货架", depth=0.8, bay=2.0, h=2.4, levels=4, per_level=3, nfc=True),
    "pallet": dict(name="横梁式托盘货架", depth=1.1, bay=2.7, h=3.6, levels=3, per_level=2, nfc=True),
}
GOLDEN = {5: (2, 3, 4), 6: (2, 3, 4, 5), 4: (2, 3), 3: (1, 2)}   # 好拿的层（0.5–1.5 m）


def row_pattern(orient, start, tokens, s0, s1, bay):
    """tokens: ('S', 宽, 朝向) | ('D', 宽) | ('A', 宽)；沿横向（NS 排是 x、EW 排是 y）排开，沿排长方向 s0–s1 按 bay 分格。
    返回单元列表：每个单元 = 一面的一格（双面排拆成背靠背两个单元）。"""
    units = []
    pos = start
    nb = int((s1 - s0 + 1e-6) // bay)
    for tk in tokens:
        w = tk[1]
        if tk[0] == "A":
            pos += w
            continue
        faces = [(pos, pos + w, tk[2])] if tk[0] == "S" else \
            [(pos, pos + w / 2, "W" if orient == "NS" else "S"), (pos + w / 2, pos + w, "E" if orient == "NS" else "N")]
        for a, b, face in faces:
            for i in range(nb):
                c0, c1 = s0 + i * bay, s0 + (i + 1) * bay
                rect = [a, c0, b, c1] if orient == "NS" else [c0, a, c1, b]
                units.append(dict(rect=[round(v, 3) for v in rect], face=face, i=i))
        pos += w
    return units


def block_pharmacy(orient):
    """11-06 工作站挪走以后，主通道改到这一区西边（lx 8.95–11.4），货架从 lx 11.4 起"""
    if orient == "NS":   # 竖向：排沿南北，巷道朝北对着发料区；西面那一面朝主通道
        return row_pattern("NS", 11.4, [("D", 1.2), ("A", 1.5), ("D", 1.2), ("A", 1.5), ("S", 0.6, "W")], 31.0, 39.0, 2.0)
    return row_pattern("EW", 31.0, [("S", 0.6, "N"), ("A", 1.5), ("D", 1.2), ("A", 1.5), ("D", 1.2), ("A", 1.5), ("S", 0.6, "S")],
                       11.4, 17.4, 2.0)


def block_pack():
    """包材仓（11-10 重排，约 200 ㎡）：横向排（排沿东西）。从南往北：
    S3 单面朝北（ly 29.7–30.5，东头，背靠机器人充电位）｜巷道（工作站操作员背后，到 33.8）｜D4 双面 33.8–35.4｜巷道 2.0｜D3 双面 37.4–39.0｜
    巷道（到 41.2，西半段接备料区）｜D2 双面 41.2–42.8（只有东半段）｜巷道 2.8（电池仓门前）｜S1 单面靠北墙 45.6–46.4（让开电池仓门）。
    lx 18 的柱子：ly 32.13 那根在第一条巷道南边，ly 39.27 那根贴着 D3 北面；竖向排的话这两根都会落在巷道中间，所以不再比较横竖。
    D4 最西一格（两面）给布料（block N），其余是包材（block K）。"""
    units = []
    for u in row_pattern("EW", 33.8, [("D", 1.6), ("A", 2.0), ("D", 1.6)], 12.7, 26.7, 2.0):
        u["block"] = "N" if u["i"] == 0 and u["rect"][1] < 36.0 else "K"
        units.append(u)
    for u in row_pattern("EW", 41.2, [("D", 1.6)], 18.7, 26.7, 2.0) + row_pattern("EW", 45.6, [("S", 0.8, "S")], 22.7, 26.7, 2.0) + \
            row_pattern("EW", 29.7, [("S", 0.8, "N")], 20.7, 26.7, 2.0):
        u["block"] = "K"
        units.append(u)
    return units


def fixed_units():
    """不比较朝向的货架：电池仓、成品托盘货架"""
    out = []
    for u in row_pattern("EW", 49.2, [("S", 0.6, "S")], 19.3, 25.3, 2.0):     # 电池仓层板靠北墙
        u.update(block="BAT", type="pick"); out.append(u)
    # 成品托盘货架（11-10 重排）：南北向（11-09「成品全部横着放」）、巷道 2.0 m（11-10）。
    # 西墙一排单面朝东 8 格（ly 10.8 起，让开西南出货门前 1.5 m）；中间一排双面各 6 格（ly 16.1 起，南头是退货区、不合格品区）；
    # 东边一排单面朝西 9 格（ly 8.0 起，背靠 lx 9 柱列，柱子 8.75 起）；北头到 32.3–32.4，再往北 2.1 m 是横通道
    for u in row_pattern("NS", 0.3, [("S", 1.1, "E")], 10.8, 32.45, 2.7):
        u.update(block="FG", type="pallet"); out.append(u)
    for u in row_pattern("NS", 3.4, [("D", 2.2)], 16.1, 32.35, 2.7):
        u.update(block="FG", type="pallet"); out.append(u)
    for u in row_pattern("NS", 7.6, [("S", 1.1, "W")], 8.0, 32.35, 2.7):
        u.update(block="FG", type="pallet"); out.append(u)
    return out


# 托盘地面位（不上货架）：电池仓整箱 2 个（东北角东头）、西南出货待发 6 个
FLOOR_PALLETS = [dict(block="BAT", rect=[25.6, 46.75 + 1.2 * k, 26.6, 47.75 + 1.2 * k]) for k in range(2)] + \
                [dict(block="SHIP", rect=[3.9 + 1.4 * i, 3.95 + 1.15 * j, 5.1 + 1.4 * i, 4.95 + 1.15 * j]) for j in range(2) for i in range(3)]

# ====================================================================== 关键点
P_SEND = (10.4, 43.0)      # 发料口：备料区里，货梯门 lx 10.4–12.8 前
P_LIFT = (11.6, 45.9)      # 货梯门（成品从楼上下来）
P_EXIT = (1.0, 7.2)        # 西南出货门（11-07 北进南出：成品、退货、报废都从这里出）
P_NW = (0.5, 42.8)         # 西北卷帘门（只进；疏散也走这里）。11-09：东北角没有出口（按实拍）
P_NE_CORNER = (26.2, 44.6)  # 包材仓北巷道东头（东北角离外门最远的一头；电池仓在它北边）
P_SOUTH = (11.4, 1.0)      # 南墙 AMR 门（去 26栋）
# 机器人货架（数值同 layout.ts，check() 里核对）：11-10 重排 7 排 × 41 列，ly 3.9–24.7；北主通道 NY = 26.7（唯一的横通道），工作站、待命、充电停靠位 ly 28.6
ACR_COLS = 41
ACR_Y0, ACR_Y1 = 3.9, 3.9 + ACR_COLS * 0.5 + 0.3          # 北头收在 ly 25.0 那排柱子以南
# 11-10 按海柔真实车身（A42 1.75 × 1.0 m）：北主通道 NY 26.45、两条车道 NY ± 0.6（车身 25.35–27.55），停靠位不动（28.6，车身 27.73–29.48），
# 设备（工作站货架、充电桩）让到车头前 0.9 m；南头输送线 ly 3.5、取箱位 4.9、南主通道 7.1 ± 0.6，通南主通道的货架从第 10 列起
ACR_NY = ACR_Y1 + 1.75
ACR_DOCK = ACR_NY + 2.15
ACR_HALF_L, ACR_HALF_W, LANE_HALF = 0.875, 0.5, 1.1
# 工作站（11-10 重排压缩）：三台并排在货架北头西段（间距 2.0 m），朝北（u = 机器人 → 操作员）；机器人从北主通道在各站 x 直接往北开进停靠位，
# 货架在停靠位北边 1.1 m，操作员在 2.95 m 处面朝南；waitLy = 等本站空出来时停在北主通道北车道本站正下方
WS = dict(dockX=[10.4, 12.4, 14.4], laneX=[10.4, 12.4, 14.4], dockLy=[round(ACR_DOCK, 3)] * 3, waitLy=[round(ACR_NY + 0.6, 3)] * 3, ux=0, uy=1)
ws_x = lambda i: WS["dockX"][i] if isinstance(WS["dockX"], list) else WS["dockX"]
WS_OPS = [(ws_x(i) + WS["ux"] * 2.95, y + WS["uy"] * 2.95) for i, y in enumerate(WS["dockLy"])]      # 工作站操作员位置
# 机器人区（人不进）：R1 和第一条巷道（南头 ly 8.4 以南让给南侧人行通道）；R2 起往东一直到南头输送线；输送线北边的取箱口；工作站东边的待命、充电位车头
# 南主通道的做法（同 layout.ts 的 SOUTH_FROM，check() 里核对）。11-10 用同一套仿真（scratchpad/simcheck，1 小时、出库任务约 110 箱 / 小时）比过三种：
#   6 = 取消南主通道（全部尽头式，取箱口在巷道南头）：3,680 箱位（R4 西面柱边那 32 个箱位找回来以后 +32，下同），出库完成约 72 箱 / 小时，任务越积越多；
#   3 = 只留东边三条巷道的南主通道（入库口、空箱架挪到东头），西边三条尽头式：约 3,280 箱位，约 105 箱 / 小时——采用（11-10 看过三种的对比后选「只留东半段」）；
#   1 = 除最西一条外都通（两条横通道）：3,040 箱位，约 114 箱 / 小时；重排前是 3,600 箱位、约 115 箱 / 小时。
# 仿真里一条巷道同时只进一台机器人，尽头式巷道进出要走两趟、取箱口还占着巷道，所以慢；厂家的调度能不能同巷多车，要问厂家。
SOUTH_FROM = 3
ACR_AREAS = {
    6: [[8.7, 8.4, 11.055, 29.25], [11.055, 3.9, 26.8, 29.25], [14.2, 3.3, 26.8, 3.9], [19.7, 29.25, 26.8, 29.7]],
    3: [[8.7, 8.4, 11.055, 29.25], [11.055, 3.9, 12.385, 29.25], [12.385, 4.85, 26.8, 29.25], [19.7, 29.25, 26.8, 29.7]],   # 11-11 电房恢复：输送线 ly 3.95–4.85 横在 lx 12.385 以东的货架南头
    1: [[8.7, 8.4, 11.055, 29.25], [11.055, 7.9, 26.8, 29.25], [12.0, 4.95, 26.8, 7.9], [13.9, 3.3, 26.8, 4.95], [19.7, 29.25, 26.8, 29.7]],
}[SOUTH_FROM]
if SOUTH_FROM == 1:                                     # 两条横通道时 R2 从 ly 7.9 起，南侧通道东边界可以到 12.0
    next(r for r in ROOMS if r["name"] == "南侧通道")["rects"] = [[3.4, 6.2, 12.0, 7.9], [8.2, 3.8, 12.0, 6.2]]
AMR_ZONE = [14.2, 0.2, 18.0, 3.8]                       # 11-11 电房恢复：只剩门洞这一间的东半边（原来到东墙 [14.2, 0.2, 26.8, 3.05]）；现行版的 check 还没按它重跑过（layout.ts 现在开着无人版）
ACR_LANES = []                                          # 工作站直接从北主通道停靠，没有单独车道
DESKS = [[15.7, 30.4, 16.7, 31.0], [17.1, 30.4, 18.1, 31.0], [18.5, 30.4, 19.5, 31.0]]   # 仓库办公桌（工作站东边一排，在待命位北边）


def column_rects():
    return [[x - 0.25, y - 0.25, x + 0.25, y + 0.25] for x in XS for y in YB]


def ov(a, b, eps=1e-6):
    return a[0] < b[2] - eps and b[0] < a[2] - eps and a[1] < b[3] - eps and b[1] < a[3] - eps


# ====================================================================== 走路距离（0.1 m 网格，8 邻接 Dijkstra）
G = 0.1
NX, NY = int(27 / G), int(50 / G)


def obstacle_grid(units):
    block = bytearray(NX * NY)

    def fill(r, pad=0.0):
        x0, y0 = max(0, int((r[0] - pad) / G)), max(0, int((r[1] - pad) / G))
        x1, y1 = min(NX, int(math.ceil((r[2] + pad) / G))), min(NY, int(math.ceil((r[3] + pad) / G)))
        for j in range(y0, y1):
            base = j * NX
            for i in range(x0, x1):
                block[base + i] = 1

    fill([0, 0, 27, INNER[1]]); fill([0, INNER[3], 27, 50]); fill([0, 0, INNER[0], 50]); fill([INNER[2], 0, 27, 50])
    for r in ROOMS:
        if r["kind"] == "core":
            for q in r["rects"]:
                fill(q)
        if r["kind"] == "wall" or r.get("fence"):             # 隔墙房间、围网区（11-09）：四边挡住，只留门
            for q in r["rects"]:
                for seg in ([q[0], q[1], q[2], q[1]], [q[0], q[3], q[2], q[3]], [q[0], q[1], q[0], q[3]], [q[2], q[1], q[2], q[3]]):
                    pieces = [seg]
                    for d in r["doors"]:
                        nxt = []
                        for s in pieces:
                            if abs(s[1] - s[3]) < 1e-6 and abs(d[1] - d[3]) < 1e-6 and abs(d[1] - s[1]) < 1e-6:
                                a, b = s[0], s[2]
                                if d[0] > a: nxt.append([a, s[1], min(d[0], b), s[1]])
                                if d[2] < b: nxt.append([max(d[2], a), s[1], b, s[1]])
                            elif abs(s[0] - s[2]) < 1e-6 and abs(d[0] - d[2]) < 1e-6 and abs(d[0] - s[0]) < 1e-6:
                                a, b = s[1], s[3]
                                if d[1] > a: nxt.append([s[0], a, s[0], min(d[1], b)])
                                if d[3] < b: nxt.append([s[0], max(d[3], a), s[0], b])
                            else:
                                nxt.append(s)
                        pieces = nxt
                    for s in pieces:
                        fill([min(s[0], s[2]) - 0.06, min(s[1], s[3]) - 0.06, max(s[0], s[2]) + 0.06, max(s[1], s[3]) + 0.06])
    for c in column_rects():
        fill(c)
    for q in ACR_AREAS + [AMR_ZONE]:
        fill(q)
    for q in ACR_LANES:
        fill(q)
    for i, y in enumerate(WS["dockLy"]):          # 工作站货架 + 操作台（沿 u 0.7–2.45 m，宽 ±0.9 m）
        x, ux, uy = ws_x(i), WS["ux"], WS["uy"]
        xa, ya, xb, yb = x + ux * 0.9 - uy * 0.9, y + uy * 0.9 - ux * 0.9, x + ux * 2.45 + uy * 0.9, y + uy * 2.45 + ux * 0.9
        fill([min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)])
    for d in DESKS:
        fill(d)
    INB, ST = WMS["INBOUND"], WMS["STAND"]
    fill([INB["x0"], INB["ly"] - 0.45, INB["x1"], INB["ly"] + 0.45]); fill([ST["x"] - 0.9, ST["ly"] - 0.45, ST["x"] + 0.9, ST["ly"] + 0.45])
    for v in WMS.get("VLIFTS", []):
        if v["b"] == "28":
            x0, y0, x1, y1 = v["rect"][0] - WMS["WH"]["ox"], v["rect"][1] - WMS["WH"]["oy"], v["rect"][2] - WMS["WH"]["ox"], v["rect"][3] - WMS["WH"]["oy"]
            fill([x0, y0, x1 + 0.7, y1])
    for u in units:
        fill(u["rect"])
    for p in FLOOR_PALLETS:
        fill(p["rect"])
    return block


def dijkstra(block, start):
    INF = float("inf")
    dist = [INF] * (NX * NY)
    si, sj = int(start[0] / G), int(start[1] / G)
    s = sj * NX + si
    if block[s]:
        raise SystemExit("起点在障碍里：%s" % (start,))
    dist[s] = 0.0
    pq = [(0.0, s)]
    steps = [(1, 0, G), (-1, 0, G), (0, 1, G), (0, -1, G), (1, 1, G * 1.4142), (1, -1, G * 1.4142), (-1, 1, G * 1.4142), (-1, -1, G * 1.4142)]
    while pq:
        d, k = heapq.heappop(pq)
        if d > dist[k]:
            continue
        i, j = k % NX, k // NX
        for di, dj, c in steps:
            ii, jj = i + di, j + dj
            if 0 <= ii < NX and 0 <= jj < NY:
                kk = jj * NX + ii
                if block[kk]:
                    continue
                if di and dj and (block[j * NX + ii] or block[jj * NX + i]):
                    continue
                nd = d + c
                if nd < dist[kk]:
                    dist[kk] = nd
                    heapq.heappush(pq, (nd, kk))
    return dist


def dist_at(dist, block, p, r=0.6):
    """p 附近（半径 r）最近的可走格的距离"""
    best = float("inf")
    i0, j0 = int(p[0] / G), int(p[1] / G)
    rr = int(r / G)
    for dj in range(-rr, rr + 1):
        for di in range(-rr, rr + 1):
            i, j = i0 + di, j0 + dj
            if 0 <= i < NX and 0 <= j < NY and not block[j * NX + i]:
                best = min(best, dist[j * NX + i] + G * math.hypot(di, dj))
    return best


def access_point(u):
    x0, y0, x1, y1 = u["rect"]
    f = u["face"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return {"E": (x1 + 0.5, cy), "W": (x0 - 0.5, cy), "N": (cx, y1 + 0.5), "S": (cx, y0 - 0.5)}[f]


# ====================================================================== 料号
SKU_KEYS = ["code", "name", "cat", "out", "abc", "shape", "months", "stock", "qty",
            "last_out", "last_in", "in_n", "qty_ok", "qty_bad", "unit", "whs", "locs", "spec", "attr"]   # 同 wh28_kd.json 的 sku_cols
SKU = [dict(zip(SKU_KEYS, s)) for s in KD["skus"]]
SLOW_BEFORE = "2026-05-01"      # 慢动料：有库存，统计期内出过库，但这天以后没再出库（6 个月没动）


def stock_class(s):
    """搬迁前库存分类：呆滞一 / 二 / 三类、慢动、在用；没库存的返回 None"""
    if not s["stock"]:
        return None
    if not s["last_out"]:                       # 2025-11-01 到 2026-11-05 一次都没出过
        if not s["last_in"]:
            return "呆滞一类"                    # 一年里没进没出
        return "呆滞二类" if s["last_in"] >= SLOW_BEFORE else "呆滞三类"
    return "慢动" if s["last_out"] < SLOW_BEFORE else "在用"
BY_CAT = collections.defaultdict(list)
for s in SKU:
    BY_CAT[s["cat"]].append(s)
for v in BY_CAT.values():
    v.sort(key=lambda s: -s["out"])
GRP = KD["groups"]


def sku_key(s):
    """药房式拣选区里按类别分格（同一格只放一类）；五金散件单列，放平面架"""
    if s["cat"] == "五金" and s["shape"] == "小五金散件":
        return "五金散件"
    return s["cat"]


KEY_TYPE = {"电子": "pick_e", "五金散件": "flat"}
key_type = lambda k: KEY_TYPE.get(k, "pick" if k not in ("包材", "布料") else "heavy")
per_unit = lambda t: TYPES[t]["levels"] * TYPES[t]["per_level"]


def choose_pharmacy(n_units):
    """先放全部 A 类散件（纪要：螺丝等散件放平面货架），再按出库次数从高到低放，放满为止（各类占的格数之和 ≤ 单元数）"""
    cand = [s for c in ("电子", "线材", "硅胶", "五金") for s in BY_CAT[c] if s["out"] > 0]
    cand.sort(key=lambda s: (not (sku_key(s) == "五金散件" and s["abc"] == "A"), -s["out"]))
    cnt = collections.Counter()
    chosen = []
    need = lambda c: sum(math.ceil(n / per_unit(key_type(k))) for k, n in c.items())
    for s in cand:
        k = sku_key(s)
        cnt[k] += 1
        if need(cnt) > n_units:
            cnt[k] -= 1
            continue
        chosen.append(s)
    return chosen, cnt


def positions_of(u, t):
    T = TYPES[t]
    out = []
    for lv in range(1, T["levels"] + 1):
        for c in range(1, T["per_level"] + 1):
            pen = 0.0 if lv in GOLDEN.get(T["levels"], ()) else 1.5
            out.append((lv, c, pen))
    return out


def slot_block(units, skus, dist, block, key_of):
    """单元按到发料口的距离排序；各类按「每格出库次数」从高到低占最近的单元；同类里料号按出库次数放进最近、最好拿的位。"""
    for u in units:
        u["d"] = dist_at(dist, block, access_point(u))
    by_k = collections.defaultdict(list)
    for s in skus:
        by_k[key_of(s)].append(s)
    order = sorted(by_k, key=lambda k: -sum(s["out"] for s in by_k[k]) / max(1, math.ceil(len(by_k[k]) / per_unit(key_type(k)))))
    free = sorted(units, key=lambda u: u["d"])
    slots = []
    by_t = by_k
    for kk in order:
        t = key_type(kk)
        per = per_unit(t)
        k = math.ceil(len(by_k[kk]) / per)
        mine, free = free[:k], free[k:]
        for u in mine:
            u["type"] = t; u["cat"] = kk
        pos = [(u["d"] + pen, u, lv, c) for u in mine for lv, c, pen in positions_of(u, t)]
        pos.sort(key=lambda p: (p[0], p[2], p[3]))
        for s, p in zip(by_t[kk], pos):
            slots.append(dict(sku=s, unit=p[1], level=p[2], cell=p[3], d=p[1]["d"]))
    for u in free:
        u.setdefault("type", "pick")
        u["spare"] = True
    return slots


def cost(slots):
    return sum(sl["sku"]["out"] * sl["d"] for sl in slots)


# ====================================================================== 主流程
def plan():
    fixed = fixed_units()
    results = {}
    best = {}
    # 1) 药房式拣选区：11-07 不要了（腾出来并入成品仓），电子、线材、硅胶、五金都进 ACR
    pu = []
    # 2) 包材仓：11-10 重排后只有横向一种排法（见 block_pack），不再比较横竖
    ku_all = block_pack()
    ku = [u for u in ku_all if u["block"] == "K"]
    blk0 = obstacle_grid(fixed + pu + ku_all)
    dist0 = dijkstra(blk0, P_SEND)
    n0 = len(ku) * TYPES["heavy"]["levels"] * TYPES["heavy"]["per_level"]
    chosen0 = [s for s in BY_CAT["包材"] if s["out"] > 0][:n0]
    slots0 = slot_block(ku, chosen0, dist0, blk0, lambda s: "包材")
    results[("K", "EW")] = results[("K", "NS")] = dict(units=ku, slots=slots0, cost=cost(slots0), n=len(chosen0))
    best["K"] = "EW"

    # 3) 定稿：全部货架，重算距离
    units = fixed + pu + ku_all
    blk = obstacle_grid(units)
    d_send = dijkstra(blk, P_SEND)
    d_exit = dijkstra(blk, P_EXIT)
    d_lift = dijkstra(blk, P_LIFT)
    d_south = dijkstra(blk, P_SOUTH)
    d_nw = dijkstra(blk, P_NW)
    slots = []
    # 包材：用定稿网格重新排一次（邻区的货架会改变少量距离）
    taken = set()
    cnt = {}
    pk = [s for s in BY_CAT["包材"] if s["out"] > 0]
    nK = len(ku) * TYPES["heavy"]["levels"] * TYPES["heavy"]["per_level"]
    slots += slot_block(ku, pk[:nK], d_send, blk, lambda s: "包材")
    taken |= set(s["code"] for s in pk[:nK])
    # 北墙层板架（11-09 晚东西分，原西侧层板挪到原检验区）：北墙 2 格放布料（只供 26栋2F），东西两侧 2 格包材接着包材拣选区排
    nu = [u for u in units if u["block"] == "N"]
    for u in nu:
        u["d"] = dist_at(d_send, blk, access_point(u))
        u["d_south"] = dist_at(d_south, blk, access_point(u))
    cloth_u = nu                                 # 11-10 重排：N 块全部放布料（包材仓 D4 最西一格的两面）
    pack_u = []
    per_h = TYPES["heavy"]["levels"] * TYPES["heavy"]["per_level"]
    cloth = [s for s in BY_CAT["布料"] if s["out"] > 0][:len(cloth_u) * per_h]
    pos = sorted([(u["d_south"] + pen, u, lv, c) for u in cloth_u for lv, c, pen in positions_of(u, "heavy")], key=lambda p: p[0])
    for s, p in zip(cloth, pos):
        slots.append(dict(sku=s, unit=p[1], level=p[2], cell=p[3], d=p[1]["d"], d_south=p[1]["d_south"]))
    for u in cloth_u:
        u["cat"] = "布料"; u["type"] = "heavy"
    pack2 = pk[nK:nK + len(pack_u) * per_h]
    pos = sorted([(u["d"] + pen, u, lv, c) for u in pack_u for lv, c, pen in positions_of(u, "heavy")], key=lambda p: p[0])
    for s, p in zip(pack2, pos):
        slots.append(dict(sku=s, unit=p[1], level=p[2], cell=p[3], d=p[1]["d"]))
    for u in pack_u:
        u["cat"] = "包材"; u["type"] = "heavy"
    taken |= set(s["code"] for s in cloth) | set(s["code"] for s in pack2)
    nK += len(pack2)
    # 电池仓：出库最多的电池放层板，其余整箱放托盘位
    bu = [u for u in units if u["block"] == "BAT"]
    for u in bu:
        u["d"] = dist_at(d_send, blk, access_point(u)); u["cat"] = "电池"
    bat = [s for s in BY_CAT["电池"] if s["out"] > 0][:len(bu) * 20]
    pos = sorted([(u["d"] + pen, u, lv, c) for u in bu for lv, c, pen in positions_of(u, "pick")], key=lambda p: p[0])
    for s, p in zip(bat, pos):
        slots.append(dict(sku=s, unit=p[1], level=p[2], cell=p[3], d=p[1]["d"]))
    taken |= set(s["code"] for s in bat)
    # 成品托盘货架：到货梯门（成品从楼上下来）、西南出货门的距离
    for u in units:
        if u["block"] == "FG":
            u["d_exit"] = dist_at(d_exit, blk, access_point(u)); u["d_lift"] = dist_at(d_lift, blk, access_point(u)); u["cat"] = "成品"
    # 工作站 → 发料口（ACR 来的货，人只走这一段）
    ws_d = [dist_at(d_send, blk, p) for p in WS_OPS]
    zone_d = dict(
        receive=dist_at(d_send, blk, (3.6, 42.7)), qc=dist_at(d_send, blk, (4.0, 37.3)),
        ws=sum(ws_d) / len(ws_d), south=dist_at(d_send, blk, P_SOUTH), exit=dist_at(d_send, blk, P_EXIT),
        lift_to_exit=dist_at(d_lift, blk, P_EXIT),
    )
    # 11-09 疏散：到最近的外门（西北卷帘门、西南门）走多远；机器人区、隔间里不算
    ev = [a if a < b else b for a, b in zip(d_nw, d_exit)]
    vmax, kmax = max((v, k) for k, v in enumerate(ev) if v < float("inf"))
    zone_d.update(evac_ne=min(dist_at(d_nw, blk, P_NE_CORNER), dist_at(d_exit, blk, P_NE_CORNER)), evac_max=vmax)
    evac_far = (round((kmax % NX + 0.5) * G, 1), round((kmax // NX + 0.5) * G, 1))
    far_name = next((r["name"] for r in ROOMS for q in r["rects"] if q[0] <= evac_far[0] <= q[2] and q[1] <= evac_far[1] <= q[3]),
                    "lx %.1f / ly %.1f" % evac_far)
    return dict(units=units, slots=slots, results=results, best=best, zone_d=zone_d, taken=taken, pharm_cnt=dict(cnt),
                evac_far=evac_far, evac_far_name=far_name)


# ====================================================================== ACR 立体库：按列、层分 A / B / C 区
ACR_RULE = dict(aCol=ACR_COLS - 9, aMaxLevel=6, cCol=10, cLevel=8)      # 11-10 重排每排 41 列：A 区 = 北头 10 列（靠工作站）1–6 层，C 区 = 南头 10 列 + 第 8 层


def acr_zone(col, level):
    if level >= ACR_RULE["cLevel"] or col <= ACR_RULE["cCol"]:
        return "C"
    if col >= ACR_RULE["aCol"] and level <= ACR_RULE["aMaxLevel"]:
        return "A"
    return "B"


def acr_summary():
    z = collections.Counter()
    for code, x, y, h in WMS["SLOTS"]:
        _, _, col, lv = code.split("-")
        z[acr_zone(int(col), int(lv))] += 1
    return dict(z)


# ====================================================================== 输出
def unit_code(u, idx):
    pre = dict(P="Y", K="B", N="BN", W="X", BAT="D", FG="C", SHIP="S")[u["block"]]
    return "%s%02d" % (pre, idx)


def label_units(units):
    """单元编号：每块从离发料口最近的开始编（拣选员按编号找）"""
    by = collections.defaultdict(list)
    for u in units:
        by[u["block"]].append(u)
    for b, lst in by.items():
        key = (lambda u: u.get("d_exit", 0)) if b == "FG" else (lambda u: u.get("d", 0))
        for k, u in enumerate(sorted(lst, key=key), 1):
            u["code"] = unit_code(u, k)


def write_ts(P, acr):
    units = P["units"]
    rooms = []
    for r in ROOMS:
        d = dict(name=r["name"], kind=r["kind"])
        if r.get("need"):
            d["need"] = r["need"]
        if r.get("note"):
            d["note"] = r["note"]
        d["rects"] = r["rects"]
        if r["doors"]:
            d["doors"] = r["doors"]
        if r.get("fence"):
            d["fence"] = True
        rooms.append(d)
    shelves = []
    for u in sorted(units, key=lambda u: u["code"]):
        T = TYPES[u["type"]]
        shelves.append(dict(code=u["code"], block=u["block"], type=u["type"], cat=u.get("cat") or "", rect=u["rect"], face=u["face"],
                            levels=T["levels"], h=T["h"], pos=T["levels"] * T["per_level"], spare=bool(u.get("spare"))))
    fp = [dict(block=p["block"], rect=p["rect"]) for p in FLOOR_PALLETS]
    types = {k: dict(name=v["name"], depth=v["depth"], bay=v["bay"], h=v["h"], levels=v["levels"], perLevel=v["per_level"]) for k, v in TYPES.items()}
    J = lambda o: json.dumps(o, ensure_ascii=False)
    txt = f"""// 生成文件，勿手改：python -X utf8 模型/warehouse_28.py（28栋1F 仓库分区与货位，2026-11-06 按会议纪要和金蝶 KY 数据重排）
// 局部坐标 [lx0, ly0, lx1, ly1]，同 layout.ts。货架单元 = 一面的一格；face 是拣货的一面。

export interface WhRoom {{ name: string; kind: 'wall' | 'open' | 'walk' | 'core'; need?: number; note?: string; rects: number[][]; doors?: number[][]; fence?: boolean }}
export interface WhShelf {{ code: string; block: string; type: string; cat: string; rect: number[]; face: 'N' | 'S' | 'E' | 'W'; levels: number; h: number; pos: number; spare: boolean }}

export const ROOMS28: WhRoom[] = {J(rooms)};
export const SHELF_TYPES: Record<string, {{ name: string; depth: number; bay: number; h: number; levels: number; perLevel: number }}> = {J(types)};
export const SHELVES28: WhShelf[] = {J(shelves)};
/** 托盘地面位：电池仓整箱、成品待发 */
export const FLOOR_PALLETS28: Array<{{ block: string; rect: number[] }}> = {J(fp)};
/** ACR 立体库分区：A = 北头（靠工作站）第 {ACR_RULE['aCol']}–{ACR_COLS} 列的 1–{ACR_RULE['aMaxLevel']} 层；C = 南头 1–{ACR_RULE['cCol']} 列和第 {ACR_RULE['cLevel']} 层；其余 B */
export const ACR_RULE = {J(ACR_RULE)};
export const ACR_ZONE_COUNT: Record<string, number> = {J(acr)};
/** 发料口（备料区里，货梯门和垂直输送机之间）、货梯门、西南出货门、南墙门（28栋东北角没有出口，11-09） */
export const WH28_POINTS = {J(dict(send=P_SEND, lift=P_LIFT, exit=P_EXIT, south=P_SOUTH))};
/** 工作站（11-10 重排：货架北头西段三台并排、朝北，兼仓库办公）：dockX / dockLy 机器人停靠点（dockX、laneX 每站一个），laneX 机器人进站的 x，waitLy 机器人等站位置，(ux, uy) 机器人 → 操作员方向 */
export const WH28_WS = {J(WS)};
/** 仓库办公桌（工作站东边一排） */
export const WH28_DESKS: number[][] = {J(DESKS)};
"""
    tmp = TS_OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    os.replace(tmp, TS_OUT)
    return shelves


def main(list_path=None, new_list=False):
    """list_path：仓库填好的呆滞料清单（文件名随意），读回意见后在「容量核对」底部加「按清单」两行重核，另出「清单填写情况」页。
    new_list：重出空白清单（旧的改名 _旧版_<时分>.xlsx 留着）。默认清单已存在就不碰它，免得覆盖正在填的那份。"""
    import wh28_dead_stock
    decisions = problems = None
    if list_path:
        decisions, problems = wh28_dead_stock.read(list_path)
    P = plan()
    label_units(P["units"])
    acr = acr_summary()
    shelves = write_ts(P, acr)
    import wh28_report
    stats = wh28_report.write(P, acr, shelves, dict(ROOMS=ROOMS, TYPES=TYPES, GRP=GRP, BY_CAT=BY_CAT, KD=KD, ACR_RULE=ACR_RULE, ACR_COLS=ACR_COLS, ACR_AREAS=ACR_AREAS,
                                                    FLOOR_PALLETS=FLOOR_PALLETS, XLSX_OUT=XLSX_OUT, sku_key=sku_key, acr_zone=acr_zone,
                                                    stock_class=stock_class, decisions=decisions, list_problems=problems,
                                                    list_name=os.path.basename(list_path) if list_path else None))
    if new_list:
        wh28_dead_stock.renew(SKU, stock_class, GRP, KD)
    else:
        wh28_dead_stock.write(SKU, stock_class, GRP, KD)
    if list_path:
        print("读回清单：%d 个料号，意见 %s" % (len(decisions), dict(collections.Counter(v or "没填" for v in decisions.values()))))
        for p in problems[:20]:
            print("  注意：", p)
        if len(problems) > 20:
            print("  ……还有 %d 条，见方案表「清单填写情况」页" % (len(problems) - 20))
    for s in stats["recheck"]:
        print("  %s%s：ACR 约 %d 箱 / %d 箱位（差 %+d），包材没位 %d 个料号" % (
            "【采用】" if s["use"] else "", s["name"], s["totes"], s["cap"], s["gap"], s["pack"]))
    json.dump(stats, open(JSON_OUT + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(JSON_OUT + ".tmp", JSON_OUT)
    r = P["results"]
    print("包材 竖向 %.0f / 横向 %.0f 次·m → %s" % (r[("K", "NS")]["cost"], r[("K", "EW")]["cost"], P["best"]["K"]))
    print("ACR 分区", acr, "距离", {k: round(v, 1) for k, v in P["zone_d"].items()})
    print("wrote", TS_OUT, JSON_OUT, XLSX_OUT)


if __name__ == "__main__" and (len(sys.argv) == 1 or sys.argv[1].startswith("--")):
    # python -X utf8 模型/warehouse_28.py [--list 填好的清单.xlsx] [--new-list]
    sys.path.insert(0, HERE)
    a = sys.argv[1:]
    lp = a[a.index("--list") + 1] if "--list" in a else None
    if lp and not os.path.exists(lp):
        raise SystemExit("找不到清单：%s" % lp)
    main(list_path=lp, new_list="--new-list" in a)


# ====================================================================== 核对（python -X utf8 模型/warehouse_28.py check）
def check():
    """货架、托盘位不压柱子、机器人区、工作站、输送线、垂直输送机，不出所在分区，彼此不重叠；每个货位从发料口走得到"""
    import importlib
    W2 = load_wms()
    shelves = W2.get("SHELVES28", [])
    fp = W2.get("FLOOR_PALLETS28", [])
    bad = []
    zone_of = {"P": "药房式拣选区", "K": "包材仓", "N": "包材仓", "BAT": "电池仓", "FG": "成品仓",
               "SHIP": "出货待发区"}
    # 11-10：这里写死的机器人区数值要和 layout.ts 一致
    if abs(W2["SEGY"][0][0] - ACR_Y0) > 1e-6 or abs(W2["SEGY"][-1][1] - ACR_Y1) > 1e-6 or abs(W2["NY"] - ACR_NY) > 1e-6:
        bad.append("机器人货架 / 北主通道和 layout.ts 不一致：SEGY %s，NY %s（这里 %.2f–%.2f，%.2f）" % (W2["SEGY"], W2["NY"], ACR_Y0, ACR_Y1, ACR_NY))
    if W2.get("SOUTH_FROM") != SOUTH_FROM:
        bad.append("南主通道做法和 layout.ts 不一致：这里 SOUTH_FROM = %s，layout.ts = %s" % (SOUTH_FROM, W2.get("SOUTH_FROM")))
    if len(W2["IDLE"]) < 6:
        bad.append("ACR 待命位少于 6 个（仿真开局每台占一个）")
    robots = [("待命位", [q["x"] - ACR_HALF_W, q["ly"] - ACR_HALF_L, q["x"] + ACR_HALF_W, q["ly"] + ACR_HALF_L]) for q in W2["IDLE"]] + \
             [("充电位", [c["x"] - ACR_HALF_W, c["dockLy"] - ACR_HALF_L, c["x"] + ACR_HALF_W, c["dockLy"] + 1.2]) for c in W2["CHARGERS"]] + \
             [("工作站停靠位", [w["x"] - ACR_HALF_W, w["dockLy"] - ACR_HALF_L, w["x"] + ACR_HALF_W, w["dockLy"] + 0.89]) for w in W2["WORKSTATIONS"]] + \
             [("入库取箱位", [x - ACR_HALF_W, W2["INBOUND"]["dockLy"] - ACR_HALF_L, x + ACR_HALF_W, W2["INBOUND"]["dockLy"] + ACR_HALF_L])
              for x in (W2["INBOUND"]["pick"]["A"], W2["INBOUND"]["pick"]["B"], W2["STAND"]["x"])]
    for i, (n1, r1) in enumerate(robots):
        for n2, r2 in robots[i + 1:]:
            if ov(r1, r2):
                bad.append("%s 和 %s 重叠 %s %s" % (n1, n2, r1, r2))
        for c in column_rects():
            if ov(r1, c):
                bad.append("%s 压到柱子 %s" % (n1, r1))
    rooms = {r["name"]: r for r in W2["ROOMS28"]}
    def inside(a, R):                       # 矩形落在几块矩形的并集里（取四角、各边中点和中心）
        pts = [(x, y) for x in (a[0] + 1e-4, (a[0] + a[2]) / 2, a[2] - 1e-4) for y in (a[1] + 1e-4, (a[1] + a[3]) / 2, a[3] - 1e-4)]
        return all(any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in R) for x, y in pts)
    items = [("货架 " + s["code"], s["rect"], s["block"]) for s in shelves] + [("托盘位 %s#%d" % (p["block"], i), p["rect"], p["block"]) for i, p in enumerate(fp)]
    fixed = [("柱", c) for c in column_rects()] + [("机器人区", q) for q in ACR_AREAS] + [("AMR 区", AMR_ZONE)]
    for w in W2["WORKSTATIONS"]:              # 工作站货架 + 操作台（沿 u 0.7–2.45 m，宽 ±0.9 m）
        a, c = (w["x"] + w["ux"] * 0.9 + w["uy"] * -0.9, w["dockLy"] + w["uy"] * 0.9 + w["ux"] * -0.9), \
               (w["x"] + w["ux"] * 2.45 + w["uy"] * 0.9, w["dockLy"] + w["uy"] * 2.45 + w["ux"] * 0.9)
        fixed.append(("工作站", [min(a[0], c[0]), min(a[1], c[1]), max(a[0], c[0]), max(a[1], c[1])]))
    fixed += [("工作站车道", q) for q in ACR_LANES]
    fixed += [("办公桌", d) for d in DESKS]
    for v in W2.get("VLIFTS", []):
        if v["b"] == "28":
            fixed.append(("垂直输送机", [v["rect"][0] - W2["WH"]["ox"], v["rect"][1] - W2["WH"]["oy"], v["rect"][2] - W2["WH"]["ox"] + 0.7, v["rect"][3] - W2["WH"]["oy"]]))
    for r in W2["ROOMS28"]:
        if r["kind"] in ("core", "walk"):
            fixed += [(r["name"], q) for q in r["rects"]]
    for nm, rc, b in items:
        if not inside(rc, rooms[zone_of[b]]["rects"]):
            bad.append("%s 出了 %s" % (nm, zone_of[b]))
        for fn, fr in fixed:
            if ov(rc, fr):
                bad.append("%s 压到 %s %s" % (nm, fn, [round(v, 2) for v in fr]))
    for i, (n1, r1, _) in enumerate(items):
        for n2, r2, _ in items[i + 1:]:
            if ov(r1, r2):
                bad.append("%s 和 %s 重叠" % (n1, n2))
    # 门前 1.5 m 不放货（11-05）：隔间门 + 外墙门洞（西墙的出货门、卷帘门等）
    wall_doors = [[0.0, a, 0.2, b] for a, b, h in W2["buildings"][0]["open"].get("W", [])]
    for d in wall_doors:
        box = [d[0] - 1.5, d[1] - 1.5, d[2] + 1.5, d[3] + 1.5]
        for nm, rc, b in items:
            if ov(rc, box) and b != "SHIP":
                bad.append("%s 挡了西墙门洞 ly %.2f–%.2f" % (nm, d[1], d[3]))
    for r in W2["ROOMS28"]:
        for d in r.get("doors", []):
            # 11-10：只查门洞两侧的通行区（垂直墙 ±1.5 m，沿墙只比门洞各宽 0.5 m），隔着墙在门洞侧面的货架不算挡门
            if abs(d[1] - d[3]) < 1e-6:
                box = [min(d[0], d[2]) - 0.5, d[1] - 1.5, max(d[0], d[2]) + 0.5, d[1] + 1.5]
            else:
                box = [d[0] - 1.5, min(d[1], d[3]) - 0.5, d[0] + 1.5, max(d[1], d[3]) + 0.5]
            for nm, rc, b in items:
                if ov(rc, box) and zone_of[b] != r["name"]:
                    bad.append("%s 挡了 %s 的门" % (nm, r["name"]))
    units = [dict(rect=s["rect"], face=s["face"]) for s in shelves]
    blk = obstacle_grid(units)
    d = dijkstra(blk, P_SEND)
    far = [s["code"] for s in shelves if dist_at(d, blk, access_point(s)) == float("inf")]
    if far:
        bad.append("走不到的货架：" + "、".join(far))
    for p, nm in ((P_EXIT, "西南出货门"), (P_NW, "西北卷帘门"), (P_NE_CORNER, "包材仓北巷道东头"), (P_SOUTH, "南墙门"), (P_LIFT, "货梯门"), ((20.75, 47.5), "电池仓")):
        if dist_at(d, blk, p) == float("inf"):
            bad.append("发料口走不到" + nm)
    report = columns_check(W2, shelves, bad)
    print("核对：货架 %d 格、托盘地面位 %d 个；%s" % (len(shelves), len(fp), "没有问题" if not bad else "有 %d 处问题" % len(bad)))
    for b in bad:
        print("  -", b)
    print("承重柱（室内 lx 9、18 两列，0.5 m 见方）：")
    for ln in report:
        print("  ", ln)
    return bad


def columns_check(W2, shelves, bad):
    """11-10「仓库布局要考虑到承重柱，尽量利用空间」：逐个箱位、逐排货架、逐条巷道和车道核对柱子，问题记进 bad；
    返回室内每根柱子落在哪里的说明（柱子应该落在货架里、墙上或通道边上，不落在巷道、车道中间）。"""
    cols = column_rects()
    ox, oy = W2["WH"]["ox"], W2["WH"]["oy"]
    yS, yN, pitch = W2["SEGY"][0][0], W2["SEGY"][-1][1], W2["SLOT_PITCH"]
    RG = []
    for k, cx in enumerate(W2["RACK_CX"]):
        sd = (W2.get("RACK_SIDES") or ["WE"] * len(W2["RACK_CX"]))[k]
        fr = (W2.get("RACK_FROM") or [1] * len(W2["RACK_CX"]))[k]
        RG.append(dict(k=k, cx=cx, x0=cx - (0.665 if "W" in sd else 0), x1=cx + (0.665 if "E" in sd else 0), y0=yS + (fr - 1) * pitch))
    # 1) 每个箱位（箱子 0.6 × 0.4）不压柱子
    lost = collections.Counter()
    for code, x, y, h in W2["SLOTS"]:
        t = [x - ox - 0.3, y - oy - 0.2, x - ox + 0.3, y - oy + 0.2]
        if any(ov(t, c) for c in cols):
            bad.append("箱位 %s 压到柱子" % code)
    for q in W2.get("SLOT_SKIP") or []:
        y = yS + 0.25 + pitch * (q[1] - 1)
        if any(abs(y - yb) < 0.45 for yb in W2["YB"]):
            lost[q[0]] += (1 if len(q) > 2 else len((W2.get("RACK_SIDES") or ["WE"] * 9)[q[0] - 1])) * len(W2["LEV"])
    # 2) 货架两头不压柱子（柱子可以整根落在货架中间，那几列不放箱）
    for g in RG:
        for c in cols:
            if c[0] < g["x1"] - 0.01 and g["x0"] + 0.01 < c[2] and (c[1] < g["y0"] < c[3] or c[1] < yN < c[3]):
                bad.append("货架 R%d 的端头压到柱子 (lx %.0f, ly %.2f)" % (g["k"] + 1, (c[0] + c[2]) / 2, (c[1] + c[3]) / 2))
    # 3) 巷道、主通道车道里没有柱子
    for a in range(len(W2["AX"])):
        strip = [RG[a]["x1"], min(RG[a]["y0"], RG[a + 1]["y0"]), RG[a + 1]["x0"], yN]
        for c in cols:
            if ov(strip, c):
                bad.append("第 %d 条巷道里有柱子 (lx %.0f, ly %.2f)" % (a + 1, (c[0] + c[2]) / 2, (c[1] + c[3]) / 2))
    lanes = [("北主通道", [W2["AX"][0] - 0.8, W2["NY"] - LANE_HALF, 26.6, W2["NY"] + LANE_HALF])]
    if W2.get("SY") is not None:
        lanes.append(("南主通道", [W2["SY_X0"] - 0.5, W2["SY"] - LANE_HALF, 26.6, W2["SY"] + LANE_HALF]))
    for nm, q in lanes:
        for c in cols:
            if ov(q, c):
                bad.append("%s车道里有柱子 (lx %.0f, ly %.2f)" % (nm, (c[0] + c[2]) / 2, (c[1] + c[3]) / 2))
    # 4) 每根室内柱子落在哪里
    out = []
    rooms = W2["ROOMS28"]
    for x in W2["XS"][1:-1]:
        for y in W2["YB"][1:-1]:
            c = [x - 0.25, y - 0.25, x + 0.25, y + 0.25]
            where = None
            for g in RG:
                if c[0] < g["x1"] and g["x0"] < c[2] and g["y0"] - 0.3 <= c[1] and c[3] <= yN + 0.5:
                    inside = g["y0"] <= c[1] and c[3] <= yN
                    sides = set((q[2] if len(q) > 2 else "WE") for q in (W2.get("SLOT_SKIP") or [])
                                if q[0] == g["k"] + 1 and abs(yS + 0.25 + pitch * (q[1] - 1) - y) < 0.45)
                    have = (W2.get("RACK_SIDES") or ["WE"] * 9)[g["k"]]
                    keep = [s for s in have if not any(s in t for t in sides)]
                    txt = "里面：柱子处 2 列不放箱" + ("（只占%s面，%s面照用）" % ("东" if "E" in "".join(sides) else "西", "西" if keep == ["W"] else "东") if keep else "")
                    where = "机器人货架 R%d %s" % (g["k"] + 1, txt if inside else "的端头外（货架让开）")
            if not where:
                for r in rooms:
                    if r["kind"] not in ("wall", "core"):
                        continue
                    for q in r["rects"]:
                        on_edge = (abs(x - q[0]) < 0.3 or abs(x - q[2]) < 0.3) and q[1] - 0.3 <= y <= q[3] + 0.3 or \
                                  (abs(y - q[1]) < 0.3 or abs(y - q[3]) < 0.3) and q[0] - 0.3 <= x <= q[2] + 0.3
                        if on_edge and not where:
                            where = "压在「%s」的墙上" % r["name"]
            if not where:
                for r in rooms:
                    for q in r["rects"]:
                        if ov(c, q) and not where:
                            if r["kind"] == "walk":
                                horiz = (q[2] - q[0]) >= (q[3] - q[1])            # 通道走向：长边方向
                                clear = (max(q[3] - c[3], c[1] - q[1]) if horiz else max(q[2] - c[2], c[0] - q[0]))
                                where = "「%s」边上，柱子处净宽 %.2f m" % (r["name"], clear)
                            else:
                                # 开敞区里：看柱子南、北两边最近的货架（lx 方向差 0.6 m 以内算同一条巷道）
                                near = [s["rect"] for s in shelves if s["rect"][0] - 0.6 < c[2] and c[0] < s["rect"][2] + 0.6]
                                gs = min([c[1] - s[3] for s in near if s[3] <= c[1] + 0.05] or [9.9])
                                gn = min([s[1] - c[3] for s in near if s[1] >= c[3] - 0.05] or [9.9])
                                if min(gs, gn) < 0.3:
                                    where = "「%s」巷道边：贴着%s边那排货架，巷道在柱子处净宽 %.2f m" % (r["name"], "南" if gs < gn else "北", max(gs, gn))
                                elif min(gs, gn) < 9:
                                    where = "「%s」巷道边（%s）：到%s边那排货架 %.2f m" % (r["name"], "工作站背后那条巷道的南沿" if gs > 9 else "巷道里", "北" if gn < gs else "南", min(gs, gn))
                                else:
                                    where = "「%s」里面，周围没有货架" % r["name"]
            out.append("(lx %d, ly %5.2f)  %s" % (x, y, where or "机器人区边上（货架头和车道之间，不在车道里）"))
    out.append("柱子占掉的机器人箱位：" + "、".join("R%d %d 个" % (k, v) for k, v in sorted(lost.items())) + "；其余柱子不占货位")
    return out


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "check":
    sys.exit(1 if check() else 0)
