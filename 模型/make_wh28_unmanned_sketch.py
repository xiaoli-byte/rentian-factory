# -*- coding: utf-8 -*-
"""28栋1F「无人 / 少人」方案草图（2026-11-10：「我希望仓库是无人/少人的，包材和成品现在都还没有智能化设备管理」→「出一版看看」）。
只是一张示意图，不改 layout.ts / warehouse_28.py，现行布局不受影响；确认方向后再进系统。
思路：成品、包材能按箱存的都进海柔 A42 料箱机器人（纸箱 300–600 × 300–400 × 高 120–600，单箱 30 kg，可定制 50）；
     整托和进不了箱的大件由 K1200 潜伏顶升（1150 × 820 × 260，1,200 kg）在地面搬；人只在收货检验、工作站、出货三处。
南区货架、南墙 AMR 区、北主通道（ly 25.35–27.55）沿用现行布局（_wms_layout_data.py）。
用法：python -X utf8 模型/make_wh28_unmanned_sketch.py
"""
import datetime
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_wh28_sketch as S          # 复用画法、字体、现行布局数据

W, X, Y, K, COL = S.W, S.X, S.Y, S.K, S.COL
OX, OY = W["WH"]["ox"], W["WH"]["oy"]
PITCH, LEVELS = W["SLOT_PITCH"], len(W["LEV"])
HL, HW = 0.875, 0.5                    # A42 半车长、半车宽
NYc, OFF = W["NY"], W["LANE_OFF"]
AISLE_S, AISLE_N = NYc - OFF - HW, NYc + OFF + HW          # 北主通道车身范围 25.35–27.55

# ---------------------------------------------------------------- 新增货架（每一面：箱子的 lx 范围、ly 起止、列数）
WEST_Y0, WEST_COLS = 12.4, 24                                # 西区：ly 12.4–24.7（原成品仓）
NORTH_Y0, NORTH_COLS = 27.9, 32                              # 北区：ly 27.9–44.2（原包材仓、工作站）
FACES = (
    [dict(blk="西区", name=n, x0=a, x1=b, y0=WEST_Y0, n=WEST_COLS) for n, a, b in
     (("Ra 东面", 2.70, 3.365), ("Rb 西面", 5.035, 5.70), ("Rb 东面", 5.70, 6.365), ("R1 西面", 8.035, 8.70))] +
    [dict(blk="北区", name=n, x0=a, x1=b, y0=NORTH_Y0, n=NORTH_COLS) for n, a, b in
     (("R4 西面", 17.055, 17.72), ("R4 东面", 17.72, 18.385), ("R5 西面", 20.055, 20.72), ("R5 东面", 20.72, 21.385),
      ("R6 西面", 23.055, 23.72), ("R6 东面", 23.72, 24.385), ("R7 西面", 26.085, 26.75))])
COLS = [[x - 0.25, y - 0.25, x + 0.25, y + 0.25] for x in W["XS"] for y in W["YB"]]
ov = lambda a, b: a[0] < b[2] - 1e-6 and b[0] < a[2] - 1e-6 and a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6


def face_cells(f):
    """这一面的箱位列（去掉压到柱子的）：[lx0, ly0, lx1, ly1]"""
    out = []
    for i in range(f["n"]):
        q = [f["x0"] + 0.03, f["y0"] + PITCH * i + 0.05, f["x1"] - 0.03, f["y0"] + PITCH * (i + 1) - 0.05]
        if not any(ov(q, c) for c in COLS):
            out.append(q)
    return out


