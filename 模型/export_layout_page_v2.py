# -*- coding: utf-8 -*-
"""生产布局 v2 网页（26栋注塑 / 28栋仓库）：效果图转 JPG（网页/layout2），设备清单、功能区面积和文字里的数量按布局数据注入模板
网页/生产布局v2.template.html → 网页/生产布局v2.html、网页/稔田生产布局.html（同一份内容），
另写 网页/_preview_layout_v2.html（本地预览，带仿 Artifact 的 CSP）。
先运行 factory_layout_v2.py（Blender 渲染）和 make_layout_plans_v2.py（平面标注）。运行：python -X utf8 模型/export_layout_page_v2.py
试跑：设环境变量 RT_PAGE_OUT=<临时目录>，网页写到那里，不转图、不动 网页/ 里的文件。
发布：网页/生产布局v2.html 更新到原「稔田厂区搬迁布局」Artifact，附 layout2/*.jpg（说了发布才发）。
中英双语（11-03）：表格数据注入中文、英文两份（英文见 i18n_layout_en.py，共用术语 i18n_en.py）；
英文平面图 *-en.jpg 有就拷，没有就警告并去掉网页上对应的 data-src-en（英文模式下显示中文图）。

2026-11-16 重写取数（原来写死了 11-09 的房间名「电子仓、半成品仓、仓库办公」，11-10 仓库重排后一跑就 KeyError）：
  · 功能区表：需求和面积取 各层布局数据.json 里仓库 28栋1F 那几行（make_requirements_xlsx.py 写的），
    需求表之外的分区（装卸区、通道等）取 _wms_layout_data.py 的 ROOMS28；房间改名、增减都不会再报错，只是没有说明文字。
  · 设备清单：注塑机按布局数据里每台的状态分组（现有 / 新增 / 未来增量 / 扩产新增），机器人、货架、工作站、托位的数量都从布局数据取。
  · 模板里的台数、箱位、托位、连廊宽度等用占位符，由这里填（FILL）。
  · 26栋的效果图如果是按别的台数渲染的（布局参数v2.json 里的数量和现行布局对不上），图注里自动加一句说明。
表里、页面上显示的文字按性质写，不写是谁提的、谁给的数。
"""
import datetime
import json
import os
import sys
from collections import OrderedDict
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n_layout_en as I  # noqa: E402

T = I.tr
ROOT = r"D:\稔田新办公楼"
SRC = os.path.join(ROOT, "效果图", "生产布局v2")
WEB = os.path.join(ROOT, "网页")
OUT = os.path.join(WEB, "layout2")
TRIAL = os.environ.get("RT_PAGE_OUT", "")              # 试跑目录；空 = 正式写到 网页/
PAGE_OUT = TRIAL or WEB
os.makedirs(OUT, exist_ok=True)
os.makedirs(PAGE_OUT, exist_ok=True)
NS = {"json": json}
exec(open(os.path.join(ROOT, "模型", "_wms_layout_data.py"), encoding="utf-8").read(), NS)
WMS = NS["WMS"]
LAY = json.load(open(os.path.join(ROOT, "模型", "布局参数v2.json"), encoding="utf-8"))


def to_jpg(src, dst, w):
    """PNG → layout2/<dst>.jpg（限宽 w）；先写 .tmp 再替换。"""
    im = Image.open(src).convert("RGB")
    if im.size[0] > w:
        im = im.resize((w, round(im.size[1] * w / im.size[0])), Image.LANCZOS)
    p = os.path.join(OUT, dst + ".jpg")
    im.save(p + ".tmp", format="JPEG", quality=84, optimize=True, progressive=True)
    try:
        os.replace(p + ".tmp", p)
    except PermissionError:                             # 预览服务开着这张图（Windows 锁文件）：内容没变就跳过，变了才报错
        same = os.path.exists(p) and open(p, "rb").read() == open(p + ".tmp", "rb").read()
        os.remove(p + ".tmp")
        if not same:
            raise
        print("  %s 被占用、内容没变，跳过" % os.path.basename(p))


IMGS = {"平面_物料流线总图": ("flow", 1800), "平面_26栋注塑车间": ("plan-26", 1800), "平面_28栋仓库": ("plan-28", 1800),
        "鸟瞰_26栋注塑车间": ("aerial-26", 1600), "鸟瞰_28栋仓库": ("aerial-28", 1600), "鸟瞰_两栋与连廊": ("aerial-both", 1600),
        "室内_注塑车间物流通道": ("in-inj", 1600), "室内_仓储货架巷道": ("in-rack", 1600), "室内_工作站与备料区": ("in-ws", 1600),
        "近景_连廊": ("in-link", 1600)}                  # 3F 人行连廊 11-04 已取消，「外景_3F连廊」不再上页面
# 楼上各层（floors_upper.py → make_floor_plans.py、make_requirements_xlsx.py）
FLOOR_IMGS = {"楼层分配总览": ("floors-overview", 1800), "平面_26栋2F": ("floor-26-2f", 1600), "平面_26栋3F": ("floor-26-3f", 1600),
              "平面_28栋2F": ("floor-28-2f", 1600), "平面_28栋3F": ("floor-28-3f", 1600)}
# 英文图：1F 平面由 make_layout_plans_v2.py 出，楼上各层由 make_floor_plans.py 出（可能还没有）
EN_IMGS = [(os.path.join(SRC, s + "_en.png"), d + "-en", w) for s, (d, w) in IMGS.items() if s.startswith("平面_")] + \
          [(os.path.join(ROOT, "效果图", "各层布局", s + "_en.png"), d + "-en", w) for s, (d, w) in FLOOR_IMGS.items()]
if not TRIAL:
    for src, (dst, w) in IMGS.items():
        to_jpg(os.path.join(SRC, src + ".png"), dst, w)
    for src, (dst, w) in FLOOR_IMGS.items():
        to_jpg(os.path.join(ROOT, "效果图", "各层布局", src + ".png"), dst, w)
    for src, dst, w in EN_IMGS:
        if os.path.exists(src):
            to_jpg(src, dst, w)
        else:
            print("警告：没有英文图 %s，跳过%s" % (os.path.relpath(src, ROOT), "（沿用 layout2 里已有的旧图）" if os.path.exists(os.path.join(OUT, dst + ".jpg")) else ""))
EN_MISSING = [dst for _, dst, _ in EN_IMGS if not os.path.exists(os.path.join(OUT, dst + ".jpg"))]

FD = json.load(open(os.path.join(ROOT, "模型", "各层布局数据.json"), encoding="utf-8"))
REQ = FD["rows"]
E = LAY["equipment"]                                   # factory_layout_v2.py 渲染时写的数量（只用来判断效果图是不是旧的）
fmt = lambda v: format(int(v + 0.5 + 1e-9), ",")       # 四舍五入取整、带千分位（不用 round：758.5 会变 758）
r0 = lambda v: "%d" % int(v + 0.5 + 1e-9)              # 面积取整
r1 = lambda v: "%.1f" % (v + 1e-9)                     # 一位小数（2.15 → 2.2）

# ---------------------------------------------------------------- 布局数据里的数量
cells = WMS["cells"]
n_cell = len(cells)
by_st = OrderedDict()                                  # 状态 → 机台（按布局里的顺序）
for c in cells:
    by_st.setdefault(c.get("status") or "现有", []).append(c)
n_st = lambda s: len(by_st.get(s, []))
by_row = OrderedDict()
for c in cells:
    by_row.setdefault(c["row"], []).append(c)
