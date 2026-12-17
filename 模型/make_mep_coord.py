# -*- coding: utf-8 -*-
"""稔田厂区 26栋、28栋 管线综合图（管综）：把电、水、暖、消四套图里的管线和行车、货架、吊顶叠到一起，核空间、查交叉和碰撞。

2026-12-16 用户问「要给施工单位施工还缺少哪些」，缺项之一是管线综合；用户：「先做管线综合」。

数据全部取自四套图的出图脚本（不另画一套）：
  · 暖：make_hvac_system.get_design() —— 新风管、排风管、净化送回风管（干管 / 支管）、冷媒和冷凝水管、室内机。
  · 电：make_power_system.get_design() —— 各配电箱的干线走向（和配电平面图 plan_draw 同一算法），按同一段里的电缆截面合计选桥架。
  · 消：make_fire_system.get_design() —— 喷淋配水干管、各房间配水管、配水支管。消火栓管和机械排烟风管那两套图里没有路由，这里也就没有。
  · 水：make_water_system.get_design() —— 给水支管、一层给水干管；排水横支管走在本层楼板下，所以算到下一层的顶部空间里。
  · 空间：make_cad_dxf.HEIGHTS（层高、主梁底、副梁底，装修公司实测）、吊顶标高（各层高度控制表）、26栋一层洁净区（12-16 起不吊顶）和行车、28栋一层货架、空中输送轨道。

怎么判断（见 analyse）：
  · 梁的平面位置和走向没有资料，只有两个梁底标高。较低的叫「深梁」，较高的叫「浅梁」，两根梁之间、板底以下叫「梁窝」。板厚假设 120。
  · 每一处的下限：有吊顶的 = 吊顶底 + 吊顶构造；不吊顶的 = 本图定的控制净高。可用高度 = 深梁底 / 浅梁底 / 板底 − 下限，三个数。
  · 一根管线要的高度 = 它上方要留的净距 + 本体 + 保温吊架；两根交叉要的高度 = 上面那根的 + 两根之间的净距 + 下面那根的本体。
  · 等级：A = 梁窝里也放不下；B = 只能在梁窝里（任何梁下都过不去）；C = 浅梁下可以、深梁下过不去；P = 平面上画在同一位置或平行净距不够。
用法：python -X utf8 模型/make_mep_coord.py            出 DXF、PDF、xlsx 到 布局规划/管线综合图_<日期>/
      python -X utf8 模型/make_mep_coord.py --check    只汇总、核对，打印结果
"""
import json
import math
import os
import pickle
import sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
os.environ["RT_CD"] = "1"
from height_table import GRID_MM
from floors_upper import UPPER_CLEAN_ROOMS

DATE = os.environ.get("RT_CAD_DATE") or __import__("datetime").date.today().isoformat()
TAG = DATE.replace("-", "")
OUTDIR = os.environ.get("RT_MEP_OUT") or os.path.join(ROOT, "模型", "_出图", "管线综合图_%s" % TAG)
PFX = "管综"
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
CN_FLOOR = {"1F": "一层", "2F": "二层", "3F": "三层"}

# ---------------------------------------------------------------- 本图定的数（假设，图上都写明）
SLAB_T = 120                    # 楼板厚 mm：没有结构图，假设 120
CEIL_H = GRID_MM                # 26栋3F 无尘车间和 28栋2F 同高
CEIL_ROOMS = {**UPPER_CLEAN_ROOMS,
              "28栋3F": ("办公区", "接待会议室", "生产/计划会议室", "小会议室", "接待区/吧台", "培训室/活动室", "文控/法规室", "留样室", "实验室", "机房", "验货房")}
CEIL_GAP = {"26栋1F": 50, "26栋3F": 50, "28栋2F": 50, "28栋3F": 100}       # 吊顶构造占的高度：洁净 / 无尘车间彩钢板吊顶按板厚 50；办公区轻钢龙骨吊顶按 100
CEIL_KIND = {"26栋1F": "洁净区彩钢板吊顶", "26栋3F": "无尘车间吊顶", "28栋2F": "无尘车间吊顶", "28栋3F": "办公区吊顶"}
CLEAR_REQ = {"26栋1F": 3000, "26栋2F": 2600, "26栋3F": 2600, "28栋1F": 3000, "28栋2F": 2600, "28栋3F": 2600}      # 不吊顶处管线最低点不得低于这个数（控制净高）
RACK_CLEAR = 3900               # 28栋一层货架上方：货架顶约 3.6 m，再留 0.3 m
# 各类管线：ct = 上方要留的净距，add = 本体以外的附加（保温、法兰、吊架横担）mm
SPEC = {"风管": dict(ct=50, add=100),        # 保温 2×25 + 横担 40 + 余量；顶上留 50
        "桥架": dict(ct=300, add=40),        # GB 50054-2011 第 7.6.16 条：托盘和梯架上部距顶棚或其他障碍物不应小于 0.30 m；横担 40
        "喷淋": dict(ct=50, add=60),         # GB 50261-2017 表 5.1.14：管中心距梁、柱、楼板 DN100 为 100、DN150 为 150（DN150 另按 70 取）；卡箍和吊架 60
        "水管": dict(ct=50, add=60),
        "冷媒": dict(ct=50, add=60)}
