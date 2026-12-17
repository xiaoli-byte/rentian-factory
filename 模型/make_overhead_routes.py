# -*- coding: utf-8 -*-
"""天车（空中输送小车）示意路线：按楼上各层的产线台自动排，写 网页/campus-src/overhead_routes.json。
11-17 楼上各层按装修公司实测布置图还原后重排：只有图上画了产线台的层才有天车；包装台不走天车（包材坐货梯）。

11-30 改排法（「轨道的布置尽量不要影响到天花、空调、灯具」「轨道小车尽量避开垂直在工位头顶上行驶」）：
  · 主干还在主通道（26栋2F 走廊）里，但不再压通道中线，改压在两列灯之间的天花分格线上（吊杆从板缝下来，不在天花板中间开孔）；
  · 支线不再横穿线头，改走线头外面的横通道（线头往外 ≥ 0.6 m），也压分格线、躲开整排灯；
  · 放箱点不在线头台面上，在线头外接的「接料台」（延伸辊道，0.7 m 宽，从线头接到放箱点外 0.3 m）上，小车不从工位头顶过；
  · 线头被别的线堵住的（F.OH_HEAD_SOUTH，线5、线8）线头改在南头，从南边的空地接料；
  · 灯、天花机、空调管位置读 模型/天车装修调整/ceiling_items.json（匠芯天花图、空调图读出来的），
    灯边离轨道中心 ≥ 0.35 m、天花机中心离轨道 ≥ 1.0 m 是硬要求；空调管交叉尽量少；26栋2F 不做吊顶，不压分格线。

12-16 避开人流（用户「天车好像是必须避开人流的」，看过宇钧 1207 轨道图「像他们这个图都是避开人流的」：他们的环线沿墙、沿线头外的横通道走，
主通道 / 走廊只横穿）：
  · 主干不再限定在主通道 / 走廊里，整层都可以放；轨道在通道上方每走 1 m 加 W_WALK，在公共走廊、电梯厅上方加 W_PUBLIC，
    所以放得下就不沿通道走，通道只垂直横穿；
  · 墙（图上隔墙，门洞已断开）是硬要求，无尘车间那层轨道不出无尘车间；
  · 取箱点往南下到哪条横线由代价定（可以直接接到线头外的支线上），不再固定在电梯厅南墙外。
  12-16 用户定这个方案为现行（替换 12-04 的排法）；天花设备、管线改按现行设计（ceiling_items_现行.json，见 CEIL_SRC）。
  灯、天花机、工位的硬要求不变，26栋3F、28栋2F 无尘车间里按硬要求只有主通道放得下主干；用户定「两层都挪」：
  线1/线2 和线3/线4 之间背靠背过道里的灯、天花机可以挪（MOVE_OK），两层主干改走这条过道，主通道只横穿两次。
  26栋2F 主干从公共走廊挪到走廊东边的车间（中），走廊只横穿两次。
取箱点在垂直输送机出箱口上方 → 往南到横线 → 主干。
运行：python -X utf8 模型/make_overhead_routes.py [输出 json，默认写现行路线]，然后跑 check_overhead.py 和 天车装修调整/adjust_current.py 核对
（adjust.py 是对匠芯旧图核的，12-04 那套用）。"""
import io
import json
import math
import os

from shapely.geometry import LineString, box, Point
from shapely.ops import unary_union

import floors_upper as F

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "网页", "campus-src", "overhead_routes.json")
if len(__import__("sys").argv) > 1:              # 12-16 可另写一份（比选方案），不动现行路线：python -X utf8 模型/make_overhead_routes.py <输出 json>
    OUT = __import__("sys").argv[1]
