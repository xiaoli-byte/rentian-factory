# -*- coding: utf-8 -*-
"""稔田厂区六层平面布置图 → CAD（DXF，再用 LibreDWG 转 DWG）。

做法（2026-11-19）：结构底图直接取匠芯装饰实测 CAD（参考资料/装修公司图纸_20261114/凯颜20261114.dxf）里
各层「原始平面图」的墙柱、门窗、楼梯、外尺寸、窗台高标注（原坐标、原图层，用 ezdxf.xref 复制），
本方案画在「稔田-」开头的图层上（隔墙、门、房间名和面积、产线 / 设备 / 货架、划线区、尺寸）。
图框、标题栏是我们自己的，不用装修公司的 logo 和签名栏。

坐标：楼内局部坐标 lx（西墙外皮往东）、ly（南墙外皮往北），单位 m；原图是「图左 = 北、图下 = 西」：
    图上 X = xr - ly·1000，Y = yb + lx·1000（xr = 柱子外包最右，yb = 柱子外包最下），每张图从柱子填充算出来并核对。

读：floors_upper.FLOORS（楼上四层）、_wms_layout_data.py（两栋 1F，来自无人仓储系统 layout.ts）。
出：布局规划/CAD/稔田厂区平面布置图_<日期>.dxf；RT_CAD_OUT 可改输出路径（试跑用）。
"""
import json
import math
import os
import re
import sys
from collections import defaultdict

import ezdxf
from ezdxf import bbox, xref
from ezdxf.enums import TextEntityAlignment
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box as sbox
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import floors_upper as FU  # noqa: E402
import wc_dimensions  # noqa: E402

SRC = os.path.join(ROOT, "参考资料", "装修公司图纸_20261114", "凯颜20261114.dxf")
DATE = os.environ.get("RT_CAD_DATE") or __import__("datetime").date.today().isoformat()
# 12-16 用户「你分这么多目录干什么……东一块西一块的」：出图默认写到 模型/_出图/（暂存，不给人看），
# 交付由 node 模型/deliver_all.mjs 统一放进 布局规划/全套图纸_<日期>/（明文、按专业编号、合并全套 PDF）
OUT = os.environ.get("RT_CAD_OUT") or os.path.join(ROOT, "模型", "_出图", "CAD", "稔田厂区平面布置图_%s.dxf" % DATE.replace("-", ""))

# 原图各张「原始平面图」的范围（脚本/sheets.py 量出来的）
SHEET_BOX = {
    "28栋1F": (197000, -628000, 265500, -579500), "28栋2F": (268300, -628000, 336800, -579500), "28栋3F": (339500, -628000, 408000, -579500),
    "26栋1F": (197000, -879500, 271800, -825500), "26栋2F": (274500, -879500, 348700, -825500), "26栋3F": (352000, -879500, 426200, -825500),
}
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
NO = {k: "RT-PM-%02d" % (i + 1) for i, k in enumerate(ORDER)}
# 11-21 RT_CAD_ONLY=26栋1F：只出这一张（不带目录页），文件名 稔田<楼层>平面布置图_<日期>.dxf
ONLY = os.environ.get("RT_CAD_ONLY")
if ONLY:
    assert ONLY in ORDER, "RT_CAD_ONLY 只能是 " + " / ".join(ORDER)
    ORDER = [ONLY]
    if not os.environ.get("RT_CAD_OUT"):
        OUT = os.path.join(ROOT, "模型", "_出图", "CAD", "稔田%s平面布置图_%s.dxf" % (ONLY, DATE.replace("-", "")))
# 原图里沿用的图层（结构 / 门窗 / 楼梯 / 外尺寸 / 窗台高 / 卷闸门字 / 洁具），其余（图框、图名、表格、logo）不要
KEEP = {"01-原建筑墙、柱", "01-原建筑墙、柱填充", "01-原建筑门窗", "01-平面外尺寸", "1-楼梯箭头", "1-楼梯踏步", "1-设备管道",
        "03-平面门", "03-平面家具", "I-04-文字标注", "GB-文字", "7-标注符号", "toilet"}
KEEP_INSERT_ONLY = set()               # 原图的「地面标高」符号压在楼中间，不要（层高、梁底写在左下表里）
# 层高 / 梁底（mm），装修公司原始平面图左下角表格
HEIGHTS = {"26栋1F": (5320, 4850, 4410), "26栋2F": (4130, 3660, 3340), "26栋3F": (4130, 3660, 3340),
           "28栋1F": (5210, 4285, 4735), "28栋2F": (3955, 3165, 3470), "28栋3F": (4075, 3300, 3485)}
CN_FLOOR = {"1F": "一层", "2F": "二层", "3F": "三层"}

# ---------------------------------------------------------------- 图层
# 共享墙体图、装饰底图、各专业平面和图例的轮廓色。填充用 ACI，兼容深色 CAD 和白底 PDF。
PANEL_EDGE, PANEL_FILL = 32, 40     # 深橙边、金黄实填
BRICK_COLOR = 5                      # 蓝色斜线
SHAFT_COLOR = 220                    # 玫红交叉网
GLASS_COLOR = 132                    # 蓝绿平行线
LAYERS = [  # 名称, 颜色(ACI), 线型, 线宽(1/100 mm)
    ("稔田-新建隔墙", BRICK_COLOR, "Continuous", 35), ("稔田-装配式隔墙", 150, "Continuous", 35), ("稔田-玻璃隔断", GLASS_COLOR, "Continuous", 18),
    ("稔田-其它隔断", 8, "Continuous", 18), ("稔田-围网隔断", 4, "DASHED", 18), ("稔田-新开门洞", 1, "Continuous", 35),
    ("稔田-门", 30, "Continuous", 18), ("稔田-快速门卷帘", 30, "DASHED", 18),
    ("稔田-房间名称", 7, "Continuous", 18), ("稔田-划线区", 6, "DASHED", 18), ("稔田-产线台", 3, "Continuous", 25),
    ("稔田-设备", 94, "Continuous", 18), ("稔田-货架", 140, "Continuous", 18), ("稔田-家具", 8, "Continuous", 13),
    ("稔田-设备文字", 94, "Continuous", 13), ("稔田-尺寸", 1, "Continuous", 13), ("稔田-说明", 7, "Continuous", 18),
    ("稔田-图框", 7, "Continuous", 50), ("稔田-图框细线", 7, "Continuous", 18),
    ("稔田-AMR路线", 40, "DASHED", 18),            # 11-21 AMR 环线、对接台、充电位
    ("稔田-原墙洁净覆板", PANEL_EDGE, "Continuous", 35), ("稔田-洁净隔墙", PANEL_EDGE, "Continuous", 35), ("稔田-洁净区", 82, "DASHDOT", 25), ("稔田-洁净送回风", 8, "Continuous", 13),   # 12-02 26栋1F 百万级洁净
    ("稔田-行车", 210, "DASHED", 18), ("稔田-管廊", 32, "DASHED", 18),
    ("稔田-防火墙", 1, "Continuous", 50),             # 12-03 26栋1F 原料暂存间（丙类中间仓库）的防火墙
    ("稔田-井道隔墙", SHAFT_COLOR, "Continuous", 35), ("稔田-楼板开洞", 1, "Continuous", 25),
    ("稔田-卫生间", 8, "Continuous", 13),             # 12-17 用户「我们的图纸卫生间都没标注好，蹲位、隔板、吊顶 高度这些」：蹲位、小便斗、洗手台、厕位隔板 + 标注（export_toilets.py）
    ("稔田-门窗标高", 3, "Continuous", 13),           # 12-16 用户「全部图纸这些门窗的标高都要标出来」：每樘门、每段窗旁的标高   # 12-04 用户「打垂直提升机的楼板需要体现吗？」「跨楼层的」→「加进图纸」：垂直输送机井道防火隔墙、楼上楼板开洞
]
WALL_LAYER = {"原墙洁净覆板": "稔田-原墙洁净覆板", "洁净隔墙": "稔田-洁净隔墙", "隔墙": "稔田-新建隔墙", "装配式": "稔田-装配式隔墙", "玻璃": "稔田-玻璃隔断", "其它": "稔田-其它隔断"}


