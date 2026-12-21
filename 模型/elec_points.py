# -*- coding: utf-8 -*-
"""照明、插座的逐回路设计（给 make_power_system.py 用）。

2026-12-16 用户：「补照明插座平面」。电施第二版只把照明按灯数核了总量、分了几路，没有逐灯分回路，也没有插座点位。

依据和做法：
  · 灯位：匠芯 11-30 / 11-28 灯具布置图上的灯位（天车装修调整/ceiling_items.json，和装施灯具布置图同一套数据；26栋1F 用按行车调整过的位置）。
    灯型和功率按匠芯图例：吊线平板灯 300×1200 72 W、平板灯 600×600 60 W。
  · 分回路：GB/T 50034-2024 第 7.2.2 条——正常照明单相分支回路电流不宜大于 16 A，所接光源数或 LED 灯具数不宜超过 25 个；插座不宜和照明接在同一分支回路。
    本套再收紧到每路不超过 1.5 kW。按房间分：有隔墙的房间自成回路，一间房里按灯排分路；灯少的小房间挨着的几间合一路、各自设开关；
    没有隔墙的大厅、通道合成「公共区」，按位置分片、按灯排分路。机房、电池仓、老化房、电房单独成路。
  · 每层两只照明插座箱（南头 AL1、北头 AL2）：楼长 50 m，只在南头设一只箱的话，北半层的回路要一百多米，插座回路几乎都得放大线径。
    房间归离它近的那只箱；跨度超过 30 m 的大车间和公共区按灯 / 插座的位置分到两只箱。
  · 开关：一间房 1～3 路的，门边设 1～3 联开关；超过 3 路的，门边设照明开关箱（每路一位）；公共区在照明配电箱旁设照明开关箱。位置按现行门的位置定，是建议位置。
  · 插座：照匠芯 11-30 插座布置图上的点位（elec_jx_1130.json，子代理写的 elec_jx_extract.py 从 PDF 矢量里提取）。墙面、柱面插座（A、B 型）和现行墙、柱核对；
    配合家具安装的（F 型，办公桌上的）不核对墙，按位置成组。每路插座数、开关和导线见下面的常数。
"""
import json
import math
import os
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LAMP_W = {"条灯": 72, "板灯": 60}
LAMP_NAME = {"条灯": "吊线平板灯 300×1200（72 W）", "板灯": "平板灯 600×600（60 W）"}
CAP_W, CAP_N = 1500.0, 25                      # 每路照明：不超过 1.5 kW（本套的做法），不超过 25 盏（GB/T 50034-2024 第 7.2.2 条）
SMALL_N = 6                                    # 不超过这么多盏的小房间：几间合一路
SPECIAL = ("机房", "电池仓", "老化房", "电房", "化学品")      # 单独成路的房间
PUBLIC = "公共区（大厅、通道）"
RHO = 0.0223                                   # 铜 90 ℃ 电阻率 Ω·mm²/m（同 make_power_system）
SPLIT_SPAN = 30.0                              # 房间跨度超过这个数、本层又有两只箱：按位置分到两只箱

_C = None
_S = None
SOCK_JSON = os.path.join(HERE, "elec_jx_1130.json")


def _load():
    global _C
    if _C is None:
        C = json.load(open(os.path.join(HERE, "天车装修调整", "ceiling_items.json"), encoding="utf-8"))
        try:
            A = json.load(open(os.path.join(ROOT, "网页", "campus-src", "fit_adjust.json"), encoding="utf-8"))
        except Exception:
            A = {}
        _C = (C, A)
    return _C


def lamps_of(key):
    """本层灯位 → [dict(i, x, y, typ, w, h, W)]"""
    C, A = _load()
    adj = A.get(key.replace("栋", "-")) or {}
    out = []
    for l in (C.get(key) or {}).get("lamps") or []:
        a = adj.get("%.2f,%.2f" % (l["x"], l["y"]))
        x, y = (a[0], a[1]) if a else (l["x"], l["y"])
        out.append(dict(i=len(out), x=x, y=y, typ=l["typ"], w=l.get("w", 0.6), h=l.get("h", 0.6), W=LAMP_W.get(l["typ"], 72)))
    return out


def all_doors(fd):
    return [d for d in list(fd["doors"]) + list(fd.get("newdoors") or []) + list(fd.get("xdoors") or []) if d.get("seg")]


def room_of(fd, x, y, extra=()):
    """(房间名, 有没有隔墙)：先找有隔墙的房间，再找洁净吊顶范围，再找画了名字的区域；都不在就是公共区"""
    best = None
    for r in fd["rooms"]:
        if r.get("core") or "隔墙" in r["name"]:
            continue
        for q in r["rects"]:
            if q[0] <= x <= q[2] and q[1] <= y <= q[3]:
                k = (0 if r.get("walled") else 1, (q[2] - q[0]) * (q[3] - q[1]))
                if best is None or k < best[0]:
                    best = (k, r["name"], bool(r.get("walled")))
    if best and best[2]:
        return best[1], True
    for nm, rects in extra:
        if any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in rects):
            return nm, True
    return (best[1], best[2]) if best else (PUBLIC, False)


def _rects_of(fd, extra):
    out = dict((nm, list(rects)) for nm, rects in extra)
    for r in fd["rooms"]:
        if r["name"] not in dict(extra):
            out[r["name"]] = out.get(r["name"], []) + list(r["rects"])
    return out


def _man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _rows(ls):
    """把一组灯排成几排（排数少的那个方向），每排按顺序、相邻两排一正一反（走线不回头）"""
    def clusters(axis):
        vals = sorted(ls, key=lambda l: l[axis])
        out = [[vals[0]]]
        for l in vals[1:]:
            if l[axis] - out[-1][-1][axis] > 0.9:
                out.append([l])
            else:
                out[-1].append(l)
        return out
    cx, cy = clusters("x"), clusters("y")
    rows, other = (cx, "y") if len(cx) <= len(cy) else (cy, "x")
    for k, r in enumerate(rows):
        r.sort(key=lambda l: l[other], reverse=(k % 2 == 1))
    return rows


