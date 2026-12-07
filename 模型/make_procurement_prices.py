# -*- coding: utf-8 -*-
"""采购参考价（公开价格）→ 稔田新办公楼/搬迁采购/采购参考价（公开价格）.xlsx
数量按现行方案：仓储、搬运的数量从 模型/_wms_layout_data.py（仓储系统布局导出）和 网页/campus-src/overhead_routes.json（天车路线）取，
和《询价清单（按供应商分组）》同一套算法；单价全部来自已打开核对过的公开页面（明细见 参考资料/price_*.md）。
取价顺序：中标/成交、政府信息价/控制价优先，没有才用平台挂牌价。不自行估价：查不到的标「需询价」，不进合计。
合计只统计「计入」行；「可选」「待定」单独列出；低值 = 数量低 × 单价低，高值 = 数量高 × 单价高。
2026-11-13 增补第六类「RFID 识别」（不用 PDA，用 RFID；「查价补进去」）：数量按现行方案，从 模型/_wms_layout_data.py 取；
  出处见 参考资料/price_RFID.md。第一类里的条码打印机、读码器改为「不采用」，价格留着只作记录。
2026-11-13 第一到第五类也按现行方案更新（「更新其余五类」）：13 台注塑机、AMR 3 台、直连廊、5,192 箱位等；
  新增第七类「成品托盘仓」（叉车机器人、托盘货架）、第八类「楼层间输送」（垂直输送机、天车），出处见 参考资料/price_成品仓和楼层输送.md。
  单价没有重查的仍是 2026-10-19 查的。
运行：python 模型/make_procurement_prices.py
"""
import json
import math
import os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

OUT = r"D:\稔田新办公楼\搬迁采购\采购参考价（公开价格）.xlsx"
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

U = {  # 常用出处
    "rao": "http://www.ccgp.gov.cn/cggg/dfgg/cjgg/202506/t20250625_24844962.htm",
    "hai": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202606/t20260624_26805766.htm",
    "kashi": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202407/t20240703_22539550.htm",
    "sc25": "https://ggzyjy.sc.gov.cn/jyxx/002002/002002003/20250928/8a69d6c0998b5e1a01998f0884c87d09.html",
    "qd": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202504/t20250402_24388944.htm",
    "lz": "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202607/t20260720_26968838.htm",
    "hust": "http://cgzx.hust.edu.cn/jgfscg/31417.chtml",
    "dg_door": "https://zjj.dg.gov.cn/attachment/0/384/384997/4486599.pdf",
    "gz_door": "https://zfcj.gz.gov.cn/attachment/7/7964/7964384/10662781.pdf",
    "gz_wall": "https://zfcj.gz.gov.cn/attachment/7/7768/7768796/10141279.pdf",
    "jy": "https://www.jiangyin.gov.cn/uploadfiles/202606/01/2026060109024462432287.pdf",
    "sg": "https://portal.ythpt.sg.gov.cn/api/common/download?domain=Ggwzfj&id=b2f81d7b0e8b40da97494e99940f2260",
    "gz_elec": "http://zfcj.gz.gov.cn/attachment/8/8097/8097819/11051827.pdf",
    "gz_mach": "http://zfcj.gz.gov.cn/attachment/8/8097/8097828/11051779.pdf",
    "yn": "http://www.ccgp.gov.cn/cggg/zygg/zbgg/202602/t20260211_26171484.htm",
    "b2b_lift": "https://b2b.baidu.com/s?q=%E5%BE%80%E5%A4%8D%E5%BC%8F%E5%9E%82%E7%9B%B4%E6%8F%90%E5%8D%87%E6%9C%BA%20%E6%96%99%E7%AE%B1",
}

# 数量按现行方案（和询价清单同一算法）
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
_g = {"json": json}
exec(open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), _g)
LY = _g["WMS"]
OHR = json.load(open(os.path.join(ROOT, "网页", "campus-src", "overhead_routes.json"), encoding="utf-8"))["floors"]    # 天车路线（示意方案）
RS = LY["ROBOT_SPEC"]
SLOTS, N_ACR, N_AMR = LY["SLOT_COUNT"], LY["ACR_COUNT"], LY["AMR_COUNT"]
N_RACK, LEVELS = len(LY["RACK_CX"]), len(LY["LEV"])
N_ACR_CHG, N_AMR_CHG = len(LY["CHARGERS"]), len(LY["AMR_QUEUE"])
CONV = round(LY["INBOUND"]["x1"] - LY["INBOUND"]["x0"], 1)             # 入库输送线长
LC = LY.get("LINK_CONV")                                                # 11-21 连廊双层辊道输送线（None = AMR 过连廊）
LC_LEN = round(LC["len"], 1) if LC else 0
_lk = LY["LINK_RECTS"][0]
LINK_W, LINK_L = round(_lk[2] - _lk[0], 2), round(_lk[3] - _lk[1], 1)   # 连廊宽、长
LINK_AREA = int(round(LINK_W * LINK_L))
DOOR_W = round(LY["LINK_X"][1] - LY["LINK_X"][0], 2)                    # 连廊两端门洞宽
GAP_W = round(LY["YARD_GAP"][1] - LY["YARD_GAP"][0], 2)                 # 围墙开口宽
DOOR_H, SW_W, FLOOR = 3.6, 4.2, 1350                                    # 门洞高、28栋西南门洞宽、每栋首层面积（和询价清单 4 号表一致）
LINK_DOOR_AREA = round(2 * DOOR_W * DOOR_H, 1)
GLASS_AREA = round(2 * LINK_L * DOOR_H, 1)
SW_AREA = round(SW_W * DOOR_H, 1)
_wc = next(r for r in LY["ROOMS28"] if r["name"] == "洗手间")["rects"][0]
WC_W, WC_D = round(_wc[2] - _wc[0], 1), round(_wc[3] - _wc[1], 1)
FG = [x for x in LY["SHELVES28"] if x["block"] == "FG"]                  # 成品托盘货架
FG_POS = sum(x["pos"] for x in FG)
N_VL = len(LY["VLIFTS"])
OH_LEN = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for k in OHR for seg in OHR[k]["rails"] for a, b in zip(seg, seg[1:]))
OH_RAIL = int(round(OH_LEN / 5.0) * 5)
OH_ST = sum(len(OHR[k]["stations"]) for k in OHR)
TOTES = int(math.ceil((LY["SLOT_COUNT"] + 80) / 100.0) * 100)     # 货架装满 + 产线周转约 80 个，取整到百
N_WS, N_CELL = len(LY["WORKSTATIONS"]), len(LY["cells"])
N_OLD = sum(1 for c in LY["cells"] if c.get("status", "现有") == "现有")      # 现有、要搬过来的注塑机（2026-11-16 起 cells 带 status：29 台里现有 11 台）
TAG_LO = ("西域：dtbrfid DTB-UCT8830H 88×30×1 mm 超高频 RFID 卡片标签（品名写「载具托盘管理」），含税；页面售卖单位写「卷」，按 1 张理解", "https://www.ehsy.com/product-UOL337")
TAG_HI = ("西域：dtbrfid DTB-ABS10533UA 105×33.5×10.5 mm ABS 超高频抗金属标签，含税；单位同左", "https://www.ehsy.com/product-XNN577")
RD_LO = ("西域：河南志信 ZK-RFID101 远距离读卡器，902–928 MHz，ISO 18000-6B / 6C，RS232 / RS485，读距 2–8 m 可调，含税", "https://www.ehsy.com/product-JPG982")
RD_HI = ("西域：倍加福 IUH-F190-V1-FR2-03 RFID 读 / 写设备，含税；页面没写频段，按型号是超高频读写头，要另配控制器", "https://www.ehsy.com/product-BPG805")

