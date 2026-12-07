# -*- coding: utf-8 -*-
"""楼上送料重算（2026-12-01）：按生产部《物料周转统计（261201)》各车间每日来料，
换成标准料箱 600×400×300 和标准卡板 1200×1000 以后，重算各路线的量。

用法：python -X utf8 模型/make_feed_recalc.py <输出 xlsx 路径>
（Python 写出的 xlsx 在本机是密文，交付前要用 node → PowerShell 另存明文。）

表里公式引用「参数」页，改黄色格子 Excel 会自己重算；「结论」页的数字是脚本按同一套公式算好写进去的，
改了参数要重跑脚本。
"""
import sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

OUT = sys.argv[1] if len(sys.argv) > 1 else "楼上送料重算_20261201.xlsx"

# ---------------------------------------------------------------- 参数
# key: (行, 名称, 值, 单位, 来源 / 说明, 是否可改)
P = {}
PARAMS = [
    ("H_PROD", "生产送料时长", 10, "小时/天", "来料表每天箱数 ÷ 节拍 ≈ 7–10 小时（28栋2F 500 箱 ÷ 50 = 10），按 10 小时", True),
    ("H_WH", "仓库作业时长", 16, "小时/天", "两班（11-12 定的口径）", True),
    ("TOTE_PER_CRATE", "每个旧周转箱折成标准料箱", 2.0, "个", "旧箱外尺寸 0.7×0.5×0.4 = 140 L，标准料箱 0.6×0.4×0.3 = 72 L，约 1.9 个，取 2；按体积估，实际每箱装几个要生产试装", True),
    ("PAL_L", "标准卡板长", 1.2, "m", "1200×1000", True),
    ("PAL_W", "标准卡板宽", 1.0, "m", "", True),
    ("PAL_T", "托盘自身高", 0.15, "m", "估计值", True),
    ("H_RACK", "进货架的整托限高（含托盘）", 1.2, "m", "托盘货架三层，横梁 0 / 1.4 / 2.7 m，每层净空约 1.2 m", True),
    ("H_DIRECT", "直送楼上的整托限高（含托盘）", 1.8, "m", "建议值：不进货架，收货检验后直接上楼", True),
    ("SHARE_A", "原包材托中 1.2×1×1.87 那种的占比", 0.5, "", "表里列了两种包材托，各占多少没写，按一半", True),
    ("LIFT_STD", "货梯每趟装标准托", 2, "托", "轿厢约 2.79×2.65 m（26栋装修图轿厢符号量的，28栋按同样），门宽约 1.5 m", True),
    ("LIFT_PAD", "货梯每趟装大垫托", 1, "托", "2.0×1.4 托一趟一托", True),
    ("LIFT_MIN", "货梯每趟往返", 6, "分钟", "估计值（叫梯、进出、上下）", True),
    ("ROLLS_TRIP", "每趟布卷", 5, "卷", "估计值（卷料推车）", True),
    ("EMPTY_TRIP", "空托盘回收每趟", 20, "个", "估计值（每摞 10 个，一趟 2 摞）", True),
    ("JACK_V", "地牛走速", 1.0, "m/s", "估计值", True),
    ("HANDLE_MIN", "每托装卸", 2, "分钟", "估计值", True),
    ("ROUTE_OUT", "去 26栋 室外路线单程", 89, "m", "现行平面图上 28栋 备料区 → 西北卷帘门 → 室外 → 26栋 西北卷帘门 → 26栋 货梯", True),
    ("FG28", "28栋2F 成品下楼", 15.7, "托/天", "金蝶 2025-11~2026-10 估算（每托 27 箱）；是全公司口径，只能当上限", True),
    ("FG26", "26栋 成品下楼", 16.8, "托/天", "同上（26栋2F 8.8 + 26栋3F 8.0）", True),
    ("ACR_CAP", "仓储机器人出库能力", 110, "箱/小时", "现行布局仿真约 90–115", True),
    ("KD_RETR", "金蝶出库取箱", 990, "次/天", "金蝶 9–10 月，同料号当天合并成一次（11-12 口径）", True),
    ("SIM_KIT26", "仿真里去 26栋 的齐套箱", 2.3, "箱/小时", "现行仿真设定（kit26）", True),
    ("FLOOR_K", "地面放托的通道系数", 1.5, "", "托盘占地 × 1.5 ≈ 含过道", True),
    ("STAGE26", "26栋2F 物料暂放（裁切）现有面积", 33.2, "㎡", "现行三维页数据", True),
    ("PK_POS", "28栋1F 大件包材托位", 63, "个", "三层托盘货架（11-27 现行）", True),
    ("FORK_MIN", "叉车机器人每托次", 3, "分钟", "估计值（11-18 同口径）", True),
    ("ROLL_RACK", "卷料架占地", 2.25, "㎡/个", "来料表 1.5×1.5×1.5 m", True),
]
DERIVED = [
    ("VOL_A", "原包材托 1.2×1×1.87 货物体积", "=1.2*1.0*(1.87-{PAL_T})", "m³"),
    ("VOL_B", "原包材托 1.3×1.24×2.0 货物体积", "=1.3*1.24*(2.0-{PAL_T})", "m³"),
    ("VOL_AVG", "原包材托平均货物体积", "={SHARE_A}*{VOL_A}+(1-{SHARE_A})*{VOL_B}", "m³"),
    ("VOL_DIRECT", "标准直送托货物体积", "={PAL_L}*{PAL_W}*({H_DIRECT}-{PAL_T})", "m³"),
    ("VOL_RACK", "标准进货架托货物体积", "={PAL_L}*{PAL_W}*({H_RACK}-{PAL_T})", "m³"),
    ("K_PACK_DIRECT", "1 个原包材托 = 几个直送托", "={VOL_AVG}/{VOL_DIRECT}", "托"),
    ("K_PACK_RACK", "1 个原包材托 = 几个进货架托", "={VOL_AVG}/{VOL_RACK}", "托"),
    ("K_CTRL", "1 个原控制盒料托（1.4 m）= 几个进货架托", "=(1.4-{PAL_T})/({H_RACK}-{PAL_T})", "托"),
]

