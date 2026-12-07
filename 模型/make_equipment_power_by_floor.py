# -*- coding: utf-8 -*-
"""稔田厂区 设备清单及用电（按楼栋楼层）（2026-11-23：「给我注塑部设备的清单，以及用电」→「全部楼层的都需要，按楼栋楼层给一个清单」）。
数从哪来（不写死）：
  · 明细行、参数、需要系数：exec 模型/make_power_load.py 写表之前的部分（两份车间设备清单逐行原样读、仓储设备、照明空调预留），
    只把扩产新增注塑机 8 → 0：现行布局是 21 台（16 + 未来增量 5），没有那 8 台；机械臂 30 台照旧（位置未定）。
  · 26栋 1F 注塑机：按现行布局逐台（_wms_layout_data.py cells），功率取清单同品牌同吨位；断言和清单台数、合计一致。
  · 连廊输送线模式（LINK_CONV）下 AMR 充电桩在 26栋 东南角，从 28栋 1F 挪到 26栋 1F；另加连廊输送线一行。
  · 天车按 overhead_routes.json 分到各自楼层。
  · 不带功率的设备（单机自动化、中央供料、模具区、机器人本体）也列上，用电含在别的行或不用电，备注里写明。
装机 = 单台（或指标）× 数量、计算有功 = 装机 × Kx、各层小计、汇总页都是公式（汇总用 SUMIFS 按楼栋、楼层、来源取明细）。
出：布局规划/稔田厂区设备清单及用电（按楼栋楼层）_<日期>.xlsx
用法：python -X utf8 模型/make_equipment_power_by_floor.py
"""
import datetime
import json
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PL_PATH = os.path.join(HERE, "make_power_load.py")
TODAY = datetime.date.today()
OUT = os.path.join(ROOT, "布局规划", "稔田厂区设备清单及用电（按楼栋楼层）_%s.xlsx" % TODAY.strftime("%Y%m%d"))
LAYOUT_VER = "2026-11-21c"

# ---------------------------------------------------------------- 取全厂测算的明细行
src = open(PL_PATH, encoding="utf-8").read()
cut = src.index("# ---------------------------------------------------------------- 写表")
PL = {"__file__": PL_PATH, "__name__": "make_power_load_rows"}
exec(src[:cut], PL)            # 11-23 起 make_power_load.py 自己按布局数扩产注塑机（现在 0）、AMR 充电桩按连廊方式分楼、带连廊输送线一行
assert PL["N_BOSS_MACH"] == 0, "布局里有「扩产新增」注塑机了：这个脚本还没处理它们的逐台行和辅机行，要补"
ROWS, PV, LY, OHR = PL["ROWS"], PL["PV"], PL["LY"], PL["OHR"]
KX = {g[0]: g[3] for g in PL["GROUPS"]}            # 下限
SRC_PM, SRC_BOSS, SRC_WH, SRC_ASM = PL["SRC_PM"], PL["SRC_BOSS"], PL["SRC_WH"], PL["SRC_ASM"]
P = {k: v[0] for k, v in PV.items()}
LC = bool(LY.get("LINK_CONV"))

# ---------------------------------------------------------------- 26栋 1F 注塑机逐台
cells = LY["cells"]
N = len(cells)
mach_rows = [r for r in ROWS if r["g"] == "G01"]
fut_row = next(r for r in ROWS if r["g"] == "G02")
KW = {}
for r in mach_rows:
    brand, ton = r["name"].rsplit(" ", 1)
    KW[(brand.replace("(立式机）", "立式"), ton)] = (r["kw"], r["qty"])
cnt = {}
for c in cells:
    if c["status"] != "未来增量":
        k = (c["brand"], c["ton"])
        assert k in KW, "布局里的 %s %s 在设备清单里找不到" % k
        cnt[k] = cnt.get(k, 0) + 1
assert all(cnt.get(k, 0) == q for k, (kw, q) in KW.items()), ("布局台数和清单对不上", cnt)
assert sum(1 for c in cells if c["status"] == "未来增量") == fut_row["qty"]
ROWNAME = {"上排": "东排", "下排": "中排"}

ROOMS26 = {r["name"]: r for r in LY["ROOMS26"]}
RAW = LY["RAW26"]
N_RACK = len(ROOMS26["模仓"].get("racks", []))

# ---------------------------------------------------------------- 统一成输出行
# 每行 dict：bld, floor, cat, name, spec, volt, unit_kw（None = 不计功率）, qty（数或公式占位）, unit, g（Kx 组）, src, note, kind
OUTROWS = []


def o(bld, floor, cat, name, spec="", volt="", unit_kw=None, qty=None, unit="台", g=None, src="", note="", fmt=None, util=False):
    OUTROWS.append(dict(bld=bld, floor=floor, cat=cat, name=name, spec=spec, volt=volt, unit_kw=unit_kw, qty=qty, unit=unit,
                        g=g, src=src, note=note, fmt=fmt, util=util))


