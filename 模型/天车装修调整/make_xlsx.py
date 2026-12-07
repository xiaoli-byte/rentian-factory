# -*- coding: utf-8 -*-
"""天车轨道对装修（灯具、天花、空调、电气、消防）的调整清单 xlsx，给装修公司。读 adjust.json。"""
import sys, os, json
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

D = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = sys.argv[2]
FLOORS = ["28栋2F", "26栋3F", "26栋2F"]
CEIL = {"28栋2F": "600×600 无尘板吊顶，CH 3000", "26栋3F": "600×600 方格吊顶，图上没标高度", "26栋2F": "不做吊顶（原顶白色乳胶漆），条形灯吊装"}
VL = {"28栋2F": ("28栋 1F→2F", 4.97, 6.17, 44.04, 45.04, "28栋 2F 楼板"),
      "26栋": ("26栋 1F→3F", 5.07, 6.27, 44.92, 45.90, "26栋 2F、3F 楼板")}


def mv_words(dx, dy):
    """局部坐标位移 → 方向说明（实际方位 + 匠芯图上方向：图上往上 = 东、往左 = 北）"""
    parts, pic = [], []
    if abs(dy) > 0.01:
        parts.append("往%s %.1f m" % ("北" if dy > 0 else "南", abs(dy)))
        pic.append("图上往%s" % ("左" if dy > 0 else "右"))
    if abs(dx) > 0.01:
        parts.append("往%s %.1f m" % ("东" if dx > 0 else "西", abs(dx)))
        pic.append("图上往%s" % ("上" if dx > 0 else "下"))
    return "、".join(parts) + "（" + "、".join(pic) + "）"


rows = []   # 楼层, 类别, 编号, 图纸, 现位置, 问题, 调整要求, 调整后位置, 挪动, 备注
for fl in FLOORS:
    v = D[fl]
    for m in v["moves"]:
        typ = "600×600 板灯" if m["typ"] == "板灯" else "条形灯（约 1.2 m）"
        prob = "灯在天车轨道带内（轨道中心线两侧各 0.35 m），灯边离轨道中心线 %.2f m：会被轨道和小车挡光，吊杆可能穿灯，换灯够不着" % m["edge"]
        to = m["to"]
        req = "挪到「调整后位置」，仍按 600 天花模数对齐" if fl != "26栋2F" else "挪到「调整后位置」；吊链长度照原设计"
        rows.append((fl, "灯具挪位", m["no"], v["page_ceiling"], "lx %.2f / ly %.2f" % (m["x"], m["y"]), "%s：%s" % (typ, prob), req,
                     "lx %.2f / ly %.2f" % (to[0], to[1]) if to else "待定", mv_words(to[0] - m["x"], to[1] - m["y"]) if to else "",
                     "所在：%s；挪后灯边离轨道中心线 ≥ 0.35 m，不压柱、不过墙、不压空调天花机" % (m["room"] or "")))
    if v["moves"]:
      rows.append((fl, "灯具挪位（连带）", "—", v["page_ceiling"] + "，及同层灯具尺寸图、开关连线图、照明走线图", "—",
                 "上面这些灯挪位后，灯具尺寸、开关回路、照明走线跟着变",
                 "按挪后的灯位重出灯具尺寸图、开关连线图、照明走线图；线管、线槽也不要走在轨道带内（会被吊杆打断）", "—", "", ""))
    # 天花
    if fl == "26栋2F":
        rows.append((fl, "天花", "—", v["page_ceiling"], "整层轨道沿线", "不做吊顶，条形灯吊装；轨道也吊在楼板 / 梁下",
                     "轨道带内不放吊装灯、不走吊装线槽；轨道带外的灯，灯底高度不低于轨道顶面（轨道顶面高度以厂家安装为准）", "—", "", "轨道路线见标注图"))
    else:
        rows.append((fl, "天花", "—", v["page_ceiling"], "整层轨道沿线（轨道长约 %.0f m）" % v["rail_len"],
                     "%s。天车厂家先打孔、装吊杆和轨道，再做天花：轨道吊在吊顶下面，吊杆要穿过吊顶到楼板 / 梁" % CEIL[fl],
                     "① 天车吊杆间距取 600 的倍数（如 1.8 / 2.4 m），落在天花分格线上（龙骨缝里），天花板只在板角切小缺口、不在板中间开孔；天花龙骨、吊筋避开轨道吊杆，吊杆位置进场后按厂家已装好的实物量；② 每根吊杆穿吊顶处开孔、加套管或收口条，"
                     + ("用密封胶封严（无尘车间，不能漏风漏尘）" if fl == "28栋2F" else "用密封胶封严（无尘车间）")
                     + "；③ 轨道正上方那条吊顶板留可拆，方便以后检修吊杆", "—", "",
                     "吊顶底面不得低于轨道顶面；轨道顶面高度以厂家安装为准" + ("（轨道中心设计高 2.85 m，吊顶 3.0 m）" if fl == "28栋2F" else "；匠芯图上要补标吊顶高度")))
    # 空调
    for p in v["pipes"]:
        rows.append((fl, "空调管线", p["no"], v["page_ac"], "lx %.2f / ly %.2f" % (p["x"], p["y"]),
                     "冷媒管 / 冷凝水管和天车轨道交叉",
                     ("管子在吊顶内走" if fl != "26栋2F" else "管子贴楼板走") + "，和轨道吊杆错开，吊杆两侧各留 ≥ 0.15 m；不得借轨道吊杆做管道支架；冷凝水管坡度要连续，不得被吊杆打断",
                     "管位不变，避开吊杆", "", "吊杆位置以厂家安装为准"))
    a = v["ac"][0]
    rows.append((fl, "空调天花机", "—", v["page_ac"], "离轨道最近的一台：lx %.2f / ly %.2f" % (a[0], a[1]),
                 "天花机都在轨道带外，最近一台离轨道中心线 %.2f m" % a[2], "不用挪；天花机检修口、出风口不要朝轨道一侧开在轨道带内", "—", "",
                 "空调图底图是 11-13 平面，机位按最新平面复核时，新机位也要离轨道中心线 ≥ 1.0 m"))
