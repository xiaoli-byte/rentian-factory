# -*- coding: utf-8 -*-
"""26栋1F 两排行车 × 洁净吊顶对装修（灯具、吊顶、点位、电气）的调整清单 xlsx，给装修公司。读 crane_fitout.py 出的 crane_fitout.json。
12-02 用户「按吸顶洁净灯重出」：灯全部改吊顶上的吸顶洁净灯，行车跨里用薄型 / 嵌入式。空调凯颜自行定做，不在本清单。
运行：python -X utf8 模型/行车装修调整/make_xlsx.py <crane_fitout.json> <输出 xlsx>"""
import sys, json
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

D = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = sys.argv[2]
CR = D["cranes"]
PAGE = "%s（一楼天花布置图）" % D["src"]["ceiling"]
FL = "26栋1F"
CEIL, LOW, GT, PR = D["ceil"], D["low"], D["girder_top"], D["protrude"]
NONE = bool(D.get("none"))   # 12-16 甲方「注塑车间不做吊顶了」（洁净区保留）：洁净区不吊顶，灯贴梁底 / 楼板底装，最低点 ≥ LOW
BEAM = 4.41                  # 实测最低梁底（装修公司 11-13）
CN = lambda k: "—" if k is None else CR[k]["name"]
WHY = {"高效送风口": "压到高效送风口", "回风柱": "压到回风柱", "柱子": "压到柱子"}

rows = []   # 楼层, 类别, 编号, 图纸, 现位置, 行车跨, 问题, 调整要求, 调整后位置, 备注
RAISE = D["raise_"]
CAT = ({"bay": "灯具（洁净区·行车跨里）", "ceil": "灯具（洁净区·跨外）", "raise": "灯具（行车 3 房间）"} if NONE else
       {"bay": "灯具（吊顶下·行车跨里）", "ceil": "灯具（吊顶下·跨外）", "raise": "灯具（行车 3 房间）"})
for m in D["lamps"]:
    if m["cat"] == "keep":
        continue
    to = m["to"]
    prob = "条形灯（约 %.1f m），原设计吊装" % max(m["w"], m["h"])
    if m["cat"] in ("bay", "ceil") and NONE:
        prob += "；车间改百万级洁净车间，不做吊顶（甲方 12-16 定）"
    elif m["cat"] in ("bay", "ceil"):
        prob += "；车间改百万级洁净车间、做 %.2f m 洁净吊顶" % CEIL
    if m["cat"] == "bay" and NONE:
        prob += "；在行车跨里，行车主梁（顶约 %.2f m）在下面扫过，离最低梁底（实测 %.2f m）只有约 %.0f cm" % (GT, BEAM, (BEAM - GT) * 100)
    elif m["cat"] == "bay":
        prob += "；在行车跨里，吊顶下只有约 %.0f cm 给行车主梁（主梁顶约 %.2f m）" % ((CEIL - GT) * 100, GT)
    if m["cat"] == "raise":
        prob += "；在模仓 / 模具保养维修那一间（洁净隔墙外，不做洁净吊顶），行车 3 的主梁（顶约 %.2f m）在下面扫过" % GT
    if to:
        prob += "；" + "、".join(WHY[w] for w in m["why"]) + "（离开不到 %.1f m）" % D["clr"]
    req = {"bay": ("改洁净灯，贴梁底 / 楼板底吸顶安装（不用吊线、吊链），灯最低点 ≥ %.2f m；正好在梁下的贴梁底装（实测最低梁底 %.2f m，灯体厚 ≤ %.2f m），梁窝里的装到楼板下或用短支架" % (LOW, BEAM, BEAM - LOW)
                   if NONE else "改薄型 / 嵌入式洁净灯，装在吊顶上，突出吊顶 ≤ %.0f cm（灯最低点 ≥ %.2f m）" % (PR * 100, LOW)),
           "ceil": ("改洁净灯，贴梁底 / 楼板底吸顶安装（不用吊线、吊链），安装高度同行车跨里（灯最低点 ≥ %.2f m），全车间一个高度" % LOW if NONE else "改吸顶洁净灯，装在吊顶上"),
           "raise": "提高安装：吸顶或短吊链装到楼板下，灯最低点 ≥ %.2f m；正好在梁下的贴梁底装（实测最低梁底 4.41 m，灯体厚 ≤ 0.06 m）" % RAISE}[m["cat"]]
    if to:
        req += "；挪到「调整后位置」"
    note = {"bay": ("灯体、支架、线管都不得低于 %.2f m" % LOW if NONE else "按吊顶板模数微调时，跨里的灯仍要满足突出 ≤ %.0f cm" % (PR * 100)), "ceil": "", "raise": "平面位置不变；行车 3 的轨道、吊杆位置以厂家为准，灯避开"}[m["cat"]]
    rows.append((FL, CAT[m["cat"]], m["no"], PAGE, "lx %.2f / ly %.2f" % (m["x"], m["y"]), CN(m["crane"]),
                 prob, req, "lx %.2f / ly %.2f" % tuple(to) if to else "位置不变", note))
