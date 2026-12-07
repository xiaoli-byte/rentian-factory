# -*- coding: utf-8 -*-
"""26栋、28栋 2F / 3F 各部门平面（floors_upper.py）和楼层分配总览（含 1F）。
输出：效果图/各层布局/平面_<楼层>.png、楼层分配总览.png；模型/各层布局数据.json（网页和 Excel 用）。
运行：python -X utf8 模型/make_floor_plans.py
"""
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import floors_upper as FU  # noqa: E402
import layout_26 as LY  # noqa: E402
import i18n_en as I18N  # noqa: E402

LANG = "zh"                                             # main() 出中文、英文、中英并列三套（11-03：要中英双语；并列版打印 PDF 用），图名带 _en / _bi
T = lambda zh, en: en if LANG == "en" else ("%s / %s" % (zh, en) if LANG == "bi" else zh)


def N(s):
    """房间名、部门、备注：英文版查术语表（查不到就报错，免得图上漏中文）。"""
    if LANG == "zh":
        return s
    t = E(s)
    return t if LANG == "en" or t == s else "%s / %s" % (s, t)


def E(s):
    """只要英文（并列版里中英分两行写的地方用）。"""
    t = I18N.en(s)
    if t is None:
        raise SystemExit("术语表缺：" + s)
    return t


def LN(s):
    """产线名：并列版只写英文编号（L1、Pack line 1），省地方。"""
    return E(s) if LANG == "bi" else N(s)


def say(d, xy, zh, en, side, fill, zs=18, es=15):
    """一句话：中文 / 英文 / 并列（中文在上、英文小一号在下）；side = l / r 左对齐或右对齐。"""
    a = side + "m"
    if LANG == "bi":
        d.text((xy[0], xy[1] - 11), zh, font=F(zs - 1, True), fill=fill, anchor=a)
        d.text((xy[0], xy[1] + 11), en, font=F(es - 1, True), fill=fill, anchor=a)
    else:
        d.text(xy, en if LANG == "en" else zh, font=F(es if LANG == "en" else zs, True), fill=fill, anchor=a)

ROOT = r"D:\稔田新办公楼"
OUT = os.path.join(ROOT, "效果图", "各层布局")
F = lambda size, bold=False: ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc", size)
INK, GREY, RED, BLUE = (30, 32, 38), (110, 114, 120), (214, 48, 49), (30, 90, 180)
FENCE = (24, 140, 160)                                  # 围网 / 玻璃隔断
PANEL = (52, 120, 210)                                  # 11-19 装配式可拆装隔墙（岩棉夹芯板）
DOOR_WOOD = (150, 98, 52)                               # 实体门（11-10）
DEPT = {"注塑部": (246, 196, 150), "仓库": (176, 204, 236), "生产部": (196, 228, 190), "品质部": (247, 228, 156),
        "PE部": (218, 200, 238), "PMC": (178, 222, 216), "大货采购": (242, 204, 218), "法规部": (228, 210, 186),
        "人力资源部": (242, 190, 184), "公共": (214, 216, 218)}
KIND_TAG = {"clean": "无尘", "store": "仓", "lab": "", "meeting": "", "office": "", "rest": "", "room": "", "work": ""}
S = 40                     # px / m
PX0, PY0 = 120, 230        # 平面左上角（lx = 0, ly = 50）


def X(lx):
    return PX0 + lx * S


def Y(ly):
    return PY0 + (50.0 - ly) * S


def box(d, r, **kw):
    d.rectangle((X(r[0]), Y(r[3]), X(r[2]), Y(r[1])), **kw)


def vtext(img, xy, s, font, fill):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), s, font=font)
    tmp = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((2 - l, 2 - t), s, font=font, fill=fill)
    tmp = tmp.rotate(90, expand=True)
    img.alpha_composite(tmp, (int(xy[0] - tmp.width / 2), int(xy[1] - tmp.height / 2)))


def hatch(img, r, color, step=14):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    x0, y0, x1, y1 = X(r[0]), Y(r[3]), X(r[2]), Y(r[1])
    k = x0 - (y1 - y0)
    while k < x1:
        od.line((k, y1, k + (y1 - y0), y0), fill=color, width=1)
        k += step
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rectangle((x0, y0, x1, y1), fill=255)
    img.paste(Image.alpha_composite(img, ov), (0, 0), mask)


def dashed_rect(d, r, fill, width=2, dash=12, gap=8):
    pts = [(X(r[0]), Y(r[3])), (X(r[2]), Y(r[3])), (X(r[2]), Y(r[1])), (X(r[0]), Y(r[1])), (X(r[0]), Y(r[3]))]
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        k = 0.0
        while k < n:
            a, b = k / n, min(k + dash, n) / n
            d.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=fill, width=width)
            k += dash + gap


def wrap_words(d, s, font, maxw):
    """英文按词换行。"""
    out, cur = [], ""
    for w in s.split(" "):
        t = (cur + " " + w).strip()
        if cur and d.textlength(t, font=font) > maxw:
            out.append(cur)
            cur = w
        else:
            cur = t
    return out + ([cur] if cur else [])


def label(img, d, r, lines, big=False):
    """房间名放在最大矩形中间；窄房间竖排。英文名长：先按词换成几行、字号往下试，放不下再竖排。"""
    w, h = (r[2] - r[0]) * S, (r[3] - r[1]) * S
    cx, cy = (X(r[0]) + X(r[2])) / 2, (Y(r[1]) + Y(r[3])) / 2
    f1, f2 = F(24 if big else 19, True), F(16 if big else 14)
    if LANG == "en" and d.textlength(lines[0], font=f1) > w - 10:
        for sz in ((22, 20, 18) if big else (17, 15, 13)):
            fa = F(sz, True)
            rows = wrap_words(d, lines[0], fa, w - 12)
            fb = F(max(12, sz - 3))
            hh = len(rows) * (sz + 3) + (fb.size + 4 if len(lines) > 1 else 0) + 10
            if len(rows) <= 3 and hh <= h - 4 and all(d.textlength(t, font=fa) <= w - 8 for t in rows):
                tw = max([d.textlength(t, font=fa) for t in rows] + [d.textlength(lines[1], font=fb) if len(lines) > 1 else 0])
                top = cy - hh / 2
                ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
                ImageDraw.Draw(ov).rounded_rectangle((cx - tw / 2 - 6, top, cx + tw / 2 + 6, top + hh), 6, fill=(255, 255, 255, 200))
                img.alpha_composite(ov)
                d = ImageDraw.Draw(img)
                y = top + 5
                for t in rows:
                    d.text((cx, y), t, font=fa, fill=INK, anchor="mt")
                    y += sz + 3
                if len(lines) > 1:
                    d.text((cx, y + 1), lines[1], font=fb, fill=(60, 64, 70), anchor="mt")
                return
    if w < 70 and h > w:
        vtext(img, (cx, cy), " ".join(lines), F(14, True), INK)
        return
    tw = max(d.textlength(lines[0], font=f1), d.textlength(lines[1], font=f2) if len(lines) > 1 else 0)
    if tw > w - 6 and h > w:
        vtext(img, (cx - 9, cy), lines[0], F(16, True), INK)
        if len(lines) > 1:
            vtext(img, (cx + 11, cy), lines[1], F(13), GREY)
        return
    bh = (f1.size + (f2.size + 4 if len(lines) > 1 else 0)) / 2 + 6
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle((cx - tw / 2 - 8, cy - bh - 2, cx + tw / 2 + 8, cy + bh - 2), 6, fill=(255, 255, 255, 200))
    img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    d.text((cx, cy - 2), lines[0], font=f1, fill=INK, anchor="mb")
    if len(lines) > 1:
        d.text((cx, cy + 2), lines[1], font=f2, fill=(60, 64, 70), anchor="mt")


def label_bi(img, d, r, zh, en, area, big=False):
    """并列版房间名：中文一行（太长拆两行，粗）、英文按词换行（小一号）、面积；字号从大往小试，放得下为止；实在放不下就中英竖排。"""
    w, h = (r[2] - r[0]) * S, (r[3] - r[1]) * S
    cx, cy = (X(r[0]) + X(r[2])) / 2, (Y(r[1]) + Y(r[3])) / 2
    for sz in ((24, 21, 18, 16) if big else (18, 16, 14, 12)):
        fz, fe, fa = F(sz, True), F(max(11, sz - 4)), F(max(11, sz - 5))
        zrows = [zh] if d.textlength(zh, font=fz) <= w - 10 else [zh[:(len(zh) + 1) // 2], zh[(len(zh) + 1) // 2:]]
        erows = wrap_words(d, en, fe, w - 12)
        rows = [(s_, fz, INK) for s_ in zrows] + [(s_, fe, (50, 54, 60)) for s_ in erows] + [(area, fa, (70, 74, 80))]
        hh = sum(f.size + 3 for _, f, _ in rows) + 10
        tw = max(d.textlength(s_, font=f) for s_, f, _ in rows)
        if len(erows) <= 3 and hh <= h - 4 and tw <= w - 6:
            top = cy - hh / 2
            ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).rounded_rectangle((cx - tw / 2 - 6, top, cx + tw / 2 + 6, top + hh), 6, fill=(255, 255, 255, 205))
            img.alpha_composite(ov)
            d = ImageDraw.Draw(img)
            y = top + 5
            for s_, f, col in rows:
                d.text((cx, y), s_, font=f, fill=col, anchor="mt")
                y += f.size + 3
            return
    vtext(img, (cx - 8, cy), zh, F(13, True), INK)
    vtext(img, (cx + 9, cy), en, F(11), (50, 54, 60))


def tint(dept, kind, sub):
    c = DEPT.get(dept, DEPT["公共"])
    if kind == "store":
        k = 0.86
        return tuple(int(v * k) for v in c)
    if kind in ("rest", "meeting"):
        return tuple(int(v + (255 - v) * 0.55) for v in c)
    if kind in ("room", "lab") and sub:
        return tuple(int(v * 0.93) for v in c)
    return c


def biggest(rects):
    return max(rects, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))


def area_text(fl, r):
    a = FU.room_area(fl, r) if not any(s.get("parent") == r["name"] for s in fl["rooms"]) else FU.group_total(fl, r)
    unit = " m²" if LANG == "en" else "㎡"
    if r["need"] is None:
        return "%.0f%s" % (a, unit)
    flag = "" if a >= r["need"] - 3 else {"zh": "（需求 %g）", "en": " (need %g)", "bi": "（需求 / need %g）"}[LANG] % r["need"]
    return "%.0f%s%s" % (a, unit, flag)


def head(d, tz, te, sz, se, ten=30, sen=19):
    """图签：中文 / 英文 / 并列（中文标题、英文标题、中英副标题四行）。"""
    if LANG == "bi":
        d.text((60, 40), tz, font=F(34, True), fill="white", anchor="lm")
        d.text((60, 80), te, font=F(24, True), fill=(225, 228, 232), anchor="lm")
        d.text((60, 114), sz, font=F(17), fill=(200, 204, 210), anchor="lm")
        d.text((60, 136), se, font=F(15), fill=(200, 204, 210), anchor="lm")
    elif LANG == "en":
        d.text((60, 52), te, font=F(ten, True), fill="white", anchor="lm")
        d.text((60, 112), se, font=F(sen), fill=(200, 204, 210), anchor="lm")
    else:
        d.text((60, 52), tz, font=F(40, True), fill="white", anchor="lm")
        d.text((60, 112), sz, font=F(22), fill=(200, 204, 210), anchor="lm")


def building(img, d, title_bits, fl=None):
    # 外墙、柱子（按实测还原的层用本层外形）
    sh = FU.fl_shell(fl) if fl else {"W": 27.0, "D": 50.0}
    d.rectangle((X(0), Y(sh["D"]), X(sh["W"]), Y(0)), fill=(250, 250, 248))


