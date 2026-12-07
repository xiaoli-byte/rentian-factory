# -*- coding: utf-8 -*-
"""智能仓储搭建费用（公开价格参考）→ 搬迁采购/智能仓储搭建费用（公开价格参考）.xlsx
数量按现行方案：从 模型/_wms_layout_data.py（仓储系统布局导出）取，和《询价清单（按供应商分组）》《采购参考价（公开价格）》同一套算法。
2026-11-13 按现行方案更新（「更新那张表」）：5,192 箱位、海柔 A42 / A3-G、AMR 3 台、直连廊；
  新增「成品托盘仓」（叉车机器人、托盘货架）、「RFID 识别（仓储部分）」两类，西南门洞几条；周转箱、托盘用 RFID，不用手持 PDA。
  此前是 2026-10-30 按 1幢消防图重排的规划（2,208 箱位、5 台 AMR、Z 形连廊）。
单价只取实际打开过的页面（参考资料/price_仓储机器人.md、price_厂房改造.md 是 2026-10-19 查的；price_RFID.md、price_成品仓和楼层输送.md 是 2026-11-13 查的）：
  · 主列 = 企业挂牌价（电商、B2B），进「计入」合计；
  · 对照列 = 政府 / 院校采购成交价，只作对照，单独合计；不用政府信息价、控制价、定额；
  · 两样都没有的标「需询价」，不填数字；有单价、数量要等设计的标「待定」，不进合计。这不是报价。
运行：python -X utf8 模型/make_storage_cost.py
"""
import json
import math
import os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

OUT = r"D:\稔田新办公楼\搬迁采购\智能仓储搭建费用（公开价格参考）.xlsx"
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "微软雅黑"
f_n = Font(name=FONT, size=10)
f_b = Font(name=FONT, size=10, bold=True)
f_t = Font(name=FONT, size=14, bold=True)
f_note = Font(name=FONT, size=9, color="666666")
f_link = Font(name=FONT, size=9, color="1F5FBF", underline="single")
fill_h = PatternFill("solid", fgColor="E8EAED")
fill_cat = PatternFill("solid", fgColor="F3F4F6")
fill_sum = PatternFill("solid", fgColor="FDECEE")
fill_ask = PatternFill("solid", fgColor="FFF7E0")
thin = Side(style="thin", color="C9CCD1")
bd = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")
ctr = Alignment(horizontal="center", vertical="top", wrap_text=True)

U = {
    "b2b_acr": "https://b2b.baidu.com/s?q=%E6%96%99%E7%AE%B1%E6%9C%BA%E5%99%A8%E4%BA%BA",
    "b2b_roll": "https://b2b.baidu.com/s?q=%E6%BB%9A%E7%AD%92AGV",
    "rao": "http://www.ccgp.gov.cn/cggg/dfgg/cjgg/202506/t20250625_24844962.htm",
    "hai": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202606/t20260624_26805766.htm",
    "kashi": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202407/t20240703_22539550.htm",
    "sc25": "https://ggzyjy.sc.gov.cn/jyxx/002002/002002003/20250928/8a69d6c0998b5e1a01998f0884c87d09.html",
    "qd": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202504/t20250402_24388944.htm",
    "lz": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202607/t20260720_26968838.htm",
    "lingying": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202605/t20260512_26551771.htm",
    "wtl": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202509/t20250926_25424665.htm",
    "fangzheng": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202507/t20250730_25065841.htm",
    "yn": "http://www.ccgp.gov.cn/cggg/zygg/zbgg/202602/t20260211_26171484.htm",
    "cut": "https://gzhchaichu.b2b168.com/s266866906.html",
    "reinf": "https://hunanlizh.cn.b2b168.com/shop/supply/174178873.html",
}

