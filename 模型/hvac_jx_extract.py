# -*- coding: utf-8 -*-
"""匠芯 11-30 施工图的六张「空调布置图」→ 楼内坐标的室内机、室外机、冷媒管连接关系，写 模型/hvac_jx_1130.json。
日期：2026-12-15

源文件（只读）：布局规划/报建图名加栋号_20261210/ 下两份「凯颜2x栋施工图1130_图名加栋号_20261210.pdf」，
26栋 第 21 / 44 / 67 页、28栋 第 16 / 31 / 48 页（1 起算）= 一、二、三层空调布置图。

做法（全部读 PDF 里的矢量线，不靠颜色，也不靠文字标签找机子）：
1. 对位：用 天车装修调整/fitlib.py 的 transform()，柱子填充方块 ↔ 楼内柱网，页面坐标换成楼内坐标
   （lx 东西向，0 = 西外墙；ly 南北向，0 = 南）。一层没有柱网数据，借用二层的。
2. 认符号：CAD 出图时一个图块的线是连着写进 PDF 的。按出图顺序把「连续、同线宽、外包不超过 20 pt」的描边路径归成一组：
   - 约 900 条路径、约 0.95 m 见方 = 天花机（四面出风内机）；
   - 约 140 条路径、约 0.90 × 0.35 m 的长条 = 室外机；
   - 26~28 条路径、约 1.15 × 0.70 m、贴外墙内侧 = 壁挂机符号连同它的手写体标注（「x 匹挂机」）。
   图块两头伸出去的短折线是接管的短头，剥出来算管线。
3. 认管线：空调这一层的东西在 PDF 里是挨着写的（第一台天花机 ~ 最后一台外机之后）。这个区间里不属于任何图块、
   长度 ≥ 1.2 pt 的黑色线段就是冷媒管。共线且断口 ≤ 2.5 pt 的并成一段（两根管交叉处图上画了断口），
   端点落在另一段上（≤ 1.5 pt）算三通，两段中间相交不算连通。连通的管段归成一个系统。
4. 连接关系：管网的端头落在外机外包 3 pt 以内 = 接这台外机；落在内机外包 1.5 pt 以内 = 接这台内机。
   端头悬空的，1.5 m 以内有没接管的内机就按最近的归属，系统里用 near 记下差多远，并在 notes 里写明（图上管线没画到位）。
5. 文字：内机型号（HVR-125QW 等）是文字对象，按距离配给最近的内机。外机旁的大字（10匹一拖二 …）和壁挂机的
   「x 匹挂机」是描边轮廓，不是文字对象，程序读不出字：脚本按字块的笔画路径数和外包尺寸归类（TEXT_SIG），
   字的内容是 2026-12-15 逐块放大看图抄的；壁挂机标注按位置对照 WALL_TEXT。归不了类的字块写 null 并记进 notes。
6. 每层出一张核对图（原页渲染 + 提取结果），存到 CHECK_DIR。
7. 对照：微信目录里 11-24 版的彩色空调图还在的话，用同一套办法读一遍（那一版图块和管线是蓝色），
   按位置（0.3 m 内）对上两版的机子，把不一致的地方写进各层 notes（「对照 11-24：…」）。以 11-30 为准，11-24 只用来对照。

运行：python -X utf8 模型/hvac_jx_extract.py
"""
import os, sys, re, json, math, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "天车装修调整"))
from fitlib import transform, fitz, FU                    # noqa: E402  （import fitlib 会顺带读几个项目文件，正常）
from PIL import Image, ImageDraw, ImageFont               # noqa: E402

ROOT = os.path.dirname(HERE)
D1130 = os.path.join(ROOT, "布局规划", "报建图名加栋号_20261210")
PDF = {"26": os.path.join(D1130, "凯颜26栋施工图1130_图名加栋号_20261210.pdf"),
       "28": os.path.join(D1130, "凯颜28栋施工图1130_图名加栋号_20261210.pdf")}
PAGES = [("26栋1F", "26", 21), ("26栋2F", "26", 44), ("26栋3F", "26", 67),
         ("28栋1F", "28", 16), ("28栋2F", "28", 31), ("28栋3F", "28", 48)]
OUT = os.path.join(HERE, "hvac_jx_1130.json")
CHECK_DIR = os.environ.get("JX_CHECK_DIR", r"C:\Users\admin\AppData\Local\Temp\claude\s\104070254212\scratchpad\jx")
DPI = 200                                                  # 和 fitlib 一致，transform() 返回的 P() 按 200 dpi 出像素

RUN_LIM = 20.0        # pt，一个图块的外包上限
PIPE_MIN = 1.2        # pt，短于这个的零碎线不算管线（外机图块第一笔 0.84 pt 会混在管线路径里）
GAP = 2.5             # pt，共线管段的断口（交叉处的让位）
TOL = 1.5             # pt，端点吸附
OUT_TOL = 3.0         # pt，管端到外机外包
NEAR_M = 1.5          # m，悬空端头按最近归属的上限

# 外机旁大字：按（笔画路径数范围, 宽 m, 高 m）归类；内容是人工看图抄的
L4 = ["10匹一拖二", "HVR-252WH", "制冷量：25.2KW", "功 率：7.2KW"]
TEXT_SIG = [
    dict(n=(137, 150), w=3.08, h=2.17, lines=L4, hp=10, kw_cool=25.2, kw_power=7.2, kind="full"),      # 11-30 版 141~144 条，11-24 版 147~148 条
    dict(n=(113, 119), w=3.08, h=1.57, lines=L4[1:], hp=None, kw_cool=25.2, kw_power=7.2, kind="no_hp_line"),
    dict(n=(48, 52), w=2.21, h=0.97, lines=L4[:2], hp=10, kw_cool=None, kw_power=None, kind="fragment"),
]
# 壁挂机旁的手写体标注（描边），人工看图抄的：层 → [(楼内坐标大致位置, 文字, 匹数)]
WALL_TEXT = {
    "26栋2F": [((21.1, 49.5), "2.0匹挂机", 2.0)],
    "26栋3F": [((21.1, 49.5), "2.0匹挂机", 2.0)],
    "28栋3F": [((0.55, 39.57), "1.5匹挂机", 1.5), ((0.55, 25.40), "1.5匹挂机", 1.5), ((0.55, 5.10), "2.0匹挂机", 2.0)],
}

