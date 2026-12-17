"""行车空白询价单：按 12-10 收到的一份行车报价单的清单（17 项、数量、规格备注）做成空白表，
去掉报价公司名称、联系人、电话、单价、金额、合计、付款方式和日期，发给其他行车厂家填。

12-10 用户定「要做双梁的，保证高度」：原清单 2 台双梁 + 2 台单梁改成 4 台都做双梁（超低空小车）。
  删掉单梁用的 300 工字钢、运行式葫芦；超低空小车、超低空葫芦 2 → 4 台；300*300 主梁按原清单「2 台用 3 条」折成 4 台 6 条，请厂家按跨度核定。

输出：搬迁采购/行车询价单（空白，4台双梁）_20261210.xlsx（旧版「按17项清单」作废）
注意：本机 DLP 会把本脚本写出的文件加密，交付前要按 CLAUDE.md 的管道写回法另存明文。
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    Path(__file__).resolve().parent.parent / "搬迁采购" / "行车询价单（空白，4台双梁）_20261210.xlsx")

ITEMS = [
    ("300*300 特型钢", "条", 6, "2.8 吨双梁主梁（4 台共 8 根主梁），数量请按贵司跨度核定"),
    ("300*150H 型钢加厚", "条", 21, "2.8 吨行程轨道及公用立柱"),
    ("250*125H 型钢加厚", "条", 8, "轨道立柱"),
    ("30*30 方铁", "条", 40, "行车轨道"),
    ("10 厘钢板", "平方", 8, "立柱底板及接头板"),
    ("10# 槽钢", "条", 12, "轨道加固"),
    ("100*100 方通", "条", 5, "立柱斜撑"),
    ("2.8 吨电动端梁", "套", 4, "大车前后行走用（配三腾三合一电机或同等）"),
    ("2.8 吨超低空小车", "台", 4, "小车左右行走用（配三腾三合一电机或同等）"),
    ("2.8 吨超低空电动葫芦", "台", 4, "2.8T×4 米单速链条电动葫芦（上下速度 2.8 米/分）"),
    ("4 台行车电气", "项", 1, "配正泰电器或同等"),
    ("4P 无接缝电轨", "米", 104, "行车供电"),
    ("辅材", "项", 1, "氧气、乙炔、油漆、拉爆、焊条"),
    ("吊车费用", "项", 1, "卸车、吊材料及搬运"),
    ("安装人工费用", "项", 1, ""),
]

NOTES = [
    "0. 4 台都做双梁 + 超低空小车（葫芦在两根主梁之间），为的是吊钩尽量高。行车最高点（含小车、葫芦）距地不超过 4180 mm"
    "（车间不做吊顶，上方是结构梁，实测最低梁底 4410 mm；梁下的灯和风口装在 4350 mm 以上）；吊钩收到最高距地不低于 3050 mm，请做到尽量高，并写明小车顶、主梁顶、吊钩最高点的实际标高，附横剖面图。",
    "1. 请按上表逐项填写单价，金额自动计算；数量或规格与贵司方案不同的，请在备注栏注明并按贵司方案报价。",
    "2. 请注明：电动葫芦、三合一电机、电气元件的品牌和型号；是否含运费；交货期；质保期。",
    "3. 请注明含不含起重量限制器、上升限位、大车 / 小车限位、缓冲器、遥控器，以及交付时的载荷试验。",
]

thin = Side(style="thin", color="000000")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
F = "宋体"

wb = Workbook()
ws = wb.active
ws.title = "询价单"
for col, w in zip("ABCDEFG", (7, 26, 7, 8, 12, 13, 34)):
    ws.column_dimensions[col].width = w

ws.merge_cells("A1:G1")
ws["A1"] = "行车报价单"
ws["A1"].font = Font(name=F, size=20, bold=True)
ws["A1"].alignment = CENTER
ws.row_dimensions[1].height = 40

head = ["序号", "品名及规格", "单位", "数量", "单价（元）", "金额（元）", "备注"]
for c, h in enumerate(head, 1):
    cell = ws.cell(row=3, column=c, value=h)
    cell.font = Font(name=F, size=11, bold=True)
    cell.alignment = CENTER
    cell.border = BOX
ws.row_dimensions[3].height = 30

r = 4
for i, (name, unit, qty, note) in enumerate(ITEMS, 1):
    vals = [i, name, unit, qty, None, f'=IF(E{r}="","",D{r}*E{r})', note]
    for c, v in enumerate(vals, 1):
        cell = ws.cell(row=r, column=c, value=v)
        cell.font = Font(name=F, size=11)
        cell.alignment = LEFT if c in (2, 7) else CENTER
        cell.border = BOX
    ws.cell(row=r, column=5).number_format = "#,##0.00"
    ws.cell(row=r, column=6).number_format = "#,##0.00"
    ws.row_dimensions[r].height = 30
    r += 1
last = r - 1


def line(text, right=None, height=28):
    global r
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5 if right is not None else 7)
    ws.cell(row=r, column=1, value=text)
    if right is not None:
        ws.merge_cells(start_row=r, start_column=6, end_row=r, end_column=7)
        ws.cell(row=r, column=6, value=right)
    for c in range(1, 8):
        cell = ws.cell(row=r, column=c)
        cell.border = BOX
        cell.font = Font(name=F, size=11)
        cell.alignment = LEFT
    ws.row_dimensions[r].height = height
    r += 1


line("备注：", f'="合计（元）："&IF(SUM(F4:F{last})=0,"",TEXT(SUM(F4:F{last}),"#,##0.00"))')
line("是否含税：□ 含税（税率____%，发票类型________）　□ 不含税")
line("付款方式：")
line("报价单位：　　　　　　　　联系人：　　　　　　电话：", "日期：")
r += 1
for n in NOTES:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=7)
    cell = ws.cell(row=r, column=1, value=n)
    cell.font = Font(name=F, size=10)
    cell.alignment = LEFT
    ws.row_dimensions[r].height = 15 * (len(n) // 55 + 1)
    r += 1

ws.page_setup.paperSize = ws.PAPERSIZE_A4
ws.page_setup.orientation = "portrait"
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_options.horizontalCentered = True
ws.page_margins.left = ws.page_margins.right = 0.4

OUT.parent.mkdir(parents=True, exist_ok=True)
wb.save(OUT)
print(OUT)
