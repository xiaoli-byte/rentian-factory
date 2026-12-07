# -*- coding: utf-8 -*-
"""方案一立面图排版：读 效果图/方案一深化/立面_<名>_raw.png（Blender 正投影，透明底）+ 模型/立面参数.json，
加白底、标高、柱网尺寸、材料编号引线和图例 → 效果图/方案一深化/立面_<名>.png。
在 build_campus.py（RT_ACT 含 elev）之后运行：python 模型/make_elevations.py
色号均为建议值，需现场打样确认。
"""
import json
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\稔田新办公楼"
DIR = os.path.join(ROOT, "效果图", "方案一深化")
META = json.load(open(os.path.join(ROOT, "模型", "立面参数.json"), encoding="utf-8"))
F = lambda size, bold=False: ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc", size)
INK = (30, 32, 38)
GREY = (120, 124, 130)
RED = (232, 79, 92)

YB = [0.0, 3.6] + [3.6 + 7.13333 * k for k in range(1, 7)] + [50.0]

MATERIALS = {
    "白": ("白色真石漆", "近 RAL 9010，原马赛克面层清洗、拉毛后施工"),
    "浅灰": ("1F 浅灰真石漆", "近 RAL 7035"),
    "暖灰": ("阳台组暖灰真石漆", "近 RAL 7044"),
    "勒脚": ("深灰勒脚（真石漆）", "近 RAL 7022，高 0.6 m（宿舍 0.5 m）"),
    "窗带": ("深灰铝单板窗带（2F、3F）", "2.5 mm 铝单板氟碳喷涂，近 RAL 7016，竖缝 1.2 m"),
    "塔": ("楼梯塔 / 出屋面深灰竖缝铝板", "近 RAL 7015，竖缝 0.6 m"),
    "红": ("开颜红竖线", "铝板烤漆，品牌色 #E84F5C（按 VI 校色）"),
    "窗": ("深灰断桥铝合金窗 + Low-E 中空玻璃", "型材近 RAL 7016，6+12A+6 Low-E；洞口不变"),
    "雨棚": ("雨棚铝板封檐 + 开颜红 LED 灯带 + 筒灯", "原混凝土雨棚保留，外包铝板"),
    "门": ("灰色快速卷帘门", "近 RAL 7037，原洞口不变"),
    "标识": ("开颜标识发光字（K + kaiyan medical + 凯颜集团）", "不锈钢烤漆 + LED 内透光"),
    "压顶": ("深灰铝板压顶", "近 RAL 7016"),
    "雨水管": ("雨水管（深灰 PVC Φ110）", "集中到楼梯塔边，近 RAL 7016"),
    "楼号": ("楼号（白色发光字）", "字高约 0.95 m"),
    "门廊": ("门廊：深灰铝板包柱、檐口白色标识 + 红色灯带", "原门廊结构保留"),
    "阳台": ("阳台内墙暖白涂料 + 新换门窗", "近 RAL 9001"),
    "平台檐口": ("平台檐口深灰铝板 + 开颜红灯带 + 白色标识字", "钢结构平台保留"),
    "钢柱": ("平台钢柱、钢梁除锈后刷深灰防锈面漆", "近 RAL 7016"),
    "花园": ("宿舍二层屋顶花园：铺装、玻璃栏杆、花池、木座椅", "原平台屋面做防水后铺装"),
    "1F": ("一层（食堂）浅灰真石漆", "近 RAL 7035"),
}