# (采购项, 规格/要求, 数量低, 数量高, 单位, 单价低, 单价高, 状态, 低值出处, 低值链接, 高值出处, 高值链接, 备注)
CATS = [
    ("一、注塑机加装自动化（按 %d 台）" % N_CELL, [
        ("视觉检测工位", "相机、镜头、光源、光源控制器、检测软件；不含工控机、暗箱、安装调试", N_CELL, N_CELL, "套", 31199, 51260, "计入",
         "西域：海康 MV-CH250-90GM 相机套装（含镜头、光源、控制器、软件），电商标价，含税", "https://www.ehsy.com/product-DFJ567",
         "华中科技大学成交，分项相加：相机 9,400＋镜头 6,400＋环形光源 3,160＋光源控制器 7,500＋图像处理器 24,800（2024-08-01）", U["hust"],
         "没找到注塑件整套视觉工位的成交价；高值是高校实验室配置"),
        ("自动计数换箱装置", "产品落箱计数，满箱自动换箱；装箱位留 RFID 读写器的安装位（读写器见第六类）", N_CELL, N_CELL, "套", 7128, 50000, "计入",
         "1688：杉山 CS-860-2H 计数器换箱装置（北崎国际），挂牌起价", "https://detail.1688.com/offer/811341220120.html",
         "1688：同型号（深圳福池电子），挂牌起价", "https://detail.1688.com/offer/853389339057.html",
         "同一型号两家挂牌相差约 7 倍，没有成交价，必须询价"),
        ("输送带", "机械手落料点到装箱，约 1.5–5 m，带挡边", N_CELL, N_CELL, "台", 1472.5, 4293.5, "计入",
         "1688：东莞锐翔 小型裙边爬坡输送机，挂牌起价", "https://detail.1688.com/offer/748886318133.html",
         "1688：广州达文 Z 型裙边爬坡输送机，挂牌起价", "https://detail.1688.com/offer/1087917674487.html",
         "挂牌价不写长度；现有机台已有输送带的可以不买"),
        ("不良品剔除装置", "气动推杆或翻板", N_CELL, N_CELL, "套", None, None, "需询价", "", "", "", "",
         "没找到独立剔除机构的价格，视觉供应商一般可以一起报"),
        ("满箱缓存架", "放 2 个周转箱的无动力辊筒架 / 流利架", N_CELL, N_CELL, "个", 150, 2100, "计入",
         "供应商网：苏州宇联 精益管流利架（≥10 台），挂牌", "https://m.gys.cn/cangchuhuojia/5464117053.html",
         "1688：天津易储瑞达 车间多层流利条物料架，挂牌起价", "https://detail.1688.com/offer/900209679672.html", ""),
        ("信号对接、安装调试", "新增设备接现有注塑机和机械手的信号", N_CELL, N_CELL, "台次", None, None, "需询价", "", "", "", "",
         "要供应商到现厂看机型后报价"),
        ("取件机械手（只给缺的机台）", "三轴或五轴伺服，适配 90–450 t", None, None, "台", 7885, 43000, "待定",
         "1688：东莞三体 五轴伺服注塑机械手，挂牌起价", "https://detail.1688.com/offer/735637226127.html",
         "1688：宁波亚富 三轴/五轴伺服横走机械手，挂牌起价", "https://detail.1688.com/offer/729202983951.html",
         "台数等设备登记表；这两条是按 120–260 t 的机台查的，更大的机台（350 t、450 t）要另询价；参考：伯朗特官方店五轴伺服 16,100 元"),
        ("条码打印机", "原方案：每台注塑机 1 台，要求每箱贴码追溯时才买", None, None, "台", 4999, 8799, "不采用",
         "西域：斑马 ZT231，含税", "https://www.ehsy.com/product-JJZ319",
         "西域：斑马 ZT411，含税（新疆农大成交同型号 7,200 元）", "https://www.ehsy.com/product-DLH434",
         "2026-11-13 定：不用 PDA、扫码，改用 RFID（见第六类）。价格留着只作记录"),
        ("固定式读码器", "同上", None, None, "台", 1399, 2504.9, "不采用",
         "西域：海康 ID2013EM，含税", "https://www.ehsy.com/product-QDL671",
         "西域：海康 ID2016M，含税", "https://www.ehsy.com/product-KPL909", "同上"),
    ]),
    ("二、两栋之间转运（AMR、连廊输送线、连廊、两端的防火卷帘）" if LC else "二、两栋之间转运（AMR、连廊、连廊两端的门）", [
        ("搬运 AMR", ("只在 26栋 跑：机台缓存架 ↔ 北头对接台（连廊输送线端头），运满箱和空箱；方案按海柔 %s 托举式" if LC else "26栋注塑机 ↔ 28栋入库输送线，运满箱和空箱；方案按海柔 %s 托举式") % RS["AMR"]["model"], N_AMR, N_AMR, "台", 186000, 295000, "计入",
         "柳州职业技术大学成交：海康辊道式 AGV CU1-400LC（2026-07-20）", U["lz"],
         "青岛幼专成交：移载分拨 AGV S1-5B，1 套（2025-04-02）", U["qd"],
         "现行方案的海柔托举式没有查到公开价（成交公告、网页搜索都没有）。这两条是辊道式、移载式 AMR 的院校单台成交价，车型不同，只能看量级；"
         "潜伏顶升式成交 41,500–160,000 元/台，平台挂牌 2.43 万–46.8 万元/台，以询价为准"),
        ("AMR 充电桩", "26栋东南角的充电车位（车头朝东）" if LC else "28栋南墙 AMR 间里的充电车位", N_AMR_CHG, N_AMR_CHG, "个", 8995, 20000, "计入",
         "饶河电商仓成交：地面 AGV 充电站 ×16（2025-06-25）", U["rao"],
         "四川职院成交：海柔原厂充电桩 HRC-3000（2026-06-24）", U["hai"], ""),
        *([("连廊双层辊道输送线", "26栋北头对接台 → 连廊 → 28栋入库输送线西头，长约 %.1f m、宽约 0.8 m；上层满箱、下层空箱和齐套料箱" % LC_LEN,
            LC_LEN, LC_LEN * 2, "m", 2500, 2750, "计入",
            "青岛幼专成交：无动力辊筒输送机（2025-04-02）", U["qd"],
            "四川职院成交：皮带输送机 8 m 22,000 元，折算每米", U["hai"],
            "同第三类入库输送线的出处：数量低按线长算，数量高按上下两层各算一条。顶升移载接入库线、卷帘下断开段、26栋 端头对接台没有公开价，需询价；控制柜和入库输送线共用一套还是另配，问厂家")] if LC else []),
        ("连廊钢结构＋采光顶", "直连廊，约 %.2f m × %.1f m" % (LINK_W, LINK_L), LINK_AREA, LINK_AREA, "m²", 800, 800, "计入",
         "江阴新桥消防中队控制价：钢结构雨棚，含预埋（2026-05-26）", U["jy"],
         "同左", U["jy"], "广东没找到连廊成交价；广州厂家挂牌 399–800 元/m² 起"),
        ("连廊两侧玻璃", "做不做待定；两侧各约 %.1f m × %.1f m（高度按连廊净高 %.1f m 算），铝框钢化玻璃" % (LINK_L, DOOR_H, DOOR_H),
         GLASS_AREA, GLASS_AREA, "m²", 708.73, 754.52, "可选",
         "广州常用清单指标（2025-01）：带骨架幕墙，6063 铝型材＋6 厚钢化玻璃", U["gz_wall"],
         "同左（区间上限）", U["gz_wall"], ""),
        ("外墙开门洞（拆除）", "26栋北墙、28栋南墙各 1 处，各约 %.2f m × %.1f m" % (DOOR_W, DOOR_H), LINK_DOOR_AREA, LINK_DOOR_AREA, "m²", 88.71, 230, "计入",
         "韶关滨江花园最高投标限价：拆除门窗洞", U["sg"],
         "东莞静力切割开门洞，挂牌起价", "https://gzhchaichu.b2b168.com/s266866906.html", ""),
        ("开洞结构加固", "过梁、植筋、包钢等", 2, 2, "处", None, None, "需询价", "", "", "", "",
         "要结构工程师出加固做法后才能算；分项参考：深圳南山植筋 15.65–81.18 元/根，江阴包钢加固 14,244.62 元/t"),
        *([("连廊两端的防火卷帘", "连廊两端，各约 %.2f m × %.1f m；平时收起，火警时输送线先清空卷帘下那一段再落下（以消防设计为准）" % (DOOR_W, DOOR_H), LINK_DOOR_AREA, LINK_DOOR_AREA, "m²", None, None, "需询价",
             "", "", "", "", "连廊里有输送线穿过，门做不了平开防火门。没查到带输送线联动的防火卷帘成交价；口径相近的一条见西南门那一行（防火卷帘挂牌 280–380 元/m²，没写含不含联动），以询价为准")] if LC else [
        ("甲级钢质防火门", "连廊两端，各约 %.2f m × %.1f m" % (DOOR_W, DOOR_H), LINK_DOOR_AREA, LINK_DOOR_AREA, "m²", 422.42, 561.46, "计入",
         "东莞信息价（2026-06）：钢质防火门双扇 A1.5 甲级，税前，包安装、含闭门器", "https://zjj.dg.gov.cn/attachment/0/422/422703/4559241.pdf",
         "广州常用清单指标（2026-03）：甲级钢质防火门双扇，区间上限", "https://zfcj.gz.gov.cn/attachment/8/8013/8013594/10786892.pdf",
         "门型（防火门或别的）以消防设计为准"),
        ("自动开门机", "连廊两端的门联动 AMR 自动开关", 2, 2, "套", 2375, 4275, "计入",
         "1688：海达 GEKRONE R-500 自动门机组，挂牌", "https://www.1688.com/market/-D7D4B6AFC3C5BBFAD7E9.html",
         "1688：海达 GEKRONE R-1000，挂牌", "https://www.1688.com/market/-D7D4B6AFC3C5BBFAD7E9.html",
         "挂牌页没写计价单位；防火门用的门机要能在火警时自动关门，需询价确认")]),
        ("两栋之间围墙整道拆除", "两栋院子之间的围墙整道拆掉，约 %.0f m（实测图），厚 %.2f m；室外厕所那一段后墙保留或另砌" % (LY["YARD_WALL_REMOVED"]["len"], LY["YARD_WALL_REMOVED"]["t"]), round(LY["YARD_WALL_REMOVED"]["len"]), round(LY["YARD_WALL_REMOVED"]["len"]), "m", None, None, "需询价", "", "", "", "", "本次没有查"),
    ]),
    ("三、28栋 箱式机器人仓储", [
        ("箱式仓储机器人", "方案按海柔 %s 抱取式，机身高 %.1f m（一层最低梁底 %.1f m）" % (RS["ACR"]["model"], RS["ACR"]["H"], LY["BEAM_CLEAR"]["F1"]), N_ACR, N_ACR, "台", 96250, 258000, "计入",
         "四川职院成交：巨将多层料箱搬运机器人 ×4（2025-09-28）", U["sc25"],
         "喀什大学成交：海康 CTU TP5-50DCN ×1（2024-07-03）", U["kashi"],
         "海柔 A71 成交 151,000 元/台（2026-06-24）；海柔 A42T 经销商挂牌 200,000 元/台（爱采购列表页，2026-10-19 访问）。现行方案的 A42 没有成交价"),
        ("机器人货架", "%d 排 × %d 层，放 600×400×280 周转箱" % (N_RACK, LEVELS), SLOTS, SLOTS, "箱位", 50, 50, "计入",
         "饶河电商仓成交：立体货架及货位，13 层、高 7 m（2025-06-25）", U["rao"],
         "同左", U["rao"],
         "只找到这一条按箱位计价的成交价。我们只有 %d 层，每个箱位用钢更多，实际会更高，需询价" % LEVELS),
        ("拣选 / 备料工作站", "货到人，%d 台连成一排" % N_WS, N_WS, N_WS, "个", 4500, 43176, "计入",
         "广西建设职院成交：洼达出库工作站（2026-05-12）", "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202605/t20260512_26551771.htm",
         "饶河电商仓成交：输送线拣选工作站，含辊筒、顶升移栽、读码器", U["rao"], "RFID 读写器另见第六类"),
        ("入库输送线", "贴电房北墙，长约 %.1f m，双层：上层进满箱、下层回空箱" % CONV, CONV, CONV * 2, "m", 2500, 2750, "计入",
         "青岛幼专成交：无动力辊筒输送机（2025-04-02）", U["qd"],
         "四川职院成交：皮带输送机 8 m 22,000 元，折算每米", U["hai"],
         "数量低按线长算，数量高按上下两层各算一条。查到的是无动力辊筒线和皮带线的价；动力辊筒线的控制柜见下一行"),
        ("输送线控制柜", "", 1, 1, "套", 25000, 25000, "计入",
         "喀什大学成交：输送线控制柜（2024-07-03）", U["kashi"], "同左", U["kashi"], ""),
        ("空箱回流架", "在入库输送线东头，存 %d 个空周转箱" % LY["STAND"]["cap"], 1, 1, "个", None, None, "需询价", "", "", "", "", "没找到公开价"),
        ("机器人充电桩", "", N_ACR_CHG, N_ACR_CHG, "个", 8995, 20000, "计入",
         "饶河电商仓成交：地面 AGV 充电站（2025-06-25）", U["rao"],
         "四川职院成交：海柔原厂充电桩 HRC-3000（2026-06-24）", U["hai"], ""),
        ("机器人调度系统", "仓储机器人和 AMR 统一调度，对接我方 WMS", 1, 1, "套", 82000, 158000, "计入",
         "四川职院成交：海柔订单处理和机器人调度系统（2026-06-24）", U["hai"],
         "喀什大学成交：海康 RCS-2000（2024-07-03）", U["kashi"], ""),
        ("仓储管理系统 WMS", "我方已有自建的 WMS，外购只作对比", 1, 1, "套", 90000, 230000, "可选",
         "四川职院（上一期）成交：料箱机器人库位管理（2025-09-28）", U["sc25"],
         "霍尔果斯技工学校成交：物通立 WMS（2025-09-26）", "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202509/t20250926_25424665.htm",
         "工业项目参考：云南消防智能仓 WMS 160,000＋WCS 100,000 元（2026-02-11）"),
        ("ERP 接口开发", "只有选用供应商的 WMS 时才需要", 1, 1, "项", None, None, "需询价", "", "", "", "", "没找到公开价"),
        ("服务器、UPS", "WMS 正式部署，放 28栋（位置待定）", 1, 1, "套", None, None, "需询价", "", "", "", "",
         "整套没有查。零星参考：云南消防智能仓成交 UPS（三相 20 k）33,000 元、服务器机柜 2,000 元（2026-02-11，公告没写单位）"),
        ("安全隔离围栏", "机器人作业区和人工区之间，高约 1.8 m；现行布局还没画围栏，长度等设计", None, None, "m²", 260, 380, "待定",
         "八方资源：江苏固耐特 机器人防护隔离网，挂牌起价", "https://info.b2b168.com/s168-189566571.html",
         "八方资源：深圳富新源 机器人围栏，挂牌起价", "https://info.b2b168.com/s168-262572431.html", "没写是否含安装"),
        ("周转箱", "现有周转箱不适配机器人时才买，600×400×280", TOTES, TOTES, "个", 32, 35, "可选",
         "方正县成交：600×400×310 ×1,500 个（2025-07-30）", "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202507/t20250730_25065841.htm",
         "泰来县成交：600×400×280 ×50 个（2025-06-17）", "http://www.ccgp.gov.cn/cggg/dfgg/zbgg/202506/t20250617_24790763.htm",
         "数量 = 货架装满＋产线周转约 80 个，取整到百；海柔配套料箱成交 60 元/个"),
        ("安装调试、培训，质保期后的维保", "", 1, 1, "项", None, None, "需询价", "", "", "", "", "没找到公开价"),
    ]),
    ("四、厂房改造和公用设施", [
        ("自动喷水灭火系统", "28栋首层改仓库", FLOOR, FLOOR, "m²", 81.69, 81.69, "计入",
         "东莞造价站典型案例指标（2024-08）：医院消防喷淋系统", "https://zjj.dg.gov.cn/attachment/0/283/283052/4262284.pdf",
         "同左", "https://zjj.dg.gov.cn/attachment/0/283/283052/4262284.pdf",
         "口径是医院，不是仓库；仓库喷水强度更高，以消防设计和施工报价为准"),
        ("环氧自流平地坪", "28栋首层＋连廊，要达到机器人平整度", FLOOR + LINK_AREA, FLOOR + LINK_AREA, "m²", 35.9, 105, "计入",
         "新疆巴州成交折算：环氧地坪 1,500 m² 成交 53,850 元（2026-02-02）", "https://www.qianlima.com/bid-574631018.html",
         "神木热电成交：环氧树脂自流平地坪（2024-05-24）", "https://www.qianlima.com/bid-422479076.html",
         "原地面可能还要找平，需地坪公司按机器人厂家的平整度要求报价"),
        ("28栋西南门洞重新打开（拆除封堵）", "西墙南端原来封住的门洞，约 %.1f m × %.1f m，做成品出货门" % (SW_W, DOOR_H), SW_AREA, SW_AREA, "m²", 88.71, 230, "计入",
         "韶关滨江花园最高投标限价：拆除门窗洞", U["sg"],
         "东莞静力切割开门洞，挂牌起价", "https://gzhchaichu.b2b168.com/s266866906.html",
         "只算拆除；卷帘门、花池拆除、护栏见下一行"),
        ("西南门卷帘门、门外花池拆除、护栏", "卷帘门约 %.1f m × %.1f m；花池拆约 3 m；和主入口门廊之间加护栏约 4.3 m" % (SW_W, DOOR_H), 1, 1, "处", None, None, "需询价", "", "", "", "",
         "普通卷帘门没查到公开价（西域没有，爱采购被安全验证拦截，没有绕过）。口径不同的一条：防火卷帘挂牌 280–380 元/m²（深圳家吉科技，供应商网）"),
        ("西南门装卸平台或调平板", "可选，要不要做待定：门口是平地，厢式货车车厢地板约 1.25 m 高", 1, 1, "处", None, None, "需询价", "", "", "", "", "本次没有查"),
        ("28栋南端附房改造（原 AMR 间）" if LC else "28栋南端附房改造（AMR 间）", "约 8.8 m × 3.6 m：连廊输送线穿过、北墙开传递口接入库输送线；AMR 不再进 28栋，不做车道和充电车位；电房不动" if LC else "约 8.8 m × 3.6 m：北墙开口接入库输送线，画车道和充电车位；电房不动", 1, 1, "处", None, None, "需询价", "", "", "", "", "本次没有查"),
        ("28栋 1F 新建洗手间", "货梯东边，约 %.1f m × %.1f m；隔墙、洁具、给排水、通风" % (WC_W, WC_D), 1, 1, "处", None, None, "需询价", "", "", "", "", "本次没有查"),
        ("垂直输送机楼板开洞", "两栋各 1 台：26栋 穿 2F、3F 两层楼板，28栋 只穿 2F 楼板（11-17 起 3F 不停）；含开洞、加固、防火封堵", 3, 3, "处", None, None, "需询价", "", "", "", "",
         "要结构工程师出做法后才能算"),
        ("26栋 AMR 通道地面处理", "AMR 走的东侧通道、南横通道、参观通道、北横通道，加北头对接台、东南角充电位；平整度按 AMR 厂家要求；面积按设计" if LC else "AMR 走的物流通道、参观通道，平整度按 AMR 厂家要求；面积按设计", None, None, "m²", None, None, "需询价", "", "", "", "", "做法没定，本次没有查"),
        ("隔墙", "28栋检验区隔断、电池仓防火隔墙；26栋模仓、修模间、品质室、样品室等；面积按设计", None, None, "m²", None, None, "需询价", "", "", "", "",
         "本次没有查。口径不清的一条：云南消防智能仓成交「零星隔墙砌筑」200 元 × 51.04（公告没写单位，2026-02-11）"),
        ("仓库空调", "28栋 1F 仓库区控温控湿 20–28 ℃、40–70% RH；电池仓防爆空调", 1, 1, "项", None, None, "需询价", "", "", "", "", "本次没有查"),
        ("26栋楼顶空压机、水塔房", "设备基础、防水、隔音；楼顶承载要结构复核", 1, 1, "项", None, None, "需询价", "", "", "", "", "本次没有查"),
        ("箱式变压器 1000 kVA", "如需增容", 1, 1, "台", 218579.97, 291840, "待定",
         "四川武胜成交：川网汇 YBP-1000 欧式箱变，基础、调试另列（2025-08-20）", "https://ggzyjy.sc.gov.cn/jyxx/002002/002002003/20250820/8a69c3e798bc43f70198c12b2ec37683.html",
         "四川岳池成交：得丰 YBW-1000 欧式箱变（2025-05-13）", "https://ggzyjy.sc.gov.cn/jyxx/002002/002002003/20250513/8a69c83696b8aad80196c7565402507a.html",
         "要不要增容、多大容量，等设备登记表算负荷"),
        ("低压配电柜", "", None, None, "台", 18800, 41500, "待定",
         "新疆皮山成交：GGD 低压柜，含安装（2026-05-08）", "https://ggzy.ht.gov.cn/jyxx/001004/001004003/20260508/8d4f08a3-0e03-49e9-a43c-c3b77615e3ef.html",
         "四川自贡成交：GCS 总路柜（2025-04-29）", "https://ggzyjy.sc.gov.cn/jyxx/002002/002002003/20250429/8a69cad8966fb72001967f793df623f6.html",
         "台数等电气设计"),
        ("电缆桥架", "", None, None, "m", 33.14, 163.41, "待定",
         "广州信息价（2026-09）：镀锌槽式桥架 100×200，1.0 mm，材料价", U["gz_elec"],
         "广州信息价（2026-09）：200×400，2.5 mm，材料价", U["gz_elec"], "材料价，不含安装；长度等电气设计"),
        ("冷却水管安装", "26栋楼顶水塔、冷水机到 1F 每台注塑机", None, None, "m", 40, 43, "待定",
         "供应商网：东莞冠捷 注塑机冷却水管安装，挂牌", "https://www.gys.cn/jixieshebeiweixaz/3979418046.html",
         "同左（小批量档）", "https://www.gys.cn/jixieshebeiweixaz/3979418046.html", "没写是否含管材；长度等设计"),
        ("压缩空气管安装", "26栋楼顶空压机房到 1F 每台注塑机", None, None, "m", 40, 60, "待定",
         "供应商网：东莞冠捷 镀锌钢管气管安装，挂牌", "https://www.gys.cn/qtguandaoxitong/5516826451.html",
         "供应商网：东莞冠捷 铝合金管 DN80 安装，挂牌", "https://www.gys.cn/qtguandaoxitong/5516824859.html", "没写是否含管材"),
        ("高可靠性供电费", "只有双回路供电才收", None, None, "kVA", 112, 112, "待定",
         "粤发改价格函〔2017〕5068 号：10 kV 受电 112 元/kVA", "https://drc.gd.gov.cn/attachment/0/112/112424/846824.doc",
         "同左", "https://drc.gd.gov.cn/attachment/0/112/112424/846824.doc", "单回路供电不收"),
        ("无线 AP（Wi-Fi 6 吸顶）", "两栋首层＋连廊全覆盖，AMR、机器人和 RFID 读写器要用", None, None, "台", 760, 3500, "待定",
         "长春工业大学成交：锐捷 RG-RAP2261(G)（2026-06-17）", "http://www.ggzyzx.jl.gov.cn/jyxx/zfcg/zbggzfcg/202606/t20260617_3643329.html",
         "北京某校成交：H3C WA6320-HI（2025-08-01）", "https://ggzyfw.beijing.gov.cn/jyxxzbjggg/20250801/5208170.html",
         "台数按网络设计；成都七中成交锐捷 RG-AP820-A(V3) 960 元/台"),
        ("LED 工矿灯 150 W", "注塑区约 300 lx", None, None, "盏", 153.68, 182.23, "待定",
         "四川宽窄实业成交：LED 工矿灯 150W，不含税（2025-01-24）", "https://ggzyjy.sc.gov.cn/jyxx/002007/002007001/20250124/4af8ebe0-cf8d-41bf-8e31-b2b92a1ec601.html",
         "西域：佛山照明 荣耀工矿灯 150W，含税", "https://www.ehsy.com/product-JXG968",
         "盏数按照明设计；工业级品牌（海洋王等）挂牌 2,594 元/个"),
    ]),
    ("五、搬迁和设计服务", [
        ("注塑机搬迁", "现有的 %d 台，80–350 t：拆机、运输、吊装、就位、调平（新购的由厂家直接送到）" % N_OLD, 1, 1, "项", None, None, "需询价", "", "", "", "",
         "没找到注塑机搬迁的成交价。挂牌参考：江浙沪按吨 120–215 元/t、按台 8,000 元/台；广州 25 t 汽车吊信息价 1,627 元/台班（不含进退场）。要搬迁公司现场勘察报价"),
        ("辅机、空压机和水塔、模具、货架搬迁", "按设备登记表；空压机、水塔要吊上 26栋楼顶", 1, 1, "项", None, None, "需询价", "", "", "", "", "本次没有查；等设备登记表"),
        ("消防设计", "两栋首层＋连廊约 %s m²" % format(FLOOR * 2 + LINK_AREA, ","), FLOOR * 2 + LINK_AREA, FLOOR * 2 + LINK_AREA, "m²", 4.15, 10.9, "计入",
         "安徽颍上成交折算：厂房群消防改造设计 474,000 元 ÷ 114,100 m²（2025-12-30）", "https://jyzx.fy.gov.cn/fuyang/jyxx/006006/006006003/20251230/4c9aa286-c794-4428-9f63-fc3252c9979b.html",
         "江苏方山成交折算：消防专项设计 492,000 元 ÷ 约 45,000 m²（2024-10-18）", "http://jsstyj.jiangsu.gov.cn/art/2024/10/18/art_84013_11392348.html",
         "小项目一般有最低收费，按面积折算可能偏低"),
        ("电气增容设计", "", 1, 1, "项", 68900, 236203, "计入",
         "湖北工程学院成交：1000 kVA 箱变增容设计（2022-01-06，较旧）", "https://czb.hbeu.edu.cn/info/1017/5432.htm",
         "中国地调局成交：配电增容改造设计（2023-06-21）", "https://www.mnr.gov.cn/gk/czgk/zfcg/zbx/202306/t20230621_2792142.html",
         "数据较旧，以询价为准"),
        ("消防报建、验收代办", "", 1, 1, "项", None, None, "需询价", "", "", "", "", "没找到公开价"),
        ("结构复核", "开门洞、连廊、垂直输送机楼板开洞、天车轨道吊点、26栋楼顶空压机和水塔房", 1, 1, "项", None, None, "需询价", "", "", "", "", "本次没有查"),
    ]),
    ("六、RFID 识别（2026-11-13 增补，数量按现行方案；不用手持 PDA）", [
        ("周转箱 RFID 标签", "超高频，每个周转箱 1 张永久标签，耐磨、耐清洗", TOTES, TOTES, "张", 1.71, 5.44, "计入",
         TAG_LO[0], TAG_LO[1], TAG_HI[0], TAG_HI[1],
         "电商标价，访问 2026-11-13；没找到周转箱标签的成交价。不干胶标签更便宜（西域 DTB-S95M 100×30 mm，2,500 张 / 卷 2,865 元，约 1.15 元 / 张），但不耐清洗；嵌入式、带印刷码的要另询价"),
        ("托盘 RFID 标签", "成品托盘每托 1 张", None, None, "张", 1.71, 5.44, "待定",
         TAG_LO[0], TAG_LO[1], TAG_HI[0], TAG_HI[1], "托盘总数没有核；木托盘、塑料托盘用的标签不一样"),
        ("工作站 RFID 读写器", "%d 台工作站，每台 2 个箱位，各读各的" % N_WS, N_WS, N_WS * 2, "台", 2720.59, 6990, "计入",
         RD_LO[0], RD_LO[1], RD_HI[0], RD_HI[1],
         "数量低 = 每站 1 台（另配 2 个近场天线，天线没查到价），数量高 = 每个箱位 1 台。都是电商标价；工作站要近距离读、相邻箱位不串读，这两款合不合适要现场测"),
        ("注塑机装箱位 RFID 读写器", "每台注塑机 1 台，装在换箱装置上", N_CELL, N_CELL, "台", 2720.59, 6990, "计入",
         RD_LO[0], RD_LO[1], RD_HI[0], RD_HI[1], "同上；怎么装要和换箱装置厂家配合"),
        ("RFID 出入库门", "28栋西北卷帘门、西南门各 1 套，门宽约 4.2 m", 2, 2, "套", 17500, 19117.65, "计入",
         "青岛幼专成交：鑫泰格 XTG-TDM400A 档案室专用通道门 ×1（2025-04-02）", U["qd"],
         "西域：海视创展 HC-206A-RFID 超高频无障碍通道门，含安装服务，含税", "https://www.ehsy.com/product-JNN490",
         "两条都是档案室用、人行宽度的通道门，不是 4.2 m 宽的货门。货门一般用读写器加多个天线搭门架，没找到公开价，必须询价"),
        ("RFID 标签打印机", "给来料周转箱、成品托盘发标签；台数按供应商方案", None, None, "台", 8500, 24599, "待定",
         "西域：东芝 BV410T-GS06-CN-S 桌面型 RFID 条码打印机，203 dpi，含税", "https://www.ehsy.com/product-NHW551",
         "西域：斑马 ZT411 RFID（ZT41143-T0900C0Z，300 dpi）工业级，含税", "https://www.ehsy.com/product-HLP668",
         "只能打不干胶 RFID 标签，硬标签、卡片标签要用写入设备；西域列表价另有斑马 ZD621R 8,582.14 元、博思得 TX6r 32,000 元"),
        ("读写器天线、馈线、支架", "工作站近场天线、门架天线等", None, None, "项", None, None, "需询价", "", "", "", "",
         "西域没有超高频 RFID 天线；得捷的页面被人机验证拦截，没有绕过"),
        ("RFID 读写器管理软件（中间件）", "读取结果过滤、去重后统一给 WMS", 1, 1, "套", None, None, "需询价", "", "", "", "",
         "没找到中间件单独的公开价。口径不同的一条：青岛幼专成交「RFID 管理系统集成设备」8,500 元 / 项（档案管理用，2025-04-02）"),
        ("RFID 安装调试、现场读取测试", "", 1, 1, "项", None, None, "需询价", "", "", "", "", "要供应商到现场测读取率后报价"),
    ]),
    ("七、28栋 成品托盘仓（叉车机器人、托盘货架；2026-11-13 增补）", [
        ("堆高式叉车机器人", "成品托盘货架上下架、在西南门里给厢式货车装卸；方案按海康机器人 %s（额定 1 t、举升 3.0 m）" % RS["AGV"]["model"], 1, 1, "台", 125000, 328000, "计入",
         "云南消防智能仓成交：佳工 叉车式 AGV DFGK-DGC1.0T ×10（工业项目，2026-02-11）", U["yn"],
         "喀什大学成交：海康 全自动托盘堆垛车 MR-F4-1000 ×1（2024-07-03）", U["kashi"],
         "低值那条公告没写举升高度。其它成交价：青岛幼专 AGV 叉车 300,000 元、四川职院 REEMAN 全向堆高机器人 322,500 元、"
         "饶河电商仓 叉车 AGV 331,015 元（举升 5.5 m、载重 3 t，比我们要的大）。现行方案的 F4U-1000 没有成交价"),
        ("叉车机器人充电设备", "现行布局还没排充电位", 1, 1, "套", 25000, 55500, "计入",
         "青岛幼专成交：AGV 叉车充电桩 HGAGV-C10-CD（2025-04-02）", U["qd"],
         "四川职院（上一期）成交：REEMAN 全向堆高机器人充电桩 DZCDZ02（2025-09-28）", U["sc25"],
         "饶河电商仓成交：叉车充电桩（48 V 60 A）33,102 元（2025-06-25）"),
        ("叉车机器人调度软件", "由我方 WMS 下发托盘搬运任务", 1, 1, "套", 98000, 120000, "计入",
         "四川职院（上一期）成交：翰智 全向堆高机器人调度系统 V1.3（2025-09-28）", U["sc25"],
         "云南消防智能仓成交：堆高式 AGV 调度系统安装调试 DFGK-RCS2.0（同一公告有 11 台叉车式 AGV，2026-02-11）", U["yn"],
         "如果第三类的机器人调度系统能把叉车机器人一起管，这一项可能不用单买，要两家供应商答复"),
        ("横梁式托盘货架", "%d 格 × 3 层，每格 2 托（托盘 1.2 × 1.0 m，每托不超过 1 t）" % len(FG), FG_POS, FG_POS, "托位", 267, 500, "计入",
         "饶河电商仓成交：组合式横梁货架，4 层、高 7.5 m、每货位承重 500 kg，432 个（2025-06-25）", U["rao"],
         "云南消防智能仓成交：四向穿梭车货架 DFGK-CSHJ0.8 ×3,024（2026-02-11）；公告没有单位栏，按数量看是托位", U["yn"],
         "低值那条每货位只承 500 kg，我们要 1 t，实际会更高；高值那条是穿梭车密集货架，不是横梁式。"
         "另：四川职院成交 重型横梁货架 3,500 元/组（2300×1000×7500 mm，层数没写，换算不了）。必须询价"),
        ("电动堆高车（人工驾驶，备用）", "叉车机器人故障、保养时顶上；举升不低于 3.0 m。先核现有设备里有没有", 1, 1, "台", 18800, 90999, "可选",
         "西域：合力 CDD15J-RE 电动堆高车，1.5 t、举升 3 m，含税", "https://www.ehsy.com/product-JWM039",
         "西域：诺力 PS15RM 门架前移式全电动堆高车，1.5 t、举升 3 m，含税", "https://www.ehsy.com/product-BMB365",
         "电商标价，访问 2026-11-13。哪一种能在 2.05 m 巷道里直角堆垛，页面没写，要问厂家（前移式要的通道窄）"),
        ("安装调试、培训，质保期后的维保", "", 1, 1, "项", None, None, "需询价", "", "", "", "", "没找到公开价"),
    ]),
    ("八、楼层间输送（垂直输送机、天车；2026-11-13 增补）", [
        ("垂直输送机", "两栋各 1 台：26栋 1F → 2F、3F，28栋 1F → 2F（3F 不停）；运 600×400×280 周转箱", N_VL, N_VL, "台", 42000, 175000, "计入",
         "爱采购列表页：无锡一番 往复式垂直提升机（料箱自动升降传送装置，非标定制），挂牌起价", U["b2b_lift"],
         "青岛幼专成交：规格智能 高速提升机 HGCS-TS ×2（2025-04-02）", U["qd"],
         "两条都不对口：挂牌价没写提升高度和层数；成交那条是多层穿梭车货架配套的料箱提升机，不是穿楼板的。"
         "同一列表页还有 2.69 万、5 万元/台的挂牌，8,000–8,800 元/台的按占位价没有用。必须询价"),
        ("天车轨道", "天车 = 空中输送小车，不是行车；2F、3F 共 %d 个楼层面，示意方案的轨道总长；轨道走梁下（最低梁底二层 %.1f m、三层 %.1f m）" % (len(OHR), LY["BEAM_CLEAR"]["F2"], LY["BEAM_CLEAR"]["F3"]), OH_RAIL, OH_RAIL, "m", None, None, "需询价", "", "", "", "",
         "没查到公开价：成交公告、网页搜索都没有带单价的，爱采购被安全验证拦截，没有绕过"),
        ("天车小车", "示意方案每层 1 台，台数按各层要料量设计", len(OHR), len(OHR), "台", None, None, "需询价", "", "", "", "", "同上"),
        ("线头接料位", "每条产线线头 1 个", OH_ST, OH_ST, "个", None, None, "需询价", "", "", "", "", "同上"),
        ("天车控制系统和对接", "由我方 WMS 下发「哪一箱送哪条线」；和垂直输送机联动", 1, 1, "套", None, None, "需询价", "", "", "", "", "同上"),
        ("安装调试、培训，质保期后的维保", "", 1, 1, "项", None, None, "需询价", "", "", "", "", "没找到公开价"),
    ]),
]

