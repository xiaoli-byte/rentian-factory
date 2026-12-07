# -*- coding: utf-8 -*-
"""经济版（只刷涂料）成本测算（只用有出处的单价）→ 稔田新办公楼/外墙翻新/经济版_成本测算（有出处）.xlsx
主表「企业自行发包测算」：按普通企业自己找施工队的口径，市场包干单价 × 工程量，材料费、人工日薪交叉核对（2026-10-16 要求）。
对照表「政府工程口径（仅对照）」——原口径 A：深圳市龙岗区住建局 / 龙岗区工程造价管理站《小型建设工程和城中村综合整治工程参考价格区间》（2019-10-15，
        价格基准《深圳市建设工程价格信息》2019 年 6 期），第二章工程量清单综合单价（均值，概算区间 ±5%）。
        原文 PDF 存于 参考资料/。没有对应条目的项目标「待询价」，不填数字。
口径 B：网络公开的民间市场报价（可信度低，仅作对照）。
工程量：模型/经济版_面积统计.json（与《经济版_外墙刷新询价清单.xlsx》同源）。
运行：python 模型/make_cost_eco.py
"""
import json
import os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL

ROOT = r"D:\稔田新办公楼"
A = json.load(open(os.path.join(ROOT, "模型", "经济版_面积统计.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "外墙翻新", "经济版_成本测算（有出处）.xlsx")
SRC = "龙岗区参考价格区间（2019）"


def area(mats, blds):
    t = 0.0
    for b in blds:
        for m in mats:
            t += A.get(b, {}).get(m, [0.0, 0])[0]
    return round(t, 1)


ALLB = ("1栋", "2栋", "宿舍", "底层平台", "货仓部", "场地")
BLD = ("1栋", "2栋", "宿舍", "底层平台", "货仓部")
FACADE = ["经济版_外墙白涂料", "经济版_1F浅灰涂料", "经济版_深灰窗带涂料", "经济版_楼梯塔深灰涂料",
          "经济版_开颜红涂料", "经济版_深灰勒脚涂料", "经济版_阳台组暖灰涂料"]
q_facade = area(FACADE, ("1栋", "2栋", "宿舍", "货仓部", "场地"))

# 龙岗区文件第二章（工程量清单综合单价区间）条目：序号、编码、名称、项目特征、单位、均值、概算区间低、高
LG = {
    "1.9": ("011406001002", "抹灰面油漆", "刷高分子乳液弹性底层涂料一遍；二遍外墙腻子；高弹树脂外墙涂料两遍", "m2", 62.11, 59.00, 65.22),
    "1.11": ("011406001003", "抹灰面油漆", "刮腻子两遍；乳胶漆底漆一遍，乳胶漆面漆两遍", "m2", 56.37, 53.55, 59.19),
    "1.3": ("011201001001", "墙面基层处理", "墙面基层甩毛 界面处理剂", "m2", 5.03, 4.78, 5.28),
    "12.3": ("041101001002", "墙面脚手架", "墙高 24m 以内；双排脚手架；使用天数按 30 天考虑；含安全网", "m2", 42.07, 39.97, 44.17),
    "12.1": ("011701B005002", "活动脚手架", "活动脚手架 墙砌筑或装饰；高度按 3m 以下考虑", "m2", 4.91, 4.66, 5.16),
    "1.6": ("011605002001", "立面块料拆除", "原块料面层铲除；垃圾外运 30km", "m2", 24.12, 22.91, 25.33),
    "1.2": ("011201001003", "墙面一般抹灰", "20mm 厚湿拌抹灰砂浆 M20", "m2", 57.87, 54.98, 60.76),
}

# 脚手架面积：外墙外边线长度 × 檐高（按 GB 50854 外脚手架计算规则；出屋面楼梯间部分未计，量很小）
SCAF = [("1栋", 154.0, 14.3), ("2栋", 154.0, 14.3), ("宿舍", 90.4, 16.6), ("货仓部", 53.0, 4.3)]

# (项目, 本项目做法, 工程量, 单位, 工程量来源, 引用条目 或 None(待询价), 备注)
ROWS = [
    ("外墙涂料（白 / 浅灰 / 深灰窗带 / 楼梯塔 / 开颜红 / 勒脚 / 阳台组暖灰）", "外墙弹性涂料：封闭底漆 + 腻子 + 面漆两遍",
     q_facade, "m²", "模型统计（1栋、2栋、宿舍、货仓部外墙 + 两处门卫室）", "1.9", "做法与条目一致（弹性底涂 + 两遍腻子 + 两遍面漆）"),
    ("外墙基层界面处理", "旧马赛克面清洗后刷界面剂", q_facade, "m²", "同上一行面积", "1.3",
     "条目为「甩毛 + 界面处理剂」；马赛克面高压清洗未单列，空鼓修补见敏感性表"),
    ("雨棚、门廊、窗顶滴水线深灰涂料", "外墙弹性涂料", area(["经济版_雨棚门廊深灰涂料"], ALLB), "m²", "模型统计（含 2栋大门门柱）", "1.9", ""),
    ("女儿墙压顶深灰涂料", "外墙弹性涂料", area(["经济版_压顶深灰涂料"], ALLB), "m²", "模型统计（各楼女儿墙、出屋面间、围墙和门卫压顶）", "1.9", ""),
    ("围墙灰色涂料（双面）", "外墙弹性涂料", area(["经济版_围墙灰涂料"], ("场地",)), "m²", "模型统计", "1.9",
     "如只刷院内一侧，工程量按一半"),
    ("宿舍阳台内墙涂料", "乳胶漆", area(["经济版_阳台内墙涂料"], ALLB), "m²", "模型统计", "1.11", "有遮挡部位，按乳胶漆条目"),
    ("雨棚底、平台板底及板下隔墙白色涂料", "乳胶漆",
     area(["经济版_雨棚底白涂料", "经济版_平台板底白涂料"], ALLB) + area(["经济版_外墙白涂料"], ("底层平台",)),
     "m²", "模型统计", "1.11", "有遮挡部位，按乳胶漆条目"),
    ("外墙脚手架（1栋、2栋、宿舍、货仓部）", "双排脚手架", None, "m²", "外墙外边线 × 檐高，见「脚手架面积」表", "12.3",
     "条目为双排脚手架 30 天；实际若用吊篮或绳吊作业，费用通常不同，文件无吊篮条目"),
    ("围墙活动脚手架", "活动脚手架", area(["经济版_围墙灰涂料"], ("场地",)), "m²", "按围墙涂刷面积", "12.1", "围墙高 2.4 m"),
    ("平台钢柱、钢梁除锈刷深灰防锈漆", "", area(["经济版_钢构深灰漆"], ALLB), "m²", "模型统计（展开面积）", None, "文件无金属面油漆条目"),
    ("雨水管刷深灰漆", "", 168.0, "m", "每栋 6 根 × 约 14 m", None, "文件无对应条目"),
    ("女儿墙喷涂开颜标识", "", 2, "处", "1栋、2栋西立面", None, "文件无对应条目"),
    ("楼号喷涂、2栋门廊标识喷涂", "", 5, "处", "楼号 4 处 + 门廊 1 处", None, "文件无对应条目"),
    ("铲除旧标语、招工横幅并修补", "", 3, "处", "1栋 1 处、2栋 2 组", None, "文件无对应条目"),
    ("外窗清洗（保留原窗）", "", sum(A[b]["现状_绿玻璃"][1] for b in ALLB if "现状_绿玻璃" in A.get(b, {})), "樘",
     "模型统计", None, "文件无对应条目"),
]

FONT = "微软雅黑"
f_norm = Font(name=FONT, size=10)
f_bold = Font(name=FONT, size=10, bold=True)
f_input = Font(name=FONT, size=10, color="0000FF")
f_title = Font(name=FONT, size=14, bold=True)
f_big = Font(name=FONT, size=12, bold=True)
f_note = Font(name=FONT, size=9, color="666666")
f_warn = Font(name=FONT, size=10, color="C00000", bold=True)
fill_head = PatternFill("solid", fgColor="E8EAED")
fill_tbd = PatternFill("solid", fgColor="FFF2CC")
fill_sum = PatternFill("solid", fgColor="FDECEE")
thin = Side(style="thin", color="C9CCD1")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
center = Alignment(horizontal="center", vertical="center", wrap_text=True)
left = Alignment(horizontal="left", vertical="center", wrap_text=True)
NUM1 = "#,##0.0;-#,##0.0;-"
NUM0 = "#,##0;-#,##0;-"
PRICE = "#,##0.00"
MONEY = "#,##0;-#,##0;-"
WAN = '0.0"万元"'


def boxrow(ws, r, c0, c1):
    for c in range(c0, c1 + 1):
        ws.cell(row=r, column=c).border = border


wb = Workbook()

# ================================================================ 引用条目表
ls = wb.active
ls.title = "引用条目"
ls["A1"] = "引用条目原文（深圳市龙岗区住房和建设局主编、龙岗区工程造价管理站承编，2019-10-15）"
ls["A1"].font = f_title
ls["A2"] = ("文件：《龙岗区小型建设工程和城中村综合整治工程参考价格区间》第二章「工程量清单综合单价区间」。"
            "计价依据：GB 50500-2013、深圳市建筑工程消耗量定额（2016）、《深圳市建设工程价格信息》2019 年 6 期、"
            "深圳市建设工程计价费率标准（2018）。适用于建筑安装工程费 200 万元以下的龙岗区小型工程。"
            "第二章说明：综合单价为分部分项工程费和措施项目工程费单价，概算单价上下浮动 5%。原文 PDF 见 参考资料/。")
ls["A2"].font = f_note
ls["A2"].alignment = left
ls.merge_cells("A2:I2")
ls.row_dimensions[2].height = 58
hd = ["文件序号", "项目编码", "项目名称", "项目特征（原文摘录）", "单位", "单价均值（元）", "概算区间·低（-5%）", "概算区间·高（+5%）", "页码"]
for c, h in enumerate(hd, 1):
    x = ls.cell(row=4, column=c, value=h)
    x.font = f_bold
    x.fill = fill_head
    x.alignment = center
    x.border = border
LGROW = {}
PAGES = {"1.9": "第 9 页（PDF 第 11 页）", "1.11": "第 9 页（PDF 第 11 页）", "1.3": "第 9 页（PDF 第 11 页）",
         "1.6": "第 9 页（PDF 第 11 页）", "1.2": "第 9 页（PDF 第 11 页）", "12.3": "第 19 页（PDF 第 21 页）",
         "12.1": "第 19 页（PDF 第 21 页）"}
for i, (k, (code, name, feat, unit, avg, lo, hi)) in enumerate(LG.items()):
    r = 5 + i
    LGROW[k] = r
    for c, v in enumerate([k, code, name, feat, unit, avg, lo, hi, PAGES[k]], 1):
        x = ls.cell(row=r, column=c, value=v)
        x.font = f_input if c in (6, 7, 8) else f_norm
        x.alignment = left if c in (4, 9) else center
        x.border = border
        if c in (6, 7, 8):
            x.number_format = PRICE
for c, w in enumerate([9, 16, 14, 58, 6, 12, 14, 14, 20], 1):
    ls.column_dimensions[CL(c)].width = w

# ================================================================ 脚手架面积
ss = wb.create_sheet("脚手架面积")
ss["A1"] = "外墙脚手架面积 = 外墙外边线长度 × 檐高（GB 50854 外脚手架计算规则；出屋面楼梯间部分未计）"
ss["A1"].font = f_bold
for c, h in enumerate(["楼栋", "外墙外边线长度（m）", "檐高（m）", "脚手架面积（m²）", "说明"], 1):
    x = ss.cell(row=3, column=c, value=h)
    x.font = f_bold
    x.fill = fill_head
    x.alignment = center
    x.border = border
notes_s = {"1栋": "(50 + 27) × 2；檐高 = 女儿墙顶 14.3 m（层高为照片估算）", "2栋": "同 1栋",
           "宿舍": "(33.7 + 11.5) × 2；檐高 16.6 m（照片估算）", "货仓部": "(16 + 10.5) × 2；檐高 4.3 m（照片估算）"}
for i, (b, per, h) in enumerate(SCAF):
    r = 4 + i
    ss.cell(row=r, column=1, value=b)
    ss.cell(row=r, column=2, value=per).font = f_input
    ss.cell(row=r, column=3, value=h).font = f_input
    ss.cell(row=r, column=4, value="=ROUND(B%d*C%d,1)" % (r, r)).number_format = NUM1
    ss.cell(row=r, column=5, value=notes_s[b])
    boxrow(ss, r, 1, 5)
SR = 4 + len(SCAF)
ss.cell(row=SR, column=1, value="合计").font = f_bold
ss.cell(row=SR, column=4, value="=SUM(D4:D%d)" % (SR - 1)).number_format = NUM1
boxrow(ss, SR, 1, 5)
for c, w in enumerate([10, 20, 12, 18, 52], 1):
    ss.column_dimensions[CL(c)].width = w

# ================================================================ 口径 A 测算
ws = wb.create_sheet("政府工程口径（仅对照）", 0)
ws["A1"] = "凯颜集团 · 稔田厂区经济版（只刷涂料）成本测算 · 政府工程口径（仅对照，不作为企业预算）"
ws["A1"].font = f_title
ws["A2"] = ("单价全部引用「引用条目」表（龙岗区住建局 / 造价站，2019-10-15，价格基准 2019 年 6 期信息价），金额为公式。"
            "按 GB 50500-2013，综合单价不含规费和税金；增值税按建筑服务一般计税 9% 单列。"
            "黄底行为文件中没有对应条目的项目，标「待询价」，不填数字，未计入合计。工程量为模型估算（层高、窗洞来自照片），需现场复核。")
ws["A2"].font = f_note
ws["A2"].alignment = left
ws.merge_cells("A2:L2")
ws.row_dimensions[2].height = 44
head = ["序号", "项目", "本项目做法", "工程量", "单位", "工程量来源", "引用条目（文件序号）",
        "单价·均值", "单价·低", "单价·高", "合价·均值（元）", "合价·低（元）", "合价·高（元）", "备注"]
HR = 4
for c, h in enumerate(head, 1):
    x = ws.cell(row=HR, column=c, value=h)
    x.font = f_bold
    x.fill = fill_head
    x.alignment = center
    x.border = border
R0 = HR + 1
priced = []
for i, (item, how, q, unit, src, ref, note) in enumerate(ROWS):
    r = R0 + i
    ws.cell(row=r, column=1, value=i + 1)
    ws.cell(row=r, column=2, value=item)
    ws.cell(row=r, column=3, value=how)
    qc = ws.cell(row=r, column=4)
    if q is None:                                         # 脚手架面积：引用脚手架面积表
        qc.value = "='脚手架面积'!D%d" % SR
        qc.font = f_norm
    else:
        qc.value = q
        qc.font = f_input
    qc.number_format = NUM1 if unit in ("m²", "m") else NUM0
    ws.cell(row=r, column=5, value=unit)
    ws.cell(row=r, column=6, value=src)
    if ref:
        lr = LGROW[ref]
        ws.cell(row=r, column=7, value="%s 第二章 %s %s %s" % (SRC, ref, LG[ref][0], LG[ref][1]))
        for col, src_col in ((8, "F"), (9, "G"), (10, "H")):
            x = ws.cell(row=r, column=col, value="='引用条目'!%s%d" % (src_col, lr))
            x.number_format = PRICE
        for col, pc in ((11, "H"), (12, "I"), (13, "J")):
            ws.cell(row=r, column=col, value="=ROUND(D%d*%s%d,0)" % (r, pc, r)).number_format = MONEY
        priced.append(r)
    else:
        ws.cell(row=r, column=7, value="待询价（文件无对应条目）")
        for col in range(1, 15):
            ws.cell(row=r, column=col).fill = fill_tbd
    ws.cell(row=r, column=14, value=note)
    for c in range(1, 15):
        x = ws.cell(row=r, column=c)
        x.border = border
        if c != 4 or not x.font.color:
            pass
        if c not in (4,):
            x.font = f_norm
        x.alignment = left if c in (2, 3, 6, 7, 14) else center
LAST = R0 + len(ROWS) - 1
sumrange = lambda col: "=SUM(%s%d:%s%d)" % (col, R0, col, LAST)

r = LAST + 2
ws.cell(row=r, column=2, value="合计（已有出处的项目，不含规费、税金）").font = f_bold
for col in ("K", "L", "M"):
    x = ws.cell(row=r, column=ord(col) - 64, value=sumrange(col))
    x.number_format = MONEY
    x.font = f_bold
boxrow(ws, r, 2, 13)
SUB = r
r += 1
ws.cell(row=r, column=2, value="增值税")
x = ws.cell(row=r, column=7, value=0.09)
x.font = f_input
x.number_format = "0%"
ws.cell(row=r, column=6, value="建筑服务一般计税税率（财政部 税务总局 海关总署公告 2019 年第 39 号）")
for col in ("K", "L", "M"):
    ws.cell(row=r, column=ord(col) - 64, value="=ROUND(%s%d*$G$%d,0)" % (col, SUB, r)).number_format = MONEY
boxrow(ws, r, 2, 13)
TAX = r
r += 1
ws.cell(row=r, column=2, value="合计（含增值税，不含规费和待询价项）").font = f_big
for col in ("K", "L", "M"):
    x = ws.cell(row=r, column=ord(col) - 64, value="=%s%d+%s%d" % (col, SUB, col, TAX))
    x.number_format = MONEY
    x.font = f_bold
boxrow(ws, r, 2, 13)
TOT = r
r += 1
ws.cell(row=r, column=2, value="同上（万元）").font = f_big
for col in ("K", "L", "M"):
    x = ws.cell(row=r, column=ord(col) - 64, value="=%s%d/10000" % (col, TOT))
    x.number_format = WAN
    x.font = f_big
    x.fill = fill_sum
boxrow(ws, r, 2, 13)
r += 1
ws.cell(row=r, column=2, value="其中：外墙脚手架（含税，万元）").font = f_norm
scaf_row = next(R0 + i for i, x in enumerate(ROWS) if x[0].startswith("外墙脚手架"))
for col in ("K", "L", "M"):
    x = ws.cell(row=r, column=ord(col) - 64, value="=%s%d*(1+$G$%d)/10000" % (col, scaf_row, TAX))
    x.number_format = WAN
boxrow(ws, r, 2, 13)

r += 2
caveats = [
    "口径说明：该文件是政府投资小型工程（城中村综合整治等）的参考价，按定额 + 信息价组价，含完整的双排脚手架、管理费和利润，通常高于民营厂房自行发包的成交价。",
    "价格时点：价格基准为 2019 年 6 期信息价。2019 年以来的人工、材料价格变化没有可引用的数据，本表未做调整。",
    "未计入：规费、待询价项（黄底）、空鼓修补（见「空鼓修补敏感性」表）、设计费、检测费。",
]
for t in caveats:
    ws.cell(row=r, column=2, value=t).font = f_warn if t.startswith("口径") else f_note
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=14)
    ws.cell(row=r, column=2).alignment = left
    ws.row_dimensions[r].height = 30
    r += 1
for c, w in enumerate([5, 36, 22, 10, 6, 30, 34, 9, 9, 9, 13, 13, 13, 36], 1):
    ws.column_dimensions[CL(c)].width = w
ws.row_dimensions[HR].height = 30
for rr in range(R0, LAST + 1):
    ws.row_dimensions[rr].height = 36
ws.freeze_panes = ws.cell(row=HR + 1, column=3)

# ================================================================ 空鼓修补敏感性
ks = wb.create_sheet("空鼓修补敏感性", 1)
ks["A1"] = "外墙空鼓修补（按空鼓面积占外墙涂料面积的比例测算）"
ks["A1"].font = f_bold
ks["A2"] = ("修补做法 = 立面块料拆除（第二章 1.6）+ 墙面一般抹灰（第二章 1.2），单价引用「引用条目」表均值（政府工程口径，企业自行发包通常更低）。"
            "空鼓率需现场敲击检测，下表只示意不同比例下的修补费用（不含税）。")
ks["A2"].font = f_note
ks["A2"].alignment = left
ks.merge_cells("A2:E2")
ks.row_dimensions[2].height = 32
ks["A4"] = "外墙涂料面积（m²）"
ks["B4"] = "='政府工程口径（仅对照）'!D%d" % R0
ks["B4"].number_format = NUM1
ks["A5"] = "修补综合单价（元/m²）"
ks["B5"] = "='引用条目'!F%d+'引用条目'!F%d" % (LGROW["1.6"], LGROW["1.2"])
ks["B5"].number_format = PRICE
for c, h in enumerate(["空鼓率", "修补面积（m²）", "修补费用（元，不含税）", "修补费用（万元）"], 1):
    x = ks.cell(row=7, column=c, value=h)
    x.font = f_bold
    x.fill = fill_head
    x.border = border
    x.alignment = center
for i, p in enumerate((0.01, 0.05, 0.10, 0.20)):
    rr = 8 + i
    x = ks.cell(row=rr, column=1, value=p)
    x.number_format = "0%"
    x.font = f_input
    ks.cell(row=rr, column=2, value="=ROUND($B$4*A%d,1)" % rr).number_format = NUM1
    ks.cell(row=rr, column=3, value="=ROUND(B%d*$B$5,0)" % rr).number_format = MONEY
    ks.cell(row=rr, column=4, value="=C%d/10000" % rr).number_format = '0.0'
    boxrow(ks, rr, 1, 4)
for c, w in enumerate([22, 16, 22, 16, 10], 1):
    ks.column_dimensions[CL(c)].width = w

# ================================================================ 企业自行发包测算（主表）
GOV = "政府工程口径（仅对照）"
q_other_items = [
    ("雨棚、门廊、窗顶滴水线", area(["经济版_雨棚门廊深灰涂料"], ALLB)),
    ("女儿墙、围墙、门卫压顶", area(["经济版_压顶深灰涂料"], ALLB)),
    ("宿舍阳台内墙", area(["经济版_阳台内墙涂料"], ALLB)),
    ("雨棚底、平台板底及板下隔墙",
     area(["经济版_雨棚底白涂料", "经济版_平台板底白涂料"], ALLB) + area(["经济版_外墙白涂料"], ("底层平台",))),
    ("围墙（双面）", area(["经济版_围墙灰涂料"], ("场地",))),
]
f_hl = Font(name=FONT, size=11, bold=True)
fill_in = PatternFill("solid", fgColor="FFFF00")
es = wb.create_sheet("企业自行发包测算", 0)
es["A1"] = "凯颜集团 · 稔田厂区经济版（只刷涂料）成本测算 · 企业自行发包口径"
es["A1"].font = f_title
es["A2"] = ("按普通企业自己找施工队的做法测算：主估算用网上公开的外墙翻新包干单价（含材料和人工）× 模型工程量；"
            "再用材料价、涂布率、深圳油漆工日薪做交叉核对。公开行情数据少、口径不一，每项都注明来源和可信度。"
            "蓝色为输入（可改），黑色为公式，黄底为假设或待填。金额不含税。")
es["A2"].font = f_note
es["A2"].alignment = left
es.merge_cells("A2:H2")
es.row_dimensions[2].height = 44
r = 4


def head_row(r, cols):
    for c, h in enumerate(cols, 1):
        x = es.cell(row=r, column=c, value=h)
        x.font = f_bold
        x.fill = fill_head
        x.alignment = center
        x.border = border


def sec(r, t):
    es.cell(row=r, column=1, value=t).font = f_big
    return r + 1


# ---- 一、工程量
r = sec(r, "一、工程量（来自三维模型，层高和窗洞为照片估算，需现场复核）")
head_row(r, ["项目", "面积（m²）", "", "", "", "", "", "说明"])
r += 1
QF = r
es.cell(row=r, column=1, value="外墙涂刷面积（旧马赛克 / 瓷片面）")
x = es.cell(row=r, column=2, value=q_facade)
x.font = f_input
x.number_format = NUM1
es.cell(row=r, column=8, value="1栋、2栋、宿舍、货仓部外墙 + 两处门卫室；含窗洞侧壁")
boxrow(es, r, 1, 8)
r += 1
o0 = r
for name, q in q_other_items:
    es.cell(row=r, column=1, value="其他刷涂面：" + name)
    x = es.cell(row=r, column=2, value=round(q, 1))
    x.font = f_input
    x.number_format = NUM1
    boxrow(es, r, 1, 8)
    r += 1
QO = r
es.cell(row=r, column=1, value="其他刷涂面合计").font = f_bold
es.cell(row=r, column=2, value="=SUM(B%d:B%d)" % (o0, r - 1)).number_format = NUM1
boxrow(es, r, 1, 8)
r += 1
QA = r
es.cell(row=r, column=1, value="全部刷涂面积").font = f_bold
es.cell(row=r, column=2, value="=B%d+B%d" % (QF, QO)).number_format = NUM1
boxrow(es, r, 1, 8)
r += 2

# ---- 二、主估算
r = sec(r, "二、主估算：市场包干单价 × 工程量（含材料和人工，不含税）")
head_row(r, ["项目", "面积（m²）", "单价·低（元/m²）", "单价·高（元/m²）", "金额·低（元）", "金额·高（元）", "可信度", "来源"])
r += 1
M1 = r
es.cell(row=r, column=1, value="外墙翻新（包工包料：清洗、底漆、腻子、面漆）")
es.cell(row=r, column=2, value="=B%d" % QF).number_format = NUM1
for c, v in ((3, 30), (4, 50)):
    x = es.cell(row=r, column=c, value=v)
    x.font = f_input
es.cell(row=r, column=7, value="低")
es.cell(row=r, column=8, value="知乎《墙面翻新价格丨旧房翻新多少钱》https://zhuanlan.zhihu.com/p/51897412：外墙翻新包工包料 30–50 元/m²。"
        "原文打不开，摘自搜索摘要；未说明地区、年份、是否含吊篮")
r += 1
M2 = r
es.cell(row=r, column=1, value="其他刷涂面（只刷漆）")
es.cell(row=r, column=2, value="=B%d" % QO).number_format = NUM1
for c, v in ((3, 10), (4, 20)):
    x = es.cell(row=r, column=c, value=v)
    x.font = f_input
es.cell(row=r, column=7, value="低")
es.cell(row=r, column=8, value="同上：外墙翻新仅涂漆 10–20 元/m²（这些部位为原涂料或混凝土面，不需要处理马赛克）")
for rr in (M1, M2):
    es.cell(row=rr, column=5, value="=ROUND(B%d*C%d,0)" % (rr, rr)).number_format = MONEY
    es.cell(row=rr, column=6, value="=ROUND(B%d*D%d,0)" % (rr, rr)).number_format = MONEY
    boxrow(es, rr, 1, 8)
    for c in range(1, 9):
        es.cell(row=rr, column=c).alignment = left if c in (1, 8) else center
    es.row_dimensions[rr].height = 44
r += 1
MS = r
es.cell(row=r, column=1, value="主估算小计（不含税）").font = f_hl
for c, col in ((5, "E"), (6, "F")):
    x = es.cell(row=r, column=c, value="=%s%d+%s%d" % (col, M1, col, M2))
    x.number_format = MONEY
    x.font = f_bold
boxrow(es, r, 1, 8)
r += 1
es.cell(row=r, column=1, value="主估算小计（万元）").font = f_hl
for c, col in ((5, "E"), (6, "F")):
    x = es.cell(row=r, column=c, value="=%s%d/10000" % (col, MS))
    x.number_format = WAN
    x.font = f_hl
    x.fill = fill_sum
boxrow(es, r, 1, 8)
r += 2

# ---- 三、交叉核对：材料费
r = sec(r, "三、交叉核对 ①：材料费（底漆一遍 + 面漆两遍；外墙另加柔性腻子一遍填马赛克缝）")
head_row(r, ["材料", "用量·低（kg/m²）", "用量·高（kg/m²）", "单价·低（元/kg）", "单价·高（元/kg）", "每 m² 材料费·低", "每 m² 材料费·高", "来源"])
r += 1
MATS_ROWS = [
    ("外墙面漆（两遍）", 0.20, 0.23, 32.15, 37.50, "all",
     "用量：三棵树外墙乳胶漆 SGT201 理论耗漆 9–10 m²/遍/kg（好住网 http://www.haolives.com/product/58768.html，单位原文有乱码）→两遍约 0.20 kg/m²；"
     "立邦弹性面涂供应商页 0.23 kg/m²（供应商网 https://m.gys.cn/waiqiangtuliao/4626046850.html）。单价：三棵树 SGT201 20kg 643 元；"
     "立邦 EX808 弹性 20kg 750 元（通合集团 https://geogrid-liantuo.com/products-b7/444.html，2022-10-19）"),
    ("外墙抗碱封闭底漆（一遍）", 0.10, 0.125, 13.50, 15.65, "all",
     "上海密恩诗外墙抗碱封闭底漆：理论涂布率 8–10 m²/kg；20kg 313 元，20 桶以上 270 元（https://www.zsq360.com/mall/show.php?itemid=651）"),
    ("外墙柔性耐水腻子（一遍，只用于马赛克外墙）", 1.0, 1.5, 1.0, 2.0, "facade",
     "用量：一遍 1–1.5 kg/m²（土木在线《腻子和涂料油漆用量计算》https://bbs.co188.com/thread-10323611-1-1.html）；"
     "单价：20kg 约 20–40 元（1688 外墙耐水腻子 https://www.1688.com/market/-CDE2C7BDC4CDCBAEC4E5D7D3.html）"),
]
mat_rows = []
for name, ul, uh, pl, ph, scope, src in MATS_ROWS:
    es.cell(row=r, column=1, value=name)
    for c, v in ((2, ul), (3, uh), (4, pl), (5, ph)):
        x = es.cell(row=r, column=c, value=v)
        x.font = f_input
        x.number_format = "0.000" if c in (2, 3) else PRICE
    es.cell(row=r, column=6, value="=ROUND(B%d*D%d,2)" % (r, r)).number_format = PRICE
    es.cell(row=r, column=7, value="=ROUND(C%d*E%d,2)" % (r, r)).number_format = PRICE
    es.cell(row=r, column=8, value=src)
    boxrow(es, r, 1, 8)
    for c in range(1, 9):
        es.cell(row=r, column=c).alignment = left if c in (1, 8) else center
    es.row_dimensions[r].height = 58
    mat_rows.append((r, scope))
    r += 1
MT = r
es.cell(row=r, column=1, value="材料费合计（元）").font = f_bold
lo_terms = "+".join("F%d*$B$%d" % (rr, QA if sc == "all" else QF) for rr, sc in mat_rows)
hi_terms = "+".join("G%d*$B$%d" % (rr, QA if sc == "all" else QF) for rr, sc in mat_rows)
es.cell(row=r, column=6, value="=ROUND(" + lo_terms + ",0)").number_format = MONEY
es.cell(row=r, column=7, value="=ROUND(" + hi_terms + ",0)").number_format = MONEY
es.cell(row=r, column=8, value="底漆、面漆按全部刷涂面积，腻子只按外墙面积；未计损耗、马赛克专用界面剂（需询价）")
boxrow(es, r, 1, 8)
es.cell(row=r, column=8).alignment = left
r += 1
es.cell(row=r, column=1, value="材料费占主估算的比例")
es.cell(row=r, column=6, value="=F%d/E%d" % (MT, MS)).number_format = "0%"
es.cell(row=r, column=7, value="=G%d/F%d" % (MT, MS)).number_format = "0%"
es.cell(row=r, column=8, value="低对低、高对高")
boxrow(es, r, 1, 8)
r += 2

# ---- 四、交叉核对：人工
r = sec(r, "四、交叉核对 ②：扣掉材料费后，主估算里能付多少人工（含吊篮、施工方利润）")
head_row(r, ["项目", "低", "高", "", "", "", "", "说明 / 来源"])
r += 1
L1 = r
es.cell(row=r, column=1, value="主估算 − 材料费（元）")
es.cell(row=r, column=2, value="=E%d-F%d" % (MS, MT)).number_format = MONEY
es.cell(row=r, column=3, value="=F%d-G%d" % (MS, MT)).number_format = MONEY
es.cell(row=r, column=8, value="这部分要覆盖人工、吊篮和施工方利润")
r += 1
L2 = r
es.cell(row=r, column=1, value="深圳油漆工日薪（元/天）")
for c, v in ((2, 300), (3, 350)):
    x = es.cell(row=r, column=c, value=v)
    x.font = f_input
es.cell(row=r, column=8, value="土巴兔《2026年在深圳装修房子要花多少钱》（2026-01-27）https://www.to8to.com/yezhu/z354158.html：深圳油漆工 300–350 元/天")
r += 1
L3 = r
es.cell(row=r, column=1, value="若全部用于人工，可请工日数")
es.cell(row=r, column=2, value="=ROUND(B%d/C%d,0)" % (L1, L2)).number_format = NUM0
es.cell(row=r, column=3, value="=ROUND(C%d/B%d,0)" % (L1, L2)).number_format = NUM0
es.cell(row=r, column=8, value="低 = 主估算低 ÷ 日薪高；高 = 主估算高 ÷ 日薪低")
r += 1
L4 = r
es.cell(row=r, column=1, value="需要的施工遍数 × 面积（m²·遍）")
x = es.cell(row=r, column=2, value="=B%d*5+B%d*3" % (QF, QO))
x.number_format = NUM0
es.cell(row=r, column=3, value="=B%d" % r).number_format = NUM0
es.cell(row=r, column=8, value="外墙 5 遍（清洗、底漆、腻子、面漆两遍），其他面 3 遍（底漆、面漆两遍）")
r += 1
es.cell(row=r, column=1, value="隐含工效（m²/人/天/遍）").font = f_bold
es.cell(row=r, column=2, value="=ROUND(B%d/B%d,0)" % (L4, L3)).number_format = NUM0
es.cell(row=r, column=3, value="=ROUND(C%d/C%d,0)" % (L4, L3)).number_format = NUM0
es.cell(row=r, column=8, value="对照：土巴兔问答「墙面涂料每人每天可以施工多少平」称单面墙约 50 m²/天（较宽松）"
        "https://www.to8to.com/ask/k8709091.html。隐含工效高于此值，说明包干价偏紧；低于此值说明有余量")
for rr in range(L1, r + 1):
    boxrow(es, rr, 1, 8)
    es.cell(row=rr, column=8).alignment = left
    es.row_dimensions[rr].height = 32
r += 2

# ---- 五、可能另计
r = sec(r, "五、可能另计的项目（主估算不一定包含，签约时要问清）")
head_row(r, ["项目", "数量", "单位", "单价·低", "单价·高", "金额·低（元）", "金额·高（元）", "说明 / 来源"])
r += 1
D1 = r
es.cell(row=r, column=1, value="吊篮租金（若报价不含）")
x = es.cell(row=r, column=2, value=9)
x.font = f_input
x.fill = fill_in
es.cell(row=r, column=3, value="台·月")
for c, v in ((4, 1500), (5, 1650)):
    x = es.cell(row=r, column=c, value=v)
    x.font = f_input
es.cell(row=r, column=6, value="=ROUND(B%d*D%d,0)" % (r, r)).number_format = MONEY
es.cell(row=r, column=7, value="=ROUND(B%d*E%d,0)" % (r, r)).number_format = MONEY
es.cell(row=r, column=8, value="数量为假设（6 台 × 1.5 个月，可改）。租金：河南好运建筑设备租赁公司页面，月租 1500–1650 元/台，"
        "安拆另计（约 2020 年，非深圳）http://www.zz-haoyun.com/news/531.html，原文打不开，摘自搜索摘要。进场安拆费需询价")
boxrow(es, r, 1, 8)
es.cell(row=r, column=8).alignment = left
es.row_dimensions[r].height = 58
r += 1
TBD = [
    ("吊篮进场、安装、拆除、移位费", "需询价"),
    ("平台钢柱、钢梁除锈刷防锈漆（%.1f m²）" % area(["经济版_钢构深灰漆"], ALLB), "需询价"),
    ("雨水管刷漆（约 168 m）", "需询价"),
    ("女儿墙开颜标识、楼号、门廊标识喷涂（7 处）", "需询价，先出样稿"),
    ("铲除旧标语、招工横幅并修补（3 处）", "需询价"),
    ("外窗清洗（264 樘）", "需询价"),
    ("外墙空鼓修补", "先敲击检测空鼓率，再按实际面积报价"),
]
for name, note in TBD:
    es.cell(row=r, column=1, value=name)
    es.cell(row=r, column=8, value=note)
    for c in range(1, 9):
        es.cell(row=r, column=c).fill = fill_tbd
    boxrow(es, r, 1, 8)
    r += 1
r += 1

# ---- 六、汇总
r = sec(r, "六、汇总")
head_row(r, ["口径", "低（元）", "高（元）", "低（万元）", "高（万元）", "", "", "说明"])
r += 1
S1 = r
es.cell(row=r, column=1, value="主估算（不含税）").font = f_bold
es.cell(row=r, column=2, value="=E%d" % MS).number_format = MONEY
es.cell(row=r, column=3, value="=F%d" % MS).number_format = MONEY
es.cell(row=r, column=8, value="报价若已含吊篮，按这一行")
r += 1
S2 = r
es.cell(row=r, column=1, value="主估算 + 吊篮租金（不含税）").font = f_bold
es.cell(row=r, column=2, value="=E%d+F%d" % (MS, D1)).number_format = MONEY
es.cell(row=r, column=3, value="=F%d+G%d" % (MS, D1)).number_format = MONEY
es.cell(row=r, column=8, value="报价不含吊篮时按这一行；仍不含第五部分的需询价项")
r += 1
S3 = r
es.cell(row=r, column=1, value="如开票：小规模纳税人增值税")
x = es.cell(row=r, column=6, value=0.01)
x.font = f_input
x.number_format = "0%"
es.cell(row=r, column=2, value="=ROUND(B%d*$F$%d,0)" % (S2, r)).number_format = MONEY
es.cell(row=r, column=3, value="=ROUND(C%d*$F$%d,0)" % (S2, r)).number_format = MONEY
es.cell(row=r, column=8, value="财政部 税务总局公告 2023 年第 19 号：小规模纳税人减按 1% 征收，执行至 2027-12-31；"
        "一般纳税人建筑服务为 9%，可把 F 列改成 9%")
r += 1
S4 = r
es.cell(row=r, column=1, value="主估算 + 吊篮 + 税（如开票）").font = f_hl
es.cell(row=r, column=2, value="=B%d+B%d" % (S2, S3)).number_format = MONEY
es.cell(row=r, column=3, value="=C%d+C%d" % (S2, S3)).number_format = MONEY
for rr in (S1, S2, S3, S4):
    es.cell(row=rr, column=4, value="=B%d/10000" % rr).number_format = WAN
    es.cell(row=rr, column=5, value="=C%d/10000" % rr).number_format = WAN
    boxrow(es, rr, 1, 8)
    es.cell(row=rr, column=8).alignment = left
    es.row_dimensions[rr].height = 32
for c in (4, 5):
    es.cell(row=S4, column=c).fill = fill_sum
    es.cell(row=S4, column=c).font = f_hl
r += 1
es.cell(row=r, column=1, value="对照：政府工程口径（龙岗区造价站 2019 参考价，含双排脚手架、9% 增值税）")
es.cell(row=r, column=4, value="='%s'!L%d" % (GOV, TOT + 1)).number_format = WAN
es.cell(row=r, column=5, value="='%s'!M%d" % (GOV, TOT + 1)).number_format = WAN
es.cell(row=r, column=8, value="见「%s」表，仅说明政府项目计价会高很多，不作为本项目预算" % GOV)
boxrow(es, r, 1, 8)
es.cell(row=r, column=8).alignment = left
r += 2

# ---- 七、用隔壁楼核对
r = sec(r, "七、最可靠的核对：用隔壁楼的实际成交价")
es.cell(row=r, column=1, value="问到隔壁楼外墙修缮的外墙面积和总价（以及是否含吊篮、是否刷过底漆和腻子），填在黄色格子里，自动折算到本项目外墙。")
es.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
r += 1
N1 = r
es.cell(row=r, column=1, value="隔壁楼外墙面积（m²）")
es.cell(row=r, column=2).fill = fill_in
r += 1
es.cell(row=r, column=1, value="隔壁楼总价（元）")
es.cell(row=r, column=2).fill = fill_in
r += 1
es.cell(row=r, column=1, value="隔壁楼单价（元/m²）")
es.cell(row=r, column=2, value='=IF(OR(B%d="",B%d=""),"",B%d/B%d)' % (N1, N1 + 1, N1 + 1, N1)).number_format = PRICE
r += 1
es.cell(row=r, column=1, value="按隔壁单价折算本项目外墙（万元）")
es.cell(row=r, column=2, value='=IF(B%d="","",ROUND(B%d*B%d/10000,1))' % (r - 1, r - 1, QF)).number_format = "0.0"
for rr in range(N1, r + 1):
    boxrow(es, rr, 1, 2)

for c, w in enumerate([44, 14, 14, 14, 14, 14, 14, 90], 1):
    es.column_dimensions[CL(c)].width = w

wb.calculation.fullCalcOnLoad = True
os.makedirs(os.path.dirname(OUT), exist_ok=True)
tmp = OUT + ".tmp.xlsx"
wb.save(tmp)
os.replace(tmp, OUT)
print(OUT)
print("facade m2", q_facade)