GAP = 100                       # 两根管线上下交叉的净距：GB 50303-2015 附录 G 注：导管或配线槽盒与其他管道平行或交叉不应小于 100
GAP_TRAY = 300                  # 桥架和管道交叉的净距：GB 50303-2015 附录 F、GB 50054-2011 表 7.6.20（一般 / 其他工艺管道 交叉 300、平行 400）
PAR_TRAY = 0.4                  # 桥架和管道平行净距 m
RANK = {"排水": -1, "喷淋": 0, "风管": 1, "冷媒": 2, "水管": 3, "桥架": 9}      # 上下交叉时谁在上（数小的在上）；桥架上方本来就要留 300，放最下面最省高度
OD = {2.5: 12.5, 4: 14, 6: 15.5, 10: 18.5, 16: 21.5, 25: 26, 35: 28.5, 50: 32, 70: 37, 95: 42, 120: 46, 150: 51, 185: 56, 240: 63}       # 电缆参考外径 mm（同电施）
TRAY = [(100, 50), (150, 75), (200, 100), (300, 100), (400, 100), (400, 150), (600, 150), (800, 150), (800, 200)]
CLEAN_FLOOR = {"JK-26-1": "26栋1F", "JK-26-3": "26栋3F", "JK-28-2": "28栋2F"}
RAIL_KEY = {"26-2F": "26栋2F", "26-3F": "26栋3F", "28-2F": "28栋2F"}
UNIT_W = 0.84                   # 天花机面板边长 m
CLS_TXT = {"A": "A 放不下", "B": "B 只能在梁窝", "C": "C 避开深梁", "P": "P 平面重叠"}

PLAN_LAYERS = [["综-新风排风", 4, "Continuous", 25], ["综-净化风管", 202, "Continuous", 25], ["综-冷媒", 150, "DASHED", 18], ["综-桥架", 30, "Continuous", 35],
               ["综-喷淋干管", 5, "Continuous", 40], ["综-喷淋配水", 5, "Continuous", 20], ["综-喷淋支管", 8, "Continuous", 9], ["综-给水", 94, "Continuous", 30], ["综-排水", 34, "DASHED", 30],
               ["综-室内机", 8, "Continuous", 13], ["综-吊顶区", 42, "DASHED", 25], ["综-行车", 8, "DASHDOT", 25], ["综-轨道", 220, "DASHDOT", 25],
               ["综-碰撞", 1, "Continuous", 30], ["综-标注", 7, "Continuous", 13]]
PLAN_KEEP = ["稔田-产线台", "稔田-设备", "稔田-货架"]
LAYER_OF = {"新风管": "综-新风排风", "排风管": "综-新风排风", "净化送风管": "综-净化风管", "净化回风管": "综-净化风管", "冷媒冷凝水管": "综-冷媒", "桥架": "综-桥架",
            "喷淋干管": "综-喷淋干管", "喷淋配水管": "综-喷淋配水", "给水管": "综-给水", "排水横支管（上一层的）": "综-排水"}


def say(*a):
    sys.stdout.write(" ".join(str(x) for x in a) + "\n")
    sys.stdout.flush()


# ============================================================================================ 汇总各专业的管线
def _wh(size):
    """风管尺寸 → (总宽 mm, 高 mm, 文字)：有 (宽, 高) 和 (根数, 宽, 高) 两种写法"""
    if len(size) == 3:
        n, w, h = size
        return w * n, h, ("%d×%d" % (w, h)) if n == 1 else ("%d 根 %d×%d" % (n, w, h))
    return size[0], size[1], "%d×%d" % (size[0], size[1])


def _item(key, d, sys_, kind, grp, pts, w, h, label, ct=None, rank=None):
    pts = [(round(float(p[0]), 3), round(float(p[1]), 3)) for p in pts]
    if len(pts) < 2 or sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) < 0.3:
        return None
    sp = SPEC[grp]
    h = int(round(h))
    return dict(key=key, d=d, sys=sys_, kind=kind, grp=grp, pts=pts, w=max(0.05, float(w)), h=h, hb=h + sp["add"], ct=sp["ct"] if ct is None else ct,
                rank=RANK[grp] if rank is None else rank, label=label, L=round(sum(math.dist(a, b) for a, b in zip(pts, pts[1:])), 1))