# 楼层共用
for k, (nm, x0, x1, y0, y1, slab) in VL.items():
    rows.append((k, "楼板开洞", "—", "拆除墙体图 / 地面铺贴图 / 天花布置图", "lx %.2f–%.2f / ly %.2f–%.2f（%s）" % (x0, x1, y0, y1, nm),
                 "垂直输送机（%s）要穿 %s，匠芯图上没有开洞" % (nm, slab),
                 "按输送机厂家给的洞口尺寸开洞（要结构核算），洞口四周地面、吊顶收边；天车取箱点就在洞口上方", "—", "", "洞口尺寸、加固以输送机厂家和结构为准"))
for fl in FLOORS:
    rows.append((fl, "电气预留", "—", "插座布置图 / 系统配电图 / 弱电布置图",
                 "取箱点（垂直输送机旁）lx %.2f / ly %.2f" % tuple(D[fl]["pick"]),
                 "天车轨道要供电、控制，匠芯图上没有",
                 "在取箱点附近预留天车电源（独立回路，容量、电压按厂家）和一个网络点；轨道沿线供电（滑触线 / 拖链）由厂家做", "—", "", "容量待厂家"))
rows.append(("三层", "消防、监控", "—", "消防图（未出）/ 凯颜1124监控点位", "轨道沿线",
             "消防图还没出；监控点位图没和轨道核过",
             "烟感、喷淋头、应急灯、疏散指示、摄像头都不要装在轨道带内，喷淋头不要被轨道和小车挡住；出图后再和天车路线叠一次", "—", "", ""))
rows.append(("三层", "施工顺序", "—", "—", "—",
             "天车厂家先打孔、装吊杆和轨道，装修公司后做天花和灯",
             "① 装修公司按本清单改灯位、改图后再订灯具和天花材料；② 天车厂家装吊杆、轨道；③ 装修公司进场量吊杆实际位置，做龙骨、空调管、线管；④ 封天花、装灯；⑤ 天车调试",
             "—", "", "这样灯和天花不用装了再拆"))

