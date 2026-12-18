# -*- coding: utf-8 -*-
"""稔田厂区 空调通风系统图（暖施）：空调负荷对照、舒适性空调系统图、净化空调原理图、排风一览、各层空调通风平面图。

2026-12-15 用户：「我们要给施工单位提供系统图」「整套施工图纸」→ 电施、水施之后「出空调通风系统图」。
匠芯 11-30 施工图的空调只有各层「空调布置图」：全部是普通变频天花机（10 匹一拖二为主），没有系统图，没有净化空调、新风和排风；
26栋1F 为工业降温及机台排风，26栋3F、28栋2F 有无尘车间，还有老化房、刷胶房、电池仓、实验室这些要排风的房间 → 按现行布局出一套。

数从哪来（不写死的不写死）：
  · 房间、面积、设备位置：现行模型（make_cad_dxf.floor_data，施工图模式）。
  · 匠芯的空调配置：CONF = 《工程量清单》12-01 空调页（按匠芯 11-30 空调布置图统计的套数、匹数）；天花机位置 = 模型/天车装修调整/ceiling_items.json
    （匠芯 11-24 空调图，28栋3F 的位置比 11-30 清单少 6 台，图上注明）。
  · 冷负荷指标、空调能效：make_power_load.py 的参数（普通车间 200、无尘车间 450、仓库 120 W/㎡，取经验范围下限），和《设备清单及用电》、电施同一套数。
  · 洁净室换气次数、新风量、压差、事故排风换气次数等：规范条文（STD，2026-12-15 查证，出处见各项注释）。
  · 洁净区的范围和等级：26栋3F、28栋2F 组装车间按十万级设计，含配套更衣区估算。
  · 排风点怎么设：本脚本 EXH（我按房间功能定的，风量是估算）。
风量、冷量都是按指标估的，不是有资质的暖通设计：图签的设计、校对、审核、审定和出图章留空。

2026-12-15 晚 用户看完第一版：「室外机位置、风管路由、新风口和排风口你也必须画啊，不要偷工减料，设计公司匠芯没画不代表不需要啊，施工队施工都是要这些的」。
第一版写「室外机位置匠芯图上没有定」是错的：匠芯 11-30 空调布置图上画了挂在东、西外墙的室外机和冷媒管连接，只是内外机标签不全。第二版：
  · 室内机、室外机、哪台外机带哪几台内机、冷媒管路由：照匠芯 11-30 图（hvac_jx_1130.json）；冷凝水随冷媒管到外墙，接外墙冷凝水立管。
  · 新风系统、排风路由和出墙百叶、净化空调的机组位置和送回风管：hvac_layout.py 按现行布局和外墙窗洞排的方案，图上带风量和风管尺寸。
  · 平面图分两套：空调平面图（内外机、冷媒管、冷凝水）、通风及净化风管平面图（新风、排风、净化送回风）。

用法：python -X utf8 模型/make_hvac_system.py            # 出 DXF ×2 + 合并 PDF + xlsx
      python -X utf8 模型/make_hvac_system.py --check     # 只算，打印各表
      RT_HV_OUT=<目录> 试跑
出：布局规划/空调通风系统图_<日期>/…。PDF / xlsx 由 Python 写出会被 DLP 加密，交付前用 node 模型/dlp_plain.mjs 写回明文。
"""
import json
import math
import os
import sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
os.environ["RT_CD"] = "1"
from height_table import WC_MM, OFFICE_MM, GRID_DEPTH, CLEAN_MM, CLEAN_KEYS, CLEAN_TOP
from floors_upper import UPPER_CLEAN_ROOMS

DATE = os.environ.get("RT_CAD_DATE") or __import__("datetime").date.today().isoformat()
TAG = DATE.replace("-", "")
OUTDIR = os.environ.get("RT_HV_OUT") or os.path.join(ROOT, "模型", "_出图", "空调通风系统图_%s" % TAG)
PFX = "暖施"
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
CN_FLOOR = {"1F": "一层", "2F": "二层", "3F": "三层", "楼顶": "屋面"}
PLAN_NO0 = 9                    # 空调平面图起始图号：前面是 目录、说明、负荷对照表、舒适性空调系统图、净化空调原理图、排风一览表、新风系统表、主要设备材料表、安装说明和净空表
PLAN_NO1 = PLAN_NO0 + 6         # 通风及净化风管平面图起始图号
# 吊顶底标高 mm（《各层高度控制表》height_table.py，12-15 施工协调会）：None = 本层大部分不吊顶
CEIL_H = {"26栋1F": None, "26栋2F": None, "26栋3F": CLEAN_MM, "28栋1F": None, "28栋2F": CLEAN_MM, "28栋3F": OFFICE_MM}
CEIL_TXT = {"26栋1F": "注塑车间不吊顶，板底及梁刷白色乳胶漆", "26栋2F": "车间明顶，卫生间吊顶 2800", "26栋3F": "十万级车间及更衣区不上人密封吊顶，净高 %d。卫生间 2800，余明顶" % CLEAN_MM,
            "28栋1F": "卫生间 2800，其余按房间图", "28栋2F": "十万级车间及更衣区不上人密封吊顶，净高 %d，卫生间 2800，余明顶" % CLEAN_MM, "28栋3F": "办公等吊顶房间及卫生间 2800，余明顶"}
# 新风、排风风管允许的最大高度 mm：不吊顶的明装在梁下，取 320；吊顶区域按梁底到吊顶的净空再扣保温和吊架
HMAX = {"26栋1F": 400, "26栋2F": 320, "26栋3F": 320, "28栋1F": 320, "28栋2F": 320, "28栋3F": 200}


def say(*a):
    print(*a, flush=True)


# ============================================================================================ 匠芯的空调配置（《工程量清单》12-01，按 11-30 空调布置图统计）
# (名称, 室外机匹数, 每套室内机台数, 室内机匹数, 套数)
SRC_CONF = "《工程量清单》12-01 空调页（按匠芯 11-30 空调布置图统计）"
_S2, _S5 = ("10 匹一拖二变频天花机组", 10, 2, 5), ("5 匹变频天花机（一拖一）", 5, 1, 5)
CONF = OrderedDict([
    ("26栋1F", [_S2 + (4,), _S5 + (1,)]),
    ("26栋2F", [_S2 + (5,), _S5 + (1,)]),
    ("26栋3F", [_S2 + (5,), _S5 + (1,)]),
    ("28栋1F", [_S2 + (4,), _S5 + (1,)]),
    ("28栋2F", [_S2 + (5,), _S5 + (1,)]),
    ("28栋3F", [_S2 + (4,), _S5 + (6,), ("3 匹变频天花机（一拖一）", 3, 1, 3, 4), ("2 匹变频天花机（一拖一）", 2, 1, 2, 2)]),
])
KW_PER_HP = 2.5                 # 1 匹按名义制冷量 2.5 kW 估（行业习惯，不是标准；以所报机型铭牌为准）
AK_BOX = {"26栋1F": "26-1AL1 / 26-1AK1", "26栋2F": "26-2AK1", "26栋3F": "26-3AK2", "28栋1F": "28-1AK1", "28栋2F": "28-2AK2", "28栋3F": "28-3AK1"}     # 电施里给空调留的配电箱
NL = {"26栋": "26-NL-1", "28栋": "28-NL-1"}                                                                                                         # 水施里的冷凝水立管
H_ROOM = 3.0                    # 其他未实测房间的估算净高，卫生间按实际设计下表面取值
WC_AREA = {"26栋2F": 21.2, "26栋3F": 21.2, "28栋1F": 19.7, "28栋2F": 19.0, "28栋3F": 19.3}                # 卫生间面积：《工程量清单》卫生间页

# 规范取值：2026-12-15 查证后填（见文件末尾）
STD = {}

# 洁净区：rooms = 现行模型里的房间名；decided = 等级定没定
CLEAN = [
    *[dict(id="JK-%s-%s" % (key[:2], key[3]), key=key, name="组装无尘车间", rooms=rooms, decided=True,
           people=None, people_src="按产线座位数（三维模型 0.8 m 一个）", note="含配套更衣区，验收状态与检测项目按工艺核定")
      for key, rooms in UPPER_CLEAN_ROOMS.items()],
]


# 排风点：room = 房间名（取面积、位置）或 None（pos、area 手给）；how = 做法；ach = STD["ach"] 的键（按换气次数算）或 None；q = 直接给风量；st = "定" / "待确认"
# wall = 从哪面外墙排出去（W / E / S / N，None = 不画路由）；makeup = 补风百叶开在哪面外墙（大风量排风要有进风的地方）
def E(key, name, room=None, pos=None, area=None, how="", ach=None, q=None, heat=None, to="", note="", st="定", short=None, wall=None, makeup=None):
    return dict(key=key, bld=key[:3], floor=key[3:], name=name, short=short or name.split("（")[0], room=room, pos=pos, area=area, how=how, ach=ach, q=q, heat=heat,
                to=to, note=note, st=st, wall=wall, makeup=makeup, outside=bool(room and room.startswith("@")))


EXH = [
    E("26栋1F", "东侧辅助区通风（模仓、保养、原料及供料）", pos=(24.0, 33.0), how="负压风机或环保空调", to="东外墙",
      note="辅助区独立通风，避开打磨排风及机台补风。不得向原料仓串风", st="待确认", wall="E"),
    E("26栋1F", "打磨台局部抽风（模具保养维修·北）", pos=(22.5, 48.9), how="局部排风罩 + 风机", to="北外墙", note="12-04 定打磨台带局部抽风；风量按打磨台厂家", st="待确认", wall="N"),
    E("26栋1F", "电房（现有）排热", pos=(22.5, 2.0), how="利用既有通风", to="南外墙", note="既有通风够不够，待电气设计按变压器、低压柜发热核", st="待确认"),
    E("26栋2F", "卫生间", pos=(15.3, 48.0), area=WC_AREA["26栋2F"], how="吊顶排气扇 + 排风管", ach="wc", to="北外墙或屋面", wall="N"),
    E("26栋2F", "茶水间", room="茶水间", how="排气扇", ach="tea", to="北外墙", wall="N"),
    E("26栋2F", "冲磁房", room="冲磁房", how="排气扇", ach="tea", to="东外墙", note="充磁机发热；换气次数借茶水间的取值，待生产确认", st="待确认", wall="E"),
    E("26栋2F", "排废房", room="排废房", how="排废机自带排风接管", to="东外墙", note="排废机的排风量、接口按设备资料", st="待确认", wall="E"),
    E("26栋3F", "卫生间", pos=(15.53, 48.37), area=WC_AREA["26栋3F"], how="吊顶排气扇 + 排风管", ach="wc", to="北外墙或屋面", wall="N"),
    E("26栋3F", "茶水间", room="茶水间", how="排气扇", ach="tea", to="北外墙", wall="N"),
    E("26栋3F", "刷胶房", room="刷胶房", how="排气扇 2 台（设备清单：4 kW × 2）", to="西外墙", note="胶水挥发的有机废气要不要处理（活性炭等）、排放高度按环评；风量按风机选型", st="待确认", wall="W"),
    E("26栋3F", "老化房排热", room="老化房", how="排风机，或改用空调降温", heat="老化房", to="东 / 南外墙", note="匠芯图上老化房没有天花机；按设备发热全部靠排风带走估的风量，实际做法待定", st="待确认", wall="E", makeup="S"),
    E("28栋1F", "洗手间（新建）", pos=(15.0, 47.0), area=WC_AREA["28栋1F"], how="吊顶排气扇 + 排风管", ach="wc", to="北外墙", wall="N"),
    E("28栋1F", "电池仓事故排风", room="电池仓", how="防爆风机，和可燃气体探测联动", ach="accident", to="北 / 东外墙", note="要不要设事故通风、平时通风量和防爆要求按所存电池的种类和数量，由消防、暖通设计定", st="待确认", wall="N", makeup="E"),
    E("28栋1F", "化学品仓（楼外现有小房）", room="@化学品仓", how="防爆排风机 + 防爆空调（清单已列 1 套）", ach="accident", to="直接排室外",
      note="火灾危险性类别、防爆等级按所存化学品的种类和数量，由消防设计定", st="待确认", wall="E"),
    E("28栋1F", "电房（现有）排热", pos=(22.0, 2.0), how="利用既有通风", to="南外墙", note="既有通风够不够，待电气设计核", st="待确认"),
    E("28栋2F", "卫生间", pos=(14.05, 47.90), area=WC_AREA["28栋2F"], how="吊顶排气扇 + 排风管", ach="wc", to="北外墙或屋面", wall="N"),
    E("28栋2F", "茶水间", room="茶水间", how="排气扇", ach="tea", to="北外墙", wall="N"),
    E("28栋2F", "刷胶房", room="刷胶房", how="排风机（风量按工艺）", to="西 / 南外墙", note="胶水挥发的有机废气要不要处理、排放高度按环评", st="待确认", wall="W"),
    E("28栋2F", "老化房排热", room="老化房", how="排风机，或改用空调降温", heat="老化房", to="东 / 南外墙", note="匠芯图上老化房没有天花机；按设备发热全部靠排风带走估的风量，实际做法待定", st="待确认", wall="E", makeup="S"),
    E("28栋3F", "卫生间", pos=(14.10, 47.0), area=WC_AREA["28栋3F"], how="吊顶排气扇 + 排风管", ach="wc", to="北外墙或屋面", wall="N"),
    E("28栋3F", "实验室局部排风（盐雾、淋雨试验箱）", room="实验室", how="设备上方排风罩或设备自带排风口接管", to="西外墙", note="盐雾气有腐蚀性，风管用防腐材料；风量按设备资料", st="待确认", wall="W"),
    E("28栋3F", "试产车间排气扇", pos=(26.2, 34.5), how="排气扇 2 台（设备清单：4 kW × 2）", to="东外墙", note="用途、风量待生产确认", st="待确认", wall="E"),
]


def noac_rem(name):
    """没有天花机的房间：(备注, 要不要按普通空调估冷量)"""
    if "老化" in name:
        return "设备发热大，排风还是空调降温待定（见排风一览表）", False
    if "机房" in name:
        return "要独立空调，全年运行；机柜发热按弱电设计", True
    if "茶水" in name:
        return "一般不设空调，只排风", False
    if "更衣" in name:
        return "属无尘车间，随净化空调", False
    if "电池" in name:
        return "要不要控温、是否防爆待定", True
    if "刷胶" in name:
        return "有可燃挥发物，以排风为主，是否防爆由消防设计定", False
    if "排废" in name or "冲磁" in name:
        return "以排风为主（见排风一览表）", True
    return "", True