def say(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- 数据 → 统一的楼层描述（局部坐标，m）
def _wms():
    ns = {"json": json}
    with open(os.environ.get("RT_WMS_DATA") or os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8") as src:
        exec(src.read(), ns)
    wms = ns["WMS"]
    # 默认布局快照可能早于门型调整。与仓储端共用洞宽，保留南端门轴，房间与门表须同时更新。
    sizes = os.path.join(ROOT, "无人仓储系统", "server", "src", "layout", "door_sizes.json")
    seg = (wms.get("ESD28") or {}).get("pdoor")
    if seg and seg[0] == seg[2] and not os.environ.get("RT_WMS_DATA") and os.path.exists(sizes):
        with open(sizes, encoding="utf-8") as src:
            config = json.load(src)
        width = config["esdPersonnelWidth"]
        for r in wms["ROOMS28"]:
            if r["name"] == "电子仓防静电房":
                for door in r["doors"]:
                    if door == seg:
                        door[3] = door[1] + width
        seg[3] = seg[1] + width
        # 旧快照中电池仓是矩形。将西段门凹从仓内划给通道，保留东段共墙。
        rooms = {r["name"]: r for r in wms["ROOMS28"]}
        battery, aisle = rooms.get("电池仓"), rooms.get("电池仓通道")
        if battery and aisle and len(battery["rects"]) == 1 and config.get("batteryRecess"):
            x0, y0, x1, y1 = battery["rects"][0]
            jamb = round(y0 + config["batteryRecess"], 4)
            battery["rects"] = [[x0, jamb, x1, y1], [seg[0], y0, x1, jamb]]
            battery["doors"][0][1] = battery["doors"][0][3] = jamb
            aisle["rects"][0][3] = aisle["rects"][1][1] = jamb
            for room in (battery, aisle):
                room["area"] = round(unary_union([sbox(*q) for q in room["rects"]]).area, 1)
    # 默认快照可能仍带旧隔墙、换门和长凳。未指定新模型时与仓储端共用柜位。
    gown = os.path.join(os.path.dirname(sizes), "gown26.json")
    if not os.environ.get("RT_WMS_DATA") and os.path.isfile(gown):
        with open(gown, encoding="utf-8") as src:
            g = wms["GOWN26"] = json.load(src)
        z = g["shower"]
        for c in wms["CARGO26"]:
            if c.get("kind") == "person":
                c.update(rect=z["rect"], H=z["H"], ports=[["E", *z["east"], z["clearHeight"]],
                                                         ["N", *z["north"], z["clearHeight"]]])
        for r in wms["ROOMS26"]:
            if r["kind"] == "core" and g["stair"] in r["rects"]:
                a, b = g["doorN"]
                y = g["stair"][3]
                r.update(doors=[[a, y, b, y]], note="西南楼梯北墙原洞，安装前复测净高及防火分隔")
    if not os.environ.get("RT_WMS_DATA"):
        import material_doors
        material_doors.upgrade_snapshot(wms)
    return wms


def clean26(W=None):
    """26栋1F 洁净区（layout.ts CEIL26）→ dict：none 不吊顶、h 吊顶底 mm（不吊顶为 None）、top 洁净隔墙封到的高度 mm、low 洁净区顶上的灯和风口最低点 mm、
    slab 楼板底 mm、beam 最低梁底 mm、gir 行车主梁顶 mm、txt 一句话。12-16 用户「注塑车间不做吊顶了」（问过：只取消吊顶，洁净隔墙 / 风淋 / 货淋 / 更衣照旧）→ CEIL26.none = true、h = null。
    不吊顶时：隔墙封到梁底 / 楼板底；灯、高效送风口明装在梁下 / 梁窝里，行车跨内最低点不低于 low（行车主梁顶 + 0.15，取整到 0.05）。"""
    W = W or _wms()
    c = W.get("CEIL26") or {}
    slab, beam = HEIGHTS["26栋1F"][0], min(HEIGHTS["26栋1F"][1:])
    none = bool(c.get("none"))
    mm = lambda v: None if v is None else int(round(v * 1000))
    d = dict(none=none, h=mm(c.get("h")), top=mm(c.get("top")) or slab, low=mm(c.get("low")), slab=slab, beam=beam, area=c.get("area"), cls=c.get("cls"),
             gir=mm(((W.get("CRANE26") or {}).get("z") or {}).get("gir1")))   # gir = 行车主梁顶
    d["txt"] = "不吊顶，隔墙封到梁底 / 楼板底" if none else "彩钢板吊顶底 %d" % d["h"]
    return d


DRAW_XDOORS = True   # make_permit_walls / make_fire_dxf 复用 draw_floor，它们自己画外墙新开门，导入后设 False


def _xdoors(lst, oy, Wd, D):
    """12-03 晚 外墙新开的平开门（layout.ts XDOOR26 / XDOOR28，世界坐标，局部 ly = y − oy）：门洞叉线框（墙厚按 0.2）、往外开的门扇、字写在楼外。
    此前平面布置图不画这几樘（注塑车间办公室北外墙独立出口、西北卷帘门旁疏散门、原材料仓进料门、28栋 西北楼梯首层外门），只在说明里提"""
    out = []
    for d in lst or []:
        x0, y0, x1, y1 = d["rect"][0], d["rect"][1] - oy, d["rect"][2], d["rect"][3] - oy
        wl = d.get("wall")
        if wl in ("N", "S"):
            at = D if wl == "N" else 0.0
            box = [x0, D - 0.2, x1, D] if wl == "N" else [x0, 0.0, x1, 0.2]
            seg = [x0, D, x1, D] if wl == "N" else [x1, 0.0, x0, 0.0]   # draw_door 往线段左手法线那边开 = 楼外
            w, tx = x1 - x0, ((x0 + x1) / 2, at + 1.3 if wl == "N" else -1.3, 90)
        elif wl in ("W", "E"):
            at = 0.0 if wl == "W" else Wd
            box = [0.0, y0, 0.2, y1] if wl == "W" else [Wd - 0.2, y0, Wd, y1]
            seg = [0.0, y0, 0.0, y1] if wl == "W" else [Wd, y1, Wd, y0]
            w, tx = y1 - y0, (at - 1.3 if wl == "W" else at + 1.3, (y0 + y1) / 2, 0)
        else:
            continue
        out.append(dict(name=d["name"].replace("（新开）", ""), box=box, seg=seg, w=w, tx=tx))
    return out


def union_area(rects):
    return unary_union([sbox(*q) for q in rects]).area


def floor_upper(name):
    fl = FU.FLOORS[name]
    rooms = []
    # 按装修布置图还原的层：墙在 walls 里，独立房间（没有 parent）都是围合的；子分区是地面划线
    for r in fl["rooms"]:
        sub = bool(r.get("parent"))
        aisle = r.get("kind") in ("passage", "corridor") or "通道" in r["name"]
        rooms.append(dict(name=r["name"], rects=r["rects"], doors=r["doors"], walled=not sub and not aisle, sub=sub, aisle=aisle))
    for z in fl.get("zones", []):
        rooms.append(dict(name=z["name"], rects=[z["rect"]], doors=[], walled=False, sub=True))
    names = {r["name"] for r in rooms}
    for c in FU.corridors(fl):
        if c["name"] not in names:
            rooms.append(dict(name=c["name"], rects=c["rects"], doors=[], walled=False, aisle=True, open_=True))
    face_walls = fl.get("face_walls", ())
    walls = [dict(seg=((a, at), (b, at)) if h else ((at, a), (at, b)), t=t, kind=k,
                  end="flat" if (h, at, a, b, t, k) in face_walls else "square")
             for h, at, a, b, t, k in FU.cad_walls(fl)]
    for h, at, a, b in FU.fence_lines(fl):
        walls.append(dict(seg=((a, at), (b, at)) if h else ((at, a), (at, b)), t=0.05, kind="围网"))
    doors = []
    for d in FU.cad_doors(fl):
        doors.append(dict(seg=d["seg"], type=d.get("type", "单开"), room=d.get("id") or d.get("room"), h=d.get("h"),
                          hinge_end=d.get("hinge_end"), out=bool(d.get("out"))))
    objs = [dict(name=l["name"], rect=l["rect"], cls="line") for l in fl.get("lines", [])]
    for e in fl.get("equip", []):
        if "未标名" in e[0]:
            continue
        nm = FU.DEV[e[0]][3] if e[0] in getattr(FU, "DEV", {}) else e[0]   # 11-23 车间设备清单里的设备用平面短名（镭雕、点胶…），框小写不下全名
        objs.append(dict(name=nm, rect=e[1], cls="equip"))
    for f in fl.get("furniture", []):
        objs.append(dict(name=f.get("name") or "", rect=f["rect"], cls="furn", type=f["type"]))
    segs = [dict(name=e["name"], seg=e["seg"]) for e in fl.get("equip_cad", []) if "seg" in e]
    zlines = [(z["a"], z["b"]) for z in fl.get("zone_lines", [])]
    windows = fl.get("clean_windows", [])
    plines = [("稔田-玻璃隔断", [w["seg"][:2], w["seg"][2:]], False) for w in windows]
    return dict(rooms=rooms, walls=walls, doors=doors, objs=objs, segs=segs, zlines=zlines, newdoors=[], labels=[], cad=True,
                shell=FU.fl_shell(fl), notes=[], wins=upper_wins(name, walls) + windows, plines=plines)


def _dedup_wins(wins):
    """PART26 同一道隔墙分上下几截（输送线穿墙口），每截都带同一组观察窗：同一位置的只留一个。"""
    out = []
    for w in wins:
        if not any(all(abs(a - b) < 0.05 for a, b in zip(w["seg"], o["seg"])) for o in out):
            out.append(w)
    return out


def upper_wins(key, walls):
    """楼上墙段类型「玻璃」= 墙上的窗 / 玻璃隔断（12-16 窗清单）。窗台、窗顶：26栋3F 老化房西墙两段内窗做防火观察窗，窗台 1.0 m（12-03 按匠芯 11-30），
    窗顶实测图、匠芯图都没标；其余（28栋3F 办公区的玻璃隔断 / 窗）图上没标高度 —— 没有依据的给 None，图上写【待定】。"""
    out = []
    for w in walls:
        if w["kind"] != "玻璃":
            continue
        (x0, y0), (x1, y1) = w["seg"]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.3:
            continue
        if key == "26栋3F" and abs(x0 - 18.19) < 0.15 and max(y0, y1) < 11.2:     # 12-16 甲方「不要待定」：窗顶取本项目观察窗统一的 2.2
            out.append(dict(seg=[x0, y0, x1, y1], kind="防火观察窗", fire="乙级", sill=1.0, top=2.2, where="老化房西墙", note="窗台 1.0、窗顶 2.2，同本项目观察窗"))
        else:
            # 28栋3F 办公区这几段是装修公司图上的玻璃隔断（11-10「玻璃隔断的房间都配玻璃门」），不按长度分观察窗
            # 12-16：落地玻璃隔断，顶到吊顶底 3.0（28栋3F 吊顶底 3000，见建施-22），吊顶以上轻钢龙骨石膏板封到楼板底
            out.append(dict(seg=[x0, y0, x1, y1], kind="玻璃隔断" if key == "28栋3F" or L > 3.5 else "观察窗", fire="", sill=0.0, top=3.0, where="",
                            note="落地，顶到吊顶底 3.0；吊顶以上轻钢龙骨石膏板封到楼板底"))
    return out


def _rack_objs(W):
    objs = []
    segs = W.get("RACK_SEGS") or [list(range(len(W["SEGY"])))] * len(W["RACK_CX"])
    geo = W.get("RACK_SEG_GEO") or {}
    for k, cx in enumerate(W["RACK_CX"]):
        fr = W["RACK_FROM"][k]
        for j in segs[k]:
            ov = geo.get("%d:%d" % (k, j)) or {}
            sd = ov.get("sides", W["RACK_SIDES"][k])
            y0 = W["SEGY"][0][0] + (fr - 1) * W["SLOT_PITCH"] if j == 0 else W["SEGY"][j][0]
            y1 = ov.get("y1", W["SEGY"][j][1])
            x0, x1 = cx - (0.665 if "W" in sd else 0), cx + (0.665 if "E" in sd else 0)
            objs.append(dict(name="R%d" % (k + 1), rect=[x0, y0, x1, y1], cls="rack"))
    return objs


def floor_28_1f():
    W = _wms()
    oy = W["WH"]["oy"]
    rooms = []
    for r in W["ROOMS28"]:
        rooms.append(dict(name=r["name"], rects=r["rects"], doors=r.get("doors") or [], walled=r["kind"] == "wall",
                          core=r["kind"] == "core", aisle=r["kind"] == "walk"))
    walls = []
    doors = []
    for r in rooms:
        if r.get("core"):
            continue
        for d in r["doors"]:
            w = math.hypot(d[2] - d[0], d[3] - d[1])
            # 南墙 ESD28.doors 是快速卷帘门，西墙人员门与电池仓南门均向通道外开。
            esd = [list(q) for q in (W.get("ESD28") or {}).get("doors", [])]
            if r["name"] == "电子仓防静电房":
                fast = any(all(abs(a - b) < 0.05 for a, b in zip(d, q)) for q in esd) if esd else (abs(d[1] - d[3]) < 0.02 and d[1] < 30)
            else:
                fast = r["name"] == "成品仓" and w > 1.1
            if r["name"] == "电子仓防静电房" and not fast:
                doors.append(dict(seg=d, type="单开（疏散门）", room=r["name"], out=True))
                continue
            if r["name"] == "电池仓":
                doors.append(dict(seg=d, type="双开甲级防火门（疏散门）", room=r["name"], out=True))
                continue
            doors.append(dict(seg=d, type="快速门" if fast else ("单开" if w < 1.3 else "双开"), room=r["name"]))
    objs = _rack_objs(W)
    for s in W.get("SHELVES28", []):
        objs.append(dict(name=s["code"], rect=s["rect"], cls="rack", full=W["SHELF_TYPES"][s["type"]]["name"]))
    for p in W.get("FLOOR_PALLETS28", []):
        objs.append(dict(name="", rect=p["rect"], cls="equip"))
    for k in W.get("KIT28", []):
        objs.append(dict(name="", rect=k["rect"], cls="equip"))
    ib = W["INBOUND"]
    objs.append(dict(name="入库输送线", rect=[ib["x0"], ib["ly"] - ib["h"] / 2, ib["x1"], ib["ly"] + ib["h"] / 2], cls="equip"))
    for ws in W.get("WORKSTATIONS", []):
        objs.append(dict(name="工作站%d" % ws["id"], rect=[ws["x"] - ws["tableHalf"], ws["shelfLy"] - 0.3, ws["x"] + ws["tableHalf"], ws["shelfLy"] + 0.3], cls="equip"))
    for v in W["VLIFTS"]:
        if v["b"] == "28":
            q = v["rect"]
            objs.append(dict(name=v["name"], rect=[q[0], q[1] - oy, q[2], q[3] - oy], cls="equip"))
    ch = W.get("CHEM28")
    outb = []
    if ch:
        outb.append(dict(name="化学品仓（楼外现有小房）", out=ch["out"], rect=ch["rect"], door=ch["door"]))
    labels = []
    for t, p in ((l[0], l[1]) for l in W["labels"]):
        if "箱位" in t or t in ("入库口", "空箱回流", "机器人充电", "楼上空箱缓存"):
            if t.startswith("货架 "):
                continue
            labels.append((t, p[0], p[1] - oy))
    b = next(x for x in W["buildings"] if x["id"] == "28栋")
    lx0, lx1 = W["LINK28_X"]
    C = W.get("LINK_CONV")
    newdoors = [dict(seg=[lx0, 0.0, lx1, 0.0], name="%s %d（南墙现成窗洞拆到地面）" % ("连廊门洞" if C else "新开 AGV 门洞", round((lx1 - lx0) * 1000)),
                     **({"at": (lx0 + 2.1, -1.0)} if C else {}))]   # 11-23 字放南墙外（门洞里那块是原 AMR 间的房名）
    notes = ["机器人货架（R1–R7）、托盘货架、层板货架按无人仓储系统 layout.ts（%d 箱位）；货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m" % W["SLOT_COUNT"]]
    dims = []
    if C:                                                           # 11-23 连廊双层输送线在 28栋 这一段：南墙门洞 → 原 AMR 间 → 入库输送线西头（顶升移载接入）
        x0, x1 = C["x"] - C["w"] / 2, C["x"] + C["w"] / 2
        objs.append(dict(name="连廊输送线", rect=[x0, 0.0, x1, ib["ly"] - ib["h"] / 2], cls="equip"))
        dims += [(lx0, x0, 0.62, False), (x0, x1, 0.62, False)]
        notes.append("连廊改双层辊道输送线（宽 800，上层满箱进、下层空箱回 26栋）：从南墙门洞直通入库输送线西头；原 AMR 间不再进车，西边留给地牛和人走到北墙检修门")
    return dict(rooms=rooms, walls=walls, doors=doors, objs=objs, segs=[], zlines=[], newdoors=newdoors, labels=labels, cad=False,
                shell=dict(W=b["w"], D=b["d"], t=0.2), outb=outb, notes=notes, n_notes=len(notes), dims=dims, chain=_rack_chain(W),
                xdoors=_xdoors(W.get("XDOOR28"), oy, b["w"], b["d"]))


def _rack_chain(W):
    """南段机器人货架东西向一串尺寸（货架面、巷道宽），放在 ly≈SEGY[0] 中间。"""
    xs = []
    for k, cx in enumerate(W["RACK_CX"]):
        sd = W["RACK_SIDES"][k]
        xs += [cx - (0.665 if "W" in sd else 0), cx + (0.665 if "E" in sd else 0)]
    y = (W["SEGY"][0][0] + W["SEGY"][0][1]) / 2 + 2.0
    return dict(pts=sorted(xs), at=y)


def floor_26_1f():
    """26栋1F 注塑车间。12-02 起按三维页现状：两排背靠背 + 预留机位、百万级洁净区（隔墙 / 货淋 / 风淋 / 更衣 / 吊顶）、
    三台行车、架空管廊和供料主管、AMR 环线（数据都来自 layout.ts → _wms_layout_data.py）。"""
    W = _wms()
    oy = W["B26"]["oy"]
    L = lambda q: [q[0], q[1] - oy, q[2], q[3] - oy]
    T = lambda q: (q[0], q[1] - oy)
    RP = lambda q: [(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])]
    rooms = []
    for r in W["ROOMS26"]:
        rooms.append(dict(name=r["name"], rects=[L(q) for q in r["rects"]], doors=[L(d) for d in r.get("doors", [])],
                          walled=r["kind"] == "wall", core=r["kind"] == "core"))
    # 11-28 东墙边一条朝车间的隔墙 + 保养维修 / 供料区之间的横墙（11-27 加，layout.ts WALL26）：只画墙和门，不写房名、面积、尺寸
    for r in W.get("WALL26", []):
        rooms.append(dict(name=r["name"], rects=[L(q) for q in r["rects"]], doors=[L(d) for d in r.get("doors", [])],
                          walled=True, core=False, wallonly=True))
    fr = W.get("FIRE26")                                                # 12-03 原料暂存间：墙单独画（防火墙层），这里只要房名 + 面积、门往里开
    if fr:
        rooms.append(dict(name=fr["name"], lines=[fr["name"], "（丙类中间仓库）", "S:%.1f㎡" % fr["area"]], rects=[L(fr["rect"])], doors=[L(fr["door"])],
                          walled=False, core=False, fire=True, sub=True))
    objs = []
    for z in W["ZONES26"]:
        if z["kind"] == "reserve":                                  # 12-02 预留机位（按 180T 机身 + 单元留地）：每个机位一个划线框
            for s_ in z["slots"]:
                rooms.append(dict(name="预留机位", lines=["预留机位", "按 180T 留地"], rects=[L(s_)], doors=[], walled=False, aisle=False, sub=True))
            continue
        r = dict(name=z["name"], rects=[L(z["rect"])], doors=[], walled=False, aisle=z["kind"] in ("aisle", "visit", "corridor"),
                 sub=z["kind"] in ("exit", "nc", "mold"), nodim=True)   # 11-21 26栋1F 的通道宽在下面手工标
        if z["name"] == "中央供料区":                                 # 12-03 名字放西边空地，让开供料站、干燥桶
            r["fire"] = bool(fr and fr.get("feedDoor"))                 # 12-03 晚 砌墙了：墙在防火墙层画，不再画划线框
            q = L(z["rect"])
            r["lab"] = [q[0], q[1] + 0.1, q[0] + 1.75, q[3] - 0.1]
        if z["name"] == "卷帘门净空":                                 # 12-02 名字放北半边，让开北头横断面尺寸
            q = L(z["rect"])
            r["lab"] = [q[0], q[3] - 0.95, q[2], q[3]]
        rooms.append(r)
        if z["kind"] == "mold":                                     # 12-02 450T / 350T 共用换模位里的模具车位
            for s_ in z.get("slots", []):
                objs.append(dict(name="模具车", rect=L(s_), cls="equip"))
    doors = []
    for r in rooms:
        if r.get("core") or not r["walled"]:
            continue
        for d in r["doors"]:
            if r.get("wallonly") and any(e["seg"] == d for e in doors):
                continue  # 办公室与防火隔墙共用一个洞口
            w = math.hypot(d[2] - d[0], d[3] - d[1])
            doors.append(dict(seg=d, type="洞口" if w >= 4 else ("卷闸" if w >= 2.5 else ("双开" if w >= 1.2 else "单开")), room=r["name"]))
    if fr:
        doors.append(dict(seg=L(fr["door"]), type="双开", room=fr["name"]))   # 12-03 甲级防火门 2.0 m 双扇，往房间里开
        if fr.get("feedDoor"):                                         # 12-03 晚 供料间砌墙：北墙 2.0 m 甲级防火门
            doors.append(dict(seg=L(fr["feedDoor"]), type="双开", room="中央供料区", out=bool(fr.get("feedDoorOut"))))   # 12-16「往外开门」：往东侧通道开
    body = {}
    for c in W["cells"]:
        xa, xb = sorted((c["wx"], c["wx"] + c["d"] * c["L"]))
        body[c["id"]] = [xa, c["yc"] - oy - c["W"] / 2, xb, c["yc"] - oy + c["W"] / 2]
        objs.append(dict(name="%s %s" % (c["id"], c["kind"]), rect=body[c["id"]], cls="mach", size="%d×%d" % (round(c["W"] * 1000), round(c["L"] * 1000))))
        # 11-21 机台旁的自动化单元：取件输送线（宽 0.56）、装箱位（0.84 × 0.9）、缓存架（0.7 × 0.94），尺寸同 layout_26.check_fire
        uy = c["ly"] - oy
        objs.append(dict(name="", rect=[min(c["c0"], c["ce"]), uy - 0.28, max(c["c0"], c["ce"]), uy + 0.28], cls="unit"))
        objs.append(dict(name="", rect=[c["xb"] - 0.42, uy - 0.45, c["xb"] + 0.42, uy + 0.45], cls="unit"))
        objs.append(dict(name="", rect=[c["xs"] - 0.35, uy - 0.47, c["xs"] + 0.35, uy + 0.47], cls="unit"))
    for r in W["ROOMS26"]:                                          # 11-21 模仓的模具架、模具保养维修的台子 / 柜子
        for q in r.get("racks", []):
            objs.append(dict(name="", rect=L(q), cls="equip"))
        for q in r.get("benches", []):
            objs.append(dict(name="", rect=L(q[:4]), cls="equip"))
    raw = W.get("RAW26") or {}
    for q in raw.get("pallets", []):
        objs.append(dict(name="", rect=L(q), cls="equip"))
    for key, nm in (("shelf", "层板架"), ("dehum", "除湿机"), ("station", "供料站")):
        if raw.get(key):
            objs.append(dict(name=nm, rect=L(raw[key]), cls="equip"))
    for q in raw.get("pumps", []):
        objs.append(dict(name="", rect=L(q), cls="equip"))
    circles = [(x, y - oy, r) for x, y, r in raw.get("dryers", [])]
    d = W.get("DOCK26")
    if d:
        objs.append(dict(name="", rect=L(d["rect"]), cls="equip"))
    plines, texts, dims = [], [], []
    for v in W["VLIFTS"]:
        if v["b"] == "26":
            objs.append(dict(name=v["name"], rect=L(v["rect"]), cls="equip"))
            # 12-03 晚 用户「这里的垂直输送机是给外面仓库的货物送上楼用的」：1F 进箱口 = 井道东面一段辊道台（同三维页 scene.ts），在货梯前通道（非洁净）装箱
            x0, y0, x1, y1 = v["rect"]
            if v.get("inSide") == "E":
                objs.append(dict(name="", rect=L([x1, y0 + 0.25, x1 + 0.7, y1 - 0.25]), cls="equip"))
                texts.append(("进箱口（仓库来货）", x1 + 0.85, y1 - oy - 0.3, 120, "稔田-设备文字"))
    b = next(x for x in W["buildings"] if x["id"] == "26栋")
    lx0, lx1 = W["LINK_X"]
    newdoors = [dict(seg=[lx0, b["d"], lx1, b["d"]], name="连廊门洞 %d" % round((lx1 - lx0) * 1000), at=(lx0 + 0.7, b["d"] - 1.15))]   # 11-21 连廊改输送线：不叫 AGV 门洞了；字放门洞西头里面
    lk = W.get("VLIFT26_LINK")                                         # 12-03 晚「无尘车间方案还需要加上垂直输送机，你自己找合适的位置放」：提升机 + 架高辊道
    if lk:
        objs.append(dict(name="提升机", rect=L(lk["lifter"]), cls="equip"))
        plines.append(("稔田-设备", RP(L(lk["bridge"])), True))
        texts.append(("架高辊道（底下净高 2.0 m）", L(lk["bridge"])[2] + 0.15, (lk["bridge"][1] + lk["bridge"][3]) / 2 - oy, 120, "稔田-设备文字"))
    fire_wins = []                                                      # 12-16 供料间西墙观察窗（FIRE26.win，甲级防火），并进下面的窗清单
    if fr:                                                              # 12-03 原料暂存间：三道防火墙（实心框）、墙和门的文字、开间 / 进深（墙中线）
        for wl in fr["walls"]:
            if wl.get("win") or wl.get("z0", 0) > 0:                                           # 12-16 窗台下 / 窗顶上两截：平面图画窗，不画墙
                continue
            plines.append(("稔田-防火墙", RP(L(wl["rect"])), True))
        win_rooms = fr.get("winRooms") or []                            # 12-17 原材料仓西墙也开了窗：每樘在哪道墙（和 win 一一对应）
        for k, w in enumerate(fr.get("win") or []):
            plines.append(("稔田-玻璃隔断", [(w[0], w[1] - oy), (w[2], w[3] - oy)], False))
            fire_wins.append(dict(seg=[w[0], w[1] - oy, w[2], w[3] - oy], kind="防火观察窗", fire="甲级", sill=fr.get("winSill", 1.0), top=fr.get("winHead", 2.2),   # 12-16 用户「是观察窗，不是普通窗户」。此前 kind 防火窗
                                  where=win_rooms[k] if k < len(win_rooms) else "中央供料区西墙", note="固定式观察窗，开在防火墙上（GB 50016 第 6.1.5 条：不可开启的甲级防火窗）"))
        fq = L(fr["rect"])
        texts.append(("防火墙 ≥3.00h（200 厚砌块，砌到梁底 / 楼板底）", fq[0] + 0.55, (fq[1] + fq[3]) / 2 - 2.6, 140, "稔田-防火墙"))
        texts.append(("甲级防火门 %d 双扇（常开，火灾时自动关闭）" % round(fr["doorW"] * 1000), L(fr["door"])[0] + 0.1, (fr["door"][1] + fr["door"][3]) / 2 - oy - 0.55, 120, "稔田-防火墙"))   # 12-03 晚 门挪到西南角，字跟着门
        if fr.get("feedDoor"):
            texts.append(("供料间：砌墙到楼板底；北墙甲级防火门 %d 双扇（常开，火灾时自动关闭）" % round(fr["feedDoorW"] * 1000), L(fr["feedDoor"])[0] + 0.1, (fr["feedDoor"][1] + fr["feedDoor"][3]) / 2 - oy - 0.55, 120, "稔田-防火墙"))
        dims += [(fq[1], fq[3], fq[0] + 1.25, True), (fq[0], fq[2], fq[1] + 2.75, False)]   # 进深尺寸放在层板架和最南一托之间
    # ---- 11-21 连廊输送线、AMR 对接台、AMR 环线、充电位
    C = W.get("LINK_CONV")
    if C:
        x0, x1 = C["x"] - C["w"] / 2, C["x"] + C["w"] / 2
        yN = b["d"]                                                     # 北墙外皮（输送线从这里出楼进连廊）
        # 在货淋设备的投影范围内中断输送线图示，免得三道线穿过洞口标注。
        cargo = next((c for c in W.get("CARGO26", []) if c.get("z0") and
                      c["rect"][0] < C["x"] < c["rect"][2]), None)
        spans = [(C["y26"] - oy, yN)] if not cargo else [
            (C["y26"] - oy, cargo["rect"][1] - oy), (cargo["rect"][3] - oy, yN)]
        for a, b_ in spans:
            objs.append(dict(name="", rect=[x0, a, x1, b_], cls="equip"))
            plines.append(("稔田-设备", [(C["x"], a + 0.1), (C["x"], b_)], False))
        hi = C.get("hi")
        texts.append(("双层线" + (" 净高%.1fm" % hi["clear"] if hi else ""), x1 + 0.82, C["y26"] - oy + 1.48, 130, "稔田-设备文字"))
        if hi:                                                          # 12-03 架高：26栋 端头一台提升机（另一台在连廊北头，图框外）
            objs.append(dict(name="", rect=[x0 - 0.05, hi["y0"] - oy, x1 + 0.05, hi["y0"] + hi["lift"] - oy], cls="equip"))
            texts.append(("提升机", x1 + 0.85, hi["y0"] - oy + 0.3, 150, "稔田-设备文字"))      # 字放在输送线东边、让开北墙上的柱子
        dk = C["dock"]
        plines.append(("稔田-AMR路线", [(dk["x"] - 0.5, dk["y"] - oy - 0.88), (dk["x"] + 0.5, dk["y"] - oy - 0.88), (dk["x"] + 0.5, dk["y"] - oy + 0.88), (dk["x"] - 0.5, dk["y"] - oy + 0.88)], True))
        plines.append(("稔田-AMR路线", [T(C["j"]), (dk["x"], dk["y"] - oy - 0.88)], False))
        texts.append(("AMR 对接台", dk["x"] - 0.8, dk["y"] - oy - 0.35, 170, "稔田-设备文字"))
        # 门洞里输送线西边留给地牛和人的净宽、输送线宽、输送线伸进车间多长
        dims += [(lx0, x0, b["d"] - 0.62, False), (x0, x1, b["d"] - 0.62, False), (C["y26"] - oy, b["d"] - b.get("t", 0.2), x1 + 0.25, True)]
        zn = next((z["rect"] for z in W["ZONES26"] if z["name"].startswith("北端通道")), None)
        if zn:                                                          # 北端通道进深（原来自动标的位置压在输送线上）
            dims.append((zn[1] - oy, zn[3] - oy, lx0 + 1.85, True))
    loop = W.get("AMR_LOOP") or []
    if loop:
        plines.append(("稔田-AMR路线", [T(p) for p in loop], True))
        if d:                                                           # 垂直输送机对接口的岔道（12-02 晚已拆，DOCK26 = null）
            plines.append(("稔田-AMR路线", [T(loop[-1]), (d["amrX"], d["amrY"] - oy)], False))
        # 12-02 单向箭头：每段中点一个实心三角
        for p, q in zip(loop, loop[1:] + loop[:1]):
            (ax, ay), (bx, by) = T(p), T(q)
            n = math.hypot(bx - ax, by - ay)
            if n < 2.0:
                continue
            ux, uy = (bx - ax) / n, (by - ay) / n
            mx, my = (ax + bx) / 2, (ay + by) / 2
            plines.append(("稔田-AMR路线", [(mx + ux * 0.35, my + uy * 0.35), (mx - ux * 0.2 - uy * 0.18, my - uy * 0.2 + ux * 0.18),
                                            (mx - ux * 0.2 + uy * 0.18, my - uy * 0.2 - ux * 0.18)], True, dict(linetype="CONTINUOUS")))
    bays = [q for q in (W.get("AMR_QUEUE") or []) if q.get("cx") is not None]
    for q in bays:
        y = q["y"] - oy
        plines.append(("稔田-AMR路线", [(q["x"] - 0.825, y - 0.45), (q["x"] + 0.825, y - 0.45), (q["x"] + 0.825, y + 0.45), (q["x"] - 0.825, y + 0.45)], True))
        plines.append(("稔田-AMR路线", [(q["ax"], y), (q["x"] - 0.825, y)], False))
        objs.append(dict(name="", rect=[q["cx"] - 0.07, y - 0.2, q["cx"] + 0.07, y + 0.2], cls="equip"))
    if bays:
        ys = [q["y"] - oy for q in bays]
        bx0, bx1 = bays[0]["x"] - 0.825, bays[0]["x"] + 0.825
        dims += [(min(ys) - 0.45, max(ys) + 0.45, bays[0]["cx"] + 0.25, True), (bx0, bx1, max(ys) + 0.45 + 0.3, False)]

    # ---- 12-02 百万级洁净区：隔墙（带观察窗）、洁净区边界、货淋门 / 风淋室、更衣、封墙、货梯风淋门、送回风口（12-16 不吊顶：送风口明装在梁窝里，图层「稔田-洁净吊顶」改名「稔田-洁净送回风」）
    cl = W.get("CEIL26") or {}
    if cl.get("rects"):
        u = unary_union([sbox(*L(q)) for q in cl["rects"]])
        for g in getattr(u, "geoms", [u]):
            plines.append(("稔田-洁净区", list(g.exterior.coords)[:-1], True))
        for q in cl.get("hepa", []):                                    # 高效送风口 600 × 600（位置、数量待暖通计算）
            from ceiling_layout import injection_outlet
            x, y = injection_outlet(*T(q))
            plines.append(("稔田-洁净送回风", RP([x - 0.3, y - 0.3, x + 0.3, y + 0.3]), True))
            plines.append(("稔田-洁净送回风", [(x - 0.3, y - 0.3), (x + 0.3, y + 0.3)], False))
        for q in cl.get("grilles", []):                                 # 低位回风口（贴墙）
            plines.append(("稔田-洁净送回风", RP(L(q)), True))
        for q in cl.get("colWraps", []):                                # 柱子包回风夹道
            plines.append(("稔田-洁净送回风", RP(L(q)), True))
        texts.append(("百万级洁净区（ISO 9）约 %d ㎡" % round(cl.get("area") or u.area), 9.2, -4.6 - oy, 200, "稔田-洁净区"))
        texts.append(("%s，点划线内" % ("不吊顶，隔墙封到梁底 / 楼板底" if cl.get("none") else "彩钢板吊顶底 %.2f m" % cl["h"]), 8.94, -4.6 - oy, 160, "稔田-洁净区"))
    win_done = False
    wins = list(fire_wins)                                              # 12-16 窗清单（门窗标高、门窗表用）：seg 局部坐标，sill / top m
    for pt in W.get("PART26") or []:
        q = L(pt["rect"])
        if pt.get("h", 4.25) <= 0:                                      # 12-02 夜 h 0 = 穿墙口（连廊输送线，带快速卷帘）：画虚线 + 字，不画墙
            plines.append(("稔田-快速门卷帘", [(q[0], q[1]), (q[2], q[1])], False))
            texts.append(("输送线穿墙口（分段）", (q[0] + q[2]) / 2 - 1.4, q[1] - 0.5, 110, "稔田-设备文字"))
            continue
        if pt.get("z0", 0) > 0.5 and any(c.get("kind") != "person" and
                abs(c["rect"][3] - pt["rect"][1]) < 0.05 and c["rect"][0] <= q[0] < q[2] <= c["rect"][2]
                for c in W.get("CARGO26", [])):
            continue  # 洞顶封板不落地，架高货淋洞下的实体墙仍保留
        plines.append(("稔田-洁净隔墙", RP(q), True))
        along = q[2] - q[0] < q[3] - q[1]
        a0, a1 = (q[1] + oy, q[3] + oy) if along else (q[0], q[2])      # 这段墙沿长边的起止（世界坐标，和 win 同一套）
        for wv in pt.get("win", []):                                    # 观察窗段（沿长边）[起, 止, 窗台?, 窗顶?]，窗台缺省 1.0、窗顶 2.2
            # 12-17 东隔墙 A 门南边 3 樘窗台 0.8（第 3、4 位）。同一道隔墙被门洞断成几段时每段都带全部窗位，按这段的起止裁（同 scene.ts），不在这段上的跳过。
            # 此前不裁：东隔墙、北隔墙每段都把整道墙的窗画一遍、记一遍
            w0, w1 = max(a0, wv[0]), min(a1, wv[1])
            if w1 <= w0 + 0.1:
                continue
            ws_, wt_ = (wv[2] if len(wv) > 2 else 1.0), (wv[3] if len(wv) > 3 else 2.2)
            if along:
                xm = (q[0] + q[2]) / 2
                plines.append(("稔田-玻璃隔断", [(xm, w0 - oy), (xm, w1 - oy)], False))
                wins.append(dict(seg=[xm, w0 - oy, xm, w1 - oy], kind="观察窗", fire="", sill=ws_, top=wt_, where=pt["name"]))
                if not win_done:
                    # 12-17「观察窗要从离地800mm开始，然后窗户要1.8m的竖向高度」：窗台 / 窗顶取这樘窗的（现在都是 0.8 / 2.6）。此前写死「窗台 1.0 m / 窗顶 2.2 m」
                    texts.append(("洁净隔墙（彩钢板到%s）· 观察窗 窗台 %.1f m / 窗顶 %.1f m" % ("梁底 / 楼板底" if cl.get("none") else "吊顶", ws_, wt_), xm + 0.42, (w0 + w1) / 2 - oy - 6.0, 150, "稔田-洁净区"))
                    win_done = True
            else:
                ym = (q[1] + q[3]) / 2
                plines.append(("稔田-玻璃隔断", [(w0, ym), (w1, ym)], False))
                wins.append(dict(seg=[w0, ym, w1, ym], kind="观察窗", fire="", sill=ws_, top=wt_, where=pt["name"]))
    for r in W.get("WALL26") or []:                                     # 12-03 晚「注塑车间的办公室都是要加观察窗」：防火隔墙上的观察窗（win = 墙线上一段 [x0, y, x1, y]）
        ws = r.get("win") or []
        for w in ws:
            plines.append(("稔田-玻璃隔断", [(w[0], w[1] - oy), (w[2], w[3] - oy)], False))
            wins.append(dict(seg=[w[0], w[1] - oy, w[2], w[3] - oy], kind="防火窗", fire="乙级", sill=w[4] if len(w) > 4 else 1.0,
                             top=w[5] if len(w) > 5 else 2.2, where=r.get("name") or "", note="固定式，用原有洞口" if len(w) > 4 else "固定式"))
        # 原洞口信息随防火窗编号标注，不再叠加整段观察窗说明。
    # 12-02 夜 洁净区缩回机台区：北头横隔墙、东侧隔墙各标一处（字放在隔墙外的非洁净区那边）
    pe = [L(p["rect"]) for p in W.get("PART26") or [] if "东" in p["name"] and p.get("h", 0) > 0 and p["rect"][3] - p["rect"][1] > 5]
    if pe:
        q = max(pe, key=lambda r: r[3] - r[1])
        texts.append(("洁净隔墙（东）到%s · 外侧是非洁净区" % ("梁底 / 楼板底" if cl.get("none") else "吊顶"), q[2] + 0.45, (q[1] + q[3]) / 2 + 6.0, 130, "稔田-洁净区"))
    bd = W.get("BAND26")
    if bd:
        q = L(bd["rects"][0])
        texts.append(("北头物流区（非洁净）· 洁净隔墙（北）到%s" % ("梁底 / 楼板底" if cl.get("none") else "吊顶"), 6.0, (q[1] + q[3]) / 2, 130, "稔田-洁净区"))
    for cg in W.get("CARGO26") or []:
        q = L(cg["rect"])
        person = cg.get("kind") == "person"
        op = cg.get("open") or []
        size = ""
        if op:
            o = max(op, key=lambda o: o[1] - o[0])
            size = "门 %d×%d" % (round((o[1] - o[0]) * 1000), round(o[2] * 1000))
        objs.append(dict(name=cg["name"], rect=q, cls="equip", size=size, shower=True))
        if person:
            continue  # 转角设备用两面开口符号，不画作卷帘
        for wl, a0, a1, _h in cg.get("ports") or []:                    # 12-03 门不在一条直线上的货淋室：每樘门画在它那面墙上（W / E 给世界 y，S / N 给 lx）
            seg = [(q[0] if wl == "W" else q[2], a0 - oy), (q[0] if wl == "W" else q[2], a1 - oy)] if wl in "WE" else [(a0, q[1] if wl == "S" else q[3]), (a1, q[1] if wl == "S" else q[3])]
            plines.append(("稔田-快速门卷帘", seg, False))
        if not op and cg.get("ports"):
            pp = max(cg["ports"], key=lambda o: o[2] - o[1])
            objs[-1]["size"] = "门 %d×%d" % (round((pp[2] - pp[1]) * 1000), round(pp[3] * 1000))
        if not cg.get("z0") and cg.get("axis") == "y":
            continue  # 落地货淋两端由 shower_detail 按实际门宽画虚线，不叠加封口实线
        for o in op:                                                    # 两端门：axis y → 门在南北两面（沿 lx），axis x → 门在东西两面（沿 ly）
            for face in ((q[1], q[3]) if cg.get("axis") == "y" else (q[0], q[2])):
                seg = [(o[0], face), (o[1], face)] if cg.get("axis") == "y" else [(face, o[0] - oy), (face, o[1] - oy)]
                plines.append(("稔田-快速门卷帘", seg, False))
        if cg.get("seal"):                                              # 西北卷帘门外那台：门洞里一圈密封
            sx, s0, s1 = cg["seal"][0], cg["seal"][1] - oy, cg["seal"][2] - oy
            plines.append(("稔田-快速门卷帘", [(sx, s0), (sx, s1)], False))
    go = W.get("GOWN26")
    if go:
        # 西南柜位在风淋详图层统一标注，避免重复实体压字。
        for key in ("bench", "sink"):
            if go.get(key):
                objs.append(dict(name="", rect=L(go[key][:4]), cls="furn", type=key))
    for sl in W.get("SEAL26") or []:                                    # 外墙门洞封墙 / 补墙（12-03 晚 起是西北卷帘门洞北端那截，字照数据里的名字写）
        q = L(sl["rect"])
        plines.append(("稔田-新建隔墙", RP(q), True))
        plines.append(("稔田-新建隔墙", [(q[0], q[1]), (q[2], q[3])], False))
        plines.append(("稔田-新建隔墙", [(q[0], q[3]), (q[2], q[1])], False))
        texts.append((sl["name"].split("（")[0], q[2] + 0.35, (q[1] + q[3]) / 2, 170, "稔田-新开门洞", 90))
    lf = W.get("LIFTFAST26")
    if lf:                                                              # 货梯门口快速门（轿厢当风淋室，快速门和轿厢门互锁）
        q = L(lf["rect"])
        plines.append(("稔田-快速门卷帘", [(q[0], q[1]), (q[2], q[1])], False))
        texts.append(("货梯风淋门", (q[0] + q[2]) / 2, q[3] + 1.6, 150, "稔田-设备文字"))
        texts.append(("快速门与轿厢门互锁", (q[0] + q[2]) / 2 - 0.25, q[3] + 1.6, 120, "稔田-设备文字"))
    for ex in W.get("EXIT26") or []:
        q = L(ex["rect"])
        # 12-02 夜 画门扇：push（推杠那面）> 0 = 推杠在 x1 / y1 那面、门往 x0 / y0 那边开；默认往 x1 / y1 那边开。draw_door 往线段法线（左手）那边开
        pp = (ex.get("push") or -1) > 0
        nm = "%s（平时关闭）" % ex["name"] if ex["name"] == "旁通门" else "疏散门（平时关闭）"
        if ex.get("face") == "x":
            doors.append(dict(seg=[q[0], q[1], q[0], q[3]] if pp else [q[2], q[3], q[2], q[1]], type="双开", room=None))
            texts.append((nm, (q[2] + 0.95) if not pp else (q[2] + 1.2), (q[1] + q[3]) / 2, 110, "稔田-设备文字"))
        else:
            doors.append(dict(seg=[q[2], q[1], q[0], q[1]] if pp else [q[0], q[3], q[2], q[3]], type="单开" if q[2] - q[0] < 1.2 else "双开", room=None))
            texts.append((nm, (q[0] + q[2]) / 2 + 0.05, q[3] + 0.35 if pp else q[1] - 0.25, 110, "稔田-设备文字", 90))

    # ---- 12-02 行车：轨道（虚线）、吊钩可达范围（点线框）、行车 3 的独立钢柱
    cr = W.get("CRANE26") or {}
    for c in cr.get("cranes", []):
        if c.get("gantry"):                                             # 12-02 夜 移动龙门架：画停放处的两条腿（底梁）+ 横梁、推得到的范围（点线框）
            pk = c["park"]["y"] - oy
            hb = (c.get("car") or 1.5) / 2
            for x in c["rails"]:
                plines.append(("稔田-行车", RP([x - 0.07, pk - hb, x + 0.07, pk + hb]), True, dict(linetype="CONTINUOUS")))
            plines.append(("稔田-行车", RP([c["rails"][0], pk - 0.15, c["rails"][1], pk + 0.15]), True))
            h0, h1 = c["hookX"]
            plines.append(("稔田-行车", RP([h0, c["travel"][0] - oy, h1, c["travel"][1] - oy]), True, dict(linetype="DOT")))
            texts.append(("移动龙门架 %g t" % c["t"], (c["rails"][0] + c["rails"][1]) / 2 - 0.1, pk - 2.2, 150, "稔田-行车"))
            texts.append(("带脚轮 · 跨 %.2f m · 沿点线框推行" % c["span"], (c["rails"][0] + c["rails"][1]) / 2 - 0.35, pk - 2.2, 110, "稔田-行车"))
            continue
        y0, y1 = c["runway"][0] - oy, c["runway"][1] - oy
        for i, x in enumerate(c["rails"]):
            b0, b1 = [v - oy for v in c["beams"][i]] if c.get("beams") else (y0, y1)   # 12-04 行车 3：东轨轨道梁南头伸到东墙壁柱
            plines.append(("稔田-行车", [(x, b0), (x, b1)], False))
        for y in (y0, y1):                                              # 轨道端头车挡
            plines.append(("稔田-行车", [(c["rails"][0], y), (c["rails"][1], y)], False, dict(linetype="CONTINUOUS")))
        h0, h1 = c["hookX"]
        t0, t1 = c["travel"][0] - oy, c["travel"][1] - oy
        plines.append(("稔田-行车", RP([h0, t0, h1, t1]), True, dict(linetype="DOT")))
        if c.get("posts"):
            pr = c.get("postRails") or [True] * len(c["rails"])            # 12-02 夜 行车 3：西轨钢柱、东轨坐东墙壁柱牛腿
            pm = c.get("postMask") or [[pr[i]] * len(c["brackets"][i]) for i in range(len(c["rails"]))]   # 12-04 逐个支点：钢柱 / 东墙壁柱牛腿
            n_post, n_cor = sum(sum(1 for q in r if q) for r in pm), sum(sum(1 for q in r if not q) for r in pm)
            for i, x in enumerate(c["rails"]):
                for j, y in enumerate(c["brackets"][i]):
                    if pm[i][j]:
                        plines.append(("稔田-行车", RP([x - 0.15, y - oy - 0.15, x + 0.15, y - oy + 0.15]), True, dict(linetype="CONTINUOUS")))
            texts.append(("%s %g t" % (c["name"].split("（")[0], c["t"]), (c["rails"][0] + c["rails"][1]) / 2 - 0.1, 4.55 - oy, 150, "稔田-行车"))
            texts.append(("独立钢柱 %d 根%s" % (n_post, " · 东轨借东墙柱 %d 根（牛腿）" % n_cor if n_cor else " · 柱间支撑"), (c["rails"][0] + c["rails"][1]) / 2 - 0.35, 4.55 - oy, 120, "稔田-行车"))
        else:
            texts.append(("%s %g t · 跨度 %.1f m" % (c["name"], c["t"], c["span"]), (c["rails"][0] + c["rails"][1]) / 2, 15.0 - oy, 170, "稔田-行车", 90))

    # ---- 12-02 架空管廊（两排射台之间）、供料主管、每台机支管
    for ut in raw.get("util", []):
        q = [ut["x"] - ut["w"] / 2, ut["y0"] - oy, ut["x"] + ut["w"] / 2, ut["y1"] - oy]
        plines.append(("稔田-管廊", RP(q), True))
        texts.append(("架空管廊 宽 %d · 底 %.2f m" % (round(ut["w"] * 1000), ut.get("z0", 2.25)), ut["x"], -22.4 - oy, 130, "稔田-管廊"))
    for p in raw.get("pipes", []):
        if math.hypot(p[2] - p[0], p[3] - p[1]) > 0.05:
            plines.append(("稔田-管廊", [T(p[:2]), T(p[2:])], False))
    for p in raw.get("pipesMid", [])[1:]:                               # 第一段是管廊里的主管，和管廊框重合
        if math.hypot(p[2] - p[0], p[3] - p[1]) > 0.05:
            plines.append(("稔田-管廊", [T(p[:2]), T(p[2:])], False))
    if raw.get("pipes"):
        texts.append(("供料主管（离地约 %.1f m）" % raw.get("pipeH", 3.9), 14.2, -25.66 - oy, 130, "稔田-管廊", 90))

    # ---- 尺寸（11-21「要标出来实际的一些尺寸，比如通道、机器间隔」；12-02 按背靠背两排重做）
    import layout_26 as L26
    n_in, s_in = L26.FU0, L26.FU0 - L26.HALL_U                          # 大厅北端（核心筒南墙内皮 ly 45.9）、南端（附房北墙内皮 ly 4.10）
    res = next((z for z in W["ZONES26"] if z["kind"] == "reserve"), None)
    rsl = [L(s_) for s_ in (res["slots"] if res else [])]
    free_mid = {}

    def row_dims(pre, x_foot, x_body):
        """一排两串：x_foot 一串 = 机台连单元占宽 + 人行净宽（预留机位按整块）；x_body 一串 = 机身宽 + 机身到机身。"""
        row = [c for c in W["cells"] if c["id"].startswith(pre)]
        if not row:
            return
        rx0, rx1 = min(body[c["id"]][0] for c in row), max(body[c["id"]][2] for c in row)
        bb, ff = [], []
        for c in row:
            q, uy = body[c["id"]], c["ly"] - oy
            bb.append((q[1], q[3]))
            ff.append((min(q[1], uy - 0.47), max(q[3], uy + 0.47)))
        ff += [(q[1], q[3]) for q in rsl if q[0] < rx1 - 0.1 and q[2] > rx0 + 0.1]
        for blocks, at in ((ff, x_foot), (bb, x_body)):
            pts = sorted({n_in, s_in} | {v for bl in blocks for v in bl})
            for a, b2 in zip(pts, pts[1:]):
                if b2 - a > 0.05:
                    dims.append((a, b2, at, True))
        ff.sort()
        gaps = [(a[1], b2[0]) for a, b2 in zip(ff, ff[1:]) if b2[0] - a[1] > 0.5]
        if gaps:
            free_mid[pre] = (lambda g: (g[0] + g[1]) / 2)(min(gaps, key=lambda g: abs((g[0] + g[1]) / 2 - (n_in + s_in) / 2)))

    _zr = {z["name"]: z["rect"] for z in W["ZONES26"]}   # 12-04 两串尺寸跟着车道走（机台西移 0.2 后东车道 18.36–19.56、西车道东沿 3.45）
    _ez, _wz = _zr.get("东车道（AMR）"), _zr.get("西车道（AMR）")
    row_dims("A", round(_ez[0] + 0.25, 2) if _ez else 18.8, round(_ez[2] - 0.15, 2) if _ez else 19.6)                                            # 东排：东车道里（靠机台一串占宽，外侧一串机身）；12-02 夜 车道收到 1.4 m（18.56–19.96）
    row_dims("B", round(_wz[2] + 0.05, 2) if _wz else 3.7, 0.55)                                             # 中排：靠机台一串在西车道东沿（12-03 此前 lx 2.3，现在那里是物流通道 / 西车道分界），外侧一串贴西墙
    zx = {z["name"]: z["rect"] for z in W["ZONES26"]}
    if "A" in free_mid:
        for nm in ("东车道（AMR）", "东侧通道"):
            if nm in zx:
                dims.append((zx[nm][0], zx[nm][2], free_mid["A"], False))
    if "B" in free_mid:
        for nm in ("人行通道", "物流通道", "西车道（AMR）"):   # 12-03 晚 用户截图「物流通道」→「人行通道」
                             # 12-03 西墙边分成 1.6 m 竖向通道（物流通道）+ 西车道
            if nm in zx:
                dims.append((zx[nm][0], zx[nm][2], free_mid["B"], False))
    for z in W["ZONES26"]:
        if z["name"].startswith("过道"):                                # 北头去东北出口的过道
            dims.append((z["rect"][0], z["rect"][2], (z["rect"][1] + z["rect"][3]) / 2 - oy, False))
    # 横断面一串（北头横通道 ly 43.4）：西墙 → 物流通道 → 中排 → 背靠背间距（管廊）→ 东排 → 东车道 → 东侧通道 → 东墙边功能区 → 东墙
    t = b.get("t", 0.2)
    cut = {t, b["w"] - t}
    for nm in ("人行通道", "物流通道", "西车道（AMR）", "东车道（AMR）", "东侧人行道", "东侧通道"):   # 12-03 晚 用户截图「物流通道」→「人行通道」
   
        if nm in zx:
            cut |= {zx[nm][0], zx[nm][2]}
    for pre in ("A", "B"):
        ends = [c["wx"] for c in W["cells"] if c["id"].startswith(pre)]
        if ends:
            cut.add(ends[0])
    cut = sorted(cut)
    for a, b2 in zip(cut, cut[1:]):
        if b2 - a > 0.05:
            dims.append((a, b2, 9.36 - oy, False))                    # 横断尺寸避开两台货淋
    cells = W["cells"]
    n_e, n_m = sum(1 for c in cells if c["id"].startswith("A")), sum(1 for c in cells if c["id"].startswith("B"))
    n_old = sum(1 for c in cells if c.get("status") == "现有")
    gap = min(c["wx"] for c in cells if c["id"].startswith("A")) - max(c["wx"] for c in cells if c["id"].startswith("B")) if n_e and n_m else 0
    cranes = cr.get("cranes", [])
    rs_n = bool(rsl) and sum((q[1] + q[3]) / 2 for q in rsl) / len(rsl) > (n_in + s_in) / 2   # 12-02 夜 预留机位挪到北头（设备优先往南摆）
    # 12-03 预留位按 180T 实摆（status 未来增量）单独数；两排错位以后「间隔」按最多的那一档（东排 180T 机尾到中排机尾），机身离柱 0.6 m
    n_fut = sum(1 for c in cells if c.get("status") == "未来增量")
    _te = sorted(c["wx"] for c in cells if c["id"].startswith("A"))
    gap = (_te[len(_te) // 2] - max(c["wx"] for c in cells if c["id"].startswith("B"))) if n_e and n_m else 0
    notes = ["注塑机 %d 台（现有 %d、新增 %d%s）两排背靠背：东排 %d、中排 %d，射台相对，两排机尾相距约 %.2f m，架空管廊沿 9 号柱列、在两排机尾之间%s；"
             "机身离柱不小于 0.6 m（取件 / 装箱单元不小于 0.3 m）；西墙边物流通道净宽 1.6 m（从壁柱面量），AMR 走旁边的西车道（%.1f m，侧向取放箱）"
             % (len(cells), n_old, len(cells) - n_old - n_fut, "、清单外加 %d 台（按 180T）" % n_fut if n_fut else "", n_e, n_m, gap,
                "；%s头一块留 %d 个预留机位（按 180T 留地），共 %d 个机位" % ("北" if rs_n else "南", len(rsl), len(cells) + len(rsl)) if rsl else "",
                (_wz[2] - _wz[0]) if _wz else 1.2),
             "每排两串尺寸：靠机台一串是机台连取件 / 装箱单元的占宽和人行净宽，外侧一串是机身宽、机身到机身；北头一串是横断面"]
    if cl.get("rects"):
        # 12-02 夜 洁净区缩回机台区（北头横隔墙、东侧隔墙），按消防和医疗器械洁净室检查要点补门、补辅助间
        notes.append("百万级洁净区（点划线以内，约 %d ㎡，%s）= 机台区 + 东南角充电区；北隔墙（ly 41.7 一条直线，连廊输送线从墙上高位穿墙口进来，输送线货淋门、提升机都在墙里）和东隔墙（lx %.2f；隔墙里 AMR 车道 %.1f m + 人行道 %.1f m，隔墙外东侧通道 1.6 m）做到顶，"
                     "北头物流区、东侧通道、模仓、保养、供料都在洁净区外。西南梯下小间内隔墙连门窗拟拆，不另砌墙设门。柜位、梯下净高和分更待核，转角风淋东进北出，机身贴墙，北门对原洞，不扩洞。楼梯间分隔、原门处置、旁通与独立疏散先由消防设计复核，未定前不拆改。地牛、模具车经西北货淋直通，进料方向见箭头。满载、手柄、操作位、两端互锁和转弯净空须经厂家复核；"
                     "连廊输送线从对接台到连廊北头架高（底下净高 %.1f m，两头提升机）、在洁净隔墙上分段穿墙；西侧装卸口保留开门（12-03 不封）。北、东隔墙各设一樘平开门，通向室外的独立出口和路线仍待核定；风淋室、货淋室和东北卷帘门不计疏散。"
                     "货梯门前非洁净通道深 4.2 m。送 / 回风口为暂定，待暖通计算"
                     % (round(cl.get("area") or 0), "不吊顶（甲方 12-16 定），彩钢板岩棉芯隔墙封到梁底 / 楼板底" if cl.get("none") else "彩钢板岩棉芯吊顶底 %.2f m" % cl["h"], _zr["东侧人行道"][2], _ez[2] - _ez[0], _zr["东侧人行道"][2] - _zr["东侧人行道"][0], (((W.get("LINK_CONV") or {}).get("hi") or {}).get("clear", 2.2))))
    if cranes:
        crs, gts = [c for c in cranes if not c.get("gantry")], [c for c in cranes if c.get("gantry")]   # 12-02 夜 行车 3 改移动龙门架；12-04 改回行车 3（落地钢柱）
        def _how(c):   # 12-04 行车 3：东轨借东墙壁柱（牛腿）、北头和西轨新立钢柱
            if not c.get("posts"):
                return "（柱上加牛腿）"
            pm = c.get("postMask") or [[bool((c.get("postRails") or [True, True])[i])] * len(c["brackets"][i]) for i in range(2)]
            n_post, n_cor = sum(sum(1 for q in r if q) for r in pm), sum(sum(1 for q in r if not q) for r in pm)
            return "（模仓 / 模具保养维修：%s独立钢柱 %d 根%s）" % ("东轨借东墙壁柱 %d 根加牛腿，西轨和东轨北头新立" % n_cor if n_cor else "两条轨道坐", n_post, "，西轨一跨柱间交叉支撑" if c.get("braces") else "")
        notes.append("行车 %d 台（虚线为轨道、点线框为吊钩可达范围）：%s；吨位、轨顶标高为估算，牛腿、钢柱柱脚待行车厂家和结构复核%s"
                     % (len(crs), "，".join("%s %g t%s" % (c["name"].split("（")[0], c["t"], _how(c)) for c in crs),
                        "；模仓 / 模具保养维修用移动式龙门架 %g t（带脚轮、电动葫芦，跨度约 %.2f m，不靠建筑结构）" % (gts[0]["t"], gts[0]["span"]) if gts else ""))
    if fr:
        # 12-04「行车方案」会话指出这段写死 ly 11.02–25.02（12-03 上午的位置），连门位、窗距、「南边供料区不砌墙」都过时 → 按 FIRE26 现状改写、读数据
        # 12-17 品质室并进原材料仓、东外墙进料门取消：说明按现状改（「L 形」「西南角门」「东外墙另开进料门」都过时）
        notes.append("原料暂存间（原材料仓，东南角 ly %.2f–%.2f，约 %.0f ㎡）放原料托盘 %d 托和色母 / 嵌件架，按丙类中间仓库（GB 55037-2022 第 4.2.3 条、GB 50016 第 3.3.6 条）："
                     "防火墙 200 厚砌块、耐火极限 ≥ 3.00 h，地面做基础、砌到主梁底 / 二层楼板底（6.1.1）；北墙 %d 宽双扇甲级防火门通中央供料间，东外墙原窗南端改双扇外开进料门，余窗2280，结构待核；常开的防火门火灾时自动关闭（6.1.5）；"
                     "物流门不直接计作疏散门，另核无须穿过供料间的疏散路径。北边是中央供料间，北墙 %d 宽双扇甲级防火门，朝通道开。三门洞口均为2000×2100，核门把与邻窗间距。"
                     "喷淋、报警按消防设计；做法以消防设计单位为准"
                     % (fr["rect"][1] - oy, fr["rect"][3] - oy, fr["area"], len((W.get("RAW26") or {}).get("pallets", [])), round(fr["doorW"] * 1000), round((fr.get("feedDoorW") or 2.0) * 1000)))
    notes.append("连廊为双层辊道输送线（宽 800），往南穿过北头横隔墙到洁净区里的对接台；AMR %d 台在洁净区内沿环线单向跑（箭头：东车道往南、侧向取放箱，待供应商确认；西车道往北），东南角充电位 %d 个"
                 % (W.get("AMR_COUNT", len(bays)), len(bays)))
    return dict(rooms=rooms, walls=[], doors=doors, objs=objs, segs=[], zlines=[], newdoors=newdoors, labels=[], cad=False,
                shell=dict(W=b["w"], D=b["d"], t=0.2), circles=circles, notes=notes, n_notes=len(notes), plines=plines, texts=texts, dims=dims,
                title_sfx="（注塑车间）", legend=True, notes_w=222, xdoors=_xdoors(W.get("XDOOR26"), oy, b["w"], b["d"]), wins=_dedup_wins(wins))


# 12-04 用户「打垂直提升机的楼板需要体现吗？」「跨楼层的」→「加进图纸」：
# 各层井道（设备框外扩 0.05）四面 100 厚防火隔墙（耐火 ≥ 1.00 h），进出箱口那面画防火卷帘；楼上（26栋 2F / 3F、28栋 2F）在井道里画楼板开洞。
# 设备框：1F 取布局数据 VLIFTS（进箱口 inSide），楼上取 floors_upper 的 equip「垂直输送机」。楼上出箱口朝向是估的（26栋 天车在井道南边取箱 → S；28栋 按 1F 朝东），待设备厂家
SHAFT_PORT_UP = {"26": "S", "28": "E"}


def _vlift_shaft(key, fd):
    b, fl = key[:2], key[3:]
    if fl != "1F" and fl not in (FU.VLIFT_STOPS.get(b) or ()):
        return
    if fl == "1F":
        W = _wms()
        v = next((v for v in W.get("VLIFTS") or [] if v["b"] == b), None)
        if not v:
            return
        oy = W["B26"]["oy"] if b == "26" else W["WH"]["oy"]
        q, port = [v["rect"][0], v["rect"][1] - oy, v["rect"][2], v["rect"][3] - oy], v.get("inSide") or "E"
    else:
        q = next((list(r) for n, r in FU.FLOORS[key].get("equip", []) if n == "垂直输送机"), None)
        if not q:
            return
        port = SHAFT_PORT_UP.get(b, "E")
    i0, t = [q[0] - 0.05, q[1] - 0.05, q[2] + 0.05, q[3] + 0.05], 0.1
    sides = {"W": [i0[0] - t, i0[1] - t, i0[0], i0[3] + t], "E": [i0[2], i0[1] - t, i0[2] + t, i0[3] + t],
             "S": [i0[0], i0[1] - t, i0[2], i0[1]], "N": [i0[0], i0[3], i0[2], i0[3] + t]}
    pl, tx = fd.setdefault("plines", []), fd.setdefault("texts", [])
    for sd, r in sides.items():
        if sd == port:
            if sd in "EW":
                x = i0[2] + t / 2 if sd == "E" else i0[0] - t / 2
                pl.append(("稔田-快速门卷帘", [(x, i0[1]), (x, i0[3])], False))
            else:
                y = i0[1] - t / 2 if sd == "S" else i0[3] + t / 2
                pl.append(("稔田-快速门卷帘", [(i0[0], y), (i0[2], y)], False))
        else:
            pl.append(("稔田-井道隔墙", [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])], True))
    tx.append(("井道防火隔墙 ≥1.00h · 进出箱口防火卷帘", (i0[0] + i0[2]) / 2, i0[1] - 0.45, 110, "稔田-井道隔墙"))
    if fl != "1F":
        fd.setdefault("slabholes", []).append(i0)


def floor_data(key):
    if key == "28栋1F":
        fd = floor_28_1f()
    elif key == "26栋1F":
        fd = floor_26_1f()
    else:
        fd = floor_upper(key)
    _vlift_shaft(key, fd)
    return fd


# ---------------------------------------------------------------- 1F：由房间外框推出隔墙
def walls_from_rooms(fd):
    sh = fd["shell"]
    t = sh.get("t", 0.2)
    band = sbox(-1, -1, sh["W"] + 1, sh["D"] + 1).difference(sbox(t + 0.06, t + 0.06, sh["W"] - t - 0.06, sh["D"] - t - 0.06))
    cores = unary_union([sbox(*q).boundary.buffer(0.08) for r in fd["rooms"] if r.get("core") for q in r["rects"]] or [Polygon()])
    lines = []
    for r in fd["rooms"]:
        if not r["walled"] or r.get("core"):
            continue
        poly = unary_union([sbox(*q) for q in r["rects"]])
        lines.append(poly.boundary)
    if not lines:
        return []
    u = unary_union(lines).difference(band).difference(cores)
    gates = unary_union([LineString([(d[0], d[1]), (d[2], d[3])]).buffer(0.03, cap_style="flat") for r in fd["rooms"] for d in r["doors"]] or [Polygon()])
    u = u.difference(gates)
    out = []
    for g in getattr(u, "geoms", [u]):
        if g.is_empty or g.length < 0.05:
            continue
        cs = list(g.coords)
        for a, b in zip(cs, cs[1:]):
            if math.dist(a, b) > 0.05:
                out.append(dict(seg=(a, b), t=0.12, kind="隔墙"))
    return out


# ---------------------------------------------------------------- 画图
class Sheet:
    def __init__(self, doc, msp, key, src_box, src_ents):
        self.doc, self.msp, self.key = doc, msp, key
        self.xr, self.yb = self._frame_of(src_ents)

    @staticmethod
    def _frame_of(ents):
        boxes = []
        for e in ents:
            if e.dxftype() != "HATCH" or e.dxf.layer != "01-原建筑墙、柱填充":
                continue
            for path in e.paths:
                xs, ys = [], []
                vs = getattr(path, "vertices", None)
                if vs:
                    xs += [v[0] for v in vs]
                    ys += [v[1] for v in vs]
                for ed in getattr(path, "edges", []):
                    for q in ("start", "end"):
                        if hasattr(ed, q):
                            w = getattr(ed, q)
                            xs.append(w[0])
                            ys.append(w[1])
                if xs and 300 <= max(xs) - min(xs) <= 900 and 300 <= max(ys) - min(ys) <= 900:
                    boxes.append((min(xs), min(ys), max(xs), max(ys)))
        assert len(boxes) >= 20, "柱子填充没读到"
        return max(b[2] for b in boxes), min(b[1] for b in boxes)

    def P(self, lx, ly):
        return (self.xr - ly * 1000.0, self.yb + lx * 1000.0)

    def rect_pts(self, q):
        x0, y0, x1, y1 = q
        return [self.P(x0, y0), self.P(x1, y0), self.P(x1, y1), self.P(x0, y1)]

    def srect(self, q):
        """局部矩形 → 图上 (cx, cy, 宽, 高)，宽沿图 X（= 局部 ly）"""
        (ax, ay), (bx, by) = self.P(q[0], q[1]), self.P(q[2], q[3])
        return (ax + bx) / 2, (ay + by) / 2, abs(ax - bx), abs(ay - by)

    def poly(self, pts, layer, closed=True, **kw):
        return self.msp.add_lwpolyline(pts, close=closed, dxfattribs=dict(layer=layer, **kw))

    def text(self, s, x, y, h, layer, rot=0, align=TextEntityAlignment.MIDDLE_CENTER, style="RT_HEI"):
        t = self.msp.add_text(s, height=h, rotation=rot, dxfattribs=dict(layer=layer, style=style, width=0.8))
        t.set_placement((x, y), align=align)
        return t


def text_w(s, h):
    """黑体宽度因子 0.8 的估算长度"""
    return sum(h * (0.8 if ord(c) > 0x2E80 else 0.48) for c in s)


def fit_label(sh, lines, cx, cy, w, h, layer, hmax, hmin=140, rot_ok=True):
    """多行文字放进 w × h（图上 mm），放不下缩字号，再不行竖排（rot 90），仍不行按最小字号硬放。"""
    def size(hh, horiz):
        lw = max(text_w(s, hh) for s in lines)
        lh = hh * 1.5 * len(lines)
        return (lw, lh) if horiz else (lh, lw)
    best = None
    for horiz in ((True, False) if rot_ok else (True,)):
        hh = hmax
        while hh >= hmin:
            a, b = size(hh, horiz)
            if a <= w * 0.92 and b <= h * 0.92:
                break
            hh -= 20
        if hh >= hmin and (best is None or hh > best[0]):
            best = (hh, horiz)
    if best is None:
        best = (hmin, True if w >= h else False)
    hh, horiz = best
    n = len(lines)
    for i, s in enumerate(lines):
        off = (n - 1) / 2 * hh * 1.5 - i * hh * 1.5
        if horiz:
            sh.text(s, cx, cy + off, hh * (1 if i == 0 else 0.8), layer)
        else:
            sh.text(s, cx - off, cy, hh * (1 if i == 0 else 0.8), layer, rot=90)
    return hh


def draw_walls(sh, walls, doors):
    by = defaultdict(list)
    for w in walls:
        (ax, ay), (bx, by_) = w["seg"]
        if math.dist((ax, ay), (bx, by_)) < 0.02:
            continue
        by[w["kind"]].append(LineString([(ax, ay), (bx, by_)]).buffer(
            w["t"] / 2, cap_style=w.get("end", "square"), join_style="mitre"))
    holes = unary_union([LineString([(d["seg"][0], d["seg"][1]), (d["seg"][2], d["seg"][3])]).buffer(0.13, cap_style="flat") for d in doors] or [Polygon()])
    n = 0
    for kind, polys in by.items():
        layer = "稔田-围网隔断" if kind == "围网" else WALL_LAYER.get(kind, "稔田-其它隔断")
        u = unary_union(polys)
        if kind != "围网":
            u = u.difference(holes)
        for g in getattr(u, "geoms", [u]):
            if g.is_empty:
                continue
            for ring in [g.exterior] + list(g.interiors):
                pts = [sh.P(x, y) for x, y in list(ring.coords)[:-1]]
                sh.poly(pts, layer)
                n += 1
    return n


def draw_door(sh, d, rooms):
    x0, y0, x1, y1 = d["seg"]
    w = math.hypot(x1 - x0, y1 - y0)
    if w < 0.3:
        return
    typ = d.get("type") or "单开"
    ux, uy = (x1 - x0) / w, (y1 - y0) / w
    nx, ny = -uy, ux                                      # 法线
    # 往房间里开：房间中心在法线哪一侧
    side = 1
    r = next((r for r in rooms if r["name"] == d.get("room")), None)
    if r:
        c = unary_union([sbox(*q) for q in r["rects"]]).centroid
        if (c.x - (x0 + x1) / 2) * nx + (c.y - (y0 + y1) / 2) * ny < 0:
            side = -1
    if d.get("out"):                                      # 12-16 门往房间外开（供料间北门「往外开门」）
        side = -side
    nx, ny = nx * side, ny * side
    if typ in ("电梯门",) or "敞开" in typ or "洞" in typ:
        return
    if "卷" in typ or "快速" in typ or "帘" in typ:
        sh.poly([sh.P(x0, y0), sh.P(x1, y1)], "稔田-快速门卷帘", closed=False)
        cx, cy = sh.P((x0 + x1) / 2 + nx * 0.35, (y0 + y1) / 2 + ny * 0.35)
        sh.text("快速门" if "快速" in typ else "卷闸门", cx, cy, 160, "稔田-设备文字")
        return
    if "推拉" in typ:
        for k, o in ((0, 0.03), (1, -0.03)):
            a, b = (0, 0.55) if k == 0 else (0.45, 1.0)
            sh.poly([sh.P(x0 + ux * w * a + nx * o, y0 + uy * w * a + ny * o), sh.P(x0 + ux * w * b + nx * o, y0 + uy * w * b + ny * o)], "稔田-门", closed=False)
        return
    leaves = [((x0, y0), (ux, uy), w)] if (typ.startswith("单") or w < 1.2) and "双" not in typ else [((x0, y0), (ux, uy), w / 2), ((x1, y1), (-ux, -uy), w / 2)]
    if d.get("hinge_end") and len(leaves) == 1:
        leaves = [((x1, y1), (-ux, -uy), w)]
    for (hx, hy), (vx, vy), L in leaves:
        tip = (hx + nx * L, hy + ny * L)
        sh.poly([sh.P(hx, hy), sh.P(*tip)], "稔田-门", closed=False)
        a0 = math.degrees(math.atan2(vy, vx)) + 90       # 图上 = 局部 + 90°
        a1 = math.degrees(math.atan2(ny, nx)) + 90
        s, e = (a0, a1) if (a1 - a0) % 360 < 180 else (a1, a0)
        sh.msp.add_arc(sh.P(hx, hy), L * 1000, s, e, dxfattribs=dict(layer="稔田-门"))


# ---------------------------------------------------------------- 12-16 门窗尺寸和标高
# 用户 12-16「全部图纸这些门窗的标高都要标出来」→「门窗的长宽高都要标注出来，而不是只标出高度」「人性化一点」：
# 每樘门、每段窗旁写两行：① 编号 + 宽×高（写明「宽」「高」，mm）；② 标高（m，H = 本层楼地面完成面标高，同建施-22「高度从本层楼地面起算」）。
# 门：门底都是 H±0.000，写「底 H±0.000 顶 H+…」，尺寸同门窗表（door_codes.py）；窗：窗台、窗顶；没有依据的写【待定】（同 height_table：不按惯例补数）。
# 底图（实测图）里原有门窗的高度标注（MTEXT：CH 窗高 / LD 窗台高 / H 门高）换成同样的写法（窗顶 = LD + CH），
# 宽度取装修公司实测图外墙门窗提取（参考资料/装修公司图纸_20261114/外墙门窗提取/<栋>.json，s0–s1 沿外墙）；
# 原有门洞写「原门洞」，和门窗表的设计门洞（12-15 会议统一高 2100）不同的两个都留着（原洞口比 2100 高的要补过梁）。
ELEV_LAYER = "稔田-门窗标高"
ELEV_TBD = "【待定】"
ELEV_NOTE = ("门窗旁标注：第一行编号、宽×高（mm），第二行标高（m，H = 本层楼地面完成面标高 ±0.000；门底均为 H±0.000）；"
             "「原门洞」= 实测原有门洞；实测图没标高度的原有门窗按同层同类取值，放样时实量复核。")
_RE_CHLD = re.compile(r"^\s*CH\s*[:：]\s*(\d+)\s*(?:MM)?\s*\\P\s*LD\s*[:：]\s*(\d+)\s*(?:MM)?\s*$", re.I)
_RE_LD = re.compile(r"^\s*LD\s*[:：]\s*(\d+)\s*(?:MM)?\s*$", re.I)
_RE_H = re.compile(r"^(.*?)\bH\s*[:：]\s*(\d+)\s*MM\s*$", re.I | re.S)


def elev_s(v):
    return ELEV_TBD if v is None else ("H±0.000" if abs(v) < 1e-6 else "H+%.3f" % v)


def door_elev(h_mm, sill=0.0):
    """门洞底 / 顶标高；sill = 洞底离地（m，架高的洞口，如输送线货淋门）。"""
    sill = sill or 0.0
    return "底%s 顶%s" % (elev_s(sill), elev_s(sill + h_mm / 1000.0))


def win_elev(sill, top):
    return "窗台%s 窗顶%s" % (elev_s(sill), elev_s(top))


def wh_s(w, h):
    """宽×高（mm），高没有的写现场定 / 【待定】由调用方给。"""
    return "宽%d×高%s" % (w, h)


_FACADE = {}
TYP_WIN = {"26栋": (1.15, 2.16), "28栋": (1.0, 2.04)}   # 本栋外墙窗典型窗台 / 窗高（实测图 CH / LD 最常见的值，同 make_cad_facade_block）


def base_openings(key):
    """实测图外墙门窗（外墙门窗提取 json）：[dict(kind, mid=(lx, ly), w mm, sill, height, src)]。"""
    b, f = key[:3], key[3:]
    if b not in _FACADE:
        p = os.path.join(ROOT, "参考资料", "装修公司图纸_20261114", "外墙门窗提取", b + ".json")
        try:
            _FACADE[b] = json.load(open(p, encoding="utf-8"))
        except Exception:
            _FACADE[b] = None
    d = _FACADE[b]
    if not d:
        return []
    W_, D_ = d["shell"]["W"], d["shell"]["D"]
    out = []
    for o in d["floors"].get(f, {}).get("openings", []):
        if o.get("s0") is None or o.get("s1") is None:
            continue
        m = (o["s0"] + o["s1"]) / 2
        p = {"S": (m, 0.0), "N": (m, D_), "W": (0.0, m), "E": (W_, m)}.get(o.get("wall"))
        if p:
            out.append(dict(kind=o.get("kind") or "窗", mid=p, w=int(round(abs(o["s1"] - o["s0"]) * 100)) * 10,
                            sill=o.get("sill"), height=o.get("height"), src=re.sub(r"\D+", " ", o.get("src") or "").split(),
                            wall=o.get("wall"), s0=min(o["s0"], o["s1"]), s1=max(o["s0"], o["s1"])))
    # 12-16 甲方「不要有任何待定的，按照我们实际需要的来定」：实测图没标高度的原有门窗给出取值（o["est"] = True，说明里写放样时实量复核）——
    #   窗：同层已标的窗里最常见的窗台 / 窗高（没有就用本栋典型 TYP_WIN），窗顶不超过本层主梁底下 100；只标了 LD 的窗，窗高同样取、同样限；
    #   门：2100（同 12-15 会议门洞高）；28栋1F 仓库的卷帘门洞 4000（甲方 12-16）；楼上吊装口卷帘取 3400（同 26栋2F 实测），不超过主梁底下 300。
    lab = [(o["sill"], o["height"]) for o in out if o["kind"] == "窗" and o.get("sill") is not None and o.get("height")]
    typ = max(set(lab), key=lab.count) if lab else TYP_WIN[b]
    beam = HEIGHTS[key][1] / 1000.0 if key in HEIGHTS else 9.0
    for o in out:
        if o["kind"] == "窗":
            if o.get("sill") is None:
                o["sill"], o["est"] = typ[0], True
            if not o.get("height"):
                o["height"], o["est"] = math.floor(min(typ[1], beam - 0.1 - o["sill"]) * 100 + 1e-6) / 100.0, True
        elif not o.get("height"):
            if o["kind"] == "门":
                o["height"] = 2.1
            elif key == "28栋1F":
                o["height"] = 4.0
            else:
                o["height"] = math.floor(min(3.4, beam - 0.3) * 20 + 1e-6) / 20.0
            o["sill"], o["est"] = 0.0, True
    # 12-16 1F 外墙门洞被补墙（SEAL26）/ 新开门（XDOOR）占掉一段的：宽度按剩下最长的一段（26栋1F 西北卷帘门洞 2800 → 2400 + 补墙 260）
    if f == "1F":
        import make_permit_walls as PW
        for o in out:
            if o["kind"] == "窗":
                continue
            cut = []
            for d in PW.wms_doors(key):
                q = d["rect"]
                if d["wall"] != o["wall"]:
                    continue
                a, b = (q[1], q[3]) if o["wall"] in "WE" else (q[0], q[2])
                cut.append((min(a, b), max(a, b)))
            if not cut:
                continue
            segs = [(o["s0"], o["s1"])]
            for a, b in cut:
                segs = [x for s0, s1 in segs for x in ((s0, min(s1, a)), (max(s0, b), s1)) if x[1] - x[0] > 0.02]
            if not segs:
                o["gone"] = True
                continue
            s0, s1 = max(segs, key=lambda x: x[1] - x[0])
            if abs((s1 - s0) - (o["s1"] - o["s0"])) > 0.03:
                o["w0"] = o["w"]
                o["w"] = int(round((s1 - s0) * 100)) * 10
                m = (s0 + s1) / 2
                o["mid"] = (m, o["mid"][1]) if o["wall"] in "SN" else (o["mid"][0], m)
    return [o for o in out if not o.get("gone")]


def _DC_lifts(key):
    """货梯门（门窗表不列）：这层没有的（1F 货梯门不在布局数据里）用同栋楼上同一井道的。"""
    import door_codes as DC
    DC.all_items()
    lf = DC._CACHE.get("lift", {})
    return lf.get(key) or [q for k, v in lf.items() if k[:3] == key[:3] for q in v]


def _op_w(o):
    """原门洞宽：被补墙 / 新开门占了一段的注明原宽。"""
    return o["w"]


BASE_TAG_LAYER = "稔田-原有门窗标注"     # 12-16 实测图上没标高度的外墙门窗，按实测宽度补的标注


KEEP_ORIG = os.environ.get("RT_KEEP_ORIG") == "1"         # 1 = 原有门窗也照旧标（12-16 下午的做法）


def _keep_op(key, o):
    """不改的原有外墙门窗里仍要标的：28栋1F 仓库卷帘门洞（12-16「仓库的卷帘门洞你就按照4米高度来就好了，因为机器人都3.6m高了」）。"""
    return key == "28栋1F" and o.get("kind") == "卷帘门"


def elev_base(doc, ents):
    """底图（实测图）里原有门窗的高度标注换成「宽×高 + 标高」，各出图脚本存盘前调一次（各图层筛选之后）。→ 各类处理了几处。
    ① 已经改成门窗表里的门 / 窗的（离门窗表的门窗 1.2 m 内）：门窗表那条标注写全了，原状标注去掉（不然平面图上是改之前的数）；
    ② CH / LD 窗标注：配 2 m 内的实测外墙窗（外墙门窗提取 json，同 CH / LD 的优先，2.5 m 内），写「宽×高 / 窗台 / 窗顶」；配不上的（室内窗）写窗高；
       标在门旁的（实测图把楼上同位置窗的 CH / LD 抄到了 28栋1F 的门旁）→「原门洞 宽×高【待定】」；
    ③ H 门高标注：附近有门窗表的门，高度一样的去掉，不一样的写「原门洞高」（宽看门窗表那条）；没有的（货梯门、外墙原有门）配宽度；
    ④ 实测图上没有高度标注的外墙窗 / 门（28栋 西墙、1F 南墙等）：按实测宽度在墙外补一条，高度按 base_openings 的取值（12-16 甲方不要待定）。
    12-16 晚 用户（新建墙体图截图框外墙一排原有窗）「这里的窗户你标出来干什么，我们又不修改这里的窗户啊」→ 不改的原有门窗一律不标：
    ② 的窗标注、③ 里不对应门窗表的原门洞标注都删掉，④ 不再补标；只留 28栋1F 仓库卷帘门洞（甲方定按 4 m 高，要改）和
    「门窗表里的门装在原洞口、原洞口高度不一样」那条原门洞高（要补过梁）。原来改写的这类字还把 MTEXT 宽设成 0，有的 CAD 看图软件会一个字一行竖着排。"""
    import door_codes as DC
    n = defaultdict(int)
    style = "RT_HEI" if "RT_HEI" in doc.styles else None
    msp = doc.modelspace()
    if BASE_TAG_LAYER not in doc.layers:
        doc.layers.add(BASE_TAG_LAYER, color=2, lineweight=13)
    ents = [e for e in ents if e.is_alive]

    def nearest(p, items):
        return min(((math.dist(p, it["mid"]), it) for it in items), key=lambda x: x[0], default=(99.0, None))

    for key, box in SHEET_BOX.items():
        mine = [e for e in ents if (p := anchor(e)) is not None and box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]]
        if not any(e.dxftype() == "HATCH" and e.dxf.layer == "01-原建筑墙、柱填充" for e in mine):
            continue                                                    # 这份图里没有这层
        labs = [e for e in mine if e.dxftype() == "MTEXT" and not e.dxf.layer.startswith(("稔田-", "报建-", "装-", "综-", "消-"))]
        try:
            sh = Sheet(doc, msp, key, box, mine)
        except AssertionError:
            continue
        ops = base_openings(key)
        doors, wins, lifts = DC.floor_items(key), DC.all_wins().get(key, []), _DC_lifts(key)
        matched = set()
        for e in labs:
            t = e.text
            p = to_local(sh, e.dxf.insert.x, e.dxf.insert.y)
            m = _RE_CHLD.match(t) or _RE_LD.match(t)
            if m:
                if min(nearest(p, doors)[0], nearest(p, wins)[0]) < 1.2:
                    e.destroy()
                    n["窗（已改成门窗表里的门窗，原状标注去掉）"] += 1
                    continue
                if not KEEP_ORIG:                                       # 12-16 晚 不改的原有窗 / 门洞不标
                    e.destroy()
                    n["原有窗（不改，标注去掉）"] += 1
                    continue
                nums = list(m.groups())
                c = sorted((math.dist(p, o["mid"]), i, o) for i, o in enumerate(ops))
                wc = [x for x in c if x[2]["kind"] == "窗"]
                pick = next((x for x in wc if x[2]["src"][:len(nums)] == nums and x[0] < 2.5), None) or next((x for x in wc if x[0] < 2.0), None)
                dp = next((x for x in c if x[2]["kind"] != "窗" and x[0] < 2.0), None)
                if dp and (pick is None or dp[0] < pick[0]):
                    matched.add(dp[1])
                    hh = int(round(dp[2]["height"] * 1000))
                    new, k = "原门洞 %s\\P顶%s" % (wh_s(dp[2]["w"], hh), elev_s(hh / 1000.0)), "门旁误标的窗标注 → 原门洞"
                else:
                    if pick:
                        matched.add(pick[1])
                    if len(nums) == 2:
                        ch, ld = int(nums[0]), int(nums[1])
                        new = "%s\\P窗台%s\\P窗顶%s" % (wh_s(pick[2]["w"], ch) if pick else "窗高%d" % ch, elev_s(ld / 1000.0), elev_s((ld + ch) / 1000.0))
                    else:
                        ld = int(nums[0])
                        beam = HEIGHTS[key][1] / 1000.0 if key in HEIGHTS else 9.0
                        hw = pick[2]["height"] if pick else math.floor(min(TYP_WIN[key[:3]][1], beam - 0.1 - ld / 1000.0) * 100 + 1e-6) / 100.0
                        hh = int(round(hw * 1000))
                        new = "%s\\P窗台%s\\P窗顶%s" % (wh_s(pick[2]["w"], hh) if pick else "窗高%d" % hh, elev_s(ld / 1000.0), elev_s(ld / 1000.0 + hw))
                    k = "窗（宽度配上）" if pick else "窗（室内窗，没有宽度数据）"
            else:
                m = _RE_H.match(t)
                if not m or "贴砖" in m.group(1) or "墙面" in m.group(1):
                    continue
                h = int(m.group(2))
                # 26 栋三层茶水间与卫生间之间为实墙。实测图上原洞口的字不能移借给男卫洞口。
                if (key == "26栋3F" and not KEEP_ORIG and h == 2200
                        and 18.08 < p[0] < 18.60 and 46.45 < p[1] < 47.55):
                    e.destroy()
                    n["茶水间原洞封堵"] += 1
                    continue
                pre = re.sub(r"\\P", "", m.group(1)).strip()
                dd, dn = nearest(p, doors)
                fo = sorted((math.dist(p, o["mid"]), i, o) for i, o in enumerate(ops) if o["kind"] != "窗")
                fo = fo[0] if fo and fo[0][0] < 3.0 else None
                dl, ln = nearest(p, lifts)
                if dn is not None and dd < 2.0 and (fo is None or dd <= fo[0]) and dd <= dl:   # 离门窗表里的门最近：它的标注已写宽×高和标高
                    if dn["h"] and abs(dn["h"] - h) <= 20:
                        e.destroy()
                        n["门（同门窗表，去掉）"] += 1
                        continue
                    new, k = "%s原门洞高%d" % (pre, h), "原有门洞（高度和门窗表不同，留实测高）"
                else:
                    if not KEEP_ORIG and not (fo is not None and _keep_op(key, fo[2])):   # 12-16 晚 不改的原有门洞不标（28栋1F 卷帘门洞按 4 m 要改，留着）
                        e.destroy()
                        n["原有门洞（不改，标注去掉）"] += 1
                        continue
                    w, w0 = None, None
                    if ln is not None and dl < 2.0 and (fo is None or dl <= fo[0]):
                        w = ln["w"]                                     # 货梯门
                    elif fo is not None:
                        w, w0 = fo[2]["w"], fo[2].get("w0")
                        matched.add(fo[1])
                    new = "%s原门洞 %s%s\\P顶%s" % (pre, wh_s(w, h) if w else "高%d" % h, "\\P（原宽%d，补墙和新开门占去一段）" % w0 if w0 else "", elev_s(h / 1000.0))
                    k = "原有门洞（宽度配上）" if w else "原有门洞（只有高度）"
            e.text = new
            if style:
                e.dxf.style = style
            e.dxf.width = 0                                             # 原图 MTEXT 框宽 125（比字窄）：遇空格就折行；0 = 不自动折行，行只按 \P 分
            n_old, n_new = t.count("\\P") + 1, new.count("\\P") + 1
            e.dxf.char_height = min(260.0, e.dxf.char_height * n_old / n_new)   # 行数变多就按比例缩字高，整块字不比原来高（原来两行 358 → 三行 239），不往下压到窗线
            n[k] += 1
        # ④ 补标：实测图上没有高度标注的外墙门窗
        shell = (_FACADE.get(key[:3]) or {}).get("shell") or {}
        W_, D_ = shell.get("W", 27.05), shell.get("D", 50.07)
        for i, o in enumerate(ops):
            if i in matched:
                continue
            if not KEEP_ORIG and not _keep_op(key, o):
                continue                                                # 12-16 晚 不改的原有门窗不补标
            if min(nearest(o["mid"], doors)[0], nearest(o["mid"], wins)[0]) < 1.5:
                continue                                                # 已改成门窗表里的门窗（连廊门洞、外墙新开门…），门窗表那条写了
            mx, my = o["mid"]
            if my < 0.5:
                pts, rot = [(mx, -0.55), (mx, -0.9)], 90
            elif my > D_ - 0.5:
                pts, rot = [(mx, D_ + 0.55), (mx, D_ + 0.9)], 90
            elif mx < 0.5:
                pts, rot = [(-0.55, my), (-0.9, my)], 0
            else:
                pts, rot = [(W_ + 0.55, my), (W_ + 0.9, my)], 0
            hh = int(round(o["height"] * 1000))
            if o["kind"] == "窗":
                lines = [wh_s(o["w"], hh), win_elev(o["sill"], o["sill"] + o["height"])]
            else:
                lines = ["原门洞 " + wh_s(o["w"], hh) + ("（原宽%d，补墙和新开门占去一段）" % o["w0"] if o.get("w0") else ""), "顶" + elev_s(o["height"])]
            for txt, (x, y), h in zip(lines, pts, (200, 180)):
                tx, ty = sh.P(x, y)
                sh.text(txt, tx, ty, h, BASE_TAG_LAYER, rot=rot)
            n["补标的外墙%s（实测图上没标高度）" % ("窗" if o["kind"] == "窗" else "门")] += 1
    return dict(n)