n_row = lambda r: len(by_row.get(r, []))
n_slot = len(WMS["SLOTS"])
racks = fmt(n_slot)
n_rack_rows, n_lev = len(WMS["RACK_CX"]), len(WMS["LEV"])
n_acr, n_amr, n_ws = WMS.get("ACR_COUNT", 0), WMS.get("AMR_COUNT", 0), len(WMS["WORKSTATIONS"])
n_fg, n_fg_lev = len(WMS.get("FG_POS", [])), len(WMS.get("FG_LEVELS", []))
cartons = (WMS.get("SHIP") or {}).get("cartonsPerPallet", 0)
cat = OrderedDict((z["name"], z) for z in WMS.get("CAT_ZONES", []))
slot_need = sum(z.get("need", 0) for z in cat.values())
doors = WMS.get("DOORS", [])
link_w = doors[0]["w"] if doors else WMS["LINK_X"][1] - WMS["LINK_X"][0]
lk = WMS["LINK_RECTS"][0]
link_len, link_out = lk[3] - lk[1], lk[2] - lk[0]
gap_w = WMS["YARD_GAP"][1] - WMS["YARD_GAP"][0]
LP = WMS["AMR_LOOP"]                                    # 11-21 连廊输送线时是 26栋 里的单向环线
LC = WMS.get("LINK_CONV")                               # 11-21 连廊双层辊道输送线（None = AMR 过连廊）
loop_len = sum(abs(LP[i][0] - LP[i - 1][0]) + abs(LP[i][1] - LP[i - 1][1]) for i in range(1, len(LP)))
SPEC = WMS.get("ROBOT_SPEC", {})
BC = WMS.get("BEAM_CLEAR", {})
vl = lambda b: sum(1 for v in WMS.get("VLIFTS", []) if v.get("b") == b)
walls26 = [r["name"] for r in WMS["ROOMS26"] if r["kind"] == "wall" and "现有" not in r["name"]]
walls28 = [r["name"] for r in WMS["ROOMS28"] if r["kind"] == "wall"]
n_bat_shelf = sum(1 for s in WMS.get("SHELVES28", []) if s.get("block") == "BAT")
n_fg_rack = sum(1 for s in WMS.get("SHELVES28", []) if s.get("type") == "pallet" and s.get("block") == "FG")
n_pk_rack = sum(1 for s in WMS.get("SHELVES28", []) if s.get("block") == "PK")   # 11-18 整托 / 大件包材托盘货架
n_pk = sum(s.get("pos", 0) for s in WMS.get("SHELVES28", []) if s.get("block") == "PK")
ship_ws = (WMS.get("SHIP") or {}).get("stations", [])
n_pick = len(WMS["INBOUND"].get("pick") or {})
n_spare = len(WMS.get("AMR_BAYS_SPARE") or [])
IMG26_N = E.get("视觉检测站")                           # 26栋效果图渲染时的注塑机台数
IMG26_OLD = IMG26_N not in (None, n_cell)              # 和现行布局不一样 → 图是旧的

OLD, NEW, BUILD, OWN, RES, EXP = "现有 · 搬迁", "新增", "新建", "自建", "预留", "扩产新增"
EQ, EQ_EN = [], []


def eq(area, name, st, qty, note, name_en, note_en, qty_en=None):
    """设备清单一行，中英两份同序。"""
    EQ.append([area, name, st, qty, note])
    EQ_EN.append([T(area), name_en, T(st), qty if qty_en is None else qty_en, note_en])


def mach_list(cs, en):
    """一组机台按品牌、吨位汇总，后面带编号。"""
    brands = OrderedDict()
    for c in cs:
        tons = brands.setdefault(c["brand"], OrderedDict())
        tons[c["ton"]] = tons.get(c["ton"], 0) + 1
    sb, st_ = ("; ", ", ") if en else ("；", "、")
    parts = ["%s %s" % (T(b) if en else b, st_.join("%s%s" % (k, " ×%d" % v if v > 1 else "") for k, v in tons.items()))
             for b, tons in brands.items()]
    return sb.join(parts) + (" (%s)" if en else "（%s）") % st_.join(c["id"] for c in cs)


B26, B28, BOTH = "26栋 注塑车间", "28栋 仓库", "两栋共用"
MACH = OrderedDict([   # 布局数据里的状态 → (设备名, 英文名, 标签, 附加说明, 英文附加说明)
    ("现有", ("注塑机（现有，搬过来）", "Molding machines (existing, relocated)", OLD, "", "")),
    ("新增", ("注塑机（这一批新购）", "Molding machines (new, this batch)", NEW, "", "")),
    ("未来增量", ("注塑机（预留位置，以后增加）", "Molding machines (reserved positions, added later)", RES,
                  "；吨位没定，按 180T 留位置", "; tonnage not decided, positions sized for 180 t")),
    ("扩产新增", ("注塑机（扩产新增）", "Molding machines (expansion)", EXP, "", "")),
])
for st in [s for s in MACH if s in by_st] + [s for s in by_st if s not in MACH]:      # 现有 → 新购 → 预留 → 扩产，其它状态排后面
    cs = by_st[st]
    if st in MACH:
        nm, nm_en, tag, more, more_en = MACH[st]
    else:                                              # 布局里出了新的状态名：照样列出来，英文查词表
        nm, nm_en, tag, more, more_en = "注塑机（%s）" % st, "Molding machines (%s)" % T(st), NEW, "", ""
    eq(B26, nm, tag, len(cs), mach_list(cs, False) + more, nm_en, mach_list(cs, True) + more_en)
n_old = n_st("现有")
eq(B26, "取件机械手（随现有机台）", OLD, n_old, "随机台搬迁；没有机械手的机台要新增",
   "Take-out robots (with the existing machines)", "Relocated with their machines; machines without a robot need a new one")
if n_cell > n_old:
    eq(B26, "取件机械手（新机台）", NEW, n_cell - n_old, "新购、预留和扩产的机台每台 1 台，随机台到位",
       "Take-out robots (new machines)", "One for each new, reserved and expansion machine, arriving with the machine")
eq(B26, "视觉检测站", NEW, n_cell, "每台 1 套，逐模检测",
   "Vision inspection stations", "One set per machine; every shot inspected")
eq(B26, "不良剔除 + 自动装箱", NEW, n_cell, "每台 1 套，合格品计数装箱",
   "Reject removal + automatic boxing", "One set per machine; good parts counted and boxed")
eq(B26, "装箱位 RFID 读写器", NEW, n_cell, "每台 1 套：换箱时读箱号，和机台、批次、件数绑定后报给 WMS",
   "RFID readers at the boxing position",
   "One set per machine: reads the tote ID at each tote change and reports it to the WMS with machine, batch and quantity")
eq(B26, "满箱缓存架", NEW, n_cell, "每台 1 个、两个箱位，两排都朝参观通道（AMR 只在这里停靠）" if LC else "每台 1 个、两个箱位，朝 AMR 通道",
   "Full-tote buffer racks", "One per machine, two tote positions; both rows face the visitor aisle, the only place where AMRs stop" if LC else "One per machine, two tote positions, facing the AMR aisle")
RAW = WMS.get("RAW26")                                  # 11-17 原料 / 中央供料区
if RAW:
    eq(B26, "辅机（干燥机、模温机、冷水机、粉碎机、吸料机）", OLD, "按登记表",
       "车间按 %d 台排满了；干燥、吸料（中央供料）集中到东墙边的原料 / 中央供料区（下一行），模温机、冷水机、粉碎机还没有位置，待注塑部定" % n_cell,
       "Auxiliaries (dryers, mold temperature controllers, chillers, granulators, hopper loaders)",
       "The hall is full with %d machines; drying and conveying (central feeding) go to the raw material & central feeding area along the east wall (next row); "
       "mold temperature controllers, chillers and granulators still have no place, to be decided by Injection Molding" % n_cell, T("按登记表"))
    eq(B26, "原料 / 中央供料区", NEW, "约 %s m²" % r0(RAW["area"]),
       "车间里东墙边南段（北边是模具保养维修、模仓；地面黄线划区，不砌墙）：原料托盘 %d 托、色母 / 嵌件层板架 1 个、集中干燥 %d 套、真空泵 %d 台、分配站 1 个，"
       "管道离地约 %.1f m 横穿车间接到每台机的吸料机；货车停西侧装卸口卸货，地牛沿南横通道、东侧通道运进来。用量没有数据，都是假设（每台约 5 kg/h、两班、开机率七成，一天约 1.6 t，放 3 天）；料种多、要放一周就在南墙外加雨棚放原料"
       % (len(RAW["pallets"]), len(RAW["dryers"]), len(RAW["pumps"]), RAW["pipeH"]),
       "Raw material & central feeding area",
       "The south part of the strip along the east wall of the hall (mold maintenance and the mold store to its north; floor-marked, no walls): %d resin pallets, one masterbatch / insert shelf, "
       "%d central dryers, %d vacuum pumps and one distribution station, with pipes about %.1f m above the floor across the hall to the hopper loader on every machine; trucks unload at the west loading door and pallet trucks bring the resin in along the south cross aisle and the east aisle. "
       "There is no usage data, so all of this is assumed (about 5 kg/h per machine, two shifts, 70 %% uptime, about 1.6 t a day, 3 days' stock); with many grades or a week's stock, add a canopy outside the south wall for the resin"
       % (len(RAW["pallets"]), len(RAW["dryers"]), len(RAW["pumps"]), RAW["pipeH"]), "approx. %s m²" % r0(RAW["area"]))