# 人工看图补的说明（程序读不出来的）
MANUAL_NOTES = {
    "26栋1F": ["东墙外两块游离大字（「10匹一拖二 / HVR-252WH」）和 O03、O05 旁缺第一行的三行字，看上去是同一段四行字被拆开摆了；"
               "O04（只接 HUR-120QW 一台）旁边没有任何字"],
    "26栋2F": ["北墙壁挂机 S1 的机身跨在治具房 / 茶水间的隔墙线上（隔墙大约在 x = 20.9），约 0.8 m 在治具房一侧、约 0.4 m 在茶水间一侧"],
    "26栋3F": ["北墙壁挂机 S1 和二层同一位置：机身跨在治具房 / 茶水间的隔墙线上，大半在治具房一侧"],
    "28栋1F": ["一层柱子和借用的二层柱网不全一样，对位只配上 23 / 36 根；核对图上外墙和配上的柱子是对齐的，"
               "换算出的内机坐标和 11-24 版（另一种出图比例）差 0.02 m 以内"],
}

# 11-24 版（对照用，不在就跳过）
WX = r"D:\Program Files\xwechat_files\wxid_ew558i51yb5a22_15e4\msg\file\2026-11"
PDF_1124 = {"26": os.path.join(WX, "26栋凯颜空调布置图261124.pdf"), "28": os.path.join(WX, "凯颜空调布置图261124.pdf")}   # 各 3 页 = 一、二、三层
PIPE_1124 = (0.0, 0.5, 1.0)                                # 那一版的图块和管线是蓝色
# 11-24 版壁挂机的标注（绿色手写体描边），人工看图抄的
WALL_TEXT_1124 = {
    "26栋1F": [((22.53, 49.74), "2.0匹挂机")],
    "28栋1F": [((18.27, 47.03), "2.0匹EX防爆空调")],
    "28栋2F": [((22.26, 48.52), "2.0匹挂机")],
    "28栋3F": [((18.82, 48.52), "1.0匹挂机"), ((24.01, 48.52), "2.0匹挂机")],
}


# ---------- 基础 ----------
def U(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def rect_pt_dist(r, p):
    dx = max(r[0] - p[0], 0, p[0] - r[2])
    dy = max(r[1] - p[1], 0, p[1] - r[3])
    return math.hypot(dx, dy)


def rect_gap(a, b):
    dx = max(a[0] - b[2], 0, b[0] - a[2])
    dy = max(a[1] - b[3], 0, b[1] - a[3])
    return math.hypot(dx, dy)


def paths(pg, M):
    """页面上所有路径（坐标已乘页面旋转矩阵）"""
    out = []
    for i, d in enumerate(pg.get_drawings()):
        r = d["rect"] * M
        r.normalize()
        segs = []
        for it in d["items"]:
            if it[0] == "l":
                p, q = it[1] * M, it[2] * M
                segs.append(((p.x, p.y), (q.x, q.y)))
        out.append(dict(i=i, t=d["type"], w=round(d.get("width") or 0, 2),
                        col=tuple(round(v, 2) for v in (d.get("color") or ())),
                        fill=tuple(round(v, 2) for v in (d.get("fill") or ())),
                        r=(r.x0, r.y0, r.x1, r.y1), segs=segs, nit=len(d["items"])))
    return out


def runs(ps):
    """按出图顺序，把连续、同线宽、外包不超过 RUN_LIM 的描边路径归成一组"""
    out, cur = [], None
    for p in ps:
        ok = p["t"] == "s"
        if cur and ok and p["w"] == cur["w"]:
            u = U(cur["r"], p["r"])
            if u[2] - u[0] <= RUN_LIM and u[3] - u[1] <= RUN_LIM:
                cur["r"] = u
                cur["ps"].append(p)
                continue
        if cur:
            out.append(cur)
            cur = None
        if ok:
            cur = dict(r=p["r"], ps=[p], w=p["w"])
    if cur:
        out.append(cur)
    return out


def peel(run):
    """图块头尾伸出去的短折线（接管短头）剥掉，返回剥出来的路径"""
    out = []
    again = True
    while again and len(run["ps"]) > 20:
        again = False
        for idx in (-1, 0):
            p = run["ps"][idx]
            if not p["segs"] or p["nit"] > 3 or max(math.dist(a, b) for a, b in p["segs"]) < 2.0:
                continue
            rest = run["ps"][:-1] if idx == -1 else run["ps"][1:]
            r = rest[0]["r"]
            for q in rest[1:]:
                r = U(r, q["r"])
            o = run["r"]
            if max(r[0] - o[0], r[1] - o[1], o[2] - r[2], o[3] - r[3]) >= 1.0:
                run["ps"], run["r"] = rest, r
                out.append(p)
                again = True
                break
    return out


# ---------- 管网 ----------
def merge_collinear(segs):
    H, V, O = [], [], []
    for a, b in segs:
        if abs(a[1] - b[1]) <= 0.3:
            H.append([(a[1] + b[1]) / 2, min(a[0], b[0]), max(a[0], b[0])])
        elif abs(a[0] - b[0]) <= 0.3:
            V.append([(a[0] + b[0]) / 2, min(a[1], b[1]), max(a[1], b[1])])
        else:
            O.append((a, b))

    def m(lst):
        ch = True
        while ch:
            ch = False
            lst.sort()
            out = []
            for c, a, b in lst:
                for o in out:
                    if abs(o[0] - c) <= 0.3 and a <= o[2] + GAP and b >= o[1] - GAP:
                        o[1], o[2] = min(o[1], a), max(o[2], b)
                        ch = True
                        break
                else:
                    out.append([c, a, b])
            lst = out
        return lst
    return m(H), m(V), O


def network(segs):
    """管段 → 连通分量。返回 [dict(nodes={pt: set(pt)}, length)]，点是页面坐标（pt）"""
    H, V, O = merge_collinear(segs)
    for _ in range(3):                                           # 端点吸附到垂直方向的管段上（拐角 / 三通）
        for h in H:
            for k in (1, 2):
                for v in V:
                    if abs(h[k] - v[0]) <= TOL and v[1] - TOL <= h[0] <= v[2] + TOL:
                        h[k] = v[0]
                        v[1], v[2] = min(v[1], h[0]), max(v[2], h[0])
        for v in V:
            for k in (1, 2):
                for h in H:
                    if abs(v[k] - h[0]) <= TOL and h[1] - TOL <= v[0] <= h[2] + TOL:
                        v[k] = h[0]
                        h[1], h[2] = min(h[1], v[0]), max(h[2], v[0])
    R = lambda p: (round(p[0], 2), round(p[1], 2))
    lines = [(R((h[1], h[0])), R((h[2], h[0]))) for h in H] + [(R((v[0], v[1])), R((v[0], v[2]))) for v in V]
    ends = [e for ln in lines for e in ln]
    for a, b in O:                                               # 斜线：端点吸到最近的端点
        pts = []
        for e in (a, b):
            near = min(ends, key=lambda q: math.dist(q, e), default=None)
            pts.append(near if near and math.dist(near, e) <= TOL else R(e))
        lines.append(tuple(pts))
    ends = sorted({e for ln in lines for e in ln})
    adj = collections.defaultdict(set)
    for a, b in lines:
        L = math.dist(a, b)
        if L < 1e-6:
            continue
        on = [a, b]
        for e in ends:                                           # 别的管段端点落在这一段中间 → 在那里断开（三通）
            if e in (a, b):
                continue
            t = ((e[0] - a[0]) * (b[0] - a[0]) + (e[1] - a[1]) * (b[1] - a[1])) / (L * L)
            if 0 < t < 1 and math.dist(e, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))) <= 0.05:
                on.append(e)
        on.sort(key=lambda e: math.dist(e, a))
        for p, q in zip(on, on[1:]):
            if p != q:
                adj[p].add(q)
                adj[q].add(p)
    comps, seen = [], set()
    for n0 in sorted(adj):
        if n0 in seen:
            continue
        st, nodes = [n0], {}
        seen.add(n0)
        while st:
            n = st.pop()
            nodes[n] = adj[n]
            for q in adj[n]:
                if q not in seen:
                    seen.add(q)
                    st.append(q)
        length = sum(math.dist(p, q) for p in nodes for q in nodes[p]) / 2
        comps.append(dict(nodes=nodes, length=length))
    return comps