# ---------------------------------------------------------------- 来料（原表照抄，单位整理）
SRC = [  # 楼层, 车间, 物料, 托低, 托高, 箱/天, 尺寸原文, 节拍原文, 备注
    ("28栋2F", "包装车间", "彩盒、纸箱等包材", 10, 15, 300, "托 1.2×1×1.87 m；托 1.3×1.24×2.0 m", "约 50 箱/小时（包装 + 组装）", ""),
    ("28栋2F", "组装车间", "硅胶类半成品、硅胶面罩透明硅胶", 10, 12, 200, "周转箱 0.7×0.5×0.4 m；托 1.2×1.0×1.5 m", "同上", "原表写「1.2*01*1.5米」，按 1.2×1.0×1.5 读"),
    ("26栋2F", "治疗垫 / 车缝 / 绣花车间", "裁切布料、魔术贴", None, None, None, "卷料架 1.5×1.5×1.5 m", "约 15~20 箱/小时（四行合计）", "每天 5~10 卷"),
    ("26栋2F", "治疗垫 / 车缝 / 绣花车间", "大型治疗垫类", 3, 4, 50, "托 2.0×1.4×0.5 m", "同上", "原表写「2米*1.4*50cm米」"),
    ("26栋2F", "治疗垫 / 车缝 / 绣花车间", "中型治疗垫类", 3, 4, 40, "托 1.3×1.0×0.8 m", "同上", ""),
    ("26栋2F", "治疗垫 / 车缝 / 绣花车间", "控制盒外壳、电池、主板等", 3, 4, 50, "托 1.2×1.0×1.4 m", "同上", ""),
    ("26栋3F", "包装车间", "彩盒、纸箱等包材", 10, 15, 300, "托 1.2×1×1.87 m；托 1.3×1.24×2.0 m", "约 50 箱/小时（包装 + 组装）", "这一行和 6 张照片与 28栋2F 完全相同，待确认"),
    ("26栋3F", "组装车间", "包胶后半成品、塑料外壳等", 7, 8, 200, "周转箱 0.7×0.5×0.4 m；托 1.2×1.1×2.0 m、1.2×1.0×1.5 m", "同上", ""),
]
ROLLS = (5, 10)

# ---------------------------------------------------------------- Python 同口径计算（写「结论」页、给核对用）
V = {k: v for k, _, v, _, _, _ in PARAMS}
V["VOL_A"] = 1.2 * 1.0 * (1.87 - V["PAL_T"])
V["VOL_B"] = 1.3 * 1.24 * (2.0 - V["PAL_T"])
V["VOL_AVG"] = V["SHARE_A"] * V["VOL_A"] + (1 - V["SHARE_A"]) * V["VOL_B"]
V["VOL_DIRECT"] = V["PAL_L"] * V["PAL_W"] * (V["H_DIRECT"] - V["PAL_T"])
V["VOL_RACK"] = V["PAL_L"] * V["PAL_W"] * (V["H_RACK"] - V["PAL_T"])
V["K_PACK_DIRECT"] = V["VOL_AVG"] / V["VOL_DIRECT"]
V["K_PACK_RACK"] = V["VOL_AVG"] / V["VOL_RACK"]
V["K_CTRL"] = (1.4 - V["PAL_T"]) / (V["H_RACK"] - V["PAL_T"])


