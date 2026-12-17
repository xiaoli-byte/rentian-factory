# -*- coding: utf-8 -*-
"""楼上四层（26栋2F / 3F、28栋2F / 3F）：把车间设备归到产线，数每条线的工位。只做归属，不算功率、不出图。

2026-12-15 业主要求配电按「一条产线 = 线体 + 贴着线摆的设备 + 线上工位，再加 30 % 余量，整条线统一拉一路电」算；
这里只回答「每台设备属于哪条线、每条线多少工位」，功率和系统图在 make_power_system.py。

归属规则（line_groups）：设备中心点和产线中心点在同一个房间（fd["rooms"] 里包含该点的房间，多个都包含取面积最小的，
所以返工区、码垛 / 缠膜区这类划线区自成一间），且设备外框到线体外框的净距 ≤ D，归最近的那条线；
不满足的、名字在 EXCLUDE 里的算 free。包装台也是 cls == "line"，照样当一条线，结果里 pack=True。

用法：cd 模型 && python -X utf8 power_lines.py [D]     打印四层的分配、近线没归的设备、和 floors_upper.CAD_DEV 的对照
"""
import math
import os
import re
import sys
from collections import Counter

os.environ["RT_CD"] = "1"                               # 必须在 import make_cad_dxf 之前设（施工图模式，和配电图同一套底图）
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_cad_dxf as M  # noqa: E402
import floors_upper as FU  # noqa: E402

FLOORS = ("26栋2F", "26栋3F", "28栋2F", "28栋3F")

# 净距上限（m）。四层现状（12-15 逐 0.01 m 扫过 0–8 m）：归线的设备净距全是 0（线边单机贴台边、线上设备骑在线体上）；
# 带下面的名单时 D 取 0–4.74 结果都一样（4.75 起 28栋3F 东墙排气扇、4.84 起 28栋2F 西北角高周波会被归进来）；
# 不带名单时 0.12 起封箱机、2.85 起 28栋2F 充磁机会归线。取 2.0：线边设备离台边挪开一个座位也还算这条线。
D = 2.0

# 按名字排除：点名「独立成区、不归线」的设备。现状只有封箱机非靠名单不可（接在包装台北头外，净距 0.12–0.15 m，和包装台同一间）；
# 返工台 / 架现在靠「返工区自成一间」已经是 free，但返工后待检架离线尾只有 1.40 m（< D），划线区一改就会被归进去，留在名单里兜底；
# 其余几个现在靠房间或距离也已经是 free（逐个去掉试过，结果不变），写上是照点名的清单，不依赖摆放位置。
EXCLUDE = ("封箱机", "返工台", "待返工架", "返工后待检架", "老化柜", "老化架", "缠膜机", "码垛位",
           "充磁机", "排废机", "冰水机", "垂直输送机", "留样架")

# 工位数：floors_upper.py 里没有每条线的工位数，只有线体范围和「组装线两面坐人（11-04 确认）」（lines_in 上面那行说明）；
# 工位间距在 build_floors_upper.py：SEAT_PITCH = 0.8（11-28 用户「0.8」：产线工位沿线每 0.8 m 一人）。那个文件要 bpy，不能 import，按文本读。
# 数法照三维模型排椅子的做法（build_floors_upper.lines_model）：离线体一头 0.4 m 起每 SEAT_PITCH 一排，排到离另一头 0.3 m 以内为止，
# 两侧各一把；椅子（中心离台边 0.3 m、0.5 m 见方）压到线边单机（FU.SIDE_DEV）的、落在线上设备（FU.INLINE_DEV）那一段的不算。
# 所以这是「按 0.8 m 排满、扣掉设备占位」的座位数（= 三维里画的椅子数），不是生产部给的定员。
# 包装台：三维里不排椅子，floors_upper.seat_zones 也不算它，没有依据 → None。读不到 SEAT_PITCH 时所有线都是 None。
SEAT_FIRST, SEAT_END, SEAT_OFF, SEAT_HALF = 0.4, 0.3, 0.3, 0.25
SIDE = {FU.DEV[n][3] for n in FU.SIDE_DEV}               # 平面短名：镭雕、等离子、点胶、五轴点胶、螺丝、超声波、抽真空、X光
INLINE = {FU.DEV[n][3] for n in FU.INLINE_DEV}           # 视觉点胶、UV炉、自动等离子、检重、过膜机
EPS = 1e-6


def seat_pitch():
    """build_floors_upper.py 里的 SEAT_PITCH；读不到返回 None（不另外估一个数）。"""
    try:
        with open(os.path.join(HERE, "build_floors_upper.py"), encoding="utf-8") as f:
            m = re.search(r"^SEAT_PITCH\s*=\s*([0-9.]+)", f.read(), re.M)
    except OSError:
        return None
    return float(m.group(1)) if m else None