def collect():
    import make_cad_dxf as M
    import make_hvac_system as HV
    import make_fire_system as XF
    import make_water_system as WS
    import make_power_system as PS
    import hvac_layout as HL
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    W = M._wms()
    HD, XD, WD, PD = HV.get_design(), XF.get_design(), WS.get_design(), PS.get_design()
    items = defaultdict(list)

    def add(key, *a, **k):
        it = _item(key, *a, **k)
        if it:
            it["id"] = "%s-%03d" % (key, len(items[key]) + 1)
            items[key].append(it)

    # ---- 暖：新风、排风、净化、冷媒
    for f in HD["fas"]:
        for run in f["runs"]:
            for d0, d1, q, size in run.get("secs") or []:
                if q < 1 or not size:
                    continue
                w_, h_, t_ = _wh(size)
                add(f["key"], "暖", f["id"], "新风管", "风管", HL.cut(run["pts"], d0, d1), w_ / 1000.0, h_, "%s 新风管 %s" % (f["id"], t_))
    for e in HD["exh"]:
        if e.get("path") and e.get("size"):
            w_, h_, t_ = _wh(e["size"])
            add(e["key"], "暖", "E%s" % e["no"], "排风管", "风管", e["path"], w_ / 1000.0, h_, "排风 E%s %s %s" % (e["no"], e["short"], t_))
    for cid, c in HD["cducts"].items():
        key = CLEAN_FLOOR[cid]
        outside = any(t in c.get("where_head", "") for t in ("屋面", "外墙外"))
        for u in c["units"]:
            for nm, pk, sk, kind in (("送风干管", "head", "head_size", "净化送风管"), ("回风干管", "rhead", "rhead_size", "净化回风管")):
                if u.get(pk) and u.get(sk) and not outside:
                    w_, h_, t_ = _wh(u[sk])
                    add(key, "暖", u["id"], kind, "风管", u[pk], w_ / 1000.0, h_, "%s %s %s" % (u["id"], nm, t_))
            for lt in u.get("lat") or []:
                if lt.get("seg") and lt.get("size"):
                    w_, h_, t_ = _wh(lt["size"])
                    add(key, "暖", u["id"], "净化送风管", "风管", lt["seg"], w_ / 1000.0, h_, "%s 送风支管 %s" % (u["id"], t_))
            for lt in u.get("rlat") or []:
                sz = (lt.get("size") if isinstance(lt, dict) else None) or u.get("rlat_size")
                sg = lt.get("seg") if isinstance(lt, dict) else lt
                if sg and sz:
                    w_, h_, t_ = _wh(sz)
                    add(key, "暖", u["id"], "净化回风管", "风管", sg, w_ / 1000.0, h_, "%s 回风支管 %s" % (u["id"], t_))
    units = {}
    for key in ORDER:
        cf = HD["floors"][key]["cf"]
        for sy in cf["systems"]:
            if sy.get("st") == "取消":
                continue
            for rt in sy.get("route") or []:
                add(key, "暖", "冷媒 %s" % sy["outdoor"], "冷媒冷凝水管", "冷媒", rt, 0.15, 60, "冷媒、冷凝水管（%s）" % sy["outdoor"])
        for o in cf.get("others") or []:
            for rt in o.get("route") or []:
                add(key, "暖", "冷媒 %s" % o.get("id"), "冷媒冷凝水管", "冷媒", rt, 0.12, 60, "冷媒、冷凝水管（%s）" % o.get("id"))
        units[key] = [(u["x"], u["y"], u["no"]) for u in cf["indoor"] if u.get("st") != "取消"]

    # ---- 电：干线走向（和配电平面图 plan_draw 同一算法），同一段里的电缆合起来选桥架
    boxes = PD["boxes"]
    for key in ORDER:
        bld, fl = key[:3], key[3:]
        src, tx = PS.SRC_POS[bld], PS.TRUNK_X[key]
        routes = []
        for b in boxes.values():
            if b["key"] != key:
                continue
            bx, by = b["pos"]
            if fl == "1F" and b["parent"] == "电房":
                p0 = src
            elif b["parent"] != "电房":
                p0 = boxes[b["parent"]]["pos"]
            else:
                p0 = PS.RISE[bld]
                if math.hypot(bx - p0[0], by - p0[1]) < 2.6:
                    continue
                routes.append((b, [p0, (p0[0], by), (bx, by)]))
                continue
            if abs(by - p0[1]) < 2.5 or abs(bx - p0[0]) < 0.6 or (fl == "1F" and b["parent"] != "电房" and boxes[b["parent"]]["parent"] != "电房"):     # 同 make_power_system.plan_draw（12-16 第三版：一层总柜下面的各箱沿主干走）
                routes.append((b, [p0, (bx, p0[1]), (bx, by)]))
            else:
                routes.append((b, PS.trunk_path(b, p0, tx)))
        lines = [(b, LineString(p)) for b, p in routes if LineString(p).length > 0.3]
        if not lines:
            continue
        net = unary_union([ln for _b, ln in lines])
        for sg in (net.geoms if hasattr(net, "geoms") else [net]):
            mid = sg.interpolate(0.5, normalized=True)
            bs = [b for b, ln in lines if ln.distance(mid) < 1e-6]
            area = sum(b["nc"] * math.pi * (OD.get(b["s"], 20) / 2.0) ** 2 for b in bs)
            tw_, th_ = next((t for t in TRAY if t[0] * t[1] >= area / 0.4), TRAY[-1])
            add(key, "电", "桥架", "桥架", "桥架", list(sg.coords), tw_ / 1000.0, th_, "桥架 %d×%d（%s）" % (tw_, th_, "、".join(b["id"] for b in bs)[:40]))

    # ---- 消：喷淋干管、各房间配水管（支管一排喷头一根，满铺，不逐根算，只在图上画）
    rows = {}
    for key in ORDER:
        f = XD["floors"][key]
        rows[key] = []
        if f.get("spine"):
            add(key, "消", "喷淋干管", "喷淋干管", "喷淋", f["spine"], 0.17, 165, "喷淋配水干管 DN150", ct=70)
            add(key, "消", "喷淋干管", "喷淋干管", "喷淋", [(f["spine_x"], f["riser"][1]), tuple(f["riser"])], 0.17, 165, "喷淋配水干管 DN150（接立管）", ct=70)
        for r in f["regs"]:
            for nm in ("spr_main", "spr_link"):
                if r.get(nm):
                    add(key, "消", "喷淋配水管", "喷淋配水管", "喷淋", r[nm], 0.11, 114, "喷淋配水管（%s）" % r["name"])
            rows[key] += [[tuple(p) for p in row] for row in r.get("spr_rows") or []]

    # ---- 水：给水支管、一层给水干管；上一层的排水横支管走在本层顶部
    risers, hv = WD["risers"], WD["hv"]
    for p in WD["pts"]:
        if p["key"] not in ORDER:
            continue
        if p["js"]:
            b = risers[p["js"]]["pos"]
            a = p["pos"]
            dn = p["dn_s"] or 25
            add(p["key"], "水", "给水 %s" % p["js"], "给水管", "水管", [a, WS.branch_mid(p, a, b, False), b], 0.06, dn, "给水支管 DN%d（用水点 %d）" % (dn, p["no"]))
        rid = p["ws"] or p.get("nl")
        # 同层架空区的支管在水施平面绘制，不计入下层顶部管线。
        if rid and p["dn_d"] and p["floor"] in ("2F", "3F") and not WS.side_waste(p):
            below = p["bld"] + ("1F" if p["floor"] == "2F" else "2F")
            b = (risers.get(rid) or hv[rid])["pos"]
            a = (p["pos"][0] + 0.22, p["pos"][1] + 0.22)
            L = abs(a[0] - b[0]) + abs(a[1] - b[1])
            add(below, "水", "排水 %s" % rid, "排水横支管（上一层的）", "水管", [a, WS.branch_mid(p, a, b, True), b], 0.12, p["dn_d"] + L * 26.0,
                "%s 排水横支管 DN%d，坡降约 %d（用水点 %d）" % (p["key"][3:], p["dn_d"], L * 26, p["no"]), rank=RANK["排水"])
    for bld, path in WS.MAIN_1F.items():
        qt = sum(r["q"] for r in risers.values() if r["bld"] == bld and r["kind"] == "J")
        dn = WS.supply_dn(qt, 25)[0]
        add(bld + "1F", "水", "给水干管", "给水管", "水管", path, 0.08, dn, "一层给水干管 DN%d" % dn)

    # ---- 空间：梁底、吊顶、行车、货架、设备、配电箱、怕水的房间、空中输送轨道
    ov = {}
    try:
        ovd = json.load(open(os.path.join(ROOT, "网页", "campus-src", "overhead_routes.json"), encoding="utf-8"))
        ov = {RAIL_KEY[k]: v["rails"] for k, v in ovd["floors"].items() if k in RAIL_KEY}
    except Exception as e:                                       # 没有这份数据就不画轨道
        say("空中输送轨道数据读不到：", e)
    space = OrderedDict()
    cz26 = M.clean26(W)                                              # 12-16 甲方「注塑车间不做吊顶了」：26栋1F 洁净区保留、不吊顶 → 没有吊顶区，行车运行范围上方单独算（见 over）
    for key in ORDER:
        fd = M.floor_data(key)
        H = M.HEIGHTS[key]
        ceil = OrderedDict()
        if key == "26栋1F" and not cz26["none"]:
            ceil["洁净区"] = (cz26["h"], [(q[0], q[1] + 30.0, q[2], q[3] + 30.0) for q in W["CEIL26"]["rects"]])
        for r in fd["rooms"]:
            if r["name"] in CEIL_ROOMS.get(key, ()):
                ceil.setdefault(r["name"], (CEIL_H, []))[1].extend([tuple(q) for q in r["rects"]])
        wet = []
        for r in fd["rooms"]:
            nm = r["name"]
            if ("电房" in nm or nm == "机房" or nm == "电池仓") and r["rects"]:
                wet.append((nm, [tuple(q) for q in r["rects"]]))
        space[key] = dict(H=H[0], b_low=min(H[1], H[2]), b_high=max(H[1], H[2]), deep="主梁" if H[1] <= H[2] else "副梁", slab=H[0] - SLAB_T, ceil=ceil, cgap=CEIL_GAP.get(key, 0),
                          clear=CLEAR_REQ[key], racks=[tuple(o["rect"]) for o in fd["objs"] if o["cls"] == "rack"], W=fd["shell"]["W"], D=fd["shell"]["D"],
                          units=units[key], rows=rows[key], rails=ov.get(key, []), wet=wet,
                          equip=[(o.get("name") or "设备", tuple(o["rect"])) for o in fd["objs"] if o["cls"] in ("mach", "equip", "line")],
                          boxes=[(b["id"], b["pos"][0], b["pos"][1]) for b in boxes.values() if b["key"] == key])
    cr = W.get("CRANE26") or {}
    crane = dict(top=int(round(cr.get("z", {}).get("gir1", 4.18) * 1000)),
                 runs=[(c["name"], (c["faces"][0], c["runway"][0] + 30.0, c["faces"][1], c["runway"][1] + 30.0)) for c in cr.get("cranes", [])])
    if cz26["none"]:                                                 # 不吊顶：行车运行范围上方的管线最低点不低于 cz26["low"]（行车主梁顶以上），三台行车都算
        space["26栋1F"]["over"] = (cz26["low"], [q for _nm, q in crane["runs"]])
    return dict(items=dict(items), space=space, crane=crane, cz26=cz26)