def calc():
    c = {}
    for i, lo_hi in ((0, 0), (1, 1)):
        k = ("lo", "hi")[i]
        pk28 = SRC[0][3 + i] * V["K_PACK_DIRECT"]
        pk26 = SRC[6][3 + i] * V["K_PACK_DIRECT"]
        ctrl = SRC[5][3 + i] * V["K_CTRL"]
        pads = SRC[3][3 + i] + SRC[4][3 + i]
        rolls = ROLLS[i]
        tote28 = SRC[1][5] * V["TOTE_PER_CRATE"]
        tote26 = SRC[7][5] * V["TOTE_PER_CRATE"]
        std26 = pk26 + ctrl
        lift28 = pk28 / V["LIFT_STD"] + V["FG28"] / V["LIFT_STD"] + pk28 / V["EMPTY_TRIP"]
        lift26 = std26 / V["LIFT_STD"] + pads / V["LIFT_PAD"] + rolls / V["ROLLS_TRIP"] + V["FG26"] / V["LIFT_STD"] + (std26 + pads) / V["EMPTY_TRIP"]
        jack_trips = std26 + pads + rolls / V["ROLLS_TRIP"]
        jack_min = 2 * V["ROUTE_OUT"] / V["JACK_V"] / 60 + V["HANDLE_MIN"]
        pk_rack = (SRC[0][3 + i] + SRC[6][3 + i]) * V["K_PACK_RACK"]
        pk_direct = (SRC[0][3 + i] + SRC[6][3 + i]) * V["K_PACK_DIRECT"]
        c[k] = dict(
            asis28=SRC[0][3 + i] + SRC[1][3 + i], asis26=SRC[3][3 + i] + SRC[4][3 + i] + SRC[5][3 + i] + SRC[6][3 + i] + SRC[7][3 + i],
            pk28=pk28, pk26=pk26, ctrl=ctrl, pads=pads, rolls=rolls, tote28=tote28, tote26=tote26, std26=std26,
            lift28=lift28, lift28h=lift28 * V["LIFT_MIN"] / 60, lift26=lift26, lift26h=lift26 * V["LIFT_MIN"] / 60,
            jack_trips=jack_trips, jack_h=jack_trips * jack_min / 60,
            acr16=(tote28 + tote26 + V["KD_RETR"]) / V["H_WH"], acr10=(tote28 + tote26 + V["KD_RETR"]) / V["H_PROD"],
            semi16=(tote28 + tote26) / V["H_WH"],
            pk_rack=pk_rack, pk_rack_days=V["PK_POS"] / pk_rack, fork_h=2 * pk_rack * V["FORK_MIN"] / 60,
            pk_direct=pk_direct,
            floor28=pk28 * V["PAL_L"] * V["PAL_W"] * V["FLOOR_K"], floor26=pk26 * V["PAL_L"] * V["PAL_W"] * V["FLOOR_K"],
            stage26=(SRC[3][3 + i] * 2.0 * 1.4 + SRC[4][3 + i] * 1.3 * 1.0 + ctrl * V["PAL_L"] * V["PAL_W"]) * V["FLOOR_K"] + (1 + i) * V["ROLL_RACK"],
        )
    return c


C = calc()

# ---------------------------------------------------------------- 样式
F_HEAD = PatternFill("solid", fgColor="2D5566")
F_SUB = PatternFill("solid", fgColor="DCE6EA")
F_IN = PatternFill("solid", fgColor="FFF2B3")
F_KEY = PatternFill("solid", fgColor="F6E3E0")
WHITE = Font(color="FFFFFF", bold=True)
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14)
THIN = Side(style="thin", color="B7C3C8")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def head(ws, row, labels, widths=None):
    for j, t in enumerate(labels, 1):
        c = ws.cell(row, j, t)
        c.fill, c.font, c.alignment, c.border = F_HEAD, WHITE, CENTER, BOX
    if widths:
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w


def box(ws, r0, r1, c0, c1, fmt=None):
    for r in range(r0, r1 + 1):
        for cc in range(c0, c1 + 1):
            cell = ws.cell(r, cc)
            cell.border = BOX
            if cell.alignment is None or not cell.alignment.wrap_text:
                cell.alignment = WRAP
            if fmt and isinstance(cell.value, (int, float, str)) and (not isinstance(cell.value, str) or cell.value.startswith("=")):
                cell.number_format = fmt


wb = Workbook()

# ================================================================ 参数
wp = wb.active
wp.title = "参数"
wp["A1"] = "参数（黄色格子可改，其余页的公式跟着变）"
wp["A1"].font = TITLE
head(wp, 2, ["参数", "值", "单位", "来源 / 说明"], [34, 10, 10, 90])
r = 3
for key, label, val, unit, note, _ in PARAMS:
    wp.cell(r, 1, label)
    wp.cell(r, 2, val).fill = F_IN
    wp.cell(r, 3, unit)
    wp.cell(r, 4, note)
    P[key] = f"参数!$B${r}"
    r += 1
box(wp, 3, r - 1, 1, 4)
r += 1
wp.cell(r, 1, "推算（不用改）").font = BOLD
r += 1
head(wp, r, ["推算", "值", "单位", "公式"])
r += 1
d0 = r
for key, label, f, unit in DERIVED:
    P[key] = f"参数!$B${r}"
    r += 1
r = d0
for key, label, f, unit in DERIVED:
    formula = f.format(**P)
    wp.cell(r, 1, label)
    wp.cell(r, 2, formula).number_format = "0.00"
    wp.cell(r, 3, unit)
    wp.cell(r, 4, formula.replace("参数!", "").replace("$", ""))
    r += 1
box(wp, d0, r - 1, 1, 4)
for rr in range(3, r):
    if isinstance(wp.cell(rr, 2).value, float):
        wp.cell(rr, 2).number_format = "0.00"

# ================================================================ 来料（生产部 12-01）
wr = wb.create_sheet("来料（生产部）")
wr["A1"] = "各车间物料数量统计（生产部 2026-12-01，原表照录，尺寸写法统一）"
wr["A1"].font = TITLE
head(wr, 2, ["楼层", "车间", "物料", "托/天（低）", "托/天（高）", "箱/天", "外箱 / 托尺寸", "节拍（原表）", "备注"],
     [9, 22, 28, 10, 10, 8, 40, 26, 40])