wb = Workbook()
sm = wb.active
sm.title = "汇总"
ws = wb.create_sheet("明细")

# ---------------------------------------------------------------- 明细
ws["A1"] = "采购参考价明细（公开价格 × 方案数量）"
ws["A1"].font = f_t
ws["A2"] = ("单价只取已打开核对的公开页面：中标/成交、政府信息价/控制价优先，没有才用平台挂牌价。"
            "低值 = 数量低 × 单价低，高值 = 数量高 × 单价高。只有「计入」行进合计。多数页面没写是否含税、含运、含安装。")
ws["A2"].font = f_note
ws.merge_cells("A2:P2")
ws.row_dimensions[2].height = 30
ws["A2"].alignment = wrap
H = ["序号", "采购项", "规格 / 要求", "数量·低", "数量·高", "单位", "单价·低（元）", "单价·高（元）", "小计·低（元）", "小计·高（元）",
     "状态", "分类", "低值出处", "低值链接", "高值出处", "高值链接", "备注"]
Wd = [5, 20, 26, 9, 9, 6, 12, 12, 13, 13, 8, 4, 40, 16, 40, 16, 40]
HR = 4
for c, (h, w) in enumerate(zip(H, Wd), 1):
    x = ws.cell(row=HR, column=c, value=h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
    ws.column_dimensions[CL(c)].width = w
ws.column_dimensions["L"].hidden = True     # 分类序号，供汇总 SUMIFS 用
r = HR + 1
n = 0
first, last = None, None
for ci, (cat, rows) in enumerate(CATS, 1):
    x = ws.cell(row=r, column=1, value=cat)
    x.font = f_b
    for c in range(1, len(H) + 1):
        ws.cell(row=r, column=c).fill = fill_cat
        ws.cell(row=r, column=c).border = bd
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=11)
    r += 1
    for (item, spec, qlo, qhi, unit, plo, phi, st, slo, ulo, shi, uhi, note) in rows:
        n += 1
        first = first or r
        last = r
        vals = [n, item, spec, qlo, qhi, unit, plo, phi, None, None, st, ci, slo, None, shi, None, note]
        for c, v in enumerate(vals, 1):
            x = ws.cell(row=r, column=c, value=v)
            x.font = f_n; x.border = bd
            x.alignment = ctr if c in (1, 4, 5, 6, 11) else wrap
        ws.cell(row=r, column=9, value='=IF(AND(ISNUMBER(D%d),ISNUMBER(G%d)),D%d*G%d,"")' % (r, r, r, r))
        ws.cell(row=r, column=10, value='=IF(AND(ISNUMBER(E%d),ISNUMBER(H%d)),E%d*H%d,"")' % (r, r, r, r))
        for c in (7, 8, 9, 10):
            ws.cell(row=r, column=c).number_format = "#,##0.##"
        for c in (4, 5):
            ws.cell(row=r, column=c).number_format = "#,##0.#"
        for c, u in ((14, ulo), (16, uhi)):
            if u:
                x = ws.cell(row=r, column=c, value="打开链接")
                x.hyperlink = u
                x.font = f_link
        if st == "需询价":
            for c in range(1, len(H) + 1):
                ws.cell(row=r, column=c).fill = fill_ask
        if st == "不采用":
            for c in range(1, len(H) + 1):
                ws.cell(row=r, column=c).fill = fill_cat
                ws.cell(row=r, column=c).font = Font(name=FONT, size=10, color="999999")
        r += 1
