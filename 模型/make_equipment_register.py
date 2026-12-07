# -*- coding: utf-8 -*-
"""现有设备登记表（生产部填写）→ 稔田新办公楼/搬迁采购/现有设备登记表（生产部填写）.xlsx
工厂整体搬迁到稔田厂区，布局、配电、冷却水、搬迁费用都要按现有设备的真实参数来做。
四张表：填写说明、设备清单、模具清单、产量与仓储。黄色格子填写；灰色斜体为示例行（数据来自海天 Mars 5 样本，只示范格式）。
运行：python 模型/make_equipment_register.py
"""
import os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.worksheet.datavalidation import DataValidation

OUT = r"D:\稔田新办公楼\搬迁采购\现有设备登记表（生产部填写）.xlsx"
FONT = "微软雅黑"
f_norm = Font(name=FONT, size=10)
f_bold = Font(name=FONT, size=10, bold=True)
f_title = Font(name=FONT, size=14, bold=True)
f_note = Font(name=FONT, size=9, color="666666")
f_eg = Font(name=FONT, size=10, italic=True, color="808080")
fill_head = PatternFill("solid", fgColor="E8EAED")
fill_in = PatternFill("solid", fgColor="FFF2B3")
fill_eg = PatternFill("solid", fgColor="F2F2F2")
fill_sum = PatternFill("solid", fgColor="FDECEE")
thin = Side(style="thin", color="C9CCD1")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
center = Alignment(horizontal="center", vertical="center", wrap_text=True)
left = Alignment(horizontal="left", vertical="center", wrap_text=True)
N_ROWS = 80          # 设备清单预留行数
N_MOLD = 120         # 模具清单预留行数


def header(ws, row, cols, widths):
    for c, (h, w) in enumerate(zip(cols, widths), 1):
        x = ws.cell(row=row, column=c, value=h)
        x.font = f_bold
        x.fill = fill_head
        x.alignment = center
        x.border = border
        ws.column_dimensions[CL(c)].width = w
    ws.row_dimensions[row].height = 46


def add_list(ws, rng, items):
    dv = DataValidation(type="list", formula1='"%s"' % ",".join(items), allow_blank=True, showDropDown=False)
    dv.error = "请从下拉选项中选择"
    dv.errorTitle = "输入有误"
    ws.add_data_validation(dv)
    dv.add(rng)


wb = Workbook()

# ================================================================ 填写说明
ns = wb.active
ns.title = "填写说明"
notes = [
    ("凯颜集团 · 稔田厂区搬迁 · 现有设备登记表", f_title),
    ("", f_norm),
    ("为什么要填：工厂整体搬到稔田厂区，新厂的布局、配电（变压器容量）、冷却水、压缩空气和搬迁费用，都要按现有设备的真实型号、尺寸和功率来算。", f_norm),
    ("谁来填：生产部牵头，设备 / 维修主管核对参数；模具清单由模具房填写；「产量与仓储」由生产计划和仓库一起填。", f_norm),
    ("怎么填：", f_bold),
    ("1. 只在黄色格子里填写；表头、灰色示例行和「合计功率」列（公式自动计算）不用填。", f_norm),
    ("2. 每台（套）设备一行；同型号多台可以合并一行，在「数量」里填台数。", f_norm),
    ("3. 尺寸、重量、功率优先抄设备铭牌或说明书；查不到的数字格留空，在「备注」里写明（如「功率不详」），不要估。", f_norm),
    ("4. 注塑机的「高」请填含机械手在内的最高点（机械手升到最高时），这决定新厂房能不能放下。", f_norm),
    ("5. 功率 = 电机功率 + 电热功率（注塑机铭牌一般分开写，两项相加）。", f_norm),
    ("6. 「是否搬迁」选「搬迁 / 淘汰 / 待定」；「拆装要求」选是否需要原厂拆装或吊车。", f_norm),
    ("7. 每台设备拍一张铭牌照片、一张整机照片，照片文件名写在「备注」列（例如 IMM-01-铭牌.jpg）。", f_norm),
    ("8. 灰色斜体的第一行是示例（数据来自海天 Mars 5 样本 MA1600），只用来示范格式，填写时保留或删除都可以，不计入合计。", f_norm),
    ("", f_norm),
    ("填好后发回，用来：按真实设备重排两栋首层布局；计算用电负荷和变压器容量；配冷却水、压缩空气；向搬迁公司询价。", f_note),
]
for i, (t, f) in enumerate(notes, 1):
    c = ns.cell(row=i, column=1, value=t)
    c.font = f
    c.alignment = Alignment(wrap_text=True, vertical="top")