def polylines(nodes, root):
    """从 root 出发把管网走成若干条折线（主干走到头，支管从三通点另起一条）"""
    done, out = set(), []

    def walk(start, nxt):
        line = [start, nxt]
        done.add(frozenset((start, nxt)))
        while True:
            cur, prev = line[-1], line[-2]
            cand = [q for q in nodes[cur] if frozenset((cur, q)) not in done]
            if not cand:
                break
            d0 = (cur[0] - prev[0], cur[1] - prev[1])
            cand.sort(key=lambda q: -((q[0] - cur[0]) * d0[0] + (q[1] - cur[1]) * d0[1]) / (math.dist(q, cur) or 1))
            line.append(cand[0])
            done.add(frozenset((cur, cand[0])))
        out.append(line)
        for k in range(len(line)):                               # 沿线各点上没走过的支路
            while True:
                cand = [q for q in nodes[line[k]] if frozenset((line[k], q)) not in done]
                if not cand:
                    break
                walk(line[k], cand[0])

    while True:
        cand = [q for q in nodes[root] if frozenset((root, q)) not in done]
        if not cand:
            break
        walk(root, cand[0])
    res = []
    for line in out:                                             # 去掉同一直线上的中间点
        s = [line[0]]
        for k in range(1, len(line) - 1):
            a, b, c = s[-1], line[k], line[k + 1]
            if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-3:
                s.append(b)
        s.append(line[-1])
        res.append(s)
    return res


# ---------- 文字 ----------
def glyph_clusters(ps):
    """黑色「填充 + 描边」的字形轮廓，按间距 6 pt 聚成字块"""
    rs = [p for p in ps if p["t"] == "fs" and p["fill"] and p["fill"][0] < 0.05]
    par = list(range(len(rs)))

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a in range(len(rs)):
        ra = rs[a]["r"]
        ra = (ra[0] - 6, ra[1] - 6, ra[2] + 6, ra[3] + 6)
        for b in range(a + 1, len(rs)):
            rb = rs[b]["r"]
            if ra[0] <= rb[2] and rb[0] <= ra[2] and ra[1] <= rb[3] and rb[1] <= ra[3]:
                par[f(a)] = f(b)
    g = collections.defaultdict(list)
    for a in range(len(rs)):
        g[f(a)].append(rs[a])
    out = []
    for v in g.values():
        r = v[0]["r"]
        for p in v[1:]:
            r = U(r, p["r"])
        out.append(dict(r=r, n=len(v)))
    return out


def wall_of(lx, ly, W, D, tol=0.3):
    if lx < tol:
        return "W"
    if lx > W - tol:
        return "E"
    if ly < tol:
        return "S"
    if ly > D - tol:
        return "N"
    return None