else:
    eq(B26, "辅机（干燥机、模温机、冷水机、粉碎机、吸料机）", OLD, "按登记表", "车间按 %d 台排满了，辅机没有留位置，放哪里待注塑部定" % n_cell,
       "Auxiliaries (dryers, mold temperature controllers, chillers, granulators, hopper loaders)",
       "The hall is full with %d machines and no space is reserved for auxiliaries; locations to be decided by Injection Molding" % n_cell, T("按登记表"))
eq(B26, "空压机、冷却塔", OLD, "按登记表", "10-29 需求调查：放 26栋楼顶独立房间",
   "Air compressors, cooling tower", "10-29 survey: separate room on the Bldg 26 roof", T("按登记表"))
if vl("26"):
    eq(B26, "垂直输送机", NEW, vl("26"), "楼层间送周转箱，不占货梯；位置示意，楼板开洞要结构复核",
       "Vertical conveyor", "Moves totes between floors without using the freight lift; position indicative, the slab opening needs a structural check")
if E.get("齐套箱对接辊道台（26栋垂直输送机东面）"):
    eq(B26, "齐套箱对接辊道台", NEW, 1, ("垂直输送机东面加一个进箱口：28栋备料区配好的料箱经连廊输送线下层到北头对接台，AMR 取下送到这里侧向放上辊道，送上 26栋2F / 3F；两个进箱口要输送机厂家确认" if LC else
                                        "垂直输送机东面加一个进箱口：AMR 回程带来 28栋齐套区配好的料箱，停在物流通道里侧向放上辊道，送上 26栋2F / 3F；两个进箱口要输送机厂家确认"),
       "Kit-tote docking roller table", ("A second infeed on the east face of the vertical conveyor: kit totes from the Bldg 28 kitting area come back on the lower level of the bridge conveyor to the north docking point, "
                                         "where an AMR picks them up and transfers them sideways onto these rollers, up to Bldg 26 2F / 3F; the two infeeds to be confirmed by the conveyor supplier" if LC else
                                         "A second infeed on the east face of the vertical conveyor: AMRs bring kit totes from the Bldg 28 kitting area on their return trip, stop in the logistics aisle and transfer them sideways onto the rollers, up to Bldg 26 2F / 3F; the two infeeds to be confirmed by the conveyor supplier"))
eq(B26, "隔间（%s）" % "、".join(walls26), BUILD, len(walls26),
   "办公室，墙高 3 m；模仓开放式放模具架，模具保养维修朝模仓敞开，原料 / 中央供料区地面划线，都在东墙边、不砌墙；南端原来的盐雾室、品检室拆掉并进大厅，电房保留",
   "Partitioned rooms (%s)" % ", ".join(T(n) for n in walls26),
   "Offices with 3 m walls; the mold store (open mold racks), mold maintenance (open to the mold store) and the floor-marked raw material / central feeding area along the east wall have no walls; "
   "the former salt-spray and QC rooms at the south end are removed and merged into the hall, the electrical room stays")

acr_h = (SPEC.get("ACR") or {}).get("H", 3.6)
eq(B28, "周转箱货架（机器人专用）", NEW, "%d 排" % n_rack_rows,
   "%s 箱位（%d 层，两头两排单面）；按物料类别分区" % (racks, n_lev),
   "Tote racking (for the storage robots)",
   "%s tote slots (%d levels, the two end rows single-sided); zoned by material category" % (racks, n_lev), "%d rows" % n_rack_rows)
eq(B28, "箱式仓储机器人（ACR）", NEW, n_acr,
   ("按海柔 A42 抱取式画，机身 %.1f m，够 %d 层货架；%d 台注塑机两班仿真跟得上（第 09 节）" % (acr_h, n_lev, n_cell)) if LC else
   "按海柔 A42 抱取式画，机身 %.1f m，够 %d 层货架；台数是按 13 台注塑机定的，%d 台时不够（第 09 节）" % (acr_h, n_lev, n_cell),
   "Tote-handling storage robots (ACR)",
   ("Drawn as the Hai Robotics A42 (clamp type), %.1f m tall, reaching %d rack levels; the two-shift simulation with %d molding machines shows they keep up (section 09)" % (acr_h, n_lev, n_cell)) if LC else
   "Drawn as the Hai Robotics A42 (clamp type), %.1f m tall, reaching %d rack levels; the number was sized for 13 molding machines "
   "and is not enough for %d (section 09)" % (acr_h, n_lev, n_cell))
eq(B28, "入库输送线（上层进满箱、下层回空箱）", NEW, 1,
   ("贴电房北墙；西头接连廊输送线（顶升移载），仓储机器人在 %d 个取箱口取箱；东头空箱回流架 %d 个空箱位，空箱走下层回连廊" if LC else
    "贴电房北墙；AMR 在西头放满箱、取空箱，仓储机器人在 %d 个取箱口取箱；下层 %d 个空箱位") % (n_pick, WMS["STAND"]["cap"]),
   "Inbound conveyor (full totes on the upper level, empties back on the lower)",
   ("Along the north wall of the electrical room; its west end takes over from the bridge conveyor (lift-transfer), storage robots pick at %d pick points; "
    "the empty-tote stand at the east end holds %d empties, which return to the bridge on the lower level" if LC else
    "Along the north wall of the electrical room; AMRs drop full totes and collect empties at the west end, storage robots pick at %d pick points; "
    "%d empty-tote positions on the lower level") % (n_pick, WMS["STAND"]["cap"]))
WS_N = WMS["WORKSTATIONS"][0]["uy"] > 0.5   # 11-18 工作站挪到备料区南边一排、朝北
eq(B28, "拣选 / 备料工作站", NEW, n_ws,
   ("备料区南边一排、朝北，机器人各走一条车道停靠，操作员背后是主通道；每台 2 个箱位、装 RFID 读写器%s" if WS_N else "西侧一排，靠检验区东墙；每台 2 个箱位、装 RFID 读写器%s") % ("；%s 号站兼出货码托" % "、".join(str(i) for i in ship_ws) if ship_ws else ""),
   "Picking / kitting workstations",
   ("One row along the south side of the kitting area, facing north, each robot on its own lane, operators with their backs to the main aisle; two tote positions each, with RFID readers%s" if WS_N else
    "One row on the west side along the east wall of the inspection area; two tote positions each, with RFID readers%s")
   % ("; station %s also palletizes outbound goods" % ", ".join(str(i) for i in ship_ws) if ship_ws else ""))
