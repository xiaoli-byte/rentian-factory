# -*- coding: utf-8 -*-
"""经济版（只刷涂料）询价清单 → 稔田新办公楼/外墙翻新/经济版_外墙刷新询价清单.xlsx
只给工程量、做法和建议色号，单价留空由施工单位填报（不含任何估价）。
工程量：模型/经济版_面积统计.json（build_campus.py RT_ACT=build,eco 输出，按材质统计模型表面积，含场地围墙、门卫室）。
运行：python 模型/make_rfq_eco.py
"""
import json
import os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

ROOT = r"D:\稔田新办公楼"
A = json.load(open(os.path.join(ROOT, "模型", "经济版_面积统计.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "外墙翻新", "经济版_外墙刷新询价清单.xlsx")
B = ["1栋", "2栋", "宿舍", "底层平台", "货仓部", "场地"]


def per(mat, blds=tuple(B)):
    out = {}
    for b in blds:
        v = round(A.get(b, {}).get(mat, [0.0, 0])[0], 1)
        if v > 0:
            out[b] = v
    return out


def cnt(mat, blds=tuple(B)):
    return {b: A[b][mat][1] for b in blds if mat in A.get(b, {})}


def add(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            out[k] = round(out.get(k, 0) + v, 1)
    return out


PAINT = "外墙弹性涂料：封闭底漆 + 面漆两遍；请注明品牌、型号"
# (key, 分类, 项目, 规格 / 建议色号, 单位, 工程量 dict 或 公式引用 list, 工程量来源, 备注)
ROWS = [
    ("prep", "外墙涂料", "外墙基层处理（马赛克面清洗、空鼓铲除修补、界面剂 / 封闭底漆）", "按外墙涂刷面积计", "m²",
     ["white", "grey", "band", "tower", "red", "base", "pair"], "公式：外墙各色涂料面积之和",
     "请先检测空鼓率；空鼓修补按实际面积另列单价"),
    ("white", "外墙涂料", "外墙白色涂料", "近 RAL 9010；" + PAINT, "m²", per("经济版_外墙白涂料", ("1栋", "2栋", "宿舍", "货仓部", "场地")),
     "模型统计（外表面 + 窗洞侧壁，未含女儿墙内侧）；场地为两处门卫室", ""),
    ("grey", "外墙涂料", "1F 浅灰涂料", "近 RAL 7035", "m²", per("经济版_1F浅灰涂料"), "模型统计；宿舍为一层（食堂）外墙", ""),
    ("band", "外墙涂料", "2F、3F 深灰窗带涂料", "近 RAL 7016，窗带上下边需弹线分色", "m²", per("经济版_深灰窗带涂料"),
     "模型统计（窗带范围扣除窗洞）", ""),
    ("tower", "外墙涂料", "楼梯塔 / 出屋面楼梯间深灰涂料", "近 RAL 7015", "m²", per("经济版_楼梯塔深灰涂料"),
     "模型统计（厂房 2 座楼梯塔 + 出屋面；宿舍 3 个出屋面间）", ""),
    ("red", "外墙涂料", "开颜红色竖线涂料", "品牌色 #E84F5C（按 VI 调色），宽 0.35 m", "m²", per("经济版_开颜红涂料"),
     "模型统计（楼梯塔交接处，每栋 4 条）", ""),
    ("base", "外墙涂料", "深灰勒脚涂料", "近 RAL 7022，高 0.6 m（宿舍、平房 0.5 m）", "m²", per("经济版_深灰勒脚涂料"),
     "模型统计；场地为两处门卫室", ""),
    ("pair", "外墙涂料", "宿舍阳台组暖灰涂料", "近 RAL 7044", "m²", per("经济版_阳台组暖灰涂料"), "模型统计", ""),
    ("balc", "外墙涂料", "宿舍阳台内墙涂料", "近 RAL 9001", "m²", per("经济版_阳台内墙涂料"), "模型统计（凹阳台后墙、侧墙）", ""),
    ("canopy", "构件刷漆", "雨棚、门廊、窗顶滴水线深灰涂料", "近 RAL 7016", "m²", per("经济版_雨棚门廊深灰涂料"),
     "模型统计（雨棚封檐、门廊柱与檐口、1F 窗顶滴水线）；场地为 2栋大门门柱", "原混凝土构件，只刷不改"),
    ("soffit", "构件刷漆", "雨棚底白色涂料", "近 RAL 9010", "m²", per("经济版_雨棚底白涂料"), "模型统计", ""),
    ("slab", "构件刷漆", "平台板底、板边及板下隔墙白色涂料", "近 RAL 9010", "m²",
     add(per("经济版_平台板底白涂料", ("底层平台",)), per("经济版_外墙白涂料", ("底层平台",))), "模型统计", ""),
    ("coping", "构件刷漆", "女儿墙压顶刷深灰（含顶面、两侧）", "近 RAL 7016", "m",
     {"1栋": 182.6, "2栋": 182.6, "宿舍": 158.4, "货仓部": 53.0}, "按图计算：女儿墙 + 出屋面楼梯间顶周长", ""),
    ("steel", "构件刷漆", "平台钢柱、钢梁除锈刷深灰防锈漆", "近 RAL 7016", "m²", per("经济版_钢构深灰漆"), "模型统计（展开面积）", ""),
    ("pipe", "构件刷漆", "雨水管刷深灰漆（保留原管）", "近 RAL 7016", "m", {"1栋": 84.0, "2栋": 84.0},
     "每栋 6 根 × 约 14 m（西、东立面各 3 根）", ""),
    ("sign", "标识", "女儿墙喷涂开颜标识（K + kaiyan medical + 凯颜集团）", "约 16 m × 1.8 m，外墙涂料按 VI 喷涂", "处",
     {"1栋": 1, "2栋": 1}, "西立面女儿墙中部", "请附喷涂样稿；按深圳户外招牌规定确认是否需报备"),
    ("num", "标识", "楼号喷涂（1栋 / 2栋）", "白色，字高约 0.95 m", "处", {"1栋": 2, "2栋": 2}, "两座楼梯塔各 1 处", ""),
    ("portico", "标识", "2栋门廊檐口喷涂标识", "白色", "处", {"2栋": 1}, "", ""),
    ("old", "标识", "铲除旧标语、招工横幅并修补墙面", "", "处", {"1栋": 1, "2栋": 2},
     "1栋 招工横幅 1 处；2栋 红色标语 2 组（12 字）", ""),
    ("bwall", "场地", "围墙灰色涂料（双面）", "近 RAL 7035", "m²", per("经济版_围墙灰涂料", ("场地",)),
     "模型统计（1栋院、2栋院围墙）", "如只刷院内一侧，按一半计"),
    ("bcope", "场地", "围墙、门卫室压顶深灰涂料", "近 RAL 7016", "m²", per("经济版_压顶深灰涂料", ("场地",)), "模型统计", ""),
    ("win", "选做", "外窗清洗（保留原窗、原玻璃）", "", "樘", cnt("现状_绿玻璃"), "模型统计（每个洞口计 1 樘）",
     "不换窗；如需更换另行询价"),
    ("hang", "措施", "外墙吊篮 / 脚手架、成品保护（遮盖门窗）", "按外墙涂刷面积计", "m²",
     ["white", "grey", "band", "tower", "red", "base", "pair"], "公式：外墙各色涂料面积之和", "也可按项报价，请注明"),
]

FONT = "微软雅黑"
f_norm = Font(name=FONT, size=10)
f_bold = Font(name=FONT, size=10, bold=True)
f_input = Font(name=FONT, size=10, color="0000FF")
f_title = Font(name=FONT, size=14, bold=True)
f_big = Font(name=FONT, size=12, bold=True)
f_note = Font(name=FONT, size=9, color="666666")
fill_head = PatternFill("solid", fgColor="E8EAED")
fill_user = PatternFill("solid", fgColor="FFFF00")
fill_cat = PatternFill("solid", fgColor="F6F7F8")
thin = Side(style="thin", color="C9CCD1")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
center = Alignment(horizontal="center", vertical="center", wrap_text=True)
left = Alignment(horizontal="left", vertical="center", wrap_text=True)
NUM1 = "#,##0.0;-#,##0.0;-"
NUM0 = "#,##0;-#,##0;-"
MONEY = "#,##0;-#,##0;-"

wb = Workbook()
ws = wb.active
ws.title = "询价清单"
ws["A1"] = "凯颜集团 · 稔田厂区外墙刷新（经济版：只刷涂料）询价清单"
ws["A1"].font = f_title
ws["A2"] = ("请在黄色 M 列填写综合单价（元，含材料、人工、机械、管理费、利润，只填数字，单位与 E 列一致），并在下方注明是否含税；"
            "合价与合计自动计算。蓝色为模型估算的工程量，投标前请现场复核，如有出入在 P 列备注说明。原窗、原门、屋面不在本次范围。")
ws["A2"].font = f_note
ws["A2"].alignment = left
ws.merge_cells("A2:P2")
ws.row_dimensions[2].height = 30

head = (["序号", "分类", "项目 / 做法", "规格 / 建议色号", "单位"] + B +
        ["工程量合计", "综合单价（元，施工单位填）", "合价（元）", "工程量来源", "备注"])
HR = 4
for c, h in enumerate(head, 1):
    cell = ws.cell(row=HR, column=c, value=h)
    cell.font = f_bold
    cell.fill = fill_head
    cell.alignment = center
    cell.border = border

R0 = HR + 1
ROWNO = {k[0]: R0 + i for i, k in enumerate(ROWS)}
LAST = R0 + len(ROWS) - 1
for i, (key, cat, item, spec, unit, q, src, note) in enumerate(ROWS):
    r = R0 + i
    for c, v in ((1, i + 1), (2, cat), (3, item), (4, spec), (5, unit)):
        ws.cell(row=r, column=c, value=v)
    fmt = NUM1 if unit in ("m²", "m") else NUM0
    for k, b in enumerate(B):
        col = 6 + k
        cell = ws.cell(row=r, column=col)
        if isinstance(q, list):
            cell.value = "=" + "+".join("%s%d" % (CL(col), ROWNO[x]) for x in q)
            cell.font = f_norm
        else:
            cell.value = q.get(b)
            cell.font = f_input
        cell.number_format = fmt
    ws.cell(row=r, column=12, value="=SUM(F%d:K%d)" % (r, r)).number_format = fmt
    pc = ws.cell(row=r, column=13)
    pc.number_format = "#,##0.00"
    pc.fill = fill_user
    ws.cell(row=r, column=14, value='=IF(M%d="","",ROUND(L%d*M%d,0))' % (r, r, r)).number_format = MONEY
    ws.cell(row=r, column=15, value=src)
    ws.cell(row=r, column=16, value=note)
    for c in range(1, 17):
        cell = ws.cell(row=r, column=c)
        cell.border = border
        if not 6 <= c <= 11:
            cell.font = f_norm
        cell.alignment = left if c in (3, 4, 15, 16) else center
        if c == 2:
            cell.fill = fill_cat

r = LAST + 2
ws.cell(row=r, column=3, value="合计（元）").font = f_big
c = ws.cell(row=r, column=14, value="=SUM(N%d:N%d)" % (R0, LAST))
c.number_format = MONEY
c.font = f_bold
TOT = r
r += 1
ws.cell(row=r, column=3, value="以上单价是否含税（施工单位填：含税 / 不含税，税率）").font = f_norm
ws.cell(row=r, column=13).fill = fill_user
ws.merge_cells(start_row=r, start_column=13, end_row=r, end_column=14)
for rr in (TOT, r):
    for cc in (3, 13, 14):
        ws.cell(row=rr, column=cc).border = border
r += 2
ws.cell(row=r, column=3, value="分楼栋合价（元，填完单价后自动计算）").font = f_big
r += 1
for k, b in enumerate(B):
    c = ws.cell(row=r, column=6 + k, value=b)
    c.font = f_bold
    c.alignment = center
    c.fill = fill_head
    c.border = border
c = ws.cell(row=r, column=12, value="合计（核对）")
c.font = f_bold
c.fill = fill_head
c.border = border
r += 1
for k in range(len(B)):
    col = CL(6 + k)
    c = ws.cell(row=r, column=6 + k, value="=SUMPRODUCT(%s%d:%s%d,$M$%d:$M$%d)" % (col, R0, col, LAST, R0, LAST))
    c.number_format = MONEY
    c.border = border
    c.font = f_norm
c = ws.cell(row=r, column=12, value="=SUM(F%d:K%d)" % (r, r))
c.number_format = MONEY
c.border = border
c.font = f_norm

widths = [5, 10, 38, 40, 7, 9, 9, 9, 9, 9, 9, 10, 14, 13, 36, 30]
for c, w in enumerate(widths, 1):
    ws.column_dimensions[CL(c)].width = w
ws.row_dimensions[HR].height = 34
for rr in range(R0, LAST + 1):
    ws.row_dimensions[rr].height = 34
ws.freeze_panes = ws.cell(row=HR + 1, column=4)

ns = wb.create_sheet("说明")
notes = [
    "凯颜集团 · 稔田厂区外墙刷新（经济版：只刷涂料）询价说明",
    "",
    "1. 工程范围：1栋、2栋厂房，员工宿舍及底层平台，货仓部，两处门卫室和围墙的外墙涂料翻新。保留原窗（白色铝框、绿色玻璃）、"
    "原卷帘门和各类门、原屋面，不做铝板、灯光、绿化。配色：墙面白色，1F 浅灰，2F/3F 窗行深灰窗带，楼梯塔深灰，"
    "楼梯塔交接处开颜红竖线，勒脚深灰；雨棚、门廊、压顶、钢构、雨水管刷深灰；女儿墙、门廊喷涂开颜标识；铲除旧标语和招工横幅。",
    "2. 工程量来源：三维模型（模型\\build_campus.py，经济版）。平面尺寸按甲方提供（厂房 50 m × 27 m，宿舍、平台 33.7 m × 11.5 m）；"
    "层高、窗洞尺寸、厂房东立面和宿舍背面的窗为照片估算。面积为模型表面积：外墙含窗洞侧壁，不含女儿墙内侧。"
    "请投标单位现场复核，有出入的在「询价清单」P 列备注。",
    "3. 报价要求：M 列填综合单价，注明是否含税及税率；请注明涂料品牌、型号、遍数和质保年限。按项报价的项目请在备注说明。",
    "4. 色号均为建议值（RAL 近似色），开颜红按企业 VI 调色，施工前需现场打样确认。标识喷涂请先出样稿。",
    "5. 原墙面为马赛克（宿舍、厂房）和白色瓷片（门卫、货仓部），施工前请检测空鼓、脱落情况；如需整体铲除重抹，请另列单价，不要并入涂料单价。",
]
for i, t in enumerate(notes, 1):
    c = ns.cell(row=i, column=1, value=t)
    c.font = f_title if i == 1 else f_norm
    c.alignment = Alignment(wrap_text=True, vertical="top")
ns.column_dimensions["A"].width = 140
for i in range(3, len(notes) + 1):
    ns.row_dimensions[i].height = 44

wb.calculation.fullCalcOnLoad = True
os.makedirs(os.path.dirname(OUT), exist_ok=True)
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print(OUT, "rows", len(ROWS))