def columns(d, fl=None):
    if fl is not None and fl.get("col_rects"):          # 按实测还原的层：柱子按图上的外包框
        for q in fl["col_rects"]:
            d.rectangle((X(q[0]), Y(q[3]), X(q[2]), Y(q[1])), fill=INK)
        return
    for lx, ly in FU.COLS:
        d.rectangle((X(lx - 0.25), Y(ly + 0.25), X(lx + 0.25), Y(ly - 0.25)), fill=INK)
    for ly in FU.WALL_COLS:
        d.rectangle((X(0.2), Y(ly + 0.25), X(0.56), Y(ly - 0.25)), fill=INK)
        d.rectangle((X(26.44), Y(ly + 0.25), X(26.8), Y(ly - 0.25)), fill=INK)


DIM = (200, 80, 30)                                     # 宽度标注（11-05）
SEAT = 0.6                                              # 产线两侧座位区（两面坐人）；11-28 晚 用户「工位与工位之间90公分」= 椅背之间，椅子区按三维 0.6 算


def dim(d, a, b, at, horiz, label):
    """尺寸线：horiz=True 时沿 x 从 a 到 b（在 ly = at），否则沿 y；两头短竖线，中间写宽度（白底）。"""
    if horiz:
        x0, x1, y = X(a), X(b), Y(at)
        d.line((x0, y, x1, y), fill=DIM, width=2)
        for x in (x0, x1):
            d.line((x, y - 7, x, y + 7), fill=DIM, width=2)
        cx, cy = (x0 + x1) / 2, y - 14
    else:
        y0, y1, x = Y(a), Y(b), X(at)
        d.line((x, y0, x, y1), fill=DIM, width=2)
        for y in (y0, y1):
            d.line((x - 7, y, x + 7, y), fill=DIM, width=2)
        cx, cy = x + 8, (y0 + y1) / 2
    f = F(15, True)
    w = d.textlength(label, font=f)
    if horiz:
        d.rectangle((cx - w / 2 - 3, cy - 10, cx + w / 2 + 3, cy + 10), fill="white")
        d.text((cx, cy), label, font=f, fill=DIM, anchor="mm")
    else:
        d.rectangle((cx - 2, cy - 10, cx + w + 4, cy + 10), fill="white")
        d.text((cx, cy), label, font=f, fill=DIM, anchor="lm")


def widths(d, fl):
    """通道宽度：走廊、电梯厅、主通道（passage）；产线之间的过道、同一排两段线之间的横过道。"""
    strips = [q for c in FU.corridors(fl) for q in c["rects"]] + [q for r in fl["rooms"] if r["kind"] == "passage" for q in r["rects"]]
    for q in strips:
        w, h = q[2] - q[0], q[3] - q[1]
        cw, full, c0, c1 = FU.clear_width(fl, q)          # 11-28 用户：标出不被产线座位占用的真实通道宽度
        lab = "%.1f m" % full if cw >= full - 0.01 else T("净 %.2f m（原 %.1f）" % (cw, full), "clear %.2f m (of %.1f)" % (cw, full))
        if w <= h:                                      # 南北向的通道：横着量宽
            dim(d, c0, c1, q[1] + h * (0.08 if cw < full - 0.01 else 0.22), True, lab)   # 带净宽的标注长，挪开横过道的标注
        else:
            dim(d, c0, c1, q[0] + w * 0.78, False, lab)
    L = [l["rect"] for l in fl.get("lines", []) if not l["name"].startswith("包装")]
    ns = lambda q: (q[3] - q[1]) > (q[2] - q[0])
    for i, a in enumerate(L):
        for b in L[i + 1:]:
            if ns(a) != ns(b):
                continue
            if ns(a):
                lo, hi = max(a[1], b[1]), min(a[3], b[3])
                if hi - lo > 1.0:                       # 并排：x 方向的间距
                    l, r = (a, b) if a[0] < b[0] else (b, a)
                    gap = r[0] - l[2] - 2 * SEAT
                    if 0 < gap < 4.5:
                        dim(d, l[2] + SEAT, r[0] - SEAT, lo + (hi - lo) * 0.62, True, "%.1f m" % gap)
                elif abs((a[0] + a[2]) - (b[0] + b[2])) < 0.4:   # 同一排前后两段：横过道
                    s_, n_ = (a, b) if a[1] < b[1] else (b, a)
                    gap = n_[1] - s_[3]
                    if 0 < gap < 10:
                        dim(d, s_[3], n_[1], (a[0] + a[2]) / 2 + 0.9, False, "%.1f m" % gap)
            else:
                lo, hi = max(a[0], b[0]), min(a[2], b[2])
                if hi - lo > 1.0:
                    l, r = (a, b) if a[1] < b[1] else (b, a)
                    gap = r[1] - l[3] - 2 * SEAT
                    if 0 < gap < 4.5:
                        dim(d, l[3] + SEAT, r[1] - SEAT, lo + (hi - lo) * 0.62, False, "%.1f m" % gap)
    # 12-02 潜伏 AGV 线头区：线头对着墙、设备、暂放区的（对着别的线的就是上面的横过道），标线头到挡住的东西的进深
    for h in FU.agv_heads(fl):
        if h["by"] == "产线" or h["depth"] > 6:
            continue
        (ax_, ay_), (bx_, by_) = h["a"], h["b"]
        lab = T("线头区 %.2f m" % h["depth"], "head zone %.2f m" % h["depth"])
        if h["head"] == "N":
            dim(d, ay_, by_, ax_ + 0.9, False, lab)
        else:
            dim(d, bx_, ax_, ay_ + 0.9, True, lab)


