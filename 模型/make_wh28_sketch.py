# -*- coding: utf-8 -*-
"""28栋1F 仓库分区示意平面（不经 Blender，几秒出图，改布局时先看这张）。
数据：模型/_wms_layout_data.py（node 模型/export_wms_layout.mjs 生成）。北朝上，局部坐标 lx 0–27（西 → 东）、ly 0–50（南 → 北）。
用法：python -X utf8 模型/make_wh28_sketch.py [输出.png]   默认 布局规划/28栋1F分区示意_<日期>.png
"""
import datetime
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
g = {"json": json}
exec(open(os.path.join(HERE, "_wms_layout_data.py"), encoding="utf-8").read(), g)
W = g["WMS"]

K = 30                       # 像素 / 米
MX, MY = 150, 110            # 平面左、上边距
PANEL = 760                  # 右边说明栏宽
PW, PH = int(27 * K), int(50 * K)
IMG_W, IMG_H = MX + PW + 60 + PANEL, MY + PH + 90


def font(size, bold=False):
    for name in (("msyhbd.ttc" if bold else "msyh.ttc"), "msyh.ttc", "simhei.ttf"):
        p = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F10, F12, F13, F14, F16, F22 = font(11), font(12), font(13), font(14), font(16, True), font(24, True)
F13B, F14B = font(13, True), font(14, True)
X = lambda lx: MX + lx * K
Y = lambda ly: MY + (50 - ly) * K

COL = dict(
    core=(196, 198, 202), walk=(250, 240, 200), open=(236, 240, 244), wall=(214, 228, 244),
    acr=(226, 232, 250), rack=(74, 112, 196), rackE=(150, 170, 215), fg=(196, 150, 104), pack=(214, 178, 110), cloth=(170, 150, 200), bat=(214, 110, 110),
    line=(60, 66, 74), lane=(226, 172, 40), robot=(40, 46, 54), ws=(60, 130, 120), desk=(120, 130, 140), conv=(70, 76, 86), pallet=(170, 130, 90),
    col=(20, 20, 24), door=(214, 64, 78), need_ok=(34, 120, 74), need_low=(200, 80, 30),
)
ZONE_COL = {"成品仓": (238, 224, 206), "包材仓": (246, 234, 204), "检验区": (206, 224, 244), "收货区": (246, 226, 190), "备料 / 发料区": (208, 236, 226),
            "工作站操作区": (214, 236, 232), "退货区": (240, 214, 214), "不合格品区": (240, 204, 204), "出货待发区": (222, 232, 214),
            "电池仓": (246, 214, 210), "洗手间": (222, 226, 232), "AMR 排队充电 / 入库输送线": (222, 226, 240)}


def rect(d, q, fill=None, outline=None, width=1):
    d.rectangle([X(q[0]), Y(q[3]), X(q[2]), Y(q[1])], fill=fill, outline=outline, width=width)


def text_c(d, x, y, s, f, fill=(20, 24, 28), bg=None):
    lines = s.split("\n")
    hs = [f.getbbox(t)[3] + 3 for t in lines]
    ws = [f.getlength(t) for t in lines]
    th, tw = sum(hs), max(ws)
    if bg:
        d.rounded_rectangle([x - tw / 2 - 5, y - th / 2 - 3, x + tw / 2 + 5, y + th / 2 + 3], 4, fill=bg, outline=(150, 156, 164))
    yy = y - th / 2
    for t, h, w in zip(lines, hs, ws):
        d.text((x - w / 2, yy), t, font=f, fill=fill)
        yy += h


def area(r):
    return sum((q[2] - q[0]) * (q[3] - q[1]) for q in r["rects"])