ns.column_dimensions["A"].width = 120
for i in range(3, len(notes) + 1):
    ns.row_dimensions[i].height = 22

# ================================================================ 设备清单
ws = wb.create_sheet("设备清单")
ws["A1"] = "设备清单（生产设备、辅机、检测、仓储搬运设备都填）"
ws["A1"].font = f_title
ws["A2"] = "黄色格子填写；U 列「合计功率」自动计算；最下方汇总只统计「是否搬迁」选「搬迁」的设备。第 5 行为示例。"
ws["A2"].font = f_note
ws.merge_cells("A2:U2")
cols = ["序号", "类别", "设备名称", "品牌", "型号", "规格\n（吨位 / 容量）", "数量\n（台）", "外形 长\n(m)", "宽\n(m)",
        "高 (m)\n注塑机含机械手最高点", "单台重量\n(t)", "单台功率 (kW)\n电机 + 电热", "电压\n(V)", "需要冷却水", "需要压缩空气",
        "购置年份", "现在位置\n（车间 / 区域）", "是否搬迁", "拆装要求", "备注（配套关系、照片文件名等）", "合计功率\n(kW)"]
widths = [5, 13, 16, 10, 16, 12, 7, 8, 7, 11, 9, 12, 7, 8, 8, 8, 14, 9, 13, 30, 10]
HR = 4
header(ws, HR, cols, widths)
EG = HR + 1
eg = [0, "注塑机", "卧式注塑机", "海天", "MA1600Ⅴ/570", "160 t", 1, 5.59, 1.36, None, 5.0, 33.75, 380, "是", "否", 2019,
      "注塑车间 A 区", "搬迁", "需原厂拆装", "示例：外形、重量、功率（22 kW 电机 + 11.75 kW 电热）来自海天 Mars 5 样本；样本没有含机械手的高度，所以高留空"]
for c, v in enumerate(eg, 1):
    x = ws.cell(row=EG, column=c, value=("示例" if c == 1 else v))
    x.font = f_eg
    x.fill = fill_eg
    x.border = border
    x.alignment = center if c not in (3, 20) else left
x = ws.cell(row=EG, column=21, value="=IF(AND(ISNUMBER(G%d),ISNUMBER(L%d)),G%d*L%d,\"\")" % (EG, EG, EG, EG))
x.font = f_eg
x.fill = fill_eg
x.border = border
R0 = EG + 1
LAST = R0 + N_ROWS - 1
for r in range(R0, LAST + 1):
    ws.cell(row=r, column=1, value=r - R0 + 1).alignment = center
    for c in range(1, 22):
        x = ws.cell(row=r, column=c)
        x.border = border
        x.font = f_norm
        if 2 <= c <= 20:
            x.fill = fill_in
            x.alignment = left if c in (3, 20) else center
    ws.cell(row=r, column=21, value="=IF(AND(ISNUMBER(G%d),ISNUMBER(L%d)),G%d*L%d,\"\")" % (r, r, r, r)).alignment = center
    for c, fmt in ((8, "0.00"), (9, "0.00"), (10, "0.00"), (11, "0.0"), (12, "0.00"), (21, "#,##0.0")):
        ws.cell(row=r, column=c).number_format = fmt
CATS = ["注塑机", "取件机械手", "干燥机", "模温机", "冷水机", "冷却塔", "空压机", "储气罐/冷干机", "粉碎机", "中央供料/吸料机",
        "输送线", "检测设备", "包装设备", "货架", "周转箱", "叉车/搬运车", "AGV/AMR", "其他"]