# ============================================================================================ 计算
def design():
    assert STD, "规范取值还没填"
    import make_cad_dxf as M
    import floors_upper as FU
    import make_power_system as PS
    import power_lines as PLN
    W = M._wms()
    PL = PS.power_rows(FU)
    PV, ROWS = PL["PV"], PL["ROWS"]
    COP = PV["COP"][0]
    KX = dict((g[0], g[3]) for g in PL["GROUPS"])
    CEIL = json.load(open(os.path.join(HERE, "天车装修调整", "ceiling_items.json"), encoding="utf-8"))
    fds = {key: M.floor_data(key) for key in ORDER}

    def rooms_of(key):
        return {r["name"]: r for r in fds[key]["rooms"]}

    def r_area(r):
        return sum((q[2] - q[0]) * (q[3] - q[1]) for q in r["rects"])

    def room_at(key, x, y):
        best = None
        for r in fds[key]["rooms"]:
            if not r.get("walled") or "隔墙" in r["name"]:
                continue
            for q in r.get("rects") or []:
                if q[0] <= x <= q[2] and q[1] <= y <= q[3]:
                    a = r_area(r)
                    if best is None or a < best[0]:
                        best = (a, r["name"])
        return best[1] if best else ""

    # ---- 洁净区
    clean = []
    import injection_air as IA
    import hvac_layout as HL
    cz26 = M.clean26(W)
    x0, y0, x1, y1 = W["CEIL26"]["rects"][0]
    area = (x1-x0)*(y1-y0)
    machines = [o for o in fds[IA.FLOOR]["objs"] if o["cls"] == "mach"]
    # 只取机位、辅机、人员、围护与照明的室内负荷。冷源按一次通过的焓差另算。
    base = injection_heat(machines, ROWS, KX, PS.SUPP["AUX_SIDE"], area, 0, IA.SUPPLY*len(IA.BAYS), 0)
    industrial = IA.design(machines, base, (x0,y0+30,x1,y1+30), HL.windows()[IA.FLOOR], STD["out_wb"], COP, W["CRANE26"])
    for c in CLEAN:
        c = dict(c)
        key = c["key"]
        rs = rooms_of(key)
        c["rects"] = [q for nm in c["rooms"] if nm in rs for q in rs[nm]["rects"]]
        assert all(nm in rs for nm in c["rooms"]), (key, c["rooms"])
        c["area"], c["h"], c["cls"] = round(sum(r_area(rs[nm]) for nm in c["rooms"])), CEIL_H[key] / 1000, STD["cls_upper"]
        c["hepa"] = None
        c["cls_txt"] = "十万级（设计目标）"
        g = PLN.line_groups(fds[key])
        c["people"] = sum(ln["seats"] or 0 for ln in g["lines"] if ln["room"] in c["rooms"])
        lo, hi = STD["ach_clean"][c["cls"]]
        vol = c["area"] * c["h"]
        c["vol"], c["ach"] = vol, (lo, hi)
        c["v_lo"], c["v_hi"] = round(vol * lo, -2), round(vol * hi, -2)
        c["fresh"] = round(c["people"] * STD["fresh_clean"], -1)
        c["cool"] = round(c["area"] * PV["COOL_C"][0] / 1000.0, 1)
        clean.append(c)

    def in_clean(key, x, y):
        for c in clean:
            if c["key"] == key and any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in c["rects"]):
                return c
        return None

    # ---- 舒适性空调：匠芯配置、图上的天花机、没有天花机的房间
    import hvac_layout as HL
    comfort = HL.comfort(fds, clean, CEIL, industrial["rect"])                             # 匠芯 11-30 图上的内外机和系统；没有 hvac_jx_1130.json 时退回 11-24 版带标签的内机
    floors = OrderedDict()
    for key in ORDER:
        b, fl = key[:3], key[3:]
        units = []
        for d in comfort[key]["indoor"]:
            x, y = d["x"], d["y"]
            c = in_clean(key, x, y)
            units.append(dict(x=x, y=y, room=room_at(key, x, y), clean=c["id"] if c else None, decided=d["st"]=="取消", industrial=key==IA.FLOOR and d["st"]=="取消", no=d["no"], sys=d["sys"], hp=d["hp"], label=d["label"]))
        conf = CONF[key]
        n_in = sum(g[2] * g[4] for g in conf)
        hp = sum(g[1] * g[4] for g in conf)
        zones = []
        for r in ROWS:
            if r["bld"] == b and r["floor"] == fl and r["g"] == "G12" and r["how"][0] == "cool":
                idx = PV[r["how"][1]][0]
                zones.append(dict(name=r["name"].replace("空调预留：", ""), area=r["qty"], idx=idx, cool=round(r["qty"] * idx / 1000.0, 1), clean="无尘" in r["name"], src="用电清单"))
        if key == "26栋1F":
            zones.append(dict(name="注塑机台区（工业降温）", area=round(area,1), idx=round(industrial["thermal"]["reserve"]*1000/area),
                              cool=industrial["thermal"]["reserve"], clean=False, industrial=True, src="全新风冷源预留，折算指标"))
        have = defaultdict(int)
        for u in units:
            have[u["room"]] += 1
        noac = []
        for r in fds[key]["rooms"]:
            a = r_area(r)
            if not r.get("walled") or r.get("core") or a < 10 or have.get(r["name"]) or any(t in r["name"] for t in ("隔墙", "卫", "洗手间")):
                continue
            x, y = (r["rects"][0][0] + r["rects"][0][2]) / 2, (r["rects"][0][1] + r["rects"][0][3]) / 2
            c = in_clean(key, x, y)
            if c and c["decided"]:
                continue
            rem, est = noac_rem(r["name"])
            noac.append(dict(name=r["name"], area=round(a), pos=(x, y), rem=rem, cool=round(a * PV["COOL_N"][0] / 1000.0, 1) if est else None))
        floors[key] = dict(conf=conf, n_in=n_in, hp=hp, kw=hp * KW_PER_HP, units=units, n_plan=len(units), by_room=sorted(have.items(), key=lambda kv: (-kv[1], kv[0])),
                           n_cancel=sum(1 for u in units if u["decided"]), n_pending=sum(1 for u in units if u["clean"] and not u["decided"]),
                           zones=zones, cool=sum(z["cool"] for z in zones), noac=noac, pipes=comfort[key]["pipes"], cf=comfort[key])
    # ---- 排风
    exh = []
    heat_kw = {}
    for r in ROWS:                                                   # 老化设备的计算有功（装机 × Kx），按楼栋
        if r["g"] == "G07":
            heat_kw[r["bld"]] = heat_kw.get(r["bld"], 0.0) + (r["kw"] or 0) * (r["qty"] or 0) * dict((g[0], g[3]) for g in PL["GROUPS"])["G07"]
    for i, e in enumerate(EXH):
        e = dict(e, no=i + 1)
        rs = rooms_of(e["key"])
        if e["room"] and e["room"].startswith("@"):                     # 楼外的小房（模型 outb）
            ob = next(o for o in fds[e["key"]]["outb"] if e["room"][1:] in o["name"])
            q = ob["rect"]
            e["area"], e["pos"] = round((q[2] - q[0]) * (q[3] - q[1]), 1), ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
        elif e["room"]:
            assert e["room"] in rs, (e["key"], e["room"])
            r = rs[e["room"]]
            e["area"] = round(r_area(r), 1)
            e["pos"] = ((r["rects"][0][0] + r["rects"][0][2]) / 2, (r["rects"][0][1] + r["rects"][0][3]) / 2)
        e["basis"] = ""
        if e["ach"]:
            n = STD["ach"][e["ach"]]
            room_h = WC_MM / 1000 if e["ach"] == "wc" else H_ROOM
            flow = e["area"] * room_h * n
            e["q"] = 50 * (math.ceil(flow / 50) if e["ach"] == "wc" else round(flow / 50))
            e["basis"] = "%g ㎡ × %g m × %g 次/h" % (e["area"], room_h, n)
        elif e["heat"]:
            p = heat_kw.get(e["bld"], 0.0)
            e["q"] = int(round(3600.0 * p / (1.2 * 1.005 * STD["dt_heat"]) / 100.0) * 100)
            e["basis"] = "设备发热 %.0f kW，排风温升 %g ℃" % (p, STD["dt_heat"])
        exh.append(e)
    # ---- 布置和路由（hvac_layout）：外墙窗洞、人数、新风、排风出墙、净化风管
    win = HL.windows()
    ppl = HL.people(fds)
    V = dict(STD["vel"], hmax=HMAX)
    fas = HL.fresh_air(fds, ppl, win, V, STD["fresh_gen"])
    HL.exhaust_routes(fds, exh, win, V)
    cducts = HL.clean_ducts(fds, clean, win, W, V)
    checks = HL.louver_checks(fds, fas, exh, STD["d_louver"], STD["d_accident"])
    for c in checks:                                                 # 离新风口不够远的排风口：出墙后上翻，出口高出新风口（写进排风表备注）
        e = next(e for e in exh if "E%d" % e["no"] == c["ex"])
        e["raise"] = "离 %s 的新风口只有 %.1f m：排风管出墙后上翻，出口高出新风口 %s" % (c["fa"], c["d"], "不小于 6 m" if c["acc"] else "3 m 以上")
    # ---- 没有天花机的房间：建议增设的机型（按估算冷量靠档），外机挂最近的外墙
    for key in ORDER:
        s_ = fds[key]["shell"]
        for r in floors[key]["noac"]:
            r["sugg"] = None
            if not r["cool"]:
                continue
            hp = next((h for h in (1.5, 2, 3, 5) if h * KW_PER_HP >= r["cool"]), None)
            n = 1
            if hp is None:
                n = int(math.ceil(r["cool"] / (5 * KW_PER_HP)))
                hp = 5
            x, y = r["pos"]
            wall, dist = min((("W", x), ("E", s_["W"] - x), ("S", y), ("N", s_["D"] - y)), key=lambda t: t[1])
            r["sugg"] = dict(hp=hp, n=n, kind="壁挂机" if hp <= 2 else "天花机", wall=wall, dist=round(dist, 1),
                             out=HL.wall_xy(s_, wall, y if wall in "WE" else x, off=0.45))
    # ---- 冷凝水立管：每个室外机位置一根外墙立管，上下层位置差不多的并成一根
    risers = OrderedDict()
    for bld in ("26栋", "28栋"):
        pts = []
        for key in ORDER:
            if key[:3] != bld:
                continue
            for o in comfort[key]["outdoor"]:
                if o["st"] != "取消" and o.get("wall") in ("W", "E", "S", "N"):
                    pts.append((o["wall"], o["y"] if o["wall"] in "WE" else o["x"], key, o))
        cnt = defaultdict(int)
        for wall in "WESN":
            grp = []
            for p in sorted((p for p in pts if p[0] == wall), key=lambda p: p[1]):
                if grp and p[1] - grp[-1][-1][1] <= 1.6:
                    grp[-1].append(p)
                else:
                    grp.append([p])
            for g in grp:
                cnt[wall] += 1
                rid = "%s-NL-%s%d" % (bld[:2], wall, cnt[wall])
                s0 = sum(p[1] for p in g) / len(g)
                risers[rid] = dict(id=rid, bld=bld, wall=wall, s=round(s0, 1), floors=sorted(set(p[2][3:] for p in g)), n=len(g))
                for p in g:
                    p[3]["riser"] = rid
    # ---- 各层净空（风管能做多高）
    clear = OrderedDict()
    for key in ORDER:
        h, bm, bs = M.HEIGHTS[key]
        ch, ctxt = CEIL_H[key], CEIL_TXT[key]
        if key == "26栋1F" and cz26["none"]:                             # 12-16 洁净区不吊顶
            ch, ctxt = None, "不吊顶，板底及梁刷白色乳胶漆，机台集气与高位排热分设"
        if ch is None and key in WC_AREA:
            ch = WC_MM  # 此两层仅统计卫生间顶内空间
        top = CLEAN_TOP if key in CLEAN_KEYS else ch+GRID_DEPTH if ch else None
        clear[key] = dict(h=h, main=bm, sub=bs, ceil=ch, panel_top=top, txt=ctxt, low26=(cz26["low"] if key == "26栋1F" and cz26["none"] else None), gap_main=(bm - top) if top else None, gap_sub=(bs - top) if top else None, hmax=HMAX[key])
    return dict(M=M, W=W, PV=PV, COP=COP, industrial=industrial, clean=clean, floors=floors, exh=exh, fds=fds, win=win, ppl=ppl, fas=fas, cducts=cducts, comfort=comfort, checks=checks,
                risers=risers, clear=clear, HL=HL, cz26=cz26)


_D = None


def noceil26(t, cz):
    """保持旧调用端兼容。各房间说明现在直接按本层系统编写。"""
    return t


def get_design():
    global _D
    if _D is None:
        _D = design()
    return _D


def conf_txt(conf):
    return "；".join("%s × %d 套" % (g[0], g[4]) for g in conf)


def check():
    D = get_design()
    for key, f in D["floors"].items():
        say("== %s 匠芯：%s → 室内机 %d 台、%d 匹、名义冷量 %.0f kW；图上 %d 台（洁净区内取消 %d、等级未定 %d）" % (
            key, conf_txt(f["conf"]), f["n_in"], f["hp"], f["kw"], f["n_plan"], f["n_cancel"], f["n_pending"]))
        for z in f["zones"]:
            say("     分区 %-36s %5.0f ㎡ × %3.0f W/㎡ = %6.1f kW%s  [%s]" % (z["name"], z["area"], z["idx"], z["cool"], "（净化）" if z["clean"] else "", z["src"]))
        say("     估算冷负荷合计 %.0f kW；没有天花机的房间：%s" % (f["cool"], "、".join("%s %d㎡" % (r["name"], r["area"]) for r in f["noac"]) or "—"))
    for c in D["clean"]:
        say("-- %s %s %s：%.0f ㎡ × %.2f m，%s，换气 %g–%g 次/h → 送风 %d–%d m³/h；人数 %d（%s）→ 新风 ≥ %d m³/h；冷量约 %.0f kW；高效风口 %s" % (
            c["id"], c["key"], c["name"], c["area"], c["h"], c["cls_txt"], c["ach"][0], c["ach"][1], c["v_lo"], c["v_hi"], c["people"], c["people_src"], c["fresh"], c["cool"], c["hepa"]))
    for e in D["exh"]:
        say("E%-2d %s %-30s %-34s q=%s  %s  → %s  [%s]" % (e["no"], e["key"], e["name"], e["how"], e["q"] if e["q"] else "待定", e["basis"], e["to"], e["st"]))


# ============================================================================================ 平面图（make_fitout_set 子进程里调：RT_FS_EXT）
PLAN_LAYERS = [["暖-天花机", 5, "Continuous", 25], ["暖-取消", 8, "Continuous", 18], ["暖-待定", 30, "Continuous", 25], ["暖-冷媒管", 150, "DASHED", 18],
               ["暖-洁净区", 4, "Continuous", 9], ["暖-排风", 1, "Continuous", 30], ["暖-标注", 1, "Continuous", 13], ["暖-房间", 7, "Continuous", 13],
               ["暖-外机", 5, "Continuous", 35], ["暖-建议", 1, "DASHED", 25], ["暖-立管", 3, "Continuous", 30], ["暖-新风管", 3, "Continuous", 30],
               ["暖-排风管", 1, "Continuous", 30], ["暖-送风管", 5, "Continuous", 30], ["暖-回风管", 30, "Continuous", 25], ["暖-风口", 4, "Continuous", 18],
               ["暖-百叶", 6, "Continuous", 50], ["暖-设备", 6, "Continuous", 35], ["暖-管注", 7, "Continuous", 13]]
import injection_air as IA
PLAN_LAYERS += IA.LAYERS
PLAN_KEEP = ["稔田-产线台", "稔田-设备", "稔田-货架"]
M3 = "m3/h"                      # 图上不用上标 ³：黑体里没有这个字，会出方框
WALL_CN = {"W": "西", "E": "东", "S": "南", "N": "北"}


def _tw(s, h):
    return sum(h * (1.12 if ord(c) > 0x7F else 0.6) for c in s)


def _clean_hatch(sh, msp, key, ctx, D, scale=160):
    cz = [c for c in D["clean"] if c["key"] == key]
    for c in cz:
        poly = ctx["unary_union"]([ctx["sbox"](*q) for q in c["rects"]]).intersection(ctx["inner"]).difference(ctx["final"].buffer(0.02)).buffer(-0.06).buffer(0.06)
        ctx["hatch"](sh, msp, poly, "暖-洁净区", "ANSI31", scale, 4 if c["decided"] else 30, 0 if c["decided"] else 90)
    return cz


def _room_labels(sh, ctx, f, busy, with_ac=True):
    """房间名（+ 天花机台数 / 无天花机），躲开叉框和圆圈；小房间里躲不开就骑在最近的那个符号上，名字在上、台数在下"""
    Point = ctx["Point"]
    noac = set(r["name"] for r in f["noac"])
    for nm, p in ctx["regions"]:
        if not nm or p.area < 6:
            continue
        n = sum(1 for u in f["units"] if not u["decided"] and p.contains(Point(u["x"], u["y"])))
        tail = ""
        if with_ac:
            tail = "天花机 %d 台" % n if n else ("无天花机" if nm in noac else "")
        lay = "暖-标注" if (with_ac and nm in noac and not n) else "暖-房间"
        bx0, by0, bx1, by1 = p.bounds
        horiz = (by1 - by0) >= (bx1 - bx0)                       # 房间沿南北向长 → 字横着写（图上南北向是横的）
        span = ((by1 - by0) if horiz else (bx1 - bx0)) * 1000 - 400
        hmax = (300 if p.area > 60 else 230) if with_ac else (240 if p.area > 60 else 190)

        def fit(lines):
            h = hmax
            while max(_tw(s_, h) for s_ in lines) > span and h > 120:
                h -= 10
            return h
        one = nm + ("  " + tail if tail else "")
        lines = [one] if (not tail or _tw(one, hmax) <= span) else [nm, tail]
        h = fit(lines)
        hl = max(_tw(s_, h) for s_ in lines) / 2000.0 + 0.3
        hc = len(lines) * 0.75 * h / 1000.0 + 0.3
        c = p.representative_point()
        inner = p.buffer(-0.15)

        def clear(x, y):
            ends = [(x, y - hl * 0.9), (x, y + hl * 0.9)] if horiz else [(x - hl * 0.9, y), (x + hl * 0.9, y)]
            if not all(inner.contains(Point(*q)) for q in [(x, y)] + ends):
                return False
            for b in busy:
                da, dc = (b[1] - y, b[0] - x) if horiz else (b[0] - x, b[1] - y)
                if abs(da) < hl + 0.45 and abs(dc) < hc + 0.45:
                    return False
            return True
        cand = sorted(((da, dc) for da in (0, 1.5, -1.5, 3, -3, 4.5, -4.5, 6, -6) for dc in (0, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0)), key=lambda t: abs(t[0]) + 1.2 * abs(t[1]))
        pos = next(((c.x + (dc if horiz else da), c.y + (da if horiz else dc)) for da, dc in cand if clear(c.x + (dc if horiz else da), c.y + (da if horiz else dc))), None)
        gap = 0.0
        if pos is None:
            near = [b for b in busy if p.contains(Point(*b))]
            if near:
                pos = min(near, key=lambda b: math.hypot(c.x - b[0], c.y - b[1]))
                gap = 520.0
                if tail and len(lines) == 1:
                    lines = [nm, tail]
                    h = fit(lines)
            else:
                pos = (c.x, c.y)
        px, py = sh.P(pos[0], pos[1])
        for i, s_ in enumerate(lines):
            if len(lines) == 1:
                off = (gap + h * 0.6) if gap else 0.0
            else:
                off = (gap + h * 0.8) * (1 if i == 0 else -1)
            if horiz:
                sh.text(s_, px, py + off, h, lay)
            else:
                sh.text(s_, px - off, py, h, lay, rot=90)


