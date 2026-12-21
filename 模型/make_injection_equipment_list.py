# -*- coding: utf-8 -*-
"""26栋1F 注塑车间设备清单（含尺寸）（2026-12-03 用户「给我现在的注塑的设备清单」「包含尺寸信息」）。
数从哪来（不写死）：模型/_wms_layout_data.py（layout.ts 导出）——注塑机逐台（cells：品牌、吨位、现有 / 新增、机身长宽高）、
预留机位（ZONES26 reserve）、行车 / 移动龙门架（CRANE26）、模仓模具架和保养台柜（ROOMS26 racks / benches）、中央供料（RAW26）、
原料暂存间（FIRE26）、AMR（ROBOT_SPEC、AMR_COUNT）、连廊输送线（LINK_CONV）、货淋门 / 风淋室（CARGO26）、洁净区送回风末端（CEIL26；12-16 起洁净区不吊顶）。
注塑机型号按吨位推断（记忆 rentian-imm-official-specs，官方规格书），要对铭牌；其余尺寸是布局里画的（估），按厂家定。
出：布局规划/稔田26栋1F注塑车间设备清单_<日期>.xlsx（RT_OUT 可改路径，试跑用）
用法：python -X utf8 模型/make_injection_equipment_list.py
"""
import datetime
import json
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TODAY = datetime.date.today()
OUT = os.environ.get("RT_OUT") or os.path.join(ROOT, "布局规划", "稔田26栋1F注塑车间设备清单_%s.xlsx" % TODAY.strftime("%Y%m%d"))

