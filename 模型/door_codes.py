# -*- coding: utf-8 -*-
"""门的编号和洞口尺寸：门窗表（make_permit_cd.py 建施-03）和墙体图门旁标注（make_permit_walls.py）共用这一份，两边不会对不上。

2026-12-15 施工协调会（飞书纪要）待办「标注门尺寸：将所有门的位置与参数在图纸上明确标出」，会上定：
  · 普通门洞宽度按图，高度统一留 2.1 m，完成面 2.05 m；
  · 疏散、消防门高度按标准；
  · 传送带 / 提升机门洞留 3 m —— 过不了架高输送线，同日用户定「按照3200」、输送线底下净高「调到 2.2 米」（箱顶约 3.05 m）。
此前门窗表在 make_permit_cd.door_schedule 里按「类型 + 宽」编号、同号并成一行，有三处错：
  1. 外墙新开的原材料仓进料门（1800×2500）和各层普通 1800×2100 双开门同号（M1821），并成「外墙新开平开门 1800×2500 × 8」；
     另两樘外墙新开门（1200、1500）混在普通门里，没有外墙开洞的备注；
  2. 货梯门（现有电梯自带）按宽度算成了双扇平开门；
  3. 连廊门洞（外墙开洞）不在表里。
现在：编号 = 类型 + 宽（dm）+ 高（dm），外墙新开的平开门单列 WM，同号不同尺寸的加 a / b 后缀；每樘门带坐标，墙体图按坐标取编号。

数从哪来：门的位置、宽度、类型 = make_cad_dxf.floor_data（现行模型）；1F 楼梯间进楼层的门 = make_fire_dxf.exits_1f 的核心筒门；
外墙新开门高度 = 布局数据 XDOOR26 / XDOOR28 的 h；连廊门洞高度 = 布局数据 buildings[].open（12-16 起两栋都是 3.2，缺数时用 LINK_H）。
卷帘门、快速卷帘门高度模型里没有，表里写「现场定」。
"""
import math
from collections import OrderedDict, defaultdict

from shapely.geometry import LineString, box as sbox

ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
DOOR_H = 2100          # 门洞预留高（12-15 会议：统一留 2.1 m）
DOOR_H_FIN = 2050      # 完成面净高（12-15 会议）
EVAC_CLEAR = 2100      # 疏散门完成后净高下限（GB 55037-2022，条文号由设计单位核）
LINK_H = 3200          # 连廊输送线门洞高。12-15 用户「按照3200」（会上说 3000；模型原来 3.6 m）；12-16 布局数据（layout.ts OPEN28、layout_26.py）也改成 3.2，这里只在布局数据缺数时兜底
LINK_NOTE = "外墙开洞，结构复核；洞口高 %d（甲方 12-15 定）。输送线按底下净高 %d 算箱顶约 %d，%s"

_CACHE = {}


def _mods():
    import make_cad_dxf as M
    keep = M.add_dim
    import make_fire_dxf as F          # 它在导入时把 M.add_dim 换成空函数（消防底图不标布置尺寸），这里换回来
    M.add_dim = keep
    return M, F


def code_of(kind, w, h, fire, ext):
    ww = int(round(w / 100.0))
    hh = "%02d" % int(round(h / 100.0)) if h else ""
    if kind == "门洞":
        return "DK%02d%s" % (ww, hh)
    if kind == "卷帘门":
        return "JLM%02d" % ww
    if kind == "快速卷帘门":
        return "KSM%02d" % ww
    if kind == "推拉门":
        return "TLM%02d%s" % (ww, hh)
    if ext:
        return "WM%02d%s" % (ww, hh)
    return "%s%02d%s" % ({"甲级": "FM甲", "乙级": "FM乙"}.get(fire, "M"), ww, hh)