def _unit_sym(sh, x, y, lay, half=0.42):
    q = [x - half, y - half, x + half, y + half]
    sh.poly(sh.rect_pts(q), lay)
    sh.poly([sh.P(q[0], q[1]), sh.P(q[2], q[3])], lay, closed=False)
    sh.poly([sh.P(q[0], q[3]), sh.P(q[2], q[1])], lay, closed=False)


def _wall_box(sh, pos, wall, length, depth, lay):
    """贴着外墙外侧的长方块（室外机、百叶）：length 沿墙，depth 垂直于墙；pos 是它的中心"""
    x, y = pos
    q = [x - depth / 2, y - length / 2, x + depth / 2, y + length / 2] if wall in "WE" else [x - length / 2, y - depth / 2, x + length / 2, y + depth / 2]
    sh.poly(sh.rect_pts(q), lay)
    return q


def _out_text(sh, s, pos, wall, off, h, lay):
    """外墙外侧的字：东、西墙外横着写（沿墙），南、北墙外竖着写"""
    x, y = pos
    if wall in "WE":
        px, py = sh.P(x + (off if wall == "E" else -off), y)
        sh.text(s, px, py, h, lay)
    else:
        px, py = sh.P(x, y + (off if wall == "N" else -off))
        sh.text(s, px, py, h, lay, rot=90)


def plan_ac(sh, msp, key, fd, ctx):
    """空调平面图：室内机、室外机、冷媒管和冷凝水管（同路由）、外墙冷凝水立管、建议增设的空调"""
    D = get_design()
    TA = ctx["TA"]
    f = D["floors"][key]
    cf = f["cf"]
    first = key == IA.FLOOR
    if first:
        cf = dict(cf, **{k:[v for v in cf[k] if v.get("st")!="取消"] for k in ("systems","outdoor")})
    cz = _clean_hatch(sh, msp, key, ctx, D)
    LAY = {"保留": "暖-冷媒管", "取消": "暖-取消", "待定": "暖-待定"}
    if cf["jx"]:
        for sy in cf["systems"]:
            for pl in sy["route"]:
                if len(pl) >= 2:
                    sh.poly([sh.P(p[0], p[1]) for p in pl], LAY[sy["st"]], closed=False)
    else:
        for a, b in f["pipes"]:
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if any(c["decided"] and any(q[0] <= mx <= q[2] and q[1] <= my <= q[3] for q in c["rects"]) for c in cz):
                continue
            sh.poly([sh.P(*a), sh.P(*b)], "暖-冷媒管", closed=False)
    for u in f["units"]:
        if u.get("industrial"):
            continue
        lay = "暖-取消" if u["decided"] else ("暖-待定" if u["clean"] else "暖-天花机")
        _unit_sym(sh, u["x"], u["y"], lay)
        px, py = sh.P(u["x"] + 0.72, u["y"])
        from ceiling_layout import ac_height
        ht = " H%d" % ac_height(key, u["no"]) if not u["decided"] and not u["no"].startswith("G") else ""
        sh.text(u["no"] + (" %g匹" % u["hp"] if u.get("hp") else "") + ht, px, py, 220, lay)
    last = {}
    for o in sorted(cf["outdoor"], key=lambda o: ((o.get("wall") or "E"), o["y"] if (o.get("wall") or "E") in "WE" else o["x"])):
        lay = {"保留": "暖-外机", "取消": "暖-取消", "待定": "暖-待定"}[o["st"]]
        wall = o.get("wall") or "E"
        _wall_box(sh, (o["x"], o["y"]), wall, 1.0, 0.42, lay)
        t = o["no"] + (" %g匹" % o["hp"] if o.get("hp") else "") + ("→" + "、".join(o["indoor"]) if o["indoor"] else "")
        s_al = o["y"] if wall in "WE" else o["x"]
        prev = last.get(wall)
        lvl = (1 - prev[1]) if (prev is not None and abs(s_al - prev[0]) < 5.5) else 0      # 挨着的两台室外机：编号错开两排写，免得字叠在一起
        last[wall] = (s_al, lvl)
        _out_text(sh, t, (o["x"], o["y"]), wall, 1.05 + lvl * 0.8, 280, lay)
    for r in D["risers"].values():                                 # 外墙冷凝水立管
        if r["bld"] != key[:3] or key[3:] not in r["floors"]:
            continue
        pos = D["HL"].wall_xy(fd["shell"], r["wall"], r["s"] + 0.9, off=0.25)
        msp.add_circle(sh.P(pos[0], pos[1]), 150, dxfattribs=dict(layer="暖-立管"))
        _out_text(sh, r["id"][3:], pos, r["wall"], 2.3, 230, "暖-立管")
    sug = [r for r in f["noac"] if r.get("sugg")]
    for r in sug:                                                  # 建议增设（待确认）
        x, y = r["pos"]
        g = r["sugg"]
        q = [x - 0.36, y - 0.36, x + 0.36, y + 0.36]
        sh.poly(sh.rect_pts(q), "暖-建议")
        sh.poly([sh.P(x, y), sh.P(g["out"][0], g["out"][1])], "暖-建议", closed=False)
        _wall_box(sh, g["out"], g["wall"], 0.8, 0.36, "暖-建议")
    busy = [(u["x"], u["y"]) for u in f["units"]] + [tuple(r["pos"]) for r in sug]
    _room_labels(sh, ctx, f, busy)
    n_ok = f["n_plan"] - f["n_cancel"] - f["n_pending"]
    n_out = len(cf["outdoor"])
    rows = []
    if n_ok:
        rows.append((("x", "暖-天花机"), "室内机（天花机）%d 台保留，编号 N；本层图上共 %d 台" % (n_ok, f["n_plan"])))
    if f["n_cancel"] and not first:
        rows.append((("x", "暖-取消"), "洁净区内的 %d 台和它们的室外机：取消，改净化空调" % f["n_cancel"]))
    if f["n_pending"]:
        rows.append((("x", "暖-待定"), "无尘车间内的 %d 台：等级定为洁净室后取消" % f["n_pending"]))
    if n_out:
        by = defaultdict(int)
        for o in cf["outdoor"]:
            by[o.get("wall") or "?"] += 1
        rows.append((("box", "暖-外机", 5.0, 2.0), "室外机 %d 台挂外墙（%s），编号 W→所带内机" % (n_out, "、".join("%s墙 %d" % (WALL_CN.get(w, w), n) for w, n in sorted(by.items())))))
    else:
        rows.append((None, "室外机位置：匠芯 11-30 图的数据还没读进来，见说明"))
    rows.append((("line", "暖-冷媒管"), "冷媒管 + 冷凝水管（同路由，匠芯图）；冷凝水坡向外墙"))
    if any(r["bld"] == key[:3] and key[3:] in r["floors"] for r in D["risers"].values()):
        rows.append((("circle", "暖-立管"), "外墙冷凝水立管 NL（每个室外机位一根，排到室外雨水沟）"))
    for c in cz:
        rows.append((("hatch", "暖-洁净区", "ANSI31", 160, 4 if c["decided"] else 30, 0 if c["decided"] else 90), "%s %s：%d ㎡，%s" % (c["id"], c["name"], c["area"], c["cls_txt"])))
    if sug:
        rows.append((("box", "暖-建议", 3.0, 3.0), "建议增设 %d 台（红虚线，按估算冷量选的匹数，待确认）" % sum(r["sugg"]["n"] for r in sug)))
    if f["noac"]:
        rows.append((None, "红字「无天花机」的房间 %d 间，见 %s-02 下表" % (len(f["noac"]), PFX)))
    notes = ["空调平面图：蓝色叉框 = 室内机（嵌入式天花机），外墙外侧的蓝色长方块 = 室外机（挂墙支架），编号 W→所带的内机；位置和连接关系照匠芯 11-30 空调布置图。"
             "灰色为取消的普通室内机。两处十万级组装车间及配套更衣区改用净化空调。",
             "青色虚线 = 冷媒管和冷凝水管（同一路由、分开保温）；冷凝水管坡向外墙，接外墙外侧的冷凝水立管 NL（绿圈），立管底部排到室外雨水沟或散水，不接污水管。",
             "红色虚线方框 = 现行布局隔出来、匠芯图上没有配机的房间建议增设的空调（匹数按估算冷量靠档，外机挂最近的外墙），要不要装、装多大待确认。"]
    own = []
    if f["n_plan"] != f["n_in"]:
        own.append("%s：图上读到室内机 %d 台，《工程量清单》按文字标签统计的是 %d 台，以匠芯更新后的空调布置图为准，清单要跟着改。" % (key, f["n_plan"], f["n_in"]))
    if first:
        IA.draw(sh, msp, D["industrial"], ducts=False)
        rows = [(("box", IA.SF, 6.0, 2.0), "SF01~04 西侧工业补风，每组16000 m3/h，箱底 H2250"),
                (("line", IA.JF), "JF01~04 每组4罩，机台接管及立管见暖施-15"),
                (None, "机台区原天花机%d台取消。辅助区保留%d台，标机面高度" % (f["n_cancel"],n_ok))] + rows[1:]
        notes = IA.notes(D["industrial"])[:2]+["辅助区室内机冷媒管单独保温，冷凝水自流。SF 每机单独排凝。"]
    from ceiling_layout import heights
    rows.insert(0, (None, heights(key)[0]))
    return notes + own, rows, dict(室内机=n_ok, 室外机=n_out, 取消=f["n_cancel"], 待定=f["n_pending"], 建议增设=len(sug), 无机房间=len(f["noac"]))


def _duct(sh, ctx, pts, width, lay):
    """风管：宽度 ≥ 0.4 m 的按实际宽度画双线，窄的画单线"""
    pts = [tuple(p) for p in pts]
    if len(pts) < 2:
        return
    if width >= 0.4:
        poly = ctx["LineString"](pts).buffer(width / 2.0, cap_style="flat", join_style="mitre")
        ctx["outline"](sh, poly, lay)
    else:
        sh.poly([sh.P(p[0], p[1]) for p in pts], lay, closed=False)


def _bank(sh, ctx, pts, size, lay):
    """按净宽分别画各根平行风管，管综用同一总包络。"""
    import hvac_layout as HL
    n = size[0] if len(size) == 3 else 1
    w = size[-2]
    if n == 1:
        return _duct(sh, ctx, pts, w/1000, lay)
    if len(pts) != 2 or (pts[0][0] != pts[1][0] and pts[0][1] != pts[1][1]):
        raise ValueError("并管须按直段拆分")
    for i in range(n):
        d = (i-(n-1)*.5)*(w+HL.BANK_SEP)/1000
        dx, dy = (d, 0) if pts[0][0] == pts[1][0] else (0, d)
        _duct(sh, ctx, [(x+dx,y+dy) for x,y in pts], w/1000, lay)


def _along_text(sh, a, b, s, h, lay, side=0.38):
    """在线段 a→b 中点旁边写字（字沿着线）"""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    if abs(a[1] - b[1]) >= abs(a[0] - b[0]):                      # 线沿 ly → 图上是横的
        px, py = sh.P(mx + side, my)
        sh.text(s, px, py, h, lay)
    else:
        px, py = sh.P(mx, my + side)
        sh.text(s, px, py, h, lay, rot=90)


def _longest(pts):
    return max(zip(pts, pts[1:]), key=lambda ab: math.dist(ab[0], ab[1]))


