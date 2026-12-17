# -*- coding: utf-8 -*-
"""匠芯 11-30 施工图的六张「插座布置图」和六张「开关连线图」→ 楼内坐标的插座、开关点位，写 模型/elec_jx_1130.json。
日期：2026-12-16

源文件（只读）：布局规划/报建图名加栋号_20261210/ 下两份「凯颜2x栋施工图1130_图名加栋号_20261210.pdf」。
页码不写死：每页图签里的图名是文字对象，按「26栋二层插座布置图」这样的图名找页（目录页上列了全部图名，不算）。

坐标口径和 hvac_jx_extract.py / hvac_jx_1130.json 一样：x = lx（东西向，0 = 西外墙外皮），y = ly（南北向，0 = 南），单位 m。
对位直接用 hvac_jx_extract 里的 transform()（柱子填充方块 ↔ 楼内柱网）；一层没有柱网数据，借用二层的。

做法（全部读 PDF 里的矢量线，不靠颜色）：
1. 插座符号：CAD 出图时一个图块的线是连着写进 PDF 的。一个插座图块 = 一串黑色小三角形填充（实心半圆）
   + 一条 1 段的描边（半圆顶点处的横线，长 L）+ 一条 6~14 段的描边（半圆弧）+ 一条 2 段的描边（长 L/2 的短柄 + 长 L 的平边）。
   按这个顺序认，四个方向都一样。
2. 插座贴墙的那一点：两栋楼的画法相反 —— 26栋是「短柄顶在墙上、半圆平边朝室内」，28栋是「半圆平边贴在墙上、短柄朝室内」。
   程序不按栋号写死，而是逐个看：短柄顶点、平边中点各自 0.5 pt（约 3 cm）以内有没有和平边平行的别的线（墙线、柱边、家具边），
   哪头贴线就取哪头；两头都贴或都不贴的，按本页多数的画法取，并记进 notes。x / y 就是贴墙的那一点（不是半圆中心）。
   ang = 插座朝向 = 从墙面指向室内的方向，楼内坐标里的角度：0 = 朝东，90 = 朝北，180 = 朝西，270 = 朝南。
3. 类型：图块后面紧跟着的「填充 + 描边」小路径是符号旁的字母（描边轮廓，不是文字对象）。把字母轮廓按图块方向摆正、
   按自己的外包归一化，和同一页图例里 A / B / K 三个字母的轮廓比（轮廓点的平均最近距离，四种镜像都试，取最小）。
   最像的那个 ≤ 0.025 且比第二像的至少小 0.015 才认，否则标 "?"。没有字母的 = 图例第 4 行「表示配合家私安装」= "F"；
   没有字母但 1 倍 L 以内有游离字形的也标 "?"。图例表里竖排的 4 个符号（在楼外）不算点位，只拿来当字母模板。
4. 预留电源：28栋的插座图上还有「圆圈里一道闪电」的符号，下面写着「预留电源」（文字对象），不在图例表里。
   按「22 段的描边路径、外包约 6 pt 见方」认圆圈，和最近的「预留电源」文字配对，圆心记进 reserved_power（不算插座）。
5. 开关符号：一个双圈实心圆点（一串黑色小三角形填充 + 内圈 + 外圈，三者同心），后面一条 2 段的描边 = 斜引线 + 线头的第一个短钩。
   其余的短钩按位置找（不靠出图顺序，见 find_switches()）。x / y 取圆点中心；gang = 引线上短钩的个数。
   图例表里只有单联（1 个钩）、双联（2 个钩）两种，但图上有画 3 个、4 个钩的，gang 照图上的钩数记 3 / 4 并写进 notes；数不出来记 null。
   图例表里竖排的 2 个符号（在楼外）不算点位。
6. 自检：点应该落在楼的外包以内；插座应该贴线（见 2），开关圆点外圈 0.6 pt 以内应该有别的线。
   另外把没归进任何图块的黑色小三角形填充按位置聚一遍，外包像插座半圆 / 开关圆点的记进 notes（可能是漏认的符号）。
7. 每层出核对图（原页渲染 + 提取结果），存到 CHECK_DIR：check_sock_26-1F.png、check_sw_26-1F.png。

图例表里的字是描边轮廓，程序读不出字：LEGEND_* 是 2026-12-16 逐页放大看图抄的。26栋插座图左下角的「插座点位的专项说明」是文字对象，程序直接读。

运行：python -X utf8 模型/elec_jx_extract.py
"""
import os, sys, re, json, math, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hvac_jx_extract as H                                # noqa: E402,F401  （顺带 import fitlib，会读几个项目文件，正常）
from hvac_jx_extract import paths, U, rect_gap, transform, fitz, FU, PDF   # noqa: E402
from PIL import Image, ImageDraw, ImageFont               # noqa: E402

OUT = os.path.join(HERE, "elec_jx_1130.json")
CHECK_DIR = os.environ.get("JX_CHECK_DIR", r"C:\Users\admin\AppData\Local\Temp\claude\s\104070254212\scratchpad\jxe")
DPI = 200                                                  # 和 fitlib 一致，transform() 返回的 P() 按 200 dpi 出像素
Z = DPI / 72
FLOORS = [("26栋1F", "26", "一"), ("26栋2F", "26", "二"), ("26栋3F", "26", "三"),
          ("28栋1F", "28", "一"), ("28栋2F", "28", "二"), ("28栋3F", "28", "三")]