# 12-16 躲的天花设备、管线按「现行设计」取：天车装修调整/export_current_items.py 写的 ceiling_items_现行.json（现行暖施的天花机、净化送风口，现行管综的管线；
# 灯同匠芯）。用户 12-16 定「避开人流」方案为现行，默认就用这份；RT_OH_CEIL 可另指（例如匠芯旧图读的 ceiling_items.json，即 12-04 的排法）。
# 暖施、管综改了以后先跑 export_current_items.py 再跑本脚本。
_CUR = os.path.join(HERE, "天车装修调整", "ceiling_items_现行.json")
CEIL_SRC = os.environ.get("RT_OH_CEIL") or (_CUR if os.path.exists(_CUR) else os.path.join(HERE, "天车装修调整", "ceiling_items.json"))
CEIL = json.load(io.open(CEIL_SRC, encoding="utf-8"))
KEY = {"26栋2F": "26-2F", "26栋3F": "26-3F", "28栋2F": "28-2F", "28栋3F": "28-3F"}
LAMP_CLR, AC_CLR = 0.35, 1.0     # 灯边、天花机中心离轨道中心线的最小距离
SEAT = 0.8                       # 线两侧坐人的范围（线边往外）
SWEEP = 0.22                     # 小车 / 箱子半宽
WALK, WALK_MIN = 0.9, 0.6        # 接料台外端到下一条线 / 房间边留的走人宽度：要 0.9，实在放不下最少 0.6（列进调整清单）
STUB_W, STUB_OUT = 0.7, 0.3      # 接料台宽、放箱点外多伸出的长度
AGV_LANE = F.AGV_LANE            # 12-02 潜伏 AGV 和天车并存：接料台外端到线头区对面（墙、设备、下一条线）至少留 1.6 m 给潜伏车单行过；
AGV_SHORT = 20.0                 #       灯挡着放不下时退回 0.6 m（WALK_MIN），每短 1 m 加这么多代价，并在输出里标出来
W_WALK, W_PUBLIC = 3.0, 6.0      # 12-16 轨道在通道（主通道、横通道）/ 公共走廊、电梯厅上方每走 1 m 的代价
PUBLIC = ("走廊", "电梯厅")       #       公共走廊：连两座楼梯的疏散走道、电梯厅
LINK_DROP = 5.5                  #       取箱点往南最多下这么远接横线
# 12-16 用户定「两层都挪」：无尘车间两层按硬要求只有主通道放得下主干，为了挪出主通道，线1/线2 和线3/线4 之间背靠背过道里的灯、天花机可以挪
# （28栋2F 约 6 盏灯，26栋3F 约 7 盏灯 + 2 台天花机）。框内的灯、天花机不算硬要求，碰到的照样计代价（尽量少挪），挪哪些由 天车装修调整/adjust.py 列出。
MOVE_OK = {"28栋2F": [3.21, 22.0, 6.01, 42.18], "26栋3F": [3.22, 22.0, 6.07, 43.02]}
MOVE_AC = 4.0                    #       框内天花机、待定的天花机离轨道不到 AC_CLR 时每台的代价（比挪一盏灯贵）
MOVE_HEPA = 3.0                  # 12-16 现行净化高效送风口离轨道太近时每个的代价：暖施图上是均布示意，挪一个和挪一盏灯一样算。
#       当硬要求试过：26栋3F 南排支线要让开 ly 22.55 那排送风口，线3/5/7 接料台加长到 2.0–2.2 m、外端到对面只剩 0.9–1.1 m，不如挪那排的 4 个送风口
W_MEP = {"风管": 2.0, "桥架": 2.0, "喷淋干管": 2.0}   # 12-16 现行管综：轨道顺着管线走（在管线正下方，吊杆穿不上去）每 1 m 的代价，其余管线 1.0；横穿每处 0.2
r2 = lambda v: round(v, 3)


def walk_geoms(fl):
    """12-16 本层的通道（passage / corridor 房间和公共走廊）、其中的公共走廊和电梯厅；check_overhead.py 同样用这个"""
    rooms = [r for r in fl["rooms"] if r["kind"] in ("passage", "corridor")] + list(F.corridors(fl))
    walks = unary_union([box(*q) for r in rooms for q in r["rects"]])
    public = unary_union([box(*q) for r in rooms if r["name"] in PUBLIC or r["kind"] == "corridor" for q in r["rects"]])
    return walks, public


def on_grid(v, ph, step=0.6):
    return min(abs(((v - ph) % step)), step - abs(((v - ph) % step))) < 0.01


def cands(lo, hi, grid_ph, step=0.05):
    """lo–hi 之间的候选坐标（0.05 一档，再加上落在其中的分格线）"""
    if lo > hi:
        return []
    n = int((hi - lo) / step + 1e-9)
    out = {r2(lo + i * step) for i in range(n + 1)}
    if grid_ph is not None:
        k0 = math.ceil((lo - grid_ph) / 0.6 - 1e-9)
        v = grid_ph + k0 * 0.6
        while v <= hi + 1e-9:
            out.add(r2(v))
            v += 0.6
    return sorted(out)