add_list(ws, "B%d:B%d" % (R0, LAST), CATS)
add_list(ws, "N%d:O%d" % (R0, LAST), ["是", "否"])
add_list(ws, "R%d:R%d" % (R0, LAST), ["搬迁", "淘汰", "待定"])
add_list(ws, "S%d:S%d" % (R0, LAST), ["可直接搬", "需原厂拆装", "需吊车", "待评估"])
for c, (lo, hi) in ((7, (1, 500)), (8, (0.1, 30)), (9, (0.1, 10)), (10, (0.1, 10)), (11, (0.01, 100)), (12, (0.01, 2000))):
    dv = DataValidation(type="decimal", operator="between", formula1=str(lo), formula2=str(hi), allow_blank=True)
    dv.error = "请填数字（单位见表头）；查不到请填在备注里"
    ws.add_data_validation(dv)
    dv.add("%s%d:%s%d" % (CL(c), R0, CL(c), LAST))
# 汇总
S = LAST + 2
summ = [
    ("搬迁设备台数", '=SUMIF(R%d:R%d,"搬迁",G%d:G%d)' % (R0, LAST, R0, LAST), "台", "#,##0"),
    ("其中注塑机台数", '=SUMIFS(G%d:G%d,R%d:R%d,"搬迁",B%d:B%d,"注塑机")' % (R0, LAST, R0, LAST, R0, LAST), "台", "#,##0"),
    ("搬迁设备总功率", '=SUMIF(R%d:R%d,"搬迁",U%d:U%d)' % (R0, LAST, R0, LAST), "kW", "#,##0.0"),
    ("其中注塑机总功率", '=SUMIFS(U%d:U%d,R%d:R%d,"搬迁",B%d:B%d,"注塑机")' % (R0, LAST, R0, LAST, R0, LAST), "kW", "#,##0.0"),
    ("待定设备台数", '=SUMIF(R%d:R%d,"待定",G%d:G%d)' % (R0, LAST, R0, LAST), "台", "#,##0"),
    ("淘汰设备台数", '=SUMIF(R%d:R%d,"淘汰",G%d:G%d)' % (R0, LAST, R0, LAST), "台", "#,##0"),
]
ws.cell(row=S, column=2, value="汇总（自动计算，示例行不计入）").font = f_bold
for i, (name, fml, unit, fmt) in enumerate(summ):
    r = S + 1 + i
    ws.cell(row=r, column=2, value=name).font = f_norm
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
    x = ws.cell(row=r, column=5, value=fml)
    x.number_format = fmt
    x.font = f_bold
    x.fill = fill_sum
    ws.cell(row=r, column=6, value=unit).font = f_norm
    for c in range(2, 7):
        ws.cell(row=r, column=c).border = border
ws.cell(row=S + len(summ) + 1, column=2,
        value="总功率是铭牌功率之和，用来给电气设计做负荷计算的依据，不等于实际用电；变压器容量由电气设计按需要系数计算。").font = f_note
ws.freeze_panes = ws.cell(row=HR + 1, column=4)

# ================================================================ 模具清单
ms = wb.create_sheet("模具清单")
ms["A1"] = "模具清单（模具房填写）"
ms["A1"].font = f_title
ms["A2"] = "用来定模具区面积、模具架承重和换模方式。黄色格子填写；第 5 行为示例。"
ms["A2"].font = f_note
ms.merge_cells("A2:N2")
mcols = ["序号", "模具编号", "产品 / 零件名称", "材料", "适用机台吨位\n(t)", "外形 长\n(mm)", "宽\n(mm)", "高\n(mm)", "重量\n(kg)",
         "穴数", "成型周期\n(s)", "月产量\n（件）", "是否搬迁", "备注"]
mw = [5, 12, 20, 10, 11, 9, 9, 9, 9, 6, 9, 11, 9, 28]
header(ms, HR, mcols, mw)
egm = ["示例", "M-A01", "灯板外壳（上盖）", "PC/ABS", 160, 450, 400, 380, 320, 2, 35, 20000, "搬迁", "示例行，只示范格式"]
for c, v in enumerate(egm, 1):
    x = ms.cell(row=EG, column=c, value=v)
    x.font = f_eg
    x.fill = fill_eg
    x.border = border
    x.alignment = left if c in (3, 14) else center
for r in range(R0, R0 + N_MOLD):
    ms.cell(row=r, column=1, value=r - R0 + 1).alignment = center
    for c in range(1, 15):
        x = ms.cell(row=r, column=c)
        x.border = border
        x.font = f_norm
        if c >= 2:
            x.fill = fill_in
            x.alignment = left if c in (3, 14) else center
