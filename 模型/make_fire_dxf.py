# -*- coding: utf-8 -*-
"""稔田厂区 消防报建底图（DXF + PDF），给消防设计单位深化、盖章用，不是报审成图。

2026-12-03：要报建，先按现行布置把能由我们出的消防图画出来：
  XF-00 目录、图例、总说明（含待核事项）
  XF-01 消防总平面示意（两栋、连廊雨棚、化学品仓、间距；道路 / 消防车道 / 室外消火栓待园区总图）
  XF-02–07 各层防火分区及安全疏散平面图（分区面积 / 限值、安全出口、最远点直线距离、疏散宽度估算、待核标红）
  XF-08–13 各层应急照明、疏散指示及灭火器配置平面图（按规则自动布点，照度和数量待电气 / 消防设计计算）
  XF-14 连廊雨棚（雨棚 + 毛玻璃通道，不砌实体墙）平面、剖面、立面
底图沿用 make_cad_dxf.py（装修公司实测原始平面 + 本方案布置）；26栋1F 用本文件夹的方案（洁净车间版）。
喷淋 / 消火栓 / 防排烟 / 火灾报警 / 消防配电要原消防图和现场核查，这里不出，只在说明里列要求。

出：布局规划/消防报建底图/稔田厂区消防报建底图_防火分区及疏散_<日期>.dxf、…_应急照明及灭火器_<日期>.dxf、
    稔田厂区消防报建底图_<日期>.pdf（全部图纸一份，A3）。RT_FIRE_OUT 改输出目录（试跑用）。
"""
import math
import os
import sys
from collections import defaultdict

import ezdxf
from ezdxf import bbox, xref
from ezdxf.enums import TextEntityAlignment as TA
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_cad_dxf as M  # noqa: E402
M.DRAW_XDOORS = False   # 12-03 晚 外墙新开门按安全出口另画，draw_floor 里平面布置图那段不画
import floors_upper as FU  # noqa: E402
import layout_26 as L26  # noqa: E402

M.add_dim = lambda *a, **k: None                    # 消防底图不标布置尺寸（布置尺寸看平面布置图）
DATE = os.environ.get("RT_FIRE_DATE") or __import__("datetime").date.today().isoformat()
OUTDIR = os.environ.get("RT_FIRE_OUT") or os.path.join(ROOT, "模型", "_出图", "消防报建底图")
TAG = DATE.replace("-", "")
SC = 160
A3W, A3H = 420.0, 297.0
ORDER = M.ORDER
CNF = {"1F": "一层", "2F": "二层", "3F": "三层"}
STAGE = "消防报建底图（待设计单位深化、盖章）"
PROJ = "深圳市开颜医疗器械有限公司 稔田厂区（26栋、28栋）装修工程"   # 12-03 晚 用户：项目名称用开颜医疗器械有限公司

XF_LAYERS = [
    ("消防-防火分区", 1, "DASHDOT", 70), ("消防-安全出口", 3, "Continuous", 50), ("消防-疏散距离", 1, "DASHED", 35),
    ("消防-防火隔墙", 6, "Continuous", 50), ("消防-待核", 1, "Continuous", 25), ("消防-标注", 7, "Continuous", 18),
    ("消防-应急照明", 30, "Continuous", 25), ("消防-疏散指示", 3, "Continuous", 25), ("消防-灭火器", 1, "Continuous", 25),
    ("消防-总图", 7, "Continuous", 35), ("消防-总图细线", 8, "Continuous", 18), ("消防-连廊", 4, "Continuous", 35),
    ("消防-玻璃", 4, "Continuous", 18), ("消防-钢结构", 5, "Continuous", 35),
]
LT = dict(ltscale=60)                               # 虚线 / 点划线在 1:160 下的线型比例


def say(*a):
    print(*a, flush=True)


# ============================================================================ 数据：每层的消防信息（局部坐标 m）
def _wms():
    return M._wms()


def wall_seg(wall, s0, s1, Wd, D):
    return {"W": (0.0, s0, 0.0, s1), "E": (Wd, s0, Wd, s1), "S": (s0, 0.0, s1, 0.0), "N": (s0, D, s1, D)}[wall]


def seg_len(s):
    return math.hypot(s[2] - s[0], s[3] - s[1])


def mid(s):
    return ((s[0] + s[2]) / 2, (s[1] + s[3]) / 2)


def _in_core(wall, s0, s1, cores, Wd, D):
    """外墙洞口落在哪个现有核心筒（楼梯 / 电房）里。"""
    x0, y0, x1, y1 = wall_seg(wall, s0, s1, Wd, D)
    seg = LineString([(x0, y0), (x1, y1)])
    for c in cores:
        for q in c["rects"]:
            if sbox(q[0] - 0.35, q[1] - 0.35, q[2] + 0.35, q[3] + 0.35).contains(seg):
                return c
    return None


# 12-04 用户「这个卷帘门可以不改吗？」：26栋 东北出口（东墙 1.5 m 门洞）保留原卷帘门、不改平开 → 不算疏散门（GB 50016 第 6.4.11 条）
KEEP_ROLLER = {"东北出口"}


def exits_1f(key):
    """1F：外墙洞口按位置分：楼梯间外门、卷帘门（不计入疏散）、连廊门洞、房间自己的外门、车间外门；楼梯间进大厅的门。"""
    W = _wms()
    bid = key[:3]
    b = next(x for x in W["buildings"] if x["id"] == bid)
    Wd, D = b["w"], b["d"]
    oy = W["B26"]["oy"] if bid == "26栋" else W["WH"]["oy"]
    rooms = W["ROOMS26"] if bid == "26栋" else W["ROOMS28"]
    cores = []
    for r in rooms:
        if r["kind"] == "core":
            rr = [[q[0], q[1] - oy, q[2], q[3] - oy] for q in r["rects"]] if bid == "26栋" else [list(q) for q in r["rects"]]
            dd = [[d[0], d[1] - oy, d[2], d[3] - oy] for d in (r.get("doors") or [])] if bid == "26栋" else [list(d) for d in (r.get("doors") or [])]
            cores.append(dict(name=r["name"], rects=rr, doors=dd))
    # 保留核心筒原始门洞供建筑核对。风淋占用的门洞不作疏散目标。
    sw = M.stair_shower(key, W)
    for c in cores:
        c["shower_only"] = bool(sw and c["doors"] == [sw["seg"]])
    names = {}
    if bid == "26栋":
        for nm, (wl, s0, s1) in L26.FIRE_EXITS.items():
            names[(wl, round(s0, 2))] = nm
    link = W["LINK_X"] if bid == "26栋" else W["LINK28_X"]
    ex = []
    stair_out = set()
    for wl, lst in (b.get("open") or {}).items():
        for s0, s1, h in lst:
            seg = wall_seg(wl, s0, s1, Wd, D)
            w = s1 - s0
            nm = names.get((wl, round(s0, 2)))
            c = _in_core(wl, s0, s1, cores, Wd, D)
            if wl in "NS" and abs(s0 - link[0]) < 0.3 and abs(s1 - link[1]) < 0.3:
                kind, nm = "link", "连廊门洞"
            elif c is not None and "楼梯" in c["name"]:
                kind, nm = "stairext", nm or ("西北楼梯外门" if (c["rects"][0][1] + c["rects"][0][3]) / 2 > D / 2 else "西南楼梯外门")
                if c["shower_only"]:
                    kind = "discharge"  # 仍供楼上人员出楼，不能据此增加首层车间可达出口
                stair_out.add(c["name"] + str(c["rects"][0]))
            elif c is not None:
                kind, nm = "room", nm or "%s外门" % c["name"].replace("（现有）", "")
            elif (nm and ("卷帘" in nm or "装卸" in nm or nm in KEEP_ROLLER)) or (h >= 3.0 and w >= 2.5):
                kind, nm = "roller", nm or "外墙卷帘门"
            else:
                kind, nm = "door", nm or "外门"
            ex.append(dict(name=nm, seg=seg, w=w, h=h, kind=kind, wall=wl))
    for d in W.get("XDOOR26" if bid == "26栋" else "XDOOR28") or []:    # 外墙新开的门（12-03 晚 28栋 加了两樘）
        if d["name"] == "原材料仓进料门":
            continue  # 仅画物流门，疏散数量和宽度不计此门
        q = d["rect"]
        wl = d.get("wall")
        if wl in "WE":
            s0, s1 = q[1] - oy, q[3] - oy
        else:
            s0, s1 = q[0], q[2]
        seg = wall_seg(wl, s0, s1, Wd, D)
        c = _in_core(wl, s0, s1, cores, Wd, D)
        if c is not None and "楼梯" in c["name"]:
            kind = "stairext"
            stair_out.add(c["name"] + str(c["rects"][0]))
        else:
            kind = "door" if "疏散" in d["name"] else "room"
        ex.append(dict(name=d["name"].replace("新开门", "外门（新开）"), seg=seg, w=seg_len(seg), h=d.get("h", 2.1), kind=kind, wall=wl))
    for c in cores:
        if "楼梯" not in c["name"]:
            continue
        has_out = (c["name"] + str(c["rects"][0])) in stair_out
        pos = "北" if (c["rects"][0][1] + c["rects"][0][3]) / 2 > D / 2 else "南"
        for d in c["doors"]:
            if sw and list(d) == sw["seg"]:
                continue
            if "货梯" in c["name"] and d[0] > 8.5:                       # 楼梯 / 货梯合在一个核心筒里：货梯门不算
                continue
            ex.append(dict(name="%s楼梯（首层）" % ("西北" if pos == "北" else "西南"), seg=tuple(d), w=seg_len(d), h=2.1,
                           kind="stairhall" if has_out else "stairhall_noexit", wall=None, core=c["rects"][0]))
    return ex, cores, (Wd, D)


def exits_upper(key):
    fl = FU.FLOORS[key]
    s = FU.fl_shell(fl)
    cores = [dict(name=c["name"], rects=c["rects"], doors=c.get("doors") or []) for c in FU.fl_cores(fl)]
    ex = []
    for c in cores:
        if "楼梯" not in c["name"]:
            continue
        r = c["rects"][0]
        pos = "北" if (r[1] + r[3]) / 2 > s["D"] / 2 else "南"
        for d in c["doors"]:
            ex.append(dict(name="%s楼梯（封闭楼梯间）" % ("西北" if pos == "北" else "西南"), seg=tuple(d), w=seg_len(d), h=2.1, kind="stair", wall=None, core=r))
    return ex, cores, (s["W"], s["D"])


OFFICE_KEYS = ("办公", "会议", "接待", "休息", "培训", "档案", "前台", "文控", "法规")