def conv(r, floor=None, name=None, note=None):
    """全厂测算的一行 → 输出行（单台功率或单位指标 × 数量）"""
    how = r["how"]
    kw, fmt, extra = r["kw"], None, ""
    if how[0] == "par":
        kw = P[how[1]] / how[2]
        if how[2] != 1:
            fmt = "0.000"
            extra = "%g W/㎡" % P[how[1]]
        else:
            extra = "%g kW / 台" % P[how[1]]
    elif how[0] == "cool":
        kw = P[how[1]] / P["COP"] / 1000
        fmt = "0.0000"
        extra = "冷负荷 %g W/㎡ ÷ 空调能效 %g" % (P[how[1]], P["COP"])
    n = note if note is not None else r["note"]
    if extra and r["src"] != SRC_PM:
        n = "按 %s（经验范围下限）" % extra + ("；" + n if n else "")
    if r["g"] == "G00":
        o(r["bld"], floor or r["floor"], r["cat"], name or r["name"], "", r["volt"] or "", None, r["qty"], r["unit"], None, r["src"],
          "%g kW × %g，%s" % (r["kw"], r["qty"], n))
        return
    o(r["bld"], floor or r["floor"], r["cat"], name or r["name"], "", r["volt"] or "", kw, r["qty"], r["unit"], r["g"], r["src"], n, fmt=fmt)


SPAN = "跨楼层"
used = set()


def take(pred):
    out = [r for i, r in enumerate(ROWS) if i not in used and pred(r)]
    for i, r in enumerate(ROWS):
        if pred(r):
            used.add(i)
    return out


# ---- 26栋 1F
for c in cells:
    fut = c["status"] == "未来增量"
    kw = fut_row["kw"] if fut else KW[(c["brand"], c["ton"])][0]
    spec = "%s，吨位未定（按 %s 留机位）" % (c["id"], c["ton"]) if fut else "%s，%s %s" % (c["id"], c["brand"], c["ton"])
    note = "%s，%s；机身 %s" % (ROWNAME.get(c["row"], c["row"]), c["status"], c["size"])
    if fut:
        note += "；清单没写吨位，功率按清单「未来增量」行的单台数"
    o("26栋", "1F", "注塑机", "注塑机", spec, "AC380V 三相", kw, 1, "台", "G01", SRC_PM, note)
take(lambda r: r["g"] in ("G01", "G02"))                              # 已逐台列
for name, spec, note in (("取件机械手", "三轴或五轴伺服", "现有为主，只给缺的机台补"),
                         ("输送带", "落料点到装箱，约 1.5–5 m", "现有能用的利旧"),
                         ("视觉检测工位", "逐模检测", ""),
                         ("不良品剔除装置", "气动推杆或翻板", ""),
                         ("自动计数换箱装置（含 RFID 读写器）", "满箱推到缓存架", ""),
                         ("满箱缓存架", "放 2 个周转箱", "不用电")):
    o("26栋", "1F", "注塑单机自动化", name, spec, "", None, N, "个" if "架" in name else "套", None, "","每台注塑机一套；" + (note + "；" if note and note != "不用电" else "") +
      ("不用电" if note == "不用电" else "用电含在「辅机预留」"))
for r in take(lambda r: r["bld"] == "26栋" and r["floor"] == "1F" and r["g"] == "G04"):
    conv(r, name="注塑辅机预留（干燥机、模温机、吸料机、粉碎机、取件机械手、视觉检测）",
         note="清单里只列了注塑机；实际台数和铭牌功率填《现有设备登记表（生产部填写）》后按实改")
for name, q, unit in (("干燥桶", len(RAW.get("dryers", [])), "台"), ("除湿干燥机", 1, "台"), ("真空泵（吸料风机）", len(RAW.get("pumps", [])), "台"),
                      ("分配站、输料管", 1, "套"), ("原料托盘位", len(RAW.get("pallets", [])), "托")):
    o("26栋", "1F", "中央供料", name, "" if "托盘" in name else "型号待供料系统厂家", "", None, q, unit, None, "",
      "原料 / 中央供料区（东墙边约 80 ㎡），数量是布局示意；" + ("不用电" if "托盘" in name else "用电含在「辅机预留」"))
o("26栋", "1F", "模具区", "模具架", "每格约 2.0 × 1.0 m", "", None, N_RACK, "格", None, "", "模仓，开放式；不用电；层数、承重按模具清单定")
for name, note in (("钳工台", ""), ("工具柜", "不用电"), ("模具清洗机", "功率待注塑部提供，没算"), ("模具保养台", "")):
    o("26栋", "1F", "模具区", name, "", "", None, 1, "台", None, "", "模具保养维修（开放式）" + ("；" + note if note else ""))
def amr_robot(bld, fl):
    o(bld, fl, "智能仓储", "搬运 AMR", "海柔 A3-G 托举式", "", None, LY["AMR_COUNT"], "台", None, SRC_WH,
      ("只在 26栋 1F 跑；" if LC else "") + "用电在充电桩上")


for r in take(lambda r: r["bld"] == "26栋" and r["floor"] == "1F"):
    if r["name"] == "搬运 AMR 充电桩":
        amr_robot("26栋", "1F")
    conv(r)

for fl in ("2F", "3F"):
    for r in take(lambda r: r["bld"] == "26栋" and r["floor"] == fl):
        conv(r)
    oh = OHR.get("26-%s" % fl)
    if oh is not None:
        o("26栋", fl, "物料输送", "天车（空中输送小车）", "示意，路线待厂家设计", "", 1, 1, "台", "G10", SRC_WH, "1 kW 是假设，待厂家")