def draw_floor(name, fl):
    W, H = 2200, PY0 + 50 * S + 260
    # 画布先多留高度，最后按内容裁：并列版的说明比图长，原来超出 H 的字画不上，裁出来是一条黑底（11-10）
    img = Image.new("RGBA", (W, H + 2400), "white")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 150), fill=(31, 35, 41))
    b28 = name.startswith("28")
    cad = fl.get("source") == "cad"
    if cad:                                             # 11-17 起按装修公司实测平面布置图还原
        sh = FU.fl_shell(fl)
        lns = fl.get("lines", [])
        has_cad, n_add = any(not l.get("added") for l in lns), sum(1 for l in lns if l.get("added"))
        if not n_add:
            add_zh = add_en = ""
        elif has_cad:                                   # 11-24 26栋3F：图上有线，另加了包装台
            add_zh, add_en = "；另加 %d 条台（图上没有，待生产确认）" % n_add, "; %d bench(es) added (not on the drawing, to be confirmed)" % n_add
        elif name == "26栋2F":                          # 11-19 按旧排布补回
            add_zh, add_en = "；产线台和设备图上没有，按旧排布补回（待生产确认）", "; line benches and machines are not on the drawing, added back from the earlier layout (to be confirmed)"
        else:                                           # 11-23 28栋3F 试产线按车间设备清单加
            add_zh, add_en = "；产线台图上没有，按车间设备清单加（待生产确认）", "; line benches are not on the drawing, added per the department equipment list (to be confirmed)"
        head(d, "凯颜集团 · 稔田厂区　" + FU.FLOOR_TITLES[name], "Kaiyan Group · Rentian site   " + E(FU.FLOOR_TITLES[name]),
             "按匠芯装饰实测平面布置图（V.1，2026-11-13）还原：外形 %.2f × %.2f m、柱子、楼梯货梯、隔墙、门%s都照图%s" % (sh["W"], sh["D"], "、产线台" if has_cad else "、办公桌椅" if fl.get("furniture") else "", add_zh),
             "Reproduced from the contractor's surveyed layout plan (Jiangxin, V.1, 2026-11-13): %.2f × %.2f m shell, columns, stairs, lift, "
             "partitions, doors%s as drawn%s" % (sh["W"], sh["D"], ", line benches" if has_cad else ", office furniture" if fl.get("furniture") else "", add_en))
    else:
        head(d, "凯颜集团 · 稔田厂区　" + FU.FLOOR_TITLES[name], "Kaiyan Group · Rentian site   " + E(FU.FLOOR_TITLES[name]),
             "按 10-29《新厂房各部门需求调查》全部需求排布 · 结构按 1幢 %s 消防图（楼梯、货梯、洗手间、柱子不动；现租户轻隔墙不保留）%s"
             % (name[-2:], "；28栋按同结构假设" if b28 else ""),
             "All items of the 10-29 department survey · structure per the Building 1 %s fire plan (stairs, lift, toilets, columns fixed; "
             "tenant partitions removed)%s" % (name[-2:], "; Bldg 28 assumed identical" if b28 else ""))
    building(img, d, None, fl)
    # 走廊、楼梯、货梯、洗手间
    for c in FU.corridors(fl):
        for r in c["rects"]:
            box(d, r, fill=(240, 241, 238))
    if FU.CORRIDOR[0] in FU.corridors(fl):
        vtext(img, ((X(7.0) + X(9.0)) / 2, (Y(4) + Y(43)) / 2), T("走廊（连两座楼梯、货梯）", "Corridor (links both stairs and the freight lift)"),
              F(16, True), GREY)
    if FU.CORRIDOR[1] in FU.corridors(fl):
        d.text(((X(7.0) + X(18.0)) / 2, (Y(43.4) + Y(46.2)) / 2), T("电梯厅", "Lift lobby"), font=F(16, True), fill=GREY, anchor="mm")
    for c in FU.fl_cores(fl):
        r = c["rects"][0]
        box(d, r, fill=(210, 212, 214), outline=INK, width=3)
        if c["kind"] == "core" and "楼梯" in c["name"]:
            k = r[0] + 1.0
            while k < r[2] - 1.0:
                d.line((X(k), Y(r[3] - 0.3), X(k), Y(r[1] + 0.3)), fill=(170, 172, 174), width=2)
                k += 0.5
        if LANG == "bi":
            cx_, cy_ = (X(r[0]) + X(r[2])) / 2, (Y(r[1]) + Y(r[3])) / 2
            d.text((cx_, cy_ - 1), c["name"], font=F(15, True), fill=INK, anchor="mb")
            d.text((cx_, cy_ + 3), E(c["name"]), font=F(12, True), fill=INK, anchor="mt")
        else:
            d.text(((X(r[0]) + X(r[2])) / 2, (Y(r[1]) + Y(r[3])) / 2), N(c["name"]), font=F(17 if LANG == "zh" else 14, True), fill=INK, anchor="mm")
        for dr in c["doors"]:
            d.line((X(dr[0]), Y(dr[1]), X(dr[2]), Y(dr[3])), fill="white", width=6)
    # 房间：先画母车间，再画子房间
    rooms = sorted(fl["rooms"], key=lambda r: 1 if r.get("parent") else 0)
    for r in rooms:
        col = tint(r["dept"], r["kind"], bool(r.get("parent")))
        for q in r["rects"]:
            box(d, q, fill=col)
            if r["kind"] == "clean":
                hatch(img, q, (90, 140, 210, 70))
        d = ImageDraw.Draw(img)
    for z in fl.get("zones", []):
        dashed_rect(d, z["rect"], (60, 110, 190), 3)
        q = z["rect"]
        for i_, s_ in enumerate([z["name"], E(z["name"])] if LANG == "bi" else [N(z["name"])]):
            d.text(((X(q[0]) + X(q[2])) / 2, Y(q[3]) + 14 + 22 * i_), s_, font=F(17 if i_ == 0 else 15, True), fill=(60, 110, 190), anchor="mt")
    for nm, q in fl.get("equip", []):
        d.rectangle((X(q[0]), Y(q[3]), X(q[2]), Y(q[1])), outline=(120, 124, 130), width=1, fill=(232, 234, 236))
        if nm == "垂直输送机":                            # 料箱提升机（11-04）：井道画深色，南面出箱口
            d.rectangle((X(q[0]), Y(q[3]), X(q[2]), Y(q[1])), outline=(200, 90, 30), width=3, fill=(250, 226, 205))
            d.rectangle((X(q[0] + 0.2), Y(q[1]), X(q[2] - 0.2), Y(q[1] - 0.7)), outline=(200, 90, 30), width=2, fill=(255, 240, 228))
            for i_, s_ in enumerate(["垂直输送机", "Vertical conveyor"] if LANG == "bi" else [T("垂直输送机", "Vertical conveyor")]):
                d.text(((X(q[0]) + X(q[2])) / 2, Y(q[1] - 0.7) + 4 + 18 * i_), s_, font=F(14 if i_ == 0 else 12, True), fill=(200, 90, 30), anchor="mt")
    for f in fl.get("furniture", []):                   # 按实测还原的层：图上的办公桌椅、会议桌、前台、更衣柜
        q = f["rect"]
        if f["type"] in ("椅子", "吧凳"):
            cx, cy, rr = X((q[0] + q[2]) / 2), Y((q[1] + q[3]) / 2), max(3, (q[2] - q[0]) * S * 0.4)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(150, 156, 164) if f["type"] == "椅子" else (160, 130, 108))
        elif f["type"] == "沙发":                          # 11-27 接待区沙发：浅棕底，靠背那边画深一道
            d.rectangle((X(q[0]), Y(q[3]), X(q[2]), Y(q[1])), fill=(214, 196, 178), outline=(120, 96, 76), width=1)
            bk = 0.2
            b = {"n": (q[0], q[1], q[2], q[1] + bk), "s": (q[0], q[3] - bk, q[2], q[3]),
                 "e": (q[0], q[1], q[0] + bk, q[3]), "w": (q[2] - bk, q[1], q[2], q[3])}[f.get("face", "n")]
            d.rectangle((X(b[0]), Y(b[3]), X(b[2]), Y(b[1])), fill=(160, 130, 108))
        else:
            d.rectangle((X(q[0]), Y(q[3]), X(q[2]), Y(q[1])), fill=(205, 210, 216) if (f["type"] == "更衣柜" or "柜" in f.get("name", "")) else (236, 230, 214), outline=(120, 110, 90), width=1)
    for ln in fl.get("lines", []):
        q = ln["rect"]
        d.rectangle((X(q[0]), Y(q[3]), X(q[2]), Y(q[1])), fill=(70, 78, 88))
        if ln["name"]:
            if (q[3] - q[1]) > (q[2] - q[0]):
                d.text(((X(q[0]) + X(q[2])) / 2, Y(q[1]) + 6), LN(ln["name"]), font=F(14, True), fill=(70, 78, 88), anchor="mt")
            else:
                d.text((X(q[2]) + 6, (Y(q[1]) + Y(q[3])) / 2), LN(ln["name"]), font=F(14, True), fill=(70, 78, 88), anchor="lm")
    for nm, q in fl.get("equip", []):                      # 11-23 车间设备清单里的设备（FU.DEV）：画在产线上面，写短名（放不下就不写）
        if nm not in getattr(FU, "DEV", {}):
            continue
        dv = FU.DEV[nm]
        d.rectangle((X(q[0]), Y(q[3]), X(q[2]), Y(q[1])), fill=(214, 228, 246), outline=(46, 92, 160), width=2)
        lab = dv[4] if LANG == "en" else dv[3]
        wpx, hpx = X(q[2]) - X(q[0]), Y(q[1]) - Y(q[3])
        cx, cy = (X(q[0]) + X(q[2])) / 2, (Y(q[1]) + Y(q[3])) / 2
        for fs in (14, 13, 12, 11, 10):
            fnt = F(fs, True)
            bb = d.textbbox((0, 0), lab, font=fnt)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            if tw <= wpx - 2 and th <= hpx - 2:
                d.text((cx, cy), lab, font=fnt, fill=(30, 60, 120), anchor="mm")
                break
            if hpx > wpx and tw <= hpx - 2 and th <= wpx - 2:      # 竖着的工位（南北向的线上）：字转 90° 竖着写
                tile = Image.new("RGBA", (tw + 4, th + 6), (0, 0, 0, 0))
                ImageDraw.Draw(tile).text(((tw + 4) / 2, (th + 6) / 2), lab, font=fnt, fill=(30, 60, 120, 255), anchor="mm")
                tile = tile.rotate(90, expand=True)
                img.paste(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)), tile)
                break
    # 隔墙（房间外框）和门
    # 玻璃隔断后画，压在相邻实墙上；有隐私需要的房间（private，11-10）最后画，它和玻璃房间共用的墙是实墙
    core_edges = [e for c in FU.fl_cores(fl) for e in FU.outline(c["rects"])]

    def stroke_walls(r, color, skip_existing):
        """沿房间外框（同一房间几个矩形的共边不算）画 4 px 墙线，压在墙中线上。skip_existing：外墙和现有楼梯、货梯、洗手间的墙
        那几段不画——玻璃隔断房间挨着它们的那一边是现有实墙，不是玻璃（11-10 验货房挨洗手间）。"""
        for h, at, a, b in FU.outline(r["rects"]):
            cuts = []
            if skip_existing:
                if FU.fl_on_ext(fl, h, at, 0.01):
                    continue
                cuts = [(s0, s1) for h2, at2, s0, s1 in core_edges if h2 == h and abs(at2 - at) < 0.06]
            for s0, s1 in FU._cut(a, b, cuts):
                if h:
                    d.rectangle((X(s0) - 2, Y(at) - 2, X(s1) + 2, Y(at) + 2), fill=color)
                else:
                    d.rectangle((X(at) - 2, Y(s1) - 2, X(at) + 2, Y(s0) + 2), fill=color)

    for r in sorted(rooms, key=lambda r: 2 if r.get("private") else 1 if r.get("glass") else 0):
        if r.get("wall", True) and r.get("private"):     # 实体墙（11-10）：粗黑线，盖住相邻的玻璃隔断线
            stroke_walls(r, INK, False)
            continue
        if r.get("wall", True) and r.get("glass"):       # 玻璃隔断（11-05）：用围网 / 玻璃隔断的颜色
            stroke_walls(r, FENCE, True)
            continue
        for q in r["rects"]:
            if cad and (r.get("enclosed") or not r.get("parent")):   # 按实测还原的层：墙按图另画，房间不再描框
                continue
            if not r.get("wall", True):                  # 不砌墙的车间、货架区：虚线框（11-19 返工区：黄色虚线，地面黄线划区）
                dashed_rect(d, q, (225, 160, 0) if r.get("rework") else GREY, 3 if r.get("rework") else 2)
            else:
                box(d, q, outline=INK, width=1 if r.get("parent") else 3)
    if cad:                                             # 图上的隔墙（中心线、按墙厚画）和门：门洞留白，门扇画一道棕线（玻璃门青色）
        for h, at, a, b, t, typ in FU.cad_walls(fl):
            w = max(4, int(round(t * S)))
            col = FENCE if typ == "玻璃" else INK
            if typ == "装配式":                         # 11-19 装配式可拆装隔墙：蓝色、画宽一点，中间一道白线（双线墙板）
                w = max(w, 9)
                if h:
                    d.rectangle((X(a), Y(at) - w / 2, X(b), Y(at) + w / 2), fill=PANEL)
                    d.line((X(a) + 2, Y(at), X(b) - 2, Y(at)), fill="white", width=2)
                else:
                    d.rectangle((X(at) - w / 2, Y(b), X(at) + w / 2, Y(a)), fill=PANEL)
                    d.line((X(at), Y(b) + 2, X(at), Y(a) - 2), fill="white", width=2)
                continue
            if h:
                d.rectangle((X(a), Y(at) - w / 2, X(b), Y(at) + w / 2), fill=col)
            else:
                d.rectangle((X(at) - w / 2, Y(b), X(at) + w / 2, Y(a)), fill=col)
        for dr in FU.cad_doors(fl):
            q = dr["seg"]
            d.line((X(q[0]), Y(q[1]), X(q[2]), Y(q[3])), fill="white", width=7)
            d.line((X(q[0]), Y(q[1]), X(q[2]), Y(q[3])), fill=(214, 48, 49) if "卷" in dr.get("type", "") else DOOR_WOOD, width=3)
            if "疏散门" in dr.get("type", ""):              # 12-04 28栋2F 更衣区北墙疏散门（只出不进）：门洞南边（更衣区里）写字
                hz = abs(q[1] - q[3]) < 0.02
                cx, cy = (X(q[0]) + X(q[2])) / 2, (Y(q[1]) + Y(q[3])) / 2
                d.text((cx, cy + 7) if hz else (cx + 7, cy), T("疏散门（只出不进）", "Emergency exit (exit only)"), font=F(13 if LANG == "zh" else 11, True),
                       fill=(40, 140, 70), anchor="mt" if hz else "lm")
    # 围网 / 玻璃隔断（走廊经过敞开车间、暂放区的几段，上锁的围笼）；围网门是房间的门，下面画成白色缺口
    for h, at, a, b in FU.fence_lines(fl):
        seg = (X(a), Y(at), X(b), Y(at)) if h else (X(at), Y(b), X(at), Y(a))
        d.line(seg, fill=FENCE, width=5)
    # 同一房间多个矩形之间的共边不画墙：用房间色盖掉内边
    for r in rooms:
        if len(r["rects"]) > 1 and not r.get("split"):
            col = tint(r["dept"], r["kind"], bool(r.get("parent")))
            # 内边穿过子房间的那一段用子房间的颜色盖（11-10：原来用母房间的颜色，在接待会议室中间画出一道绿线）
            kids = [(k, tint(s["dept"], s["kind"], True)) for s in rooms if s.get("parent") == r["name"] for k in s["rects"]]
            for i, p in enumerate(r["rects"]):
                for q in r["rects"][i + 1:]:
                    if abs(p[1] - q[3]) < 0.02 or abs(p[3] - q[1]) < 0.02:
                        yy = p[1] if abs(p[1] - q[3]) < 0.02 else p[3]
                        a, b = max(p[0], q[0]), min(p[2], q[2])
                        if b > a:
                            d.line((X(a) + 3, Y(yy), X(b) - 3, Y(yy)), fill=col, width=5)
                        for k, kc in kids:
                            s0, s1 = max(a, k[0]), min(b, k[2])
                            if k[1] + 0.06 < yy < k[3] - 0.06 and s1 > s0:
                                d.line((X(s0) + 3, Y(yy), X(s1) - 3, Y(yy)), fill=kc, width=5)
                    if abs(p[0] - q[2]) < 0.02 or abs(p[2] - q[0]) < 0.02:
                        xx = p[0] if abs(p[0] - q[2]) < 0.02 else p[2]
                        a, b = max(p[1], q[1]), min(p[3], q[3])
                        if b > a:
                            d.line((X(xx), Y(b) + 3, X(xx), Y(a) - 3), fill=col, width=5)
                        for k, kc in kids:
                            s0, s1 = max(a, k[1]), min(b, k[3])
                            if k[0] + 0.06 < xx < k[2] - 0.06 and s1 > s0:
                                d.line((X(xx), Y(s1) + 3, X(xx), Y(s0) - 3), fill=kc, width=5)
        for dr in r.get("doors", []):
            d.line((X(dr[0]), Y(dr[1]), X(dr[2]), Y(dr[3])), fill="white", width=7)
    for r in rooms:                                     # 门扇（11-10）：门洞里一条细线，青色 = 玻璃门，棕色 = 实体门；别的房间只留门洞
        if r.get("wall", True) and (r.get("glass") or r.get("private")):
            for dr in r.get("doors", []):
                d.line((X(dr[0]), Y(dr[1]), X(dr[2]), Y(dr[3])), fill=DOOR_WOOD if r.get("private") else FENCE, width=3)
    for dr in fl.get("open", []):                       # 整段敞开（拆了隔断）：盖掉房间外框
        d.line((X(dr[0]), Y(dr[1]), X(dr[2]), Y(dr[3])), fill=(240, 241, 238), width=7)
    widths(d, fl)                                      # 通道、过道宽度（11-05）
    for kind, q, *_ in fl.get("entries", []):
        if kind == "风淋":
            d.rectangle((X(q[0]), Y(q[3]), X(q[2]), Y(q[1])), fill=(214, 48, 49))
            d.text((X(q[2]) + 4, (Y(q[1]) + Y(q[3])) / 2), T("风淋", "Air shower"), font=F(15 if LANG == "zh" else 13, True), fill=RED, anchor="lm")
        elif kind == "传递窗":
            d.rectangle((X(q[0]), Y(q[3]) - 4, X(q[2]), Y(q[1]) + 4), fill=(120, 130, 140), outline=INK)
            d.text(((X(q[0]) + X(q[2])) / 2, Y(q[3]) - 8), T("传递窗", "Pass box"), font=F(14 if LANG == "zh" else 13, True), fill=BLUE, anchor="mb")
        elif kind == "逃生门":                            # 只出不进（11-04）
            d.line((X(q[0]), Y(q[1]), X(q[2]), Y(q[3])), fill=(40, 160, 80), width=8)
            d.text(((X(q[0]) + X(q[2])) / 2, Y(q[1]) - 8), T("逃生门（只出不进）", "Escape door (exit only)"), font=F(14 if LANG == "zh" else 12, True), fill=(40, 140, 70), anchor="mb")
        else:
            d.line((X(q[0]), Y(q[1]), X(q[2]), Y(q[3])), fill=(30, 90, 180), width=8)
            d.text((X(q[0]) + 10, (Y(q[1]) + Y(q[3])) / 2), T("物料入口（货梯来）", "Material entry (from lift)"), font=F(15, True), fill=BLUE, anchor="lm")
    if name in FU.BRIDGE_DOORS:                          # 3F 连廊：外墙门洞 + 墙外一小段 + 去向（整段在布局页总图上）
        side, a, b = FU.BRIDGE_DOORS[name]
        y = 50.0 if side == "N" else 0.0
        q = next(r for r in FU.bridge_local(name) if (r[1] > 49.9 if side == "N" else r[3] < 0.1))
        stub = [q[0], 50.0, q[2], 51.4] if side == "N" else [q[0], -1.4, q[2], 0.0]
        d.rectangle((X(stub[0]), Y(stub[3]), X(stub[2]), Y(stub[1])), fill=(225, 232, 240), outline=INK, width=2)
        d.line((X(a), Y(y), X(b), Y(y)), fill="white", width=10)
        ym = (Y(stub[1]) + Y(stub[3])) / 2
        if side == "N":
            say(d, (X(stub[2]) + 10, ym), "3F 连廊 → 28栋 3F（Z 形，约 22 m）", "3F bridge → Bldg 28 3F (Z-shaped, ~22 m)", "l", BLUE)
        else:
            say(d, (X(stub[0]) - 10, ym), "3F 连廊 → 26栋 3F（Z 形，约 22 m）", "3F bridge → Bldg 26 3F (Z-shaped, ~22 m)", "r", BLUE)
    columns(d, fl)
    # 房间名
    for r in rooms:
        if r["name"] == "共用办公区":
            continue
        q = r.get("label_rect") or biggest(r["rects"])                      # 12-01 label_rect：名字放在这块里（让开设备的字）
        if any(s.get("parent") == r["name"] for s in fl["rooms"]):            # 母车间：名字放在子房间以外最大的一块
            free = lambda t: max(0, t[2] - t[0]) * max(0, t[3] - t[1])
            best = None
            for q in map(list, r["rects"]):                                  # 每块各扣掉子房间，取剩下最大的（最大那块可能被子房间占满）
                for s_ in fl["rooms"]:
                    if s_.get("parent") != r["name"]:
                        continue
                    for k in s_["rects"]:
                        if not (k[0] < q[2] and q[0] < k[2] and k[1] < q[3] and q[1] < k[3]):
                            continue
                        cands = [[q[0], q[1], k[0], q[3]], [k[2], q[1], q[2], q[3]], [q[0], q[1], q[2], k[1]], [q[0], k[3], q[2], q[3]]]
                        q = max(cands, key=free)
                if best is None or free(q) > free(best):
                    best = q
            q = best
        tag = KIND_TAG.get(r["kind"], "")
        if LANG == "bi":
            label_bi(img, d, q, r["name"] + ("（无尘）" if tag == "无尘" else ""), E(r["name"]) + (" (cleanroom)" if tag == "无尘" else ""),
                     area_text(fl, r), big=r["kind"] in ("clean", "work"))
        else:
            label(img, d, q, [N(r["name"]) + (T("（无尘）", " (cleanroom)") if tag == "无尘" else ""), area_text(fl, r)],
                  big=r["kind"] in ("clean", "work"))
    # 外墙上的现有门（按实测还原的层：图上标的吊装口 / 卷闸门）
    sh = FU.fl_shell(fl)
    BWm, BDm = sh["W"], sh["D"]
    if cad:
        for e in fl.get("equip_cad", []):
            q = e.get("seg")
            if not q or "卷" not in e["name"]:
                continue
            if abs(q[0] - q[2]) < 0.05:                     # 东西墙上
                xw = X(0) if q[0] < BWm / 2 else X(BWm)
                d.rectangle((xw - 10, Y(max(q[1], q[3])), xw + 10, Y(min(q[1], q[3]))), fill=(30, 90, 180))
                vtext(img, (xw + (-32 if q[0] < BWm / 2 else 32), (Y(q[1]) + Y(q[3])) / 2), T("吊装口 / 卷闸门", "Hoisting roller door"), F(15 if LANG == "zh" else 13, True), BLUE)
            else:                                           # 南北墙上
                yw = Y(0) if q[1] < BDm / 2 else Y(BDm)
                d.rectangle((X(min(q[0], q[2])), yw - 10, X(max(q[0], q[2])), yw + 10), fill=(30, 90, 180))
                d.text(((X(q[0]) + X(q[2])) / 2, yw + (40 if q[1] < BDm / 2 else -40)), T("吊装口 / 卷闸门", "Hoisting roller door"), font=F(15 if LANG == "zh" else 13, True), fill=BLUE, anchor="mm")
    elif name == "28栋2F":
        d.rectangle((X(0) - 10, Y(30.6), X(0.2), Y(26.5)), fill=(30, 90, 180))
        vtext(img, (X(0) - 32, (Y(30.6) + Y(26.5)) / 2), T("2F 吊装卷帘门（现有）", "2F hoist door (existing)"), F(15 if LANG == "zh" else 13, True), BLUE)
    elif name == "28栋3F":
        d.rectangle((X(0) - 10, Y(7.0), X(0.2), Y(4.0)), fill=(30, 90, 180))
        vtext(img, (X(0) - 32, (Y(7.0) + Y(4.0)) / 2), T("3F 卷帘门（现有）", "3F roller door"), F(15 if LANG == "zh" else 13, True), BLUE)
    d.rectangle((X(0), Y(BDm), X(BWm), Y(0)), outline=INK, width=6)
    # 方位、比例
    d.text((X(BWm / 2), Y(BDm) - 24), T("北", "N"), font=F(22, True), fill=INK, anchor="mb")
    d.text((X(-0.4), Y(25)), T("西", "W"), font=F(22, True), fill=INK, anchor="rm")
    d.text((X(BWm + 0.4), Y(25)), T("东", "E"), font=F(22, True), fill=INK, anchor="lm")
    d.text((X(BWm / 2), Y(0) + 14), T("南（%g m × %g m）" % (BWm, BDm), "S (%g m × %g m)" % (BWm, BDm)), font=F(20, True), fill=INK, anchor="mt")
    for k in range(3):
        d.rectangle((X(0) + k * 5 * S, Y(0) + 70, X(0) + (k + 1) * 5 * S, Y(0) + 80), fill=INK if k % 2 == 0 else "white", outline=INK)
    d.text((X(0), Y(0) + 88), "0", font=F(15), fill=INK, anchor="mt")
    d.text((X(15), Y(0) + 88), "15 m", font=F(15), fill=INK, anchor="mt")
    # 右侧：面积表
    tx = X(27) + 120
    d.text((tx, PY0), T("房间 · 面积（m²）", "Rooms · area (m²)"), font=F(28, True), fill=INK)
    yy = PY0 + 52
    d.text((tx + 30, yy), T("名称", "Room"), font=F(18, True), fill=GREY)
    d.text((tx + 520, yy), T("需求", "Need"), font=F(18, True), fill=GREY, anchor="ra")
    d.text((tx + 640, yy), T("本稿", "Plan"), font=F(18, True), fill=GREY, anchor="ra")
    d.text((tx + 760, yy), T("差额", "Diff."), font=F(18, True), fill=GREY, anchor="ra")
    yy += 34
    for r in fl["rooms"]:
        if r["name"] == "共用办公区":
            continue
        kids = any(s.get("parent") == r["name"] for s in fl["rooms"])
        a = FU.group_total(fl, r) if kids else FU.room_area(fl, r)
        sub = bool(r.get("parent")) and not r.get("req")
        d.rectangle((tx, yy + 4, tx + 18, yy + 22), fill=DEPT.get(r["dept"], DEPT["公共"]), outline=INK)
        nm = ("　└ " if sub else "") + N(r["name"])
        d.text((tx + 30, yy), ("　└ " + r["name"] if sub else r["name"]) if LANG == "bi" else nm, font=F(18, not sub), fill=INK if not sub else GREY)
        if LANG == "bi":                                 # 并列版：中文名下面一行英文
            d.text((tx + 30 + (38 if sub else 0), yy + 24), E(r["name"]), font=F(14), fill=GREY)
        if r["need"] is not None:
            d.text((tx + 520, yy), "%g" % r["need"], font=F(18), fill=INK, anchor="ra")
        d.text((tx + 640, yy), "%.0f" % a, font=F(18, not sub), fill=INK, anchor="ra")
        if r["need"] is not None and not sub:
            diff = a - r["need"]
            d.text((tx + 760, yy), "%+.0f" % diff, font=F(18, True), fill=RED if diff < -3 else (40, 140, 70), anchor="ra")
        yy += 46 if LANG == "bi" else 30
    s = FU.summary()[name]
    yy += 16
    d.line((tx, yy, tx + 780, yy), fill=GREY, width=1)
    yy += 12
    zh_, en_ = ("本层可分配约 %.0f m²，已排 %.0f m²（不含楼梯、货梯、洗手间、走廊、电梯厅）" % (s["cap"], s["used"]),
                "Assignable about %.0f m², planned %.0f m² (excl. stairs, lift, toilets, corridor, lobby)" % (s["cap"], s["used"]))
    if LANG == "bi":
        d.text((tx, yy), zh_, font=F(18), fill=INK)
        yy += 26
        d.text((tx, yy), en_, font=F(15), fill=GREY)
    else:
        d.text((tx, yy), en_ if LANG == "en" else zh_, font=F(18 if LANG == "zh" else 17), fill=INK)
    yy += 40
    notes = (NOTES_EN if LANG == "en" else NOTES).get(name, [])
    if fl.get("source") == "cad":                      # 按实测还原的层：说明用这一层自己的（以前那些调整记录作废）
        notes = fl.get("notes_en" if LANG == "en" else "notes", [])
    if notes:
        d.text((tx, yy), T("说明", "Notes"), font=F(22, True), fill=INK)
        yy += 36
        for i_, n in enumerate(notes):
            for ln in wrap(d, n, F(18), 780):
                d.text((tx, yy), ln, font=F(18), fill=INK)
                yy += 28
            if LANG == "bi":                             # 并列版：每段中文下面跟英文
                for ln in wrap_words(d, (fl.get("notes_en", []) if fl.get("source") == "cad" else NOTES_EN[name])[i_], F(15), 780):
                    d.text((tx, yy), ln, font=F(15), fill=GREY)
                    yy += 22
            yy += 6
    # 图例。并列版中英都写、字长：一项放不下就换行，不伸进右边的说明栏（11-10：原来和说明叠在一起）
    ly_ = Y(0) + 130
    x = PX0
    tl = lambda s_: d.textlength(s_, font=F(17))

    def fit(adv):
        nonlocal x, ly_
        if LANG == "bi" and x > PX0 and x + adv - 28 > tx - 40:
            x, ly_ = PX0, ly_ + 34

    for k in ("生产部", "品质部", "PE部", "PMC", "大货采购", "法规部", "人力资源部"):
        adv = (150 if len(k) > 3 else 110) if LANG == "zh" else 38 + tl(N(k)) + 28
        fit(adv)
        d.rectangle((x, ly_, x + 30, ly_ + 22), fill=DEPT[k], outline=INK)
        d.text((x + 38, ly_ + 11), N(k), font=F(17), fill=INK, anchor="lm")
        x += adv
    ly_ += 40
    x = PX0
    d.rectangle((x, ly_, x + 30, ly_ + 22), fill=DEPT["生产部"], outline=INK)
    hatch(img, [(x - PX0) / S, 50 - (ly_ + 22 - PY0) / S, (x + 30 - PX0) / S, 50 - (ly_ - PY0) / S], (90, 140, 210, 110), 6)
    d = ImageDraw.Draw(img)
    t_ = T("无尘车间（风淋进）", "Cleanroom (via air shower)")
    d.text((x + 38, ly_ + 11), t_, font=F(17), fill=INK, anchor="lm")
    x += 230 if LANG == "zh" else 290 if LANG == "en" else 38 + tl(t_) + 34
    t_ = T("流水线", "Line")
    adv = 140 if LANG == "zh" else 120 if LANG == "en" else 48 + tl(t_) + 34
    fit(adv)
    d.rectangle((x, ly_ + 6, x + 40, ly_ + 14), fill=(70, 78, 88))
    d.text((x + 48, ly_ + 11), t_, font=F(17), fill=INK, anchor="lm")
    x += adv
    t_ = T("柱子", "Column")
    adv = 110 if LANG == "zh" else 130 if LANG == "en" else 30 + tl(t_) + 34
    fit(adv)
    d.rectangle((x, ly_ + 2, x + 22, ly_ + 20), fill=INK)
    d.text((x + 30, ly_ + 11), t_, font=F(17), fill=INK, anchor="lm")
    x += adv
    t_ = T("预留区", "Reserved")
    adv = 130 if LANG == "zh" else 150 if LANG == "en" else 48 + tl(t_) + 34
    fit(adv)
    dashed_rect(d, [(x - PX0) / S, 50 - (ly_ + 22 - PY0) / S, (x + 40 - PX0) / S, 50 - (ly_ - PY0) / S], (60, 110, 190), 2, 6, 4)
    d.text((x + 48, ly_ + 11), t_, font=F(17), fill=INK, anchor="lm")
    x += adv
    t_ = T("围网 / 玻璃隔断（白色缺口是门）", "Mesh / glass partition (white gap = gate)")
    fit(48 + tl(t_) + 34)
    d.line((x, ly_ + 11, x + 40, ly_ + 11), fill=FENCE, width=5)
    d.text((x + 48, ly_ + 11), t_, font=F(17), fill=INK, anchor="lm")
    x += 48 + tl(t_) + 34
    if any(w_[5] == "装配式" for w_ in (FU.cad_walls(fl) or [])):   # 11-19 这一层有装配式可拆装隔墙才列
        t_ = T("装配式可拆装隔墙（岩棉夹芯板）", "Demountable modular partition (rock-wool panel)")
        if x + 48 + tl(t_) > W - 40 or LANG == "bi":
            x, ly_ = PX0, ly_ + 34
        d.rectangle((x, ly_ + 6, x + 40, ly_ + 16), fill=PANEL)
        d.line((x + 2, ly_ + 11, x + 38, ly_ + 11), fill="white", width=2)
        d.text((x + 48, ly_ + 11), t_, font=F(17), fill=INK, anchor="lm")
    img = img.crop((0, 0, W, max(H, yy + 40, ly_ + 62)))
    return img