# ---------- 一层 ----------
def extract(key, pdf, pn, pipe_col=(0.0, 0.0, 0.0), main=True):
    """main=True：11-30 版（出核对图、套用人工读的壁挂机标注）；False：拿 11-24 版对照用"""
    pg = fitz.open(pdf)[pn - 1]
    ck = key.replace("1F", "2F")                                 # 一层借用二层柱网
    P, Linv, (sx, sy), ncol, M = transform(pg, ck)
    S = (sx + sy) / 2                                            # pt / m
    sh = FU.CAD_UPPER[ck]["shell"]
    W, D = sh["W"], sh["D"]
    notes = []

    def loc(p):
        x, y = Linv(p[0], p[1])
        return [round(x, 2), round(y, 2)]

    def cen(r):
        return ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)

    ps = paths(pg, M)
    rs = runs(ps)
    cas = [r for r in rs if len(r["ps"]) >= 600]
    lo = min(r["ps"][0]["i"] for r in cas)
    peeled, blocks = [], []
    for r in rs:
        if r["ps"][0]["i"] < lo or len(r["ps"]) < 8:
            continue
        peeled += peel(r)
        n = len(r["ps"])
        a, b = sorted(((r["r"][2] - r["r"][0]) / S, (r["r"][3] - r["r"][1]) / S))
        c = Linv(*cen(r["r"]))
        if not (-2 < c[0] < W + 2 and -2 < c[1] < D + 2):
            continue                                             # 图框、图签里的东西
        if n >= 600 and a >= 0.8 and b <= 1.2:
            r["kind"] = "indoor"
        elif 100 <= n <= 220 and 0.3 <= a <= 0.42 and 0.8 <= b <= 1.0:
            r["kind"] = "outdoor"
        elif 20 <= n <= 40 and 0.6 <= a <= 0.8 and 1.05 <= b <= 1.25:
            r["kind"] = "wallunit"
        else:
            r["kind"] = "unknown"
        blocks.append(r)
    known = [r for r in blocks if r["kind"] != "unknown"]
    hi = max(r["ps"][-1]["i"] for r in known)
    # 空调这一层写完以后紧跟着的是图框（一条几乎占满整页的路径）；最后一个图块到图框之间还夹着外机大字和几段管线
    while hi + 1 < len(ps) and not (ps[hi + 1]["r"][2] - ps[hi + 1]["r"][0] > 900 and ps[hi + 1]["r"][3] - ps[hi + 1]["r"][1] > 500):
        hi += 1
    blocks = [r for r in blocks if r["ps"][0]["i"] <= hi]
    for r in blocks:
        if r["kind"] == "unknown":
            notes.append("空调图层里有一个没认出来的图块：%d 条路径，%.2f × %.2f m，中心 %s" % (
                len(r["ps"]), (r["r"][3] - r["r"][1]) / S, (r["r"][2] - r["r"][0]) / S, loc(cen(r["r"]))))
    inblk = {p["i"] for r in blocks for p in r["ps"]}

    # 管线
    segs = []
    for p in ps[lo:hi + 1]:
        if p["i"] in inblk or p["t"] != "s" or p["col"] != pipe_col:
            continue
        segs += [(a, b) for a, b in p["segs"] if math.dist(a, b) >= PIPE_MIN]
    comps = [c for c in network(segs)]

    ind = sorted([r for r in blocks if r["kind"] == "indoor"], key=lambda r: (-round(Linv(*cen(r["r"]))[1], 1), Linv(*cen(r["r"]))[0]))
    outd = [r for r in blocks if r["kind"] == "outdoor"]
    wal = [r for r in blocks if r["kind"] == "wallunit"]
    for r in outd:
        r["c"] = Linv(*cen(r["r"]))
        r["wall"] = wall_of(r["c"][0], r["c"][1], W, D)
        if r["wall"] is None:
            notes.append("外机符号 %s 不在外墙外侧，墙面认不出" % loc(cen(r["r"])))
    outd.sort(key=lambda r: ("WESN".find(r["wall"] or "N"), -r["c"][1] if r["wall"] in ("W", "E") else r["c"][0]))

    # 管端 ↔ 机子
    for c in comps:
        c["out"], c["in"], c["wall"], c["free"] = {}, {}, {}, []
        for n, nb in c["nodes"].items():
            end = len(nb) == 1
            hit = False
            for j, r in enumerate(outd):
                if end and rect_pt_dist(r["r"], n) <= OUT_TOL:
                    c["out"].setdefault(j, n)
                    hit = True
            for j, r in enumerate(ind):
                if rect_pt_dist(r["r"], n) <= (TOL if end else 0):
                    c["in"].setdefault(j, n)
                    hit = True
            for j, r in enumerate(wal):
                if end and rect_pt_dist(r["r"], n) <= TOL:
                    c["wall"].setdefault(j, n)
                    hit = True
            if end and not hit:
                c["free"].append(n)
    used = {j for c in comps for j in c["in"]}
    near = {}
    for j, r in enumerate(ind):                                  # 没接上管的内机：找 1 m 内最近的悬空管端
        if j in used:
            continue
        best = None
        for c in comps:
            for n in c["free"]:
                d = rect_pt_dist(r["r"], n) / S
                if d <= NEAR_M and (best is None or d < best[0]):
                    best = (d, c, n)
        if best:
            best[1]["in"][j] = best[2]
            best[1]["free"].remove(best[2])
            near[j] = best[0]

    # 内机文字标签
    words = []
    for w in pg.get_text("words"):
        r = fitz.Rect(w[:4]) * M
        r.normalize()
        words.append((w[4], ((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2), w[5], w[6]))
    models = [w for w in words if re.fullmatch(r"H[VU]R-\d+QW", w[0])]
    subs = [w for w in words if re.search(r"匹变频天花机", w[0])]
    pairs = sorted((math.dist(m[1], cen(r["r"])), mi, j) for mi, m in enumerate(models) for j, r in enumerate(ind))
    lab, mused = {}, set()
    for d, mi, j in pairs:
        if d / S > 1.6 or mi in mused or j in lab:
            continue
        lab[j] = models[mi]
        mused.add(mi)
    for mi, m in enumerate(models):
        if mi not in mused:
            notes.append("型号文字 %s 在 %s，1.6 m 内没有内机符号" % (m[0], loc(m[1])))
    indoor = []
    for j, r in enumerate(ind):
        m = lab.get(j)
        sub = None
        if m:
            s2 = min(subs, key=lambda w: math.dist(w[1], m[1]), default=None)
            if s2 and math.dist(s2[1], m[1]) / S <= 0.6:
                sub = s2[0]
        hp = None
        if sub:
            g = re.search(r"([\d.]+)\s*匹", sub)
            hp = float(g.group(1)) if g else None
            hp = int(hp) if hp is not None and hp == int(hp) else hp
        x, y = loc(cen(r["r"]))
        indoor.append(dict(id="I%02d" % (j + 1), x=x, y=y, label=m[0] if m else None, hp=hp, label_sub=sub))
        if not m:
            notes.append("内机 I%02d（%.2f, %.2f）旁边没有型号文字，label / hp 记 null" % (j + 1, x, y))

    # 外机旁的大字
    others = []
    otext = {}
    for g in glyph_clusters(ps):
        if g["n"] < 30:
            continue
        w_m, h_m = (g["r"][2] - g["r"][0]) / S, (g["r"][3] - g["r"][1]) / S
        c = Linv(*cen(g["r"]))
        if not (-5 < c[0] < W + 5 and -5 < c[1] < D + 5):
            continue
        gaps = sorted((rect_gap(g["r"], r["r"]) / S, j) for j, r in enumerate(outd + wal))
        sig = next((t for t in TEXT_SIG if t["n"][0] <= g["n"] <= t["n"][1] and abs(w_m - t["w"]) < 0.1 and abs(h_m - t["h"]) < 0.1), None)
        if sig is None:
            if gaps and gaps[0][0] <= 1.5:
                notes.append("外机旁有一块没归类的大字：%d 条笔画路径，%.2f × %.2f m，中心 %s，内容没读" % (g["n"], w_m, h_m, loc(cen(g["r"]))))
            continue
        gaps = [(d, j) for d, j in gaps if j < len(outd)]
        if sig["kind"] == "fragment" or not gaps or gaps[0][0] > 1.0:
            x, y = loc(cen(g["r"]))
            others.append(dict(type="游离大字", x=x, y=y, text=sig["lines"],
                               desc="不挨着任何外机的大字（最近的外机在 %.1f m 外）" % (gaps[0][0] if gaps else -1)))
            continue
        d, j = gaps[0]
        if j in otext:
            notes.append("外机（%.2f, %.2f）旁边有两块大字，只记了近的一块" % tuple(loc(cen(outd[j]["r"]))))
            continue
        otext[j] = sig
        if len(gaps) > 1 and gaps[1][0] <= 1.0:
            a, b = loc(cen(outd[j]["r"])), loc(cen(outd[gaps[1][1]]["r"]))
            notes.append("大字块 %s 夹在两台外机之间：离 %s %.2f m，离 %s %.2f m，按近的记" % (loc(cen(g["r"])), a, d, b, gaps[1][0]))

    # 分系统
    split_out, systems, splits = set(), [], []
    for c in comps:
        if c["wall"] and c["out"] and not c["in"]:
            jo, jw = next(iter(c["out"])), next(iter(c["wall"]))
            split_out.add(jo)
            splits.append((jo, jw, c))
    oid, k = {}, 0
    for j in range(len(outd)):
        if j not in split_out:
            k += 1
            oid[j] = "O%02d" % k
    outdoor = []
    for j, r in enumerate(outd):
        if j in split_out:
            continue
        x, y = loc(cen(r["r"]))
        t = otext.get(j)
        outdoor.append(dict(id=oid[j], x=x, y=y, wall=r["wall"], text=t["lines"] if t else None,
                            hp=t["hp"] if t else None, kw_cool=t["kw_cool"] if t else None, kw_power=t["kw_power"] if t else None))
        if t and t["kind"] == "no_hp_line":
            notes.append("外机 %s 旁的大字只有三行（HVR-252WH / 制冷量 / 功率），没有「10匹一拖二」那一行，hp 记 null" % oid[j])
    conn_out = set()
    for c in comps:
        if any(c is s[2] for s in splits):
            continue
        outs = [j for j in c["out"] if j not in split_out]
        if not outs:
            if c["length"] / S >= 0.5 or c["in"]:
                n0 = min(c["nodes"])
                notes.append("有一段管线没接到外机：长 %.1f m，起点 %s，接内机 %s" % (
                    c["length"] / S, loc(n0), [indoor[j]["id"] for j in sorted(c["in"])]))
                systems.append(dict(outdoor=None, indoor=[indoor[j]["id"] for j in sorted(c["in"])],
                                    route=[[loc(p) for p in ln] for ln in polylines(c["nodes"], n0)]))
            continue
        if len(outs) > 1:
            notes.append("一个管网上接了 %d 台外机：%s，只按第一台记系统" % (len(outs), [oid[j] for j in outs]))
        jo = outs[0]
        conn_out.add(jo)
        ids = [indoor[j]["id"] for j in sorted(c["in"])]
        sysd = dict(outdoor=oid[jo], indoor=ids, route=[[loc(p) for p in ln] for ln in polylines(c["nodes"], c["out"][jo])])
        nr = {indoor[j]["id"]: round(near[j], 2) for j in sorted(c["in"]) if j in near}
        if nr:
            sysd["near"] = nr                                    # 管线没画到位、按最近归属的内机：离管端多少米
        systems.append(sysd)
        for j in sorted(c["in"]):
            if j in near:
                notes.append("内机 %s 没有管线画到位：%s 的管线端头 %s 离它 %.2f m 就断了，按最近归到这个系统（systems 里记在 near）" % (
                    indoor[j]["id"], oid[jo], loc(c["in"][j]), near[j]))
        for n in c["free"]:
            notes.append("%s 的管网有一个悬空端头 %s，%.1f m 内没有内机" % (oid[jo], loc(n), NEAR_M))
        t = otext.get(jo)
        if t and t["hp"] == 10 and len(ids) != 2:
            notes.append("%s 旁边写「10匹一拖二」，但管线只接了 %d 台内机（%s）" % (oid[jo], len(ids), "、".join(ids) or "无"))
        if not t and len(ids) == 2:
            notes.append("%s 接了 2 台内机（%s），但旁边没有「10匹一拖二」大字" % (oid[jo], "、".join(ids)))
    for j in range(len(outd)):
        if j not in conn_out and j not in split_out:
            notes.append("外机 %s 没有管线接出来" % oid[j])
    got = {i for s in systems for i in s["indoor"]}
    for u in indoor:
        if u["id"] not in got:
            notes.append("内机 %s（%.2f, %.2f）没有管线接到" % (u["id"], u["x"], u["y"]))
    systems.sort(key=lambda s: s["outdoor"] or "ZZ")

    # 壁挂机（分体机）
    wt = list(WALL_TEXT.get(key, [])) if main else []
    done_w = set()
    for k, (jo, jw, c) in enumerate(sorted(splits, key=lambda s: -Linv(*cen(wal[s[1]]["r"]))[1]), 1):
        done_w.add(jw)
        r = wal[jw]
        cw = Linv(*cen(r["r"]))
        wl = outd[jo]["wall"]
        # 图块 = 贴墙的机身 + 朝室内一侧的标注字；沿墙的法线方向找最大的空隙，把机身分出来
        ax = 1 if wl in ("W", "E") else 0                        # 页面坐标里的法线轴：W / E 墙 → 页面 y，N / S 墙 → 页面 x
        iv = sorted((p["r"][ax], p["r"][ax + 2]) for p in r["ps"])
        cut, gapmax, end = None, 0.3, iv[0][1]
        for a, b in iv[1:]:
            if a - end > gapmax:
                gapmax, cut = a - end, (a + end) / 2
            end = max(end, b)
        body = r["r"]
        if cut is not None:
            oc = cen(outd[jo]["r"])[ax]
            side = [p for p in r["ps"] if (cen(p["r"])[ax] < cut) == (abs(iv[0][0] - oc) < abs(end - oc))]
            body = side[0]["r"]
            for p in side[1:]:
                body = U(body, p["r"])
        txt = min(wt, key=lambda t: math.dist(t[0], cw), default=None)
        if txt and math.dist(txt[0], cw) > 1.0:
            txt = None
        if txt:
            wt.remove(txt)
        else:
            notes.append("壁挂机 S%d 的标注没有人工读数，text 记 null" % k)
        xi, yi = loc(cen(body))
        xo, yo = loc(cen(outd[jo]["r"]))
        others.append(dict(type="壁挂分体机", id="S%d" % k, text=txt[1] if txt else None, hp=txt[2] if txt else None,
                           indoor=dict(x=xi, y=yi), outdoor=dict(x=xo, y=yo, wall=wl),
                           route=[[loc(p) for p in ln] for ln in polylines(c["nodes"], c["out"][jo])],
                           desc="%s 外墙内侧挂一台壁挂内机，正对的墙外是它的外机（不在 outdoor 列表里），一根短管穿墙相连；标注是手写体描边，人工读图" % wl))
    for jw, r in enumerate(wal):
        if jw not in done_w:
            x, y = loc(cen(r["r"]))
            others.append(dict(type="壁挂机符号（没连上外机）", x=x, y=y))
            notes.append("壁挂机符号（%.2f, %.2f）没有管线连到外机" % (x, y))
    for t in wt:
        notes.append("WALL_TEXT 里 %s 附近没有认到壁挂机符号" % (t[0],))

    # 合计功率文字
    tot = [w for w in words if w[0] == "共"]
    for t in tot:
        line = [w for w in words if w[2] == t[2] and w[3] == t[3]] or [t]
        x, y = loc((sum(w[1][0] for w in line) / len(line), sum(w[1][1] for w in line) / len(line)))
        txt = " ".join(w[0] for w in line)
        others.append(dict(type="合计功率文字", x=x, y=y, text=txt, desc="图面右下角的大字（文字对象）"))
        g = re.search(r"([\d.]+)", txt.replace("共", ""))
        pw = [o["kw_power"] for o in outdoor if o["kw_power"]]
        if g and pw:
            same = abs(float(g.group(1)) - sum(pw)) < 0.05
            rest = [o["id"] for o in outdoor if not o["kw_power"]]
            notes.append("图上合计「%s」%s旁边带功率字样的 %d 台外机之和（%d × %.1f = %.1f KW）%s" % (
                txt, "= " if same else "≠ ", len(pw), len(pw), pw[0], sum(pw),
                ("；没带字的外机 %s 和壁挂机没算在里面" % "、".join(rest)) if rest else ""))
    if not tot:
        notes.append("这张图上没有「共 xx KW」的合计功率文字")

    res = dict(src="%s 第 %d 页" % (os.path.basename(pdf), pn),
               fit=dict(cols_matched=ncol, cols_total=len(FU.CAD_UPPER[ck]["columns"]), pt_per_m=round(S, 3), column_grid=ck, shell=[W, D]),
               indoor=indoor, outdoor=outdoor, systems=systems, others=others, notes=notes)
    if main:
        draw(key, pg, P, Linv, S, W, D, ck, ind, indoor, outd, oid, split_out, wal, comps, others)
    return res


# ---------- 核对图 ----------
def F(s):
    return ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", s)


def draw(key, pg, P, Linv, S, W, D, ck, ind, indoor, outd, oid, split_out, wal, comps, others):
    Z = DPI / 72
    pix = pg.get_pixmap(dpi=DPI)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    RED, BLUE, GREEN, MAG, ORG = (220, 0, 0, 255), (0, 80, 255, 255), (0, 170, 60, 200), (200, 0, 200, 255), (255, 140, 0, 150)
    box = lambda r, m=0: [r[0] * Z - m, r[1] * Z - m, r[2] * Z + m, r[3] * Z + m]
    # 楼的外形和柱子（由楼内坐标经 P() 画回去，用来核对对位）
    a, b = P(0, 0), P(W, D)
    d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=ORG, width=3)
    for c in FU.CAD_UPPER[ck]["columns"]:
        a, b = P(c[0], c[1]), P(c[2], c[3])
        d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=ORG, width=3)
    for c in comps:
        col = MAG if (c["wall"] and not c["in"]) else GREEN
        for p in c["nodes"]:
            for q in c["nodes"][p]:
                if p < q:
                    d.line([p[0] * Z, p[1] * Z, q[0] * Z, q[1] * Z], fill=col, width=7)
    for c in comps:                                              # 按最近归属的：管端到内机画一条橙色粗线
        for j, n in c["in"].items():
            if rect_pt_dist(ind[j]["r"], n) > TOL:
                r = ind[j]["r"]
                d.line([n[0] * Z, n[1] * Z, (r[0] + r[2]) / 2 * Z, (r[1] + r[3]) / 2 * Z], fill=(255, 120, 0, 255), width=7)
    for j, r in enumerate(ind):
        d.rectangle(box(r["r"], 5), outline=RED, width=5)
        u = indoor[j]
        d.text((r["r"][2] * Z + 8, r["r"][1] * Z - 30), u["id"] + ("" if u["label"] else " 无标签"), font=F(30), fill=RED)
    for j, r in enumerate(outd):
        col = MAG if j in split_out else BLUE
        d.rectangle(box(r["r"], 5), outline=col, width=5)
        if j not in split_out:
            x = r["r"][0] * Z
            y = r["r"][3] * Z + 6 if r["wall"] == "W" else r["r"][1] * Z - 40
            if r["wall"] == "S":
                x, y = r["r"][2] * Z + 8, r["r"][1] * Z
            d.text((x, y), oid[j], font=F(30), fill=BLUE)
    for r in wal:
        d.rectangle(box(r["r"], 4), outline=MAG, width=4)
    for o in others:
        if o["type"] == "壁挂分体机":
            x, y = P(o["indoor"]["x"], o["indoor"]["y"])
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=MAG)
            d.text((x + 30, y + 26), "%s %s" % (o["id"], o["text"]), font=F(28), fill=MAG)
        elif o["type"] in ("游离大字", "合计功率文字"):
            x, y = P(o["x"], o["y"])
            d.ellipse([x - 10, y - 10, x + 10, y + 10], outline=MAG, width=4)
    for u in indoor:                                             # JSON 里的坐标再经 P() 画回去的十字：应该落在红框正中
        x, y = P(u["x"], u["y"])
        d.line([x - 14, y, x + 14, y], fill=RED, width=3)
        d.line([x, y - 14, x, y + 14], fill=RED, width=3)
    im = Image.alpha_composite(im, ov).convert("RGB")
    im = im.crop((int(38 * Z), int(30 * Z), int(1153 * Z), int(714 * Z)))      # 去掉图签，只留图面
    bar = Image.new("RGB", (im.width, 90), (30, 34, 44))
    bd = ImageDraw.Draw(bar)
    bd.text((30, 18), "%s 空调布置图（匠芯 11-30）提取核对：红框 = 内机，蓝框 = 外机，绿线 = 冷媒管，紫 = 壁挂机 / 其他，橙细线 = 楼外形和柱网，橙粗线 = 管没画到位" % key, font=F(40), fill="white")
    res = Image.new("RGB", (im.width, im.height + 90), "white")
    res.paste(bar, (0, 0))
    res.paste(im, (0, 90))
    os.makedirs(CHECK_DIR, exist_ok=True)
    res.save(os.path.join(CHECK_DIR, "check_%s.png" % key.replace("栋", "-")))


