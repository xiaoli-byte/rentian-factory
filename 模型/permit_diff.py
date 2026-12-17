# -*- coding: utf-8 -*-
"""报建版本核对：各存档版本的 平面布置图 / 新建墙体图 / 拆除墙体图 DXF，逐层和现行版（12-05 18:06）比墙、门、洞口。
出：diff.json（每版每层的差异处，含楼内坐标）、给定版本的对比草图 PNG（带柱子、原有墙、房间名）。
用法：python -X utf8 permit_diff.py <输出目录> [要出草图的版本标签 …]

2026-12-07 用户确认报建提交的是 12-05 最新版（18:06），另存在 布局规划/报建提交版_20261205（勿改）/ —— 这是报建基准。
改了模型以后核对有没有动到墙、门、洞口（报建后结构不能改）：
  1) 用现在的模型出三份图到一个临时目录 D（施工图模式）：
       RT_CD=1 RT_CAD_OUT=D/稔田厂区平面布置图_<日期>.dxf python -X utf8 模型/make_cad_dxf.py
       RT_CD=1 RT_PW_KIND=new  RT_PW_OUT=D python -X utf8 模型/make_permit_walls.py
       RT_CD=1 RT_PW_KIND=demo RT_PW_OUT=D python -X utf8 模型/make_permit_walls.py
  2) PD_NOW=D PD_NOW_TAG=<日期> python -X utf8 模型/permit_diff.py <输出目录> "12-05 18:06 报建版"
     → 每层差异处数、diff.json（楼内坐标）、有差异的楼层出对比草图 PNG。0 处 = 墙门洞口和报建版一致。
比的图层：墙（新建隔墙 / 装配式 / 玻璃 / 其它 / 防火墙 / 洁净隔墙 / 井道隔墙）、门和快速门卷帘、外墙开洞和楼板开洞、窗、拆除；
设备、产线、AMR 路线、划线不比。输送线口的货淋门画在「快速门卷帘」层，会算进「门」。
"""
import json
import math
import os
import sys
from collections import defaultdict

import ezdxf
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union

ROOT = r"D:\稔田新办公楼"
sys.path.insert(0, os.path.join(ROOT, "模型"))
import make_cad_dxf as M  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
BJ = os.path.join(ROOT, "模型", "_出图", "报建施工图")
OLD = os.path.join(BJ, "旧版")
PW = os.path.join(ROOT, "模型", "_出图", "报建墙体图")


def trio(d, sfx):
    return {k: os.path.join(d, "稔田厂区%s_%s.dxf" % (n, sfx)) for k, n in (("plan", "平面布置图"), ("new", "新建墙体图"), ("demo", "拆除墙体图"))}