def wrap(d, text, font, maxw):
    if LANG == "en":
        return wrap_words(d, text, font, maxw)
    lines, cur = [], ""
    for ch in re.findall(r"[A-Za-z0-9.]+|.", text, flags=re.S):   # 11-19：英文、数字连成一段不拆（原来「ISO 13485」会断成「134 / 85」）
        if d.textlength(cur + ch, font=font) <= maxw or ch in "，。、；：）":
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


NOTES = {
    "26栋2F": [
        "11-03：裁切 / 绣花和车缝合成一个车间放南头；电梯厅旁原来的更衣、休息区拆墙改成自动化产线预留，放大到 150 m²（西北角一整块）。",
        "11-03 拆隔断：走廊西侧整段敞开（裁切西带、物料暂放区、半成品暂放仓都不砌墙、不装围网），东北角物料缓冲间、洁具间不砌墙；裁切车间东带部分仍围起来，激光机局部排风。",
        "11-04：组装车间不是无尘车间，隔断和更衣风淋拆掉，对走廊、电梯厅敞开，人从走廊直接进（进口放静电测试）；物料：货梯 → 西带物料暂放区 → 车间。员工休息室去掉。",
        "组装车间约 539 m²（需求 800，含西带 4 条线所在整段、排废房、充磁房；11-09 东墙边又划出设备 / 治具房约 99 m²）：裁切 / 绣花 + 车缝东带扩到约 430 m²（11-04），再留 150 m² 预留，东带只剩 1 条东西向线（两面坐人），西带 4 条；裁切西带南头放物料（11-04）。",
    ],
    "26栋3F": [
        "11-04：「26栋3楼要和28栋2楼的布局是一样的」——格局照 28栋2F：塑胶包胶组装（无尘）占西带、原走廊和 18 m 柱线以西，西带 4 条长线、中间 2 条南北向线（各 14 m），主通道沿 9 m 柱线贯通；共 6 条线。",
        "动线：南楼梯 → 更衣（北墙出风淋，东头逃生门）→ 组装 → 东南角老化房 → 北墙传递窗 → 包装车间②（18 m 柱线以东，砌墙，2 条包装线由南往北）→ 东北角电梯厅门 → 货梯下楼。",
        "东南角约 150 m² 做老化房（同 28栋2F，11-04）；PE 工装治具、生产治具区、生产半成品暂放仓不放这层了（试过把包装车间往北挪、放回工装治具，包装只剩约 209 m²，离需求太远，不动）；刷胶房在西南角（= 电晕房的位置）。东北角是包材区（3F 连廊 11-04 去掉）；物料坐货梯上来，经电梯厅从西北物料门进组装车间。",
        "去掉的：合格待入库、纸箱暂存、预留自动化产线 200 m²（28栋2F 也去掉了）；成品待检 11-16 在包装线出口加回（成品待检 / FQC 检验区）。包装车间② 约 287 m²（需求 350），包材约 56（需求 80），不够的按需从 1F 仓库补。南楼梯间靠更衣那段墙同 28栋2F 拆掉，待消防设计单位确认。",
    ],
    "28栋2F": [
        "动线：人从南楼梯出来就进更衣风淋（南头角落，对着楼梯门）→ 面膜组装（无尘）→ 产线出来进东南角老化房 → 北墙传递窗 → 包装车间（18 m 柱线以东，2 条包装线由南往北）→ 东北角电梯厅门 → 货梯下楼。",
        "11-04：包装车间挪到 18 m 柱线以东，老化房约 150 m² 放东南角（原东西向 3 条线那块），电晕房挪到西南角；主通道沿 9 m 柱线贯通南北，原纸箱、待检、合格删掉并进主通道；原预留区改成 2 条南北向线（各 14 m），西带 4 条长线，共 6 条。",
        "包装车间按医疗器械规定砌隔墙，只从电梯厅东北角的门进出；包装车间① 合计约 287 m²（需求 350），包材 56（需求 80）、半成品暂放 16（需求 60），包材不够的按需从 1F 仓库补。合格待入库按 11-04 删掉；成品待检 / FQC 检验区 11-16 加在包装线北头出口。",
        "去掉的：镭雕房、超声房、电池分容房、预留自动化产线区、纸箱 / 待检 / 合格三块。返工、洁具在车间里，不单独标出（11-04）；不合格品区 11-16 按品质反馈标出。",
    ],
    "28栋3F": [
        "11-03：试产车间在北头货梯旁，预留区并进来，约 347 m²（含对面物料暂放区，需求 200），以后可加线；电梯厅门正对货梯。老化房、生产辅料房删掉了（老化房改放 28栋2F）。",
        "办公区、前台靠南楼梯，进出办公、培训不用穿过试产区（3F 连廊 11-04 去掉，原连廊过道并进 PMC / 大货采购办公室）。共用办公区约 247 m²（含两间会议室、人资 5 卡位），按约 55 人算每人约 4 m²；11-04：朝走廊不砌墙，整段敞开。",
        "验货房在东北角货梯旁，门开在电梯厅。实验室办公室不隔断；11-09：实验室和物料样品室再对调，物料样品室紧挨试产车间，实验室挨着办公区。西带从南往北：前台、大货 / 人资资料室（合一间，紧挨前台）、培训室、文控 / 法规 / 样品室（四间合一，约 120 m²）、试产物料暂放区。",
        "东带从南往北：共用办公区、实验室、物料样品室（一间）、试产车间（2 条线）。",
    ],
}


