# -*- coding: utf-8 -*-
"""管线综合图（管综）的出图部分：综合平面图（借 make_fitout_set 的底图流程）、图表页、xlsx、PDF。数据和判断在 make_mep_coord.py。"""
import json
import math
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_mep_coord as MC

PFX, ORDER, TAG, DATE, OUTDIR = MC.PFX, MC.ORDER, MC.TAG, MC.DATE, MC.OUTDIR
say = MC.say
LIST_ROWS = 44                  # 清单每页的行数
MARK = {"": "√", "C": "深梁下×", "B": "只能梁窝", "A": "放不下"}
SEC_ZONES = [("26栋1F", "行车上方"), ("26栋2F", "不吊顶区"), ("26栋3F", "吊顶区"), ("28栋1F", "货架上方"), ("28栋2F", "吊顶区"), ("28栋3F", "吊顶区")]


# ============================================================================================ 综合平面图（子进程里由 make_fitout_set 调）
def plan_coord(sh, msp, key, fd, ctx):
    from shapely.geometry import LineString, box
    from shapely.ops import unary_union
    D = MC.get_design()
    sp, r = D["space"][key], D["res"][key]
    P = lambda p: sh.P(p[0], p[1])
    # ---- 吊顶范围、行车、空中输送轨道
    if sp["ceil"]:
        u = unary_union([box(*q) for _h, rects in sp["ceil"].values() for q in rects])
        zh = list(sp["ceil"].values())[0][0]
        z = next((z for z in D["scheme"][key] if z["zt"] == "吊顶区"), None)
        pgs = sorted(u.geoms if hasattr(u, "geoms") else [u], key=lambda g: -g.area)
        for i, pg in enumerate(pgs):
            sh.poly([P(c) for c in pg.exterior.coords], "综-吊顶区", closed=True)
            if pg.area > 20:
                mnx, mny, mxx, mxy = pg.bounds
                c = P((mnx + 1.0, mxy - 0.9))
                t = "吊顶底 %d" % zh
                if i == 0 and z:
                    t += "，上方可用：深梁下 %d、浅梁下 %d、梁窝 %d" % z["s"]
                sh.text(t, c[0], c[1], 260, "综-吊顶区", align=ctx["TA"].TOP_LEFT)
    if key == "26栋1F":
        for nm, q in D["crane"]["runs"]:
            sh.poly([P((q[0], q[1])), P((q[2], q[1])), P((q[2], q[3])), P((q[0], q[3]))], "综-行车", closed=True)
            c = P((q[0] + 0.35, q[1] + 0.3))
            sh.text("%s 运行范围，主梁顶 %d" % (nm.split("（")[0], D["crane"]["top"]) + ("，上方管线不低于 %d" % sp["over"][0] if sp.get("over") else ""), c[0], c[1], 240, "综-行车", align=ctx["TA"].BOTTOM_RIGHT)
    for i, rl in enumerate(sp["rails"]):
        if len(rl) >= 2:
            sh.poly([P(p) for p in rl], "综-轨道", closed=False)
    if sp["rails"]:
        rl = max(sp["rails"], key=lambda q: math.dist(q[0], q[-1]))
        m = ((rl[0][0] + rl[-1][0]) / 2.0, (rl[0][1] + rl[-1][1]) / 2.0)
        ew = abs(rl[-1][0] - rl[0][0]) > abs(rl[-1][1] - rl[0][1])
        c = P((m[0], m[1] - 0.3) if ew else (m[0] - 0.3, m[1]))
        sh.text("空中输送轨道", c[0], c[1], 230, "综-轨道", rot=90 if ew else 0)
    # ---- 室内机
    hw = MC.UNIT_W / 2.0
    for ux, uy, _no in sp["units"]:
        sh.poly([P((ux - hw, uy - hw)), P((ux + hw, uy - hw)), P((ux + hw, uy + hw)), P((ux - hw, uy + hw))], "综-室内机", closed=True)
    # ---- 各专业管线：宽的画外轮廓，窄的画中心线
    placed = []
    for it in D["items"].get(key, []):
        lay = MC.LAYER_OF[it["kind"]]
        if it["w"] >= 0.25:
            pg = LineString(it["pts"]).buffer(it["w"] / 2.0, cap_style=2, join_style=2)
            for g in (pg.geoms if hasattr(pg, "geoms") else [pg]):
                sh.poly([P(c) for c in g.exterior.coords], lay, closed=True)
        else:
            sh.poly([P(p) for p in it["pts"]], lay, closed=False)
        if it["kind"] in ("新风管", "排风管", "净化送风管", "净化回风管"):
            txt, lmin = "%s 底H%d" % (it["label"], it["under"]), 4.0
        elif it["kind"] == "桥架":
            txt, lmin = it["label"].split("（")[0], 6.0
        elif it["kind"] == "给水管":
            txt, lmin = "%s 底H%d" % (it["label"].split("（")[0], it["under"]), 5.0
        elif it["kind"].startswith("排水"):
            txt, lmin = "上层排水 " + it["label"].split("横支管 ")[1].split("，")[0], 2.5
        else:
            continue
        a, b = max(zip(it["pts"], it["pts"][1:]), key=lambda s: math.dist(s[0], s[1]))
        if math.dist(a, b) < lmin:
            continue
        m = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
        if any(t == txt and math.dist(m, q) < 9.0 for t, q in placed):
            continue
        placed.append((txt, m))
        ew = abs(b[0] - a[0]) > abs(b[1] - a[1])
        off = it["w"] / 2.0 + 0.22
        c = P((m[0], m[1] + off) if ew else (m[0] + off, m[1]))
        sh.text(txt, c[0], c[1], 230, lay, rot=90 if ew else 0)
    # ---- 交叉碰撞的编号
    seen, used = set(), []
    for q in r["cross"]:
        if not q.get("g"):
            continue
        k = (q["g"], round(q["x"] / 1.2), round(q["y"] / 1.2))
        if k in seen:
            continue
        seen.add(k)
        m = (q["x"], q["y"])
        for dx, dy in ((0, 0), (0, 0.95), (0, -0.95), (0.95, 0), (-0.95, 0), (0.95, 0.95), (-0.95, -0.95), (0, 1.9), (0, -1.9)):      # 和别的编号叠在一起的挪开一点，拉一根引线
            cand = (m[0] + dx, m[1] + dy)
            if all(math.dist(cand, u) >= 0.9 for u in used):
                break
        used.append(cand)
        c = P(cand)
        if cand != m:
            sh.poly([P(m), c], "综-碰撞", closed=False)
        if q["cls"] == "P":
            sh.poly([(c[0] - 380, c[1] - 380), (c[0] + 380, c[1] - 380), (c[0] + 380, c[1] + 380), (c[0] - 380, c[1] + 380)], "综-碰撞", closed=True)
        else:
            msp.add_circle(c, 400, dxfattribs=dict(layer="综-碰撞"))
            if q["cls"] == "A":
                msp.add_circle(c, 470, dxfattribs=dict(layer="综-碰撞"))
        sh.text(str(q["g"]), c[0], c[1], 340, "综-碰撞")
    for s in r["special"]:
        for x, y in s.get("pts") or []:
            c = P((x, y))
            sh.poly([(c[0] - 450, c[1]), (c[0], c[1] - 450), (c[0] + 450, c[1]), (c[0], c[1] + 450)], "综-碰撞", closed=True)
    kinds = set(it["kind"] for it in D["items"].get(key, []))
    rows = [(("line", "综-新风排风"), "通风管道，标注为安装包络底 H，尺寸单位 mm")] if kinds & {"新风管", "排风管"} else []
    if kinds & {"净化送风管", "净化回风管"}:
        rows.append((("line", "综-净化风管"), "净化送风管、回风管（外轮廓按实际宽度画）"))
    from service_levels import tray_note
    rows += [(("line", "综-冷媒"), "冷媒和冷凝水管；灰方框 = 室内机"),
             (("line", "综-桥架"), tray_note(key)),
             (None, "原有喷淋保留，管底及喷头需实测，本次不做二次喷淋"),
             (("line", "综-给水"), "给水管")]
    if "排水横支管（上一层的）" in kinds:
        rows.append((("line", "综-排水"), "上一层的排水横支管（走在本层顶部）"))
    rows += [(("circle", "综-碰撞"), "圈里的数 = 交叉碰撞清单的序号；双圈 = A 级；方框 = 平面重叠或平行净距不够"),
             (None, "红菱形 = 室内机和风管、桥架重叠，或水管从配电箱旁边过（见专项核对表）")]
    if sp["ceil"]:
        rows.append((("line", "综-吊顶区"), "吊顶范围，以外不吊顶"))
    if key == "26栋1F":
        rows.append((("line", "综-行车"), "行车运行范围" + ("（注塑区不吊顶，跨内上空构件底不低于 %d）" % sp["over"][0] if sp.get("over") else "")))
    if sp["rails"]:
        rows.append((("line", "综-轨道"), MC.track_note(key)+"，管底≥3050 离杆≥150"))
        from ceiling_layout import loop_allowance
        loop = loop_allowance(key)
        if not loop.is_empty:
            sh.poly([P(p) for p in loop.coords], "综-轨道", closed=False)
    from ceiling_layout import heights
    rows.insert(0, (None, heights(key)[1]))
    c = r["cnt"]
    return MC.floor_notes(D, key), rows[:12], dict(管线=r["n"], A=c["A"], B=c["B"], C=c["C"], P=c["P"], 不用处理=c[""])


