# -*- coding: utf-8 -*-
"""稔田厂区 报建用墙体图：各层新建墙体图、拆除墙体图（DXF + PDF），和平面布置图（make_cad_dxf.py）同一套底图、坐标。

2026-12-03 晚 用户「你要自己更新图纸了」→ 不等装修公司改，按 12-03 报建差异确认的定版（模型）自己出报建要的三类图：
  平面布置图 = make_cad_dxf.py 那套；本脚本出另外两类：
  · 新建墙体图（RT_PW_KIND=new）：结构底图 + 本方案的墙、门、洞口；实测图上没有的墙段按墙体材料填图案（新建），
    门旁标门型和宽度，外墙新开的门 / 补墙（layout.ts XDOOR26 / XDOOR28 / SEAL26）一起画；产线、设备、货架、家具、划线、尺寸都不画。
  · 拆除墙体图（RT_PW_KIND=demo）：结构底图 + 要拆的原有墙（实测原始平面图上有、定版里没有的墙段，红色虚框 + 斜线）
    + 外墙新开门洞（叉线框）；原有墙在门洞处断开 = 开门洞。
  原有墙 = 实测原始平面图「01-原建筑墙、柱」图层的墙线（两线之间算墙）；外墙、柱子、楼梯 / 货梯 / 洗手间 / 电房等核心筒不参加比较。
图框、图签是我们自己的（甲方据装修公司 11-28 施工图和实测图修改），不用装修公司的图签。
出：布局规划/报建墙体图/稔田厂区<新建墙体图|拆除墙体图>_<日期>.dxf、同名 .pdf（A3，每层一页 + 目录）。
RT_PW_OUT 改输出目录（试跑）。
"""
import math
import os
import sys
from collections import defaultdict

import ezdxf
from ezdxf import bbox, xref
from ezdxf.enums import TextEntityAlignment as TA
from shapely.geometry import LineString, Polygon, box as sbox
from shapely.ops import unary_union
from shapely.affinity import translate

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_cad_dxf as M  # noqa: E402
M.DRAW_XDOORS = False   # 12-03 晚 外墙新开门由本脚本 wms_doors 画（门型 / 开洞标注不同），draw_floor 里那段不画
import floors_upper as FU  # noqa: E402
import door_codes as DC  # noqa: E402   12-15 门的编号、洞口宽×高（和门窗表同一份数据）

KIND = os.environ.get("RT_PW_KIND", "new")
assert KIND in ("new", "demo")
DATE = M.DATE
TAG = DATE.replace("-", "")
NAME = {"new": "新建墙体图", "demo": "拆除墙体图"}[KIND]
EN = {"new": "NEW WALLS PLAN", "demo": "DEMOLITION PLAN"}[KIND]
NOPFX = {"new": "RT-XJ-", "demo": "RT-CC-"}[KIND]
OUTDIR = os.environ.get("RT_PW_OUT") or os.path.join(ROOT, "模型", "_出图", "报建墙体图")
OUT = os.path.join(OUTDIR, "稔田厂区%s_%s.dxf" % (NAME, TAG))
STAGE = "报建底图（待设计盖章）"
WALL_LAYERS = M.PLAN_WALL_LAYERS   # 12-04 加垂直输送机井道防火隔墙；12-04 晚 挪到 make_cad_dxf（底图拆除区清理共用）
KEEP = {"new": set(WALL_LAYERS) | {"稔田-卫生间", M.SHOWER_FILL, M.SHOWER_MARK, "稔田-门", "稔田-快速门卷帘", "稔田-新开门洞", "稔田-房间名称", "稔田-说明", "稔田-图框", "稔田-图框细线"},
        "demo": {"稔田-说明", "稔田-图框", "稔田-图框细线", "稔田-新开门洞", "稔田-楼板开洞"}}[KIND]   # 12-04 拆除图带楼上楼板开洞
# 新建墙按材料填充：图层 → (图案, 比例, 颜色, 图例说明)
FILL = {
    "稔田-防火墙": ("SOLID", 1, 8, "防火墙（200 厚砌块，耐火 ≥ 3.00 h，砌到梁底 / 楼板底）"),
    "稔田-新建隔墙": ("ANSI31", 12, M.BRICK_COLOR, "新砌隔墙（轻质砖 / 砌块，厚度按图）"),
    "稔田-装配式隔墙": ("ANSI37", 10, 150, "装配式隔墙（岩棉夹芯板，可拆装）"),
    "稔田-洁净隔墙": ("SOLID", 1, M.PANEL_FILL, "洁净隔墙（岩棉芯彩钢板，封顶做法见对应楼层）"),
    "稔田-其它隔断": ("ANSI31", 8, 8, "其它隔断 / 隔板"),
    "稔田-井道隔墙": ("ANSI37", 16, M.SHAFT_COLOR, "垂直输送机井道防火隔墙（100 厚，耐火 ≥ 1.00 h；进出箱口防火卷帘）"),   # 12-04
    "稔田-玻璃隔断": (None, 0, M.GLASS_COLOR, "观察窗 / 防火窗 / 玻璃隔断（青绿实色，双斜杠，见窗号及尺寸）"),
}
# 自动比较抓不到的（原有墙上的门、窗把墙断成小段；核心筒墙上新开的门），按定版手工补；replace = 这一块里自动算出的碎段不再单独标
MANUAL_DEMO = M.MANUAL_DEMO   # 12-04 晚 挪到 make_cad_dxf（新建墙体图、平面布置图的底图也按它去掉整段拆的墙）
# 原有墙上的门窗洞跟定版对不上的：实测图把这些洞口也画在墙线图层里（洞口当成墙），自动比较看不出来，逐段比原有洞口和定版洞口。
# 26栋1F 办公室（南）北墙 = 实测图上的原有 120 墙（ly 3.98–4.10），原有窗 2 樘（CH 1900 / LD 880）、门 1 樘（910）；
# 定版门窗取 layout.ts WALL26「办公室（南）防火隔墙」的 doors / win，模型改了这里跟着变；win 第 5、6 位 = 窗台 / 窗顶（缺省 sill / head）。
# 12-03 22:5x 用户定「改用原洞口」：门在原窗洞里，窗 1 = 原门洞改窗，窗 2 = 原窗洞原样换防火窗。
# ex = (类型, 起, 止, 洞底, 洞顶)：原窗 LD 880 + CH 1900 → 0.88–2.78；原门洞顶按 2.1 估（待现场核）
# 12-17 南头还原成两间（品质办公室 / 注塑办公室），这道北墙上的门窗分在两个 WALL26 房间里：rooms 列出来一起比；注塑办公室东头新开 0.9 m 门 = 「新开门洞」。此前 room="办公室（南）防火隔墙"
EXIST_OPEN = {"26栋1F": [dict(rooms=("品质办公室防火隔墙", "注塑办公室防火隔墙"), wall=(3.98, 4.10), name="品质办公室 / 注塑办公室北墙", sill=1.0, head=2.2,
                              ex=[("窗", 9.48, 11.59, 0.88, 2.78), ("门", 12.12, 13.03, 0.0, 2.1), ("窗", 13.55, 15.63, 0.88, 2.78)])]}
FLOOR_NOTES = {
    "demo": {"26栋3F": ["车间（中）东南那段 L 形原有墙：本方案那里是开敞车间，按拆除画；装修公司 11-30 拆除图没标这段，拆前请现场核实是不是实墙。"],
             "28栋2F": ["东南角原有卫生间（含隔墙、门、洁具）整块拆除，地面凿砖（同装修公司 11-30 拆除图）。"],
             "28栋1F": ["西北楼梯首层外门是新开洞（实测图这里没有门洞），开洞前请结构、现场核实；这樘门是 28栋1F 第二个安全出口，开不了要在西南出货门洞分出疏散门。"]},
    "new": {"28栋1F": ["西北楼梯首层外门（新开 1.5 m）是 28栋1F 第二个安全出口；西南出货门洞整樘卷帘门，不计入疏散。"],
            "28栋2F": ["西南楼梯间补砌 200 隔墙到楼板底，1.5 m 乙级防火门往楼梯间开（封闭楼梯间）。"],
            "28栋3F": ["西南楼梯口补墙，1.5 m 乙级防火门往楼梯间开，取消原四扇推拉门（封闭楼梯间）。"],
            "26栋1F": ["西北卷帘门维持原洞口，门旁不补墙、不开新门。卷帘门不计入疏散，车间第二出口须由消防设计核定。",
                     "西南风淋按设备门净高2100控制，原洞不扩。西南外门门槛抬高150，须从槛顶复测净高，不足2100报设计处理。"]},
}
GLASS_FILL = "报建-观察窗底色"
PW_LAYERS = [(GLASS_FILL, M.GLASS_COLOR, "Continuous", 13),
             ("报建-新建墙填充", 5, "Continuous", 13), ("报建-拆除墙", 1, "DASHED", 35), ("报建-拆除填充", 1, "Continuous", 13),
             ("报建-开洞", 1, "Continuous", 35), ("报建-门标注", 7, "Continuous", 13), ("报建-图例", 7, "Continuous", 18), ("报建-窗", M.GLASS_COLOR, "Continuous", 30),
             ("报建-墙体尺寸", 94, "Continuous", 13)]


def say(*a):
    print(*a, flush=True)


to_local, ent_lines, col_polys, core_rects = M.to_local, M.ent_lines, M.col_polys, M.core_rects   # 12-04 晚 挪到 make_cad_dxf


def wms_doors(key):
    """1F 外墙新开门（XDOOR26 / XDOOR28）、补墙（SEAL26），换成局部坐标：26栋 ly = y + 30，28栋 ly = y − 30"""
    W = M._wms()
    dy = 30.0 if key == "26栋1F" else -30.0
    out = []
    for nm in (("XDOOR26",) if key == "26栋1F" else ("XDOOR28",) if key == "28栋1F" else ()):
        for d in W.get(nm) or []:
            x0, y0, x1, y1 = d["rect"]
            out.append(dict(kind="door", name=d["name"], wall=d["wall"], rect=[x0, y0 + dy, x1, y1 + dy]))
    if key == "26栋1F":
        s = W.get("SEAL26")
        for d in (s if isinstance(s, list) else [s] if s else []):
            x0, y0, x1, y1 = d["rect"]
            out.append(dict(kind="seal", name=d.get("name", "补墙"), wall=d.get("wall", "W"), rect=[x0, y0 + dy, x1, y1 + dy]))
    return out


def hatch_poly(sh, msp, poly, layer, pattern, scale, color):
    for g in getattr(poly, "geoms", [poly]):
        if g.is_empty or g.area < 0.004:
            continue
        h = msp.add_hatch(color=color, dxfattribs=dict(layer=layer))
        if pattern == "SOLID":
            h.set_solid_fill(color=color)
        else:
            h.set_pattern_fill(pattern, scale=scale, color=color)
        h.paths.add_polyline_path([sh.P(x, y) for x, y in list(g.exterior.coords)[:-1]], is_closed=True, flags=1)
        for ring in g.interiors:
            h.paths.add_polyline_path([sh.P(x, y) for x, y in list(ring.coords)[:-1]], is_closed=True, flags=0)


def outline(sh, poly, layer):
    for g in getattr(poly, "geoms", [poly]):
        if g.is_empty:
            continue
        sh.poly([sh.P(x, y) for x, y in list(g.exterior.coords)[:-1]], layer)


def door_label(d, notes):
    x0, y0, x1, y1 = d["seg"]
    w = math.hypot(x1 - x0, y1 - y0)
    typ = d.get("type") or "单开"
    if w < 0.3 or typ == "电梯门" or "敞开" in typ or "洞" in typ:
        return None
    mm = int(round(w * 1000 / 50.0) * 50)
    fire = any("防火" in n for n in notes) or "防火" in typ
    if "卷" in typ or "帘" in typ:
        s = "卷帘门 %d" % mm
    elif "快速" in typ:
        s = "快速门 %d" % mm
    elif "推拉" in typ:
        s = "推拉门 %d" % mm
    else:
        s = ("双开" if ("双" in typ or w >= 1.2) and not typ.startswith("单") else "单开") + ("防火门 " if fire else "门 ") + str(mm)
    return s