NOTES_EN = {
    "26栋2F": [
        "11-03: cutting / embroidery and sewing merged into one workshop at the south end; the former gowning and break rooms by the lobby were opened up as a 150 m² automation reserve (the whole NW corner).",
        "11-03, partitions removed: the west side of the corridor is open along its whole length (cutting west band, material staging and the WIP store have no walls or mesh), and the material airlock and cleaning-tool room in the NE corner have no walls; the east-band part of cutting stays enclosed, with local exhaust at the laser cutter.",
        "11-04: the assembly workshop is not a cleanroom, so its partitions and the gowning / air shower room were removed; it is open to the corridor and lobby and staff walk straight in (ESD check at the entrance). Materials: freight lift → material staging in the west band → workshop. No staff break room.",
        "Assembly is about 539 m² (need 800, incl. the whole west-band stretch with the 4 lines and the exhaust and magnetizing rooms; on 11-09 an equipment & fixture room of about 99 m² was also taken along the east wall): cutting / embroidery + sewing take about 430 m² of the east band (11-04) and 150 m² is reserved, leaving 1 east-west line in the east band (operators on both sides) plus 4 in the west band; materials at the south end of the cutting west band (11-04).",
    ],
    "26栋3F": [
        "11-04: 'Bldg 26 3F should have the same layout as Bldg 28 2F' — plastic / overmold assembly (cleanroom) takes the west band, the former corridor and the area west of the 18 m column line, with 4 long lines in the west band and 2 north-south lines in the middle (14 m each) and a full-length main aisle along the 9 m column line; 6 lines in all.",
        "Flow: south stair → gowning (air shower out through the north wall, escape door at the east end) → assembly → burn-in room in the SE corner → north-wall pass boxes → Packaging ② (east of the 18 m column line, partitioned, 2 pack lines south to north) → NE lobby door → down by lift.",
        "The SE corner (about 150 m²) is a burn-in room, as on Bldg 28 2F (11-04); PE tooling, production fixtures and the production WIP store are no longer on this floor (moving packaging north to bring tooling back would have left packaging at about 209 m², too far below need, so it was kept as is); the glue-brushing room is in the SW corner (where the corona room is). The NE corner holds packaging materials (the 3F bridge was dropped on 11-04); materials come up by lift and enter assembly through the lobby and the NW material door.",
        "Dropped: released FG, carton staging and the 200 m² automation reserve (as on Bldg 28 2F); FG awaiting FQC came back on 11-16 at the pack-line exits (FG hold / FQC area). Packaging ② is about 287 m² (need 350), packaging materials about 56 (need 80), topped up from the 1F warehouse as needed. The south stair enclosure wall by gowning is removed as on Bldg 28 2F, pending the fire designer's confirmation.",
    ],
    "28栋2F": [
        "Flow: staff step out of the south stair straight into the gowning room and air shower (SW corner, facing the stair door) → mask assembly (cleanroom) → the lines feed the SE burn-in room → north-wall pass boxes → packaging (east of the 18 m column line, 2 pack lines south to north) → NE lobby door → down by lift.",
        "11-04: packaging moved east of the 18 m column line, the burn-in room (about 150 m²) to the SE corner (where the 3 east-west lines were), the corona room to the SW corner; a main aisle runs the full length along the 9 m column line, with the former carton, FQC and released-goods areas deleted and merged in; the former reserve became 2 north-south lines (14 m each), plus 4 long lines in the west band, 6 in all.",
        "Packaging is partitioned per medical-device rules and entered only through the NE lobby door; Packaging ① totals about 287 m² (need 350): packaging materials 56 (need 80), pre-pack WIP 16 (need 60); materials are topped up from the 1F warehouse as needed. Released FG was deleted on 11-04; an FG hold / FQC area was added at the north exit of the pack lines on 11-16.",
        "Dropped: laser marking, ultrasonic and battery grading rooms, the automation reserve, and the carton / FQC / released-goods areas. Rework and cleaning tools are kept inside the workshop and not marked separately (11-04); nonconforming areas are marked from 11-16 after QA feedback.",
    ],
    "28栋3F": [
        "11-03: pilot production is at the north end by the freight lift and now includes the former reserve area, about 347 m² (including the material staging opposite, need 200), with room for more lines; its lobby door faces the lift. The burn-in and production consumables rooms were dropped here (burn-in moved to Bldg 28 2F).",
        "Offices and reception by the south stair, so staff reach the offices and training without passing pilot production (the 3F bridge was dropped on 11-04; its passage became part of the PMC / purchasing office). The shared office is about 247 m² (incl. two meeting rooms and 5 HR desks), about 4 m² per person for about 55 people; 11-04: it has no wall toward the corridor and is open along its length.",
        "Customer inspection is in the NE corner by the lift, with its door on the lobby. The lab office is not partitioned; 11-09: the laboratory and the material sample room swapped again, so the sample room is next to pilot production and the laboratory is next to the offices. West band, south to north: reception, purchasing / HR archive (one room, next to reception), training, document control / regulatory / samples (four rooms in one, about 120 m²), pilot material staging.",
        "East band, south to north: shared office, laboratory, material sample room (one room), pilot production (2 lines).",
    ],
}
NOTES["28栋2F"].append("11-04：更衣的风淋改开在北墙，出来直接进车间；北墙东头开逃生门（只出不进，火警时经更衣下南楼梯）；靠楼梯那排更衣柜拆掉，柜子靠东墙。")
NOTES_EN["28栋2F"].append("11-04: the gowning room's air shower now opens in its north wall straight into the workshop; an exit-only escape door at the east end of that wall (in a fire, out through gowning to the south stair); the locker row by the stair removed, lockers on the east wall.")
NOTES["28栋2F"].append("11-04：南楼梯间靠更衣那段墙拆掉，楼梯直接通更衣间。注意：疏散楼梯按 GB 50016 第 3.7.6 条，丙类多层厂房一般要做封闭楼梯间，拆之前要消防设计单位确认。")
NOTES_EN["28栋2F"].append("11-04: the south stair enclosure wall next to the gowning room removed, so the stair opens straight into gowning. Note: under GB 50016 clause 3.7.6, escape stairs in multi-storey Class C factories normally need an enclosed stairwell; confirm with the fire designer before demolition.")
NOTES["26栋2F"].append("11-04：西带两排、南北两段改成 4 条产线（西带只有 6.8 m 宽，台面 0.8 m、背靠背过道约 0.8 m，比 4.1 m 线距紧）；布料暂放并进西南角物料区，花样机挪进裁切车间北边；原物料暂放区、半成品暂放仓不要了（11-04）。")
NOTES_EN["26栋2F"].append("11-04: the west band's two rows in a north and a south section became 4 lines (the band is only 6.8 m wide, so 0.8 m benches with about 0.8 m back-to-back aisles, tighter than the 4.1 m pitch); fabric staging merged into the SW material area, the pattern sewing machines moved into the north of the cutting room; the former material staging and WIP store were dropped (11-04).")
for _k in ("26栋2F", "26栋3F", "28栋2F", "28栋3F"):
    NOTES[_k].append("11-16（品质反馈「生产车间需有不合格品区的划分」）：每个车间都标出不合格品区（地面红线划区、挂标识，不砌墙；要上锁再加围网），代替 11-04「不合格品隔离不单独标出」；返工 / 维修区、洁具区仍按作业指导书在车间里划位置。")
    NOTES_EN[_k].append("11-16 (QA feedback: production workshops need a defined nonconforming area): every workshop now has a marked nonconforming area (red floor lines and signs, no walls; mesh fencing can be added if it must be locked), replacing the 11-04 rule of not marking NC holding; rework / repair and cleaning tools are still placed inside the workshop per the work instructions.")
