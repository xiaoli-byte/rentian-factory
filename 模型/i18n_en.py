# -*- coding: utf-8 -*-
"""中英术语表：平面图、三维模型标注、楼上各层页、厂区三维页、搬迁布局页共用（11-03：页面要支持中英文双语）。
en(s) 把中文名称、备注翻成英文；没收录的返回 None（调用方决定怎么处理），missing() 列出查不到的，方便补表。
术语按医疗器械 GMP / ISO 13485 的常用英文：无尘车间 cleanroom、更衣 gowning、风淋 air shower、物料缓冲间 material airlock、
传递窗 pass box、不合格品 nonconforming (NC)、返工 rework、放行 release、FQC 成品抽检。"""
import re

NAMES = {
    # ---- 楼上各层：房间、区域
    "裁切 / 绣花车间": "Cutting / embroidery", "车缝车间": "Sewing", "布料 / 裁片暂放": "Fabric / cut-piece staging",
    "不合格品隔离（裁切）": "NC cage (cutting)", "治疗垫 / 控制盒组装车间": "Therapy pad / control box assembly",
    "一更（更衣换鞋）": "Gowning 1 (shoes, outerwear)", "二更（洁净更衣）": "Gowning 2 (cleanroom garments)",
    "排废房": "Exhaust room", "充磁房": "Magnetizing room", "物料缓冲间": "Material airlock", "洁具间": "Cleaning-tool room",
    "不合格品隔离": "NC cage", "返工 / 维修区": "Rework / repair", "员工休息室": "Staff break room", "物料暂放区": "Material staging",
    "半成品暂放仓": "WIP store (fire-rated)", "塑胶包胶类组装车间": "Plastic & overmold assembly", "刷胶房": "Glue room",
    "包装车间②": "Packaging ②", "成品待检区": "FG awaiting FQC", "合格待入库": "Released FG", "包装半成品暂放区": "Pre-pack WIP staging",
    "包材周转区": "Packaging material staging", "纸箱暂存": "Carton staging", "去 28栋 连廊": "To Bldg 28 bridge",
    "生产半成品暂放仓": "Production WIP store", "生产治具区": "Production fixtures", "工装治具间（部分）": "Tooling & fixtures (part)",
    "面膜组装车间": "Facial mask assembly", "电晕房": "Corona room", "镭雕房": "Laser marking room", "超声房": "Ultrasonic room",
    "电池分容房": "Battery grading room", "包装车间①": "Packaging ①", "预留间": "Spare room", "预留区": "Reserve area", "去掉": "Dropped", "文控 / 法规 / 样品室": "Document control / regulatory / samples",
    "组装物料暂放区": "Assembly material staging", "物料入口区": "Material entry area", "垂直输送机": "Vertical conveyor", "参观通道 1.5m": "Visitor aisle 1.5 m", "东车道（AMR）": "East lane (AMR)", "参观通道": "Visitor aisle", "物流通道": "Logistics aisle", "物料暂放（裁切）": "Material staging (cutting)", "逃生门": "Escape door",
    "大货 / 人资资料室": "Purchasing / HR archive", "连廊过道": "Bridge passage",
    "试产车间": "Pilot production", "试产物料暂放区": "Pilot material staging", "老化房": "Burn-in room", "实验室": "Laboratory",
    "实验室办公室": "Lab office", "生产辅料房": "Production consumables", "共用办公区": "Shared office",
    "办公室（生产 / PE / 品质）": "Office (Production / PE / QA)", "PMC / 大货采购办公室": "PMC / purchasing office",
    "生产 / 计划会议室": "Production / planning meeting", "接待会议室": "Visitor meeting room", "人资办公卡位": "HR workstations",
    "物料样品室": "Material sample room", "培训室 / 活动室": "Training / activity room", "验货房": "Customer inspection room",
    "样品房": "Retained sample room", "文控资料室": "Document control", "PE 样品间": "PE sample room", "法规资料室": "Regulatory archive",
    "大货资料室": "Purchasing archive", "人资档案室": "HR records", "前台": "Reception",
    "楼梯（现有）": "Stair (existing)", "货梯（现有）": "Freight lift (existing)", "洗手间（现有）": "Toilets (existing)",
    "走廊": "Corridor", "电梯厅": "Lift lobby",
    # ---- 设备、装置
    "绣花机": "Embroidery machine", "裁布台": "Cutting table", "激光机": "Laser cutter", "裁切机": "Die cutter", "花样机": "Pattern sewer",
    "静电测试": "ESD tester", "缝纫机": "Sewing machine", "隔挡": "Divider", "标签柜": "Label cabinet", "风淋": "Air shower", "传递窗": "Pass box",
    "物料入口（货梯来）": "Material entry (from lift)", "吊装卷帘门": "Hoist roller door",
    # ---- 需求表：部门、功能间、位置
    "注塑部": "Injection Molding", "生产部": "Production", "品质部": "Quality", "PE部": "PE", "PMC": "PMC", "大货采购": "Bulk Purchasing",
    "法规部": "Regulatory", "人力资源部": "HR", "仓库": "Warehouse", "公共": "Shared",
    "注塑车间": "Injection molding hall", "成品仓": "Finished goods store", "电子仓": "Electronics store", "半成品仓": "WIP store",
    "电池仓": "Battery store", "塑胶仓": "Plastics store", "收货区": "Receiving", "检验区": "Incoming inspection", "备料区": "Kitting",
    "仓库办公区": "Warehouse office", "治疗垫/控制盒组装车间": "Therapy pad / control box assembly", "裁切/绣花车间": "Cutting / embroidery",
    "车缝": "Sewing", "办公室": "Office", "会议室": "Meeting room", "（未写）": "(not stated)", "IQC来料检验房": "IQC room",
    "PE办公室": "PE office", "样品间": "Sample room", "设备存储间": "Equipment storage", "工装治具间": "Tooling & fixtures",
    "计划，生产会议室": "Planning / production meeting room", "大货采购办公室": "Purchasing office",
    "大货文件，样品，资料": "Purchasing files & samples", "资料室": "Archive", "后勤仓库/保洁工具间": "Facilities store / janitor",
    "26栋后面的棚": "Shed behind Bldg 26", "宿管间": "Dorm manager's room", "门卫室旁": "Next to the guardhouse", "清洁空间": "Cleaning space",
    "司机休息室": "Drivers' rest room", "面试间": "Interview room", "培训室/活动室": "Training / activity room", "档案室": "Records room",
    "办公卡位": "Workstations", "洗手间": "Toilets", "每层 50": "50 per floor", "危废品集中箱": "Hazardous waste bins",
    "28栋外围": "Outside Bldg 28", "垃圾周转车": "Waste carts", "空压机、水塔": "Air compressor, cooling tower",
    "26栋楼顶独立房间": "Separate room on Bldg 26 roof", "独立监控室": "CCTV room", "待定": "TBD", "各层现有洗手间": "Existing toilets, each floor",
    "26栋楼顶": "Bldg 26 roof", "28栋3F 前台旁（建议）": "Bldg 28 3F, by reception (suggested)",
    # ---- 1F（仓储系统布局）
    "注塑大厅": "Injection molding hall", "模仓": "Mold store", "修模间": "Mold repair", "会议室/注塑办公室": "Meeting / molding office", "注塑车间办公室": "Molding office",
    "品质室": "QC room", "样品室": "Sample room", "楼梯": "Stair", "盐雾室": "Salt-spray room", "办公室（现有品检室）": "Office (existing QC room)",
    "电房": "Electrical room", "楼梯 / 货梯": "Stair / freight lift", "小间": "Small room", "小间（现有盐雾室）": "Salt-spray room (existing)", "临时周转仓": "Temporary buffer store", "机器人货架区": "Robotic racking",
    "附房": "Annex room", "AMR 通道": "AMR lane", "AMR 维修间": "AMR service room", "楼梯口通道": "Stair access", "人行通道": "Walkway",
    "工作站操作区": "Workstation area", "仓库办公": "Warehouse office", "主通道": "Main aisle", "通道": "Aisle", "退货区": "Returns",
    "不合格品区": "Nonconforming store", "走廊（通东北出口）": "Corridor (to NE exit)", "货梯": "Freight lift",
    "1F AGV 连廊": "1F AGV bridge", "3F 人行连廊": "3F pedestrian bridge",
}

NOTES = {
    "和车缝合成一个车间，整间围起来：有毛絮、激光机有烟，局部排风、相对负压；绣花机 2、裁切机 6、电脑花样机 3、激光机 1、裁布台 1":
        "One enclosed workshop with sewing: lint and laser fumes, so local exhaust and negative pressure; 2 embroidery machines, 6 die cutters, 3 pattern sewers, 1 laser cutter, 1 cutting table",
    "平车 40、高车 10、人字车 3、长臂车 4；和裁切 / 绣花在同一间，不隔开":
        "40 flatbed, 10 post-bed, 3 zigzag, 4 long-arm machines; same room as cutting / embroidery, no partition",
    "围网上锁；标识、记录后等评审": "Locked mesh cage; identified and logged, awaiting MRB review",
    "无尘（按十万级设计，待品质确认）、风淋；4 条流水线；西北角预留 150 m² 自动化产线（含原更衣、休息区，拆墙）":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; 4 lines; 150 m² reserved for automation in the NW corner (incl. the former gowning and break rooms, walls removed)",
    "人员入口：南楼梯上来沿走廊约 15 m，不穿过裁切车缝": "Staff entry: from the south stair about 15 m along the corridor, not through cutting / sewing",
    "穿洁净服、手消毒，过风淋进车间；出口放静电测试仪": "Cleanroom garments and hand sanitising, then the air shower; ESD tester at the exit",
    "靠东外墙排风，相对负压": "Exhaust through the east wall, negative pressure",
    "两道门互锁：电梯厅一侧拆外包、擦拭后递进车间": "Interlocked doors: unpack and wipe down on the lobby side, then pass into the cleanroom",
    "车间内清洁工具": "Cleaning tools for the cleanroom",
    "二更出来往北；返工按作业指导书，返工后重新检验": "North of gowning 2; rework per work instruction, re-inspected after rework",
    "走廊对面就是一更；封闭的房间，车间里不吃喝": "Across the corridor from gowning 1; enclosed room, no eating or drinking on the floor",
    "组装物料坐货梯上来先放这里，再经物料缓冲间进车间；靠走廊一侧围网":
        "Assembly materials come up by lift and wait here, then enter through the material airlock; meshed off from the corridor",
    "治疗垫，防火防爆": "Therapy pads; fire- and explosion-protected",
    "无尘（按十万级设计，待品质确认）、风淋；6 条流水线往北出，东南预留 200 m² 做自动化产线":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; 6 lines flowing north; 200 m² reserved for automation in the SE",
    "人员入口：南楼梯出来就是；换鞋、脱外衣": "Staff entry right at the south stair; change shoes, remove outerwear",
    "两道门互锁：走廊一侧拆外包、擦拭后递进车间": "Interlocked doors: unpack and wipe down on the corridor side, then pass into the cleanroom",
    "返工按作业指导书，返工后重新检验": "Rework per work instruction, re-inspected after rework",
    "东南角两面外墙，排风、相对负压": "SE corner with two outside walls; exhaust, negative pressure",
    "塑胶-包胶类包装，2 条包装线由东往西，中间隔挡；出口对着成品待检区；不砌墙，靠走廊、电梯厅一侧围网。需求表放 26栋2F，本稿挪到 3F 跟它包装的产品同层":
        "Plastic / overmold packaging; 2 pack lines east to west with a divider; outlet faces FG awaiting FQC; no masonry walls, meshed off from the corridor and lobby. Survey put it on Bldg 26 2F; moved to 3F with the products it packs",
    "包装线出口；等 FQC 抽检": "Pack-line outlet; awaiting FQC sampling",
    "放行后贴合格标识；围网门正对货梯；和待检区合计约 40 m²": "Released and labelled; mesh gate faces the freight lift; about 40 m² with the FQC area",
    "包材在 28栋1F 收货、检验合格后坐货梯上来，紧挨电梯厅": "Packaging materials are received and inspected at Bldg 28 1F, then come up by lift; next to the lobby",
    "外箱、托盘": "Shipping cartons, pallets",
    "从电梯厅往东进东北角，北墙出 3F 连廊；围网隔开，不穿过包装车间":
        "From the lobby east into the NE corner, out through the north wall to the 3F bridge; meshed off, not through packaging",
    "防火防爆，砌墙": "Fire- and explosion-protected, masonry walls",
    "货架；靠走廊一侧围网": "Racking; meshed off from the corridor",
    "封闭的房间，车间里不吃喝": "Enclosed room; no eating or drinking on the floor",
    "需求表放 26栋2F；2F 放不下，先在这里放约一半。货架区围网上锁":
        "Survey put it on Bldg 26 2F; no room there, so about half is here. Racking in a locked mesh cage",
    "无尘（按十万级设计，待品质确认）、风淋；6 条流水线往北出，北墙传递窗递到包装；西北角预留 150 m² 自动化产线":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; 6 lines flowing north, pass boxes in the north wall to packaging; 150 m² reserved for automation in the NW",
    "人员入口：南楼梯上来就是；换鞋、脱外衣": "Staff entry right at the south stair; change shoes, remove outerwear",
    "东南角": "SE corner",
    "南楼梯口；封闭的房间，车间里不吃喝": "At the south stair; enclosed room, no eating or drinking on the floor",
    "排风，靠西外墙": "Exhaust, on the west outside wall",
    "老化后超声": "Ultrasonic welding after burn-in",
    "需求表没写楼层；放在 1F 电池仓楼上": "Floor not stated in the survey; placed above the 1F battery store",
    "面膜类包装，2 条包装线由东往西，中间隔挡：东头接传递窗出来的产品，西头出口经电梯厅到成品待检区；不砌墙，靠电梯厅一侧围网":
        "Mask packaging; 2 pack lines east to west with a divider: product enters from the pass boxes at the east end, leaves at the west end via the lobby to FG awaiting FQC; no masonry walls, meshed off from the lobby",
    "传递窗出来等包装的半成品，在包装线进料头北边": "WIP from the pass boxes waiting for packing, north of the pack-line infeed",
    "包材在 1F 收货、检验合格后坐货梯上来": "Packaging materials are received and inspected at 1F, then come up by lift",
    "包装好的成品等 FQC 抽检": "Packed finished goods awaiting FQC sampling",
    "放行后贴合格标识，坐货梯下 1F 成品仓；和待检区合计约 52 m²": "Released and labelled, down by lift to the 1F finished goods store; about 52 m² with the FQC area",
    "原电梯厅旁的更衣风淋，先不做；以后要从北头进车间，可在南墙开风淋接车间":
        "The former gowning room by the lobby, not fitted out for now; an air shower can be added in its south wall later",
    "3F 连廊在南楼梯旁落地，过道接走廊南头": "The 3F bridge lands beside the south stair; this passage joins the corridor",
    "2 条线；物料暂放区放西墙 3F 吊装卷帘门旁；西南角让给连廊过道": "2 lines; material staging by the west 3F roller door; SW corner given to the bridge passage",
    "需求表没写楼层；所有产品和适配器老化": "Floor not stated in the survey; burn-in of all products and adapters",
    "新产品测试验证": "New-product testing and verification",
    "6–8 卡位，在实验室里隔出": "6–8 desks, partitioned inside the lab",
    "临近车间办公室": "Near the production office",
    "生产 10、品质 14、PE 13、大货采购 12 卡位 + PMC、人资 5 卡位":
        "Desks: Production 10, Quality 14, PE 13, Purchasing 12, plus PMC and 5 for HR",
    "37 卡位": "37 desks",
    "大货采购 12 工位共用；东侧并入原计划会议室腾出的地方": "Shared with 12 purchasing desks; the east part takes the space of the former planning room",
    "生产部会议室、PMC 计划会议室合用一间；投影、显示屏、黑板": "One room for Production and PMC planning meetings; projector, display, whiteboard",
    "周会、供应商沟通": "Weekly meetings, supplier calls",
    "5 卡位": "5 desks",
    "分 2 间（品质留样间）": "Two rooms (QA retained samples)",
    "共用；投影、音响、讲台": "Shared; projector, sound, lectern",
    "客户验货、测试验证": "Customer inspections, test verification",
    "留样封存": "Sealed retained samples",
    "体系文件": "QMS documents",
    "4 工位": "4 workstations",
    "文档、样品": "Documents, samples",
    "文件柜 10、货架 2": "10 file cabinets, 2 racks",
    "打印机、饮水机、储物柜；独立监控室可放这里": "Printer, water dispenser, lockers; the CCTV room can go here",
    "26栋 2F · 治疗垫 / 控制盒（裁切绣花 → 车缝 → 组装）": "Bldg 26 2F · Therapy pads / control boxes (cutting & embroidery → sewing → assembly)",
    "26栋 3F · 塑胶包胶组装 + 包装车间②": "Bldg 26 3F · Plastic & overmold assembly + Packaging ②",
    "28栋 2F · 面膜组装 + 包装车间①": "Bldg 28 2F · Facial mask assembly + Packaging ①",
    "28栋 3F · 试产、品质、办公（生产 / PE / 品质 / PMC / 大货采购 / 法规 / 人资）":
        "Bldg 28 3F · Pilot production, quality, offices (Production / PE / Quality / PMC / Purchasing / Regulatory / HR)",
    "整层大厅约 1,128 m²（南北附房之间 42.4 × 26.6 m），20 台注塑机；南端现有电房、品检室、盐雾室另算":
        "Whole hall about 1,128 m² (42.4 × 26.6 m between the north and south annexes), 20 molding machines; existing electrical, QC and salt-spray rooms at the south end not included",
    "智能仓储（机器人货架 2,208 箱位）代替": "Replaced by automated storage (robotic racking, 2,208 tote slots)",
    "需求表放 26栋1F，但 26栋1F 已排满注塑；建议和 28栋1F 仓库检验区（48 m²）合用":
        "Survey put it on Bldg 26 1F, which is full of molding; suggest sharing the Bldg 28 1F incoming inspection area (48 m²)",
    "需求表放 26栋2F，楼里放不下；建议放 26栋后面现有的棚，或另找地方":
        "Survey put it on Bldg 26 2F; no room in the building; suggest the existing shed behind Bldg 26, or elsewhere",
    "并入共用办公区（需求表填 0）": "Merged into the shared office (survey says 0)",
    "并入 PMC / 大货采购办公室（需求表填 0）": "Merged into the PMC / purchasing office (survey says 0)",
    "需求表：26栋厂房后已有搭好棚": "Survey: a shed already exists behind Bldg 26",
    "需求表：26栋厂房后已有搭好棚，有上下水": "Survey: a shed already exists behind Bldg 26, with water and drainage",
    "需求表：保安室隔壁，不占车间面积": "Survey: next to the guardhouse, not in the production buildings",
    "需求 200 m²（每层 50）；现有 2F、3F 每层约 15 m²，1F 没有，扩建要占车间面积，待定":
        "200 m² requested (50 per floor); existing 2F and 3F have about 15 m² each, 1F none; expanding takes production space, TBD",
    "建议放 28栋东北出口外": "Suggest outside the Bldg 28 NE exit",
    "独立房间；楼顶承载要结构复核": "Separate room; roof load to be checked by a structural engineer",
    "需求表没写位置": "Location not stated in the survey",
    "科孚注塑车间": "Kefu injection molding", "13 台注塑机 · 视觉检测 · 自动装箱": "13 molding machines · vision inspection · auto boxing",
    "29 台注塑机 · 视觉检测 · 自动装箱": "29 molding machines · vision inspection · auto boxing",
    "29 台注塑机三排（现有 11 台，另 18 台是要买和预留的）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送去 28栋":
        "29 molding machines in three rows (11 existing, 18 to be bought or reserved): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to Bldg 28",
    "整层大厅约 1,160 m²（南端盐雾室、品检室拆掉并进大厅），29 台注塑机三排（现有 11、新增 5、未来增量 5、扩产新增 8；11-16）；南端留西南楼梯和电房（电房 11-11 恢复）":
        "Whole hall about 1,160 m² (the south-end salt-spray and QC rooms removed and merged in), 29 molding machines in three rows (11 existing, 5 new, 5 future, 8 more for expansion; 11-16); the SW stair and the electrical room stay at the south end (electrical room restored 11-11)",
    "13 台注塑机一排（科腾 7 台不搬）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送去 28栋":
        "13 molding machines in one row (the 7 Keteng machines are not moved): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to Bldg 28",
    "整层大厅约 1,160 m²（南端盐雾室、品检室拆掉并进大厅），13 台注塑机（科腾 7 台不搬）；南端留西南楼梯和电房（电房 11-11 恢复）":
        "Whole hall about 1,160 m² (the south-end salt-spray and QC rooms removed and merged in), 13 molding machines (the 7 Keteng machines are not moved); the SW stair and the electrical room stay at the south end (electrical room restored 11-11)",
    "东北角（11-09 方案 C）：新砌两面防火墙、防火门、防爆空调；东南角电房保留（11-11）":
        "NE corner (option C, 11-09): two new fire walls, a fire door and explosion-proof AC; the SE electrical room stays (11-11)",
    "11-11 电房恢复后：AMR 只在南墙门洞这一间里转（进门到放箱车道放满箱、取空箱，东头掉头，回程车道出门），排队充电位 4 个；入库输送线贴电房北墙（lx 12.45–24.4，上层进满箱、下层回空箱），仓储机器人在东边南主通道上取箱、放空箱；机器人区，人员不进":
        "After the electrical room was restored (11-11): AMRs stay in the bay behind the south-wall opening (in to the drop lane, drop a full tote and take an empty one, turn at the east end, out along the return lane), with 4 queue-and-charge positions; "
        "the inbound conveyor runs along the north wall of the electrical room (lx 12.45–24.4, full totes on the upper deck, empties back on the lower deck) and the tote robots pick and return totes from the east part of the south main aisle; robot zone, no staff",
    "配电房，消防图上的现有房间，不能拆（11-11）；11-09 方案 C 拆过，现在恢复原位。门的位置消防图上没画，待现场确认":
        "Electrical room, an existing room on the fire plan; it must stay (11-11). It had been removed in option C (11-09) and is now back at its original place. The fire plan shows no door for it; door position to be confirmed on site",
    "配电房，消防图上的现有房间，不能拆（11-11）；门的位置消防图上没画，待现场确认":
        "Electrical room, an existing room on the fire plan; it must stay (11-11). The fire plan shows no door for it; door position to be confirmed on site",
    "整层大厅约 1,191 m²（南端附房拆掉，并进大厅），13 台注塑机（科腾 7 台不搬）；南端只留西南楼梯":
        "Whole hall about 1,191 m² (the south-end annex rooms removed and merged in), 13 molding machines (the 7 Keteng machines are not moved); only the SW stair kept at the south end",
    "整层大厅约 1,128 m²（南北附房之间 42.4 × 26.6 m），13 台注塑机（科腾 7 台不搬）；南端现有电房、品检室、盐雾室另算":
        "Whole hall about 1,128 m² (42.4 × 26.6 m between the north and south annexes), 13 molding machines (the 7 Keteng machines are not moved); existing electrical, QC and salt-spray rooms at the south end not included",
    "8×7m，西北卷帘门进模具": "8 × 7 m; molds come in through the NW roller door", "8×7m": "8 × 7 m",
    "南墙新开门洞，接连廊；原附房、AMR 维修间拆掉": "New opening in the south wall to the bridge; the former annex room and AMR service room removed",
    "不砌墙，地面画线；防静电地坪，20–28 ℃ / 40–70% RH 靠仓库区整体空调": "No walls, floor marking; ESD flooring, 20–28 °C / 40–70% RH from the warehouse-wide A/C", "20 台注塑机 · 视觉检测 · 自动装箱": "20 molding machines · vision inspection · auto boxing",
    "20 台注塑机：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送去 28栋":
        "20 molding machines, each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to Bldg 28",
    "智能仓储": "Automated warehouse", "2,208 箱位 · 收货、检验、备料 · 成品仓": "2,208 tote slots · receiving, inspection, kitting · finished goods", "2,816 箱位 · 收货、检验、备料 · 成品仓": "2,816 tote slots · receiving, inspection, kitting · finished goods",
    "7 排 × 20 列 × 8 层 = 2208 箱位，6 台仓储机器人": "7 rows × 20 bays × 8 levels = 2,208 slots, 6 storage robots", "7 排 × 26 列 × 8 层 = 2816 箱位，6 台仓储机器人": "7 rows × 26 bays × 8 levels = 2,816 slots, 6 storage robots",
    "用途待定": "Use TBD", "南墙新开门洞，接连廊": "New opening in the south wall to the bridge", "现有附房": "Existing annex room",
    "防静电、防爆空调；锂电池要做防火分隔": "ESD-safe, explosion-proof A/C; lithium batteries need fire separation",
    "防静电、20–28 ℃ / 40–70% RH": "ESD-safe, 20–28 °C / 40–70% RH",
    "入库上架、拣选备料都在工作站做": "Put-away and picking / kitting are done at the workstations",
    "敞开办公位，挨着主通道": "Open desks beside the main aisle",
    "不砌墙；20–28 ℃ / 40–70% RH 靠仓库区整体空调": "No walls; 20–28 °C / 40–70% RH from whole-warehouse A/C",
    "西北卷帘门": "NW roller door", "货梯前，备料上 2F / 3F": "In front of the freight lift; kits go up to 2F / 3F",
    "通北侧走廊、东北出口": "To the north corridor and NE exit",
    "不砌墙，出货用；20–28 ℃ / 40–70% RH 靠仓库区整体空调": "No walls, for shipping; 20–28 °C / 40–70% RH from whole-warehouse A/C",
    "退货、召回品单独存放，上锁": "Returned and recalled goods kept separately, locked",
    "来料、成品不合格品隔离上锁，标识、记录后等评审": "Nonconforming incoming material and finished goods, locked; identified and logged, awaiting MRB review",
    "治疗垫 / 控制盒（裁切绣花 → 车缝 → 组装）": "Therapy pads / control boxes (cutting & embroidery → sewing → assembly)",
    "塑胶包胶组装 + 包装车间②": "Plastic & overmold assembly + Packaging ②",
    "面膜组装 + 包装车间①": "Facial mask assembly + Packaging ①",
    "试产、品质、办公（生产 / PE / 品质 / PMC / 大货采购 / 法规 / 人资）":
        "Pilot production, quality, offices (Production / PE / Quality / PMC / Purchasing / Regulatory / HR)",
    "Z 形，两条单向 AMR 车道：满箱去 28栋、空箱回 26栋": "Z-shaped, two one-way AMR lanes: full totes to Bldg 28, empties back to Bldg 26",
    "Z 形，外宽 3 m，约 22 m；26栋东北角 ↔ 28栋南楼梯旁": "Z-shaped, 3 m wide, about 22 m; Bldg 26 NE corner ↔ beside the Bldg 28 south stair",
}

NAMES.update({"更衣 / 风淋": "Gowning / air shower", "洁具区": "Cleaning-tool area"})
_G = ("change shoes at the door (bench separating outside and inside), put on cleanroom garments, wash and sanitise hands, then the air shower; "
      "ESD tester at the exit")
NOTES.update({   # 11-03：一间更衣（不要二更）、去掉休息室、26栋2F 走廊西侧拆隔断
    "和车缝合成一个车间；东带部分围起来（激光机、裁切机在这边，局部排风），西带对走廊敞开；绣花机 2、裁切机 6、电脑花样机 3、激光机 1、裁布台 1":
        "One workshop with sewing; the east-band part is enclosed (laser and die cutters, local exhaust), the west-band part is open to the corridor; "
        "2 embroidery machines, 6 die cutters, 3 pattern sewers, 1 laser cutter, 1 cutting table",
    "人员入口：南楼梯上来沿走廊约 15 m，不穿过裁切车缝；进门换鞋（换鞋凳分开内外），换洁净服、洗手消毒，过风淋进车间；出口放静电测试仪":
        "Staff entry: from the south stair about 15 m along the corridor, not through cutting / sewing; " + _G,
    "人员入口：南楼梯出来就是；进门换鞋（换鞋凳分开内外），换洁净服、洗手消毒，过风淋进车间；出口放静电测试仪":
        "Staff entry right at the south stair; " + _G,
    "人员入口：南楼梯上来就是；进门换鞋（换鞋凳分开内外），换洁净服、洗手消毒，过风淋进车间；出口放静电测试仪":
        "Staff entry right at the top of the south stair; " + _G,
    "车间内清洁工具，不砌墙": "Cleaning tools for the cleanroom; no walls",
    "更衣出来往北；返工按作业指导书，返工后重新检验": "North of the gowning room; rework per work instruction, re-inspected after rework",
    "组装物料坐货梯上来先放这里，再从电梯厅物料门进车间；对走廊敞开":
        "Assembly materials come up by lift and wait here, then enter through the material door by the lobby; open to the corridor",
    "治疗垫（需求表写防火防爆）；对走廊敞开，不砌墙": "Therapy pads (survey asks for fire and explosion protection); open to the corridor, no walls",
    "需求表放 26栋2F；2F 放不下，先在这里放约 78 m²（需求 100）。货架区围网上锁":
        "Survey put it on Bldg 26 2F; no room there, so about 78 m² (need 100) is here. Racking in a locked mesh cage",
    "需求表没写楼层；放在 1F 电池仓正上方，靠南楼梯": "Floor not stated in the survey; directly above the 1F battery store, by the south stair",
    "包材在 1F 收货、检验合格后坐货梯上来；西墙吊装卷帘门在这一段，只进设备":
        "Packaging materials are received and inspected at 1F and come up by lift; the west hoist door in this section is for equipment only",
    # 11-03：26栋3F、28栋2F 照 26栋2F 一样拆围网、缓冲间
    "塑胶-包胶类包装，2 条包装线由东往西，中间隔挡；出口对着成品待检区；不砌墙，对走廊、电梯厅敞开。需求表放 26栋2F，本稿挪到 3F 跟它包装的产品同层":
        "Plastic / overmold packaging; 2 pack lines east to west with a divider; outlet faces FG awaiting FQC; no walls, open to the corridor and lobby. "
        "Survey put it on Bldg 26 2F; moved to 3F with the products it packs",
    "放行后贴合格标识；正对货梯；和待检区合计约 40 m²": "Released and labelled; faces the freight lift; about 40 m² with the FQC area",
    "从电梯厅往东进东北角，北墙出 3F 连廊；地面画线，不围": "From the lobby east into the NE corner, out through the north wall to the 3F bridge; marked on the floor, not fenced",
    "需求表写防火防爆；对走廊敞开，不砌墙": "Survey asks for fire and explosion protection; open to the corridor, no walls",
    "货架；对走廊敞开": "Racking; open to the corridor",
    "需求表放 26栋2F；2F 放不下，先在这里放约 78 m²（需求 100）。货架区，对走廊敞开":
        "Survey put it on Bldg 26 2F; no room there, so about 78 m² (need 100) is here. Racking, open to the corridor",
    "面膜类包装，2 条包装线由东往西，中间隔挡：东头接传递窗出来的产品，西头出口经电梯厅到成品待检区；不砌墙，对电梯厅敞开":
        "Mask packaging; 2 pack lines east to west with a divider: product enters from the pass boxes at the east end, leaves at the west end via the "
        "lobby to FG awaiting FQC; no walls, open to the lobby",
    # 11-03：28栋2F 镭雕、超声、电池分容去掉
    "原电池分容房、镭雕房、超声房（11-03 去掉）；先空着，不砌墙":
        "Formerly the battery grading, laser marking and ultrasonic rooms (dropped 11-03); left empty for now, no walls",
    "11-03：28栋2F 这间去掉不要": "11-03: dropped from Bldg 28 2F",
    # 11-03：28栋3F 重排（试产挪到货梯旁、老化 / 辅料删掉、四间资料样品合一、验货和培训对调、办公靠南楼梯）
    "老化房、生产辅料房去掉后空出来（11-03）；以后可扩试产或办公":
        "Freed by dropping the burn-in and production consumables rooms (11-03); can later extend pilot production or the offices",
    "2 条线；在北头货梯旁，电梯厅门正对货梯；物料暂放区在对面西带北头":
        "2 lines; at the north end by the freight lift, lobby door facing the lift; material staging opposite at the north end of the west band",
    "客户验货、测试验证；在货梯旁，门开在电梯厅": "Customer inspection and test verification; by the freight lift, door on the lift lobby",
    "文控资料室、法规资料室、样品房（留样封存）、PE 样品间（4 工位）合成一间（11-03）":
        "Document control, regulatory archive, retained samples (sealed) and PE samples (4 desks) merged into one room (11-03)",
    "大货采购 12 工位共用": "Shared with 12 purchasing desks",
    "11-03：28栋3F 这间删掉": "11-03: dropped from Bldg 28 3F",
    # 11-03：28栋2F 走廊、西带并进无尘车间，老化房放无尘车间东北角，更衣挪到南楼梯门口
    "无尘（按十万级设计，待品质确认）、风淋；东带南段 3 条东西向产线、西带 4 条长线（原走廊并进车间，不设物料暂放区）；东带产线东头出来往北进老化房，经北墙传递窗递到包装；中间预留 150 m² 自动化产线":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; 3 east-west lines in the south of the east band and 4 long lines "
        "in the west band (the former corridor is now part of the cleanroom; no material staging area); east-band lines exit at the east end and "
        "go north into the burn-in room, then through the north-wall pass boxes to packaging; 150 m² reserved for automation in the middle",
    "人员入口：南楼梯门出来就是；进门换鞋、换洁净服、洗手消毒，过北墙风淋进车间（11-04：风淋改开在北墙；北墙东头开逃生门，只出不进；靠楼梯那排更衣柜拆掉，柜子靠东墙）；出口放静电测试仪":
        "Staff entry right at the south stair door; change shoes and gowns, wash and sanitise, then through the air shower in the north wall into the workshop (11-04: shower moved to the north wall; an exit-only escape door at the east end of the north wall; the locker row by the stair removed, lockers on the east wall); ESD tester at the exit",
    "人员入口：南楼梯门出来就是（11-03：挪到角落对着楼梯）；进门换鞋（换鞋凳分开内外），换洁净服、洗手消毒，过风淋进车间；出口放静电测试仪":
        "Staff entry right at the south stair door (11-03: moved to the corner facing the stair); " + _G,
    "需求表没写楼层；无尘车间东北角，11-04 往西扩到 18 m 柱线：东带产线出来先老化，再经北墙传递窗递到包装":
        "Floor not stated in the survey; in the cleanroom's NE corner, extended west to the 18 m column line (11-04): products from the east-band lines are burned in "
        "and then pass through the north-wall pass boxes to packaging",
    "西带南北两段产线中间；西墙吊装卷帘门在这一段，只进设备":
        "Between the north and south line groups in the west band; the west hoist door in this section is for equipment only",
    "无尘（按十万级设计，待品质确认）、风淋；西带 4 条长线、中间 1 条南北向产线（原预留区），主通道沿 9 m 柱线贯通南北；产线出来经东墙门进东南角老化房，老化后经北墙传递窗递到包装":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; 4 long lines in the west band and 1 north-south line in the middle (the former reserve); a main aisle runs the full length along the 9 m column line; products go through doors in the east wall into the SE burn-in room, then through its north-wall pass boxes to packaging",
    "无尘（按十万级设计，待品质确认）、风淋；西带 4 条长线、中间 2 条南北向产线（原预留区，各 14 m，11-04），主通道沿 9 m 柱线贯通南北；产线出来经东墙门进东南角老化房，老化后经北墙传递窗递到包装":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; 4 long lines in the west band and 2 north-south lines in the middle (the former reserve, 14 m each, 11-04); a main aisle runs the full length along the 9 m column line; products go through doors in the east wall into the SE burn-in room, then through its north-wall pass boxes to packaging",
    "需求表没写楼层；11-04 挪到无尘车间东南角，约 150 m²（需求 200）：产线出来经西墙门进来老化，再经北墙传递窗递到包装":
        "Floor not stated in the survey; moved on 11-04 to the cleanroom's SE corner, about 150 m² (need 200): products come in through the west-wall doors for burn-in, then go through the north-wall pass boxes to packaging",
    "西南角，南楼梯北边（11-04 从东南角挪过来）":
        "SW corner, north of the south stair (moved from the SE corner on 11-04)",
    "沿 9 m 柱线贯通：南头接更衣风淋，北头接电梯厅；原纸箱、待检、合格那块并进来（11-04），地面画线":
        "Runs the full length along the 9 m column line: gowning at the south end, lift lobby at the north end; the former carton, FQC and released-goods area merged in (11-04); floor marking only",
    "面膜类包装（11-04 挪到 18 m 柱线以东）：老化房北墙两个传递窗递进来，2 条包装线由南往北，中间隔挡；北头出来经东北角电梯厅门坐货梯下 1F 成品仓；砌隔墙":
        "Mask packaging (moved east of the 18 m column line on 11-04): products come in through two pass boxes in the burn-in room's north wall, 2 pack lines run south to north with a divider; out at the north end through the NE lobby door and down by lift to the 1F finished goods store; partitioned",
    "传递窗出来等包装的半成品，在包装线进料头西边":
        "Pre-pack WIP from the pass boxes, west of the pack lines' infeed",
    "无尘（按十万级设计，待品质确认）、风淋；3 条流水线（两面坐人，线距约 4 m）；西北角预留 150 m² 自动化产线（含原更衣、休息区，拆墙）":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; 3 lines (operators on both sides, line pitch about 4 m); 150 m² reserved for automation in the NW corner (incl. the former gowning and break rooms, walls removed)",
    "无尘（按十万级设计，待品质确认）、风淋；4 条流水线往北出（两面坐人，线距约 4 m），东南预留 200 m² 做自动化产线":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; 4 lines flowing north (operators on both sides, line pitch about 4 m); 200 m² reserved for automation in the SE",
    "生产 10、品质 14、PE 13、大货采购 12 卡位 + PMC、人资 5 卡位；人资卡位并进办公区，东头排 4 排办公位（11-04）":
        "Production 10, QA 14, PE 13, bulk purchasing 12 desks + PMC and HR 5 desks; the HR desks merged into the office, with 4 rows of desks at the east end (11-04)",
    "一间，含品质留样（11-04：中间隔墙拆掉）":
        "One room, incl. QA retained samples (11-04: the middle partition removed)",
    "大货文件、样品和人资档案（文件柜 10、货架 2）合成一间；11-04 和培训室对调，培训室紧挨前台":
        "Bulk-order files, samples and HR records (10 file cabinets, 2 shelves) in one room; swapped with the training room on 11-04, so training is next to reception",
    "2 条线（两面坐人，线距约 4 m），紧挨物料样品室（11-09 实验室和物料样品室对调）；在北头货梯旁，电梯厅门正对货梯；对走廊敞开（11-04）；物料暂放区在对面西带北头":
        "2 lines (operators on both sides, line pitch about 4 m), next to the material sample room (laboratory and sample room swapped, 11-09); at the north end by the freight lift, lobby door facing the lift; open to the corridor (11-04); material staging opposite at the north end of the west band",
    "2 条线（两面坐人，线距约 4 m），紧挨实验室；在北头货梯旁，电梯厅门正对货梯；对走廊敞开（11-04）；物料暂放区在对面西带北头":
        "2 lines (operators on both sides, line pitch about 4 m), next to the laboratory; at the north end by the freight lift, lobby door facing the lift; open to the corridor (11-04); material staging opposite at the north end of the west band",
    "11-04：28栋3F 这间删掉":
        "11-04: dropped from Bldg 28 3F",
    "普通车间，不是无尘车间（11-04）：不砌墙、不设风淋，对走廊、电梯厅敞开；3 条流水线（两面坐人，线距约 4 m）；西北角预留 150 m² 自动化产线":
        "Ordinary workshop, not a cleanroom (11-04): no walls and no air shower, open to the corridor and lift lobby; 3 lines (operators on both sides, pitch about 4 m); 150 m² reserved for automation in the NW corner",
    "西带南头（11-04 标「物料」）：裁切、绣花用的布料等物料；花样机挪到北边靠走廊":
        "South end of the west band (marked 'materials' on 11-04): fabric and other materials for cutting and embroidery; the pattern sewing machines moved north beside the corridor",
    "普通车间，不是无尘车间（11-04）：不砌墙、不设风淋，对走廊、电梯厅敞开；2 条流水线（两面坐人，线距约 4 m；裁切车间扩大后只放得下 2 条）；西北角预留 150 m² 自动化产线":
        "Ordinary workshop, not a cleanroom (11-04): no walls and no air shower, open to the corridor and lift lobby; 2 lines (operators on both sides, pitch about 4 m; only 2 fit after the cutting room was enlarged); 150 m² reserved for automation in the NW corner",
    "和车缝合成一个车间；东带部分围起来（激光机、裁切机在这边，局部排风、排废房），11-04 往北扩到 ly 24.4，东带合计约 430 m²；西带对走廊敞开；绣花机 2、裁切机 6、电脑花样机 3、激光机 1、裁布台 1":
        "One workshop with sewing; the east-band part is enclosed (laser and cutting machines here, local exhaust, exhaust room), enlarged north to ly 24.4 on 11-04, about 430 m² in the east band; the west band is open to the corridor; 2 embroidery machines, 6 cutters, 3 pattern sewing machines, 1 laser cutter, 1 cutting table",
    "靠东外墙排风，相对负压；裁切车间扩大后并进裁切车间（11-04）":
        "Exhaust to the east wall, negative pressure; part of the cutting workshop after it was enlarged (11-04)",
    "无尘（按十万级设计，待品质确认）、风淋；11-04 照 28栋2F 布局：西带 4 条长线、中间 2 条南北向线（各 14 m），主通道沿 9 m 柱线贯通南北；产线出来先放东南角半成品暂放仓，经北墙传递窗递到包装":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; laid out like Bldg 28 2F (11-04): 4 long lines in the west band, 2 north-south lines in the middle (14 m each), a main aisle the full length along the 9 m column line; products go to the WIP store in the SE corner, then through its north-wall pass boxes to packaging",
    "西南角，南楼梯北边；排风、相对负压（11-04 照 28栋2F 电晕房的位置）":
        "SW corner, north of the south stair; exhaust, negative pressure (11-04: where Bldg 28 2F has its corona room)",
    "沿 9 m 柱线贯通：南头接更衣风淋，北头接电梯厅（11-04 照 28栋2F 布局），地面画线":
        "Runs the full length along the 9 m column line: gowning at the south end, lift lobby at the north end (11-04, as on Bldg 28 2F); floor marking only",
    "塑胶-包胶类包装（11-04 照 28栋2F 布局，挪到 18 m 柱线以东）：东南角半成品暂放仓北墙两个传递窗递进来，2 条包装线由南往北，中间隔挡；北头经连廊过道到电梯厅坐货梯；砌隔墙":
        "Plastic / overmold packaging (11-04, as on Bldg 28 2F, east of the 18 m column line): products come through two pass boxes in the SE WIP store's north wall, 2 pack lines run south to north with a divider; out at the north end through the bridge passage to the lobby and down by lift; partitioned",
    "从电梯厅往东进东北角，北墙出 3F 连廊；和包装车间之间砌墙":
        "From the lift lobby east into the NE corner, out of the north wall to the 3F bridge; walled off from packaging",
    "PE 工装治具（需求表放 26栋2F，这里放约 77 m²，需求 100）；在无尘车间东南角，货架区（11-04 照 28栋2F 布局）":
        "PE tooling and fixtures (the survey puts them on Bldg 26 2F; about 77 m² here, need 100); in the cleanroom's SE corner, racking (11-04, as on Bldg 28 2F)",
    "需求表写防火防爆；产线出来先放这里，再经北墙传递窗递到包装（11-04）":
        "The survey asks for fire and explosion protection; products from the lines are staged here first, then pass through the north-wall pass boxes to packaging (11-04)",
    "塑胶-包胶类包装（11-04 照 28栋2F 布局，挪到 18 m 柱线以东）：东南角半成品暂放仓北墙两个传递窗递进来，2 条包装线由南往北，中间隔挡；北头经东北角电梯厅门坐货梯；砌隔墙":
        "Plastic / overmold packaging (11-04, as on Bldg 28 2F, east of the 18 m column line): products come through two pass boxes in the SE WIP store's north wall, 2 pack lines run south to north with a divider; out at the north end through the NE lobby door and down by lift; partitioned",
    "普通车间，不是无尘车间（11-04）：不砌墙、不设风淋，对走廊、电梯厅敞开；东带 2 条线（两面坐人，线距约 4 m），西带 4 条线（11-04，西带只有 6.8 m 宽，台面 0.8 m、背靠背过道约 0.8 m，偏紧）；西北角预留 150 m² 自动化产线":
        "Ordinary workshop, not a cleanroom (11-04): no walls and no air shower, open to the corridor and lift lobby; 2 lines in the east band (operators on both sides, pitch about 4 m) and 4 lines in the west band (11-04; the west band is only 6.8 m wide, so 0.8 m benches with about 0.8 m back-to-back aisles, which is tight); 150 m² reserved for automation in the NW corner",
    "西带南头（11-04 标「物料」）：裁切、绣花用的布料、裁片等物料（原布料 / 裁片暂放并进来）":
        "South end of the west band (marked 'materials' on 11-04): fabric, cut pieces and other materials for cutting and embroidery (the former fabric / cut-piece staging merged in)",
    "无尘（按十万级设计，待品质确认）、风淋；11-04 照 28栋2F 布局：西带 4 条长线、中间 2 条南北向线（各 14 m），主通道沿 9 m 柱线贯通南北；产线出来经东墙门进东南角老化房，老化后经北墙传递窗递到包装":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; laid out like Bldg 28 2F (11-04): 4 long lines in the west band, 2 north-south lines in the middle (14 m each), a main aisle the full length along the 9 m column line; products go through doors in the east wall into the SE burn-in room, then through its north-wall pass boxes to packaging",
    "塑胶-包胶类包装（11-04 照 28栋2F 布局，挪到 18 m 柱线以东）：东南角老化房北墙两个传递窗递进来，2 条包装线由南往北，中间隔挡；北头经东北角电梯厅门坐货梯；砌隔墙":
        "Plastic / overmold packaging (11-04, as on Bldg 28 2F, east of the 18 m column line): products come through two pass boxes in the SE burn-in room's north wall, 2 pack lines run south to north with a divider; out at the north end through the NE lobby door and down by lift; partitioned",
    "11-04：照 28栋2F 在东南角做老化房，约 150 m²：产线出来经西墙门进来老化，再经北墙传递窗递到包装（需求表的老化房 200 m² 放在 28栋2F，这是第二间）":
        "11-04: a burn-in room in the SE corner as on Bldg 28 2F, about 150 m²: products come in through the west-wall doors for burn-in, then go through the north-wall pass boxes to packaging (the survey's 200 m² burn-in room is the one on Bldg 28 2F; this is a second one)",
    "11-04：同 28栋2F 做老化房，约 150 m²，在工装治具间北边、包装车间南边（包装车间往北挪，工装治具间不动）：产线出来经西墙门进来老化，再经北墙传递窗递到包装（需求表的老化房 200 m² 放在 28栋2F，这是第二间）":
        "11-04: a burn-in room as on Bldg 28 2F, about 150 m², north of PE tooling and south of packaging (packaging moved north, tooling unchanged): products come in through the west-wall doors for burn-in, then go through the north-wall pass boxes to packaging (the survey's 200 m² burn-in room is the one on Bldg 28 2F; this is a second one)",
    "无尘（按十万级设计，待品质确认）、风淋；11-04 照 28栋2F 布局：西带 4 条长线、中间 2 条南北向线（各 14 m），主通道沿 9 m 柱线贯通南北；产线出来经东墙门进老化房，老化后经北墙传递窗递到包装；东南角工装治具间":
        "Cleanroom (designed as ISO 8, grade to be confirmed by QA), air shower; laid out like Bldg 28 2F (11-04): 4 long lines in the west band, 2 north-south lines in the middle (14 m each), a main aisle the full length along the 9 m column line; products go through doors in the east wall into the burn-in room, then through its north-wall pass boxes to packaging; PE tooling in the SE corner",
    "塑胶-包胶类包装（11-04 照 28栋2F 布局，在 18 m 柱线以东，后来往北挪让出老化房）：南边老化房北墙两个传递窗递进来，2 条包装线由南往北，中间隔挡；北头经东北角电梯厅门坐货梯；砌隔墙":
        "Plastic / overmold packaging (11-04, as on Bldg 28 2F, east of the 18 m column line, later moved north to make room for the burn-in room): products come through two pass boxes in the burn-in room's north wall to the south, 2 pack lines run south to north with a divider; out at the north end through the NE lobby door and down by lift; partitioned",
    "物料坐货梯上来，从正对货梯的物料门（电梯厅南墙，11-04）进车间，先放这里拆外包装、擦拭后上线":
        "Materials come up by lift and enter through the material door facing the lift (lobby south wall, 11-04); they are unpacked and wiped here before going to the lines",
    "物料坐货梯上来，从电梯厅物料门进来先放这里，拆外包装、擦拭后进车间":
        "Materials come up by lift and enter through the material door from the lobby; unpacked and wiped here before going to the lines",
    "物料由垂直输送机从 1F 备料区送上来（东北角出箱口），机器人接箱送到各条线；大件、补料仍坐货梯从电梯厅物料门进，拆外包装、擦拭后进车间":
        "Materials come up from the 1F kitting area by the vertical conveyor (outlet in the NE corner) and a robot takes each tote to the lines; bulky items and top-ups still come by lift through the material door from the lobby, unpacked and wiped before entering",
    "面膜类包装，2 条包装线由东往西，中间隔挡：东头接传递窗出来的产品，西头出口到成品待检区；砌隔墙，电梯厅两道门（正对货梯一道、东北角包材一道）":
        "Mask packaging; 2 pack lines east to west with a divider: product enters from the pass boxes at the east end and leaves at the west end "
        "to FG awaiting FQC; partition walls, two doors from the lobby (one facing the freight lift, one into the packaging-material corner)",
    "传递窗出来等包装的半成品，在包装线进料头东边": "WIP from the pass boxes waiting for packing, east of the pack-line infeed",
    "包材在 1F 收货、检验合格后坐货梯上来，从电梯厅东头的门进；不够的按需从 1F 仓库补":
        "Packaging materials are received and inspected at 1F and come up by lift, entering through the door at the east end of the lobby; "
        "topped up from the 1F warehouse as needed",
    "放行后贴合格标识，出电梯厅门坐货梯下 1F 成品仓": "Released and labelled, then out through the lobby door and down by lift to the 1F finished goods store",
    # 11-03：28栋3F 第二轮（预留并进试产、实验室挨试产、实验室办公室不隔断、大货和人资档案合一）
    "6–8 卡位，在实验室里，不隔断（11-03）": "6–8 desks inside the laboratory, no partition (11-03)",
    "2 条线，紧挨实验室；在北头货梯旁，电梯厅门正对货梯；预留区并进来（11-03），以后可加线；物料暂放区在对面西带北头":
        "2 lines, next to the laboratory; at the north end by the freight lift, lobby door facing the lift; the reserve area was added "
        "(11-03) for more lines later; material staging opposite at the north end of the west band",
    "大货文件、样品和人资档案（文件柜 10、货架 2）合成一间，紧挨前台（11-03）":
        "Purchasing files and samples merged with the HR records (10 cabinets, 2 racks) into one room next to reception (11-03)",
    # 11-03：包装车间和其他区域隔断
    "面膜类包装，2 条包装线由东往西，中间隔挡：东头接传递窗出来的产品，西头出口经电梯厅到成品待检区；砌隔墙，电梯厅门正对货梯，走廊门进包材、纸箱":
        "Mask packaging; 2 pack lines east to west with a divider: product enters from the pass boxes at the east end, leaves at the west end via the "
        "lobby to FG awaiting FQC; partition walls, the lobby door faces the freight lift, the corridor door takes in packaging materials and cartons",
})

_PAT = [
    (re.compile(r"^线(\d+)$"), r"L\1"),
    (re.compile(r"^包装线(\d+)$"), r"Pack line \1"),
    (re.compile(r"^试产线(\d+)$"), r"Pilot line \1"),
    (re.compile(r"^预留自动化产线 (?:约 )?(\d+) m²$"), r"Reserved automation line \1 m²"),
    (re.compile(r"^(\d\d)栋 ?(\dF)$"), r"Bldg \1 \2"),
    (re.compile(r"^(\d\d)栋$"), r"Bldg \1"),
    (re.compile(r"^3F 连廊 → (\d\d)栋 3F$"), r"3F bridge → Bldg \1 3F"),
]
# 28栋仓库 11-06 重排（warehouse_28.py）
NAMES.update({
    "南侧通道": "South aisle", "西侧层板架": "West shelving", "西侧通道": "West aisle", "药房式拣选区": "Pharmacy-style pick area",
    "备料 / 发料区": "Kitting / issue area", "包材拣选区": "Packaging pick area", "东侧通道": "East aisle",
    "ACR 工作站车道": "ACR workstation lanes", "北墙层板架": "North-wall shelving",
    "来料检测 / IQC，隔断围起来；只留北门（3.0 m 宽）对收货区，待检进、合格出都走这扇门（11-10）；合格品由 K1200 或地牛送到上架工作站":
        "Incoming inspection / IQC, partitioned; one 3.0 m door on the north side to receiving, used both ways (11-10); released goods go to the put-away workstation by K1200 or pallet jack",
    "东北角：北、东是外墙，南、西两面防火隔墙，防火门开南墙对电池仓通道；防爆空调；锂电池在尽端角落，要消防设计确认":
        "NE corner: outer walls north and east, fire-rated partitions south and west, fire door on the south wall to the battery-store aisle; explosion-proof AC; lithium cells in a dead-end corner — to be confirmed by the fire designer",
    "东北角：北、东是外墙，南、西两面防火隔墙，防火门开南墙对电池仓通道；防爆空调；锂电池在尽端角落，要消防设计确认。通道南边是电子仓防静电房（两间不相通）":
        "NE corner: outer walls north and east, fire-rated partitions south and west, fire door on the south wall to the battery-store aisle; explosion-proof AC; lithium cells in a dead-end corner — to be confirmed by the fire designer. "
        "South of the aisle is the electronics ESD room (no connection between the two)",
    "货架间距": "Rack spacing", "北主通道": "North main aisle", "南主通道": "South main aisle",
    "化学品间": "Chemical store", "洗眼器": "Eyewash", "人员门（联锁）": "Staff door (interlocked)",
    "成品待检 / FQC 检验区": "FG hold / FQC area", "电子仓 480 箱位": "Electronics store 480 slots",
    '裁切 / 绣花、车缝的不合格品；车间东北角空地（裁切机北边）。11-16 品质反馈「生产车间需有不合格品区的划分」：地面红线划区、挂标识，不砌墙（同 28栋1F 11-09 的做法），要上锁的话加围网另定':
        'Nonconforming product from cutting / embroidery and sewing; free floor in the NE corner of the workshop (north of the cutting machines). QA feedback on 11-16 (production workshops need a defined nonconforming area): marked with red floor lines and signs, no walls (as on Bldg 28 1F on 11-09); add mesh fencing if it has to be locked',
    '组装车间的不合格品；预留区东北角，靠电梯厅、让开货梯门正对的进料路线。11-16 品质反馈「生产车间需有不合格品区的划分」：地面红线划区、挂标识，不砌墙（同 28栋1F 11-09 的做法），要上锁的话加围网另定':
        'Nonconforming product from assembly; NE corner of the reserve area, by the lobby and clear of the material route straight from the freight lift door. QA feedback on 11-16 (production workshops need a defined nonconforming area): marked with red floor lines and signs, no walls (as on Bldg 28 1F on 11-09); add mesh fencing if it has to be locked',
    '组装、老化的不合格品；无尘车间东南角，更衣东边，让开老化房两扇门。11-16 品质反馈「生产车间需有不合格品区的划分」：地面红线划区、挂标识，不砌墙（同 28栋1F 11-09 的做法），要上锁的话加围网另定':
        'Nonconforming product from assembly and burn-in; SE corner of the cleanroom, east of gowning, clear of the two burn-in room doors. QA feedback on 11-16 (production workshops need a defined nonconforming area): marked with red floor lines and signs, no walls (as on Bldg 28 1F on 11-09); add mesh fencing if it has to be locked',
    '包装车间的不合格品（FQC 判退、包装损坏）；成品待检区北边靠东墙，让开去电梯厅门的通道。11-16 品质反馈「生产车间需有不合格品区的划分」：地面红线划区、挂标识，不砌墙（同 28栋1F 11-09 的做法），要上锁的话加围网另定':
        'Nonconforming product in packaging (FQC rejects, damaged packs); north of the FG hold area on the east wall, clear of the route to the lobby door. QA feedback on 11-16 (production workshops need a defined nonconforming area): marked with red floor lines and signs, no walls (as on Bldg 28 1F on 11-09); add mesh fencing if it has to be locked',
    '试产的不合格品；试产车间东南角，线南边。11-16 品质反馈「生产车间需有不合格品区的划分」：地面红线划区、挂标识，不砌墙（同 28栋1F 11-09 的做法），要上锁的话加围网另定':
        'Nonconforming product from pilot runs; SE corner of pilot production, south of the lines. QA feedback on 11-16 (production workshops need a defined nonconforming area): marked with red floor lines and signs, no walls (as on Bldg 28 1F on 11-09); add mesh fencing if it has to be locked',
    '11-16 品质反馈「成品检验区划分在哪」：包装线北头出口正前方，打好的成品先放这里等 FQC 抽检，合格后送货梯下 1F 成品仓；客户 / 第三方出货检验在 28栋3F 验货房':
        'QA feedback on 11-16 (where is the FG inspection area?): right in front of the north exits of the pack lines; packed FG waits here for FQC sampling, then goes by the freight lift to the 1F FG store once released; customer / third-party shipment inspection is in the inspection room on Bldg 28 3F',
    '客户验货、第三方出货检验（MBG 等客户要求，11-16 品质反馈）、测试验证；在货梯旁，门开在电梯厅，抽检的成品箱从 1F 成品仓坐货梯上来':
        'Customer inspection, third-party pre-shipment inspection (required by customers such as MBG; QA feedback 11-16) and test verification; by the freight lift with its door on the lobby; sampled FG cartons come up by lift from the 1F FG store',
    '注塑的不合格品（视觉检测判退、首件不合格等）；西侧装卸口旁，地面红线划区、挂标识，不砌墙':
        'Nonconforming moldings (vision-inspection rejects, failed first-off parts, etc.); by the west loading door, marked with red floor lines and signs, no walls',
    "胶水、处理剂等化学品（金蝶在库约 50 个料号，几乎都是胶）。洗手间正南边、成品货架北头，防火隔墙围起来，常闭甲级防火门开北墙对洗手间门前通道，门口做挡液坎；不贴外墙，机械排风走风管穿洗手间吊顶到北外墙；里面放防爆柜 / 化学品柜和防漏托盘。洗眼器贴洗手间南墙，接水约 1 m；离货梯 3–4 m。门正对东北角往西北卷帘门的疏散路线，要消防设计确认；易燃的能放多少要等 SDS，量大的甲类要放楼外独立小仓":
        "Glues, primers and other chemicals (about 50 items in stock in Kingdee, almost all glues). Directly south of the toilets at the north end of the finished-goods racks, enclosed by fire-rated partitions, self-closing fire door on the north wall to the aisle in front of the toilets, spill sill at the door; no outer wall, so the mechanical exhaust is ducted through the toilets' ceiling to the north outer wall; flammable-storage / chemical cabinets and spill pallets inside. Eyewash on the toilets' south wall, about 1 m of pipe; 3–4 m from the freight lift. The door faces the escape route from the NE corner to the NW roller door, to be confirmed by the fire design; how much flammable material may be kept awaits the SDS, and large quantities of Class A flammables must go to a separate store outside the building",
    "AMR 只在南墙这一间里转（lx 9.2–18，西边是楼梯、东边是电房）：从直连廊进门（lx 16.0–17.75）直走到输送线前放满箱，旁边取空箱，往西绕一圈回到门口出去；排队充电位 4 个。连廊是单车道，进出一次只走一个方向；人和地牛不从这里去 26栋。入库输送线贴电房北墙（lx 16.2–24.4，上层进满箱、下层回空箱）":
        "AMRs stay inside this south-wall bay (lx 9.2–18, stair to the west, switch room to the east): in through the straight link door (lx 16.0–17.75), straight ahead to the conveyor to drop full totes, pick up empties beside it, loop west and back out through the same door; 4 queue / charging spots. The link is a single lane, one direction at a time; people and pallet jacks no longer go to Bldg 26 this way. The inbound conveyor runs along the north wall of the switch room (lx 16.2–24.4, full totes on the upper level, empties back on the lower).",
    "直的，单车道 1.75 m：满箱去 28栋、空箱回 26栋，一次只走一个方向": "Straight, single 1.75 m lane: full totes to Bldg 28, empties back to Bldg 26, one direction at a time",
    "配电房，消防图上的现有房间，不能拆（11-11）；11-09 方案 C 拆过，现在恢复原位。门不在北墙（11-11），输送线可以贴北墙走；门具体在哪一面待现场确认":
        "Electrical room, an existing room on the fire plan; it must stay (11-11). It had been removed in option C (11-09) and is now back at its original place. Its door is not in the north wall (11-11), so the conveyor can run along that wall; which wall the door is in is to be confirmed on site",
    "成品托盘货架（带卡板）：横梁式 3 层，南北向 3 排 4 面、巷道 2.05 m，从西南门出货；码好的托盘上架、下架、送到门里交接位都用海康机器人 F4U-1000 堆高式叉车机器人（11-12 给的官网参数：1 t、举升 3.0 m、最小通道 1.8 m、车身 1570 × 1040 × 2434 mm）":
        "Finished-goods pallet racking (on pallets): selective beam racks, 3 levels, three north-south rows with four faces and 2.05 m aisles, shipping through the SW door; put-away, retrieval and the run to the hand-over spots inside the door are all done by Hikrobot F4U-1000 stacker forklift robots (official figures, 12 Nov: 1 t, 3.0 m lift, 1.8 m minimum aisle, body 1570 × 1040 × 2434 mm)",
    "出货通道": "Shipping aisle", "出货待发区": "Dispatch staging", "西墙通道": "West-wall aisle", "整托 / 大件包材区": "Pallets / bulky packaging", "电池仓通道": "Aisle to battery store", "入库暂存区": "Put-away staging",
})
NOTES.update({
    "南墙门洞接连廊；人、地牛去 26栋 也走这里，过门避让 AMR": "South-wall opening to the AGV bridge; people and pallet jacks going to Bldg 26 also use it and give way to AMRs at the door",
    "后区：电池重、出库只占 1.4%；防爆空调、防火分隔；北墙门对南侧通道（11-06 由 30 ㎡ 缩到约 23 ㎡，让出去 26栋 的通道）":
        "Back zone: batteries are heavy and only 1.4% of issues; explosion-proof AC and fire separation; north-wall door onto the south aisle (11-06: cut from 30 m² to about 23 m² to make room for the aisle to Bldg 26)",
    "西侧通道 → 南墙门 → 连廊去 26栋（净宽 2.0 m，地牛）": "West aisle → south-wall door → bridge to Bldg 26 (2.0 m clear, pallet jacks)",
    "包材 B 类、布料（布料只供 26栋2F 治疗垫，靠南门一端）": "Class B packaging and fabric (fabric only feeds the Bldg 26 2F therapy pads, so it sits at the south-door end)",
    "北接人行通道、南接南侧通道；净宽 2.3 m": "Joins the walkway to the north and the south aisle to the south; 2.3 m clear",
    "ACR 送箱到工作站：入库上架、拣选、给药房式拣选位补货都在这里做": "ACR robots bring totes here for put-away, picking and refilling the pharmacy-style pick locations",
    "敞开办公位，挨着工作站和拣选区": "Open desks next to the workstations and the pick area",
    "二级拣选：出库最多的电子、线材、硅胶、五金一料一位，每个位贴 NFC；螺丝等散件放平面架；防静电地坪":
        "Second-level picking: the most-issued electronics, cables, silicone and hardware, one SKU per location with an NFC tag; screws and other loose parts on flat shelves; ESD floor",
    "西北卷帘门；待检": "NW roller door; awaiting inspection",
    "发料口：正对货梯门和垂直输送机进箱口，配好的料从这里上 28栋楼上，去 26栋 的走西侧、南侧通道":
        "Issue point facing the freight lift door and the vertical conveyor inlet; kits go upstairs in Bldg 28 from here, kits for Bldg 26 go via the west and south aisles",
    "包材出库占 15%，第二多；轻、体积大，用重型层板，一料一位，靠发料口和走廊":
        "Packaging is 15% of issues, the second largest; light but bulky, on heavy-duty shelving, one SKU per location, next to the issue point and the corridor",
    "成品经走廊去东北出口": "Finished goods go along the corridor to the NE exit",
    "靠西墙一排办公位（1.35 m 深），挨着工作站和收货区": "A row of desks along the west wall (1.35 m deep), next to the workstations and receiving",
    "西侧通道 → 收货区 → 备料区；净宽 2.0 m": "West aisle → receiving → kitting area; 2.0 m clear",
    "机器人专用：从北主通道沿三条车道开到工作站，人员不进": "Robots only: three lanes from the north main aisle to the workstations; no people",
    "三个工作站并排，靠西北卷帘门和发料口：入库上架、拣选、给药房式拣选位补货都在这里做":
        "Three workstations side by side, next to the NW roller door and the issue point: put-away, picking and refilling the pharmacy-style pick locations",
    "原工作站、办公位置；来料从收货区经备料区、主通道用地牛进来；可和 IQC 合用":
        "Former workstation and office area; incoming goods come from receiving via the kitting area and main aisle by pallet jack; can be shared with IQC",
    "备料区 → 检验区；净宽 2.45 m，柱子处 2.15 m": "Kitting area → inspection; 2.45 m clear, 2.15 m at the column",
    "去东北出口的疏散通道和成品出货通道；北墙放一排包材层板后净宽 2.65 m（柱子处 2.4 m），要消防设计确认":
        "Escape route and finished-goods route to the NE exit; with a row of packaging shelving on the north wall it keeps 2.65 m clear (2.4 m at the column), subject to the fire designer",
    "包材（包材拣选区放不下的，出库次数接着排）": "Packaging (the next SKUs by issue count after the packaging pick area)",
    '南墙门洞接连廊；人、地牛去 26栋、去电池仓也走这里，横穿 AMR 车道处画斑马线': 'South-wall opening to the AGV bridge; people and pallet jacks going to Bldg 26 or the battery store also use it; zebra crossing where they cross the AMR lanes',
    '原电房改（11-07）：已有隔墙，加防火门、防爆空调；门开在西墙对 AMR 通道。里面的配电设备要先确认、迁走': 'Converted from the electrical room (11-07): walls already there, add a fire door and explosion-proof AC; door in the west wall onto the AMR lane. Any switchgear inside must be checked and moved first',
    '西南出货门（原封住的门洞重新打开，RFID 出库门）前：成品、退供应商、报废都从这里出': 'In front of the SW shipping door (the sealed opening reopened as the RFID out-gate): finished goods, supplier returns and scrap all leave here',
    '装车前的托盘；RFID 出库门读到再出': 'Pallets waiting for the truck; they leave once the RFID out-gate has read them',
    '出货通道 → 南墙门 → 连廊去 26栋；也通电池仓（净宽 2.0 m，地牛）': 'Shipping aisle → south-wall door → bridge to Bldg 26; also leads to the battery store (2.0 m clear, pallet jacks)',
    '包材 B 类、布料': 'Class B packaging and fabric',
    '成品去西南出货门、人员；净宽 2.3 m': 'Finished goods to the SW shipping door, and people; 2.3 m clear',
    '收货区 → 西侧通道 → 西南出货门（人、成品地牛）；净宽 2.0 m，柱子处 1.95 m': 'Receiving → west aisle → SW shipping door (people and finished-goods pallet jacks); 2.0 m clear, 1.95 m at the column',
    '兼仓库办公（11-07）：三个工作站南北一列，操作员站在西边面朝东，工作站之间放 3 张办公桌；入库上架、拣选备料都在这里做': 'Doubles as the warehouse office (11-07): three workstations in a north-south row, operators on the west side facing east, 3 desks between the stations; put-away and kitting happen here',
    '机器人专用：从北主通道沿车道开上来，横移进三个停靠位，人员不进': 'Robots only: up the lane from the north main aisle, then sideways into the three docks; no people',
    '检验合格、等上架的料箱和托盘，紧挨工作站': 'Released totes and pallets waiting for put-away, next to the workstations',
    '来料从收货区经备料区、主通道用地牛进来；可和 IQC 合用': 'Incoming goods come from receiving via the kitting area and main aisle by pallet jack; can be shared with IQC',
    '备料区 → 检验区、成品仓；净宽 2.45 m 以上': 'Kitting area → inspection and finished goods store; at least 2.45 m clear',
    '西北卷帘门（RFID 入库门）；待检': 'NW roller door (RFID in-gate); awaiting inspection',
    "西北卷帘门（RFID 入库门）；待检和来料检验都在这里（11-07 检验区并入成品仓），检验合格进入库暂存区":
        "NW roller door (RFID in-gate); incoming goods wait and are inspected here (the inspection area was merged into the finished goods store on 11-07); released goods go to put-away staging",
    "横梁式托盘货架 3 层（电动堆高车巷道 2.5–2.6 m）；原药房式拣选区、检验区并进来（11-07）；出货经人行通道、西侧通道到西南出货门":
        "3-level selective pallet racking (2.5–2.6 m aisles for an electric stacker); the former pharmacy-style pick area and inspection area are merged in (11-07); goods ship via the walkway and west aisle to the SW shipping door",
    "备料区 → 成品仓；净宽 2.45 m 以上": "Kitting area → finished goods store; at least 2.45 m clear",
    "走廊西头、货梯旁（11-07）：来料从收货区经备料区、通道用地牛过来，检验合格送入库暂存区；可和 IQC 合用":
        "West end of the corridor by the freight lift (11-07): incoming goods come from receiving via the kitting area and aisle by pallet jack, released goods go to put-away staging; can be shared with IQC",
    "包材（包材拣选区放不下的，出库次数接着排）；11-07 接到东北角靠墙": "Packaging (the next SKUs by issue count after the packaging pick area); extended to the NE corner against the wall on 11-07",
    '通北侧走廊': 'To the north corridor',
    '包材出库占 15%，第二多；轻、体积大，用重型层板，一料一位，靠发料口': 'Packaging is 15% of issues, the second largest; light but bulky, on heavy-duty shelving, one SKU per location, next to the issue point',
    '退货区、不合格品区门口；接北侧走廊': 'Outside the returns and nonconforming stores; joins the north corridor',
    '横梁式托盘货架 3 层（电动堆高车巷道 2.6 m）；原药房式拣选区并进来（11-07）；出货经人行通道、西侧通道到西南出货门': '3-level selective pallet racking (2.6 m aisle for an electric stacker); the former pharmacy-style pick area is merged in (11-07); goods ship via the walkway and west aisle to the SW shipping door',
    '来料、成品不合格品和报废品隔离上锁（金蝶报废仓、生产不良品仓、客退仓的货）；门开在北墙对东侧通道': 'Nonconforming incoming material, finished goods and scrap, segregated and locked (stock from the Kingdee scrap, production-reject and customer-return stores); door in the north wall onto the east aisle',
    '去东北出口的疏散通道（11-07 起不走货）；北墙放一排包材层板后净宽 2.65 m（柱子处 2.4 m），要消防设计确认': 'Escape route to the NE exit (no goods from 11-07); with a row of packaging shelving on the north wall it keeps 2.65 m clear (2.4 m at the column), subject to the fire designer',
    "横梁式托盘货架 3 层（电动堆高车巷道 2.6 m）+ 待发区；成品出库只占 2.1%":
        "3-level selective pallet racking (2.6 m aisle for an electric stacker) plus a dispatch area; finished goods are only 2.1% of issues",
    "来料、成品不合格品和报废品隔离上锁（金蝶报废仓、生产不良品仓、客退仓的货）；门开在北墙对东侧通道，报废品顺路去东北出口":
        "Nonconforming incoming material, finished goods and scrap, segregated and locked (stock from the Kingdee scrap, production-reject and "
        "customer-return stores); door in the north wall onto the east aisle, so scrap goes straight to the NE exit",
})
_PAT.append((re.compile(r"^ACR ([ABC]) 区 ([\d,]+) 箱位$"), r"ACR zone \1 · \2 tote slots"))
# 11-09 按实拍纠正：28栋东北角没有出口
NAMES.update({"北侧走廊": "North corridor", "AMR 排队充电 / 入库输送线": "AMR queue & charging / inbound conveyor"})
NOTES.update({
    "11-09 方案 C 从原电房挪到东北角（原北侧走廊、北墙层板）：北、东是外墙，新砌南、西两面防火隔墙，防火门开南墙对包材北巷道；防爆空调；锂电池在尽端角落，要消防设计确认":
        "Moved from the former electrical room to the NE corner under option C (11-09; the former north corridor and north-wall shelving): north and east are "
        "external walls, two new fire-rated partitions on the south and west, fire door in the south wall onto the packaging north aisle; explosion-proof A/C; "
        "lithium batteries in a dead-end corner need the fire designer's sign-off",
    "南墙门洞接连廊：AMR 进出车道（lx 12.0 进、13.4 出）和人、地牛去 26栋 共用，横穿处画斑马线":
        "South-wall opening to the bridge: AMR in/out lanes (lx 12.0 in, 13.4 out) shared with people and pallet jacks going to Bldg 26; zebra marking where they cross",
    "原电房拆墙（11-09 方案 C）：AMR 排队充电靠南墙（充电桩装南墙），北边一排入库输送线和空箱回流架；机器人区，人员不进":
        "Former electrical room opened up (option C, 11-09): AMR queue and chargers along the south wall, with the inbound conveyor and empty-tote rack in a row "
        "just north of it; robot area, no people",
    "装车前的托盘（6 个）；RFID 出库门读到再出": "Pallets waiting for loading (6); they leave once read by the RFID out-gate",
    "出货通道 → 南墙门 → 连廊去 26栋（人、地牛）；北边贴着货架南头（11-09 方案 C 货架往南加了 6 列），东段贴着机器人南主通道，地面画线隔开；净宽 1.7 m":
        "Shipping aisle → south door → bridge to Bldg 26 (people and pallet jacks); runs along the south end of the racks (extended 6 bays south under option C, 11-09) "
        "and, in its east part, along the robots' south main aisle, separated by floor marking; 1.7 m clear",
    "通检验区、包材北巷道、电池仓门口": "To the inspection area, the packaging north aisle and the battery store door",
    "退货、召回品单独存放；11-09：隔墙拆掉，改 2 m 高可上锁围网（医疗器械规范第 29 条要分区存放），门改围网门":
        "Returned and recalled goods stored apart; 11-09: partition walls removed, replaced by a 2 m lockable mesh fence "
        "(GMP article 29 requires separate storage zones); the door becomes a fence gate",
    "来料、成品不合格品和报废品隔离上锁（金蝶报废仓、生产不良品仓、客退仓的货）；11-09：隔墙拆掉，改 2 m 高可上锁围网（规范第 88 条要隔离），围网门开北边，对东墙托盘货架南头的巷道":
        "Nonconforming incoming material, finished goods and scrap, segregated and locked (stock from the Kingdee scrap, production-reject and "
        "customer-return stores); 11-09: partition walls removed, replaced by a 2 m lockable mesh fence (GMP article 88 requires segregation); "
        "the fence gate is on the north side, onto the aisle at the south end of the east-wall pallet racking",
    "包材取货通道，东头是实墙（东北角没有出口，11-09 按实拍纠正）；净宽 2.65 m（柱子处 2.4 m），南边和包材拣选区北巷道连通；疏散往西经通道、备料区到西北卷帘门，要消防设计确认":
        "Packaging pick aisle with a solid wall at its east end (there is no NE exit; corrected from site photos, 11-09); 2.65 m clear "
        "(2.4 m at the column), open to the north aisle of the packaging pick area; escape is west via the aisle and kitting area to the NW roller door, subject to the fire designer",
    "包材（包材拣选区放不下的，出库次数接着排）；11-07 接到东北角靠墙，11-09 东头靠东墙再加一格":
        "Packaging (the next SKUs by issue count after the packaging pick area); extended to the NE corner on 11-07, plus one bay against the east wall on 11-09",
    "来料、成品不合格品和报废品隔离上锁（金蝶报废仓、生产不良品仓、客退仓的货）；门开在北墙，对东墙托盘货架南头的巷道":
        "Nonconforming incoming material, finished goods and scrap, segregated and locked (stock from the Kingdee scrap, production-reject and "
        "customer-return stores); door in the north wall, onto the aisle at the south end of the east-wall pallet racking",
    "建议放 28栋西南出货门外（东北角没有出口，11-09）": "Suggest outside the Bldg 28 SW shipping door (there is no NE exit, 11-09)",
})
NOTES.update({   # 28栋1F 11-09（另一会话改的出货通道说明）
    '兼仓库办公（11-07）：三个工作站南北一列靠西墙（11-09），操作员背靠西墙、面朝东，工作站之间、北头放 3 张办公桌；入库上架、拣选备料都在这里做；操作员从南头人行通道或北头入库暂存区进出':
        'Doubles as the warehouse office (11-07): three workstations in a north-south row against the west wall (11-09), operators with their backs to the west wall facing east, 3 desks between the stations and at the north end; put-away and kitting happen here; operators come and go via the walkway at the south end or the put-away staging at the north end',
    '机器人专用：从北主通道（第 1 条巷道口）沿车道开上来，横移进三个停靠位，人员不进；南头和人行通道交叉，等 1 号站的机器人停在北主通道北边，不压斑马线':
        'Robots only: up the lane from the north main aisle (at the mouth of aisle 1), then sideways into the three docks; no people; the south end crosses the walkway, and a robot waiting for station 1 stops north of the north main aisle, clear of the zebra crossing',
    '检验合格、等上架的料箱和托盘，紧挨工作站北头（11-09 工作站靠墙后变小，约 10 ㎡）':
        'Released totes and pallets waiting for put-away, right at the north end of the workstations (smaller since the workstations moved against the wall on 11-09, about 10 m²)',
    '成品仓北头横通道：货梯、备料区 → 成品仓各巷道（电动堆高车），西头接人行通道；宽 2.07 m，北边接备料区、通道':
        'Cross aisle at the north end of the finished goods store: freight lift and kitting area → each finished-goods aisle (electric stacker); joins the walkway at its west end; 2.07 m wide, open to the kitting area and aisle to the north',
    '横梁式托盘货架 3 层，全部南北向排（11-09「成品全部横着放」），电动堆高车巷道 2.6 m，从北头主通道进；原药房式拣选区、检验区并进来（11-07）；出货经人行通道、西侧通道到西南出货门':
        '3-level selective pallet racking, all rows running north-south (11-09: put all finished goods crosswise), 2.6 m aisles for an electric stacker entered from the north main aisle; the former pharmacy-style pick area and inspection area are merged in (11-07); goods ship via the walkway and west aisle to the SW shipping door',
    "收货区、成品仓 → 车道东边往南 → 南头横穿 ACR 工作站车道（斑马线，机器人减速让人）→ 西侧通道 → 西南出货门（人、成品地牛）；净宽 2.3 m；成品 A 排西面也从这里叉取（11-09 工作站靠墙后改到这里）":
        "Receiving and finished goods → south along the east side of the lane → across the ACR workstation lanes at the south end (zebra crossing, robots slow down and give way) "
        "→ west aisle → SW shipping door (people and finished-goods pallet jacks); 2.3 m clear; the west face of finished-goods row A is also picked from here (moved here on 11-09 after the workstations went against the wall)",
})
# 26栋2F 11-09（截图）：排废房挪西北角，东墙边做设备 / 治具房、充磁房
NAMES.update({"设备 / 治具房": "Equipment & fixture room", "横过道": "Cross aisle"})
NOTES.update({
    "设备 / 治具房西门前，北接电梯厅（11-09），地面画线":
        "In front of the equipment & fixture room's west door, joining the lift lobby to the north (11-09); floor marking only",
    "裁切车间北墙外：东头是充磁房的门，西头接走廊（11-09），地面画线":
        "Along the outside of the cutting room's north wall: the magnetizing room door at the east end, the corridor at the west end (11-09); floor marking only",
    "和车缝合成一个车间；东带部分围起来（激光机、裁切机在这边，局部排风），11-04 往北扩到 ly 24.4，东带合计约 430 m²（排废房 11-09 挪到西带北头）；西带对走廊敞开；绣花机 2、裁切机 6、电脑花样机 3、激光机 1、裁布台 1":
        "One workshop with sewing; the east-band part is enclosed (laser and cutting machines here, local exhaust), enlarged north to ly 24.4 on 11-04, "
        "about 430 m² in the east band (the exhaust room moved to the north end of the west band on 11-09); the west band is open to the corridor; "
        "2 embroidery machines, 6 cutters, 3 pattern sewing machines, 1 laser cutter, 1 cutting table",
    "普通车间，不是无尘车间（11-04）：不砌墙、不设风淋，对走廊、电梯厅敞开；东带 1 条东西向线（两面坐人；11-09 东墙边做设备 / 治具房、充磁房，原东边那条南北向线去掉），西带 4 条线（11-04，西带只有 6.8 m 宽，台面 0.8 m、背靠背过道约 0.8 m，偏紧）；电梯厅南边预留约 150 m² 自动化产线":
        "Ordinary workshop, not a cleanroom (11-04): no walls and no air shower, open to the corridor and lift lobby; 1 east-west line in the east band "
        "(operators on both sides; on 11-09 the equipment & fixture room and magnetizing room went along the east wall and the north-south line there was removed) "
        "and 4 lines in the west band (11-04; the west band is only 6.8 m wide, so 0.8 m benches with about 0.8 m back-to-back aisles, which is tight); "
        "about 150 m² reserved for automation south of the lift lobby",
    "11-09 从裁切车间东墙边挪到西带北头：西北楼梯南边、垂直输送机西边，门朝东，出门经电梯厅到货梯；靠西外墙排风，相对负压":
        "Moved on 11-09 from the cutting room's east wall to the north end of the west band: south of the NW stair, west of the vertical conveyor, "
        "door facing east, out via the lift lobby to the freight lift; exhaust through the west wall, negative pressure",
    "11-09：约 20 m²，挪到东墙边、裁切车间北墙外；门朝西，门前留约 2.1 m 空地通到走廊":
        "11-09: about 20 m², moved to the east wall just north of the cutting room; door facing west, with about 2.1 m of clear floor in front leading to the corridor",
    "11-09：约 100 m²，东墙边一直连到东北角（原充磁房那块）；放 PE 工装治具、设备；门开在北头（对电梯厅、货梯）和西墙中段（对预留区）":
        "11-09: about 100 m² along the east wall, running into the NE corner (where the magnetizing room was); PE tooling, fixtures and equipment; "
        "doors at the north end (toward the lift lobby and freight lift) and mid-way along the west wall (facing the reserve)",
})
NOTES.update({   # 28栋1F 11-09 晚东西分（货架东半边、成品西半边、来料检测、工作站北头）
    "出货通道 → 南墙门 → 连廊去 26栋（人、地牛）；北边接退货区和主通道南头，东段贴着机器人南主通道，地面画线隔开（11-09 晚）":
        "Shipping aisle → south door → bridge to Bldg 26 (people, pallet jacks); borders the returns area and the south end of the main aisle to the north, "
        "and the robots' south main aisle to the east, separated by floor lines (11-09 evening)",
    "横梁式托盘货架 3 层，南北向排（11-09），西墙一排单面 + 中间一排双面共 114 托位，电动堆高车巷道 2.6 m；11-09 晚东西分：挪到西半边，南头就是出货待发区和西南出货门；成品从货梯下来经主通道进":
        "3-level selective pallet racking running north-south (11-09): a single-sided row on the west wall plus a double-sided row in the middle, 114 pallet positions, "
        "2.6 m aisles for an electric stacker; moved to the west half on the 11-09 evening east-west split, so the dispatch staging and SW shipping door are at its south end; "
        "finished goods come down the freight lift and in along the main aisle",
    "退货、召回品单独存放（医疗器械规范第 29 条分区）；11-09 晚：不隔断，地面画线标出；挨着西南出货门，退供应商的直接出":
        "Returns and recalled goods kept apart (GMP article 29 zoning); 11-09 evening: no partition, marked out on the floor; "
        "next to the SW shipping door, so returns to suppliers go straight out",
    "来料、成品不合格品和报废品（金蝶报废仓、生产不良品仓、客退仓的货）；11-09 晚：不隔断，地面画线标出，挂标识牌（规范第 88 条）；报废从西南出货门出":
        "Nonconforming incoming material, finished goods and scrap (stock from the Kingdee scrap, production-reject and customer-return stores); "
        "11-09 evening: no partition, marked out on the floor with signs (GMP article 88); scrap leaves by the SW shipping door",
    "备料区、货梯 → 来料检测、成品仓、工作站 → 南侧通道、西南出货门（人、地牛、电动堆高车）；贴着机器人货架区西边，地面画线隔开；宽 3.75 m（柱子处 2.55 m）":
        "Kitting area and freight lift → incoming inspection, finished goods, workstations → south aisle and SW shipping door (people, pallet jacks, electric stackers); "
        "runs along the west edge of the robot racking, separated by a floor line; 3.75 m wide (2.55 m at the columns)",
    "来料检测（11-09 晚截图：原工作站位置）：北接收货区，东接主通道；含待检、合格待入库的料，合格的经主通道送工作站上架；可和 IQC 合用":
        "Incoming inspection (screenshot 11-09 evening: where the workstations were): receiving to the north, main aisle to the east; "
        "holds goods awaiting inspection and released goods awaiting put-away, which go along the main aisle to the workstations; can be shared with IQC",
    "来料检测（11-09 晚截图：原工作站位置），隔断围起来（11-10）：北门对收货区（待检进）、东门对主通道（合格出，去工作站上架），"
    "两个门都 3.0 m 宽，地牛拉整托进出；可和 IQC 合用":
        "Incoming inspection (screenshot 11-09 evening: where the workstations were), enclosed by partitions (11-10): "
        "the north door faces receiving (goods in for inspection), the east door faces the main aisle (released goods out to the workstations for put-away); "
        "both doors are 3.0 m wide for pallet jacks with full pallets; can be shared with IQC",
    "兼仓库办公：三个工作站在货架北头排成一行（11-09 晚东西分），机器人从北主通道往北停靠，操作员面朝南、背后就是备料 / 发料区；工作站之间放 3 张办公桌":
        "Doubles as the warehouse office: three workstations in a row at the north end of the racking (11-09 evening east-west split); robots dock northwards from the north main aisle, "
        "operators face south with the kitting / issue area behind them; 3 desks between the stations",
    "发料口：正对货梯门和垂直输送机进箱口，配好的料从这里上 28栋楼上，去 26栋 的走主通道、南侧通道":
        "Issue point facing the freight lift door and the vertical conveyor inlet: kits go up to Bldg 28's upper floors from here; kits for Bldg 26 go via the main and south aisles",
    "通北墙层板架、包材北巷道、电池仓门口":
        "Leads to the north-wall shelving, the packaging area's north aisle and the battery store door",
    "通洗手间、包材北巷道、电池仓门口":
        "Leads to the toilets, the packaging area's north aisle and the battery store door",
    "新建（11-10）：货梯东边、楼上洗手间正下方，东到电池仓西墙；门朝南对通道。原北墙层板架（布料 2 格、包材 2 格）删掉，布料暂时没有货位":
        "New (11-10): east of the freight lift, directly below the upper-floor toilets, up to the battery store's west wall; door faces south onto the aisle. "
        "The former north-wall shelving (2 bays of fabric, 2 of packaging) is removed, so fabric has no storage location for now",
    "新建（11-10）：放货梯东边，AGV 门洞以东；门朝南对北端横通道，去东北出口改走横通道再往北（待消防确认）":
        "New (11-10): east of the freight lift, beyond the AGV doorway; door faces south onto the north cross aisle; the route to the NE exit "
        "now runs along the cross aisle and then north (to be confirmed by the fire designer)",
    "原西侧层板架挪过来（11-09 晚东西分，西墙改放成品）：北墙 2 格布料、东西两侧各 1 格包材；原来 7 格，少 3 格":
        "The former west-wall shelving moved here (11-09 evening east-west split; the west wall now holds finished goods): 2 bays of fabric on the north wall, "
        "1 bay of packaging on each side; 7 bays before, 3 fewer now",
    "3,600 箱位 · 收货、检验、备料 · 成品仓": "3,600 tote slots · receiving, inspection, kitting · finished goods",
    "5 排 × 46 列 × 8 层 = 3600 箱位，6 台仓储机器人": "5 rows × 46 bays × 8 levels = 3,600 slots, 6 storage robots",
})
NOTES.update({   # 28栋1F 11-10：主通道取消改放成品货架，成品巷道 2.0 m
    "出货通道 → 南墙门 → 连廊去 26栋（地牛、堆高车）；北边接退货区和成品仓东巷道南口，东段贴着机器人南主通道，地面画线隔开（11-10 主通道取消）":
        "Shipping aisle → south door → bridge to Bldg 26 (pallet jacks, stackers); borders the returns area and the south mouth of the finished-goods east aisle to the north, "
        "and the robots' south main aisle to the east, separated by floor lines (11-10: main aisle removed)",
    "横梁式托盘货架 3 层，南北向排（11-09），西墙一排单面 + 中间一排双面 + 东边一排单面共 180 托位，巷道 2.0 m（11-10，"
    "堆高车按 2.0 m 直角堆垛通道选型）；11-10 原主通道取消改放成品货架，检验区缩小后西排、中排往北各加 2 格；"
    "成品从货梯下来经物流通道进东巷道，出货往南经南侧通道到西南出货门":
        "3-level selective pallet racking running north-south (11-09): a single-sided row on the west wall, a double-sided row in the middle and a single-sided row on the east, "
        "180 pallet positions, 2.0 m aisles (11-10; choose a stacker rated for a 2.0 m right-angle stacking aisle); 11-10 the former main aisle now holds racking, "
        "and after the inspection area was made smaller the west and middle rows each gained 2 bays to the north; "
        "finished goods come down the freight lift and along the logistics aisle into the east aisle, and leave south via the south aisle to the SW shipping door",
    "来料检测（11-09 晚截图：原工作站位置），隔断围起来（11-10），11-10 要求缩小到约 24 ㎡：北门对收货区（待检进）、"
    "东门对物流通道（合格出，去工作站上架），两个门都 3.0 m 宽，地牛拉整托进出；放一张检验台 + 待检、合格各约 2 托；可和 IQC 合用":
        "Incoming inspection (screenshot 11-09 evening: where the workstations were), enclosed by partitions (11-10) and reduced to about 24 m² (11-10): "
        "the north door faces receiving (goods in for inspection), the east door faces the logistics aisle (released goods out to the workstations for put-away); "
        "both doors are 3.0 m wide for pallet jacks with full pallets; room for one inspection table plus about 2 pallets each awaiting inspection and released; can be shared with IQC",
    "横梁式托盘货架 3 层，南北向排（11-09），西墙一排单面 + 中间一排双面 + 东边一排单面共 144 托位，巷道 2.0 m（11-10，"
    "堆高车按 2.0 m 直角堆垛通道选型）；11-10 原主通道取消改放成品货架；成品从货梯下来经物流通道进东巷道，出货往南经南侧通道到西南出货门":
        "3-level selective pallet racking running north-south (11-09): a single-sided row on the west wall, a double-sided row in the middle and a single-sided row on the east, "
        "144 pallet positions, 2.0 m aisles (11-10; choose a stacker rated for a 2.0 m right-angle stacking aisle); 11-10 the former main aisle now holds racking; "
        "finished goods come down the freight lift and along the logistics aisle into the east aisle, and leave south via the south aisle to the SW shipping door",
    "检验区东门（合格出）→ 工作站上架；货梯、备料区 → 成品仓东巷道（地牛、电动堆高车）；宽 3.75 m（柱子处 2.55 m），贴着机器人区，地面画线隔开（11-10 主通道取消后留下的北头一段）":
        "Inspection east door (released goods out) → workstations for put-away; freight lift and kitting area → finished-goods east aisle (pallet jacks, electric stackers); "
        "3.75 m wide (2.55 m at the columns), along the robot area, separated by a floor line (the north stretch left after the main aisle was removed on 11-10)",
    "来料检测（11-09 晚截图：原工作站位置），隔断围起来（11-10）：北门对收货区（待检进）、东门对物流通道（合格出，去工作站上架），"
    "两个门都 3.0 m 宽，地牛拉整托进出；可和 IQC 合用":
        "Incoming inspection (screenshot 11-09 evening: where the workstations were), enclosed by partitions (11-10): "
        "the north door faces receiving (goods in for inspection), the east door faces the logistics aisle (released goods out to the workstations for put-away); "
        "both doors are 3.0 m wide for pallet jacks with full pallets; can be shared with IQC",
    "发料口：正对货梯门和垂直输送机进箱口，配好的料从这里上 28栋楼上，去 26栋 的走物流通道、成品仓东巷道、南侧通道":
        "Issue point facing the freight lift door and the vertical conveyor inlet: kits go up to Bldg 28's upper floors from here; "
        "kits for Bldg 26 go via the logistics aisle, the finished-goods east aisle and the south aisle",
})
# 11-12 28栋南端重排
NAMES.update({"出货装卸区": "Loading / staging area"})
NOTES.update({
    '西南门里的装卸、备货区：厢式货车倒车把车尾停在门口，叉车机器人不出门，在门里从车尾叉取；地面备货位 6 托（一车），货车没到先把货备在这里，卸车也先卸到这里、货车走了再上架；托盘货架两条巷道的南头直通这里；中间那块是退货区':
        'Loading and staging area inside the SW door: a box truck backs up with its tail at the door and the forklift robot works from inside, without leaving the building. '
        'Six floor staging positions (one truckload): outbound pallets are staged here before the truck arrives, and inbound pallets are unloaded here first and put away after the truck has left. '
        'Both pallet-rack aisles open straight onto this area; the block in the middle is the returns area.',
    '成品托盘货架（带卡板）：横梁式 3 层，南北向 3 排 4 面、巷道 2.05 m，南头接出货装卸区、从西南门出货；码好的托盘上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人（11-12 给的官网参数：1 t、举升 3.0 m、最小通道 1.8 m、车身 1570 × 1040 × 2434 mm）':
        'Finished-goods pallet racking (on pallets): 3-level selective racking, three north–south rows with four faces, 2.05 m aisles opening onto the loading / staging area at the south end; shipped through the SW door. '
        'Put-away, retrieval and truck loading / unloading are done by a Hikrobot F4U-1000 stacker forklift robot '
        '(official figures, 12 Nov: 1 t, 3.0 m lift, 1.8 m minimum aisle, body 1570 × 1040 × 2434 mm).',
})
_PAT.append((re.compile(r"^备货位 (\d+) 托$"), r"Staging: \1 pallets"))
NAMES.update({"护栏（人车分开）": "Guard rail (people / trucks apart)"})
NOTES.update({   # 11-12 晚：货架南头空出来做动线通道
    '货架南头空出来的动线通道（11-12）：西头接出货装卸区，往东接南主通道一直到东墙；北半边是仓储机器人的两条车道，南半边靠 AMR 间北墙是机器人待命、充电位；6 条货架巷道南头都通到这里':
        'Circulation aisle cleared at the south end of the racks (12 Nov): it meets the loading / staging area at the west end and continues east as the south main aisle to the east wall. '
        'The north half carries the two robot lanes; the south half, against the AMR room wall, holds the robot standby and charging positions. All six rack aisles open onto it at the south end.',
})
NOTES.update({   # 11-12：AMR 直进直出、3 台
    'AMR 只在南墙这一间里（lx 9.2–18，西边是楼梯、东边是电房）：从直连廊进门（lx 16.0–17.75）直走到输送线前放满箱、取空箱，原地掉头直接出去，不绕圈；3 台 AMR 各一个充电位，靠南墙、车头朝墙，西头另有 2 个车位预留。连廊是单车道，进出一次只走一个方向；人和地牛不从这里去 26栋。入库输送线贴电房北墙（lx 16.2–24.4，上层进满箱、下层回空箱）':
        'The AMRs stay in this one room on the south wall (lx 9.2–18, stairs to the west, electrical room to the east): they come in through the straight bridge door (lx 16.0–17.75), '
        'drive straight to the conveyor to drop a full tote and take an empty one, turn on the spot and leave — no loop. Each of the 3 AMRs has its own charging bay against the south wall, nose to the wall; '
        'two more bays at the west end are kept in reserve. The bridge is a single lane, one direction at a time; people and pallet jacks do not use it to reach Bldg 26. '
        'The inbound conveyor runs along the north wall of the electrical room (lx 16.2–24.4, full totes on the upper level, empties returning on the lower).',
})
NOTES.update({   # 11-17：连廊门洞按实测图西移、输送线接长、预留车位 1 个
    "AMR 只在南墙这一间里（lx 9.2–18，西边是楼梯、东边是电房）：从直连廊进门（lx 14.16–15.91，南墙现成窗洞拆到地面，11-17 按实测图定）直走到输送线前放满箱、取空箱，原地掉头直接出去，不绕圈；3 台 AMR 各一个充电位，在门洞西边靠南墙、车头朝墙，最西头另有 1 个车位预留。连廊是单车道，进出一次只走一个方向；人和地牛不从这里去 26栋。入库输送线贴电房北墙（lx 14.36–24.4，11-17 西头跟着门洞往西接长 1.84 m，上层进满箱、下层回空箱）":
        "The AMRs stay in this one room on the south wall (lx 9.2–18, stairs to the west, electrical room to the east): they come in through the straight bridge door "
        "(lx 14.16–15.91, the existing south-wall window opened down to the floor, fixed on 17 Nov from the contractor's survey), "
        "drive straight to the conveyor to drop a full tote and take an empty one, turn on the spot and leave — no loop. Each of the 3 AMRs has its own charging bay "
        "west of the door against the south wall, nose to the wall; one more bay at the far west end is kept in reserve. "
        "The bridge is a single lane, one direction at a time; people and pallet jacks do not use it to reach Bldg 26. "
        "The inbound conveyor runs along the north wall of the electrical room (lx 14.36–24.4, extended 1.84 m west on 17 Nov to follow the door; "
        "full totes on the upper level, empties returning on the lower).",
})
NOTES.update({   # 11-17 连廊加宽成进出两条车道
    "AMR 只在南墙这一间里（lx 9.2–18，西边是楼梯、东边是电房）：从直连廊西边那条车道进门（门洞 lx 14.16–17.12：南墙现成窗洞拆到地面、往东开到离柱 0.2 m，11-17 按实测图定）直走到输送线前放满箱、取空箱，原地掉头从东边那条车道出去，不绕圈；3 台 AMR 各一个充电位，在门洞西边靠南墙、车头朝墙，最西头另有 1 个车位预留。连廊进、出各一条车道，各走各的（11-17）：回来的车沿西边车道开到南墙门里排队、先到先进，只有 AMR 间里放箱、取空箱、掉头一次一台；人和地牛不从这里去 26栋。入库输送线贴电房北墙（lx 14.36–24.4，11-17 西头跟着门洞往西接长 1.84 m，上层进满箱、下层回空箱）":
        "The AMRs stay in this one room on the south wall (lx 9.2–18, stairs to the west, electrical room to the east): they come in on the west lane of the straight bridge "
        "(opening lx 14.16–17.12: the existing south-wall window opened down to the floor and east to 0.2 m from the column, fixed on 17 Nov from the contractor's survey), "
        "drive straight to the conveyor to drop a full tote and take an empty one, turn on the spot and leave on the east lane — no loop. Each of the 3 AMRs has its own charging bay "
        "west of the door against the south wall, nose to the wall; one more bay at the far west end is kept in reserve. "
        "The bridge has one lane each way and the two run independently (17 Nov): returning AMRs drive up the west lane and queue just inside the south-wall door, first come first served; only the drop-off, pick-up and turn inside the AMR room is one AMR at a time; people and pallet jacks do not use it to reach Bldg 26. "
        "The inbound conveyor runs along the north wall of the electrical room (lx 14.36–24.4, extended 1.84 m west on 17 Nov to follow the door; "
        "full totes on the upper level, empties returning on the lower).",
    "直的，宽约 3.4 m，进、出各一条车道：满箱去 28栋、空箱回 26栋": "Straight, about 3.4 m wide, one lane each way: full totes to Bldg 28, empties back to Bldg 26",
    "直的，宽约 4.65 m，进、出各一条 AMR 车道（满箱去 28栋、空箱回 26栋），西边另有一条地牛 / 人行道（26栋 楼上的成品托走这里）": "Straight, about 4.65 m wide: one AMR lane each way (full totes to Bldg 28, empties back to Bldg 26) plus a pallet-truck / walking lane on the west side (finished-goods pallets from Bldg 26 upstairs use it)",
})
_PAT.append((re.compile(r"^预留车位 ×(\d+)$"), r"Reserved bays ×\1"))
_MISSING = []


NAMES.update({"包材仓": "Packaging store"})   # 28栋1F 11-10 重排（包材 200 ㎡、ACR 7 排、南主通道只留东半段、检验区 50 ㎡）
_PAT.append((re.compile(r"^([\d,]+) 箱位 · 收货、检验、备料 · 成品仓$"), r"\1 tote slots · receiving, inspection, kitting · finished goods"))
# 11-10 无人 / 少人版（layout.ts UNMANNED）
_PAT.append((re.compile(r"^([\d,]+) 箱位 · 收货、检验、备料 · 成品和包材按箱进货架$"), r"\1 slots · receiving, inspection, kitting · finished goods and packaging stored by the case"))
_PAT.append((re.compile(r"^(\d+) 排 × 8 层，共 ([\d,]+) 箱位，6 台仓储机器人 \+ 1 台海康 F4U-1000 叉车机器人$"), r"\1 rows × 8 levels, \2 slots, 6 storage robots + 1 Hikrobot F4U-1000 forklift robot"))
_PAT.append((re.compile(r"^9 排 × 8 层，共 ([\d,]+) 箱位（南区 \+ 西区 \+ 北区），6 台仓储机器人 \+ 1 台 K1200$"), r"9 rows × 8 levels, \1 slots (south + west + north blocks), 6 storage robots + 1 K1200 lifting AGV"))
_PAT.append((re.compile(r"^7 排（两头单面）× (\d+) 列 × 8 层，共 ([\d,]+) 箱位，6 台仓储机器人$"),
             r"7 rack rows (single-sided at both ends) × \1 bays × 8 levels, \2 tote slots in total, 6 storage robots"))
NOTES.update({
    "AMR 排队充电靠南墙（充电桩装南墙），北边一排入库输送线和空箱回流架；11-10 重排：输送线、空箱架挪到东头（南主通道只留东边三条巷道那一段），西边的机器人货架一直排到这条线；机器人区，人员不进":
        "AMR queue and charging along the south wall (chargers wall-mounted), with the inbound conveyor and empty-tote stand in a row to the north. 11-10 re-plan: the conveyor and stand moved to the east end (the south main aisle is kept only for the three east rack aisles), and the west robot racks run all the way down to this line. Robot zone, no personnel.",
    "出货通道 → 南墙门 → 连廊去 26栋（地牛、堆高车）；成品仓东巷道、西巷道的南口都接在这条线上；东边是机器人货架 R2 的背面（11-10 重排）":
        "Shipping aisle → south-wall door → link to Bldg 26 (pallet trucks, stackers); the south ends of both finished-goods aisles join this route; the back of robot rack R2 is on the east side (11-10 re-plan).",
    "横梁式托盘货架 3 层，南北向排（11-09），西墙一排单面 + 中间一排双面 + 东边一排单面共 174 托位，巷道 2.0 m（11-10，堆高车按 2.0 m 直角堆垛通道选型）；11-10 重排：面积按需求表给到 200 ㎡，东巷道直通南侧通道，北头 2.1 m 横通道接物流通道；成品从货梯下来经物流通道进来，出货往南到西南出货门":
        "3-level selective pallet racking, rows running north–south (11-09): one single row on the west wall, one double row in the middle and one single row on the east, 174 pallet positions in total; aisles 2.0 m (11-10; choose stackers for a 2.0 m right-angle stacking aisle). 11-10 re-plan: area brought up to the 200 m² in the requirement sheet, the east aisle runs straight to the south aisle, and a 2.1 m cross aisle at the north end joins the logistics aisle. Finished goods come down the freight lift and in via the logistics aisle; shipping goes south to the SW shipping door.",
    "货梯、备料区 → 成品仓北头横通道（地牛、电动堆高车）；检验区东门（合格出）→ 工作站上架、包材仓；宽 2.5 m（柱子处 2.25 m）；11-10 重排后在检验区东墙外":
        "Freight lift / kitting area → cross aisle at the north end of the finished-goods store (pallet trucks, electric stackers); inspection east door (accepted goods out) → put-away at the workstations and the packaging store. 2.5 m wide (2.25 m at the columns). After the 11-10 re-plan it runs outside the east wall of the inspection area.",
    "来料检测 / IQC，隔断围起来（11-10），11-10 重排按需求表放回 50 ㎡（用电需求表：4 台电脑 + 10 台来料检设备）：北门对收货区（待检进）、东门对物流通道（合格出，去工作站上架、包材仓），两个门都 3.0 m 宽，地牛拉整托进出；南面不开门，检验区不当过道":
        "Incoming inspection / IQC, enclosed by partitions (11-10). The 11-10 re-plan restores the 50 m² in the requirement sheet (power-demand sheet: 4 PCs + 10 incoming-inspection instruments). North door to receiving (goods awaiting inspection in), east door to the logistics aisle (accepted goods out, to workstation put-away and the packaging store); both doors 3.0 m wide for full pallets on pallet trucks. No door on the south side, so the inspection area is not a through-route.",
    "兼仓库办公（11-07）：11-10 重排压缩——三个工作站并排（间距 2.0 m）在货架北头，机器人从北主通道往北停靠，操作员面朝南；3 张办公桌排在工作站东边；背后是包材仓第一条巷道":
        "Doubles as the warehouse office (11-07). Compressed in the 11-10 re-plan: three workstations side by side (2.0 m pitch) at the north end of the racks; robots dock northward from the north main aisle and operators face south; three office desks in a row east of the workstations; the first aisle of the packaging store is behind.",
    "发料口：正对货梯门，垂直输送机进箱口在西边 2 m；配好的料从这里上 28栋楼上，去 26栋 的走物流通道、成品仓巷道、南侧通道；洗手间门也开在这一区":
        "Issue point: directly in front of the freight-lift door, with the vertical-conveyor infeed 2 m to the west. Kitted material goes up to the Bldg 28 upper floors from here; material for Bldg 26 goes via the logistics aisle, the finished-goods aisles and the south aisle. The washroom door also opens onto this area.",
    "包材出库占 15%，第二多；轻、体积大，进不了料箱，用重型层板一料一位（11-10：需要 200 ㎡）。横向 5 排 41 格约 490 个货位，A 类包材 468 个料号都有位；西头 2 格放布料；B / C 类要一位多料或加高到 5 层，待仓库定":
        "Packaging is 15% of issues, the second largest; light and bulky, it does not fit in totes, so it goes on heavy-duty shelving, one SKU per location (11-10: 200 m² needed). Five east–west rows, 41 bays, about 490 locations; all 468 class-A packaging SKUs get a location; the two westmost bays hold fabric. Class B / C needs shared locations or a fifth shelf level — warehouse to decide.",
    "新建（11-10）：货梯东边、楼上洗手间正下方（lx 13.8–18.0，排水立管直通），门朝南对备料区":
        "New (11-10): east of the freight lift, directly below the washrooms upstairs (lx 13.8–18.0, drain stacks run straight down); door on the south side onto the kitting area.",
    "东北角（11-09 方案 C）：北、东是外墙，南、西两面防火隔墙，防火门开南墙对包材仓北巷道；防爆空调；11-10 重排西墙挪到 lx 18 柱列，面积够需求 30 ㎡；锂电池在尽端角落，要消防设计确认":
        "NE corner (11-09 option C): external walls on the north and east, fire-rated partitions on the south and west, fire door in the south wall onto the north aisle of the packaging store; explosion-proof air conditioning. 11-10 re-plan: west wall moved to the lx 18 column line so the area meets the required 30 m². Lithium batteries in a dead-end corner — to be confirmed by the fire-protection designer.",
})


NOTES.update({   # 28栋1F 无人版 11-10 16:50：检验区贴西墙；17:40「只留北门」
    "来料检测 / IQC，隔断围起来，贴西墙（11-10 截图）；只留北门（3.0 m 宽）对收货区，待检进、合格出都走这扇门（11-10 两次确认）；合格品由地牛送到上架工作站；工作站靠检验区东墙（11-11），南北之间只能从操作员身后 0.6 m 过人":
        "Incoming inspection / IQC, enclosed by partitions, against the west wall (screenshot 11-10). One door only, on the north side (3.0 m wide) facing receiving: goods awaiting inspection go in and accepted goods come out through it (confirmed twice on 11-10). Accepted goods go to the put-away workstation by pallet jack. The workstations stand against the east wall of this room (11-11), so between the north and the south people can only pass in the 0.6 m behind the operators; previously: people and trolleys use the 1.2 m strip behind the workstation operators.",
})


NAMES.update({   # 28栋1F 11-10：货架按物料类别分区
    "成品货架区": "Finished-goods racks", "成品货架区（西）": "Finished-goods racks (west)", "成品货架区（北）": "Finished-goods racks (north)", "包材货架区": "Packaging racks", "包材货架区（北）": "Packaging racks (north)", "包材货架区（南）": "Packaging racks (south)", "电子货架区": "Electronics racks", "电子仓货架区": "Electronics store racks", "线材货架区": "Cable racks",
    "硅胶货架区": "Silicone-parts racks", "五金 / 半成品货架区": "Hardware / WIP racks", "塑胶货架区": "Plastic-parts racks",
})
_PAT.append((re.compile(r"^([\d,]+) 箱位；估要约 ([\d,]+) 箱（按料号数估，呆滞不搬）$"), r"\1 slots; about \2 totes needed (estimated from the item count, dead stock not moved)"))
_PAT.append((re.compile(r"^([\d,]+) 箱位；估要约 ([\d,]+) 箱（假设 174 托 × 每托 16 箱，没有实际数据）$"), r"\1 slots; about \2 cases needed (assuming 174 pallets × 16 cases each, no real data yet)"))
_PAT.append((re.compile(r"^([\d,]+) 箱位（成品共 ([\d,]+) 箱位）；估要约 ([\d,]+) 箱（假设 174 托 × 每托 16 箱，没有实际数据）$"),
             r"\1 slots (finished goods \2 slots in total); about \3 cases needed (assuming 174 pallets × 16 cases each, no real data yet)"))
_PAT.append((re.compile(r"^([\d,]+) 箱位；估要约 ([\d,]+) 箱（每料号 1 箱起，大件另放整托区）$"), r"\1 slots; about \2 cases needed (at least one case per item; bulky items go to the pallet area)"))
_PAT.append((re.compile(r"^([\d,]+) 箱位（包材共 ([\d,]+) 箱位）；估要约 ([\d,]+) 箱（每料号 1 箱起，大件另放整托区）$"),   # 11-17 包材分北、南两片
             r"\1 slots (packaging \2 slots in total); about \3 cases needed (at least one case per item; bulky items go to the pallet area)"))
_PAT.append((re.compile(r"^([\d,]+) 箱位 · 货架按成品、包材、电子等类别分区 · 收货、检验、备料$"), r"\1 slots · racks zoned by category (finished goods, packaging, electronics …) · receiving, inspection, kitting"))


# ---- 11-17：楼上各层按装修公司实测布置图还原（floors_upper.CAD_META / CAD_QA / CAD_TITLES）
NAMES.update({
    "排废房（北）": "Exhaust room (north)", "排废房（南）": "Exhaust room (south)", "冲磁房": "Magnetising room",
    "车间（中）": "Workshop (middle)", "车间（西）": "Workshop (west)", "车间": "Workshop", "预留自动化产线": "Automation line reserve",
    "物料暂放（裁切）": "Material staging (cutting)", "车缝车间": "Sewing workshop", "裁切/绣花车间": "Cutting / embroidery workshop",
    "治具房前过道": "Passage outside the fixture room", "包装车间2": "Packaging workshop 2", "包装车间": "Packaging workshop",
    "塑料包胶类组装车间": "Plastic & overmold assembly workshop", "塑料包胶类组装车间（西）": "Plastic & overmold assembly (west)",
    "塑料包胶类组装车间（中）": "Plastic & overmold assembly (middle)", "主通道（南）": "Main aisle (south)", "更衣区": "Gowning area",
    "刷胶房": "Glue room", "工具间": "Tool closet", "前厅": "Front lobby", "接待室": "Reception room", "办公区": "Open office", "小会议室": "Small meeting room", "吧台": "Bar", "接待区/吧台": "Reception / bar", "三人沙发": "Three-seat sofa", "单人沙发": "Armchair", "茶几": "Coffee table", "吧凳": "Bar stool", "吧台后柜": "Bar back counter",
    "生产/计划会议室": "Production / planning meeting room", "培训室/活动室": "Training / activity room",
    "大货/人资资料室": "Purchasing / HR records room", "文控/法规/样品室": "Document control / regulatory / sample room",
    "治具区（西）": "Fixture area (west)", "治具区（东）": "Fixture area (east)", "封闭小间": "Enclosed closet", "机房": "Server room",
    "不合格品区（裁切）": "Nonconforming area (cutting)", "不合格品区（包装）": "Nonconforming area (packaging)",
    "成品待检 / FQC 检验区": "Finished goods awaiting FQC", "卫生间": "Toilets", "女卫": "Women's toilet", "男卫": "Men's toilet",
    "卫生间前室": "Toilet lobby", "包装台1": "Packing bench 1", "包装台2": "Packing bench 2", "治具房": "Fixture room",
    "26栋 2F · 车间、车缝车间、裁切 / 绣花车间（治疗垫 / 控制盒）": "Bldg 26 2F · workshops, sewing, cutting / embroidery (therapy pads / control boxes)",
    "26栋 3F · 塑料包胶类组装车间（无尘）+ 包装车间、老化房": "Bldg 26 3F · plastic & overmold assembly (cleanroom) + packaging, burn-in room",
    "28栋 2F · 塑料包胶类组装车间（无尘）+ 包装车间、老化房": "Bldg 28 2F · plastic & overmold assembly (cleanroom) + packaging, burn-in room",
    "28栋 3F · 试产车间、实验室、物料样品室、办公区": "Bldg 28 3F · pilot production, laboratory, material samples, open office",
    "车间、车缝车间、裁切 / 绣花车间（治疗垫 / 控制盒）": "Workshops, sewing, cutting / embroidery (therapy pads / control boxes)",
    "塑料包胶类组装车间（无尘）+ 包装车间2、老化房": "Plastic & overmold assembly (cleanroom) + packaging 2, burn-in room",
    "塑料包胶类组装车间（无尘）+ 包装车间、老化房": "Plastic & overmold assembly (cleanroom) + packaging, burn-in room",
    "试产车间、实验室、物料样品室、办公区": "Pilot production, laboratory, material samples, open office",
})
NOTES.update({
    "PE 工装治具": "PE jigs and fixtures", "裁切、激光的排废 / 排烟": "Exhaust / fume extraction for cutting and laser work", "图上写「冲磁房」": "Labelled 'magnetising room' on the drawing",
    "中跨北半；预留自动化产线在里面（地面划线）": "North half of the middle bay; the automation reserve sits inside it (floor-marked)", "地面划线区": "Floor-marked zone",
    "西侧长条，和走廊之间是地面划线": "Long strip on the west side, floor-marked against the corridor",
    "和裁切 / 绣花车间之间南头一跨没有墙，两间相通": "No wall to cutting / embroidery in the southern bay; the two rooms connect",
    "南墙东头吊装口卷闸门（H 3.4 m）": "Hoisting roller door at the east end of the south wall (H 3.4 m)", "图上没写名字": "Not named on the drawing",
    "治具存放（3F 这一间）": "Fixture storage (this one on 3F)", "2 条包装台": "2 packing benches", "西墙两段内窗": "Two internal windows in the west wall",
    "西跨，4 条线": "West bay, 4 lines", "中跨，6 段线": "Middle bay, 6 line sections", "两个组装车间之间，两边地面划线": "Between the two assembly workshops, floor-marked on both sides",
    "经双人双吹风淋室进出：南门进更衣区、北门到主通道；更衣柜沿东墙、南墙": "In and out through the two-person air shower: south door to gowning, north door to the main aisle; lockers along the east and south walls",
    "图上标「塑料包胶类组装车间」；需求表 28栋2F 是面膜组装车间（660 ㎡），按图名，用途待确认": "Labelled 'plastic & overmold assembly' on the drawing; the survey had facial-mask assembly (660 m²) here; drawing name used, purpose to be confirmed",
    "南北向，地面划线": "North-south, floor-marked", "东西向，地面划线": "East-west, floor-marked", "经双人双吹风淋室进车间；更衣柜靠墙": "Into the workshop through the two-person air shower; lockers on the walls",
    "治具存放": "Fixture storage", "北头对电梯厅是挡风帘": "Air curtain toward the lift lobby at the north end", "敞开办公，图上排了办公桌椅": "Open office, desks and chairs as drawn",
    "11-27 原生产/计划会议室南半间，6 人会议桌；门对走廊": "South half of the former production / planning meeting room (27 Nov), 6-seat table; door to the corridor",
    "11-27 原生产/计划会议室北半间，6 人会议桌；门开在东墙，对办公区": "North half of the former production / planning meeting room (27 Nov), 6-seat table; door in the east wall to the open office",
    "敞开办公，图上排了办公桌椅；11-27 不设前台，前厅并进来（拆前厅隔墙），那块加 8 个预留工位，西南楼梯推拉门进来留 2.1 m 通道": "Open office, desks and chairs as drawn; since 27 Nov no front desk: the front lobby joins it (lobby partition removed) with 8 reserve workstations and a 2.1 m path from the SW stair sliding doors",
    "原接待室改吧台（11-27）：吧台台面 + 吧凳，南墙一排操作柜；门对走廊。上下水、电位待确认": "Former reception room, now a bar (27 Nov): counter and bar stools, a run of service cabinets on the south wall; door to the corridor. Water supply / drain and sockets to be confirmed",
    "11-27 原接待室改开放接待区，兼吧台：拆掉对走廊的玻璃隔断和门，对走廊、西南楼梯出来那块敞开（不划线）。西墙 ly 4.13–7.60 是原有卷闸门（吊装口，3.47 m，原始平面图有、布置图没画），前面不放固定家具。吧台靠北墙一字排，台面朝南、对着从西南楼梯过来的访客，有人在吧台后接待、做饮品，台后 1.0 m 操作通道、靠北墙一排操作柜（水吧）；吧台前 4 张吧凳；西边吊装口前放活动沙发组（3 人沙发 + 茶几 + 2 张单人沙发）给访客等候，吊装时挪开。不设独立前台。上下水、电位待确认": "Former reception room, now an open reception area that doubles as a bar (27 Nov): the glass partition and door to the corridor are removed, so it is open to the corridor and to the landing from the SW stair (no floor marking). The west wall at ly 4.13–7.60 has an existing roller door (hoisting opening, 3.47 m; on the existing-condition plan, not on the layout plan), so no fixed furniture stands in front of it. The bar counter runs along the north wall facing south towards visitors coming from the SW stair; staff behind it receive guests and make drinks, with a 1.0 m service aisle and a run of service cabinets (drinks station) on the north wall; 4 bar stools in front of the counter. A movable sofa group (three-seat sofa, coffee table, 2 armchairs) in front of the hoisting opening serves as the waiting area and is moved aside for hoisting. No separate front desk. Water supply / drain and sockets to be confirmed",
    "前台；南楼梯那边是四扇推拉门": "Reception desk; four-leaf sliding door toward the south stair", "不做隔断": "No partition", "图上没写名字，用途待确认": "Not named on the drawing; use to be confirmed",
    "车间的不合格品；东北角，让开预留自动化产线": "Workshop nonconforming goods; NE corner, clear of the automation reserve",
    "裁切、绣花的不合格品；车间北头靠东墙": "Cutting / embroidery nonconforming goods; north end, against the east wall",
    "组装的不合格品；中跨南头": "Assembly nonconforming goods; south end of the middle bay",
    "包装台北头出口前：打好的成品先放这里等 FQC 抽检，合格后坐货梯下 1F 成品仓": "In front of the packing benches' north exit: packed goods wait here for FQC sampling, then go down in the freight lift to the 1F finished-goods store",
    "FQC 判退、包装损坏；北边靠东墙": "FQC rejects and damaged packs; north side, against the east wall",
    "组装的不合格品；车间东南角、更衣区东边": "Assembly nonconforming goods; SE corner of the workshop, east of gowning",
    "试产的不合格品；车间东南角": "Pilot production nonconforming goods; SE corner of the workshop",
    # 11-17 东北角两间治具区改作验货房
    "不砌墙：对走廊、电梯厅敞开，地面划线（装修图上这两面是单线隔断、东北角是挡风帘，不做）；"
    "南边和实验室、北头东段和验货房之间是那两间的墙。去验货房从电梯厅往东走试产车间北头":
        "Not walled: open to the corridor and lift lobby, floor-marked (the drawing's single-line partitions on these two sides and the NE air curtain are left out); "
        "the walls to the laboratory (south) and the inspection room (north-east) belong to those rooms. The way to the inspection room runs east from the lift lobby across the north end",
    "装修图上是两间治具区，改作验货房：客户验货、第三方出货检验（MBG 等客户要求，11-16 品质反馈）。"
    "紧挨货梯、电梯厅，抽检的成品箱从 1F 成品仓坐货梯上来，出电梯厅往东走试产车间北头（不砌墙）就到门口，门宽约 1.7 m，推车进得去；"
    "西间约 13 ㎡ 放待检样箱，东间约 19 ㎡ 放验货台，只能从西间进。墙、门照装修图不动，原来的治具另找地方":
        "Two fixture areas on the contractor's drawing, used as the inspection room: customer and third-party pre-shipment inspection "
        "(required by MBG and other customers, 16 Nov quality feedback). Next to the freight lift and lift lobby; sample cartons come up "
        "from the 1F finished-goods store by lift; from the lift lobby walk east across the (unwalled) north end of pilot production to the door "
        "(about 1.7 m wide, trolley access). West room "
        "about 13 m² for cartons awaiting inspection, east room about 19 m² for the inspection tables, reached only through the west room. "
        "Walls and doors as drawn; the fixtures go elsewhere",
    # 11-18 文控室南头隔出机房
    "服务器 / 网络机柜、UPS。从文控/法规/样品室南头隔出（新砌隔墙 ly 26.41），用文控原来的南门（双开约 1.5 m，对走廊）；"
    "空调、UPS、机柜数量和是否做防静电地板待 IT 确认":
        "Servers / network racks and UPS. Partitioned off the south end of the document control / regulatory / sample room (new partition at ly 26.41), "
        "using that room's former south door (double, about 1.5 m, to the corridor); air conditioning, UPS, rack count and raised anti-static floor to be confirmed by IT",
})
_PAT.append((re.compile(r"^图上 ([\d.]+) ㎡（按墙内净），这里按墙中心线算(?:；(.*))?$"),
             lambda m: "%s m² on the drawing (net inside the walls); measured here to wall centrelines" % m.group(1)
             + ("; " + (en(m.group(2)) or m.group(2)) if m.group(2) else "")))
_PAT.append((re.compile(r"^(.*)。装修图上没有：按 11-16 品质反馈保留，地面红线划区、挂标识，不砌墙，位置待品质确认$"),
             lambda m: (en(m.group(1)) or m.group(1)) + ". Not on the contractor's drawing: kept from the 16 Nov quality feedback, floor-marked and signed, no walls; position to be confirmed by Quality"))


NAMES.update({"电子仓防静电房": "Electronics ESD room"})   # 11-17
NOTES.update({   # 11-17 电子仓单独做防静电房；同日挪到东北角电池仓南边（机器人货架北段最东一条巷道）
    "电子料单独一间防静电房：东北角、电池仓南边，机器人货架北段最东一条巷道（两边货架的电子仓那一面，496 箱位）整条围起来，约 51 ㎡；北头封墙，最北一列机器人够不着、撤掉。"
    "西边隔断装在背靠背货架的中缝、封到梁底 / 楼板，东边是外墙（窗封掉），北墙隔着电池仓通道对着电池仓，不开门；和电池仓不合成一间（电池仓是单独的防火分隔间）。"
    "南头巷道口一樘快速卷帘门（净宽 1.70 m，高度按仓储机器人定制高度 3.6 m 留余量），和机器人调度联动：机器人到门前才开、过完就关，照常自动存取。"
    "房里做防静电地坪、货架和隔断接地，只这一间控温湿度（20–28 ℃、40–70 %），空调外机挂东墙；人进去检修要穿防静电鞋、戴腕带。喷淋、门的高度和机器人联动要消防设计、海柔确认":
        "A separate ESD room for electronic parts in the NE corner, south of the battery store: the easternmost aisle of the north section of the robotic racking "
        "(the electronics faces of both racks, 496 slots) is enclosed end to end, about 51 m²; the north end is walled, so the northernmost column the robot cannot reach is removed. "
        "The west partition sits in the spine of the back-to-back rack and runs up to the beams / slab, the east side is the exterior wall (windows sealed), and the north wall faces "
        "the battery store across its aisle, with no door; it is not merged with the battery store (that is a separate fire compartment). One high-speed roller door at the south aisle mouth "
        "(1.70 m clear, height sized for the 3.6 m custom robot), interlocked with robot dispatch: it opens as a robot arrives and closes behind it, so storage and retrieval stay automatic. "
        "ESD floor, grounded racks and partitions, climate control for this room only (20–28 °C, 40–70 % RH), condensing unit on the east wall; staff entering for maintenance wear ESD shoes "
        "and wrist straps. Sprinklers, door height and the robot interlock to be confirmed by the fire designer and Hai Robotics",
})
NAMES.update({"齐套区": "Kitting area", "齐套料箱架": "Kit tote rack", "齐套箱对接口": "Kit-tote dock"})   # 11-17 齐套区（原备料 / 发料区）
_PAT.append((re.compile(r"^推车 ×(\d+)$"), r"Trolleys ×\1"))
_PAT.append((re.compile(r"^齐套料箱架 ×(\d+)$"), r"Kit tote racks ×\1"))
_PAT.append((re.compile(r"^整托 ×(\d+)$"), r"Pallets ×\1"))
_PAT.append((re.compile(r"^去 26栋 ×(\d+)$"), r"To Bldg 26 ×\1"))
NOTES.update({
    "原备料 / 发料区改作齐套区：工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。"
    "去 28栋楼上：料箱放货梯门西边的两个齐套料箱架（上层 2F、下层 3F），再推进垂直输送机；推车 2 个位（货梯门东边）、整托 2 个位（货梯门前南边）走货梯。"
    "去 26栋：整托 / 推车 4 个位在工作站北头，从西北卷帘门出（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。"
    "楼上空箱（11-17 建议）：28栋2F / 3F 用完的空箱放回本层垂直输送机的口（双向），下到 1F 进箱口，放到去 26栋 那几个位中间的空箱缓存架（约 16 箱）；2 号站配齐套料箱先用这里的空箱，"
    "架子满了多下来的放 3 号站，来料 / 包材上架先用，用不完的由仓储机器人带到南头空箱回流架、AMR 带回 26栋 注塑机。"
    "货梯门前和往西北卷帘门的疏散路线留空；东头靠洗手间、化学品间那一条是通道。11-17 按金蝶一年生产领料核过（提前半个班配好）：去 28栋2F 每天约 19 个料箱齐套单、6 个大件齐套单，去 26栋 约 24 个料箱齐套单、10 个大件齐套单（P90 37、18），位数够用；28栋3F 试产的量在金蝶里分不出来":
        "The former kitting / issue area becomes the kitting area: when a work order is released the system first checks that all its material is available, and only then releases picking; "
        "workstation 2 assembles each work order as one kit, tagged with an e-label / RFID bound to the order number, staged by destination and issued as a whole when the line calls. "
        "Bldg 28 upper floors: kit totes go on the two kit tote racks west of the freight lift door (top level 2F, bottom 3F), then into the vertical conveyor; 2 trolley positions (east of the lift door) "
        "and 2 pallet positions (south of the area in front of the lift door) go up by freight lift. "
        "Bldg 26: 4 pallet / trolley positions at the north end of the workstations, out through the NW roller door (outside receiving hours), outdoors to the Bldg 26 NW roller door and up by its freight lift; "
        "kit totes are taken by a storage robot to the empty-tote stand at the south end and ride an AMR on its return trip to a dock on the east face of the Bldg 26 vertical conveyor. "
        "Empties from upstairs (proposed 17 Nov): totes emptied on Bldg 28 2F / 3F go back into the vertical conveyor at the same port on their floor (it works both ways) and come down to the 1F port, "
        "then onto the empty-tote buffer rack between the Bldg 26 positions (about 16 totes); workstation 2 uses these empties first for kit totes, "
        "and when the rack is full the extra empties go to workstation 3 for incoming / packaging put-away first, and whatever is left is taken by a storage robot to the empty-tote stand at the south end "
        "and back to the Bldg 26 molding machines by AMR. "
        "The area in front of the freight lift and the escape route to the NW roller door stay clear; the strip by the toilet and chemicals room at the east end is a passage. "
        "Checked on 17 Nov against a year of Kingdee production picks (kits made half a shift ahead): for Bldg 28 2F about 19 tote kits and 6 bulky kits a day, for Bldg 26 about 24 tote kits and 10 bulky kits a day (P90 37 and 18), so the positions are enough; Bldg 28 3F pilot-run usage cannot be separated in Kingdee",
})
NAMES.update({"码垛区": "Palletizing area", "码垛 / 缠膜区": "Palletizing / wrapping area", "码垛位": "Palletizing position", "缠膜机": "Stretch wrapper",
              "缠膜机（移动式）": "Stretch wrapper (self-propelled)"})   # 11-17 包装车间线尾码垛、1F 出货缠膜
NOTES.update({
    "包装线北头出来先过 FQC，合格的成品分两种：整批、要进 1F 托盘货架的在这里码托（码垛位 2 个，人工码，配升降台），地牛经西墙北头的门、电梯厅坐货梯下 1F，"
    "叉车机器人上托盘货架；零散的小件成品装推车或笼车下楼进机器人货架，不码托（免得 1F 再拆）。量小先人工码，每天多少箱、几种箱型出来以后再定要不要协作码垛机器人":
        "Cartons leaving the north end of the packing lines pass FQC first; accepted finished goods then go one of two ways: whole lots bound for the 1F pallet racking are palletized here "
        "(2 positions, manual with lift tables) and taken by pallet truck through the door at the north end of the west wall and the lift lobby down by freight lift, where the forklift robot puts them away; "
        "loose small cartons go down on trolleys or roll cages into the robotic racking without palletizing (so 1F does not have to break them down again). Volumes are small, so palletizing is manual for now; "
        "whether a collaborative palletizing robot is worth it will be decided once daily carton counts and carton types are known",
    "包装线北头出来先过 FQC，合格的成品在这里码托（码垛位 2 个，人工码，配升降台）、缠膜：成品要坐货梯下 1F，出西北卷帘门走室外约 65 m 到 28栋 西南门，"
    "必须缠膜，下雨加防雨罩；地牛经西墙北头的门、电梯厅进货梯。量小先人工码，每天多少箱、几种箱型出来以后再定要不要协作码垛机器人":
        "Cartons leaving the north end of the packing lines pass FQC first; accepted finished goods are palletized here (2 positions, manual with lift tables) and stretch-wrapped: they go down by freight lift "
        "and out of the NW roller door, about 65 m outdoors to the Bldg 28 SW door, so they must be wrapped, with a rain cover when it rains; a pallet truck takes them through the door at the north end of the west wall "
        "and the lift lobby into the freight lift. Volumes are small, so palletizing is manual for now; whether a collaborative palletizing robot is worth it will be decided once daily carton counts and carton types are known",
})
NAMES.update({"封箱机": "Carton sealer"})   # 11-17 包装车间做封箱、码托、缠膜
NOTES.update({
    '封箱机接在包装台北头，封好的箱子过 FQC，合格的在这里码托、缠膜（码垛位 2 个，人工码，配升降台；转盘式缠膜机 1 台）。整批、要进 1F 托盘货架的码托缠膜后，地牛经西墙北头的门、电梯厅坐货梯下 1F，叉车机器人上托盘货架；零散的小件成品也码成托下楼进成品仓（11-18：成品只进成品仓的托盘货架，不进机器人货架）。量小先人工码，每天多少箱、几种箱型出来以后再定要不要协作码垛机器人':
        'A carton sealer sits at the north end of each packing bench; sealed cartons pass FQC, and accepted ones are palletized and wrapped here (2 palletizing positions, manual with lift tables; 1 turntable stretch wrapper). Whole lots bound for the 1F pallet racking are palletized and wrapped, then taken by pallet truck through the door at the north end of the west wall and the lift lobby down by freight lift, where the forklift robot puts them away; loose small cartons are also palletized and go down to the finished-goods room (11-18: finished goods are kept only on the pallet racks there, not in the robotic racking). Volumes are small, so palletizing is manual for now; whether a collaborative palletizing robot is worth it will be decided once daily carton counts and carton types are known',
    '封箱机接在包装台北头，封好的箱子过 FQC，合格的在这里码托、缠膜（码垛位 2 个，人工码，配升降台；转盘式缠膜机 1 台）。成品要坐货梯下 1F，出西北卷帘门走室外约 65 m 到 28栋 西南门，必须缠膜，下雨加防雨罩；地牛经西墙北头的门、电梯厅进货梯。量小先人工码，每天多少箱、几种箱型出来以后再定要不要协作码垛机器人':
        'A carton sealer sits at the north end of each packing bench; sealed cartons pass FQC, and accepted ones are palletized and wrapped here (2 palletizing positions, manual with lift tables; 1 turntable stretch wrapper). Finished goods go down by freight lift and out of the NW roller door, about 65 m outdoors to the Bldg 28 SW door, so they must be wrapped, with a rain cover when it rains; a pallet truck takes them through the door at the north end of the west wall and the lift lobby into the freight lift. Volumes are small, so palletizing is manual for now; whether a collaborative palletizing robot is worth it will be decided once daily carton counts and carton types are known',
})
# 11-17 厂区三维页：电子仓货架区并进防静电房以后，说明是「箱位那句。防静电房那句」两段拼起来的
_PAT.append((re.compile(r"^(.+?)。(电子料单独一间防静电房：.+)$"), lambda m: (en(m.group(1)) or m.group(1)) + ". " + (en(m.group(2)) or m.group(2))))
NOTES.update({   # 11-17 品质反馈：28栋1F 补退货区、不合格品区
    '客户退货、召回品单独存放（医疗器械规范第二十九条按退货分区）；出货装卸区中间、中排托盘货架南头前面，约 6 ㎡、2–4 托；地面红线划区、挂标识，不隔断（同 11-09 的做法）。退货从西南门卸车直接放进来，叉车机器人从西、东两条巷道的南口都叉得到，不占 6 个备货位；评审后退供应商的也从西南门出':
        'Customer returns and recalled product kept apart (returns segregation under Art. 29 of the medical device GMP); in the middle of the loading / staging area, in front of the south end of the middle pallet-rack row, '
        'about 6 m², 2–4 pallets; marked out with red floor lines and signs, no partition (as decided on 9 Nov). Returns are unloaded at the SW door straight into it, and the forklift robot can reach it from the south ends of both the west and east aisles, '
        'so none of the 6 staging positions is lost; items sent back to the supplier after review also leave by the SW door.',
    '来料检验判退、生产退回的不合格品和待报废品（医疗器械规范第二十九、八十八条）；收货区北边，西北卷帘门北侧贴楼梯间南墙，约 6 ㎡、3 托一排，离检验区北门约 4.5 m；地面红线划区、挂标识，不隔断（同 11-09 的做法）。检验区北门正前方是合格品送去工作站的地牛通道、东边是楼梯门和垂直输送机，都不能占；退供应商的从卷帘门装车':
        'Material rejected at incoming inspection, nonconforming product returned from production and items awaiting scrapping (Arts. 29 and 88 of the medical device GMP); '
        'the north strip of the receiving area, north of the NW roller door against the stair core’s south wall, about 6 m², 3 pallets in a row, about 4.5 m from the inspection room’s north door; '
        'marked out with red floor lines and signs, no partition (as decided on 9 Nov). The space right in front of the inspection door is the pallet-jack route taking accepted goods to the workstations, '
        'and to the east are the stair door and the vertical conveyor, so neither can be used; rejects going back to the supplier are loaded through the roller door.',
})


NOTES['原备料 / 发料区改作齐套区：工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。去 28栋楼上：料箱放货梯门西边的两个齐套料箱架（上层 2F、下层 3F），再推进垂直输送机；推车 2 个位（货梯门东边）、整托 2 个位（货梯门前南边）走货梯。去 26栋：整托 / 推车 4 个位在工作站北头，从西北卷帘门出（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。货梯门前和往西北卷帘门的疏散路线留空；东头靠洗手间、化学品间那一条是通道。11-17 按金蝶一年生产领料核过（提前半个班配好）：去 28栋2F 每天约 19 个料箱齐套单、6 个大件齐套单，去 26栋 约 24 个料箱齐套单、10 个大件齐套单（P90 37、18），位数够用；28栋3F 试产的量在金蝶里分不出来'] = (   # 11-17h 版的齐套区说明（11-17i 加了楼上空箱那句）：厂区三维页的 campus_data.json 重新生成以前还是这一句，留着免得自检报缺
    'The former kitting / issue area becomes the kitting area: when a work order is released the system first checks that all its material is available, and only then releases picking; workstation 2 assembles each work order as one kit, tagged with an e-label / RFID bound to the order number, staged by destination and issued as a whole when the line calls. Bldg 28 upper floors: kit totes go on the two kit tote racks west of the freight lift door (top level 2F, bottom 3F), then into the vertical conveyor; 2 trolley positions (east of the lift door) and 2 pallet positions (south of the area in front of the lift door) go up by freight lift. Bldg 26: 4 pallet / trolley positions at the north end of the workstations, out through the NW roller door (outside receiving hours), outdoors to the Bldg 26 NW roller door and up by its freight lift; kit totes are taken by a storage robot to the empty-tote stand at the south end and ride an AMR on its return trip to a dock on the east face of the Bldg 26 vertical conveyor. The area in front of the freight lift and the escape route to the NW roller door stay clear; the strip by the toilet and chemicals room at the east end is a passage. Checked on 17 Nov against a year of Kingdee production picks (kits made half a shift ahead): for Bldg 28 2F about 19 tote kits and 6 bulky kits a day, for Bldg 26 about 24 tote kits and 10 bulky kits a day (P90 37 and 18), so the positions are enough; Bldg 28 3F pilot-run usage cannot be separated in Kingdee')
NAMES.update({   # 11-17 楼上空箱回流、26栋 注塑原料（建议）
    "楼上空箱缓存": "Upstairs empties", "楼上空箱缓存架": "Upstairs empty-tote buffer rack",
    "原料 / 中央供料区": "Raw material & central feeding area",
    "供料管道（示意）": "Feed piping (indicative)",
})
NOTES.update({
    "11-17 提出、11-19 确认要留：南端楼梯和电房之间那一间（原盐雾室、品检室拆掉后空着，约 30 ㎡）放注塑原料和中央供料。西头色母 / 嵌件层板架，原料托盘 5 托靠南墙，"
    "东头挨着电房是集中干燥 4 套、真空泵 3 台和分配站；地面黄线划区、挂状态牌，不砌墙。货车停西侧装卸口卸货，地牛贴楼梯北墙往东进来；管道离地约 3.9 m 接到每台机的吸料机。"
    "用量没有数据，按每台约 5 kg/h、两班、开机率七成估一天约 1.6 t，放 3 天约 5 托；放不下就在南墙外加雨棚放原料":
        "Proposed on 17 Nov, confirmed on 19 Nov: the room between the stair and the electrical room at the south end (empty since the salt-spray and QC rooms were removed, about 30 m²) "
        "holds the molding resin and the central feeding system. A masterbatch / insert shelf at the west end, 5 resin pallets along the south wall, and next to the electrical room at the east end "
        "4 central dryers, 3 vacuum pumps and the distribution station; marked out with yellow floor lines and status signs, no walls. Trucks unload at the west loading door and a pallet jack brings the material in "
        "along the stair's north wall; pipes about 3.9 m above the floor run to the hopper loader on every machine. "
        "There is no usage data: at about 5 kg/h per machine, two shifts and 70 % uptime that is about 1.6 t a day, so 3 days is about 5 pallets; if that is not enough, add a canopy outside the south wall for the resin",
})


def en(s, default=None):
    """中文 → 英文；查不到返回 default（并记下来）。"""
    if s is None or s == "":
        return s
    if s in NAMES:
        return NAMES[s]
    if s in NOTES:
        return NOTES[s]
    for p, r in _PAT:
        if p.match(s):
            return p.sub(r, s)
    if s.endswith("（现有）") and s[:-4] in NAMES:
        return NAMES[s[:-4]] + " (existing)"
    if not re.search(r"[一-鿿]", s):
        return s
    if s not in _MISSING:
        _MISSING.append(s)
    return default


def missing():
    return list(_MISSING)


NOTES.update({   # 11-18 28栋1F 按实测外壳重排（离墙 0.5 m、离柱 0.3 m）后的房间说明
    "AMR 只在南墙这一间里（lx 8.9–17.58，西边是楼梯、东边是电房）：从直连廊西边那条车道进门（门洞 lx 14.16–17.12：南墙现成窗洞拆到地面、往东开到离柱 0.2 m）直走到输送线前放满箱、取空箱，原地掉头从东边那条车道出去，不绕圈；3 台 AMR 各一个充电位，在门洞西边靠南墙、车头朝墙，最西头另有 1 个车位预留。连廊进、出各一条车道，各走各的：回来的车沿西边车道开到南墙门里排队、先到先进，只有 AMR 间里放箱、取空箱、掉头一次一台；人和地牛不从这里去 26栋。入库输送线贴电房北墙（lx 14.36–24.4、ly 4.12–5.02，上层进满箱、下层回空箱），穿 AMR 间北墙那一段开传递口。实测 AMR 间北墙上有两樘门：西头那樘（lx 9.76–11.12）在仓储机器人充电位后面，封掉；lx 13.43–14.32 那樘留作检修门":
        "AMRs stay inside this south-wall room (lx 8.9–17.58, stair to the west, electrical room to the east): they enter on the west lane of the straight link (opening lx 14.16–17.12: the existing south-wall window cut down to the floor and widened east to 0.2 m from the column), drive straight to the conveyor to drop a full tote and take an empty one, turn on the spot and leave on the east lane, without circling; each of the 3 AMRs has a charging bay west of the opening against the south wall, nose to the wall, with 1 spare bay at the west end. The link has one lane in and one lane out, each running independently: returning AMRs drive up the west lane and queue just inside the south door, first come first served; only the drop / pick / turn spot in the AMR room is one at a time; people and pallet jacks do not go to Bldg 26 this way. The inbound conveyor runs along the electrical room's north wall (lx 14.36–24.4, ly 4.12–5.02, full totes on the upper level, empties back on the lower level), with a pass-through opening where it crosses the AMR room's north wall. The as-built drawing shows two doors in the AMR room's north wall: the west one (lx 9.76–11.12) is behind the tote robots' charging bays and is sealed; the one at lx 13.43–14.32 is kept as the maintenance door",
    "西南门里的装卸、备货区：厢式货车倒车把车尾停在门口，叉车机器人不出门，在门里从车尾叉取；地面备货位 6 托（一车）：5 托靠楼梯北墙一排（离墙 0.5 m，让开西南楼梯进大厅的门 lx 2.21–3.15），1 托在两条托盘巷道中间；货车没到先把货备在这里，卸车也先卸到这里、货车走了再上架；托盘货架两条巷道的南头直通这里":
        "Loading / staging area inside the SW door: the box truck backs its tail up to the door, the forklift robot stays inside and picks from the tail; 6 floor staging positions (one truckload): 5 in a row along the stair's north wall (0.5 m off the wall, clear of the SW stair's door into the hall at lx 2.21–3.15) and 1 between the two pallet aisles; goods are staged here before the truck arrives, and unloaded here first and put away after the truck leaves; the south ends of both pallet-rack aisles open onto this area",
    "客户退货、召回品单独存放（医疗器械规范第二十九条按退货分区）；西、东两条托盘巷道中间、中排托盘货架南头前面，约 3 ㎡、2 托；地面红线划区、挂标识，不隔断。退货从西南门卸车直接放进来，叉车机器人从两条巷道各叉一托，不占 6 个备货位；评审后退供应商的也从西南门出":
        "Customer returns and recalled goods stored separately (medical device GSP art. 29, returns zone); between the west and east pallet aisles, in front of the south end of the middle pallet racks, about 3 m², 2 pallets; red floor lines and signs, no partition. Returns are unloaded through the SW door straight into it, the forklift robot takes one pallet from each aisle, and the 6 staging positions stay free; goods returned to suppliers after review also leave by the SW door",
    "货架南头的动线通道：西头接出货装卸区，往东接南主通道一直到东边；北半边是仓储机器人的两条车道，南半边靠 AMR 间北墙是机器人充电位（3 个）和待命位（3 个，跳过 AMR 间检修门）；6 条货架巷道南头都通到这里":
        "Circulation aisle at the south end of the racks: the west end joins the shipping area, the east end continues as the south main aisle; the north half carries the tote robots' two lanes, the south half against the AMR room's north wall has the robots' charging bays (3) and standby bays (3, skipping the AMR room's maintenance door); all 6 rack aisles open onto it at their south ends",
    "成品托盘货架（带卡板）：横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）、两条巷道各 2.05 m，南头接出货装卸区、从西南门出货；西排离西墙 0.73 m（离墙上的柱子 0.3 m）。原来靠机器人货架的东排（FD）撤掉：按实测柱位（lx 8.45–9.17）放不下。码好的托盘上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人（1 t、举升 3.0 m、最小通道 1.8 m、车身 1570 × 1040 × 2434 mm）":
        "Finished-goods pallet racks: selective beam racks, 3 levels, 3 north-south rows (west row single-sided, middle rows back to back), two aisles of 2.05 m each, opening south onto the shipping area and out through the SW door; the west row stands 0.73 m off the west wall (0.3 m off the wall columns). The former east row (FD) against the robot racks is removed: it does not fit with the as-built columns (lx 8.45–9.17). Built pallets are put away, retrieved and loaded onto trucks by a Hikrobot F4U-1000 stacker forklift robot (1 t, 3.0 m lift, 1.8 m minimum aisle, body 1570 × 1040 × 2434 mm)",
    "南边 ly 28.5–30.85 是叉车通道（2.35 m），北边一排 3 个静态托位 + 东头 1 号站的码托位，离检验区南墙 0.5 m":
        "The south strip ly 28.5–30.85 is the forklift aisle (2.35 m); along the north side a row of 3 static pallet positions plus the station 1 pallet-building position at the east end, 0.5 m off the inspection room's south wall",
    "来料检测 / IQC，隔断围起来，贴西墙；只留北门（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，待检进、合格出都走这扇门；合格品由地牛送到 3 号上架工作站；工作站靠检验区东墙，南北之间只能从操作员身后 0.6 m 过人":
        "Incoming inspection / IQC, partitioned, against the west wall; north door only (1.8 m wide, moved to the west end on 11-17 to follow the as-built layout, leaving the east part for the non-conforming area) facing receiving; goods go in for inspection and come out accepted through this door; accepted goods are taken by pallet jack to put-away workstation 3; the workstations stand against the inspection room's east wall, so north-south passage is only the 0.6 m behind the operators",
    "西北卷帘门（RFID 入库门，实测 lx 41.14–44.47）；待检。西北楼梯进大厅的门在最西头（lx 0.63–2.13），门前到卷帘门这一条（lx 0.2–2.4）是楼梯的疏散路线，不放货；北边是垂直输送机":
        "NW roller door (RFID inbound door, as built lx 41.14–44.47); goods awaiting inspection. The NW stair's door into the hall is at the far west end (lx 0.63–2.13); the strip from that door to the roller door (lx 0.2–2.4) is the stair's escape route and is kept clear; the vertical conveyor is on the north side",
    "来料检验判退、生产退回的不合格品和待报废品（医疗器械规范第二十九、八十八条）；收货区南边、检验区北门东边，约 5 ㎡、3 托一排（离检验区北墙 0.5 m）；地面红线划区、挂标识，不隔断。退供应商的从卷帘门装车":
        "Rejected incoming goods, non-conforming returns from production and goods awaiting scrap (medical device GSP art. 29 and 88); south side of receiving, east of the inspection room's north door, about 5 m², 3 pallets in a row (0.5 m off the inspection room's north wall); red floor lines and signs, no partition. Goods returned to suppliers are loaded at the roller door",
    "原备料 / 发料区改作齐套区：工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。去 28栋楼上：料箱放垂直输送机进箱口南边的两个齐套料箱架，再推进垂直输送机（28栋 这台只到 2F）；推车 2 个位（货梯门前留空区两边）、整托 2 个位（货梯门前南边）走货梯。去 26栋：整托 / 推车 4 个位在工作站车道北头，从西北卷帘门出（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。楼上空箱：28栋2F 用完的空箱从垂直输送机下来，放工作站区北头的空箱缓存架（约 16 箱），2 号站配齐套料箱先用；用不完的由仓储机器人带到南头空箱回流架、AMR 带回 26栋 注塑机。货梯门前留空；东北角往西北卷帘门的疏散路线从化学品间南边、去 26栋 托盘位北边穿过（宽约 1.6 m）。11-17 按金蝶一年生产领料核过（提前半个班配好），位数够用":
        "The former prep / issue area is now the kitting area: when a work order is released the system checks completeness first and only then releases picking; workstation 2 completes the kit per work order, one set per order, tagged with an e-label / RFID bound to the order number and placed on a floor position by destination, then issued as a set when the line calls for it. To the upper floors of Bldg 28: totes go on the two kit tote racks south of the vertical conveyor's infeed, then into the vertical conveyor (this one stops at 2F only); 2 cart positions (either side of the clear zone in front of the freight lift) and 2 pallet positions (south of the lift front) go up by freight lift. To Bldg 26: 4 pallet / cart positions at the north end of the workstation lane, out through the NW roller door (at different times from receiving), outdoors to Bldg 26's NW roller door and up by freight lift; kit totes are carried by a tote robot to the empty-tote return stand at the south end and taken by an AMR on its return trip to the dock on the east face of Bldg 26's vertical conveyor. Empties from upstairs: empty totes from Bldg 28 2F come down the vertical conveyor onto the empty-tote buffer rack at the north end of the workstation area (about 16 totes), used first by station 2 for kit totes; the surplus is carried by tote robots to the south return stand and back to Bldg 26's moulding machines by AMR. The lift front is kept clear; the escape route from the NE corner to the NW roller door passes south of the chemical room and north of the Bldg 26 pallet positions (about 1.6 m wide). Checked on 11-17 against one year of Kingdee production picks (kits prepared half a shift ahead): the positions are sufficient",
    "胶水、处理剂等化学品（金蝶在库约 50 个料号，几乎都是胶）。洗手间南墙外西段（11-17 按实测：洗手间门在东头，化学品间让开它和货梯门前），防火隔墙围起来，常闭甲级防火门开东墙对洗手间门前通道，门口做挡液坎；不贴外墙，机械排风走风管穿洗手间吊顶到北外墙；里面放防爆柜 / 化学品柜和防漏托盘。洗眼器在门外南边，接洗手间的水约 3 m。易燃的能放多少要等 SDS，量大的甲类要放楼外独立小仓":
        "Adhesives, primers and other chemicals (about 50 items in stock in Kingdee, almost all adhesives). Outside the west part of the restroom's south wall (11-17 as built: the restroom door is at the east end; the chemical room keeps clear of it and of the lift front), enclosed by fire-rated partitions, with a normally-closed class-A fire door in the east wall facing the passage in front of the restroom door and a spill kerb at the door; not on an exterior wall, mechanical exhaust ducted through the restroom ceiling to the north exterior wall; explosion-proof / chemical cabinets and spill trays inside. The eyewash is outside the door to the south, about 3 m from the restroom's water supply. How much flammable material may be kept depends on the SDS; larger class-A quantities need a separate small store outside the building",
    "电子料单独一间防静电房：东北角、电池仓南边，围北段最东两条机器人巷道（R5 东面、R6 两面三面货架），约 101 ㎡；11-17 按实测外壳 + 离墙 0.5 m：西墙在 R5 背后 0.5 m（R5 北段西面撤掉），北墙隔着 2.2 m 的电池仓通道对着电池仓，墙上在 R5–R6 那条巷道北口开一樘人员门（单扇约 1.0 m、平开带闭门器，开向通道；门外「申请进入」按钮：系统先把这条巷道的机器人调走、暂停这条巷道才解锁，门开着不派机器人进这条巷道；也是房里检修人员的疏散门），东边是外墙（窗封掉）；南墙两条巷道口各一樘快速卷帘门（净宽约 1.63、1.68 m，高度按仓储机器人定制高度 3.6 m 留余量），和机器人调度联动：机器人到门前才开、过完就关，照常自动存取；最南一列机器人取货时车身伸到门外，不用。房里做防静电地坪、货架和隔断接地，只这一间控温湿度（20–28 ℃、40–70 %），空调外机挂东墙；人进去检修要穿防静电鞋、戴腕带。喷淋、门的高度和机器人联动要消防设计、海柔确认":
        "Electronics kept in a separate ESD room: NE corner, south of the battery room, enclosing the two easternmost robot aisles of the north section (R5 east face and both faces of R6, three rack faces), about 101 m²; 11-17, as-built shell + 0.5 m wall clearance: the west wall is 0.5 m behind R5 (R5's west face is removed in the north section), the north wall faces the battery room across the 2.2 m battery-room passage, with a staff door at the north end of the R5–R6 aisle (single leaf about 1.0 m, swing door with closer, opening onto the passage; request-to-enter button outside: the system first moves the robots out of that aisle and pauses it before unlocking, and sends no robot into that aisle while the door is open; also the escape door for maintenance staff inside), the east side is the exterior wall (windows sealed); one high-speed roll-up door at each of the two aisle mouths in the south wall (clear width about 1.63 and 1.68 m, height with margin over the tote robots' custom height of 3.6 m), interlocked with robot dispatch: a door opens only when a robot arrives and closes after it passes, storage and retrieval stay automatic; the southernmost column is not used because a robot picking it would stick out through the door. ESD flooring, grounded racks and partitions, temperature and humidity controlled in this room only (20–28 °C, 40–70 %), AC outdoor unit on the east wall; maintenance staff wear ESD shoes and wrist straps. Sprinklers, door height and the robot interlock need confirmation by the fire designer and Hai Robotics",
    "实测图上货梯东边现有的一间（楼上男女卫正下方，排水立管直通），用作洗手间；门在东头（lx 16.23–17.19）朝南":
        "An existing room east of the freight lift on the as-built drawing (directly below the restrooms upstairs, drain stack runs straight down), used as the restroom; door at the east end (lx 16.23–17.19) facing south",
    "东北角（实测这一跨 8.6 m 敞开）：北、东是外墙，西边是洗手间东墙，南墙沿核心筒南墙往东新砌防火隔墙，防火门开南墙对电池仓通道；层板架、托盘离墙 0.5 m；防爆空调；锂电池在尽端角落，要消防设计确认。通道南边是电子仓防静电房（两间不相通）":
        "NE corner (this 8.6 m bay is open on the as-built drawing): exterior walls north and east, the restroom's east wall to the west, a new fire-rated partition on the south continuing the core's south wall, with a fire door in it facing the battery-room passage; shelving and pallets 0.5 m off the walls; explosion-proof AC; lithium batteries sit in a dead-end corner, to be confirmed by the fire designer. South of the passage is the electronics ESD room (the two rooms do not connect)",
})

NOTES.update({   # 11-18 成品仓围成单独一间
    "西南门里的装卸、备货区：厢式货车倒车把车尾停在门口，叉车机器人不出门，在门里从车尾叉取；地面备货位 5 托靠楼梯北墙一排（离墙 0.5 m，让开西南楼梯进大厅的门 lx 2.21–3.15），第 6 个备货位在成品仓里北头；货车没到先把货备在这里，卸车也先卸到这里、货车走了再上架；北边是成品仓南墙，两樘门正对两条托盘巷道，中间是退货区":
        "Loading / staging area inside the SW door: the box truck backs its tail up to the door, the forklift robot stays inside and picks from the tail; 5 floor staging positions in a row along the stair's north wall (0.5 m off the wall, clear of the SW stair's door into the hall at lx 2.21–3.15), the 6th staging position is at the north end inside the finished-goods room; goods are staged here before the truck arrives, and unloaded here first and put away after the truck leaves; to the north is the finished-goods room's south wall with two doors facing the two pallet aisles, and the returns zone between them",
    "客户退货、召回品单独存放（医疗器械规范第二十九条按退货分区）；成品仓南墙外、两樘门中间，约 3 ㎡、2 托，离墙 0.5 m；地面红线划区、挂标识。退货从西南门卸车直接放进来，不进成品仓；评审后退供应商的也从西南门出":
        "Customer returns and recalled goods stored separately (medical device GSP art. 29, returns zone); outside the finished-goods room's south wall, between its two doors, about 3 m², 2 pallets, 0.5 m off the wall; red floor lines and signs. Returns are unloaded through the SW door straight into it and never enter the finished-goods room; goods returned to suppliers after review also leave by the SW door",
    "成品单独一间（合规要求）：隔墙围起来，成品只放这里的托盘货架，机器人货架里不放成品。横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）各 6 格，货离墙 0.5 m、离墙上的柱子 0.3 m；两条巷道西 2.05 m、东 1.93 m（东墙在机器人货架背后 0.5 m；F4U-1000 最小通道 1.8 m），货架北头留 2.2 m 横向通道，放第 6 个备货位。南墙两樘门正对两条巷道、通出货装卸区，北墙一樘门对整托区通道（1 号站码好的托盘从这里进），三樘都是快速卷帘门、和叉车机器人调度联动。门的防火等级、要不要另设疏散门要消防设计确认。上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人":
        "Finished goods in a room of their own (compliance requirement): enclosed by partitions; finished goods are kept only on the pallet racks here, none in the robot racks. Selective beam racks, 3 levels, 3 north-south rows (west row single-sided, middle rows back to back) of 6 bays each, goods 0.5 m off the walls and 0.3 m off the wall columns; two aisles, 2.05 m west and 1.93 m east (the east wall stands 0.5 m behind the robot racks; F4U-1000 minimum aisle 1.8 m), with a 2.2 m cross aisle north of the racks holding the 6th staging position. Two doors in the south wall face the two aisles and open onto the shipping area, one door in the north wall faces the bulk-pallet aisle (pallets built at station 1 come in here); all three are high-speed roll-up doors interlocked with forklift-robot dispatch. Fire rating of the doors and whether a separate escape door is needed are for the fire designer to confirm. Put-away, retrieval and truck loading by a Hikrobot F4U-1000 stacker forklift robot",
    "南边 ly 28.95–30.85 是叉车通道（1.9 m，南边是成品仓北墙），北边一排 3 个静态托位 + 东头 1 号站的码托位，离检验区南墙 0.5 m":
        "The south strip ly 28.95–30.85 is the forklift aisle (1.9 m, the finished-goods room's north wall is to the south); along the north side a row of 3 static pallet positions plus the station 1 pallet-building position at the east end, 0.5 m off the inspection room's south wall",
})

NOTES.update({   # 11-18 1 号站改包材拣选
    "成品单独一间（合规要求）：隔墙围起来，成品只放这里的托盘货架，机器人货架里不放成品。横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）各 6 格，货离墙 0.5 m、离墙上的柱子 0.3 m；两条巷道西 2.05 m、东 1.93 m（东墙在机器人货架背后 0.5 m；F4U-1000 最小通道 1.8 m），货架北头留 2.2 m 横向通道，放第 6 个备货位。南墙两樘门正对两条巷道、通出货装卸区，北墙一樘门对整托区通道（楼上包装车间码好、缠膜的托盘从货梯下来，经这扇门进），三樘都是快速卷帘门、和叉车机器人调度联动。门的防火等级、要不要另设疏散门要消防设计确认。上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人":
        "Finished goods in a room of their own (compliance requirement): enclosed by partitions; finished goods are kept only on the pallet racks here, none in the robot racks. Selective beam racks, 3 levels, 3 north-south rows (west row single-sided, middle rows back to back) of 6 bays each, goods 0.5 m off the walls and 0.3 m off the wall columns; two aisles, 2.05 m west and 1.93 m east (the east wall stands 0.5 m behind the robot racks; F4U-1000 minimum aisle 1.8 m), with a 2.2 m cross aisle north of the racks holding the 6th staging position. Two doors in the south wall face the two aisles and open onto the shipping area, one door in the north wall faces the bulk-pallet aisle (pallets built and wrapped in the packing rooms upstairs come down by freight lift and enter through it); all three are high-speed roll-up doors interlocked with forklift-robot dispatch. Fire rating of the doors and whether a separate escape door is needed are for the fire designer to confirm. Put-away, retrieval and truck loading by a Hikrobot F4U-1000 stacker forklift robot",
    "南边 ly 28.95–30.85 是叉车通道（1.9 m，南边是成品仓北墙），北边一排 4 个静态托位，离检验区南墙 0.5 m":
        "The south strip ly 28.95–30.85 is the forklift aisle (1.9 m, the finished-goods room's north wall is to the south); along the north side a row of 4 static pallet positions, 0.5 m off the inspection room's south wall",
})

NAMES.update({"成品待放行区": "Finished goods awaiting release"})   # 11-18
NOTES.update({   # 11-18 成品区改划线、加成品待放行区
    "西南门里的装卸、备货区：厢式货车倒车把车尾停在门口，叉车机器人不出门，在门里从车尾叉取；地面备货位 5 托靠楼梯北墙一排（离墙 0.5 m，让开西南楼梯进大厅的门 lx 2.21–3.15），第 6 个备货位在成品区西排货架北头；货车没到先把货备在这里，卸车也先卸到这里、货车走了再上架；北边是成品区，两条托盘巷道南头直通这里，中间是退货区":
        "Loading / staging area inside the SW door: the box truck backs its tail up to the door, the forklift robot stays inside and picks from the tail; 5 floor staging positions in a row along the stair's north wall (0.5 m off the wall, clear of the SW stair's door into the hall at lx 2.21–3.15), the 6th staging position is north of the west pallet-rack row in the finished-goods zone; goods are staged here before the truck arrives, and unloaded here first and put away after the truck leaves; to the north is the finished-goods zone, the south ends of both pallet aisles open onto this area, with the returns zone between them",
    "客户退货、召回品单独存放（医疗器械规范第二十九条按退货分区）；成品区南边线外、两条巷道口中间，约 3 ㎡、2 托；地面红线划区、挂标识。退货从西南门卸车直接放进来，不进成品区；评审后退供应商的也从西南门出":
        "Customer returns and recalled goods stored separately (medical device GSP art. 29, returns zone); just outside the south line of the finished-goods zone, between the two aisle mouths, about 3 m², 2 pallets; red floor lines and signs. Returns are unloaded through the SW door straight into it and never enter the finished-goods zone; goods returned to suppliers after review also leave by the SW door",
    "成品区（地面黄线划区 + 标识，不砌墙；是否要实体隔断待合规人员答复）：成品只放这里的托盘货架，机器人货架里不放成品。横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）各 6 格共 108 托位，货离墙 0.5 m、离墙上的柱子 0.3 m；两条巷道各 2.05 m（F4U-1000 最小通道 1.8 m），南头接出货装卸区、从西南门出货。货架里只放已放行的合格成品；上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人":
        "Finished-goods zone (yellow floor lines and signs, no walls; whether a physical partition is required awaits the compliance team's answer): finished goods are kept only on the pallet racks here, none in the robot racks. Selective beam racks, 3 levels, 3 north-south rows (west row single-sided, middle rows back to back) of 6 bays each, 108 positions, goods 0.5 m off the walls and 0.3 m off the wall columns; two aisles of 2.05 m each (F4U-1000 minimum aisle 1.8 m), opening south onto the shipping area and out through the SW door. Only released, conforming finished goods go on the racks; put-away, retrieval and truck loading by a Hikrobot F4U-1000 stacker forklift robot",
    "成品入库后、品质放行前放这里（ISO 13485 7.5.8：产品状态要能识别，未放行的不能和已放行的合格成品混放）：成品区北头、托盘货架北端外，地面黄线划区、挂「待放行」标识，3 托；楼上包装车间码好缠膜的托盘坐货梯下来先放这里，品质放行后叉车机器人再上架。放不下的直接上架，由系统把库位锁成「待放行」、放行后解锁（RFID 带状态）。数量按 3 托先画，每天入库几托要生产给":
        "Finished goods wait here after receipt and before quality release (ISO 13485 7.5.8: product status must be identifiable; unreleased goods must not be mixed with released conforming goods): at the north end of the finished-goods zone, beyond the north ends of the pallet racks, yellow floor lines and a 'awaiting release' sign, 3 pallets; pallets built and wrapped in the packing rooms upstairs come down by freight lift and are set down here first, and the forklift robot puts them away after quality release. Overflow goes straight onto the racks with the locations locked as 'awaiting release' in the system and unlocked on release (RFID carries the status). Drawn with 3 pallets for now; production needs to give the number of pallets received per day",
    "南边 ly 28.95–30.85 是叉车通道（1.9 m，南边是成品区和成品待放行区），北边一排 4 个静态托位，离检验区南墙 0.5 m":
        "The south strip ly 28.95–30.85 is the forklift aisle (1.9 m, the finished-goods zone and the finished-goods release-hold zone are to the south); along the north side a row of 4 static pallet positions, 0.5 m off the inspection room's south wall",
})

NOTES.update({   # 11-18 成品待放行区挪到南头
    "成品入库后、品质放行前放这里（ISO 13485 7.5.8：产品状态要能识别，未放行的不能和已放行的合格成品混放）：成品区南头、中排托盘货架南端前，紧挨出货装卸区（南边隔着线是退货区），地面黄线划区、挂「待放行」标识，2 托；入库的成品托盘先放这里，品质放行后叉车机器人再上架或直接备货出货。放不下的直接上架，由系统把库位锁成「待放行」、放行后解锁（RFID 带状态）。数量按 2 托先画（这块只有 2.2 m 宽），每天入库几托要生产给":
        "Finished goods wait here after receipt and before quality release (ISO 13485 7.5.8: product status must be identifiable; unreleased goods must not be mixed with released conforming goods): at the south end of the finished-goods zone, in front of the south end of the middle pallet racks and right next to the shipping area (the returns zone is across the line to the south), yellow floor lines and a 'awaiting release' sign, 2 pallets; incoming finished-goods pallets are set down here first, and after quality release the forklift robot puts them away or stages them for shipping. Overflow goes straight onto the racks with the locations locked as 'awaiting release' in the system and unlocked on release (RFID carries the status). Drawn with 2 pallets for now (this spot is only 2.2 m wide); production needs to give the number of pallets received per day",
    "南边 ly 28.95–30.85 是叉车通道（1.9 m，南边是成品区），北边一排 4 个静态托位，离检验区南墙 0.5 m":
        "The south strip ly 28.95–30.85 is the forklift aisle (1.9 m, the finished-goods zone is to the south); along the north side a row of 4 static pallet positions, 0.5 m off the inspection room's south wall",
})

NOTES.update({   # 11-18 注塑机按 16 台摆
    "16 台注塑机 · 视觉检测 · 自动装箱":
        "16 molding machines · vision inspection · auto boxing",
    "16 台注塑机（现有 11 台、新增 5 台；东排 12、西排 4，中排留作增量预留）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送去 28栋":
        "16 molding machines (11 existing, 5 new; 12 in the east row, 4 in the west row, middle row reserved for growth): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to Bldg 28",
    "整层大厅约 1,160 m²（南端盐雾室、品检室拆掉并进大厅），16 台注塑机（现有 11、新增 5；东排 12、西排 4，中排留作增量预留；11-18）；南端留西南楼梯和电房（电房 11-11 恢复）":
        "Whole hall about 1,160 m² (salt-spray and QC rooms at the south end removed and merged into the hall), 16 molding machines (11 existing, 5 new; 12 in the east row, 4 in the west row, middle row reserved for growth; 11-18); SW stair and electrical room kept at the south end (electrical room restored 11-11)",
})

NAMES.update({"模具周转区": "Mold staging", "卷帘门净空": "Roller-door clearance", "装卸口净空": "Loading-dock clearance"})   # 11-18 26栋 区名
NOTES.update({   # 11-18 28栋 化学品间 / 齐套区重排、26栋 按实测
    "原备料 / 发料区改作齐套区：工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。去 28栋楼上：料箱放垂直输送机进箱口南边的两个齐套料箱架，再推进垂直输送机（28栋 这台只到 2F）；推车 2 个位、整托 2 个位在货梯门前留空带两边，走货梯。去 26栋：整托 / 推车 4 个位在主通道南边、货架北头一排，从西北卷帘门出（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。楼上空箱：28栋2F 用完的空箱从垂直输送机下来，放工作站区北头的空箱缓存架（约 16 箱），2 号站配齐套料箱先用；用不完的由仓储机器人带到南头空箱回流架、AMR 带回 26栋 注塑机。货梯门前从门口到主通道整条留空（11-18）；主通道 2 m 东西贯通，东头接电池仓通道，是东北角往西北卷帘门的疏散路线。11-17 按金蝶一年生产领料核过（提前半个班配好），位数够用":
        "The former prep / issue area is now the kitting area: when a work order is released the system checks completeness first and only then releases picking; workstation 2 completes the kit per work order, one set per order, tagged with an e-label / RFID bound to the order number and placed on a floor position by destination, then issued as a set when the line calls for it. To the upper floors of Bldg 28: totes go on the two kit tote racks south of the vertical conveyor's infeed, then into the vertical conveyor (this one stops at 2F only); 2 cart positions and 2 pallet positions on either side of the clear strip in front of the freight lift go up by freight lift. To Bldg 26: 4 pallet / cart positions in a row south of the main aisle at the north end of the racks, out through the NW roller door (at different times from receiving), outdoors to Bldg 26's NW roller door and up by freight lift; kit totes are carried by a tote robot to the empty-tote return stand at the south end and taken by an AMR on its return trip to the dock on the east face of Bldg 26's vertical conveyor. Empties from upstairs: empty totes from Bldg 28 2F come down the vertical conveyor onto the empty-tote buffer rack at the north end of the workstation area (about 16 totes), used first by station 2 for kit totes; the surplus is carried by tote robots to the south return stand and back to Bldg 26's moulding machines by AMR. The front of the freight lift is kept clear all the way from the door to the main aisle (11-18); the 2 m main aisle runs east-west through the kitting area and joins the battery-room passage at its east end, and is the escape route from the NE corner to the NW roller door. Checked on 11-17 against one year of Kingdee production picks (kits prepared half a shift ahead): the positions are sufficient",
    "胶水、处理剂等化学品（金蝶在库约 50 个料号，几乎都是胶）。11-18 按 15 ㎡ 重定：包材北段货架北头、主通道南边，约 4.2 × 3.7 m、15.5 ㎡（房里有一根柱子，约 0.3 ㎡）；西墙和齐套区东边线齐，东墙借防静电房西墙；R3 东面、R4 两面北段收到第 17 列让出位置。防火隔墙围起来，常闭甲级防火门开北墙对着主通道，门口做挡液坎；机械排风走风管接到外墙；里面放防爆柜 / 化学品柜和防漏托盘。洗眼器在门外西边，接洗手间的水约 4 m。易燃的能放多少要等 SDS，量大的甲类要放楼外独立小仓":
        "Adhesives, primers and other chemicals (about 50 items in stock in Kingdee, almost all adhesives). Re-sized on 11-18 to 15 m²: at the north end of the packaging racks, south of the main aisle, about 4.2 × 3.7 m, 15.5 m² (one column stands inside, about 0.3 m²); the west wall lines up with the kitting area's east edge and the east wall is shared with the ESD room's west wall; the north part of R3's east face and both faces of R4 now stop at column 17 to make room. Enclosed by fire-rated partitions, with a normally-closed class-A fire door in the north wall facing the main aisle and a spill kerb; mechanical exhaust ducted to an outer wall; explosion-proof / chemical cabinets and spill trays inside. The eyewash is just west of the door, about 4 m of pipe from the restroom's water supply. How much flammable material may be kept depends on the SDS; larger class-A quantities need a separate small store outside the building",
    "8.9×6.35m，西北卷帘门进模具":
        "8.9 × 6.35 m; molds come in through the NW roller door",
    "8.9×5.35m，西北卷帘门进模具":
        "8.9 × 5.35 m; molds come in through the NW roller door",
    "8.9×5.35m": "8.9 × 5.35 m",
    "西南楼梯（实测），进大厅的门在北墙西头 lx 0.66–1.84":
        "SW stair (as built); its door into the hall is at the west end of its north wall, lx 0.66–1.84",
    "配电房，现有房间，不能拆（11-11）；门在南墙外（实测北墙没有门）":
        "Electrical room, existing, must not be removed (11-11); its doors are in the south exterior wall (no door in the north wall as built)",
    "西北楼梯、货梯（实测）":
        "NW stair and freight lift (as built)",
})

NOTES.update({   # 11-18 26栋 两排
    "16 台注塑机两排（现有 11 台、新增 5 台；东排 8、中排 8，台间通道约 2.2–2.6 m）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送去 28栋":
        "16 molding machines in two rows (11 existing, 5 new; 8 east, 8 middle, about 2.2–2.6 m walkways between machines): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to Bldg 28",
    "整层大厅约 1,160 m²（南端盐雾室、品检室拆掉并进大厅），16 台注塑机两排（现有 11、新增 5；东排 8、中排 8，台间通道约 2.2–2.6 m；11-18 按实测图）；南端留西南楼梯和电房（电房 11-11 恢复）":
        "Whole hall about 1,160 m² (salt-spray and QC rooms at the south end removed and merged into the hall), 16 molding machines in two rows (11 existing, 5 new; 8 east, 8 middle, about 2.2–2.6 m walkways; as-built drawing, 11-18); SW stair and electrical room kept at the south end (electrical room restored 11-11)",
})


# 11-18l（工作站挪到备料区南边朝北、成品仓隔墙往北扩 + AGV 门、叉车通道、整托区挪到原工作站操作区、齐套区改回备料区）
NAMES.update({"叉车通道": "Forklift aisle", "成品仓快速门（南墙 2、东墙 AGV 门 1）": "FG room fast doors (2 in the south wall, 1 AGV door in the east wall)",
              "楼上空箱缓存架（备料区）": "Upstairs empty-tote buffer rack (kitting area)"})
NOTES.update({
    '西南门里的装卸、备货区：厢式货车倒车把车尾停在门口，叉车机器人不出门，在门里从车尾叉取；地面备货位 5 托靠楼梯北墙一排（离墙 0.5 m，让开西南楼梯进大厅的门 lx 2.21–3.15），第 6 个备货位在成品仓里横通道西头；货车没到先把货备在这里，卸车也先卸到这里、货车走了再上架；北边是成品仓，两条托盘巷道南头各一樘快速门通到这里，中间是退货区':
        'Loading / staging area inside the SW door: the box truck backs up with its tail at the door; the forklift robot stays inside and picks from the tail. 5 floor staging spots along the north wall of the stair (0.5 m off the wall, clear of the SW stair door into the hall at lx 2.21–3.15); the 6th staging spot is at the west end of the cross aisle inside the FG room. Goods are staged here before the truck arrives and unloaded here before put-away; to the north is the FG room, with a fast door at the south end of each of its two pallet aisles; the returns area is in between',
    '成品单独一间（隔墙到顶，11-18 用户定）：从出货装卸区北边一直到检验区南墙，东墙贴柱子西面砌（lx 8.39，12-16 定；R1 货架的料箱离墙 ≥ 0.5 m）。成品只放这里的托盘货架，机器人货架里不放成品。横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）共 19 格 114 托位，货离墙 0.5 m、离墙上的柱子 0.3 m；西巷道 2.05 m、东巷道 2.05 m（到墙面）（F4U-1000 最小通道 1.8 m），中间 ly 23.5–26.45 一条横通道对着北主通道。门：南墙两条巷道口各一樘快速门通出货装卸区（出货、26栋 成品从西南门进来）；东墙在北主通道西头一樘快速门（AGV 门，宽 2.0 m），叉车机器人从这里经叉车通道去货梯门前、整托 / 大件包材区（楼上下来的成品整托走这条）。门都和叉车机器人调度联动、刷卡进人。房里南头是成品待放行区（地面黄线），货架里只放已放行的合格成品；上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人':
        "Finished goods in a room of its own (partition walls up to the beams, user decision 18 Nov): from the north side of the loading area up to the south wall of incoming inspection; east wall at lx 8.26 (robot-rack totes 0.5 m off it). Finished goods are kept only in this room's pallet racking, never in the robot racking. Beam racking, 3 levels, 3 north–south rows (west row single-sided, middle row back-to-back), 19 bays, 114 pallet positions, goods 0.5 m off walls and 0.3 m off wall columns; west aisle 2.05 m, east aisle 1.98 m (the F4U-1000 needs 1.8 m), with a cross aisle at ly 23.5–26.45 in line with the north main aisle. Doors: a fast door at the south end of each pallet aisle into the loading area (shipping; Bldg 26 finished goods come in through the SW door); a fast door (AGV door, 2.0 m wide) in the east wall at the west end of the north main aisle, through which the forklift robot uses the forklift aisle to reach the freight lift and the pallet / bulky packaging area (finished-goods pallets from upstairs come this way). All doors are interlocked with the forklift-robot dispatch; staff enter by card. The FG hold area (yellow floor lines) is at the south end inside the room; the racking holds only released, conforming finished goods; put-away, retrieval and truck loading are done by a Hikrobot F4U-1000 stacker forklift robot",
    '成品入库后、品质放行前放这里（ISO 13485 7.5.8：产品状态要能识别，未放行的不能和已放行的合格成品混放）：成品仓里南头、中排托盘货架南端前，两樘南门中间（墙外是退货区），地面黄线划区、挂「待放行」标识，2 托；入库的成品托盘先放这里，品质放行后叉车机器人再上架或直接备货出货。放不下的直接上架，由系统把库位锁成「待放行」、放行后解锁（RFID 带状态）。数量按 2 托先画（这块只有 2.2 m 宽），每天入库几托要生产给':
        'Finished goods wait here after receipt until QA release (ISO 13485 7.5.8: product status must be identifiable; unreleased goods must not be mixed with released conforming goods): at the south end inside the FG room, in front of the south end of the middle pallet row, between the two south doors (returns area outside the wall); yellow floor lines and an "awaiting release" sign, 2 pallets. Incoming finished-goods pallets go here first; after QA release the forklift robot puts them away or stages them for shipping. If it is full, pallets go straight into the racking and the system locks the position as "awaiting release" until released (RFID carries the status). Drawn with 2 pallets for now (the area is only 2.2 m wide); production to give the daily number of pallets',
    '原工作站操作区那一条（检验区东边、成品仓北边）：4 个地面托位南北一排，放在 lx 8.81 柱列两根柱子之间（离柱 ≥ 0.52 m、离成品仓北墙 0.5 m），叉车机器人在东边叉车通道里直接叉（托盘面到通道东边 2.4 m，F4U-1000 直角堆垛要 1.8 m）；西边贴检验区东墙留约 1.1 m 人行，北头接备料区。整托包材从西北卷帘门收货、检验后进来，要上楼的走货梯':
        "The strip that was the workstation area (east of incoming inspection, north of the FG room): 4 floor pallet positions in a north–south row between two columns of the lx 8.81 column line (≥ 0.52 m off the columns, 0.5 m off the FG room's north wall); the forklift robot picks them directly from the forklift aisle to the east (2.4 m from the pallet face to the east edge of the aisle; the F4U-1000 needs 1.8 m for right-angle stacking); about 1.1 m walkway along the inspection room's east wall, opening to the kitting area at the north end. Full-pallet packaging is received at the NW roller door, inspected and brought here; what goes upstairs takes the freight lift",
    '来料检测 / IQC，隔断围起来，贴西墙；只留北门（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，待检进、合格出都走这扇门；合格品由地牛经主通道送到 3 号上架工作站（备料区南边那一排的西头），整托包材送整托 / 大件包材区':
        'Incoming inspection / IQC, enclosed by partitions against the west wall; only a north door (1.8 m wide, moved to the west end on 17 Nov per the as-built drawing, leaving the east side for the nonconforming area) facing receiving; goods to be inspected come in and accepted goods go out through it. Accepted goods go by pallet jack along the main aisle to put-away station 3 (west end of the row on the south side of the kitting area); full-pallet packaging goes to the pallet / bulky packaging area',
    '叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门 → 横穿北主通道西头 → 原工作站车道这一条（lx 9.27–10.77，1.5 m）往北 → 备料区 → 主通道 → 货梯门前。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口）。北主通道西头这一段仓储机器人也走（R1–R2 巷道北口），两家调度系统要联锁（叉车申请通过时这一段暂停派机器人），要海康、海柔确认；人尽量不走这条':
        'For the forklift robot (F4U-1000) only: FG room east-wall AGV door → across the west end of the north main aisle → north along the strip that was the workstation lane (lx 9.27–10.77, 1.5 m) → kitting area → main aisle → in front of the freight lift. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations). Storage robots also use the west end of the north main aisle (north mouth of the R1–R2 aisle), so the two dispatch systems must be interlocked (no robots sent into that stretch while the forklift has it); to be confirmed with Hikrobot and Hai Robotics. People should avoid this aisle',
    '11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 11.47、12.67、13.87，原包材北段第一条巷道两面货架撤掉腾出来）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.2 m，三张操作台连成一排；兼仓库办公，不单设办公桌':
        '18 Nov "move the workstation area north": the 3 workstations now stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 11.47, 12.67, 13.87, made by removing both faces of the first rack aisle of the north packaging section) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting; 1.2 m apart, the three operator tables form one bench; doubles as the warehouse office, no separate desks',
    '工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。去 28栋楼上：料箱放垂直输送机进箱口南边的两个齐套料箱架，再推进垂直输送机（28栋 这台只到 2F）；推车 2 个位、整托 2 个位在货梯门前留空带两边，走货梯。去 26栋：整托 / 推车 2 个位在叉车通道西边、柱子北边，从主通道往西经收货区出西北卷帘门（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼（工作站挪过来以后由 4 个减到 2 个）；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。楼上空箱：28栋2F 用完的空箱从垂直输送机下来，放工作站一排东头的空箱缓存架（约 16 箱），2 号站先用；用不完的由仓储机器人带到南头空箱回流架、AMR 带回 26栋 注塑机。货梯门前从门口到主通道整条留空，叉车通道从这里往南；主通道 2 m 东西贯通，东头接电池仓通道，是东北角往西北卷帘门的疏散路线':
        'Once a work order is released the system first checks that all parts are available, and only then releases kitting; workstation 2 picks the parts per work order, one set per order, tagged with an electronic label / RFID bound to the order number and placed on floor positions by destination; when the line calls for material the whole set is issued. To Bldg 28 upstairs: totes go on the two kit tote racks south of the vertical-conveyor inlet and then into the conveyor (this one stops at 2F only); 2 trolley spots and 2 pallet spots on either side of the clear strip in front of the freight lift, via the lift. To Bldg 26: 2 pallet / trolley spots west of the forklift aisle, north of the column; out along the main aisle west through receiving and the NW roller door (outside receiving hours), outdoors to the Bldg 26 NW roller door and up the freight lift (down from 4 to 2 spots after the workstations moved here); kit totes are taken by a storage robot to the empty-tote stand at the south end and the AMR brings them on its return trip to the dock on the east side of the Bldg 26 vertical conveyor. Upstairs empties: empties from Bldg 28 2F come down the vertical conveyor to the empty-tote buffer rack at the east end of the workstation row (about 16 totes), used first by station 2; the rest are taken by a storage robot to the empty-tote stand and by the AMR back to the Bldg 26 molding machines. The strip in front of the freight lift is kept clear and the forklift aisle runs south from it; the 2 m main aisle runs east–west, joining the battery-store aisle at the east end, and is the escape route from the NE corner to the NW roller door',
    '胶水、处理剂等化学品（金蝶在库约 50 个料号，几乎都是胶）。11-18 按 15 ㎡ 重定：包材北段货架北头、主通道南边，约 4.2 × 3.7 m、15.5 ㎡（房里有一根柱子，约 0.3 ㎡）；西墙和备料区东边线齐，东墙借防静电房西墙；R3 东面、R4 两面北段收到第 17 列让出位置。防火隔墙围起来，常闭甲级防火门开北墙对着主通道，门口做挡液坎；机械排风走风管接到外墙；里面放防爆柜 / 化学品柜和防漏托盘。洗眼器在门外西边，接洗手间的水约 4 m。易燃的能放多少要等 SDS，量大的甲类要放楼外独立小仓':
        "Adhesives, primers and other chemicals (about 50 items in stock in Kingdee, almost all adhesives). Re-sized on 11-18 to 15 m²: at the north end of the packaging racks, south of the main aisle, about 4.2 × 3.7 m, 15.5 m² (one column stands inside, about 0.3 m²); the west wall lines up with the kitting area's east edge and the east wall is shared with the ESD room's west wall; the north part of R3's east face and both faces of R4 now stop at column 17 to make room. Enclosed by fire-rated partitions, with a normally-closed class-A fire door in the north wall facing the main aisle and a spill kerb; mechanical exhaust ducted to an outer wall; explosion-proof / chemical cabinets and spill trays inside. The eyewash is just west of the door, about 4 m of pipe from the restroom's water supply. How much flammable material may be kept depends on the SDS; larger class-A quantities need a separate small store outside the building",
})


# 11-18m（化学品间北移靠电池仓通道、包材货架退回 20 列）
NOTES.update({
    '胶水、处理剂等化学品（金蝶在库约 50 个料号，几乎都是胶）。11-18 按 15 ㎡ 重定，下午挪到包材北段货架北头和电池仓通道之间：南墙 ly 38.5、北墙靠电池仓通道，西墙 lx 15.9，东墙借防静电房西墙；西北角切掉一块给主通道拐进电池仓通道，L 形约 15.2 ㎡；R3 东面、R4 两面北段退回 20 列（料箱离南墙 ≥ 0.5 m，仓储机器人取第 20 列车身离墙约 0.3 m）。防火隔墙围起来，常闭甲级防火门开北墙对着电池仓通道，门口做挡液坎；机械排风走风管接到外墙；里面放防爆柜 / 化学品柜和防漏托盘。洗眼器在门外西边，接洗手间的水约 2 m。易燃的能放多少要等 SDS，量大的甲类要放楼外独立小仓':
        'Glues, primers and other chemicals (about 50 part numbers in stock in Kingdee, almost all glues). Sized to 15 m² on 18 Nov and moved the same afternoon to sit between the north end of the north packaging racks and the battery-store aisle: south wall at ly 38.5, north side on the battery-store aisle, west wall at lx 15.9, east wall shared with the ESD room; the NW corner is cut away so the main aisle can turn into the battery-store aisle, giving an L-shaped room of about 15.2 m²; the north ends of R3 east and both faces of R4 go back to 20 columns (totes ≥ 0.5 m off the south wall; a storage robot picking column 20 stays about 0.3 m clear of the wall). Enclosed by fire-rated partitions, a normally closed class-A fire door in the north wall facing the battery-store aisle with a spill sill; mechanical exhaust ducted to the outside wall; explosion-proof / chemical cabinets and spill pallets inside. Eyewash outside the door on its west side, about 2 m from the restroom water supply. How much flammable material may be kept depends on the SDS; large quantities of class-A material must go to a separate small store outside the building',
    '工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。去 28栋楼上：料箱放垂直输送机进箱口南边的两个齐套料箱架，再推进垂直输送机（28栋 这台只到 2F）；推车 2 个位、整托 2 个位在货梯门前留空带两边，走货梯。去 26栋：整托 / 推车 2 个位在叉车通道西边、柱子北边，从主通道往西经收货区出西北卷帘门（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼（工作站挪过来以后由 4 个减到 2 个）；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。楼上空箱：28栋2F 用完的空箱从垂直输送机下来，放工作站一排东头的空箱缓存架（约 16 箱），2 号站先用；用不完的由仓储机器人带到南头空箱回流架、AMR 带回 26栋 注塑机。货梯门前从门口到主通道整条留空，叉车通道从这里往南；主通道 2 m 往东到化学品间西墙，往北拐进电池仓通道（拐弯处净宽 ≥ 2 m），是东北角往西北卷帘门的疏散路线':
        'Once a work order is released the system first checks that all parts are available, and only then releases kitting; workstation 2 picks the parts per work order, one set per order, tagged with an electronic label / RFID bound to the order number and placed on floor positions by destination; when the line calls for material the whole set is issued. To Bldg 28 upstairs: totes go on the two kit tote racks south of the vertical-conveyor inlet and then into the conveyor (this one stops at 2F only); 2 trolley spots and 2 pallet spots on either side of the clear strip in front of the freight lift, via the lift. To Bldg 26: 2 pallet / trolley spots west of the forklift aisle, north of the column; out along the main aisle west through receiving and the NW roller door (outside receiving hours), outdoors to the Bldg 26 NW roller door and up the freight lift (down from 4 to 2 spots after the workstations moved here); kit totes are taken by a storage robot to the empty-tote stand at the south end and the AMR brings them on its return trip to the dock on the east side of the Bldg 26 vertical conveyor. Upstairs empties: empties from Bldg 28 2F come down the vertical conveyor to the empty-tote buffer rack at the east end of the workstation row (about 16 totes), used first by station 2; the rest are taken by a storage robot to the empty-tote stand and by the AMR back to the Bldg 26 molding machines. The strip in front of the freight lift is kept clear and the forklift aisle runs south from it; the 2 m main aisle runs east to the west wall of the chemical room and turns north into the battery-store aisle (≥ 2 m clear at the bend); it is the escape route from the NE corner to the NW roller door',
})


# 11-18n（整托 / 大件包材区改 3 层托盘货架）
NAMES.update({"横梁式托盘货架（整托 / 大件包材，3 层）": "Beam pallet racking (full pallets / bulky packaging, 3 levels)",
              "整托 / 大件包材托盘货架（横梁式 3 层）": "Pallet racking for full pallets / bulky packaging (beam type, 3 levels)"})
NOTES.update({'原工作站操作区那一条（检验区东边、成品仓北边）：横梁式托盘货架 3 层、南北一排 2 格共 12 托位（11-18 由 4 个落地托位改），放在 lx 8.81 柱列两根柱子之间（离柱 ≥ 0.42 m、离成品仓北墙 0.5 m），货架朝东，叉车机器人在东边叉车通道里直接叉（托盘面到通道东边 2.4 m，F4U-1000 直角堆垛要 1.8 m，举升 3.0 m 够得着最上层 2.7 m）；西边贴检验区东墙留约 1.1 m 人行，北头接备料区。整托包材从西北卷帘门收货、检验后进来，要上楼的走货梯':
    "The strip that was the workstation area (east of incoming inspection, north of the FG room): beam pallet racking, 3 levels, 2 bays in a north–south row, 12 pallet positions (changed on 18 Nov from 4 floor positions), between two columns of the lx 8.81 column line (≥ 0.42 m off the columns, 0.5 m off the FG room's north wall); the racking faces east and the forklift robot works it directly from the forklift aisle (2.4 m from the pallet face to the east edge of the aisle; the F4U-1000 needs 1.8 m for right-angle stacking and its 3.0 m lift reaches the top beam at 2.7 m); about 1.1 m walkway along the inspection room's east wall, opening to the kitting area at the north end. Full-pallet packaging is received at the NW roller door, inspected and brought here; what goes upstairs takes the freight lift"})


# 11-18o（包材北段机器人货架改大件包材托盘货架）
NAMES.update({"大件包材区": "Bulky packaging area"})
NOTES.update({'原包材北段机器人货架（R3 东面、R4 两面，432 箱位）撤掉改放大件包材：一排单面横梁式托盘货架 3 层、3 格共 18 托位，骑在 lx 17.68 柱列上（柱子落在两格之间的空当里），朝西；西边 2.05 m 叉车巷道（lx 15.03–17.08），南头接北主通道。叉车机器人从叉车通道南头沿北主通道西段往东开约 6 m 进巷道，这一段和仓储机器人共用（工作站 3 条车道口、R1–R4 巷道北口都在这里），两家调度要联锁；巷道西边和 3 号工作站车道之间装护栏。这一块东西只有约 5.4 m，中间是柱列，放不下两面货架加两条巷道；货架背面到防静电房西墙约 1.8 m 空着':
    "The north packaging robot racks (R3 east face and both faces of R4, 432 tote slots) are removed for bulky packaging: one single-sided row of beam pallet racking, 3 levels, 3 bays, 18 pallet positions, straddling the lx 17.68 column line (the columns fall in the gaps between bays), facing west; a 2.05 m forklift aisle on its west side (lx 15.03–17.08) opens onto the north main aisle at the south end. The forklift robot leaves the south end of the forklift aisle and runs about 6 m east along the west end of the north main aisle into this aisle; that stretch is shared with the storage robots (the mouths of the 3 workstation lanes and of the R1–R4 aisles are there), so the two dispatch systems must be interlocked; a guard rail separates the aisle from the No. 3 workstation lane. The area is only about 5.4 m wide east–west with the column line in the middle, too narrow for two rack faces and two forklift aisles; the strip behind the racking, about 1.8 m up to the ESD room's west wall, is left empty",
    '叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门 → 横穿北主通道西头 → 原工作站车道这一条（lx 9.27–10.77，1.5 m）往北 → 备料区 → 主通道 → 货梯门前。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口）。北主通道西头这一段仓储机器人也走（R1–R2 巷道北口），两家调度系统要联锁（叉车申请通过时这一段暂停派机器人），要海康、海柔确认；人尽量不走这条。11-18 起叉车还要从这里沿北主通道往东约 6 m 进大件包材区的巷道（lx 15.03–17.08），联锁范围跟着扩到那里':
    'For the forklift robot (F4U-1000) only: FG room east-wall AGV door → across the west end of the north main aisle → north along the strip that was the workstation lane (lx 9.27–10.77, 1.5 m) → kitting area → main aisle → in front of the freight lift. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations). Storage robots also use the west end of the north main aisle (north mouth of the R1–R2 aisle), so the two dispatch systems must be interlocked (no robots sent into that stretch while the forklift has it); to be confirmed with Hikrobot and Hai Robotics. People should avoid this aisle. From 18 Nov the forklift also runs about 6 m east along the north main aisle from here into the bulky-packaging aisle (lx 15.03–17.08), and the interlock zone extends to it'})

# 11-19a（叉车通道放宽到 2.4 m、AGV 门 2.4 m、工作站东移 0.7 m）
NOTES.update({
 "成品单独一间（隔墙到顶，11-18 用户定）：从出货装卸区北边一直到检验区南墙，东墙贴柱子西面砌（lx 8.39，12-16 定；R1 货架的料箱离墙 ≥ 0.5 m）。成品只放这里的托盘货架，机器人货架里不放成品。横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）共 19 格 114 托位，货离墙 0.5 m、离墙上的柱子 0.3 m；西巷道 2.05 m、东巷道 2.05 m（到墙面）（F4U-1000 最小通道 1.8 m），中间 ly 23.5–26.45 一条横通道对着北主通道。门：南墙两条巷道口各一樘快速门通出货装卸区（出货、26栋 成品从西南门进来）；东墙在北主通道西头一樘快速门（AGV 门，宽 2.4 m，ly 24.8–27.2，11-19 往北让开门里的柱子），叉车机器人从这里经叉车通道去货梯门前、整托 / 大件包材区（楼上下来的成品整托走这条）。门都和叉车机器人调度联动、刷卡进人。房里南头是成品待放行区（地面黄线），货架里只放已放行的合格成品；上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人": "Finished goods in a room of its own (partition walls up to the beams, user decision 18 Nov): from the north side of the loading area up to the south wall of incoming inspection; east wall at lx 8.26 (robot-rack totes 0.5 m off it). Finished goods are kept only in this room's pallet racking, never in the robot racking. Beam racking, 3 levels, 3 north–south rows (west row single-sided, middle row back-to-back), 19 bays, 114 pallet positions, goods 0.5 m off walls and 0.3 m off wall columns; west aisle 2.05 m, east aisle 1.98 m (the F4U-1000 needs 1.8 m), with a cross aisle at ly 23.5–26.45 in line with the north main aisle. Doors: a fast door at the south end of each pallet aisle into the loading area (shipping; Bldg 26 finished goods come in through the SW door); a fast door (AGV door, 2.4 m wide, ly 24.8–27.2, moved north on 19 Nov to clear the column just inside it) in the east wall at the west end of the north main aisle, through which the forklift robot uses the forklift aisle to reach the freight lift and the pallet / bulky packaging area (finished-goods pallets from upstairs come this way). All doors are interlocked with the forklift-robot dispatch; staff enter by card. The FG hold area (yellow floor lines) is at the south end inside the room; the racking holds only released, conforming finished goods; put-away, retrieval and truck loading are done by a Hikrobot F4U-1000 stacker forklift robot",
 "原工作站操作区那一条（检验区东边、成品仓北边）：横梁式托盘货架 3 层、南北一排 2 格共 12 托位（11-18 由 4 个落地托位改），放在 lx 8.81 柱列两根柱子之间（离柱 ≥ 0.42 m、离成品仓北墙 0.5 m），货架朝东，叉车机器人在东边叉车通道里直接叉（托盘面到通道东边 3.2 m，F4U-1000 直角堆垛要 1.8 m，举升 3.0 m 够得着最上层 2.7 m）；西边贴检验区东墙留约 1.1 m 人行，北头接备料区。整托包材从西北卷帘门收货、检验后进来，要上楼的走货梯": "The strip that was the workstation area (east of incoming inspection, north of the FG room): beam pallet racking, 3 levels, 2 bays in a north–south row, 12 pallet positions (changed on 18 Nov from 4 floor positions), between two columns of the lx 8.81 column line (≥ 0.42 m off the columns, 0.5 m off the FG room's north wall); the racking faces east and the forklift robot works it directly from the forklift aisle (3.2 m from the pallet face to the east edge of the aisle; the F4U-1000 needs 1.8 m for right-angle stacking and its 3.0 m lift reaches the top beam at 2.7 m); about 1.1 m walkway along the inspection room's east wall, opening to the kitting area at the north end. Full-pallet packaging is received at the NW roller door, inspected and brought here; what goes upstairs takes the freight lift",
 "原包材北段机器人货架（R3 东面、R4 两面，432 箱位）撤掉改放大件包材：一排单面横梁式托盘货架 3 层、3 格共 18 托位，骑在 lx 17.68 柱列上（柱子落在两格之间的空当里），朝西；西边叉车巷道 lx 15.17–17.08（1.91 m；11-19 工作站车道东移 0.7 m 后从 2.05 m 变窄，F4U-1000 最小通道 1.8 m），南头接北主通道。叉车机器人从叉车通道南头沿北主通道西段往东开约 6 m 进巷道，这一段和仓储机器人共用（工作站 3 条车道口、R1–R4 巷道北口都在这里），两家调度要联锁；巷道西边和 2 号工作站车道之间装护栏（车身离巷道边 0.1 m）。巷道北头、货架北边放楼上空箱缓存架（叉车叉北头那托时车尾到 ly 36.8，缓存架从 37.1 起）。这一块东西只有约 4.9 m，中间是柱列，放不下两面货架加两条巷道；货架背面到防静电房西墙约 1.8 m 空着": "The north packaging robot racks (R3 east face and both faces of R4, 432 tote slots) are removed for bulky packaging: one single-sided row of beam pallet racking, 3 levels, 3 bays, 18 pallet positions, straddling the lx 17.68 column line (the columns fall in the gaps between bays), facing west; the forklift aisle on its west side is lx 15.17–17.08 (1.91 m; narrowed from 2.05 m on 19 Nov when the workstation lanes moved 0.7 m east; the F4U-1000 needs 1.8 m) and opens onto the north main aisle at the south end. The forklift robot leaves the south end of the forklift aisle and runs about 6 m east along the west end of the north main aisle into this aisle; that stretch is shared with the storage robots (the mouths of the 3 workstation lanes and of the R1–R4 aisles are there), so the two dispatch systems must be interlocked; a guard rail separates the aisle from the No. 2 workstation lane (robot body 0.1 m from the aisle edge). The upstairs empty-tote buffer rack stands at the north end of the aisle, beyond the racking (the forklift's tail reaches ly 36.8 when it picks the northernmost pallet; the rack starts at ly 37.1). The area is only about 4.9 m wide east–west with the column line in the middle, too narrow for two rack faces and two forklift aisles; the strip behind the racking, about 1.8 m up to the ESD room's west wall, is left empty",
 "叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门（2.4 m）→ 横穿北主通道西头 → lx 9.17–11.57 这一条（2.4 m，11-19「叉车通道要最少2.4m」：西边贴 lx 8.81 柱列的柱面，柱子那里也是 2.4 m；3 台工作站和车道一起东移 0.7 m 让出来）往北 → 备料区 → 主通道 → 货梯门前。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口；护栏在 2.4 m 以外，离机器人车身 0.1 m）。北主通道西头这一段仓储机器人也走（R1–R2 巷道北口），两家调度系统要联锁（叉车申请通过时这一段暂停派机器人），要海康、海柔确认；人尽量不走这条。11-18 起叉车还要从这里沿北主通道往东约 6 m 进大件包材区的巷道（lx 15.17–17.08），联锁范围跟着扩到那里": "For the forklift robot (F4U-1000) only: FG room east-wall AGV door (2.4 m) → across the west end of the north main aisle → north along lx 9.17–11.57 (2.4 m; 19 Nov \"the forklift aisle must be at least 2.4 m\": its west edge is the face of the lx 8.81 column line, so it is 2.4 m clear at the columns too; the 3 workstations and their lanes moved 0.7 m east to make room) → kitting area → main aisle → in front of the freight lift. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations; the barrier is outside the 2.4 m, 0.1 m from the robot bodies). Storage robots also use the west end of the north main aisle (north mouth of the R1–R2 aisle), so the two dispatch systems must be interlocked (no robots sent into that stretch while the forklift has it); to be confirmed with Hikrobot and Hai Robotics. People should avoid this aisle. Since 18 Nov the forklift also runs about 6 m east from here along the north main aisle into the bulky-packaging aisle (lx 15.17–17.08), and the interlock covers that stretch too",
 "11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 12.17、13.37、14.57，11-19 为叉车通道放宽到 2.4 m 一起东移 0.7 m）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.2 m，三张操作台连成一排；东头到化学品间西墙 0.7 m；兼仓库办公，不单设办公桌": "18 Nov \"move the workstation area north\": the 3 workstations now stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 12.17, 13.37, 14.57; moved 0.7 m east on 19 Nov when the forklift aisle was widened to 2.4 m) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting; 1.2 m apart, the three operator tables form one bench; 0.7 m from the east end to the chemical store's west wall; doubles as the warehouse office, no separate desks",
 "工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。去 28栋楼上：料箱放垂直输送机进箱口南边的两个齐套料箱架，再推进垂直输送机（28栋 这台只到 2F）；推车 2 个位（货梯门前留空带西边一个、去 26栋 位南边一个）、整托 2 个位（留空带东边），走货梯。去 26栋：整托 / 推车 2 个位在叉车通道西边、柱子北边，从主通道往西经收货区出西北卷帘门（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼（工作站挪过来以后由 4 个减到 2 个）；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。楼上空箱：28栋2F 用完的空箱从垂直输送机下来，放 2 号站东南、大件包材巷道北头的空箱缓存架（约 16 箱，11-19 工作站东移后挪过去），2 号站先用；用不完的由仓储机器人带到南头空箱回流架、AMR 带回 26栋 注塑机。货梯门前从门口到主通道整条留空，叉车通道从这里往南；主通道 2 m 往东到化学品间西墙，往北拐进电池仓通道（拐弯处净宽 ≥ 2 m），是东北角往西北卷帘门的疏散路线": "Once a work order is released the system first checks that all parts are available, and only then releases kitting; workstation 2 picks the parts per work order, one set per order, tagged with an electronic label / RFID bound to the order number and placed on floor positions by destination; when the line calls for material the whole set is issued. To Bldg 28 upstairs: totes go on the two kit tote racks south of the vertical-conveyor inlet and then into the conveyor (this one stops at 2F only); 2 trolley spots (one west of the clear strip in front of the freight lift, one south of the to-Bldg-26 spots) and 2 pallet spots (east of the clear strip), via the lift. To Bldg 26: 2 pallet / trolley spots west of the forklift aisle, north of the column; out along the main aisle west through receiving and the NW roller door (outside receiving hours), outdoors to the Bldg 26 NW roller door and up the freight lift (down from 4 to 2 spots after the workstations moved here); kit totes are taken by a storage robot to the empty-tote stand at the south end and the AMR brings them on its return trip to the dock on the east side of the Bldg 26 vertical conveyor. Upstairs empties: empties from Bldg 28 2F come down the vertical conveyor to the empty-tote buffer rack south-east of workstation 2, at the north end of the bulky-packaging aisle (about 16 totes; moved there on 19 Nov when the workstations shifted east), used first by station 2; the rest are taken by a storage robot to the empty-tote stand and by the AMR back to the Bldg 26 molding machines. The strip in front of the freight lift is kept clear from the door to the main aisle and the forklift aisle runs south from it; the 2 m main aisle runs east to the chemical store's west wall and turns north into the battery-store aisle (≥ 2 m clear at the turn); it is the escape route from the NE corner to the NW roller door"
})

# 11-19b（26栋 成品托改走 1F 室内连廊）
NOTES.update({
 "AMR 只在南墙这一间里（lx 8.9–17.58，西边是楼梯、东边是电房）：从直连廊西边那条车道进门（门洞 lx 14.16–17.12：南墙现成窗洞拆到地面、往东开到离柱 0.2 m）直走到输送线前放满箱、取空箱，原地掉头从东边那条车道出去，不绕圈；3 台 AMR 各一个充电位，在门洞西边靠南墙、车头朝墙，最西头另有 1 个车位预留。连廊进、出各一条车道，各走各的：回来的车沿西边车道开到南墙门里排队、先到先进，只有 AMR 间里放箱、取空箱、掉头一次一台；平时人和地牛不走连廊；11-19 起 26栋 楼上下来的成品托例外：地牛走连廊东车道进这一间，贴着北墙往西、从北墙检修门出去到南侧通道，地牛按申请按钮，系统让 26栋 北头、连廊、AMR 间东半边的 AMR 先停住、车位上的不出来，等走空了才放行，过完恢复（一托约半分钟到一分钟）。入库输送线贴电房北墙（lx 14.36–24.4、ly 4.12–5.02，上层进满箱、下层回空箱），穿 AMR 间北墙那一段开传递口。实测 AMR 间北墙上有两樘门：西头那樘（lx 9.76–11.12）在仓储机器人充电位后面，封掉；lx 13.43–14.32 那樘留作检修门（11-19 放宽到 lx 13.1–14.35、约 1.25 m，给地牛过；再宽要挪仓储机器人的充电位、待命位）": "AMRs stay inside this south-wall room (lx 8.9–17.58, stair to the west, electrical room to the east): they enter on the west lane of the straight link (opening lx 14.16–17.12: the existing south-wall window cut down to the floor and widened east to 0.2 m from the column), drive straight to the conveyor to drop a full tote and take an empty one, turn on the spot and leave on the east lane, without circling; each of the 3 AMRs has a charging bay west of the opening against the south wall, nose to the wall, with 1 spare bay at the west end. The link has one lane in and one lane out, each running independently: returning AMRs drive up the west lane and queue just inside the south door, first come first served; only the drop / pick / turn spot in the AMR room is one at a time. Normally people and pallet jacks do not use the link; since 19 Nov finished-goods pallets coming down from Bldg 26 upstairs are the exception: the pallet truck comes up the east lane of the link into this room, goes west along the north wall and out through the north-wall service door to the south aisle; the operator presses a request button, the system holds the AMRs at the north end of Bldg 26, in the link and in the east half of the AMR room (and keeps those in their bays), releases the pallet truck once the way is clear and resumes afterwards (about half a minute to a minute per pallet). The inbound conveyor runs along the electrical room's north wall (lx 14.36–24.4, ly 4.12–5.02, full totes on the upper level, empties back on the lower level), with a pass-through opening where it crosses the AMR room's north wall. The as-built drawing shows two doors in the AMR room's north wall: the west one (lx 9.76–11.12) is behind the tote robots' charging bays and is sealed; the one at lx 13.43–14.32 is kept as the service door (widened on 19 Nov to lx 13.1–14.35, about 1.25 m, for the pallet truck; any wider would mean moving the tote robots' charging and standby bays)",
 "货架南头的动线通道：西头接出货装卸区，往东接南主通道一直到东边；北半边是仓储机器人的两条车道，南半边靠 AMR 间北墙是机器人充电位（3 个）和待命位（3 个，跳过 AMR 间检修门）；6 条货架巷道南头都通到这里；11-19 起 26栋 成品托由地牛从 AMR 间检修门出来，沿这里西段（ly 7.6，充电位北边）到出货装卸区，过的时候这一段暂停派仓储机器人": "Circulation aisle at the south end of the racks: the west end joins the shipping area, the east end continues as the south main aisle; the north half carries the tote robots' two lanes, the south half against the AMR room's north wall has the robots' charging bays (3) and standby bays (3, skipping the AMR room's service door); all 6 rack aisles open onto it at their south ends. Since 19 Nov Bldg 26 finished-goods pallets come out of the AMR room's service door by pallet truck and run along the west end of this aisle (ly 7.6, north of the charging bays) to the shipping area; no tote robots are sent onto that stretch while they pass",
 "成品单独一间（隔墙到顶，11-18 用户定）：从出货装卸区北边一直到检验区南墙，东墙贴柱子西面砌（lx 8.39，12-16 定；R1 货架的料箱离墙 ≥ 0.5 m）。成品只放这里的托盘货架，机器人货架里不放成品。横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）共 19 格 114 托位，货离墙 0.5 m、离墙上的柱子 0.3 m；西巷道 2.05 m、东巷道 2.05 m（到墙面）（F4U-1000 最小通道 1.8 m），中间 ly 23.5–26.45 一条横通道对着北主通道。门：南墙两条巷道口各一樘快速门通出货装卸区（出货；26栋 楼上下来的成品托 11-19 起经 1F 室内连廊、AMR 间、南侧通道从这里进来）；东墙在北主通道西头一樘快速门（AGV 门，宽 2.4 m，ly 24.8–27.2，11-19 往北让开门里的柱子），叉车机器人从这里经叉车通道去货梯门前、整托 / 大件包材区（楼上下来的成品整托走这条）。门都和叉车机器人调度联动、刷卡进人。房里南头是成品待放行区（地面黄线），货架里只放已放行的合格成品；上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人": "Finished goods in a room of its own (partition walls up to the beams, user decision 18 Nov): from the north side of the loading area up to the south wall of incoming inspection; east wall at lx 8.26 (robot-rack totes 0.5 m off it). Finished goods are kept only in this room's pallet racking, never in the robot racking. Beam racking, 3 levels, 3 north–south rows (west row single-sided, middle row back-to-back), 19 bays, 114 pallet positions, goods 0.5 m off walls and 0.3 m off wall columns; west aisle 2.05 m, east aisle 1.98 m (the F4U-1000 needs 1.8 m), with a cross aisle at ly 23.5–26.45 in line with the north main aisle. Doors: a fast door at the south end of each pallet aisle into the loading area (shipping; since 19 Nov finished-goods pallets from Bldg 26 upstairs come in here via the 1F indoor link, the AMR room and the south aisle); a fast door (AGV door, 2.4 m wide, ly 24.8–27.2, moved north on 19 Nov to clear the column just inside it) in the east wall at the west end of the north main aisle, through which the forklift robot uses the forklift aisle to reach the freight lift and the pallet / bulky packaging area (finished-goods pallets from upstairs come this way). All doors are interlocked with the forklift-robot dispatch; staff enter by card. The FG hold area (yellow floor lines) is at the south end inside the room; the racking holds only released, conforming finished goods; put-away, retrieval and truck loading are done by a Hikrobot F4U-1000 stacker forklift robot",
 "封箱机接在包装台北头，封好的箱子过 FQC，合格的在这里码托、缠膜（码垛位 2 个，人工码，配升降台；转盘式缠膜机 1 台）。成品码托缠膜后，地牛经西墙北头的门、电梯厅进货梯下 1F，走 1F 室内连廊东车道进 28栋 AMR 间、出北墙检修门、沿南侧通道到成品仓（11-19 改走连廊，过的时候系统让开机器人）。量小先人工码，每天多少箱、几种箱型出来以后再定要不要协作码垛机器人": "A carton sealer sits at the north end of each packing bench; sealed cartons pass FQC, and accepted ones are palletized and wrapped here (2 palletizing positions, manual with lift tables; 1 turntable stretch wrapper). Once palletized and wrapped, a pallet truck takes them through the door at the north end of the west wall and the lift lobby into the freight lift down to 1F, then along the east lane of the 1F indoor link into the Bldg 28 AMR room, out through its north-wall service door and along the south aisle to the FG room (indoor route since 19 Nov; the system holds the robots while it passes). Volumes are small, so palletizing is manual for now; whether a collaborative palletizing robot is worth it will be decided once daily carton counts and carton types are known"
})


# 11-19c（ACR 充电位挪到叉车通道西边、叉车通道和工作站车道东移 1.33 m、大件包材北货架朝东、化学品间西墙东移）
NAMES.update({
 "ACR 充电区": "ACR charging area"
})
NOTES.update({
 "货架南头的动线通道：西头接出货装卸区，往东接南主通道一直到东边；北半边是仓储机器人的两条车道，南半边靠 AMR 间北墙是仓储机器人待命位（检修门东边 3 个；11-19c 充电位挪到北边叉车通道西边，西边原来 3 个充电位空出来）；6 条货架巷道南头都通到这里；11-19 起 26栋 成品托由地牛从 AMR 间检修门出来，沿这里西段（ly 7.6）到出货装卸区，过的时候这一段暂停派仓储机器人": "Circulation aisle at the south end of the racks: the west end joins the shipping area, the east end continues as the south main aisle; the north half carries the tote robots' two lanes, the south half against the AMR room's north wall has the tote robots' standby bays (3 east of the service door; on 19 Nov the charging bays moved north beside the forklift aisle, so the 3 former charging bays to the west are now free); all 6 rack aisles open onto it at their south ends. Since 19 Nov Bldg 26 finished-goods pallets come out of the AMR room's service door by pallet truck and run along the west end of this aisle (ly 7.6) to the shipping area; no tote robots are sent onto that stretch while they pass",
 "原工作站操作区那一条（检验区东边、成品仓北边）：横梁式托盘货架 3 层、南北一排 2 格共 12 托位（11-18 由 4 个落地托位改），放在 lx 8.81 柱列两根柱子之间（离柱 ≥ 0.42 m、离成品仓北墙 0.5 m），货架朝东，叉车机器人在东边叉车通道里直接叉（托盘面到通道东边 4.55 m，11-19c 通道东移后这一段西半边 lx 9.17–10.5 也归叉车；F4U-1000 直角堆垛要 1.8 m，举升 3.0 m 够得着最上层 2.7 m）；西边贴检验区东墙留约 1.1 m 人行，北头接备料区。整托包材从西北卷帘门收货、检验后进来，要上楼的走货梯": "The strip that was the workstation area (east of incoming inspection, north of the FG room): beam pallet racking, 3 levels, 2 bays in a north–south row, 12 pallet positions (changed on 18 Nov from 4 floor positions), between two columns of the lx 8.81 column line (≥ 0.42 m off the columns, 0.5 m off the FG room's north wall); the racking faces east and the forklift robot works it directly from the forklift aisle (4.55 m from the pallet face to the east edge of the aisle; since the forklift aisle moved east on 19 Nov the west half of this stretch, lx 9.17–10.5, also belongs to the forklift; the F4U-1000 needs 1.8 m for right-angle stacking and its 3.0 m lift reaches the top beam at 2.7 m); about 1.1 m walkway along the inspection room's east wall, opening to the kitting area at the north end. Full-pallet packaging is received at the NW roller door, inspected and brought here; what goes upstairs takes the freight lift",
 "原包材北段机器人货架（R3 东面、R4 两面，432 箱位）撤掉改放大件包材：一排单面横梁式托盘货架 3 层、3 格共 18 托位，骑在 lx 17.68 柱列上（柱子落在两格之间的空当里），朝东；东边叉车巷道 lx 18.28–20.09（1.81 m，到防静电房西墙；F4U-1000 最小通道 1.8 m，正好够，要海康按实际托盘确认），南头接北主通道。11-19c 叉车通道和工作站车道东移 1.33 m 以后，货架西边原来那条巷道成了 2 号工作站车道，所以货架掉头朝东。叉车机器人从叉车通道南头沿北主通道往东开约 8 m 进巷道，这一段和仓储机器人共用（工作站 3 条车道口、R1–R4 巷道北口、防静电房西门口都在这里），两家调度要联锁；货架背面和 2 号工作站车道之间装护栏。巷道北头是化学品间南墙（ly 37.9）。这一块东西只有约 3.6 m，中间是柱列，放不下两面货架加两条巷道": "The north packaging robot racks (R3 east face and both faces of R4, 432 tote slots) are removed for bulky packaging: one single-sided row of beam pallet racking, 3 levels, 3 bays, 18 pallet positions, straddling the lx 17.68 column line (the columns fall in the gaps between bays), facing east; the forklift aisle on its east side is lx 18.28–20.09 (1.81 m, up to the ESD room's west wall; the F4U-1000 needs 1.8 m, so it just fits — Hikrobot to confirm with the actual pallets) and opens onto the north main aisle at the south end. On 19 Nov the forklift aisle and the workstation lanes moved 1.33 m east, the aisle on the west side of the racking became the No. 2 workstation lane, so the racking was turned to face east. The forklift robot leaves the south end of the forklift aisle and runs about 8 m east along the north main aisle into this aisle; that stretch is shared with the storage robots (the mouths of the 3 workstation lanes, of the R1–R4 aisles and the ESD room's west door are there), so the two dispatch systems must be interlocked; a guard rail separates the back of the racking from the No. 2 workstation lane. The north end of the aisle is the chemical store's south wall (ly 37.9). The area is only about 3.6 m wide east–west with the column line in the middle, too narrow for two rack faces and two forklift aisles",
 "叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门（2.4 m）→ 横穿北主通道西头 → lx 10.5–12.9 这一条（2.4 m，11-19「叉车通道要最少2.4m」）往北 → 备料区 → 主通道 → 货梯门前。11-19c ACR 充电位放进原通道西半边，通道和 3 条工作站车道一起东移 1.33 m；ly 31.0 以北原通道西半边（lx 9.17–10.5）仍归叉车，叉整托 / 大件包材区货架。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口；护栏在 2.4 m 以外，离机器人车身 0.1 m）。南段（ly 27.2–31.0）仓储机器人去充电位也走：从北主通道拐进来、在本位正东转向开进去，充完倒出来，和北主通道西头一样两家调度要联锁（叉车申请通过时这一段暂停派机器人），要海康、海柔确认；人尽量不走这条。叉车还要从这里沿北主通道往东约 8 m 进大件包材区货架东边的巷道（lx 18.28–20.09），联锁范围跟着扩到那里": "For the forklift robot (F4U-1000) only: FG room east-wall AGV door (2.4 m) → across the west end of the north main aisle → north along lx 10.5–12.9 (2.4 m; 19 Nov \"the forklift aisle must be at least 2.4 m\") → kitting area → main aisle → in front of the freight lift. On 19 Nov the storage-robot chargers took the west half of the old aisle, and the aisle moved 1.33 m east together with the 3 workstation lanes; north of ly 31.0 the west half of the old aisle (lx 9.17–10.5) still belongs to the forklift, which works the pallet / bulky-packaging racking from it. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations; the barrier is outside the 2.4 m, 0.1 m from the robot bodies). Storage robots also use the south stretch (ly 27.2–31.0) to reach their chargers: they turn in from the north main aisle, turn west opposite their bay and drive in, and back out when charged; like the west end of the north main aisle, the two dispatch systems must be interlocked (no robots sent into that stretch while the forklift has it); to be confirmed with Hikrobot and Hai Robotics. People should avoid this aisle. The forklift also runs about 8 m east from here along the north main aisle into the aisle on the east side of the bulky-packaging racking (lx 18.28–20.09), and the interlock covers that stretch too",
 "11-19c 用户截图「ACR机器人全在这里充电」：仓储机器人 3 个充电位全放这里（原来在南侧通道靠 AMR 间北墙）。车头朝西，充电桩贴成品仓东墙，放在 lx 8.81 柱列两根柱子之间；三个位南北一排、间距 1.2 m（ly 27.95 / 29.15 / 30.35），最北一个离柱 0.34 m。机器人从北主通道拐进叉车通道南段，在本位正东转向朝西开进去，充完倒出来；离工作站车道口近。待命位还在南侧通道": "19 Nov (user screenshot: \"all ACR robots charge here\"): all 3 storage-robot charging bays are here (they used to be in the south aisle against the AMR room's north wall). The robots park nose west, with the chargers against the FG room's east wall between two columns of the lx 8.81 column line; the three bays are in a north–south row 1.2 m apart (ly 27.95 / 29.15 / 30.35), the northern one 0.34 m from the column. A robot turns in from the north main aisle into the south stretch of the forklift aisle, turns west opposite its bay, drives in, and backs out when charged; close to the mouths of the workstation lanes. The standby bays stay in the south aisle",
 "11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 13.5、14.7、15.9；11-19 为叉车通道放宽到 2.4 m 东移 0.7 m，11-19c 为 ACR 充电位再东移 1.33 m）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.2 m，三张操作台连成一排；东头贴化学品间西墙（11-19c 化学品间西墙东移到 lx 16.6）；兼仓库办公，不单设办公桌": "18 Nov \"move the workstation area north\": the 3 workstations now stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 13.5, 14.7, 15.9; moved 0.7 m east on 19 Nov when the forklift aisle was widened to 2.4 m, and another 1.33 m east later that day for the storage-robot chargers) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting; 1.2 m apart, the three operator tables form one bench; the east end is against the chemical store's west wall (moved east to lx 16.6 on 19 Nov); doubles as the warehouse office, no separate desks",
 "工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。去 28栋楼上：料箱放垂直输送机进箱口南边的两个齐套料箱架，再推进垂直输送机（28栋 这台只到 2F）；推车 2 个位（货梯门前留空带西边一个、去 26栋 位南边一个）、整托 2 个位（留空带东边），走货梯。去 26栋：整托 / 推车 2 个位在叉车通道西边、柱子北边，从主通道往西经收货区出西北卷帘门（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼（工作站挪过来以后由 4 个减到 2 个）；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。楼上空箱：28栋2F 用完的空箱从垂直输送机下来，放主通道北边、整托齐套位东边的空箱缓存架（约 16 箱，11-19c 工作站车道东移后从大件包材巷道北头挪过来），2 号站先用；用不完的由仓储机器人带到南头空箱回流架、AMR 带回 26栋 注塑机。货梯门前从门口到主通道整条留空，叉车通道从这里往南；主通道 2 m 往东到化学品间西墙，往北拐进电池仓通道（拐弯处净宽 ≥ 2 m），是东北角往西北卷帘门的疏散路线": "Once a work order is released the system first checks that all parts are available, and only then releases kitting; workstation 2 picks the parts per work order, one set per order, tagged with an electronic label / RFID bound to the order number and placed on floor positions by destination; when the line calls for material the whole set is issued. To Bldg 28 upstairs: totes go on the two kit tote racks south of the vertical-conveyor inlet and then into the conveyor (this one stops at 2F only); 2 trolley spots (one west of the clear strip in front of the freight lift, one south of the to-Bldg-26 spots) and 2 pallet spots (east of the clear strip), via the lift. To Bldg 26: 2 pallet / trolley spots west of the forklift aisle, north of the column; out along the main aisle west through receiving and the NW roller door (outside receiving hours), outdoors to the Bldg 26 NW roller door and up the freight lift (down from 4 to 2 spots after the workstations moved here); kit totes are taken by a storage robot to the empty-tote stand at the south end and the AMR brings them on its return trip to the dock on the east side of the Bldg 26 vertical conveyor. Upstairs empties: empties from Bldg 28 2F come down the vertical conveyor to the empty-tote buffer rack on the north side of the main aisle, east of the pallet kit spots (about 16 totes; moved there from the north end of the bulky-packaging aisle on 19 Nov when the workstation lanes shifted east), used first by station 2; the rest are taken by a storage robot to the empty-tote stand and by the AMR back to the Bldg 26 molding machines. The strip in front of the freight lift is kept clear from the door to the main aisle and the forklift aisle runs south from it; the 2 m main aisle runs east to the chemical store's west wall and turns north into the battery-store aisle (≥ 2 m clear at the turn); it is the escape route from the NE corner to the NW roller door",
 "胶水、处理剂等化学品（金蝶在库约 50 个料号，几乎都是胶）。11-18 按 15 ㎡ 重定，下午挪到包材北段货架北头和电池仓通道之间：南墙 ly 37.9、北墙靠电池仓通道，西墙 lx 16.6，东墙借防静电房西墙；西北角切掉一块给主通道拐进电池仓通道，L 形约 15.1 ㎡（11-19c 工作站车道东移，西墙从 15.9 东移、南墙从 38.5 往南补面积，房里有 lx 17.68 那根柱子）；南边是大件包材托盘货架北头（离南墙约 1.3 m）。防火隔墙围起来，常闭甲级防火门开北墙对着电池仓通道，门口做挡液坎；机械排风走风管接到外墙；里面放防爆柜 / 化学品柜和防漏托盘。洗眼器在门外西边，接洗手间的水约 2 m。易燃的能放多少要等 SDS，量大的甲类要放楼外独立小仓": "Glues, primers and other chemicals (about 50 part numbers in stock in Kingdee, almost all glues). Sized to 15 m² on 18 Nov and moved the same afternoon to sit between the north end of the north packaging racks and the battery-store aisle: south wall at ly 37.9, north side on the battery-store aisle, west wall at lx 16.6, east wall shared with the ESD room; the NW corner is cut away so the main aisle can turn into the battery-store aisle, giving an L-shaped room of about 15.1 m² (on 19 Nov the workstation lanes moved east, so the west wall moved east from 15.9 and the south wall moved south from 38.5 to keep the area; one column of the lx 17.68 line stands inside); to the south is the north end of the bulky-packaging pallet racking (about 1.3 m from the south wall). Enclosed by fire-rated partitions, a normally closed class-A fire door in the north wall facing the battery-store aisle with a spill sill; mechanical exhaust ducted to the outside wall; explosion-proof / chemical cabinets and spill pallets inside. Eyewash outside the door on its west side, about 2 m from the restroom water supply. How much flammable material may be kept depends on the SDS; large quantities of class-A material must go to a separate small store outside the building"
})


# 11-19f（大件包材北货架西移 0.64 m、东边巷道 2.4 m、工作站车道间距 1.17 m）
NOTES.update({
 "原包材北段机器人货架（R3 东面、R4 两面，432 箱位）撤掉改放大件包材：一排单面横梁式托盘货架 3 层、3 格共 18 托位（lx 16.44–17.64，lx 17.68 柱列的柱子落在两格之间），朝东；东边叉车巷道 lx 17.64–20.04（到防静电房西墙面 2.4 m；柱子那一处凸出货架面，净宽约 2.0 m），南头接北主通道。11-19c 叉车通道和工作站车道东移 1.33 m 以后，货架西边原来那条巷道成了 2 号工作站车道，所以货架掉头朝东；11-19f 用户「把里面那条过道加到2.4」，货架往西挪 0.64 m（工作站车道间距改 1.17 m 让出 0.06 m），巷道从 1.76 m 放到 2.4 m。叉车机器人从叉车通道南头沿北主通道往东开约 8 m 进巷道，这一段和仓储机器人共用（工作站 3 条车道口、R1–R4 巷道北口、防静电房西门口都在这里），两家调度要联锁；货架背面和 2 号工作站车道之间装护栏。巷道北头是化学品间南墙（ly 37.9）。这一块东西只有约 3.6 m，中间是柱列，放不下两面货架加两条巷道": "The north packaging robot racks (R3 east face and both faces of R4, 432 tote slots) are removed for bulky packaging: one single-sided row of beam pallet racking, 3 levels, 3 bays, 18 pallet positions (lx 16.44–17.64; the columns of the lx 17.68 line fall in the gaps between bays), facing east; the forklift aisle on its east side is lx 17.64–20.04 (2.4 m to the face of the ESD room's west wall; about 2.0 m clear where the column sticks out past the rack face) and opens onto the north main aisle at the south end. On 19 Nov the forklift aisle and the workstation lanes moved 1.33 m east and the aisle on the west side of the racking became the No. 2 workstation lane, so the racking was turned to face east; later that day (user: \"widen that inner aisle to 2.4\") the racking moved 0.64 m west (the workstation lanes were set 1.17 m apart to free 0.06 m) and the aisle went from 1.76 m to 2.4 m. The forklift robot leaves the south end of the forklift aisle and runs about 8 m east along the north main aisle into this aisle; that stretch is shared with the storage robots (the mouths of the 3 workstation lanes, of the R1–R4 aisles and the ESD room's west door are there), so the two dispatch systems must be interlocked; a guard rail separates the back of the racking from the No. 2 workstation lane. The north end of the aisle is the chemical store's south wall (ly 37.9). The area is only about 3.6 m wide east–west with the column line in the middle, too narrow for two rack faces and two forklift aisles",
 "叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门（2.4 m）→ 横穿北主通道西头 → lx 10.5–12.9 这一条（2.4 m，11-19「叉车通道要最少2.4m」）往北 → 备料区 → 主通道 → 货梯门前。11-19c ACR 充电位放进原通道西半边，通道和 3 条工作站车道一起东移 1.33 m；ly 31.0 以北原通道西半边（lx 9.17–10.5）仍归叉车，叉整托 / 大件包材区货架。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口；护栏在 2.4 m 以外，离机器人车身 0.1 m）。南段（ly 27.2–31.0）仓储机器人去充电位也走：从北主通道拐进来、在本位正东转向开进去，充完倒出来，和北主通道西头一样两家调度要联锁（叉车申请通过时这一段暂停派机器人），要海康、海柔确认；人尽量不走这条。叉车还要从这里沿北主通道往东约 7 m 进大件包材区货架东边的巷道（lx 17.64–20.04，2.4 m），联锁范围跟着扩到那里": "For the forklift robot (F4U-1000) only: FG room east-wall AGV door (2.4 m) → across the west end of the north main aisle → north along lx 10.5–12.9 (2.4 m; 19 Nov \"the forklift aisle must be at least 2.4 m\") → kitting area → main aisle → in front of the freight lift. On 19 Nov the storage-robot chargers took the west half of the old aisle, and the aisle moved 1.33 m east together with the 3 workstation lanes; north of ly 31.0 the west half of the old aisle (lx 9.17–10.5) still belongs to the forklift, which works the pallet / bulky-packaging racking from it. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations; the barrier is outside the 2.4 m, 0.1 m from the robot bodies). Storage robots also use the south stretch (ly 27.2–31.0) to reach their chargers: they turn in from the north main aisle, turn west opposite their bay and drive in, and back out when charged; like the west end of the north main aisle, the two dispatch systems must be interlocked (no robots sent into that stretch while the forklift has it); to be confirmed with Hikrobot and Hai Robotics. People should avoid this aisle. The forklift also runs about 7 m east from here along the north main aisle into the aisle on the east side of the bulky-packaging racking (lx 17.64–20.04, 2.4 m), and the interlock covers that stretch too",
 "11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 13.5、14.67、15.84；11-19 为叉车通道放宽到 2.4 m 东移 0.7 m，11-19c 为 ACR 充电位再东移 1.33 m，11-19f 为大件包材巷道放到 2.4 m 车道间距改 1.17 m）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.17 m（车身之间 0.17 m），三张操作台连成一排；东头贴化学品间西墙（11-19c 化学品间西墙东移到 lx 16.6）；兼仓库办公，不单设办公桌": "18 Nov \"move the workstation area north\": the 3 workstations now stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 13.5, 14.67, 15.84; moved 0.7 m east on 19 Nov when the forklift aisle was widened to 2.4 m, another 1.33 m east later that day for the storage-robot chargers, and set 1.17 m apart so the bulky-packaging aisle could be 2.4 m) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting; 1.17 m apart (0.17 m between robot bodies), the three operator tables form one bench; the east end is against the chemical store's west wall (moved east to lx 16.6 on 19 Nov); doubles as the warehouse office, no separate desks"
})

NAMES.update({"化学品仓": "Chemical store", "化学品仓（楼外）": "Chemical store (outbuilding)"})   # 11-19g 化学品仓搬到楼外东南角小房
NOTES.update({   # 11-19g 化学品仓搬到楼外以后改过的说明
    '原包材北段机器人货架（R3 东面、R4 两面，432 箱位）撤掉改放大件包材：一排单面横梁式托盘货架 3 层、3 格共 18 托位（lx 16.44–17.64，lx 17.68 柱列的柱子落在两格之间），朝东；东边叉车巷道 lx 17.64–20.04（到防静电房西墙面 2.4 m；柱子那一处凸出货架面，净宽约 2.0 m），南头接北主通道。11-19c 叉车通道和工作站车道东移 1.33 m 以后，货架西边原来那条巷道成了 2 号工作站车道，所以货架掉头朝东；11-19f 用户「把里面那条过道加到2.4」，货架往西挪 0.64 m（工作站车道间距改 1.17 m 让出 0.06 m），巷道从 1.76 m 放到 2.4 m。叉车机器人从叉车通道南头沿北主通道往东开约 8 m 进巷道，这一段和仓储机器人共用（工作站 3 条车道口、R1–R4 巷道北口、防静电房西门口都在这里），两家调度要联锁；货架背面和 2 号工作站车道之间装护栏。巷道北头原来是化学品间南墙，11-19g 化学品间搬到楼外以后打通到主通道（ly 40.6），叉车也能从北边主通道进出这条巷道（经备料区、走工作站操作员背后，要和备料错开时段）。货架北头再往北放不下一格（ly 38.07 有柱子，北边紧接主通道），这一块留作通道。这一块东西只有约 3.6 m，中间是柱列，放不下两面货架加两条巷道':
        'The north packaging robot racks (R3 east face and both faces of R4, 432 tote slots) are removed for bulky packaging: one single-sided row of beam pallet racking, 3 levels, 3 bays, 18 pallet positions (lx 16.44–17.64; the columns of the lx 17.68 line fall in the gaps between bays), facing east; the forklift aisle on its east side is lx 17.64–20.04 (2.4 m to the face of the ESD room\'s west wall; about 2.0 m clear where the column sticks out past the rack face) and opens onto the north main aisle at the south end. On 19 Nov the forklift aisle and the workstation lanes moved 1.33 m east and the aisle on the west side of the racking became the No. 2 workstation lane, so the racking was turned to face east; later that day (user: "widen that inner aisle to 2.4") the racking moved 0.64 m west (the workstation lanes were set 1.17 m apart to free 0.06 m) and the aisle went from 1.76 m to 2.4 m. The forklift robot leaves the south end of the forklift aisle and runs about 8 m east along the north main aisle into this aisle; that stretch is shared with the storage robots (the mouths of the 3 workstation lanes, of the R1–R4 aisles and the ESD room\'s west door are there), so the two dispatch systems must be interlocked; a guard rail separates the back of the racking from the No. 2 workstation lane. The north end of the aisle used to be the chemical store\'s south wall; since the chemical store moved out of the building (19 Nov) the aisle runs through to the main aisle (ly 40.6), so the forklift can also enter from the main aisle on the north (through the kitting area, behind the workstation operators; keep it clear of kitting times). There is no room for another bay north of the racking (a column at ly 38.07, then the main aisle), so that patch is kept as circulation. The area is only about 3.6 m wide east–west with the column line in the middle, too narrow for two rack faces and two forklift aisles',
    '11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 13.5、14.67、15.84；11-19 为叉车通道放宽到 2.4 m 东移 0.7 m，11-19c 为 ACR 充电位再东移 1.33 m，11-19f 为大件包材巷道放到 2.4 m 车道间距改 1.17 m）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.17 m（车身之间 0.17 m），三张操作台连成一排；东头接大件包材区（11-19g 化学品间搬到楼外）；兼仓库办公，不单设办公桌':
        '18 Nov "move the workstation area north": the 3 workstations now stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 13.5, 14.67, 15.84; moved 0.7 m east on 19 Nov when the forklift aisle was widened to 2.4 m, another 1.33 m east later that day for the storage-robot chargers, and set 1.17 m apart so the bulky-packaging aisle could be 2.4 m) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting; 1.17 m apart (0.17 m between robot bodies), the three operator tables form one bench; the east end meets the bulky-packaging area (the chemical store moved out of the building on 19 Nov); doubles as the warehouse office, no separate desks',
    '工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。去 28栋楼上：料箱放垂直输送机进箱口南边的两个齐套料箱架，再推进垂直输送机（28栋 这台只到 2F）；推车 2 个位（货梯门前留空带西边一个、去 26栋 位南边一个）、整托 2 个位（留空带东边），走货梯。去 26栋：整托 / 推车 2 个位在叉车通道西边、柱子北边，从主通道往西经收货区出西北卷帘门（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼（工作站挪过来以后由 4 个减到 2 个）；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。楼上空箱：28栋2F 用完的空箱从垂直输送机下来，放主通道北边、整托齐套位东边的空箱缓存架（约 16 箱，11-19c 工作站车道东移后从大件包材巷道北头挪过来），2 号站先用；用不完的由仓储机器人带到南头空箱回流架、AMR 带回 26栋 注塑机。货梯门前从门口到主通道整条留空，叉车通道从这里往南；主通道 2 m 一直往东接电池仓通道（11-19g 化学品间搬到楼外，不再拐弯），是东北角往西北卷帘门的疏散路线':
        'Once a work order is released the system first checks that all parts are available, and only then releases kitting; workstation 2 picks the parts per work order, one set per order, tagged with an electronic label / RFID bound to the order number and placed on floor positions by destination; when the line calls for material the whole set is issued. To Bldg 28 upstairs: totes go on the two kit tote racks south of the vertical-conveyor inlet and then into the conveyor (this one stops at 2F only); 2 trolley spots (one west of the clear strip in front of the freight lift, one south of the to-Bldg-26 spots) and 2 pallet spots (east of the clear strip), via the lift. To Bldg 26: 2 pallet / trolley spots west of the forklift aisle, north of the column; out along the main aisle west through receiving and the NW roller door (outside receiving hours), outdoors to the Bldg 26 NW roller door and up the freight lift (down from 4 to 2 spots after the workstations moved here); kit totes are taken by a storage robot to the empty-tote stand at the south end and the AMR brings them on its return trip to the dock on the east side of the Bldg 26 vertical conveyor. Upstairs empties: empties from Bldg 28 2F come down the vertical conveyor to the empty-tote buffer rack on the north side of the main aisle, east of the pallet kit spots (about 16 totes; moved there from the north end of the bulky-packaging aisle on 19 Nov when the workstation lanes shifted east), used first by station 2; the rest are taken by a storage robot to the empty-tote stand and by the AMR back to the Bldg 26 molding machines. The strip in front of the freight lift is kept clear from the door to the main aisle and the forklift aisle runs south from it; the 2 m main aisle runs straight east into the battery-store aisle (no turn since the chemical store moved out of the building on 19 Nov); it is the escape route from the NE corner to the NW roller door',
    '楼东南角外、贴东院墙的现有小房（北间，原顶 4.6 m），净约 3.9 × 3.9 m、15.1 ㎡，西墙离 28栋东墙 1.6 m，和楼里其他区域完全分开；西墙现成的 1.8 m 门洞装常闭甲级防火门，门口挡液坎；里面放防爆柜 / 化学品柜和防漏托盘，做机械排风、防爆灯；洗眼器装在门外北边，水从 26栋 室外厕所接，约 15 m。两栋之间被连廊隔开，进出从 26栋 东边那条通道（约 2.5 m 宽）绕过来，用地牛 / 手推车。易燃品存量等 SDS 和消防设计确认':
        'The existing small outbuilding outside the SE corner, against the east yard wall (north room, original ceiling 4.6 m): about 3.9 × 3.9 m clear, 15.1 m², its west wall 1.6 m from the east wall of Bldg 28, fully separate from the other areas; a self-closing class-A fire door in the existing 1.8 m opening in the west wall, with a spill kerb; flammable-storage / chemical cabinets and spill pallets inside, mechanical exhaust and explosion-proof lighting; eyewash outside, north of the door, about 15 m of pipe from the Bldg 26 outdoor toilets. The link cuts the yard between the two buildings, so goods come round the east side of Bldg 26 (a path about 2.5 m wide) by pallet truck / hand cart. Flammable quantities await the SDS and the fire design',
})


NAMES.update({"模具区": "Mold area", "装配式可拆装隔墙（岩棉夹芯板）": "Demountable modular partition (rock-wool panel)"})   # 11-19 26栋2F
NOTES.update({   # 11-19 26栋2F 冲磁房、排废房装配式可拆装隔墙；排废房（北）改模具区
    '图上写「冲磁房」。隔墙做装配式可拆装（岩棉夹芯板，不燃芯材，有耐火检测报告），不砌砖；电源从吊顶 / 墙面明线单独一路、接地，产线调整时可整间拆下重装；门口挂「心脏起搏器佩戴者禁止入内」；充磁机离钢面墙板至少多远由设备厂家确认。拆装、搬位置按变更控制走（评估、更新布局图、设备重新确认、留记录）':
        "Labelled 'magnetising room' on the drawing. Demountable modular partitions (rock-wool sandwich panels, non-combustible core, with a fire-test report) instead of masonry; power from the ceiling / surface-run conduit on its own circuit, earthed, so the whole room can be taken down and re-erected when the lines change; 'No entry with a cardiac pacemaker' sign at the door; the minimum distance from the magnetiser to steel-faced panels to be confirmed by the equipment supplier. Dismantling or relocating goes through change control (assessment, updated layout drawing, equipment re-qualification, records)",
    '裁切、激光的排废 / 排烟。隔墙做装配式可拆装（岩棉夹芯板，不燃芯材），接缝、墙脚、顶部密封，保持负压，烟尘不漏进车间；排风口在东外墙、位置固定（写进环评 / 排污登记的话挪了要办变更），所以房子定在这里不挪，只做到能拆装':
        'Exhaust / fume extraction for cutting and laser. Demountable modular partitions (rock-wool sandwich panels, non-combustible core) with sealed joints, base and head, so the room stays under negative pressure and fumes do not leak into the workshop; the exhaust outlet is in the east outer wall and fixed (if it is in the EIA / discharge registration, moving it needs a change filing), so the room stays here and is only made demountable',
    '装修图上这间标的是「排废房」，标错了（11-19 更正）：改作模具区，存放模具；墙、门照图（普通隔墙）':
        "Labelled 'exhaust room' on the contractor's drawing by mistake (corrected 19 Nov): used as the mold area for storing molds; walls and door as drawn (ordinary partitions)",
    '东墙边北头那间装修图上标「排废房」（37 ㎡），标错了，实际是模具区；排废房只有南边那间（16 ㎡）。':
        "The north room on the east wall is labelled 'exhaust room' (37 m²) on the contractor's drawing by mistake; it is the mold area. The only exhaust room is the south one (16 m²).",
    '冲磁房、排废房的隔墙做装配式可拆装（岩棉夹芯板，图上蓝色的墙），不砌砖：冲磁房产线调整时可整间拆走重装；排废房排风口在东外墙、位置固定，只做到能拆装。拆装、搬位置按 ISO 13485 变更控制走（评估、更新布局图、设备重新确认、留记录）。':
        "The magnetising room and the exhaust room get demountable modular partitions (rock-wool sandwich panels, blue walls on the plan) instead of masonry: the magnetising room can be taken down and re-erected elsewhere when the lines change; the exhaust room's outlet is fixed in the east outer wall, so it is only made demountable. Dismantling or relocating goes through ISO 13485 change control (assessment, updated layout drawing, equipment re-qualification, records).",
})


NAMES.update({"返工区": "Rework area", "返工台": "Rework bench", "待返工架": "Awaiting-rework rack", "返工后待检架": "Reworked, awaiting inspection rack"})   # 11-19
NOTES.update({   # 11-19 楼上组装车间返工区
    '车间（西）北头、线 3 / 线 4 北端以北（离线头 1.2 m），车间（西）、车间（中）的组装线共用；不合格品区在车间（中）东北角。按 ISO 13485 8.3.4 加的返工区：不合格品经品质评审判返工后在这里按返工作业文件返工；一张返工台，「待返工」「返工后待检」两个料架分开放、挂状态牌；返工后重新检验合格才能回线或进 FQC，不直接入库。地面黄线划区，不砌墙；装修图上没有，位置、大小（按一张台估）待生产、品质确认':
        "North end of the west workshop, north of lines 3 / 4 (1.2 m from the line ends), shared by the assembly lines of the west and middle workshops; the nonconforming zone is in the NE corner of the middle workshop. Rework area added per ISO 13485 8.3.4: product that Quality has dispositioned for rework is reworked here to the rework instruction; one rework bench, separate 'awaiting rework' and 'reworked, awaiting inspection' racks with status signs; reworked product must pass re-inspection before going back to the line or to FQC, never straight to stock. Yellow floor lines, no walls; not on the contractor's drawing, position and size (one bench) to be confirmed by Production and Quality",
    '中跨南头、不合格品区北边，无尘区内；返工台、料架防静电。按 ISO 13485 8.3.4 加的返工区：不合格品经品质评审判返工后在这里按返工作业文件返工；一张返工台，「待返工」「返工后待检」两个料架分开放、挂状态牌；返工后重新检验合格才能回线或进 FQC，不直接入库。地面黄线划区，不砌墙；装修图上没有，位置、大小（按一张台估）待生产、品质确认':
        "South end of the middle bay, north of the nonconforming zone, inside the cleanroom; ESD-safe bench and racks. Rework area added per ISO 13485 8.3.4: product that Quality has dispositioned for rework is reworked here to the rework instruction; one rework bench, separate 'awaiting rework' and 'reworked, awaiting inspection' racks with status signs; reworked product must pass re-inspection before going back to the line or to FQC, never straight to stock. Yellow floor lines, no walls; not on the contractor's drawing, position and size (one bench) to be confirmed by Production and Quality",
    '车间东南角、不合格品区北边，无尘区内；返工台、料架防静电。按 ISO 13485 8.3.4 加的返工区：不合格品经品质评审判返工后在这里按返工作业文件返工；一张返工台，「待返工」「返工后待检」两个料架分开放、挂状态牌；返工后重新检验合格才能回线或进 FQC，不直接入库。地面黄线划区，不砌墙；装修图上没有，位置、大小（按一张台估）待生产、品质确认':
        "SE corner of the workshop, north of the nonconforming zone, inside the cleanroom; ESD-safe bench and racks. Rework area added per ISO 13485 8.3.4: product that Quality has dispositioned for rework is reworked here to the rework instruction; one rework bench, separate 'awaiting rework' and 'reworked, awaiting inspection' racks with status signs; reworked product must pass re-inspection before going back to the line or to FQC, never straight to stock. Yellow floor lines, no walls; not on the contractor's drawing, position and size (one bench) to be confirmed by Production and Quality",
    '试产车间东南角、不合格品区北边。按 ISO 13485 8.3.4 加的返工区：不合格品经品质评审判返工后在这里按返工作业文件返工；一张返工台，「待返工」「返工后待检」两个料架分开放、挂状态牌；返工后重新检验合格才能回线或进 FQC，不直接入库。地面黄线划区，不砌墙；装修图上没有，位置、大小（按一张台估）待生产、品质确认':
        "SE corner of the pilot production room, north of the nonconforming zone. Rework area added per ISO 13485 8.3.4: product that Quality has dispositioned for rework is reworked here to the rework instruction; one rework bench, separate 'awaiting rework' and 'reworked, awaiting inspection' racks with status signs; reworked product must pass re-inspection before going back to the line or to FQC, never straight to stock. Yellow floor lines, no walls; not on the contractor's drawing, position and size (one bench) to be confirmed by Production and Quality",
    '返工区装修图上没有：按 ISO 13485 8.3.4 在每个组装车间加一处（地面黄线划区，返工台 + 「待返工」「返工后待检」两个料架），位置待生产、品质确认。':
        "Rework areas are not on the contractor's drawing: one per assembly workshop added per ISO 13485 8.3.4 (yellow floor lines, a rework bench plus 'awaiting rework' and 'reworked, awaiting inspection' racks), positions to be confirmed by Production and Quality.",
})


NAMES.update({"模具架": "Mold rack", "模具架（26栋模仓）": "Mold racks (Bldg 26 mold store)"})   # 11-19
NOTES.update({   # 11-19 26栋 模仓开放式、修模间朝模仓敞开
    '开放式，不砌墙（地面划线）：两排模具架——贴西墙一排 4 格、靠物流通道一排 3 格（中间留 2 m 口），每格约 2.0 × 1.0 m，离墙上柱子 0.3 m；两排之间 2.3 m 通道走模具车 / 行车；北头接西北卷帘门进出模具，南头直通修模间。架子格数、层数、承重按模具清单（副数、最重一副）定':
        'Open, no walls (floor lines): two rows of mold racks — 4 bays along the west wall and 3 along the logistics aisle (with a 2 m gap in the middle), each about 2.0 × 1.0 m, 0.3 m off the wall columns; a 2.3 m aisle between the rows for the mold cart / overhead crane; the north end opens to the NW roller door where molds come in and out, the south end runs straight into the mold repair room. Bay count, levels and load rating to follow the mold list (number of molds, heaviest mold)',
    '8.9×5.35m；朝模仓那一面整面敞开，和模仓连成一片，修好的模具直接上架；朝物流通道的门和另外两面墙（3 m 高）不动':
        '8.9 × 5.35 m; the side facing the mold store is fully open so the two form one area and repaired molds go straight onto the racks; the door to the logistics aisle and the other two walls (3 m high) stay',
    '11-19：模具周转区去掉；模仓改开放式（不砌墙，两排模具架共 7 格），修模间朝模仓那一面整面敞开':
        '19 Nov: mold staging removed; the mold store is now open (no walls, two rows of mold racks, 7 bays) and the mold repair room is fully open on the mold-store side',
})



# 11-19 连廊加宽到 4.65 m（地牛走西边自己的道）
NOTES.update({
 "AMR 只在南墙这一间里（lx 8.9–17.58，西边是楼梯、东边是电房）：从直连廊西边那条 AMR 车道进门（门洞 lx 12.87–17.12、4.25 m：南墙现成窗洞拆到地面，往东开到离柱 0.2 m、往西开到 12.87，11-19 加宽）直走到输送线前放满箱、取空箱，原地掉头从东边那条车道出去，不绕圈；3 台 AMR 各一个充电位，在门洞西边靠南墙、车头朝墙（lx 12.11 / 10.96 / 9.81，11-19 门洞加宽后整排西移一格，没有预留车位了）。连廊进、出各一条 AMR 车道，各走各的：回来的车沿西边车道开到南墙门里排队、先到先进，只有 AMR 间里放箱、取空箱、掉头一次一台；连廊最西边另有一条约 1.6 m 的地牛 / 人行道（中线 lx 13.72，正对北墙检修门），26栋 楼上下来的成品托走这里：出 26栋 货梯往东一拐、直穿连廊进这一间、横过 AMR 车道从北墙检修门出去到南侧通道；地牛按申请按钮，系统让 26栋 北头、连廊、AMR 间的 AMR 先停住、车位上的不出来，等走空了才放行，过完恢复（一托约半分钟到一分钟；连廊里地牛道和 AMR 车道之间装护栏以后，连廊那一段可以不停 AMR）。入库输送线贴电房北墙（lx 14.36–24.4、ly 4.12–5.02，上层进满箱、下层回空箱），穿 AMR 间北墙那一段开传递口。实测 AMR 间北墙上有两樘门：西头那樘（lx 9.76–11.12）在仓储机器人充电位后面，封掉；lx 13.43–14.32 那樘留作检修门（11-19 放宽到 lx 13.1–14.35、约 1.25 m，给地牛过；再宽要挪仓储机器人的充电位、待命位）": "AMRs stay inside this south-wall room (lx 8.9–17.58, stair to the west, electrical room to the east): they enter on the west AMR lane of the straight link (opening lx 12.87–17.12, 4.25 m: the existing south-wall window cut down to the floor, widened east to 0.2 m from the column and west to 12.87, widened on 19 Nov), drive straight to the conveyor to drop a full tote and take an empty one, turn on the spot and leave on the east lane, without circling; each of the 3 AMRs has a charging bay west of the opening against the south wall, nose to the wall (lx 12.11 / 10.96 / 9.81; the row moved one bay west when the opening was widened on 19 Nov, so there is no spare bay any more). The link has one AMR lane in and one out, each running independently: returning AMRs drive up the west lane and queue just inside the south door, first come first served; only the drop / pick / turn spot in the AMR room is one at a time. Along the west side of the link there is also a pallet-truck / walking lane of about 1.6 m (centre lx 13.72, in line with the north-wall service door); finished-goods pallets coming down from Bldg 26 upstairs use it: out of the Bldg 26 freight lift, one turn east, straight through the link into this room, across the AMR lane and out through the north-wall service door to the south aisle; the operator presses a request button, the system holds the AMRs at the north end of Bldg 26, in the link and in the AMR room (and keeps those in their bays), releases the pallet truck once the way is clear and resumes afterwards (about half a minute to a minute per pallet; once a guard rail separates the walking lane from the AMR lanes in the link, the link section need not hold the AMRs). The inbound conveyor runs along the electrical room's north wall (lx 14.36–24.4, ly 4.12–5.02, full totes on the upper level, empties back on the lower level), with a pass-through opening where it crosses the AMR room's north wall. The as-built drawing shows two doors in the AMR room's north wall: the west one (lx 9.76–11.12) is behind the tote robots' charging bays and is sealed; the one at lx 13.43–14.32 is kept as the service door (widened on 19 Nov to lx 13.1–14.35, about 1.25 m, for the pallet truck; any wider would mean moving the tote robots' charging and standby bays)",
 "封箱机接在包装台北头，封好的箱子过 FQC，合格的在这里码托、缠膜（码垛位 2 个，人工码，配升降台；转盘式缠膜机 1 台）。成品码托缠膜后，地牛经西墙北头的门、电梯厅进货梯下 1F，走 1F 室内连廊西边的地牛道进 28栋 AMR 间、出北墙检修门、沿南侧通道到成品仓（11-19 改走连廊，过的时候系统让开机器人）。量小先人工码，每天多少箱、几种箱型出来以后再定要不要协作码垛机器人": "A carton sealer sits at the north end of each packing bench; sealed cartons pass FQC, and accepted ones are palletized and wrapped here (2 palletizing positions, manual with lift tables; 1 turntable stretch wrapper). Once palletized and wrapped, a pallet truck takes them through the door at the north end of the west wall and the lift lobby into the freight lift down to 1F, then along the pallet-truck lane on the west side of the 1F indoor link into the Bldg 28 AMR room, out through its north-wall service door and along the south aisle to the FG room (indoor route since 19 Nov; the system holds the robots while it passes). Volumes are small, so palletizing is manual for now; whether a collaborative palletizing robot is worth it will be decided once daily carton counts and carton types are known",
})

if __name__ == "__main__" and "bpy" not in __import__("sys").modules:   # Blender 里拼在 build_floors_upper.py 前面用，不跑自检
    import json
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import floors_upper as F
    for k, fl in F.FLOORS.items():
        for r in fl["rooms"]:
            en(r["name"]), en(r["note"])
        for z in fl.get("zones", []):
            en(z["name"])
        for ln in fl.get("lines", []):
            en(ln["name"])
        for nm, q in fl.get("equip", []):
            en(nm)
    for v in F.FLOOR_TITLES.values():
        en(v)
    cd = json.load(open(os.path.join(F.__file__, "..", "..", "网页", "campus-src", "campus_data.json"), encoding="utf-8"))
    for f in cd["floors"].values():
        en(f["title"]), en(f.get("sub", ""))
        for r in f["rooms"]:
            en(r["name"].replace("（现有）", "")), en(r.get("note", ""))
    print("缺 %d 条" % len(_MISSING))
    for s in _MISSING:
        print("  ", s)

# 11-19h 大件包材托盘货架北头加 2 个单托格（18 → 24 托位）
NOTES.update({'原包材北段机器人货架（R3 东面、R4 两面，432 箱位）撤掉改放大件包材：一排单面横梁式托盘货架 3 层、5 格共 24 托位（lx 16.44–17.64，lx 17.68 柱列的柱子落在格与格之间；南边 3 格每格两托，11-19h 北头加 2 个单托格），朝东；东边叉车巷道 lx 17.64–20.04（到防静电房西墙面 2.4 m；柱子那一处凸出货架面，净宽约 2.0 m），南头接北主通道。11-19c 叉车通道和工作站车道东移 1.33 m 以后，货架西边原来那条巷道成了 2 号工作站车道，所以货架掉头朝东；11-19f 用户「把里面那条过道加到2.4」，货架往西挪 0.64 m（工作站车道间距改 1.17 m 让出 0.06 m），巷道从 1.76 m 放到 2.4 m。叉车机器人从叉车通道南头沿北主通道往东开约 8 m 进巷道，这一段和仓储机器人共用（工作站 3 条车道口、R1–R4 巷道北口、防静电房西门口都在这里），两家调度要联锁；货架背面和 2 号工作站车道之间装护栏。巷道北头原来是化学品间南墙，11-19g 化学品间搬到楼外以后打通到主通道（ly 40.6），叉车也能从北边主通道进出这条巷道（经备料区、走工作站操作员背后，要和备料错开时段）。11-19h 用户「再加大货包材」：北头加 2 个单托格（每格 1 托 × 3 层），夹着 ly 38.07–38.49 那根柱子：南格 ly 36.61–37.77、北格 ly 38.79–39.95，离柱各 0.3 m，北格离主通道 0.65 m；单托格长 1.16 m，扣立柱后净宽约 1.08 m，放 1.0 m 宽的托盘余量偏小，要货架厂确认；北格西边紧贴 2 号工作站操作台东头，巷道宽不变。这一块东西只有约 3.6 m，中间是柱列，放不下两面货架加两条巷道':
    'The north packaging robot racks (R3 east face and both faces of R4, 432 tote slots) are removed for bulky packaging: one single-sided row of beam pallet racking, 3 levels, 5 bays, 24 pallet positions (lx 16.44–17.64; the columns of the lx 17.68 line fall between bays; the 3 southern bays take two pallets each, and on 19 Nov two single-pallet bays were added at the north end), facing east; the forklift aisle on its east side is lx 17.64–20.04 (2.4 m to the face of the ESD room\'s west wall; about 2.0 m clear where the column sticks out past the rack face) and opens onto the north main aisle at the south end. On 19 Nov the forklift aisle and the workstation lanes moved 1.33 m east and the aisle on the west side of the racking became the No. 2 workstation lane, so the racking was turned to face east; later that day (user: "widen that inner aisle to 2.4") the racking moved 0.64 m west (the workstation lanes were set 1.17 m apart to free 0.06 m) and the aisle went from 1.76 m to 2.4 m. The forklift robot leaves the south end of the forklift aisle and runs about 8 m east along the north main aisle into this aisle; that stretch is shared with the storage robots (the mouths of the 3 workstation lanes, of the R1–R4 aisles and the ESD room\'s west door are there), so the two dispatch systems must be interlocked; a guard rail separates the back of the racking from the No. 2 workstation lane. The north end of the aisle used to be the chemical store\'s south wall; since the chemical store moved out of the building (19 Nov) the aisle runs through to the main aisle (ly 40.6), so the forklift can also enter from the main aisle on the north (through the kitting area, behind the workstation operators; keep it clear of kitting times). 19 Nov (user: "add more bulky packaging"): two single-pallet bays (1 pallet × 3 levels each) added at the north end, either side of the column at ly 38.07–38.49: south bay ly 36.61–37.77, north bay ly 38.79–39.95, each 0.3 m from the column, the north bay 0.65 m from the main aisle; a single bay is 1.16 m long, about 1.08 m clear between uprights, a small margin for a 1.0 m pallet, to be confirmed with the racking supplier; the north bay sits right against the east end of the No. 2 workstation bench, and the aisle width is unchanged. The area is only about 3.6 m wide east–west with the column line in the middle, too narrow for two rack faces and two forklift aisles'})

# 11-19j 大件包材两排（贴防静电房西墙加一排）、西边整托区撤掉
NOTES.update({'原包材北段机器人货架（R3 东面、R4 两面，432 箱位）撤掉改放大件包材：一排单面横梁式托盘货架 3 层、5 格共 24 托位（lx 16.44–17.64，lx 17.68 柱列的柱子落在格与格之间；南边 3 格每格两托，11-19h 北头加 2 个单托格），朝东；东边叉车巷道 lx 17.64–20.04（到防静电房西墙面 2.4 m；柱子那一处凸出货架面，净宽约 2.0 m），南头接北主通道。11-19c 叉车通道和工作站车道东移 1.33 m 以后，货架西边原来那条巷道成了 2 号工作站车道，所以货架掉头朝东；11-19f 用户「把里面那条过道加到2.4」，货架往西挪 0.64 m（工作站车道间距改 1.17 m 让出 0.06 m），巷道从 1.76 m 放到 2.4 m。叉车机器人从叉车通道南头沿北主通道往东开约 8 m 进巷道，这一段和仓储机器人共用（工作站 3 条车道口、R1–R4 巷道北口、防静电房西门口都在这里），两家调度要联锁；货架背面和 2 号工作站车道之间装护栏。巷道北头原来是化学品间南墙，11-19g 化学品间搬到楼外以后打通到主通道（ly 40.6），叉车也能从北边主通道进出这条巷道（经备料区、走工作站操作员背后，要和备料错开时段）。11-19h 用户「再加大货包材」：北头加 2 个单托格（每格 1 托 × 3 层），夹着 ly 38.07–38.49 那根柱子：南格 ly 36.61–37.77、北格 ly 38.79–39.95，离柱各 0.3 m，北格离主通道 0.65 m；单托格长 1.16 m，扣立柱后净宽约 1.08 m，放 1.0 m 宽的托盘余量偏小，要货架厂确认；北格西边紧贴 2 号工作站操作台东头。11-19j 用户「两排包材大货」（不挪墙）：贴防静电房西墙加一排朝西的托盘货架（lx 18.34–19.54，5 格 30 托位），和这排面对面，大件包材合计 54 托位（西边整托区 12 托位撤掉）；两排之间只剩 0.70 m，柱子那两处 0.30 m，叉车机器人（最小通道 1.8 m）进不去，两排都没法取放货，叉车也不再从北主通道往东进这里，待定。这一块东西只有约 3.6 m，中间是柱列，放不下两面货架加两条巷道':
    'The north packaging robot racks (R3 east face and both faces of R4, 432 tote slots) are removed for bulky packaging: one single-sided row of beam pallet racking, 3 levels, 5 bays, 24 pallet positions (lx 16.44–17.64; the columns of the lx 17.68 line fall between bays; the 3 southern bays take two pallets each, and on 19 Nov two single-pallet bays were added at the north end), facing east; the forklift aisle on its east side is lx 17.64–20.04 (2.4 m to the face of the ESD room\'s west wall; about 2.0 m clear where the column sticks out past the rack face) and opens onto the north main aisle at the south end. On 19 Nov the forklift aisle and the workstation lanes moved 1.33 m east and the aisle on the west side of the racking became the No. 2 workstation lane, so the racking was turned to face east; later that day (user: "widen that inner aisle to 2.4") the racking moved 0.64 m west (the workstation lanes were set 1.17 m apart to free 0.06 m) and the aisle went from 1.76 m to 2.4 m. The forklift robot leaves the south end of the forklift aisle and runs about 8 m east along the north main aisle into this aisle; that stretch is shared with the storage robots (the mouths of the 3 workstation lanes, of the R1–R4 aisles and the ESD room\'s west door are there), so the two dispatch systems must be interlocked; a guard rail separates the back of the racking from the No. 2 workstation lane. The north end of the aisle used to be the chemical store\'s south wall; since the chemical store moved out of the building (19 Nov) the aisle runs through to the main aisle (ly 40.6), so the forklift can also enter from the main aisle on the north (through the kitting area, behind the workstation operators; keep it clear of kitting times). 19 Nov (user: "add more bulky packaging"): two single-pallet bays (1 pallet × 3 levels each) added at the north end, either side of the column at ly 38.07–38.49: south bay ly 36.61–37.77, north bay ly 38.79–39.95, each 0.3 m from the column, the north bay 0.65 m from the main aisle; a single bay is 1.16 m long, about 1.08 m clear between uprights, a small margin for a 1.0 m pallet, to be confirmed with the racking supplier; the north bay sits right against the east end of the No. 2 workstation bench. 19 Nov (user: "two rows of bulky packaging", without moving the wall): a west-facing pallet rack row is added along the ESD room\'s west wall (lx 18.34–19.54, 5 bays, 30 positions), facing this row; bulky packaging totals 54 positions (the 12-position pallet area on the west side is removed); only 0.70 m is left between the two rows (0.30 m at the two columns), too narrow for the forklift robot (1.8 m minimum aisle), so neither row can be loaded or unloaded and the forklift no longer runs east along the north main aisle into here; to be decided. The area is only about 3.6 m wide east–west with the column line in the middle, too narrow for two rack faces and two forklift aisles'})

# 11-19k 北中重排（大件包材两排夹叉车通道、R4 北段两面加回、工作站车道东移 0.362 m）
NAMES.update({"通道（检验区东边）": "Passage (east of incoming inspection)"})
NOTES.update({
    '11-19j 用户「这里是主通道」：原整托区那块，人和地牛从备料区往南走到这里；东边是大件包材西排货架的背面':
        '19 Nov (user: "this is the main passage"): the former full-pallet area; people and pallet jacks walk south into it from the kitting area; to the east is the back of the west bulky-packaging rack row',
    '11-19k 用户「你看这些怎么最大利用，要保证大件包材」→ 我出的方案、用户「按这个排」：大件包材托盘货架两排夹着叉车通道北段（lx 9.66–12.06，2.4 m），叉车在一条巷道里两面叉货。横梁式 3 层、每格两托。西排 PK01–PK02 在 lx 8.46–9.66（朝东，骑在 lx 8.81 柱列上，柱子在货架南北两头外面），ly 33.0–37.7，2 格 12 托位，离成品仓东北角 ≥ 0.5 m、离柱 ≥ 0.3 m；东排 PK03–PK05 在 lx 12.06–13.26（朝西），ly 31.05–38.1，3 格 18 托位，背后是 3 号上架工作站的车道（车身离货架 0.1 m，装护栏），北头紧挨 3 号站操作台西头。合计 30 托位（原来能叉到的 24）。F4U-1000 举升 3.0 m，最上层横梁 2.7 m。叉车通道南段（ACR 充电位东边 lx 10.5–12.9）不动，到 ly 31 往西错 0.84 m 接北段；货梯门前照旧':
        '19 Nov (user: "make the most of this, but keep the bulky packaging" → my proposal, user: "lay it out like this"): two rows of bulky-packaging pallet racking flank the north stretch of the forklift aisle (lx 9.66–12.06, 2.4 m), so the forklift works both faces from one aisle. Beam racking, 3 levels, two pallets per bay. West row PK01–PK02 at lx 8.46–9.66 (facing east, straddling the lx 8.81 column line with the columns beyond both ends of the row), ly 33.0–37.7, 2 bays, 12 positions, ≥ 0.5 m from the NE corner of the FG room and ≥ 0.3 m from columns; east row PK03–PK05 at lx 12.06–13.26 (facing west), ly 31.05–38.1, 3 bays, 18 positions, backing onto the No. 3 put-away workstation lane (0.1 m from the robot bodies, with a guard rail), its north end right against the west end of the No. 3 station bench. 30 positions in all (24 reachable before). F4U-1000 lift 3.0 m, top beam 2.7 m. The south stretch of the forklift aisle (east of the ACR chargers, lx 10.5–12.9) is unchanged and jogs 0.84 m west at ly 31 into the north stretch; the approach to the freight lift is as before',
    '叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门（2.4 m）→ 横穿北主通道西头 → lx 10.5–12.9 这一条（2.4 m，11-19「叉车通道要最少2.4m」）往北 → 备料区 → 主通道 → 货梯门前。11-19c ACR 充电位放进原通道西半边，通道和 3 条工作站车道一起东移 1.33 m；ly 31.0 以北原通道西半边（lx 9.17–10.5）仍归叉车，叉整托 / 大件包材区货架。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口；护栏在 2.4 m 以外，离机器人车身 0.1 m）。南段（ly 27.2–31.0）仓储机器人去充电位也走：从北主通道拐进来、在本位正东转向开进去，充完倒出来，和北主通道西头一样两家调度要联锁（叉车申请通过时这一段暂停派机器人），要海康、海柔确认；人尽量不走这条。11-19k 北段（ly 31 以北）西移到 lx 9.66–12.06，两边是大件包材托盘货架（西排朝东、东排朝西），叉车在这一条里两面叉货；东边原大件包材巷道改回机器人货架，叉车不再往东去':
        'For the forklift robot (F4U-1000) only: FG room east-wall AGV door (2.4 m) → across the west end of the north main aisle → north along lx 10.5–12.9 (2.4 m; 19 Nov "the forklift aisle must be at least 2.4 m") → kitting area → main aisle → in front of the freight lift. On 19 Nov the storage-robot chargers took the west half of the old aisle, and the aisle moved 1.33 m east together with the 3 workstation lanes; north of ly 31.0 the west half of the old aisle (lx 9.17–10.5) still belonged to the forklift. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations; the barrier is outside the 2.4 m, 0.1 m from the robot bodies). Storage robots also use the south stretch (ly 27.2–31.0) to reach their chargers: they turn in from the north main aisle, turn west opposite their bay and drive in, and back out when charged; like the west end of the north main aisle, the two dispatch systems must be interlocked (no robots sent into that stretch while the forklift has it); to be confirmed with Hikrobot and Hai Robotics. People should avoid this aisle. 19 Nov (later): the north stretch (north of ly 31) moved west to lx 9.66–12.06 with bulky-packaging pallet racking on both sides (west row facing east, east row facing west), so the forklift works both faces here; the former bulky-packaging aisle further east is back to robot racking and the forklift no longer goes east',
    '11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 13.862、15.032、16.202；11-19k 再东移 0.362 m，最东那条兼作 R4 北段西面料箱的取货巷道，最西那条西边紧挨大件包材东排货架；11-19 为叉车通道放宽到 2.4 m 东移 0.7 m，11-19c 为 ACR 充电位再东移 1.33 m，11-19f 为大件包材巷道放到 2.4 m 车道间距改 1.17 m）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.17 m（车身之间 0.17 m），三张操作台连成一排；东头接 R4 北段包材机器人货架（11-19k）；兼仓库办公，不单设办公桌':
        '18 Nov "move the workstation area north": the 3 workstations stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 13.862, 15.032, 16.202; moved another 0.362 m east on 19 Nov so that the easternmost lane doubles as the pick aisle for the west face of R4 in the north section, and the westernmost lane runs right beside the east row of bulky-packaging racking; earlier on 19 Nov the lanes moved 0.7 m east when the forklift aisle was widened to 2.4 m, another 1.33 m east for the storage-robot chargers, and were set 1.17 m apart) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting; 1.17 m apart (0.17 m between robot bodies), the three operator tables form one bench; the east end meets the R4 north-section packaging robot racking (19 Nov); doubles as the warehouse office, no separate desks',
})

# 11-19l 东排改回大件包材（三排 54 托位）、车道退回、叉车通道北段 lx 9.30–11.70
NOTES.update({
    '大件包材全放横梁式 3 层托盘货架（叉车机器人 F4U-1000 叉，举升 3.0 m、最上层横梁 2.7 m），三排共 54 托位：① 西排 PK01–PK02：lx 8.10–9.30，朝东，ly 33.0–37.7，2 格 12 托位（骑在 lx 8.81 柱列上，柱子在货架南北两头外面；离成品仓北墙 ≥ 0.5 m）；② 中排 PK03–PK05：lx 11.70–12.90，朝西，ly 31.05–38.1，3 格 18 托位，和西排夹着叉车通道北段（lx 9.30–11.70，2.4 m），一条巷道两面叉货；背后是 3 号上架工作站车道（车身离货架 0.1 m，装护栏），北头紧挨 3 号站操作台西头；③ 东排 PK06–PK10：lx 16.44–17.64，朝东，骑在 lx 17.68 柱列上，南边 3 格每格两托、北头夹着 ly 38.07 柱子两个单托格，24 托位；东边叉车巷道 lx 17.64–20.04（到防静电房西墙面 2.4 m，柱子处约 2.0 m），叉车从叉车通道南头沿北主通道往东约 8 m 进来、也能从北头主通道进出（和仓储机器人、备料错开，两家调度联锁）；背面是 2 号站车道。11-19l 用户截图圈 R4 北段机器人货架「这一排也要是大货包材」：11-19k 一度把东排改成包材机器人货架（R4 北段两面 272 箱位），用户要求改回大件包材。单托格净宽约 1.08 m，放 1.0 m 托盘余量小，要货架厂确认':
        'All bulky packaging goes on 3-level beam pallet racking (handled by the F4U-1000 forklift robot, 3.0 m lift, top beam 2.7 m), three rows, 54 positions in all: (1) west row PK01–PK02: lx 8.10–9.30, facing east, ly 33.0–37.7, 2 bays, 12 positions (straddling the lx 8.81 column line with the columns beyond both ends; ≥ 0.5 m from the FG room\'s north wall); (2) middle row PK03–PK05: lx 11.70–12.90, facing west, ly 31.05–38.1, 3 bays, 18 positions; with the west row it flanks the north stretch of the forklift aisle (lx 9.30–11.70, 2.4 m), so one aisle serves both faces; it backs onto the No. 3 put-away workstation lane (0.1 m from the robot bodies, with a guard rail), its north end right against the west end of the No. 3 bench; (3) east row PK06–PK10: lx 16.44–17.64, facing east, straddling the lx 17.68 column line, two pallets per bay in the 3 southern bays and two single-pallet bays either side of the column at ly 38.07, 24 positions; the forklift aisle on its east side is lx 17.64–20.04 (2.4 m to the ESD room\'s west wall, about 2.0 m at the columns); the forklift comes about 8 m east along the north main aisle from the south end of the forklift aisle, and can also enter from the main aisle at the north end (kept apart from the storage robots and kitting; the two dispatch systems are interlocked); its back faces the No. 2 workstation lane. 19 Nov (user circled the R4 north robot racking: "this row should be bulky packaging too"): the east row had briefly been turned into packaging robot racking (both faces of R4 north, 272 tote slots) and was changed back to bulky packaging at the user\'s request. A single-pallet bay is about 1.08 m clear, a small margin for a 1.0 m pallet, to be confirmed with the racking supplier',
    '叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门（2.4 m）→ 横穿北主通道西头 → lx 10.5–12.9 这一条（2.4 m，11-19「叉车通道要最少2.4m」）往北 → 备料区 → 主通道 → 货梯门前。11-19c ACR 充电位放进原通道西半边，通道和 3 条工作站车道一起东移 1.33 m；ly 31.0 以北原通道西半边（lx 9.17–10.5）仍归叉车，叉整托 / 大件包材区货架。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口；护栏在 2.4 m 以外，离机器人车身 0.1 m）。南段（ly 27.2–31.0）仓储机器人去充电位也走：从北主通道拐进来、在本位正东转向开进去，充完倒出来，和北主通道西头一样两家调度要联锁（叉车申请通过时这一段暂停派机器人），要海康、海柔确认；人尽量不走这条。11-19k 北段（ly 31 以北）西移到 lx 9.30–11.70（11-19l 再西移 0.36 m），两边是大件包材托盘货架（西排朝东、中排朝西），叉车在这一条里两面叉货；叉车还要沿北主通道往东约 8 m 进东排大件包材货架东边的巷道（lx 17.64–20.04），联锁范围跟着扩到那里':
        'For the forklift robot (F4U-1000) only: FG room east-wall AGV door (2.4 m) → across the west end of the north main aisle → north along lx 10.5–12.9 (2.4 m; 19 Nov "the forklift aisle must be at least 2.4 m") → kitting area → main aisle → in front of the freight lift. On 19 Nov the storage-robot chargers took the west half of the old aisle, and the aisle moved 1.33 m east together with the 3 workstation lanes; north of ly 31.0 the west half of the old aisle (lx 9.17–10.5) still belonged to the forklift. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations; the barrier is outside the 2.4 m, 0.1 m from the robot bodies). Storage robots also use the south stretch (ly 27.2–31.0) to reach their chargers: they turn in from the north main aisle, turn west opposite their bay and drive in, and back out when charged; like the west end of the north main aisle, the two dispatch systems must be interlocked (no robots sent into that stretch while the forklift has it); to be confirmed with Hikrobot and Hai Robotics. People should avoid this aisle. 19 Nov (later): the north stretch (north of ly 31) moved west to lx 9.30–11.70 (another 0.36 m west in the last change), with bulky-packaging pallet racking on both sides (west row facing east, middle row facing west), so the forklift works both faces here; the forklift also runs about 8 m east along the north main aisle into the aisle on the east side of the east bulky-packaging row (lx 17.64–20.04), and the interlock covers that stretch too',
    '11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 13.5、14.67、15.84；最西那条西边紧挨大件包材中排货架，最东那条东边是东排货架背面；11-19 为叉车通道放宽到 2.4 m 东移 0.7 m，11-19c 为 ACR 充电位再东移 1.33 m，11-19f 为大件包材巷道放到 2.4 m 车道间距改 1.17 m）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.17 m（车身之间 0.17 m），三张操作台连成一排；东头接大件包材东排货架；兼仓库办公，不单设办公桌':
        '18 Nov "move the workstation area north": the 3 workstations stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 13.5, 14.67, 15.84; the westernmost lane runs beside the middle row of bulky-packaging racking and the easternmost one beside the back of the east row; on 19 Nov the lanes moved 0.7 m east when the forklift aisle was widened to 2.4 m, another 1.33 m east for the storage-robot chargers, and were set 1.17 m apart so the bulky-packaging aisle could be 2.4 m) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting; 1.17 m apart (0.17 m between robot bodies), the three operator tables form one bench; the east end meets the east row of bulky-packaging racking; doubles as the warehouse office, no separate desks',
})

NOTES.update({   # 11-20 26栋 原料 / 中央供料区 80 ㎡ 和修模间互换，模仓挪到供料区南边
    '11-20：中央供料区改 80 ㎡，和修模间互换位置——放到西墙边原模仓 / 修模间那一块（5.35 × 14.95 m），修模间搬到南端楼梯和电房之间那一间。原料托盘 8 托贴西墙一排（叉口朝东），色母 / 嵌件层板架在托盘北边，北头是集中干燥 4 套、除湿机组、真空泵 3 台和分配站；东半边留约 3 m 走地牛。地面黄线划区、挂状态牌，不砌墙。货车停西侧装卸口卸货，地牛沿物流通道往北进来；管道离地约 3.9 m 接到每台机的吸料机。托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定':
        '20 Nov: the central feeding area is enlarged to 80 m² and swaps places with the mold repair room — it takes the former mold store / mold repair block along the west wall (5.35 × 14.95 m), and the mold repair room moves to the room between the stair and the electrical room at the south end. 8 resin pallets in one row along the west wall (fork side facing east), the masterbatch / insert shelf north of the pallets, and at the north end 4 central dryers, the dehumidifier, 3 vacuum pumps and the distribution station; the east half keeps about 3 m clear for the pallet jack. Marked out with yellow floor lines and status signs, no walls. Trucks unload at the west loading door and a pallet jack brings the material north along the logistics aisle; piping runs about 3.9 m above the floor to the hopper loader on each machine. Pallet, dryer and pump counts are estimates (no consumption data yet), to be set by the Injection Dept.',
    '开放式，不砌墙（地面划线）：两排模具架——贴西墙一排 4 格、靠物流通道一排 3 格（中间留 2 m 口），每格约 2.0 × 1.0 m，离墙上柱子 0.3 m；两排之间 2.3 m 通道走模具车 / 行车；11-20 从北头挪到原料 / 中央供料区南边，架前是 3 m 物流通道，模具沿物流通道去南端的修模间（约 15 m）或北头卷帘门。架子格数、层数、承重按模具清单（副数、最重一副）定':
        'Open, no walls (floor lines): two rows of mold racks — 4 bays along the west wall and 3 along the logistics aisle (with a 2 m gap in the middle), each about 2.0 × 1.0 m, 0.3 m off the wall columns; a 2.3 m aisle between the rows for the mold cart / overhead crane; moved on 20 Nov from the north end to just south of the raw material & central feeding area, facing the 3 m logistics aisle, along which molds go to the mold repair room at the south end (about 15 m) or to the NW roller door. Bay count, levels and load rating to follow the mold list (number of molds, heaviest mold)',
    '11-20 和原料 / 中央供料区互换：搬到南端西南楼梯和电房之间那一间，8.82 × 3.84 ≈ 34 ㎡（原来 48 ㎡）；东、西、南三面是现有墙，朝车间的北面整面敞开':
        'Swapped with the raw material & central feeding area on 20 Nov: now in the room between the SW stair and the electrical room at the south end, 8.82 × 3.84 ≈ 34 m² (was 48 m²); existing walls on the east, west and south, fully open to the workshop on the north side',
    '11-20：原料 / 中央供料区改 80 ㎡，和修模间互换——供料区放西墙边原模仓 / 修模间的位置，修模间搬到南端楼梯和电房之间那一间（约 34 ㎡）；模仓（7 格模具架）挪到供料区南边的西墙边':
        '20 Nov: raw material & central feeding area enlarged to 80 m² and swapped with the mold repair room — the feeding area takes the former mold store / mold repair block along the west wall, the mold repair room moves to the room between the stair and the electrical room at the south end (about 34 m²); the mold store (7 mold-rack bays) moves to the west wall just south of the feeding area',
})

# 11-21 26栋1F：模仓 + 模具保养维修、两间办公室、东北角过道、楼东侧附房做预留房间；另补 28栋 防静电房说明（11-19e 改了文字）
NAMES.update({"模具保养维修": "Mold maintenance", "办公室（南）": "Office (south)", "办公室（北）": "Office (north)", "预留房间": "Reserve room", "北端通道（AMR 进出）": "North-end passage (AMR in / out)", "过道（通东北出口）": "Passage (to NE exit)"})
NOTES.update({
    "电子料单独一间防静电房：东北角、电池仓南边，围北段最东两条机器人巷道（11-19e 起 R5 东面、R6 两面、贴东墙的 R7 西面四面货架，巷道 1.18 m，要海柔确认），约 101 ㎡；11-17 按实测外壳 + 离墙 0.5 m：西墙在 R5 背后 0.5 m（R5 北段西面撤掉），北墙隔着 2.2 m 的电池仓通道对着电池仓，墙上在 R5–R6 那条巷道北口开一樘人员门（单扇约 1.0 m、平开带闭门器，开向通道；门外「申请进入」按钮：系统先把这条巷道的机器人调走、暂停这条巷道才解锁，门开着不派机器人进这条巷道；也是房里检修人员的疏散门），东边是外墙（窗封掉）；南墙两条巷道口各一樘快速卷帘门（净宽约 1.18 m，高度按仓储机器人定制高度 3.6 m 留余量），和机器人调度联动：机器人到门前才开、过完就关，照常自动存取；最南一列机器人取货时车身伸到门外，不用。房里做防静电地坪、货架和隔断接地，只这一间控温湿度（20–28 ℃、40–70 %），空调外机挂东墙；人进去检修要穿防静电鞋、戴腕带。喷淋、门的高度和机器人联动要消防设计、海柔确认":
        "Electronics kept in a separate ESD room: NE corner, south of the battery room, enclosing the two easternmost robot aisles of the north section (since 11-19e: R5 east face, both faces of R6 and the west face of R7 against the east wall, four rack faces; aisles 1.18 m, to be confirmed by Hai Robotics), about 101 m²; 11-17, as-built shell + 0.5 m wall clearance: the west wall is 0.5 m behind R5 (R5's west face is removed in the north section), the north wall faces the battery room across the 2.2 m battery-room passage, with a staff door at the north end of the R5–R6 aisle (single leaf about 1.0 m, swing door with closer, opening onto the passage; request-to-enter button outside: the system first moves the robots out of that aisle and pauses it before unlocking, and sends no robot into that aisle while the door is open; also the escape door for maintenance staff inside), the east side is the exterior wall (windows sealed); one high-speed roll-up door at each of the two aisle mouths in the south wall (clear width about 1.18 m, height with margin over the tote robots' custom height of 3.6 m), interlocked with robot dispatch: a door opens only when a robot arrives and closes after it passes, storage and retrieval stay automatic; the southernmost column is not used because a robot picking it would stick out through the door. ESD flooring, grounded racks and partitions, temperature and humidity controlled in this room only (20–28 °C, 40–70 %), AC outdoor unit on the east wall; maintenance staff wear ESD shoes and wrist straps. Sprinklers, door height and the robot interlock need confirmation by the fire designer and Hai Robotics",
    "11-20：中央供料区改 80 ㎡，和修模间互换位置——放到西墙边原模仓 / 修模间那一块（5.35 × 14.95 m）；修模 11-21 并进模仓南边（模仓 + 模具保养维修），南端楼梯和电房之间那一间改办公室。原料托盘 8 托贴西墙一排（叉口朝东），色母 / 嵌件层板架在托盘北边，北头是集中干燥 4 套、除湿机组、真空泵 3 台和分配站；东半边留约 3 m 走地牛。地面黄线划区、挂状态牌，不砌墙。货车停西侧装卸口卸货，地牛沿物流通道往北进来；管道离地约 3.9 m 接到每台机的吸料机。托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定":
        "20 Nov: the central feeding area is enlarged to 80 m² and swaps places with the mold repair room — it takes the former mold store / mold repair block along the west wall (5.35 × 14.95 m); on 21 Nov mold repair joined the mold store on its south side (mold store + mold maintenance), and the room between the stair and the electrical room at the south end became an office. 8 resin pallets in one row along the west wall (fork side facing east), the masterbatch / insert shelf north of the pallets, and at the north end 4 central dryers, the dehumidifier, 3 vacuum pumps and the distribution station; the east half keeps about 3 m clear for the pallet jack. Marked out with yellow floor lines and status signs, no walls. Trucks unload at the west loading door and a pallet jack brings the material north along the logistics aisle; piping runs about 3.9 m above the floor to the hopper loader on each machine. Pallet, dryer and pump counts are estimates (no consumption data yet), to be set by the Injection Dept.",
    "11-21 楼东侧那条附房（装修图上的「仓库」，3.4 × 38.2 ≈ 130 ㎡，和车间东墙隔 2.5 m 室外通道）做预留房间，放多出来的中转物料、模具、杂物；西墙两樘 1.8 m 双开门，北边那樘正对车间东北出口。这间是装修方案新建的（现状只有电房北边一间小房）":
        "21 Nov: the annex along the east side of the building (the \"warehouse\" on the contractor's drawing, 3.4 × 38.2 ≈ 130 m², across a 2.5 m outdoor passage from the workshop's east wall) becomes a reserve room for overflow in-transit materials, molds and sundries; two 1.8 m double doors in its west wall, the northern one directly opposite the workshop's NE exit. The room is new-build in the contractor's scheme (today there is only one small room north of the electrical room)",
})

# 11-21 晚 26栋 中央供料区搬到楼东侧附房南段
NOTES.update({
    "11-21 晚搬到楼东侧附房南段（装修图「仓库」那条，楼外，和车间东墙隔 2.5 m 室外通道）：3.4 × 23.56 ≈ 80 ㎡，北边隔墙那边是模具保养维修。原料托盘 8 托贴东墙一排（叉口朝西，西边留 1.9 m 走地牛），往北依次是色母 / 嵌件层板架、集中干燥 4 套、除湿机组、真空泵 3 台和分配站。货车停楼南院子卸货，地牛沿室外通道往北，进附房西墙南边那樘 1.8 m 门。供料管从分配站出附房西墙，在室外通道里立管上到离地约 3.9 m，从车间东墙高处（窗顶以上）穿进来，接到每台机的吸料机；粉尘和真空泵、干燥机的噪音都在车间外。托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定；附房高约 3.5 m（估）、1.9 m 通道里地牛转弯够不够、室外通道有没有障碍，要现场看":
        "21 Nov (evening): moved to the south part of the annex along the east side of the building (the \"warehouse\" strip on the contractor's drawing, outside the building, across a 2.5 m outdoor passage from the workshop's east wall): 3.4 × 23.56 ≈ 80 m², with mold maintenance beyond the partition to the north. 8 resin pallets in one row along the east wall (fork side facing west, 1.9 m left clear on the west side for the pallet jack), then northwards the masterbatch / insert shelf, 4 central dryers, the dehumidifier, 3 vacuum pumps and the distribution station. Trucks unload in the yard south of the building and a pallet jack brings the material north along the outdoor passage to the southern 1.8 m door in the annex's west wall. The feed piping leaves the distribution station through the annex's west wall, rises in the outdoor passage to about 3.9 m above the floor and enters the workshop high in the east wall (above the window heads) to the hopper loader on each machine; dust and the noise of the vacuum pumps and dryers stay outside the workshop. Pallet, dryer and pump counts are estimates (no consumption data yet), to be set by the Injection Dept.; the annex height (about 3.5 m, estimated), whether a pallet jack can turn in the 1.9 m aisle, and whether the outdoor passage is clear need a site check",
})

# 11-21 晚 26栋 模仓、修模、中央供料放到车间东墙边
NAMES.update({"东侧通道": "East aisle"})
NOTES.update({
    "11-21 晚挪到车间里东墙边南段：4.6 × 17.4 ≈ 80 ㎡，北边依次是模具保养维修、模仓，西边是 2 m 东侧通道，再过去是东排机台的射台那头（料斗近，供料管短）。原料托盘 8 托贴东墙一排（叉口朝西，地牛从东侧通道进），往南依次是色母 / 嵌件层板架、集中干燥 4 套、除湿机组、真空泵 3 台，分配站在除湿机、真空泵前面。地面黄线划区、挂状态牌，不砌墙。货车停西侧装卸口卸货，地牛进门往南、沿南头横通道往东，再沿东侧通道往北进来。管道离地约 3.9 m，从分配站往西横穿车间（东排、中排都走在台间通道上方），接到每台机的吸料机。托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定":
        "21 Nov (evening): moved to the south part of the strip along the workshop's east wall: 4.6 × 17.4 ≈ 80 m², with mold maintenance and the mold store to the north and the 2 m east aisle to the west, beyond which are the injection ends of the east row (hoppers close by, short feed lines). 8 resin pallets in one row along the east wall (fork side facing west, pallet jack enters from the east aisle), then southwards the masterbatch / insert shelf, 4 central dryers, the dehumidifier and 3 vacuum pumps, with the distribution station in front of the dehumidifier and pumps. Marked out with yellow floor lines and status signs, no walls. Trucks unload at the west loading door; the pallet jack goes south inside the door, east along the south cross aisle and north along the east aisle. Piping runs about 3.9 m above the floor from the distribution station westwards across the workshop (above the walkways between machines in both rows) to the hopper loader on each machine. Pallet, dryer and pump counts are estimates (no consumption data yet), to be set by the Injection Dept.",
})
NOTES.update({"16 台注塑机两排（现有 11 台、新增 5 台；东排 8、中排 8，台间通道约 1.5–3.9 m）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送去 28栋": "16 molding machines in two rows (11 existing, 5 new; 8 east, 8 middle, about 1.5–3.9 m walkways between machines): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to Bldg 28"})
NOTES.update({"11-21 晚挪到车间里东墙边：5.1 × 15.7 ≈ 80 ㎡，北边依次是模具保养维修、模仓，南边是预留区，西边是 1.5 m 东侧通道，再过去是东排机台的射台那头（料斗近，供料管短）。原料托盘 8 托贴东墙一排（叉口朝西，地牛从东侧通道进），往南依次是色母 / 嵌件层板架、集中干燥 4 套、除湿机组，真空泵 3 台在除湿机前面，分配站再往前。地面黄线划区、挂状态牌，不砌墙。货车停西侧装卸口卸货，地牛进门往南、沿南头横通道往东，再沿东侧通道往北进来。管道离地约 3.9 m，从分配站往西横穿车间（东排走在台间通道上方，中排从立式 80T 上方过），接到每台机的吸料机。托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定": "21 Nov (evening): moved to the strip along the workshop's east wall: 5.1 × 15.7 ≈ 80 m², with mold maintenance and the mold store to the north, the reserve area to the south and the 1.5 m east aisle to the west, beyond which are the injection ends of the east row (hoppers close by, short feed lines). 8 resin pallets in one row along the east wall (fork side facing west, pallet jack enters from the east aisle), then southwards the masterbatch / insert shelf, 4 central dryers and the dehumidifier, with the 3 vacuum pumps in front of the dehumidifier and the distribution station further out. Marked out with yellow floor lines and status signs, no walls. Trucks unload at the west loading door; the pallet jack goes south inside the door, east along the south cross aisle and north along the east aisle. Piping runs about 3.9 m above the floor from the distribution station westwards across the workshop (over a walkway in the east row and over a vertical 80T in the middle row) to the hopper loader on each machine. Pallet, dryer and pump counts are estimates (no consumption data yet), to be set by the Injection Dept."})
# 11-21 深夜 两排加密后的预留机位
NAMES.update({"预留机位": "Reserved machine position"})
NOTES.update({"两排按机身到机身 1.5 m 加密后多出来的机位，按 120T（1.2 × 4.6 m）留，框里含机台北侧的取件、装箱、缓存单元；现在空着，地面划线": "Extra position freed by tightening both rows to 1.5 m body-to-body spacing, reserved for a 120T (1.2 × 4.6 m); the frame includes the take-out, boxing and buffer unit on the machine's north side; empty for now, marked on the floor"})
NOTES.update({"16 台注塑机两排（现有 11 台、新增 5 台；东排 8、中排 8，按草图机身到机身约 1.5 m），另留 5 个预留机位（东排 3、中排 2）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送去 28栋": "16 molding machines in two rows (11 existing, 5 new; 8 east, 8 middle, about 1.5 m body to body per the sketch), plus 5 reserved machine positions (3 east, 2 middle): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to Bldg 28"})
# 11-21 下午 26栋 试排三排
NAMES.update({"南横通道": "South cross aisle", "西南通道": "South-west passage", "南头过道（去办公室）": "South-end passage (to office)"})
NOTES.update({"11-21 下午试排三排：挪到车间南头中段，10.3 × 7.8 ≈ 80 ㎡，西边紧挨西侧装卸口和西南通道，东边是模具保养维修、模仓，北边是 AMR 南横通道。原料托盘 7 托靠装卸口那边一排（叉口朝西，地牛进门直走就到），往东是色母 / 嵌件层板架、集中干燥 4 套、除湿机组、真空泵 3 台和分配站，贴南边（办公室北墙）。地面黄线划区、挂状态牌，不砌墙。管道离地约 3.9 m，从分配站上去沿南头往东西两头走，再分三根主管沿三排机台往北，接到每台机的吸料机。托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定": "21 Nov (afternoon), three-row trial: moved to the middle of the south end of the workshop, 10.3 × 7.8 ≈ 80 m², with the west loading door and the south-west passage on its west side, mold maintenance and the mold store to the east and the AMR south cross aisle to the north. 7 resin pallets in a row on the loading-door side (fork side facing west, the pallet jack drives straight in from the door), then eastwards the masterbatch / insert shelf, 4 central dryers, the dehumidifier, 3 vacuum pumps and the distribution station along the south side (office north wall). Marked out with yellow floor lines and status signs, no walls. Piping runs about 3.9 m above the floor from the distribution station east and west along the south end, then three mains run north along the three machine rows to the hopper loader on each machine. Pallet, dryer and pump counts are estimates (no consumption data yet), to be set by the Injection Dept.", "16 台注塑机三排（现有 11 台、新增 5 台；东排 7、中排 4 + 预留 3、第三排 5 + 预留 2，台间人行 ≥ 1.5 m）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送去 28栋": "16 molding machines in three rows (11 existing, 5 new; east row 7, middle row 4 + 3 reserved, third row 5 + 2 reserved, walkways at least 1.5 m): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to Bldg 28"})

# 11-21 连廊改双层辊道输送线（layout.ts LINK_CONV）
NAMES.update({"入库输送线 / 连廊输送线接入": "Inbound conveyor / link conveyor entry", "连廊输送线（上满箱 / 下空箱）": "Link conveyor (full totes above / empties below)", "AMR 对接台": "AMR docking point", "AMR 充电位": "AMR charging bays"})
NOTES.update({"11-21 连廊改双层辊道输送线：AMR 不再过连廊、不进 28栋。原 AMR 间（lx 8.9–17.58）只剩连廊输送线穿过（lx 16.3–17.1，从南墙门洞直到北墙，穿北墙处开传递口、在入库线 ly 4.57 顶升移载转进去）和地牛 / 人从连廊西边走到北墙检修门（lx 13.1–14.35）那条路；原来 3 个 AMR 充电车位撤掉（AMR 充电位挪到 26栋 东南角），其余约 25 ㎡ 空出来，用途待定。入库输送线贴电房北墙（lx 16.3–24.4、ly 4.12–5.02）：上层满箱从西头往东送到两个取箱口，下层空箱从东头空箱口往西回到 lx 16.7 转进连廊下层送去 26栋": "Since 21 Nov the link is a two-level roller conveyor: AMRs no longer cross the link or enter Bldg 28. The former AMR room (lx 8.9–17.58) now only has the link conveyor running through it (lx 16.3–17.1, from the south-wall opening straight to the north wall, through a pass-through opening there, transferring onto the inbound conveyor at ly 4.57 by a lift-transfer unit) and the route for pallet trucks and people from the west side of the link to the north-wall service door (lx 13.1–14.35); the 3 former AMR charging bays are removed (the AMR chargers move to the south-east corner of Bldg 26), and the remaining ~25 m² is free, use to be decided. The inbound conveyor runs along the electrical room's north wall (lx 16.3–24.4, ly 4.12–5.02): full totes on the upper level go east from the west end to the two pick points; empties on the lower level come back west from the empty-tote point at the east end to lx 16.7 and turn onto the lower level of the link conveyor to Bldg 26"})

# 11-21 傍晚 26栋 注塑机 21 台
NOTES.update({"21 台注塑机 · 视觉检测 · 自动装箱": "21 molding machines · vision inspection · auto boxing",
    "21 台注塑机两排（现有 11 台、新增 5 台、未来增量 5 台按 180T 留位；东排 11、中排 10，机身到机身约 2.0–2.2 m，扣掉机台旁的取件 / 装箱单元人行净宽约 0.9–1.2 m）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋": "21 molding machines in two rows (11 existing, 5 new, 5 future machines with space reserved as 180 t; 11 east, 10 middle; about 2.0–2.2 m between machine bodies, leaving about 0.9–1.2 m of clear walkway beside each take-out / boxing unit): each with a take-out robot, vision inspection and auto boxing; AMRs bring full totes to the docking point at the north end of the hall and the link conveyor carries them to Bldg 28"})

# 11-23 注塑车间备注改成 21 台
NOTES.update({"整层大厅约 1,160 m²（南端盐雾室、品检室拆掉并进大厅），21 台注塑机两排（现有 11、新增 5、未来增量 5 按 180T 留位；东排 11、中排 10，机身间距东排约 1.95 m 起、中排约 2.21 m 起；按实测图）；东墙边是模仓、模具保养维修、原料 / 中央供料；南端留西南楼梯和电房（电房 11-11 恢复）": "The whole hall is about 1,160 m² (the salt-spray and QC rooms at the south end are removed and merged into it); 21 molding machines in two rows (11 existing, 5 new, 5 future positions sized for 180 t; 11 in the east row, 10 in the middle row, machine bodies at least about 1.95 m apart in the east row and 2.21 m in the middle row; on the as-built survey); the mold store, mold maintenance and raw material / central feeding line the east wall; the SW stair and the electrical room stay at the south end (electrical room restored 11 Nov)"})

# 11-21 连廊改输送线后北端通道改名
NAMES.update({"北端通道（地牛 / 人行）": "North passage (pallet trucks / walkway)"})

# 11-23 按车间设备清单摆设备：28栋1F 检验区说明（加了检验台）
NOTES.update({'来料检测 / IQC，隔断围起来，贴西墙；只留北门（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，待检进、合格出都走这扇门；合格品由地牛经主通道送到 3 号上架工作站（备料区南边那一排的西头），整托包材送整托 / 大件包材区。11-23 按车间设备清单摆设备：来料检设备 10 台、电脑 4 台放在检验台上（西墙 2 张、南墙 2 张、东墙 1 张），东墙一个量具 / 样品柜；台子尺寸和位置是示意':
              'Incoming inspection / IQC, enclosed by partitions against the west wall; only a north door (1.8 m wide, moved to the west end on 17 Nov per the as-built drawing, leaving the east side for the nonconforming area) facing receiving; goods to be inspected come in and accepted goods go out through it. Accepted goods go by pallet jack along the main aisle to put-away station 3 (west end of the row on the south side of the kitting area); full-pallet packaging goes to the pallet / bulky packaging area. '
              'Equipment placed from the department list on 23 Nov: the 10 incoming-inspection instruments and 4 computers sit on inspection benches (2 along the west wall, 2 along the south wall, 1 on the east wall), plus a gauge / sample cabinet on the east wall; bench sizes and positions are indicative'})

# 11-24 按工序重排：26栋3F 加的包装台3
NAMES.update({"包装台3": "Packing bench 3"})

# 11-27 办公室（北）去掉、东墙边一条砌墙、AMR 充电间
NAMES.update({'AMR 充电间': 'AMR charging room'})
NOTES.update({'11-21 挪到东墙边北段，10.4 × 4.6 ≈ 48 ㎡；11-27 东墙边这一条（模仓、模具保养维修、原料 / 中央供料）朝车间砌墙隔开，墙上开 2 m 门（模仓门在两排架子中间的口）；两排模具架——贴东墙一排 4 格、靠东侧通道一排 3 格（中间留 2 m 口），每格约 2.0 × 1.0 m，离墙上柱子 0.3 m，两排之间 1.7 m 走模具车；南边紧挨着模具保养维修，架前是 2 m 东侧通道。架子格数、层数、承重按模具清单（副数、最重一副）定': 'Moved to the north part of the east-wall strip on 21 Nov, 10.4 × 4.6 ≈ 48 m²; on 27 Nov the east-wall strip (mold store, mold maintenance, raw material / central feeding) is walled off from the hall, with 2 m doors (the mold-store door sits in the gap between the aisle-side racks). Two rows of mold racks — 4 bays against the east wall, 3 bays on the aisle side (2 m gap in the middle), each about 2.0 × 1.0 m, 0.3 m clear of the wall columns, 1.7 m between rows for the mold cart; mold maintenance adjoins to the south, the 2 m east aisle runs in front. Rack bays, levels and load to be set from the mold list (number of molds, heaviest mold)',
              '11-21 挪到东墙边、模仓南边，7.0 × 4.6 ≈ 32 ㎡，和模仓连成一片（中间不隔）；11-27 朝车间砌墙隔开，北头开 2 m 门，南边和原料 / 中央供料区之间也砌隔墙；贴东墙钳工台（2.0 × 0.75 m）、工具柜、清洗机，模具保养台（1.6 × 1.2 m，开模、清洁、上油）靠通道一侧。吊模用移动龙门架还是模具车、要不要单独的打磨位（粉尘），待注塑部定': "Moved to the east wall south of the mold store on 21 Nov, 7.0 × 4.6 ≈ 32 m², one open space with the mold store (no partition between them); on 27 Nov walled off from the hall, 2 m door at the north end, and a partition wall on the south side towards the raw material / central feeding area. Fitter's bench (2.0 × 0.75 m), tool cabinet and washer against the east wall, mold maintenance table (1.6 × 1.2 m: opening, cleaning, oiling) on the aisle side. Mobile gantry or mold cart for lifting, and whether a separate grinding spot (dust) is needed, to be decided by the molding department",
              '11-27 东墙边一条朝车间砌墙后，原来在墙外的 AMR 充电位圈进墙里：供料区南边到电房北墙这一段隔成充电间，4.6 × 5.06 ≈ 23 ㎡，4 个充电位（车头朝东），朝东侧通道整面开口，AMR 直进直出': "27 Nov: once the east-wall strip is walled off, the AMR charging bays that sat outside it are brought inside the wall: the stretch from the south end of the feeding area to the electrical room's north wall becomes a charging room, 4.6 × 5.06 ≈ 23 m², 4 bays (nose east), fully open to the east aisle so AMRs drive straight in and out"})

# 11-27 成品仓改玻璃隔断后的说明
NOTES.update({'成品单独一间（隔墙到顶，11-18 用户定；11-27 改玻璃隔断：下部约 1.2 m 实体防撞墙、上部钢化夹胶玻璃到顶，玻璃贴防撞警示条，接缝打胶密封；是否需 A 类防火玻璃待消防设计确认）：从出货装卸区北边一直到检验区南墙，东墙贴柱子西面砌（lx 8.39，12-16 定；R1 货架的料箱离墙 ≥ 0.5 m）。成品只放这里的托盘货架，机器人货架里不放成品。横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）共 19 格 114 托位，货离墙 0.5 m、离墙上的柱子 0.3 m；西巷道 2.05 m、东巷道 2.05 m（到墙面）（F4U-1000 最小通道 1.8 m），中间 ly 23.5–26.45 一条横通道对着北主通道。门：南墙两条巷道口各一樘快速门通出货装卸区（出货；26栋 楼上下来的成品托 11-19 起经 1F 室内连廊、AMR 间、南侧通道从这里进来）；东墙在北主通道西头一樘快速门（AGV 门，宽 2.4 m，ly 24.8–27.2，11-19 往北让开门里的柱子），叉车机器人从这里经叉车通道去货梯门前、整托 / 大件包材区（楼上下来的成品整托走这条）。门都和叉车机器人调度联动、刷卡进人。房里南头是成品待放行区（地面黄线），货架里只放已放行的合格成品；上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人': "Finished goods in a room of its own (partition walls up to the beams, user decision 18 Nov; changed on 27 Nov to a glazed partition: about 1.2 m solid impact-resistant wall below, toughened laminated glass up to the ceiling above, with anti-collision warning strips on the glass and sealed joints; whether class-A fire-rated glass is needed is pending the fire-protection design): from the north side of the loading area up to the south wall of incoming inspection; east wall at lx 8.26 (robot-rack totes 0.5 m off it). Finished goods are kept only in this room's pallet racking, never in the robot racking. Beam racking, 3 levels, 3 north–south rows (west row single-sided, middle row back-to-back), 19 bays, 114 pallet positions, goods 0.5 m off walls and 0.3 m off wall columns; west aisle 2.05 m, east aisle 1.98 m (the F4U-1000 needs 1.8 m), with a cross aisle at ly 23.5–26.45 in line with the north main aisle. Doors: a fast door at the south end of each pallet aisle into the loading area (shipping; since 19 Nov finished-goods pallets from Bldg 26 upstairs come in here via the 1F indoor link, the AMR room and the south aisle); a fast door (AGV door, 2.4 m wide, ly 24.8–27.2, moved north on 19 Nov to clear the column just inside it) in the east wall at the west end of the north main aisle, through which the forklift robot uses the forklift aisle to reach the freight lift and the pallet / bulky packaging area (finished-goods pallets from upstairs come this way). All doors are interlocked with the forklift-robot dispatch; staff enter by card. The FG hold area (yellow floor lines) is at the south end inside the room; the racking holds only released, conforming finished goods; put-away, retrieval and truck loading are done by a Hikrobot F4U-1000 stacker forklift robot"})

# 11-27 检验区改玻璃隔断后的说明
NOTES.update({'来料检测 / IQC，玻璃隔断围起来（11-27 改整面钢化玻璃，下部踢脚；与成品仓共用的南墙为下实上玻），贴西墙；只留北门（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，待检进、合格出都走这扇门；合格品由地牛经主通道送到 3 号上架工作站（备料区南边那一排的西头），整托包材送整托 / 大件包材区。11-23 按车间设备清单摆设备：来料检设备 10 台、电脑 4 台放在检验台上（西墙 2 张、南墙 2 张、东墙 1 张），东墙一个量具 / 样品柜；台子尺寸和位置是示意': 'Incoming inspection / IQC, enclosed by glazed partitions against the west wall (changed on 27 Nov to full-height toughened glass on a kick plate; the south wall shared with the finished-goods room is solid below and glazed above); only a north door (1.8 m wide, moved to the west end on 17 Nov per the as-built drawing, leaving the east side for the nonconforming area) facing receiving; goods to be inspected come in and accepted goods go out through it. Accepted goods go by pallet jack along the main aisle to put-away station 3 (west end of the row on the south side of the kitting area); full-pallet packaging goes to the pallet / bulky packaging area. Equipment placed from the department list on 23 Nov: the 10 incoming-inspection instruments and 4 computers sit on inspection benches (2 along the west wall, 2 along the south wall, 1 on the east wall), plus a gauge / sample cabinet on the east wall; bench sizes and positions are indicative'})

# 11-27 电池仓并进南边通道东段后的说明
NOTES.update({'东北角（实测这一跨 8.6 m 敞开）：北、东是外墙，西边是洗手间东墙并往南接一段新砌防火墙，南墙东段和电子仓防静电房北墙共用（两间不相通、共用墙不开门），西段新砌防火墙，防火门开西段对主通道东头；约 52 ㎡（11-27 原来南边的通道东段并进来）；层板架、托盘离墙 0.5 m；防爆空调；锂电池在尽端角落，要消防设计确认（和防静电房共用防火墙也要确认）': "NE corner (this 8.6 m bay is open on the as-built drawing): exterior walls north and east; to the west the restroom's east wall continued southward by a new fire wall; the east part of the south wall is shared with the north wall of the electronics ESD room (the two rooms do not connect, no door in the shared wall), the west part is a new fire wall with the fire door facing the east end of the main aisle; about 52 m² (on 27 Nov the east part of the former passage to the south was merged in); shelving and pallets 0.5 m off the walls; explosion-proof AC; lithium batteries sit in a dead-end corner, to be confirmed by the fire designer (the fire wall shared with the ESD room also needs confirming)"})


NOTES.update({   # 11-27 电池仓并进东段通道、防静电房人员门取消；成品仓 / 检验区玻璃隔断
    '成品单独一间（隔墙到顶，11-18 用户定；11-27 改玻璃隔断：下部约 1.2 m 实体防撞墙、上部钢化夹胶玻璃到顶，玻璃贴防撞警示条，接缝打胶密封；是否需 A 类防火玻璃待消防设计确认）：从出货装卸区北边一直到检验区南墙，东墙贴柱子西面砌（lx 8.39，12-16 定；R1 货架的料箱离墙 ≥ 0.5 m）。成品只放这里的托盘货架，机器人货架里不放成品。横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）共 19 格 114 托位，货离墙 0.5 m、离墙上的柱子 0.3 m；西巷道 2.05 m、东巷道 2.05 m（到墙面）（F4U-1000 最小通道 1.8 m），中间 ly 23.5–26.45 一条横通道对着北主通道。门：南墙两条巷道口各一樘快速门通出货装卸区（出货；26栋 楼上下来的成品托 11-19 起经 1F 室内连廊、AMR 间、南侧通道从这里进来）；东墙在北主通道西头一樘快速门（AGV 门，宽 2.4 m，ly 24.8–27.2，11-19 往北让开门里的柱子），叉车机器人从这里经叉车通道去货梯门前、整托 / 大件包材区（楼上下来的成品整托走这条）。门都和叉车机器人调度联动、刷卡进人。房里南头是成品待放行区（地面黄线），货架里只放已放行的合格成品；上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人':
        'Finished goods in a room of their own (walled to the ceiling, decided 11-18; 11-27 changed to glass partitions: about 1.2 m solid impact wall below, toughened laminated glass to the ceiling above, anti-collision stripes on the glass, sealed joints; whether Class A fire-rated glass is needed is pending the fire designer): from the north side of the shipping dock up to the south wall of the inspection area, east wall built flush with the west faces of the columns (lx 8.39, 16 Dec; totes on rack R1 at least 0.5 m off the wall). Finished goods only on the pallet racks here, never in the robot racks. Beam racking, 3 levels, 3 north–south rows (west row single-sided, middle row back-to-back) = 19 bays, 114 pallet positions, goods 0.5 m off walls and 0.3 m off columns; west aisle 2.05 m, east aisle 2.05 m to the wall face (F4U-1000 minimum 1.8 m), a cross aisle at ly 23.5–26.45 facing the north main aisle. Doors: a fast door at each of the two aisle mouths in the south wall to the shipping dock (shipping; since 11-19 FG pallets from the 26栋 upper floors come in here via the 1F indoor link, AMR room and south aisle); a fast door in the east wall at the west end of the north main aisle (AGV door, 2.4 m wide, ly 24.8–27.2, moved north 11-19 to clear the column), through which the forklift robot goes via the forklift aisle to the freight lift and the pallet / bulky packaging area (FG pallets from upstairs use this route). All doors interlocked with forklift-robot dispatch, card access for people. A finished-goods release hold zone (yellow floor lines) at the south end of the room; only released conforming goods go on the racks; put-away, retrieval and truck loading all by Hikrobot F4U-1000 stacker forklift robots',
    '来料检测 / IQC，玻璃隔断围起来（11-27 改整面钢化玻璃，下部踢脚；与成品仓共用的南墙为下实上玻），贴西墙；只留北门（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，待检进、合格出都走这扇门；合格品由地牛经主通道送到 3 号上架工作站（备料区南边那一排的西头），整托包材送整托 / 大件包材区。11-23 按车间设备清单摆设备：来料检设备 10 台、电脑 4 台放在检验台上（西墙 2 张、南墙 2 张、东墙 1 张），东墙一个量具 / 样品柜；台子尺寸和位置是示意':
        'Incoming inspection / IQC, enclosed by glass partitions (11-27: full-height toughened glass with a skirting; the south wall shared with the FG room is solid below, glass above), against the west wall; only the north door (1.8 m wide, moved to the west end 11-17 per the survey, the east part left for the nonconforming area) to the receiving area — goods awaiting inspection come in and accepted goods go out through it; accepted goods go by pallet truck along the main aisle to put-away workstation 3 (west end of the row south of the kitting area), full pallets of packaging to the pallet / bulky packaging area. 11-23 equipment placed per the workshop equipment list: 10 incoming-inspection instruments and 4 PCs on the benches (2 on the west wall, 2 on the south wall, 1 on the east wall), a gauge / sample cabinet on the east wall; bench sizes and positions are indicative',
    '电子料单独一间防静电房：东北角、电池仓南边，围北段最东两条机器人巷道（11-19e 起 R5 东面、R6 两面、贴东墙的 R7 西面四面货架，巷道 1.18 m，要海柔确认），约 101 ㎡；11-17 按实测外壳 + 离墙 0.5 m：西墙在 R5 背后 0.5 m（R5 北段西面撤掉），北墙（11-27 起北边的电池仓通道并进电池仓，北墙就是和电池仓共用的防火隔墙、不开门；原来北墙的人员门取消，人员走南墙卷帘门，算不算疏散门要消防设计确认），东边是外墙（窗封掉）；南墙两条巷道口各一樘快速卷帘门（净宽约 1.18 m，高度按仓储机器人定制高度 3.6 m 留余量），和机器人调度联动：机器人到门前才开、过完就关，照常自动存取；最南一列机器人取货时车身伸到门外，不用。房里做防静电地坪、货架和隔断接地，只这一间控温湿度（20–28 ℃、40–70 %），空调外机挂东墙；人进去检修要穿防静电鞋、戴腕带。喷淋、门的高度和机器人联动要消防设计、海柔确认':
        "Electronic parts in their own ESD room: NE corner, south of the battery store, enclosing the two easternmost robot aisles of the north segment (since 11-19e four rack faces: R5 east, both faces of R6, R7 west against the east wall; aisles 1.18 m, Hai Robotics to confirm), about 101 m²; 11-17 re-laid on the as-built shell with 0.5 m off walls: west wall 0.5 m behind R5 (north part of R5 west face removed), north wall (since 11-27 the aisle to the north is merged into the battery store, so this is a fire wall shared with the battery store, no door; the former staff door in the north wall is removed, people use the roller doors in the south wall — whether they count as escape doors is for the fire designer), east side is the external wall (windows sealed); a fast roller door at each of the two aisle mouths in the south wall (clear width about 1.18 m, height with margin over the robots' custom 3.6 m), interlocked with robot dispatch: opens only when a robot arrives and closes after it passes, automatic storage and retrieval as usual; the southernmost column is not used (the robot body sticks out of the door when picking it). ESD flooring, racks and partitions earthed, the only climate-controlled room (20–28 °C, 40–70 %), AC outdoor unit on the east wall; people entering for maintenance wear ESD shoes and wrist straps. Sprinklers, door height and robot interlock to be confirmed by the fire designer and Hai Robotics",
    '东北角（实测这一跨 8.6 m 敞开）：北、东是外墙，西边是洗手间东墙并往南接一段新砌防火墙，南墙东段和电子仓防静电房北墙共用（两间不相通、共用墙不开门），西段新砌防火墙，防火门开西段对主通道东头；约 52 ㎡（11-27 原来南边的通道东段并进来）；层板架、托盘离墙 0.5 m；防爆空调；锂电池在尽端角落，要消防设计确认（和防静电房共用防火墙也要确认）':
        "NE corner (this 8.6 m bay is open on the survey): north and east are external walls, west is the toilet's east wall extended south by a new fire wall; the east part of the south wall is shared with the north wall of the electronics ESD room (the two rooms do not connect, no door in the shared wall), the west part is a new fire wall with the fire door facing the east end of the main aisle; about 52 m² (11-27: the east part of the aisle to the south merged in); shelving and pallets 0.5 m off walls; explosion-proof AC; lithium batteries in the far corner, to be confirmed by the fire designer (the fire wall shared with the ESD room also to be confirmed)",
})


NOTES.update({   # 11-27 成品仓改回实体墙
    '成品单独一间（实体隔墙到顶，11-18 定；11-27 一度改下实上玻，同日改回实体墙）：从出货装卸区北边一直到检验区南墙，东墙贴柱子西面砌（lx 8.39，12-16 定；R1 货架的料箱离墙 ≥ 0.5 m）。成品只放这里的托盘货架，机器人货架里不放成品。横梁式 3 层，南北向 3 排（西排单面、中排背靠背双面）共 19 格 114 托位，货离墙 0.5 m、离墙上的柱子 0.3 m；西巷道 2.05 m、东巷道 2.05 m（到墙面）（F4U-1000 最小通道 1.8 m），中间 ly 23.5–26.45 一条横通道对着北主通道。门：南墙两条巷道口各一樘快速门通出货装卸区（出货；26栋 楼上下来的成品托 11-19 起经 1F 室内连廊、AMR 间、南侧通道从这里进来）；东墙在北主通道西头一樘快速门（AGV 门，宽 2.4 m，ly 24.8–27.2，11-19 往北让开门里的柱子），叉车机器人从这里经叉车通道去货梯门前、整托 / 大件包材区（楼上下来的成品整托走这条）。门都和叉车机器人调度联动、刷卡进人。房里南头是成品待放行区（地面黄线），货架里只放已放行的合格成品；上架、下架、装卸货车都用海康机器人 F4U-1000 堆高式叉车机器人':
        'Finished goods in a room of their own (solid partition walls to the ceiling, decided 11-18; on 11-27 briefly changed to solid-below / glass-above, changed back to solid walls the same day): from the north side of the shipping dock up to the south wall of the inspection area, east wall built flush with the west faces of the columns (lx 8.39, 16 Dec; totes on rack R1 at least 0.5 m off the wall). Finished goods only on the pallet racks here, never in the robot racks. Beam racking, 3 levels, 3 north–south rows (west row single-sided, middle row back-to-back) = 19 bays, 114 pallet positions, goods 0.5 m off walls and 0.3 m off columns; west aisle 2.05 m, east aisle 2.05 m to the wall face (F4U-1000 minimum 1.8 m), a cross aisle at ly 23.5–26.45 facing the north main aisle. Doors: a fast door at each of the two aisle mouths in the south wall to the shipping dock (shipping; since 11-19 FG pallets from the 26栋 upper floors come in here via the 1F indoor link, AMR room and south aisle); a fast door in the east wall at the west end of the north main aisle (AGV door, 2.4 m wide, ly 24.8–27.2, moved north 11-19 to clear the column), through which the forklift robot goes via the forklift aisle to the freight lift and the pallet / bulky packaging area (FG pallets from upstairs use this route). All doors interlocked with forklift-robot dispatch, card access for people. A finished-goods release hold zone (yellow floor lines) at the south end of the room; only released conforming goods go on the racks; put-away, retrieval and truck loading all by Hikrobot F4U-1000 stacker forklift robots',
    '来料检测 / IQC，玻璃隔断围起来（11-27 改整面钢化玻璃，下部踢脚；与成品仓共用的南墙按成品仓做实体墙），贴西墙；只留北门（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，待检进、合格出都走这扇门；合格品由地牛经主通道送到 3 号上架工作站（备料区南边那一排的西头），整托包材送整托 / 大件包材区。11-23 按车间设备清单摆设备：来料检设备 10 台、电脑 4 台放在检验台上（西墙 2 张、南墙 2 张、东墙 1 张），东墙一个量具 / 样品柜；台子尺寸和位置是示意':
        'Incoming inspection / IQC, enclosed by glass partitions (11-27: full-height toughened glass with a skirting; the south wall shared with the FG room is a solid wall like the FG room), against the west wall; only the north door (1.8 m wide, moved to the west end 11-17 per the survey, the east part left for the nonconforming area) to the receiving area — goods awaiting inspection come in and accepted goods go out through it; accepted goods go by pallet truck along the main aisle to put-away workstation 3 (west end of the row south of the kitting area), full pallets of packaging to the pallet / bulky packaging area. 11-23 equipment placed per the workshop equipment list: 10 incoming-inspection instruments and 4 PCs on the benches (2 on the west wall, 2 on the south wall, 1 on the east wall), a gauge / sample cabinet on the east wall; bench sizes and positions are indicative',
})

# ---- 11-27：28栋3F 实验室挪西带、文控/法规挪中段、留样室、机房挪到暂放区西半边（floors_upper CAD_META）
NAMES.update({'留样室': 'Retained-sample room', '文控/法规/资料室': 'Document control / regulatory records room', '机房通道': 'Server room access path', '留样架': 'Retention rack'})
NOTES.update({
    '11-27 挪到西带（原文控/法规/样品室 + 原机房），两扇双开门对走廊，只通走廊、不穿别的房间。试验设备沿西墙：南段跌落、振动、恒温恒湿，中段淋雨箱、盐雾、低温槽（用水、盐雾集中在中段，离北边机房、南边留样室都远，靠西外墙好排风），北段干燥箱、拉力、摇摆、面罩疲劳；小件沿北墙。上下水、地漏、盐雾排风和检验环境温湿度监控待品质确认':
        'Moved to the west strip on 27 Nov (former document control / regulatory / sample room plus the former server room); two double doors to the corridor, opening only onto the corridor, no route through other rooms. Instruments along the west wall: drop, vibration and climate chamber at the south end; rain test, salt spray and cold bath in the middle (water and salt mist kept in the middle, away from the server room to the north and the retained-sample room to the south, next to the west outer wall for exhaust); oven, tensile, swing and mask fatigue at the north end; small instruments along the north wall. Water supply / drain, floor drains, salt-spray exhaust and test-environment temperature / humidity monitoring to be confirmed by Quality',
    '11-27 挪到原实验室北段（ly 21.9–25.76），西墙新开门对走廊；原实验室通试产车间那扇门封掉，免得样品室成了走廊到车间的穿行通道':
        'Moved on 27 Nov to the north part of the former laboratory (ly 21.9–25.76) with a new door in its west wall to the corridor; the former laboratory door into pilot production is closed up so the sample room does not become a short cut from the corridor into the workshop',
    '11-27 原大货/人资资料室改留样室：按留样管理规程存放留样、保持留样观察记录；沿墙留样架 8 个（示意）。温湿度按产品说明书的贮存条件控制并记录，门上锁、只许品质人员进出，待品质确认。原来的大货、人资资料并进文控/法规/资料室':
        "Former purchasing / HR records room, used as the retained-sample room from 27 Nov: retained samples kept under the retention procedure with retention observation records; 8 racks along the walls (indicative). Temperature / humidity controlled and recorded to the product's labelled storage conditions, door locked, Quality staff only; to be confirmed by Quality. The former purchasing and HR records move into the document control / regulatory records room",
    '11-27 挪到原物料样品室 + 原实验室南段（ly 14.15–21.9），用原物料样品室对走廊的门。文控、法规资料，加原大货/人资资料室的资料（人事档案用带锁柜单独放）；样品分到留样室、物料样品室':
        "Moved on 27 Nov into the former material sample room plus the south part of the former laboratory (ly 14.15–21.9), using the former sample room's corridor door. Document control and regulatory records plus the records from the former purchasing / HR records room (personnel files in separate locked cabinets); samples go to the retained-sample room and the material sample room",
    '不做隔断；11-27 西半边隔给机房，南头 1.3 m 划成去机房的通道，剩约 12 ㎡ 放料（对走廊、电梯厅敞开）':
        'No partition; from 27 Nov the west half is the server room and a 1.3 m path to it is marked across the south end, leaving about 12 m² for materials (open to the corridor and lift lobby)',
    '11-27 走廊到机房门的通道，地面划线、不堆料，暂放区的料不压线':
        'Path from the corridor to the server room door (27 Nov), floor-marked, kept clear; staged materials stay off the line',
    '服务器 / 网络机柜、UPS。11-27 挪到试产物料暂放区西半边，贴西外墙，约 3.56 × 5.62 m；新砌东墙，门开东墙南头（双开 1.2 m），从走廊经暂放区南头划线通道进。西窗封堵或做遮光隔热，空调外机挂西墙；隔墙、门的防火等级按 GB 50174 由消防设计定；空调、UPS、机柜数量、漏水检测和是否做防静电地板待 IT 确认':
        'Servers / network racks and UPS. Moved on 27 Nov to the west half of the pilot material staging area, against the west outer wall, about 3.56 × 5.62 m; new east wall with a door at its south end (double, 1.2 m), reached from the corridor along the marked path across the south end of the staging area. West window sealed or given solar / thermal shading, condensing unit on the west wall; fire rating of walls and door per GB 50174, to be set by the fire designer; air conditioning, UPS, rack count, leak detection and raised anti-static floor to be confirmed by IT',
})

# 11-27 检验区并进东边通道
NOTES.update({'来料检测 / IQC，玻璃隔断围起来（11-27 改整面钢化玻璃，下部踢脚；与成品仓共用的南墙按成品仓做实体墙），贴西墙；11-27 东边原来那条走不通的通道（南头是成品仓北墙）并进来，L 形约 51 ㎡（需求 50 ㎡）。北墙两樘门：西头「待检进」（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，东段「合格出」（1.5 m 宽）对备料区，进出分开；合格品由地牛经主通道送到 3 号上架工作站（备料区南边那一排的西头），整托包材送整托 / 大件包材区。11-23 按车间设备清单摆设备：来料检设备 10 台、电脑 4 台放在检验台上（西墙 2 张、南墙 2 张、东墙 1 张，11-27 和量具柜一起挪到新东墙），东墙一个量具 / 样品柜；台子尺寸和位置是示意': "Incoming inspection / IQC, enclosed by glazed partitions (changed on 27 Nov to full-height toughened glass on a kick plate; the south wall shared with the finished-goods room is built solid like that room), against the west wall; on 27 Nov the dead-end passage on its east side (its south end hit the finished-goods room's north wall) was merged in, making an L-shaped room of about 51 m² (requirement 50 m²). Two doors in the north wall: 'to inspect — in' at the west end (1.8 m wide, moved to the west end on 17 Nov per the as-built drawing, leaving the east side for the nonconforming area) facing receiving, and 'passed — out' in the east part (1.5 m wide) facing the kitting area, so incoming and outgoing goods are kept apart; passed goods go by pallet truck along the main aisle to putaway workstation 3 (west end of the row south of the kitting area), full pallets of packaging to the full-pallet / bulky-packaging area. Equipment placed from the department list on 23 Nov: the 10 incoming-inspection instruments and 4 computers sit on inspection benches (2 along the west wall, 2 along the south wall, 1 on the east wall, moved with the gauge cabinet to the new east wall on 27 Nov), plus a gauge / sample cabinet on the east wall; bench sizes and positions are indicative"})

# 11-27 检验区并进东边通道（退让 0.5 m 后）
NOTES.update({'来料检测 / IQC，玻璃隔断围起来（11-27 改整面钢化玻璃，下部踢脚；与成品仓共用的南墙按成品仓做实体墙），贴西墙；11-27 东边原来那条走不通的通道（南头是成品仓北墙）并进来（东墙离大件包材货架背面、北墙离备料区推车位各留 0.5 m），L 形约 48 ㎡（需求 50 ㎡）。只留北门（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，待检进、合格出都走这扇门；合格品由地牛经主通道送到 3 号上架工作站（备料区南边那一排的西头），整托包材送整托 / 大件包材区。11-23 按车间设备清单摆设备：来料检设备 10 台、电脑 4 台放在检验台上（西墙 2 张、南墙 2 张、东墙 1 张，11-27 和量具柜一起挪到新东墙），东墙一个量具 / 样品柜；台子尺寸和位置是示意': "Incoming inspection / IQC, enclosed by glazed partitions (changed on 27 Nov to full-height toughened glass on a kick plate; the south wall shared with the finished-goods room is built solid like that room), against the west wall; on 27 Nov the dead-end passage on its east side (its south end hit the finished-goods room's north wall) was merged in (keeping 0.5 m from the backs of the bulky-packaging racks and from the kitting-area cart spot), making an L-shaped room of about 48 m² (requirement 50 m²). Only a north door (1.8 m wide, moved to the west end on 17 Nov per the as-built drawing, leaving the east side for the nonconforming area) facing receiving; goods to inspect come in and passed goods go out through this door; passed goods go by pallet truck along the main aisle to putaway workstation 3 (west end of the row south of the kitting area), full pallets of packaging to the full-pallet / bulky-packaging area. Equipment placed from the department list on 23 Nov: the 10 incoming-inspection instruments and 4 computers sit on inspection benches (2 along the west wall, 2 along the south wall, 1 on the east wall, moved with the gauge cabinet to the new east wall on 27 Nov), plus a gauge / sample cabinet on the east wall; bench sizes and positions are indicative"})

# 11-27 下午：保养维修 / 供料区之间加隔墙；AMR 充电不单独隔间
NAMES.update({'AMR 充电区': 'AMR charging area'})
NOTES.update({'东墙边一条最南头：供料区南墙到电房北墙，4.6 × 5.06 ≈ 23 ㎡，4 个充电位（车头朝东，充电桩贴东墙，车整台停在区里）；不单独隔间，朝东侧通道敞开，AMR 从通道转向后直着开进去、倒车出来': "South end of the east-wall strip, from the feeding area's south wall to the electrical room's north wall, 4.6 × 5.06 ≈ 23 m², 4 charging bays (nose east, chargers on the east wall, AMRs park fully inside the area); no separate room, open to the east aisle: AMRs turn in the aisle, drive straight in and reverse out"})

# 11-27 检验区改矩形、备料区不挡货梯
NOTES.update({'工单下达后系统先查齐套，齐了才放行备料；2 号工作站按工单把料配齐，一个工单一组，挂电子标签 / RFID 绑工单号，按去向分地面位，产线叫料时整套发出。去 28栋楼上：料箱放垂直输送机进箱口南边的两个齐套料箱架，再推进垂直输送机（28栋 这台只到 2F）；推车 1 个位（叉车通道北段东边，11-27 货梯门面前那个取消、不挡货梯）、整托 2 个位（货梯东墙以东），走货梯；货梯整个门面前到主通道留空。去 26栋：整托 / 推车 2 个位在叉车通道两边（西边那个在柱子北边，11-27 检验区改矩形后另一个挪到通道东边），从主通道往西经收货区出西北卷帘门（和收货错开时段），走室外到 26栋 西北卷帘门、货梯上楼（工作站挪过来以后由 4 个减到 2 个）；料箱齐套由仓储机器人送到南头空箱回流架，AMR 回程带到 26栋 垂直输送机东面的对接口。楼上空箱：28栋2F 用完的空箱从垂直输送机下来，放主通道北边、整托齐套位东边的空箱缓存架（约 16 箱，11-19c 工作站车道东移后从大件包材巷道北头挪过来），2 号站先用；用不完的由仓储机器人带到南头空箱回流架、AMR 带回 26栋 注塑机。货梯门前从门口到主通道整条留空，叉车通道从这里往南；主通道 2 m 一直往东接电池仓通道（11-19g 化学品间搬到楼外，不再拐弯），是东北角往西北卷帘门的疏散路线': "Once a work order is released the system first checks that all parts are available, and only then releases kitting; workstation 2 picks the parts per work order, one set per order, tagged with an electronic label / RFID bound to the order number and placed on floor positions by destination; when the line calls for material the whole set is issued. To Bldg 28 upstairs: totes go on the two kit tote racks south of the vertical-conveyor inlet and then into the conveyor (this one stops at 2F only); 1 trolley spot (east of the north stretch of the forklift aisle; the one in front of the freight lift was dropped on 27 Nov so nothing blocks the lift) and 2 pallet spots (east of the lift's east wall), via the lift; the whole lift front is kept clear down to the main aisle. To Bldg 26: 2 pallet / trolley spots, one on each side of the forklift aisle (the west one north of the column; the other moved east of the aisle on 27 Nov when inspection became a full rectangle); out along the main aisle west through receiving and the NW roller door (outside receiving hours), outdoors to the Bldg 26 NW roller door and up the freight lift (down from 4 to 2 spots after the workstations moved here); kit totes are taken by a storage robot to the empty-tote stand at the south end and the AMR brings them on its return trip to the dock on the east side of the Bldg 26 vertical conveyor. Upstairs empties: empties from Bldg 28 2F come down the vertical conveyor to the empty-tote buffer rack on the north side of the main aisle, east of the pallet kit spots (about 16 totes; moved there from the north end of the bulky-packaging aisle on 19 Nov when the workstation lanes shifted east), used first by station 2; the rest are taken by a storage robot to the empty-tote stand and by the AMR back to the Bldg 26 molding machines. The strip in front of the freight lift is kept clear from the door to the main aisle and the forklift aisle runs south from it; the 2 m main aisle runs straight east into the battery-store aisle (no turn since the chemical store moved out of the building on 19 Nov); it is the escape route from the NE corner to the NW roller door",
              '来料检测 / IQC，玻璃隔断围起来（11-27 改整面钢化玻璃，下部踢脚；与成品仓共用的南墙按成品仓做实体墙），贴西墙；11-27 东边原来那条走不通的通道（南头是成品仓北墙）并进来，整个检验区是一个矩形，约 50.6 ㎡（需求 50 ㎡；东墙离大件包材货架背面 0.5 m）。只留北门（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，待检进、合格出都走这扇门；合格品由地牛经主通道送到 3 号上架工作站（备料区南边那一排的西头），整托包材送整托 / 大件包材区。11-23 按车间设备清单摆设备：来料检设备 10 台、电脑 4 台放在检验台上（西墙 2 张、南墙 2 张、东墙 1 张，11-27 和量具柜一起挪到新东墙），东墙一个量具 / 样品柜；台子尺寸和位置是示意': "Incoming inspection / IQC, enclosed by glazed partitions (changed on 27 Nov to full-height toughened glass on a kick plate; the south wall shared with the finished-goods room is built solid like that room), against the west wall; on 27 Nov the dead-end passage on its east side (its south end hit the finished-goods room's north wall) was merged in, so the whole room is one rectangle of about 50.6 m² (requirement 50 m²; the east wall is 0.5 m from the backs of the bulky-packaging racks). Only a north door (1.8 m wide, moved to the west end on 17 Nov per the as-built drawing, leaving the east side for the nonconforming area) facing receiving; goods to inspect come in and passed goods go out through this door; passed goods go by pallet truck along the main aisle to putaway workstation 3 (west end of the row south of the kitting area), full pallets of packaging to the full-pallet / bulky-packaging area. Equipment placed from the department list on 23 Nov: the 10 incoming-inspection instruments and 4 computers sit on inspection benches (2 along the west wall, 2 along the south wall, 1 on the east wall, moved with the gauge cabinet to the new east wall on 27 Nov), plus a gauge / sample cabinet on the east wall; bench sizes and positions are indicative"})

# 11-27d 工作站操作区东扩到防静电房西墙（约 19.6 ㎡），大件包材东排北头单托格 PK10 撤掉（54 → 51 托位）
NOTES.update({
    '大件包材全放横梁式 3 层托盘货架（叉车机器人 F4U-1000 叉，举升 3.0 m、最上层横梁 2.7 m），三排共 51 托位：① 西排 PK01–PK02：lx 8.10–9.30，朝东，ly 33.0–37.7，2 格 12 托位（骑在 lx 8.81 柱列上，柱子在货架南北两头外面；离成品仓北墙 ≥ 0.5 m）；② 中排 PK03–PK05：lx 11.70–12.90，朝西，ly 31.05–38.1，3 格 18 托位，和西排夹着叉车通道北段（lx 9.30–11.70，2.4 m），一条巷道两面叉货；背后是 3 号上架工作站车道（车身离货架 0.1 m，装护栏），北头紧挨 3 号站操作台西头；③ 东排 PK06–PK09：lx 16.44–17.64，朝东，骑在 lx 17.68 柱列上，南边 3 格每格两托、北头 ly 38.07 柱子南边一个单托格，21 托位；东边叉车巷道 lx 17.64–20.04（到防静电房西墙面 2.4 m，柱子处约 2.0 m），北头到 ly 37.9 为止（再往北是工作站操作区，装护栏），叉车从叉车通道南头沿北主通道往东约 8 m 进来、原路倒出去（和仓储机器人错开，两家调度联锁）；背面是 2 号站车道。11-19l 用户截图圈 R4 北段机器人货架「这一排也要是大货包材」：11-19k 一度把东排改成包材机器人货架（R4 北段两面 272 箱位），用户要求改回大件包材。11-27 用户截图把工作站东边那块圈给工作站操作区：柱子北边那个单托格（原 PK10，3 托位）撤掉，54 → 51 托位。单托格净宽约 1.08 m，放 1.0 m 托盘余量小，要货架厂确认':
        'All bulky packaging goes on 3-level beam pallet racking (handled by the F4U-1000 forklift robot, 3.0 m lift, top beam 2.7 m), three rows, 51 positions in all: (1) west row PK01–PK02: lx 8.10–9.30, facing east, ly 33.0–37.7, 2 bays, 12 positions (straddling the lx 8.81 column line with the columns beyond both ends; ≥ 0.5 m from the FG room\'s north wall); (2) middle row PK03–PK05: lx 11.70–12.90, facing west, ly 31.05–38.1, 3 bays, 18 positions; with the west row it flanks the north stretch of the forklift aisle (lx 9.30–11.70, 2.4 m), so one aisle serves both faces; it backs onto the No. 3 put-away workstation lane (0.1 m from the robot bodies, with a guard rail), its north end right against the west end of the No. 3 bench; (3) east row PK06–PK09: lx 16.44–17.64, facing east, straddling the lx 17.68 column line, two pallets per bay in the 3 southern bays and one single-pallet bay south of the column at ly 38.07, 21 positions; the forklift aisle on its east side is lx 17.64–20.04 (2.4 m to the ESD room\'s west wall, about 2.0 m at the columns) and ends at ly 37.9 (the workstation area lies beyond it, behind a guard rail); the forklift comes about 8 m east along the north main aisle from the south end of the forklift aisle and backs out the same way (kept apart from the storage robots; the two dispatch systems are interlocked); its back faces the No. 2 workstation lane. 19 Nov (user circled the R4 north robot racking: "this row should be bulky packaging too"): the east row had briefly been turned into packaging robot racking (both faces of R4 north, 272 tote slots) and was changed back to bulky packaging at the user\'s request. 27 Nov (the user\'s screenshot marked the block east of the workstations as workstation area): the single-pallet bay north of the column (formerly PK10, 3 positions) was removed, 54 → 51 positions. A single-pallet bay is about 1.08 m clear, a small margin for a 1.0 m pallet, to be confirmed with the racking supplier',
    '11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 13.5、14.67、15.84；最西那条西边紧挨大件包材中排货架，最东那条东边是东排货架背面；11-19 为叉车通道放宽到 2.4 m 东移 0.7 m，11-19c 为 ACR 充电位再东移 1.33 m，11-19f 为大件包材巷道放到 2.4 m 车道间距改 1.17 m）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.17 m（车身之间 0.17 m），三张操作台连成一排；兼仓库办公，不单设办公桌。11-27 用户截图把东边圈进来：大件包材东排北头的单托格（原 PK10）和东边叉车巷道北头那块并进来，操作区东到防静电房西墙，约 19.6 ㎡（需求 15，此前 10）；南边对着叉车巷道北头装护栏、地面划线，人不进巷道':
        '18 Nov "move the workstation area north": the 3 workstations stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 13.5, 14.67, 15.84; the westernmost lane runs beside the middle row of bulky-packaging racking and the easternmost one beside the back of the east row; on 19 Nov the lanes moved 0.7 m east when the forklift aisle was widened to 2.4 m, another 1.33 m east for the storage-robot chargers, and were set 1.17 m apart so the bulky-packaging aisle could be 2.4 m) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting; 1.17 m apart (0.17 m between robot bodies), the three operator tables form one bench; doubles as the warehouse office, no separate desks. 27 Nov (the user\'s screenshot took in the block to the east): the single-pallet bay at the north end of the east bulky-packaging row (formerly PK10) and the north end of the forklift aisle east of it were added, so the area now runs east to the ESD room\'s west wall, about 19.6 m² (15 needed, 10 before); a guard rail and floor line face the north end of the forklift aisle to the south, and people keep out of the aisle',
})

# 11-27e ACR 充电位挪到南头原 AMR 间西段（北墙西段拆掉、东边护栏），叉车通道西边原充电区并回通道
NOTES.update({
    "仓储机器人 3 个充电位，在南头原 AMR 间西段（11-21 连廊改输送线后 AMR 不进 28栋，这一段空出来；11-27 从叉车通道西边挪过来）：西边是西南楼梯间，东边 lx 12.87 一道护栏隔开连廊进来去检修门的地牛 / 人行道，原 AMR 间北墙西段（lx 9.17–12.87，含原来封掉的那樘门）拆掉、朝南侧通道敞开。三个位东西一排（lx 9.9 / 11.0 / 12.1，间距 1.1 m），车头朝南，充电桩贴南外墙，车整台停在区里；机器人沿南主通道开到本位正北、转向朝南直着开进去，充完直着倒出来，紧挨南侧通道的待命位和入库取箱口，不再进叉车通道、不用和叉车联锁。约 15 ㎡":
        "The 3 storage-robot charging bays, in the west part of the former AMR room at the south end (free since 21 Nov, when the link became a conveyor and AMRs stopped entering Bldg 28; moved here on 27 Nov from beside the forklift aisle): the south-west stair room is to the west, and a guardrail at lx 12.87 separates it from the pallet-truck / walking route from the link to the service door. The west part of the former AMR room's north wall (lx 9.17–12.87, including the old sealed door) is removed, so the area opens onto the south aisle. The three bays are in an east–west row (lx 9.9 / 11.0 / 12.1, 1.1 m apart), robots park nose south with the chargers against the south outer wall, each robot wholly inside the area; a robot runs along the south main aisle to the point due north of its bay, turns south and drives straight in, and backs straight out when charged. It sits next to the standby bays and inbound pick points in the south aisle, robots no longer enter the forklift aisle and no interlock with the forklift is needed. About 15 m²",
    "叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门（2.4 m）→ 横穿北主通道西头 → lx 10.5–12.9 这一条（2.4 m，11-19「叉车通道要最少2.4m」）往北 → 备料区 → 主通道 → 货梯门前。11-19c ACR 充电位放进原通道西半边，通道和 3 条工作站车道一起东移 1.33 m；ly 31.0 以北原通道西半边（lx 9.17–10.5）仍归叉车，叉整托 / 大件包材区货架。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口；护栏在 2.4 m 以外，离机器人车身 0.1 m）。11-27 仓储机器人充电位挪到南头原 AMR 间，南段西边原充电区（lx 8.26–10.5、ly 27.2–31.0）并回通道，叉车出 AGV 门转弯更宽；仓储机器人不再进这条，只在北主通道西头和叉车交叉（两家调度联锁，要海康、海柔确认）；人尽量不走这条。11-19k 北段（ly 31 以北）西移到 lx 9.30–11.70（11-19l 再西移 0.36 m），两边是大件包材托盘货架（西排朝东、中排朝西），叉车在这一条里两面叉货；叉车还要沿北主通道往东约 8 m 进东排大件包材货架东边的巷道（lx 17.64–20.04），联锁范围跟着扩到那里":
        "For the forklift robot (F4U-1000) only: FG room east-wall AGV door (2.4 m) → across the west end of the north main aisle → north along lx 10.5–12.9 (2.4 m; 19 Nov \"the forklift aisle must be at least 2.4 m\") → kitting area → main aisle → in front of the freight lift. On 19 Nov the storage-robot chargers took the west half of the old aisle, and the aisle moved 1.33 m east together with the 3 workstation lanes; north of ly 31.0 the west half of the old aisle (lx 9.17–10.5) still belonged to the forklift. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations; the barrier is outside the 2.4 m, 0.1 m from the robot bodies). On 27 Nov the storage-robot chargers moved to the former AMR room at the south end, and the old charging strip on the west side of the south stretch (lx 8.26–10.5, ly 27.2–31.0) rejoined the aisle, giving the forklift more room to turn out of the AGV door; storage robots no longer enter this aisle and only cross the forklift at the west end of the north main aisle (the two dispatch systems interlock; to be confirmed with Hikrobot and Hai Robotics). People should avoid this aisle. 19 Nov (later): the north stretch (north of ly 31) moved west to lx 9.30–11.70 (another 0.36 m west in the last change), with bulky-packaging pallet racking on both sides (west row facing east, middle row facing west), so the forklift works both faces here; the forklift also runs about 8 m east along the north main aisle into the aisle on the east side of the east bulky-packaging row (lx 17.64–20.04), and the interlock covers that stretch too",
    "货架南头的动线通道：西头接出货装卸区，往东接南主通道一直到东边；北半边是仓储机器人的两条车道，南半边靠 AMR 间北墙是仓储机器人待命位（检修门东边 3 个；11-27 充电位挪进南边原 AMR 间西段，北墙西段拆掉，机器人从这里直着开进去充电）；6 条货架巷道南头都通到这里；11-19 起 26栋 成品托由地牛从 AMR 间检修门出来，沿这里西段（ly 7.6）到出货装卸区，过的时候这一段暂停派仓储机器人":
        "Circulation aisle at the south end of the racks: the west end joins the shipping area, the east end continues as the south main aisle; the north half carries the tote robots' two lanes, the south half against the AMR room's north wall has the tote robots' standby bays (3 east of the service door; on 27 Nov the charging bays moved into the west part of the former AMR room to the south, whose north wall there is removed, and robots drive straight in from this aisle to charge); all 6 rack aisles open onto it at their south ends. Since 19 Nov Bldg 26 finished-goods pallets come out of the AMR room's service door by pallet truck and run along the west end of this aisle (ly 7.6) to the shipping area; no tote robots are sent onto that stretch while they pass",
    "11-21 连廊改双层辊道输送线：AMR 不再过连廊、不进 28栋。原 AMR 间（lx 8.9–17.58）只剩连廊输送线穿过（lx 16.3–17.1，从南墙门洞直到北墙，穿北墙处开传递口、在入库线 ly 4.57 顶升移载转进去）和地牛 / 人从连廊西边走到北墙检修门（lx 13.1–14.35）那条路；原来 3 个 AMR 充电车位撤掉（AMR 充电位挪到 26栋 东南角）。11-27 西段（lx 8.9–12.87）改 ACR 充电区（仓储机器人 3 个充电位，北墙西段拆掉朝南侧通道敞开），和这一间之间在 lx 12.87（连廊门洞西沿）装一道护栏。入库输送线贴电房北墙（lx 16.3–24.4、ly 4.12–5.02）：上层满箱从西头往东送到两个取箱口，下层空箱从东头空箱口往西回到 lx 16.7 转进连廊下层送去 26栋":
        "Since 21 Nov the link is a two-level roller conveyor: AMRs no longer cross the link or enter Bldg 28. The former AMR room (lx 8.9–17.58) now only has the link conveyor running through it (lx 16.3–17.1, from the south-wall opening straight to the north wall, through a pass-through opening there, transferring onto the inbound conveyor at ly 4.57 by a lift-transfer unit) and the route for pallet trucks and people from the west side of the link to the north-wall service door (lx 13.1–14.35); the 3 former AMR charging bays are removed (the AMR chargers move to the south-east corner of Bldg 26). On 27 Nov its west part (lx 8.9–12.87) became the ACR charging area (the 3 storage-robot charging bays, with the north wall there removed so it opens onto the south aisle), separated from this room by a guardrail at lx 12.87 (the west edge of the link opening). The inbound conveyor runs along the electrical room's north wall (lx 16.3–24.4, ly 4.12–5.02): full totes on the upper level go east from the west end to the two pick points; empties on the lower level come back west from the empty-tote point at the east end to lx 16.7 and turn onto the lower level of the link conveyor to Bldg 26",
})

# ---- 11-27 晚：28栋3F 不要物料样品室，原实验室北段并进试产车间，3 条试产线加长到 14 m（floors_upper CAD_META / OTHER / CAD_TITLES）
NAMES.update({
    "28栋 3F · 试产车间、实验室、办公区": "Bldg 28 3F · pilot production, laboratory, open office",
    "试产车间、实验室、办公区": "Pilot production, laboratory, open office",
})
NOTES.update({
    "不砌墙：对走廊、电梯厅敞开，地面划线（装修图上这两面是单线隔断、东北角是挡风帘，不做）；"
    "11-27 不要物料样品室，那块（原实验室北段 ly 21.9–25.76，约 69 ㎡）并进来，3 条试产线往南加长到 14 m；"
    "南边和文控/法规/资料室、北头东段和验货房之间是那两间的墙。去验货房从电梯厅往东走试产车间北头":
        "Not walled: open to the corridor and lift lobby, floor-marked (the drawing's single-line partitions on these two sides and the NE air curtain are left out); "
        "on 27 Nov the material sample room was dropped and its space (north part of the former laboratory, ly 21.9–25.76, about 69 m²) joined the workshop, with the 3 pilot lines lengthened southwards to 14 m; "
        "the walls to the document control / regulatory records room (south) and the inspection room (north-east) belong to those rooms. The way to the inspection room runs east from the lift lobby across the north end",
    "11-27 挪到原物料样品室 + 原实验室南段（ly 14.15–21.9），用原物料样品室对走廊的门。"
    "文控、法规资料，加原大货/人资资料室的资料（人事档案用带锁柜单独放）；样品放留样室（不设物料样品室）":
        "Moved on 27 Nov into the former material sample room plus the south part of the former laboratory (ly 14.15–21.9), using the former sample room's corridor door. "
        "Document control and regulatory records plus the records from the former purchasing / HR records room (personnel files in separate locked cabinets); samples go to the retained-sample room (there is no material sample room)",
    "11-27：28栋3F 不设物料样品室，那块并进试产车间；物料样品放哪待法规部定":
        "27 Nov: no material sample room on Bldg 28 3F, its space joined pilot production; where material samples are kept is for Regulatory to decide",
    "11-27：原来并在物料样品室，随它一起去掉；PE 样品放哪待 PE部定":
        "27 Nov: it was part of the material sample room and is dropped with it; where PE samples are kept is for PE to decide",
})

# 11-27f 叉车通道南段西边原 ACR 充电区放大件包材托盘货架 PK10（6 托位）
NOTES.update({
    "大件包材全放横梁式 3 层托盘货架（叉车机器人 F4U-1000 叉，举升 3.0 m、最上层横梁 2.7 m），四组共 57 托位：① 西排 PK01–PK02：lx 8.10–9.30，朝东，ly 33.0–37.7，2 格 12 托位（骑在 lx 8.81 柱列上，柱子在货架南北两头外面；离成品仓北墙 ≥ 0.5 m）；② 中排 PK03–PK05：lx 11.70–12.90，朝西，ly 31.05–38.1，3 格 18 托位，和西排夹着叉车通道北段（lx 9.30–11.70，2.4 m），一条巷道两面叉货；背后是 3 号上架工作站车道（车身离货架 0.1 m，装护栏），北头紧挨 3 号站操作台西头；③ 东排 PK06–PK09：lx 16.44–17.64，朝东，骑在 lx 17.68 柱列上，南边 3 格每格两托、北头 ly 38.07 柱子南边一个单托格，21 托位；东边叉车巷道 lx 17.64–20.04（到防静电房西墙面 2.4 m，柱子处约 2.0 m），北头到 ly 37.9 为止（再往北是工作站操作区，装护栏），叉车从叉车通道南头沿北主通道往东约 8 m 进来、原路倒出去（和仓储机器人错开，两家调度联锁）；背面是 2 号站车道；④ 南边 PK10：lx 8.81–10.01，朝东，ly 27.85–30.20，1 格 6 托位，在成品仓东墙和叉车通道南段之间（原 ACR 充电区，11-27 充电位挪到南头原 AMR 间后放这里），叉车在通道南段朝西叉；南头让开仓储机器人在北主通道掉头的范围，离 AGV 门 0.65 m。11-19l 用户截图圈 R4 北段机器人货架「这一排也要是大货包材」：11-19k 一度把东排改成包材机器人货架（R4 北段两面 272 箱位），用户要求改回大件包材。11-27 用户截图把工作站东边那块圈给工作站操作区：柱子北边那个单托格（原 PK10，3 托位）撤掉，54 → 51 托位。单托格净宽约 1.08 m，放 1.0 m 托盘余量小，要货架厂确认":
        "All bulky packaging goes on 3-level beam pallet racking (handled by the F4U-1000 forklift robot, 3.0 m lift, top beam 2.7 m), four groups, 57 positions in all: (1) west row PK01–PK02: lx 8.10–9.30, facing east, ly 33.0–37.7, 2 bays, 12 positions (straddling the lx 8.81 column line with the columns beyond both ends; ≥ 0.5 m from the FG room's north wall); (2) middle row PK03–PK05: lx 11.70–12.90, facing west, ly 31.05–38.1, 3 bays, 18 positions; with the west row it flanks the north stretch of the forklift aisle (lx 9.30–11.70, 2.4 m), so one aisle serves both faces; it backs onto the No. 3 put-away workstation lane (0.1 m from the robot bodies, with a guard rail), its north end right against the west end of the No. 3 bench; (3) east row PK06–PK09: lx 16.44–17.64, facing east, straddling the lx 17.68 column line, two pallets per bay in the 3 southern bays and one single-pallet bay south of the column at ly 38.07, 21 positions; the forklift aisle on its east side is lx 17.64–20.04 (2.4 m to the ESD room's west wall, about 2.0 m at the columns) and ends at ly 37.9 (the workstation area lies beyond it, behind a guard rail); the forklift comes about 8 m east along the north main aisle from the south end of the forklift aisle and backs out the same way (kept apart from the storage robots; the two dispatch systems are interlocked); its back faces the No. 2 workstation lane; (4) south PK10: lx 8.81–10.01, facing east, ly 27.85–30.20, 1 bay, 6 positions, between the FG room's east wall and the south stretch of the forklift aisle (the former ACR charging area; placed here on 27 Nov after the chargers moved to the former AMR room at the south end); the forklift picks it facing west from the south stretch; its south end keeps clear of where storage robots turn on the north main aisle, 0.65 m from the AGV door. 19 Nov (user circled the R4 north robot racking: \"this row should be bulky packaging too\"): the east row had briefly been turned into packaging robot racking (both faces of R4 north, 272 tote slots) and was changed back to bulky packaging at the user's request. 27 Nov (the user's screenshot marked the block east of the workstations as workstation area): the single-pallet bay north of the column (formerly PK10, 3 positions) was removed, 54 → 51 positions. A single-pallet bay is about 1.08 m clear, a small margin for a 1.0 m pallet, to be confirmed with the racking supplier",
    "叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门（2.4 m）→ 横穿北主通道西头 → lx 10.5–12.9 这一条（2.4 m，11-19「叉车通道要最少2.4m」）往北 → 备料区 → 主通道 → 货梯门前。11-19c ACR 充电位放进原通道西半边，通道和 3 条工作站车道一起东移 1.33 m；ly 31.0 以北原通道西半边（lx 9.17–10.5）仍归叉车，叉整托 / 大件包材区货架。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口；护栏在 2.4 m 以外，离机器人车身 0.1 m）。11-27 仓储机器人充电位挪到南头原 AMR 间，南段西边原充电区放一格大件包材托盘货架 PK10（6 托位，朝东，叉车在南段朝西叉）；仓储机器人不再进这条，只在北主通道西头和叉车交叉（两家调度联锁，要海康、海柔确认）；人尽量不走这条。11-19k 北段（ly 31 以北）西移到 lx 9.30–11.70（11-19l 再西移 0.36 m），两边是大件包材托盘货架（西排朝东、中排朝西），叉车在这一条里两面叉货；叉车还要沿北主通道往东约 8 m 进东排大件包材货架东边的巷道（lx 17.64–20.04），联锁范围跟着扩到那里":
        "For the forklift robot (F4U-1000) only: FG room east-wall AGV door (2.4 m) → across the west end of the north main aisle → north along lx 10.5–12.9 (2.4 m; 19 Nov \"the forklift aisle must be at least 2.4 m\") → kitting area → main aisle → in front of the freight lift. On 19 Nov the storage-robot chargers took the west half of the old aisle, and the aisle moved 1.33 m east together with the 3 workstation lanes; north of ly 31.0 the west half of the old aisle (lx 9.17–10.5) still belonged to the forklift. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations; the barrier is outside the 2.4 m, 0.1 m from the robot bodies). On 27 Nov the storage-robot chargers moved to the former AMR room at the south end, and one bay of bulky-packaging pallet racking, PK10 (6 positions, facing east), took the old charging strip on the west side of the south stretch; the forklift picks it facing west from the south stretch. Storage robots no longer enter this aisle and only cross the forklift at the west end of the north main aisle (the two dispatch systems interlock; to be confirmed with Hikrobot and Hai Robotics). People should avoid this aisle. 19 Nov (later): the north stretch (north of ly 31) moved west to lx 9.30–11.70 (another 0.36 m west in the last change), with bulky-packaging pallet racking on both sides (west row facing east, middle row facing west), so the forklift works both faces here; the forklift also runs about 8 m east along the north main aisle into the aisle on the east side of the east bulky-packaging row (lx 17.64–20.04), and the interlock covers that stretch too",
})

NOTES.update({   # 11-27 下午 检验区改回实体墙，北墙开大观察窗
    '来料检测 / IQC，实体隔墙围起来（11-27 一度改整面玻璃，同日改回实体墙），北墙门东边开一扇大观察窗（4.2 m 宽，窗台 0.9 m、窗顶 2.4 m），从收货区、主通道能看到检验作业；贴西墙；11-27 东边原来那条走不通的通道（南头是成品仓北墙）并进来，整个检验区是一个矩形，约 50.6 ㎡（需求 50 ㎡；东墙离大件包材货架背面 0.5 m）。只留北门（1.8 m 宽，11-17 按实测挪到西头，东边留给不合格品区）对收货区，待检进、合格出都走这扇门；合格品由地牛经主通道送到 3 号上架工作站（备料区南边那一排的西头），整托包材送整托 / 大件包材区。11-23 按车间设备清单摆设备：来料检设备 10 台、电脑 4 台放在检验台上（西墙 2 张、南墙 2 张、东墙 1 张，11-27 和量具柜一起挪到新东墙），东墙一个量具 / 样品柜；台子尺寸和位置是示意':
        "Incoming inspection / IQC, enclosed by solid partition walls (briefly changed to full-height glass on 27 Nov, back to solid walls the same day), with a large viewing window in the north wall east of the door (4.2 m wide, sill 0.9 m, head 2.4 m) so the inspection work can be seen from the receiving area and the main aisle; against the west wall; on 27 Nov the dead-end passage on its east side (its south end hit the finished-goods room's north wall) was merged in, so the whole room is one rectangle of about 50.6 m² (requirement 50 m²; the east wall is 0.5 m from the backs of the bulky-packaging racks). Only a north door (1.8 m wide, moved to the west end on 17 Nov per the as-built drawing, leaving the east side for the nonconforming area) facing receiving; goods to inspect come in and passed goods go out through this door; passed goods go by pallet truck along the main aisle to putaway workstation 3 (west end of the row south of the kitting area), full pallets of packaging to the full-pallet / bulky-packaging area. Equipment placed from the department list on 23 Nov: the 10 incoming-inspection instruments and 4 computers sit on inspection benches (2 along the west wall, 2 along the south wall, 1 on the east wall, moved with the gauge cabinet to the new east wall on 27 Nov), plus a gauge / sample cabinet on the east wall; bench sizes and positions are indicative",
})

# 11-27h 东排大件包材 PK06–09 挪到防静电房西墙边（看效果；柱子在巷道里）
NOTES.update({
    '大件包材全放横梁式 3 层托盘货架（叉车机器人 F4U-1000 叉，举升 3.0 m、最上层横梁 2.7 m），三排共 51 托位：① 西排 PK01–PK02：lx 8.10–9.30，朝东，ly 33.0–37.7，2 格 12 托位（骑在 lx 8.81 柱列上，柱子在货架南北两头外面；离成品仓北墙 ≥ 0.5 m）；② 中排 PK03–PK05：lx 11.70–12.90，朝西，ly 31.05–38.1，3 格 18 托位，和西排夹着叉车通道北段（lx 9.30–11.70，2.4 m），一条巷道两面叉货；背后是 3 号上架工作站车道（车身离货架 0.1 m，装护栏），北头紧挨 3 号站操作台西头；③ 东排 PK06–PK09：11-27 用户「照挪看效果」挪到防静电房西墙边，lx 18.34–19.54（离墙面 0.5 m、离 lx 17.68 柱列柱面 0.3 m），朝西，南边 3 格每格两托、北头一个单托格，21 托位；叉车巷道换到货架西边 lx 16.44–18.34（1.9 m，西边紧挨 2 号站车道，装护栏），北头到 ly 37.9 为止（再往北是工作站操作区）。问题：lx 17.68 柱列的两根柱子（ly 31.19–31.61、38.07–38.49）立在这条巷道里，柱子西边只剩 0.88 m，叉车（车宽 1.04 m）过不去——叉车从北主通道进来只叉得到最南的 PK06（6 托位），PK07–PK09（15 托位）叉不到；巷道 1.9 m 也小于叉车通道 2.4 m 的要求（F4U-1000 最小 1.8 m）。此前东排骑在柱列上（lx 16.44–17.64，朝东），巷道在东边 lx 17.64–20.04，里面没有柱子。11-19l 用户截图圈 R4 北段机器人货架「这一排也要是大货包材」：11-19k 一度把东排改成包材机器人货架（R4 北段两面 272 箱位），用户要求改回大件包材。11-27 用户截图把工作站东边那块圈给工作站操作区：柱子北边那个单托格（原 PK10，3 托位）撤掉，54 → 51 托位。单托格净宽约 1.08 m，放 1.0 m 托盘余量小，要货架厂确认':
        'All bulky packaging goes on 3-level beam pallet racking (handled by the F4U-1000 forklift robot, 3.0 m lift, top beam 2.7 m), three rows, 51 positions in all: (1) west row PK01–PK02: lx 8.10–9.30, facing east, ly 33.0–37.7, 2 bays, 12 positions (straddling the lx 8.81 column line with the columns beyond both ends; ≥ 0.5 m from the FG room\'s north wall); (2) middle row PK03–PK05: lx 11.70–12.90, facing west, ly 31.05–38.1, 3 bays, 18 positions; with the west row it flanks the north stretch of the forklift aisle (lx 9.30–11.70, 2.4 m), so one aisle serves both faces; it backs onto the No. 3 put-away workstation lane (0.1 m from the robot bodies, with a guard rail), its north end right against the west end of the No. 3 bench; (3) east row PK06–PK09: on 27 Nov (user: "move it anyway and let me see") moved against the ESD room\'s west wall, lx 18.34–19.54 (0.5 m from the wall face, 0.3 m from the faces of the lx 17.68 columns), facing west, two pallets per bay in the 3 southern bays and one single-pallet bay at the north end, 21 positions; its forklift aisle is now on the west side, lx 16.44–18.34 (1.9 m, with the No. 2 workstation lane right beside it behind a guard rail), ending at ly 37.9 (the workstation area lies beyond). Problem: two columns of the lx 17.68 line (ly 31.19–31.61 and 38.07–38.49) stand in this aisle, leaving only 0.88 m west of them, too narrow for the forklift (1.04 m wide) — coming in from the north main aisle it can reach only the southernmost bay PK06 (6 positions), not PK07–PK09 (15 positions); a 1.9 m aisle is also below the 2.4 m forklift-aisle requirement (F4U-1000 minimum 1.8 m). Before this the east row straddled the column line (lx 16.44–17.64, facing east) with its aisle on the east side, lx 17.64–20.04, clear of columns. 19 Nov (user circled the R4 north robot racking: "this row should be bulky packaging too"): the east row had briefly been turned into packaging robot racking (both faces of R4 north, 272 tote slots) and was changed back to bulky packaging at the user\'s request. 27 Nov (the user\'s screenshot marked the block east of the workstations as workstation area): the single-pallet bay north of the column (formerly PK10, 3 positions) was removed, 54 → 51 positions. A single-pallet bay is about 1.08 m clear, a small margin for a 1.0 m pallet, to be confirmed with the racking supplier',
    '叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门（2.4 m）→ 横穿北主通道西头 → lx 10.5–12.9 这一条（2.4 m，11-19「叉车通道要最少2.4m」）往北 → 备料区 → 主通道 → 货梯门前。11-19c ACR 充电位放进原通道西半边，通道和 3 条工作站车道一起东移 1.33 m；ly 31.0 以北原通道西半边（lx 9.17–10.5）仍归叉车，叉整托 / 大件包材区货架。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口；护栏在 2.4 m 以外，离机器人车身 0.1 m）。11-27 仓储机器人充电位挪到南头原 AMR 间，南段西边原充电区（lx 8.26–10.5、ly 27.2–31.0）并回通道，叉车出 AGV 门转弯更宽；仓储机器人不再进这条，只在北主通道西头和叉车交叉（两家调度联锁，要海康、海柔确认）；人尽量不走这条。11-19k 北段（ly 31 以北）西移到 lx 9.30–11.70（11-19l 再西移 0.36 m），两边是大件包材托盘货架（西排朝东、中排朝西），叉车在这一条里两面叉货；叉车还要沿北主通道往东约 6 m 进东排大件包材货架西边的巷道（lx 16.44–18.34，11-27 东排挪到防静电房墙边以后；柱子挡着，只到得了最南一格），联锁范围跟着扩到那里':
        'For the forklift robot (F4U-1000) only: FG room east-wall AGV door (2.4 m) → across the west end of the north main aisle → north along lx 10.5–12.9 (2.4 m; 19 Nov "the forklift aisle must be at least 2.4 m") → kitting area → main aisle → in front of the freight lift. On 19 Nov the storage-robot chargers took the west half of the old aisle, and the aisle moved 1.33 m east together with the 3 workstation lanes; north of ly 31.0 the west half of the old aisle (lx 9.17–10.5) still belonged to the forklift. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations; the barrier is outside the 2.4 m, 0.1 m from the robot bodies). On 27 Nov the storage-robot chargers moved to the former AMR room at the south end, and the old charging strip on the west side of the south stretch (lx 8.26–10.5, ly 27.2–31.0) rejoined the aisle, giving the forklift more room to turn out of the AGV door; storage robots no longer enter this aisle and only cross the forklift at the west end of the north main aisle (the two dispatch systems interlock; to be confirmed with Hikrobot and Hai Robotics). People should avoid this aisle. 19 Nov (later): the north stretch (north of ly 31) moved west to lx 9.30–11.70 (another 0.36 m west in the last change), with bulky-packaging pallet racking on both sides (west row facing east, middle row facing west), so the forklift works both faces here; the forklift also runs about 6 m east along the north main aisle into the aisle on the west side of the east bulky-packaging row (lx 16.44–18.34, since the row moved against the ESD room wall on 27 Nov; columns stand in it, so only the southernmost bay can be reached), and the interlock covers that stretch too',
    '11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 13.5、14.67、15.84；最西那条西边紧挨大件包材中排货架，最东那条东边是东排大件包材的叉车巷道（11-27 东排挪到防静电房墙边，此前是东排货架背面），装护栏；11-19 为叉车通道放宽到 2.4 m 东移 0.7 m，11-19c 为 ACR 充电位再东移 1.33 m，11-19f 为大件包材巷道放到 2.4 m 车道间距改 1.17 m）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.17 m（车身之间 0.17 m），三张操作台连成一排；兼仓库办公，不单设办公桌。11-27 用户截图把东边圈进来：大件包材东排北头的单托格（原 PK10）和东边叉车巷道北头那块并进来，操作区东到防静电房西墙，约 19.6 ㎡（需求 15，此前 10）；南边对着叉车巷道北头装护栏、地面划线，人不进巷道':
        '18 Nov "move the workstation area north": the 3 workstations stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 13.5, 14.67, 15.84; the westernmost lane runs beside the middle row of bulky-packaging racking and the easternmost one beside the forklift aisle of the east bulky-packaging row (before the row moved against the ESD room wall on 27 Nov, beside the back of that row), with a guard rail; on 19 Nov the lanes moved 0.7 m east when the forklift aisle was widened to 2.4 m, another 1.33 m east for the storage-robot chargers, and were set 1.17 m apart so the bulky-packaging aisle could be 2.4 m) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting; 1.17 m apart (0.17 m between robot bodies), the three operator tables form one bench; doubles as the warehouse office, no separate desks. 27 Nov (the user\'s screenshot took in the block to the east): the single-pallet bay at the north end of the east bulky-packaging row (formerly PK10) and the north end of the forklift aisle east of it were added, so the area now runs east to the ESD room\'s west wall, about 19.6 m² (15 needed, 10 before); a guard rail and floor line face the north end of the forklift aisle to the south, and people keep out of the aisle',
})

# 11-27i 中排大件包材东移 1.02 m、工作站车道间距 1.1 m、叉车借最东车道叉贴墙东排
NOTES.update({
    '大件包材全放横梁式 3 层托盘货架（叉车机器人 F4U-1000 叉，举升 3.0 m、最上层横梁 2.7 m），三排共 51 托位：① 西排 PK01–PK02：lx 8.10–9.30，朝东，ly 33.0–37.7，2 格 12 托位（骑在 lx 8.81 柱列上，柱子在货架南北两头外面；离成品仓北墙 ≥ 0.5 m）；② 中排 PK03–PK05：lx 12.72–13.92（11-27 用户截图在 3 号站车道那条标「大包材架」→ 往东挪 1.02 m，往南挪 0.26 m 让开备料区推车位），朝西，ly 30.79–37.84，3 格 18 托位，和西排夹着叉车通道北段（lx 9.30–12.72，放宽到 3.42 m），一条巷道两面叉货；背后是 3 号上架工作站车道（车身离货架 0.1 m，装护栏）；③ 东排 PK06–PK09：11-27 用户「照挪看效果」挪到防静电房西墙边，lx 18.34–19.54（离墙面 0.5 m、离 lx 17.68 柱列柱面 0.3 m），朝西，南边 3 格每格两托、北头一个单托格，21 托位；北头到 ly 37.9 为止（再往北是工作站操作区）。货架西边没有单独的叉车巷道：柱列两根柱子（lx 17.32–18.04，ly 31.19–31.61、38.07–38.49）在货架前面，叉车从北主通道开进最东那条工作站车道（2 号站，lx 16.72），从柱子西边过（离柱约 0.1 m），到格前转向朝东叉货（格前 lx 16.54–18.34 = 1.8 m，正好是 F4U-1000 的最小通道，低于叉车通道 2.4 m 的要求）；叉车要进时系统先停 1 号、2 号站车道、清空再放行（两家调度联锁，要海康、海柔确认），这条车道和货架之间不装护栏。此前东排骑在柱列上（lx 16.44–17.64，朝东），东边 lx 17.64–20.04 是它专用的叉车巷道。11-19l 用户截图圈 R4 北段机器人货架「这一排也要是大货包材」：11-19k 一度把东排改成包材机器人货架（R4 北段两面 272 箱位），用户要求改回大件包材。11-27 用户截图把工作站东边那块圈给工作站操作区：柱子北边那个单托格（原 PK10，3 托位）撤掉，54 → 51 托位。单托格净宽约 1.08 m，放 1.0 m 托盘余量小，要货架厂确认':
        'All bulky packaging goes on 3-level beam pallet racking (handled by the F4U-1000 forklift robot, 3.0 m lift, top beam 2.7 m), three rows, 51 positions in all: (1) west row PK01–PK02: lx 8.10–9.30, facing east, ly 33.0–37.7, 2 bays, 12 positions (straddling the lx 8.81 column line with the columns beyond both ends; ≥ 0.5 m from the FG room\'s north wall); (2) middle row PK03–PK05: lx 12.72–13.92 (27 Nov: the user\'s screenshot marked the No. 3 workstation lane as "bulky packaging racking", so the row moved 1.02 m east, and 0.26 m south to clear the kitting cart position), facing west, ly 30.79–37.84, 3 bays, 18 positions; with the west row it flanks the north stretch of the forklift aisle (lx 9.30–12.72, now 3.42 m), so one aisle serves both faces; it backs onto the No. 3 put-away workstation lane (0.1 m from the robot bodies, with a guard rail); (3) east row PK06–PK09: on 27 Nov (user: "move it anyway and let me see") moved against the ESD room\'s west wall, lx 18.34–19.54 (0.5 m from the wall face, 0.3 m from the faces of the lx 17.68 columns), facing west, two pallets per bay in the 3 southern bays and one single-pallet bay at the north end, 21 positions; it ends at ly 37.9 (the workstation area lies beyond). There is no separate forklift aisle on its west side: two columns of that line (lx 17.32–18.04, ly 31.19–31.61 and 38.07–38.49) stand in front of the rack, so the forklift drives from the north main aisle into the easternmost workstation lane (No. 2 station, lx 16.72), passes west of the columns (about 0.1 m clear), and turns east at the bay to pick (lx 16.54–18.34 in front of the bays = 1.8 m, exactly the F4U-1000 minimum and below the 2.4 m forklift-aisle requirement); before the forklift enters, the system stops and clears the No. 1 and No. 2 station lanes (the two dispatch systems are interlocked; to be confirmed with Hikrobot and Hai Robotics), and there is no guard rail between that lane and the rack. Before this the east row straddled the column line (lx 16.44–17.64, facing east) with its own forklift aisle on the east side, lx 17.64–20.04. 19 Nov (user circled the R4 north robot racking: "this row should be bulky packaging too"): the east row had briefly been turned into packaging robot racking (both faces of R4 north, 272 tote slots) and was changed back to bulky packaging at the user\'s request. 27 Nov (the user\'s screenshot marked the block east of the workstations as workstation area): the single-pallet bay north of the column (formerly PK10, 3 positions) was removed, 54 → 51 positions. A single-pallet bay is about 1.08 m clear, a small margin for a 1.0 m pallet, to be confirmed with the racking supplier',
    '叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门（2.4 m）→ 横穿北主通道西头 → lx 10.5–12.9 这一条（2.4 m，11-19「叉车通道要最少2.4m」）往北 → 备料区 → 主通道 → 货梯门前。11-19c ACR 充电位放进原通道西半边，通道和 3 条工作站车道一起东移 1.33 m；ly 31.0 以北原通道西半边（lx 9.17–10.5）仍归叉车，叉整托 / 大件包材区货架。地面画线、和东边仓储机器人车道之间装防撞护栏（工作站那头留口；护栏在 2.4 m 以外，离机器人车身 0.1 m）。11-27 仓储机器人充电位挪到南头原 AMR 间，南段西边原充电区（lx 8.26–10.5、ly 27.2–31.0）并回通道，叉车出 AGV 门转弯更宽；仓储机器人不再进这条，只在北主通道西头和叉车交叉（两家调度联锁，要海康、海柔确认）；人尽量不走这条。11-19k 北段（ly 31 以北）西移到 lx 9.30–11.70（11-19l 再西移 0.36 m），两边是大件包材托盘货架（西排朝东、中排朝西），叉车在这一条里两面叉货（11-27 中排东移 1.02 m，北段放宽到 lx 9.30–12.72）；叉车还要沿北主通道往东进最东那条工作站车道（lx 16.72），从柱子西边过去叉东排大件包材（11-27 东排挪到防静电房墙边以后），进车道前先停 1 号、2 号站车道（联锁）':
        'For the forklift robot (F4U-1000) only: FG room east-wall AGV door (2.4 m) → across the west end of the north main aisle → north along lx 10.5–12.9 (2.4 m; 19 Nov "the forklift aisle must be at least 2.4 m") → kitting area → main aisle → in front of the freight lift. On 19 Nov the storage-robot chargers took the west half of the old aisle, and the aisle moved 1.33 m east together with the 3 workstation lanes; north of ly 31.0 the west half of the old aisle (lx 9.17–10.5) still belonged to the forklift. Floor markings and an impact barrier between it and the storage-robot lanes to the east (open at the workstations; the barrier is outside the 2.4 m, 0.1 m from the robot bodies). On 27 Nov the storage-robot chargers moved to the former AMR room at the south end, and the old charging strip on the west side of the south stretch (lx 8.26–10.5, ly 27.2–31.0) rejoined the aisle, giving the forklift more room to turn out of the AGV door; storage robots no longer enter this aisle and only cross the forklift at the west end of the north main aisle (the two dispatch systems interlock; to be confirmed with Hikrobot and Hai Robotics). People should avoid this aisle. 19 Nov (later): the north stretch (north of ly 31) moved west to lx 9.30–11.70 (another 0.36 m west in the last change), with bulky-packaging pallet racking on both sides (west row facing east, middle row facing west), so the forklift works both faces here (on 27 Nov the middle row moved 1.02 m east, widening the north stretch to lx 9.30–12.72); the forklift also runs east along the north main aisle into the easternmost workstation lane (lx 16.72) and passes west of the columns to reach the east bulky-packaging row (since that row moved against the ESD room wall on 27 Nov); before it enters, the No. 1 and No. 2 station lanes are stopped (interlock)',
    '11-18「把工作站操作区往北挪」：3 台工作站挪到备料区南边一排、朝北，操作员面朝南，背后就是 2 m 主通道；机器人各走一条车道（lx 14.52、15.62、16.72：11-27 中排大件包材东移 1.02 m 后车道跟着东移、间距收到 1.1 m（车身之间 0.1 m，要海柔确认），最东那条离柱子 0.1 m；最西那条西边紧挨大件包材中排货架（装护栏），最东那条东边是东排大件包材，叉车取东排时借这条车道（联锁）；此前 lx 13.5、14.67、15.84）从北主通道直接开上来停靠。从西往东 3 号上架、1 号包材拣选、2 号备料拣选，站距 1.1 m，三张操作台连成一排；兼仓库办公，不单设办公桌。11-27 用户截图把东边圈进来：大件包材东排北头的单托格（原 PK10）和东边叉车巷道北头那块并进来，操作区东到防静电房西墙，约 19.6 ㎡（需求 15，此前 10）；南边对着叉车巷道北头装护栏、地面划线，人不进巷道':
        '18 Nov "move the workstation area north": the 3 workstations stand in a row along the south side of the kitting area, facing north, with the operators facing south and the 2 m main aisle behind them; each robot has its own lane (lx 14.52, 15.62, 16.72: on 27 Nov, after the middle row of bulky-packaging racking moved 1.02 m east, the lanes moved east with it and were set 1.1 m apart (0.1 m between robot bodies, to be confirmed with Hai Robotics), the easternmost 0.1 m from the columns; the westernmost lane runs beside the middle bulky-packaging row (with a guard rail) and the easternmost beside the east bulky-packaging row, which the forklift reaches through that lane (interlocked); previously lx 13.5, 14.67, 15.84) and drives straight up from the north main aisle to dock. From west to east: No. 3 put-away, No. 1 packaging pick, No. 2 kitting, 1.1 m apart; the three operator tables form one bench; doubles as the warehouse office, no separate desks. 27 Nov (the user\'s screenshot took in the block to the east): the single-pallet bay at the north end of the east bulky-packaging row (formerly PK10) and the north end of the forklift aisle east of it were added, so the area now runs east to the ESD room\'s west wall, about 19.6 m² (15 needed, 10 before); a guard rail and floor line face the north end of the forklift aisle to the south, and people keep out of the aisle',
})


# 11-27 晚 28栋1F「南侧通道是不是不需要那么宽了」→「做地牛专用道」：南侧通道西段收到 3.3 m，南边 1.6 m 做地牛道
NAMES.update({"地牛道": "Pallet-truck lane"})


def _derive(old_zh, new_zh, old_en, new_en):
    n = 0
    for k, v in list(NOTES.items()):
        if old_zh in k and old_en in v:
            NOTES[k.replace(old_zh, new_zh)] = v.replace(old_en, new_en)
            n += 1
    assert n, old_zh


_derive("经 1F 室内连廊、AMR 间、南侧通道从这里进来", "经 1F 室内连廊、原 AMR 间、地牛道从这里进来",
        "via the 1F indoor link, AMR room and south aisle", "via the 1F indoor link, the former AMR room and the pallet-truck lane")
_derive("进 28栋 AMR 间、出北墙检修门、沿南侧通道到成品仓", "进 28栋 原 AMR 间、出北墙检修门、沿地牛道到成品仓",
        "into the Bldg 28 AMR room, out through its north-wall service door and along the south aisle to the FG room",
        "into the former Bldg 28 AMR room, out through its north-wall service door and along the pallet-truck lane to the FG room")
NOTES.update({
    "货架南头的动线通道：西头接出货装卸区，往东接南主通道一直到东边；仓储机器人一来一回两条车道（2.2 m），6 条货架巷道南头都通到这里；车道南边留约 0.8 m 给机器人原地转身，再往南是地牛道。东段输送线前是取箱口和待命位（检修门东边 3 个）；充电位在南边原 AMR 间西段，机器人从车道直着往南、横穿地牛道开进去。"
    "11-27 西段南边原来空着的约 3.2 m（以前放充电位）收出来做地牛道，这里从 5.7 m 收到 3.3 m；26栋 成品托不再走这里的南车道":
        "Circulation aisle at the south end of the racks: the west end joins the shipping area, the east end continues as the south main aisle; two storage-robot lanes, one each way (2.2 m), with all 6 rack aisles opening onto it at their south ends; about 0.8 m is left south of the lanes for robots turning on the spot, and the pallet-truck lane lies beyond that. "
        "In front of the conveyor at the east end are the pick points and standby bays (3 east of the service door); the charging bays are in the west part of the former AMR room to the south, and robots drive straight south from the lanes across the pallet-truck lane into them. "
        "On 27 Nov the empty strip of about 3.2 m on the south side of the west part (formerly the charging bays) was taken out to make the pallet-truck lane, so this aisle went from 5.7 m to 3.3 m; Bldg 26 finished-goods pallets no longer use the south lane here",
    "26栋 楼上下来的成品托（人拉地牛）专用，人也走这条：从连廊西边的地牛 / 人行道进原 AMR 间、出北墙检修门（约 1.25 m），往北 0.8 m 拐向西，沿这条 1.6 m 的道到出货装卸区，再进成品仓南门放成品待放行区。北边是南侧通道（仓储机器人车道，地面黄线分开），南边是 ACR 充电区。"
    "地牛不上仓储机器人的车道：只有充电位进出口那一段（lx 9.3–12.75，地面画斑马线）和机器人交叉，地牛过的时候系统让要进 / 出充电位的机器人在车道上等，别的机器人照常跑（11-19 到 11-27 地牛走南车道，每过一托要停南车道西段）":
        "For finished-goods pallets coming down from the Bldg 26 upper floors (hand pallet truck), also used by people on foot: from the pallet-truck / walking lane on the west side of the link into the former AMR room, out through the north-wall service door (about 1.25 m), 0.8 m north and then west along this 1.6 m lane to the shipping area, and on through the FG room's south door to the release-hold area. "
        "The south aisle (storage-robot lanes, separated by a yellow floor line) is to the north and the ACR charging area to the south. "
        "Pallet trucks stay off the storage robots' lanes: they cross the robots only at the way into the charging bays (lx 9.3–12.75, zebra-marked); while a pallet truck passes, robots about to enter or leave a charging bay wait in the lane and all other robots carry on (from 19 to 27 Nov pallet trucks used the south lane, which had to be stopped at its west end for every pallet)",
    "仓储机器人 3 个充电位，在南头原 AMR 间西段（11-21 连廊改输送线后 AMR 不进 28栋，这一段空出来；11-27 从叉车通道西边挪过来）：西边是西南楼梯间，东边 lx 12.87 一道护栏隔开连廊进来去检修门的地牛 / 人行道，"
    "原 AMR 间北墙西段（lx 9.17–12.87，含原来封掉的那樘门）拆掉、朝北敞开，北边隔着地牛道就是南侧通道。三个位东西一排（lx 9.9 / 11.0 / 12.1，间距 1.1 m），车头朝南，充电桩贴南外墙，车整台停在区里；"
    "机器人沿南主通道开到本位正北、转向朝南直着开进去（横穿地牛道，那一段画斑马线；有地牛过的时候在车道上等），充完直着倒出来，紧挨南侧通道的待命位和入库取箱口，不再进叉车通道、不用和叉车联锁。区的北边线到原北墙线以北 0.8 m（地牛道南边线），东边护栏跟着接过去，约 18 ㎡":
        "The 3 storage-robot charging bays, in the west part of the former AMR room at the south end (free since 21 Nov, when the link became a conveyor and AMRs stopped entering Bldg 28; moved here on 27 Nov from beside the forklift aisle): the south-west stair room is to the west, and a guardrail at lx 12.87 separates it from the pallet-truck / walking route from the link to the service door. "
        "The west part of the former AMR room's north wall (lx 9.17–12.87, including the old sealed door) is removed, so the area opens to the north onto the pallet-truck lane, with the south aisle beyond it. "
        "The three bays are in an east–west row (lx 9.9 / 11.0 / 12.1, 1.1 m apart), robots park nose south with the chargers against the south outer wall, each robot wholly inside the area; a robot runs along the south main aisle to the point due north of its bay, turns south and drives straight in (crossing the pallet-truck lane, zebra-marked there; it waits in the lane while a pallet truck passes), and backs straight out when charged. "
        "It sits next to the standby bays and inbound pick points in the south aisle, robots no longer enter the forklift aisle and no interlock with the forklift is needed. The area now reaches 0.8 m north of the old wall line (the south edge of the pallet-truck lane), with the east guardrail extended to match; about 18 m²",
})



# ---- 11-27 晚：28栋3F 中段文控/法规/资料室并进试产车间（南头 1.6 m 给办公区、会议室），西带扣 30 ㎡ 做文控/法规室（floors_upper CAD_META / OTHER）
NAMES.update({'文控/法规室': 'Document control / regulatory room'})
NOTES.update({
    '不砌墙：对走廊、电梯厅敞开，地面划线（装修图上这两面是单线隔断、东北角是挡风帘，不做）；11-27 不要物料样品室，那块（原实验室北段 ly 21.9–25.76，约 69 ㎡）并进来；同晚文控/法规/资料室（ly 14.15–21.9）也并进来，南头 1.6 m 让给办公区、会议室（北墙挪到 ly 15.75），3 条试产线 11-30 按设备尺寸表改成 16 m（线头在北不动，线尾在 ly 22.0，离南墙 6.25 m）；南边和办公区、会议室之间是实墙，北头东段和验货房之间是验货房的墙。去验货房从电梯厅往东走试产车间北头':
        "Not walled: open to the corridor and lift lobby, floor-marked (the drawing's single-line partitions on these two sides and the NE air curtain are left out); on 27 Nov the material sample room was dropped and its space (north part of the former laboratory, ly 21.9–25.76, about 69 m²) joined the workshop; the same evening the document control / regulatory records room (ly 14.15–21.9) joined it too, with a 1.6 m strip at the south end given to the open office and meeting rooms (their north wall moved to ly 15.75); the 3 pilot lines are 16 m long since 30 Nov per the equipment size list (heads unchanged at the north end, tails at ly 22.0, 6.25 m from the south wall); the wall to the open office and meeting rooms on the south is solid, and the north-east wall belongs to the inspection room. The way to the inspection room runs east from the lift lobby across the north end of the workshop",
    '11-27 挪到西带（原文控/法规/样品室 + 原机房）；同晚西带扣 30 ㎡ 做文控/法规室，实验室南墙往北挪约 2.5 m 到 ly 25.79，剩约 88 ㎡（需求 100），两扇双开门对走廊（南门挪到 ly 26.3–27.8），只通走廊、不穿别的房间。试验设备沿西墙：南段跌落、振动、恒温恒湿，中段淋雨箱、盐雾、低温槽（用水、盐雾集中在中段，离北边机房、南边留样室都远，靠西外墙好排风），北段干燥箱、拉力、摇摆；面罩疲劳和小件沿北墙。上下水、地漏、盐雾排风和检验环境温湿度监控待品质确认':
        "Moved to the west strip on 27 Nov (former document control / regulatory / sample room plus the former server room); the same evening 30 m² of the west strip went to the document control / regulatory room, so the laboratory's south wall moved about 2.5 m north to ly 25.79, leaving about 88 m² (requirement 100); two double doors to the corridor (the south one moved to ly 26.3–27.8), opening only onto the corridor, no route through other rooms. Instruments along the west wall: drop, vibration and climate chamber at the south end; rain test, salt spray and cold bath in the middle (water and salt mist kept in the middle, away from the server room to the north and the retained-sample room to the south, close to the west outer wall for exhaust); oven, tensile and swing at the north end; mask fatigue and the small instruments along the north wall. Water supply and drainage, floor drains, salt-spray exhaust and test-environment temperature / humidity monitoring to be confirmed by Quality",
    '11-27 晚 北墙往北挪 1.6 m（ly 14.15 → 15.75，车间让出来的），对走廊的玻璃隔断跟着接长，约 32 ㎡':
        '27 Nov (evening): north wall moved 1.6 m north (ly 14.15 → 15.75, space given up by the workshop), with the glazed partition to the corridor extended to match; about 32 m²',
    '11-27 原生产/计划会议室南半间；同晚会议室北墙往北挪后，和小会议室的分界从 ly 10.70 挪到 12.38，约 20 ㎡（需求 20），会议桌南北向 8 人；门对走廊':
        "South half of the former production / planning meeting room (27 Nov); the same evening, after the meeting rooms' north wall moved north, its split with the small meeting room moved from ly 10.70 to 12.38, giving about 20 m² (requirement 20) with a north–south table for 8; door to the corridor",
    '11-27 原生产/计划会议室北半间；同晚北墙往北挪 1.6 m、和生产/计划会议室的分界往北挪到 ly 12.38，约 13 ㎡，6 人会议桌；门开在东墙，对办公区':
        'North half of the former production / planning meeting room (27 Nov); the same evening its north wall moved 1.6 m north and its split with the production / planning meeting room moved north to ly 12.38, about 13 m², 6-seat table; door in the east wall, onto the open office',
    '敞开办公，图上排了办公桌椅；11-27 不设前台，前厅并进来（拆前厅隔墙），那块加 8 个预留工位，西南楼梯推拉门进来留 2.1 m 通道；同晚北墙往北挪 1.6 m（ly 14.15 → 15.75，车间让出来的），三列工位北头各接 2 个预留工位（共 6 个），离北墙约 0.9 m 走人':
        'Open office, desks and chairs as drawn; on 27 Nov no front desk: the front lobby joins it (lobby partition removed) with 8 reserve workstations there, keeping a 2.1 m path from the SW stair sliding doors; the same evening the north wall moved 1.6 m north (ly 14.15 → 15.75, space given up by the workshop) and each of the three desk rows gets 2 reserve workstations at its north end (6 in all), leaving about 0.9 m to the north wall to walk past',
    '11-27 原大货/人资资料室改留样室；同晚南段让给文控/法规室，留样室往北挪到 ly 21.1–25.79（原留样室北段 + 原实验室南段，约 30 ㎡，需求 30），用原实验室南头对走廊的双开门，北边紧挨实验室。按留样管理规程存放留样、保持留样观察记录；沿墙留样架 7 个（示意）。温湿度按产品说明书的贮存条件控制并记录，门上锁、只许品质人员进出，待品质确认':
        "The former purchasing / HR records room became the retained-sample room on 27 Nov; the same evening its south part went to the document control / regulatory room and the retained-sample room moved north to ly 21.1–25.79 (north part of the former retained-sample room plus the south part of the former laboratory, about 30 m², requirement 30), using the former laboratory's south double door to the corridor, with the laboratory directly to the north. Retained samples kept under the retention procedure with retention observation records; 7 racks along the walls (indicative). Temperature / humidity controlled and recorded to the product's labelled storage conditions, door locked, Quality staff only; to be confirmed by Quality",
    '11-27 晚 从西带扣 30 ㎡ 做文控/法规室：原留样室南段（ly 16.4–21.1，6.39 × 4.7 m，约 30 ㎡），用原留样室对走廊的双开门，南边是培训室/活动室、北边是留样室。放文控、法规资料（档案柜 / 密集架）。中段原文控/法规/资料室（138 ㎡）并进试产车间；原来并进去的大货资料、人资档案这间放不下，放哪待大货采购、人力资源部定':
        "27 Nov (evening): 30 m² taken from the west strip for the document control / regulatory room: the south part of the former retained-sample room (ly 16.4–21.1, 6.39 × 4.7 m, about 30 m²), using the former retained-sample room's double door to the corridor, with the training / activity room to the south and the retained-sample room to the north. It holds the document control and regulatory records (filing cabinets / mobile shelving). The former document control / regulatory records room in the middle block (138 m²) joined pilot production; the purchasing records and HR files that had been merged into it do not fit here; where they go is for Purchasing and HR to decide",
    '11-27 晚：文控/法规室缩到 30 ㎡、挪到西带，大货资料放不下；放哪待大货采购定':
        '27 Nov (evening): the document control / regulatory room shrank to 30 m² and moved to the west strip, so the purchasing records no longer fit; where they go is for Purchasing to decide',
    '11-27 晚：文控/法规室缩到 30 ㎡、挪到西带，人事档案放不下；放哪待人力资源部定（带锁档案柜可放办公区）':
        '27 Nov (evening): the document control / regulatory room shrank to 30 m² and moved to the west strip, so the personnel files no longer fit; where they go is for HR to decide (locked filing cabinets could stand in the open office)',
})


# 11-27 28栋1F 大件包材中排南头加一格 PK11（51 → 57 托位）
def _derive_many(prefix, pairs):
    n = 0
    for k, v in list(NOTES.items()):
        if not k.startswith(prefix) or not all(z in k and e in v for z, _, e, _ in pairs):
            continue
        for z, z2, e, e2 in pairs:
            k, v = k.replace(z, z2), v.replace(e, e2)
        NOTES[k] = v
        n += 1
    assert n, prefix


_derive_many("大件包材全放横梁式 3 层托盘货架", [
    ("三排共 51 托位：", "三排共 57 托位：", "three rows, 51 positions in all:", "three rows, 57 positions in all:"),
    ("② 中排 PK03–PK05：", "② 中排 PK11、PK03–PK05：", "(2) middle row PK03–PK05:", "(2) middle row PK11 + PK03–PK05:"),
    ("往南挪 0.26 m 让开备料区推车位），朝西，ly 30.79–37.84，3 格 18 托位，",
     "往南挪 0.26 m 让开备料区推车位；同日南头加一格 PK11，南头离北主通道车道边 1.22 m、让开机器人转身，前面是叉车通道南段，连西边原充电区那条净宽约 4.5 m），朝西，ly 28.44–37.84，4 格 24 托位，",
     "and 0.26 m south to clear the kitting cart position), facing west, ly 30.79–37.84, 3 bays, 18 positions;",
     "and 0.26 m south to clear the kitting cart position; the same day bay PK11 was added at the south end, 1.22 m from the north main aisle lanes to clear the robots' turns, with the south stretch of the forklift aisle in front of it, about 4.5 m clear including the former charging strip to the west), facing west, ly 28.44–37.84, 4 bays, 24 positions;"),
])


# 11-27 傍晚 28栋1F 原充电区放回大件包材 PK10（57 → 63 托位），叉车通道西边那条只剩 AGV 门前
_derive_many("大件包材全放横梁式 3 层托盘货架", [
    ("三排共 57 托位：", "三排加南头一格共 63 托位：", "three rows, 57 positions in all:", "three rows plus one bay at the south end, 63 positions in all:"),
    ("前面是叉车通道南段，连西边原充电区那条净宽约 4.5 m），朝西", "前面是叉车通道南段，和对面 PK10 之间净宽 2.71 m），朝西",
     "with the south stretch of the forklift aisle in front of it, about 4.5 m clear including the former charging strip to the west)",
     "with the south stretch of the forklift aisle in front of it, 2.71 m clear to PK10 opposite)"),
    ("要货架厂确认", "要货架厂确认。④ 南头 PK10：lx 8.81–10.01，朝东，ly 27.85–30.20，1 格 6 托位，在成品仓东墙和叉车通道南段之间（原 ACR 充电区，AGV 门北边）；叉车在通道南段里朝西叉，和对面中排 PK11 之间净宽 2.71 m；南头让开仓储机器人在北主通道转身，离 AGV 门北沿 0.65 m。11-27 放过、同日因叉车转弯顾虑撤掉，傍晚放回",
     "to be confirmed with the racking supplier",
     "to be confirmed with the racking supplier. (4) South bay PK10: lx 8.81–10.01, facing east, ly 27.85–30.20, 1 bay, 6 positions, between the FG room's east wall and the south stretch of the forklift aisle (the former ACR charging area, north of the AGV door); the forklift picks it facing west from the south stretch, 2.71 m clear to PK11 in the middle row opposite; its south end keeps clear of where storage robots turn on the north main aisle, 0.65 m from the AGV door. Placed here on 27 Nov, removed the same day over concerns about the forklift's turn, and put back that evening"),
])
_derive_many("叉车机器人（F4U-1000）专用：成品仓东墙 AGV 门", [
    ("11-27 仓储机器人充电位挪到南头原 AMR 间，南段西边原充电区（lx 8.26–10.5、ly 27.2–31.0）并回通道，叉车出 AGV 门转弯更宽；",
     "11-27 仓储机器人充电位挪到南头原 AMR 间，南段西边原充电区南头（lx 8.26–10.5、ly 24.8–27.22，AGV 门前）并回通道、叉车出 AGV 门转弯更宽，北边放一格大件包材托盘货架 PK10（朝东，叉车在这一段里叉，和对面 PK11 之间净宽 2.71 m）；",
     "On 27 Nov the storage-robot chargers moved to the former AMR room at the south end, and the old charging strip on the west side of the south stretch (lx 8.26–10.5, ly 27.2–31.0) rejoined the aisle, giving the forklift more room to turn out of the AGV door;",
     "On 27 Nov the storage-robot chargers moved to the former AMR room at the south end; the south end of the old charging strip on the west side of the south stretch (lx 8.26–10.5, ly 24.8–27.22, in front of the AGV door) rejoined the aisle, giving the forklift more room to turn out of the AGV door, and one bulky-packaging pallet bay, PK10, stands north of it (facing east, picked from this stretch, 2.71 m clear to PK11 opposite);"),
])


# 11-27 傍晚 28栋3F 西带：培训室让 5 ㎡、实验室让 8 ㎡ 给留样室（文控/法规室整间往南挪，面积不变）
_derive_many("11-27 挪到西带（原文控/法规/样品室 + 原机房）", [
    ("实验室南墙往北挪约 2.5 m 到 ly 25.79，剩约 88 ㎡（需求 100），两扇双开门对走廊（南门挪到 ly 26.3–27.8），",
     "实验室南墙往北挪约 2.5 m 到 ly 25.79（约 88 ㎡）；傍晚再给留样室 8 ㎡，南墙到 ly 27.04，剩约 80 ㎡（需求 100），两扇双开门对走廊（南门挪到 ly 27.5–29.0，原 ly 26.3–27.8 那樘跨在新墙上、不要了），",
     "so the laboratory's south wall moved about 2.5 m north to ly 25.79, leaving about 88 m² (requirement 100); two double doors to the corridor (the south one moved to ly 26.3–27.8),",
     "so the laboratory's south wall moved about 2.5 m north to ly 25.79 (about 88 m²); later that evening it gave a further 8 m² to the retained-sample room, so the south wall is at ly 27.04, leaving about 80 m² (requirement 100); two double doors to the corridor (the south one moved to ly 27.5–29.0; the former one at ly 26.3–27.8 would straddle the new wall and is dropped),"),
])
_derive_many("11-27 原大货/人资资料室改留样室", [
    ("留样室往北挪到 ly 21.1–25.79（原留样室北段 + 原实验室南段，约 30 ㎡，需求 30），",
     "留样室往北挪到 ly 21.1–25.79（原留样室北段 + 原实验室南段，约 30 ㎡）；傍晚培训室让 5 ㎡、实验室让 8 ㎡（文控/法规室整间往南挪），留样室在 ly 20.32–27.04，约 43 ㎡（需求 30），",
     "the retained-sample room moved north to ly 21.1–25.79 (north part of the former retained-sample room plus the south part of the former laboratory, about 30 m², requirement 30),",
     "the retained-sample room moved north to ly 21.1–25.79 (north part of the former retained-sample room plus the south part of the former laboratory, about 30 m²); later that evening the training room gave it 5 m² and the laboratory 8 m² (the document control / regulatory room moved south as a whole), so it now spans ly 20.32–27.04, about 43 m² (requirement 30),"),
    ("沿墙留样架 7 个（示意）", "沿墙留样架 10 个（示意）", "7 racks along the walls (indicative)", "10 racks along the walls (indicative)"),
])
_derive_many("11-27 晚 从西带扣 30 ㎡ 做文控/法规室", [
    ("原留样室南段（ly 16.4–21.1，6.39 × 4.7 m，约 30 ㎡），用原留样室对走廊的双开门，",
     "原留样室南段（ly 16.4–21.1，6.39 × 4.7 m，约 30 ㎡；傍晚培训室让 5 ㎡ 给留样室，这间整间往南挪到 ly 15.62–20.32，面积不变），对走廊的双开门挪到 ly 18.3–19.8，",
     "the south part of the former retained-sample room (ly 16.4–21.1, 6.39 × 4.7 m, about 30 m²), using the former retained-sample room's double door to the corridor,",
     "the south part of the former retained-sample room (ly 16.4–21.1, 6.39 × 4.7 m, about 30 m²; later that evening the training room gave 5 m² to the retained-sample room and this room moved south as a whole to ly 15.62–20.32, same area), with its double door to the corridor moved to ly 18.3–19.8,"),
])
NOTES.update({
    "11-27 傍晚 北墙往南挪 0.78 m 到 ly 15.62，让 5 ㎡ 给留样室（文控/法规室整间跟着往南挪），约 48 ㎡（需求 60）；对走廊一扇双开门不变":
        "27 Nov (evening): north wall moved 0.78 m south to ly 15.62, giving 5 m² to the retained-sample room (the document control / regulatory room moved south with it), about 48 m² (requirement 60); the one double door to the corridor is unchanged",
})
# 11-28 两栋 2F 治具房隔出茶水间（按装修公司 11-28 图）；26栋2F 模具区改预留房间
NAMES.update({"茶水间": "Pantry"})
NAMES.update({"老化房变压房": "Burn-in transformer room", "带电池半成品间": "Battery semi-finished goods room"})   # 12-16
NOTES.update({"地面划线区；11-30 北界从 ly 11.02 往南收到 9.0，让车间（西）南段线往南挪 2 m，约 33 ㎡（原 46）":
              "Floor-marked zone; on 30 Nov its north edge moved from ly 11.02 south to 9.0 so the south section of the west workshop's lines could move 2 m south; about 33 m² (was 46)"})
NOTES.update({
    '装修图上这间标的是「排废房」，标错了（11-19 更正）；11-19 当过模具区，11-28 改作预留房间，用途待定；墙、门照图（普通隔墙）':
        "Labelled 'exhaust room' on the contractor's drawing by mistake (corrected 19 Nov); used as the mold area from 19 Nov, a reserve room since 28 Nov, use to be decided; walls and door as drawn (ordinary partitions)",
    '11-28 按装修公司 11-28 图：治具房西头隔出约 10 ㎡（lx 17.98–20.91）；12-04 南面不做墙和门，对治具房前过道敞开；给排水待装修公司确认':
        "28 Nov, per the contractor's 28 Nov drawing: about 10 m² partitioned off the west end of the jig room (lx 17.98–20.91); since 4 Dec no wall or door on the south side, open to the passage in front of the jig room; water supply and drainage to be confirmed by the contractor",
    '治具存放；11-28 西头约 10 ㎡ 按装修公司图隔成茶水间':
        "Jig storage; since 28 Nov the west end (about 10 m²) is partitioned off as a pantry per the contractor's drawing",
    '11-28 按装修公司 11-28 图：治具房西头隔出约 10 ㎡（lx 17.73–20.69），对电梯厅东延的那段敞开；电梯厅往东接长到 lx 20.69，通包装车间的双开门挪到新墙上；给排水待装修公司确认':
        "28 Nov, per the contractor's 28 Nov drawing: about 10 m² partitioned off the west end of the jig room (lx 17.73–20.69), open to the eastward extension of the lift lobby; the lift lobby is extended east to lx 20.69 and its double door to the packing room moves to the new wall; water supply and drainage to be confirmed by the contractor",
    '东墙边北头那间装修图上标「排废房」（37 ㎡），标错了；11-28 改作预留房间。排废房只有南边那间（16 ㎡）。':
        "The north room on the east wall is labelled 'exhaust room' (37 m²) on the contractor's drawing by mistake; since 28 Nov it is a reserve room. The only exhaust room is the south one (16 m²).",
    '治具房西头约 10 ㎡ 隔成茶水间（按装修公司 11-28 图）；12-04 茶水间南面不做墙和门，对治具房前过道敞开。':
        "The west end of the jig room (about 10 m²) is partitioned off as a pantry (contractor's 28 Nov drawing); since 4 Dec the pantry has no wall or door on the south side and is open to the passage in front of the jig room.",
})
# 12-01 26栋2F 物料暂放（裁切）挪到西带北头、返工区挪到南头
NOTES.update({
    "地面划线区；12-01 从西带南头（ly 3.94–9.0）挪到北头（ly 41.0–46.08，垂直输送机那头），面积不变约 33 ㎡（11-30 从 46 缩过）；离线 3 / 线 4 线头 2.2 m。东北角是垂直输送机，天车取箱点和进走廊那段轨道在它上方，那一角不堆高；北楼梯门开在走廊，不经过暂放区":
        "Floor-marked zone; on 1 Dec moved from the south end of the west band (ly 3.94–9.0) to the north end (ly 41.0–46.08, the vertical conveyor end), same area of about 33 m² (reduced from 46 on 30 Nov); 2.2 m from the heads of lines 3 / 4. The vertical conveyor is in its NE corner, with the overhead pick point and the rail into the corridor above it, so nothing is stacked high in that corner; the north stair door opens onto the corridor, not through the staging area",
})
_RW_OLD = "车间（西）北头、线 3 / 线 4 北端以北（离线头 1.2 m），"
for _k in [k for k in NOTES if k.startswith(_RW_OLD)]:
    NOTES[_k.replace(_RW_OLD, "车间（西）南头、线 1 / 线 2 线尾以南（离线尾 1.2 m；12-01 物料暂放挪到北头，返工区从北头挪来），")] = NOTES[_k].replace(
        "North end of the west workshop, north of lines 3 / 4 (1.2 m from the line ends), ",
        "South end of the west workshop, south of lines 1 / 2 (1.2 m from the line tails; moved here from the north end on 1 Dec when the material staging area took that end), ")

# 12-02 潜伏 AGV（和天车并存）：26栋2F AGV 通道、预留区缩、物料暂放南界北移 0.2 m
NAMES.update({'AGV 通道': 'AGV lane'})
NOTES.update({
    '地面划线区；12-02 西边让出 2.4 m 做 AGV 通道，约 151 → 115 ㎡':
        'Floor-marked zone; on 2 Dec a 2.4 m strip on its west side became the AGV lane, about 151 → 115 m²',
    '地面划线区；12-02 西边让出过 2.4 m 做 AGV 通道，12-03 用户不要这条通道，恢复约 151 ㎡':
        'Floor-marked zone; a 2.4 m AGV lane was taken from its west side on 2 Dec and removed on 3 Dec at the user\'s request, back to about 151 m²',
    '12-02 潜伏 AGV 从电梯厅往南的通道，9 m 柱列东边、宽 2.4 m（双向），南头在线 5 北边座位外往西拐进走廊、去南段线头；地面划线、不堆料':
        "2 Dec: the jacking AGVs' lane south from the lift lobby, east of the 9 m column line, 2.4 m wide (two-way); at its south end, outside the seats on the north side of line 5, it turns west between the columns into the corridor and on to the south line heads; floor-marked, nothing stored on it",
    '地面划线区；12-01 从西带南头（ly 3.94–9.0）挪到北头（ly 41.0–46.08，垂直输送机那头），约 33 ㎡（11-30 从 46 缩过）；12-02 南界往北收 0.2 m 到 ly 41.2，约 32 ㎡，离线 3 / 线 4 线头 2.4 m（潜伏 AGV 线头区）。东北角是垂直输送机，天车取箱点和进走廊那段轨道在它上方，那一角不堆高；北楼梯门开在走廊，不经过暂放区':
        'Floor-marked zone; on 1 Dec moved from the south end of the west band (ly 3.94–9.0) to the north end (ly 41.0–46.08, the vertical conveyor end), about 33 m² (reduced from 46 on 30 Nov); on 2 Dec its south edge moved 0.2 m north to ly 41.2, about 32 m², 2.4 m from the heads of lines 3 / 4 (jacking AGV head zone). The vertical conveyor is in its NE corner, with the overhead pick point and the rail into the corridor above it, so nothing is stacked high in that corner; the north stair door opens onto the corridor, not through the staging area',
})

NAMES.update({   # 12-02 三维页产线间距标注（floors_upper.line_gap）：最窄处是哪台线边单机（英文同 make_power_load 的设备表）
    "紫外镭雕机": "UV laser marking machine", "等离子清洗设备（电晕机）": "Plasma cleaner (corona treater)",
    "三轴自动点胶机": "3-axis automatic glue dispenser", "五轴落地式点胶机": "5-axis floor-standing glue dispenser",
    "三轴自动螺丝机": "3-axis automatic screwdriving machine", "超声波机": "Ultrasonic welder", "抽真空机": "Vacuum machine",
    "X光检测设备": "X-ray inspection machine",
})
NAMES.update({"柱子": "column"})   # 12-02 产线间距标注：最窄处是柱子
# 12-02 中排南头两台百赞立式 80T 换成 120T（新增、品牌待定）
NOTES.update({"21 台注塑机两排（现有 9 台、新增 7 台、未来增量 5 台按 180T 留位；东排 11、中排 10，机身到机身约 2.0–2.2 m，扣掉机台旁的取件 / 装箱单元人行净宽约 0.9–1.2 m）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋":
              "21 molding machines in two rows (9 existing, 7 new, 5 future machines with space reserved as 180 t; 11 east, 10 middle; about 2.0–2.2 m between machine bodies, leaving about 0.9–1.2 m of clear walkway beside each take-out / boxing unit): each with a take-out robot, vision inspection and auto boxing; AMRs bring full totes to the docking point at the north end of the hall and the link conveyor carries them to Bldg 28"})
NAMES.update({"待定": "TBD", "待定 120T": "TBD 120 t"})
# 12-02 26栋1F 两排行车：1F 副标题；原料 / 中央供料区说明里管道那句（中排的管改走低处，layout.ts RAW26.note）
_PAT.append((re.compile(r"^(\d+) 台注塑机 · 视觉检测 · 自动装箱 · 两排行车$"), r"\1 molding machines · vision inspection · auto boxing · two overhead cranes"))
_k = next(k for k in NOTES if k.startswith("11-21 晚挪到车间里东墙边南段"))
NOTES[_k.replace("管道离地约 3.9 m，从分配站往西横穿车间（东排、中排都走在台间通道上方），接到每台机的吸料机。",
                 "管道离地约 3.9 m，从分配站往西接到东排主管（18 号柱列东边），接到东排每台机的吸料机；中排在行车跨里，管子从东排主管南头沿车间南头（行车到不了的地方）往西过去，"
                 "落到 2.8 m 沿中排射台那头往北，接到中排每台机的吸料机（12-02 加行车后改的）。")] = NOTES[_k].replace(
    "Piping runs about 3.9 m above the floor from the distribution station westwards across the workshop (above the walkways between machines in both rows) to the hopper loader on each machine.",
    "Piping runs about 3.9 m above the floor from the distribution station west to the east-row main (east of column line 18) and on to the hopper loader on each east-row machine; "
    "the middle row is inside a crane bay, so its pipe runs from the south end of the east-row main west along the south end of the workshop (beyond the cranes' travel), "
    "drops to 2.8 m and runs north along the injection ends of the middle row to each hopper loader (changed on 2 Dec for the overhead cranes).")
# 12-02 26栋1F 整层百万级无尘车间：1F 副标题；西侧装卸口封墙后原料改从西北卷帘门（货淋门）进（layout.ts RAW26.note）
_PAT.append((re.compile(r"^(\d+) 台注塑机 · 视觉检测 · 自动装箱 · 两排行车 · 百万级无尘$"), r"\1 molding machines · vision inspection · auto boxing · two overhead cranes · Class 1,000,000 (ISO 9) cleanroom"))
for _k in [k for k in NOTES if k.startswith("11-21 晚挪到车间里东墙边南段") and "货车停西侧装卸口卸货，地牛进门往南、沿南头横通道往东，再沿东侧通道往北进来。" in k]:
    NOTES[_k.replace("货车停西侧装卸口卸货，地牛进门往南、沿南头横通道往东，再沿东侧通道往北进来。",
                     "供料区在洁净区外（12-02 洁净区只做机台区）：货车停楼东北卸货，地牛从东北出口进来，经模仓北边到东侧通道，再往南进来；料管穿洁净隔墙接到机台。")] = NOTES[_k].replace(
        "Trucks unload at the west loading door; the pallet jack goes south inside the door, east along the south cross aisle and north along the east aisle.",
        "The feed area is outside the cleanroom (from 2 Dec only the machine area is clean): trucks unload at the building's NE corner, the pallet jack comes in through the NE exit, past the north end of the mould store to the east aisle and south into the area; the feed pipes pass through the cleanroom partition to the machines.")

# 12-02 夜 东排掉头、去掉参观通道，货淋门挪到东侧通道里、AMR 充电区并进洁净区：供料区说明（layout.ts RAW26.note）三处跟着改
for _k in [k for k in NOTES if k.startswith("11-21 晚挪到车间里东墙边南段") and '再过去是东排机台的射台那头（料斗近，供料管短）。' in k and '管道离地约 3.9 m，从分配站往西接到东排主管（18 号柱列东边），接到东排每台机的吸料机；中排在行车跨里，管子从东排主管南头沿车间南头（行车到不了的地方）往西过去，落到 2.8 m 沿中排射台那头往北，接到中排每台机的吸料机（12-02 加行车后改的）。' in k and '供料区在洁净区外（12-02 洁净区只做机台区）：' in k]:
    NOTES[_k.replace('再过去是东排机台的射台那头（料斗近，供料管短）。', '再过去是洁净隔墙和东排的 AMR 车道（12-02 东排掉头后射台在西头、和中排背对背）。').replace('管道离地约 3.9 m，从分配站往西接到东排主管（18 号柱列东边），接到东排每台机的吸料机；中排在行车跨里，管子从东排主管南头沿车间南头（行车到不了的地方）往西过去，落到 2.8 m 沿中排射台那头往北，接到中排每台机的吸料机（12-02 加行车后改的）。', '管道离地约 3.9 m，从分配站往西穿过洁净隔墙到 18 号柱列东边，往南到车间南头（行车到不了的地方），再往西到两排射台中间那条供料带，落进管廊（约 2.6 m 高）沿管廊往北，每台机一根支管接到吸料机（12-02 东排掉头后两排共用这一条）。').replace('供料区在洁净区外（12-02 洁净区只做机台区）：', '供料区在洁净区外（南边的 AMR 充电区 12-02 并进洁净区，供料区南墙加高到吊顶）：')] = NOTES[_k].replace(
        'beyond which are the injection ends of the east row (hoppers close by, short feed lines).', 'beyond which are the cleanroom partition and the east-row AMR lane (since the east row was turned round on 2 Dec its injection ends are on the west side, back to back with the middle row).').replace(
        "Piping runs about 3.9 m above the floor from the distribution station west to the east-row main (east of column line 18) and on to the hopper loader on each east-row machine; the middle row is inside a crane bay, so its pipe runs from the south end of the east-row main west along the south end of the workshop (beyond the cranes' travel), drops to 2.8 m and runs north along the injection ends of the middle row to each hopper loader (changed on 2 Dec for the overhead cranes).", "Piping runs about 3.9 m above the floor from the distribution station west through the cleanroom partition to just east of column line 18, south to the south end of the workshop (beyond the cranes' travel), then west to the feed strip between the two rows' injection ends, where it drops into the pipe bridge (about 2.6 m high) and runs north along it with one branch to each machine's hopper loader (both rows share this strip since the east row was turned round on 2 Dec).").replace(
        'The feed area is outside the cleanroom (from 2 Dec only the machine area is clean):', "The feed area is outside the cleanroom (the AMR charging area south of it joined the cleanroom on 2 Dec; the feed area's south wall is raised to the ceiling):")

# 12-02 夜 货淋门挪到车间北头、模仓北头让出 1.5 m：模仓说明里的尺寸（layout_26.py）
for _k in [k for k in NOTES if k.startswith('11-21 挪到东墙边北段，10.4 × 4.6 ≈ 48 ㎡；')]:
    NOTES[_k.replace('11-21 挪到东墙边北段，10.4 × 4.6 ≈ 48 ㎡；', '11-21 挪到东墙边北段，8.2 × 4.6 ≈ 38 ㎡（12-02 北头让出 2.2 m 给货淋门和它旁边的过道，原来 10.4 × 4.6 ≈ 48 ㎡，7 格模具架不变、贴东墙那排每格收到 1.95 m）；')] = NOTES[_k].replace(
        '10.4 × 4.6 ≈ 48 m²;', '8.2 × 4.6 ≈ 38 m² (on 2 Dec its north end gave up 2.2 m for the cargo air shower and the passage beside it; it was 10.4 × 4.6 ≈ 48 m², the 7 mould racks are kept, the east-wall row trimmed to 1.95 m each);')

# 12-02 26栋1F 机身按官方外形后的大厅说明（make_campus_data NOTE26，数字按布局算）
_PAT.append((re.compile(r"^(\d+) 台注塑机两排（现有 (\d+) 台、新增 (\d+) 台、未来增量 (\d+) 台按 180T 留位；东排 (\d+)、中排 (\d+)，机身按官方外形，机身到机身东排 ([\d.]+)–([\d.]+) m、中排 ([\d.]+)–([\d.]+) m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 ([\d.]+) m、中排 ([\d.]+) m）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋$"),
             r"\1 molding machines in two rows (\2 existing, \3 new, \4 future machines with space reserved as 180 t; \5 east, \6 middle; machine bodies to the makers' official outlines, \7–\8 m between bodies in the east row and \9–\10 m in the middle row, narrowest clear walkway beside the take-out / boxing units \11 m east and \12 m middle): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to the dock at the north end of the workshop, and the link conveyor takes them to Bldg 28"))
# 12-02 夜「先按现有 16 台摆，预留到 20 台」：大厅说明、副标题、预留机位说明（make_campus_data NOTE26 / SUB26）
_PAT.append((re.compile(r"^(\d+) 台注塑机两排（现有 (\d+) 台、新增 (\d+) 台；另留 (\d+) 个预留机位按 180T，一共 (\d+) 个机位；东排 (\d+) 台 \+ 预留 (\d+)、中排 (\d+) 台 \+ 预留 (\d+)，机身按官方外形，机身到机身东排 ([\d.]+)–([\d.]+) m、中排 ([\d.]+)–([\d.]+) m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 ([\d.]+) m、中排 ([\d.]+) m）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋$"),
             r"\1 molding machines in two rows (\2 existing, \3 new; plus \4 reserved positions sized for 180 t, \5 positions in all; east row \6 machines + \7 reserved, middle row \8 machines + \9 reserved; machine bodies to the makers' official outlines, \10–\11 m between bodies in the east row and \12–\13 m in the middle row, narrowest clear walkway beside the take-out / boxing units \14 m east and \15 m middle): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to the dock at the north end of the workshop, and the link conveyor takes them to Bldg 28"))
_PAT.append((re.compile(r"^(\d+) 台注塑机（预留到 (\d+) 台）· 视觉检测 · 自动装箱 · (\d+) 台行车 · 百万级无尘$"), r"\1 molding machines (space reserved for up to \2) · vision inspection · auto boxing · \3 overhead cranes · Class 1,000,000 (ISO 9) cleanroom"))
_PAT.append((re.compile(r"^(\d+) 台注塑机（预留到 (\d+) 台）· 视觉检测 · 自动装箱 · (\d+) 台行车$"), r"\1 molding machines (space reserved for up to \2) · vision inspection · auto boxing · \3 overhead cranes"))
_PAT.append((re.compile(r"^(\d+) 台注塑机（预留到 (\d+) 台）· 视觉检测 · 自动装箱$"), r"\1 molding machines (space reserved for up to \2) · vision inspection · auto boxing"))
NOTES.update({"预留机位，按 180T（机身约 1.4 × 5.1 m）留，框里含机台旁边取件、装箱、缓存单元的位置；现在空着、地面划线，上机台时再加管廊阀组和 AMR 停靠点":
              "Reserved machine position sized for a 180 t machine (body about 1.4 × 5.1 m); the outline includes the take-out, boxing and buffer units beside it. Empty for now, marked on the floor; the utility-bridge valve set and the AMR stop are added when a machine goes in."})

# 12-02 晚 26栋 垂直输送机拆掉：26栋2F 物料暂放（裁切）说明里东北角那句（floors_upper.STAGE26_NOTE）
for _k in [k for k in NOTES if "东北角是垂直输送机，天车取箱点和进走廊那段轨道在它上方，那一角不堆高" in k]:
    NOTES[_k.replace("东北角是垂直输送机，天车取箱点和进走廊那段轨道在它上方，那一角不堆高",
                     "东北角是天车取箱点（12-02 晚 垂直输送机拆掉后改人工接料台，齐套箱推车从货梯上来）和进走廊那段轨道，那一角不堆高")] = NOTES[_k].replace(
        "The vertical conveyor is in its NE corner, with the overhead pick point and the rail into the corridor above it, so nothing is stacked high in that corner",
        "Its NE corner holds the overhead pick point (a manual pickup table since the vertical conveyor was removed on 2 Dec; kit totes come up by trolley in the freight lift) and the rail into the corridor, so nothing is stacked high in that corner")

# 12-02 晚 26栋1F 加行车 3（模仓 / 保养）：1F 副标题「N 台行车」
_PAT.append((re.compile(r"^(\d+) 台注塑机 · 视觉检测 · 自动装箱 · (\d+) 台行车$"), r"\1 molding machines · vision inspection · auto boxing · \2 overhead cranes"))
_PAT.append((re.compile(r"^(\d+) 台注塑机 · 视觉检测 · 自动装箱 · (\d+) 台行车 · 百万级无尘$"), r"\1 molding machines · vision inspection · auto boxing · \2 overhead cranes · Class 1,000,000 (ISO 9) cleanroom"))

# 12-02 夜 东边洁净隔墙拆掉、洁净区扩到整个注塑大厅：供料区说明（layout.ts RAW26.note）里供料区在不在洁净区、原料怎么进那一段
_OLD_ZH = '供料区在洁净区外（南边的 AMR 充电区 12-02 并进洁净区，供料区南墙加高到吊顶）：货车停楼东北卸货，地牛从东北出口进来，经模仓北边到东侧通道，再往南进来；料管穿洁净隔墙接到机台。管道离地约 3.9 m，从分配站往西穿过洁净隔墙到 18 号柱列东边，'
_NEW_ZH = '12-02 夜 洁净区扩到整个大厅以后供料区在洁净区里（3 m 隔墙、门平时关；开袋、真空泵排气要局部抽风排到室外）：货车停楼东北卸货，原料袋在东北出口外拆掉外包装，地牛过货淋门进洁净区，沿东侧通道往南进来。管道离地约 3.9 m，从分配站往西到 18 号柱列东边，'
_OLD_EN = ("The feed area is outside the cleanroom (the AMR charging area south of it joined the cleanroom on 2 Dec; the feed area's south wall is raised to the ceiling): "
           "trucks unload at the building's NE corner, the pallet jack comes in through the NE exit, past the north end of the mould store to the east aisle and south into the area; "
           "the feed pipes pass through the cleanroom partition to the machines. Piping runs about 3.9 m above the floor from the distribution station west through the cleanroom partition to just east of column line 18,")
_NEW_EN = ("Since the cleanroom was extended to the whole hall on 2 Dec, the feed area is inside it (3 m walls, door kept shut; bag opening and the vacuum-pump exhaust need local extraction to outdoors): "
           "trucks unload at the building's NE corner, outer bag packaging is removed outside the NE exit, and the pallet jack comes in through the cargo air shower and south down the east aisle into the area. "
           "Piping runs about 3.9 m above the floor from the distribution station west to just east of column line 18,")
for _k in [k for k in NOTES if k.startswith("11-21 晚挪到车间里东墙边南段") and _OLD_ZH in k]:
    if _OLD_EN in NOTES[_k]:
        NOTES[_k.replace(_OLD_ZH, _NEW_ZH)] = NOTES[_k].replace(_OLD_EN, _NEW_EN)

# 12-02 夜 26栋1F 洁净区缩回机台区：北头洁净区里的模具暂放区（layout_26.py）
NAMES.update({"模具暂放": "Mould staging"})
NAMES.update({"工位器具间": "Tooling & fixtures room"})
NAMES.update({"中间库": "In-process store"})

# 12-02 夜 洁净区缩回机台区（东侧隔墙、北头横隔墙）：供料区说明（layout.ts RAW26.note）回到「在洁净区外」，接着上面那条派生
_OLD_ZH2 = _NEW_ZH
_NEW_ZH2 = '供料区在洁净区外（12-02 夜 洁净区缩回机台区，东侧隔墙贴东车道外侧）：货车停楼东北卸货，地牛从东北出口进来，沿东侧通道往南进来；开袋、真空泵排气要局部抽风。管道离地约 3.9 m，从分配站往西穿过洁净隔墙到 18 号柱列东边，'
_NEW_EN2 = ("The feed area is outside the cleanroom (on the night of 2 Dec the cleanroom went back to the machine area, with the east partition along the outer side of the east AMR lane): "
            "trucks unload at the building's NE corner and the pallet jack comes in through the NE exit and south down the east aisle; bag opening and the vacuum-pump exhaust need local extraction. "
            "Piping runs about 3.9 m above the floor from the distribution station west through the cleanroom partition to just east of column line 18,")
for _k in [k for k in NOTES if k.startswith("11-21 晚挪到车间里东墙边南段") and _OLD_ZH2 in k]:
    if _NEW_EN in NOTES[_k]:
        NOTES[_k.replace(_OLD_ZH2, _NEW_ZH2)] = NOTES[_k].replace(_NEW_EN, _NEW_EN2)
NAMES.update({"工位器具区": "Tooling & fixtures area"})

# 12-02 夜 东南角 AMR 充电区让给原料 / 中央供料区（layout.ts RAW26.note 两处：面积、托盘数）
_A_ZH, _A_ZH2 = "11-21 晚挪到车间里东墙边南段：4.6 × 17.4 ≈ 80 ㎡，", "11-21 晚挪到车间里东墙边南段：4.6 × 22.5 ≈ 103 ㎡（12-02 夜 南边原 AMR 充电区并进来），"
_A_EN, _A_EN2 = "4.6 × 17.4 ≈ 80 m²", "4.6 × 22.5 ≈ 103 m² (the former AMR charging area to the south was added on 2 Dec night)"
_B_ZH, _B_ZH2 = "原料托盘 8 托贴东墙一排", "原料托盘贴东墙一排 8 托（南段并进来的地方再放 4 托，共 12 托）"
_B_EN, _B_EN2 = "8 resin pallets in one row along the east wall", "8 resin pallets in one row along the east wall (4 more in the added south part, 12 in all)"
for _k in [k for k in NOTES if k.startswith(_A_ZH) and _B_ZH in k and _NEW_ZH2 in k]:
    if _A_EN in NOTES[_k] and _B_EN in NOTES[_k]:
        NOTES[_k.replace(_A_ZH, _A_ZH2).replace(_B_ZH, _B_ZH2)] = NOTES[_k].replace(_A_EN, _A_EN2).replace(_B_EN, _B_EN2)

# 12-02 夜 东墙边按柱子分（layout_26 模仓 / 模具保养维修说明；layout.ts RAW26.note 面积、托盘数）
NOTES.update({'12-02 夜 按柱子分：东墙边 ly 32.04–39.04 那一跨（7.0 × 4.6 ≈ 32 ㎡），不砌墙、地面划线；两排模具架——贴东墙一排 3 格、靠东侧通道一排 2 格（中间留 2.4 m 口进模具车），每格约 2.0 × 1.0 m，两排之间 1.4 m；行车 3 吊上吊下。此前 8.2 × 4.6 ≈ 38 ㎡、7 格。格数、层数、承重按模具清单定': 'Night of 2 Dec, split by the columns: the bay between column lines ly 32.04 and 39.04 along the east wall (7.0 × 4.6 ≈ 32 m²), no walls, floor marking only; two rows of mould racks — 3 bays along the east wall and 2 on the east-aisle side (a 2.4 m gap in the middle for the mould cart), each about 2.0 × 1.0 m, 1.4 m between the rows; crane 3 lifts moulds on and off. Before: 8.2 × 4.6 ≈ 38 m², 7 bays. Number of bays, levels and load to be set from the mould list', '12-02 夜 按柱子分：东墙边 ly 25.02–32.04 那一跨（7.0 × 4.6 ≈ 32 ㎡），不砌墙、地面划线，和模仓连成一片；贴东墙钳工台（2.0 × 0.75 m）、工具柜、清洗机，模具保养台（1.6 × 1.2 m）靠通道一侧；行车 3 在这两跨里吊模具。打磨等产尘的活要局部抽风': "Night of 2 Dec, split by the columns: the bay between column lines ly 25.02 and 32.04 along the east wall (7.0 × 4.6 ≈ 32 m²), no walls, floor marking only, open to the mould store; fitter's bench (2.0 × 0.75 m), tool cabinet and washer along the east wall, mould maintenance table (1.6 × 1.2 m) on the aisle side; crane 3 serves both bays. Dusty work such as grinding needs local extraction"})
_A_ZH3 = "11-21 晚挪到车间里东墙边南段：4.6 × 21.0 ≈ 96.5 ㎡（12-02 夜 南边原 AMR 充电区并进来，北边按东墙柱子 ly 25.02 让给模具保养维修），"
_A_EN3 = "4.6 × 21.0 ≈ 96.5 m² (the former AMR charging area to the south was added on 2 Dec night; the north end was given to mould maintenance at the east-wall column line ly 25.02)"
_B_ZH3 = "原料托盘贴东墙一排 6 托（南段并进来的地方再放 4 托，共 10 托）"
_B_EN3 = "6 resin pallets in one row along the east wall (4 more in the added south part, 10 in all)"
for _k in [k for k in NOTES if k.startswith(_A_ZH2) and _B_ZH2 in k]:
    if _A_EN2 in NOTES[_k] and _B_EN2 in NOTES[_k]:
        NOTES[_k.replace(_A_ZH2, _A_ZH3).replace(_B_ZH2, _B_ZH3)] = NOTES[_k].replace(_A_EN2, _A_EN3).replace(_B_EN2, _B_EN3)

# 12-02 夜 行车 3 改移动龙门架：1F 副标题「N 台行车 · 移动龙门架」
_PAT.append((re.compile(r"^(\d+) 台注塑机（预留到 (\d+) 台）· 视觉检测 · 自动装箱 · (\d+) 台行车 · 移动龙门架 · 百万级无尘$"), r"\1 molding machines (space reserved for up to \2) · vision inspection · auto boxing · \3 overhead cranes · mobile gantry · Class 1,000,000 (ISO 9) cleanroom"))

# 12-03 原料托盘收进原料暂存间（防火墙小间）：RAW26.note 中间那句换掉；新名字；FIRE26.note；改动记录
_C_ZH, _C_ZH2 = '原料托盘贴东墙一排 6 托（南段并进来的地方再放 4 托，共 10 托）（叉口朝西，地牛从东侧通道进），往南依次是色母 / 嵌件层板架、集中干燥 4 套、除湿机组、真空泵 3 台，分配站在除湿机、真空泵前面。地面黄线划区、挂状态牌，不砌墙。', '12-03 原料托盘和色母 / 嵌件层板架收进北边的原料暂存间（防火墙小间，按丙类中间仓库：ly 11.02–25.02 两条柱列之间，约 61 ㎡）：托盘贴东墙一排 10 托（叉口朝西，地牛从东侧通道经甲级防火门进），层板架在南头；南边一跨（ly 4.04–11.02）是中央供料区：集中干燥 4 套、除湿机组、真空泵 3 台贴东墙，分配站在前面，地面黄线划区、挂状态牌，不砌墙。'
_C_EN, _C_EN2 = '6 resin pallets in one row along the east wall (4 more in the added south part, 10 in all) (fork side facing west, pallet jack enters from the east aisle), then southwards the masterbatch / insert shelf, 4 central dryers, the dehumidifier and 3 vacuum pumps, with the distribution station in front of the dehumidifier and pumps. Marked out with yellow floor lines and status signs, no walls.', 'On 3 Dec the resin pallets and the masterbatch / insert shelf moved into the resin store room to the north (a fire-walled room treated as a class C intermediate store, between the column lines ly 11.02 and 25.02, about 61 m²): 10 pallets in one row along the east wall (fork side facing west, the pallet jack comes from the east aisle through a class A fire door), shelf at the south end. The bay to the south (ly 4.04–11.02) is the central feeding area: 4 central dryers, the dehumidifier and 3 vacuum pumps along the east wall with the distribution station in front, marked out with yellow floor lines and status signs, no walls.'
for _k in [k for k in NOTES if _C_ZH in k]:
    if _C_EN in NOTES[_k]:
        NOTES[_k.replace(_C_ZH, _C_ZH2)] = NOTES[_k].replace(_C_EN, _C_EN2)
NAMES.update({"中央供料区": "Central feeding area", "原料暂存间": "Resin store room"})
NOTES.update({'12-03 原料托盘（10 托）和色母 / 嵌件层板架收进这一间，按丙类中间仓库做（塑料粒子是丙类，GB 55037-2022 第 4.2.3 条、GB 50016 第 3.3.6 条：防火墙 + 耐火极限 ≥ 1.50 h 的不燃楼板与其他部位分隔）。南北两道墙落在东墙柱子 ly 11.02 / 25.02 那两条柱列上，西墙离东侧通道东沿 0.2 m 以内；墙 200 厚砌块（耐火极限 ≥ 3.00 h），地面上做基础，砌到主梁底 / 二层楼板底（GB 50016 6.1.1）。西墙开一樘 2.0 m 双扇甲级防火门，常开、火灾时自动关闭（接火灾报警，GB 50016 6.1.5），对着东侧通道，地牛从这里进出。东外墙上紧挨两道防火墙的窗，窗边到窗边约 2.7 m（≥ 2.0 m，6.1.3）。约 61 ㎡ < 100 ㎡，开 1 个门（3.8.2）。可燃气体和甲乙丙类液体管道不穿防火墙；吸料管、电线不进这一间（拆袋后的料在南边供料区投进干燥桶）。货垛离墙 ≥ 0.5 m、离柱 ≥ 0.3 m，地牛通道 2.4 m。喷淋、报警、排烟按消防设计。': 'Since 3 Dec the 10 resin pallets and the masterbatch / insert shelf are kept in this room, treated as a class C intermediate store (plastic pellets are class C; GB 55037-2022 4.2.3 and GB 50016 3.3.6: separated by fire walls and a non-combustible floor of at least 1.50 h). The north and south walls sit on the east-wall column lines ly 11.02 / 25.02; 200 mm blockwork (at least 3.00 h) on its own footing, built up to the underside of the main beam / 2F slab (GB 50016 6.1.1). The west wall has one 2.0 m double-leaf class A fire door, held open and closing automatically on fire alarm (GB 50016 6.1.5), facing the east aisle for the pallet jack. The east-wall windows next to the two fire walls are about 2.7 m apart edge to edge (at least 2.0 m, 6.1.3). About 61 m², under 100 m², so one door (3.8.2). No gas or flammable-liquid pipes through the fire walls; no conveying pipes or power into the room (opened bags are tipped into the dryers in the feeding area to the south). Stacks 0.5 m off walls and 0.3 m off columns, 2.4 m pallet-jack aisle. Sprinklers, alarms and smoke control per the fire design.'})

# 12-03 机身改按设备清单尺寸（make_campus_data NOTE26）
_PAT.append((re.compile(r"^(\d+) 台注塑机两排（现有 (\d+) 台、新增 (\d+) 台、未来增量 (\d+) 台按 180T 留位；东排 (\d+)、中排 (\d+)，机身按设备清单尺寸，机身到机身东排 ([\d.]+)–([\d.]+) m、中排 ([\d.]+)–([\d.]+) m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 ([\d.]+) m、中排 ([\d.]+) m）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋$"),
             r"\1 molding machines in two rows (\2 existing, \3 new, \4 future machines with space reserved as 180 t; \5 east, \6 middle; machine bodies to the equipment-list sizes, \7–\8 m between bodies in the east row and \9–\10 m in the middle row, narrowest clear walkway beside the take-out / boxing units \11 m east and \12 m middle): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to the dock at the north end of the workshop, and the link conveyor takes them to Bldg 28"))
_PAT.append((re.compile(r"^(\d+) 台注塑机两排（现有 (\d+) 台、新增 (\d+) 台；另留 (\d+) 个预留机位按 180T，一共 (\d+) 个机位；东排 (\d+) 台 \+ 预留 (\d+)、中排 (\d+) 台 \+ 预留 (\d+)，机身按设备清单尺寸，机身到机身东排 ([\d.]+)–([\d.]+) m、中排 ([\d.]+)–([\d.]+) m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 ([\d.]+) m、中排 ([\d.]+) m）：每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋$"),
             r"\1 molding machines in two rows (\2 existing, \3 new; plus \4 reserved positions sized for 180 t, \5 positions in all; east row \6 machines + \7 reserved, middle row \8 machines + \9 reserved; machine bodies to the equipment-list sizes, \10–\11 m between bodies in the east row and \12–\13 m in the middle row, narrowest clear walkway beside the take-out / boxing units \14 m east and \15 m middle): each with a take-out robot, vision inspection and auto boxing; AMRs carry full totes to the dock at the north end of the workshop, and the link conveyor takes them to Bldg 28"))

# 12-03 预留机位说明按设备清单 180T 尺寸
NOTES.update({
    "预留机位，按 180T（机身 5.0 × 1.33 m）留，框里含机台旁边取件、装箱、缓存单元的位置；现在空着、地面划线，上机台时再加管廊阀组和 AMR 停靠点":
        "Reserved machine position sized for a 180 t machine (body 5.0 × 1.33 m); the outline includes the take-out, boxing and buffer units beside it. Empty for now, marked on the floor; the utility-bridge valve set and the AMR stop are added when a machine goes in.",
})
# 12-03 预留位按 180T 实摆（18 台）、西墙边 1.6 m 竖向通道 + 西车道、机身离柱 0.6 m、两排错位
NOTES.update({"西车道（AMR）": "West lane (AMR)"})
_PAT.append((re.compile(r"^(\d+) 台注塑机 · 视觉检测 · 自动装箱 · (\d+) 台行车 · 移动龙门架 · 百万级无尘$"),
             r"\1 molding machines · vision inspection · auto boxing · \2 overhead cranes · mobile gantry · Class 1,000,000 (ISO 9) cleanroom"))
_PAT.append((re.compile(r"^(\d+) 台注塑机 · 视觉检测 · 自动装箱 · (\d+) 台行车 · 移动龙门架$"),
             r"\1 molding machines · vision inspection · auto boxing · \2 overhead cranes · mobile gantry"))
_PAT.append((re.compile(r"^(\d+) 台注塑机两排（设备清单 (\d+) 台：现有 (\d+) 台、新增 (\d+) 台；另 (\d+) 个预留位按 180T 摆上机台；东排 (\d+)、中排 (\d+)，机身按设备清单尺寸、离柱 ≥ 0\.6 m，"
                        r"两排错位摆（450T 机尾卡在中排两台 180T 之间），西墙边一条 1\.6 m 竖向通道、AMR 走紧挨着的西车道，"
                        r"机身到机身东排 ([\d.]+)–([\d.]+) m、中排 ([\d.]+)–([\d.]+) m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 ([\d.]+) m、中排 ([\d.]+) m）："
                        r"每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋$"),
             r"\1 molding machines in two rows (\2 on the equipment list: \3 existing, \4 new; plus \5 reserved positions fitted as 180 t machines; \6 in the east row, \7 in the middle row; "
             r"machine bodies to the equipment-list sizes and at least 0.6 m from columns; the two rows are staggered (the 450 t tail sits between two 180 t machines of the middle row); "
             r"a 1.6 m north–south aisle along the west wall with the AMR west lane beside it; body to body \8–\9 m in the east row and \10–\11 m in the middle row; "
             r"after the take-out / boxing units beside the machines the narrowest clear walkway is \12 m in the east row and \13 m in the middle row): "
             r"each with a take-out robot, vision inspection and auto boxing; AMRs bring full totes to the docking point at the north end of the hall, where the link conveyor carries them to Bldg 28"))

# 12-03 无尘车间草图搬进 8775：新房间名字和说明
NOTES.update({
    "更衣间": "Gowning room", "原材料仓": "Raw-material store", "货梯前通道（非洁净）": "Lift lobby passage (non-clean)",
    "西南角新隔的一间，6.8 × 2.05 ≈ 14 ㎡：人从西南楼梯进来在这里换洁净服、换鞋，过单人风淋室进洁净区；风淋室西边是旁通门（平时关，疏散和搬大件用）。"
    "南墙是楼梯间北墙（楼梯门不动），北墙、东墙是新砌的洁净隔墙；更衣柜靠南墙":
        "A new room in the SW corner, 6.8 × 2.05 ≈ 14 m²: people come in from the SW stair, change into cleanroom garments and shoes here, and enter the clean zone through a one-person air shower; "
        "west of the air shower is a bypass door (normally closed; for escape and bulky items). The south wall is the stair's north wall (stair door unchanged), the north and east walls are new clean partitions; lockers along the south wall",
    "12-03 按无尘车间草图和模具保养维修对调到南段：东墙边 ly 26.5–36.9，10.4 × 4.6 ≈ 48 ㎡，地面划线、不砌墙；两排模具架——贴东墙一排 4 格、靠东侧通道一排 3 格（中间留 2 m 口），每格约 2.0 × 1.0 m；南边紧挨着中央供料区。格数、层数、承重按模具清单定":
        "Swapped with mould maintenance on 3 Dec as on the cleanroom sketch, now the south part: along the east wall, ly 26.5–36.9, 10.4 × 4.6 ≈ 48 m², marked on the floor, no walls; two rows of mould racks — 4 bays along the east wall and 3 bays on the passage side "
        "(with a 2 m gap in the middle), each about 2.0 × 1.0 m; the central feed area is right to the south. Number of bays, levels and load rating to follow the mould list",
    "12-03 按无尘车间草图和模仓对调到北段：东墙边 ly 36.9–43.5，6.6 × 4.6 ≈ 30 ㎡，地面划线、不砌墙；贴东墙钳工台（2.0 × 0.75 m）、工具柜、清洗机，模具保养台（1.6 × 1.2 m）靠通道一侧；北线离会议室南墙 2.56 m。打磨等产尘的活要局部抽风":
        "Swapped with the mould store on 3 Dec as on the cleanroom sketch, now the north part: along the east wall, ly 36.9–43.5, 6.6 × 4.6 ≈ 30 m², marked on the floor, no walls; fitter's bench (2.0 × 0.75 m), tool cabinet and washer along the east wall, "
        "mould maintenance table (1.6 × 1.2 m) on the passage side; its north line is 2.56 m from the south wall of the meeting room. Dusty work such as grinding needs local extraction",
    "北端东边一跨隔出的那一间，5.75 × 3.81 ≈ 22 ㎡（12-03 东墙西移 0.85 m，给东北出口进来的叉车留 2.4 m 转角），约 8 人会议桌；东墙的门朝过道（改乙级防火门），北外墙另开一樘门做独立出口；墙做防火隔墙到楼板":
        "The room partitioned off in the east bay at the north end, 5.75 × 3.81 ≈ 22 m² (east wall moved 0.85 m west on 3 Dec to leave a 2.4 m corner for forklifts coming in through the NE exit), a meeting table for about 8; "
        "the east door opens to the passage (to be a Class B fire door), and a new door in the north outer wall gives it its own exit; the walls are fire partitions up to the slab",
    "12-03 按无尘车间草图：东南角 L 形约 47 ㎡（4.6 × 8.7 加通道南头那一块 2.05 × 3.64），整托树脂（8 托）都放这里，按丙类中间仓库做（塑料粒子是丙类，GB 50016 第 3.3.6 条：用防火墙和耐火极限 ≥ 1.50 h 的不燃楼板与其他部位分隔）；"
    "墙 200 厚砌块到梁底 / 楼板底，靠洁净区的几段同时是洁净区的边；北墙一樘甲级防火门（约 2.0 m，平时开着、报警自动关，6.1.5）通中央供料区，东外墙新开一樘门（约 2.0 m）货车直接进料——外墙开洞要结构确认。"
    "最终以消防设计 / 审图为准；托盘数是估的":
        "As on the cleanroom sketch of 3 Dec: L-shaped, about 47 m², in the SE corner (4.6 × 8.7 plus the 2.05 × 3.64 piece at the south end of the passage); all full pallets of resin (8) are kept here as a Class C intermediate store "
        "(plastic pellets are Class C; GB 50016 cl. 3.3.6: separated from other parts by fire walls and a non-combustible slab of at least 1.50 h); 200 mm block walls up to the beam / slab soffit, and the lengths facing the clean zone also form its boundary; "
        "a Class A fire door (about 2.0 m, normally open, closes on alarm, cl. 6.1.5) in the north wall leads to the central feed area, and a new door (about 2.0 m) in the east outer wall lets trucks deliver directly — the opening in the outer wall needs a structural check. "
        "Subject to the fire design / plan review; the number of pallets is an estimate",
})

# 12-03 管廊沿 9 号柱列（两排不再错位）：说明换了说法
_PAT.append((re.compile(r"^(\d+) 台注塑机两排（设备清单 (\d+) 台：现有 (\d+) 台、新增 (\d+) 台；另 (\d+) 个预留位按 180T 摆上机台；东排 (\d+)、中排 (\d+)，机身按设备清单尺寸、离柱 ≥ 0\.6 m，"
                        r"两排机尾对着 9 号柱列上的集中供料管廊，西墙边一条 1\.6 m 竖向通道、AMR 走紧挨着的西车道（1\.2 m），"
                        r"机身到机身东排 ([\d.]+)–([\d.]+) m、中排 ([\d.]+)–([\d.]+) m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 ([\d.]+) m、中排 ([\d.]+) m）："
                        r"每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋$"),
             r"\1 molding machines in two rows (\2 on the equipment list: \3 existing, \4 new; plus \5 reserved positions fitted as 180 t machines; \6 in the east row, \7 in the middle row; "
             r"machine bodies to the equipment-list sizes and at least 0.6 m from columns; the tails of both rows face the central feed rack on column line 9; "
             r"a 1.6 m north–south aisle along the west wall with the AMR west lane (1.2 m) beside it; body to body \8–\9 m in the east row and \10–\11 m in the middle row; "
             r"after the take-out / boxing units beside the machines the narrowest clear walkway is \12 m in the east row and \13 m in the middle row): "
             r"each with a take-out robot, vision inspection and auto boxing; AMRs bring full totes to the docking point at the north end of the hall, where the link conveyor carries them to Bldg 28"))

# 12-03 下午 新设备表 16 台（不再摆预留位）：页面说明
_PAT.append((re.compile(r"^(\d+) 台注塑机两排（按注塑部新厂机台需求明细：现有 (\d+) 台、新增 (\d+) 台；东排 (\d+)、中排 (\d+)，机身按清单尺寸（含住友 280T 双色机 7\.8 × 3\.0 m）、离柱 ≥ 0\.6 m，"
                        r"两排机尾对着 9 号柱列上的集中供料管廊，西墙边一条 1\.6 m 竖向通道、AMR 走紧挨着的西车道（1\.2 m），"
                        r"机身到机身东排 ([\d.]+)–([\d.]+) m、中排 ([\d.]+)–([\d.]+) m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 ([\d.]+) m、中排 ([\d.]+) m）："
                        r"每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋$"),
             r"\1 molding machines in two rows (per the injection department's machine list for the new plant: \2 existing, \3 new; \4 in the east row, \5 in the middle row; "
             r"machine bodies to the list sizes (including a Sumitomo 280 t two-shot machine, 7.8 × 3.0 m) and at least 0.6 m from columns; the tails of both rows face the central feed rack on column line 9; "
             r"a 1.6 m north–south aisle along the west wall with the AMR west lane (1.2 m) beside it; body to body \6–\7 m in the east row and \8–\9 m in the middle row; "
             r"after the take-out / boxing units beside the machines the narrowest clear walkway is \10 m in the east row and \11 m in the middle row): "
             r"each with a take-out robot, vision inspection and auto boxing; AMRs bring full totes to the docking point at the north end of the hall, where the link conveyor carries them to Bldg 28"))

# 12-03 傍晚 加两台 180T（清单外）：页面说明多了「另加 n 台」
_PAT.append((re.compile(r"^(\d+) 台注塑机两排（按注塑部新厂机台需求明细：现有 (\d+) 台、新增 (\d+) 台；另加 (\d+) 台（清单外，按 180T 摆）；东排 (\d+)、中排 (\d+)，机身按清单尺寸（含住友 280T 双色机 7\.8 × 3\.0 m）、离柱 ≥ 0\.6 m，"
                        r"两排机尾对着 9 号柱列上的集中供料管廊，西墙边一条 1\.6 m 竖向通道、AMR 走紧挨着的西车道（1\.2 m），"
                        r"机身到机身东排 ([\d.]+)–([\d.]+) m、中排 ([\d.]+)–([\d.]+) m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 ([\d.]+) m、中排 ([\d.]+) m）："
                        r"每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋$"),
             r"\1 molding machines in two rows (per the injection department's machine list for the new plant: \2 existing, \3 new; plus \4 added beyond the list, fitted as 180 t; \5 in the east row, \6 in the middle row; "
             r"machine bodies to the list sizes (including a Sumitomo 280 t two-shot machine, 7.8 × 3.0 m) and at least 0.6 m from columns; the tails of both rows face the central feed rack on column line 9; "
             r"a 1.6 m north–south aisle along the west wall with the AMR west lane (1.2 m) beside it; body to body \7–\8 m in the east row and \9–\10 m in the middle row; "
             r"after the take-out / boxing units beside the machines the narrowest clear walkway is \11 m in the east row and \12 m in the middle row): "
             r"each with a take-out robot, vision inspection and auto boxing; AMRs bring full totes to the docking point at the north end of the hall, where the link conveyor carries them to Bldg 28"))

# 12-03 晚 中央供料区砌墙成间、原材料仓门挪到西南角加宽到 2.4 m：两段说明各加一句
_RAW_ZH = "12-03 晚 用户截图「要砌墙」：中央供料区砌墙成间（200 厚砌块到楼板底，西墙顶替这一段洁净隔墙），两樘甲级防火门——北墙 2.0 m 正对东侧通道、西南角 2.4 m 通原材料仓，都常开、火灾自动关；地牛从原材料仓进料门进、出西南角门进供料间。"
_RAW_EN = (" Update, evening of 3 Dec: the central feed area is walled in as a room (200 mm blockwork up to the slab, its west wall replacing this stretch of the cleanroom partition), "
           "with two class A fire doors, both held open and closing on alarm: 2.0 m in the north wall facing the east aisle and 2.4 m at the south-west corner into the raw-material store; "
           "pallet trucks come in through the raw-material store's delivery door and out through the south-west door into the feed room.")
_FIRE_ZH = "12-03 晚：通中央供料区的甲级防火门挪到西南角（lx 20.4–22.8）、加宽到 2.4 m，和供料间北门、东侧通道对成一条直线；门口那 2 托挪到北墙下。"
_FIRE_EN = (" Update, evening of 3 Dec: the class A fire door to the central feed room moved to the south-west corner (x 20.4–22.8) and widened to 2.4 m, "
            "in line with the feed room's north door and the east aisle; the 2 pallets in front of it moved to the north wall.")
for _k in [k for k in NOTES if k.startswith("11-21 晚挪到车间里东墙边南段：4.6 × 21.0") and k.endswith("待注塑部定")]:
    NOTES[_k + _RAW_ZH] = NOTES[_k] + _RAW_EN
for _k in [k for k in NOTES if k.startswith("12-03 按无尘车间草图：东南角 L 形约 47 ㎡") and k.endswith("最终以消防设计 / 审图为准；托盘数是估的")]:
    NOTES[_k.replace("最终以消防设计 / 审图为准；托盘数是估的", _FIRE_ZH + "最终以消防设计 / 审图为准；托盘数是估的")] = NOTES[_k] + _FIRE_EN

# 12-03 晚「8775 的通道也改成 1.4+1.6」：说明里西车道 1.2 → 1.4、原材料仓西南角门坐标跟着西移 0.25
_PAT.append((re.compile(r"^(\d+) 台注塑机两排（按注塑部新厂机台需求明细：现有 (\d+) 台、新增 (\d+) 台；另加 (\d+) 台（清单外，按 180T 摆）；东排 (\d+)、中排 (\d+)，机身按清单尺寸（含住友 280T 双色机 7\.8 × 3\.0 m）、离柱 ≥ 0\.6 m，"
                        r"两排机尾对着 9 号柱列上的集中供料管廊，西墙边一条 1\.6 m 竖向通道、AMR 走紧挨着的西车道（1\.4 m），"
                        r"机身到机身东排 ([\d.]+)–([\d.]+) m、中排 ([\d.]+)–([\d.]+) m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 ([\d.]+) m、中排 ([\d.]+) m）："
                        r"每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋$"),
             r"\1 molding machines in two rows (per the injection department's machine list for the new plant: \2 existing, \3 new; plus \4 added beyond the list, fitted as 180 t; \5 in the east row, \6 in the middle row; "
             r"machine bodies to the list sizes (including a Sumitomo 280 t two-shot machine, 7.8 × 3.0 m) and at least 0.6 m from columns; the tails of both rows face the central feed rack on column line 9; "
             r"a 1.6 m north–south aisle along the west wall with the AMR west lane (1.4 m) beside it; body to body \7–\8 m in the east row and \9–\10 m in the middle row; "
             r"after the take-out / boxing units beside the machines the narrowest clear walkway is \11 m in the east row and \12 m in the middle row): "
             r"each with a take-out robot, vision inspection and auto boxing; AMRs bring full totes to the docking point at the north end of the hall, where the link conveyor carries them to Bldg 28"))
for _k in [k for k in NOTES if "（lx 20.4–22.8）、加宽到 2.4 m" in k]:
    NOTES[_k.replace("（lx 20.4–22.8）", "（lx 20.15–22.55）")] = NOTES[_k].replace("(x 20.4–22.8)", "(x 20.15–22.55)")

# 12-03 晚 东边过道 2 m：原材料仓西南角门坐标东移 0.6
for _k in [k for k in NOTES if "（lx 20.15–22.55）、加宽到 2.4 m" in k]:
    NOTES[_k.replace("（lx 20.15–22.55）", "（lx 20.75–23.15）")] = NOTES[_k].replace("(x 20.15–22.55)", "(x 20.75–23.15)")

# 12-03 晚 8775 东边过道 2 m：洁净区里新加的 0.8 m 人行道
NOTES["东侧人行道"] = "East walkway"
NAMES.update({"东侧人行道": "East walkway"})

# 12-03 晚 28栋1F 洗手间门按装修公司 11-30 图（wh28_unmanned.ts 20:56 改的）
NOTES.update({"实测图上货梯东边现有的一间（楼上男女卫正下方，排水立管直通），用作洗手间；门在东头（lx 16.19–17.04，0.85 m，按装修公司 11-30 图）朝南":
              "An existing room east of the freight lift on the as-built drawing (directly below the restrooms upstairs, drain stack runs straight down), used as the restroom; door at the east end (lx 16.19–17.04, 0.85 m, per the contractor's 11-30 drawing) facing south"})

# 12-04 用户截图「墙做到这个柱子吧」：模仓说明里的范围、面积
for _k in [k for k in NOTES if k.startswith("12-03 按无尘车间草图和模具保养维修对调到南段：东墙边 ly 26.5–36.9，10.4 × 4.6 ≈ 48 ㎡，地面划线、不砌墙；")]:
    NOTES[_k.replace("12-03 按无尘车间草图和模具保养维修对调到南段：东墙边 ly 26.5–36.9，10.4 × 4.6 ≈ 48 ㎡，地面划线、不砌墙；", "12-03 按无尘车间草图和模具保养维修对调到南段：东墙边 ly 25.02–36.9，11.9 × 4.8 ≈ 57 ㎡，地面划线、不砌墙；")] = NOTES[_k].replace("ly 26.5–36.9, 10.4 × 4.6 ≈ 48 m²", "ly 25.02–36.9, 11.9 × 4.8 ≈ 57 m²")

# 12-04「这个柱子分给模具仓库和保养吧」：模仓南沿 25.02 → 24.66
for _k in [k for k in NOTES if k.startswith("12-03 按无尘车间草图和模具保养维修对调到南段：东墙边 ly 25.02–36.9，11.9 × 4.8 ≈ 57 ㎡，地面划线、不砌墙；")]:
    NOTES[_k.replace("东墙边 ly 25.02–36.9，11.9 × 4.8 ≈ 57 ㎡", "东墙边 ly 24.66–36.9，12.2 × 4.8 ≈ 59 ㎡")] = NOTES[_k].replace("ly 25.02–36.9, 11.9 × 4.8 ≈ 57 m²", "ly 24.66–36.9, 12.2 × 4.8 ≈ 59 m²")

# 12-04「只西移 0.2 m」：原材料仓西南角门坐标（12-04 收人行道后回到 20.75–23.15，再西移 0.19）
for _k in [k for k in NOTES if "（lx 20.75–23.15）、加宽到 2.4 m" in k]:
    NOTES[_k.replace("（lx 20.75–23.15）", "（lx 20.56–22.96）")] = NOTES[_k].replace("(x 20.75–23.15)", "(x 20.56–22.96)")

# 12-03 晚「加到1.2」（东侧人行道）：原材料仓西南角门坐标东移 0.4
for _k in [k for k in NOTES if "（lx 20.75–23.15）、加宽到 2.4 m" in k]:
    NOTES[_k.replace("（lx 20.75–23.15）", "（lx 21.15–23.55）")] = NOTES[_k].replace("(x 20.75–23.15)", "(x 21.15–23.55)")

# 12-03 晚 报建差异确认页（按匠芯 11-30）：26栋3F 茶水间 / 更衣区，28栋2F 更衣区
NOTES.update({
    '12-16 新砌（群里史经理「变压房5平方够了」）：老化架 AC110V 用的降压变压器 + 110V 配电箱；约 5.0 ㎡，和带电池半成品间之间隔墙；200 厚砌块墙到楼板底，乙级防火门 1.0 m 向老化房开。变压器容量、散热排风以电气设计为准':
        "New on 16 Dec (production manager: 5 m2 is enough for the transformer room): step-down transformer and 110 V board for the AC110V burn-in racks; about 5.0 m2, separated from the battery semi-finished goods room by a wall; 200 mm block walls to the slab, a 1.0 m Class B fire door opening into the burn-in room. Transformer rating and heat extraction to be confirmed by the electrical design",
    '12-16 新砌（群里史经理「带电池半成品要给15平方放」，用户随后定两间合计 15 ㎡）：放带电池的半成品、充电，北墙、西墙各一个充电架，门在南墙靠隔墙；约 10.0 ㎡，和变压房之间隔墙；200 厚砌块墙到楼板底，乙级防火门 1.0 m 向老化房开；锂电池存放、充电的消防措施以消防设计为准':
        "New on 16 Dec (15 m2 for this room and the transformer room together, decided the same day): storage and charging of battery-fitted semi-finished goods, one charging rack on the north wall and one on the west wall, door in the south wall next to the partition; about 10.0 m2, separated from the transformer room by a wall; 200 mm block walls to the slab, a 1.0 m Class B fire door opening into the burn-in room; fire measures for lithium-battery storage and charging to be set by the fire design",
    '12-03 按匠芯 11-30：治具房西头隔出约 10.9 ㎡（lx 17.98–20.93），门在西墙卫生间前室这边（ly 46.36–47.17，单开 0.82 m）；前室东北角原来的小间拆掉；给排水待装修公司确认':
        "3 Dec, following the contractor's 30 Nov drawing: about 10.9 m² partitioned off the west end of the fixture room (x 17.98–20.93), door in the west wall on the toilet-lobby side (y 46.36–47.17, single 0.82 m); the small closet in the lobby is removed; plumbing to be confirmed by the fit-out contractor",
    '12-03 按匠芯 11-30：治具房西头隔出约 10.9 ㎡（lx 17.98–20.93）；前室东北角原来的小间拆掉；12-16 同 28栋2F：不装门、南面不砌墙，对电梯厅东延的那段敞开；给排水待装修公司确认':
        "3 Dec, following the contractor's 30 Nov drawing: about 10.9 m² at the west end of the fixture room (x 17.98–20.93); the small closet in the lobby is removed; on 16 Dec, as on 28-2F: no door and no south wall, open onto the lift-lobby extension; plumbing to be confirmed by the fit-out contractor",
    '经双人双吹风淋室进出：南门进更衣区、北门到主通道；更衣柜沿东墙、南墙；12-03 按匠芯 11-30 北墙收到 ly 3.84（风淋室东边不再北扩），约 16 ㎡':
        "Entered through the two-person air shower: south door into the changing room, north door to the main aisle; lockers along the east and south walls; on 3 Dec the north wall moves to y 3.84 per the contractor's 30 Nov drawing (no extension east of the shower), about 16 m²",
    '12-03 按匠芯 11-30：北墙在 ly 3.75，风淋室在东北角（lx 11.21–12.61），西头一樘双开 1.6 m 门直通车间；不再北扩；更衣柜沿东墙、南墙':
        "3 Dec, following the contractor's 30 Nov drawing: north wall at y 3.75, air shower in the NE corner (x 11.21–12.61), a 1.6 m double door at the west end straight into the workshop; no northern extension; lockers along the east and south walls",
    # 12-04 28栋2F 更衣区北墙挪到 ly 5.65，风淋室嵌在北墙上，旁边疏散门（floors_upper._chg28_1204_edit）
    ("12-04：北墙在 ly 5.65，双人双吹风淋室（lx 11.21–12.61，匠芯 11-30 的位置）嵌在北墙上，出风淋室就是车间主通道南头；"
     "风淋室西边一樘双开 1.6 m 疏散门（lx 9.31–10.91），平时关闭、向更衣区开，只出不进；更衣柜沿东墙、南墙"):
        "4 Dec: north wall at y 5.65 with the two-person air shower (x 11.21–12.61, the contractor's 30 Nov position) set into it, opening straight onto the south end of the workshop's main aisle; "
        "a 1.6 m double emergency-exit door west of the shower (x 9.31–10.91), normally closed, opening into the changing room, exit only; lockers along the east and south walls",
})
NOTES.update({   # 12-04 产线长度只取 14 / 16 m（floors_upper LINE_Y / CAD_ADD）
    '地面划线区；12-02 西边让出过 2.4 m 做 AGV 通道，12-03 用户不要这条通道，恢复约 151 ㎡；12-04 线 5 改南北向 16 m 放东边柱子东面，东边让到柱子，约 109 ㎡':
        "Floor-marked zone; a 2.4 m AGV lane was taken from its west side on 2 Dec and removed on 3 Dec at the user's request, back to about 151 m²; on 4 Dec line 5 turned north-south (16 m) beside the east building columns, so the zone now stops at the columns, about 109 m²",
    '地面划线区；12-01 从西带南头（ly 3.94–9.0）挪到北头（ly 41.0–46.08，垂直输送机那头），约 33 ㎡（11-30 从 46 缩过）；12-02 南界往北收 0.2 m 到 ly 41.2，约 32 ㎡，离线 3 / 线 4 线头 2.4 m（潜伏 AGV 线头区）。东北角是天车取箱点（12-02 晚 垂直输送机拆掉后改人工接料台，齐套箱推车从货梯上来）和进走廊那段轨道，那一角不堆高；北楼梯门开在走廊，不经过暂放区。12-04 线 3 / 线 4 加长到 14 m（线头到 ly 41.2），南界跟着北移到 ly 43.6（线头区 2.4 m），只剩北头一条约 16 ㎡':
        'Floor-marked zone; on 1 Dec moved from the south end of the west band (ly 3.94–9.0) to the north end (ly 41.0–46.08, the vertical conveyor end), about 33 m² (reduced from 46 on 30 Nov); on 2 Dec its south edge moved 0.2 m north to ly 41.2, about 32 m², 2.4 m from the heads of lines 3 / 4 (jacking-AGV head zone). The overhead pick point is in its NE corner (a manual receiving table since the vertical conveyor was removed on the evening of 2 Dec; kit totes come up the goods lift on carts) with the rail into the corridor, so nothing is stacked high in that corner; the north stair door opens onto the corridor, not through the staging area. 4 Dec: lines 3 / 4 grow to 14 m (heads at ly 41.2), so the south edge moves north to ly 43.6 (2.4 m head zone), leaving a strip of about 16 m² at the north end',
})

NOTES.update({   # 12-04 下午 用户截图：东墙边从南往北「品质」「40m 原料仓」「80m 供料系统」「模具仓+保养」，充电位挪西北角
    '12-04 东墙边重新分以后：中央供料间在东侧通道东边，lx 22.02–26.85、ly 15.26–31.68，4.83 × 16.42 ≈ 79 ㎡（用户要 80 ㎡），砌墙成间（200 厚砌块到楼板底）；'
    '南墙是原材料仓北墙，一樘 2.4 m 甲级防火门通原材料仓（常开、火灾自动关），西墙一樘 2.0 m 甲级防火门对东侧通道（往供料间里开），北墙贴东墙壁柱南面、北边是模仓。'
    '集中干燥 4 套、除湿机组、真空泵 3 台贴东墙，分配站在前面，层板架在北段；进门那一段空着走地牛。供料间在洁净区外：货车停楼东侧，原料从原材料仓东外墙的进料门进仓，再进供料间；'
    '开袋、真空泵排气要局部抽风。管道离地约 3.9 m：从分配站沿原料仓北墙往西，穿过东隔墙，贴原料仓、品质室西墙往南，到车间南头再往西进管廊（约 2.6 m 高），沿管廊往北，每台机一根支管。'
    '托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定':
        "After the 4 Dec re-split of the east-wall strip: the central feed room sits east of the east aisle, x 22.02–26.85, y 15.26–31.68, 4.83 × 16.42 ≈ 79 m² (the user asked for 80 m²), "
        "walled in (200 mm blockwork up to the slab). Its south wall is the raw-material store's north wall, with a 2.4 m class A fire door into the store (held open, closes on fire alarm); "
        "a 2.0 m class A fire door in the west wall faces the east aisle (opens into the feed room); the north wall sits against the south face of the east-wall pilaster, with the mould store beyond. "
        "4 central dryers, the dehumidifier unit and 3 vacuum pumps stand along the east wall, the distribution station in front of them and the shelving at the north end; the entrance end is kept clear for the pallet jack. "
        "The feed room is outside the clean zone: trucks park on the east side of the building, resin enters the store through the new east-wall delivery door and then the feed room; "
        "bag opening and vacuum-pump exhaust need local extraction. Pipes run about 3.9 m up: from the distribution station west along the store's north wall, through the east partition, "
        "south along the west walls of the store and the QC room, then west at the south end of the hall into the utility bridge (about 2.6 m high), north along it, one branch per machine. "
        "Pallet, dryer and pump counts are estimates (no consumption data yet), to be confirmed by the moulding department",
    '12-04 东墙边重新分：东南角品质室北边，lx 20.36–26.85、ly 9.1–15.26，6.49 × 6.16 ≈ 40 ㎡（用户要 40 ㎡），整托树脂 7 托（西墙边 4 托、南墙边 3 托，离墙 ≥ 0.5 m），'
    '按丙类中间仓库做（塑料粒子是丙类，GB 50016 第 3.3.6 条：用防火墙和耐火极限 ≥ 1.50 h 的不燃楼板与其他部位分隔）；墙 200 厚砌块到楼板底，西墙同时是洁净区的边。'
    '北墙一樘 2.4 m 甲级防火门通中央供料间（平时开着、报警自动关），东外墙新开一樘 1.8 m 进料门（ly 8.95–10.75，东墙壁柱南边）货车直接进料——外墙开洞要结构确认。最终以消防设计 / 审图为准；托盘数是估的':
        "4 Dec re-split of the east-wall strip: north of the QC room in the SE corner, x 20.36–26.85, y 9.1–15.26, 6.49 × 6.16 ≈ 40 m² (the user asked for 40 m²), 7 full pallets of resin "
        "(4 along the west wall, 3 along the south wall, ≥ 0.5 m off the walls), built as a class C intermediate store (plastic pellets are class C; GB 50016 clause 3.3.6: separated by fire walls "
        "and a non-combustible slab of ≥ 1.50 h). 200 mm blockwork walls up to the slab; the west wall is also the clean-zone boundary. A 2.4 m class A fire door in the north wall leads to the central "
        "feed room (normally open, closes on alarm); a new 2.0 m delivery door in the east outer wall (y 12.6–14.6) takes resin straight off the truck (the opening needs a structural check). "
        "Final details per the fire design / plan review; pallet count is an estimate",
    '12-04 挪到西北角：北横通道南边、中排北头去掉一台机的位置，4 个充电位一字排（车头朝南，充电桩在车头前），不隔间；AMR 在北横通道上开到车位正北、原地转向朝南直着开进去，'
    '充完倒回通道接着往东去对接台。原来东南角那块改成品质室':
        "Moved to the NW corner on 4 Dec: south of the north cross aisle, where one machine at the north end of the middle row was removed; 4 charging bays in a row (nose south, charger in front of the nose), "
        "not walled off. An AMR drives along the north cross aisle to just north of its bay, turns on the spot to face south and drives straight in; after charging it reverses back onto the aisle "
        "and carries on east to the docking station. The old SE-corner charging area is now the QC room",
})

NOTES.update({   # 12-04 晚「供料区域把过道合并进来」（中央供料间 107 ㎡）、「保养区到北墙」（模具保养维修（北））
    '12-04 晚 东侧通道南段并进来以后：中央供料间 lx 20.36–26.85、ly 15.26–31.68，6.49 × 16.42 ≈ 107 ㎡，砌墙成间（200 厚砌块到楼板底），西墙同时是洁净区的边；'
    '南墙是原材料仓北墙，一樘 2.4 m 甲级防火门通原材料仓（常开、火灾自动关）；北墙西头一樘 1.6 m 甲级防火门对东侧通道（往供料间里开），北墙贴东墙壁柱南面、北边是模仓。'
    '集中干燥 4 套、除湿机组、真空泵 3 台贴东墙，分配站在前面，层板架在北段；西边并进来的那一条（约 1.7 m 宽）空着走地牛和人。供料间在洁净区外：货车停楼东侧，原料从原材料仓东外墙的进料门进仓，再进供料间；'
    '开袋、真空泵排气要局部抽风。管道离地约 3.9 m：从分配站沿原料仓北墙往西，穿过供料间西墙（洁净区的边），贴原料仓、品质室西墙往南，到车间南头再往西进管廊（约 2.6 m 高），沿管廊往北，每台机一根支管。'
    '托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定':
        "Evening of 4 Dec, after the south part of the east aisle was merged in: the central feed room spans x 20.36–26.85, y 15.26–31.68, 6.49 × 16.42 ≈ 107 m², "
        "walled in (200 mm blockwork up to the slab); its west wall is also the clean-zone boundary. Its south wall is the raw-material store's north wall, with a 2.4 m class A fire door into the store "
        "(held open, closes on fire alarm); a 1.6 m class A fire door at the west end of the north wall faces the east aisle (opens into the feed room); the north wall sits against the south face "
        "of the east-wall pilaster, with the mould store beyond. 4 central dryers, the dehumidifier unit and 3 vacuum pumps stand along the east wall, the distribution station in front of them "
        "and the shelving at the north end; the merged strip on the west side (about 1.7 m wide) is kept clear for the pallet jack and people. "
        "The feed room is outside the clean zone: trucks park on the east side of the building, resin enters the store through the new east-wall delivery door and then the feed room; "
        "bag opening and vacuum-pump exhaust need local extraction. Pipes run about 3.9 m up: from the distribution station west along the store's north wall, through the feed room's west wall "
        "(the clean-zone boundary), south along the west walls of the store and the QC room, then west at the south end of the hall into the utility bridge (about 2.6 m high), north along it, "
        "one branch per machine. Pallet, dryer and pump counts are estimates (no consumption data yet), to be confirmed by the moulding department",
    '12-04 东墙边重新分、注塑车间办公室去掉：模具保养维修在模仓北边，东墙边 ly 41.0–45.8，4.8 × 4.43 ≈ 21 ㎡（12-16 东侧通道扩到 2 m，此前约 23 ㎡），地面划线、不砌墙，在行车 3 下面；模具保养台（1.6 × 1.2 m）靠通道一侧，贴东墙工具柜、清洗机，'
    '北头空着暂放待修 / 修好的模具（行车吊上吊下）。12-04 晚「保养区到北墙」：北边隔着 1.5 m 过道（通东北出口）还有一块模具保养维修（北），钳工台挪到那边。打磨等产尘的活要局部抽风':
        "4 Dec re-split of the east-wall strip, with the moulding office removed: mould maintenance sits north of the mould store along the east wall, y 41.0–45.8, 4.8 × 4.43 ≈ 21 m² (about 23 m² before the east aisle was widened to 2 m on 16 Dec), "
        "floor-marked, not walled, under crane 3; the mould maintenance table (1.6 × 1.2 m) is on the aisle side, the tool cabinet and the washer against the east wall, and the north end is kept clear "
        "for moulds waiting for or back from maintenance (the crane lifts them on and off). Evening of 4 Dec, \"maintenance up to the north wall\": across the 1.5 m walkway (to the NE exit) "
        "there is a second block, Mold maintenance (north); the fitter's bench moved there. Grinding and other dusty work needs local extraction",
    '12-04 晚 用户「保养区到北墙」：原注塑车间办公室那一条的北半边，lx 17.64–25.35、ly 47.33–49.87，7.7 × 2.5 ≈ 20 ㎡，地面划线、不砌墙；'
    '和南边行车下的模具保养维修（ly 41.0–45.8）隔着 1.5 m 过道（东侧通道北头 → 东北出口，不能堆东西），东头让出东北出口门里 1.5 m 净空。'
    '贴北墙从西往东：备件柜 2 个、打磨台（带局部抽风）、钳工台；不在行车下面，重的模具在南边那块拆装':
        "Evening of 4 Dec, the user: \"maintenance up to the north wall\": the north half of the former moulding-office strip, x 17.64–25.35, y 47.33–49.87, 7.7 × 2.5 ≈ 20 m², floor-marked, not walled. "
        "A 1.5 m walkway (north end of the east aisle → NE exit, keep clear) separates it from the mould maintenance area under the crane (y 41.0–45.8); its east end leaves 1.5 m clear inside the NE exit. "
        "Along the north wall from west to east: 2 spare-parts cabinets, a grinding bench (with local extraction) and the fitter's bench. It is not under the crane, so heavy moulds are taken apart in the southern block",
})
NAMES.update({"模具保养维修（北）": "Mold maintenance (north)", "东北出口净空": "NE exit clearance"})

NOTES.update({   # 12-04 晚「充电位按框放」
    "12-04 晚 按用户框的位置：贴北隔墙西段（货淋室南门东边），4 个充电位一字排，车头朝北、充电桩贴隔墙，不隔间；北横通道西段让到南边（ly 38.75）绕过去，AMR 在绕行段上开到车位正南、原地转向朝北直着开进去，充完倒回绕行段接着往东去对接台。车之间约 0.1 m，停车精度待海柔确认":
        "Evening of 4 Dec, where the user boxed it: along the west part of the north partition (east of the cargo shower's south door), 4 charging bays in a row, nose north with the chargers on the partition, not walled off. "
        "The west part of the north cross aisle detours south (y 38.75); an AMR drives along the detour to just south of its bay, turns on the spot to face north and drives straight in; after charging it reverses back onto the detour "
        "and carries on east to the docking station. Only about 0.1 m between parked AMRs; parking accuracy to be confirmed with Hai Robotics",
})
NAMES.update({"北横通道绕行段（AMR）": "North cross-aisle detour (AMR)"})

NOTES.update({   # 12-05「80平方供料」「20平方品质」
    "12-05 缩到约 80 ㎡、整体南移：中央供料间 lx 20.36–26.85、ly 13.36–25.7，6.49 × 12.34 ≈ 80 ㎡（原材料仓保持 40 ㎡，省出来的都并给模仓），砌墙成间（200 厚砌块到楼板底），西墙同时是洁净区的边；南墙是原材料仓北墙，一樘 2.4 m 甲级防火门通原材料仓（常开、火灾自动关）；北墙西头一樘 1.6 m 甲级防火门对东侧通道（往供料间里开），北边是模仓。集中干燥 4 套、除湿机组、真空泵 3 台贴东墙，分配站在前面，层板架在北段；西边并进来的那一条（约 1.7 m 宽）空着走地牛和人。供料间在洁净区外：货车停楼东侧，原料从原材料仓东外墙的进料门进仓，再进供料间；开袋、真空泵排气要局部抽风。管道离地约 3.9 m：从分配站沿原料仓北墙往西，穿过供料间西墙（洁净区的边），贴原料仓、品质室西墙往南，到车间南头再往西进管廊（约 2.6 m 高），沿管廊往北，每台机一根支管。托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定":
        "Cut to about 80 m² and moved south on 5 Dec: central feeding room x 20.36–26.85, y 13.36–25.7, 6.49 × 12.34 ≈ 80 m² (the raw-material store stays at 40 m²; the space saved all goes to the mould store). Walled in (200 mm blockwork to the slab soffit); the west wall is also the edge of the clean zone. "
        "The south wall is the raw-material store's north wall, with a 2.4 m class A fire door to the store (held open, closes on alarm); at the west end of the north wall a 1.6 m class A fire door faces the east aisle (opens into the feeding room); the mould store is to the north. "
        "4 central dryers, a dehumidifier unit and 3 vacuum pumps stand against the east wall with the distribution station in front and a shelf rack in the north part; the strip added on the west (about 1.7 m wide) is kept clear for pallet jacks and people. "
        "The feeding room is outside the clean zone: trucks park on the east side of the building, resin goes in through the intake door in the raw-material store's east wall, then into the feeding room; bag opening and vacuum-pump exhaust need local extraction. "
        "Pipes run about 3.9 m up: from the distribution station west along the store's north wall, through the feeding room's west wall (edge of the clean zone), south along the store and QC room west walls, west at the south end into the pipe gallery (about 2.6 m up), then north along it with one branch per machine. "
        "Pallet count and dryer and pump numbers are estimates (no consumption data yet); to be set by the moulding department",
    "12-05 供料间缩到 80 ㎡、整体南移以后：模仓在东墙边 ly 25.8–41.0，15.2 × 4.8 ≈ 73 ㎡，地面划线、不砌墙；两排模具架在北段——贴东墙一排 4 格、靠东侧通道一排 3 格（中间留 2 m 口），每格约 2.0 × 1.0 m；南段约 7 m 空着，暂放模具、模具车。南边是供料间北墙，北边紧挨模具保养维修；行车 3 只盖到 ly 32.25 往北，南段吊不到。格数、层数、承重按模具清单定":
        "After the feeding room was cut to 80 m² and moved south on 5 Dec: mould store along the east wall, y 25.8–41.0, 15.2 × 4.8 ≈ 73 m², floor-marked, no walls; two rows of mould racks in the north part — 4 bays against the east wall and 3 along the east aisle (2 m gap in the middle), each about 2.0 × 1.0 m. "
        "The southern ~7 m is left clear for staging moulds and mould trolleys. The feeding room's north wall is to the south and mould maintenance directly north; crane 3 only covers y 32.25 northwards, so it cannot reach the southern part. Bay count, levels and load per the mould list",
    "12-05 缩到约 20 ㎡：东南角一间，lx 20.36–26.85、ly 4.1–7.2，6.49 × 3.1 ≈ 20 ㎡，在洁净区里、只从车间进出；西墙对东侧人行道：南段一樘 1.2 m 疏散门（双扇平开、往车间开），北段一樘观察窗 1.2 m（固定窗，窗台 1.0 m）；北墙是原料仓的防火墙，南边是电房，东边是外墙。墙做到楼板；台面、仪器、要不要单独送风按品质部定":
        "Cut to about 20 m² on 5 Dec: SE corner room, x 20.36–26.85, y 4.1–7.2, 6.49 × 3.1 ≈ 20 m², inside the clean zone and entered only from the hall. West wall on the east walkway: a 1.2 m exit door at the south end (double leaf, opens to the hall) and a 1.2 m fixed observation window at the north end (sill 1.0 m). "
        "The north wall is the raw-material store's fire wall, the electrical room is to the south and the external wall to the east. Walls to the slab; benches, instruments and whether it needs its own air supply are for QA to decide",
})

NOTES.update({   # 12-05 原材料仓并进品质室空出来的那块
    "12-05 保持 40 ㎡、跟着品质室往南挪：东南角品质室北边，lx 20.36–26.85、ly 7.2–13.36，6.49 × 6.16 ≈ 40 ㎡，整托树脂 7 托（西墙边 4 托、南墙边 2 托、东北角 1 托，离墙 ≥ 0.5 m），按丙类中间仓库做（塑料粒子是丙类，GB 50016 第 3.3.6 条：用防火墙和耐火极限 ≥ 1.50 h 的不燃楼板与其他部位分隔）；墙 200 厚砌块到楼板底，西墙同时是洁净区的边。北墙一樘 2.4 m 甲级防火门通中央供料间（平时开着、报警自动关），东外墙新开一樘 1.8 m 进料门（ly 8.95–10.75，东墙壁柱南边）货车直接进料——外墙开洞要结构确认。最终以消防设计 / 审图为准；托盘数是估的":
        "Kept at 40 m² and moved south with the QC room on 5 Dec: north of the SE-corner QC room, x 20.36–26.85, y 7.2–13.36, 6.49 × 6.16 ≈ 40 m², 7 full pallets of resin (4 along the west wall, 2 along the south wall, 1 in the NE corner, ≥ 0.5 m off the walls). Built as a class C intermediate store (plastic pellets are class C; GB 50016 cl. 3.3.6: separated from other parts by fire walls and a non-combustible floor of ≥ 1.50 h); 200 mm blockwork walls to the slab soffit, the west wall also being the edge of the clean zone. A 2.4 m class A fire door in the north wall to the central feeding room (held open, closes on alarm), and a new 1.8 m intake door in the east external wall (y 8.95–10.75, south of the wall pier) so trucks unload straight in — the new opening needs structural sign-off. Subject to the fire design and plan review; pallet count is an estimate",
})

NOTES.update({   # 12-07「这一台机器也去掉吧，然后给AMR做过道」「提升机做到车间内部」
    "贴北隔墙西段（货淋室南门东边），4 个充电位一字排，车头朝北、充电桩贴隔墙，不隔间，车位中心距 1.1 m（车之间 0.2 m）；12-07 北横通道挪到南边 ly 37.8（东排最北那台的位置），AMR 在北横通道上开到车位正南、原地转向朝北直着开约 2.7 m 进去，充完倒回北横通道接着往东去提升机对接台":
        "Along the west part of the north partition (east of the cargo shower's south door): 4 charging bays in a row, nose north with the chargers on the partition, not walled off, bays 1.1 m apart (0.2 m between AMRs). "
        "Since 7 Dec the north cross aisle runs further south at y 37.8 (where the northernmost east-row machine was): an AMR drives along it to just south of its bay, turns on the spot to face north and drives about 2.7 m straight in; "
        "after charging it reverses back onto the cross aisle and carries on east to the docking station at the lift",
})
NAMES.update({"北横通道（AMR）": "North cross aisle (AMR)"})

# 12-07「这个墙壁做给模具外面，然后行车拉到这个柱子这里来」：供料间北墙挪到东墙壁柱南面、行车 3 往南接到 25.02 壁柱
_derive("12-05 缩到约 80 ㎡、整体南移：中央供料间 lx 20.36–26.85、ly 13.36–25.7，6.49 × 12.34 ≈ 80 ㎡（原材料仓保持 40 ㎡，省出来的都并给模仓），",
        "12-07 北墙挪到东墙壁柱南面：中央供料间 lx 20.36–26.85、ly 13.36–24.66，6.49 × 11.3 ≈ 73 ㎡（壁柱整根归模仓，行车 3 南头坐它的牛腿），",
        "Cut to about 80 m² and moved south on 5 Dec: central feeding room x 20.36–26.85, y 13.36–25.7, 6.49 × 12.34 ≈ 80 m² (the raw-material store stays at 40 m²; the space saved all goes to the mould store). ",
        "North wall moved to the south face of the east-wall pilaster on 7 Dec: central feeding room x 20.36–26.85, y 13.36–24.66, 6.49 × 11.3 ≈ 73 m² (the whole pilaster now belongs to the mould store and carries the south end of crane 3). ")
NOTES.update({
    "12-07 供料间北墙挪到东墙壁柱南面以后：模仓在东墙边 ly 24.76–41.0，16.24 × 4.83 ≈ 78 ㎡，地面划线、不砌墙；两排模具架在北段——贴东墙一排 4 格、靠东侧通道一排 3 格（中间留 2 m 口），每格约 2.0 × 1.0 m；南段约 8 m 空着，暂放模具、模具车。南边是供料间北墙，北边紧挨模具保养维修；行车 3 轨道往南接到 25.02 那根壁柱，整个模仓都吊得到（最南约 1 m 除外）。格数、层数、承重按模具清单定":
        "After the feeding room's north wall moved to the south face of the east-wall pilaster on 7 Dec: mould store along the east wall, y 24.76–41.0, 16.24 × 4.83 ≈ 78 m², floor-marked, no walls; two rows of mould racks in the north part — 4 bays against the east wall and 3 along the east aisle (2 m gap in the middle), each about 2.0 × 1.0 m. "
        "The southern ~8 m is left clear for staging moulds and mould trolleys. The feeding room's north wall is to the south and mould maintenance directly north; crane 3's runway now extends south to the pilaster at y 25.02, so it reaches the whole mould store except the last metre or so. Bay count, levels and load per the mould list",
    "12-16 东侧通道扩到 2 m 以后：模仓在东墙边 ly 24.76–41.0、lx 22.42–26.85，16.24 × 4.43 ≈ 72 ㎡，地面划线、不砌墙；两排模具架在北段——贴东墙一排 4 格、靠东侧通道一排 3 格（中间留 2 m 口，两排之间 1.0 m），每格约 2.0 × 1.0 m；南段约 8 m 空着，暂放模具、模具车。南边是供料间北墙，北边紧挨模具保养维修；行车 3 轨道往南接到 25.02 那根壁柱，整个模仓都吊得到（最南约 1 m 除外）。格数、层数、承重按模具清单定":
        "After the east aisle was widened to 2 m on 16 Dec: mould store along the east wall, y 24.76–41.0, x 22.42–26.85, 16.24 × 4.43 ≈ 72 m², floor-marked, no walls; two rows of mould racks in the north part — 4 bays against the east wall and 3 along the east aisle (2 m gap in the middle, 1.0 m between the rows), each about 2.0 × 1.0 m. "
        "The southern ~8 m is left clear for staging moulds and mould trolleys. The feeding room's north wall is to the south and mould maintenance directly north; crane 3's runway extends south to the pilaster at y 25.02, so it reaches the whole mould store except the last metre or so. Bay count, levels and load per the mould list",
})


# 12-17「这里全部都要开观察窗，离地面80的距离开始装」：供料间西墙整段 4 樘观察窗、原材料仓西墙新开 2 樘，窗台 0.8（layout.ts FIRE26 / RAW26 note）
_derive("砌墙成间（200 厚砌块到楼板底），西墙同时是洁净区的边；南墙是原材料仓北墙",
        "砌墙成间（200 厚砌块到楼板底），西墙同时是洁净区的边，西墙整段 4 樘观察窗（固定式甲级防火窗 2400 × 1400，窗台 0.8 m，12-17）；南墙是原材料仓北墙",
        "Walled in (200 mm blockwork to the slab soffit); the west wall is also the edge of the clean zone. ",
        "Walled in (200 mm blockwork to the slab soffit); the west wall is also the edge of the clean zone and has 4 observation windows along its whole length (fixed class A fire windows 2400 × 1400, sill 0.8 m, 17 Dec). ")
_derive("墙 200 厚砌块到楼板底，西墙同时是洁净区的边。北墙一樘",
        "墙 200 厚砌块到楼板底，西墙同时是洁净区的边，12-17 西墙开 2 樘观察窗（固定式甲级防火窗 2400 × 1400，窗台 0.8 m，同供料间西墙）。北墙一樘",
        "the west wall also being the edge of the clean zone. ",
        "the west wall also being the edge of the clean zone and, since 17 Dec, having 2 observation windows (fixed class A fire windows 2400 × 1400, sill 0.8 m, as in the feeding room's west wall). ")

# 12-17「这里还原回去原来的两间布局」「品质办公室 14平米」：南头办公室拆成品质办公室 / 注塑办公室
NAMES.update({"品质办公室": "QA office", "注塑办公室": "Molding office"})
# 12-17「这个门也不要了」：原材料仓东外墙进料门取消，原料改从东北出口经东侧通道、供料间进仓；品质室并进原材料仓（layout.ts RAW26 note）
_derive("货车停楼东侧，原料从原材料仓东外墙的进料门进仓，再进供料间；",
        "货车停楼东北，原料地牛从东北出口进、沿东侧通道进供料间北门，再穿过供料间进原材料仓（12-17 原材料仓东外墙进料门取消）；",
        "trucks park on the east side of the building, resin goes in through the intake door in the raw-material store's east wall, then into the feeding room; ",
        "trucks park at the north-east corner; resin comes in by pallet jack through the north-east exit, along the east aisle and through the feeding room's north door, then through the feeding room into the raw-material store (the intake door in the store's east wall was dropped on 17 Dec); ")
_derive("贴原料仓、品质室西墙往南", "贴原料仓西墙往南", "south along the store and QC room west walls", "south along the store's west wall")
# 12-17 原材料仓（品质室并进来、进料门取消）现状说明（layout.ts FIRE26 note）
NOTES.update({'12-17 品质室并进来（用户框成「原材料仓库」）：东南角，lx 20.36–26.85、ly 4.1–13.36，6.49 × 9.26 ≈ 60 ㎡，南边是电房；整托树脂 7 托（西墙边 4 托、中间 2 托、东北角 1 托，离墙 ≥ 0.5 m），南段约 20 ㎡ 空着可再放托盘，按丙类中间仓库做（塑料粒子是丙类，GB 50016 第 3.3.6 条：用防火墙和耐火极限 ≥ 1.50 h 的不燃楼板与其他部位分隔）；墙 200 厚砌块到楼板底，西墙同时是洁净区的边，西墙 3 樘观察窗（固定式甲级防火窗 2400 × 1400，窗台 0.8 m，同供料间西墙），南墙是电房北墙（现有墙，按防火墙要求核）。只有北墙一樘 2.4 m 甲级防火门通中央供料间（平时开着、报警自动关）：12-17 东外墙进料门取消，原料从东北出口进、经东侧通道和供料间进仓；面积 ≤ 100 ㎡ 设 1 个出口，请消防设计核。最终以消防设计 / 审图为准；托盘数是估的':
    'Raw-material store, QC room merged in on 17 Dec (the user marked both as one "raw-material warehouse"): SE corner, x 20.36–26.85, y 4.1–13.36, 6.49 × 9.26 ≈ 60 m², with the electrical room to the south; 7 full pallets of resin (4 along the west wall, 2 in the middle, 1 in the NE corner, ≥ 0.5 m off the walls), the southern ~20 m² left free for more pallets. Built as a class C intermediate store (plastic pellets are class C; GB 50016 cl. 3.3.6: separated from other parts by fire walls and a non-combustible floor of ≥ 1.50 h); 200 mm blockwork walls to the slab soffit, the west wall also being the edge of the clean zone, with 3 observation windows (fixed class A fire windows 2400 × 1400, sill 0.8 m, as in the feeding room\'s west wall); the south wall is the electrical room\'s north wall (existing wall, to be checked against fire-wall requirements). The only door is a 2.4 m class A fire door in the north wall to the central feeding room (held open, closes on alarm): the intake door in the east external wall was dropped on 17 Dec, so resin comes in through the north-east exit, the east aisle and the feeding room; one exit for ≤ 100 m², to be confirmed by the fire designer. Final details per the fire design / plan review; pallet count is an estimate'})
# 12-17「柱子左边划线给中央供料」：防火墙挪到东墙壁柱北面、观察窗 0.8–2.6 m 以后两间的现状说明（layout.ts RAW26 / FIRE26 note）
NOTES.update({'12-17 南墙挪到东墙壁柱（ly 10.76–11.28）北面：中央供料间 lx 20.36–26.85、ly 11.38–24.66，6.49 × 13.28 ≈ 86 ㎡（北墙在另一根东墙壁柱南面，壁柱整根归模仓，行车 3 南头坐它的牛腿），砌墙成间（200 厚砌块到楼板底），西墙同时是洁净区的边，西墙整段 5 樘观察窗（固定式甲级防火窗 2250 × 1800，窗台 0.8 m）；南墙是原材料仓北墙，一樘 2.4 m 甲级防火门通原材料仓（常开、火灾自动关）；北墙西头一樘 1.6 m 甲级防火门对东侧通道（往供料间里开），北边是模仓。集中干燥 4 套、除湿机组、真空泵 3 台贴东墙，分配站在前面，层板架在北段；西边并进来的那一条（约 1.7 m 宽）空着走地牛和人。供料间在洁净区外：货车停楼东北，原料地牛从东北出口进、沿东侧通道进供料间北门，再穿过供料间进原材料仓（12-17 原材料仓东外墙进料门取消）；开袋、真空泵排气要局部抽风。管道离地约 3.9 m：从分配站沿原料仓北墙往西，穿过供料间西墙（洁净区的边），贴原料仓西墙往南，到车间南头再往西进管廊（约 2.6 m 高），沿管廊往北，每台机一根支管。托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定':
    "South wall moved to the north face of the east-wall pilaster (y 10.76–11.28) on 17 Dec: central feeding room x 20.36–26.85, y 11.38–24.66, 6.49 × 13.28 ≈ 86 m² (the north wall is on the south face of another east-wall pilaster, which belongs entirely to the mould store and carries the south end of crane 3). Walled in (200 mm blockwork to the slab soffit); the west wall is also the edge of the clean zone and has 5 observation windows along its whole length (fixed class A fire windows 2250 × 1800, sill 0.8 m). The south wall is the raw-material store's north wall, with a 2.4 m class A fire door to the store (held open, closes on alarm); at the west end of the north wall a 1.6 m class A fire door faces the east aisle (opens into the feeding room); the mould store is to the north. 4 central dryers, a dehumidifier unit and 3 vacuum pumps stand against the east wall with the distribution station in front and a shelf rack in the north part; the strip added on the west (about 1.7 m wide) is kept clear for pallet jacks and people. The feeding room is outside the clean zone: trucks park at the north-east corner; resin comes in by pallet jack through the north-east exit, along the east aisle and through the feeding room's north door, then through the feeding room into the raw-material store (the intake door in the store's east wall was dropped on 17 Dec); bag opening and vacuum-pump exhaust need local extraction. Pipes run about 3.9 m up: from the distribution station west along the store's north wall, through the feeding room's west wall (edge of the clean zone), south along the store's west wall, west at the south end into the pipe gallery (about 2.6 m up), then north along it with one branch per machine. Pallet count and dryer and pump numbers are estimates (no consumption data yet); to be set by the moulding department",
    '12-17 品质室并进来（用户框成「原材料仓库」），北墙挪到东墙壁柱北面（「柱子左边划线给中央供料」）：东南角，lx 20.36–26.85、ly 4.1–11.38，6.49 × 7.28 ≈ 47 ㎡，南边是电房；整托树脂 7 托（西墙边 4 托、中间 2 托、东北角 1 托，离墙 ≥ 0.5 m），按丙类中间仓库做（塑料粒子是丙类，GB 50016 第 3.3.6 条：用防火墙和耐火极限 ≥ 1.50 h 的不燃楼板与其他部位分隔）；墙 200 厚砌块到楼板底，西墙同时是洁净区的边，西墙 3 樘观察窗（固定式甲级防火窗 1950 × 1800，窗台 0.8 m，同供料间西墙），南墙是电房北墙（现有墙，按防火墙要求核）。只有北墙一樘 2.4 m 甲级防火门通中央供料间（平时开着、报警自动关）：12-17 东外墙进料门取消，原料从东北出口进、经东侧通道和供料间进仓；面积 ≤ 100 ㎡ 设 1 个出口，请消防设计核。最终以消防设计 / 审图为准；托盘数是估的':
    'Raw-material store, QC room merged in on 17 Dec (the user marked both as one "raw-material warehouse"), north wall moved to the north face of the east-wall pilaster ("give the part left of that column to central feeding"): SE corner, x 20.36–26.85, y 4.1–11.38, 6.49 × 7.28 ≈ 47 m², with the electrical room to the south; 7 full pallets of resin (4 along the west wall, 2 in the middle, 1 in the NE corner, ≥ 0.5 m off the walls). Built as a class C intermediate store (plastic pellets are class C; GB 50016 cl. 3.3.6: separated from other parts by fire walls and a non-combustible floor of ≥ 1.50 h); 200 mm blockwork walls to the slab soffit, the west wall also being the edge of the clean zone, with 3 observation windows (fixed class A fire windows 1950 × 1800, sill 0.8 m, as in the feeding room\'s west wall); the south wall is the electrical room\'s north wall (existing wall, to be checked against fire-wall requirements). The only door is a 2.4 m class A fire door in the north wall to the central feeding room (held open, closes on alarm): the intake door in the east external wall was dropped on 17 Dec, so resin comes in through the north-east exit, the east aisle and the feeding room; one exit for ≤ 100 m², to be confirmed by the fire designer. Final details per the fire design / plan review; pallet count is an estimate'})

# 12-21 重新生成厂区三维页时补：12-18 之后三处门的变更和一处副标题（layout.ts FIRE26 / RAW26 note、wh28 电池仓 note、floors_upper 28栋2F 副标题）
# 供料间两樘门统一成 2 m 双扇、原料改从原材料仓东外墙进料门进仓
_derive_many("12-17 南墙挪到东墙壁柱（ly 10.76–11.28）北面：中央供料间", [
    ("一樘 2.4 m 甲级防火门通原材料仓（常开、火灾自动关）", "一樘 2 m 双扇甲级防火门通原材料仓（常开、火灾自动关）",
     "with a 2.4 m class A fire door to the store (held open, closes on alarm)",
     "with a 2 m double-leaf class A fire door to the store (held open, closes on alarm)"),
    ("北墙西头一樘 1.6 m 甲级防火门对东侧通道（往供料间里开），北边是模仓", "北墙西头一樘 2 m 双扇甲级防火门向东侧通道开，北边是模仓",
     "a 1.6 m class A fire door faces the east aisle (opens into the feeding room)",
     "a 2 m double-leaf class A fire door opens towards the east aisle"),
    ("供料间在洁净区外：货车停楼东北，原料地牛从东北出口进、沿东侧通道进供料间北门，再穿过供料间进原材料仓（12-17 原材料仓东外墙进料门取消）；",
     "供料间在洁净区外：原料从原材料仓东外墙进料门进仓；",
     "trucks park at the north-east corner; resin comes in by pallet jack through the north-east exit, along the east aisle and through the feeding room's north door, "
     "then through the feeding room into the raw-material store (the intake door in the store's east wall was dropped on 17 Dec); ",
     "resin comes in through the intake door in the raw-material store's east external wall; "),
])
# 原材料仓北墙门改 2 m 双扇，东外墙原窗南端改 2 m 外开双扇进料门
_derive_many("12-17 品质室并进来（用户框成「原材料仓库」），北墙挪到东墙壁柱北面", [
    ("只有北墙一樘 2.4 m 甲级防火门通中央供料间（平时开着、报警自动关）：12-17 东外墙进料门取消，原料从东北出口进、经东侧通道和供料间进仓；面积 ≤ 100 ㎡ 设 1 个出口，请消防设计核。最终以消防设计 / 审图为准；托盘数是估的",
     "北墙 2 m 双扇甲级防火门通中央供料间（常开、报警自动关）。东外墙原窗南端改 2 m 外开双扇进料门，不计疏散，结构及消防待复核。托盘数暂估",
     "The only door is a 2.4 m class A fire door in the north wall to the central feeding room (held open, closes on alarm): the intake door in the east external wall was dropped on 17 Dec, "
     "so resin comes in through the north-east exit, the east aisle and the feeding room; one exit for ≤ 100 m², to be confirmed by the fire designer. Final details per the fire design / plan review; pallet count is an estimate",
     "A 2 m double-leaf class A fire door in the north wall leads to the central feeding room (held open, closes on alarm). The south end of the former window in the east external wall "
     "becomes a 2 m outward-opening double-leaf intake door, not counted as an escape exit; structure and fire safety still to be re-checked. Pallet count is provisional"),
])
# 28栋1F 电池仓门改成退入仓内的门凹、1.5 m 双扇甲级防火门向通道外开
_derive_many("东北角（实测这一跨 8.6 m 敞开）", [
    ("西段新砌防火墙，防火门开西段对主通道东头；约 52 ㎡（11-27 原来南边的通道东段并进来）；",
     "西段退入仓内形成门凹，设 1.5 m 双扇甲级防火门，两扇均向电池仓通道外开，常闭，设闭门器和顺序器，两门全开后保留连续 2 m 净通道，安装后含五金复测；",
     "the west part is a new fire wall with the fire door facing the east end of the main aisle; about 52 m² (11-27: the east part of the aisle to the south merged in); ",
     "the west part is set back into the store to form a door recess with a 1.5 m double-leaf class A fire door, both leaves opening outwards into the battery-store aisle, normally closed, "
     "with door closers and a door coordinator; with both leaves fully open a continuous 2 m clear passage remains, to be re-measured after installation with the hardware fitted; "),
])
NAMES.update({"塑料包胶类组装车间（十万级无尘）+ 包装车间、老化房": "Plastic & overmold assembly (ISO 8 cleanroom) + packaging, burn-in room"})