VERSIONS = [  # 标签, 文件, 备注
    ("12-03 23:16", trio(PW, "20261203"), "报建墙体图（微信里《报建图纸.zip》那套）"),
    ("12-03 23:54", trio(OLD, "20261203_2354"), ""),
    ("12-03 23:58", trio(OLD, "20261203"), "微信里发过的《建筑施工图（报建）_20261203.pdf》"),
    ("12-04 09:48", trio(OLD, "20261204_0950"), "微信里发过的《平面布置图_20261204.dxf》"),
    ("12-04 10:06", trio(OLD, "20261204_1006"), ""),
    ("12-04 11:54", trio(OLD, "20261204_1154"), ""),
    ("12-04 13:44", trio(OLD, "20261204_1344"), ""),
    ("12-04 14:09", trio(OLD, "20261204_1409"), ""),
    ("12-04 14:37", trio(OLD, "20261204_1437"), ""),
    ("12-04 14:55", trio(OLD, "20261204_1455"), ""),
    ("12-04 15:00", trio(OLD, "20261204_1500"), ""),
    ("12-04 15:59", trio(OLD, "20261204_1559"), ""),
    ("12-04 16:39", trio(OLD, "20261204_1639"), ""),
    ("12-04 18:02", trio(OLD, "20261204_1802"), ""),
    ("12-04 20:19", trio(OLD, "20261204_2019"), ""),
    ("12-05 18:02", trio(OLD, "20261205_1802"), ""),
    ("12-05 18:06", trio(BJ, "20261205"), "现行版"),
]
BASE_DIR = os.path.join(ROOT, "布局规划", "报建提交版_20261205（勿改）")
if os.environ.get("PD_NOW"):                                # 报建版（12-05 18:06）对 现在的模型
    VERSIONS = [("12-05 18:06 报建版", trio(BASE_DIR if os.path.isdir(BASE_DIR) else BJ, "20261205"), "报建提交版"),
                (os.environ.get("PD_NOW_LABEL", "现在的模型"), trio(os.environ["PD_NOW"], os.environ.get("PD_NOW_TAG", "")), "现在的模型")]
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
SIZE = {"26": (27.05, 50.07), "28": (26.69, 49.07)}
GROUPS = {  # 组 → (文件, 图层集合)
    "墙": ("plan", set(M.PLAN_WALL_LAYERS)),
    "门": ("plan", {"稔田-门", "稔田-快速门卷帘"}),
    "外墙开洞 / 楼板开洞": ("plan", {"稔田-新开门洞", "稔田-楼板开洞"}),
    "窗": ("new", {"报建-窗"}),
    "拆除": ("demo", {"报建-拆除墙", "报建-开洞"}),
}
TEXT_LAYERS = {"new": {"报建-门标注"}, "demo": {"报建-拆除墙", "报建-开洞"}}
NL = chr(10)
# 12-03 23:58 版 → 现行版：每件事的说明（锚点 = 楼内坐标 lx, ly，落在哪个差异框里就归哪件事；¶ = 换行）
DESC = {"12-03 23:58": {
    "26栋1F": [
        ([(21.6, 50.6)], "北外墙新开的 1.2 m 门（外墙开洞）：那一版有，现在取消"),
        ([(20.8, 47.8)], "东北角注塑车间办公室（约 26 ㎡，1.5 m 双开门、2 樘乙级防火窗）：那一版有，现在没有，改成过道和模具保养维修（北）"),
        ([(5.7, 45.4)], "垂直输送机井道防火隔墙（约 1.4 × 1.3 m）：现在新加"),
        ([(16.7, 44.5), (16.7, 42.5)], "洁净区北隔墙东头：那一版是约 1.2 × 1.4 m 的小间，现在改成货淋门 900 × 1100"),
        ([(0.2, 43.2), (7.5, 42.9), (1.5, 39.8), (3.0, 43.2)], "西北角货淋门：那一版 2000 × 2500、在 ly 42.2–44.2，现在 2400 × 2500、在 ly 39.75；北隔墙上的 1.2 m 疏散门从 lx 3.3–4.5 挪到 8.2–9.4，观察窗跟着换位"),
        ([(23.9, 22.9)], "东侧一带：① 洁净区东隔墙西移约 0.6 m（lx 20.98 → 20.39），新开 1.2 m 疏散门（ly 32.3–33.5），观察窗 3 樘 → 2 樘；¶     ② 供料区 / 原材料仓防火墙：西墙西移约 0.6 m（lx 21.05 → 20.46），北墙 ly 26.5 → 25.7，中隔墙 12.74 → 13.36，南墙由带拐角到 ly 4.1 改成直墙在 ly 7.2（原材料仓 44.8 → 40.0 ㎡）；¶     ③ 南头新隔出品质室约 20 ㎡（门 1.2 m、乙级防火窗 1.2 m）"),
        ([(25.6, 9.8), (27.4, 9.8), (25.6, 5.6)], "东外墙原材料仓进料门（外墙开洞）：那一版在 ly 4.6–6.6、宽 2.0 m，现在在 ly 8.9–10.8、宽 1.8 m"),
        ([(1.2, 5.4), (1.2, 2.8)], "西南角风淋室门：从 ly 5.4 挪到 2.8（风淋室缩进楼梯间）"),
    ],
    "26栋2F": [
        ([(19.5, 46.5)], "茶水间南墙和 0.8 m 门：那一版有，现在不做（茶水间对走廊敞开）"),
        ([(5.7, 45.5)], "垂直输送机井道防火隔墙 + 楼板开洞 1300 × 1100：现在新加"),
    ],
    "26栋3F": [([(5.7, 45.5)], "垂直输送机井道防火隔墙 + 楼板开洞 1300 × 1100：现在新加")],
    "28栋1F": [([(5.5, 44.5)], "垂直输送机井道防火隔墙（约 1.4 × 1.3 m）：现在新加")],
    "28栋2F": [
        ([(5.5, 44.5)], "垂直输送机井道防火隔墙 + 楼板开洞 1300 × 1100：现在新加"),
        ([(17.6, 24.5)], "组装车间通包装车间的 1.6 m 双开门：从 ly 24.8–26.4 挪到 22.6–24.2（往南约 2.2 m）"),
        ([(10.3, 4.7), (13.0, 4.7), (15.3, 3.9)], "更衣区：门和北墙从 ly 3.75 挪到 5.65，东侧隔墙改位；要拆的原有墙 3.4 m → 3.2 m"),
    ],
}}