for _k in ("26栋2F", "26栋3F", "28栋2F", "28栋3F"):
    NOTES[_k].append("11-05：物料走的门和过道按电动搬运车（地牛）通过：净宽 ≥ 2.0 m、门高 ≥ 2.2 m（物料门、车间门、老化房、小房间、仓储门都已放到 2.0 m 以上）；更衣、逃生门、办公室等人员门和产线之间的作业过道不变。")
    NOTES_EN[_k].append("11-05: doors and aisles used by materials are sized for electric pallet trucks: clear width ≥ 2.0 m and door height ≥ 2.2 m (material doors, workshop doors, burn-in rooms, small process rooms and store doors are all 2.0 m or more); personnel doors (gowning, escape, offices) and the operator aisles between lines are unchanged.")
for _k in ("26栋2F", "26栋3F", "28栋2F", "28栋3F"):
    NOTES[_k].append("11-05：恢复料箱垂直输送机（打穿楼板，每栋一台，三层同一位置）：1F 备料装箱 → 井道上楼 → 南面出箱口，楼上机器人接箱送线头；大件、补料仍坐货梯。楼板开洞要结构核算、消防封堵，尺寸待厂家。")
    NOTES_EN[_k].append("11-05: the vertical tote conveyor is back (through the floor slabs, one per building, same spot on every floor): kits are boxed on 1F, rise in the shaft and come out at the south outlet, where a robot takes each tote to the line heads; bulky items and top-ups still use the freight lift. The slab opening needs a structural check and fire stopping; size to be confirmed by the supplier.")
NOTES["28栋2F"].append("11-17：28栋 垂直输送机只到 2F，3F 不设出箱口、不开楼板洞（3F 试产、实验用量小，走货梯）。包装车间每条包装台北头接一台封箱机，FQC 区北边划码垛 / 缠膜区（码垛位 2 个，人工码托、配升降台；缠膜机 1 台）：整批进 1F 托盘货架的码托坐货梯下楼，零散小件装推车下楼进机器人货架，不码托。")
NOTES_EN["28栋2F"].append("17 Nov: the Bldg 28 vertical conveyor now stops at 2F only; 3F gets no outlet and no slab opening (pilot runs and the lab use little and go by freight lift). A carton sealer at the north end of each packing bench and a palletizing / wrapping area north of the FQC zone (2 positions, manual with lift tables; 1 stretch wrapper): whole lots for the 1F pallet racking are palletized and go down by freight lift; loose small cartons go down on trolleys into the robotic racking without palletizing.")
NOTES["28栋3F"].append("11-17：28栋 垂直输送机只到 2F，3F 不设出箱口、不开楼板洞；试产、实验用料坐货梯。")
NOTES_EN["28栋3F"].append("17 Nov: the Bldg 28 vertical conveyor stops at 2F; there is no outlet or slab opening on 3F, and pilot-run and lab material comes up by freight lift.")
NOTES["26栋3F"].append("11-17：包装车间2 每条包装台北头接一台封箱机，FQC 区北边划码垛 / 缠膜区（码垛位 2 个、缠膜机 1 台）：成品码托缠膜后坐货梯下 1F，经 1F 室内连廊去 28栋 成品仓（11-19 改走连廊）。")
NOTES_EN["26栋3F"].append("17 Nov: a carton sealer at the north end of each packing bench and a palletizing / stretch-wrapping area north of the FQC zone in packaging room 2 (2 positions, 1 stretch wrapper): finished goods are palletized and wrapped, then go down by freight lift and through the 1F indoor link to the Bldg 28 FG room (indoor route since 19 Nov).")
for _k in ("28栋2F", "26栋3F"):
    NOTES[_k].append("11-06：主通道 4.0 → 2.0 m（地牛单向通行够用，会车在两头和横过道），物料门挪到 x 9.25–11.65 正对主通道；包装车间、老化房西墙仍在 18 m 柱线上（往里收、靠柱子），省出来的地方再开两条线：中间改两列各南北两段共 4 条，主通道东边到柱子只有 6.5 m，所以这两列用 0.8 m 台面（同 26栋2F 西带），背靠背约 1.3 m。包装约 287 m²（需求 350）、老化房约 150 m²（需求 200）。")
    NOTES_EN[_k].append("11-06: the main aisle narrowed from 4.0 to 2.0 m (one-way pallet-truck traffic, passing at the ends and cross aisles) and the material door moved to x 9.25–11.65, facing it; the packaging and burn-in room west walls stay on the 18 m column line (pulled back to the columns), and the space gained holds two more lines: the middle now has two columns of lines, north and south, 4 in all; with only 6.5 m between the main aisle and the columns these use 0.8 m benches (as in Bldg 26 2F's west band), about 1.3 m back to back. Packaging is about 287 m² (need 350) and burn-in about 150 m² (need 200).")
for _k in ("28栋2F", "26栋3F"):
    NOTES[_k].append("11-04：物料门改开在电梯厅南墙、正对货梯，进门就是主通道（西北原物料门封掉）；中间南段线往北挪 2.5 m，老化房的门挪到西墙南头，线不挡老化房进出料；西带北段两条线缩短 2.2 m，给物料入口区留出摆放、进出的空间；西南角小房间的门开在两条线中间的过道上；所有门口两侧 1.5 m 不放东西。")
    NOTES_EN[_k].append("11-04: the material door now opens from the lobby south wall facing the lift, straight onto the main aisle (the old NW material door is walled up); the southern middle line moved 2.5 m north and the burn-in room doors moved to the south end of its west wall so the line does not block it; the two northern west-band lines were shortened by 2.2 m to free space at the material entry area; the SW small room's door opens onto the aisle between two lines; nothing is placed within 1.5 m of any door.")
