# -*- coding: utf-8 -*-
"""天车（空中输送小车）示意路线核对：网页/campus-src/overhead_routes.json 对 floors_upper.py 的楼上各层布局。

用法：python -X utf8 模型/check_overhead.py [路线 json，默认现行路线]        有问题时退出码 1
核对：① 取箱点在垂直输送机出箱口上方；② 小车路线都落在画出来的轨道上；③ 放箱点在线头台面上（箱子整个落在台面内、离台面端头不超过 0.6 m）；
④ 轨道离柱子的间隙；⑤ 不穿墙、不进别的房间（无尘车间那层不出无尘车间）；⑥ 除了放箱点附近，不从产线台面上方过。
改了楼上布局（floors_upper.py）或路线后跑一遍。
"""
import json
import math
import os
import sys

import floors_upper as F

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "网页", "campus-src", "overhead_routes.json")
KEY = {"26-2F": "26栋2F", "26-3F": "26栋3F", "28-2F": "28栋2F", "28-3F": "28栋3F"}
HALF = 0.22          # 小车、箱子垂直于行进方向的半宽（箱 0.4、车身 0.42）
TOTE = (0.6, 0.4)    # 箱子沿行进方向 × 垂直方向
COL_HALF = 0.25      # 柱子 0.5 m 见方
MIN_COL = 0.2        # 轨道扫过的范围离柱子至少这么多
SEAT = 0.8           # 线两侧坐人的范围（线边往外）
NEAR = 0.75          # 放箱点附近这么远以内，轨道可以在台面上方
STEP = 0.05


def samples(line):
    """折线上每 STEP 一个点：(x, y, 段方向单位向量)。"""
    out = []
    for a, b in zip(line, line[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / STEP))
        d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9
        u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, u) for i in range(n + 1)]
    return out


def on_seg(p, a, b, eps=0.01):
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9
    t = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / d / d
    if t < -eps / d or t > 1 + eps / d:
        return False
    return math.hypot(a[0] + (b[0] - a[0]) * t - p[0], a[1] + (b[1] - a[1]) * t - p[1]) <= eps


def inside(p, r, grow=0.0):
    return r[0] - grow < p[0] < r[2] + grow and r[1] - grow < p[1] < r[3] + grow


def dist_rect(p, r):
    dx = max(r[0] - p[0], 0, p[0] - r[2])
    dy = max(r[1] - p[1], 0, p[1] - r[3])
    return math.hypot(dx, dy)