for r in take(lambda r: r["bld"] == "26栋" and r["floor"] == "楼顶"):
    conv(r, name="空压机、冷干机、冷水机 / 冷却塔、水泵（预留）",
         note="按注塑机装机的 %g%%（经验范围下限）；数量列 = 26栋 1F 注塑机装机 kW；放 26栋 楼顶" % (P["UTIL"] * 100))
    OUTROWS[-1]["util"] = True
    OUTROWS[-1]["unit_kw"] = P["UTIL"]
    OUTROWS[-1]["fmt"] = "0%"
    OUTROWS[-1]["unit"] = "× kW"
for r in take(lambda r: r["bld"] == "26栋" and r["floor"] == "1F–3F"):
    conv(r, floor=SPAN, note="1F 到 3F；" + r["note"])
take(lambda r: r["bld"] == "26栋" and r["name"].startswith("天车"))
for r in take(lambda r: r["bld"] == "26栋" and r["floor"] == "2F / 3F"):
    conv(r, floor=SPAN, note="2F / 3F，位置未定；" + r["note"])

# ---- 28栋
o("28栋", "1F", "智能仓储", "箱式仓储机器人（ACR）", "海柔 A42", "", None, LY["ACR_COUNT"], "台", None, SRC_WH, "用电在充电桩上")
o("28栋", "1F", "智能仓储", "叉车机器人", "海康 F4U-1000", "", None, 1, "台", None, SRC_WH, "用电在充电设备上")
for r in take(lambda r: r["bld"] == "28栋" and r["floor"] == "1F"):
    if r["name"] == "搬运 AMR 充电桩":
        amr_robot("28栋", "1F")
    conv(r)
for fl in ("2F", "3F"):
    for r in take(lambda r: r["bld"] == "28栋" and r["floor"] == fl):
        conv(r)
    if OHR.get("28-%s" % fl) is not None:
        o("28栋", fl, "物料输送", "天车（空中输送小车）", "示意，路线待厂家设计", "", 1, 1, "台", "G10", SRC_WH, "1 kW 是假设，待厂家")
for r in take(lambda r: r["bld"] == "28栋" and r["floor"] == "1F–3F"):
    conv(r, floor=SPAN, note="1F 到 3F；" + r["note"])
take(lambda r: r["bld"] == "28栋" and r["name"].startswith("天车"))
for r in take(lambda r: r["bld"] == "28栋" and r["floor"] == "2F / 3F"):
    conv(r, floor=SPAN, note="2F / 3F，位置未定；" + r["note"])

left = [ROWS[i] for i in range(len(ROWS)) if i not in used]
assert not left, ("还有没放进清单的行", [(r["bld"], r["floor"], r["name"]) for r in left])

# 天车数量核对（全厂测算是每栋一行）
assert sum(1 for r in OUTROWS if r["name"].startswith("天车")) == len(OHR)

FLOORS = [("26栋", "1F", "注塑车间（注塑部）"), ("26栋", "2F", "裁切、车缝、治疗垫 / 控制盒组装，老化"), ("26栋", "3F", "塑胶包胶类组装（无尘）、包装"),
          ("26栋", "楼顶", "注塑用空压机、冷却水"), ("26栋", SPAN, "垂直输送机、机械臂（位置未定）"),
          ("28栋", "1F", "仓库（智能仓储）、IQC"), ("28栋", "2F", "面膜组装（无尘）、包装、老化"), ("28栋", "3F", "办公、实验室、试产"),
          ("28栋", SPAN, "垂直输送机、机械臂（位置未定）")]
assert {(r["bld"], r["floor"]) for r in OUTROWS} <= {(b, f) for b, f, _ in FLOORS}

