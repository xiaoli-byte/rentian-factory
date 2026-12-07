# -*- coding: utf-8 -*-
"""28栋仓库分区与货位方案：写 xlsx（布局规划/28栋仓库分区与货位方案_<日期>.xlsx），返回平面图 / 网页用的统计。由 warehouse_28.py 调用。"""
import collections
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HF = Font(bold=True, color="FFFFFF"); HFILL = PatternFill("solid", fgColor="2D5566")
TODO = PatternFill("solid", fgColor="FFE699"); TODOF = Font(bold=True, color="000000")
WRAP = Alignment(wrap_text=True, vertical="top")
GROUP_WH = {
    "电子": "KY电子仓、OL电子仓、LTV电子仓、电子仓", "电池": "KY电池仓、OL电池仓、电池仓、电池暂存供应商仓",
    "包材": "KY包材仓、KY包材仓1仓", "线材": "KY线材仓", "塑胶": "KY塑胶仓", "硅胶": "KY硅胶仓", "五金": "KY五金仓",
    "成品": "KY成品仓", "半成品": "KY半成品仓", "布料": "KY布料仓", "不良/报废/客退": "KY报废仓、KY生产不良品仓、KY客退品暂存仓",
    "借用": "KY借用仓",
}
ACR_CATS = ("电子", "线材", "硅胶", "五金", "塑胶", "半成品")
# 料箱估算：每箱几格（一格放一个料号）；A 类按 2 格算。只是估算，补了尺寸、库存折箱以后再核
TOTE_CELLS = {"电子": 4, "线材": 2, "硅胶": 2, "五金": 2, "五金散件": 8, "塑胶": 1, "半成品": 1}


def area(rects):
    return round(sum((q[2] - q[0]) * (q[3] - q[1]) for q in rects), 1)


def sheet(wb, title, cols, widths, todo=(), first=False):
    ws = wb.active if first else wb.create_sheet(title)
    ws.title = title
    ws.append(cols)
    for i, c in enumerate(cols, 1):
        cell = ws.cell(row=1, column=i)
        cell.fill, cell.font = (TODO, TODOF) if c in todo else (HFILL, HF)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = widths[i - 1] if i - 1 < len(widths) else 12
    ws.freeze_panes = "B2"
    return ws