nc = D["cnt"]
n_light = nc["bay"] + nc["ceil"] + nc["raise"]
if NONE:
    rows.append((FL, "灯具（连带）", "—", PAGE + "，及灯具尺寸图、开关连线图、照明走线图", "—", "全车间",
                 "%d 盏灯改了型号或安装高度" % n_light,
                 "① 按改后的安装高度复核照度，不够就加灯（新加的灯同样按所在区域的要求）；② 洁净区的灯用洁净型（表面平整、不积尘、可擦洗），线管进灯处密封；"
                 "③ 照明线管、线槽贴梁、贴楼板走，行车跨里不得低于 %.2f m，不得固定在行车轨道梁、牛腿、吊杆上；④ 按改后的灯位、型号重出灯具、照明走线图" % LOW, "—", "灯具型号、功率由装修公司定"))
    rows.append((FL, "灯具（照原设计）", "—", PAGE, "东侧通道、北头物流区、会议室、办公室（南）、楼梯间等", "—",
                 "其余 %d 盏既不在洁净区里、也不在行车跨里" % nc["keep"], "照原设计", "—", ""))
    rows.append((FL, "顶面 × 行车", "—", "（匠芯图上没有）", "两个行车跨", "行车 1、2 跨",
                 "洁净区不吊顶：行车主梁顶约 %.2f m（估），最低梁底 %.2f m（实测），中间约 %.0f cm" % (GT, BEAM, (BEAM - GT) * 100),
                 "① 行车跨里梁下的任何东西（灯、风口、喷头、探测器、线管、风管、水管）最低点不低于 %.2f m；② 吊杆、支架不得固定在行车轨道梁、牛腿上；"
                 "③ 楼板底、梁和明装管线的防尘处理（涂装）在行车安装前做完" % LOW, "—", "间隙不够时由行车厂家压低主梁；顶面防尘处理的做法由净化专业定"))
    rows.append((FL, "梁下的其他点位", "—", "消防图（未出）/ 监控点位 / 净化空调图", "两个行车跨", "行车 1、2 跨",
                 "高效送风口、喷淋头、烟感、摄像头、广播、应急灯、疏散指示还没和行车核过",
                 "行车跨里装在梁下、梁窝里的都不得低于 %.2f m（高效送风口带箱体装在梁窝里，出风面不低于这个高度；喷头装在楼板下）；应急灯、疏散指示装墙上或柱上（3 m 以下）；"
                 "喷头被行车主梁遮挡的情况由消防设计按 GB 50084 复核" % LOW, "—", "空调（含高效送风口）凯颜自行定做，这里只提高度要求"))
else:
    rows.append((FL, "灯具（连带）", "—", PAGE + "，及灯具尺寸图、开关连线图、照明走线图", "—", "全车间",
                 "%d 盏灯改了型号或安装高度" % n_light,
                 "① 按改后的安装高度复核照度，不够就加灯（新加的灯同样按所在区域的要求）；② 洁净吊顶上的灯和吊顶板接缝密封（洁净车间不漏尘）；"
                 "③ 照明线管、线槽走吊顶上面 / 贴楼板走，不得固定在行车轨道梁、牛腿、吊杆上；④ 按改后的灯位、型号重出灯具、照明走线图", "—", "灯具型号、功率由装修公司定"))
    rows.append((FL, "灯具（照原设计）", "—", PAGE, "东侧通道、北头物流区、会议室、办公室（南）、楼梯间等", "—",
                 "其余 %d 盏既不在洁净吊顶下、也不在行车跨里" % nc["keep"], "照原设计", "—", ""))
    rows.append((FL, "吊顶 × 行车", "—", "（匠芯图上没有）", "两个行车跨", "行车 1、2 跨",
                 "洁净吊顶底面 %.2f m，行车主梁顶约 %.2f m（估），中间只有约 %.0f cm" % (CEIL, GT, (CEIL - GT) * 100),
                 "① 行车跨里吊顶任何一点（含龙骨、收边条、接缝压条）不低于 %.2f m，吊顶平整度按这个控制；② 吊顶吊杆、龙骨不得固定在行车轨道梁、牛腿上；"
                 "③ 行车跨里吊顶下面不吊任何东西" % LOW, "—", "间隙不够时，要么行车厂家压低主梁，要么吊顶在行车跨里局部抬到梁间"))
    rows.append((FL, "吊顶上的其他点位", "—", "消防图（未出）/ 监控点位 / 净化空调图", "两个行车跨", "行车 1、2 跨",
                 "高效送风口、喷淋头、烟感、摄像头、广播、应急灯、疏散指示还没和行车核过",
                 "行车跨里装在吊顶上的都要齐平或突出 ≤ %.0f cm（喷淋用隐蔽型 / 齐平型，送风口面板齐平）；应急灯、疏散指示装墙上或柱上（3 m 以下）；"
                 "喷头被行车主梁遮挡的情况由消防设计按 GB 50084 复核" % (PR * 100), "—", "空调（含高效送风口）凯颜自行定做，这里只提高度要求"))