def build(name, fl):
    ci = CEIL.get(name, {})
    mv = MOVE_OK.get(name)
    in_mv = lambda x, y: mv is not None and mv[0] <= x <= mv[2] and mv[1] <= y <= mv[3]
    lamps = [box(l["x"] - l["w"] / 2, l["y"] - l["h"] / 2, l["x"] + l["w"] / 2, l["y"] + l["h"] / 2) for l in ci.get("lamps", []) if not in_mv(l["x"], l["y"])]
    lamps_mv = [box(l["x"] - l["w"] / 2, l["y"] - l["h"] / 2, l["x"] + l["w"] / 2, l["y"] + l["h"] / 2) for l in ci.get("lamps", []) if in_mv(l["x"], l["y"])]
    acl = [(a["x"], a["y"], a.get("st", "保留")) if isinstance(a, dict) else (a[0], a[1], "保留") for a in ci.get("ac", [])]
    acs = [Point(x, y) for x, y, st in acl if st == "保留" and not in_mv(x, y)]
    acs_mv = [Point(x, y) for x, y, st in acl if st != "保留" or in_mv(x, y)]   # 12-16 MOVE_OK 框里的、现行暖施里「待定」的（无尘车间定为洁净室后取消）：可以挪
    hepas = [box(h["x"] - h["w"] / 2, h["y"] - h["w"] / 2, h["x"] + h["w"] / 2, h["y"] + h["w"] / 2) for h in ci.get("hepa", [])]   # 12-16 现行净化高效送风口
    meps = []
    for m in ci.get("mep", []):
        g = LineString(m["pts"])
        wt = W_MEP.get(m["kind"], W_MEP.get("风管") if m["kind"].endswith("风管") else 1.0)
        meps.append((g, g.buffer(m["w"] / 2 + 0.1), m["w"], wt))
    pipes = [LineString(p) for p in ci.get("pipes", [])]
    g = ci.get("grid")
    gx, gy = (g["x"], g["y"]) if g else (None, None)
    cols = unary_union([box(*c) for c in F.fl_cols(fl)]) if fl.get("col_rects") else unary_union([box(cx - 0.25, cy - 0.25, cx + 0.25, cy + 0.25) for cx, cy in F.COLS])
    lines = [l for l in fl.get("lines", []) if not l["name"].startswith("包装")]
    seats = unary_union([box(l["rect"][0] - SEAT, l["rect"][1], l["rect"][2] + SEAT, l["rect"][3]) if (l["rect"][3] - l["rect"][1]) > (l["rect"][2] - l["rect"][0])
                         else box(l["rect"][0], l["rect"][1] - SEAT, l["rect"][2], l["rect"][3] + SEAT) for l in lines])
    tables = unary_union([box(*l["rect"]) for l in fl.get("lines", [])])
    lift = F.VLIFT[name[:2]]
    pick = [r2((lift[0] + lift[2]) / 2), r2(lift[1] - 0.35)]
    walks, public = walk_geoms(fl)                       # 12-16 通道、公共走廊 / 电梯厅
    cw = F.cad_walls(fl)                                 # 12-16 图上隔墙（门洞已断开）：硬要求，同 check_overhead ⑤
    walls = unary_union([box(a, at - t / 2, b, at + t / 2) if h else box(at - t / 2, a, at + t / 2, b) for h, at, a, b, t, _ in cw]) if cw else None
    home = next((r for r in fl["rooms"] if not r.get("parent") and r["kind"] == "clean"
                 and any(q[0] <= pick[0] <= q[2] and q[1] <= pick[1] <= q[3] for q in r["rects"])), None)
    home_u = unary_union([box(*q) for q in home["rects"]]).buffer(0.01) if home else None   # 无尘车间那层：轨道不出无尘车间

    def seg_cost(a, b, hard=True, seat_ok=False):
        """一段轨道的代价；碰硬要求返回 None"""
        L = LineString([a, b])
        dl = min((L.distance(x) for x in lamps), default=9)
        da = min((L.distance(x) for x in acs), default=9)
        if hard and (da < AC_CLR - 1e-6 or (ci.get("ceiling", True) and dl < LAMP_CLR - 1e-6)):
            return None
        nh = sum(1 for x in hepas if L.distance(x) < LAMP_CLR - 1e-6)   # 碰到的送风口：挪（现行暖施是均布示意），尽量少碰
        nl = sum(1 for x in lamps + lamps_mv if L.distance(x) < LAMP_CLR - 1e-6)   # 不做吊顶的层（吊装灯）、MOVE_OK 框里的灯：碰到的挪走，尽量少碰
        na = sum(1 for x in acs_mv if L.distance(x) < AC_CLR - 1e-6)
        if hard and ((not seat_ok and L.buffer(SWEEP).intersects(seats)) or L.buffer(SWEEP + 0.2).intersects(cols)):
            return None
        if hard and ((walls is not None and L.buffer(SWEEP + 0.1).intersects(walls)) or (home_u is not None and not home_u.contains(L))):
            return None
        nx = sum(1 for p in pipes if L.crosses(p) or L.intersects(p))
        off = 0.0
        if gx is not None:                                # 有吊顶的层：不压分格线扣分（吊杆要在板中间开孔）
            off = 0.0   # 11-30：吊杆间距取 600 的倍数就能落在龙骨缝里，轨道本身不必压分格线（不再扣分）
        lw, lp = L.intersection(walks).length, L.intersection(public).length   # 12-16 在通道上方走的长度
        mc = 0.0                                          # 12-16 现行管综：顺着管线走按长度计，横穿按处计
        for g, buf, w, wt in meps:
            if L.distance(g) > w / 2 + 0.1:
                continue
            ov = L.intersection(buf)                     # 逐段：一根管线被横穿两次不算顺着走
            for g_ in getattr(ov, "geoms", [ov]):
                mc += wt * g_.length if g_.length > w + 0.7 else 0.2
        return nx * 1.0 + off + 3.0 * nl + MOVE_AC * na - 0.5 * min(max(dl - LAMP_CLR, 0), 0.3) + W_WALK * lw + (W_PUBLIC - W_WALK) * lp + mc + MOVE_HEPA * nh

    agv = F.agv_heads(fl)                                # 12-02 潜伏 AGV 线头区（到对面障碍的进深）
    # 主干 x：12-16 起整层都可以放（此前限定在主通道 / 26栋2F 走廊里），靠 seg_cost 里的通道代价让它躲开通道
    xs = cands(0.2 + SWEEP, 26.8 - SWEEP, gx)
    south = F.OH_HEAD_SOUTH.get(name, ())

    # 每条线：线头、接料方向、可放支线的范围
    info = []
    for l in lines:
        q = l["rect"]
        ns = (q[3] - q[1]) > (q[2] - q[0])
        if ns:
            cx = r2((q[0] + q[2]) / 2)
            d = -1 if l["name"] in south else 1
            head = q[1] if d < 0 else q[3]
            # 线头外面能走支线的范围：到下一条线（同一列）或房间边为止
            room = next((r for r in fl["rooms"] if not r.get("parent") and any(rr[0] - 0.01 <= cx <= rr[2] + 0.01 and rr[1] - 0.01 <= head <= rr[3] + 0.01 for rr in r["rects"]) and r["kind"] in ("clean", "work")), None)
            lim = [rr for rr in (room["rects"] if room else []) if rr[0] - 0.01 <= cx <= rr[2] + 0.01]
            # 12-04 房间北边只是地面划线（没有墙，比如 26栋2F 车间（中）对治具房前过道）就不算边界，按线头区对面真正挡住的东西（agv_heads）量
            walled_n = lambda y: any(w[0] and abs(w[1] - y) < 0.12 and w[2] - 0.01 <= cx <= w[3] + 0.01 for w in fl.get("walls", []))
            if d > 0:
                stop = min([o["rect"][1] for o in lines if o is not l and o["rect"][0] < q[2] and o["rect"][2] > q[0] and o["rect"][1] >= q[3] - 0.01]
                           + [max(rr[3] for rr in lim) if lim and walled_n(max(rr[3] for rr in lim)) else head + 3 if not lim else 99]
                           + [head + h["depth"] for h in agv if h["line"] == l["name"]])   # 12-02 线头区对面真正挡住的东西（墙、设备、暂放区）
                lo, hi = head + SWEEP + 0.13, stop - STUB_OUT - WALK_MIN
            else:
                stop = max([o["rect"][3] for o in lines if o is not l and o["rect"][0] < q[2] and o["rect"][2] > q[0] and o["rect"][3] <= q[1] + 0.01]
                           + [min(rr[1] for rr in lim) if lim else head - 3])
                lo, hi = stop + STUB_OUT + WALK_MIN, head - SWEEP - 0.13
            table = lo > hi                                # 线头外面放不下接料台（被别的线堵住）：照旧放在线头台面上，支线从线头上方过
            if table:
                lo, hi = (head - 0.55, head - 0.2) if d > 0 else (head + 0.2, head + 0.55)
            hi_old = hi
            if not table:                                  # 12-02 给潜伏 AGV 留单行道：hi 收到 stop − 0.3 − 1.6（d < 0 的线头在南，lo 往北收）
                if d > 0:
                    hi = max(lo, min(hi, stop - STUB_OUT - AGV_LANE))
                else:
                    lo = min(hi, max(lo, stop + STUB_OUT + AGV_LANE))
            info.append(dict(l=l, ns=True, cx=cx, head=head, d=d, lo=lo, hi=hi, hi_old=hi_old, stop=stop, table=table))
        else:
            yb = r2((q[1] + q[3]) / 2)
            info.append(dict(l=l, ns=False, yb=yb, q=q))

    # 12-16 主干至少要从最南那组支线能放的最北处跨到最北那组能放的最南处：这一段放不下的 x 先排除（整层候选太多）
    ns_info = [i for i in info if i["ns"]]
    core = (min(i["hi"] for i in ns_info), max(i["lo"] for i in ns_info)) if ns_info else None
    any_table = any(i["table"] for i in ns_info)
    best = None
    for ax in xs:
        if core and core[0] < core[1] and seg_cost((ax, core[0]), (ax, core[1]), seat_ok=any_table) is None:
            continue
        # 分组：同一侧、同一接料方向、范围有交集的线合用一条支线
        groups = []
        for it in [i for i in info if i["ns"]]:
            side = "W" if it["cx"] < ax else "E"
            for gp in groups:
                if gp["side"] == side and gp["d"] == it["d"] and gp["table"] == it["table"] and max(gp["lo"], it["lo"]) <= min(gp["hi"], it["hi"]):
                    gp["items"].append(it)
                    gp["lo"], gp["hi"] = max(gp["lo"], it["lo"]), min(gp["hi"], it["hi"])
                    gp["hi_old"] = min(gp["hi_old"], it["hi_old"])
                    break
            else:
                groups.append(dict(side=side, d=it["d"], lo=it["lo"], hi=it["hi"], hi_old=it["hi_old"], items=[it], table=it["table"]))
        total, plan, ok = 0.0, [], True
        for gp in groups:
            far = min(i["cx"] for i in gp["items"]) if gp["side"] == "W" else max(i["cx"] for i in gp["items"])
            opts = []
            for rng in ((gp["lo"], gp["hi"]), (gp["lo"], gp["hi_old"])):   # 12-02 先在给 AGV 留够 1.6 m 的范围里找，找不到再放宽
                for y in cands(rng[0], rng[1], gy):
                    c = seg_cost((ax, y), (far, y), seat_ok=gp["table"])
                    if c is None:
                        continue
                    stub = sum(abs(y - i["head"]) for i in gp["items"])          # 接料台越短越好；台面放箱的越靠线头越好
                    walk = WALK if gp["table"] else min(abs(i["stop"] - (y + STUB_OUT * i["d"])) for i in gp["items"])
                    opts.append((c + 1.0 * stub + 4.0 * max(WALK - walk, 0) + (0 if gp["table"] else AGV_SHORT * max(AGV_LANE - walk, 0)), y))
                if opts:
                    break
            if not opts:
                ok = False
                break
            c, y = min(opts)
            total += c
            plan.append((gp, y, far))
        if not ok:
            continue
        # 东西向的线（26栋2F 线5）：沿线中线从主干拉到线头外 0.6 m
        ew = []
        for it in [i for i in info if not i["ns"]]:
            q = it["q"]
            hx = q[0] if abs(q[0] - ax) < abs(q[2] - ax) else q[2]
            sx = r2(hx - 0.6) if hx > ax else r2(hx + 0.6)
            c = seg_cost((ax, it["yb"]), (sx, it["yb"]), hard=False)
            ew.append((it, sx, hx))
            total += c
        # 取箱点 → 往南到横线 → 主干。12-16 横线位置由代价定：可以就是线头外的支线（共用一段），此前固定在电梯厅南墙外 0.45–1.25 m、26栋2F 直接往东进走廊
        ys = [y for _, y, _ in plan]
        link_ys = sorted({y for y in ys + [it["yb"] for it, _, _ in ew] if pick[1] - LINK_DROP - 1e-6 <= y <= pick[1] + 1e-6}
                         | set(cands(r2(pick[1] - LINK_DROP), pick[1], gy)))
        brs = [(y, min(far, ax), max(far, ax)) for _, y, far in plan] + [(it["yb"], min(sx, ax), max(sx, ax)) for it, sx, _ in ew]
        lx0, lx1 = min(pick[0], ax), max(pick[0], ax)
        yopts = []
        for hard1 in (True, False):                      # 取箱点往下那一段先按硬要求找，找不到再放宽（同此前，灯碰到的列进调整清单）
            for y in link_ys:
                if any(1e-6 < abs(y - by) < 1.0 and min(lx1, b1) - max(lx0, b0) > 0.05 for by, b0, b1 in brs):
                    continue                             # 横线和支线并排又挨得近：要么共用一根，要么离开 1 m
                shared = any(abs(y - by) < 1e-6 and b0 - 1e-6 <= lx0 and lx1 <= b1 + 1e-6 for by, b0, b1 in brs)
                c1 = 0.0 if abs(y - pick[1]) < 1e-6 else seg_cost(tuple(pick), (pick[0], y), hard=hard1)
                if c1 is None:
                    continue
                c2 = 0.0 if (abs(ax - pick[0]) < 1e-6 or shared) else seg_cost((pick[0], y), (ax, y))   # 共用支线那段不再算一遍
                if c2 is None:
                    continue
                yopts.append((c1 + c2, y))
            if yopts:
                break
        if not yopts:
            continue
        c, yc = min(yopts)
        total += c
        ylo = min(ys + [it["yb"] for it, _, _ in ew] + [yc])
        yhi = max(ys + [it["yb"] for it, _, _ in ew] + [yc])
        cs = seg_cost((ax, ylo), (ax, yhi), seat_ok=any(gp["table"] for gp, _, _ in plan))
        if cs is None:
            continue
        total += cs - 1.0 * min(max(LineString([(ax, ylo), (ax, yhi)]).distance(seats) - SWEEP, 0), 0.4)   # 12-16 主干离两边座位越远越好（背靠背过道里居中）
        if best is None or total < best[0]:
            best = (total, ax, yc, plan, ew, ylo, yhi)
    assert best, name + "：找不到能同时躲开灯、天花机、工位的主干位置"
    _, ax, yc, plan, ew, ylo, yhi = best
    head = [pick, [pick[0], yc], [ax, yc]]
    head = [p for i, p in enumerate(head) if i == 0 or p != head[i - 1]]
    # 12-16 横线和某条支线共用（取箱点下来直接接在支线上）：轨道只画一根，取箱点往下那段单独一根；这条支线上的放箱点直接从横线走过去，不绕主干
    shared_y = any(abs(y - yc) < 1e-6 and min(far, ax) - 1e-6 <= min(pick[0], ax) and max(pick[0], ax) <= max(far, ax) + 1e-6 for _, y, far in plan)
    head_rail = head[:2] if shared_y else head
    rails = ([head_rail] if len(head_rail) > 1 else []) + ([[[ax, yhi], [ax, ylo]]] if yhi > ylo else [])

    def route(y, at):
        pth = [pick, [pick[0], yc], at] if shared_y and abs(y - yc) < 1e-6 else [pick] + head[1:] + [[ax, y], at]
        return [p for i, p in enumerate(pth) if i == 0 or p != pth[i - 1]]
    stations = []
    for gp, y, far in plan:
        rails.append([[ax, y], [far, y]])
        for it in gp["items"]:
            q = it["l"]["rect"]
            at = [it["cx"], y]
            stub = [r2(it["cx"] - STUB_W / 2), r2(min(it["head"], y + STUB_OUT * it["d"])), r2(it["cx"] + STUB_W / 2), r2(max(it["head"], y + STUB_OUT * it["d"]))]
            path = route(y, at)
            if gp["table"]:
                stations.append(dict(line=it["l"]["name"], at=at, head="S" if it["d"] < 0 else "N", path=path, table=True))
            else:
                stations.append(dict(line=it["l"]["name"], at=at, stub=stub, head="S" if it["d"] < 0 else "N", path=path,
                                     walk=r2(abs(it["stop"] - (y + STUB_OUT * it["d"]))),
                                     agv_ok=abs(it["stop"] - (y + STUB_OUT * it["d"])) >= AGV_LANE - 0.005))
    for it, sx, hx in ew:
        y = it["yb"]
        rails.append([[ax, y], [sx, y]])
        stub = [r2(min(hx, sx - STUB_OUT if sx < hx else sx + STUB_OUT)), r2(y - STUB_W / 2), r2(max(hx, sx - STUB_OUT if sx < hx else sx + STUB_OUT)), r2(y + STUB_W / 2)]
        path = route(y, [sx, y])
        stations.append(dict(line=it["l"]["name"], at=[sx, y], stub=stub, head="W" if hx < sx + 1 else "E", path=path))
    # 主干上、取箱横线上没有分叉点的地方，路线还是落在轨道上（主干是一整段）
    stations.sort(key=lambda s: (-s["at"][1], s["at"][0]))
    return dict(pick=pick, label=[ax, r2((ylo + yhi) / 2)], rails=rails, stations=stations, spine_x=ax)