# ============================================================================================ 核空间、查交叉
def zone_of(sp, x, y):
    """这一点的 (管线下限 mm, 区域类别, 吊顶底标高或 None)"""
    for nm, (h, rects) in sp["ceil"].items():
        if any(q[0] - 1e-6 <= x <= q[2] + 1e-6 and q[1] - 1e-6 <= y <= q[3] + 1e-6 for q in rects):
            return h + sp["cgap"], "吊顶区", h
    ov = sp.get("over")
    if ov and any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in ov[1]):
        return ov[0], "行车上方", ov[0]                                # 第三个数借来放下限，ztxt 用
    if any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in sp["racks"]):
        return RACK_CLEAR, "货架上方", None
    return sp["clear"], "不吊顶区", None


def ztxt(key, zt, zh):
    if zt == "吊顶区":
        return ("洁净区吊顶上方（吊顶底 %d）" if key == "26栋1F" else "吊顶上方（吊顶底 %d）") % zh
    if zt == "行车上方":
        return "行车运行范围上方（不低于 %d）" % zh
    return "货架上方（不低于 %d）" % RACK_CLEAR if zt == "货架上方" else "不吊顶区（不低于 %d）" % CLEAR_REQ[key]


def cls_of(R, sp, lo):
    """要的高度 R 放在哪里放得下 → (等级, 差多少)：'' = 深梁下也能过"""
    if R <= sp["b_low"] - lo:
        return "", 0
    if R <= sp["b_high"] - lo:
        return "C", R - (sp["b_low"] - lo)
    if R <= sp["slab"] - lo:
        return "B", R - (sp["b_high"] - lo)
    return "A", R - (sp["slab"] - lo)


def gname(it):
    return it["kind"]


def _gap(a, b):
    return GAP_TRAY if "桥架" in (a["grp"], b["grp"]) else GAP