def _tw_pdf(s, h):
    """出 PDF 时字的实际长度（黑体、宽度因子 0.8 渲出来，一个汉字 / 全角符号约 1.12 h，半角约 0.6 h；同 rt_sheets.tw）。
    text_w 按 0.8 h / 0.48 h 估，偏短约三成，避让时会漏掉长字（12-16 楼梯门标注压到「行车 2（中排）…」）。"""
    return sum(h * (1.12 if ord(c) > 0x7F else 0.6) for c in s)


def _text_boxes_local(sh, key):
    """这张图上已有的字（底图 MTEXT、本方案 TEXT）占的框，局部坐标 → [shapely box]。底图里会换成标高写法的 CH / LD / H 标注按换完的三行估。"""
    box = SHEET_BOX[key]
    out = []
    for e in sh.msp:
        t = e.dxftype()
        if t not in ("TEXT", "MTEXT", "DIMENSION") or not e.is_alive:
            continue
        p = anchor(e)
        if p is None or not (box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]):
            continue
        if t == "DIMENSION":                                        # 尺寸数字（12-16：标注压到房间尺寸「2950」）
            try:
                c = e.dxf.text_midpoint
                L = _tw_pdf(str(int(round(e.get_measurement()))), 200.0) + 120
            except Exception:
                continue
            vert = abs((e.dxf.get("angle", 0) or 0) % 180 - 90) < 1
            hw, hh = (130, L / 2) if vert else (L / 2, 130)
            x0, y0, x1, y1 = c[0] - hw, c[1] - hh, c[0] + hw, c[1] + hh
        elif t == "TEXT":
            h = e.dxf.height
            L = _tw_pdf(e.dxf.text, h)
            p = e.dxf.align_point if e.dxf.hasattr("align_point") else e.dxf.insert
            cx, cy = p[0], p[1]
            vert = abs((e.dxf.rotation or 0) % 180 - 90) < 1
            hw, hh = (h / 2, L / 2) if vert else (L / 2, h / 2)
            x0, y0, x1, y1 = cx - hw, cy - hh, cx + hw, cy + hh
        else:
            raw = e.text
            if _RE_CHLD.match(raw) or _RE_LD.match(raw) or (_RE_H.match(raw) and "贴砖" not in raw):
                h, lines = 260.0, ["宽0000×高0000", "窗台H+0.000", "窗顶H+0.000"]
            else:
                h, lines = e.dxf.char_height, raw.split("\\P")
            W_ = max(_tw_pdf(ln, h) for ln in lines) * 1.15
            H_ = len(lines) * h * 1.4
            ap = e.dxf.get("attachment_point", 1)
            col, row = (ap - 1) % 3, (ap - 1) // 3
            x0 = e.dxf.insert[0] - W_ * (0, 0.5, 1)[col]
            ytop = e.dxf.insert[1] + H_ * (0, 0.5, 1)[row]
            x1, y0, y1 = x0 + W_, ytop - H_, ytop
        (ax, ay), (bx, by) = to_local(sh, x0, y0), to_local(sh, x1, y1)
        out.append(sbox(min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)))
    return out


