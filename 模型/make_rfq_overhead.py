# -*- coding: utf-8 -*-
"""天车（空轨，空中输送小车）按现行布局重新报价的要求：给天车厂家的询价技术要求 + 标了参考路线的现行 CAD（2026-12-08）。

起因：宇钧 12-07 方案（OHT空轨方案1207.pptx、轨道布局图1207.dwg）和 12-08 报价用的是旧布局（12-04 改 14 / 16 m 线长之前），
21 个线头位置都对不上；每层按 20 趟/时算，26栋2F 也算。用户 12-08「他们的图纸和方案还是沿用之前的布局。我需要以我们实际的来」→「整理重报要求」。
写法同 make_rfq_crane26.py：给厂家看的不写内部坐标（lx / ly）、不写内部讨论和内部参考价，报价栏留空由厂家填；不点名哪家，别家也能用。

数从哪来（不写死）：
  网页/campus-src/overhead_routes.json（现行天车参考路线、线头接料位、取箱点；make_overhead_routes.py 生成）
  模型/天车装修调整/ceiling_items_现行.json（12-16 起：灯同匠芯 11-28 天花图，空调天花机、净化高效送风口按现行暖施；是否做吊顶）
    没有这份时退回 ceiling_items.json（匠芯 11-28 天花图、11-24 空调图）
12-16 用户定「避开人流」的天车路线为现行：参考路线主轨不沿主通道、走廊走，只垂直横穿；文字、图上说明跟着改。
  模型/_wms_layout_data.py 的 BEAM_CLEAR（最低梁底）；floors_upper.VLIFT / VLIFT_STOPS（垂直输送机）
  现行 CAD 由 make_cad_dxf.py 现跑一份到临时目录，再在 28栋2F、26栋3F、26栋2F 三张图上加「天车-」图层
要料量：生产部《物料周转统计（261201)》，同 make_agv_overhead_cost.py 的 VOL（组装车间各 200 个旧箱 = 400 个标准箱 / 天）、每天送料 10 小时。
26栋2F：统计里没有料箱（托盘、布卷为主），列为选项单独报价，不计入合计。

出：搬迁采购/天车（空轨）询价_现行布局_<日期>/ 下
    天车（空轨）询价技术要求（现行布局）_<日期>.xlsx
    天车（空轨）现行布局图_<日期>.dxf（只出 DXF：LibreDWG 0.14 转出的 DWG 中文图层名、文字乱码，12-08 试过，不发）
    天车参考路线_<楼层>_<日期>.png（三张，微信里直接看）
本机 DLP：Python 写出的是密文，交付前用管道写回法另存明文（见用户 CLAUDE.md）。
用法：python -X utf8 模型/make_rfq_overhead.py
"""
import datetime
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import ezdxf
from ezdxf import bbox
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_cad_dxf as MC  # noqa: E402
from height_table import CLEAN_MM, CLEAN_TRACK, CLEAN_VEHICLE, TRACK_HALF

TODAY = datetime.date.today()
D8 = TODAY.strftime("%Y%m%d")
OUT_DIR = os.environ.get("RT_OUT") or os.path.join(ROOT, "搬迁采购", "天车（空轨）询价_现行布局_%s" % D8)
XLSX = os.path.join(OUT_DIR, "天车（空轨）询价技术要求（现行布局）_%s.xlsx" % D8)
DXF = os.path.join(OUT_DIR, "天车（空轨）现行布局图_%s.dxf" % D8)

OHR = json.load(open(os.path.join(ROOT, "网页", "campus-src", "overhead_routes.json"), encoding="utf-8"))["floors"]
_CUR = os.path.join(HERE, "天车装修调整", "ceiling_items_现行.json")       # 12-16 现行设计的天花设备（见文件头）
CEIL = json.load(open(_CUR if os.path.exists(_CUR) else os.path.join(HERE, "天车装修调整", "ceiling_items.json"), encoding="utf-8"))
_g = {"json": json}
exec(open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), _g)
BC = _g["WMS"]["BEAM_CLEAR"]