def crossing_height(up, dn, overlap, line):
    """排水由上游向立管找坡。取交叠范围最下游处累计坡降，整段及末端仍核全坡降。"""
    from shapely.geometry import Point
    required = up["ct"] + up["hb"] + _gap(up, dn) + dn["hb"]
    if up["rank"] != RANK["排水"] or overlap.geom_type != "Polygon":
        return required
    end = max(line.project(Point(p)) for p in overlap.exterior.coords)
    return required - math.floor(max(0, line.length - end) * 26)


def analyse(D):
    from shapely.geometry import LineString, Point, box
    res = OrderedDict()
    for key in ORDER:
        its, sp = D["items"].get(key, []), D["space"][key]
        geo = {}
        for it in its:
            ln = LineString(it["pts"])
            geo[it["id"]] = (ln, ln.buffer(it["w"] / 2.0, cap_style=2, join_style=2))
        # ---- 单根管线：一段一段看，自己过不过得了梁；按走向记长度
        single = defaultdict(lambda: dict(EW=0.0, NS=0.0, R=0, lack=0, n=set()))
        for it in its:
            R = it["ct"] + it["hb"]
            it["R"], it["worst"] = R, ""
            for a, b in zip(it["pts"], it["pts"][1:]):
                L = math.dist(a, b)
                if L < 0.05:
                    continue
                dr = "EW" if abs(b[0] - a[0]) >= abs(b[1] - a[1]) else "NS"
                n = max(1, int(round(L / 0.5)))
                for i in range(n):
                    t = (i + 0.5) / n
                    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    lo, zt, zh = zone_of(sp, x, y)
                    c, lack = cls_of(R, sp, lo)
                    if c:
                        g = single[(zt, zh, gname(it), c)]
                        g[dr] += L / n
                        g["R"], g["lack"] = max(g["R"], R), max(g["lack"], lack)
                        g["n"].add(it["id"])
                        if not it["worst"] or c < it["worst"]:
                            it["worst"] = c
        singles = [dict(key=key, zt=k[0], zh=k[1], name=k[2], cls=k[3], EW=round(v["EW"], 1), NS=round(v["NS"], 1), R=v["R"], lack=v["lack"], n=len(v["n"]))
                   for k, v in single.items() if v["EW"] + v["NS"] >= 1.0]
        singles.sort(key=lambda q: (q["zt"] != "吊顶区", q["cls"], -q["R"]))
        # ---- 两根管线相交、重叠、平行净距不够
        cross = []
        for i, a in enumerate(its):
            la, ga = geo[a["id"]]
            for b in its[i + 1:]:
                if a["sys"] == b["sys"] or (a["grp"] == b["grp"] and a["grp"] in ("桥架", "喷淋")):
                    continue
                if a["grp"] in ("冷媒", "水管") and b["grp"] in ("冷媒", "水管"):
                    continue                                     # 两根小管交叉：现场错开，不逐个列
                lb, gb = geo[b["id"]]
                up, dn = (a, b) if a["rank"] <= b["rank"] else (b, a)
                R = up["ct"] + up["hb"] + _gap(a, b) + dn["hb"]
                hit = False
                if ga.intersects(gb):
                    inter = ga.intersection(gb)
                    for part in (inter.geoms if hasattr(inter, "geoms") else [inter]):
                        if part.is_empty or part.area < 1e-4:
                            continue
                        hit = True
                        c = part.centroid
                        lo, zt, zh = zone_of(sp, c.x, c.y)
                        mnx, mny, mxx, mxy = part.bounds
                        plen = max(mxx - mnx, mxy - mny)
                        par = plen > max(3.0 * max(a["w"], b["w"]), 2.0)                # 重叠很长 = 两条线画在同一位置
                        R = crossing_height(up, dn, part, geo[up["id"]][0])
                        cl, lack = cls_of(R, sp, lo)
                        cross.append(dict(key=key, x=round(c.x, 1), y=round(c.y, 1), a=up, b=dn, R=R, lo=lo, zt=zt, zh=zh, cls="P" if par else cl, lack=lack,
                                          sub="重叠" if par else "", plen=round(plen, 1)))
                if not hit and "桥架" in (a["grp"], b["grp"]) and a["grp"] != b["grp"] and "风管" not in (a["grp"], b["grp"]):
                    near = la.buffer(a["w"] / 2.0 + b["w"] / 2.0 + PAR_TRAY, cap_style=2).intersection(lb)
                    if near.length > 3.0:
                        c = near.centroid
                        lo, zt, zh = zone_of(sp, c.x, c.y)
                        cross.append(dict(key=key, x=round(c.x, 1), y=round(c.y, 1), a=up, b=dn, R=R, lo=lo, zt=zt, zh=zh, cls="P", lack=0, sub="净距", plen=round(near.length, 1)))
        cross = [q for q in cross if q["cls"]] + [q for q in cross if not q["cls"]]
        # ---- 专项核对
        special = []
        wide = defaultdict(float)
        for it in its:
            if it["grp"] == "风管" and it["w"] > 1.2:
                ln = geo[it["id"]][0]
                lo, zt, zh = zone_of(sp, *ln.interpolate(0.5, normalized=True).coords[0])
                wide[(it["label"], zt)] += it["L"]
        for (lab, zt), L in wide.items():
            special.append(dict(key=key, kind="宽风管", what="%s，宽度大于 1.2 m，长约 %.0f m（%s）" % (lab, L, zt),
                                why="GB 50084-2017 第 7.2.3 条", fix="在吊顶上方，不挡吊顶下的喷头；吊顶内要设喷头时，风管下方也要设" if zt == "吊顶区" else
                                ("风管下方增设喷头；行车运行范围内增设的喷头最低点不低于 %d，放不下就把风管改窄或挪出运行范围" % sp["over"][0] if zt == "行车上方" else "风管下方增设喷头")))
        for nm, (h, _r) in list(sp["ceil"].items())[:1]:
            special.append(dict(key=key, kind="吊顶内喷头", what="吊顶上方净空约 %d（板底到吊顶底），大于 800" % (sp["slab"] - h), why="GB 50084-2017 第 7.1.11 条",
                                fix="吊顶内要设喷头；同时满足三条可以不设：配电线路穿不燃套管或用封闭式金属槽盒、风管保温用不燃或难燃材料、没有其他可燃物"))
        water = [it for it in its if it["grp"] == "水管"]
        for it in water:
            ln = geo[it["id"]][0]
            near = [bid for bid, bx, by in sp["boxes"] if ln.distance(Point(bx, by)) < 0.5]
            if near:
                special.append(dict(key=key, kind="水管和配电箱", what="%s 从配电箱 %s 上方或旁边 0.5 m 内过" % (it["label"], "、".join(near)), why="GB 50015-2019 第 3.6.2 条第 2 款",
                                    fix="水管挪开，不从配电箱上方过", pts=[(bx, by) for bid, bx, by in sp["boxes"] if bid in near]))
            for nm, rects in sp["wet"]:
                L = sum(ln.intersection(box(*q)).length for q in rects)
                if L > 0.2:
                    special.append(dict(key=key, kind="水管进电房、电池仓", what="%s 穿过「%s」约 %.1f m" % (it["label"], nm, L),
                                        why="GB 50015-2019 第 3.6.2 条第 1 款、第 3.6.3 条、第 4.4.1 条第 3 款", fix="改走房间外面"))
        eq = defaultdict(lambda: [0.0, set(), set()])
        for it in water:
            ln = geo[it["id"]][0]
            for nm, q in sp["equip"]:
                L = ln.intersection(box(*q)).length
                if L > 0.3:
                    g = eq[it["kind"]]
                    g[0] += L
                    g[1].add(nm)
                    g[2].add(it["id"])
        for kind, (L, nms, ids) in eq.items():
            special.append(dict(key=key, kind="水管在设备上方", what="%s %d 根从设备上方过，共约 %.0f m（%s）" % (kind, len(ids), L, "、".join(sorted(nms))[:46]),
                                why="GB 50015-2019 第 3.6.2 条第 2 款", fix="走通道上方或沿墙柱；躲不开的不在设备正上方设接头，加接水盘"))
        ug = defaultdict(list)
        for ux, uy, uno in sp["units"]:
            pt = Point(ux, uy)
            hits = [it for it in its if it["grp"] in ("风管", "桥架") and geo[it["id"]][0].distance(pt) < UNIT_W / 2.0 + it["w"] / 2.0]
            if hits:
                ug["、".join(sorted(set(h["kind"] for h in hits)))].append((uno, ux, uy))
        for kinds, us in ug.items():
            special.append(dict(key=key, kind="室内机和管线重叠", what="室内机 %s 共 %d 台和%s平面重叠" % ("、".join(u[0] for u in us), len(us), kinds),
                                why="天花机上方和四周要留检修空间", fix="管线从机子旁边绕开，或挪机位；叠着走的只能放在梁窝里，要核高度", pts=[(u[1], u[2]) for u in us]))
        if sp["rails"]:
            rl = [LineString(r) for r in sp["rails"] if len(r) >= 2]
            from ceiling_layout import loop_allowance
            loop = loop_allowance(key)
            if not loop.is_empty:
                from shapely.ops import unary_union
                extra = loop.difference(unary_union(rl).buffer(0.001))
                rl.extend(getattr(extra, "geoms", [extra]))
            rg = defaultdict(lambda: [0.0, 0])
            for it in its:
                g_ = geo[it["id"]][1]
                for r in rl:
                    ov_ = r.intersection(g_.buffer(0.35))
                    if ov_.length > 3.0:
                        rg[it["kind"]][0] += ov_.length
                    elif ov_.length > 0:
                        rg[it["kind"]][1] += 1
            for kind, (L, n) in rg.items():
                if L > 0:
                    special.append(dict(key=key, kind="和空中输送轨道重合", what="%s 和空中输送轨道画在同一条线上约 %.0f m%s" % (kind, L, "，另有交叉 %d 处" % n if n else ""),
                                        why="轨顶按≤3000 预留，吊点待复核", fix="改走轨侧，跨越处底≥3050，距吊杆≥150"))
            ncross = sum(v[1] for v in rg.values())
            if ncross:
                special.append(dict(key=key, kind="和空中输送轨道交叉", what="各类管线和空中输送轨道交叉共 %d 处" % ncross, why="轨顶按≤3000 预留，吊点待复核",
                                    fix="跨越处底≥3050，距吊杆≥150，超高段分流绕梁"))
        if key == "26栋1F" and sp.get("over"):
            special.append(dict(key=key, kind="行车和管线", what="洁净区不吊顶：行车主梁顶 %d，最低梁底 %d，只差 %d" % (D["crane"]["top"], sp["b_low"], sp["b_low"] - D["crane"]["top"]), why="行车运行范围见平面图点划线框",
                                fix="行车运行范围内，管线、喷头、灯具、风口、探测器的最低点都不低于 %d；过不了深梁的顺着梁窝走，或改走运行范围以外" % sp["over"][0]))
        elif key == "26栋1F":
            zh26 = list(sp["ceil"].values())[0][0]
            special.append(dict(key=key, kind="行车和吊顶", what="行车主梁顶 %d，洁净吊顶底 %d，只差 %d" % (D["crane"]["top"], zh26, zh26 - D["crane"]["top"]), why="行车运行范围见平面图点划线框",
                                fix="行车运行范围内吊顶下不能有往下突出的东西：喷头用隐蔽型（吊顶型），灯具、风口、探测器嵌入式或移到行车范围外"))
        res[key] = dict(single=singles, cross=cross, special=special, n=len(its), cnt=dict((s, sum(1 for q in cross if q["cls"] == s)) for s in ("A", "B", "C", "P", "")))
    return res


