# -*- coding: utf-8 -*-
"""拼图：效果图/<现状|方案一|方案二|方案三>/<名>_<视角>.png →
  效果图/方案对比_<视角>.jpg（现状 + 三方案 2×2）、效果图/<方案>_总览.jpg（单方案 6 视角）。
在 build_campus.py 渲染之后运行：python 模型/make_compare.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

IMG = r"D:\稔田新办公楼\效果图"
VIEWS = [
    ("鸟瞰_西南", "厂区鸟瞰（西南，G107 一侧）"),
    ("鸟瞰_西北", "厂区鸟瞰（西北，2栋 院子一侧）"),
    ("1栋_大门", "1栋 西南角（进大门方向）"),
    ("宿舍_平台", "宿舍与底层平台（从 1栋 屋面看）"),
    ("2栋_外景", "2栋 西立面（停车场）"),
    ("2栋_入口", "2栋 南端门廊主入口"),
]
SCHEMES = [
    ("现状", "现状（按实拍建模）"),
    ("方案一", "方案一「横向窗带」"),
    ("方案二", "方案二「整层深灰 + 白色竖条」"),
    ("方案三", "方案三「白色体量 + 深灰窗套」"),
]
DESC = {
    "方案一": "白色真石漆墙面；2F、3F 窗行各一条深灰铝板窗带；1F 浅灰；楼梯塔深灰铝板 + 开颜红竖线；女儿墙开颜标识；雨棚封檐加红色灯带。",
    "方案二": "2F~3F 窗带与窗间墙连成整片深灰，柱位加白色竖向铝条形成格构；1F 浅暖灰；宿舍阳台组中深灰；其余同方案一。",
    "方案三": "墙面以白为主，2F 以上每扇窗加深灰窗套；1F 整层炭灰基座；楼梯塔浅灰铝板 + 红色竖线；宿舍窗洞同样加窗套。",
}
F_T = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 44)
F_S = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 30)
F_D = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 26)


def tag(im, text):
    d = ImageDraw.Draw(im)
    w = d.textlength(text, font=F_S) + 36
    d.rectangle([24, 24, 24 + w, 24 + 56], fill=(20, 22, 26))
    d.text((42, 30), text, font=F_S, fill=(255, 255, 255))


def brand(d, right, y):
    d.rectangle([right - 210, y + 6, right - 190, y + 42], fill=(232, 79, 92))
    d.text((right - 176, y), "凯颜集团", font=F_S, fill=(25, 27, 70))


def load(folder, view):
    return Image.open(os.path.join(IMG, folder, "%s_%s.png" % (folder, view))).convert("RGB")


def compare(view, title):
    ims = [load(f, view) for f, _ in SCHEMES]
    w, h = ims[0].size
    gap, head = 20, 96
    out = Image.new("RGB", (w * 2 + gap, head + h * 2 + gap), (245, 245, 243))
    d = ImageDraw.Draw(out)
    d.text((24, 22), "稔田厂区 · " + title + " · 现状与三套翻新方案", font=F_T, fill=(25, 27, 32))
    brand(d, w * 2 + gap - 20, 28)
    for i, (im, (_, label)) in enumerate(zip(ims, SCHEMES)):
        tag(im, label)
        out.paste(im, ((i % 2) * (w + gap), head + (i // 2) * (h + gap)))
    p = os.path.join(IMG, "方案对比_%s.jpg" % view)
    out.save(p, quality=88)
    return p


def overview(folder, label):
    ims = [load(folder, v) for v, _ in VIEWS]
    w, h = ims[0].size
    sw, sh = w // 2, h // 2
    gap, head = 16, 150
    out = Image.new("RGB", (sw * 2 + gap * 3, head + (sh + gap) * 3 + gap), (245, 245, 243))
    d = ImageDraw.Draw(out)
    d.text((gap + 8, 22), "凯颜集团 · 稔田厂区外墙翻新 · " + label, font=F_T, fill=(25, 27, 32))
    if folder in DESC:
        d.text((gap + 10, 92), DESC[folder], font=F_D, fill=(70, 72, 78))
    brand(d, sw * 2 + gap * 3 - 20, 28)
    for i, (im, (v, title)) in enumerate(zip(ims, VIEWS)):
        t = im.resize((sw, sh), Image.LANCZOS)
        tag(t, title)
        out.paste(t, (gap + (i % 2) * (sw + gap), head + (i // 2) * (sh + gap)))
    p = os.path.join(IMG, "%s_总览.jpg" % folder)
    out.save(p, quality=88)
    return p


DEEP = os.path.join(IMG, "方案一深化")
DEEP_DAY = VIEWS + [("大门_近景", "大门与标识墙（G107 一侧）"), ("1栋_卸货口", "1栋 西南卸货口雨棚"),
                    ("平台_屋顶花园", "宿舍二层屋顶花园")]
DEEP_NIGHT = [("鸟瞰_西南", "夜景鸟瞰"), ("1栋_大门", "1栋 夜景"), ("2栋_入口", "2栋 门廊夜景"),
              ("大门_近景", "大门夜景")]


def deep_sheet(prefix, items, cols, title, sub):
    ims = [Image.open(os.path.join(DEEP, "%s_%s.png" % (prefix, v))).convert("RGB") for v, _ in items]
    w, h = ims[0].size
    sw, sh = w // 2, h // 2
    rows = (len(ims) + cols - 1) // cols
    gap, head = 16, 150
    out = Image.new("RGB", (sw * cols + gap * (cols + 1), head + (sh + gap) * rows + gap), (245, 245, 243))
    d = ImageDraw.Draw(out)
    d.text((gap + 8, 22), "凯颜集团 · 稔田厂区外墙翻新 · " + title, font=F_T, fill=(25, 27, 32))
    d.text((gap + 10, 92), sub, font=F_D, fill=(70, 72, 78))
    brand(d, sw * cols + gap * (cols + 1) - 20, 28)
    for i, (im, (v, t)) in enumerate(zip(ims, items)):
        tt = im.resize((sw, sh), Image.LANCZOS)
        tag(tt, t)
        out.paste(tt, (gap + (i % cols) * (sw + gap), head + (i // cols) * (sh + gap)))
    p = os.path.join(DEEP, "%s总览.jpg" % prefix)
    out.save(p, quality=88)
    return p


ECO_VIEWS = VIEWS + [("大门_近景", "大门（G107 一侧）"), ("1栋_卸货口", "1栋 西南卸货口雨棚")]


def eco_compare(view, title):
    """现状 | 经济版 | 方案一 三联对比（近景视角只有经济版和方案一深化图时，方案一取深化日景）。"""
    def src(folder):
        p = os.path.join(IMG, folder, "%s_%s.png" % (folder, view))
        if folder == "方案一" and not os.path.exists(p):
            p = os.path.join(DEEP, "日景_%s.png" % view)
        if folder == "现状" and not os.path.exists(p):
            return None
        return p
    items = [(f, lab) for f, lab in (("现状", "现状"), ("经济版", "经济版：只刷涂料"), ("方案一", "方案一：全面翻新")) if src(f)]
    ims = [Image.open(src(f)).convert("RGB") for f, _ in items]
    w, h = ims[0].size
    sw, sh = w // 2, h // 2
    gap, head = 16, 96
    out = Image.new("RGB", (sw * len(ims) + gap * (len(ims) - 1), sh + head), (245, 245, 243))
    d = ImageDraw.Draw(out)
    d.text((16, 22), "稔田厂区 · " + title + " · 经济版对比", font=F_T, fill=(25, 27, 32))
    brand(d, out.size[0] - 20, 28)
    for i, (im, (_, lab)) in enumerate(zip(ims, items)):
        t = im.resize((sw, sh), Image.LANCZOS)
        tag(t, lab)
        out.paste(t, (i * (sw + gap), head))
    p = os.path.join(IMG, "经济版对比_%s.jpg" % view)
    out.save(p, quality=88)
    return p


def eco_overview():
    ims = [Image.open(os.path.join(IMG, "经济版", "经济版_%s.png" % v)).convert("RGB") for v, _ in ECO_VIEWS]
    w, h = ims[0].size
    sw, sh = w // 2, h // 2
    gap, head = 16, 150
    rows = (len(ims) + 1) // 2
    out = Image.new("RGB", (sw * 2 + gap * 3, head + (sh + gap) * rows + gap), (245, 245, 243))
    d = ImageDraw.Draw(out)
    d.text((gap + 8, 22), "凯颜集团 · 稔田厂区外墙刷新 · 经济版（只刷涂料）", font=F_T, fill=(25, 27, 32))
    d.text((gap + 10, 92), "保留原窗、原门、原屋面，不上铝板；墙面按方案一配色刷涂料（深灰窗带、楼梯塔、开颜红竖线均为涂料），"
           "雨棚、门廊、压顶、钢构、雨水管刷漆，喷涂开颜标识，铲除旧标语。", font=F_D, fill=(70, 72, 78))
    brand(d, sw * 2 + gap * 3 - 20, 28)
    for i, (im, (v, t)) in enumerate(zip(ims, ECO_VIEWS)):
        tt = im.resize((sw, sh), Image.LANCZOS)
        tag(tt, t)
        out.paste(tt, (gap + (i % 2) * (sw + gap), head + (i // 2) * (sh + gap)))
    p = os.path.join(IMG, "经济版_总览.jpg")
    out.save(p, quality=88)
    return p


if __name__ == "__main__":
    if os.path.isdir(os.path.join(IMG, "经济版")):
        for v, t in ECO_VIEWS:
            print(eco_compare(v, t))
        print(eco_overview())
    for v, t in VIEWS:
        print(compare(v, t))
    for f, label in SCHEMES:
        print(overview(f, label))
    if os.path.isdir(DEEP):
        print(deep_sheet("日景", DEEP_DAY, 3, "方案一深化 · 日景", DESC["方案一"] + " 另加：大门标识墙、庭院灯、雨水管移位、宿舍二层屋顶花园。"))
        print(deep_sheet("夜景", DEEP_NIGHT, 2, "方案一深化 · 夜景",
                         "标识发光字、开颜红 LED 灯带、雨棚筒灯、楼梯塔洗墙灯、庭院灯与室内照明。"))
