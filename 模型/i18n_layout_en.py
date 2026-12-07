# -*- coding: utf-8 -*-
"""搬迁布局页（网页/生产布局v2）和 1F 平面标注（make_layout_plans_v2.py）专用的英文。
共用术语先查 i18n_en.en()（楼上各层页、厂区三维页同一套词），查不到再查本文件的 LOCAL；
平面图上的标签另有 PLAN_LABELS（可带换行，让英文标签在小房间里放得下）。
tr(s) 查不到时返回中文原文并记下来，missing() 列出，导出脚本会打印警告。"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n_en as G  # noqa: E402

CJK = re.compile(r"[　-〿㐀-䶿一-鿿豈-﫿！-｠]")

LOCAL = {
    # ---- 需求表状态
    "按需求": "As requested", "面积不足": "Short of area", "智能仓储代替": "Replaced by automated storage",
    "楼外 / 现有": "Outside / existing", "建议位置": "Suggested location", "已去掉": "Dropped",
    "并入其他区": "Merged into other zones",
    # ---- 需求表说明（i18n_en 没收录的）
    "26栋3F 放约一半（48 m²），其余和设备存储间一起待定":
        "About half (48 m²) on Bldg 26 3F; the rest TBD together with equipment storage",
    "和「生产 / 计划会议室」合用一间：生产部会议室、PMC 计划会议室合用一间；投影、显示屏、黑板":
        "Shares the “Production / planning meeting” room: one room for Production and PMC planning meetings; projector, display, whiteboard",
    # ---- 楼上要拍板的事（各层布局数据.json → decisions）
    "和「文控 / 法规 / 样品室」合用一间（面积算在 品质部/文控资料室 那行）：文控资料室、法规资料室、样品房（留样封存）、PE 样品间（4 工位）合成一间（11-03）":
        "Shares the “Document control / regulatory / samples” room (area counted on the Quality / document control row): document control, "
        "regulatory archive, retained samples (sealed) and PE samples (4 desks) merged into one room (11-03)",
    "和「生产 / 计划会议室」合用一间（面积算在 生产部/会议室 那行）：生产部会议室、PMC 计划会议室合用一间；投影、显示屏、黑板":
        "Shares the “Production / planning meeting” room (area counted on the Production / meeting room row): one room for Production "
        "and PMC planning meetings; projector, display, whiteboard",
    "楼上面积": "Upper-floor area",
    "13 台注塑机一排（科腾 7 台不搬）· 模仓、修模间在西北卷帘门旁 · 南端留西南楼梯和电房（电房 11-11 恢复） · 机台让开柱子 · AMR 经北墙连廊去 28栋":
        "13 molding machines in one row (the 7 Keteng machines are not moved) · mold store and mold repair by the NW roller door · SW stair and electrical room kept at the south end (electrical room restored 11-11) · machines clear of columns · AMRs to Bldg 28 via the north-wall bridge",
    "13 台注塑机一排（科腾 7 台不搬）· 模仓、修模间在西北卷帘门旁 · 南端附房拆掉、只留西南楼梯（11-04） · 机台让开柱子 · AMR 经北墙连廊去 28栋":
        "13 molding machines in one row (the 7 Keteng machines are not moved) · mold store and mold repair by the NW roller door · south-end annex rooms removed, only the SW stair kept (11-04) · machines clear of columns · AMRs to Bldg 28 via the north-wall bridge",
    "11-04：会议室/注塑办公室、品质室、样品室、临时周转仓去掉；科腾 7 台（下排）不搬，原位置留作增量预留":
        "11-04: meeting / molding office, QC room, sample room and temporary buffer store removed; the 7 Keteng machines (lower row) are not moved, their place is reserved for added machines",
    "11-04：第三排 4 台挪到东北角接在上排北头（13 台一排）；模仓、修模间挪到西侧紧挨西北卷帘门，模具从卷帘门进出":
        "11-04: the 4 third-row machines moved to the NE end of the upper row (13 in one row); mold store and mold repair moved to the west side by the NW roller door, molds go in and out through it",
    "按每人约 4 m² 要 200 m² 以上；本稿共用办公区约 247 m²（含两间会议室），够约 55 人，按部门确认的人数再调。":
        "At about 4 m² per person this needs over 200 m²; the shared office in this draft is about 247 m² (incl. two meeting rooms), "
        "enough for about 55 people; to be adjusted to the headcount the departments confirm.",
    "和「大货 / 人资资料室」合用一间（面积算在 大货采购/大货文件，样品，资料 那行）：大货文件、样品和人资档案（文件柜 10、货架 2）合成一间；11-04 和培训室对调，培训室紧挨前台":
        "Shares the “Purchasing / HR archive” room (area counted on the Purchasing / files and samples row): purchasing files and samples merged "
        "with the HR records (10 cabinets, 2 racks) into one room; swapped with the training room on 11-04, so training is next to reception",
    "和「办公室（生产 / PE / 品质）」合用一间（面积算在 生产部/办公室 那行）：37 卡位":
        "Shares the “Office (Production / PE / QA)” room (area counted on the Production / office row): 37 desks (11-04: HR desks merged in)",
    "和「大货 / 人资资料室」合用一间（面积算在 大货采购/大货文件，样品，资料 那行）：大货文件、样品和人资档案（文件柜 10、货架 2）合成一间，紧挨前台（11-03）":
        "Shares the “Purchasing / HR archive” room (area counted on the Purchasing / files and samples row): purchasing files and samples merged "
        "with the HR records (10 cabinets, 2 racks) into one room next to reception (11-03)",
    "楼上四层需求 4,450 m²（扣掉 11-03 去掉的房间），可分配约 4,452 m²，总量基本持平。":
        "The four upper floors need 4,450 m² (after the rooms dropped on 11-03); about 4,452 m² is allocatable, so the totals roughly match.",
    "治疗垫组装、塑胶包胶组装等几个车间仍比需求小，接受本稿的缩减，或把部分功能放到园区其他地方。":
        "Several workshops (therapy pad assembly, plastic & overmold assembly and others) are still smaller than requested: accept this draft's "
        "reductions, or move some functions elsewhere on the site.",
    "老化房、电池分容房": "Burn-in and battery grading rooms",
    "老化房放 28栋2F 无尘车间东南角（11-04，约 150 m²，需求 200）；电池分容房去掉了。":
        "Burn-in is in the SE corner of the Bldg 28 2F cleanroom (11-04, about 150 m², need 200); the battery grading room was dropped.",
    "接受本稿的缩减（治疗垫组装、塑胶包胶组装、包装车间①、老化房各少一些），或把部分功能放到园区其他地方。":
        "Accept this draft's reductions (therapy pad assembly, plastic & overmold assembly, Packaging ① and the burn-in room each somewhat smaller), "
        "or move some functions elsewhere on the site.",
    "11-03 都去掉了（老化房原放 28栋3F，电池分容房原放 28栋2F）；品质部另有安排再加。":
        "Both dropped on 11-03 (burn-in was on Bldg 28 3F, battery grading on Bldg 28 2F); to be added back if Quality plans otherwise.",
    "楼上面积不够": "Not enough area upstairs",
    "楼上四层需求 4,710 m²，可分配约 4,452 m²，差约 260 m²。":
        "The four upper floors need 4,710 m²; about 4,452 m² is allocatable, about 260 m² short.",
    "接受本稿的缩减（治疗垫组装、塑胶包胶组装、老化房各少一些），或把部分功能放到园区其他地方。":
        "Accept this draft's reductions (therapy pad assembly, plastic & overmold assembly and the burn-in room each somewhat smaller), "
        "or move some functions elsewhere on the site.",
    "管理层": "Management",
    "包装车间② 换楼层": "Packaging ② on another floor",
    "需求表放 26栋2F，但 2F 本身就超了 690 m²。": "The survey puts it on Bldg 26 2F, but 2F is already 690 m² over.",
    "挪到 26栋3F，和它包装的塑胶-包胶产品同层（本稿）。":
        "Move it to Bldg 26 3F, on the same floor as the plastic / overmolded products it packs (this draft).",
    "PE 设备存储间 150、工装治具间 100": "PE equipment storage 150, tooling & fixtures 100",
    "PE 设备存储间 150": "PE equipment storage 150",
    "需求表放 26栋2F；工装治具间 100 已按11-09 放 26栋2F 东墙边「设备 / 治具房」（约 100 m²），设备存储间 150 楼里放不下。":
        "The survey puts it on Bldg 26 2F; tooling & fixtures (100) went into the equipment & fixture room on the Bldg 26 2F east wall (about 100 m², 11-09), "
        "but the 150 m² equipment storage does not fit in the buildings.",
    "设备存储间放 26栋后面现有的棚（要看棚多大），或另找地方；也可以问 PE 部设备 / 治具房能不能兼放一部分。":
        "Put equipment storage in the existing shed behind Bldg 26 (depends on the size of the shed) or elsewhere; or ask PE whether part of it can share the equipment & fixture room.",
    "需求表放 26栋2F，放不下；本稿只在 26栋3F 给工装治具间约 48 m²。":
        "The survey puts them on Bldg 26 2F, where they do not fit; this draft gives tooling & fixtures only about 48 m² on Bldg 26 3F.",
    "设备存储间放 26栋后面现有的棚（要看棚多大），或另找地方。":
        "Put equipment storage in the existing shed behind Bldg 26 (depends on the size of the shed), or find another place.",
    "IQC 来料检验房 50": "IQC incoming inspection room 50",
    "需求表放 26栋1F，26栋1F 已排满注塑。": "The survey puts it on Bldg 26 1F, which is fully taken by injection molding.",
    "和 28栋1F 仓库检验区（48 m²）合用，来料收货、检验在一处。":
        "Share the Bldg 28 1F warehouse inspection area (48 m²), so incoming material is received and inspected in one place.",
    "品质部、仓库": "Quality, Warehouse",
    "办公面积": "Office area",
    "生产 / 品质 / PE 37 卡位只报 70 m²，大货采购 12 工位和 PMC 共用 60 m²。":
        "Production / Quality / PE asked for only 70 m² for 37 desks; Purchasing's 12 desks share 60 m² with PMC.",
    "按每人约 4 m² 要 200 m² 以上；本稿共用办公区 135 m² 只够约 30 人，要部门确认人数或减房间。":
        "At about 4 m² per person this needs over 200 m²; the shared office in this draft (135 m²) fits only about 30 people. "
        "Departments to confirm headcount, or reduce rooms.",
    "各部门": "All departments",
    "需求 200 m²（每层 50）；现有 2F、3F 每层约 15 m²，1F 没有。":
        "200 m² requested (50 per floor); existing 2F and 3F have about 15 m² each, 1F has none.",
    "先用现有的；要扩建就得占车间面积，另定。": "Use the existing ones first; any extension takes production space and is decided separately.",
    "人资": "HR",
    "无尘车间等级": "Cleanroom class",
    "三个组装车间要无尘、风淋，等级没写。": "The three assembly workshops need cleanroom conditions and air showers; no class is stated.",
    "塑胶包胶、面膜两个组装车间要无尘、风淋，等级没写（26栋2F 治疗垫 / 控制盒组装 11-04 改普通车间）。": "The plastic / overmold and facial-mask assembly workshops need cleanroom conditions and air showers; no class is stated (the Bldg 26 2F therapy pad / control box assembly became an ordinary workshop on 11-04).",
    "定等级（如 10 万级）后才能做净化和空调方案、算造价。":
        "The class (e.g. Class 100,000 / ISO 8) must be set before the cleanroom and HVAC design and the cost estimate can be done.",
    "生产部、品质部": "Production, Quality",
    "老化房的楼层": "Floor for the burn-in room",
    "需求表没写楼层。": "The survey does not state a floor.",
    "老化房放 28栋3F（158 m²，少 42）。电池分容房原放 28栋2F，11-03 去掉了。":
        "Burn-in room on Bldg 28 3F (158 m², 42 short). The battery grading room was on Bldg 28 2F and was dropped on 11-03.",
    "28栋结构": "Bldg 28 structure",
    "28栋没有消防图，楼梯、货梯、洗手间、柱子按 26栋同结构排。":
        "There is no fire plan for Bldg 28; stairs, freight lift, toilets and columns are laid out as in Bldg 26.",
    "要 28栋各层消防图或现场量一次。": "Obtain the Bldg 28 fire plans for each floor, or measure on site once.",
    "行政 / 厂务": "Admin / Facilities",
    "28栋货车进出": "Truck access to Bldg 28",
    "28栋大门只走人；楼上包装好的成品要从 28栋 2F 吊装门或货梯下来出货。":
        "The Bldg 28 gate is for people only; finished goods packed upstairs come down through the Bldg 28 2F hoist door or by freight lift for shipping.",
    "定货车走哪个门、在哪装车。": "Decide which gate trucks use and where they load.",
    "管理层、仓库": "Management, Warehouse",
    # ---- 2026-11-16 生产布局页重出时补的（设备清单标签、需求表说明、楼上要拍板的事）
    "扩产新增": "Expansion",
    "和 28栋1F 仓库检验区（50 m²，11-10 重排按需求表放回 50）合用，来料收货、检验在一处。":
        "Share the Bldg 28 1F warehouse inspection area (50 m²; set back to the requested 50 in the 11-10 re-plan), "
        "so incoming material is received and inspected in one place.",
    "先用这些；再扩建就得占车间面积，另定。": "Use these first; any further extension takes production space and is decided separately.",
    "28栋没有消防图，楼梯、货梯、洗手间、柱子按 26栋同结构排。梁下净高已有（11-13 提供，楼面到最低的梁底）：一层 4.3 m、二层 3.2 m、三层 3.6 m，两栋一样。":
        "There is no fire plan for Bldg 28; stairs, freight lift, toilets and columns are laid out as in Bldg 26. Clear heights under the lowest beams "
        "are known (provided 11-13, floor to lowest beam soffit): 4.3 m on 1F, 3.2 m on 2F, 3.6 m on 3F, the same in both buildings.",
    "要 28栋各层消防图或现场量一次；楼板底、楼面标高也还没量。":
        "Obtain the Bldg 28 fire plans for each floor, or measure on site once; slab soffit and floor levels have not been measured either.",
    # ---- 26栋 布局变化（_wms_layout_data.py → CHANGES26）
    "11-04：南端盐雾室、办公室（现有品检室）拆掉，并进注塑大厅；盐雾室需求表里没有。11-11：电房不能拆，恢复在东南角原位置（11-04 拆过）":
        "11-04: the south-end salt-spray room and office (existing QC room) removed and merged into the molding hall; the salt-spray room is not in the survey. "
        "11-11: the electrical room must stay, so it is restored at its original place in the SE corner (it had been removed on 11-04)",
    "11-04：南端附房（盐雾室、办公室（现有品检室）、电房）拆掉，只留西南楼梯，东边并进注塑大厅；盐雾室需求表里没有；电房里有配电柜的话要先迁走（待电工确认）":
        "11-04: the south-end annex rooms (salt spray, office (existing QC room), electrical room) removed, only the SW stair kept, "
        "the rest merged into the molding hall; the salt-spray room is not in the survey; the electrical room is empty (confirmed on 11-04)",
    "车间净长按消防图 42.4 m（南北附房之间），会议室/品质室/样品室北移 0.4 m，北端横通道 1.6 m":
        "Clear hall length 42.4 m per the fire plan (between the north and south annexes); meeting room / QC room / sample room moved 0.4 m north; "
        "north cross aisle 1.6 m",
    "上排全部单元放机台北侧；450T→350T 间距 1.8→1.5，350T→180T 1.5→1.72，日精 180T→住友 120T 1.5→1.74（避柱）":
        "All upper-row units on the north side of their machines; spacing 450T→350T 1.8→1.5, 350T→180T 1.5→1.72, "
        "Nissei 180T→Sumitomo 120T 1.5→1.74 (to clear columns)",
    "第三排让开西北卷帘门、西侧装卸口（各留 4.2×3 m 净空），临时周转仓移到装卸口北侧":
        "Third row kept clear of the NW roller door and the west loading door (4.2 × 3 m clear zone at each); "
        "temporary buffer store moved north of the loading door",
    "AMR 从北墙新开门洞经北侧走廊进出，不占南侧附房":
        "AMRs enter and leave through a new opening in the north wall via the north corridor, not through the south annex rooms",
    # ---- 设备清单、功能区表
    "26栋 注塑车间": "Bldg 26 molding hall", "28栋 仓库": "Bldg 28 warehouse", "两栋共用": "Shared by both buildings",
    "现有 · 搬迁": "Existing · relocate", "新增": "New", "新建": "New construction", "自建": "In-house",
    "住友": "Sumitomo", "日精": "Nissei", "震雄": "Chen Hsong", "科腾": "Keteng", "百赞立式": "Baizan vertical", "预留": "Reserved", "新购": "New",
    "按登记表": "Per register",
    "塑胶仓 → 智能仓储": "Plastics store → automated storage",
    "五金、线材、包材、包材1、硅胶、布料、不良品仓": "Hardware, cable, packaging, packaging 1, silicone, fabric and reject stores",
}

# 平面图标签（1F）：优先于共用词表，可以用 \n 指定换行
PLAN_LABELS = {
    "参观通道（兼 AMR 通道）": "Visitor aisle\n(shared with AMRs)",
    "增量预留机台位置": "Reserved for added machines",
    "模具周转区": "Mold staging",
    "卷帘门净空": "Door\nclear zone",
    "装卸口净空": "Dock\nclear zone",
    "物流通道": "Logistics aisle",
    "西侧装卸口（消防出口）": "West loading door\n(fire exit)",
    "西北卷帘门（消防出口）": "NW roller door\n(fire exit)",
    "东北出口": "NE exit",
    "机器人货架区 · 7 排 × 20 列 × 8 层 = 2,208 箱位": "Robotic racking · 7 rows × 20 bays × 8 levels = 2,208 slots",
    "机器人货架区 · 7 排 × 26 列 × 8 层 = 2,816 箱位": "Robotic racking · 7 rows × 26 bays × 8 levels = 2,816 slots",
    "机器人货架区 · 5 排 × 46 列 × 8 层 = 3,600 箱位": "Robotic racking · 5 rows × 46 bays × 8 levels = 3,600 slots",
    "工作站 ×3": "Workstations ×3",
    "入库口（输送线）": "Inbound (conveyor)",
    "空箱回流": "Empty totes",
    "AMR 排队充电": "AMR queue / charging",
    "ACR 充电": "ACR charging",
    "ACR 待命": "ACR standby",
    "南主通道": "South main aisle",
    "北主通道": "North main aisle",
    "西北卷帘门：收货": "NW roller door: receiving",
    "东北出口：出货": "NE exit: shipping",
    "AGV 连廊（新建）": "AGV bridge (new)",
    "AGV 连廊 → 26栋": "AGV bridge → Bldg 26",
    "AGV 连廊 → 28栋": "AGV bridge → Bldg 28",
    "AGV 连廊 → 26栋 · 单车道 1.75 m": "AGV bridge → Bldg 26 · single lane 1.75 m",
    "AGV 连廊 → 26栋 · 进出两条车道 2.96 m": "AGV bridge → Bldg 26 · two lanes, 2.96 m opening",
    "AGV 连廊 → 28栋 · 进出两条车道 2.96 m": "AGV bridge → Bldg 28 · two lanes, 2.96 m opening",
    "AGV 连廊（直的，进出两条车道）": "AGV bridge (straight, two lanes)",
    "AGV 连廊 → 26栋 · 两条车道 + 地牛道 4.25 m": "AGV bridge → Bldg 26 · two lanes + pallet-truck lane, 4.25 m opening",
    "AGV 连廊 → 28栋 · 两条车道 + 地牛道 4.25 m": "AGV bridge → Bldg 28 · two lanes + pallet-truck lane, 4.25 m opening",
    "AGV 连廊（直的，进出两条车道 + 地牛道）": "AGV bridge (straight, two lanes + pallet-truck lane)",
    "地牛 / 人行": "Pallet truck / walk",
    # 11-21 连廊改双层辊道输送线
    "连廊（新建）": "Link (new)",
    "连廊（新建，双层输送线）": "Link (new, two-level conveyor)",
    "AMR 对接台": "AMR docking point",
    "连廊输送线 → 26栋 · 门洞 4.25 m": "Link conveyor → Bldg 26 · 4.25 m opening",
    "连廊输送线 → 28栋 · 门洞 4.25 m": "Link conveyor → Bldg 28 · 4.25 m opening",
    "AMR 充电位 ×4": "AMR charging bays ×4",
    "未来增量": "Future",
    "AMR 充电位 ×3": "AMR charging bays ×3",
    "AGV 连廊 → 28栋 · 单车道 1.75 m": "AGV bridge → Bldg 28 · single lane 1.75 m",
    "小间（现有盐雾室）": "Salt-spray\nroom (existing)",
    "办公室（现有品检室）": "Office\n(existing QC room)",
    "会议室/注塑办公室": "Meeting /\nmolding office",
    "样品室": "Sample\nroom",
    "临时周转仓": "Temporary\nbuffer store",
    "不合格品区": "Nonconforming\nstore",
    "发料口": "Issue point",
    "西北卷帘门：只进（RFID 入库门）": "NW roller door: in only\n(RFID in-gate)",
    "西南门：只出（RFID 出库门）": "SW door: out only\n(RFID out-gate)",
    "东北出口：消防疏散": "NE exit: fire escape only",
    # 11-17 楼上空箱回流、26栋 注塑原料（建议）
    "楼上空箱缓存": "Upstairs empties",
    "原料 / 中央供料区": "Raw material &\ncentral feeding area",
    "供料管道（示意）": "Feed piping\n(indicative)",
}
# 楼上面积那一条带着算出来的数，按句式翻
_DEC_PAT = [
    (re.compile(r"^楼上四层需求 ([\d,]+) m²，可分配约 ([\d,]+) m²，差约 (\d+) m²。$"),
     r"The four upper floors need \1 m²; about \2 m² is allocatable, about \3 m² short."),
    (re.compile(r"^楼上四层需求 ([\d,]+) m²（扣掉 11-03 去掉的房间），可分配约 ([\d,]+) m²，总量基本持平。$"),
     r"The four upper floors need \1 m² (after the rooms dropped on 11-03); about \2 m² is allocatable, so the totals roughly match."),
]
# 28栋仓库 11-06 重排的货架标注（factory_layout_v2.shelves28）
_DEC_PAT += [
    (re.compile(r"^药房式拣选 (\d+) 格 · ([\d,]+) 个 NFC 位$"), r"Pharmacy-style pick · \1 bays · \2 NFC locations"),
    (re.compile(r"^包材层板 (\d+) 格 · ([\d,]+) 位$"), r"Packaging shelving · \1 bays · \2 locations"),
    (re.compile(r"^成品托盘货架 (\d+) 格 · (\d+) 托位 \+ 待发 (\d+)$"), r"FG pallet racking · \1 bays · \2 pallets + \3 dispatch"),
    (re.compile(r"^西侧层板 (\d+) 格（包材 (\d+)、布料 (\d+)）$"), r"West shelving · \1 bays (packaging \2, fabric \3)"),
    (re.compile(r"^北墙层板 (\d+) 格（包材）$"), r"North-wall shelving · \1 bays (packaging)"),
    (re.compile(r"^北墙层板 (\d+) 格（包材 (\d+)、布料 (\d+)）$"), r"North-wall shelving · \1 bays (packaging \2, fabric \3)"),
    (re.compile(r"^成品托盘货架 (\d+) 格 · (\d+) 托位$"), r"FG pallet racking · \1 bays · \2 pallets"),
    (re.compile(r"^托盘货架 (\d+) 托位$"), r"Pallet racking · \1 pallets"),   # 11-18 整托 / 大件包材区
    (re.compile(r"^工作站 ×3 · 兼仓库办公 (\d+)㎡（人面朝东）$"), r"Workstations ×3 · also the warehouse office \1 m² (operators face east)"),
    (re.compile(r"^工作站 ×3 · 兼仓库办公 (\d+)㎡（人面朝南）$"), r"Workstations ×3 · also the warehouse office \1 m² (operators face south)"),
    (re.compile(r"^工作站 ×(\d+) · (\d+)㎡（朝北，兼仓库办公）$"), r"Workstations ×\1 · \2 m², facing north (also office)"),   # 11-18 挪到备料区南边一排
    # 11-10 无人 / 少人版
    (re.compile(r"^工作站 ×5 · (\d+)㎡（1–2 出货码托）$"), r"Workstations ×5 · \1 m² (1–2 palletize outbound)"),
    (re.compile(r"^工作站 ×5 · (\d+)㎡（1 号出货码托）$"), r"Workstations ×5 · \1 m² (No. 1 palletizes outbound)"),
    (re.compile(r"^工作站 ×(\d) · (\d+)㎡（1 号包材拣选）$"), r"Workstations ×\1 · \2 m² (No. 1 picks packaging)"),      # 11-18 成品不进机器人货架
    (re.compile(r"^工作站 ×(\d) · (\d+)㎡（1 号出货码托）$"), r"Workstations ×\1 · \2 m² (No. 1 palletizes outbound)"),      # 11-11 下午：只留 3 台      # 11-11：2 号站改成备料站
    (re.compile(r"^机器人货架 (\d+) 排 × (\d+) 层 · 共 ([\d,]+) 箱位$"), r"Robot racking · \1 rows × \2 levels · \3 slots in total"),
    (re.compile(r"^西区货架 ([\d,]+) 箱位（原成品仓）$"), r"West block \1 slots (former FG store)"),
    (re.compile(r"^北区货架 ([\d,]+) 箱位（原包材仓）$"), r"North block \1 slots (former packaging store)"),
    (re.compile(r"^南区货架 ([\d,]+) 箱位$"), r"South block \1 slots"),
    (re.compile(r"^间距 ([\d.]+) m$"), r"gap \1 m"),                                   # 11-11 货架间距
    (re.compile(r"^货架头净距 ([\d.]+) m$"), r"\1 m between rack ends"),
    (re.compile(r"^成品 ([\d,]+) 箱位$"), r"Finished goods \1 slots"), (re.compile(r"^包材 ([\d,]+) 箱位$"), r"Packaging \1 slots"),      # 11-10 货架按物料类别分区
    (re.compile(r"^电子 ([\d,]+) 箱位$"), r"Electronics \1 slots"), (re.compile(r"^线材 ([\d,]+) 箱位$"), r"Cables \1 slots"),
    (re.compile(r"^电子仓 ([\d,]+) 箱位$"), r"Electronics store \1 slots"),   # 11-16 电子区改名电子仓（原来只有 480 那一条写死在 i18n_en）
    (re.compile(r"^硅胶 ([\d,]+) 箱位$"), r"Silicone parts \1 slots"), (re.compile(r"^五金 / 半成品 ([\d,]+) 箱位$"), r"Hardware / WIP \1 slots"),
    (re.compile(r"^塑胶 ([\d,]+) 箱位$"), r"Plastic parts \1 slots"),
    (re.compile(r"^门宽 ([\d.]+) m$"), r"Door \1 m wide"),           # 11-10 检验区隔断的门
    (re.compile(r"^机器人货架区 · (\d+) 排（两头单面）× (\d+) 列 × (\d+) 层 · ([\d,]+) 箱位$"),
     r"Robotic racking · \1 rows (single-sided at both ends) × \2 bays × \3 levels · \4 slots"),      # 11-10 重排
    (re.compile(r"^布料层板 (\d+) 格$"), r"Fabric shelving · \1 bays"),
]
# 2026-11-16：需求表里带着算出来的面积的说明（面积一变原句就变，所以按句式翻）
_DEC_PAT += [
    (re.compile(r"^需求表放 26栋1F，但 26栋1F 已排满注塑；建议和 28栋1F 仓库检验区（约 (\d+) m²）合用，来料收货、检验在一处，待品质部、仓库定$"),
     r"The survey puts it on Bldg 26 1F, which is fully taken by injection molding; proposed to share the Bldg 28 1F warehouse inspection area "
     r"(about \1 m²) so incoming material is received and inspected in one place; to be decided by Quality and Warehouse"),
    (re.compile(r"^需求 200 m²（每层 50）；现有 2F、3F 每层约 (\d+) m²，28栋1F 新建一间约 (\d+) m²（11-10，货梯东边；26栋1F 注塑车间不设）；离需求还差，再扩建要占车间面积，待定$"),
     r"200 m² requested (50 per floor); existing 2F and 3F have about \1 m² each, and a new one of about \2 m² is built on Bldg 28 1F "
     r"(11-10, east of the freight lift; none in the Bldg 26 1F molding hall); still short of the request, and any further extension takes production space; TBD"),
    (re.compile(r"^需求 200 m²（每层 50）；现有 2F、3F 每层约 (\d+) m²，28栋1F 新建一间约 (\d+) m²（11-10，货梯东边；26栋1F 注塑车间不设）。$"),
     r"200 m² requested (50 per floor); existing 2F and 3F have about \1 m² each, and a new one of about \2 m² is built on Bldg 28 1F "
     r"(11-10, east of the freight lift; none in the Bldg 26 1F molding hall)."),
]
# 2026-11-17：楼上按装修公司实测布置图还原后，合用一间的说明带着图上面积，按句式翻
def _key_en(k):
    return " / ".join((G.en(x) or x) for x in k.split("/"))


_DEC_PAT += [
    (re.compile(r"^和「(.+)」合用一间（面积算在 (.+) 那行）：(.*)$"),
     lambda m: "Shares one room with '%s' (area counted under %s): %s" % (G.en(m.group(1)) or m.group(1), _key_en(m.group(2)), G.en(m.group(3)) or m.group(3))),
]
LOCAL.update({"没排": "Not placed"})
LOCAL.update({"按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 6 排 3,808 箱位（原 7 排 5,064：贴东墙那排放不下撤掉，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 108 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。": "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 6 rows, 3,808 slots (was 7 rows, 5,064: the row on the east wall no longer fits and is removed, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 108 positions (was 156: the row against the robot racks no longer fits; a release-hold zone inside the finished-goods zone costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})   # 11-18 箱位 3,808
LOCAL.update({"按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 6 排 3,736 箱位（原 7 排 5,064：贴东墙那排放不下撤掉，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 108 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。": "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 6 rows, 3,736 slots (was 7 rows, 5,064: the row on the east wall no longer fits and is removed, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 108 positions (was 156: the row against the robot racks no longer fits; a release-hold zone inside the finished-goods zone costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})   # 11-18 箱位 3,736
LOCAL.update({"按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 6 排 3,832 箱位（原 7 排 5,064：贴东墙那排放不下撤掉，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 108 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。": "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 6 rows, 3,832 slots (was 7 rows, 5,064: the row on the east wall no longer fits and is removed, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 108 positions (was 156: the row against the robot racks no longer fits; a release-hold zone inside the finished-goods zone costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})   # 11-18j 箱位 3,832（电池仓通道东段并进防静电房）
LOCAL.update({"按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 6 排 3,856 箱位（原 7 排 5,064：贴东墙那排放不下撤掉，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 108 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。": "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 6 rows, 3,856 slots (was 7 rows, 5,064: the row on the east wall no longer fits and is removed, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 108 positions (was 156: the row against the robot racks no longer fits; a release-hold zone inside the finished-goods zone costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})   # 11-18 成品区划线 + 待放行区
LOCAL.update({"按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 6 排 3,856 箱位（原 7 排 5,064：贴东墙那排放不下撤掉，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 108 托位（原 156：靠机器人货架那排放不下撤掉；成品仓按合规要求围成单独一间又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。": "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 6 rows, 3,856 slots (was 7 rows, 5,064: the row on the east wall no longer fits and is removed, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 108 positions (was 156: the row against the robot racks no longer fits; enclosing the finished-goods store as a room of its own for compliance costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})   # 11-18 成品仓单独一间
LOCAL.update({   # 11-18 28栋1F 按实测外壳重排
    "28栋1F 按实测外壳重排（11-18）":
        "Bldg 28 1F re-laid to the as-built shell (11-18)",
    "按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 6 排 3,856 箱位（原 7 排 5,064：贴东墙那排放不下撤掉，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 114 托位（原 156：靠机器人货架那排放不下撤掉）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。":
        "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 6 rows, 3,856 slots (was 7 rows, 5,064: the row on the east wall no longer fits and is removed, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 114 positions (was 156: the row against the robot racks no longer fits); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions.",
    "箱位少了约四分之一：货架加到 9 层（梁下够不够要消防设计、海柔确认）或把呆滞料清掉再搬，二选一要定。26栋1F 还没按实测重排。":
        "About a quarter fewer slots: either raise the racks to 9 levels (clearance under the beams to be confirmed by the fire designer and Hai Robotics) or clear dead stock before the move — one of the two has to be decided. Bldg 26 1F has not been re-laid to the as-built drawing yet.",
})
_WIDTH = re.compile(r"^(.+?) · 宽 ([\d.]+) m$")
_AREA = re.compile(r"^(.+?) (\d[\d,.]*)㎡(?:（需求 (\d+)）)?$")        # "电池仓 30㎡"、"成品仓 184㎡（需求 200）"
_MISSING = []


def tr(s):
    """中文 → 英文：共用词表 → 本文件 → 原样（无中文）；都查不到返回中文并记下。"""
    if s is None or s == "" or not isinstance(s, str):
        return s
    v = G.en(s)
    if v is not None:
        return v
    if s in LOCAL:
        return LOCAL[s]
    for p, r in _DEC_PAT:
        if p.match(s):
            return p.sub(r, s)
    if not CJK.search(s):
        return s
    if s not in _MISSING:
        _MISSING.append(s)
    return s


def plan_label(s):
    """平面图标签：PLAN_LABELS（可换行）→ 面积标签 → tr()。"""
    if s in PLAN_LABELS:
        return PLAN_LABELS[s]
    m = _WIDTH.match(s)                                # 通道宽度（11-05）："人行通道 · 宽 3.3 m"
    if m:
        return "%s · %s m wide" % (plan_label(m.group(1)), m.group(2))
    m = _AREA.match(s)
    if m:
        name = PLAN_LABELS.get(m.group(1)) or tr(m.group(1))
        t = "%s %s m²" % (name, m.group(2))
        return t + ("\n(requested %s)" % m.group(3) if m.group(3) else "")
    return tr(s)


def missing():
    return list(_MISSING)


def has_cjk(s):
    return bool(CJK.search(s or ""))
# 11-18l 工作站北移以后箱位 3,416、成品托位 114（同上一条，只换数字）
LOCAL.update({'按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 6 排 3,416 箱位（原 7 排 5,064：贴东墙那排放不下撤掉，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 114 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。':
    "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 6 rows, 3,416 slots (was 7 rows, 5,064: the row on the east wall no longer fits and is removed, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 114 positions (was 156: the row against the robot racks no longer fits; a release-hold zone inside the finished-goods zone costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})
# 11-18m 化学品间北移、包材货架退回 20 列以后箱位 3,488（同上，只换数字）
LOCAL.update({'按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 6 排 3,488 箱位（原 7 排 5,064：贴东墙那排放不下撤掉，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 114 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。':
    "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 6 rows, 3,488 slots (was 7 rows, 5,064: the row on the east wall no longer fits and is removed, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 114 positions (was 156: the row against the robot racks no longer fits; a release-hold zone inside the finished-goods zone costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})
# 11-18o 包材北段改大件包材以后箱位 3,056（同上，只换数字）
LOCAL.update({'按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 6 排 3,056 箱位（原 7 排 5,064：贴东墙那排放不下撤掉，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 114 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。':
    "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 6 rows, 3,056 slots (was 7 rows, 5,064: the row on the east wall no longer fits and is removed, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 114 positions (was 156: the row against the robot racks no longer fits; a release-hold zone inside the finished-goods zone costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})
# 11-19c 东边三条巷道压到 1.25 m、贴东墙加回 R7（只做西面）以后：7 排 3,288 箱位
LOCAL.update({"按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 7 排 3,288 箱位（原 7 排 5,064：11-19 东边三条巷道压到 1.25 m、贴东墙那排只做西面，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 114 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。": "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 7 rows, 3,288 slots (was 7 rows, 5,064: on 19 Nov the three east aisles were narrowed to 1.25 m and the row on the east wall has its west face only, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 114 positions (was 156: the row against the robot racks no longer fits; a release-hold zone inside the finished-goods zone costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})
# 11-19e 防静电房加一排以后 3,512 箱位（同上，只换数字）
LOCAL.update({"按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。机器人货架 7 排 3,512 箱位（原 7 排 5,064：11-19 东边三条巷道压到 1.25 m、贴东墙那排只做西面，柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 114 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。": "Bldg 28 1F re-laid to the fit-out contractor's as-built drawing (shell 26.69 × 49.07 m, column pitch 6.88 m, columns 0.72 × 0.42 m), with goods kept ≥ 0.5 m off walls and ≥ 0.3 m off columns per art. 18 of the Warehouse Fire Safety Management Rules (every item checked by the system, all pass). Robot racks: 7 rows, 3,512 slots (was 7 rows, 5,064: on 19 Nov the three east aisles were narrowed to 1.25 m and the row on the east wall has its west face only, one more column is left empty per face beside each column, the building is 0.93 m shorter); finished-goods pallet racks: 114 positions (was 156: the row against the robot racks no longer fits; a release-hold zone inside the finished-goods zone costs 6 more; finished goods go only on the pallet racks, and the former finished-goods aisles in the robot racks now hold packaging); the electronics ESD room now encloses two aisles (partitions 0.5 m off the goods); battery room, restroom, stair doors and vertical conveyor follow the as-built positions."})
LOCAL.update({   # 11-23 未来增量机台的品牌栏；需求表待决定去掉「26栋1F 还没按实测重排」
    "未来增量": "Future",
    "箱位少了约四分之一：货架加到 9 层（梁下够不够要消防设计、海柔确认）或把呆滞料清掉再搬，二选一要定。":
        "About a quarter fewer slots: either raise the racks to 9 levels (clearance under the beams to be confirmed by the fire designer and Hai Robotics) or clear dead stock before the move — one of the two has to be decided.",
})
