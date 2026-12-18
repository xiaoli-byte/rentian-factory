# -*- coding: utf-8 -*-
"""稔田厂区 装修全套图（补充图种）：原始平面图、设备定位尺寸图、地面铺贴图、天花布置图、灯具布置图、空调布置图、设备用电负荷图。

2026-12-07 用户：「我们已经提交报建了。然后现在我们要更新全套图纸了」，给了匠芯 11-30 施工图当「全套」的参照 →
对比后我们缺的图种里，模型有数据、能自己出的 7 类由本脚本出（每类六层各一张，A3 1:160），和 报建施工图（建施-00～21）同一套底图、坐标、图框。
  装施-00 目录、01 说明；02～07 原始平面图；08～13 设备定位尺寸图；14～19 地面铺贴图；20～25 天花布置图；
  26～31 灯具布置图；32～37 空调布置图；38～43 设备用电负荷图。
数从哪来（不写死）：
  · 结构底图、本方案的墙门设备：make_cad_dxf.draw_floor（施工图模式 RT_CD=1），本脚本只删掉这张不要的图层、加这张自己的内容。
  · 地面 / 天花材料做法：匠芯 11-30 地面铺贴图、天花布置图上的标注（FLOOR_FIN / CEIL_ORIG），洁净区、防静电房标「待专项确认」。
  · 灯、天花机、冷媒管：模型/天车装修调整/ceiling_items.json（export_ceiling_items.py 从匠芯 11-28 天花图、11-24 空调图读出、按柱网对到楼内坐标）；
    26栋1F 洁净区里的灯按 网页/campus-src/fit_adjust.json（行车调整后的位置）。逐个和现行墙、柱核对，压墙压柱的标出来。
  · 用电：make_power_load.py 写表之前的明细行（车间设备清单 + 仓储 + 预留），按现行布局的注塑机逐台、楼上设备按名称对到图上位置。
用法：python -X utf8 模型/make_fitout_set.py            # 七类 + 目录说明 + 合并 PDF
      RT_FS_OUT=<目录> 试跑；RT_FS_ONLY=floor,ceil 只跑其中几类（不出 PDF 的目录页也照出）。
出：布局规划/装修全套图/稔田厂区<图名>_<日期>.dxf ×7、稔田厂区装修全套图目录说明_<日期>.dxf、《稔田厂区装修全套图（补充）_<日期>.pdf》。
PDF 由 Python 写出会被 DLP 加密，另行明文写回。
"""
import json
import math
import os
import subprocess
import sys
import tempfile
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from height_table import GRID_MM

KIND = os.environ.get("RT_FS_KIND", "")
DATE = os.environ.get("RT_CAD_DATE") or __import__("datetime").date.today().isoformat()
TAG = DATE.replace("-", "")
OUTDIR = os.environ.get("RT_FS_OUT") or os.path.join(ROOT, "模型", "_出图", "装修全套图")
PFX = "装施"
SETS = OrderedDict([   # 类别 → (图名, 起始图号, 专业)
    ("orig", ("原始平面图", 2, "装饰")),
    ("dim", ("设备定位尺寸图", 8, "装饰")),
    ("floor", ("地面铺贴图", 14, "装饰")),
    ("ceil", ("天花布置图", 20, "装饰")),
    ("light", ("灯具布置图", 26, "电气（点位）")),
    ("ac", ("空调布置图", 32, "暖通（点位）")),
    ("power", ("设备用电负荷图", 38, "电气（负荷）")),
])
# 别的脚本借本脚本的底图流程出自己的图种（如 make_power_system.py 的配电平面图）：子进程环境变量 RT_FS_EXT = json
#   dict(kind, name, start, disc, pfx, keep=[保留的底图图层…], layers=[[名, 色, 线型, 线宽]…], module, func, out, legend, ref)
# 只在带 RT_FS_KIND 的子进程里生效；本脚本自己出装施图时不设这个变量，行为不变。
EXT = json.loads(os.environ.get("RT_FS_EXT") or "null")
if EXT:
    PFX = EXT["pfx"]
    SETS[EXT["kind"]] = (EXT["name"], EXT["start"], EXT["disc"])
OWNER = "深圳市开颜医疗器械有限公司"
PROJECT = "稔田厂区（26栋、28栋）装修工程"
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
SRC_FIT = "匠芯 11-30 施工图"

# 匠芯 11-30 地面铺贴图上各层的做法（26栋 p11 / p33 / p56，28栋 p10 / p25 / p42）
FLOOR_FIN = {"26栋1F": "环氧金刚砂自流平", "26栋2F": "环氧自流平 + 聚氨酯超耐磨面层", "26栋3F": "环氧自流平 + 聚氨酯超耐磨面层",
             "28栋1F": "环氧金刚砂自流平", "28栋2F": "环氧地坪漆", "28栋3F": "环氧地坪漆"}
# 匠芯 11-30 天花布置图：不吊顶的地方 26栋 写「白色乳胶漆」、28栋 写「原顶喷漆」；吊顶 = 600×600 无尘板 CH 3000（26栋3F 按甲方要求同 28栋2F）
CEIL_ORIG = {"26": "原顶刷白色乳胶漆", "28": "原顶喷漆"}
CEIL_GRID = "600×600 无尘板吊顶"
CEIL_GRID_H = {k: GRID_MM if k.startswith("28") or k == "26栋3F" else None for k in ORDER}
# 颜色只表示装修范围，各图层可独立关闭。楼梯与卫生间不计入车间环氧面积。
CLEAN_LAYER = "装-洁净地坪底色"
WC_LAYER = "装-卫生间装修"
STAIR_LAYER = "装-楼梯间装修"
ESD_LAYER = "装-防静电地坪底色"
FINISH_COLORS = {CLEAN_LAYER: (214, 240, 226), WC_LAYER: (196, 230, 251),
                 STAIR_LAYER: (255, 231, 194), ESD_LAYER: (239, 221, 249)}


def finish_rects(key, cores, wc):
    """按原墙分出两座楼梯及厕区，不把货梯井、电房或男卫旁的工具间纳入。"""
    stairs = []
    for room in cores:
        if "楼梯" not in room["name"]:
            continue
        for x0, y0, x1, y1 in room["rects"]:
            if "货梯" in room["name"]:
                # 首层合并建模，按实测图梯井间 200 墙中心分界。
                x1 = {"26栋1F": 8.96, "28栋1F": 8.93}[key]
            stairs.append((x0, y0, x1, y1))
    toilets = [q for r in (wc or {}).get("rooms", []) for q in r["rects"]]
    return stairs, toilets


LAMP_NAME = {"板灯": "平板灯 600×600", "条灯": "吊线平板灯 300×1200"}


def say(*a):
    print(*a, flush=True)