old = json.load(io.open(OUT if os.path.exists(OUT) else os.path.join(HERE, "..", "网页", "campus-src", "overhead_routes.json"), encoding="utf-8"))
floors = {}
for name, fl in F.FLOORS.items():
    lines = [l for l in fl.get("lines", []) if not l["name"].startswith("包装")]
    if not lines or name[-2:] not in F.VLIFT_STOPS.get(name[:2], ()):   # 11-28：28栋3F 有试产线但输送机不停 3F（不设天车）
        continue
    floors[KEY[name]] = build(name, fl)
data = {"_说明": "天车（空中输送小车）示意路线，楼内局部坐标（lx 从西墙外皮往东、ly 从南墙外皮往北，m）。模型/make_overhead_routes.py 生成："
                "取箱点在垂直输送机出箱口上方；11-30 起主干压在两列灯之间的天花分格线上，支线走线头外面的横通道，放箱点在线头外接的接料台（stub）上，"
                "小车不从工位头顶过；灯、天花机、空调管读 模型/天车装修调整/ceiling_items.json 避让；12-02 起和潜伏 AGV 并存，接料台外端到线头区对面留 ≥ 1.6 m 给 AGV 过；"
                "12-16 起避开人流：主干能不沿主通道 / 走廊走就不沿着走，通道只垂直横穿。改了 floors_upper.py 以后重跑本脚本和 check_overhead.py。",
        "ceil_src": os.path.basename(CEIL_SRC),           # 12-16 躲的天花设备、管线取自哪份（ceiling_items.json = 匠芯旧图；ceiling_items_现行.json = 现行设计）
        "floors": floors}