# ---------- 和 11-24 版对照 ----------
def match(A, B, tol=0.3):
    """两组点按距离一一配对（tol 米以内）"""
    m, ub = {}, set()
    for d, i, j in sorted((math.dist(a, b), i, j) for i, a in enumerate(A) for j, b in enumerate(B)):
        if d > tol:
            break
        if i not in m and j not in ub:
            m[i] = j
            ub.add(j)
    return m


def compare(key, new, old):
    """11-30（new）和 11-24（old）同一层的提取结果比一遍，返回不一致的地方"""
    out = []
    xy = lambda u: (u["x"], u["y"])
    pos = lambda us: "、".join("(%.1f, %.1f)" % xy(u) for u in us) or "无"
    ni, oi, no, oo = new["indoor"], old["indoor"], new["outdoor"], old["outdoor"]
    mi = match([xy(u) for u in ni], [xy(u) for u in oi])
    mo = match([xy(u) for u in no], [xy(u) for u in oo])
    if len(mi) < 0.5 * max(len(ni), len(oi)):
        out.append("整层布置不一样：11-24 版内机 %d 台（%s），外机 %d 台（%s）；11-30 版内机 %d 台、外机 %d 台，位置只有 %d 台内机、%d 台外机对得上" % (
            len(oi), pos(oi), len(oo), "、".join("%s墙 %.1f" % (o["wall"], o["y"] if o["wall"] in ("W", "E") else o["x"]) for o in oo),
            len(ni), len(no), len(mi), len(mo)))
    else:
        add = [u for k, u in enumerate(ni) if k not in mi]
        gone = [u for k, u in enumerate(oi) if k not in mi.values()]
        if add or gone:
            out.append("内机：11-30 新出现 %s；11-24 有而 11-30 没有的在 %s" % ("、".join(u["id"] for u in add) or "无", pos(gone)))
        for k, j in sorted(mi.items()):
            if (ni[k]["label"], ni[k]["hp"]) != (oi[j]["label"], oi[j]["hp"]):
                out.append("内机 %s 的标签两版不同：11-24 是 %s（%s 匹），11-30 是 %s（%s 匹）" % (ni[k]["id"], oi[j]["label"], oi[j]["hp"], ni[k]["label"], ni[k]["hp"]))
        add = [u for k, u in enumerate(no) if k not in mo]
        gone = [u for k, u in enumerate(oo) if k not in mo.values()]
        if add or gone:
            out.append("外机：11-30 新出现 %s；11-24 有而 11-30 没有的在 %s" % ("、".join(u["id"] for u in add) or "无", pos(gone)))
        tn = [no[k]["id"] for k, j in sorted(mo.items()) if no[k]["text"] and not oo[j]["text"]]
        to = [no[k]["id"] for k, j in sorted(mo.items()) if oo[j]["text"] and not no[k]["text"]]
        if tn and not any(o["text"] for o in oo):
            out.append("11-24 版这一层的外机旁都没有大字，「10匹一拖二 …」是 11-30 才加上的（%s）" % "、".join(tn))
        elif tn or to:
            out.append("外机旁的大字：11-30 有而 11-24 没有的 %s；11-24 有而 11-30 没有的 %s" % ("、".join(tn) or "无", "、".join(to) or "无"))
        back = {oi[j]["id"]: ni[k]["id"] for k, j in mi.items()}                 # 11-24 的内机编号 → 11-30 的编号
        osys = {s["outdoor"]: s for s in old["systems"]}
        nsame = 0
        for s in new["systems"]:
            k = next((k for k, o in enumerate(no) if o["id"] == s["outdoor"]), None)
            if k is None or k not in mo:
                continue
            t = osys.get(oo[mo[k]]["id"])
            b = sorted(back.get(i, "（11-30 没有的一台）") for i in t["indoor"]) if t else []
            if sorted(s["indoor"]) != b:
                out.append("%s 带的内机两版不同：11-30 接 %s，11-24 接 %s" % (s["outdoor"], "、".join(s["indoor"]) or "无", "、".join(b) or "无"))
                continue
            nsame += 1
            onear = {back.get(i) for i in (t.get("near") or {})}
            for i, dist in (s.get("near") or {}).items():
                if i not in onear:
                    out.append("内机 %s：11-24 版 %s 的管线是画到机子上的，11-30 版少了最后一段，管端离机子 %.2f m" % (i, s["outdoor"], dist))
        if not add and not gone and len(mi) == len(ni) == len(oi) and nsame == len(new["systems"]):
            out.append("内机 %d 台、外机 %d 台的位置和「哪台外机带哪几台内机」两版一致" % (len(ni), len(no)))
    # 壁挂机
    nw = [(o["id"], (o["indoor"]["x"], o["indoor"]["y"])) for o in new["others"] if o["type"] == "壁挂分体机"]
    ow = [((o["indoor"]["x"], o["indoor"]["y"]), True) for o in old["others"] if o["type"] == "壁挂分体机"]
    ow += [((o["x"], o["y"]), False) for o in old["others"] if o["type"].startswith("壁挂机符号")]
    mw = match([p for _, p in nw], [p for p, _ in ow], 0.5)
    for k, (i, p) in enumerate(nw):
        if k not in mw:
            out.append("壁挂机 %s 是 11-30 新出现的，11-24 版同一位置没有" % i)
    for j, (p, has_out) in enumerate(ow):
        if j in mw.values():
            continue
        t = min(WALL_TEXT_1124.get(key, []), key=lambda t: math.dist(t[0], p), default=None)
        t = t[1] if t and math.dist(t[0], p) < 1.0 else "标注没读"
        out.append("11-24 版在 (%.1f, %.1f) 有一台壁挂机（标注「%s」，%s），11-30 版这个位置没有了" % (p[0], p[1], t, "画了外机" if has_out else "没画外机"))
    return out