ACR_N = WMS["CHARGERS"][0].get("via") is not None     # 11-19 起充电桩在北边（经叉车通道旁的支路开进去）
ACR_S = WMS["CHARGERS"][0]["dockLy"] < 3.9            # 11-27 起充电桩在南头原 AMR 间西段（北墙西段拆掉，从南侧通道直着开进去）
eq(B28, "ACR 充电桩", NEW, len(WMS["CHARGERS"]), "北主通道北边、成品仓东墙和叉车通道之间，车头朝西开进去充电" if ACR_N else
   "南头原 AMR 间西段（北墙西段拆掉），车头朝南从南侧通道直着开进去充电" if ACR_S else "南侧通道南边，靠 AMR 间北墙",
   "ACR chargers", "North of the north main aisle, between the finished-goods room's east wall and the forklift aisle; robots drive in nose-first (west) to charge" if ACR_N else
   "West part of the former AMR room at the south end (its north wall there removed); robots drive straight in nose-first (south) from the south aisle" if ACR_S else
   "South side of the south aisle, against the north wall of the AMR room")
if n_fg:
    eq(B28, "成品托盘货架（横梁式 %d 层）" % n_fg_lev, NEW, "%d 托位" % n_fg,
       "西南角 %d 组，带卡板整托存放，巷道 2.05 m；南头接出货装卸区" % n_fg_rack,
       "Finished-goods pallet racking (beam type, %d levels)" % n_fg_lev,
       "%d bays in the SW corner, palletized storage, 2.05 m aisles; the south end opens onto the loading area" % n_fg_rack, "%d pallets" % n_fg)
    if n_pk:
        eq(B28, "整托 / 大件包材托盘货架（横梁式 3 层）", NEW, "%d 托位" % n_pk,
           ("检验区东边 2 格（朝东，叉车在叉车通道里叉）、北段原包材机器人货架处 %d 格（朝西，叉车从北主通道进巷道）" % (n_pk_rack - 2) if n_pk_rack > 2 else "检验区东边 %d 格，朝东，叉车机器人在叉车通道里叉" % n_pk_rack),
           "Pallet racking for full pallets / bulky packaging (beam type, 3 levels)",
           ("2 bays east of incoming inspection (facing east, worked from the forklift aisle) and %d bays where the north packaging robot racks were (facing west, reached from the north main aisle)" % (n_pk_rack - 2) if n_pk_rack > 2 else
            "%d bays east of incoming inspection, facing east; the forklift robot works from the forklift aisle" % n_pk_rack), "%d pallets" % n_pk)
    eq(B28, "叉车机器人（搬整托）", NEW, E.get("叉车机器人（海康 F4U-1000，搬整托）", 1),
       "按海康 F4U-1000 堆高式画：托盘上架、下架、装卸货车；不出门，在西南门里从车尾叉取。另配 1 台人工电动堆高车备用",
       "Forklift robot (pallet handling)",
       "Drawn as the Hikrobot F4U-1000 stacker: puts pallets away, retrieves them and loads / unloads trucks; it stays inside and works from the truck tail "
       "at the SW door. One manual electric stacker is kept as backup")
if n_bat_shelf:
    eq(B28, "中型层板货架（电池仓）", NEW, n_bat_shelf, "电池仓里，防静电", "Medium-duty shelving (battery store)", "In the battery store, ESD-safe")
eq(B28, "RFID 出入库门", NEW, 2, "西北卷帘门进料（去 26栋 的整托也从这里出，读写器分方向、和收货错开时段）、西南门出货；周转箱和托盘贴 RFID 标签，不用手持 PDA"
   if E.get("齐套料箱架（两层流利架）") else "西北卷帘门只进、西南门只出；周转箱和托盘贴 RFID 标签，不用手持 PDA",
   "RFID dock-door portals", "NW roller door for incoming material (pallets for Bldg 26 also leave here: the readers tell direction, outside receiving hours), SW door for shipping; "
   "totes and pallets carry RFID tags, no handheld scanners" if E.get("齐套料箱架（两层流利架）") else "NW roller door in only, SW door out only; totes and pallets carry RFID tags, no handheld scanners")
if vl("28"):
    eq(B28, "垂直输送机", NEW, vl("28"), "备料区旁，把齐套料箱送到 2F 产线（11-17 起只到 2F，3F 试产、实验走货梯）；位置示意，楼板开洞要结构复核",
       "Vertical conveyor", "Beside the kitting area, takes kit totes up to the 2F lines (from 17 Nov it stops at 2F; 3F pilot runs and the lab use the freight lift); position indicative, the slab opening needs a structural check")
eq(B28, "封箱机、码垛位、缠膜机（2F 包装车间线尾）", NEW, "2 / 2 / 1", "每条包装台北头一台封箱机；FQC 区北边码垛 / 缠膜区：人工码托配升降台、转盘式缠膜机。整批进 1F 托盘货架的码托缠膜下楼，零散小件装推车下楼进机器人货架",
   "Carton sealers, palletizing positions, stretch wrapper (2F packing line ends)", "One carton sealer at the north end of each packing bench; palletizing / wrapping area north of the FQC zone: manual with lift tables, turntable stretch wrapper. "
   "Whole lots for the 1F pallet racking go down palletized and wrapped; loose small cartons go down on trolleys into the robotic racking", "2 / 2 / 1")
eq(B26, "封箱机、码垛位、缠膜机（3F 包装车间2 线尾）", NEW, "2 / 2 / 1", "每条包装台北头一台封箱机；FQC 区北边码垛 / 缠膜区：人工码托配升降台、转盘式缠膜机。成品码托缠膜后坐货梯下 1F，经 1F 室内连廊去 28栋 成品仓（11-19 改走连廊）",
   "Carton sealers, palletizing positions, stretch wrapper (3F packaging room 2)", "One carton sealer at the north end of each packing bench; palletizing / wrapping area north of the FQC zone: manual with lift tables, turntable stretch wrapper. "
   "Finished goods are palletized and wrapped, then go down by freight lift and through the 1F indoor link to the Bldg 28 FG room (indoor route since 19 Nov)", "2 / 2 / 1")
if E.get("齐套料箱架（两层流利架）"):
    eq(B28, "齐套料箱架 / 齐套推车", NEW, "%d / %d" % (E.get("齐套料箱架（两层流利架）", 0), E.get("齐套推车", 0)),
       "备料区：两层流利架放去 28栋楼上的齐套料箱（上层 2F、下层 3F），推车装整单的料走货梯；数量按图上的位，够不够按生产订单核算",
       "Kit tote rack / kit trolleys",
       "Kitting area: a two-level flow rack holds kit totes for the Bldg 28 upper floors (top level 2F, bottom 3F); trolleys carry whole kits by freight lift; quantities are the positions on the plan, to be checked against production orders",
       "%d / %d" % (E.get("齐套料箱架（两层流利架）", 0), E.get("齐套推车", 0)))
EMPTY_N = E.get("楼上空箱缓存架（备料区）") or E.get("楼上空箱缓存架（齐套区）")   # 11-18 齐套区改回备料区
if EMPTY_N:                     # 11-17 楼上空箱回流（建议）
    eq(B28, "楼上空箱缓存架", NEW, EMPTY_N,
       "2 号站东南、大件包材巷道北头（11-19 工作站东移后挪过来）：28栋楼上用完的空箱经垂直输送机下到 1F（同一个口，双向，要输送机厂家确认）放这里，两层约 16 箱；"
       "2 号站配齐套料箱先用，满了多出来的给 3 号站上架用，再多的由仓储机器人带到空箱回流架，" + ("经输送线下层回 26栋 注塑机" if LC else "AMR 带回注塑机"),
       "Upstairs empty-tote buffer rack",
       "South-east of workstation 2, at the north end of the bulky-packaging aisle (moved there 19 Nov when the workstations shifted east): empties from the Bldg 28 upper floors come down the vertical conveyor to 1F (same port, both ways, to be confirmed by the conveyor supplier) "
       "and wait here, two levels, about 16 totes; workstation 2 uses them first for kit totes, surplus goes to workstation 3 for put-away, and any more is taken by a storage robot "
       "to the empty-tote stand and " + ("back to the molding machines on the lower level of the conveyors" if LC else "back to the molding machines by AMR"))
