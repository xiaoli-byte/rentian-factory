# -*- coding: utf-8 -*-
"""生产布局 v2 · 平面标注（26栋注塑 / 28栋仓库）：沿用 make_layout_plans.py 的画法，换成 v2 的图、标注数据、流线和图签。
读 效果图/生产布局v2/平面_<名>_raw.png + 模型/布局参数v2.json → 平面_26栋注塑车间.png、平面_28栋仓库.png、平面_物料流线总图.png，
同时出英文版 *_en.png（11-03：中英双语；标签英文见 i18n_layout_en.py，共用术语 i18n_en.py）。
在 factory_layout_v2.py（RT_ACT 含 layout2）之后运行：python -X utf8 模型/make_layout_plans_v2.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_layout_plans as M  # noqa: E402
import i18n_layout_en as I  # noqa: E402

M.DIR = os.path.join(M.ROOT, "效果图", "生产布局v2")
M.LAY = json.load(open(os.path.join(M.ROOT, "模型", "布局参数v2.json"), encoding="utf-8"))
FGP = int((M.LAY.get("wh28") or {}).get("pos", {}).get("FG", 0)) if M.LAY.get("unmanned") else 0   # 11-12 无人版西南角的成品托盘货架托位数（0 = 西区还是机器人货架）
UN = bool(M.LAY.get("unmanned"))        # 28栋1F 无人 / 少人版（Blender 布局脚本写进 布局参数v2.json）
KIT = bool(M.LAY["equipment"].get("齐套料箱架（两层流利架）"))   # 11-17 齐套区（原备料 / 发料区）和去 26栋 的两条送料路线
N26 = int(M.LAY["equipment"].get("视觉检测站", 0))   # 26栋注塑机台数（每台一套视觉检测；11-16 起 29 台三排）
CONV = bool(M.LAY["equipment"].get("连廊双层辊道输送线（上层满箱、下层空箱）"))   # 11-21 连廊改双层辊道输送线（AMR 只在 26栋 里跑）
try:                                                                          # 11-21 东排、中排各几台，AMR 几台（按布局数据，不写死）
    _ns26 = {"json": json}                                                    # _wms_layout_data.py 里用 json 但自己不 import，要这样载入
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_wms_layout_data.py"), encoding="utf-8").read(), _ns26)
    _W26 = _ns26["WMS"]
    NE26 = sum(1 for c in _W26["cells"] if c["id"].startswith("A"))
    NM26 = sum(1 for c in _W26["cells"] if c["id"].startswith("B"))
    NAMR = int(_W26.get("AMR_COUNT", 0))
except Exception:
    NE26, NM26, NAMR = 0, 0, 0
M.FLOW = {
    "raw": ("来料：西北卷帘门 → 收货 → 检验", (214, 150, 20), False),
    "product": ("满箱：26栋注塑 → AMR → 对接台 → 连廊输送线（上层）→ 28栋入库" if CONV else "满箱：26栋注塑 → AGV 连廊 → 28栋入库", M.RED, False),
    "pick": ("备料：2 号站 → 备料区 → 垂直输送机、货梯" if KIT else "备料：工作站 → 发料口 → 垂直输送机、货梯", (138, 92, 199), False),
    "kit26": "去 26栋（整托）：西北卷帘门 → 室外 → 26栋货梯" if KIT else (("去 26栋：整托区 → 成品仓巷道 → 西南门 → 走室外" if FGP else "去 26栋：西墙通道 → 西南门 → 走室外") if UN else "去 26栋：物流通道、成品仓东巷道、南侧通道 → 南墙门", (138, 92, 199), True),
    "ship": (("成品出货：成品仓 → 叉车机器人 → 西南门" if FGP else "成品出货：码托位 → K1200 → 出货待发区 → 西南门") if UN else "成品出货：成品仓 → 西南门", (40, 150, 85), False),
    "evac": ("疏散（示意）：东北角 → 西北卷帘门（东北角没有出口）", (85, 85, 85), True),
    "empty": ("空箱回流：入库线下层 → 连廊输送线下层 → 26栋 对接台 → AMR 送回注塑机" if CONV else "空箱回流（AMR 带回注塑机，含 26栋楼上下来的）" if KIT else "空箱回流（AMR 带回注塑机）", (47, 111, 208), True),
    "ship26": ("26栋成品：货梯下 1F → 连廊西侧地牛道 → 28栋 原 AMR 间 → 地牛道 → 成品仓" if CONV else "26栋成品：货梯下 1F → 室内连廊 → 28栋 AMR 间 → 成品仓", (40, 150, 85), True),   # 11-19 改走连廊
    "kit26b": ("去 26栋（料箱）：输送线下层 → 对接台 → AMR → 垂直输送机" if CONV else "去 26栋（料箱）：回程输送线 → AMR → 对接口", (196, 64, 150), True),
    "empty28": ("楼上空箱：输送机下 1F → 空箱缓存 → 2 号站", (24, 158, 160), True),        # 11-17 建议
    "resin": ("注塑原料：货车 → 西侧装卸口 → 原料区", (150, 95, 40), False),      # 11-17 建议，待注塑部确认
    "fork28": ("楼上成品整托：货梯 → 叉车通道 → 成品仓 AGV 门", (14, 122, 108), False),    # 11-18 叉车机器人
    "fork28b": ("大件包材：叉车通道 → 北主通道西段 → 大件包材区", (14, 122, 108), True),   # 11-18 包材北段改托盘货架
}
RAW = bool(M.LAY["equipment"].get("中央供料分配站（建议）"))                  # 11-17 26栋 原料 / 中央供料区（建议）画进图了
EMP28 = bool(M.LAY["equipment"].get("楼上空箱缓存架（备料区）") or M.LAY["equipment"].get("楼上空箱缓存架（齐套区）"))   # 11-17 楼上空箱缓存架（11-18 齐套区改回备料区）
FORK = bool(M.LAY["equipment"].get("成品仓快速门（南墙 2、东墙 AGV 门 1）"))   # 11-18 成品仓隔墙 + 东墙 AGV 门、叉车通道
NWS = int(M.LAY["equipment"].get("拣选 / 备料工作站", 3))   # 11-19i 工作站台数按布局数据（撤 2 号站后 2 台）
PKN = int((M.LAY.get("wh28") or {}).get("units", {}).get("PK", 0)) > 2          # 11-18 大件包材区（北）托盘货架
try:                                                                          # 11-19k 大件包材挪到叉车通道两边后不再单独画「大件包材」叉车流线
    _W = _W26 if NE26 else None                                               # 11-23 原来 import 这个文件会报错（缺 json），这里一直没生效；用上面载入的
    if _W is None:
        raise ValueError
    if (_W.get("FORK28") or {}).get("spineN") and not any(s["block"] == "PK" and s["rect"][0] > 15 for s in _W.get("SHELVES28", [])):   # 11-19l 东排还在时照画
        PKN = False
except Exception:
    pass
M.FLOW["kit26"] = (M.FLOW["kit26"], (138, 92, 199), True) if KIT else M.FLOW["kit26"]
M.ZONES = [
    ("AMR 通道 / 人行通道", (247, 237, 178)), ("参观通道", (199, 230, 194)), ("模具区", (209, 199, 230)),
    ("品质 / 检验", (194, 219, 245)), ("收货区", (242, 219, 158)), ("出货待发区" if UN and not FGP else "成品仓", (194, 230, 194)),
    ("拣选区 / 备料区" if KIT else "拣选区 / 备料发料区", (178, 224, 224)), ("整托 / 大件包材区" if UN else "包材 / 层板区", (219, 209, 235)), ("办公 / 辅助 / 现有楼梯", (212, 212, 212)),
]
M.SHEETS = {
    "26栋": dict(out="平面_26栋注塑车间", title="26栋 1F 科孚注塑车间（按装修公司实测图排布）",
                sub=("%d 台注塑机两排（东 %d、中 %d）· 出货口都朝参观通道，AMR %d 台只在本层跑：北头对接台接连廊输送线，充电位在东南角 · 东墙边：模仓、保养维修、中央供料 · 物流通道贴西墙" % (N26, NE26, NM26, NAMR)) if CONV else
                    "%d 台注塑机两排（东 8、中 8）· 出货口都朝参观通道，AMR 只在这条线停靠 · 东墙边：模仓、保养维修、中央供料 · 物流通道贴西墙" % N26,
                box=(0.0, -30.0, 27.0, 20.0), flows=("product", "empty") + (("kit26", "kit26b", "ship26") if KIT else ()) + (("resin",) if RAW else ())),
    "28栋": dict(out="平面_28栋仓库", title="28栋 1F 仓库（无人 / 少人版 · 11-18 按实测外壳重排）" if UN else "28栋 1F 仓库（11-10 按需求表重排 · 北进南出）",
                sub=((("成品仓（隔墙）托盘货架 %d 托位 · 包材、小件料按箱进机器人货架 6 排 %%s 箱位（离墙 0.5 m、离柱 0.3 m） · 工作站 " + str(NWS) + " 台在备料区南边、朝北 · 叉车机器人经叉车通道接货梯 · 东北角无出口" if FORK else
                       "西南角成品托盘货架 %d 托位 · 包材和小件成品按箱进机器人货架 6 排 %%s 箱位（离墙 0.5 m、离柱 0.3 m） · 工作站 3 台 · 整托由海康 F4U-1000 叉车机器人搬 · 东北角无出口") % FGP if FGP else
                      "成品、包材按箱进机器人货架 9 排 %s 箱位 · 工作站 3 台 · 整托由 K1200 搬 · 人只在收货检验、工作站、出货 · 东北角无出口") if UN else
                     "包材仓 200㎡ · 检验区 50㎡ · 成品仓 200㎡ · 机器人货架 7 排（两头单面）× 41 列 %s 箱位 · 南主通道只留东半段 · 北进南出、东北角无出口") % format(M.LAY["rack_positions"], ","),
                box=(0.0, 30.0, 26.69, 79.07), flows=("raw", "product", "pick", "kit26", "ship", "empty") + (("kit26b", "ship26") if KIT else ()) + (("empty28",) if EMP28 else ()) + (("fork28",) if FORK else ()) + (("fork28b",) if PKN else ()) + ("evac",)),   # 疏散的图例文字长，放最后
    "site": dict(out="平面_物料流线总图", title="物料流线总图（26栋注塑 / 28栋仓库）",
                 sub=("26栋注塑、检测、装箱 → AMR 送到北头对接台 → 连廊双层输送线（上层满箱、下层空箱）→ 28栋入库上架 → 工作站备料经垂直输送机上楼（两栋各一台）；来料走 28栋西北卷帘门（只进），成品从西南门出货（只出）" if CONV else
                      "26栋注塑、检测、装箱 → AMR 经直连廊（进出两条车道）→ 28栋入库上架 → 工作站备料经垂直输送机上楼（两栋各一台，11-05 恢复）；来料走 28栋西北卷帘门（只进），成品从西南门出货（只出）"),
                 box=None, flows=("raw", "product", "pick", "kit26", "ship", "empty") + (("kit26b", "ship26") if KIT else ()) + (("resin",) if RAW else ())),
}
M.SITE_LABELS = [(13.5, -34.0, "26栋 · 1F 科孚注塑车间（模型 1栋）"), (11.5, 84.0, "28栋 · 1F 仓库 / 智能仓储（模型 2栋）"),
                 (-31.0, 4.0, "宿舍"), (-22.0, -17.8, "货仓部"), (-44.0, -30.0, "26栋 大门（G107，货车 / 小车）"), (-38.0, 60.0, "28栋 大门（人员，人脸识别）"),
                 (14.5, 25.0, "连廊（新建，双层输送线）" if CONV else "AGV 连廊（新建）")]
M.NOTE = "2026-11-23 · 两栋 1F 结构按装修公司实测图（匠芯 2026-11-13），26栋 = 模型 1栋、28栋 = 模型 2栋 · 功能间按 10-29 需求调查 · 设备外形示意 · 货离墙 0.5 m、离柱 0.3 m"

# 英文版（与上面逐条对应；改中文时一起改）
M.EN = dict(
    brand="Kaiyan Group · Rentian site   ",
    legend="Legend",
    flow={
        "raw": "Incoming: NW roller door → receiving → inspection",
        "product": "Full totes: Bldg 26 molding → AMR → docking point → link conveyor (upper level) → Bldg 28 inbound" if CONV else "Full totes: Bldg 26 molding → AGV bridge → Bldg 28 inbound",
        "pick": "Kitting: station 2 → kitting area → conveyor / freight lift" if KIT else "Kits: workstations → issue point → conveyor / lift",
        "kit26": "To Bldg 26 (pallets): NW roller door → outdoors → Bldg 26 freight lift" if KIT else ("To Bldg 26: pallet area → FG aisle → SW door → outdoors" if FGP else "To Bldg 26: west-wall aisle → SW door → outdoors") if UN else "To Bldg 26: logistics aisle, FG east aisle, south aisle → south door",
        "ship": ("Shipping: FG room → forklift robot → SW door" if FGP else "Shipping: palletizing spot → K1200 → staging → SW door") if UN else "Shipping: FG store → SW door",
        "evac": "Escape (indicative): NE corner → NW roller door (no NE exit)",
        "empty": "Empty-tote return: inbound conveyor lower level → link conveyor lower level → Bldg 26 docking point → AMRs back to the molding machines" if CONV else "Empty-tote return (AMRs bring them back to the molding machines, incl. those from Bldg 26 upstairs)" if KIT else "Empty-tote return (AMRs bring them back to the molding machines)",
        "ship26": "Bldg 26 finished goods: freight lift → pallet-truck lane on the west side of the link → former Bldg 28 AMR room → pallet-truck lane → FG room" if CONV else "Bldg 26 finished goods: freight lift → indoor link → Bldg 28 AMR room → FG room",
        "kit26b": "To Bldg 26 (kit totes): conveyor lower level → docking point → AMR → vertical conveyor" if CONV else "To Bldg 26 (kit totes): storage robot → return conveyor → AMR → dock",
        "empty28": "Upstairs empties: conveyor down to 1F → empty-tote buffer → station 2",
        "resin": "Molding resin (proposal): truck → west loading door → raw material area",
        "fork28": "Upstairs FG pallets: freight lift → forklift aisle → FG room AGV door",
        "fork28b": "Bulky packaging: forklift aisle → west end of the north main aisle → bulky packaging area",
    },
    zones=["AMR aisle / walkway", "Visitor aisle", "Mold area", "Quality / inspection", "Receiving", "Shipping staging" if UN else "Finished goods store",
           "Pick area / kitting & issue", "Pallets / bulky packaging" if UN else "Packaging / shelving", "Office / support / existing stairs"],
    sheets={
        "26栋": ("Bldg 26 1F · Kefu injection molding hall (laid out on the contractor's as-built drawing)",
                ("%d molding machines in two rows (%d east, %d middle) · all outputs face the visitor aisle; %d AMRs run only on this floor: docking point to the link conveyor at the north end, charging bays in the SE corner · "
                 "along the east wall: mold store, mold maintenance, central feeding · logistics aisle along the west wall" % (N26, NE26, NM26, NAMR)) if CONV else
                # 11-10：原来这段英文还是 10-30 的（20 台、南端电房 / 品检室 / 盐雾室不动），和中文副标题对不上；改中文副标题时这里要一起改
                "%d molding machines in two rows (8 east, 8 middle; walkways between machines about 1.5–3.9 m) · along the east wall from north to south: open mold store (mold racks), mold maintenance, raw material & central feeding area 80 m², with a 2 m east aisle; logistics aisle along the west wall; an office at each end (north end east bay, and between the stair and the electrical room at the south end) · both rows discharge into the visitor aisle, so AMRs stop only on that one line and return one-way up the logistics aisle · "
                "SW stair and electrical room kept at the south end · machines ≥ 0.3 m off the columns · "
                "AMRs go to Bldg 28 over the north-wall bridge" % N26),
        "28栋": ("Bldg 28 1F · warehouse (lights-out / low-staff version · re-laid 11-18 to the as-built shell)",
                # 11-16：原来这段还是 11-10 的（9 排、三块货架），和中文副标题对不上；改中文副标题时这里要一起改
                (("Walled finished-goods room with pallet racking (" + str(FGP) + " positions) · "
                 "packaging and small parts stored by the case in the robot racking: 6 rows, ACR %s slots (as-built shell, goods 0.5 m off walls and 0.3 m off columns) · " +
                 str(NWS) + " workstations in an east-west row on the south side of the kitting area, facing north · the forklift robot reaches the freight lift through the forklift aisle · " if FORK else
                 "Palletized finished goods in pallet racking in the SW corner (" + str(FGP) + " positions) · "
                 "packaging and small finished goods stored by the case in the robot racking: 6 rows, ACR %s slots (as-built shell, goods 0.5 m off walls and 0.3 m off columns) · "
                 "3 workstations in a north-south row east of incoming inspection (No. 1 picks packaging) · full pallets moved by a Hikrobot F4U-1000 forklift robot · ") +
                "NW roller door in only, SW door out only (RFID) · no exit at the NE corner · battery store in the NE corner") % format(M.LAY["rack_positions"], ",")) if UN else
               ("Bldg 28 1F · warehouse (11-10 re-plan to the requirement sheet · in at the north, out at the south)",
                "Packaging store 200 m², incoming inspection 50 m² and finished goods 200 m² per the requirement sheet · robot racking 7 rows (single-sided at both ends) × 41 bays, "
                "ACR %s slots in zones A/B/C · south main aisle kept only for the three east rack aisles, with the inbound conveyor and empty-tote stand at the east end · workstations side by side at the north end of the racking double as the warehouse office · NW roller door in only, SW door out only (RFID) · no exit at the NE corner · battery store in the NE corner" % format(M.LAY["rack_positions"], ",")),
        "site": ("Material flow site plan (Bldg 26 molding / Bldg 28 warehouse)",
                 ("Bldg 26 molding, inspection, boxing → AMRs to the docking point at the north end → two-level link conveyor (full totes above, empties below) → Bldg 28 inbound and put-away → kits from the "
                  "workstations go upstairs by vertical conveyor (one per building); incoming material via the Bldg 28 NW roller door (in only), finished goods ship from the SW door (out only)") if CONV else
                 "Bldg 26 molding, inspection, boxing → AMRs over the straight single-lane bridge → Bldg 28 inbound and put-away → kits from the "
                 "workstations go upstairs by vertical conveyor (one per building, restored 11-05); incoming material via the Bldg 28 NW roller door (in only), finished goods ship from the SW door (out only)"),
    },
    note="2026-11-23 · 1F structure of both buildings per the fit-out contractor's as-built drawing (2026-11-13); Bldg 26 = model Bldg 1, Bldg 28 = model Bldg 2 · "
         "rooms per the 10-29 survey · equipment outlines indicative · goods 0.5 m off walls, 0.3 m off columns",
    site_labels=["Bldg 26 · 1F Kefu injection molding hall\n(model Bldg 1)", "Bldg 28 · 1F warehouse / automated storage\n(model Bldg 2)",
                 "Dormitory", "Warehouse dept.", "Bldg 26 gate (G107, trucks / cars)", "Bldg 28 gate (people, face recognition)",
                 "Link (new, two-level conveyor)" if CONV else "AGV bridge (new)"],
    label=I.plan_label,
)
assert len(M.EN["zones"]) == len(M.ZONES) and len(M.EN["site_labels"]) == len(M.SITE_LABELS) and set(M.EN["flow"]) == set(M.FLOW)

if __name__ == "__main__":
    M.main("zh")
    M.main("en")
    M.main("bi")                                            # 中英并列，打印 PDF 用
    miss = [l["text"] for l in M.LAY["labels"] if I.has_cjk(I.plan_label(l["text"]))]
    if miss:
        print("警告：这些平面标签没有英文，英文图上会显示中文：", "、".join(dict.fromkeys(miss)))