def check_floor(k, rt):
    fl = F.FLOORS[KEY[k]]
    bad, info = [], []
    lift = F.VLIFT[k[:2]]
    want = ((lift[0] + lift[2]) / 2, lift[1] - 0.35)
    if k[-2:] not in F.VLIFT_STOPS.get(k[:2], ()):           # 12-02 晚 26栋 垂直输送机拆掉：取箱点是人工接料台（推车从货梯送上来），不核对出箱口
        info.append("取箱点 %s 是人工接料台（这层没有垂直输送机）" % (rt["pick"],))
    elif math.hypot(rt["pick"][0] - want[0], rt["pick"][1] - want[1]) > 0.02:
        bad.append("取箱点 %s 不在垂直输送机出箱口上方 (%.2f, %.2f)" % (rt["pick"], want[0], want[1]))
    segs = [(a, b) for line in rt["rails"] for a, b in zip(line, line[1:])]
    length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs)

    # ② ③ 路线、放箱点
    for st in rt["stations"]:
        if st["path"][0] != rt["pick"] or st["path"][-1] != st["at"]:
            bad.append("%s：路线没有从取箱点开始或没有到放箱点" % st["line"])
        off = [p for p in samples(st["path"]) if not any(on_seg(p, a, b) for a, b in segs)]
        if off:
            bad.append("%s：路线有 %d 个点不在轨道上，例如 (%.2f, %.2f)" % (st["line"], len(off), off[0][0], off[0][1]))
        if st.get("stub"):                                 # 11-30 放箱点在线头外接的接料台上：接料台要接在本线线头上，箱子整个在接料台里
            sb = st["stub"]
            ln = next((l for l in fl["lines"] if l["name"] == st["line"]), None)
            a, b = st["path"][-2], st["path"][-1]
            along_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
            hx, hy = (TOTE[0] / 2, TOTE[1] / 2) if along_x else (TOTE[1] / 2, TOTE[0] / 2)
            if not ln:
                bad.append("%s：图上没有这条线" % st["line"])
                continue
            q = ln["rect"]
            touch = (abs(sb[1] - q[3]) < 0.05 or abs(sb[3] - q[1]) < 0.05) and sb[0] >= q[0] - 0.05 and sb[2] <= q[2] + 0.05                 or (abs(sb[0] - q[2]) < 0.05 or abs(sb[2] - q[0]) < 0.05) and sb[1] >= q[1] - 0.05 and sb[3] <= q[3] + 0.05
            if not touch:
                bad.append("%s：接料台 %s 没有接在线头上 %s" % (st["line"], sb, q))
            if not (sb[0] - 0.02 <= b[0] - hx and b[0] + hx <= sb[2] + 0.02 and sb[1] - 0.02 <= b[1] - hy and b[1] + hy <= sb[3] + 0.02):
                bad.append("%s：箱子伸出接料台 %s" % (st["line"], sb))
            if any(inside(b, l["rect"]) for l in fl["lines"]):
                bad.append("%s：放箱点 %s 落在台面上方（要在接料台上）" % (st["line"], b))
            continue
        ln = next((l for l in fl["lines"] if inside(st["at"], l["rect"])), None)
        if not ln:
            bad.append("%s：放箱点 %s 不在任何产线台面上" % (st["line"], st["at"]))
            continue
        if ln["name"] != st["line"]:
            bad.append("放箱点 %s 写的是 %s，实际落在 %s" % (st["at"], st["line"], ln["name"]))
        q = ln["rect"]
        a, b = st["path"][-2], st["path"][-1]
        along_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
        hx, hy = (TOTE[0] / 2, TOTE[1] / 2) if along_x else (TOTE[1] / 2, TOTE[0] / 2)
        if not (q[0] - 0.02 <= b[0] - hx and b[0] + hx <= q[2] + 0.02 and q[1] - 0.02 <= b[1] - hy and b[1] + hy <= q[3] + 0.02):
            bad.append("%s：箱子 [%.2f–%.2f × %.2f–%.2f] 伸出台面 %s" % (st["line"], b[0] - hx, b[0] + hx, b[1] - hy, b[1] + hy, q))
        ns = (q[3] - q[1]) > (q[2] - q[0])                 # 线是南北向的：看离南北端头多远
        end = min(b[1] - q[1], q[3] - b[1]) if ns else min(b[0] - q[0], q[2] - b[0])
        if end > 0.6:
            bad.append("%s：放箱点离台面端头 %.2f m，不在线头" % (st["line"], end))

    pts = [p for line in rt["rails"] for p in samples(line)]
    # ④ 柱子
    worst = (9e9, None, None)
    crs = F.fl_cols(fl) if fl.get("col_rects") else [[cx - COL_HALF, cy - COL_HALF, cx + COL_HALF, cy + COL_HALF] for cx, cy in F.COLS]
    for cr in crs:                                       # 按实测还原的层：柱子按图上的外包框
        for p in pts:
            d = dist_rect(p, cr) - HALF
            if d < worst[0]:
                worst = (d, ((cr[0] + cr[2]) / 2, (cr[1] + cr[3]) / 2), p)
    info.append("离柱子最近 %.2f m（柱 lx %.1f ly %.2f，轨道点 %.2f, %.2f）" % (worst[0], worst[1][0], worst[1][1], worst[2][0], worst[2][1]))
    if worst[0] < MIN_COL:
        bad.append("轨道离柱子只有 %.2f m（要 ≥ %.1f）" % (worst[0], MIN_COL))

    # ⑤ 墙：砌墙房间和楼梯、货梯、洗手间的外框，扣掉门和整段敞开的边（fl["open"]）；轨道扫过的范围不能碰到
    walled = [r for r in fl["rooms"] if F.room_walled(fl, r)]
    home = [r for r in walled if any(inside(rt["pick"], q, 0.001) for q in r["rects"])]
    gates = [d for r in fl["rooms"] for d in r["doors"]] + [d for c in F.CORES for d in c["doors"]] + fl.get("open", [])
    worst_w = (9e9, None, None)
    if F.cad_walls(fl) is not None:                      # 按实测还原的层：图上的隔墙（门洞已断开），按墙厚算
        home = [r for r in fl["rooms"] if not r.get("parent") and any(inside(rt["pick"], q, 0.001) for q in r["rects"])]
        for h, at, a, b, t, typ in F.cad_walls(fl):
            wall = [a, at - t / 2, b, at + t / 2] if h else [at - t / 2, a, at + t / 2, b]
            for p in pts:
                d = dist_rect(p, wall) - HALF
                if d < worst_w[0]:
                    worst_w = (d, "图上隔墙 %s %.2f" % ("ly" if h else "lx", at), p)
    for name, rects in ([] if F.cad_walls(fl) is not None else [(r["name"], r["rects"]) for r in walled] + [(c["name"], c["rects"]) for c in F.CORES]):
        for h, at, a, b in F.outline(rects):
            cuts = []
            for d in gates:
                dh = abs(d[1] - d[3]) < 0.01
                dat, d0, d1 = (d[1], min(d[0], d[2]), max(d[0], d[2])) if dh else (d[0], min(d[1], d[3]), max(d[1], d[3]))
                if dh == h and abs(dat - at) < 0.06:
                    cuts.append((d0, d1))
            for s0, s1 in F._cut(a, b, cuts):
                wall = [s0, at, s1, at] if h else [at, s0, at, s1]
                for p in pts:
                    d = dist_rect(p, wall) - HALF
                    if d < worst_w[0]:
                        worst_w = (d, name, p)
    info.append("离墙最近 %.2f m（%s，轨道点 %.2f, %.2f）" % (worst_w[0], worst_w[1], worst_w[2][0], worst_w[2][1]))
    if worst_w[0] < 0.1:
        bad.append("轨道碰到「%s」的墙（间隙 %.2f m）：例如 (%.2f, %.2f)" % (worst_w[1], worst_w[0], worst_w[2][0], worst_w[2][1]))
    info.append("所在房间：" + ("、".join(r["name"] for r in home) or "敞开区（没有围墙）"))

    # ⑥ 产线台面上方
    over = {}
    for p in pts:
        for l in fl["lines"]:
            if inside(p, l["rect"]) and min(math.hypot(p[0] - s["at"][0], p[1] - s["at"][1]) for s in rt["stations"]) > NEAR:
                over.setdefault(l["name"], []).append(p)
    for name, ps in over.items():
        bad.append("轨道从「%s」台面上方过（不在放箱点附近）：%d 个点，例如 (%.2f, %.2f)" % (name, len(ps), ps[0][0], ps[0][1]))
    # ⑧ 11-30「轨道小车尽量避开垂直在工位头顶上行驶」：线两侧 SEAT 以内是坐人的地方，小车扫过的范围不进去
    seat = []
    for l in fl["lines"]:
        if l["name"].startswith("包装"):
            continue
        q = l["rect"]
        ns = (q[3] - q[1]) > (q[2] - q[0])
        seat.append((l["name"], [q[0] - SEAT, q[1], q[2] + SEAT, q[3]] if ns else [q[0], q[1] - SEAT, q[2], q[3] + SEAT]))
    tbl = [s_ for s_ in rt["stations"] if s_.get("table")]
    tbl_y = {round(s_["at"][1], 3) for s_ in tbl}
    hit = {}
    for p in pts:
        if any(abs(p[1] - y) < 0.01 for y in tbl_y):          # 台面放箱的线（线头外面被堵）：支线照旧从线头上方过
            continue
        for name, z in seat:
            if dist_rect(p, z) < HALF - 1e-6:
                hit.setdefault(name, p)
    for name, p in hit.items():
        bad.append("小车从「%s」的工位上方过：例如 (%.2f, %.2f)" % (name, p[0], p[1]))
    if not hit and any(s.get("stub") for s in rt["stations"]):
        info.append("小车不经过工位上方" + ("（%s 除外：线头外面被堵，照旧放在线头台面上）" % "、".join(s_["line"] for s_ in tbl) if tbl else ""))
    # ⑨ 12-16「天车好像是必须避开人流的」：轨道不沿通道走，通道只垂直横穿。每段轨道在一块通道里走的长度不超过这块通道的宽 + 0.5 m 算横穿；
    #    沿公共走廊、电梯厅走算错，沿车间里的主通道、横通道走只提示（线头外的横通道本来就要走支线）
    walk_rooms = [r for r in fl["rooms"] if r["kind"] in ("passage", "corridor")] + list(F.corridors(fl))
    public = ("走廊", "电梯厅")
    cross, along = [], []
    for a, b in segs:
        horiz = abs(b[1] - a[1]) < 1e-6
        for r in walk_rooms:
            for q in r["rects"]:
                if horiz and q[1] - 1e-6 <= a[1] <= q[3] + 1e-6:
                    run = min(max(a[0], b[0]), q[2]) - max(min(a[0], b[0]), q[0])
                elif not horiz and q[0] - 1e-6 <= a[0] <= q[2] + 1e-6:
                    run = min(max(a[1], b[1]), q[3]) - max(min(a[1], b[1]), q[1])
                else:
                    continue
                if run <= 0.05:
                    continue
                width = (q[3] - q[1]) if horiz else (q[2] - q[0])
                (cross if run <= width + 0.5 else along).append((r["name"], round(run, 2), a, b))
    for name, run, a, b in along:
        msg = "轨道沿「%s」走 %.1f m（%s → %s），通道只能横穿" % (name, run, a, b)
        if name in public or any(r["name"] == name and r["kind"] == "corridor" for r in walk_rooms):
            bad.append(msg)
        elif run > 3.0:
            info.append("提示：" + msg)
    info.append("横穿通道 %d 处（%s）" % (len(cross), "、".join("%s %.1f m" % (n, w) for n, w, _, _ in cross) or "无"))
    served = {s["line"] for s in rt["stations"]}
    rest = [l["name"] for l in fl["lines"] if l["name"] not in served and not l["name"].startswith("包装")]   # 包装线在包装车间里，包材坐货梯，不走天车
    return bad, info, length, rest