def aging_openings(rooms):
    """从最终房间取门段。26 栋三层套用 28 栋二层后，原始 XFMR26 坐标已不适用。"""
    return {tuple(seg): r for r in rooms if r["name"] in ("带电池半成品间", "老化房变压房")
            for seg in r["doors"] if abs(seg[1] - seg[3]) < 0.001
            and abs(seg[1] - r["rects"][0][1]) < 0.001}


def aging_pair_tag(sh, rooms, items, layer):
    """老化房内两樘同规格南门共用一个标注。任一规格不同时，回退到逐樘标注。"""
    openings = aging_openings(rooms)
    pair = sorted((it for it in items if tuple(it["seg"]) in openings), key=lambda d: d["mid"])
    fields = ("code", "kind", "fire", "w", "h", "sill", "out")
    if len(openings) != 2 or len(pair) != 2 or any(pair[0].get(k) != pair[1].get(k) for k in fields):
        return set()
    it, other = pair
    room = openings[tuple(it["seg"])]
    x0, y0, _, y1 = room["rects"][0]
    if (room["name"] != "带电池半成品间" or openings[tuple(other["seg"])]["name"] != "老化房变压房"
            or abs(other["mid"][1] - y0) > 0.001):
        return set()
    # 文字放在半成品间内，避开沿东、南墙的房间尺寸。两支箭头各指洞口中点。
    y = (y0 + y1) / 2 + 0.26
    for text, offset, height in [
            (it["code"] + "  2樘同", 1.06, 195),
            ("洞口" + wh_s(it["w"], it["h"]), 0.76, 210),
            (door_elev(it["h"], it.get("sill")), 0.46, 165)]:
        sh.text(text, *sh.P(x0 + offset, y), height, layer)
    sh.poly([sh.P(x0 + 0.76, y0 + 0.78), sh.P(x0 + 0.76, y0 + 0.30),
             sh.P(other["mid"][0], y0 + 0.30)], layer, closed=False)
    for door in pair:
        mx, my = door["mid"]
        sh.poly([sh.P(mx, my + 0.30), sh.P(mx, my)], layer, closed=False)
        sh.poly([sh.P(mx - 0.055, my + 0.13), sh.P(mx, my), sh.P(mx + 0.055, my + 0.13)], layer, closed=False)
    return set(openings)