# ---------------------------------------------------------------- 排水（2026-11-27 加）
# 每行判一次：(要 / 待确认 / 不用, 说明, 找谁确认)。按设备类型的一般做法判断，清单没有型号，「待确认」要看实际型号。
# 规则按顺序取第一条命中的；没命中的行报错，免得新设备悄悄落成「不用」。
_COND = "空调冷凝水"
DRAIN_RULES = [
    (lambda r: "冷却塔" in r["name"], "要",
     "冷却塔排污、溢流（还要接补水）；空压机、冷干机、储气罐的冷凝水含油，先过油水分离器再排；冷水机、水泵检修时放空。楼顶要留排水点", "厂务、设备"),
    (lambda r: r["cat"] == "注塑机", "要", "冷却水接楼顶闭式循环，平时不排；换模、检修时放水漏水，机台边要有地漏或排水沟", "注塑部"),
    (lambda r: "注塑辅机预留" in r["name"], "待确认", "水式模温机检修放水（用注塑机旁的地漏）；冷冻式除湿干燥有冷凝水；粉碎机、吸料机、机械手不用", "注塑部"),
    (lambda r: r["name"] == "除湿干燥机", "待确认", "转轮式不用；冷冻式有冷凝水", "供料系统厂家"),
    (lambda r: r["name"] == "模具清洗机", "待确认", "水洗、超声波清洗排含油废水，要先隔油；干冰清洗不用", "注塑部"),
    (lambda r: "环保空调" in r["name"], "要", "环保空调（蒸发式冷风机）排污水，还要接补水；负压风机不用", "厂务"),
    (lambda r: r["cat"] == "空调通风" and "无尘" in r["name"], "要", "净化空调机组冷凝水，排水管要带水封", "厂务"),
    (lambda r: r["cat"] == "空调通风" or r["name"] == "办公室、检验室、空调", "要", _COND, "厂务"),
    (lambda r: r["name"] == "冰水机", "待确认", "风冷式只有少量冷凝水；水冷式还要接冷却水", "生产部"),
    (lambda r: r["name"] == "超声波机", "待确认", "超声波焊接不用水；如果是超声波清洗机就要排水", "生产部"),
    (lambda r: "淋雨试验箱" in r["name"], "要", "试验用水，排水量最大，要设地漏，还要接给水", "品质部"),
    (lambda r: "盐雾" in r["name"], "要", "盐雾废液含盐，要单独收集，不接雨水管", "品质部"),
    (lambda r: "恒温恒湿箱" in r["name"], "要", "加湿用水和冷凝水，水量小；接给水或用自带水箱", "品质部"),
    (lambda r: r["name"] == "密封试验机", "待确认", "浸水检漏要排水；气密检测不用", "品质部"),
    (lambda r: r["name"] == "低温恒温槽", "待确认", "风冷式不用；水冷式要接冷却水", "品质部"),
]
DRY_CATS = {"注塑单机自动化", "中央供料", "模具区", "智能仓储", "物料输送", "机械臂", "照明", "仓库", "IQC", "办公室", "品质老化"}
DRY_NAMES = {"多头电脑绣花机", "CO₂双头激光切割机", "四柱液压裁断机", "电脑花样机", "液压裁断机", "电脑平车", "高周波熔接机", "在线检重称",
             "全自动切角包膜机", "全自动包膜机", "热缩炉", "紫外镭雕机", "流水线", "等离子清洗设备（电晕机）", "三轴自动点胶机", "三轴自动螺丝机",
             "电洛铁", "高精密调压充磁机", "X光检测设备", "排废机", "丝印机", "抽真空机", "排气扇", "五轴落地式点胶机", "视觉流水线式点胶机",
             "UV炉", "自动等离子清洗设备", "插拔试验机", "按键寿命试验机", "面罩疲劳试验机", "单臂跌落试验机", "电脑拉力试验机", "摇摆试验机",
             "辐照度成像仪", "模拟运输振动台", "鼓风干燥箱（高温箱）"}
for r in OUTROWS:
    hit = next((x for x in DRAIN_RULES if x[0](r)), None)
    if hit:
        r["drain"], r["drain_note"], r["drain_who"] = hit[1:]
    else:
        assert r["cat"] in DRY_CATS or r["name"] in DRY_NAMES, ("排水没判的设备", r["bld"], r["floor"], r["name"])
        r["drain"], r["drain_note"], r["drain_who"] = "不用", "", ""
# 清单外、同样要排水的地方（只进「排水」页）
DRAIN_EXTRA = [
    ("各栋各层", "卫生间、茶水间", "要", "生活污水", "厂务"),
    ("26栋 3F、28栋 2F", "无尘车间更衣室洗手池", "要", "洗手废水；无尘区内地漏要用密封地漏", "厂务"),
    ("28栋 3F", "实验室洗手盆", "要", "洗手废水", "厂务"),
    ("28栋 化学品仓", "围堰或收集沟", "要", "泄漏的化学品收集起来按危废处理，不接市政管网", "厂务、品质部"),
]

# ---------------------------------------------------------------- 样式
FONT = "微软雅黑"
f_n, f_b, f_t = Font(name=FONT, size=10), Font(name=FONT, size=10, bold=True), Font(name=FONT, size=14, bold=True)
f_s, f_g = Font(name=FONT, size=9, color="666666"), Font(name=FONT, size=10, color="808080")
fill_h, fill_cat = PatternFill("solid", fgColor="E8EAED"), PatternFill("solid", fgColor="DDE3EA")
fill_est, fill_boss, fill_wh = PatternFill("solid", fgColor="EDEDED"), PatternFill("solid", fgColor="E3F0FF"), PatternFill("solid", fgColor="EAF5EA")
fill_sub, fill_sum = PatternFill("solid", fgColor="F6F7F8"), PatternFill("solid", fgColor="FDECEE")
thin = Side(style="thin", color="C8CCD0")
BD = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="top")
CEN = Alignment(horizontal="center", vertical="top", wrap_text=True)
RGT = Alignment(horizontal="right", vertical="top")
FILL_OF = {SRC_ASM: fill_est, SRC_BOSS: fill_boss, SRC_WH: fill_wh}

# ---------------------------------------------------------------- 明细
wb = Workbook()
sm = wb.active
sm.title = "汇总"
ws = wb.create_sheet("明细")
HEAD = ["序号", "楼栋", "楼层", "类别", "设备", "编号 / 规格", "电压", "单台功率 kW\n（或单位指标）", "数量", "单位", "装机功率 kW", "需要系数 Kx", "计算有功 kW", "来源", "备注", "排水", "排水说明", "排水找谁确认"]
WID = [5, 7, 8, 11, 26, 26, 13, 12, 10, 7, 11, 8, 11, 12, 54, 8, 40, 12]
fill_dr = {"要": PatternFill("solid", fgColor="DCEBFA"), "待确认": PatternFill("solid", fgColor="FFF2CC")}
NC = len(HEAD)
ws["A1"] = "稔田厂区 设备清单及用电（按楼栋楼层）· 明细"
ws["A1"].font = f_t
ws["A2"] = ("白底 = 车间设备清单原数（26栋 / 28栋用电需求.xlsx），26栋 1F 注塑机按现行布局（版本 %s）逐台列；灰底 = 清单里没有、按经验范围下限估算的预留；"
            "绿底 = 仓储方案；蓝底 = 扩产新增（机械臂，位置未定）；灰字 = 不单独计功率的设备。装机 = 单台 × 数量，计算有功 = 装机 × Kx。规划估算，不是电气设计。"
            "最后三列是排水：浅蓝 = 要排水，浅黄 = 看型号待确认，按设备类型的一般做法判断；只列要排水的见「排水」页。%s 出表。"
            % (LAYOUT_VER, TODAY.strftime("%Y-%m-%d")))
