# -*- coding: utf-8 -*-
"""厂区三维页（网页/稔田厂区三维.html）的数据：两栋 1F–3F 的房间（名字、面积、矩形）、楼层简介、轴线、连廊。
坐标一律是世界坐标（同厂区模型和仓储系统）：x 往东、y 往北；26栋原点 (0, −30)、28栋原点 (−2, 30)。
1F 取自仓储系统的布局导出（模型/_wms_layout_data.py，先跑 node 模型/export_wms_layout.mjs），2F / 3F 取自 floors_upper.py。
输出：网页/campus-src/campus_data.json（被 campus.ts 打包进页面）。
运行：python 模型/make_campus_data.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "模型"))
import floors_upper as FU  # noqa: E402

NS = {"json": json}
exec(open(os.environ.get("RT_WMS_DATA") or os.path.join(ROOT, "模型", "_wms_layout_data.py"), encoding="utf-8").read(), NS)   # RT_WMS_DATA：试跑时指到另一份布局数据
WMS = NS["WMS"]
OUT = os.path.join(ROOT, "网页", "campus-src", "campus_data.json")

ORIGIN = {"26": FU.ORIGIN_26, "28": FU.ORIGIN_28}
LEVELS = {"1F": 0.0, "2F": 4.8, "3F": 9.0}          # 楼面标高，同厂区模型 Z1 / Z2
AXES = {"x": [0.0, 9.0, 18.0, 27.0], "y": [0.0, 3.6, 10.733, 17.867, 25.0, 32.133, 39.267, 46.4, 50.0]}   # 外墙外皮 + 柱中线（局部）；旧模型的，没有 baxes 时用
# 11-18 每栋按装修公司实测图的外皮和柱中线（28栋取 1F 柱框中心）
BAXES = {"26": {"x": [0.0, 9.0, 18.0, 27.05], "y": [0.0, 4.0, 11.02, 18.02, 25.02, 32.04, 39.04, 46.06, 50.07]},
         "28": {"x": [0.0, 8.81, 17.68, 26.69], "y": [0.0, 3.9, 10.76, 17.64, 24.52, 31.4, 38.28, 45.15, 49.07]}}


def area(rects):
    return round(sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects), 1)


def world(b, r):
    ox, oy = ORIGIN[b]
    return [round(r[0] + ox, 3), round(r[1] + oy, 3), round(r[2] + ox, 3), round(r[3] + oy, 3)]


def room(name, rects, a=None, need=None, dept="", kind="", sub=False, note=""):
    return dict(name=name, rects=rects, area=round(a if a is not None else area(rects), 1), need=need, dept=dept, kind=kind,
                sub=sub, note=note)


floors = {}


def core_1f(b, r):
    """1F 北端「楼梯 / 货梯」在仓储系统里是一整块；11-10「画清楚货梯」：拆成楼梯、货梯两块，位置同 floors_upper.CORES（2F / 3F 一样）。
    其他房间原样返回 None。"""
    if r.get("kind") != "core" or "货梯" not in r["name"]:
        return None
    if b == "28":                                   # 11-18 28栋1F 按实测：楼梯 lx 0.2–8.87、货梯 8.87–12.43（同楼上实测布置图）
        y0, y1 = r["rects"][0][1], r["rects"][0][3]
        return [room("楼梯", [world(b, [0.2, y0, 8.87, y1])], kind="core", sub=True), room("货梯", [world(b, [8.87, y0, 12.43, y1])], kind="core", sub=True)]
    keep = [c for c in FU.CORES if "货梯" in c["name"] or ("楼梯" in c["name"] and c["rects"][0][1] > 40)]
    return [room(c["name"].replace("（现有）", ""), [world(b, q) for q in c["rects"]], kind="core", sub=True) for c in keep]


# ---------------------------------------------------------------- 1F（仓储系统布局）
# 11-21 傍晚 台数、各排几台按布局数据写（16 → 21 台），不再写死
_c26 = WMS["cells"]
_n26 = dict(all=len(_c26), old=sum(1 for c in _c26 if c.get("status") == "现有"), new=sum(1 for c in _c26 if c.get("status") == "新增"),
            fut=sum(1 for c in _c26 if c.get("status") == "未来增量"), east=sum(1 for c in _c26 if c["id"].startswith("A")), mid=sum(1 for c in _c26 if c["id"].startswith("B")))
# 12-02 机身改按官方外形以后，台间距离按布局数据算（此前写死「机身到机身约 2.0–2.2 m，人行净宽约 0.9–1.2 m」）：
# 北边那台机身南沿 → 南边那台机身北沿；人行净宽 = 北边那台机身南沿 → 南边那台北侧单元（缓存架、装箱位半宽 0.47）北沿
def _gaps26(pre):
    cs = sorted([c for c in _c26 if c["id"].startswith(pre)], key=lambda c: -c["yc"])
    body = [(a["yc"] - a["W"] / 2) - (b["yc"] + b["W"] / 2) for a, b in zip(cs, cs[1:])]
    # 12-02 夜 单元可以在机身南侧（东排掉头后）：北边那台最南的沿（机身或南侧单元）→ 南边那台最北的沿（机身或北侧单元）
    walk = [min(a["yc"] - a["W"] / 2, a["ly"] - 0.47) - max(b["yc"] + b["W"] / 2, b["ly"] + 0.47) for a, b in zip(cs, cs[1:])]
    return min(body), max(body), min(walk)
_n26.update({k + p: v for p, pre in (("A", "A"), ("B", "B")) for k, v in zip(("b0", "b1", "w"), _gaps26(pre))})
# 12-02 夜「先按现有 16 台摆，预留到 20 台」：预留机位（ZONES26 kind reserve 的 slots）单独数，东排 / 中排按框中心在 9 号柱列哪一边分
_rsv26 = [q for z in WMS["ZONES26"] if z["kind"] == "reserve" for q in z["slots"]]
_n26["lst"] = _n26["old"] + _n26["new"]
_n26.update(rsv=len(_rsv26), tot=len(_c26) + len(_rsv26), rA=sum(1 for q in _rsv26 if (q[0] + q[2]) / 2 > 9.5), rB=sum(1 for q in _rsv26 if (q[0] + q[2]) / 2 <= 9.5))
_n26["fut_s"] = "；另加 %d 台（清单外，按 180T 摆）" % _n26["fut"] if _n26["fut"] else ""   # 12-03 傍晚「你再加两台机」
_NOTE26_16 = ("%(all)d 台注塑机两排（按注塑部新厂机台需求明细：现有 %(old)d 台、新增 %(new)d 台%(fut_s)s；东排 %(east)d、中排 %(mid)d，机身按清单尺寸（含住友 280T 双色机 7.8 × 3.0 m）、离柱 ≥ 0.6 m，"
              "两排机尾对着 9 号柱列上的集中供料管廊，西墙边一条 1.6 m 竖向通道、AMR 走紧挨着的西车道（1.4 m），")   # 12-03 下午 新设备表 16 台，不再摆预留位
NOTE26 = ((_NOTE26_16 if not _rsv26 else "%(all)d 台注塑机两排（现有 %(old)d 台、新增 %(new)d 台；另留 %(rsv)d 个预留机位按 180T，一共 %(tot)d 个机位；东排 %(east)d 台 + 预留 %(rA)d、中排 %(mid)d 台 + 预留 %(rB)d，机身按设备清单尺寸，" if _rsv26 and not _n26["fut"] else
           # 12-03「预留和空区要摆180T的机器进行实际摆放」→「可以，改模型」：预留位按 180T 实摆的算机台（status 未来增量）。此前这一支写「未来增量 n 台按 180T 留位；东排 n、中排 n，机身按设备清单尺寸，」
           "%(all)d 台注塑机两排（设备清单 %(lst)d 台：现有 %(old)d 台、新增 %(new)d 台；另 %(fut)d 个预留位按 180T 摆上机台；东排 %(east)d、中排 %(mid)d，机身按设备清单尺寸、离柱 ≥ 0.6 m，"
           "两排机尾对着 9 号柱列上的集中供料管廊，西墙边一条 1.6 m 竖向通道、AMR 走紧挨着的西车道（1.2 m），") +
          "机身到机身东排 %(b0A).1f–%(b1A).1f m、中排 %(b0B).1f–%(b1B).1f m，扣掉机台旁的取件 / 装箱单元人行净宽最窄东排 %(wA).2f m、中排 %(wB).2f m）："
          "每台取件机械手、视觉检测、自动装箱；AMR 把满箱送到车间北头对接台，由连廊输送线送去 28栋") % _n26
SUB26 = ("%d 台注塑机（预留到 %d 台）· 视觉检测 · 自动装箱" % (_n26["all"], _n26["tot"]) if _rsv26 else "%d 台注塑机 · 视觉检测 · 自动装箱" % _n26["all"]) + ((" · %d 台行车" % sum(1 for c in WMS["CRANE26"]["cranes"] if not c.get("gantry")) + (" · 移动龙门架" if any(c.get("gantry") for c in WMS["CRANE26"]["cranes"]) else "")) if (WMS.get("CRANE26") or {}).get("cranes") else "") + (" · 百万级无尘" if WMS.get("CEIL26") else "")   # 12-02 行车；12-02 整层百万级无尘车间
r26 = [room("注塑大厅", [world("26", [0.2, 3.8, 26.8, 46.2])], kind="hall",   # 11-04 南端盐雾室、品检室拆掉并进来；东南角电房 11-11 恢复，不算大厅；11-21 南端那一间改办公室（补北隔墙），不再算大厅
            note=NOTE26)]
for r in WMS["ROOMS26"]:
    if core_1f("26", r):
        r26 += core_1f("26", r)
        continue
    r26.append(room(r["name"].replace("（现有）", "").replace("小间（现有盐雾室）", "盐雾室"), r["rects"], kind=r.get("kind", ""), sub=True))
# 11-21 截图标「预留房间，放多的中转物料、模具、杂物」：楼东侧那条附房 = 装修方案的「仓库 130 ㎡」（楼外，不在仓储系统的 ROOMS26 里；
# 尺寸取 参考资料/装修公司图纸_20261114/室外提取/室外.json：lx 29.65–33.05、南墙内皮 ly 12.84 到北墙内皮 51.04）。墙、门、屋顶在厂区模型里（build_campus.outbuildings）
r26.append(room("预留房间", [world("26", [29.65, 12.84, 33.05, 51.04])], kind="wall", sub=True,
                note="11-21 楼东侧那条附房（装修图上的「仓库」，3.4 × 38.2 ≈ 130 ㎡，和车间东墙隔 2.5 m 室外通道）做预留房间，放多出来的中转物料、模具、杂物；"
                     "西墙两樘 1.8 m 双开门，北边那樘正对车间东北出口。这间是装修方案新建的（现状只有电房北边一间小房）"))
floors["26-1F"] = dict(title="科孚注塑车间", sub=SUB26, rooms=r26)
rack = [[8.7, 8.4, 11.055, 29.25], [11.055, 3.9, 18.385, 29.25], [18.385, 3.3, 26.8, 29.25], [19.7, 29.25, 26.8, 29.7]]   # 11-10 重排（同 warehouse_28.py 的 ACR_AREAS）：7 排货架，北到工作站停靠位，东南角含南主通道和取箱口
UN = bool(WMS.get("UNMANNED"))                     # 28栋1F 无人 / 少人版：成品仓、包材仓改机器人货架（南区 + 西区 + 北区）
if UN:
    # 11-11 电房恢复：入库输送线贴电房北墙（ly 3.8–4.85，lx 12.385 以东），货架区南边界跟着让开
    rack = [[8.6, 9.57, 26.49, 27.3], [14.36, 5.02, 26.49, 9.57], [8.6, 27.3, 20.09, 31.9], [8.2, 31.9, 20.09, 37.84], [17.0, 37.84, 20.09, 42.9]]   # 11-18 按实测外壳重排：南段 + 北主通道、输送线前、北段（防静电房另列）、R4 东面北头   # 11-10 16:50：工作站西移，停靠带、车道 lx 9.1–12.7，北区货架从 R5（lx 14.06）起
    r28 = [room("机器人货架区", [world("28", q) for q in rack], kind="hall", note="%d 排 × 8 层，共 %s 箱位，6 台仓储机器人 + 1 台海康 F4U-1000 叉车机器人" % (len(WMS["RACK_CX"]), format(WMS["SLOT_COUNT"], ",")))]
else:
    r28 = [room("机器人货架区", [world("28", q) for q in rack], kind="hall", note="7 排（两头单面）× %d 列 × 8 层，共 %s 箱位，6 台仓储机器人" % (WMS["COLS_PER_SEG"] * len(WMS["SEGY"]), format(WMS["SLOT_COUNT"], ",")))]
for z in WMS.get("CAT_ZONES") or []:               # 11-10 货架按物料类别分区（成品、包材、电子……），每一类一个分区
    ps = z.get("parts") or [z]
    for p in ps:                                    # 一类货有几片时（成品：西、北两片）每片一个分区，说明里写这一类合计
        r28.append(room(z["name"] + "货架区" + ("（%s）" % p["tag"] if len(ps) > 1 else ""), [world("28", q) for q in p["rects"]], kind="store", sub=True,
                        note=("%s 箱位（%s共 %s 箱位）；估要约 %s 箱（%s）" % (format(p["slots"], ","), z["name"], format(z["slots"], ","), format(z["need"], ","), z["basis"])) if len(ps) > 1
                        else "%s 箱位；估要约 %s 箱（%s）" % (format(z["slots"], ","), format(z["need"], ","), z["basis"])))
for r in WMS["ROOMS28"]:
    if core_1f("28", r):
        r28 += core_1f("28", r)
        continue
    if r["name"] == "电子仓防静电房":                # 11-17：防静电房就是电子仓那条巷道，并进「电子仓货架区」那一项（改名、说明合在一起），不再另列一个重叠的分区
        ez = next((q for q in r28 if q["name"] == "电子仓货架区"), None)
        if ez is not None:
            rr = [world("28", q) for q in r["rects"]]   # 11-17 范围、面积用房间本身（含巷道口、到北墙），不用货架区
            ez.update(name=r["name"], note="%s。%s" % (ez["note"], r.get("note", "")), rects=rr, area=round(r.get("area") or area(rr), 1))
            continue
    r28.append(room(r["name"].replace("（现有）", ""), [world("28", q) for q in r["rects"]], a=r.get("area"), need=r.get("need"),
                    kind=r.get("kind", ""), sub=True, note=r.get("note", "")))
_ch = WMS.get("CHEM28") or {}
if _ch.get("outdoor"):                              # 11-19g 化学品仓搬到楼外东南角小房（不在 ROOMS28 里）：照样列进 28栋1F 的分区（标签、面积、说明）
    r28.append(room("化学品仓", [world("28", _ch["rect"])], need=_ch.get("need"), kind="wall", sub=True, note=_ch.get("note", "")))
# 货架之间的间距、主通道宽度（11-11「货架之间的间隔距离、通道的宽度也要标注出来」）：kind "gap" 的小矩形只用来放标签，
# width 是净宽（米，两位小数）。每条巷道每段一个，相邻巷道的标签南北错开，免得挤在一排
_cx, _sd = WMS["RACK_CX"], WMS["RACK_SIDES"]
_segs = WMS.get("RACK_SEGS") or [[0]] * len(_cx)
_from = WMS.get("RACK_FROM") or [1] * len(_cx)
_sgeo = WMS.get("RACK_SEG_GEO") or {}
_rx0 = lambda k: _cx[k] - (0.665 if "W" in _sd[k] else 0)
_rx1 = lambda k: _cx[k] + (0.665 if "E" in _sd[k] else 0)
_gap = lambda name, q, w: dict(room(name, [world("28", q)], kind="gap", sub=True), width=w)
for _a in range(len(_cx) - 1):
    for _j in sorted(set(_segs[_a]) & set(_segs[_a + 1])):
        _ga, _gb = _sgeo.get("%d:%d" % (_a, _j)), _sgeo.get("%d:%d" % (_a + 1, _j))
        if "E" not in (_ga["sides"] if _ga else _sd[_a]) or "W" not in (_gb["sides"] if _gb else _sd[_a + 1]):   # 巷道两边都要有货架面
            continue
        _y0, _y1 = WMS["SEGY"][_j]
        if _j == 0:
            _y0 += (max(_from[_a], _from[_a + 1]) - 1) * WMS["SLOT_PITCH"]
        _ym = (_y0 + _y1) / 2 + (2.4 if _a % 2 else -2.4)
        r28.append(_gap("货架间距", [_rx1(_a), _ym - 0.6, _rx0(_a + 1), _ym + 0.6], round(_rx0(_a + 1) - _rx1(_a), 2)))
_lh = WMS.get("LANE_HALF", 1)
_ny0, _ny1 = WMS["SEGY"][0][1], (WMS["SEGY"][1][0] if len(WMS["SEGY"]) > 1 else WMS["NY"] + _lh)
r28.append(_gap("北主通道", [_rx0(0) + 6.0, _ny0, WMS.get("EAST_AISLE_X1", 26.8), _ny1], round(_ny1 - _ny0, 2)))
if WMS.get("SY") is not None:
    r28.append(_gap("南主通道", [WMS.get("SY_X0") or _rx0(0), WMS["SY"] - _lh, WMS.get("EAST_AISLE_X1", 26.8), WMS["SY"] + _lh], round(2 * _lh, 2)))
floors["28-1F"] = dict(title="智能仓储", sub=("%s 箱位 · 货架按成品、包材、电子等类别分区 · 收货、检验、备料" if UN else "%s 箱位 · 收货、检验、备料 · 成品仓") % format(WMS["SLOT_COUNT"], ","), rooms=r28)

# ---------------------------------------------------------------- 2F / 3F
for fname, fl in FU.FLOORS.items():
    b, lv = fname[:2], fname[-2:]
    rooms = []
    for r in fl["rooms"]:
        kids = any(s.get("parent") == r["name"] for s in fl["rooms"])
        a = FU.group_total(fl, r) if kids else FU.room_area(fl, r)
        rooms.append(room(r["name"], [world(b, q) for q in r["rects"]], a=a, need=r["need"], dept=r["dept"], kind=r["kind"],
                          sub=bool(r.get("parent")), note=r.get("note", "")))
    title = FU.FLOOR_TITLES[fname].split("·", 1)[1].strip()
    floors["%s-%s" % (b, lv)] = dict(title=title, sub="", rooms=rooms)
for _fname, _fl in FU.FLOORS.items():                # 楼梯、货梯、洗手间（11-17 起按层取：楼上按实测布置图还原，两栋不一样）
    _b, _lv = _fname[:2], _fname[-2:]
    for c in FU.fl_cores(_fl):
        floors["%s-%s" % (_b, _lv)]["rooms"].append(room(c["name"].replace("（现有）", ""), [world(_b, q) for q in c["rects"]],
                                                          kind="core", sub=True))

# 通道宽度（11-05「过道和电梯厅、走道等等都要标出宽度」）：三维页的标签显示宽度
def _w(rects):
    q = max(rects, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
    return round(min(q[2] - q[0], q[3] - q[1]), 1)


for _f in floors.values():
    for _r in _f["rooms"]:
        if _r["kind"] in ("walk", "passage", "corridor"):
            _r["width"] = _w(_r["rects"])
for _name, _fl in FU.FLOORS.items():                  # 11-28 用户「需要计算和显示出真实不被占用的通道宽度」：楼上通道扣掉产线座位压进来的部分
    _b, _lv = _name[:2], _name[-2:]
    for _r in _fl["rooms"]:
        if _r["kind"] not in ("walk", "passage", "corridor"):
            continue
        _q = max(_r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        _cw, _full = FU.clear_width(_fl, _q)[:2]
        if _cw < _full - 0.01:
            for _x in floors["%s-%s" % (_b, _lv)]["rooms"]:
                if _x["name"] == _r["name"] and _x.get("width") is not None:
                    _x["clear"] = round(min(FU.clear_width(_fl, q)[0] for q in _r["rects"]), 2)
for _name, _fl in FU.FLOORS.items():                  # 12-02「标出这两条产线的间隔」→「全部都标」：每对相邻产线的台边间距、椅背间净宽、最窄处（世界坐标，三维页 lgaps）
    _b, _lv = _name[:2], _name[-2:]
    _ox, _oy = ORIGIN[_b]
    for _a, _bb in FU.line_pairs(_fl):
        _g = FU.line_gap(_fl, _a, _bb, FU.LINE_GAP_AT.get((_name, _a, _bb)))
        _X = lambda v: round(v + _ox, 3)
        floors["%s-%s" % (_b, _lv)].setdefault("lgaps", []).append(dict(
            a=_g["a"], b=_g["b"], e=[_X(v) for v in _g["e"]], c=[_X(v) for v in _g["c"]], y=round(_g["at"] + _oy, 3),
            n=[_X(v) for v in _g["n"]] if _g["n"] else None, ny=round(_g["ny"] + _oy, 3) if _g["n"] else None,
            by=_g["by"], w=_g["w"], cw=_g["cw"], nw=_g["nw"]))
for _name, _fl in FU.FLOORS.items():                  # 楼上走廊、电梯厅（不在房间表里）
    _b, _lv = _name[:2], _name[-2:]
    for _c in FU.corridors(_fl):
        for _q in _c["rects"]:
            floors["%s-%s" % (_b, _lv)]["rooms"].append(dict(room(_c["name"], [world(_b, _q)], kind="corridor", sub=True), width=_w([_q])))
for _z in WMS["ZONES26"]:                             # 26栋1F 的通道（物流、南北通道、参观通道）
    if _z["kind"] in ("aisle", "visit"):
        floors["26-1F"]["rooms"].append(dict(room(_z["name"], [_z["rect"]], kind="walk", sub=True), width=_w([_z["rect"]])))
    elif _z["kind"] == "nc":                         # 11-16 不合格品区（品质反馈），地面划区
        floors["26-1F"]["rooms"].append(room(_z["name"], [_z["rect"]], kind="open", sub=True,
                                             note="注塑的不合格品（视觉检测判退、首件不合格等）；西侧装卸口旁，地面红线划区、挂标识，不砌墙"))
    elif _z["kind"] == "reserve":                    # 11-21 深夜 两排加密后的预留机位（按 120T 留），每个一个标签
        for _s in _z["slots"]:
            floors["26-1F"]["rooms"].append(room("预留机位", [_s], kind="open", sub=True,
                                                 note="预留机位，按 180T（机身 5.0 × 1.33 m）留，框里含机台旁边取件、装箱、缓存单元的位置；现在空着、地面划线，上机台时再加管廊阀组和 AMR 停靠点"))
    elif _z["kind"] == "raw":                        # 11-17 原料 / 中央供料区：南端楼梯和电房之间那一间，地面划区
        floors["26-1F"]["rooms"].append(room(_z["name"], [_z["rect"]], kind="open", sub=True, note=(WMS.get("RAW26") or {}).get("note", "")))
        _f = WMS.get("FIRE26")                       # 12-03 原料暂存间（防火墙小间，丙类中间仓库）
        if _f:
            floors["26-1F"]["rooms"].append(room(_f["name"], [_f["rect"]], a=_f["area"], kind="open", sub=True, note=_f["note"]))
    elif _z["kind"] == "charge":                     # 11-27 AMR 充电区：东墙边一条最南头，不单独隔间（上午隔过充电间，下午拆掉）
        floors["26-1F"]["rooms"].append(room(_z["name"], [_z["rect"]], kind="open", sub=True,
                                             note="贴北隔墙西段（货淋室南门东边），4 个充电位一字排，车头朝北、充电桩贴隔墙，不隔间，车位中心距 1.1 m（车之间 0.2 m）；12-07 北横通道挪到南边 ly 37.8（东排最北那台的位置），AMR 在北横通道上开到车位正南、原地转向朝北直着开约 2.7 m 进去，充完倒回北横通道接着往东去提升机对接台"))   # 12-07 此前：12-04 晚 按用户框的位置…北横通道西段让到南边（ly 38.75）绕过去…车之间约 0.1 m，停车精度待海柔确认   # 12-04 晚 此前：12-04 挪到西北角：北横通道南边…车头朝南…   # 12-04 下午 此前：东墙边一条最南头…车头朝东…

# 12-02 用户「主通道宽度这么重要的信息为什么不标注？」：平面模式给每条有宽度的通道、走廊、电梯厅画宽度尺寸线（wd，世界坐标），
# 楼上扣掉压进来的座位、线边单机（FU.seat_zones）标净宽；通道分几块的，量净宽最小的那块（和鸟瞰标签的「净」一致），一样就量最大的
_zones = {"%s-%s" % (k[:2], k[-2:]): [world(k[:2], z) for z in FU.seat_zones(fl)] for k, fl in FU.FLOORS.items()}
for _k, _f in floors.items():
    for _r in _f["rooms"]:
        if _r.get("width") is None or _r["kind"] == "gap":
            continue
        _fr = 0.5 if _r.get("name") == "东侧人行道" else 0.3   # 12-03 晚 东侧人行道紧挨东车道、长度差不多：尺寸线错开，不然两个「宽」字叠在一起
        _r["wd"] = min(((FU.aisle_dim(q, _zones.get(_k, []), _fr), (q[2] - q[0]) * (q[3] - q[1])) for q in _r["rects"]
                        if min(q[2] - q[0], q[3] - q[1]) > 0.5),
                       key=lambda t: (round(t[0]["cw"], 2) if t[0]["c"] else 99, -t[1]))[0]

# 11-27 目视化（厂区三维页 visual.ts）：楼上各层的产线台（线头朝向）、门（装修图门洞）、风淋入口，世界坐标。
# 线头：南北向的线在北头，包装台往北出、线头在南头；东西向的（26栋2F 线5）在西头（同 floors_upper.CAD_DEV 的说明）
def _head(ln):
    q = ln["rect"]
    if q[3] - q[1] >= q[2] - q[0]:
        return "s" if ln.get("out") == "n" else "n"
    return "w"


VIS = {}
for _name, _fl in FU.FLOORS.items():
    _b, _lv = _name[:2], _name[-2:]
    VIS["%s-%s" % (_b, _lv)] = dict(
        lines=[dict(n=ln["name"], r=world(_b, ln["rect"]), head=_head(ln)) for ln in _fl.get("lines", []) if ln.get("name")],
        doors=[dict(id=d.get("id", ""), s=world(_b, d["seg"]), t=d.get("type", ""),
                    **({"swing": d["swing"]} if d.get("swing") else {})) for d in _fl.get("doors_cad", [])],
        entries=[dict(n=e[0], r=world(_b, e[1]), dir=e[2]) for e in _fl.get("entries", [])],
    )

data = dict(
    levels=LEVELS,
    buildings={b: dict(name=b + "栋", origin=list(ORIGIN[b]), size=[FU.FLOORS[b + "栋2F"].get("shell", {}).get("W", 27.0), FU.FLOORS[b + "栋2F"].get("shell", {}).get("D", 50.0)]) for b in ("26", "28")},
    blevels={b: FU.bld_levels(b) for b in ("26", "28")},     # 11-17：楼面标高按栋（实测层高）
    axes=AXES,
    baxes=BAXES,
    floors=floors,
    links={"1F": dict(name="1F AGV 连廊", rects=WMS["LINK_RECTS"], note="直的，宽约 %.2f m，进、出各一条 AMR 车道（满箱去 28栋、空箱回 26栋），西边另有一条地牛 / 人行道（26栋 楼上的成品托走这里）" % (WMS["LINK_RECTS"][0][2] - WMS["LINK_RECTS"][0][0]))},   # 3F 人行连廊 11-04 已去掉
    lobbies={"26": [12.0, 44.8], "28": [12.0, 44.8]},   # 各层电梯厅（局部）：漫游换楼层时落在这里
    vis=VIS,
)
# 英文（11-03：页面要中英双语）：名称、备注、标题都配一份英文，术语表查不到就停，免得英文页漏中文
import i18n_en as I18N  # noqa: E402


def _en(s):
    if not s:
        return s
    t = I18N.en(s)
    if t is None:
        raise SystemExit("术语表缺：" + s)
    return t


for fl in data["floors"].values():
    fl["title_en"], fl["sub_en"] = _en(fl["title"]), _en(fl["sub"])
    for r in fl["rooms"]:
        r["name_en"], r["note_en"] = _en(r["name"]), _en(r["note"])
    for g in fl.get("lgaps", []):
        g["a_en"], g["b_en"], g["by_en"] = _en(g["a"]), _en(g["b"]), [_en(x) for x in g["by"]] if g["by"] else None
for lk in data["links"].values():
    lk["name_en"], lk["note_en"] = _en(lk["name"]), _en(lk["note"])
for b in data["buildings"].values():
    b["name_en"] = _en(b["name"])
# 11-30 装修公司的灯、空调（三维页「装修」图层，./fitout.ts）：模型/天车装修调整/ceiling_items.json，从匠芯 11-28 天花布置图、11-24 空调布置图读出，楼内局部坐标
_CI = os.path.join(ROOT, "模型", "天车装修调整", "ceiling_items.json")
if os.path.exists(_CI):
    _ci = json.load(open(_CI, encoding="utf-8"))
    _fk = {"28栋2F": "28-2F", "28栋3F": "28-3F", "26栋2F": "26-2F", "26栋3F": "26-3F", "26栋1F": "26-1F", "28栋1F": "28-1F"}
    data["fitout"] = {_fk[k]: dict(ceiling=v["ceiling"], h=4.0 if k.endswith("1F") else 3.0,     # 1F 灯吊在梁下（最低梁底约 4.3 m），示意 4.0 m
                                   lamps=[[l["x"], l["y"], l["w"], l["h"], 1 if l["typ"] == "板灯" else 0] for l in v["lamps"]],
                                   ac=v["ac"], pipes=v["pipes"], src=v["src"]) for k, v in _ci.items() if k in _fk}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT + ".tmp", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
os.replace(OUT + ".tmp", OUT)
print("saved", OUT, {k: len(v["rooms"]) for k, v in floors.items()})
