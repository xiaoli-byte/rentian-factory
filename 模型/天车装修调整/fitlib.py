# -*- coding: utf-8 -*-
"""天车轨道叠到装修公司天花 / 空调图上，找相碰的灯、空调内机、冷媒管。"""
import sys, json, math, os, re
from collections import Counter
import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r"D:\稔田新办公楼\模型")
import floors_upper as FU
W26 = r"D:\稔田新办公楼\参考资料\装修公司图纸_20261128\凯颜26栋施工图1128.pdf"
W28 = r"D:\稔田新办公楼\参考资料\装修公司图纸_20261128\凯颜28栋施工图1128.pdf"
WX = r"D:\Program Files\xwechat_files\wxid_ew558i51yb5a22_15e4\msg\file\2026-11"
A26, A28 = os.path.join(WX, "26栋凯颜空调布置图261124.pdf"), os.path.join(WX, "凯颜空调布置图261124.pdf")
# 12-16 环境变量 RT_OH_ROUTES 可换成另一份路线（比选方案），默认现行路线
ROUTES = json.load(open(os.environ.get("RT_OH_ROUTES") or r"D:\稔田新办公楼\网页\campus-src\overhead_routes.json", encoding="utf-8"))["floors"]
JOBS = [("28-2F", "28栋2F", W28, 22, A28, 2), ("26-3F", "26栋3F", W26, 43, A26, 3), ("26-2F", "26栋2F", W26, 27, A26, 2)]
DPI = 200
Z = DPI / 72
HALF = 0.35      # 轨道 + 小车 + 吊挂件在平面上占的半宽（车身 0.42，两边各留约 0.14）


def F(s, b=False):
    return ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc" if b else r"C:\Windows\Fonts\msyh.ttc", s)


def transform(pg, key):
    """柱子填充的外包 ↔ 楼内柱子外包；返回 local(lx, ly) → 图上像素"""
    M = pg.rotation_matrix
    sq = []
    for d in pg.get_drawings():
        fl = d.get("fill")
        if not fl or max(fl) > 0.6:
            continue
        r = d["rect"] * M
        r.normalize()
        if 5 < r.width < 22 and 5 < r.height < 22 and 0.6 < r.width / r.height < 1.7:
            sq.append(r)
    # 柱子中心去重，再和楼内 36 根柱子配：等比例（两个方向同一比例），试所有「西南角柱 / 东北角柱」的配对，取配上最多的
    cen = sorted({(round((r.x0 + r.x1) / 2, 1), round((r.y0 + r.y1) / 2, 1)) for r in sq})
    cols = FU.CAD_UPPER[key]["columns"]
    cc = [((c[0] + c[2]) / 2, (c[1] + c[3]) / 2) for c in cols]
    A = min(cc, key=lambda c: c[0] + c[1])          # 西南角柱：图上右下
    B = max(cc, key=lambda c: c[0] + c[1])          # 东北角柱：图上左上
    best = (0, None)
    for pa in cen:
        for pb in cen:
            if pa[0] - pb[0] < 200 or pa[1] - pb[1] < 100:
                continue
            sx_ = (pa[0] - pb[0]) / (B[1] - A[1])
            sy_ = (pa[1] - pb[1]) / (B[0] - A[0])
            if abs(sx_ / sy_ - 1) > 0.03:
                continue
            n = 0
            for lx, ly in cc:
                x, y = pb[0] + (B[1] - ly) * sx_, pb[1] + (B[0] - lx) * sy_
                if any(abs(x - q[0]) < 3 and abs(y - q[1]) < 3 for q in cen):
                    n += 1
            if n > best[0]:
                best = (n, (pb, sx_, sy_))
    n, (pb, sx, sy) = best
    keep = [0] * n
    x0, y0, lx1, ly1 = pb[0], pb[1], B[0], B[1]
    def P(lx, ly):
        return ((x0 + (ly1 - ly) * sx) * Z, (y0 + (lx1 - lx) * sy) * Z)

    def Linv(px, py):
        return (lx1 - (py - y0) / sy, ly1 - (px - x0) / sx)
    return P, Linv, (sx, sy), len(keep), M


def dist_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy or 1e-9
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def rail_dist(p, rails):
    return min(dist_seg(p, a, b) for r in rails for a, b in zip(r, r[1:]))