def main():
    data = dict(src=dict(note="匠芯（广东匠芯装饰）11-30 版施工图里的空调布置图；坐标是楼内坐标：x = lx（东西向，0 = 西外墙），y = ly（南北向，0 = 南）",
                         files={b: os.path.basename(p) for b, p in PDF.items()},
                         pages={k: "%s栋施工图 第 %d 页" % (b, pn) for k, b, pn in PAGES},
                         made="2026-12-15 模型/hvac_jx_extract.py"))
    has24 = all(os.path.exists(p) for p in PDF_1124.values())
    data["src"]["compare_1124"] = ({b: os.path.basename(p) for b, p in PDF_1124.items()} if has24
                                   else "11-24 版空调图不在 %s，没有对照" % WX)
    for key, bld, pn in PAGES:
        r = extract(key, PDF[bld], pn)
        r["notes"] += MANUAL_NOTES.get(key, [])
        if has24:
            old = extract(key, PDF_1124[bld], int(key[3]), pipe_col=PIPE_1124, main=False)
            r["notes"] += ["对照 11-24：" + t for t in compare(key, r, old)]
        data[key] = r
        ni = len(r["indoor"])
        nl = sum(1 for u in r["indoor"] if u["label"])
        walls = collections.Counter(o["wall"] for o in r["outdoor"])
        n2 = sum(1 for s in r["systems"] if s["outdoor"] and len(s["indoor"]) == 2)
        n1 = sum(1 for s in r["systems"] if s["outdoor"] and len(s["indoor"]) == 1)
        nx = len(r["systems"]) - n1 - n2
        print("%s 对位 %d/%d 柱 | 内机 %d（有标签 %d / 无 %d）| 外机 %d %s | 系统 %d（一拖二 %d / 一拖一 %d / 其他 %d）| 其他 %s" % (
            key, r["fit"]["cols_matched"], r["fit"]["cols_total"], ni, nl, ni - nl, len(r["outdoor"]), dict(walls),
            len(r["systems"]), n2, n1, nx, [o.get("text") if o["type"] != "游离大字" else "游离大字" for o in r["others"]]))
        for n in r["notes"]:
            print("    ·", n)
    json.dump(data, open(OUT + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(OUT + ".tmp", OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