def floor_of(p):
    for k in ORDER:
        b = M.SHEET_BOX[k]
        if b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]:
            return k
    return None


def geom(e, w=25):
    t = e.dxftype()
    try:
        if t == "LWPOLYLINE":
            pts = [(x, y) for x, y in e.get_points("xy")]
            if len(pts) < 2:
                return None
            if e.closed and len(pts) >= 3:
                p = Polygon(pts).buffer(0)
                if p.area > 100:
                    return p.buffer(12)
                return LineString(pts + pts[:1]).buffer(w)
            return LineString(pts).buffer(w, cap_style="flat")
        if t == "LINE":
            a, b = e.dxf.start, e.dxf.end
            if math.dist((a[0], a[1]), (b[0], b[1])) < 1:
                return None
            return LineString([(a[0], a[1]), (b[0], b[1])]).buffer(w, cap_style="flat")
        if t == "ARC":
            c, r = e.dxf.center, e.dxf.radius
            a0, a1 = e.dxf.start_angle, e.dxf.end_angle
            if a1 < a0:
                a1 += 360
            n = max(6, int((a1 - a0) / 6))
            pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
            return LineString(pts).buffer(w, cap_style="flat")
    except Exception:
        return None
    return None


def load(files, base=False):
    """→ {楼层: {组: 合并几何}}, {楼层: [(文件, 图层, x, y, 文字)]}, {楼层: (xr, yb)}, 底图 {楼层: (线, 柱)}"""
    G = defaultdict(lambda: defaultdict(list))
    T = defaultdict(list)
    FR, BASE = {}, {}
    for fk, path in files.items():
        if not os.path.exists(path):
            continue
        doc = ezdxf.readfile(path)
        hat = defaultdict(list)
        lines = defaultdict(list)
        for e in doc.modelspace():
            lay = e.dxf.layer
            p = M.anchor(e)
            if p is None:
                continue
            k = floor_of(p)
            if not k:
                continue
            if fk == "plan" and lay == "01-原建筑墙、柱填充" and e.dxftype() == "HATCH":
                hat[k].append(e)
            if fk == "plan" and base and lay == "01-原建筑墙、柱" and e.dxftype() in ("LINE", "LWPOLYLINE"):
                if e.dxftype() == "LINE":
                    lines[k].append([(e.dxf.start[0], e.dxf.start[1]), (e.dxf.end[0], e.dxf.end[1])])
                else:
                    pts = [(x, y) for x, y in e.get_points("xy")]
                    lines[k].append(pts + (pts[:1] if e.closed else []))
            for g, (f, lays) in GROUPS.items():
                if f == fk and lay in lays:
                    gg = geom(e)
                    if gg is not None and not gg.is_empty:
                        G[k][g].append(gg)
            if e.dxftype() == "TEXT" and lay in TEXT_LAYERS.get(fk, ()):
                ins = e.dxf.insert if not e.dxf.hasattr("align_point") else e.dxf.align_point
                T[k].append((fk, lay, round(ins[0]), round(ins[1]), e.dxf.text))
        if fk == "plan":
            for k, ents in hat.items():
                try:
                    FR[k] = M.Sheet._frame_of(ents)
                except AssertionError:
                    pass
                cols = []
                for e in ents:
                    for path_ in e.paths:
                        vs = getattr(path_, "vertices", None)
                        if vs:
                            xs, ys = [v[0] for v in vs], [v[1] for v in vs]
                            if 300 <= max(xs) - min(xs) <= 900 and 300 <= max(ys) - min(ys) <= 900:
                                cols.append((min(xs), min(ys), max(xs), max(ys)))
                BASE[k] = (lines[k], cols)
    out = {k: {g: unary_union(v) for g, v in d.items()} for k, d in G.items()}
    return out, T, FR, BASE


def pieces(g, min_area):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area >= min_area]