ws["A2"].font, ws["A2"].alignment = f_s, WRAP
ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=NC)
ws.row_dimensions[2].height = 30
for i, (h, w) in enumerate(zip(HEAD, WID), 1):
    x = ws.cell(4, i, h)
    x.font, x.fill, x.alignment, x.border = f_b, fill_h, CEN, BD
    ws.column_dimensions[get_column_letter(i)].width = w
ws.row_dimensions[4].height = 32
ws.freeze_panes = "A5"
ws.auto_filter.ref = "A4:%s4" % get_column_letter(NC)

row, seq = 5, 0
SUBROW = {}
machine_rows = []
util_cells = []
for bld, fl, use in FLOORS:
    rows = [r for r in OUTROWS if r["bld"] == bld and r["floor"] == fl]
    if not rows:
        continue
    x = ws.cell(row, 1, "%s %s · %s" % (bld, fl, use))
    for c in range(1, NC + 1):
        ws.cell(row, c).fill, ws.cell(row, c).border = fill_cat, BD
    x.font = f_b
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=NC)
    row += 1
    first = row
    for r in rows:
        seq += 1
        powered = r["unit_kw"] is not None
        kx = KX.get(r["g"]) if powered else None
        vals = [seq, r["bld"], r["floor"], r["cat"], r["name"], r["spec"], r["volt"], r["unit_kw"], r["qty"], r["unit"], None, kx, None, r["src"], r["note"],
                r["drain"], r["drain_note"], r["drain_who"]]
        for i, v in enumerate(vals, 1):
            c = ws.cell(row, i, v)
            c.font = f_n if powered else f_g
            c.border = BD
            c.alignment = CEN if i in (1, 2, 3, 9, 10, 12, 16) else WRAP
            if powered and r["src"] in FILL_OF and i <= 15:
                c.fill = FILL_OF[r["src"]]
            if i >= 16:
                c.font = f_n if r["drain"] != "不用" else f_g
                if r["drain"] in fill_dr:
                    c.fill = fill_dr[r["drain"]]
        if powered:
            ws.cell(row, 11, "=H%d*I%d" % (row, row))
            ws.cell(row, 13, "=K%d*L%d" % (row, row))
            for c in (11, 13):
                ws.cell(row, c).number_format, ws.cell(row, c).alignment = "#,##0.00", RGT
            if r["fmt"]:
                ws.cell(row, 8).number_format = r["fmt"]
            if r["cat"] == "注塑机":
                machine_rows.append(row)
            if r["util"]:
                util_cells.append(row)
        row += 1
    ws.cell(row, 5, "%s %s 小计" % (bld, fl)).font = f_b
    ws.cell(row, 11, "=SUM(K%d:K%d)" % (first, row - 1))
    ws.cell(row, 13, "=SUM(M%d:M%d)" % (first, row - 1))
    for c in range(1, NC + 1):
        x = ws.cell(row, c)
        x.fill, x.border = fill_sub, BD
        if c in (11, 13):
            x.font, x.number_format, x.alignment = f_b, "#,##0.00", RGT
    SUBROW[(bld, fl)] = row
    row += 2
LAST = row - 1
# 空压冷却水的「数量」= 26栋 1F 注塑机装机之和
assert len(util_cells) == 1 and machine_rows == list(range(machine_rows[0], machine_rows[-1] + 1))
ws.cell(util_cells[0], 9, "=SUM(K%d:K%d)" % (machine_rows[0], machine_rows[-1]))
ws.cell(util_cells[0], 9).number_format = "#,##0"
ws.page_setup.orientation, ws.page_setup.paperSize = "landscape", ws.PAPERSIZE_A3
ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_title_rows = "4:4"

# ---------------------------------------------------------------- 汇总
SH = ["楼栋", "楼层", "用途", "装机功率 kW", "其中\n车间设备清单", "其中\n估算预留", "其中\n仓储方案", "其中\n扩产新增", "计算有功 kW", "设备行数"]
SW = [8, 9, 36, 12, 12, 12, 12, 12, 12, 9]
sm["A1"] = "稔田厂区 设备清单及用电（按楼栋楼层）· 汇总"
sm["A1"].font = f_t
sm["A2"] = ("现行布局（版本 %s）：26栋 1F 注塑机 %d 台（现有、新增 16 台 + 未来增量 5 台），没有《用电负荷测算_20261117》里的扩产新增 8 台；"
            "机械臂 30 台照旧计入（位置未定）。需要系数、预留都取经验范围下限。逐项见「明细」页，口径见「说明」页。%s 出表。"
            % (LAYOUT_VER, N, TODAY.strftime("%Y-%m-%d")))