for c in CR:
    rows.append((FL, "结构 / 行车", "—", "（匠芯图上没有）",
                 "轨道 lx %.2f、%.2f，ly %.2f–%.2f" % (c["rails"][0], c["rails"][1], c["run"][0], c["run"][1]), c["name"],
                 ("%s %d t：两条轨道梁坐在新立的独立钢柱上（每边 6 根，站在 1F 地面，避开两樘门），不吊楼板、不靠 3 m 隔墙，主梁顶约 %.2f m" % (c["name"], c["t"], GT)) if c.get("posts") else
                 ("%s %d t：两条轨道梁坐在柱子上新加的钢牛腿上（每根柱一个，约 7 m 一跨），轨顶约 3.68 m，主梁顶约 %.2f m" % (c["name"], c["t"], GT)),
                 ("钢柱柱脚做独立基础或化学锚栓、沿轨道方向加剪刀撑，由行车厂家出图、结构复核；房间里的灯、线槽、风管让开轨道和钢柱" if c.get("posts") else
                  "牛腿、轨道梁的锚固要先做结构复核；牛腿位置、尺寸以行车厂家图为准；回风柱（包柱）要让开牛腿"), "—", "吨位、高度是估的，待行车厂家和注塑部定"))
rows.append((FL, "电气预留", "—", "插座布置图 / 系统配电图", "东南角电房 → 各台行车", "行车 1、2、3",
             "行车要供电，匠芯图上没有",
             "从电房给三台行车各预留一路电源（独立回路、带隔离开关，容量、电压按行车厂家）；轨道沿线滑触线由行车厂家做（洁净车间用封闭式）", "—", "容量待行车厂家"))
if NONE:
    rows.append((FL, "施工顺序", "—", "—", "—", "—",
                 "行车牛腿、轨道梁要在柱子上打孔锚固；行车主梁顶离梁底只有 20 多厘米，梁下的灯和管线要按行车的实际高度定位",
                 "① 装修公司按本清单改灯具、点位，改图后再订灯具；② 顶面防尘涂装先做；结构复核后，行车厂家打孔、装牛腿、轨道梁和桥架，调平；"
                 "③ 装修公司按行车实际最高点复核梁下灯具、风口、管线的安装高度，再安装；④ 行车全行程试运行，逐跨量主梁顶到灯和管线的间隙",
                 "—", "装好以后不用再拆"))
else:
    rows.append((FL, "施工顺序", "—", "—", "—", "—",
                 "行车牛腿、轨道梁要在柱子上打孔锚固；吊顶和行车主梁之间只有几厘米，先做吊顶再装行车容易碰坏吊顶、也量不准",
                 "① 装修公司按本清单改灯具、点位，改图后再订灯具和吊顶材料；② 结构复核后，行车厂家打孔、装牛腿、轨道梁和桥架，调平；"
                 "③ 装修公司按行车实际最高点复核吊顶高度，做洁净吊顶、装灯和点位；④ 行车全行程试运行，逐跨量吊顶到主梁顶的间隙",
                 "—", "装好以后不用再拆"))