eq(B28, "仓储管理系统（WMS）", OWN, 1, "已开发，现在以仿真模式运行；选定机器人厂家后接它的调度系统",
   "Warehouse management system (WMS)",
   "Developed; currently running in simulation mode; will connect to the robot vendor's fleet management system once a vendor is chosen")
eq(B28, "隔间（%s）" % "、".join(walls28), BUILD, len(walls28),
   ("检验区用隔断围起来；成品仓、电子仓防静电房单独隔墙；电池仓两面防火隔墙、防爆空调；洗手间新建在货梯东边。收货、备料、装卸区只在地面画线" if "成品仓" in walls28 else
    "检验区用隔断围起来；电池仓两面防火隔墙、防爆空调；洗手间新建在货梯东边。成品仓、收货、备料、装卸区只在地面画线"),
   "Partitioned rooms (%s)" % ", ".join(T(n) for n in walls28),
   ("The inspection area is enclosed by partitions; the finished-goods room and the electronics ESD room are walled; the battery store has fire-rated walls on two sides and explosion-proof A/C; "
    "a new toilet is built east of the freight lift. Receiving, kitting and the loading area are floor-marked only" if "成品仓" in walls28 else
    "The inspection area is enclosed by partitions; the battery store has fire-rated walls on two sides and explosion-proof A/C; a new toilet is built "
    "east of the freight lift. The finished goods store, receiving, kitting and loading areas are floor-marked only"))
if LC:   # 11-21 连廊改双层辊道输送线：AMR 只在 26栋 跑
    eq(B26, "搬运 AMR", NEW, n_amr,
       "按海柔 A3-G 托举式画，只在 26栋 跑：单向环线一圈约 %d m，参观通道取满箱、放空箱，北头对接台把满箱放上输送线、取下空箱和齐套料箱；"
       "%d 台注塑机两班仿真 %d 台忙碌约 66 %%（第 09 节）" % (round(loop_len, -1), n_cell, n_amr),
       "Transport AMRs",
       "Drawn as the Hai Robotics A3-G (lifting type), inside Bldg 26 only: a one-way loop of about %d m, collecting full totes and leaving empties in the visitor aisle, "
       "putting full totes on the conveyor and taking off empties and kit totes at the north docking point; in the two-shift simulation with %d machines the %d AMRs are busy about 66 %% of the time (section 09)"
       % (round(loop_len, -1), n_cell, n_amr))
    eq(B26, "AMR 充电位", NEW, len(WMS["AMR_QUEUE"]), "26栋 东南角，东侧通道东边一排，车头朝东充电",
       "AMR charging bays", "SE corner of Bldg 26, a row east of the east aisle, nose to the east")
    eq(BOTH, "连廊双层辊道输送线", NEW, 1,
       "26栋 北头对接台 → 连廊 → 28栋 入库输送线西头（顶升移载），约 %s m、宽约 0.8 m；上层满箱去 28栋，下层空箱和齐套料箱回 26栋；"
       "卷帘下做断开段、火警时先清空；速度、顶升移载、两栋地坪高差待输送线厂家" % r1(LC["len"]),
       "Two-level roller conveyor in the bridge",
       "Bldg 26 north docking point → bridge → west end of the Bldg 28 inbound conveyor (lift-transfer), about %s m long and 0.8 m wide; full totes to Bldg 28 on the upper level, "
       "empties and kit totes back to Bldg 26 on the lower; a break section under each fire shutter, cleared first on a fire alarm; speed, lift-transfer and the floor-level difference "
       "between the buildings to be confirmed by the conveyor supplier" % r1(LC["len"]))
    eq(BOTH, "连廊（直的，东侧输送线 + 西侧地牛道）", BUILD, 1,
       "钢结构 + 采光板，门洞 %.2f m、外宽约 %s m、长约 %s m；东侧装双层辊道输送线，西边一条地牛 / 人行道（26栋 楼上的成品托走这里），中间建议做护栏" % (link_w, r1(link_out), r0(link_len)),
       "Bridge (straight, conveyor on the east side + pallet-truck lane on the west)",
       "Steel structure + translucent panels, %.2f m openings, about %s m overall width, about %s m long; the two-level roller conveyor along the east side and a "
       "pallet-truck / walking lane on the west side (finished-goods pallets from Bldg 26 upstairs), guard rail recommended between them" % (link_w, r1(link_out), r0(link_len)))
    eq(BOTH, "门洞 + 防火卷帘", BUILD, len(doors) or 2,
       "26栋北墙、28栋南墙各一处，门宽 %.2f m；输送线穿过门洞，按防火卷帘考虑：平时收起，火警时输送线先清空卷帘下那一段再落下，以消防设计为准" % link_w,
       "Wall openings + fire shutters",
       "One each in the Bldg 26 north wall and the Bldg 28 south wall, %.2f m wide; as the conveyor passes through, fire shutters are assumed: normally open, and on a fire alarm "
       "the conveyor clears the section under the shutter before it comes down; subject to the fire design" % link_w)
else:
    eq(BOTH, "搬运 AMR", NEW, n_amr,
       "按海柔 A3-G 托举式画，每趟 1 个满箱，来回一趟约 %d m；台数是按 13 台注塑机定的，%d 台时每小时只能带走约 85 箱、要约 150 箱（仿真，第 09 节）"
       % (round(loop_len, -1), n_cell),
       "Transport AMRs",
       "Drawn as the Hai Robotics A3-G (lifting type), one full tote per trip, about %d m per round trip; the number was sized for 13 molding machines; "
       "with %d machines they move only about 85 totes per hour against about 150 needed (simulation, section 09)" % (round(loop_len, -1), n_cell))
    eq(BOTH, "AMR 充电位", NEW, len(WMS["AMR_QUEUE"]),
       "28栋南端 AMR 间，靠南墙%s" % ("；西头另留 %d 个车位" % n_spare if n_spare else ""),
       "AMR charging bays",
       "In the AMR room at the south end of Bldg 28, against the south wall%s" % ("; %d spare bays at the west end" % n_spare if n_spare else ""))
    eq(BOTH, "AGV 连廊（直的，进出两条车道 + 地牛道）", BUILD, 1,
       "钢结构 + 采光板，门洞 %.2f m、外宽约 %s m、长约 %s m；进、出各一条 AMR 车道，西边一条地牛 / 人行道（26栋 楼上的成品托走这里），中间建议做护栏" % (link_w, r1(link_out), r0(link_len)),
       "AGV bridge (straight, two lanes + pallet-truck lane)",
       "Steel structure + translucent panels, %.2f m openings, about %s m overall width, about %s m long; one AMR lane each way plus a "
       "pallet-truck / walking lane on the west side (finished-goods pallets from Bldg 26 upstairs), guard rail recommended between them" % (link_w, r1(link_out), r0(link_len)))
    eq(BOTH, "门洞 + 防火分隔", BUILD, len(doors) or 2,
       "26栋北墙、28栋南墙各一处，门宽 %.2f m；仓库一侧可能要防火墙 + 甲级防火门，以消防设计为准" % link_w,
       "Wall openings + fire separation",
       "One each in the Bldg 26 north wall and the Bldg 28 south wall, %.2f m wide; the warehouse side may need a fire wall + Class A fire door, "
       "subject to the fire design" % link_w)
eq(BOTH, "两院之间围墙整道拆除", BUILD, 1, "约 %s m（实测图），两栋之间成一个院子" % r0(WMS["YARD_WALL_REMOVED"]["len"]), "Remove the whole wall between the two yards", "About %s m (contractor's survey); the space between the buildings becomes one yard" % r0(WMS["YARD_WALL_REMOVED"]["len"]))

# ---------------------------------------------------------------- 功能区面积：需求（10-29 需求调查）vs 本稿


def zslots(k, zh):
    """货架里某一类的箱位数，写成「（480 箱位）」/「 (480 slots)」；数据里没有这一类就返回空串。"""
    if k not in cat:
        return ""
    return ("（%s 箱位）" if zh else " (%s slots)") % fmt(cat[k]["slots"])