def groups(D):
    """交叉碰撞按 楼层 + 等级 + 上下两种管线 + 区域 归并，编号；每个点记上组号 q['g']"""
    out = OrderedDict()
    for key in ORDER:
        sp = D["space"][key]
        for q in D["res"][key]["cross"]:
            if not q["cls"]:
                continue
            k = (key, q["cls"], q["sub"], gname(q["a"]), gname(q["b"]), q["zt"], q["zh"])
            g = out.setdefault(k, dict(key=key, cls=q["cls"], sub=q["sub"], a=gname(q["a"]), b=gname(q["b"]), zt=q["zt"], zh=q["zh"], pts=[], R=0, lack=0, plen=0.0, lo=q["lo"],
                                       s=(sp["b_low"] - q["lo"], sp["b_high"] - q["lo"], sp["slab"] - q["lo"]), sys=set(), tray="桥架" in (q["a"]["grp"], q["b"]["grp"])))
            g["pts"].append((q["x"], q["y"]))
            g["R"], g["lack"] = max(g["R"], q["R"]), max(g["lack"], q["lack"])
            g["plen"] += q["plen"] if q["cls"] == "P" else 0.0
            for it in (q["a"], q["b"]):
                if it["d"] == "暖" and it["grp"] == "风管":
                    g["sys"].add(it["sys"])
            q["_g"] = k
    order = {"A": 0, "B": 1, "C": 2, "P": 3}
    gs = sorted(out.items(), key=lambda t: (ORDER.index(t[1]["key"]), order[t[1]["cls"]], -t[1]["R"]))
    idx = {}
    for i, (k, g) in enumerate(gs):
        g["no"] = i + 1
        idx[k] = i + 1
        sp = D["space"][g["key"]]
        who = "%s在上、%s在下" % (g["a"].replace("（上一层的）", ""), g["b"].replace("（上一层的）", ""))
        tight = "，临界" if g["lack"] <= 30 else ""
        if g["cls"] == "A":
            how = "降低管线下限"
            if g["zt"] == "吊顶区":
                n50 = int(math.ceil(g["lack"] / 50.0)) * 50
                how = ("交叉处风管改扁（高度减 %d 以上）或桥架改走洁净区外；吊顶被行车卡住不能降" % n50) if g["key"] == "26栋1F" else "风管改扁（高度减 %d 以上）或吊顶再降 %d" % (n50, n50)
            elif g["zt"] == "行车上方":
                n50 = int(math.ceil(g["lack"] / 50.0)) * 50
                how = "交叉处风管改扁（高度减 %d 以上），或其中一种改走行车运行范围以外；下限由行车定，不能降" % n50
            g["fix"] = "梁窝里也叠不下（缺 %d%s）：改走向避开；改不了的，%s" % (g["lack"], tight, how)
        elif g["cls"] == "B":
            g["fix"] = "只能在梁窝里交叉，交叉点离开所有的梁（浅梁下缺 %d%s）；%s" % (g["lack"], tight, who)
        elif g["cls"] == "C":
            g["fix"] = "交叉点离开深梁（梁底 %d 的，深梁下缺 %d%s），浅梁下和梁窝里都可以；%s" % (sp["b_low"], g["lack"], tight, who)
        elif g["sub"] == "重叠":
            g["fix"] = "两条线画在同一位置共约 %.0f m：左右错开%s" % (g["plen"], "，桥架和管道平行净距不小于 400" if g["tray"] and "风管" not in g["a"] + g["b"] else "，各留安装和检修的位置")
        else:
            g["fix"] = "平行走了约 %.0f m，净距不到 400：拉开到 400 以上" % g["plen"]
    for key in ORDER:
        for q in D["res"][key]["cross"]:
            if "_g" in q:
                q["g"] = idx[q.pop("_g")]
    return [g for _k, g in gs]


