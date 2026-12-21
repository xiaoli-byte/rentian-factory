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
卷帘门、快速卷帘门：26栋2F 吊装口卷闸门按实测图标注 H 3400；28栋1F 仓库的卷帘门洞 / 快速卷帘门一律高 4000（12-16 甲方「仓库的卷帘门洞你就按照4米高度来」，仓储机器人高 3.57 m）。

2026-12-16 用户「全部图纸这些门窗的标高都要标出来」：表里加「标高」一栏（从本层楼地面完成面 H 起算，同建施-22），窗也进表：
窗的位置、窗台、窗顶 = make_cad_dxf.floor_data()["wins"]（26栋1F 洁净隔墙观察窗 1.0 / 2.2，12-17 起东隔墙 A 门南边 3 樘和供料区 / 原材料仓西墙 6 樘 0.8 / 2.2、办公室防火窗按原洞口；楼上墙段类型「玻璃」，
12-16 甲方「不要有任何待定的，按照我们实际需要的来定」：26栋3F 老化房防火观察窗窗顶 2.2（同本项目观察窗 1.0–2.2），28栋3F 玻璃隔断落地到吊顶底，现按 2.8）。
编号 C = 观察窗，FC乙 = 乙级防火窗，BL = 玻璃隔断；后四位 = 宽、高（dm）。
"""
import math
from collections import OrderedDict, defaultdict

from shapely.geometry import LineString, box as sbox

ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
DOOR_H = 2100          # 门洞预留高（12-15 会议：统一留 2.1 m）
DOOR_H_FIN = 2050      # 完成面净高（12-15 会议）
EVAC_CLEAR = 2100      # 疏散门完成后净高下限（GB 55037-2022，条文号由设计单位核）
LINK_H = 3200          # 连廊输送线门洞高。12-15 用户「按照3200」（会上说 3000；模型原来 3.6 m）；12-16 布局数据（layout.ts OPEN28、layout_26.py）也改成 3.2，这里只在布局数据缺数时兜底
WH_ROLL_H = 4000       # 12-16 甲方：仓库（28栋1F）的卷帘门洞 / 快速卷帘门按 4 m 高，仓储机器人（海柔 A42 定制）高 3.57 m
WH_ROLL_NOTE = "仓库卷帘门洞高 %d（仓储机器人高 3570，甲方 12-16 定）；一层主梁底 4285，卷帘箱装在洞口上方，选型核净空" % WH_ROLL_H
LINK_NOTE = "外墙开洞，结构复核；洞口高 %d（甲方 12-15 定）。输送线按底下净高 %d 算箱顶约 %d，%s"

_CACHE = {}
# 12-17 按原门洞大小做的门：(楼层, 宽 mm) 照原洞口宽记、不取整到 50（「两个门都按照原来未拆的大小来！」，实测原门洞 910）
EXACT_W = {("26栋1F", 910)}


def _mods():
    import make_cad_dxf as M
    keep = M.add_dim
    import make_fire_dxf as F          # 它在导入时把 M.add_dim 换成空函数（消防底图不标布置尺寸），这里换回来
    M.add_dim = keep
    return M, F


# 三处人员风淋的门净高按完成面控制。楼上两台嵌墙，门窗表列安装洞口。
# 首层机身贴原墙内侧，门窗表另列原洞。平面进深不作为洞口高度。
SHOWER_CLEAR = 2100
SHOWER_H = 2400  # 楼上模型整机顶 2350，洞高暂留 50 安装余量，厂家复核
SHOWER_NOTE = ("双人双吹，占地1400×2000。两端互锁门净高≥%d。洞宽高暂留，按厂家外形、安装间隙及检修要求复核，洞顶封至吊顶或梁板底。" % SHOWER_CLEAR)


def _showers(key):
    """这层的风淋室外框（局部坐标）：floors_upper 的 entries（"风淋", rect, side）。"""
    try:
        import floors_upper as FU
    except ImportError:
        return []
    fl = FU.FLOORS.get(key) or {}
    out = []
    for e in fl.get("entries", []):                         # 同一台风淋室 entries 里可能记了两次（28栋2F），按外框去重
        if e[0] == "风淋" and not any(all(abs(a - b) < 0.05 for a, b in zip(e[1], o)) for o in out):
            out.append(list(e[1]))
    return out


# 12-16 用户新建墙体图截图（26栋1F 北隔墙西头）「这里不是有货淋门吗？」：货淋室是设备（不锈钢小间，两头快速卷帘门互锁，厂家配），
# 墙体图只画墙和门窗，它被筛掉了，北隔墙上那个洞口没有编号、尺寸。现在按隔墙上留的洞口（PART26 在货淋室端头断开的那一截）列「货淋室洞口」HLS：
# 西北角货淋室 宽2550×高3000（底 H±0.000）、连廊输送线货淋门 宽1000×高1200（架高，底 H+2.150）。
CARGO_NOTE = {"货淋门": "地牛北进南出，进深1950。两端快速门2400×2500互锁。洞顶封至梁底或楼板底，满载含手柄、操作位和净空待厂家核实",
              "输送线货淋门": "输送线货淋门架高嵌墙安装（洞底 H+2.150，底下走人），两头快速卷帘和输送线联动，厂家配；隔墙洞口上下封到顶 / 地面"}


def _cargo26():
    """26栋1F 隔墙上的货淋室洞口：CARGO26（kind 不是 person 的）× PART26 在端头断开的那截墙 → [dict(seg, w, h mm, sill m, name)]，局部坐标。"""
    M, _F = _mods()
    W = M._wms()
    oy = -W["B26"]["oy"]
    parts = [p for p in (W.get("PART26") or []) if p.get("h", 0) > 0]
    out = []
    for c in W.get("CARGO26") or []:
        if c.get("kind") == "person" or c.get("axis") != "y":
            continue
        x0, y0, x1, y1 = c["rect"][0], c["rect"][1] + oy, c["rect"][2], c["rect"][3] + oy
        for ye in (y1, y0):
            here = [p for p in parts if abs(p["rect"][1] + oy - ye) < 0.1 and p["rect"][0] < x1 - 0.05 and p["rect"][2] > x0 + 0.05]
            up = [p for p in here if p.get("z0", 0) > 0.5]
            if not up:
                continue
            u = up[0]
            lo = [p for p in here if not p.get("z0") and abs(p["rect"][0] - u["rect"][0]) < 0.05 and abs(p["rect"][2] - u["rect"][2]) < 0.05]
            sill = round(lo[0]["h"], 3) if lo else 0.0
            a, b = u["rect"][0], u["rect"][2]
            out.append(dict(seg=[a, ye, b, ye], w=int(round((b - a) * 1000 / 50.0) * 50), h=int(round((u["z0"] - sill) * 1000 / 50.0) * 50),
                            sill=sill, name=c["name"]))
            break
    return out


def code_of(kind, w, h, fire, ext):
    ww = int(round(w / 100.0))
    hh = "%02d" % int(round(h / 100.0)) if h else ""
    if kind == "货淋室":
        return "HLS%02d%s" % (ww, hh)
    if kind == "风淋室":
        return "FLS%02d%s" % (ww, hh)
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
    off_rooms = {"会议室防火隔墙", "办公室（南）防火隔墙", "会议室", "办公室（南）", "注塑车间办公室",
                 "品质办公室防火隔墙", "注塑办公室防火隔墙", "品质办公室", "注塑办公室"}   # 12-17 南头还原成两间
    f26 = (W.get("FIRE26") or {}) if key == "26栋1F" else {}
    out, seen = [], []
    doors = [dict(d) for d in fd["doors"]]
    # 12-16 风淋室：两头的门不按门列，换成一樘「风淋室洞口」放在贴着墙的那头（两头都没墙就放南头）
    shower_items = []
    wl = fd.get("walls") or []
    for q in _showers(key):
        ends = {}
        for d in doors:
            s_ = d["seg"]
            if abs(s_[1] - s_[3]) < 0.02 and q[0] - 0.05 <= min(s_[0], s_[2]) and max(s_[0], s_[2]) <= q[2] + 0.05:
                for yy in (q[1], q[3]):
                    if abs(s_[1] - yy) < 0.15:
                        ends[yy] = d
        if not ends:
            continue
        def walled(yy):
            n = 0
            for w in wl:
                (ax, ay), (bx, by) = w["seg"]
                if abs(ay - by) < 0.02 and abs(ay - yy) < 0.2 and any(abs(x - e) < 0.2 for x in (ax, bx) for e in (q[0], q[2])):
                    n += 1
            return n
        y_end = max(ends, key=lambda yy: (walled(yy), -yy))
        for d in ends.values():
            d["_shower"] = True
        shower_items.append(dict(key=key, seg=[q[0], y_end, q[2], y_end], mid=((q[0] + q[2]) / 2, y_end), kind="风淋室",
                                 w=int(round((q[2] - q[0]) * 1000 / 50.0) * 50), h=SHOWER_H, fire="", room="风淋室", note=SHOWER_NOTE,
                                 ext=False, evac=False, link=False, name="风淋室", away=None, lab_out=False))
    doors = [d for d in doors if not d.get("_shower")]
    sw = M.stair_shower(key, W)
    for c in stair_cores:                                  # 楼梯间进楼层的门（1F 的核心筒门不在 fd 里）
        q = c["rects"][0]
        for d in c["doors"]:
            if sw and list(d) == sw["seg"]:
                continue  # 原洞与转角风淋重合，待核项单列，不增订防火门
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
        if t == "电梯门":                                   # 货梯门是现有电梯自带的，不进门窗表（12-16 记下宽度，给底图「原门洞」标注配宽）
            _CACHE.setdefault("lift", {}).setdefault(key, []).append(dict(mid=m, w=int(round(w * 1000 / 50.0) * 50)))
            continue
        # 12-17「两个门都按照原来未拆的大小来！」：按原门洞大小做的门照原洞口宽（取到 10 mm）记，不取整到 50（26栋1F 品质办公室、注塑办公室 910）
        w10 = int(round(w * 1000 / 10.0) * 10)
        w = w10 if (key, w10) in EXACT_W else round(w * 1000 / 50.0) * 50
        kind = ("门洞" if ("洞" in t or "敞开" in t) else "卷帘门" if "卷" in t else "快速卷帘门" if "快速" in t else "推拉门" if "推拉" in t
                else "双扇平开门" if ("双" in t or (w >= 1200 and not t.startswith("单"))) else "单扇平开门")   # 类型写明单开的按单扇（图上也画一扇），此前 ≥ 1200 一律算双扇
        seg = LineString([(s[0], s[1]), (s[2], s[3])])
        room = d.get("room") or ""
        # 卫生间入口按门段两端实距标记。包括前室敞口和 26 栋非整模数的单扇门。
        if room in ("男卫门", "女卫门", "卫生间门", "卫生间入口", "洗手间") or (
                room == "电梯厅" and kind == "门洞" and key in ("28栋2F", "28栋3F")):
            w = round(seg.length * 1000)
        at_stair = room == "楼梯间" or any(p.intersects(seg) for p in stairs)
        fire = ("甲级" if "甲级" in t or room in fire_rooms else "乙级" if "乙级" in t or at_stair or room in off_rooms else "")
        if kind in ("门洞", "卷帘门", "快速卷帘门", "推拉门") and fire:
            fire = ""                                      # 洞口 / 卷帘不按防火门计（楼梯间敞开、推拉门已在消防底图按封闭楼梯间改）
        leaf = kind in ("双扇平开门", "单扇平开门")
        evac = leaf and (at_stair or "疏散" in t or "疏散" in room or not room)
        note = "常闭，带闭门器、顺序器（双扇），向疏散方向开启" if fire else ("疏散门向疏散方向开启" if "疏散" in room or not room else "")
        if kind == "门洞" and room in ("男卫门", "女卫门"):
            note = "每层男女卫各一处。只留洞口，不装门扇，保留厕位隔间门"
        if kind in ("卷帘门", "快速卷帘门") and key == "28栋1F":
            note = WH_ROLL_NOTE
        if room == "老化房" and d.get("out"):
            note = "老化房双扇向包装车间开启，设90°限位，避让观察窗"
        if key == "28栋1F" and room == "电池仓":
            note = "电池仓双扇向通道外开，常闭，设闭门器及顺序器。门凹内退1100，两门全开含五金净通道≥2000"
        if key == "28栋1F" and room == "电子仓防静电房" and leaf:
            note = "防静电房单扇向通道外开，防火等级待核。火警自动释放门禁，室内可直接开门"
        if key == "26栋1F" and room in fire_rooms:
            note = "物流门，常开方式及火灾自动关闭、反馈由消防设计核定，另核疏散路线"
        if not fire and evac and not note:
            note = "疏散门向疏散方向开启"
        away = d.get("away")
        if away is None and at_stair:                      # 楼梯间的门：字写在楼梯间外面
            c = next((c for c, p in zip(stair_cores, stairs) if p.intersects(seg)), None)
            if c:
                q = c["rects"][0]
                away = ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
        h = DOOR_H if kind not in ("卷帘门", "快速卷帘门") else (int(round(d["h"] * 1000)) if d.get("h") else WH_ROLL_H if key == "28栋1F" else None)   # 12-16 卷帘有图注高度的照用；仓库的 4000
        if key == "26栋1F" and room in (f26.get("name"), "中央供料区"):
            stem = "feedDoor" if room == "中央供料区" else "door"
            if f26.get(stem + "H") and abs(w - round(f26.get(stem + "W", 0) * 1000)) <= 50:
                h = int(round(f26[stem + "H"] * 1000))
        out.append(dict(key=key, seg=list(s), mid=m, kind=kind, w=w, h=h, fire=fire,
                        room=room, note=note, ext=False, evac=evac, link=False, name=room, away=away, lab_out=bool(d.get("lab_out")),
                        out=bool(d.get("out"))))   # 12-16 往房间外开（供料间北门）
    _CACHE.setdefault("wins", {})[key] = list(fd.get("wins", []))
    out += shower_items
    if key == "26栋1F":
        for c in _cargo26():
            s_ = c["seg"]
            out.append(dict(key=key, seg=list(s_), mid=((s_[0] + s_[2]) / 2, s_[1]), kind="货淋室", w=c["w"], h=c["h"], sill=c["sill"], fire="", room=c["name"],
                            note=CARGO_NOTE.get(c["name"], CARGO_NOTE["货淋门"]), ext=False, evac=False, link=False, name=c["name"], away=None, lab_out=False))
    # 外墙新开的平开门（布局数据 XDOOR26 / XDOOR28；fd["xdoors"] 和它同序）
    xsrc = W.get("XDOOR26" if key == "26栋1F" else "XDOOR28" if key == "28栋1F" else "") or []
    for xd, src in zip(fd.get("xdoors", []), xsrc):
        s = xd["seg"]
        w = round(xd["w"] * 1000 / 50.0) * 50
        nm = xd["name"]
        evac = "疏散" in nm or "楼梯" in nm
        out.append(dict(key=key, seg=list(s), mid=((s[0] + s[2]) / 2, (s[1] + s[3]) / 2), kind="单扇平开门" if w < 1500 else "双扇平开门", w=w,   # 同 make_cad_dxf.draw_floor：外墙新开门 < 1.5 m 画一扇
                        h=int(round(src.get("h", DOOR_H / 1000.0) * 1000)), fire="", room=nm, ext=True, evac=evac, link=False, name=nm, away=None, lab_out=False,
                        note="原窗南端改门，余窗2280，外开，结构及消防待核，不计疏散" if nm == "原材料仓进料门" else "外墙开洞，做过梁，结构复核；向室外开启" + ("（疏散门）" if evac else "")))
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
    # 追加非整模数门时，既有 800、850 门仍分列 a、b。
    for base in ("M0821", "M0921"):
        sig[base].sort(key=lambda group: group[1] % 50 != 0)
    for k in ORDER:
        for it in items[k]:
            gs = sig[it["base"]]
            g = (it["kind"], it["w"], it["h"], it["fire"], it["ext"], it["link"])
            it["code"] = it["base"] + ("abcdefgh"[gs.index(g)] if len(gs) > 1 else "")
            it["size"] = "%d×%d" % (it["w"], it["h"])
    _CACHE["all"] = items
    return items


def floor_items(key):
    return all_items()[key]


# ---------------------------------------------------------------- 12-16 窗
def _r50(v):
    return int(round(v * 1000 / 50.0) * 50)


def win_code(kind, fire, w, h):
    pfx = ("FC" + fire[:1]) if fire else ("BL" if kind == "玻璃隔断" else "C")
    return "%s%02d%s" % (pfx, int(round(w / 100.0)), "%02d" % int(round(h / 100.0)) if h else "")


def all_wins():
    """六层的窗：{楼层: [dict(key, seg, mid, kind, fire, w, h, sill, top, where, note, code, size, elev)]}，w / h mm（h = 窗顶 − 窗台，没有依据的 None）。"""
    if "allw" in _CACHE:
        return _CACHE["allw"]
    all_items()
    out = OrderedDict()
    sig = defaultdict(list)
    for k in ORDER:
        lst = []
        for w in _CACHE["wins"].get(k, []):
            s = w["seg"]
            L = math.hypot(s[2] - s[0], s[3] - s[1])
            if L < 0.3:
                continue
            h = _r50(w["top"] - w["sill"]) if w.get("sill") is not None and w.get("top") is not None else None
            it = dict(key=k, seg=list(s), mid=((s[0] + s[2]) / 2, (s[1] + s[3]) / 2), kind=w["kind"], fire=w.get("fire") or "",
                      w=round(L * 1000) if "原有洞口" in w.get("note", "") else _r50(L), h=h,
                      sill=w.get("sill"), top=w.get("top"), where=w.get("where") or "", note=w.get("note") or "")
            it["base"] = win_code(it["kind"], it["fire"], it["w"], it["h"])
            g = (it["kind"], it["w"], it["h"], it["sill"], it["top"], it["fire"])
            if g not in sig[it["base"]]:
                sig[it["base"]].append(g)
            lst.append(it)
        out[k] = lst
    import make_cad_dxf as M
    for k in ORDER:
        for it in out[k]:
            gs = sig[it["base"]]
            g = (it["kind"], it["w"], it["h"], it["sill"], it["top"], it["fire"])
            it["code"] = it["base"] + ("abcdefgh"[gs.index(g)] if len(gs) > 1 else "")
            it["size"] = "%d×%d" % (it["w"], it["h"])
            it["elev"] = ("底%s 顶%s" % (M.elev_s(it["sill"]), M.elev_s(it["top"]))) if it["kind"] == "玻璃隔断" else M.win_elev(it["sill"], it["top"])
    _CACHE["allw"] = out
    return out


def find_win(key, seg, tol=0.3):
    m = ((seg[0] + seg[2]) / 2, (seg[1] + seg[3]) / 2)
    best = None
    for it in all_wins().get(key, []):
        d = math.dist(m, it["mid"])
        if d < tol and (best is None or d < best[0]):
            best = (d, it)
    return best[1] if best else None


def door_elev_cell(it):
    import make_cad_dxf as M
    sill = it.get("sill") or 0.0
    return "底 %s，顶 %s" % (M.elev_s(sill), M.elev_s(sill + it["h"] / 1000.0))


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
    if it["kind"] == "风淋室":
        return "风淋室洞口（设备嵌墙）"
    if it["kind"] == "货淋室":
        return "货淋室洞口（设备嵌墙）" if not it.get("sill") else "输送线货淋门洞口（架高）"
    return ("外墙新开" if it["ext"] else "") + it["kind"]


def schedule_rows():
    """门窗表的行：[编号, 类型, 洞口宽×高, 标高, 防火等级, 数量, 所在楼层 × 樘数, 备注]（12-16 加标高一栏、窗排在门后面）"""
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
        out.append([code, kind_name(it), it["size"], door_elev_cell(it), it["fire"] or "—", str(r["n"]), at, note])
    M, _ = _mods()
    sw = M.stair_shower("26栋1F", M._wms())
    if sw:
        x0, y0, x1, y1 = sw["rect"]
        w, h = round((x1-x0)*1000), round((y1-y0)*1000)
        doors = [(round((b-a)*1000), round(z*1000)) for a, b, z in (sw["ports"]["E"], sw["ports"]["N"])]
        gate = ("东进北出两门净宽%d、净高≥%d" % doors[0] if doors[0] == doors[1]
                else "东进净%d×%d、北出净%d×%d" % (*doors[0], *doors[1]))
        out.append(["FLS-SW", "转角风淋（原洞）", "约%d×2100" % sw["width"], "原洞顶约H+2.100，待复测", "待核", "1", "26栋1F×1",
                    "占地%d×%d，%s。贴墙对原洞，不扩洞。复核门框、门槛、互锁、旁通及防火分隔，不计疏散。" % (w, h, gate)])
    out.sort(key=lambda x: ({"FM甲": 0, "FM乙": 1}.get(x[0][:3], 2), x[0]))
    wrows = OrderedDict()
    for k, lst in all_wins().items():
        for it in lst:
            r = wrows.setdefault(it["code"], dict(it=it, n=0, at=defaultdict(int), notes=OrderedDict()))
            r["n"] += 1
            r["at"][k] += 1
            if it["note"]:
                r["notes"][it["note"]] = 1
    wout = []
    for code, r in wrows.items():
        it = r["it"]
        kind = ("固定式%s防火窗" % (it["fire"] or "乙级") if it["kind"] == "防火窗" else "%s防火观察窗" % (it["fire"] or "乙级") if it["kind"] == "防火观察窗" else it["kind"])
        wout.append([code, kind, it["size"], it["elev"].replace(" 窗顶", "，窗顶").replace(" 顶", "，顶"), (it["fire"] or "—"), str(r["n"]),
                     "、".join("%s×%d" % (k, n) for k, n in r["at"].items()), "；".join(r["notes"])])
    wout.sort(key=lambda x: ({"FC": 0, "C": 1, "BL": 2}.get(x[0][:2] if x[0][:2] in ("FC", "BL") else x[0][:1], 3), x[0]))
    return out + wout


if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault("RT_CD", "1")
    for row in schedule_rows():
        print("  ".join(row))
    print("窗", {k: len(v) for k, v in all_wins().items()})
    n = sum(len(v) for v in all_items().values())
    print("共 %d 樘" % n, {k: len(v) for k, v in all_items().items()})
