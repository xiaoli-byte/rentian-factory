# -*- coding: utf-8 -*-
"""各楼层平面图（中英并列版）合成 A3 打印 PDF（11-03：「各楼层的平面图生成 PDF，方便打印」「PDF 用双语」）。
读：效果图/各层布局/*_bi.png（make_floor_plans.py）、效果图/生产布局v2/*_bi.png（make_layout_plans_v2.py）。
出：布局规划/稔田厂区各楼层平面图（中英）_<日期>.pdf。每页 A3 竖版，图按原像素嵌入（PNG 无损），页脚写图名和页码。
运行：python -X utf8 模型/make_plans_pdf.py
"""
import datetime
import os

import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\稔田新办公楼"
A = os.path.join(ROOT, "效果图", "各层布局")
B = os.path.join(ROOT, "效果图", "生产布局v2")
DATE = datetime.date.today().isoformat()
OUT = os.path.join(ROOT, "布局规划", "稔田厂区各楼层平面图（中英）_%s.pdf" % DATE.replace("-", ""))
F = lambda size, bold=False: ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc", size)
SHEETS = [   # (图, 中文图名, 英文图名)
    (os.path.join(A, "楼层分配总览_bi.png"), "各楼层分配总览", "Floor allocation overview"),
    (os.path.join(B, "平面_26栋注塑车间_bi.png"), "26栋 1F 注塑车间", "Bldg 26 1F · injection molding"),
    (os.path.join(B, "平面_28栋仓库_bi.png"), "28栋 1F 仓库（东北角无出口 · 北进南出）", "Bldg 28 1F · warehouse (no NE exit · north in, south out)"),   # 不写日期：图上的标题会随重排改（11-10 已是「按需求表重排」），页脚和目录只写不变的两条
    (os.path.join(A, "平面_26栋2F_bi.png"), "26栋 2F 治疗垫 / 控制盒", "Bldg 26 2F · therapy pads / control boxes"),
    (os.path.join(A, "平面_26栋3F_bi.png"), "26栋 3F 塑胶包胶组装 + 包装②", "Bldg 26 3F · plastic & overmold assembly + Packaging ②"),
    (os.path.join(A, "平面_28栋2F_bi.png"), "28栋 2F 面膜组装 + 包装①", "Bldg 28 2F · facial mask assembly + Packaging ①"),
    (os.path.join(A, "平面_28栋3F_bi.png"), "28栋 3F 试产、品质、办公", "Bldg 28 3F · pilot production, quality, offices"),
    (os.path.join(B, "平面_物料流线总图_bi.png"), "物料流线总图", "Material flow site plan"),
]
PW, PH = fitz.paper_size("a3")                        # 842 × 1191 pt
M, FOOT = 28, 34                                       # 页边、页脚高（pt）


def strip(text_l, text_r, w_pt):
    """页脚：左边图名（中英），右边页码；PIL 画成图（中文字体可靠），按 4 倍分辨率嵌入。"""
    s = 4
    im = Image.new("RGB", (int(w_pt * s), int(FOOT * s)), "white")
    d = ImageDraw.Draw(im)
    d.line((0, 2 * s, im.width, 2 * s), fill=(60, 64, 70), width=s)
    d.text((0, 9 * s), text_l, font=F(10 * s, True), fill=(30, 32, 38))
    d.text((im.width, 9 * s), text_r, font=F(9 * s), fill=(90, 94, 100), anchor="ra")
    p = os.path.join(os.environ.get("TEMP", ROOT), "_pdf_foot.png")
    im.save(p)
    return p