def _gap(a, b):
    """两个矩形外框之间的净距（相交或贴着 = 0）。"""
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0.0), max(a[1] - b[3], b[1] - a[3], 0.0))


def _room_finder(fd):
    """→ find(rect)：矩形中心点落在哪个房间（fd["rooms"] 的下标）；多个都包含取面积最小的，都不包含返回 None。"""
    rooms = fd["rooms"]
    area = [M.union_area(r["rects"]) for r in rooms]

    def find(q):
        x, y = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
        hit = [k for k, r in enumerate(rooms) if any(p[0] - EPS <= x <= p[2] + EPS and p[1] - EPS <= y <= p[3] + EPS for p in r["rects"])]
        return min(hit, key=lambda k: area[k]) if hit else None
    return find


def _decide(fd, find, D, exclude):
    """每台设备 → (下标, 归到的线的下标或 None, 没归的原因, 最近的线的下标, 到它的净距, 同房间第二近的线的净距或 None)。
    最近的线：同房间有线就在同房间里找，没有就全层找（只用来说明离得多近）。净距一样时取 fd["objs"] 里排在前面的线。"""
    objs = fd["objs"]
    lines = [j for j, o in enumerate(objs) if o["cls"] == "line"]
    room = {j: find(objs[j]["rect"]) for j in lines}
    out = []
    for i, o in enumerate(objs):
        if o["cls"] != "equip":
            continue
        r = find(o["rect"])
        same = [j for j in lines if r is not None and room[j] == r]
        ds = sorted((_gap(o["rect"], objs[j]["rect"]), j) for j in (same or lines))
        g, j = ds[0] if ds else (None, None)
        why = "不同房间" if not same else "超过 D" if g > D + 1e-9 else ""
        if o["name"] in exclude:                          # 名单优先；括号里写不靠名单时会怎样，看得出名单是不是真在起作用
            why = "名单（%s）" % (why and "本来也不归：" + why or "不靠名单会归到这条线")
        out.append((i, None if why else j, why, j, g, ds[1][0] if same and len(ds) > 1 else None))
    return out


def _seats(q, side, spans, pitch):
    """线体 q → (工位数, 两侧排满的数)。side：全层线边单机的外框；spans：骑在这条线上的设备沿线占的区间。"""
    along_x = (q[2] - q[0]) >= (q[3] - q[1])
    a0, a1 = (q[0], q[2]) if along_x else (q[1], q[3])
    n = full = 0
    k = a0 + SEAT_FIRST
    while k < a1 - SEAT_END:
        for x, y in (((k, q[1] - SEAT_OFF), (k, q[3] + SEAT_OFF)) if along_x else ((q[0] - SEAT_OFF, k), (q[2] + SEAT_OFF, k))):
            full += 1
            b = (x - SEAT_HALF, y - SEAT_HALF, x + SEAT_HALF, y + SEAT_HALF)
            if any(b[0] < e[2] and e[0] < b[2] and b[1] < e[3] and e[1] < b[3] for e in side):
                continue
            if all(k + SEAT_HALF <= c0 or k - SEAT_HALF >= c1 for c0, c1 in spans):
                n += 1
        k += pitch
    return n, full


def line_groups(fd, D=D, exclude=EXCLUDE):
    """fd = make_cad_dxf.floor_data(楼层) → {"lines": [...], "free": [...]}，设备都用 fd["objs"] 里的下标。
    lines 每项：name、rect、room（房间名）、length（线长 m）、equip（归到它的设备下标）、seats（工位数，没有依据是 None）、
    seats_full（两侧排满、不扣设备占位的数，核对用）、pack（True = 包装台）。free：不属于任何产线的设备下标。"""
    objs = fd["objs"]
    find = _room_finder(fd)
    dec = _decide(fd, find, D, exclude)
    pitch = seat_pitch()
    side = [o["rect"] for o in objs if o["cls"] == "equip" and o["name"] in SIDE]
    lines = []
    for j, o in enumerate(objs):
        if o["cls"] != "line":
            continue
        q = o["rect"]
        eq = [d[0] for d in dec if d[1] == j]
        pack = o["name"].startswith("包装")                # 同 floors_upper.seat_zones 的判别
        along_x = (q[2] - q[0]) >= (q[3] - q[1])
        seats = full = None
        if pitch and not pack:
            spans = [(objs[i]["rect"][0], objs[i]["rect"][2]) if along_x else (objs[i]["rect"][1], objs[i]["rect"][3])
                     for i in eq if objs[i]["name"] in INLINE and _gap(objs[i]["rect"], q) < 0.01]
            seats, full = _seats(q, side, spans, pitch)
        k = find(q)
        lines.append(dict(name=o["name"], rect=list(q), room=None if k is None else fd["rooms"][k]["name"],
                          length=round(max(q[2] - q[0], q[3] - q[1]), 2), equip=eq, seats=seats, seats_full=full, pack=pack))
    return dict(lines=lines, free=[d[0] for d in dec if d[1] is None])


