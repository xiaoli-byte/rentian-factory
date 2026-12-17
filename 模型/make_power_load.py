# -*- coding: utf-8 -*-
"""稔田厂区用电负荷测算 → 布局规划/稔田厂区用电负荷测算_YYYYMMDD.xlsx
起因（2026-11-16）：老板微信（11-14）「For the new factory can you calculate the electricity.. the plastic injection machine we need to buy 100% more
so about 8 extra 180ton plastic machines extra.. and production will need more than 30 robot arms as well」；生产经理统计了两栋各层的用电需求
（参考资料/用电需求_生产经理_20261116/26栋用电需求.xlsx、28栋用电需求.xlsx，原件来自微信）。
做法：需要系数法，规划阶段的估算，不是电气设计。
  · 生产经理表里的每一行原样读进来（设备、单台功率、数量），不改数；
  · 加上老板说的 8 台 180T 注塑机、30 台机械臂；8 台是在生产经理表「未来增量 5 台」之外另外再加的（2026-11-16 确认：「另外再加 8 台」）；
  · 生产经理表没有的（注塑辅机、空压和冷却水、智能仓储设备、空调、多数照明）按「参数」页的预留值算，全是我的假设，黄色格子可以改；
  · 需要系数、功率因数没有查到注塑机的权威取值（见 参考资料/research_fitout_electrical.md B3），只有经验范围；2026-11-16 起全表只取下限一档（「只保留低的」），全厂按 2500 kVA 配置。
2026-11-23「按 21 台重出」：注塑机台数跟现行布局走（21 台 = 清单 16 + 未来增量 5），扩产新增注塑机按布局里 status「扩产新增」的台数（现在 0），
  8 台只写进汇总说明和待确认（「如果还要买」的增量）；连廊输送线模式下 AMR 充电桩记 26栋 1F，另加连廊输送线一行。
  按楼层的设备清单（make_equipment_power_by_floor.py）exec 这个脚本写表之前的部分，两边是同一套数。
出表后用 Python 把同样的算法独立算一遍打印出来（这台机器没有 LibreOffice，公式没法重算）。
写表的措辞（2026-11-16「这个表格不要再有老板、生产经理来源等等这种」）：表里不写是谁提的、谁给的数，按设备性质分——
  车间设备清单（两份用电需求表原数）/ 扩产新增（8 台 180T、机械臂）/ 估算预留 / 仓储方案；改脚本时别再把人名、职位写进表格。
运行：python -X utf8 模型/make_power_load.py
"""
import datetime
import json
import math
import os
from floors_upper import upper_clean_area
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_DIR = os.path.join(ROOT, "参考资料", "用电需求_生产经理_20261116")
TODAY = datetime.date.today()
OUT = os.path.join(ROOT, "布局规划", "稔田厂区用电负荷测算_%s.xlsx" % TODAY.strftime("%Y%m%d"))
FONT = "微软雅黑"
f_n = Font(name=FONT, size=10)
f_b = Font(name=FONT, size=10, bold=True)
f_t = Font(name=FONT, size=14, bold=True)
f_s = Font(name=FONT, size=9, color="666666")
fill_h = PatternFill("solid", fgColor="E8EAED")
fill_in = PatternFill("solid", fgColor="FFF2B3")     # 可以改的参数
fill_sum = PatternFill("solid", fgColor="FDECEE")
fill_boss = PatternFill("solid", fgColor="E3F0FF")   # 老板新增
fill_asm = PatternFill("solid", fgColor="F3F4F6")    # 我预留的
thin = Side(style="thin", color="C9CCD1")
bd = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")
ctr = Alignment(horizontal="center", vertical="top", wrap_text=True)

# ---------------------------------------------------------------- 现行布局里的仓储设备数量
_g = {"json": json}
exec(open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), _g)
LY = _g["WMS"]
OHR = json.load(open(os.path.join(ROOT, "网页", "campus-src", "overhead_routes.json"), encoding="utf-8"))["floors"]
N_ACR_CHG, N_AMR_CHG, N_WS = len(LY["CHARGERS"]), len(LY["AMR_QUEUE"]), len(LY["WORKSTATIONS"])
CONV = round(LY["INBOUND"]["x1"] - LY["INBOUND"]["x0"], 1)

SRC_PM, SRC_BOSS, SRC_BOSS_AUX, SRC_WH, SRC_ASM = "车间设备清单", "扩产新增", "预留（扩产注塑机配套）", "仓储方案", "估算预留"

# ---------------------------------------------------------------- 分组和系数（低 / 高是经验范围，表里只用低的）
# (组号, 中文, English, Kx 低, Kx 高, cosφ, 取值说明)
GROUPS = [
    ("G01", "注塑机（现有和本批新增）", "Injection machines (existing and this batch)", 0.5, 0.7, 0.8,
     "没有查到注塑机的权威需要系数；0.5–0.7 是网上的经验说法（可信度低）。全电动机实际平均功率一般明显低于铭牌，要设计院按铭牌和负载曲线定"),
    ("G02", "注塑机未来增量", "Future machines (reserved)", 0.5, 0.7, 0.8, "同上"),
    ("G03", "扩产新增 180T 注塑机", "Expansion: extra 180 t machines", 0.5, 0.7, 0.8, "同上"),
    ("G04", "注塑辅机预留", "Auxiliaries allowance (dryers, mould-temperature controllers, loaders, take-out robots, vision)", 0.6, 0.75, 0.85,
     "电加热为主。手册转载表里电阻炉、烘箱 0.7（可信度低）"),
    ("G05", "注塑公用预留（空压机、冷却水）", "Utilities allowance (compressors, cooling water)", 0.75, 0.85, 0.8, "手册转载表：泵、压缩机 0.75–0.85，cosφ 0.8（可信度中低）"),
    ("G06", "组装生产设备", "Assembly equipment on 2F / 3F", 0.45, 0.6, 0.8, "小设备多、不同时满载；估算范围"),
    ("G07", "老化设备", "Burn-in equipment", 0.7, 0.85, 0.9, "长时间连续运行；估算范围"),
    ("G08", "实验室、办公、检验", "Laboratory, office, inspection", 0.6, 0.7, 0.85, "估算范围"),
    ("G09", "机械臂（扩产新增）", "Robot arms (expansion)", 0.4, 0.6, 0.8, "估算范围；型号定了按铭牌改"),
    ("G10", "智能仓储和物料输送", "Warehouse automation and conveying (current plan)", 0.6, 0.75, 0.85, "充电桩、输送线、垂直输送机、天车；估算范围"),
    ("G11", "照明", "Lighting", 0.85, 0.95, 0.9, "估算范围"),
    ("G12", "空调、通风预留", "HVAC allowance (not in the equipment lists)", 0.7, 0.8, 0.8, "手册转载表：空调、空压机组 0.75，cosφ 0.8（可信度低）"),
    ("G00", "不计入（见备注）", "Not counted (see remarks)", 0, 0, 1, "设备清单里被别的行代替的项目"),
]
GKEY = [g[0] for g in GROUPS]