def main(out):
    im = Image.new("RGB", (IMG_W, IMG_H), (250, 250, 248))
    d = ImageDraw.Draw(im)
    slots = W["SLOT_COUNT"]
    d.text((MX, 14), "28栋 1F 仓库 · 分区示意（%s）" % datetime.date.today().strftime("%Y-%m-%d"), font=F22, fill=(20, 24, 28))
    d.text((MX, 52), "北朝上 · 每格 1 m · 27 × 50 m · 机器人货架 %s 箱位 · 设备外形示意，尺寸以厂家为准" % format(slots, ","), font=F14, fill=(90, 96, 104))
    # 地面、网格
    d.rectangle([X(0), Y(50), X(27), Y(0)], fill=(244, 244, 240))
    for i in range(0, 28):
        d.line([X(i), Y(0), X(i), Y(50)], fill=(232, 232, 228))
    for j in range(0, 51):
        d.line([X(0), Y(j), X(27), Y(j)], fill=(232, 232, 228))
    # 机器人区底色：货架南头到停靠位
    RG = []
    for k, cx in enumerate(W["RACK_CX"]):
        sd = (W.get("RACK_SIDES") or ["WE"] * 9)[k]
        fr = (W.get("RACK_FROM") or [1] * 9)[k]
        RG.append(dict(k=k, cx=cx, x0=cx - (0.665 if "W" in sd else 0), x1=cx + (0.665 if "E" in sd else 0), y0=W["SEGY"][0][0] + (fr - 1) * W["SLOT_PITCH"], sd=sd, fr=fr))
    yN = W["SEGY"][-1][1]
    dock = W["WORKSTATIONS"][0]["dockLy"]
    skip0 = W.get("SLOT_SKIP") or []

    def first_ly(k, side):
        for col in range(RG[k]["fr"], W["COLS_PER_SEG"] + 1):
            if not any(s[0] == k + 1 and s[1] == col and (len(s) < 3 or s[2] == side) for s in skip0):
                return W["SEGY"][0][0] + 0.25 + W["SLOT_PITCH"] * (col - 1)
        return yN

    rect(d, [RG[0]["x0"], yN, 26.8, dock + 0.65], fill=COL["acr"])                       # 北主通道、停靠位
    for r in RG:
        rect(d, [r["x0"], r["y0"] - 0.1, r["x1"], yN], fill=COL["acr"])
    for a in range(len(W["AX"])):
        rect(d, [RG[a]["x1"], min(first_ly(a, "E"), first_ly(a + 1, "W")) - 0.75, RG[a + 1]["x0"], yN], fill=COL["acr"])
    if W.get("SY") is not None:                                                             # 南主通道、取箱口
        rect(d, [W["SY_X0"] - 0.6, 3.35, 26.8, W["SEGY"][0][0] + 4.0], fill=COL["acr"])
    # 分区
    for r in W["ROOMS28"]:
        fill = ZONE_COL.get(r["name"], COL[r["kind"]])
        for q in r["rects"]:
            rect(d, q, fill=fill)
    for r in W["ROOMS28"]:
        if r["kind"] in ("open", "walk"):
            for q in r["rects"]:
                rect(d, q, outline=(170, 176, 184), width=1)
    # 车道线
    for ly in (W["NY"] - 1, W["NY"] + 1):
        d.line([X(W["AX"][0] - 0.8), Y(ly), X(26.6), Y(ly)], fill=COL["lane"], width=2)
    if W.get("SY") is not None:
        for ly in (W["SY"] - 1, W["SY"] + 1):
            d.line([X(W["SY_X0"]), Y(ly), X(26.6), Y(ly)], fill=COL["lane"], width=2)
    # 机器人货架：有箱位的地方画深色，货架在、这一面不用的画浅色
    skip = W.get("SLOT_SKIP") or []
    for r in RG:
        rect(d, [r["x0"], r["y0"], r["x1"], yN], fill=COL["rackE"])
        for side in ("W", "E"):
            if side not in r["sd"]:
                continue
            xa, xb = (r["cx"] - 0.63, r["cx"] - 0.03) if side == "W" else (r["cx"] + 0.03, r["cx"] + 0.63)
            for col in range(r["fr"], W["COLS_PER_SEG"] + 1):
                if any(s[0] == r["k"] + 1 and s[1] == col and (len(s) < 3 or s[2] == side) for s in skip):
                    continue
                ly = W["SEGY"][0][0] + 0.25 + W["SLOT_PITCH"] * (col - 1)
                rect(d, [xa, ly - 0.2, xb, ly + 0.2], fill=COL["rack"])
        text_c(d, X((r["x0"] + r["x1"]) / 2), Y(yN) - 9, "R%d" % (r["k"] + 1), F10, fill=COL["rack"])
    # 层板、托盘货架
    for s in W.get("SHELVES28", []):
        c = COL["fg"] if s["block"] == "FG" else COL["bat"] if s["block"] == "BAT" else COL["cloth"] if s["block"] == "N" else COL["pack"]
        rect(d, s["rect"], fill=c, outline=(110, 90, 60))
        a, b, c2, e = s["rect"]
        f = s["face"]                      # 取货的一面画一条深线
        seg = {"E": [c2, b, c2, e], "W": [a, b, a, e], "N": [a, e, c2, e], "S": [a, b, c2, b]}[f]
        d.line([X(seg[0]), Y(seg[1]), X(seg[2]), Y(seg[3])], fill=(70, 50, 30), width=3)
    for p in W.get("FLOOR_PALLETS28", []):
        rect(d, p["rect"], fill=COL["pallet"], outline=(90, 70, 50))
    # 输送线、空箱架
    I, S = W["INBOUND"], W["STAND"]
    rect(d, [I["x0"], I["ly"] - 0.45, I["x1"], I["ly"] + 0.45], fill=COL["conv"])
    rect(d, [S["x"] - 0.9, S["ly"] - 0.45, S["x"] + 0.9, S["ly"] + 0.45], fill=(110, 116, 126))
    for x in (I["pick"]["A"], I["pick"]["B"], S["x"]):
        rect(d, [x - 0.5, I["dockLy"] - 0.875, x + 0.5, I["dockLy"] + 0.875], outline=COL["robot"], width=2)
    for q in W["AMR_QUEUE"]:
        lx, ly = q["x"] - W["WH"]["ox"], q["y"] - W["WH"]["oy"]
        rect(d, [lx - 0.825, ly - 0.45, lx + 0.825, ly + 0.45], outline=(120, 60, 60), width=2)
    # 工作站、办公桌、待命、充电
    for w in W["WORKSTATIONS"]:
        x, y = w["x"], w["dockLy"]
        rect(d, [x - 0.5, y - 0.875, x + 0.5, y + 0.875], outline=COL["robot"], width=2)
        rect(d, [x - 0.9, y + 0.9, x + 0.9, y + 2.45], fill=COL["ws"])
        ox, oy = w["op"]
        d.ellipse([X(ox) - 6, Y(oy) - 6, X(ox) + 6, Y(oy) + 6], fill=(214, 64, 78))
    for q in W.get("DESKS28", []):
        rect(d, q, fill=COL["desk"])
    for p in W["IDLE"]:
        rect(d, [p["x"] - 0.5, p["ly"] - 0.875, p["x"] + 0.5, p["ly"] + 0.875], outline=(110, 116, 126), width=1)
    for c in W["CHARGERS"]:
        rect(d, [c["x"] - 0.5, c["dockLy"] - 0.875, c["x"] + 0.5, c["dockLy"] + 0.875], outline=(34, 120, 74), width=2)
        rect(d, [c["x"] - 0.25, c["dockLy"] + 0.9, c["x"] + 0.25, c["dockLy"] + 1.2], fill=(34, 120, 74))
    for v in W.get("VLIFTS", []):
        if v["b"] == "28":
            q = [v["rect"][0] - W["WH"]["ox"], v["rect"][1] - W["WH"]["oy"], v["rect"][2] - W["WH"]["ox"], v["rect"][3] - W["WH"]["oy"]]
            rect(d, q, fill=(90, 96, 110))
            rect(d, [q[2], q[1] + 0.25, q[2] + 0.7, q[3] - 0.25], fill=(140, 146, 160))
    # 隔墙（留门）、核心筒边线
    for r in W["ROOMS28"]:
        if r["kind"] not in ("wall", "core"):
            continue
        for q in r["rects"]:
            for seg in ([q[0], q[1], q[2], q[1]], [q[0], q[3], q[2], q[3]], [q[0], q[1], q[0], q[3]], [q[2], q[1], q[2], q[3]]):
                d.line([X(seg[0]), Y(seg[1]), X(seg[2]), Y(seg[3])], fill=COL["line"], width=4 if r["kind"] == "wall" else 2)
        for dr in r.get("doors", []):
            d.line([X(dr[0]), Y(dr[1]), X(dr[2]), Y(dr[3])], fill=(250, 250, 248), width=6)
            d.line([X(dr[0]), Y(dr[1]), X(dr[2]), Y(dr[3])], fill=COL["door"], width=2)
    # 外墙、门洞
    d.rectangle([X(0), Y(50), X(27), Y(0)], outline=(20, 20, 24), width=5)
    op = W["buildings"][0]["open"]
    for a, b, _h in op.get("W", []):
        d.line([X(0), Y(a), X(0), Y(b)], fill=(250, 250, 248), width=7); d.line([X(0), Y(a), X(0), Y(b)], fill=COL["door"], width=3)
    for a, b, _h in op.get("S", []):
        d.line([X(a), Y(0), X(b), Y(0)], fill=(250, 250, 248), width=7); d.line([X(a), Y(0), X(b), Y(0)], fill=COL["door"], width=3)
    for x in W["XS"]:
        for y in W["YB"]:
            rect(d, [x - 0.25, y - 0.25, x + 0.25, y + 0.25], fill=COL["col"])
    # 标注
    lab_pos = {"成品仓": (2.4, 24.0), "物流通道": (10.25, 36.6), "南侧通道": (7.0, 7.05), "出货通道": (1.8, 5.2), "AMR 通道": (11.7, 1.6),
               "AMR 排队充电 / 入库输送线": (19.5, 1.2), "包材仓": (19.0, 36.4), "工作站操作区": (14.0, 32.4), "楼梯 / 货梯（现有）": (7.0, 48.0)}
    for r in W["ROOMS28"]:
        big = max(r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        cx, cy = lab_pos.get(r["name"], ((big[0] + big[2]) / 2, (big[1] + big[3]) / 2))
        a = area(r)
        s = r["name"].replace(" / 入库输送线", "\n入库输送线")
        if r.get("need"):
            s += "\n%.0f ㎡（需求 %d）" % (a, r["need"])
        elif r["kind"] != "core":
            s += "\n%.0f ㎡" % a
        text_c(d, X(cx), Y(cy), s, F13B if r.get("need") else F12, bg=(255, 255, 255))
    text_c(d, X(17.5), Y(15.0), "机器人货架 7 排（两头单面）× %d 列 × 8 层\n%s 箱位" % (W["COLS_PER_SEG"], format(slots, ",")), F14B, bg=(255, 255, 255))
    text_c(d, X(19.0), Y(W["NY"]), "北主通道", F12, fill=(120, 90, 10), bg=(255, 250, 230))
    if W.get("SY") is not None:
        text_c(d, X((W["SY_X0"] + 26.6) / 2), Y(W["SY"]), "南主通道（只留东边三条巷道）", F12, fill=(120, 90, 10), bg=(255, 250, 230))
    text_c(d, X((I["x0"] + I["x1"]) / 2), Y(I["ly"]) - 2, "入库输送线", F10, fill=(255, 255, 255))
    text_c(d, X(S["x"]), Y(S["ly"]) - 2, "空箱", F10, fill=(255, 255, 255))
    text_c(d, X(sum(c["x"] for c in W["CHARGERS"]) / 3), Y(dock) + 0, "充电 ×3", F10, fill=(34, 120, 74))
    text_c(d, X(sum(p["x"] for p in W["IDLE"]) / len(W["IDLE"])), Y(dock) + 0, "待命 ×%d" % len(W["IDLE"]), F10, fill=(80, 86, 96))
    text_c(d, X(W["WORKSTATIONS"][1]["x"]), Y(dock + 1.6), "工作站 ×3", F12, fill=(255, 255, 255))
    text_c(d, X(-2.6), Y(7.2), "西南门\n只出", F12, fill=COL["door"])
    text_c(d, X(-2.6), Y(42.8), "西北卷帘门\n只进", F12, fill=COL["door"])
    text_c(d, X(12.7), Y(-1.3), "南墙 AMR 门 → 连廊 → 26栋", F12, fill=COL["door"])
    # 尺寸
    for i in range(0, 28, 9):
        text_c(d, X(i), Y(50) - 16, "%d" % i, F10, fill=(120, 126, 134))
    for j in range(0, 51, 5):
        text_c(d, X(27) + 16, Y(j), "%d" % j, F10, fill=(120, 126, 134))

    # ---------------- 右栏：需求对照
    px = MX + PW + 70
    y = MY - 6
    d.text((px, y), "和需求表逐项对（新厂房各部门需求调查 总表261029「2仓库」页）", font=F16, fill=(20, 24, 28)); y += 34
    room = {r["name"]: r for r in W["ROOMS28"]}
    A = lambda n: area(room[n])
    nfg = sum(s["pos"] for s in W["SHELVES28"] if s["block"] == "FG")
    npk = sum(s["pos"] for s in W["SHELVES28"] if s["block"] == "K")
    ncl = sum(s["pos"] for s in W["SHELVES28"] if s["block"] == "N")
    rows = [
        ("成品仓", "200", "刚需", "%.0f ㎡ · %d 托位" % (A("成品仓"), nfg)),
        ("包材仓（11-10）", "200", "刚需", "%.0f ㎡ · %d 货位" % (A("包材仓"), npk)),
        ("检验区", "50", "刚需", "%.0f ㎡（IQC 4 电脑 + 10 台设备）" % A("检验区")),
        ("收货区", "50", "刚需", "%.0f ㎡" % A("收货区")),
        ("备料区", "50", "刚需", "%.0f ㎡" % A("备料 / 发料区")),
        ("电池仓", "30", "刚需", "%.1f ㎡（防火隔墙）" % A("电池仓")),
        ("不良品仓", "—", "刚需（分区）", "退货 + 不合格品 %.0f ㎡，画线" % (A("退货区") + A("不合格品区"))),
        ("电子仓", "50", "可选：换形式", "进 ACR，防静电料箱，不单设房间"),
        ("半成品仓", "80", "可选：换形式", "进 ACR（注塑件 AMR 直接入库）"),
        ("塑胶 / 五金 / 线材 / 硅胶", "约 600", "可选：换形式", "进 ACR，%s 箱位" % format(slots, ",")),
        ("布料仓", "—", "可选：压缩", "包材仓西头 2 格（%d 货位）" % ncl),
        ("仓库办公区", "15", "可选：合并", "并进工作站操作区 %.0f ㎡" % A("工作站操作区")),
    ]
    cw = [190, 62, 118, 370]
    hdr = ["需求表项目", "需求㎡", "刚需 / 可选", "这版给了"]
    xx = px
    for h, w in zip(hdr, cw):
        d.rectangle([xx, y, xx + w, y + 28], fill=(45, 85, 102)); d.text((xx + 6, y + 5), h, font=F13B, fill=(255, 255, 255)); xx += w
    y += 28
    for i, row in enumerate(rows):
        xx = px
        bg = (255, 255, 255) if i % 2 == 0 else (244, 246, 248)
        for j, (t, w) in enumerate(zip(row, cw)):
            d.rectangle([xx, y, xx + w, y + 27], fill=bg, outline=(214, 218, 224))
            fill = (34, 120, 74) if j == 2 and t.startswith("刚需") else (150, 96, 20) if j == 2 else (20, 24, 28)
            d.text((xx + 6, y + 5), t, font=F13B if j == 2 else F13, fill=fill)
            xx += w
        y += 27
    y += 6
    d.text((px, y), "需求合计 1,325 ㎡ > 28栋1F 扣掉楼梯、货梯、洗手间后约 1,220 ㎡，所以小件料改 ACR 立体存。", font=F12, fill=(90, 96, 104)); y += 34

    d.text((px, y), "ACR 南主通道（第二条横通道）三种做法 · 同一套仿真 1 小时", font=F16, fill=(20, 24, 28)); y += 32
    cw2 = [330, 80, 130, 200]
    xx = px
    for h, w in zip(["做法", "箱位", "出库 箱 / 小时", "备注"], cw2):
        d.rectangle([xx, y, xx + w, y + 28], fill=(45, 85, 102)); d.text((xx + 6, y + 5), h, font=F13B, fill=(255, 255, 255)); xx += w
    y += 28
    sf = W.get("SOUTH_FROM")
    for key, row in ((6, ("取消，全部巷道尽头式", "3,712", "约 72", "任务越积越多")),
                     (3, ("只留东边三条巷道那一段", "%s" % format(slots if sf == 3 else 3264, ","), "约 91", "真实车身")),
                     (1, ("两条都留", "3,072", "约 114", "")),
                     (0, ("重排前（5 排 46 列，包材 71 ㎡）", "3,600", "约 115", "对照；其余行是小车身时测的"))):
        xx = px
        use = key == sf
        for j, (t, w) in enumerate(zip(row, cw2)):
            d.rectangle([xx, y, xx + w, y + 27], fill=(232, 244, 236) if use else (255, 255, 255), outline=(214, 218, 224))
            d.text((xx + 6, y + 5), ("采用" if use and j == 3 else t), font=F13B if use else F13, fill=(20, 24, 28))
            xx += w
        y += 27
    y += 6
    for t in ("仿真：6 台机器人、出库任务约 110 箱 / 小时；一条巷道同时只进一台机器人。",
              "厂家的调度如果能同巷多车，尽头式的效率会比这里好——要问设备厂家。"):
        d.text((px, y), t, font=F12, fill=(90, 96, 104)); y += 20
    y += 16

    d.text((px, y), "这版改了什么", font=F16, fill=(20, 24, 28)); y += 30
    notes = [
        "① 包材仓 71 → %.0f ㎡：机器人区北头收 6 m + 原来包材区西边的通道；横向 5 排层板，巷道 2.0 m。" % A("包材仓"),
        "② 机器人货架两头各加一排单面（西边压在柱列上、东边贴东墙），6 条巷道两边都有货架。",
        "③ 南主通道只留东半段，入库输送线、空箱架挪到东头；西边三条巷道排到南头（尽头式）。",
        "④ 检验区按需求表放回 %.0f ㎡，挪到收货区正南；北门、东门各 3 m。" % A("检验区"),
        "⑤ 成品仓 %.0f ㎡ / %d 托位；东巷道直通南侧通道；退货、不合格品区挪到中间排南头。" % (A("成品仓"), nfg),
        "⑥ 工作站三台并排（间距 2 m），办公桌排东边；%.0f ㎡（原 31）。操作员到发料口约 12 m（原 7 m）。" % A("工作站操作区"),
        "⑦ 洗手间东墙收到 lx 18（和楼上对齐），电池仓 %.1f ㎡。" % A("电池仓"),
        "⑧ 备料区挪到货梯门正前方；物流通道 2.5 m 宽，在检验区东墙外。",
        "⑨ 承重柱：货架排、隔墙压在柱列上（R1 压 lx 9、R4 压 lx 18，检验区东墙、洗手间和电池仓的隔墙压柱列）；"
        "室内 14 根柱子都不在巷道、车道中间，只占 64 个机器人箱位（R4 的柱子只占东面，西面照用）。",
    ]
    for t in notes:
        # 简单折行
        line = ""
        for ch in t:
            if F13.getlength(line + ch) > PANEL - 30:
                d.text((px, y), line, font=F13, fill=(40, 46, 54)); y += 21; line = "    "
            line += ch
        d.text((px, y), line, font=F13, fill=(40, 46, 54)); y += 25
    y += 10
    d.text((px, y), "图例", font=F16, fill=(20, 24, 28)); y += 30
    leg = [(COL["rack"], "机器人货架箱位（浅蓝 = 有货架、这一面不用）"), (COL["fg"], "成品托盘货架（深线 = 取货面）"), (COL["pack"], "包材重型层板"),
           (COL["cloth"], "布料层板"), (COL["bat"], "电池仓层板"), (COL["ws"], "工作站（红点 = 操作员）"), (COL["desk"], "办公桌"),
           (COL["lane"], "机器人主通道车道线"), (COL["door"], "门 / 外墙门洞"), (COL["col"], "柱子（0.5 m）")]
    for i, (c, t) in enumerate(leg):
        xx, yy = px + (i % 2) * 370, y + (i // 2) * 26
        d.rectangle([xx, yy + 3, xx + 26, yy + 17], fill=c, outline=(90, 96, 104))
        d.text((xx + 34, yy), t, font=F13, fill=(40, 46, 54))
    tmp = out + ".tmp.png"
    im.save(tmp)
    os.replace(tmp, out)
    print("saved", out, im.size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "布局规划", "28栋1F分区示意_%s.png" % datetime.date.today().strftime("%Y%m%d")))
