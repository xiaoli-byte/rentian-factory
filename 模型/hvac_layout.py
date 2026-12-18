# -*- coding: utf-8 -*-
"""空调通风施工图的布置和路由（楼内坐标 m）：外墙窗洞、风管尺寸、新风系统、排风路由、净化送回风管、舒适性空调的系统编号和冷凝水。

2026-12-15 用户看完第一版暖施：「室外机位置、风管路由、新风口和排风口你也必须画啊……设计公司匠芯没画不代表不需要啊，施工队施工都是要这些的」。
第一版把这些都推给了「暖通设计」，不对。这个模块把它们按现行布局排出来，make_hvac_system.py 画图、出表。

数从哪来：
  · 外墙窗洞：装修公司实测原始平面（make_cad_dxf.SRC）。26栋 的窗是墙柱图层里颜色 12 的线，28栋 的窗在「01-原建筑门窗」图层；窗高 CH、窗台高 LD 取图上的标注。
    结果存 hvac_windows.json（原图不变就不用重读）。
  · 室内机、室外机、冷媒管：匠芯 11-30 空调布置图（hvac_jx_1130.json，由 hvac_jx_extract.py 从 PDF 里读出来）。
  · 人数：产线座位（power_lines，0.8 m 一个）、办公工位（模型里的工位块）、车缝 / 裁切按设备台数、包装台按两侧每 1.2 m 一人；都是估的，待生产确认。
  · 新风机、排风机、净化机组放哪、风管怎么走：本模块 FA / 排风的 wall / CLEAN_DUCT（我按房间位置和外墙窗洞排的，是方案，不是计算书）。
  · 风速、风管规格、进排风口间距：规范取值由 make_hvac_system.STD 传进来（V）。
风管走向按吊顶内直线排，没有核梁位和其他管线；图上都注明要现场核。
"""
import json
import math
import os
import sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
WIN_JSON = os.path.join(HERE, "hvac_windows.json")
JX_JSON = os.path.join(HERE, "hvac_jx_1130.json")
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]