# 楼层：图名 → 路线 key、车间、是否必选、每天标准箱（生产部 12-01 高值）
FLOORS = [
    ("28栋2F", "28-2F", "组装车间（无尘）", True, 400),
    ("26栋3F", "26-3F", "塑料包胶类组装车间（无尘）", True, 400),
    ("26栋2F", "26-2F", "治疗垫 / 车缝 / 绣花车间（不做吊顶）", False, None),
]
HOURS = 10                       # 每天送料小时（make_agv_overhead_cost.py 参数 H）
UTIL = 0.8                       # 配车时设备利用率上限（宇钧 12-07 运力表也按 80%）
RAIL_Z = CLEAN_TRACK / 1000                    # 参考：轨道中心设计高（m）
TOTE_MIN = 2.2                   # 吊着的箱底离地不低于（m）
CEIL_28 = CLEAN_MM / 1000         # 26栋3F 与 28栋2F 同高
BEAM_MEAS = {"28栋2F": 3.165, "26栋3F": 3.34}   # 匠芯图上最低梁底（天车对装修施工的影响_20261128.md）
LAMP_BAND = TRACK_HALF                 # 轨道中心线两侧不放灯（m）
AC_CLR = 1.0                     # 天花空调机中心离轨道中心线（m）
AISLE = 1.6                      # 接料位外端到对面障碍物留出（m）
STUB_W, STUB_D = 0.7, 0.65       # 参考接料位平面尺寸（m）
AC_SIZE = 0.84                   # 天花机面板（画图用，按常见 840 方形）

mm = lambda v: int(round(v * 1000))


def rail_len(f):
    return sum(math.dist(a, b) for r in f["rails"] for a, b in zip(r, r[1:]))


def line_order(st):
    return sorted(st, key=lambda s: int("".join(ch for ch in s["line"] if ch.isdigit()) or 0))