def plan_duct(sh, msp, key, fd, ctx):
    """通风及净化风管平面图：新风机、新风百叶、新风管和送风口；排风路由、排风百叶、补风百叶；净化机组、送回风总管和支管、高效送风口、回风口"""
    D = get_design()
    HL = D["HL"]
    TA = ctx["TA"]
    f = D["floors"][key]
    cz = _clean_hatch(sh, msp, key, ctx, D, scale=260)
    rows = []
    busy = []
    # ---- 新风
    fas = [x for x in D["fas"] if x["key"] == key]
    for fa in fas:
        ux, uy = fa["unit"]
        sh.poly(sh.rect_pts([ux - 0.45, uy - 0.6, ux + 0.45, uy + 0.6]), "暖-设备")
        px, py = sh.P(ux, uy)
        sh.text(fa["id"], px, py - 1000, 260, "暖-设备")
        lv = fa["louver"]
        w = lv["size"][0] / 1000.0
        _wall_box(sh, lv["pos"], lv["wall"], w, 0.3, "暖-百叶")
        _out_text(sh, "%s 新风百叶 %s" % (fa["id"][3:], HL.size_txt(lv["size"])), lv["pos"], lv["wall"], 0.95, 260, "暖-新风管")
        sh.poly([sh.P(lv["pos"][0], lv["pos"][1]), sh.P(ux, lv["pos"][1] if lv["wall"] in "WE" else uy), sh.P(ux, uy)], "暖-新风管", closed=False)
        sh.poly([sh.P(ux, uy), sh.P(fa["runs"][0]["pts"][0][0], fa["runs"][0]["pts"][0][1])], "暖-新风管", closed=False)
        for run in fa["runs"]:
            for d0, d1, q, sz in run["secs"]:
                seg = HL.cut(run["pts"], d0, d1)
                _duct(sh, ctx, seg, sz[0] / 1000.0, "暖-新风管")
                a, b = _longest(seg)
                if math.dist(a, b) > 2.6 and q >= 1:
                    _along_text(sh, a, b, "%s  %d" % (HL.size_txt(sz), round(q, -1)), 250, "暖-管注", side=max(0.48, sz[0] / 2000.0 + 0.32))
        for o in fa["outlets"]:
            q_ = [o["pos"][0] - 0.2, o["pos"][1] - 0.2, o["pos"][0] + 0.2, o["pos"][1] + 0.2]
            sh.poly(sh.rect_pts(q_), "暖-风口")
            sh.poly([sh.P(q_[0], q_[1]), sh.P(q_[2], q_[3])], "暖-风口", closed=False)
        busy += [tuple(fa["unit"])] + [tuple(o["pos"]) for o in fa["outlets"]]
        rows.append((("box", "暖-设备", 4.0, 2.4), "%s %s：%d %s，送风口 %d 个，%s墙新风百叶 %s" % (
            fa["id"], fa["name"].split("（")[0], fa["q"], M3, len(fa["outlets"]), WALL_CN[lv["wall"]], HL.size_txt(lv["size"]))))
    # ---- 排风
    mine = [e for e in D["exh"] if e["key"] == key]
    for e in mine:
        c = sh.P(e["pos"][0], e["pos"][1])
        msp.add_circle(c, 330, dxfattribs=dict(layer="暖-排风"))
        sh.text("E%d" % e["no"], c[0], c[1], 260, "暖-排风", align=TA.MIDDLE_CENTER)
        busy.append(tuple(e["pos"]))
        if not e.get("path"):
            continue
        _duct(sh, ctx, e["path"][:2] if e.get("neck") else e["path"], HL.bank_width(e["size"])/1000 if e.get("size") else .0, "暖-排风管")
        if e.get("neck"):
            _duct(sh,ctx,e["path"][1:],e["neck"]["width"]/1000,"暖-排风管")
        lv = e["louver"]
        w = (lv["size"][0] / 1000.0) if lv["size"] else 0.5
        _wall_box(sh, lv["pos"], lv["wall"], w, 0.3, "暖-百叶")
        _out_text(sh, "E%d 排风百叶 %s" % (e["no"], HL.size_txt(lv["size"]) if lv["size"] else "待定"), lv["pos"], lv["wall"], 0.95, 260, "暖-排风")
        a, b = _longest(e["path"])
        if math.dist(a, b) > 2.5 and e["size"]:
            _along_text(sh, a, b, "%s  %d" % (HL.size_txt(e["size"]), e["q"]), 250, "暖-管注", side=0.48)
        if e.get("makeup_louver"):
            ml = e["makeup_louver"]
            _wall_box(sh, ml["pos"], ml["wall"], ml["size"][0] / 1000.0, 0.3, "暖-百叶")
            _out_text(sh, "E%d 补风百叶 %s" % (e["no"], HL.size_txt(ml["size"])), ml["pos"], ml["wall"], 0.95, 260, "暖-新风管")
        if e.get("neck"):
            rows.append((None,"E16 口面2800，梁间3150～3410，窗接2940～3080，详GD-14"))
        elif e.get("ach") == "wc":
            rows.append((None, "卫生间排风口面 H%d，风管含支架底 H%d，风机梁间下检修" % (WC_MM, e["under"])))
        rows.append((("circle", "暖-排风"), "E%d %s：%s，风管 %s，%s墙百叶 %s%s" % (
            e["no"], e["short"], ("%d %s" % (e["q"], M3)) if e["q"] else "风量待定", HL.size_txt(e["size"]) if e["size"] else "待定", WALL_CN[lv["wall"]],
            HL.size_txt(lv["size"]) if lv["size"] else "待定", "（待确认）" if e["st"] != "定" else "")))
    for e in mine:
        if not e.get("path"):
            rows.append((("circle", "暖-排风"), "E%d %s：%s（待确认）" % (e["no"], e["short"], e["how"])))
    # ---- 净化空调
    for c in cz:
        cd = D["cducts"][c["id"]]
        for p in cd["hepa"]:
            sh.poly(sh.rect_pts([p[0] - 0.3, p[1] - 0.3, p[0] + 0.3, p[1] + 0.3]), "暖-风口")
        import ceiling_layout as CL
        if c["rooms"]:
            for code, q in CL.returns(D, key):
                sh.poly(sh.rect_pts(q), "暖-回风管")
                sh.text(code, *sh.P(q[0]+.2, q[1]+.6), 180, "暖-管注")
            rows.append((("box", "暖-回风管", 5, 1.7), "R 回风柱 %d 根 1200×400，柱通顶接回风管，百叶1100×900 底150，前净600" % cd["n_ret"]))
        else:
            for p in cd["ret"]:
                msp.add_circle(sh.P(*p), 170, dxfattribs=dict(layer="暖-回风管"))
        for run in cd["tails"]:
            _bank(sh, ctx, run["seg"], run["size"], "暖-送风管")
        for st in cd["stubs"]:
            sh.poly([sh.P(p[0], p[1]) for p in st], "暖-送风管", closed=False)
        for ex in cd["extra"]:
            sh.poly([sh.P(p[0], p[1]) for p in ex], "暖-回风管", closed=False)
        for u in cd["units"]:
            hw = u["head_size"][1] / 1000.0 * u["head_size"][0]
            _duct(sh, ctx, u["head"], hw, "暖-送风管")
            if u["link"]:
                _duct(sh, ctx, u["link"], hw, "暖-送风管")
            a, b = _longest(u["head"])
            _along_text(sh, a, b, "送风总管 %s  %d" % (HL.size_txt(u["head_size"]), round(u["q"], -2)), 280, "暖-管注", side=hw / 2 + 0.4)
            for i, la in enumerate(u["lat"]):
                _bank(sh, ctx, la["seg"], la["size"], "暖-送风管")
                if i % 2 == 0:
                    a, b = la["seg"]
                    _along_text(sh, a, b, "%s  %d" % (HL.size_txt(la["size"]), round(la["q"], -1)), 240, "暖-管注", side=0.65)
            rw = u["rhead_size"][1] / 1000.0 * u["rhead_size"][0]
            _duct(sh, ctx, u["rhead"], rw, "暖-回风管")
            if u.get("rlink"):
                _duct(sh, ctx, u["rlink"], rw, "暖-回风管")
            a, b = _longest(u["rhead"])
            _along_text(sh, a, b, "回风总管 %s" % HL.size_txt(u["rhead_size"]), 280, "暖-管注", side=-(rw / 2 + 0.5) if cd["axis"] == "y" else rw / 2 + 0.35)
            for r in u["rlat"]:
                _bank(sh, ctx, r["seg"], r["size"], "暖-回风管")
                if math.dist(*r["seg"]) > 6:
                    _along_text(sh, *r["seg"], "回 " + HL.size_txt(r["size"]), 205, "暖-管注", side=0)
            ax_, ay_ = u["ahu"]
            sh.poly(sh.rect_pts([ax_ - 1.1, ay_ - 2.0, ax_ + 1.1, ay_ + 2.0]), "暖-设备")
            px, py = sh.P(ax_, ay_)
            sh.text(u["id"], px, py, 280, "暖-设备")
            rows.append((("box", "暖-设备", 5.0, 2.4), "%s：送风 %d %s，总管 %s，送风口 %d 个；机组在%s" % (
                u["id"], round(u["q"], -2), M3, HL.size_txt(u["head_size"]), u["n"], u["where"].split("，")[0].split("（")[0])))
        busy += [tuple(p) for p in cd["hepa"]]
    _room_labels(sh, ctx, f, busy, with_ac=False)
    rows.append((("line", "暖-新风管"), "绿 = 新风管，红 = 排风管，蓝 = 净化送风，橙 = 净化回风；管旁的字 = 宽×高 风量"))
    notes = ["通风及净化风管平面图：按桥架和灯具避让。原喷淋保留，施工前复测并核梁位、遮挡和检修净距；管旁的字 = 宽 × 高（mm）和风量（%s）。"
             "新风百叶、排风百叶尽量开在现有窗洞的上部（拆上部窗扇，做百叶和保温封板），窗洞对不上的在墙上新开洞，开洞避开梁、柱并经结构确认。" % M3,
             "新风机吊装在靠外墙的吊顶内或梁下，带粗效、中效过滤和冷却段；送风口用方形散流器，支管接散流器用软管（不超过 2 m）。排风机装在排风点附近的吊顶内或墙上，出墙处做防雨百叶和防虫网。",
             noceil26("净化空调：机组位置、总管和支管是方案；总管不放在洁净吊顶内（梁下净空不够），支管顺着梁间走。组装区按换气上限初排。按热平衡复核。", D["cz26"])]
    stat = dict(新风系统=len(fas), 送风口=sum(len(x["outlets"]) for x in fas), 排风点=len(mine), 净化机组=sum(len(D["cducts"][c["id"]]["units"]) for c in cz))
    from ceiling_layout import heights
    rows.insert(0, (None, heights(key)[1]))
    if key == IA.FLOOR:
        air = D["industrial"]
        IA.draw(sh,msp,air)
        stat = dict(工业补风=len(air["banks"]), 集气罩=len(air["taps"]), 排热口=len(air["mouths"]), 辅助排风点=len(mine))
        rows = [(("box", IA.SF, 5, 1.8), "SF01~04 工业降温补风  4×16000  喷口 H2250~3100"),
                (("line", IA.JF), "JF01~04 机罩16处  各800  合计12800  总管底 H4560"),
                (("line", IA.PF), "PF01~04 高位排热  8口×6400  合计51200  底 H4790"),
                (None,"管旁标系统、宽×高、风量 m3/h 及安装包络底 H（mm）"),
                (None,"支管在供料架上方，A排 H2810~2950  B排 H3020~3160"),
                (None,"工业补风不循环。西墙引出转屋面，废气分流治理后排放"),
                (None,"注塑机台不做整间洁净度验收。保留隔墙、风淋、货淋和更衣")] + rows[1:-1]
        notes = IA.notes(air)
    elif not cz:
        rows[-1] = (("line", "暖-新风管"), "新风管绿色，排风管红色。管旁标宽×高和风量")
        notes = notes[:2]
    return notes, rows, stat


# ============================================================================================ 系统图册
def conf_short(conf):
    return "；".join("%d 匹%s × %d 套" % (g[1], "一拖二" if g[2] == 2 else "一拖一", g[4]) for g in conf)


FAN_STEPS = [250, 350, 500, 800, 1000, 1500, 2000, 2500, 3000, 4000, 5000, 6000, 8000, 10000]


def injection_heat(machines, rows, kx, aux_side, area, fresh, volume, index):
    """分解注塑区负荷初筛。已含新风的面积法仅作对照。未实测前不用装机代替散热。"""
    import make_power_system as ps
    ratings = ps.machine_ratings(rows)
    kw = {}
    for o in machines:
        tag, name = o["name"].split(" ", 1)
        ton = name.split()[-1]
        w = ratings.get(name, ratings.get(ton))
        if not w:
            w = ps.SUPP["MACH_KW"][ton][0]
        kw[tag] = w
    machine = sum(kw.values()) * kx["G01"]
    aux = len(kw) * aux_side * kx["G04"]
    # 仅为比选的输入。照明按 10 W/㎡、围护按 35 W/㎡、人均显热 75 W，潜热 55 W。
    # 风机按风量、900 Pa 和总效率 60% 估算，按风机热量全进入送风计。
    known = dict(aux=aux, light=area*.010, envelope=area*.035, people=len(kw)*.075)
    latent = len(kw)*.055
    fan = volume / 3600 * 900 / .60 / 1000
    outside = fa_cool(fresh)
    capacity = 1.20 * 1.005 * volume / 3600 * 10  # 室温26、送风16，房间显冷量
    cases = []
    for frac in (.30, .60, 1.0):
        sensible = sum(known.values()) + machine * frac
        cases.append(dict(frac=frac, sensible=sensible, flow=math.ceil(3600*sensible/1.206/10),
                          coil=sensible + latent + outside + fan, short=max(0, sensible-capacity)))
    return dict(kw=kw, machine=machine, loads=known, fresh=outside, latent=latent, fan=fan,
                capacity=capacity, cases=cases, index=area*index/1000,
                reserve=math.ceil(max(area*index/1000, cases[-1]["coil"])/10)*10)


def fa_cool(q):
    """新风冷负荷 kW：室外按深圳夏季空调计算干、湿球温度，室内按 STD 的假设；焓差法"""
    def h_sat(t):                                               # 饱和空气焓 kJ/kg（101.325 kPa）
        pws = 0.61094 * math.exp(17.625 * t / (t + 243.04))
        w = 0.622 * pws / (101.325 - pws)
        return 1.006 * t + w * (2501.0 + 1.86 * t), pws
    h_o, _p = h_sat(STD["out_wb"])                              # 室外空气的焓 ≈ 湿球温度下饱和空气的焓
    _h, pws = h_sat(STD["room_t"])
    pw = pws * STD["room_rh"] / 100.0
    w = 0.622 * pw / (101.325 - pw)
    h_r = 1.006 * STD["room_t"] + w * (2501.0 + 1.86 * STD["room_t"])
    return 1.2 * q / 3600.0 * (h_o - h_r)


def materials(D):
    """主要设备材料表：[(名称, 规格, 单位, 数量, 备注)]；风管长度按图示路由量的，只够估价"""
    HL = D["HL"]
    rows = []
    od, idr = defaultdict(int), defaultdict(int)
    n_od_cancel = n_id_cancel = n_id_pend = 0
    for key in ORDER:
        cf = D["floors"][key]["cf"]
        for o in cf["outdoor"]:
            if o["st"] == "取消":
                n_od_cancel += 1
            else:
                od[("%g 匹" % o["hp"]) if o.get("hp") else "匹数图上没写"] += 1
        for u in D["floors"][key]["units"]:
            if u["decided"]:
                n_id_cancel += 1
            else:
                idr[("%g 匹" % u["hp"]) if u.get("hp") else "匹数图上没写"] += 1
                n_id_pend += 1 if u["clean"] else 0
    for k, n in sorted(od.items()):
        rows.append(("变频室外机（挂墙）", k, "台", n, "匠芯 11-30 图；含支架、减振"))
    for k, n in sorted(idr.items()):
        rows.append(("嵌入式天花机（室内机）", k, "台", n, "匠芯 11-30 图" + ("；其中 %d 台在无尘车间内，定为洁净室后取消" % n_id_pend if n_id_pend else "")))
    if n_id_cancel or n_od_cancel:
        rows.append(("取消的原空调（两类车间）", "室内机 %d 台、室外机 %d 台" % (n_id_cancel, n_od_cancel), "—", "—", "注塑改工业降温，组装改净化"))
    rows.extend(IA.materials(D["industrial"]))
    sg = defaultdict(int)
    for key in ORDER:
        for r in D["floors"][key]["noac"]:
            if r.get("sugg"):
                sg["%g 匹%s（含室外机）" % (r["sugg"]["hp"], r["sugg"]["kind"])] += r["sugg"]["n"]
    for k, n in sorted(sg.items()):
        rows.append(("建议增设的空调", k, "套", n, "待确认"))
    rows.append(("外墙冷凝水立管", "UPVC DN32", "根", len(D["risers"]), "每个室外机位一根，底部排到室外雨水沟"))
    fa = defaultdict(int)
    for f in D["fas"]:
        fa[next(v for v in FAN_STEPS if v >= f["q"])] += 1
    for k, n in sorted(fa.items()):
        rows.append(("吊顶式新风机（带粗、中效过滤和冷却段）", "%d %s" % (k, M3), "台", n, "风量档靠上取"))
    rows.append(("方形散流器（新风送风口）", "约 450 %s / 个" % M3, "个", sum(len(f["outlets"]) for f in D["fas"]), "带调节阀"))
    ex = [e for e in D["exh"] if e.get("path")]
    rows.append(("排风机", "见排风一览表", "台", len(ex), "其中风量待定 %d 处；防爆的 %d 处待消防设计定" % (sum(1 for e in ex if not e["q"]), sum(1 for e in ex if e.get("ach") == "accident"))))
    lv = defaultdict(int)
    for f in D["fas"]:
        lv[("新风百叶", HL.size_txt(f["louver"]["size"]))] += 1
    for e in ex:
        if e["louver"]["size"]:
            lv[("排风百叶", HL.size_txt(e["louver"]["size"]))] += 1
        if e.get("makeup_louver"):
            lv[("补风百叶", HL.size_txt(e["makeup_louver"]["size"]))] += 1
    for (nm, sz), n in sorted(lv.items()):
        rows.append((nm + "（防雨、带防虫网）", sz, "个", n, "优先装在现有窗洞上部"))
    for cid, cd in D["cducts"].items():
        for u in cd["units"]:
            rows.append(("组合式净化空调机组 " + u["id"], "送风约 %d %s，新风不小于 %d %s" % (round(u["q"], -2), M3, u["q_fresh"], M3), "台", 1, u["where"]))
        rows.append(("高效送风口（%s）" % cid, "约 %d %s / 个" % (round(cd["q_out"], -1), M3), "个", cd["n_out"], "室内侧检漏及更换，箱体及接头总高≤300"))
        rows.append(("回风口 / 回风柱（%s）" % cid, "低位回风", "处", cd["n_ret"], "模型里的位置" if cd["mode"] == "model" else "R柱1200×400，前留600，设可拆洗百叶"))
    duct = defaultdict(float)
    for f in D["fas"]:
        for run in f["runs"]:
            for d0, d1, q, sz in run["secs"]:
                duct[("新风管", HL.size_txt(sz))] += d1 - d0
    for e in ex:
        if e["size"]:
            if e.get("neck"):
                duct[("排风管",HL.size_txt(e["size"]))] += round(math.dist(*e["path"][:2]),2)
                duct[("转接箱及窗端短接","700×100")] += round(math.dist(*e["path"][1:]),2)
            else:
                duct[("排风管", HL.size_txt(e["size"]))] += e["len"]
    for cid, cd in D["cducts"].items():
        for run in cd["tails"]:
            duct[("净化末端接管",HL.size_txt(run["size"]))] += HL.poly_len(run["seg"])
        for u in cd["units"]:
            duct[("净化送风总管", HL.size_txt(u["head_size"]))] += HL.poly_len(u["head"]) + (HL.poly_len(u["link"]) if u["link"] else 0)
            duct[("净化回风总管", HL.size_txt(u["rhead_size"]))] += HL.poly_len(u["rhead"]) + (HL.poly_len(u["rlink"]) if u.get("rlink") else 0)
            for la in u["lat"]:
                duct[("净化送风支管", HL.size_txt(la["size"]))] += HL.poly_len(la["seg"])
            for r in u["rlat"]:
                duct[("净化回风支管", HL.size_txt(r["size"]))] += HL.poly_len(r["seg"])
    for (nm, sz), L in sorted(duct.items()):
        rows.append((nm + "（镀锌钢板）", sz, "m", int(round(L)), "图上量的水平长度，不含竖管、弯头和软接"))
    return rows