def lamps(pg, Linv, M, key):
    """灯：0.6 方板灯、长条灯（1.2 × 0.05~0.35）。返回 [(lx, ly, 类型)]"""
    sh = FU.CAD_UPPER[key]["shell"]
    out = {}
    for d in pg.get_drawings():
        r = d["rect"] * M
        r.normalize()
        a, b = Linv(r.x0, r.y0), Linv(r.x1, r.y1)
        w, h = abs(a[0] - b[0]), abs(a[1] - b[1])
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if not (0.3 < cx < sh["W"] - 0.3 and 0.3 < cy < sh["D"] - 0.3):
            continue
        typ = None
        if 0.5 <= w <= 0.68 and 0.5 <= h <= 0.68:
            typ = "板灯"
        elif 1.0 <= max(w, h) <= 1.35 and 0.05 <= min(w, h) <= 0.35:
            typ = "条灯"
        if typ:
            out[(round(cx, 1), round(cy, 1))] = (cx, cy, typ, w, h)
    return list(out.values())


def ac_units(pg, Linv, M):
    out = []
    for w in pg.get_text("words"):
        if re.search(r"H[VU]R-1\d\d", w[4]):                   # 11-30 也认 HVR-120QW（5 匹，原来漏了）
            r = fitz.Rect(w[:4]) * M
            r.normalize()
            lx, ly = Linv((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
            out.append((lx + 0.95, ly))                                      # 标签在机子下方约 0.95 m
    return out


def ccw(A, B, C):
    return (C[1] - A[1]) * (B[0] - A[0]) > (B[1] - A[1]) * (C[0] - A[0])


def ac_pipes(pg, Linv, M, rails):
    """冷媒管：空调图上蓝色的长直线和轨道的交点"""
    hits = {}
    for d in pg.get_drawings():
        col = d.get("color")
        if not col or not (col[0] < 0.2 and 0.3 < col[1] < 0.8 and col[2] > 0.8):
            continue
        for it in d["items"]:
            if it[0] != "l":
                continue
            p, q = it[1] * M, it[2] * M
            a, b = Linv(p.x, p.y), Linv(q.x, q.y)
            if math.dist(a, b) < 0.6:
                continue
            for r in rails:
                for c, e in zip(r, r[1:]):
                    if ccw(a, c, e) != ccw(b, c, e) and ccw(a, b, c) != ccw(a, b, e):
                        x1, y1, x2, y2, x3, y3, x4, y4 = *a, *b, *c, *e
                        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
                        if abs(den) < 1e-9:
                            continue
                        px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / den
                        py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / den
                        hits[(round(px, 1), round(py, 1))] = (px, py)
    return list(hits.values())


def render(pg, P, rails, route, marks, title, legend, out):
    pix = pg.get_pixmap(dpi=DPI)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    s = abs(P(0, 1)[0] - P(0, 0)[0])                                         # 像素 / m
    for r in rails:
        for a, b in zip(r, r[1:]):
            d.line([P(*a), P(*b)], fill=(227, 139, 44, 80), width=int(2 * HALF * s))
    for r in rails:
        for a, b in zip(r, r[1:]):
            d.line([P(*a), P(*b)], fill=(214, 96, 0, 255), width=5)
    for st in route["stations"]:
        x, y = P(*st["at"])
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(214, 96, 0, 255))
    x, y = P(*route["pick"])
    d.rectangle([x - 14, y - 14, x + 14, y + 14], outline=(214, 96, 0, 255), width=5)
    d.text((x + 18, y - 44), "取箱点（垂直输送机）", font=F(22, True), fill=(214, 96, 0, 255))
    for n, (lx, ly, col) in enumerate(marks, 1):
        x, y = P(lx, ly)
        R = 26
        d.ellipse([x - R, y - R, x + R, y + R], outline=col + (255,), width=5)
        d.text((x + R + 2, y - R - 8), str(n), font=F(26, True), fill=col + (255,))
    im = Image.alpha_composite(im, ov).convert("RGB")
    bar = Image.new("RGB", (im.width, 150), (30, 34, 44))
    bd = ImageDraw.Draw(bar)
    bd.text((30, 14), title, font=F(44, True), fill="white")
    x = 30
    for txt, col in legend:
        bd.rectangle([x, 98, x + 44, 126], fill=col)
        bd.text((x + 54, 90), txt, font=F(28), fill=(220, 224, 232))
        x += 54 + int(F(28).getlength(txt)) + 40
    res = Image.new("RGB", (im.width, im.height + 150), "white")
    res.paste(bar, (0, 0))
    res.paste(im, (0, 150))
    res.thumbnail((3600, 3600))
    res.save(out)