src = open(os.environ.get("RT_WMS_DATA") or os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read()   # RT_WMS_DATA：试跑时指到另一份布局数据
i = src.index("r'''") + 4
W = json.loads(src[i:src.index("'''", i)])
oy = W["B26"]["oy"]
mm = lambda v: int(round(v * 1000))

# 注塑机型号（按吨位推断，官方规格书；待对铭牌）
MODEL = {("住友", "130T"): "SE130EV-A", ("住友", "180T"): "SE180EV-A", ("住友", "250T"): "SE250EV-A-HD", ("住友", "350T"): "SE350EV-A-HD",
         ("住友", "450T"): "SE450EV-A-HD", ("日精", "180T"): "NEX180Ⅳ", ("震雄", "120T"): "JM128-MK6", ("待定", "120T"): "—", ("预留", "180T"): "—",
         ("住友（双色）", "280T"): "型号待定"}   # 12-03 下午 新设备表加的双色机
# 外形 长 × 宽 × 高（mm）和出处：住友、日精按设备清单（12-03）；震雄是厂家资料摘要的约数；
# 没有的（待定品牌）用布局里的机身尺寸
# 12-03 用户给设备清单尺寸「把尺寸替换成这些」：住友 / 日精按设备清单（长 × 宽 × 高）；震雄 120T 清单里没有，照旧。
# 此前（12-02）：住友官方规格书 130T 4728×1295×1977、180T 5131×1372×2007、250T 6566×1832×2025、350T 7446×2072×2147、450T 8357×2261×2235；日精 NEX180Ⅳ 目录 5670×1400
# 12-03 下午 用户发《注塑部新厂机台需求明细》：尺寸、高按这张表换；新加住友 280T 双色机。此前（上午清单）450T / 350T / 250T 宽 1700、180T 5000 × 1330 × 1850、130T 高 1750、250T 高 2100
OFFICIAL = {("住友", "130T"): ((4800, 1300, 1820), "设备清单"), ("住友", "180T"): ((5600, 1330, 1880), "设备清单"),
            ("住友", "250T"): ((7000, 1800, 2300), "设备清单"), ("住友", "350T"): ((7900, 1800, 2200), "设备清单"),
            ("住友", "450T"): ((8400, 1800, 2300), "设备清单"), ("日精", "180T"): ((5600, 1330, 1700), "设备清单"),
            ("住友（双色）", "280T"): ((7800, 3000, 2400), "设备清单（双色机）"),
            ("震雄", "120T"): ((4900, 1300, 1800), "约数（震雄资料摘要）"),
            # 12-03「预留和空区要摆180T的机器进行实际摆放」：预留位按 180T 实摆（status 未来增量、品牌「预留」），尺寸用设备清单 180T 的
            ("预留", "180T"): ((5600, 1330, 1880), "清单外加的，按设备清单住友 180T 的尺寸摆；品牌 / 型号待定")}
# 12-03 下午 新设备表的功率（kW / 台）
POWER = {("住友", "450T"): 40, ("住友", "350T"): 35, ("住友（双色）", "280T"): 35, ("住友", "250T"): 30, ("日精", "180T"): 25, ("住友", "180T"): 25, ("住友", "130T"): 20}
ST = {"未来增量": "清单外加（按 180T）"}   # 12-03 傍晚「你再加两台机」。此前「预留（按 180T 摆）」
POWER[("预留", "180T")] = 25   # 清单外加的按 180T 算   # 清单里「现有 / 新增」一栏的写法
ROW = {"上排": "东排", "下排": "中排"}
TON = lambda t: int(t.rstrip("T"))


def dims(c):
    """注塑机外形（mm）和出处"""
    d, how = OFFICIAL.get((c["brand"], c["ton"]), ((None, None, None), "品牌待定（新买），尺寸先按震雄 JM128-MK6 留"))
    L, Wd, H = (v if v is not None else mm(x) for v, x in zip(d, (c["L"], c["W"], c["H"])))
    return L, Wd, H, how

cells = W["cells"]
for c in cells:
    c["row_cn"] = ROW.get(c["row"], c["row"])
    c["conv"] = round(abs(c["ce"] - c["c0"]), 2)
# 每排从北往南编序
for r in ("东排", "中排"):
    for k, c in enumerate(sorted([c for c in cells if c["row_cn"] == r], key=lambda c: -c["yc"])):
        c["seq"] = k + 1
n_old = sum(1 for c in cells if c["status"] == "现有")
n_fut = sum(1 for c in cells if c["status"] == "未来增量")   # 12-03 预留位按 180T 实摆
n_new = len(cells) - n_old - n_fut
res = [z for z in W["ZONES26"] if z["kind"] == "reserve"]
slots = [s for z in res for s in z["slots"]]
cr = W["CRANE26"]
cranes = [c for c in cr["cranes"] if not c.get("gantry")]
gantry = next((c for c in cr["cranes"] if c.get("gantry")), None)
rooms = {r["name"]: r for r in W["ROOMS26"]}
raw, fire, lc, ceil = W["RAW26"], W.get("FIRE26"), W.get("LINK_CONV"), W.get("CEIL26")
amr = W["ROBOT_SPEC"]["AMR"]
cargo = [c for c in W["CARGO26"] if c["name"] == "货淋门"]
air = [c for c in W["CARGO26"] if c.get("kind") == "person" or c["name"] == "风淋室"]
gown = os.path.join(ROOT, "无人仓储系统", "server", "src", "layout", "gown26.json")
if not os.environ.get("RT_WMS_DATA") and os.path.isfile(gown):
    with open(gown, encoding="utf-8") as src:
        sw = json.load(src)["shower"]
    air = [dict(rect=sw["rect"], H=sw["H"], ports=[["E", *sw["east"], sw["clearHeight"]],
                ["N", *sw["north"], sw["clearHeight"]]], at="西南楼梯北墙原洞，安装前复测")]

# ---------------------------------------------------------------- 清单行：(类别, 设备, 品牌 / 型号, 数量, 单位, 现有 / 新增, 长, 宽, 高, 位置, 说明)
G = []


def grp(name):
    G.append(("#", name))


def row(cat, name, brand, qty, unit, status, L, Wd, H, where, note):
    G.append((cat, name, brand, qty, unit, status, L, Wd, H, where, note))


grp("一、注塑机（%d 台：现有 %d、新增 %d%s；功率合计 %d kW）" % (len(cells), n_old, n_new, "、清单外加 %d（按 180T）" % n_fut if n_fut else "",
                                                  sum(POWER.get((c["brand"], c["ton"]), 0) for c in cells)))
keys = sorted({(c["brand"], c["ton"], c["status"]) for c in cells}, key=lambda k: (k[0] == "预留", -TON(k[1]), k[0] == "待定", k[0], k[2] != "现有"))
for b, t, st in keys:
    cs = [c for c in cells if (c["brand"], c["ton"], c["status"]) == (b, t, st)]
    L, Wd, H, how = dims(cs[0])
    note = how + ("；功率 %g kW / 台" % POWER[(b, t)] if (b, t) in POWER else "") + ("；型号按吨位推断、待对铭牌" if b not in ("待定", "预留", "住友（双色）") else "")
    row("注塑机", "注塑机 %s" % t, "待定" if b == "预留" else ("%s %s" % (b, MODEL.get((b, t), "")) if b != "待定" else "待定（卧式）"), len(cs), "台", ST.get(st, st),
        L, Wd, H, "、".join(x["id"] for x in sorted(cs, key=lambda x: x["id"])), note)
for s in sorted(slots, key=lambda s: -s[0]):   # 东排的在东（x 大）
    a, d = s[2] - s[0], s[3] - s[1]
    _ly = (s[1] + s[3]) / 2 - oy   # 12-03 中排往南收拢后预留位在北头 / 中段 / 南头都有
    where = "%s%s" % ("东排" if s[0] > 9.5 else "中排", "北头" if _ly > 34 else ("南头" if _ly < 16 else "中段"))
    row("注塑机", "预留机位（%s）" % where, "—", 1, "个", "预留", mm(max(a, d)), mm(min(a, d)), None,
        where, "按 180T 留地（机身 + 取件 / 装箱 / 缓存单元那一条），尺寸是占地框；地面划线")

grp("二、每台机配套（%d 套，随注塑机一台一套%s）" % (len(cells), "；其中 %d 套是预留位的" % n_fut if n_fut else ""))
cv = [c["conv"] for c in cells]
row("配套", "取件机械手（横走式）", "随机台选型", len(cells), "台", "按机台", None, None, None, "装在定模板上方", "尺寸随机型，待厂家")
row("配套", "出料输送线", "—", len(cells), "条", "新增", "%d–%d" % (mm(min(cv)), mm(max(cv))), 560, None, "机台锁模端旁",
    "宽 560；长度逐台不同，见「注塑机逐台」页")
row("配套", "视觉检测", "—", len(cells), "套", "新增", None, None, None, "出料输送线上方", "尺寸待供应商")
row("配套", "自动装箱位", "—", len(cells), "个", "新增", 900, 840, None, "输送线末端", "放一个 600 × 400 周转箱")
row("配套", "缓存架（满箱 + 空箱各 1 位）", "—", len(cells), "个", "新增", 940, 700, None, "贴 AMR 车道", "AMR 在这里换箱")

grp("三、换模 / 模具")
for c in cranes:
    run = c["runway"][1] - c["runway"][0]
    if c["row"] == "模仓":   # 12-04 用户「还是去做行车，不搞龙门架」：行车 3 落地自立式，两条轨道坐独立钢柱
        pm = c.get("postMask") or [[True] * len(v) for v in c["brackets"]]   # 12-04「里面那个柱子不是可以利用起来吗」：东轨借东墙壁柱
        n_post, n_cor = sum(sum(1 for q in r if q) for r in pm), sum(sum(1 for q in r if not q) for r in pm)
        row("换模", c["name"].split("（")[0] + "（电动单梁）", "—", 1, "台", "新增", mm(run), mm(c["span"]), None,
            "模仓 + 模具保养维修（吊模具架、保养台上的模具）",
            "%g t；长 = 轨道长（覆盖范围）、宽 = 跨度；轨顶约 %.2f m、吊钩最高约 %.2f m；%s新立独立钢柱 %d 根，西轨一跨柱间交叉支撑、北头横梁；"
            "钢柱、柱脚、牛腿、支撑由行车厂家出图，牛腿和柱脚、地面承载待结构复核"
            % (c["t"], cr["z"]["rail"], cr["z"]["hook"], "东轨坐东墙壁柱 %d 根上新加的牛腿，西轨和东轨北头" % n_cor if n_cor else "两条轨道坐", n_post))
        continue
    row("换模", c["name"].split("（")[0] + "（电动单梁）", "—", 1, "台", "新增", mm(run), mm(c["span"]), None,
        "%s上方（吊%s模具）" % ("东排" if c["row"] == "上排" else "中排", "东排" if c["row"] == "上排" else "中排"),
        "%g t；长 = 轨道长（覆盖范围）、宽 = 跨度；轨顶约 %.2f m、吊钩最高约 %.2f m（低净空葫芦）；牛腿待行车厂家和结构复核"
        % (c["t"], cr["z"]["rail"], cr["z"]["hook"]))
if gantry:
    row("换模", "移动龙门架（带脚轮、电动葫芦）", "—", 1, "台", "新增", mm(gantry["span"]), mm(gantry.get("car") or 1.5), None,
        "模仓 + 模具保养维修", "%g t；长 = 跨度、宽 = 底梁长；高度按模具架和最重一副模具选型" % gantry["t"])
mold = rooms.get("模仓")
if mold and mold.get("racks"):
    q = mold["racks"][0]
    row("换模", "模具架", "—", len(mold["racks"]), "格", "新增", mm(max(q[2] - q[0], q[3] - q[1])), mm(min(q[2] - q[0], q[3] - q[1])), None,
        "模仓（东墙边）", "层数、承重按模具清单定")
BN = ["钳工台", "工具柜", "清洗机", "模具保养台"]
mt = rooms.get("模具保养维修")
for k, b in enumerate((mt or {}).get("benches") or []):
    a, d = b[2] - b[0], b[3] - b[1]
    row("换模", BN[k] if k < len(BN) else "台柜", "—", 1, "张" if k in (0, 3) else "台", "新增", mm(max(a, d)), mm(min(a, d)), mm(b[4]),
        "模具保养维修", "布局估计")

grp("四、原料 / 中央供料")
row("供料", "集中干燥机（干燥桶 + 吸料机）", "—", len(raw["dryers"]), "套", "新增", mm(raw["dryers"][0][2] * 2), mm(raw["dryers"][0][2] * 2), 2250,
    "中央供料区", "直径 × 直径 × 高；按 4 种要干燥的料估")
q = raw["dehum"]
row("供料", "除湿机组", "—", 1, "台", "新增", mm(q[3] - q[1]), mm(q[2] - q[0]), 1600, "中央供料区", "布局估计")
q = raw["pumps"][0]
row("供料", "真空泵（吸料）", "—", len(raw["pumps"]), "台", "新增", mm(q[3] - q[1]), mm(q[2] - q[0]), 1100, "中央供料区", "每台约带 6 台机；布局估计")
q = raw["station"]
row("供料", "分配站（供料站）", "—", 1, "台", "新增", mm(q[3] - q[1]), mm(q[2] - q[0]), 2200, "中央供料区", "管道离地约 %.1f m 去车间" % raw["pipeH"])
q = raw["shelf"]
row("供料", "色母 / 嵌件层板架", "—", 1, "个", "新增", mm(q[3] - q[1]), mm(q[2] - q[0]), 1800, "中央供料区", "布局估计")
q = raw["pallets"][0]
row("供料", "原料托盘位（地面）", "—", len(raw["pallets"]), "托位", "—", mm(max(q[2] - q[0], q[3] - q[1])), mm(min(q[2] - q[0], q[3] - q[1])), None,
    "原材料仓（防火墙围起来）", "托盘数是估的，用量待注塑部" + ("；房间约 %.0f ㎡、甲级防火门 %.1f m" % (fire["area"], fire["doorW"]) if fire else "") + ("；中央供料区砌墙成间，北墙另一樘甲级防火门 %.1f m" % fire["feedDoorW"] if fire and fire.get("feedDoorW") else ""))
for u in raw.get("util") or []:
    row("供料", "供料管廊（料 / 冷却水 / 压缩空气 / 电）", "—", 1, "条", "新增", mm(u["y1"] - u["y0"]), mm(u.get("w", 0.6)), mm(u.get("z1", 2.75)),
        "两排射台中间（9 号柱列）", "高 = 管廊顶离地，底 %.2f m；每台机一组阀组（%d 组）" % (u.get("z0", 2.25), len(u.get("taps") or [])))

grp("五、物流")
row("物流", "AMR（托举式，%d 层背篓）" % amr["trays"], "海柔 %s" % amr["model"], W.get("AMR_COUNT", 4), "台", "新增",
    mm(amr["L"]), mm(amr["W"]), mm(amr["H"]), "洁净区内环线", "厂家规格（车高可定制 1.6–4.3 m，这里取最矮）")
row("物流", "AMR 充电桩", "随 AMR", len(W.get("AMR_QUEUE") or []), "个", "新增", None, None, None, "东侧通道南头（洁净区内）", "尺寸随 AMR 厂家")
if lc:
    hi = lc.get("hi")
    row("物流", "连廊双层辊道输送线", "—", 1, "条", "新增", mm(lc["len"]), mm(lc["w"]), mm(hi["up"] if hi else lc["hUp"]),
        "26栋 北头 → 连廊 → 28栋", ("长 = 连廊段；26栋 对接台到连廊北头约 %.1f m 架高：底下净高 %.1f m，上层满箱台面 %.2f m、下层空箱 %.2f m；28栋 里仍是 %.2f / %.2f m" % (hi["y1"] - hi["y0"], hi["clear"], hi["up"], hi["dn"], lc["hUp"], lc["hDn"])
                                   if hi else "长 = 连廊段；上层满箱（台面 %.2f m）、下层空箱（%.2f m）" % (lc["hUp"], lc["hDn"])) + "；另有 28栋 入库线下层约 %.1f m" % lc["lin"])
    if hi:
        row("物流", "周转箱提升机（连廊输送线两头）", "—", 2, "台", "新增", mm(hi["lift"]), mm(lc["w"] + 0.1), None, "26栋 对接台北边 / 连廊北头",
            "把周转箱在低位（%.2f / %.2f m）和架高段（%.2f / %.2f m）之间升降；型式、节拍、外形尺寸待厂家" % (lc["hUp"], lc["hDn"], hi["up"], hi["dn"]))

grp("六、洁净")
for c in cargo:
    x0, y0, x1, y1 = c["rect"]
    o = c["open"][0] if c.get("open") else c["ports"][0][1:]
    L_, W_ = (y1 - y0, x1 - x0) if c["axis"] == "y" else (x1 - x0, y1 - y0)
    row("洁净", "货淋门（货淋室）", "—", 1, "樘", "新增", mm(L_), mm(W_), mm(c["H"]), c["at"],
        "长 = 进深；门 %d × %d（快速卷帘）；尺寸待厂家" % (mm(o[1] - o[0]), mm(o[2])))
for c in air:
    x0, y0, x1, y1 = c["rect"]
    o = c["open"][0] if c.get("open") else c["ports"][0][1:]
    row("洁净", "人员风淋室（转角）", "—", 1, "间", "新增", mm(max(x1 - x0, y1 - y0)), mm(min(x1 - x0, y1 - y0)), mm(c["H"]), c["at"],
        "东进北出，两门净宽 %d、净高≥%d，互锁。整机高度暂估，原洞及旁通待核" % (mm(o[1] - o[0]), mm(o[2])))
if ceil:
    row("洁净", "高效送风口 / 低位回风口", "—", "%d / %d" % (len(ceil["hepa"]), len(ceil["grilles"])), "个", "新增", None, None, None,
        "洁净区梁窝里（明装）/ 墙脚" if ceil.get("none") else "洁净区吊顶 / 墙脚",
        ("%s，洁净区约 %d ㎡、不吊顶（甲方 12-16 定），送风口出风面不低于 %.2f m；数量、规格待暖通计算" % (ceil["cls"], ceil["area"], ceil["low"]) if ceil.get("none")
         else "%s，洁净区约 %d ㎡、吊顶 %.2f m；数量、规格待暖通计算" % (ceil["cls"], ceil["area"], ceil["h"])))

# ---------------------------------------------------------------- 写表
wb = Workbook()
thin = Side(style="thin", color="B7BCC0")
BD = Border(left=thin, right=thin, top=thin, bottom=thin)
HF = PatternFill("solid", fgColor="1D4F8C")
GF = PatternFill("solid", fgColor="E8EEF5")
WRAP = Alignment(wrap_text=True, vertical="center")
CEN = Alignment(horizontal="center", vertical="center", wrap_text=True)


def head(ws, title, sub, cols, widths):
    ws.append([title]); ws["A1"].font = Font(bold=True, size=14)
    ws.append([sub]); ws["A2"].font = Font(size=9, color="5A6670")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(cols))
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(cols))
    ws.row_dimensions[2].height = 30
    ws["A2"].alignment = WRAP
    ws.append(cols)
    for k, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(k)].width = w
        cc = ws.cell(row=3, column=k)
        cc.font, cc.fill, cc.alignment, cc.border = Font(bold=True, color="FFFFFF"), HF, CEN, BD
    ws.freeze_panes = "A4"