# ---------------------------------------------------------------- 现行布局数据（数量从这里取）
_g = {"json": json}
exec(open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), _g)
LY = _g["WMS"]
RS = LY["ROBOT_SPEC"]
SLOTS, N_ACR, N_AMR, N_WS = LY["SLOT_COUNT"], LY["ACR_COUNT"], LY["AMR_COUNT"], len(LY["WORKSTATIONS"])
N_RACK = len(LY["RACK_CX"])
N_DBL = sum(1 for x in LY["RACK_SIDES"] if len(x) == 2)
LEVELS = len(LY["LEV"])
N_ACR_CHG, N_AMR_CHG = len(LY["CHARGERS"]), len(LY["AMR_QUEUE"])
CONV = round(LY["INBOUND"]["x1"] - LY["INBOUND"]["x0"], 1)             # 入库输送线长（一层）
LC = LY.get("LINK_CONV")                                                # 11-21 连廊双层辊道输送线（None = AMR 过连廊）
LC_LEN = round(LC["len"], 1) if LC else 0
TOTES = int(math.ceil((SLOTS + 80) / 100.0) * 100)                      # 货架装满 + 产线周转约 80 个，取整到百
_lk = LY["LINK_RECTS"][0]
LINK_W, LINK_L = round(_lk[2] - _lk[0], 2), round(_lk[3] - _lk[1], 1)   # 连廊宽、长
LINK_AREA = int(round(LINK_W * LINK_L))
DOOR_W = round(LY["LINK_X"][1] - LY["LINK_X"][0], 2)                    # 连廊两端门洞宽
GAP_W = round(LY["YARD_GAP"][1] - LY["YARD_GAP"][0], 2)                 # 围墙开口宽
DOOR_H, SW_W = 3.6, 4.2                                                 # 门洞高、28栋西南门洞宽（和询价清单 4 号表一致）
LINK_DOOR_AREA = round(2 * DOOR_W * DOOR_H, 1)
SW_AREA = round(SW_W * DOOR_H, 1)
_lp = LY["AMR_LOOP"]
LOOP = int(round(sum(math.hypot(_lp[(i + 1) % len(_lp)][0] - _lp[i][0], _lp[(i + 1) % len(_lp)][1] - _lp[i][1]) for i in range(len(_lp))) / 5.0) * 5)
ROBOT_AREA = int(round((LY.get("SHELL28", {}).get("w", 27.0) - LY["RACK_CX"][0]) * (LY["SEGY"][-1][1] - LY["SEGY"][0][0]), -1))   # 箱式机器人货架和主通道的大致范围
AREA = {r["name"]: r.get("area", 0) for r in LY["ROOMS28"]}
FG_AREA = int(round(AREA.get("成品仓", 0) + AREA.get("出货装卸区", 0)))
FG = [x for x in LY["SHELVES28"] if x["block"] == "FG"]                  # 成品托盘货架
FG_POS = sum(x["pos"] for x in FG)

S_ACR_LO = ("爱采购列表页：长沙万为 多层料箱机器人，挂牌（访问 2026-10-19）", U["b2b_acr"])
S_OPEN_LO = ("八方资源：广东好搭档 东莞静力切割开门洞，挂牌起价（2023-05-10）", U["cut"])
S_OPEN_HI = ("八方资源：湖南固德 墙体开洞加固施工，挂牌起价（2025-11-12）", U["reinf"])
S_TAG_LO = ("西域：dtbrfid DTB-UCT8830H 88×30×1 mm 超高频卡片标签，电商标价，含税；页面售卖单位写「卷」，按 1 张理解（访问 2026-11-13）", "https://www.ehsy.com/product-UOL337")
S_TAG_HI = ("西域：dtbrfid DTB-ABS10533UA 105×33.5×10.5 mm ABS 超高频抗金属标签，电商标价，含税", "https://www.ehsy.com/product-XNN577")

