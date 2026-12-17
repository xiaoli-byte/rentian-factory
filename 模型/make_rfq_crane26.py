# -*- coding: utf-8 -*-
"""26栋1F 注塑车间 3 台电动双梁行车：给行车厂家的询价技术要求（2026-12-04 用户「行车要告诉我做行车所需要的参数：长宽高等等」「我要给行车厂家的，说中文」）。
2026-12-10 改双梁（用户「要做双梁的，保证高度」）：双梁 + 超低空小车，葫芦在两根主梁之间，限制改成「行车最高点（含小车）≤ 主梁顶限值」，吊钩 ≥ 原值为下限、请厂家做到尽量高。
数从哪来（不写死）：模型/_wms_layout_data.py（layout.ts 导出）——CRANE26（跨度、轨道、行程、吊钩极限、标高、支撑点：牛腿 / 钢柱）、
COLS26（柱截面、柱面）、CEIL26（洁净吊顶底）、BEAM_CLEAR（最低梁底）、ROOMS26（模仓模具架、保养台）、cells（每排机台吨位）。
给厂家看的：不写内部坐标（lx / ly）、不写内部讨论，只写尺寸、标高、数量和要厂家答复的事；报价栏留空由厂家填，不放内部参考价。
模具重量我方没有实测，按布局里的模具外形估（实心钢 7.85 t/m³），写明「暂按、待我方书面确认」；行车 3 请厂家 3 t / 5 t 两种都报。
出：搬迁采购/行车询价技术要求（26栋1F 注塑车间）_<日期>.xlsx（RT_OUT 可改路径；本机 DLP：Python 写出的是密文，交付前用管道写回法另存明文）
用法：python -X utf8 模型/make_rfq_crane26.py
"""
import datetime
import json
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TODAY = datetime.date.today()
OUT = os.environ.get("RT_OUT") or os.path.join(ROOT, "搬迁采购", "行车询价技术要求（26栋1F 注塑车间）_%s.xlsx" % TODAY.strftime("%Y%m%d"))

_g = {"json": json}
exec(open(os.environ.get("RT_WMS_DATA") or os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), _g)   # RT_WMS_DATA：试跑时指到另一份布局数据
W = _g["WMS"]
K = W["CRANE26"]
Z = K["z"]
OY = W["B26"]["oy"]
BEAM = W["BEAM_CLEAR"]["F1"]                      # 一层最低梁底（用户 11-13 给的数）
BEAM_MEAS = 4.41                                  # 实测最低梁底（同 make_height_section.cjs）
SLAB = 5.32                                       # 楼板底（匠芯实测）
CEIL = (W.get("CEIL26") or {}).get("h")           # 洁净吊顶底；12-16 甲方「注塑车间不做吊顶了」（洁净区保留）→ None
NOCEIL = bool((W.get("CEIL26") or {}).get("none"))
LOW = (W.get("CEIL26") or {}).get("low") or 4.35  # 不吊顶时梁下的灯、风口、管线最低点（行车主梁顶以上）
STEEL = 7.85                                      # t/m³，模具按实心钢估重
SH = W["SHELL26"]                                  # 车间外框 w × d
_fa = json.load(open(os.path.join(ROOT, "网页", "campus-src", "fit_adjust.json"), encoding="utf-8"))["26-1F"]
LAMP3 = min((v[2] for v in _fa.values() if isinstance(v, list) and len(v) > 2 and v[0] > next(c["rails"][0] for c in K["cranes"] if c["row"] == "模仓")), default=None)   # 模仓提高后的灯底

BY_ROW = {c["row"]: c for c in K["cranes"]}
C1, C2, C3 = BY_ROW["上排"], BY_ROW["下排"], BY_ROW["模仓"]
CR = [C1, C2, C3]
mm = lambda v: int(round(v * 1000))
f2 = lambda v: ("%.2f" % v)


def mold_dims():
    """每种吨位的模具外形（厚 × 宽 × 高，m），从行车 1、2 的 molds 里取；估重 = 体积 × 7.85。"""
    out = {}
    for c in (C1, C2):
        for m in c.get("molds") or []:
            out[m["ton"]] = (m["t"], m["w"], m["h"])
    return out


