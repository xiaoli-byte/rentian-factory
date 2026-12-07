# -*- coding: utf-8 -*-
"""生产布局初稿 · 平面标注：读 效果图/生产布局初稿/平面_<名>_raw.png + 模型/布局参数.json，
加区域名称、物料流线、尺寸、图例和图签 → 效果图/生产布局初稿/平面_2栋注塑车间.png、平面_1栋机器人仓储.png、平面_物料流线总图.png。
在 build_campus.py + factory_layout.py（RT_ACT 含 layout）之后运行：python 模型/make_layout_plans.py
main("en") 出英文版（文件名加 _en），main("bi") 出中英并列版（_bi，打印 PDF 用），要先给 EN 填英文文字；目前只有 make_layout_plans_v2.py 填了（11-03：中英双语）。
"""
import json
import math
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\稔田新办公楼"
DIR = os.path.join(ROOT, "效果图", "生产布局初稿")
LAY = json.load(open(os.path.join(ROOT, "模型", "布局参数.json"), encoding="utf-8"))
F = lambda size, bold=False: ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc", size)
INK = (30, 32, 38)
GREY = (110, 114, 120)
RED = (232, 79, 92)
FLOW = {   # 类别：(名称, 颜色, 虚线)
    "raw": ("原料 / 外购件进厂", (214, 150, 20), False),
    "product": ("成品满箱：注塑 → AGV 连廊 → 入库", RED, False),
    "ship": ("出库发货", (40, 150, 85), False),
    "empty": ("空箱回流", (47, 111, 208), True),
    "mold": ("模具进出", (138, 92, 199), False),
}
ZONES = [   # 图例：区域颜色（与模型地面分区一致）
    ("主通道 / AMR 车道", (247, 237, 158)), ("原料区", (237, 217, 158)), ("模具区", (209, 199, 230)),
    ("品质检验室", (194, 219, 245)), ("入库区", (178, 224, 224)), ("收货 / 发货区", (194, 230, 194)),
    ("辅助 / 设备间", (212, 212, 212)),
]
SHEETS = {
    "2栋": dict(out="平面_2栋注塑车间", title="2栋 1F 注塑车间布局（初稿）",
               sub="20 台注塑机（示意）· 每台配取件机械手、视觉检测、不良剔除、自动装箱 · AMR 把满箱经连廊送到 1栋",
               box=(-2.0, 30.0, 25.0, 80.0), flows=("raw", "product", "empty", "mold")),
    "1栋": dict(out="平面_1栋机器人仓储", title="1栋 1F 机器人仓储布局（初稿）",
               sub="箱式仓储机器人 + 周转箱货架 · 连廊入库 → 机器人上架 → 拣选 / 打包工作站 → 西侧装卸口发货",
               box=(0.0, -30.0, 27.0, 20.0), flows=("raw", "product", "ship", "empty")),
    "site": dict(out="平面_物料流线总图", title="物料流线总图（初稿）",
                 sub="原料进 2栋 → 注塑、检测、装箱 → AGV 连廊 → 1栋 机器人仓储 → 发货出 1栋 大门（G107）",
                 box=None, flows=("raw", "product", "ship", "empty")),
}
NOTE = "2026-10-16 · 设备数量、尺寸为示意，层高按照片估算（首层约 4.8 m），待现场实测和管理层确认"
SITE_LABELS = [(11.5, 84.0, "2栋 · 1F 注塑车间"), (13.5, -34.0, "1栋 · 1F 机器人仓储"), (-31.0, 4.0, "宿舍"),
               (-22.0, -17.8, "货仓部"), (-44.0, -30.0, "1栋 大门（G107）"), (-38.0, 60.0, "2栋 大门"),
               (17.6, 25.0, "AGV 连廊（新建）")]
# 英文版文字：dict(brand, legend, flow={类别: 名称}, zones=[与 ZONES 同序], sheets={键: (标题, 副标题)}, note,
#                  site_labels=[与 SITE_LABELS 同序], label=函数(中文标签) → 英文，可含 \n 换行)
EN = None


