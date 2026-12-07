# -*- coding: utf-8 -*-
"""各楼层尺寸标注图（11-10：「按商业装修交付标准的精度来标注平面图，间距、长度宽度等等」）。
只读数据，不改别的文件：2F / 3F 取 floors_upper.FLOORS，1F 取 _wms_layout_data.py（仓储系统布局导出）。
出：布局规划/稔田厂区各楼层尺寸标注图_<日期>.pdf（A1 竖版，1:100，矢量，单位 mm；A3 打印正好 1:200），
    效果图/尺寸标注/尺寸_<楼层>.png（看图用）。
标注内容：四边三道尺寸（细部 / 轴线 / 总尺寸）+ 轴号；隔墙房间的开间、进深和门洞定位、门宽；
          设备、产线、货架的外形尺寸和到墙、到柱、相互之间的净距；房间尺寸表、设备尺寸表。
运行：python -X utf8 模型/make_dim_plans.py [楼层名 ...]
"""
import collections
import datetime
import json
import math
import os
import sys

import pymupdf as fitz

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import floors_upper as FU  # noqa: E402

try:
    from i18n_en import en as _en
except Exception:                                        # noqa: BLE001
    _en = None

DATE = datetime.date.today().isoformat()
OUT = os.path.join(ROOT, "布局规划", "稔田厂区各楼层尺寸标注图_%s.pdf" % DATE.replace("-", ""))
PNG_DIR = os.path.join(ROOT, "效果图", "尺寸标注")
FONT_R, FONT_B = r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc"
FR, FB = fitz.Font(fontfile=FONT_R), fitz.Font(fontfile=FONT_B)

MM = 72 / 25.4
SHEET_W, SHEET_H = 594, 841                               # A1 竖版（mm）
SCALE = 100                                               # 1:100 → 1 m = 10 mm
OX, OY_TOP = 162, 78                                      # 建筑西北角外皮在图纸上的位置（mm，自左、自上）
BW, BD, T = 27.0, 50.0, 0.2                               # 建筑外包、外墙厚（m）
XS = [0, 9, 18, 27]
YB = [0, 3.6, 10.7333, 17.8667, 25, 32.1333, 39.2667, 46.4, 50]
AX_X = "①②③④"
AX_Y = "ABCDEFGHJ"
COLS = [(x, y) for x in (9.0, 18.0) for y in YB[1:-1]]
WALL_COLS = [(x, y) for x in (0.38, 26.62) for y in YB[1:-1]]

X = lambda lx: (OX + lx * 1000 / SCALE) * MM
Y = lambda ly: (OY_TOP + (BD - ly) * 1000 / SCALE) * MM
K = 1000 / SCALE * MM                                     # pt / m

C_WALL, C_PART, C_DIM, C_OBJ, C_ZONE, C_TXT, C_AX = (0.12, 0.13, 0.15), (0.1, 0.1, 0.12), (0.05, 0.3, 0.62), (0.42, 0.44, 0.48), (0.6, 0.62, 0.66), (0.08, 0.09, 0.1), (0.75, 0.2, 0.2)
FS_DIM, FS_SM, FS_NAME = 2.0 * MM, 1.7 * MM, 3.0 * MM


def mm(v):
    return "%d" % round(v * 1000)


# ---------------------------------------------------------------- 数据 → 统一的楼层描述
def _wms():
    ns = {"json": json}
    exec(open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), ns)
    return ns["WMS"]


def _upper(name):
    fl = FU.FLOORS[name]
    rooms, zones = [], []
    for c in FU.CORES:
        rooms.append(dict(name=c["name"], rects=c["rects"], doors=c["doors"], core=True))
    for r in fl["rooms"]:
        if FU.room_walled(fl, r):
            rooms.append(dict(name=r["name"], rects=r["rects"], doors=r["doors"], split=r.get("split")))
        else:
            zones.append(dict(name=r["name"], rects=r["rects"]))
    for z in fl.get("zones", []):
        zones.append(dict(name=z["name"], rects=[z["rect"]]))
    for c in FU.corridors(fl):
        zones.append(dict(name=c["name"], rects=c["rects"], quiet=True))
    objs = [dict(name=l["name"], rect=l["rect"], cls="line") for l in fl.get("lines", [])]
    objs += [dict(name=e[0], rect=e[1], cls="equip") for e in fl.get("equip", [])]
    gates = [d for r in fl["rooms"] for d in r["doors"]] + fl.get("open", [])
    return dict(title=FU.FLOOR_TITLES[name], rooms=rooms, zones=zones, objs=objs, extra_walls=FU.fence_lines(fl), gates=gates, ext={},
                src="模型/floors_upper.py")


