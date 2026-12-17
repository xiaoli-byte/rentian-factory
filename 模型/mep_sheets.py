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
LIST_ROWS = 38                  # 清单每页的行数
MARK = {"": "√", "C": "深梁下×", "B": "只能梁窝", "A": "放不下"}
SEC_ZONES = [("26栋1F", "吊顶区"), ("26栋2F", "不吊顶区"), ("26栋3F", "吊顶区"), ("28栋1F", "货架上方"), ("28栋2F", "吊顶区"), ("28栋3F", "吊顶区")]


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
    # ---- 喷淋支管、室内机
    for row in sp["rows"]:
        sh.poly([P(p) for p in row], "综-喷淋支管", closed=False)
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
            txt, lmin = it["label"], 4.0
        elif it["kind"] == "桥架":
            txt, lmin = it["label"].split("（")[0], 6.0
        elif it["kind"] == "喷淋干管":
            txt, lmin = "喷淋干管 DN150", 8.0
        elif it["kind"] == "给水管":
            txt, lmin = it["label"].split("（")[0], 5.0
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
    rows = [(("line", "综-新风排风"), "新风管、排风管（外轮廓按实际宽度画）")] if kinds & {"新风管", "排风管"} else []
    if kinds & {"净化送风管", "净化回风管"}:
        rows.append((("line", "综-净化风管"), "净化送风管、回风管（外轮廓按实际宽度画）"))
    rows += [(("line", "综-冷媒"), "冷媒和冷凝水管；灰方框 = 室内机"),
             (("line", "综-桥架"), "电缆桥架（配电干线）"),
             (("line", "综-喷淋干管"), "喷淋配水干管（粗）、各房间配水管（细）；灰细线 = 配水支管"),
             (("line", "综-给水"), "给水管")]
    if "排水横支管（上一层的）" in kinds:
        rows.append((("line", "综-排水"), "上一层的排水横支管（走在本层顶部）"))
    rows += [(("circle", "综-碰撞"), "圈里的数 = 交叉碰撞清单的序号；双圈 = A 级；方框 = 平面重叠或平行净距不够"),
             (None, "红菱形 = 室内机和风管、桥架重叠，或水管从配电箱旁边过（见专项核对表）")]
    if sp["ceil"]:
        rows.append((("line", "综-吊顶区"), "吊顶范围，以外不吊顶"))
    if key == "26栋1F":
        rows.append((("line", "综-行车"), "行车运行范围" + ("（洁净区不吊顶：范围内管线、喷头、灯具最低点不低于 %d）" % sp["over"][0] if sp.get("over") else "")))
    if sp["rails"]:
        rows.append((("line", "综-轨道"), "轨中约2850 顶≤3000 箱底≥2200 跨轨管底≥3050 离吊杆≥150"))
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
    # 管线：放在梁窝里，按建议的位置
    svc, el = z["svc"], z.get("elev")
    notes = []
    if "喷淋干管" in svc or "喷淋配水管" in svc:
        d = 165 if "喷淋干管" in svc else 114
        ce = (el["spr"] if el else None) or (sp["slab"] - 200 - d / 2.0)
        if zt == "吊顶区":
            ce = sp["slab"] - 200 - d / 2.0
        bk.msp.add_circle((X(760), Y(ce)), d / 2.0 * k, dxfattribs=dict(layer="消-水"))
        notes.append(("喷淋 DN%d 在梁窝里，管中心 %d" if zt == "吊顶区" else "喷淋 DN%d 管中心 %d") % (150 if d == 165 else 100, ce))
    if "风管" in svc:
        h = svc["风管"]["h"]
        bot = (el["duct_bot"] if el and el["duct_bot"] else lo)
        R(X(850), Y(bot), X(1500), Y(bot + h + 100), "暖-风")
        R(X(875), Y(bot + 65), X(1475), Y(bot + 65 + h), "暖-风")
        T("风管高 %d" % h, X(1175), Y(bot + 65 + h / 2.0), 1.8, TA.MIDDLE_CENTER)
        notes.append("风管底 %d" % bot)
    if "桥架" in svc:
        h = svc["桥架"]["h"]
        bot = el["tray_bot"] if el else lo
        R(X(1570), Y(bot + 40), X(1770), Y(bot + 40 + h), "电-架")
        L([(X(1670), Y(bot + 40 + h)), (X(1670), Y(bot + 40 + h + 300))], "图-假设")
        L([(X(1670) - 0.8, Y(bot + 40 + h + 300)), (X(1670) + 0.8, Y(bot + 40 + h + 300))], "图-假设")
        T("300", X(1670) + 1.0, Y(bot + 40 + h + 150), 1.7, TA.MIDDLE_LEFT, "图-假设")
        notes.append("桥架底 %d" % bot)
    if "冷媒、给水" in svc:
        top = (el["small_top"] if el else lo + 170)
        for dx in (0, 80):
            bk.msp.add_circle((X(1850 + dx), Y(top - 40)), 30 * k, dxfattribs=dict(layer="水-管"))
    T("%s%s　%s　1:25" % (key[:3], MC.CN_FLOOR[key[3:]], MC.ztxt(key, zt, z["zh"])), x0 + w / 2, y0 + 5.5, 2.6, TA.MIDDLE_CENTER)
    T("；".join(notes), x0 + w / 2, y0 + 1.6, 1.9, TA.MIDDLE_CENTER)


