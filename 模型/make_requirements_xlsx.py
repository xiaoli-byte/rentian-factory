# -*- coding: utf-8 -*-
"""各部门需求分配表（10-29 需求调查全部条目 → 放在哪栋哪层、多大）→ 布局规划/各部门需求分配（261029）.xlsx，
另写 模型/各层布局数据.json（网页用）。楼上各层来自 floors_upper.py，1F 来自仓储系统布局（28栋）和 layout_26（26栋）。
运行：python -X utf8 模型/make_requirements_xlsx.py
"""
import json
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import floors_upper as FU  # noqa: E402

ROOT = r"D:\稔田新办公楼"
OUT = os.path.join(ROOT, "布局规划", "各部门需求分配（261029）.xlsx")
JS = os.path.join(ROOT, "模型", "各层布局数据.json")
FONT = "微软雅黑"
f_n, f_b, f_t = Font(name=FONT, size=10), Font(name=FONT, size=10, bold=True), Font(name=FONT, size=14, bold=True)
f_s, f_red = Font(name=FONT, size=9, color="666666"), Font(name=FONT, size=10, bold=True, color="C0392B")
fill_h, fill_cat, fill_sum = PatternFill("solid", fgColor="E8EAED"), PatternFill("solid", fgColor="F3F4F6"), PatternFill("solid", fgColor="FDECEE")
fill_warn = PatternFill("solid", fgColor="FFF4E5")
thin = Side(style="thin", color="C9CCD1")
bd = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")


def wms():
    """仓储系统布局数据（export_wms_layout.mjs 写的 模型/_wms_layout_data.py）：28栋1F 各分区的面积、说明、货架数，26栋1F 的注塑机台数。"""
    ns = {"json": json}
    exec(open(os.path.join(ROOT, "模型", "_wms_layout_data.py"), encoding="utf-8").read(), ns)
    return ns["WMS"]


# 需求表里 28栋1F 的条目 → 仓储布局里的分区名。这几行的面积和说明直接取分区自己的（warehouse_28.py 维护），1F 重排后不用再手改
# （11-10：floors_upper.OTHER 里手抄的说明落后了几轮，还写着 2,816 箱位、成品 114 托位、检验区在走廊西头约 16 m²）
ROOM_28_1F = {"仓库/成品仓": "成品仓", "仓库/电池仓": "电池仓", "仓库/收货区": "收货区", "仓库/检验区": "检验区",
              "仓库/备料区": "备料区", "仓库/仓库办公区": "工作站操作区",
              "仓库/电子仓": "电子仓防静电房"}   # 11-17 电子仓单独做防静电房（围起机器人货架的电子仓巷道）


SHARED_SHORT = {}     # 合用一间且合计面积不够的需求键 → 差额（planned() 填）