SRC_ROW = {}
for i, s in enumerate(SRC):
    rr = 3 + i
    SRC_ROW[i] = rr
    for j, v in enumerate(s, 1):
        wr.cell(rr, j, v)
wr.cell(3 + 2, 4, None)
wr.cell(3 + 2, 9, "每天 5~10 卷")
box(wr, 3, 2 + len(SRC), 1, 9)
wr.cell(4 + len(SRC), 1, "合计").font = BOLD
wr.cell(4 + len(SRC), 4, f"=SUM(D3:D{2 + len(SRC)})")
wr.cell(4 + len(SRC), 5, f"=SUM(E3:E{2 + len(SRC)})")
wr.cell(4 + len(SRC), 6, f"=SUM(F3:F{2 + len(SRC)})")
wr.cell(4 + len(SRC), 9, "另加布料 5~10 卷")
box(wr, 4 + len(SRC), 4 + len(SRC), 1, 9)


def S(i, col):  # 来料表某行某列的引用
    return f"'来料（生产部）'!${col}${SRC_ROW[i]}"


# ================================================================ 重算
wc = wb.create_sheet("重算（按楼层）")
wc["A1"] = "换成标准料箱 600×400×300、标准卡板 1200×1000 以后每天的量"
wc["A1"].font = TITLE
wc["A2"] = "包材按「收货检验后直送楼上、≤1.8 m」算；进货架的方案见下面「包材两种走法」。低 / 高 = 来料表的区间。"
head(wc, 3, ["楼层", "物料", "原托/天 低", "原托/天 高", "原箱/天", "换成", "标准料箱/天", "标准托/天 低", "标准托/天 高",
             "大垫托/天 低", "大垫托/天 高", "布卷/天 低", "布卷/天 高", "去向"],
     [9, 26, 9, 9, 8, 40, 10, 10, 10, 10, 10, 9, 9, 52])
ROWS = [
    # 楼层, 物料, src idx, 换成, 料箱公式, 标准托 lo/hi 公式, 大垫 lo/hi, 卷 lo/hi, 去向
    ("28栋2F", "彩盒、纸箱等包材", 0, "1200×1000 卡板，含托盘 ≤1.8 m；收货检验后直送楼上", None,
     (f"={S(0,'D')}*{P['K_PACK_DIRECT']}", f"={S(0,'E')}*{P['K_PACK_DIRECT']}"), None, None, "28栋 货梯 → 28栋2F 包装车间"),
    ("28栋2F", "硅胶类半成品、面罩透明硅胶", 1, "600×400×300 标准料箱（换掉 0.7×0.5×0.4 周转箱）", f"={S(1,'F')}*{P['TOTE_PER_CRATE']}",
     None, None, None, "仓储机器人货架 → 28栋 垂直输送机 → 2F 天车到线头"),
    ("26栋2F", "裁切布料、魔术贴", 2, "卷料推车 / 卷料架，不换", None, None, None, (str(ROLLS[0]), str(ROLLS[1])),
     "去 26栋 → 26栋 货梯 → 2F 物料暂放（裁切）"),
    ("26栋2F", "大型治疗垫类", 3, "原托 2.0×1.4 m 不换（产品本身 2 m 长）", None, None, (f"={S(3,'D')}", f"={S(3,'E')}"), None,
     "去 26栋 → 26栋 货梯（一趟一托）→ 2F"),
    ("26栋2F", "中型治疗垫类", 4, "原托 1.3×1.0 m 不换（产品 1.3 m 长）", None, None, (f"={S(4,'D')}", f"={S(4,'E')}"), None,
     "去 26栋 → 26栋 货梯 → 2F"),
    ("26栋2F", "控制盒外壳、电池、主板等", 5, "1200×1000 卡板，含托盘 ≤1.2 m（外箱能进 600×400 的改走料箱）", None,
     (f"={S(5,'D')}*{P['K_CTRL']}", f"={S(5,'E')}*{P['K_CTRL']}"), None, None, "去 26栋 → 26栋 货梯 → 2F"),
    ("26栋3F", "彩盒、纸箱等包材", 6, "1200×1000 卡板，含托盘 ≤1.8 m；收货检验后直送楼上", None,
     (f"={S(6,'D')}*{P['K_PACK_DIRECT']}", f"={S(6,'E')}*{P['K_PACK_DIRECT']}"), None, None, "去 26栋 → 26栋 货梯 → 3F 包装车间2"),
    ("26栋3F", "包胶后半成品、塑料外壳等", 7, "600×400×300 标准料箱（换掉 0.7×0.5×0.4 周转箱）", f"={S(7,'F')}*{P['TOTE_PER_CRATE']}",
     None, None, None, "仓储机器人货架 → 连廊输送线下层 → AMR → 26栋 垂直输送机 → 3F 天车"),
]
r = 4
ROW_OF = {}
for fl, name, si, to, tote, std, pad, roll, dest in ROWS:
    ROW_OF[si] = r
    wc.cell(r, 1, fl)
    wc.cell(r, 2, name)
    if SRC[si][3] is not None:
        wc.cell(r, 3, f"={S(si,'D')}")
        wc.cell(r, 4, f"={S(si,'E')}")
    if SRC[si][5] is not None:
        wc.cell(r, 5, f"={S(si,'F')}")
    wc.cell(r, 6, to)
    wc.cell(r, 7, tote if tote else 0)
    wc.cell(r, 8, std[0] if std else 0)
    wc.cell(r, 9, std[1] if std else 0)
    wc.cell(r, 10, pad[0] if pad else 0)
    wc.cell(r, 11, pad[1] if pad else 0)
    wc.cell(r, 12, int(roll[0]) if roll else 0)
    wc.cell(r, 13, int(roll[1]) if roll else 0)
    wc.cell(r, 14, dest)
    r += 1