# ---------------------------------------------------------------- 分区（局部坐标）
ZONES = [
    ("楼梯（现有）", [[0.2, 0.2, 9.2, 3.8]], "core"), ("楼梯 / 货梯（现有）", [[0.2, 46.2, 13.8, 49.8]], "core"),
    ("洗手间", [[13.8, 46.4, 18.0, 49.8]], "room"), ("电池仓 30㎡", [[18.0, 46.4, 26.8, 49.8]], "bat"),
    ("AMR 通道", [[9.2, 0.2, 14.2, 3.8]], "walk"),
    ("西墙通道 2.5 m\n（K1200、人）", [[0.2, 12.1, 2.7, 41.0]], "walk"),
    ("出货待发区\n约 12 托", [[0.2, 3.8, 8.2, 6.2], [2.7, 8.1, 8.0, 12.1]], "ship"),
    ("南侧通道", [[0.2, 6.2, 11.0, 8.1], [8.2, 3.8, 11.0, 6.2], [0.2, 8.1, 2.7, 12.1]], "walk"),
    ("整托 / 大件包材区\nK1200 · 6 托 + 2 个码托位", [[2.7, 29.8, 9.0, 34.5]], "k1200"),
    ("检验区 41㎡\n（需求 50）", [[2.7, 34.5, 9.0, 41.0]], "qc"), ("收货区 46㎡\n（需求 50）", [[0.2, 41.0, 9.0, 46.2]], "recv"),
    ("备料 / 发料区\n约 41㎡（需求 50）", [[9.0, 39.9, 14.3, 46.2], [14.3, 44.4, 18.0, 46.4]], "kit"),
    ("去电池仓的通道", [[18.0, 44.4, 26.8, 46.4]], "walk"),
    ("", [[9.0, 29.8, 12.0, 39.9]], "ws"),
]
ZC = dict(core=COL["core"], room=(222, 226, 232), bat=(246, 214, 210), walk=COL["walk"], ship=(222, 232, 214), k1200=(232, 222, 244),
          qc=(206, 224, 244), recv=(246, 226, 190), kit=(208, 236, 226), ws=(214, 236, 232))
# 工作站：5 台南北一列，机器人从东边车道往西停靠（车头朝西）
WS_Y = [30.9, 32.9, 34.9, 36.9, 38.9]              # 11-10「工作站不需要那么多空间」：间距 2.0 m，约 30 ㎡
WS_DOCK_X, WS_SHELF, WS_TABLE, WS_OP_X = 12.9, (11.4, 12.0), (10.5, 11.4), 9.95
WS_USE = ["成品出货 · 码托", "成品出货 · 码托", "备料拣选", "备料拣选", "来料 / 包材上架"]
LANES = (14.5, 16.22)                                         # 工作站车道（两条，16.22 这条同时是 R4 西面的巷道）
IDLE = [(round(3.4 + 1.25 * i, 2), 28.6) for i in range(9)]   # 待命 / 充电（车头朝北）
CHG = {0, 1, 2}


def checks(new_cells):
    """简单核对：新增货架、车道、停靠位不压柱子、不互相重叠；返回问题清单"""
    bad = []
    lanes = [("北主通道", [2.9, AISLE_S, 26.6, AISLE_N])] + [("工作站车道 %.2f" % x, [x - HW, AISLE_N, x + HW, 44.2]) for x in LANES]
    for nm, q in lanes:
        for c in COLS:
            if ov(q, c):
                bad.append("%s 里有柱子 %s" % (nm, c))
    parks = [("待命位 %d" % i, [x - HW, y - HL, x + HW, y + HL]) for i, (x, y) in enumerate(IDLE)] + \
            [("工作站 %d 停靠" % (i + 1), [WS_DOCK_X - HL, y - HW, WS_DOCK_X + HL, y + HW]) for i, y in enumerate(WS_Y)]
    for i, (n1, r1) in enumerate(parks):
        for n2, r2 in parks[i + 1:]:
            if ov(r1, r2):
                bad.append("%s 和 %s 重叠" % (n1, n2))
        for c in COLS:
            if ov(r1, c):
                bad.append("%s 压柱子" % n1)
        for nm, q in lanes:
            if ov(r1, q):
                bad.append("%s 压到 %s" % (n1, nm))
        for q in new_cells:
            if ov(r1, q):
                bad.append("%s 压到新增货架" % n1)
    # 新增货架的面之间：同一区相邻两面要么背靠背（共边），要么隔一条 ≥ 1.6 m 的巷道
    for blk in ("西区", "北区"):
        fs = sorted([f for f in FACES if f["blk"] == blk], key=lambda f: f["x0"])
        for a, b in zip(fs, fs[1:]):
            gap = b["x0"] - a["x1"]
            if 1e-6 < gap < 1.6:
                bad.append("%s %s 和 %s 之间只有 %.2f m" % (blk, a["name"], b["name"], gap))
    return bad