# ================================================================ CAD：现行布局 + 天车图层
def build_cad():
    tmp = tempfile.mkdtemp(prefix="rt_cad_")
    base = os.path.join(tmp, "base.dxf")
    env = dict(os.environ, RT_CAD_OUT=base)
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "make_cad_dxf.py")], env=env, check=True,
                   stdout=subprocess.DEVNULL)
    doc = ezdxf.readfile(base)
    msp = doc.modelspace()
    src = ezdxf.readfile(MC.SRC).modelspace()
    for name, color in (("天车-参考路线", 30), ("天车-接料位", 6), ("天车-取箱点", 5), ("天车-灯具", 8),
                        ("天车-天花空调机", 4), ("天车-净化送风口", 140), ("天车-说明", 1)):
        if name not in doc.layers:
            doc.layers.add(name, color=color)

    def in_box(e, b):
        try:
            bb = bbox.extents([e])
        except Exception:
            return False
        if not bb.has_data:
            return False
        c = bb.center
        return b[0] <= c.x <= b[2] and b[1] <= c.y <= b[3]

    frames = {}
    for key, fk, room, req, _ in FLOORS:
        b = MC.SHEET_BOX[key]
        xr, yb = MC.Sheet._frame_of([e for e in src if in_box(e, b)])
        frames[key] = (xr, yb, b)
        P = lambda lx, ly: (xr - ly * 1000.0, yb + lx * 1000.0)
        f = OHR[fk]
        txt = lambda s, x, y, h, layer: msp.add_text(s, height=h, dxfattribs=dict(layer=layer, style="RT_HEI", width=0.8)).set_placement(
            P(x, y), align=ezdxf.enums.TextEntityAlignment.MIDDLE_LEFT)
        for r in f["rails"]:
            msp.add_lwpolyline([P(*p) for p in r], dxfattribs=dict(layer="天车-参考路线", const_width=160))
        for s in f["stations"]:
            x0, y0, x1, y1 = s["stub"]
            msp.add_lwpolyline([P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)], close=True, dxfattribs=dict(layer="天车-接料位"))
            msp.add_hatch(color=6, dxfattribs=dict(layer="天车-接料位")).paths.add_polyline_path(
                [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)], is_closed=True)
            txt("%s 接料位" % s["line"], x1 + 0.15, (y0 + y1) / 2, 300, "天车-接料位")
        px, py = f["pick"]
        msp.add_circle(P(px, py), 300, dxfattribs=dict(layer="天车-取箱点"))
        txt("取箱点（垂直输送机出箱口上方）", px + 0.45, py, 300, "天车-取箱点")
        ci = CEIL.get(key, {})
        for lm in ci.get("lamps", []):
            w, h = lm["w"], lm["h"]
            q = [P(lm["x"] - w / 2, lm["y"] - h / 2), P(lm["x"] + w / 2, lm["y"] - h / 2),
                 P(lm["x"] + w / 2, lm["y"] + h / 2), P(lm["x"] - w / 2, lm["y"] + h / 2)]
            msp.add_lwpolyline(q, close=True, dxfattribs=dict(layer="天车-灯具"))
        for h in ci.get("hepa", []):                       # 12-16 现行暖施的净化高效送风口（均布示意）
            hw = h["w"] / 2
            msp.add_lwpolyline([P(h["x"] - hw, h["y"] - hw), P(h["x"] + hw, h["y"] - hw), P(h["x"] + hw, h["y"] + hw), P(h["x"] - hw, h["y"] + hw)],
                               close=True, dxfattribs=dict(layer="天车-净化送风口"))
        for ac_ in ci.get("ac", []):
            ax, ay = (ac_["x"], ac_["y"]) if isinstance(ac_, dict) else ac_
            a = AC_SIZE / 2
            msp.add_lwpolyline([P(ax - a, ay - a), P(ax + a, ay - a), P(ax + a, ay + a), P(ax - a, ay + a)], close=True,
                               dxfattribs=dict(layer="天车-天花空调机"))
            msp.add_circle(P(ax, ay), AC_CLR * 1000, dxfattribs=dict(layer="天车-天花空调机", linetype="DASHED") if "DASHED" in doc.linetypes
                           else dict(layer="天车-天花空调机"))
        notes = [
            "天车（空轨）说明 —— %s %s%s" % (key, room, "" if req else "（选项）"),
            "1. 橙色粗线是我方参考路线（示意），线头接料位（紫色块）和取箱点位置按现行布局。轨道路线、道岔、维修位、空箱回流请贵司按本图设计。",
            "2. 主轨不沿主通道、走廊走（避开人流），主通道和走廊只垂直横穿（参考路线每层两处）；不从作业员工位正上方过；接料位外端到对面障碍物留 ≥ %d。" % mm(AISLE),
            "3. 灰框是灯，轨道中心线两侧各 %d 内不放灯（灯可以挪，挪哪几盏请贵司标出）；青色框是天花空调机，中心离轨道中心线 ≥ %d（虚线圈）"
            "%s。" % (mm(LAMP_BAND), mm(AC_CLR), "；蓝框是净化高效送风口（600×600），风口边离轨道中心线 ≥ %d，碰到的由我方挪" % mm(LAMP_BAND) if ci.get("hepa") else ""),
        ]
        if ci.get("ceiling"):
            notes.append("4. 有吊顶（600×600 分格）：轨道吊在吊顶下面，吊杆穿吊顶到楼板 / 梁，吊杆落在分格线上（间距取 600 的倍数）；吊杆要在封吊顶前装。吊顶底 %d。" % CLEAN_MM)
        else:
            notes.append("4. 不做吊顶，轨道吊在楼板 / 梁下；灯是吊装条形灯。")
        x0, y0, x1, y1 = b
        mt = msp.add_mtext("\\P".join(notes), dxfattribs=dict(layer="天车-说明", style="RT_HEI", char_height=380, width=(x1 - x0) * 0.9))
        mt.set_location((x0 + 1000, y0 - 800), attachment_point=ezdxf.enums.MTextEntityAlignment.TOP_LEFT)
    os.makedirs(OUT_DIR, exist_ok=True)
    import dxf_view
    dxf_view.fit_view(doc)                                 # 12-08 打开即显示全图
    doc.saveas(DXF)
    shutil.rmtree(tmp, ignore_errors=True)
    return doc, frames