SUB = ("按 %s 本地三维页的布局（%d 台注塑机%s，百万级洁净区）。尺寸单位 mm：注塑机外形按设备清单（震雄 120T 是约数；型号按吨位推断、待对铭牌），"
       "其余是布局里画的尺寸（估），以厂家为准；空着的是还没有数。"
       % (TODAY.strftime("%Y-%m-%d"), len(cells), ("，其中 %d 台是清单外加的、按 180T 摆" % n_fut if n_fut else "") + (" + %d 个预留机位" % len(slots) if slots else "")))
ws = wb.active
ws.title = "设备清单"
COLS = ["序号", "设备", "品牌 / 型号", "数量", "单位", "现有 / 新增", "长", "宽", "高", "位置 / 编号", "说明"]
head(ws, "稔田 26栋1F 注塑车间设备清单（含尺寸）", SUB, COLS, [6, 30, 22, 7, 6, 10, 11, 9, 9, 30, 58])
n = 0
for g in G:
    if g[0] == "#":
        ws.append([g[1]])
        r = ws.max_row
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(COLS))
        ws.cell(row=r, column=1).font = Font(bold=True)
        for k in range(1, len(COLS) + 1):
            ws.cell(row=r, column=k).fill = GF
            ws.cell(row=r, column=k).border = BD
        continue
    n += 1
    _, name, brand, qty, unit, st, L, Wd, H, where, note = g
    ws.append([n, name, brand, qty, unit, st, L, Wd, H, where, note])
    r = ws.max_row
    for k in range(1, len(COLS) + 1):
        cc = ws.cell(row=r, column=k)
        cc.border = BD
        cc.alignment = CEN if k in (1, 4, 5, 6, 7, 8, 9) else WRAP