def diff_floor(A, B, TA_, TB_):
    out = []
    for g in GROUPS:
        a, b = A.get(g, Polygon()), B.get(g, Polygon())
        mina = 30000 if g in ("墙", "拆除") else 9000
        for p in pieces(a.difference(b.buffer(45)), mina):
            out.append((g, "old", p))
        for p in pieces(b.difference(a.buffer(45)), mina):
            out.append((g, "new", p))
    tdiff = []
    sb, sa = defaultdict(list), defaultdict(list)
    for t in TB_:
        sb[(t[0], t[4])].append(t)
    for t in TA_:
        sa[(t[0], t[4])].append(t)
    for t in TA_:
        if not any(math.dist((t[2], t[3]), (q[2], q[3])) < 350 for q in sb.get((t[0], t[4]), [])):
            tdiff.append(("old", t))
    for t in TB_:
        if not any(math.dist((t[2], t[3]), (q[2], q[3])) < 350 for q in sa.get((t[0], t[4]), [])):
            tdiff.append(("new", t))
    return out, tdiff


def cluster(items, tdiff, gap=450):
    polys = [p for _, _, p in items] + [Point(t[1][2], t[1][3]).buffer(200) for t in tdiff]
    if not polys:
        return []
    u = unary_union([p.buffer(gap) for p in polys])
    out = []
    for c in getattr(u, "geoms", [u]):
        parts = [(g, s, p) for g, s, p in items if c.intersects(p)]
        txt = [t for t in tdiff if c.contains(Point(t[1][2], t[1][3]))]
        if not parts and not txt:
            continue
        gs = unary_union([p for _, _, p in parts] + [Point(t[1][2], t[1][3]).buffer(50) for t in txt])
        out.append(dict(box=gs.bounds, parts=parts, texts=txt))
    return out