MD = mold_dims()
ton_n = lambda s: int(s.rstrip("T"))
wt = lambda d: d[0] * d[1] * d[2] * STEEL
row_tons = lambda c: sorted({m["ton"] for m in c.get("molds") or []}, key=ton_n)
heavy = lambda tons: max(tons, key=lambda t: wt(MD[t]))
H1, H2 = heavy(row_tons(C1)), heavy(row_tons(C2))
H3 = heavy(list(MD))                              # 模仓放全车间的模具


def supports(c, i):
    """第 i 条轨道的支撑点（从南往北）：[(类型, 距上一点 m)]；类型 = 现有柱加牛腿 / 新立钢柱。"""
    ys = c["brackets"][i]
    pm = (c.get("postMask") or [[bool(c.get("posts"))] * len(ys)] * 2)[i]
    out, prev = [], None
    for y, p in sorted(zip(ys, pm)):
        out.append(("新立钢柱" if p else "现有柱加牛腿", None if prev is None else y - prev))
        prev = y
    return out


def beam_len(c, i):
    b = (c.get("beams") or [c["runway"], c["runway"]])[i]
    return b[1] - b[0]


rail_len = lambda c: c["runway"][1] - c["runway"][0]
travel = lambda c: c["travel"][1] - c["travel"][0]
hook_w = lambda c: c["hookX"][1] - c["hookX"][0]
approach = lambda c: c["hookX"][0] - c["rails"][0]
car = lambda c: c.get("car") or K["car"]
n_cor = lambda c: sum(1 for i in range(2) for t, _ in supports(c, i) if t != "新立钢柱")
n_post = lambda c: sum(1 for i in range(2) for t, _ in supports(c, i) if t == "新立钢柱")
# 行车 3 北头横梁连哪两个支撑：西侧最北一根钢柱 ↔ 东侧最北一个支撑（钢柱或加牛腿的墙柱）
TIE3 = "北头西侧钢柱和东侧%s之间" % ("钢柱" if supports(C3, 1)[-1][0] == "新立钢柱" else "墙柱")
face_gap = lambda c, i: abs(c["rails"][i] - c["faces"][i])          # 轨道中心到柱面
spans = lambda c, i: " / ".join("%.1f" % d for _, d in supports(c, i) if d is not None)

# 柱截面（车间内柱 9 号柱列）、墙柱凸出
COLS = W["COLS26"]
c9 = [c for c in COLS if c[0] > 8 and c[2] < 10 and 3 < c[1] < 47]
COL_W, COL_D = (c9[0][2] - c9[0][0], c9[0][3] - c9[0][1]) if c9 else (0.72, 0.52)
PIL_W = [c[2] - c[0] for c in COLS if c[0] == 0 and 3 < c[1] < 47]
PIL_E = [c[2] - c[0] for c in COLS if c[0] > 26 and 3 < c[1] < 47]
pil = PIL_W + PIL_E
PIL_RANGE = (min(pil), max(pil)) if pil else (0.62, 0.69)

# 行车 3 区域：模具架高、保养台
rooms = {r["name"]: r for r in W["ROOMS26"]}
RACK_H = 2.0                                      # 模具架立柱高（三维页、高度草图同）
n_racks = len((rooms.get("模仓") or {}).get("racks") or [])

# ---------------------------------------------------------------- 样式
FONT = "微软雅黑"
f_n = Font(name=FONT, size=10)
f_b = Font(name=FONT, size=10, bold=True)
f_t = Font(name=FONT, size=14, bold=True)
f_s = Font(name=FONT, size=9, color="555555")
f_r = Font(name=FONT, size=10, bold=True, color="B42318")
fill_h = PatternFill("solid", fgColor="E8EAED")
fill_in = PatternFill("solid", fgColor="FFF2B3")
fill_sec = PatternFill("solid", fgColor="F3F4F6")
fill_key = PatternFill("solid", fgColor="FDECEE")
thin = Side(style="thin", color="C9CCD1")
bd = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")
ctr = Alignment(horizontal="center", vertical="top", wrap_text=True)

wb = Workbook()