# ---------------------------------------------------------------- 直接运行：打印四层的分配结果，供人核对
NEAR = 3.0   # free 的设备离最近的线不到这个数（m）就单独列出来，说明为什么没归


def _count(names):
    return "、".join("%s×%d" % (n, k) for n, k in Counter(names).items()) or "—"


def _cad_dev_diff(key, fd, g):
    """和 floors_upper.CAD_DEV（每条线上摆哪些设备的原始清单）对一遍，→ 不一致的 [(线名, 归到的, 清单上的)]。"""
    spec = FU.CAD_DEV.get(key) or {}
    want = {}
    for ln, names in spec.get("line", {}).items():
        want.setdefault(ln, Counter()).update(FU.DEV[n][3] for n in names)
    for ln, items in spec.get("at", {}).items():
        want.setdefault(ln, Counter()).update(FU.DEV[n][3] for n, _off in items)
    out = []
    for ln in g["lines"]:
        got = Counter(fd["objs"][i]["name"] for i in ln["equip"])
        if got != want.get(ln["name"], Counter()):
            out.append((ln["name"], dict(got), dict(want.get(ln["name"], {}))))
    return out


def report(key, D=D, exclude=EXCLUDE):
    fd = M.floor_data(key)
    objs = fd["objs"]
    g = line_groups(fd, D, exclude)
    find = _room_finder(fd)
    dec = _decide(fd, find, D, exclude)

    def rname(q):
        k = find(q)
        return "（不在任何房间里）" if k is None else fd["rooms"][k]["name"]
    print("\n" + "=" * 20, key, "  D = %g m" % D)
    for ln in g["lines"]:
        seats = "无依据" if ln["seats"] is None else "%d（两侧排满 %d）" % (ln["seats"], ln["seats_full"])
        print("  %-5s %s  房间：%s  线长 %g m  工位 %s  设备 %d 台：%s" % (
            ln["name"], "[包装台]" if ln["pack"] else "[产线]", ln["room"], ln["length"], seats, len(ln["equip"]),
            _count(objs[i]["name"] for i in ln["equip"])))
    print("  free（不属于任何产线）%d 台：" % len(g["free"]))
    by_room = {}
    for i in g["free"]:
        by_room.setdefault(rname(objs[i]["rect"]), []).append(objs[i]["name"])
    for r, names in by_room.items():
        print("    %s：%s" % (r, _count(names)))
    near = [d for d in dec if d[1] is None and d[4] is not None and d[4] <= NEAR]
    if near:
        print("  free 里离线不到 %g m 的：" % NEAR)
        for i, _to, why, j, gap, _g2 in sorted(near, key=lambda d: d[4]):
            print("    %s（%s）离 %s %.2f m —— %s" % (objs[i]["name"], rname(objs[i]["rect"]), objs[j]["name"], gap, why))
    got = [d for d in dec if d[1] is not None]
    if got:
        two = [d for d in got if d[5] is not None and d[5] <= D + 1e-9]
        print("  归线的 %d 台：净距最大 %.3f m；同房间有两条线都在 D 以内的 %d 台%s" % (
            len(got), max(d[4] for d in got), len(two),
            "，都归净距小的那条，另一条最近也有 %.2f m" % min(d[5] for d in two) if two else ""))
        for i, to, _why, _j, gap, g2 in two:
            if g2 - gap < 0.5:
                print("    拿不准：%s %s 离 %s %.2f m，离第二近的线 %.2f m" % (objs[i]["name"], [round(v, 2) for v in objs[i]["rect"]], objs[to]["name"], gap, g2))
    diff = _cad_dev_diff(key, fd, g)
    print("  和 floors_upper.CAD_DEV 的线上设备清单：%s" % ("一致" if not diff else "不一致"))
    for name, a, b in diff:
        print("    %s 归到 %s，清单 %s" % (name, a, b))
    cols = FU.fl_cols(FU.FLOORS[key])                    # 三维排椅子时线体碰到柱子会断开，这里没断；碰到了就提醒工位数会略多
    for ln in g["lines"]:
        q = ln["rect"]
        if not ln["pack"] and any(min(q[2], c[2]) - max(q[0], c[0]) > -0.05 and min(q[3], c[3]) - max(q[1], c[1]) > -0.05 for c in cols):
            print("  WARN %s 线体碰到柱子，三维里这段不排椅子，这里的工位数会比三维多" % ln["name"])
    return g


if __name__ == "__main__":
    d = float(sys.argv[1]) if len(sys.argv) > 1 else D
    print("D = %g m；按名字排除：%s；工位间距 SEAT_PITCH = %s" % (d, "、".join(EXCLUDE), seat_pitch()))
    for key in FLOORS:
        report(key, d)