def _f1_28():
    W = _wms()
    rooms, zones = [], []
    for r in W["ROOMS28"]:
        if r["kind"] in ("wall", "core"):
            rooms.append(dict(name=r["name"], rects=r["rects"], doors=r.get("doors", []), core=r["kind"] == "core"))
        else:
            zones.append(dict(name=r["name"], rects=r["rects"]))
    objs = []
    # 机器人货架按段画（11-16）：无人版分南北两段、中间是北主通道；个别段只有一面、长度短（RACK_SEG_GEO），
    # 一面短时（化学品间：R6 东面）画成两块。原来每排画成从南头到北头的一整条，横穿北主通道
    segs = W.get("RACK_SEGS") or [list(range(len(W["SEGY"])))] * len(W["RACK_CX"])
    geo = W.get("RACK_SEG_GEO") or {}
    for k, cx in enumerate(W["RACK_CX"]):
        fr = W["RACK_FROM"][k]
        for j in segs[k]:
            ov = geo.get("%d:%d" % (k, j)) or {}
            sd = ov.get("sides", W["RACK_SIDES"][k])
            y0 = W["SEGY"][0][0] + (fr - 1) * W["SLOT_PITCH"] if j == 0 else W["SEGY"][j][0]
            y1 = ov.get("y1", W["SEGY"][j][1])
            yW, yE = ov.get("yW", y1), ov.get("yE", y1)
            x0, x1 = cx - (0.665 if "W" in sd else 0), cx + (0.665 if "E" in sd else 0)
            lo = min(yW if "W" in sd else y1, yE if "E" in sd else y1)
            pieces = [(x0, y0, x1, y1)] if lo >= y1 - 1e-6 else [(x0, y0, x1, lo), (x0, lo, cx, y1) if yW > yE else (cx, lo, x1, y1)]
            for q in pieces:
                objs.append(dict(name="机器人货架 R%d" % (k + 1), cls="rack", rect=list(q)))
    for s in W.get("SHELVES28", []):
        objs.append(dict(name=W["SHELF_TYPES"][s["type"]]["name"], rect=s["rect"], cls="shelf", code=s["code"]))
    for p in W.get("FLOOR_PALLETS28", []):
        objs.append(dict(name="地面托盘位", rect=p["rect"], cls="equip"))
    for q in W.get("DESKS28", []):
        objs.append(dict(name="办公桌", rect=q, cls="equip"))
    for v in W["VLIFTS"]:
        if v["b"] == "28":
            q = v["rect"]
            objs.append(dict(name=v["name"], rect=[q[0] - W["WH"]["ox"], q[1] - W["WH"]["oy"], q[2] - W["WH"]["ox"], q[3] - W["WH"]["oy"]], cls="equip"))
    b = next(x for x in W["buildings"] if x["id"] == "28栋")
    return dict(title="28栋 1F · 仓库（智能仓储）", rooms=rooms, zones=zones, objs=objs, extra_walls=[], gates=[], ext=b["open"],
                shell=dict(BW=b["w"], BD=b["d"], XS=[0, 8.81, 17.68, b["w"]], YB=[0, 3.9, 10.76, 17.64, 24.52, 31.4, 38.28, 45.15, b["d"]]), col_rects=W.get("COLS28"),
                src="无人仓储系统 layout.ts → 模型/_wms_layout_data.py")


def _f1_26():
    W = _wms()
    oy = W["B26"]["oy"]
    L = lambda q: [q[0], q[1] - oy, q[2], q[3] - oy]
    rooms = [dict(name=r["name"], rects=[L(q) for q in r["rects"]], doors=[L(d) for d in r.get("doors", [])], core=r["kind"] == "core") for r in W["ROOMS26"]]
    zones = [dict(name=z["name"], rects=[L(z["rect"])]) for z in W["ZONES26"] if z["kind"] != "reserve"]
    zones += [dict(name="预留机位", rects=[L(s_)]) for z in W["ZONES26"] if z["kind"] == "reserve" for s_ in z["slots"]]   # 11-21 预留机位一个一个画
    objs = []
    for c in W["cells"]:
        xa, xb = sorted((c["wx"], c["wx"] + c["d"] * c["L"]))
        objs.append(dict(name="%s %s" % (c["id"], c["kind"]), rect=[xa, c["yc"] - oy - c["W"] / 2, xb, c["yc"] - oy + c["W"] / 2], cls="mach", sched="注塑机 " + c["kind"]))
    for v in W["VLIFTS"]:
        if v["b"] == "26":
            objs.append(dict(name=v["name"], rect=L(v["rect"]), cls="equip"))
    b = next(x for x in W["buildings"] if x["id"] == "26栋")
    return dict(title="26栋 1F · 科孚注塑车间", rooms=rooms, zones=zones, objs=objs, extra_walls=[], gates=[], ext=b["open"],
                shell=dict(BW=b["w"], BD=b["d"], XS=[0, 8.98, 18.0, b["w"]], YB=[0, 4.0, 11.02, 18.02, 25.02, 32.04, 39.04, 46.06, b["d"]]), col_rects=W.get("COLS26"),   # 11-18 按实测
                src="无人仓储系统 layout.ts → 模型/_wms_layout_data.py")