# (键, 名称, 值低, 值高, 单位, 依据)
PARAMS = [
    ("AUX", "每台注塑机的辅机预留", 8, 12, "kW / 台", "设备清单只列了注塑机。干燥机、模温机、吸料机、粉碎机、取件机械手、视觉检测合在一起的预留，等《现有设备登记表》填了按实际改"),
    ("UTIL", "空压机、冷却水占注塑机装机功率的比例", 0.15, 0.25, "比例", "空压机、冷水机、冷却塔、水泵。设备清单里没有，等登记表"),
    ("ARM", "每台机械臂的功率", 1.5, 3.0, "kW / 台", "按 30 台计，型号未定。小型六轴 / 协作机械臂的铭牌功率大致在这个范围，型号定了按铭牌改"),
    ("COP", "空调能效（制冷量 ÷ 耗电）", 3.0, 3.0, "—", "以前查到的两款：格力 10 匹柜机 28 kW ÷ 9.9 kW = 2.8；科葳模块机 130 kW ÷ 40 kW = 3.25（参考资料/research_fitout_electrical.md A5-3）"),
    ("COOL_N", "冷负荷指标：普通车间、办公、实验室", 200, 300, "W / m²", "经验指标，不是设计值；要空调设计按人数、设备发热算"),
    ("COOL_C", "冷负荷指标：无尘车间（含新风、风机）", 450, 750, "W / m²", "十万级组装车间及配套更衣区，按经验指标估算，净化专项复核"),
    ("COOL_W", "冷负荷指标：28栋 1F 仓库（控温控湿）", 120, 180, "W / m²", "经验指标"),
    ("VENT", "26栋 1F 注塑车间通风降温的用电指标", 15, 30, "W / m²", "按负压风机、环保空调算（1.1 kW 一台管 100–150 m²，各一套）；注塑车间如果要做空调，这一项会大很多"),
    ("LPD", "照明功率密度（设备清单没列照明的楼层）", 6, 10, "W / m²", "GB 55015：一般机械加工 ≤ 10 W / m²（参考资料/research_fitout_electrical.md）"),
    ("KSUM", "同时系数", 0.9, 0.9, "—", "各组的最大负荷不会同时出现；常用 0.85–0.95，取 0.9"),
    ("PFC", "无功补偿后的功率因数", 0.92, 0.92, "—", "补偿目标取 0.92"),
    ("BETA", "变压器负荷率", 0.8, 0.8, "—", "没有查到官方取值；取 0.8（留两成余量）"),
    ("CAP", "规划配置的变压器容量（全厂合计）", 2500, 2500, "kVA", "2026-11-16 定按 2500 配置；分两台装时按 26栋、28栋各自的「变压器容量至少」往上靠标准规格，合计不超过这个数"),
]
PV = {p[0]: (p[2], p[3]) for p in PARAMS}


# ---------------------------------------------------------------- 读生产经理的两份表
def read_pm():
    """返回 [(楼栋, 楼层, 类别, 名称, 电压, 单台 kW, 数量, 备注)]，合并格往下填，不改任何数。"""
    out = []

    def num(v):                                                # 表里有几格数字存成了文本（如 28栋 1F 照明的 0.1），照数字读
        if isinstance(v, str):
            try:
                return float(v.strip())
            except ValueError:
                return v
        return v

    for fn, bld in (("26栋用电需求.xlsx", "26栋"), ("28栋用电需求.xlsx", "28栋")):
        wb = load_workbook(os.path.join(SRC_DIR, fn))
        for ws in wb:
            floor = ws.title.strip().replace(bld, "").replace("楼", "F")
            first = bld == "26栋" and floor == "1F"           # 注塑部那一页的列不一样：机台名称 | 吨位 | 电压 | 功率 | 数量 | 合计 | 备注
            cat = name = volt = None
            for r in range(3, ws.max_row + 1):
                a, b, c, d, e, g = (ws.cell(r, k).value for k in (1, 2, 3, 4, 5, 7))
                d, e = num(d), num(e)
                if isinstance(a, str) and a.strip().startswith("备注"):
                    continue
                if first:
                    volt = c or volt
                    if not isinstance(d, (int, float)) or not isinstance(e, (int, float)):
                        continue                              # 「总合计」那一行
                    a = (a or "").strip()
                    if a.startswith("未来增量"):
                        out.append((bld, floor, "未来增量", "未来增量（预留，没写吨位）", volt, d, e, g or ""))
                    elif "办公室" in a:
                        out.append((bld, floor, "办公检验空调", a, c, d, e, g or ""))
                    else:
                        out.append((bld, floor, "注塑机", "%s %s" % (a, (b or "").strip()), volt, d, e, g or ""))
                    continue
                cat = (a or cat or "").strip()
                name = (b or name or "").replace("\n", "").strip()
                volt = c or volt
                if not isinstance(d, (int, float)) or not isinstance(e, (int, float)):
                    continue
                out.append((bld, floor, cat, name, (c or "").strip(), d, e, g or ""))
    return out


def group_of(bld, floor, cat, name):
    if cat == "注塑机":
        return "G01"
    if cat == "未来增量":
        return "G02"
    if "照明" in name:
        return "G11"
    if "AGV" in name:
        return "G00"
    if cat == "品质老化":
        return "G07"
    if cat in ("办公检验空调", "实验室设备", "办公室", "IQC", "仓库"):
        return "G08"
    return "G06"


PM = read_pm()
# 和生产经理表里各页的合计对一下（我按原表逐行加出来的数），读错了就停
_tot = {}
for bld, floor, cat, name, volt, kw, qty, note in PM:
    _tot[(bld, floor)] = _tot.get((bld, floor), 0) + kw * qty
EXPECT = {("26栋", "1F"): 570.0, ("26栋", "2F"): 291.8, ("26栋", "3F"): 182.3, ("28栋", "1F"): 31.0, ("28栋", "2F"): 320.3, ("28栋", "3F"): 116.65}
for k, v in EXPECT.items():
    assert abs(_tot.get(k, 0) - v) < 1e-6, ("生产经理表读出来的合计对不上", k, _tot.get(k), v)
N_PM_MACH = sum(q for b, f, c, n, v, kw, q, nt in PM if c == "注塑机")          # 16
N_PM_FUT = sum(q for b, f, c, n, v, kw, q, nt in PM if c == "未来增量")         # 5
KW_180 = next(kw for b, f, c, n, v, kw, q, nt in PM if c == "注塑机" and "180T" in n)
# 2026-11-23「按 21 台重出」：扩产新增注塑机的台数改成从现行布局数（status「扩产新增」），现行布局 21 台 = 清单 16 + 未来增量 5，没有那 8 台 → 0。
# 11-16 / 11-17 版按 8 台算（共 29 台），那时布局里有 8 台「扩产新增」。机械臂 30 台照旧。
N_BOSS_MACH = sum(1 for c in LY["cells"] if c["status"] == "扩产新增")
N_BOSS_ARM = 30
N_BOSS_PLAN = 8                                    # 11-14 提的 8 台；现行布局没放时只写进说明，算「如果还要买」的增量
LC = bool(LY.get("LINK_CONV"))                     # 连廊改双层输送线（11-21）：AMR 只在 26栋 跑，充电桩在 26栋 东南角

# ---------------------------------------------------------------- 明细行
# 每行：dict(bld, floor, g, cat, name, volt, kw, qty, unit, lo, hi, src, note)；lo / hi = 装机功率的取法：
#   ("mul",)                     = 单台功率 × 数量
#   ("par", 键, 除数)            = 数量 × 参数（低 / 高）÷ 除数
#   ("cool", 键)                 = 面积 × 冷负荷指标 ÷ COP ÷ 1000
#   ("util", [行号…])            = 比例参数 × 这些行的装机功率之和
ROWS = []


def add(bld, floor, g, cat, name, volt, kw, qty, unit, how, src, note=""):
    ROWS.append(dict(bld=bld, floor=floor, g=g, cat=cat, name=name, volt=volt, kw=kw, qty=qty, unit=unit, how=how, src=src, note=note))


for bld, floor, cat, name, volt, kw, qty, note in PM:
    g = group_of(bld, floor, cat, name)
    n2 = note
    if g == "G00":
        n2 = ("不计入：清单按 5 台 AGV、每台 2 kW 列的；现行仓储方案是箱式机器人 %d 台、搬运 AMR %d 台、叉车机器人 1 台，用电在充电桩上，见下面「智能仓储」几行"
              % (LY["ACR_COUNT"], LY["AMR_COUNT"]))
    if name == "电洛铁" and kw == 1:
        n2 = (n2 + "；" if n2 else "") + "要核：别的楼层写的是 0.5 kW"
    if cat == "品质老化" and kw == 10 and "220" in (volt or ""):
        n2 = (n2 + "；" if n2 else "") + "要核：10 kW 写的是单相 220 V，26栋 2F 同样的设备写的是三相 380 V"
    add(bld, floor, g, cat, name, volt, kw, qty, "台", ("mul",), SRC_PM, n2)
IDX_MACH = [i for i, r in enumerate(ROWS) if r["g"] in ("G01", "G02")]

IDX_BOSS = []
if N_BOSS_MACH:
    add("26栋", "1F", "G03", "注塑机", "180T 注塑机（扩产新增）", "AC380V 三相", KW_180, N_BOSS_MACH, "台", ("mul",), SRC_BOSS,
        "单台功率按清单里 180T 的 %g kW；在未来增量 %d 台之外另加 %d 台" % (KW_180, N_PM_FUT, N_BOSS_MACH))
    IDX_BOSS = [len(ROWS) - 1]