def sheet(title, widths, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[CL(i)].width = w
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    return ws


def title(ws, text, sub, ncol):
    ws.cell(row=1, column=1, value=text).font = f_t
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    ws.cell(row=2, column=1, value=sub).font = f_s
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)
    ws.row_dimensions[2].height = 30
    ws.cell(row=2, column=1).alignment = wrap


def header(ws, r, names):
    for i, n in enumerate(names, 1):
        c = ws.cell(row=r, column=i, value=n)
        c.font, c.fill, c.border, c.alignment = f_b, fill_h, bd, ctr


def put(ws, r, vals, fills=None, bold_first=False, key=False):
    for i, v in enumerate(vals, 1):
        c = ws.cell(row=r, column=i, value=v)
        c.font, c.border = f_n, bd
        c.alignment = ctr if isinstance(v, (int, float)) else wrap
        if fills and fills.get(i):
            c.fill = fills[i]
        elif key:
            c.fill = fill_key
    if bold_first:
        ws.cell(row=r, column=1).font = f_b


def section(ws, r, text, ncol):
    c = ws.cell(row=r, column=1, value=text)
    c.font, c.fill = f_b, fill_sec
    for i in range(1, ncol + 1):
        ws.cell(row=r, column=i).fill = fill_sec
        ws.cell(row=r, column=i).border = bd
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)


# ================================================================ 1. 询价说明
ws = sheet("询价说明", [18, 96], first=True)
title(ws, "26栋 1F 注塑车间 电动双梁行车 询价技术要求",
      "发出日期：%s。尺寸按我方布置图，标高以 1F 地面为 ±0.000，单位 mm（另注明的除外）；请贵司到现场复测后出图、报价。" % TODAY.strftime("%Y-%m-%d"), 2)