# ============================================================================================ 子进程：出一类图（六层）
def child():
    os.environ["RT_CD"] = "1"
    import ezdxf
    from ezdxf import bbox, xref
    from ezdxf.enums import TextEntityAlignment as TA
    from shapely.geometry import LineString, Point, Polygon, box as sbox
    from shapely.ops import unary_union
    import make_cad_dxf as M
    import floors_upper as FU
    import ceiling_layout as CL

    NAME, START, DISC = SETS[KIND]
    M.NO = {k: "%s-%02d" % (PFX, START + i) for i, k in enumerate(M.ORDER)}
    M.CD_LOG = None
    OUT = EXT["out"] if EXT else os.path.join(OUTDIR, "稔田厂区%s_%s.dxf" % (NAME, TAG))
    LOG = os.environ.get("RT_FS_LOG")
    W = M._wms()
    WL = set(M.PLAN_WALL_LAYERS) | {M.SHOWER_MARK, "稔田-门", "稔田-快速门卷帘", "稔田-新开门洞", "稔田-围网隔断", "稔田-楼板开洞", M.ELEV_LAYER}   # 12-16 门窗标高
    FRAME = {"稔田-说明", "稔田-图框", "稔田-图框细线"}
    KEEP = {
        "orig": FRAME,
        # 12-17 卫生间蹲位、隔板和标注（稔田-卫生间）在设备定位、地面、天花三类图上保留
        "dim": FRAME | WL | {"稔田-产线台", "稔田-设备", "稔田-货架", "稔田-家具", "稔田-行车", "稔田-AMR路线", "稔田-管廊", "稔田-卫生间"},
        "floor": FRAME | WL | {"稔田-房间名称", "稔田-划线区", "稔田-洁净区", "稔田-卫生间"},
        "ceil": FRAME | WL | {"稔田-洁净送回风", "稔田-洁净区", "稔田-行车", "稔田-卫生间"},
        "light": FRAME | WL | {"稔田-产线台", "稔田-行车", "稔田-洁净区"},
        "ac": FRAME | WL | {"稔田-产线台", "稔田-洁净送回风", "稔田-洁净区"},
        "power": FRAME | WL | {"稔田-产线台", "稔田-设备", "稔田-货架"},
    }.get(KIND) or (FRAME | WL | set(EXT["keep"]))
    if KIND in ("dim", "floor"):
        KEEP.add(M.SHOWER_FILL)
    if KIND in ("ceil", "light", "ac"):
        KEEP -= {M.ELEV_LAYER, "稔田-洁净送回风", "稔田-洁净区", "稔田-产线台"}
    FS_LAYERS = [("装-高效", 146, "Continuous", 30), ("装-回风柱", 34, "Continuous", 30),
                 ("装-检修", 34, "DASHED", 13), ("装-排风", 1, "Continuous", 25),
                 ("装-天车", 164, "Continuous", 35), ("装-预留", 174, "DASHED", 18),
                 ("装-填充", 8, "Continuous", 13), ("装-填充2", 82, "Continuous", 13), ("装-填充3", 6, "Continuous", 13), ("装-原状", 8, "Continuous", 13),
                 ("装-分区线", 8, "DASHED", 18), ("装-标注", 7, "Continuous", 13), ("装-图例", 7, "Continuous", 18),
                 ("装-设备尺寸", 3, "Continuous", 13), ("装-灯具", 30, "Continuous", 18), ("装-灯具2", 40, "Continuous", 18),
                 ("装-空调", 5, "Continuous", 25), ("装-冷媒管", 150, "DASHED", 13), ("装-风口", 82, "Continuous", 18),
                 ("装-冲突", 1, "Continuous", 35), ("装-用电", 1, "Continuous", 13)] + [tuple(x) for x in (EXT or {}).get("layers", [])]
    CEILING = json.load(open(os.path.join(HERE, "天车装修调整", "ceiling_items.json"), encoding="utf-8"))

    # ------------------------------------------------------------------ 小工具
    def hatch(sh, msp, poly, layer, pattern, scale, color, angle=0):
        n = 0
        for g in getattr(poly, "geoms", [poly]):
            if g.is_empty or g.geom_type != "Polygon" or g.area < 0.05:
                continue
            h = msp.add_hatch(color=color, dxfattribs=dict(layer=layer))
            if pattern == "SOLID":
                h.set_solid_fill(color=color)
            else:
                h.set_pattern_fill(pattern, scale=scale, color=color, angle=angle)
            h.paths.add_polyline_path([sh.P(x, y) for x, y in list(g.exterior.coords)[:-1]], is_closed=True, flags=1)
            for ring in g.interiors:
                h.paths.add_polyline_path([sh.P(x, y) for x, y in list(ring.coords)[:-1]], is_closed=True, flags=0)
            n += 1
        return n

    def outline(sh, poly, layer):
        for g in getattr(poly, "geoms", [poly]):
            if g.is_empty or g.geom_type != "Polygon":
                continue
            sh.poly([sh.P(x, y) for x, y in list(g.exterior.coords)[:-1]], layer)
            for ring in g.interiors:
                sh.poly([sh.P(x, y) for x, y in list(ring.coords)[:-1]], layer)

    def polys(g):
        return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and not p.is_empty]

    def label_in(sh, poly, lines, hmax=260, hmin=110, layer="装-标注"):
        """在多边形里找一块最大的内接矩形位置写字（取外包框和代表点折中）"""
        best = None
        for p in polys(poly):
            if best is None or p.area > best.area:
                best = p
        if best is None:
            return
        c = best.representative_point()
        x0, y0, x1, y1 = best.bounds
        w = min(x1 - x0, 2 * min(c.x - x0, x1 - c.x) + 0.5)
        h = min(y1 - y0, 2 * min(c.y - y0, y1 - c.y) + 0.5)
        cx, cy = sh.P(c.x, c.y)
        M.fit_label(sh, lines, cx, cy, h * 1000, w * 1000, layer, hmax, hmin=hmin)

    def cores_of(key, fd):
        if key in FU.FLOORS:
            return M.core_rects(key, fd)
        nm1 = ("洗手间", "卫生间", "男卫", "女卫", "楼梯", "货梯", "电梯")           # 1F：标了「现有」的 + 这些名字（core_rects 按名字会把「防静电房」当电房，不用它）
        return [q for r in fd["rooms"] if r.get("core") or any(t in r["name"] for t in nm1) for q in r["rects"]]

    def cols_of(key):
        return FU.fl_cols(FU.FLOORS[key]) if key in FU.FLOORS else (W["COLS28"] if key == "28栋1F" else W["COLS26"])

    def room_regions(key, fd, inner, core):
        """本方案的分区：砌墙的独立房间各一块，其余（车间大厅、通道）按连通块 → [(名称, 多边形)]"""
        out, used = [], []
        for r in fd["rooms"]:
            if not r.get("walled") or r.get("core") or r.get("wallonly") or r.get("sub"):
                continue
            p = unary_union([sbox(*q) for q in r["rects"]]).intersection(inner).difference(core)
            if p.is_empty or p.area < 1.0:
                continue
            out.append((r["name"], p))
            used.append(p)
        rest = inner.difference(core).difference(unary_union(used).buffer(0.01) if used else Polygon())
        k = 0
        for p in polys(rest.buffer(-0.15).buffer(0.15)):
            if p.area < 2.0:
                continue
            k += 1
            out.append(("", p))                                  # 没砌墙围起来的大厅、通道：不单独起名
        return out

    def split_clean(regs, cz):
        """26栋1F：把洁净区单独算一块"""
        if cz.is_empty:
            return regs
        out = []
        for nm, p in regs:
            q = p.difference(cz)
            if not q.is_empty and q.area >= 1.0:
                out.append((nm, q))
        out.append(("洁净区", cz))
        return out

    def rname(nm):
        return nm or "车间及通道"

    NOCEIL26 = bool((W.get("CEIL26") or {}).get("none"))   # 12-16 甲方「注塑车间不做吊顶了」：洁净区保留、不吊顶

    def clean_poly(key):
        if key != "26栋1F" or not W.get("CEIL26"):
            return Polygon()
        return unary_union([sbox(q[0], q[1] + 30.0, q[2], q[3] + 30.0) for q in W["CEIL26"]["rects"]])

    def lamps_of(key):
        import make_power_system as PS
        return PS.get_design()["lights"][key]["lamps"]

    def return_columns(sh, msp, key):
        if key not in FU.UPPER_CLEAN_ROOMS:
            return
        import make_hvac_system as HV
        for code, q in CL.returns(HV.get_design(), key):
            x, y = (q[0]+q[2])/2, (q[1]+q[3])/2
            side = 1 if x < 9 else -1
            hatch(sh, msp, sbox(*q), "装-回风柱", "SOLID", 1, 32)
            sh.poly(sh.rect_pts(q), "装-回风柱")
            sh.text(code, *sh.P(x, y), 180, "装-标注")
            sh.poly(sh.rect_pts([x+side*.2, q[1], x+side*.8, q[3]]), "装-检修")

    def coordinated(sh, msp, key, rows, view):
        import make_hvac_system as HV
        D = HV.get_design()
        if view != "light":
            terms = list(CL.terminals(D, key))
            count = defaultdict(int)
            for kind, x, y, h, code in terms:
                count[kind] += 1
                if kind == "return":
                    if key == "26栋1F":
                        msp.add_circle(sh.P(x, y), 170, dxfattribs=dict(layer="装-回风柱"))
                    continue
                if kind in ("wall", "exhaust"):
                    msp.add_circle(sh.P(x, y), 250, dxfattribs=dict(layer="装-排风" if kind=="exhaust" else "装-空调"))
                    sh.text(code, *sh.P(x, y), 130, "装-标注")
                    continue
                lay = {"hepa": "装-高效", "ac": "装-空调", "fresh": "装-风口"}[kind]
                q = [x-h, y-h, x+h, y+h]
                if kind == "hepa":
                    hatch(sh, msp, sbox(*q), lay, "SOLID", 1, 131)
                    sh.poly(sh.rect_pts([x-.19, y-.19, x+.19, y+.19]), lay)
                elif kind == "ac":
                    for sign in (-1, 1):
                        sh.poly([sh.P(x-h,y+sign*h), sh.P(x+h,y-sign*h)], lay, closed=False)
                    if view == "ac":
                        sh.text(code, *sh.P(x, y+.76), 170, "装-标注")
                else:
                    sh.poly([sh.P(x-h,y-h), sh.P(x+h,y+h)], lay, closed=False)
                sh.poly(sh.rect_pts(q), lay)
            return_columns(sh, msp, key)
            rows.append((("x", "装-空调"), "天花机 %d 台（叉框）  壁挂机 %d 台（G）" % (count["ac"], count["wall"])))
            rows.append((("circle", "装-排风"), "排风 %d（红圈 E）  新风 %d（绿斜框）" % (count["exhaust"], count["fresh"])))
            if count["hepa"]:
                rows.append((("box", "装-高效", 3, 3), "高效送风 %d 个  600×600" % count["hepa"]))
                if key in FU.UPPER_CLEAN_ROOMS:
                    rows.append((("box", "装-回风柱", 5, 1.6), "R 回风柱 %d 根  1200×400  前留600  百叶底150 顶1050" % count["return"]))
                else:
                    rows.append((("circle", "装-回风柱"), "包柱及低位回风 %d 处  百叶底100 顶600" % count["return"]))
            if view == "ceil":
                lamps = lamps_of(key)
                for l in lamps:
                    x, y, a, b = l["x"], l["y"], l["w"]/2, l["h"]/2
                    sh.poly(sh.rect_pts([x-a, y-b, x+a, y+b]), "装-灯具")
                rows.append((("box", "装-灯具", 5, 2), "橙框  灯具 %d 盏  逐回路见电施" % len(lamps)))
        if CL.route(key):
            CL.draw_rail(sh, key, "装-天车", "装-预留")
            rows.append((("line", "装-天车"), "天车中心约2850  顶≤3000  箱底≥2200  两侧各留350"))
            rows.append((("line", "装-预留"), ("含回程及弯道预留  " if key=="26栋3F" else "虚线为预留边界  ") + "跨轨管底≥3050  管距吊杆≥150"))
        if len(rows) > 10 and key.startswith("28"):
            # 28栋上方只容四行。合并原顶与局部装修说明，保留符号和全部标高。
            for i, (sym, text) in enumerate(rows):
                if text.startswith("天花机 "):
                    rows[i] = (sym, text + "  橙框为灯具")
                    break
            if view == "ceil":
                rows[:] = [row for row in rows if not row[1].startswith("橙框")]
        rows.extend((None, t) for t in CL.heights(key))

    def legend(sh, msp, fr, sc, rows, title="图例", colw=125, top=None):
        """左上角图例：rows = [(符号, 文字)]；符号 = ("hatch", 图层, 图案, 比例, 颜色) / ("line", 图层) / ("box", 图层) / ("x", 图层) / ("circle", 图层) / None"""
        fx0, fy0, fx1, fy1 = fr
        x00, y1 = fx0 + 30 * sc, fy1 - 10 * sc
        # 行数多的图例整体上移，标题与首行保持相同间距，仍在装订边内。
        if len(rows) > 12 and KIND in ("ceil", "ac", "light"):
            y1 += 2.2 * sc
        sh.text(title, x00, y1, 3.2 * sc, "装-图例", align=TA.TOP_LEFT)
        per = 7
        if top is not None:                                    # 图上沿（含外尺寸）到图框顶的留白决定一列放几行
            per = max(2, min(7, int(((fy1 - top) / sc - 18.6) / 4.6) + 1))
        while per < 7 and math.ceil(len(rows) / per) * colw > 385:
            per += 1
        for i, (sym, txt) in enumerate(rows):
            x0 = x00 + (i // per) * colw * sc
            y = y1 - (6 + 4.6 * (i % per)) * sc
            pts = [(x0, y - 1.6 * sc), (x0 + 9 * sc, y - 1.6 * sc), (x0 + 9 * sc, y + 1.6 * sc), (x0, y + 1.6 * sc)]
            tx = x0 + 11 * sc
            if sym is None:
                tx = x0
            elif sym[0] == "hatch":
                msp.add_lwpolyline(pts, close=True, dxfattribs=dict(layer="装-图例"))
                if sym[2]:
                    h = msp.add_hatch(color=sym[4], dxfattribs=dict(layer=sym[1]))
                    if sym[2] == "SOLID":
                        h.set_solid_fill(color=sym[4])
                    else:
                        h.set_pattern_fill(sym[2], scale=sym[3], color=sym[4], angle=sym[5] if len(sym) > 5 else 0)
                    h.paths.add_polyline_path(pts, is_closed=True)
            elif sym[0] == "line":
                msp.add_lwpolyline([(x0, y), (x0 + 9 * sc, y)], dxfattribs=dict(layer=sym[1]))
            elif sym[0] == "box":
                w_, h_ = (sym[2], sym[3]) if len(sym) > 3 else (5.0, 2.2)
                msp.add_lwpolyline([(x0 + 4.5 * sc - w_ / 2 * sc, y - h_ / 2 * sc), (x0 + 4.5 * sc + w_ / 2 * sc, y - h_ / 2 * sc),
                                    (x0 + 4.5 * sc + w_ / 2 * sc, y + h_ / 2 * sc), (x0 + 4.5 * sc - w_ / 2 * sc, y + h_ / 2 * sc)], close=True, dxfattribs=dict(layer=sym[1]))
            elif sym[0] == "x":
                q = [(x0 + 3 * sc, y - 1.5 * sc), (x0 + 6 * sc, y - 1.5 * sc), (x0 + 6 * sc, y + 1.5 * sc), (x0 + 3 * sc, y + 1.5 * sc)]
                msp.add_lwpolyline(q, close=True, dxfattribs=dict(layer=sym[1]))
                msp.add_line(q[0], q[2], dxfattribs=dict(layer=sym[1]))
                msp.add_line(q[1], q[3], dxfattribs=dict(layer=sym[1]))
            elif sym[0] == "circle":
                msp.add_circle((x0 + 4.5 * sc, y), 1.5 * sc, dxfattribs=dict(layer=sym[1]))
            sh.text(txt, tx, y, 2.4 * sc, "装-图例", align=TA.MIDDLE_LEFT)

    def add_dim_s(sh, a, b, at, along_ly):
        if along_ly:
            p1, p2, base, ang = sh.P(at, a), sh.P(at, b), sh.P(at, (a + b) / 2), 0
        else:
            p1, p2, base, ang = sh.P(a, at), sh.P(b, at), sh.P((a + b) / 2, at), 90
        sh.msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=ang, dimstyle="RT_DIM_S", dxfattribs=dict(layer="装-设备尺寸")).render()

    # ------------------------------------------------------------------ 各类图的内容
    def do_orig(sh, msp, key, fd, ctx):
        return ["本图是装修公司 2026-11-13 现场实测的原始平面图（墙、柱、门窗、楼梯、外围尺寸、窗台高 LD / 窗顶高 CH），原样沿用，不含本方案的任何改动；我方没有复测。",
                "层高、梁底高度见左下角表（装修公司实测）；放线前按现场复核。"], [], {}

    def do_dim(sh, msp, key, fd, ctx):
        S = fd["shell"]
        Wd, Dp, t = S["W"], S["D"], S.get("t", 0.2)
        objs = []
        for o in fd["objs"]:
            q = o["rect"]
            a = (q[2] - q[0]) * (q[3] - q[1])
            if o["cls"] == "furn" and (o.get("type") in ("办公桌", "椅子") or a < 1.0):
                continue
            if o["cls"] == "unit" or a < 0.25 or not o.get("name"):
                continue
            objs.append(o)
        # 设备名 + 外形（长 × 宽，mm）
        for o in objs:
            q = o["rect"]
            lw = sorted((round((q[2] - q[0]) * 1000 / 10.0) * 10, round((q[3] - q[1]) * 1000 / 10.0) * 10), reverse=True)
            cx, cy, w, h = sh.srect(q)
            M.fit_label(sh, [o["name"], o.get("size") or "%d×%d" % (lw[0], lw[1])], cx, cy, w, h, "稔田-设备文字", 240 if o["cls"] in ("line", "mach") else 180, hmin=80)
        # 平面图上原有的专门尺寸（26栋1F 机台间隔、人行净宽、横断面；28栋1F 货架尺寸链）、通道宽
        nd = 0
        for a, b2, at, along in fd.get("dims", []):
            M.add_dim(sh, a, b2, at, along)
            nd += 1
        ch = fd.get("chain")
        if ch:
            for a, b in zip(ch["pts"], ch["pts"][1:]):
                if b - a > 0.05:
                    M.add_dim(sh, a, b, ch["at"], False)
                    nd += 1
        for r in fd["rooms"]:
            if r.get("aisle") and not r.get("nodim") and not r.get("core"):
                for q in r["rects"]:
                    w, h = q[2] - q[0], q[3] - q[1]
                    if M.wc_dimensions.hall_section(r, q, key) and key in M.toilets():
                        continue
                    if min(w, h) < 0.8 or max(w, h) < 2.5:
                        continue
                    if w <= h:
                        M.add_dim(sh, q[0], q[2], q[1] + h * 0.3, False)
                    else:
                        at = M.wc_dimensions.aisle_position(r, q, key, q[0] + w * .7)
                        M.add_dim(sh, q[1], q[3], at, True)
                    nd += 1
        # 设备到墙 / 柱 / 相邻设备的净距（绿色）
        boxes = [sbox(*o["rect"]) for o in objs]
        static = unary_union([ctx["final"]] + [sbox(*c) for c in ctx["cols"]] +
                             [sbox(-1, -1, Wd + 1, t), sbox(-1, Dp - t, Wd + 1, Dp + 1), sbox(-1, -1, t, Dp + 1), sbox(Wd - t, -1, Wd + 1, Dp + 1)])
        MAXG, seen, ng = 6.0, set(), 0
        for i, o in enumerate(objs):
            x0, y0, x1, y1 = o["rect"]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            for dx, dy, px, py in ((1, 0, x1, cy), (-1, 0, x0, cy), (0, 1, cx, y1), (0, -1, cx, y0)):
                ray = LineString([(px + dx * 0.03, py + dy * 0.03), (px + dx * MAXG, py + dy * MAXG)])
                best = None
                for j, b in enumerate(boxes):
                    if j == i:
                        continue
                    if b.buffer(-0.01).contains(Point(px, py)) or b.distance(Point(px, py)) < 0.03:
                        best = (0.0, j)
                        break
                    it = ray.intersection(b)
                    if not it.is_empty:
                        d = Point(px, py).distance(it)
                        if best is None or d < best[0]:
                            best = (d, j)
                it = ray.intersection(static)
                if not it.is_empty:
                    d = Point(px, py).distance(it)
                    if best is None or d < best[0]:
                        best = (d, None)
                if not best or best[0] < 0.08:
                    continue
                d, j = best
                if j is not None:
                    k = (min(i, j), max(i, j), dx != 0)
                    if k in seen:
                        continue
                    seen.add(k)
                elif d > 4.5:
                    continue
                if dx:
                    add_dim_s(sh, min(px, px + dx * d), max(px, px + dx * d), py, False)
                else:
                    add_dim_s(sh, min(py, py + dy * d), max(py, py + dy * d), px, True)
                ng += 1
        notes = ["设备框内写 名称 和 外形（长 × 宽，mm）；绿色尺寸 = 设备到墙面 / 柱面 / 相邻设备的净距，红色尺寸 = 通道宽和平面布置图上的专门尺寸。设备外形取自生产 11-28 设备尺寸表和注塑机官方规格，进场前以实物为准。",
                 "墙面按本方案墙体外皮，新隔墙厚度按新建墙体图；结构尺寸读自装修公司实测图，放线前现场复核。"]
        if key == "26栋1F":
            notes.append("注塑机定位：机身到柱面 ≥ 600，机台间隔、人行净宽、行车吊钩范围见图；取件单元、输送线、装箱位是配套自动化的占位，最终位置随自动化厂家方案。")
        rows = [(("line", "稔田-尺寸"), "通道宽、机台间隔等专门尺寸（mm）"), (("line", "装-设备尺寸"), "设备到墙 / 柱 / 相邻设备的净距（mm）"),
                (("box", "稔田-产线台"), "产线（框内：名称、长 × 宽）"), (("box", "稔田-设备"), "设备（框内：名称、长 × 宽）")]
        if key in FU.UPPER_CLEAN_ROOMS:
            return_columns(sh, msp, key)
            rows.append((("box", "装-回风柱", 5, 1.6), "R 回风柱 1200×400，虚线前留600检修"))
        if key in M.toilets():
            nd += M.wc_dimensions.draw(sh, key, fd, M.toilets()[key], M.toilet_segments(key))
        return notes, rows, dict(设备=len(objs), 净距尺寸=ng, 专门尺寸=nd)

    def add_core_finishes(sh, msp, key, fd, ctx, rows, ceiling=False):
        wc = M.toilets().get(key)
        cores = FU.FLOORS[key]["cores"] if key in FU.FLOORS else fd["rooms"]
        stairs, toilets = finish_rects(key, cores, wc)
        rest = ctx["core"].intersection(ctx["inner"])
        mask = unary_union([sbox(*q) for q in ctx["cols"]])
        sw = M.stair_shower(key, W)
        if sw:
            mask = mask.union(sbox(*sw["rect"]))
        for layer, boxes in ((WC_LAYER, toilets), (STAIR_LAYER, stairs)):
            if not boxes:
                continue
            zone = unary_union([sbox(*q) for q in boxes]).intersection(rest)
            rest = rest.difference(zone)
            hatch(sh, msp, zone.difference(mask), layer, "SOLID", 1, 9)
            if layer == WC_LAYER:
                if ceiling:
                    ceil = wc["ceil"]
                    label = "卫生间  " + (ceil["text"] + "（防潮）CH %d" % round(ceil["h"] * 1000)
                                      if ceil["h"] else "不吊顶，原顶刷白色防潮乳胶漆")
                else:
                    label = "PT-03 卫生间  防水、防滑地砖，向地漏找坡≥1%%  约 %.1f ㎡" % zone.area
            else:
                label = ("楼梯间  不吊顶，原顶及梯板底修补后刷 A 级无机涂料" if ceiling else
                         "PT-04 楼梯间  踏步及平台铺防滑砖，踏步前缘做防滑槽")
            rows.append((("hatch", layer, "SOLID", 1, 9), label + "（装修公司）"))
        hatch(sh, msp, rest, "装-原状", "ANSI31", 25, 8)
        reserved = "货梯井、电房" if key.endswith("1F") else "货梯井"
        rows.append((("hatch", "装-原状", "ANSI31", 30, 8), reserved + "  保留原状，装修交界处收口"))

    def upper_clean_poly(key, ctx):
        rooms = {nm: p for nm, p in ctx["regions"]}
        return unary_union([rooms[nm] for nm in FU.UPPER_CLEAN_ROOMS[key]])

    def do_floor(sh, msp, key, fd, ctx):
        inner, core, final = ctx["inner"], ctx["core"], ctx["final"]
        design = inner.difference(core)
        rows, notes, stat = [], [], {}
        specials = []
        if key == "26栋1F":
            cz = clean_poly(key).intersection(design)
            if not cz.is_empty:
                specials.append(("PT-01A", "洁净区地面（百万级）：匠芯图为%s，面层、墙地圆弧角待洁净专项确认" % FLOOR_FIN[key], cz, "SOLID", 1, 99, CLEAN_LAYER))
        if key in FU.UPPER_CLEAN_ROOMS:
            cz = upper_clean_poly(key, ctx).intersection(design)
            specials.append(("PT-01A", "十万级无尘车间及更衣区  %s（洁净型）" % FLOOR_FIN[key], cz, "SOLID", 1, 99, CLEAN_LAYER))
            notes.append("PT-01A 按%s做连续洁净面层，平整、不起尘、耐清洗，墙地圆弧密封。配套更衣区同做法，单独核定洁净要求。面积按房间投影估算，施工前核实净用量和材料样板。" % FLOOR_FIN[key])
        if key == "28栋1F" and W.get("ESD28"):
            q = W["ESD28"]["rect"]
            specials.append(("PT-02", "电子仓防静电房  建议防静电环氧自流平，接地及电阻指标由工艺核定", sbox(*q).intersection(design), "SOLID", 1, 9, ESD_LAYER))
        used = unary_union([s[2] for s in specials]) if specials else Polygon()
        main = design.difference(used)
        rows.append((("hatch", "装-图例", None, 0, 7), "PT-01 %s  约 %s ㎡（图中不填充的区域）" % (FLOOR_FIN[key], format(round(main.area), ","))))
        stat["PT-01"] = round(main.area)
        for code, txt, p, pat, scl, col, lay in specials:
            paint = p.difference(final.buffer(0.02))
            if lay in FINISH_COLORS:
                import door_codes
                exclude = list(ctx["cols"]) + door_codes._showers(key)
                paint = paint.difference(unary_union([sbox(*q) for q in exclude]))
            hatch(sh, msp, paint, lay, pat, scl, col)
            outline(sh, p, "装-分区线")
            rows.append((("hatch", lay, pat, scl * 1.2, col), "%s %s  约 %s ㎡" % (code, txt, format(p.area, ",.1f") if key in FU.UPPER_CLEAN_ROOMS else format(round(p.area), ","))))
            stat[code] = round(p.area)
        add_core_finishes(sh, msp, key, fd, ctx, rows)
        rows.append((("line", "稔田-划线区"), "地面划线分区（位置同平面布置图；线宽、颜色按目视化标准）"))
        # 每个房间名下面已有面积；在大房间里再写一次做法代号
        for nm, p in ctx["regions"]:
            parts = [(s[0], p.intersection(s[2])) for s in specials] + [("PT-01", p.difference(used) if specials else p)]
            for code, pp in parts:
                for g in polys(pp):
                    if g.area < 45:
                        continue
                    c = g.buffer(-1.2).representative_point() if not g.buffer(-1.2).is_empty else g.representative_point()
                    cx, cy = sh.P(c.x, c.y)
                    cy -= 1150                                  # 让开房间名和面积（在外包框中心附近），写在它下方（图上 = 往西）
                    tag = code + "  洁净地坪" if key in FU.UPPER_CLEAN_ROOMS and code == "PT-01A" else code
                    if tag != code:
                        cx, cy = sh.P(6.75, 24.9)
                    elif key == "28栋1F" and nm == "电池仓":
                        cx, cy = sh.P(25.12, 47.0)
                    hw = max(520, M.text_w(tag, 260) * 0.65 + 130)
                    sh.text(tag, cx, cy, 260, "装-标注")
                    msp.add_lwpolyline([(cx - hw, cy - 230), (cx + hw, cy - 230), (cx + hw, cy + 230), (cx - hw, cy + 230)], close=True, dxfattribs=dict(layer="装-标注"))
        notes += ["地面做法按%s地面铺贴图：两栋 1F 环氧金刚砂自流平，26栋 2F / 3F 环氧自流平 + 聚氨酯超耐磨面层，28栋 2F / 3F 环氧地坪漆（各层见图例）；颜色、厚度、踢脚由装修公司选样确认。" % SRC_FIT,
                  "分区、房间、地面划线按现行平面布置图（同套 建施-16～21）。门槛、地面高差按实测深化。卫生间排水坡度见图例。"]
        if key == "26栋1F":
            notes.append("洁净区（约 %d ㎡）地面须不起尘、易清洁、耐叉车 / AMR 轮压，墙地交角做圆弧；做法由洁净专项定，定之前先按匠芯的%s报量。注塑机、行车立柱下的基础 / 加厚待设备厂家提资。" % (round(specials[0][2].area) if specials else 0, FLOOR_FIN[key]))
        if key == "28栋1F":
            notes.append("仓储机器人（ACR / AMR / 叉车机器人）行走区对地面平整度、接缝有要求（一般 ≤ 3 mm / 2 m），以设备厂家的地面要求为准，施工前向厂家要书面要求。")
        return notes, rows, stat

    def do_ceil(sh, msp, key, fd, ctx):
        inner, core, final = ctx["inner"], ctx["core"], ctx["final"]
        b = key[:2]
        lamps = CEILING.get(key, {}).get("lamps", [])
        cz = clean_poly(key).intersection(inner)
        area = defaultdict(float)
        gh = CEIL_GRID_H.get(key)
        gtxt = CEIL_GRID + (" CH %d" % gh if gh else "")
        for nm, p in ctx["regions"]:
            pp = p.difference(cz) if not cz.is_empty else p
            if pp.is_empty or pp.area < 1.0:
                continue
            n_pan = sum(1 for l in lamps if l["typ"] == "板灯" and pp.contains(Point(l["x"], l["y"])))
            n_bar = sum(1 for l in lamps if l["typ"] != "板灯" and pp.contains(Point(l["x"], l["y"])))
            if key == "28栋3F" and nm == "接待会议室":
                typ = "石膏板吊顶 CH 3000"
                hatch(sh, msp, pp.difference(final.buffer(0.02)), "装-填充3", "ANSI37", 40, 6)
            elif gh and (nm in FU.UPPER_CLEAN_ROOMS[key] if key in FU.UPPER_CLEAN_ROOMS else n_pan > n_bar):
                typ = gtxt
                hatch(sh, msp, pp.difference(final.buffer(0.02)), "装-填充", "NET", 189, 8)
            else:
                typ = CEIL_ORIG[b]
            area[typ] += pp.area
            if key in FU.UPPER_CLEAN_ROOMS and nm == FU.CLEAN_WORKSHOP:
                M.fit_label(sh, [nm + "（十万级）", typ], *sh.P(10.25, 24.9), 7000, 1600, "装-标注", 340)
            elif pp.area >= 25:
                label_in(sh, pp, [nm, typ] if nm else [typ], hmax=340, hmin=130)
        rows = []
        notes = ["各房间吊顶范围按%s天花图及现行隔墙核对。26栋3F、28栋2F 十万级组装车间及更衣区均用%s，吊顶底 %d。未吊顶处 26栋 原顶刷白色乳胶漆，28栋 原顶喷漆。" % (SRC_FIT, CEIL_GRID, GRID_MM),
                 "梁底高度见左下角表（装修公司实测）；吊顶内的风管、喷淋、线槽未表示。"]
        if not cz.is_empty:
            C = W["CEIL26"]
            CZ = M.clean26(W)
            z = (W.get("CRANE26") or {}).get("z", {})
        if not cz.is_empty and CZ["none"]:
            # 12-16 甲方「注塑车间不做吊顶了」（只取消吊顶，洁净区保留）：洁净区不填充（同其它不吊顶的区域），只留范围线和送风口
            outline(sh, cz, "装-分区线")
            label_in(sh, cz, ["洁净区 不吊顶", "板底及梁刷白色乳胶漆", "层高 %d / 最低梁底 %d  约 %d ㎡" % (CZ["slab"], CZ["beam"], round(cz.area))], hmax=380)
            area["洁净区不吊顶"] += cz.area
            notes.append("洁净区（%s，约 %d ㎡）不吊顶（甲方 12-16 定）：洁净隔墙封到梁底 / 楼板底，顶部封严；板底和梁刷白色乳胶漆，面层不起尘、耐擦洗，缝隙密封。涂层和明装管线防尘做法由净化专业核样。行车主梁顶 %d，最低梁底 %d，中间 %d mm："
                         "行车跨内的灯、风口、喷头、探测器和管线最低点不低于 %d。高效送风口 %d 个（带高效箱，明装在梁窝里）、低位回风为示意，以洁净空调设计为准。"
                         % (C["cls"], round(cz.area), round(z.get("gir1", 0) * 1000), CZ["beam"], CZ["beam"] - round(z.get("gir1", 0) * 1000), CZ["low"], len(C.get("hepa", []))))
            rows.append((("line", "装-分区线"), "洁净区不吊顶，刷白色乳胶漆。层高 %d / 最低梁底 %d  约 %d ㎡（不填充）" % (CZ["slab"], CZ["beam"], round(cz.area))))
        elif not cz.is_empty:
            hatch(sh, msp, cz.difference(final.buffer(0.02)), "装-填充2", "NET", 378, 82)
            outline(sh, cz, "装-分区线")
            label_in(sh, cz, ["洁净吊顶（彩钢板，示意）", "CH %d  约 %d ㎡" % (round(C["h"] * 1000), round(cz.area))], hmax=380)
            area["洁净吊顶 CH %d" % round(C["h"] * 1000)] += cz.area
            notes.append("洁净区吊顶底 %d（%s），吊顶上沿与最低梁底 %d 齐平；行车主梁顶 %d，到吊顶底只有 %d mm，灯和风口要嵌进吊顶、不得下垂。高效送风口 %d 个、低位回风为示意，以洁净空调设计为准。"
                         % (round(C["h"] * 1000), C["cls"], round((W.get("CRANE26") or {}).get("beam", 4.3) * 1000), round(z.get("gir1", 0) * 1000),
                            round((C["h"] - z.get("gir1", C["h"])) * 1000), len(C.get("hepa", []))))
            rows.append((("hatch", "装-填充2", "NET", 300, 82), "洁净吊顶（彩钢板，示意）CH %d  约 %d ㎡" % (round(C["h"] * 1000), round(cz.area))))
            rows.append((("box", "稔田-洁净送回风", 3.0, 3.0), "高效送风口（示意）"))
        for typ, a in area.items():
            if typ.startswith("洁净"):
                continue
            if typ.startswith("600"):
                rows.append((("hatch", "装-填充", "NET", 150, 8), "%s  约 %s ㎡" % (typ, format(round(a), ","))))
            elif typ.startswith("石膏"):
                rows.append((("hatch", "装-填充3", "ANSI37", 45, 6), "%s  约 %s ㎡" % (typ, format(round(a), ","))))
            else:
                rows.append((("hatch", "装-图例", None, 0, 7), "%s  约 %s ㎡（不填充）" % (typ, format(round(a), ","))))
        add_core_finishes(sh, msp, key, fd, ctx, rows, ceiling=True)
        if key in ("26栋3F", "28栋2F"):
            notes.append("无尘板拼缝、嵌入式洁净灯、风口、检修口及吊杆穿板处密封。天车轨道装在吊顶下，封板前安装吊杆。")
        elif key == "26栋2F":
            notes.append("不设吊顶，天车吊点按结构复核图定位。")
        coordinated(sh, msp, key, rows, "ceil")
        notes.append("板缝为示意。先核吊点、灯具、风口及检修口，封板前完成吊杆和隐蔽验收。管线路由、立体交叉见管综。")
        return notes, rows, {k: round(v) for k, v in area.items()}

    def check_items(items, final, colu, half, core):
        """灯 / 天花机 逐个和现行墙、柱核对 → 压到的下标集合；楼梯间、卫生间的灯位按专项复核，不按车间灯位统计碰撞"""
        bad = set()
        obst = unary_union([final.buffer(0.03), colu])
        for i, it in enumerate(items):
            hw, hh = half(it)
            if core.buffer(0.05).contains(Point(it["x"], it["y"])):
                continue
            if sbox(it["x"] - hw, it["y"] - hh, it["x"] + hw, it["y"] + hh).intersects(obst):
                bad.add(i)
        return bad

    def do_light(sh, msp, key, fd, ctx):
        lamps = lamps_of(key)
        upper = key in FU.UPPER_CLEAN_ROOMS
        cz = upper_clean_poly(key, ctx) if upper else clean_poly(key)
        colu = unary_union([sbox(*c) for c in ctx["cols"]])
        bad = check_items(lamps, ctx["final"], colu, lambda l: (l["w"] / 2, l["h"] / 2), ctx["core"])
        cnt, n_clean, n_moved, n_out = defaultdict(int), 0, 0, 0
        for i, l in enumerate(lamps):
            if not ctx["inner"].buffer(0.3).contains(Point(l["x"], l["y"])):
                n_out += 1
                continue
            inclean = (not cz.is_empty) and cz.contains(Point(l["x"], l["y"]))
            lay = "装-灯具2" if inclean else "装-灯具"
            q = [l["x"] - l["w"] / 2, l["y"] - l["h"] / 2, l["x"] + l["w"] / 2, l["y"] + l["h"] / 2]
            sh.poly(sh.rect_pts(q), lay)
            if l["typ"] == "板灯":
                sh.poly([sh.P(q[0], q[1]), sh.P(q[2], q[3])], lay, closed=False)
            ltype = LAMP_NAME.get(l["typ"], l["typ"])
            if inclean:
                if upper:
                    ltype = "洁净灯（吊顶处嵌入齐平 %d，原图%s）" % (GRID_MM, ltype)
                elif NOCEIL26:
                    ltype = "洁净灯（贴梁底 / 楼板底吸顶，匠芯原为%s）" % ltype
                else:
                    ltype = "洁净灯（嵌入吊顶，匠芯原为%s）" % ltype
            cnt[ltype] += 1
            n_clean += inclean
            n_moved += inclean and bool(l.get("shifted"))
            if i in bad:
                msp.add_circle(sh.P(l["x"], l["y"]), 550, dxfattribs=dict(layer="装-冲突"))
        nbad = len([i for i in bad if ctx["inner"].buffer(0.3).contains(Point(lamps[i]["x"], lamps[i]["y"]))])
        # 各房间盏数
        regs = ctx["regions"] if upper else split_clean(ctx["regions"], cz.intersection(ctx["inner"]))
        for nm, p in regs:
            n = sum(1 for l in lamps if p.contains(Point(l["x"], l["y"])))
            if n and p.area >= 12:
                c = p.representative_point()
                cx, cy = sh.P(10.25, 24.9) if upper and nm == FU.CLEAN_WORKSHOP else sh.P(c.x, c.y)
                sh.text("%s  %d 盏" % (rname(nm), n), cx, cy, 260 if p.area > 60 else 150, "装-标注", rot=0 if (p.bounds[3] - p.bounds[1]) >= (p.bounds[2] - p.bounds[0]) else 90)
        rows = []
        for k, v in cnt.items():
            if key in ("26栋3F", "28栋2F", "28栋3F") and k == LAMP_NAME["板灯"]:
                k += "（吊顶处嵌入齐平 %d）" % GRID_MM
            pan = "600" in k and (upper or not k.startswith("洁净"))
            rows.append((("box", "装-灯具2" if k.startswith("洁净") else "装-灯具", 3.0 if pan else 5.5, 3.0 if pan else 1.2), "%s  %d 盏" % (k, v)))
        rows.append((None, "按墙柱、风口、天车及消防点位调整 %d 盏，图示为调整后位置" % sum("shifted" in l for l in lamps)))
        coordinated(sh, msp, key, rows, "light")
        notes = ["灯位取自%s灯具布置图（按柱网对到本图坐标，误差约 ±50 mm），装施与电施共用协调后位置。灯型按匠芯图例：吊线平板灯 300×1200 72 W、平板灯 600×600 60 W、双管防爆灯 300×1200 3×16 W，色温 4000 K（防爆灯的位置本数据未区分）。" % SRC_FIT,
                 "开关、回路、照度计算、应急照明和疏散指示不在本图；应急照明点位见《消防报建底图》。房间内的字 = 房间名和盏数。"]
        if key == "26栋1F":
            if NOCEIL26:
                CZ = M.clean26(W)
                notes.append("洁净区内 %d 盏：洁净区不吊顶（甲方 12-16 定），改洁净灯、贴梁底 / 楼板底吸顶安装，不用吊线；灯最低点不低于 %d（行车主梁顶 %d 以上，最低梁底 %d），"
                             "位置已和高效送风口错开（其中 %d 盏本次移位）；匠芯原图画的是吊线灯，行车跨内不能照装。"
                             % (n_clean, CZ["low"], round(((W.get("CRANE26") or {}).get("z") or {}).get("gir1", 0) * 1000), CZ["beam"], n_moved))
            else:
                notes.append("洁净区内 %d 盏：改洁净灯、嵌入吊顶（吊顶底 %d），位置已按行车和送风口错开（其中 %d 盏相对匠芯图挪过，见《行车对装修的调整清单》）；匠芯原图按不吊顶的吊线灯画，不能照装。"
                             % (n_clean, round(W["CEIL26"]["h"] * 1000), n_moved))
        if upper:
            notes.append("十万级组装车间及配套更衣区共 %d 盏，采用密封嵌入式洁净灯。功率暂按原灯预留，选型后复算照度，避开风口、吊杆和低梁。" % n_clean)
        if key in ("26栋3F", "28栋2F", "26栋2F"):
            notes.append("空轨中心线两侧各 350 范围内不布灯，灯位与轨道厂家核对。")
        if key in ("26栋3F", "28栋2F", "28栋3F"):
            notes.append("吊顶处灯具嵌入吊顶，灯面齐平 %d。无吊顶处建议灯底 3000，避开管线及检修口。" % GRID_MM)
        if n_out:
            notes.append("匠芯图上另有 %d 盏在本层外墙线以外（楼梯间外 / 对位误差），未画。" % n_out)
        return notes, rows, dict(灯=sum(cnt.values()), 压墙柱=nbad, 洁净区=n_clean)

    def do_ac(sh, msp, key, fd, ctx):
        import make_hvac_system as HV
        D = HV.get_design()
        f = D["floors"][key]
        rows = [(("line", "装-冷媒管"), "冷媒、凝水分管敷设  支管坡向排水点  i≥0.010")]
        for sys in f["cf"]["systems"]:
            if sys["st"] == "保留":
                for pl in sys["route"]:
                    if len(pl) >= 2:
                        sh.poly([sh.P(*p[:2]) for p in pl], "装-冷媒管", closed=False)
        for a, b in f["pipes"]:
            sh.poly([sh.P(*a), sh.P(*b)], "装-冷媒管", closed=False)
        if f["n_cancel"]:
            rows.append((None, ("十万级车间" if key in FU.UPPER_CLEAN_ROOMS else "注塑洁净区") +
                         "改用净化空调，取消旧图天花机%d台" % f["n_cancel"]))
        coordinated(sh, msp, key, rows, "ac")
        notes = ["空调按暖施现行位置。N 为保留天花机，G 为壁挂机，E 为排风。冷媒与凝水管分开保温，检修侧避天车及吊杆。详暖施-09～20。",
                 "吊顶内顺梁间排管。洁净区的送风口、灯具和检修口做密封收边，低位回风正面不得堆物。"]
        return notes, rows, dict(天花机=f["n_plan"]-f["n_cancel"], 取消=f["n_cancel"])

    # 图上的设备名（生产 11-28 设备尺寸表的叫法）→ 车间设备清单（用电需求表）里的叫法；按机型和台数对的，待生产确认
    P_ALIAS = {"绣花机": "多头电脑绣花机", "激光机": "CO₂双头激光切割机", "花样机": "电脑花样机", "平车": "电脑平车", "高车": "电脑平车",
               "四柱液压机（小）": "四柱液压裁断机", "四柱液压机（大）": "四柱液压裁断机", "摇臂裁切机": "液压裁断机",
               "包装过膜机（小）": "全自动切角包膜机", "包装过膜机（大）": "全自动包膜机", "老化柜": "老化设备", "老化架": "老化设备"}
    P_SMALL = {"电洛铁", "电脑", "照明", "PE样品室"}                 # 清单里按数量给的小件 / 分项，不逐台画
    P_NOLABEL = {"老化架"}                                      # 老化位 0.2 kW × 200 分在 10 个架上，不逐架写
    P_PASSIVE = ("台", "架", "位", "静电测试")                    # 不用电的（返工台、待返工架、码垛位、留样架…）

    def power_rows():
        src = open(os.path.join(HERE, "make_power_load.py"), encoding="utf-8").read()
        cut = src.index("# ---------------------------------------------------------------- 写表")
        PL = {"__file__": os.path.join(HERE, "make_power_load.py"), "__name__": "make_power_load_rows"}
        exec(src[:cut], PL)
        # 清单的楼层和现行布局不一致的（如 26栋 老化、包装设备清单写在 2F，现行布局在 3F）：按图上位置归层
        drawn = defaultdict(lambda: defaultdict(set))          # 楼栋 → 清单名 → {楼层}
        for key, fl in FU.FLOORS.items():
            for e in fl.get("equip", []):
                drawn[key[:3]][P_ALIAS.get(e[0], e[0])].add(key[3:])
            if fl.get("lines"):
                drawn[key[:3]]["流水线"].add(key[3:])
        moved = []
        for r in PL["ROWS"]:
            r["floor0"] = r["floor"]
            fs = drawn.get(r["bld"], {}).get(r["name"])
            if r["how"][0] == "mul" and fs and r["floor"] not in fs and len(fs) == 1 and r["floor"] in ("1F", "2F", "3F"):
                r["floor"] = next(iter(fs))
                moved.append(r)
        PL["MOVED"] = moved
        return PL

    def do_power(sh, msp, key, fd, ctx):
        PL = ctx["PL"]
        ROWS, PV = PL["ROWS"], PL["PV"]
        b, fl = key[:3], key[3:]
        KX = {g[0]: (g[1], g[3]) for g in PL["GROUPS"]}

        def pe(row):
            how = row["how"]
            if how[0] == "mul":
                return (row["kw"] or 0) * (row["qty"] or 0)
            if how[0] == "par":
                return row["qty"] * PV[how[1]][0] / how[2]
            if how[0] == "cool":
                return row["qty"] * PV[how[1]][0] / PV["COP"][0] / 1000
            return PV["UTIL"][0] * sum(pe(ROWS[j]) for j in how[1])
        mine = [r for r in ROWS if r["bld"] == b and r["floor"] == fl]
        placed, n_lab, kw_lab = defaultdict(int), 0, 0.0
        n_mach, tbd, nopower = 0, [], defaultdict(int)

        def lab(q, txt, h=150):
            cx, cy, w, hh = sh.srect(q)
            M.fit_label(sh, txt, cx, cy, w, hh, "装-用电", h, hmin=80)
        by = defaultdict(list)
        for r in mine:
            if r["how"][0] == "mul" and r["kw"]:
                by[r["name"]].append(r)
        if key == "26栋1F":
            import make_power_system as PS
            KW = PS.machine_ratings(ROWS)
            for o in fd["objs"]:
                if o["cls"] != "mach":
                    continue
                parts = o["name"].split(" ", 1)
                kind = parts[1] if len(parts) > 1 else o["name"]
                ton = kind.rsplit(" ", 1)[-1]
                kw = KW.get(kind, KW.get(ton))
                estimate = not kw
                if estimate:
                    kw = PS.SUPP["MACH_KW"][ton][0]
                lab(o["rect"], [o["name"], ("预留 " if estimate else "") + "%g kW" % kw], 220)
                n_mach += 1
                if kw:
                    n_lab += 1
                    kw_lab += kw
                else:
                    tbd.append(o["name"])
        else:
            FLD = FU.FLOORS.get(key, {})
            full = {}                                         # 图上的短名 + 位置 → 尺寸表全名
            for e in FLD.get("equip", []):
                nm = e[0]
                short = FU.DEV[nm][3] if nm in getattr(FU, "DEV", {}) else nm
                full[(short, tuple(round(v, 2) for v in e[1]))] = nm
            for o in fd["objs"]:
                if o["cls"] == "line":
                    rs = by.get("流水线")
                    if rs:
                        lab(o["rect"], [o["name"], "%g kW" % rs[0]["kw"]], 200)
                        placed["流水线"] += 1
                        n_lab += 1
                        kw_lab += rs[0]["kw"]
                    continue
                if o["cls"] != "equip":
                    continue
                nm0 = full.get((o["name"], tuple(round(v, 2) for v in o["rect"])), o["name"])
                nm = P_ALIAS.get(nm0, nm0)
                rs = by.get(nm)
                if not rs or nm0 in P_NOLABEL:
                    if not rs and nm0 and key != "28栋1F" and not any(t in nm0 for t in P_PASSIVE):
                        nopower[nm0] += 1
                    continue
                if nm0 == "老化柜":
                    row = max(rs, key=lambda r: r["kw"])
                else:
                    k = placed[nm]
                    acc, row = 0, rs[-1]
                    for r in rs:                                # 同名多行（功率不同）：按清单数量依次分
                        acc += r["qty"]
                        if k < acc:
                            row = r
                            break
                placed[nm] += 1
                lab(o["rect"], [o["name"], "%g" % row["kw"]], 130)
                n_lab += 1
                kw_lab += row["kw"]
        # 汇总（按类别）：装机、需要系数（下限）、计算有功
        grp = OrderedDict()
        if key == "26栋1F":                                     # 注塑机、辅机按现行布局的台数重算（车间设备清单还是旧的机型台数）
            grp["G01"] = ["注塑机（现行布局 %d 台%s）" % (n_mach, "，%d 台功率待定未计" % len(tbd) if tbd else ""), kw_lab, KX["G01"][1]]
        for r in mine:
            g = r["g"]
            if g == "G00":
                continue
            if key == "26栋1F" and g in ("G01", "G02", "G03"):
                continue
            d = grp.setdefault(g, [KX[g][0], 0.0, KX[g][1]])
            if key == "26栋1F" and g == "G04" and r["how"][0] == "par":
                d[0] = "注塑辅机预留（%d 台 × %g kW）" % (n_mach, PV[r["how"][1]][0] / r["how"][2])
                d[1] += n_mach * PV[r["how"][1]][0] / r["how"][2]
            else:
                d[1] += pe(r)
        tot_p = sum(v[1] for v in grp.values())
        tot_c = sum(v[1] * v[2] for v in grp.values())
        rows = [(None, "本层用电负荷（按现行布局归层）")]
        for g, (nm, pw, kx) in grp.items():
            rows.append((None, "%s：装机 %.0f kW × Kx %.2f = %.0f kW" % (nm, pw, kx, pw * kx)))
        rows.append((None, "合计：装机 %.0f kW，计算有功约 %.0f kW（未乘同时系数）" % (tot_p, tot_c)))
        notes = ["设备框内的数字 = 单台功率（kW），取自车间设备清单（26栋 / 28栋 用电需求表，生产提供），产线按每条流水线的功率写；图上设备名（设备尺寸表的叫法）和清单名不同的按机型、台数对应：%s，待生产确认。"
                 % "、".join("%s = %s" % (k, v.replace("₂", "2")) for k, v in P_ALIAS.items() if k not in ("高车", "老化架", "四柱液压机（大）", "包装过膜机（大）")),
                 "左上角表 = 本层装机功率、需要系数（取下限）和计算有功，含照明、空调预留和按面积估的项，是给电气设计配电用的提资，不是配电系统图；电缆、配电箱、回路由电气设计出图。清单写的楼层和现行布局不一致的设备，按图上所在楼层归层。楼顶和跨楼层的项（空压机、冷却水、扩产机械臂、垂直输送机、天车）不在各层表里，全厂合计见《设备清单及用电（按楼栋楼层）》。"]
        own = ["图上写了功率的设备 %d 台、合计 %.0f kW。" % (n_lab, kw_lab)] if n_lab else []
        mv = sorted({r["name"].replace("₂", "2") for r in PL["MOVED"] if r["bld"] == b and r["floor"] == fl})
        if mv:
            own.append("清单写在别的楼层、按现行布局归到本层的：%s。" % "、".join(mv))
        diff = []
        small = []
        if key not in ("26栋1F", "28栋1F"):
            for nm, rs in by.items():
                q = sum(r["qty"] for r in rs)
                if nm in P_SMALL:
                    small.append("%s %d" % (nm, q))
                elif placed.get(nm, 0) != q and not (nm == "老化设备" and placed.get(nm, 0) > 0):
                    diff.append("%s %d / %d" % (nm.replace("₂", "2"), placed.get(nm, 0), q))
        if small:
            own.append("不逐台画位置、按清单数量计入合计的：%s。" % "、".join(small))
        if diff:
            own.append("图上台数和清单台数不一致的（图上 / 清单；清单计入左上角合计，点位或台数待生产确认）：%s。" % "；".join(diff))
        if nopower:
            own.append("图上有、清单里没有功率的设备：%s；功率待厂家提供，未计入合计。" % "、".join("%s %d 台" % (k, v) for k, v in nopower.items()))
        if key == "26栋1F":
            own.append("注塑机按现行布局 %d 台逐台写功率：取车间设备清单同品牌同吨位的数，清单里没有该品牌的按同吨位取%s。车间设备清单的机型台数还是旧的（含震雄 120T、百赞立式 80T，现行布局里没有），左上角注塑机、辅机两行已按现行布局重算；《用电负荷测算》《设备清单及用电》两份表（11 月版）没有重出。"
                       % (n_mach, "；%s 清单里没有同吨位，功率待定、未计入合计" % "、".join(tbd) if tbd else ""))
            rows.append((None, "净化空调另见 26-1AK1。主机发热及冷量见暖施-04、15"))
            own.append("辅机（模温机、干燥机、机械手）按每台注塑机 %g kW 预留计入合计，逐台点位随注塑机；空压机、冷却水在楼顶 / 室外，不在本层图上。" % PV["AUX"][0])
        if key == "28栋1F":
            own.append("本层用电设备是仓储机器人充电桩、输送线、工作站、RFID 门等（见左上角表），点位见平面布置图和仓储方案，图上没有逐台写功率。")
        return notes + own, rows, dict(标注=n_lab, 标注kW=round(kw_lab), 装机=round(tot_p), 计算有功=round(tot_c), 无功率设备=dict(nopower))

    DO = dict(orig=do_orig, dim=do_dim, floor=do_floor, ceil=do_ceil, light=do_light, ac=do_ac, power=do_power).get(KIND)
    if EXT:                                                # 外部图种：画图函数在别的模块里，把这里的小工具一起传过去
        _mod = __import__(EXT["module"])
        _tools = dict(M=M, FU=FU, W=W, TA=TA, hatch=hatch, outline=outline, polys=polys, label_in=label_in, clean_poly=clean_poly,
                      sbox=sbox, unary_union=unary_union, Polygon=Polygon, LineString=LineString, Point=Point)
        DO = lambda sh, msp, key, fd, ctx: getattr(_mod, EXT["func"])(sh, msp, key, fd, dict(ctx, **_tools))

    # ------------------------------------------------------------------ 主流程（同 make_permit_walls.main）
    say("读原图", M.SRC)
    src = ezdxf.readfile(M.SRC)
    picked = defaultdict(list)
    for e in src.modelspace():
        if e.dxf.layer not in M.KEEP:
            continue
        p = M.anchor(e)
        if p is None:
            continue
        for k, bx in M.SHEET_BOX.items():
            if bx[0] <= p[0] <= bx[2] and bx[1] <= p[1] <= bx[3]:
                picked[k].append(e)
                break
    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.header["$INSUNITS"] = 4
    doc.styles.add("RT_HEI", font="simhei.ttf")
    doc.styles.add("RT_NUM", font="arial.ttf")
    for name, col, lt, lw in M.LAYERS + FS_LAYERS:
        if name not in doc.layers:
            doc.layers.add(name, color=col, linetype=lt, lineweight=lw)
    base_ds = dict(dimtxt=200, dimasz=100, dimtsz=80, dimexe=80, dimexo=60, dimgap=40, dimdec=0, dimtad=1, dimtih=0, dimtoh=0,
                   dimclrd=1, dimclre=1, dimclrt=1, dimlfac=1, dimtxsty="RT_NUM")
    ds = doc.dimstyles.new("RT_DIM")
    for k, v in base_ds.items():
        setattr(ds.dxf, k, v)
    ds2 = doc.dimstyles.new("RT_DIM_S")
    for k, v in dict(base_ds, dimtxt=150, dimasz=70, dimtsz=55, dimexe=50, dimexo=30, dimgap=30, dimclrd=3, dimclre=3, dimclrt=3).items():
        setattr(ds2.dxf, k, v)
    doc.header["$LTSCALE"] = 60
    msp = doc.modelspace()
    loader = xref.Loader(src, doc, conflict_policy=xref.ConflictPolicy.KEEP)
    allh = {e.dxf.handle for k in M.ORDER for e in picked[k]}
    loader.load_modelspace(filter_fn=lambda e: e.dxf.handle in allh)
    loader.execute()
    base = M.base_by_sheet(msp, M.ORDER)
    PL = power_rows() if KIND == "power" else None
    recs = []
    for key in M.ORDER:
        n0 = len(msp)
        sh, fd = M.draw_floor(doc, msp, key, picked[key], wc_detail=KIND == "dim")
        if KIND == "wplan":
            M.wc_dimensions.add_view(sh, key, fd, M.toilets().get(key), water=True)
        ents = list(msp)[n0:]
        by_layer, final = M.plan_walls(sh, ents)
        if KIND != "orig":
            M.strip_demolished(sh, key, fd, base[key], final)
        for e in [e for e in ents if e.dxf.layer.startswith("稔田-") and e.dxf.layer not in KEEP]:
            msp.delete_entity(e)
        S = fd["shell"]
        t = S.get("t", 0.2)
        inner = sbox(t, t, S["W"] - t, S["D"] - t)
        core = unary_union([sbox(*q) for q in cores_of(key, fd)] or [Polygon()])
        ctx = dict(final=final, by_layer=by_layer, inner=inner, core=core, cols=cols_of(key), PL=PL)
        ctx["regions"] = room_regions(key, fd, inner, core) if KIND != "orig" else []
        notes, rows, stat = DO(sh, msp, key, fd, ctx)
        say("  %s %s：%s" % (key, NAME, stat))
        fd["notes"] = notes
        fd["n_notes"] = len(notes)
        fd["cad"] = False
        ext = bbox.extents([e for e in picked[key] if e.dxf.layer in ("01-原建筑墙、柱", "01-平面外尺寸")])
        M.CD_SET = "新建墙体图" if rows else ""              # 要图例的：图往下挪，上面留图例的位置（frame_cd 认这个册名）
        n1 = len(msp)
        fr, sc = M.frame(sh, key, fd, ((ext.extmin.x, ext.extmin.y), (ext.extmax.x, ext.extmax.y)))
        title = None
        for e in list(msp)[n1:]:
            if e.dxftype() != "TEXT":
                continue
            s = e.dxf.text
            s2 = s.replace("平面布置图", NAME).replace("建筑（装修）", DISC).replace("建施-01《施工图设计说明》", (EXT or {}).get("ref") or "%s-01《说明》" % PFX)
            if s2 != s:
                if len(s2) > len(s) and "说明：" not in s2:
                    e.dxf.height = e.dxf.height * len(s) / len(s2)
                e.dxf.text = s2
                if NAME in s2 and "栋" in s2 and title is None:
                    title = s2
        if rows:
            legend(sh, msp, fr, sc, rows, title=(EXT or {}).get("legend") or ("图例" if KIND != "power" else "负荷汇总"), top=ext.extmax.y)
        recs.append(dict(kind=KIND, set=NAME, key=key, no=M.NO[key], title=title or "%s%s" % (key, NAME), box=list(fr), notes=notes, stat=stat))
    if KIND in ("floor", "ceil"):
        order = dict(msp.get_redraw_order())
        for h in msp.query("HATCH"):
            layer = h.dxf.layer
            if layer in FINISH_COLORS:
                if layer not in doc.layers:
                    doc.layers.add(layer, color=9)
                h.rgb = FINISH_COLORS[layer]
                order[h.dxf.handle] = "1"
        msp.set_redraw_order(order)
    os.makedirs(OUTDIR, exist_ok=True)
    tmp = OUT + ".tmp"
    import dxf_view
    say("  底图门窗高度标注换成标高：%s" % M.elev_base(doc, msp))   # 12-16
    dxf_view.fit_view(doc)                                 # 12-08 打开即显示全图
    doc.saveas(tmp)
    ezdxf.readfile(tmp)
    os.replace(tmp, OUT)
    say("saved", OUT)
    if LOG:
        with open(LOG, "w", encoding="utf-8") as f:
            json.dump(dict(out=OUT, recs=recs), f, ensure_ascii=False)