last = r - 1
box(wc, 4, last, 1, 14, "0.0")
r += 0
TOT = {}
for lab, rows in (("合计 28栋", [ROW_OF[0], ROW_OF[1]]), ("合计 26栋", [ROW_OF[i] for i in (2, 3, 4, 5, 6, 7)]), ("合计", list(range(4, last + 1)))):
    TOT[lab] = r
    wc.cell(r, 1, lab).font = BOLD
    for col in (3, 4, 5, 7, 8, 9, 10, 11, 12, 13):
        L = get_column_letter(col)
        wc.cell(r, col, "=" + "+".join(f"{L}{x}" for x in rows)).font = BOLD
    wc.cell(r, 1).fill = F_SUB
    r += 1
box(wc, TOT["合计 28栋"], r - 1, 1, 14, "0.0")
for rr in range(TOT["合计 28栋"], r):
    for cc in range(1, 15):
        wc.cell(rr, cc).fill = F_SUB

# 包材两种走法
r += 1
wc.cell(r, 1, "包材两种走法（28栋2F + 26栋3F 合计）").font = BOLD
r += 1
head(wc, r, ["", "走法", "托/天 低", "托/天 高", "", "说明"])
wc.merge_cells(start_row=r, start_column=6, end_row=r, end_column=14)
r += 1
PK_A = r
wc.cell(r, 2, "① 进 28栋1F 大件包材货架（≤1.2 m）")
wc.cell(r, 3, f"=({S(0,'D')}+{S(6,'D')})*{P['K_PACK_RACK']}")
wc.cell(r, 4, f"=({S(0,'E')}+{S(6,'E')})*{P['K_PACK_RACK']}")
wc.cell(r, 6, "托变矮，托数约翻倍；每托上架、下架各一次叉车机器人")
r += 1
wc.cell(r, 2, "　63 托位能放几天")
wc.cell(r, 3, f"={P['PK_POS']}/D{PK_A}")
wc.cell(r, 4, f"={P['PK_POS']}/C{PK_A}")
wc.cell(r, 6, "天（按每天用量）")
r += 1
wc.cell(r, 2, "　叉车机器人多忙几小时/天")
wc.cell(r, 3, f"=2*C{PK_A}*{P['FORK_MIN']}/60")
wc.cell(r, 4, f"=2*D{PK_A}*{P['FORK_MIN']}/60")
wc.cell(r, 6, "小时（上架 + 下架，每托次按参数分钟算；成品本来已占它约 3.4–5.8 小时）")
r += 1
PK_B = r
wc.cell(r, 2, "② 收货检验后直送楼上（≤1.8 m）【建议】")
wc.cell(r, 3, f"=({S(0,'D')}+{S(6,'D')})*{P['K_PACK_DIRECT']}")
wc.cell(r, 4, f"=({S(0,'E')}+{S(6,'E')})*{P['K_PACK_DIRECT']}")
wc.cell(r, 6, "不进货架、不占叉车机器人；楼上包装车间要划一块放一天的包材（见「路线负荷」）；63 托位留给零星包材和缓冲")
for rr in range(PK_A, r + 1):
    wc.merge_cells(start_row=rr, start_column=6, end_row=rr, end_column=14)
box(wc, PK_A, r, 2, 14, "0.0")

# ================================================================ 路线负荷
wl = wb.create_sheet("路线负荷")
wl["A1"] = "各路线每天 / 每小时的量（按「重算」页 + 参数）"
wl["A1"].font = TITLE
head(wl, 2, ["路线", "项目", "低", "高", "单位", "怎么算的"], [22, 34, 10, 10, 10, 70])
T28, T26, TA = TOT["合计 28栋"], TOT["合计 26栋"], TOT["合计"]
RC = "'重算（按楼层）'!"
L = []  # (路线, 项目, 低, 高, 单位, 说明, key)


def add(route, item, lo, hi, unit, note, key=None, hl=False):
    L.append((route, item, lo, hi, unit, note, key, hl))