def _floor(key):
    """一层的门：[dict(key, seg, mid, kind, w, h, fire, room, note, ext, evac, link, name, away, lab_out)]，w / h 为 mm，h 没有数的是 None。"""
    M, F = _mods()
    W = M._wms()
    fd = M.floor_data(key)
    ex, cores, _ = F.exits_1f(key) if key.endswith("1F") else F.exits_upper(key)
    stair_cores = [c for c in cores if "楼梯" in c["name"]]
    stairs = [sbox(*c["rects"][0]).buffer(0.35) for c in stair_cores]
    fire_rooms = {"原材料仓", "原料暂存间", "中央供料区"}
    if key == "26栋1F" and W.get("FIRE26"):
        fire_rooms.add(W["FIRE26"]["name"])
    off_rooms = {"会议室防火隔墙", "办公室（南）防火隔墙", "会议室", "办公室（南）", "注塑车间办公室"}
    f26 = (W.get("FIRE26") or {}) if key == "26栋1F" else {}
    out, seen = [], []
    doors = [dict(d) for d in fd["doors"]]
    for c in stair_cores:                                  # 楼梯间进楼层的门（1F 的核心筒门不在 fd 里）
        q = c["rects"][0]
        for d in c["doors"]:
            if "货梯" in c["name"] and d[0] > 8.5:
                continue
            doors.append(dict(seg=list(d), type="单开" if math.hypot(d[2] - d[0], d[3] - d[1]) < 1.2 else "双开", room="楼梯间",
                              away=((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)))
    for d in doors:
        s = d["seg"]
        m = ((s[0] + s[2]) / 2, (s[1] + s[3]) / 2)
        if any(math.dist(m, q) < 0.3 for q in seen):
            continue
        seen.append(m)
        w = math.hypot(s[2] - s[0], s[3] - s[1])
        if w < 0.5:
            continue
        t = str(d.get("type") or "")
        if t == "电梯门":                                   # 货梯门是现有电梯自带的，不进门窗表
            continue
        w = round(w * 1000 / 50.0) * 50
        kind = ("门洞" if ("洞" in t or "敞开" in t) else "卷帘门" if "卷" in t else "快速卷帘门" if "快速" in t else "推拉门" if "推拉" in t
                else "双扇平开门" if ("双" in t or (w >= 1200 and not t.startswith("单"))) else "单扇平开门")   # 类型写明单开的按单扇（图上也画一扇），此前 ≥ 1200 一律算双扇
        seg = LineString([(s[0], s[1]), (s[2], s[3])])
        room = d.get("room") or ""
        at_stair = room == "楼梯间" or any(p.intersects(seg) for p in stairs)
        fire = ("甲级" if "甲级" in t or room in fire_rooms else "乙级" if "乙级" in t or at_stair or room in off_rooms else "")
        if kind in ("门洞", "卷帘门", "快速卷帘门", "推拉门") and fire:
            fire = ""                                      # 洞口 / 卷帘不按防火门计（楼梯间敞开、推拉门已在消防底图按封闭楼梯间改）
        leaf = kind in ("双扇平开门", "单扇平开门")
        evac = leaf and (at_stair or "疏散" in t or "疏散" in room or not room)
        note = "常闭，带闭门器、顺序器（双扇），向疏散方向开启" if fire else ("疏散门向疏散方向开启" if "疏散" in room or not room else "")
        if not fire and evac and not note:
            note = "疏散门向疏散方向开启"
        away = d.get("away")
        if away is None and at_stair:                      # 楼梯间的门：字写在楼梯间外面
            c = next((c for c, p in zip(stair_cores, stairs) if p.intersects(seg)), None)
            if c:
                q = c["rects"][0]
                away = ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
        h = DOOR_H if kind not in ("卷帘门", "快速卷帘门") else None
        if key == "26栋1F" and room == f26.get("name") and f26.get("doorH") and abs(w - round(f26.get("doorW", 0) * 1000)) <= 50:
            h = int(round(f26["doorH"] * 1000))            # 原材料仓北墙的甲级防火门：布局数据 FIRE26.doorH（2.5 m）。此前门窗表按 2100
        out.append(dict(key=key, seg=list(s), mid=m, kind=kind, w=w, h=h, fire=fire,
                        room=room, note=note, ext=False, evac=evac, link=False, name=room, away=away, lab_out=bool(d.get("lab_out"))))
    # 外墙新开的平开门（布局数据 XDOOR26 / XDOOR28；fd["xdoors"] 和它同序）
    xsrc = W.get("XDOOR26" if key == "26栋1F" else "XDOOR28" if key == "28栋1F" else "") or []
    for xd, src in zip(fd.get("xdoors", []), xsrc):
        s = xd["seg"]
        w = round(xd["w"] * 1000 / 50.0) * 50
        nm = xd["name"]
        evac = "疏散" in nm or "楼梯" in nm
        out.append(dict(key=key, seg=list(s), mid=((s[0] + s[2]) / 2, (s[1] + s[3]) / 2), kind="单扇平开门" if w < 1500 else "双扇平开门", w=w,   # 同 make_cad_dxf.draw_floor：外墙新开门 < 1.5 m 画一扇
                        h=int(round(src.get("h", DOOR_H / 1000.0) * 1000)), fire="", room=nm, ext=True, evac=evac, link=False, name=nm, away=None, lab_out=False,
                        note="外墙开洞，做过梁，结构复核；向室外开启" + ("（疏散门）" if evac else "")))
    # 连廊门洞（外墙开洞，输送线穿过）
    bid = key[:3]
    b = next((x for x in W["buildings"] if x["id"] == bid), None)
    hi = (W.get("LINK_CONV") or {}).get("hi") or {}
    for nd in fd.get("newdoors", []):
        s = nd["seg"]
        a, c = sorted((s[0], s[2]))
        h = None
        for wl, lst in ((b or {}).get("open") or {}).items():
            if wl not in "NS":
                continue
            for s0, s1, hh in lst:
                if abs(s0 - a) < 0.3 and abs(s1 - c) < 0.3:
                    h = int(round(hh * 1000))
        w = round((c - a) * 1000 / 50.0) * 50
        note = "外墙开洞，结构复核"
        if "连廊" in nd["name"]:
            h = h or LINK_H
            if hi:
                top = int(round(hi.get("up", 0) * 1000)) + 310   # 箱顶 = 上层台面 + 箱高约 0.31（layout.ts LINK_CONV 注释：up 2.94 → 箱顶约 3.25）
                note = LINK_NOTE % (h, round(hi.get("clear", 0) * 1000), top,
                                    "比洞口高 %d，输送线高度要调低" % (top - h) if top > h else "离洞口顶 %d" % (h - top))
        out.append(dict(key=key, seg=list(s), mid=((s[0] + s[2]) / 2, (s[1] + s[3]) / 2), kind="门洞", w=w, h=h, fire="", room=nd["name"], ext=True,
                        evac=False, link=True, name=nd["name"].split(" ")[0], away=None, lab_out=False, note=note))
    return out


def all_items():
    """六层的门，带编号（code）。同号不同尺寸 / 类型的加 a、b… 后缀。"""
    if "all" in _CACHE:
        return _CACHE["all"]
    items = OrderedDict((k, _floor(k)) for k in ORDER)
    sig = defaultdict(list)                                # 基本编号 → 出现过的 (类型, 宽, 高, 防火, 外墙)
    for k in ORDER:
        for it in items[k]:
            it["base"] = code_of(it["kind"], it["w"], it["h"], it["fire"], it["ext"] and not it["link"])
            g = (it["kind"], it["w"], it["h"], it["fire"], it["ext"], it["link"])
            if g not in sig[it["base"]]:
                sig[it["base"]].append(g)
    for k in ORDER:
        for it in items[k]:
            gs = sig[it["base"]]
            g = (it["kind"], it["w"], it["h"], it["fire"], it["ext"], it["link"])
            it["code"] = it["base"] + ("abcdefgh"[gs.index(g)] if len(gs) > 1 else "")
            it["size"] = "%d×%s" % (it["w"], it["h"] or "现场定")
    _CACHE["all"] = items
    return items


def floor_items(key):
    return all_items()[key]


def find(key, seg, tol=0.3):
    """按门的中点找这一层的门（没有返回 None）。"""
    m = ((seg[0] + seg[2]) / 2, (seg[1] + seg[3]) / 2)
    best = None
    for it in floor_items(key):
        d = math.dist(m, it["mid"])
        if d < tol and (best is None or d < best[0]):
            best = (d, it)
    return best[1] if best else None


def kind_name(it):
    if it["link"]:
        return "外墙门洞（连廊输送线）"
    return ("外墙新开" if it["ext"] else "") + it["kind"]


def schedule_rows():
    """门窗表的行：[编号, 类型, 洞口宽×高, 防火等级, 数量, 所在楼层 × 樘数, 备注]"""
    rows = OrderedDict()
    for k, lst in all_items().items():
        for it in lst:
            r = rows.setdefault(it["code"], dict(it=it, n=0, at=defaultdict(int), notes=OrderedDict()))
            r["n"] += 1
            r["at"][k] += 1
            note = it["note"]                              # 疏散门净高的要求写在表下的注里，不逐行重复
            r["notes"][note] = r["notes"].get(note, 0) + 1
    out = []
    for code, r in rows.items():
        it = r["it"]
        at = "、".join("%s×%d" % (k, n) for k, n in r["at"].items())
        ns = [(t, c) for t, c in r["notes"].items() if t]
        if len(ns) == 1 and ns[0][1] == r["n"]:
            note = ns[0][0]
        else:                                              # 同号的门备注不一样（有的是疏散门、有的不是）：写明各几樘
            note = "；".join("其中 %d 樘：%s" % (c, t) for t, c in ns)
        out.append([code, kind_name(it), it["size"], it["fire"] or "—", str(r["n"]), at, note])
    out.sort(key=lambda x: ({"FM甲": 0, "FM乙": 1}.get(x[0][:3], 2), x[0]))
    return out


if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault("RT_CD", "1")
    for row in schedule_rows():
        print("  ".join(row))
    n = sum(len(v) for v in all_items().values())
    print("共 %d 樘" % n, {k: len(v) for k, v in all_items().items()})
