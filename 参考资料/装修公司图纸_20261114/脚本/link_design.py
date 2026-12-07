# -*- coding: utf-8 -*-
"""连廊按实测设计图（2026-11-17）：26栋北端 + 两院之间 + 28栋南端，几何取自装修公司 DWG（转成的 DXF），
两栋按院墙对位（西墙对齐），叠上定下来的连廊、两头门洞、28栋 AMR 间（车位、车道、接长后的入库输送线）。
运行：cd 本目录 && LC_OUT=<输出 png> PYTHONIOENCODING=utf-8 python link_design.py
（输出路径用环境变量，别传命令行参数：geom.py 会把参数当图名）"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from sheets import SHEETS
from geom import ents, hatch_boxes

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
OUT = os.environ.get("LC_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "png", "link_design.png")

L26 = 50.07                    # 26栋长（外皮）
W_IN28 = 4.89                  # 28栋南墙外皮 → 围墙内皮（28-外墙图）
W_T = 0.20                     # 围墙厚
N26 = 4.87                     # 26栋北墙外皮 → 围墙（26 布置图含室外）
GAP = N26 + W_T + W_IN28       # 两栋端墙外皮间距
D = 0.0                        # 28栋相对 26栋的东西偏移：按院墙对位，西墙对齐
KEEP = {"01-原建筑墙、柱", "01-原建筑门窗", "03-平面门", "1-楼梯踏步", "toilet"}

# 定下来的方案（和 无人仓储系统/server/src/layout/layout.ts 2026-11-17d 一致；28栋局部坐标；两栋之间围墙整道拆除、连廊加宽成进出两条车道）
DOOR = (12.87, 17.12)          # 两栋门洞（11-19 加宽：28栋 = 南墙现成窗洞拆到地面、往东开到离柱 0.2 m、往西到 12.87；26栋 西边离货梯井东墙 0.2 m）
LINK = (12.67, 17.32)          # 连廊（含两侧）：西边顶到 26栋货梯井东墙 lx 12.67，东边顶到 28栋南墙实测柱 lx 17.32——两栋端墙能对齐的最大宽度
WALK = (12.87, 14.5, 13.72)    # 地牛 / 人行道（西门垛 → AMR 西车道车身西沿前；中线正对 AMR 间北墙检修门）
LANE_IN, LANE_OUT = 15.035, 16.37   # 回 28栋（满箱，西）、去 26栋（东）两条车道中线
CONV = (14.36, 24.4, 3.95, 4.85)   # 入库输送线（贴电房北墙，西头接长到 14.36）
CONV_OLD_X0 = 16.2
BAYS = [12.11, 10.96, 9.81]    # AMR 充电车位中心（车头朝南墙；11-19 门洞加宽后整排西移一格）
SPARE = []                     # 预留车位（11-19 起没有了）
BAY_Y = (0.425, 2.075)         # 车身 ly 范围
LANE_Y = 2.95                  # AMR 间东西车道
DROP = 15.035                  # 放箱点 = 门洞中线
AMR_ROOM = (9.2, 0.2, 18.0, 3.8)


def frame(key, dlx=0.0, dly=0.0):
    hb = hatch_boxes(ents(SHEETS[key]))
    cols = [h for h in hb if 300 <= h[2] - h[0] <= 900 and 300 <= h[3] - h[1] <= 900]
    return min(c[1] for c in cols) + dlx * 1000, max(c[2] for c in cols) - dly * 1000, cols


def flat(e, depth=0):
    if e.dxftype() == "INSERT" and depth < 4:
        for v in e.virtual_entities():
            yield from flat(v, depth + 1)
    else:
        yield e


def polylines(e):
    t = e.dxftype()
    if t == "LINE":
        return [[(e.dxf.start[0], e.dxf.start[1]), (e.dxf.end[0], e.dxf.end[1])]]
    if t == "LWPOLYLINE":
        p = [(q[0], q[1]) for q in e.get_points("xy")]
        if e.closed and p:
            p.append(p[0])
        return [p]
    if t == "POLYLINE":
        return [[(v.dxf.location[0], v.dxf.location[1]) for v in e.vertices]]
    if t in ("ARC", "CIRCLE"):
        c, r = e.dxf.center, e.dxf.radius
        a0, a1 = (e.dxf.start_angle, e.dxf.end_angle) if t == "ARC" else (0, 360)
        if a1 < a0:
            a1 += 360
        n = max(6, int((a1 - a0) / 6))
        return [[(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]]
    return []


def collect(key, dlx, dly, keep_local):
    y0, x1, cols = frame(key, dlx, dly)
    tf = lambda p: ((p[1] - y0) / 1000.0, (x1 - p[0]) / 1000.0)
    lines = []
    for e0 in ents(SHEETS[key]):
        if e0.dxf.layer not in KEEP and e0.dxftype() != "INSERT":
            continue
        for e in flat(e0):
            lay = e0.dxf.layer if e0.dxftype() == "INSERT" else e.dxf.layer
            if lay not in KEEP:
                continue
            for pl in polylines(e):
                q = [tf(p) for p in pl]
                if q and all(keep_local(*a) for a in q):
                    lines.append((q, lay))
    cl = []
    for c in cols:
        a, b = tf((c[0], c[1])), tf((c[2], c[3]))
        lx0, lx1 = sorted((a[0], b[0])); ly0, ly1 = sorted((a[1], b[1]))
        if keep_local((lx0 + lx1) / 2, (ly0 + ly1) / 2):
            cl.append((lx0, ly0, lx1, ly1))
    return lines, cl


print("读 DXF 线条 …")
A26_in, C26 = collect("26-1F-原始", 0, 0, lambda lx, ly: ly >= 42.5 and -1 <= lx <= 28.5)
A26_out, _ = collect("26-1F-布置B", 0, 0, lambda lx, ly: ly >= 50.12 and -6 <= lx <= 36)
A28, C28 = collect("28-外墙", 3.42, 0.72, lambda lx, ly: ly <= 7.5 and -7 <= lx <= 35)
g26 = lambda lx, ly: (lx, ly - L26)
g28 = lambda lx, ly: (lx + D, GAP + ly)

fig = plt.figure(figsize=(16, 13.8))
ax = fig.add_axes([0.03, 0.178, 0.94, 0.746])
XL, YL = (-1.0, 26.2), (-2.9, GAP + 5.7)          # 只画连廊一带（11-17「连廊留的空白太多」）
for q, lay in A26_in + A26_out:
    xs, ys = zip(*[g26(*p) for p in q])
    ax.plot(xs, ys, color=("#555" if lay != "01-原建筑门窗" else "#2b7bb9"), lw=(1.0 if lay == "01-原建筑墙、柱" else 0.6))
for q, lay in A28:
    xs, ys = zip(*[g28(*p) for p in q])
    ax.plot(xs, ys, color=("#555" if lay != "01-原建筑门窗" else "#2b7bb9"), lw=(1.0 if lay == "01-原建筑墙、柱" else 0.6))
for c in C26:
    x0, y0 = g26(c[0], c[1]); ax.add_patch(Rectangle((x0, y0), c[2] - c[0], c[3] - c[1], color="black", zorder=5))
for c in C28:
    x0, y0 = g28(c[0], c[1]); ax.add_patch(Rectangle((x0, y0), c[2] - c[0], c[3] - c[1], color="black", zorder=5))

# 两栋之间的围墙：整道拆除（11-17「中间那个外墙要完完全全的拆除」）
ax.add_patch(Rectangle((XL[0], N26), XL[1] - XL[0], W_T, facecolor="#ffebee", edgecolor="#d32f2f", ls="--", lw=1.0, hatch="xx", zorder=3))
ax.text(0.4, N26 + W_T + 0.15, "中间这道围墙整道拆除（实测 lx 0–33.05，约 33 m，厚 0.20），两栋之间成一个院子", fontsize=9.5, color="#c62828", zorder=9)
ax.text(26.0, 2.45, "室外厕所（贴着原围墙，\n后墙保留或另砌）", fontsize=8.5, color="#6d4c41", ha="right", va="top", zorder=9)

# 连廊、两头门洞
ax.add_patch(Rectangle((LINK[0], 0), LINK[1] - LINK[0], GAP, facecolor="#43a047", alpha=0.25, edgecolor="#2e7d32", lw=1.4, zorder=6))
ax.add_patch(Rectangle((DOOR[0], 0), DOOR[1] - DOOR[0], GAP, facecolor="none", edgecolor="#2e7d32", ls="--", lw=0.9, zorder=6))
ax.plot([(LANE_IN + LANE_OUT) / 2] * 2, [0.3, GAP - 0.3], color="#2e7d32", lw=0.8, ls=(0, (6, 4)), zorder=7)
for y in (-0.3, GAP - 0.2):
    ax.add_patch(Rectangle((DOOR[0], y), DOOR[1] - DOOR[0], 0.5, facecolor="#2e7d32", zorder=8))
ax.annotate("", xy=(LANE_IN, GAP * 0.86), xytext=(LANE_IN, GAP * 0.14), arrowprops=dict(arrowstyle="->", color="#1b5e20", lw=1.6), zorder=9)
ax.annotate("", xy=(LANE_OUT, GAP * 0.14), xytext=(LANE_OUT, GAP * 0.86), arrowprops=dict(arrowstyle="->", color="#1b5e20", lw=1.6), zorder=9)
ax.text(LANE_IN, GAP * 0.27, "满箱\n去 28栋", fontsize=8.5, color="#1b5e20", ha="center", va="center", zorder=10, bbox=dict(boxstyle="round,pad=0.15", fc="#e8f5e9", ec="none"))
ax.text(LANE_OUT, GAP * 0.27, "空箱\n回 26栋", fontsize=8.5, color="#1b5e20", ha="center", va="center", zorder=10, bbox=dict(boxstyle="round,pad=0.15", fc="#e8f5e9", ec="none"))
ax.add_patch(Rectangle((WALK[0], 0), WALK[1] - WALK[0], GAP, facecolor="#ffe082", alpha=0.45, edgecolor="none", zorder=6))
ax.plot([WALK[1]] * 2, [0.15, GAP - 0.15], color="#f9a825", lw=2.2, zorder=7)
ax.annotate("", xy=(WALK[2], GAP * 0.86), xytext=(WALK[2], GAP * 0.14), arrowprops=dict(arrowstyle="->", color="#e65100", lw=1.6, ls="--"), zorder=9)
ax.text(WALK[2], GAP * 0.62, "地牛 /\n人行道", fontsize=8.5, color="#bf360c", ha="center", va="center", zorder=10, bbox=dict(boxstyle="round,pad=0.15", fc="#fff8e1", ec="none"))
ax.text(LINK[1] + 0.3, GAP * 0.42, "AGV 连廊（带顶棚）\n宽约 %.2f m（最大）：两条 AMR 车道 + 地牛 / 人行道\n门洞 %.2f m，长约 %.1f m；黄线 = 建议护栏" % (LINK[1] - LINK[0], DOOR[1] - DOOR[0], GAP),
        fontsize=9.5, color="#1b5e20", va="center", zorder=9, bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#2e7d32", lw=0.6))
ax.annotate("28栋门洞 lx %.2f–%.2f：\n南墙现成窗洞（14.15–15.92）拆到地面，\n往东开到离柱（lx 17.32）0.2 m、往西到 12.87" % DOOR,
            xy=(DOOR[0], GAP + 0.1), xytext=(DOOR[0] - 0.6, GAP - 4.1), fontsize=9.5, color="#1b5e20", ha="right",
            arrowprops=dict(arrowstyle="->", color="#2e7d32", lw=1))
ax.annotate("26栋门洞 lx %.2f–%.2f（新开）\n货梯井东墙 lx 12.67 和柱 lx 17.67 之间，\n两扇高窗和窗间墙全部开掉" % DOOR,
            xy=(DOOR[0], 0.05), xytext=(DOOR[0] - 0.6, 1.0), fontsize=9.5, color="#1b5e20", ha="right",
            arrowprops=dict(arrowstyle="->", color="#2e7d32", lw=1))

# 28栋 AMR 间：车位、车道、输送线
P = lambda lx, ly: g28(lx, ly)
x0, y0 = P(CONV[0], CONV[2])
ax.add_patch(Rectangle((x0, y0), CONV[1] - CONV[0], CONV[3] - CONV[2], facecolor="#ffb74d", edgecolor="#e65100", lw=1.0, zorder=7))
ax.add_patch(Rectangle((x0, y0), CONV_OLD_X0 - CONV[0], CONV[3] - CONV[2], facecolor="none", edgecolor="#bf360c", hatch="///", lw=0, zorder=8))
ax.text(P(19.4, 0)[0], P(0, CONV[3] + 0.22)[1], "入库输送线 lx %.2f–%.1f（%.1f m）：西头接长 %.2f m（斜线段）" % (CONV[0], CONV[1], CONV[1] - CONV[0], CONV_OLD_X0 - CONV[0]),
        fontsize=9, color="#bf360c", ha="center", zorder=9)
for bx in BAYS + SPARE:
    x0, y0 = P(bx - 0.45, BAY_Y[0])
    sp = bx in SPARE
    ax.add_patch(Rectangle((x0, y0), 0.9, BAY_Y[1] - BAY_Y[0], facecolor=("none" if sp else "#90caf9"), edgecolor="#1565c0", ls=(":" if sp else "-"), lw=1.0, zorder=8))
xa, ya = P(BAYS[-1], LANE_Y); xb, _ = P(DROP, LANE_Y)
ax.plot([xa, xb], [ya, ya], color="#1565c0", lw=1.0, ls="--", zorder=8)
ax.text(P(10.96, 0)[0], P(0, 2.5)[1], "AMR 充电车位 ×3（门洞加宽后西移一格，没有预留车位）", fontsize=8, color="#0d47a1", ha="center", va="center", zorder=9, bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))
ax.plot(*P(DROP, LANE_Y), marker="o", color="#e65100", ms=5, zorder=9)
ax.annotate("放箱点对着西边车道：进门直走到输送线\n放满箱、取空箱，掉头从东边车道出去", xy=P(DROP, LANE_Y), xytext=P(18.5, 2.75), fontsize=8.5, color="#e65100", zorder=9,
            arrowprops=dict(arrowstyle="->", color="#e65100", lw=0.8))

# 院墙对位的依据（西头两处在图里；东头那处在图外，见说明）
ev = dict(color="#c2185b", lw=2.2, zorder=9)
ax.plot([0, 0], [0, N26], **ev)
ax.plot([D, D], [GAP - 1.22, GAP], **ev)
ax.annotate("① 26栋图：院子西边线从 26栋西北角\n一直拉到原围墙（lx 0）", xy=(0, N26 * 0.62), xytext=(0.45, 0.35), fontsize=8.5, color="#c2185b",
            arrowprops=dict(arrowstyle="->", color="#c2185b", lw=0.9))
ax.annotate("② 28栋外墙图：院墙从 28栋西南角往南出去，\n和西墙齐平（lx 0–0.20）", xy=(0.1, GAP - 0.6), xytext=(0.45, GAP - 3.0), fontsize=8.5, color="#c2185b",
            arrowprops=dict(arrowstyle="->", color="#c2185b", lw=0.9))

# 房间名、楼名
for (lx, ly, s) in ((4.5, 48.4, "西北楼梯"), (10.9, 48.4, "货梯"), (22.0, 48.4, "注塑车间")):
    x, y = g26(lx, ly); ax.text(x, y, s, fontsize=9.5, ha="center", color="#333")
for (lx, ly, s) in ((4.3, 2.0, "西南楼梯"), (12.0, 3.25, "AMR 间"), (22.0, 1.9, "配电房（不能拆）")):
    x, y = g28(lx, ly); ax.text(x, y, s, fontsize=9.5, ha="center", color="#333")
ax.text(0.3, -2.55, "26栋 1F 北端", fontsize=12, weight="bold", color="#0d47a1")
ax.text(0.3, GAP + 5.0, "28栋 1F 南端", fontsize=12, weight="bold", color="#0d47a1")
# 尺寸：两栋端墙间距
ax.annotate("", xy=(7.4, 0), xytext=(7.4, GAP), arrowprops=dict(arrowstyle="<->", color="#6a1b9a", lw=0.9))
ax.text(7.55, 2.35, "两栋端墙相距约 %.2f m" % GAP, fontsize=9, color="#6a1b9a", va="center", ha="left", rotation=90)
ax.set_xlim(*XL); ax.set_ylim(*YL)
ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
for s_ in ax.spines.values():
    s_.set_color("#bbb")

fig.text(0.03, 0.977, "26栋—28栋 1F 连廊：按装修公司实测图定的方案（11-19 加宽到最大 4.65 m）", fontsize=19, weight="bold")
fig.text(0.03, 0.958, "几何取自匠芯装饰《凯颜集团稔田厂区项目》V.1（2026.11.13）实测原始平面图、外墙平面图和布置图；两栋按院墙对位（西墙对齐）。"
         "单位 m，lx 从各自西墙外皮往东量。2026-11-19", fontsize=10.5, color="#444")
fig.text(0.03, 0.941, "图例：绿 = 连廊、两头门洞和两条 AMR 车道；黄 = 地牛 / 人行道；红色虚框 = 整道拆除的围墙；粉红粗线 = 用来对位的院墙；橙 = 入库输送线；蓝 = AMR 车位", fontsize=9.5, color="#555")
notes = [
    "说明",
    "1. 两栋怎么对位：两张图都画了两栋之间的院墙——26栋图上院子西边线从 26栋西墙一直拉到围墙，28栋图上院墙从 28栋西南角往南出去、和 28栋西墙齐平，"
    "东头两边只差 0.3 m（26栋 lx 33.05、28栋院墙外皮 lx 32.74；26栋比 28栋宽 0.36 m）。所以两栋西墙对齐；模型里原来按照片估的「28栋偏西 2 m」已改掉。",
    "2. 两栋端墙相距约 %.2f m。中间那道围墙（实测 lx 0–33.05，约 33 m，厚 0.20）整道拆除，两栋之间成一个院子，连廊约 %.1f m 长；"
    "26栋这边的室外厕所（lx 22.05–33.05）贴着原围墙，厕所后墙保留或另砌。" % (GAP, GAP),
    "3. 连廊宽度（11-19 加到最大）：直通只能做到 lx 12.67–17.32，约 4.65 m——西边是 26栋货梯井东墙、东边是 28栋南墙那根柱（后面是电房），两样都不能动。两头门洞 lx 12.87–17.12（4.25 m，"
    "两边各留 0.2 m 墙垛）。进、出各一条 AMR 车道不变（车宽 0.9 m，车道之间约 0.44 m）；西边多出约 1.6 m 做地牛 / 人行道，26栋 楼上的成品托走这里，和 AMR 车道之间建议做护栏。",
    "4. 28栋 AMR 间：入库输送线西头接长 1.84 m（8.2 → 10.0 m）对着西边车道，AMR 进门直走到输送线放箱、取空箱，掉头从东边车道出去；AMR 间里一次一台。"
    "充电车位在门洞西边 3 个（原来最东那个落进加宽后的门洞，整排西移一格，预留车位没了）。地牛从检修门（lx 13.1–14.35）出去，和地牛道正对。",
    "5. AMR 3 台、ACR 6 台不变。连廊地面按两头室内地坪找坡；两栋连通后门洞的防火分隔（防火卷帘 / 防火门）请消防设计确认；门洞加宽要结构工程师复核过梁。",
]
fig.text(0.03, 0.158, notes[0], fontsize=12.5, weight="bold")
for i, s in enumerate(notes[1:]):
    fig.text(0.03, 0.137 - i * 0.027, s, fontsize=10.2, color="#222", wrap=True, va="top")
fig.savefig(OUT, dpi=110)
print("saved", OUT, "GAP=%.2f" % GAP)