def door_notes(key, seg):
    fl = FU.FLOORS.get(key)
    if not fl:
        return []
    out = []
    for d in fl.get("door_list", []) + fl.get("doors_cad", []):
        s = d.get("seg")
        if s and all(abs(a - b) < 0.05 for a, b in zip(s, seg)):
            out += [d.get("note") or "", d.get("type") or "", d.get("id") or ""]
    return out


def _tag_lines(it, mid, u, n, base=0.0, shift=0.0, sfx=""):
    """门旁两行字各放哪：[(字, 字高, lx, ly, 旋转, 占的框)]，局部坐标（m）。"""
    rot = 90 if abs(u[1]) < abs(u[0]) else 0               # 图上 X = −ly：沿 lx 的墙在图上是竖的
    up = (0.0, 1.0) if rot == 90 else (1.0, 0.0)           # 字的「上」在局部坐标里的方向
    d1, d2, d3 = 0.37 + base, 0.71 + base, 1.03 + base     # 三行字中心离墙轴线（m）
    above = n[0] * up[0] + n[1] * up[1] > 0                # 字在墙的「上」侧：从上往下读 = 编号、尺寸、标高（编号在最外）；否则编号靠墙
    out = []
    # 12-16 用户「全部图纸这些门窗的标高都要标出来」：加第三行门顶标高（从本层楼地面 H 起算，同门窗表）
    for txt, h, d in ((it["code"] + sfx, 250, d3 if above else d1), (M.wh_s(it["w"], it["h"]), 200, d2), (M.door_elev(it["h"], it.get("sill")), 180, d1 if above else d3)):
        x, y = mid[0] + n[0] * d + u[0] * shift, mid[1] + n[1] * d + u[1] * shift
        hl, hh = M.text_w(txt, h) / 2000.0 + 0.04, h / 2000.0 + 0.04
        bx = sbox(x - hl, y - hh, x + hl, y + hh) if rot == 90 else sbox(x - hh, y - hl, x + hh, y + hl)
        out.append((txt, h, x, y, rot, bx))
    return out


def door_tag(sh, it, mid, u, n, base=0.0, sfx="", obst=None, alt=None):
    """门旁三行字：编号、洞口宽×高（mm）、门顶标高（12-16 加）。mid = 门中点，u = 沿墙方向，n = 写字那一侧的法线（局部坐标）。字沿墙写。
    base = 再往外让开多少（外墙新开门让开门扇弧线），sfx = 编号后面加的字。
    obst = dict(text=[已有字的框], solid=墙和柱, cores=[核心筒], inside=楼内范围)：给了就在门的两侧、沿墙错开共 6 个位置里挑不压字、不压墙的；
    alt = 写到另一侧（门扇那侧）时要让开的距离。"""
    cands = [(n, base, 0.0)]
    if obst is not None:
        Lt = max(M.text_w(it["code"] + sfx, 250), M.text_w(M.wh_s(it["w"], it["h"]), 200), M.text_w(M.door_elev(it["h"], it.get("sill")), 180)) / 1000.0
        s = it["w"] / 2000.0 + Lt / 2 + 0.12
        cands += [(n, base, s), (n, base, -s)]
        if alt is not None:
            m = (-n[0], -n[1])
            cands += [(m, alt, 0.0), (m, alt, s), (m, alt, -s)]
    best = None
    for i, (nn, bb, sft) in enumerate(cands):
        lines = _tag_lines(it, mid, u, nn, bb, sft, sfx)
        sc = 0.002 * i
        if obst is not None:
            for *_r, bx in lines:
                sc += sum(bx.intersection(t).area for t in obst["text"] if bx.intersects(t)) * 10
                sc += bx.intersection(obst["solid"]).area * 10
                if any(c.contains(bx.centroid) for c in obst["cores"]):
                    sc += 0.05
                if not obst["inside"].contains(bx):
                    sc += 1.0
        if best is None or sc < best[0] - 1e-9:
            best = (sc, lines, i)
    for txt, h, x, y, rot, bx in best[1]:
        cx, cy = sh.P(x, y)
        sh.text(txt, cx, cy, h, "报建-门标注", rot=rot)
        if obst is not None:
            obst["text"].append(bx)
    return best[0], best[2]


def text_boxes(sh, ents):
    """本方案写的字（稔田- / 报建- 图层，居中对齐）占的框，局部坐标。底图（实测图）的字不算。"""
    out = []
    for e in ents:
        if not e.is_alive or e.dxftype() != "TEXT":
            continue
        lay = e.dxf.layer
        if not (lay.startswith("稔田-") or lay.startswith("报建-")):
            continue
        p = e.dxf.align_point if e.dxf.hasattr("align_point") else e.dxf.insert
        lx, ly = to_local(sh, p[0], p[1])
        h = e.dxf.height
        hl, hh = M.text_w(e.dxf.text, h) / 2000.0, h / 2000.0
        vert = abs((e.dxf.rotation or 0) % 180 - 90) < 1      # 图上竖着写 = 沿局部 lx
        out.append(sbox(lx - hl, ly - hh, lx + hl, ly + hh) if vert else sbox(lx - hh, ly - hl, lx + hh, ly + hl))
    return out


def xdoor_item(key, d):
    q = d["rect"]
    return DC.find(key, [q[0], q[1], q[2], q[3]], tol=0.5)


def xdoor_h(key, d):
    it = xdoor_item(key, d)
    return "×高%d（洞顶%s）" % (it["h"], M.elev_s(it["h"] / 1000.0)) if it and it["h"] else ""


def xdoor_tag(sh, key, d, mid, u, n, L):
    """外墙新开门：编号（新开）、洞口宽×高，写在楼外、门扇弧线外面。门窗表里找不到这樘（不该发生）就照旧写门型和宽度。"""
    it = xdoor_item(key, d)
    if it and d["name"] == "原材料仓进料门":
        # 室外是开扇与柱网尺寸，三行门号及改窗定位写在室内。
        door_tag(sh, it, mid, u, (-1, 0), base=.1, sfx="（双扇外开）")
        sh.text("原窗南端改门，北余窗2280", *sh.P(mid[0]-1.5, mid[1]), 155, "报建-门标注")
    elif it:
        door_tag(sh, it, mid, u, n, base=L + 0.1, sfx="（新开）")
    else:
        cx, cy = sh.P(mid[0] + n[0] * (L + 0.5), mid[1] + n[1] * (L + 0.5))
        sh.text("%s %d（新开）" % ("平开外门" if "楼梯" in d["name"] else "平开疏散门", round(L * 1000)), cx, cy, 160, "报建-门标注",
                rot=90 if abs(u[1]) < abs(u[0]) else 0)