def write(P, acr, shelves, C):
    ROOMS, TYPES, GRP, BY_CAT = C["ROOMS"], C["TYPES"], C["GRP"], C["BY_CAT"]
    sku_key, acr_zone = C["sku_key"], C["acr_zone"]
    units, slots, zd = P["units"], P["slots"], P["zone_d"]
    room = {r["name"]: r for r in ROOMS}
    slotted = {sl["sku"]["code"]: sl for sl in slots}
    by_block = collections.defaultdict(list)
    for u in units:
        by_block[u["block"]].append(u)
    pos_of = lambda us: sum(TYPES[u["type"]]["levels"] * TYPES[u["type"]]["per_level"] for u in us)
    ws_d = zd["ws"]

    # ---------------- 各类：拣选位覆盖、ACR、放不下
    cat_stat = {}
    for g, v in GRP.items():
        lst = BY_CAT.get(g, [])
        sl = [s for s in lst if s["code"] in slotted]
        out_sl = sum(s["out"] for s in sl)
        dist_out = sum(s["out"] * slotted[s["code"]]["d"] for s in sl)
        rest = [s for s in lst if s["code"] not in slotted]
        if g in ACR_CATS:
            acr_skus = [s for s in rest if s["out"] > 0 or (s["stock"] and s["out"] > 0)]
            dist_out += sum(s["out"] for s in rest) * ws_d
        else:
            acr_skus = []
        dead = [s for s in lst if s["stock"] and s["out"] == 0]
        # ACR 类：没上拣选位的按「工作站 → 发料口」算；其他类只算排了位的（放不下的不算距离）
        base = sum(s["out"] for s in lst) if g in ACR_CATS else out_sl
        cat_stat[g] = dict(slotted=len(sl), out_slotted=out_sl, acr=[s for s in rest if s["out"] > 0] if g in ACR_CATS else [],
                           rest=[s for s in rest if s["out"] > 0 and g not in ACR_CATS], dead=len(dead),
                           dist=dist_out / base if base else 0, cost=dist_out)
    # 成品：货梯门 → 托盘位 → 西南出货门（11-07 北进南出）
    fg = by_block["FG"]
    n_fg_floor = sum(1 for p in C["FLOOR_PALLETS"] if p["block"] == "FG")
    fg_d = sum(u["d_lift"] + u["d_exit"] for u in fg) / len(fg)
    cat_stat["成品"]["dist"] = fg_d; cat_stat["成品"]["cost"] = GRP["成品"]["out"] * fg_d
    for g in ("不良/报废/客退",):
        d = zd["exit"]
        cat_stat[g]["dist"] = d; cat_stat[g]["cost"] = GRP[g]["out"] * d

    wb = Workbook()
    # ================================================================ 说明
    ws = sheet(wb, "说明", ["项目", "内容"], [18, 120], first=True)
    lines = [
        ("用途", "28栋1F 仓库调整后的分区和货位方案：每个区的面积、货架数、平面架数、托盘位，A / B / C 放在哪里，以及每个仓为什么放那个位置。"),
        ("依据", "2026-11-05《工厂布局与产线规划讨论》纪要：搬运能耗 = 重量 × 路线长度；高频、轻的料放前面（靠货梯、发料口），重的、低频的放后面；"
                 "螺丝等散件放平面货架；每个货位贴 NFC；参考医院药房（长条货架、点位编号、自动调货）和智能售货柜（先录入所有物料位置）；货物两级流转；比较横向、竖向排法。"),
        ("数据", "金蝶云星空只读导出，统计期 %s，范围：%s。出库口径同《开颜医疗器械仓库数据表_金蝶_20261106.xlsx》。"
                 "ABC 在这个范围里重算（A = 出库次数累计前 80%%），所以和数据表里的 ABC（含全部仓）略有不同。" % (C["KD"]["period"], C["KD"]["scope"])),
        ("已确认（11-06）", "组装物料仓、成品 / 半成品仓、ACR 立体库三类都调；全部放 28栋1F；单重、尺寸还没补，先按出库频次排。"),
        ("11-07", "药房式拣选区、原检验区并入成品仓，检验区挪到走廊西头（货梯旁）；工作站靠西墙南北一列、兼仓库办公，操作员面朝东；北进南出：西北卷帘门只进（RFID 入库门），"
                       "西墙南端原来封住的门洞重新打开只出（RFID 出库门）；电池仓挪进原电房；结构除承重墙（柱）、楼梯间、货梯外都能改。"),
        ("11-09", "按实拍纠正：28栋东北角没有出口（原来照 26栋消防图套的），北墙、东墙按实墙。北侧走廊改成尽端的包材取货通道，东头靠东墙加一格层板。"
                       "东北角的人往西经北侧走廊或包材北巷道 → 通道 → 备料区 → 收货区 → 西北卷帘门疏散，约 %.0f m；整个仓库（人能到的地方）离最近外门"
                       "（西北卷帘门、西南门）最远约 %.0f m（%s最里头）。GB 50016 第 6.4.11 条允许丙类仓库首层外墙的卷帘门做疏散门；"
                       "要不要另开疏散门、北侧走廊尽端行不行，交消防设计确认。" % (zd["evac_ne"], zd["evac_max"], P["evac_far_name"])),
        ("11-09（2）", "退货区、不合格品区的隔墙拆掉，改 2 m 高可上锁围网：医疗器械规范第 29 条要求按待检、合格、不合格、退货分区存放，"
                          "第 88 条要求不合格品标识、隔离，围网加锁就够，不用砌墙；原来的门改成围网门。"),
        ("11-09（3）方案 C", "电池仓从原电房挪到东北角（原北侧走廊、北墙层板，新砌南、西两面防火墙）；原电房隔墙拆掉，AMR 排队充电靠南墙，"
                                 "入库输送线和空箱回流架紧挨着一排，南主通道南移 3.45 m，ACR 货架往南加 6 列（20 → 26 列）；西头两条巷道南头贴着南侧人行通道，"
                                 "只从北主通道进出。北墙层板那 60 个包材货位没地方补，包材层板从 300 位减到 240 位。"),
        ("11-09 晚（截图「按这样分区调整」）", "东西分：机器人货架挪到东半边，5 排、每排加长到 46 列，ACR 箱位 %d；成品仓挪到西半边，南头就是出货待发区和西南出货门；"
                                 "原工作站位置改来料检测（挨收货区，约 50 ㎡）；工作站排到货架北头、朝北，正对备料 / 发料区；退货区、不合格品区不隔断，地面画线标出，挪到西南；"
                                 "原西侧层板架挪到原检验区（北墙层板架，7 格放得下 4 格）。" % sum(acr.values())),
        ("11-09（4）", "「工作站靠墙边，不要离那么远」：西墙边 2 m 人行通道取消，操作员背靠西墙站（离墙约 0.5 m），工作站和机器人车道整体西移 1.75 m；"
                           "人行通道改到车道东边，南头横穿车道（斑马线，等 1 号站的机器人停在北主通道北边，不压斑马线）接西侧通道；入库暂存区变小到约 10 ㎡。"
                           "「成品全部横着放」：成品托盘货架全部南北向，西半边 A、B 两排各 4 格（A 排在柱列上拆成背靠背两个单排），从北头主通道进巷道。"),
        ("11-10（截图）", "「不需要主通道给人，那里还能再做两排成品仓，成品的货物间隔 2 m 就好了」：主通道取消，原位置贴 9 m 柱列加一排单面托盘货架（朝西 5 格）；"
                              "成品巷道 2.6 → 2.0 m，中间双面排往西挪 0.6 m；托位 114 → %d。只留成品仓北头一段做物流通道（检验区东门 → 工作站，货梯 → 成品仓东巷道）；"
                              "东排南头空出 2.7 m，堆高车从东巷道拐进南侧通道去西南出货门，人去 26栋 也走这条线。2.0 m 巷道要按这个宽度选堆高车。" % pos_of(by_block["FG"])),
        ("11-10（重排）", "「包材需要 200 个平方的面积，压缩工作站操作区，为什么需要两条 ACR 缓冲区」「重排现有所有设计，不要浪费空间，同时满足最新的 xlsx 需求，"
                             "分清刚需和可选再分配空间」。需求表 = 新厂房各部门需求调查（总表261029）「2仓库」页，合计 1,325 ㎡，比 28栋1F 扣掉楼梯、货梯、洗手间后的约 1,220 ㎡ 还大，"
                             "不可能每项都按地面面积给，见「需求对照」页。做法：①ACR 南主通道只留东边三条巷道那一段（入库口、空箱架挪到东头），西边三条巷道改尽头式、货架排到南头（三种做法的比较见「需求对照」页末尾）；"
                             "②ACR 两头各加一排单面货架（西边压在 lx 9 柱列上、东边贴东墙），7 排 12 面 × %d 列，箱位 %d；③机器人区整体南移，北头腾给包材仓 %.0f ㎡；"
                             "④检验区按需求表放回 %.0f ㎡，挪到收货区正南；⑤成品仓 %.0f ㎡、%d 托位，东巷道直通南侧通道；⑥工作站三台并排、办公桌排东边，%.0f ㎡；"
                             "⑦洗手间东墙收到 lx 18（和楼上对齐），电池仓 %.0f ㎡。" % (
                                 C["ACR_COLS"], sum(acr.values()), area(room["包材仓"]["rects"]), area(room["检验区"]["rects"]), area(room["成品仓"]["rects"]),
                                 pos_of(by_block["FG"]), area(room["工作站操作区"]["rects"]), area(room["电池仓"]["rects"]))),
        ("存放方式", "小件料（电子、线材、硅胶、五金、塑胶、半成品）全部进 ACR 料箱，A 类放离工作站最近的 A 区；包材、布料上层板；成品上托盘货架。每个层板货位、托盘位贴 NFC。"),
        ("距离怎么算", "在平面上按 0.1 m 网格算人走的最短路线（绕开柱子、货架、隔墙，机器人货架区人不进），终点是发料口（备料区里，货梯门和垂直输送机进箱口之间）。"
                       "ACR 里的货，人只走「工作站 → 发料口」这一段（%.1f m），机器人那段不算。成品按「货梯门 → 托盘位 → 西南出货门」算。" % ws_d),
        ("出库次数 × 距离", "现在没有单重，先用「近 12 月出库次数 × 单程距离」比较各种排法，单位 次·m。补了单重以后看「重量 × 距离」列（公式已写好）。"),
        ("黄色列", "要仓库同事补的：单重（g）。填了以后「重量 × 距离」自动算出来（kg·m = 出库数量 × 单重 ÷ 1000 × 距离）。货架尺寸是常用规格，待按现有货架实量。"),
        ("没做的", "金蝶没有工作中心和工艺路线，算不出每个料去哪栋哪层的产线，所以发料口只按 28栋 北头一个算；去 26栋 的料走物流通道、成品仓东巷道、南侧通道到南墙门（%.0f m）。"
                   "26栋、28栋 各层用料比例清楚以后，可以加一个南侧发料口。" % zd["south"]),
    ]
    for row in lines:
        ws.append(row)
    for r in ws.iter_rows(min_row=2):
        for c in r:
            c.alignment = WRAP

    # ================================================================ 分区方案
    ws = sheet(wb, "分区方案", ["区域", "位置", "面积（㎡）", "存放", "货架类型", "货架（格）", "其中平面架", "托盘位", "拣选位 / 箱位", "NFC 标签",
                              "A / B / C 怎么放", "说明"], [14, 22, 9, 30, 20, 9, 9, 8, 10, 9, 44, 40])
    nK = by_block["K"]; nB = by_block["BAT"]; nF = by_block["FG"]; nN = by_block.get("N", [])
    nk_pos = pos_of(nK); nn_pack = sum(1 for s in slots if s["unit"]["block"] == "N" and s["sku"]["cat"] == "包材")
    n_ship = sum(1 for p in C["FLOOR_PALLETS"] if p["block"] == "SHIP"); n_bat = sum(1 for p in C["FLOOR_PALLETS"] if p["block"] == "BAT")
    cnt_t = lambda us, t: sum(u["type"] == t for u in us)
    bk = P["best"]["K"]
    other = lambda o: "EW" if o == "NS" else "NS"
    saving = lambda b, o: 100 * (1 - P["results"][(b, o)]["cost"] / P["results"][(b, other(o))]["cost"])
    zones = [
        ("包材仓", "东北（11-10 重排）：工作站北边到北墙、东墙，西头接物流通道和备料区", area(room["包材仓"]["rects"]),
         "包材出库最多的 %d 个料号；西头 2 格放布料" % sum(1 for s in slots if s["unit"]["block"] == "K"),
         "重型层板货架 2.0×0.8×2.4 m，4 层 × 3 位", len(nK), 0, 0, pos_of(nK), pos_of(nK),
         "出库最多的放离发料口最近的格，依次往外排", "横向排（排沿东西，巷道 2.0 m，西头通物流通道 / 备料区，东头靠墙）；lx 18 两根柱子落在巷道边上；"
         "需求 200 ㎡（11-10）；B / C 类包材还有约 %d 个料号没位，要一位多料或加到 5 层" % max(0, sum(1 for s in BY_CAT["包材"] if s["out"] > 0) - pos_of(nK))),
        ("ACR 立体库", "东半边（11-10 重排：7 排 12 面 × %d 列；西边三条巷道尽头式，东边三条两头通）" % C["ACR_COLS"], round(sum((q[2] - q[0]) * (q[3] - q[1]) for q in C["ACR_AREAS"]), 1),
         "塑胶件全部（注塑件经 AMR 直接入库）、半成品、电子 / 线材 / 硅胶 / 五金 全部小件（需求表的电子仓 50、半成品仓 80、塑胶 / 五金 / 线材 / 硅胶仓都在这里）",
         "箱式机器人货架 7 排（两头单面）× %d 列 × 8 层" % C["ACR_COLS"], 7, 0, 0, sum(acr.values()), 0,
         "A 区 %d 箱位（北头第 %d–%d 列、1–%d 层，离工作站最近）放 A 类；B 区 %d；C 区 %d（南头 1–%d 列和第 %d 层）放 C 类和慢动料" % (
             acr.get("A", 0), C["ACR_RULE"]["aCol"], C["ACR_COLS"], C["ACR_RULE"]["aMaxLevel"], acr.get("B", 0), acr.get("C", 0), C["ACR_RULE"]["cCol"], C["ACR_RULE"]["cLevel"]),
         "WMS 入库选位按料号 ABC 先选对应区，满了再往下一档放；电子料用防静电料箱；螺丝等散件用分格料箱。尽头式巷道、单面排贴墙和贴柱列、巷道宽 1.7 m 都要设备厂家确认"),
        ("成品仓", "西半边（11-09 晚东西分），南头就是出货待发区和西南出货门", area(room["成品仓"]["rects"]), "成品：从货梯下来经物流通道、北头横通道入库，出货往南到西南出货门",
         "横梁式托盘货架 2.7×1.1 m，3 层 × 2 托（电动堆高车，巷道 2.0 m，11-10）", len(nF), 0, pos_of(nF) + n_fg_floor, pos_of(nF), pos_of(nF) + n_fg_floor,
         "出货多的放离西南出货门近的货位和底层", ("另有地面 %d 托位；" % n_fg_floor if n_fg_floor else "") + "西墙一排单面 + 中间一排双面 + 东边一排单面，南北向（11-09）；"
         "11-10 重排按需求表给到 200 ㎡；托数待仓库按日出货量核；2.0 m 巷道要按这个宽度选堆高车"),
        ("出货待发区", "西南出货门旁", area(room["出货待发区"]["rects"]), "当天要装车的成品、退供应商、报废", "地面托盘",
         0, 0, n_ship, 0, 0, "", "西南门原来封住，重新打开做 RFID 出库门（只出）；西北卷帘门做 RFID 入库门（只进）"),
        *([("布料层板（在包材仓里）", "包材仓第一排（D4）最西一格的两面，挨着物流通道", "", "布料出库最多的 %d 个料号" % sum(1 for s in slots if s["unit"]["block"] == "N"),
         "重型层板货架 2.0×0.8×2.4 m，4 层 × 3 位", len(nN), 0, 0, pos_of(nN), pos_of(nN),
         "布料只供 26栋2F（裁切、车缝）", "去 26栋 走物流通道、成品仓巷道、南侧通道到南墙门")] if nN else []),
        ("电池仓", "东北角（11-09 方案 C）", area(room["电池仓"]["rects"]), "电池（出库最多的 %d 个上层板，其余整箱放托盘位）" % sum(1 for s in slots if s["unit"]["block"] == "BAT"),
         "中型层板 2.0×0.6×2.0 m，5 层 × 4 位；托盘地面位", len(nB), 0, n_bat, pos_of(nB), pos_of(nB) + n_bat,
         "重、低频（出库 1.4%）；东北角是走不通的角落，不占高频拣货位", "南、西两面防火墙，防火门开南墙对包材仓北巷道，防爆空调；"
         "11-10 重排西墙挪到 lx 18 柱列，够需求 30 ㎡；锂电池放尽端角落要消防设计确认"),
        ("收货区", "西北卷帘门（RFID 入库门，只进）", area(room["收货区"]["rects"]), "来料待检", "地面托盘", 0, 0, 0, 0, 0, "", "垂直输送机在这一区的东北角；需求 50 ㎡"),
        ("检验区（来料检测 / IQC）", "收货区正南、成品仓北头（11-10 重排）", area(room["检验区"]["rects"]), "来料检验（IQC 4 台电脑 + 10 台来料检设备）、合格待入库", "检验台", 0, 0, 0, 0, 0, "",
         "收货 → 检测 → 物流通道 → 工作站上架 / 包材仓，一路挨着；需求 50 ㎡。隔断围起来，北门、东门各 3.0 m（11-10）"),
        ("备料 / 发料区", "货梯门前（11-10 重排东移到货梯门正前方）", area(room["备料 / 发料区"]["rects"]), "配好的料等上楼；去 26栋 的料车",
         "料车、地面", 0, 0, 0, 0, 0, "", "所有距离都算到这里；需求 50 ㎡；洗手间门开在这一区"),
        ("工作站操作区（兼仓库办公）", "货架北头西段（11-10 重排压缩）", area(room["工作站操作区"]["rects"]),
         "3 个工作站并排（间距 2.0 m）+ 3 张办公桌（东边一排）：入库上架、ACR 拣选备料；操作员面朝南，背后是包材仓第一条巷道", "", 0, 0, 0, 0, 0, "",
         "工作站就是仓库办公区（11-07），需求表办公 15 ㎡ 并在这里；机器人从北主通道直接往北停靠；操作员到发料口约 %.0f m" % ws_d),
        ("退货区", "西南，成品仓中间排的南头（11-10 重排）", area(room["退货区"]["rects"]), "退货、召回品", "", 0, 0, 0, 0, 0, "", "医疗器械规范第二十九条；11-09 晚：不隔断，地面画线标出；退供应商的从西南出货门出"),
        ("不合格品区", "西南，退货区北边", area(room["不合格品区"]["rects"]), "不合格品、报废品（金蝶报废仓、生产不良品仓、客退仓）", "", 0, 0, 0, 0, 0, "", "第八十八条；11-09 晚：不隔断，地面画线 + 标识牌；报废品从西南出货门出"),
    ]
    for z in zones:
        ws.append(list(z))
    tot = ["合计（有货架的区）", "", "", "", "", sum(z[5] for z in zones if z[0] != "ACR 立体库"), sum(z[6] for z in zones), sum(z[7] for z in zones),
           sum(z[8] for z in zones if z[0] != "ACR 立体库"), sum(z[9] for z in zones), "人工货位（不含 ACR）", ""]
    ws.append(tot)
    for r in ws.iter_rows(min_row=2):
        for c in r:
            c.alignment = WRAP

    # ================================================================ 选位理由
    cols = ["类别", "金蝶仓", "近12月出库次数", "占出库", "其中生产领料", "近12月入库次数", "现有在用仓位", "其中货架格位", "其中卡板区",
            "有库存料号", "其中近12月没出库", "A 类料号", "B 类料号", "C 类料号", "新位置", "拣选位上的料号", "拣选位覆盖本类出库",
            "到发料口平均距离（m）", "出库次数 × 距离（万次·m）", "单重（g，按出库量加权）", "重量 × 距离（kg·m）", "为什么放这里"]
    ws = sheet(wb, "选位理由", cols, [10, 22, 10, 8, 10, 10, 9, 9, 9, 9, 10, 8, 8, 8, 26, 9, 10, 10, 11, 12, 12, 70],
               todo=("单重（g，按出库量加权）",))
    where = {
        "电子": "ACR（A 类在北头 A 区，防静电料箱）", "包材": "包材仓（约 200 ㎡）", "线材": "ACR（A 类在北头 A 区）", "塑胶": "ACR（A 类在北头 A 区）",
        "硅胶": "ACR（A 类在北头 A 区）", "五金": "ACR（散件用分格料箱）", "不良/报废/客退": "不合格品区、退货区（上锁）",
        "成品": "成品仓（西半边，11-09 晚东西分）", "半成品": "ACR（不再单设半成品仓）", "电池": "电池仓（东北角）", "布料": "包材仓西头 2 格层板", "借用": "不单设，随原类别",
    }
    why = {
        "电子": "出库最多（占 {share}），A 类 {A} 个。卷盘轻、体积小，全部进 ACR 料箱，A 类放北头 A 区（离工作站最近），人只走工作站到发料口 {ws:.0f} m，符合「高频轻料放前面」。料箱、工作站要防静电。",
        "包材": "出库第二（占 {share}），生产领料 {pick} 次，轻但体积大，进不了料箱。前 {n} 个料号覆盖包材出库 {cov}，放东北包材仓（11-10 重排到约 200 ㎡，A 类 468 个料号都有位）。B / C 类还放不下，见「容量核对」。",
        "线材": "出库占 {share}，A 类 {A} 个。全部进 ACR 料箱，A 类放北头 A 区。",
        "塑胶": "出库占 {share}。注塑件在 26栋 装箱后由 AMR 送进 ACR，整箱存、整箱发，不上人工货架（省一次倒箱）；A 类放 ACR 北头 A 区，离工作站最近。",
        "硅胶": "出库占 {share}，A 类 {A} 个。全部进 ACR 料箱，A 类放北头 A 区；面罩等大件一箱一个料号。",
        "五金": "出库占 {share}。纪要：螺丝等散件不能用自动掉落取货——进 ACR 用分格料箱，整箱送到工作站人工拣。五金重，补了单重以后先看这一类。",
        "不良/报废/客退": "出库 {share} 主要是报废出库；按医疗器械规范要隔离上锁，放不合格品区、退货区；退供应商、报废从西南出货门出。",
        "成品": "出库只占 {share}，料号 {stock} 个里 {dead} 个近 12 月没出库。从楼上包装经货梯下来，11-07 起从西南出货门出货（北进南出）；11-09 晚东西分后放西半边的托盘货架，南头就是西南出货门：货梯门 → 货位 → 出货门平均 {d:.0f} m。",
        "半成品": "出库占 {share}，金蝶里没有仓位；多是灯板、包胶件等小件，进 ACR 料箱，不再单设 80 ㎡ 半成品仓（需求表写「审核用」，审核时按 ACR 库位分区和 WMS 记录看）。",
        "电池": "出库占 {share}，重、要防火分隔，按「重的、低频的放后面」放东北角的电池仓（离发料口约 {d:.0f} m）。",
        "布料": "出库占 {share}，只供 26栋2F 治疗垫（裁切、车缝）。11-10 重排放包材仓西头 2 格层板（24 个货位，挨着物流通道）。去 26栋 走物流通道、成品仓巷道、南侧通道到南墙门。",
        "借用": "出库很少，不单设区域。",
    }
    for g, v in GRP.items():
        st = cat_stat[g]
        cov = st["out_slotted"] / v["out"] if v["out"] else 0
        txt = why.get(g, "").format(share="%.1f%%" % (100 * v["share"]), A=v["A"], n=st["slotted"], cov="%.0f%%" % (100 * cov), ws=ws_d,
                                    pick=v["pick"], stock=v["stock_skus"], dead=v["stock_no_out"], d=st["dist"])
        r = ws.max_row + 1
        ws.append([g, GROUP_WH.get(g, ""), v["out"], v["share"], v["pick"], v["inn"], v["bins"], v["bins_shelf"], v["bins_pallet"],
                   v["stock_skus"], v["stock_no_out"], v["A"], v["B"], v["C"], where.get(g, ""), st["slotted"], cov,
                   round(st["dist"], 1), round(st["cost"] / 1e4, 1), None,
                   '=IF(T%d="","",T%d/1000*C%d*R%d)' % (r, r, r, r), txt])
        ws.cell(row=r, column=4).number_format = "0.0%"; ws.cell(row=r, column=17).number_format = "0%"
        ws.cell(row=r, column=20).fill = TODO
    ws.cell(row=ws.max_row + 2, column=1, value="注：「重量 × 距离」这一列在类别层面只是粗算（单重 × 出库次数 × 距离）；准确的按料号算，见「拣选位明细」。")
    for r in ws.iter_rows(min_row=2):
        for c in r:
            c.alignment = WRAP

    # ================================================================ 横竖对比
    ws = sheet(wb, "横竖对比", ["区域", "排法", "货架（格）", "放的料号", "出库次数 × 单程距离（次·m）", "比另一种", "采用"], [16, 30, 10, 10, 18, 10, 8])
    rr = P["results"][("K", "EW")]
    ws.append(["包材仓", "横向（排沿东西）", len(rr["units"]), rr["n"], round(rr["cost"]), "", "是"])
    ws.append([])
    ws.append(["说明", "11-10 重排后包材仓只排横向：lx 18 的两根柱子（ly 32.13、39.27）要落在巷道边上，竖向排会落在巷道中间，所以不再比较。"
                     "料号按出库次数放进离发料口最近的位。产线横放、竖放的比较不在这次范围（要产线工位数据）。"])
    ws.cell(row=ws.max_row, column=2).alignment = WRAP

    # ================================================================ 拣选位明细
    cols = ["货位编码（= NFC）", "区域", "货架", "货架类型", "层", "位", "类别", "料号", "名称", "ABC", "近12月出库次数", "近12月出库数量",
            "到发料口（m）", "出库次数 × 距离（次·m）", "单重（g）", "重量 × 距离（kg·m）"]
    ws = sheet(wb, "拣选位明细", cols, [16, 14, 8, 18, 5, 5, 8, 18, 34, 6, 10, 12, 10, 12, 10, 12], todo=("单重（g）",))
    bname = dict(P="药房式拣选区", K="包材仓", N="包材仓（布料）", W="西侧层板架", BAT="电池仓")
    for sl in sorted(slots, key=lambda s: (s["unit"]["code"], s["level"], s["cell"])):
        u, s = sl["unit"], sl["sku"]
        r = ws.max_row + 1
        ws.append(["%s-%d-%d" % (u["code"], sl["level"], sl["cell"]), bname[u["block"]], u["code"], TYPES[u["type"]]["name"], sl["level"], sl["cell"],
                   s["cat"], s["code"], s["name"], s["abc"], s["out"], s["qty"], round(sl["d"], 1), round(s["out"] * sl["d"]), None,
                   '=IF(O%d="","",L%d*O%d/1000*M%d)' % (r, r, r, r)])
        ws.cell(row=r, column=15).fill = TODO
    ws.auto_filter.ref = "A1:P%d" % ws.max_row

    # ================================================================ ACR 分区
    ws = sheet(wb, "ACR 分区", ["区", "位置", "箱位", "放什么", "要进 ACR 的料号（有出库）", "估算要的格数", "估算料箱", "说明"], [6, 30, 8, 40, 12, 10, 10, 50])
    need = collections.Counter(); cells = collections.Counter(); totes = collections.Counter()
    for g in ACR_CATS:
        for s in cat_stat[g]["acr"]:
            z = s["abc"]
            need[z] += 1
            k = sku_key(s) if g == "五金" else g
            c = TOTE_CELLS.get(k, 2)
            n = 2 if z == "A" else 1
            cells[z] += n
            totes[z] += n / c
    # 药房式拣选位的补货箱：每个 A 类料号 1 格
    for s in slots:
        if s["unit"]["block"] == "P" and s["sku"]["abc"] == "A":
            k = sku_key(s["sku"]); c = TOTE_CELLS.get(k, 2)
            cells["A"] += 1; totes["A"] += 1 / c
    rule = C["ACR_RULE"]
    desc = {
        "A": ("北头第 %d–%d 列，1–%d 层（离工作站最近）" % (rule["aCol"], C["ACR_COLS"], rule["aMaxLevel"]), "A 类：塑胶件 A 类、拣选位以外的 A 类小件、拣选位的补货箱"),
        "B": ("中间（其余）", "B 类"),
        "C": ("南头 1–%d 列，加上第 %d 层（最高）" % (rule["cCol"], rule["cLevel"]), "C 类；近 12 月没出库、还要留的料（评审后）"),
    }
    for z in ("A", "B", "C"):
        ws.append([z, desc[z][0], acr[z], desc[z][1], need[z], cells[z], round(totes[z]), "满了往下一档（A→B→C）放"])
    ws.append(["合计", "", sum(acr.values()), "", sum(need.values()), sum(cells.values()), round(sum(totes.values())), ""])
    ws.append([])
    ws.append(["估算方法", "每个料号占料箱里一格，A 类按 2 格；每箱格数：电子 4、线材 2、硅胶 2、五金 2、散件 8、塑胶 1、半成品 1。没有尺寸和库存折箱，只能看个量级。"])
    ws.cell(row=ws.max_row, column=2).alignment = WRAP

    # ================================================================ 需求对照（11-10：需求表逐项，刚需 / 可选，给了多少）
    ws = sheet(wb, "需求对照", ["需求表项目（261029「2仓库」页）", "需求面积（㎡）", "特别要求", "刚需 / 可选", "这版怎么给", "给了多少", "说明"], [26, 10, 28, 12, 36, 16, 70])
    A = lambda n: area(room[n]["rects"])
    acr_area = round(sum((q[2] - q[0]) * (q[3] - q[1]) for q in C["ACR_AREAS"]), 1)
    rows = [
        ("成品仓", 200, "20–28 ℃ / 40–70%；隔墙体", "刚需", "成品仓（西半边，托盘货架）", "%.0f ㎡，%d 托位" % (A("成品仓"), pos_of(nF)),
         "面积按需求给足。隔墙没做（11-02 起不要隔断）：温湿度要么整层一起控，要么给成品仓加隔断，待定"),
        ("电子仓", 50, "20–28 ℃ / 40–70%；防静电；隔墙体", "可选（换形式）", "进 ACR：防静电料箱，A 类放北头 A 区", "不单设房间",
         "电子料出库最多（34%），放 ACR 离工作站最近；防静电靠料箱、货架接地和工作站。11-10 定：不单独隔间，进 ACR；"
         "所以机器人货架区要按电子料的要求控温湿度（20–28 ℃ / 40–70%），空调、除湿要算上这一区"),
        ("半成品仓", 80, "20–28 ℃ / 40–70%", "可选（换形式）", "进 ACR（注塑件由 AMR 直接送进来）", "不单设区域", "半成品本来就是 ACR 的主要入库货；审核按 ACR 库位分区和 WMS 记录看"),
        ("电池仓", 30, "防静电；防爆空调；隔墙体", "刚需", "东北角独立房间，防火隔墙 + 防火门", "%.1f ㎡" % A("电池仓"), "洗手间东墙收到 lx 18 后够 30 ㎡"),
        ("塑胶 / 五金 / 线材 / 硅胶仓", "（800 里的约 600）", "正常室温，防尘", "可选（换形式）", "进 ACR 料箱立体存", "%d 箱位（占地 %.0f ㎡）" % (sum(acr.values()), acr_area),
         "按料号估要约 4,100 箱（呆滞不搬、慢动照搬），还差一些：料箱加密、加到 9 层，或货架往北加列（每列约 +96 箱位，占包材仓）"),
        ("包材仓、包材1仓", "200（11-10）", "正常室温，防尘", "刚需", "包材仓（东北，重型层板）", "%.0f ㎡，%d 个货位" % (A("包材仓"), pos_of(nK)),
         "A 类 468 个料号都有位；B / C 类约 1,190 个料号要一位多料或加到 5 层"),
        ("布料仓", "（800 里）", "正常室温，防尘", "可选（压缩）", "包材仓西头 2 格层板", "%d 个货位" % pos_of(nN), "只供 26栋2F；放不下的建议放 26栋2F 裁切车间的物料暂放区"),
        ("不良品仓", "（800 里）", "", "刚需（分区）", "不合格品区 + 退货区，地面画线", "%.0f ㎡" % (A("不合格品区") + A("退货区")), "规范第 29、88 条要分区、标识；11-09 晚：不隔断"),
        ("收货区", 50, "正常室温，防尘", "刚需", "西北卷帘门内", "%.0f ㎡" % A("收货区"), "含垂直输送机占的约 4 ㎡"),
        ("检验区", 50, "正常室温，防尘", "刚需", "收货区正南，隔断 + 两个 3 m 门", "%.0f ㎡" % A("检验区"), "28栋用电需求表：IQC 4 台电脑 + 10 台来料检设备，24 ㎡ 放不下，所以放回 50"),
        ("备料区", 50, "正常室温，防尘", "刚需", "货梯门前", "%.0f ㎡" % A("备料 / 发料区"), ""),
        ("仓库办公区", 15, "空调；隔墙体", "可选（合并）", "并进工作站操作区（3 个工作站 + 3 张办公桌）", "%.0f ㎡" % A("工作站操作区"), "11-07：工作站就是仓库办公区；没有单独隔间"),
        ("合计", 1325, "", "", "", "", "28栋1F 室内约 1,319 ㎡，扣掉楼梯、货梯、洗手间约 1,220 ㎡；需求合计比它大，所以小件料改成 ACR 立体存"),
        ("需求表以外", "", "", "刚需", "南墙 AMR 门、AMR 排队充电、入库输送线；出货通道、出货待发区、南侧通道、物流通道", "%.0f ㎡" % (
            A("AMR 通道") + A("AMR 排队充电 / 入库输送线") + A("出货通道") + A("出货待发区") + A("南侧通道") + A("物流通道")), "外门前、去 26栋 的路、成品仓和货梯之间的路，不能再省"),
        ("需求表以外", "", "", "可选", "洗手间（11-10 加）、垂直输送机（11-05 加）", "%.0f ㎡" % A("洗手间"), ""),
        ("压缩掉的", "", "", "", "ACR 南主通道西半段（西边三条巷道改尽头式）、ACR 北头 6 m、东北包材区西边的通道、原物流通道多出来的宽度", "", "这几块合计约 150 ㎡，给了包材仓和检验区"),
    ]
    for r in rows:
        ws.append(list(r))
    ws.append([])
    ws.append(["ACR 南主通道（第二条横通道）三种做法", "箱位", "仿真出库（箱 / 小时）", "采用", "说明"])
    for c in ws[ws.max_row]:
        c.fill, c.font = HFILL, HF
    for r in (("取消，全部巷道尽头式，取箱口在巷道南头", 3712, 72, "","任务越积越多：巷道进出要走两趟，取箱口、空箱架还占着巷道"),
              ("只留东边三条巷道那一段，入库口、空箱架挪到东头", sum(acr.values()), 91, "采用", "西边三条巷道尽头式。按海柔真实车身（A42 1.75 × 1.0 m）重排后的数：箱位是现在的，出库约 91 箱 / 小时（小车身示意时约 105）；其余三行是真实车身重排前测的"),
              ("两条都留（除最西一条巷道）", 3072, 114, "", "效率和重排前一样，箱位最少"),
              ("重排前（5 排 46 列，包材 71 ㎡、检验 24 ㎡）", 3600, 115, "", "对照")):
        ws.append(list(r))
    ws.append(["", "", "", "", "同一套仿真（6 台机器人，出库任务约 110 箱 / 小时，跑 1 小时）；仿真里一条巷道同时只进一台机器人，"
               "厂家的调度如果能同巷多车，尽头式的效率会比这里好，要问厂家。"])
    for r in ws.iter_rows(min_row=2):
        for c in r:
            c.alignment = WRAP

    # ================================================================ 容量核对
    ws = sheet(wb, "容量核对", ["类别", "有库存料号", "其中近12月没出库", "有出库的料号", "人工货位上的", "进 ACR 的", "没地方放的（有出库）", "现有在用仓位", "建议"],
               [10, 10, 12, 10, 10, 10, 12, 10, 70])
    sugg = {
        "包材": "放不下的主要是包材 B / C 类（出库合计约 {rest_out} 次，占包材 {rest_pct}）。建议：①搬迁前清呆滞（{dead} 个近一年没出库）；②按订单备包材、减少库存；③或在楼上包装车间的包材周转区放一部分（要你定）。",
        "成品": "托盘货架 %d 托位 + 待发 %d 托位，仓库按每天出货量核一下够不够。" % (pos_of(nF), n_fg_floor),
    }
    total_left = 0
    for g, v in GRP.items():
        st = cat_stat[g]
        lst = BY_CAT.get(g, [])
        with_out = sum(1 for s in lst if s["out"] > 0)
        rest = st["rest"] if g not in ("成品", "不良/报废/客退", "借用", "电池") else []
        if g == "电池":
            rest = []
        rest_out = sum(s["out"] for s in rest)
        total_left += len(rest)
        ws.append([g, v["stock_skus"], v["stock_no_out"], with_out, st["slotted"], len(st["acr"]), len(rest), v["bins"],
                   sugg.get(g, "近一年没出库的 %d 个料号搬迁前先评审（退供应商 / 报废 / 留样），留下的进 ACR C 区。" % v["stock_no_out"] if v["stock_no_out"] else "").format(
                       rest_out=rest_out, rest_pct="%.0f%%" % (100 * rest_out / v["out"]) if v["out"] else "", dead=v["stock_no_out"])])
    for r in ws.iter_rows(min_row=2):
        for c in r:
            c.alignment = WRAP

    ws.append([])
    ws.append(["ACR 立体库", "", "", "", "", "", "", "",
               "按料号数估要约 %d 个料箱（见「ACR 分区」），现有 %d 箱位，约差 %d 箱。近 12 月没出库的料号已经不算在内。"
               "办法：①C 类小件一格多放几个料号（电子、散件每箱 8 格以上）；②清呆滞和 C 类库存；③加到 9 层（要厂家确认）；④货架往北每加 1 列约 +96 箱位，但要占包材仓的地方。"
               "要等仓库补了尺寸、按库存量折箱后再定。" % (round(sum(totes.values())), sum(acr.values()), round(sum(totes.values())) - sum(acr.values()))])
    for c in ws[ws.max_row]:
        c.alignment = WRAP

    # ---------------- 重核：11-06「先清呆滞再核」「以你统计出来的为主」——基准 = 呆滞（一年没出库）不搬、慢动照搬
    stock_class = C["stock_class"]
    cap = sum(acr.values())
    per_level = round(cap / 8)                  # 每加一层的箱位
    # 料箱加密（B / C 类一箱多放几个料号，A 类按 1 个料号占半箱或一箱）：每箱放几个料号
    DENSE = {"A": {"电子": 2, "线材": 1, "硅胶": 1, "五金": 1, "五金散件": 8, "塑胶": 0.5, "半成品": 0.5},
             "B": {"电子": 6, "线材": 3, "硅胶": 3, "五金": 4, "五金散件": 12, "塑胶": 1, "半成品": 1},
             "C": {"电子": 8, "线材": 4, "硅胶": 4, "五金": 6, "五金散件": 12, "塑胶": 2, "半成品": 2}}

    def per_tote(s, k, dense):
        if dense:
            return 1 / DENSE["A" if s["abc"] == "A" else "B" if s["abc"] == "B" else "C"][k]
        return (2 if s["abc"] == "A" else 1) / TOTE_CELLS.get(k, 2)

    dec = C.get("decisions")                    # 读回的清单：{料号: 意见}，没填是 ""，不在清单里的取不到
    DROP = {"退供应商", "报废", "转样品/留样"}
    MOVE = {"保留搬迁", "待定"}

    def by_list(s):                             # 没填的按统计：呆滞不搬、慢动搬
        c = stock_class(s)
        if c == "在用":
            return True
        if c == "慢动":
            return dec.get(s["code"]) not in DROP
        return bool(c) and dec.get(s["code"]) in MOVE

    basis = lambda s: stock_class(s) in ("在用", "慢动")
    SCEN = [   # (情形, 留哪些料, 料箱加密, ACR 箱位, 采用, 说明)
        ("现在有库存的全部料号（呆滞也搬）", lambda s: s["stock"], False, cap, "", "对照"),
        ("基准：呆滞不搬，慢动照搬（11-06 以统计为准）", basis, False, cap, "采用", "呆滞 = 2025-11-01 到 2026-11-05 一次没出过库、现在有库存；清单见呆滞料清单"),
        ("基准 + B / C 类料箱加密", basis, True, cap, "", "B / C 类小件一箱多放几个料号（分格料箱）；是作业规则，不改布局"),
        ("基准 + 加密 + ACR 加到 9 层", basis, True, cap + per_level, "", "+%d 箱位；第 9 层箱底约 3.2 m、箱顶约 3.5 m，喷淋下净距要够，要厂家确认低机身 ACR 够得着" % per_level),
        ("再清掉慢动料（参考）", lambda s: stock_class(s) == "在用", False, cap, "", "近 6 个月没出过库的也不搬"),
    ]
    if dec is not None:
        SCEN.append(("按清单（%s；没填的按统计）" % C["list_name"], by_list, False, cap, "", "呆滞料只有选「保留搬迁」「待定」的才搬；慢动料除了选退供应商、报废、转样品的都搬"))
    scen = []
    for nm, keep, dense, capx, use, note in SCEN:
        n_acr = 0
        tt = sum(per_tote(sl["sku"], sku_key(sl["sku"]), dense) for sl in slots if sl["unit"]["block"] == "P" and sl["sku"]["abc"] == "A")  # 拣选位补货箱
        for g in ACR_CATS:
            for s in BY_CAT.get(g, []):
                if s["code"] in slotted or not keep(s):
                    continue
                n_acr += 1
                tt += per_tote(s, sku_key(s) if g == "五金" else g, dense)
        left = {g: sum(1 for s in BY_CAT.get(g, []) if s["code"] not in slotted and keep(s)) for g in ("包材", "布料")}
        scen.append(dict(name=nm, acr_skus=n_acr, totes=round(tt), cap=capx, gap=round(tt) - capx, pack=left["包材"], cloth=left["布料"], use=use, note=note))
    ws.append([])
    ws.append(["重核（11-06：先清呆滞再核，以统计为准）"])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
    hdr = ["情形", "要进 ACR 的料号", "估算料箱", "ACR 箱位", "差（+ 不够）", "包材没地方放", "布料没地方放", "采用", "说明"]
    ws.append(hdr)
    for i in range(1, len(hdr) + 1):
        ws.cell(row=ws.max_row, column=i).fill, ws.cell(row=ws.max_row, column=i).font = HFILL, HF
    for sc in scen:
        ws.append([sc["name"], sc["acr_skus"], sc["totes"], sc["cap"], sc["gap"], sc["pack"], sc["cloth"], sc["use"], sc["note"]])
        if sc["use"]:
            for c in ws[ws.max_row]:
                c.font = Font(bold=True)
    for r in ws.iter_rows(min_row=ws.max_row - len(scen), max_row=ws.max_row):
        for c in r:
            c.alignment = WRAP
    ws.append(["", "", "", "", "", "", "", "", "料箱数按料号数估（不加密：每料号一格、A 类两格；加密见上），不是按库存量折的；仓库补了尺寸、"
               "按搬迁时的库存量折箱后才是准数。料箱加密的每箱料号数：%s。" % "；".join(
                   "%s 类 %s" % (z, "、".join("%s %s" % (k, v) for k, v in d.items())) for z, d in DENSE.items())])
    ws.cell(row=ws.max_row, column=9).alignment = WRAP

    # ---------------- 清单填写情况（读回仓库填好的呆滞料清单时才有）
    filled = None
    if dec is not None:
        ws = sheet(wb, "清单填写情况", ["类别", "分级", "清单里的料号", "保留搬迁", "待定", "退供应商", "报废", "转样品/留样", "没填", "不在清单里"],
                   [14, 10, 10, 9, 8, 9, 8, 10, 8, 10])
        tiers = ("呆滞一类", "呆滞二类", "呆滞三类", "慢动")
        filled = collections.Counter()
        for g in GRP:
            for t in tiers:
                lst = [s for s in BY_CAT.get(g, []) if stock_class(s) == t]
                if not lst:
                    continue
                c = collections.Counter(dec.get(s["code"], "不在清单里") or "没填" for s in lst)
                filled.update(c)
                ws.append([g, t, sum(v for k, v in c.items() if k != "不在清单里")] +
                          [c[k] for k in ("保留搬迁", "待定", "退供应商", "报废", "转样品/留样", "没填", "不在清单里")])
        ws.append(["合计", "", sum(v for k, v in filled.items() if k != "不在清单里")] +
                  [filled[k] for k in ("保留搬迁", "待定", "退供应商", "报废", "转样品/留样", "没填", "不在清单里")])
        for c in ws[ws.max_row]:
            c.font = Font(bold=True)
        ws.append([])
        ws.append(["说明", "「不在清单里」= 这次数据算出来是呆滞 / 慢动、但填回的清单里没有的料号（清单出得早、后来数据更新了），重核时都按要搬算。"])
        if C.get("list_problems"):
            ws.append([])
            ws.append(["读清单时的问题"])
            for p in C["list_problems"][:200]:
                ws.append(["", p])
    tmp = C["XLSX_OUT"] + ".tmp.xlsx"
    wb.save(tmp)
    os.replace(tmp, C["XLSX_OUT"])

    # ---------------- 给平面图、网页的统计
    stats = dict(
        orient={b: dict(best=P["best"][b], NS=round(P["results"][(b, "NS")]["cost"]), EW=round(P["results"][(b, "EW")]["cost"])) for b in ("K",)},
        acr=acr, acr_rule=C["ACR_RULE"], zone_d={k: round(v, 1) for k, v in zd.items()},
        blocks={b: dict(units=len(us), pos=pos_of(us), flat=cnt_t(us, "flat"), cats=dict(collections.Counter(u.get("cat") or "" for u in us)))
                for b, us in by_block.items()},
        coverage={g: dict(slotted=cat_stat[g]["slotted"], out=cat_stat[g]["out_slotted"], total=GRP[g]["out"]) for g in GRP},
        rooms={r["name"]: area(r["rects"]) for r in ROOMS}, left=total_left, acr_totes=round(sum(totes.values())),
        dist={g: round(cat_stat[g]["dist"], 1) for g in GRP},
        pharm_cover=sum(cat_stat[g]["out_slotted"] for g in ("电子", "线材", "硅胶", "五金")) / sum(GRP[g]["out"] for g in ("电子", "线材", "硅胶", "五金")),
        recheck=scen, list_filled=dict(filled) if filled is not None else None,
    )
    return stats