add_list(ms, "M%d:M%d" % (R0, R0 + N_MOLD - 1), ["搬迁", "淘汰", "待定"])
MS = R0 + N_MOLD + 1
ms.cell(row=MS, column=2, value="模具总数（搬迁）").font = f_bold
x = ms.cell(row=MS, column=5, value='=COUNTIF(M%d:M%d,"搬迁")' % (R0, R0 + N_MOLD - 1))
x.fill = fill_sum
x.font = f_bold
ms.cell(row=MS + 1, column=2, value="最重模具（kg）").font = f_bold
x = ms.cell(row=MS + 1, column=5, value="=IF(COUNT(I%d:I%d)=0,\"\",MAX(I%d:I%d))" % (R0, R0 + N_MOLD - 1, R0, R0 + N_MOLD - 1))
x.fill = fill_sum
x.font = f_bold
ms.cell(row=MS + 1, column=6, value="决定模具架承重和是否需要行车 / 模具车").font = f_note
ms.freeze_panes = ms.cell(row=HR + 1, column=3)

# ================================================================ 产量与仓储
qs = wb.create_sheet("产量与仓储")
qs["A1"] = "产量与仓储（生产计划、仓库、品质一起填）"
qs["A1"].font = f_title
qs["A2"] = "用来算机器人和 AGV 的台数、货架箱位、视觉检测和装箱方案。只填黄色格子；不确定的写「待定」。"
qs["A2"].font = f_note
qs.merge_cells("A2:E2")
header(qs, HR, ["分类", "项目", "填写", "单位", "说明"], [12, 34, 18, 12, 52])
Q = [
    ("生产", "每天开几班", "班", "例如 2"),
    ("生产", "每班工作小时", "小时", ""),
    ("生产", "每天注塑产量（全部机台合计）", "件 / 天", "按现在的平均水平填"),
    ("生产", "每个周转箱平均装多少件", "件 / 箱", "不同产品差别大的话填范围，并在说明里写主要产品"),
    ("生产", "每天产出满箱数", "箱 / 天", "= 产量 ÷ 每箱件数，可直接填现在的实际值"),
    ("生产", "主要原料种类和每月用量", "吨 / 月", "例如 ABS 5 t、PC 2 t"),
    ("仓储", "现在仓库平均库存", "箱 或 托盘", "写清单位"),
    ("仓储", "库存最多的时候（旺季）", "箱 或 托盘", ""),
    ("仓储", "产品品种数（SKU）", "个", ""),
    ("仓储", "每天出库箱数", "箱 / 天", ""),
    ("仓储", "周转箱尺寸（长×宽×高）", "mm", "例如 600×400×280；有几种写几种"),
    ("仓储", "现有货架类型、数量、尺寸", "", "例如 轻型货架 40 组 2.0×0.6×2.0 m"),
    ("仓储", "现有叉车 / 地牛数量", "台", ""),
    ("仓储", "发货方式", "", "快递 / 自有货车 / 客户自提，平均每天几车"),
    ("品质", "视觉检测要查的缺陷", "", "缺料、飞边、缩痕、色差、尺寸……按产品列"),
    ("品质", "是否需要每箱贴码追溯", "是 / 否", ""),
    ("品质", "注塑区是否需要洁净车间", "是 / 否 / 待定", "如需要，写洁净等级要求和依据"),
    ("搬迁", "现厂房租约到期日期", "日期", "决定最晚什么时候搬完"),
    ("搬迁", "最多能停产几天", "天", "决定一次搬还是分批搬"),
    ("搬迁", "搬迁前能否提前备库存", "是 / 否", "能备多少天的货"),
]
for i, (cat, item, unit, note) in enumerate(Q):
    r = HR + 1 + i
    for c, v in ((1, cat), (2, item), (4, unit), (5, note)):
        x = qs.cell(row=r, column=c, value=v)
        x.font = f_norm if c != 5 else f_note
        x.alignment = left
        x.border = border
    x = qs.cell(row=r, column=3)
    x.fill = fill_in
    x.border = border
    x.alignment = center
    qs.row_dimensions[r].height = 24

wb.calculation.fullCalcOnLoad = True
wb.active = 0
os.makedirs(os.path.dirname(OUT), exist_ok=True)
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print(OUT)