wb = Workbook()
ws0 = wb.active
ws0.title = "说明"
intro = [
    ("天车轨道对装修的调整清单", True),
    ("日期：2026-12-04", False),
    ("用途：天车（空中输送小车）轨道先由厂家安装，装修公司后做天花和灯。下面这些灯、天花、空调管线要按清单先改，免得装了再拆。", False),
    ("涉及楼层：28栋2F、26栋3F、26栋2F（只有这三层有天车）。", False),
    ("对照的图纸：匠芯 11-28 施工图（天花布置图）、匠芯 11-24 空调布置图。", False),
    ("坐标：lx = 从西墙外皮往东量，ly = 从南墙外皮往北量，单位 m。匠芯图上：往上 = 东，往左 = 北。", False),
    ("轨道带：轨道中心线两侧各 0.35 m（轨道 + 小车 + 吊挂件）。轨道中心设计高 2.85 m。", False),
    ("编号：L = 要挪的灯，G = 和轨道交叉的空调管，和同目录的标注图一致（红圈 = 原灯位，绿框 = 挪到的位置，蓝框 = 接料台，灰色虚线 = 原来的轨道）。", False),
    ("轨道布置原则（2026-11-30 重排；12-04 产线长度改成只取 14 / 16 m 后按新线头重排）：", True),
    ("  ① 主轨还在主通道里，但不压通道中线，改在两列灯之间；支轨走线头外面的横通道，绕开整排灯和空调天花机，不和空调管交叉。", False),
    ("  ② 小车不从工位头顶过：放箱点不在线头台面上，改在线头外接的接料台（延伸辊道，宽 0.7 m，和台面一样高）上；轨道离线两侧坐人的范围（线边 0.8 m）都在外面。", False),
    ("  ③ 每条线线头外都有接料台，没有放在线头台面上的放箱点；接料台外端到对面（墙、设备、下一条线）都留 ≥ 1.6 m（潜伏 AGV 单行）。26栋2F 线5 12-04 改成南北向，北头支轨沿车间（中）北边往东接到线5 线头。", False),
    ("  ④ 躲不开要挪的灯：26栋3F 取箱点那段 1 盏板灯；26栋2F 不做吊顶（吊装灯），取箱点往东到走廊那段轨道正上方 1 盏条形灯、线3 / 线4 线头外横通道上方 2 盏条形灯。", False),
    ("天车路线是现行方案的示意路线，厂家定型后如有变化，本清单要重核。灯位从匠芯 PDF 读出，误差约 0.1 m。", False),
    ("汇总：", True),
]
for fl in FLOORS:
    v = D[fl]
    intro.append(("  %s：%s；轨道约 %.0f m；要挪的灯 %d 盏；空调管交叉 %d 处；天花机不用挪" % (fl, CEIL[fl], v["rail_len"], len(v["moves"]), len(v["pipes"])), False))
for i, (t, b) in enumerate(intro, 1):
    c = ws0.cell(row=i, column=1, value=t)
    c.font = Font(name="微软雅黑", size=14 if i == 1 else 11, bold=b)
    c.alignment = Alignment(wrap_text=True, vertical="top")
ws0.column_dimensions["A"].width = 120

ws = wb.create_sheet("调整清单")
head = ["序号", "楼层", "类别", "图上编号", "匠芯图纸", "现位置", "问题", "调整要求", "调整后位置", "挪动", "备注"]
widths = [6, 9, 14, 9, 30, 24, 44, 54, 18, 30, 36]
thin = Side(style="thin", color="999999")
for j, (h, w) in enumerate(zip(head, widths), 1):
    c = ws.cell(row=1, column=j, value=h)
    c.font = Font(name="微软雅黑", bold=True, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor="1E2A3A")
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border = Border(top=thin, bottom=thin, left=thin, right=thin)
    ws.column_dimensions[c.column_letter].width = w
FILL = {"灯具挪位": "FDECEC", "灯具挪位（连带）": "FDF5F5", "天花": "FFF6E0", "空调管线": "F2E8FA", "空调天花机": "EEF5FC",
        "楼板开洞": "FFF6E0", "电气预留": "EAF6EE", "消防、监控": "EEEEEE", "施工顺序": "EEEEEE"}
for i, r in enumerate(rows, 1):
    vals = (i,) + r
    for j, val in enumerate(vals, 1):
        c = ws.cell(row=i + 1, column=j, value=val)
        c.font = Font(name="微软雅黑", size=10)
        c.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center" if j in (1, 2, 4) else "left")
        c.border = Border(top=thin, bottom=thin, left=thin, right=thin)
        c.fill = PatternFill("solid", fgColor=FILL.get(r[1], "FFFFFF"))
ws.freeze_panes = "A2"
ws.auto_filter.ref = "A1:K%d" % (len(rows) + 1)
ws.page_setup.orientation = "landscape"
ws.page_setup.paperSize = ws.PAPERSIZE_A3
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_title_rows = "1:1"
wb.active = 1
wb.save(OUT)
print("rows", len(rows), OUT)