wb = Workbook()
ws0 = wb.active
ws0.title = "说明"
c1, c2 = CR[0], CR[1]
intro = [
    ("26栋1F 行车对装修的调整清单（洁净吊顶 + 三台行车）", True),
    ("日期：2026-12-02（同日前两版：不做吊顶版、两台行车洁净吊顶版，都作废）", False),
    ("用途：26栋1F 注塑车间加两排行车（换模具用），整层做百万级洁净车间、%.2f m 洁净吊顶。原设计的吊灯改成吸顶洁净灯；行车跨里吊顶和行车之间只有几厘米，灯和其他点位要按下面的要求做，免得装了再拆。" % (CEIL or 0), False),   # 不吊顶时这几行在下面整行换掉，CEIL or 0 只是占位
    ("对照的图纸：%s。空调由凯颜自行定做，不在本清单（高效送风口只提高度要求）。" % PAGE, False),
    ("行车（示意，待行车厂家定）：", True),
    ("  %s %d t：轨道 lx %.2f / %.2f（9、18 号柱列旁），跨度 %.2f m。" % (c1["name"], c1["t"], c1["rails"][0], c1["rails"][1], c1["rails"][1] - c1["rails"][0]), False),
    ("  %s %d t：轨道 lx %.2f / %.2f（西墙、9 号柱列旁），跨度 %.2f m。" % (c2["name"], c2["t"], c2["rails"][0], c2["rails"][1], c2["rails"][1] - c2["rails"][0]), False),
    ("  行车 1、2 开不过柱子，每台占一个柱跨，南北走全长（ly %.2f–%.2f）。轨顶约 3.68 m，主梁顶约 %.2f m，吊钩最高约 %.2f m（按一层最低梁底 4.3 m 估）。" % (c1["run"][0], c1["run"][1], GT, D["hook"]), False),
    ("  %s %d t：在东墙边模仓 + 模具保养维修那一间里（洁净隔墙外），轨道 lx %.2f / %.2f 坐在新立的独立钢柱上（不吊楼板、不靠隔墙），跨度 %.2f m，ly %.2f–%.2f；从模具架、保养台吊上吊下，放上门口的模具车。" % (
        CR[2]["name"], CR[2]["t"], CR[2]["rails"][0], CR[2]["rails"][1], CR[2]["rails"][1] - CR[2]["rails"][0], CR[2]["run"][0], CR[2]["run"][1]), False),
    ("判断标准：", True),
    ("  洁净吊顶底面 %.2f m。行车跨 = 两条轨道外侧各让 0.2 m、南北到轨道梁两头（标注图黄色区域）。跨里吊顶上的灯、送风口、喷淋、烟感等最多突出吊顶 %.0f cm（最低点 ≥ %.2f m，和高效送风口面板一样），"
     "离行车主梁顶还剩约 %.0f cm。洁净吊顶只做到洁净隔墙（lx 20.3）以内。" % (CEIL or 0, PR * 100, LOW, (LOW - GT) * 100), False),
    ("  行车 3 那一间不做洁净吊顶：吊灯提高到灯最低点 ≥ %.2f m（主梁顶约 %.2f m 以上留 0.15 m），在梁格里的吸顶或短吊链装到楼板下，正好在梁下的贴梁底装。" % (RAISE, GT), False),
    ("  灯离高效送风口（0.6 m 方）、回风柱（包柱）至少 %.1f m，压到的沿灯的长方向就近挪。送风口、回风柱的位置是车间布局方案里的示意（待净化空调设计定），定了以后要再核一次。" % D["clr"], False),
    ("坐标：lx = 从西墙外皮往东量，ly = 从南墙外皮往北量，单位 m。匠芯一楼天花图上：往上 = 东，往左 = 北。灯位从匠芯 PDF 读出，误差约 0.1 m。", False),
    ("编号：L = 灯，和同目录的标注图一致（红圈 = 吊顶下行车跨里，橙圈 = 吊顶下跨外，紫圈 = 行车 3 那一间，灰圈 = 照原设计，绿框 = 挪到的位置，蓝框 = 高效送风口，灰块 = 回风柱）。", False),
    ("汇总：", True),
    ("  一楼天花图上条形灯 %d 盏：洁净吊顶下行车跨里 %d 盏用薄型 / 嵌入式洁净灯，吊顶下跨外 %d 盏用吸顶洁净灯，行车 3 那一间 %d 盏吊灯提高，其余 %d 盏照原设计；其中 %d 盏要挪开送风口。" % (
        D["lamp_total"], nc["bay"], nc["ceil"], nc["raise"], nc["keep"], sum(1 for m in D["lamps"] if m["to"])), False),
]
if NONE:
    import datetime
    fix = {
        0: ("26栋1F 行车对装修的调整清单（洁净区不吊顶 + 三台行车）", True),
        1: ("日期：%s（12-02 的洁净吊顶版作废：甲方 12-16 定洁净区不做吊顶）" % datetime.date.today().isoformat(), False),
        2: ("用途：26栋1F 注塑车间加两排行车（换模具用），机台区做百万级洁净车间，洁净区不做吊顶（洁净隔墙封到梁底 / 楼板底）。原设计的吊线灯改成贴梁底 / 楼板底的洁净灯；"
            "行车主梁顶离最低梁底只有约 %.0f cm，灯和其他点位要按下面的要求做，免得装了再拆。" % ((BEAM - GT) * 100), False),
        10: ("  洁净区不吊顶。行车跨 = 两条轨道外侧各让 0.2 m、南北到轨道梁两头（标注图黄色区域）。跨里梁下的灯、送风口、喷淋、烟感和管线最低点 ≥ %.2f m（行车主梁顶约 %.2f m 以上留约 %.0f cm）；"
             "实测最低梁底 %.2f m，正好在梁下的只能贴梁底装（厚 ≤ %.0f cm），其余装在梁窝里。洁净区跨外的灯装在同一高度。" % (LOW, GT, (LOW - GT) * 100, BEAM, (BEAM - LOW) * 100), False),
        11: ("  行车 3 那一间（洁净隔墙外）同样：吊灯提高到灯最低点 ≥ %.2f m，在梁格里的吸顶或短吊链装到楼板下，正好在梁下的贴梁底装。" % RAISE, False),
        14: ("编号：L = 灯，和同目录的标注图一致（红圈 = 洁净区行车跨里，橙圈 = 洁净区跨外，紫圈 = 行车 3 那一间，灰圈 = 照原设计，绿框 = 挪到的位置，蓝框 = 高效送风口，灰块 = 回风柱）。", False),
        16: ("  一楼天花图上条形灯 %d 盏：洁净区行车跨里 %d 盏、洁净区跨外 %d 盏都改洁净灯、贴梁底 / 楼板底装，行车 3 那一间 %d 盏吊灯提高，其余 %d 盏照原设计；其中 %d 盏要挪开送风口。" % (
            D["lamp_total"], nc["bay"], nc["ceil"], nc["raise"], nc["keep"], sum(1 for m in D["lamps"] if m["to"])), False),
    }
    assert intro[10][0].startswith("  洁净吊顶底面") and intro[11][0].startswith("  行车 3 那一间") and intro[14][0].startswith("编号") and intro[16][0].startswith("  一楼天花图上"), "说明页行号变了"
    intro = [fix.get(k, v) for k, v in enumerate(intro)]