# ============================================================================================ 主进程：七类 + 目录说明 + PDF
def text_w(s, h):
    return sum(h * (0.8 if ord(c) > 0x2E80 else 0.48) for c in s) * 1.4


def wrap(s, h, maxw):
    out, cur = [], ""
    for ch in s:
        if text_w(cur + ch, h) * 1.12 > maxw and cur and ch not in "，。；、）》：」 %":      # 行首不放标点
            out.append(cur)
            cur = ""
        cur += ch
    if cur:
        out.append(cur)
    return out


GENERAL = [
    ("一、这套图是什么", [
        "建设单位：%s。工程名称：%s。本套是 建筑（装修）施工图（报建）建施-00～21 之外的补充图种：原始平面图、设备定位尺寸图、地面铺贴图、天花布置图、灯具布置图、空调布置图、设备用电负荷图，六层各一张。" % (OWNER, PROJECT),
        "底图、坐标、墙门、设备和 建施-16～21 平面布置图是同一时刻的模型（出图日期见图签）；尺寸单位 mm，标高 / 高度单位 mm（CH = 完成面到地面），图左为北。",
        "地面、天花、灯具、空调的做法和点位沿用装修公司（匠芯）2026-11-30 施工图、11-24 空调图，套到现行布局上并逐个和现行墙、柱核对；装修公司那套图的平面还是旧布局（如 26栋1F 16 台注塑机、无洁净区），以本套的平面为准。"]),
    ("二、还没有的图（要专业设计出）", [
        "开关连线图、照明走线图、插座布置图 / 走线图、配电系统图、给排水图、弱电（网络、监控）图：本套没有，由装修公司 / 电气、给排水专业设计出图；本套的设备用电负荷图和《设备清单及用电（按楼栋楼层）》是给他们的提资。",
        "洁净车间专项（净化空调、压差、风淋、洁净灯具）、注塑工艺管线（供料、冷却水、压缩空气）、行车和空中输送轨道的厂家深化图、消防（喷淋、烟感、报警、排烟）：由相应专项 / 厂家 / 消防设计单位出图。",
        "本套图签的设计、校对、审核、审定和出图章留空，须经有资质的设计单位复核、签字、盖章后才能作为施工依据。"]),
    ("装修公司施工范围（两栋各层）", [
        "两端楼梯间及各层现有卫生间纳入装修公司报价及施工，含拆旧、基层修补、成品保护、设备接口及收口。货梯井、电房保留。色块为范围示意，现场复尺计量。",
        "PT-03 卫生间含前室。墙地防水按 GB 55030 第 4.6 节。盥洗处墙面防水高≥1200，其余泛水≥250。门口防外溢，管根、地漏密封，做蓄水及排水检查。地铺防滑砖，墙砖到顶。洁具、台盆、隔断门、五金、镜面、照明、排风及给排水接驳一并完成。厕位按匠芯，隔板及门板实高 2100。",
        "PT-04 楼梯间踏步、平台铺防滑砖，配踢脚和防滑槽，墙顶、梯板底做 A 级无机涂料，修整栏杆扶手。按展开面计量，复核踏步高宽、平台净宽及防火门开启净空。"]),
]