def build_sheets(D, recs_ac, recs_duct, path):
    import rt_sheets as RS
    HL = D["HL"]
    bk = RS.Book(DATE, "暖通", layers=(("暖-风管", 5, 35), ("暖-冷媒", 5, 25), ("暖-回风", 3, 35), ("暖-排风", 1, 30), ("暖-新风", 4, 30)))
    TA, T, L, R = bk.TA, bk.T, bk.L, bk.R
    floors, clean, exh = D["floors"], D["clean"], D["exh"]
    sheets = [("%s-00" % PFX, "图纸目录", "—"), ("%s-01" % PFX, "设计说明", "—"), ("%s-02" % PFX, "空调负荷对照表", "—"),
              ("%s-03" % PFX, "舒适性空调系统图", "—"), ("%s-04" % PFX, "净化空调系统原理图", "—"), ("%s-05" % PFX, "排风一览表", "—"),
              ("%s-06" % PFX, "新风系统表", "—"), ("%s-07" % PFX, "主要设备材料表", "—"), ("%s-08" % PFX, "安装说明和净空表", "—")]
    assert len(sheets) == PLAN_NO0
    for recs, no0, nm in ((recs_ac, PLAN_NO0, "空调平面图"), (recs_duct, PLAN_NO1, "通风及净化风管平面图")):
        for i, key in enumerate(ORDER):
            rec = next((r for r in recs if r["key"] == key), None)
            sheets.append(("%s-%02d" % (PFX, no0 + i), rec["title"] if rec else "%s%s%s" % (key[:3], CN_FLOOR[key[3:]], nm), "1:160"))
    has_jx = any(f["cf"]["jx"] for f in floors.values())

    # ---- 00 目录
    bk.index(bk.sheet(*sheets[0][:2]), "空调通风系统图（暖施）· 图纸目录", sheets, [
        "本套按现行布局出，用来给施工单位报价、备料和深化；冷量、风量是按面积指标和换气次数估的，风管已作初步管综，仍需实测梁位，",
        "图签的设计、校对、审核、审定和出图章留空，须经有资质的暖通设计单位复核、签字、盖章后才能作为施工依据。带「待确认」的是假设或没定的。",
        "配套：《装修全套图（补充）》装施-32～37 空调布置图、《配电系统图》电施（空调配电箱）、《给排水系统图》水施（冷凝水）、《空调通风一览表》xlsx。",
        "本套不含：消防排烟和防烟（见消防图）、注塑冷却水和压缩空气等工艺管道。室内外机的位置和连接照匠芯 11-30 空调布置图；新风、排风、净化风管是本套按现行布局排的方案。"])

    # ---- 01 设计说明
    tot_hp = sum(f["hp"] for f in floors.values())
    paras = [("h", "一、范围和依据"),
             ("p", "本套是 %s %s 的空调通风施工图底稿：负荷对照、舒适性空调系统、净化空调原理、排风、新风、设备材料、安装说明，和各层空调平面图、通风及净化风管平面图，共 %d 张。" % (
                 RS.OWNER, RS.PROJECT, len(sheets))),
             ("p", "匠芯的空调配置取 %s：两栋共 %d 套、%d 匹，全部是变频天花机，没有净化空调、新风和排风。室内机、室外机的位置和连接关系%s。" % (
                 SRC_CONF, sum(g[4] for f in floors.values() for g in f["conf"]), tot_hp,
                 "从匠芯 11-30 空调布置图上逐台读出来（室外机挂在外墙上）" if has_jx else "取匠芯 11-24 空调布置图（只读到带文字标签的内机）")),
             ("p", "房间、面积按现行模型；冷负荷指标取《用电负荷测算》的参数（普通车间 %g、无尘车间 %g、仓库 %g W/㎡，经验范围下限），和《设备清单及用电》、电施是同一套数。"
                   "外墙窗洞取装修公司实测原始平面；吊顶和梁底标高取《各层高度控制表》。" % (D["PV"]["COOL_N"][0], D["PV"]["COOL_C"][0], D["PV"]["COOL_W"][0])),
             ("h", "二、算法和取值")]
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["rules"] + STD["rules2"])]
    paras.append(("h", "三、安全和卫生要求"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["safety"])]
    paras.append(("h", "四、对照下来的主要问题"))
    k = 0
    for key, f in floors.items():
        k += 1
        t = "%s：匠芯 %d 匹、名义冷量约 %.0f kW，估算冷负荷约 %.0f kW" % (key, f["hp"], f["kw"], f["cool"])
        if f["n_plan"] != f["n_in"]:
            t += "；图上读到室内机 %d 台，清单按标签统计是 %d 台" % (f["n_plan"], f["n_in"])
        if f["n_cancel"]:
            t += "；%d 台落在洁净区里要取消" % f["n_cancel"]
        if f["n_pending"]:
            t += "；%d 台落在无尘车间里，定为洁净室后取消" % f["n_pending"]
        if f["noac"]:
            t += "；没有天花机的房间 %d 间（见 %s-02）" % (len(f["noac"]), PFX)
        paras.append(("p", "%d. %s。" % (k, t)))
    for c in D["checks"]:
        k += 1
        paras.append(("p", "%d. %s 的新风百叶和 E%s 的排风百叶在同一层相距 %.1f m，小于 %g m%s，位置挪不开：E%s 的排风管出墙后上翻，出口高出新风口 %s。" % (
            k, c["fa"], c["ex"][1:], c["d"], c["lim"], "（事故排风）" if c["acc"] else "", c["ex"][1:], "不小于 6 m" if c["acc"] else "3 m 以上（GB 50736-2012 第 6.3.1 条条文说明）")))
    paras.append(("h", "五、假设和待确认"))
    k = 0
    for c in clean:
        k += 1
        paras.append(("p", "%d. %s %s：%s。" % (k, c["id"], c["name"], c["note"])))
    for e in exh:
        if e["st"] != "定":
            k += 1
            paras.append(("p", "%d. E%d %s %s：%s。" % (k, e["no"], e["key"], e["short"], e["note"])))
    paras.append(("h", "六、平面图（%s～%s）" % (sheets[PLAN_NO0][0], sheets[-1][0])))
    seen = []
    for r in list(recs_ac) + list(recs_duct):
        for t in r["notes"]:
            if t not in seen:
                seen.append(t)
    paras += [("p", t) for t in seen]
    paras.append(("h", "七、要暖通设计单位补的"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["todo"])]
    fh, ok = bk.flow(bk.sheet(*sheets[1][:2]), "空调通风系统图（暖施）设计说明", paras)
    say("  设计说明字号 %.1f mm%s" % (fh, "" if ok else "（放不下！）"))

    # ---- 02 空调负荷对照表
    x0, y0, x1, y1 = bk.sheet(*sheets[2][:2])
    T("空调负荷对照表（估算冷负荷 和 匠芯 11-30 配置）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows = []
    for key, f in floors.items():
        for i, z in enumerate(f["zones"]):
            rows.append([key if i == 0 else "", z["name"], "%.0f" % z["area"], "%g" % z["idx"], "%.1f" % z["cool"], "工业降温" if z.get("industrial") else "净化空调" if z["clean"] else "舒适性空调", z["src"], "", "", "", ""])
        ratio = f["kw"] / f["cool"] if f["cool"] else 0
        concl = []
        if f["n_cancel"]:
            concl.append(("注塑区 %d 台取消" if key==IA.FLOOR else "洁净区 %d 台取消") % f["n_cancel"])
        if f["n_pending"]:
            concl.append("无尘车间 %d 台待定" % f["n_pending"])
        if f["noac"]:
            concl.append("%d 间房没有机" % len(f["noac"]))
        concl.append("名义冷量是估算负荷的 %d%%" % round(ratio * 100))
        rows.append(["%s 小计" % key, "匠芯：" + conf_short(f["conf"]), "", "", "%.1f" % f["cool"], "", "", "%d" % f["n_in"], "%d" % f["hp"], "%.0f" % f["kw"], "；".join(concl)])
    yb = bk.table(x0, x1, y1 - 9, ["楼层", "分区 / 匠芯配置", "面积 ㎡", "指标 W/㎡", "冷负荷 kW", "空调方式", "依据", "室内机 台", "匹数", "名义冷量 kW", "对照结论"],
                  [22, 100, 15, 16, 18, 22, 24, 17, 12, 20, 92], rows, rh=5.8, left=(1, 10), red=lambda r: "小计" in r[0], maxlines=1)
    T("注塑区按机台热平衡比选预留，其他区按面积指标估算。名义冷量按 1 匹 ≈ %g kW 估，以所报机型铭牌为准。红字行 = 各层小计和匠芯的配置（台数、匹数按清单）。" % KW_PER_HP, x0, yb - 4.5, 2.3,
      maxw=x1 - x0)
    T("对照只说明量级：匠芯的天花机冷量明显低于按指标估的负荷，而且不带新风（新风冷负荷见 %s-06）；洁净区和无尘车间不能用普通天花机代替净化空调。十万级车间面积与 %s-04 一致，按组装车间及配套更衣区合计。" % (PFX, PFX),
      x0, yb - 8.3, 2.3, maxw=x1 - x0)
    yt = yb - 17
    T("现行布局里没有天花机的房间，和建议增设的空调（待确认）", (x0 + x1) / 2, yt + 3.4, 3.4, TA.MIDDLE_CENTER)
    rooms = [(key, r) for key, f in floors.items() for r in f["noac"]]
    half = (len(rooms) + 1) // 2
    wcol = (x1 - x0 - 6) / 2.0
    rh2 = min(5.6, (yt - y0 - 10) / (half + 1.0))
    ybs = []
    for k, part in enumerate((rooms[:half], rooms[half:])):
        xa = x0 + k * (wcol + 6)
        ybs.append(bk.table(xa, xa + wcol, yt, ["楼层", "房间", "面积 ㎡", "估算冷量 kW", "建议增设", "备注"], [16, 36, 13, 18, 36, 64],
                            [[key, r["name"], "%d" % r["area"], ("%.1f" % r["cool"]) if r["cool"] else "—",
                              ("%g 匹%s × %d，外机挂%s墙" % (r["sugg"]["hp"], r["sugg"]["kind"], r["sugg"]["n"], WALL_CN[r["sugg"]["wall"]])) if r.get("sugg") else "—", r["rem"]]
                             for key, r in part], rh=rh2, left=(1, 4, 5), maxlines=1) if part else yt)
    T("估算冷量 = 面积 × %g W/㎡；建议的匹数按估算冷量靠档（1 匹 ≈ %g kW），是给报价用的，装不装、装多大待确认。「—」= 不按普通空调算的房间（见备注）。" % (D["PV"]["COOL_N"][0], KW_PER_HP),
      x0, min(ybs) - 4.5, 2.3, maxw=x1 - x0)

    # ---- 03 舒适性空调系统图
    x0, y0, x1, y1 = bk.sheet(*sheets[3][:2])
    T("舒适性空调系统图（变频天花机，匠芯 11-30 配置）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    top, bot = y1 - 13, y0 + 11
    fls = ["3F", "2F", "1F"]
    hb = (top - bot) / len(fls)
    colw = (x1 - x0 - 14) / 2.0
    L([(x0, top), (x1, top)], "图-分层")
    for i, fl in enumerate(fls):
        L([(x0, top - (i + 1) * hb), (x1, top - (i + 1) * hb)], "图-分层")
        T(CN_FLOOR[fl], x0 + 1, top - i * hb - 2.0, 3.0, TA.TOP_LEFT)
    for ci, bld in enumerate(("26栋", "28栋")):
        xa = x0 + 14 + ci * colw
        T(bld, xa + colw / 2, top + 2.8, 3.2, TA.MIDDLE_CENTER, "图-箱")
        if ci:
            L([(xa - 2, bot), (xa - 2, top)], "图-分层")
        for i, fl in enumerate(fls):
            key = bld + fl
            f = floors[key]
            cf = f["cf"]
            yy = top - i * hb - 3.0
            for nm, hp_o, n_i, hp_i, sets in f["conf"]:
                gh = 15.0 if n_i == 2 else 9.0
                ym = yy - gh / 2
                R(xa + 2, ym - 3.4, xa + 36, ym + 3.4, "图-箱")
                T("室外机 %d 匹" % hp_o, xa + 19, ym, 2.4, TA.MIDDLE_CENTER)
                if n_i == 2:
                    L([(xa + 36, ym), (xa + 48, ym)], "暖-冷媒")
                    L([(xa + 48, ym - 3.8), (xa + 48, ym + 3.8)], "暖-冷媒")
                    T("分歧管", xa + 42, ym + 1.7, 1.7, TA.MIDDLE_CENTER, "图-表格")
                    for s_ in (3.8, -3.8):
                        bk.arrow((xa + 48, ym + s_), (xa + 58, ym + s_), "暖-冷媒")
                        R(xa + 58, ym + s_ - 3.0, xa + 98, ym + s_ + 3.0, "图-箱")
                        T("室内机 %d 匹天花机" % hp_i, xa + 78, ym + s_, 2.3, TA.MIDDLE_CENTER)
                else:
                    bk.arrow((xa + 36, ym), (xa + 58, ym), "暖-冷媒")
                    T("冷媒管", xa + 47, ym + 1.7, 1.7, TA.MIDDLE_CENTER, "图-表格")
                    R(xa + 58, ym - 3.0, xa + 98, ym + 3.0, "图-箱")
                    T("室内机 %d 匹天花机" % hp_i, xa + 78, ym, 2.3, TA.MIDDLE_CENTER)
                T("× %d 套（%s），名义冷量约 %.0f kW" % (sets, "一拖二" if n_i == 2 else "一拖一", hp_o * sets * KW_PER_HP), xa + 102, ym, 2.4, TA.MIDDLE_LEFT, maxw=colw - 106)
                yy -= gh
            where = "、".join("%s %d" % (n_ or "大厅（未隔断区）", c_) for n_, c_ in f["by_room"])
            info = ["清单合计：室内机 %d 台、%d 匹，名义冷量约 %.0f kW；估算冷负荷约 %.0f kW" % (f["n_in"], f["hp"], f["kw"], f["cool"]),
                    "图上室内机 %d 台：%s" % (f["n_plan"], where)]
            if cf["jx"]:
                by = defaultdict(int)
                for o in cf["outdoor"]:
                    by[o.get("wall") or "?"] += 1
                info.append("图上室外机 %d 台，挂外墙：%s；每个室外机位一根外墙冷凝水立管" % (len(cf["outdoor"]), "、".join("%s墙 %d" % (WALL_CN.get(w, w), n) for w, n in sorted(by.items()))))
            info.append("电源：%s（电施）；每台室外机单独一路" % AK_BOX[key])
            warn = []
            if f["n_plan"] != f["n_in"]:
                warn.append("图上 %d 台，清单 %d 台，对不上：以匠芯更新后的图为准" % (f["n_plan"], f["n_in"]))
            if f["n_cancel"]:
                warn.append("注塑机台区原内机%d台取消，改工业降温，见暖施-15" % f["n_cancel"] if key==IA.FLOOR
                            else "十万级组装区取消%d台，改净化空调（%s-04）" % (f["n_cancel"], PFX))
            if f["n_pending"]:
                warn.append("图上 %d 台在无尘车间内：等级定为洁净室后取消，改净化空调" % f["n_pending"])
            if f["noac"]:
                warn.append("没有天花机的房间 %d 间，见 %s-02 下表" % (len(f["noac"]), PFX))
            yt = top - (i + 1) * hb + 2.6 + 3.4 * (len(info) + len(warn) - 1)
            for s_ in info:
                T(s_, xa + 2, yt, 2.15, TA.MIDDLE_LEFT, maxw=colw - 6)
                yt -= 3.4
            for s_ in warn:
                T(s_, xa + 2, yt, 2.15, TA.MIDDLE_LEFT, "图-假设", maxw=colw - 6)
                yt -= 3.4
    T("每台室外机在哪面墙、带哪几台内机，见各层空调平面图（%s-%02d～%02d）上的编号。冷媒管管径、长度和高差按机型安装说明书；红字 = 现行布局和匠芯配置对不上的地方。套数、匹数取 %s。" % (
        PFX, PLAN_NO0, PLAN_NO0 + 5, SRC_CONF), x0, y0 + 4.5, 2.2, maxw=x1 - x0)
    T("化学品仓（28栋楼外）另有防爆空调 1 套，见排风一览表；28栋3F 机房要独立空调，不在上面的配置里。这里的天花机只循环室内空气，不带新风，新风另见 %s-06。" % PFX, x0, y0 + 0.8, 2.2, maxw=x1 - x0)

    # ---- 04 净化空调系统原理图
    x0, y0, x1, y1 = bk.sheet(*sheets[4][:2])
    T("净化空调系统原理图（示意）和风量估算", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    yc = y1 - 36
    xa = x0 + 4

    def box(x, w, txt, sub="", h=16):
        R(x, yc - h / 2, x + w, yc + h / 2, "图-箱")
        T(txt, x + w / 2, yc + (1.8 if sub else 0), 2.5, TA.MIDDLE_CENTER, maxw=w - 2)
        if sub:
            T(sub, x + w / 2, yc - 2.6, 1.9, TA.MIDDLE_CENTER, "图-表格", maxw=w - 2)
        return x + w
    T("室外新风", xa + 7, yc + 3, 2.3, TA.MIDDLE_CENTER, "暖-新风")
    bk.arrow((xa, yc), (xa + 14, yc), "暖-新风")
    x = box(xa + 14, 24, "新风口", "防雨百叶、粗效、电动密闭阀")
    bk.arrow((x, yc), (x + 9, yc), "暖-新风")
    xu0 = x + 9
    x = box(xu0, 20, "混合段", "新风 + 回风")
    xmix = x - 10
    bk.arrow((x, yc), (x + 6, yc), "暖-风管")
    x = box(x + 6, 22, "粗效过滤")
    bk.arrow((x, yc), (x + 6, yc), "暖-风管")
    x = box(x + 6, 28, "表冷 / 加热", "冷源、加湿待定")
    bk.arrow((x, yc), (x + 6, yc), "暖-风管")
    x = box(x + 6, 20, "送风机")
    bk.arrow((x, yc), (x + 6, yc), "暖-风管")
    x = box(x + 6, 22, "中效过滤", "在正压段")
    T("组合式净化空调机组", (xu0 + x) / 2, yc + 12, 2.5, TA.MIDDLE_CENTER, "图-箱")
    R(xu0 - 2, yc - 10.5, x + 2, yc + 15, "图-分层")
    xr0, xr1 = x + 24, x1 - 30
    yr0, yr1 = yc - 42, yc + 6
    R(xr0, yr0, xr1, yr1, "图-箱")
    T("洁净室（正压）", (xr0 + xr1) / 2, yr0 + 18, 3.0, TA.MIDDLE_CENTER)
    T(STD["press_txt"], (xr0 + xr1) / 2, yr0 + 12, 2.1, TA.MIDDLE_CENTER, "图-表格", maxw=xr1 - xr0 - 8)
    nh = 4
    ymain = yr1 + 7
    L([(x, yc), (xr0 - 10, yc), (xr0 - 10, ymain), (xr1 - (xr1 - xr0) / nh / 2, ymain)], "暖-风管")
    T("送风总管", (x + xr0 - 10) / 2 + 1, yc + 2, 1.8, TA.MIDDLE_CENTER, "图-表格")
    for i in range(nh):
        xh = xr0 + (i + 0.5) * (xr1 - xr0) / nh
        L([(xh, ymain), (xh, yr1)], "暖-风管")
        R(xh - 6, yr1 - 4, xh + 6, yr1, "暖-风管")
        bk.arrow((xh, yr1 - 4), (xh, yr1 - 13), "暖-风管")
    T(noceil26("送风支管 → 齐平高效口（室内侧检漏、下拆）", D["cz26"]), (xr0 + xr1) / 2, ymain + 2.6, 2.2, TA.MIDDLE_CENTER, "图-表格")
    yret = yr0 + 4
    R(xr0, yret - 3, xr0 + 3, yret + 3, "暖-回风")
    T("回风柱通顶，低位吸风", xr0 + 5, yret + 1, 2.1, TA.MIDDLE_LEFT, "图-表格")
    L([(xr0, yret), (xmix, yret)], "暖-回风")
    bk.arrow((xmix, yret), (xmix, yc - 8), "暖-回风")
    T("回风总管（调节阀）", (xr0 + xmix) / 2, yret + 2, 2.0, TA.MIDDLE_CENTER, "图-表格")
    bk.arrow((xr1, yr0 + 24), (xr1 + 20, yr0 + 24), "暖-排风")
    T("排风 / 余压", xr1 + 10, yr0 + 27, 2.0, TA.MIDDLE_CENTER, "暖-排风")
    T("（止回阀或电动密闭阀）", xr1 + 11, yr0 + 21, 1.7, TA.MIDDLE_CENTER, "图-表格")
    rows = []
    for c in clean:
        rows.append([c["id"], "%s %s" % (c["key"], c["name"]), "%.0f" % c["area"], "%.2f" % c["h"], c["cls_txt"], "%g–%g" % c["ach"], "%d–%d" % (c["v_lo"], c["v_hi"]),
                     "%d" % c["people"], "≥ %d" % c["fresh"], "%.0f" % c["cool"], ("%d 个（模型）" % c["hepa"]) if c["hepa"] else "%d 个（均布）" % D["cducts"][c["id"]]["n_out"], c["note"]])
    yb = bk.table(x0, x1, yr0 - 8, ["编号", "洁净区", "面积 ㎡", "净高 m", "洁净度等级", "换气 次/h", "送风量 " + M3, "人数", "新风 " + M3, "冷量 kW", "高效风口", "备注"],
                  [16, 58, 14, 13, 40, 16, 28, 11, 17, 14, 22, 114], rows, rh=7.0, left=(1, 4, 11), maxlines=2)
    rows = []
    for cid, cd in D["cducts"].items():
        for u in cd["units"]:
            rows.append([u["id"], u["where"], "%d" % round(u["q"], -2), "%d" % u["q_fresh"], "%d" % u["n"], HL.size_txt(u["head_size"]), cd["where_head"],
                         "%d 条，%s" % (len(u["lat"]), "、".join(sorted(set(HL.size_txt(la["size"]) for la in u["lat"])))), HL.size_txt(u["rhead_size"]), cd["pass_txt"]])
    yb = bk.table(x0, x1, yb - 4, ["机组", "机组位置", "送风 " + M3, "新风 " + M3, "送风口", "送风总管", "总管位置", "送风支管", "回风总管", "支管怎么进洁净区"],
                  [18, 78, 16, 14, 11, 24, 62, 52, 22, 78], rows, rh=6.4, left=(1, 6, 7, 9), maxlines=2)
    yn = yb - 5
    for i, t in enumerate([noceil26(t_, D["cz26"]) for t_ in STD["clean_notes"] + STD["clean_notes2"]] + [c["warn"] for c in clean if c.get("warn")]):
        lns = RS.wrap_tok("%d. %s" % (i + 1, t), 2.2, (x1 - x0) / 1.02)
        for j, ln in enumerate(lns):
            T(ln if j == 0 else "   " + ln, x0, yn, 2.2)
            yn -= 3.5
        yn -= 0.7

    # ---- 05 排风一览表
    x0, y0, x1, y1 = bk.sheet(*sheets[5][:2])
    T("排风一览表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows = []
    for e in exh:
        lv = e.get("louver")
        rows.append(["E%d" % e["no"], e["key"], e["name"], ("%g" % e["area"]) if e["area"] else "—", e["how"], ("%d" % e["q"]) if e["q"] else "待定", e["basis"] or "—",
                     HL.size_txt(e["size"]) if e.get("size") else ("待定" if e.get("path") else "—"),
                     ("%s墙 %s" % (WALL_CN[lv["wall"]], HL.size_txt(lv["size"]) if lv["size"] else "待定") + ("，利用窗洞" if lv["span"] else "，新开洞")) if lv else (e["to"] or "—"),
                     ("%s墙 %s" % (WALL_CN[e["makeup_louver"]["wall"]], HL.size_txt(e["makeup_louver"]["size"]))) if e.get("makeup_louver") else "—",
                     ("待确认；" if e["st"] != "定" else "") + "；".join(t for t in (e["note"], e.get("raise", "")) if t), e["st"]])
    yb = bk.table(x0, x1, y1 - 9, ["编号", "楼层", "房间 / 排风点", "面积 ㎡", "做法", "风量 " + M3, "风量依据", "风管", "排风百叶", "补风百叶", "备注"],
                  [10, 14, 52, 11, 56, 14, 42, 18, 34, 22, 106], rows, rh=min(7.2, (y1 - 9 - y0 - 12 - 8.5 * len(STD["exh_notes"])) / (len(rows) + 1)), left=(2, 4, 6, 8, 10),
                  red=lambda r: r[11] != "定", maxlines=1)
    yn = yb - 5
    for i, t in enumerate(STD["exh_notes"]):
        lns = RS.wrap_tok("%d. %s" % (i + 1, t), 2.3, (x1 - x0) / 1.02)
        for j, ln in enumerate(lns):
            T(ln if j == 0 else "   " + ln, x0, yn, 2.3)
            yn -= 3.7
        yn -= 0.9

    # ---- 06 新风系统表
    x0, y0, x1, y1 = bk.sheet(*sheets[6][:2])
    T("新风系统表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows = []
    for f in D["fas"]:
        for i, r in enumerate(f["rooms"]):
            first = i == 0
            lv = f["louver"]
            rows.append([f["id"] if first else "", f["key"] if first else "", r["name"], "%d" % r["n"], r["src"] or "没有固定人员，给最小风量", "%d" % r["q"], "%d" % r["n_out"],
                         ("%d" % f["q"]) if first else "", ("%d" % next(v for v in FAN_STEPS if v >= f["q"])) if first else "", ("%.0f" % fa_cool(f["q"])) if first else "",
                         ("%s墙 %s%s" % (WALL_CN[lv["wall"]], HL.size_txt(lv["size"]), "，窗洞上部" if lv["span"] else "，新开洞")) if first else "",
                         ("%s，%d %s" % (HL.size_txt(f["runs"][0]["size"]), round(f["runs"][0]["q"], -1), M3)) if first else "", f["note"] if first else ""])
    yb = bk.table(x0, x1, y1 - 9, ["系统", "楼层", "房间", "人数", "人数依据", "新风 " + M3, "送风口", "系统风量", "新风机档", "新风冷量 kW", "新风百叶", "出机组的干管", "备注"],
                  [22, 14, 44, 10, 44, 14, 12, 15, 15, 17, 44, 36, 82], rows, rh=min(6.2, (y1 - 9 - y0 - 46) / (len(rows) + 1)), left=(2, 4, 10, 11, 12), maxlines=1)
    tot_q = sum(f["q"] for f in D["fas"])
    yn = yb - 5
    for i, t in enumerate(["新风量 = 人数 × %g %s（GB 50019-2015 第 4.1.9 条；办公室同为 30，GB 50736-2012 表 3.0.6-1），没有固定人员的房间给 %g %s。人数是按产线座位、设备台数、办公工位估的，待生产按每班实际人数确认。" % (
                               STD["fresh_gen"], M3, HL.MIN_ROOM_Q, M3),
                           "新风冷量 = 风量 × 室内外焓差：室外取深圳夏季空调计算干球 %g ℃、湿球 %g ℃（GB 50736-2012 附录 A），室内按 %g ℃、%g%% 估，每 1000 %s 新风约 %.1f kW。"
                           "%d 套新风合计 %d %s、约 %.0f kW，匠芯的天花机配置里没有这部分冷量；新风机带冷却段（直膨或接冷水）时这部分由新风机承担。" % (
                               STD["out_db"], STD["out_wb"], STD["room_t"], STD["room_rh"], M3, fa_cool(1000), len(D["fas"]), tot_q, M3, fa_cool(tot_q)),
                           "无尘车间（JK-26-3、JK-28-2）由净化机组供新风。26栋一层工业补风另见暖施-15；仓库大厅（28栋1F）是无人仓储，靠装卸门自然进风。小房间（治具房、冲磁房等）靠门下百叶从相邻车间进风。",
                           "新风机吊装在靠外墙处，风管尺寸按干管 %g m/s、支管 %g m/s 定，风管最大高度见 %s-08 净空表；送风口位置见各层通风及净化风管平面图。" % (
                               STD["vel"]["main"], STD["vel"]["branch"], PFX)]):
        lns = RS.wrap_tok("%d. %s" % (i + 1, t), 2.3, (x1 - x0) / 1.02)
        for j, ln in enumerate(lns):
            T(ln if j == 0 else "   " + ln, x0, yn, 2.3)
            yn -= 3.7
        yn -= 0.9

    # ---- 07 主要设备材料表
    x0, y0, x1, y1 = bk.sheet(*sheets[7][:2])
    T("主要设备材料表（按图示统计，给报价和备料用）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    mats = materials(D)
    half = (len(mats) + 1) // 2
    wcol = (x1 - x0 - 6) / 2.0
    rh = min(6.0, (y1 - 9 - y0 - 12) / (half + 1.0))
    ybs = []
    for k, part in enumerate((mats[:half], mats[half:])):
        xa = x0 + k * (wcol + 6)
        ybs.append(bk.table(xa, xa + wcol, y1 - 9, ["序号", "名称", "规格", "单位", "数量", "备注"], [9, 54, 44, 9, 11, 58],
                            [[str(k * half + i + 1), m[0], m[1], m[2], str(m[3]), m[4]] for i, m in enumerate(part)], rh=rh, left=(1, 2, 5), maxlines=1))
    T("数量是从本套图上数出来、量出来的：风管只量了平面上的水平长度，不含竖管、弯头、变径和软接；冷媒铜管、冷凝水支管、保温、支吊架、阀门由投标方按图和现场计量。带「待确认」「待专项」的以定下来的为准。",
      x0, min(ybs) - 4.5, 2.3, maxw=x1 - x0)

    # ---- 08 安装说明和净空表
    x0, y0, x1, y1 = bk.sheet(*sheets[8][:2])
    T("安装说明和各层净空表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows = []
    for key, c in D["clear"].items():
        if c["ceil"]:
            gap = "主梁下 %d，副梁下 %d" % (c["gap_main"], c["gap_sub"])
            lim = min(c["gap_main"], c["gap_sub"])
            if key in CLEAN_KEYS:
                ok = ("板顶至低梁 %d。送风支管高 %d，回风管高 %d。外包另加 100、上留 50，过轨按 R1 变高，禁止降顶。"
                      % (lim, D["cducts"]["JK-%s-%s"%(key[:2],key[3])]["hmax_lat"],250 if key=="26栋3F" else 100))
            else:
                ok = "板顶至低梁 %d。另扣保温、横担及上部预留 150，局部不足处改走梁间。" % lim
        else:
            gap, ok = "不吊顶", "风管明装在梁下，管底不低于设备和通道要求的净高"
            if c.get("low26"):
                ok = "行车跨内管底、风口不低于 %d（行车主梁顶以上），离最低梁底只有 %d，过不了梁，只能顺着梁窝走；跨外明装在梁下" % (c["low26"], min(c["main"], c["sub"]) - c["low26"])
        rows.append([key, "%d" % c["h"], "%d / %d" % (c["main"], c["sub"]), c["txt"], gap, "%d" % c["hmax"], ok])
    yb = bk.table(x0, x1, y1 - 9, ["楼层", "层高", "主梁底 / 副梁底", "吊顶", "板顶至梁底", "普通风管限高", "说明"], [16, 14, 26, 90, 44, 26, 150], rows, rh=6.4, left=(3, 4, 6), maxlines=1)
    T(noceil26("净区板顶 2850。各层卫生间及28栋三层吊顶区构造顶暂按 2900。26栋二层、28栋首层梁下余量仅指卫生间。单位 mm，禁止擅自开梁或降顶。", D["cz26"]),
      x0, yb - 4.5, 2.3, maxw=x1 - x0)
    paras = [("h", "安装要求")] + [("p", "%d. %s" % (i + 1, noceil26(t, D["cz26"]))) for i, t in enumerate(STD["install"])]
    bk.flow((x0, y0, x1, yb - 8), "", paras, ncol=2, fh=2.4)

    frames = bk.save(path)
    return frames, sheets


def write_xlsx(D, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    HL = D["HL"]
    FONT = "微软雅黑"
    f_n, f_b, f_t, f_s = Font(name=FONT, size=10), Font(name=FONT, size=10, bold=True), Font(name=FONT, size=14, bold=True), Font(name=FONT, size=9, color="666666")
    thin = Side(style="thin", color="C9CCD1")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    fill_h, fill_a, fill_m = PatternFill("solid", fgColor="E8EAED"), PatternFill("solid", fgColor="FFF2B3"), PatternFill("solid", fgColor="E3F0FF")
    wrap_ = Alignment(wrap_text=True, vertical="top")
    wb = Workbook()
    U = lambda s_: s_.replace(M3, "m³/h") if isinstance(s_, str) else s_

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
    ws.title = "负荷对照"
    rows = []
    for key, f in D["floors"].items():
        for z in f["zones"]:
            rows.append([key, z["name"], z["area"], z["idx"], z["cool"], "工业降温" if z.get("industrial") else "净化空调" if z["clean"] else "舒适性空调", z["src"], None, None, None, ""])
        rows.append([key + " 小计", "匠芯：" + conf_txt(f["conf"]), None, None, round(f["cool"], 1), "", "", f["n_in"], f["hp"], f["kw"],
                     "；".join(t for t in ("图上读到室内机 %d 台" % f["n_plan"], ("注塑区 %d 台取消" if key==IA.FLOOR else "洁净区 %d 台取消") % f["n_cancel"] if f["n_cancel"] else "", "无尘车间 %d 台待定" % f["n_pending"] if f["n_pending"] else "",
                                          "%d 间房没有天花机" % len(f["noac"]) if f["noac"] else "",
                                          "名义冷量是估算负荷的 %d%%" % round(100.0 * f["kw"] / f["cool"]) if f["cool"] else "") if t)])
    sheet(ws, "稔田厂区空调负荷对照（%s）" % DATE, "注塑按全新风焓差预留，其他区域按面积指标估算；名义冷量按 1 匹 ≈ %g kW。蓝色行 = 各层小计和匠芯配置（%s）。" % (KW_PER_HP, SRC_CONF),
          ["楼层", "分区 / 匠芯配置", "面积 ㎡", "指标 W/㎡", "冷负荷 kW", "空调方式", "依据", "室内机 台", "匹数", "名义冷量 kW", "对照"], [12, 60, 9, 10, 11, 12, 14, 10, 8, 12, 56], rows,
          fill=lambda r: fill_m if "小计" in str(r[0]) else None)
    w0 = wb.create_sheet("室内外机")
    rows = []
    for key, f in D["floors"].items():
        cf = f["cf"]
        for o in cf["outdoor"]:
            rows.append([key, o["no"], "室外机", o.get("hp"), WALL_CN.get(o.get("wall"), "") + "墙", round(o["x"], 1), round(o["y"], 1), "、".join(o["indoor"]), o.get("riser", ""), o["st"],
                         " / ".join(o["text"]) if isinstance(o.get("text"), list) else (o.get("text") or "")])
        for u in f["units"]:
            rows.append([key, u["no"], "室内机", u.get("hp"), u["room"] or "大厅（未隔断区）", round(u["x"], 1), round(u["y"], 1), u.get("sys") or "", "",
                         "取消" if u["decided"] else ("待定" if u["clean"] else "保留"), u.get("label") or ""])
    sheet(w0, "室内机、室外机一览（照匠芯 11-30 空调布置图）", "位置是楼内坐标 m：lx 从西外墙起、ly 从南外墙起。室外机的「连接」= 所带的室内机，室内机的「连接」= 所属室外机。黄色 = 取消或待定。",
          ["楼层", "编号", "类别", "匹数", "所在墙 / 房间", "lx", "ly", "连接", "冷凝水立管", "状态", "图上的标注"], [9, 8, 8, 7, 26, 7, 7, 18, 14, 8, 50], rows,
          fill=lambda r: fill_a if r[9] != "保留" else None)
    w1 = wb.create_sheet("无天花机房间")
    sheet(w1, "现行布局里没有天花机的房间", "估算冷量 = 面积 × %g W/㎡；空 = 不按普通空调算（见备注）。建议增设的匹数按估算冷量靠档，待确认。" % D["PV"]["COOL_N"][0],
          ["楼层", "房间", "面积 ㎡", "估算冷量 kW", "建议增设", "外机挂哪面墙", "备注"], [10, 26, 9, 12, 22, 12, 60],
          [[key, r["name"], r["area"], r["cool"], ("%g 匹%s × %d" % (r["sugg"]["hp"], r["sugg"]["kind"], r["sugg"]["n"])) if r.get("sugg") else "",
            WALL_CN[r["sugg"]["wall"]] if r.get("sugg") else "", r["rem"]] for key, f in D["floors"].items() for r in f["noac"]])
    wf = wb.create_sheet("新风")
    rows = []
    for f in D["fas"]:
        lv = f["louver"]
        for r in f["rooms"]:
            rows.append([f["id"], f["key"], r["name"], r["n"], r["src"], r["q"], r["n_out"], f["q"], next(v for v in FAN_STEPS if v >= f["q"]), round(fa_cool(f["q"]), 1),
                         "%s墙 %s" % (WALL_CN[lv["wall"]], HL.size_txt(lv["size"])), "窗洞上部" if lv["span"] else "新开洞", HL.size_txt(f["runs"][0]["size"]), f["note"]])
    sheet(wf, "新风系统", "新风量 = 人数 × %g m³/h；人数是估的，待生产确认。系统风量、新风机档、新风冷量是整套系统的数，同一系统各行相同。" % STD["fresh_gen"],
          ["系统", "楼层", "房间", "人数", "人数依据", "新风 m³/h", "送风口", "系统风量", "新风机档", "新风冷量 kW", "新风百叶", "百叶位置", "出机组干管", "备注"],
          [14, 9, 26, 7, 24, 10, 8, 10, 10, 11, 20, 10, 12, 44], rows)
    wa = wb.create_sheet("26栋一层工业通风")
    ia = D["industrial"]
    sheet(wa, "注塑机台区工业降温、局部集气和补风", "坐标自西、南外墙起，米。四组全新风，机台罩、主风管及立管详暖施-15。功率为电气预留。",
          ["编号","类别","服务机位","风量 m³/h","预留 kW","接口 X","接口 Y","标高 mm","备注"],[10,25,25,14,13,10,10,22,54],
          [[code,name," / ".join(b["tags"]),b[typ],kw,*pos,lev,note]
           for b in ia["banks"] for code,name,kw,note in IA.power(ia) if code[2:]==b["sf"][2:]
           for typ,pos,lev in [dict(SF=("supply",(0,b["y"]),"2250~3100"),JF=("local",b["tap"],"干管底4560"),
                                  PF=("general",(0,None),"双支路底4790"))[code[:2]]]])
    w2 = wb.create_sheet("净化空调")
    sheet(w2, "洁净区风量估算", "送风量 = 面积 × 净高 × 换气次数；新风只按人数算了下限，补偿排风和保持正压的风量由净化专项计算。组装车间按十万级设计，含配套更衣区估算。",
          ["编号", "楼层", "洁净区", "面积 ㎡", "净高 m", "洁净度等级", "换气次数下限", "换气次数上限", "送风量下限 m³/h", "送风量上限 m³/h", "人数", "人数依据", "新风下限 m³/h", "冷量 kW", "高效风口", "备注"],
          [9, 9, 26, 9, 8, 22, 8, 8, 11, 11, 7, 26, 10, 9, 10, 50],
          [[c["id"], c["key"], c["name"], c["area"], c["h"], c["cls_txt"], c["ach"][0], c["ach"][1], c["v_lo"], c["v_hi"], c["people"], c["people_src"], c["fresh"], c["cool"],
            c["hepa"] or D["cducts"][c["id"]]["n_out"], c["note"]] for c in D["clean"]], fill=lambda r: fill_a if "未定" in str(r[5]) else None)
    w2b = wb.create_sheet("净化机组和风管")
    rows = []
    for cid, cd in D["cducts"].items():
        for u in cd["units"]:
            rows.append([u["id"], cid, u["where"], round(u["q"], -2), u["q_fresh"], u["n"], HL.size_txt(u["head_size"]), cd["where_head"], len(u["lat"]),
                         "、".join(sorted(set(HL.size_txt(la["size"]) for la in u["lat"]))), HL.size_txt(u["rhead_size"]), "、".join(sorted({HL.size_txt(r["size"]) for r in u["rlat"]})), cd["pass_txt"]])
    sheet(w2b, "净化空调机组和送回风管（方案）", "按换气次数上限估的风量排的，机组台数、位置和风管尺寸由净化专项按热负荷复核。",
          ["机组", "洁净区", "机组位置", "送风 m³/h", "新风 m³/h", "送风口", "送风总管", "总管位置", "送风支管 条", "支管尺寸", "回风总管", "回风支管", "支管怎么进洁净区"],
          [12, 10, 44, 10, 10, 8, 14, 40, 10, 22, 12, 12, 44], rows)
    w3 = wb.create_sheet("排风")
    sheet(w3, "排风一览", "风量是估算；黄色 = 待确认。", ["编号", "楼层", "房间 / 排风点", "面积 ㎡", "做法", "风量 m³/h", "风量依据", "风管", "排风百叶", "补风百叶", "状态", "备注"],
          [7, 9, 36, 9, 40, 10, 34, 12, 22, 16, 8, 60],
          [["E%d" % e["no"], e["key"], e["name"], e["area"], e["how"], e["q"], e["basis"], HL.size_txt(e["size"]) if e.get("size") else "",
            ("%s墙 %s" % (WALL_CN[e["louver"]["wall"]], HL.size_txt(e["louver"]["size"]) if e["louver"]["size"] else "待定")) if e.get("louver") else e["to"],
            ("%s墙 %s" % (WALL_CN[e["makeup_louver"]["wall"]], HL.size_txt(e["makeup_louver"]["size"]))) if e.get("makeup_louver") else "", e["st"],
            "；".join(t for t in (e["note"], e.get("raise", "")) if t)] for e in D["exh"]],
          fill=lambda r: fill_a if r[10] != "定" else None)
    wm = wb.create_sheet("设备材料")
    sheet(wm, "主要设备材料表（按图示统计）", "风管只量了平面上的水平长度；冷媒铜管、冷凝水支管、保温、支吊架、阀门由投标方按图和现场计量。",
          ["序号", "名称", "规格", "单位", "数量", "备注"], [7, 44, 40, 7, 9, 60], [[i + 1] + list(m) for i, m in enumerate(materials(D))])
    wc = wb.create_sheet("净空")
    sheet(wc, "各层净空（mm）", "层高、梁底是装修公司 11-13 实测；吊顶标高取《各层高度控制表》。",
          ["楼层", "层高", "主梁底", "副梁底", "吊顶", "吊顶下表面", "构造顶暂按", "板顶至主梁底", "板顶至副梁底", "普通风管限高"], [9, 8, 8, 8, 55, 14, 14, 16, 16, 16],
          [[key, c["h"], c["main"], c["sub"], c["txt"], c["ceil"], c["panel_top"], c["gap_main"], c["gap_sub"], c["hmax"]] for key, c in D["clear"].items()])
    w4 = wb.create_sheet("说明")
    w4.column_dimensions["A"].width = 150
    r = 1
    for h, ts in (("算法和取值", STD["rules"] + STD["rules2"]), ("安全和卫生要求", STD["safety"]), ("净化空调", [noceil26(t_, D["cz26"]) for t_ in STD["clean_notes"] + STD["clean_notes2"]]), ("排风", STD["exh_notes"]),
                  ("安装要求", [noceil26(t_, D["cz26"]) for t_ in STD["install"]]), ("要暖通设计单位补的", STD["todo"])):
        w4.cell(r, 1, h).font = f_b
        r += 1
        for i, t in enumerate(ts):
            x = w4.cell(r, 1, "%d. %s" % (i + 1, U(t)))
            x.font, x.alignment = f_n, wrap_
            r += 1
        r += 1
    wb.save(path)


def check2():
    D = get_design()
    HL = D["HL"]
    for key, f in D["floors"].items():
        cf = f["cf"]
        say("== %s [%s] 室内机 %d（保留 %d / 取消 %d / 待定 %d），室外机 %d，系统 %d；建议增设 %s" % (
            key, cf["src"], f["n_plan"], f["n_plan"] - f["n_cancel"] - f["n_pending"], f["n_cancel"], f["n_pending"], len(cf["outdoor"]), len(cf["systems"]),
            "、".join("%s %g 匹%s" % (r["name"], r["sugg"]["hp"], r["sugg"]["kind"]) for r in f["noac"] if r.get("sugg")) or "—"))
        for o in cf["outdoor"]:
            say("     %s %s墙 (%.1f, %.1f) %s匹 → %s [%s] 立管 %s" % (o["no"], WALL_CN.get(o.get("wall"), "?"), o["x"], o["y"], o.get("hp"), "、".join(o["indoor"]) or "—", o["st"], o.get("riser", "—")))
    say("冷凝水立管 %d 根：%s" % (len(D["risers"]), "、".join("%s(%s)" % (r["id"], "/".join(r["floors"])) for r in D["risers"].values())))
    for f in D["fas"]:
        say("%s %s：%d %s，新风冷量 %.0f kW，百叶 %s墙 %s %s，干管 %s，送风口 %d" % (f["id"], f["name"], f["q"], M3, fa_cool(f["q"]), WALL_CN[f["louver"]["wall"]], HL.size_txt(f["louver"]["size"]),
            "窗洞" if f["louver"]["span"] else "新开洞", HL.size_txt(f["runs"][0]["size"]), len(f["outlets"])))
    for e in D["exh"]:
        if e.get("path"):
            say("E%d %s %s：风管 %s 长 %.1f，百叶 %s墙 %s %s%s" % (e["no"], e["key"], e["short"], HL.size_txt(e["size"]) if e["size"] else "待定", e["len"], WALL_CN[e["louver"]["wall"]],
                HL.size_txt(e["louver"]["size"]) if e["louver"]["size"] else "待定", "窗洞" if e["louver"]["span"] else "新开洞",
                "；补风 %s墙 %s" % (WALL_CN[e["makeup_louver"]["wall"]], HL.size_txt(e["makeup_louver"]["size"])) if e.get("makeup_louver") else ""))
    for cid, cd in D["cducts"].items():
        for u in cd["units"]:
            say("%s：送风 %d，送风口 %d，总管 %s，支管 %d 条（%s），回风总管 %s；%s" % (u["id"], u["q"], u["n"], HL.size_txt(u["head_size"]), len(u["lat"]),
                "、".join(sorted(set(HL.size_txt(la["size"]) for la in u["lat"]))), HL.size_txt(u["rhead_size"]), u["where"]))
    say("进排风口间距不够的：", D["checks"] or "没有")
    for key, c in D["clear"].items():
        say("净空 %s：层高 %d，梁底 %d / %d，吊顶 %s，风管最大高度 %d" % (key, c["h"], c["main"], c["sub"], c["ceil"], c["hmax"]))
    say("设备材料 %d 行" % len(materials(D)))


def _plan_run(kind, name, start, func, out, legend, tmp):
    import subprocess
    ext = dict(kind=kind, name=name, start=start, disc="暖通", pfx=PFX, keep=PLAN_KEEP, layers=PLAN_LAYERS, module="make_hvac_system", func=func,
               out=out, legend=legend, ref="%s-01《设计说明》" % PFX)
    log = os.path.join(tmp, kind + ".json")
    env = dict(os.environ, RT_CD="1", RT_FS_KIND=kind, RT_FS_EXT=json.dumps(ext, ensure_ascii=False), RT_FS_OUT=OUTDIR, RT_FS_LOG=log, PYTHONIOENCODING="utf-8", RT_CAD_DATE=DATE)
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
    tmp = tempfile.mkdtemp(prefix="rt_hv_")
    plan_a = os.path.join(OUTDIR, "稔田厂区空调平面图_%s.dxf" % TAG)
    plan_b = os.path.join(OUTDIR, "稔田厂区通风及净化风管平面图_%s.dxf" % TAG)
    recs_a = _plan_run("hvac", "空调平面图", PLAN_NO0, "plan_ac", plan_a, "本层空调", tmp)
    recs_b = _plan_run("hvduct", "通风及净化风管平面图", PLAN_NO1, "plan_duct", plan_b, "本层新风、排风和净化空调", tmp)
    sysdxf = os.path.join(OUTDIR, "稔田厂区空调通风系统图_%s.dxf" % TAG)
    frames, sheets = build_sheets(D, recs_a, recs_b, sysdxf)
    say("saved", sysdxf, "%d 张" % len(frames))
    xlsx = os.path.join(OUTDIR, "稔田厂区空调通风一览表_%s.xlsx" % TAG)
    write_xlsx(D, xlsx)
    say("saved", xlsx)
    old = os.path.join(OUTDIR, "稔田厂区空调通风平面图_%s.dxf" % TAG)          # 第一版的合并平面图：拆成两套以后不再用
    if os.path.exists(old):
        os.makedirs(os.path.join(OUTDIR, "旧版"), exist_ok=True)
        os.replace(old, os.path.join(OUTDIR, "旧版", os.path.basename(old)))
    if os.environ.get("RT_HV_NOPDF") == "1":
        return
    jobs = [(sysdxf, no, box) for no, _t, box in frames] + [(plan_a, r_["no"], r_["box"]) for r_ in recs_a] + [(plan_b, r_["no"], r_["box"]) for r_ in recs_b]
    PS.render_pdf(jobs, os.path.join(OUTDIR, "稔田厂区空调通风系统图（暖施）_%s.pdf" % TAG), title="空调通风系统图（暖施）")


# ============================================================================================ 规范取值（2026-12-15 逐条查证，来源：建标库 jianbiaoku.com 的规范全文转载等，没有拿到住建部官方 PDF）
# 印证程度：GB 50073-2013 表 6.3.3、第 6.2.2 条，GB 50019-2015 第 6.4.3 条，ISO 14644-1 粒子浓度，技术措施 4.5.2 条 = 两处来源对上；
#           GB 50073 第 6.1.5、6.4.1、6.5.x 条，GB 50019 第 4.1.9 条、第 6.9 节，GB 50736 第 6.3.6 条条文说明 = 一处来源。
# 没查到的：工业厂房卫生间的换气次数（GB 50019、GBZ 1）、锂电池存放间和易燃化学品间的日常换气次数、「百万级」对应 ISO 9 级的标准出处、YY/T 0033 的换气次数原文、
#           GB 55037-2022 和 GB 50016 第 9 章的替代关系。
STD.update(dict(
    cls_26_1=9, cls_upper=8,
    cls_name={7: "ISO 7 级", 8: "ISO 8 级（十万级）", 9: "ISO 9 级（百万级）"},
    ach_clean={6: (50, 60), 7: (15, 25), 8: (10, 15), 9: (10, 15)},      # GB 50073-2013 表 6.3.3 非单向流换气次数（次/h）；表注 1：适用于层高小于 4.0 m 的洁净室
    fresh_clean=40,                                                     # GB 50073-2013 第 6.1.5 条第 2 款：每人每小时新鲜空气量不小于 40 m³
    fresh_gen=30,                                                       # GB 50019-2015 第 4.1.9 条：工业建筑应保证每人不小于 30 m³/h 的新风量
    ach=dict(wc=10,                                                     # 公共卫生间：GB 50736-2012 第 6.3.6 条条文说明表 3 = 5～10；技术措施（2009）第 4.5.2 条 = 10～15 → 取 10
             tea=10,                                                    # 茶水间按开水间：技术措施（2009）第 4.5.2 条 = 5～10 → 取上限 10
             accident=12),                                              # 事故通风：GB 50019-2015 第 6.4.3 条，换气次数不应小于 12 次/h
    dt_heat=8,                                                          # 老化房排风温升 ℃：本套的假设，不是规范值
    press_txt="对非洁净区不应小于 5 Pa，对室外不应小于 10 Pa（GB 50073-2013 第 6.2.2 条）",
    rules=[
        "冷负荷 = 面积 × 冷负荷指标，只用来对照量级，不是负荷计算；匠芯配置的名义冷量按 1 匹 ≈ %g kW 估（行业习惯的粗略换算），以所报机型铭牌为准。" % KW_PER_HP,
        "洁净室送风量 = 面积 × 净高 × 换气次数。GB 50073-2013 表 6.3.3（非单向流）：6 级 50～60、7 级 15～25、8 级和 9 级 10～15 次/h；表注：换气次数适用于层高小于 4.0 m 的洁净室，"
        "上、下限按人员、工艺设备布置和物料传输情况取。第 6.3.2 条：送风量取满足洁净度等级、按热湿负荷计算、供给新鲜空气量三项中的最大值，本套只算了第一项。",
        "洁净室新鲜空气量（GB 50073-2013 第 6.1.5 条）取两项中的最大值：补偿室内排风和保持正压所需之和；每人每小时不小于 40 m3。本套只算了后一项。",
        "压差（GB 50073-2013 第 6.2.2 条）：不同等级的洁净室之间不宜小于 5 Pa，洁净区与非洁净区之间不应小于 5 Pa，洁净区与室外不应小于 10 Pa。",
        "26栋3F、28栋2F 组装车间按十万级设计。空气粒子分级参考 GB/T 25915.1-2021 的 ISO 8 级。按产品工艺核定检测状态、粒径、限值及微生物要求。",
        "一般车间和办公：每人不小于 30 m3/h 的新风量（GB 50019-2015 第 4.1.9 条）。匠芯的天花机只循环室内空气，没有新风。",
        "排风量 = 面积 × 净高（卫生间 2.8 m，其他暂按 %g m）× 换气次数。卫生间取 10 次/h（GB 50736-2012 第 6.3.6 条条文说明：公共卫生间 5～10；《全国民用建筑工程设计技术措施·暖通空调·动力》2009 第 4.5.2 条：10～15），"
        "茶水间按开水间 5～10 取 10 次/h（同一技术措施）。两处都是民用建筑的取值，工业厂房卫生间的专门规定没有查到。" % H_ROOM,
        "事故通风（GB 50019-2015 第 6.4.3 条）：换气次数不应小于 12 次/h。电池仓、化学品仓暂按这个数估；它们是不是要设事故通风的场所，由消防、暖通设计定。",
        "老化房排热：风量 = 3600 × 发热量 ÷（1.2 × 1.005 × 温升），发热量取老化设备的计算有功，温升 8 ℃ 是本套的假设。",
    ],
    safety=[
        "刷胶房、化学品仓、电池仓如被定为甲、乙类火灾危险性或有爆炸危险的房间，按 GB 50019-2015 第 6.9 节、GB 50016-2014 第 9 章做：通风系统单独设置，空气不循环使用，房间保持负压，"
        "爆炸危险区域内的风机和电机用防爆型，排风管用金属管、直接通到室外安全处、不暗设，风机和风管做防静电接地。类别和防爆分区由消防设计定；GB 55037-2022 的相应条文本套没有核。",
        "事故通风（GB 50019-2015 第 6.4.6、6.4.7、6.4.8 条）：设了可燃或有毒气体报警装置的，事故通风和报警装置连锁；事故通风机在室内和靠近外门的外墙上各设电气开关；"
        "不具备自然进风条件的同时设补风，补风机和事故排风机连锁。",
        "洁净室（GB 50073-2013 第 6.5.3、6.5.5、6.5.6 条）：换鞋、存外衣、盥洗、厕所等辅助房间要通风，静压低于洁净区；工艺要求设事故排风的，设自动和手动开关，手动开关在洁净室内、外各设一处；"
        "排风里含易燃易爆或有毒气体的，局部排风单独设系统。",
        "过滤器（GB 50073-2013 第 6.4.1 条）：中效或高中效过滤器宜集中设在空调箱的正压段，高效过滤器作末端过滤器时宜设在净化空调系统的末端，安装要严密、易于检漏和更换。",
        "风管穿防火墙和楼板处的防火阀、空调通风和火灾报警的联动、排烟和防烟，都按消防设计做，本套没有画。",
        "室外机、风机装在屋面或外墙的，要核结构承重和固定方式，留检修通道并做防坠落措施；冷凝水间接排放，不直接接入污水管（见水施）。",
        "有天车轨道、行车的区域，天花机、风管和风口避开其运行范围（见《天车对装修的调整》12-04）。",
    ],
    todo=[
        "逐间做冷负荷计算，定机型、台数和室外机位置，出冷媒管、冷凝水管路由和室外机基础图。",
        "净化空调按已定设计目标核算机组、冷源、风管、过滤器、风口、压差梯度、温湿度及自控。按产品注册和质量体系要求确定验收方法，出净化专项施工图。",
        "普通车间和办公的新风系统；人员密集的车间按人数核新风量。",
        "排风：风机选型、风管、排放口位置；刷胶房等有机废气要不要处理、排放高度按环评。",
        "注塑机台逐机捕集、独立补风及高位排热。核算水侧带走热量、风阻、风量平衡和环境治理工艺。",
        "防排烟、防火阀和消防联动（消防设计）；电池仓、化学品仓的火灾危险性类别和防爆要求。",
        "噪声和减振；屋面、外墙荷载复核。",
    ],
    clean_notes=[
        "原理图是示意：粗效 + 中效 + 末端高效是常见配置，功能段次序、冷源形式、要不要加湿和再热由净化专项定。GB 50073-2013 第 6.4.1 条：中效（高中效）过滤器宜集中设在空调箱正压段，"
        "高效过滤器作末端过滤器时宜设在系统末端。两层净区采用室内侧检漏、下拆型，风口与吊顶下表面齐平。",
        "送风量 = 面积 × 净高 × 换气次数（GB 50073-2013 表 6.3.3：8 级按 10～15 次/h；表注：适用于层高小于 4.0 m 的洁净室）。第 6.3.2 条要求取洁净度、热湿负荷、新鲜空气量三项的最大值，表里只是第一项。",
        "新风 = 人数 × 40 m3/h（GB 50073-2013 第 6.1.5 条第 2 款）是下限，还要和「补偿排风 + 保持正压」所需的风量比，取大值。JK-26-3、JK-28-2 的人数按产线座位数，人多，新风量大。",
        "JK-26-3、JK-28-2 组装车间按十万级设计，取消区内普通天花机。面积含配套更衣区，分室核算压差、风量。按产品工艺确定静态或动态检测状态、粒径、限值和采样方案。",
        "组装区按面积指标估算。压差：不同等级的洁净室之间不宜小于 5 Pa，洁净区对非洁净区不应小于 5 Pa、对室外不应小于 10 Pa（第 6.2.2 条）。",
    ],
    exh_notes=[
        "风量 = 面积 × 净高（卫生间 2.8 m，其他暂按 %g m）× 换气次数：卫生间 10 次/h、茶水间 10 次/h（民用建筑的取值，出处见设计说明）；电池仓、化学品仓按事故通风不应小于 12 次/h（GB 50019-2015 第 6.4.3 条）；"
        "老化房按设备发热和排风温升 8 ℃ 估。红字 = 待确认。" % H_ROOM,
        "刷胶房、化学品仓、电池仓如被定为甲、乙类或有爆炸危险的房间：排风单独成系统、空气不循环、房间保持负压、风机防爆、金属风管直通室外安全处并接地；事故通风机在室内和靠近外门的外墙上各设开关，"
        "并和气体报警连锁（GB 50019-2015 第 6.4 节、第 6.9 节）。",
        "洁净区的更衣、盥洗等辅助房间要通风，静压低于洁净区（GB 50073-2013 第 6.5.5 条）。排风出口的位置、防雨和防虫网、和新风口的距离由暖通设计定。",
        "锂电池存放间、易燃化学品间的日常换气次数没有查到规范数值（搜到深圳地方标准 DB4403/T 508—2024，是锂离子电池存储使用安全方面的，条文没有核）。消防排烟、防烟不在这张表里，由消防设计出。",
    ],
))
assert STD["ach"]["wc"] == 10 and STD["ach"]["tea"] == 10 and STD["ach"]["accident"] == 12 and STD["dt_heat"] == 8 and STD["fresh_clean"] == 40      # 上面的说明文字里写死了这几个数
# ---- 第二版补的取值（2026-12-16 查证，来源：中国建筑科学研究院建筑防火研究所规范转载站 gf.cabr-fire.com，表格是逐张看扫描图读的；除注明外只有这一处来源）
#   GB 50019-2015 表 6.7.6：金属风管干管 6～14、支管 2～8 m/s；GB 50736-2012 表 6.6.3：公共建筑干管推荐 5.0～6.5（最大 8.0）、支管 3.0～4.5（最大 6.5）
#   GB 50736-2012 表 6.6.5：机械通风新风入口 3.5～4.5、风机出口 5.0～10.5 m/s（住宅和公共建筑）
#   GB 50736-2012 第 6.3.1 条条文说明：进排风口同一高度时宜设在不同方向，水平距离一般不宜小于 10 m；GB 50019-2015 第 6.4.5 条：事故排风口与进风口水平距离不应小于 20 m
#   GB 50736-2012 附录 A 深圳：夏季空调室外计算干球 33.7 ℃、湿球 27.5 ℃
#   机型：海信强劲风系列，官网 zykthisense.com；冷媒管径、配管长度、重量、安装留空没有查到厂家数据
STD.update(dict(
    vel=dict(main=6.0, branch=4.0, louver_in=3.5, louver_out=5.0, clean_main=8.0, clean_branch=5.0),
    d_louver=10.0, d_accident=20.0,
    out_db=33.7, out_wb=27.5,
    room_t=26.0, room_rh=60.0,                                           # 室内设计状态：本套的假设
    rules2=[
        "风管尺寸：新风、排风干管按 6 m/s、支管按 4 m/s（GB 50019-2015 表 6.7.6：金属风管干管 6～14、支管 2～8；GB 50736-2012 表 6.6.3：公共建筑干管推荐 5.0～6.5、支管 3.0～4.5，取两本都满足的值）；"
        "净化送回风总管 8、支管 5 m/s。规格取 GB 50243-2016 表 4.1.3-2 的系列，长短边之比不大于 4（GB 50736-2012 第 6.6.1 条）。",
        "百叶尺寸：新风百叶按 3.5 m/s、排风百叶按 5 m/s（GB 50736-2012 表 6.6.5：新风入口 3.5～4.5，风机出口 5.0～10.5），有效面积系数按 0.5（本套的假设，以所选百叶为准）。",
        "进排风口间距：同一层新风百叶和排风百叶的水平距离，一般排风按不小于 10 m 核（GB 50736-2012 第 6.3.1 条条文说明），事故排风按不小于 20 m 核"
        "（GB 50019-2015 第 6.4.5 条；不够时排风口要高出进风口不小于 6 m）；不满足的列在第四节。",
        "新风冷负荷：室外取深圳夏季空调计算干球 33.7 ℃、湿球 27.5 ℃（GB 50736-2012 附录 A），室内按 26 ℃、60% 估（本套的假设），按焓差算。",
        "冷凝水：室内机泄水支管坡度不宜小于 0.010，干管不宜小于 0.005、不应小于 0.003（GB 50736-2012 第 8.5.23 条）；管径按冷负荷查同条条文说明表 10（坡度 0.003：17 kW 以下 DN20、17～42 kW DN25、43～230 kW DN32），"
        "本套单台室内机支管取 DN25、一个室外机位的汇合管和外墙立管取 DN32。",
    ],
    clean_notes2=[
        "机组和风管的布置是方案：总管不放在洁净吊顶里（梁下净空不够），26栋3F 放在屋面，28栋2F 挂在西外墙外侧；支管顺着梁间进洁净区。"
        "屋面开洞、外墙开洞、屋面和外墙挂风管的荷载都要结构复核。位置和尺寸见各层通风及净化风管平面图。",
        "新风管设电动密闭阀和调节阀，送、回风管设调节阀，排风管设止回阀或电动密闭阀防室外空气倒灌；风管穿防火分区隔墙、机房隔墙和楼板处设防火阀；"
        "一般送回风用镀锌钢板，厚度按压力及长边选。洁净风管内壁光洁、接缝密封，保温用不燃铝箔面玻璃棉并封闭隔汽层（GB 50073-2013 第 6.6.1、6.6.2、6.6.6、6.5.4 条）。",
    ],
    install=[
        "机型：匠芯图上标的是海信强劲风系列。室外机 HVR-252WH（10 匹一拖二）：三相 380 V，官网额定制冷量 24.4 kW（图上标 25.2 kW），外形高 1380 × 宽 950 × 厚 370；"
        "室内机 HVR-125QW、HUR-120QW（5 匹四面出风嵌入机）：单相 220 V，制冷量 12.5 / 12.0 kW，840 × 840 × 高 288。5 匹一拖一的室外机是单相还是三相，图上的型号没有后缀，要向匠芯要完整型号。",
        "室外机：挂墙支架或落地基础按机型重量做，必须和支架、基础固定并做减振，四周按安装说明书留足进排风和检修空间，可靠接地并做防雷；装在屋面的先核屋面承重并做防水"
        "（JGJ 174-2010 第 5.3 节，GB 50243-2016 第 8.2.9、8.3.6 条）。挂在外墙上的，支架生根在梁、柱或经结构确认的墙体上，下方有人行通道的做防坠落措施。",
        "冷媒管：管径、最大配管长度和高差按该机型安装说明书，本套没有查到厂家数据；产品资料无法核算时等效长度不宜超过 70 m（JGJ 174-2010 第 3.4.2 条）。"
        "横管支吊架间距：铜管外径 6.4～9.5 的 1.2 m，12.7 以上的不大于 1.5 m；穿墙、穿楼板加套管（第 5.4.7、5.4.8 条）。气管、液管分别保温，保温材料不燃或难燃，室外段加硬质保护层（第 3.5.2、3.5.3 条）。",
        "冷媒系统试压：用干燥氮气做气密性试验，R410A 高压侧 4.0 MPa，保压 24 h，按温度修正后的压力降不大于试验压力的 1%（JGJ 174-2010 第 5.4.10 条）；再抽真空并保持，绝对压力不回升后充注，真空度按机型说明书。",
        "冷凝水管用建筑排水硬聚氯乙烯管，做防结露保温；室内机泄水支管坡度不宜小于 0.010，干管不宜小于 0.005、不应小于 0.003，不得有积水段，水平干管始端设扫除口；"
        "排到室外雨水沟或散水，出口留空气间隙，不得和室内雨水管直接连接，排入污水系统的要有空气隔断（GB 50736-2012 第 8.5.23 条）。和室内机用软接，完工做通水试验（GB 50243-2016 第 9.2.3、9.3.7 条）。",
        "风管：镀锌钢板，规格按 GB 50243-2016 表 4.1.3-2。水平支吊架间距：边长不大于 400 的不大于 4 m，大于 400 的不大于 3 m；悬吊的主干管直线段超过 20 m 设防晃支架；"
        "支吊架离风口、分支管不宜小于 200（第 6.3.1 条）。设备进出口用柔性短管，长 150～250；接风口的柔性风管不宜超过 2 m（第 5.3.7、6.3.5 条）。",
        "风管穿墙：穿防火墙、防火隔墙和楼板处设壁厚不小于 1.6 mm 的钢套管，风管和套管之间用不燃柔性材料封堵；防火阀离墙面不大于 200（GB 50243-2016 第 6.2.2、6.2.7 条）。哪些地方设防火阀由消防设计定。",
        "新风进风口：设在空气清洁处，下缘离室外地坪不宜小于 2 m，附近有排风口时进风口要低于排风口，避免进排风短路（GB 50019-2015 第 6.3.5 条）。本套的百叶都在二、三层窗洞上部或一层窗洞上部，离地高于 2 m。",
        "事故排风口：不朝向人员经常停留或通行的地方，和机械送风进风口的水平距离不应小于 20 m，不够时排风口高出进风口不得小于 6 m；排气含可燃气体时离可能有火花的地点大于 20 m（GB 50019-2015 第 6.4.5 条）。",
        "外墙开洞：优先利用现有窗洞上部（拆上部窗扇，装百叶和保温封板）；要新开洞的避开梁、柱，位置和尺寸经结构确认，洞口做防水和收口。",
        "施工顺序：先按实测原喷淋叠核风管、桥架、灯具和行车轨道，再放线、开洞；注塑区不吊顶，先核实梁格、行车动界及供料管廊，再放样集气与排热风管。",
    ],
))


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
        check2()
    else:
        main()