ws.freeze_panes = "C5"
RNG = lambda col: "明细!$%s$%d:$%s$%d" % (col, first, col, last)

# ---------------------------------------------------------------- 汇总
sm["A1"] = "稔田厂区搬迁：新增采购参考价（按公开价格）"
sm["A1"].font = f_t
sm["A2"] = ("编制 2026-10-19；2026-11-13 全表按现行方案更新数量和条目，增补第六类 RFID、第七类成品托盘仓、第八类楼层间输送。"
            "这不是报价：单价来自公开中标价、政府信息价和平台挂牌价。按规矩以低值为准，高值只作参考。"
            "仓储和搬运的数量由脚本从仓储系统的布局数据里取；没有重查的单价仍是 2026-10-19 查的。")
sm["A2"].font = f_note
sm.merge_cells("A2:F2")
sm.row_dimensions[2].height = 46
sm["A2"].alignment = wrap
hdr = ["分类", "参考价·低（元）", "参考价·高（元）", "参考价·低（万元）", "参考价·高（万元）", "没进合计的项目"]
for c, (h, w) in enumerate(zip(hdr, [34, 16, 16, 14, 14, 42]), 1):
    x = sm.cell(row=4, column=c, value=h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
    sm.column_dimensions[CL(c)].width = w
rr = 5
for ci, (cat, rows) in enumerate(CATS, 1):
    sm.cell(row=rr, column=1, value=cat)
    sm.cell(row=rr, column=2, value='=SUMIFS(%s,%s,%d,%s,"计入")' % (RNG("I"), RNG("L"), ci, RNG("K")))
    sm.cell(row=rr, column=3, value='=SUMIFS(%s,%s,%d,%s,"计入")' % (RNG("J"), RNG("L"), ci, RNG("K")))
    sm.cell(row=rr, column=4, value="=B%d/10000" % rr)
    sm.cell(row=rr, column=5, value="=C%d/10000" % rr)
    miss = [it[0] for it in rows if it[7] != "计入"]
    sm.cell(row=rr, column=6, value="、".join(miss) if miss else "—")
    rr += 1
tot = rr
sm.cell(row=tot, column=1, value="合计（只含「计入」项）")
sm.cell(row=tot, column=2, value="=SUM(B5:B%d)" % (tot - 1))
sm.cell(row=tot, column=3, value="=SUM(C5:C%d)" % (tot - 1))
sm.cell(row=tot, column=4, value="=B%d/10000" % tot)
sm.cell(row=tot, column=5, value="=C%d/10000" % tot)
sm.cell(row=tot, column=6, value="不含需询价和待定项目，见下方")
for c in range(1, 7):
    x = sm.cell(row=tot, column=c)
    x.font = f_b; x.fill = fill_sum
for row in range(5, tot + 1):
    for c in range(1, 7):
        x = sm.cell(row=row, column=c)
        x.border = bd
        if row != tot:
            x.font = f_n
        x.alignment = wrap if c in (1, 6) else Alignment(vertical="top")
    for c in (2, 3):
        sm.cell(row=row, column=c).number_format = "#,##0"
    for c in (4, 5):
        sm.cell(row=row, column=c).number_format = "#,##0.0"
# 可选、待定（数量已知的才算）
o = tot + 2
sm.cell(row=o, column=1, value="另列（不在合计里）").font = f_b
lines = [
    ("可选：周转箱、外购 WMS、连廊两侧玻璃、备用电动堆高车", "可选"),
    ("待定：箱式变压器（数量已知部分）", "待定"),
]
for i, (name, st) in enumerate(lines):
    row = o + 1 + i
    sm.cell(row=row, column=1, value=name)
    sm.cell(row=row, column=2, value='=SUMIFS(%s,%s,"%s")' % (RNG("I"), RNG("K"), st))
    sm.cell(row=row, column=3, value='=SUMIFS(%s,%s,"%s")' % (RNG("J"), RNG("K"), st))
    sm.cell(row=row, column=4, value="=B%d/10000" % row)
    sm.cell(row=row, column=5, value="=C%d/10000" % row)
    for c in range(1, 7):
        x = sm.cell(row=row, column=c); x.border = bd; x.font = f_n
    for c in (2, 3):
        sm.cell(row=row, column=c).number_format = "#,##0"
    for c in (4, 5):
        sm.cell(row=row, column=c).number_format = "#,##0.0"
sm.cell(row=o + 2, column=6, value="配电柜、桥架、管道、机械手、围栏要等设计或登记表定数量").font = f_note
notes = [
    "怎么看这张表：",
    "1. 「计入」是方案里一定要买、而且查到了公开价的项目；「需询价」是查不到可靠公开价的，必须找供应商报价；「待定」要等设备登记表或设计定数量；「不采用」是方案已经改掉的，价格只留作记录。",
    "2. 机器人、AMR、软件的成交价多数来自职业院校实训项目，单台采购，通常比工业批量采购贵；挂牌价和成交价有时差好几倍。",
    "3. 最大的几笔：箱式仓储机器人、搬运 AMR、视觉检测；垂直输送机、叉车机器人、天车也是大件（天车没有公开价）。这几项建议同时找 2–3 家报价对比。",
    "4. 没进合计、但肯定要花钱的：注塑机和辅机搬迁、开洞加固、信号对接调试、天车、仓库空调、隔墙、洗手间和附房改造、西南门卷帘门、配电和管道、消防报建代办、RFID 天线和中间件。",
    "5. 每一条单价的原文和更多来源，见 参考资料/price_注塑自动化.md、price_仓储机器人.md、price_厂房改造.md、price_搬迁电气.md、price_RFID.md、price_成品仓和楼层输送.md。",
    "6. 第六类 RFID（2026-11-13 增补）：标签、读写器、打印机只有电商（西域）标价；出入库门的两条都是档案室用的人行通道门，不是 4.2 m 货门；天线、中间件、安装调试没查到价。没有一条是仓库项目的成交价，只能看量级。",
    "7. 2026-11-13 起全表数量按现行方案：%d 台注塑机、%s 箱位、箱式机器人 %d 台、AMR %d 台、连廊约 %d m²、成品托盘货架 %d 托位、叉车机器人 1 台、垂直输送机 %d 台、天车轨道约 %d m。"
    "仓储、搬运这部分的数量取自布局数据，布局再变时重跑脚本会跟着变；面积、门洞尺寸和单价不会自动更新。"
    "注塑机 %d 台两排（现有 %d 台、新增 %d 台、以后再买的 %d 台按 180T 留位；12-04 起台数按布局数据）：第一类、第六类按 %d 台算；连廊改双层辊道输送线（约 %.1f m），AMR 只在 26栋 跑，"
    "仿真里搬运 AMR %d 台、箱式机器人 %d 台跟得上（约 105 箱 / 时）；连廊两端改防火卷帘（需询价），原来按防火门、开门机算的两行不用了。" % (N_CELL, format(SLOTS, ","), N_ACR, N_AMR, LINK_AREA, FG_POS, N_VL, OH_RAIL,
        N_CELL, N_OLD, sum(1 for c in LY["cells"] if c.get("status") == "新增"), N_CELL - N_OLD - sum(1 for c in LY["cells"] if c.get("status") == "新增"),
        N_CELL, LC_LEN, N_AMR, N_ACR),
    "8. 车型不对口的几条，只能看量级：搬运 AMR 用的是辊道式、移载式的成交价（现行方案是托举式）；垂直输送机一条是挂牌价、一条是货架配套的提升机；托盘货架的高值是穿梭车货架。",
]
for i, t in enumerate(notes):
    x = sm.cell(row=o + 5 + i, column=1, value=t)
    x.font = f_b if i == 0 else f_n
    sm.merge_cells(start_row=o + 5 + i, start_column=1, end_row=o + 5 + i, end_column=6)
    x.alignment = wrap
    sm.row_dimensions[o + 5 + i].height = (15 * max(2, -(-len(t) // 62)) if i else 18)      # 一行约 62 个汉字

wb.calculation.fullCalcOnLoad = True
wb.active = 0
os.makedirs(os.path.dirname(OUT), exist_ok=True)
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print(OUT, "rows", n, "first", first, "last", last, "total row", tot)