def _pack(rows):
    def W(c):
        return sum(l["W"] for l in c)
    out, cur = [], []
    for r in rows:
        parts = [r]
        if W(r) > CAP_W or len(r) > CAP_N:
            k = max(int(math.ceil(W(r) / CAP_W)), int(math.ceil(len(r) / float(CAP_N))))
            m = int(math.ceil(len(r) / float(k)))
            parts = [r[i:i + m] for i in range(0, len(r), m)]
        for part in parts:
            if cur and (W(cur) + W(part) > CAP_W or len(cur) + len(part) > CAP_N):
                out.append(cur)
                cur = []
            cur = cur + part
    if cur:
        out.append(cur)
    return out


def _du(box_pos, lamps, s):
    """(压降 %, 估算长度 m, 电流 A)：进线段按全电流，灯串那一段负荷沿线均布、按一半长度折算"""
    pts = [box_pos] + [(l["x"], l["y"]) for l in lamps]
    length = sum(_man(a, b) for a, b in zip(pts, pts[1:])) * 1.1 + 4.0
    ib = sum(l["W"] for l in lamps) / 220.0 / 0.95
    l_in = _man(pts[0], pts[1]) * 1.1 + 4.0
    l_eq = l_in + (length - l_in) / 2.0
    return 100 * 2 * ib * l_eq * RHO / s / 220.0, round(length, 1), ib


def _clusters(ls, gap=7.0, nmin=3):
    """分散在几处的灯 / 插座：离得近的归一片；只有一两个的碎片并到最近的一片"""
    left = list(ls)
    out = []
    while left:
        cl = [left.pop(0)]
        grown = True
        while grown:
            grown = False
            for l in left[:]:
                if any(abs(l["x"] - m["x"]) + abs(l["y"] - m["y"]) <= gap for m in cl):
                    cl.append(l)
                    left.remove(l)
                    grown = True
        out.append(cl)
    big = [c for c in out if len(c) >= nmin] or out[:1]
    for c in out:
        if not any(c is b_ for b_ in big):
            tgt = min(big, key=lambda b: min(abs(c[0]["x"] - m["x"]) + abs(c[0]["y"] - m["y"]) for m in b))
            tgt.extend(c)
    return big


def _near_rooms(small, gap=14.0):
    """小房间按位置分片：离得近的几间才合一路。small = [(房间名, [灯或插座])] → [[(房间名, [...]), …], …]"""
    cen = [(sum(q["x"] for q in g) / len(g), sum(q["y"] for q in g) / len(g)) for _nm, g in small]
    left = list(range(len(small)))
    out = []
    while left:
        cl = [left.pop(0)]
        grown = True
        while grown:
            grown = False
            for i in left[:]:
                if any(abs(cen[i][0] - cen[j][0]) + abs(cen[i][1] - cen[j][1]) <= gap for j in cl):
                    cl.append(i)
                    left.remove(i)
                    grown = True
        cl.sort(key=lambda i: (round(cen[i][1] / 6.0), cen[i][0]))
        out.append([small[i] for i in cl])
    return out


def ortho(pts):
    """走线画成横平竖直：相邻两点不在一条线上的，中间加一个拐点"""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        if abs(a[0] - b[0]) > 0.3 and abs(a[1] - b[1]) > 0.3:
            out.append((b[0], a[1]))
        out.append(b)
    return out


def door_point(fd, name, rects, k=0):
    """房间门边的开关位置（门洞一端外 0.25 m、往房间里 0.15 m；k = 第几只，往外错开）；找不到门 → None"""
    if not rects:
        return None
    named, geo = [], []
    for d in all_doors(fd):
        if any(t in (d.get("type") or "") for t in ("电梯", "卷闸", "卷帘")):
            continue
        rm = d.get("room") or ""
        mx, my = (d["seg"][0] + d["seg"][2]) / 2.0, (d["seg"][1] + d["seg"][3]) / 2.0
        if rm == name or (rm.startswith(name) and len(rm) <= len(name) + 4):       # 门的标注有的写房间名，有的写「车缝车间门」这样的门名
            named.append(d)
        elif any(q[0] - 0.35 <= mx <= q[2] + 0.35 and q[1] - 0.35 <= my <= q[3] + 0.35 and not (q[0] + 0.35 < mx < q[2] - 0.35 and q[1] + 0.35 < my < q[3] - 0.35) for q in rects):
            geo.append(d)                                                            # 没写是谁的门：门洞在这间房的墙上
    ds = named or geo
    if not ds:
        return None
    d = max(ds, key=lambda d: math.hypot(d["seg"][2] - d["seg"][0], d["seg"][3] - d["seg"][1]))
    x0, y0, x1, y1 = d["seg"]
    L = math.hypot(x1 - x0, y1 - y0) or 1.0
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    q = min(rects, key=lambda q: abs((q[0] + q[2]) / 2.0 - mx) + abs((q[1] + q[3]) / 2.0 - my))
    cx, cy = (q[0] + q[2]) / 2.0, (q[1] + q[3]) / 2.0
    nx, ny = -uy, ux
    if (cx - mx) * nx + (cy - my) * ny < 0:
        nx, ny = -nx, -ny
    off = 0.25 + 0.45 * k
    cands = [(x1 + ux * off + nx * 0.15, y1 + uy * off + ny * 0.15), (x0 - ux * off + nx * 0.15, y0 - uy * off + ny * 0.15)]
    for p in cands:
        if any(r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3] for r in rects):
            return (round(p[0], 2), round(p[1], 2))
    return (round(cands[0][0], 2), round(cands[0][1], 2))


def _assign(items, boxes):
    """灯 / 插座归哪只箱：公共区和跨度大的房间逐个按最近的箱分，其余整间归离它中心最近的箱 → items[i]["box"]；返回分到两只箱的房间名"""
    split = set()
    by = OrderedDict()
    for q in items:
        by.setdefault(q["room"], []).append(q)

    def near(p):
        return min(boxes, key=lambda b: _man(b[1], p))[0]
    for nm, g in by.items():
        span = max(max(q["x"] for q in g) - min(q["x"] for q in g), max(q["y"] for q in g) - min(q["y"] for q in g))
        if len(boxes) > 1 and (nm == PUBLIC or span > SPLIT_SPAN):
            for q in g:
                q["box"] = near((q["x"], q["y"]))
            if len(set(q["box"] for q in g)) > 1:
                split.add(nm)
        else:
            bid = near((sum(q["x"] for q in g) / len(g), sum(q["y"] for q in g) / len(g)))
            for q in g:
                q["box"] = bid
    return split