def windows(key, sh, ents, by_layer):
    """「稔田-玻璃隔断」上的每一段 = 墙上的窗 / 玻璃隔断：取轴线、墙厚，按位置定窗型。
    26栋1F 办公室北墙两樘 = 固定式乙级防火窗（layout.ts WALL26 win）；26栋3F 老化房西墙两段 = 防火观察窗（12-03 确认页按匠芯）；
    其余 ≤ 3.5 m 的叫观察窗，更长的是玻璃隔断。"""
    solid = unary_union([p for lay, v in by_layer.items() if lay != "稔田-玻璃隔断" for p in v] or [Polygon()])
    fire1f = []
    fire1f_a = []                                                      # 12-16 供料间西墙（防火墙）上的观察窗（甲级防火）
    if key == "26栋1F":
        for r in M._wms().get("WALL26") or []:
            for w in r.get("win") or []:
                fire1f.append(LineString([(w[0], w[1] + 30.0), (w[2], w[3] + 30.0)]))
        for w in (M._wms().get("FIRE26") or {}).get("win") or []:
            fire1f_a.append(LineString([(w[0], w[1] + 30.0), (w[2], w[3] + 30.0)]))
    out = []
    for e in ents:
        if e.dxf.layer != "稔田-玻璃隔断" or e.dxftype() != "LWPOLYLINE":
            continue
        pts = [to_local(sh, x, y) for x, y in e.get_points("xy")]
        if e.closed and len(pts) >= 3:
            mr = Polygon(pts).minimum_rotated_rectangle
            cs = list(mr.exterior.coords)[:4]
            e1, e2 = (cs[0], cs[1]), (cs[1], cs[2])
            if math.dist(*e1) < math.dist(*e2):
                e1, e2 = e2, e1
            th = max(0.06, math.dist(*e2))
            c = mr.centroid                                 # 轴线：长边方向、过外框中心
            ux, uy = (e1[1][0] - e1[0][0]) / math.dist(*e1), (e1[1][1] - e1[0][1]) / math.dist(*e1)
            L = math.dist(*e1)
            seg = ((c.x - ux * L / 2, c.y - uy * L / 2), (c.x + ux * L / 2, c.y + uy * L / 2))
        elif len(pts) >= 2:
            seg, L = (pts[0], pts[-1]), math.dist(pts[0], pts[-1])
            mx, my = (pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2
            ux, uy = (pts[-1][0] - pts[0][0]) / max(L, 1e-6), (pts[-1][1] - pts[0][1]) / max(L, 1e-6)
            probe = LineString([(mx + uy * 0.5, my - ux * 0.5), (mx - uy * 0.5, my + ux * 0.5)]).intersection(solid)
            th = probe.length if 0.05 < probe.length < 0.45 else 0.12
        else:
            continue
        if L < 0.3:
            continue
        ls = LineString(seg)
        mid = ls.interpolate(0.5, normalized=True)
        if any(LineString(o["seg"]).interpolate(0.5, normalized=True).distance(mid) < 0.05 and abs(o["L"] - L) < 0.05 for o in out):
            continue                                       # 平面布置图里同一段窗线有重复画的
        if key in FU.UPPER_CLEAN_ROOMS:
            pane = next(p for p in FU.FLOORS[key]["clean_windows"]
                        if LineString([p["seg"][:2], p["seg"][2:]]).distance(mid) < .002)
            th = pane["t"]
            kind = "固定防火观察窗 %d" % round(L*1000)
        elif any(f.distance(mid) < 0.3 for f in fire1f_a):
            kind = "甲级防火观察窗 %d（固定）" % round(L * 1000)   # 12-16 用户「是观察窗，不是普通窗户」。此前「甲级防火窗」
        elif any(f.distance(mid) < 0.3 for f in fire1f):
            kind = "乙级防火窗 %d（固定）" % round(L * 1000)
        elif key == "26栋3F" and abs(mid.x - 18.19) < 0.15 and mid.y < 11.2:
            kind = "防火观察窗 %d" % round(L * 1000)
        elif key == "28栋3F":                              # 12-16 办公区玻璃隔断（同 make_cad_dxf.upper_wins）
            kind = "玻璃隔断 %d" % round(L * 1000)
        elif L <= 3.5:
            kind = "观察窗 %d" % round(L * 1000)
        else:
            kind = "玻璃隔断 %.1f m" % L
        out.append(dict(seg=seg, L=L, th=th, kind=kind, poly=ls.buffer(th / 2 + 0.01, cap_style="flat")))
    return out


OPEN_KIND = {("窗", None): "封堵", ("门", None): "封堵", ("门", "窗"): "门洞改窗", ("窗", "窗"): "原窗洞改防火窗",
             (None, "窗"): "新开窗洞", (None, "门"): "新开门洞", ("窗", "门"): "窗洞改门洞"}
OPEN_NEW = {"封堵", "门洞改窗", "原窗洞改防火窗", "换防火窗"}      # 画在新建墙体图；其余画在拆除墙体图


def open_edits(key):
    """原有洞口 vs 定版洞口，逐段 → [(墙名, 类别, a, b, wall, info)]，info = 原有 / 定版的洞底、洞顶；相邻同类合并，< 0.1 m 的碎段不算。"""
    out = []
    for w in EXIST_OPEN.get(key, []):
        names = w.get("rooms") or (w["room"],)
        rs = [r for r in M._wms().get("WALL26") or [] if r.get("name") in names]
        if len(rs) != len(names):
            say("  ! %s 布局数据里没有「%s」，原有洞口不比了" % (key, "、".join(n for n in names if n not in [r.get("name") for r in rs])))
            continue
        y0, y1 = w["wall"]
        on = lambda s: abs(s[1] + 30.0 - (y0 + y1) / 2) < 0.2 and abs(s[3] + 30.0 - (y0 + y1) / 2) < 0.2
        fin = [("门", min(s[0], s[2]), max(s[0], s[2]), 0.0, 2.1) for r in rs for s in r.get("doors") or [] if on(s)] + \
              [("窗", min(s[0], s[2]), max(s[0], s[2]), s[4] if len(s) > 5 else w["sill"], s[5] if len(s) > 5 else w["head"])
               for r in rs for s in r.get("win") or [] if on(s)]
        at = lambda lst, x: next((o for o in lst if o[1] - 1e-6 <= x <= o[2] + 1e-6), None)
        xs = sorted({v for o in w["ex"] + fin for v in (o[1], o[2])})
        segs = []
        for a, b in zip(xs, xs[1:]):
            e, f = at(w["ex"], (a + b) / 2), at(fin, (a + b) / 2)
            kind = OPEN_KIND.get((e and e[0], f and f[0]))
            if not kind:
                continue
            if kind == "原窗洞改防火窗" and abs(e[3] - f[3]) < 0.02 and abs(e[4] - f[4]) < 0.02:
                kind = "换防火窗"                          # 洞口原样，只换窗
            info = dict(ex=e and e[3:], fin=f and f[3:])
            if segs and segs[-1][1] == kind and abs(segs[-1][3] - a) < 0.02 and segs[-1][5] == info:
                segs[-1][3] = b
            else:
                segs.append([w["name"], kind, a, b, w, info])
        out += [tuple(s) for s in segs if s[3] - s[2] >= 0.1]
    return out


def draw_open_edits(sh, msp, key, fd):
    """本张（新建 / 拆除）要画的原有洞口改动：封堵 = 新砌填充；新开 / 窗改门 = 拆除斜线；改窗只写字。另把整段写进本张说明。"""
    eds = [e for e in open_edits(key) if (e[1] in OPEN_NEW) == (KIND == "new")]
    for i, (nm, kind, a, b, w, info) in enumerate(eds):
        y0, y1 = w["wall"]
        pp = sbox(a, y0, b, y1)
        mm = round((b - a) * 1000 / 10.0) * 10
        if kind == "封堵":
            hatch_poly(sh, msp, pp, "报建-新建墙填充", "ANSI31", 6, 5)
            outline(sh, pp, "稔田-新建隔墙")
        elif KIND == "demo":
            outline(sh, pp, "报建-拆除墙")
            hatch_poly(sh, msp, pp, "报建-拆除填充", "ANSI31", 6, 1)
        lab = {"封堵": "封堵 %d", "门洞改窗": "门洞改窗 %d", "原窗洞改防火窗": "改窗 %d", "换防火窗": "原洞换防火窗 %d",
               "新开窗洞": "开窗洞 %d", "新开门洞": "开门洞 %d", "窗洞改门洞": "窗改门 %d"}[kind] % mm
        off = 1.05 + 0.4 * (i % 2)                     # 写在车间一侧（ly 大的一侧），让开窗型字（0.55）、原图门扇和窗台高字，相邻两段错开
        if kind == "换防火窗":
            continue  # 原洞尺寸按实列入窗标，不和窗台、窗顶重叠
        cx, cy = sh.P((a + b) / 2, y1 + off)
        sh.text(lab, cx, cy, 120, "报建-门标注" if KIND == "new" else "报建-拆除墙", rot=90)
    if not eds:
        return
    by = defaultdict(list)
    for nm, kind, a, b, w, info in eds:
        mm = round((b - a) * 1000 / 10.0) * 10
        fs, fh = [round(v * 1000) for v in info["fin"]] if info["fin"] else (0, 0)
        if kind == "门洞改窗":                             # 每樘窗台 / 窗顶不同，单独写
            by[(nm, "原门洞 %d 改固定式乙级防火窗（补砌窗下墙到 %d%s）"
                % (mm, fs, "" if abs(info["ex"][1] * 1000 - fh) < 20 else "、窗顶 %d" % fh))].append(mm)
        elif kind == "换防火窗":
            by[(nm, "原窗洞 %d 原样换固定式乙级防火窗（窗台 %d、窗顶 %d，洞口不改）" % (mm, fs, fh))].append(mm)
        elif kind == "原窗洞改防火窗":
            by[(nm, "原窗洞 %d 改防火窗（窗台 %d、窗顶 %d，上下补砌）" % (mm, fs, fh))].append(mm)
        else:
            by[(nm, kind)].append(mm)
    nm = eds[0][0]
    w = eds[0][4]
    if KIND == "new":
        parts = []
        for (n_, kind), v in by.items():
            v = "、".join(str(x) for x in v)
            parts.append(("封堵原洞口 %s" % v) if kind == "封堵" else kind)
        fd.setdefault("pw_notes", []).append(
            "%s是原有 120 墙（实测图上原窗 %d 樘、门 %d 樘），按定版门窗：%s。原门洞顶约 2100 为估计，现场核；原墙能否作 2.50 h 防火隔墙、是否砌到楼板底，由设计单位现场核定，不够就拆除重砌。"
            % (nm, sum(1 for t, *_ in w["ex"] if t == "窗"), sum(1 for t, *_ in w["ex"] if t == "门"), "；".join(parts)))
    else:
        parts = []
        for (n_, kind), v in by.items():
            v = "、".join(str(x) for x in v)
            parts.append({"新开窗洞": "新开窗洞 %s（装固定式乙级防火窗）", "新开门洞": "新开门洞 %s",
                          "窗洞改门洞": "原窗洞改门洞 %s（拆窗下墙，装乙级防火门）"}[kind] % v)
        fd.setdefault("pw_notes", []).append("%s（原有 120 墙）：%s。" % (nm, "；".join(parts)))


def glass_symbol(msp, corners):
    """图例、窗身和窗立面共用实色及反光斜杠。关闭底色图层还原窗线。"""
    a, b, _, d = corners
    span, depth = math.dist(a, b), math.dist(a, d)
    if min(span, depth) <= 0:
        raise ValueError("窗符号必须有长度和宽度")

    def patch(pts, highlight=False):
        entity = msp.add_hatch(color=M.GLASS_COLOR, dxfattribs=dict(layer=GLASS_FILL))
        entity.set_solid_fill(color=M.GLASS_COLOR)
        if highlight:
            entity.rgb = (248, 254, 255)
        entity.paths.add_polyline_path(pts, is_closed=True)

    def at(u, v):
        return tuple(a[i] + (b[i]-a[i])*u + (d[i]-a[i])*v for i in range(2))

    patch(corners)
    # 实际墙宽在 A3 上只有约 0.75 mm，两道反光标记按纸上最小宽度控制。
    dx = min(.13, .22*depth/span)
    r = min(.032, max(.008, .06*depth/span))
    for x in (.5-dx-r*2, .5+dx+r*2):
        patch([at(x-dx-r,.87), at(x-dx+r,.87), at(x+dx+r,.13), at(x+dx-r,.13)], True)


def draw_window(sh, w, key=None):
    (x0, y0), (x1, y1) = w["seg"]
    if abs(x1 - x0) < abs(y1 - y0) and y1 < y0:            # 12-16 竖向窗段统一从南往北，标注都落在同一侧（28栋3F 留样室那段线是反着画的，标注跑到走廊那边、四行倒排）
        (x0, y0), (x1, y1) = (x1, y1), (x0, y0)
    L, th = w["L"], w["th"]
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = -uy, ux
    h = th / 2
    corners = [(x0 + nx * h, y0 + ny * h), (x1 + nx * h, y1 + ny * h), (x1 - nx * h, y1 - ny * h), (x0 - nx * h, y0 - ny * h)]
    frame = [sh.P(*p) for p in corners]
    sh.poly(frame, "报建-窗")
    for o in (-h / 3, h / 3):
        sh.poly([sh.P(x0 + nx * o, y0 + ny * o), sh.P(x1 + nx * o, y1 + ny * o)], "报建-窗", closed=False)
    glass_symbol(sh.msp, frame)
    rot = 90 if abs(uy) < abs(ux) else 0
    it = DC.find_win(key, [x0, y0, x1, y1], tol=0.4) if key else None
    if key in FU.UPPER_CLEAN_ROOMS:
        # 统一规格只标一次，短索引避开墙体连续尺寸线和读图区。
        pane = next(p for p in FU.FLOORS[key]["clean_windows"] if it and p["seg"] == it["seg"])
        side = -1 if pane["where"] == "电梯厅侧" else 1
        # 包装车间角窗让开电梯厅长尺寸线，只移索引，不动洞口。
        shift = -.49 if key == "28栋2F" and pane["ref"] == "J09" else 0
        cx, cy = sh.P((x0+x1)/2+nx*.37*side, (y0+y1)/2+ny*.37*side+shift)
        sh.text(pane["ref"], cx, cy, 200, "报建-门标注", rot=rot)
        return
    if it:                                                 # 12-16 编号、宽×高同门窗表，第二行窗台 / 窗顶标高
        wh = M.wh_s(it["w"], it["h"] or M.ELEV_TBD)
        l1 = "%s %s %s" % (it["code"], it["kind"], wh)
        lines = [(l1, 180, 0.55), (it["elev"], 160, 0.9)]
        # 12-16 28栋3F 走廊西墙几樘窗挨得近（间距约 1 m），两行标注比窗长、和隔壁窗的标注叠在一起 → 标注比窗长出 0.6 m 以上就拆成四行
        tw = lambda t_, h_: sum(1.12 * h_ if ord(c) > 127 else 0.6 * h_ for c in t_) / 1000.0     # 同 PDF 渲染的字宽（汉字 1.12h、数字字母 0.6h）
        if max(tw(l1, 180), tw(it["elev"], 160)) > L + 0.6:
            e1, _, e2 = it["elev"].partition(" ")
            lines = [("%s %s" % (it["code"], it["kind"]), 180, 0.55), (wh, 160, 0.86), (e1, 150, 1.14), (e2, 150, 1.41)]
        for txt, hh, dd in lines:
            if not txt:
                continue
            cx, cy = sh.P((x0 + x1) / 2 + nx * dd, (y0 + y1) / 2 + ny * dd)
            sh.text(txt, cx, cy, hh, "报建-门标注", rot=rot)
        return
    cx, cy = sh.P((x0 + x1) / 2 + nx * 0.55, (y0 + y1) / 2 + ny * 0.55)
    sh.text(w["kind"], cx, cy, 140, "报建-门标注", rot=rot)


def wc_opening_tags(sh, items, key):
    """三间共用前室的门标注排在厅内。相同规格共用两支引线，前室外口单列。"""
    if key not in ("28栋2F", "28栋3F", "26栋3F"):
        return set()
    targets = {it["room"]: it for it in items if it["room"] in ("男卫门", "女卫门", "工具间")}
    hall = next((it for it in items if it["room"] in ("卫生间入口", "电梯厅")
                 and it["kind"] == "门洞" and it["code"] == "DK1221"), None)
    if hall is None or not {"男卫门", "女卫门"}.issubset(targets):
        return set()
    male, female = targets["男卫门"], targets["女卫门"]
    same = all(male.get(k) == female.get(k) for k in ("kind", "code", "w", "h", "sill", "fire"))
    layer = "报建-门标注"

    def leader(*points):
        sh.poly([sh.P(*pt) for pt in points], layer, closed=False)

    def tag(it, title, x, y, note=""):
        for txt, dx, h in ((it["code"] + " " + title, .30, 169),
                           (M.wh_s(it["w"], it["h"]) + note, 0, 157),
                           (M.door_elev(it["h"], it.get("sill")), -.27, 140)):
            sh.text(txt, *sh.P(x+dx, y), h, layer)

    cx, cy = hall["mid"]
    # 台前尺寸取台盆正中横断面，引线从上下侧绕开。
    x, y = male["mid"]
    a, b = female["mid"]
    t = x-.18
    # 分两路引出，引线与台前 950 / 1080 净距和外侧前室洞口均错开。
    lead_y = cy-.24
    lead_x = cx+.32
    leader((t, y), (t, cy+.35), (lead_x, cy+.35), (lead_x, lead_y))
    leader((t-.05, y-.12), (t, y), (t+.05, y-.12))
    leader((a+.12, b-.05), (a, b), (a+.12, b+.05))
    if same:
        leader((a, b), (a+.33, b), (a+.33, lead_y), (lead_x, lead_y))
        leader((a+.33, lead_y), (a+.33, cy-.42))
        tag(male, "男女卫各一处", a+.33, cy-1.54, "  无门扇" if male["kind"] == "门洞" else "")
    else:
        leader((lead_x, lead_y), (lead_x, cy-.45))
        leader((a, b), (a+.19, b), (a+.19, cy-.45))
        tag(male, "男卫", lead_x, cy-1.54)
        tag(female, "女卫", a+.19, cy-1.54)
    tx = cx+(.96 if same else 1.40)
    leader((cx+.50, cy), (cx+.50, cy-.11), (tx, cy-.32), (tx, cy-.40))
    tag(hall, "电梯厅", tx, cy-1.645)
    tool = targets.get("工具间")
    if tool:
        px, py = tool["mid"]
        leader((px+.04, py+.23), (px+1.02, py+.23))
        tag(tool, "工具间", px+1.62, py+.37)
    return {tuple(it["seg"]) for it in (male, female, hall, tool) if it}


def process_floor(doc, msp, key, picked, base):
    n0 = len(msp)
    sh, fd = M.draw_floor(doc, msp, key, picked)
    ents = list(msp)[n0:]
    # 本方案的墙（画出来的墙轮廓 + 1F 防火墙 / 洁净隔墙 / 玻璃的折线）
    by_layer, final = M.plan_walls(sh, ents)
    # 原有墙（实测图墙线两边各 0.13 m，两线之间就连成墙带）、外墙带、柱子、核心筒、要拆的墙：和底图清理共用 M.demo_geom
    G = M.demo_geom(sh, key, fd, picked, final)
    existing = G["existing"]
    s = fd["shell"]
    Wd, Dp = s["W"], s["D"]
    xdoors = wms_doors(key)
    wins = windows(key, sh, ents, by_layer) if KIND == "new" else []
    # 删掉这张不要的东西（产线、设备、货架、家具、划线、尺寸、AMR 路线、行车、管廊…）
    drop = [e for e in ents if e.dxf.layer.startswith("稔田-") and e.dxf.layer not in KEEP]
    if key == "26栋1F" and KIND == "new":
        # 门号旁已有三行尺寸，防火门联动说明见门窗表。
        drop.extend(e for e in ents if e.dxftype() == "TEXT" and e.dxf.layer == "稔田-防火墙"
                    and "甲级防火门" in e.dxf.text and e not in drop)
    for e in drop:
        msp.delete_entity(e)
    if KIND == "new" and key in ("28栋2F", "28栋3F", "26栋3F"):
        # 墙体尺寸图只写房名，保留隔间门、工具间门和洁具图形。数量及隔板高度见平面图。
        for e in ents:
            if e.is_alive and e.dxf.layer == "稔田-卫生间" and e.dxftype() == "TEXT":
                msp.delete_entity(e)
    stat = {}
    # 12-15 连廊门洞：draw_floor 写的「连廊门洞 4250」只有宽度，换成两行（编号 + 洞口宽×高），写在楼外
    for it in DC.floor_items(key):
        if not it["link"]:
            continue
        rem = ""
        for e in ents:
            if e.is_alive and e.dxftype() == "TEXT" and e.dxf.layer == "稔田-新开门洞" and e.dxf.text.startswith("连廊门洞"):
                rem = e.dxf.text.split(str(it["w"]), 1)[-1].strip()
                msp.delete_entity(e)
        x0, y0, x1, y1 = it["seg"]
        north = y0 > Dp / 2
        door_tag(sh, it, ((x0 + x1) / 2, y0), (1.0, 0.0), (0.0, 1.0 if north else -1.0), base=0.35, sfx=" 连廊门洞" + rem)
    if KIND == "new":
        # 12-04 晚 底图（实测图照搬）里要拆的原有墙、门窗、整块拆的卫生间去掉：这张画的是改完以后（用户「这个区域里面的东西不是都要拆除吗」）
        oz = [sbox(a, w["wall"][0], b, w["wall"][1]).buffer(0.3) for _, k_, a, b, w, _i in open_edits(key)]
        stat["底图去掉"] = M.strip_demolished(sh, key, fd, base, final, skip=unary_union(oz) if oz else None)
        newp = final.difference(existing.buffer(0.02))
        if wins:                                           # 窗不填墙的图案，画三线窗符号、旁注窗型和宽度
            newp = newp.difference(unary_union([w["poly"] for w in wins]))
            for w in wins:
                draw_window(sh, w, key)
            stat["窗"] = len(wins)
        if key == "26栋3F":
            # 实测底图把茶水间旧洞矩形画在墙层，布尔差集会误认为原本已封实。
            # 与前室间继续按实墙处理，仍然向电梯厅敞开。
            infill = sbox(17.88, 46.53, 18.08, 47.41).intersection(final)
            newp = newp.union(infill)
            sh.text("原洞封实 880", *sh.P(18.39, 46.97), 147, "报建-门标注")
        draw_open_edits(sh, msp, key, fd)
        stat["原有洞口改动"] = len([e for e in open_edits(key) if e[1] in OPEN_NEW])
        for lay, polys in by_layer.items():
            if lay == "稔田-原墙洁净覆板":
                continue
            pat, scl, col, _ = FILL.get(lay, ("ANSI31", 12, 5, ""))
            if not pat:
                continue
            part = unary_union(polys).intersection(newp)
            part = unary_union([g for g in getattr(part, "geoms", [part]) if not g.is_empty and g.area >= 0.01] or [Polygon()])
            hatch_poly(sh, msp, part, "报建-新建墙填充", pat, scl, col)
            stat[lay] = round(part.area, 1)
        # 门的编号、洞口宽×高（12-15 施工协调会「将所有门的位置与参数在图纸上明确标出」）：编号同门窗表（door_codes.py）。
        # 此前只写门型和宽度、字高 150（A3 上不到 1 mm），洞口（无门扇）和 1F 楼梯间的门没标。两行字写在门扇的另一边，不压门扇弧线。
        items = DC.floor_items(key)
        paired = M.aging_pair_tag(sh, fd["rooms"], items, "报建-门标注")
        corners = M.corner_door_tags(sh, fd["rooms"], items, "报建-门标注")
        nl = int(bool(paired)) + len(corners)
        paired.update(corners)
        wc_pair = wc_opening_tags(sh, items, key)
        nl += max(0, len(wc_pair)-1)
        paired.update(wc_pair)
        paired.update(sh.shower_tags)
        obst = dict(text=text_boxes(sh, list(msp)[n0:]), cores=[sbox(*q) for q in M.core_rects(key, fd)], inside=sbox(0.15, 0.15, Wd - 0.15, Dp - 0.15),
                    solid=unary_union([final, existing.difference(G["demo"].buffer(0.1)), G["cols"]]))
        moved = 0
        for it in items:
            if it["ext"]:
                continue                                   # 外墙新开门、连廊门洞单独标
            if tuple(it["seg"]) in paired:
                continue
            x0, y0, x1, y1 = it["seg"]
            w = math.hypot(x1 - x0, y1 - y0)
            ux, uy = (x1 - x0) / w, (y1 - y0) / w
            nx, ny = -uy, ux
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if key in FU.UPPER_CLEAN_ROOMS and it["room"]=="老化房" and it["w"]==1500:
                # 门旁位置短，用引线将三行文字移出墙段尺寸界线。
                px = x1+1.31
                side = -1 if it["out"] else 1
                sh.poly([sh.P(mx, my), sh.P(mx, my+side*.16), sh.P(px, my+side*.16),
                         sh.P(px, my+side*.39)], "报建-门标注", closed=False)
                title = it["code"] + ("  向包装车间开" if it["out"] else "")
                for offset, label in [(.34, title), (0, M.wh_s(it["w"],it["h"])),
                                      (-.33, M.door_elev(it["h"]))]:
                    sh.text(label, *sh.P(px, my+side*.91+offset), 153, "报建-门标注", rot=90)
                nl += 1
                continue
            if it.get("away"):                             # 楼梯间的门：字写在楼梯间外面
                ax, ay = it["away"]
                if (ax - mx) * nx + (ay - my) * ny > 0:
                    nx, ny = -nx, -ny
            else:                                          # draw_door：门扇往房间里开（房间找不到的往左手法线开）→ 字写另一边
                r = next((r for r in fd["rooms"] if r["name"] == it["room"]), None)
                swing = 1
                if r:
                    c = unary_union([sbox(*q) for q in r["rects"]]).centroid
                    if (c.x - mx) * nx + (c.y - my) * ny < 0:
                        swing = -1
                if it.get("out"):
                    swing = -swing
                nx, ny = -nx * swing, -ny * swing
            leaf = 0.0 if it["kind"] == "门洞" else w if it["kind"] == "单扇平开门" else w / 2 if it["kind"] == "双扇平开门" else 0.0
            sc, ci = door_tag(sh, it, (mx, my), (ux, uy), (nx, ny), obst=obst, alt=leaf + 0.05)
            nl += 1
            moved += ci > 0
            if sc > 0.05:
                say("    ! %s %s（%s）门标注还压着别的字 / 墙：%.2f" % (key, it["code"], it["room"], sc))
        stat["门标注"] = nl
        stat["门标注挪位"] = moved
        # 外墙新开门、补墙
        for d in xdoors:
            q = d["rect"]
            if d["kind"] == "seal":
                pp = sbox(min(q[0], 0.0), q[1], max(q[2], 0.2), q[3]) if d["wall"] == "W" else sbox(*q)
                hatch_poly(sh, msp, pp, "报建-新建墙填充", "ANSI31", 12, 5)
                outline(sh, pp, "稔田-新建隔墙")
                cx, cy = sh.P(1.2, (q[1] + q[3]) / 2)
                sh.text("补墙 %d" % round((q[3] - q[1]) * 1000), cx, cy, 160, "报建-门标注", rot=0)
            elif d["wall"] in ("N", "S"):                  # 12-03 晚 南 / 北外墙上的新开门（注塑车间办公室北外墙那樘）：门沿 lx，门轴在外皮西端，往外开。此前按东墙画成 40 mm 的门
                x0, x1 = q[0], q[2]
                L = x1 - x0
                north = d["wall"] == "N"
                at = Dp if north else 0.0
                inner = Dp - 0.2 if north else 0.2
                for xx in (x0, x1):                        # 门洞两边墙头
                    sh.poly([sh.P(xx, at), sh.P(xx, inner)], "稔田-门", closed=False)
                sh.poly([sh.P(x0, at), sh.P(x0, at + L if north else at - L)], "稔田-门", closed=False)
                a_u, a_n = 90.0, (180.0 if north else 0.0)   # 图上角度 = 局部角度 + 90°：沿墙 (1,0) → 90°，朝外 (0,±1) → 180° / 0°
                s_, e_ = (a_u, a_n) if (a_n - a_u) % 360 < 180 else (a_n, a_u)
                sh.msp.add_arc(sh.P(x0, at), L * 1000, s_, e_, dxfattribs=dict(layer="稔田-门"))
                xdoor_tag(sh, key, d, ((x0 + x1) / 2, at), (1.0, 0.0), (0.0, 1.0 if north else -1.0), L)   # 标注写在楼外，不压房间名
            else:                                          # 外墙新开平开门：门轴在外墙外皮，单扇往外开（疏散方向）
                y0, y1 = q[1], q[3]
                L = y1 - y0
                west = d["wall"] == "W"
                at = 0.0 if west else Wd
                inner = 0.2 if west else Wd - 0.2
                for yy in (y0, y1):                        # 门洞两边墙头
                    sh.poly([sh.P(at, yy), sh.P(inner, yy)], "稔田-门", closed=False)
                # 12-15 ≥ 1.5 m 的画双扇（同平面布置图和门窗表；此前这张一律画一扇）：门轴在两边门垛，各开半宽
                for yy, a_u, rr in ([(y0, 180.0, L)] if L < 1.5 else [(y0, 180.0, L / 2), (y1, 0.0, L / 2)]):
                    tip = (at - rr, yy) if west else (at + rr, yy)
                    sh.poly([sh.P(at, yy), sh.P(*tip)], "稔田-门", closed=False)
                    a_n = 270.0 if west else 90.0          # 图上角度 = 局部角度 + 90°：沿墙 (0,±1) → 180° / 0°，朝外 (∓1,0) → 270° / 90°
                    s_, e_ = (a_u, a_n) if (a_n - a_u) % 360 < 180 else (a_n, a_u)
                    sh.msp.add_arc(sh.P(at, yy), rr * 1000, s_, e_, dxfattribs=dict(layer="稔田-门"))
                xdoor_tag(sh, key, d, (at, (y0 + y1) / 2), (0.0, 1.0), (-1.0 if west else 1.0, 0.0), L if L < 1.5 else L / 2)   # 12-15 写到楼外、门扇弧线外面（此前写在楼里 1.6 m 处）
    else:
        # 要拆的原有墙
        # 墙带往里收 0.09 m（两条墙线之间的实体留下，单线和墙面外的余量去掉），再减去定版的墙（放宽 0.15 m），剩下够墙厚的才算拆
        demo = G["demo"]
        dsegs = [(LineString([(d["seg"][0], d["seg"][1]), (d["seg"][2], d["seg"][3])]), math.hypot(d["seg"][2] - d["seg"][0], d["seg"][3] - d["seg"][1]),
                  (DC.find(key, d["seg"]) or {}).get("h"))
                 for d in fd["doors"]]
        manual = MANUAL_DEMO.get(key, [])
        mzone = unary_union([sbox(*m["rect"]).buffer(0.3) for m in manual if m.get("replace")] +
                            [sbox(a, w["wall"][0], b, w["wall"][1]).buffer(0.3) for _, k_, a, b, w, _i in open_edits(key) if k_ not in OPEN_NEW]
                            or [Polygon()])
        draw_open_edits(sh, msp, key, fd)
        stat["原有洞口改动"] = len([e for e in open_edits(key) if e[1] not in OPEN_NEW])
        for m in manual:
            pp = sbox(*m["rect"])
            outline(sh, pp, "报建-拆除墙")
            hatch_poly(sh, msp, pp, "报建-拆除填充", "ANSI31", 8, 1)
            c = pp.centroid
            cx, cy = sh.P(c.x, c.y)
            if "at" in m:
                sh.text(m["label"], *sh.P(*m["at"]), 145, "报建-拆除墙")
            else:
                sh.text(m["label"], cx, cy + 300, 150, "报建-拆除墙")
        if key == "26栋1F":
            sh.text("先核结构及消防", *sh.P(3.06, 1.18), 130, "报建-拆除墙")
            sh.text("梯段平台保留", *sh.P(2.76, 1.18), 130, "报建-拆除墙")
        # 12-16 用户「你这图纸还有bug呢」：实测图把一些原有门画在连续墙线上（如 26栋2F 车间门 2.0 m、车缝车间门 1.8 m），
        # 和定版墙一比，门那一段被当成「开门洞」。门的位置在实测图门窗图层上已经有门扇 / 门块的，是原有门，不算拆。
        base_door = []
        for e in picked:
            if e.dxf.layer not in M.STRIP_DOOR_LAYERS or e.dxftype() not in ("ARC", "INSERT", "LINE", "LWPOLYLINE"):
                continue
            try:
                ext = bbox.extents([e], fast=True)
            except Exception:
                continue
            if not ext.has_data:
                continue
            (ax, ay), (bx, by) = to_local(sh, ext.extmin.x, ext.extmin.y), to_local(sh, ext.extmax.x, ext.extmax.y)
            base_door.append(sbox(min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)))
        n_exist = 0
        keep = []
        for g in getattr(demo, "geoms", [demo]):
            L = M.demo_piece_ok(g)
            if L is None or mzone.contains(g):
                continue
            dw, dh = next(((w, h) for ls, w, h in dsegs if ls.buffer(0.3).intersects(g) and L <= w + 0.6), (None, None))
            if dw and any(b.intersects(g.buffer(0.15)) and b.intersection(g.buffer(0.3)).area > 0.02 for b in base_door):
                n_exist += 1
                continue                                   # 原有门，不是开洞
            keep.append((g, L, dw, dh))
        stat["原有门（不算开洞）"] = n_exist
        for g, L, dw, dh in keep:
            outline(sh, g, "报建-拆除墙")
            hatch_poly(sh, msp, g, "报建-拆除填充", "ANSI31", 8, 1)
            c = g.representative_point()
            cx, cy = sh.P(c.x, c.y)
            sh.text(("开门洞 宽%d%s" % (round(dw * 1000 / 50.0) * 50, "×高%d（洞顶%s）" % (dh, M.elev_s(dh / 1000.0)) if dh else "")) if dw else ("拆墙 %.1f m" % L),
                    cx, cy + 260, 150, "报建-拆除墙")   # 12-15 带洞口高；12-16 带洞顶标高
        stat["拆墙段"] = sum(1 for k_ in keep if not k_[2])
        stat["拆墙长度"] = round(sum(L for _, L, dw, _h in keep if not dw), 1)
        stat["原有墙开门洞"] = sum(1 for k_ in keep if k_[2])
        # 外墙新开门洞（布局数据里的新开外门；连廊门洞已由 draw_floor 画在「稔田-新开门洞」）
        for d in xdoors:
            if d["kind"] != "door":
                continue
            q = d["rect"]
            ns = d["wall"] in ("N", "S")                   # 12-03 晚 南 / 北外墙上的门洞沿 lx（此前一律按东 / 西墙画）
            if ns:
                at = Dp - 0.2 if d["wall"] == "N" else 0.0
                pp = [q[0], at, q[2], at + 0.2]
            else:
                at = 0.0 if d["wall"] == "W" else Wd - 0.2
                pp = [at, q[1], at + 0.2, q[3]]
            sh.poly(sh.rect_pts(pp), "报建-开洞")
            sh.poly([sh.P(pp[0], pp[1]), sh.P(pp[2], pp[3])], "报建-开洞", closed=False)
            sh.poly([sh.P(pp[0], pp[3]), sh.P(pp[2], pp[1])], "报建-开洞", closed=False)
            if ns:
                cx, cy = sh.P((q[0] + q[2]) / 2, Dp + 1.3 if d["wall"] == "N" else -1.3)
                sh.text("外墙开门洞 宽%d%s" % (round((q[2] - q[0]) * 1000), xdoor_h(key, d)), cx, cy, 160, "报建-开洞")
            else:
                cx, cy = sh.P(1.4 if d["wall"] == "W" else Wd - 1.4, (q[1] + q[3]) / 2)
                sh.text("外墙开门洞 宽%d%s" % (round((q[3] - q[1]) * 1000), xdoor_h(key, d)), cx, cy, 160, "报建-开洞")
                if d["name"] == "原材料仓进料门":
                    sh.text("原窗南端改门，北余窗2280，结构待核", cx, cy-360, 145, "报建-开洞")
        stat["外墙开洞"] = sum(1 for d in xdoors if d["kind"] == "door") + len(fd.get("newdoors", []))
        stat["楼板开洞"] = len(fd.get("slabholes", []))   # 12-04 垂直输送机井道（make_cad_dxf._vlift_shaft 画）
    if KIND == "new":
        if key in FU.UPPER_CLEAN_ROOMS:
            for h, at, a, b, t, kind in FU.cad_walls(FU.FLOORS[key]):
                if kind == "原墙洁净覆板":
                    sh.text("原墙200保留", *sh.P(at-.40, (a+b)/2), 180, "报建-门标注")
                    sh.text("洁净侧覆彩钢板", *sh.P(at-.72, (a+b)/2), 165, "报建-门标注")
                    continue
                if kind != "洁净隔墙" or b-a < 1.3:
                    continue
                mx, my = ((a+b)/2, at) if h else (at, (a+b)/2)
                dx, dy = (0, .43 if at > 10 else -.43) if h else (.43, 0)
                if not h and 17.8 < at < 18.3 and a < 1:
                    my = 2.73
                if not h and 17.8 < at < 18.3 and 11 < a < 12:
                    my += .65
                if not h and 17.8 < at < 18.3 and a > 38:
                    my -= 1.07
                if not h and at > 17 and 4 < a < 4.5:
                    continue  # 紧靠老化房门，沿用同轴 JQ120 注记。
                if h and at < 7 and a > 5:
                    # 右手短墙在门高标注旁，文字朝车间，避免压门标值。
                    dy = .42
                if not h and 6 < at < 7:
                    dx, my = -.88, a+.60
                if not h and 13 < at < 14:
                    dx = -.34
                if not h and 9 < at < 10:
                    dx, my = .34, b-.34
                sh.text("JQ%d" % round(t*1000), *sh.P(mx+dx, my+dy), 185, "报建-门标注", rot=90 if h else 0)
        stat["墙体尺寸"] = wall_dims(sh, msp, key, fd, ents, final.difference(existing.buffer(0.02)), final, col_polys(sh, ents), text_boxes(sh, list(msp)[n0:]), wins)
        if key in M.toilets():
            stat["墙间与过道净距"] = M.wc_dimensions.draw(
                sh, key, fd, M.toilets()[key], M.toilet_segments(key), wall_plan=True)
    stat["房间名让开门窗标注"] = _nudge_names(msp, n0)
    say("  %s %s：%s" % (key, NAME, stat))
    return sh, fd