ROOM_NOTE = {   # 房间名 → (说明, 英文说明, 英文名或 None)；这里没列到的房间只显示名称和面积，不会报错
    "成品仓": (("单独一间（隔墙）：西南角到检验区南墙，横梁式托盘货架 %d 层共 %d 托位，带卡板整托存放；南墙两樘快速门通出货装卸区，东墙在北主通道西头开 AGV 门，叉车机器人经叉车通道接货梯（楼上下来的成品）" % (n_fg_lev, n_fg)
               if any(r["name"] == "成品仓" and r["kind"] == "wall" for r in WMS["ROOMS28"]) else "西南角，横梁式托盘货架 %d 层共 %d 托位，带卡板整托存放；装车在南边的出货装卸区" % (n_fg_lev, n_fg)),
               ("A walled room from the SW corner up to the inspection area: beam pallet racking, %d levels, %d pallet positions, palletized storage; two fast doors in the south wall to the loading area, "
                "an AGV door in the east wall at the west end of the north main aisle, through which the forklift robot reaches the freight lift via the forklift aisle (finished goods from upstairs)" % (n_fg_lev, n_fg)
                if any(r["name"] == "成品仓" and r["kind"] == "wall" for r in WMS["ROOMS28"]) else
                "SW corner: beam pallet racking, %d levels, %d pallet positions, palletized storage; trucks are loaded in the loading area to the south" % (n_fg_lev, n_fg)), None),
    "电子仓": (("单独一间防静电房：东北角、电池仓南边（隔着电池仓通道，不合成一间），机器人货架北段最东两条巷道（三面货架）整条围起来%s，西墙离货架 0.5 m、东边是外墙，南墙两樘快速卷帘门走机器人，北墙一樘人员门（申请进入、和机器人联锁）；防静电地坪、接地，只这一间控温湿度"
                if any(r["name"] == "电子仓防静电房" for r in WMS["ROOMS28"]) else "不单独隔间：机器人货架里划一个电子区%s，料箱和工作站做防静电") % zslots("电子仓", True),
               ("Separate ESD room in the NE corner, south of the battery store (across the battery-store passage, not merged with it): the two easternmost aisles of the north racking section (three rack faces) are enclosed end to end%s, "
                "the west wall 0.5 m off the racks and the exterior wall on the east, two high-speed roller doors in the south wall for the robots and one staff door in the north wall (request-to-enter, interlocked with the robots); ESD floor and grounding, climate control for this room only"
                if any(r["name"] == "电子仓防静电房" for r in WMS["ROOMS28"]) else "No separate room: an electronics zone inside the robotic racking%s; ESD-safe totes and workstations")
               % zslots("电子仓", False), None),
    "半成品仓": ("不单独隔间：和五金合用一个货架区%s" % zslots("五金 / 半成品", True),
                 "No separate room: shares a racking zone with hardware%s" % zslots("五金 / 半成品", False), None),
    "电池仓": ("东北角，南、西两面防火隔墙，防爆空调；锂电池存放要消防设计确认；通道南边是电子仓防静电房（不相通）",
               "NE corner: fire-rated walls on the south and west sides, explosion-proof A/C; lithium battery storage to be confirmed by the fire design; the electronics ESD room is south of its passage (no connection)", None),
    "塑胶仓": ("机器人货架区（含主通道、充电和待命位）：%d 排 × %d 层共 %s 箱位，塑胶、五金、电子、线材、硅胶、包材和装得进箱的成品都进货架"
               % (n_rack_rows, n_lev, racks),
               "Robotic racking area (including main aisles, charging and standby positions): %d rows × %d levels, %s tote slots; plastics, hardware, "
               "electronics, cables, silicone parts, packaging and finished goods that fit a tote all go into the racking" % (n_rack_rows, n_lev, racks), None),
    "收货区": ("西北卷帘门里（RFID 入库门，只进）", "Inside the NW roller door (RFID in-gate, in only)", None),
    "检验区": ("来料检验，用隔断围起来，贴西墙，门朝北对收货区",
               "Incoming inspection, enclosed by partitions on the west wall, door facing north to receiving", None),
    "备料区": (("正对货梯门和垂直输送机；按工单配齐，按去向分地面位（28栋楼上的料箱架、推车、整托，去 26栋 的整托 / 推车）；南边一排是 3 台工作站（朝北，兼仓库办公）；去 26栋 的料箱由仓储机器人送上输送线回程层、AMR 带过去"
               + ("；28栋楼上用完的空箱经垂直输送机下来，放空箱缓存架给 2 号站再用（11-17 建议）" if EMPTY_N else "")
               if any(r["name"] in ("齐套区", "备料区") for r in WMS["ROOMS28"]) and WMS.get("KIT28") else "备料 / 发料区，正对货梯门和垂直输送机"),
              ("Kitting area: facing the freight lift door and the vertical conveyor; kits are assembled per work order and staged by destination "
               "(tote rack, trolleys and pallets for the Bldg 28 upper floors; pallets / trolleys for Bldg 26); the 3 workstations stand in a row along its south side (facing north, doubling as the warehouse office); kit totes for Bldg 26 go by storage robot onto the conveyor return lane and ride the AMR"
               + ("; empties from the Bldg 28 upper floors come down the vertical conveyor to a buffer rack and are reused by workstation 2 (proposed 17 Nov)" if EMPTY_N else "")
               if any(r["name"] in ("齐套区", "备料区") for r in WMS["ROOMS28"]) and WMS.get("KIT28") else "Kitting / issue area, facing the freight lift door and the vertical conveyor"), None),
    "仓库办公区": ("并入工作站操作区", "Merged into the workstation operator area", None),
    "出货装卸区": ("西南门里：厢式货车倒车把车尾停在门口，叉车机器人在门里装卸；地面备货位 6 托；中间那块是退货区",
                   "Inside the SW door: box trucks back up to the door and the forklift robot loads / unloads from inside; floor staging for 6 pallets; the returns area is in the middle",
                   "Loading area (shipping)"),
    "退货区": ("客户退货、召回品；出货装卸区中间、中排托盘货架南头前面，2–4 托，地面红线划区（规范第二十九条），不占备货位",
               "Customer returns and recalls; in the middle of the loading area, in front of the middle pallet-rack row, 2–4 pallets, red floor lines (GMP Art. 29); no staging positions lost",
               "Returns area"),
    "不合格品区": ("来料判退、生产退回的不合格品和待报废品；收货区北边贴楼梯间南墙，3 托一排，离检验区北门约 4.5 m，地面红线划区（规范第二十九、八十八条）",
                   "Incoming rejects, nonconforming product returned from production and items awaiting scrapping; north strip of receiving against the stair core, 3 pallets, "
                   "about 4.5 m from the inspection door, red floor lines (GMP Arts. 29 and 88)", "Nonconforming store"),
    "整托 / 大件包材区": ("进不了周转箱的整托和大件包材，地面托盘位（11-18 挪到原工作站操作区，检验区东边，叉车机器人从叉车通道叉取）", "Full pallets and bulky packaging that do not fit a tote; floor pallet positions (moved on 18 Nov to the former workstation strip east of inspection; the forklift robot picks them from the forklift aisle)",
                          "Full-pallet / bulky packaging area"),
    "AMR 排队充电 / 入库输送线": ("南端中间那一间：AMR 从连廊直进直出，%d 个充电位；输送线贴电房北墙" % len(WMS["AMR_QUEUE"]),
                                  "The middle room at the south end: AMRs drive straight in and out from the bridge, %d charging bays; the conveyor runs "
                                  "along the north wall of the electrical room" % len(WMS["AMR_QUEUE"]), "AMR queuing / charging and inbound conveyor"),
    "南侧通道": (("货架南头的通道，西接出货装卸区；仓储机器人在这里从入库输送线的取箱口取箱、往空箱回流架放空箱" if ACR_N else
                  "货架南头的通道，西接出货装卸区；仓储机器人在这里取箱、放空箱、待命，从这里直着开进南边的 ACR 充电区" if ACR_S else "货架南头的通道，西接出货装卸区；南半边是仓储机器人待命、充电位"),
                 ("Aisle at the south end of the racking, joining the loading area on the west; storage robots pick totes from the inbound conveyor and leave empties on the empty-tote stand here" if ACR_N else
                  "Aisle at the south end of the racking, joining the loading area on the west; storage robots pick totes, leave empties and wait here, and drive straight from it into the ACR charging area to the south" if ACR_S else
                  "Aisle at the south end of the racking, joining the loading area on the west; storage-robot standby and charging on its south half"),
                 "South aisle"),
    "入库输送线 / 连廊输送线接入": ("南端中间那一间：连廊输送线从南墙门洞进来，顶升移载接入库输送线（贴电房北墙，上层满箱、下层空箱）；AMR 不进 28栋，地牛 / 行人走西边",
                                    "The middle room at the south end: the bridge conveyor comes in through the south-wall opening and transfers onto the inbound conveyor (along the north wall of the electrical room, "
                                    "full totes above, empties below); AMRs do not enter Bldg 28, pallet trucks and people use the west side", "Inbound conveyor / bridge conveyor entry"),
    "ACR 充电区": (("南头原 AMR 间西段（北墙西段拆掉、东边护栏）：%d 个充电桩贴南外墙，仓储机器人车头朝南从南侧通道直着开进去充电" if ACR_S else
                    "北主通道北边、成品仓东墙和叉车通道之间：%d 个充电桩，仓储机器人车头朝西开进去充电") % len(WMS["CHARGERS"]),
                   ("West part of the former AMR room at the south end (north wall there removed, guardrail on the east): %d chargers against the south outer wall, robots drive straight in nose-first (south) from the south aisle" if ACR_S else
                    "North of the north main aisle, between the finished-goods room's east wall and the forklift aisle: %d chargers, robots drive in nose-first (west)") % len(WMS["CHARGERS"]),
                   "Storage-robot charging area"),
    "大件包材区": ("进不了周转箱的大件包材和整托：横梁式托盘货架 3 层共 %d 托位，在叉车通道两边，叉车机器人叉取" % n_pk,
                   "Bulky packaging and full pallets that do not fit a tote: beam pallet racking, 3 levels, %d positions on both sides of the forklift aisle, served by the forklift robot" % n_pk,
                   "Bulky packaging area"),
    "叉车通道": ("宽 ≥ 2.4 m：叉车机器人从成品仓东墙的 AGV 门经这里到货梯和大件包材区",
                 "At least 2.4 m wide: the forklift robot runs from the AGV door in the finished-goods room's east wall to the freight lift and the bulky packaging area", "Forklift aisle"),
    "通道（检验区东边）": ("检验区东边的人行 / 地牛通道", "Walking / pallet-truck passage east of the inspection area", "Passage (east of inspection)"),
    "工作站操作区": ("%d 台工作站在备料区东南一排、朝北，操作员站在这里" % n_ws, "The %d workstations in a row at the SE side of the kitting area, facing north; operators stand here" % n_ws, "Workstation operator area"),
    "成品待放行区": ("成品仓南头：等放行的成品托，地面划线", "South end of the finished-goods room: pallets awaiting release, floor-marked", "FG awaiting release"),
    "化学品仓": ('楼东南角外、贴东院墙的现有小房（北间，原顶 4.6 m），净约 3.9 × 3.9 m、15.1 ㎡，西墙离 28栋东墙 1.6 m，和楼里其他区域完全分开；西墙现成的 1.8 m 门洞装常闭甲级防火门，门口挡液坎；里面放防爆柜 / 化学品柜和防漏托盘，做机械排风、防爆灯；洗眼器装在门外北边，水从 26栋 室外厕所接，约 15 m。两栋之间被连廊隔开，进出从 26栋 东边那条通道（约 2.5 m 宽）绕过来，用地牛 / 手推车。易燃品存量等 SDS 和消防设计确认',
                 'The existing small outbuilding outside the SE corner, against the east yard wall (north room, original ceiling 4.6 m): about 3.9 × 3.9 m clear, 15.1 m², its west wall 1.6 m from the east wall of Bldg 28, fully separate from the other areas; a self-closing class-A fire door in the existing 1.8 m opening in the west wall, with a spill kerb; flammable-storage / chemical cabinets and spill pallets inside, mechanical exhaust and explosion-proof lighting; eyewash outside, north of the door, about 15 m of pipe from the Bldg 26 outdoor toilets. The link cuts the yard between the two buildings, so goods come round the east side of Bldg 26 (a path about 2.5 m wide) by pallet truck / hand cart. Flammable quantities await the SDS and the fire design',
                 "Chemical store (outbuilding)"),   # 11-19g 搬到楼外东南角小房
    "电池仓通道": ("去电池仓的通道，防静电房北墙的人员门也开在这里；也是东北角的疏散路线，不堆货",
                   "Access to the battery store; the ESD room's staff door also opens onto it; also the escape route from the NE corner; kept free of goods", "Battery store access aisle"),
    "洗手间": ("新建，货梯东边、楼上洗手间正下方", "New, east of the freight lift, directly below the toilets upstairs", None),
}
ROWS, ROWS_EN = [], []
need28 = area28 = 0.0
for r in REQ:
    if r.get("dept") != "仓库" or "28栋1F" not in str(r.get("req_floor")):
        continue
    name, need, a = r["room"], r.get("need") or 0, r.get("area") or 0
    note, note_en, name_en = ROOM_NOTE.get(name, ("", "", None))
    need28 += need
    area28 += a
    if r.get("status") == "智能仓储代替":
        zh, en, a_zh, a_en, short = "塑胶仓 → 智能仓储", T("塑胶仓 → 智能仓储"), "约 " + r0(a), "approx. " + r0(a), False
    elif r.get("status") == "并入其他区" or not a:
        zh, en, a_zh, a_en, short = name, name_en or T(name), "并入货架", "in the racking", False
    else:
        zh, en, a_zh, a_en, short = name, name_en or T(name), r0(a), r0(a), a < need - 3
    ROWS.append([zh, need or "—", a_zh, short, note])
    ROWS_EN.append([en, need or "—", a_en, short, note_en])