# ============================================================================================ 外墙窗洞
def windows():
    """{楼层: {"W"/"E"/"S"/"N": [[s0, s1], …], "ch": 窗高 mm, "ld": 窗台高 mm}}；W / E 墙的 s 是 ly，S / N 墙的 s 是 lx"""
    if os.path.exists(WIN_JSON):
        return json.load(open(WIN_JSON, encoding="utf-8"))
    import re
    from collections import Counter
    os.environ["RT_CD"] = "1"
    import ezdxf
    import make_cad_dxf as M
    src = ezdxf.readfile(M.SRC)
    picked = defaultdict(list)
    for e in src.modelspace():
        if e.dxf.layer not in M.KEEP:
            continue
        p = M.anchor(e)
        if p is None:
            continue
        for k, bx in M.SHEET_BOX.items():
            if bx[0] <= p[0] <= bx[2] and bx[1] <= p[1] <= bx[3]:
                picked[k].append(e)
                break
    out = OrderedDict()
    for key in ORDER:
        ents = picked[key]
        xr, yb = M.Sheet._frame_of(ents)
        s = M.floor_data(key)["shell"]
        Wd, D = s["W"], s["D"]
        spans = defaultdict(set)
        for e in ents:
            if e.dxftype() not in ("LINE", "LWPOLYLINE"):
                continue
            is_win = e.dxf.layer == "01-原建筑门窗" or (e.dxf.layer == "01-原建筑墙、柱" and e.dxf.get("color", 256) == 12)
            if not is_win:
                continue
            pts = [e.dxf.start, e.dxf.end] if e.dxftype() == "LINE" else list(e.get_points("xy"))
            loc = [((p[1] - yb) / 1000.0, (xr - p[0]) / 1000.0) for p in pts]
            for a, b in zip(loc, loc[1:]):
                if math.dist(a, b) < 1.0:
                    continue
                if max(a[0], b[0]) < 0.4:
                    spans["W"].add((round(float(min(a[1], b[1])), 2), round(float(max(a[1], b[1])), 2)))
                elif min(a[0], b[0]) > Wd - 0.4:
                    spans["E"].add((round(float(min(a[1], b[1])), 2), round(float(max(a[1], b[1])), 2)))
                elif max(a[1], b[1]) < 0.4:
                    spans["S"].add((round(float(min(a[0], b[0])), 2), round(float(max(a[0], b[0])), 2)))
                elif min(a[1], b[1]) > D - 0.4:
                    spans["N"].add((round(float(min(a[0], b[0])), 2), round(float(max(a[0], b[0])), 2)))
        ch, ld = Counter(), Counter()
        for e in ents:
            if e.dxftype() not in ("TEXT", "MTEXT"):
                continue
            t = e.dxf.text if e.dxftype() == "TEXT" else e.text
            m1, m2 = re.search(r"CH[:：]\s*(\d+)", t), re.search(r"LD[:：]\s*(\d+)", t)
            if m1:
                ch[int(m1.group(1))] += 1
            if m2:
                ld[int(m2.group(1))] += 1
        rec = OrderedDict((w, sorted([list(v) for v in spans[w]])) for w in "WESN")
        rec["ch"] = ch.most_common(1)[0][0] if ch else None
        rec["ld"] = ld.most_common(1)[0][0] if ld else None
        out[key] = rec
    json.dump(out, open(WIN_JSON + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(WIN_JSON + ".tmp", WIN_JSON)
    return out


def wall_xy(shell, wall, s, off=0.0):
    """外墙上的点：wall = W / E / S / N，s = 沿墙的位置，off = 往楼外偏多少 m"""
    Wd, D = shell["W"], shell["D"]
    return {"W": (-off, s), "E": (Wd + off, s), "S": (s, -off), "N": (s, D + off)}[wall]


def snap_window(win, wall, s, w_need=0.8):
    """离 s 最近、够宽的窗洞 → (窗洞中心, [s0, s1])；这面墙没有窗就返回 (s, None)"""
    best = None
    for a, b in win.get(wall) or []:
        if b - a < w_need + 0.2:
            continue
        c = min(max(s, a + w_need / 2 + 0.1), b - w_need / 2 - 0.1)
        if best is None or abs(c - s) < abs(best[0] - s):
            best = (c, [a, b])
    return best or (s, None)


# ============================================================================================ 风管尺寸
RECT = [120, 160, 200, 250, 320, 400, 500, 630, 800, 1000, 1250, 1600, 2000]       # 矩形风管边长系列（mm）


def duct_size(q, v, hmax=400, ratio=4.0):
    """风量 q（m3/h）、风速上限 v（m/s）→ (宽, 高) mm：高不超过 hmax，宽高比不超过 ratio，取面积最小的；实在放不下就放宽宽高比"""
    need = q / 3600.0 / v
    best = None
    for h in RECT:
        if h > hmax:
            break
        for w in RECT:
            if w < h or w * h / 1e6 < need or w / float(h) > ratio:
                continue
            if best is None or w * h < best[0] * best[1] or (w * h == best[0] * best[1] and w < best[0]):
                best = (w, h)
            break
    if best is None:
        h = max(x for x in RECT if x <= hmax)
        w = next((x for x in RECT if x * h / 1e6 >= need), RECT[-1])
        best = (w, h)
    return best


def duct_v(q, size):
    return q / 3600.0 / (size[0] * size[1] / 1e6)


def louver_size(q, v, free=0.5, hmax=630):
    """百叶：风量 q、迎面风速 v、有效面积系数 free → (宽, 高) mm"""
    need = q / 3600.0 / v / free
    return duct_size(need * 3600.0, 1.0, hmax=hmax, ratio=6.0)


def poly_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def along(pts, d):
    """折线上离起点 d 处的点"""
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if d <= L or (a, b) == (pts[-2], pts[-1]):
            t = 0.0 if L == 0 else min(1.0, d / L)
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        d -= L
    return pts[-1]


def in_rects(p, rects, pad=0.0):
    return any(q[0] - pad <= p[0] <= q[2] + pad and q[1] - pad <= p[1] <= q[3] + pad for q in rects)


# ============================================================================================ 人数（算新风用）
SEW = ("平车", "高车", "长臂车", "人字车", "高周波", "花样机", "绣花机", "摇臂裁切", "四柱液压机", "切布台", "激光机")


def people(fds):
    """{楼层: {房间: (人数, 依据)}}：只算砌墙围起来的房间"""
    import power_lines as PLN
    out = OrderedDict()
    for key in ORDER:
        fd = fds[key]
        rooms = [r for r in fd["rooms"] if r.get("walled") and "隔墙" not in r["name"]]

        def room_at(x, y):
            best = None
            for r in rooms:
                if in_rects((x, y), r["rects"]):
                    a = sum((q[2] - q[0]) * (q[3] - q[1]) for q in r["rects"])
                    if best is None or a < best[0]:
                        best = (a, r["name"])
            return best[1] if best else None
        res = OrderedDict()
        g = PLN.line_groups(fd)
        seats, pack = defaultdict(int), defaultdict(int)
        for ln in g["lines"]:
            if ln["seats"]:
                seats[ln["room"]] += ln["seats"]
            elif ln["name"].startswith("包装台"):
                pack[ln["room"]] += 2 * int(ln["length"] // 1.2)
        mach, desk, other = defaultdict(int), defaultdict(int), defaultdict(int)
        for o in fd["objs"]:
            q = o["rect"]
            nm = room_at((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
            if nm is None:
                continue
            if any(o["name"].startswith(t) for t in SEW):
                mach[nm] += 1
            elif o["name"].startswith("工位"):
                desk[nm] += 1
            elif o["cls"] == "furn" and not o["name"]:
                other[nm] += 1
        for r in rooms:
            nm = r["name"]
            a = sum((q[2] - q[0]) * (q[3] - q[1]) for q in r["rects"])
            if seats.get(nm):
                res[nm] = (seats[nm], "产线座位")
            elif pack.get(nm):
                res[nm] = (pack[nm], "包装台两侧每 1.2 m 一人")
            elif mach.get(nm):
                res[nm] = (mach[nm], "设备台数，每台 1 人")
            elif desk.get(nm):
                res[nm] = (desk[nm], "办公工位")
            elif "会议" in nm and other.get(nm):
                res[nm] = (max(2, other[nm] - 1), "图上的椅子数")
            elif "培训" in nm or "活动" in nm:
                res[nm] = (int(a // 2.0), "按 2 ㎡ / 人估")
            elif "实验" in nm:
                res[nm] = (6, "估 6 人")
            elif "检验" in nm or "文控" in nm or "接待" in nm or "验货" in nm:
                res[nm] = (max(2, int(a // 8.0)), "按 8 ㎡ / 人估")
            else:
                res[nm] = (0, "")
        out[key] = res
    return out


# ============================================================================================ 新风系统（我排的：机组靠外墙窗洞，干管沿房间长向，送风口均布）
# runs：每段一条折线，第一段从机组出风口开始；rooms：这套系统送哪些房间（房间名, 取人数的房间名或固定人数）
def FAS(key, no, name, wall, s, unit, runs, rooms, note=""):
    return dict(key=key, id="XF-%s-%s-%d" % (key[:2], key[3], no), name=name, wall=wall, s=s, unit=unit, runs=runs, rooms=rooms, note=note)


FA = [
    FAS("26栋2F", 1, "车间（西）", "W", 42.3, (1, 42.3), [[(1, 41.6), (1, 5.5)]], ["车间（西）"]),
    FAS("26栋2F", 2, "车间（中）", "E", 44.2, (25.4, 44.2), [[(24.6, 44.2), (21.5, 44.2), (21.5, 27.0)], [(21.5, 41.5), (11.15, 41.5), (11.15, 27.0)]], ["车间（中）"],
        "新风机吊在预留房间梁下；新风口放窗北头，离排废房排风口 10 m 以上"),
    FAS("26栋2F", 3, "车缝车间、裁切 / 绣花车间", "E", 14.5, (25.6, 14.5), [[(24.8, 14.5), (10.2, 14.5)], [(21.6, 14.5), (21.6, 3.0)], [(12.5, 14.5), (12.5, 3.0)]],
        ["裁切/绣花车间", "车缝车间"]),
    FAS("26栋3F", 1, "包装车间", "E", 42.5, (25.6, 42.5), [[(24.8, 42.5), (21.25, 42.5), (21.25, 13.0)]], ["包装车间"]),     # 12-16 晚 布局同 28栋2F，房间名改「包装车间」
    FAS("28栋1F", 1, "检验区", "W", 34.8, (1.4, 34.8), [[(2.2, 34.8), (6.0, 34.8)]], ["检验区"], "仓库大厅是无人仓储，靠装卸门和门窗缝自然进风，不设新风机"),
    FAS("28栋2F", 1, "包装车间", "E", 41.5, (25.2, 41.5), [[(24.4, 41.5), (21.25, 41.5), (21.25, 13.0)]], ["包装车间"]),
    FAS("28栋3F", 1, "试产车间", "E", 21.0, (25.2, 21.0), [[(24.4, 21.0), (14.25, 21.0)], [(16.25, 21.0), (16.25, 41.0)], [(21.05, 21.0), (21.05, 44.0)], [(14.25, 21.0), (14.25, 40.0)]], ["试产车间"],
        "新风口避开东墙上现有的两台排气扇（ly 33～36），放在南边隔一跨的窗上"),
    FAS("28栋3F", 2, "办公区、会议室", "E", 8.6, (25.2, 8.6), [[(24.4, 8.6), (19.7, 8.6), (19.7, 9.25), (9.6, 9.25)], [(19.7, 8.6), (19.7, 1.6)], [(19.7, 3.95), (10.2, 3.95)], [(15.45, 9.25), (15.45, 14.6)]],
        ["办公区", "生产/计划会议室", "接待会议室", "小会议室"]),
    FAS("28栋3F", 3, "西侧各室（接待、培训、文控、留样、实验室）", "W", 14.2, (1.3, 14.2), [[(2.1, 14.2), (4.55, 14.2), (4.55, 37.5)], [(4.55, 14.2), (4.55, 5.2)]],
        ["接待区/吧台", "培训室/活动室", "文控/法规室", "留样室", "实验室"]),
]
OUTLET_Q = 450.0                # 一个送风口大约带多少风量 m3/h（方形散流器 300 × 300 级别），只用来定个数
MIN_ROOM_Q = 60.0               # 没有固定人员的房间给的最小新风 m3/h


def _hm(V, key):
    """风管最大高度：V["hmax"] 可以是一个数，也可以是各层一个数的表"""
    h = V["hmax"]
    return h[key] if isinstance(h, dict) else h


def cut(pts, d0, d1):
    """折线上里程 d0～d1 的那一段"""
    out, d = [along(pts, d0)], 0.0
    for a_, b_ in zip(pts, pts[1:]):
        L = math.dist(a_, b_)
        if d0 < d + L < d1:
            out.append(b_)
        d += L
    out.append(along(pts, d1))
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 1e-6]


def fresh_air(fds, ppl, win, V, q_person):
    """新风系统：各房间风量、送风口位置、各段风量和尺寸、新风百叶。V = dict(main=, branch=, louver_in=, hmax=)"""
    out = []
    for f in FA:
        f = dict(f)
        fd = fds[f["key"]]
        rs = {r["name"]: r for r in fd["rooms"]}
        rooms = []
        for nm in f["rooms"]:
            n, src = ppl[f["key"]].get(nm, (0, ""))
            q = max(MIN_ROOM_Q, n * q_person)
            rooms.append(dict(name=nm, n=n, src=src, q=q, rects=rs[nm]["rects"]))
        f["rooms"] = rooms
        f["q"] = int(math.ceil(sum(r["q"] for r in rooms) / 50.0) * 50)
        # 送风口：每个房间按风量定个数，沿穿过这个房间的管段均布
        outlets = []
        for r in rooms:
            n_out = max(1, int(math.ceil(r["q"] / OUTLET_Q)))
            pieces = []                                              # (段号, 起点里程, 长度)：这个房间里的管段
            for i, run in enumerate(f["runs"]):
                d, start = 0.0, None
                step = 0.25
                L = poly_len(run)
                while d <= L + 1e-6:
                    inside = in_rects(along(run, d), r["rects"], pad=-0.3)
                    if inside and start is None:
                        start = d
                    if (not inside or d + step > L + 1e-6) and start is not None:
                        end = d if not inside else L
                        if end - start > 0.6:
                            pieces.append((i, start, end - start))
                        start = None
                    d += step
            tot = sum(p[2] for p in pieces)
            assert tot > 0, ("新风管没有进这个房间", f["id"], r["name"])
            for k in range(n_out):                                   # 按里程均布
                t = (k + 0.5) / n_out * tot
                for i, s0, ln in pieces:
                    if t <= ln:
                        outlets.append(dict(run=i, d=s0 + t, pos=along(f["runs"][i], s0 + t), q=r["q"] / n_out, room=r["name"]))
                        break
                    t -= ln
            r["n_out"] = n_out
        # 沿原风管移位，d 同时用于风量和阻力分段。距起点为楼内米。
        shifts = {("XF-26-2-1", 0, 18.05): 1.15, ("XF-26-2-3", 0, 11.71): .1}
        for o in outlets:
            for (system, run, start), delta in shifts.items():
                if f["id"] == system and o["run"] == run and abs(o["d"] - start) < 0.02:
                    o["d"] += delta
                    o["pos"] = along(f["runs"][run], o["d"])
        f["outlets"] = outlets
        # 各段风量：本段的风口 + 接在本段上的下游段
        runs = [dict(pts=run, L=poly_len(run), kids=[]) for run in f["runs"]]
        for i, run in enumerate(runs[1:], 1):                        # 找上游段：起点落在哪一段上
            best = None
            for j, up in enumerate(runs[:i]):                       # 上游段只在前面定义的段里找（后面的段不能当前面的上游）
                d, step = 0.0, 0.1
                while d <= up["L"] + 1e-6:
                    dd = math.dist(along(up["pts"], d), run["pts"][0])
                    if best is None or dd < best[0]:
                        best = (dd, j, d)
                    d += step
            assert best[0] < 0.3, ("新风支管没有接到干管上", f["id"], i, best)
            run["up"], run["at"] = best[1], best[2]
            runs[best[1]]["kids"].append(i)

        def flow(i, d0=0.0):
            """第 i 段里程 d0 以后的风量"""
            q = sum(o["q"] for o in outlets if o["run"] == i and o["d"] >= d0 - 1e-6)
            for k in runs[i]["kids"]:
                if runs[k]["at"] >= d0 - 1e-6:
                    q += flow(k)
            return q
        for i, run in enumerate(runs):
            q0 = flow(i)
            v = V["main"] if (i == 0 or q0 > 1500) else V["branch"]
            run["q"] = q0
            run["size"] = duct_size(max(q0, 1.0), v, hmax=_hm(V, f["key"]))
            run["secs"] = [(0.0, run["L"], q0, run["size"])]
            if run["L"] > 12 and q0 > 1200:                          # 长干管在一半风量处变径一次
                marks = sorted([o["d"] for o in outlets if o["run"] == i] + [runs[k]["at"] for k in run["kids"]])
                dm = next((d for d in marks if flow(i, d + 0.05) <= q0 * 0.55), None)
                if dm is not None and 3.0 < dm < run["L"] - 3.0:
                    q1 = flow(i, dm + 0.05)
                    s1 = duct_size(max(q1, 1.0), v, hmax=_hm(V, f["key"]))
                    if s1 != run["size"]:
                        run["secs"] = [(0.0, dm + 0.6, q0, run["size"]), (dm + 0.6, run["L"], q1, s1)]
        f["runs"] = runs
        # 新风百叶：对着的那扇窗的上部
        c, span = snap_window(win[f["key"]], f["wall"], f["s"])
        f["louver"] = dict(wall=f["wall"], s=c, span=span, size=louver_size(f["q"], V["louver_in"]), pos=wall_xy(fd["shell"], f["wall"], c))
        out.append(f)
    return out


# ============================================================================================ 排风路由：排风点 → 最近的外墙（指定墙面）
def exhaust_routes(fds, exh, win, V):
    for e in exh:
        if not e.get("wall") or not e.get("pos"):
            e["path"], e["louver"] = None, None
            continue
        fd = fds[e["key"]]
        s = fd["shell"]
        x, y = e["pos"]
        # 让开原喷头及探测器，先移末端再生成排风路由。
        if e["no"] in (5, 6, 7, 9, 10, 13, 17, 19):
            y -= .5
        elif e["no"] == 18:
            x -= .4
        e["pos"] = (x, y)
        wall = e["wall"]
        if e.get("outside"):                                         # 楼外小房：直接在自己的外墙上出
            e["path"] = [(x, y), (x + 1.6, y)]
            e["louver"] = dict(wall="E", s=y, span=None, pos=(x + 1.6, y), size=louver_size(e["q"], V["louver_out"]) if e["q"] else None)
        else:
            along_s = y if wall in "WE" else x
            c, span = snap_window(win[e["key"]], wall, along_s, w_need=0.6)
            if abs(c - along_s) > 4.0:                               # 最近的窗太远：就在墙上新开洞
                c, span = along_s, None
            end = wall_xy(s, wall, c)
            mid = (x, c) if wall in "WE" else (c, y)
            pts = [(x, y)] + ([mid] if math.dist(mid, (x, y)) > 0.3 else []) + [end]
            e["path"] = pts
            e["louver"] = dict(wall=wall, s=c, span=span, pos=end, size=louver_size(e["q"], V["louver_out"]) if e["q"] else None)
        e["size"] = duct_multi(e["q"], V["branch"] if e["q"] <= 1500 else V["main"], _hm(V, e["key"])) if e["q"] else None
        e["len"] = round(poly_len(e["path"]), 1)
        e["makeup_louver"] = None
        if e.get("makeup") and e["q"]:                                # 大风量排风：另一面外墙上的补风百叶（自然进风）
            mw = e["makeup"]
            ms = y if mw in "WE" else x
            mc, mspan = snap_window(win[e["key"]], mw, ms, w_need=0.8)
            e["makeup_louver"] = dict(wall=mw, s=mc, span=mspan, pos=wall_xy(s, mw, mc), size=louver_size(e["q"], V["louver_in"], hmax=1000))
    return exh


def louver_checks(fds, fas, exh, d_min, d_acc):
    """排风口和新风口的距离（同一层、同一栋）：一般排风 < d_min、事故排风 < d_acc 的列出来"""
    out = []
    for f in fas:
        for e in exh:
            if e["key"][:3] != f["key"][:3] or not e.get("louver"):
                continue
            dz = abs(int(e["key"][3]) - int(f["key"][3]))
            d = math.dist(f["louver"]["pos"], e["louver"]["pos"])
            lim = d_acc if e.get("ach") == "accident" else d_min
            if d < lim and dz == 0:
                out.append(dict(fa=f["id"], ex="E%d" % e["no"], d=round(d, 1), lim=lim, acc=e.get("ach") == "accident"))
    return out


# ============================================================================================ 净化空调：送风口、送回风管、机组位置（方案）
# 梳状布置：一条总管 + 垂直于总管的一排支管，送风口挂在支管上（离支管远的用软管接）。
#   axis = "y"：总管南北向，走在 lx = at 处，支管东西向（每条支管一个 ly）；axis = "x"：总管东西向，走在 ly = at 处，支管南北向（每条支管一个 lx）。
# 总管都不放在洁净吊顶里：吊顶内梁下净空只有 0.2～0.6 m，走不了几万风量的总管。（12-16 起 26栋1F 洁净区不吊顶，总管位置不变，支管和送风口明装在梁窝里）
#   26栋1F：放在洁净区东侧的非洁净区里明装；26栋3F：放在屋面，支管逐条穿屋面板下来；28栋2F：挂在西外墙外侧，支管逐跨从窗洞上部进楼。
# mode = "model"：送风口、回风柱、回风口取现行模型（CEIL26）；"grid"：按送风量在车间里均布。lat = "rows"：支管就在送风口的行 / 列上；"windows"：支管对着外墙窗洞。
CLEAN_DUCT = {
    "JK-26-1": dict(mode="model", axis="y", at=19.12, return_offset=1.82, lat="rows", hmax_lat=400, hmax_head=800, q_out=900,
                    where_head="行车跨间明装，洁净区内底≥4350", pass_txt="支管穿洁净隔墙进吊顶内",
                    units=[dict(id="JK-26-1A", rng=(-1e9, 23.0), wall="E", s=14.5, ahu=(29.6, 14.5), where="东外墙外室外地面（做基础、防雨棚），风管从窗洞上部进楼"),
                           dict(id="JK-26-1B", rng=(23.0, 1e9), wall="E", s=28.5, ahu=(29.6, 28.5), where="东外墙外室外地面（做基础、防雨棚），风管从窗洞上部进楼")]),
    "JK-26-3": dict(mode="grid", axis="x", at=24.6, lat="rows", hmax_lat=250, hmax_head=800, q_out=1000,
                    where_head="屋面明装（保温、防雨）", pass_txt="支管逐条穿屋面板下到吊顶内（屋面开洞要结构复核）",
                    units=[dict(id="JK-26-3A", rng=(-1e9, 1e9), ahu=(22.6, 24.6), where="屋面（包装车间 2 上方），做基础、减振")]),
    "JK-28-2": dict(mode="grid", axis="y", at=-0.9, lat="windows", wall="W", hmax_lat=200, hmax_head=800, q_out=1000,
                    where_head="西外墙外侧明装（保温、防雨）", pass_txt="支管逐跨从窗洞上部进楼，进楼后上翻进吊顶",
                    units=[dict(id="JK-28-2A", rng=(-1e9, 1e9), ahu=(-0.9, 45.6), where="屋面，送、回风竖管沿西外墙外侧下到二层")]),
}


def duct_multi(q, v, hmax):
    """大风量：一根放不下就并几根 → (根数, 宽, 高)"""
    n = 1
    while True:
        w, h = duct_size(q / n, v, hmax=hmax, ratio=4.0)
        if duct_v(q / n, (w, h)) <= v * 1.05 or n >= 6:
            return n, w, h
        n += 1


def size_txt(sz):
    if sz is None:
        return "—"
    if len(sz) == 3:
        return ("%d 根 " % sz[0] if sz[0] > 1 else "") + "%d×%d" % (sz[1], sz[2])
    return "%d×%d" % (sz[0], sz[1])


def _groups(vals, tol):
    """一维数归组 → [组中心]"""
    out = []
    for v in sorted(vals):
        if out and v - out[-1][-1] <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return [sum(g) / len(g) for g in out]


def clean_ducts(fds, clean, win, model, V):
    """每个洁净区：送风口、回风口、送回风总管和支管、机组位置、各段风量和尺寸。model = make_cad_dxf._wms()"""
    out = OrderedDict()
    for c in clean:
        cfg = CLEAN_DUCT[c["id"]]
        if cfg["mode"] == "model" and (model.get("CEIL26") or {}).get("none"):   # 12-16 甲方「注塑车间不做吊顶了」：26栋1F 洁净区不吊顶，支管和送风口明装在梁窝里
            cfg = dict(cfg, pass_txt="支管穿洁净隔墙后在梁窝里明装（洁净区不吊顶），行车跨内管底不低于 %d" % round(model["CEIL26"]["low"] * 1000))
        zone = c["rects"]
        big = [q for q in zone if (q[2] - q[0]) * (q[3] - q[1]) > 60]
        q_tot = float(c["v_hi"])
        ax = cfg["axis"]
        A = (lambda p: p[1]) if ax == "y" else (lambda p: p[0])          # 沿总管方向的坐标（= 支管的位置）
        B = (lambda p: p[0]) if ax == "y" else (lambda p: p[1])          # 沿支管方向的坐标
        mk = (lambda a, b: (b, a)) if ax == "y" else (lambda a, b: (a, b))
        at = cfg["at"]
        # ---- 送风口
        if cfg["mode"] == "model":
            m = model["CEIL26"]
            from ceiling_layout import injection_outlet
            hepa = [injection_outlet(p[0], p[1] + 30.0) for p in m["hepa"]]
        else:
            n_need = int(math.ceil(q_tot / float(cfg["q_out"])))
            area = sum((q[2] - q[0]) * (q[3] - q[1]) for q in big)
            pitch = math.sqrt(area / n_need)
            hepa = []
            for q in big:
                nx = max(1, int(round((q[2] - q[0]) / pitch)))
                ny = max(1, int(round((q[3] - q[1]) / pitch)))
                hepa += [(q[0] + (i + 0.5) * (q[2] - q[0]) / nx, q[1] + (j + 0.5) * (q[3] - q[1]) / ny) for i in range(nx) for j in range(ny)]
            hepa += [((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) for q in zone if q not in big and (q[2] - q[0]) * (q[3] - q[1]) > 8]
            hepa = [(x, y-.5 if y < 2.2 or y > 43 else y) for x, y in hepa]
            # 整排对齐，避让支轨、接料台和取箱拐角，数量及每个风口风量不变。
            rows_y = {"JK-26-3": {22.55: 21.0, 40.75: 41.7}, "JK-28-2": {22.09: 20.65, 39.95: 40.8}}
            rows_x = {"JK-26-3": {2.44: 3.4, 15.98: 15.0}}
            hepa = [(rows_x.get(c["id"], {}).get(round(x, 2), x),
                     rows_y.get(c["id"], {}).get(round(y, 2), y)) for x, y in hepa]
        q_out = q_tot / len(hepa)
        # ---- 支管位置
        if cfg["lat"] == "windows":
            lo, hi = min(q[1] for q in big), max(q[3] for q in big)
            pos_s, pos_r, new_open = [], [], []
            for a, b in win[c["key"]][cfg["wall"]]:
                a, b = max(a, lo + 0.5), min(b, hi - 0.5)                # 只用落在大车间范围里的那一段窗（不穿隔壁的小房间）
                if b - a >= 2.6:                                         # 够宽：送风支管靠一边、回风支管靠另一边
                    pos_s.append(a + 0.7)
                    # 28栋二层第三跨回风偏南，避开天车支轨及其吊杆。
                    pos_r.append(21.55 if c["id"] == "JK-28-2" and a < 21.55 < b else b - 0.7)
                elif b - a >= 1.0:
                    pos_s.append((a + b) / 2)
            for u_, v_ in list(zip(sorted(pos_s), sorted(pos_s)[1:])):   # 两条支管隔得太远（中间那一跨没有窗）：中间加一条，墙上新开洞
                if v_ - u_ > 9.0:
                    pos_s.append((u_ + v_) / 2 - 0.7)
                    pos_r.append((u_ + v_) / 2 + 0.7)
                    new_open.append(round((u_ + v_) / 2, 1))
            pos_s.sort()
            pos_r.sort()
        else:
            rows = defaultdict(int)
            for p in hepa:
                rows[round(A(p), 1)] += 1
            cen = _groups(list(rows), 0.7)
            pos_s = [v for v in cen if sum(n for k, n in rows.items() if abs(k - v) <= 0.7) >= 3]
            if c["id"] == "JK-26-3":
                # 末排支管退到回程段内侧，偏心末端单独画接管。
                pos_s[-1] = 14.58
                pos_s[0] = 3.59
            pos_r, new_open = None, []
        # ---- 每个送风口归最近的支管
        lat = OrderedDict((round(v, 2), dict(a=v, pts=[], n=0)) for v in pos_s)
        strays = []
        for p in hepa:
            k = min(lat, key=lambda k: abs(lat[k]["a"] - A(p)))
            if cfg["lat"] == "rows" and abs(lat[k]["a"] - A(p)) > (0.30 if c["id"] == "JK-26-3" else 0.75):
                strays.append((p, k))
            lat[k]["pts"].append(p)
            lat[k]["n"] += 1
        # ---- 回风口、回风支管
        if cfg["mode"] == "model":
            m = model["CEIL26"]
            wraps = [((q[0] + q[2]) / 2, (q[1] + q[3]) / 2 + 30.0) for q in m["colWraps"]]
            grl = [((q[0] + q[2]) / 2, (q[1] + q[3]) / 2 + 30.0) for q in m["grilles"]]
            ret = wraps + grl
            rpos = _groups([A(p) for p in wraps], 0.7)
            rlat = [dict(a=v, lo=min(B(p) for p in ret), hi=at) for v in rpos]
            extra = [[(min(p[0] for p in grl) + 0.25, min(p[1] for p in grl if p[0] < 5)), (min(p[0] for p in grl) + 0.25, max(p[1] for p in grl if p[0] < 5))]]   # 西墙回风口的汇集管
        elif cfg["lat"] == "windows":
            ret, rlat = [], []
            for v in pos_r:
                xs = [q for q in big if q[1] <= v <= q[3]]
                if not xs:
                    continue
                # 面向室内，避让工位、门扇及检修面，接管折向同跨支管。
                x0, x1 = 0.41, 17.74
                ys = [(16.45, 14.35), (22.25, 21.00), (26.8, 27.95), (36.9, 36.29)]
                yw, ye = ys[len(rlat)]
                ret += [(x0, yw), (x1, ye)]
                rlat.append(dict(a=v, lo=at, hi=x1))
            extra = [[p, (p[0], rlat[i // 2]["a"])] for i, p in enumerate(ret) if abs(p[1] - rlat[i // 2]["a"]) > .01]
        else:
            ret, rlat = [], []
            for x, ys in [(0.41, [13.50, 16.90, 22.90, 27.1, 34.55, 40.7]),
                          (17.96, [9.50, 14.4, 19.80, 28.45, 34.55, 40.7])]:
                ret += [(x, y) for y in ys]
                rlat.append(dict(a=x, lo=min(ys), hi=max(max(ys), at)))
            extra = []
        # ---- 分给各台机组
        units = []
        for u in cfg["units"]:
            u = dict(u)
            mine = [la for la in lat.values() if u["rng"][0] <= la["a"] < u["rng"][1] and la["n"]]
            for la in mine:
                bs = [B(p) for p in la["pts"]] + [at]
                la["seg"] = [mk(la["a"], min(bs)), mk(la["a"], max(bs))]
                la["q"] = la["n"] * q_out
                both = min(bs) < at - 0.5 and max(bs) > at + 0.5
                la["size"] = duct_size(la["q"] / (2.0 if both else 1.0), V["clean_branch"], hmax=cfg["hmax_lat"])
            a_lo, a_hi = min(la["a"] for la in mine), max(la["a"] for la in mine)
            u["q"] = sum(la["q"] for la in mine)
            u["n"] = sum(la["n"] for la in mine)
            u["lat"] = mine
            if u.get("wall"):                                             # 机组在楼外地面：连接管从窗洞上部进来接到总管
                s0, span = snap_window(win[c["key"]], u["wall"], u["s"], w_need=2.0)
                s0 = min(max(s0, a_lo), a_hi)
                u["link"] = [(u["ahu"][0], s0), mk(s0, at)]
                u["ahu"] = (u["ahu"][0], s0)
                u["span"] = span
            else:
                a_ahu = A(u["ahu"])
                a_lo, a_hi = min(a_lo, a_ahu), max(a_hi, a_ahu)
                u["link"] = [u["ahu"], mk(a_ahu, at)] if abs(B(u["ahu"]) - at) > 0.3 else None
                u["span"] = None
            u["head"] = [mk(a_lo, at), mk(a_hi, at)]
            u["head_size"] = duct_multi(u["q"], V["clean_main"], cfg["hmax_head"])
            rmine = [r for r in rlat if u["rng"][0] <= r["a"] < u["rng"][1]]
            rat = at + cfg.get("return_offset", 1.3 if ax == "x" else -1.3)  # 26栋1F 两总管分开，置于两行车跨之间
            for r in rmine:
                r["seg"] = [mk(r["a"], min(r["lo"], rat)), mk(r["a"], max(r["hi"], rat))]
            ra = [r["a"] for r in rmine] + ([A(u["ahu"])] if not u.get("wall") else [A(u["link"][0])])
            u["rhead"] = [mk(min(ra), rat), mk(max(ra), rat)]
            u["rlat"] = rmine
            u["rlink"] = [(u["ahu"][0], u["link"][0][1] + 1.3), mk(u["link"][0][1] + 1.3, rat)] if u.get("wall") else None
            u["q_fresh"] = int(round(c["fresh"] * u["q"] / q_tot, -1))
            u["q_ret"] = u["q"] - u["q_fresh"]  # 混风段质量平衡初算，排风、泄压另核
            u["rhead_size"] = duct_multi(u["q_ret"], V["clean_main"], cfg["hmax_head"])
            if c["id"] == "JK-26-1":
                # 限定总管外形，给中间的桥架和东侧喷淋留位置。复核每个截面的风速。
                u["head_size"] = (1, 1800, 670) if u["id"].endswith("A") else (1, 1700, 630)
                u["rhead_size"] = (1, 1500, 700) if u["id"].endswith("A") else (1, 1250, 800)
                for flow, size in [(u["q"], u["head_size"]), (u["q_ret"], u["rhead_size"])]:
                    if duct_v(flow, size[1:]) > V["clean_main"]:
                        raise ValueError("注塑区风量已超预留断面，需重排总管")
            u["rlat_size"] = duct_size(u["q_ret"] / max(1, len(rmine)), V["clean_main"], hmax=cfg["hmax_lat"])
            units.append(u)
        stubs = [[p, mk(lat[k]["a"], B(p))] for p, k in strays]
        out[c["id"]] = dict(units=units, hepa=hepa, ret=ret, q_out=q_out, n_out=len(hepa), n_ret=len(ret), stubs=stubs, extra=extra, axis=ax, at=at,
                            where_head=cfg["where_head"], pass_txt=cfg["pass_txt"], hmax_lat=cfg["hmax_lat"], mode=cfg["mode"], lat_mode=cfg["lat"], new_open=new_open)
    return out


# ============================================================================================ 舒适性空调：匠芯 11-30 图上的内外机、系统编号
def jx_floor(key):
    if not os.path.exists(JX_JSON):
        return None
    return json.load(open(JX_JSON, encoding="utf-8")).get(key)


def comfort(fds, clean, ceil_items):
    """各层的室内机、室外机、系统（哪台外机带哪几台内机）、冷媒管路由。
    有 hvac_jx_1130.json 用它；没有就退回 ceiling_items.json（11-24 版，只有带文字标签的内机，没有外机）。"""
    out = OrderedDict()
    for key in ORDER:
        jx = jx_floor(key)
        zones = [c for c in clean if c["key"] == key]

        def state(x, y):
            for c in zones:
                if in_rects((x, y), c["rects"]):
                    return "取消" if c["decided"] else "待定"
            return "保留"
        rec = dict(src="匠芯 11-30 空调布置图" if jx else "匠芯 11-24 空调布置图（只有带标签的内机）", jx=bool(jx), indoor=[], outdoor=[], systems=[],
                   others=(jx or {}).get("others") or [], notes=(jx or {}).get("notes") or [], pipes=[])
        if jx:
            imap, omap = {}, {}
            for i, u in enumerate(sorted(jx["indoor"], key=lambda u: (-u["y"], u["x"]))):
                d = dict(no="N%02d" % (i + 1), x=u["x"], y=u["y"], label=u.get("label"), hp=u.get("hp"), st=state(u["x"], u["y"]), sys=None)
                # 对照现行喷淋和探测器末端，平移室内机。保留原系统编号，支管同步接至新机位。
                offsets = {
                    "26栋2F": {"N04": (-.2, 0), "N05": (.5, 0), "N07": (.2, 0), "N10": (0, .1), "N11": (.2, 0)},
                    "26栋3F": {"N03": (.2, 0), "N09": (.2, 0)},
                    "28栋1F": {"N01": (-.5, 0), "N08": (0, -.1), "N09": (0, -.1)},
                    "28栋3F": {"N07": (0, -.2), "N14": (0, .3), "N19": (0, -.4)}
                }
                if d["no"] in offsets.get(key, {}):
                    dx, dy = offsets[key][d["no"]]
                    d["before"] = (d["x"], d["y"])
                    d.update(x=d["x"]+dx, y=d["y"]+dy)
                imap[u["id"]] = d
                rec["indoor"].append(d)
            for i, u in enumerate(sorted(jx["outdoor"], key=lambda u: (u.get("wall") or "", -u["y"], u["x"]))):
                d = dict(no="W%02d" % (i + 1), x=u["x"], y=u["y"], wall=u.get("wall"), text=u.get("text"), hp=u.get("hp"), kw_cool=u.get("kw_cool"), kw_power=u.get("kw_power"),
                         indoor=[], st="保留")
                omap[u["id"]] = d
                rec["outdoor"].append(d)
            for sy in jx["systems"]:
                o = omap.get(sy.get("outdoor"))
                ins = [imap[i] for i in sy.get("indoor") or [] if i in imap]
                st = "保留"
                if ins:
                    sts = set(d["st"] for d in ins)
                    st = "取消" if sts == {"取消"} else ("待定" if ("待定" in sts or "取消" in sts) else "保留")
                if o is not None:
                    o["indoor"] = [d["no"] for d in ins]
                    o["st"] = st
                    for d in ins:
                        d["sys"] = o["no"]
                rec["systems"].append(dict(outdoor=o["no"] if o else None, indoor=[d["no"] for d in ins], route=list(sy.get("route") or []), st=st))
                for d in ins:
                    if "before" in d:
                        rec["systems"][-1]["route"].append([d["before"], (d["x"], d["y"])])
            k = 0
            for ot in jx.get("others") or []:                           # 图上另画的壁挂分体机（一拖一）：也编进来
                if ot.get("type") != "壁挂分体机" or not ot.get("indoor") or not ot.get("outdoor"):
                    continue
                k += 1
                i_, o_ = ot["indoor"], ot["outdoor"]
                st = state(i_["x"], i_["y"])
                di = dict(no="G%02d" % k, x=i_["x"], y=i_["y"], label=ot.get("text"), hp=ot.get("hp"), st=st, sys="WG%02d" % k, kind="壁挂机")
                do = dict(no="WG%02d" % k, x=o_["x"], y=o_["y"], wall=o_.get("wall"), text=ot.get("text"), hp=ot.get("hp"), kw_cool=None, kw_power=None, indoor=[di["no"]], st=st,
                          kind="壁挂机外机")
                rec["indoor"].append(di)
                rec["outdoor"].append(do)
                rec["systems"].append(dict(outdoor=do["no"], indoor=[di["no"]], route=ot.get("route") or [], st=st))
        else:
            for i, (x, y) in enumerate(sorted(ceil_items.get(key, {}).get("ac", []), key=lambda p: (-p[1], p[0]))):
                rec["indoor"].append(dict(no="N%02d" % (i + 1), x=x, y=y, label=None, hp=None, st=state(x, y), sys=None))
            rec["pipes"] = ceil_items.get(key, {}).get("pipes", [])
        out[key] = rec
    return out