for i, (t, b) in enumerate(intro, 1):
    c = ws0.cell(row=i, column=1, value=t)
    c.font = Font(name="微软雅黑", size=14 if i == 1 else 11, bold=b)
    c.alignment = Alignment(wrap_text=True, vertical="top")
ws0.column_dimensions["A"].width = 120

ws = wb.create_sheet("调整清单")
head = ["序号", "楼层", "类别", "图上编号", "匠芯图纸", "现位置", "行车跨", "问题", "调整要求", "调整后位置", "备注"]
widths = [6, 9, 15, 9, 30, 22, 14, 50, 50, 18, 34]
thin = Side(style="thin", color="999999")
for j, (h, w) in enumerate(zip(head, widths), 1):
    c = ws.cell(row=1, column=j, value=h)
    c.font = Font(name="微软雅黑", bold=True, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor="1E2A3A")
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border = Border(top=thin, bottom=thin, left=thin, right=thin)
    ws.column_dimensions[c.column_letter].width = w
FILL = {"灯具（洁净区·行车跨里）": "FDECEC", "灯具（洁净区·跨外）": "FFF4E5", "顶面 × 行车": "FFF6E0", "梁下的其他点位": "EEEEEE",
        "灯具（吊顶下·行车跨里）": "FDECEC", "灯具（吊顶下·跨外）": "FFF4E5", "灯具（行车 3 房间）": "F3E8FA", "灯具（连带）": "FDF5F5", "灯具（照原设计）": "F4F4F4", "吊顶 × 行车": "FFF6E0",
        "吊顶上的其他点位": "EEEEEE", "结构 / 行车": "FFF6E0", "电气预留": "EAF6EE", "施工顺序": "EEEEEE"}
for i, r in enumerate(rows, 1):
    assert len(r) == 10, r[:3]
    vals = (i,) + r
    moved = r[8] not in ("位置不变", "—")
    for j, val in enumerate(vals, 1):
        c = ws.cell(row=i + 1, column=j, value=val)
        c.font = Font(name="微软雅黑", size=10, bold=(j == 10 and moved), color="1E7B34" if (j == 10 and moved) else None)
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
