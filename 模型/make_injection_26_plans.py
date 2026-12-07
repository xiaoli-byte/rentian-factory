# -*- coding: utf-8 -*-
"""科孚注塑车间（26栋1F）平面对照图：上 = 按需求调查表图上标注尺寸原样排（layout_26.drawn），
下 = 按 1幢消防图排布（layout_26.fire，即三维模型、仓储系统用的布局：整栋首层、柱子、现有附房、出口）。同一比例，带尺寸链。
运行：python 模型/make_injection_26_plans.py → 效果图/26栋注塑车间/平面对照_按图原样vs消防图版.png
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout_26 as LY  # noqa: E402

ROOT = r"D:\稔田新办公楼"
OUT = os.path.join(ROOT, "效果图", "26栋注塑车间", "平面对照_按图原样vs消防图版.png")
S = 40                       # px / m
ML, MT = 150, 190            # 每张平面的左、上边距（放标题和尺寸链）
OX = 3.9                     # u = 0 左边留出消防图北端的楼梯货梯（到 u -3.6），两张图 u = 0 对齐
BU0, BU1 = LY.FU0 - 49.8, LY.FU0 - 0.2
F = lambda size, bold=False: ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc", size)
INK, GREY, RED = (30, 32, 38), (110, 114, 120), (214, 48, 49)
BRAND = {"住友": (47, 93, 168), "日精": (46, 139, 87), "震雄": (15, 138, 150), "科腾": (224, 122, 31)}
ZONE = {"visit": (206, 226, 240), "aisle": (226, 238, 230), "reserve": (250, 236, 180), "mold": (226, 220, 240),
        "exit": (232, 244, 228), "corridor": (206, 226, 240)}
ROOM_FILL = {"elec": (236, 236, 230), "blank": (245, 245, 245), "core": (222, 223, 225), "existing": (232, 232, 228)}


def vtext(img, xy, s, font, fill, rot=90):
    """竖排（旋转）文字，xy 为中心。"""
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), s, font=font)
    tmp = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((2 - l, 2 - t), s, font=font, fill=fill)
    tmp = tmp.rotate(rot, expand=True)
    img.alpha_composite(tmp, (int(xy[0] - tmp.width / 2), int(xy[1] - tmp.height / 2)))


def dashed(d, p0, p1, fill, width=2, dash=10, gap=7):
    (x0, y0), (x1, y1) = p0, p1
    n = max(abs(x1 - x0), abs(y1 - y0))
    k = 0.0
    while k < n:
        a, b = k / n, min(k + dash, n) / n
        d.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=fill, width=width)
        k += dash + gap


def X(u):
    return ML + (u + OX) * S


def dim_chain(d, img, marks, y, horizontal=True):
    """尺寸链：marks 为坐标（m，竖向时为像素）列表，按顺序标相邻段长度。"""
    f = F(15)
    for a, b in zip(marks[:-1], marks[1:]):
        if b - a < 1e-6:
            continue
        if horizontal:
            x0, x1 = X(a), X(b)
            d.line((x0, y, x1, y), fill=GREY, width=1)
            for x in (x0, x1):
                d.line((x, y - 7, x, y + 7), fill=GREY, width=1)
            t = "%g" % round(b - a, 2)
            if (x1 - x0) > 34:
                d.text(((x0 + x1) / 2, y - 4), t, font=f, fill=INK, anchor="mb")
            else:
                vtext(img, ((x0 + x1) / 2, y - 18), t, F(13), INK)
        else:
            d.line((y, a, y, b), fill=GREY, width=1)
            for yy in (a, b):
                d.line((y - 7, yy, y + 7, yy), fill=GREY, width=1)
            vtext(img, (y - 14, (a + b) / 2), "%g" % round((b - a) / S, 2), f, INK)


def plan(lay, title, sub, width_m, fire=False):
    Dl = lay["D"]
    W = int(X(width_m) + 120)
    Hh = int(MT + Dl * S + 150)
    img = Image.new("RGBA", (W, Hh), "white")
    d = ImageDraw.Draw(img)
    Y = lambda v: MT + v * S
    d.text((ML, 22), title, font=F(34, True), fill=INK)
    d.text((ML, 72), sub, font=F(20), fill=GREY)
    # 区域
    for z in lay["zones"]:
        u0, v0, u1, v1 = z["rect"]
        d.rectangle((X(u0), Y(v0), X(u1), Y(v1)), fill=ZONE[z["kind"]])
        if z["kind"] == "visit":
            for vv in (v0, v1):
                dashed(d, (X(u0), Y(vv)), (X(u1), Y(vv)), (90, 170, 60), 3)
        if z["kind"] == "exit":
            d.rectangle((X(u0), Y(v0), X(u1), Y(v1)), outline=RED, width=3)
            for k in range(1, int((u1 - u0) / 0.6)):
                d.line((X(u0 + k * 0.6), Y(v0) + 6, X(u0 + k * 0.6), Y(v1) - 6), fill=(240, 170, 170), width=2)
        if z["kind"] == "reserve":
            for k in range(int((u1 - u0 + v1 - v0) / 0.8) + 1):     # 斜线填充
                a = k * 0.8
                p0 = (X(u0 + a), Y(v0)) if a <= u1 - u0 else (X(u1), Y(v0 + a - (u1 - u0)))
                p1 = (X(u0), Y(v0 + a)) if a <= v1 - v0 else (X(u0 + a - (v1 - v0)), Y(v1))
                d.line((*p0, *p1), fill=(236, 206, 120), width=1)
            d.rectangle((X(u0), Y(v0), X(u1), Y(v1)), outline=(214, 160, 20), width=2)
            for su0, sv0, su1, sv1 in z.get("slots", []):
                for e in ((su0, sv0, su1, sv0), (su0, sv1, su1, sv1), (su0, sv0, su0, sv1), (su1, sv0, su1, sv1)):
                    dashed(d, (X(e[0]), Y(e[1])), (X(e[2]), Y(e[3])), GREY, 1, 6, 5)
        if z["name"]:
            cx, cy = X((u0 + u1) / 2), Y((v0 + v1) / 2)
            if z["kind"] == "reserve":
                d.text((cx, Y(v0) + 22), z["name"], font=F(22, True), fill=(150, 100, 0), anchor="mt")
                if z.get("slots"):
                    d.text((cx, Y(v0) + 54), "约可放 %d 台" % len(z["slots"]), font=F(16), fill=GREY, anchor="mt")
            elif z["kind"] == "exit":
                d.text((cx, cy), z["name"], font=F(17, True), fill=RED, anchor="mm")
            elif (u1 - u0) >= (v1 - v0):
                if z["kind"] == "visit":
                    for k in range(3):
                        d.text((X(u0 + (u1 - u0) * (k + 0.5) / 3), cy), z["name"], font=F(17), fill=INK, anchor="mm")
                else:
                    d.text((cx + 60, cy), z["name"], font=F(17), fill=INK, anchor="mm")
            else:
                vtext(img, (cx, Y(v1) - 80 if z["kind"] != "corridor" else cy), z["name"], F(17), INK)
    # 房间
    for r in lay["rooms"]:
        u0, v0, u1, v1 = r["rect"]
        d.rectangle((X(u0), Y(v0), X(u1), Y(v1)), fill=ROOM_FILL.get(r["kind"], (250, 250, 250)), outline=INK,
                    width=3 if r["kind"] in ("core", "existing") else 2)
        for side, s0, s1 in r.get("doors", []):
            if side in ("top", "bottom"):
                vv = v0 if side == "top" else v1
                d.line((X(s0), Y(vv), X(s1), Y(vv)), fill="white", width=5)
            else:
                uu = u0 if side == "left" else u1
                d.line((X(uu), Y(s0), X(uu), Y(s1)), fill="white", width=5)
        cx, cy = X((u0 + u1) / 2), Y((v0 + v1) / 2)
        if u1 - u0 < 3 or (r["kind"] in ("core", "existing") and v1 - v0 < 3):
            nm = r["name"] + ("（%s）" % r["note"] if r["note"] and "未标注" not in r["note"] and r["kind"] not in ("core", "existing") else "")
            vtext(img, (cx, cy), nm, F(15), INK)
        elif r["kind"] in ("core", "existing"):
            vtext(img, (cx - 10, cy), r["name"], F(17, True), INK)
            vtext(img, (cx + 14, cy), r["note"], F(14), (30, 80, 170))
        else:
            d.text((cx, cy - 4), r["name"], font=F(20, True), fill=INK, anchor="mb")
            d.text((cx, cy + 4), r["note"], font=F(16), fill=(30, 80, 170), anchor="mt")
    # 机台
    for m in lay["machines"]:
        u0, v0, u1, v1 = m["rect"]
        col = BRAND[m["brand"]]
        d.rectangle((X(u0), Y(v0), X(u1), Y(v1)), fill=col, outline=RED if m["moved"] else INK, width=3 if m["moved"] else 1)
        vtext(img, (X((u0 + u1) / 2), Y((v0 + v1) / 2)), "%s %s" % (m["label"], m["size"]), F(15, True), "white")
    if fire:
        # 外墙（整栋首层）、柱子、出口
        d.rectangle((X(BU0), Y(0), X(BU1), Y(Dl)), outline=INK, width=6)
        for lx, ly in [(lx, ly) for lx in (9.0, 18.0) for ly in (3.6, 10.7333, 17.8667, 25.0, 32.1333, 39.2667, 46.4)]:
            u, v = LY.FU0 - ly, LY.FV0 - lx
            d.rectangle((X(u - 0.25), Y(v - 0.25), X(u + 0.25), Y(v + 0.25)), fill=INK)
        for ly in (3.6, 10.7333, 17.8667, 25.0, 32.1333, 39.2667, 46.4):
            u = LY.FU0 - ly
            d.rectangle((X(u - 0.25), Y(0), X(u + 0.25), Y(0.33)), fill=INK)
            d.rectangle((X(u - 0.25), Y(Dl - 0.33), X(u + 0.25), Y(Dl)), fill=INK)
        for dr in lay["doors"]:
            if dr["wall"] in ("W", "E"):
                a, b = LY.FU0 - dr["s1"], LY.FU0 - dr["s0"]
                vv = Dl if dr["wall"] == "W" else 0.0
                d.rectangle((X(a), Y(vv) - 4, X(b), Y(vv) + 4), fill="white")
                d.text((X((a + b) / 2), Y(vv) + (12 if dr["wall"] == "W" else -12)), dr["name"], font=F(17, True), fill=RED,
                       anchor="mt" if dr["wall"] == "W" else "mb")
            else:
                a, b = LY.FV0 - dr["s1"], LY.FV0 - dr["s0"]
                uu = BU0 if dr["wall"] == "N" else BU1
                d.rectangle((X(uu) - 4, Y(a), X(uu) + 4, Y(b)), fill="white")
                vtext(img, (X(uu) + (-16 if dr["wall"] == "N" else 16), Y((a + b) / 2)), dr["name"], F(15, True), RED)
    else:
        for dr in lay["doors"]:
            d.rectangle((X(dr["s0"]), Y(Dl) - 3, X(dr["s1"]), Y(Dl) + 6), fill="white")
            d.text((X((dr["s0"] + dr["s1"]) / 2), Y(Dl) + 10), dr["name"], font=F(18, True), fill=RED, anchor="mt")
        d.rectangle((X(0), Y(0), X(LY.L), Y(Dl)), outline=INK, width=5)          # 图上写的 45 × 25.2
    # 尺寸链：上排（房间 + 机台 + 间距）、下排
    top = [0.0]
    for r in lay["rooms"]:
        if r["rect"][1] == 0.0 and r["rect"][0] >= -0.01:
            top += [r["rect"][0], r["rect"][2]]
    for m in lay["machines"]:
        if m["row"] == "上排":
            top += [m["rect"][0], m["rect"][2]]
    top = sorted(set(round(x, 3) for x in top))
    dim_chain(d, img, top, MT - 50)
    low = [0.0, lay["L"]]
    for r in lay["rooms"]:
        if r["name"] in ("会议室/注塑办公室", "品质室", "临时周转仓") and r["rect"][1] < 13:
            low += [r["rect"][0], r["rect"][2]]
    for m in lay["machines"]:
        if m["row"] == "下排":
            low += [m["rect"][0], m["rect"][2]]
    low = sorted(set(round(x, 3) for x in low))
    yb = Y(Dl) + 70
    dim_chain(d, img, low, yb)
    d.text((X(0) - 10 - (OX * S if fire else 0), yb + 6), "下排", font=F(15), fill=GREY, anchor="rm")
    d.text((X(0) - 10 - (OX * S if fire else 0), MT - 44), "上排", font=F(15), fill=GREY, anchor="rm")
    # 竖向尺寸：按上排机台、参观通道、下排、第三排分段
    vm = sorted(set([0.0, Dl] + [round(z["rect"][1], 3) for z in lay["zones"] if z["kind"] in ("visit",)]
                    + [round(z["rect"][3], 3) for z in lay["zones"] if z["kind"] in ("visit",)]
                    + [round(r["rect"][3], 3) for r in lay["rooms"] if r["name"] in ("会议室/注塑办公室", "模仓")]))
    dim_chain(d, img, [Y(v) for v in vm], ML - 40, horizontal=False)
    return img


def plan_drawn(title="① 按图上标注尺寸原样排布（需求调查表「1注塑部」页）", sub=None):
    """按图原样排的平面，超出图上所写 45 m 的部分涂红。"""
    a = LY.drawn()
    over = a["L"] - LY.L
    if sub is None:
        sub = ("上排：模仓 7.4 + 修模间 7 + 13 台机及间距 + 配电房 2.3 = %.2f m；图上写的车间长 45 m，超出 %.2f m（红色部分）。"
               "原图是旧版 55.1×16 m 布局镜像后改的标题" % (a["L"], over))
    pa = plan(a, title, sub, max(a["L"], BU1))
    d = ImageDraw.Draw(pa)
    x45 = X(LY.L)
    ov = Image.new("RGBA", pa.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rectangle((x45, MT, X(a["L"]), MT + a["D"] * S), fill=(214, 48, 49, 60))
    pa.alpha_composite(ov)
    d.line((x45, MT - 80, x45, MT + a["D"] * S + 120), fill=RED, width=4)
    d.text((x45 + 8, MT + a["D"] * S + 100), "45 m 墙线", font=F(20, True), fill=RED, anchor="lm")
    d.text((X((LY.L + a["L"]) / 2), MT + a["D"] * S / 2 + 160), "超出 %.2f m" % over, font=F(30, True), fill=RED, anchor="mm")
    return pa


def plan_fire(title="② 按 1幢消防图排布（三维模型、仓储系统用）：整栋首层、柱子、现有附房和出口不动", sub=None, width_m=None):
    """消防图版平面；width_m 给定时画布按该长度留白（与 ① 同宽）。"""
    lay = LY.fire()
    if sub is None:
        sub = ("南端现有电房 = 图上配电房，品检室作办公室，盐雾室作小间；上排 9 台，住友 90T、震雄 120T ×2、震雄 90T（红框）"
               "移到第三排，让开西墙两处出口；机台全部避开柱子")
    return plan(lay, title, sub, width_m or BU1, fire=True)


def legend(width):
    leg = Image.new("RGBA", (width, 120), "white")
    dl = ImageDraw.Draw(leg)
    x = ML
    for k, c in BRAND.items():
        dl.rectangle((x, 30, x + 36, 58), fill=c)
        dl.text((x + 46, 44), k, font=F(20), fill=INK, anchor="lm")
        x += 140
    dl.rectangle((x, 30, x + 36, 58), outline=RED, width=3)
    dl.text((x + 46, 44), "移位的机台", font=F(20), fill=INK, anchor="lm")
    x += 200
    for k, nm in (("visit", "参观通道"), ("reserve", "增量预留"), ("aisle", "通道"), ("mold", "模具周转区")):
        dl.rectangle((x, 30, x + 36, 58), fill=ZONE[k], outline=GREY)
        dl.text((x + 46, 44), nm, font=F(20), fill=INK, anchor="lm")
        x += 170
    dl.rectangle((x, 30, x + 36, 58), fill=ZONE["exit"], outline=RED, width=3)
    dl.text((x + 46, 44), "出口净空", font=F(20), fill=INK, anchor="lm")
    x += 170
    dl.rectangle((x + 8, 34, x + 28, 54), fill=INK)
    dl.text((x + 46, 44), "柱子", font=F(20), fill=INK, anchor="lm")
    dl.text((ML, 86), "单位 m。机台尺寸为图上写的占地（宽×长）；② 的外墙、柱子（按 0.5 m 方柱）、楼梯、货梯、现有附房、出口按 1幢消防图，"
                      "新砌隔墙的门位为假设。", font=F(17), fill=GREY, anchor="lm")
    return leg


def main():
    pa = plan_drawn()
    pb = plan_fire(width_m=max(LY.drawn()["L"], BU1))
    leg = legend(pa.width)
    out = Image.new("RGBA", (pa.width, pa.height + pb.height + leg.height + 20), "white")
    out.alpha_composite(pa, (0, 0))
    out.alpha_composite(pb, (0, pa.height + 10))
    out.alpha_composite(leg, (0, pa.height + pb.height + 20))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.convert("RGB").save(OUT)
    print("saved", OUT, out.size)


if __name__ == "__main__":
    main()