def wall_dims(sh, msp, key, fd, ents, newp, final, cols, tboxes, wins=()):
    """12-16 用户「你这些新建墙体图也不专业.....墙是多长也不知道....」：每道新建墙标三类尺寸（mm，RT_WDIM，图层 报建-墙体尺寸）——
    ① 沿墙一串连续尺寸：各段墙长、中间门洞宽（墙中心线上量，两头量到墙外皮 / 和原有墙、柱的交接处）；
    ② 一道墙有两段以上时，外侧再标一道总长；
    ③ 墙端一道定位尺寸：墙中心线到最近的柱边（墙两头 3 m 以内的柱子）或外墙内面。
    墙中心线直接从新建墙图形（方案墙减原有墙）找：两条相距 4–40 cm、互相对着的平行边，中线就是墙中心线（防火墙、洁净隔墙、玻璃隔断都算）；
    相距 15 cm 以内的平行中心线并成同一道墙（防火墙、上面的观察窗玻璃、洁净隔墙上下两截中心线差几厘米），窗的两头也进连续尺寸（墙—窗—墙—门—墙）。
    洗手间 / 楼梯 / 电梯这些核心筒里的隔板不标。尺寸放在墙两侧压字、压墙、压别的尺寸少的地方（离墙 0.45 m，挤就挪到 1.25 / 1.95 m）。"""
    s_ = fd["shell"]
    Wd, Dp, ts = s_["W"], s_["D"], s_.get("t", 0.2)
    bay = next((r["rects"] for r in fd["rooms"] if key == "28栋1F" and r["name"] == "电池仓"), [])
    battery = bay[0] if len(bay) == 2 else None
    cores = unary_union([sbox(*q).buffer(-0.03) for q in M.core_rects(key, fd)] or [Polygon()])
    lines = {}                                             # (方向, 坐标 / 5 cm) → 坐标；方向 "ly" = 墙沿 ly 走（lx 不变，图上水平）
    for g in getattr(newp, "geoms", [newp]):
        if g.is_empty or g.geom_type != "Polygon":
            continue
        g = g.simplify(0.005)
        edges = []
        for ring in [g.exterior] + list(g.interiors):
            cs = list(ring.coords)
            edges += list(zip(cs, cs[1:]))
        for ax_ in ("ly", "lx"):
            k0, k1 = (0, 1) if ax_ == "ly" else (1, 0)     # k0 = 垂直坐标，k1 = 沿墙坐标
            es = [(a[k0], min(a[k1], b[k1]), max(a[k1], b[k1])) for a, b in edges if abs(a[k0] - b[k0]) < 0.005 and abs(a[k1] - b[k1]) > 0.2]
            for i in range(len(es)):
                for j in range(i + 1, len(es)):
                    d = abs(es[i][0] - es[j][0])
                    if 0.04 <= d <= 0.4 and min(es[i][2], es[j][2]) - max(es[i][1], es[j][1]) > 0.2:
                        c = (es[i][0] + es[j][0]) / 2
                        lines.setdefault((ax_, round(c / 0.05)), c)
    walls_all = final.buffer(0.02)
    tb = []                                                # 字框按 PDF 渲染的字宽（汉字 1.12h、数字字母 0.6h），text_boxes 的估算偏窄
    for e in list(msp):
        if not e.is_alive or e.dxftype() != "TEXT" or not (e.dxf.layer.startswith("稔田-") or e.dxf.layer.startswith("报建-")):
            continue
        q = e.dxf.align_point if e.dxf.hasattr("align_point") else e.dxf.insert
        lx_, ly_ = to_local(sh, q[0], q[1])
        h = e.dxf.height
        hl, hh = sum(h * (1.12 if ord(ch_) > 127 else 0.6) for ch_ in e.dxf.text) / 2000.0, h * 0.6 / 1000.0
        vert = abs((e.dxf.rotation or 0) % 180 - 90) < 1
        tb.append(sbox(lx_ - hl, ly_ - hh, lx_ + hl, ly_ + hh) if vert else sbox(lx_ - hh, ly_ - hl, lx_ + hh, ly_ + hl))
    obst = unary_union(tb + list(tboxes)) if (tb or tboxes) else Polygon()
    inside = sbox(ts, ts, Wd - ts, Dp - ts)
    placed = []
    cols = [q for q in cols if 0.3 <= q.bounds[2] - q.bounds[0] <= 1.2 and 0.3 <= q.bounds[3] - q.bounds[1] <= 1.2]   # 定位只认柱子

    def L(ax_, c, a):                                      # 局部点：沿墙坐标 a、垂直坐标 c
        return (c, a) if ax_ == "ly" else (a, c)

    def strip(ax_, c, a0, a1, w=0.34):
        return sbox(c - w / 2, a0, c + w / 2, a1) if ax_ == "ly" else sbox(a0, c - w / 2, a1, c + w / 2)

    def pieces(ax_, c):
        ln = LineString([L(ax_, c, -2), L(ax_, c, (Dp if ax_ == "ly" else Wd) + 2)]).intersection(newp)
        out = []
        for g in getattr(ln, "geoms", [ln]):
            if g.is_empty or g.geom_type != "LineString" or g.length < 0.08:
                continue
            if cores.contains(g.interpolate(0.5, normalized=True)):
                continue                                   # 核心筒里的隔板
            cs = [q[1] if ax_ == "ly" else q[0] for q in g.coords]
            out.append((min(cs), max(cs)))
        return out

    paired = M.aging_openings(fd["rooms"])
    groups = []                                            # 相距 15 cm 以内的平行中心线 = 同一道墙
    for ax_ in ("ly", "lx"):
        cs = sorted(c for (a_, _k), c in lines.items() if a_ == ax_)
        cur = []
        for c in cs:
            if cur and c - cur[-1] > 0.15:
                groups.append((ax_, cur))
                cur = []
            cur.append(c)
        if cur:
            groups.append((ax_, cur))
    n = 0
    for ax_, cl in groups:
        per = [(c, pieces(ax_, c)) for c in cl]
        c = max(per, key=lambda t: sum(b - a for a, b in t[1]))[0]       # 尺寸线量在最长的那条中心线上
        # 板墙轴以模型为准，轮廓经布尔运算与简化会出现亚毫米偏移。
        if key in FU.UPPER_CLEAN_ROOMS:
            c = next((axis for hor, axis, *_r, typ in FU.cad_walls(FU.FLOORS[key])
                      if hor == (ax_=="lx") and typ == "洁净隔墙" and abs(axis-c)<.002), c)
        # 新门凹的短墙会与两侧墙头搭接，自动识别可能落在墙皮。按设计轴线定位。
        if battery and ax_ == "lx" and abs(c - battery[1]) < 0.08:
            c = battery[1]
        raw = sorted(q for _c, ps in per for q in ps)
        if key == "26栋3F":
            # 男卫折墙单独标完成面实距。不能和对侧车间隔墙、茶水间墙合成一条轴线。
            if ax_ == "ly" and min(abs(c-16.11), abs(c-17.21)) < .075:
                raw = [(a, b) for a, b in raw if b < 46.10]
            if ax_ == "lx" and 47.16 < c < 47.85:
                raw = [(a, b) for a, b in raw if b < 14.75 or a > 17.90]
        pcs = []
        for a, b in raw:                                   # 几条中心线上的段并起来
            if pcs and a <= pcs[-1][1] + 0.02:
                pcs[-1] = (pcs[-1][0], max(pcs[-1][1], b))
            else:
                pcs.append((a, b))
        chains, cur = [], []
        for pc in pcs:                                     # 中间断开 ≤ 4.5 m（门洞、柱子）的算同一道墙
            if cur and pc[0] - cur[-1][1] > 4.5:
                chains.append(cur)
                cur = []
            cur.append(pc)
        if cur:
            chains.append(cur)
        for ch in chains:
            a0, a1 = ch[0][0], ch[-1][1]
            if a1 - a0 < 0.6:
                continue
            # 卫生间分隔墙和厅对墙是独立的墙，不能跨过盥洗区、过道合并成同一条尺寸链。
            # 改为从墙皮量连续净距，保留与该区域无关的同轴墙段。
            if key in ("28栋2F", "28栋3F", "26栋3F"):
                if ax_ == "ly" and 14.79 < c < 14.91 and a1 > 46:
                    continue
                if ax_ == "lx" and key == "26栋3F" and abs(c-47.26) < .02 and 14 < a0 < 15:
                    continue
            vs = [v for p0, p1 in ch for v in (p0, p1)]
            # 沿防静电房西墙，转折处拆为门垛和内退两段，直接量至墙轴。
            if battery and ax_ == "ly" and abs(c - bay[1][0]) < 0.01 and abs(a1 - battery[1]) < 0.08:
                a1 = battery[1]
                vs = [min(v, a1) for v in vs] + [bay[1][1], a1]
            # 变压房门东侧的短墙垛扣掉原墙后可能不足 80 mm，pieces 会漏掉
            # 最后一樘门。用门段补齐两端，短墙垛有剩余时仍量到外墙内面。
            south = [seg for seg in paired if ax_ == "lx" and abs(seg[1] - c) < 0.05
                     and a0 - 0.03 <= seg[0] <= a1 + 0.03]
            if south:
                # 这面墙以半成品间西侧墙皮为起点，不能跨到 JQ 的垂直交线。
                a0 = min(r["rects"][0][0] for r in paired.values()) - .1
                vs = [a0] + [v for v in vs if v > a0+.03]
                vs.extend(x for seg in south for x in (seg[0], seg[2]))
                a1 = min(Wd - ts, max(a1, max(vs)))
                if 0 <= Wd - ts - a1 < 0.4:
                    a1 = Wd - ts
                vs = [min(v, a1) for v in vs] + [a1]
            for w in wins:                                 # 这道墙上的窗：两头进连续尺寸
                (wx0, wy0), (wx1, wy1) = w["seg"]
                if ax_ == "ly" and abs(wx0 - wx1) < 0.05 and abs((wx0 + wx1) / 2 - c) < 0.2:
                    vs += [v for v in (wy0, wy1) if a0 - 0.05 <= v <= a1 + 0.05]
                elif ax_ == "lx" and abs(wy0 - wy1) < 0.05 and abs((wy0 + wy1) / 2 - c) < 0.2:
                    vs += [v for v in (wx0, wx1) if a0 - 0.05 <= v <= a1 + 0.05]
            panel_chain = (FU.clean_partitions.dimension_chain(FU.FLOORS[key], ax_=="lx", c)
                           if key in FU.UPPER_CLEAN_ROOMS else None)
            if panel_chain and panel_chain[0] < a1 and panel_chain[-1] > a0:
                if ax_ == "lx" and c > 40 and a1 > panel_chain[-1]+.2:
                    panel_chain.append(a1)  # 电梯厅同轴墙在 JQ 端部分段
                vs = panel_chain
                a0, a1 = vs[0], vs[-1]
            pts = []
            for v in sorted(vs):
                if not pts or abs(v - pts[-1]) > 0.03:
                    pts.append(v)
            occ = unary_union([obst] + placed)
            best = None
            for off, pen in ((0.45, 0.0), (1.25, 0.5), (1.95, 1.0)):     # 离墙 0.45 m；那边有门窗标注（四行到 1.4 m）就挪到 1.25 / 1.95 m
                for side in (1, -1):
                    if key in ("26栋3F", "28栋2F") and ax_ == "ly" and 8.45 < c < 9.4 and a0 < 4 and side > 0:
                        continue  # 更衣区南楼梯旁的小段隔墙尺寸标在设备与门扇以外
                    if south and (side > 0 or off < 1.2):
                        continue                          # 两道门扇外连续标注，避开门弧及室内文字
                    st = strip(ax_, c + side * off, a0, a1)
                    sc = pen + st.intersection(walls_all).area * 20 + st.intersection(occ).area * 30 + st.difference(inside).area * 50
                    if best is None or sc < best[0]:
                        best = (sc, side, off)
            _sc, side, off = best
            if key == "26栋1F" and ax_ == "lx" and a0 > 19:
                # 两道门分居中央供料区两端，沿开扇一侧将尺寸链移出转弧。
                if abs(c - 24.66) < .15:
                    side, off = 1, 1.42
                elif abs(c - 11.38) < .15:
                    side, off = -1, 1.42
            if key in FU.UPPER_CLEAN_ROOMS:
                if ax_ == "ly" and 13 < c < 14:
                    side, off = 1, .95   # 更衣室外，避开返工区与不合格品区名称
                if ax_ == "ly" and 17.4 < c < 18.4 and a0 < 4:
                    side, off = 1, 1.25
                if ax_ == "lx" and 10.8 < c < 11.3:
                    side, off = 1, 2.23  # 老化房东侧门标注
            if key in FU.UPPER_CLEAN_ROOMS and ax_ == "ly" and 17.9 < c < 18.4 and a0 > 4:
                side, off = -1, 1.27
            if key == "28栋3F" and ax_ == "lx" and abs(c - 45.14) < 0.02 and 16 < a0 < 17:
                side, off = -1, 0.45  # 工具间门旁短墙量在前室外侧
            # 电池仓西墙的短尺寸链在门洞以东标，避让南门宽度和引线。
            west = battery and ax_ == "ly" and abs(c - battery[0]) < 0.01 and abs(a0 - battery[1]) < 0.10
            if panel_chain and ax_=="lx" and c > 40:
                side, off = -1, 1.24
            if panel_chain and ax_=="lx" and c < 6:
                side, off = 1, 1.24
            if west:
                side, off = 1, 3.28
            if battery and ax_ == "lx":
                if abs(c - battery[1]) < 0.01:
                    side, off = 1, 1.37  # 门洞和总长越过短墙定位线，标在仓内
                elif abs(c - bay[1][1]) < 0.01:
                    side, off = -1, 2.70  # 共墙尺寸让开人员门和转角
            ang = 0 if ax_ == "ly" else 90
            P = [sh.P(*L(ax_, c, v)) for v in pts]
            # 末端窄墙垛的数字放到外墙外侧，避免压在窗线上。
            jamb = battery and ax_ == "lx" and abs(c - battery[1]) < 0.01
            short_end = (south or jamb) and pts[-1] - pts[-2] < 0.4
            if short_end:
                base_y = c + side * off
                label = sh.P(a1 + 0.27, base_y + 0.15) if jamb else sh.P(Wd + 0.55, base_y + 0.22)
                msp.add_linear_dim(base=sh.P(a1, base_y), p1=P[-2], p2=P[-1], angle=ang, dimstyle="RT_WDIM",
                                   location=label, override={"dimrnd": 0},
                                   dxfattribs=dict(layer="报建-墙体尺寸")).render()
            if west:
                # 两条垂直尺寸线经过这段墙中部，长段数字和总长靠柱侧对齐。
                label_y = (a0 + pts[1]) / 2
                for j, (u, v) in enumerate(zip(P, P[1:])):
                    pos = sh.P(c + off + 0.18, label_y if j == 0 else (pts[j] + pts[j + 1]) / 2)
                    if pts[j + 1] - pts[j] < 0.25:
                        pos = sh.P(c + off + 0.18, pts[j + 1] + 0.32)
                    msp.add_linear_dim(base=sh.P(c + off, a0), p1=u, p2=v, angle=ang, location=pos,
                                       dimstyle="RT_WDIM", dxfattribs=dict(layer="报建-墙体尺寸")).render()
            else:
                msp.add_multi_point_linear_dim(base=sh.P(*L(ax_, c + side * off, (a0 + a1) / 2)), points=P[:-1] if short_end else P,
                                               angle=ang, dimstyle="RT_WDIM", override={"dimrnd": 0} if south or panel_chain else None,
                                               dxfattribs=dict(layer="报建-墙体尺寸"))
            placed.append(strip(ax_, c + side * off, a0, a1))
            n += len(P) - 1
            if (len(pts)>2 if panel_chain else len(ch)>=2):  # 总长，在连续尺寸外侧
                spacing = 0.75 if key in ("26栋3F", "28栋2F") and a0 < 14 and c < 15 else 0.4
                if panel_chain:
                    spacing = .69
                if west:
                    spacing = 0.64
                total_label = sh.P(c + off + spacing - 0.15, label_y) if west else None
                d = msp.add_linear_dim(base=sh.P(*L(ax_, c + side * (off + spacing), (a0 + a1) / 2)), p1=P[0], p2=P[-1], angle=ang, dimstyle="RT_WDIM",
                                       location=total_label, override={"dimrnd": 0} if panel_chain else None,
                                       dxfattribs=dict(layer="报建-墙体尺寸"))
                d.render()
                placed.append(strip(ax_, c + side * (off + spacing), a0, a1))
                n += 1
            # 前室已在卫生间专项尺寸量到两侧墙面。避免在其上再穿一条到墙轴的定位线。
            if key in ("28栋2F", "28栋3F") and ax_ == "lx" and abs(c-45.14) < .02 and 16 < a0 < 17:
                continue
            # 定位：墙中心线 → 最近的柱边（墙两头 3 m 以内的柱子）/ 外墙内面
            refs = [(ts, None), (Wd - ts if ax_ == "ly" else Dp - ts, None)]
            for q in cols:
                bx0, by0, bx1, by1 = q.bounds
                f0, f1, g0, g1 = (bx0, bx1, by0, by1) if ax_ == "ly" else (by0, by1, bx0, bx1)
                if g1 > a0 - 3 and g0 < a1 + 3:
                    refs += [(f0, (g0 + g1) / 2), (f1, (g0 + g1) / 2)]
            refs = [r for r in refs if abs(r[0] - c) > 0.01]
            if not refs:
                continue
            rf, at = min(refs, key=lambda r: abs(r[0] - c))
            if abs(rf - c) > 8:
                continue
            at = min(max(at if at is not None else a0 + 0.3, a0 + 0.15), a1 - 0.15)
            if battery and ax_ == "lx":
                if abs(c - battery[1]) < 0.01:
                    at = battery[2] - 1.85
                elif abs(c - bay[1][1]) < 0.01:
                    at = battery[2] - 2.87  # 两道进深定位尺寸排到房名以东
            # 两道隔墙的定位尺寸分层移至北侧，不穿过门洞共用引线。
            location = None
            if south:
                at = a0 + .42  # 半成品间与变压房共用墙定位线，避开门标注和 JQ
            for room in paired.values():
                x0, y0, _, y1 = room["rects"][0]
                if ax_ == "ly" and abs(c - x0) < 0.01 and abs(a0 - y0) < 0.2:
                    at = y1 + (1.25 if room["name"] == "带电池半成品间" else 0.72)
                    if room["name"] == "老化房变压房":
                        location = sh.P(c + (rf - c) / 3, at - 0.15)  # 避柱边定位线
            d = msp.add_linear_dim(base=sh.P(*L(ax_, (rf + c) / 2, at)), p1=sh.P(*L(ax_, rf, at)),
                                   p2=sh.P(*L(ax_, c, bay[1][0] if jamb else at)),
                                   angle=90 if ax_ == "ly" else 0, location=location, dimstyle="RT_WDIM", dxfattribs=dict(layer="报建-墙体尺寸"))
            d.render()
            n += 1
    return n