def main():
    cur_label, cur_files, _ = VERSIONS[-1]
    print("读现行版", cur_label, flush=True)
    CUR, CURT, FR, BASE = load(cur_files, base=True)
    rooms = {}
    for k in ORDER:
        fd = M.floor_data(k)
        rooms[k] = [(r["name"], unary_union([sbox(*q) for q in r["rects"]]), r) for r in fd["rooms"] if not r.get("wallonly")]

    def to_local(k, x, y):
        xr, yb = FR[k]
        return (y - yb) / 1000.0, (xr - x) / 1000.0

    def lbox(k, bx):
        (x0, y0), (x1, y1) = to_local(k, bx[2], bx[1]), to_local(k, bx[0], bx[3])
        return [round(min(x0, x1), 2), round(min(y0, y1), 2), round(max(x0, x1), 2), round(max(y0, y1), 2)]

    def where(k, bx):
        cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
        lx, ly = to_local(k, cx, cy)
        pt = Point(lx, ly)
        best = min(rooms[k], key=lambda r: (r[1].distance(pt), r[1].area)) if rooms[k] else None
        return lx, ly, (best[0] if best else "")

    res, store = {}, {}
    for label, files, note in VERSIONS[:-1]:
        print("比", label, flush=True)
        A, AT, _fr, _b = load(files)
        ver = {}
        for k in ORDER:
            Wd, Dp = SIZE[k[:2]]
            items, tdiff = diff_floor(A.get(k, {}), CUR.get(k, {}), AT.get(k, []), CURT.get(k, []))
            keep = []
            for c in cluster(items, tdiff):
                lx, ly, rm = where(k, c["box"])
                if not (-1.6 <= lx <= Wd + 1.6 and -1.6 <= ly <= Dp + 1.6):
                    continue                                    # 楼外：图例符号等
                c["lx"], c["ly"], c["room"] = lx, ly, rm
                keep.append(c)
            keep.sort(key=lambda c: (-round(c["ly"] / 3), c["lx"]))
            lst = []
            for c in keep:
                parts = []
                for g, s, p in c["parts"]:
                    parts.append(dict(g=g, side=s, box=lbox(k, p.bounds), area=round(p.area / 1e6, 3)))
                lst.append(dict(lx=round(c["lx"], 2), ly=round(c["ly"], 2), room=c["room"], box=lbox(k, c["box"]), parts=parts,
                                texts=[(s, t[0], t[4]) for s, t in c["texts"]]))
            ver[k] = lst
            store[(label, k)] = (items, tdiff, keep)
        res[label] = dict(note=note, floors=ver)
        print("   ", {k: len(v) for k, v in ver.items()}, flush=True)
    json.dump(res, open(os.path.join(OUT, "diff.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # ---- 草图
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    font_manager.fontManager.addfont(r"C:\Windows\Fonts\simhei.ttf")
    plt.rcParams["font.family"] = "SimHei"
    plt.rcParams["axes.unicode_minus"] = False

    def fill(ax, g, **kw):
        for p in getattr(g, "geoms", [g]):
            if p.geom_type != "Polygon" or p.is_empty:
                continue
            xs, ys = p.exterior.xy
            ax.fill(xs, ys, **kw)

    from matplotlib.backends.backend_pdf import PdfPages
    for label in sys.argv[2:]:
        pdf = PdfPages(os.path.join(OUT, "diff_%s.pdf" % label.replace(" ", "_").replace(":", ""))) if label in DESC else None
        for k in ORDER:
            items, tdiff, keep = store[(label, k)]
            if not keep:
                continue
            xr, yb = FR[k]
            Wd, Dp = SIZE[k[:2]]
            desc = DESC.get(label, {}).get(k)
            fig = plt.figure(figsize=(16.54, 11.69), dpi=105)
            ax = fig.add_axes([0.02, 0.30 if desc else 0.04, 0.96, 0.62 if desc else 0.88])
            lines, cols = BASE.get(k, ([], []))
            for pts in lines:
                ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#bdbdbd", lw=0.5, zorder=1)
            for c in cols:
                ax.fill([c[0], c[2], c[2], c[0]], [c[1], c[1], c[3], c[3]], color="#8a8a8a", lw=0, zorder=2)
            fill(ax, CUR[k].get("墙", Polygon()), color="#6f7f8f", lw=0, zorder=3)
            fill(ax, CUR[k].get("门", Polygon()), color="#9aa7b3", lw=0, zorder=3)
            for nm, poly, r in rooms[k]:
                if r.get("core") or r.get("sub") or poly.area < 12:
                    continue
                big = max(r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
                cx, cy = xr - (big[1] + big[3]) / 2 * 1000, yb + (big[0] + big[2]) / 2 * 1000
                ax.text(cx, cy, nm, color="#888", fontsize=8.5, ha="center", va="center", zorder=2)
            for g, s, p in items:
                fill(ax, p.buffer(45), color="#d62728" if s == "old" else "#2ca02c", lw=0, alpha=0.95, zorder=5)
            keepi = {id(c) for c in keep}
            unm = []
            for i, c in enumerate(keep):
                bx = c["box"]
                m = 650
                num = i + 1
                if desc:
                    lb = lbox(k, bx)
                    num = next((j + 1 for j, (anc, _t) in enumerate(desc) if any(lb[0] - 1.0 <= a[0] <= lb[2] + 1.0 and lb[1] - 1.0 <= a[1] <= lb[3] + 1.0 for a in anc)), None)
                    if num is None:
                        unm.append((round(c["lx"], 1), round(c["ly"], 1)))
                        num = "?"
                ax.add_patch(plt.Rectangle((bx[0] - m, bx[1] - m), bx[2] - bx[0] + 2 * m, bx[3] - bx[1] + 2 * m, fill=False, color="#1f77b4", lw=1.1, ls="--", zorder=6))
                ax.text(bx[0] - m, bx[3] + m + 120, str(num), color="white", fontsize=12, ha="center", va="bottom", zorder=7,
                        bbox=dict(boxstyle="circle,pad=0.25", fc="#1f77b4", ec="none"))
            ax.set_aspect("equal")
            ax.set_xlim(xr - Dp * 1000 - 3000, xr + 3000)
            ax.set_ylim(yb - 3000, yb + Wd * 1000 + 3000)
            ax.axis("off")
            ax.set_title("%s：%s 版 和 现行版（%s）的墙 / 门 / 洞口差异%s" % (k, label, cur_label, "，共 %d 件事" % len(desc) if desc else "，共 %d 处" % len(keep)) + NL
                         + "红 = 那一版有、现在没有     绿 = 现在有、那一版没有     深灰 = 现行的墙和门     灰字 = 现行房间名     图左 = 北，坐标 lx = 离西墙、ly = 离南墙（m）", fontsize=12.5, loc="left")
            if desc:
                if unm:
                    print("  ！没对上说明的差异框：", k, unm, flush=True)
                y = 0.288
                for j, (_a, t) in enumerate(desc):
                    for li, ln in enumerate(t.split("¶")):
                        fig.text(0.03, y, ("%d  " % (j + 1) if li == 0 else "") + ln, fontsize=11.5, va="top")
                        y -= 0.0255
                    y -= 0.004
            if pdf:
                pdf.savefig(fig)
            fn = os.path.join(OUT, "diff_%s_%s.png" % (label.replace(" ", "_").replace(":", ""), k))
            fig.savefig(fn)
            plt.close(fig)
            print("saved", fn, flush=True)
        if pdf:
            pdf.close()


if __name__ == "__main__":
    main()