def planned(W):
    """需求键 → (楼层, 本稿面积, 说明)；W = wms()"""
    out = {}
    for fname, fl in FU.FLOORS.items():
        for r in fl["rooms"]:
            if not r.get("req"):
                continue
            kids = any(s.get("parent") == r["name"] for s in fl["rooms"])
            a = FU.group_total(fl, r) if kids else FU.room_area(fl, r)
            prev = out.get(r["req"])
            out[r["req"]] = (fname, round(a + (prev[1] if prev else 0), 1), r["note"])
            need_all = r.get("need")                         # 11-27 合用一间时 CAD_META 的 need 是几项需求的合计：房间比它小就把合用的那几行也标面积不足
            short = isinstance(need_all, (int, float)) and a < need_all - 3
            for k in r.get("also", []):                      # 合用一间：其他部门的需求也对到这间，面积只算在主需求那行，免得重复
                out[k] = (fname, None, "和「%s」合用一间（面积算在 %s 那行%s）：%s" % (
                    r["name"], r["req"], "；这间共 %d ㎡，合用的几项需求合计 %d ㎡，少 %d ㎡" % (round(a), need_all, round(need_all - a)) if short else "", r["note"]))
                if short:
                    SHARED_SHORT[k] = round(a - need_all)
    for k, (where, a, note) in FU.OTHER.items():
        if k in out:
            continue
        out[k] = (where, FU.F1_AREAS.get(k, a), note)
    # 28栋1F：面积、说明按仓储布局数据现取；分区改名或取消了就保留上面 OTHER / F1_AREAS 的后备
    rooms = {r["name"]: r for r in W["ROOMS28"]}
    for k, nm in ROOM_28_1F.items():
        r = rooms.get(nm)
        if r is not None and k in out:
            out[k] = (out[k][0], r.get("area", out[k][1]), r.get("note") or out[k][2])
    UN = bool(W.get("UNMANNED"))                 # 28栋1F 无人 / 少人版：成品、包材按箱进机器人货架
    CZ = {z["key"]: z for z in W.get("CAT_ZONES") or []}     # 11-10 货架按物料类别分区
    cz = lambda k: "%s 箱位，估要约 %s 箱（%s）" % (format(CZ[k]["slots"], ","), format(CZ[k]["need"], ","), CZ[k]["basis"])
    esd = rooms.get("电子仓防静电房")
    if "elec" in CZ and "仓库/电子仓" in out and esd is not None:   # 11-17：机器人货架的电子仓巷道整条围成防静电房
        out["仓库/电子仓"] = (out["仓库/电子仓"][0], esd["area"], "%s（%s）" % (esd.get("note", ""), cz("elec")))
    elif "elec" in CZ and "仓库/电子仓" in out:
        out["仓库/电子仓"] = (out["仓库/电子仓"][0], out["仓库/电子仓"][1], "不单独隔间：机器人货架里划一条巷道作电子区（%s）；料箱、工作站防静电，整个货架区按电子料控温湿度" % cz("elec"))
    if "hw" in CZ and "仓库/半成品仓" in out:
        out["仓库/半成品仓"] = (out["仓库/半成品仓"][0], out["仓库/半成品仓"][1], "不单独隔间：半成品出库只占 1.4%%，多是小件，和五金合用一条巷道（五金 / 半成品区 %s）" % cz("hw"))
    if UN:
        pal = len([p for p in W.get("FLOOR_PALLETS28", []) if p["block"] == "SHIP"]) + len(W["SHIP"]["build"]) + len(W["SHIP"]["staging"])
        fgp = sum(s["pos"] for s in W.get("SHELVES28", []) if s["block"] == "FG")
        if fgp:                                  # 11-12 西南角改回成品托盘货架
            fa = next((r["area"] for r in W["ROOMS28"] if r["name"] == "成品仓"), 0)
            out["仓库/成品仓"] = (out["仓库/成品仓"][0], fa, "西南角成品仓：横梁式托盘货架 3 层共 %d 托位（带卡板整托存放），从西南门出货；%s"
                             "上架、下架和送到西南门里的交接位都用海康机器人 F4U-1000 堆高式叉车机器人" % (fgp, "装得进箱的小件成品另在机器人货架北区划两条巷道（%s）；1 号工作站码托，" % cz("fg") if "fg" in CZ else "11-18 按 ISO 13485 地面黄线划区（是否要实体隔断待合规人员答复），成品只进这里的托盘货架、机器人货架里不放成品；北头设成品待放行区；"))
        else:
          out["仓库/成品仓"] = (out["仓库/成品仓"][0], 0, ("机器人货架西边两条巷道和北区最西两条巷道划作成品区（%s）；" % cz("fg") if "fg" in CZ else "") + "不再单设库房：成品按箱进机器人货架（纸箱 ≤ 600 × 400 × 600、≤ 30 kg，可定制 50），1–2 号工作站码托出货，K1200 把整托送到出货待发区；"
                           "超规格的整托放地面，共约 %d 个托盘位（原托盘货架 174 托位）" % pal)
    k = "仓库/塑胶仓"
    if k in out:
        single = len(W["RACK_SIDES"][0]) == 1 and len(W["RACK_SIDES"][-1]) == 1
        out[k] = (out[k][0], out[k][1], "智能仓储（机器人货架 %d 排%s × %d 列 × %d 层，%s 箱位，分 A / B / C 区）代替；注塑件、小件料的 B / C 类都进这里"
                  % (len(W["RACK_CX"]), "（两头单面）" if single else "", W["COLS_PER_SEG"], len(W["LEV"]), format(W["SLOT_COUNT"], ",")))
        if UN:
            AREA_RECTS = ([8.6, 9.57, 26.49, 27.3], [14.36, 5.02, 26.49, 9.57], [8.6, 27.3, 26.49, 31.9], [8.2, 31.9, 26.49, 37.84], [17.0, 37.84, 26.49, 42.9])   # 11-18 按实测外壳重排后的机器人货架区（含防静电房，下面再扣）
            a = sum((q[2] - q[0]) * (q[3] - q[1]) for q in AREA_RECTS)
            z = next((r["area"] for r in W["ROOMS28"] if r["name"] in ("大件包材区", "整托 / 大件包材区")), 0)   # 11-27 房名早改成「大件包材区」，原来按旧名找、一直写成约 0 m²
            pk = sum(s["pos"] for s in W.get("SHELVES28", []) if s.get("block") == "PK")
            rn = sum(r["area"] for r in W["ROOMS28"] if r["name"] in ("退货区", "不合格品区"))   # 11-17 品质反馈补回（需求表的不良品仓）
            if esd is not None:                      # 11-17 电子仓防静电房在机器人区里面，单独算在「电子仓」那一行：扣掉它和上面货架区重叠的那部分
                for e in esd["rects"]:
                    a -= sum(max(0, min(e[2], q[2]) - max(e[0], q[0])) * max(0, min(e[3], q[3]) - max(e[1], q[1])) for q in AREA_RECTS)
            out[k] = (out[k][0], round(a + z + rn, 1), "智能仓储代替（无人 / 少人版）：机器人货架 %d 排 × %d 层共 %s 箱位（11-18 按实测外壳重排，货离墙 0.5 m、离柱 0.3 m），塑胶、五金、线材、硅胶、电子、"
                      "半成品和装得进箱的包材、成品都进这里；进不了箱的大件包材放大件包材区（约 %d m²%s）" % (len(W["RACK_CX"]), len(W["LEV"]), format(W["SLOT_COUNT"], ","), round(z), "，3 层托盘货架 %d 托位" % pk if pk else "")
                      + ("；不良品放退货区（托盘货架南头）、不合格品区（收货区南边），共约 %d m²，地面红线划区" % round(rn) if rn else "")
                      + ("。货架按类别分区（一条巷道一类）：" + "、".join("%s %s 箱位" % (v["name"], format(v["slots"], ",")) for v in CZ.values()) if CZ else ""))
    k = "品质部/IQC来料检验房"
    if k in out and "检验区" in rooms:
        out[k] = (out[k][0], out[k][1], "需求表放 26栋1F，但 26栋1F 已排满注塑；建议和 28栋1F 仓库检验区（约 %d m²）合用，来料收货、检验在一处，待品质部、仓库定"
                  % round(rooms["检验区"]["area"]))
    return out


def status(need, plan_floor, plan_area, req_floor, key=""):
    if key == "仓库/塑胶仓":
        return "智能仓储代替"
    if (key == "仓库/电子仓" and not plan_area) or key == "仓库/半成品仓" or (key == "仓库/成品仓" and plan_area == 0):   # 11-17 电子仓单独做了防静电房就按面积对   # 11-06 并进 ACR；无人版成品也按箱进 ACR
        return "并入其他区"
    if plan_floor == "去掉":
        return "已去掉"
    if "建议" in plan_floor:
        return "建议位置"
    if plan_floor.startswith("待定"):
        return "待定"
    if plan_floor in ("26栋后面的棚", "门卫室旁", "28栋外围", "26栋楼顶", "各层现有洗手间") or "建议" in plan_floor:
        return "楼外 / 现有"
    if isinstance(need, (int, float)) and need > 0 and isinstance(plan_area, (int, float)) and plan_area < need - 3:
        return "面积不足"
    if req_floor not in ("（未写）",) and plan_floor != req_floor and req_floor.endswith("F"):
        return "挪了楼层"
    return "按需求"