def main(out):
    cells = {f["name"]: face_cells(f) for f in FACES}
    new_cells = [q for v in cells.values() for q in v]
    n_west = sum(len(cells[f["name"]]) for f in FACES if f["blk"] == "西区") * LEVELS
    n_north = sum(len(cells[f["name"]]) for f in FACES if f["blk"] == "北区") * LEVELS
    n_south = W["SLOT_COUNT"] - (n_west + n_north if W.get("UNMANNED") else 0)   # 布局数据已经是无人版时，SLOT_COUNT 里含西区、北区
    total = n_south + n_west + n_north
    bad = checks(new_cells)

    im = Image.new("RGB", (S.IMG_W, S.IMG_H), (250, 250, 248))
    d = ImageDraw.Draw(im)
    d.text((S.MX, 14), "28栋 1F 仓库 ·「无人 / 少人」方案草图（%s）" % datetime.date.today().strftime("%Y-%m-%d"), font=S.F22, fill=(20, 24, 28))
    d.text((S.MX, 54), "北朝上 · 每格 1 m · 27 × 50 m · 已做进仓储系统（开关 UNMANNED）并跑过仿真；设备尺寸按海柔手册（A42 1.75 × 1.0 m、K1200 1.15 × 0.82 m）", font=S.F13, fill=(90, 96, 104))
    S.rect(d, [0.2, 0.2, 26.8, 49.8], fill=(244, 244, 240))
    # 机器人区底色：南区（现行）+ 西区 + 北主通道 + 北区 + 工作站车道
    for q in ([8.0, 3.9, 26.8, AISLE_S], [14.2, 0.2, 26.8, 3.95], [2.7, WEST_Y0, 8.7, AISLE_S], [2.7, AISLE_S, 26.8, AISLE_N],
              [2.7, AISLE_N, 13.9, 29.8], [12.5, 29.8, 26.8, 44.2], [13.9, AISLE_N, 26.8, 29.8]):
        S.rect(d, q, fill=COL["acr"])
    for name, rects, kind in ZONES:
        for q in rects:
            S.rect(d, q, fill=ZC[kind], outline=(190, 194, 200))
    # 现行南区货架箱位
    seen = set()
    for code, x, y, h in W["SLOTS"]:
        k = (round(x, 2), round(y, 2))
        if k in seen:
            continue
        seen.add(k)
        S.rect(d, [x - OX - 0.3, y - OY - 0.2, x - OX + 0.3, y - OY + 0.2], fill=COL["rack"])
    # 新增货架
    for f in FACES:
        for q in cells[f["name"]]:
            S.rect(d, q, fill=(46, 150, 120))
    # 输送线、空箱架（现行）
    I, ST = W["INBOUND"], W["STAND"]
    S.rect(d, [I["x0"], I["ly"] - 0.45, I["x1"], I["ly"] + 0.45], fill=COL["conv"])
    S.rect(d, [ST["x"] - 0.9, ST["ly"] - 0.45, ST["x"] + 0.9, ST["ly"] + 0.45], fill=(110, 116, 126))
    # 车道线
    for ly in (AISLE_S, AISLE_N):
        d.line([X(2.9), Y(ly), X(26.6), Y(ly)], fill=COL["lane"], width=2)
    for x in (LANES[0] - HW, LANES[1] + HW - 0.0):
        d.line([X(x), Y(AISLE_N), X(x), Y(44.2)], fill=COL["lane"], width=2)
    # 工作站
    for i, y in enumerate(WS_Y):
        S.rect(d, [WS_SHELF[0], y - 0.7, WS_SHELF[1], y + 0.7], fill=COL["ws"])
        S.rect(d, [WS_TABLE[0], y - 0.9, WS_TABLE[1], y + 0.9], fill=(96, 160, 150))
        S.rect(d, [WS_DOCK_X - HL, y - HW, WS_DOCK_X + HL, y + HW], outline=COL["robot"], width=2)
        d.ellipse([X(WS_OP_X) - 6, Y(y) - 6, X(WS_OP_X) + 6, Y(y) + 6], fill=(214, 64, 78))
        S.text_c(d, X(9.7), Y(y), "%d" % (i + 1), S.F13B)
    for i, (x, y) in enumerate(IDLE):
        S.rect(d, [x - HW, y - HL, x + HW, y + HL], outline=(34, 120, 74) if i in CHG else (110, 116, 126), width=2)
        if i in CHG:
            S.rect(d, [x - 0.25, y + 0.9, x + 0.25, y + 1.15], fill=(34, 120, 74))
    # K1200 托盘位示意
    for q in ([[3.0 + 1.5 * i, 30.2 + 1.4 * j, 4.2 + 1.5 * i, 31.2 + 1.4 * j] for i in range(4) for j in range(3) if j != 1 or i == 9] +
              [[3.0 + 1.4 * i, 8.5 + 1.2 * j, 4.2 + 1.4 * i, 9.5 + 1.2 * j] for i in range(3) for j in range(3)] +
              [[3.9 + 1.4 * i, 4.4, 5.1 + 1.4 * i, 5.4] for i in range(3)]):
        S.rect(d, q, fill=COL["pallet"], outline=(90, 70, 50))
    # 柱子、外墙、门
    for c in COLS:
        S.rect(d, c, fill=COL["col"])
    d.rectangle([X(0), Y(50), X(27), Y(0)], outline=COL["line"], width=5)
    for a, b, lab in ((5.07, 9.27, "西南门\n只出"), (40.73, 44.93, "西北卷帘门\n只进")):
        d.line([X(0), Y(a), X(0), Y(b)], fill=COL["door"], width=6)
        S.text_c(d, X(0) - 70, Y((a + b) / 2), lab, S.F12, fill=COL["door"])
    d.line([X(11.2), Y(0), X(14.2), Y(0)], fill=COL["door"], width=6)
    S.text_c(d, X(12.7), Y(0) + 30, "南墙 AMR 门 → 连廊 → 26栋", S.F12, fill=COL["door"])
    # 标签
    for name, rects, kind in ZONES:
        if not name:
            continue
        big = max(rects, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        S.text_c(d, X((big[0] + big[2]) / 2), Y((big[1] + big[3]) / 2), name, S.F12 if kind in ("walk", "core", "room") else S.F13B, bg=(255, 255, 255))
    S.text_c(d, X(19.0), Y(14.0), "南区货架（现行）\n%s 箱位" % format(n_south, ","), S.F14B, bg=(255, 255, 255))
    S.text_c(d, X(5.6), Y(18.5), "西区货架（新增）\n%s 箱位" % format(n_west, ","), S.F14B, bg=(255, 255, 255))
    S.text_c(d, X(21.7), Y(36.0), "北区货架（新增）\n%s 箱位" % format(n_north, ","), S.F14B, bg=(255, 255, 255))
    S.text_c(d, X(19.5), Y(NYc), "北主通道（往西延到西区）", S.F12, bg=(255, 250, 230))
    S.text_c(d, X(15.6), Y(42.6), "工作站\n车道", S.F12, bg=(255, 250, 230))
    S.text_c(d, X(8.0), Y(28.6), "充电 ×3 · 待命 ×6", S.F12, bg=(255, 255, 255))
    S.text_c(d, X(10.6), Y(40.5), "工作站 ×5 · 约 30㎡", S.F13B, bg=(255, 255, 255))
    S.text_c(d, X(19.5), Y(1.3), "AMR 排队充电 / 入库输送线（现行）", S.F12, bg=(255, 255, 255))

    # ------------------------------------------------------------ 右边说明栏
    px, y = S.MX + S.PW + 60, 100

    def title(t):
        nonlocal y
        d.text((px, y), t, font=S.F16, fill=(20, 24, 28)); y += 34

    def table(head, rows, cw, hi=()):
        nonlocal y
        xx = px
        for h, w in zip(head, cw):
            d.rectangle([xx, y, xx + w, y + 28], fill=(45, 85, 102)); d.text((xx + 6, y + 5), h, font=S.F13B, fill=(255, 255, 255)); xx += w
        y += 28
        for k, row in enumerate(rows):
            xx = px
            for t, w in zip(row, cw):
                d.rectangle([xx, y, xx + w, y + 27], fill=(232, 244, 236) if k in hi else (255, 255, 255), outline=(214, 218, 224))
                d.text((xx + 6, y + 5), t, font=S.F13B if k in hi else S.F13, fill=(20, 24, 28)); xx += w
            y += 27
        y += 14

    def para(lines, f=S.F13, fill=(60, 66, 74)):
        nonlocal y
        for t in lines:
            d.text((px, y), t, font=f, fill=fill); y += 22
        y += 10

    title("和现行布局比")
    table(["项目", "现行（11-10 真实车身版）", "这版草图"], [
        ("机器人货架箱位（8 层）", format(n_south, ","), "%s（南 %s + 西 %s + 北 %s）" % (format(total, ","), format(n_south, ","), format(n_west, ","), format(n_north, ","))),
        ("同样货架做到 10 层", format(n_south * 10 // 8, ","), "%s（要净高 ≥ 4.3 m，待核）" % format(total * 10 // 8, ",")),
        ("成品", "托盘货架 174 托位，人开堆高车", "按箱进机器人货架；整托只留地面约 20 托"),
        ("包材", "重型层板 468 货位，人进去拿", "装得进箱的进机器人货架；大件上料架"),
        ("工作站", "3 台（备料）", "5 台：2 出货码托 + 2 备料 + 1 上架"),
        ("仓里走人的地方", "包材仓、成品仓、工作站", "只有收货检验、工作站、出货三处"),
    ], [190, 240, 320], hi=(0,))
    title("箱位够不够（都是估数，缺纸箱尺寸）")
    table(["要存的东西", "估要箱位", "依据"], [
        ("小件料（电子、线材、五金、塑胶件…）", "约 3,300–4,080", "金蝶料号数；料箱加密后 3,300"),
        ("包材（A 类 468 + B / C 类约 970 个料号）", "约 1,440 起", "一料一箱起算；量大的要多箱"),
        ("成品（现在 174 托位）", "约 2,800？", "假设每托 16 箱——没有数据，要仓库给"),
        ("合计", "约 7,500–8,300", "8 层 %s 不够，10 层 %s 接近" % (format(total, ","), format(total * 10 // 8, ","))),
    ], [300, 130, 320], hi=(3,))
    title("设备（按海柔手册，台数待海柔核算）")
    para(["· 料箱机器人 A42 抱取式：仿真 6 台出库约 100 箱 / 时，加到 9、12 台也只有 100–117——瓶颈在通道，不在台数。",
          "· 潜伏顶升 K1200：仿真里 1 台只忙 4%（每小时约 2–3 托），1 台够用，另备 1 台。",
          "· 搬运 AMR A3-G（26栋 到 28栋）、入库输送线：不变。",
          "· 高位托盘无人叉车：海柔手册里没有，这版不用高位托盘货架。"])
    title("这版的问题，先说在前面")
    para(["① 备料 / 发料区只有约 41 ㎡（需求 50）；整托位从 174 降到约 20，全靠成品按箱存。",
          "② 西区、北区的巷道都是尽头式（只通北主通道），巷道长 12–16 m，效率要仿真后才知道。",
          "③ 北主通道一条横通道要供三片货架 + 5 个工作站，会车间隙只有 0.2 m，很可能要加宽或加第二条。",
          "④ 去电池仓只剩北墙根一条 2 m 通道；检验区让出西墙边 2.5 m 通道（11-10），缩到约 41 ㎡、收货区约 46 ㎡（需求各 50）。",
          "⑤ 成品纸箱要 ≤ 600 × 400 × 600、≤ 30 kg（可定制 50）才进得了；超规格的只能整托放地面。",
          "⑥ 没有价格，也没经海柔确认；货架、消防喷淋、荷载都要重新核。"])
    title("核对")
    para(["新增货架、车道、停靠位对柱子和相互位置：%s" % ("没有冲突" if not bad else "有 %d 处问题" % len(bad))] + ["  - " + b for b in bad[:8]],
         fill=(34, 120, 74) if not bad else (200, 60, 40))
    title("图例")
    for k, (c, t) in enumerate([(COL["rack"], "现行机器人货架（南区）"), ((46, 150, 120), "新增机器人货架（西区、北区）"), (COL["acr"], "机器人区（人不进）"),
                                (ZC["k1200"], "K1200 整托 / 料架区"), (COL["ws"], "工作站（红点 = 操作员）"), (COL["pallet"], "托盘位（示意）"),
                                (COL["lane"], "机器人车道线"), (COL["col"], "柱子（0.5 m）")]):
        xx, yy = px + (k % 2) * 370, y + (k // 2) * 26
        d.rectangle([xx, yy + 2, xx + 26, yy + 16], fill=c, outline=(60, 66, 74)); d.text((xx + 34, yy), t, font=S.F13, fill=(40, 46, 54))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out + ".tmp.png"); os.replace(out + ".tmp.png", out)
    print("saved", out, im.size)
    print("箱位：南 %d + 西 %d + 北 %d = %d（8 层）；10 层 %d" % (n_south, n_west, n_north, total, total * 10 // 8))
    print("核对：", "没有问题" if not bad else bad)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(S.ROOT, "布局规划", "28栋1F无人少人方案草图_%s.png" % datetime.date.today().strftime("%Y%m%d")))