sm["A2"].font, sm["A2"].alignment = f_s, WRAP
sm.merge_cells("A2:J2")
sm.row_dimensions[2].height = 44
for i, (h, w) in enumerate(zip(SH, SW), 1):
    x = sm.cell(4, i, h)
    x.font, x.fill, x.alignment, x.border = f_b, fill_h, CEN, BD
    sm.column_dimensions[get_column_letter(i)].width = w
sm.row_dimensions[4].height = 32
D = "明细!"
rng = lambda col: "%s$%s$5:$%s$%d" % (D, col, col, LAST)
srow = 5
BTOT = {}
for bld in ("26栋", "28栋"):
    first = srow
    for b, fl, use in FLOORS:
        if b != bld or (b, fl) not in SUBROW:
            continue
        vals = [bld, fl, use]
        for i, v in enumerate(vals, 1):
            sm.cell(srow, i, v)
        crit = '%s,"%s",%s,"%s"' % (rng("B"), bld, rng("C"), fl)
        sm.cell(srow, 4, "=%sK%d" % (D, SUBROW[(bld, fl)]))
        for col, s in zip((5, 6, 7, 8), (SRC_PM, SRC_ASM, SRC_WH, SRC_BOSS)):
            sm.cell(srow, col, '=SUMIFS(%s,%s,%s,"%s")' % (rng("K"), crit, rng("N"), s))
        sm.cell(srow, 9, "=%sM%d" % (D, SUBROW[(bld, fl)]))
        sm.cell(srow, 10, "=COUNTIFS(%s)" % crit)
        for c in range(1, 11):
            x = sm.cell(srow, c)
            x.font, x.border = f_n, BD
            x.alignment = RGT if c >= 4 else WRAP
            if 4 <= c <= 9:
                x.number_format = "#,##0.0"
        srow += 1
    sm.cell(srow, 1, bld)
    sm.cell(srow, 3, "%s 合计" % bld)
    for c in range(4, 11):
        L = get_column_letter(c)
        sm.cell(srow, c, "=SUM(%s%d:%s%d)" % (L, first, L, srow - 1))
    for c in range(1, 11):
        x = sm.cell(srow, c)
        x.font, x.fill, x.border = f_b, fill_sub, BD
        if c >= 4:
            x.number_format, x.alignment = ("#,##0.0" if c < 10 else "0"), RGT
    BTOT[bld] = srow
    srow += 1
sm.cell(srow, 3, "全厂合计")
for c in range(4, 11):
    L = get_column_letter(c)
    sm.cell(srow, c, "=%s%d+%s%d" % (L, BTOT["26栋"], L, BTOT["28栋"]))
for c in range(1, 11):
    x = sm.cell(srow, c)
    x.font, x.fill, x.border = f_b, fill_sum, BD
    if c >= 4:
        x.number_format, x.alignment = ("#,##0.0" if c < 10 else "0"), RGT
TOTAL = srow
srow += 2

# 变压器容量（和全厂测算同一算法：计算有功 × 同时系数 ÷ 补偿后功率因数 ÷ 负荷率）
sm.cell(srow, 1, "变压器容量怎么来（和《稔田厂区用电负荷测算》同一算法）").font = f_b
srow += 1
for i, h in enumerate(["", "", "项目", "26栋", "28栋", "全厂", "说明"], 1):
    x = sm.cell(srow, i, h)
    x.font, x.fill, x.border, x.alignment = f_b, fill_h, BD, CEN
sm.merge_cells(start_row=srow, start_column=7, end_row=srow, end_column=10)
srow += 1
T0 = srow
steps = [("计算有功合计 kW", "=I{b}", "上表"),
         ("乘同时系数后 kW", "={c}{p}*%g" % P["KSUM"], "同时系数 %g：各类设备的最大负荷不会同时出现" % P["KSUM"]),
         ("补偿后视在功率 kVA", "={c}{p}/%g" % P["PFC"], "有功 ÷ 补偿后的功率因数 %g" % P["PFC"]),
         ("变压器容量至少 kVA", "={c}{p}/%g" % P["BETA"], "÷ 负荷率 %g（留两成余量），再往上靠标准规格（800 / 1000 / 1250 / 1600 / 2000 / 2500 kVA）" % P["BETA"])]
for k, (label, f, note) in enumerate(steps):
    sm.cell(srow, 3, label)
    for col, key in ((4, "26栋"), (5, "28栋")):
        L = get_column_letter(col)
        sm.cell(srow, col, f.format(b=BTOT[key], c=L, p=srow - 1))
    sm.cell(srow, 6, f.format(b=TOTAL, c="F", p=srow - 1))
    sm.cell(srow, 7, note).font = f_s
    sm.merge_cells(start_row=srow, start_column=7, end_row=srow, end_column=10)
    for c in range(3, 11):
        x = sm.cell(srow, c)
        x.border = BD
        if 4 <= c <= 6:
            x.number_format, x.alignment = "#,##0", RGT
            x.font = f_b if k == len(steps) - 1 else f_n
    srow += 1
S_ROW = srow - 2
sm.cell(srow, 3, "按配置容量 %s kVA 的负荷率" % format(P["CAP"], ","))
sm.cell(srow, 6, "=F%d/%g" % (S_ROW, P["CAP"]))
sm.cell(srow, 6).number_format, sm.cell(srow, 6).alignment = "0%", RGT
sm.cell(srow, 7, "补偿后视在功率 ÷ 配置容量；规划上不超过 80%").font = f_s
sm.merge_cells(start_row=srow, start_column=7, end_row=srow, end_column=10)
for c in range(3, 11):
    sm.cell(srow, c).border = BD