ROWS.append(["五金、线材、包材、包材1、硅胶、布料、不良品仓", "—", "—", False,
             "需求表没填面积，算在塑胶仓 800 m² 里；小件按类别分区进机器人货架，进不了箱的整托和大件放整托 / 大件包材区"])
ROWS_EN.append([T("五金、线材、包材、包材1、硅胶、布料、不良品仓"), "—", "—", False,
                "No area given in the survey; counted within the 800 m² plastics store; small items go into the robotic racking by category, "
                "full pallets and bulky items that do not fit a tote go to the full-pallet / bulky packaging area"])
extra28 = 0.0
for r in WMS["ROOMS28"]:                                # 需求表之外的分区：没有 need、也不是现有楼梯电房
    if r["kind"] == "core" or "need" in r or r["name"] == "电子仓防静电房":   # 11-17 防静电房就是需求表的「电子仓」那一行
        continue
    note, note_en, name_en = ROOM_NOTE.get(r["name"], ("", "", None))
    extra28 += r.get("area", 0)
    ROWS.append([r["name"], "—", r0(r.get("area", 0)), False, note])
    ROWS_EN.append([name_en or T(r["name"]), "—", r0(r.get("area", 0)), False, note_en])
CHo = WMS.get("CHEM28") or {}
if CHo.get("outdoor"):                                  # 11-19g 化学品仓在楼外东南角小房（不在 ROOMS28 里）：单列一行，面积不算进楼里的 extra28
    _q = CHo["rect"]
    _note, _note_en, _name_en = ROOM_NOTE["化学品仓"]
    ROWS.append(["化学品仓（楼外）", 15, r0((_q[2] - _q[0]) * (_q[3] - _q[1])), False, _note])
    ROWS_EN.append([_name_en, 15, r0((_q[2] - _q[0]) * (_q[3] - _q[1])), False, _note_en])