def _nudge_names(msp, n0):
    """12-16 用户「你这图纸还有bug呢」：门窗标注（报建-门标注，四行竖排）、墙体尺寸数字压住房间 / 通道名（如 26栋1F 供料区西墙三樘防火观察窗压着「东侧人行道」「东车道（AMR）」）
    → 名字往上下左右挪，挪到不压任何门窗标注、开洞文字为止（每步 150 mm，最多 3 m，取挪得最少的）。"""
    def box(e):
        h = e.dxf.height
        try:
            _al, pt, _p2 = e.get_placement()
        except Exception:
            pt = e.dxf.insert
        w = sum(h * (1.12 if ord(c) > 127 else 0.6) for c in e.dxf.text)        # 同 PDF 渲染的字宽，宁大勿小
        if abs((e.dxf.get("rotation", 0) or 0) % 180 - 90) < 1:
            w, h = h, w
        return sbox(pt.x - w / 2 - 40, pt.y - h / 2 - 40, pt.x + w / 2 + 40, pt.y + h / 2 + 40)
    mine = [e for e in list(msp)[n0:] if e.dxftype() == "TEXT" and e.is_alive]
    tags = [box(e) for e in mine if e.dxf.layer in ("报建-门标注", "报建-开洞")]
    for e in list(msp)[n0:]:                               # 墙体尺寸的数字（12-16）也要让开
        if e.dxftype() == "DIMENSION" and e.is_alive and e.dxf.layer == "报建-墙体尺寸" and e.dxf.hasattr("text_midpoint"):
            t = e.dxf.text_midpoint
            w, h = 0.6 * 180 * len("%d" % round(e.get_measurement())) / 2 + 40, 180 / 2 + 40
            if abs((e.dxf.get("angle", 0) or 0) % 180 - 90) < 1:
                w, h = h, w
            tags.append(sbox(t[0] - w, t[1] - h, t[0] + w, t[1] + h))
    if not tags:
        return 0
    tagu = unary_union(tags)
    n = 0
    for e in mine:
        if e.dxf.layer != "稔田-房间名称":
            continue
        b = box(e)
        if not b.intersects(tagu):
            continue
        best = None
        for k in range(1, 21):
            for dx, dy in ((0, k * 150), (0, -k * 150), (k * 150, 0), (-k * 150, 0)):
                if not translate(b, dx, dy).intersects(tagu):
                    best = (dx, dy)
                    break
            if best:
                break
        if best:
            al, pt, p2 = e.get_placement()
            e.set_placement((pt.x + best[0], pt.y + best[1]), align=al)
            n += 1
    return n