def front_dxf(sets, path):
    import ezdxf
    from ezdxf.enums import TextEntityAlignment as TA
    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.styles.add("RT_HEI", font="simhei.ttf")
    for nm, col in (("稔田-图框", 7), ("稔田-图框细线", 7), ("稔田-说明", 7)):
        doc.layers.add(nm, color=col, lineweight=50 if nm == "稔田-图框" else 18)
    msp = doc.modelspace()
    frames = []

    def T(s, x, y, h, align=TA.BOTTOM_LEFT):
        t = msp.add_text(s, height=h, dxfattribs=dict(layer="稔田-说明", style="RT_HEI", width=0.8))
        t.set_placement((x, y), align=align)

    def R(x0, y0, x1, y1, lay="稔田-图框细线"):
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs=dict(layer=lay))

    def sheet(i, no, title):
        fx0, fy0 = i * 460.0, 0.0
        fx1, fy1 = fx0 + 420, 297.0
        R(fx0, fy0, fx1, fy1)
        ix0, iy0, ix1, iy1 = fx0 + 25, 5.0, fx1 - 5, fy1 - 5
        R(ix0, iy0, ix1, iy1, "稔田-图框")
        th = 30.0
        ty = iy0 + th
        stamp_w, sign_w = 50.0, 46.0
        mx1 = ix1 - stamp_w - sign_w
        mw = mx1 - ix0
        hr = th / 2

        def cell(x, y, w, h, k, v, hv=3.4):
            R(x, y, x + w, y + h)
            T(k, x + 1.5, y + h - 1.2, 2.0, TA.TOP_LEFT)
            hh = hv
            while text_w(v, hh) > w - 3 and hh > 1.6:
                hh -= 0.1
            if v:
                T(v, x + w / 2, y + h * 0.42, hh, TA.MIDDLE_CENTER)
        x = ix0
        for k, v, f in (("建设单位", OWNER, 0.30), ("工程名称", PROJECT, 0.32), ("图名", title, 0.38)):
            cell(x, iy0 + hr, mw * f, hr, k, v)
            x += mw * f
        x = ix0
        for k, v, f in (("图号", no, 0.18), ("比例", "—", 0.18), ("日期", DATE, 0.20), ("阶段", "施工图", 0.18), ("专业", "装饰", 0.26)):
            cell(x, iy0, mw * f, hr, k, v)
            x += mw * f
        for j, k in enumerate(("设计", "校对", "审核", "审定")):
            y = iy0 + th - (j + 1) * th / 4
            R(mx1, y, mx1 + sign_w, y + th / 4)
            msp.add_line((mx1 + 12, y), (mx1 + 12, y + th / 4), dxfattribs=dict(layer="稔田-图框细线"))
            T(k, mx1 + 6, y + th / 8, 2.2, TA.MIDDLE_CENTER)
        R(ix1 - stamp_w, iy0, ix1, ty)
        T("设计单位出图章 / 注册章", ix1 - stamp_w / 2, ty - 2.2, 2.2, TA.TOP_CENTER)
        frames.append((no, title, (fx0, fy0, fx1, fy1)))
        return ix0 + 6, ty + 6, ix1 - 6, iy1 - 6

    # 装施-00 目录（两栏）
    x0, y0, x1, y1 = sheet(0, "%s-00" % PFX, "图纸目录")
    T("%s  %s" % (OWNER, PROJECT), (x0 + x1) / 2, y1 - 6, 6.0, TA.MIDDLE_CENTER)
    T("装修全套图（补充图种）· 图纸目录", (x0 + x1) / 2, y1 - 16, 5.0, TA.MIDDLE_CENTER)
    rows = [("%s-00" % PFX, "图纸目录", "A3", "—"), ("%s-01" % PFX, "说明", "A3", "—")]
    for s in sets:
        for r in s["recs"]:
            rows.append((r["no"], r["title"], "A3", "1:160"))
    cw = [22, 104, 14, 18]
    per = int(math.ceil((len(rows)) / 2.0))
    rh = min(6.2, (y1 - 30 - y0 - 14) / (per + 1))
    for c in range(2):
        xs = [x0 + 8 + c * 186]
        for w in cw:
            xs.append(xs[-1] + w)
        y = y1 - 26
        for i, row in enumerate([("图号", "图名", "图幅", "比例")] + rows[c * per:(c + 1) * per]):
            R(xs[0], y - rh, xs[-1], y)
            for j, v in enumerate(row):
                if j:
                    msp.add_line((xs[j], y - rh), (xs[j], y), dxfattribs=dict(layer="稔田-图框细线"))
                hh = 2.6
                while text_w(v, hh) > cw[j] - 2 and hh > 1.4:
                    hh -= 0.1
                T(v, xs[j] + 1.5, y - rh / 2, hh, TA.MIDDLE_LEFT)
            y -= rh
    T("配套另册：《稔田厂区装修工程建筑施工图（报建）》建施-00～21（目录、说明、门窗表、拆除 / 新建墙体图、平面布置图）；《稔田厂区消防报建底图》XF-00～14。", x0 + 8, y0 + 6, 2.6)
    T("没有的图种（开关 / 照明走线、插座、配电系统、给排水、弱电、洁净专项、工艺管线、消防喷淋报警）见 %s-01 说明第二节。" % PFX, x0 + 8, y0 + 1.5, 2.6)
    # 装施-01 说明（两栏，放不下缩字）
    paras = []
    for head, items in GENERAL:
        paras.append(("h", head))
        paras += [("p", t) for t in items]
    cn = "三四五六七八九十"
    for i, s in enumerate(sets):
        paras.append(("h", "%s、%s（%s～%s）" % (cn[i], s["name"], s["recs"][0]["no"], s["recs"][-1]["no"])))
        cnt = defaultdict(int)
        for r in s["recs"]:
            for t in set(r["notes"]):
                cnt[t] += 1
        common = [t for t in s["recs"][0]["notes"] if cnt[t] == len(s["recs"])]
        paras += [("p", t) for t in common]
        done = set()
        for r in s["recs"]:
            for t in r["notes"]:
                if t in common or t in done:
                    continue
                done.add(t)
                who = [q for q in s["recs"] if t in q["notes"]]            # 同一句话几层共用的写在一起
                paras.append(("p", "%s（%s）：%s" % ("、".join(q["no"] for q in who), "、".join(q["key"] for q in who), t)))
    a = sheet(1, "%s-01" % PFX, "说明")
    ncol = 3
    cwid = (a[2] - a[0] - 8 * (ncol - 1)) / ncol
    cols = [(a[0] + k * (cwid + 8), a[1], a[0] + k * (cwid + 8) + cwid, a[3] - 10) for k in range(ncol)]
    T("装修全套图（补充图种）说明", (a[0] + a[2]) / 2, a[3] - 3, 5.0, TA.MIDDLE_CENTER)
    fh = 2.4
    while True:
        lines = []
        for kind, t in paras:
            h = fh * (1.15 if kind == "h" else 1.0)
            lines += [(kind, ln, h) for ln in wrap(t, h, cwid)]
        placed, ci, y, ok = [], 0, cols[0][3], True
        for kind, ln, h in lines:
            dy = h * (1.7 if kind == "h" else 1.45)
            if y - dy < cols[ci][1]:
                ci += 1
                if ci >= len(cols):
                    ok = False
                    break
                y = cols[ci][3]
            y -= dy
            placed.append((cols[ci][0], y, ln, h))
        if ok or fh <= 1.5:
            break
        fh -= 0.1
    if not ok:
        say("  ！说明一张放不下（字号已到 %.1f mm）" % fh)
    else:
        say("  说明字号 %.1f mm" % fh)
    for x, y, ln, h in placed:
        T(ln, x, y, h)
    import dxf_view
    dxf_view.fit_view(doc)                                 # 12-08 打开即显示全图
    doc.saveas(path + ".tmp")
    ezdxf.readfile(path + ".tmp")
    os.replace(path + ".tmp", path)
    return frames