rows = [
    ("项目", "稔田新厂房 26栋 1F 注塑车间（换模、模具仓库用行车）"),
    ("询价范围", "电动双梁桥式起重机 3 台，配超低空小车（行车 1、2 换注塑机模具，行车 3 在模具仓库和模具保养间吊运模具），"
             "含轨道梁、钢轨、牛腿、行车 3 的独立钢柱及支撑、大车供电滑触线、电控和遥控、运输吊装、安装调试、载荷试验、"
             "特种设备安装告知和监督检验配合、操作培训。详见「技术参数」「现场条件」，按「报价表」分项报价。"),
    ("行车 3 起重量", "我方最重模具重量还在核实，行车 3 请按 3 t 和 5 t 两种分别报价（报价表第 3、4 项），我方确认后书面通知。"),
    ("结构复核", "牛腿装在现有混凝土柱上，行车 3 另有落地钢柱。请贵司出牛腿、轨道梁、钢柱和柱脚的图纸，并提供每台的最大轮压、"
             "牛腿受力和柱脚反力（按双梁的自重算）；我方交结构工程师复核同意后才施工。"),
    ("关键限制", (("① 行车最高点（含小车、葫芦，不只是主梁顶）不高于 %d：车间不做吊顶，三台行车上方都是结构梁（最低梁底 %d，实测最低 " + str(int(round(BEAM_MEAS * 1000))) + "），"
              "梁下的灯、风口和管线我方装在 " + str(int(round(LOW * 1000))) + " 以上%.0s；② 吊钩" if NOCEIL else
              "① 行车最高点（含小车、葫芦，不只是主梁顶）不高于 %d：行车 1、2 上方是洁净吊顶（底 %d），"
              "行车 3 上方是结构梁（最低梁底 %d）；② 吊钩") +
             "收到最高时距地不低于 %d（要从注塑机两根拉杆中间把模具吊出来）。"
             "我方选双梁 + 超低空小车（葫芦在两根主梁之间），就是为了吊钩更高：在满足 ① 的前提下，吊钩最高位置请做到贵司能做的最高，"
             "%d 只是下限，报价时写明实际值。做不到请在「需贵司答复」里说明并给替代方案。") % ((mm(Z["gir1"]), mm(BEAM), "", mm(Z["hook"]), mm(Z["hook"])) if NOCEIL else (mm(Z["gir1"]), mm(CEIL or 0), mm(BEAM), mm(Z["hook"]), mm(Z["hook"])))),
    ("附件", "26栋 1F 平面布置图（CAD，DXF 格式），图上有 3 台行车的轨道、吊钩范围和支撑位置。"),
    ("报价要求", "① 按「报价表」分项填单价、合价，含税价并注明税率；② 注明交货期、安装工期、质保期；③ 附起重机械制造 / 安装许可证复印件、"
             "主要配置（葫芦、电机、电控品牌型号）；④ 「需贵司答复」逐条回复。"),
    ("报价截止", ""),
    ("联系人", ""),
    ("现场勘察", "请提前预约。车间在装修，进场按现场安全要求。"),
]
r = 4
for k, v in rows:
    put(ws, r, [k, v], fills={2: fill_in} if not v else None, bold_first=True)
    ws.row_dimensions[r].height = max(20, 16 * (len(v) // 60 + 1))
    r += 1

# ================================================================ 2. 技术参数
ws = sheet("技术参数", [6, 26, 30, 30, 34, 44])
title(ws, "技术参数（3 台）", "尺寸单位 mm，标高以 1F 地面为 ±0.000。标「暂定」「建议」的请贵司按本厂标准确认或调整，并在报价里写明实际值。", 6)
header(ws, 4, ["序号", "项目", "行车 1", "行车 2", "行车 3", "说明"])
w1, w2, w3 = MD[H1], MD[H2], MD[H3]
ROWS = [
    ("用途", "东排注塑机换模", "中排注塑机换模", "模具仓库、模具保养间吊运模具（上下模具架、保养台，放上模具车）", ""),
    ("安装位置", "车间东排机台上方，两排柱子之间", "车间中排机台上方，西墙柱和中间那排柱子之间", "车间东墙边模具仓库 + 模具保养间（洁净区外）", "见附件 CAD"),
    ("型式", "电动双梁桥式起重机（上行式，大车在轨道上走），超低空小车：小车在两根主梁上走，葫芦在两梁之间", "同左", "同左",
     "钢丝绳或链条葫芦按贵司方案，请写明型号"),
    ("额定起重量", "%g t" % C1["t"], "%g t" % C2["t"], "3 t / 5 t（两种分别报价）", "行车 3 我方确认最重模具后定"),
    ("跨度（两条轨道中心距）", mm(C1["span"]), mm(C2["span"]), mm(C3["span"]), ""),
    ("钢轨长度（每条）", mm(rail_len(C1)), mm(rail_len(C2)), mm(rail_len(C3)), "行车 3 东侧轨道梁比钢轨长，见「现场条件」"),
    ("大车行程（主梁中心线）", mm(travel(C1)), mm(travel(C2)), mm(travel(C3)), "钢轨两头留半个端梁 + 缓冲器、车挡"),
    ("吊钩中心距轨道中心最小（两侧）", "≤ %d" % mm(approach(C1)), "≤ %d" % mm(approach(C2)), "≤ %d" % mm(approach(C3)),
     "葫芦要能开到靠近轨道：行车 1、2 要够到机台模具位，行车 3 要够到两排模具架中线；双梁小车架较宽，做不到请写实际值"),
    ("吊钩横向覆盖宽度", mm(hook_w(C1)), mm(hook_w(C2)), mm(hook_w(C3)), "= 跨度 − 两侧上一行的尺寸"),
    ("端梁长度（大车轮距）", "约 %d（暂定）" % mm(car(C1)), "约 %d（暂定）" % mm(car(C2)), "约 %d（暂定）" % mm(car(C3)), "按贵司标准"),
    ("吊钩最高位置（距地，吊钩收到最高）", "≥ %d" % mm(Z["hook"]), "≥ %d" % mm(Z["hook"]), "≥ %d" % mm(Z["hook"]),
     "关键尺寸，是下限，请做到尽量高并写实际值：模具要从注塑机上方两根拉杆中间吊出（行车 1 吊 %s 模具时余量很小）；行车 3 要把模具吊过 %d 高的模具架" % (H1, mm(RACK_H))),
    ("起升高度（吊钩最高到地面）", "不小于上一行", "同左", "同左", "吊钩要能放到地面"),
    ("行车最高点（含小车、葫芦）", "≤ %d" % mm(Z["gir1"]), "≤ %d" % mm(Z["gir1"]), "≤ %d" % mm(Z["gir1"]), "关键尺寸：双梁的小车在主梁上面，这里限的是小车顶，主梁顶要相应放低；见下一行"),
    (("上方最低障碍物", "结构梁底 %d（实测最低 %d）" % (mm(BEAM), mm(BEAM_MEAS)), "同左", "同左",
      "车间不做吊顶；梁下的灯、风口和管线我方装在 %d 以上，在行车最高点以上" % mm(LOW)) if NOCEIL else
     ("上方最低障碍物", "洁净吊顶底 %d" % mm(CEIL), "洁净吊顶底 %d" % mm(CEIL), "结构梁底 %d（实测最低 %d）" % (mm(BEAM), mm(BEAM_MEAS)),
      "行车 1、2 顶到吊顶只有约 %d，吊顶上的灯突出不超过 30；行车 3 那里不做吊顶，灯我方提高到约 %d，在行车最高点以上" % (mm(CEIL - Z["gir1"]), mm(LAMP3 or 4.4)))),
    ("主梁", "两根，按贵司选型", "同左", "同左", "小车顶不超过上面的限制；请写明主梁顶、主梁底标高"),
    ("轨顶标高（暂定）", mm(Z["rail"]), mm(Z["rail"]), mm(Z["rail"]), ""),
    ("轨道梁（暂定）", "H 型钢，梁底 %d、梁顶 %d" % (mm(Z["beam0"]), mm(Z["beam1"])), "同左", "同左", "规格按轮压和支撑间距由贵司选型"),
    ("钢轨", "轻轨或方钢，压板固定", "同左", "同左", "按贵司标准"),
    ("小车、葫芦", "超低空小车在两根主梁上走，葫芦在两梁之间", "同左", "同左", "请写明小车顶标高、葫芦最低点标高"),
    ("轨道支撑", "现有柱子加钢牛腿 %d 个（两侧各 %d 个），轨道中心距柱面约 %d" % (n_cor(C1), n_cor(C1) // 2, mm(face_gap(C1, 0))),
     "现有柱子（西侧为墙柱）加钢牛腿 %d 个（两侧各 %d 个），轨道中心距柱面约 %d" % (n_cor(C2), n_cor(C2) // 2, mm(face_gap(C2, 0))),
     "东侧：墙柱加钢牛腿 %d 个 + 新立钢柱 %d 根；西侧：新立钢柱 %d 根（共 %d 根）；西侧一跨加柱间交叉支撑，%s加横梁"
     % (sum(1 for t, _ in supports(C3, 1) if t != "新立钢柱"), sum(1 for t, _ in supports(C3, 1) if t == "新立钢柱"),
        sum(1 for t, _ in supports(C3, 0) if t == "新立钢柱"), n_post(C3), TIE3),
     "支撑间距见「现场条件」；牛腿、钢柱、支撑由贵司设计"),
    ("最重模具（暂按，待我方确认）", "%s 模具约 %d × %d × %d，约 %.1f t" % ((H1,) + tuple(mm(v) for v in w1) + (wt(w1),)),
     "%s 模具约 %d × %d × %d，约 %.1f t" % ((H2,) + tuple(mm(v) for v in w2) + (wt(w2),)),
     "全车间模具都放这里，最重 %s 模具约 %d × %d × %d，约 %.1f t" % ((H3,) + tuple(mm(v) for v in w3) + (wt(w3),)),
     "按外形估（实心钢），实际重量以我方书面提供为准；吊具约 0.1–0.2 t"),
    ("工作级别（建议）", "A3", "A3", "A3", "每天换模若干次，按贵司建议"),
    ("速度（建议，变频）", "起升约 0.8 / 5 m/min，小车约 2–20 m/min，大车约 3–20 m/min", "同左", "同左", "换模要慢速对位，起升、小车、大车都要能慢速"),
    ("操作方式", "无线遥控 + 地面按钮盒", "同左", "同左", "地面操作"),
    ("电源", "380 V / 50 Hz 三相", "同左", "同左", "我方引到行车旁配电箱，请提供总功率"),
    ("供电方式", "大车：安全滑触线（沿一侧轨道，封闭式）；小车：扁电缆", "同左", "大车：安全滑触线；小车：扁电缆", "行车 1、2 在洁净区，滑触线用封闭式"),
    ("安全装置", "起升上、下限位；大车、小车行程限位；缓冲器、端部车挡；超载限制器；急停；声光报警", "同左", "同左", ""),
    ("使用环境", "百万级（ISO 9）洁净车间内，室内常温", "同左", "非洁净区，室内常温",
     "洁净区：不滴油、不掉漆、少积尘、易清洁，润滑和涂装请说明做法"),
    ("标准、资质", "GB/T 3811、GB 6067.1 等；按特种设备要求制造、安装、检验", "同左", "同左",
     "3 台都属特种设备（≥ 3 t 且起升高度 ≥ 2 m），贵司需有相应许可"),
]
KEY = {"吊钩最高位置（距地，吊钩收到最高）", "行车最高点（含小车、葫芦）", "上方最低障碍物"}
r = 5
for k, row in enumerate(ROWS, 1):
    put(ws, r, [k] + list(row), key=row[0] in KEY)
    ws.cell(row=r, column=2).font = f_r if row[0] in KEY else f_b
    ws.row_dimensions[r].height = max(20, 15 * max(len(str(v)) // 18 + 1 for v in row))
    r += 1
ws.freeze_panes = "C5"

# ================================================================ 3. 现场条件
ws = sheet("现场条件", [6, 30, 70, 40])
title(ws, "现场条件", "以我方测量和布置图为准，请贵司到现场复测。", 4)
header(ws, 4, ["序号", "项目", "内容", "说明"])
rows = [
    ("车间", "26栋 1F，钢筋混凝土框架，约 %.0f × %.0f m；注塑机两排" % (SH["w"], SH["d"]), ""),
    ("地面", "±0.000，混凝土地坪", "地面承载力待结构复核"),
    ("最低结构梁底", "%d（实测最低 %d）" % (mm(BEAM), mm(BEAM_MEAS)), "梁的位置请现场看"),
    ("楼板底", "%d" % mm(SLAB), ""),
    (("吊顶", "不做吊顶，行车上方是结构梁和楼板", "梁下的灯、风口和管线最低点不低于 %d" % mm(LOW)) if NOCEIL else
     ("洁净吊顶底", "%d（行车 1、2 所在区域；吊顶在行车上方）" % mm(CEIL), "吊顶上的灯、风口不突出吊顶 30 以上")),
    ("柱子", "车间内柱截面约 %d（东西）× %d（南北）；墙柱凸出墙面约 %d–%d；南北柱距约 7000"
     % (mm(COL_W), mm(COL_D), mm(PIL_RANGE[0]), mm(PIL_RANGE[1])), "牛腿用化学锚栓或抱箍固定，做法由贵司提、结构复核"),
    ("行车 1 支撑", "两侧各 %d 根柱加牛腿，从南往北柱距 %s m；轨道中心距柱面约 %d" % (len(C1["brackets"][0]), spans(C1, 0), mm(face_gap(C1, 0))), ""),
    ("行车 2 支撑", "两侧各 %d 根柱加牛腿（西侧是墙柱），从南往北柱距 %s m；轨道中心距柱面约 %d" % (len(C2["brackets"][0]), spans(C2, 0), mm(face_gap(C2, 0))), ""),
    ("行车 3 东侧支撑", "从南往北：%s；间距 %s m；东侧轨道中心距墙柱面约 %d，端梁外缘距柱面约 %d"
     % (" → ".join(t for t, _ in supports(C3, 1)), spans(C3, 1), mm(face_gap(C3, 1)), mm(face_gap(C3, 1) - 0.13)),
     "东侧轨道梁从南头墙柱起，长约 %d（比钢轨长 %d）" % (mm(beam_len(C3, 1)), mm(beam_len(C3, 1) - rail_len(C3)))),
    ("行车 3 西侧支撑", "新立钢柱 %d 根，从南往北间距 %s m；钢柱高（到轨道梁底）%d"
     % (sum(1 for t, _ in supports(C3, 0) if t == "新立钢柱"), spans(C3, 0), mm(Z["beam0"])),
     "西侧钢柱在通道和模具架之间，位置已让开模具架中间的进出口和防火门"),
    ("行车 3 支撑稳定", "西侧中间一跨（模具架背后）加柱间交叉支撑；%s在轨道梁下加横梁" % TIE3, "钢柱截面、柱脚、基础由贵司设计"),
    ("行车 3 区域地面设备", "模具架 %d 格（高约 %d），钳工台、工具柜、清洗机、模具保养台" % (n_racks, mm(RACK_H)), "行车只在这一间里吊，模具出门用模具车"),
    ("停产 / 施工条件", "车间在装修，安装时段和吊装通道我方配合安排", ""),
]
r = 5
for k, (a, b, c) in enumerate(rows, 1):
    put(ws, r, [k, a, b, c], bold_first=False)
    ws.cell(row=r, column=2).font = f_b
    ws.row_dimensions[r].height = max(20, 15 * max(len(b) // 34 + 1, len(c) // 20 + 1))
    r += 1

# ================================================================ 4. 报价表
ws = sheet("报价表", [6, 34, 46, 8, 10, 14, 14, 26])
title(ws, "报价表（黄色格由贵司填写）", "请报含税价并注明税率；整机里已含的项目在备注里写「含在整机」。", 8)
header(ws, 4, ["序号", "项目", "规格 / 说明", "单位", "数量", "单价（元）", "合价（元）", "备注"])
rails_m = sum(rail_len(c) for c in CR) * 2
beams_m = sum(beam_len(c, i) for c in CR for i in range(2))
bar_m = sum(rail_len(c) for c in CR)
Q = [
    ("行车 1 整机", "%g t，跨度 %d，双梁，含两根主梁、超低空小车、葫芦、端梁、电控、遥控、按钮盒" % (C1["t"], mm(C1["span"])), "台", 1),
    ("行车 2 整机", "%g t，跨度 %d，同上" % (C2["t"], mm(C2["span"])), "台", 1),
    ("行车 3 整机（3 t 方案）", "3 t，跨度 %d，同上" % mm(C3["span"]), "台", 1),
    ("行车 3 整机（5 t 方案）", "5 t，跨度 %d，同上；和上一项二选一" % mm(C3["span"]), "台", 1),
    ("轨道梁", "H 型钢，含连接件、调整件（行车 1、2 各 2 × %d，行车 3 西 %d、东 %d）" % (mm(rail_len(C1)), mm(beam_len(C3, 0)), mm(beam_len(C3, 1))), "m", round(beams_m, 1)),
    ("钢轨", "含压板、螺栓", "m", round(rails_m, 1)),
    ("钢牛腿", "装在现有混凝土柱上，含锚栓 / 抱箍", "个", sum(n_cor(c) for c in CR)),
    ("独立钢柱（行车 3）", "高约 %d，含柱脚板、锚栓；基础做法另列" % mm(Z["beam0"]), "根", n_post(C3)),
    ("钢柱基础（行车 3）", "按贵司设计（独立基础或化学锚栓）", "处", n_post(C3)),
    ("柱间支撑、北头横梁（行车 3）", "交叉支撑 1 跨 + 横梁 1 根", "套", 1),
    ("车挡、缓冲器", "每条钢轨两头", "套", 3),
    ("大车安全滑触线", "封闭式，含集电器、支架（每台沿一侧轨道）", "m", round(bar_m, 1)),
    ("配电（行车侧）", "从我方配电箱接到滑触线，含开关", "台", 3),
    ("运输、吊装", "", "项", 1),
    ("安装、调试", "含钢结构安装、行车安装、调试", "项", 1),
    ("载荷试验", "静载、动载试验", "项", 1),
    ("特种设备手续", "安装告知、监督检验配合、使用登记资料", "项", 1),
    ("操作和维护培训", "", "项", 1),
]
r = 5
for k, (a, b, u, n) in enumerate(Q, 1):
    put(ws, r, [k, a, b, u, n, None, None, None], fills={6: fill_in, 7: fill_in, 8: fill_in})
    ws.row_dimensions[r].height = max(20, 15 * (len(b) // 26 + 1))
    r += 1
put(ws, r, ["", "合计（3 t 方案）", "第 4 项不计", "", "", None, None, None], fills={7: fill_in, 8: fill_in}, bold_first=False)
ws.cell(row=r, column=2).font = f_b
r += 1
put(ws, r, ["", "合计（5 t 方案）", "第 3 项不计", "", "", None, None, None], fills={7: fill_in, 8: fill_in})
ws.cell(row=r, column=2).font = f_b
r += 2
for k, lab in enumerate(["税率", "交货期（合同签订后天数）", "现场安装工期（天）", "质保期", "付款方式"]):
    put(ws, r, ["", lab, None], fills={3: fill_in})
    ws.cell(row=r, column=2).font = f_b
    r += 1
ws.freeze_panes = "C5"

# ================================================================ 5. 需贵司答复
ws = sheet("需贵司答复", [6, 70, 56])
title(ws, "需贵司答复", "请逐条在右栏回复（可另附说明）。", 3)
header(ws, 4, ["序号", "问题", "贵司答复"])
QS = [
    "双梁 + 超低空小车：行车最高点（含小车）≤ %d 时，吊钩收到最高距地能做到多少（不低于 %d）？请给出小车、葫芦型号，以及贵司方案的实际值："
    "小车顶、主梁顶、主梁底、吊钩最高位置、葫芦最低点、吊钩距轨道中心最小尺寸（两侧）、端梁长度，最好附一张横剖面图。"
    % (mm(Z["gir1"]), mm(Z["hook"])),
    ("行车顶部到梁下的灯和风口（最低 %d）约 %d，到结构梁底（实测最低 %d）约 %d，贵司要求的最小安全距离是多少？不够的话需要怎么改。"
     % (mm(LOW), mm(LOW - Z["gir1"]), mm(BEAM_MEAS), mm(BEAM_MEAS - Z["gir1"])) if NOCEIL else
     "行车 1、2 顶部到洁净吊顶底（%d）只有约 %d，贵司要求的最小安全距离是多少？不够的话需要怎么改。" % (mm(CEIL), mm(CEIL - Z["gir1"]))),
    "行车 3 端梁外缘到墙柱面约 %d，是否满足？" % mm(face_gap(C3, 1) - 0.13),
    "每台的最大轮压、每个牛腿的受力、行车 3 每根钢柱的柱脚反力（给我方结构工程师复核用）。",
    "轨道梁、钢轨、牛腿、钢柱、支撑的规格，以及在现有混凝土柱上的固定方式（化学锚栓 / 抱箍 / 其他）。",
    "每台整机自重、电机总功率（kW）、对配电的要求。",
    "洁净区内（行车 1、2）的防尘做法：润滑、涂装、滑触线、清洁。",
    "交货期、现场安装工期、安装时需要我方配合的条件（电源、吊装通道、脚手架、停产时段等）。",
    "是否具备起重机械制造 / 安装许可（请附复印件）；安装告知、监督检验、使用登记是否由贵司负责办理。",
    "行车 3 按 3 t 和 5 t 两种方案，尺寸上（行车最高点、吊钩最高、端梁）有什么不同。",
]
r = 5
for k, q in enumerate(QS, 1):
    put(ws, r, [k, q, None], fills={3: fill_in})
    ws.row_dimensions[r].height = max(30, 15 * (len(q) // 34 + 1))
    r += 1

os.makedirs(os.path.dirname(OUT), exist_ok=True)
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print(OUT)
print("行车 1 %s 跨 %d 轨 %d；行车 2 %s 跨 %d；行车 3 跨 %d 轨 %d 东梁 %d 牛腿 %d 钢柱 %d；最重模具 %s %.2f t / %s %.2f t / %s %.2f t；轨道梁 %.1f m 钢轨 %.1f m 滑触线 %.1f m"
      % (C1["t"], mm(C1["span"]), mm(rail_len(C1)), C2["t"], mm(C2["span"]), mm(C3["span"]), mm(rail_len(C3)), mm(beam_len(C3, 1)),
         sum(n_cor(c) for c in CR), n_post(C3), H1, wt(w1), H2, wt(w2), H3, wt(w3), beams_m, rails_m, bar_m))
