# -*- coding: utf-8 -*-
"""26栋1F 注塑车间布局确认页（发注塑部，一张长图，可直接发微信群）：
一、尺寸冲突（按图原样排的平面）；二、按 1幢消防图排布（平面 + 改动清单）；三、逐条确认表；四、效果图。
平面图来自 make_injection_26_plans.py，效果图来自 build_injection_26.py 的渲染（先跑那两个）。
运行：python 模型/make_injection_26_confirm.py → 效果图/26栋注塑车间/注塑车间布局确认页（发注塑部）.png
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout_26 as LY  # noqa: E402
import make_injection_26_plans as MP  # noqa: E402

ROOT = r"D:\稔田新办公楼"
DIR = os.path.join(ROOT, "效果图", "26栋注塑车间")
OUT = os.path.join(DIR, "注塑车间布局确认页（发注塑部）.png")
F = MP.F
INK, GREY, RED = MP.INK, MP.GREY, MP.RED
W, M = 2480, 100                    # 页宽、左右边距
CW = W - 2 * M
BLUE = (30, 80, 170)

drawn, fire = LY.drawn(), LY.fire()
OVER = drawn["L"] - LY.L
KT_ROW = [m for m in drawn["machines"] if m["row"] == "下排"]
LOW_END = drawn["low_end"]
N_SLOT = len(next(z for z in fire["zones"] if z["kind"] == "reserve")["slots"])

CHANGES = [
    "结构按 1幢消防图：南北两端是现有附房、楼梯、货梯，中间车间净长 42.4 m、宽 26.6 m；柱子在离西墙 9 m、18 m 两条线上。",
    "南端用现有房间：电房 = 图上配电房，品检室（约 7 × 3.4 m）作图上办公室，盐雾室作小间，不另砌。",
    "上排只放前 9 台（住友 450T → 住友 120T 第 2 台），顺序不变；机械手出件、输送线、装箱、缓存架都在机台北侧。",
    "为避开柱子微调三处台间距：450T→350T 1.8 → 1.5 m，350T→第一台 180T 1.5 → 1.72 m，日精 180T→住友 120T 1.5 → 1.74 m。",
    "住友 90T、震雄 120T ×2、震雄 90T 移到第三排，放在西墙两处出口（西北卷帘门、西侧装卸口）之间，台间 1.5 m。",
    "两处西墙出口前各留 4.2 × 3 m 净空；临时周转仓 11.4 × 5.3 m 移到装卸口北边。",
    "会议室、品质室、样品室北移 0.4 m，科腾仍离品质室 1.5 m；参观通道仍在 450T 机尾以外，宽 1.5 m。",
    "第三排中间留约 6.75 m 作增量预留，约可再放 %d 台（比上一版少 2 台，因为要让出口）。" % N_SLOT,
]

ITEMS = [   # (项目, 情况与问题, 回复选项)
    ("车间尺寸", "按消防图，南北附房之间车间净长 42.4 m、宽 26.6 m，净高 4.3 m。和你们实测的 45 × 25.2 m 对得上吗（45 m 可能含南端附房）？",
     "□ 对得上　□ 更正："),
    ("南端现有房间", "图上的配电房 = 现有电房；办公室用现有品检室；小间用现有盐雾室。可以吗？", "□ 同意　□ 改为："),
    ("上排机台", "上排前 9 台，顺序不变；三处台间距为避柱微调（见改动 4）。", "□ 同意　□ 改为："),
    ("自动化单元位置", "上排每台的出件、视觉检测、装箱、缓存架都放在机台北侧（靠修模间一侧），操作侧在南侧。", "□ 同意　□ 改为："),
    ("移位的 4 台", "住友 90T、震雄 120T ×2、震雄 90T 放第三排（西墙两处出口之间）。如果想换别的机台下移，请写明哪几台。",
     "□ 同意　□ 改为："),
    ("临时周转仓", "移到西侧装卸口北边，11.4 × 5.3 m 不变。", "□ 同意　□ 改为："),
    ("参观通道 / AMR", "参观通道兼走 AMR（限速、画线）；AMR 从北墙新开门洞经北侧走廊进出车间。", "□ 同意　□ 有意见："),
    ("增量预留", "第三排剩约 6.75 × 4.6 m，可再放约 %d 台 90–120T 级机台。够不够？计划再加几台、多大吨位？" % N_SLOT,
     "□ 够　□ 计划增加：___ 台 ___ T"),
    ("柱子尺寸", "柱位按消防图；柱子按 0.5 m 方柱排，有几台机离柱子只有 5–15 cm。实际柱子多大？", "□ 0.5 m　□ 实际：___ m"),
    ("科腾 120T", "2.4 × 4.2 m 是立式机还是卧式机？影响模型外形和机前留空。", "□ 立式　□ 卧式"),
    ("行车", "图注「可安装行车」：要不要装？吨位、跨度、轨道方向？模型暂未放行车。", "□ 不装　□ 装：___ t，跨度 ___ m"),
    ("二楼注塑仓库", "货架高度、层数、单排深度？模型暂按高 2.4 m、5 层，单排深按 37.5 m 反算约 1.15 m。",
     "高 ___ m　层 ___　深 ___ m"),
]

SHOTS = [("鸟瞰_右下门口", "鸟瞰（西南，装卸口方向）"), ("鸟瞰_左下门口", "鸟瞰（西北，卷帘门方向）"),
         ("鸟瞰_上排机台", "鸟瞰（东侧，上排机台）"), ("人视_参观通道", "人视：参观通道（从南往北）"),
         ("人视_物流通道", "人视：物流通道（左为临时周转仓和第三排）"), ("仓库_鸟瞰", "二楼注塑仓库 37.5 × 8 m")]


def wrap(d, text, font, maxw):
    """按字符折行（中文无空格）；英文数字不拆词。"""
    lines, cur = [], ""
    tokens, buf = [], ""
    for ch in text:
        if ch.isascii() and ch not in " ":
            buf += ch
        else:
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
    if buf:
        tokens.append(buf)
    for t in tokens:
        if d.textlength(cur + t, font=font) <= maxw or (t in "，。、；：？！）」』" and cur):   # 标点不放行首
            cur += t
        else:
            lines.append(cur)
            cur = t.lstrip()
    if cur:
        lines.append(cur)
    return lines


def section(d, y, no, title):
    d.rectangle((M, y + 8, M + 12, y + 56), fill=RED)
    d.text((M + 32, y + 32), "%s、%s" % (no, title), font=F(46, True), fill=INK, anchor="lm")
    return y + 90


def para(d, y, text, size=30, color=INK, x=M, maxw=CW, gap=14, bold=False):
    f = F(size, bold)
    for ln in wrap(d, text, f, maxw):
        d.text((x, y), ln, font=f, fill=color)
        y += size + gap
    return y


def paste_scaled(page, im, x, y, scale):
    im = im.convert("RGB").resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    page.paste(im, (x, y))
    return y + im.height


def build():
    page = Image.new("RGB", (W, 9000), "white")
    d = ImageDraw.Draw(page)
    # ---------------- 页头
    d.rectangle((0, 0, W, 270), fill=(31, 35, 41))
    d.text((M, 70), "26栋1F 注塑车间布局确认", font=F(72, True), fill="white", anchor="lm")
    d.text((M, 160), "请注塑部（候东风）逐条回复　·　依据：需求调查（总表261029）「1注塑部」页 + 1幢一层消防疏散平面图　·　2026-10-30",
           font=F(32), fill=(200, 204, 210), anchor="lm")
    d.text((M, 220), "图上尺寸和实测车间对不上；楼的结构（柱子、楼梯、货梯、现有附房、出口）按消防图。先确认布局，再出正式效果图和施工用图。",
           font=F(32), fill=(255, 196, 120), anchor="lm")
    y = 330

    # ---------------- 一、问题
    y = section(d, y, "一", "发现的问题：图上尺寸排不进 45 m")
    box_top = y
    y = para(d, y + 24, "图上标注的尺寸横向加起来：模仓 7.4 + 修模间 7 + 13 台机和间距 + 配电房 2.3 = %.2f m，"
                        "实测车间只有 45 m，多出 %.2f m；下排（会议室、品质室、7 台科腾、临时周转仓）也要约 %.0f m。"
             % (drawn["L"], OVER, LOW_END), x=M + 40, maxw=CW - 60)
    y = para(d, y, "原因：这张图是 10-26 版「长 55.1 m × 16 m」的布局左右镜像后改了标题，机台没有按新车间重排。照图摆放放不下。",
             x=M + 40, maxw=CW - 60)
    y = para(d, y, "另外，图上没画柱子；右边那一列配电房、办公室、小间，在消防图上就是南端现有的电房、品检室、盐雾室和楼梯。",
             x=M + 40, maxw=CW - 60)
    d.rectangle((M, box_top, M + 8, y + 10), fill=RED)
    d.rectangle((M + 8, box_top, W - M, y + 10), outline=(240, 200, 200), width=2)
    y += 40
    pa = MP.plan_drawn(title="按图上标注尺寸原样排（红色 = 超出实测 45 m 的部分）", sub=" ")
    scale = CW / pa.width
    y = paste_scaled(page, pa, M, y, scale) + 30

    # ---------------- 二、建议调整
    y = section(d, y, "二", "建议布局：按 1幢消防图排（三维模型、仓储系统都按此）")
    y = para(d, y, "外墙、柱子、楼梯、货梯、现有附房和出口不动；机台尺寸、房间尺寸按原图，放不下的挪到第三排，并让开柱子和出口。同一比例，可与上图对比。",
             color=GREY)
    y += 10
    pb = MP.plan_fire(title="消防图版（红框 = 移位的机台，黑块 = 柱子，红框斜线 = 出口净空）", sub=" ", width_m=max(drawn["L"], MP.BU1))
    y = paste_scaled(page, pb, M, y, scale) + 10
    leg = MP.legend(pa.width)
    y = paste_scaled(page, leg, M, y, scale) + 30
    d.text((M, y), "改动清单", font=F(36, True), fill=INK)
    y += 60
    colw = (CW - 60) // 2
    ys = [y, y]
    for i, c in enumerate(CHANGES):
        col = 0 if i < (len(CHANGES) + 1) // 2 else 1
        x = M + col * (colw + 60)
        d.ellipse((x, ys[col] + 4, x + 40, ys[col] + 44), fill=BLUE)
        d.text((x + 20, ys[col] + 24), str(i + 1), font=F(24, True), fill="white", anchor="mm")
        ys[col] = para(d, ys[col], c, size=29, x=x + 56, maxw=colw - 56) + 16
    y = max(ys) + 30

    # ---------------- 三、确认表
    y = section(d, y, "三", "请逐条确认（在群里按编号回复即可）")
    cols = [(90, "编号"), (290, "项目"), (1130, "情况与问题"), (CW - 90 - 290 - 1130, "回复")]
    xs = [M]
    for w_, _ in cols:
        xs.append(xs[-1] + w_)
    d.rectangle((M, y, W - M, y + 70), fill=(236, 239, 243))
    for (w_, nm), x in zip(cols, xs):
        d.text((x + 20, y + 35), nm, font=F(30, True), fill=INK, anchor="lm")
    y += 70
    fb = F(29)
    for i, (item, q, ans) in enumerate(ITEMS):
        ql = wrap(d, q, fb, cols[2][0] - 40)
        al = wrap(d, ans, fb, cols[3][0] - 40)
        il = wrap(d, item, F(29, True), cols[1][0] - 40)
        h = max(len(ql), len(al), len(il)) * 44 + 36
        if i % 2:
            d.rectangle((M, y, W - M, y + h), fill=(250, 251, 252))
        d.text((xs[0] + 45, y + 18 + 22), str(i + 1), font=F(32, True), fill=RED, anchor="mm")
        for k, ln in enumerate(il):
            d.text((xs[1] + 20, y + 18 + k * 44), ln, font=F(29, True), fill=INK)
        for k, ln in enumerate(ql):
            d.text((xs[2] + 20, y + 18 + k * 44), ln, font=fb, fill=INK)
        for k, ln in enumerate(al):
            d.text((xs[3] + 20, y + 18 + k * 44), ln, font=fb, fill=BLUE)
        d.line((M, y + h, W - M, y + h), fill=(220, 223, 228), width=2)
        y += h
    y += 30
    y = para(d, y, "另：之前发的《注塑机联网接口逐台核查表》里的机位说明按旧图写（A01「紧挨修模间」= 震雄 90T），新图顺序反过来了。"
                   "填表时请按「品牌 + 吨位」对应机台，不看位置描述。", size=28, color=GREY)
    y += 30

    # ---------------- 四、效果图
    y = section(d, y, "四", "效果图（按消防图版；机台外形为示意，颜色区分品牌）")
    gap = 30
    tw = (CW - 2 * gap) // 3
    for i, (fn, cap) in enumerate(SHOTS):
        p = os.path.join(DIR, fn + ".png")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        th = int(tw * im.height / im.width)
        im = im.resize((tw, th), Image.LANCZOS)
        x = M + (i % 3) * (tw + gap)
        yy = y + (i // 3) * (th + 80)
        page.paste(im, (x, yy))
        d.text((x, yy + th + 14), cap, font=F(28), fill=INK)
    y += 2 * (int(tw * 1080 / 1920) + 80) + 20

    # ---------------- 页脚
    d.rectangle((0, y, W, y + 150), fill=(244, 246, 248))
    d.text((M, y + 50), "回复示例：「1 对得上；2 同意；5 改为两台住友 120T 下移；9 柱子 0.6 m；10 卧式」",
           font=F(30, True), fill=INK, anchor="lm")
    d.text((M, y + 105), "收到回复后按确认结果调整三维模型，再出正式效果图和施工用平面图。", font=F(28), fill=GREY, anchor="lm")
    y += 150
    page = page.crop((0, 0, W, y))
    page.save(OUT)
    print("saved", OUT, page.size)


if __name__ == "__main__":
    build()