ws.append([])
ws.append(["长 × 宽：机台、设备按长边 × 短边；行车「长」= 轨道长（覆盖范围）、「宽」= 跨度；货淋门「长」= 进深。"])
ws.cell(row=ws.max_row, column=1).font = Font(size=9, color="5A6670")

# 第 2 页：注塑机逐台
ws2 = wb.create_sheet("注塑机逐台")
C2 = ["编号", "排", "北→南", "品牌", "吨位", "推断型号", "现有 / 新增", "机身长", "机身宽", "机身高", "出料输送线长", "换模吊具", "尺寸出处"]
head(ws2, "注塑机逐台（机身外形 mm）", "型号按吨位推断，要对铭牌；出料输送线宽 560，长度是布局里取件点到装箱位的距离。", C2,
     [7, 6, 7, 8, 7, 15, 10, 9, 9, 9, 12, 10, 34])
for c in sorted(cells, key=lambda c: c["id"]):
    lift = next((k["name"].split("（")[0] for k in cranes if k["row"] == c["row"]), "")
    L, Wd, H, how = dims(c)
    ws2.append([c["id"], c["row_cn"], c["seq"], c["brand"], c["ton"], MODEL.get((c["brand"], c["ton"]), ""), ST.get(c["status"], c["status"]),
                L, Wd, H, mm(c["conv"]), lift, how])
    for k in range(1, len(C2) + 1):
        cc = ws2.cell(row=ws2.max_row, column=k)
        cc.border, cc.alignment = BD, CEN
ws2.append(["合计", "%d 台：现有 %d、新增 %d" % (len(cells), n_old, n_new) + ("、清单外加 %d（按 180T）" % n_fut if n_fut else "")
            + ("；另有预留机位 %d 个" % len(slots) if slots else "")])
ws2.cell(row=ws2.max_row, column=1).font = Font(bold=True)
ws2.merge_cells(start_row=ws2.max_row, start_column=2, end_row=ws2.max_row, end_column=10)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print("saved", OUT, "rows", n, "machines", len(cells), "old", n_old, "new", n_new)