def wrap_words(d, s, font, maxw):
    """英文按空格换行；s 里的 \\n 强制换行。"""
    out = []
    for para in s.split("\n"):
        cur = ""
        for w in para.split(" "):
            t = cur + " " + w if cur else w
            if cur and d.textlength(t, font=font) > maxw:
                out.append(cur)
                cur = w
            else:
                cur = t
        out.append(cur)
    return out


def main(lang="zh"):
    bi = lang == "bi"                                        # 中英并列：中文为主，英文小一号跟在下面
    en = lang == "en" or bi
    if en and not EN:
        raise SystemExit("没有英文文字：先给 make_layout_plans.EN 填上（见 make_layout_plans_v2.py）")
    for key, sh in SHEETS.items():
        meta = LAY["plans"][key]
        raw = Image.open(os.path.join(DIR, "平面_%s_raw.png" % key)).convert("RGB")
        W, H = raw.size
        ppm = max(W, H) / meta["scale"]
        k = W / 2000.0                                              # 字号随图宽缩放
        X = lambda x: W / 2 + (x - meta["cx"]) * ppm
        Y = lambda y: H / 2 - (y - meta["cy"]) * ppm
        d = ImageDraw.Draw(raw, "RGBA")

        # 物料流线
        for a in LAY["arrows"]:
            if a["kind"] not in sh["flows"] or key not in a["plans"]:
                continue
            name, col, dashed = FLOW[a["kind"]]
            pts = [(X(x), Y(y)) for x, y in a["pts"]]
            wdt = int(9 * k)
            for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
                if dashed:
                    L = math.hypot(x1 - x0, y1 - y0)
                    n = max(1, int(L / (28 * k)))
                    for i in range(0, n, 2):
                        t0, t1 = i / n, min(1, (i + 1) / n)
                        d.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0), (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)],
                               fill=col + (235,), width=wdt)
                else:
                    d.line([(x0, y0), (x1, y1)], fill=col + (235,), width=wdt)
            (xa, ya), (xb, yb) = pts[-2], pts[-1]
            ang = math.atan2(yb - ya, xb - xa)
            s = 30 * k
            d.polygon([(xb, yb), (xb - s * math.cos(ang - 0.45), yb - s * math.sin(ang - 0.45)),
                       (xb - s * math.cos(ang + 0.45), yb - s * math.sin(ang + 0.45))], fill=col + (255,))

        # 区域名称
        labels = [l for l in LAY["labels"] if l["plan"] == key]
        if key == "site":                                    # 总图只标楼栋、大门和连廊，细节看分栋平面
            labels = [{"x": x, "y": y, "text": t, "size": 2} for x, y, t in SITE_LABELS]
            if en:
                labels = [dict(l, zh=l["text"], text=t) for l, t in zip(labels, EN["site_labels"])]
        elif en:
            labels = [dict(l, zh=l["text"], text=EN["label"](l["text"])) for l in labels]

        def zh_lines(t, f, maxw):
            if d.textlength(t, font=f) <= maxw:
                return [t]
            if "：" in t:
                i = t.index("：") + 1
                return [t[:i], t[i:]]
            mid = len(t) // 2
            return [t[:mid], t[mid:]]

        for l in labels:
            f = F(int((34 if l["size"] == 2 else 27 if l["size"] == 1 else 22) * k), l["size"] >= 1)
            maxw = W * 0.42
            if bi:                                           # 中文一行（太长拆两行），英文小一号按词换行
                fe = F(int(f.size * 0.82), False)
                lines = [(s_, f) for s_ in zh_lines(l["zh"], f, maxw)] + [(s_, fe) for s_ in wrap_words(d, l["text"], fe, maxw)]
            elif en:
                lines = [(s_, f) for s_ in wrap_words(d, l["text"], f, maxw)]
            else:
                lines = [(s_, f) for s_ in zh_lines(l["text"], f, maxw)]
            hs = [ft.size * 1.3 for _, ft in lines]
            bw = max(d.textlength(s_, font=ft) for s_, ft in lines) + 18 * k
            bh = sum(hs) + 8 * k
            cx, cy = X(l["x"]), Y(l["y"])
            cx = min(max(cx, bw / 2 + 6), W - bw / 2 - 6)
            d.rounded_rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], radius=int(6 * k),
                                fill=(255, 255, 255, 222), outline=(60, 64, 70, 120), width=max(1, int(1.5 * k)))
            yy = cy - bh / 2 + 4 * k
            for (s_, ft), h_ in zip(lines, hs):
                sw = d.textlength(s_, font=ft)
                d.text((cx - sw / 2, yy), s_, font=ft, fill=INK if ft is f else (60, 64, 70))
                yy += h_

        # 外轮廓尺寸
        if sh["box"]:
            x0, y0, x1, y1 = sh["box"]
            f = F(int(28 * k), True)
            yy = Y(y0) + 70 * k
            d.line([(X(x0), yy), (X(x1), yy)], fill=INK, width=max(2, int(3 * k)))
            for xx in (x0, x1):
                d.line([(X(xx), Y(y0) + 20 * k), (X(xx), yy + 14 * k)], fill=GREY, width=max(1, int(2 * k)))
            t = "%.0f m" % (x1 - x0)
            d.rectangle([(X(x0) + X(x1)) / 2 - 50 * k, yy - 22 * k, (X(x0) + X(x1)) / 2 + 50 * k, yy + 22 * k], fill=(255, 255, 255, 230))
            d.text(((X(x0) + X(x1)) / 2 - d.textlength(t, font=f) / 2, yy - 19 * k), t, font=f, fill=INK)
            xx = X(x1) + 60 * k
            d.line([(xx, Y(y0)), (xx, Y(y1))], fill=INK, width=max(2, int(3 * k)))
            for y_ in (y0, y1):
                d.line([(X(x1) + 20 * k, Y(y_)), (xx + 14 * k, Y(y_))], fill=GREY, width=max(1, int(2 * k)))
            t = "%.0f m" % (y1 - y0)
            ym = (Y(y0) + Y(y1)) / 2
            d.rectangle([xx - 50 * k, ym - 22 * k, xx + 50 * k, ym + 22 * k], fill=(255, 255, 255, 230))
            d.text((xx - d.textlength(t, font=f) / 2, ym - 19 * k), t, font=f, fill=INK)

        # 指北（图纸北）+ 比例尺
        nx, ny = W - 90 * k, 120 * k
        d.polygon([(nx, ny - 50 * k), (nx - 22 * k, ny + 20 * k), (nx, ny + 6 * k), (nx + 22 * k, ny + 20 * k)], fill=INK)
        d.text((nx - 10 * k, ny + 24 * k), "N", font=F(int(28 * k), True), fill=INK)
        sb = 10 * ppm
        bx, by = 40 * k, H - 50 * k
        d.rectangle([bx, by - 10 * k, bx + sb, by], fill=INK)
        d.rectangle([bx + sb / 2, by - 10 * k, bx + sb, by], fill=(255, 255, 255))
        d.rectangle([bx, by - 10 * k, bx + sb, by], outline=INK, width=max(1, int(2 * k)))
        d.text((bx, by - 44 * k), "0          5         10 m", font=F(int(22 * k)), fill=INK)

        # 图签 + 图例（加在图下方）
        if bi:
            zones = [("%s / %s" % (z, n), c) for (z, c), n in zip(ZONES, EN["zones"])]
            fname = lambda f: "%s / %s" % (FLOW[f][0], EN["flow"][f])
        else:
            zones = [(n, c) for (_, c), n in zip(ZONES, EN["zones"])] if en else ZONES
            fname = (lambda f: EN["flow"][f]) if en else (lambda f: FLOW[f][0])
        items = [(n, c, "zone") for n, c in zones] + [(fname(f), FLOW[f][1], "flow" + ("d" if FLOW[f][2] else "")) for f in sh["flows"]]
        title_en = None
        if bi:                                               # 中英并列：中文标题 + 英文标题（小一号），副标题、注释中文一行 + 英文按词换行
            title = "凯颜集团 · 稔田厂区  " + sh["title"]
            fs = 46
            title_en = EN["brand"] + EN["sheets"][key][0]
            fse = 34
            while fse > 24 and d.textlength(title_en, font=F(int(fse * k), True)) > W - 116 * k:
                fse -= 2
            subs = [sh["sub"]] + wrap_words(d, EN["sheets"][key][1], F(int(24 * k)), W - 80 * k)
            notes = [NOTE] + wrap_words(d, EN["note"], F(int(22 * k)), W - 80 * k)
            yn = 112 + 50 + 32 * len(subs) + 6
            head = int(max(200, yn + 30 * len(notes) + 20) * k)
            ncol = 3
            while ncol > 1 and max(d.textlength(n, font=F(int(23 * k))) for n, _, _ in items) > (W - 80 * k) / ncol - 66 * k:
                ncol -= 1
        elif en:                                             # 英文：标题过长就缩字号，副标题、注释按词换行，图例放不下就减列
            title, sub = EN["sheets"][key]
            title = EN["brand"] + title
            fs = 46
            while fs > 30 and d.textlength(title, font=F(int(fs * k), True)) > W - 116 * k:
                fs -= 2
            subs = wrap_words(d, sub, F(int(24 * k)), W - 80 * k)
            notes = wrap_words(d, EN["note"], F(int(22 * k)), W - 80 * k)
            yn = 112 + 32 * len(subs) + 6
            head = int(max(200, yn + 30 * len(notes) + 20) * k)
            ncol = 3
            while ncol > 1 and max(d.textlength(n, font=F(int(23 * k))) for n, _, _ in items) > (W - 80 * k) / ncol - 66 * k:
                ncol -= 1
        else:
            title, fs, subs, notes, yn, head, ncol = "凯颜集团 · 稔田厂区  " + sh["title"], 46, [sh["sub"]], [NOTE], 150, int(200 * k), 3
        foot = int((90 + 46 * math.ceil(len(items) / ncol)) * k)
        out = Image.new("RGB", (W, H + head + foot), (247, 247, 245))
        out.paste(raw, (0, head))
        o = ImageDraw.Draw(out)
        o.rectangle([int(40 * k), int(42 * k), int(62 * k), int(98 * k)], fill=RED)
        o.text((int(76 * k), int((34 + (46 - fs) * 0.6) * k)), title, font=F(int(fs * k), True), fill=INK)
        sy0 = 112
        if title_en:
            o.text((int(76 * k), int(104 * k)), title_en, font=F(int(fse * k), True), fill=(60, 64, 70))
            sy0 = 162
        for i, s_ in enumerate(subs):
            o.text((int(40 * k), int((sy0 + 32 * i) * k)), s_, font=F(int(24 * k)), fill=GREY)
        for i, s_ in enumerate(notes):
            o.text((int(40 * k), int((yn + 30 * i) * k)), s_, font=F(int(22 * k)), fill=GREY)
        y0 = H + head + int(24 * k)
        o.text((int(40 * k), y0), ("图例 / " + EN["legend"]) if bi else EN["legend"] if en else "图例", font=F(int(28 * k), True), fill=INK)
        colw = (W - 80 * k) / ncol
        for i, (n, c, t) in enumerate(items):
            cx = 40 * k + (i % ncol) * colw
            cy = y0 + 50 * k + (i // ncol) * 46 * k
            if t == "zone":
                o.rectangle([cx, cy, cx + 44 * k, cy + 28 * k], fill=c, outline=(150, 150, 150))
            else:
                if t == "flowd":
                    for j in range(3):
                        o.line([(cx + j * 16 * k, cy + 14 * k), (cx + j * 16 * k + 9 * k, cy + 14 * k)], fill=c, width=int(7 * k))
                else:
                    o.line([(cx, cy + 14 * k), (cx + 44 * k, cy + 14 * k)], fill=c, width=int(7 * k))
            o.text((cx + 56 * k, cy - 2 * k), n, font=F(int(23 * k)), fill=INK)
        p = os.path.join(DIR, sh["out"] + ("_bi" if bi else "_en" if en else "") + ".png")
        tmp = p[:-4] + ".tmp.png"
        out.save(tmp)
        os.replace(tmp, p)
        print(p, out.size)


if __name__ == "__main__":
    main()