def check_height():
    """⑦ 高度：轨道、小车在二层、三层最低梁底以下（梁下净高取布局数据的 BEAM_CLEAR，2026-11-13 给的），车顶到梁底至少留 0.2 m 装吊挂件，
    吊具收起时箱底离地不低于 2.2 m。数从 overhead.ts 的常量里读。"""
    import re
    ts = open(os.path.join(HERE, "..", "网页", "campus-src", "overhead.ts"), encoding="utf-8").read()
    m = re.search(r"const BEAM_MIN = ([\d.]+), HANG = ([\d.]+);", ts)
    g = re.search(r"const GRIP_UP = RAIL_Y - ([\d.]+), GRIP_GAP = ([\d.]+);", ts)
    if not m or not g:
        return ["overhead.ts 里找不到 BEAM_MIN / HANG / GRIP_UP 这几个常量"], ""
    ns = {"json": json}
    with open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8") as f:
        exec(f.read(), ns)
    bc = ns["WMS"]["BEAM_CLEAR"]
    low = min(bc["F2"], bc["F3"])
    rail = float(m.group(1)) - float(m.group(2))
    top = rail + 0.07                                                   # 小车轮架顶：轨道中心 + 0.02 + 半高 0.05
    tote = rail - float(g.group(1)) - float(g.group(2)) - 0.15          # 吊具收起时的箱底（模型里箱高 0.3）
    bad = []
    if abs(float(m.group(1)) - low) > 1e-6:
        bad.append("overhead.ts 的 BEAM_MIN %.2f 和布局数据里二层、三层较矮的梁下净高 %.2f 不一样" % (float(m.group(1)), low))
    if low - top < 0.2 - 1e-6:
        bad.append("小车顶 %.2f m 离梁底 %.2f m 只有 %.2f m，吊挂件放不下（要 ≥ 0.2）" % (top, low, low - top))
    if tote < 2.2 - 1e-6:
        bad.append("吊具收起时箱底离地 %.2f m，不到 2.2 m" % tote)
    return bad, "轨道中心 %.2f m，车顶离梁底 %.2f m，吊着的箱底离地 %.2f m（梁下净高：二层 %.1f、三层 %.1f m）" % (rail, low - top, tote, bc["F2"], bc["F3"])


def main():
    with open(SRC, encoding="utf-8") as f:
        routes = json.load(f)["floors"]
    fail = False
    bad, info = check_height()
    print("高度：" + info)
    for b in bad:
        print("    × " + b)
    fail = fail or bool(bad)
    for k, rt in routes.items():
        bad, info, length, rest = check_floor(k, rt)
        print("%s：轨道 %.1f m，放箱点 %d 个；%s" % (KEY[k], length, len(rt["stations"]), "；".join(info)))
        if rest:
            print("    没有放箱点的线：" + "、".join(rest))
        for b in bad:
            print("    × " + b)
        fail = fail or bool(bad)
    print("有问题，见上面 ×" if fail else "核对通过")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