# (项目, 规格/要求, 数量, 单位, 挂牌·低, 挂牌·高, 状态, 低值出处, 链接, 高值出处, 链接, 成交对照·低, 成交对照·高, 对照出处, 链接, 备注)
CATS = [
    ("一、28栋 箱式机器人仓储", [
        ("箱式仓储机器人（ACR）", "方案按海柔 %s 抱取式，机身高 %.1f m（一层最低梁底 %.1f m）" % (RS["ACR"]["model"], RS["ACR"]["H"], LY["BEAM_CLEAR"]["F1"]), N_ACR, "台", 159800, 200000, "计入",
         S_ACR_LO[0], S_ACR_LO[1],
         "爱采购列表页：海柔 A42T（深圳今力，经销商）、派迅 料箱机器人，挂牌", U["b2b_acr"],
         96250, 258000, "成交：四川职院 巨将多层料箱机器人 ×4（2025-09-28）～喀什大学 海康 CTU ×1（2024-07-03）；工业项目饶河 160,646 元 ×23", U["sc25"],
         "台数是我方仿真的 %d 台，请厂家用出入库数据核定；现行方案这个型号没有成交价" % N_ACR),
        ("机器人货架", "%d 排（两头两排单面、中间 %d 排双面）× %d 层，%s 箱位" % (N_RACK, N_DBL, LEVELS, format(SLOTS, ",")), SLOTS, "箱位", None, None, "需询价", "", "", "", "",
         50, 50, "成交：饶河电商仓 立体货架及货位 ×20,280（13 层、高 7 m，2025-06-25）", U["rao"],
         "挂牌 890–1,860 元/组（爱采购），没写一组多大，折算不了；我们只有 %d 层，每个箱位用钢更多" % LEVELS),
        ("入库输送线", ("贴电房北墙，双层：上层进满箱、下层回空箱，上下各约 %.1f m；西头接连廊输送线（顶升移载），机器人在北侧 2 个取箱口取箱" if LC else "贴电房北墙，双层：上层进满箱、下层回空箱，上下各约 %.1f m；AMR 在西头放满箱、取空箱，机器人在北侧 2 个取箱口取箱") % CONV, CONV * 2, "m", 500, 2000, "计入",
         "爱采购列表页：深圳超劲 定制滚筒输送线，挂牌", U["b2b_roll"],
         "爱采购列表页：上海栀浦 滚筒输送线（智能仓储），挂牌", U["b2b_roll"],
         2500, 3333, "成交：青岛幼专 无动力辊筒 2,500 元/米（2025-04-02）；动力辊筒 3 m 10,000 元折算约 3,333 元/米", U["qd"],
         "数量按上下两层各算一条；挂牌价不含控制柜和对接调试"),
        ("输送线控制柜", "", 1, "套", None, None, "需询价", "", "", "", "",
         25000, 25000, "成交：喀什大学 输送线控制柜（2024-07-03）", U["kashi"], ""),
        ("空箱回流架", ("在入库输送线东头，存 %d 个空周转箱：机器人放上来，经入库线下层、连廊输送线下层送回 26栋 对接台" if LC else "在入库输送线东头，存 %d 个空周转箱：机器人放上来，经输送线下层回到西头给 AMR") % LY["STAND"]["cap"], 1, "套", None, None, "需询价", "", "", "", "",
         None, None, "", "", "没找到同类公开价"),
        ("拣选 / 备料工作站", "%d 台连成一排；每台 2 个箱位、屏幕、安全光幕；箱位上的 RFID 读写器见第三类，不用扫码枪" % N_WS, N_WS, "套", None, None, "需询价", "", "", "", "",
         4500, 43176, "成交：广西建设职院 洼达出库工作站（2026-05-12）～饶河 输送线拣选工作站（2025-06-25）", U["rao"],
         "我们的工作站结构简单（机器人直接放到两个箱位），更接近低值"),
        ("仓储机器人充电桩", "北主通道北边、成品仓东墙和叉车通道之间" if LY["CHARGERS"][0].get("via") is not None else "南头原 AMR 间西段（北墙西段拆掉）" if LY["CHARGERS"][0]["dockLy"] < 3.9 else "货架南头的南侧通道南边", N_ACR_CHG, "个", None, None, "需询价", "", "", "", "",
         8995, 38000, "成交：饶河 地面 AGV 充电站（2025-06-25）～四川职院 多层料箱机器人充电桩（2025-09-28）；海柔原厂 20,000", U["sc25"], ""),
        ("机器人调度系统（厂家 RCS）", "我们的 WMS 下任务，厂家系统调度机器人；必须开放接口", 1, "套", None, None, "需询价", "", "", "", "",
         82000, 158000, "成交：四川职院 海柔调度系统（2026-06-24）～喀什大学 海康 RCS-2000（2024-07-03）", U["hai"], ""),
        ("仓储管理系统（WMS）", "已自建（无人仓储系统，现为仿真模式）", 1, "套", 0, 0, "自建", "", "", "", "",
         None, None, "", "", "不用另买；正式部署的服务器见下面"),
        ("WMS 与厂家调度系统对接", "按 无人仓储系统/docs/对接说明.md", 1, "项", None, None, "需询价", "", "", "", "",
         None, None, "", "", "厂家按接口说明报价"),
        ("服务器、UPS、仓库 WiFi", "WMS 正式部署，机器人、AMR 和 RFID 读写器联网", 1, "项", None, None, "需询价", "", "", "", "",
         None, None, "", "", ""),
        ("机器人作业区安全围栏", "机器人作业区和人工区之间，高约 1.8 m；现行布局还没画围栏，长度等设计", None, "m²", 260, 380, "待定",
         "八方资源：江苏固耐特 机器人防护隔离网，挂牌起价", "https://info.b2b168.com/s168-189566571.html",
         "八方资源：深圳富新源 机器人围栏，挂牌起价", "https://info.b2b168.com/s168-262572431.html",
         None, None, "", "", "起价，没写是否含安装"),
        ("周转箱 600×400×280", "货架装满 %s + 产线周转约 80，取整到百；现有周转箱能用就少买" % format(SLOTS, ","), TOTES, "个", 60, 81.5, "可选",
         "供应商网：无锡万虹 D 型可堆物流箱，挂牌（页面没写单位）", "https://vanhong.gys.cn/supply/2734384395.html",
         "万物集 MyMRO：环球 TSW6428 可堆周转箱，电商标价", "https://www.mymro.cn/u-1F6133.html",
         32, 36, "成交：方正县 600×400×310 ×1,500（2025-07-30）；饶河 580×450×370 ×20,280 为 36 元", U["fangzheng"],
         "机器人对周转箱规格有要求，先请厂家看现有周转箱"),
    ]),
    ("二、28栋 成品托盘仓（2026-11-13 增补）", [
        ("堆高式叉车机器人", "成品托盘货架上下架、在西南门里给厢式货车装卸；方案按海康机器人 %s（额定 1 t、举升 3.0 m）" % RS["AGV"]["model"], 1, "台", None, None, "需询价", "", "", "", "",
         125000, 328000, "成交：云南消防智能仓 佳工 叉车式 AGV 1.0 t ×10（工业项目，2026-02-11）～喀什大学 海康 全自动托盘堆垛车 MR-F4-1000 ×1（2024-07-03）", U["yn"],
         "没查到企业挂牌价（爱采购被安全验证拦截，没有绕过）。低值那条公告没写举升高度；现行方案这个型号没有成交价"),
        ("叉车机器人充电设备", "现行布局还没排充电位", 1, "套", None, None, "需询价", "", "", "", "",
         25000, 55500, "成交：青岛幼专 AGV 叉车充电桩（2025-04-02）～四川职院 REEMAN 全向堆高机器人充电桩（2025-09-28）；饶河 叉车充电桩 33,102", U["qd"], ""),
        ("叉车机器人调度软件", "由我们的 WMS 下发托盘搬运任务", 1, "套", None, None, "需询价", "", "", "", "",
         98000, 120000, "成交：四川职院 翰智 全向堆高机器人调度系统（2025-09-28）～云南消防 堆高式 AGV 调度系统安装调试（2026-02-11）", U["yn"],
         "如果仓储机器人的调度系统能把叉车机器人一起管，可能不用单买，要两家厂家答复"),
        ("横梁式托盘货架", "%d 格 × 3 层，每格 2 托，共 %d 托位（托盘 1.2 × 1.0 m，每托不超过 1 t）" % (len(FG), FG_POS), FG_POS, "托位", None, None, "需询价", "", "", "", "",
         267, 500, "成交：饶河电商仓 横梁式货架（4 层、每货位承重 500 kg，2025-06-25）～云南消防 四向穿梭车货架（公告没写单位，按数量看是托位，2026-02-11）", U["rao"],
         "低值那条承重只有我们的一半；高值那条是穿梭车货架，不是横梁式。必须询价"),
        ("电动堆高车（人工驾驶，备用）", "叉车机器人故障、保养时顶上；举升不低于 3.0 m。先核现有设备里有没有", 1, "台", 18800, 90999, "可选",
         "西域：合力 CDD15J-RE 电动堆高车，1.5 t、举升 3 m，电商标价，含税（访问 2026-11-13）", "https://www.ehsy.com/product-JWM039",
         "西域：诺力 PS15RM 门架前移式全电动堆高车，1.5 t、举升 3 m，电商标价，含税", "https://www.ehsy.com/product-BMB365",
         None, None, "", "", "哪一种能在 2.05 m 巷道里直角堆垛，页面没写，要问厂家（前移式要的通道窄）"),
    ]),
    ("三、RFID 识别（仓储部分；2026-11-13 增补）", [
        ("周转箱 RFID 标签", "超高频，每个周转箱 1 张永久标签，耐磨、耐清洗", TOTES, "张", 1.71, 5.44, "计入",
         S_TAG_LO[0], S_TAG_LO[1], S_TAG_HI[0], S_TAG_HI[1],
         None, None, "", "", "没找到周转箱标签的成交价；嵌入式、带印刷码的要另询价"),
        ("托盘 RFID 标签", "成品托盘每托 1 张；托盘总数没有核", None, "张", 1.71, 5.44, "待定",
         S_TAG_LO[0], S_TAG_LO[1], S_TAG_HI[0], S_TAG_HI[1],
         None, None, "", "", "木托盘、塑料托盘用的标签不一样"),
        ("工作站 RFID 读写器", "%d 台工作站，按每站 1 台算（另配天线）；每个箱位各装 1 台的话是 %d 台" % (N_WS, N_WS * 2), N_WS, "台", 2720.59, 6990, "计入",
         "西域：河南志信 ZK-RFID101 远距离读卡器，902–928 MHz，电商标价，含税（访问 2026-11-13）", "https://www.ehsy.com/product-JPG982",
         "西域：倍加福 IUH-F190-V1-FR2-03 RFID 读 / 写设备，电商标价，含税；页面没写频段，按型号是超高频读写头，要另配控制器", "https://www.ehsy.com/product-BPG805",
         None, None, "", "", "工作站要近距离读、相邻箱位不串读，这两款合不合适要现场测"),
        ("RFID 出入库门", "28栋西北卷帘门、西南门各 1 套，门宽约 %.1f m" % SW_W, 2, "套", 19117.65, 19117.65, "计入",
         "西域：海视创展 HC-206A-RFID 超高频无障碍通道门，含安装服务，电商标价，含税（访问 2026-11-13）", "https://www.ehsy.com/product-JNN490",
         "同左", "https://www.ehsy.com/product-JNN490",
         17500, 17500, "成交：青岛幼专 鑫泰格 档案室专用通道门 ×1（2025-04-02）", U["qd"],
         "两条都是档案室用、人行宽度的通道门，不是 %.1f m 宽的货门；货门没找到公开价，必须询价" % SW_W),
        ("RFID 标签打印机", "给来料周转箱、成品托盘发标签；台数按供应商方案", None, "台", 8500, 24599, "待定",
         "西域：东芝 BV410T-GS06-CN-S 桌面型 RFID 条码打印机，电商标价，含税（访问 2026-11-13）", "https://www.ehsy.com/product-NHW551",
         "西域：斑马 ZT411 RFID（300 dpi）工业级，电商标价，含税", "https://www.ehsy.com/product-HLP668",
         None, None, "", "", "只能打不干胶 RFID 标签，硬标签要用写入设备"),
        ("读写器天线、中间件、安装调试、现场读取测试", "", 1, "项", None, None, "需询价", "", "", "", "",
         None, None, "", "", "没查到公开价"),
    ]),
    ("四、26栋 → 28栋 搬运（AMR + 连廊输送线）" if LC else "四、26栋 → 28栋 搬运", [
        ("搬运 AMR", ("方案按海柔 %s 托举式，车上 2 个箱位（一满一空）；只在 26栋 跑，单向环线一圈约 %d m，在北头对接台放满箱、取空箱" if LC else "方案按海柔 %s 托举式，车上 2 个箱位（一满一空）；过两道自动门和直连廊（进、出两条车道），一圈约 %d m") % (RS["AMR"]["model"], LOOP), N_AMR, "台", 24300, 468000, "计入",
         "爱采购列表页：深圳海洲测控 台面辊筒 AGV 小车对接输送线，挂牌", U["b2b_roll"],
         "爱采购列表页：长沙万为 辊筒式 AGV 智能 AMR（SLAM 导航），挂牌", U["b2b_roll"],
         186000, 186000, "成交：柳州职业技术大学 海康辊道式 AGV CU1-400LC（2026-07-20）", U["lz"],
         "查到的挂牌价、成交价都是辊筒式的，现行方案的托举式没有公开价；挂牌价相差近 20 倍，这一项最需要询价"),
        ("AMR 充电桩", ("26栋东南角 %d 个充电车位（车头朝东）" if LC else "28栋南墙 AMR 间里靠南墙的 %d 个充电车位") % N_AMR_CHG, N_AMR_CHG, "个", None, None, "需询价", "", "", "", "",
         8995, 15000, "成交：饶河 地面 AGV 充电站（2025-06-25）～广西建设职院 灵鹰 AGV 充电桩（2026-05-12）", U["lingying"], ""),
        *([("连廊双层辊道输送线", "26栋北头对接台 → 连廊 → 28栋入库输送线西头，上下两层各约 %.1f m：上层满箱、下层空箱和齐套料箱" % LC_LEN, round(LC_LEN * 2, 1), "m", 500, 2000, "计入",
            "爱采购列表页：深圳超劲 定制滚筒输送线，挂牌", U["b2b_roll"],
            "爱采购列表页：上海栀浦 滚筒输送线（智能仓储），挂牌", U["b2b_roll"],
            2500, 3333, "成交：青岛幼专 无动力辊筒 2,500 元/米（2025-04-02）；动力辊筒 3 m 10,000 元折算约 3,333 元/米", U["qd"],
            "同第一类入库输送线的出处，数量按上下两层各算一条；顶升移载、卷帘下断开段、对接台没有公开价，需询价")] if LC else []),
        ("AMR 调度系统", "AMR 和仓储机器人不是同一家厂家时才要（方案两样都按海柔排）", 1, "套", None, None, "需询价", "", "", "", "",
         None, None, "", "", "同一家的话一套调度系统就够；不同家时参考上面机器人调度系统的成交价"),
    ]),
    ("五、配套改造", [
        ("连廊（钢结构＋采光顶）" if LC else "AGV 连廊（钢结构＋采光顶）", ("直的，约 %d m²：宽约 %.2f m（东侧装双层输送线，西边留地牛 / 人行道）、长约 %.1f m，从 26栋北墙门洞直通 28栋南墙门洞" if LC else
          "直的，约 %d m²：宽约 %.2f m（进、出两条 AMR 车道 + 地牛 / 人行道）、长约 %.1f m，从 26栋北墙门洞直通 28栋南墙门洞") % (LINK_AREA, LINK_W, LINK_L), LINK_AREA, "m²", 399, 800, "计入",
         "八方资源：广州埔成 连廊雨棚、风雨走廊钢架，挂牌起价（2026-09-22）", "https://info.b2b168.com/s168-295111206.html",
         "八方资源：广州毅源 钢结构连廊制作安装，挂牌起价（2024-12-23）", "https://info.b2b168.com/s168-305529784.html",
         None, None, "", "", "起价，没写含不含屋面、安装；两侧做不做玻璃待定"),
        ("外墙开门洞", "26栋北墙、28栋南墙各 1 处，各约 %.2f × %.1f m" % (DOOR_W, DOOR_H), LINK_DOOR_AREA, "m²", 230, 518, "计入",
         S_OPEN_LO[0], S_OPEN_LO[1], S_OPEN_HI[0], S_OPEN_HI[1],
         None, None, "", "", "起价；要房东同意，加固另列"),
        ("开洞加固", "过梁、植筋等", 2, "处", None, None, "需询价", "", "", "", "", None, None, "", "", "结构工程师出做法后才能报价"),
        ("两院之间围墙整道拆除", "约 %.0f m（实测图），厚 %.2f m，两栋之间成一个院子；室外厕所那一段后墙保留或另砌" % (LY["YARD_WALL_REMOVED"]["len"], LY["YARD_WALL_REMOVED"]["t"]), round(LY["YARD_WALL_REMOVED"]["len"]), "m", None, None, "需询价", "", "", "", "", None, None, "", "", ""),
        ("28栋南端附房改造（原 AMR 间）" if LC else "28栋南端附房改 AMR 间", "约 8.8 × 3.6 m：连廊输送线穿过、北墙开传递口接入库输送线；AMR 不再进 28栋，不做车道和充电车位；电房不动" if LC else "约 8.8 × 3.6 m：北墙对着门洞开口接入库输送线，画车道和充电车位；电房不动", 1, "处", None, None, "需询价", "", "", "", "",
         None, None, "", "", "28栋结构要现场核对"),
        ("连廊两端的防火卷帘" if LC else "连廊两端的门（防火门 / AGV 自动门）", ("各约 %.2f × %.1f m；平时收起，火警时输送线先清空卷帘下那一段再落下" if LC else "各约 %.2f × %.1f m；AMR 到达时自动开关，火警时自动关") % (DOOR_W, DOOR_H), 2, "樘", None, None, "需询价", "", "", "", "",
         None, None, "", "", "公开价只有政府信息价，按要求不用；门的做法以消防设计为准"),
        ("28栋西南门洞重新打开（拆除封堵）", "西墙南端原来封住的门洞，约 %.1f × %.1f m，做成品出货门" % (SW_W, DOOR_H), SW_AREA, "m²", 230, 518, "计入",
         S_OPEN_LO[0], S_OPEN_LO[1], S_OPEN_HI[0], S_OPEN_HI[1],
         None, None, "", "", "只算拆除，起价；卷帘门、花池拆除、护栏见下一行"),
        ("西南门卷帘门、门外花池拆除、护栏", "卷帘门约 %.1f × %.1f m；花池拆约 3 m；和主入口门廊之间加护栏约 4.3 m" % (SW_W, DOOR_H), 1, "处", None, None, "需询价", "", "", "", "",
         None, None, "", "", "普通卷帘门没查到公开价"),
        ("西南门装卸平台或调平板", "可选，要不要做待定：门口是平地，厢式货车车厢地板约 1.25 m 高", 1, "处", None, None, "需询价", "", "", "", "",
         None, None, "", "", ""),
        ("地坪找平", "箱式机器人区约 %d m²、叉车机器人走的成品仓和装卸区约 %d m²、连廊约 %d m²，另加 26栋 AMR 环线、对接台和充电位；达到机器人厂家的平整度" % (ROBOT_AREA, FG_AREA, LINK_AREA),
         None, "m²", None, None, "需询价", "", "", "", "",
         None, None, "", "", "地坪公司按厂家平整度要求报价"),
        ("货架区喷淋调整", "", 1, "项", None, None, "需询价", "", "", "", "", None, None, "", "", "以消防设计为准"),
        ("充电桩、输送线、RFID 读写器配电", "", 1, "项", None, None, "需询价", "", "", "", "", None, None, "", "", ""),
    ]),
    ("六、其他", [
        ("运输、安装调试、培训", "上面设备价格是否包含，多数页面没写", 1, "项", None, None, "需询价", "", "", "", "",
         None, None, "", "", "询价时要求厂家写明是否包含"),
    ]),
]