NOTES["26栋2F"].append("11-05：裁切北墙和预留区之间那条东西向线加长到 14 m（约 3 × 14 m），东边南北向长线南头缩到 ly 29 让开，约 13 m。")
NOTES_EN["26栋2F"].append("11-05: the east-west line between the cutting room's north wall and the reserve was lengthened to 14 m (about 3 × 14 m); the north-south line to its east now starts at ly 29 to make room, about 13 m long.")
NOTES["28栋3F"].append("11-04：试产车间靠走廊那道隔断拆掉，对走廊敞开；实验室办公室删掉；人资卡位去掉，办公区东头排 4 排办公位；PMC 办公室和连廊过道之间的隔墙拆掉；培训室和大货 / 人资资料室对调（培训室紧挨前台）；物料样品室中间隔墙拆掉，合成一间。")
# 英文和中文要按同一顺序追加：并列版按序号一段中文配一段英文（原来这条排在 11-05 那条后面，并列版里配错了段，11-10 挪上来）
NOTES_EN["28栋3F"].append("11-04: the pilot production partition along the corridor removed (open to the corridor); the lab office deleted; the HR desks dropped and the east end of the office laid out as 4 rows of desks; the wall between the PMC office and the bridge passage removed (later the bridge itself was dropped and the passage merged into the office); the training room and the bulk / HR records room swapped (training next to reception); the material sample room's middle partition removed, now one room.")
NOTES["26栋2F"].append("11-04：产线两面坐人，按台面 1.2 m、线距约 4.1 m 重排；裁切 / 绣花车间往北扩到 ly 24.4（东带约 430 m²，排废房并进去），组装车间剩 2 条线。")
NOTES_EN["26栋2F"].append("11-04: operators sit on both sides of the lines, so they were re-spaced to 1.2 m benches at about 4.1 m pitch; the cutting / embroidery workshop was enlarged north to ly 24.4 (about 430 m² in the east band, exhaust room included), leaving 2 assembly lines.")
NOTES["26栋2F"].append("11-09（截图）：排废房从裁切车间东墙边挪到西带北头（西北楼梯南边、垂直输送机西边，约 15 m²，门朝东），西带北段两条线北头缩到 ly 41.4；东墙边划一条 4 m 进深：南头紧挨裁切车间北墙是充磁房 20 m²，往北连到东北角（原充磁房）是设备 / 治具房约 99 m²（PE 工装治具，需求 100）；原东边那条南北向线在框里，去掉；东西向线北移 0.8 m、东头缩到 lx 22（约 12 m，原 14 m），南边离裁切北墙约 2.1 m，留给充磁房的门；预留区仍约 149 m²，东边离设备 / 治具房 2.0 m。这两处空地不用单独画通道（「这两个通道是多余的」）。西带裁切 / 组装分界从 ly 17.9 挪到 10.4：4 条线所在整段都算组装车间，裁切在西带只剩南头物料暂放（「这两个都是组装车间」；原来 10.4–17.9 那段约 51 m² 记在裁切名下）。")
NOTES_EN["26栋2F"].append("11-09 (screenshot): the exhaust room moved from the cutting room's east wall to the north end of the west band (south of the NW stair, west of the vertical conveyor, about 15 m², door facing east), and the two northern west-band lines now end at ly 41.4; a 4 m deep strip along the east wall holds the magnetizing room (20 m²) right north of the cutting room and, running on into the NE corner (the former magnetizing room), an equipment & fixture room of about 99 m² (PE tooling, need 100); the north-south line inside that strip was removed; the east-west line moved 0.8 m north and now ends at lx 22 (about 12 m, was 14 m), leaving about 2.1 m to the cutting room's north wall for the magnetizing room door; the reserve is still about 149 m², 2.0 m from the equipment & fixture room. These two strips need not be drawn as aisles ('these two aisles are redundant'). The cutting / assembly boundary in the west band moved from ly 17.9 to 10.4: the whole stretch with the 4 lines is assembly, and cutting keeps only the material staging at the south end of the west band ('both of these are the assembly workshop'; the 10.4–17.9 strip, about 51 m², had been booked to cutting).")
NOTES["28栋3F"].append("11-05：试产车间北边（对电梯厅、验货房）不要隔断；物料样品室、生产 / 计划会议室、培训室 / 活动室、试产物料暂放区改玻璃隔断，培训室只留一扇门。（11-10 改：验货房一侧补玻璃隔断，试产物料暂放区不做隔断，见下一条。）")
NOTES_EN["28栋3F"].append("11-05: no partition on the north side of pilot production (toward the lobby and the inspection room); the material sample room, production / planning meeting room, training / activity room and pilot material staging have glass partitions, and the training room keeps a single door. (Changed 11-10: the inspection-room side now has a glass partition and pilot material staging has no partition; see the next note.)")
NOTES["28栋3F"].append("11-10：能用玻璃的房间用玻璃隔断配玻璃门，有隐私需要的用实体墙配实体门。玻璃：实验室、接待会议室、验货房（这三间新改，验货房朝试产车间那面补上玻璃隔断）、生产 / 计划会议室、培训室 / 活动室、物料样品室；实体墙：大货 / 人资资料室（人事档案）、文控 / 法规 / 样品室（受控文件、注册资料），这两间和玻璃房间共用的墙也是实墙。试产物料暂放区不做隔断，地上划区域线。办公区、试产车间、前台仍然敞开。图上门洞里的细线：青色是玻璃门，棕色是实体门。")
NOTES_EN["28栋3F"].append("11-10: rooms that can be glazed have glass partitions with glass doors; rooms that need privacy have solid walls with solid doors. Glass: laboratory, visitor meeting room and customer inspection room (these three are new; the inspection room's side toward pilot production is now a glass partition), production / planning meeting, training / activity room, material sample room. Solid: purchasing / HR archive (personnel files) and document control / regulatory / samples (controlled documents, registration files); the walls these two share with a glazed room are solid too. Pilot material staging has no partition, only a floor-marked zone. The open office, pilot production and reception stay open. Thin line in a door gap: teal = glass door, brown = solid door.")

def mini(d, img, ox, oy, sc, rooms, title, cores=None):
    """总览用小平面：rooms = [(名称, 部门, rects)]，北朝上。"""
    Xm = lambda lx: ox + lx * sc
    Ym = lambda ly: oy + (50 - ly) * sc
    d.rectangle((Xm(0), Ym(50), Xm(27), Ym(0)), fill=(246, 246, 244))
    for nm, dept, rects in rooms:
        for q in rects:
            d.rectangle((Xm(q[0]), Ym(q[3]), Xm(q[2]), Ym(q[1])), fill=DEPT.get(dept, DEPT["公共"]), outline=(90, 94, 100))
    for q in (cores if cores is not None else [c["rects"][0] for c in FU.CORES]):
        d.rectangle((Xm(q[0]), Ym(q[3]), Xm(q[2]), Ym(q[1])), fill=(200, 202, 204), outline=(90, 94, 100))
    d.rectangle((Xm(0), Ym(50), Xm(27), Ym(0)), outline=INK, width=3)
    d.text((Xm(13.5), Ym(50) - 10), title, font=F(22, True), fill=INK, anchor="mb")
    # 大房间名
    for nm, dept, rects in rooms:
        q = biggest(rects)
        if (q[2] - q[0]) * (q[3] - q[1]) * sc * sc < 2600:
            continue
        cx, cy = (Xm(q[0]) + Xm(q[2])) / 2, (Ym(q[1]) + Ym(q[3])) / 2
        w, h = (q[2] - q[0]) * sc, (q[3] - q[1]) * sc
        f = F(14, True)
        if "\n" in nm:                                  # 并列版：中文一行、英文小一号一行；英文放不下就只写中文
            zh, en = nm.split("\n", 1)
            if d.textlength(zh, font=f) <= w - 4 and d.textlength(en, font=F(11)) <= w - 4 and h >= 34:
                d.text((cx, cy - 1), zh, font=f, fill=INK, anchor="mb")
                d.text((cx, cy + 2), en, font=F(11), fill=(50, 54, 60), anchor="mt")
                continue
            nm = zh
        if d.textlength(nm, font=f) <= w - 4:
            d.text((cx, cy), nm, font=f, fill=INK, anchor="mm")
        elif d.textlength(nm, font=F(13, True)) <= h - 4:
            vtext(img, (cx, cy), nm, F(13, True), INK)


def overview(data):
    sc = 13
    W, H = 2200, 2650
    img = Image.new("RGBA", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 150), fill=(31, 35, 41))
    head(d, "凯颜集团 · 稔田厂区　各楼层分配总览（10-29 全部需求）", "Kaiyan Group · Rentian site   Floor allocation (all 10-29 survey items)",
         "26栋 = 靠 G107 大门那栋（模型 1栋），28栋 = 北边那栋（模型 2栋）；结构按 1幢消防图；颜色 = 部门",
         "Bldg 26 = the building by the G107 gate, Bldg 28 = the north building; structure per the Building 1 fire plan; colour = department",
         ten=34, sen=20)
    # 1F：26栋注塑（layout_26.fire），28栋仓库（仓储系统 ROOMS28）。
    # 台数、箱位、各区面积、机器人区外框都从 _wms_layout_data.py 取（11-10：原来写死 20 台、2,816 箱位、检验 16，1F 改了几轮都没跟着改）
    NS = {"json": json}
    exec(open(os.path.join(ROOT, "模型", "_wms_layout_data.py"), encoding="utf-8").read(), NS)
    WMS = NS["WMS"]
    LISTS["28栋1F"], LISTS_EN["28栋1F"] = lists_28_1f(WMS)
    # 11-23 26栋1F 三行字按布局数据写（台数、各排台数、连廊输送线），原来写死的 16 台留在 26栋1F_OLD 里，第二行（东墙边、物流通道、办公室）照用
    _c = WMS["cells"]
    _st = lambda k: sum(1 for c in _c if c.get("status") == k)
    _ne, _nm, _nf = sum(1 for c in _c if c["id"].startswith("A")), sum(1 for c in _c if c["id"].startswith("B")), _st("未来增量")
    _conv = bool(WMS.get("LINK_CONV"))
    LISTS["26栋1F"] = ["科孚注塑车间 %d 台两排（现有 %d、新增 %d%s；东排 %d、中排 %d，机身到机身约 2.0–2.2 m）" % (len(_c), _st("现有"), _st("新增"), "、未来增量 %d 按 180T 留位" % _nf if _nf else "", _ne, _nm),
                       LISTS["26栋1F_OLD"][1],
                       ("AMR %d 台只在本层跑：北头对接台接连廊双层输送线去 28栋，充电位在东南角" % WMS.get("AMR_COUNT", 0)) if _conv else LISTS["26栋1F_OLD"][2]]
    LISTS_EN["26栋1F"] = ["Kefu injection molding, %d machines in two rows (%d existing, %d new%s; %d east, %d middle, about 2.0–2.2 m between machine bodies)" % (len(_c), _st("现有"), _st("新增"), ", %d future machines with space reserved as 180 t" % _nf if _nf else "", _ne, _nm),
                          LISTS_EN["26栋1F_OLD"][1],
                          ("%d AMRs run only on this floor: docking point to the two-level link conveyor to Bldg 28 at the north end, charging bays in the SE corner" % WMS.get("AMR_COUNT", 0)) if _conv else LISTS_EN["26栋1F_OLD"][2]]
    for _k, _fl in FU.FLOORS.items():                    # 按实测还原的层：右边三行用这一层自己的
        if _fl.get("source") == "cad":
            _rows = _fl.get("list_rows", [])
            LISTS[_k] = ["、".join("%s %d" % (n, a) for n, a in r) for r in _rows if r] + ["按装修公司实测布置图还原（11-17）"]
            LISTS_EN[_k] = [", ".join("%s %d" % (E(n), a) for n, a in r) for r in _rows if r] + ["Reproduced from the contractor's surveyed layout (17 Nov)"]
    n_imm = len(WMS["cells"])
    fire = LY.fire()
    r26 = [(TN("注塑车间（%d 台）" % n_imm, "Injection molding (%d machines)" % n_imm), "注塑部", [[0.2, 3.8, 26.8, 46.2]])]
    for r in fire["rooms"]:
        u0, v0, u1, v1 = r["rect"]
        lx0, lx1, ly0, ly1 = LY.FV0 - v1, LY.FV0 - v0, LY.FU0 - u1, LY.FU0 - u0
        if r["kind"] == "core" and "楼梯" in r["name"]:
            continue
        r26.append((MN(r["name"].split("（")[0]), "注塑部", [[lx0, ly0, lx1, ly1]]))
    for z in fire["zones"]:                         # 11-16 不合格品区（品质反馈）
        if z["kind"] == "nc":
            u0, v0, u1, v1 = z["rect"]
            r26.append((MN(z["name"]), "品质部", [[LY.FV0 - v1, LY.FU0 - u1, LY.FV0 - v0, LY.FU0 - u0]]))
    r28 = [(TN("智能仓储（机器人区）", "Automated storage (robot zone)"), "仓库", [robot_zone(WMS)])]
    for r in WMS["ROOMS28"]:
        if r["kind"] == "core" or r["name"].startswith("走廊") or r["name"] in ("楼梯口通道", "人行通道", "主通道", "通道", "AMR 通道"):
            continue
        r28.append((MN(r["name"]), "仓库", r["rects"]))
    cols = {"26栋": 300, "28栋": 1240}
    rows = {"3F": 250, "2F": 1020, "1F": 1790}
    for b, ox in cols.items():
        bz, be = b + ("（靠大门，消防图那栋）" if b == "26栋" else "（北边）"), E(b) + (" (by the gate, fire-plan building)" if b == "26栋" else " (north)")
        if LANG == "bi":
            d.text((ox + 13.5 * sc, 190), bz, font=F(26, True), fill=INK, anchor="mm")
            d.text((ox + 13.5 * sc, 222), be, font=F(18, True), fill=GREY, anchor="mm")
        else:
            d.text((ox + 13.5 * sc, 205), be if LANG == "en" else bz, font=F(28 if LANG == "zh" else 24, True), fill=INK, anchor="mm")
        for fl, oy in rows.items():
            key = b + fl
            if fl == "1F":
                rooms = r26 if b == "26栋" else r28
                title = T("%s 1F · %s" % (b, "注塑" if b == "26栋" else "仓库（智能仓储）"),
                          "%s 1F · %s" % (E(b), "Injection molding" if b == "26栋" else "Warehouse (automated)"))
                mini(d, img, ox, oy + 30, sc, rooms, title, cores=[[0.2, 46.2, 13.8, 49.8], [0.2, 0.2, 9.2, 3.8]])
            else:
                rooms = [(MN(r["name"]), r["dept"], r["rects"]) for r in FU.FLOORS[key]["rooms"] if not r.get("parent")]
                kids = [(MN(r["name"]), r["dept"], r["rects"]) for r in FU.FLOORS[key]["rooms"] if r.get("parent")]
                mini(d, img, ox, oy + 30, sc, rooms + kids, T("%s %s" % (b, fl), "%s %s" % (E(b), fl)),
                     cores=[c["rects"][0] for c in FU.fl_cores(FU.FLOORS[key])])
            d = ImageDraw.Draw(img)
            # 右边写本层内容
            tx = ox + 27 * sc + 30
            items = (LISTS_EN if LANG == "en" else LISTS)[key]
            yy = oy + 60
            for i_, t in enumerate(items):
                for ln in wrap(d, t, F(17), 330):
                    d.text((tx, yy), ln, font=F(17), fill=INK)
                    yy += 25
                if LANG == "bi":
                    for ln in wrap_words(d, LISTS_EN[key][i_], F(14), 330):
                        d.text((tx, yy), ln, font=F(14), fill=GREY)
                        yy += 20
                yy += 8
    yo = 1790 + 30 + 50 * sc + 30
    if LANG == "bi":
        d.text((300, yo - 6), OUTDOOR[0], font=F(17), fill=INK)
        d.text((300, yo + 20), OUTDOOR[1], font=F(14), fill=GREY)
    else:
        d.text((300, yo), OUTDOOR[1] if LANG == "en" else OUTDOOR[0], font=F(18 if LANG == "zh" else 15), fill=INK)
    x = 300 if LANG != "bi" else 60                    # 并列版图例长，从左边起
    for k, c in DEPT.items():
        if k == "公共":
            continue
        d.rectangle((x, H - 70, x + 30, H - 48), fill=c, outline=INK)
        d.text((x + 38, H - 59), N(k), font=F(18), fill=INK, anchor="lm")
        x += 160 if LANG == "zh" else 38 + d.textlength(N(k), font=F(18)) + 30
    return img