def scheme(D, key):
    """各区域的空间和各类管线能从哪里过 → [dict(zt, zh, lo, s=(深梁下, 浅梁下, 梁窝), svc=OrderedDict(类别 → (规格, R, 等级)), need=…, elev=…)]"""
    sp = D["space"][key]
    its = D["items"].get(key, [])
    zones = OrderedDict()
    for it in its:
        for a, b in zip(it["pts"], it["pts"][1:]):
            lo, zt, zh = zone_of(sp, (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
            zones.setdefault((zt, zh), dict(zt=zt, zh=zh, lo=lo, items=[]))["items"].append(it)
    out = []
    for (zt, zh), z in sorted(zones.items(), key=lambda t: (t[0][0] != "不吊顶区", t[0][0])):
        lo = z["lo"]
        svc = OrderedDict()
        for nm, test in (("喷淋干管", lambda i: i["kind"] == "喷淋干管"), ("喷淋配水管", lambda i: i["kind"] == "喷淋配水管"), ("风管", lambda i: i["grp"] == "风管"),
                         ("桥架", lambda i: i["grp"] == "桥架"), ("冷媒、给水", lambda i: i["grp"] == "冷媒" or i["kind"] == "给水管"), ("排水横支管", lambda i: i["rank"] == RANK["排水"])):
            cand = [i for i in z["items"] if test(i)]
            if cand:
                big = max(cand, key=lambda i: i["ct"] + i["hb"])
                svc[nm] = dict(h=big["h"], R=big["ct"] + big["hb"], cls=cls_of(big["ct"] + big["hb"], sp, lo)[0], label=big["label"])
        Rs = max([v["R"] for v in svc.values()] or [0])
        Rx = max([q["R"] for q in D["res"][key]["cross"] if (q["zt"], q["zh"]) == (zt, zh) and q["sub"] != "净距"] or [0])
        e = dict(zt=zt, zh=zh, lo=lo, s=(sp["b_low"] - lo, sp["b_high"] - lo, sp["slab"] - lo), svc=svc, Rs=Rs, Rx=Rx)
        if zt == "行车上方":
            pass                                                     # 下限由行车定，深梁下只有几十毫米：既没有「吊顶降到多少」，也给不出梁下的建议标高，管线只能走梁窝
        elif zt == "吊顶区":
            f50 = lambda v: int(math.floor(v / 50.0)) * 50
            e["need"] = dict(single_deep=f50(sp["b_low"] - Rs - sp["cgap"]), cross_shal=f50(sp["b_high"] - Rx - sp["cgap"]) if Rx else None,
                             cross_deep=f50(sp["b_low"] - Rx - sp["cgap"]) if Rx else None)
        else:
            body = (svc["桥架"]["h"] + SPEC["桥架"]["add"]) if "桥架" in svc else 140
            duct_bot = sp["b_low"] - SPEC["风管"]["ct"] - (svc["风管"]["h"] + SPEC["风管"]["add"]) if "风管" in svc else None
            tray_bot = max(lo, min(sp["b_low"] - 300 - body, (duct_bot - 300 - body) if duct_bot else 99999))
            tray_bot = int(math.floor(tray_bot / 50.0)) * 50
            e["elev"] = dict(spr=sp["b_low"] - 150, duct_bot=duct_bot, tray_bot=tray_bot, tray_top=tray_bot + body, small_top=sp["b_low"] - 50,
                             cross_ok=(duct_bot is None) or (duct_bot - (tray_bot + body) >= 300), low=min([v for v in (duct_bot, tray_bot) if v is not None]))
        out.append(e)
    return out


def floor_notes(D, key):
    """每层的小结（平面图的专项说明，印在说明页）"""
    r, sp = D["res"][key], D["space"][key]
    c = r["cnt"]
    out = ["管线 %d 段，交叉和重叠 %d 处：A %d、B %d、C %d、P %d，其余 %d 处不用处理。" % (r["n"], sum(c.values()), c["A"], c["B"], c["C"], c["P"], c[""])]
    for z in D["scheme"][key]:
        t = "%s：可用高度 深梁下 %d、浅梁下 %d、梁窝 %d。" % (ztxt(key, z["zt"], z["zh"]), z["s"][0], z["s"][1], z["s"][2])
        bad = ["%s（要 %d）" % (k, v["R"]) for k, v in z["svc"].items() if v["cls"]]
        if bad:
            t += "从深梁下过不去的：%s。" % "、".join(bad)
        if "need" in z and key != "26栋1F":
            t += "吊顶底降到 %d 以下，单根管线都能从深梁下过。" % z["need"]["single_deep"]
        out.append(t)
    return out


_D = None


def get_design():
    global _D
    if _D is None:
        p = os.environ.get("RT_MEP_CACHE")
        if p and os.path.exists(p):
            _D = pickle.load(open(p, "rb"))
        else:
            _D = collect()
            _D["res"] = analyse(_D)
            _D["groups"] = groups(_D)
            _D["scheme"] = OrderedDict((key, scheme(_D, key)) for key in ORDER)
    return _D


MARK = {"": "√", "C": "深梁下×", "B": "只梁窝", "A": "放不下"}


def check():
    D = get_design()
    for key in ORDER:
        r, sp = D["res"][key], D["space"][key]
        by = defaultdict(int)
        for it in D["items"].get(key, []):
            by[it["kind"]] += 1
        say("== %s：管线 %d 段 %s" % (key, r["n"], dict(by)))
        say("   深梁（%s）底 %d，浅梁底 %d，板底约 %d；吊顶 %s" % (sp["deep"], sp["b_low"], sp["b_high"], sp["slab"], {k: v[0] for k, v in sp["ceil"].items()} or "无"))
        for z in D["scheme"][key]:
            say("   %s：下限 %d，可用 深梁下 %d / 浅梁下 %d / 梁窝 %d；%s" % (ztxt(key, z["zt"], z["zh"]), z["lo"], z["s"][0], z["s"][1], z["s"][2],
                                                               "；".join("%s 占 %d %s" % (k, v["R"], MARK[v["cls"]]) for k, v in z["svc"].items())))
            if "need" in z:
                say("      吊顶最高：单根都从深梁下过 %s；交叉都在浅梁下 %s；交叉都在深梁下 %s" % (z["need"]["single_deep"], z["need"]["cross_shal"], z["need"]["cross_deep"]))
            elif "elev" in z:
                say("      建议标高：", z["elev"])
        say("   交叉：", r["cnt"])
        for q in r["single"]:
            say("   单根 %s %s %s：占 %d 缺 %d，东西向 %.0f m、南北向 %.0f m（%d 段）" % (q["cls"], ztxt(key, q["zt"], q["zh"]), q["name"], q["R"], q["lack"], q["EW"], q["NS"], q["n"]))
        for s in r["special"]:
            say("   专项 [%s] %s → %s" % (s["kind"], s["what"], s["fix"][:40]))
    say("\n---- 归并后的交叉碰撞 %d 组" % len(D["groups"]))
    for g in D["groups"]:
        say("  %-3d %s %s %s × %s  %s  %d 处  要 %d / 可用 %s → %s" % (g["no"], g["key"], g["cls"], g["a"], g["b"], g["zt"], len(g["pts"]), g["R"], g["s"], g["fix"][:60]))


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        import mep_sheets
        mep_sheets.main()