SHEETS = [("26栋1F", _f1_26), ("28栋1F", _f1_28), ("26栋2F", lambda: _upper("26栋2F")), ("26栋3F", lambda: _upper("26栋3F")),
          ("28栋2F", lambda: _upper("28栋2F")), ("28栋3F", lambda: _upper("28栋3F"))]
# 11-17 起楼上各层按装修公司实测平面布置图还原：外形、柱网和原来 27 × 50 的统一结构不一样，尺寸以装修公司原图为准，本图只出 1F
SHEETS = [(k, f) for k, f in SHEETS if FU.FLOORS.get(k, {}).get("source") != "cad"]


# ---------------------------------------------------------------- 画图工具
class Sheet:
    def __init__(self, doc):
        self.pg = doc.new_page(width=SHEET_W * MM, height=SHEET_H * MM)
        self.pg.insert_font(fontname="yh", fontfile=FONT_R)
        self.pg.insert_font(fontname="yhb", fontfile=FONT_B)
        self.sh = self.pg.new_shape()
        self.texts = []                                   # 文字最后写，压在线上面

    def line(self, p, q, col=C_DIM, w=0.35, dash=None):
        self.sh.draw_line(fitz.Point(*p), fitz.Point(*q))
        self.sh.finish(color=col, width=w, dashes=dash, closePath=False)

    def rect(self, q, col=None, fill=None, w=0.35, dash=None):
        """q 是米制 [x0, y0, x1, y1]"""
        self.sh.draw_rect(fitz.Rect(X(q[0]), Y(q[3]), X(q[2]), Y(q[1])))
        self.sh.finish(color=col, fill=fill, width=w, dashes=dash)

    def text(self, x, y, s, fs=FS_DIM, col=C_TXT, bold=False, anchor="m", rot=0, halo=False):
        """x, y 是文字中心（anchor m）/ 左端（l）/ 右端（r）的基线中点，单位 pt；rot=90 竖排（自下往上读）。"""
        w = (FB if bold else FR).text_length(s, fs)
        self.texts.append((x, y, s, fs, col, bold, anchor, rot, w, halo))

    def flush(self):
        self.sh.commit()
        sh = self.pg.new_shape()
        for x, y, s, fs, col, bold, anchor, rot, w, halo in self.texts:
            if halo:
                r = fitz.Rect(x - w / 2 - 1.5, y - fs * 0.62, x + w / 2 + 1.5, y + fs * 0.62) if rot == 0 else fitz.Rect(x - fs * 0.62, y - w / 2 - 1.5, x + fs * 0.62, y + w / 2 + 1.5)
                sh.draw_rect(r)
                sh.finish(color=None, fill=(1, 1, 1), fill_opacity=0.82)
        sh.commit()
        for x, y, s, fs, col, bold, anchor, rot, w, halo in self.texts:
            off = {"m": w / 2, "l": 0, "r": w}[anchor]
            if rot == 0:
                p = fitz.Point(x - off, y + fs * 0.36)
            else:
                p = fitz.Point(x + fs * 0.36, y + off)
            self.pg.insert_text(p, s, fontname="yhb" if bold else "yh", fontsize=fs, color=col, rotate=rot)

    # ---- 尺寸线：pts 是一串米制坐标；horiz=True 时线在 y=at，文字在线的 side 一侧（+1 = 上 / 右）
    def chain(self, pts, at, horiz, side=1, ext_to=None, fs=FS_DIM, col=C_DIM, min_seg=0.045):
        pts = sorted(set(round(p, 4) for p in pts))
        pts = [p for i, p in enumerate(pts) if i == 0 or p - pts[i - 1] > min_seg or i == len(pts) - 1]
        if len(pts) < 2:
            return
        P = (lambda v: (X(v), Y(at))) if horiz else (lambda v: (X(at), Y(v)))
        a, b = P(pts[0]), P(pts[-1])
        self.line(a, b, col, 0.3)
        tk = 1.0 * MM
        for v in pts:
            px, py = P(v)
            self.line((px - tk * 0.7, py + tk * 0.7), (px + tk * 0.7, py - tk * 0.7), col, 0.55)       # 45° 斜短线
            if ext_to is not None:
                e = (px, Y(ext_to)) if horiz else (X(ext_to), py)
                self.line(e, (px, py), col, 0.18)
            else:
                d = 0.9 * MM
                self.line((px, py - d), (px, py + d), col, 0.18) if horiz else self.line((px - d, py), (px + d, py), col, 0.18)
        lvl = 0
        for v0, v1 in zip(pts, pts[1:]):
            s = mm(v1 - v0)
            w = FR.text_length(s, fs)
            tight = (v1 - v0) * K < w + 1.5
            lvl = (lvl % 2 + 1) if tight else 0            # 挤不下的错开两层
            d = fs * (0.75 + 1.05 * lvl)
            c = (v0 + v1) / 2
            if horiz:
                self.text(X(c), Y(at) - side * d, s, fs, col, halo=ext_to is None)
            else:
                self.text(X(at) + side * d, Y(c), s, fs, col, rot=90, halo=ext_to is None)