OUTDOOR = ("屋面和室外：26栋楼顶 空压机、水塔独立房间；28栋外围 危废品集中箱、垃圾周转车；门卫室旁 宿管间、司机休息室、面试间；"
           "26栋后面现有的棚 后勤仓库 / 保洁工具间、清洁空间。",
           "Roof and outdoors: Bldg 26 roof – compressor and cooling-tower room; outside Bldg 28 – hazardous waste bins, waste carts; "
           "by the guardhouse – dorm manager, drivers' rest, interview; shed behind Bldg 26 – facilities store, cleaning space.")


def MN(s):
    """总览小平面的房间名：并列版中英两行（中间 \n）。"""
    return "%s\n%s" % (s, E(s)) if LANG == "bi" else N(s)


def TN(zh, en):
    return "%s\n%s" % (zh, en) if LANG == "bi" else T(zh, en)


LISTS = {
    "26栋1F_OLD": ["科孚注塑车间 16 台两排（现有 11、新增 5；东排 8、中排 8，台间通道约 1.5–3.9 m；11-18 按实测图，11-21 整体西移 5.1 m）", "东墙边从北到南：模仓（开放式，放模具架）、模具保养维修、原料 / 中央供料区 80 ㎡，旁边 2 m 东侧通道；物流通道贴西墙；南端西南楼梯和电房之间、北端东边一跨各一间办公室（11-21）", "AMR 经北墙连廊到 28栋"],
    "28栋1F": [],                                      # overview() 里由 lists_28_1f() 按仓储系统数据填，不要写死
    "26栋2F": ["治疗垫 / 控制盒组装（普通车间，含预留自动化 150），东带 1 条线、西带 4 条", "裁切 / 绣花 + 车缝约 475（东带 430 + 西南角物料 45，合成一个车间）", "东墙边设备 / 治具房约 99、充磁房 20；排废房挪西北角（11-09）"],
    "26栋3F": ["塑胶包胶组装（无尘，6 条线，同 28栋2F 布局）", "包装车间② 约 287（18 m 柱线以东，砌隔墙）", "东南角老化房约 150（同 28栋2F）"],
    "28栋2F": ["面膜组装（无尘，6 条线，主通道贯通）", "老化房约 150（无尘车间东南角，需求 200）", "包装车间① 约 287（18 m 柱线以东，砌隔墙，含包材）"],
    "28栋3F": ["试产 347（北头货梯旁，含原预留区、物料暂放区）", "品质：实验室 121（挨着办公区）、验货 56（货梯旁）、文控 / 法规 / 样品室 120", "南头：共用办公区 247（含 2 间会议室）、前台、大货 / 人资资料室 40、培训 60"],
}


LISTS_EN = {
    "26栋1F_OLD": ["Kefu injection molding, 16 machines in two rows (11 existing, 5 new; 8 east, 8 middle, walkways about 1.5–3.9 m; as-built drawing, 11-18, shifted 5.1 m west on 11-21)", "Along the east wall from north to south: open mold store (mold racks), mold maintenance, raw material & central feeding area 80 m², next to a 2 m east aisle; logistics aisle along the west wall; one office between the SW stair and the electrical room at the south end and one in the east bay at the north end (11-21)",
               "AMRs to Bldg 28 via the north-wall bridge"],
    "28栋1F": [],                                      # 同上，lists_28_1f() 填
    "26栋2F": ["Therapy pad / control box assembly (ordinary workshop, incl. 150 automation reserve), 1 line in the east band and 4 in the west band", "Cutting / embroidery + sewing about 475 (430 in the east band + 45 of materials in the SW corner, one workshop)", "Equipment & fixture room about 99 and magnetizing room 20 on the east wall; exhaust room moved to the NW corner (11-09)"],
    "26栋3F": ["Plastic & overmold assembly (cleanroom, 6 lines, same layout as Bldg 28 2F)", "Packaging ② about 287 (east of the 18 m column line, partitioned)", "SE corner: burn-in room about 150 (as on Bldg 28 2F)"],
    "28栋2F": ["Facial mask assembly (cleanroom, 6 lines, full-length main aisle)", "Burn-in room about 150 (cleanroom SE corner, need 200)", "Packaging ① about 287 (east of the 18 m column line, partitioned; incl. materials)"],
    "28栋3F": ["Pilot production 347 (north end, by the lift, incl. the former reserve and material staging)", "Quality: laboratory 121 (next to the offices), customer inspection 56 (by the lift), document control / regulatory / samples 120",
               "South end: shared office 247 (incl. 2 meeting rooms), reception, purchasing / HR archive 40, training 60"],
}

# 28栋1F 总览右边三行字里各区的简称（中文、英文、第几行）：2 = 存放的区，3 = 作业的区。名单外的隔间 / 敞开区用全名排在第 2 行
SHORT_28_1F = {
    "成品仓": ("成品仓", "finished goods", 2), "包材仓": ("包材仓", "packaging store", 2), "包材拣选区": ("包材拣选", "packaging pick area", 2),
    "电池仓": ("电池仓", "battery", 2), "化学品间": ("化学品", "chemicals", 2), "电子仓": ("电子仓", "electronics", 2), "电子仓防静电房": ("电子仓防静电房", "electronics ESD room", 2), "半成品仓": ("半成品仓", "WIP store", 2),
    "退货区": ("退货", "returns", 2), "不合格品区": ("不合格品", "nonconforming", 2),
    "收货区": ("收货", "receiving", 3), "检验区": ("检验", "inspection", 3), "备料 / 发料区": ("备料", "kitting", 3), "齐套区": ("齐套", "kitting", 3), "备料区": ("备料", "kitting", 3), "叉车通道": ("叉车", "forklift", 3),
    "工作站操作区": ("工作站兼办公", "workstations / office", 3), "出货待发区": ("出货待发", "dispatch staging", 3),
}
SKIP_28_1F = ("洗手间", "AMR 排队充电 / 入库输送线", "入库输送线 / 连廊输送线接入")              # 不写进三行字：洗手间、机器人区里的输送线


def lists_28_1f(W):
    """28栋1F 总览右边的三行字（中文、英文），箱位数和各区面积按仓储系统数据（_wms_layout_data.py）现算。"""
    rows = {2: [], 3: []}
    for r in W["ROOMS28"]:
        if r["kind"] not in ("open", "wall") or r["name"] in SKIP_28_1F:
            continue
        a = r.get("area")
        if a is None:
            a = sum((q[2] - q[0]) * (q[3] - q[1]) for q in r["rects"])
        zh, en, row = SHORT_28_1F.get(r["name"]) or (r["name"], E(r["name"]), 2)
        order = list(SHORT_28_1F).index(r["name"]) if r["name"] in SHORT_28_1F else len(SHORT_28_1F)
        rows[row].append((order, zh, en, int(round(a))))
    ch = W.get("CHEM28") or {}
    if ch.get("outdoor"):                          # 11-19g 化学品仓在楼外东南角小房，不在 ROOMS28 里，照样列进「存放」那一行
        q = ch["rect"]
        rows[2].append((list(SHORT_28_1F).index("化学品间"), "化学品仓（楼外）", "chemical store (outbuilding)", int(round((q[2] - q[0]) * (q[3] - q[1])))))
    cap = lambda s: s[:1].upper() + s[1:]
    zh = ["智能仓储 %s 箱位（代替塑胶仓 800）" % format(W["SLOT_COUNT"], ",")]
    en = ["Automated storage, %s tote slots (replaces the 800 m² plastics store)" % format(W["SLOT_COUNT"], ",")]
    for row in (2, 3):
        if rows[row]:
            rows[row].sort(key=lambda t: t[0])          # 按 SHORT_28_1F 里的顺序排（sort 稳定，名单外的保持原顺序排最后）
            zh.append("、".join("%s %d" % (z, a) for _, z, _e, a in rows[row]))
            en.append(cap(", ".join("%s %d" % (e, a) for _, _z, e, a in rows[row])))
    return zh, en


def robot_zone(W):
    """28栋1F 机器人区（货架、巷道、主通道、停靠位）在总览小平面上的外框 [lx0, ly0, lx1, ly1]，按货架和停靠位算。"""
    x0 = min(cx - (0.6 if "W" in sd else 0.0) for cx, sd in zip(W["RACK_CX"], W["RACK_SIDES"]))
    y0 = min(s[0] for s in W["SEGY"]) - 0.1
    docks = [w["dockLy"] for w in W["WORKSTATIONS"]] + [c["dockLy"] for c in W["CHARGERS"]] + [p["ly"] for p in W["IDLE"]]
    y1 = max([W["NY"]] + docks + [s[1] - 0.65 for s in W["SEGY"]]) + 0.65     # 无人版（11-10）北区货架比停靠位更靠北
    return [round(x0, 2), round(y0, 2), 26.8, round(y1, 2)]


def main():
    os.makedirs(OUT, exist_ok=True)
    bad = FU.check(verbose=False)
    if bad:
        raise SystemExit("布局有问题：\n" + "\n".join(bad))
    global LANG
    for LANG in ("zh", "en", "bi"):
        sfx = {"zh": "", "en": "_en", "bi": "_bi"}[LANG]
        for name, fl in FU.FLOORS.items():
            im = draw_floor(name, fl)
            p = os.path.join(OUT, "平面_%s%s.png" % (name, sfx))
            im.convert("RGB").save(p)
            print("saved", p, im.size)
        ov = overview(None)
        p = os.path.join(OUT, "楼层分配总览%s.png" % sfx)
        ov.convert("RGB").save(p)
        print("saved", p, ov.size)
    LANG = "zh"


if __name__ == "__main__":
    main()
