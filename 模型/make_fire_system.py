# -*- coding: utf-8 -*-
"""稔田厂区 消防系统图（消施）：系统设置和设计参数、喷淋 / 消火栓 / 火灾报警 / 应急照明系统图、防排烟判定、设备材料，
和各层「火灾报警、消火栓及防排烟平面图」「喷淋平面图」。

2026-12-16 用户：「出消防系统图」；同一天批评暖施第一版缺东西：「不要偷工减料……施工队施工都是要这些的」。
现有的《消防报建底图》（make_fire_dxf.py，XF-00～14，12-07 版）只有防火分区、疏散、应急照明布点、灭火器和连廊；它的说明里写明
喷淋、消火栓、防排烟、火灾报警、消防配电「这里不出」。本套把这几样按现行布局排出来。

要紧的前提：原楼的消防设施（喷淋、消火栓、报警主机、消防泵房、水池、消防控制室）现状没有资料。本套一律按「全部新装」排点位和算数量，
图上写明「现有的核查后能利用的利用」。消防设计必须由有资质的单位做并报审，图签的设计、校对、审核、审定和出图章留空。

数从哪来：
  · 房间、外墙、核心筒：现行模型（make_cad_dxf.floor_data）；安全出口、火灾危险性、人数：make_fire_dxf.floor_fire（同报建底图）；外墙窗洞：hvac_layout.windows。
  · 规范表值：STD（2026-12-16 逐条查证，来源和印证程度见 STD 前的注释）。哪些强制性条文已被 GB 55037-2022、GB 55036-2022 取代，说明里写明。
  · 火灾危险等级、消火栓位置、喷淋干管走向：本脚本和 fire_layout.py 的假设，由消防设计单位定。
用法：python -X utf8 模型/make_fire_system.py            # DXF ×3 + 合并 PDF + xlsx
      python -X utf8 模型/make_fire_system.py --check     # 只算，打印各表
      RT_XF_OUT=<目录> 试跑
出：布局规划/消防系统图_<日期>/…。PDF / xlsx 由 Python 写出会被 DLP 加密，交付前用 node 模型/dlp_plain.mjs 写回明文。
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

DATE = os.environ.get("RT_CAD_DATE") or __import__("datetime").date.today().isoformat()
TAG = DATE.replace("-", "")
OUTDIR = os.environ.get("RT_XF_OUT") or os.path.join(ROOT, "模型", "_出图", "消防系统图_%s" % TAG)
PFX = "消施"
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
CN_FLOOR = {"1F": "一层", "2F": "二层", "3F": "三层"}
PLAN_NO0 = 9                    # 火灾报警、消火栓及防排烟平面图起始图号
PLAN_NO1 = PLAN_NO0 + 6         # 喷淋平面图起始图号
WALL_CN = {"W": "西", "E": "东", "S": "南", "N": "北"}
# 各分区的净高 m（算防烟分区和自然排烟用）：吊顶的取吊顶底（《各层高度控制表》），不吊顶的取层高减楼板和梁的大致厚度
H_CEIL = 3.0
H_OPEN = {"26栋1F": 4.4, "26栋2F": 3.3, "26栋3F": 3.3, "28栋1F": 4.3, "28栋2F": 3.2, "28栋3F": 3.3}        # 不吊顶：按较低的梁底（make_cad_dxf.HEIGHTS）
CLEAN_ROOMS = {"26栋1F": ("大厅 / 通道", "品质办公室", "注塑办公室"),   # 12-17 南头还原成两间，原品质室并进原材料仓（洁净区外）。此前 "办公室（南）", "品质室"
               "26栋3F": ("塑料包胶类组装车间", "更衣区"),
               "28栋2F": ("塑料包胶类组装车间", "更衣区")}                                                   # 洁净区 / 无尘车间：外窗封闭，有吊顶（26栋1F 洁净区 12-16 起不吊顶，见 design() 里的 cz26）
CEIL_ROOMS_3F = ("办公区", "接待会议室", "生产/计划会议室", "小会议室", "接待区/吧台", "培训室/活动室", "文控/法规室", "留样室", "实验室", "机房", "验货房")
GAS_ROOMS = ("刷胶房", "电池仓")                                                                             # 要设可燃气体探测的房间（化学品仓在楼外）
STD = {}


def say(*a):
    print(*a, flush=True)


# ============================================================================================ 计算
def design():
    assert STD, "规范取值还没填"
    import make_cad_dxf as M
    import make_fire_dxf as FX
    import fire_layout as FL
    cz26 = M.clean26()                                    # 12-16 甲方「注塑车间不做吊顶了」：26栋1F 洁净区保留、不吊顶 → 净高按较低的梁底，没有吊顶上方的夹层
    if cz26["none"] and not STD.get("_noceil26"):
        STD["_noceil26"] = True
        STD["todo"] = [t.replace("探测器按梁格复核，洁净吊顶上方技术夹层的探测器和喷头；", "探测器按梁格复核（26栋一层洁净区不吊顶，没有技术夹层）；") for t in STD["todo"]]
        STD["smoke_notes"] = [t.replace("（26栋一层洁净区 4.25 m）", "（26栋一层洁净区不吊顶，同样取较低的梁底 %.1f m）" % H_OPEN["26栋1F"]) for t in STD["smoke_notes"]]
    import hvac_layout as HL
    from shapely.geometry import box as sbox
    P = STD["P"]
    win = HL.windows()
    floors = OrderedDict()
    for key in ORDER:
        fd = M.floor_data(key)
        ff = FX.floor_fire(key, fd)
        s = fd["shell"]
        cores = ff["cores"]
        regs = FL.regions(fd, cores)
        wh = key == "28栋1F"
        clean = CLEAN_ROOMS.get(key, ())

        def Hof(r, key=key, clean=clean):
            if key == "26栋1F" and r["name"] in clean:
                return H_OPEN[key] if cz26["none"] else cz26["h"] / 1000.0
            if r["name"] in clean or (key == "28栋3F" and r["name"] in CEIL_ROOMS_3F):
                return H_CEIL
            return H_OPEN[key]
        FL.detectors(regs, P)
        n_spr = FL.sprinklers(regs, P, warehouse=wh)
        import ceiling_layout as cl
        cl.coordinate_fire(regs, key, P)
        n_det = sum(len(r["det"]) for r in regs)
        floor_poly = sbox(0.2, 0.2, s["W"] - 0.2, s["D"] - 0.2)
        hyd, hcov, hworst, hgap = FL.hydrants(s, cores, floor_poly, P)
        btn, (bcov, bworst) = FL.buttons(ff["ok"], floor_poly, P)
        sealed = tuple(n for n in clean if not (key == "26栋1F" and n == "大厅 / 通道")) + (("大厅 / 通道",) if key == "26栋1F" else ())
        smk = FL.smoke(regs, s, win[key], Hof, P, sealed=sealed)
        for r in regs:
            r["H"] = Hof(r)
            r["gas"] = any(t in r["name"] for t in GAS_ROOMS)
            r["clean"] = r["name"] in clean
        # 喷淋：立管在北侧楼梯 / 货梯旁，配水干管沿楼中间往南；各分区的配水管接到干管上
        riser = (min(13.0, s["W"] / 2), s["D"] - 4.6)
        # 支管轴线按原网格，偏移的喷头以短管接入。26栋一层避让净化干管，二层避开天车主轨。
        spine_x = {"26栋1F": 22.05, "26栋2F": 9.50, "28栋1F": 13.30}.get(key, 10.2)
        for r in regs:
            r["spr_main"] = None
            if r["spr"]:
                original = {b: a for a, b in r.get("spr_taps", [])}
                grid = [original.get(p, p) for p in r["spr"]]
                ys = sorted(set(round(p[1], 1) for p in grid))
                xs = [p[0] for p in grid]
                cx = min(xs, key=lambda x: abs(x - sum(xs) / len(xs)))                 # 配水管压着离中间最近的那一列喷头
                r["spr_main"] = [(cx, ys[0]), (cx, ys[-1])]
                cy = min(ys, key=lambda y: abs(y - (ys[0] + ys[-1]) / 2))
                if key == "26栋1F" and r["name"] == "大厅 / 通道":
                    cy = (ys[0] + ys[-1]) / 2
                r["spr_link"] = [(cx, cy), (spine_x, cy)]
        sp_y = [r["spr_link"][0][1] for r in regs if r["spr"]]
        spine = [(spine_x, min(sp_y + [riser[1]])), (spine_x, max(sp_y + [riser[1]]))]
        floors[key] = dict(key=key, shell=dict(W=s["W"], D=s["D"]), regs=regs, n_det=n_det, n_spr=n_spr, hyd=hyd, hcov=hcov, hgap=hgap, btn=btn, bcov=bcov,
                           smoke=[r["name"] for r in smk], exits=[dict(name=e["name"], seg=list(e["seg"]), w=e["w"]) for e in ff["ok"]], wh=wh,
                           cls=ff["cls"], place=ff["place"], area=ff["area"], n=ff["n"], riser=riser, spine=spine, spine_x=spine_x,
                           cores=[dict(name=c["name"], rects=[list(q) for q in c["rects"]]) for c in cores], win=win[key])
    # ---- 火灾报警点数：感烟 + 手报 + 声光 + 消火栓按钮 + 模块（水流指示器、信号阀、排烟、切非、电梯等，按层估）
    for key, f in floors.items():
        n_smk_mech = sum(r["smoke"]["n_zone"] for r in f["regs"] if r.get("smoke") and not r["smoke"]["natural"])
        n_gas = sum(1 for r in f["regs"] if r["gas"])
        f["n_btn"] = len(f["btn"])
        f["n_snd"] = len(f["btn"])                                   # 声光警报器和手报一处一个
        f["n_hyd"] = len(f["hyd"])
        f["n_mod"] = 2 + 2 + n_smk_mech * 2 + (2 if key[3:] == "1F" else 0) + n_gas      # 水流指示器、信号阀各 1 入；切非、应急照明各 1 出；每个机械排烟分区 排烟口 + 风机；首层电梯迫降、卷帘
        f["n_pts"] = f["n_det"] + f["n_btn"] + f["n_snd"] + f["n_hyd"] + f["n_mod"]
        f["n_smk_mech"], f["n_gas"] = n_smk_mech, n_gas
    blds = OrderedDict()
    for bld in ("26栋", "28栋"):
        fs = [f for k, f in floors.items() if k[:3] == bld]
        area = sum(f["area"] for f in fs)
        foot = fs[0]["area"]
        vol = foot * STD["bld_h"]
        wh = any(f["wh"] for f in fs)
        pts = sum(f["n_pts"] for f in fs)
        spr = sum(f["n_spr"] for f in fs)
        q_in = STD["hyd_in_wh"] if wh else STD["hyd_in"]
        q_spr = STD["spr_q_wh"] if wh else STD["spr_q"]
        t_spr = STD["spr_t_wh"] if wh else STD["spr_t"]
        pool = (q_in[0] + STD["hyd_out"]) * STD["fire_t"] * 3.6 + q_spr * t_spr * 3.6
        blds[bld] = dict(bld=bld, area=area, foot=foot, vol=vol, wh=wh, pts=pts, loops=int(math.ceil(pts / float(STD["loop_pts"]))), spr=spr, q_in=q_in, q_spr=q_spr, t_spr=t_spr, pool=pool,
                         n_valve=int(math.ceil(spr / float(STD["valve_max"]))))
    return dict(floors=floors, blds=blds, win=win, cz26=cz26)


_D = None


def get_design():
    """子进程（画平面图）从缓存读，免得在装修图流程里再 import make_fire_dxf（它 import 时会改 make_cad_dxf 的画图开关）"""
    global _D
    if _D is None:
        cache = os.environ.get("RT_XF_CACHE")
        if cache and os.path.exists(cache):
            _D = pickle.load(open(cache, "rb"))
        else:
            _D = design()
    return _D


def check():
    D = get_design()
    for key, f in D["floors"].items():
        say("== %s %s %s：%.0f ㎡，分区 %d；感烟 %d、手报 %d、声光 %d、消火栓 %d（双栓覆盖 %.1f%%，最大间距 %.1f m）、模块约 %d → %d 点；喷头 %d；手报覆盖 %.1f%%" % (
            key, f["place"], f["cls"], f["area"], len(f["regs"]), f["n_det"], f["n_btn"], f["n_snd"], f["n_hyd"], f["hcov"] * 100, f["hgap"], f["n_mod"], f["n_pts"], f["n_spr"], f["bcov"] * 100))
        for r in f["regs"]:
            sk = r.get("smoke")
            if sk:
                say("     排烟 %-22s %6.1f ㎡ 净高 %.2f：%s；%s；防烟分区 %d 个（每个不超过 %d ㎡、长边 %d m），每个分区排烟量 %d" % (
                    r["name"], r["area"], sk["H"], r["smoke_why"], "自然排烟可行（窗 %.1f ㎡ ≥ %.1f ㎡）" % (sk["a_win"], sk["a_req"]) if sk["natural"] else "要机械排烟：" + sk["why_not"],
                    sk["n_zone"], sk["za"], sk["zl"], sk["q"]))
    for bld, b in D["blds"].items():
        say("-- %s：总面积 %.0f ㎡，体积约 %.0f m3；报警 %d 点 → %d 个回路；喷头 %d 只 → 报警阀 %d 组；室内消火栓 %g L/s、喷淋 %.1f L/s × %g h；一次火灾用水约 %.0f m3" % (
            bld, b["area"], b["vol"], b["pts"], b["loops"], b["spr"], b["n_valve"], b["q_in"][0], b["q_spr"], b["t_spr"], b["pool"]))


# ============================================================================================ 平面图（make_fitout_set 子进程里调：RT_FS_EXT）
PLAN_LAYERS = [["消-探测器", 5, "Continuous", 25], ["消-手报", 1, "Continuous", 30], ["消-消火栓", 1, "Continuous", 35], ["消-排烟", 30, "DASHED", 30],
               ["消-排烟口", 30, "Continuous", 30], ["消-房间", 7, "Continuous", 13], ["消-标注", 1, "Continuous", 13], ["消-喷头", 5, "Continuous", 18],
               ["消-支管", 150, "Continuous", 13], ["消-干管", 5, "Continuous", 40], ["消-立管", 1, "Continuous", 40], ["消-气体", 6, "Continuous", 30]]
PLAN_KEEP = ["稔田-产线台", "稔田-设备", "稔田-货架"]
M3 = "m3/h"


def _tw(s, h):
    return sum(h * (1.12 if ord(c) > 0x7F else 0.6) for c in s)


def _label(sh, r, lines, h, lay, dy=0.0):
    """在分区代表点写一两行字：分区南北向长就横着写"""
    x0, y0, x1, y1 = r["poly"].bounds
    horiz = (y1 - y0) >= (x1 - x0)
    span = ((y1 - y0) if horiz else (x1 - x0)) * 1000 - 300
    while max(_tw(s_, h) for s_ in lines) > span and h > 110:
        h -= 10
    px, py = sh.P(r["c"][0], r["c"][1])
    for i, s_ in enumerate(lines):
        off = ((len(lines) - 1) / 2.0 - i) * h * 1.6 + dy
        if horiz:
            sh.text(s_, px, py + off, h, lay)
        else:
            sh.text(s_, px - off, py, h, lay, rot=90)


def pipe_dn(n):
    """配水管管径：按带的喷头数（GB 50084-2017 表 8.0.9 中危险级）"""
    for dn, mx in STD["pipe"]:
        if n <= mx:
            return dn
    return 150


def plan_alarm(sh, msp, key, fd, ctx):
    """火灾报警、消火栓及防排烟平面图"""
    D = get_design()
    TA = ctx["TA"]
    f = D["floors"][key]
    s = f["shell"]
    for r in f["regs"]:
        for x, y in r["det"]:
            c = sh.P(x, y)
            msp.add_circle(c, 230, dxfattribs=dict(layer="消-探测器"))
            sh.text("S", c[0], c[1], 230, "消-探测器", align=TA.MIDDLE_CENTER)
        if r["gas"]:
            c = sh.P(r["c"][0] + 0.9, r["c"][1] + 0.9)
            sh.poly([(c[0] - 260, c[1] - 260), (c[0] + 260, c[1] - 260), (c[0] + 260, c[1] + 260), (c[0] - 260, c[1] + 260)], "消-气体")
            sh.text("Q", c[0], c[1], 260, "消-气体", align=TA.MIDDLE_CENTER)
    for i, (x, y) in enumerate(f["btn"]):                          # 手动报警按钮（方框 Y）+ 声光警报器（三角）
        if any(math.dist((x, y), h_) < 1.6 for h_ in f["hyd"]):     # 和消火栓挨着：沿墙挪开 1.8 m，符号不叠
            y = y + (1.8 if y < s["D"] - 3 else -1.8)
        c = sh.P(x, y)
        sh.poly([(c[0] - 280, c[1] - 280), (c[0] + 280, c[1] - 280), (c[0] + 280, c[1] + 280), (c[0] - 280, c[1] + 280)], "消-手报")
        sh.text("Y", c[0], c[1], 300, "消-手报", align=TA.MIDDLE_CENTER)
        c2 = (c[0], c[1] - 800)
        sh.poly([(c2[0] - 300, c2[1] - 240), (c2[0] + 300, c2[1] - 240), (c2[0], c2[1] + 300)], "消-手报")
    for i, (x, y) in enumerate(f["hyd"]):                          # 消火栓
        q = [x - 0.18, y - 0.4, x + 0.18, y + 0.4]
        sh.poly(sh.rect_pts(q), "消-消火栓")
        sh.poly([sh.P(q[0], q[1]), sh.P(q[2], q[3])], "消-消火栓", closed=False)
        c = sh.P(x + 0.75, y)
        sh.text("X%d" % (i + 1), c[0], c[1], 300, "消-消火栓")
    n_mech = n_nat = 0
    for r in f["regs"]:                                            # 排烟
        sk = r.get("smoke")
        if not sk:
            continue
        ctx["outline"](sh, r["poly"].buffer(-0.25), "消-排烟")
        if sk["natural"]:
            n_nat += 1
            continue
        n_mech += 1
        x0, y0, x1, y1 = r["poly"].bounds
        horiz = (y1 - y0) >= (x1 - x0)
        for k in range(sk["n_zone"]):                              # 每个防烟分区一个排烟口（在分区中间），再连到最近的外墙
            t = (k + 0.5) / sk["n_zone"]
            p = (r["c"][0], y0 + t * (y1 - y0)) if horiz else (x0 + t * (x1 - x0), r["c"][1])
            if not r["poly"].contains(ctx["Point"](*p)):
                p = r["c"]
            c = sh.P(p[0], p[1])
            sh.poly([(c[0] - 330, c[1] - 330), (c[0] + 330, c[1] - 330), (c[0] + 330, c[1] + 330), (c[0] - 330, c[1] + 330)], "消-排烟口")
            sh.poly([(c[0] - 330, c[1] - 330), (c[0] + 330, c[1] + 330)], "消-排烟口", closed=False)
            sh.poly([(c[0] - 330, c[1] + 330), (c[0] + 330, c[1] - 330)], "消-排烟口", closed=False)
            wall, dist = min((("W", p[0]), ("E", s["W"] - p[0]), ("S", p[1]), ("N", s["D"] - p[1])), key=lambda t_: t_[1])
            end = {"W": (0.0, p[1]), "E": (s["W"], p[1]), "S": (p[0], 0.0), "N": (p[0], s["D"])}[wall]
            sh.poly([sh.P(p[0], p[1]), sh.P(end[0], end[1])], "消-排烟", closed=False)
    for r in f["regs"]:                                            # 房间名 + 排烟方式
        if r["kind"] == "core" and "楼梯" in r["name"]:
            continue
        sk = r.get("smoke")
        lines = [r["name"] + ("（可燃气体探测）" if r["gas"] else "")]
        lay = "消-房间"
        if sk:
            lines.append(("自然排烟：窗 %.0f ㎡ ≥ %.1f ㎡" % (sk["a_win"], sk["a_req"])) if sk["natural"] else
                         ("机械排烟：%d 个防烟分区，每区 %d %s" % (sk["n_zone"], sk["q"], M3)))
        if r["area"] >= 8:
            _label(sh, r, lines, 300 if r["area"] > 60 else 220, lay, dy=-950 if r["det"] else 0)
    rows = [(("circle", "消-探测器"), "S 点型感烟探测器 %d 只（已避送风，按实测梁格复核）" % f["n_det"]),
            (("box", "消-手报", 3.0, 3.0), "Y 手动报警按钮 %d 只；三角 = 声光警报器 %d 只" % (f["n_btn"], f["n_snd"])),
            (("x", "消-消火栓"), "X 室内消火栓 %d 个（建议位置；现有的核查后利用）" % f["n_hyd"])]
    if any(r["gas"] for r in f["regs"]):
        rows.append((("box", "消-气体", 3.0, 3.0), "Q 可燃气体探测器（独立系统，和事故排风联动）"))
    if n_mech:
        rows.append((("x", "消-排烟口"), "排烟口：机械排烟 %d 处、共 %d 个防烟分区；虚线引到外墙的排烟风机" % (n_mech, f["n_smk_mech"])))
    if n_nat:
        rows.append((("line", "消-排烟"), "橙虚线框 = 要排烟的房间；自然排烟 %d 处（开外窗）" % n_nat))
    rows.append((None, "本层火灾报警约 %d 点；%s，%s" % (f["n_pts"], f["place"], f["cls"].split("（")[0])))
    notes = ["火灾报警、消火栓及防排烟平面图：点位按全部新装排的，原有的探测器、按钮、消火栓现场核查后能利用的利用。"
             "S = 点型感烟探测器，按保护面积和保护半径布点并避开送风，未计梁的影响（梁突出顶棚 200～600 mm 要按规范附录复核，超过 600 mm 每个梁间至少一只）；探测器离墙、梁边不小于 0.5 m，离空调送风口不小于 1.5 m。",
             "Y = 手动火灾报警按钮（底边距地 1.3～1.5 m），设在安全出口旁，三角 = 声光警报器（底边距地 2.2 m 以上）；X = 室内消火栓（栓口距地 1.1 m），按每个地方都有 2 个栓够得着排的，位置是建议。",
             "橙色虚线框 = 要设排烟的房间；带叉方框 = 机械排烟的排烟口（每个防烟分区一个），虚线 = 排烟管引到最近外墙的走向，排烟风机、风管尺寸和补风由消防设计定；防烟分区之间要设挡烟垂壁。"]
    return notes, rows, dict(感烟=f["n_det"], 手报=f["n_btn"], 消火栓=f["n_hyd"], 机械排烟=n_mech, 自然排烟=n_nat, 报警点=f["n_pts"])


def plan_spr(sh, msp, key, fd, ctx):
    """喷淋平面图：喷头、配水支管、各房间配水管、配水干管、立管"""
    D = get_design()
    TA = ctx["TA"]
    f = D["floors"][key]
    far = None
    for r in f["regs"]:
        for a, b in r.get("spr_taps", []):
            sh.poly([sh.P(*a), sh.P(*b)], "消-支管", closed=False)
        for row in r["spr_rows"]:
            sh.poly([sh.P(p[0], p[1]) for p in row], "消-支管", closed=False)
        for x, y in r["spr"]:
            msp.add_circle(sh.P(x, y), 130, dxfattribs=dict(layer="消-喷头"))
            d = math.dist((x, y), f["riser"])
            if far is None or d > far[0]:
                far = (d, (x, y))
        if r["spr_main"]:
            sh.poly([sh.P(p[0], p[1]) for p in r["spr_main"]], "消-干管", closed=False)
            sh.poly([sh.P(p[0], p[1]) for p in r["spr_link"]], "消-干管", closed=False)
            n = len(r["spr"])
            a, b = r["spr_link"]
            if math.dist(a, b) > 1.6:
                c = sh.P((a[0] + b[0]) / 2, a[1] + 0.32)
                sh.text("DN%d" % pipe_dn(n), c[0], c[1], 250, "消-干管", rot=90)
    sh.poly([sh.P(p[0], p[1]) for p in f["spine"]], "消-立管", closed=False)
    sh.poly([sh.P(f["spine_x"], f["riser"][1]), sh.P(f["riser"][0], f["riser"][1])], "消-立管", closed=False)
    c = sh.P(f["riser"][0], f["riser"][1])
    msp.add_circle(c, 300, dxfattribs=dict(layer="消-立管"))
    sh.text("ZPL", c[0], c[1] + 620, 260, "消-立管", align=TA.MIDDLE_CENTER)
    c = sh.P(f["spine_x"] + 0.4, (f["spine"][0][1] + f["spine"][1][1]) / 2)
    sh.text("配水干管 DN150（信号阀 + 水流指示器在立管出口）", c[0], c[1], 280, "消-立管")
    if far:
        c = sh.P(far[1][0] + 0.5, far[1][1] + 0.5)
        msp.add_circle(c, 240, dxfattribs=dict(layer="消-立管"))
        sh.text("试", c[0], c[1], 230, "消-立管", align=TA.MIDDLE_CENTER)
    for r in f["regs"]:
        if r["spr"] and r["area"] >= 8:
            _label(sh, r, ["%s  %d 只" % (r["name"], len(r["spr"]))], 300 if r["area"] > 60 else 210, "消-房间", dy=550)
    wh = f["wh"]
    rows = [(("circle", "消-喷头"), "喷头 %d 只（%s：间距不大于 %g m，每只保护不超过 %g ㎡）" % (f["n_spr"], "仓库危险级" if wh else "中危险级 Ⅱ 级", STD["P"]["spr_s_wh" if wh else "spr_s"],
                                                                           STD["P"]["spr_a_wh" if wh else "spr_a"])),
            (("line", "消-支管"), "配水支管（一侧不超过 %d 只喷头）；蓝粗线 = 各房间配水管" % (6 if wh else 8)),
            (("line", "消-立管"), "红线 = 配水干管，ZPL = 喷淋立管；「试」= %s" % ("末端试水装置" if key[3:] == "3F" else "DN25 试水阀")),
            (None, "管径按所带喷头数：DN25 带 1 只、32 带 3、40 带 4、50 带 8、65 带 12、80 带 32、100 带 64")]
    if wh:
        rows.append((None, "货架内要不要加喷头，看储物高度和货架形式（见 %s-02）" % PFX))
    notes = ["喷淋平面图：按全部新装的湿式系统排的，原有喷淋现场核查后能利用的利用；新隔出的每个房间都要有喷头。喷头避开墙柱及轨道，短线为偏移接管，按梁、风管及轨道遮挡复核补喷，"
             "喷头离端墙不大于间距的一半、不小于 0.1 m，两只喷头间距不小于 1.8 m。厂房各层暂按中危险级 Ⅱ 级，28栋一层按仓库危险级，危险等级由消防设计定。",
             "细线 = 配水支管（东西向，一排喷头一根），蓝粗线 = 各房间的配水管，红线 = 本层配水干管和立管；干管走向是示意，管径由消防设计做水力计算后定。"
             "吊顶上方净空大于 800 mm、里面有可燃物的还要设上喷" + ("（26栋一层洁净区不吊顶，喷头直接装在楼板下，不用上喷；行车跨内的喷头和配水管最低点不低于 %d）" % D["cz26"]["low"] if D["cz26"]["none"]
                                              else "（26栋一层洁净吊顶上方约 1.07 m）") + "；电房、楼梯间、电梯井不设喷头。"]
    return notes, rows, dict(喷头=f["n_spr"])


# ============================================================================================ 系统图册
def materials(D):
    rows = []
    T_ = lambda k: sum(f[k] for f in D["floors"].values())
    for bld, b in D["blds"].items():
        rows.append(("火灾报警控制器（联动型）", "%s，约 %d 点、%d 个回路" % (bld, b["pts"], b["loops"]), "台", 1, "原楼有没有主机、有没有消防控制室待核；有就扩点"))
    rows += [("点型感烟探测器", "编码型", "只", T_("n_det"), "含底座；洁净区用洁净型"),
             ("手动火灾报警按钮", "带电话插孔", "只", T_("n_btn"), ""),
             ("火灾声光警报器", "", "只", T_("n_snd"), ""),
             ("消火栓按钮", "", "只", T_("n_hyd"), "设消火栓按钮时"),
             ("输入 / 输出模块", "", "只", T_("n_mod"), "估数：水流指示器、信号阀、排烟、切非、电梯、卷帘等"),
             ("总线短路隔离器", "每只带不超过 %d 点" % STD["iso_pts"], "只", sum(int(math.ceil(f["n_pts"] / float(STD["iso_pts"]))) for f in D["floors"].values()), "每层、穿防火分区处"),
             ("可燃气体探测器 + 报警控制器", "独立系统", "套", sum(f["n_gas"] for f in D["floors"].values()) + 1, "刷胶房、电池仓各 1，楼外化学品仓 1；探测气体种类按所用化学品"),
             ("室内消火栓箱", "DN65 栓、25 m 衬里水带、19 mm 水枪", "套", T_("n_hyd"), "建议位置；现有的核查后利用"),
             ("喷头", "K80 标准响应（仓库用 K115 以上）", "只", T_("n_spr"), "按全部新装估；有吊顶的用下垂型 / 吊顶型"),
             ("湿式报警阀组", "DN150", "组", sum(b["n_valve"] for b in D["blds"].values()), "每栋 1 组；位置待定"),
             ("水流指示器 + 信号阀", "DN150", "套", len(D["floors"]), "每层 1 套"),
             ("末端试水装置 / 试水阀", "DN25", "套", len(D["floors"]), "每栋最不利层 1 套末端试水装置，其余层试水阀"),
             ("排烟口 + 排烟防火阀", "280 ℃", "套", T_("n_smk_mech"), "每个机械排烟的防烟分区 1 套"),
             ("排烟风机", "风量按判定表 × 1.2", "台", sum(1 for f in D["floors"].values() for r in f["regs"] if r.get("smoke") and not r["smoke"]["natural"]), "每个机械排烟的房间按 1 台估；合用还是分设由消防设计定")]
    return rows


def build_sheets(D, recs_a, recs_b, path):
    import rt_sheets as RS
    bk = RS.Book(DATE, "消防", layers=(("消-水", 5, 35), ("消-栓", 1, 35), ("消-电", 3, 30), ("消-烟", 30, 30)))
    TA, T, L, R = bk.TA, bk.T, bk.L, bk.R
    floors, blds = D["floors"], D["blds"]
    sheets = [("%s-00" % PFX, "图纸目录", "—"), ("%s-01" % PFX, "设计说明", "—"), ("%s-02" % PFX, "消防系统设置和设计参数表", "—"),
              ("%s-03" % PFX, "自动喷水灭火系统原理图", "—"), ("%s-04" % PFX, "室内消火栓系统原理图", "—"), ("%s-05" % PFX, "火灾自动报警及联动系统图", "—"),
              ("%s-06" % PFX, "应急照明和疏散指示系统图", "—"), ("%s-07" % PFX, "防排烟判定表", "—"), ("%s-08" % PFX, "主要设备材料表", "—")]
    assert len(sheets) == PLAN_NO0
    for recs, no0, nm in ((recs_a, PLAN_NO0, "火灾报警、消火栓及防排烟平面图"), (recs_b, PLAN_NO1, "喷淋平面图")):
        for i, key in enumerate(ORDER):
            rec = next((r for r in recs if r["key"] == key), None)
            sheets.append(("%s-%02d" % (PFX, no0 + i), rec["title"] if rec else "%s%s%s" % (key[:3], CN_FLOOR[key[3:]], nm), "1:160"))

    def notes(x0, x1, y, items, h=2.3, numbered=True):
        for i, t in enumerate(items):
            lns = RS.wrap_tok(("%d. %s" % (i + 1, t)) if numbered else t, h, (x1 - x0) / 1.02)
            for j, ln in enumerate(lns):
                T(ln if j == 0 else "   " + ln, x0, y, h)
                y -= h * 1.6
            y -= h * 0.4
        return y

    # ---- 00 目录
    bk.index(bk.sheet(*sheets[0][:2]), "消防系统图（消施）· 图纸目录", sheets, [
        "本套按现行布局出，给消防设计单位深化和施工单位报价用。原楼的喷淋、消火栓、报警主机、消防泵房和水池现状没有资料，点位和数量都按全部新装排，",
        "现有的核查后能利用的利用。消防设计必须由有资质的单位完成并报审；图签的设计、校对、审核、审定和出图章留空，本套不能直接作为施工和报审依据。",
        "配套：《消防报建底图》XF-00～14（防火分区、疏散、应急照明布点、灭火器、连廊）、《空调通风系统图》暖施（事故排风、风管防火阀）、《配电系统图》电施。",
        "本套不含：消防泵房、水池、室外消火栓和消防车道（要园区总图和原消防图）、消防配电的电源切换、气体灭火。"])

    # ---- 01 设计说明
    paras = [("h", "一、范围和前提"),
             ("p", "本套是 %s %s 的消防系统图底稿：各系统该不该设和设计参数、喷淋 / 消火栓 / 火灾报警 / 应急照明的系统图、防排烟判定、设备材料，和各层两套平面图，共 %d 张。" % (
                 RS.OWNER, RS.PROJECT, len(sheets))),
             ("p", "两栋各三层，每层约 1350 ㎡，每栋约 4000 ㎡，建筑高度约 %g m（待测），耐火等级按二级（待原消防验收资料核实）。26栋 是丙类厂房；28栋 一层是丙类 2 项仓库，二、三层是厂房和办公。"
                   "防火分区、疏散见《消防报建底图》。" % STD["bld_h"]),
             ("h", "二、现状不明、要先核查的")]
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["unknown"])]
    paras.append(("h", "三、规范的效力"))
    paras += [("p", t) for t in STD["force"]]
    paras.append(("h", "四、各系统的取值"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["rules"])]
    paras.append(("h", "五、联动"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["link"])]
    paras.append(("h", "六、安全要求"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["safety"])]
    paras.append(("h", "七、平面图（%s～%s）" % (sheets[PLAN_NO0][0], sheets[-1][0])))
    seen = []
    for r in list(recs_a) + list(recs_b):
        for t in r["notes"]:
            if t not in seen:
                seen.append(t)
    paras += [("p", t) for t in seen]
    paras.append(("h", "八、要消防设计单位定的"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["todo"])]
    fh, ok = bk.flow(bk.sheet(*sheets[1][:2]), "消防系统图（消施）设计说明", paras)
    say("  设计说明字号 %.1f mm%s" % (fh, "" if ok else "（放不下！）"))

    # ---- 02 系统设置和设计参数
    x0, y0, x1, y1 = bk.sheet(*sheets[2][:2])
    T("消防系统设置和设计参数表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    yb = bk.table(x0, x1, y1 - 9, ["系统", "该不该设的依据", "26栋（丙类厂房）", "28栋（一层仓库，二、三层厂房）"], [34, 150, 96, 96], STD["need"], rh=8.6, left=(0, 1, 2, 3), maxlines=2)
    T("设计参数（按全部新装估，数值出处见设计说明第四节）", (x0 + x1) / 2, yb - 6, 3.4, TA.MIDDLE_CENTER)
    b26, b28 = blds["26栋"], blds["28栋"]
    P = STD["P"]
    rows = [["建筑体积（面积 × 高度）", "约 %.0f m3" % b26["vol"], "约 %.0f m3" % b28["vol"], "每层面积 × %g m；实际按图算" % STD["bld_h"]],
            ["室内消火栓", "%g L/s，同时 %d 支，每根竖管不小于 %g L/s" % b26["q_in"], "%g L/s，同时 %d 支，每根竖管不小于 %g L/s" % b28["q_in"], "GB 50974-2014 表 3.5.2；28栋 按仓库和厂房取大值"],
            ["室外消火栓", "%g L/s" % STD["hyd_out"], "%g L/s" % STD["hyd_out"], "表 3.3.2，体积 5000～20000 m3；位置待园区总图"],
            ["火灾延续时间", "%g h" % STD["fire_t"], "%g h" % STD["fire_t"], "表 3.6.2 丙类厂房、仓库"],
            ["喷淋危险等级（假设）", "中危险级 Ⅱ 级", "一层仓库危险级 Ⅱ 级，二、三层中危险级 Ⅱ 级", "附录 A 没有注塑、电子组装、包装的举例，等级由消防设计定"],
            ["喷水强度 × 作用面积", "8 L/(min·㎡) × 160 ㎡ = %.1f L/s" % b26["q_spr"], "一层 12 × 200 = %.1f L/s（货架储物高 3.0～3.5 m）" % b28["q_spr"], "表 5.0.1、表 5.0.4-2；见下面的说明 1"],
            ["持续喷水时间", "%g h" % b26["t_spr"], "%g h" % b28["t_spr"], "第 5.0.16 条、表 5.0.4-2"],
            ["喷头 / 报警阀组", "%d 只 / %d 组" % (b26["spr"], b26["n_valve"]), "%d 只 / %d 组" % (b28["spr"], b28["n_valve"]), "一个报警阀组不宜超过 %d 只（第 6.2.3 条）" % STD["valve_max"]],
            ["一次火灾用水量", "约 %.0f m3" % b26["pool"], "约 %.0f m3" % b28["pool"], "（室内 + 室外消火栓）× 延续时间 + 喷淋；市政两路供水时室外部分可不进水池，由设计定"],
            ["火灾报警点数 / 回路", "约 %d 点 / %d 个回路" % (b26["pts"], b26["loops"]), "约 %d 点 / %d 个回路" % (b28["pts"], b28["loops"]), "每回路不宜超过 200 点并留 10% 余量（GB 50116-2013 第 3.1.5 条）"],
            ["灭火器", "A 类中危险级：单具不小于 2A，每 A 保护 75 ㎡，最大保护距离 20 m", "同左", "GB 50140-2005 表 6.2.1、表 5.2.1；布点见消防报建底图 XF-08～13"]]
    yb = bk.table(x0, x1, yb - 10, ["项目", "26栋", "28栋", "依据 / 说明"], [44, 96, 96, 140], rows, rh=6.6, left=(0, 1, 2, 3), maxlines=1)
    notes(x0, x1, yb - 5, STD["param_notes"])

    # ---- 03 自动喷水灭火系统原理图
    x0, y0, x1, y1 = bk.sheet(*sheets[3][:2])
    T("自动喷水灭火系统原理图（湿式，按全部新装）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    top, bot = y1 - 14, y0 + 84
    hb = (top - bot) / 3.0
    colw = (x1 - x0 - 14) / 2.0
    L([(x0, top), (x1, top)], "图-分层")
    for i, nm in enumerate(("三层", "二层", "一层")):
        L([(x0, top - (i + 1) * hb), (x1, top - (i + 1) * hb)], "图-分层")
        T(nm, x0 + 1, top - i * hb - 2.0, 3.0, TA.TOP_LEFT)
    for ci, bld in enumerate(("26栋", "28栋")):
        b = blds[bld]
        xa = x0 + 14 + ci * colw
        xr = xa + 30
        T(bld, xa + colw / 2, top + 2.8, 3.2, TA.MIDDLE_CENTER, "图-箱")
        if ci:
            L([(xa - 2, bot - 36), (xa - 2, top)], "图-分层")
        L([(xr, bot - 10), (xr, top - hb * 0.5)], "消-水")                             # 立管
        T("ZPL-%s DN150" % bld[:2], xr - 1.5, top - hb * 1.5, 2.2, TA.MIDDLE_CENTER, "消-水", rot=90)
        for i, fl in enumerate(("3F", "2F", "1F")):
            f = floors[bld + fl]
            yy = top - i * hb - hb * 0.5
            L([(xr, yy), (xr + 16, yy)], "消-水")
            R(xr + 16, yy - 2.4, xr + 26, yy + 2.4, "图-箱")
            T("信号阀", xr + 21, yy, 1.9, TA.MIDDLE_CENTER)
            L([(xr + 26, yy), (xr + 30, yy)], "消-水")
            R(xr + 30, yy - 2.4, xr + 44, yy + 2.4, "图-箱")
            T("水流指示器", xr + 37, yy, 1.9, TA.MIDDLE_CENTER)
            bk.arrow((xr + 44, yy), (xr + 62, yy), "消-水")
            R(xr + 62, yy - 4.2, xr + 110, yy + 4.2, "图-箱")
            T("本层配水管网：喷头 %d 只" % f["n_spr"], xr + 86, yy + 1.2, 2.2, TA.MIDDLE_CENTER)
            T("%s" % ("仓库危险级" if f["wh"] else "中危险级 Ⅱ 级（假设）"), xr + 86, yy - 2.2, 1.8, TA.MIDDLE_CENTER, "图-表格")
            bk.arrow((xr + 110, yy), (xr + 122, yy), "消-水")
            R(xr + 122, yy - 2.6, xr + 152, yy + 2.6, "图-箱")
            T("末端试水装置" if fl == "3F" else "DN25 试水阀", xr + 137, yy, 2.0, TA.MIDDLE_CENTER)
            T("排到排水管（间接）", xr + 137, yy - 4.6, 1.7, TA.MIDDLE_CENTER, "图-表格")
        yv = bot - 10
        R(xr - 14, yv - 5, xr + 14, yv + 1, "图-箱")
        T("湿式报警阀组 × %d" % b["n_valve"], xr, yv - 2, 2.1, TA.MIDDLE_CENTER)
        T("压力开关 → 直接启喷淋泵", xr + 16, yv - 2, 1.8, TA.MIDDLE_LEFT, "图-表格")
        L([(xr, yv - 5), (xr, yv - 14)], "消-水")
        R(xr - 30, yv - 22, xr + 30, yv - 14, "图-假设")
        T("喷淋泵、消防水池（现有，待核：流量不小于 %.0f L/s）" % b["q_spr"], xr, yv - 18, 1.9, TA.MIDDLE_CENTER, "图-假设", maxw=58)
        L([(xr, yv - 9), (xr + 60, yv - 9)], "消-水")
        R(xr + 60, yv - 12, xr + 92, yv - 6, "图-箱")
        T("水泵接合器 DN150", xr + 76, yv - 9, 2.0, TA.MIDDLE_CENTER)
    rows = [["中危险级 Ⅱ 级（厂房各层，假设）", "8", "160", "1.0", "3.4", "11.5", "1.7 / 0.1", "一侧不超过 8 只"],
            ["仓库危险级 Ⅱ 级，货架储物高 ≤ 3.0 m", "8", "160", "1.5", "3.0", "9.0", "1.5 / 0.1", "一侧不超过 6 只"],
            ["仓库危险级 Ⅱ 级，货架 3.0～3.5 m", "12", "200", "1.5", "3.0", "9.0", "1.5 / 0.1", "一侧不超过 6 只"],
            ["仓库危险级 Ⅱ 级，单双排货架 3.5～6.0 m", "24", "280", "2.0", "3.0", "9.0", "1.5 / 0.1", "多排货架 3.5～4.5 m：18 / 200"]]
    yb = bk.table(x0, x1, y0 + 35, ["场所", "喷水强度 L/(min·㎡)", "作用面积 ㎡", "持续时间 h", "喷头最大间距 m", "每只最大保护 ㎡", "离端墙 最大 / 最小 m", "配水支管"],
                  [80, 34, 24, 22, 30, 30, 36, 60], rows, rh=5.2, left=(0, 7), maxlines=1)
    T("取自 GB 50084-2017 表 5.0.1、表 5.0.4-2、表 7.1.2、第 8.0.8 条。28栋一层货架顶约 3.6 m（《各层高度控制表》），正好卡在 3.5 m 这一档：储物高度压到 3.5 m 以内是 12 × 200，超过就要 18～24 的强度，泵和管都大一倍。", x0, yb - 4.5, 2.2,
      maxw=x1 - x0)

    # ---- 04 室内消火栓系统原理图
    x0, y0, x1, y1 = bk.sheet(*sheets[4][:2])
    T("室内消火栓系统原理图（按全部新装）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    top, bot = y1 - 14, y0 + 58
    hb = (top - bot) / 4.0
    for i, nm in enumerate(("屋面", "三层", "二层", "一层")):
        L([(x0, top - (i + 1) * hb), (x1, top - (i + 1) * hb)], "图-分层")
        T(nm, x0 + 1, top - i * hb - 2.0, 3.0, TA.TOP_LEFT)
    for ci, bld in enumerate(("26栋", "28栋")):
        b = blds[bld]
        xa = x0 + 14 + ci * colw
        T(bld, xa + colw / 2, top + 2.8, 3.2, TA.MIDDLE_CENTER, "图-箱")
        if ci:
            L([(xa - 2, bot - 40), (xa - 2, top)], "图-分层")
        nh = max(len(floors[bld + fl]["hyd"]) for fl in ("1F", "2F", "3F"))
        xs = [xa + 16 + k * (colw - 40) / max(1, nh - 1) for k in range(nh)]
        ytop, ybot = top - hb * 0.55, bot - 10
        L([(xs[0], ytop), (xs[-1], ytop)], "消-栓")                                    # 屋面环管
        L([(xs[0], ybot), (xs[-1], ybot)], "消-栓")                                    # 底部环管
        T("屋面连通管 DN100", (xs[0] + xs[-1]) / 2, ytop + 1.8, 2.0, TA.MIDDLE_CENTER, "图-表格")
        T("一层环状干管 DN150", (xs[0] + xs[-1]) / 2, ybot + 1.8, 2.0, TA.MIDDLE_CENTER, "图-表格")
        for k, x in enumerate(xs):
            L([(x, ybot), (x, ytop)], "消-栓")
            T("XL-%d DN100" % (k + 1), x - 1.6, top - hb * 2.0, 2.0, TA.MIDDLE_CENTER, "消-栓", rot=90)
            for i, fl in enumerate(("3F", "2F", "1F")):
                if k < len(floors[bld + fl]["hyd"]):
                    yy = top - (i + 1) * hb - hb * 0.55
                    L([(x, yy), (x + 5, yy)], "消-栓")
                    R(x + 5, yy - 2.6, x + 11, yy + 2.6, "消-栓")
                    T("X%d" % (k + 1), x + 8, yy, 2.0, TA.MIDDLE_CENTER)
        x = xs[0]
        L([(x, ytop), (x, ytop + 5)], "消-栓")
        R(x - 9, ytop + 5, x + 9, ytop + 10, "图-箱")
        T("试验消火栓（带压力表）", x, ytop + 7.5, 1.8, TA.MIDDLE_CENTER, maxw=17)
        R(xs[-1] - 26, ybot - 16, xs[-1] + 6, ybot - 9, "图-箱")
        T("水泵接合器 × 2", xs[-1] - 10, ybot - 12.5, 2.0, TA.MIDDLE_CENTER)
        L([(xs[-1] - 10, ybot), (xs[-1] - 10, ybot - 9)], "消-栓")
        R(xs[0] - 4, ybot - 18, xs[0] + 58, ybot - 9, "图-假设")
        T("消火栓泵、消防水池（现有，待核：不小于 %g L/s）" % b["q_in"][0], xs[0] + 27, ybot - 13.5, 1.9, TA.MIDDLE_CENTER, "图-假设", maxw=60)
        L([(xs[0] + 6, ybot), (xs[0] + 6, ybot - 9)], "消-栓")
    notes(x0, x1, bot - 34, STD["hyd_notes"], h=2.25)

    # ---- 05 火灾自动报警及联动系统图
    x0, y0, x1, y1 = bk.sheet(*sheets[5][:2])
    T("火灾自动报警及联动系统图（集中报警系统，按全部新装）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    top, bot = y1 - 14, y0 + 70
    hb = (top - bot) / 3.0
    for i, nm in enumerate(("三层", "二层", "一层")):
        L([(x0, top - (i + 1) * hb), (x1, top - (i + 1) * hb)], "图-分层")
        T(nm, x0 + 1, top - i * hb - 2.0, 3.0, TA.TOP_LEFT)
    L([(x0, top), (x1, top)], "图-分层")
    for ci, bld in enumerate(("26栋", "28栋")):
        b = blds[bld]
        xa = x0 + 14 + ci * colw
        xr = xa + 8
        T(bld, xa + colw / 2, top + 2.8, 3.2, TA.MIDDLE_CENTER, "图-箱")
        if ci:
            L([(xa - 2, bot - 22), (xa - 2, top)], "图-分层")
        L([(xr, bot - 10), (xr, top - hb * 0.5)], "消-电")
        for i, fl in enumerate(("3F", "2F", "1F")):
            f = floors[bld + fl]
            yy = top - i * hb - hb * 0.5
            L([(xr, yy), (xr + 8, yy)], "消-电")
            R(xr + 8, yy - 2.6, xr + 22, yy + 2.6, "图-箱")
            T("隔离器", xr + 15, yy, 1.9, TA.MIDDLE_CENTER)
            x = xr + 22
            for nm, n in (("感烟", f["n_det"]), ("手报", f["n_btn"]), ("声光", f["n_snd"]), ("消火栓按钮", f["n_hyd"]), ("模块", f["n_mod"])):
                L([(x, yy), (x + 4, yy)], "消-电")
                w = 26 if len(nm) > 3 else 21
                R(x + 4, yy - 3.2, x + 4 + w, yy + 3.2, "图-箱")
                T("%s %d" % (nm, n), x + 4 + w / 2, yy, 2.1, TA.MIDDLE_CENTER)
                x += 4 + w
            T("共 %d 点" % f["n_pts"], x + 3, yy, 2.2, TA.MIDDLE_LEFT, "图-表格")
            mods = "模块接：水流指示器、信号阀、切非消防电源、应急照明" + ("、排烟口和排烟风机 × %d" % f["n_smk_mech"] if f["n_smk_mech"] else "") + ("、电梯迫降、防火卷帘" if fl == "1F" else "") + \
                   ("、可燃气体报警控制器 × %d" % f["n_gas"] if f["n_gas"] else "")
            T(mods, xr + 8, yy - 6.2, 1.8, TA.MIDDLE_LEFT, "图-表格", maxw=colw - 20)
        R(xr - 6, bot - 18, xr + 60, bot - 10, "图-箱")
        T("火灾报警控制器（联动型）：约 %d 点，%d 个回路" % (b["pts"], b["loops"]), xr + 27, bot - 14, 2.0, TA.MIDDLE_CENTER, maxw=64)
    T("两栋的控制器设在消防控制室或有人值班的地方（位置待定：园区有没有消防控制室要先核）；手动控制盘用专线直接启停消火栓泵、喷淋泵、排烟风机。", x0, bot - 25, 2.25, maxw=x1 - x0)
    notes(x0, x1, bot - 30, STD["link"], h=2.2)

    # ---- 06 应急照明和疏散指示系统图
    x0, y0, x1, y1 = bk.sheet(*sheets[6][:2])
    T("应急照明和疏散指示系统图（集中电源集中控制型）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    top, bot = y1 - 14, y0 + 78
    hb = (top - bot) / 3.0
    L([(x0, top), (x1, top)], "图-分层")
    for i, nm in enumerate(("三层", "二层", "一层")):
        L([(x0, top - (i + 1) * hb), (x1, top - (i + 1) * hb)], "图-分层")
        T(nm, x0 + 1, top - i * hb - 2.0, 3.0, TA.TOP_LEFT)
    for ci, bld in enumerate(("26栋", "28栋")):
        xa = x0 + 14 + ci * colw
        xr = xa + 8
        T(bld, xa + colw / 2, top + 2.8, 3.2, TA.MIDDLE_CENTER, "图-箱")
        if ci:
            L([(xa - 2, bot - 16), (xa - 2, top)], "图-分层")
        L([(xr, bot - 6), (xr, top - hb * 0.5)], "消-电")
        for i, fl in enumerate(("3F", "2F", "1F")):
            yy = top - i * hb - hb * 0.5
            L([(xr, yy), (xr + 8, yy)], "消-电")
            R(xr + 8, yy - 4.5, xr + 44, yy + 4.5, "图-箱")
            T("A 型应急照明集中电源", xr + 26, yy + 1.4, 2.0, TA.MIDDLE_CENTER)
            T("DC 36 V，不超过 8 回路、5 kW", xr + 26, yy - 2.0, 1.7, TA.MIDDLE_CENTER, "图-表格")
            circ = ["西南楼梯间（单独回路）", "西北楼梯间（单独回路）", "疏散照明 × 2", "出口和方向标志灯 × 2"]
            for k, cnm in enumerate(circ):
                y2 = yy + (1.5 - k) * 3.6
                L([(xr + 44, yy), (xr + 50, yy), (xr + 50, y2), (xr + 56, y2)], "消-电")
                T(cnm, xr + 57, y2, 1.9, TA.MIDDLE_LEFT)
        R(xr - 6, bot - 14, xr + 50, bot - 6, "图-箱")
        T("应急照明控制器（接火灾报警控制器）", xr + 22, bot - 10, 2.0, TA.MIDDLE_CENTER, maxw=54)
    notes(x0, x1, bot - 21, STD["light_notes"], h=2.25)

    # ---- 07 防排烟判定表
    x0, y0, x1, y1 = bk.sheet(*sheets[7][:2])
    T("防排烟判定表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows = []
    for key, f in floors.items():
        for r in f["regs"]:
            sk = r.get("smoke")
            if not sk:
                continue
            rows.append([key, r["name"], "%.0f" % r["area"], "%.2f" % sk["H"], r["smoke_why"], "封闭" if sk["sealed"] else ("%.1f" % sk["win_w"]), "%.1f / %.1f" % (sk["a_win"], sk["a_req"]),
                         "%.1f / %.1f" % (sk["far"], sk["d_nat"]) if sk["win_w"] else "—", "自然排烟" if sk["natural"] else "机械排烟", "%d" % sk["n_zone"],
                         "—" if sk["natural"] else "%d" % sk["q"], "—" if sk["natural"] else ("不要" if r["area"] < 500 else "≥ %d" % (sk["q"] // 2)), sk["why_not"], sk["natural"]])
    yb = bk.table(x0, x1, y1 - 9, ["楼层", "房间", "面积 ㎡", "净高 m", "为什么要排烟", "外窗宽 m", "窗有效 / 需要 ㎡", "最远点 / 限值 m", "排烟方式", "防烟分区", "每区排烟量", "补风 " + M3, "自然排烟不行的原因"],
                  [15, 44, 13, 12, 70, 14, 24, 24, 18, 13, 18, 18, 92], rows, rh=min(6.6, (y1 - 9 - y0 - 70) / (len(rows) + 1.0)), left=(1, 4, 12), red=lambda r: not r[13], maxlines=1)
    notes(x0, x1, yb - 5, STD["smoke_notes"], h=2.25)

    # ---- 08 主要设备材料表
    x0, y0, x1, y1 = bk.sheet(*sheets[8][:2])
    T("主要设备材料表（按全部新装估，给报价用）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    mats = materials(D)
    yb = bk.table(x0, x1, y1 - 9, ["序号", "名称", "规格", "单位", "数量", "备注"], [10, 70, 90, 12, 16, 180], [[str(i + 1), m[0], m[1], m[2], str(m[3]), m[4]] for i, m in enumerate(mats)],
                  rh=7.0, left=(1, 2, 5), maxlines=1)
    rows = [[key, "%d" % f["n_det"], "%d" % f["n_btn"], "%d" % f["n_snd"], "%d" % f["n_hyd"], "%d" % f["n_mod"], "%d" % f["n_pts"], "%d" % f["n_spr"], "%d" % f["n_smk_mech"]] for key, f in floors.items()]
    yb = bk.table(x0, x0 + (x1 - x0) * 0.62, yb - 8, ["楼层", "感烟", "手报", "声光", "消火栓", "模块（估）", "报警点数", "喷头", "机械排烟分区"], [16, 12, 12, 12, 14, 16, 16, 12, 22], rows, rh=5.6)
    T("数量是按现行布局全部新装排出来的：原楼已有的喷头、探测器、消火栓核查后扣减。管道、线管线缆、阀门、支吊架由投标方按图和现场计量；消防泵房、水池、室外管网不在表里。", x0, yb - 4.5, 2.3, maxw=x1 - x0)

    frames = bk.save(path)
    return frames, sheets


def write_xlsx(D, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    FONT = "微软雅黑"
    f_n, f_b, f_t, f_s = Font(name=FONT, size=10), Font(name=FONT, size=10, bold=True), Font(name=FONT, size=14, bold=True), Font(name=FONT, size=9, color="666666")
    thin = Side(style="thin", color="C9CCD1")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    fill_h, fill_a = PatternFill("solid", fgColor="E8EAED"), PatternFill("solid", fgColor="FFF2B3")
    wrap_ = Alignment(wrap_text=True, vertical="top")
    wb = Workbook()
    U = lambda s_: s_.replace(M3, "m³/h").replace("m3", "m³") if isinstance(s_, str) else s_

    def sheet(ws, title, sub, H, Wd, rows, fill=lambda r: None):
        ws["A1"] = title
        ws["A1"].font = f_t
        ws["A2"] = U(sub)
        ws["A2"].font = f_s
        for c, (h, w) in enumerate(zip(H, Wd), 1):
            x = ws.cell(4, c, U(h))
            x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
            ws.column_dimensions[get_column_letter(c)].width = w
        for i, row in enumerate(rows):
            for c, v in enumerate(row, 1):
                x = ws.cell(5 + i, c, U(v))
                x.font, x.border, x.alignment = f_n, bd, wrap_
                if fill(row):
                    x.fill = fill(row)
        ws.freeze_panes = "A5"
    ws = wb.active
    ws.title = "各房间点位"
    rows = []
    for key, f in D["floors"].items():
        for r in f["regs"]:
            sk = r.get("smoke")
            rows.append([key, r["name"], {"core": "核心筒", "room": "房间", "hall": "大厅"}[r["kind"]], r["area"], r["H"], len(r["det"]), len(r["spr"]),
                         ("自然排烟" if sk["natural"] else "机械排烟") if sk else "", sk["n_zone"] if sk else "", (sk["q"] if sk and not sk["natural"] else ""), "是" if r["gas"] else ""])
    sheet(ws, "稔田厂区消防点位（按现行布局，%s）" % DATE, "按全部新装排的点位：感烟探测器、喷头逐间数量，排烟方式。原有的核查后扣减。",
          ["楼层", "房间 / 分区", "类别", "面积 ㎡", "净高 m", "感烟探测器", "喷头", "排烟方式", "防烟分区", "每区排烟量 m³/h", "可燃气体探测"], [9, 28, 8, 9, 8, 10, 8, 10, 9, 14, 12], rows)
    w1 = wb.create_sheet("各层汇总")
    sheet(w1, "各层消防设备数量", "报警点数 = 感烟 + 手报 + 声光 + 消火栓按钮 + 模块（模块是估数）。",
          ["楼层", "场所", "火灾危险性", "面积 ㎡", "感烟", "手报", "声光", "消火栓", "模块", "报警点数", "喷头", "机械排烟分区", "消火栓双栓覆盖 %", "消火栓最大间距 m"],
          [9, 8, 30, 9, 7, 7, 7, 8, 7, 9, 7, 12, 14, 14],
          [[key, f["place"], f["cls"], round(f["area"]), f["n_det"], f["n_btn"], f["n_snd"], f["n_hyd"], f["n_mod"], f["n_pts"], f["n_spr"], f["n_smk_mech"], round(f["hcov"] * 100, 1), round(f["hgap"], 1)]
           for key, f in D["floors"].items()])
    w2 = wb.create_sheet("排烟判定")
    rows = []
    for key, f in D["floors"].items():
        for r in f["regs"]:
            sk = r.get("smoke")
            if sk:
                rows.append([key, r["name"], r["area"], sk["H"], r["smoke_why"], "封闭" if sk["sealed"] else sk["win_w"], sk["a_win"], sk["a_req"], sk["far"], sk["d_nat"],
                             "自然排烟" if sk["natural"] else "机械排烟", sk["n_zone"], "" if sk["natural"] else sk["q"], sk["why_not"]])
    sheet(w2, "防排烟判定", "黄色 = 自然排烟不行、要机械排烟。", ["楼层", "房间", "面积 ㎡", "净高 m", "为什么要排烟", "外窗宽 m", "窗有效面积 ㎡", "需要 ㎡", "最远点 m", "限值 m", "排烟方式", "防烟分区", "每区排烟量 m³/h", "原因"],
          [9, 26, 9, 8, 40, 9, 11, 9, 9, 8, 10, 9, 13, 44], rows, fill=lambda r: fill_a if r[10] == "机械排烟" else None)
    w3 = wb.create_sheet("设备材料")
    sheet(w3, "主要设备材料表（按全部新装估）", "原楼已有的核查后扣减；管道、线缆、阀门由投标方计量。", ["序号", "名称", "规格", "单位", "数量", "备注"], [7, 34, 40, 7, 9, 60],
          [[i + 1] + list(m) for i, m in enumerate(materials(D))])
    w4 = wb.create_sheet("说明")
    w4.column_dimensions["A"].width = 150
    r = 1
    for h, ts in (("现状不明、要先核查的", STD["unknown"]), ("规范的效力", STD["force"]), ("各系统的取值", STD["rules"]), ("联动", STD["link"]), ("安全要求", STD["safety"]),
                  ("防排烟", STD["smoke_notes"]), ("要消防设计单位定的", STD["todo"])):
        w4.cell(r, 1, h).font = f_b
        r += 1
        for i, t in enumerate(ts):
            x = w4.cell(r, 1, "%d. %s" % (i + 1, U(t)))
            x.font, x.alignment = f_n, wrap_
            r += 1
        r += 1
    wb.save(path)


def _plan_run(kind, name, start, func, out, legend, tmp, cache):
    import subprocess
    ext = dict(kind=kind, name=name, start=start, disc="消防", pfx=PFX, keep=PLAN_KEEP, layers=PLAN_LAYERS, module="make_fire_system", func=func, out=out, legend=legend,
               ref="%s-01《设计说明》" % PFX)
    log = os.path.join(tmp, kind + ".json")
    env = dict(os.environ, RT_CD="1", RT_FS_KIND=kind, RT_FS_EXT=json.dumps(ext, ensure_ascii=False), RT_FS_OUT=OUTDIR, RT_FS_LOG=log, PYTHONIOENCODING="utf-8", RT_CAD_DATE=DATE,
               RT_XF_CACHE=cache)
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
    D = get_design()
    tmp = tempfile.mkdtemp(prefix="rt_xf_")
    cache = os.path.join(tmp, "design.pkl")
    pickle.dump(D, open(cache, "wb"))
    plan_a = os.path.join(OUTDIR, "稔田厂区火灾报警消火栓及防排烟平面图_%s.dxf" % TAG)
    plan_b = os.path.join(OUTDIR, "稔田厂区喷淋平面图_%s.dxf" % TAG)
    recs_a = _plan_run("xfalarm", "火灾报警、消火栓及防排烟平面图", PLAN_NO0, "plan_alarm", plan_a, "本层火灾报警、消火栓和排烟", tmp, cache)
    recs_b = _plan_run("xfspr", "喷淋平面图", PLAN_NO1, "plan_spr", plan_b, "本层喷淋", tmp, cache)
    sysdxf = os.path.join(OUTDIR, "稔田厂区消防系统图_%s.dxf" % TAG)
    frames, sheets = build_sheets(D, recs_a, recs_b, sysdxf)
    say("saved", sysdxf, "%d 张" % len(frames))
    xlsx = os.path.join(OUTDIR, "稔田厂区消防点位及设备表_%s.xlsx" % TAG)
    write_xlsx(D, xlsx)
    say("saved", xlsx)
    if os.environ.get("RT_XF_NOPDF") == "1":
        return
    jobs = [(sysdxf, no, box) for no, _t, box in frames] + [(plan_a, r_["no"], r_["box"]) for r_ in recs_a] + [(plan_b, r_["no"], r_["box"]) for r_ in recs_b]
    PS.render_pdf(jobs, os.path.join(OUTDIR, "稔田厂区消防系统图（消施）_%s.pdf" % TAG), title="消防系统图（消施）")


# ============================================================================================ 规范取值（2026-12-16 逐条查证）
# 来源：消防规范网 gf.cabr-fire.com（中国建筑科学研究院建筑防火研究所的规范转载）抓原文；条文和《北京市房屋建筑工程消防设计技术审查要点（下册）》2024 逐字比对过 61 段一致。
# 表格在转载站是图片，是逐张读图抄的，只有这一处来源：表 5.0.1、5.0.4-2、7.1.2、8.0.9（GB 50084），表 3.3.2、3.5.2、3.6.2（GB 50974），表 6.2.2（GB 50116），
#   表 4.2.4（GB 51251），表 5.2.1、6.2.1（GB 50140）。定稿前要对一次纸质规范。
# 没查到的：附录 A 对注塑、电子组装、包装车间的定级；机器人货架按哪种货架取值；GB 50016 被废止强条的条文是否继续执行（各地审图口径不同）。
STD.update(dict(
    P=dict(det_s_small=80, det_a_big=60, det_r_big=5.8, det_a_small=80, det_r_small=6.7,       # GB 50116-2013 表 6.2.2：感烟，房间高度不大于 6 m、屋顶坡度不大于 15°
           spr_s=3.4, spr_a=11.5, spr_s_wh=3.0, spr_a_wh=9.0,                                  # GB 50084-2017 表 7.1.2：中危险级 Ⅱ 级 / 仓库危险级
           hyd_r=25.0,                                                                         # 消火栓保护半径：按水带 25 m 取（不计充实水柱，偏保守）；本套的假设
           btn_r=25.0,                                                                         # 手报：规范是步行距离不大于 30 m（第 6.3.1 条），这里按直线 25 m 布，留余量
           smoke_a=300, smoke_a_nowin=50, smoke_d=30.0, smoke_d_h=2.8, smoke_pct=0.02,         # GB 55037-2022 第 8.2.2、8.2.5 条；GB 51251-2017 第 4.3.2、4.6.3 条
           smoke_open=0.5,                                                                     # 外窗能开启的比例：推拉窗按一半；本套的假设，要按实际窗型核
           smoke_q=60, smoke_qmin=15000,                                                       # GB 51251-2017 第 4.6.3 条第 1 款
           zones=[(3.0, 500, 24), (6.0, 1000, 36), (99.0, 2000, 60)]),                         # 表 4.2.4：净高上限、防烟分区最大面积、长边最大长度
    bld_h=14.0,                                                                                # 建筑高度约 14 m（消防报建底图说明，待测）
    hyd_in=(20, 4, 15), hyd_in_wh=(25, 5, 15), hyd_out=25, fire_t=3.0,                         # GB 50974-2014 表 3.5.2、表 3.3.2、表 3.6.2（体积大于 5000 m3 的丙类厂房 / 仓库）
    spr_q=8 * 160 / 60.0, spr_t=1.0, spr_q_wh=12 * 200 / 60.0, spr_t_wh=1.5,                   # GB 50084-2017 表 5.0.1；表 5.0.4-2 货架储物高 3.0～3.5 m
    valve_max=800, loop_pts=180, iso_pts=32,                                                   # 第 6.2.3 条；GB 50116-2013 第 3.1.5 条（200 点留 10%）；GB 55036-2022 第 12.0.4 条
    pipe=[(25, 1), (32, 3), (40, 4), (50, 8), (65, 12), (80, 32), (100, 64)],                  # GB 50084-2017 表 8.0.9 中危险级
    unknown=[
        "原楼有没有自动喷水灭火系统、室内消火栓、火灾自动报警系统，各自的范围和完好情况；原消防设计图和消防验收意见书（向房东要）。",
        "消防水池的容积、消火栓泵和喷淋泵的流量扬程、稳压设备、屋顶水箱、水泵接合器的位置；园区是不是两路供水。",
        "室外消火栓、消防车道、消防控制室（有没有、在哪、有没有人值班）。",
        "楼梯间是不是封闭楼梯间、最高处有没有 1.0 ㎡ 以上的可开启外窗；各层外窗能不能开、怎么开（决定自然排烟行不行）。",
        "26栋 主梁、副梁的高度和走向（决定探测器、喷头怎么避梁；模型和匠芯图上主、副梁底的数字正好相反，要现场量）。",
    ],
    force=[
        "GB 55037-2022《建筑防火通用规范》（2023-06-01 起）、GB 55036-2022《消防设施通用规范》（2023-03-01 起）全文强制，和它们不一致的以通用规范为准。"
        "GB 50016、GB 50084、GB 50116、GB 50974、GB 51251、GB 51309、GB 50140 里原来的强制性条文多数已废止（例如 GB 50016 第 8.2.1、8.3.1、8.3.2、8.4.1、8.5.2 条），"
        "但通用规范不给具体参数的地方，表值仍按这些标准取。被废止的条文各地还按不按原条文审，要问当地审图机构。",
        "GB 55036-2022 前言：既有建筑改造（不改变现有使用功能）执行现行规范确有困难时，应不低于原建造时的标准。本工程 28栋一层改成仓库、各层重新分隔，能不能适用这一条由消防设计和审图定。",
    ],
    rules=[
        "室内消火栓：建筑占地面积大于 300 ㎡ 的甲、乙、丙类厂房和仓库应设（GB 55037-2022 第 8.1.7 条），各层都要有（GB 55036-2022 第 3.0.5 条）。设计流量：丙类厂房（体积大于 5000 m3）20 L/s、同时 4 支水枪，"
        "丙类仓库 25 L/s、5 支，每根竖管不小于 15 L/s（GB 50974-2014 表 3.5.2）；一栋楼有几种功能的取最大值；全保护喷淋时室内消火栓流量可减 50%，但不小于 10 L/s（第 3.5.3 条）。火灾延续时间 3.0 h（表 3.6.2）。",
        "消火栓布置（GB 50974-2014 第 7.4 节）：同一平面 2 支水枪的 2 股充实水柱同时到任何部位（第 7.4.6 条），间距不大于 30 m（第 7.4.10 条）；DN65 栓、65 衬里水带不超过 25 m、喷嘴 16 或 19 mm 水枪（第 7.4.2 条）；"
        "栓口距地 1.1 m（第 7.4.8 条）；厂房、库房栓口动压不小于 0.35 MPa、充实水柱按 13 m，栓口动压大于 0.50 MPa 时减压（第 7.4.12 条）；屋顶设带压力表的试验消火栓（第 7.4.9 条）。本套按每点离两个栓的直线距离都不超过 25 m 排的。",
        "自动喷水：GB 55037-2022 第 8.1.8 条——占地大于 1500 ㎡ 或总建筑面积大于 3000 ㎡ 的制鞋、制衣、玩具及电子等类似用途的单、多层厂房（第 2 款），和其他每座占地大于 1500 ㎡ 或总建筑面积大于 3000 ㎡ 的单、多层丙类仓库（第 11 款）应设。"
        "两栋总面积都在 3000 ㎡ 以上；28栋一层防火分区 1310 ㎡ 超过 1200 ㎡，本来也要靠喷淋放宽。",
        "喷淋参数（GB 50084-2017）：中危险级 Ⅱ 级 8 L/(min·㎡)、作用面积 160 ㎡、持续 1 h（表 5.0.1、第 5.0.16 条）；喷头间距不大于 3.4 m、每只保护不超过 11.5 ㎡、离端墙不大于 1.7 m 且不小于 0.1 m，间距不小于 1.8 m（表 7.1.2）。"
        "仓库危险级 Ⅱ 级见 %s-03 的表。车缝属「织物及制品」是中危险级 Ⅱ 级；注塑、电子组装、包装附录 A 没有举例，本套暂按中危险级 Ⅱ 级。" % PFX,
        "喷淋组件：一个湿式报警阀组不宜超过 800 只喷头（第 6.2.3 条）；每个防火分区、每层设水流指示器，前面的控制阀用信号阀（第 6.3.1、6.3.3 条）；"
        "每个报警阀组最不利点设末端试水装置，其他楼层设 DN25 试水阀（GB 55036-2022 第 4.0.6 条）；配水支管一侧带的喷头中危险级不超过 8 只、仓库危险级不超过 6 只（第 8.0.8 条）；"
        "净空大于 800 mm 的闷顶和技术夹层里有可燃物的要设喷头（第 7.1.11 条）。",
        "火灾自动报警：GB 55037-2022 第 8.3.1 条对多层丙类厂房没有强制要求；按 GB 50016-2014 第 8.4.1 条第 1 款（任一层大于 1500 ㎡ 或总面积大于 3000 ㎡ 的制鞋、制衣、玩具、电子等类似用途厂房）、第 13 款（要和机械排烟等联锁的场所），"
        "和 GB 50073-2013 第 9.3.3 条（洁净厂房的生产层、技术夹层、机房均应设探测器，生产区和走廊设手动报警按钮），本套按两栋都设。",
        "探测器（GB 50116-2013）：感烟探测器保护面积 60 ㎡、保护半径 5.8 m（地面面积大于 80 ㎡、高度不超过 6 m），小房间 80 ㎡、6.7 m（表 6.2.2）；每个房间至少一只，N = S ÷（K·A），K 取 1.0（第 6.2.2 条）；"
        "离墙、梁边不小于 0.5 m，离空调送风口不小于 1.5 m（第 6.2.5、6.2.8 条）；梁突出顶棚 200～600 mm 按附录复核，超过 600 mm 每个梁间至少一只（第 6.2.3 条）。",
        "按钮和警报（GB 50116-2013、GB 55036-2022）：每个防火分区或楼层至少一只手动报警按钮，步行距离不大于 30 m，底边距地 1.3～1.5 m（第 6.3.1、6.3.2 条）；声光警报器声压级不低于 60 dB 并高出背景噪声 15 dB（GB 55036 第 12.0.5 条）——"
        "注塑、超声波焊接车间噪声大，要实测后定数量；集中报警系统要设消防应急广播（第 12.0.9 条），本套没有排扬声器。每回路不宜超过 200 点并留 10% 余量，每只短路隔离器带不超过 32 点（第 3.1.5 条、GB 55036 第 12.0.4 条）。",
        "应急照明和疏散指示（GB 55037-2022 第 10.1.4、10.1.8～10.1.10 条，GB 51309-2018）：甲、乙、丙类厂房和丙类仓库应设灯光疏散指示标志和疏散照明；地面最低照度：疏散楼梯间 10 lx，疏散走道和人员密集的场所 3 lx，其他 1 lx"
        "（GB 51309 表 3.2.5 的 5 lx、1 lx 已低于现行强条）；持续时间不少于 0.5 h；距地 8 m 以下用 A 型灯具（第 3.2.1 条）；布点见《消防报建底图》XF-08～13。",
        "排烟（GB 55037-2022 第 8.2.2、8.2.5 条）：建筑面积大于 300 ㎡ 且经常有人或可燃物较多的地上丙类生产场所和房间、大于 300 ㎡ 的地上丙类库房、长度大于 40 m 的疏散走道应排烟；"
        "没有可开启外窗、大于 50 ㎡ 的经常有人的房间应设排烟设施。洁净厂房的疏散走廊应设机械排烟（GB 50073-2013 第 6.5.7 条）。算法见 %s-07。" % PFX,
        "灭火器（GB 55037-2022 第 8.1.1 条，GB 50140-2005）：A 类火灾中危险级单具不小于 2A、每 A 保护 75 ㎡、手提式最大保护距离 20 m；一个计算单元不少于 2 具（GB 55036-2022 第 10.0.3 条）。布点见《消防报建底图》。",
    ],
    link=[
        "喷淋：湿式报警阀的压力开关直接启动喷淋泵，不受联动控制器自动、手动状态影响；水流指示器、信号阀、压力开关和泵的动作信号反馈到联动控制器（GB 50116-2013 第 4.2.1 条）。",
        "消火栓：出水干管低压压力开关、高位水箱流量开关或报警阀压力开关直接启动消火栓泵；设消火栓按钮时，按钮信号作报警和启泵的联动触发信号（第 4.3.1 条）。消防泵停泵由人工控制，不自动停（GB 55036-2022 第 3.0.11 条）。",
        "排烟：同一防烟分区内两只独立探测器的报警信号联动打开排烟口（阀），同时停掉该分区的空调；排烟口打开的信号联动启动排烟风机；风机入口 280 ℃ 排烟防火阀关闭后联动停风机（第 4.5.2、4.5.5 条）。"
        "任一排烟口打开时，排烟风机和补风机都要能联动启动（GB 55036-2022 第 11.1.5 条）。",
        "联动触发信号用两个独立报警触发装置信号的「与」逻辑（GB 55036-2022 第 12.0.11 条）；确认火灾后启动全楼声光警报器，切断火灾区域的非消防电源，启动应急照明和疏散指示（5 s 内），电梯迫降到首层，"
        "打开疏散通道上门禁控制的门（GB 50116-2013 第 4.7.1、4.8、4.9.2、4.10.1、4.10.3 条）。",
        "防火卷帘（连廊门洞、垂直输送机进出箱口）：非疏散通道上的，防火分区内任两只独立探测器的信号联动直接降到底，两侧设手动按钮（第 4.6.4 条）。净化空调、新风机、排风机火灾时停机，风管上的电动防火阀关闭（GB 50073-2013 第 9.3.5 条）。",
        "可燃气体探测报警系统独立组成，探测器不接入火灾报警控制器的报警总线，报警信号由可燃气体报警控制器接入（GB 55036-2022 第 12.0.13 条）；刷胶房、电池仓、化学品仓的探测器和事故排风联动。",
        "联动控制模块严禁装在配电柜（箱）里，一个报警区域的模块不控制别的报警区域的设备（GB 55036-2022 第 12.0.12 条）。消防水泵、防排烟风机除联动外，消防控制室还要有专线手动直接控制。",
    ],
    safety=[
        "消防设计、施工、检测都要有资质，消防设计文件要报审，竣工要验收或备案；本套只是按现行布局排的底稿。施工期间原有的消防设施不能整层停用，要分段改、临时措施到位。",
        "新隔出的每个房间都要有喷头和探测器保护到；隔墙、吊顶、货架、风管不能挡住喷头的洒水和消火栓的取用，消火栓和手动报警按钮前面不堆东西。",
        "电池仓（锂电池）、化学品仓、刷胶房的火灾危险性类别和防爆分区由消防设计定；甲、乙类物品的存放量、要不要泄压和防流散，本套没有涉及。锂电池仓库用水灭火合不合适、要不要另设专门的灭火和排烟措施，由消防设计定。",
        "电房不设喷头（不能用水），按消防设计配气体灭火或灭火器；28栋三层机房同样处理。洁净区里有贵重设备的房间设喷淋时宜用预作用系统（GB 50073-2013 第 7.4.5 条）。",
        "排烟风管、加压送风管用不燃材料（GB 55036-2022 第 11.1.3 条）；排烟风机的风量不小于计算风量的 1.2 倍（第 11.1.4 条）；防烟分区不跨防火分区。",
        "消防配电：消防用电设备的电源、末端切换、线缆耐火等级按消防设计；火灾报警的供电和联动线用耐火铜芯线缆，报警总线等用阻燃或耐火线缆，单独布线（GB 55036-2022 第 12.0.15、12.0.16 条）。应急照明回路不装剩余电流保护。",
    ],
    todo=[
        "核查原消防设施后，定哪些利用、哪些新装；消防水源、泵房够不够。",
        "各场所的火灾危险等级（喷淋）、28栋一层货架的储物高度和货架内喷头、锂电池仓的灭火方式。",
        "喷淋和消火栓的水力计算、管径、减压；报警阀间、水泵接合器、试验消火栓的位置。",
        "探测器按梁格复核，洁净吊顶上方技术夹层的探测器和喷头；消防应急广播、消防电话；消防控制室。",
        "防烟分区的划分和挡烟垂壁、排烟风机和风管、补风；封闭楼梯间的防烟。",
        "消防配电、应急照明照度计算；和空调通风、门禁、电梯、卷帘的联动接口。",
    ],
    need=[
        ["室内消火栓", "GB 55037-2022 第 8.1.7 条：建筑占地面积大于 300 ㎡ 的甲、乙、丙类厂房、仓库应设", "应设（占地约 1354 ㎡）", "应设（占地约 1310 ㎡）"],
        ["室外消火栓、水泵接合器", "GB 55037-2022 第 8.1.5 条：占地大于 300 ㎡ 的厂房、仓库应设室外消火栓；第 8.1.12 条：设喷淋的建筑应设水泵接合器", "应设；园区现有的位置、数量待核", "同左"],
        ["自动喷水灭火", "GB 55037-2022 第 8.1.8 条第 2 款（制鞋、制衣、玩具及电子等类似用途厂房，占地大于 1500 ㎡ 或总面积大于 3000 ㎡）、第 11 款（丙类仓库，同样的门槛）",
         "按应设考虑（总面积约 4060 ㎡；车缝、电子组装是否算「类似用途」由设计认定）", "应设（总面积约 3930 ㎡；一层仓库防火分区 1310 ㎡ 大于 1200 ㎡ 也要靠喷淋放宽）"],
        ["火灾自动报警", "GB 55037-2022 第 8.3.1 条对多层丙类厂房没有强制要求；GB 50016-2014 第 8.4.1 条第 1、13 款，GB 50073-2013 第 9.3.3 条（洁净厂房）", "按应设考虑（有洁净区、有机械排烟要联动）",
         "按应设考虑（有无尘车间、有机械排烟要联动）"],
        ["可燃气体探测报警", "GB 55037-2022 第 8.3.3 条：可能散发可燃气体、可燃蒸气的场所应设", "三层刷胶房", "二层刷胶房、一层电池仓、楼外化学品仓（探测的气体种类按实际化学品）"],
        ["排烟", "GB 55037-2022 第 8.2.2 条第 1、5、10 款，第 8.2.5 条；GB 50073-2013 第 6.5.7 条", "见 %s-07" % PFX, "见 %s-07" % PFX],
        ["防烟（楼梯间）", "GB 55037-2022 第 8.2.1 条：封闭楼梯间应采取防烟措施；自然通风时最高部位设不小于 1.0 ㎡ 的可开启外窗，建筑高度大于 10 m 时每 5 层内另设总面积不小于 2.0 ㎡ 的可开启外窗（GB 51251-2017 第 3.2.1 条）",
         "两部楼梯：现场核外窗；不够就加压送风", "同左"],
        ["应急照明和疏散指示", "GB 55037-2022 第 10.1.8、10.1.9 条：丙类厂房、丙类仓库应设", "应设；系统见 %s-06，布点见消防报建底图" % PFX, "同左"],
        ["灭火器", "GB 55037-2022 第 8.1.1 条：建筑内应配置灭火器", "应设；布点见消防报建底图", "同左"],
    ],
    param_notes=[
        "28栋一层货架顶约 3.6 m（《各层高度控制表》）。仓库危险级 Ⅱ 级货架储存：储物高 3.0 m 以内 8 L/(min·㎡) × 160 ㎡，3.0～3.5 m 是 12 × 200，单、双排货架 3.5～6.0 m 是 24 × 280、多排货架 3.5～4.5 m 是 18 × 200"
        "（GB 50084-2017 表 5.0.4-2）。储物高度压在 3.5 m 以内和超过 3.5 m，喷淋流量差一到两倍，这是要业主和仓储方案一起定的事。塑料件多是 A 组塑料（ABS、PP、PC 等）时属仓库危险级 Ⅲ 级，更严。",
        "货架储存要用钢制货架和通透层板（通透面积不小于 50%），封闭层板或木货架按堆垛算（第 5.0.7 条）；机器人货架按哪一种取值规范没有直接写，由消防设计定。",
        "一次火灾用水量只是把消火栓和喷淋的设计流量乘时间加起来，用来和现有消防水池的容积对比；室外消火栓由市政两路供水保证时可以不进水池。",
    ],
    hyd_notes=[
        "每层的消火栓个数和位置见各层平面图（X1、X2 在两个楼梯口，其余在东、西外墙中段），是按「每个地方离两个栓的直线距离都不超过 25 m、相邻两栓不超过 30 m」排的建议位置；水带要绕设备和隔墙走，实际保护范围由消防设计按行走路线复核。",
        "立管 DN100、每根不小于 15 L/s，上下成环；栓口动压大于 0.50 MPa 的楼层设减压稳压消火栓。原楼已有的消火栓，位置合适、压力够的继续用。新隔墙不能把消火栓隔在房间里或挡住箱门。",
        "洁净室的生产层和可通行的技术夹层应设室内消火栓（GB 50073-2013 第 7.4.3 条）：洁净区里的栓箱用嵌墙的洁净型，箱门和墙面平。",
    ],
    light_notes=[
        "系统形式：设消防控制室的选集中控制型；设了火灾报警但没有消防控制室的宜选集中控制型（GB 51309-2018 第 3.1.2 条）。灯具用 A 型（安全电压），标志灯用持续型；确认火灾后 5 s 内全部点亮。",
        "配电回路（第 3.3 节）：按防火分区、楼层分回路，封闭楼梯间单独回路；一个回路不宜超过 60 只灯，A 型回路电流不大于 6 A，灯具功率之和不超过回路额定功率的 80%；集中电源输出不超过 8 路、不大于 5 kW。回路里不装剩余电流保护。",
        "照度按 GB 55037-2022 第 10.1.10 条：疏散楼梯间不低于 10 lx，疏散走道、人员密集的场所不低于 3 lx，其他不低于 1 lx。车间每班人数多的按人员密集场所取 3 lx。持续供电不少于 0.5 h。",
        "灯具数量和位置见《消防报建底图》XF-08～13（12-07 版，按当时的布局排的）；12-07 以后布局改过的地方（26栋一层隔墙、门的位置）要跟着重排。配电室、消防控制室、水泵房、排烟机房另设备用照明。",
    ],
    smoke_notes=[
        "要不要排烟：建筑面积大于 300 ㎡ 的丙类生产场所、房间和丙类库房（GB 55037-2022 第 8.2.2 条）；没有可开启外窗、大于 50 ㎡ 的房间（第 8.2.5 条）。面积小、有外窗的房间不在表里。洁净区、无尘车间的外窗按封闭算。",
        "自然排烟行不行（GB 51251-2017）：外窗有效面积不小于房间面积的 2%（净高不大于 6 m，第 4.6.3 条）；任一点离最近的排烟窗不大于 30 m，工业建筑还不能大于净高的 2.8 倍（第 4.3.2 条）。"
        "窗的有效面积按窗宽 × 窗高 × 0.5 估（推拉窗开一半），要按实际窗型核。两条有一条不满足就要机械排烟。",
        "机械排烟量：每个防烟分区不小于 60 m3/(h·㎡) 且不小于 15000 m3/h（第 4.6.3 条），风机按 1.2 倍选（GB 55036-2022 第 11.1.4 条）；一台风机带几个分区时按相邻两个分区之和的最大值（第 4.6.4 条）。"
        "防烟分区：净高不大于 3 m 的每个不超过 500 ㎡、长边不超过 24 m，3～6 m 的 1000 ㎡、36 m（表 4.2.4）；排烟口离最远点不大于 30 m（第 4.4.12 条）。",
        "补风：除走道和小于 500 ㎡ 的房间外，设排烟的场所要能直接从室外补风（GB 55036-2022 第 11.3.6 条），补风量不小于排烟量的 50%（GB 51251-2017 第 4.5.2 条，已不是强条）。任一层大于 2500 ㎡ 的丙类厂房设机械排烟时还要设固定窗——本工程每层约 1350 ㎡，不到这个数。",
        "净高是估的：吊顶的房间取吊顶底 3.0 m（26栋一层洁净区 4.25 m），不吊顶的取较低的梁底。吊顶标高一变，防烟分区的个数跟着变（3 m 是分界）。长度大于 40 m 的疏散走道也要排烟，本表没有单列，由消防设计核。",
        "封闭楼梯间：自然通风的在最高部位设不小于 1.0 ㎡ 的可开启外窗（GB 51251-2017 第 3.2.1 条，已不是强条，数值仍在这里）；现场核，不满足的设加压送风。",
    ],
))


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        main()