# 每张立面：建筑局部坐标原点（世界坐标偏移）、标高、尺寸链、引线点（局部 y, z）
SHEETS = {
    "1栋西立面": dict(title="1栋 西立面（方案一）", origin_y=-30.0,
                    levels=[(0.0, "±0.000"), (4.8, "4.800  2F"), (9.0, "9.000  3F"), (13.2, "13.200 屋面"),
                            (14.3, "14.300 女儿墙顶"), (16.5, "16.500 楼梯间顶")],
                    grid=YB, total="50000",
                    notes=[("标识", 25.0, 13.25), ("压顶", 36.0, 14.33), ("白", 13.0, 8.9), ("窗带", 17.9, 11.1),
                           ("窗", 28.57, 7.2), ("浅灰", 17.9, 3.6), ("勒脚", 31.0, 0.3), ("塔", 49.3, 8.9),
                           ("红", 46.37, 10.4), ("楼号", 48.2, 13.4), ("雨棚", 8.0, 4.35), ("门", 7.17, 1.8),
                           ("雨水管", 3.95, 6.6)]),
    "2栋西立面": dict(title="2栋 西立面（方案一）", origin_y=30.0,
                    levels=[(0.0, "±0.000"), (4.8, "4.800  2F"), (9.0, "9.000  3F"), (13.2, "13.200 屋面"),
                            (14.3, "14.300 女儿墙顶"), (16.5, "16.500 楼梯间顶")],
                    grid=YB, total="50000",
                    notes=[("标识", 25.0, 13.25), ("压顶", 36.0, 14.33), ("白", 13.0, 8.9), ("窗带", 17.9, 11.1),
                           ("窗", 35.7, 7.2), ("浅灰", 17.9, 3.6), ("勒脚", 31.0, 0.3), ("塔", 49.3, 8.9),
                           ("红", 46.37, 10.4), ("楼号", 1.9, 13.4), ("门廊", 3.0, 4.75), ("门", 28.57, 6.6),
                           ("雨棚", 44.0, 4.35), ("雨水管", 46.05, 6.6)]),
    "宿舍东立面": dict(title="宿舍及底层平台 东立面（方案一）", origin_y=-12.5,
                    levels=[(0.0, "±0.000"), (3.6, "3.600  2F / 平台屋面"), (6.6, "6.600  3F"), (9.6, "9.600  4F"),
                            (12.6, "12.600 5F"), (15.6, "15.600 屋面"), (16.6, "16.600 女儿墙顶")],
                    grid=[0.0, 33.7], total="33700",
                    notes=[("白", 3.6, 11.0), ("暖灰", 8.25, 11.6), ("阳台", 6.7, 14.8), ("窗", 15.3, 8.3),
                           ("塔", 2.5, 17.8), ("压顶", 12.0, 16.63), ("平台檐口", 10.0, 3.33), ("钢柱", 8.575, 1.6),
                           ("花园", 16.0, 4.2), ("1F", 6.3, 2.0), ("门", 4.2, 1.2)]),
}