io.open(OUT + ".tmp", "w", encoding="utf-8", newline="\n").write(json.dumps(data, ensure_ascii=False, indent=1))
os.replace(OUT + ".tmp", OUT)
INV = {v: k for k, v in KEY.items()}
for k, v in floors.items():
    wk, pb = walk_geoms(F.FLOORS[INV[k]])
    rl = unary_union([LineString(r) for r in v["rails"]])
    print(k, "主干 lx", v["spine_x"], "轨道", round(rl.length, 1), "m；在通道上方 %.1f m，其中公共走廊 / 电梯厅 %.1f m" % (rl.intersection(wk).length, rl.intersection(pb).length))
    ci = CEIL.get(INV[k], {})                          # 12-16 离轨道太近、要挪的天花机（带现行暖施的状态）
    near = [(a.get("no", ""), a["x"], a["y"], a.get("st", "保留"), round(rl.distance(Point(a["x"], a["y"])), 2)) for a in ci.get("ac", []) if isinstance(a, dict) and rl.distance(Point(a["x"], a["y"])) < AC_CLR]
    if near:
        print("    离轨道不到 %.1f m 的天花机：%s" % (AC_CLR, near))
    for r in v["rails"]:
        print("   ", r)
    for s in v["stations"]:
        print("   ", s["line"], s["head"], s["at"], "接料台 %s" % s["stub"] if s.get("stub") else "放在线头台面上",
              "" if s.get("walk") is None else "外端到对面 %.2f m%s" % (s["walk"], "" if s.get("agv_ok") else "（不够 AGV 单行 1.6 m）"))
print("saved", OUT, "（原来：%s）" % {k: len(v["stations"]) for k, v in old["floors"].items()})
