# -*- coding: utf-8 -*-
"""28栋1F 化学品间预留位置草图（2026-11-16）：反馈「平面图上没看到化学品仓」「要靠近水源，设洗眼器」。
只是一张示意图，不改 layout.ts：左 = 28栋1F 平面（A 东北角 / B 南墙预留车位），右上 = 院子（C 楼外独立小仓），右下 = 对比。
底图直接用已出的 效果图/生产布局v2/平面_28栋仓库.png 和 平面_物料流线总图.png（坐标换算同 make_layout_plans.py）。
用法：python -X utf8 模型/make_chem_room_sketch.py  →  布局规划/28栋化学品间位置草图_<日期>.png
"""
import datetime
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLAN_DIR = os.path.join(ROOT, "效果图", "生产布局v2")
LAY = json.load(open(os.path.join(HERE, "布局参数v2.json"), encoding="utf-8"))
OX, OY = 0.0, 30.0                        # 28栋 局部 → 世界（layout.ts WH；11-17 起 ox = 0）

# ---- 候选位置（28栋 局部坐标 lx, ly，米）----
A = [23.72, 41.4, 26.8, 44.4]             # 包材货架北头：R6 东面 + R7，第 67–73 列（ACR 车身要伸出最后一列 0.875 m，墙离第 66 列中心 ≥ 0.975）
A_DOOR = [24.6, 44.4, 25.8, 44.4]         # 门开北墙，对电池仓通道
A_EYE = (23.25, 45.05)
A_PIPE = [(16.6, 47.6), (16.6, 45.4), (23.0, 45.4)]   # 洗手间 → 电池仓通道吊顶 → 洗眼器
A_SLOTS = 112                             # 7 列 × 8 层 × 2 面（R6-E、R7-W）
PACK = 1512
B = [9.2, 0.2, 11.5, 3.8]                 # 南墙 AMR 预留车位 ×2（AMR_BAYS_SPARE，lx 9.95 / 11.2）；东墙让开 3 号充电位车身转身
B_DOOR = [9.6, 3.8, 10.8, 3.8]
B_EYE = (11.95, 4.35)
C_CHEM = [-18.0, 44.0, -14.0, 47.5]       # 院子北段：东边离 28栋西墙 14 m
C_WASTE = [-22.0, 44.0, -18.0, 47.5]


def area(r):
    return (r[2] - r[0]) * (r[3] - r[1])


def font(size, bold=False):
    for p in (r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


INK, DIM = (40, 44, 48), (100, 106, 112)
RED, ORG, VIO, BLUE, GRN = (214, 48, 60), (232, 132, 20), (128, 70, 190), (40, 110, 210), (30, 150, 90)


class View:
    """已出平面图的一块：sheet = 布局参数v2.json plans 的键，head = 图签高度（中文版 200 × 图宽 / 2000）。"""

    def __init__(self, png, sheet, crop, scale):
        im = Image.open(os.path.join(PLAN_DIR, png)).convert("RGB")
        W, H = im.size
        m = LAY["plans"][sheet]
        self.ppm = max(m["res"]) / m["scale"]
        self.cx, self.cy, self.W = m["cx"], m["cy"], W
        self.head = int(200 * W / 2000.0)
        self.h0 = m["res"][1]
        self.crop, self.s = crop, scale
        im = im.crop(crop)
        self.im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        self.d = ImageDraw.Draw(self.im, "RGBA")

    def P(self, lx, ly):
        wx, wy = lx + OX, ly + OY
        x = self.W / 2 + (wx - self.cx) * self.ppm
        y = self.head + self.h0 / 2 - (wy - self.cy) * self.ppm
        return ((x - self.crop[0]) * self.s, (y - self.crop[1]) * self.s)

    def rect(self, r, fill=None, outline=None, width=1):
        (a, b), (c, e) = self.P(r[0], r[3]), self.P(r[2], r[1])
        self.d.rectangle([a, b, c, e], fill=fill, outline=outline, width=width)

    def line(self, pts, fill, width=4, dash=None):
        q = [self.P(*p) for p in pts]
        if not dash:
            self.d.line(q, fill=fill, width=width)
            return
        for (xa, ya), (xb, yb) in zip(q, q[1:]):
            L = math.hypot(xb - xa, yb - ya)
            n = max(1, int(L // (dash * 2)))
            for i in range(n):
                t0, t1 = i / n, (i + 0.5) / n
                self.d.line([(xa + (xb - xa) * t0, ya + (yb - ya) * t0), (xa + (xb - xa) * t1, ya + (yb - ya) * t1)], fill=fill, width=width)

    def tag(self, xy, text, f, fill=INK, bg=(255, 255, 255, 235), outline=None, anchor="lm", pad=6):
        x, y = xy
        bb = self.d.textbbox((x, y), text, font=f, anchor=anchor)
        self.d.rectangle([bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad], fill=bg, outline=outline, width=3 if outline else 1)
        self.d.text((x, y), text, font=f, fill=fill, anchor=anchor)
        return bb

    def leader(self, a, b, col, width=3):
        self.d.line([a, b], fill=col, width=width)
        self.d.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=col)

    def eyewash(self, lx, ly, col):
        x, y = self.P(lx, ly)
        r = 11
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255), outline=col, width=4)
        self.d.line([(x - 6, y), (x + 6, y)], fill=col, width=3)
        self.d.line([(x, y - 6), (x, y + 6)], fill=col, width=3)

    def room(self, r, col, door=None, hatch=True):
        self.rect(r, fill=col + (70,), outline=col, width=5)
        if hatch:
            (a, b), (c, e) = self.P(r[0], r[3]), self.P(r[2], r[1])
            step = 14
            for k in range(int(a - (e - b)), int(c), step):
                x0, y0, x1, y1 = k, e, k + (e - b), b
                if x0 < a:
                    y0 -= a - x0
                    x0 = a
                if x1 > c:
                    y1 += x1 - c
                    x1 = c
                if x1 > x0:
                    self.d.line([(x0, y0), (x1, y1)], fill=col + (120,), width=2)
        if door:
            p, q = self.P(door[0], door[1]), self.P(door[2], door[3])
            self.d.line([p, q], fill=(255, 255, 255), width=9)
            self.d.line([p, q], fill=GRN, width=4)