def cover():
    """封面：A3 竖版，中英标题、日期、图纸目录和说明。"""
    s = 3
    W, H = int(PW * s), int(PH * s)
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 210 * s), fill=(31, 35, 41))
    d.text((70 * s, 56 * s), "凯颜集团 · 稔田厂区", font=F(30 * s, True), fill="white")
    d.text((70 * s, 102 * s), "各楼层平面图 / Floor plans", font=F(24 * s, True), fill="white")
    d.text((70 * s, 150 * s), "Kaiyan Group · Rentian site (26栋 / Bldg 26, 28栋 / Bldg 28)", font=F(13 * s), fill=(200, 204, 210))
    y = 340 * s
    d.text((70 * s, y), "目录 / Contents", font=F(16 * s, True), fill=(30, 32, 38))
    y += 34 * s
    for i, (_, zh, en) in enumerate(SHEETS):
        d.text((70 * s, y), "%d" % (i + 2), font=F(12 * s, True), fill=(232, 79, 92))
        d.text((100 * s, y), zh, font=F(12 * s, True), fill=(30, 32, 38))
        d.text((100 * s, y + 17 * s), en, font=F(10 * s), fill=(90, 94, 100))
        y += 42 * s
    y += 20 * s
    notes = [
        ("说明 / Notes", None),
        ("结构按 1幢消防图（楼梯、货梯、洗手间、柱子不动）；28栋没有消防图，按同结构假设，要现场核对。",
         "Structure per the Building 1 fire plan (stairs, lift, toilets and columns fixed); Bldg 28 has no fire plan and is assumed identical, to be checked on site."),
        ("动线和隔墙按新版《医疗器械生产质量管理规范》（2026-11-01 施行）和客户审核要求；无尘车间按十万级（ISO 8）设计，级别待品质部确认。",
         "Flows and partitions follow China's revised medical-device GMP (in force 2026-11-01) and customer audit expectations; cleanrooms are designed as Class 100,000 (ISO 8), grade to be confirmed by QA."),
        ("面积是平面图上量的，不是报价；设备、产线为示意尺寸。规划版，待各部门确认。",
         "Areas are measured on plan and are not a quotation; equipment and lines are indicative. Draft for department review."),
    ]
    for zh, en in notes:
        if en is None:
            d.text((70 * s, y), zh, font=F(16 * s, True), fill=(30, 32, 38))
            y += 30 * s
            continue
        for txt, f, col, lh in ((zh, F(11 * s), (30, 32, 38), 17), (en, F(9 * s), (90, 94, 100), 14)):
            line = ""
            for tok in (list(txt) if f.size == 11 * s else txt.split(" ")):
                t = line + tok if f.size == 11 * s else (line + " " + tok).strip()
                if d.textlength(t, font=f) > W - 140 * s and tok not in "，。、；：）":   # 中文标点不单独起行
                    d.text((70 * s, y), line, font=f, fill=col)
                    y += lh * s
                    line = tok
                else:
                    line = t
            d.text((70 * s, y), line, font=f, fill=col)
            y += lh * s
        y += 8 * s
    d.text((70 * s, H - 50 * s), "%s · 凯颜集团 稔田厂区搬迁规划 / Kaiyan Group Rentian site relocation plan" % DATE, font=F(10 * s), fill=(90, 94, 100))
    p = os.path.join(os.environ.get("TEMP", ROOT), "_pdf_cover.png")
    im.save(p)
    return p


def main():
    missing = [p for p, _, _ in SHEETS if not os.path.exists(p)]
    if missing:
        raise SystemExit("缺图：\n" + "\n".join(missing))
    doc = fitz.open()
    n = len(SHEETS) + 1
    pg = doc.new_page(width=PW, height=PH)
    pg.insert_image(fitz.Rect(0, 0, PW, PH), filename=cover())
    for i, (path, zh, en) in enumerate(SHEETS):
        pg = doc.new_page(width=PW, height=PH)
        w, h = Image.open(path).size
        bw, bh = PW - 2 * M, PH - 2 * M - FOOT
        k = min(bw / w, bh / h)
        x0, y0 = M + (bw - w * k) / 2, M + (bh - h * k) / 2
        pg.insert_image(fitz.Rect(x0, y0, x0 + w * k, y0 + h * k), filename=path)
        pg.insert_image(fitz.Rect(M, PH - M - FOOT, PW - M, PH - M),
                        filename=strip("%s  /  %s" % (zh, en), "第 %d / %d 页 · Page %d of %d · A3 · %s" % (i + 2, n, i + 2, n, DATE), PW - 2 * M))
    doc.set_metadata({"title": "稔田厂区各楼层平面图（中英）/ Rentian site floor plans", "author": "凯颜集团 Kaiyan Group", "creationDate": fitz.get_pdf_now()})
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    out = OUT
    try:
        os.replace(tmp, out)
    except PermissionError:                             # 旧文件正在 PDF 阅读器里打开着：另存一份带时间的
        out = OUT[:-4] + "_%s.pdf" % datetime.datetime.now().strftime("%H%M")
        os.replace(tmp, out)
    print("saved", out, round(os.path.getsize(out) / 1e6, 1), "MB,", n, "pages")


if __name__ == "__main__":
    main()