D_OK, D_MARGIN = 0.025, 0.015                              # 字母轮廓比对的门槛（实测：同字母 ≤ 0.016，不同字母 ≥ 0.042）
TOUCH = 0.5                                                # pt，贴线自检的距离上限（约 3 cm）

# 图例（描边轮廓，人工看图抄的）。六张插座图的图例表内容相同，只有「数量」一栏不同
LEGEND_SOCK = {
    "A": "正五孔电源插座，安装高度 350mm（符号旁字母 A）",
    "B": "正五孔电源插座，安装高度 1100mm（符号旁字母 B）",
    "K": "16A空调插座，安装高度 2700mm（符号旁字母 K）",
    "F": "表示配合家私安装（符号旁没有字母，没有写安装高度）",
}
LEGEND_QTY = {      # 图例「数量」栏原样照抄
    "26": "数量栏四行都是「XX个」（没填）",
    "28": "数量栏写的是 A 21个、B 18个、K 6个、配合家私 12个（28栋一、二、三层三张图的表一模一样，不是按本层数的，和图上实际数量对不上）",
}
LEGEND_NOTE = "图例表旁的注：1. 图中插座标注尺寸均以实际现场确认尺寸为准；2. 图中如未特别标注，安装高度请参考此表"
LEGEND_SW = {"1": "单连控开关，安装高度 1350mm（引线末端一个短钩）", "2": "双连控开关，安装高度 1350mm（引线末端两个短钩）"}
LEGEND_SW_QTY = {"26": "数量栏两行都是「XX个」（没填）",
                 "28": "数量栏写的是单连控 6个、双连控 8个（28栋一、二、三层三张图的表一模一样，不是按本层数的，和图上实际数量对不上）"}


# ---------- 找页 ----------
def find_page(doc, title):
    """图签里写着 title 的那一页（1 起算）。目录页列了一堆图名，不算"""
    hit = []
    for i, pg in enumerate(doc):
        names = {ln.strip() for ln in pg.get_text().splitlines() if re.fullmatch(r"\d+栋.层\S+图\S*", ln.strip())}
        if names == {title}:
            hit.append(i + 1)
    if len(hit) != 1:
        raise SystemExit("找「%s」的页：%s" % (title, hit))
    return hit[0]