def legend(sh, msp, fr, sc):
    fx0, fy0, fx1, fy1 = fr
    x0, y1 = fx0 + 30 * sc, fy1 - 10 * sc
    sh.text("图例", x0, y1, 3.2 * sc, "报建-图例", align=TA.TOP_LEFT)
    rows = []
    if KIND == "new":
        rows = list(FILL.items())
        if sh.key in FU.UPPER_CLEAN_ROOMS:
            windows = FU.FLOORS[sh.key]["clean_windows"]
            code = DC.find_win(sh.key, windows[0]["seg"])["code"]
            # 每种材料只画一次。颜色、图案、层名与墙身共用，黑白打印仍可辨读。
            entries = [
                ("稔田-洁净隔墙", "JQ  A级岩棉芯洁净彩钢板",
                 "十万级组装车间及更衣区新隔墙，接 H+2.800 不上人密封吊顶"),
                ("稔田-玻璃隔断", f"J01～J{len(windows):02d}  {code}  固定防火观察窗  2000×1200  共{len(windows)}樘",
                 "窗台 H+1.000  窗顶 H+2.200  双面齐平密封，更衣区不透视"),
                ("稔田-新建隔墙", "非洁净区新砌墙及封堵",
                 "轻质砖或砌块，厚度按图，JQ 墙段禁用"),
                ("稔田-井道隔墙", "输送井道防火隔墙",
                 "保留核心筒、楼梯及设备房防火分隔，延至梁或板底封严"),
            ]
            rows = [(lay, (*FILL[lay][:3], (title, note))) for lay, title, note in entries]
    else:
        rows = [("报建-拆除墙", (None, 0, 1, "拆除的原有墙（红色虚框 + 斜线），在原有墙上断开处 = 开门洞")),
                ("报建-开洞", (None, 0, 1, "外墙新开门洞（叉线框）")),
                ("稔田-楼板开洞", (None, 0, 1, "楼板开洞（叉线框，垂直输送机井道，新开，须结构复核）"))]   # 12-04
    ncol = 2 if len(rows) > 3 and (M.CD or sh.key in FU.UPPER_CLEAN_ROOMS) else 1                # 施工图模式：图上方留白有限（28栋 的尺寸线高），图例排两列、行距收紧
    per = int(math.ceil(len(rows) / ncol))
    x00 = x0
    for i, (lay, (pat, scl, col, txt)) in enumerate(rows):
        x0 = x00 + (i // per) * 125 * sc
        paired = isinstance(txt, tuple)
        spacing = 8.1 if paired else (4.4 if M.CD else 5.2)
        y = y1 - ((7.6 if paired else 6) + spacing * (i % per)) * sc
        h, w = (2.5, 10) if paired else (1.6, 9)
        pts = [(x0+dx*sc, y+dy*sc) for dx,dy in ((0,-h),(w,-h),(w,h),(0,h))]
        sample_layer = "报建-窗" if lay == "稔田-玻璃隔断" else lay
        msp.add_lwpolyline(pts, close=True, dxfattribs=dict(layer=sample_layer))
        if KIND == "new" and pat:
            h = msp.add_hatch(color=col, dxfattribs=dict(layer="报建-新建墙填充"))
            if pat == "SOLID":
                h.set_solid_fill(color=col)
            else:
                h.set_pattern_fill(pat, scale=scl * 2, color=col)
            h.paths.add_polyline_path(pts, is_closed=True)
        if KIND == "new" and lay == "稔田-玻璃隔断":
            for d in (-h/3, 0, h/3):
                msp.add_line((x0, y+d*sc), (x0+w*sc, y+d*sc), dxfattribs=dict(layer="报建-窗"))
            glass_symbol(msp, [pts[3],pts[2],pts[1],pts[0]])
        if KIND == "demo" and lay == "报建-拆除墙":
            h = msp.add_hatch(color=1, dxfattribs=dict(layer="报建-拆除填充"))
            h.set_pattern_fill("ANSI31", scale=16, color=1)
            h.paths.add_polyline_path(pts, is_closed=True)
        if KIND == "demo" and lay in ("报建-开洞", "稔田-楼板开洞"):
            msp.add_line(pts[0], pts[2], dxfattribs=dict(layer="报建-开洞"))
            msp.add_line(pts[1], pts[3], dxfattribs=dict(layer="报建-开洞"))
        if paired:
            sh.text(txt[0], x0+12*sc, y+1.75*sc, 2.65*sc, "报建-图例", align=TA.MIDDLE_LEFT)
            sh.text(txt[1], x0+12*sc, y-1.8*sc, 2.1*sc, "报建-图例", align=TA.MIDDLE_LEFT)
        else:
            sh.text(txt, x0 + 11 * sc, y, 2.4 * sc, "报建-图例", align=TA.MIDDLE_LEFT)
    if KIND == "new" and sh.key in FU.UPPER_CLEAN_ROOMS:
        # 图例右栏画标准观察窗立面，不与图中门窗串尺寸挤占位置。
        layer = "报建-图例"
        def pt(x, y):
            return (fx0+(269+x)*sc, y1-y*sc)
        def rect(x, y, u, v, lay):
            sh.poly([pt(x,y),pt(u,y),pt(u,v),pt(x,v)], lay)
        # 四个实板拼出窗洞，兼容不处理实填内环的打印驱动。
        for x,y,u,v in [(0,0,24,3.6), (0,10.8,24,16.8), (0,3.6,6,10.8), (18,3.6,24,10.8)]:
            gold = msp.add_hatch(color=M.PANEL_FILL, dxfattribs=dict(layer="报建-新建墙填充"))
            gold.set_solid_fill(color=M.PANEL_FILL)
            gold.paths.add_polyline_path([pt(x,y),pt(u,y),pt(u,v),pt(x,v)], is_closed=True)
        rect(0, 0, 24, 16.8, "稔田-洁净隔墙")
        rect(6, 3.6, 18, 10.8, "报建-窗")
        glass_symbol(msp, [pt(6,3.6),pt(18,3.6),pt(18,10.8),pt(6,10.8)])
        for y, label in [(1.2, ("固定窗宽 2000  /  同墙窗间净距最小 %d" % (850 if sh.key=="28栋2F" else 1500))),
                         (6, "JQ 后数字为墙体总厚度 mm，窗下及窗上均为彩钢板"),
                         (10.8, "窗下 1000  +  固定窗 1200  +  窗上 600  =  2800"),
                         (15.6, "防火构造按整套检测报告复核，禁止在原墙上擅自开窗")]:
            sh.text(label, *pt(28, y), (2.8 if y<2 else 2.25)*sc, layer, align=TA.MIDDLE_LEFT)


def retitle(ents, key):
    for e in ents:
        if e.dxftype() != "TEXT":
            continue
        s = e.dxf.text
        s2 = (s.replace("《稔田厂区平面布置图", "\x00").replace("平面布置图", NAME).replace("\x00", "《稔田厂区平面布置图").replace("LAYOUT PLAN", EN).replace("规划方案（非施工图）", STAGE)
              .replace("RT-PM-", NOPFX).replace("规划布置图，不作施工图", "报建底图，待设计单位深化、盖章")
              .replace("（规划方案）", "（报建底图）"))
        if s2 != s:
            e.dxf.text = s2


NOTES = {
    "new": ["本图只画墙、门、洞口：实测原始平面图上没有的墙段为新建，按材料填图案（见左上图例）；没填的是保留的原有墙。门旁注三行：编号、宽×高（mm）、底 / 顶标高；窗旁注编号、宽×高和窗台 / 窗顶标高；编号同门窗表（建施-03）；标高从本层楼地面完成面 H 起算（m）；不改的原有门窗不标（28栋1F 仓库卷帘门洞按 4 m 高另注）；门洞预留高 2100、完成面净高 2050（2026-12-15 施工协调会），疏散门完成后净高不小于 2100、洞口高由消防设计核定。",
            "依据：2026-12-03 甲方报建差异确认定版及 12-04 茶水间调整、12-16 调整（26栋2F 新开门、26栋3F 茶水间不做门和墙）（同套《稔田厂区平面布置图_%s》）；与装修公司 11-30 施工图不同之处见《施工图更新清单（发匠芯）_%s》。" % (M.DATE.replace("-", ""), M.DATE.replace("-", "")),
            "防火墙、防火门、封闭楼梯间等消防做法以消防报建底图和消防设计为准。",
            "墙体尺寸（墨绿色，mm）：沿墙一串尺寸 = 各段墙长和门洞宽，量在墙中心线上，两头量到墙外皮或与原有墙、柱的交接处；两段以上的墙外侧另注总长；墙端垂直尺寸 = 墙中心线到最近柱边或外墙内面的定位距离。放样以墙中心线为准，现场与柱、原有墙核对后按图示材料施工。"],
    "demo": ["本图只画要拆的原有墙和外墙新开洞：实测原始平面图上有、定版里没有的墙段（红色虚框 + 斜线）；外墙、柱子、楼梯 / 货梯 / 洗手间 / 电房不动。",
             "依据：2026-12-03 甲方报建差异确认定版及 12-04 茶水间调整、12-16 调整（26栋2F 新开门、26栋3F 茶水间不做门和墙）（同套《稔田厂区平面布置图_%s》）；拆墙前请结构、现场核实是否承重 / 有管线。" % M.DATE.replace("-", ""),
             "外墙开洞（连廊门洞、新开外门）要结构复核，按原设计单位意见做过梁 / 加固。",
             "垂直输送机楼板开洞（26栋 2F、3F 楼板，28栋 2F 楼板，叉线框）：新开洞，由原结构设计单位或有资质单位复核，洞边按要求加设钢梁 / 加固，开洞前探明楼板内管线；各层洞口上下对齐，洞口尺寸以设备厂家井道图为准。"],
}


def main():
    say("读原图", M.SRC)
    src = ezdxf.readfile(M.SRC)
    picked = defaultdict(list)
    for e in src.modelspace():
        lay = e.dxf.layer
        if lay not in M.KEEP:
            continue
        p = M.anchor(e)
        if p is None:
            continue
        for k, b in M.SHEET_BOX.items():
            if b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]:
                picked[k].append(e)
                break
    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.header["$INSUNITS"] = 4
    doc.styles.add("RT_HEI", font="simhei.ttf")
    doc.styles.add("RT_NUM", font="arial.ttf")
    for name, col, lt, lw in M.LAYERS + PW_LAYERS:
        if name not in doc.layers:
            doc.layers.add(name, color=col, linetype=lt, lineweight=lw)
    ds = doc.dimstyles.new("RT_DIM")
    for k, v in dict(dimtxt=200, dimasz=100, dimtsz=80, dimexe=80, dimexo=60, dimgap=40, dimdec=0, dimtad=1, dimtih=0, dimtoh=0,
                     dimclrd=1, dimclre=1, dimclrt=1, dimlfac=1, dimtxsty="RT_NUM").items():
        setattr(ds.dxf, k, v)
    ds = doc.dimstyles.new("RT_WDIM")                     # 12-16 新建墙的墙长 / 门洞 / 定位尺寸（墨绿，斜短线，取整到 10 mm）
    for k, v in dict(dimtxt=180, dimasz=90, dimtsz=70, dimexe=60, dimexo=40, dimgap=30, dimdec=0, dimrnd=10, dimtad=1, dimtih=0, dimtoh=0,
                     dimclrd=94, dimclre=94, dimclrt=94, dimlfac=1, dimtxsty="RT_NUM").items():
        setattr(ds.dxf, k, v)
    doc.header["$LTSCALE"] = 60
    msp = doc.modelspace()
    loader = xref.Loader(src, doc, conflict_policy=xref.ConflictPolicy.KEEP)
    allh = {e.dxf.handle for k in M.ORDER for e in picked[k]}
    loader.load_modelspace(filter_fn=lambda e: e.dxf.handle in allh)
    loader.execute()
    base = M.base_by_sheet(msp, M.ORDER)                 # 12-04 晚 拷进来的底图实体按张分（新建墙体图要去掉其中要拆的）
    sheets, frames = [], []
    allx0, ally1 = 1e18, -1e18
    for k in M.ORDER:
        sh, fd = process_floor(doc, msp, k, picked[k], base[k])
        fd["notes"] = NOTES[KIND] + FLOOR_NOTES[KIND].get(k, []) + fd.get("pw_notes", [])
        fd["n_notes"] = len(fd["notes"])
        fd["cad"] = False
        ext = bbox.extents([e for e in picked[k] if e.dxf.layer in ("01-原建筑墙、柱", "01-平面外尺寸")])
        n0 = len(msp)
        fr, sc = M.frame(sh, k, fd, ((ext.extmin.x, ext.extmin.y), (ext.extmax.x, ext.extmax.y)))
        legend(sh, msp, fr, sc)
        retitle(list(msp)[n0:], k)
        sheets.append((k, sc))
        frames.append((k, fr))
        allx0, ally1 = min(allx0, fr[0]), max(ally1, fr[3])
    n0 = len(msp)
    cx0 = allx0 - M.A3[0] * 160 - 5000
    M.cover(msp, doc, cx0, ally1, 160, sheets)
    retitle(list(msp)[n0:], None)
    for e in list(msp)[n0:]:
        if e.dxftype() == "TEXT" and "本套为规划布置图" in e.dxf.text:
            e.dxf.text = "注：本套为报建底图（甲方据装修公司实测图和 11-28 施工图修改），待设计单位深化、盖章；放线前按现场复核。图左为北（各张右上角指北）。"
    frames.insert(0, ("目录", (cx0, ally1 - M.A3[1] * 160, cx0 + M.A3[0] * 160, ally1)))
    say("底图门窗高度标注换成标高：%s" % M.elev_base(doc, msp))   # 12-16
    os.makedirs(OUTDIR, exist_ok=True)
    tmp = OUT + ".tmp"
    import dxf_view
    dxf_view.fit_view(doc)                                 # 12-08 打开即显示全图
    doc.saveas(tmp)
    ezdxf.readfile(tmp)
    os.replace(tmp, OUT)
    say("saved", OUT)
    if not M.CD:                                           # 施工图模式（RT_CD=1）的 PDF 由 make_permit_cd.py 统一出
        to_pdf(doc, frames, OUT[:-4] + ".pdf")


def to_pdf(doc, frames, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, LineweightPolicy, ColorPolicy
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.COLOR,
                        lineweight_policy=LineweightPolicy.ABSOLUTE, min_lineweight=0.1, lineweight_scaling=0.6)
    msp = doc.modelspace()
    ctx = RenderContext(doc)
    tmp = path + ".tmp"
    with PdfPages(tmp) as pdf:
        for k, (x0, y0, x1, y1) in frames:
            fig = plt.figure(figsize=(16.54, 11.69))
            ax = fig.add_axes([0, 0, 1, 1])
            ax.set_axis_off()

            def inside(e, b=(x0, y0, x1, y1)):
                p = M.anchor(e)
                return p is not None and b[0] - 2000 <= p[0] <= b[2] + 2000 and b[1] - 2000 <= p[1] <= b[3] + 2000
            Frontend(ctx, MatplotlibBackend(ax), config=cfg).draw_layout(msp, finalize=False, filter_func=inside)
            ax.set_xlim(x0, x1)
            ax.set_ylim(y0, y1)
            ax.set_aspect("equal")
            pdf.savefig(fig)
            plt.close(fig)
            say("  pdf", k)
    os.replace(tmp, path)
    say("saved", path)


if __name__ == "__main__":
    main()