def headcount(key, fd):
    """设计人数估算（待生产部按每班实际人数确认）。"""
    W = _wms()
    if key == "26栋1F":
        n = len(W["cells"])
        return int(math.ceil(n / 2.0)) + 8, "注塑机 %d 台按每 2 台 1 人 + 物料 / 品检 / 修模 / 办公约 8 人" % n
    if key == "28栋1F":
        nd = len(W.get("DESKS28") or [])
        return nd + 12, "无人仓储：收发 / 检验 / 叉车 / 办公约 %d 人" % (nd + 12)
    fl = FU.FLOORS[key]
    seats = 0
    for ln in fl.get("lines", []):
        q = ln["rect"]
        L = max(q[2] - q[0], q[3] - q[1])
        seats += 2 * int(L // 1.2)
    desks = sum(1 for f in fl.get("furniture", []) if f.get("type") == "办公桌")
    n = seats + desks
    parts = []
    if seats:
        parts.append("产线 %d 条按两侧每 1.2 m 一个工位 = %d 人" % (len(fl.get("lines", [])), seats))
    if desks:
        parts.append("办公桌 %d 张" % desks)
    return max(n, 10), "；".join(parts) or "按 10 人"


def fire_class(key):
    """(场所, 火灾危险性, 分区限值 ㎡, 限值说明, 疏散距离限值 m 或 None)。耐火等级按二级（待原消防验收资料核实）。"""
    if key == "28栋1F":
        return ("仓库", "丙类 2 项（纸箱包材、塑料件、成品）", 1200,
                "多层丙 2 项仓库每个防火分区 ≤ 1,200 ㎡，设自动喷水灭火系统可增 1 倍至 2,400 ㎡（GB 50016 表 3.3.2、第 3.3.3 条）", None)
    nm = {"26栋1F": "丙类（注塑、塑料原料）", "26栋2F": "丙类（组装 / 车缝 / 裁切，按最不利）", "26栋3F": "丙类（塑料包胶组装、包装）",
          "28栋2F": "丙类（塑料包胶组装、包装）", "28栋3F": "丙类（试产、实验室、办公，按最不利）"}[key]
    return ("厂房", nm, 4000, "多层丙类厂房（耐火等级二级）每个防火分区 ≤ 4,000 ㎡（GB 50016 表 3.3.1）", 60.0)


def floor_fire(key, fd):
    """汇总一层的消防数据 + 待核事项。"""
    W = _wms()
    if key.endswith("1F"):
        ex, cores, (Wd, D) = exits_1f(key)
    else:
        ex, cores, (Wd, D) = exits_upper(key)
    area = Wd * D
    place, cls, lim, lim_txt, dlim = fire_class(key)
    flags = []
    # ---- 安全出口
    if key.endswith("1F"):
        ok = [e for e in ex if e["kind"] in ("door", "stairext")]
        targets = [e for e in ex if e["kind"] in ("door", "stairhall")]
        for e in ex:
            if e["kind"] == "stairhall_noexit":
                flags.append(("%s首层：实测图上没有直通室外的门，楼梯间首层应直通室外或经扩大封闭楼梯间出去（待现场核实）" % e["name"].replace("（首层）", ""), mid(e["seg"])))
        for e in ok:
            if e["w"] < 1.2 - 1e-6:
                flags.append(("%s 净宽 %d：首层外门最小净宽 1,200（GB 50016 第 3.7.5 条），要放宽" % (e["name"], round(e["w"] * 1000)), mid(e["seg"])))
        rollers = [e for e in ex if e["kind"] == "roller"]
        if len(ok) < 2 and any(e["kind"] == "discharge" for e in ex):
            flags.append(("车间仅剩 %d 处候选外出口，须核独立第二出口及沿途通行，卷帘门不计" % len(ok), (Wd / 2, D / 2)))
        elif len(ok) < 2:
            flags.append(("本层能算疏散门的外门只有 %d 处；卷帘门不能作疏散门（GB 50016 第 6.4.11 条）→ 卷帘门旁 / 门扇上要加平开疏散门（≥1,200）" % len(ok),
                          mid(rollers[0]["seg"]) if rollers else (Wd / 2, D / 2)))
    else:
        ok = [e for e in ex if e["kind"] == "stair"]
        targets = ok
        if len({tuple(e["core"]) for e in ok}) < 2:
            flags.append(("本层只找到 %d 个疏散楼梯，每层安全出口应不少于 2 个（GB 50016 第 3.7.2 条）" % len({tuple(e["core"]) for e in ok}), (Wd / 2, D / 2)))
        for e in ok:
            if e["w"] > 2.2:
                flags.append(("%s开口约 %.2f m（隔墙已拆或做推拉门）：丙类多层厂房要用封闭楼梯间，恢复墙体、设乙级防火平开门、向疏散方向开（GB 50016 第 3.7.6、6.4.2 条）" % (e["name"].replace("（封闭楼梯间）", ""), e["w"]), mid(e["seg"])))
            elif e["w"] < 0.9:
                flags.append(("%s门净宽 %d < 900" % (e["name"], round(e["w"] * 1000)), mid(e["seg"])))
    # ---- 最远点直线距离（厂房按直线距离，GB 50016 第 3.7.4 条）
    corepoly = unary_union([sbox(*q) for c in cores for q in c["rects"]] or [sbox(0, 0, 0, 0)])
    tl = [(e, LineString([(e["seg"][0], e["seg"][1]), (e["seg"][2], e["seg"][3])])) for e in targets]
    far = None
    t = 0.3
    step = 0.5
    y = t + step / 2
    while y < D - t and tl:
        x = t + step / 2
        while x < Wd - t:
            p = Point(x, y)
            if not corepoly.contains(p):
                e, ls = min(tl, key=lambda q: q[1].distance(p))
                d = ls.distance(p)
                if far is None or d > far[0]:
                    far = (d, (x, y), e, ls)
            x += step
        y += step
    if far:
        d, p, e, ls = far
        q = ls.interpolate(ls.project(Point(p)))
        far = dict(d=d, p=p, q=(q.x, q.y), exit=e["name"])
    # ---- 人数、宽度
    n, n_txt = headcount(key, fd)
    per100 = 0.8                                                   # 3 层厂房（表 3.7.5）
    need = n / 100.0 * per100
    have = sum(e["w"] for e in ok if e["kind"] != "stairext") if not key.endswith("1F") else sum(e["w"] for e in ok)
    if have < need:
        flags.append(("按估算 %d 人需疏散净宽 %.2f m，现有 %.2f m 不够" % (n, need, have), (Wd / 2, D / 2)))
    # ---- 大房间门数、办公
    offices, big = [], []
    for r in fd["rooms"]:
        if r.get("core") or r.get("wallonly"):
            continue
        a = unary_union([sbox(*q) for q in r["rects"]]).area
        n_open = 0
        if r.get("walled") and a > 250 and fd.get("walls"):            # 楼上按实测图还原的层：房间边上没墙的整段（对走廊敞开）也算出口
            poly = unary_union([sbox(*q) for q in r["rects"]])
            wl = unary_union([LineString(w["seg"]).buffer(w["t"] / 2 + 0.08) for w in fd["walls"]])
            shell = sbox(0, 0, Wd, D).boundary.buffer(0.45)
            gap = poly.boundary.difference(wl).difference(shell)
            # 12-04 26栋2F 车间（西）东、北两边整段对走廊敞开（约 46 m 一段连续开口）被只算成 1 个出口而误报「只有 0 个门」：
            # 一段连续开口 ≥ 5.9 m 时两头相距 ≥ 5 m（GB 50016 第 3.7.1 条两个出口最近边缘 ≥ 5 m）、各够 0.9 m 宽，算 2 个
            n_open = sum((2 if g.length >= 5.9 else 1) for g in getattr(gap, "geoms", [gap]) if g.length >= 0.9)
        if r.get("walled") and a > 250 and len(r.get("doors") or []) + n_open < 2:
            big.append((r, a))
            c = unary_union([sbox(*q) for q in r["rects"]]).centroid
            flags.append(("%s %.0f ㎡ 只有 %d 个门：丙类厂房房间 > 250 ㎡ 应设 2 个疏散门（GB 50016 第 3.7.2 条及条文说明）" % (r["name"], a, len(r.get("doors") or [])), (c.x, c.y)))
        if any(k in r["name"] for k in OFFICE_KEYS) and not r.get("sub") and not r.get("aisle") and a > 6:
            offices.append(r)
    spec = []
    if key == "26栋1F":
        fr = W.get("FIRE26")
        if fr:
            spec.append("原料暂存间按丙类中间仓库：防火墙 ≥ 3.00 h、甲级防火门、1.50 h 楼板（GB 50016 第 3.3.6 条、GB 55037 第 4.2.3 条），图上已画")
        # 12-04 旁通门 12-03 晚随更衣间去掉（风淋室不算疏散门）→ 用户「补 A 门」：东隔墙中段补一樘（layout.ts EXIT26），说明按 EXIT26 写
        ex26 = [e.get("at", "").replace("（平时关闭）", "") for e in (W.get("EXIT26") or [])]
        spec.append("洁净区内隔墙门 %d 个：%s疏散门，平开、平时关闭、向疏散方向开（风淋室、货淋室不计）；%s"
                    % (len(ex26), "、".join(ex26), "洁净区不吊顶（甲方 12-16 定），隔墙用 A 级彩钢板（岩棉芯）、封到梁底 / 楼板底，不用可燃芯材（GB 50073）" if (W.get("CEIL26") or {}).get("none")
                       else "隔墙、吊顶用 A 级彩钢板（岩棉芯），不用可燃芯材（GB 50073）"))
        # 12-03 晚 用户「我们办公室是只从风淋门进入的，通向楼栋外的那个门不要」：办公室（南）没有直通室外的门了 → 说明改写 + 标红旗给设计核
        # 12-17 南头还原成两间（品质办公室 / 注塑办公室），两间都只经车间进出：说明、红旗按两间写。此前按一间「办公室（南）」，说明里还带着 12-04 已去掉的北头注塑车间办公室
        xd = [d["name"] for d in (W.get("XDOOR26") or [])]
        south = ("品质办公室", "注塑办公室")
        if any(s in n for n in xd for s in south):
            spec.append("厂房内办公室：2.50 h 防火隔墙 + 1.00 h 楼板，连通车间的门用乙级防火门，各有直通室外的门（GB 50016 第 3.3.5 条）")
        else:
            spec.append("厂房内办公室：2.50 h 防火隔墙 + 1.00 h 楼板，连通车间的门用乙级防火门，隔墙上的观察窗用固定式乙级防火窗；"
                        "南头品质办公室、注塑办公室在洁净区里、只经车间进出，没有直通室外的门（GB 50016 第 3.3.5 条要求至少 1 个独立安全出口，请设计核定）")
            for s in south:
                of = next((r for r in offices if r["name"].startswith(s)), None)
                if of is not None:
                    c = unary_union([sbox(*q) for q in of["rects"]]).centroid
                    flags.append(("%s只经洁净车间进出、没有直通室外的门：GB 50016 第 3.3.5 条要求丙类厂房内办公室至少 1 个独立安全出口，请设计核定" % s, (c.x, c.y)))
        if M.stair_shower(key, W):
            spec.append("西南外门供楼梯出楼，原图门槛抬高150，复测槛顶至门头最低点净高，须≥2100。风淋不作疏散通道。洁净区内门不等同直通室外出口，图示距离仅为直线筛查。")
            flags.append(("西南小间拟拆，先核结构、楼梯分隔、净高、柜位和风淋旁通，未核不得施工",
                          (2.56, 1.18)))
    vl = {v["b"] for v in W.get("VLIFTS") or []}
    vfl = {"28": ("1F", "2F"), "26": ("1F", "2F", "3F")}
    for b_ in sorted(vl):
        if key[:2] == b_ and key[3:] in vfl.get(b_, ()):
            spec.append("垂直输送机穿 %s 楼板：井道用防火隔墙封闭，各层进出箱口设防火卷帘 / 防火门（与火灾报警联动），否则各层面积要合并算一个防火分区"
                        % "–".join(vfl[b_][::len(vfl[b_]) - 1]))
    if key == "28栋1F":
        spec.append("整层按丙 2 项仓库：%.0f ㎡ > 1,200 ㎡，须设自动喷水灭火系统（货架内是否加喷头按 GB 50084 储物仓库要求由设计定）；仓库安全出口数量按 GB 55037 第7.2.3条复核" % area)
        spec.append("仓库与 2F、3F 厂房同在一栋：楼板 ≥ 1.50 h、楼梯间封闭，二者按不同防火分区（待设计定是否允许、做法）")
        spec.append("电池仓甲级双扇、防静电房人员门均向通道开。门凹退入1.1m，两门全开含五金净通道≥2m，复核储存类别、分隔及防静电房门等级（GB 55037 第6.4.2、7.1.4、7.1.7条）。化学品仓在楼外小房（甲级防火门、挡液坎）")
    if key.endswith("1F"):
        spec.append("连廊门洞设防火卷帘（耐火极限 / 做法待消防设计定）；连廊为雨棚 + 毛玻璃通道，两栋按独立建筑核防火间距")
    if offices and key != "26栋1F":
        spec.append("办公、会议等用房（紫色框）：在丙类厂房内要 2.50 h 防火隔墙 + 1.00 h 楼板分隔，连通门用乙级防火门，至少 1 个独立安全出口（GB 50016 第 3.3.5 条）")
    rooms_main = sorted(((r["name"], unary_union([sbox(*q) for q in r["rects"]]).area) for r in fd["rooms"]
                         if not r.get("core") and not r.get("wallonly") and not r.get("aisle") and r["name"] not in ("预留机位",)), key=lambda t: -t[1])
    rooms_main = [n for n, a in rooms_main if a >= 40][:8]
    return dict(rooms_main=rooms_main, ex=ex, ok=ok, targets=targets, cores=cores, W=Wd, D=D, area=area, place=place, cls=cls, lim=lim, lim_txt=lim_txt,
                dlim=dlim, far=far, n=n, n_txt=n_txt, per100=per100, need=need, have=have, flags=flags, offices=offices, big=big, spec=spec)


# ============================================================================ 画：小工具（局部坐标 → 图上）
def PL(sh, pts, layer, closed=False, **kw):
    return sh.poly([sh.P(*p) for p in pts], layer, closed=closed, **kw)


def TX(sh, s, lx, ly, h, layer, rot=0, align=TA.MIDDLE_CENTER):
    x, y = sh.P(lx, ly)
    return sh.text(s, x, y, h, layer, rot=rot, align=align)


def arrow_local(sh, a, b, layer, head=0.9, width=0.55):
    """a → b 的实心箭头（局部坐标）。"""
    ux, uy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(ux, uy) or 1
    ux, uy = ux / n, uy / n
    nx, ny = -uy, ux
    tip = b
    base = (b[0] - ux * head, b[1] - uy * head)
    PL(sh, [a, base], layer, lineweight=50)
    sh.msp.add_solid([sh.P(*tip), sh.P(base[0] + nx * width / 2, base[1] + ny * width / 2), sh.P(base[0] - nx * width / 2, base[1] - ny * width / 2)],
                     dxfattribs=dict(layer=layer))


def outward(e, Wd, D):
    """出口往外（或往楼梯间里）的单位向量。"""
    x0, y0, x1, y1 = e["seg"]
    if e.get("wall") == "W":
        return (-1, 0)
    if e.get("wall") == "E":
        return (1, 0)
    if e.get("wall") == "S":
        return (0, -1)
    if e.get("wall") == "N":
        return (0, 1)
    c = e.get("core")
    m = mid(e["seg"])
    if c:
        cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
        if abs(x1 - x0) > abs(y1 - y0):               # 门沿 x：往楼梯间那边（y）
            return (0, 1 if cy > m[1] else -1)
        return (1 if cx > m[0] else -1, 0)
    return (0, 1)


def flag_text(sh, s, p, k):
    """待核：红色圆圈编号放在出事的位置，文字进说明。"""
    x, y = sh.P(*p)
    r = 290 if "西南小间拟拆" in s else 650
    sh.msp.add_circle((x, y), r, dxfattribs=dict(layer="消防-待核"))
    sh.text("%d" % k, x, y, 260 if r == 290 else 600, "消防-待核")


# ============================================================================ 图框
def xf_frame(msp, sh_or_none, ext, no, title, title_en, notes, sc=SC, data_rows=None, notes_w=None, center=None, header=None):
    """A3 图框：ext=((x0,y0),(x1,y1)) 图形外包（图上坐标），图形贴上边放（上面留 12 mm 写图名），
    下面：左边数据表、右边说明（自动缩字号，不压图），最下标题栏。"""
    (ex0, ey0), (ex1, ey1) = ext
    W, H = A3W * sc, A3H * sc
    cx = (ex0 + ex1) / 2
    fy1 = ey1 + 17 * sc
    fx0 = cx - W / 2
    fy0, fx1 = fy1 - H, fx0 + W
    ix0, iy0, ix1, iy1 = fx0 + 25 * sc, fy0 + 5 * sc, fx1 - 5 * sc, fy1 - 5 * sc

    def T(s, x, y, h, layer="稔田-说明", align=TA.MIDDLE_CENTER, rot=0):
        t = msp.add_text(s, height=h, rotation=rot, dxfattribs=dict(layer=layer, style="RT_HEI", width=0.8))
        t.set_placement((x, y), align=align)
        return t
    msp.add_lwpolyline([(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
    msp.add_lwpolyline([(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)], close=True, dxfattribs=dict(layer="稔田-图框"))
    th = 28 * sc
    ty = iy0 + th
    msp.add_line((ix0, ty), (ix1, ty), dxfattribs=dict(layer="稔田-图框"))
    cols = [("项目", PROJ), ("图名", title), ("图号", no), ("比例", "1:%d @A3" % sc), ("日期", DATE), ("阶段", STAGE), ("设计单位", "（资质章、注册章）")]
    widths = [0.21, 0.24, 0.07, 0.08, 0.08, 0.17, 0.15]
    x = ix0
    tw = ix1 - ix0
    for (k, v), f in zip(cols, widths):
        w = tw * f
        if x > ix0:
            msp.add_line((x, iy0), (x, ty), dxfattribs=dict(layer="稔田-图框细线"))
        T(k, x + 2 * sc, ty - 3 * sc, 2.6 * sc, align=TA.TOP_LEFT)
        hh = 3.6 * sc if k in ("项目", "图名") else 3.0 * sc
        vv = v.split(" ", 1) if k == "项目" and " " in v and M.text_w(v, hh) * 1.6 > w - 4 * sc else [v]   # 项目名长：公司名、工程名分两行
        while max(M.text_w(t, hh) for t in vv) * 1.6 > w - 4 * sc and hh > 1.6 * sc:
            hh -= 0.2 * sc
        for j, t in enumerate(vv):
            T(t, x + w / 2, iy0 + (11 + (len(vv) - 1) * 2.6 - j * 5.2) * sc, hh)
        x += w
    T("%s　%s" % (no, title), ix0 + 3 * sc, iy1 - 3 * sc, 4.6 * sc, align=TA.TOP_LEFT)
    tw_ = M.text_w("%s　%s" % (no, title), 4.6 * sc) * 1.3
    msp.add_line((ix0 + 3 * sc, iy1 - 9 * sc), (ix0 + 3 * sc + tw_, iy1 - 9 * sc), dxfattribs=dict(layer="稔田-图框"))
    T("%s  ·  1:%d @A3" % (title_en, sc), ix0 + 3 * sc, iy1 - 10 * sc, 2.4 * sc, align=TA.TOP_LEFT)
    if header:
        for i, (hs_, lay_) in enumerate(header):
            T(hs_, ix0 + 3 * sc + tw_ * 1.2 + 10 * sc, iy1 - 3 * sc - i * 5.0 * sc, (3.2 if i == 0 else 2.4) * sc, layer=lay_, align=TA.TOP_LEFT)
    if ey0 < ty + 22 * sc:
        say("  ！图形压到说明区：%s（图形底 %.0f mm，说明区顶 %.0f mm）" % (no, (ey0 - fy0) / sc, (ty - fy0) / sc + 22))
    # 数据表（左下）
    if data_rows:
        rw, rh = 55 * sc, 5.2 * sc
        for i, (k, v) in enumerate(reversed(data_rows)):
            y = ty + i * rh
            msp.add_lwpolyline([(ix0, y), (ix0 + rw, y), (ix0 + rw, y + rh), (ix0, y + rh)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
            msp.add_line((ix0 + 17 * sc, y), (ix0 + 17 * sc, y + rh), dxfattribs=dict(layer="稔田-图框细线"))
            T(k, ix0 + 8.5 * sc, y + rh / 2, 2.2 * sc)
            hh = 2.2 * sc
            while M.text_w(v, hh) * 1.3 > 37 * sc and hh > 1.4 * sc:
                hh -= 0.1 * sc
            T(v, ix0 + 36 * sc, y + rh / 2, hh)
    # 说明（数据表右边到右框，自动缩字号，不压图）
    nx0 = ix0 + (59 * sc if data_rows else 3 * sc)
    maxw = ix1 - 2 * sc - nx0
    avail = max(18 * sc, (ey0 - 3 * sc) - (ty + 1.5 * sc))
    fh = 2.1 * sc
    while True:
        lines = ["说明："]
        for i, it in enumerate(notes):
            cur, pre = "", "%d. " % (i + 1)
            for ch in it:
                if M.text_w(pre + cur + ch, fh) * 1.5 > maxw:
                    lines.append(pre + cur)
                    cur, pre = "", "    "
                cur += ch
            lines.append(pre + cur)
        if len(lines) * 1.4 * fh <= avail or fh <= 1.3 * sc:
            break
        fh -= 0.1 * sc
    if len(lines) * 1.4 * fh > avail:
        say("  ！说明放不下：%s（%d 行）" % (no, len(lines)))
    for i, n in enumerate(lines):
        T(n, nx0, ty + 1.5 * sc + 1.4 * fh * (len(lines) - 1 - i), fh, align=TA.BOTTOM_LEFT)
    # 指北（图左 = 北），放在右上角图名那一行
    ax, ay = ix1 - 8 * sc, iy1 - 7 * sc
    r = 3.6 * sc
    msp.add_circle((ax, ay), r, dxfattribs=dict(layer="稔田-说明"))
    msp.add_solid([(ax - r, ay), (ax + r * 0.5, ay + r * 0.28), (ax + r * 0.5, ay - r * 0.28)], dxfattribs=dict(layer="稔田-说明"))
    T("北", ax - r - 2.5 * sc, ay, 2.6 * sc)
    return (fx0, fy0, fx1, fy1)


# ============================================================================ XF-02–07 防火分区及安全疏散
def draw_evac(sh, key, fd, ff):
    Wd, D = ff["W"], ff["D"]
    PL(sh, [(-0.55, -0.55), (Wd + 0.55, -0.55), (Wd + 0.55, D + 0.55), (-0.55, D + 0.55)], "消防-防火分区", closed=True, **LT)
    k = 0

    def inner_text(lines, m, u, layer, h):
        """出口旁的字写在楼里面：往里 1.6 m 起，朝里排。"""
        dX, dY = u[1], -u[0]                                   # 往里（局部 -u）在图上的方向
        al = TA.MIDDLE_RIGHT if dX < -0.5 else (TA.MIDDLE_LEFT if dX > 0.5 else TA.MIDDLE_CENTER)
        for j, t in enumerate(lines):
            jj = len(lines) - 1 - j                                # 竖着排时第一行在最里面（图上在上）
            p = (m[0] - u[0] * (1.5 + (0.0 if abs(dX) > 0.5 else 0.55 * jj)), m[1] - u[1] * (1.5 + (0.0 if abs(dX) > 0.5 else 0.55 * jj)))
            x, y = sh.P(*p)
            if abs(dX) > 0.5:
                y -= j * h * 1.45
            sh.text(t, x, y, h if j == 0 else h * 0.85, layer, align=al)
    for e in ff["ex"]:
        m = mid(e["seg"])
        u = outward(e, Wd, D)
        PL(sh, [(e["seg"][0], e["seg"][1]), (e["seg"][2], e["seg"][3])], "消防-安全出口" if e in ff["ok"] or e["kind"] in ("stairhall", "discharge") else "消防-待核", lineweight=70)
        if e in ff["ok"]:
            k += 1
            a = (m[0] - u[0] * 1.2, m[1] - u[1] * 1.2)
            b = (m[0] + u[0] * 1.6, m[1] + u[1] * 1.6)
            arrow_local(sh, a, b, "消防-安全出口")
            e["no"] = "①②③④⑤⑥⑦⑧"[k - 1] if k <= 8 else str(k)
            inner_text(["安全出口%s" % e["no"], "净宽 %d%s" % (round(e["w"] * 1000), " · 乙级防火门" if e["kind"] == "stair" else "")], m, u, "消防-安全出口", 300)
        elif e["kind"] == "discharge":
            arrow_local(sh, (m[0], m[1] + 0.35), (m[0], m[1] - 1.6), "消防-安全出口")
            TX(sh, "楼梯出楼口", m[0] + 0.69, m[1] - 2.7, 164, "消防-标注")
        elif e["kind"] in ("roller", "link"):
            lab = {"roller": ["卷帘门", "不计入疏散"], "link": ["连廊门洞", "防火卷帘"], "room": [e["name"].split("外门")[0].split("新开")[0], "该房间专用门"]}[e["kind"]]
            inner_text(lab, m, u, "消防-待核" if e["kind"] != "room" else "消防-标注", 240)
    far = ff["far"]
    if far:
        PL(sh, [far["p"], far["q"]], "消防-疏散距离", lineweight=35, **LT)
        x, y = sh.P(*far["p"])
        sh.msp.add_circle((x, y), 300, dxfattribs=dict(layer="消防-疏散距离"))
        mx, my = (far["p"][0] + far["q"][0]) / 2, (far["p"][1] + far["q"][1]) / 2
        lim = ("≤ %d m（GB 50016 表 3.7.4，丙类多层）" % ff["dlim"]) if ff["dlim"] else "（仓库不限，供参考）"
        TX(sh, "最远点 → %s 直线距离 %.1f m %s" % (far["exit"], far["d"], lim), mx + 0.9, my, 340, "消防-疏散距离")
    for r in ff["offices"]:
        u = unary_union([sbox(*q) for q in r["rects"]])
        for g in getattr(u, "geoms", [u]):
            PL(sh, list(g.exterior.coords)[:-1], "消防-防火隔墙", closed=True, lineweight=50)
    for i, (s, p) in enumerate(ff["flags"]):
        flag_text(sh, s, p, i + 1)


def evac_notes(key, ff):
    n = []
    n.append("防火分区：本层一个防火分区，建筑面积 %s ㎡；%s。" % (format(round(ff["area"]), ","), ff["lim_txt"]))
    ok = ff["ok"]
    n.append("安全出口 %d 个：%s。" % (len(ok), "；".join("%s%s 净宽 %d" % (e.get("no", ""), e["name"], round(e["w"] * 1000)) for e in ok) or "无"))
    if ff["far"]:
        n.append("疏散距离：本层最远点到最近安全出口直线距离 %.1f m%s。" % (ff["far"]["d"], "，限值 %d m（丙类多层厂房，一、二级）" % ff["dlim"] if ff["dlim"] else "（仓库无此限值）"))
    n.append("疏散宽度：设计人数按 %d 人估算（%s；待生产部按每班实际人数确认），3 层厂房每百人 %.1f m（表 3.7.5）→ 需 %.2f m，现有 %.2f m；门 ≥ 0.90 m、楼梯 ≥ 1.10 m、首层外门 ≥ 1.20 m。"
             % (ff["n"], ff["n_txt"], ff["per100"], ff["need"], ff["have"]))
    for s in ff["spec"]:
        n.append(s.rstrip("。") + "。")
    for i, (s, _p) in enumerate(ff["flags"]):
        n.append("【待核 %d】%s。" % (i + 1, s))
    n.append("底图：结构取自装修公司实测原始平面图，布置为本方案；面积按外墙外皮；最远点按 0.5 m 网格算直线距离（厂房按直线距离）。本图须由有资质的设计单位复核、深化、盖章后报审。")
    return n


def evac_rows(key, ff):
    return [("场所", ff["place"]), ("危险性", ff["cls"].split("（")[0]), ("分区面积", "%s / %s ㎡" % (format(round(ff["area"]), ","), format(ff["lim"], ","))),
            ("安全出口", "%d 个" % len(ff["ok"])), ("最远距离", ("%.1f m" % ff["far"]["d"]) if ff["far"] else "—"),
            ("估算人数", "%d 人" % ff["n"]), ("需 / 有宽度", "%.2f / %.2f m" % (ff["need"], ff["have"]))]


# ============================================================================ XF-08–13 应急照明、疏散指示、灭火器
def aisle_rects(fd):
    out = []
    for r in fd["rooms"]:
        if r.get("aisle") or r["name"].endswith("通道") or "走廊" in r["name"] or "车道" in r["name"]:
            for q in r["rects"]:
                w, h = q[2] - q[0], q[3] - q[1]
                if min(w, h) >= 0.9 and max(w, h) >= 3.0:
                    out.append(q)
    return out


def sym_exit(sh, p, along_x, lab="E"):
    w, h = (1.0, 0.5) if along_x else (0.5, 1.0)
    PL(sh, [(p[0] - w / 2, p[1] - h / 2), (p[0] + w / 2, p[1] - h / 2), (p[0] + w / 2, p[1] + h / 2), (p[0] - w / 2, p[1] + h / 2)], "消防-疏散指示", closed=True)
    TX(sh, lab, p[0], p[1], 300, "消防-疏散指示")


def sym_dir(sh, p, d):
    w = 0.45
    PL(sh, [(p[0] - w, p[1] - w), (p[0] + w, p[1] - w), (p[0] + w, p[1] + w), (p[0] - w, p[1] + w)], "消防-疏散指示", closed=True)
    a = (p[0] - d[0] * 0.3, p[1] - d[1] * 0.3)
    b = (p[0] + d[0] * 0.38, p[1] + d[1] * 0.38)
    arrow_local(sh, a, b, "消防-疏散指示", head=0.28, width=0.3)


def sym_light(sh, p):
    x, y = sh.P(*p)
    sh.msp.add_circle((x, y), 300, dxfattribs=dict(layer="消防-应急照明"))
    h = sh.msp.add_hatch(color=2, dxfattribs=dict(layer="消防-应急照明"))
    h.paths.add_edge_path().add_arc((x, y), 300, 90, 270)
    h.paths[-1].add_line((x, y - 300), (x, y + 300))


def sym_ext(sh, p):
    x, y = sh.P(*p)
    r = 420
    sh.msp.add_lwpolyline([(x - r, y - r * 0.7), (x + r, y - r * 0.7), (x, y + r)], close=True, dxfattribs=dict(layer="消防-灭火器"))
    sh.text("2", x, y - r * 0.15, 300, "消防-灭火器")


def draw_light(sh, key, fd, ff):
    Wd, D = ff["W"], ff["D"]
    corepoly = unary_union([sbox(*q) for c in ff["cores"] for q in c["rects"]] or [sbox(0, 0, 0, 0)])
    tl = [LineString([(e["seg"][0], e["seg"][1]), (e["seg"][2], e["seg"][3])]) for e in ff["targets"]]

    def dist(p):
        return min((ls.distance(Point(p)) for ls in tl), default=0)
    cnt = defaultdict(int)
    # 安全出口标志灯：每个安全出口 / 楼梯门 + 面积 > 100 ㎡ 砌墙房间的门（疏散门）
    for e in ff["ok"] + [x for x in ff["ex"] if x["kind"] in ("stairhall", "discharge")]:
        m = mid(e["seg"])
        u = outward(e, Wd, D)
        p = (m[0] - u[0] * 0.6, m[1] - u[1] * 0.6)
        sym_exit(sh, p, abs(e["seg"][2] - e["seg"][0]) > abs(e["seg"][3] - e["seg"][1]))
        cnt["exit"] += 1
    for r in fd["rooms"]:
        if not r.get("walled") or r.get("core"):
            continue
        a = unary_union([sbox(*q) for q in r["rects"]]).area
        if a <= 100:
            continue
        for d in r.get("doors") or []:
            m = mid(d)
            sym_exit(sh, m, abs(d[2] - d[0]) > abs(d[3] - d[1]))
            cnt["exit"] += 1
    # 方向标志灯：通道中线，间距 ≤ 15 m，箭头朝离安全出口近的那头
    for q in aisle_rects(fd):
        w, h = q[2] - q[0], q[3] - q[1]
        along_y = h >= w
        L = h if along_y else w
        n = max(1, int(math.ceil(L / 15.0)))
        for i in range(n):
            t = (i + 0.5) / n
            p = ((q[0] + q[2]) / 2, q[1] + h * t) if along_y else (q[0] + w * t, (q[1] + q[3]) / 2)
            if corepoly.contains(Point(p)):
                continue
            d1 = (0, 1) if along_y else (1, 0)
            pa = (p[0] + d1[0] * 2, p[1] + d1[1] * 2)
            pb = (p[0] - d1[0] * 2, p[1] - d1[1] * 2)
            d = d1 if dist(pa) < dist(pb) else (-d1[0], -d1[1])
            sym_dir(sh, p, d)
            cnt["dir"] += 1
    # 疏散照明：约 8 m 网格（吊顶 / 梁下），楼梯间每层 1 盏
    g = 8.0
    nx, ny = max(1, int(round((Wd - 0.4) / g))), max(1, int(round((D - 0.4) / g)))
    for i in range(nx):
        for j in range(ny):
            p = (0.2 + (Wd - 0.4) * (i + 0.5) / nx, 0.2 + (D - 0.4) * (j + 0.5) / ny)
            if corepoly.contains(Point(p)):
                continue
            sym_light(sh, p)
            cnt["light"] += 1
    for c in ff["cores"]:
        if "楼梯" in c["name"]:
            q = c["rects"][0]
            sym_light(sh, ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2))
            cnt["light"] += 1
    # 灭火器：A 类中危险级，手提式最大保护距离 20 m（按 18 m 直线），每点 2 具 MF/ABC4（2A）
    R = 18.0
    pts = []
    y = 0.5
    while y < D - 0.3:
        x = 0.5
        while x < Wd - 0.3:
            if not corepoly.contains(Point(x, y)):
                pts.append((x, y))
            x += 1.0
        y += 1.0
    cand = []
    for q in aisle_rects(fd):
        w, h = q[2] - q[0], q[3] - q[1]
        along_y = h >= w
        L = h if along_y else w
        k = max(1, int(L // 2.0))
        for i in range(k + 1):
            t = i / k
            cand.append(((q[0] + q[2]) / 2, q[1] + h * t) if along_y else (q[0] + w * t, (q[1] + q[3]) / 2))
    for e in ff["ok"] + [x for x in ff["ex"] if x["kind"] in ("stairhall", "discharge")]:
        m = mid(e["seg"])
        u = outward(e, Wd, D)
        cand.append((m[0] - u[0] * 1.5, m[1] - u[1] * 1.5))
    if not cand:
        cand = pts[::7]
    cand = [c for c in cand if not corepoly.contains(Point(c)) and 0.3 < c[0] < Wd - 0.3 and 0.3 < c[1] < D - 0.3]
    left = set(range(len(pts)))
    chosen = []
    while left:
        best, bc = None, -1
        for c in cand:
            cov = sum(1 for i in left if math.dist(c, pts[i]) <= R)
            if cov > bc:
                best, bc = c, cov
        if bc <= 0:
            cand = [pts[i] for i in left]                          # 通道够不着的地方，用格点补
            continue
        chosen.append(best)
        left = {i for i in left if math.dist(best, pts[i]) > R}
    Q = ff["area"] / 75.0                                           # 中危险级 75 ㎡/A，修正系数按 1.0（有喷淋 / 消火栓时由设计折减）
    need_pts = int(math.ceil(Q / 4.0))
    while len(chosen) < need_pts:
        far_c = max(cand, key=lambda c: min(math.dist(c, h) for h in chosen))
        chosen.append(far_c)
    if key == "26栋1F":                                             # 原料暂存间单独一个点（防火墙隔开）
        fr = _wms().get("FIRE26")
        if fr:
            oy = _wms()["B26"]["oy"]
            q = fr["rect"]
            chosen.append(((q[0] + q[2]) / 2 - 1.2, (q[1] + q[3]) / 2 - oy))
    for p in chosen:
        sym_ext(sh, p)
    for c in ff["cores"]:                                           # 电房：门外放一点（E 类，ABC 干粉或二氧化碳）
        if "电房" in c["name"]:
            q = c["rects"][0]
            p = ((q[0] + q[2]) / 2, q[3] + 0.8 if q[3] < D / 2 else q[1] - 0.8)
            sym_ext(sh, p)
            chosen.append(p)
    cnt["ext_pts"] = len(chosen)
    cnt["ext"] = 2 * len(chosen)
    cnt["Q"] = Q
    return cnt


def light_notes(key, ff, cnt):
    return ["应急照明（半黑圆）按约 8 m 网格示意布置，楼梯间每层 1 盏；地面水平最低照度、灯具功率、数量、回路和集中电源 / 应急照明配电箱按 GB 51309 由电气设计计算确定。本层示意 %d 盏。" % cnt["light"],
            "安全出口标志灯（E）：每个安全出口、楼梯间门，及面积大于 100 ㎡ 房间的疏散门上方，示意 %d 个；疏散方向标志灯（箭头）沿主要通道中线，间距 ≤ 15 m（标志面与疏散方向垂直时的上限按 GB 51309），示意 %d 个，箭头指向较近的安全出口。" % (cnt["exit"], cnt["dir"]),
            "灭火器（三角，数字 = 具数）：A 类火灾、按中危险级（丙类厂房 / 仓库），手提式最大保护距离 20 m（按 18 m 直线布点留余量），单具 MF/ABC4（2A），每点 2 具；本层面积需配置灭火级别约 %.0f A（75 ㎡/A，未折减），示意 %d 个点、%d 具。设有喷淋、室内消火栓时按 GB 50140 第 7.3.2 条折减。" % (cnt["Q"], cnt["ext_pts"], cnt["ext"]),
            "电房门外设点配适用 E 类火的灭火器；洁净区内灭火器放墙边嵌入式箱，不占通道。",
            "布点是按规则自动示意的底图，不是电气 / 消防施工图；最终以设计单位计算和出图为准。"]


# ============================================================================ XF-01 总平面示意、XF-14 连廊雨棚
class Free:
    """自由放置的一张图：局部 (x 东, y 北) m → 图上（图左 = 北）。"""
    def __init__(self, msp, ox, oy, k=1000.0):
        self.msp, self.ox, self.oy, self.k = msp, ox, oy, k

    def P(self, x, y):
        return (self.ox - y * self.k, self.oy + x * self.k)

    def poly(self, pts, layer, closed=False, **kw):
        return self.msp.add_lwpolyline(pts, close=closed, dxfattribs=dict(layer=layer, **kw))

    def text(self, s, x, y, h, layer, rot=0, align=TA.MIDDLE_CENTER):
        t = self.msp.add_text(s, height=h, rotation=rot, dxfattribs=dict(layer=layer, style="RT_HEI", width=0.8))
        t.set_placement((x, y), align=align)
        return t


def lin_dim(msp, p1, p2, base, ang, txt=None, layer="稔田-尺寸", dimstyle="RT_DIM"):
    d = msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=ang, dimstyle=dimstyle, text=txt or "<>", dxfattribs=dict(layer=layer))
    d.render()


def draw_site(msp, ox, oy):
    W = _wms()
    s = Free(msp, ox, oy)
    b26 = next(x for x in W["buildings"] if x["id"] == "26栋")
    b28 = next(x for x in W["buildings"] if x["id"] == "28栋")
    y26 = W["B26"]["oy"]
    y28 = W["WH"]["oy"]
    g0, g1 = W["LINK_RECTS"][0][1], W["LINK_RECTS"][0][3]
    R = lambda q: [s.P(q[0], q[1]), s.P(q[2], q[1]), s.P(q[2], q[3]), s.P(q[0], q[3])]
    q26 = [0, y26, b26["w"], y26 + b26["d"]]
    q28 = [0, g1, b28["w"], g1 + b28["d"]]
    for q, nm, use in ((q26, "26栋", "厂房 3 层（1F 注塑 / 2F、3F 组装、包装）"), (q28, "28栋", "1F 仓库（智能仓储）/ 2F、3F 厂房")):
        s.poly(R(q), "消防-总图", closed=True, lineweight=70)
        h = s.msp.add_hatch(color=8, dxfattribs=dict(layer="消防-总图细线"))
        h.set_pattern_fill("ANSI31", scale=60)
        h.paths.add_polyline_path(R(q), is_closed=True)
        cx, cy = s.P((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
        s.text(nm, cx, cy + 3500, 1600, "消防-总图")
        s.text(use, cx, cy, 800, "消防-总图")
        s.text("占地 %s ㎡ · 3 层 · 高约 14 m（待核）· 耐火等级二级（待核）" % format(round((q[2] - q[0]) * (q[3] - q[1])), ","), cx, cy - 2200, 700, "消防-总图")
    lq = W["LINK_RECTS"][0]
    s.poly(R(lq), "消防-连廊", closed=True, lineweight=50)
    cx, cy = s.P((lq[0] + lq[2]) / 2, (lq[1] + lq[3]) / 2)
    s.text("连廊", cx, cy + 700, 700, "消防-连廊")
    s.text("雨棚+毛玻璃", cx, cy - 500, 500, "消防-连廊")
    yw = W.get("YARD_WALL_REMOVED")
    if yw:
        s.poly([s.P(yw["x0"], (yw["y0"] + yw["y1"]) / 2), s.P(yw["x1"], (yw["y0"] + yw["y1"]) / 2)], "消防-总图细线", linetype="DASHED", ltscale=200)
        x, y = s.P(yw["x1"] + 0.8, (yw["y0"] + yw["y1"]) / 2)
        s.text("原院墙（拆除）", x, y, 600, "消防-总图细线", align=TA.MIDDLE_LEFT, rot=90)
    ch = W.get("CHEM28")
    if ch:
        q = [ch["rect"][0], ch["rect"][1] + y28, ch["rect"][2], ch["rect"][3] + y28]
        s.poly(R(q), "消防-总图", closed=True)
        cx, cy = s.P((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
        s.text("化学品仓", cx, cy + 500, 650, "消防-总图")
        s.text("（现有楼外小房）", cx, cy - 500, 500, "消防-总图")
    # 间距
    lin_dim(msp, s.P(3.0, y26 + b26["d"]), s.P(3.0, g1), s.P(3.0, (y26 + b26["d"] + g1) / 2), 0, dimstyle="RT_DIM_S")
    x, y = s.P(-1.2, (y26 + b26["d"] + g1) / 2)
    s.text("间距 %.2f m（< 10 m，待核）" % (g1 - y26 - b26["d"]), x, y, 600, "消防-待核")
    # 周边（待园区总图）
    mid_y = (y26 + g1 + b28["d"]) / 2
    x, y = s.P(-4.5, mid_y)
    s.text("西侧：园区道路 / 大门 / 宿舍楼（位置、宽度待园区总平面图或测绘图）", x, y, 750, "消防-待核")
    x, y = s.P(-7.0, mid_y)
    s.text("消防车道、消防车登高操作场地、室外消火栓、水泵接合器：现场核实后补画", x, y, 750, "消防-待核")
    x, y = s.P(b26["w"] + 9.5, mid_y)
    s.text("东侧：东院墙、相邻地块（待园区总平面图）", x, y, 750, "消防-待核")
    ext = ((s.P(0, g1 + b28["d"])[0] - 3000, s.P(-8.5, 0)[1]), (s.P(0, y26)[0] + 3000, s.P(b26["w"] + 11, 0)[1]))
    return ext


def draw_link(msp, ox, oy):
    """连廊雨棚：上排 平面（左）+ 横剖面（右），下排 东立面。1:100，图上单位 mm（1 m = 1000）。
    ox, oy = 这张图形区的左下角。平面图左 = 北（同各层平面），剖面看向北（西在左），立面从东往西看（南在左）。"""
    W = _wms()
    lq = W["LINK_RECTS"][0]
    x0, x1 = lq[0], lq[2]
    y0, y1 = lq[1], lq[3]
    Lg, Bw = y1 - y0, x1 - x0
    k = 1000.0
    H_eave = 4.0
    C = W.get("LINK_CONV")
    hi = (C or {}).get("hi") or {}

    def add(pts, layer, closed=False, **kw):
        return msp.add_lwpolyline(pts, close=closed, dxfattribs=dict(layer=layer, **kw))

    def T(s, p, h, layer, align=TA.MIDDLE_CENTER, rot=0):
        t = msp.add_text(s, height=h * 1.35, rotation=rot, dxfattribs=dict(layer=layer, style="RT_HEI", width=0.8))
        t.set_placement(p, align=align)

    def dim(p1, p2, base, ang, txt=None):
        lin_dim(msp, p1, p2, base, ang, txt=txt, dimstyle="RT_DIM_L")

    # ---------------- 平面：X = 北→南（左→右），Y = 西→东（下→上）
    PX0, PY0 = ox + 2.6 * k, oy + 10.2 * k

    def P(x, y):
        return (PX0 + (y1 - y) * k, PY0 + (x - x0) * k)

    def R(q):
        return [P(q[0], q[1]), P(q[2], q[1]), P(q[2], q[3]), P(q[0], q[3])]
    add(R([x0 - 2.2, y0 - 0.25, x1 + 2.2, y0]), "消防-总图", True)        # 26栋北外墙一段（右）
    add(R([x0 - 2.2, y1, x1 + 2.2, y1 + 0.25]), "消防-总图", True)        # 28栋南外墙一段（左）
    for xx, yy, s in ((x0 + Bw / 2, y0 - 0.85, "26栋北外墙 · 门洞设防火卷帘"), (x0 + Bw / 2, y1 + 0.85, "28栋南外墙 · 门洞设防火卷帘")):
        T(s, P(xx, yy), 150, "消防-标注", rot=90)
    add(R([x0 - 0.3, y0 + 0.05, x1 + 0.3, y1 - 0.05]), "消防-连廊", True, linetype="DASHED", ltscale=12)
    for xx in (x0, x1):
        add([P(xx, y0 + 0.1), P(xx, y1 - 0.1)], "消防-玻璃", lineweight=50)
    ncol = max(3, int(math.ceil(Lg / 4.8)) + 1)
    ys = [y0 + 0.3 + (Lg - 0.6) * i / (ncol - 1) for i in range(ncol)]
    for yy in ys:
        for xx in (x0, x1):
            add(R([xx - 0.075, yy - 0.075, xx + 0.075, yy + 0.075]), "消防-钢结构", True)
    if C:
        add(R([C["x"] - C["w"] / 2, y0 + 0.05, C["x"] + C["w"] / 2, y1 - 0.05]), "稔田-设备", True)
        T("双层辊道输送线（架高）", P(C["x"], (y0 + y1) / 2), 140, "稔田-设备文字")
    T("人行 / 地牛通道", P(x0 + 1.2, (y0 + y1) / 2), 150, "消防-标注")
    T("毛玻璃（西）", P(x0 - 0.45, (y0 + y1) / 2 + 2.2), 120, "消防-玻璃")
    T("毛玻璃（东）", P(x1 + 0.45, (y0 + y1) / 2 + 2.2), 120, "消防-玻璃")
    dim(P(x0, y0 + 1.0), P(x1, y0 + 1.0), P(x0, y0 + 0.6), 90)
    dim(P(x1 + 0.9, y0), P(x1 + 0.9, y1), P(x1 + 0.9, y0), 0)
    for a, b in zip(ys, ys[1:]):
        dim(P(x0 - 0.9, a), P(x0 - 0.9, b), P(x0 - 0.9, a), 0)
    T("连廊平面  1:100", (PX0 + Lg * k / 2, PY0 - 3.1 * k), 280, "稔田-说明")
    # ---------------- 横剖面（看向北，西在左）
    SX0, SY0 = ox + 16.6 * k, oy + 9.6 * k

    def S(u, z):
        return (SX0 + u * k, SY0 + z * k)
    add([S(-1.2, 0), S(Bw + 1.2, 0)], "消防-总图")
    for u in (0, Bw):
        add([S(u - 0.075, 0), S(u + 0.075, 0), S(u + 0.075, H_eave), S(u - 0.075, H_eave)], "消防-钢结构", True)
    add([S(-0.3, H_eave), S(Bw + 0.3, H_eave + 0.1), S(Bw + 0.3, H_eave + 0.3), S(-0.3, H_eave + 0.2)], "消防-钢结构", True)
    for u in (0.08, Bw - 0.08):
        add([S(u, 0.1), S(u, H_eave - 0.05)], "消防-玻璃", lineweight=50)
    if C:
        cu = C["x"] - x0
        for z in (hi.get("dn", 2.14), hi.get("up", 2.54)):
            add([S(cu - C["w"] / 2, z), S(cu + C["w"] / 2, z)], "稔田-设备", lineweight=50)
        T("输送线", S(cu, hi.get("up", 2.54) + 0.35), 130, "稔田-设备文字")
    T("人行 / 地牛", S(1.2, 0.5), 130, "消防-标注")
    dim(S(-0.7, 0), S(-0.7, H_eave), S(-0.7, 0), 90, txt="檐口底约%d（待定）" % round(H_eave * 1000))
    dim(S(0, -0.6), S(Bw, -0.6), S(0, -0.6), 0)
    T("连廊横剖面  1:100", (SX0 + Bw * k / 2, SY0 - 1.7 * k), 280, "稔田-说明")
    # ---------------- 东立面（从东往西看，南在左）
    EX0, EY0 = ox + 2.6 * k, oy + 1.6 * k

    def E(v, z):
        return (EX0 + v * k, EY0 + z * k)
    add([E(-1.5, 0), E(Lg + 1.5, 0)], "消防-总图")
    add([E(-0.3, 0), E(0, 0), E(0, 5.6), E(-0.3, 5.6)], "消防-总图", True)
    add([E(Lg, 0), E(Lg + 0.3, 0), E(Lg + 0.3, 5.6), E(Lg, 5.6)], "消防-总图", True)
    for v in (yy - y0 for yy in ys):
        add([E(v - 0.075, 0), E(v + 0.075, 0), E(v + 0.075, H_eave), E(v - 0.075, H_eave)], "消防-钢结构", True)
    add([E(0.02, H_eave), E(Lg - 0.02, H_eave), E(Lg - 0.02, H_eave + 0.3), E(0.02, H_eave + 0.3)], "消防-钢结构", True)
    npan = int(math.ceil(Lg / 1.2))
    for i in range(1, npan):
        v = Lg * i / npan
        add([E(v, 0.1), E(v, H_eave - 0.05)], "消防-玻璃")
    add([E(0.1, 0.1), E(Lg - 0.1, 0.1)], "消防-玻璃")
    T("26栋", E(-0.8, 2.8), 220, "消防-标注", align=TA.MIDDLE_RIGHT)
    T("28栋", E(Lg + 0.8, 2.8), 220, "消防-标注", align=TA.MIDDLE_LEFT)
    T("钢化夹胶磨砂（毛）玻璃 A 级", E(Lg / 2, 2.0), 160, "消防-玻璃")
    dim(E(0, -0.6), E(Lg, -0.6), E(0, -0.6), 0)
    for a, b in zip(ys, ys[1:]):
        dim(E(a - y0, H_eave + 0.9), E(b - y0, H_eave + 0.9), E(a - y0, H_eave + 0.9), 0)
    T("连廊东立面（西立面同）  1:100", (EX0 + Lg * k / 2, EY0 - 1.6 * k), 280, "稔田-说明")
    ext = ((ox, oy), (ox + 24.0 * k, oy + 17.4 * k))
    return ext, dict(L=Lg, B=Bw, ncol=ncol, eave=H_eave)


# ============================================================================ XF-00 目录、图例、总说明
SHEETS = [("XF-00", "目录、图例及消防设计说明（底图）")]


def draw_cover(msp, x0, y1, sheets, sc, extra):
    W, H = A3W * sc, A3H * sc
    fx0, fy1 = x0, y1
    fx1, fy0 = fx0 + W, fy1 - H
    msp.add_lwpolyline([(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)], close=True, dxfattribs=dict(layer="稔田-图框细线"))
    ix0, iy0, ix1, iy1 = fx0 + 25 * sc, fy0 + 5 * sc, fx1 - 5 * sc, fy1 - 5 * sc
    msp.add_lwpolyline([(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)], close=True, dxfattribs=dict(layer="稔田-图框"))

    def T(s, x, y, h, align=TA.BOTTOM_LEFT, layer="稔田-说明"):
        t = msp.add_text(s, height=h, dxfattribs=dict(layer=layer, style="RT_HEI", width=0.8))
        t.set_placement((x, y), align=align)
    T("深圳市开颜医疗器械有限公司 稔田厂区 · 消防报建底图", (ix0 + ix1) / 2, iy1 - 14 * sc, 7 * sc, TA.MIDDLE_CENTER)
    T("版本 %s　%s　结构底图：装修公司实测原始平面图（2026-11-13）　26栋1F：洁净车间方案" % (DATE, STAGE), (ix0 + ix1) / 2, iy1 - 23 * sc, 3.0 * sc, TA.MIDDLE_CENTER)
    y = iy1 - 36 * sc
    T("图纸目录", ix0 + 6 * sc, y, 4.2 * sc)
    for i, (no, nm) in enumerate(sheets):
        T("%s　%s" % (no, nm), ix0 + 8 * sc, y - (7 + 5.4 * i) * sc, 2.8 * sc)
    # 图例
    lx = ix0 + 130 * sc
    T("图例", lx, y, 4.2 * sc)
    rows = [("消防-防火分区", "防火分区界线（点划线）及分区编号、面积"), ("消防-安全出口", "安全出口（绿色箭头 → 室外 / 楼梯间）"),
            ("消防-疏散距离", "最远点到最近安全出口的直线距离"), ("消防-防火隔墙", "办公等用房：2.50 h 防火隔墙范围（紫框）"),
            ("消防-待核", "红圈编号 = 待核 / 不满足事项，见各图说明"), ("稔田-防火墙", "防火墙 ≥ 3.00 h（中间仓库）"),
            ("消防-疏散指示", "E = 安全出口标志灯；方框箭头 = 疏散方向标志灯"), ("消防-应急照明", "半黑圆 = 疏散照明灯（示意）"),
            ("消防-灭火器", "三角 = 灭火器设置点，数字 = 具数（MF/ABC4）")]
    for i, (lay, t) in enumerate(rows):
        yy = y - (7 + 5.4 * i) * sc
        msp.add_line((lx + 2 * sc, yy + 1 * sc), (lx + 16 * sc, yy + 1 * sc), dxfattribs=dict(layer=lay, lineweight=50, ltscale=20))
        T(t, lx + 19 * sc, yy, 2.6 * sc)
    # 总说明
    T("消防设计说明（底图，供设计单位编写说明专篇）", ix0 + 6 * sc, iy0 + 118 * sc, 4.0 * sc)
    notes = extra
    fh = 2.3 * sc
    maxw = (ix1 - ix0) - 16 * sc
    lines = []
    for i, it in enumerate(notes):
        cur, pre = "", "%d. " % (i + 1)
        for ch in it:
            if M.text_w(pre + cur + ch, fh) * 1.45 > maxw:
                lines.append(pre + cur)
                cur, pre = "", "    "
            cur += ch
        lines.append(pre + cur)
    top = iy0 + 113 * sc
    while len(lines) * 1.45 * fh > top - iy0 - 4 * sc and fh > 1.5 * sc:
        fh -= 0.1 * sc
        lines = []
        for i, it in enumerate(notes):
            cur, pre = "", "%d. " % (i + 1)
            for ch in it:
                if M.text_w(pre + cur + ch, fh) * 1.45 > maxw:
                    lines.append(pre + cur)
                    cur, pre = "", "    "
                cur += ch
            lines.append(pre + cur)
    for i, n in enumerate(lines):
        T(n, ix0 + 6 * sc, top - (i + 1) * 1.45 * fh, fh)
    return (fx0, fy0, fx1, fy1)


# ============================================================================ 主程序
def new_doc():
    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.header["$INSUNITS"] = 4
    doc.styles.add("RT_HEI", font="simhei.ttf")
    doc.styles.add("RT_NUM", font="arial.ttf")
    for name, col, lt, lw in M.LAYERS + XF_LAYERS:
        if name not in doc.layers:
            doc.layers.add(name, color=col, linetype=lt, lineweight=lw)
    ds = doc.dimstyles.new("RT_DIM")
    for k, v in dict(dimtxt=200, dimasz=100, dimtsz=80, dimexe=80, dimexo=60, dimgap=40, dimdec=0, dimtad=1, dimtih=0, dimtoh=0,
                     dimclrd=1, dimclre=1, dimclrt=1, dimlfac=1, dimtxsty="RT_NUM").items():
        setattr(ds.dxf, k, v)
    for nm, f in (("RT_DIM_S", 400 / 160.0), ("RT_DIM_L", 100 / 160.0 * 1.35)):    # 总平面 1:400、连廊 1:100 用的尺寸样式
        d2 = doc.dimstyles.new(nm)
        for k, v in dict(dimtxt=200 * f, dimasz=100 * f, dimtsz=80 * f, dimexe=80 * f, dimexo=60 * f, dimgap=40 * f, dimdec=0, dimtad=1, dimtih=0, dimtoh=0,
                         dimclrd=1, dimclre=1, dimclrt=1, dimlfac=1, dimtxsty="RT_NUM").items():
            setattr(d2.dxf, k, v)
    return doc


def load_src():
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
    return src, picked


def build(kind, src, picked, summary):
    """kind = evac（XF-00/01/02–07/14）或 light（XF-08–13）。返回 (DXF 路径, [(图号, 图名, 框)])。"""
    doc = new_doc()
    msp = doc.modelspace()
    loader = xref.Loader(src, doc, conflict_policy=xref.ConflictPolicy.KEEP)
    allh = {e.dxf.handle for k in ORDER for e in picked[k]}
    loader.load_modelspace(filter_fn=lambda e: e.dxf.handle in allh)
    loader.execute()
    frames = []
    allx0, ally1 = 1e18, -1e18
    base = M.base_by_sheet(msp, ORDER)
    for i, key in enumerate(ORDER):
        start = len(msp)
        sh, fd = M.draw_floor(doc, msp, key, picked[key], logistics=True)
        if key in ("26栋1F", "28栋2F"):
            M.strip_demolished(sh, key, fd, base[key], M.plan_walls(sh, list(msp)[start:])[1])
        ff = summary.get(key) or floor_fire(key, fd)
        summary[key] = ff
        ext = bbox.extents([e for e in picked[key] if e.dxf.layer in ("01-原建筑墙、柱", "01-平面外尺寸")])
        ext = ((ext.extmin.x, ext.extmin.y), (ext.extmax.x, ext.extmax.y))
        b, fl = key[:3], key[3:]
        if kind == "evac":
            draw_evac(sh, key, fd, ff)
            no, title = "XF-%02d" % (2 + i), "%s%s防火分区及安全疏散平面图" % (b, CNF[fl])
            hdr = [("防火分区 %s-%s · 建筑面积 %s ㎡（限值 %s ㎡）" % (key[:2], key[3:], format(round(ff["area"]), ","), format(ff["lim"], ",")), "消防-防火分区"),
                   ("%s · 火灾危险性 %s · 耐火等级二级（待核）" % (ff["place"], ff["cls"]), "消防-防火分区")]
            fr = xf_frame(msp, sh, ext, no, title, "FIRE COMPARTMENT & EVACUATION PLAN", evac_notes(key, ff), data_rows=evac_rows(key, ff), header=hdr)
        else:
            cnt = draw_light(sh, key, fd, ff)
            ff["cnt"] = cnt
            no, title = "XF-%02d" % (8 + i), "%s%s应急照明、疏散指示及灭火器配置平面图" % (b, CNF[fl])
            fr = xf_frame(msp, sh, ext, no, title, "EMERGENCY LIGHTING, EXIT SIGNS & EXTINGUISHERS", light_notes(key, ff, cnt),
                          data_rows=[("疏散照明", "%d 盏（示意）" % cnt["light"]), ("出口标志灯", "%d 个" % cnt["exit"]), ("方向标志灯", "%d 个" % cnt["dir"]),
                                     ("灭火器", "%d 点 / %d 具" % (cnt["ext_pts"], cnt["ext"])), ("需配级别", "约 %.0f A" % cnt["Q"])])
        frames.append((no, title, fr))
        allx0, ally1 = min(allx0, fr[0]), max(ally1, fr[3])
        say("  %s %s" % (no, title))
    if kind == "evac":
        # XF-01 总平面（1:300）、XF-14 连廊（1:50）放在楼层图左边，XF-00 再左
        W_ = A3W * SC
        sx = allx0 - W_ * 0.5 - 8000
        k_site, k_link = 400, 100
        ext = draw_site(msp, sx - 60000, ally1 - 60000)
        fr = xf_frame(msp, None, ext, "XF-01", "消防总平面示意图", "SITE PLAN (FIRE)", site_notes(), sc=k_site)
        frames.append(("XF-01", "消防总平面示意图", fr))
        lx = fr[0] - A3W * k_link - 20000
        ext2, info = draw_link(msp, lx, ally1 - 30000)
        fr2 = xf_frame(msp, None, ext2, "XF-14", "连廊雨棚平面、剖面、立面图（雨棚 + 毛玻璃通道）", "LINK CANOPY", link_notes(info), sc=k_link)
        frames.append(("XF-14", "连廊雨棚平面、剖面、立面图", fr2))
        x_cover = min(fr[0], fr2[0]) - A3W * SC - 8000
        sheets = [("XF-00", "目录、图例及消防设计说明（底图）"), ("XF-01", "消防总平面示意图（1:400）")]
        sheets += [("XF-%02d" % (2 + i), "%s%s防火分区及安全疏散平面图（1:160）" % (k[:3], CNF[k[3:]])) for i, k in enumerate(ORDER)]
        sheets += [("XF-%02d" % (8 + i), "%s%s应急照明、疏散指示及灭火器配置平面图（1:160）" % (k[:3], CNF[k[3:]])) for i, k in enumerate(ORDER)]
        sheets += [("XF-14", "连廊雨棚平面、剖面、立面图（1:100）")]
        fr0 = draw_cover(msp, x_cover, ally1, sheets, SC, cover_notes(summary))
        frames.insert(0, ("XF-00", "目录、图例及消防设计说明", fr0))
    os.makedirs(OUTDIR, exist_ok=True)
    out = os.path.join(OUTDIR, "稔田厂区消防报建底图_%s_%s.dxf" % ("防火分区及疏散" if kind == "evac" else "应急照明及灭火器", TAG))
    tmp = out + ".tmp"
    say("  底图门窗高度标注换成标高：%s" % M.elev_base(doc, msp))   # 12-16
    import dxf_view
    dxf_view.fit_view(doc)                                 # 12-08 打开即显示全图
    doc.saveas(tmp)
    ezdxf.readfile(tmp)
    os.replace(tmp, out)
    say("saved", out)
    return out, frames


def site_notes():
    W = _wms()
    b26 = next(x for x in W["buildings"] if x["id"] == "26栋")
    g = W["LINK_RECTS"][0][3] - (W["B26"]["oy"] + b26["d"])
    return ["两栋位置、外形取自装修公司实测图和本方案厂区模型；道路、大门、宿舍、相邻建筑、消防车道、室外消火栓、水泵接合器位置都要按园区总平面图 / 现场测绘补画（向园区业主要总图）。",
            "26栋、28栋均为 3 层，建筑高度约 14 m（层高 5.32 + 4.13 + 4.13 m 加女儿墙，待测），多层；耐火等级按二级，待原消防验收资料核实。",
            "两栋之间约 %.2f m：丙类厂房之间、丙类厂房与仓库之间（一、二级）要求 10 m（GB 50016 表 3.4.1、3.5.2）；相邻外墙为不燃墙体、洞口面积和不正对等条件满足时可按表注折减，或把一面外墙做成防火墙——由设计核定。" % g,
            "连廊为雨棚 + 毛玻璃通道（不砌实体墙），两栋按独立建筑确定防火间距；两端门洞设防火卷帘；连廊是否计建筑面积、是否需规划手续，向规划 / 设计单位确认。",
            "化学品仓用楼外现有小房（甲级防火门、门口挡液坎），与厂房、仓库的间距由设计核。"]


def link_notes(info):
    return ["连廊为雨棚 + 毛玻璃通道，不砌实体墙；长约 %.2f m（两栋外墙之间）、宽 %.2f m，钢柱 %d 对（间距约 %.1f m）。" % (info["L"], info["B"], info["ncol"], info["L"] / (info["ncol"] - 1)),
            "屋面：钢梁 + 金属屋面板或阳光板，单坡约 2%%，有组织排水；檐口底约 %.1f m（门洞顶 3.6 m 以上，待现场核）。雨棚自成结构，与两栋外墙之间留缝或柔性连接，不在原结构上加荷——钢柱、钢梁截面和基础由结构设计确定。" % info["eave"],
            "两侧：钢化夹胶磨砂（毛）玻璃，A 级不燃，底部离地约 0.1 m；玻璃是否改用防火玻璃，随两栋防火间距的核定结果由消防设计定。",
            "两端：26栋北墙、28栋南墙门洞设防火卷帘（耐火极限按设计），平时开启、火灾时联动关闭；输送线穿卷帘处做分段 / 让位（卷帘下不得有障碍物）。",
            "通道内：双层辊道输送线架高（底净高约 2.0 m），西侧人行 / 地牛通道；不在连廊内堆放可燃物。"]


def cover_notes(S):
    tot = sum(S[k]["area"] for k in ORDER)
    n = []
    n.append("工程概况：深圳市开颜医疗器械有限公司稔田厂区（宝安区福海街道稔田社区工业区）26栋、28栋既有厂房内部装修及使用功能调整，两栋各 3 层，总建筑面积约 %s ㎡（按实测外形 × 3 层）。26栋：1F 注塑车间（含百万级洁净区、原料暂存间），2F、3F 组装 / 包装车间；28栋：1F 智能仓储仓库，2F 组装 / 包装车间，3F 试产车间、实验室、办公。" % format(round(tot), ","))
    n.append("设计依据（现行）：GB 55037-2022《建筑防火通用规范》、GB 50016-2014（2018 年版）《建筑设计防火规范》、GB 50222-2017《建筑内部装修设计防火规范》、GB 50073-2013《洁净厂房设计规范》、GB 50140-2005《建筑灭火器配置设计规范》、GB 51309-2018《消防应急照明和疏散指示系统技术标准》、GB 50116-2013《火灾自动报警系统设计规范》、GB 50084-2017《自动喷水灭火系统设计规范》、GB 50974-2014《消防给水及消火栓系统技术规范》、GB 51251-2017《建筑防烟排烟系统技术标准》、GB 50354-2005《建筑内部装修防火施工及验收规范》。")
    n.append("建筑分类：多层厂房（1F 28栋为仓库），耐火等级二级（待原消防验收资料核实）；火灾危险性按丙类（注塑、塑料原料、包装材料，按最不利），28栋1F 按丙类 2 项仓库；26栋1F 原料暂存间按丙类中间仓库（防火墙、甲级防火门已画）。")
    n.append("防火分区：每层一个防火分区——%s。28栋1F 按仓库超过 1,200 ㎡，须设自动喷水灭火系统；垂直输送机（28栋 1F–2F、26栋 1F–3F）穿楼板，井道和进出箱口要做防火分隔。" % "；".join("%s %s ㎡" % (k, format(round(S[k]["area"]), ",")) for k in ORDER))
    n.append("安全疏散：楼上各层两部疏散楼梯（封闭楼梯间、乙级防火门、向疏散方向开启）；1F 外门作安全出口，卷帘门不计入疏散；各层最远点直线距离见 XF-02–07（丙类多层厂房 ≤ 60 m）。疏散宽度按估算人数核算（3 层厂房每百人 0.8 m），人数待生产部按每班实际人数确认——若按 GB 50016 广东口径（同时段 > 30 人且人均 < 20 ㎡）属劳动密集型生产车间，本项目为特殊建设工程。")
    n.append("内部装修：各部位装修材料燃烧性能等级按 GB 50222-2017 第 6 章（厂房、仓库）表格取用，洁净车间、劳动密集型丙类车间按表中较严一档（由设计对原文核定）；洁净室顶棚、壁板及夹芯材料为不燃材料（GB 50073），彩钢板用岩棉芯，不用聚苯 / 聚氨酯芯；疏散楼梯间、疏散走道的顶棚、墙面、地面用 A 级。装修材料燃烧性能汇总表由设计单位按选定材料编制。")
    n.append("消防设施（本底图不出，须原消防图 + 现场核查后由设计出图）：①自动喷水：新做吊顶、洁净区、28栋1F 高货架（货架内喷头）的喷头调整；②室内外消火栓：核对位置、保护半径，隔墙后不得遮挡；③防排烟：> 300 ㎡ 经常有人停留的丙类生产场所设排烟（自然排烟窗面积或机械排烟），洁净区按 GB 50073；④火灾自动报警：按 GB 50116 布置探测器、手报、声光，联动防火卷帘、常开防火门、排烟；⑤消防配电、应急照明系统（XF-08–13 为布点示意）。")
    n.append("连廊：雨棚 + 毛玻璃通道（不砌实体墙），两端防火卷帘，见 XF-14；两栋间距约 9.7 m 不足 10 m 的处理由设计核定（见 XF-01）。")
    n.append("疏散复核。%s。仍需核定两栋间距、28栋1F 喷淋、垂直输送机井道分隔和新开外门的结构条件。" %
             "。".join("%s %s" % (a, c.split("（")[0]) for a, b, c in review_rows(S)[:4]))
    n.append("报建前要补的资料：园区总平面图（道路、消防车道、室外消火栓）；原建筑规划许可、消防验收意见书及原消防设计图；各车间每班实际人数；原消防设施（喷淋、消火栓、报警、排烟）现状；设计单位资质。")
    n.append("本套为消防报建底图：布置、面积、距离、人数、布点均为按现行方案的计算和示意，须由有资质的设计单位复核、深化成消防设计文件并盖章后方可报审；图中红圈编号为待核或不满足事项。")
    return n


def _render_one(path, no, fr):
    """子进程：读 DXF，只画这张图框里的实体，PyMuPDF 出一页 A3 PDF。"""
    from ezdxf.addons.drawing import Frontend, RenderContext, config, layout, pymupdf
    from ezdxf.math import BoundingBox2d
    doc = ezdxf.readfile(path)
    ents = []
    for e in doc.modelspace():
        p = M.anchor(e)
        if p is not None and fr[0] - 1 <= p[0] <= fr[2] + 1 and fr[1] - 1 <= p[1] <= fr[3] + 1:
            ents.append(e)
            try:                                                   # 线型比例：原图层默认 1，点线 / 虚线在 1:160 下会拆成几十万段，渲染时统一放大
                if e.dxf.get("ltscale", 1.0) < 40:
                    e.dxf.ltscale = 60.0 if fr[2] - fr[0] < 100000 else 150.0
            except Exception:
                pass
    cfg = config.Configuration(color_policy=config.ColorPolicy.COLOR, background_policy=config.BackgroundPolicy.WHITE,
                               lineweight_scaling=0.6, min_lineweight=0.08)
    be = pymupdf.PyMuPdfBackend()
    hs = {e.dxf.handle for e in ents}
    Frontend(RenderContext(doc), be, config=cfg).draw_layout(doc.modelspace(), filter_func=lambda e: e.dxf.handle in hs)
    page = layout.Page(A3W, A3H, layout.Units.mm, margins=layout.Margins.all(0))
    return no, be.get_pdf_bytes(page, settings=layout.Settings(fit_page=True), render_box=BoundingBox2d([(fr[0], fr[1]), (fr[2], fr[3])]))


def render_pdf(dxf_frames, out_pdf):
    """每张 A3 一页，多进程并行渲染，按图号合成一个 PDF。"""
    import pymupdf as fitz
    from concurrent.futures import ProcessPoolExecutor, as_completed
    jobs = [(path, no, fr) for path, frames in dxf_frames for no, _t, fr in frames]
    pages = {}
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        futs = [ex.submit(_render_one, *j) for j in jobs]
        for f in as_completed(futs):
            no, pdf = f.result()
            pages[no] = pdf
            say("  render", no)
    out = fitz.open()
    for no in sorted(pages):
        out.insert_pdf(fitz.open("pdf", pages[no]))
    out.set_metadata(dict(title="稔田厂区消防报建底图 %s" % DATE, author="", subject=STAGE))
    tmp = out_pdf + ".tmp"
    out.save(tmp, garbage=3, deflate=True)
    os.replace(tmp, out_pdf)
    say("saved", out_pdf, len(pages), "pages")


# ============================================================================ 消防设计说明（底图草稿）HTML，Word 另存 docx / pdf
def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def table(head, rows):
    h = "".join("<th>%s</th>" % esc(x) for x in head)
    b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % esc(x) for x in r) for r in rows)
    return "<table><tr>%s</tr>%s</table>" % (h, b)


FUNC = {"26栋1F": "注塑车间（注塑机两排、百万级洁净区）", "28栋1F": "智能仓储仓库（机器人货架、托盘货架）"}

# 12-03 晚「改进方案」：底图第一版（20:58，旧版_2058）核出的问题，已改进布置数据（layout.ts / floors_upper.py）
IMPROVED = [
    ("28栋1F", "能算疏散门的外门只有 1 处（西墙两樘卷帘门不算）；北楼梯首层没有直通室外的门",
     "西北楼梯首层西墙新开平开外门 1.5 m（ly 46.0–47.5，实测图没有门洞，待现场核实后开洞）→ 安全出口 2 个（西南、西北楼梯外门，相距约 45 m）。"
     "西南出货门洞按装修公司图保持整樘卷帘门、不分疏散门——前提是西北楼梯外门能开；现场开不了，要在西南出货门洞北端分出 1.2 m 平开疏散门（ly 8.07–9.27）"),
    ("28栋2F", "西南楼梯东墙拆除、对更衣区敞开约 3.0 m", "补砌隔墙，留 1.5 m 乙级防火双扇平开门，往楼梯间里开（封闭楼梯间）"),
    ("28栋3F", "西南楼梯东墙为四扇推拉门（约 3.07 m）", "补砌隔墙，留 1.5 m 乙级防火双扇平开门，往楼梯间里开（封闭楼梯间）"),
    ("28栋3F", "试产车间 497 ㎡ 只有 1 个门（第一版误判）", "核实：试产车间西边整段对走廊敞开、没有隔墙，不是单门房间；以后若砌墙要再开第 2 个门"),
]
REMAIN = [
    "两栋间距约 9.69 m，丙类一、二级厂房 / 仓库之间要求 10 m：由设计按 GB 50016 表 3.4.1 注的折减条件核定，或把一面外墙做成防火墙（门洞设防火卷帘、窗改固定防火窗）。",
    "28栋1F 按丙 2 项仓库 1,310 ㎡ > 1,200 ㎡：须设自动喷水灭火系统（含高货架内喷头的判定）。",
    "垂直输送机（28栋 1F–2F、26栋 1F–3F）穿楼板：井道防火隔墙封闭，各层进出箱口设防火卷帘 / 防火门。",
    "各车间每班实际人数（决定是否劳动密集型、是否特殊建设工程，以及疏散宽度复核）。",
    "26栋1F 南头品质办公室、注塑办公室（12-17 还原成两间）按使用要求只经风淋室 → 洁净车间进出，南外墙不开门：GB 50016 第 3.3.5 条要求丙类厂房内办公室至少 1 个独立安全出口，请设计核定（不行就在南外墙开一樘只出不进的疏散门）。",
    "26栋1F 西南梯下小间内隔墙含门窗拟拆，不增墙门。先核结构、净高、原洞、柜位及楼梯分隔（GB 55037 第7.1.8条）。按 GB 50073 第4.3.3条核外衣与洁净服分室、柜数和风淋旁通（洁净区超过5人）。人员风淋门净高≥2100，不计疏散。西南外门门槛抬高150，须复测槛顶净高（GB 55037 第7.1.5条）。",
    "28栋西北楼梯首层外门涉及新开洞，须核对结构和现场条件。若无法开洞，由设计单位重新核定第二出口方案。",
]


def review_rows(S):
    """封面、消防说明和疏散表共用本次计算。楼梯出楼的外门不重复计为车间出口。"""
    ff = S["26栋1F"]
    count = len(ff["ok"])
    note = "西北卷帘门维持原洞口，门旁不补墙、不开新门。车间候选外出口 %d 处" % count
    if count < 2:
        note += "，须核定独立第二出口及沿途通行条件"
    return IMPROVED[:1] + [("26栋1F", "西北卷帘门和西南楼梯出楼外门不计作车间疏散出口", note)] + IMPROVED[1:]


def write_notes_html(S, path):
    W = _wms()
    b26 = next(x for x in W["buildings"] if x["id"] == "26栋")
    gap = W["LINK_RECTS"][0][3] - (W["B26"]["oy"] + b26["d"])
    cv = cover_notes(S)
    H = []
    H.append("<h1>稔田厂区（26栋、28栋）装修工程<br>消防设计说明（底图草稿）</h1>")
    H.append("<p class=c>深圳市开颜医疗器械有限公司 · 版本 %s · %s</p>" % (DATE, esc(STAGE)))
    H.append("<p class=warn>本文件按现行布置方案整理，面积、距离、人数、布点是计算和示意，供有资质的消防设计单位编写《消防设计说明专篇》和出图使用；"
             "未经设计单位复核、盖章，不能直接报审。配套图纸：《稔田厂区消防报建底图》XF-00～XF-14（DXF / PDF）。</p>")
    H.append("<h2>一、工程概况</h2><p>%s</p>" % esc(cv[0]))
    H.append(table(["楼层", "主要房间 / 功能", "建筑面积（㎡）", "场所", "火灾危险性", "估算人数"],
                   [(k, "、".join(([FUNC[k]] if k in FUNC else []) + S[k]["rooms_main"]), format(round(S[k]["area"]), ","), S[k]["place"], S[k]["cls"], S[k]["n"]) for k in ORDER]))
    H.append("<p class=n>估算人数：%s。须由生产部按每班实际人数确认——按广东口径（任一车间同时段 &gt; 200 人，或 &gt; 30 人且人均建筑面积 &lt; 20 ㎡）认定是否属劳动密集型生产车间，"
             "总建筑面积 &gt; 2,500 ㎡ 的劳动密集型企业生产加工车间属特殊建设工程（住建部令第 51 号第十四条），要做消防设计审查和消防验收。</p>"
             % esc("；".join("%s：%s" % (k, S[k]["n_txt"]) for k in ORDER)))
    H.append("<h2>二、设计依据</h2><p>%s</p>" % esc(cv[1].split("：", 1)[1]))
    H.append("<h2>三、建筑分类和耐火等级</h2><p>%s</p>" % esc(cv[2]))
    H.append("<h2>四、总平面和防火间距</h2>")
    for t in site_notes():
        H.append("<p>%s</p>" % esc(t))
    H.append("<h2>五、防火分区</h2>")
    H.append(table(["楼层", "建筑面积（㎡）", "允许面积（㎡）", "依据", "措施 / 结论"],
                   [(k, format(round(S[k]["area"]), ","), format(S[k]["lim"], ","), S[k]["lim_txt"],
                     "须设自动喷水灭火系统（可增至 2,400 ㎡）" if k == "28栋1F" else "满足（一层一个防火分区）") for k in ORDER]))
    H.append("<p>垂直输送机穿楼板（28栋 1F–2F、26栋 1F–3F）：井道用防火隔墙封闭、各层进出箱口设防火卷帘 / 防火门，否则相关楼层面积合并计算。</p>")
    H.append("<h2>六、安全疏散</h2>")
    rows = []
    for k in ORDER:
        f = S[k]
        rows.append((k, "；".join("%s %d" % (e["name"], round(e["w"] * 1000)) for e in f["ok"]) or "—", len(f["ok"]),
                     ("%.1f" % f["far"]["d"]) if f["far"] else "—", ("≤ %d" % f["dlim"]) if f["dlim"] else "仓库不限", f["n"],
                     "%.2f / %.2f" % (f["need"], f["have"])))
    H.append(table(["楼层", "安全出口（名称、净宽 mm）", "个数", "最远点直线距离（m）", "限值（m）", "估算人数", "需 / 有净宽（m）"], rows))
    H.append("<p>厂房按直线距离（GB 50016 第 3.7.4 条）；疏散宽度按 3 层厂房每百人 0.8 m（表 3.7.5），门 ≥ 0.90 m、楼梯 ≥ 1.10 m、首层外门 ≥ 1.20 m；"
             "疏散门平开、向疏散方向开启，卷帘门、推拉门不计入疏散门（第 6.4.11 条）；高层厂房和甲乙丙类多层厂房的疏散楼梯为封闭楼梯间（第 3.7.6 条），门为乙级防火门。</p>")
    H.append("<h2>七、防火分隔和构造</h2>")
    spec = []
    for k in ORDER:
        for t in S[k]["spec"]:
            spec.append("%s：%s" % (k, t))
    for t in spec:
        H.append("<p>· %s。</p>" % esc(t.rstrip("。")))
    H.append("<p>· 连廊：%s</p>" % esc(cv[7].split("：", 1)[1]))
    H.append("<h2>八、内部装修</h2><p>%s</p>" % esc(cv[5].split("：", 1)[1]))
    H.append(table(["部位", "主要材料（按装修图 / 报价单）", "燃烧性能等级（设计填）", "规范要求（设计核）"],
                   [("顶棚（车间）", "", "", ""), ("顶棚（洁净区）", "彩钢板（岩棉芯）", "A", "不燃（GB 50073）"), ("墙面", "乳胶漆 / 彩钢板", "", ""),
                    ("地面", "环氧 / 金刚砂 / 自流平", "", ""), ("隔断", "砌块 / 岩棉夹芯板 / 玻璃", "", ""), ("固定家具", "", "", ""),
                    ("装饰织物", "", "", ""), ("疏散楼梯间、走道", "", "A", "A")]))
    H.append("<h2>九、消防设施</h2><p>%s</p>" % esc(cv[6].split("：", 1)[1]))
    rows = []
    for k in ORDER:
        c = S[k].get("cnt") or {}
        rows.append((k, c.get("light", ""), c.get("exit", ""), c.get("dir", ""), "%.0f" % c.get("Q", 0), "%d / %d" % (c.get("ext_pts", 0), c.get("ext", 0))))
    H.append(table(["楼层", "疏散照明（盏，示意）", "安全出口标志灯", "方向标志灯", "灭火器需配（A）", "灭火器 点 / 具"], rows))
    H.append("<p class=n>灭火器按 A 类火灾、中危险级，单具 MF/ABC4（2A），每点 2 具，手提式最大保护距离 20 m；有喷淋 / 消火栓时按 GB 50140 第 7.3.2 条折减。应急照明、疏散指示布点为示意，照度和数量由电气设计按 GB 51309 计算。</p>")
    H.append("<h2>十、疏散复核与待确认事项</h2>")
    H.append(table(["楼层", "原方案或待核事项", "现行方案与复核要求"], review_rows(S)))
    rows = []
    for k in ORDER:
        for i, (t, _p) in enumerate(S[k]["flags"]):
            rows.append(("%s-%d" % (k, i + 1), t))
    if rows:
        H.append("<p>红圈编号对应的待核事项</p>" + table(["编号", "事项"], rows))
    H.append("<p>仍需设计单位处理 / 确认：</p>" + "".join("<p>· %s</p>" % esc(t) for t in REMAIN))
    H.append("<h2>十一、报建消防图纸清单和本套底图对照</h2>")
    rows = [("建筑", "消防设计说明专篇", "本文件为草稿"), ("建筑", "设计说明、图例（含装修材料燃烧性能汇总表）", "XF-00；燃烧性能表待设计填"),
            ("建筑", "消防总平面图（消防车道、扑救场地、消防控制室）", "XF-01 示意；道路、车道、消火栓待园区总图"),
            ("建筑", "各层平面（防火分区、疏散宽度计算、疏散距离）", "XF-02～XF-07"), ("建筑", "装修地面图、天花图", "装修公司施工图已有"),
            ("建筑", "装修剖面、立面（标材质及燃烧性能等级）", "缺，设计出（连廊见 XF-14）"),
            ("通风空调", "防排烟说明、防烟分区示意、系统图、各层平面", "缺，设计出"), ("给排水", "消防给水、消火栓、喷淋平面、灭火器布置", "灭火器见 XF-08～XF-13；其余缺"),
            ("电气", "应急照明平面、消防设备配电系统图和平面", "应急照明布点见 XF-08～XF-13；系统图缺"), ("火灾报警", "说明、报警平面", "缺，设计出"),
            ("其他", "图纸真实性承诺书、设计单位资质证明、原消防审验批文", "建设单位 / 设计单位 / 房东提供")]
    H.append(table(["专业", "图纸（广州市住建局 2023 装修工程消防图纸清单）", "本套底图 / 状态"], rows))
    H.append("<h2>十二、报建前要补的资料</h2><p>%s</p>" % esc(next(t for t in cv if t.startswith("报建前要补的资料")).split("：", 1)[1]))
    css = ("body{font-family:'SimSun';font-size:10.5pt;line-height:1.5}h1{font-family:'SimHei';font-size:18pt;text-align:center}"
           "h2{font-family:'SimHei';font-size:13pt;margin-top:14pt}table{border-collapse:collapse;width:100%;margin:6pt 0}"
           "th,td{border:1px solid #000;padding:3pt 4pt;font-size:9pt;vertical-align:top}th{background:#e8e8e8;font-family:'SimHei'}"
           ".c{text-align:center}.warn{border:1px solid #c00;padding:6pt;color:#900}.n{font-size:9pt;color:#333}")
    html = "<html><head><meta charset='utf-8'><title>消防设计说明（底图草稿）</title><style>%s</style></head><body>%s</body></html>" % (css, "\n".join(H))
    open(path, "w", encoding="utf-8").write(html)
    say("saved", path)


def main():
    src, picked = load_src()
    summary = {}
    a, fa = build("evac", src, picked, summary)
    b, fb = build("light", src, picked, summary)
    write_notes_html(summary, os.path.join(OUTDIR, "稔田厂区消防设计说明（底图草稿）_%s.html" % TAG))
    if os.environ.get("RT_FIRE_NOPDF") != "1":
        render_pdf([(a, fa), (b, fb)], os.path.join(OUTDIR, "稔田厂区消防报建底图_%s.pdf" % TAG))
    for k in ORDER:
        ff = summary[k]
        say("%s 面积 %.0f 出口 %d 最远 %.1f 人数 %d 需宽 %.2f 有 %.2f 待核 %d" % (k, ff["area"], len(ff["ok"]), ff["far"]["d"] if ff["far"] else -1, ff["n"], ff["need"], ff["have"], len(ff["flags"])))
        for s, _p in ff["flags"]:
            say("   - " + s)


if __name__ == "__main__":
    main()