def main():
    F_T, F_H, F_L, F_S, F_N = font(40, True), font(26, True), font(24, True), font(21), font(22)

    # ---- 左：28栋1F 平面（裁北到南，含西侧门口标签）----
    v = View("平面_28栋仓库.png", "28栋", (0, 470, 1720, 3095), 0.82)
    v.room(A, RED, A_DOOR)
    v.room(B, ORG, B_DOOR)
    v.line(A_PIPE, BLUE, width=5, dash=7)
    v.eyewash(*A_EYE, BLUE)
    v.eyewash(*B_EYE, (150, 150, 150))
    # A：标签放在它西南边的包材货架上，避开电池仓通道里的原有标注
    xa, ya = v.P(A[0], A[1] + 0.8)
    bb = v.tag((xa - 40, ya + 10), "A 化学品间 约 %.0f ㎡（推荐）" % area(A), F_L, fill=RED, outline=RED, anchor="rm")
    v.leader((xa + 22, ya), (bb[2] + 6, (bb[1] + bb[3]) / 2), RED)
    v.tag((bb[2], bb[3] + 26), "包材 −%d 箱位（%s → %s）" % (A_SLOTS, format(PACK, ","), format(PACK - A_SLOTS, ",")), F_S, fill=INK, anchor="rm")
    px, py = v.P(18.35, 47.05)              # 电池仓西半边空处，避开「备料 / 发料区」「电池仓 30㎡」两个标签
    v.tag((px, py), "给水约 7 m", F_S, fill=BLUE, anchor="lm", pad=4)
    ex, ey = v.P(*A_EYE)
    tx, ty = v.P(24.4, 47.5)
    v.leader((ex, ey - 12), (tx - 4, ty), BLUE, width=2)
    v.tag((tx, ty), "洗眼器", F_S, fill=BLUE, anchor="lm", pad=4)
    # B：标签放楼外南边（尺寸线下面、连廊西边）
    xb, yb = v.P(B[0] + 0.6, B[1] + 0.4)
    tx, ty = v.P(9.6, -3.35)
    bb = v.tag((tx, ty), "B 约 %.0f ㎡ · 不占箱位 · 附近没水" % area(B), F_L, fill=ORG, outline=ORG, anchor="rm")
    v.leader((xb, yb), (bb[2] + 6, (bb[1] + bb[3]) / 2), ORG)
    left = v.im

    # ---- 右上：院子（C）----
    s = View("平面_物料流线总图.png", "site", (300, 200, 1880, 960), 0.5)   # 下沿收在 28栋大门标签以北
    s.room(C_CHEM, VIO)
    s.room(C_WASTE, (120, 120, 120))
    cx, cy = s.P((C_CHEM[0] + C_CHEM[2]) / 2, C_CHEM[3])
    s.tag((cx, cy - 22), "C 化学品", F_S, fill=VIO, outline=VIO, anchor="mm", pad=4)
    wx, wy = s.P((C_WASTE[0] + C_WASTE[2]) / 2, C_WASTE[1])
    s.tag((wx, wy + 22), "危废", F_S, fill=(90, 90, 90), anchor="mm", pad=4)
    y = (C_CHEM[1] + C_CHEM[3]) / 2
    a, b = s.P(C_CHEM[2], y), s.P(0.0, y)
    s.d.line([a, b], fill=VIO, width=3)
    for p in (a, b):
        s.d.line([(p[0], p[1] - 9), (p[0], p[1] + 9)], fill=VIO, width=3)
    s.tag(((a[0] + b[0]) / 2, a[1] - 20), "≥ 12 m", F_S, fill=VIO, anchor="mm", pad=3)
    for r, col in ((A, RED), (B, ORG)):
        s.rect(r, fill=col + (160,), outline=col, width=2)
    site = s.im

    # ---- 拼图 ----
    GAP, M = 30, 40
    RW = site.width
    W = M + left.width + GAP + RW + M
    HEAD = 150
    rows = [
        ("", "A 东北角（推荐）", "B 南墙预留车位", "C 楼外独立小仓"),
        ("面积", "约 %.0f ㎡" % area(A), "约 %.0f ㎡" % area(B), "按量定（示意 %.0f ㎡）" % area(C_CHEM)),
        ("箱位", "包材 −%d" % A_SLOTS, "不占，用预留车位", "不占"),
        ("水源", "洗手间约 7 m", "附近没有，要新接", "要接室外水管"),
        ("外墙", "东外墙，可直接排风", "南外墙", "独立建筑"),
        ("去楼上", "货梯约 15 m", "约 50 m，绕成品仓", "进西北卷帘门"),
        ("缺点", "和电池仓隔 2 m 通道", "挨南楼梯和 AMR 车道", "要房东同意、报建"),
        ("适合", "不易燃 / 少量易燃", "同 A", "SDS 查出甲类、量大"),
    ]
    cw = [110, (RW - 110) // 3, (RW - 110) // 3, RW - 110 - 2 * ((RW - 110) // 3)]
    rh = 46
    notes = [
        "· A、B 都按：防火隔墙 + 甲级防火门、门口挡液坎、机械排风，柜内放防爆柜 / 化学品柜和防漏托盘。",
        "· 洗眼器放门外 10 秒能走到的地方，最好接自来水和排水；B 没水只能用自储水式，要定期换水。",
        "· A 的墙离第 66 列 ≥ 0.975 m：仓储机器人取最后一列时车身要伸出 0.875 m。",
        "· C 的距离按 GB 50016 表 3.5.1（甲类第 1 项、≤ 10 t）：离厂房 / 仓库 12 m、离宿舍 25 m；人资要的危废间可以并排放。",
        "· 甲类能不能放楼内、放多少，以消防设计单位意见为准；先调主要几种胶的 SDS（闪点、UN 类别）再定。",
    ]
    note_h = 40 + 34 * len(notes)
    right_h = site.height + 30 + rh * len(rows) + 30 + note_h
    H = HEAD + max(left.height, right_h) + M
    out = Image.new("RGB", (W, H), (247, 247, 245))
    o = ImageDraw.Draw(out)
    o.rectangle([M, 42, M + 22, 98], fill=RED)
    o.text((M + 36, 38), "凯颜集团 · 稔田厂区  28栋 1F 化学品间预留位置（草图）", font=F_T, fill=INK)
    o.text((M + 36, 100), "三个候选：A、B 在 28栋1F 楼内，C 在楼外院子。只是示意，还没进布局系统和平面图；定了以后再做进去重出图纸。",
           font=F_N, fill=DIM)
    out.paste(left, (M, HEAD))
    x0 = M + left.width + GAP
    out.paste(site, (x0, HEAD))
    o.rectangle([x0, HEAD, x0 + RW - 1, HEAD + site.height - 1], outline=(200, 200, 196), width=2)
    tb = o.textbbox((x0 + 14, HEAD + 12), "28栋 院子北段（C）", font=F_H)
    o.rectangle([tb[0] - 8, tb[1] - 6, tb[2] + 8, tb[3] + 6], fill=(255, 255, 255))
    o.text((x0 + 14, HEAD + 12), "28栋 院子北段（C）", font=F_H, fill=INK)
    ty = HEAD + site.height + 30
    for i, row in enumerate(rows):
        x = x0
        bg = (232, 232, 228) if i == 0 else ((255, 255, 255) if i % 2 else (250, 250, 248))
        o.rectangle([x0, ty, x0 + RW, ty + rh], fill=bg)
        for j, cell in enumerate(row):
            col = INK
            if i == 0:
                col = (RED, RED, ORG, VIO)[j]
            f = F_L if i == 0 or j == 0 else font(20)
            o.text((x + 10, ty + rh / 2), cell, font=f, fill=col, anchor="lm")
            x += cw[j]
        ty += rh
    o.line([(x0, ty), (x0 + RW, ty)], fill=(200, 200, 196), width=2)
    ty += 24
    o.text((x0, ty), "说明", font=F_H, fill=INK)
    ty += 40
    fs = font(19)
    for n in notes:
        # 按右栏宽度折行
        line = ""
        for ch in n:
            if o.textlength(line + ch, font=fs) > RW - 10:
                o.text((x0, ty), line, font=fs, fill=INK)
                ty += 28
                line = "  "
            line += ch
        o.text((x0, ty), line, font=fs, fill=INK)
        ty += 32
    if ty + M > H:
        bigger = Image.new("RGB", (W, ty + M), (247, 247, 245))
        bigger.paste(out, (0, 0))
        out = bigger
    dst = os.path.join(ROOT, "布局规划", "28栋化学品间位置草图_%s.png" % datetime.date.today().strftime("%Y%m%d"))
    tmp = dst + ".tmp.png"
    out.save(tmp)
    os.replace(tmp, dst)
    print(dst, out.size)


if __name__ == "__main__":
    main()