def battery_clear_band(hinge_y):
    """两门外开处的 2 m 控制带。人员门轴外留 250 mm，含门厚和五金。"""
    return hinge_y + 0.25, hinge_y + 2.25


def battery_passage_axis(hinge_y):
    """净通道中线从备料区接到防静电房墙面，在两樘门前完成转折。"""
    lo, hi = battery_clear_band(hinge_y)
    mid = (lo + hi) / 2
    return LineString([(12.90, 41.60), (15.90, 41.60), (17.20, mid), (20.03, mid)])


def battery_gap(items):
    """C 方案 90° 全开时，电池仓东扇端点到防静电房门扇线的横断面。未扣门厚和五金。"""
    battery = next((i for i in items if i["room"] == "电池仓" and i.get("out") and i["kind"] == "双扇平开门"), None)
    esd = next((i for i in items if i["room"] == "电子仓防静电房" and i.get("out") and i["kind"] == "单扇平开门"), None)
    if battery and esd:
        x0, y0, x1, _ = battery["seg"]
        x, y, _, end = esd["seg"]  # 西墙南侧铰链
        tip = x - (end - y)
        if tip <= x1 <= x:
            return (x1, y0 - (x1 - x0) / 2), (tip, y)


def corner_door_tags(sh, rooms, items, layer):
    """转角相邻门分别引到空白处，给门弧和连续尺寸留出位置。偏移按楼层局部坐标（米）。"""
    openings = {r["name"]: {tuple(s) for s in r["doors"]} for r in rooms
                if r["name"] in ("包装车间", "电梯厅", "治具房", "电池仓", "电子仓防静电房")}
    pack = openings.get("包装车间", set())
    tagged = set()
    for it in items:
        seg = tuple(it["seg"])
        if seg in pack and seg in openings.get("电梯厅", ()):
            dx, dy = 0.94, -3.0
        elif seg in pack and seg in openings.get("治具房", ()):
            dx, dy = 0, 1.75
        elif seg in openings.get("电池仓", ()):
            dx, dy = 1.65, 2.75
        elif seg in openings.get("电子仓防静电房", ()) and abs(seg[0] - seg[2]) < 0.01:
            dx, dy = -0.58, -2.05
        else:
            continue
        mx, my = it["mid"]
        x, y = mx + dx, my + dy
        for text, offset, height in [(it["code"], 0.28, 205), (wh_s(it["w"], it["h"]), 0, 185),
                                     (door_elev(it["h"], it.get("sill")), -0.27, 155)]:
            sh.text(text, *sh.P(x + offset, y), height, layer)
        # 在门洞中线处转折，避开旁边的尺寸文字。
        tip = sh.P(mx, my)
        start = sh.P(x, y - math.copysign(0.93, dy))
        if seg in openings.get("电池仓", ()):
            sh.text("甲级双扇  向通道开", *sh.P(x - 0.54, y), 139, layer)
        if seg in openings.get("电子仓防静电房", ()):
            sh.text("单扇外开  等级待核", *sh.P(x - 0.54, y), 139, layer)
            # 引线从房间内侧接门洞，绕开开门弧和通道复核尺寸。
            sh.poly([start, sh.P(x, seg[1] - 0.28), sh.P(mx + 0.23, seg[1] - 0.28),
                     sh.P(mx + 0.23, my), tip], layer, closed=False)
            ux, uy = 1, 0
        elif dx:
            # 电池仓引线稍偏向仓内，避开与门洞平行的尺寸线。
            jog = 0.24 if abs(seg[1] - seg[3]) < 0.01 else 0
            sh.poly([start, sh.P(x, my + jog), tip], layer, closed=False)
            length = math.hypot(dx, jog)
            ux, uy = dx / length, jog / length
        else:
            sh.poly([start, tip], layer, closed=False)
            ux, uy = 0, math.copysign(1, dy)
        sh.poly([sh.P(mx + 0.12 * ux - 0.05 * uy, my + 0.12 * uy + 0.05 * ux), tip,
                 sh.P(mx + 0.12 * ux + 0.05 * uy, my + 0.12 * uy - 0.05 * ux)], layer, closed=False)
        tagged.add(seg)
    gap = battery_gap(items)
    if gap:
        (_, by), (ex, ey) = gap
        at = ex - 0.10
        for x, y in gap:
            sh.poly([sh.P(x, y), sh.P(at - 0.06, y)], layer, closed=False)
            sh.poly([sh.P(at - 0.05, y + 0.05), sh.P(at + 0.05, y - 0.05)], layer, closed=False)
        sh.poly([sh.P(at, by), sh.P(at, ey)], layer, closed=False)
        sh.text("扇间%d" % round((by - ey) * 1000), *sh.P(at - 0.16, (by + ey) / 2), 150, layer)
        aisle = next(r["rects"][0] for r in rooms if r["name"] == "电池仓通道")
        esd = next(r["rects"][0] for r in rooms if r["name"] == "电子仓防静电房")
        recess = round((aisle[3] - esd[3]) * 1000)
        if recess > 0:
            # 轴线退距与全开通行带分开标注。虚线为净空控制边，不是新墙。
            sh.text("内退%d" % recess, *sh.P(esd[0] + 0.38, (esd[3] + aisle[3]) / 2), 145, layer)
            low, high = battery_clear_band(ey)
            axis = battery_passage_axis(ey)
            for side in ("left", "right"):
                edge = axis.parallel_offset((high - low) / 2, side, join_style="mitre")
                # 图纸的线型比例各不相同，统一按 120 mm 线段和 100 mm 间隔画控制线。
                for j in range(math.ceil(edge.length / 0.22)):
                    sh.poly([sh.P(*edge.interpolate(j * 0.22 + t).coords[0]) for t in (0, 0.12)], layer, closed=False)
            pos = aisle[0] + 1.58
            for y in (low, high):
                sh.poly([sh.P(pos - 0.06, y + 0.06), sh.P(pos + 0.06, y - 0.06)], layer, closed=False)
            sh.poly([sh.P(pos, low), sh.P(pos, high)], layer, closed=False)
            sh.text("全开净宽≥2000", *sh.P(pos - 0.18, (low + high) / 2), 168, layer)
    return tagged


def stair_shower(key, W):
    """匹配实际占用楼梯墙洞的转角设备。保留洞口原坐标，不把设备门当建筑门。"""
    if key != "26栋1F":
        return None
    oy = W["B26"]["oy"]
    for c in W.get("CARGO26", []):
        if c.get("kind") != "person":
            continue
        x0, y0, x1, y1 = c["rect"]
        ports = {s: (a - oy, b - oy, h) if s in "EW" else (a, b, h)
                 for s, a, b, h in c["ports"]}
        if not {"E", "N"} <= ports.keys():
            continue
        a, b, _ = ports["N"]
        for room in W["ROOMS26"]:
            if room["kind"] != "core" or "楼梯" not in room["name"]:
                continue
            for l, y, r, v in room.get("doors") or []:
                if min(l, r) <= a < b <= max(l, r) and max(abs(y - y1), abs(v - y1)) < 0.15:
                    return dict(seg=[l, y - oy, r, v - oy], rect=[x0, y0 - oy, x1, y1 - oy],
                                ports=ports, height=c["H"], width=round(abs(l - r) * 1000))


def shower_wall_cuts(key, doors):
    # 上层风淋两端的 790 设备门只画门扇。墙体留洞按整机宽，不能让墙线的方端各侵入 50。
    import door_codes as DC
    return doors + [dict(seg=[x0, y1, x1, y1]) for x0, y0, x1, y1 in DC._showers(key)]


SHOWER_FILL = "稔田-风淋货淋底色"
SHOWER_MARK = "稔田-风淋货淋标识"


def shower_footprint(sh, q, cargo=False):
    """设备外轮廓的平面投影。填色可整层关闭，文字、洞口、门扇和墙线始终单独保留。"""
    if ("消防-疏散指示" in sh.doc.layers or os.environ.get("RT_PW_KIND") == "demo" or
            os.environ.get("RT_FS_KIND") not in (None, "dim", "floor")):
        return
    if SHOWER_FILL not in sh.doc.layers:
        sh.doc.layers.add(SHOWER_FILL, color=8)
    h = sh.msp.add_hatch(dxfattribs={"layer": SHOWER_FILL})
    h.set_solid_fill(rgb=(255, 211, 151) if cargo else (149, 226, 225))
    h.transparency = 0.48
    h.paths.add_polyline_path(sh.rect_pts(q), is_closed=True)
    order = dict(sh.msp.get_redraw_order())
    order[h.dxf.handle] = "1"
    sh.msp.set_redraw_order(order)


def shower_detail(sh, key, items):
    """在建施新墙、平面和门窗表中区分人员风淋、原洞和相邻平开门。"""
    layer = SHOWER_MARK
    if layer not in sh.doc.layers:
        sh.doc.layers.add(layer, color=7, lineweight=25)
    import door_codes as DC
    used = set()

    def label(x, y, s, h=145, rot=0):
        sh.text(s, *sh.P(x, y), h, layer, rot=rot)

    def line(*pts):
        sh.poly([sh.P(*p) for p in pts], layer, closed=False, lineweight=40)

    if key == "26栋1F":
        W = _wms()
        for c in W.get("CARGO26", []):
            if c.get("kind") == "person" or c.get("axis") != "y":
                continue
            x0, a, x1, b = c["rect"]
            y0, y1 = a - W["B26"]["oy"], b - W["B26"]["oy"]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            it = next((i for i in items if i["kind"] == "货淋室" and
                       x0 <= i["mid"][0] <= x1 and y0 - 0.1 <= i["mid"][1] <= y1 + 0.1), None)
            if not it:
                continue
            shower_footprint(sh, (x0, y0, x1, y1), cargo=True)
            a, b, h = max(c["open"], key=lambda p: p[1] - p[0])
            if it["sill"]:
                sh.poly(sh.rect_pts((x0, y0, x1, y1)), layer, lineweight=40)
                for y, sign in ((y0, 1), (y1, -1)):
                    line((a, y + sign * 0.065), (b, y + sign * 0.065))
                label(cx + 0.41, cy, "架高货淋", 155)
                label(cx + 0.15, cy, it["code"], 140)
                label(cx - 0.12, cy, "洞" + it["size"], 127)
                label(cx - 0.40, cy, "底H+%.3f" % it["sill"], 126)
            else:
                # 图左为北。实线只画两侧机箱和门边，虚线表示互锁门帘，箭头表示进料。
                for x, jamb in ((x0, a), (x1, b)):
                    line((jamb, y1), (x, y1), (x, y0), (jamb, y0))
                for y in (y0, y1):
                    for j in range(10):
                        u = a + j * (b - a) / 10
                        sh.poly([sh.P(u, y), sh.P(u + 0.055 * (b - a), y)], layer,
                                closed=False, lineweight=20)
                mid = (a + b) / 2
                tip = y0 - 0.045
                line((mid, y1 + 0.22), (mid, tip))
                line((mid + 0.10, tip + 0.16), (mid, tip), (mid - 0.10, tip + 0.16))
                label(cx + 0.96, cy, "模具货淋 " + it["code"], 160)
                label(cx + 0.63, cy + 0.34, "进深%d" % round((y1 - y0) * 1000), 145)
                label(cx + 0.32, cy + 0.34, "两端互锁", 140)
                label(cx - 0.32, cy, "洞宽%d 高%d" % (it["w"], it["h"]), 145)
                label(cx - 0.63, cy, "门宽%d 高%d" % (round((b - a) * 1000), round(h * 1000)), 145)
                label(cx - 0.82, cy + 0.29, "底H±0.000", 115)
            used.add(tuple(it["seg"]))
    for x0, y0, x1, y1 in DC._showers(key):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for it in items:
            x, y = it["mid"]
            if it["kind"] == "风淋室" and abs(x - cx) < 0.1 and y0 <= y <= y1:
                shower_footprint(sh, (x0, y0, x1, y1))
                line((x0, y0), (x0, y1))
                line((x1, y0), (x1, y1))
                label(cx + 0.44, cy, it["code"] + " 风淋", 137)
                label(cx + 0.15, cy, "占地%d×%d" % (round((x1-x0)*1000), round((y1-y0)*1000)), 132)
                label(cx - 0.14, cy, "门净高≥%d" % DC.SHOWER_CLEAR, 132)
                label(cx - 0.43, cy, "拟留洞" + it["size"], 128)
            elif it["room"] == "更衣区" and abs(y - y1) < 0.15 and 0 < x0 - x < 1.3:
                label(x + 0.27, cy - 0.52, it["code"], 145)
                label(x, cy - 0.52, it["size"], 136)
                label(x - 0.27, cy - 0.52, "顶H+%.3f" % (it["h"] / 1000), 120)
            elif it["fire"] and abs(x - x0 + 2.5) < 0.5 and 1.9 < y < 2.5:
                label(x + 1.39, 1.94, it["code"] + "  " + it["size"], 145)
                label(x + 1.10, 1.94, "顶H+%.3f" % (it["h"] / 1000), 125)
            else:
                continue
            used.add(tuple(it["seg"]))
    sw = stair_shower(key, _wms())
    if not sw:
        return used
    x0, y0, x1, y1 = sw["rect"]
    shower_footprint(sh, sw["rect"])
    left = min(sw["seg"][0], sw["seg"][2])
    if left < x0:
        line((left, y1), (x0, y1))  # 原洞至机身的收口
    ea, eb, eh = sw["ports"]["E"]
    na, nb, nh = sw["ports"]["N"]
    line((na, y1), (x0, y1), (x0, y0), (x1, y0), (x1, ea))
    line((x1, eb), (x1, y1), (nb, y1))
    # 门帘用短虚线，东侧进、北侧出。保留原墙洞，设备接入需复核。
    for a, b in [((x1, ea), (x1, eb)), ((na, y1), (nb, y1))]:
        for j in range(4):
            sh.poly([sh.P(*(v + (u - v) * k / 4 for v, u in zip(a, b)))
                     for k in (j, j + 0.55)], layer, closed=False, lineweight=20)
    # 机身与原墙内皮相接。设备门、原墙洞及外形分别表达。
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    label(cx + 0.43, cy, "人员风淋  FLS-SW", 146)
    label(cx + 0.14, cy, "占地%d×%d" % (round((x1-x0)*1000), round((y1-y0)*1000)), 145)
    label(cx - 0.16, cy, "东进  北出", 140)
    label(cx - 0.44, cy, "两门互锁", 125)
    label(cx + 0.33, y1 + 0.85, "出口留空", 150)
    label(cx + 0.04, y1 + 0.85, "1600×1600", 135)
    label(cx - 0.23, y1 + 0.85, "非疏散口", 120)
    # 图上方是第二跑投影。柜体只画家具轮廓，标注放在踏步线之外。
    W = _wms()
    for a, b, c, d, height in W["GOWN26"]["lockers"]:
        b, d = b - W["B26"]["oy"], d - W["B26"]["oy"]
        sh.poly(sh.rect_pts((a, b, c, d)), layer, lineweight=25)
        for j in range(1, round((c - a) / 0.4)):
            x = a + j * 0.4
            sh.poly([sh.P(x, b), sh.P(x, d)], layer, closed=False, lineweight=13)
        label(a + 0.67, b - 0.55, "拟设更衣柜", 145)
        label(a + 0.39, b - 0.55, "%d×%d" % (round((c - a) * 1000), round((d - b) * 1000)), 130)
        label(a + 0.12, b - 0.55, "高%d" % round(height * 1000), 125)
    label(3.49, 1.20, "梯下小间拟拆", 137)
    label(3.17, 1.20, "净高及消防待核", 125)
    if "消防-疏散指示" not in sh.doc.layers:
        sizes = [(round((b-a)*1000), round(h*1000)) for a, b, h in [(ea, eb, eh), (na, nb, nh)]]
        if sizes[0] == sizes[1]:
            label(1.90, 1.10, "东、北门净尺寸", 137)
            label(1.60, 1.10, "%d×%d" % sizes[0], 154)
        else:
            for x, side, dims in zip((1.90, 1.60), ("东", "北"), sizes):
                label(x, 1.10, side + "门净%d×%d" % dims, 130)
        label(1.23, 1.10, "原洞约%d×2100" % sw["width"], 125)
        label(0.95, 1.10, "安装前复测", 122)
    return used


def elev_tags(sh, key, fd, rooms, *, wc_detail=False):
    """门窗表里的每樘门、每段窗旁写两行（图层 稔田-门窗标高）：编号 宽×高；标高。
    位置：门在门扇的另一边、窗在楼中心远的一侧先试，再试沿墙前后错开、另一侧（门扇外）；挑不压已有的字、不压墙的（12-16 用户「细心点」）。"""
    import door_codes as DC
    s = fd["shell"]
    cx0, cy0 = s["W"] / 2, s["D"] / 2
    inner = sbox(0.1, 0.1, s["W"] - 0.1, s["D"] - 0.1)
    items = DC.floor_items(key)
    paired = aging_pair_tag(sh, rooms, items, ELEV_LAYER)
    paired.update(corner_door_tags(sh, rooms, items, ELEV_LAYER))
    sh.shower_tags = shower_detail(sh, key, items)
    paired.update(sh.shower_tags)
    # 厕位紧邻前室，内门编号和洞高见新建墙体图，平面不把标高压在洁具上。
    paired.update(tuple(it["seg"]) for it in items if it["room"] in ("男卫门", "女卫门")
                  or (key in ("28栋2F", "28栋3F") and it["room"] == "工具间"))
    if wc_detail and key in toilets():
        for it in items:
            if it["code"] == "DK1221" and it["room"] in ("卫生间入口", "电梯厅"):
                cx, cy = it["mid"]
                sh.text(it["code"]+" "+wh_s(it["w"], it["h"]), *sh.P(cx+.13, cy-1.52), 160, ELEV_LAYER)
                sh.text(door_elev(it["h"], it.get("sill")), *sh.P(cx-.13, cy-1.52), 150, ELEV_LAYER)
                paired.add(tuple(it["seg"]))
    texts = _text_boxes_local(sh, key)
    wl = fd["walls"] or walls_from_rooms(fd)
    solid = unary_union([LineString(w["seg"]).buffer(max(0.05, w.get("t", 0.1) / 2) + 0.02, cap_style=2) for w in wl] or [Polygon()])
    done, nbad = [], 0

    def layout(lines, hs, mx, my, nx, ny, ux, uy, d0, shift):
        rot = 90 if abs(uy) < abs(ux) else 0
        up = (0.0, 1.0) if rot == 90 else (1.0, 0.0)
        above = nx * up[0] + ny * up[1] > 0                         # 字在墙「上」侧：第一行在外；否则第一行靠墙
        k, out, acc = len(lines), [], d0
        order = list(range(k))[::-1] if above else list(range(k))
        pos = {}
        for i in order:
            h = hs[i]
            pos[i] = acc + h / 2000.0
            acc += h / 1000.0 + 0.06
        for i, txt in enumerate(lines):
            h, d = hs[i], pos[i]
            x, y = mx + nx * d + ux * shift, my + ny * d + uy * shift
            hl, hh = _tw_pdf(txt, h) / 2000.0 + 0.03, h / 2000.0 + 0.03
            bx = sbox(x - hh, y - hl, x + hh, y + hl) if rot == 0 else sbox(x - hl, y - hh, x + hl, y + hh)
            out.append((txt, h, x, y, rot, bx))
        return out

    def place(lines, hs, mx, my, ux, uy, sides, w):
        nonlocal nbad
        Lt = max(_tw_pdf(t, h) for t, h in zip(lines, hs)) / 1000.0
        sft = w / 2 + Lt / 2 + 0.15
        cands = []
        for dd in (0.0, 0.45, 0.9):                                     # 先近后远、先正对后错开；同样不压字时取前面的
            for (nx, ny), d0 in sides:
                for sh_ in (0.0, sft, -sft, 2 * sft, -2 * sft):
                    cands.append((nx, ny, d0 + dd, sh_))
        best = None
        for i, (nx, ny, d0, sh_) in enumerate(cands):
            ls = layout(lines, hs, mx, my, nx, ny, ux, uy, d0, sh_)
            sc = 0.002 * i
            for *_r, bx in ls:
                sc += sum(bx.intersection(t).area for t in texts if bx.intersects(t)) * 10
                sc += bx.intersection(solid).area * 10
                if not inner.contains(bx):
                    sc += 1.0
            if best is None or sc < best[0] - 1e-9:
                best = (sc, ls)
        if best[0] > 0.05:
            nbad += 1
        for txt, h, x, y, rot, bx in best[1]:
            tx, ty = sh.P(x, y)
            sh.text(txt, tx, ty, h, ELEV_LAYER, rot=rot)
            texts.append(bx)

    for it in items:
        if tuple(it["seg"]) in paired:
            continue
        x0, y0, x1, y1 = it["seg"]
        w = math.hypot(x1 - x0, y1 - y0)
        if w < 0.3:
            continue
        ux, uy = (x1 - x0) / w, (y1 - y0) / w
        nx, ny = -uy, ux
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if any(math.dist((mx, my), q) < 0.3 for q in done):            # 同一樘门重复记的
            continue
        done.append((mx, my))
        leaf = w if it["kind"] == "单扇平开门" else w / 2 if it["kind"] == "双扇平开门" else 0.0
        if it["ext"]:                                                   # 外墙：只写楼里面
            a = 1 if (cx0 - mx) * nx + (cy0 - my) * ny > 0 else -1
            sides = [((nx * a, ny * a), 0.3 + (leaf if a < 0 else 0.0))]
        else:
            r = next((r for r in rooms if r["name"] == it["room"]), None)
            side = 1
            if r:
                c = unary_union([sbox(*q) for q in r["rects"]]).centroid
                if (c.x - mx) * nx + (c.y - my) * ny < 0:
                    side = -1
            if it.get("out"):                                           # 12-16 往房间外开的门：门扇在房间外，字让到另一边
                side = -side
            away = -side                                                # draw_door 门扇往 side 开
            if it.get("away"):                                          # 楼梯间的门：写在楼梯间外面
                ax, ay = it["away"]
                away = -1 if (ax - mx) * nx + (ay - my) * ny > 0 else 1
            sides = [((nx * away, ny * away), 0.22), ((-nx * away, -ny * away), leaf + 0.12)]
        place(["%s %s" % (it["code"], wh_s(it["w"], it["h"])), door_elev(it["h"], it.get("sill"))], [160, 150], mx, my, ux, uy, sides, w)
    for wn in DC.all_wins().get(key, []):
        x0, y0, x1, y1 = wn["seg"]
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -uy, ux
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if (cx0 - mx) * nx + (cy0 - my) * ny > 0:
            nx, ny = -nx, -ny
        place(["%s %s %s" % (wn["code"], wn["kind"], wh_s(wn["w"], wn["h"])), wn["elev"]], [150, 140], mx, my, ux, uy,
              [((nx, ny), 0.22), ((-nx, -ny), 0.22)], L)
    if nbad:
        say("    %s 门窗标注 %d 处挑不出不压字的位置（已取压得最少的）" % (key, nbad))