add("26栋", "1F", "G04", "注塑辅机", "辅机预留：清单里的 %d 台注塑机（含未来增量 %d 台）" % (N_PM_MACH + N_PM_FUT, N_PM_FUT), "", None, N_PM_MACH + N_PM_FUT, "台",
    ("par", "AUX", 1), SRC_ASM, "清单里没有辅机")
if N_BOSS_MACH:
    add("26栋", "1F", "G04", "注塑辅机", "辅机预留：扩产新增的 %d 台" % N_BOSS_MACH, "", None, N_BOSS_MACH, "台", ("par", "AUX", 1), SRC_BOSS_AUX, "")
add("26栋", "楼顶", "G05", "注塑公用", "空压机、冷却水预留：清单里的注塑机", "", None, None, "项", ("util", IDX_MACH), SRC_ASM, "按 10-29 需求表，空压机和水塔放 26栋楼顶")
if N_BOSS_MACH:
    add("26栋", "楼顶", "G05", "注塑公用", "空压机、冷却水预留：扩产新增的 %d 台" % N_BOSS_MACH, "", None, None, "项", ("util", IDX_BOSS), SRC_BOSS_AUX, "")
# 扩产 8 台如果还要买（现行布局没放时）：装机、计算有功的增量，只写进说明
EX_INST = N_BOSS_PLAN * KW_180 * (1 + PV["UTIL"][0]) + N_BOSS_PLAN * PV["AUX"][0]
EX_DEM = N_BOSS_PLAN * KW_180 * (GROUPS[2][3] + PV["UTIL"][0] * GROUPS[4][3]) + N_BOSS_PLAN * PV["AUX"][0] * GROUPS[3][3]
EX_KVA = EX_DEM * PV["KSUM"][0] / PV["PFC"][0] / PV["BETA"][0]
for bld in ("26栋", "28栋"):
    add(bld, "2F / 3F", "G09", "机械臂", "机械臂（按 30 台），两栋各算一半", "", None, N_BOSS_ARM // 2, "台", ("par", "ARM", 1), SRC_BOSS,
        "型号和位置未定；超过 30 台的话每多 1 台按「参数」页的单台功率加")
# 智能仓储和物料输送（现行方案的数量；功率除注明外是假设，待厂家）
add("28栋", "1F", "G10", "智能仓储", "箱式仓储机器人充电桩", "", 3.5, N_ACR_CHG, "个", ("mul",), SRC_WH, "3.5 kW 是海柔 HRC-3000 充电桩的规格（四川职院成交公告）；A42 配哪一款待海柔确认")
if LC:
    add("26栋", "1F", "G10", "智能仓储", "搬运 AMR 充电桩", "", 3.5, N_AMR_CHG, "个", ("mul",), SRC_WH,
        "搬运 AMR %d 台只在 26栋 1F 跑，充电桩在 26栋 东南角；3.5 kW 同上（HRC-3000），A3-G 配哪一款待海柔确认" % LY["AMR_COUNT"])
else:
    add("28栋", "1F", "G10", "智能仓储", "搬运 AMR 充电桩", "", 3.5, N_AMR_CHG, "个", ("mul",), SRC_WH, "同上")
add("28栋", "1F", "G10", "智能仓储", "叉车机器人充电设备", "", 5.5, 1, "套", ("mul",), SRC_WH, "5.5 kW 是饶河电商仓成交公告里叉车充电桩的输入（220 V 25 A）；海康 F4U 的待厂家")
add("28栋", "1F", "G10", "智能仓储", "入库输送线（双层，上下各 %.1f m）和控制柜" % CONV, "", 3, 1, "项", ("mul",), SRC_WH, "假设，待厂家")
if LC:
    add("28栋", "1F", "G10", "智能仓储", "连廊双层辊道输送线（约 %.1f m）" % LY["LINK_CONV"]["len"], "", 3, 1, "项", ("mul",), SRC_WH,
        "假设（同入库输送线），待输送线厂家；从 26栋 北头对接台到 28栋 入库输送线，跨两栋，暂记在 28栋")
add("28栋", "1F", "G10", "智能仓储", "拣选 / 备料工作站（电脑、屏幕、光幕）", "", 0.5, N_WS, "台", ("mul",), SRC_WH, "假设")
add("28栋", "1F", "G10", "智能仓储", "RFID 读写器和出入库门", "", 1, 1, "项", ("mul",), SRC_WH, "假设；不含 26栋注塑机上的读写器（很小）")
add("28栋", "1F", "G10", "智能仓储", "服务器、UPS、网络", "", 5, 1, "项", ("mul",), SRC_WH, "假设")
for bld in ("26栋", "28栋"):
    add(bld, "1F–3F", "G10", "物料输送", "垂直输送机", "", 4, 1, "台", ("mul",), SRC_WH, "假设，待厂家")
    add(bld, "2F / 3F", "G10", "物料输送", "天车（空中输送小车）", "", 1, sum(1 for k in OHR if k.startswith(bld[:2])), "台", ("mul",), SRC_WH, "假设，待厂家")
# 照明：生产经理表没列的楼层按面积预留（28栋 1F、3F 表里已经有）
for bld, floor, area, what in (("26栋", "1F", 1130, "注塑车间"), ("26栋", "2F", 1113, "车间"), ("26栋", "3F", 1192, "车间"), ("28栋", "2F", 1192, "车间")):
    add(bld, floor, "G11", "照明", "照明预留：%s" % what, "", None, area, "m²", ("par", "LPD", 1000), SRC_ASM, "面积取自各层布局；清单这一层注明未含照明")
# 空调、通风：两份表都注明未含空调，按面积预留
add("26栋", "1F", "G12", "空调通风", "注塑车间通风降温（负压风机、环保空调）", "", None, 1130, "m²", ("par", "VENT", 1000), SRC_ASM,
    "清单里 1F 另有「办公室、检验室、空调 3 kW × 20」，已在上面按原数计入")
# 暂沿用两层各 1192 ㎡ 空调预留总面积，仅按现行平面重分净化和普通负荷。
clean26, clean28 = (round(upper_clean_area(k)) for k in ("26栋3F", "28栋2F"))
for bld, floor, area, key, what in (("26栋", "2F", 1113, "COOL_N", "普通车间（裁切、车缝、治疗垫 / 控制盒组装）"),
                                    ("26栋", "3F", clean26, "COOL_C", "无尘车间（十万级组装及更衣区）"), ("26栋", "3F", 1192 - clean26, "COOL_N", "包装车间、老化房等"),
                                    ("28栋", "1F", 1350, "COOL_W", "仓库（控温控湿 20–28 ℃）"),
                                    ("28栋", "2F", clean28, "COOL_C", "无尘车间（十万级组装及更衣区）"), ("28栋", "2F", 1192 - clean28, "COOL_N", "包装车间、老化房等"),
                                    ("28栋", "3F", 1113, "COOL_N", "办公、实验室、试产车间")):
    add(bld, floor, "G12", "空调通风", "空调预留：%s" % what, "", None, area, "m²", ("cool", key), SRC_ASM, "两处十万级组装车间含配套更衣区，各层按原预留总面积分区估算")

# ---------------------------------------------------------------- 写表
# 2026-11-16 起只出一档（「你的预留是不是太高了，只保留低的」）：需要系数和各项预留都取 GROUPS / PARAMS 里的下限，上限只写进参数页的说明。
wb = Workbook()
sm = wb.active
sm.title = "汇总"
ws = wb.create_sheet("明细")
wp = wb.create_sheet("参数")
wq = wb.create_sheet("待确认")


def rng_txt(lo, hi, unit=""):
    return "" if lo == hi else "经验范围 %g–%g%s，取下限" % (lo, hi, unit)