def render_png(doc, frames):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    out = []
    for key, fk, room, req, _ in FLOORS:
        xr, yb, b = frames[key]
        x0, y0, x1, y1 = b
        fig = plt.figure(figsize=(16, 16 * (y1 - y0 + 4500) / (x1 - x0)))
        ax = fig.add_axes([0, 0, 1, 1])
        ctx = RenderContext(doc)
        msp = doc.modelspace()
        ctx.set_current_layout(msp)
        ctx.current_layout_properties.set_colors("#FFFFFF")   # 12-14 白底出图：7 号色（房间名、图框、标题栏）按黑色画，之前是白字印在白底上看不见
        ents = [e for e in msp if _center_in(e, (x0, y0 - 4500, x1, y1))]
        Frontend(ctx, MatplotlibBackend(ax)).draw_entities(ents)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0 - 4500, y1)
        ax.set_aspect("equal")
        ax.axis("off")
        p = os.path.join(OUT_DIR, "天车参考路线_%s_%s.png" % (key, D8))
        fig.savefig(p, dpi=110, facecolor="white")
        plt.close(fig)
        out.append(p)
    return out


def _center_in(e, b):
    try:
        bb = bbox.extents([e])
    except Exception:
        return False
    if not bb.has_data:
        return False
    c = bb.center
    return b[0] <= c.x <= b[2] and b[1] <= c.y <= b[3]



# ================================================================ Excel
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