# ---------- 基础 ----------
def mid(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def cen(r):
    return ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    if L2 < 1e-12:
        return math.dist(p, a)
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def all_segs(pg, M):
    """页面上所有直线段（含矩形的四条边），带路径序号；贴线自检用"""
    out = []
    for i, d in enumerate(pg.get_drawings()):
        for it in d["items"]:
            if it[0] == "l":
                p, q = it[1] * M, it[2] * M
                out.append((i, (p.x, p.y), (q.x, q.y)))
            elif it[0] in ("re", "qu"):
                q = it[1].quad if it[0] == "re" else it[1]
                pts = [q.ul * M, q.ur * M, q.lr * M, q.ll * M]
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    out.append((i, (a.x, a.y), (b.x, b.y)))
    return out


class Grid:
    """线段按 8 pt 的格子分桶，查一个点附近的线"""
    def __init__(self, segs, cell=8.0):
        self.c, self.g = cell, collections.defaultdict(list)
        for s in segs:
            _, a, b = s
            x0, x1 = sorted((a[0], b[0]))
            y0, y1 = sorted((a[1], b[1]))
            for gx in range(int(x0 // cell), int(x1 // cell) + 1):
                for gy in range(int(y0 // cell), int(y1 // cell) + 1):
                    self.g[(gx, gy)].append(s)

    def near(self, p, skip, par=None, r=TOUCH, minlen=2.0):
        """p 周围 r 以内、不属于 skip（路径序号集合）、长度 ≥ minlen 的线段里最近的距离；没有返回 None。
        par 给了方向（单位向量）就只看和它平行（15° 以内）的线"""
        best = None
        gx, gy = int(p[0] // self.c), int(p[1] // self.c)
        for ix in (gx - 1, gx, gx + 1):
            for iy in (gy - 1, gy, gy + 1):
                for i, a, b in self.g.get((ix, iy), ()):
                    if i in skip:
                        continue
                    L = math.dist(a, b)
                    if L < minlen:
                        continue
                    if par and abs(((b[0] - a[0]) * par[0] + (b[1] - a[1]) * par[1]) / L) < 0.966:
                        continue
                    d = seg_dist(p, a, b)
                    if d <= r and (best is None or d < best):
                        best = d
        return best


def legend_column(cands, n, at):
    """楼外的符号里竖排成一列（x 相差 0.6 pt 以内）的 n 个 = 图例表里的符号；从上到下排好返回，找不到返回 []"""
    for s in cands:
        col = [t for t in cands if abs(at(t)[0] - at(s)[0]) <= 0.6]
        if len(col) == n:
            return sorted(col, key=lambda t: at(t)[1])
    return []


def stray_fill_clusters(ps, used, S, shape):
    """没归进任何图块的黑色小三角形填充，按出图顺序相邻、间距 0.6 pt 以内聚成团；返回外包（短边 m, 长边 m）让 shape() 认的团"""
    fs = [p for p in ps if p["t"] == "f" and p["nit"] <= 4 and p["i"] not in used and p["fill"] and max(p["fill"]) < 0.05
          and p["r"][2] - p["r"][0] < 10 and p["r"][3] - p["r"][1] < 10]
    cl = []
    for p in fs:
        if cl and p["i"] - cl[-1]["last"] <= 2 and rect_gap(cl[-1]["r"], p["r"]) <= 0.6:
            cl[-1]["r"] = U(cl[-1]["r"], p["r"])
            cl[-1]["n"] += 1
            cl[-1]["last"] = p["i"]
        else:
            cl.append(dict(r=p["r"], n=1, last=p["i"]))
    out = []
    for c in cl:
        a, b = sorted(((c["r"][2] - c["r"][0]) / S, (c["r"][3] - c["r"][1]) / S))
        if c["n"] >= 8 and shape(a, b):
            out.append(c)
    return out


def setup(doc, key, pn):
    pg = doc[pn - 1]
    ck = key.replace("1F", "2F")                                 # 一层借用二层柱网
    P, Linv, (sx, sy), ncol, M = transform(pg, ck)
    sh = FU.CAD_UPPER[ck]["shell"]
    e = dict(pg=pg, ck=ck, P=P, Linv=Linv, sx=sx, sy=sy, S=(sx + sy) / 2, M=M, W=sh["W"], D=sh["D"], ps=paths(pg, M), notes=[])
    e["grid"] = Grid(all_segs(pg, M))
    e["fit"] = dict(cols_matched=ncol, cols_total=len(FU.CAD_UPPER[ck]["columns"]), pt_per_m=round(e["S"], 3), column_grid=ck, shell=[sh["W"], sh["D"]])
    if ncol < e["fit"]["cols_total"]:
        e["notes"].append("对位只配上 %d / %d 根柱子（一层的柱子和借用的二层柱网不全一样；核对图上橙色外形和配上的柱子是对齐的）" % (ncol, e["fit"]["cols_total"]))
    return e


def in_shell(p, W, D, m):
    return -m <= p[0] <= W + m and -m <= p[1] <= D + m


def in_sheet(p):
    """页面坐标：在图面范围里（不在图框外、不在下面的图签里）"""
    return 38 < p[0] < 1153 and 30 < p[1] < 714


# ---------- 插座 ----------
def find_sockets(ps):
    """按出图顺序认插座图块。返回 [dict(tip 短柄顶点, apex 半圆顶点, fm 平边中点, L, g=[字母路径], idx={路径序号}, r)]，页面坐标（pt）"""
    out = []
    for i in range(2, len(ps)):
        a, b, c = ps[i - 2], ps[i - 1], ps[i]
        if not (a["t"] == b["t"] == c["t"] == "s" and len(a["segs"]) == 1 and 6 <= len(b["segs"]) <= 14 and len(c["segs"]) == 2):
            continue
        L = math.dist(*a["segs"][0])
        if not 4 <= L <= 9:
            continue
        ls = [math.dist(*s) for s in c["segs"]]
        k = 0 if ls[0] < ls[1] else 1                            # 短的一段是柄，长的一段是半圆的平边
        if not (0.4 * L <= ls[k] <= 0.6 * L and 0.9 * L <= ls[1 - k] <= 1.1 * L):
            continue
        idx, j = {a["i"], b["i"], c["i"]}, i - 3
        while j >= 0 and ps[j]["t"] == "f" and ps[j]["nit"] <= 4 and rect_gap(ps[j]["r"], b["r"]) < 0.5:
            idx.add(ps[j]["i"])
            j -= 1
        if len(idx) - 3 < 8:                                     # 半圆至少由 8 个小三角形填充
            continue
        tm = mid(*a["segs"][0])
        st = c["segs"][k]
        apex, tip = (st[0], st[1]) if math.dist(st[0], tm) < math.dist(st[1], tm) else (st[1], st[0])
        sr = U(U(a["r"], b["r"]), c["r"])
        g, kk = [], i + 1
        while kk < len(ps) and ps[kk]["t"] == "fs" and rect_gap(ps[kk]["r"], sr) < L and len(g) < 4:
            g.append(ps[kk])
            kk += 1
        out.append(dict(tip=tip, apex=apex, fm=mid(*c["segs"][1 - k]), L=L, g=g, r=sr, idx=idx | {q["i"] for q in g}))
    return out


def glyph_pts(s, fu=1, fv=1):
    """字母轮廓上的点：转到图块方向（u = 短柄顶点 → 半圆），再按字母自己的外包居中、按长边归一。fu / fv = -1 是镜像"""
    dx, dy = s["apex"][0] - s["tip"][0], s["apex"][1] - s["tip"][1]
    n = math.hypot(dx, dy)
    u, v = (dx / n * fu, dy / n * fu), (-dy / n * fv, dx / n * fv)
    pts = []
    for g in s["g"]:
        for a, b in g["segs"]:
            k = max(1, int(math.dist(a, b) / 0.15))
            for j in range(k):
                x, y = a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k
                pts.append((x * u[0] + y * u[1], x * v[0] + y * v[1]))
    if not pts:
        return []
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    h = max(x1 - x0, y1 - y0) or 1.0
    return [((p[0] - (x0 + x1) / 2) / h, (p[1] - (y0 + y1) / 2) / h) for p in pts]


def chamfer(A, B):
    d1 = sum(min(math.dist(a, b) for b in B) for a in A) / len(A)
    d2 = sum(min(math.dist(a, b) for a in A) for b in B) / len(B)
    return max(d1, d2)


def classify(s, tmpl):
    """返回 (类型, 最像的距离, 第二像的距离)"""
    if not s["g"]:
        return "F", None, None
    var = [glyph_pts(s, fu, fv) for fu in (1, -1) for fv in (1, -1)]
    if not var[0] or not tmpl:
        return "?", None, None
    sc = sorted((min(chamfer(v, T) for v in var), name) for name, T in tmpl)
    d2 = sc[1][0] if len(sc) > 1 else None
    if sc[0][0] <= D_OK and (d2 is None or d2 - sc[0][0] >= D_MARGIN):
        return sc[0][1], sc[0][0], d2
    return "?", sc[0][0], d2


def find_reserved(e):
    """「预留电源」：圆圈 + 闪电（22 段的描边路径，外包约 6 pt 见方），和最近的「预留电源」文字配对。返回 [dict(c 圆心, r, label)]"""
    labs = []
    for w in e["pg"].get_text("words"):
        if w[4] == "预留电源":
            r = fitz.Rect(w[:4]) * e["M"]
            r.normalize()
            labs.append(((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2))
    circ = [p for p in e["ps"] if p["t"] == "s" and p["nit"] == 22 and len(p["segs"]) == 22
            and 5 <= p["r"][2] - p["r"][0] <= 8 and abs((p["r"][2] - p["r"][0]) - (p["r"][3] - p["r"][1])) <= 0.5]
    out, used = [], set()
    for d, ci, li in sorted((math.dist(cen(p["r"]), lb), ci, li) for ci, p in enumerate(circ) for li, lb in enumerate(labs)):
        if d > 10 or ci in used or li in {o["li"] for o in out}:
            continue
        used.add(ci)
        out.append(dict(c=cen(circ[ci]["r"]), r=circ[ci]["r"], label="预留电源", li=li, i=circ[ci]["i"]))
    n_circ = len(circ) - len(used)
    n_lab = len(labs) - len(out)
    if n_lab:
        e["notes"].append("有 %d 处「预留电源」文字旁边 10 pt 内没有认到圆圈闪电符号，没记" % n_lab)
    return out, n_circ


def extract_sockets(doc, key, pn):
    e = setup(doc, key, pn)
    ps, Linv, S, W, D, notes, grid = e["ps"], e["Linv"], e["S"], e["W"], e["D"], e["notes"], e["grid"]
    ss = find_sockets(ps)
    used = set()
    for s in ss:
        used |= s["idx"]
    # 图例：楼外竖排的 4 个符号，从上到下 A / B / K / 无字母
    leg = legend_column([s for s in ss if not in_shell(Linv(*mid(s["tip"], s["fm"])), W, D, 1.0)], 4, lambda s: s["tip"])
    if not (len(leg) == 4 and all(s["g"] for s in leg[:3]) and not leg[3]["g"]):
        notes.append("图例表里的符号不是预想的「竖排 4 个：A / B / K / 无字母」（认到 %d 个），字母模板可能不对" % len(leg))
    tmpl = [(name, glyph_pts(s)) for name, s in zip("ABK", leg) if s["g"]]
    legid = {id(s) for s in leg}
    pts = [s for s in ss if id(s) not in legid]
    glyph_all = [p for p in ps if p["t"] == "fs" and p["i"] not in used and p["fill"] and max(p["fill"]) < 0.05]
    # 哪头贴墙
    for s in pts:
        ux, uy = s["tip"][0] - s["apex"][0], s["tip"][1] - s["apex"][1]
        n = math.hypot(ux, uy)
        par = (-uy / n, ux / n)                                  # 平边的方向
        s["t_tip"], s["t_flat"] = grid.near(s["tip"], used, par), grid.near(s["fm"], used, par)
        s["mount"] = "tip" if (s["t_tip"] is not None and s["t_flat"] is None) else \
                     "flat" if (s["t_flat"] is not None and s["t_tip"] is None) else None
    cm = collections.Counter(s["mount"] for s in pts if s["mount"])
    maj = cm.most_common(1)[0][0] if cm else "tip"
    both = [s for s in pts if s["mount"] is None and s["t_tip"] is not None]
    loose = [s for s in pts if s["mount"] is None and s["t_tip"] is None]
    NAME = {"tip": "短柄顶在墙上、半圆平边朝室内", "flat": "半圆平边贴在墙上、短柄朝室内"}
    notes.append("本页插座图块的画法：%s %d 个，%s %d 个，两头都贴线 %d 个，两头都不贴线 %d 个；后两种按本页多数（%s）取点" % (
        NAME["tip"], cm["tip"], NAME["flat"], cm["flat"], len(both), len(loose), NAME[maj]))
    socks = []
    for s in pts:
        m = s["mount"] or maj
        p, d = (s["tip"], (s["apex"][0] - s["tip"][0], s["apex"][1] - s["tip"][1])) if m == "tip" else \
               (s["fm"], (s["tip"][0] - s["fm"][0], s["tip"][1] - s["fm"][1]))
        x, y = (round(v, 2) for v in Linv(*p))
        ang = round(math.degrees(math.atan2(-d[0] / e["sx"], -d[1] / e["sy"]))) % 360   # 楼内坐标：lx 随页面 y 反向，ly 随页面 x 反向
        typ, d1, d2 = classify(s, tmpl)
        if typ == "F":                                           # 没有紧跟的字母：旁边有没有游离的字形
            near = [q for q in glyph_all if rect_gap(q["r"], s["r"]) < s["L"] and max(q["r"][2] - q["r"][0], q["r"][3] - q["r"][1]) < s["L"]]
            if near:
                typ = "?"
                notes.append("插座（%.2f, %.2f）没有紧跟的字母，但 %.1f pt 内有 %d 个游离字形，类型标 ?" % (x, y, s["L"], len(near)))
        elif typ == "?":
            notes.append("插座（%.2f, %.2f）旁的字母和图例 A / B / K 都对不上（最像 %s，第二像 %s），类型标 ?" % (x, y, d1, d2))
        s.update(p=p, m=m, typ=typ, dd=(d1, d2), out=dict(x=x, y=y, typ=typ, ang=ang))
        socks.append(s)
    keep = []                                                    # 两个图块叠在一起的只记一个
    for s in socks:
        if any(math.dist(t["p"], s["p"]) < 0.5 and t["out"]["ang"] == s["out"]["ang"] for t in keep):
            notes.append("插座（%.2f, %.2f）处有两个同向的图块叠在一起，只记一个" % (s["out"]["x"], s["out"]["y"]))
        else:
            keep.append(s)
    socks = sorted(keep, key=lambda s: (-round(s["out"]["y"], 1), s["out"]["x"], s["out"]["ang"]))
    # 自检
    for s in socks:
        if not in_shell((s["out"]["x"], s["out"]["y"]), W, D, 0.05):
            notes.append("插座（%.2f, %.2f）落在楼的外包（%.2f × %.2f）以外" % (s["out"]["x"], s["out"]["y"], W, D))
    for lst, what in ((loose, "两头都不贴线"), (both, "两头都贴线")):
        lst = [s for s in lst if s in socks]
        if lst:
            byt = collections.Counter(s["typ"] for s in lst)
            notes.append("%s的插座 %d 个（%s）：%s" % (what, len(lst), "、".join("%s %d" % kv for kv in sorted(byt.items())),
                         "、".join("(%.2f, %.2f)" % (s["out"]["x"], s["out"]["y"]) for s in lst[:15]) + (" …" if len(lst) > 15 else "")))
    dd = [s["dd"] for s in socks if s["dd"][0] is not None]
    if dd:
        notes.append("字母比对：带字母的 %d 个，和认定字母的距离最大 %.3f，和第二像字母的距离最小 %.3f（门槛 ≤ %.3f、差 ≥ %.3f）" % (
            len(dd), max(d[0] for d in dd), min(d[1] for d in dd if d[1] is not None), D_OK, D_MARGIN))
    stray = [c for c in stray_fill_clusters(ps, used, S, lambda a, b: 0.1 <= a <= 0.35 and 0.25 <= b <= 0.6) if in_sheet(cen(c["r"]))]
    for c in stray:
        notes.append("有一团没认成插座的黑色填充，外包像插座半圆：（%.2f, %.2f），%d 个小三角形，%.2f × %.2f m" % (
            *Linv(*cen(c["r"])), c["n"], (c["r"][2] - c["r"][0]) / S, (c["r"][3] - c["r"][1]) / S))
    # 预留电源
    res, n_circ = find_reserved(e)
    for r in res:
        r["out"] = dict(x=round(Linv(*r["c"])[0], 2), y=round(Linv(*r["c"])[1], 2), label=r["label"])
    res.sort(key=lambda r: (-round(r["out"]["y"], 1), r["out"]["x"]))
    if res:
        notes.append("图上另有 %d 个「预留电源」符号（圆圈里一道闪电，下面写「预留电源」），不在图例表里，不算插座，位置（圆心）记在 reserved_power" % len(res))
    if n_circ:
        notes.append("另有 %d 个同样的 22 段小圆符号旁边没有「预留电源」文字，没记" % n_circ)
    # 26栋图上的「插座点位的专项说明」（文字对象）
    lines = [ln.strip() for ln in e["pg"].get_text().splitlines()]
    spec = []
    if any("专项说明" in ln for ln in lines):
        k = next(i for i, ln in enumerate(lines) if "专项说明" in ln)
        for ln in lines[k + 1:k + 12]:
            if re.match(r"\d、", ln):
                spec.append(ln)
            elif spec and not ln.startswith("SCALE") and not re.search(r"[。，,]$", spec[-1]):
                spec[-1] += ln                                   # 折行
            else:
                break
    e.update(socks=socks, leg=leg, stray=stray, res=res, spec=spec,
             sizes=collections.Counter((s["typ"], round(s["L"] / S, 2)) for s in socks))
    return [s["out"] for s in socks], [r["out"] for r in res], e


# ---------- 开关 ----------
def find_switches(ps):
    """认开关图块。返回 [dict(c 圆点中心, R 外圈半径, lead 引线（近端, 远端）, n_hook 短钩数, n_seg 短钩的线段数, idx, r)]，页面坐标（pt）

    圆点 + 引线按出图顺序认（小三角形填充、内圈、外圈、引线 + 第一个短钩，是连着写的）。
    其余的短钩不能靠出图顺序：有的紧跟在后面单独成一条路径，有的和别处的线并在同一条路径里。所以按位置找 ——
    和引线同线宽、和第一个短钩平行、长度差不多、有一个端点搭在引线后半段上的短线段都算短钩的线段。
    26栋和图例里一个钩画一段（只在引线一侧），28栋图上一个钩画成引线两侧各一段，所以不数段数，
    数「搭在引线上的位置」有几处：沿引线方向相差 0.3 倍钩长以内的算同一个钩。"""
    short = collections.defaultdict(list)                        # 所有 ≤ 4 pt 的描边线段，按 8 pt 格子分桶
    for p in ps:
        if p["t"] != "s":
            continue
        for a, b in p["segs"]:
            if math.dist(a, b) <= 4.0:
                m = mid(a, b)
                short[(int(m[0] // 8), int(m[1] // 8))].append((p["i"], p["w"], a, b))
    out = []
    for i in range(2, len(ps)):
        a, b, c = ps[i - 2], ps[i - 1], ps[i]                    # 内圈、外圈、引线 + 短钩
        if not (a["t"] == b["t"] == c["t"] == "s" and len(c["segs"]) == 2 and 8 <= len(a["segs"]) <= 30 and 8 <= len(b["segs"]) <= 30):
            continue
        ra, rb = a["r"], b["r"]
        da, db = (ra[2] - ra[0], ra[3] - ra[1]), (rb[2] - rb[0], rb[3] - rb[1])
        if abs(da[0] - da[1]) > 0.5 or abs(db[0] - db[1]) > 0.5 or math.dist(cen(ra), cen(rb)) > 0.3 or not 1.0 <= da[0] < db[0] <= 8.0:
            continue
        idx, j = {a["i"], b["i"], c["i"]}, i - 3
        while j >= 0 and ps[j]["t"] == "f" and ps[j]["nit"] <= 4 and rect_gap(ps[j]["r"], ra) < 0.5:
            idx.add(ps[j]["i"])
            j -= 1
        if len(idx) - 3 < 12:                                    # 圆点至少由 12 个小三角形填充
            continue
        ls = [math.dist(*s) for s in c["segs"]]
        k = 0 if ls[0] > ls[1] else 1                            # 长的一段是引线，短的一段是钩
        hook, hl, ll = c["segs"][1 - k], ls[1 - k], ls[k]
        if not 0.1 * ll <= hl <= 0.45 * ll:
            continue
        ctr = cen(rb)
        near, far = sorted(c["segs"][k], key=lambda q: math.dist(q, ctr))
        lv = ((far[0] - near[0]) / ll, (far[1] - near[1]) / ll)
        hv = ((hook[1][0] - hook[0][0]) / hl, (hook[1][1] - hook[0][1]) / hl)
        ts, gx, gy = [], int(far[0] // 8), int(far[1] // 8)
        for ix in (gx - 1, gx, gx + 1):
            for iy in (gy - 1, gy, gy + 1):
                for pi, w, p, q in short.get((ix, iy), ()):
                    L = math.dist(p, q)
                    if w != c["w"] or not 0.5 * hl <= L <= 1.6 * hl or abs(((q[0] - p[0]) * hv[0] + (q[1] - p[1]) * hv[1]) / L) < 0.94:
                        continue
                    e = min((p, q), key=lambda z: seg_dist(z, near, far))
                    t = (e[0] - near[0]) * lv[0] + (e[1] - near[1]) * lv[1]
                    if seg_dist(e, near, far) <= 0.25 and t >= 0.4 * ll:
                        ts.append(t)
                        if len(ps[pi]["segs"]) <= 3:
                            idx.add(pi)
        ts.sort()
        n_hook = sum(1 for j, t in enumerate(ts) if j == 0 or t - ts[j - 1] > 0.3 * hl)
        out.append(dict(c=ctr, R=db[0] / 2, lead=(near, far), n_hook=n_hook, n_seg=len(ts), idx=idx, r=U(rb, c["r"])))
    return out


def extract_switches(doc, key, pn):
    e = setup(doc, key, pn)
    ps, Linv, S, W, D, notes, grid = e["ps"], e["Linv"], e["S"], e["W"], e["D"], e["notes"], e["grid"]
    sw = find_switches(ps)
    used = set()
    for s in sw:
        used |= s["idx"]
    leg = legend_column([s for s in sw if not in_shell(Linv(*s["c"]), W, D, 1.0)], 2, lambda s: s["c"])
    if not (len(leg) == 2 and leg[0]["n_hook"] == 1 and leg[1]["n_hook"] == 2):
        notes.append("图例表里的符号不是预想的「竖排 2 个：上单联、下双联」（认到 %d 个）" % len(leg))
    legid = {id(s) for s in leg}
    pts = [s for s in sw if id(s) not in legid]
    for s in pts:
        x, y = (round(v, 2) for v in Linv(*s["c"]))
        gang = s["n_hook"] if 1 <= s["n_hook"] <= 4 else None
        if gang is None:
            notes.append("开关（%.2f, %.2f）引线末端的短钩数不出来（%d 段短线、%d 处），gang 记 null" % (x, y, s["n_seg"], s["n_hook"]))
        elif gang >= 3:
            notes.append("开关（%.2f, %.2f）引线末端有 %d 个短钩 = %d 联；图例表里只有单联、双联两种，gang 照图上的钩数记 %d" % (x, y, gang, gang, gang))
        s["touch"] = grid.near(s["c"], used, None, r=s["R"] + 0.6)
        s["out"] = dict(x=x, y=y, gang=gang)
        if not in_shell((x, y), W, D, 0.05):
            notes.append("开关（%.2f, %.2f）落在楼的外包（%.2f × %.2f）以外" % (x, y, W, D))
    pts.sort(key=lambda s: (-round(s["out"]["y"], 1), s["out"]["x"]))
    loose = [s for s in pts if s["touch"] is None]
    if loose:
        notes.append("圆点外圈 %.0f cm 以内没有别的线（不贴墙 / 柱）的开关 %d 个：%s" % (
            0.6 / S * 100, len(loose), "、".join("(%.2f, %.2f)" % (s["out"]["x"], s["out"]["y"]) for s in loose)))
    stray = [c for c in stray_fill_clusters(ps, used, S, lambda a, b: 0.08 <= a and b <= 0.32 and b - a <= 0.04) if in_sheet(cen(c["r"]))]
    for c in stray:
        notes.append("有一团没认成开关的黑色填充，外包像开关圆点：（%.2f, %.2f），%d 个小三角形，%.2f × %.2f m" % (
            *Linv(*cen(c["r"])), c["n"], (c["r"][2] - c["r"][0]) / S, (c["r"][3] - c["r"][1]) / S))
    e.update(sw=pts, leg=leg, stray=stray, sizes=collections.Counter(round(2 * s["R"] / S, 2) for s in pts))
    return [s["out"] for s in pts], e


# ---------- 核对图 ----------
def F(s):
    return ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", s)


COL = {"A": (220, 0, 0, 255), "B": (0, 80, 255, 255), "K": (0, 160, 60, 255), "F": (200, 0, 200, 255), "?": (0, 0, 0, 255),
       1: (220, 0, 0, 255), 2: (0, 80, 255, 255), 3: (0, 160, 60, 255), 4: (200, 0, 200, 255), None: (0, 0, 0, 255)}
ORG, CYAN, GREY, BLACK = (255, 140, 0, 150), (0, 200, 255, 255), (120, 120, 120, 255), (0, 0, 0, 255)


def base_image(e):
    pix = e["pg"].get_pixmap(dpi=DPI)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    P = e["P"]
    a, b = P(0, 0), P(e["W"], e["D"])                            # 楼的外形和柱子（由楼内坐标经 P() 画回去，用来核对对位）
    d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=ORG, width=3)
    for c in FU.CAD_UPPER[e["ck"]]["columns"]:
        a, b = P(c[0], c[1]), P(c[2], c[3])
        d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=ORG, width=3)
    return im, ov, d


def finish(im, ov, title, name):
    im = Image.alpha_composite(im, ov).convert("RGB")
    im = im.crop((int(38 * Z), int(30 * Z), int(1153 * Z), int(714 * Z)))      # 去掉图签，只留图面
    bar = Image.new("RGB", (im.width, 90), (30, 34, 44))
    ImageDraw.Draw(bar).text((30, 22), title, font=F(32), fill="white")
    res = Image.new("RGB", (im.width, im.height + 90), "white")
    res.paste(bar, (0, 0))
    res.paste(im, (0, 90))
    os.makedirs(CHECK_DIR, exist_ok=True)
    res.save(os.path.join(CHECK_DIR, name))


def draw_sockets(key, e, out):
    im, ov, d = base_image(e)
    dense = len(out) > 80
    for s in e["socks"]:
        o = s["out"]
        col = COL[o["typ"]]
        c = mid(s["tip"], s["fm"])                               # 圈套在符号上
        R = s["L"] * Z * (0.95 if o["typ"] != "F" else 0.62)
        d.ellipse([c[0] * Z - R, c[1] * Z - R, c[0] * Z + R, c[1] * Z + R], outline=col, width=3)
        if o["typ"] != "F" or not dense:                         # 字写在符号朝室内的一侧
            a = math.radians(o["ang"])
            vx, vy = -math.sin(a), -math.cos(a)                  # 楼内朝向 → 页面方向（lx 随页面 y 反向，ly 随页面 x 反向）
            d.text((c[0] * Z + vx * (R + 16) - 8, c[1] * Z + vy * (R + 16) - 15), o["typ"], font=F(24), fill=col)
        if s["mount"] is None:                                   # 两头都贴线 / 都不贴线的：外面再套一个黑色方框
            d.rectangle([c[0] * Z - R - 5, c[1] * Z - R - 5, c[0] * Z + R + 5, c[1] * Z + R + 5], outline=BLACK, width=2)
    for s in e["socks"]:                                         # JSON 里的坐标经 P() 画回去的青点：应该落在符号贴墙的那一点
        x, y = e["P"](s["out"]["x"], s["out"]["y"])
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=CYAN)
    for s in e["leg"]:                                           # 图例里的符号：灰圈，不算点位
        c = mid(s["tip"], s["fm"])
        d.ellipse([c[0] * Z - 22, c[1] * Z - 22, c[0] * Z + 22, c[1] * Z + 22], outline=GREY, width=3)
    for r in e["res"]:                                           # 预留电源：绿色方框
        x, y = e["P"](r["out"]["x"], r["out"]["y"])
        d.rectangle([x - 16, y - 16, x + 16, y + 16], outline=(0, 150, 60, 255), width=3)
    for c in e["stray"]:
        r = c["r"]
        d.rectangle([r[0] * Z - 8, r[1] * Z - 8, r[2] * Z + 8, r[3] * Z + 8], outline=(255, 140, 0, 255), width=4)
    cnt = collections.Counter(o["typ"] for o in out)
    finish(im, ov, "%s 插座（匠芯 11-30）核对：红圈 A / 蓝 B / 绿 K / 紫 F（配合家私）/ 黑 ?；青点 = 输出坐标；绿方框 = 预留电源；灰圈 = 图例；黑方框 = 贴墙端按多数定；橙 = 楼外形、柱网、疑似漏认。共 %d：%s，预留电源 %d" % (
        key, len(out), " ".join("%s %d" % kv for kv in sorted(cnt.items())), len(e["res"])), "check_sock_%s.png" % key.replace("栋", "-"))


def draw_switches(key, e, out):
    im, ov, d = base_image(e)
    for s in e["sw"]:
        o = s["out"]
        col = COL[o["gang"]]
        c, R = s["c"], 20
        d.ellipse([c[0] * Z - R, c[1] * Z - R, c[0] * Z + R, c[1] * Z + R], outline=col, width=3)
        far = max(s["lead"], key=lambda p: math.dist(p, c))      # 字写在引线另一侧
        n = math.dist(far, c) or 1
        d.text((c[0] * Z - (far[0] - c[0]) / n * 40 - 8, c[1] * Z - (far[1] - c[1]) / n * 40 - 16),
               "?" if o["gang"] is None else str(o["gang"]), font=F(28), fill=col)
        if s["touch"] is None:
            d.rectangle([c[0] * Z - R - 5, c[1] * Z - R - 5, c[0] * Z + R + 5, c[1] * Z + R + 5], outline=BLACK, width=2)
        x, y = e["P"](o["x"], o["y"])
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=CYAN)
    for s in e["leg"]:
        c = s["c"]
        d.ellipse([c[0] * Z - 22, c[1] * Z - 22, c[0] * Z + 22, c[1] * Z + 22], outline=GREY, width=3)
    for c in e["stray"]:
        r = c["r"]
        d.rectangle([r[0] * Z - 8, r[1] * Z - 8, r[2] * Z + 8, r[3] * Z + 8], outline=(255, 140, 0, 255), width=4)
    cnt = collections.Counter(o["gang"] for o in out)
    finish(im, ov, "%s 开关（匠芯 11-30）核对：红圈 1 = 单联，蓝圈 2 = 双联，绿圈 3 = 三联，黑圈 ? = 认不出；青点 = 输出坐标；灰圈 = 图例；黑方框 = 不贴线；橙 = 楼外形、柱网、疑似漏认。共 %d：%s" % (
        key, len(out), "，".join("%s联 %d" % (k, v) for k, v in sorted(cnt.items(), key=lambda kv: kv[0] or 9))), "check_sw_%s.png" % key.replace("栋", "-"))


# ---------- 主程序 ----------
def main():
    data = {}
    docs = {b: fitz.open(p) for b, p in PDF.items()}
    for key, bld, fl in FLOORS:
        base = os.path.basename(PDF[bld])
        pn = find_page(docs[bld], "%s栋%s层插座布置图" % (bld, fl))
        socks, res, e = extract_sockets(docs[bld], key, pn)
        draw_sockets(key, e, socks)
        pn2 = find_page(docs[bld], "%s栋%s层开关连线图" % (bld, fl))
        sws, e2 = extract_switches(docs[bld], key, pn2)
        draw_switches(key, e2, sws)
        legend = dict(LEGEND_SOCK)
        legend["数量栏"] = LEGEND_QTY[bld]
        legend["注"] = LEGEND_NOTE
        if e["spec"]:
            legend["插座点位的专项说明"] = e["spec"]
        legend["开关"] = dict(LEGEND_SW, 数量栏=LEGEND_SW_QTY[bld])
        data[key] = dict(src="%s 第 %d 页（插座布置图）" % (base, pn), src_switch="%s 第 %d 页（开关连线图）" % (base, pn2),
                         fit=e["fit"], fit_switch=e2["fit"], sockets=socks, switches=sws, reserved_power=res, legend=legend,
                         notes=["插座图：" + n for n in e["notes"]] + ["开关图：" + n for n in e2["notes"]])
        cnt = collections.Counter(o["typ"] for o in socks)
        cg = collections.Counter(o["gang"] for o in sws)
        print("%s 插座图第 %d 页 对位 %d/%d 柱 | 插座 %d：%s | 预留电源 %d | 符号大小 %s" % (
            key, pn, e["fit"]["cols_matched"], e["fit"]["cols_total"], len(socks), dict(sorted(cnt.items())), len(res), dict(e["sizes"])))
        print("%s 开关图第 %d 页 对位 %d/%d 柱 | 开关 %d：单联 %d，双联 %d，三联 %d，认不出 %d | 圆点外圈直径 %s" % (
            " " * len(key), pn2, e2["fit"]["cols_matched"], e2["fit"]["cols_total"], len(sws), cg[1], cg[2], cg[3], cg[None], dict(e2["sizes"])))
        for n in data[key]["notes"]:
            print("    ·", n)
    json.dump(data, open(OUT + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(OUT + ".tmp", OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