# 仓储搬运设备（11-12「写进需求表」）。台数依据：金蝶 KY 2025-11-01～2026-10-31 已审核单据（周一到周六共 300 天），
# 仓储系统仿真（11-12，server/dist）；仓库按两班约 16 小时作业（11-12）。地牛、电动堆高车按作业点估，不是数据。
# 金蝶每工作日：成品仓发货单 平均 / 9–10 月 / P90 = 13 / 17 / 26，入成品仓的生产入库单 25 / 31 / 38，采购入库单 187 / 241 / 274；
# 取箱次数（同一料号当天多行合并）9–10 月约 990 次 / 天，忙月周一约 1,260；不合并约 1,640。
def equipment(W):
    """仓储搬运设备表的行：(设备, 型号, 数量, 用在哪里, 台数依据, 现有 / 新增, 待确认)"""
    S = W["ROBOT_SPEC"]
    n_acr, n_amr, spare = W["ACR_COUNT"], W["AMR_COUNT"], len(W.get("AMR_BAYS_SPARE") or [])
    n26 = len(W["cells"])
    ne26, nm26 = sum(1 for c in W["cells"] if c["id"].startswith("A")), sum(1 for c in W["cells"] if c["id"].startswith("B"))
    C = W.get("LINK_CONV")
    fg = sum(s["pos"] for s in W.get("SHELVES28", []) if s["block"] == "FG")
    return [
        ("仓储机器人（ACR）", "%s（%s）" % (S["ACR"]["name"], S["ACR"]["model"]), n_acr,
         "28栋1F 机器人货架 ↔ 工作站、入库输送线：出库取箱、拣完回库、注塑满箱上架",
         "按两班约 16 小时：金蝶 9–10 月每天约 990 次取箱，约 62 箱 / 时；忙月周一约 1,260 次，约 79 箱 / 时。"
         "仿真：6 台约 80 箱 / 时到顶，再加车也不会更快（通道堵）；4 台忙月 86% 在忙、忙的日子 94%，坏一台就积压；5 台是最低限度。",
         "新增",
         "WMS 要把同一料号当天的多次出入库合并成一次取箱，否则每天约 1,640 次、约 100 箱 / 时，6 台也跟不上；最终台数请海柔用金蝶数据做吞吐量仿真核定"),
        ("搬运 AMR", "%s（%s）" % (S["AMR"]["name"], S["AMR"]["model"]), n_amr,
         "只在 26栋1F 跑（11-21 连廊改双层辊道输送线后不过连廊、不进 28栋）：沿单向环线在参观通道取注塑机满箱、换上空箱，送到北头对接台放上输送线上层，"
         "再从下层取空箱；顺带把下层送来的齐套料箱送到 26栋 垂直输送机东面的对接口，带走楼上下来的空箱",
         "11-21 注塑机加到 %d 台（两排：东 %d、中 %d），两班 16 小时仿真（每箱 20 模、30–40 秒一模是假设，%d 台都开约 105 箱 / 时）："
         "3 台忙碌约 84 %%，8 小时后电量只剩 25–55 %%，两班撑不下来；4 台忙碌约 66 %%，16 小时后电量还有 99 %%，注塑机等空箱约 0.1 %%。"
         "11-12 按 13 台注塑机定 3 台，11-21 加到 4 台。电池按每次充满跑约 6 小时、充电约 1.6 小时估，是假设，要海柔给实际参数。" % (16, 8, 8, 16),   # 12-03 仿真记录写死当时的台数，不跟现在走
         "新增",
         "充电位 %d 个在 26栋 东南角（东侧通道东边一排，车头朝东，充电桩在车头前）；A3-G 在对接台从输送线上、下两层放取箱（下层箱底约 0.36 m）要海柔确认；"
         "每台注塑机实际每小时出几箱（现按约 5 箱估）要注塑部给" % n_amr),
        *([("连廊双层辊道输送线", "型号待定（双层辊道，宽约 0.8 m）", 1,
            "26栋 北头对接台 → 连廊 → 28栋 原 AMR 间 → 入库输送线西头（顶升移载接入），约 %.1f m；上层满箱往 28栋，下层空箱、齐套箱回 26栋"
            "（空箱从入库线东头空箱口沿下层往西约 %.1f m 再转进连廊）" % (C["len"], C["lin"]),
            "11-21 仿真（%d 台注塑机、两班 16 小时）：每小时约 105 箱满箱，上层最多同时 3–4 箱，进入库线没堵过；速度 0.5 m/s、箱距 0.7 m 是假设。" % 16,
            "新增",
            "连廊两头防火卷帘下的输送线要做断开段、火警时先清空（消防设计确认）；速度、顶升移载、两栋地坪高差请输送线厂家确认；和海柔调度系统对接")] if C else []),
        ("叉车机器人", "%s（%s）" % (S["AGV"]["name"], S["AGV"]["model"]), 1,
         "成品仓托盘货架（3 层 %d 托位）上架、下架；楼上下来的成品整托从货梯门前经叉车通道、成品仓东墙 AGV 门运进成品仓（11-18）；整托 / 大件包材区上下架；西南门口厢式货车装卸（叉车不出门）" % fg,
         "金蝶每工作日：成品仓发货单平均 13 张、9–10 月 17、忙的日子 26；入成品仓的生产入库单 25 / 31 / 38；发货单数量中位数 100 件，多数是零散小单。"
         "按最宽口径（忙的日子 64 张单、每张 2 托）约 130 托次；仿真一车 6 托卸货加上架约 4–6 分钟，约 1 分钟一托，合计约 2 小时，16 小时里很宽裕，电量也够（连续工作 6–8 小时）。",
         "新增",
         "金蝶里没有托盘数据，托数是估的：请仓库报每天实际进出多少托"),
        ("电动堆高车（人工驾驶）", "型号待定", 1,
         "西北收货门卸货；叉车机器人故障、保养时顶上做托盘上下架",
         "托盘货架最上层约 2.7 m，地牛和人够不着；叉车机器人只有 1 台，要有一台人工能上下架的车备用（11-12 定加）。",
         "建议新增",
         "要能在 2.05 m 托盘巷道里对 1.2 × 1.0 m 托盘直角堆垛；先看现有设备里有没有"),
        ("地牛（手动液压托盘车）", "—", 6,
         "收货门 → 检验区 → 上架工作站 2 台；备料区 → 货梯上楼 1 台；备料区 → 26栋 1 台（不走连廊，从西北卷帘门出去、走室外到 26栋 西北卷帘门、货梯上楼）；"
         "楼上两个包装车间（28栋2F ①、26栋3F ②）成品下楼码托各 1 台",
         "按作业点估，不是数据：9–10 月每天约 240 张采购入库单（多数是零散到货）；配好的料送楼上产线和 26栋；成品从包装车间经货梯下 1F。",
         "现有，随搬迁",
         "现有设备登记表「现有叉车 / 地牛数量」生产部还没填；够不够以现有数量为准，不够再补"),
    ]


