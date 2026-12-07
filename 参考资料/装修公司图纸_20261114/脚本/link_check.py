# -*- coding: utf-8 -*-
"""连廊按实测核对图：26栋北端 + 两院之间 + 28栋南端，几何全部取自装修公司 DWG（转成的 DXF）。
坐标：X = 26栋局部 lx（从 26栋西墙外皮往东），Y = 从 26栋北墙外皮往北；28栋放在 Y = GAP 处，东西偏移 d（未知，两种情况各画一张）。"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
from sheets import SHEETS, msp, inside
from geom import ents, hatch_boxes

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
OUT = os.environ.get("LC_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "png", "link_check.png")

L26 = 50.07                    # 26栋长（外皮）
W_IN28 = 4.89                  # 28栋南墙外皮 → 围墙内皮（28-外墙图）
W_T = 0.20                     # 围墙厚
N26 = 4.87                     # 26栋北墙外皮 → 楼北那条线（26 布置图含室外）
GAP = N26 + W_T + W_IN28       # 两栋端墙外皮间距（假定是同一道围墙）
KEEP = {"01-原建筑墙、柱", "01-原建筑门窗", "03-平面门", "1-楼梯踏步", "toilet"}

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
        p = [(v.dxf.location[0], v.dxf.location[1]) for v in e.vertices]
        return [p]
    if t in ("ARC", "CIRCLE"):
        c, r = e.dxf.center, e.dxf.radius
        a0, a1 = (e.dxf.start_angle, e.dxf.end_angle) if t == "ARC" else (0, 360)
        if a1 < a0:
            a1 += 360
        n = max(6, int((a1 - a0) / 6))
        return [[(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]]
    return []

def collect(key, dlx, dly, keep_local):
    """取一张图里的线，转成该楼局部坐标 (lx, ly)；keep_local(lx, ly) 决定要不要。"""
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
print(len(A26_in), len(A26_out), len(A28), len(C26), len(C28))

def g26(lx, ly):
    return lx, ly - L26

def mk_g28(d):
    return lambda lx, ly: (lx + d, GAP + ly)

COL26_N = [c for c in C26 if c[3] > L26 - 0.6]              # 26栋北墙上的柱
COL28_S = [c for c in C28 if c[1] < 0.6 and c[0] > -0.1]    # 28栋南墙上的柱（不含门廊柱）

def panel(ax, d, title, band, door_note, extra=None):
    g28 = mk_g28(d)
    for q, lay in A26_in + A26_out:
        xs, ys = zip(*[g26(*p) for p in q])
        ax.plot(xs, ys, color=("#555" if lay != "01-原建筑门窗" else "#2b7bb9"), lw=(0.9 if lay == "01-原建筑墙、柱" else 0.5))
    for q, lay in A28:
        xs, ys = zip(*[g28(*p) for p in q])
        ax.plot(xs, ys, color=("#555" if lay != "01-原建筑门窗" else "#2b7bb9"), lw=(0.9 if lay == "01-原建筑墙、柱" else 0.5))
    for c in C26:
        x0, y0 = g26(c[0], c[1]); ax.add_patch(Rectangle((x0, y0), c[2] - c[0], c[3] - c[1], color="black", zorder=5))
    for c in C28:
        x0, y0 = g28(c[0], c[1]); ax.add_patch(Rectangle((x0, y0), c[2] - c[0], c[3] - c[1], color="black", zorder=5))
    # 围墙（两边各自量到的位置，假定是同一道）
    ax.add_patch(Rectangle((-6, N26), 42, W_T, facecolor="#c9b79c", edgecolor="#7a6a52", lw=0.8, zorder=3))
    ax.text(5.0, N26 + W_T + 0.12, "围墙（厚 0.20）", fontsize=9, color="#6b5a40")
    # 现模型：门洞 + 连廊（模型里 28栋在 26栋西边 2 m）
    if d == -2.0:
        ax.add_patch(Rectangle((14.0, 0), 1.75, GAP, facecolor="none", edgecolor="#999", ls="--", lw=1.2, zorder=6))
        ax.text(15.95, GAP * 0.62, "现模型连廊\nlx 14.0–15.75", fontsize=8, color="#777", ha="left")
        # 现模型 28栋门洞 lx 16.0–17.75 → 压柱
        ax.add_patch(Rectangle((16.0 + d, GAP - 0.05), 1.75, 0.35, facecolor="#e53935", alpha=0.55, zorder=7))
        ax.annotate("现模型 28栋门洞 lx 16.0–17.75\n实测柱在 lx 17.32–18.04，压柱 0.43 m",
                    xy=(17.5 + d, GAP + 0.15), xytext=(17.6, GAP - 2.3), fontsize=9, color="#c62828",
                    arrowprops=dict(arrowstyle="->", color="#c62828", lw=1))
    # 方案连廊
    x0, x1 = band
    ax.add_patch(Rectangle((x0, 0), x1 - x0, GAP, facecolor="#43a047", alpha=0.28, edgecolor="#2e7d32", lw=1.6, zorder=6))
    ax.add_patch(Rectangle((x0, -0.3), x1 - x0, 0.5, facecolor="#2e7d32", zorder=8))
    ax.add_patch(Rectangle((x0, GAP - 0.2), x1 - x0, 0.5, facecolor="#2e7d32", zorder=8))
    ax.text((x0 + x1) / 2, GAP * 0.30, "改后连廊\n宽 %.2f m\n长约 %.1f m" % (x1 - x0, GAP), fontsize=9, color="#1b5e20", ha="center", va="center", zorder=9,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#2e7d32", lw=0.6))
    ax.annotate(door_note[0], xy=(x0, GAP - 0.1), xytext=(x0 - 0.5, GAP - 2.9), fontsize=9, color="#1b5e20", ha="right",
                arrowprops=dict(arrowstyle="->", color="#2e7d32", lw=1))
    ax.annotate(door_note[1], xy=(x0, 0.1), xytext=(x0 - 0.5, 1.0), fontsize=9, color="#1b5e20", ha="right",
                arrowprops=dict(arrowstyle="->", color="#2e7d32", lw=1))
    if extra:
        extra(ax)
    # 房间名
    for (lx, ly, s) in ((4.5, 47.6, "西北楼梯"), (10.9, 48.2, "货梯"), (22.0, 47.0, "注塑车间（敞开）")):
        x, y = g26(lx, ly); ax.text(x, y, s, fontsize=9, ha="center", color="#333")
    for (lx, ly, s) in ((4.3, 2.0, "西南楼梯"), (13.3, 1.5, "AMR 间"), (22.0, 1.9, "配电房（不能拆）"), (-2.2, -0.5, "门廊")):
        x, y = g28(lx, ly); ax.text(x, y, s, fontsize=9, ha="center", color="#333")
    x, y = g26(27.6, 52.35); ax.text(x, y, "室外厕所", fontsize=8.5, ha="center", color="#333")
    ax.text(-5.6, -1.0, "26栋 1F 北端", fontsize=11, weight="bold", color="#0d47a1")
    ax.text(-5.6, GAP + 6.3, "28栋 1F 南端", fontsize=11, weight="bold", color="#0d47a1")
    # 尺寸：两栋间距
    xd = -2.2
    for (ya, yb, s) in ((0, N26, "%.2f" % N26), (N26 + W_T, GAP, "%.2f" % W_IN28)):
        ax.annotate("", xy=(xd, ya), xytext=(xd, yb), arrowprops=dict(arrowstyle="<->", color="#6a1b9a", lw=0.9))
        ax.text(xd + 0.2, (ya + yb) / 2, s, fontsize=9, color="#6a1b9a", va="center")
    ax.annotate("", xy=(-4.2, 0), xytext=(-4.2, GAP), arrowprops=dict(arrowstyle="<->", color="#6a1b9a", lw=0.9))
    ax.text(-4.4, GAP / 2, "约 %.2f" % GAP, fontsize=9, color="#6a1b9a", va="center", ha="right", rotation=90)
    ax.set_xlim(-6, 36); ax.set_ylim(-7.5, GAP + 7.8)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#bbb")
    ax.set_title(title, fontsize=13, loc="left", pad=8)

fig = plt.figure(figsize=(16, 21.5))
axA = fig.add_axes([0.03, 0.548, 0.94, 0.385])
axB = fig.add_axes([0.03, 0.128, 0.94, 0.385])
fig.text(0.03, 0.976, "26栋—28栋 1F 连廊：按装修公司实测图核对", fontsize=19, weight="bold")
fig.text(0.03, 0.959, "几何取自匠芯装饰《凯颜集团稔田厂区项目》V.1（2026.11.13）实测原始平面图和外墙平面图；两栋是分开的两张图，两栋东西方向的相对位置图上没有。"
         "单位 m，lx 从各自西墙外皮往东量。", fontsize=10.5, color="#444")

# A：按模型现在的相对位置（照片定位，28栋偏西 2 m）
dA = -2.0
bandA = (13.2, 14.95)
panel(axA, dA, "情况 A：按模型现在的相对位置（照片定位，28栋西墙在 26栋西墙以西约 2 m）→ 只能单车道",
      bandA, ("28栋门洞 lx %.2f–%.2f（宽 1.75）\n比现在往西挪 0.8 m，离柱 0.37 m；\n新开洞，现有窗洞 lx 14.15–15.92 对不上" % (bandA[0] - dA, bandA[1] - dA),
              "26栋门洞 lx %.2f–%.2f（宽 1.75）\n在货梯井（到 lx 约 12.7）和柱（lx 17.67）之间，\n占掉一扇高窗（窗台 1.8 m）" % bandA))

# B：两栋西墙对齐
dB = 0.0
bandB = (14.15, 15.92)
def extraB(ax):
    ax.add_patch(Rectangle((13.2, 0), 3.7, GAP, facecolor="none", edgecolor="#fb8c00", ls=":", lw=1.6, zorder=6))
    ax.text(16.95, GAP * 0.55, "这里还放得下双车道\n（约 3.7 m，lx 13.2–16.9）", fontsize=8.5, color="#e65100")
panel(axB, dB, "情况 B：如果两栋西墙基本对齐（图上有个线索：26栋楼北那条线东头在 lx 33.05，28栋院子东墙外皮在 lx 32.74，只差 0.3 m）→ 单、双车道都放得下",
      bandB, ("28栋门洞 lx 14.15–15.92：就是南墙现有的窗洞（宽 1.77），\n只要把窗台往下拆到地面，不用新开洞",
              "26栋门洞 lx 14.15–15.92（宽 1.77）\n在货梯井和柱之间，骑在两扇高窗中间的窗间墙上，\n两扇窗各占掉一部分"), extraB)

notes = [
    "核对结果",
    "1. 两栋间距：26栋北墙外 4.87 m 有一道墙线，28栋南墙外 4.89 m 是院子围墙（厚 0.20）；按同一道围墙算，两栋端墙相距约 %.2f m，和模型的 10 m 一致。"
    "模型里的围墙画在离 26栋 5.9 m 处，实际约 4.9 m，要挪约 1 m。" % GAP,
    "2. 现模型 28栋门洞（lx 16.0–17.75）压在实测柱上（柱 lx 17.32–18.04），无论哪种情况都要往西挪。",
    "3. 26栋北墙 lx 12.7–17.67 之间是实墙加两扇高窗，开 1.75 m 门洞两种情况都放得下；西边是货梯井，东边是柱。",
    "4. 两栋东西方向差多少，实测图给不了（两栋分画，没有总平面），这决定连廊能不能直着走、能不能做双车道。要现场量一个数：从 28栋西南墙角往南拉线到 26栋北墙，量它离 26栋西北墙角多远。",
    "5. 图上没有室外地坪标高；两栋室内地面差多少也要现场量（AMR 过连廊坡度要小）。",
    "6. 两栋间距约 10 m，连廊把两栋连起来以后，两头门洞要不要做防火卷帘 / 防火门，要请消防设计确认。",
]
fig.text(0.03, 0.108, notes[0], fontsize=12.5, weight="bold")
for i, s in enumerate(notes[1:]):
    fig.text(0.03, 0.089 - i * 0.0150, s, fontsize=10.2, color="#222", wrap=True)
fig.savefig(OUT, dpi=110)
print("saved", OUT, "GAP=%.2f" % GAP)