def light_design(key, fd, boxes, extra=(), hvac=None, services=None):
    """本层照明逐回路。boxes = [(箱号, (x, y))]，南头的在前 → dict(lamps, circuits, switches, rooms, kw, flags)
    circuits[i] = dict(no, box, label, rooms, lamps[按走线顺序], n, kw, len, du, s)"""
    ls = lamps_of(key)
    for l in ls:
        nm, w = room_of(fd, l["x"], l["y"], extra)
        l["room"] = nm if w else PUBLIC
    rects_of = _rects_of(fd, extra)
    lux, new = [], []
    if LUX_STD:                                                   # 先估算照度，不够的房间补灯；补的灯和原有的一起分回路
        lux, new = lux_check(key, fd, ls, extra, bool((_load()[0].get(key) or {}).get("ceiling")))
        for l in new:
            l["i"] = len(ls)
            ls.append(l)
    if hvac is not None:
        from ceiling_layout import align_lamps
        align_lamps(hvac, key, ls, services)
    split = _assign(ls, boxes)
    half = dict((bid, "南半" if i == 0 else "北半") for i, (bid, _p) in enumerate(boxes))
    circuits, switches = [], []
    n_sw_room, n_box_sw = {}, {}
    for bid, bpos in boxes:
        groups = OrderedDict()
        for l in ls:
            if l["box"] == bid:
                groups.setdefault(l["room"], []).append(l)
        mine, small = [], []
        for nm, g in groups.items():
            if nm != PUBLIC and len(g) <= SMALL_N and not any(t in nm for t in SPECIAL):
                small.append((nm, g))
                continue
            for cl in (_clusters(g) if nm == PUBLIC else [g]):
                for part in _pack(_rows(cl)):
                    mine.append(dict(rooms=[nm], lamps=part))
        for grp in _near_rooms(small):
            cur = None
            for nm, g in grp:
                if cur is None or len(cur["lamps"]) + len(g) > 16 or len(cur["rooms"]) >= 6:
                    cur = dict(rooms=[], lamps=[], shared=True)
                    mine.append(cur)
                cur["rooms"].append(nm)
                cur["lamps"] += sorted(g, key=lambda l: (l["y"], l["x"]))
        k = 0                                                     # 回路太长的对半拆：按 4 平方毫米算压降还超过 2.5% 的
        while k < len(mine):
            c = mine[k]
            if len(c["lamps"]) >= 4 and _du(bpos, c["lamps"], 4.0)[0] > 2.5:
                h = len(c["lamps"]) // 2
                mine[k:k + 1] = [dict(c, lamps=c["lamps"][:h]), dict(c, lamps=c["lamps"][h:])]
                continue
            k += 1
        by_room = OrderedDict()
        for c in mine:
            c["box"] = bid
            if c.get("shared"):
                c["rooms"] = list(OrderedDict((l["room"], 1) for l in c["lamps"]))
                c["label"] = "、".join(c["rooms"])
            else:
                by_room.setdefault(c["rooms"][0], []).append(c)
                if _man(bpos, (c["lamps"][-1]["x"], c["lamps"][-1]["y"])) < _man(bpos, (c["lamps"][0]["x"], c["lamps"][0]["y"])):
                    c["lamps"] = c["lamps"][::-1]                 # 从离配电箱近的一头进线
            c["n"] = len(c["lamps"])
            c["kw"] = round(sum(l["W"] for l in c["lamps"]) / 1000.0, 3)
            c["s"] = 2.5
            c["du"], c["len"], c["ib"] = _du(bpos, c["lamps"], c["s"])
            if c["du"] > 2.5:
                c["s"] = 4.0
                c["du"] = _du(bpos, c["lamps"], c["s"])[0]
        for nm, cs in by_room.items():
            base = ("公共区" if nm == PUBLIC else nm) + ("（%s）" % half[bid] if nm in split else "")
            for k, c in enumerate(cs):
                c["label"] = base + (" 第 %d 路" % (k + 1) if len(cs) > 1 else "")
            kk = n_sw_room.get(nm, 0)
            n_sw_room[nm] = kk + 1
            pos = None if nm == PUBLIC else door_point(fd, nm, rects_of.get(nm) or [], kk)
            if pos is None or (nm in split and kk):               # 公共区、没有门的数据、一间大车间分给两只箱的第二处：开关设在这只照明插座箱旁边（一排错开）
                nb_ = n_box_sw.get(bid, 0)
                n_box_sw[bid] = nb_ + 1
                pos = (round(bpos[0] - 0.9 - 0.7 * nb_, 2), round(bpos[1], 2))      # 沿箱所在的那面墙往西一字排开
                sw = dict(pos=pos, kind="箱" if len(cs) > 3 else "联", gang=len(cs), room=base, at="照明插座箱旁")
            else:
                sw = dict(pos=pos, kind="箱" if len(cs) > 3 else "联", gang=len(cs), room=base, at="门边")
            sw["cs"] = cs
            switches.append(sw)
        for c in mine:
            if c.get("shared"):
                for nm in c["rooms"]:
                    kk = n_sw_room.get(nm, 0)
                    n_sw_room[nm] = kk + 1
                    pos = door_point(fd, nm, rects_of.get(nm) or [], kk)
                    if pos is None:
                        l0 = next(l for l in c["lamps"] if l["room"] == nm)
                        pos = (round(l0["x"], 2), round(l0["y"], 2))
                    switches.append(dict(pos=pos, kind="联", gang=1, room=nm, at="门边", cs=[c]))
        circuits += mine
    for i, c in enumerate(circuits):
        c["no"] = i + 1
        for l in c["lamps"]:
            l["c"] = c["no"]
    # 匠芯 11-30 开关连线图上的开关位置（elec_jx_1130.json）：离本图定的位置 2 m 以内有匠芯的开关，就用匠芯的位置（门的哪一侧照他们的）
    jx = jx_switches(key)
    taken = set()
    n_jx = 0
    for sw in switches:
        sw["circuits"] = [c["no"] for c in sw.pop("cs")]
        sw["src"] = "按现行门的位置定"
        if sw["kind"] != "联" or not jx:
            continue
        best = min(((math.hypot(q["x"] - sw["pos"][0], q["y"] - sw["pos"][1]), i) for i, q in enumerate(jx) if i not in taken), default=None)
        if best and best[0] <= 2.0:
            taken.add(best[1])
            sw["pos"] = (round(jx[best[1]]["x"], 2), round(jx[best[1]]["y"], 2))
            sw["src"] = "匠芯开关连线图上的位置"
            n_jx += 1
    # 各房间的灯数；现行布局里有隔墙、匠芯图上却没有灯的房间
    cnt, wsum = {}, {}
    for l in ls:
        cnt[l["room"]] = cnt.get(l["room"], 0) + 1
        wsum[l["room"]] = wsum.get(l["room"], 0) + l["W"]
    rooms = []
    for r in fd["rooms"]:
        if not r.get("walled") or r.get("core") or "隔墙" in r["name"] or any(q[0] == r["name"] for q in rooms):
            continue
        area = sum((q[2] - q[0]) * (q[3] - q[1]) for q in rects_of.get(r["name"]) or [])
        rooms.append((r["name"], cnt.get(r["name"], 0), round(area, 1), round(wsum.get(r["name"], 0) / area, 1) if area else 0.0))
    vals = sorted(q[3] for q in rooms if q[1])
    med = vals[len(vals) // 2] if vals else 0.0
    if lux:
        flags = ["%s 补 %d 盏（原有 %d 盏约 %d lx，标准 %d lx，补后约 %d lx）" % ("公共区" if q["room"] == PUBLIC else q["room"], q["n_add"], q["n0"], q["e0"], q["e_std"], q["e1"]) for q in lux if q["n_add"]]
    else:
        flags = ["%s（%.0f ㎡）匠芯图上没有灯" % (q[0], q[2]) for q in rooms if not q[1] and q[2] >= 3]
        flags += ["%s（%.0f ㎡）只有 %d 盏，约 %.1f W/㎡，比本层多数房间少得多" % (q[0], q[2], q[1], q[3]) for q in rooms if q[1] and med and q[3] < 0.4 * med]
    return dict(lamps=ls, circuits=circuits, switches=switches, rooms=rooms, kw=round(sum(c["kw"] for c in circuits), 2), flags=flags, median=med, n_jx=n_jx, jx_total=len(jx), lux=lux, n_add=len(new))


# ============================================================================================ 插座
SOCK_NAME = {"A": "五孔插座，距地 0.35 m", "B": "五孔插座，距地 1.1 m", "K": "16 A 空调插座，距地 2.7 m", "F": "配合家具安装的插座（办公桌等）", "?": "类型没认出来的插座（按五孔 0.35 m）"}
SOCK_CAP = 8                                   # 每路墙面插座数（本套的做法）
SEAT_CAP = 8                                   # 每路办公桌座位数（本套的做法；匠芯图上每个座位 2 个插座）
SOCK_W = 100.0                                 # 每个墙面插座计入的负荷 W（假设：保洁、检修、临时用电）
SEAT_W = 300.0                                 # 每个办公桌座位计入的负荷 W（假设：一台电脑加显示器）；和清单里「电脑」的总数比，取大值
SOCK_I = 10.0                                  # 校核压降用的末端电流 A（一个大用电器）


def _sock_json():
    global _S
    if _S is None:
        try:
            _S = json.load(open(SOCK_JSON, encoding="utf-8"))
        except Exception:
            _S = {}
    return _S


def jx_switches(key):
    return [q for q in ((_sock_json().get(key) or {}).get("switches") or []) if q.get("x") is not None]


def jx_reserved(key):
    """匠芯插座图上的「预留电源」点（产线电源）"""
    return list((_sock_json().get(key) or {}).get("reserved_power") or [])


def sockets_of(key):
    """匠芯 11-30 插座布置图上的点位 → [dict(i, x, y, typ, ang, x0, y0)]；没有提取结果 → []"""
    out = []
    for q in (_sock_json().get(key) or {}).get("sockets") or []:
        out.append(dict(i=len(out), x=float(q["x"]), y=float(q["y"]), typ=q.get("typ") or "?", ang=q.get("ang"), x0=float(q["x"]), y0=float(q["y"])))
    return out


def _walls(fd, cols):
    """现行布局里能装插座的面：外墙内边、有隔墙的房间的墙、柱边、楼梯间和电房的墙"""
    from collections import defaultdict
    from shapely.geometry import box as _box
    from shapely.ops import unary_union
    s = fd["shell"]
    parts = [_box(0.0, 0.0, s["W"], s["D"]).boundary]
    by = defaultdict(list)
    for r in fd["rooms"]:
        if r.get("walled") or r.get("core"):
            by[r["name"]] += [_box(*q) for q in r["rects"]]
    parts += [unary_union(v).boundary for v in by.values() if v]
    parts += [_box(*c[:4]).boundary for c in cols]
    return unary_union(parts)


def _chain(qs, start):
    left, out, cur = list(qs), [], start
    while left:
        nx = min(left, key=lambda q: _man(cur, (q["x"], q["y"])))
        left.remove(nx)
        out.append(nx)
        cur = (nx["x"], nx["y"])
    return out


def socket_design(key, fd, boxes, cols, extra=()):
    """本层插座逐回路。boxes = [(箱号, (x, y))] → dict(sockets, circuits, flags, n_by, moved, lost, none)
    circuits[i] = dict(no, box, kind 'W' 墙面 / 'F' 办公桌, label, rooms, socks[按走线顺序], n, kw, len, du, s)；空调插座（K）不进这些回路"""
    from shapely.geometry import Point
    from shapely.ops import nearest_points
    ss = sockets_of(key)
    if not ss:
        return dict(sockets=[], circuits=[], kw=0.0, flags=["匠芯插座布置图的点位没有提取到"], n_by={}, ksocks=[], moved=0, lost=0, none=[], far=0, cancel=0)
    walls = _walls(fd, cols)
    W_, D_ = fd["shell"]["W"], fd["shell"]["D"]
    moved = lost = 0
    for q in ss:
        q["st"] = "原位"
        if q["typ"] != "F":
            pt = Point(q["x"], q["y"])
            d = walls.distance(pt)
            if d > 0.6:
                np_ = nearest_points(walls, pt)[0]
                if d <= 2.5:
                    q["x"], q["y"] = round(np_.x, 2), round(np_.y, 2)
                    q["st"] = "挪到最近的墙 / 柱"
                    moved += 1
                else:
                    q["st"] = "原位置现在没有墙"
                    lost += 1
        q["x"] = min(max(q["x"], 0.1), W_ - 0.1)
        q["y"] = min(max(q["y"], 0.1), D_ - 0.1)
    # 原位置现在没有墙的（布局改过）：挪到 8 m 以内最近的墙 / 柱上；那里 2 m 以内已经有插座的就取消，不重复装（12-16 用户「没做的做完」）
    n_far = n_cancel = 0
    for q in ss:
        if q["st"] != "原位置现在没有墙":
            continue
        pt = Point(q["x0"], q["y0"])
        np_ = nearest_points(walls, pt)[0]
        d = pt.distance(np_)
        near = [o for o in ss if o is not q and o["typ"] != "F" and not o["st"].startswith(("原位置现在没有墙", "取消")) and math.hypot(o["x"] - np_.x, o["y"] - np_.y) < 2.0]
        if d <= 8.0 and not near:
            q["x"], q["y"] = round(min(max(np_.x, 0.1), W_ - 0.1), 2), round(min(max(np_.y, 0.1), D_ - 0.1), 2)
            q["st"] = "原处已无墙，挪到最近的墙 / 柱（挪了 %.1f m）" % d
            n_far += 1
        else:
            q["st"] = "取消（原处已无墙，%s）" % ("最近的墙 / 柱 2 m 内已有插座" if d <= 8.0 else "8 m 内没有墙、柱")
            n_cancel += 1
    lost = 0
    for q in ss:
        nm, w = room_of(fd, q["x"], q["y"], extra)
        q["room"] = nm if w else PUBLIC
    n_by = {}
    for q in ss:
        n_by[q["typ"]] = n_by.get(q["typ"], 0) + 1
    use = [q for q in ss if q["typ"] != "K" and not q["st"].startswith("取消")]
    split = _assign(use, boxes)
    half = dict((bid, "南半" if i == 0 else "北半") for i, (bid, _p) in enumerate(boxes))
    circuits = []
    for bid, bpos in boxes:
        mine = []
        # 墙面、柱面插座
        groups = OrderedDict()
        for q in use:
            if q["box"] == bid and q["typ"] != "F":
                groups.setdefault(q["room"], []).append(q)
        small, by_room = [], OrderedDict()
        for nm, g in groups.items():
            if nm != PUBLIC and len(g) <= 2:
                small.append((nm, g))
                continue
            for cl in (_clusters(g, 9.0, 2) if nm == PUBLIC else [g]):
                ch = _chain(cl, bpos)
                k = int(math.ceil(len(ch) / float(SOCK_CAP)))
                m = int(math.ceil(len(ch) / float(k)))
                for i in range(0, len(ch), m):
                    c = dict(rooms=[nm], socks=ch[i:i + m], kind="W")
                    mine.append(c)
                    by_room.setdefault(nm, []).append(c)
        for grp in _near_rooms(small):
            cur = None
            for nm, g in grp:
                if cur is None or len(cur["socks"]) + len(g) > SOCK_CAP or len(cur["rooms"]) >= 5:
                    cur = dict(rooms=[], socks=[], shared=True, kind="W")
                    mine.append(cur)
                cur["rooms"].append(nm)
                cur["socks"] += g
        for c in mine:
            if c.get("shared"):
                c["socks"] = _chain(c["socks"], bpos)
                c["label"] = "、".join(c["rooms"])
        for nm, cs in by_room.items():
            base = ("公共区" if nm == PUBLIC else nm) + ("（%s）" % half[bid] if nm in split else "")
            for k, c in enumerate(cs):
                c["label"] = base + (" 第 %d 路" % (k + 1) if len(cs) > 1 else "")
        # 办公桌上的插座：按位置成组（一组桌子一路）
        fgrp = OrderedDict()
        for q in use:
            if q["box"] == bid and q["typ"] == "F":
                fgrp.setdefault(q["room"], []).append(q)
        for nm, g in fgrp.items():
            # 匠芯图上办公桌的插座贴在两排面对面办公桌的中缝上：一处 4 个 = 面对面两个座位，每个座位 2 个；会议桌上一处 2 个算一个座位
            seats = [dict(x=sum(q["x"] for q in cl) / len(cl), y=sum(q["y"] for q in cl) / len(cl), socks=cl, seats=max(1, int(round(len(cl) / 2.0)))) for cl in _clusters(g, 0.6, 1)]
            k0 = 0
            for isl in _clusters(seats, 3.2, 1):                  # 挨着的几处 = 一组办公桌
                parts, cur, n_ = [], [], 0
                for st in _chain(isl, bpos):                      # 每路不超过 SEAT_CAP 个座位
                    if cur and n_ + st["seats"] > SEAT_CAP:
                        parts.append(cur)
                        cur, n_ = [], 0
                    cur.append(st)
                    n_ += st["seats"]
                if cur:
                    parts.append(cur)
                for part in parts:
                    socks = [q for st in part for q in st["socks"]]
                    ns = sum(st["seats"] for st in part)
                    host = next((c for c in mine if c["kind"] == "W" and nm in c["rooms"] and nm != PUBLIC and len(c["socks"]) + len(socks) <= SOCK_CAP + 4), None)
                    if ns <= 2 and host is not None:              # 会议桌上的一两处插座：并进这间房的墙面插座回路
                        host["socks"] = _chain(host["socks"] + socks, bpos)
                        continue
                    k0 += 1
                    mine.append(dict(rooms=[nm], socks=socks, seats=ns, kind="F", label="%s 办公桌第 %d 组，%d 个座位" % ("公共区" if nm == PUBLIC else nm, k0, ns)))
        for c in mine:
            c["box"] = bid
            c["n"] = len(c["socks"])
            c["kw"] = round((c["seats"] * SEAT_W if c["kind"] == "F" else c["n"] * SOCK_W) / 1000.0, 2)
            pts = [bpos] + [(q["x"], q["y"]) for q in c["socks"]]
            c["len"] = round(sum(_man(a, b) for a, b in zip(pts, pts[1:])) * 1.1 + 4.0, 1)
            for s_ in (2.5, 4.0, 6.0):
                c["s"] = s_
                c["du"] = 100 * 2 * SOCK_I * c["len"] * RHO / s_ / 220.0
                if c["du"] <= 3.0:
                    break
        circuits += mine
    for i, c in enumerate(circuits):
        c["no"] = i + 1
        for q in c["socks"]:
            q["c"] = c["no"]
    flags = []
    far = [c for c in circuits if c["du"] > 3.0]
    if far:
        flags.append("%d 路插座线路长（%.0f～%.0f m），用 6 平方毫米按 %g A 算压降还超过 3%%，深化时把这几路就近改接或再加分箱" % (
            len(far), min(c["len"] for c in far), max(c["len"] for c in far), SOCK_I))
    if n_far or n_cancel:
        flags.append("匠芯图上有 %d 个插座原来的位置现在没有墙（布局改过）：%d 个挪到了最近的墙 / 柱上（图上套红圈、画了从原位置过来的线），%d 个因为那里 2 m 内已有插座取消了（图上打叉）" % (
            n_far + n_cancel, n_far, n_cancel))
    have = set(q["room"] for q in ss)
    none = [r["name"] for r in fd["rooms"] if r.get("walled") and not r.get("core") and "隔墙" not in r["name"] and r["name"] not in have
            and sum((q[2] - q[0]) * (q[3] - q[1]) for q in r["rects"]) >= 4]
    none = list(OrderedDict((n, 1) for n in none))
    if none:
        flags.append("匠芯图上没有插座的房间：" + "、".join(none))
    return dict(sockets=ss, circuits=circuits, kw=round(sum(c["kw"] for c in circuits), 2), flags=flags, n_by=n_by, ksocks=[q for q in ss if q["typ"] == "K"], moved=moved, lost=lost, none=none, far=n_far, cancel=n_cancel)


# ============================================================================================ 照度估算和补灯（12-16 用户「没做的做完」）
# 方法：利用系数法 E = N·Φ·U·K ÷ A。Φ = 灯具功率 × 灯具效能；U 按室形指数查表；K 维护系数；A 房间面积。
# 标准值、效能、维护系数的出处见 LUX_SRC；下面带「假设」的是规范里没有、我取的值，图上都写明了。
# 2026-12-16 子代理查证（消防规范网转载的规范原文，一处来源，表格是看图抄的）：
#   GB/T 50034-2024《建筑照明设计标准》（2024-08-01 实施，GB 50034-2013 废止）表 5.3.2 办公、表 5.4.1 工业、表 5.5.1 通用房间；
#   表 4.1.4 维护系数（清洁 0.80：办公室、仪器仪表装配间、电子元器件装配间、检验室；一般 0.70：机械装配车间）；
#   表 3.3.10-6 LED 平板灯初始效能不应低于 105 lm/W（3500K / 4000K / 5000K）；第 2.0.62 条 室形指数 RI = 2S ÷ (h·L)；
#   GB 50073-2013 第 9.2.3 条 洁净室生产用房间一般照明宜 200～500 lx；GB 55015-2021 第 3.3.7 条 照明功率密度限值（室形指数 ≤ 1 时可增加不超过 20%）。
def _k(lx, h, k, lpd, src):
    return dict(lx=lx, h=h, k=k, lpd=lpd, src=src)


LUX_STD = OrderedDict([
    ("普通办公室", _k(300, 0.75, 0.8, 8.0, "表 5.3.2")),
    ("会议室", _k(300, 0.75, 0.8, 8.0, "表 5.3.2")),
    ("接待室、前台", _k(200, 0.75, 0.8, None, "表 5.3.2")),
    ("文件整理室", _k(300, 0.75, 0.8, None, "表 5.3.2 文件整理、复印、发行室")),
    ("资料存放室", _k(200, 0.75, 0.8, None, "表 5.3.2 资料、档案存放室")),
    ("试验室（一般）", _k(300, 0.75, 0.8, 8.0, "表 5.5.1")),
    ("检验（一般）", _k(300, 0.75, 0.8, 8.0, "表 5.5.1")),
    ("计算机站", _k(500, 0.75, 0.8, 13.5, "表 5.5.1")),
    ("装配（一般件）", _k(300, 0.75, 0.8, 10.0, "表 5.4.1 机电仪表装配 一般件")),
    ("装配（大件）", _k(200, 0.75, 0.7, 6.5, "表 5.4.1 机电仪表装配 大件")),
    ("注塑成型机台", _k(300, 0.75, 0.7, None, "机台一般照明设计目标，操作及检验点另核")),
    ("洁净室生产用房", _k(300, 0.75, 0.8, None, "GB 50073 第 9.2.3 条宜 200～500，取 300（同橡胶工业成型工段）")),
    ("仓库（精细件库）", _k(200, 1.0, 0.7, 6.0, "表 5.5.1")),
    ("仓库（半成品库）", _k(150, 1.0, 0.7, 5.0, "表 5.5.1")),
    ("仓库（一般件库）", _k(100, 1.0, 0.7, 3.5, "表 5.5.1")),
    ("储藏室", _k(100, 0.0, 0.7, None, "表 5.5.1")),
    ("更衣室", _k(150, 0.0, 0.8, None, "表 5.5.1")),
    ("休息室", _k(100, 0.0, 0.8, None, "表 5.5.1")),
    ("厕所（普通）", _k(75, 0.0, 0.8, 3.0, "表 5.5.1")),
    ("走廊、流动区域（高档）", _k(100, 0.0, 0.8, 3.5, "表 5.5.1")),
])
# 房间名里的关键字 → 场所类型（从上到下第一个匹配的算）。规范表里没有的房间（注塑、老化、治具、茶水间等）套哪一行是我定的，写在照度估算表下面。
LUX_RULE = [
    (("注塑防尘区",), "注塑成型机台"),
    (("洁净区",), "洁净室生产用房"),
    (("机房",), "计算机站"),
    (("会议", "培训"), "会议室"),
    (("接待", "吧台"), "接待室、前台"),
    (("办公",), "普通办公室"),
    (("文控", "法规"), "文件整理室"),
    (("留样", "资料", "档案"), "资料存放室"),
    (("实验",), "试验室（一般）"),
    (("验货", "检验", "品质", "IQC"), "检验（一般）"),
    (("电子仓",), "仓库（精细件库）"),
    (("成品仓", "电池仓", "仓"), "仓库（一般件库）"),
    (("暂放", "排废"), "储藏室"),
    (("更衣",), "更衣室"),
    (("茶水",), "休息室"),
    (("洗手间", "卫生间", "男卫", "女卫"), "厕所（普通）"),
    (("老化", "治具", "工具", "预留房间"), "装配（大件）"),
    (("车间", "冲磁", "刷胶"), "装配（一般件）"),
]
# 没有隔墙的公共区按什么算：26栋一层是洁净区外的模仓、原料、模具保养和通道；28栋一层是仓库大厅；楼上是走廊、电梯厅、通道
LUX_PUBLIC = {"26栋1F": "装配（大件）", "28栋1F": "仓库（半成品库）", "26栋2F": "走廊、流动区域（高档）", "26栋3F": "走廊、流动区域（高档）",
              "28栋2F": "走廊、流动区域（高档）", "28栋3F": "走廊、流动区域（高档）"}
LAMP_EFF = 105.0        # lm/W：GB/T 50034-2024 表 3.3.10-6 LED 平板灯（4000 K）初始效能的下限；匠芯图例写色温 4000 K
# 利用系数：规范里没有表，子代理也没找到灯具样本的表。这里取直接型平板灯的经验值（假设，偏保守，相当于顶棚 50% / 墙 30% / 地面 20% 的反射比）
UF_TABLE = [(0.6, 0.40), (0.8, 0.50), (1.0, 0.57), (1.25, 0.64), (1.5, 0.69), (2.0, 0.76), (2.5, 0.81), (3.0, 0.85), (4.0, 0.90), (5.0, 0.93)]
# 灯底高度 m（假设，匠芯图上没有标）：嵌在吊顶里的平板灯按吊顶底 3.0；吊线灯楼上按 3.0；一层不吊顶的大厅、仓库按 4.0（高过货架和设备）；26栋一层洁净区按洁净吊顶 4.25
H_LAMP = {"板灯": 3.0, "条灯": 3.0, "一层大厅": 4.0, "注塑防尘区": 4.35}
LUX_SRC = [
    "方法：利用系数法，平均照度 E = 灯数 × 每盏光通量 × 利用系数 × 维护系数 ÷ 房间面积；室形指数 RI = 2 × 面积 ÷（计算高度 × 周长）（GB/T 50034-2024 第 2.0.62 条），计算高度 = 灯底高度减去参考平面高度。"
    "这是估算，不是逐点计算；定灯具型号以后用灯具的配光数据再算一遍。",
    "照度标准值：GB/T 50034-2024（2024-08-01 实施，GB 50034-2013 废止）表 5.3.2（办公）、表 5.4.1（工业）、表 5.5.1（通用房间），维持平均照度不应低于标准值。"
    "规范表里没有的房间，套哪一行是本图定的：注塑防尘区按一般照明目标 300 lx、维护系数 0.70 初算；组装、包装、车缝、裁切、试产、冲磁、刷胶按机电仪表装配一般件 300 lx；"
    "老化房、治具房、26栋一层注塑区外的模仓和通道按装配大件 200 lx；28栋一层仓库大厅按半成品库 150 lx、电子仓按精细件库 200 lx、成品仓和电池仓按一般件库 100 lx；文控 / 法规室按文件整理室 300 lx，留样室按资料存放室 200 lx；"
    "茶水间按休息室 100 lx；楼上的走廊、电梯厅和车间里的通道按走廊（高档）100 lx。工位上要看细活的地方另加局部照明。",
    "每盏光通量：匠芯图例只写了功率（吊线平板灯 72 W、平板灯 60 W、色温 4000 K），没有光通量。按 GB/T 50034-2024 表 3.3.10-6（LED 平板灯 4000 K 初始效能不应低于 105 lm/W）取下限：72 W 约 7560 lm，60 W 约 6300 lm。",
    "维护系数：表 4.1.4，办公、检验、仪器装配这类清洁房间 0.80，仓库、老化房、首层工业区按一般 0.70。利用系数：规范里没有表，取直接型平板灯的经验值（假设，偏保守）："
    "室形指数 0.6 / 1.0 / 1.5 / 2.0 / 3.0 / 5.0 对应 0.40 / 0.57 / 0.69 / 0.76 / 0.85 / 0.93，中间插值。灯底高度也是假设：吊顶里的平板灯 3.0 m，楼上吊线灯 3.0 m，一层大厅和仓库 4.0 m，26栋一层注塑区明装灯底至少 4.35 m。",
    "补灯：估算照度低于标准值的房间，按同一种灯补到不低于标准值，位置取离现有灯最远的空处（建议位置），补的灯已经并进所在房间的回路。「每盏约需」= 按现有灯数达到标准值每盏需要的功率。",
    "偏亮的房间：不少房间按 72 W 算照度是标准值的两三倍，功率密度超过 GB 55015-2021 第 3.3.7 条的限值（表中「功率密度 / 限值」一栏，室形指数不大于 1 的房间限值已按可增加 20% 算；斜线后空着的是规范没有限值的场所）。"
    "灯数、灯位照匠芯图不改，建议这些房间改用小功率的同规格灯（按「每盏约需」选），配电仍按 72 W / 60 W 留容量。装修改造是否按第 3.3.7 条审查，向审图单位确认。",
    "以上规范数值 2026-12-16 查自消防规范网转载的原文，一处来源，表格是看图抄的；定稿前由电气设计单位对照正式文本核对。",
]


def _uf(ri):
    t = UF_TABLE
    if ri <= t[0][0]:
        return t[0][1]
    for (a, ua), (b, ub) in zip(t, t[1:]):
        if ri <= b:
            return ua + (ub - ua) * (ri - a) / (b - a)
    return t[-1][1]


def room_kind(name, key):
    if name == PUBLIC:
        return LUX_PUBLIC[key]
    for kws, kind in LUX_RULE:
        if any(k in name for k in kws):
            return kind
    return LUX_PUBLIC[key]


def _room_polys(fd, extra):
    """{房间名: 多边形}：有隔墙的房间、洁净吊顶范围（扣掉里面有隔墙的房间）、公共区（整层扣掉前两类和楼梯间、电房）"""
    from collections import defaultdict
    from shapely.geometry import box as _box
    from shapely.ops import unary_union
    by = defaultdict(list)
    core = []
    for r in fd["rooms"]:
        if "隔墙" in r["name"]:
            continue
        if r.get("core"):
            core += [_box(*q) for q in r["rects"]]
        elif r.get("walled"):
            by[r["name"]] += [_box(*q) for q in r["rects"]]
    polys = OrderedDict((nm, unary_union(v)) for nm, v in by.items())
    used = unary_union(list(polys.values()) + core) if (polys or core) else None
    for nm, rects in extra:
        p = unary_union([_box(*q) for q in rects])
        if used is not None:
            p = p.difference(used)
        polys[nm] = p
        used = p if used is None else used.union(p)
    s = fd["shell"]
    pub = _box(0.2, 0.2, s["W"] - 0.2, s["D"] - 0.2)
    if used is not None:
        pub = pub.difference(used)
    polys[PUBLIC] = pub
    return polys


def lux_check(key, fd, ls, extra, has_ceiling):
    """逐房间估算照度，灯不够的补灯。ls = 已经写好 room 的灯；返回 (各房间的结果, 新补的灯)。新补的灯带 add=True。"""
    from shapely.geometry import Point
    polys = _room_polys(fd, extra)
    rows, new = [], []
    typ_w = dict((t, (w_, h_)) for t, w_, h_ in ((l["typ"], l["w"], l["h"]) for l in ls))
    for nm, poly in polys.items():
        area = poly.area
        if area < 3.0:
            continue
        mine = [l for l in ls if l["room"] == nm]
        kind = room_kind(nm, key)
        std = LUX_STD[kind]
        e_std, h_ref, k = std["lx"], std["h"], std["k"]
        ceil_room = has_ceiling and nm != PUBLIC
        typ = max(set(l["typ"] for l in mine), key=lambda t: sum(1 for l in mine if l["typ"] == t)) if mine else ("板灯" if ceil_room else "条灯")
        if nm == "注塑防尘区":
            h_lamp = H_LAMP["注塑防尘区"]
        elif key.endswith("1F") and (nm == PUBLIC or "仓" in nm):
            h_lamp = H_LAMP["一层大厅"]
        else:
            h_lamp = H_LAMP[typ]
        h_rc = max(1.0, h_lamp - h_ref)
        ri = 2.0 * area / (h_rc * poly.length)                    # 室形指数 = 2S ÷ (h·L)
        u = _uf(ri)
        phi0 = sum(l["W"] for l in mine) * LAMP_EFF
        e0 = phi0 * u * k / area
        w1 = LAMP_W[typ]
        need = e_std * area / (u * k * LAMP_EFF)                  # 需要的总功率 W
        n_add = max(0, int(math.ceil((need - sum(l["W"] for l in mine)) / w1 - 1e-6)))
        added = []
        if n_add:
            # 补灯位置：在房间里（离墙 0.8 m 以内不放）撒一层候选点，每次挑离现有灯最远的那个
            n_all = len(mine) + n_add
            step = max(0.6, math.sqrt(area / n_all) / 2.0)
            inner = poly.buffer(-0.8)
            if inner.is_empty:
                inner = poly.buffer(-0.3)
            x0, y0, x1, y1 = poly.bounds
            cand = []
            for st_ in (step, 0.5, 0.25):                        # 窄长的房间候选点落不进去：把网格加密再找
                y = y0 + st_ / 2.0
                while y < y1:
                    x = x0 + st_ / 2.0
                    while x < x1:
                        if inner.contains(Point(x, y)):
                            cand.append((round(x, 2), round(y, 2)))
                        x += st_
                    y += st_
                if len(cand) >= n_add:
                    break
            pts = [(l["x"], l["y"]) for l in mine]
            wd = typ_w.get(typ, (1.2, 0.3) if typ == "条灯" else (0.6, 0.6))
            for _i in range(n_add):
                if not cand:
                    break
                best = max(cand, key=lambda c: min([math.hypot(c[0] - p[0], c[1] - p[1]) for p in pts] or [99.0]))
                cand.remove(best)
                pts.append(best)
                added.append(dict(x=best[0], y=best[1], typ=typ, w=wd[0], h=wd[1], W=w1, room=nm, add=True))
            new += added
        w_all = sum(l["W"] for l in mine) + sum(l["W"] for l in added)
        lim = std["lpd"] * (1.2 if ri <= 1.0 else 1.0) if std["lpd"] else None      # 室形指数 ≤ 1：限值可增加，不超过 20%
        rows.append(dict(room=nm, kind=kind, area=round(area, 1), h_rc=round(h_rc, 2), ri=round(ri, 2), u=round(u, 2), k=k, n0=len(mine), e0=int(round(e0)), e_std=e_std,
                         n_add=len(added), e1=int(round(w_all * LAMP_EFF * u * k / area)), lpd=round(w_all / area, 1), lpd_lim=round(lim, 1) if lim else None, typ=typ,
                         w_each=int(math.ceil(need / len(mine))) if mine else None, over=bool(lim and w_all / area > lim + 0.05)))
    return rows, new