# ============================================================================================ 图表页
def _sec(bk, D, key, zt, x0, y0, w):
    """一个典型剖面（1:25）：左下角 (x0, y0)，宽 w"""
    TA, T, L, R = bk.TA, bk.T, bk.L, bk.R
    sp = D["space"][key]
    z = next((z for z in D["scheme"][key] if z["zt"] == zt), None)
    if z is None:
        return
    lo, k = z["lo"], 1 / 25.0
    base = lo - 450
    X = lambda mm: x0 + 25 + mm * k
    Y = lambda e: y0 + 12 + (e - base) * k
    span = 2400
    R(X(0), Y(sp["slab"]), X(span), Y(sp["H"]), "图-线")
    T("楼板（板厚假设 %d）" % MC.SLAB_T, X(span / 2), Y(sp["H"]) + 2.2, 2.0, TA.MIDDLE_CENTER)
    R(X(120), Y(sp["b_low"]), X(420), Y(sp["slab"]), "图-线")
    T("深梁", X(270), (Y(sp["b_low"]) + Y(sp["slab"])) / 2, 2.0, TA.MIDDLE_CENTER)
    R(X(2080), Y(sp["b_high"]), X(2330), Y(sp["slab"]), "图-线")
    T("浅梁", X(2205), (Y(sp["b_high"]) + Y(sp["slab"])) / 2, 2.0, TA.MIDDLE_CENTER)
    for e, nm in ((sp["slab"], "板底"), (sp["b_high"], "浅梁底"), (sp["b_low"], "深梁底")):
        L([(x0 + 2, Y(e)), (X(0), Y(e))], "图-表格")
        T("%s %d" % (nm, e), x0 + 2, Y(e) + 1.4, 1.9, TA.MIDDLE_LEFT)
    if zt == "吊顶区":
        L([(X(0), Y(z["zh"])), (X(span), Y(z["zh"]))], "图-线")
        L([(X(0), Y(lo)), (X(span), Y(lo))], "图-表格")
        T("吊顶底 %d" % z["zh"], x0 + 2, Y(z["zh"]) - 1.6, 1.9, TA.MIDDLE_LEFT)
    else:
        L([(X(0), Y(lo)), (X(span), Y(lo))], "图-假设")
        T(("管线不低于 %d（行车主梁顶 %d）" % (lo, D["crane"]["top"])) if zt == "行车上方" else "管线不低于 %d" % lo, x0 + 2, Y(lo) - 1.6, 1.9, TA.MIDDLE_LEFT, "图-假设")
    # 三个可用高度
    for xm, e, nm, s in ((270, sp["b_low"], "深梁下", z["s"][0]), (2205, sp["b_high"], "浅梁下", z["s"][1]), (2000, sp["slab"], "梁窝", z["s"][2])):
        if s > 0:
            L([(X(xm), Y(lo)), (X(xm), Y(e))], "图-假设")
            for ye in (lo, e):
                L([(X(xm) - 0.8, Y(ye)), (X(xm) + 0.8, Y(ye))], "图-假设")
        if nm == "梁窝":
            T("%s %d" % (nm, s), X(xm) - 1.0, Y(lo) + (Y(e) - Y(lo)) * 0.86, 1.9, TA.MIDDLE_RIGHT, "图-假设")
        else:
            T("%s %d" % (nm, s), X(xm) + 1.0, Y(lo) + max(2.2, (Y(e) - Y(lo)) * 0.5), 1.9, TA.MIDDLE_LEFT, "图-假设")
    # 按区域控制管段的安装高度示意
    svc = z["svc"]
    notes = []
    if "风管" in svc:
        h = svc["风管"]["h"]
        bot = svc["风管"]["under"]
        R(X(850), Y(bot), X(1500), Y(bot + h + 100), "暖-风")
        R(X(875), Y(bot + 65), X(1475), Y(bot + 65 + h), "暖-风")
        T("风管高 %d" % h, X(1175), Y(bot + 65 + h / 2.0), 1.8, TA.MIDDLE_CENTER)
        notes.append("风管底 %d" % bot)
    if "桥架" in svc:
        h = svc["桥架"]["h"]
        bot = svc["桥架"]["under"]
        R(X(1570), Y(bot + 40), X(1770), Y(bot + 40 + h), "电-架")
        L([(X(1670), Y(bot + 40 + h)), (X(1670), Y(bot + 40 + h + 300))], "图-假设")
        L([(X(1670) - 0.8, Y(bot + 40 + h + 300)), (X(1670) + 0.8, Y(bot + 40 + h + 300))], "图-假设")
        T("300", X(1670) + 1.0, Y(bot + 40 + h + 150), 1.7, TA.MIDDLE_LEFT, "图-假设")
        notes.append("桥架底 %d" % bot)
    if "冷媒、给水" in svc:
        top = svc["冷媒、给水"]["top"]
        for dx in (0, 80):
            bk.msp.add_circle((X(1850 + dx), Y(top - 40)), 30 * k, dxfattribs=dict(layer="水-管"))
    T("%s%s　%s　1:25" % (key[:3], MC.CN_FLOOR[key[3:]], MC.ztxt(key, zt, z["zh"])), x0 + w / 2, y0 + 5.5, 2.6, TA.MIDDLE_CENTER)
    T("；".join(notes), x0 + w / 2, y0 + 1.6, 1.9, TA.MIDDLE_CENTER)