add("28栋 货梯", "上楼标准托（包材）", f"={RC}H{T28}", f"={RC}I{T28}", "托/天", "", "u28")
add("", "下楼成品托", f"={P['FG28']}", f"={P['FG28']}", "托/天", "金蝶估算，上限")
add("", "货梯趟数", "={u28}/{LS}+{FG28}/{LS}+{u28}/{ET}", "={u28h}/{LS}+{FG28}/{LS}+{u28h}/{ET}", "趟/天", "上楼、下楼每趟 2 托，空托盘每趟 20 个", "t28")
add("", "货梯忙", "={t28}*{LM}/60", "={t28h}*{LM}/60", "小时/天", "", None, True)
add("26栋 货梯", "上楼标准托（包材 + 控制盒料）", f"={RC}H{T26}", f"={RC}I{T26}", "托/天", "", "u26")
add("", "上楼大垫托", f"={RC}J{T26}", f"={RC}K{T26}", "托/天", "一趟一托", "p26")
add("", "上楼布卷", f"={RC}L{T26}", f"={RC}M{T26}", "卷/天", "", "r26")
add("", "下楼成品托", f"={P['FG26']}", f"={P['FG26']}", "托/天", "金蝶估算，上限")
add("", "货梯趟数", "={u26}/{LS}+{p26}/{LP}+{r26}/{RT}+{FG26}/{LS}+({u26}+{p26})/{ET}",
    "={u26h}/{LS}+{p26h}/{LP}+{r26h}/{RT}+{FG26}/{LS}+({u26h}+{p26h})/{ET}", "趟/天", "", "t26")
add("", "货梯忙", "={t26}*{LM}/60", "={t26h}*{LM}/60", "小时/天", "", None, True)
add("去 26栋（地牛，室外）", "地牛趟数", "={u26}+{p26}+{r26}/{RT}", "={u26h}+{p26h}+{r26h}/{RT}", "趟/天", "一趟一托（布卷一车 5 卷）", "j26")
add("", "每趟用时（不含坐货梯）", f"=2*{P['ROUTE_OUT']}/{P['JACK_V']}/60+{P['HANDLE_MIN']}", f"=2*{P['ROUTE_OUT']}/{P['JACK_V']}/60+{P['HANDLE_MIN']}", "分钟", "来回 2 × 89 m ÷ 速度 + 装卸", "jm")
add("", "搬运工时", "={j26}*{jm}/60", "={j26h}*{jmh}/60", "小时/天", "原方案按金蝶估约 10 趟/天（约 1 小时）", None, True)
add("28栋 垂直输送机 + 2F 天车", "满箱上楼", f"={RC}G{ROW_OF[1]}", f"={RC}G{ROW_OF[1]}", "箱/天", "空箱同数下楼", "v28")
add("", "按生产 10 小时送", "={v28}/{HP}", "={v28h}/{HP}", "箱/小时", "", None, True)
add("", "按仓库 16 小时送", "={v28}/{HW}", "={v28h}/{HW}", "箱/小时", "楼上线边要先备料")
add("去 26栋 料箱（AMR 回程）", "满箱", f"={RC}G{ROW_OF[7]}", f"={RC}G{ROW_OF[7]}", "箱/天", "连廊输送线下层 → AMR → 26栋 垂直输送机 → 3F 天车", "k26")
add("", "按生产 10 小时送", "={k26}/{HP}", "={k26h}/{HP}", "箱/小时", "", "k10", True)
add("", "按仓库 16 小时送", "={k26}/{HW}", "={k26h}/{HW}", "箱/小时", "", "k16")
add("", "是现行仿真设定的几倍", "={k16}/{SK}", "={k10h}/{SK}", "倍", "低 = 16 小时，高 = 10 小时", None, True)
add("仓储机器人出库", "本表两层半成品", f"={RC}G{TA}", f"={RC}G{TA}", "箱/天", "", "a1")
add("", "加金蝶其余取箱（上限）", "={a1}+{KD}", "={a1h}+{KD}", "箱/天", "金蝶 990 次/天可能已含一部分半成品，所以是上限", "a2")
add("", "按仓库 16 小时", "={a2}/{HW}", "={a2h}/{HW}", "箱/小时", "仿真能力约 110 箱/小时", None, True)
add("", "只在生产 10 小时内出", "={a2}/{HP}", "={a2h}/{HP}", "箱/小时", "超过能力 → 仓库必须两班提前备料")
add("楼上包装车间", "28栋2F 一天包材占地", f"={RC}H{ROW_OF[0]}*{P['PAL_L']}*{P['PAL_W']}*{P['FLOOR_K']}",
    f"={RC}I{ROW_OF[0]}*{P['PAL_L']}*{P['PAL_W']}*{P['FLOOR_K']}", "㎡", "直送托 × 1.2 ㎡ × 通道系数；现行包装车间里没有划包材暂放区", None, True)
add("", "26栋3F 一天包材占地", f"={RC}H{ROW_OF[6]}*{P['PAL_L']}*{P['PAL_W']}*{P['FLOOR_K']}",
    f"={RC}I{ROW_OF[6]}*{P['PAL_L']}*{P['PAL_W']}*{P['FLOOR_K']}", "㎡", "同上", None, True)
add("26栋2F 物料暂放", "放一天的料要多少", f"=({RC}J{ROW_OF[3]}*2.0*1.4+{RC}J{ROW_OF[4]}*1.3*1.0+{RC}H{ROW_OF[5]}*{P['PAL_L']}*{P['PAL_W']})*{P['FLOOR_K']}+1*{P['ROLL_RACK']}",
    f"=({RC}K{ROW_OF[3]}*2.0*1.4+{RC}K{ROW_OF[4]}*1.3*1.0+{RC}I{ROW_OF[5]}*{P['PAL_L']}*{P['PAL_W']})*{P['FLOOR_K']}+2*{P['ROLL_RACK']}",
    "㎡", "大垫 2.0×1.4、中垫 1.3×1.0、控制盒料 1.2×1.0，× 通道系数，加 1~2 个卷料架", None, True)
