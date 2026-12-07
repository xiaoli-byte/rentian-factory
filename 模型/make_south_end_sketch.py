# -*- coding: utf-8 -*-
"""28栋1F 南端重排草图（2026-11-12 截图圈出南端：「这一些动线明显规划的不合理」→ 选「整个南端一起重排」）。
只是一张示意图：上半张 = 现在，下半张 = 建议。不改 layout.ts，确认方向后再做进系统。
画的范围：28栋局部 lx -13.5 ~ 28、ly -3.2 ~ 13.2（南墙、西南门外的货车、门廊都在里面）。
用法：python -X utf8 模型/make_south_end_sketch.py  →  布局规划/28栋南端重排草图_20261112.png
"""
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
g = {"json": json}
exec(open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), g)
W = g["WMS"]

K = 44                                   # 像素 / 米
X0, X1, Y0, Y1 = -13.5, 28.0, -3.2, 13.2
PW, PH = int((X1 - X0) * K), int((Y1 - Y0) * K)
MARGIN, HEAD, NOTE_H = 40, 70, 250
IMG_W, IMG_H = PW + 2 * MARGIN, 2 * (PH + HEAD) + NOTE_H + 2 * MARGIN


def font(size, bold=False):
    for p in (r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F_T, F_L, F_S, F_N = font(34, True), font(22, True), font(19), font(22)
C = dict(ground=(232, 232, 228), floor=(250, 250, 248), wall=(40, 44, 48), core=(205, 209, 212), rack=(92, 140, 214), frame=(190, 204, 226),
         pallet=(214, 178, 128), conv=(70, 76, 82), aisle=(250, 240, 200), stage=(214, 236, 214), amr=(214, 64, 78), amrln=(47, 111, 208),
         fork=(47, 148, 97), truck=(120, 96, 70), people=(232, 140, 30), acr=(138, 92, 196), hedge=(120, 170, 90), ink=(40, 44, 48), dim=(110, 116, 122),
         portico=(222, 218, 208), bad=(214, 64, 78))


class Panel:
    def __init__(self, d, ox, oy):
        self.d, self.ox, self.oy = d, ox, oy

    def P(self, lx, ly):
        return (self.ox + (lx - X0) * K, self.oy + (Y1 - ly) * K)

    def rect(self, r, fill=None, outline=None, width=1):
        (a, b), (c, e) = self.P(r[0], r[3]), self.P(r[2], r[1])
        self.d.rectangle([a, b, c, e], fill=fill, outline=outline, width=width)

    def line(self, pts, fill, width=4, dash=None):
        q = [self.P(*p) for p in pts]
        if not dash:
            self.d.line(q, fill=fill, width=width, joint="curve")
            return
        for (xa, ya), (xb, yb) in zip(q, q[1:]):
            L = math.hypot(xb - xa, yb - ya)
            n = max(1, int(L // (dash * 2)))
            for i in range(n):
                t0, t1 = i / n, (i + 0.5) / n
                self.d.line([(xa + (xb - xa) * t0, ya + (yb - ya) * t0), (xa + (xb - xa) * t1, ya + (yb - ya) * t1)], fill=fill, width=width)

    def arrow(self, pts, fill, width=5, dash=None):
        self.line(pts, fill, width, dash)
        (xa, ya), (xb, yb) = self.P(*pts[-2]), self.P(*pts[-1])
        a = math.atan2(yb - ya, xb - xa)
        s = 16
        self.d.polygon([(xb, yb), (xb - s * math.cos(a - 0.45), yb - s * math.sin(a - 0.45)), (xb - s * math.cos(a + 0.45), yb - s * math.sin(a + 0.45))], fill=fill)

    def text(self, lx, ly, s, f=F_S, fill=C["ink"], anchor="mm", box=True):
        x, y = self.P(lx, ly)
        bb = self.d.textbbox((x, y), s, font=f, anchor=anchor)
        if box:
            self.d.rounded_rectangle([bb[0] - 6, bb[1] - 4, bb[2] + 6, bb[3] + 4], 6, fill=(255, 255, 255), outline=(200, 204, 208))
        self.d.text((x, y), s, font=f, fill=fill, anchor=anchor)


def base(p, proposed):
    d = p.d
    d.rectangle([p.P(X0, Y1), p.P(X1, Y0)], fill=C["ground"])
    p.rect([0, 0, 27, Y1], fill=C["floor"])
    # 门廊（主入口，人走）、西南门上面的雨棚、花池
    p.rect([-4.2, -1.2, 0, 5.0], fill=C["portico"], outline=(170, 166, 156))
    for yc in (-0.55, 4.35):
        p.rect([-4.05, yc - 0.32, -3.41, yc + 0.32], fill=C["wall"])
    p.line([(-2.5, 3.6), (-2.5, 10.73), (0, 10.73)], (150, 150, 150), 2, dash=6)
    p.rect([-1.2, 9.6, 0, Y1], fill=C["hedge"])
    # 南主通道（只有东半段）、托盘货架南头
    p.rect([W["SY_X0"], 6.9, 26.8, 9.1], fill=C["aisle"])
    if proposed:
        p.rect([0.2, 3.8, 7.65, 10.8], fill=C["stage"])
    # 机器人货架（每排从 RACK_FROM 那一列起）
    pitch, y0 = W["SLOT_PITCH"], W["SEGY"][0][0]
    for k, cx in enumerate(W["RACK_CX"]):
        ya = y0 + (W["RACK_FROM"][k] - 1) * pitch
        for side in W["RACK_SIDES"][k]:
            xa, xb = (cx - 0.665, cx) if side == "W" else (cx, cx + 0.665)
            if ya > y0 + 0.01:
                p.rect([xa, y0, xb, ya], outline=C["frame"])
            p.rect([xa, ya, xb, Y1], fill=C["rack"], outline=(60, 100, 170))
    # 成品托盘货架：每格两托
    for s in W["SHELVES28"]:
        if s["block"] != "FG" or s["rect"][1] >= Y1:
            continue
        if proposed and s["code"] in ("FB01", "FB02", "FC01", "FC02"):
            continue
        r = s["rect"]
        p.rect([r[0], r[1], r[2], min(r[3], Y1)], outline=(170, 120, 60), width=2)
        for kk in (0, 1):
            ya = r[1] + 0.15 + kk * 1.35
            if ya + 1.05 <= Y1:
                p.rect([r[0] + 0.05, ya, r[2] - 0.05, ya + 1.05], fill=C["pallet"])
    # 输送线、取箱口、空箱回流
    I, S = W["INBOUND"], W["STAND"]
    p.rect([I["x0"], 3.95, I["x1"], 4.85], fill=C["conv"])
    p.rect([S["x"] - 0.5, 3.95, S["x"] + 0.5, 4.85], fill=(110, 118, 126))
    for x in (I["pick"]["A"], I["pick"]["B"], S["x"]):
        p.rect([x - 0.5, 4.95, x + 0.5, 6.7], outline=C["acr"], width=3)
    # 楼梯、电房
    p.rect([0.2, 0.2, 9.2, 3.8], fill=C["core"], outline=C["wall"], width=3)
    for i in range(9):
        p.line([(1.6 + 0.45 * i, 0.5), (1.6 + 0.45 * i, 2.2)], (150, 154, 158), 1)
    p.rect([18, 0.2, 26.8, 3.8], fill=C["core"], outline=C["wall"], width=3)
    p.line([(9.2, 3.8), (16.2, 3.8)], C["wall"], 3)
    # 外墙和门洞
    def wall(a, b, gaps, vertical, at):
        cur = a
        for g0, g1 in sorted(gaps) + [(b, b)]:
            if g0 > cur:
                p.line([(at, cur), (at, g0)] if vertical else [(cur, at), (g0, at)], C["wall"], 8)
            cur = max(cur, g1)
    wall(0, Y1, [(0.9, 2.9), (5.07, 9.27)], True, 0)
    wall(0, 27, [(3.6, 5.4), (16.0, 17.75)], False, 0)
    wall(0, Y1, [], True, 27)
    for x in W["XS"]:
        for y in W["YB"]:
            if y <= Y1:
                p.rect([x - 0.25, y - 0.25, x + 0.25, y + 0.25], fill=C["wall"])
    # 货车：厢式，车尾停在西南门口
    p.rect([-9.05, 5.895, -2.25, 8.445], fill=(238, 240, 240), outline=C["truck"], width=3)
    p.rect([-9.05, 5.95, -7.05, 8.39], fill=(255, 255, 255), outline=C["truck"], width=3)
    p.rect([-7.0, 5.895, -0.05, 8.445], fill=(236, 238, 236), outline=C["truck"], width=3)
    for r in range(3):
        for sy in (0.6, -0.6):
            cxp = -0.05 - 0.5 - 1.05 * r
            p.rect([cxp - 0.5, 7.17 + sy - 0.55, cxp + 0.5, 7.17 + sy + 0.55], fill=C["pallet"], outline=(170, 120, 60))
    p.text(-5.2, 9.1, "厢式货车（车尾停门口）", F_S)
    p.arrow([(-13.2, 7.17), (-9.4, 7.17)], C["truck"], 5, dash=9)
    p.text(-11.4, 6.4, "倒车", F_S, C["truck"], box=False)
    # 固定的标注
    p.text(4.7, 2.0, "楼梯（现有）", F_L)
    p.text(22.4, 2.0, "电房（现有）", F_L)
    p.text(-2.1, 3.3, "门廊 · 主入口（人）", F_S)
    p.text(-2.6, 9.95, "西南门", F_S)
    p.text(22.6, 8.0, "南主通道（东半段）", F_S)
    p.text(21.3, 4.4, "入库输送线", F_S, (255, 255, 255), box=False)
    p.text(20.0, -2.6, "AGV 连廊 → 26栋", F_S)
    # 人：门廊 → 楼梯厅
    p.arrow([(-6.5, 1.9), (2.2, 1.9)], C["people"], 5, dash=8)


def amr_box(p, lx, ly, vertical=False):
    a, b = (0.45, 0.825) if vertical else (0.825, 0.45)
    p.rect([lx - a, ly - b, lx + a, ly + b], fill=(255, 255, 255), outline=C["amr"], width=3)


def current(p):
    base(p, False)
    # AMR：门里绕一圈，排队的车停在车道上
    p.line([(16.875, -3.0), (16.875, 3.0), (16.4, 3.0), (10.5, 3.0), (10.5, 1.1), (16.875, 1.1)], C["amrln"], 5)
    p.arrow([(12.0, 3.0), (11.2, 3.0)], C["amrln"], 5)
    p.arrow([(12.0, 1.1), (12.8, 1.1)], C["amrln"], 5)
    for lx in (15.0, 13.0, 11.2):
        amr_box(p, lx, 1.1)
    amr_box(p, 12.5, 3.0)
    p.text(9.0, -1.4, "AMR 进门放箱后往西绕一圈约 19 m，再从同一个门出去；4 台排队的车停在车道上", F_S, C["bad"])
    # 叉车：东巷道 → 南头 1.6 m 横通道 → 西巷道 → 门口，货架离门只有 3.4 m
    p.arrow([(6.625, 12.8), (6.625, 4.6), (2.375, 4.6), (2.375, 7.17), (0.6, 7.17)], C["fork"], 5)
    p.arrow([(2.375, 12.8), (2.375, 8.2)], C["fork"], 5)
    p.text(4.5, 4.6, "横通道只有 1.6 m", F_S, C["bad"])
    p.text(4.9, 9.3, "货架顶到门里 3.4 m，没有装卸备货的地方", F_S, C["bad"])
    p.text(-7.6, 5.2, "人、货车紧挨着，没有隔开", F_S, C["bad"])


def proposed(p):
    base(p, True)
    # AMR：直进直出；充电位靠南墙、车头朝墙，不占车道
    p.line([(16.875, -3.0), (16.875, 2.9)], C["amrln"], 5)
    p.arrow([(16.6, -1.2), (16.6, -0.2)], C["amrln"], 4)
    p.arrow([(17.15, -0.2), (17.15, -1.2)], C["amrln"], 4)
    p.line([(16.875, 2.95), (9.95, 2.95)], C["amrln"], 3, dash=7)
    for lx in (9.95, 11.2, 12.45, 13.7, 14.95):
        p.line([(lx, 2.9), (lx, 2.0)], C["amrln"], 3, dash=5)
        amr_box(p, lx, 1.15, True)
        p.rect([lx - 0.2, 0.22, lx + 0.2, 0.34], fill=C["ink"])
    p.text(9.6, -1.4, "AMR 直进直出（门里只走约 7 m）；5 个充电位靠南墙，不占车道", F_S, C["amrln"])
    # 出货装卸区：门里留出 52 ㎡，一车的备货位靠楼梯北墙
    for cx, cy in ((0.9, 4.45), (2.3, 4.45), (3.7, 4.45), (5.1, 4.45), (6.5, 4.45), (0.9, 10.1)):
        p.rect([cx - 0.6, cy - 0.5, cx + 0.6, cy + 0.5], outline=(170, 120, 60), width=2)
    p.text(4.2, 9.9, "出货装卸区 52 ㎡", F_L, C["fork"])
    p.text(3.7, 5.35, "备货位 6 托", F_S)
    p.arrow([(2.375, 12.8), (2.375, 7.77), (0.6, 7.77)], C["fork"], 5)
    p.arrow([(6.625, 12.8), (6.625, 6.57), (0.6, 6.57)], C["fork"], 5)
    p.text(4.4, 8.5, "两条巷道直通门口", F_S, C["fork"])
    # 人车分开：门廊北沿加护栏
    p.line([(-4.4, 5.35), (-0.15, 5.35)], C["people"], 7)
    p.text(-6.6, 5.35, "加护栏：人、车分开", F_S, C["people"])


img = Image.new("RGB", (IMG_W, IMG_H), (255, 255, 255))
d = ImageDraw.Draw(img)
y = MARGIN
for title, fn in (("现在：28栋1F 南端", current), ("建议：三个口各走各的 —— 门廊走人、西南门出成品、南门进注塑件", proposed)):
    d.text((MARGIN, y + 10), title, font=F_T, fill=C["ink"])
    fn(Panel(d, MARGIN, y + HEAD))
    y += HEAD + PH
notes = [
    "改动（箱位 5,496 不变，入库输送线、取箱口、电房、楼梯都不动）：",
    "① 西南门里留出货装卸区 52 ㎡：中间两排托盘货架南头各退 2 格，托位 156 → 132（少 24 托）；地面备货位 6 托。叉车从两条巷道直走到门口，不再绕 1.6 m 的横通道。",
    "② AMR 进南门直走到输送线前放箱、取空箱，原地掉头直接出去（门里约 19 m → 约 7 m）；充电位改成靠南墙的车位（5 台车各一个），排队的车不停在车道上。",
    "③ 门廊（人进楼梯厅）和货车倒车位之间加一道护栏，人、车分开。",
    "图例：蓝 = AMR，绿 = 叉车机器人，橙 = 人，棕 = 货车；红字 = 现在的问题。尺寸按 28栋消防图和现行布局数据，没有实测。",
]
for i, s in enumerate(notes):
    d.text((MARGIN, y + 18 + i * 44), s, font=F_N if i else font(24, True), fill=C["ink"])
out = os.path.join(ROOT, "布局规划", "28栋南端重排草图_20261112.png")
img.save(out)
print("saved", out, img.size)