def render_all(jobs, out_pdf):
    import pymupdf
    from concurrent.futures import ProcessPoolExecutor
    import make_fire_dxf as F
    pages = {}
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        futs = [ex.submit(F._render_one, p, no, box) for p, no, box in jobs]
        for f in futs:
            no, pdf = f.result()
            pages[no] = pdf
            say("  render", no)
    out = pymupdf.open()
    for no in sorted(pages, key=lambda s: int(s.split("-")[1])):
        out.insert_pdf(pymupdf.open("pdf", pages[no]))
    out.set_metadata(dict(title="%s %s 装修全套图（补充图种） %s" % (OWNER, PROJECT, DATE), author="", subject="施工图"))
    out.save(out_pdf + ".tmp", garbage=3, deflate=True)
    os.replace(out_pdf + ".tmp", out_pdf)
    say("saved", out_pdf, len(pages), "pages")


def main():
    only = [k for k in os.environ.get("RT_FS_ONLY", "").split(",") if k]
    kinds = [k for k in SETS if not only or k in only]
    tmp = tempfile.mkdtemp(prefix="rt_fs_")
    os.makedirs(OUTDIR, exist_ok=True)
    procs = []
    for k in kinds:
        env = dict(os.environ, RT_CD="1", RT_FS_KIND=k, RT_FS_OUT=OUTDIR, RT_FS_LOG=os.path.join(tmp, k + ".json"), PYTHONIOENCODING="utf-8", RT_CAD_DATE=DATE)
        for v in ("RT_CAD_ONLY", "RT_CD_LOG", "RT_CD_SET", "RT_CD_NO_START", "RT_CAD_OUT"):
            env.pop(v, None)
        lg = open(os.path.join(tmp, k + ".log"), "w", encoding="utf-8")
        procs.append((k, subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__)], cwd=HERE, env=env, stdout=lg, stderr=subprocess.STDOUT), lg))
    sets = []
    for k, p, lg in procs:
        rc = p.wait()
        lg.close()
        log = open(os.path.join(tmp, k + ".log"), encoding="utf-8").read()
        if rc != 0:
            raise SystemExit("%s 出错：\n%s" % (SETS[k][0], log[-4000:]))
        d = json.load(open(os.path.join(tmp, k + ".json"), encoding="utf-8"))
        sets.append(dict(kind=k, name=SETS[k][0], out=d["out"], recs=d["recs"]))
        say(log.strip().split("\n读原图")[0][-1500:])
    front = os.path.join(OUTDIR, "稔田厂区装修全套图目录说明_%s.dxf" % TAG)
    fr = front_dxf(sets, front)
    say("saved", front)
    json.dump(sets, open(os.path.join(tmp, "_sets_%s.json" % TAG), "w", encoding="utf-8"), ensure_ascii=False)   # 各张的图框、说明、统计（核对用，不进交付文件夹）
    if os.environ.get("RT_FS_NOPDF") == "1":
        return
    jobs = [(front, no, box) for no, _t, box in fr]
    for s in sets:
        jobs += [(s["out"], r["no"], r["box"]) for r in s["recs"]]
    render_all(jobs, os.path.join(OUTDIR, "稔田厂区装修全套图（补充）_%s.pdf" % TAG))


if __name__ == "__main__":
    if KIND:
        assert KIND in SETS, KIND
        child()
    else:
        main()