def main():
    W = wms()
    P = planned(W)
    wc = [r for r in W["ROOMS28"] + W["ROOMS26"] if r["name"] == "洗手间"]       # 1F 洗手间：只有 28栋 一间（11-10 下午「注塑的洗手间可以不要」，26栋1F 那间去掉）
    if len(wc) != 1:
        raise SystemExit("1F 洗手间不是只有 28栋 一间了（现在 %d 间）：说明页和「待决定」里洗手间那两句要改" % len(wc))
    wc_1f = round(sum((q[2] - q[0]) * (q[3] - q[1]) for r in wc for q in r["rects"]) / len(wc))
    rows = []
    for dept, room, need, req_floor in FU.SURVEY:
        key = "%s/%s" % (dept, room)
        where, a, note = P.get(key, ("待定", None, "没排"))
        st = status(need, where, a, req_floor, key)
        if key in SHARED_SHORT and st == "按需求":
            st = "面积不足"
        rows.append(dict(dept=dept, room=room, need=need, req_floor=req_floor, floor=where, area=a, status=st, note=note, gap=SHARED_SHORT.get(key)))

    UP = ("26栋2F", "26栋3F", "28栋2F", "28栋3F", "（未写）")
    up_need = sum(r["need"] for r in rows if r["req_floor"] in UP and r["need"] and r["status"] != "已去掉")
    up_cap = sum(v["cap"] for v in FU.summary().values())
    gap = round(up_need - up_cap, -1)
    wb = Workbook()
    ws = wb.active
    ws.title = "说明"
    lines = [
        ("稔田厂区 · 各部门需求分配（按 10-29《新厂房各部门需求调查（总表261029）》全部条目）", f_t),
        ("2026-10-30 · 这是布局建议稿，面积是图上量的，不是报价", f_s),
        ("", f_n),
        ("依据", f_b),
        ("· 26栋 = 靠 G107 大门那栋（厂区模型 1栋），28栋 = 北边那栋（模型 2栋）。", f_n),
        ("· 结构按 1幢 1F / 2F / 3F 消防疏散平面图：柱子、楼梯、货梯、洗手间和出口不动，现租户的轻隔墙不保留（两栋 1F 南端的盐雾室、品检室按11-04、11-09 的决定拆掉；东南角的电房两栋都保留，11-11）；28栋没有消防图，按同结构假设。", f_n),
        ("· 楼上每层统一：走廊沿 9 m 柱列连通两座楼梯，北端电梯厅连货梯和洗手间；西带进深 6.8 m 放小房间和仓位，东带进深 17.8 m 放车间、实验室和大房间。", f_n),
        ("· 每层可分配约 1,113 m²（扣楼梯、货梯、洗手间、走廊、电梯厅）。", f_n),
        ("", f_n),
        ("结论", f_b),
        ("· 需求表合计 7,697 m²。1F 两栋已排满（注塑、智能仓储）；楼上四层需求 %s m²（扣掉11-03 去掉的房间），可分配约 %s m²，%s"
         % (format(up_need, ",.0f"), format(up_cap, ",.0f"),
            "差约 %d m²，没法全部按需求面积排下。" % gap if gap > 50 else "总量基本持平，但有几个车间仍比需求小。"), f_n),
        ("· 需求表本身给 26栋2F 排了 1,800 m²，一层放不下。本稿把包装车间② 挪到 26栋3F（和它包装的塑胶-包胶产品同层），PE 设备存储间待定（工装治具间在 26栋2F 治具房，11-28 西头隔出茶水间后约 22 m²，比需求少 78）。", f_n),
        ("· 面积不足的：%s；PE 设备存储间 150、IQC 50 没在楼里排。" % "、".join(
            "%s %d" % (r["room"], round(r["area"] - r["need"]) if r["area"] is not None else r["gap"]) for r in rows if r["status"] == "面积不足"), f_n),
        ("· 11-03 去掉的：28栋2F 镭雕房、超声房、电池分容房，28栋3F 生产辅料房（需求表里还在，状态写「已去掉」，不计入楼上需求）；老化房改放 28栋2F 无尘车间东北角。", f_n),
        ("· 办公面积需求偏小：生产 / 品质 / PE 37 卡位只报 70 m²，大货采购 12 工位和 PMC 共用 60 m²；按每人约 4 m² 要 200 m² 以上。", f_n),
        ("· 洗手间：需求 200 m²（每层 50）；现有 2F、3F 每层约 15 m²，28栋1F 新建一间约 %d m²（11-10，货梯东边；26栋1F 注塑车间不设）；离需求还差，再扩建要占车间面积，待定。" % wc_1f, f_n),
        ("", f_n),
        ("各表", f_b),
        ("· 需求分配：需求表每一条放在哪栋哪层、本稿面积、差额、状态。", f_n),
        ("· 楼层汇总：每层可分配面积、已排面积、按部门分。", f_n),
        ("· 仓储搬运设备：仓储机器人、AMR、叉车机器人、电动堆高车、地牛的台数、用在哪里和台数依据。", f_n),
        ("· 待决定：需要管理层或部门拍板的事。", f_n),
        ("· 平面图见 效果图/各层布局/（平面_26栋2F.png 等、楼层分配总览.png）。", f_n),
    ]
    for i, (t, f) in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=t)
        c.font = f
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 140

    sh = wb.create_sheet("需求分配")
    H = ["序号", "部门", "功能间", "需求面积（m²）", "需求表楼层", "本稿位置", "本稿面积（m²）", "差额（m²）", "状态", "说明"]
    Wd = [6, 12, 26, 13, 16, 22, 13, 11, 12, 70]
    sh.cell(row=1, column=1, value="需求分配（需求表全部条目）").font = f_t
    sh.cell(row=2, column=1, value="差额 = 本稿 − 需求；需求为空或 0 的不算差额。车间面积含需求表写在备注里的子房间（暂放仓、休息区、电晕房等）。").font = f_s
    for j, (h, w) in enumerate(zip(H, Wd), 1):
        c = sh.cell(row=4, column=j, value=h)
        c.font, c.fill, c.border, c.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        sh.column_dimensions[chr(64 + j)].width = w
    r0 = 5
    for i, r in enumerate(rows):
        row = r0 + i
        vals = [i + 1, r["dept"], r["room"], r["need"], r["req_floor"], r["floor"], r["area"], None, r["status"], r["note"]]
        for j, v in enumerate(vals, 1):
            c = sh.cell(row=row, column=j, value=v)
            c.font, c.border, c.alignment = f_n, bd, wrap
        sh.cell(row=row, column=8, value='=IF(AND(ISNUMBER(D%d),D%d>0,ISNUMBER(G%d)),G%d-D%d,"")' % ((row,) * 5))
        for j in (4, 7, 8):
            sh.cell(row=row, column=j).number_format = "#,##0.0;[Red]-#,##0.0"
        if r["status"] in ("面积不足", "待定"):
            for j in range(1, 11):
                sh.cell(row=row, column=j).fill = fill_warn
            sh.cell(row=row, column=9).font = f_red
    last = r0 + len(rows) - 1
    tr = last + 1
    sh.cell(row=tr, column=3, value="合计").font = f_b
    sh.cell(row=tr, column=4, value="=SUM(D%d:D%d)" % (r0, last)).font = f_b
    sh.cell(row=tr, column=7, value="=SUM(G%d:G%d)" % (r0, last)).font = f_b
    for j in range(1, 11):
        sh.cell(row=tr, column=j).fill, sh.cell(row=tr, column=j).border = fill_sum, bd
    for j in (4, 7):
        sh.cell(row=tr, column=j).number_format = "#,##0"
    sh.freeze_panes = "D5"
    sh.auto_filter.ref = "A4:J%d" % last

    # 楼层汇总
    sm = wb.create_sheet("楼层汇总")
    sm.cell(row=1, column=1, value="楼层汇总").font = f_t
    sm.cell(row=2, column=1, value="已排面积按「需求分配」表的本稿位置汇总（SUMIF）；1F 是整层功能，可分配面积按大厅扣楼梯货梯算。").font = f_s
    floors = ["26栋1F", "28栋1F", "26栋2F", "26栋3F", "28栋2F", "28栋3F"]
    caps = {"26栋1F": FU.F1_AREAS["注塑部/注塑车间"], "28栋1F": 1128.0}   # 26栋1F：11-04 南端附房拆掉后大厅是 1,191 m²（原来写 1,128，比已排的还小）；11-11 电房恢复后 1,159.5 m²
    for k, v in FU.summary().items():
        caps[k] = v["cap"]
    use = {"26栋1F": "科孚注塑车间 %d 台" % len(W["cells"]), "28栋1F": "仓库（智能仓储）", "26栋2F": "治疗垫 / 控制盒（裁切绣花、车缝、组装）",
           "26栋3F": "塑胶包胶组装、包装车间②", "28栋2F": "面膜组装（含老化房）、包装车间①", "28栋3F": "试产、品质、办公"}
    H2 = ["楼层", "用途", "可分配（m²）", "需求表排到本层（m²）", "本稿已排（m²）", "本稿 − 可分配"]
    for j, h in enumerate(H2, 1):
        c = sm.cell(row=4, column=j, value=h)
        c.font, c.fill, c.border = f_b, fill_h, bd
    for col, w in zip("ABCDEF", (12, 40, 14, 20, 16, 16)):
        sm.column_dimensions[col].width = w
    for i, fl in enumerate(floors):
        row = 5 + i
        sm.cell(row=row, column=1, value=fl)
        sm.cell(row=row, column=2, value=use[fl])
        sm.cell(row=row, column=3, value=caps[fl])
        sm.cell(row=row, column=4, value="=SUMIF(需求分配!$E$%d:$E$%d,A%d,需求分配!$D$%d:$D$%d)" % (r0, last, row, r0, last))
        sm.cell(row=row, column=5, value="=SUMIF(需求分配!$F$%d:$F$%d,A%d,需求分配!$G$%d:$G$%d)" % (r0, last, row, r0, last))
        sm.cell(row=row, column=6, value="=E%d-C%d" % (row, row))
        for j in range(1, 7):
            c = sm.cell(row=row, column=j)
            c.font, c.border = f_n, bd
            if j >= 3:
                c.number_format = "#,##0;[Red]-#,##0"
    tr2 = 5 + len(floors)
    sm.cell(row=tr2, column=1, value="合计").font = f_b
    for j, col in ((3, "C"), (4, "D"), (5, "E"), (6, "F")):
        c = sm.cell(row=tr2, column=j, value="=SUM(%s5:%s%d)" % (col, col, tr2 - 1))
        c.font, c.fill, c.border, c.number_format = f_b, fill_sum, bd, "#,##0;[Red]-#,##0"
    sm.cell(row=tr2 + 2, column=1, value="说明：「需求表排到本层」按需求表原写的楼层；老化房、电池分容房需求表没写楼层，不在这一列。本稿 26栋2F 已排比需求少，是因为包装② 挪到 3F、PE 两间挪走；28栋2F 的镭雕、超声、电池分容，28栋3F 的生产辅料房 11-03 去掉了（老化房改放 28栋2F）。").font = f_s
    # 按部门
    depts = ["注塑部", "仓库", "生产部", "品质部", "PE部", "PMC", "大货采购", "法规部", "人力资源部"]
    b0 = tr2 + 4
    sm.cell(row=b0, column=1, value="按部门").font = f_b
    for j, h in enumerate(["部门", "需求合计（m²）", "本稿合计（m²）", "差额"], 1):
        c = sm.cell(row=b0 + 1, column=j, value=h)
        c.font, c.fill, c.border = f_b, fill_h, bd
    for i, dp in enumerate(depts):
        row = b0 + 2 + i
        sm.cell(row=row, column=1, value=dp)
        sm.cell(row=row, column=2, value="=SUMIF(需求分配!$B$%d:$B$%d,A%d,需求分配!$D$%d:$D$%d)" % (r0, last, row, r0, last))
        sm.cell(row=row, column=3, value="=SUMIF(需求分配!$B$%d:$B$%d,A%d,需求分配!$G$%d:$G$%d)" % (r0, last, row, r0, last))
        sm.cell(row=row, column=4, value="=C%d-B%d" % (row, row))
        for j in range(1, 5):
            c = sm.cell(row=row, column=j)
            c.font, c.border = f_n, bd
            if j >= 2:
                c.number_format = "#,##0;[Red]-#,##0"
    sm.cell(row=b0 + 2 + len(depts) + 1, column=1,
            value="人力资源部的需求含洗手间 200 m²（本稿按现有洗手间、不计面积）和门卫室旁、棚里的小房间；仓库的塑胶仓 800 m² 由智能仓储机器人区" + ("加整托 / 大件包材区、退货 / 不合格品区" if W.get("UNMANNED") else "加包材仓、退货 / 不合格品区") + ("共约 %d m² 代替" % round(P["仓库/塑胶仓"][1]))
                  + ("（电子仓防静电房在机器人区里，单独算在电子仓那一行）。" if any(r["name"] == "电子仓防静电房" for r in W["ROOMS28"]) else "。")).font = f_s

    # 仓储搬运设备
    eq = wb.create_sheet("仓储搬运设备")
    eq.cell(row=1, column=1, value="仓储搬运设备").font = f_t
    eq.cell(row=2, column=1, value="台数依据：金蝶 KY 2025-11-01～2026-10-31 已审核单据（周一到周六共 300 天）和仓储系统仿真（2026-11-12）；仓库按两班约 16 小时作业（11-12 定）。"
            "地牛、电动堆高车按作业点估，不是数据。仿真是自己的简化模型，最终台数以设备厂家用金蝶数据做的仿真为准。").font = f_s
    H3 = [("序号", 6), ("设备", 18), ("型号", 30), ("数量（台）", 10), ("用在哪里", 42), ("台数依据", 70), ("现有 / 新增", 12), ("待确认", 46)]
    for j, (h, w) in enumerate(H3, 1):
        c = eq.cell(row=4, column=j, value=h)
        c.font, c.fill, c.border, c.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        eq.column_dimensions[chr(64 + j)].width = w
    EQ = equipment(W)
    for i, vals in enumerate(EQ):
        row = 5 + i
        for j, v in enumerate((i + 1, *vals), 1):
            c = eq.cell(row=row, column=j, value=v)
            c.font, c.border, c.alignment = f_n, bd, wrap
        if "建议" in vals[5]:
            for j in range(1, 9):
                eq.cell(row=row, column=j).fill = fill_warn
    eq.freeze_panes = "C5"

    # 待决定
    dc = wb.create_sheet("待决定")
    dc.cell(row=1, column=1, value="需要拍板的事").font = f_t
    for j, (h, w) in enumerate((("序号", 6), ("事项", 30), ("情况", 70), ("建议", 60), ("谁定", 14)), 1):
        c = dc.cell(row=3, column=j, value=h)
        c.font, c.fill, c.border = f_b, fill_h, bd
        dc.column_dimensions[chr(64 + j)].width = w
    DEC = [
        ("楼上面积不够", "楼上四层需求 %s m²，可分配约 %s m²，差约 %d m²。" % (format(up_need, ",.0f"), format(up_cap, ",.0f"), gap), "接受本稿的缩减（治疗垫组装、塑胶包胶组装、包装车间①、老化房各少一些），或把部分功能放到园区其他地方。", "管理层")
        if gap > 50 else
        ("楼上面积", "楼上四层需求 %s m²（扣掉 11-03 去掉的房间），可分配约 %s m²，总量基本持平。" % (format(up_need, ",.0f"), format(up_cap, ",.0f")),
         "治疗垫组装、塑胶包胶组装等几个车间仍比需求小，接受本稿的缩减，或把部分功能放到园区其他地方。", "管理层"),
        ("包装车间② 换楼层", "需求表放 26栋2F，但 2F 本身就超了 690 m²。", "挪到 26栋3F，和它包装的塑胶-包胶产品同层（本稿）。", "生产部"),
        ("PE 设备存储间 150", "需求表放 26栋2F；工装治具间在 26栋2F 治具房（11-28 隔出茶水间后约 22 m²，需求 100），设备存储间 150 楼里放不下。", "设备存储间放 26栋后面现有的棚（要看棚多大），或另找地方；也可以问 PE 部设备 / 治具房能不能兼放一部分。", "PE部"),
        ("IQC 来料检验房 50", "需求表放 26栋1F，26栋1F 已排满注塑。", "和 28栋1F 仓库检验区（50 m²，11-10 重排按需求表放回 50）合用，来料收货、检验在一处。", "品质部、仓库"),
        ("办公面积", "生产 / 品质 / PE 37 卡位只报 70 m²，大货采购 12 工位和 PMC 共用 60 m²。", "按每人约 4 m² 要 200 m² 以上；本稿共用办公区约 247 m²（含两间会议室），够约 55 人，按部门确认的人数再调。", "各部门"),
        ("洗手间", "需求 200 m²（每层 50）；现有 2F、3F 每层约 15 m²，28栋1F 新建一间约 %d m²（11-10，货梯东边；26栋1F 注塑车间不设）。" % wc_1f, "先用这些；再扩建就得占车间面积，另定。", "人资"),
        ("无尘车间等级", "塑胶包胶、面膜两个组装车间要无尘、风淋，等级没写（26栋2F 治疗垫 / 控制盒组装 11-04 改普通车间）。", "定等级（如 10 万级）后才能做净化和空调方案、算造价。", "生产部、品质部"),
        ("老化房、电池分容房", "需求表没写楼层。", "老化房放 28栋2F 无尘车间东南角（11-04，约 150 m²，需求 200）；电池分容房去掉了。", "品质部"),
        # 12-03「预留和空区要摆180T的机器进行实际摆放」→「可以，改模型」：这一条改成现行排法（此前是 11-21 的 21 台排法：设备清单 16 台 + 未来增量 5 台，参观通道 / 东侧通道各 2 m、物流通道 3.25 m，机台离柱 ≥ 0.3 m）
        ("26栋注塑机 %d 台（12-03）" % len(W["cells"]),
         "按注塑部新厂机台需求明细 %d 台（现有 %d、新增 %d：住友 450T、350T、280T 双色机、250T、180T ×8，日精 180T，住友 130T ×3）%s，排成两排：东排 %d、中排 %d；机身按清单尺寸、离柱 ≥ 0.6 m，"
         "两排射台背对背、机尾对着 9 号柱列上的集中供料管廊，取件 / 输送线 / 视觉 / 装箱 / 缓存架、操作面板、操作工都在各台的右侧——东排在机台南侧、中排在机台北侧（两排背对背，右侧方向相反）；单元外面留作业区东排 0.82 m 起（东排挤过、两台行车都够得着每台机的模具）、中排 1.28 m，都不压 AMR 通道；西墙边一条 1.6 m 竖向通道（人、地牛、模具车），"
         "AMR 走外圈环线（西车道 1.4 m + 西墙边 1.6 m 人行道；东边洁净区里 AMR 1.2 m + 人行道 1.2 m，共 2.4 m，隔墙外 1.6 m 东侧通道；AMR 都侧向取放箱）；东墙边从北往南是模具保养维修、模仓、中央供料（砌墙成间，北墙 2.0 m、西南角 2.4 m 两樘甲级防火门），东南角是防火墙围起来的原材料仓；机台区按无尘车间草图做百万级洁净区（约 770 ㎡，人员从西南楼梯进：衣柜在楼梯外门外、楼梯间首层更衣、楼梯门做风淋室，货淋室一处：在西北卷帘门里面，模具、物料都走这里；连廊输送线架高、底下净高 2.0 m）。连廊是双层辊道输送线：AMR %d 台只在 26栋 跑，"
         "北头对接台放满箱、取空箱。12-03 改成这一版以后没有重新仿真（11-21 那版 21 台、两班 16 小时：每小时约 105 箱满箱）。"
         % (sum(1 for c in W["cells"] if c["status"] in ("现有", "新增")), sum(1 for c in W["cells"] if c["status"] == "现有"), sum(1 for c in W["cells"] if c["status"] == "新增"),
            ("，另加 %d 台（清单外，按 180T 摆）" % sum(1 for c in W["cells"] if c["status"] == "未来增量") if any(c["status"] == "未来增量" for c in W["cells"]) else ""),
            sum(1 for c in W["cells"] if c["id"].startswith("A")), sum(1 for c in W["cells"] if c["id"].startswith("B")), W["AMR_COUNT"]),
         "要定：280T 双色机的型号和第二射台在哪一侧（现按整机外形 7.8 × 3.0 m 摆）；每台机每小时出几箱；注塑和仓库、装配是不是同一个班次（不同班次要按差额另备空箱）；"
         "全部机台都开时 AMR 和工作站够不够，要重新仿真；取件 / 装箱单元离柱要不要也按 0.6 m（现在按 0.3 m 核）。",
         "注塑部、仓库、管理层"),
        ("28栋货车进出", "28栋大门只走人；11-07 定北进南出：西北卷帘门只进、西墙南端原封住的门洞重新打开只出（都在 28栋 西院）。", "定货车怎么进 28栋 西院、在哪装车。", "管理层、仓库"),
        ("28栋1F 按实测外壳重排（11-18）", "按装修公司实测图（外皮 26.69 × 49.07 m、柱距 6.88 m、柱子 0.72 × 0.42 m）重排 28栋1F，同时按《仓库防火安全管理规则》第十八条让货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m（系统逐件核对，全部达标）。"
            "机器人货架 %d 排 %s 箱位（原 7 排 5,064：%s柱边每面多让 1 列，楼短了 0.93 m）；成品托盘货架 %d 托位（原 156：靠机器人货架那排放不下撤掉；成品区留出待放行区又少 6 托位，成品只进托盘货架，机器人货架原成品巷道改给包材）；"
            "电子仓防静电房改围两条巷道（隔墙离货 0.5 m）；电池仓、洗手间、楼梯门、垂直输送机都按实测位置。" % (len(W["RACK_CX"]), format(W["SLOT_COUNT"], ","), "贴东墙那排放不下撤掉，" if len(W["RACK_CX"]) < 7 else "11-19 东边三条巷道压到 1.25 m、贴东墙那排只做西面，", sum(s["pos"] for s in W.get("SHELVES28", []) if s["block"] == "FG")),   # 11-19c 贴东墙加回 R7
            "11-30 货架已加到 9 层：象田方案参数表 A42-G-E4S 取货高度到 3.2 m，最高一层箱底 3.2 m，只能到 9 层（箱位 +436）；储物高度变了，消防设计要复核。", "管理层、仓库"),
        *([("28栋成品托盘货架（11-12）", "11-12：西南角（原西区机器人货架、出货待发区、南侧通道）全部改放带卡板的成品托盘货架：横梁式 3 层 %d 托位，巷道 2.05 m；机器人货架 %s 箱位，工作站 3 台。"
            "托盘上架、下架、搬运用海康机器人 F4U-1000 堆高式叉车机器人（11-12，原来的海柔 K1200 不用了）。官网参数（F4U-1000(3m)，11-12 截图）：额定负载 1000 kg、最大提升 3.0 m、最小通道 1.8 m、车身 1570 × 1040 × 2434 mm、1.2 m/s；3 层货架最上层横梁约 2.4 m 够得到，巷道按 2.05 m 画（比最小通道多 0.25 m）。" % (sum(s["pos"] for s in W.get("SHELVES28", []) if s["block"] == "FG"), format(W["SLOT_COUNT"], ",")),
            "整托区已重排（11-12）：托盘靠北一排，南边通道 2.3 m，叉车带托能过。南端重排（11-12 看草图后定）：西南门里留出货装卸区约 52 ㎡、地面备货位 6 托，中间两排货架南头各退 2 格，两条巷道直通门口；AMR 进南门直进直出，充电位靠南墙；门廊和货车倒车位之间加护栏（11-21 起连廊改双层输送线，AMR 不再进 28栋，原 AMR 间只剩输送线穿过和地牛走的路）。AMR 台数 5 台改 3 台（11-12）：充电位 3 个，西头留 1 个车位预留、另作他用待定。连廊按装修公司实测图重定（11-17）：两栋西墙对齐，28栋南墙门洞改用现成窗洞 lx 14.16–15.91（原门洞压在实测柱上），入库输送线西头跟着接长 1.84 m 到 lx 14.36，AMR 还是直进直出。11-12 晚截图再调：机器人货架南头（R1–R4 的前 11 列）和东排托盘货架南头两格撤掉，南主通道往西打通到装卸区，做动线通道；西墙那排、中间那排托盘货架往北延长到整托区，托位回到 156；原来在那块地上的机器人待命、充电位挪到南主通道南边。成品整托进出（11-12）：厢式货车倒车把车尾停到西南门口，叉车机器人不出门，在门里从车尾叉取；三维演示按一车 6 托画（车长、装载量是演示用的假设），车厢里面的托盘要司机用手动液压车拉到车尾。门外现有的花池约 3 m 和头两格车位要让出来给货车倒车。要定：门口要不要做装卸平台或调平板（现在是平地，车厢地板约 1.25 m 高，叉车举升够得到）、叉车台数（现按 1 台叉车机器人，另配 1 台人工电动堆高车备用，见「仓储搬运设备」）、充电位；每托货的重量和高度（1 t、每层净高约 1.1 m 以内）；托盘尺寸、每托重量和高度（现按 1.2 × 1.0 m、3 层、每格 2 托画）。", "管理层、仓库")] if W.get("UNMANNED") and not W.get("WEST_ACR", True) else []),
        *([("28栋仓库容量（11-10 无人 / 少人版）", "11-10：仓库要无人 / 少人，包材、成品也要智能化设备管理。成品仓、包材仓改成机器人货架：9 排 × 8 层（现行 %s 箱位，11-30 起 9 层；南区 3,264 + 西区 + 北区；16:50 工作站西移后北区多一排）；"
            "5 个工作站（1–2 出货码托）；整托只留地面约 %d 个托盘位，由 1 台 K1200 潜伏顶升搬。估要箱位：小件料约 3,300–4,080、包材约 1,440 起、成品约 2,800（假设每托 16 箱，没有数据），"
            "合计约 7,500–8,300，8 层不够，10 层（约 %s）接近；但一层最低梁底只有 4.3 m（11-13 提供），10 层箱顶约 3.83 m，再留喷头下方 0.45 m 就顶到梁底，做不做得成要消防设计和海柔确认，9 层把握大一些。仿真：下单 110 箱 / 时 6 台机器人够；下单翻倍后出库顶在 125–130 箱 / 时，加车也上不去，瓶颈在通道。" % (format(W["SLOT_COUNT"], ","), len([q for q in W.get("FLOOR_PALLETS28", []) if q["block"] == "SHIP"]) + len(W["SHIP"]["build"]) + len(W["SHIP"]["staging"]), format(W["SLOT_COUNT"] * 10 // 8, ",")),
            # 11-27 备料区按现名找（原来按旧名「备料 / 发料区」找、一直写成约 0 m²）；够需求就不写这句
            ("要定：成品外箱和主要包材的尺寸、单箱重量、每托箱数、每天出货箱数（仓库给）；货架做几层、要不要加第二条横通道；%s设备型号和台数待海柔核算。") % (lambda ka: "备料区只有约 %d m²（需求 50）；" % round(ka) if ka < 47 else "")(next((r["area"] for r in W["ROOMS28"] if r["name"] in ("备料区", "齐套区", "备料 / 发料区")), 0)), "管理层、仓库")] if W.get("UNMANNED") else []),
        *([] if W.get("UNMANNED") else [("28栋仓库容量（11-10 重排）", "按金蝶 KY 数据和需求表重排（11-10）：包材仓约 200 m²、检验区 50 m²、成品仓约 200 m²；ACR 货架 7 排（两头单面）× 41 列，"
         "南主通道只留东边三条巷道。现在层板货位 552 个（包材 468、电池 60、布料 24）+ 成品托盘 174 + 地面托盘 8 + ACR 3,264 箱位（11-10 按海柔真实车身重排后）；"
         "11-06 定以统计为准：呆滞料（一年没出库，3,139 个料号）不搬，慢动料（1,627 个）照搬。按料号数估 ACR 要约 4,081 箱（差约 817），"
         "包材约 971 个料号没地方放；B / C 类料箱加密后约 3,302 箱（差约 38），再加第 9 层（共 3,672 箱位）就够。",
         "剩下的缺口要定：包材 B / C 放哪（楼上包材周转区或厂区其他地方）、塑胶件库存压到几天（注塑就在隔壁 26栋）；"
         "仓库补单重、尺寸后按库存折箱再核；第 9 层要 ACR 厂家确认。", "管理层、仓库")]),
    ]
    for i, (a, b, c_, who) in enumerate(DEC):
        row = 4 + i
        for j, v in enumerate((i + 1, a, b, c_, who), 1):
            c = dc.cell(row=row, column=j, value=v)
            c.font, c.border, c.alignment = f_n, bd, wrap
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp.xlsx"
    wb.save(tmp)
    os.replace(tmp, OUT)
    print("saved", OUT, len(rows), "rows")

    # 网页数据
    data = dict(rows=rows, up_need=up_need, up_cap=up_cap, floors={k: dict(cap=v["cap"], used=v["used"]) for k, v in FU.summary().items()},
                decisions=[dict(item=a, situation=b, proposal=c_, who=who) for a, b, c_, who in DEC])
    with open(JS + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(JS + ".tmp", JS)
    need = sum(r["need"] or 0 for r in rows)
    print("需求合计 %.0f；状态：" % need, {s: sum(1 for r in rows if r["status"] == s) for s in set(r["status"] for r in rows)})


if __name__ == "__main__":
    main()