srow += 1
sm.cell(srow, 3, "按 80% 负荷率还能再加的容量 kVA")
sm.cell(srow, 6, "=%g*%g-F%d" % (P["CAP"], P["BETA"], S_ROW))
sm.cell(srow, 6).number_format, sm.cell(srow, 6).alignment = "#,##0", RGT
sm.cell(srow, 7, "留给以后加设备（例如扩产新增的 8 台注塑机），以及这张表没算进来的用电").font = f_s
sm.merge_cells(start_row=srow, start_column=7, end_row=srow, end_column=10)
for c in range(3, 11):
    sm.cell(srow, c).border = BD
sm.page_setup.orientation, sm.page_setup.paperSize = "landscape", sm.PAPERSIZE_A4
sm.page_setup.fitToWidth, sm.page_setup.fitToHeight = 1, 0
sm.sheet_properties.pageSetUpPr.fitToPage = True

# ---------------------------------------------------------------- 说明
ns = wb.create_sheet("说明")
ns.column_dimensions["A"].width = 18
ns.column_dimensions["B"].width = 110
ns["A1"] = "说明"
ns["A1"].font = f_t
EX8 = 8 * KW[("住友", "180T")][0]
NOTES = [
    ("这张表列什么", "两栋各层（26栋 1F–3F、楼顶，28栋 1F–3F）的设备和用电，按楼栋、楼层分段。生产设备照车间设备清单逐行列；26栋 1F 注塑机按现行布局逐台列（编号、排、现有 / 新增 / 未来增量）；"
                    "另列清单里没有的注塑辅机、空压冷却水、智能仓储设备、照明、空调预留。单机自动化、中央供料、模具区、机器人本体这些设备也列上（灰字），它们的用电含在别的行或不用电。"),
    ("数从哪来", "生产设备：车间设备清单（26栋用电需求.xlsx、28栋用电需求.xlsx）原数，表头单位写的是 KW/H，这里当 kW。注塑机机位、台数和仓储设备台数：现行布局（版本 %s），和平面图、三维页同一份数据。"
                "预留值和需要系数：和《稔田厂区用电负荷测算》参数页一致，都取经验范围的下限。" % LAYOUT_VER),
    ("功率怎么看", "装机功率 = 铭牌功率之和；计算有功 = 装机 × 需要系数（设备不会同时满载）；变压器容量 = 计算有功 × 同时系数 ÷ 补偿后功率因数 ÷ 负荷率。"
                  "规划阶段的估算，不是电气设计；全电动注塑机实际用电一般明显低于铭牌。真实值要电气设计按铭牌和负载曲线定。"),
    ("和全厂用电测算的关系", "和《稔田厂区用电负荷测算_%s》是同一套行和数（那份按分组汇总、带逐台英文清单 Power list），这张按楼栋楼层排。"
                           "和 11-17 那份比：① 注塑机按现行布局 %d 台，去掉了扩产新增 8 台 180T（那份按 29 台）；8 台如果还要买，装机再加约 %.0f kW（注塑机 %.0f、辅机 %.0f、空压冷却水 %.0f）；"
                           "② 连廊改输送线以后，AMR 充电桩在 26栋 东南角（原来算在 28栋 1F），AMR %d 台；另加连廊输送线一行（3 kW 是假设）；③ 这张表里天车按楼层分开列。"
                           % (TODAY.strftime("%Y%m%d"), N, EX8 * (1 + P["UTIL"]) + 8 * P["AUX"], EX8, 8 * P["AUX"], EX8 * P["UTIL"], LY["AMR_COUNT"])),
    ("待确认", "① 注塑辅机（干燥机、模温机、吸料机、粉碎机、取件机械手）和空压机、冷水机、冷却塔、水泵的实际台数和铭牌功率——填《现有设备登记表（生产部填写）》后把预留行换成真数（注塑部、设备）；"
              "② 未来增量 5 台注塑机的吨位（注塑部）；③ 机械臂的型号、台数和放哪层（生产部）；④ 空调范围、无尘车间等级，注塑车间做不做空调（生产部、品质部、厂务）；"
              "⑤ 两栋现有变压器的容量（电房铭牌），才能说要不要增容（厂务）；⑥ 车间设备清单里的几处：28栋 2F 电洛铁 1 kW（别处 0.5）、28栋 2F 老化设备 10 kW 写单相、"
              "28栋 1F「自动AGV」那一行（按现行仓储方案的充电桩算，不计入）（生产部）；⑦ 仓储设备功率多是假设，待各厂家。"),
    ("没算进来的", "货梯、消防水泵和排烟风机、宿舍楼、室外照明、电动车充电、26栋 东侧附房（预留房间）、模具清洗机等功率不明的小设备。"),
    ("排水怎么看", "「明细」最后三列和「排水」页：要 = 这类设备一般都要接排水；待确认 = 看型号（风冷 / 水冷、焊接 / 清洗、转轮 / 冷冻等），「找谁确认」那列的部门给型号后改；"
                  "不用 = 干式设备。清单没有型号，是按设备类型的一般做法判断的，排水点位、管径和水量要给排水设计按厂家资料定。"),
    ("怎么更新", "布局或车间设备清单改了以后重新运行 模型/make_equipment_power_by_floor.py。表里的装机、计算有功、小计、汇总都是公式，改了单台功率或数量会跟着变。"),
]
for i, (k, v) in enumerate(NOTES, 3):
    a, b = ns.cell(i, 1, k), ns.cell(i, 2, v)
    a.font, b.font = f_b, f_n
    a.alignment, b.alignment = WRAP, WRAP
    ns.row_dimensions[i].height = max(18, 15 * (len(v) // 60 + 1))

# ---------------------------------------------------------------- 排水页：只列要排水和待确认的
ds = wb.create_sheet("排水", 1)
ds["A1"] = "稔田厂区 要排水的设备（按楼栋楼层）"
ds["A1"].font = f_t
ds["A2"] = ("从「明细」里挑出要排水和待确认的行，加上清单外同样要排水的地方。按设备类型的一般做法判断，清单没有型号；"
            "「待确认」要看型号，找对应部门确认后改。排水点位、管径、水量要给排水设计按厂家资料定。%s 出表。" % TODAY.strftime("%Y-%m-%d"))
ds["A2"].font, ds["A2"].alignment = f_s, WRAP
DH = ["序号", "楼栋", "楼层", "设备", "数量", "单位", "排水", "排什么 / 说明", "找谁确认"]
DW = [5, 12, 10, 34, 8, 6, 8, 64, 12]
ds.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(DH))
ds.row_dimensions[2].height = 32
for i, (h, w) in enumerate(zip(DH, DW), 1):
    x = ds.cell(4, i, h)
    x.font, x.fill, x.alignment, x.border = f_b, fill_h, CEN, BD
    ds.column_dimensions[get_column_letter(i)].width = w
ds.freeze_panes = "A5"
drow, dseq, n_need, n_chk = 5, 0, 0, 0
DRAIN_LIST = []
for bld, fl, use in FLOORS:
    for r in OUTROWS:
        if r["bld"] == bld and r["floor"] == fl and r["drain"] != "不用":
            q = r["qty"]
            if r["util"]:
                q, unit = 1, "项"
            else:
                unit = r["unit"]
            t = (bld, fl, r["name"], q, unit, r["drain"], r["drain_note"], r["drain_who"])
            prev = DRAIN_LIST[-1] if DRAIN_LIST else None
            if prev and prev[:3] == t[:3] and prev[4:] == t[4:] and isinstance(q, (int, float)):
                DRAIN_LIST[-1] = prev[:3] + (prev[3] + q,) + prev[4:]      # 同层同名同说明并一行（注塑机逐台、超声波机两行）
            else:
                DRAIN_LIST.append(t)
for b, what, d, note, who in DRAIN_EXTRA:
    DRAIN_LIST.append((b, "清单外", what, None, "", d, note, who))
for t in DRAIN_LIST:
    dseq += 1
    n_need += t[5] == "要"
    n_chk += t[5] == "待确认"
    for i, v in enumerate((dseq,) + t, 1):
        c = ds.cell(drow, i, v)
        c.font, c.border = f_n, BD
        c.alignment = CEN if i in (1, 2, 3, 5, 6, 7) else WRAP
        if i == 7:
            c.fill = fill_dr[v]
    drow += 1
ds.page_setup.orientation, ds.page_setup.paperSize = "landscape", ds.PAPERSIZE_A4
ds.page_setup.fitToWidth, ds.page_setup.fitToHeight = 1, 0
ds.sheet_properties.pageSetUpPr.fitToPage = True
ds.print_title_rows = "4:4"
print("排水页 %d 行：要 %d、待确认 %d（其中清单外 %d）" % (len(DRAIN_LIST), n_need, n_chk, len(DRAIN_EXTRA)))
wb.calculation.fullCalcOnLoad = True

# ---------------------------------------------------------------- 独立算一遍（和 Excel 重算核对）
inst, dem = {}, {}
p_imm = sum(r["unit_kw"] for r in OUTROWS if r["cat"] == "注塑机")
for r in OUTROWS:
    if r["unit_kw"] is None:
        continue
    q = p_imm if r["util"] else r["qty"]
    k = (r["bld"], r["floor"])
    inst[k] = inst.get(k, 0) + r["unit_kw"] * q
    dem[k] = dem.get(k, 0) + r["unit_kw"] * q * KX[r["g"]]
for b, fl, _ in FLOORS:
    if (b, fl) in inst:
        print("%s %-4s 装机 %8.2f  计算有功 %8.2f" % (b, fl, inst[(b, fl)], dem[(b, fl)]))
for bld in ("26栋", "28栋", None):
    pi = sum(v for k, v in inst.items() if bld is None or k[0] == bld)
    pd = sum(v for k, v in dem.items() if bld is None or k[0] == bld)
    s = pd * P["KSUM"] / P["PFC"]
    print("%s 装机 %.1f kW，计算有功 %.1f kW，视在 %.1f kVA，变压器至少 %.0f kVA%s" % (
        bld or "全厂", pi, pd, s, s / P["BETA"], "，负荷率 %.0f%%" % (100 * s / P["CAP"]) if bld is None else ""))
print("明细 %d 行（带功率 %d），注塑机 %d 台、装机 %.0f kW" % (len(OUTROWS), sum(1 for r in OUTROWS if r["unit_kw"] is not None), N, p_imm))

tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print("出：", OUT, "；汇总合计行", TOTAL, "；明细最后一行", LAST)