def main():
    for name, sh in SHEETS.items():
        m = META[name]
        raw = Image.open(os.path.join(DIR, "立面_%s_raw.png" % name)).convert("RGBA")
        W, H = raw.size
        cx, cy, cz = m["cam"]
        look = m["look"][0]
        ppm = W / m["scale"]                                    # 每米像素

        def px(y_local):
            y = y_local + sh["origin_y"]
            return W / 2 + ((cy - y) if look > 0 else (y - cy)) * ppm

        def pz(z):
            return H / 2 - (z - cz) * ppm

        L, R, TOP, BOT = 330, 120, 300, 300
        legend_rows = (len(sh["notes"]) + 1) // 2
        LEG = 70 + legend_rows * 62 + 80
        canvas = Image.new("RGB", (L + W + R, TOP + H + BOT + LEG), "white")
        canvas.paste(raw, (L, TOP), raw)
        d = ImageDraw.Draw(canvas)
        X = lambda y: L + px(y)
        Z = lambda z: TOP + pz(z)

        # 标题
        d.text((L, 40), "凯颜集团 · 稔田厂区外墙翻新  " + sh["title"], font=F(64, True), fill=INK)
        d.rectangle([L + W + R - 300, 62, L + W + R - 278, 108], fill=RED)
        d.text((L + W + R - 262, 52), "凯颜集团", font=F(44), fill=(25, 27, 70))

        # 地坪线
        g = Z(0.0)
        d.line([(L - 40, g), (L + W + 40, g)], fill=INK, width=5)

        # 标高
        xl = min(X(v) for v in sh["grid"])
        xr = max(X(v) for v in sh["grid"])
        xa = min(xl, xr) - 40
        for z, label in sh["levels"]:
            y = Z(z)
            d.line([(xa - 150, y), (xa + 30, y)], fill=GREY, width=2)
            d.polygon([(xa - 150, y), (xa - 132, y - 18), (xa - 168, y - 18)], outline=INK, fill="white")
            d.text((xa - 300, y - 52), label, font=F(30), fill=INK)

        # 柱网尺寸链 + 总长
        ys = sorted(sh["grid"], key=X)
        y1, y2 = g + 70, g + 160
        for v in ys:
            d.line([(X(v), g + 20), (X(v), y2 + 20)], fill=GREY, width=2)
        d.line([(X(ys[0]), y1), (X(ys[-1]), y1)], fill=INK, width=2)
        d.line([(X(ys[0]), y2), (X(ys[-1]), y2)], fill=INK, width=2)
        for a, b in zip(ys[:-1], ys[1:]):
            if len(ys) > 2:
                mm = "%d" % round(abs(b - a) * 1000)
                tw = d.textlength(mm, font=F(28))
                d.text(((X(a) + X(b)) / 2 - tw / 2, y1 - 42), mm, font=F(28), fill=INK)
        for v in ys:
            for yy in (y1, y2):
                d.line([(X(v) - 12, yy + 12), (X(v) + 12, yy - 12)], fill=INK, width=4)
        tw = d.textlength(sh["total"], font=F(32, True))
        d.text(((X(ys[0]) + X(ys[-1])) / 2 - tw / 2, y2 - 46), sh["total"], font=F(32, True), fill=INK)

        # 引线编号：上半部的点引到顶部、下半部引到图下方，编号依次排开避免重叠
        notes = sh["notes"]
        tops = sorted([(i, n) for i, n in enumerate(notes) if n[2] > 8.0], key=lambda t: X(t[1][1]))
        bots = sorted([(i, n) for i, n in enumerate(notes) if n[2] <= 8.0], key=lambda t: X(t[1][1]))

        def spread(items, lo, hi):
            n = len(items)
            if n == 0:
                return []
            xs = [X(it[1][1]) for it in items]
            out = []
            gap = 92
            for k, x in enumerate(xs):
                x = max(lo + k * gap, min(x, hi - (n - 1 - k) * gap))
                if out and x - out[-1] < gap:
                    x = out[-1] + gap
                out.append(x)
            return out

        for group, ybadge in ((tops, TOP - 75), (bots, g + 240)):
            xs = spread(group, L + 20, L + W - 20)
            for (i, (key, yl, zl)), xb in zip(group, xs):
                p = (X(yl), Z(zl))
                d.line([p, (xb, ybadge + (28 if group is tops else -28))], fill=RED, width=3)
                d.ellipse([p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7], fill=RED)
                d.ellipse([xb - 30, ybadge - 30, xb + 30, ybadge + 30], fill="white", outline=RED, width=4)
                t = str(i + 1)
                tw = d.textlength(t, font=F(32, True))
                d.text((xb - tw / 2, ybadge - 22), t, font=F(32, True), fill=RED)

        # 图例
        y0 = TOP + H + BOT
        d.line([(L, y0 - 10), (L + W, y0 - 10)], fill=(220, 220, 220), width=2)
        d.text((L, y0 + 10), "材料与做法（色号为建议值，需现场打样确认）", font=F(36, True), fill=INK)
        colw = W // 2
        for i, (key, _, _) in enumerate(notes):
            name_, spec = MATERIALS[key]
            col, row = i % 2, i // 2
            x = L + col * colw
            y = y0 + 80 + row * 62
            d.ellipse([x, y, x + 46, y + 46], fill="white", outline=RED, width=3)
            t = str(i + 1)
            tw = d.textlength(t, font=F(28, True))
            d.text((x + 23 - tw / 2, y + 4), t, font=F(28, True), fill=RED)
            d.text((x + 64, y + 2), name_, font=F(30, True), fill=INK)
            nw = d.textlength(name_, font=F(30, True))
            d.text((x + 84 + nw, y + 6), spec, font=F(26), fill=GREY)
        d.text((L, canvas.size[1] - 56), "尺寸单位：mm；标高单位：m。平面尺寸按甲方提供（厂房 50 m × 27 m，宿舍 33.7 m × 11.5 m），"
               "层高、洞口为实拍估算，施工前需现场复核。", font=F(26), fill=GREY)
        out = os.path.join(DIR, "立面_%s.png" % name)
        canvas.save(out)
        print(out, canvas.size)


if __name__ == "__main__":
    main()