wb = Workbook()
sm = wb.active
sm.title = "汇总"
ws = wb.create_sheet("明细")

# ---------------------------------------------------------------- 明细
ws["A1"] = "智能仓储搭建费用明细（公开价格 × 规划数量）"
ws["A1"].font = f_t
ws["A2"] = ("主列「挂牌价」只用企业挂牌价（电商、B2B），进「计入」合计；「成交价对照」是政府 / 院校采购的成交价，只作对照、单独合计。"
            "不用政府信息价、控制价。小计 = 数量 × 单价。多数页面没写是否含税、含运、含安装。这不是报价。")
ws["A2"].font = f_note
ws.merge_cells("A2:T2")
ws.row_dimensions[2].height = 30
ws["A2"].alignment = wrap
H = ["序号", "项目", "规格 / 要求", "数量", "单位", "挂牌价·低（元）", "挂牌价·高（元）", "小计·低（元）", "小计·高（元）", "状态",
     "分类", "低值出处", "低值链接", "高值出处", "高值链接", "成交价对照·低（元）", "成交价对照·高（元）", "对照小计·低（元）", "对照小计·高（元）",
     "对照出处", "对照链接", "备注"]
Wd = [5, 22, 28, 8, 6, 12, 12, 13, 13, 8, 4, 34, 10, 34, 10, 12, 12, 13, 13, 38, 10, 34]
HR = 4
for c, (h, w) in enumerate(zip(H, Wd), 1):
    x = ws.cell(row=HR, column=c, value=h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
    ws.column_dimensions[CL(c)].width = w
ws.column_dimensions["K"].hidden = True     # 分类序号，供汇总 SUMIFS 用
r = HR + 1
n = 0
first = last = None
CHECK = []                                   # 自检：Python 直接算的小计
for ci, (cat, rows) in enumerate(CATS, 1):
    ws.cell(row=r, column=1, value=cat).font = f_b
    for c in range(1, len(H) + 1):
        ws.cell(row=r, column=c).fill = fill_cat
        ws.cell(row=r, column=c).border = bd
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=10)
    r += 1
    for (item, spec, q, unit, plo, phi, st, slo, ulo, shi, uhi, clo, chi, csrc, curl, note) in rows:
        n += 1
        first = first or r
        last = r
        vals = [n, item, spec, q, unit, plo, phi, None, None, st, ci, slo, None, shi, None, clo, chi, None, None, csrc, None, note]
        for c, v in enumerate(vals, 1):
            x = ws.cell(row=r, column=c, value=v)
            x.font = f_n; x.border = bd
            x.alignment = ctr if c in (1, 4, 5, 10) else wrap
        for col, a, b in (("H", "D", "F"), ("I", "D", "G"), ("R", "D", "P"), ("S", "D", "Q")):
            ws["%s%d" % (col, r)] = '=IF(AND(ISNUMBER(%s%d),ISNUMBER(%s%d)),%s%d*%s%d,"")' % (a, r, b, r, a, r, b, r)
        for col in ("F", "G", "H", "I", "P", "Q", "R", "S"):
            ws["%s%d" % (col, r)].number_format = "#,##0.##"
        ws["D%d" % r].number_format = "#,##0.#"
        for col, u in (("M", ulo), ("O", uhi), ("U", curl)):
            if u:
                x = ws["%s%d" % (col, r)]
                x.value = "打开链接"; x.hyperlink = u; x.font = f_link
        if st == "需询价":
            for c in range(1, len(H) + 1):
                ws.cell(row=r, column=c).fill = fill_ask
        mul = lambda p: q * p if isinstance(q, (int, float)) and isinstance(p, (int, float)) else 0
        CHECK.append((ci, st, mul(plo), mul(phi), mul(clo), mul(chi)))
        r += 1