add("", "现有面积", f"={P['STAGE26']}", f"={P['STAGE26']}", "㎡", "")

# 行号
KEYROW = {}
for i, it in enumerate(L):
    if it[6]:
        KEYROW[it[6]] = 3 + i
sub = dict(LS=P["LIFT_STD"], LP=P["LIFT_PAD"], ET=P["EMPTY_TRIP"], LM=P["LIFT_MIN"], RT=P["ROLLS_TRIP"], FG28=P["FG28"], FG26=P["FG26"],
           HP=P["H_PROD"], HW=P["H_WH"], SK=P["SIM_KIT26"], KD=P["KD_RETR"])
for k, rr in KEYROW.items():
    sub[k] = f"C{rr}"
    sub[k + "h"] = f"D{rr}"
for i, (route, item, lo, hi, unit, note, key, hl) in enumerate(L):
    rr = 3 + i
    wl.cell(rr, 1, route).font = BOLD
    wl.cell(rr, 2, item)
    wl.cell(rr, 3, lo.format(**sub))
    wl.cell(rr, 4, hi.format(**sub))
    wl.cell(rr, 5, unit)
    wl.cell(rr, 6, note)
    if hl:
        for cc in (2, 3, 4, 5):
            wl.cell(rr, cc).fill = F_KEY
box(wl, 3, 2 + len(L), 1, 6, "0.0")
LROW = {it[1] + "|" + str(i): 3 + i for i, it in enumerate(L)}

# ================================================================ 待确认
wq = wb.create_sheet("待确认")
wq["A1"] = "要生产 / 仓库 / 供应商确认的事"
wq["A1"].font = TITLE
head(wq, 2, ["#", "问题", "影响什么", "问谁"], [4, 70, 50, 14])
QS = [
    ("生产每天几个小时、几班？来料表的节拍按约 10 小时算出来，仓库按两班 16 小时。", "每小时送料量差 1.6 倍；楼上线边要备几小时的料", "生产部"),
    ("26栋3F 包装车间那一行和 6 张照片与 28栋2F 完全一样，是实际数还是照抄的？", "26栋 托数、货梯、去 26栋 的趟数", "生产部"),
    ("「1.2*01*1.5米」是不是 1.2×1.0×1.5 m；「2米*1.4*50cm米」是不是 2.0×1.4×0.5 m？", "托尺寸", "生产部"),
    ("硅胶类半成品、包胶后半成品、塑料外壳是不是 26栋1F 注塑出来的？", "如果是，26栋3F 那 400 箱/天可以从注塑直接上 26栋 楼上，不用绕 28栋 仓库一圈", "生产部 / 注塑部"),
    ("旧周转箱换成 600×400×300 标准料箱后，每箱装多少？（表里按体积折 2 个）有没有放不下的长件（例如 MJ-66C 面罩单件 586.7 mm，料箱内长约 560 mm）？", "料箱数、仓储机器人和天车的量；长件要另定箱型", "生产部 / 仓库"),
    ("控制盒外壳、电池、主板的外箱尺寸？能放进 600×400 料箱的就改走仓储机器人；电池放电池仓", "26栋2F 的托数", "仓库 / 采购"),
    ("包材供应商能不能按 1200×1000 卡板、含托盘 ≤1.8 m（直送楼上）或 ≤1.2 m（进货架）交货？", "包材走哪种方案", "采购"),
    ("货梯轿厢实际尺寸、载重、门宽（表里按装修图轿厢符号约 2.79×2.65 m、门约 1.5 m）", "每趟装几托；2.0×1.4 的大垫托过 1.5 m 门两边只剩 5 cm", "装修公司 / 物业"),
    ("大型治疗垫 2.0×1.4 托过不了 28栋 检修门（1.25 m），去 26栋 只能走室外；室外那段要不要加雨棚？", "去 26栋 的路线", "生产部 / 行政"),
    ("货梯每趟 6 分钟、地牛 1 m/s、每托装卸 2 分钟、托盘自身 0.15 m 都是估计值", "货梯忙几小时、搬运工时", "仓库"),
]
for i, (q, a, w) in enumerate(QS, 1):
    wq.cell(2 + i, 1, i)
    wq.cell(2 + i, 2, q)
    wq.cell(2 + i, 3, a)
    wq.cell(2 + i, 4, w)
box(wq, 3, 2 + len(QS), 1, 4)

# ================================================================ 结论（放第一页）
ws = wb.create_sheet("结论", 0)
ws.column_dimensions["A"].width = 4
ws.column_dimensions["B"].width = 120
ws["B1"] = "稔田楼上送料重算（按生产部 2026-12-01 各车间物料数量统计）"
ws["B1"].font = TITLE
ws["B2"] = "数字是脚本按「参数」页的值算好写进来的；改参数后其他页会重算，这一页要重跑脚本。低~高 = 来料表的区间。"
lo, hi = C["lo"], C["hi"]


def rng(k, fmt="{:.0f}"):
    a, b = fmt.format(lo[k]), fmt.format(hi[k])
    return a if a == b else f"{a}~{b}"


