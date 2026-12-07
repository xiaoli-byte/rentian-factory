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
取箱点在垂直输送机出箱口上方 → 往南（26栋2F 往东）到横线 → 主干。
运行：python -X utf8 模型/make_overhead_routes.py，然后跑 check_overhead.py 和 天车装修调整/adjust.py 核对。"""
import io
import json
import math
import os

from shapely.geometry import LineString, box, Point
from shapely.ops import unary_union

import floors_upper as F

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "网页", "campus-src", "overhead_routes.json")
CEIL = json.load(io.open(os.path.join(HERE, "天车装修调整", "ceiling_items.json"), encoding="utf-8"))
KEY = {"26栋2F": "26-2F", "26栋3F": "26-3F", "28栋2F": "28-2F", "28栋3F": "28-3F"}
LAMP_CLR, AC_CLR = 0.35, 1.0     # 灯边、天花机中心离轨道中心线的最小距离
SEAT = 0.8                       # 线两侧坐人的范围（线边往外）
SWEEP = 0.22                     # 小车 / 箱子半宽
WALK, WALK_MIN = 0.9, 0.6        # 接料台外端到下一条线 / 房间边留的走人宽度：要 0.9，实在放不下最少 0.6（列进调整清单）
STUB_W, STUB_OUT = 0.7, 0.3      # 接料台宽、放箱点外多伸出的长度
AGV_LANE = F.AGV_LANE            # 12-02 潜伏 AGV 和天车并存：接料台外端到线头区对面（墙、设备、下一条线）至少留 1.6 m 给潜伏车单行过；
AGV_SHORT = 20.0                 #       灯挡着放不下时退回 0.6 m（WALK_MIN），每短 1 m 加这么多代价，并在输出里标出来
r2 = lambda v: round(v, 3)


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
    lamps = [box(l["x"] - l["w"] / 2, l["y"] - l["h"] / 2, l["x"] + l["w"] / 2, l["y"] + l["h"] / 2) for l in ci.get("lamps", [])]
    acs = [Point(*a) for a in ci.get("ac", [])]
    pipes = [LineString(p) for p in ci.get("pipes", [])]
    g = ci.get("grid")
    gx, gy = (g["x"], g["y"]) if g else (None, None)
    cols = unary_union([box(*c) for c in F.fl_cols(fl)]) if fl.get("col_rects") else unary_union([box(cx - 0.25, cy - 0.25, cx + 0.25, cy + 0.25) for cx, cy in F.COLS])
    lines = [l for l in fl.get("lines", []) if not l["name"].startswith("包装")]
    seats = unary_union([box(l["rect"][0] - SEAT, l["rect"][1], l["rect"][2] + SEAT, l["rect"][3]) if (l["rect"][3] - l["rect"][1]) > (l["rect"][2] - l["rect"][0])
                         else box(l["rect"][0], l["rect"][1] - SEAT, l["rect"][2], l["rect"][3] + SEAT) for l in lines])
    tables = unary_union([box(*l["rect"]) for l in fl.get("lines", [])])

    def seg_cost(a, b, hard=True, seat_ok=False):
        """一段轨道的代价；碰硬要求返回 None"""
        L = LineString([a, b])
        dl = min((L.distance(x) for x in lamps), default=9)
        da = min((L.distance(x) for x in acs), default=9)
        if hard and (da < AC_CLR - 1e-6 or (ci.get("ceiling", True) and dl < LAMP_CLR - 1e-6)):
            return None
        nl = sum(1 for x in lamps if L.distance(x) < LAMP_CLR - 1e-6)        # 不做吊顶的层（吊装灯）：碰到的灯挪走，尽量少碰
        if hard and ((not seat_ok and L.buffer(SWEEP).intersects(seats)) or L.buffer(SWEEP + 0.2).intersects(cols)):
            return None
        nx = sum(1 for p in pipes if L.crosses(p) or L.intersects(p))
        horiz = abs(b[1] - a[1]) < 1e-6
        off = 0.0
        if gx is not None:                                # 有吊顶的层：不压分格线扣分（吊杆要在板中间开孔）
            off = 0.0   # 11-30：吊杆间距取 600 的倍数就能落在龙骨缝里，轨道本身不必压分格线（不再扣分）
        return nx * 1.0 + off + 3.0 * nl - 0.5 * min(max(dl - LAMP_CLR, 0), 0.3)

    agv = F.agv_heads(fl)                                # 12-02 潜伏 AGV 线头区（到对面障碍的进深）
    lift = F.VLIFT[name[:2]]
    pick = [r2((lift[0] + lift[2]) / 2), r2(lift[1] - 0.35)]
    aisle_room = next((r for r in fl["rooms"] if r["name"] == "主通道"), None)
    if aisle_room:
        aisle = aisle_room["rects"][0]
        hall = next(r for r in fl["rooms"] if r["name"] == "电梯厅")["rects"][0]
        head_lo, head_hi = hall[1] - 1.25, hall[1] - 0.45                 # 取箱后往南拐的横线：电梯厅南墙以南
        link_dir = "y"
    else:                                                # 26栋2F：主干走走廊（北段），取箱后直接往东进走廊
        aisle = next(q for q in next(r for r in fl["rooms"] if r["name"] == "走廊")["rects"] if q[1] <= pick[1] <= q[3])
        head_lo = head_hi = pick[1]
        link_dir = "x"
    # 主干 x：主通道里、压分格线、离柱子够远
    xs = cands(aisle[0] + SWEEP + 0.05, aisle[2] - SWEEP - 0.05, gx)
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

    best = None
    for ax in xs:
        if LineString([(ax, aisle[1]), (ax, aisle[3])]).buffer(SWEEP + 0.2).intersects(cols):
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
        # 取箱点 → 主干的横线
        ys = [y for _, y, _ in plan]
        heads = [y for y in ys if head_lo - 1e-6 <= y <= head_hi + 1e-6] if link_dir == "y" else []
        if link_dir == "y":
            yopts = []
            for y in (heads or cands(head_lo, head_hi, gy)):
                c1 = seg_cost(tuple(pick), (pick[0], y), hard=False)
                c2 = seg_cost((pick[0], y), (ax, y))
                if c2 is None:
                    continue
                yopts.append((c1 + c2, y))
            if not yopts:
                continue
            c, yc = min(yopts)
        else:
            yc = pick[1]
            c = seg_cost(tuple(pick), (ax, yc), hard=False)
        total += c
        ylo = min(ys + [it["yb"] for it, _, _ in ew] + [yc])
        yhi = max(ys + [it["yb"] for it, _, _ in ew] + [yc])
        cs = seg_cost((ax, ylo), (ax, yhi), seat_ok=any(gp["table"] for gp, _, _ in plan))
        if cs is None:
            continue
        total += cs
        if best is None or total < best[0]:
            best = (total, ax, yc, plan, ew, ylo, yhi)
    assert best, name + "：找不到能同时躲开灯、天花机、工位的主干位置"
    _, ax, yc, plan, ew, ylo, yhi = best
    head = [pick, [pick[0], yc], [ax, yc]] if link_dir == "y" else [pick, [ax, yc]]
    head = [p for i, p in enumerate(head) if i == 0 or p != head[i - 1]]
    rails = [head, [[ax, yhi], [ax, ylo]]] if yhi > ylo else [head]
    stations = []
    for gp, y, far in plan:
        rails.append([[ax, y], [far, y]])
        for it in gp["items"]:
            q = it["l"]["rect"]
            at = [it["cx"], y]
            stub = [r2(it["cx"] - STUB_W / 2), r2(min(it["head"], y + STUB_OUT * it["d"])), r2(it["cx"] + STUB_W / 2), r2(max(it["head"], y + STUB_OUT * it["d"]))]
            path = [pick] + head[1:] + [[ax, y], at]
            path = [p for i, p in enumerate(path) if i == 0 or p != path[i - 1]]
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
        path = [pick] + head[1:] + [[ax, y], [sx, y]]
        path = [p for i, p in enumerate(path) if i == 0 or p != path[i - 1]]
        stations.append(dict(line=it["l"]["name"], at=[sx, y], stub=stub, head="W" if hx < sx + 1 else "E", path=path))
    # 主干上、取箱横线上没有分叉点的地方，路线还是落在轨道上（主干是一整段）
    stations.sort(key=lambda s: (-s["at"][1], s["at"][0]))
    return dict(pick=pick, label=[ax, r2((ylo + yhi) / 2)], rails=rails, stations=stations, spine_x=ax)


old = json.load(io.open(OUT, encoding="utf-8"))
floors = {}
for name, fl in F.FLOORS.items():
    lines = [l for l in fl.get("lines", []) if not l["name"].startswith("包装")]
    if not lines or name[-2:] not in F.VLIFT_STOPS.get(name[:2], ()):   # 11-28：28栋3F 有试产线但输送机不停 3F（不设天车）
        continue
    floors[KEY[name]] = build(name, fl)
data = {"_说明": "天车（空中输送小车）示意路线，楼内局部坐标（lx 从西墙外皮往东、ly 从南墙外皮往北，m）。模型/make_overhead_routes.py 生成："
                "取箱点在垂直输送机出箱口上方；11-30 起主干压在两列灯之间的天花分格线上，支线走线头外面的横通道，放箱点在线头外接的接料台（stub）上，"
                "小车不从工位头顶过；灯、天花机、空调管读 模型/天车装修调整/ceiling_items.json 避让；12-02 起和潜伏 AGV 并存，接料台外端到线头区对面留 ≥ 1.6 m 给 AGV 过。改了 floors_upper.py 以后重跑本脚本和 check_overhead.py。",
        "floors": floors}
io.open(OUT + ".tmp", "w", encoding="utf-8", newline="\n").write(json.dumps(data, ensure_ascii=False, indent=1))
os.replace(OUT + ".tmp", OUT)
for k, v in floors.items():
    print(k, "主干 lx", v["spine_x"], "轨道", round(sum(math.dist(a, b) for r in v["rails"] for a, b in zip(r, r[1:])), 1), "m")
    for r in v["rails"]:
        print("   ", r)
    for s in v["stations"]:
        print("   ", s["line"], s["head"], s["at"], "接料台 %s" % s["stub"] if s.get("stub") else "放在线头台面上",
              "" if s.get("walk") is None else "外端到对面 %.2f m%s" % (s["walk"], "" if s.get("agv_ok") else "（不够 AGV 单行 1.6 m）"))
print("saved", OUT, "（原来：%s）" % {k: len(v["stations"]) for k, v in old["floors"].items()})