def add_dim(sh, a, b, at, along_ly, layer="稔田-尺寸"):
    """局部坐标的线性尺寸：along_ly=True 时量 ly 方向（图上水平），线在 lx=at。"""
    if along_ly:
        p1, p2, base = sh.P(at, a), sh.P(at, b), sh.P(at, (a + b) / 2)
        ang = 0
    else:
        p1, p2, base = sh.P(a, at), sh.P(b, at), sh.P((a + b) / 2, at)
        ang = 90
    d = sh.msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=ang, dimstyle="RT_DIM", dxfattribs=dict(layer=layer))
    d.render()


# 12-16 甲方三维页截图（26栋3F 治具房）「这里不做单独的机房，这个会放机房的东西」：弱电机柜放治具房，不另隔机房。
# 两栋弱电机房 = 26栋3F 治具房（兼）、28栋3F 机房（约 20 ㎡）
ROOM_NOTE = {("26栋3F", "治具房"): "兼弱电机房",            # 12-16 晚 原写「兼弱电机房（机柜、配线架）」，房间窄、和房间名叠字
             ("28栋2F", "老化房变压房"): "降压变压器 · 110V 配电箱",
             ("28栋2F", "带电池半成品间"): "带电池半成品存放、充电",
             ("26栋3F", "老化房变压房"): "降压变压器 · 110V 配电箱",
             ("26栋3F", "带电池半成品间"): "带电池半成品存放、充电"}   # 12-16 老化架 AC110V 约 40 kW（floors_upper.XFMR28）


_TOILETS = None