def seg_cut(a, b, cuts):
    out, cur = [], a
    for c0, c1 in sorted(cuts):
        if c1 <= cur or c0 >= b:
            continue
        if c0 > cur:
            out.append((cur, c0))
        cur = max(cur, c1)
    if cur < b:
        out.append((cur, b))
    return out


def door_axis(d):
    """门 → (水平?, 所在坐标, 起, 止)"""
    h = abs(d[1] - d[3]) < 0.01
    return (True, d[1], min(d[0], d[2]), max(d[0], d[2])) if h else (False, d[0], min(d[1], d[3]), max(d[1], d[3]))


def on_face(h, at):
    return (h and (abs(at - T) < 0.02 or abs(at - (BD - T)) < 0.02)) or (not h and (abs(at - T) < 0.02 or abs(at - (BW - T)) < 0.02))


# ---------------------------------------------------------------- 一张图
_SHELL0 = dict(BW=27.0, BD=50.0, XS=[0, 9, 18, 27], YB=[0, 3.6, 10.7333, 17.8667, 25, 32.1333, 39.2667, 46.4, 50])


def draw(doc, key, fl, no, total):
    global BW, BD, XS, YB, COLS, WALL_COLS
    sh = fl.get("shell") or _SHELL0                       # 11-18：28栋1F 按实测外壳（26.69 × 49.07、实测柱网），其余各页照旧
    BW, BD, XS, YB = sh["BW"], sh["BD"], sh["XS"], sh["YB"]
    COLS = [(x, y) for x in XS[1:-1] for y in YB[1:-1]]
    WALL_COLS = [(x, y) for x in (0.38, BW - 0.38) for y in YB[1:-1]]
    S = Sheet(doc)
    rooms, zones, objs = fl["rooms"], fl["zones"], fl["objs"]
    doors = [door_axis(d) for r in rooms for d in r["doors"]] + [door_axis(d) for d in fl["gates"]]
    walls = []                                            # (h, at, a, b) 隔墙中心线，已扣门洞
    for r in rooms:
        segs = [s for q in r["rects"] for s in FU.outline([q])] if r.get("split") else FU.outline(r["rects"])
        walls += segs
    walls += list(fl["extra_walls"])
    cut_walls = []
    for h, at, a, b in walls:
        if on_face(h, at):
            continue
        cuts = [(d0, d1) for dh, dat, d0, d1 in doors if dh == h and abs(dat - at) < 0.06]
        cut_walls += [(h, at, s0, s1) for s0, s1 in seg_cut(a, b, cuts)]
    full_walls = [(h, at, a, b) for h, at, a, b in walls if not on_face(h, at)]

    # ---- 底图：分区（虚线）、核心筒、外墙、柱、隔墙、设备
    for z in zones:
        for q in z["rects"]:
            S.rect(q, col=C_ZONE, w=0.25, dash="[2 2] 0")
    for r in rooms:
        if r.get("core"):
            for q in r["rects"]:
                S.rect(q, fill=(0.9, 0.9, 0.91), w=0)
    S.sh.draw_rect(fitz.Rect(X(0), Y(BD), X(BW), Y(0)))
    S.sh.draw_rect(fitz.Rect(X(T), Y(BD - T), X(BW - T), Y(T)))
    S.sh.finish(color=C_WALL, fill=(0.55, 0.56, 0.58), width=0.5, even_odd=True)
    for side, ops in fl["ext"].items():                   # 外墙门洞：白口 + 两端短线
        for a, b, _h in ops:
            q = dict(W=[0, a, T, b], E=[BW - T, a, BW, b], S=[a, 0, b, T], N=[a, BD - T, b, BD])[side]
            S.rect(q, col=C_WALL, fill=(1, 1, 1), w=0.4)
    if fl.get("col_rects"):                               # 11-18 28栋1F：按实测柱框画
        for q in fl["col_rects"]:
            S.rect(q, fill=(0.1, 0.1, 0.12), w=0)
    else:
        for cx, cy in COLS:
            S.rect([cx - 0.25, cy - 0.25, cx + 0.25, cy + 0.25], fill=(0.1, 0.1, 0.12), w=0)
        for cx, cy in WALL_COLS:
            S.rect([cx - 0.18, cy - 0.25, cx + 0.18, cy + 0.25], fill=(0.1, 0.1, 0.12), w=0)
    for o in objs:
        fill = dict(line=(0.86, 0.91, 0.97), rack=(0.84, 0.88, 0.97), shelf=(0.96, 0.92, 0.82), mach=(0.9, 0.93, 0.9)).get(o["cls"], (0.93, 0.93, 0.94))
        S.rect(o["rect"], col=C_OBJ, fill=fill, w=0.3)
    for h, at, a, b in cut_walls:
        p, q = ((X(a), Y(at)), (X(b), Y(at))) if h else ((X(at), Y(a)), (X(at), Y(b)))
        S.line(p, q, C_PART, 1.9)
    for dh, dat, d0, d1 in doors:                         # 门洞：细虚线
        p, q = ((X(d0), Y(dat)), (X(d1), Y(dat))) if dh else ((X(dat), Y(d0)), (X(dat), Y(d1)))
        S.line(p, q, C_AX, 0.5, dash="[1.5 1.5] 0")

    # ---- 四边三道尺寸 + 轴号
    vx = lambda y_at: [at for h, at, a, b in full_walls if not h and a - 0.05 <= y_at <= b + 0.05]      # 接到这道外墙上的竖向隔墙
    hy = lambda x_at: [at for h, at, a, b in full_walls if h and a - 0.05 <= x_at <= b + 0.05]
    ext = lambda s: [v for a, b, _h in fl["ext"].get(s, []) for v in (a, b)]
    D1, D2, D3, DB = 0.9, 1.75, 2.6, 3.75                 # 三道尺寸线、轴号圆心离外皮的距离（m）
    for side, sgn in (("S", -1), ("N", 1)):
        base = 0 if side == "S" else BD
        face = T if side == "S" else BD - T
        S.chain([0, T, BW - T, BW] + vx(face) + ext(side), base + sgn * D1, True, ext_to=base)
        S.chain(XS, base + sgn * D2, True, ext_to=base + sgn * D1)
        S.chain([0, BW], base + sgn * D3, True, ext_to=base + sgn * D2)
        for i, x in enumerate(XS):
            S.line((X(x), Y(base + sgn * D3)), (X(x), Y(base + sgn * (DB - 0.42))), C_AX, 0.25)
            S.sh.draw_circle(fitz.Point(X(x), Y(base + sgn * DB)), 0.42 * K)
            S.sh.finish(color=C_AX, width=0.4)
            S.text(X(x), Y(base + sgn * DB), AX_X[i], 3.4 * MM, C_AX)
    for side, sgn in (("W", -1), ("E", 1)):
        base = 0 if side == "W" else BW
        face = T if side == "W" else BW - T
        S.chain([0, T, BD - T, BD] + hy(face) + ext(side), base + sgn * D1, False, side=-1, ext_to=base)
        S.chain(YB, base + sgn * D2, False, side=-1, ext_to=base + sgn * D1)
        S.chain([0, BD], base + sgn * D3, False, side=-1, ext_to=base + sgn * D2)
        for i, y in enumerate(YB):
            S.line((X(base + sgn * D3), Y(y)), (X(base + sgn * (DB - 0.42)), Y(y)), C_AX, 0.25)
            S.sh.draw_circle(fitz.Point(X(base + sgn * DB), Y(y)), 0.42 * K)
            S.sh.finish(color=C_AX, width=0.4)
            S.text(X(base + sgn * DB), Y(y), AX_Y[i], 3.0 * MM, C_AX, bold=True)
    for x in XS[1:-1]:                                    # 轴线（点划线）
        S.line((X(x), Y(0)), (X(x), Y(BD)), C_AX, 0.15, dash="[6 1.5 1 1.5] 0")
    for y in YB[1:-1]:
        S.line((X(0), Y(y)), (X(BW), Y(y)), C_AX, 0.15, dash="[6 1.5 1 1.5] 0")

    # ---- 隔墙房间：开间、进深（有门的那道墙连门洞一起标：墙端—门—墙端）
    for r in rooms:
        for q in r["rects"]:
            w, d = q[2] - q[0], q[3] - q[1]
            off = min(0.5, d * 0.22), min(0.5, w * 0.22)
            dh = [(dat, d0, d1) for h, dat, d0, d1 in (door_axis(x) for x in r["doors"]) if h and q[0] - 0.01 <= d0 and d1 <= q[2] + 0.01]
            dv = [(dat, d0, d1) for h, dat, d0, d1 in (door_axis(x) for x in r["doors"]) if not h and q[1] - 0.01 <= d0 and d1 <= q[3] + 0.01]
            south = [v for dat, d0, d1 in dh if abs(dat - q[1]) < 0.06 for v in (d0, d1)]
            north = [v for dat, d0, d1 in dh if abs(dat - q[3]) < 0.06 for v in (d0, d1)]
            west = [v for dat, d0, d1 in dv if abs(dat - q[0]) < 0.06 for v in (d0, d1)]
            east = [v for dat, d0, d1 in dv if abs(dat - q[2]) < 0.06 for v in (d0, d1)]
            if north and not south:
                S.chain([q[0], q[2]] + north, q[3] - off[0], True, side=-1)
            else:
                S.chain([q[0], q[2]] + south, q[1] + off[0], True, side=1)
                if north:
                    S.chain([q[0], q[2]] + north, q[3] - off[0], True, side=-1)
            if east and not west:
                S.chain([q[1], q[3]] + east, q[2] - off[1], False, side=-1)
            else:
                S.chain([q[1], q[3]] + west, q[0] + off[1], False, side=1)
                if east:
                    S.chain([q[1], q[3]] + east, q[2] - off[1], False, side=-1)
    for z in zones:                                       # 走廊、电梯厅：净宽
        if z.get("quiet"):
            for q in z["rects"]:
                if q[2] - q[0] <= q[3] - q[1]:
                    S.chain([q[0], q[2]], q[1] + (q[3] - q[1]) * 0.42, True)
                else:
                    S.chain([q[1], q[3]], q[0] + (q[2] - q[0]) * 0.42, False)

    # ---- 设备 / 产线 / 货架：到西侧、南侧最近的墙、柱、设备的净距；到东、北只标到墙
    obst = [o["rect"] for o in objs] + [[cx - 0.25, cy - 0.25, cx + 0.25, cy + 0.25] for cx, cy in COLS]
    seen = set()

    def gap(o, direc):
        q = o["rect"]
        horiz = direc in "WE"
        mid = (q[1] + q[3]) / 2 if horiz else (q[0] + q[2]) / 2
        edge = dict(W=q[0], E=q[2], S=q[1], N=q[3])[direc]
        sgn = -1 if direc in "WS" else 1
        best, kind = (T if sgn < 0 else (BW - T if horiz else BD - T)), "face"
        for p in obst:
            if p is q:
                continue
            lo, hi, near = (p[1], p[3], p[2] if sgn < 0 else p[0]) if horiz else (p[0], p[2], p[3] if sgn < 0 else p[1])
            if lo - 0.01 < mid < hi + 0.01 and (near - edge) * sgn >= -0.01 and (near - best) * sgn < 0:
                best, kind = near, "obj"
        for h, at, a, b in cut_walls:
            if h != horiz and a - 0.01 < mid < b + 0.01 and (at - edge) * sgn >= -0.01 and (at - best) * sgn < 0:
                best, kind = at, "wall"
        g = abs(best - edge)
        if g < 0.1 or g > 9 or (direc in "EN" and kind == "obj"):
            return
        k = (o.get("sched", o["name"]), direc, round(g, 2), round(edge, 2))
        if k in seen:
            return
        seen.add(k)
        S.chain([best, edge], mid, horiz, side=1, fs=FS_SM, col=(0.1, 0.45, 0.3))

    for o in objs:
        for direc in "WSEN":
            gap(o, direc)

    # ---- 文字：房间名、分区名、设备名和外形尺寸
    for r in rooms:
        q = max(r["rects"], key=lambda t: (t[2] - t[0]) * (t[3] - t[1]))
        S.text(X((q[0] + q[2]) / 2), Y((q[1] + q[3]) / 2) - 2.2 * MM, r["name"], FS_NAME, bold=True, halo=True)
        S.text(X((q[0] + q[2]) / 2), Y((q[1] + q[3]) / 2) + 1.6 * MM, "%s × %s" % (mm(q[2] - q[0]), mm(q[3] - q[1])), FS_DIM, halo=True)
    for z in zones:
        if z.get("quiet"):
            continue
        q = max(z["rects"], key=lambda t: (t[2] - t[0]) * (t[3] - t[1]))
        tall = (q[3] - q[1]) > 2.5 * (q[2] - q[0]) and FB.text_length(z["name"], 2.4 * MM) > (q[2] - q[0]) * K
        cx, cy = X((q[0] + q[2]) / 2), Y((q[1] + q[3]) / 2)
        if tall:
            S.text(cx - 1.4 * MM, cy, z["name"], 2.4 * MM, (0.3, 0.32, 0.36), bold=True, rot=90, halo=True)
            S.text(cx + 1.6 * MM, cy, "%s × %s" % (mm(q[2] - q[0]), mm(q[3] - q[1])), FS_SM, (0.3, 0.32, 0.36), rot=90, halo=True)
        else:
            S.text(cx, cy - 1.6 * MM, z["name"], 2.4 * MM, (0.3, 0.32, 0.36), bold=True, halo=True)
            S.text(cx, cy + 1.4 * MM, "%s × %s" % (mm(q[2] - q[0]), mm(q[3] - q[1])), FS_SM, (0.3, 0.32, 0.36), halo=True)
    sched = collections.OrderedDict()
    for o in objs:
        q = o["rect"]
        w, d = q[2] - q[0], q[3] - q[1]
        k = (o.get("sched", o["name"]) if o["cls"] != "rack" else "机器人货架（单 / 双面）", mm(max(w, d)), mm(min(w, d)))
        sched[k] = sched.get(k, 0) + 1
        lab = o.get("code") or o["name"]
        size = "%s×%s" % (mm(w), mm(d))
        vert = d > w
        long_pt, short_pt = max(w, d) * K, min(w, d) * K
        cx, cy = X((q[0] + q[2]) / 2), Y((q[1] + q[3]) / 2)
        both = "%s  %s" % (lab, size)
        if short_pt >= FS_SM * 1.25 and FR.text_length(both, FS_SM) <= long_pt - 2:
            S.text(cx, cy, both, FS_SM, rot=90 if vert else 0)
        elif short_pt >= FS_SM * 2.5 and max(FR.text_length(lab, FS_SM), FR.text_length(size, FS_SM)) <= long_pt - 2:
            if vert:
                S.text(cx - FS_SM * 0.6, cy, lab, FS_SM, rot=90)
                S.text(cx + FS_SM * 0.6, cy, size, FS_SM, rot=90)
            else:
                S.text(cx, cy - FS_SM * 0.6, lab, FS_SM)
                S.text(cx, cy + FS_SM * 0.6, size, FS_SM)
        elif short_pt >= FS_SM * 1.25 and FR.text_length(lab, FS_SM) <= long_pt - 2:
            S.text(cx, cy, lab, FS_SM, rot=90 if vert else 0)

    # ---- 图名、说明、尺寸表、图签
    S.text(X(0), 22 * MM, "%s　尺寸标注图" % fl["title"], 7 * MM, bold=True, anchor="l")
    S.text(X(0), 32 * MM, "Dimension plan · 单位 unit: mm · 比例 scale 1:100（A1）/ 1:200（A3） · 北朝上 north up", 3.2 * MM, (0.35, 0.37, 0.4), anchor="l")
    nx, ny = X(BW) - 6 * MM, 24 * MM                       # 指北针
    S.sh.draw_polyline([fitz.Point(nx, ny - 9 * MM), fitz.Point(nx - 3 * MM, ny + 3 * MM), fitz.Point(nx, ny + 1 * MM), fitz.Point(nx + 3 * MM, ny + 3 * MM)])
    S.sh.finish(color=C_TXT, fill=C_TXT, width=0.3, closePath=True)
    S.text(nx, ny + 7 * MM, "N", 3.6 * MM, bold=True)

    top = (OY_TOP + 500 + 48) * MM                         # 下面一条：说明 | 房间表 | 设备表 | 图签
    bottom = (SHEET_H - 12) * MM
    S.line((20 * MM, top), ((SHEET_W - 20) * MM, top), C_TXT, 0.8)
    notes = [
        "说明 / Notes",
        "1. 尺寸单位 mm。本图 A1 幅面 1:100；缩印 A3 为 1:200。",
        "2. 蓝色：墙体、门洞、房间尺寸；绿色：设备 / 产线 / 货架到墙、到柱、相互",
        "   之间的净距；红色：轴线、轴号和门洞。",
        "3. 四边三道尺寸由内到外：细部（外墙厚、隔墙位置、外墙门洞）/ 轴线 / 总尺寸。",
        "4. 轴号 ①–④、A–J 是本图按柱网编的；柱 500×500，B–H 轴 42800 六等分",
        "   （每跨 7133.3，图上取整 7133）。",
        "5. 外墙厚 200，房间尺寸量到外墙内皮；新砌隔墙按墙中心线定位，墙厚和饰面",
        "   做法未定，净尺寸要另扣墙厚。门的尺寸是洞口宽。",
        "6. 虚线框是不砌墙的分区（地面划线），框里的数是分区的 东西 × 南北 尺寸。",
        "7. 设备、产线、货架是规划外形，订货和定位以厂家图纸为准。",
        "8. 现有结构（外墙、柱、楼梯、货梯、洗手间）尺寸读自 1幢消防图照片和",
        "   50×27 m 的总尺寸，不是实测；28栋没有消防图，按同结构假设。",
        "   外窗和 2F、3F 的外墙洞口没有数据，未标。",
        "9. 梁下净高（楼面到最低的梁底，2026-11-13 提供）：一层 4300、二层 3200、",
        "   三层 3600，两栋一样；楼板底、楼面标高没有实测。",
        "10. 施工放线前必须现场实测复核，以实测为准；本图是规划版，不能直接当施工图。",
        "   Existing structure is read from a fire-plan photo, not surveyed:",
        "   verify all dimensions on site before setting out. Planning issue only.",
    ]
    y = top + 7 * MM
    for i, t in enumerate(notes):
        S.text(22 * MM, y, t, (3.0 if i == 0 else 2.3) * MM, bold=i == 0, anchor="l")
        y += (5.5 if i == 0 else 4.1) * MM

    def table(x0, title, head, rows, widths):
        yy = top + 7 * MM
        S.text(x0, yy, title, 3.0 * MM, bold=True, anchor="l")
        yy += 5.5 * MM
        xs = [x0]
        for w_ in widths:
            xs.append(xs[-1] + w_ * MM)
        for j, hd in enumerate(head):
            S.text(xs[j] + (0 if j == 0 else widths[j] * MM), yy, hd, 2.2 * MM, (0.35, 0.37, 0.4), bold=True, anchor="l" if j == 0 else "r")
        S.line((x0, yy + 2 * MM), (xs[-1], yy + 2 * MM), C_TXT, 0.3)
        yy += 4.4 * MM
        rh = min(3.9 * MM, (bottom - yy) / max(1, len(rows)))
        fs = min(2.2 * MM, rh * 0.6)
        for row in rows:
            for j, c in enumerate(row):
                S.text(xs[j] + (0 if j == 0 else widths[j] * MM), yy, c, fs, anchor="l" if j == 0 else "r")
            yy += rh

    rrows = []
    for r in rooms + [z for z in zones if not z.get("quiet")]:
        for i, q in enumerate(r["rects"]):
            nm = r["name"] + ("" if len(r["rects"]) == 1 else "（%d）" % (i + 1))
            rrows.append((nm, mm(q[2] - q[0]), mm(q[3] - q[1]), "%.1f" % ((q[2] - q[0]) * (q[3] - q[1]))))
    table(160 * MM, "房间 / 分区尺寸表（每个矩形一行）", ["名称", "东西 mm", "南北 mm", "面积 m²"], rrows, [78, 20, 20, 20])
    erows = [(k[0], k[1], k[2], str(n)) for k, n in sched.items()]
    table(310 * MM, "设备 / 产线 / 货架外形表", ["名称", "长 mm", "宽 mm", "数量"], erows, [66, 18, 18, 14])

    tx = 440 * MM                                          # 图签
    S.sh.draw_rect(fitz.Rect(tx, top + 6 * MM, (SHEET_W - 20) * MM, bottom))
    S.sh.finish(color=C_TXT, width=0.6)
    rows = [("项目 Project", "凯颜集团 · 稔田厂区搬迁规划 / Kaiyan Group Rentian site"), ("图名 Title", "%s 尺寸标注图" % key),
            ("图号 Dwg no.", "DIM-%02d（共 %d 张）" % (no, total)), ("比例 Scale", "1:100（A1）　1:200（A3）"), ("单位 Unit", "mm"),
            ("日期 Date", DATE), ("版本 Issue", "规划版 · 待现场实测复核"), ("数据 Source", fl["src"])]
    rh = (bottom - top - 6 * MM) / len(rows)
    for i, (a, b) in enumerate(rows):
        yy = top + 6 * MM + rh * i
        if i:
            S.line((tx, yy), ((SHEET_W - 20) * MM, yy), C_TXT, 0.25)
        S.text(tx + 2 * MM, yy + rh / 2, a, 2.2 * MM, (0.35, 0.37, 0.4), anchor="l")
        S.text(tx + 30 * MM, yy + rh / 2, b, 2.6 * MM, bold=i == 1, anchor="l")
    S.line((tx + 28 * MM, top + 6 * MM), (tx + 28 * MM, bottom), C_TXT, 0.25)
    S.sh.draw_rect(fitz.Rect(10 * MM, 10 * MM, (SHEET_W - 10) * MM, (SHEET_H - 10) * MM))
    S.sh.finish(color=C_TXT, width=0.9)
    S.flush()
    return S.pg


def main(only):
    todo = [(k, f) for k, f in SHEETS if not only or k in only]
    doc = fitz.open()
    os.makedirs(PNG_DIR, exist_ok=True)
    for i, (key, f) in enumerate(todo):
        pg = draw(doc, key, f(), i + 1, len(todo))
        pg.get_pixmap(dpi=150).save(os.path.join(PNG_DIR, "尺寸_%s.png" % key))
        print("sheet", key)
    doc.subset_fonts()
    doc.set_metadata({"title": "稔田厂区各楼层尺寸标注图 / Rentian site dimension plans", "author": "凯颜集团 Kaiyan Group"})
    out = OUT if not only else OUT[:-4] + "_部分.pdf"
    tmp = out + ".tmp"
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    try:
        os.replace(tmp, out)
    except PermissionError:                                # 旧文件在阅读器里开着：另存带时间的
        out = out[:-4] + "_%s.pdf" % datetime.datetime.now().strftime("%H%M")
        os.replace(tmp, out)
    print("saved", out, round(os.path.getsize(out) / 1e6, 2), "MB")


if __name__ == "__main__":
    main(sys.argv[1:])