def level_changes(D, key):
    items = D["items"][key]
    for a,b in zip(items,items[1:]):
        if a.get("parent") and a["parent"] == b.get("parent") and a["under"] != b["under"]:
            yield a,b


def list_pages(groups):
    """按栋分页，避免交叉数量变动后出现空白清单或平面索引失配。"""
    pages = []
    for bld in dict.fromkeys(k[:3] for k in ORDER):
        rows = [g for g in groups if g["key"].startswith(bld)]
        for i in range(0,len(rows),LIST_ROWS):
            pages.append((bld,rows[i:i+LIST_ROWS]))
    return pages


def build_sheets(D, recs, path):
    import rt_sheets as RS
    bk = RS.Book(DATE, "管线综合", layers=(("消-水", 5, 35), ("暖-风", 4, 30), ("电-架", 30, 35), ("水-管", 6, 25)))
    TA, T = bk.TA, bk.T
    gs = D["groups"]
    pages = list_pages(gs)
    n_list = len(pages)
    sheets = [("%s-00" % PFX, "图纸目录", "—"), ("%s-01" % PFX, "说明", "—"), ("%s-02" % PFX, "各层净空及管线安装标高表", "—")]
    for i in range(n_list):
        sheets.append(("%s-%02d" % (PFX, len(sheets)), "%s管线交叉及净距复核（%d/%d）" % (pages[i][0], i+1,n_list), "—"))
    no_single = len(sheets)
    sheets.append(("%s-%02d" % (PFX, len(sheets)), "分区标高和变高点表", "—"))
    no_spec = len(sheets)
    sheets.append(("%s-%02d" % (PFX, len(sheets)), "专项核对表", "—"))
    plan_no0 = len(sheets)
    for i, key in enumerate(ORDER):
        rec = next((r for r in recs if r["key"] == key), None)
        sheets.append(("%s-%02d" % (PFX, plan_no0 + i), rec["title"] if rec else "%s%s管线综合平面图" % (key[:3], MC.CN_FLOOR[key[3:]]), "1:160"))
    no_sec = len(sheets)
    sheets.append(("%s-%02d" % (PFX, no_sec), "典型剖面示意", "1:25"))

    tot = dict((c, sum(D["res"][k]["cnt"][c] for k in ORDER)) for c in ("A", "B", "C", "P", ""))
    n_items = sum(D["res"][k]["n"] for k in ORDER)
    n_spec = sum(len(D["res"][k]["special"]) for k in ORDER)

    # ---- 00 目录
    bk.index(bk.sheet(*sheets[0][:2]), "管线综合图（管综）· 图纸目录", sheets, [
        "本套汇总电施、水施、暖施已建模管线和交叉净距。原消防设施保留，无实测坐标。本次不做二次喷淋，现场核查范围见消施-03及消施-15～20。",
        "梁的平面位置和走向没有资料，每层只有两个梁底标高，所以结论按「深梁下、浅梁下、梁窝」三种位置分别给；定稿前要现场量梁。",
        "图签的设计、校对、审核、审定和出图章留空，本套是底稿，要有资质的设计单位复核后才能作为施工依据。",
        "配套：《配电系统图》电施、《给排水系统图》水施、《空调通风系统图》暖施、《消防系统图》消施（同批会审版）。"])

    # ---- 01 说明
    paras = [
        ("h", "一、使用范围"),
        ("p", "本册汇总电力桥架、送排风、冷媒、给水、上一层排水。本次不做二次喷淋，既有喷淋未实测，未计入交叉。共 %d 段，交叉 %d 处。设备末端支管、消防排烟、工艺设备内管线及支吊架详图另核。" % (n_items, sum(tot.values()))),
        ("p", "每层完成面为 H0，标高和尺寸为 mm。管底按含保温和横担的安装包络最低点，桥架从横担底起计。排水按坡降计算，逐点表列交叠处最低净距。"),
        ("h", "二、先查标高，再核梁位"),
        ("p", "管综-02 给出各区域上下界。综合平面圆圈内的编号对应交叉清单，逐点坐标和连续段编号见配套表。变高点在两段交界，核弯头和翻弯空间后放样。"),
        ("p", "A 类 %d 处在假设板底下仍放不下。B 类 %d 处须走梁间。C 类 %d 处须避深梁。P 类 %d 处需处理平行间距。其余 %d 处满足表列深梁净高。梁位未实测前不得据此开孔或加工。" % (tot["A"],tot["B"],tot["C"],tot["P"],tot[""])),
        ("p", "板厚暂按 %d。桥架上方操作空间按 300，桥架与管线交叉按 300 控制，与一般管道平行按 400 初核。其他管线交叉按 100 初排。特殊介质及防火、检修距离按专业要求加大。" % MC.SLAB_T),
        ("h", "三、注塑车间及天车"),
        ("p", "26 栋一层不吊顶，隔墙、风淋、货淋和更衣区保留。工业补风 SF 和机罩集气 JF、高位排热 PF 联动，分流至室外处理系统。无空调回风柱。工艺排风不作消防排烟。"),
        ("p", "跨内上方包络底不低于 H%d。集气干管底 H4560，排热支管底 H4790。机背罩管在行车轨道下独立布置，复核牛腿、吊钩、检修与开模动作，支管不得借轨道承重。" % D["space"]["26栋1F"]["over"][0]),
        ("h", "四、十万级车间与空中输送"),
        ("p", "26 栋三层和 28 栋二层保留净化送回风，回风柱接至吊顶上回风系统，穿板密封。不上人密封吊顶下表面 H2800，板顶暂按 H2850，室内侧检修。专用输送带车轨顶≤2750，满载箱底≥2200，跨轨管线安装底不低于 H3050，避开弯道、吊杆和转接工位。"),
        ("h", "五、各层复核"),
    ]
    for key in ORDER:
        rec = next((r for r in recs if r["key"] == key), None)
        for i, t in enumerate((rec["notes"] if rec else MC.floor_notes(D, key))):
            paras.append(("p", ("%s%s：" % (key[:3], MC.CN_FLOOR[key[3:]]) if i == 0 else "　　") + t))
    fh, ok = bk.flow(bk.sheet(*sheets[1][:2]), "管线综合图 · 说明", paras, ncol=3, fh=2.5)
    say("说明页字号 %.1f%s" % (fh, "" if ok else "（放不下！）"))

    # ---- 02 每行对应一个净高条件，按排定的实际安装包络统计
    x0, y0, x1, y1 = bk.sheet(*sheets[2][:2])
    T(sheets[2][1], (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rowsA, rowsB, rowsC = [], [], []
    services = ("风管", "桥架", "冷媒、给水", "排水横支管")
    for key in ORDER:
        sp = D["space"][key]
        for z in D["scheme"][key]:
            name = [key, MC.ztxt(key, z["zt"], z["zh"])]
            rowsA.append(name + [sp["H"], sp["b_low"], sp["b_high"], sp["slab"], z["lo"], *z["s"],
                                 z["need"]["single_deep"],
                                 z["need"]["cross_shal"] if z["Rx"] else "—"])
            svc = z["svc"]
            rowsB.append(name + [("%d　%s" % (svc[n]["R"], MARK[svc[n]["cls"]])) if n in svc else "—" for n in services])
            rowsC.append(name + [("%d ～ %d" % svc[n]["ranges"]) if n in svc else "—" for n in services])
    y = y1 - 9
    T("表一　各区净空、限制面及梁下余量（mm）", x0, y - 2, 2.8)
    y = bk.table(x0, x1, y - 5, ["楼层", "区域", "层高", "深梁底", "浅梁底", "板底估值", "管线下限", "深梁下可用", "浅梁下可用", "梁间可用", "单根对深梁余量", "交叉对浅梁余量"],
                 [23, 58, 16, 18, 18, 20, 20, 23, 23, 20, 36, 36], rowsA, rh=4.43, hh=2, left=(1,))
    T("表二　从本区下限至管顶加操作空间，取最大值。√ 可过深梁，深梁下× 须避深梁，只能梁窝 须走梁间。", x0, y - 5, 2.5)
    heads = ["楼层", "区域", *services]
    widths = [23, 58] + [63] * len(services)
    y = bk.table(x0, x1, y - 8, heads, widths, rowsB, rh=4.43, hh=2, left=(1,))
    T("表三　已排管段的最低底标高 ～ 最高顶标高（含保温和横担）。桥架底指横担底。各段标高、起终点及接入回路见配套表。", x0, y - 5, 2.5)
    y = bk.table(x0, x1, y - 8, heads, widths, rowsC, rh=4.43, hh=2, left=(1,))
    for i, t in enumerate([
            "表一负值表示该类最不利管段或交叉不能通过相应梁下，负值为欠缺量。不得据此降低密闭吊顶，须按实测梁线复核梁间路径。",
            "板底按层高扣 %d 预排。吊顶构造、行车跨和货架按各区下限控制，跨轨另控。各段取沿途最严限制。" % MC.SLAB_T,
            "表三为分区统计。单条管线的实际高度见管线清单。排水坡降已计入，桥架上方按 300 预留。"]):
        T(t, x0, y - 4.7 - i * 4.2, 2.25, maxw=x1 - x0)

    # ---- 交叉和碰撞清单
    for pg in range(n_list):
        x0, y0, x1, y1 = bk.sheet(*sheets[3 + pg][:2])
        T(sheets[3 + pg][1], (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
        rows = [[g["no"], "%s%s" % (g["key"][:3], MC.CN_FLOOR[g["key"][3:]]), MC.CLS_TXT[g["cls"]], g["a"], g["b"], g["zt"], len(g["pts"]),
                 g["R"] if g["cls"] != "P" else "—", "%d / %d / %d" % g["s"], g["fix"]] for g in pages[pg][1]]
        yb = bk.table(x0, x1, y1 - 9, ["序号", "楼层", "等级", "上面的管线", "下面的管线", "区域", "处数", "要的高度", "可用：深梁下 / 浅梁下 / 梁窝", "处理办法"],
                      [11, 18, 24, 38, 38, 20, 11, 15, 40, 163], rows, rh=min(10.5,212/(len(rows)+1)), hh=2.4 if len(rows)<28 else 2.0, left=(9,), red=lambda r: str(r[2]).startswith("A"))
        T("序号和综合平面图上圈里的数对应，同一组的各处用同一个号。高度单位 mm。红字 = A 级。逐点的坐标见 xlsx「交叉碰撞（逐点）」。排水横支管是上一层的，走在本层顶部。", x0, yb - 4.5, 2.3, maxw=x1 - x0)

    # ---- 分区和连续段变高点
    x0, y0, x1, y1 = bk.sheet(*sheets[no_single][:2])
    T(sheets[no_single][1], (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows, steps = [], []
    for key in ORDER:
        for z in D["scheme"][key]:
            ss = z["svc"]
            controlling = max(ss.values(), key=lambda v: v["R"])
            crosses = [q for q in D["res"][key]["cross"] if (q["zt"],q["zh"]) == (z["zt"], z["zh"])]
            rows.append([key, MC.ztxt(key, z["zt"], z["zh"]), z["lo"], controlling["id"],
                         controlling["label"].split("（")[0], controlling["top"],
                         z["lo"]+z["Rs"],
                         z["s"][2]-z["Rs"], len(crosses), min((q["clear_gap"] for q in crosses), default="—")])
        for before,after in level_changes(D,key):
            x,y = before["pts"][-1]
            steps.append([key, before["parent"], before["label"], "%.3f" % x, "%.3f" % y, before["under"], after["under"],
                          "%+d" % (after["under"]-before["under"]), "%s → %s" % (before["id"][-4:],after["id"][-4:])])
    T("各区所需最高净空及管线交叉最小间距（mm）", x0, y1-10, 2.7)
    y = bk.table(x0, x1, y1-13, ["楼层","区域","下限","控制段","控制构件","构件顶","含顶上预留","至板底余量","交叉数","最小净距"],
                 [23,60,19,38,75,22,28,27,18,20], rows, rh=5.35, hh=2.1, left=(1,4))
    T("同一管段的变高中心（X、Y 为楼内坐标 m，标高按图示起点至终点方向，正值抬高）", x0,y-6,2.7)
    y = bk.table(x0,x1,y-9, ["楼层","原段编号","系统及位置","X 向东","Y 向北","前段底","后段底","高差 mm","段号"],
                 [23,38,85,26,26,25,25,23,45], steps, rh=min(5.5,(y-y0-25)/(len(steps)+1)),hh=2.05,left=(2,))
    T("变高处按管件实际外径、弯曲半径及支吊架检查安装空间。重力排水不得反坡。桥架在分支处变高时按电施图及电缆弯曲半径放样。", x0,y-5,2.3,maxw=x1-x0)
    T("点位、梁底、楼板厚度及预留洞以会审及实测为准。表内不含设备自带管线和室外立管。",x0,y-9,2.3,maxw=x1-x0)

    # ---- 专项核对表
    x0, y0, x1, y1 = bk.sheet(*sheets[no_spec][:2])
    T("专项核对表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows = []
    for key in ORDER:
        for s in D["res"][key]["special"]:
            rows.append([len(rows) + 1, "%s%s" % (key[:3], MC.CN_FLOOR[key[3:]]), s["kind"], s["what"], s["why"], s["fix"]])
    rh = 5.6 if len(rows) <= 38 else max(4.6, 214.0 / (len(rows) + 1))
    yb = bk.table(x0, x1, y1 - 9, ["序号", "楼层", "项目", "情况", "依据", "处理"], [10, 18, 34, 128, 62, 126], rows, rh=rh, hh=2.1 if rh >= 5.4 else 1.9, left=(3, 4, 5), maxlines=2)
    T("室内机和管线重叠、水管从配电箱旁边过的位置，在综合平面图上用红菱形标出。车轨最高点按洁净区 2750、26栋二层 3000 控制，运行箱底≥2200，核实物回转和支架。", x0, yb - 4.5, 2.3, maxw=x1 - x0)

    # ---- 典型剖面
    x0, y0, x1, y1 = bk.sheet(*sheets[no_sec])
    T("典型剖面示意", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    pw, ph = (x1 - x0) / 3.0, (y1 - 14 - y0 - 12) / 2.0
    for i, (key, zt) in enumerate(SEC_ZONES):
        _sec(bk, D, key, zt, x0 + (i % 3) * pw, y0 + 12 + (1 - i // 3) * ph, pw)
    T("梁位、间距及管线横向位置为示意。按每类所需净空最大的代表管段绘制竖向安装高度。桥架上虚线为上方预留。", x0,y0+6,2.3,maxw=x1-x0)
    T("横担及保温含在外包络中。图示管线分列，不表示在同一轴线同时出现，实际交叉见平面和清单。", x0,y0+2,2.3,maxw=x1-x0)
    frames = bk.save(path)
    return frames, sheets, plan_no0


# ============================================================================================ xlsx
def write_xlsx(D, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    wb.remove(wb.active)

    def sheet(name, note, heads, widths, rows):
        ws = wb.create_sheet(name)
        ws.append([note])
        ws["A1"].font = Font(bold=True)
        ws.append(heads)
        for c in ws[2]:
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor="DDDDDD")
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for r in rows:
            ws.append(["" if v is None else v for v in r])
        for i, w in enumerate(widths):
            ws.column_dimensions[get_column_letter(i + 1)].width = w
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(heads))
        ws.row_dimensions[1].height = 32
        ws.row_dimensions[2].height = 29
        ws["A1"].alignment = Alignment(vertical="center", wrap_text=True)
        ws.auto_filter.ref = "A2:%s%d" % (get_column_letter(len(heads)), ws.max_row)
        ws.freeze_panes = "B3"
        return ws

    fl = lambda key: "%s%s" % (key[:3], MC.CN_FLOOR[key[3:]])
    rows = []
    for key in ORDER:
        sp = D["space"][key]
        for z in D["scheme"][key]:
            nd = z["need"]
            ranges = ["%d ～ %d" % z["svc"][n]["ranges"] if n in z["svc"] else "—"
                      for n in ("风管","桥架","冷媒、给水","排水横支管")]
            rows.append([fl(key), MC.ztxt(key,z["zt"],z["zh"]), sp["H"], sp["b_low"], sp["deep"], sp["b_high"], sp["slab"],
                         z["lo"], *z["s"], nd["single_deep"], nd["cross_shal"], nd["cross_deep"], *ranges])
    sheet("各层空间", "完成面起算 mm。板厚按 %d 预排。负数表示对相应梁的净空不足。各类管线列出最低底和最高顶。" % MC.SLAB_T,
          ["楼层","区域","层高","深梁底","深梁","浅梁底","板底估值","管线下限","深梁可用","浅梁可用","梁间可用","单根对深梁余量","交叉对浅梁余量","交叉对深梁余量",
           "风管","桥架","冷媒和给水","排水横支管"],[14,34]+[13]*9+[19]*7,rows)
    rows, trays, changes = [], [], []
    for key in ORDER:
        for it in D["items"][key]:
            a,b = it["pts"][0],it["pts"][-1]
            xy = ["(%.3f, %.3f)" % a, "(%.3f, %.3f)" % b]
            coord = " → ".join("%.3f,%.3f" % tuple(p) for p in it["pts"])
            widths = [round(it["w"]*1000),it["h"]]
            rows.append([it["id"],fl(key),it["d"],it["kind"],it["label"],*widths,it["under"],it["top"],it["ct"],
                         it["floor_min"],it["L"],*xy,MARK[it["worst"]],coord])
            if it["grp"] == "桥架":
                trays.append([it["id"],fl(key),*widths,it["under"],it["top"],it["ct"],round(it["area"],1),*xy,
                              "、".join(it["feeds"])])
        for a,b in level_changes(D,key):
            changes.append([fl(key),a["label"],a["id"],b["id"],*a["pts"][-1],a["under"],b["under"],b["under"]-a["under"]])
    sheet("管线清单", "X 从西墙向东、Y 从南墙向北，单位 m。H 自本层完成面量，单位 mm。底标高含支架，排水含坡降。",
          ["编号","楼层","专业","类别","名称和规格","宽","本体高","底 H","顶 H","顶上预留","控制下限","长度 m","起点","终点","过梁","全部折点（m）"],
          [18,14,8,25,64,10,10,12,12,14,14,12,24,24,14,72],rows)
    sheet("桥架分段", "截面为宽×高。横担底、架顶和预留单位 mm，合并回路按同一路段计一次。",
          ["编号","楼层","宽","高","横担底 H","架顶 H","顶上预留","电缆面积 mm²","起点 m","终点 m","接入回路"],
          [18,14,10,10,14,14,14,18,24,24,84],trays)
    sheet("管段变高", "沿途变高中心按楼内坐标 m。底标高及高差按 mm。正数抬升。",
          ["楼层","管线","前段编号","后段编号","X","Y","前段底 H","后段底 H","高差"],
          [14,44,18,18,12,12,14,14,12],changes)
    rows = []
    for g in D["groups"]:
        rows.append([g["no"], fl(g["key"]), MC.CLS_TXT[g["cls"]], g["a"], g["b"], "、".join(sorted(g["sys"])), MC.ztxt(g["key"], g["zt"], g["zh"]), len(g["pts"]), g["R"] if g["cls"] != "P" else None,
                     g["s"][0], g["s"][1], g["s"][2], g["fix"]])
    sheet("交叉碰撞（归并）", "序号和综合平面图上圈里的数对应。A = 梁窝里也放不下；B = 只能在梁窝里交叉；C = 交叉点要离开深梁；P = 平面重叠或平行净距不够。",
          ["序号", "楼层", "等级", "上面的管线", "下面的管线", "涉及的暖通系统", "区域", "处数", "要的高度", "深梁下可用", "浅梁下可用", "梁窝可用", "处理办法"],
          [6, 10, 14, 22, 22, 26, 30, 6, 10, 10, 10, 10, 90], rows)
    rows = []
    for key in ORDER:
        for q in D["res"][key]["cross"]:
            a,b = q["a"],q["b"]
            rows.append([q.get("g"),fl(key),MC.CLS_TXT.get(q["cls"], "可过深梁"), q["x"],q["y"],a["id"],b["id"],
                         a["label"],b["label"],MC.ztxt(key,q["zt"],q["zh"]),q["R"],q["upper_base"],b["top"],
                         q["clear_gap"],MC._gap(a,b),q["headroom"],q["lack"],q["sub"] or None,q["plen"] if q["cls"]=="P" else None])
    sheet("交叉碰撞（逐点）", "位置为楼内坐标 m。逐点净距为上管底减下管顶，板底余量已扣操作空间，单位 mm。梁位仍须实测。",
          ["组号","楼层","等级","X","Y","上段编号","下段编号","上管","下管","区域","占高","交叉处上管底 H","下管顶 H","净距","控制值","板底余量","梁下不足","平面问题","重叠长度 m"],
          [9,14,16,10,10,18,18,48,48,32,10,20,14,12,12,13,14,14,16],rows)
    rows = []
    for key in ORDER:
        for q in D["res"][key]["single"]:
            rows.append([fl(key), MC.ztxt(key, q["zt"], q["zh"]), q["name"], q["n"], q["R"], q["lack"], {"C": "深梁下过不去", "B": "浅梁下也过不去", "A": "梁窝里也放不下"}[q["cls"]], q["EW"], q["NS"]])
    sheet("单根过梁", "每类管线自己过不过得了梁。长度按走向分开统计：深梁朝东西时南北向的要改，深梁朝南北时东西向的要改。",
          ["楼层", "区域", "管线", "段数", "要的高度", "缺", "结论", "东西向长 m", "南北向长 m"], [10, 30, 22, 6, 10, 8, 18, 12, 12], rows)
    rows = []
    for key in ORDER:
        for s in D["res"][key]["special"]:
            rows.append([fl(key), s["kind"], s["what"], s["why"], s["fix"]])
    sheet("专项核对", "宽风管、原消防设施遮挡、水管和电气、室内机、空中输送轨道、行车。", ["楼层", "项目", "情况", "依据", "处理"], [10, 20, 70, 44, 70], rows)
    rows = [["范围", "电施、水施、暖施已建模管线。本次不做二次喷淋，原喷淋待实测。没有消火栓管、机械排烟风管、弱电桥架、工艺管、照明插座支线和灯具。"],
            ["梁", "梁的平面位置和走向没有资料，每层只有主梁底、副梁底两个数（装修公司 11-13 实测）。较低的叫深梁，较高的叫浅梁。"],
            ["假设", "板厚 %d；吊顶构造：彩钢板 50、轻钢龙骨 100；洁净区吊顶下表面 2800。无吊顶区管底限值为两栋一层 3000，货架上方 3900，其余明装区 2600；桥架规格按电缆合计、填充率 40%% 估。" % MC.SLAB_T],
            ["占高", "风管 50 + 高 + 100；桥架 300 + 高 + 40；水管、冷媒管 50 + 管径 + 60；排水横支管另加坡降。"],
            ["净距", "初排控制值为桥架交叉 300、与一般管道平行 400，其他交叉 100。火灾危险介质及保温检修需按实际介质和专业要求加大。"],
            ["依据的核实程度", "综合表用于协调标高。项目控制值、消防及检修空间由各专业按正式标准和实测梁位复核。"],
            ["性质", "底稿。要有资质的设计单位复核；所有结论要现场量过梁位以后才能定。"]]
    sheet("说明", "管线综合图（管综）%s" % DATE, ["项目", "内容"], [18, 150], rows)
    wb.save(path)


# ============================================================================================ 主流程
def _plan_run(kind, name, start, func, out, legend, tmp, cache):
    import subprocess
    ext = dict(kind=kind, name=name, start=start, disc="管线综合", pfx=PFX, keep=MC.PLAN_KEEP, layers=MC.PLAN_LAYERS, module="mep_sheets", func=func, out=out, legend=legend,
               ref="%s-01《说明》" % PFX)
    log = os.path.join(tmp, kind + ".json")
    env = dict(os.environ, RT_CD="1", RT_FS_KIND=kind, RT_FS_EXT=json.dumps(ext, ensure_ascii=False), RT_FS_OUT=OUTDIR, RT_FS_LOG=log, PYTHONIOENCODING="utf-8", RT_CAD_DATE=DATE,
               RT_MEP_CACHE=cache)
    for v in ("RT_CAD_ONLY", "RT_CD_LOG", "RT_CD_SET", "RT_CD_NO_START", "RT_CAD_OUT"):
        env.pop(v, None)
    say("%s（子进程）…" % name)
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "make_fitout_set.py")], cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    txt = r.stdout.decode("utf-8", "replace")
    if r.returncode != 0:
        raise SystemExit("%s出错：\n" % name + txt[-6000:])
    say("\n".join(ln for ln in txt.splitlines() if name in ln or ln.startswith("saved")))
    return json.load(open(log, encoding="utf-8"))["recs"]


def main():
    import tempfile
    import make_power_system as PS
    os.makedirs(OUTDIR, exist_ok=True)
    D = MC.get_design()
    tmp = tempfile.mkdtemp(prefix="rt_mep_")
    cache = os.path.join(tmp, "design.pkl")
    pickle.dump(D, open(cache, "wb"))
    n_list = len(list_pages(D["groups"]))
    plan = os.path.join(OUTDIR, "稔田厂区管线综合平面图_%s.dxf" % TAG)
    recs = _plan_run("mepcoord", "管线综合平面图", 3 + n_list + 2, "plan_coord", plan, "本层管线", tmp, cache)
    sysdxf = os.path.join(OUTDIR, "稔田厂区管线综合图表_%s.dxf" % TAG)
    frames, sheets, plan_no0 = build_sheets(D, recs, sysdxf)
    assert plan_no0 == 3 + n_list + 2
    say("saved", sysdxf, "%d 张" % len(frames))
    xlsx = os.path.join(OUTDIR, "稔田厂区管线综合清单_%s.xlsx" % TAG)
    write_xlsx(D, xlsx)
    say("saved", xlsx)
    if os.environ.get("RT_MEP_NOPDF") == "1":
        return
    jobs = [(sysdxf, no, box) for no, _t, box in frames] + [(plan, r_["no"], r_["box"]) for r_ in recs]
    PS.render_pdf(jobs, os.path.join(OUTDIR, "稔田厂区管线综合图（管综）_%s.pdf" % TAG), title="管线综合图（管综）")


if __name__ == "__main__":
    main()