hall26 = next((r.get("area") for r in REQ if r.get("room") == "注塑车间" and "26栋1F" in str(r.get("floor"))), None)

# 楼上需求表、要拍板的事：逐字段翻译（共用术语 → 本页词表）


def t_or(s, alt):
    """有英文就用；没有就用 alt，并且不记进缺失清单。"""
    n = len(I._MISSING)
    v = T(s)
    if len(I._MISSING) > n:
        del I._MISSING[n:]
        return alt
    return v


REQ_EN = []
for r in REQ:
    e = {k: (v if k == "note" else T(v)) for k, v in r.items()}
    # 仓库 28栋1F 那几行的说明带着算出来的箱位数，每次重排都会变，词表跟不上：英文用上面功能区表的那句（同一件事的短说法）
    alt = ROOM_NOTE.get(r.get("room"), ("", "", None))[1] if r.get("dept") == "仓库" and "28栋1F" in str(r.get("req_floor")) else None
    e["note"] = t_or(r.get("note"), alt) if alt else T(r.get("note"))
    REQ_EN.append(e)
# 一层的几件事（29 台注塑机的搬运能力、仓库容量、成品托盘货架、货车进出）在第 09 节写，不放进「楼上要拍板的事」这张表
DEC_1F = ("26栋注塑机", "28栋货车进出", "28栋成品托盘货架", "28栋仓库容量")
DEC = [d for d in FD["decisions"] if not str(d.get("item", "")).startswith(DEC_1F)]
DEC_EN = [{k: T(v) for k, v in d.items()} for d in DEC]

IMG26_NOTE = "（图上 26栋还是 %s 台时的排法，%d 台的图待重出）" % (IMG26_N, n_cell) if IMG26_OLD else ""
IMG26_NOTE_EN = (" (the picture still shows Bldg 26 with %s machines; the %d-machine picture is to be re-rendered)"
                 % (IMG26_N, n_cell)) if IMG26_OLD else ""

J = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
tpl = open(os.environ.get("RT_PAGE_TPL") or os.path.join(WEB, "生产布局v2.template.html"), encoding="utf-8").read()   # RT_PAGE_TPL：试跑时换一份模板
FILL = OrderedDict([   # 模板占位符 → 值（长的名字排在它的前缀前面）
    ("__EQ_JSON__", J(EQ)), ("__EQ_EN_JSON__", J(EQ_EN)), ("__ROOMS_JSON__", J(ROWS)), ("__ROOMS_EN_JSON__", J(ROWS_EN)),
    ("__N_CELL__", str(n_cell)), ("__N_OLD__", str(n_old)), ("__N_NEW__", str(n_st("新增"))),
    ("__N_RES__", str(n_st("未来增量"))), ("__N_EXP__", str(n_st("扩产新增"))),
    ("__ROW_A__", str(n_row("上排"))), ("__ROW_B__", str(n_row("下排"))), ("__ROW_C__", str(n_row("第三排"))),
    ("__RACK_ROWS__", str(n_rack_rows)), ("__RACK_LEVELS__", str(n_lev)), ("__RACK__", racks),
    ("__N_ACR__", str(n_acr)), ("__N_AMR__", str(n_amr)), ("__N_WS__", str(n_ws)),
    ("__FG_BOX__", fmt(round(n_fg * cartons, -2))), ("__FG_LEVELS__", str(n_fg_lev)), ("__FG__", str(n_fg)), ("__CARTONS__", str(cartons)),
    ("__SLOT_NEED__", fmt(round(slot_need, -2))),
    ("__NEED28__", fmt(need28)), ("__AREA__", fmt(round(area28, -1))), ("__EXTRA28__", fmt(round(extra28, -1))),
    ("__HALL26__", fmt(round(hall26, -1)) if hall26 else "—"),
    ("__LINK_W__", "%.2f" % link_w), ("__LINK_LEN__", r0(link_len)), ("__LINK_OUT__", r1(link_out)), ("__GAP_W__", r1(gap_w)),
    ("__LC_LEN__", r0(LC["len"]) if LC else "—"), ("__LOOP__", "%d" % round(loop_len, -1)),
    ("__BEAM1__", "%g" % BC.get("F1", 0)), ("__BEAM2__", "%g" % BC.get("F2", 0)), ("__BEAM3__", "%g" % BC.get("F3", 0)),
    ("__IMG26_NOTE_EN__", IMG26_NOTE_EN), ("__IMG26_NOTE__", IMG26_NOTE),
    ("__DATE__", datetime.date.today().isoformat()),
])
html = tpl
for k, v in FILL.items():
    html = html.replace(k, v)
cnt = lambda st: sum(1 for r in REQ if r["status"] == st)
cap1 = next(iter(FD["floors"].values()))["cap"]
html = (html.replace("__REQ_JSON__", J(REQ)).replace("__REQ_EN_JSON__", J(REQ_EN))
        .replace("__DEC_JSON__", J(DEC)).replace("__DEC_EN_JSON__", J(DEC_EN))
        .replace("__REQ_OK__", str(cnt("按需求"))).replace("__REQ_N__", str(len(REQ))).replace("__REQ_SHORT__", str(cnt("面积不足")))
        .replace("__REQ_TBD__", str(cnt("待定"))).replace("__UP_NEED__", format(FD["up_need"], ",.0f"))
        .replace("__UP_CAP1__", format(cap1, ",.0f")).replace("__UP_CAP__", format(FD["up_cap"], ",.0f")))
for dst in EN_MISSING:                                    # 没有英文图：英文模式下用中文图
    attr = ' data-src-en="layout2/%s.jpg"' % dst
    assert attr in html, attr
    html = html.replace(attr, "")
left = sorted(set(w.strip('<>",;:()') for w in html.replace("__proto__", "").split() if "__" in w))
assert not left, "模板里还有没替换的占位符：%s" % left[:8]
for name in ("生产布局v2.html", "稔田生产布局.html"):       # 两个文件名是同一页（后一个是早先的文件名）
    tmp = os.path.join(PAGE_OUT, name + ".tmp")
    open(tmp, "w", encoding="utf-8", newline="").write(html)
    os.replace(tmp, os.path.join(PAGE_OUT, name))
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
       "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
       "img-src 'self' data: blob:; connect-src 'self'")
SHELL = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" '
         'content="width=device-width, initial-scale=1, viewport-fit=cover">'
         f'<meta http-equiv="Content-Security-Policy" content="{CSP}"><style>:root{{color-scheme:light}}'
         'body{margin:0;font:14px system-ui}img{max-width:100%}[hidden]{display:none!important}</style></head><body>')
tmp = os.path.join(PAGE_OUT, "_preview_layout_v2.html.tmp")
open(tmp, "w", encoding="utf-8", newline="").write(SHELL + html + "</body></html>")
os.replace(tmp, os.path.join(PAGE_OUT, "_preview_layout_v2.html"))
print("ok%s" % ("（试跑，写到 %s）" % PAGE_OUT if TRIAL else ""), len(EQ), "rows,", len(ROWS), "room rows;",
      "注塑机 %d 台 %s；箱位 %s，托位 %d；需求 %.0f / 本稿 %.0f + 其它分区 %.0f m²;" % (
          n_cell, dict((k, len(v)) for k, v in by_st.items()), racks, n_fg, need28, area28, extra28),
      sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) // 1024, "KB images")
if IMG26_OLD:
    print("注意：26栋效果图是 %s 台时渲染的，现行 %d 台；图注里已加说明，重出效果图后说明自动消失" % (IMG26_N, n_cell))
if EN_MISSING:
    print("英文模式下仍用中文图：", ", ".join(EN_MISSING))
if I.missing():
    print("警告：%d 条没有英文，英文模式下会显示中文（补到 模型/i18n_layout_en.py）：" % len(I.missing()))
    for s in I.missing():
        print("   ", s)