ws.freeze_panes = "C5"
RNG = lambda col: "明细!$%s$%d:$%s$%d" % (col, first, col, last)

# ---------------------------------------------------------------- 汇总
sm["A1"] = "稔田厂区 · 智能仓储搭建费用（公开价格参考）"
sm["A1"].font = f_t
sm["A2"] = ("编制 2026-10-29；2026-11-13 按现行方案更新，数量取自仓储系统的布局数据。这不是报价。挂牌价是企业在电商、B2B 平台的标价（不是成交价），"
            "成交价对照来自政府 / 院校采购公告（多为单台实训采购，通常偏高）。需询价的项目没有数字，不在任何合计里。")
sm["A2"].font = f_note
sm.merge_cells("A2:G2")
sm.row_dimensions[2].height = 44
sm["A2"].alignment = wrap
hdr = ["分类", "挂牌价·低（万元）", "挂牌价·高（万元）", "成交价对照·低（万元）", "成交价对照·高（万元）", "需询价 / 待定的项目", "说明"]
for c, (h, w) in enumerate(zip(hdr, [26, 13, 13, 14, 14, 44, 30]), 1):
    x = sm.cell(row=4, column=c, value=h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
    sm.column_dimensions[CL(c)].width = w
rr = 5
for ci, (cat, rows) in enumerate(CATS, 1):
    sm.cell(row=rr, column=1, value=cat)
    sm.cell(row=rr, column=2, value='=SUMIFS(%s,%s,%d,%s,"计入")/10000' % (RNG("H"), RNG("K"), ci, RNG("J")))
    sm.cell(row=rr, column=3, value='=SUMIFS(%s,%s,%d,%s,"计入")/10000' % (RNG("I"), RNG("K"), ci, RNG("J")))
    sm.cell(row=rr, column=4, value='=SUMIFS(%s,%s,%d,%s,"需询价")/10000' % (RNG("R"), RNG("K"), ci, RNG("J")))
    sm.cell(row=rr, column=5, value='=SUMIFS(%s,%s,%d,%s,"需询价")/10000' % (RNG("S"), RNG("K"), ci, RNG("J")))
    sm.cell(row=rr, column=6, value="、".join(it[0] for it in rows if it[6] in ("需询价", "待定")) or "—")
    sm.cell(row=rr, column=7, value="成交价对照只算需询价、但有成交价可查的项目")
    rr += 1
tot = rr
sm.cell(row=tot, column=1, value="合计")
for c, col in ((2, "B"), (3, "C"), (4, "D"), (5, "E")):
    sm.cell(row=tot, column=c, value="=SUM(%s5:%s%d)" % (col, col, tot - 1))
sm.cell(row=tot, column=6, value="需询价、待定的项目不在合计里")
sm.cell(row=tot, column=7, value="挂牌价合计 + 成交价对照合计 = 有公开价可查部分的大致范围")
for row in range(5, tot + 1):
    for c in range(1, 8):
        x = sm.cell(row=row, column=c)
        x.border = bd
        x.font = f_b if row == tot else f_n
        if row == tot:
            x.fill = fill_sum
        x.alignment = wrap if c in (1, 6, 7) else Alignment(vertical="top")
    for c in (2, 3, 4, 5):
        sm.cell(row=row, column=c).number_format = "#,##0.0"
o = tot + 2
sm.cell(row=o, column=1, value="另列（不在合计里）").font = f_b
extra = [
    ("可选：周转箱、备用电动堆高车（挂牌价）", '=SUMIFS(%s,%s,"可选")/10000' % (RNG("H"), RNG("J")), '=SUMIFS(%s,%s,"可选")/10000' % (RNG("I"), RNG("J")),
     "现有周转箱机器人能用就少买；现有设备里有合用的堆高车就不买"),
    ("可选：周转箱（成交价对照）", '=SUMIFS(%s,%s,"可选")/10000' % (RNG("R"), RNG("J")), '=SUMIFS(%s,%s,"可选")/10000' % (RNG("S"), RNG("J")), ""),
    ("对照：饶河电商仓整套折算 367–442 元/箱位 × %s" % format(SLOTS, ","), "=367*%d/10000" % SLOTS, "=442*%d/10000" % SLOTS,
     "工业项目成交价（2025-06-25）折算，含机器人、地面 AGV、充电、货架、工作站，不含软件；规模比我们大，每箱位价会偏低"),
]
for i, (name, a, b, note) in enumerate(extra):
    row = o + 1 + i
    sm.cell(row=row, column=1, value=name)
    sm.cell(row=row, column=2, value=a)
    sm.cell(row=row, column=3, value=b)
    sm.cell(row=row, column=7, value=note)
    for c in range(1, 8):
        x = sm.cell(row=row, column=c); x.border = bd; x.font = f_n
        x.alignment = wrap if c in (1, 7) else Alignment(vertical="top")
    for c in (2, 3):
        sm.cell(row=row, column=c).number_format = "#,##0.0"
notes = [
    "怎么看：",
    "1. 不在这张表里：26栋每台注塑机的视觉检测、自动装箱和装箱位的 RFID 读写器，垂直输送机和天车，28栋的隔墙、空调、洗手间。这些都在《采购参考价（公开价格）.xlsx》里。",
    "2. 最大的几笔是箱式仓储机器人、搬运 AMR、叉车机器人。AMR 挂牌价从 2.43 万到 46.8 万元一台，而且查到的都是辊筒式的，现行方案的托举式只有询价才能定。",
    "3. 需询价的项目里，开洞加固、门、地坪、喷淋、配电都要先有设计做法；机器人厂家报价时要求写明是否含运输、安装调试、培训和质保。",
    "4. 每条单价的原文和更多来源见 参考资料/price_仓储机器人.md、price_厂房改造.md（2026-10-19 打开核对）、price_RFID.md、price_成品仓和楼层输送.md（2026-11-13 打开核对）。",
    "5. 和《采购参考价（公开价格）》的区别：那张表的低值、高值先取成交价和政府信息价，没有才用挂牌价；这张表主列只用企业挂牌价和电商标价，成交价另列对照。两张表的数量取自同一份布局数据，合计不一样是取价口径和范围不同。",
    "6. 第三类 RFID 只有电商（西域）标价；出入库门的两条都是档案室用的人行通道门，不是 4.2 m 货门。没有一条是仓库项目的成交价，只能看量级。",
]
for i, t in enumerate(notes):
    row = o + 6 + i
    x = sm.cell(row=row, column=1, value=t)
    x.font = f_b if i == 0 else f_n
    sm.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
    x.alignment = wrap
    sm.row_dimensions[row].height = (15 * max(2, -(-len(t) // 70)) if i else 18)      # 一行约 70 个汉字

wb.calculation.fullCalcOnLoad = True
wb.active = 0
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)

# 自检：Python 直接算一遍，和公式口径一致
k = lambda v: round(v / 10000, 2)
for ci, (cat, _) in enumerate(CATS, 1):
    a = [c for c in CHECK if c[0] == ci]
    print(cat, "挂牌", k(sum(c[2] for c in a if c[1] == "计入")), "–", k(sum(c[3] for c in a if c[1] == "计入")),
          "| 对照", k(sum(c[4] for c in a if c[1] == "需询价")), "–", k(sum(c[5] for c in a if c[1] == "需询价")))
print("合计 挂牌", k(sum(c[2] for c in CHECK if c[1] == "计入")), "–", k(sum(c[3] for c in CHECK if c[1] == "计入")),
      "| 对照", k(sum(c[4] for c in CHECK if c[1] == "需询价")), "–", k(sum(c[5] for c in CHECK if c[1] == "需询价")),
      "| 可选 挂牌", k(sum(c[2] for c in CHECK if c[1] == "可选")), "–", k(sum(c[3] for c in CHECK if c[1] == "可选")),
      "成交", k(sum(c[4] for c in CHECK if c[1] == "可选")), "–", k(sum(c[5] for c in CHECK if c[1] == "可选")))
print(OUT, "rows", n, first, last)