def hgt(*texts, per=30):
    return max(20, 15 * max(len(str(t or "")) // per + 1 for t in texts))


REQ = [x for x in FLOORS if x[3]]
OPT = [x for x in FLOORS if not x[3]]
N_ST = {k: len(OHR[fk]["stations"]) for k, fk, *_ in FLOORS}
RAIL = {k: rail_len(OHR[fk]) for k, fk, *_ in FLOORS}
req_names = "、".join(k for k, *_ in REQ)
dwg_name = os.path.basename(DXF)[:-4]


def build_xlsx(pngs, has_dwg):
    # ------------------------------------------------ 1. 询价说明
    ws = sheet("询价说明", [18, 100], first=True)
    title(ws, "天车（空轨，空中输送小车）询价技术要求（现行布局）",
          "发出日期：%s。尺寸按我方布置图，标高以本层楼面为 ±0.000，单位 mm（另注明的除外）；请贵司到现场复测后出图、报价。" % TODAY.strftime("%Y-%m-%d"), 2)
    att = "%s（%s）；三层的路线示意图（PNG）%d 张" % (dwg_name, "DWG + DXF" if has_dwg else "DXF 格式，AutoCAD 可直接打开", len(pngs))
    rows = [
        ("项目", "凯颜集团 稔田厂区：1F 仓库备好的料箱经垂直输送机上楼，由天车从取箱点送到 %s 各条组装线的线头，并把线头的空箱带回取箱点。" % req_names),
        ("以本次为准", "布局已在 2026-12-04 调整（产线改 14 / 16 m 长，线头位置全部变了，26栋2F 线 5 改为南北向）；2026-12-16 我方参考路线改成避开人流的走法"
                    "（主轨不沿主通道、走廊走，只垂直横穿）。之前发出的平面布置图和参考路线作废，请以本次附件的现行布局重新设计、重新报价。"),
        ("询价范围（必选）", "%s 两层：轨道（含吊杆、吊装件、供电）、运载小车、线头接料位、取箱点对接、中央控制系统（含与我方 WMS 的接口、与垂直输送机联动）、"
                       "包装运输、安装、调试、培训、质保。详见「需求和节拍」「现场条件」，按「报价表」分项报价。" % req_names),
        ("选项（单列，不计入合计）", "26栋2F 一层（%d 个线头；这一层以托盘、布卷为主，料箱量我方还在统计）；维修站；线头改用接驳滚筒线；质保期满后年度维保；"
                              "垂直输送机（如贵司能供货）。" % N_ST.get("26栋2F", 0)),
        ("节拍", "%s 每层平均 %d 趟/时（一趟 = 送 1 个满箱到线头、带回 1 个空箱），请按设备利用率不超过 %d%% 配车，并写明每层最大能力。"
               % (req_names, REQ[0][4] // HOURS, round(UTIL * 100))),
        ("关键限制", "① 28栋2F、26栋3F 吊顶底 %d，轨道吊在吊顶下面；吊着的箱子底部离地不低于 %d（专用输送带，接放口隔离）。② 轨道中心线两侧各 %d 内不放灯，天花空调机中心离轨道中心线 ≥ %d。"
                 "③ 主轨不沿主通道、走廊走，主通道和走廊只垂直横穿（我方参考路线已按此排）；不从工位正上方过；无尘车间的净化高效送风口，风口边离轨道中心线 ≥ %d。"
                 "④ 吊杆穿吊顶处要密封（无尘车间）。做不到的请在「需贵司答复」里说明并给替代方案。"
                 % (mm(CEIL_28), mm(TOTE_MIN), mm(LAMP_BAND), mm(AC_CLR), mm(LAMP_BAND))),
        ("附件", att + "。图上有现行产线、我方参考路线（示意）、线头接料位、取箱点、灯、天花空调机和净化高效送风口的位置（图层名以「天车-」开头）。"),
        ("报价要求", "① 按「报价表」分项填单价、合价，报含税价并注明税率；② 单价就是最终价，管理费、利润含在单价里，不另列；③ 现场服务写明人数、天数、人天单价；"
                 "④ 运载小车请按「报价表」下方的分项拆开报；⑤ 写明交货期、安装工期、质保期、付款方式；⑥ 「需贵司答复」逐条回复；⑦ 附按现行布局出的轨道布置图（DWG）和每层运力计算。"),
        ("商务（我方希望）", "质保 2 年；付款：签合同 30%、到货 30%、验收合格 30%、质保金 10%（质保期满付）。不能接受的请在报价里说明。"),
        ("报价截止", ""),
        ("联系人", ""),
        ("现场勘察", "请提前预约。车间在装修，进场按现场安全要求。"),
    ]
    r = 4
    for k, v in rows:
        put(ws, r, [k, v], fills={2: fill_in} if not v else None, bold_first=True)
        ws.row_dimensions[r].height = hgt(v, per=62)
        r += 1

    # ------------------------------------------------ 2. 需求和节拍
    ws = sheet("需求和节拍", [16, 26, 12, 14, 14, 14, 50])
    title(ws, "需求和节拍", "来料按我方生产部统计（每天送料 %d 小时）。料箱：600 × 400 标准周转箱，高 280–300（以样箱为准）；满箱重量我方在统计，载具暂按 50 kg 设计。" % HOURS, 7)
    header(ws, 4, ["楼层", "车间", "线头接料位（个）", "满箱 / 天", "平均趟 / 时", "每个线头 趟 / 时", "说明"])
    r = 5
    for key, fk, room, req, per_day in FLOORS:
        n = N_ST[key]
        lines = "、".join(s["line"] for s in line_order(OHR[fk]["stations"]))
        if per_day:
            put(ws, r, [key, room, n, per_day, per_day // HOURS, round(per_day / HOURS / n, 1),
                        "必选。线头：%s（每条线 1 个接料位，在线头外侧）。一趟 = 送 1 个满箱、带回 1 个空箱。" % lines])
        else:
            put(ws, r, [key + "（选项）", room, n, "待统计", "待统计", "", "选项。线头：%s。料箱量我方统计后书面通知；请按 1 台小车单列报价，写明 1 台每小时能跑几趟。" % lines],
                fills={4: fill_key, 5: fill_key})
        ws.row_dimensions[r].height = hgt(room, per=14)
        r += 1
    r += 1
    for t in ["取箱点：28栋、26栋各有 1 台垂直输送机（26栋 停 2F、3F；28栋 只停 2F），天车在各层出箱口上方取满箱、放回空箱。我方参考方案取箱点就在出箱口正上方，"
              "不另设接驳滚筒线；贵司如认为需要，请说明长度和理由，单列报价。",
              "线头接料位：我方参考方案是线头外侧一个约 %d × %d 的放箱台（带到位检测、定位），天车在这里放下满箱、取走空箱；空箱、满箱怎么放（一个台还是两个位）请贵司设计。"
              % (mm(STUB_W), mm(STUB_D)),
              "多台小车在同一层怎么避让（环线、让车段等）、一台故障时其他车怎么继续跑，请贵司按现行布局设计并说明。"]:
        ws.cell(row=r, column=1, value=t).font = f_n
        ws.cell(row=r, column=1).alignment = wrap
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=7)
        ws.row_dimensions[r].height = hgt(t, per=110)
        r += 1

    # ------------------------------------------------ 3. 现场条件
    ws = sheet("现场条件", [6, 24, 40, 40, 40])
    title(ws, "现场条件", "以我方测量和布置图为准，请贵司到现场复测。", 5)
    header(ws, 4, ["序号", "项目", "28栋2F", "26栋3F", "26栋2F（选项）"])
    rows = [
        ("车间", "组装车间（无尘，按十万级设计）", "塑料包胶类组装车间（无尘，按十万级设计）", "治疗垫 / 车缝 / 绣花车间（非无尘）"),
        ("最低结构梁底", "约 %d" % mm(BEAM_MEAS["28栋2F"]), "约 %d" % mm(BEAM_MEAS["26栋3F"]), "约 %d" % mm(BC["F2"])),
        ("吊顶", "600×600 不上人密封无尘板吊顶，吊顶底 %d" % mm(CEIL_28), "600×600 不上人密封无尘板吊顶，吊顶底 %d" % CLEAN_MM, "不做吊顶，原楼板底刷白"),
        ("轨道安装", "吊在吊顶下面；吊杆穿过吊顶固定在楼板 / 梁上，落在分格线上（间距取 600 的倍数），只在板角切小缺口；穿吊顶处加套管或收口、密封",
         "同左", "吊在楼板 / 梁下"),
        ("施工顺序", "吊杆、轨道先装，再封吊顶；吊顶龙骨、吊筋避开吊杆；吊杆独立承重，穿板处密封，设室内侧密闭检修口", "同左", "—"),
        ("高度", "吊顶底 %d，车轨顶≤2750，满载运行箱底≥%d。车轨顶至静态箱底≤%d，另留20动态量。轨中暂按%d" %
         (mm(CEIL_28), mm(TOTE_MIN), CLEAN_VEHICLE - mm(TOTE_MIN) - 20, mm(RAIL_Z)),
         "同左，箱底离地不低于 %d" % mm(TOTE_MIN), "箱底离地不低于 %d；轨中2850，车轨顶≤3000" % mm(TOTE_MIN)),
        ("灯具", "嵌入式板灯、条灯（位置见附件，按装修图提取，以装修方最新灯具图为准）", "同左", "吊装条形灯（位置见附件）"),
        ("灯具要求", "轨道中心线两侧各 %d 内不放灯；碰到的灯由装修方挪，请贵司在图上标出要挪哪几盏" % mm(LAMP_BAND), "同左",
         "同左；轨道带外的吊装灯，灯底不低于轨道顶面"),
        ("天花空调机", "位置见附件；中心离轨道中心线 ≥ %d；检修口、出风口不朝轨道一侧（参考路线旁的 2 台我方待定，取消或挪开由我方负责）" % mm(AC_CLR), "同左", "同左"),
        ("净化送风口", "高效送风口 600×600，位置见附件（均布示意）；风口边离轨道中心线 ≥ %d，碰到的由我方挪" % mm(LAMP_BAND), "同左", "—"),
        ("空调管", "冷媒管、冷凝水管在吊顶内走；和吊杆错开，吊杆两侧各留 ≥ 150；不得借吊杆做管道支架", "同左", "贴楼板走，同左"),
        ("通道", "主轨不沿主通道、走廊走，主通道和走廊只垂直横穿；不从工位正上方过；接料位外端到对面障碍物留 ≥ %d" % mm(AISLE), "同左", "同左"),
        ("洁净要求", "小车、轨道、滑触线少发尘、不滴油，易清洁；润滑和涂装请说明做法", "同左", "—"),
        ("电源、网络", "我方按贵司要求把电源（AC 220 V / 380 V）和有线网络引到贵司指定的控制柜位置；请提供总功率和每个配电点", "同左", "同左"),
        ("垂直输送机", "28栋 1 台，1F → 2F，出箱口在 2F 西北角（见附件）", "26栋 1 台，1F → 2F、3F，出箱口在各层西北角（见附件）", "同 26栋3F 那台"),
    ]
    r = 5
    for k, row in enumerate(rows, 1):
        put(ws, r, [k] + list(row), key=row[0] in ("高度", "灯具要求"))
        ws.cell(row=r, column=2).font = f_r if row[0] in ("高度", "灯具要求") else f_b
        ws.row_dimensions[r].height = hgt(*row[1:], per=22)
        r += 1
    ws.freeze_panes = "C5"

    # ------------------------------------------------ 4. 报价表
    ws = sheet("报价表", [6, 30, 52, 8, 10, 14, 14, 26])
    title(ws, "报价表（黄色格由贵司填写）", "请报含税价并注明税率；单价含管理费、利润，不另列。整套里已含的项目在备注里写「已含」。", 8)
    header(ws, 4, ["序号", "项目", "规格 / 说明", "单位", "数量", "单价（元）", "合价（元）", "备注"])
    Y = {5: fill_in, 6: fill_in, 7: fill_in, 8: fill_in}
    Yp = {6: fill_in, 7: fill_in, 8: fill_in}
    r = 5
    section(ws, r, "必选：%s" % req_names, 8)
    r += 1
    n_req_st = sum(N_ST[k] for k, *_ in REQ)
    Q = []
    for key, *_ in REQ:
        Q.append(("轨道 %s" % key, "单轨，含吊杆、吊装件、供电（滑触线或贵司方案）；长度按贵司设计（我方参考路线约 %.0f m）" % RAIL[key], "m", None))
    Q += [
        ("道岔 / 转轨（如需要）", "按贵司设计", "个", None),
        ("运载小车", "夹具式，单次 1 箱（600 × 400），载重 50 kg；台数按「需求和节拍」配，每层分别写", "台", None),
        ("线头接料位", "放箱台（约 %d × %d），带到位检测、定位组件；每条线 1 个" % (mm(STUB_W), mm(STUB_D)), "个", n_req_st),
        ("取箱点", "垂直输送机出箱口处：取满箱、放回空箱，含定位、检测", "处", len(REQ)),
        ("中央控制系统", "调度软件、操作终端 / 看板、通讯；含与我方 WMS 的接口（WMS 下发「哪一箱送哪条线」，回传到位结果）、与垂直输送机联动", "套", 1),
        ("包装运输", "", "项", 1),
        ("安装", "请在备注写人数 × 天数 × 人天单价", "项", 1),
        ("调试、联调", "含和 WMS、垂直输送机联调；请在备注写人数 × 天数 × 人天单价", "项", 1),
        ("培训", "操作、日常维护", "项", 1),
        ("备品备件", "请附清单", "套", 1),
    ]
    for k, (a, b, u, n) in enumerate(Q, 1):
        put(ws, r, [k, a, b, u, n, None, None, None], fills=Yp if n else Y)
        ws.row_dimensions[r].height = hgt(b, per=30)
        r += 1
    put(ws, r, ["", "合计（必选）", "", "", "", None, None, None], fills={7: fill_in, 8: fill_in})
    ws.cell(row=r, column=2).font = f_b
    r += 2
    section(ws, r, "选项（单列，不计入合计）", 8)
    r += 1
    O = []
    for key, fk, *_ in OPT:
        O.append(("选项：%s 一层" % key, "轨道（我方参考路线约 %.0f m）、%d 个线头接料位、取箱点 1 处、小车 1 台；控制系统扩容" % (RAIL[key], N_ST[key]), "层", 1))
    O += [
        ("选项：维修站", "小车故障时取下检修用；请说明不设维修站时怎么取车", "套", None),
        ("选项：线头接驳滚筒线", "如贵司认为线头要用滚筒线：写明长 × 宽、是否带动力、能放几个箱", "个", None),
        ("选项：质保期满后年度维保", "服务内容、响应时间", "年", 1),
        ("选项：垂直输送机", "如贵司能供货：26栋 1F → 2F、3F 1 台，28栋 1F → 2F 1 台，运 600 × 400 料箱", "台", 2),
    ]
    for k, (a, b, u, n) in enumerate(O, 1):
        put(ws, r, ["选%d" % k, a, b, u, n, None, None, None], fills=Yp if n else Y)
        ws.row_dimensions[r].height = hgt(b, per=30)
        r += 1
    r += 1
    section(ws, r, "运载小车分项（每台）", 8)
    r += 1
    for k, (a, b) in enumerate([("行走单元", "电机、驱动、行走轮"), ("升降单元", "电机、钢丝带 / 皮带、防坠"), ("控制单元", "控制板、扫码 / 定位、传感器、无线通讯"),
                                ("本体和夹具", "结构件、夹具")], 1):
        put(ws, r, ["车%d" % k, a, b, "台", 1, None, None, None], fills=Yp)
        r += 1
    r += 1
    for lab in ["税率", "交货期（合同签订后天数）", "现场安装工期（天）", "质保期", "付款方式"]:
        put(ws, r, ["", lab, None], fills={3: fill_in})
        ws.cell(row=r, column=2).font = f_b
        r += 1
    ws.freeze_panes = "C5"

    # ------------------------------------------------ 5. 需贵司答复
    ws = sheet("需贵司答复", [6, 76, 56])
    title(ws, "需贵司答复", "请逐条在右栏回复（可另附说明）。", 3)
    header(ws, 4, ["序号", "问题", "贵司答复"])
    QS = [
        "请按附件现行布局重新出各层轨道布置图（DWG）：轨道、道岔、取箱点、接料位、维修位、吊点位置，以及要挪的灯。",
        "每层按平均 %d 趟/时的运力计算：一趟各段时间、每台每小时趟数、要几台、余量多少；高峰时最多能跑几趟。" % (REQ[0][4] // HOURS),
        "多台小车在同一层怎么避让、排队；一台故障时其他车能不能继续跑，故障车怎么取下来。",
        "高度：轨道、小车、吊着的箱子从轨道顶面往下一共占多高？28栋2F、26栋3F 车轨顶不高于 %d 时，满载运行箱底离地能否不低于 %d？" % (CLEAN_VEHICLE, mm(TOTE_MIN)),
        "吊杆间距能否取 600 的倍数落在吊顶分格线上；每个吊点的荷载；在楼板 / 梁上的固定方式；穿吊顶处怎么密封。",
        "无尘车间（按十万级设计）：小车、钢丝带、滑触线的发尘情况，润滑方式，日常清洁要求；有无洁净车间的业绩。",
        "供电方式（滑触线 / 非接触 / 锂电）怎么选；总功率；要我方提供几个配电点、在哪里。",
        "线头接料位：我方参考的简易放箱台（约 %d × %d，带到位检测）能否满足；满箱、空箱是一个位还是两个位；放箱定位精度。" % (mm(STUB_W), mm(STUB_D)),
        "取箱点和垂直输送机怎么对接（满箱出、空箱回）；联动信号由谁做。垂直输送机贵司能否一起供货。",
        "控制系统和我方 WMS 的接口方式（接口文档）；看板、报警、日志内容；软件授权方式。",
        "安全：轨道横穿主通道、走廊的地方（参考路线每层两处）和接料位上方的防坠措施（夹具机械自锁、断电保持、车载防坠挡板）；吊具只在接料位、取箱点升降，接料位有人时不下放（光幕或区域扫描）；钢丝带断裂检测；急停；碰撞检测。",
        "交货期、现场安装和调试工期；需要我方配合的条件（吊顶施工顺序、电源、网络、脚手架、进场时间）。",
        "同类工厂项目（料箱空轨、带升降）案例，能否安排参观。",
    ]
    r = 5
    for k, q in enumerate(QS, 1):
        put(ws, r, [k, q, None], fills={3: fill_in})
        ws.row_dimensions[r].height = max(30, hgt(q, per=36))
        r += 1

    tmp = XLSX + ".tmp.xlsx"
    wb.save(tmp)
    os.replace(tmp, XLSX)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    doc, frames = build_cad()
    pngs = render_png(doc, frames)
    build_xlsx(pngs, False)
    print(XLSX)
    print(DXF)
    for p in pngs:
        print(p)
    for key, fk, *_ in FLOORS:
        print("%s 参考轨道 %.1f m，接料位 %d" % (key, RAIL[key], N_ST[key]))
