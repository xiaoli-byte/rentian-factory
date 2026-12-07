# -*- coding: utf-8 -*-
"""方案一 外墙翻新询价清单 → 稔田新办公楼/外墙翻新/方案一_外墙翻新询价清单.xlsx
只给工程量、做法、规格和建议色号，单价留空由施工单位填报（不含任何估价）。
工程量：模型/方案一_面积统计.json（build_campus.py RT_ACT=areas，按材质统计模型表面积）+ 按图计算的长度、数量。
运行：python 模型/make_quantities.py
"""
import json
import os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

ROOT = r"D:\稔田新办公楼"
A = json.load(open(os.path.join(ROOT, "模型", "方案一_面积统计.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "外墙翻新", "方案一_外墙翻新询价清单.xlsx")
B = ["1栋", "2栋", "宿舍", "底层平台", "货仓部", "场地"]


def area(mat, bld):
    return round(A.get(bld, {}).get(mat, [0.0, 0])[0], 1)


def per(mat, blds=("1栋", "2栋", "宿舍", "底层平台", "货仓部")):
    return {b: area(mat, b) for b in blds if area(mat, b) > 0}


# (key, 分类, 项目, 规格 / 建议色号, 单位, 工程量 dict 或 公式引用 list, 工程量来源, 备注)
ROWS = [
    ("white", "外墙饰面", "外墙白色真石漆（含窗洞侧壁）", "近 RAL 9010；请注明品牌、型号、涂层体系", "m²",
     per("翻新_外墙白真石漆", ("1栋", "2栋", "宿舍", "货仓部")), "模型统计（外表面 + 洞口侧壁，未含女儿墙内侧）",
     "原马赛克面层清洗、拉毛后施工"),
    ("grey", "外墙饰面", "1F 浅灰真石漆", "近 RAL 7035", "m²", per("翻新_浅灰真石漆"), "模型统计；宿舍为一层（食堂）外墙", ""),
    ("warm", "外墙饰面", "宿舍阳台组暖灰真石漆", "近 RAL 7044", "m²", per("翻新_暖灰真石漆"), "模型统计", ""),
    ("base", "外墙饰面", "深灰勒脚（真石漆）", "近 RAL 7022，高 0.6 m（宿舍、平房 0.5 m）", "m²", per("翻新_深灰勒脚"), "模型统计", ""),
    ("prep", "外墙饰面", "外墙基层处理（马赛克清洗、空鼓铲除修补、界面剂、局部抗裂砂浆）", "按真石漆面积计", "m²",
     ["white", "grey", "warm", "base"], "公式：真石漆四项面积之和",
     "请先检测空鼓率；如需整体铲除重抹，另列单价"),
    ("balc", "外墙饰面", "阳台内墙暖白涂料", "近 RAL 9001，外墙弹性涂料", "m²", per("翻新_阳台内墙暖白"),
     "模型统计（凹阳台后墙、侧墙）", ""),
    ("soffit", "外墙饰面", "平台板底、隔墙白色涂料", "近 RAL 9010", "m²", per("翻新_外墙白真石漆", ("底层平台",)),
     "模型统计（平台板底、板边及板下隔墙）", ""),
    ("band", "铝板与线条", "深灰铝单板窗带（2F、3F）", "2.5 mm 铝单板氟碳喷涂，近 RAL 7016，竖缝 1.2 m，含钢龙骨", "m²",
     per("翻新_深灰铝板窗带"), "模型统计（窗带范围扣除窗洞）", "请注明板厚、涂层体系、龙骨规格"),
    ("tower", "铝板与线条", "楼梯塔 / 出屋面深灰竖缝铝板", "近 RAL 7015，竖缝 0.6 m，含钢龙骨", "m²", per("翻新_楼梯塔铝板"),
     "模型统计（厂房楼梯塔外立面 + 出屋面楼梯间；宿舍 3 个出屋面间）", ""),
    ("red", "铝板与线条", "开颜红竖线（铝板烤漆）", "品牌色 #E84F5C（按 VI 校色），宽 0.35 m", "m²", per("翻新_开颜红"),
     "模型统计（楼梯塔交接处）", ""),
    ("coping", "铝板与线条", "深灰铝板压顶", "近 RAL 7016，宽约 0.3 m", "m",
     {"1栋": 182.6, "2栋": 182.6, "宿舍": 158.4, "货仓部": 53.0}, "按图计算：女儿墙 + 出屋面楼梯间顶周长", ""),
    ("fascia", "铝板与线条", "雨棚 / 门廊铝板封檐（含钢架）", "近 RAL 7016，高约 0.75 m", "m",
     {"1栋": 32.7, "2栋": 43.1, "底层平台": 56.7}, "按图计算：雨棚正面 + 两侧；2栋含门廊；平台为檐口三面", ""),
    ("win", "门窗", "深灰断桥铝合金窗 + Low-E 中空玻璃（含拆旧）", "型材近 RAL 7016，6+12A+6 Low-E；原洞口不变", "m²",
     per("翻新_LowE玻璃"), "模型统计（洞口面积；含宿舍凹阳台内窗、2栋门廊玻璃门）", "请注明型材系列、壁厚、玻璃配置、五金品牌"),
    ("winn", "门窗", "同上（樘数）", "", "樘",
     {b: A[b]["翻新_LowE玻璃"][1] for b in ("1栋", "2栋", "宿舍", "货仓部") if "翻新_LowE玻璃" in A.get(b, {})},
     "模型统计（每个洞口计 1 樘）", "只计数量，按上一行面积报价"),
    ("door", "门窗", "灰色快速卷帘门", "近 RAL 7037，PVC 快速门含电机、感应；原洞口不变", "m²",
     {"1栋": 45.4, "2栋": 49.1, "宿舍": 25.9}, "按洞口计算：1栋 3 樘、2栋 4 樘（含 2F/3F 吊装口）、宿舍一层 4 樘",
     "也可按樘报价，请注明"),
    ("roof", "屋面与平台", "屋面防水涂层（含雨棚顶）", "2 mm 聚氨酯或 JS 防水涂料，面层浅灰", "m²", per("翻新_屋面防水涂层"),
     "模型统计", ""),
    ("deck", "屋面与平台", "宿舍二层屋顶花园铺装", "防滑仿石砖 600×600 + 找平层", "m²", per("翻新_平台屋面铺装"),
     "模型统计（平台屋面整面）", "防水见上一行"),
    ("rail", "屋面与平台", "平台玻璃栏杆（高 1.1 m）", "深灰钢立柱 + 夹胶玻璃", "m", {"底层平台": 53.1},
     "按图计算：东侧 33.7 m + 两端各 9.7 m", ""),
    ("planter", "屋面与平台", "平台花池 / 木座椅", "花池 1.2×3.2 m 含绿植；防腐木座椅", "个", {"底层平台": 11},
     "花池 4 个 + 座椅 7 个", ""),
    ("steel", "屋面与平台", "平台钢柱、钢梁除锈刷深灰防锈面漆", "近 RAL 7016", "m²", per("翻新_深灰钢构"), "模型统计（展开面积）", ""),
    ("led", "灯光与标识", "开颜红 LED 灯带", "户外防水线条灯，红色，含电源与控制", "m",
     {"1栋": 21.7, "2栋": 24.7, "底层平台": 33.9, "场地": 8.2}, "按图计算：雨棚 / 门廊 / 平台檐口 / 标识墙底部", ""),
    ("down", "灯光与标识", "雨棚、门廊筒灯", "户外防水筒灯", "个", {"1栋": 8, "2栋": 13}, "模型统计", ""),
    ("sign", "灯光与标识", "女儿墙开颜标识发光字", "K + kaiyan medical + 凯颜集团，长约 16 m，K 高约 1.8 m；不锈钢烤漆 + LED 内透光 + 钢架",
     "套", {"1栋": 1, "2栋": 1}, "西立面女儿墙中部", "需按深圳户外招牌设施技术规范报建"),
    ("num", "灯光与标识", "楼号发光字（1栋 / 2栋）", "白色，字高约 0.95 m", "处", {"1栋": 2, "2栋": 2}, "两座楼梯塔各 1 处", ""),
    ("sign2", "灯光与标识", "2栋门廊标识、平台檐口标识字", "白色发光字", "处", {"2栋": 1, "底层平台": 1}, "", ""),
    ("yard", "灯光与标识", "庭院灯", "高 4.5 m，含基础、电缆", "套", {"场地": 8}, "1栋院 3、大门内 1、2栋院 4", ""),
    ("wash", "灯光与标识", "楼梯塔洗墙灯 / 标识墙投光灯", "", "套", {"1栋": 2, "2栋": 1, "场地": 2}, "", ""),
    ("wall", "场地", "大门标识墙（深灰石材干挂 + 钢架 + 标识）", "8.2 m × 3.0 m × 0.8 m", "m²", {"场地": 24.6},
     "正面面积；含标识 1 套", "也可按项报价，请注明"),
    ("pillar", "场地", "大门门柱石材包覆 + 门柱标识", "深灰花岗岩，1.2×1.2×3.6 m", "根", {"场地": 2},
     "北柱竖排「凯颜集团」，南柱 K 标", ""),
    ("hedge", "场地", "立面前绿篱花带", "种植池 + 灌木", "m", {"1栋": 24.0, "2栋": 42.3}, "1栋西立面两段、2栋沿停车位", ""),
    ("park", "场地", "停车线重划（白色）", "", "个车位", {"场地": 29}, "1栋院 12、2栋院 17", ""),
    ("pipe", "场地", "雨水管更换并移位（深灰 PVC Φ110）", "近 RAL 7016", "m", {"1栋": 71.0, "2栋": 71.0},
     "每栋 5 根 × 约 14.2 m", ""),
    ("hang", "措施", "外墙吊篮 / 脚手架、成品保护", "按外立面施工面积计", "m²",
     ["white", "grey", "warm", "base", "band", "tower", "red", "win", "door"],
     "公式：真石漆、铝板、门窗等外立面各项面积之和", "也可按项报价，请注明"),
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
ws["A1"] = "凯颜集团 · 稔田厂区外墙翻新（方案一）询价清单"
ws["A1"].font = f_title
ws["A2"] = ("请在黄色 M 列填写综合单价（元，含材料、人工、机械、管理费、利润、措施费，只填数字，单位与 E 列一致），并在下方注明是否含税；"
            "合价与合计自动计算。蓝色为模型估算的工程量，投标前请现场复核，如有出入在 P 列备注说明。")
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
        if isinstance(q, list):                                   # 公式行：引用其他行同一列之和
            cell.value = "=" + "+".join("%s%d" % (CL(col), ROWNO[x]) for x in q)
            cell.font = f_norm
        else:
            cell.value = q.get(b)
            cell.font = f_input
        cell.number_format = fmt
    ws.cell(row=r, column=12, value="=SUM(F%d:K%d)" % (r, r)).number_format = fmt
    pc = ws.cell(row=r, column=13)
    pc.number_format = "#,##0.00"
    if key != "winn":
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

# ---------------- 合计（施工单位填完单价后自动计算）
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

widths = [5, 10, 36, 40, 7, 9, 9, 9, 9, 9, 9, 10, 14, 13, 36, 30]
for c, w in enumerate(widths, 1):
    ws.column_dimensions[CL(c)].width = w
ws.row_dimensions[HR].height = 34
for rr in range(R0, LAST + 1):
    ws.row_dimensions[rr].height = 34
ws.freeze_panes = ws.cell(row=HR + 1, column=4)

# ---------------- 说明
ns = wb.create_sheet("说明")
notes = [
    "凯颜集团 · 稔田厂区外墙翻新（方案一）询价说明",
    "",
    "1. 工程范围（方案一「横向窗带」）：白色真石漆墙面；2F、3F 窗行各一条深灰铝单板窗带；1F 浅灰；楼梯塔深灰竖缝铝板 + 开颜红竖线；"
    "女儿墙开颜标识发光字；雨棚铝板封檐 + 红色 LED 灯带 + 筒灯；卸货口换灰色快速卷帘门；宿舍白色 + 阳台组暖灰；"
    "底层平台屋面做宿舍二层屋顶花园；大门加标识墙、庭院灯。原结构、门窗洞口全部保留，不拆墙、不改洞口。",
    "2. 工程量来源：三维模型（模型\\build_campus.py）。平面尺寸按甲方提供（厂房 50 m × 27 m，宿舍、平台 33.7 m × 11.5 m）；"
    "层高（厂房 4.8 / 4.2 / 4.2 m，宿舍 3.6 + 4 × 3.0 m）、窗洞尺寸、厂房东立面和宿舍背面的窗为照片估算。"
    "面积为模型表面积：外墙含窗洞侧壁，不含女儿墙内侧。请投标单位现场复核，有出入的在「询价清单」P 列备注。",
    "3. 报价要求：M 列填综合单价（含材料、人工、机械、管理费、利润、措施费），注明是否含税及税率；主要材料请注明品牌、型号与规格"
    "（真石漆体系、铝单板厚度与涂层、窗型材系列与玻璃配置、快速门品牌与电机、发光字材质与光源）。按项报价的项目请在备注说明。",
    "4. 色号均为建议值（RAL 近似色），开颜红按企业 VI 校色，施工前需现场打样确认。",
    "5. 楼顶发光字、标识墙需按深圳市户外招牌设施技术规范报建，报建费用请单列。",
    "6. 不在本次范围：室内装修、空调外机格栅、设计费、检测费。外墙基层如检测空鼓率较高需整体铲除重抹，请另列单价。",
]
for i, t in enumerate(notes, 1):
    c = ns.cell(row=i, column=1, value=t)
    c.font = f_title if i == 1 else f_norm
    c.alignment = Alignment(wrap_text=True, vertical="top")
ns.column_dimensions["A"].width = 140
for i in range(3, len(notes) + 1):
    ns.row_dimensions[i].height = 40

wb.calculation.fullCalcOnLoad = True      # 本机无 LibreOffice，交给 Excel / WPS 打开时重算
os.makedirs(os.path.dirname(OUT), exist_ok=True)
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print(OUT, "rows", len(ROWS))