# ---- 参数页
wp["A1"] = "参数 / Parameters（黄色格子可以改，汇总会跟着变）"
wp["A1"].font = f_t
wp["A2"] = "需要系数 Kx、功率因数 cosφ 和各项预留都是规划阶段的取值，不是电气设计；注塑机的需要系数没有查到权威来源。有经验范围的都取下限。"
wp["A2"].font = f_s
for c, (h, w) in enumerate(zip(["组号", "分组 / Group", "Kx", "cosφ", "取值说明"], [10, 58, 9, 9, 90]), 1):
    x = wp.cell(4, c, h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
    wp.column_dimensions[CL(c)].width = w
GROW = {}
for i, (k, zh, en, lo, hi, pf, why) in enumerate(GROUPS):
    r = 5 + i
    GROW[k] = r
    note = "；".join(t for t in (rng_txt(lo, hi), why) if t)
    for c, v in enumerate([k, "%s / %s" % (zh, en), lo, pf, note], 1):
        x = wp.cell(r, c, v)
        x.font = f_n; x.border = bd; x.alignment = ctr if c in (1, 3, 4) else wrap
        if c in (3, 4) and k != "G00":
            x.fill = fill_in
G0, G1 = 5, 5 + len(GROUPS) - 1
PR0 = G1 + 3
for c, h in enumerate(["键", "预留和其它参数", "取值", "单位", "依据"], 1):
    x = wp.cell(PR0, c, h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
PROW = {}
for i, (k, name, lo, hi, unit, why) in enumerate(PARAMS):
    r = PR0 + 1 + i
    PROW[k] = r
    note = "；".join(t for t in (rng_txt(lo, hi, "" if unit in ("—", "比例") else " " + unit), why) if t)
    for c, v in enumerate([k, name, lo, unit, note], 1):
        x = wp.cell(r, c, v)
        x.font = f_n; x.border = bd; x.alignment = ctr if c in (1, 3, 4) else wrap
        if c == 3:
            x.fill = fill_in
wp.freeze_panes = "C5"
P = lambda key: "参数!$C$%d" % PROW[key]
KX = "INDEX(参数!$C$%d:$C$%d,MATCH($D{r},参数!$A$%d:$A$%d,0))" % (G0, G1, G0, G1)
PF = "INDEX(参数!$D$%d:$D$%d,MATCH($D{r},参数!$A$%d:$A$%d,0))" % (G0, G1, G0, G1)

# ---- 明细页：K 装机、L 计算有功、M 计算无功、N 口径
ws["A1"] = "用电明细 / Load list"
ws["A1"].font = f_t
ws["A2"] = ("白底 = 车间设备清单原数（%s）；蓝底 = 扩产新增；灰底 = 清单里没有、按「参数」页估算预留（取经验范围的下限）。"
            "装机功率 = 单台功率 × 数量（预留项按参数算）；计算有功 = 装机 × Kx；计算无功 = 计算有功 × tanφ。" % "26栋用电需求.xlsx、28栋用电需求.xlsx")
ws["A2"].font = f_s
ws.merge_cells("A2:O2")
ws.row_dimensions[2].height = 30
ws["A2"].alignment = wrap
H = ["序号", "楼栋", "楼层", "组号", "类别", "设备 / 项目", "电压", "单台功率 kW", "数量", "单位", "装机 kW", "计算有功 kW", "计算无功 kvar", "口径", "备注"]
Wd = [5, 7, 8, 6, 12, 40, 14, 10, 8, 6, 11, 12, 12, 20, 60]
HR = 4
for c, (h, w) in enumerate(zip(H, Wd), 1):
    x = ws.cell(HR, c, h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
    ws.column_dimensions[CL(c)].width = w
R0 = HR + 1
for i, row in enumerate(ROWS):
    row["r"] = R0 + i
R1 = R0 + len(ROWS) - 1
for i, row in enumerate(ROWS):
    r = row["r"]
    vals = [i + 1, row["bld"], row["floor"], row["g"], row["cat"], row["name"], row["volt"], row["kw"], row["qty"], row["unit"],
            None, None, None, row["src"], row["note"]]
    for c, v in enumerate(vals, 1):
        x = ws.cell(r, c, v)
        x.font = f_n; x.border = bd
        x.alignment = ctr if c in (1, 2, 3, 4, 9, 10) else wrap
        if row["src"] in (SRC_BOSS, SRC_BOSS_AUX):
            x.fill = fill_boss
        elif row["src"] != SRC_PM:
            x.fill = fill_asm
    how = row["how"]
    if how[0] == "mul":
        f_ = "=H%d*I%d" % (r, r)
    elif how[0] == "par":
        f_ = "=I%d*%s/%d" % (r, P(how[1]), how[2])
    elif how[0] == "cool":
        f_ = "=I%d*%s/%s/1000" % (r, P(how[1]), P("COP"))
    else:                                                      # util：比例 × 指定几行的装机功率
        rs = [ROWS[j]["r"] for j in how[1]]
        f_ = "=%s*%s" % (P("UTIL"), "SUM(K%d:K%d)" % (rs[0], rs[-1]) if rs == list(range(rs[0], rs[-1] + 1)) else "(" + "+".join("K%d" % q for q in rs) + ")")
    ws.cell(r, 11, f_)
    ws.cell(r, 12, "=K%d*%s" % (r, KX.format(r=r)))
    ws.cell(r, 13, "=L%d*TAN(ACOS(%s))" % (r, PF.format(r=r)))
    for c in (11, 12, 13):
        ws.cell(r, c).number_format = "#,##0.0"
    ws.cell(r, 8).number_format = "General"
    ws.cell(r, 9).number_format = "#,##0"
ws.freeze_panes = "G5"
RNG = lambda col: "明细!$%s$%d:$%s$%d" % (col, R0, col, R1)

# ---- 汇总页
sm["A1"] = "稔田厂区用电负荷测算 / Rentian site electrical load estimate"
sm["A1"].font = f_t
N_ALL = len(LY["cells"])
sm["A2"] = ("%s 出表。规划阶段的估算，不是电气设计：车间设备清单的功率原样采用（注塑机按现行布局 %d 台），加上扩产新增的%s 30 台机械臂，"
            "再加清单里没有的注塑辅机、空压和冷却水、智能仓储设备、空调、照明（按「参数」页估算预留）。需要系数和各项预留都取经验范围的下限。"
            "Planning-level estimate, not an electrical design; %d injection machines as in the current layout. Demand factors and allowances are taken at the low end of their usual ranges."
            % (TODAY.isoformat(), N_ALL, " %d 台 180T 注塑机和" % N_BOSS_MACH if N_BOSS_MACH else "", N_ALL))
sm["A2"].font = f_s
sm.merge_cells("A2:H2")
sm.row_dimensions[2].height = 58
sm["A2"].alignment = wrap
hdr = ["组号", "分组 / Group", "装机 kW\nInstalled", "Kx", "cosφ", "计算有功 kW\nDemand", "计算无功 kvar", "其中 26栋\n计算有功 kW"]
for c, (h, w) in enumerate(zip(hdr, [7, 62, 12, 7, 7, 13, 12, 46]), 1):
    x = sm.cell(4, c, h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
    sm.column_dimensions[CL(c)].width = w
sm.row_dimensions[4].height = 44
for i, (k, zh, en, lo, hi, pf, why) in enumerate(GROUPS[:-1]):
    r = 5 + i
    sm.cell(r, 1, k)
    sm.cell(r, 2, "%s / %s" % (zh, en))
    for c, col in ((3, "K"), (6, "L"), (7, "M")):
        sm.cell(r, c, '=SUMIFS(%s,%s,"%s")' % (RNG(col), RNG("D"), k))
    sm.cell(r, 4, "=参数!$C$%d" % GROW[k]); sm.cell(r, 5, "=参数!$D$%d" % GROW[k])
    sm.cell(r, 8, '=SUMIFS(%s,%s,"%s",%s,"26栋")' % (RNG("L"), RNG("D"), k, RNG("B")))
S0, S1 = 5, 5 + len(GROUPS) - 2
TR = S1 + 1
sm.cell(TR, 2, "合计 / Total")
for c in (3, 6, 7, 8):
    sm.cell(TR, c, "=SUM(%s%d:%s%d)" % (CL(c), S0, CL(c), S1))
for r in range(S0, TR + 1):
    for c in range(1, 9):
        x = sm.cell(r, c)
        x.border = bd; x.font = f_b if r == TR else f_n
        x.alignment = wrap if c == 2 else Alignment(vertical="top", horizontal="center" if c in (1, 4, 5) else None)
        if r == TR:
            x.fill = fill_sum
        elif sm.cell(r, 1).value in ("G03", "G09"):
            x.fill = fill_boss
        elif sm.cell(r, 1).value in ("G04", "G05", "G10", "G12"):
            x.fill = fill_asm
    for c in (3, 6, 7, 8):
        sm.cell(r, c).number_format = "#,##0"
    for c in (4, 5):
        sm.cell(r, c).number_format = "0.00"

# 变压器容量：全厂 C 列、26栋 F 列、28栋 G 列、说明 H 列
B0 = TR + 2
sm.cell(B0, 1, "变压器容量怎么来 / Transformer sizing").font = f_b
for c, h in enumerate(["", "项目 / Item", "全厂\nSite", "", "", "26栋", "28栋", "说明"], 1):
    x = sm.cell(B0 + 1, c, h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
sm.row_dimensions[B0 + 1].height = 32
bP, bQ, bPk, bQk, bSn, bPF, bS, bT, bR, bM = (B0 + 2 + k for k in range(10))
bld_sum = lambda col, b: 'SUMIFS(%s,%s,"%s")' % (RNG(col), RNG("B"), b)
COLS = ("C", "F", "G")
items = [
    (bP, "各组计算有功之和 kW / Sum of demand", ["=F%d" % TR, "=" + bld_sum("L", "26栋"), "=" + bld_sum("L", "28栋")], "上表合计；按楼栋分开是按设备所在的楼"),
    (bQ, "各组计算无功之和 kvar", ["=G%d" % TR, "=" + bld_sum("M", "26栋"), "=" + bld_sum("M", "28栋")], ""),
    (bPk, "乘同时系数后的有功 kW / Coincident demand", ["=%s%d*%s" % (c, bP, P("KSUM")) for c in COLS], "同时系数见「参数」页"),
    (bQk, "乘同时系数后的无功 kvar", ["=%s%d*%s" % (c, bQ, P("KSUM")) for c in COLS], ""),
    (bSn, "补偿前视在功率 kVA", ["=SQRT(%s%d^2+%s%d^2)" % (c, bPk, c, bQk) for c in COLS], ""),
    (bPF, "补偿前功率因数", ["=IF(%s%d>0,%s%d/%s%d,\"\")" % (c, bSn, c, bPk, c, bSn) for c in COLS], "低于补偿目标，要装无功补偿柜"),
    (bS, "补偿后视在功率 kVA / Apparent power after compensation", ["=%s%d/%s" % (c, bPk, P("PFC")) for c in COLS], "有功 ÷ 补偿后的功率因数"),
    (bT, "变压器容量至少 kVA / Transformer capacity needed", ["=%s%d/%s" % (c, bS, P("BETA")) for c in COLS], "÷ 负荷率；再往上靠标准规格（800 / 1000 / 1250 / 1600 / 2000 / 2500 kVA）"),
]
for r, name, fs, note in items:
    sm.cell(r, 2, name)
    for col, v in zip(COLS, fs):
        sm.cell(r, ord(col) - 64, v).number_format = "0.00" if r == bPF else "#,##0"
    sm.cell(r, 8, note)
    for c in range(1, 9):
        x = sm.cell(r, c)
        x.border = bd; x.font = f_b if r == bT else f_n
        x.alignment = wrap if c in (2, 8) else Alignment(vertical="top")
        if r == bT:
            x.fill = fill_sum

# 按配置容量（参数 CAP，2026-11-16 定全厂 2500 kVA）：全厂负荷率、按 80% 负荷率还能再加多少
for r, name, f_, fmt, note in (
        (bR, "按配置容量的负荷率 / Load ratio on the planned capacity", "=C%d/%s" % (bS, P("CAP")), "0%",
         "补偿后视在功率 ÷ 配置容量（参数页 CAP，现按 2500 kVA）；规划上不超过 80%"),
        (bM, "按 80% 负荷率还能再加的容量 kVA / Spare capacity at 80% loading", "=%s*%s-C%d" % (P("CAP"), P("BETA"), bS), "#,##0",
         "配置容量 × 负荷率 − 补偿后视在功率；留给以后加设备，以及这张表没算进来的用电")):
    sm.cell(r, 2, name)
    sm.cell(r, 3, f_).number_format = fmt
    sm.cell(r, 8, note)
    for c in range(1, 9):
        x = sm.cell(r, c)
        x.border = bd; x.font = f_b; x.fill = fill_sum
        x.alignment = wrap if c in (2, 8) else Alignment(vertical="top")

# 按类别分
C0 = bM + 2
sm.cell(C0, 1, "按类别分 / By category").font = f_b
for c, h in enumerate(["", "类别 / Category", "装机 kW", "", "", "计算有功 kW", "折合变压器容量 kVA", "说明"], 1):
    x = sm.cell(C0 + 1, c, h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
sm.row_dimensions[C0 + 1].height = 32
src_rows = [(SRC_PM, "车间设备清单原数 / Department equipment lists as given", "不含空调、多数照明、注塑辅机")]
if N_BOSS_MACH:
    src_rows += [(SRC_BOSS, "扩产新增：%d 台 180T 注塑机 + %d 台机械臂 / Expansion: %d machines + %d robot arms" % (N_BOSS_MACH, N_BOSS_ARM, N_BOSS_MACH, N_BOSS_ARM), ""),
                 (SRC_BOSS_AUX, "扩产注塑机配套的辅机、空压、冷却水（预留）/ Auxiliaries and utilities for the %d extra machines" % N_BOSS_MACH, "估算，取下限")]
else:
    src_rows += [(SRC_BOSS, "扩产新增：%d 台机械臂 / Expansion: %d robot arms" % (N_BOSS_ARM, N_BOSS_ARM), "型号、位置未定，单台功率估算")]
src_rows += [
    (SRC_WH, "智能仓储和物料输送 / Warehouse automation", "按现行方案的数量"),
    (SRC_ASM, "其余预留：辅机、空压冷却水、照明、空调 / Other allowances incl. HVAC", "估算，取下限；空调占大头"),
]
for i, (src, label, note) in enumerate(src_rows):
    r = C0 + 2 + i
    sm.cell(r, 2, label)
    for c, col in ((3, "K"), (6, "L")):
        sm.cell(r, c, '=SUMIFS(%s,%s,"%s",%s,"<>G00")' % (RNG(col), RNG("N"), src, RNG("D"))).number_format = "#,##0"
    sm.cell(r, 7, "=F%d*%s/%s/%s" % (r, P("KSUM"), P("PFC"), P("BETA"))).number_format = "#,##0"
    sm.cell(r, 8, note)
    for c in range(1, 9):
        x = sm.cell(r, c)
        x.border = bd; x.font = f_n
        x.alignment = wrap if c in (2, 8) else Alignment(vertical="top")
        if src in (SRC_BOSS, SRC_BOSS_AUX):
            x.fill = fill_boss
N0 = C0 + 2 + len(src_rows) + 1
notes = [
    "怎么看 / How to read:",
    "1. 「变压器容量至少」那一行是结论：全厂、26栋、28栋各自要多大。需要系数和各项预留都取经验范围的下限，是偏省的算法；实际负荷可能更高，真实值要电气设计按铭牌和负载曲线定。",
    "2. 两份车间设备清单都注明「未含空调」，多数楼层也没含照明；注塑那一页只列了注塑机，没有干燥机、模温机、空压机、冷水机这些辅机。这几项都是按「参数」页估算预留的（灰底），其中空调最大，也最没把握。",
    ("3. 扩产新增的 %d 台 180T 是在未来增量 %d 台之外另加的，注塑机一共 %d + %d + %d = %d 台。"
     % (N_BOSS_MACH, N_PM_FUT, N_PM_MACH, N_PM_FUT, N_BOSS_MACH, N_PM_MACH + N_PM_FUT + N_BOSS_MACH) if N_BOSS_MACH else
     "3. 注塑机按现行布局 %d 台（清单 %d 台 + 未来增量 %d 台）。11-16 / 11-17 版另算了扩产新增 %d 台 180T（共 %d 台），现行布局没有这 %d 台，这一版不算；"
     "如果还要买，装机再加约 %.0f kW（含辅机、空压冷却水），计算有功约 %.0f kW，折合变压器约 %.0f kVA，在下面「还能再加的容量」之内，但车间里要另找位置。"
     % (N_ALL, N_PM_MACH, N_PM_FUT, N_BOSS_PLAN, N_ALL + N_BOSS_PLAN, N_BOSS_PLAN, EX_INST, EX_DEM, EX_KVA)),
    "4. 现有变压器多大还不知道（两栋电房里的铭牌要看一下），所以这张表只算了需要多少，没法说要不要增容、增多少。",
    "5. 没算进来的：货梯、消防水泵和排烟风机、宿舍楼、室外照明、电动车充电。",
    "6. 数值在出表时用同样的算法另算过一遍。黄色格子改了以后，以 Excel 打开后的数为准。",
    "7. 「Power list 逐台用电」页是逐台清单（英文为主）：%d 台注塑机一台一行，" % N_ALL + "其余设备每种一行，带额定功率和合计；它的合计和这一页的装机合计是同一个数。",
    "8. 全厂按 2500 kVA 配置（2026-11-16 定），负荷率和余量见上表。分两台装的话，26栋、28栋按上表各自的「变压器容量至少」往上靠标准规格，合计不要超过 2500。",
]
for i, t in enumerate(notes):
    x = sm.cell(N0 + i, 1, t)
    x.font = f_b if i == 0 else f_n
    sm.merge_cells(start_row=N0 + i, start_column=1, end_row=N0 + i, end_column=8)
    x.alignment = wrap
    sm.row_dimensions[N0 + i].height = 18 if i == 0 else 15 * max(1, -(-len(t) // 95)) + 3
sm.freeze_panes = "C5"


# ---- 待确认页
wq["A1"] = "要确认的事 / Open questions"
wq["A1"].font = f_t
for c, (h, w) in enumerate(zip(["序号", "事项", "现在怎么算的", "负责部门"], [6, 46, 80, 16]), 1):
    x = wq.cell(3, c, h)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
    wq.column_dimensions[CL(c)].width = w
QS = [
    ("30 多台机械臂是什么类型、放哪几层、每台多大功率", "按 30 台、每台 1.5 kW（经验范围 1.5–3 kW 的下限）、两栋各一半算。", "生产部"),
    ("注塑辅机和公用设备的台数、功率：干燥机、模温机、吸料机、粉碎机、取件机械手、空压机、冷水机、冷却塔、水泵",
     "设备清单里没有。按每台注塑机 8 kW 辅机、空压和冷却水按注塑机装机的 15% 预留（都是经验范围的下限）。请填《现有设备登记表（生产部填写）》。", "注塑部、设备"),
    ("空调：十万级车间净化负荷及冷源容量，注塑车间做不做空调", "两份表都注明未含空调。按面积和经验指标的下限预留，是全表最大、最没把握的一项；取下限，实际可能更高。", "生产部、品质部"),
    ("两栋电房里现有变压器的容量，是不是独立计量", "不知道，所以只算了需要多少，没算要不要增容。", "行政 / 厂务、房东"),
    ("设备清单里要核的几个数","① 28栋 2F 电洛铁写 1 kW × 40，别的楼层是 0.5 kW；② 28栋 2F 老化设备 10 kW × 4 写单相 220 V，26栋 2F 同样的设备写三相 380 V；"
     "③ 28栋 1F「自动AGV 2 kW × 5」没有采用，按现行仓储方案的充电桩算；④ 表头单位写的是 KW/H，这里都当 kW。", "生产部"),
    ("注塑机 %d 台时的搬运和仓储能力" % N_ALL,
     "现行方案：26栋 1F 两排 %d 台，搬运 AMR %d 台%s、箱式仓储机器人 %d 台。仿真按每台每小时约 5 箱、下游用料跟着产量走，不缺空箱，"
     "但仓储机器人几乎没有空闲，没有余量。台数再加，充电桩用电跟着加（这张表里 AMR %d 个、仓储机器人 %d 个充电桩）。"
     % (N_ALL, LY["AMR_COUNT"], "（连廊改输送线，只在 26栋 跑）" if LC else "", LY["ACR_COUNT"], N_AMR_CHG, N_ACR_CHG), "仓库"),
] + ([] if N_BOSS_MACH else [
    ("扩产新增的 %d 台 180T 注塑机还买不买" % N_BOSS_PLAN,
     "现行布局 %d 台、两排已排满，没有这 %d 台，这一版不算。要买的话装机约 +%.0f kW、折合变压器约 +%.0f kVA，并且车间里要另找位置。"
     % (N_ALL, N_BOSS_PLAN, EX_INST, EX_KVA), "生产部、注塑部"),
]) + [
    ("没算进来的用电", "货梯、消防水泵和排烟风机、宿舍楼、室外照明、电动车充电。", "行政 / 厂务"),
    ("变压器选大了每月要多交固定电费", "深圳工商业 101–3000 kVA：按变压器容量 22 元 / kVA·月，或按最大需量 46 元 / kW·月，二选一（2026 年 9 月执行，参考资料/research_fitout_electrical.md B4）；"
     "3001 kVA 以上是另一档。", "财务、电气设计"),
]
for i, (a, b, c) in enumerate(QS):
    r = 4 + i
    for col, v in enumerate([i + 1, a, b, c], 1):
        x = wq.cell(r, col, v)
        x.font = f_n; x.border = bd; x.alignment = ctr if col in (1, 4) else wrap

# ---- 逐台用电清单（英文为主）：老板 11-14 晚又说「Thanks we need to add each machine the wattage that it uses」（11-16 转来）
# 29 台注塑机一台一行（编号、状态取自现行布局，功率取生产经理表里同吨位的数）；其余设备照生产经理表每种一行；
# 老板要加的和我预留的放在后面，合计用公式，预留项直接引用「明细」页的格子，所以和「汇总」页是同一套数。
EN_NAME = {
    "多头电脑绣花机": "Multi-head computerized embroidery machine", "CO₂双头激光切割机": "CO₂ dual-head laser cutter", "四柱液压裁断机": "Four-column hydraulic die-cutting press",
    "电脑花样机": "Computerized pattern sewing machine", "液压裁断机": "Hydraulic die-cutting press", "电脑平车": "Computerized lockstitch sewing machine",
    "高周波熔接机": "High-frequency welding machine", "在线检重称": "In-line checkweigher", "全自动切角包膜机": "Automatic corner-cut film wrapping machine",
    "全自动包膜机": "Automatic film wrapping machine", "热缩炉": "Shrink tunnel", "紫外镭雕机": "UV laser marking machine", "流水线": "Assembly conveyor line",
    "等离子清洗设备（电晕机）": "Plasma cleaner (corona treater)", "三轴自动点胶机": "3-axis automatic glue dispenser", "三轴自动螺丝机": "3-axis automatic screwdriving machine",
    "电洛铁": "Soldering iron", "超声波机": "Ultrasonic welder", "高精密调压充磁机": "High-precision magnetizer", "冰水机": "Chiller", "X光检测设备": "X-ray inspection machine",
    "排废机": "Waste-stripping machine", "老化设备": "Burn-in equipment", "丝印机": "Screen printer", "抽真空机": "Vacuum machine", "排气扇": "Exhaust fan",
    "电脑": "Computers", "自动AGV": "AGVs (as listed)", "照明": "Lighting", "来料检设备": "Incoming-inspection equipment",
    "五轴落地式点胶机": "5-axis floor-standing glue dispenser", "视觉流水线式点胶机": "Vision in-line glue dispenser", "UV炉": "UV curing oven",
    "自动等离子清洗设备": "Automatic plasma cleaner", "插拔试验机": "Insertion / extraction tester", "按键寿命试验机": "Key life tester", "面罩疲劳试验机": "Mask fatigue tester",
    "中性盐雾试验机": "Neutral salt-spray tester", "IPX3-X6淋雨试验箱": "IPX3–X6 rain test chamber", "单臂跌落试验机": "Single-arm drop tester",
    "电脑拉力试验机": "Computerized tensile tester", "密封试验机": "Seal tester", "摇摆试验机": "Swing tester", "可程式恒温恒湿箱": "Programmable temperature / humidity chamber",
    "辐照度成像仪": "Irradiance imager", "模拟运输振动台": "Transport vibration table", "鼓风干燥箱（高温箱）": "Forced-air drying oven", "低温恒温槽": "Low-temperature bath",
    "PE样品室": "PE sample room", "办公室、检验室、空调": "Offices, inspection room, air-conditioning (injection dept.)",
    "箱式仓储机器人充电桩": "Chargers for tote-handling robots (ACR)", "搬运 AMR 充电桩": "Chargers for transfer AMRs", "叉车机器人充电设备": "Charger for the forklift robot",
    "拣选 / 备料工作站（电脑、屏幕、光幕）": "Picking / kitting workstations", "RFID 读写器和出入库门": "RFID readers and portals", "服务器、UPS、网络": "Servers, UPS, network",
    "垂直输送机": "Vertical conveyor", "天车（空中输送小车）": "Overhead tote carrier",
}
EN_BRAND = {"住友": "Sumitomo", "日精": "Nissei", "震雄": "Chen Hsong", "百赞立式": "Baizan (vertical)", "预留": "To be decided", "新购": "To be decided"}
EN_STATUS = {"现有": "existing", "新增": "new, this batch", "未来增量": "future, reserved", "扩产新增": "extra 180 t machine (expansion)"}   # 键是布局数据里的状态（11-16 起「老板新增」改名「扩产新增」）
EN_ROW = {"上排": "east row", "下排": "middle row", "第三排": "west row"}
B_PM, B_BOSS, B_ARM, B_ASM, B_SKIP = "Department equipment lists", "Expansion: 8 extra machines", "Robot arms (power estimated)", "Allowance (estimated)", "Not counted"


def en_volt(v):
    return (v or "").replace("三相", "3-phase").replace("单相", "1-phase").replace("，", ", ").strip()


def en_name(row):
    nm = row["name"]
    if nm in EN_NAME:
        return EN_NAME[nm]
    for k, v in (("入库输送线", "Inbound conveyor (two decks) and control cabinet"), ("连廊双层辊道输送线", "Two-deck roller conveyor through the link between the buildings"),("辅机预留：清单", "Auxiliaries for the %d machines in the equipment lists (dryers, mould-temperature controllers, loaders, take-out robots, vision)" % (N_PM_MACH + N_PM_FUT)),
                 ("辅机预留：扩产", "Auxiliaries for the 8 extra machines"), ("空压机、冷却水预留：清单", "Compressors and cooling water for the machines in the equipment lists"),
                 ("空压机、冷却水预留：扩产", "Compressors and cooling water for the 8 extra machines"), ("机械臂", "Robot arms (30 planned; model not chosen)"),
                 ("照明预留", "Lighting allowance (floor not covered by the equipment lists)"), ("注塑车间通风降温", "Injection hall ventilation and spot cooling"),
                 ("空调预留：无尘车间", "Air-conditioning allowance: cleanroom"), ("空调预留：仓库", "Air-conditioning allowance: warehouse (temperature / humidity control)"),
                 ("空调预留", "Air-conditioning allowance")):
        if nm.startswith(k):
            return v
    return nm


# 注塑机功率：生产经理表里同品牌同吨位的数；未来增量、老板另加的按 180T
PM_KW = {}
for b_, f_, c_, n_, v_, kw_, q_, nt_ in PM:
    if c_ == "注塑机":
        PM_KW[(n_.split(" ")[0][:2], n_.split(" ")[-1])] = kw_
KW_FUT = next(kw_ for b_, f_, c_, n_, v_, kw_, q_, nt_ in PM if c_ == "未来增量")
MACH = []
for c in LY["cells"]:
    kw = KW_FUT if c["status"] == "未来增量" else KW_180 if c["status"] == "扩产新增" else PM_KW[(c["brand"][:2], c["ton"])]
    MACH.append((c["id"], c["brand"], c["ton"], c["status"], c["row"], kw))
assert len(MACH) == N_PM_MACH + N_PM_FUT + N_BOSS_MACH, len(MACH)
assert abs(sum(m[5] for m in MACH) - (sum(kw_ * q_ for b_, f_, c_, n_, v_, kw_, q_, nt_ in PM if c_ in ("注塑机", "未来增量")) + N_BOSS_MACH * KW_180)) < 1e-6   # 逐台加起来 = 生产经理表的注塑机 + 未来增量 + 老板 8 台

wl = wb.create_sheet("Power list 逐台用电", 1)
wl["A1"] = "Rentian site · power by machine / 稔田厂区逐台用电清单"
wl["A1"].font = f_t
wl["A2"] = ("Rated (nameplate) power in kW; 1 kW = 1,000 W. White rows = figures from the department equipment lists (2026-11-16); the %d injection machines are listed one by one "
            "(IDs from the current layout). Blue = expansion (%s). Grey = not in the equipment lists: estimated allowances at the low end of their usual ranges, "
            "to be replaced by real data. 白底 = 车间设备清单的数；蓝底 = 扩产新增；灰底 = 估算预留（取下限）。"
            % (N_ALL, "%d extra 180 t machines, robot arms" % N_BOSS_MACH if N_BOSS_MACH else
               "robot arms; the %d extra 180 t machines discussed earlier are not in the current layout and not counted" % N_BOSS_PLAN))
wl["A2"].font = f_s
wl.merge_cells("A2:L2")
wl.row_dimensions[2].height = 44
wl["A2"].alignment = wrap
LH = ["No.", "Building", "Floor", "Machine / equipment", "设备（中文）", "Machine ID · status", "Voltage", "Rated power per unit (kW)", "Qty", "Total (kW)", "Basis", "Remark"]
LW = [5, 9, 8, 46, 26, 34, 16, 14, 7, 12, 30, 44]
T0 = 4                                              # 合计表
LHR = 12                                            # 清单表头
for c_, (h_, w_) in enumerate(zip(LH, LW), 1):
    x = wl.cell(LHR, c_, h_)
    x.font = f_b; x.fill = fill_h; x.alignment = ctr; x.border = bd
    wl.column_dimensions[CL(c_)].width = w_
wl.row_dimensions[LHR].height = 46
LROWS = []      # (bld, floor, en, zh, idstatus, volt, unit, qty, total, basis, remark, fill)
for mid, br, ton, stt, rw, kw in MACH:
    LROWS.append(("Bldg 26", "1F", "Injection moulding machine, %s %s" % (EN_BRAND.get(br, br), ton.replace("T", " t")), "注塑机 %s %s" % (br, ton),
                  "%s · %s · %s" % (mid, EN_ROW.get(rw, rw), EN_STATUS.get(stt, stt)), "AC 380 V, 3-phase", kw, 1, "mul",
                  B_BOSS if stt == "扩产新增" else B_PM, "" if stt in ("现有", "新增") else ("Tonnage not stated; 25 kW as for 180 t" if stt == "未来增量" else "Power as for the listed 180 t machines"),
                  fill_boss if stt == "扩产新增" else None))
NOTE_EN = {"未来增1台": "1 more planned", "含包装": "incl. packaging", "试产": "pilot run", "60人办公": "60 office staff"}
for row in ROWS:
    if row["g"] in ("G01", "G02", "G03"):
        continue                                    # 注塑机已经逐台列了
    bld = row["bld"].replace("26栋", "Bldg 26").replace("28栋", "Bldg 28")
    fl = row["floor"].replace("楼顶", "Roof")
    rem = NOTE_EN.get(row["note"], "")
    if row["src"] == SRC_PM:
        if row["g"] == "G00":
            LROWS.append((bld, fl, en_name(row), row["name"], "", en_volt(row["volt"]), row["kw"], row["qty"], 0, B_SKIP,
                          "Replaced by the robot chargers of the current warehouse plan (listed below)", fill_asm))
            continue
        if "要核" in row["note"]:
            rem = ("To check: 0.5 kW on the other floors" if row["name"] == "电洛铁" else "To check: listed as 1-phase 220 V; 3-phase 380 V on Bldg 26 2F")
        LROWS.append((bld, fl, en_name(row), row["name"], "", en_volt(row["volt"]), row["kw"], row["qty"], "mul", B_PM, rem, None))
    else:
        arm = row["g"] == "G09"
        unit = (PV["ARM"][0] if arm else PV["AUX"][0] if row["how"][:2] == ("par", "AUX") else row["kw"])
        LROWS.append((bld, fl, en_name(row), row["name"], "", en_volt(row["volt"]), unit, row["qty"] if row["unit"] != "m²" else None, ("ref", row["r"]),
                      B_ARM if arm else B_ASM,
                      ("Floor area %s m² × allowance" % format(row["qty"], ",") if row["unit"] == "m²" else "Power per unit is an estimate (low end)" if arm or row["src"] != SRC_WH else "Quantities from the current warehouse plan; power assumed unless a vendor figure exists"),
                      fill_boss if arm else fill_asm))
L0 = LHR + 1
for i, (bld, fl, en_, zh_, ids, volt, unit, qty, tot_, basis, rem, fl_) in enumerate(LROWS):
    r = L0 + i
    for c_, v_ in enumerate([i + 1, bld, fl, en_, zh_, ids, volt, unit, qty, None, basis, rem], 1):
        x = wl.cell(r, c_, v_)
        x.font = f_n; x.border = bd
        x.alignment = ctr if c_ in (1, 2, 3, 8, 9) else wrap
        if fl_ is not None:
            x.fill = fl_
    x = wl.cell(r, 10)
    x.value = ("=H%d*I%d" % (r, r) if tot_ == "mul" else "=明细!K%d" % tot_[1] if isinstance(tot_, tuple) else tot_)
    x.number_format = "#,##0.0"
    wl.cell(r, 8).number_format = "General"
L1 = L0 + len(LROWS) - 1
LR = lambda col: "$%s$%d:$%s$%d" % (col, L0, col, L1)
for c_, h_ in enumerate(["", "", "", "Totals / 合计", "", "", "", "", "", "Total (kW)", "", ""], 1):
    x = wl.cell(T0, c_, h_)
    x.font = f_b; x.fill = fill_h; x.border = bd; x.alignment = ctr
tot_rows = ([(B_PM, "Department equipment lists (incl. %d future machines) / 车间设备清单" % N_PM_FUT)]
            + ([(B_BOSS, "Expansion: %d extra 180 t machines / 扩产新增 %d 台 180T" % (N_BOSS_MACH, N_BOSS_MACH))] if N_BOSS_MACH else [])
            + [(B_ARM, "Robot arms (30), power per arm estimated / 机械臂 30 台"),
               (B_ASM, "Allowances not in the equipment lists: auxiliaries, compressors, warehouse robots, lighting, air-conditioning / 估算预留")])
for i, (basis, label) in enumerate(tot_rows):
    r = T0 + 1 + i
    wl.cell(r, 4, label)
    wl.merge_cells(start_row=r, start_column=4, end_row=r, end_column=9)
    wl.cell(r, 10, '=SUMIFS(%s,%s,"%s")' % (LR("J"), LR("K"), basis)).number_format = "#,##0"
    for c_ in range(1, 13):
        x = wl.cell(r, c_); x.border = bd; x.font = f_n; x.alignment = wrap if c_ == 4 else Alignment(vertical="top")
        if basis in (B_BOSS, B_ARM):
            x.fill = fill_boss
        elif basis == B_ASM:
            x.fill = fill_asm
TG = T0 + 1 + len(tot_rows)
wl.cell(TG, 4, "Total installed power / 装机功率合计（= 汇总页的装机合计）")
wl.merge_cells(start_row=TG, start_column=4, end_row=TG, end_column=9)
wl.cell(TG, 10, "=SUM(J%d:J%d)" % (T0 + 1, TG - 1)).number_format = "#,##0"
for c_ in range(1, 13):
    x = wl.cell(TG, c_); x.border = bd; x.font = f_b; x.fill = fill_sum
wl.cell(TG + 1, 4, "Installed power is the sum of nameplates, not the load on the transformer: machines do not all run at full power together. "
                   "The transformer size is worked out on sheet 汇总 (row「变压器容量至少」); the site is planned at 2,500 kVA in total.").font = f_s
wl.merge_cells(start_row=TG + 1, start_column=4, end_row=TG + 1, end_column=12)
wl.freeze_panes = wl.cell(L0, 5)

# 打印 / 出 PDF：横向、按页宽缩放，表头每页重复，页脚页码（PDF 由 Excel 打开后导出）
from openpyxl.worksheet.page import PageMargins
from openpyxl.worksheet.properties import PageSetupProperties
for sh, paper in ((sm, 9), (wl, 8), (ws, 8), (wp, 9), (wq, 9)):          # 9 = A4，8 = A3
    sh.page_setup.orientation = "landscape"
    sh.page_setup.paperSize = paper
    sh.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    sh.page_setup.fitToWidth = 1
    sh.page_setup.fitToHeight = 0
    sh.print_options.horizontalCentered = True
    sh.page_margins = PageMargins(left=0.4, right=0.4, top=0.5, bottom=0.6)
    sh.oddFooter.center.text = "稔田厂区用电负荷测算 · &A · 第 &P / &N 页"
ws.print_title_rows = "4:4"
wl.print_title_rows = "12:12"
wq.print_title_rows = "3:3"

wb.calculation.fullCalcOnLoad = True
wb.active = 0
_lock = os.path.join(os.path.dirname(OUT), "~$" + os.path.basename(OUT))
if os.path.exists(_lock):                           # Excel 正开着同名文件：另存一份带时间的，不去覆盖
    OUT = OUT[:-5] + "_%s.xlsx" % datetime.datetime.now().strftime("%H%M")
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)

# ---------------------------------------------------------------- 独立核算（不走 Excel 公式，只算下限这一档）
GK = {g[0]: (g[3], g[5]) for g in GROUPS}


def pe(row):
    how = row["how"]
    if how[0] == "mul":
        return row["kw"] * row["qty"]
    if how[0] == "par":
        return row["qty"] * PV[how[1]][0] / how[2]
    if how[0] == "cool":
        return row["qty"] * PV[how[1]][0] / PV["COP"][0] / 1000
    return PV["UTIL"][0] * sum(pe(ROWS[j]) for j in how[1])


def tot(f=lambda r: True):
    p = q = e = 0.0
    for r in ROWS:
        if r["g"] == "G00" or not f(r):
            continue
        a = pe(r)
        kx, pf = GK[r["g"]]
        pj = a * kx
        e += a; p += pj; q += pj * math.tan(math.acos(pf))
    return e, p, q


def trafo(p):
    return p * PV["KSUM"][0] / PV["PFC"][0] / PV["BETA"][0]


print(OUT)
print("车间设备清单：%d 行，装机 %.2f kW（不含 AGV 那一行 %.2f）；注塑机 %d 台 + 未来 %d 台" % (
    len(PM), sum(kw * q for b, f, c, n, v, kw, q, nt in PM), tot(lambda r: r["src"] == SRC_PM)[0], N_PM_MACH, N_PM_FUT))
for k, zh, *_ in GROUPS[:-1]:
    a = tot(lambda r: r["g"] == k)
    print("  %s %-18s 装机 %7.1f  计算有功 %7.1f" % (k, zh[:16], a[0], a[1]))
for label, f in (("全厂", lambda r: True), ("26栋", lambda r: r["bld"] == "26栋"), ("28栋", lambda r: r["bld"] == "28栋")):
    a = tot(f)
    print("%s：装机 %.0f kW；计算有功 %.0f kW；补偿前 cosφ %.2f；补偿后视在 %.0f kVA；变压器至少 %.0f kVA" % (
        label, a[0], a[1], a[1] / math.hypot(a[1], a[2]), a[1] * PV["KSUM"][0] / PV["PFC"][0], trafo(a[1])))
for src in (SRC_PM, SRC_BOSS, SRC_BOSS_AUX, SRC_WH, SRC_ASM):
    a = tot(lambda r: r["src"] == src)
    print("  口径 %-16s 装机 %7.1f  计算有功 %7.1f  折合变压器 %6.0f kVA" % (src, a[0], a[1], trafo(a[1])))
a = tot(lambda r: r["g"] != "G12")
print("不含空调预留：计算有功 %.0f kW；变压器至少 %.0f kVA" % (a[1], trafo(a[1])))