LINES = [
    ("标准容器", None),
    ("料箱统一 600×400×300（单箱 ≤30 kg，和仓储机器人、输送线、天车同一规格），换掉 0.7×0.5×0.4 周转箱，按体积 1 个旧箱 ≈ 2 个标准箱。", 1),
    ("卡板统一 1200×1000：进托盘货架的含托盘 ≤1.2 m（三层货架每层净空约 1.2 m）；包材收货检验后直送楼上的可到 1.8 m。", 1),
    ("换不了的：大型治疗垫 2.0×1.4 托、中型治疗垫 1.3×1.0 托（产品本身这么长）、布卷（卷料推车 / 卷料架）。", 1),
    ("每天的量", None),
    (f"原表：28栋 {rng('asis28')} 托，26栋 {rng('asis26')} 托 + 布卷 5~10 卷。", 1),
    (f"换容器后：两层组装车间的半成品不再走托盘，变成料箱 {lo['tote28'] + lo['tote26']:.0f} 箱/天（28栋2F {lo['tote28']:.0f}、26栋3F {lo['tote26']:.0f}）。", 1),
    (f"托盘只剩：28栋 包材 {rng('pk28')} 托；26栋 包材 {rng('pk26')} + 控制盒料 {rng('ctrl')} + 大 / 中垫 {rng('pads')} 托 + 布卷 5~10 卷。", 1),
    ("各路线", None),
    (f"28栋 货梯约 {rng('lift28')} 趟/天、忙 {rng('lift28h', '{:.1f}')} 小时；26栋 货梯约 {rng('lift26')} 趟/天、忙 {rng('lift26h', '{:.1f}')} 小时（每趟 2 托、6 分钟，含成品下楼的上限）。货梯够用。", 1),
    (f"去 26栋 的地牛约 {rng('jack_trips')} 趟/天、{rng('jack_h', '{:.1f}')} 小时（不含坐货梯，坐货梯每托再加约 3 分钟），原方案按金蝶估约 10 趟、不到 1 小时。是原来的 2~3 倍，大约占半个搬运工；室外段要考虑下雨。", 1),
    (f"28栋 垂直输送机 + 2F 天车：满箱 {lo['tote28']:.0f} 箱/天，10 小时内送约 {lo['tote28'] / V['H_PROD']:.0f} 箱/小时（空箱同数下来）。天车每层 1 台够不够要供应商核。", 1),
    (f"去 26栋 的料箱（AMR 回程带到 26栋 垂直输送机）：{lo['tote26']:.0f} 箱/天 = {lo['tote26'] / V['H_WH']:.0f}~{lo['tote26'] / V['H_PROD']:.0f} 箱/小时，是现行仿真设定 2.3 箱/小时的 {lo['tote26'] / V['H_WH'] / V['SIM_KIT26']:.0f}~{lo['tote26'] / V['H_PROD'] / V['SIM_KIT26']:.0f} 倍。AMR 台数要重新仿真。", 1),
    (f"仓储机器人出库：两层半成品 {lo['tote28'] + lo['tote26']:.0f} 箱/天，加金蝶其余取箱上限合计约 {lo['acr16']:.0f} 箱/小时（16 小时），已到仿真能力约 110；如果只在生产 10 小时内出要约 {lo['acr10']:.0f} 箱/小时，做不到 → 仓库要两班、提前把料备到楼上。", 1),
    ("包材怎么走", None),
    (f"① 进 28栋1F 大件包材货架（≤1.2 m）：两层合计 {rng('pk_rack')} 托/天，63 托位只够 {hi['pk_rack_days']:.1f}~{lo['pk_rack_days']:.1f} 天，叉车机器人每天多忙 {rng('fork_h', '{:.1f}')} 小时。", 1),
    (f"② 收货检验后直送楼上（≤1.8 m）【建议】：{rng('pk_direct')} 托/天，不占货架和叉车机器人；楼上包装车间各要划约 {rng('floor28')} ㎡ 放一天的包材（现行图上没有这块）。", 1),
    ("其他", None),
    (f"26栋2F 物料暂放（裁切）现有 33 ㎡，放一天的大垫、中垫、控制盒料、布卷约要 {rng('stage26')} ㎡，偏紧。", 1),
    ("26栋3F 的半成品如果是 26栋1F 注塑出来的，可以从注塑直接上 26栋 楼上，省掉绕 28栋 仓库的那一圈（每天约 400 箱进出各一次）。", 1),
    ("估计值和要确认的事见「参数」「待确认」两页。", 1),
]
rr = 4
for text, lvl in LINES:
    c = ws.cell(rr, 2, text if lvl is None else "· " + text)
    if lvl is None:
        c.font = BOLD
        c.fill = F_SUB
    c.alignment = WRAP
    rr += 1

for w in wb.worksheets:
    w.sheet_view.showGridLines = False
    w.freeze_panes = None
wb.calculation.fullCalcOnLoad = True
wb.save(OUT)

# 给核对用：把 Python 算的关键数打出来
import json
print(json.dumps({k: {kk: round(vv, 2) for kk, vv in C[k].items()} for k in C}, ensure_ascii=False))
print("ROW_OF", ROW_OF, "TOT", TOT, "LROWS", len(L))