def toilets():
    """各层卫生间（模型/卫生间_匠芯1128.json，export_toilets.py 从匠芯 11-28 平面布置图取出）：{楼层: dict(segs, fixtures, rooms, ceil)}；没有文件返回 {}"""
    global _TOILETS
    if _TOILETS is None:
        p = os.path.join(HERE, "卫生间_匠芯1128.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as src:
                _TOILETS = {k: FU.toilet_layout(k, wc) for k, wc in json.load(src).items()}
            for wc in _TOILETS.values():
                wc.pop("part", None)  # 旧快照中的隔板高度与材质没有原图依据
        else:
            _TOILETS = {}
    return _TOILETS


def toilet_lines(key, r):
    """每间只标一次隔板实高。把洁具数合成一行，避免文字压住门弧。"""
    n = r.get("count") or {}
    if n.get("坐便器"):
        fixtures = "  ".join("%s%d" % (name, n[k]) for k, name in
                             (("蹲便器", "蹲位"), ("坐便器", "坐便"), ("小便斗", "小便斗")) if n.get(k))
        return [r["name"], fixtures, "隔板高%d" % FU.WC_PANEL_MM]
    fixtures = "  ".join("%s %d" % (name, n[fixture]) for fixture, name in
                         (("蹲便器", "蹲位"), ("小便斗", "小便斗")) if n.get(fixture))
    return [r.get("name") or "卫生间", fixtures, "隔板高%d" % FU.WC_PANEL_MM]


def seated_wc_segments(bounds):
    """短款落地坐便器俯视图。后方是水箱，前方为椭圆形座圈，冲水键不表示排水口。"""
    x0, y0, x1, y1 = bounds
    y = (y0+y1)/2
    def oval(x, rx, ry):
        pts = [(x+rx*math.cos(i*math.pi/18), y+ry*math.sin(i*math.pi/18)) for i in range(36)]
        return pts + [pts[0]]
    yield [(x0, y0), (x0+.125, y0), (x0+.125, y1), (x0, y1), (x0, y0)]
    yield oval(x0+.0625, .022, .028)
    yield [(x0+.125, y-.130), (x0+.210, y-.130)]
    yield [(x0+.125, y+.130), (x0+.210, y+.130)]
    yield oval(x1-.216, .216, .171)
    yield oval(x1-.216, .164, .124)


def toilet_segments(key):
    """补回在匠芯平面 PDF 可见、DXF 的 toilet 图层以外的隔间门和台盆。坐标单位 m。"""
    wc = toilets()[key]
    yield from wc["segs"]
    if key in ("28栋1F", "28栋2F"):
        return  # 这两层导出的隔间门齐全
    for fx in wc["fixtures"]:
        if fx["kind"] == "坐便器":
            yield from seated_wc_segments(fx["box"])
        elif fx["kind"] != "蹲便器":
            continue
        x0, y0, x1, y1 = fx["box"]
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        # 取隔断留口的铰链端，按原图 15° 微启，门扇不跨进通道。
        if key == "26栋2F":
            sign = 1 if y > 48 else -1
            a, b, dx, dy = x + 0.30, (48.69 if sign > 0 else 47.35), -0.580, sign * 0.155
        else:
            a = (13.82 if x < 14 else 16.16) if key == "26栋3F" else (13.77 if x < 14 else 16.17)
            b, dx, dy = y - 0.30, -0.155, 0.580
        tx, ty = -dy / 30, dx / 30
        if key == "26栋2F" and sign > 0:
            tx, ty = -tx, -ty
        yield [(a, b), (a+dx, b+dy), (a+dx+tx, b+dy+ty), (a+tx, b+ty), (a, b)]
    if key == "28栋3F":
        # 匠芯 28 栋 19、30 页同型洗手台和工具间门，三楼墙轴东移 60 mm。
        for s in toilets()["28栋2F"]["segs"]:
            if (all(14.87 <= x <= 16.01 and 46.19 <= y <= 46.69 for x, y in s)
                    or (len(s) >= 5 and all(16.88 <= x <= 17.06 and 45.39 <= y <= 45.99 for x, y in s))):
                yield [(x + 0.06, y) for x, y in s]


def draw_toilets(sh, key, *, wc_detail=False):
    wc = toilets().get(key)
    if not wc:
        return
    for s in toilet_segments(key):
        sh.poly([sh.P(x, y) for x, y in s], "稔田-卫生间", closed=False)
    for fx in wc["fixtures"]:
        if fx["kind"] == "坐便器":
            _, y0, x1, y1 = fx["box"]
            sh.text("坐便器", *sh.P(x1+.215, (y0+y1)/2), 125, "稔田-卫生间")
    for r in wc["rooms"]:
        if not r.get("label"):
            continue
        q = r["label"]
        if wc_detail and r["name"] in ("男卫", "女卫"):
            # 过道宽度在卫生间内部量，洁具文字移至厅侧，与入口标高分行。
            cx = r["rects"][0][0]+1.89 if r["name"] == "男卫" else q[2]-.30
            cy = min(b[1] for room in wc["rooms"] for b in room["rects"])-1.52
            fit_label(sh, toilet_lines(key, r), *sh.P(cx, cy), 2250, 920,
                      "稔田-卫生间", 175, hmin=130, rot_ok=False)
            continue
        if len(wc["rooms"]) == 1:
            q = [15.70, 47.25, 17.66, 49.16] if key == "26栋2F" else [15.78, 46.35, 17.21, 48.18]
        elif r["name"] == "男卫":
            q = [q[0], q[3]-1.59, q[2]-0.18, q[3]]
        elif r["name"] == "女卫":
            q = [q[0], q[3]-1.85, q[2], q[3]]
        fit_label(sh, toilet_lines(key, r), *sh.srect(q), "稔田-卫生间", 175, hmin=105, rot_ok=False)


def clean_toilet_base(sh, key, base, doors=()):
    """只清成图中的旧厕位、旧门和男女标注。保留外墙、窗、柱、立管和拆除图。"""
    wc = toilets().get(key)
    if not wc:
        return
    x0, y0, x1, y1 = wc["clip"]
    # 柱间旧墙线的中点可能在卫生间裁剪框外。只剪走新洞口的投影，
    # 保留门边到相邻货梯的线，拆除图不走本函数。
    entry = min(r[1] for s in wc["rooms"] for r in s["rects"])
    for door in doors:
        if door.get("room") not in {"电梯厅", "卫生间入口", "卫生间门", "洗手间"}:
            continue
        a, b, u, v = door["seg"]
        if abs(b-v) > .001 or abs(entry-b) > .001:
            continue
        lo, hi = sorted((a, u))
        if lo < x0-.01 or hi > x1+.01:
            continue
        for e in base:
            if not e.is_alive or e.dxftype() != "LINE" or e.dxf.layer != "01-原建筑墙、柱":
                continue
            (m, y), (n, z) = sorted(to_local(sh, p.x, p.y) for p in (e.dxf.start, e.dxf.end))
            if abs(z-y) > .001 or abs(abs(y-b)-(.09 if key.startswith("26") else .10)) > .001:
                continue
            if min(n, hi)-max(m, lo) <= .001:
                continue
            for i, j in ((m, lo), (hi, n)):
                if j-i > .001:
                    edge = e.copy()
                    edge.dxf.start, edge.dxf.end = sh.P(i, y), sh.P(j, y)
                    sh.msp.add_entity(edge)
            sh.msp.delete_entity(e)
    for e in base:
        if not e.is_alive:
            continue
        p = anchor(e)
        if p is None:
            continue
        x, y = to_local(sh, p[0], p[1])
        if not (x0 <= x <= x1 and y0-0.01 <= y <= y1+0.01):
            continue
        layer, typ = e.dxf.layer, e.dxftype()
        old = (layer in ("03-平面门", "03-平面家具", "toilet")
               or (layer == "01-原建筑门窗" and typ == "INSERT")
               or (layer == "I-04-文字标注" and typ in ("TEXT", "MTEXT") and e.dxf.text.strip() in ("男", "女")))
        if key.startswith("26") and typ == "LINE" and layer == "01-原建筑墙、柱":
            # 实测图卫生间南墙内边为通长线。截去重画墙段，避免穿过室门及前室敞口。
            p0, p1 = e.dxf.start, e.dxf.end
            u, v = [to_local(sh, pt.x, pt.y) for pt in (p0, p1)]
            if abs(u[1]-46.13) < 0.002 and abs(v[1]-46.13) < 0.002 and max(u[0], v[0]) <= 17.725:
                if min(u[0], v[0]) < x0 < max(u[0], v[0]):
                    e.dxf.set("start" if u[0] > v[0] else "end", sh.P(x0, 46.13))
                else:
                    old = min(u[0], v[0]) >= x0
        if key.startswith("28") and typ == "LINE" and layer == "01-原建筑墙、柱":
            u, v = [to_local(sh, pt.x, pt.y) for pt in (e.dxf.start, e.dxf.end)]
            east = {"28栋1F": 17.67, "28栋2F": 17.63, "28栋3F": 17.69}[key]
            # 只清墙内旧分格及已重画的走廊侧门边，跨出本间的线一概不动。
            old = (all(12.529 <= a <= east+0.001 and 45.239 <= b <= 48.871 for a, b in (u, v))
                   and not any(all(abs(p[i]-edge) < 0.002 for p in (u, v))
                               for i, edge in ((0, 12.53), (0, east), (1, 48.87))))
        if old:
            sh.msp.delete_entity(e)


def draw_floor(doc, msp, key, src_ents, *, wc_detail=False, logistics=False):
    sh = Sheet(doc, msp, key, SHEET_BOX[key], src_ents)
    fd = floor_data(key)
    if (key == "26栋1F" and os.environ.get("RT_PW_KIND") != "demo"
            and os.environ.get("RT_FS_KIND") != "orig"):
        import material_doors
        for xd in fd.get("xdoors", []):
            if xd["name"] == material_doors.DELIVERY:
                material_doors.trim_window(msp, sh, to_local, xd["box"])
    # 核对坐标换算：本方案的柱子落在原图柱子上
    rooms = fd["rooms"]
    walls = fd["walls"] or walls_from_rooms(fd)
    if key in ("28栋2F", "28栋3F") and key in toilets():
        # 平面直接用匠芯隔板，避免与旧的简化隔断重复。保留工具间围护。
        walls = [w for w in walls if not (w["kind"] == "其它" and 12.5 <= w["seg"][0][0] <= 17.3
                                         and w["seg"][0][1] >= 45.2 and w["seg"][1][1] >= 46.4)]
    nw = draw_walls(sh, walls, shower_wall_cuts(key, fd["doors"]))
    for w in walls:
        if w["kind"] == "原墙洁净覆板":
            (x, a), (_, b) = w["seg"]
            sh.poly([sh.P(x-w["t"]/2, v) for v in (a,b)], "稔田-原墙洁净覆板",
                    closed=False, lineweight=70)
    for d in fd["doors"]:
        if key in ("28栋2F", "28栋3F") and key in toilets() and d.get("room") == "工具间":
            continue  # 匠芯隔板图层已带工具间门
        draw_door(sh, d, rooms)
    for nd in fd["newdoors"]:
        x0, y0, x1, y1 = nd["seg"]
        h = 0.2 if y0 < 1 else -0.2
        q = [min(x0, x1), min(y0, y0 + h), max(x0, x1), max(y0, y0 + h)]
        sh.poly(sh.rect_pts(q), "稔田-新开门洞")
        sh.poly([sh.P(q[0], q[1]), sh.P(q[2], q[3])], "稔田-新开门洞", closed=False)
        sh.poly([sh.P(q[0], q[3]), sh.P(q[2], q[1])], "稔田-新开门洞", closed=False)
        cx, cy = sh.P(*nd["at"]) if nd.get("at") else sh.P((x0 + x1) / 2, y0 + (1.6 if y0 < 1 else -1.6))
        sh.text(nd["name"], cx, cy, 220, "稔田-新开门洞", rot=90)
    for xd in fd.get("xdoors", []):          # 12-03 晚 外墙新开的平开门（_xdoors）：门洞叉线框 + 往外开的门扇 + 门名、宽度
        if not DRAW_XDOORS and not (logistics and xd["name"] == "原材料仓进料门"):
            continue
        q = xd["box"]
        sh.poly(sh.rect_pts(q), "稔田-新开门洞")
        sh.poly([sh.P(q[0], q[1]), sh.P(q[2], q[3])], "稔田-新开门洞", closed=False)
        sh.poly([sh.P(q[0], q[3]), sh.P(q[2], q[1])], "稔田-新开门洞", closed=False)
        draw_door(sh, dict(seg=xd["seg"], type="单开" if xd["w"] < 1.5 else "双开", room=None), [])
        cx, cy = sh.P(xd["tx"][0], xd["tx"][1])
        sh.text("%s %d" % (xd["name"], round(xd["w"] * 1000)), cx, cy, 160, "稔田-新开门洞", rot=xd["tx"][2])
    # 划线区（不砌墙的房间、分区、通道）
    for r in rooms:
        if r["walled"] or r.get("core") or r.get("fire"):           # 12-03 原料暂存间的墙在防火墙层单独画
            continue
        u = unary_union([sbox(*q) for q in r["rects"]])
        for g in getattr(u, "geoms", [u]):
            sh.poly([sh.P(x, y) for x, y in list(g.exterior.coords)[:-1]], "稔田-划线区")
    for a, b in fd["zlines"]:
        sh.poly([sh.P(*a), sh.P(*b)], "稔田-划线区", closed=False)
    for s in fd["segs"]:
        x0, y0, x1, y1 = s["seg"]
        sh.poly([sh.P(x0, y0), sh.P(x1, y1)], "稔田-设备", closed=False)
    draw_toilets(sh, key, wc_detail=wc_detail)
    # 楼外的房子（28栋 化学品仓）
    for o in fd.get("outb", []):
        sh.poly(sh.rect_pts(o["out"]), "稔田-说明")
        sh.poly(sh.rect_pts(o["rect"]), "稔田-说明")
        cx, cy, w, h = sh.srect(o["rect"])
        fit_label(sh, ["化学品仓", "S:%.1f㎡" % ((o["rect"][2] - o["rect"][0]) * (o["rect"][3] - o["rect"][1]))], cx, cy, w, h, "稔田-房间名称", 300)
        x0, y0, x1, y1 = o["door"]
        sh.poly([sh.P(x0, y0), sh.P(x1, y1)], "稔田-快速门卷帘", closed=False)
    # 设备、产线、货架、家具
    for o in fd["objs"]:
        if o.get("shower"):
            continue  # 设备轮廓与洞口同画，避免再叠设备名称
        layer = {"line": "稔田-产线台", "rack": "稔田-货架", "furn": "稔田-家具", "mach": "稔田-设备"}.get(o["cls"], "稔田-设备")
        sh.poly(sh.rect_pts(o["rect"]), layer)
        if o["cls"] == "mach":                               # 注塑机画个机身中线，分出锁模 / 射台
            q = o["rect"]
            sh.poly([sh.P(q[0], (q[1] + q[3]) / 2), sh.P(q[2], (q[1] + q[3]) / 2)], layer, closed=False)
        nm = o["name"]
        if not nm or o["cls"] == "furn" and o.get("type") in ("办公桌", "椅子"):
            continue
        cx, cy, w, h = sh.srect(o["rect"])
        fit_label(sh, [nm] + ([o["size"]] if o.get("size") else []), cx, cy, w, h, "稔田-设备文字", 260 if o["cls"] in ("line", "mach") else 200, hmin=100)
    for pl in fd.get("plines", []):                                 # 11-21 AMR 路线、对接台、充电位等折线（局部坐标）；12-02 第 4 项可带 linetype
        sh.poly([sh.P(x, y) for x, y in pl[1]], pl[0], closed=pl[2], **(pl[3] if len(pl) > 3 else {}))
    for q in fd.get("slabholes", []):                                # 12-04 用户「打垂直提升机的楼板需要体现吗？」「跨楼层的」→「加进图纸」：楼上楼板开洞（叉线框 + 尺寸）
        sh.poly(sh.rect_pts(q), "稔田-楼板开洞")
        sh.poly([sh.P(q[0], q[1]), sh.P(q[2], q[3])], "稔田-楼板开洞", closed=False)
        sh.poly([sh.P(q[0], q[3]), sh.P(q[2], q[1])], "稔田-楼板开洞", closed=False)
        cx, cy = sh.P((q[0] + q[2]) / 2, q[1] - 1.05)
        sh.text("楼板开洞 %d×%d（新开，须结构复核）" % (round((q[2] - q[0]) * 1000), round((q[3] - q[1]) * 1000)), cx, cy, 120, "稔田-楼板开洞")
    for tt in fd.get("texts", []):                                  # 12-02 第 6 项 = 旋转角
        cx, cy = sh.P(tt[1], tt[2])
        sh.text(tt[0], cx, cy, tt[3], tt[4], rot=tt[5] if len(tt) > 5 else 0)
    for x, y, r in fd.get("circles", []):
        sh.msp.add_circle(sh.P(x, y), r * 1000, dxfattribs=dict(layer="稔田-设备"))
    for t, x, y in fd["labels"]:
        cx, cy = sh.P(x, y)
        sh.text(t, cx, cy, 200, "稔田-设备文字", rot=90)
    # 房间名称 + 面积
    small_rooms = list(aging_openings(rooms).values())
    for r in rooms:
        if r.get("core") or r.get("wallonly") or r["name"] == "风淋室出口净空" or (r["name"] == "洗手间" and key in toilets()):
            continue
        u = unary_union([sbox(*q) for q in r["rects"]])
        if key in ("28栋2F", "28栋3F") and r["name"] == "工具间" and key in toilets():
            x0, y0, x1, y1 = r["rects"][0]
            sh.text("工具间", *sh.P((x0+x1)/2, (y0+y1)/2), 127, "稔田-房间名称")
            continue
        if r["name"] == "装卸口净空" and "消防-安全出口" in doc.layers:
            continue  # 消防图同一位置标注卷帘门不计疏散
        if r["name"] == "更衣区" and key in ("26栋3F", "28栋2F"):
            sh.text("更衣区", *sh.P(11.52, 1.93), 278, "稔田-房间名称")
            sh.text("%.1f㎡" % u.area, *sh.P(11.04, 1.93), 200, "稔田-房间名称")
            continue
        if r in small_rooms:
            x0, y0, x1, y1 = r["rects"][0]
            battery = r["name"] == "带电池半成品间"
            x = x0 + 1.78 if battery else (x0 + x1) / 2
            y = (y0 + y1) / 2 + (0.26 if battery else -0.10)
            sh.text("%s  %.1f㎡" % (r["name"], u.area), *sh.P(x + 0.16, y), 205, "稔田-房间名称")
            sh.text(ROOM_NOTE[key, r["name"]], *sh.P(x - 0.16, y), 165, "稔田-房间名称")
            continue
        big = r.get("lab") or max(r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        if not r.get("lab") and r["walled"] and 1.5 <= min(big[2] - big[0], big[3] - big[1]) < 4.0:
            # 12-16 窄房间：下面画的开间 / 进深尺寸在东边 x1 − 0.5、南边 y0 + 0.6 处（同下面 add_dim），房名让开这两条，免得字压字
            big = [big[0], big[1] + min(0.85, (big[3] - big[1]) * 0.25), big[2] - min(0.75, (big[2] - big[0]) * 0.25), big[3]]
        cx, cy, w, h = sh.srect(big)
        if r.get("aisle"):
            if r["name"] == "电池仓通道":
                cx, cy = sh.P(big[0] + 0.55, big[1] + 1.19)
            fit_label(sh, [r["name"]], cx, cy, w, h, "稔田-房间名称", 260, hmin=120)
            continue
        lines = r.get("lines") or [r["name"], "S:%.1f㎡" % u.area]
        if key in FU.UPPER_CLEAN_ROOMS and r["name"] == FU.CLEAN_WORKSHOP:
            # 主通道中线旁的柱子会挡住房间面积，挪到线 4 和通道边线之间。
            cx, cy = sh.P(8.0, 24.9)
            lines = [r["name"] + "（十万级）", "S:%.1f㎡" % u.area]
        if not r.get("lines") and ROOM_NOTE.get((key, r["name"])):
            lines = [r["name"], ROOM_NOTE[(key, r["name"])], "S:%.1f㎡" % u.area]
        if key == "26栋1F" and r["name"] == "AMR 充电区":
            fit_label(sh, lines, cx, cy - 630, w, h, "稔田-房间名称", 220)
            continue
        fit_label(sh, lines, cx, cy, w, h, "稔田-房间名称", 380 if not r.get("sub") else 260, hmin=120)
    # 尺寸：砌墙房间的开间 / 进深（墙中心线），通道宽
    nd = 0
    for r in rooms:
        if r.get("core") or r.get("wallonly") or (r["name"] == "洗手间" and key in toilets()):
            continue
        big = max(r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        x0, y0, x1, y1 = big
        if r["walled"] and min(x1 - x0, y1 - y0) >= 1.5:
            add_dim(sh, y0, y1, x1 - min(0.5, (x1 - x0) * 0.15), True)
            add_dim(sh, x0, x1, y0 + min(0.6, (y1 - y0) * 0.15), False)
            nd += 2
        elif r.get("aisle") and not r.get("nodim"):
            for q in r["rects"]:
                w, h = q[2] - q[0], q[3] - q[1]
                if wc_detail and wc_dimensions.hall_section(r, q, key) and key in toilets():
                    continue
                if min(w, h) < 0.8 or max(w, h) < 2.5:
                    continue
                if w <= h:
                    add_dim(sh, q[0], q[2], q[1] + h * 0.3, False)
                else:
                    # 电池仓通道的墙轴至分区线尺寸避开两门，另在门旁量全开扇间距。
                    at = q[0] + w * (0.51 if r["name"] == "电池仓通道" else 0.7)
                    if wc_detail:
                        at = wc_dimensions.aisle_position(r, q, key, at)
                    add_dim(sh, q[1], q[3], at, True)
                nd += 1
    for a, b2, at, along in fd.get("dims", []):                    # 11-21 26栋1F：机台间隔、人行净宽、横断面、输送线、充电位
        if key == "26栋1F" and along and at < 1 and a < 41.7 < b2:
            at = 0.41  # 西墙机身尺寸线避开货淋底标高
        add_dim(sh, a, b2, at, along)
        nd += 1
    ch = fd.get("chain")
    if ch:
        pts = ch["pts"]
        for a, b in zip(pts, pts[1:]):
            if b - a > 0.05:
                add_dim(sh, a, b, ch["at"], False)
                nd += 1
    elev_tags(sh, key, fd, rooms, wc_detail=wc_detail)                                     # 12-16 门窗尺寸、标高（最后写，避开已有的字）
    say("  %s：隔墙轮廓 %d、门 %d、房间 %d、设备 / 货架 %d、尺寸 %d" % (key, nw, len(fd["doors"]), len(rooms), len(fd["objs"]), nd))
    return sh, fd


# ---------------------------------------------------------------- 图框、标题栏
A3 = (420.0, 297.0)
SCALE = 160


CD = os.environ.get("RT_CD") == "1"                     # 12-03 晚 用户「我要的是施工图，可以提交报建的；文字说明不要挡住图纸」→ 施工图模式
CD_SET = os.environ.get("RT_CD_SET", "")                 # 这一册叫什么（拆除墙体图 / 新建墙体图 / 平面布置图），记进旁注文件
CD_LOG = os.environ.get("RT_CD_LOG")                     # 旁注文件（json 行）：每张的图号、图名、图框、说明 → make_permit_cd.py 汇总成设计说明、出 PDF
if CD:
    _st = int(os.environ.get("RT_CD_NO_START", "1"))
    NO = {k: "建施-%02d" % (_st + i) for i, k in enumerate(ORDER)}
CD_OWNER = "深圳市开颜医疗器械有限公司"
CD_PROJECT = "稔田厂区（26栋、28栋）装修工程"


def frame_cd(sh, key, fd, ext):
    """施工图图框：图上不放说明（说明全部进 建施-01《施工图设计说明》，这里只写一行指引），图签按施工图：
    建设单位、工程名称、图名、图号、比例、日期、阶段、专业 + 设计 / 校对 / 审核 / 审定 空格 + 出图章空框（留给设计单位签、盖，不填人名）。"""
    import json
    (ex0, ey0), (ex1, ey1) = ext
    sc = SCALE
    W, H = A3[0] * sc, A3[1] * sc
    th = 30 * sc                                          # 图签高
    band = th + 19 * sc                                   # 图签 + 图名一行 + 层高表
    assert (ex1 - ex0) + 6000 <= W and (ey1 - ey0) + band + 10 * sc <= H, "图放不下：%s" % key
    cx = (ex0 + ex1) / 2
    spare = H - band - (ey1 - ey0)
    gap = spare / 2
    if CD_SET in ("新建墙体图", "拆除墙体图"):              # 左上角要放图例（make_permit_walls.legend，约 45 mm 高）：图往下挪，上面留够
        gap = max(gap, min(46 * sc, spare - 4 * sc))
    top = ey1 + gap
    fx0, fy1 = cx - W / 2, top
    fy0, fx1 = fy1 - H, fx0 + W
    ix0, iy0, ix1, iy1 = fx0 + 25 * sc, fy0 + 5 * sc, fx1 - 5 * sc, fy1 - 5 * sc
    msp = sh.msp
    L = lambda pts, lay="稔田-图框细线": msp.add_lwpolyline(pts, close=False, dxfattribs=dict(layer=lay))
    msp.add_lwpolyline([(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
    msp.add_lwpolyline([(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)], close=True, dxfattribs=dict(layer="稔田-图框"))
    ty = iy0 + th
    L([(ix0, ty), (ix1, ty)], "稔田-图框")
    b, fl = key[:3], key[3:]
    title = "%s%s平面布置图%s" % (b, CN_FLOOR[fl], fd.get("title_sfx", ""))

    def cell(x, y, w, h, k, v, hv=3.2):
        msp.add_lwpolyline([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
        sh.text(k, x + 1.5 * sc, y + h - 1.2 * sc, 2.0 * sc, "稔田-说明", align=TextEntityAlignment.TOP_LEFT)
        hh = hv * sc
        while text_w(v, hh) * 1.45 > w - 3 * sc and hh > 1.6 * sc:
            hh -= 0.1 * sc
        if v:
            sh.text(v, x + w / 2, y + h * 0.42, hh, "稔田-说明")
    stamp_w, sign_w = 50 * sc, 46 * sc
    mx1 = ix1 - stamp_w - sign_w                          # 左边主栏的右边界
    mw = mx1 - ix0
    hr = th / 2
    x = ix0
    for k, v, f in (("建设单位", CD_OWNER, 0.30), ("工程名称", CD_PROJECT, 0.32), ("图名", title, 0.38)):
        cell(x, iy0 + hr, mw * f, hr, k, v, 3.4)
        x += mw * f
    x = ix0
    for k, v, f in (("图号", NO[key], 0.18), ("比例", "1:%d（A3）" % sc, 0.18), ("日期", DATE, 0.20), ("阶段", "施工图", 0.18), ("专业", "建筑（装修）", 0.26)):
        cell(x, iy0, mw * f, hr, k, v, 3.4)
        x += mw * f
    rh = th / 4                                            # 设计 / 校对 / 审核 / 审定：只留空格
    for i, k in enumerate(("设计", "校对", "审核", "审定")):
        y = iy0 + th - (i + 1) * rh
        msp.add_lwpolyline([(mx1, y), (mx1 + sign_w, y), (mx1 + sign_w, y + rh), (mx1, y + rh)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
        L([(mx1 + 12 * sc, y), (mx1 + 12 * sc, y + rh)])
        sh.text(k, mx1 + 6 * sc, y + rh / 2, 2.2 * sc, "稔田-说明")
    sx = ix1 - stamp_w
    msp.add_lwpolyline([(sx, iy0), (ix1, iy0), (ix1, ty), (sx, ty)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
    sh.text("设计单位出图章 / 注册章", sx + stamp_w / 2, ty - 2.2 * sc, 2.2 * sc, "稔田-说明", align=TextEntityAlignment.TOP_CENTER)
    # 图名（图签上方中间）、层高表（左）、说明指引（右）—— 都在图签上方那条带里，不进图
    tcx = (ix0 + ix1) / 2
    sh.text(title, tcx, ty + 7.5 * sc, 5.0 * sc, "稔田-说明", align=TextEntityAlignment.BOTTOM_CENTER)
    L([(tcx - 38 * sc, ty + 6.3 * sc), (tcx + 38 * sc, ty + 6.3 * sc)], "稔田-图框")
    sh.text("1:%d" % sc, tcx, ty + 2.4 * sc, 2.8 * sc, "稔田-说明", align=TextEntityAlignment.BOTTOM_CENTER)
    s = fd["shell"]
    hs = HEIGHTS[key]
    rows = [("建筑面积", "%.0f ㎡" % (s["W"] * s["D"])), ("层高", "%d mm" % hs[0]), ("主梁底 / 副梁底", "%d / %d mm" % (hs[1], hs[2]))]
    rw, rhh = 52 * sc, 5.4 * sc
    for i, (k, v) in enumerate(reversed(rows)):
        y = ty + 1.0 * sc + i * rhh
        msp.add_lwpolyline([(ix0, y), (ix0 + rw, y), (ix0 + rw, y + rhh), (ix0, y + rhh)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
        L([(ix0 + 22 * sc, y), (ix0 + 22 * sc, y + rhh)])
        sh.text(k, ix0 + 11 * sc, y + rhh / 2, 2.3 * sc, "稔田-说明")
        sh.text(v, ix0 + 37 * sc, y + rhh / 2, 2.3 * sc, "稔田-说明")
    items = [t for t in fd.get("notes", [])[:fd.get("n_notes", len(fd.get("notes", [])))] if "不作施工图" not in t and "规划布置图" not in t]
    sh.text("说明：本图专项说明 %d 条及通用说明见 建施-01《施工图设计说明》；尺寸以 mm 计；图左为北。" % len(items),
            ix1 - 2 * sc, ty + 2.0 * sc, 2.3 * sc, "稔田-说明", align=TextEntityAlignment.BOTTOM_RIGHT)
    ax, ay = ix1 - 8 * sc, iy1 - 8 * sc                    # 指北（图左 = 北）
    r = 4.5 * sc
    msp.add_circle((ax, ay), r, dxfattribs=dict(layer="稔田-说明"))
    msp.add_solid([(ax - r, ay), (ax + r * 0.5, ay + r * 0.28), (ax + r * 0.5, ay - r * 0.28)], dxfattribs=dict(layer="稔田-说明"))
    sh.text("北", ax - r - 2.5 * sc, ay, 2.8 * sc, "稔田-说明")
    if CD_LOG:
        with open(CD_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(set=CD_SET, key=key, no=NO[key], title=title, box=[fx0, fy0, fx1, fy1], notes=items), ensure_ascii=False) + "\n")
    return (fx0, fy0, fx1, fy1), sc


def frame(sh, key, fd, ext):
    """按结构外包定比例，A3 横向图框 + 标题栏 + 层高表 + 说明 + 指北。"""
    if CD:
        return frame_cd(sh, key, fd, ext)
    (ex0, ey0), (ex1, ey1) = ext
    sc = SCALE                                            # 六张统一比例（原图各张间距约 71 / 77 m，1:160 的 A3 框 67 m 宽放得下）
    W, H = A3[0] * sc, A3[1] * sc
    assert (ex1 - ex0) + 6000 <= W and (ey1 - ey0) + 0.18 * H <= H, "图放不下：%s" % key
    cx = (ex0 + ex1) / 2
    band = 0.16 * H                                       # 标题栏 + 图名区
    top = ey1 + (H - band - (ey1 - ey0)) / 2
    fx0, fy1 = cx - W / 2, top
    fy0, fx1 = fy1 - H, fx0 + W
    m = 10 * sc                                           # 装订边 25 mm、其他 5 mm（按 A3 习惯简化成 10 / 5）
    ix0, iy0, ix1, iy1 = fx0 + 25 * sc, fy0 + 5 * sc, fx1 - 5 * sc, fy1 - 5 * sc
    msp = sh.msp
    msp.add_lwpolyline([(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
    msp.add_lwpolyline([(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)], close=True, dxfattribs=dict(layer="稔田-图框"))
    # 标题栏：底部一条，高 28 mm
    th = 28 * sc
    ty = iy0 + th
    msp.add_line((ix0, ty), (ix1, ty), dxfattribs=dict(layer="稔田-图框"))
    b, fl = key[:3], key[3:]
    # 12-03 晚 用户：图纸项目名称用开颜医疗器械有限公司（法人全称按金蝶 KY 组织）；名字变长，项目栏放宽
    cols = [("项目", "深圳市开颜医疗器械有限公司 稔田厂区"), ("图名", "%s%s平面布置图%s" % (b, CN_FLOOR[fl], fd.get("title_sfx", ""))), ("图号", NO[key]),
            ("比例", "1:%d @A3" % sc), ("日期", DATE), ("版本", "v%s" % DATE), ("阶段", "规划方案（非施工图）")]
    widths = [0.25, 0.22, 0.10, 0.09, 0.10, 0.10, 0.14]
    x = ix0
    tw = ix1 - ix0
    for (k, v), f in zip(cols, widths):
        w = tw * f
        if x > ix0:
            msp.add_line((x, iy0), (x, ty), dxfattribs=dict(layer="稔田-图框细线"))
        sh.text(k, x + 2 * sc, ty - 3 * sc, 2.6 * sc, "稔田-说明", align=TextEntityAlignment.TOP_LEFT)
        hh = 4.2 * sc if k in ("项目", "图名") else 3.4 * sc
        while text_w(v, hh) > w - 4 * sc and hh > 2.2 * sc:
            hh -= 0.2 * sc
        sh.text(v, x + w / 2, iy0 + 11 * sc, hh, "稔田-说明")
        x += w
    # 图名（图中下方）
    tcx = (ix0 + 50 * sc + ix1 - fd["notes_w"] * sc) / 2 if fd.get("notes_w") else cx   # 12-02 说明栏加宽时图名往左让
    sh.text("%s%s平面布置图%s" % (b, CN_FLOOR[fl], fd.get("title_sfx", "")), tcx, ty + 7.6 * sc, 5.5 * sc, "稔田-说明", align=TextEntityAlignment.BOTTOM_CENTER)
    msp.add_line((tcx - 34 * sc, ty + 6.4 * sc), (tcx + 34 * sc, ty + 6.4 * sc), dxfattribs=dict(layer="稔田-图框"))
    sh.text("LAYOUT PLAN  ·  1:%d @A3" % sc, tcx, ty + 2.4 * sc, 2.8 * sc, "稔田-说明", align=TextEntityAlignment.BOTTOM_CENTER)
    # 层高表（左下）
    s = fd["shell"]
    hs = HEIGHTS[key]
    rows = [("建筑面积", "%.0f ㎡" % (s["W"] * s["D"])), ("层高", "%d mm" % hs[0]), ("主梁底", "%d mm" % hs[1]), ("副梁底", "%d mm" % hs[2])]
    rw, rh = 50 * sc, 6 * sc
    tx0, ty0 = ix0, ty
    for i, (k, v) in enumerate(reversed(rows)):
        y = ty0 + i * rh
        msp.add_lwpolyline([(tx0, y), (tx0 + rw, y), (tx0 + rw, y + rh), (tx0, y + rh)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
        msp.add_line((tx0 + 18 * sc, y), (tx0 + 18 * sc, y + rh), dxfattribs=dict(layer="稔田-图框细线"))
        sh.text(k, tx0 + 9 * sc, y + rh / 2, 2.6 * sc, "稔田-说明")
        sh.text(v, tx0 + 34 * sc, y + rh / 2, 2.6 * sc, "稔田-说明")
    # 说明（右下）
    items = ["结构底图（墙柱、门窗、楼梯、外尺寸、窗台高）取自装修公司实测原始平面图 V.1（2026-11-13），沿用原图层。",
             "「稔田-」图层为本规划方案；面积、尺寸按隔墙中心线（mm），虚线为地面划线区（不砌墙）。"]
    items += fd.get("notes", [])[:fd.get("n_notes", 1)]
    if fd.get("cad"):
        items.append("隔墙、门按装修公司平面布置图还原，含本方案改动。")
    items.append("规划布置图，不作施工图；放线前现场复核。")
    fh = 2.0 * sc
    nx0 = ix1 - fd.get("notes_w", 158) * sc                                  # 11-21 说明栏加宽（原 128），左边到图名右边为止
    maxw = ix1 - 2 * sc - nx0
    lines = ["说明："]
    for i, it in enumerate(items):
        cur, pre = "", "%d. " % (i + 1)
        for ch in it:
            if text_w(pre + cur + ch, fh) * 1.5 > maxw:           # 11-21 黑体按字高算实际比 text_w 估的宽约 1.4 倍（预览里说明排出了图框）
                lines.append(pre + cur)
                cur, pre = "", "    "
            cur += ch
        lines.append(pre + cur)
    for i, n in enumerate(lines):
        sh.text(n, nx0, ty + (1.5 + 2.8 * (len(lines) - 1 - i)) * sc, fh, "稔田-说明", align=TextEntityAlignment.BOTTOM_LEFT)
    top_notes = ty + (1.5 + 2.8 * len(lines)) * sc
    # 指北（图左 = 北）
    ax, ay = ix1 - 18 * sc, iy1 - 16 * sc
    r = 7 * sc
    msp.add_circle((ax, ay), r, dxfattribs=dict(layer="稔田-说明"))
    msp.add_solid([(ax - r, ay), (ax + r * 0.5, ay + r * 0.28), (ax + r * 0.5, ay - r * 0.28)], dxfattribs=dict(layer="稔田-说明"))
    sh.text("北", ax - r - 3 * sc, ay, 3.2 * sc, "稔田-说明")
    return (fx0, fy0, fx1, fy1), sc


def cover(msp, doc, x0, y1, sc, sheets):
    """图纸目录 + 图层说明，一张 A3 框。施工图模式不出（整套目录由 make_permit_cd.py 出）。"""
    if CD:
        return
    W, H = A3[0] * sc, A3[1] * sc
    fx0, fy1 = x0, y1
    fx1, fy0 = fx0 + W, fy1 - H
    msp.add_lwpolyline([(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
    ix0, iy0, ix1, iy1 = fx0 + 25 * sc, fy0 + 5 * sc, fx1 - 5 * sc, fy1 - 5 * sc
    msp.add_lwpolyline([(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)], close=True, dxfattribs=dict(layer="稔田-图框"))

    def T(s, x, y, h, align=TextEntityAlignment.BOTTOM_LEFT):
        t = msp.add_text(s, height=h, dxfattribs=dict(layer="稔田-说明", style="RT_HEI", width=0.8))
        t.set_placement((x, y), align=align)
    T("深圳市开颜医疗器械有限公司 稔田厂区 · 各楼层平面布置图（规划方案）", (ix0 + ix1) / 2, iy1 - 22 * sc, 8 * sc, TextEntityAlignment.MIDDLE_CENTER)
    T("版本 v%s　结构底图：装修公司实测原始平面图 V.1（2026-11-13）" % DATE, (ix0 + ix1) / 2, iy1 - 33 * sc, 3.6 * sc, TextEntityAlignment.MIDDLE_CENTER)
    y = iy1 - 52 * sc
    T("图纸目录", ix0 + 15 * sc, y, 5 * sc)
    for i, (k, s) in enumerate(sheets):
        T("%s　　%s%s平面布置图　　1:%d @A3" % (NO[k], k[:3], CN_FLOOR[k[3:]], s), ix0 + 18 * sc, y - (10 + 8 * i) * sc, 3.6 * sc)
    y2 = y
    xL = ix0 + 190 * sc
    T("图层", xL, y2, 5 * sc)
    rows = [("01-、1-、03- 等原图层", "装修公司原图层：现有结构、门窗、楼梯、外尺寸、窗高 CH / 窗台高 LD"),
            ("稔田-新建隔墙", "本方案隔墙（双线，含沿用装修布置图的隔墙）"),
            ("稔田-装配式隔墙", "装配式可拆装隔墙（岩棉夹芯板）"),
            ("稔田-玻璃隔断 / 其它隔断", "玻璃隔断；装修布置图上的其它单线隔断"),
            ("稔田-围网隔断", "围网 / 玻璃隔断（生产区不当通道）"),
            ("稔田-新开门洞", "外墙新开门洞（连廊 AGV 门）"),
            ("稔田-门 / 快速门卷帘", "门扇及开启线；快速门、卷闸门"),
            ("稔田-房间名称", "房间名、面积（按墙中心线）"),
            ("稔田-划线区", "不砌墙的分区、通道（地面划线）"),
            ("稔田-产线台 / 设备 / 货架 / 家具", "产线台、设备、货架、办公家具"),
            ("稔田-尺寸", "房间开间进深、通道宽、货架巷道、机台间隔（mm）"),
            ("稔田-AMR路线", "AMR 环线、对接台、充电位（地面标线）")]
    for i, (a, b) in enumerate(rows):
        T(a, xL + 3 * sc, y2 - (10 + 8 * i) * sc, 3.0 * sc)
        T(b, xL + 58 * sc, y2 - (10 + 8 * i) * sc, 3.0 * sc)
    T("注：本套为规划布置图，用于各部门确认和装修深化，不作施工图；放线前按现场复核。图左为北（各张右上角指北）。",
      ix0 + 15 * sc, iy0 + 12 * sc, 3.2 * sc)


# ---------------------------------------------------------------- 底图里要拆的东西（12-04）
# 12-04 用户看新建墙体图 28栋2F 东南角「这个区域里面的东西不是都要拆除吗」：底图是实测图整张照搬的，要拆的原有墙、门、洁具也画着。
# 新建墙体图、平面布置图画的是改完以后的样子，底图里要拆的东西去掉（strip_demolished）；拆除墙体图要画原样，不调。
# 下面几个原在 make_permit_walls.py，拆除墙体图和这里共用同一套算法，挪过来。
PLAN_WALL_LAYERS = ["稔田-新建隔墙", "稔田-装配式隔墙", "稔田-玻璃隔断", "稔田-其它隔断", "稔田-防火墙", "稔田-洁净隔墙", "稔田-原墙洁净覆板", "稔田-井道隔墙"]
BASE_WALL = "01-原建筑墙、柱"
# 自动比较抓不到的（原有墙上的门、窗把墙断成小段；核心筒墙上新开的门），按定版手工补；replace = 这一块里自动算出的碎段不再单独标、整段拆
MANUAL_DEMO = {
    "28栋1F": [dict(rect=[9.17, 3.74, 17.32, 3.99], label="原 AMR 间北墙连门整段拆除 8150（12-03 定，同匠芯拆除图）", replace=True)],
    # 只标小间带窗西隔墙和带门南隔墙。第二跑、平台边线和楼梯间外围不在拟拆范围。
    "26栋1F": [
        dict(rect=[2.61, 2.22, 2.73, 3.98], label="拟拆1760含窗", replace=True, at=(2.21, 3.06)),
        dict(rect=[2.61, 2.10, 6.51, 2.22], label="拟拆3900含门", replace=True, at=(3.39, 1.18)),
    ],
    # 26栋3F 茶水间门（卫生间前室东墙开门洞 820）12-16 用户定茶水间不要门，取消
    # 12-16 晚 26栋3F 套用 28栋2F：南楼梯门挪到楼梯间东墙（通更衣区，同 28栋2F），东墙开门洞；北墙原门洞封堵（新建墙体图）
    "26栋3F": [dict(rect=[8.92, 1.513, 9.10, 3.013], label="楼梯间东墙开门洞 1500（南楼梯门挪到这里通更衣区，同 28栋2F；北墙原门洞封堵）", replace=True)],
}
# 整块拆的范围（局部坐标 lx0, ly0, lx1, ly1）：里面外墙、柱子以外的底图实体全删（隔断、门、洁具、标注）
DEMO_BLOCK = {"28栋2F": [[17.86, 0.21, 26.48, 4.06]]}      # 东南角原有卫生间（同装修公司 11-30 拆除图），改成老化房
# 底图墙线不动的段：26栋1F 办公室（南）北墙的原有洞口和定版洞口逐段比（make_permit_walls.EXIST_OPEN），新建墙体图另画封堵 / 改窗
STRIP_KEEP = {"26栋1F": [[9.18, 3.93, 15.93, 4.15]]}
STRIP_DOOR_LAYERS = {"01-原建筑门窗", "03-平面门"}
# 12-16 晚 底图原有门要去掉的位置（门洞已封堵，门挪走）：26栋3F 南楼梯北墙原门（门挪到楼梯间东墙，同 28栋2F）
STRIP_DOORS = {"26栋3F": [[6.95, 3.0, 8.75, 4.3]]}


def clean_shower_base(sh, key, base):
    """只清理方案图重复的实测门符号。原门及墙体保留在拆改底图，防火分隔待核。"""
    if key == "28栋2F":
        for e in base:
            if e.is_alive and e.dxftype() == "DIMENSION" and e.dxf.layer == "01-原建筑墙、柱":
                x, y = to_local(sh, e.dxf.text_midpoint.x, e.dxf.text_midpoint.y)
                if 10.4 < x < 10.5 and 3.4 < y < 3.6 and abs(e.get_measurement() - 2500) < 1:
                    sh.msp.delete_entity(e)  # 实测旧尺寸穿过拟装设备，原始图与拆改图照留
        return
    sw = stair_shower(key, _wms())
    if not sw:
        return
    for e in base:
        if not e.is_alive:
            continue
        if e.dxftype() == "MTEXT" and e.dxf.layer == "GB-文字":
            x, y = to_local(sh, e.dxf.insert.x, e.dxf.insert.y)
            if 3 < x < 4 and 2 < y < 4 and "2000" in e.plain_text() and "门槛" not in e.plain_text():
                sh.msp.delete_entity(e)  # 小间原门及门高只保留在原始、拆改底图
            elif 0 < x < 2 and abs(y) < 0.25 and "门槛抬高150" in e.plain_text():
                e.dxf.insert = sh.P(0.78, -0.16)
                e.dxf.rotation = 90
            continue
        if e.dxf.layer == BASE_WALL and e.dxftype() == "LWPOLYLINE":
            # 原洞门框的 U 形线跨越门口，墙头、柱边另有独立实体，均保留。
            a, y, b, _ = sw["seg"]
            pts = [to_local(sh, *p) for p in e.get_points("xy")]
            if (len(pts) == 4 and all(abs(v-y) <= 0.061 for _, v in pts)
                    and abs(min(u for u, _ in pts)-a) < 0.002 and abs(max(u for u, _ in pts)-b) < 0.002):
                sh.msp.delete_entity(e)
            continue
        if e.dxf.layer != "03-平面门" or e.dxftype() not in ("ARC", "LWPOLYLINE"):
            continue
        bounds = bbox.extents([e])
        if not bounds.has_data:
            continue
        x0, y1 = to_local(sh, bounds.extmin.x, bounds.extmin.y)
        x1, y0 = to_local(sh, bounds.extmax.x, bounds.extmax.y)
        if (0.58 < x0 <= x1 < 1.92 and 3.29 < y0 <= y1 < 4.02 or
                2.98 < x0 <= x1 < 3.92 and 2.19 < y0 <= y1 < 3.1 or
                12.08 < x0 <= x1 < 13.12 and 4 < y0 <= y1 < 5.05):
            sh.msp.delete_entity(e)


def to_local(sh, x, y):
    return ((y - sh.yb) / 1000.0, (sh.xr - x) / 1000.0)


def ent_lines(ents, layer):
    """原图某图层的直线段（局部坐标前的图上坐标）"""
    out = []
    for e in ents:
        if e.dxf.layer != layer:
            continue
        t = e.dxftype()
        if t == "LINE":
            out.append([(e.dxf.start[0], e.dxf.start[1]), (e.dxf.end[0], e.dxf.end[1])])
        elif t == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in e.get_points("xy")]
            if e.closed and pts:
                pts.append(pts[0])
            out += [[a, b] for a, b in zip(pts, pts[1:])]
    return out


def col_polys(sh, ents):
    polys = []
    for e in ents:
        if e.dxftype() != "HATCH" or e.dxf.layer != "01-原建筑墙、柱填充":
            continue
        for path in e.paths:
            vs = [(v[0], v[1]) for v in getattr(path, "vertices", [])]
            vs += [(getattr(ed, q)[0], getattr(ed, q)[1]) for ed in getattr(path, "edges", []) for q in ("start",) if hasattr(ed, q)]
            if len(vs) >= 3:
                p = Polygon([to_local(sh, x, y) for x, y in vs])
                if p.is_valid and p.area > 0.05:
                    polys.append(p)
    return polys


def core_rects(key, fd):
    if key in FU.FLOORS:
        out = []
        for c in FU.FLOORS[key].get("cores", []):
            q = c.get("rect") or (c.get("rects") or [None])[0]
            if q:
                out.append(q)
            for qq in c.get("rects", []) or []:
                out.append(qq)
        return out
    CORE_NM = ("洗手间", "卫生间", "男卫", "女卫", "楼梯", "货梯", "电梯", "电房", "配电")
    return [q for r in fd["rooms"] if r.get("core") or any(s in r["name"] for s in CORE_NM) for q in r["rects"]]


def plan_walls(sh, ents):
    """本方案画出来的墙（draw_floor 画的墙轮廓 + 1F 防火墙 / 洁净隔墙 / 玻璃的折线）→ ({图层: [多边形]}, 合并)"""
    by_layer = defaultdict(list)
    for e in ents:
        if e.dxf.layer in PLAN_WALL_LAYERS and e.dxftype() == "LWPOLYLINE":
            pts = [to_local(sh, x, y) for x, y in e.get_points("xy")]
            if e.closed and len(pts) >= 3:
                p = Polygon(pts).buffer(0)
            elif len(pts) >= 2:
                p = LineString(pts).buffer(0.06, cap_style="flat")
            else:
                continue
            if not p.is_empty:
                by_layer[e.dxf.layer].append(p)
    final = unary_union([p for v in by_layer.values() for p in v]) if by_layer else Polygon()
    return by_layer, final


def demo_geom(sh, key, fd, ents, final):
    """要拆的原有墙：实测图墙线两边各 0.13 m（两线之间连成墙带），往里收 0.09 m（两条墙线之间的实体留下），
    去掉外墙带、柱子、核心筒，再减去定版的墙（放宽 0.15 m）。拆除墙体图和 strip_demolished 共用。"""
    ex_lines = [LineString([to_local(sh, *a), to_local(sh, *b)]) for a, b in ent_lines(ents, BASE_WALL)]
    ex_lines = [l for l in ex_lines if l.length > 0.05]
    existing = unary_union([l.buffer(0.13, cap_style="flat") for l in ex_lines]) if ex_lines else Polygon()
    s = fd["shell"]
    Wd, Dp = s["W"], s["D"]
    band = sbox(-2, -2, Wd + 2, Dp + 2).difference(sbox(0.45, 0.45, Wd - 0.45, Dp - 0.45))
    cols = unary_union([p.buffer(0.08) for p in col_polys(sh, ents)] or [Polygon()])
    cores = unary_union([sbox(*q).buffer(0.32, join_style="mitre") for q in core_rects(key, fd)] or [Polygon()])
    ex_in = existing.buffer(-0.09).difference(band).difference(cols).difference(cores)
    return dict(existing=existing, band=band, cols=cols, cores=cores, demo=ex_in.difference(final.buffer(0.15)))


def demo_piece_ok(g):
    """够墙厚、够长的才算一段拆墙 → 长度，不算返回 None"""
    if g.is_empty or g.area < 0.03:
        return None
    xs = list(g.minimum_rotated_rectangle.exterior.coords)
    L = max(math.dist(xs[0], xs[1]), math.dist(xs[1], xs[2]))
    return L if L >= 0.4 and g.area / L >= 0.07 else None


def base_by_sheet(msp, keys):
    """xref 拷进来的底图实体按张分（和 main 里挑原图实体同一个判法）；要在画任何本方案实体之前调"""
    out = defaultdict(list)
    for e in msp:
        lay = e.dxf.layer
        if lay not in KEEP and not (lay in KEEP_INSERT_ONLY and e.dxftype() == "INSERT"):
            continue
        p = anchor(e)
        if p is None:
            continue
        for k in keys:
            b = SHEET_BOX[k]
            if b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]:
                out[k].append(e)
                break
    return out


def strip_demolished(sh, key, fd, base, final, skip=None):
    """底图里要拆的东西去掉（只给新建墙体图、平面布置图用）：
      · 要拆的原有墙（demo_geom 同拆除墙体图，外加 MANUAL_DEMO 整段拆的、DEMO_BLOCK 整块拆的）：墙线剪掉；
        剪剩 < 0.16 m 的碎头、两头都不挨别的墙线的墙头短线删掉；留下的墙线上，被拆的墙断开的缺口（≤ 0.6 m）补上；
        墙上新开门洞（剪断处两条平行墙线）补墙头线；
      · 要拆的墙上的原有门窗（门窗图层，不挨定版墙、不在外墙上）删掉；
      · DEMO_BLOCK 里外墙、柱子以外的底图实体全删。
    base = 这张底图在 msp 里的实体（base_by_sheet）；final = 本方案的墙（plan_walls）。返回统计。"""
    G = demo_geom(sh, key, fd, base, final)
    clean_shower_base(sh, key, base)
    clean_toilet_base(sh, key, base, fd["doors"])
    n_sd = 0
    for q in STRIP_DOORS.get(key, []):                     # 门洞封堵、门挪走的：底图门扇整樘去掉
        zq = sbox(*q)
        for e in list(base):
            if not e.is_alive or e.dxf.layer not in STRIP_DOOR_LAYERS:
                continue
            try:
                ext = bbox.extents([e])
            except Exception:
                continue
            if not ext.has_data:
                continue
            (a0, a1), (b0, b1) = to_local(sh, ext.extmin.x, ext.extmin.y), to_local(sh, ext.extmax.x, ext.extmax.y)
            if zq.contains(sbox(min(a0, b0), min(a1, b1), max(a0, b0) + 1e-4, max(a1, b1) + 1e-4)):
                sh.msp.delete_entity(e)
                n_sd += 1
    if isinstance(base, list):
        base[:] = [e for e in base if e.is_alive]          # 调用方后面还用这份列表
    s = fd["shell"]
    Wd, Dp = s["W"], s["D"]
    band_t = sbox(-2, -2, Wd + 2, Dp + 2).difference(sbox(0.25, 0.25, Wd - 0.25, Dp - 0.25))   # 外墙（含内皮线）
    cols_raw = unary_union([p.buffer(0.02) for p in col_polys(sh, base)] or [Polygon()])   # 放 2 cm：柱边线不算在要剪的范围里
    cores_raw = unary_union([sbox(*q) for q in core_rects(key, fd)] or [Polygon()])
    keep_z = unary_union([sbox(*q) for q in STRIP_KEEP.get(key, [])] or [Polygon()])       # 这里的墙线不动
    skip_z = unary_union([keep_z] + ([skip] if skip is not None else []))                    # 这里的拆墙段不算（原有洞口逐段比的墙）
    pieces = [g for g in getattr(G["demo"], "geoms", [G["demo"]]) if demo_piece_ok(g) and not skip_z.contains(g)]
    grown = unary_union([g.buffer(0.15, join_style="mitre") for g in pieces] or [Polygon()]).intersection(G["existing"].buffer(-0.07))
    blocks = unary_union([sbox(*q) for q in DEMO_BLOCK.get(key, [])] or [Polygon()])
    manual = unary_union([sbox(*m["rect"]).buffer(0.05, join_style="mitre") for m in MANUAL_DEMO.get(key, []) if m.get("replace")] or [Polygon()])
    # 12-07 晚 MANUAL_DEMO 整段拆的不扣核心筒（26栋1F 楼梯下小间西墙在楼梯间里）；自动找的拆墙段、整块拆除区照旧扣
    Z = unary_union([unary_union([grown, blocks]).difference(cores_raw), manual]).difference(final.buffer(0.03)).difference(band_t).difference(cols_raw)
    Z = Z.difference(keep_z)
    stat = defaultdict(int)
    if Z.is_empty:
        return dict(stat)
    msp = sh.msp
    Zb = Z.buffer(0.03)
    near = Z.buffer(0.8)
    near2 = Z.buffer(2.0)
    fin = final.buffer(0.03)
    doors_seen = []   # (门窗外框, 删了没有)：删掉的门旁边的门高标注跟着删

    def lbox(e):
        try:
            ext = bbox.extents([e])
        except Exception:
            return None
        if not ext.has_data:
            return None
        (a0, a1), (b0, b1) = to_local(sh, ext.extmin.x, ext.extmin.y), to_local(sh, ext.extmax.x, ext.extmax.y)
        return sbox(min(a0, b0), min(a1, b1), max(a0, b0) + 1e-4, max(a1, b1) + 1e-4)

    def attrs(e):
        return {k: v for k, v in e.dxfattribs().items() if k in ("layer", "color", "linetype", "lineweight", "ltscale", "true_color")}

    kept = []      # [LineString, attrs, 是否新加, 原实体或 None]：剪过 / 附近的墙线，连通、补缺口用
    cut_ends = []  # (点, 所在线方向)
    for e in base:
        lay, t = e.dxf.layer, e.dxftype()
        if lay == BASE_WALL and t == "LINE":
            a, b = to_local(sh, e.dxf.start[0], e.dxf.start[1]), to_local(sh, e.dxf.end[0], e.dxf.end[1])
            ls = LineString([a, b])
            if ls.length < 1e-4 or not ls.intersects(near):
                continue
            if ls.intersection(Z).length < 1e-4:
                kept.append([ls, attrs(e), False, e])
                continue
            rest = ls.difference(Z)
            at = attrs(e)
            stat["墙线剪"] += 1
            frags = []
            for g in getattr(rest, "geoms", [rest]):
                if g.is_empty or g.geom_type != "LineString":
                    continue
                p0, p1 = g.coords[0], g.coords[-1]
                cuts = [p for p in (p0, p1) if min(math.dist(p, a), math.dist(p, b)) > 1e-3]
                if g.length < 0.16 and cuts:
                    continue                                  # 剪剩的碎头
                frags.append(g)
                d = (p1[0] - p0[0], p1[1] - p0[1])
                cut_ends += [(p, d) for p in cuts]
            if not frags:
                msp.delete_entity(e)
            for i_, g in enumerate(frags):
                if i_ == 0:                                   # 第一段就地改原线（画图次序不变：底图墙线还压在本方案的墙下面）
                    (x0, y0), (x1, y1) = g.coords[0], g.coords[-1]
                    e.dxf.start, e.dxf.end = sh.P(x0, y0), sh.P(x1, y1)
                    kept.append([g, at, False, e])
                else:
                    kept.append([g, at, True, None])
            continue
        if lay == "01-原建筑墙、柱填充":
            continue
        P = lbox(e)
        if P is None or not P.intersects(near):
            if P is not None and lay in STRIP_DOOR_LAYERS and P.intersects(near2):
                doors_seen.append((P, False))
            continue
        if not blocks.is_empty and blocks.buffer(0.05).contains(P) and not band_t.contains(P.centroid):   # 贴外墙的洁具也算；外墙线、窗不动
            msp.delete_entity(e)
            stat["整块拆除区实体"] += 1
            if lay in STRIP_DOOR_LAYERS:
                doors_seen.append((P, True))
        elif t == "MTEXT" and not manual.is_empty and manual.buffer(0.6).contains(Point(*to_local(sh, e.dxf.insert[0], e.dxf.insert[1]))) and re.match(r"\s*(CH|LD)\s*[:：]", e.text or ""):
            msp.delete_entity(e)                              # 12-07 晚 整段拆的墙上原有窗的窗台高 / 窗高标注（楼梯下小间西墙小窗 CH1080）
            stat["拆墙上的窗标注"] += 1
        elif lay == BASE_WALL and Zb.intersection(P).area >= 0.9 * P.area:   # 墙图层上的门框、小折线（墙带拐角处差一点点，不要求整个包住）
            msp.delete_entity(e)
            stat["墙图层其它"] += 1
        elif lay in STRIP_DOOR_LAYERS and P.intersects(Z.buffer(0.1)) and not P.intersects(fin) and not band_t.contains(P.centroid):
            msp.delete_entity(e)
            stat["拆墙上的门窗"] += 1
            doors_seen.append((P, True))
        elif lay in STRIP_DOOR_LAYERS:
            doors_seen.append((P, False))
        elif lay == BASE_WALL and t == "LWPOLYLINE":
            pts = [to_local(sh, x, y) for x, y in e.get_points("xy")]
            if e.closed and pts:
                pts.append(pts[0])
            for p, q in zip(pts, pts[1:]):
                if math.dist(p, q) > 1e-4:
                    kept.append([LineString([p, q]), None, False, None])   # 只作连通判断
    # 删掉的门窗旁边的门高 / 窗高标注（H:2000MM、CH / LD）：离它最近的门窗删了就跟着删
    if any(r_ for _, r_ in doors_seen):
        Zt = Z.buffer(1.2)
        for e in base:
            if not e.is_alive or e.dxftype() not in ("TEXT", "MTEXT") or e.dxf.layer not in ("I-04-文字标注", "GB-文字"):
                continue
            txt = (e.dxf.text if e.dxftype() == "TEXT" else e.text).upper()
            if not re.match(r"\s*(H|CH|LD)\s*[:：]", txt):
                continue
            pt = Point(to_local(sh, e.dxf.insert[0], e.dxf.insert[1]))
            if not pt.intersects(Zt):
                continue
            dd, rr = min(((P.distance(pt), r_) for P, r_ in doors_seen), key=lambda v: v[0])
            if rr and dd <= 0.8:
                msp.delete_entity(e)
                stat["门窗标注"] += 1
    # 新开门洞 / 墙截短：剪断处两条平行墙线之间补墙头线
    used = set()
    for i, (p, d) in enumerate(cut_ends):
        if i in used:
            continue
        L = math.hypot(*d) or 1.0
        u = (d[0] / L, d[1] / L)
        best = None
        for j, (q, d2) in enumerate(cut_ends):
            if j <= i or j in used:
                continue
            L2 = math.hypot(*d2) or 1.0
            if abs(u[0] * d2[1] / L2 - u[1] * d2[0] / L2) > 0.05:     # 不平行
                continue
            v = (q[0] - p[0], q[1] - p[1])
            dist = math.hypot(*v)
            if 0.04 <= dist <= 0.4 and abs(v[0] * u[0] + v[1] * u[1]) < 0.01 and (best is None or dist < best[1]):
                best = (j, dist, q)
        if best:
            used |= {i, best[0]}
            at = next(k[1] for k in kept if k[1] and k[0].distance(Point(p)) < 1e-3)
            kept.append([LineString([p, best[2]]), at, True, None])
            stat["补墙头"] += 1
            if os.environ.get("RT_STRIP_DEBUG"):
                say("      补墙头", key, (round(p[0], 3), round(p[1], 3)), (round(best[2][0], 3), round(best[2][1], 3)))
    # 被拆的墙断开的缺口补上：同一条线上相邻两段，缺口 ≤ 0.6 m 且挨着拆掉的范围
    Zg = Z.buffer(0.2)
    groups = defaultdict(list)
    for k in kept:
        (x0, y0), (x1, y1) = k[0].coords[0], k[0].coords[-1]
        if k[1] is None:
            continue
        if abs(y1 - y0) < 0.002:
            groups[("h", round((y0 + y1) / 2 / 0.004))].append((min(x0, x1), max(x0, x1), (y0 + y1) / 2, k))
        elif abs(x1 - x0) < 0.002:
            groups[("v", round((x0 + x1) / 2 / 0.004))].append((min(y0, y1), max(y0, y1), (x0 + x1) / 2, k))
    for (o, _), segs in groups.items():
        segs.sort(key=lambda r: r[0])
        reach = -1e9
        prev = None
        for r in segs:
            if prev is not None and 0.005 < r[0] - reach <= 0.6:
                c = r[2]
                gap = LineString([(reach, c), (r[0], c)] if o == "h" else [(c, reach), (c, r[0])])
                if gap.intersects(Zg) and gap.intersection(cols_raw).length < 0.5 * gap.length:   # 柱子断开的墙面线不补
                    kept.append([gap, r[3][1], True, None])
                    stat["补缺口"] += 1
                    if os.environ.get("RT_STRIP_DEBUG"):
                        say("      补缺口", key, [tuple(round(v, 3) for v in c_) for c_ in gap.coords])
            if r[1] > reach:
                reach, prev = r[1], r
    # 墙头短线：两头都不挨别的墙线 → 删
    for _ in range(2):
        for k in kept:
            ls, at, new, ent = k
            if at is None or ls.length > 0.4 or not ls.intersects(Z.buffer(0.3)) or k[1] == "x":
                continue
            ends = [ls.coords[0], ls.coords[-1]]
            if not any(any(o is not k and o[1] != "x" and o[0].distance(Point(p)) < 0.005 for o in kept) for p in ends):
                if ent is not None:
                    msp.delete_entity(ent)
                k[1] = "x"
                stat["孤立墙头"] += 1
                if os.environ.get("RT_STRIP_DEBUG"):
                    say("      孤立墙头", key, [tuple(round(v, 3) for v in c_) for c_ in ls.coords])
    for ls, at, new, ent in kept:
        if new and at not in (None, "x"):
            (x0, y0), (x1, y1) = ls.coords[0], ls.coords[-1]
            msp.add_line(sh.P(x0, y0), sh.P(x1, y1), dxfattribs=at)
    return dict(stat)


# ---------------------------------------------------------------- 主程序
def anchor(e):
    t = e.dxftype()
    try:
        if t == "LINE":
            return e.dxf.start
        if t == "LWPOLYLINE":
            return e.get_points("xy")[0]
        if t in ("INSERT", "TEXT", "MTEXT", "ATTDEF"):
            return e.dxf.insert
        if t in ("CIRCLE", "ARC"):
            return e.dxf.center
        if t == "DIMENSION":
            return e.dxf.defpoint
        b = bbox.extents([e])
        return b.center if b.has_data else None
    except Exception:
        return None


def main():
    say("读原图", SRC)
    src = ezdxf.readfile(SRC)
    smsp = src.modelspace()
    picked = defaultdict(list)
    for e in smsp:
        lay = e.dxf.layer
        if lay not in KEEP and not (lay in KEEP_INSERT_ONLY and e.dxftype() == "INSERT"):
            continue
        p = anchor(e)
        if p is None:
            continue
        for k, b in SHEET_BOX.items():
            if b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]:
                picked[k].append(e)
                break
    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.header["$INSUNITS"] = 4
    doc.styles.add("RT_HEI", font="simhei.ttf")
    doc.styles.add("RT_NUM", font="arial.ttf")
    for name, col, lt, lw in LAYERS:
        doc.layers.add(name, color=col, linetype=lt, lineweight=lw)
    ds = doc.dimstyles.new("RT_DIM")
    ds.dxf.dimtxt = 200
    ds.dxf.dimasz = 100
    ds.dxf.dimtsz = 80                                    # 斜短线
    ds.dxf.dimexe = 80
    ds.dxf.dimexo = 60
    ds.dxf.dimgap = 40
    ds.dxf.dimdec = 0
    ds.dxf.dimtad = 1
    ds.dxf.dimtih = 0
    ds.dxf.dimtoh = 0
    ds.dxf.dimclrd = 1
    ds.dxf.dimclre = 1
    ds.dxf.dimclrt = 1
    ds.dxf.dimlfac = 1
    ds.dxf.dimtxsty = "RT_NUM"
    msp = doc.modelspace()
    loader = xref.Loader(src, doc, conflict_policy=xref.ConflictPolicy.KEEP)
    # xref.Loader 按过滤函数取实体：用 handle 集合
    hs = {k: {e.dxf.handle for e in v} for k, v in picked.items() if k in ORDER}        # 11-21 只出一张时不带别的楼层的底图
    allh = set().union(*hs.values())
    loader.load_modelspace(filter_fn=lambda e: e.dxf.handle in allh)
    loader.execute()
    say("沿用原图实体 %d（%s）" % (len(allh), "、".join("%s %d" % (k, len(hs[k])) for k in ORDER)))
    base = base_by_sheet(msp, ORDER)                     # 12-04 晚 拷进来的底图实体按张分（要拆的去掉）
    sheets = []
    allx0, ally1 = 1e18, -1e18
    for k in ORDER:
        n0 = len(msp)
        sh, fd = draw_floor(doc, msp, k, picked[k], wc_detail=True)
        if k in toilets():
            wc_dimensions.draw(sh, k, fd, toilets()[k], toilet_segments(k))
        # 12-04 晚 底图里要拆的原有墙、门窗、整块拆的卫生间去掉（布置图画的是改完以后）
        say("    %s 底图去掉要拆的：%s" % (k, strip_demolished(sh, k, fd, base[k], plan_walls(sh, list(msp)[n0:])[1])))
        # 核对：本方案的柱子落在原图柱子填充里
        cols = FU.fl_cols(FU.FLOORS[k]) if k in FU.FLOORS else (_wms()["COLS28"] if k == "28栋1F" else _wms()["COLS26"])
        boxes = []
        for e in picked[k]:
            if e.dxftype() == "HATCH" and e.dxf.layer == "01-原建筑墙、柱填充":
                for path in e.paths:
                    xs = [v[0] for v in getattr(path, "vertices", [])] + [getattr(ed, q)[0] for ed in getattr(path, "edges", []) for q in ("start", "end") if hasattr(ed, q)]
                    ys = [v[1] for v in getattr(path, "vertices", [])] + [getattr(ed, q)[1] for ed in getattr(path, "edges", []) for q in ("start", "end") if hasattr(ed, q)]
                    if xs:
                        boxes.append((min(xs), min(ys), max(xs), max(ys)))
        miss = 0
        for q in cols:
            px, py = sh.P((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
            if not any(b[0] - 60 <= px <= b[2] + 60 and b[1] - 60 <= py <= b[3] + 60 for b in boxes):
                miss += 1
        say("    柱子核对：%d 根里 %d 根没落在原图柱子上" % (len(cols), miss))
        assert miss <= 2, "坐标换算不对：" + k
        ext = bbox.extents([e for e in picked[k] if e.dxf.layer in ("01-原建筑墙、柱", "01-平面外尺寸")])
        fr, sc = frame(sh, k, fd, ((ext.extmin.x, ext.extmin.y), (ext.extmax.x, ext.extmax.y)))
        sheets.append((k, sc))
        allx0, ally1 = min(allx0, fr[0]), max(ally1, fr[3])
    say("    底图门窗高度标注换成标高：%s" % elev_base(doc, msp))      # 12-16
    if not ONLY:
        cover(msp, doc, allx0 - A3[0] * 160 - 5000, ally1, 160, sheets)
    import dxf_view
    dxf_view.fit_view(doc)                                 # 12-08 打开即显示全图（原来停在原点，一片空白）
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    doc.saveas(tmp)
    ezdxf.readfile(tmp)                                    # 读得回来再换名
    os.replace(tmp, OUT)
    say("saved", OUT)


if __name__ == "__main__":
    main()