def build_sheets(D, recs, path):
    import rt_sheets as RS
    bk = RS.Book(DATE, "管线综合", layers=(("消-水", 5, 35), ("暖-风", 4, 30), ("电-架", 30, 35), ("水-管", 6, 25)))
    TA, T = bk.TA, bk.T
    gs = D["groups"]
    n_list = max(1, int(math.ceil(len(gs) / float(LIST_ROWS))))
    sheets = [("%s-00" % PFX, "图纸目录", "—"), ("%s-01" % PFX, "说明", "—"), ("%s-02" % PFX, "各层空间、管线占高和建议标高表", "—")]
    for i in range(n_list):
        sheets.append(("%s-%02d" % (PFX, len(sheets)), "交叉和碰撞清单" + ("（%s）" % "一二三四"[i] if n_list > 1 else ""), "—"))
    no_single = len(sheets)
    sheets.append(("%s-%02d" % (PFX, len(sheets)), "单根管线过梁核对表", "—"))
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
        "本套把电施、水施、暖施、消施四套图里画了走向的管线叠到一起，核高度、查交叉和碰撞，给施工单位做深化排布用，也告诉各专业哪些地方要改图。",
        "梁的平面位置和走向没有资料，每层只有两个梁底标高，所以结论按「深梁下、浅梁下、梁窝」三种位置分别给；定稿前要现场量梁。",
        "图签的设计、校对、审核、审定和出图章留空，本套是底稿，要有资质的设计单位复核后才能作为施工依据。",
        "配套：《配电系统图》电施、《给排水系统图》水施、《空调通风系统图》暖施、《消防系统图》消施（同批会审版）。"])

    # ---- 01 说明
    zs = [(k, z) for k in ORDER for z in D["scheme"][k] if z["zt"] == "吊顶区"]
    ztx = "、".join("%s%s %d" % (k[:3], MC.CN_FLOOR[k[3:]], z["s"][0]) for k, z in zs)
    need = "、".join("%s%s %d" % (k[:3], MC.CN_FLOOR[k[3:]], z["need"]["single_deep"]) for k, z in zs if k != "26栋1F")
    s1 = dict(((q["zt"], q["name"]), q) for q in D["res"]["26栋1F"]["single"])
    duct_ew = sum(q["EW"] for q in D["res"]["26栋1F"]["single"] if "风管" in q["name"])
    duct_ns = sum(q["NS"] for q in D["res"]["26栋1F"]["single"] if "风管" in q["name"])
    none26 = bool(D["space"]["26栋1F"].get("over"))                 # 12-16 甲方「注塑车间不做吊顶了」：26栋1F 洁净区不吊顶，行车运行范围上方单独算
    lo26 = D["space"]["26栋1F"]["over"][0] if none26 else None
    tray = s1.get(("行车上方" if none26 else "吊顶区", "桥架"), dict(EW=0, NS=0))
    pov = [g for g in gs if g["cls"] == "P" and g["sub"] == "重叠" and g["plen"] >= 20]
    paras = [
        ("h", "一、这套图是什么"),
        ("p", "把电施、水施、暖施、消施四套图里画了走向的管线叠到同一张平面上，加上梁底、吊顶、行车、货架和空中输送轨道，核三件事：每一处的高度够不够；管线互相交叉的地方叠不叠得下；有没有两条线画在同一个位置。"),
        ("p", "成果是 6 张综合平面图、空间和建议标高表、交叉碰撞清单、单根管线过梁核对表、专项核对表和典型剖面。施工单位拿它做深化排布；四个专业的设计按清单改图。"),
        ("p", "本套是底稿：图签的设计、校对、审核、审定和出图章留空。梁的平面位置没有资料，所有结论都要现场量过梁位以后才能定。"),
        ("h", "二、数据从哪来"),
        ("p", "暖施：新风管、排风管、净化送回风管、冷媒和冷凝水管、室内机。电施：各配电箱的干线走向；桥架规格电施没有定，是本图按同一段里的电缆合计、填充率 40% 估的。"
              "消施：喷淋配水干管、各房间配水管和支管。水施：给水支管、一层给水干管、排水横支管（排水横支管走在下一层的顶部，所以画在下一层的图上）。"),
        ("p", "层高和梁底：装修公司 11-13 实测，每层只有主梁底、副梁底两个数。26栋三层与28栋二层无尘车间吊顶底均为 3000，见建施-22。行车、货架、设备、空中输送轨道：现行布局。"),
        ("p", "本图没有的：消火栓管、机械排烟风管、弱电桥架、压缩空气等工艺管、照明和插座的支线线管、灯具。这些在各自的图上还没有走向，深化时要补进来再核一遍。"),
        ("h", "三、怎么判断"),
        ("p", "两个梁底里较低的叫「深梁」，较高的叫「浅梁」；梁和梁之间、板底以下的空当叫「梁窝」。板厚没有资料，假设 %d。" % MC.SLAB_T),
        ("p", "管线下限：有吊顶的 = 吊顶底 + 吊顶构造（彩钢板吊顶 50，轻钢龙骨吊顶 100）；不吊顶的 = 控制净高（26栋一层、28栋一层 3000，28栋一层货架上方 3900，其余 2600）。控制净高是本图定的，要业主确认。"
              + ("26栋一层洁净区不吊顶（甲方 12-16 定）：行车运行范围上方的下限取 %d（行车主梁顶 %d 以上留 150 左右），范围以外同不吊顶区。" % (lo26, D["crane"]["top"]) if none26 else "")),
        ("p", "每类管线占的高度 = 上方净距 + 本体 + 保温吊架：风管 50 + 高 + 100；桥架 300 + 高 + 40；喷淋干管 DN150 为 70 + 165 + 60；其余水管和冷媒管 50 + 管径 + 60。排水按坡度0.026。交叉取交叠段下游边界累计坡降，整段核总坡降。"),
        ("p", "两根交叉要的高度 = 上面那根的占高 + 净距（和桥架交叉 300，其余 100）+ 下面那根的本体。上下次序：排水横支管（贴板底，有坡度）、喷淋、风管、冷媒和给水、桥架。桥架放最下面，是因为它上方本来就要留 300。"),
        ("p", "等级：A = 梁窝里也放不下；B = 只能在梁窝里，任何梁下都过不去；C = 浅梁下可以，深梁下过不去；P = 两条线画在同一位置，或桥架和水管平行净距不到 400。差 30 以内的标「临界」，在假设的误差范围以内。"),
        ("h", "四、依据"),
        ("p", "GB 50054-2011 第 7.6.16 条：托盘和梯架上部距顶棚或其他障碍物不应小于 0.30 m；第 7.6.13 条：距地面高度不宜低于 2.5 m；表 7.6.20：与其他工艺管道平行 0.4 m、交叉 0.3 m。"),
        ("p", "GB 50303-2015 第 11.2.3 条、附录 F：梯架、托盘和槽盒与一般工艺管道平行 400、交叉 300；附录 G 的注：导管或配线槽盒与其他管道平行或交叉不应小于 100。"),
        ("p", "GB 50084-2017 第 7.1.6 条：直立型、下垂型喷头溅水盘与顶板的距离 75～150；第 7.2.3 条：障碍物宽度大于 1.2 m 时下方增设喷头；第 7.1.11 条：净空高度大于 800 的闷顶内设喷头，同时满足三个条件可不设。"),
        ("p", "GB 50261-2017 表 5.1.14：管道中心线距梁、柱、楼板 DN100 为 100、DN150 为 150。GB 50015-2019 第 3.6.2 条：给水管不得穿越变配电房等房间，不得在生产设备、配电柜上方通过；第 4.4.1 条：排水管不得敷设在电气机房内。"
              "GB 55037-2022 第 7.1.5 条：疏散通道、疏散走道净高度不应小于 2.1 m。"),
        ("p", "以上条文 2026-12-16 在规范转载网站上查的原文，表格是读图抄的，只有一个来源，定稿前对一次纸质规范。「小管让大管、有压让无压、电在上水在下」这类排布次序没有查到国标或行标条文，是通行做法。"),
        ("h", "五、结论"),
        ("p", "1. 一共 %d 段管线，交叉和重叠 %d 处：A %d、B %d、C %d、P %d，其余 %d 处在任何位置上下错开都放得下。归并成 %d 组，见清单。"
              % (n_items, sum(tot.values()), tot["A"], tot["B"], tot["C"], tot["P"], tot[""], len(gs))),
        ("p", "2. 明装区分段核净空。按 %s-02 的建议标高排：喷淋干管和风管贴深梁底，桥架在最下一层，交叉的地方只有少数几处要离开深梁。" % PFX),
        ("p", "3. 吊顶的区域是主要问题。吊顶上方深梁下的可用高度只有：%s。风管、桥架、喷淋干管都要 300～550，从深梁下过不去，只能顺着深梁走，或在梁窝里走。" % ztx),
        (("p", "4. 26栋一层洁净区不吊顶（甲方 12-16 定）：行车运行范围上方，管线最低点不低于 %d（行车主梁顶 %d），深梁下只剩 %d，风管、桥架、喷淋干管都过不了深梁，只能在梁窝里顺着深梁走。"
               "净化风管是东西向的（%.0f m），桥架主要是南北向的（%.0f m），两者垂直，不管深梁朝哪个方向，总有一种要横穿深梁。本层 A 级 %d 处。"
               "办法：桥架主干改走行车运行范围以外（洁净区东侧通道上方等），再顺着深梁方向分支进去；或交叉处把风管改扁。洁净区仍须核实梁位及风管下增设喷头条件。"
               % (lo26, D["crane"]["top"], D["space"]["26栋1F"]["b_low"] - lo26, duct_ew, tray["NS"], D["res"]["26栋1F"]["cnt"]["A"])) if none26 else
         ("p", "4. 26栋一层洁净区：净化风管是东西向的（%.0f m），桥架主要是南北向的（%.0f m），两者垂直。不管深梁朝哪个方向，总有一种要横穿深梁，而吊顶底 4250 被行车（主梁顶 %d）卡住不能再降。"
               "A 级的 %d 处全在这里，都是净化风管和桥架交叉。办法：桥架主干改走洁净区东侧不吊顶的区域，再顺着深梁方向分支进去；或交叉处把风管改扁。" % (duct_ew, tray["NS"], D["crane"]["top"], D["res"]["26栋1F"]["cnt"]["A"]))),
        ("p", "5. " + ("三个吊顶区（26栋三层、28栋二层和三层）" if none26 else "其余三个吊顶区") + "，把吊顶底降到下面的数以下，单根管线就都能从深梁下过：%s。按 3000 排布，优先改线。降低吊顶须另行会审。" % need),
        ("p", "6. 已调整喷淋干管和主干桥架走向。平行净距按400复核。天车轨顶按3000控制，交叉处管底先留3050，吊杆两侧各留150。"),
        ("p", "7. 专项核对 %d 条：宽度大于 1.2 m 的风管下方要增设喷头；吊顶上方净空都大于 800；水管从配电箱旁边、设备上方、电池仓里过；室内机和风管、桥架重叠；管线和空中输送轨道交叉。见 %s-%02d。" % (n_spec, PFX, no_spec)),
        ("h", "六、要先定的事"),
        ("p", "1. 现场量梁：每层深梁、浅梁各朝哪个方向、间距多少，复核梁底标高（26栋主梁底、副梁底的数和装修公司图上的相反）和板厚。这一条定了，%s-%02d 表里哪个方向的管线要改才定得下来。" % (PFX, no_single)),
        ("p", "2. 吊顶标高降不降。3. 各区域的控制净高。4. 厂家核天车弯道、箱体、支架和吊点荷载。5. 注塑层复测行车跨间的梁和天花净高，核机台散热与满产冷负荷。"),
        ("h", "七、各层小结"),
    ]
    for key in ORDER:
        rec = next((r for r in recs if r["key"] == key), None)
        for i, t in enumerate((rec["notes"] if rec else MC.floor_notes(D, key))):
            paras.append(("p", ("%s%s：" % (key[:3], MC.CN_FLOOR[key[3:]]) if i == 0 else "　　") + t))
    fh, ok = bk.flow(bk.sheet(*sheets[1][:2]), "管线综合图 · 说明", paras, ncol=3, fh=2.5)
    say("说明页字号 %.1f%s" % (fh, "" if ok else "（放不下！）"))

    # ---- 02 空间、占高、建议标高
    x0, y0, x1, y1 = bk.sheet(*sheets[2][:2])
    T("各层空间、管线占高和建议标高表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rowsA, rowsB, rowsC = [], [], []
    for key in ORDER:
        sp = D["space"][key]
        for z in D["scheme"][key]:
            nd = z.get("need")
            fl = "%s%s" % (key[:3], MC.CN_FLOOR[key[3:]])
            rowsA.append([fl, MC.ztxt(key, z["zt"], z["zh"]), sp["H"], "%d（%s）" % (sp["b_low"], sp["deep"]), sp["b_high"], sp["slab"], z["lo"], z["s"][0], z["s"][1], z["s"][2],
                          ("行车卡住，不能降" if key == "26栋1F" else nd["single_deep"]) if nd else "—", (nd["cross_shal"] or "—") if nd and key != "26栋1F" else "—"])
            rowsB.append([fl, MC.ztxt(key, z["zt"], z["zh"])] + [("%d　%s" % (z["svc"][n]["R"], MARK[z["svc"][n]["cls"]])) if n in z["svc"] else "—"
                                                              for n in ("喷淋干管", "喷淋配水管", "风管", "桥架", "冷媒、给水", "排水横支管")])
            el = z.get("elev")
            if el:
                rowsC.append([fl, MC.ztxt(key, z["zt"], z["zh"]), el["spr"], el["duct_bot"] if el["duct_bot"] else "—", "%d / %d" % (el["tray_bot"], el["tray_top"]), el["small_top"], el["low"],
                              "可以" if el["cross_ok"] else "要离开深梁"])
    y = y1 - 9
    T("表一　各区域的空间（mm）", x0, y - 2, 2.8)
    y = bk.table(x0, x1, y - 5, ["楼层", "区域", "层高", "深梁底", "浅梁底", "板底", "管线下限", "深梁下可用", "浅梁下可用", "梁窝可用", "单根都过深梁，吊顶最高", "交叉都在浅梁下，吊顶最高"],
                 [20, 62, 16, 28, 16, 16, 18, 20, 20, 20, 40, 40], rowsA, rh=5.6, left=(1,), red=lambda r: isinstance(r[7], int) and r[7] < 300)
    T("表二　各类管线占的高度（上方净距 + 本体 + 保温吊架，取本区最大的一根）和能从哪里过：√ = 深梁下也能过；深梁下× = 浅梁下可以、深梁下不行；只能梁窝 = 任何梁下都过不去", x0, y - 5, 2.5)
    y = bk.table(x0, x1, y - 8, ["楼层", "区域", "喷淋干管 DN150", "喷淋配水管", "风管", "桥架", "冷媒、给水管", "上一层的排水横支管"], [20, 62, 42, 42, 42, 42, 42, 42], rowsB, rh=5.6, left=(1,),
                 red=lambda r: any("×" in str(v) or "梁窝" in str(v) or "放不下" in str(v) for v in r[2:]))
    T("表三　不吊顶区的建议标高（mm，从地面算）：喷淋干管和风管贴深梁底，桥架放最下一层，冷媒和给水小管贴梁底；喷淋支管和喷头、上层排水横支管在梁窝里", x0, y - 5, 2.5)
    y = bk.table(x0, x1, y - 8, ["楼层", "区域", "喷淋干管管中心", "风管底（含保温吊架）", "桥架底 / 顶", "冷媒、给水管顶", "最低点", "风管和桥架在深梁下交叉"], [20, 62, 38, 44, 40, 38, 30, 50], rowsC, rh=5.6, left=(1,))
    for i, t in enumerate([
            "红字 = 深梁下可用高度不到 300，或有管线从深梁下过不去。深梁、浅梁只是按梁底标高分的；26栋较低的是副梁底，28栋较低的是主梁底，26栋的这两个数和装修公司的图相反，要现场核。",
            "「单根都过深梁，吊顶最高」= 把吊顶底降到这个数以下，本区每一根管线自己都能从深梁下过；「交叉都在浅梁下，吊顶最高」= 降到这个数以下，所有交叉都能在浅梁下完成（只需离开深梁）。",
            "板底 = 层高减假设的板厚 %d；管线下限 = 吊顶底加吊顶构造，或控制净高。桥架顶到梁底、板底和上方管线都留 300（GB 50054-2011 第 7.6.16 条）。" % MC.SLAB_T]):
        T(t, x0, y - 5 - i * 4.2, 2.3, maxw=x1 - x0)

    # ---- 交叉和碰撞清单
    for pg in range(n_list):
        x0, y0, x1, y1 = bk.sheet(*sheets[3 + pg][:2])
        T(sheets[3 + pg][1], (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
        rows = [[g["no"], "%s%s" % (g["key"][:3], MC.CN_FLOOR[g["key"][3:]]), MC.CLS_TXT[g["cls"]], g["a"], g["b"], g["zt"], len(g["pts"]),
                 g["R"] if g["cls"] != "P" else "—", "%d / %d / %d" % g["s"], g["fix"]] for g in gs[pg * LIST_ROWS:(pg + 1) * LIST_ROWS]]
        yb = bk.table(x0, x1, y1 - 9, ["序号", "楼层", "等级", "上面的管线", "下面的管线", "区域", "处数", "要的高度", "可用：深梁下 / 浅梁下 / 梁窝", "处理办法"],
                      [11, 18, 24, 38, 38, 20, 11, 15, 40, 163], rows, rh=5.7, left=(9,), red=lambda r: str(r[2]).startswith("A"))
        T("序号和综合平面图上圈里的数对应，同一组的各处用同一个号。高度单位 mm。红字 = A 级。逐点的坐标见 xlsx「交叉碰撞（逐点）」。排水横支管是上一层的，走在本层顶部。", x0, yb - 4.5, 2.3, maxw=x1 - x0)

    # ---- 单根管线过梁核对表
    x0, y0, x1, y1 = bk.sheet(*sheets[no_single][:2])
    T("单根管线过梁核对表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows = []
    for key in ORDER:
        sp = D["space"][key]
        for q in D["res"][key]["single"]:
            lo = (q["zh"] + sp["cgap"]) if q["zt"] == "吊顶区" else (q["zh"] if q["zt"] == "行车上方" else (MC.RACK_CLEAR if q["zt"] == "货架上方" else sp["clear"]))
            tight = "（临界）" if q["lack"] <= 30 else ""
            if q["cls"] == "C":
                res_ = "深梁下过不去，缺 %d%s" % (q["lack"], tight)
                how = "只能顺着深梁走。深梁朝东西：%s；深梁朝南北：%s" % ("南北向的 %.0f m 要改" % q["NS"] if q["NS"] >= 0.5 else "都顺梁，不用改",
                                                              "东西向的 %.0f m 要改" % q["EW"] if q["EW"] >= 0.5 else "都顺梁，不用改")
            elif q["cls"] == "B":
                res_ = "浅梁下也过不去，缺 %d%s" % (q["lack"], tight)
                how = "两个方向都过不了梁，出不了梁窝：改小规格，或改走行车运行范围以外" if q["zt"] == "行车上方" else "两个方向都过不了梁，出不了梁窝：改小规格、改走不吊顶的区域，或降吊顶"
            else:
                res_ = "梁窝里也放不下，缺 %d%s" % (q["lack"], tight)
                how = "改规格或改走向"
            rows.append(["%s%s" % (key[:3], MC.CN_FLOOR[key[3:]]), MC.ztxt(key, q["zt"], q["zh"]), q["name"], q["n"], q["R"], sp["b_low"] - lo, sp["b_high"] - lo, res_,
                         "%.0f" % q["EW"], "%.0f" % q["NS"], how])
    yb = bk.table(x0, x1, y1 - 9, ["楼层", "区域", "管线", "段数", "要的高度", "深梁下可用", "浅梁下可用", "结论", "东西向 m", "南北向 m", "怎么办"],
                  [18, 56, 40, 11, 16, 18, 18, 52, 16, 16, 117], rows, rh=5.7, left=(1, 7, 10), red=lambda r: "浅梁下也" in str(r[7]) or "梁窝里也" in str(r[7]))
    T("按走向合计：现场量出深梁的走向以后，看这张表哪一边要改", x0, yb - 5, 2.6)
    rows2 = []
    for key in ORDER:
        zs_ = []
        for q in D["res"][key]["single"]:
            if (q["zt"], q["zh"]) not in zs_:
                zs_.append((q["zt"], q["zh"]))
        for zt, zh in zs_:
            qs = [q for q in D["res"][key]["single"] if (q["zt"], q["zh"]) == (zt, zh)]
            ns, ew = {}, {}
            for q in qs:
                nm = q["name"].replace("（上一层的）", "")
                ns[nm] = ns.get(nm, 0.0) + (q["NS"] if q["cls"] == "C" else q["NS"] + q["EW"])       # B、A 级两个方向都过不了，两边都算
                ew[nm] = ew.get(nm, 0.0) + (q["EW"] if q["cls"] == "C" else q["NS"] + q["EW"])
            f_ = lambda dct: "、".join("%s %.0f" % (n, v) for n, v in dct.items() if v >= 0.5) or "没有"
            a, b = sum(ns.values()), sum(ew.values())
            rows2.append(["%s%s" % (key[:3], MC.CN_FLOOR[key[3:]]), MC.ztxt(key, zt, zh), f_(ns), "%.0f" % a, f_(ew), "%.0f" % b,
                          "差不多" if abs(a - b) < 0.15 * max(a, b, 1) else ("深梁朝东西时改得少" if a < b else "深梁朝南北时改得少")])
    yb = bk.table(x0, x1, yb - 8, ["楼层", "区域", "深梁朝东西：要改的是南北向的（m）", "合计 m", "深梁朝南北：要改的是东西向的（m）", "合计 m", "比较"],
                  [18, 56, 112, 16, 112, 16, 48], rows2, rh=5.7, left=(1, 2, 4))
    for i, t in enumerate([
            "这张表只看每根管线自己：要的高度 = 上方净距 + 本体 + 保温吊架。表里没列的管线，从深梁下也过得去。长度是这类管线在本区域里的总长，按走向分开统计。",
            "梁朝哪个方向现在不知道。现场量完以后对这张表：和深梁垂直的那个方向的管线要改走向（改成顺着深梁走，从不吊顶的区域分支进去），或者按 %s-02 表一的数降吊顶。" % PFX,
            ("26栋一层行车运行范围上方的下限由行车定（不低于 %d），不能降，只能改走向。喷淋干管可以放在行车运行范围以外的通道上方，配水管从梁窝里接进去。" % lo26 if none26 else
             "26栋一层洁净区的吊顶被行车卡住不能降，只能改走向。喷淋干管缺得不多的地方，可以把干管放在不吊顶的通道上方，各房间的配水管从梁窝里接进去。")]):
        T(t, x0, yb - 4.5 - i * 4.2, 2.3, maxw=x1 - x0)

    # ---- 专项核对表
    x0, y0, x1, y1 = bk.sheet(*sheets[no_spec][:2])
    T("专项核对表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows = []
    for key in ORDER:
        for s in D["res"][key]["special"]:
            rows.append([len(rows) + 1, "%s%s" % (key[:3], MC.CN_FLOOR[key[3:]]), s["kind"], s["what"], s["why"], s["fix"]])
    rh = 5.6 if len(rows) <= 38 else max(4.6, 214.0 / (len(rows) + 1))
    yb = bk.table(x0, x1, y1 - 9, ["序号", "楼层", "项目", "情况", "依据", "处理"], [10, 18, 34, 128, 62, 126], rows, rh=rh, hh=2.1 if rh >= 5.4 else 1.9, left=(3, 4, 5), maxlines=2)
    T("室内机和管线重叠、水管从配电箱旁边过的位置，在综合平面图上用红菱形标出。轨顶控制3000、箱底不低于2200，按实物回转和支架复核。", x0, yb - 4.5, 2.3, maxw=x1 - x0)

    # ---- 典型剖面
    x0, y0, x1, y1 = bk.sheet(*sheets[no_sec])
    T("典型剖面示意", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    pw, ph = (x1 - x0) / 3.0, (y1 - 14 - y0 - 12) / 2.0
    for i, (key, zt) in enumerate(SEC_ZONES):
        if zt == "吊顶区" and not any(z["zt"] == "吊顶区" for z in D["scheme"][key]) and any(z["zt"] == "行车上方" for z in D["scheme"][key]):
            zt = "行车上方"                                           # 12-16 26栋1F 洁净区不吊顶：剖面画行车运行范围上方
        _sec(bk, D, key, zt, x0 + (i % 3) * pw, y0 + 12 + (1 - i // 3) * ph, pw)
    T("示意：梁的位置、间距和宽度是随手画的，只有标高是实测或假设的数。管线按建议的位置放在梁窝里；吊顶区的管线贴着下限放。红线 = 三种位置的可用高度；桥架上方的 300 是 GB 50054-2011 第 7.6.16 条的净距。",
      x0, y0 + 6, 2.3, maxw=x1 - x0)
    T("从深梁下过不去的管线（见 %s-02 表二），到深梁前要么顺着梁走，要么在不吊顶的区域过梁。" % PFX, x0, y0 + 2, 2.3, maxw=x1 - x0)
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
        ws.freeze_panes = "A3"
        return ws

    fl = lambda key: "%s%s" % (key[:3], MC.CN_FLOOR[key[3:]])
    rows = []
    for key in ORDER:
        sp = D["space"][key]
        for z in D["scheme"][key]:
            nd, el = z.get("need") or {}, z.get("elev") or {}
            rows.append([fl(key), MC.ztxt(key, z["zt"], z["zh"]), sp["H"], sp["b_low"], sp["deep"], sp["b_high"], sp["slab"], z["lo"], z["s"][0], z["s"][1], z["s"][2],
                         nd.get("single_deep"), nd.get("cross_shal"), nd.get("cross_deep"), el.get("spr"), el.get("duct_bot"), el.get("tray_bot"), el.get("tray_top"), el.get("small_top")])
    sheet("各层空间", "单位 mm。深梁 = 两个梁底里较低的；板底 = 层高减假设板厚 %d；%s" % (MC.SLAB_T, "26栋一层洁净区不吊顶，行车运行范围上方的下限由行车定，没有建议标高。" if D["space"]["26栋1F"].get("over") else "26栋一层吊顶被行车卡住，「吊顶最高」那几列对它没有意义。"),
          ["楼层", "区域", "层高", "深梁底", "深梁是", "浅梁底", "板底", "管线下限", "深梁下可用", "浅梁下可用", "梁窝可用", "单根都过深梁的吊顶最高", "交叉都在浅梁下的吊顶最高", "交叉都在深梁下的吊顶最高",
           "建议：喷淋干管中心", "建议：风管底", "建议：桥架底", "建议：桥架顶", "建议：小管顶"], [10, 30, 8, 8, 8, 8, 8, 10, 10, 10, 10, 14, 14, 14, 12, 12, 12, 12, 12], rows)
    rows = []
    for key in ORDER:
        for it in D["items"].get(key, []):
            a, b = it["pts"][0], it["pts"][-1]
            rows.append([it["id"], fl(key), it["d"], it["kind"], it["label"], round(it["w"] * 1000), it["h"], it["R"], it["L"], "(%.1f, %.1f)" % a, "(%.1f, %.1f)" % b,
                         {"": "深梁下也能过", "C": "深梁下过不去", "B": "只能在梁窝", "A": "梁窝也放不下"}[it["worst"]]])
    sheet("管线清单", "四套图里画了走向的管线。坐标是楼内坐标 m（x 从西墙往东，y 从南墙往北）；高、要的高度单位 mm；要的高度 = 上方净距 + 本体 + 保温吊架。",
          ["编号", "楼层", "专业", "类别", "名称和规格", "宽", "高（本体）", "要的高度", "长 m", "起点", "终点", "自己过梁"], [14, 10, 6, 22, 52, 8, 10, 10, 8, 14, 14, 16], rows)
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
            rows.append([q.get("g"), fl(key), MC.CLS_TXT.get(q["cls"], "不用处理"), q["x"], q["y"], q["a"]["label"], q["b"]["label"], MC.ztxt(key, q["zt"], q["zh"]), q["R"],
                         q["lack"] or None, q["sub"] or None, q["plen"] if q["cls"] == "P" else None])
    sheet("交叉碰撞（逐点）", "每一个交叉点。x、y 是楼内坐标 m。「不用处理」= 上下错开在深梁下也放得下。",
          ["清单序号", "楼层", "等级", "x", "y", "上面的管线", "下面的管线", "区域", "要的高度", "缺", "平面问题", "重叠或平行长度 m"], [8, 10, 14, 7, 7, 46, 46, 30, 10, 8, 10, 14], rows)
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
    sheet("专项核对", "宽风管、吊顶内喷头、水管和电气、室内机、空中输送轨道、行车。", ["楼层", "项目", "情况", "依据", "处理"], [10, 20, 70, 44, 70], rows)
    rows = [["范围", "电施、水施、暖施、消施四套图（2026-12-16 版）里画了走向的管线。没有消火栓管、机械排烟风管、弱电桥架、工艺管、照明插座支线和灯具。"],
            ["梁", "梁的平面位置和走向没有资料，每层只有主梁底、副梁底两个数（装修公司 11-13 实测）。较低的叫深梁，较高的叫浅梁。"],
            ["假设", "板厚 %d；吊顶构造：彩钢板 50、轻钢龙骨 100；控制净高：26栋一层和 28栋一层 3000，货架上方 3900，其余 2600；桥架规格按电缆合计、填充率 40%% 估。" % MC.SLAB_T],
            ["占高", "风管 50 + 高 + 100；桥架 300 + 高 + 40；喷淋干管 DN150 为 70 + 165 + 60；其余水管、冷媒管 50 + 管径 + 60；排水横支管另加坡降。"],
            ["净距", "和桥架交叉 300、平行 400（GB 50303-2015 附录 F、GB 50054-2011 表 7.6.20）；其余交叉 100（GB 50303-2015 附录 G 注）。"],
            ["依据的核实程度", "条文 2026-12-16 查自规范转载网站，表格是读图，只有一个来源，定稿前对一次纸质规范。排布次序是通行做法，没有查到国标或行标条文。"],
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
    n_list = max(1, int(math.ceil(len(D["groups"]) / float(LIST_ROWS))))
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
