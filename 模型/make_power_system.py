# -*- coding: utf-8 -*-
"""稔田厂区 配电系统图（电施）：配电干线系统图、各层配电平面图、各层配电箱系统图。

2026-12-15 用户：「我们现在是不是还没有系统图？我们要给施工单位提供系统图」「我不是说弱电，而是整套施工图纸」→「先出配电系统图」
「你要根据现在的布局格局来画图纸」。
匠芯 11-30 施工图里的配电箱系统图是按旧布局（26栋1F 21 台注塑机）画的，进线开关、电缆和负荷对不上，也没有干线系统图 → 按现行模型重出一套。

数从哪来（不写死）：
  · 房间分区、设备台数和位置：现行模型（make_cad_dxf.floor_data，施工图模式），和 建施 / 装施 同一套底图、坐标。
  · 每台设备的功率、需要系数、功率因数：make_power_load.py 写表之前的明细行（= 《设备清单及用电（按楼栋楼层）》的数），
    清单写的楼层和现行布局不一致的按图上位置归层（同 make_fitout_set.power_rows）。
  · 清单里没有、现行布局里有的（行车、26栋1F 工业降温及排风、双色 280T 注塑机、风淋室 / 货淋室）：按 SUPP 里的假设值或预留回路，
    图上和说明里都标「待厂家 / 待专项」。
  · 配电箱怎么分、放哪：本脚本 BOXES（我定的，按现行房间分区；位置是示意，现场定位）。26栋1F 注塑机是每两台一只柱边分箱（12-15 用户确认），按现行机台位置生成。
  · 产线（12-15 用户）：一条线的线体 + 线边各种设备 + 工位合成一路，加 30% 余量（LINE_MARGIN），整线拉一路电；设备归哪条线由 power_lines.line_groups 按位置定。
  · 清单里有、现行布局图上没画的设备不计（12-15 用户「全都改」），列在设计说明第五节。
  · 保护（12-15 用户「配电设计要考虑多重保险、弱电保护」「安全最重要」）：PROT 里的各级保护写进设计说明第三节；每只箱进线并浪涌保护器、
    左栏写进线保护；每层弱电箱和机房 UPS 各留一路专用回路；2.5 的线最大只配 16 A。
开关、电缆按计算电流初选（规则见 RULES），不是有资质的电气设计：图签的设计、校对、审核、审定和出图章留空。

2026-12-16 第二版（用户：「检查之前画过的图纸是不是有缺少的东西，不要给我偷工减料」，独立审查后补）：
  · 空调改成照暖施第二版逐台配电（make_hvac_system：匠芯 11-30 图上的室外机、新风机、排风机），不再按面积指标整笔预留；净化空调机组还按面积指标留。
  · 补开水器、快速门、化学品仓的回路；配电箱位置逐只核对（不放电房、老化房里，不压设备、不堵门）。
  · 加配电箱安装表（安装方式、参考尺寸、防护等级、电表）、桥架和线管表、接地和验收要求、主要设备材料表；平面图上每台设备标回路号。
  · 12-16 用户「补照明插座平面」：照匠芯的灯位逐灯分回路、定开关（elec_points.light_design），照匠芯 11-30 插座布置图的点位逐个分回路（socket_design，点位由
    elec_jx_extract.py 从 PDF 里提取）；图号改成 配电平面 06～11、照明平面 12～17、插座平面 18～23，配电箱系统图从 24 起。
  · 还没补的：动力末端支线的桥架 / 线管走向、电房低压柜侧的出线位置（要踏勘）、应急照明和疏散指示（见消施）。

2026-12-16 第三版（用户：「我们的水和电还需要按照楼层来统计出用水用电，需要安装智能水电表」→「能从设计上搞几个主干线路吗？」
「这样就减少了水电表的安装就能统计出来了啊」→「要，然后顺便改全套图纸的同时新增一个电施图纸」）：
  · 每层一路主干：电房每层只出一路到本层的楼层总箱（FLOOR_MAIN；一层新增一层总柜 26-1AP、28-1AP，在电房北墙外），
    本层原来直出电房的箱改接到楼层总箱下（WAS_TOP）；26栋屋面公用一路不变。
  · 楼层总箱进线设计量表，每层一只；新增《水电分层计量系统图》《计量表及通讯线路表》两张（排在最后，前面的图号不变）。
    水表的表位、口径由 make_water_system.floor_meters 给（每根给水立管每层一只）。
  · 补一层北区动力箱下面北区照明插座箱（AL2）的出线回路和负荷（第二版漏算）。

2026-12-17（用户：「因为我们要做绿色低碳工厂拿到国家认证，大功率设备都要单独装电表」→「完全按照同事的来吧」）：
  · 计量照同事的《计量补充》（他是在 12-16 17:22 那版 DXF 上手改的，这里写进程序）：每只箱进线一只多功能电表（柱边箱除外）；
    产线、注塑机主机、充磁机出线另加导轨电能表（is_rail；三相，经 3 只开口互感器，4G＋RS485，我方供）；两栋电房低压柜总进线各一只；
    采集网关（4 路 RS485＋4G）放两栋一层电房，旁留 220 V 插座；安装表电表栏、「电表」条、材料表、计量附注 1–3 用他的措辞。
  · 电施最后三张：水电计量系统图、电表清单、水表清单 / 计量通信和附注（meter_design）。RS485 分法同事没给，按每层一条列参考。
用法：python -X utf8 模型/make_power_system.py            # 出 DXF ×2 + 合并 PDF + xlsx
      python -X utf8 模型/make_power_system.py --check     # 只算，打印配电箱和回路，不出图
      RT_PS_OUT=<目录> 试跑
出：布局规划/配电系统图_<日期>/稔田厂区配电系统图_<日期>.dxf、稔田厂区配电平面图_<日期>.dxf、《稔田厂区配电系统图（电施）_<日期>.pdf》、配电箱及回路表 xlsx。
PDF / xlsx 由 Python 写出会被 DLP 加密，交付前另行明文写回。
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

DATE = os.environ.get("RT_CAD_DATE") or __import__("datetime").date.today().isoformat()
TAG = DATE.replace("-", "")
OUTDIR = os.environ.get("RT_PS_OUT") or os.path.join(ROOT, "模型", "_出图", "配电系统图_%s" % TAG)
PFX = "电施"
OWNER = "深圳市开颜医疗器械有限公司"
PROJECT = "稔田厂区（26栋、28栋）装修工程"
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
CN_FLOOR = {"1F": "一层", "2F": "二层", "3F": "三层", "楼顶": "屋面"}


def say(*a):
    print(*a, flush=True)


# ============================================================================================ 选型规则
U3, U1 = 0.38, 0.22
STD_IN = [16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500]
# 铜芯交联聚乙烯绝缘电缆在空气中（桥架）敷设的载流量 A：GB/T 16895.6（IEC 60364-5-52）表 B.52.12，敷设方式 E、三芯负荷、环境 30 ℃
IZ = OrderedDict([(2.5, 32), (4, 42), (6, 54), (10, 75), (16, 100), (25, 127), (35, 158), (50, 192), (70, 246), (95, 298), (120, 346),
                  (150, 399), (185, 456), (240, 538)])
K_T, K_G = 0.91, 0.72          # 40 ℃。有孔托盘单层并排，最多按 9 根多芯电缆预留
KCORR = math.floor(K_T*K_G*100)/100   # 0.6552 向下取整到 0.65，混合线径及实际温度另核
K_IN = 1.25                    # 末端回路：开关额定电流 ≥ 1.25 × 回路计算电流
K_BOX = 1.1                    # 配电箱进线：开关整定 ≥ 1.1 × 箱计算电流
DU_MAX = 2.5                   # 干线电压降上限 %（给末端回路留余量，总共按 5% 控制）
LINE_MARGIN = 0.30             # 12-15 用户：产线按「线体 + 线边各种设备 + 工位」合计再加 30% 定配电容量，整条线拉一路电
RHO, X0 = 0.0223, 0.00008      # 铜 90 ℃ 电阻率 Ω·mm²/m；电缆电抗 Ω/m
RULES = [
    "系统：220 / 380 V，TN-S（三相五线），电源引自本栋 1F 现有电房低压配电柜；变压器容量、低压柜现有出线回路和可用容量本图没有资料，须现场核实后由电气设计确定是否增容。",
    "干线（12-16 第三版，为了按楼层统计用电）：电房每层只出一路到本层的楼层总箱（一层总柜在电房北墙外，二、三层总箱在电房正上方的竖向引上点一带），本层的动力、照明插座、空调箱都从楼层总箱出线；"
    "26栋屋面公用（空压机、冷却水）单独一路。楼层总箱进线的多功能电表就是本层用电（计量配置见《水电计量系统图》）。楼层总箱或这一路干线检修、跳闸时整层停电，消防和应急照明另由消防电源供电。",
    "负荷：设备功率、需要系数 Kx、功率因数取《设备清单及用电（按楼栋楼层）》的数（Kx 取经验范围下限）；设备台数、所在房间取现行布局。配电箱 Pjs = Σ（装机 × Kx），Ijs = Sjs ÷ (√3 × 0.38)。"
    "26-1AK1 含联锁风机及冷源，按同时运行 Kx=1。电气设计须按设备铭牌和实测余量复核。",
    "开关：末端回路额定电流 ≥ %.2f × 回路电流；配电箱进线开关 ≥ %.1f × 箱计算电流，并且比最大一路出线至少大一档；上级出线开关和箱进线开关取同一档，上下级整定配合由电气设计定。"
    "插座、工位、潮湿场所回路加 30 mA 剩余电流保护。" % (K_IN, K_BOX),
    "电缆：普通干线和三相回路用 WDZ-YJY 0.6/1 kV（低烟无卤交联聚乙烯绝缘聚烯烃护套铜芯电缆）沿桥架敷设；普通单相末端用铜芯 WDZ-BYJ 450/750 V 穿 JDG 管。进场核导体电阻、护套标识与检测报告。消防回路另核耐火及供电时长。"
    "截面按载流量选：GB/T 16895.6 表 B.52.12（铜芯、交联聚乙烯、敷设方式 E）× 综合修正 %.2f（环境 40 ℃ %.2f × 有孔托盘单层不超过9根 %.2f）≥ 开关额定电流；"
    "并联须同材质、同截面、等长同路、无中间分支且均流。干线另按估算长度校核电压降 ≤ %.1f%%，超了放大一档。PE 线：相线截面 ≤ 16 平方毫米时和相线相同，16–35 时取 16，更大取相线的一半。" % (KCORR, K_T, K_G, DU_MAX),
    "产线：一条流水线的线体、贴着这条线摆的设备和线上工位的用电合成一路，配电容量 = 合计 × %.1f（留 %d%% 余量），从所在车间的动力箱单独拉一路到线头的线边电源箱，开关按这个容量的电流选；"
    "线上各设备、工位插座的分路由线体厂家或施工单位在线边电源箱里分。哪些设备算哪条线、每条线多少工位见《产线用电负荷表》。" % (1 + LINE_MARGIN, round(LINE_MARGIN * 100)),
    "没有校核的：短路电流和开关分断能力、电动机起动、谐波、无功补偿、防雷接地、消防负荷（消防水泵、排烟风机、应急照明集中电源）和电梯；这些由电气设计补。",
    "配电箱位置、干线走向是示意：按现行平面布置在柱边或墙边，现场定位时避开通道、行车、洁净区送回风口和货架；桥架路由由施工单位深化，并和暖通、行车、仓储厂家核对。",
    "长度是按平面走向估的（水平按直角走向 + 竖向层高，另加 10% 和两端各 3 m），只用于校核电压降，订货以现场实测为准。",
]


PROT = [
    "分级过流保护、上下级有选择性：电房出线和楼层总箱、注塑动力总柜用带电子脱扣器的塑壳断路器（长延时、短延时、瞬时三段可调），分箱进线用塑壳断路器，末端用微型断路器；"
    "动作时间按「末端瞬时 → 分箱 0.1 s → 车间总箱（注塑动力总柜等）0.2 s → 楼层总箱出线 0.3 s → 电房出线 0.4 s」逐级配合，下级故障只跳下级；1000 A 及以上的用框架断路器。整定值由电气设计按短路电流核定。上级馈线开关和下级箱的进线开关在同一段电缆的两头，额定电流同档是正常的，进线开关主要作检修隔离；要拉开级差的是每只箱的进线（上级馈线）开关和它自己的出线开关。",
    "剩余电流（漏电）三级保护：① 末端——插座、工位、手持和移动设备、充电桩、潮湿场所的回路 30 mA 瞬动（充电桩和带变频的设备用 A 型）；"
    "② 分箱进线 300 mA、延时 0.3 s（S 型），产线整线电源 100 mA 延时型，做后备并防接地故障起火；注塑机柱边箱因变频、伺服设备泄漏电流大，只监测报警、不跳闸；"
    "③ 电房各出线和楼层总箱装电气火灾监控探测器（剩余电流 300 mA 报警、电缆接头测温），信号接到值班室的监控主机。",
    "浪涌（雷击和操作过电压）三级保护：电房低压总进线 T1（Iimp ≥ 12.5 kA）；每只配电箱进线 T2（由电房直供的箱 In 20 kA，分箱 In 10 kA），每只前面设专用后备保护器、带失效指示；"
    "弱电箱、机房、服务器、产线和仓储设备的控制柜前端 T3（Up ≤ 1.5 kV）。网络、监控、RFID 的信号线（特别是出楼的）另设信号浪涌保护器，由弱电设计出。",
    "弱电设备供电：每层弱电箱（网络、监控）由本层照明箱单独一路供电，不和插座、动力共用；机房、仓储服务器、安防主机经在线式 UPS；"
    "强电桥架和弱电桥架分开敷设，净距 ≥ 300 mm，交叉处加金属隔板；变频、伺服设备的动力电缆和信号线不同槽。",
    "接地和等电位：TN-S，N 线和 PE 线从电房起全程分开，PE 线上不装开关；两栋各做总等电位联结（MEB），洁净区、卫生间、电池仓做局部等电位；"
    "注塑机、行车轨道、货架、输送线、金属桥架、洁净彩钢板和风管全部接 PE；防静电区（电子仓防静电房、组装工位）另设防静电接地干线。接地电阻和接地故障的切断时间由电气设计核算并实测。",
    "火灾时切断非消防电源：电房各出线断路器带分励脱扣器，由火灾报警系统联动切断非消防负荷；应急照明、疏散指示和消防设备另由消防电源供电（不在本套）。各车间门口设本车间的紧急断电按钮。",
    "检修安全：每只配电箱进线带隔离功能、可上锁挂牌；每台注塑机、每条产线、每台行车设就地隔离开关；行车用安全滑触线并设检修段；产线、输送线、垂直输送机设急停。",
    "重点部位：老化房长时间通电，回路单独设，加超温断电联锁；充电区（AMR、仓储机器人、叉车）每个充电位单独回路、A 型 30 mA 剩余电流保护；"
    "电池仓的电气按防爆和事故排风要求（待消防、暖通定）；洁净区内的配电箱用密闭型。",
    "导线留余量：电缆载流量 × 修正系数 ≥ 开关额定电流，2.5 平方毫米的线最大只配 16 A 开关；干线电压降 ≤ %.1f%%；产线另加 %d%% 容量；每只箱留备用回路。" % (DU_MAX, round(LINE_MARGIN * 100)),
    "以上按 GB 50054《低压配电设计规范》、GB/T 13955《剩余电流动作保护装置安装和运行》、GB 50057《建筑物防雷设计规范》、GB 50343《建筑物电子信息系统防雷技术规范》、"
    "GB 50116《火灾自动报警系统设计规范》（电气火灾监控）的做法列出，具体型号和整定由电气设计核定。",
]


def pick_in(i, factor=1.0, floor=16):
    need = max(i * factor, floor)
    for s in STD_IN:
        if s >= need - 1e-9:
            return s
    return STD_IN[-1]


def step_up(in_):
    i = STD_IN.index(in_)
    return STD_IN[min(i + 1, len(STD_IN) - 1)]


def pick_cable(in_, start=None):
    """(根数, 相线截面)：载流量 × 修正 ≥ 开关额定电流；单根放不下预留 2–6 根等长并联。start = 从这个截面起（放大用）"""
    sizes = list(IZ)
    for s in sizes:
        if start and s < start:
            continue
        if IZ[s] * KCORR >= in_:
            if s == 2.5 and in_ > 16:                # 12-15「安全最重要」：2.5 的线最大只配 16 A 开关（算出来 20 A 也够，不用足）
                continue
            return 1, s
    for n in range(2, 7):
        for s in (120, 150, 185, 240):
            if start and s < start:
                continue
            if n * IZ[s] * KCORR >= in_:
                return n, s
    raise ValueError(f'{in_} A 超出本表并联能力，应重新选择配电路径或母线')


def pe_size(s):
    if s <= 16:
        return s
    if s <= 35:
        return 16
    for q in IZ:
        if q >= s / 2.0:
            return q


def fmt_s(s):
    return ("%g" % s)


def cable_txt(n, s, kind="trunk"):
    if kind == "1p":
        return "WDZ-BYJ-3×%s" % fmt_s(s)
    if s <= 16:
        c = "WDZ-YJY-5×%s" % fmt_s(s)
    else:
        c = "WDZ-YJY-4×%s+1×%s" % (fmt_s(s), fmt_s(pe_size(s)))
    return c if n == 1 else "%d×(%s)" % (n, c)


def du_pct(i, length, n, s, cos):
    sin = math.sqrt(max(0.0, 1 - cos * cos))
    r, x = RHO / s / n, X0 / n
    return 100 * math.sqrt(3) * i * length * (r * cos + x * sin) / 380.0


def breaker_txt(in_, poles, rcd=False, feeder=False, ma=30):
    kind = "MCB" if (in_ <= 63 and not feeder) else ("MCCB" if in_ <= 800 else "ACB")
    return "%s %dA/%s%s" % (kind, in_, poles, " +RCD %dmA" % ma if rcd else "")


# 12-16 第三版：楼层计量表。电流互感器一次额定电流取不小于进线开关额定电流的标准档（GB/T 20840.2 的常用档），二次 5 A
CT_STD = [50, 75, 100, 150, 200, 250, 300, 400, 500, 600, 750, 800, 1000, 1200, 1500, 2000, 2500]
FL_TAG = {"1F": "1F", "2F": "2F", "3F": "3F", "楼顶": "RF"}


def ct_of(in_):
    return next((c for c in CT_STD if c >= in_), CT_STD[-1])


# 12-17 用户「完全按照同事的来」（同事的《计量补充》，绿色低碳工厂认证要大功率设备单独计量）：产线整线电源、注塑机主机、充磁机的出线加导轨电能表
RAIL_HEAD = ("产线", "注塑机")


def is_rail(c):
    return not c.get("feeder") and not c.get("prot") and (c["name"].startswith(RAIL_HEAD) or "充磁机" in c["name"])


def meter_id(b):
    return "DB-%s-%s" % (b["bld"][:2], FL_TAG[b["floor"]])


# ============================================================================================ 清单明细行（同 make_fitout_set.power_rows）
P_ALIAS = {"绣花机": "多头电脑绣花机", "激光机": "CO₂双头激光切割机", "花样机": "电脑花样机", "平车": "电脑平车", "高车": "电脑平车",
           "四柱液压机（小）": "四柱液压裁断机", "四柱液压机（大）": "四柱液压裁断机", "摇臂裁切机": "液压裁断机",
           "包装过膜机（小）": "全自动切角包膜机", "包装过膜机（大）": "全自动包膜机", "老化柜": "老化设备", "老化架": "老化设备"}
P_SMALL = {"电洛铁", "电脑", "照明", "PE样品室"}
P_PASSIVE = ("台", "架", "位", "静电测试")


def power_rows(FU):
    src = open(os.path.join(HERE, "make_power_load.py"), encoding="utf-8").read()
    cut = src.index("# ---------------------------------------------------------------- 写表")
    PL = {"__file__": os.path.join(HERE, "make_power_load.py"), "__name__": "make_power_load_rows"}
    exec(src[:cut], PL)
    drawn = defaultdict(lambda: defaultdict(set))
    for key, fl in FU.FLOORS.items():
        for e in fl.get("equip", []):
            drawn[key[:3]][P_ALIAS.get(e[0], e[0])].add(key[3:])
        if fl.get("lines"):
            drawn[key[:3]]["流水线"].add(key[3:])
    for r in PL["ROWS"]:
        r["floor0"] = r["floor"]
        fs = drawn.get(r["bld"], {}).get(r["name"])
        if r["how"][0] == "mul" and fs and r["floor"] not in fs and len(fs) == 1 and r["floor"] in ("1F", "2F", "3F"):
            r["floor"] = next(iter(fs))
    return PL


# ============================================================================================ 配电箱（我定的：按现行房间分区；pos = 楼内坐标 m，示意）
# kind：AP 动力箱 / AL 照明插座箱 / AK 空调箱 / MAIN 楼层动力总箱。parent：上一级（"电房" = 本栋 1F 现有电房低压柜）。
# zone：供电范围 = 房间名（现行模型里的名字）或矩形 [lx0, ly0, lx1, ly1]；设备按中心点落在哪个范围归箱。
def B(id_, key, kind, name, pos, parent="电房", rooms=(), rects=(), note=""):
    return dict(id=id_, key=key, bld=key[:3], floor=key[3:], kind=kind, name=name, pos=pos, parent=parent, rooms=set(rooms), rects=list(rects), note=note,
                circuits=[], children=[])


SRC_POS = {"26栋": (19.2, 3.4), "28栋": (18.9, 3.3)}          # 电房里引出点（示意）
BOXES = [
    # ---- 26栋 1F 注塑车间
    # 12-16 第三版：一层总柜（本层计量），放电房北墙外；本层其余各箱从它出线
    B("26-1AP", "26栋1F", "MAIN", "一层总柜（本层计量）", (19.0, 4.6)),
    # 12-15 用户确认「注塑机改成每两台一只柱边分箱」：两排各一只总柜放在车间南头，柱边分箱（26-1AP11… / 26-1AP21…）在 design() 里按现行机台位置生成
    B("26-1AP1", "26栋1F", "MAIN", "东排注塑动力总柜", (16.8, 4.45)),
    B("26-1AP2", "26栋1F", "MAIN", "中排注塑动力总柜", (9.9, 4.45)),
    B("26-1AP3", "26栋1F", "AP", "原料 / 中央供料区动力箱", (26.5, 20.0), rooms=("中央供料区", "原材料仓")),
    B("26-1AP4", "26栋1F", "AP", "行车电源箱", (8.98, 39.89)),          # 中间柱列北头那根柱子（行车 1、2 的轨道都在这列柱上；南边四根挂柱边分箱）
    B("26-1AP5", "26栋1F", "AP", "北区动力箱（AMR 充电、垂直输送机、货淋室、模具区）", (9.0, 45.4)),
    B("26-1AL1", "26栋1F", "AL", "照明及品质办公室、注塑办公室配电箱", (13.4, 4.45)),   # 12-17 南头还原成两间、原品质室并进原材料仓。此前「照明及办公、品质室配电箱」
    B("26-1AL2", "26栋1F", "AL", "北区照明插座箱", (11.0, 45.6), "26-1AP5", note="12-16 加：楼长 50 m，北半层的照明、插座就近接"),
    B("26-1AK1", "26栋1F", "AK", "工业降温及排风配电柜", (25.6, 3.2), note="SF 工业补风、JF 机台集气、PF 高位排热分路联锁，柜内 Kx=1.00"),
    # ---- 26栋 2F
    B("26-2AP", "26栋2F", "MAIN", "二层总箱（本层计量）", (18.8, 0.75)),
    B("26-2AP1", "26栋2F", "AP", "裁切 / 绣花车间动力箱", (26.4, 12.0), "26-2AP", rooms=("裁切/绣花车间", "不合格品区（裁切）")),
    B("26-2AP2", "26栋2F", "AP", "车缝车间动力箱", (9.7, 11.0), "26-2AP", rooms=("车缝车间",)),
    B("26-2AP3", "26栋2F", "AP", "车间（中）及冲磁、排废房动力箱", (17.3, 32.0), "26-2AP",
      rooms=("车间（中）", "预留自动化产线", "冲磁房", "排废房", "预留房间", "治具房", "不合格品区", "治具房前过道", "茶水间", "电梯厅")),
    B("26-2AP4", "26栋2F", "AP", "车间（西）动力箱", (0.85, 25.0), "26-2AP", rooms=("车间（西）", "物料暂放（裁切）", "返工区", "走廊")),
    B("26-2AL1", "26栋2F", "AL", "二层照明配电箱", (17.3, 0.75), "26-2AP"),
    B("26-2AL2", "26栋2F", "AL", "二层北区照明插座箱", (12.9, 45.7), "26-2AP", note="12-16 加：北半层的照明、插座就近接"),
    B("26-2AK1", "26栋2F", "AK", "二层空调配电箱", (20.2, 0.75)),
    # ---- 26栋 3F
    B("26-3AP", "26栋3F", "MAIN", "三层总箱（本层计量）", (18.8, 0.75)),
    # 12-16 晚 26栋3F 布局套用 28栋2F（floors_upper._mirror26_3f）：分箱同 28栋2F，西区 / 中区按范围（28栋2F 的 lx 10.2、ly 45.1、lx 18.0 映射过来）
    B("26-3AP1", "26栋3F", "AP", "组装车间西区动力箱", (0.85, 25.0), "26-3AP", rects=([0.0, 4.0, 10.31, 46.0],)),
    B("26-3AP2", "26栋3F", "AP", "组装车间中区动力箱", (17.6, 25.0), "26-3AP", rects=([10.31, 0.0, 18.22, 46.0],)),
    B("26-3AP3", "26栋3F", "AP", "包装车间动力箱", (26.4, 24.5), "26-3AP",
      rooms=("包装车间", "成品待检 / FQC 检验区", "不合格品区（包装）", "码垛 / 缠膜区", "治具房", "茶水间")),
    B("26-3AP4", "26栋3F", "AP", "老化房动力箱", (26.4, 5.5), "26-3AP", rooms=("老化房",)),
    B("26-3AL1", "26栋3F", "AL", "三层照明配电箱", (17.3, 0.75), "26-3AP"),
    B("26-3AL2", "26栋3F", "AL", "三层北区照明插座箱", (12.9, 45.7), "26-3AP", note="12-16 加：北半层的照明、插座就近接"),
    B("26-3AK1", "26栋3F", "AK", "三层净化空调配电箱（无尘车间）", (20.2, 0.75)),
    B("26-3AK2", "26栋3F", "AK", "三层空调配电箱（包装车间、老化房等）", (21.6, 0.75)),
    # ---- 26栋 屋面
    B("26-RAP1", "26栋楼顶", "AP", "屋面公用动力箱（空压机、冷却水）", (22.0, 2.0)),
    # ---- 28栋 1F 仓库
    B("28-1AP", "28栋1F", "MAIN", "一层总柜（本层计量）", (19.0, 4.45)),
    B("28-1AP1", "28栋1F", "AP", "仓储南区动力箱（充电、输送线、服务器）", (13.3, 4.3)),
    B("28-1AP2", "28栋1F", "AP", "仓储北区动力箱（工作站、垂直输送机）", (12.1, 44.7)),
    B("28-1AL1", "28栋1F", "AL", "一层照明及仓库、检验区配电箱", (17.3, 5.6)),
    B("28-1AL2", "28栋1F", "AL", "北区照明插座箱", (12.8, 44.7), "28-1AP2", note="12-16 加：北半层的照明、插座就近接"),
    B("28-1AK1", "28栋1F", "AK", "一层空调配电箱（仓库控温控湿）", (25.4, 3.0), note="空调机组位置待暖通定，箱随机组"),
    # ---- 28栋 2F
    B("28-2AP", "28栋2F", "MAIN", "二层总箱（本层计量）", (18.4, 0.75)),
    B("28-2AP1", "28栋2F", "AP", "组装车间西区动力箱", (0.85, 24.5), "28-2AP", rects=([0.0, 3.9, 10.2, 45.1],)),
    B("28-2AP2", "28栋2F", "AP", "组装车间中区动力箱", (17.6, 24.5), "28-2AP", rects=([10.2, 0.0, 18.0, 45.1],)),
    B("28-2AP3", "28栋2F", "AP", "包装车间动力箱", (26.0, 24.5), "28-2AP",
      rooms=("包装车间", "成品待检 / FQC 检验区", "不合格品区（包装）", "码垛 / 缠膜区", "治具房", "茶水间", "工具间")),
    B("28-2AP4", "28栋2F", "AP", "老化房动力箱", (26.0, 5.5), "28-2AP", rooms=("老化房",)),
    B("28-2AL1", "28栋2F", "AL", "二层照明配电箱", (17.0, 0.75), "28-2AP"),
    B("28-2AL2", "28栋2F", "AL", "二层北区照明插座箱", (12.8, 44.8), "28-2AP", note="12-16 加：北半层的照明、插座就近接"),
    B("28-2AK1", "28栋2F", "AK", "二层净化空调配电箱（无尘车间）", (19.8, 0.75)),
    B("28-2AK2", "28栋2F", "AK", "二层空调配电箱（包装车间、老化房等）", (21.2, 0.75)),
    # ---- 28栋 3F
    B("28-3AP", "28栋3F", "MAIN", "三层总箱（本层计量）", (18.4, 0.75)),
    B("28-3AP1", "28栋3F", "AP", "试产车间动力箱", (26.0, 28.0), "28-3AP", rooms=("试产车间", "不合格品区", "返工区", "试产物料暂放区", "验货房", "电梯厅", "工具间")),
    B("28-3AP2", "28栋3F", "AP", "实验室动力箱", (0.85, 33.0), "28-3AP", rooms=("实验室", "留样室")),
    B("28-3AL1", "28栋3F", "AL", "三层照明及办公区配电箱", (17.0, 0.75), "28-3AP"),
    B("28-3AL2", "28栋3F", "AL", "三层北区照明插座箱", (12.8, 44.8), "28-3AP", note="12-16 加：北半层的照明、插座就近接"),
    B("28-3AK1", "28栋3F", "AK", "三层空调配电箱", (19.8, 0.75)),
]
# 12-16 第三版「每层一路主干」：电房每层只出一路到本层的楼层总箱，本层原来直出电房的箱改接到楼层总箱下（WAS_TOP 记下是哪些，保护按原来的给）。
# 26栋屋面公用（空压机、冷却水）仍单独一路、单独计量。
FLOOR_MAIN = {"26栋1F": "26-1AP", "26栋2F": "26-2AP", "26栋3F": "26-3AP", "28栋1F": "28-1AP", "28栋2F": "28-2AP", "28栋3F": "28-3AP"}
WAS_TOP = set()
for _b in BOXES:
    if _b["parent"] == "电房" and FLOOR_MAIN.get(_b["key"]) not in (None, _b["id"]):
        _b["parent"] = FLOOR_MAIN[_b["key"]]
        WAS_TOP.add(_b["id"])
N_OUT_OLD = 22                 # 第二版电房出线路数（每只箱一路）
# 没画在图上、按清单数量计入的设备归哪只箱（按名字里的字找；找不到的进 DEFAULT）
BY_NAME = {
    "26栋2F": [("照明", "26-2AL1"), ("空调", "26-2AK1"), ("电洛铁", "@lines"), ("机械臂", "26-2AP3"), ("天车", "26-2AP3")],
    "26栋3F": [("照明", "26-3AL1"), ("无尘", "26-3AK1"), ("空调", "26-3AK2"), ("电洛铁", "@lines"), ("机械臂", "26-3AP2"), ("天车", "26-3AP2"),
               ("热缩炉", "26-3AP3"), ("包膜机", "26-3AP3"), ("检重", "26-3AP3"), ("老化设备", "26-3AP4")],
    "28栋1F": [("工作站", "28-1AP2"), ("照明", "28-1AL1"), ("电脑", "28-1AL1"), ("来料检", "28-1AL1"), ("空调", "28-1AK1"), ("垂直输送机", "28-1AP2")],
    "28栋2F": [("照明", "28-2AL1"), ("无尘", "28-2AK1"), ("空调", "28-2AK2"), ("电洛铁", "@lines"), ("机械臂", "28-2AP2"), ("天车", "28-2AP2"),
               ("热缩炉", "28-2AP3"), ("包膜机", "28-2AP3"), ("检重", "28-2AP3"), ("老化设备", "28-2AP4")],
    "28栋3F": [("照明", "28-3AL1"), ("电脑", "28-3AL1"), ("PE样品室", "28-3AL1"), ("空调", "28-3AK1"), ("电洛铁", "@lines"), ("机械臂", "28-3AP1")],
}
DEFAULT = {"26栋2F": "26-2AP3", "26栋3F": "26-3AP2", "28栋1F": "28-1AP1", "28栋2F": "28-2AP2", "28栋3F": "28-3AP1"}

# 清单里没有、现行布局里有的（假设值，待厂家 / 专项）
SUPP = dict(
    # 注塑机吨位 → (kW, 说明)：双色 280T 取 make_injection_equipment_list.POWER（《26栋1F注塑车间设备清单》12-03）的数，型号还没定
    MACH_KW={"280T": (35, "用电清单里没有；取《26栋1F注塑车间设备清单》（12-03）的 35 kW，型号未定")},
    # 行车吨位 → kW：卫华 CD 型钢丝绳电动葫芦参数表（weihuacraneglobal.com，CD 3T / 5T：起升电机 7.5 kW、运行电机 0.8 kW，2026-12-15 查），
    # 加大车运行 2 × 0.8 kW，每台约 10 kW；3 t 和 5 t 一样
    CRANE_KW={5: 10.0, 3: 10.0},
    AUX_SIDE=5.0,                                                              # 每台注塑机 8 kW 辅机预留里，机边（模温机、机械手、输送带、视觉）占多少；其余归中央供料
)


# ============================================================================================ 设计：设备 → 配电箱 → 回路
def machine_ratings(rows):
    out = {}
    for r in rows:
        if r["bld"] == "26栋" and r["g"] in ("G01", "G02", "G03"):
            name = r["name"].replace("(立式机）", "立式")
            out[name] = r["kw"]
            if name.endswith("T"):
                out.setdefault(name.split()[-1], r["kw"])
    return out


def design(services=None):
    import make_cad_dxf as M
    import floors_upper as FU
    import power_lines as PLN
    W = M._wms()
    PL = power_rows(FU)
    ROWS, PV = PL["ROWS"], PL["PV"]
    GP = {g[0]: dict(name=g[1], kx=g[3], cos=g[5]) for g in PL["GROUPS"]}
    boxes = OrderedDict((b["id"], dict(b, circuits=[], children=[], rooms=set(b["rooms"]), rects=list(b["rects"]))) for b in BOXES)
    assume, warn = [], []          # 假设值、要核的事（进说明）
    floors = {}                    # key → dict(fd, items=[...])

    def pe_row(row):
        how = row["how"]
        if how[0] == "mul":
            return (row["kw"] or 0) * (row["qty"] or 0)
        if how[0] == "par":
            return row["qty"] * PV[how[1]][0] / how[2]
        if how[0] == "cool":
            return row["qty"] * PV[how[1]][0] / PV["COP"][0] / 1000
        return PV["UTIL"][0] * sum(pe_row(ROWS[j]) for j in how[1])

    def phase_of(volt, kw):
        v = volt or ""
        if "380" in v or "三相" in v or "3P" in v:
            return 3
        if "220" in v or "110" in v or "221" in v:
            return 1
        return 3 if (kw or 0) >= 3 else 1

    for r in ROWS:                 # 清单里本来就标了「要核」的数：照清单画，写进说明
        if "要核" in (r.get("note") or "") and r["how"][0] == "mul":
            warn.append("%s%s %s %g kW × %d（%s）：清单备注「%s」；本图按清单原数画，待生产确认后改开关和电缆。"
                        % (r["bld"], r["floor"], r["name"].replace("电洛铁", "电烙铁"), r["kw"], r["qty"], r["volt"] or "电压未写", r["note"].split("要核：")[-1]))

    items = defaultdict(list)      # box id → [dict(name, kw, ph, g, n, pos, tag, src, note, assumed)]

    def add(box, name, kw, ph, g, n=1, pos=None, tag="", note="", assumed=False, lump=False, reserve=False, kin=None, **ex):
        assert box in boxes, box
        items[box].append(dict(name=name, kw=kw, ph=ph, g=g, n=n, pos=pos, tag=tag, note=note, assumed=assumed, lump=lump, reserve=reserve, kin=kin, ex=ex))

    def insert_box(nb, after):
        """按现行布局生成的箱：排在上一级和它已有的分箱后面"""
        its = list(boxes.items())
        idx = max(i for i, (k, v) in enumerate(its) if k == after or v["parent"] == after)
        its.insert(idx + 1, (nb["id"], dict(nb, circuits=[], children=[], rooms=set(nb["rooms"]), rects=list(nb["rects"]))))
        boxes.clear()
        boxes.update(its)

    def zone_box(key, cx, cy, fd):
        cand = [b for b in boxes.values() if b["key"] == key]
        for b in cand:
            for q in b["rects"]:
                if q[0] <= cx <= q[2] and q[1] <= cy <= q[3]:
                    return b["id"]
        best = None
        for r in fd["rooms"]:
            for q in r.get("rects") or []:
                if q[0] <= cx <= q[2] and q[1] <= cy <= q[3]:
                    a = (q[2] - q[0]) * (q[3] - q[1])
                    if best is None or a < best[0]:
                        best = (a, r["name"])
        if best:
            for b in cand:
                if best[1] in b["rooms"]:
                    return b["id"]
        ap = [b for b in cand if b["kind"] == "AP"]
        return min(ap, key=lambda b: math.hypot(b["pos"][0] - cx, b["pos"][1] - cy))["id"]

    rows_used = defaultdict(float)     # id(row) → 已经按图上台数计入的台数
    ac_skip = defaultdict(float)       # 楼层 → 清单里按面积预留、现在改成逐台配电的普通空调 kW

    for key in ORDER:
        fd = M.floor_data(key)
        b, fl = key[:3], key[3:]
        mine = [r for r in ROWS if r["bld"] == b and r["floor"] == fl]
        floors[key] = dict(fd=fd, objs=[])
        by = defaultdict(list)
        for r in mine:
            if r["how"][0] == "mul" and r["kw"]:
                by[r["name"]].append(r)

        if key == "26栋1F":
            KW = machine_ratings(ROWS)
            machs = [o for o in fd["objs"] if o["cls"] == "mach"]
            n_mach, inst = len(machs), 0.0
            # 柱边分箱：每排注塑机按南北顺序两台一组，挂在本排旁边那列柱子上离这两台最近的一根（和回风上引管分居南北两面）
            cols = [c for c in W["COLS26"] if 1.0 < (c[0] + c[2]) / 2 < fd["shell"]["W"] - 1.0]          # 车间中间的柱列，不含外墙壁柱
            col_lines = sorted({round((c[0] + c[2]) / 2, 2) for c in cols})
            mach_box = {}
            for pre, main, rn in (("A", "26-1AP1", "东排"), ("B", "26-1AP2", "中排")):
                row = sorted([o for o in machs if o["name"].startswith(pre)], key=lambda o: -(o["rect"][1] + o["rect"][3]) / 2)
                if not row:
                    continue
                east = max(o["rect"][2] for o in row)
                lx = min(col_lines, key=lambda v: abs(v - east))
                line_cols = sorted([c for c in cols if abs(round((c[0] + c[2]) / 2, 2) - lx) < 0.05], key=lambda c: c[1])
                used_cols = set()
                for k in range(0, len(row), 2):
                    grp = row[k:k + 2]
                    my = sum((o["rect"][1] + o["rect"][3]) / 2 for o in grp) / len(grp)
                    order_ = sorted(range(len(line_cols)), key=lambda i: abs((line_cols[i][1] + line_cols[i][3]) / 2 - my))
                    ci = next((i for i in order_ if i not in used_cols), order_[0])
                    used_cols.add(ci)
                    col = line_cols[ci]
                    bid = "%s%d" % (main, k // 2 + 1)
                    ids = [o["name"].split(" ", 1)[0] for o in grp]
                    insert_box(B(bid, key, "AP", "%s柱边动力箱（%s）" % (rn, "、".join(ids)), (round(lx, 2), round(col[3]+.59 if col[1] > 30 else col[1]-.59, 2)), main), after=main)
                    for o in grp:
                        mach_box[o["name"]] = bid
            for o in machs:
                mid, kind = o["name"].split(" ", 1)
                ton = kind.rsplit(" ", 1)[-1]
                kw, note, ass = KW.get(kind, KW.get(ton)), "", False
                if not kw:
                    kw, why = SUPP["MACH_KW"][ton]
                    note, ass = "功率待铭牌", True
                    assume.append("%s：%s，待厂家铭牌。" % (o["name"], why))
                inst += kw
                box = mach_box[o["name"]]
                c = ((o["rect"][0] + o["rect"][2]) / 2, (o["rect"][1] + o["rect"][3]) / 2)
                add(box, "注塑机 %s" % o["name"], kw, 3, "G01", pos=c, tag=mid, note=note, assumed=ass)
                add(box, "%s 机边辅机箱（模温机、机械手、输送带）" % mid, SUPP["AUX_SIDE"], 3, "G04", pos=c, tag=mid + "辅")
                floors[key]["objs"].append(dict(rect=o["rect"], box=box, tag=mid, kw=kw))
            aux = PV["AUX"][0]
            add("26-1AP3", "中央供料系统电控柜（干燥、除湿、真空泵）", round(n_mach * (aux - SUPP["AUX_SIDE"]), 1), 3, "G04", lump=True, note="分回路由供料系统厂家定")
            assume.append("注塑辅机：清单按每台注塑机 %g kW 预留、没有分项。本图拆成机边 %g kW / 台（模温机、机械手、输送带、视觉）和中央供料 %g kW / 台（干燥、除湿、真空泵），"
                          "%d 台合计仍是 %g kW；拆法是假设，待注塑部和供料系统厂家确认。" % (aux, SUPP["AUX_SIDE"], aux - SUPP["AUX_SIDE"], n_mach, n_mach * aux))
            add("26-1AP3", "原料仓、供料区插座", None, 1, None, n=2, reserve=True)
            for c in W["CRANE26"]["cranes"]:
                kw = SUPP["CRANE_KW"].get(c["t"], 10.0)
                add("26-1AP4", "%s %g t 滑触线电源" % (c["name"], c["t"]), kw, 3, "G10", assumed=True, note="功率待行车厂家")
            assume.append("行车 %d 台：清单里没有功率。参考卫华 CD 型钢丝绳电动葫芦参数表（3 t、5 t 都是起升电机 7.5 kW、运行电机 0.8 kW），加大车运行 2 × 0.8 kW，每台按 10 kW；"
                          "询价的是双梁、超低空小车，实际以行车厂家铭牌为准。" % len(W["CRANE26"]["cranes"]))
            for r in mine:
                if r["name"] == "搬运 AMR 充电桩":
                    add("26-1AP5", "搬运 AMR 充电桩", r["kw"], 1, r["g"], n=int(r["qty"]), note="型号待海柔确认")
                elif r["g"] == "G11":
                    add("26-1AL1", "车间照明", pe_row(r), 1, r["g"], lump=True)
                elif r["g"] == "G08":
                    add("26-1AL1", "品质办公室、注塑办公室设备及空调", r["kw"], 1, r["g"], n=int(r["qty"]), note="清单：办公室、检验室、空调 3 kW × 20")   # 12-17 此前「办公室（南）、品质室…」
            vl = next((r for r in ROWS if r["bld"] == b and r["name"] == "垂直输送机"), None)
            if vl:
                add("26-1AP5", "垂直输送机（1F–3F）", vl["kw"], 3, vl["g"], note="功率待厂家")
            add("26-1AP5", "货淋室", None, 3, None, reserve=True, note="功率待厂家")
            add("26-1AP5", "模具保养维修区插座、模具清洗机", None, 3, None, n=2, reserve=True, note="功率待注塑部")
            add("26-1AL1", "人员风淋室", None, 3, None, reserve=True, note="功率待厂家")
            import make_hvac_system as thermal
            import injection_air as IA
            air = thermal.get_design()["industrial"]
            heat = air["thermal"]
            assert inst == sum(heat["kw"].values())
            for code, desc, kw, note in IA.power(air):
                add("26-1AK1", code+" "+desc, kw, 3, "G12", tag=code, assumed=True, note=note)
            add("26-1AK1", "废气处理装置（风机另列）", None, 3, None, reserve=True, note="按树脂、产能、治理工艺及设备铭牌核定")
            assume.append("26栋一层按 %d 个机位、主机 %.1f kW 校核。全新风工业降温预留冷量 %d kW，COP %g。SF、JF、PF 电机分列，取消原按面积重复计算的通风负荷。"
                          % (n_mach, inst, heat["reserve"], PV["COP"][0]))
            # 屋面：空压机、冷却水 = 比例 × 现行布局注塑机装机
            ukw = round(PV["UTIL"][0] * inst, 1)
            add("26-RAP1", "空压机、冷干机、冷水机 / 冷却塔、水泵", ukw, 3, "G05", lump=True, note="分回路待设备选型")
            assume.append("屋面空压机、冷却水：按现行布局 %d 台注塑机装机 %.0f kW 的 %g%% 预留 = %.1f kW（清单的算法，清单按 21 台算是 %.1f kW）。"
                          % (n_mach, inst, PV["UTIL"][0] * 100, ukw, sum(pe_row(r) for r in ROWS if r["bld"] == b and r["floor"] == "楼顶")))
            floors[key]["n_mach"], floors[key]["mach_kw"] = n_mach, inst
            continue

        if key == "28栋1F":
            for r in mine:
                if r["g"] == "G00":
                    continue
                nm = r["name"]
                tgt = next((bx for k, bx in BY_NAME[key] if k in nm), DEFAULT[key])
                if r["how"][0] != "mul":
                    if r["g"] == "G12" and r["how"][0] == "cool":        # 12-16 空调照暖施逐台配电，不再整笔预留
                        ac_skip[key] += pe_row(r)
                        continue
                    add(tgt, nm.replace("空调预留：", "空调："), pe_row(r), 3, r["g"], lump=True, note="按面积估，分回路待暖通")
                    continue
                cat = "IQC " if r["cat"] == "IQC" else ("仓库" if r["cat"] == "仓库" and nm != "照明" else "")
                if nm == "照明":
                    add(tgt, "%s照明" % ("检验区" if r["cat"] == "IQC" else "仓库"), pe_row(r), 1, r["g"], lump=True)
                elif r["qty"] > 1 and r["kw"] < 2:
                    add(tgt, cat + nm, pe_row(r), 1, r["g"], lump=True, note="%g kW × %d" % (r["kw"], r["qty"]))
                else:
                    ph = 3 if any(t in nm for t in ("输送线", "服务器")) else 1          # 充电桩（3.5 kW、叉车 220 V 25 A）、工作站、RFID 按单相
                    add(tgt, nm, r["kw"], ph, r["g"], n=int(r["qty"]), note="待厂家" if r["src"] == PL["SRC_WH"] else "")
            vl = next((r for r in ROWS if r["bld"] == b and r["name"] == "垂直输送机"), None)
            if vl:
                add("28-1AP2", "垂直输送机（1F–3F）", vl["kw"], 3, vl["g"], note="功率待厂家")
            add("28-1AP1", "电池仓排风及防爆插座", None, 3, None, reserve=True, note="待消防 / 暖通定")
            continue

        # ---- 楼上四层：图上有的设备按位置归箱，清单里没画的按名字归箱
        FLD = FU.FLOORS.get(key, {})
        full = {}
        for e in FLD.get("equip", []):
            nm = e[0]
            short = FU.DEV[nm][3] if nm in getattr(FU, "DEV", {}) else nm
            full[(short, tuple(round(v, 2) for v in e[1]))] = nm
        placed = defaultdict(int)
        nopower = defaultdict(lambda: defaultdict(int))
        racks = [o for o in fd["objs"] if o["cls"] == "equip" and o["name"] == "老化架"]
        # 产线：哪台设备算哪条线、每条线多少工位 → power_lines.line_groups（按现行模型里设备和线体的位置）
        G = PLN.line_groups(fd)
        line_of = {i: ln["name"] for ln in G["lines"] for i in ln["equip"]}
        LN = OrderedDict((ln["name"], dict(name=ln["name"], rect=ln["rect"], room=ln.get("room") or "", seats=ln.get("seats"), length=ln.get("length"),
                                           conv=0.0, eq=OrderedDict(), eq_kw=0.0, iron_n=0, iron_kw=0.0, iron_unit=0.0, pos=None)) for ln in G["lines"])
        for oi, o in enumerate(fd["objs"]):
            q = o["rect"]
            c = ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
            if o["cls"] == "line":
                rs = by.get("流水线")
                if rs:
                    assert o["name"] in LN, ("power_lines 没有这条线", key, o["name"])
                    LN[o["name"]].update(conv=rs[0]["kw"], pos=c)
                    placed["流水线"] += 1
                continue
            if o["cls"] != "equip":
                continue
            nm0 = full.get((o["name"], tuple(round(v, 2) for v in q)), o["name"])
            nm = P_ALIAS.get(nm0, nm0)
            rs = by.get(nm)
            box = zone_box(key, c[0], c[1], fd)
            if nm0 == "垂直输送机":
                continue                                             # 电源在 1F 的箱
            if nm0 == "老化架":
                r0 = min(rs, key=lambda r: r["kw"]) if rs else None
                if r0:
                    kw = round(r0["kw"] * r0["qty"] / max(1, len(racks)), 2)
                    add(box, "老化架（每架约 %d 位）" % round(r0["qty"] / max(1, len(racks))), kw, 1, r0["g"], pos=c, note="%s 0.2 kW / 位" % (r0["volt"] or ""))
                    rows_used[id(r0)] = r0["qty"]
                continue
            if not rs:
                if nm0 and not any(t in nm0 for t in P_PASSIVE):
                    nopower[box][nm0] += 1
                continue
            if nm0 == "老化柜":
                row = max(rs, key=lambda r: r["kw"])
            else:
                k, acc, row = placed[nm], 0, rs[-1]
                for r in rs:
                    acc += r["qty"]
                    if k < acc:
                        row = r
                        break
            placed[nm] += 1
            rows_used[id(row)] += 1
            if oi in line_of and LN[line_of[oi]]["conv"]:            # 线边设备：并进这条线的整线电源
                d = LN[line_of[oi]]
                k = (nm.replace("₂", "2"), row["kw"])
                d["eq"][k] = d["eq"].get(k, 0) + 1
                d["eq_kw"] += row["kw"]
            else:
                add(box, nm.replace("₂", "2"), row["kw"], phase_of(row["volt"], row["kw"]), row["g"], pos=c)
                floors[key]["objs"].append(dict(rect=q, box=box, tag=None, name=nm.replace("₂", "2"), kw=row["kw"]))
        for box, d in nopower.items():
            for nm, n in d.items():
                add(box, "%s × %d 台" % (nm, n), None, 3 if "缠膜" in nm else 1, None, reserve=True, note="清单里没有功率，待厂家")
        # 清单里有、图上没画（或比图上多）的
        drop = OrderedDict()                                         # (名称, kW) → [_, 没计入的台数]
        for r in mine:
            if r["g"] == "G00":
                continue
            nm = r["name"]
            if r["how"][0] != "mul" or not r["kw"]:
                if r["g"] == "G12" and r["how"][0] == "cool" and "无尘" not in nm:      # 12-16 普通空调照暖施逐台配电；无尘车间的净化空调还按面积留
                    ac_skip[key] += pe_row(r)
                    continue
                tgt = next((bx for k, bx in BY_NAME[key] if k in nm), DEFAULT[key])
                lab = nm.replace("空调预留：", "空调：").replace("照明预留：", "照明：")
                add(tgt, lab, pe_row(r), 3 if r["g"] == "G12" else 1, r["g"], lump=True, note="按面积估" + ("，分回路待暖通" if r["g"] == "G12" else ""))
                continue
            if nm == "流水线":
                left = 0                                             # 流水线按图上条数
                if placed["流水线"] != sum(x["qty"] for x in by["流水线"]):
                    warn.append("%s 流水线：图上 %d 条（含包装台），清单 %d 条；本图按图上条数、线体每条 %g kW。" % (key, placed["流水线"], sum(x["qty"] for x in by["流水线"]), r["kw"]))
                    by["流水线"] = [dict(r, qty=placed["流水线"])]
                continue
            left = r["qty"] - rows_used.get(id(r), 0)
            if nm in P_SMALL or left > 0:
                if left <= 0:
                    continue
                tgt = next((bx for k, bx in BY_NAME[key] if k in nm), DEFAULT[key])
                ph = phase_of(r["volt"], r["kw"])
                if tgt == "@lines":                                  # 工位上的小件（电烙铁）：分到各条流水线（不含包装台），按工位数；没有工位数的按线长
                    el = [d for d in LN.values() if d["conv"] and d["name"].startswith("线")]
                    wts = [d["seats"] or 0 for d in el]
                    if not all(wts):
                        wts = [d["length"] or 1.0 for d in el]
                    tw_, rest = float(sum(wts)) or 1.0, int(left)
                    for i, (d, w) in enumerate(zip(el, wts)):
                        n = rest if i == len(el) - 1 else min(rest, int(round(left * w / tw_)))
                        rest -= n
                        d["iron_n"] += n
                        d["iron_kw"] += r["kw"] * n
                        d["iron_unit"] = r["kw"]
                    if not el:
                        add(DEFAULT[key], nm.replace("电洛铁", "电烙铁"), round(r["kw"] * left, 2), 1, r["g"], lump=True, note="%g kW × %d" % (r["kw"], left))
                elif nm in P_SMALL:
                    add(tgt, nm, round(r["kw"] * left, 2), 1, r["g"], lump=True, note="%g kW × %d" % (r["kw"], left))
                else:                                                # 12-15 用户「全都改」③：清单有、现行布局图上没画的设备不计
                    k = (nm.replace("₂", "2"), r["kw"])
                    drop.setdefault(k, [0, 0])
                    drop[k][1] += left
        for (nm, kw_), (_x, n_drop) in drop.items():
            n_list = sum(r["qty"] for r in mine if r["name"].replace("₂", "2") == nm and r["kw"] == kw_)
            n_draw = n_list - n_drop
            warn.append("%s %s（%g kW）：清单共 %d 台，%s；按现行布局，%s %d 台本图没有计入，要用的话位置定了再加回路。" % (
                key, nm, kw_, n_list, "现行布局图上没有画" if not n_draw else "图上画了 %d 台" % n_draw, "这" if not n_draw else "多出的", n_drop))
        # 产线整线电源：线体 + 线边设备 + 工位，再加 30%
        floors[key]["lines"] = []
        for d in LN.values():
            if not d["conv"]:
                continue
            tot_ = d["conv"] + d["eq_kw"] + d["iron_kw"]
            cap = round(tot_ * (1 + LINE_MARGIN), 1)
            box = zone_box(key, d["pos"][0], d["pos"][1], fd)
            add(box, "产线 %s 整线电源" % d["name"], cap, 3, "G06", pos=d["pos"], tag=d["name"], kin=1.0, poles="4P", rcd=True, rcd_ma=100,
                note="线体 %g + 设备 %g + 工位 %g = %g kW，加 %d%%" % (d["conv"], round(d["eq_kw"], 2), round(d["iron_kw"], 2), round(tot_, 2), round(LINE_MARGIN * 100)))
            floors[key]["objs"].append(dict(rect=d["rect"], box=box, tag=d["name"], kw=cap))
            d.update(sum=tot_, cap=cap, box=box, key=key)
            floors[key]["lines"].append(d)
        # 跨楼层的：机械臂两层各一半，天车按 overhead_routes
        arm = next((r for r in ROWS if r["bld"] == b and r["g"] == "G09"), None)
        if arm:
            n = int(math.ceil(arm["qty"] / 2.0)) if fl == "2F" else int(arm["qty"] // 2)
            tgt = next(bx for k, bx in BY_NAME[key] if k == "机械臂")
            add(tgt, "机械臂预留电源", round(n * PV["ARM"][0], 2), 3, "G09", lump=True, note="%d 台 × %g kW，型号和位置未定" % (n, PV["ARM"][0]))
        if PL["OHR"].get("%s-%s" % (b[:2], fl)) is not None:
            tgt = next((bx for k, bx in BY_NAME[key] if k == "天车"), DEFAULT[key])
            add(tgt, "天车（空中输送小车）", 1.0, 3, "G10", note="1 kW 是假设，待厂家")

    # ---- 空调通风（12-16 第二版）：照暖施第二版逐台配电
    import make_hvac_system as HV
    HD = HV.get_design()
    MOTOR = [0.25, 0.37, 0.55, 0.75, 1.1, 1.5, 2.2, 3.0, 4.0, 5.5, 7.5, 11.0, 15.0]
    hv_cnt = defaultdict(lambda: defaultdict(int))
    for key in ORDER:
        aks = [b_ for b_ in boxes.values() if b_["key"] == key and b_["kind"] == "AK"]
        ak = next((b_["id"] for b_ in aks if "净化" not in b_["name"]), aks[0]["id"])
        cf = HD["floors"][key]["cf"]
        for o in cf["outdoor"]:
            if o["st"] == "取消":
                hv_cnt[key]["取消"] += 1
                continue
            if o["st"] == "待定":                                    # 无尘车间里的：定为洁净室后取消，容量已按净化空调留
                hv_cnt[key]["待定"] += 1
                continue
            ins = [u for u in HD["floors"][key]["units"] if u["no"] in o["indoor"]]
            hp = o.get("hp") or (10 if len(o["indoor"]) >= 2 else (ins[0].get("hp") if ins and ins[0].get("hp") else 5))
            if hp >= 10:
                kw, src, ass = 7.2, "匠芯图上标 7.2 kW", False
            elif hp >= 5:
                kw, src, ass = 4.6, "功率按 4.6 kW 估，单相还是三相待匠芯给完整型号", True
            else:
                kw, src, ass = round(hp * 0.9, 1), "功率估，待铭牌", True
            add(ak, "空调室外机 %s（%g 匹，带 %s）" % (o["no"], hp, "、".join(o["indoor"]) or "内机未连"), kw, 3 if hp >= 5 else 1, "G12", pos=(o["x"], o["y"]),
                tag="K%s" % o["no"], note=src, assumed=ass)
            hv_cnt[key]["室外机"] += 1
        for f_ in HD["fas"]:
            if f_["key"] != key:
                continue
            kw = round(HV.fa_cool(f_["q"]) / PV["COP"][0] + f_["q"] / 3600.0 * 400 / 0.5 / 1000.0, 1)
            add(ak, "新风机 %s（%d m3/h，带冷却段）" % (f_["id"], f_["q"]), kw, 3 if kw > 3 else 1, "G12", pos=tuple(f_["unit"]), tag="K%s" % f_["id"],
                note="按新风冷量 ÷ 能效 %g 加风机估，待选型" % PV["COP"][0], assumed=True)
            hv_cnt[key]["新风机"] += 1
        for e_ in HD["exh"]:
            if e_["key"] != key or not e_.get("path") or "设备清单" in e_["how"]:
                continue
            nm_ = "排风机 E%d %s%s" % (e_["no"], e_["short"], "（防爆，和气体报警联动）" if e_.get("ach") == "accident" else "")
            if e_["q"]:
                need = e_["q"] / 3600.0 * 300 / 0.5 / 1000.0
                kw = next((m_ for m_ in MOTOR if m_ >= need), MOTOR[-1])
                add(ak, nm_, kw, 1 if kw <= 0.75 else 3, "G12", pos=tuple(e_["pos"]), tag="KE%d" % e_["no"], note="按风量和 300 Pa 估，待选型", assumed=True)
            else:
                add(ak, nm_, None, 3, None, reserve=True, note="风量待定")
            hv_cnt[key]["排风机"] += 1
        if ac_skip.get(key) or hv_cnt[key]:
            kw_new = sum(it["kw"] * it["n"] for it in items[ak] if it.get("tag", "").startswith("K") and it["kw"])
            assume.append("%s 空调通风：%s；本版改成逐台配电——室外机 %d 台（照匠芯 11-30 图，10 匹每台 7.2 kW）、新风机 %d 台、排风机 %d 台，合计 %.1f kW%s。"
                          % (key, ("清单按面积指标预留 %.1f kW" % ac_skip[key]) if ac_skip.get(key) else "清单里没有单列普通空调", hv_cnt[key]["室外机"], hv_cnt[key]["新风机"], hv_cnt[key]["排风机"], kw_new,
                             "；另有 %d 台室外机在无尘车间里，按净化空调留了容量，没有再计" % hv_cnt[key]["待定"] if hv_cnt[key]["待定"] else ""))
    # ---- 漏掉的回路：开水器、快速门 / 卷帘门、化学品仓
    import make_water_system as WS
    for pt in WS.POINTS:
        if any(fx[0] == "开水器" for fx in pt["fix"]):
            al = next(b_["id"] for b_ in boxes.values() if b_["key"] == pt["key"] and b_["kind"] == "AL")
            add(al, "开水器（%s）" % pt["name"].split("（")[0].strip(), None, 3, None, reserve=True, note="功率待选型（常见 3～9 kW）；带剩余电流保护", rcd=True)
    for key in ORDER:
        n_fast = sum(1 for d_ in floors[key]["fd"]["doors"] if any(t in (d_.get("type") or "") for t in ("快速", "卷帘", "卷闸")))
        if n_fast:
            tgt = DEFAULT.get(key) or "26-1AP5"
            add(tgt, "快速门 / 卷帘门电机", None, 3, None, n=n_fast, reserve=True, note="每樘一路，功率待厂家（常见 0.75～1.5 kW）")
    add("28-1AL1", "化学品仓照明（防爆灯具）", None, 1, None, reserve=True, note="楼外现有小房；防爆等级待消防设计")
    add("28-1AL1", "化学品仓防爆空调", None, 3, None, reserve=True, note="清单列了 1 套；功率待选型")
    add("28-3AK1", "机房空调（24 小时运行，单独回路）", None, 3, None, reserve=True, note="机房在三层西北角；型号待弱电 / 暖通定")
    # ---- 箱位核对：不放在电房、老化房、楼梯间里，不压设备，不堵门；有冲突的挪到最近的柱边或外墙边
    BAD_ROOM = ("电房", "老化房", "楼梯", "货梯", "卫", "洗手间", "电池仓", "刷胶房", "更衣", "办公室（南）", "品质办公室", "注塑办公室", "品质室", "茶水间")   # 12-17 加南头两间
    # 26栋三层、28栋二层的总箱原来画在老化房里：不指定位置，由下面的规则沿南墙往西挪到老化房外（离竖向引上点近，干线不用穿老化房）
    MOVE = {"28-2AP3": (25.5, 24.5), "28-2AP4": (25.5, 11.45),  # 从东柱内侧落箱，横段绕开新风管
            "28-1AP1": (10.8, 0.55),                                                                                   # 原来在地牛道上：挪到南墙边
            "26-1AK1": (26.55, 17.0), "28-1AK1": (26.15, 20.0)}                                                        # 原来画在电房里：挪到东墙边，靠净化机组 / 空调室外机
    moved = []

    def _dseg(px, py, sg):
        x0_, y0_, x1_, y1_ = sg
        dx_, dy_ = x1_ - x0_, y1_ - y0_
        L2 = dx_ * dx_ + dy_ * dy_
        t_ = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x0_) * dx_ + (py - y0_) * dy_) / L2))
        return math.hypot(px - x0_ - t_ * dx_, py - y0_ - t_ * dy_)

    for key in ORDER:
        fd_ = floors[key]["fd"]
        s_ = fd_["shell"]
        cols_ = FU.fl_cols(FU.FLOORS[key]) if key in FU.FLOORS else (W["COLS28"] if key == "28栋1F" else W["COLS26"])
        obst = [o_["rect"] for o_ in fd_["objs"] if o_["cls"] != "unit"]
        doors_ = [d_["seg"] for d_ in list(fd_["doors"]) + list(fd_.get("newdoors") or []) + list(fd_.get("xdoors") or []) if d_.get("seg")]
        bad = [q_ for r_ in fd_["rooms"] if any(t in r_["name"] for t in BAD_ROOM) for q_ in r_["rects"]]
        used_pos = []

        def ok(x, y):
            if not (0.25 < x < s_["W"] - 0.25 and 0.25 < y < s_["D"] - 0.25):
                return False
            if any(q_[0] - 0.05 <= x <= q_[2] + 0.05 and q_[1] - 0.05 <= y <= q_[3] + 0.05 for q_ in bad):
                return False
            if any(q_[0] - 0.1 < x + 0.3 and x - 0.3 < q_[2] + 0.1 and q_[1] - 0.1 < y + 0.5 and y - 0.5 < q_[3] + 0.1 for q_ in obst):
                return False
            if any(_dseg(x, y, sg) < 1.0 for sg in doors_):
                return False
            return all(math.hypot(x - u_[0], y - u_[1]) > 1.05 for u_ in used_pos)
        from shapely.geometry import Point as _Pt, box as _box
        from shapely.ops import unary_union as _uu
        # 有隔墙的房间：同名的几块矩形先并起来再取外轮廓（一间房拆成几块矩形时，块和块之间的线不是墙）
        byname = defaultdict(list)
        for r_ in fd_["rooms"]:
            if r_.get("walled") or r_.get("core"):
                byname[r_["name"]] += [_box(*q_) for q_ in r_["rects"]]
        edges = [_uu(v_).boundary for v_ in byname.values() if v_]

        def attached(x, y):
            """贴着墙或柱（箱要挂墙、靠柱，不立在通道中间）"""
            if x < 0.95 or x > s_["W"] - 0.95 or y < 0.95 or y > s_["D"] - 0.95:
                return True
            if any(c_[0] - 0.75 <= x <= c_[2] + 0.75 and c_[1] - 0.75 <= y <= c_[3] + 0.75 for c_ in cols_):
                return True
            pt_ = _Pt(x, y)
            return any(e_.distance(pt_) <= 0.65 for e_ in edges)
        cand = []
        for c_ in cols_:
            cx_, cy_ = (c_[0] + c_[2]) / 2, (c_[1] + c_[3]) / 2
            cand += [(cx_, c_[1] - 0.55), (cx_, c_[3] + 0.55), (c_[0] - 0.35, cy_), (c_[2] + 0.35, cy_)]
        k_ = 1.0
        while k_ < s_["D"] - 1:
            cand += [(0.55, k_), (s_["W"] - 0.55, k_)]
            k_ += 1.0
        k_ = 1.0
        while k_ < s_["W"] - 1:
            cand += [(k_, 0.6), (k_, s_["D"] - 0.6)]
            k_ += 1.0
        for b_ in [b_ for b_ in boxes.values() if b_["key"] == key]:
            if key == "26栋1F" and b_["parent"] in ("26-1AP1", "26-1AP2"):      # 注塑柱边分箱：位置是按机台定的，不动
                used_pos.append(b_["pos"])
                continue
            old = b_["pos"]
            want = MOVE.get(b_["id"], old)
            if ok(*want):
                new = want
            else:
                steps = [k_ * 0.5 * sg_ for k_ in range(1, 21) for sg_ in (1, -1)]                         # 先沿原来那面墙左右、前后挪（每步 0.5 m，最多 10 m），再考虑柱边和外墙边
                slide = [(want[0] + d_, want[1]) for d_ in steps] + [(want[0], want[1] + d_) for d_ in steps]
                opts = sorted((q_ for q_ in slide + cand if ok(*q_)), key=lambda q_: (not attached(*q_), math.hypot(q_[0] - want[0], q_[1] - want[1])))
                new = opts[0] if opts and math.hypot(opts[0][0] - want[0], opts[0][1] - want[1]) <= 15 else want
            new = (round(new[0], 2), round(new[1], 2))
            used_pos.append(new)
            if math.hypot(new[0] - old[0], new[1] - old[1]) > 0.05:
                moved.append((b_["id"], old, new, "按审查意见挪开" if b_["id"] in MOVE else "原位置压设备、堵门或在电房 / 老化房里"))
                b_["pos"] = new

    # ---- 照明、插座逐回路（12-16 用户「补照明插座平面」）：照匠芯的灯位和插座点位，按就近的照明插座箱（南头 AL1、北头 AL2）分回路
    import elec_points as EP
    cz26 = M.clean26(W)
    EP.H_LAMP["注塑防尘区"] = cz26["low"] / 1000
    lights, socks = OrderedDict(), OrderedDict()
    for key in ORDER:
        als = sorted([(b_["id"], b_["pos"]) for b_ in boxes.values() if b_["key"] == key and b_["kind"] == "AL"], key=lambda t: t[1][1])
        al = als[0][0]
        extra = [("注塑防尘区", [(q[0], q[1] + 30.0, q[2], q[3] + 30.0) for q in W["CEIL26"]["rects"]])] if key == "26栋1F" else []
        fd_ = floors[key]["fd"]
        # 照明
        LD = EP.light_design(key, fd_, als, extra, HD, services)
        its = [it for b_ in boxes.values() if b_["key"] == key for it in items[b_["id"]] if it["g"] == "G11" and it["lump"] and it["kw"]]
        old = sum(it["kw"] for it in its)
        for b_ in boxes.values():
            if b_["key"] == key:
                items[b_["id"]] = [it for it in items[b_["id"]] if not any(it is q_ for q_ in its)]
        for c in LD["circuits"]:
            add(c["box"], "照明：%s（%d 盏）" % (c["label"], c["n"]), c["kw"], 1, "G11", note="估长 %.0f m，压降 %.1f%%" % (c["len"], c["du"]), rcd=False, light=c["no"], s_min=c["s"])
        rest = round(old - LD["kw"], 2)
        if rest > 0.3:
            add(al, "照明余量（清单数比图上灯具多的部分）", rest, 1, "G11", lump=True, note="应急照明、局部照明、灯带等，待定")
        if LD["flags"] and not LD.get("lux"):
            add(al, "照明预留（待补灯的房间）", None, 1, None, reserve=True, note="匠芯图上没有灯或灯明显偏少的房间，补灯后接入")
        assume.append("%s 照明：匠芯灯具布置图上 %d 盏（吊线平板灯 72 W、平板灯 60 W）%s，合 %.1f kW，逐灯分成 %d 路（%s），见照明平面图；清单按面积估的是 %.1f kW%s。"
                      % (key, len(LD["lamps"]) - LD.get("n_add", 0), "，按照度估算补了 %d 盏（见照度估算表）" % LD["n_add"] if LD.get("n_add") else "", LD["kw"], len(LD["circuits"]), "、".join("%s %d 路" % (i_, sum(1 for c in LD["circuits"] if c["box"] == i_)) for i_, _p in als),
                         old, "，多出来的 %.1f kW 留作照明余量" % rest if rest > 0.3 else ""))
        LD["box"], LD["boxes"], LD["old"] = al, [i_ for i_, _p in als], old
        lights[key] = LD
        # 插座
        cols_ = FU.fl_cols(FU.FLOORS[key]) if key in FU.FLOORS else (W["COLS28"] if key == "28栋1F" else W["COLS26"])
        SD = EP.socket_design(key, fd_, als, cols_, extra)
        fcs = [c for c in SD["circuits"] if c["kind"] == "F"]
        pcs = [it for b_ in boxes.values() if b_["key"] == key for it in items[b_["id"]] if it["lump"] and it["kw"] and it["ph"] == 1 and "电脑" in it["name"]]
        pc_kw = sum(it["kw"] for it in pcs)
        n_seat = sum(c["seats"] for c in fcs)
        full = n_seat * EP.SEAT_W / 1000.0                       # 座位坐满、每座一台电脑
        f_kw = max(pc_kw, full)
        if fcs:                                                  # 办公桌插座的负荷：清单的「电脑」总数和按座位算的取大值，分摊到各组，不重复计
            for b_ in boxes.values():
                if b_["key"] == key:
                    items[b_["id"]] = [it for it in items[b_["id"]] if not any(it is q_ for q_ in pcs)]
            for c in fcs:
                c["kw"] = round(f_kw * c["seats"] / float(n_seat), 2)
        for c in SD["circuits"]:
            if c["kind"] == "F":
                add(c["box"], "插座：%s（%d 个）" % (c["label"], c["n"]), c["kw"], 1, "G08",
                    note=("每座按 %d W 计" % EP.SEAT_W if full >= pc_kw else "清单的办公电脑 %.1f kW 按座位数分摊" % pc_kw) + "；估长 %.0f m" % c["len"],
                    assumed=full >= pc_kw, rcd=True, sock=c["no"], s_min=c["s"])
            else:
                add(c["box"], "插座：%s（%d 个）" % (c["label"], c["n"]), c["kw"], 1, "G08", note="每个按 %d W 估；估长 %.0f m" % (EP.SOCK_W, c["len"]), assumed=True, rcd=True, sock=c["no"], s_min=c["s"])
        if SD.get("none"):
            add(al, "插座预留（匠芯图上没有插座的房间）", None, 1, None, reserve=True, note="、".join(SD["none"])[:60])
        if SD["sockets"]:
            nb = SD["n_by"]
            assume.append("%s 插座：匠芯 11-30 插座布置图上 %d 个（%s）；分 %d 路（%s）。墙面插座每个按 %d W 计（假设：保洁、检修、临时用电）%s%s%s。"
                          % (key, len(SD["sockets"]), "、".join("%s 型 %d" % (k_, v_) for k_, v_ in sorted(nb.items())), len(SD["circuits"]),
                             "、".join("%s %d 路" % (i_, sum(1 for c in SD["circuits"] if c["box"] == i_)) for i_, _p in als), EP.SOCK_W,
                             "；办公桌上的插座（F 型）按座位成组（匠芯图上一处 4 个 = 面对面两个座位），共 %d 个座位，每路不超过 %d 个座位；负荷按每座 %d W 算是 %.1f kW，清单里办公电脑是 %.1f kW，取大值 %.1f kW" % (
                                 n_seat, EP.SEAT_CAP, EP.SEAT_W, full, pc_kw, f_kw) + (
                                 "（《各部门需求分配》里办公卡位是生产 / 品质 / PE 37、大货采购 12、人资 5，另留 14 个预留工位，现行布局图上画了 70 个工位，和匠芯图的座位数对得上；清单的电脑台数偏少）" if key == "28栋3F" else "") if fcs else "",
                             "；%d 个按现行墙、柱挪了位置" % (SD["moved"] + SD.get("far", 0)) if (SD["moved"] or SD.get("far")) else "",
                             "；%d 个原处已无墙、附近又已有插座，取消" % SD["cancel"] if SD.get("cancel") else ""))
        else:
            warn.append("%s 插座：匠芯插座布置图的点位没有提取到，本层插座平面图是空的。" % key)
        SD["box"], SD["boxes"] = al, [i_ for i_, _p in als]
        socks[key] = SD
    assume.append("照明插座箱：每层在北头加了一只北区照明插座箱 AL2（共 6 只）。楼长 50 m，只在南头设一只箱的话，北半层的照明回路要一百多米、插座回路几乎都要放大线径；"
                  "加了以后各回路一般在 60 m 以内。一层的 AL2 由北区动力箱供电，二、三层的由本层动力总箱供电。")

    # 弱电：每层弱电箱（网络、监控）由本层照明箱单独一路供电；机房 UPS 单独一路（12-15 用户「弱电保护」）
    for key in ORDER:
        al = next(b["id"] for b in boxes.values() if b["key"] == key and b["kind"] == "AL")
        add(al, "本层弱电箱电源（网络、监控）", None, 1, None, reserve=True, note="专用回路，不和插座共用；弱电箱内设 T3 浪涌保护器")
    add("28-3AL1", "机房 UPS 电源（服务器、核心交换机、录像机）", None, 1, None, reserve=True, note="专用回路；在线式 UPS，容量由弱电设计定")
    for key in ("26栋1F", "28栋1F"):                              # 12-17 同事的计量补充：采集网关放一层电房，旁边留 220 V 插座
        add("%s-1AL1" % key[:2], "采集网关电源插座（1F 电房内，220 V）", None, 1, None, reserve=True, note="专用回路，不和插座共用；网关放电房低压柜旁")

    # ---------------------------------------------------------------- 设备 → 回路
    def circuits_of(bid):
        b = boxes[bid]
        out = []
        its = items[bid]
        # 合并同类：同名同功率同相的单台设备
        grp = OrderedDict()
        for it in its:
            if it["lump"] or it["reserve"] or it["tag"]:
                grp[("u", len(grp))] = dict(it)
                continue
            k = (it["name"], it["kw"], it["ph"], it["g"], it["note"])
            if k in grp:
                grp[k]["n"] += it["n"]
            else:
                grp[k] = dict(it)
        for it in grp.values():
            g = GP.get(it["g"]) if it["g"] else None
            cos = g["cos"] if g else 0.8
            if it["reserve"]:
                in_ = 16
                out.append(dict(name=it["name"], n=it["n"], kw=None, ph=it["ph"], g=None, in_=in_, s=2.5, rcd=((it["ph"] == 1 or "插座" in it["name"]) and not any(t in it["name"] for t in ("弱电", "UPS"))) or bool((it.get("ex") or {}).get("rcd")),
                                note="预留；" + it["note"] if it["note"] else "预留", per="", ib=0.0, assumed=False, tag=it["tag"]))
                continue
            kw, n, ph = it["kw"], it["n"], it["ph"]
            if it["lump"]:                                            # 一项合计功率：照明、空调、供料、工位插座
                if it["g"] == "G11":                                  # 照明：每回路 ≤ 1.5 kW
                    k = max(1, int(math.ceil(kw / 1.5)))
                    out.append(dict(name=it["name"], n=k, kw=round(kw / k, 2), ph=1, g=it["g"], note=it["note"], tag="", assumed=it["assumed"], per="", lump=True))
                elif ph == 1:                                         # 工位插座、电脑等：每回路 ≤ 3 kW
                    k = max(1, int(math.ceil(kw / 3.0)))
                    out.append(dict(name=it["name"], n=k, kw=round(kw / k, 2), ph=1, g=it["g"], note=it["note"], tag="", assumed=it["assumed"], per="", rcd=True, lump=True))
                else:
                    out.append(dict(name=it["name"], n=1, kw=kw, ph=3, g=it["g"], note=it["note"], tag="", assumed=it["assumed"], per="", lump=True))
                continue
            if ph == 1 and kw < 2 and n > 1:                          # 单相小设备：几台合一路，每回路 ≤ 3 kW
                per = max(1, int(3.0 // kw))
                k = int(math.ceil(n / float(per)))
                full_n, last = divmod(n, per)
                if full_n:
                    out.append(dict(name=it["name"], n=full_n, kw=round(kw * per, 2), ph=1, g=it["g"], note=it["note"], tag="", assumed=it["assumed"],
                                    per="每回路 %d 台 × %g kW" % (per, kw), rcd=True))
                if last:
                    out.append(dict(name=it["name"], n=1, kw=round(kw * last, 2), ph=1, g=it["g"], note=it["note"], tag="", assumed=it["assumed"],
                                    per="%d 台 × %g kW" % (last, kw), rcd=True))
                continue
            out.append(dict(name=it["name"], n=n, kw=kw, ph=ph, g=it["g"], note=it["note"], tag=it["tag"], assumed=it["assumed"], per="",
                            rcd=(ph == 1), kin=it.get("kin")))
            out[-1].update(it.get("ex") or {})
        # 选开关、电缆
        for c in out:
            if c.get("kw") is None:
                continue
            g = GP[c["g"]]
            c["cos"] = g["cos"]
            kx = g["kx"] if (c.get("lump") and c["ph"] == 3) else 1.0      # 一项合计功率的三相回路（空调、供料、公用、机械臂预留）按计算负荷选
            c["kx_used"] = kx
            c["ib"] = c["kw"] * kx / (math.sqrt(3) * U3 * g["cos"]) if c["ph"] == 3 else c["kw"] / (U1 * g["cos"])
            c["in_"] = pick_in(c["ib"], c.get("kin") or K_IN)
            c["s"] = pick_cable(c["in_"])[1]
            c["nc"] = pick_cable(c["in_"])[0]
            if c.get("s_min") and c["s"] < c["s_min"]:              # 照明、插座回路按压降放大过的
                c["s"] = c["s_min"]
            c.setdefault("rcd", False)
        return out

    for bid, b in boxes.items():
        if b["kind"] != "MAIN":
            b["circuits"] = circuits_of(bid)
    # 箱负荷
    def box_load(b):
        pe = pj = qj = 0.0
        for c in b["circuits"]:
            if c.get("kw") is None:
                continue
            g = GP[c["g"]]
            p = c["kw"] * c["n"]
            pe += p
            # 工业降温、补排风联锁时允许同时满开，该柜按全容量校核。
            kx = 1.0 if b["id"] == "26-1AK1" else g["kx"]
            pj += p * kx
            qj += p * kx * math.tan(math.acos(g["cos"]))
        return pe, pj, qj

    for bid, b in boxes.items():
        if b["kind"] == "MAIN":
            continue
        b["pe"], b["pj"], b["qj"] = box_load(b)
    for bid, b in boxes.items():
        if b["parent"] != "电房":
            boxes[b["parent"]]["children"].append(bid)

    def depth(bid):
        p = boxes[bid]["parent"]
        return 0 if p == "电房" else 1 + depth(p)
    by_depth = sorted(boxes, key=lambda i: -depth(i))           # 12-16 第三版：一层多了一级（一层总柜 → 注塑动力总柜 → 柱边分箱），下级先算
    for bid in by_depth:
        b = boxes[bid]
        ch = [boxes[c] for c in b["children"]]
        if b["kind"] == "MAIN":                                  # 总箱 = 下面各箱之和
            b["pe"], b["pj"], b["qj"] = (sum(c[k] for c in ch) for k in ("pe", "pj", "qj"))
        elif ch:                                                 # 带分箱的动力箱（一层北区动力箱带北区照明插座箱）= 自己的回路 + 分箱；第二版漏了分箱
            for k in ("pe", "pj", "qj"):
                b[k] += sum(c[k] for c in ch)
    H = M.HEIGHTS
    for bid, b in boxes.items():
        sj = math.hypot(b["pj"], b["qj"])
        b["sj"], b["cos"] = sj, (b["pj"] / sj if sj else 0.8)
        b["ij"] = sj / (math.sqrt(3) * U3)
    for bid, b in boxes.items():
        big = max([c["in_"] for c in b["circuits"]] + [16])
        b["_big"] = big
    order = by_depth                                             # 下级的进线开关先定，上级的出线和它同档
    assert all(b["circuits"] or b["kind"] == "MAIN" for b in boxes.values()), [bid for bid, b in boxes.items() if not b["circuits"] and b["kind"] != "MAIN"]
    for bid in order:
        b = boxes[bid]
        big = max([b["_big"]] + [boxes[c]["in_"] for c in b["children"]]) if b["kind"] != "MAIN" else max(boxes[c]["in_"] for c in b["children"])
        in_ = max(pick_in(b["ij"], K_BOX, floor=32), big)
        n_real = (sum(c["n"] for c in b["circuits"]) + len(b["children"])) if b["kind"] != "MAIN" else len(b["children"])
        if in_ == big and n_real >= 3:
            in_ = step_up(big)
        b["in_"] = in_
        # 长度（估）：到上一级的直角走向 + 竖向
        if b["parent"] == "电房":
            p0 = SRC_POS[b["bld"]]
            fl = b["floor"]
            hs = [H[b["bld"] + f][0] / 1000.0 for f in ("1F", "2F", "3F")]
            vert = {"1F": 0.0, "2F": hs[0], "3F": hs[0] + hs[1], "楼顶": sum(hs)}[fl]
        else:
            p0, vert = boxes[b["parent"]]["pos"], 0.0
        horiz = abs(b["pos"][0] - p0[0]) + abs(b["pos"][1] - p0[1])
        pts = feeder_path(b, boxes)
        if pts:
            # 楼上电房至引上点段另按原有路径估算，升降段计入长度和压降。
            start = abs(pts[0][0]-p0[0]) + abs(pts[0][1]-p0[1])
            horiz = max(horiz, start + sum(math.dist(a, c) for a, c in zip(pts, pts[1:])))
            vert += max(0, tray_bottom(b["key"], pts)-TRAY_UNDER[b["key"]]) * 2 / 1000
        b["len"] = math.ceil((horiz + vert) * 1.1 + 6.0)
        n, s = pick_cable(in_)
        du = du_pct(b["ij"], b["len"], n, s, b["cos"])
        up = 0
        while du > DU_MAX and up < 4:
            sizes = list(IZ)
            if s == sizes[-1]:
                n += 1
            else:
                s = sizes[sizes.index(s) + 1]
            du = du_pct(b["ij"], b["len"], n, s, b["cos"])
            up += 1
        if n > 6 or n*IZ[s]*KCORR < in_ or du > DU_MAX or b["ij"] > in_:
            raise ValueError(f'{bid} 干线超出预校核范围')
        b["nc"], b["s"], b["du"], b["upsized"] = n, s, du, up
    # 回路编号
    def feeder(c):
        return dict(name="%s %s" % (c, boxes[c]["name"]), n=1, kw=boxes[c]["pe"], ph=3, g=None, in_=boxes[c]["in_"], s=boxes[c]["s"], nc=boxes[c]["nc"],
                    feeder=c, ib=boxes[c]["ij"], note="", per="", rcd=False, assumed=False, tag="")
    for bid, b in boxes.items():
        if b["kind"] == "MAIN":
            b["circuits"] = [feeder(c) for c in b["children"]]
        elif b["children"]:                                      # 12-16 第三版补：动力箱下面的分箱也要一路出线
            b["circuits"] = b["circuits"] + [feeder(c) for c in b["children"]]
        k, ph = 0, 0
        for c in b["circuits"]:
            c["no0"], c["no1"] = k + 1, k + c["n"]
            k += c["n"]
            if c["ph"] == 3:
                c["phase"] = "L1L2L3"
            elif c["n"] == 1:
                c["phase"] = "L%d" % (ph % 3 + 1)
                ph += 1
            else:
                c["phase"] = "L1/L2/L3 轮流"
                ph += c["n"]
        b["n_out"] = k
        b["spare"] = 2 if k <= 12 else 3
        for c in b["circuits"]:                                  # 12-17 同事的计量补充：产线、注塑机主机、充磁机出线加导轨电能表
            c["rail"] = is_rail(c)
    # 多重保护：每只箱进线处并一只浪涌保护器，左栏写进线保护（12-15 用户「多重保险」「安全最重要」）；不占回路号、不计负荷
    for bid, b in boxes.items():
        top = b["parent"] == "电房" or bid in WAS_TOP               # 第三版改接到楼层总箱下的，浪涌保护器、进线保护照原来直出电房的给
        colbox = b["key"] == "26栋1F" and b["parent"] in ("26-1AP1", "26-1AP2")
        b["circuits"].insert(0, dict(
            name="浪涌保护器 SPD（T2，%s）" % ("In 20 kA，Imax 40 kA，Up ≤ 2.5 kV" if top else "In 10 kA，Imax 20 kA，Up ≤ 2.0 kV"),
            n=1, kw=None, ph=3, g=None, in_=0, s=0, prot="spd", brk_txt="SPD 专用后备保护器", cab_txt="BVR-%d，接 PE 排，线长 ≤ 0.5 m" % (16 if top else 10),
            phase="L1L2L3+N", note="进线端并联，带失效指示", per="", rcd=False, ib=0.0, assumed=False, tag=""))
        if b["parent"] == "电房":
            b["prot"] = ["保护：电子脱扣三段（长延时、短延时、瞬时）", "分励脱扣，火灾时联动切断", "电气火灾监控：剩余电流 300 mA 报警 + 测温"]
        elif top:
            b["prot"] = ["保护：电子脱扣三段（长延时、短延时、瞬时）", "电气火灾监控：剩余电流 300 mA 报警 + 测温"]
        elif colbox:
            b["prot"] = ["保护：进线带隔离、可上锁", "剩余电流只监测报警，不跳闸", "每台机另设就地隔离开关"]
        else:
            b["prot"] = ["保护：进线带隔离、可上锁", "剩余电流 300 mA、延时 0.3 s（S 型）"]
    # 安装数据（12-16）：安装方式、参考尺寸（宽 × 高 × 深 mm）、防护等级、电表；都是建议值，以箱厂深化图为准
    for bid, b in boxes.items():
        ways = (len(b["children"]) if b["kind"] == "MAIN" else b["n_out"]) + b.get("spare", 2)
        colbox = b["key"] == "26栋1F" and b["parent"] in ("26-1AP1", "26-1AP2")
        if (b["kind"] == "MAIN" and b["in_"] >= 160) or b["in_"] >= 400 or ways > 30:       # 12-16 第三版：28栋一层总柜只有 125 A，挂墙就够
            b["mount"], b["size"] = "落地，槽钢基础高 100", "800 × 2200 × 600"
        elif ways > 18 or b["in_"] >= 250:
            b["mount"], b["size"] = "落地，槽钢基础高 100", "800 × 1800 × 400"
        elif ways > 10:
            b["mount"], b["size"] = "挂墙 / 柱，底边距地 1.3 m", "800 × 1000 × 250"
        else:
            b["mount"], b["size"] = "挂墙 / 柱，底边距地 1.5 m", "600 × 800 × 200"
        b["ip"] = "IP65（室外型）" if b["floor"] == "楼顶" else ("IP54" if b["key"] in ("26栋1F", "28栋1F") else "IP44")
        # 12-17 同事的计量补充：每只箱进线一只多功能电表（柱边箱除外），产线、注塑机主机、充磁机出线另加导轨表（措辞照同事的安装表）
        rails = "、".join(no_txt(c) for c in b["circuits"] if c.get("rail"))
        if colbox:
            b["meter"] = "进线不设表；%s 主机回路加导轨表" % rails if rails else "进线不设表"
        elif bid in ("26-1AP1", "26-1AP2"):                      # 注塑动力总柜：下面是柱边箱
            b["meter"] = "进线设多功能电表（带通讯）；主机表在柱边箱"
        else:
            b["meter"] = "进线设多功能电表（带通讯）；" + ("%s 加导轨表" % rails if rails else "出线不分表")
        b["ways"] = ways

    # 楼栋合计
    tot = OrderedDict()
    for bld in ("26栋", "28栋"):
        top = [b for b in boxes.values() if b["bld"] == bld and b["parent"] == "电房"]
        pe, pj, qj = (sum(b[k] for b in top) for k in ("pe", "pj", "qj"))
        ks, pfc = PV["KSUM"][0], PV["PFC"][0]
        tot[bld] = dict(pe=pe, pj=pj, qj=qj, ks=ks, pfc=pfc, pj2=pj * ks, s2=pj * ks / pfc, i2=pj * ks / pfc / (math.sqrt(3) * U3), n_out=len(top),
                        cos=pj / math.hypot(pj, qj))
    return dict(boxes=boxes, floors=floors, assume=assume, warn=warn, tot=tot, GP=GP, PV=PV, PL=PL, M=M, FU=FU, W=W, moved=moved, lights=lights, socks=socks, cz26=cz26)


_D = None


def get_design():
    global _D
    if _D is None:
        # 先由初排回路得到桥架宽度、各管线标高，再协调灯位并重算实际回路。
        import make_mep_coord as mc
        services = mc.collect(power=design())
        mc.analyse(services)
        _D = design(services)
    return _D


def no_txt(c):
    if c.get("prot"):
        return "SPD"
    return "W%d" % c["no0"] if c["n"] == 1 else "W%d～W%d" % (c["no0"], c["no1"])


def poles(c):
    return c.get("poles") or ("3P" if c["ph"] == 3 else "2P")


def c_breaker(c):
    if c.get("brk_txt"):
        return c["brk_txt"]
    return breaker_txt(c["in_"], poles(c), c.get("rcd"), feeder=bool(c.get("feeder")), ma=c.get("rcd_ma") or 30)


def c_cable(c):
    if c.get("cab_txt"):
        return c["cab_txt"]
    return cable_txt(c.get("nc", 1), c["s"], "1p" if c["ph"] == 1 else "t")


def short_name(nm):
    """去掉名字末尾的括号说明，图例里用"""
    import re
    return re.sub(r"（[^（）]*）$", "", nm)


def wrap_tok(s, h, maxw, tw):
    """按宽度折行：数字、字母、符号连成的一段不拆开，行首不放标点"""
    import re
    out, cur = [], ""
    for t in re.findall(r"[A-Za-z0-9./×+\-%≈≤≥～–·]+|.", s):
        if cur and tw(cur + t, h) > maxw and t not in "，。；、）》：」 %":
            out.append(cur.rstrip())
            cur = "" if t == " " else t
        else:
            cur += t
    if cur.strip():
        out.append(cur.rstrip())
    return out


def parent_txt(b):
    return "引自本栋 1F 电房低压柜" if b["parent"] == "电房" else "引自 %s" % b["parent"]


def check():
    import elec_points as EP_
    D = get_design()
    boxes = D["boxes"]
    for bid, b in boxes.items():
        say("\n== %s  %s  [%s ← %s]  Pe=%.1f  Pjs=%.1f  cos=%.2f  Ijs=%.0fA  In=%d  %s  L≈%dm  ΔU=%.2f%%%s" % (
            bid, b["name"], b["key"], b["parent"], b["pe"], b["pj"], b["cos"], b["ij"], b["in_"], cable_txt(b["nc"], b["s"]), b["len"], b["du"],
            "  (放大%d档)" % b["upsized"] if b["upsized"] else ""))
        for c in b["circuits"]:
            if c.get("feeder"):
                say("   %-9s %-44s Pe=%6.1f  %s  %s" % (no_txt(c), c["name"], c["kw"], c_breaker(c), c_cable(c)))
            elif c.get("kw") is None:
                say("   %-9s %-44s 预留      %s  %s  %s  %s" % (no_txt(c), c["name"], c_breaker(c), c_cable(c), c["phase"], c["note"]))
            else:
                say("   %-9s %-44s %5.2fkW×%d Ib=%5.1f %s  %s  %s  %s %s" % (no_txt(c), c["name"], c["kw"], c["n"], c["ib"],
                    c_breaker(c), c_cable(c), c["phase"], c.get("per", ""), c["note"]))
    say("\n---- 各层合计（按箱加）")
    for key in ORDER + ["26栋楼顶"]:
        bs = [b for b in boxes.values() if b["key"] == key and b["kind"] != "MAIN"]
        say("  %s：%d 只箱，装机 %.0f kW，计算有功 %.0f kW" % (key, len(bs), sum(b["pe"] for b in bs), sum(b["pj"] for b in bs)))
    for bld, t in D["tot"].items():
        say("  %s 电房出线 %d 路：装机 %.0f kW，ΣPjs %.0f kW，×%.1f = %.0f kW，补偿到 %.2f 后 %.0f kVA，%.0f A" % (bld, t["n_out"], t["pe"], t["pj"], t["ks"], t["pj2"], t["pfc"], t["s2"], t["i2"]))
    MT = meter_design(D)
    say("\n---- 计量（同事方案）：箱进线多功能表 %d 只，导轨表 %d 只（在 %d 只箱里），低压柜总表 %d 只，水表 %d 块" % (
        MT["n_box"], MT["n_rail"], len(MT["rail_boxes"]), MT["n_main"], len(MT["water"])))
    for e in MT["elec"]:
        say("  %-16s %s%-3s %-4s %-22s %-18s %s-%d" % (e["id"], e["bld"], e["floor"], e["kind"], e["obj"][:22], e["ct"], e["bus"], e["addr"]))
    for m in MT["water"]:
        say("  %-13s %s%-3s %-8s DN%-3d q=%.2f  %s" % (m["id"], m["bld"], m["floor"], m["riser"] or "入户", m["dn"], m["q"], "、".join(p["name"] for p in m["pts"])))
    for b_ in MT["buses"]:
        say("  总线 %s %s：%d 只表，%d 只箱，≈%d m  %s" % (b_["id"], b_["name"], b_["n"], len(b_["boxes"]), b_["len"], b_["cable"]))
    for k_, st in MT["stat"].items():
        say("  %s：%s；%s" % ((k_,) + stat_txt(k_, st)))
    say("\n---- 挪了位置的配电箱 %d 只" % len(D["moved"]))
    for bid, old, new, why in D["moved"]:
        say("  %s：(%.2f, %.2f) → (%.2f, %.2f)  %s" % (bid, old[0], old[1], new[0], new[1], why))
    say("\n---- 照明回路")
    for key, LD in D["lights"].items():
        cs = LD["circuits"]
        say("  %s：%d 盏（其中补 %d）%.1f kW，%d 路接 %s，开关 %d 处；最长 %.0f m，最大压降 %.2f%%，4 平方毫米的 %d 路%s" % (
            key, len(LD["lamps"]), LD.get("n_add", 0), LD["kw"], len(cs), "、".join(LD["boxes"]), len(LD["switches"]), max(c["len"] for c in cs), max(c["du"] for c in cs), sum(1 for c in cs if c["s"] > 2.5),
            "；补灯：" + "；".join(LD["flags"]) if LD["flags"] else ""))
    say("\n---- 照度估算（利用系数法；灯具效能 %g lm/W）" % EP_.LAMP_EFF)
    for key, LD in D["lights"].items():
        for q in LD.get("lux") or []:
            say("  %s %-22s %-14s %6.1f ㎡ RI %.2f U %.2f K %.1f  原 %3d 盏 %4d lx / 标准 %3d  补 %2d → %4d lx  %.1f W/㎡%s" % (
                key, q["room"][:22], q["kind"][:14], q["area"], q["ri"], q["u"], q["k"], q["n0"], q["e0"], q["e_std"], q["n_add"], q["e1"], q["lpd"],
                "（限值 %g）" % q["lpd_lim"] if q.get("lpd_lim") else ""))
    say("\n---- 插座回路")
    for key, SD in D["socks"].items():
        cs = SD["circuits"]
        say("  %s：%d 个 %s，%d 路接 %s；挪位 %d、取消 %d；%s" % (key, len(SD["sockets"]), SD["n_by"], len(cs), "、".join(SD["boxes"]), SD["moved"] + SD.get("far", 0), SD.get("cancel", 0),
            ("最长 %.0f m，4 / 6 平方毫米的 %d 路；" % (max(c["len"] for c in cs), sum(1 for c in cs if c["s"] > 2.5)) if cs else "") + "；".join(SD["flags"])))
    say("\n---- 假设")
    for t in D["assume"]:
        say("  ·", t)
    say("---- 要核")
    for t in D["warn"]:
        say("  ·", t)


# ============================================================================================ 配电平面图（make_fitout_set 子进程里调：RT_FS_EXT）
PLAN_LAYERS = [["电-配电箱", 1, "Continuous", 35], ["电-干线", 1, "DASHED", 30], ["电-桥架", 1, "Continuous", 25], ["电-标注", 1, "Continuous", 13], ["电-设备回路", 5, "Continuous", 13],
               ["电-范围", 8, "Continuous", 9]]
PLAN_KEEP = ["稔田-产线台", "稔田-设备", "稔田-货架", "稔田-行车", "稔田-洁净区"]
ZONE_STYLE = [("ANSI31", 90, 3, 0), ("ANSI31", 90, 5, 90), ("ANSI31", 90, 30, 45), ("ANSI31", 90, 6, 135), ("ANSI37", 90, 4, 0), ("ANSI31", 140, 94, 0)]
PLAN_NO0 = 6                   # 配电平面图的起始图号（前面：目录、说明、一览表、产线负荷表、两张干线图）
RISE = {"26栋": (18.8, 0.75), "28栋": (18.4, 0.75)}          # 楼上竖向干线引上点（匠芯 11-30 图「原楼层有进线」一带；示意，待现场核实）
from service_levels import CABLE_OD, TRAY_SIZES, TRAY_SUPPORT, TRAY_UNDER, tray_bottom, tray_note
TRUNK_X = {"26栋1F": 24.85, "26栋2F": 7.75, "26栋3F": 13.00, "28栋1F": 11.7, "28栋2F": 19.5, "28栋3F": 6.9}


def feeder_path(b, boxes):
    """电施、干线长度和管综统一取箱位到上级电源的折线，竖井内连接另计。"""
    key, bid = b["key"], b["id"]
    x, y = b["pos"]
    top = b["parent"] == "电房"
    if key not in TRUNK_X:
        return []
    first = key.endswith("1F")
    p0 = (SRC_POS if first else RISE)[key[:3]] if top else boxes[b["parent"]]["pos"]
    a, c = p0
    if top and not first:
        if math.hypot(x-a, y-c) < 2.6:
            return []
        steps = [(a, y)]
    elif bid in ("28-2AP3", "28-2AP4"):
        steps = [(19.5, c), (19.5, 11.90), (25.5, 11.90), (25.5, y)]
    elif bid in ("26-1AP4", "26-1AP5"):
        steps = [(10.15, c), (10.15, y)]
    elif bid in ("26-1AP11", "26-1AP12", "26-1AP13", "26-1AP14"):
        steps = [(a, 4.6), (16.65, 4.6), (16.65, y)]
    elif bid in ("26-1AP21", "26-1AP22", "26-1AP23", "26-1AP24"):
        steps = [(a, 4.6), (10.15, 4.6), (10.15, y)]
    elif (abs(y-c) < 2.5 or (abs(x-a) < .60 and bid != "28-2AP2") or
          (first and not top and boxes[b["parent"]]["parent"] != "电房")):
        steps = [(x, c)]
    else:
        tx = TRUNK_X[key]
        offset = {"26-2AP4": 1.35, "26-2AP1": .65,
                  "26-2AP2": .80, "26-2AP3": -.85, "26-2AL2": .75,
                  "26-3AP1": -1.2, "28-2AP1": -.9}
        via = round(y + offset.get(bid, 0), 3)
        steps = [(tx, c), (tx, via), (x, via)]
    path = [p0]
    for p in steps + [(x, y)]:
        if math.dist(path[-1], p) > 1.e-6:
            path.append(p)
    return path if len(path) > 1 else []


def tray_sections(key, boxes):
    """按线网交点拆分共架段。以各段实际承载的干线截面积选槽宽、槽高。"""
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    routes = ((b, feeder_path(b, boxes)) for b in boxes.values() if b["key"] == key)
    lines = [(b, LineString(p)) for b, p in routes if len(p) > 1]
    if not lines:
        return
    net = unary_union([ln for b, ln in lines])
    for part in getattr(net, "geoms", [net]):
        for a, b in zip(part.coords, list(part.coords)[1:]):
            line = LineString([a, b])
            if line.length < .001:
                continue
            mid = line.interpolate(.5, normalized=True)
            used = [box for box, ln in lines if ln.distance(mid) < 1e-6]
            area = sum(c["nc"] * math.pi * (CABLE_OD[c["s"]]/2)**2 for c in used)
            # 面积占用和单层平铺宽度同时满足，边缘各留 20 mm。禁止拿成组系数校核多层堆叠。
            flat = sum(c["nc"]*CABLE_OD[c["s"]] for c in used)
            if sum(c["nc"] for c in used) > 9:
                raise ValueError(f"{key} {a}至{b} 需分架并复核成组系数")
            size = next((t for t in TRAY_SIZES if t[0] >= flat+40 and .4*t[0]*t[1] >= area and
                         t[1] > max(CABLE_OD[c["s"]] for c in used)), None)
            if not size:
                raise ValueError(f"{key} {a}至{b} 需分架敷设")
            yield a, b, size, used, area, tray_bottom(key, [a, b])



def plan_draw(sh, msp, key, fd, ctx):
    D = get_design()
    M, TA, sbox, unary_union = ctx["M"], ctx["TA"], ctx["sbox"], ctx["unary_union"]
    hatch = ctx["hatch"]
    bld, fl = key[:3], key[3:]
    mine = [b for b in D["boxes"].values() if b["key"] == key]
    Wd = fd["shell"]["W"]
    rooms = {r["name"]: r for r in fd["rooms"]}
    rows, zi = [], 0
    final = ctx["final"]
    # 供电范围
    for b in mine:
        b["_sym"] = ("box", "电-配电箱")
        if b["kind"] != "AP" or not (b["rooms"] or b["rects"]):
            continue
        ps = [sbox(*q) for q in b["rects"]]
        for nm in b["rooms"]:
            if nm in rooms:
                ps += [sbox(*q) for q in rooms[nm]["rects"]]
        if not ps:
            continue
        poly = unary_union(ps).intersection(ctx["inner"]).difference(ctx["core"])
        if b["rects"]:                                           # 画了矩形范围的箱：别的箱按房间占的地方让开
            for o in mine:
                if o is b or not o["rooms"]:
                    continue
                qs = [sbox(*q) for nm in o["rooms"] if nm in rooms and rooms[nm].get("walled") for q in rooms[nm]["rects"]]
                if qs:
                    poly = poly.difference(unary_union(qs))
        poly = poly.difference(final.buffer(0.02)).buffer(-0.06).buffer(0.06)
        pat, scl, col, ang = ZONE_STYLE[zi % len(ZONE_STYLE)]
        zi += 1
        hatch(sh, msp, poly, "电-范围", pat, scl, col, ang)
        b["_sym"] = ("hatch", "电-范围", pat, scl, col, ang)

    def P(p):
        return sh.P(p[0], p[1])

    # 干线走向（示意）：先沿走廊 / 主通道 / 柱列的主干桥架走，再分支到各箱
    src = SRC_POS[bld]
    placed = []
    for a, c, (width, height), _, _, bot in tray_sections(key, D["boxes"]):
        # 真实分支端点、宽度和中心线。不要把同轴但中间断开的两段连成假桥架。
        msp.add_lwpolyline([P(a), P(c)], dxfattribs=dict(layer="电-干线"))
        dx, dy = c[0]-a[0], c[1]-a[1]
        length = math.dist(a, c)
        nx, ny = -dy/length, dx/length
        for r in (-width/2000, width/2000):
            msp.add_lwpolyline([P((x+nx*r, y+ny*r)) for x,y in (a,c)], dxfattribs=dict(layer="电-桥架"))
        mid = ((a[0]+c[0])/2, (a[1]+c[1])/2)
        if length >= 5.5 and all(math.dist(mid, q) >= 7.5 for q in placed):
            placed.append(mid)
            ew = abs(dx) > abs(dy)
            pos = P((mid[0], mid[1]+.4) if ew else (mid[0]+.4, mid[1]))
            sh.text("桥架 %d×%d 底H%d" % (width, height, bot), *pos, 230, "电-标注", rot=90 if ew else 0)
    # 电房引出点
    if fl == "1F":
        c = P(src)
        msp.add_circle(c, 260, dxfattribs=dict(layer="电-配电箱"))
        sh.text("电房低压柜（现有）", c[0] + 500, c[1] - 700, 340, "电-标注", align=TA.MIDDLE_LEFT)
    rise_drawn = False
    if fl != "1F" and not any(math.hypot(b["pos"][0] - RISE[bld][0], b["pos"][1] - RISE[bld][1]) < 1.3 for b in mine):
        c = P(RISE[bld])
        msp.add_circle(c, 260, dxfattribs=dict(layer="电-配电箱"))
        msp.add_lwpolyline([(c[0] - 260, c[1]), (c[0] + 260, c[1])], dxfattribs=dict(layer="电-配电箱"))
        msp.add_lwpolyline([(c[0], c[1] - 260), (c[0], c[1] + 260)], dxfattribs=dict(layer="电-配电箱"))
        sh.text("竖向干线引上点（待现场核实）", c[0] - 500, c[1] - 650, 320, "电-标注", align=TA.MIDDLE_RIGHT)
        rise_drawn = True
    occ = []                                                     # 图上已经占了的地方（设备、配电箱符号、已写的箱号）：箱号避开
    for o in fd["objs"]:
        ox, oy, ow, oh = sh.srect(o["rect"])
        occ.append((ox - ow / 2.0, oy - oh / 2.0, ox + ow / 2.0, oy + oh / 2.0))
    for b in mine:
        c = P(b["pos"])
        occ.append((c[0] - 520, c[1] - 300, c[0] + 520, c[1] + 300))
    # 配电箱符号和编号
    for b in mine:
        bx, by = b["pos"]
        near = any(o is not b and abs(o["pos"][1] - by) < 0.4 and abs(o["pos"][0] - bx) < 2.0 for o in mine)
        q = [bx - 0.28, by - 0.5, bx + 0.28, by + 0.5]
        pts = sh.rect_pts(q)
        msp.add_lwpolyline(pts, close=True, dxfattribs=dict(layer="电-配电箱"))
        h = msp.add_hatch(color=1, dxfattribs=dict(layer="电-配电箱"))
        h.set_solid_fill(color=1)
        h.paths.add_polyline_path([pts[0], pts[1], pts[2]], is_closed=True)
        cx, cy = P((bx, by))
        hh = 380
        wt = sum(hh * (1.12 if ord(ch) > 0x7F else 0.62) for ch in b["id"])
        cand = {"L": ((cx - 800, cy), TA.MIDDLE_RIGHT, (cx - 800 - wt, cy - hh / 2.0, cx - 800, cy + hh / 2.0)),
                "D": ((cx, cy - 720), TA.MIDDLE_CENTER, (cx - wt / 2.0, cy - 720 - hh / 2.0, cx + wt / 2.0, cy - 720 + hh / 2.0)),
                "U": ((cx, cy + 720), TA.MIDDLE_CENTER, (cx - wt / 2.0, cy + 720 - hh / 2.0, cx + wt / 2.0, cy + 720 + hh / 2.0)),
                "R": ((cx + 1150, cy), TA.MIDDLE_LEFT, (cx + 1150, cy - hh / 2.0, cx + 1150 + wt, cy + hh / 2.0))}
        if by < 6.0 or near:                                     # 南墙边、南头隔墙边一排，或沿同一面墙挨着的几只：编号写在箱的北侧（图上左边）
            order = "LUD" + ("R" if by > 1.6 else "")
        elif bx > Wd * 0.6:
            order = "DULR"
        else:
            order = "UDLR"
        own_bb = (cx - 520, cy - 300, cx + 520, cy + 300)
        pick = order[0]
        for k_ in order:
            bb = cand[k_][2]
            if not any(q is not None and q != own_bb and bb[0] < q[2] + 40 and q[0] - 40 < bb[2] and bb[1] < q[3] + 40 and q[1] - 40 < bb[3] for q in occ):
                pick = k_
                break
        sh.text(b["id"], cand[pick][0][0], cand[pick][0][1], hh, "电-标注", align=cand[pick][1])
        occ.append(cand[pick][2])
        if b["parent"] == "电房" and fl != "1F":                   # 引上标记
            msp.add_circle((cx + 750, cy), 180, dxfattribs=dict(layer="电-配电箱"))
            msp.add_lwpolyline([(cx + 750, cy - 180), (cx + 750, cy + 180)], dxfattribs=dict(layer="电-配电箱"))
    # 设备上的回路号
    n_lab = 0
    for o in D["floors"][key]["objs"]:
        b = D["boxes"][o["box"]]
        if o.get("tag"):
            c = next((c for c in b["circuits"] if c.get("tag") == o["tag"]), None)
            if not c:
                continue
            cx, cy, w, h = sh.srect(o["rect"])
            M.fit_label(sh, ["%s  %g kW" % (o["tag"], o["kw"]), "%s-W%d" % (b["id"], c["no0"])], cx, cy, w, h, "电-设备回路", 340, hmin=120)
        else:                                                    # 12-16 没有单独编号的设备：标名称和它所在的那组回路
            c = next((c for c in b["circuits"] if c["name"] == o["name"] and c.get("kw") is not None), None)
            if not c:
                continue
            cx, cy, w, h = sh.srect(o["rect"])
            M.fit_label(sh, [o["name"], "%s-%s" % (b["id"][3:], no_txt(c))], cx, cy, w, h, "电-设备回路", 260, hmin=110)
        n_lab += 1
    # 左上角：本层配电箱表
    for b in mine:
        rows.append((b["_sym"], "%s %s：Pe %.0f kW，Ijs %.0f A，%dA，%s" % (b["id"], short_name(b["name"]), b["pe"], b["ij"], b["in_"], cable_txt(b["nc"], b["s"]).replace("WDZ-YJY-", ""))))
    if key == "26栋3F":
        r = D["boxes"]["26-RAP1"]
        rows.append((("box", "电-配电箱"), "屋面 %s %s：Pe %.0f kW，%dA，%s" % (r["id"], short_name(r["name"]), r["pe"], r["in_"], cable_txt(r["nc"], r["s"]).replace("WDZ-YJY-", ""))))
    rows.append((("line", "电-桥架"), tray_note(key)+"，双线为桥架外边，圆圈箱由 1F 电房引上"))
    if rise_drawn:
        rows.append((("circle", "电-配电箱"), "竖向干线引上点（位置待现场核实）"))
    rows.append((None, "每行：箱号 用途：装机，计算电流，进线开关，进线电缆（WDZ-YJY）"))
    notes = ["红色方块 = 配电箱（位置示意，现场定位），编号同配电干线系统图、配电箱系统图；斜线填充 = 各动力箱的供电范围，按现行房间分区划；红色双线 = 主干桥架（沿走廊、主通道或柱列），红色虚线 = 到各箱的支线，都是走向示意，桥架路由由施工单位深化。",
             "设备框里蓝字 = 设备名称（或编号、功率）和所接的回路（配电箱编号-回路号，同一种设备几台合用一组回路号的写成 W3～W8）；空调室外机、新风机、排风机的位置见暖施平面图。照明、插座、空调末端的平面走线本套没有，由电气设计出图。"]
    own = []
    if fl != "1F":
        own.append("竖向干线从 1F 电房正上方一带引上（匠芯 11-30 图上「原楼层有进线」的位置）；26栋三层、28栋二层这个位置现在是老化房，楼层总箱、照明箱和空调箱沿南墙往西挪到老化房外，"
                   "不放在老化房里，干线也不穿老化房；引上点本身如果落在老化房内，要改到老化房西墙外。竖向通道（电井 / 楼板孔）和窗下墙够不够装箱须现场核实。")
    return notes + own, rows, dict(箱=len(mine), 设备回路标注=n_lab)


LIGHT_NO0 = PLAN_NO0 + 6        # 照明平面图 12～17
SOCK_NO0 = PLAN_NO0 + 12        # 插座平面图 18～23
N_PLANSETS = 3                  # 配电平面、照明平面、插座平面，各 6 张；后面才是配电箱系统图
LIGHT_LAYERS = [["电-配电箱", 1, "Continuous", 35], ["电-补灯", 1, "Continuous", 25], ["电-灯具", 7, "Continuous", 18], ["电-照明线", 7, "DASHED", 13], ["电-开关", 1, "Continuous", 25],
                ["电-标注", 1, "Continuous", 13], ["电-回路号", 5, "Continuous", 13]]
LIGHT_KEEP = ["稔田-洁净区"]
SOCK_LAYERS = [["电-配电箱", 1, "Continuous", 35], ["电-插座", 7, "Continuous", 18], ["电-插座线", 7, "DASHED", 13], ["电-空调插座", 6, "Continuous", 18],
               ["电-标注", 1, "Continuous", 13], ["电-回路号", 5, "Continuous", 13], ["电-待定", 1, "Continuous", 25], ["电-预留电源", 3, "Continuous", 25]]
SOCK_KEEP = ["稔田-产线台", "稔田-设备", "稔田-货架", "稔田-洁净区"]
CIR_COLORS = [1, 5, 3, 6, 30, 4, 140, 210, 94, 34]


def _pt_common(sh, msp, D, TA, X, tag):
    """照明平面、插座平面共用：回路号怎么写、箱怎么画。X = D["lights"][key] 或 D["socks"][key]；tag = "light" / "sock" """
    bs = [D["boxes"][i] for i in X["boxes"]]
    cir = dict((c[tag], (bb, c)) for bb in bs for c in bb["circuits"] if c.get(tag))

    def P(p):
        return sh.P(p[0], p[1])

    def short(bb):
        return bb["id"].split("-")[1][1:]

    def wno(n):
        if n not in cir:
            return "?"
        return (short(cir[n][0]) + "·" if len(bs) > 1 else "") + no_txt(cir[n][1])

    used = {}

    def home(c, first, unit):
        """进线端：朝自己的箱画一小段带箭头的线，写回路号和数量"""
        col = CIR_COLORS[(c["no"] - 1) % len(CIR_COLORS)]
        p0, pb = P(first), P(D["boxes"][c["box"]]["pos"])
        d = math.hypot(pb[0] - p0[0], pb[1] - p0[1]) or 1.0
        ux, uy = (pb[0] - p0[0]) / d, (pb[1] - p0[1]) / d
        kk = used.get((round(p0[0] / 1500.0), round(p0[1] / 1500.0)), 0)
        used[(round(p0[0] / 1500.0), round(p0[1] / 1500.0))] = kk + 1
        p1 = (p0[0] + ux * (800 + 520 * kk), p0[1] + uy * (800 + 520 * kk))
        lay = "电-照明线" if tag == "light" else "电-插座线"
        msp.add_lwpolyline([(p0[0] + ux * 160, p0[1] + uy * 160), p1], dxfattribs=dict(layer=lay, color=col))
        for sg in (1, -1):
            msp.add_lwpolyline([p1, (p1[0] - ux * 200 - sg * uy * 90, p1[1] - uy * 200 + sg * ux * 90)], dxfattribs=dict(layer=lay, color=col))
        sh.text("%s·%d %s" % (wno(c["no"]), c["n"], unit), p1[0] + ux * 120 + (260 if ux >= 0 else -260), p1[1] + uy * 120 + (180 if uy >= 0 else -180), 270, "电-回路号",
                align=TA.MIDDLE_LEFT if ux >= 0 else TA.MIDDLE_RIGHT)

    def draw_boxes():
        for bb in bs:
            bx, by = bb["pos"]
            pts = sh.rect_pts([bx - 0.28, by - 0.5, bx + 0.28, by + 0.5])
            msp.add_lwpolyline(pts, close=True, dxfattribs=dict(layer="电-配电箱"))
            h = msp.add_hatch(color=1, dxfattribs=dict(layer="电-配电箱"))
            h.set_solid_fill(color=1)
            h.paths.add_polyline_path([pts[0], pts[1], pts[2]], is_closed=True)
            cb = P(bb["pos"])
            sh.text(bb["id"], cb[0] - 800, cb[1], 360, "电-标注", align=TA.MIDDLE_RIGHT)

    def group_rows(rows, unit, maxrows):
        grp = OrderedDict()
        for c in X["circuits"]:
            grp.setdefault(c["label"].split(" 第 ")[0] if not c.get("shared") else c["label"], []).append(c)
        for nm, cs in grp.items():
            if len(rows) >= maxrows - 1:
                rows.append((None, "其余回路见配电箱系统图和《配电箱及回路表》"))
                break
            ws = [wno(c["no"]) for c in cs]
            if len(nm) > 22 and "、" in nm:                       # 几间小房间合一路的：图例里只写前两间
                nm = "、".join(nm.split("、")[:2]) + " 等 %d 间" % len(nm.split("、"))
            t = "%s %s：%d %s" % (ws[0] if len(ws) == 1 else "%s～%s" % (ws[0], ws[-1].split("·")[-1]), nm, sum(c["n"] for c in cs), unit)
            if len(cs) > 1:
                t += "，分 %d 路（%s）" % (len(cs), "、".join("%d" % c["n"] for c in cs))
            big = [c for c in cs if c["s"] > 2.5]
            if big:
                t += "，%s 用 %s 平方毫米" % ("、".join(wno(c["no"]).split("·")[-1] for c in big), " / ".join(sorted(set("%g" % c["s"] for c in big))))
            rows.append((None, t))
    return bs, P, wno, home, draw_boxes, group_rows


def plan_light(sh, msp, key, fd, ctx):
    """照明平面图：灯位（匠芯）、逐灯分的回路、开关位置"""
    import elec_points as EP
    D = get_design()
    TA = ctx["TA"]
    LD = D["lights"][key]
    bs, P, wno, home, draw_boxes, group_rows = _pt_common(sh, msp, D, TA, LD, "light")
    for c in LD["circuits"]:
        col = CIR_COLORS[(c["no"] - 1) % len(CIR_COLORS)]
        for l in c["lamps"]:
            q = [l["x"] - l["w"] / 2.0, l["y"] - l["h"] / 2.0, l["x"] + l["w"] / 2.0, l["y"] + l["h"] / 2.0]
            msp.add_lwpolyline(sh.rect_pts(q), close=True, dxfattribs=dict(layer="电-灯具", color=col))
            if l.get("add"):                                     # 按照度估算补的灯：外面再套一圈红框
                msp.add_lwpolyline(sh.rect_pts([q[0] - 0.16, q[1] - 0.16, q[2] + 0.16, q[3] + 0.16]), close=True, dxfattribs=dict(layer="电-补灯"))
        if len(c["lamps"]) > 1:
            msp.add_lwpolyline([P(q_) for q_ in EP.ortho([(l["x"], l["y"]) for l in c["lamps"]])], dxfattribs=dict(layer="电-照明线", color=col))
        home(c, (c["lamps"][0]["x"], c["lamps"][0]["y"]), "盏")
    for sw in LD["switches"]:
        c0 = P(sw["pos"])
        nos = "、".join(wno(n) for n in sw["circuits"])
        if sw["kind"] == "箱":
            q = [sw["pos"][0] - 0.22, sw["pos"][1] - 0.32, sw["pos"][0] + 0.22, sw["pos"][1] + 0.32]
            pts = sh.rect_pts(q)
            msp.add_lwpolyline(pts, close=True, dxfattribs=dict(layer="电-开关"))
            msp.add_lwpolyline([pts[0], pts[2]], dxfattribs=dict(layer="电-开关"))
            sh.text("照明开关箱 %d 路（%s）" % (sw["gang"], nos), c0[0] - 420, c0[1] + 420, 250, "电-标注", align=TA.MIDDLE_RIGHT)
        else:
            msp.add_circle(c0, 110, dxfattribs=dict(layer="电-开关"))
            for k in range(sw["gang"]):
                msp.add_lwpolyline([(c0[0] + 78, c0[1] + 78), (c0[0] + 300, c0[1] + 300 - k * 90), (c0[0] + 380, c0[1] + 220 - k * 90)], dxfattribs=dict(layer="电-开关"))
            sh.text("%s%s" % ("%d 联 " % sw["gang"] if sw["gang"] > 1 else "", nos), c0[0] - 200, c0[1] - 280, 230, "电-标注", align=TA.MIDDLE_RIGHT)
    draw_boxes()
    n_bar = sum(1 for l in LD["lamps"] if l["typ"] != "板灯")
    n_pan = len(LD["lamps"]) - n_bar
    n_add = LD.get("n_add", 0)
    rows = []
    if n_bar:
        text = "条形平板灯 300×1200（吊顶区嵌装）" if key=="28栋3F" else EP.LAMP_NAME["条灯"]
        rows.append((("box", "电-灯具", 5.0, 1.0), "%s %d 盏" % (text, n_bar)))
    if n_pan:
        rows.append((("box", "电-灯具", 2.4, 2.4), "%s %d 盏" % (EP.LAMP_NAME["板灯"], n_pan)))
    if n_add:
        rows.append((("box", "电-补灯", 5.6, 2.0), "红框 = 按照度估算补的灯 %d 盏（已含在上面的数里，位置是建议位置）" % n_add))
    rows.append((("line", "电-照明线"), "同色虚线 = 同一回路（走线示意）；箭头旁 = 箱·回路号·盏数"))
    rows.append((("circle", "电-开关"), "开关（几联、所控回路）；带斜线的方框 = 照明开关箱（每路一位）"))
    rows.append((("box", "电-配电箱"), "照明插座箱 %s；本层 %d 盏 %.1f kW" % ("、".join("%s %d 路" % (bb["id"], sum(1 for c in LD["circuits"] if c["box"] == bb["id"])) for bb in bs), len(LD["lamps"]), LD["kw"])))
    import ceiling_layout as CL
    rows.insert(0, (None, CL.heights(key)[0]))
    group_rows(rows, "盏", 20 if key.startswith("26") else 11)      # 28栋图上方的总尺寸更靠上，图例每列只放得下 4 行
    notes = ["灯位照匠芯灯具布置图（和 装施 灯具布置图同一套数据，26栋一层用按行车调整过的位置），结合墙柱、风口及天车调整灯位；逐房间按利用系数法估算了照度（见照度估算表），不够的房间补了灯（红框，位置是建议位置）。"
             "应急照明和疏散指示不在本图（见消施）。"
             "每路不超过 1.5 kW、不超过 25 盏（GB/T 50034-2024 第 7.2.2 条：单相分支回路电流不宜大于 16 A，所接 LED 灯具数不宜超过 25 个）；照明和插座分开回路。",
             "回路号是本层照明插座箱（南头 AL1、北头 AL2）的出线回路号（同配电箱系统图），房间归离它近的那只箱，跨度大的车间和公共区按灯的位置分到两只箱。开关 MCB 16 A，导线 WDZ-BYJ-3×2.5 穿 JDG20，沿吊顶内或梁下明敷；"
             "按 2.5 平方毫米算压降超过 2.5% 的回路放大到 4 平方毫米（图例里标了）。",
             "开关位置是按现行门的位置定的建议位置（门边、距地 1.3 m），现场可调。一间房不超过 3 路的用 1～3 联开关；超过 3 路的在门边设照明开关箱；公共区（大厅、通道）的开关设在照明插座箱旁。"
             "几间小房间合用一路的，各间在自己门边设开关。匠芯 11-30 开关连线图上的开关，和本图的房间对得上的（2 m 以内）位置照匠芯的，其余按现行布局的门重新定。"]
    if key in ("26栋3F", "28栋2F"):
        rows.append((None, "十万级组装车间及更衣区用密封嵌入式洁净灯。功率按原灯暂估，选型后复算。"))
    if LD["flags"]:
        notes.append("%s 补灯：" % key + "；".join(LD["flags"]) + "。")
    return notes, rows, dict(灯=len(LD["lamps"]), 回路=len(LD["circuits"]), 开关=len(LD["switches"]))


def plan_socket(sh, msp, key, fd, ctx):
    """插座平面图：匠芯 11-30 插座布置图上的点位（墙面、柱面的按现行墙、柱核对过）、逐个分的回路"""
    import elec_points as EP
    D = get_design()
    TA = ctx["TA"]
    SD = D["socks"][key]
    bs, P, wno, home, draw_boxes, group_rows = _pt_common(sh, msp, D, TA, SD, "sock")

    def sym(q, layer, col=None, small=False):
        c0 = P((q["x"], q["y"]))
        at = dict(layer=layer)
        if col:
            at["color"] = col
        r = 100 if small else 210
        msp.add_circle(c0, r, dxfattribs=at)
        if small:
            msp.add_lwpolyline([(c0[0] - r, c0[1]), (c0[0] + r, c0[1])], dxfattribs=at)
        else:
            sh.text(q["typ"], c0[0], c0[1], 230, layer, align=TA.MIDDLE_CENTER)
        return c0

    for c in SD["circuits"]:
        col = CIR_COLORS[(c["no"] - 1) % len(CIR_COLORS)]
        for q in c["socks"]:
            sym(q, "电-插座", col, small=(c["kind"] == "F"))
        if len(c["socks"]) > 1:
            msp.add_lwpolyline([P(q_) for q_ in EP.ortho([(q["x"], q["y"]) for q in c["socks"]])], dxfattribs=dict(layer="电-插座线", color=col))
        home(c, (c["socks"][0]["x"], c["socks"][0]["y"]), "个")
    for q in SD["ksocks"]:
        sym(q, "电-空调插座")
    n_lost = 0
    for q in SD["sockets"]:
        if q["st"].startswith("原处已无墙"):                    # 原处已经没有墙：挪到最近的墙 / 柱上，套红圈，画一根从原位置过来的线
            c0, c1 = P((q["x0"], q["y0"])), P((q["x"], q["y"]))
            msp.add_circle(c1, 360, dxfattribs=dict(layer="电-待定"))
            msp.add_lwpolyline([c0, c1], dxfattribs=dict(layer="电-待定"))
            for sg in (1, -1):
                msp.add_lwpolyline([(c0[0] - 130, c0[1] - sg * 130), (c0[0] + 130, c0[1] + sg * 130)], dxfattribs=dict(layer="电-待定"))
        elif q["st"].startswith("取消"):                          # 取消的：在原位置打叉
            c0 = P((q["x0"], q["y0"]))
            for sg in (1, -1):
                msp.add_lwpolyline([(c0[0] - 220, c0[1] - sg * 220), (c0[0] + 220, c0[1] + sg * 220)], dxfattribs=dict(layer="电-待定"))
            sh.text("取消", c0[0] + 300, c0[1], 220, "电-待定", align=TA.MIDDLE_LEFT)
            n_lost += 1
    res = EP.jx_reserved(key)                                    # 匠芯插座图上的「预留电源」点：设备用的电源点，不是插座
    for q in res:
        pts = sh.rect_pts([q["x"] - 0.22, q["y"] - 0.22, q["x"] + 0.22, q["y"] + 0.22])
        msp.add_lwpolyline(pts, close=True, dxfattribs=dict(layer="电-预留电源"))
        msp.add_lwpolyline([pts[0], pts[2]], dxfattribs=dict(layer="电-预留电源"))
        msp.add_lwpolyline([pts[1], pts[3]], dxfattribs=dict(layer="电-预留电源"))
    draw_boxes()
    nb = SD["n_by"]
    rows = []
    for k in ("A", "B", "?"):
        if nb.get(k):
            rows.append((("circle", "电-插座"), "%s = %s，%d 个" % (k, EP.SOCK_NAME[k], nb[k])))
    if nb.get("F"):
        rows.append((("circle", "电-插座"), "小圈 = %s，%d 个：位置跟着家具走" % (EP.SOCK_NAME["F"], nb["F"])))
    if nb.get("K"):
        rows.append((("circle", "电-空调插座"), "K = %s，%d 个：接空调箱的对应回路" % (EP.SOCK_NAME["K"], nb["K"])))
    rows.append((("line", "电-插座线"), "同色虚线 = 同一回路（走线示意）；箭头旁 = 箱·回路号·个数"))
    if SD.get("far") or SD.get("cancel"):
        rows.append((("circle", "电-待定"), "红圈 = 原处已无墙、挪到最近墙 / 柱的 %d 个；红叉 = 取消的 %d 个" % (SD.get("far", 0), SD.get("cancel", 0))))
    if res:
        rows.append((("x", "电-预留电源"), "匠芯图上的「预留电源」点 %d 处：设备电源，回路见配电平面图" % len(res)))
    rows.append((("box", "电-配电箱"), "照明插座箱 %s；本层接了回路的插座 %d 个" % ("、".join("%s %d 路" % (bb["id"], sum(1 for c in SD["circuits"] if c["box"] == bb["id"])) for bb in bs), sum(c["n"] for c in SD["circuits"]))))
    group_rows(rows, "个", 21 if key.startswith("26") else 12)
    notes = ["插座点位照匠芯 11-30 插座布置图（从 PDF 里提取的位置，误差约 ±0.1 m）。墙面、柱面的插座逐个和现行墙、柱核对：离现行墙、柱超过 0.6 m 的挪到最近的墙或柱上；原处已经没有墙的（布局改过）挪到 8 m 内最近的墙、柱上并套红圈，那里 2 m 内已有插座的取消。"
             "安装高度按匠芯图例：A 型距地 0.35 m，B 型 1.1 m，空调插座 2.7 m；洁净区内的插座用带盖密闭型，嵌墙板安装。",
             "回路号是本层照明插座箱（南头 AL1、北头 AL2）的出线回路号（同配电箱系统图）。墙面插座每路不超过 %d 个、办公桌每路不超过 %d 个座位（每座 2 个插座），开关 MCB 16 A 带 30 mA 剩余电流保护，导线 WDZ-BYJ-3×2.5 穿 JDG20；"
             "线路长的按末端 %g A 校核压降，超过 3%% 的放大到 4 或 6 平方毫米（6 平方毫米的穿 JDG25）。每个墙面插座按 %d W 计入负荷（假设）。照明和插座分开回路。" % (EP.SOCK_CAP, EP.SEAT_CAP, EP.SOCK_I, EP.SOCK_W),
             "本图只有匠芯画了的插座。产线工位和线上设备由线边电源箱供电，机台、设备的电源见配电平面图；办公桌上的插座跟着家具走，家具布置变了要跟着调。"]
    if SD["flags"]:
        notes.append("%s 插座要注意的：" % key + "；".join(SD["flags"]) + "。")
    return notes, rows, dict(插座=len(SD["sockets"]), 回路=len(SD["circuits"]), 取消=n_lost)


# ============================================================================================ 系统图册（图纸空间，单位 mm，每张 A3）
def build_sheets(D, plan_recs, path, more=()):
    """more = [(图名, recs)]：配电平面后面的照明平面、插座平面"""
    import ezdxf
    from ezdxf.enums import TextEntityAlignment as TA
    import make_fitout_set as FS
    M = D["M"]
    boxes = D["boxes"]
    wrap = FS.wrap

    def tw(s, h):
        """黑体、宽度因子 0.8 的估算长度。DXF 的字高是大写字母高，一个汉字（含 ×、；、≈ 这些全角符号）实际宽约 1.12 h，半角约 0.6 h
        （和 make_fitout_set.text_w 的口径一致；make_cad_dxf.text_w 按 0.8 h / 0.48 h 估，偏短约三成，放进格子里会压线）"""
        return sum(h * (1.12 if ord(c) > 0x7F else 0.6) for c in s)

    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.header["$INSUNITS"] = 4
    doc.styles.add("RT_HEI", font="simhei.ttf")
    for nm, col, lw in (("稔田-图框", 7, 50), ("稔田-图框细线", 7, 18), ("稔田-说明", 7, 18), ("电-母线", 1, 60), ("电-回路", 7, 25), ("电-开关", 7, 25),
                        ("电-文字", 7, 18), ("电-表格", 8, 13), ("电-箱", 5, 35), ("电-假设", 30, 18), ("电-分层", 8, 13),
                        ("电-计量", 1, 30), ("电-水表", 5, 25), ("电-通讯", 3, 18)):          # 12-16 第三版：计量表、水表、RS485 总线
        doc.layers.add(nm, color=col, lineweight=lw)
    msp = doc.modelspace()
    frames = []

    def T(s, x, y, h, align=TA.BOTTOM_LEFT, lay="电-文字", maxw=None):
        if maxw:
            while tw(s, h) > maxw and h > 1.2:
                h -= 0.05
        if not str(s).strip():                                   # 空格子不留空文字实体（CAD 审查会当成零长度文字报）
            return h
        t = msp.add_text(s, height=h, dxfattribs=dict(layer=lay, style="RT_HEI", width=0.8))
        t.set_placement((x, y), align=align)
        return h

    def L(pts, lay="电-回路", close=False):
        msp.add_lwpolyline(pts, close=close, dxfattribs=dict(layer=lay))

    def R(x0, y0, x1, y1, lay="稔田-图框细线"):
        L([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], lay, True)

    def brk(x, y):
        """断路器符号：叉 + 斜刀，占 x-0.8 … x+4.6；返回线接着画的起点"""
        L([(x - 0.75, y - 0.75), (x + 0.75, y + 0.75)], "电-开关")
        L([(x - 0.75, y + 0.75), (x + 0.75, y - 0.75)], "电-开关")
        L([(x + 0.9, y), (x + 4.3, y + 1.55)], "电-开关")
        return x + 4.6

    def sheet(no, title):
        i = len(frames)
        fx0, fy0 = i * 460.0, 0.0
        fx1, fy1 = fx0 + 420, 297.0
        R(fx0, fy0, fx1, fy1)
        ix0, iy0, ix1, iy1 = fx0 + 25, 5.0, fx1 - 5, fy1 - 5
        R(ix0, iy0, ix1, iy1, "稔田-图框")
        th = 30.0
        ty = iy0 + th
        stamp_w, sign_w = 50.0, 46.0
        mx1 = ix1 - stamp_w - sign_w
        mw = mx1 - ix0
        hr = th / 2
        L([(ix0, ty), (ix1, ty)], "稔田-图框")

        def cell(x, y, w, h, k, v, hv=3.4):
            R(x, y, x + w, y + h)
            T(k, x + 1.5, y + h - 1.2, 2.0, TA.TOP_LEFT, "稔田-说明")
            if v:
                T(v, x + w / 2, y + h * 0.42, hv, TA.MIDDLE_CENTER, "稔田-说明", maxw=w - 3)
        x = ix0
        for k, v, f in (("建设单位", OWNER, 0.30), ("工程名称", PROJECT, 0.32), ("图名", title, 0.38)):
            cell(x, iy0 + hr, mw * f, hr, k, v)
            x += mw * f
        x = ix0
        for k, v, f in (("图号", no, 0.18), ("比例", "—", 0.18), ("日期", DATE, 0.20), ("阶段", "施工图", 0.18), ("专业", "电气", 0.26)):
            cell(x, iy0, mw * f, hr, k, v)
            x += mw * f
        for j, k in enumerate(("设计", "校对", "审核", "审定")):
            y = iy0 + th - (j + 1) * th / 4
            R(mx1, y, mx1 + sign_w, y + th / 4)
            msp.add_line((mx1 + 12, y), (mx1 + 12, y + th / 4), dxfattribs=dict(layer="稔田-图框细线"))
            T(k, mx1 + 6, y + th / 8, 2.2, TA.MIDDLE_CENTER, "稔田-说明")
        R(ix1 - stamp_w, iy0, ix1, ty)
        T("设计单位出图章 / 注册章", ix1 - stamp_w / 2, ty - 2.2, 2.2, TA.TOP_CENTER, "稔田-说明")
        frames.append((no, title, (fx0, fy0, fx1, fy1)))
        return ix0 + 6, ty + 5, ix1 - 6, iy1 - 5

    # ---------------------------------------------------------------- 分页：配电箱系统图
    RH, HEAD, GAP, MINH = 5.0, 8.0, 7.0, 50.0

    def box_h(b):
        return max(MINH, HEAD + (len(b["circuits"]) + 1) * RH + 2.5)

    groups = [("26栋1F", ["26栋1F"]), ("26栋2F", ["26栋2F"]), ("26栋3F", ["26栋3F", "26栋楼顶"]), ("28栋1F", ["28栋1F"]), ("28栋2F", ["28栋2F"]), ("28栋3F", ["28栋3F"])]
    AVAIL = 297 - 10 - 30 - 10 - 9.0                     # 图框内净高，减图内标题一行
    box_pages = []                                       # [(组名, [箱号…])]
    for gk, keys in groups:
        ids = [bid for bid, b in boxes.items() if b["key"] in keys]
        cur, used = [], 0.0
        for bid in ids:
            h = box_h(boxes[bid])
            if cur and used + h > AVAIL:
                box_pages.append((gk, cur))
                cur, used = [], 0.0
            cur.append(bid)
            used += h + GAP
        if cur:
            box_pages.append((gk, cur))
    cn = "一二三四五六七八九十"
    cnt = defaultdict(int)
    for gk, _ in box_pages:
        cnt[gk] += 1
    seq = defaultdict(int)
    plan_no0 = PLAN_NO0
    box_no0 = plan_no0 + len(ORDER) * N_PLANSETS
    sheets = [("%s-00" % PFX, "图纸目录", "—"), ("%s-01" % PFX, "设计说明", "—"), ("%s-02" % PFX, "配电箱一览及负荷计算表", "—"),
              ("%s-03" % PFX, "产线用电负荷表", "—"), ("%s-04" % PFX, "26栋配电干线系统图", "—"), ("%s-05" % PFX, "28栋配电干线系统图", "—")]
    for i, key in enumerate(ORDER):
        rec = next((r for r in plan_recs if r["key"] == key), None)
        sheets.append(("%s-%02d" % (PFX, plan_no0 + i), rec["title"] if rec else "%s%s配电平面图" % (key[:3], CN_FLOOR[key[3:]]), "1:160"))
    for k, nm in enumerate(("照明平面图", "插座平面图")):
        recs_k = more[k][1] if k < len(more) else []
        for i, key in enumerate(ORDER):
            rec = next((r for r in recs_k if r["key"] == key), None)
            sheets.append(("%s-%02d" % (PFX, plan_no0 + (k + 1) * len(ORDER) + i), rec["title"] if rec else "%s%s%s" % (key[:3], CN_FLOOR[key[3:]], nm), "1:160"))
    for j, (gk, ids) in enumerate(box_pages):
        seq[gk] += 1
        t = "%s%s%s配电箱系统图" % (gk[:3], CN_FLOOR[gk[3:]], "及屋面" if gk == "26栋3F" else "")
        if cnt[gk] > 1:
            t += "（%s）" % cn[seq[gk] - 1]
        sheets.append(("%s-%02d" % (PFX, box_no0 + j), t, "—"))
    ins_rows = [b for b in boxes.values()]
    INS_PER = 30
    n_ins = int(math.ceil(len(ins_rows) / float(INS_PER)))
    ext_no0 = box_no0 + len(box_pages)
    for k in range(n_ins):
        sheets.append(("%s-%02d" % (PFX, ext_no0 + k), "配电箱安装表" + ("（%s）" % cn[k] if n_ins > 1 else ""), "—"))
    sheets.append(("%s-%02d" % (PFX, ext_no0 + n_ins), "桥架、线管、电表、接地和验收要求", "—"))
    sheets.append(("%s-%02d" % (PFX, ext_no0 + n_ins + 1), "主要设备材料表", "—"))
    sheets.append(("%s-%02d" % (PFX, ext_no0 + n_ins + 2), "照度估算表", "—"))
    MT = meter_design(D)                                         # 12-16 第三版：分层计量两张排在最后，前面的图号不变
    i_mt = len(sheets)                                           # 12-17 同事的计量补充：计量系统图、电表清单、水表和通讯（三张，排在最后）
    sheets.append(("%s-%02d" % (PFX, ext_no0 + n_ins + 3), "水电计量系统图", "—"))
    sheets.append(("%s-%02d" % (PFX, ext_no0 + n_ins + 4), "电表清单", "—"))
    sheets.append(("%s-%02d" % (PFX, ext_no0 + n_ins + 5), "水表清单、计量通信和附注", "—"))
    NO_MT, NO_EL, NO_WT = sheets[i_mt][0], sheets[i_mt + 1][0], sheets[i_mt + 2][0]

    # ---------------------------------------------------------------- 电施-00 图纸目录
    x0, y0, x1, y1 = sheet(*sheets[0][:2])
    T("%s  %s" % (OWNER, PROJECT), (x0 + x1) / 2, y1 - 4, 5.6, TA.MIDDLE_CENTER)
    T("配电系统图（电施）· 图纸目录", (x0 + x1) / 2, y1 - 14, 4.8, TA.MIDDLE_CENTER)
    cw = [24, 112, 14, 20]
    per = int(math.ceil(len(sheets) / 2.0))
    rh = min(6.4, (y1 - 28 - y0 - 30) / (per + 1))
    for c in range(2):
        xs = [x0 + 6 + c * 188]
        for w in cw:
            xs.append(xs[-1] + w)
        y = y1 - 24
        for i, row in enumerate([("图号", "图名", "图幅", "比例")] + [(a, b, "A3", sc) for a, b, sc in sheets[c * per:(c + 1) * per]]):
            R(xs[0], y - rh, xs[-1], y)
            for j, v in enumerate(row):
                if j:
                    msp.add_line((xs[j], y - rh), (xs[j], y), dxfattribs=dict(layer="稔田-图框细线"))
                T(v, xs[j] + 1.5, y - rh / 2, 2.7, TA.MIDDLE_LEFT, maxw=cw[j] - 2.5)
            y -= rh
    foot = ["本套按现行布局（模型出图日期见图签）和《设备清单及用电（按楼栋楼层）》的功率出，用来给施工单位报价、备料和深化；开关、电缆是按计算电流初选的设计底稿，",
            "图签的设计、校对、审核、审定和出图章留空，须经有资质的电气设计单位复核、签字、盖章后才能作为施工依据。带「※」的是假设值或预留，待厂家 / 专项确认。",
            "配套：《建筑施工图（报建）》建施-00～22、《装修全套图（补充）》装施-00～43（其中 装施-38～43 设备用电负荷图是每台设备功率的依据；产线按本套 电施-03 的整线容量）、《配电箱及回路表》xlsx。",
            "本套不含：消防配电和应急照明，防雷接地，弱电；这些另行出图。照明平面、插座平面的灯位和插座点位照匠芯 11-30 图，本套定回路和开关。匠芯 11-30 施工图里的各层「系统配电图」「配电系统图」按旧布局画，以本套为准。"]
    for i, t in enumerate(foot):
        T(t, x0 + 6, y0 + 18 - i * 4.6, 2.7, maxw=x1 - x0 - 10)

    # ---------------------------------------------------------------- 电施-01 设计说明
    tot = D["tot"]
    paras = [("h", "一、范围和依据"),
             ("p", "本套是 %s %s 的低压配电系统图：两栋的配电干线系统图、六层的配电平面图（配电箱位置和供电范围）、各层配电箱系统图，共 %d 张。"
              "范围从本栋 1F 现有电房的低压出线开始，到各配电箱的出线回路为止；变压器、高压和电房内低压柜本身不在本套里。" % (OWNER, PROJECT, len(sheets))),
             ("p", "布局：按现行模型（和 建施、装施 同一套底图），26栋1F 注塑机 %d 台、行车 3 台、围护区约 %d ㎡；楼上各层的房间、流水线和设备按现行平面布置图，只画现行布局里有的设备。"
              "26栋1F 注塑机两排各设一只动力总柜，下面每两台机一只柱边分箱。匠芯 11-30 施工图的配电箱图是按旧布局（26栋1F 21 台注塑机）画的，箱号、回路不沿用。" % (D["floors"]["26栋1F"]["n_mach"], D["W"]["CEIL26"]["area"])),
             ("p", "负荷：每台设备的功率取《设备清单及用电（按楼栋楼层）》（车间设备清单原数 + 仓储方案 + 按面积估的照明、空调预留），需要系数取经验范围下限。"
              "合计：26栋 装机 %.0f kW、计算有功 %.0f kW，乘同时系数 %.1f、补偿到 cosφ %.2f 后约 %.0f kVA（%.0f A）；28栋 装机 %.0f kW、计算有功 %.0f kW，约 %.0f kVA（%.0f A）。"
              % (tot["26栋"]["pe"], tot["26栋"]["pj"], tot["26栋"]["ks"], tot["26栋"]["pfc"], tot["26栋"]["s2"], tot["26栋"]["i2"],
                 tot["28栋"]["pe"], tot["28栋"]["pj"], tot["28栋"]["s2"], tot["28栋"]["i2"])),
             ("p", "第二版（2026-12-16）比第一版多的：空调、新风、排风照暖施第二版逐台配电（不再按面积整笔预留）；照明按匠芯灯具图的灯数核对；补开水器、快速门 / 卷帘门、化学品仓的回路；"
              "配电箱位置逐只核对，不放在电房、老化房里，不压设备、不堵门（挪了 %d 只，见配电箱安装表）；新增配电箱安装表、桥架线管电表接地和验收要求、主要设备材料表。" % len(D["moved"])),
             ("p", "照明和插座（2026-12-16 补）：照明平面图 %s～%s、插座平面图 %s～%s。灯位和插座点位照匠芯 11-30 施工图，本套逐灯、逐个分了回路并定了开关位置；"
              "两栋共 %d 盏灯分 %d 路、墙面插座 %d 个分 %d 路，接各层南、北两只照明插座箱（AL1、AL2）。" % (
                  sheets[LIGHT_NO0][0], sheets[LIGHT_NO0 + 5][0], sheets[SOCK_NO0][0], sheets[SOCK_NO0 + 5][0],
                  sum(len(q["lamps"]) for q in D["lights"].values()), sum(len(q["circuits"]) for q in D["lights"].values()),
                  sum(sum(c["n"] for c in q["circuits"]) for q in D["socks"].values()), sum(len(q["circuits"]) for q in D["socks"].values()))),
             ("p", "第三版（2026-12-16 晚，用户：「我们的水和电还需要按照楼层来统计出用水用电，需要安装智能水电表」「能从设计上搞几个主干线路吗？」）：每层一路主干——电房每层只出一路到本层的楼层总箱"
              "（一层新增一层总柜 26-1AP、28-1AP，在电房北墙外；二、三层用原来的动力总箱，改名楼层总箱），本层原来直出电房的空调箱、照明箱、动力箱改从楼层总箱出线，26栋屋面公用一路不变。"
              "电房出线从 %d 路减到 %d 路。同时补上一层北区动力箱下面北区照明插座箱（AL2）的出线回路和负荷（第二版漏了）。" % (N_OUT_OLD, tot["26栋"]["n_out"] + tot["28栋"]["n_out"])),
             ("p", "计量（2026-12-17，申报绿色低碳工厂，大功率设备单独计量；按同事的《计量补充》）：每只配电箱进线一只多功能电表（柱边箱除外，共 %d 只，楼层总箱的那只就是本层用电）；"
              "产线、注塑机主机、充磁机共 %d 路出线另加导轨电能表（经 3 只开口互感器，表和互感器我方供），各箱系统图上逐只标了；两栋电房低压柜总进线各一只；照明、空调按层计，出线不再分表。"
              "水表 %d 块（无线，我方供）。见 %s《水电计量系统图》、%s《电表清单》、%s《水表清单、计量通信和附注》。依据 GB 17167-2025（2026-02-01 实施）：主要次级用能单位 ≥ 10 kW、"
              "单台主要用能设备 ≥ 100 kW 应配表，配备率 100%% / 100%% / 95%%。" % (MT["n_box"], MT["n_rail"], len(MT["water"]), NO_MT, NO_EL, NO_WT)),
             ("h", "二、系统和选型规则")]
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(RULES)]
    paras.append(("h", "三、多重保护（安全优先）"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(PROT)]
    paras.append(("h", "四、假设值和预留（图上带 ※，待厂家 / 专项确认后改）"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(D["assume"])]
    paras.append(("p", "%d. 清单里没有功率、现行布局里有的设备（人字车、长臂车、封箱机、缠膜机、风淋室、货淋室、模具清洗机、电池仓排风等）：各留一路 16 A 预留回路，不计入负荷，功率待厂家。" % (len(D["assume"]) + 1)))
    paras.append(("h", "五、图上台数和清单不一致的（按现行布局画，待生产确认）"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(D["warn"])]
    paras.append(("h", "六、配电平面图（%s～%s）" % (sheets[plan_no0][0], sheets[plan_no0 + len(ORDER) - 1][0])))
    seen = []
    for r in plan_recs:
        for t in r["notes"]:
            if t not in seen:
                seen.append(t)
    paras += [("p", t) for t in seen]
    paras.append(("h", "七、要电气设计单位补的"))
    paras += [("p", t) for t in (
        "1. 现场核实两栋电房现有变压器容量、低压柜出线和计量方式，确定是否增容、新增低压出线柜；第三版电房只出每层一路（26栋 %d 路、28栋 %d 路，26栋一层这一路 %d A，见干线系统图），核对现有柜子有没有这些出线位和开关；全厂规划按 2500 kVA 配置" % (
            tot["26栋"]["n_out"], tot["28栋"]["n_out"], boxes[FLOOR_MAIN["26栋1F"]]["in_"]) + "（见《用电负荷测算》）；本套按现行布局里画了的设备算，两栋合计约 %.0f kVA（不含消防负荷和远期预留），两个数口径不同，变压器容量以电气设计核定为准。" % (tot["26栋"]["s2"] + tot["28栋"]["s2"]),
        "2. 按设备铭牌复核各箱负荷、开关整定和上下级配合，校核短路电流、分断能力和电压降；确定无功补偿。",
        "3. 补消防配电（消防水泵、排烟风机、应急照明集中电源、防火卷帘）、电梯 / 货梯、防雷接地和等电位。",
        "4. 26栋一层工业降温、补风及排风由26-1AK1供电。26栋三层和28栋二层的净化空调配电按净化专项，穿墙密封。",
        "5. 照明的照度计算和补灯（照明平面图上列了灯偏少的房间）、插座点位的现场确认；桥架的最终规格、标高和路由（本套只给主干桥架的初选规格和标高范围，要和暖通风管、行车、仓储货架、空中输送轨道做管线综合）。")]
    a = sheet(*sheets[1][:2])
    ncol = 3
    cwid = (a[2] - a[0] - 7 * (ncol - 1)) / ncol
    cols = [(a[0] + k * (cwid + 7), a[1], a[0] + k * (cwid + 7) + cwid, a[3] - 9) for k in range(ncol)]
    T("配电系统图（电施）设计说明", (a[0] + a[2]) / 2, a[3] - 3, 4.8, TA.MIDDLE_CENTER)
    fh = 2.5
    while True:
        lines = []
        for kind, t in paras:
            h = fh * (1.15 if kind == "h" else 1.0)
            lines += [(kind, ln, h) for ln in wrap_tok(t, h, cwid, lambda q, hh: FS.text_w(q, hh) * 1.12)]
        placed, ci, y, ok = [], 0, cols[0][3], True
        for kind, ln, h in lines:
            dy = h * (1.75 if kind == "h" else 1.45)
            if y - dy < cols[ci][1]:
                ci += 1
                if ci >= len(cols):
                    ok = False
                    break
                y = cols[ci][3]
            y -= dy
            placed.append((cols[ci][0], y, ln, h))
        if ok or fh <= 1.6:
            break
        fh -= 0.1
    say("  设计说明字号 %.1f mm%s" % (fh, "" if ok else "（放不下！）"))
    for x, y, ln, h in placed:
        T(ln, x, y, h)

    # ---------------------------------------------------------------- 电施-02 配电箱一览及负荷计算表
    x0, y0, x1, y1 = sheet(*sheets[2][:2])
    T("配电箱一览及负荷计算表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    heads = ["配电箱", "用途", "楼层", "上一级", "装机 Pe kW", "Kx", "计算 Pjs kW", "cosφ", "Ijs A", "进线开关", "进线电缆", "估长 m", "ΔU %", "出线"]
    cw = [20, 96, 15, 20, 19, 11, 21, 12, 14, 29, 62, 13, 13, 12]
    k = (x1 - x0) / sum(cw)
    cw = [w * k for w in cw]
    xs = [x0]
    for w in cw:
        xs.append(xs[-1] + w)
    body = []
    for bld in ("26栋", "28栋"):
        for bid, b in boxes.items():
            if b["bld"] != bld:
                continue
            body.append((("  " if b["parent"] != "电房" else "") + bid, b["name"], b["floor"].replace("楼顶", "屋面"), "1F 电房" if b["parent"] == "电房" else b["parent"],
                         "%.1f" % b["pe"], "%.2f" % (b["pj"] / b["pe"] if b["pe"] else 0), "%.1f" % b["pj"], "%.2f" % b["cos"], "%.0f" % b["ij"],
                         breaker_txt(b["in_"], "3P", feeder=True), cable_txt(b["nc"], b["s"]), "%d" % b["len"], "%.2f" % b["du"],
                         "%d 路" % (len(b["children"]) if b["kind"] == "MAIN" else b["n_out"]), "main" if b["kind"] == "MAIN" else ""))
        t = tot[bld]
        body.append(("%s 合计" % bld, "1F 电房低压出线 %d 路（楼层总箱下面的分箱不重复计）；乘同时系数 %.1f 后 %.0f kW，补偿到 cosφ %.2f 后 %.0f kVA" % (t["n_out"], t["ks"], t["pj2"], t["pfc"], t["s2"]),
                     "", "", "%.0f" % t["pe"], "%.2f" % (t["pj"] / t["pe"]), "%.0f" % t["pj"], "%.2f" % t["cos"], "%.0f" % t["i2"], "", "变压器、低压柜现有容量待核实", "", "", "", "sum"))
    rh = min(5.2, (y1 - 10 - y0 - 6) / (len(body) + 1))
    y = y1 - 9
    ytop = y
    R(xs[0], y - rh, xs[-1], y, "电-表格")
    for j, v in enumerate(heads):
        T(v, (xs[j] + xs[j + 1]) / 2, y - rh / 2, 2.3, TA.MIDDLE_CENTER, maxw=cw[j] - 1.5)
    y -= rh
    for row in body:
        flag = row[-1]
        R(xs[0], y - rh, xs[-1], y, "电-表格")
        for j, v in enumerate(row[:-1]):
            if flag == "sum" and j in (2, 3):
                continue
            wj = cw[j] if not (flag == "sum" and j == 1) else cw[1] + cw[2] + cw[3]
            al = TA.MIDDLE_LEFT if j in (0, 1, 9, 10) else TA.MIDDLE_CENTER
            xx = xs[j] + 1.2 if al == TA.MIDDLE_LEFT else (xs[j] + xs[j + 1]) / 2
            T(v, xx, y - rh / 2, 2.25 if flag else 2.1, al, "电-箱" if flag else "电-文字", maxw=wj - 2)
        y -= rh
    for j in range(1, len(xs) - 1):
        if j in (2, 3):
            continue
        msp.add_line((xs[j], ytop), (xs[j], y), dxfattribs=dict(layer="电-表格"))
    T("Kx = 本箱计算有功 ÷ 装机（各类设备的需要系数加权）；Ijs = Sjs ÷ (√3 × 0.38 kV)；ΔU 按估算长度和计算电流算。楼层动力总箱（26-2AP 等，蓝字）= 下面各分箱之和。", x0, y0 + 0.5, 2.3, maxw=x1 - x0)

    # ---------------------------------------------------------------- 电施-03 产线用电负荷表
    x0, y0, x1, y1 = sheet(*sheets[3][:2])
    T("产线用电负荷表（一条线 = 线体 + 线边设备 + 工位，加 %d%% 余量，整线一路电）" % round(LINE_MARGIN * 100), (x0 + x1) / 2, y1 - 3, 4.4, TA.MIDDLE_CENTER)
    heads = ["楼层", "产线", "所在房间", "线体 kW", "线边设备（名称 单台 kW × 台数）", "设备 kW", "工位电烙铁", "小计 kW", "配电容量 kW", "电流 A", "开关", "电缆", "接自"]
    cw = [15, 15, 38, 13, 112, 14, 27, 14, 19, 13, 25, 33, 30]
    k = (x1 - x0) / sum(cw)
    cw = [w * k for w in cw]
    xs = [x0]
    for w in cw:
        xs.append(xs[-1] + w)
    body = []
    for key in ORDER:
        for d in D["floors"][key].get("lines", []):
            b = boxes[d["box"]]
            c = next(c for c in b["circuits"] if c.get("tag") == d["name"])
            eq = "；".join("%s %g × %d" % (nm, kw_, n) for (nm, kw_), n in d["eq"].items()) or "—"
            body.append((key, d["name"], d["room"], "%g" % d["conv"], eq, "%g" % round(d["eq_kw"], 2),
                         ("%d 个 × %g kW" % (d["iron_n"], d["iron_unit"])) if d["iron_n"] else "—", "%g" % round(d["sum"], 2), "%g" % d["cap"], "%.0f" % c["ib"],
                         c_breaker(c), c_cable(c), "%s-W%d" % (d["box"], c["no0"])))
    rh = min(7.6, (y1 - 10 - y0 - 12) / (len(body) + 1))
    y = y1 - 9
    ytop = y
    R(xs[0], y - rh, xs[-1], y, "电-表格")
    for j, v in enumerate(heads):
        T(v, (xs[j] + xs[j + 1]) / 2, y - rh / 2, 2.2, TA.MIDDLE_CENTER, maxw=cw[j] - 1.5)
    y -= rh
    for row in body:
        R(xs[0], y - rh, xs[-1], y, "电-表格")
        for j, v in enumerate(row):
            if j == 4:                                           # 设备清单：最多折两行
                hh = 1.95
                while True:
                    lns = wrap_tok(v, hh, cw[j] - 2.5, tw)
                    if len(lns) <= 2 or hh <= 1.5:
                        break
                    hh -= 0.05
                lns = lns[:3]                                    # 设备种类多的线：字缩到 1.5 mm 还放不下两行就排三行
                for i, ln in enumerate(lns):
                    T(ln, xs[j] + 1.2, y - rh / 2 + (0.5 * (len(lns) - 1) - i) * hh * 1.4, hh, TA.MIDDLE_LEFT)
                continue
            al = TA.MIDDLE_LEFT if j in (2, 10, 11, 12) else TA.MIDDLE_CENTER
            xx = xs[j] + 1.2 if al == TA.MIDDLE_LEFT else (xs[j] + xs[j + 1]) / 2
            T(v, xx, y - rh / 2, 2.1, al, maxw=cw[j] - 2)
        y -= rh
    for j in range(1, len(xs) - 1):
        msp.add_line((xs[j], ytop), (xs[j], y), dxfattribs=dict(layer="电-表格"))
    T("小计 = 线体 + 线边设备 + 工位电烙铁；配电容量 = 小计 × %.1f；电流按三相 380 V、cosφ 0.8 算，开关不小于这个电流。设备归哪条线按现行平面上设备和线体的位置（贴着线摆的归这条线），"
      % (1 + LINE_MARGIN), x0, y0 + 4.2, 2.2, maxw=x1 - x0)
    T("不在线边的设备（老化、返工、包装的封箱缠膜、充磁、排废等）仍在所在车间的动力箱里单独设回路。工位电烙铁按清单的个数分到各条流水线（按工位数，没有工位数的按线长），包装台不分。",
      x0, y0 + 0.5, 2.2, maxw=x1 - x0)

    # ---------------------------------------------------------------- 电施-04 / 05 配电干线系统图
    fl_order = ["楼顶", "3F", "2F", "1F"]
    for si, bld in ((4, "26栋"), (5, "28栋")):
        x0, y0, x1, y1 = sheet(*sheets[si][:2])
        T("%s配电干线系统图" % bld, (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
        top = [b for b in boxes.values() if b["bld"] == bld and b["parent"] == "电房"]
        bands = []                                             # [(楼层, [(一级箱, [子箱…])])]
        for fl in fl_order:
            ents = [(b, [boxes[c] for c in b["children"]]) for b in top if b["floor"] == fl]
            ents.sort(key=lambda e: (e[0]["kind"] != "AK", e[0]["id"]))           # 每层：空调箱在上，动力在下
            if ents:
                bands.append((fl, ents))
        nrow = sum(max(1, len(ch)) for fl, ents in bands for b, ch in ents)
        pitch = min(12.5, (y1 - 10 - y0 - 4) / nrow)
        xl, xbus = x0 + 44, x0 + 50
        x1a, x1b = x0 + 148, x0 + 228                         # 一级箱框
        xsub = x0 + 236
        x2a, x2b = x0 + 316, x1                               # 二级箱框
        y = y1 - 10
        bus_top = bus_bot = None
        t = tot[bld]
        for fl, ents in bands:
            n = sum(max(1, len(ch)) for b, ch in ents)
            yb0, yb1 = y - n * pitch, y
            L([(x0, yb0), (x1, yb0)], "电-分层")
            T({"楼顶": "屋面", "3F": "三层", "2F": "二层", "1F": "一层"}[fl], x0 + 1, yb1 - 2.2, 3.0, TA.TOP_LEFT)
            if fl == "1F":
                R(x0 + 8, yb0 + 2.5, xl, yb1 - 6.5, "电-箱")
                txt = ["%s 1F 电房" % bld, "低压配电柜（现有）", "出线 %d 路（每层一路）" % t["n_out"], "ΣPe %.0f kW，ΣPjs %.0f kW" % (t["pe"], t["pj"]), "K∑ %.1f，补偿后 cosφ %.2f" % (t["ks"], t["pfc"]),
                       "Sjs ≈ %.0f kVA，Ijs ≈ %.0f A" % (t["s2"], t["i2"]), "进线处 SPD T1（Iimp ≥ 12.5 kA）", "总等电位联结 MEB", "电气火灾监控主机", "※ 变压器、低压柜", "现有容量、出线位待核实"]
                dy = min(3.6, (yb1 - yb0 - 12) / len(txt))
                for i, s_ in enumerate(txt):
                    T(s_, x0 + 9.5, yb1 - 9 - i * dy, min(2.3, dy * 0.66), TA.MIDDLE_LEFT, "电-假设" if "※" in s_ or "待核实" in s_ else "电-文字", maxw=xl - x0 - 11)
                L([(xl, (yb0 + yb1) / 2), (xbus, (yb0 + yb1) / 2)], "电-母线")
            yy = yb1
            for b, ch in ents:
                k = max(1, len(ch))
                yc = yy - k * pitch / 2
                bus_top = yc if bus_top is None else max(bus_top, yc)
                bus_bot = yc if bus_bot is None else min(bus_bot, yc)
                xe = brk(xbus + 6, yc)
                L([(xbus, yc), (xbus + 6, yc)])
                xm = x1a - 10                                     # 楼层总箱进线的多功能电表（= 本层用电），图上画在这一路干线上
                L([(xe, yc), (xm - 5, yc)])
                L([(xm + 5, yc), (x1a, yc)])
                R(xm - 5, yc - 2.2, xm + 5, yc + 2.2, "电-计量")
                T("PM", xm, yc, 2.0, TA.MIDDLE_CENTER, "电-计量")
                T("本层用电", xm, yc + 3.7, 1.8, TA.MIDDLE_CENTER, "电-计量")
                T("CT %d/5" % ct_of(b["in_"]), xm, yc - 3.7, 1.7, TA.MIDDLE_CENTER, "电-表格")
                T("%s   %s" % (breaker_txt(b["in_"], "3P", feeder=True), cable_txt(b["nc"], b["s"])), xbus + 13, yc + 1.9, 2.1, TA.MIDDLE_LEFT, maxw=x1a - xbus - 32)
                T("L≈%d m   ΔU %.2f%%   Ijs %.0f A" % (b["len"], b["du"], b["ij"]), xbus + 13, yc - 2.0, 1.9, TA.MIDDLE_LEFT, "电-表格", maxw=x1a - xbus - 32)
                bh = min(8.6, pitch - 1.6)
                R(x1a, yc - bh / 2, x1b, yc + bh / 2, "电-箱")
                mark = "※ " if any(c.get("assumed") for c in b["circuits"]) else ""
                T("%s%s  %s" % (mark, b["id"], b["name"]), x1a + 1.5, yc + bh * 0.2, 2.2, TA.MIDDLE_LEFT, maxw=x1b - x1a - 3)
                T("Pe %.1f kW   Pjs %.1f kW   cosφ %.2f" % (b["pe"], b["pj"], b["cos"]), x1a + 1.5, yc - bh * 0.24, 1.9, TA.MIDDLE_LEFT, "电-表格", maxw=x1b - x1a - 3)
                if ch:
                    L([(x1b, yc), (xsub, yc)])
                    ys = [yy - (i + 0.5) * pitch for i in range(len(ch))]
                    L([(xsub, ys[0]), (xsub, ys[-1])], "电-母线")
                    for c, yq in zip(ch, ys):
                        xe = brk(xsub + 5, yq)
                        L([(xsub, yq), (xsub + 5, yq)])
                        L([(xe, yq), (x2a, yq)])
                        T("%s   %s" % (breaker_txt(c["in_"], "3P", feeder=True), cable_txt(c["nc"], c["s"])), xsub + 11.5, yq + 1.9, 2.0, TA.MIDDLE_LEFT, maxw=x2a - xsub - 13)
                        T("L≈%d m   ΔU %.2f%%   Ijs %.0f A" % (c["len"], c["du"], c["ij"]), xsub + 11.5, yq - 2.0, 1.8, TA.MIDDLE_LEFT, "电-表格", maxw=x2a - xsub - 13)
                        R(x2a, yq - bh / 2, x2b, yq + bh / 2, "电-箱")
                        T("%s  %s" % (c["id"], (short_name(c["name"]) + "（下设 %d 只分箱）" % len(c["children"])) if c["children"] else c["name"]),
                          x2a + 1.2, yq + bh * 0.2, 2.1, TA.MIDDLE_LEFT, maxw=x2b - x2a - 2.4)
                        T("Pe %.1f kW   Pjs %.1f kW" % (c["pe"], c["pj"]), x2a + 1.2, yq - bh * 0.24, 1.8, TA.MIDDLE_LEFT, "电-表格", maxw=x2b - x2a - 2.4)
                yy -= k * pitch
            y = yb0
        L([(xbus, bus_bot), (xbus, bus_top)], "电-母线")
        T("图例：叉加斜线 = 断路器；框 = 配电箱（编号、用途、装机、计算有功）；线上 = 开关和电缆，线下 = 估算长度、电压降和计算电流；PM = 楼层总箱进线的多功能电表（= 本层用电；各箱进线表、设备导轨表见各箱系统图和 %s）。※ = 含假设值。"
          "各级保护见 %s-01 第三节，各箱的出线回路见 %s-%02d 起。" % (NO_MT, PFX, PFX, box_no0), x0, y0 + 0.3, 2.2, maxw=x1 - x0)

    # ---------------------------------------------------------------- 配电箱系统图（配电平面图的图框在另一份 DXF 里）
    COLS = [("回路", 1.2), ("开关", 24.5), ("电缆", 62.5), ("相序", 109.5), ("负荷", 128.5), ("功率 kW", 217.5), ("备注", 231.5)]
    for j, (gk, ids) in enumerate(box_pages):
        no, title, _sc = sheets[box_no0 + j]
        x0, y0, x1, y1 = sheet(no, title)
        T(title, (x0 + x1) / 2, y1 - 3, 4.4, TA.MIDDLE_CENTER)
        # 12-17 同事的计量补充：图例（右上角）
        R(x1 - 118, y1 - 2.3, x1 - 113.6, y1 + 0.5, "电-计量")
        T("PM", x1 - 115.8, y1 - 0.9, 1.3, TA.MIDDLE_CENTER, "电-计量")
        T("进线多功能电表（带 RS485）", x1 - 112.6, y1 - 0.9, 1.8, TA.MIDDLE_LEFT, "电-计量")
        R(x1 - 72, y1 - 2.2, x1 - 67, y1 + 0.4, "电-计量")
        T("kWh", x1 - 69.5, y1 - 0.9, 1.1, TA.MIDDLE_CENTER, "电-计量")
        T("导轨电能表（经 3 只开口互感器接入，表和互感器我方供）", x1 - 66, y1 - 0.9, 1.8, TA.MIDDLE_LEFT, "电-计量", maxw=66)
        T("表位和通信要求见 %s「电表」条、%s 附注" % (sheets[ext_no0 + n_ins][0], sheets[ext_no0 + n_ins + 1][0]), x1, y1 - 4.4, 1.7, TA.MIDDLE_RIGHT, "电-计量")
        y = y1 - 9.0
        for bid in ids:
            b = boxes[bid]
            H = box_h(b)
            R(x0, y - H, x1, y, "电-表格")
            xb = x0 + 82
            kx = b["pj"] / b["pe"] if b["pe"] else 0
            mark = "※ " if any(c.get("assumed") for c in b["circuits"]) else ""
            T(mark + bid, x0 + 2, y - 2.2, 3.4, TA.TOP_LEFT, "电-箱" if not mark else "电-假设")
            info = [b["name"], "Pe = %.1f kW      Kx = %.2f" % (b["pe"], kx), "Pjs = %.1f kW     cosφ = %.2f" % (b["pj"], b["cos"]), "Ijs = %.0f A" % b["ij"],
                    "进线  %s" % breaker_txt(b["in_"], "3P", feeder=True), cable_txt(b["nc"], b["s"]), "%s，L≈%d m" % (parent_txt(b), b["len"])]
            info += b.get("prot", [])
            if b["note"]:
                info.append("※ " + b["note"])
            for i, s_ in enumerate(info):
                T(s_, x0 + 2, y - 8.6 - i * 3.4, 2.15 if i else 2.3, TA.MIDDLE_LEFT, "电-假设" if s_.startswith("※") else "电-文字", maxw=63)
            for nm, dx in COLS:
                T(nm, xb + dx, y - HEAD / 2 - 0.6, 1.9, TA.MIDDLE_LEFT, "电-表格")
            rows = list(b["circuits"]) + [None]
            ys = [y - HEAD - (i + 0.5) * RH - 0.5 for i in range(len(rows))]
            yin = y - H / 2
            L([(xb, min(ys[-1], yin)), (xb, max(ys[0], yin))], "电-母线")
            xe = brk(x0 + 71, yin)
            L([(x0 + 67.5, yin), (x0 + 71, yin)])
            L([(xe, yin), (xb, yin)])
            if b["meter"].startswith("进线设"):                    # 12-17 同事的计量补充：进线多功能电表
                R(x0 + 77.0, yin - 1.4, x0 + 81.4, yin + 1.4, "电-计量")
                T("PM", x0 + 79.2, yin, 1.3, TA.MIDDLE_CENTER, "电-计量")
            for c, yy in zip(rows, ys):
                xe = brk(xb + 19.5, yy)
                L([(xb, yy), (xb + 19.5, yy)])
                L([(xe, yy), (xb + 126.5, yy)])
                msp.add_circle((xb + 126.5, yy), 0.35, dxfattribs=dict(layer="电-回路"))
                if c is not None and c.get("rail"):                # 导轨电能表（经 3 只开口互感器）
                    R(xb + 54.5, yy - 1.3, xb + 59.5, yy + 1.3, "电-计量")
                    T("kWh", xb + 57.0, yy, 1.1, TA.MIDDLE_CENTER, "电-计量")
                ty = yy + 1.75
                if c is None:
                    T("备用", xb + 1.2, ty, 1.9, TA.MIDDLE_LEFT)
                    T("备用 %d 路，规格同相邻回路" % b["spare"], xb + 128.5, yy, 1.9, TA.MIDDLE_LEFT, "电-表格")
                    continue
                res = c.get("kw") is None and not c.get("feeder") and not c.get("prot")
                lay = "电-假设" if (res or c.get("assumed")) else "电-文字"
                T(no_txt(c), xb + 1.2, ty, 1.9, TA.MIDDLE_LEFT, maxw=16.5)
                T(c_breaker(c), xb + 24.5, ty, 1.9, TA.MIDDLE_LEFT, maxw=36.5)
                T(c_cable(c), xb + 62.5, ty, 1.9, TA.MIDDLE_LEFT, maxw=45.5)
                T(c["phase"], xb + 109.5, ty, 1.8, TA.MIDDLE_LEFT, maxw=16)
                nm = c["name"] + (" × %d 路" % c["n"] if c["n"] > 1 else "")
                T(("※ " if lay == "电-假设" else "") + nm, xb + 128.5, yy, 2.0, TA.MIDDLE_LEFT, lay, maxw=83)
                if c.get("feeder"):
                    kwt, note = "%.1f" % c["kw"], "Pjs %.1f kW，Ijs %.0f A，L≈%d m" % (boxes[c["feeder"]]["pj"], c["ib"], boxes[c["feeder"]]["len"])
                elif res or c.get("prot"):
                    kwt, note = "—", c["note"]
                else:
                    kwt = ("%g" % round(c["kw"], 2)) + (" × %d" % c["n"] if c["n"] > 1 else "")
                    note = "；".join(t for t in (c.get("per", ""), c["note"]) if t)
                T(kwt, xb + 229, yy, 2.0, TA.MIDDLE_RIGHT, lay, maxw=15.5)
                if note:
                    T(note, xb + 231.5, yy, 1.85, TA.MIDDLE_LEFT, "电-表格" if lay != "电-假设" else lay, maxw=x1 - xb - 232.5)
            y -= H + GAP
    # ---------------------------------------------------------------- 12-16 新增：配电箱安装表、桥架线管电表接地验收、主要设备材料表
    def tbl(x0, x1, ytop, heads, cw, rows, rh=5.6, hh=2.0, left=()):
        k = (x1 - x0) / float(sum(cw))
        cw = [w * k for w in cw]
        xs = [x0]
        for w in cw:
            xs.append(xs[-1] + w)
        y = ytop
        for ri, row in enumerate([heads] + rows):
            R(xs[0], y - rh, xs[-1], y, "电-表格")
            for j, v in enumerate(row):
                v = "" if v is None else str(v)
                if j in left and ri:
                    if tw(v, hh) > (cw[j] - 2) * 1.25 and rh >= 5.0:               # 太长：折成两行
                        h2 = hh * 0.86
                        lns = wrap_tok(v, h2, (cw[j] - 2.4) / 1.04, tw)
                        if len(lns) > 2:
                            h2 = hh * 0.74
                            lns = wrap_tok(v, h2, (cw[j] - 2.4) / 1.04, tw)[:2]
                        for li, ln in enumerate(lns):
                            T(ln, xs[j] + 1.2, y - rh / 2 + (h2 * 0.72 if len(lns) > 1 else 0) - li * h2 * 1.45, h2, TA.MIDDLE_LEFT, maxw=cw[j] - 2)
                    else:
                        T(v, xs[j] + 1.2, y - rh / 2, hh, TA.MIDDLE_LEFT, maxw=cw[j] - 2)
                else:
                    T(v, (xs[j] + xs[j + 1]) / 2, y - rh / 2, hh, TA.MIDDLE_CENTER, maxw=cw[j] - 1.6)
            y -= rh
        for j in range(1, len(xs) - 1):
            msp.add_line((xs[j], ytop), (xs[j], y), dxfattribs=dict(layer="电-表格"))
        return y

    def para(x0, x1, y, items, h=2.3):
        for i, t in enumerate(items):
            for j, ln in enumerate(wrap_tok("%d. %s" % (i + 1, t), h, (x1 - x0 - 6) / 1.08, tw)):
                T(ln if j == 0 else "   " + ln, x0, y, h)
                y -= h * 1.6
            y -= h * 0.4
        return y

    fdall = D["floors"]

    def room_of(b):
        fd_ = fdall.get(b["key"], {}).get("fd")
        if not fd_:
            return "屋面"
        best = None
        for r_ in fd_["rooms"]:
            for q_ in r_.get("rects") or []:
                if q_[0] <= b["pos"][0] <= q_[2] and q_[1] <= b["pos"][1] <= q_[3]:
                    a_ = (q_[2] - q_[0]) * (q_[3] - q_[1])
                    if best is None or a_ < best[0]:
                        best = (a_, r_["name"])
        return best[1] if best else {"26栋1F": "注塑车间", "28栋1F": "仓库"}.get(b["key"], "车间 / 通道")
    moved_ids = set(m_[0] for m_ in D["moved"])
    for k in range(n_ins):
        x0, y0, x1, y1 = sheet(*sheets[ext_no0 + k][:2])
        T("配电箱安装表" + ("（%s）" % cn[k] if n_ins > 1 else ""), (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
        rows = [[b["id"], short_name(b["name"]), b["key"].replace("楼顶", "屋面"), room_of(b), "%.2f" % b["pos"][0], "%.2f" % b["pos"][1], b["mount"], b["size"], b["ip"], "%d" % b["ways"],
                 b["meter"], "；".join(t_ for t_ in ("位置比第一版挪过" if b["id"] in moved_ids else "", b["note"] or "") if t_)] for b in ins_rows[k * INS_PER:(k + 1) * INS_PER]]
        yb = tbl(x0, x1, y1 - 9, ["配电箱", "用途", "楼层", "所在房间", "lx m", "ly m", "安装方式", "参考尺寸 宽×高×深", "防护等级", "回路数（含备用）", "电表", "备注"],
                 [20, 62, 15, 36, 12, 12, 44, 30, 22, 18, 62, 70], rows, rh=min(6.2, (y1 - 9 - y0 - 16) / (len(rows) + 1.0)), left=(1, 3, 6, 10, 11))
        T("位置 = 楼内坐标（lx 从西外墙内边起，ly 从南外墙内边起），是建议位置，现场按柱、墙和设备定位，箱前留不小于 0.8 m 的操作距离。安装方式、尺寸、防护等级是建议值，以箱厂深化图为准；"
          "洁净区内的箱用嵌墙或密闭型、表面平整。", x0, yb - 4.5, 2.2, maxw=x1 - x0)
        T("电表：每只箱进线一只多功能电表（柱边箱除外）；产线、注塑机主机、充磁机共 %d 路出线另加导轨电能表（我方供），回路见各箱系统图；照明、空调按层计，出线不再分表。"
          % MT["n_rail"], x0, yb - 8.2, 2.2, maxw=x1 - x0)
    # ---- 桥架、线管、电表、接地和验收要求
    x0, y0, x1, y1 = sheet(*sheets[ext_no0 + n_ins][:2])
    T("桥架、线管、电表、接地和验收要求", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    rows = []
    for key in ORDER:
        sections = list(tray_sections(key, boxes))
        a, b, tray, used, area, bot = max(sections, key=lambda r: r[4])
        tops = sorted(set((z, z + TRAY_SUPPORT + sz[1]) for _,_,sz,_,_,z in sections))
        levels = sorted(set(z for z,_ in tops))
        hgt = M.HEIGHTS[key]
        rows.append([key, "%d 路" % len(used), "%.0f" % area, "%d × %d" % tray,
                     "%d / %d" % hgt[1:], " / ".join(map(str, levels)),
                     " / ".join(str(max(t for z,t in tops if z==lo)) for lo in levels),
                     tray_note(key) + "，竖向通道另计，箱前保留操作面"])
    yb = tbl(x0, x1, y1 - 9, ["楼层", "最密段干线", "电缆外径面积 mm²", "该段桥架 宽×高", "主梁底 / 副梁底", "横担底 H", "各标高最高架顶 H", "分区及敷设"],
             [16, 26, 28, 28, 30, 34, 34, 150], rows, rh=6.2, left=(7,))
    yb = para(x0, x1, yb - 5, [
        "按各段共架电缆外径面积合计及 40% 占用率初选。热镀锌槽式桥架带盖，订货前按实际内空、载流量及弯曲半径核算。"
        "H 自完成面至横担底，横担按 40，桥架上方预留 300。吊顶内沿梁间布置，避开轨道吊杆。行车跨内、货架上方不得降低。",
        "桥架支吊架：GB 50303-2015 第 11.2.3 条，设计无要求时水平安装的支架间距宜为 1.5～3.0 m，垂直安装不应大于 2 m；用金属吊架时圆钢直径不得小于 8 mm 并设防晃支架，分支处或端部 0.3～0.5 m 处设固定支架。"
        "本工程水平段按不大于 2 m 设。第 11.2.1 条：钢制桥架直线段超过 30 m 设伸缩节，跨变形缝处设补偿装置。穿防火墙、楼板处用防火堵料封堵。强电桥架和弱电线槽分开敷设，间距按弱电设计的要求。",
        "桥架接地：GB 50303-2015 第 11.1.1 条（现行强制依据是 GB 55024-2022 第 8.7.1 条），全长不大于 30 m 时不应少于 2 处与保护导体可靠连接，大于 30 m 时每隔 20～30 m 增加一个连接点，起始端和终点端均应可靠接地；"
        "非镀锌桥架连接板的两端跨接保护联结导体；镀锌桥架不跨接时，连接板每端不应少于 2 个带防松螺帽或防松垫圈的固定螺栓。",
        "线管：末端回路从桥架或箱出来以后穿金属管（JDG 或镀锌钢管）。GB 50054-2011 第 7.2.14 条：金属导管内导线的总截面积不宜超过管内截面积的 40%。管径参考（按 40% 估的，以所选电缆的实际外径核）："
        "3 × 2.5、3 × 4 穿 DN20；5 × 2.5、5 × 4、3 × 6 穿 DN25；5 × 6 穿 DN32；5 × 10 穿 DN40；5 × 16 穿 DN50；25 平方毫米及以上的不穿管，走桥架到设备附近再用金属软管接设备。",
        "线管固定和连接：GB 50303-2015 第 12.2.6 条，明配导管在距终端、弯头中点或箱柜边缘 150～500 mm 内设固定管卡，中间直线段管卡最大间距（表 12.2.6）——壁厚不大于 2 mm 的钢导管 DN15～20 为 1.0 m、DN25～32 为 1.5 m、DN40～50 为 2.0 m；"
        "壁厚大于 2 mm 的钢导管依次为 1.5、2.0、2.5 m，DN65 以上 3.5 m。第 12.2.8 条：接设备的柔性导管长度，动力工程不宜大于 0.8 m，照明工程不宜大于 1.2 m，柔性导管不应做保护导体的接续导体。"
        "第 12.1.1、12.1.2 条：金属导管应与保护导体可靠连接；镀锌钢导管不得熔焊，连接处两端用专用接地卡固定保护联结导体（铜芯软导线，截面积不应小于 4 平方毫米）；钢导管不得对口熔焊。",
        "敷设位置：插座回路的线管沿墙暗敷或明敷到插座；车间设备的线管从桥架沿柱下到 0.3 m 以上再接设备，不在地面明敷；洁净区内的线管走吊顶上或墙板内" + ("。26栋一层注塑区不吊顶，线管贴梁、板明敷，接口密封" if D["cz26"]["none"] else "") + "，穿墙板处密封。",
        "照明回路：GB/T 50034-2024 第 7.2.2 条（GB 50034-2013 已废止），正常照明单相分支回路的电流不宜大于 16 A，所接光源数或 LED 灯具数不宜超过 25 个，插座不宜和照明灯接在同一分支回路；第 7.2.7 条：室内照明分支线截面不应小于 1.5 平方毫米。"
        "本套照明回路每路不超过 1.5 kW（72 W 的灯约 20 盏），分支线 2.5 平方毫米，照明、插座分开回路。",
        "配电箱安装：GB 50303-2015 第 5.2.5 条，箱柜应安装牢固，不应设置在水管的正下方，垂直度允许偏差不应大于 1.5‰；第 5.1.12 条：箱内宜分别设 N、PE 汇流排，同一端子不应连接不同回路的 N 或 PE；"
        "第 5.2.10 条：箱内回路编号应齐全、标识应正确，箱体用不燃材料；第 5.1.1 条：装有电器的可开启门和框架的接地端子之间用截面积不小于 4 平方毫米的黄绿色铜芯软导线连接。"
        "GB 55024-2022 第 8.4.3 条：室外落地式配电箱（柜）安装在高出地坪不小于 200 mm 的底座上，配电箱不应设在水管接头的下方。安装高度规范没有固定数值（按设计），安装表里的底边距地高度是本套的建议值。",
        "电表：每只配电箱进线设一只多功能电表（电压、电流、有功电能，带 RS485），柱边分箱不单设；产线、注塑机主机、充磁机共 %d 路出线另加导轨电能表（每路经 3 只开口互感器接入，表和互感器我方供），"
        "各箱系统图上已逐只标明；照明、空调按层计，出线不再分表。表位、低压柜总表和通信见 %s 附注、%s。" % (MT["n_rail"], sheets[ext_no0 + n_ins + 1][0], NO_WT),
        "接地和防雷：TN-S 系统，PE 线和 N 线从电房起分开，不得混接；所有配电箱、桥架、线管、设备金属外壳接 PE。车间设总等电位或局部等电位端子箱，注塑机、行车轨道、金属风管、给水管就近接入。"
        "接地装置利用原建筑的，接地电阻和等电位连接的导通要实测，数值要求由电气设计给。每只箱进线并联浪涌保护器（见系统图）；屋面设备的金属外壳和支架接屋面防雷装置。",
        "送电前要做的：GB 55024-2022 第 9.4.1 条，布线工程施工后必须进行回路的绝缘电阻检测；GB 50303-2015 第 17.1.2 条：500 V 及以下的回路用 500 V 直流测，线间和线对地间的绝缘电阻不应小于 0.5 MΩ；"
        "第 5.1.9 条：剩余电流动作保护器在施加额定剩余动作电流的情况下测动作时间（规范的检查数量是每只箱不少于 1 个，本工程要求每只保护器都测）；第 5.1.8 条：末端回路测接地故障回路阻抗。"
        "另外核对相序、开关整定值和回路标识，通电后测三相电流平衡和箱内温升。记录交业主存档。",
        "线边电源箱、机边辅机箱、注塑机和行车的就地隔离开关：由设备供货方随设备配，本套只把电源送到这些箱的进线端；位置随设备，进线开关和电缆见各配电箱系统图。老化架用的 AC 110 V 由老化设备自带的变压器 / 电源提供。",
        "以上条文和数值是 2026-12-16 从消防规范网转载的规范原文查的，多数只有一处来源，表 12.2.6 是看图抄的；GB 50303-2015 的强制性条文已由 GB 55024-2022 取代。定稿前由电气设计单位对照正式文本核对。",
    ], h=2.25)
    for k, (nm, recs_k) in enumerate(more):                     # 照明平面图、插座平面图的说明（各平面图右下角指到这张）
        seen = []
        for r in recs_k:
            for t in r["notes"]:
                if t not in seen:
                    seen.append(t)
        if seen and nm == "照明平面图":
            seen.insert(3, "各层开关数（本图 / 匠芯开关连线图 / 其中位置照用匠芯的）：" + "，".join(
                "%s %d / %d / %d" % (k_, len(q_["switches"]), q_.get("jx_total", 0), q_.get("n_jx", 0)) for k_, q_ in D["lights"].items()) + "。")
        if seen:
            i0 = plan_no0 + (k + 1) * len(ORDER)
            T("%s说明（%s～%s）" % (nm, sheets[i0][0], sheets[i0 + len(ORDER) - 1][0]), x0, yb - 3.0, 3.0)
            yb = para(x0, x1, yb - 7.5, seen, h=2.05)
    # ---- 主要设备材料表
    x0, y0, x1, y1 = sheet(*sheets[ext_no0 + n_ins + 1][:2])
    T("主要设备材料表（按图示统计，给报价和备料用）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    mrows = materials(D)
    half = int(math.ceil(len(mrows) / 2.0))
    wcol = (x1 - x0 - 6) / 2.0
    ybs = []
    for k, part in enumerate((mrows[:half], mrows[half:])):
        xa = x0 + k * (wcol + 6)
        ybs.append(tbl(xa, xa + wcol, y1 - 9, ["序号", "名称", "规格", "单位", "数量", "备注"], [9, 34, 58, 9, 12, 64], [[str(k * half + i + 1)] + m_ for i, m_ in enumerate(part)],
                       rh=min(5.8, (y1 - 9 - y0 - 34) / (half + 1.0)), left=(1, 2, 5)) if part else y1 - 9)
    T("干线电缆长度 = 各箱进线的估算长度之和（按箱的位置估，含 10% 余量和每端 3 m）。末端回路的电缆、线管、桥架、接线端子、支吊架由投标方按图和现场计量。带「待厂家」「待选型」的回路开关电缆是预留规格。", x0, min(ybs) - 4.5, 2.2, maxw=x1 - x0)
    T("计量附注（2026-12-17，按同事的《计量补充》）", x0, min(ybs) - 9.5, 2.6, lay="电-计量")
    para(x0, x1, min(ybs) - 14.0, [
        "表位：%s「电表」条所列 %d 只箱，加导轨表的每路留 4 模数（72 mm）导轨位和 3 只开口互感器位，箱顶开 Φ16 天线孔；配电箱安装表的箱体尺寸是参考值，箱厂深化时按加表位后的元件复核。"
        % (sheets[ext_no0 + n_ins][0], len(MT["rail_boxes"])),
        "通信：两栋一层电房各放一台采集网关，旁边留 220 V 插座（已在本栋 1F 照明配电箱预留回路）。RS485 用 RVSP 2×1.0，一只箱接一只箱串过去、不分叉，末端接 120 Ω 电阻，屏蔽层只在网关端接地；"
        "跟电力桥架走，同槽时加隔板，桥架到箱穿管。分几条、怎么走见我方《计量施工预留清单》；参考分法（每层一条，每条不超过 32 只表）见 %s。" % NO_WT,
        "电房低压柜：两栋总进线各留一只多功能电表（面板式 96×96，开孔 92×92）、3 只计量电流互感器（二次 5 A）和试验接线盒的位置。"], h=2.1)

    # ---- 照度估算表（12-16）
    import elec_points as EP
    x0, y0, x1, y1 = sheet(*sheets[ext_no0 + n_ins + 2][:2])
    T("照度估算表（利用系数法；按协调后灯位，不够的房间补灯）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    wcol = (x1 - x0 - 6) / 2.0
    ybs = []
    for k, bld in enumerate(("26栋", "28栋")):
        lrows = []
        for key in ORDER:
            if not key.startswith(bld):
                continue
            for q in D["lights"][key].get("lux") or []:
                lrows.append(["%s %s" % (key[3:], "公共区" if q["room"] == EP.PUBLIC else q["room"]), q["kind"], "%.0f" % q["area"], "%.2f" % q["ri"], "%.2f" % q["u"], "%d" % q["n0"], "%d" % q["e0"],
                              "%d" % q["e_std"], ("+%d" % q["n_add"]) if q["n_add"] else "—", "%d" % q["e1"], ("%d W" % q["w_each"]) if q.get("w_each") else "—",
                              "%.1f / %s%s" % (q["lpd"], ("%g" % q["lpd_lim"]) if q.get("lpd_lim") else "", " 超" if q.get("over") else "")])
        xa = x0 + k * (wcol + 6)
        ybs.append(tbl(xa, xa + wcol, y1 - 10, ["%s 楼层 房间" % bld, "按什么场所", "面积 ㎡", "室形指数", "利用系数", "原有灯", "原照度 lx", "标准 lx", "补灯", "补后 lx", "每盏约需", "功率密度 / 限值"],
                       [40, 30, 10, 10, 10, 9, 11, 10, 8, 11, 11, 21], lrows, rh=min(4.8, (y1 - 10 - y0 - 62) / (len(lrows) + 1.0)), hh=1.9, left=(0, 1)))
    para(x0, x1, min(ybs) - 5.0, EP.LUX_SRC, h=2.1)

    # ---------------------------------------------------------------- 12-17 同事的计量补充：水电计量系统图、电表清单、水表清单和附注
    def dash(pts, lay="电-通讯", on=2.4, off=1.2):
        """虚线逐段画（不靠线型，转 PDF 也是虚线）"""
        for (ax, ay), (bx_, by_) in zip(pts, pts[1:]):
            dl = math.hypot(bx_ - ax, by_ - ay)
            if dl < 1e-6:
                continue
            ux, uy = (bx_ - ax) / dl, (by_ - ay) / dl
            s_ = 0.0
            while s_ < dl:
                e_ = min(dl, s_ + on)
                msp.add_line((ax + ux * s_, ay + uy * s_), (ax + ux * e_, ay + uy * e_), dxfattribs=dict(layer=lay))
                s_ = e_ + off

    def valve_s(x, y):
        L([(x - 1.5, y - 1.0), (x + 1.5, y + 1.0), (x + 1.5, y - 1.0), (x - 1.5, y + 1.0)], "电-水表", True)

    def wmeter(x, y):
        msp.add_circle((x, y), 2.0, dxfattribs=dict(layer="电-水表"))
        T("M", x, y, 1.8, TA.MIDDLE_CENTER, "电-水表")

    def emeter(x, y, lab, txt="PM"):
        R(x - 5, y - 2.2, x + 5, y + 2.2, "电-计量")
        T(txt, x, y, 2.0, TA.MIDDLE_CENTER, "电-计量")
        T(lab, x, y + 3.7, 1.8, TA.MIDDLE_CENTER, "电-计量")

    EL = MT["elec"]
    x0, y0, x1, y1 = sheet(*sheets[i_mt][:2])
    T("水电计量系统图（每只箱进线多功能电表，产线、注塑机主机、充磁机导轨电能表，电房总进线表；水表无线）", (x0 + x1) / 2, y1 - 3, 4.2, TA.MIDDLE_CENTER, maxw=x1 - x0)
    FLV = ["楼顶", "3F", "2F", "1F"]
    top_, bot_ = y1 - 19, y0 + 30
    hb = (top_ - bot_) / 4.0
    pw = (x1 - x0 - 8) / 2.0
    for k, bld in enumerate(("26栋", "28栋")):
        px0 = x0 + k * (pw + 8)
        px1 = px0 + pw
        T(bld, px0 + pw / 2, top_ + 4.2, 3.4, TA.MIDDLE_CENTER, "电-箱")
        tops = OrderedDict((e["floor"], e) for e in EL if e["bld"] == bld and e.get("top"))
        wsl = [m for m in MT["water"] if m["bld"] == bld]
        rids = sorted(set(m["riser"] for m in wsl if m["riser"]))
        ytop = dict((f, top_ - i * hb) for i, f in enumerate(FLV))
        R(px0, bot_, px1, top_, "电-分层")
        for f in FLV:
            L([(px0, ytop[f] - hb), (px1, ytop[f] - hb)], "电-分层")
            T(CN_FLOOR[f], px0 + 1, ytop[f] - 1.8, 2.8, TA.TOP_LEFT)

        def yrow(f):
            return ytop[f] - 14.0
        yb1 = ytop["1F"] - hb
        xe, xb0, xb1 = px0 + 19, px0 + 44, px0 + 94                # 干线竖线、楼层总箱框
        # 电房：低压柜总进线表、采集网关
        R(px0 + 6, yb1 + 15, px0 + 32, yb1 + 29, "电-箱")
        for j, s_ in enumerate(("%s 1F 电房" % bld, "低压柜（现有）", "出线 %d 路（每层一路）" % len(tops))):
            T(s_, px0 + 19, yb1 + 26.6 - j * 3.4, 1.9, TA.MIDDLE_CENTER, maxw=24)
        zb = next(e for e in EL if e["bld"] == bld and e["kind"] == "main")
        R(px0 + 10, yb1 + 15.8, px0 + 16, yb1 + 17.8, "电-计量")
        T("PM", px0 + 13, yb1 + 16.8, 1.2, TA.MIDDLE_CENTER, "电-计量")
        T("总进线表 %s" % zb["id"], px0 + 17, yb1 + 16.8, 1.5, TA.MIDDLE_LEFT, "电-计量", maxw=14.5)
        gw = MT["gws"][bld]
        R(px0 + 6, yb1 + 2.5, px0 + 32, yb1 + 12.5, "电-箱")
        T("%s 采集网关" % gw["id"], px0 + 19, yb1 + 10.2, 1.9, TA.MIDDLE_CENTER, maxw=24)
        T("4 路 RS485＋4G", px0 + 19, yb1 + 7.2, 1.7, TA.MIDDLE_CENTER, "电-表格", maxw=24)
        T("在电房内，旁留 220 V 插座", px0 + 19, yb1 + 4.3, 1.5, TA.MIDDLE_CENTER, "电-表格", maxw=24)
        ye_top = max(yrow(f) for f in tops)
        L([(xe, yb1 + 29), (xe, ye_top)], "电-母线")
        t_ = msp.add_text("各层干线（每层一路电缆）", height=1.9, dxfattribs=dict(layer="电-表格", style="RT_HEI", width=0.8, rotation=90))
        t_.set_placement((xe - 1.4, yb1 + 31), align=TA.BOTTOM_LEFT)
        for f, e in tops.items():
            y = yrow(f)
            b = boxes[e["box"]]
            xm = (xe + xb0) / 2.0
            msp.add_circle((xe, y), 0.6, dxfattribs=dict(layer="电-母线"))
            L([(xe, y), (xm - 5, y)], "电-母线")
            L([(xm + 5, y), (xb0, y)], "电-母线")
            emeter(xm, y, "屋面公用" if f == "楼顶" else "本层用电")
            T(e["ct"].replace("，随箱配", ""), xm, y - 3.7, 1.6, TA.MIDDLE_CENTER, "电-表格", maxw=14)
            R(xb0, y - 6, xb1, y + 6, "电-箱")
            T("%s  %s" % (b["id"], short_name(b["name"])), xb0 + 1.5, y + 3.0, 2.1, TA.MIDDLE_LEFT, maxw=xb1 - xb0 - 3)
            fl_ = ("3F", "楼顶") if f == "3F" and bld == "26栋" else (f,)
            nb = sum(1 for q in EL if q["bld"] == bld and q["floor"] == f and q["kind"] == "box")
            rl = [q for q in EL if q["bld"] == bld and q["floor"] == f and q["kind"] == "rail"]
            cnt = OrderedDict((nm, sum(q["n"] for q in rl if q["obj"].startswith(nm) or (nm == "充磁机" and "充磁机" in q["obj"]))) for nm in ("产线", "注塑机", "充磁机"))
            T("本层箱进线表 %d 只（含本箱）" % nb, xb0 + 1.5, y - 0.4, 1.8, TA.MIDDLE_LEFT, "电-表格", maxw=xb1 - xb0 - 3)
            T(("导轨表 %d 只：%s" % (sum(cnt.values()), "、".join("%s %d" % (k_, v_) for k_, v_ in cnt.items() if v_))) if rl else "导轨表：无", xb0 + 1.5, y - 3.6, 1.7, TA.MIDDLE_LEFT,
              "电-计量" if rl else "电-表格", maxw=xb1 - xb0 - 3)
        for f in FLV:                                            # 每层的统计口径
            st = MT["stat"].get(bld + f)
            if not st:
                T("（没有计量点）", xb0, yrow(f), 2.0, TA.MIDDLE_LEFT, "电-表格")
                continue
            te, tw_ = stat_txt(bld + f, st)
            T(te, xb0, yrow(f) - 9.0, 1.9, TA.MIDDLE_LEFT, "电-计量", maxw=52)
            T(tw_, xb0, yrow(f) - 12.0, 1.9, TA.MIDDLE_LEFT, "电-水表", maxw=52)
        # RS485：网关 → 每层一条（参考分法），一只箱接一只箱串过去
        for i_b, bus in enumerate([b_ for b_ in MT["buses"] if b_["bld"] == bld]):
            f0 = bus["floors"][0]
            xv = xb1 + 3 + i_b * 2.2
            yp = yb1 + 4.0 + i_b * 2.6
            dash([(px0 + 32, yp), (xv, yp), (xv, yrow(f0))])
            dash([(xb1, yrow(f0)), (xv, yrow(f0))])
            T(str(i_b + 1), px0 + 32.6, yp + 0.3, 1.4, TA.BOTTOM_LEFT, "电-通讯")
            if "楼顶" in bus["floors"] and "楼顶" in tops:
                dash([(xv, yrow(f0)), (xv, yrow("楼顶"))])
                dash([(xb1, yrow("楼顶")), (xv, yrow("楼顶"))])
        # 给水：一层干管、立管、每层支管上的水表（无线，不接线）
        xw = dict((rid, px0 + 108 + j * 24) for j, rid in enumerate(rids))
        yw = yb1 + 21
        L([(min(xw.values()) - 3, yw), (px1 - 2, yw)], "电-水表")
        T("接入户主管", px1 - 2, yw + 1.0, 1.6, TA.BOTTOM_RIGHT, "电-表格")
        tm = next(m for m in wsl if m["total"])
        xt_ = px1 - 16
        valve_s(xt_ - 6, yw)
        wmeter(xt_, yw)
        T("%s DN%d" % (tm["id"], tm["dn"]), xt_ - 3, yw - 3.8, 1.6, TA.MIDDLE_RIGHT, "电-水表", maxw=22)
        T("进楼总表（总阀后）", xt_ - 3, yw - 6.2, 1.5, TA.MIDDLE_RIGHT, "电-表格")
        for rid, x_ in xw.items():
            ms = [m for m in wsl if m["riser"] == rid]
            yr = max(yrow(m["floor"]) for m in ms) + 3.0
            L([(x_, yw), (x_, yr)], "电-水表")
            msp.add_circle((x_, yw), 0.6, dxfattribs=dict(layer="电-水表"))
            T(rid[3:], x_, yr + 1.0, 1.9, TA.BOTTOM_CENTER, "电-水表")
            for m in ms:
                y = yrow(m["floor"])
                mx = x_ + 10.5
                msp.add_circle((x_, y), 0.6, dxfattribs=dict(layer="电-水表"))
                L([(x_, y), (mx - 2, y)], "电-水表")
                valve_s(x_ + 4.5, y)
                wmeter(mx, y)
                L([(mx + 2, y), (x_ + 16, y)], "电-水表")
                L([(x_ + 14.6, y + 0.8), (x_ + 16, y), (x_ + 14.6, y - 0.8)], "电-水表")
                T("%s DN%d" % (m["id"], m["dn"]), x_ + 1.0, y - 4.0, 1.5, TA.MIDDLE_LEFT, "电-水表", maxw=17)
                sc = "、".join(p["name"].split("（")[0] for p in m["pts"])
                T(sc if len(sc) <= 14 else sc[:13] + "…", x_ + 1.0, y - 6.4, 1.4, TA.MIDDLE_LEFT, "电-表格", maxw=17)
    # 图例和说明
    ly = bot_ - 5.5
    emeter(x0 + 8, ly, "")
    T("多功能电表（楼层总箱进线 = 本层用电）", x0 + 15, ly, 2.0, TA.MIDDLE_LEFT)
    wmeter(x0 + 92, ly)
    T("远传水表（无线，不布线、不接电）", x0 + 96, ly, 2.0, TA.MIDDLE_LEFT)
    valve_s(x0 + 160, ly)
    T("阀门", x0 + 164, ly, 2.0, TA.MIDDLE_LEFT)
    dash([(x0 + 180, ly), (x0 + 195, ly)])
    T("RS485（参考分法：每层一条，一只箱接一只箱串过去；数字 = 网关端口）", x0 + 197, ly, 2.0, TA.MIDDLE_LEFT)
    L([(x0 + 305, ly), (x0 + 318, ly)], "电-母线")
    T("干线", x0 + 320, ly, 2.0, TA.MIDDLE_LEFT)
    L([(x0 + 335, ly), (x0 + 348, ly)], "电-水表")
    T("给水管", x0 + 350, ly, 2.0, TA.MIDDLE_LEFT)
    notes = [
        "电（同事的《计量补充》）：每只配电箱进线一只多功能电表（柱边箱除外），共 %d 只；产线、注塑机主机、充磁机共 %d 路出线另加导轨电能表（经 3 只开口互感器，4G＋RS485），"
        "在 %d 只箱里；两栋电房低压柜总进线各一只。每只表的位置、计量对象见 %s，各箱系统图上逐只标了 PM / kWh。照明、空调按层计，出线不再分表。" % (MT["n_box"], MT["n_rail"], len(MT["rail_boxes"]), NO_EL),
        "统计口径：每层用电 = 本层楼层总箱的进线表；每台注塑机、每条产线、充磁机看各自的导轨表；每层用水 = 本层各分表之和（JL-2 不装表，更衣洗手台、吧台的用水计在总表和分表之差里）。"
        "26栋屋面的空压机、冷却水用电和冷却塔补水是给一层注塑用的公用部分，单列。",
        "本图是示意，楼层高度不按比例。水表我方供（无线远传），装修公司装，装在各层 JL-1（28栋另有 JL-3 三层）支管起点阀门后，做法见水施；通信线、网关、附注见 %s。" % NO_WT]
    yy_ = ly - 5.0
    for t_n in notes:
        for ln in wrap_tok(t_n, 2.1, x1 - x0 - 2, tw):
            T(ln, x0, yy_, 2.1)
            yy_ -= 3.1
    # ---- 电表清单
    x0, y0, x1, y1 = sheet(*sheets[i_mt + 1][:2])
    T("电表清单（多功能电表 %d 只 + 导轨电能表 %d 只 + 低压柜总进线 %d 只）" % (MT["n_box"], MT["n_rail"], MT["n_main"]), (x0 + x1) / 2, y1 - 3, 4.4, TA.MIDDLE_CENTER)
    erows = [[e["id"], e["bld"] + CN_FLOOR[e["floor"]], e["obj"], e["typ"], e["ct"], "%s-%d" % (e["bus"], e["addr"])] for e in EL]
    half_e = int(math.ceil(len(erows) / 2.0))
    wcol = (x1 - x0 - 6) / 2.0
    rh_e = min(5.2, (y1 - 10 - y0 - 8) / (half_e + 1.0))
    ybs = []
    for k, part in enumerate((erows[:half_e], erows[half_e:])):
        xa = x0 + k * (wcol + 6)
        ybs.append(tbl(xa, xa + wcol, y1 - 9, ["表号", "楼层", "计量对象", "表型", "互感器", "总线-地址"], [22, 14, 62, 28, 26, 16], part, rh=rh_e, hh=min(1.9, rh_e * 0.42), left=(0, 2, 3, 4))
                   if part else y1 - 9)
    T("表号 = 配电箱号（进线多功能电表）或 配电箱号-回路号（导轨电能表）；ZB = 电房低压柜总进线。总线-地址按参考分法（每层一条）排的，以施工单位的《计量施工预留清单》为准。", x0, min(ybs) - 3.5, 2.0, maxw=x1 - x0)
    # ---- 水表清单、计量通信和附注
    x0, y0, x1, y1 = sheet(*sheets[i_mt + 2][:2])
    T("水表清单、计量通信和附注", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    wl = (x1 - x0 - 6) * 0.5
    xa, xb_ = x0, x0 + wl + 6
    T("一、RS485 通信（参考分法：每层一条，每条不超过 32 只表；网关在一层电房）", xa, y1 - 10, 2.6, TA.MIDDLE_LEFT, "电-箱", maxw=wl)
    brows = [[b_["id"], b_["name"], "、".join(b_["boxes"]), "%d" % b_["n"], "%d" % b_["len"], b_["cable"]] for b_ in MT["buses"]]
    yl = tbl(xa, xa + wl, y1 - 13, ["总线", "楼层", "串接的箱（顺序）", "表数", "估长 m", "线材"], [14, 16, 92, 9, 11, 20], brows, rh=8.6, hh=1.8, left=(2,))
    T("二、各层用电、用水怎么算", xa, yl - 5, 2.6, TA.MIDDLE_LEFT, "电-箱")
    srows = [[k_[:3] + CN_FLOOR[k_[3:]], (" + ".join(st["e"]) + " 进线表") if st["e"] else "—", " + ".join(st["w"]) or "—"] for k_, st in MT["stat"].items()]
    yl = tbl(xa, xa + wl, yl - 8, ["楼层", "用电 =", "用水 ="], [18, 40, 84], srows, rh=5.4, hh=1.9, left=(1, 2))
    nw = sum(1 for m in MT["water"] if not m["total"])
    T("三、水表（%d 块：楼层分表 %d、进楼总表 %d；无线远传，我方供，装修公司装）" % (len(MT["water"]), nw, len(MT["water"]) - nw), xb_, y1 - 10, 2.6, TA.MIDDLE_LEFT, "电-箱", maxw=wl)
    wrows = [[m["id"], m["bld"] + CN_FLOOR[m["floor"]], m["riser"][3:] if m["riser"] else "入户", "本栋全部（进楼总阀后）" if m["total"] else "、".join(p["name"] for p in m["pts"]),
              "%.2f" % m["q"], "DN%d" % m["dn"]] for m in MT["water"]]
    yr = tbl(xb_, x1, y1 - 13, ["表号", "楼层", "立管", "计量范围（用水点）", "设计流量 L/s", "表口径"], [24, 15, 10, 80, 15, 12], wrows, rh=6.0, hh=1.9, left=(3,))
    T("JL-2（西南楼梯间立管：更衣洗手台、吧台）不装表。", xb_, yr - 3.5, 1.9, TA.MIDDLE_LEFT, "电-表格", maxw=wl)
    para(x0, x1, min(yl, yr - 6) - 6, [
        "表位：%s「电表」条所列 %d 只箱，加导轨表的每路留 4 模数（72 mm）导轨位和 3 只开口互感器位，箱顶开 Φ16 天线孔；配电箱安装表的箱体尺寸是参考值，箱厂深化时按加表位后的元件复核。"
        % (sheets[ext_no0 + n_ins][0], len(MT["rail_boxes"])),
        "通信：两栋一层电房各放一台采集网关，旁边留 220 V 插座（已在本栋 1F 照明配电箱预留回路）。RS485 用 RVSP 2×1.0，一只箱接一只箱串过去、不分叉，末端接 120 Ω 电阻，屏蔽层只在网关端接地；"
        "跟电力桥架走，同槽时加隔板，桥架到箱穿管。分几条、怎么走见我方《计量施工预留清单》；上表是参考分法，长度按楼内坐标估，订货以实测为准。",
        "电房低压柜：两栋总进线各留一只多功能电表（面板式 96×96，开孔 92×92）、3 只计量电流互感器（二次 5 A）和试验接线盒的位置。",
        "水表：表装在支管起点阀门后面，本层卫生间、茶水间、实验室的管都从表后接，不另从立管上开口；明装，不封进吊顶、不埋地，两端用活接，表前后留直管段；试压、冲洗时先装短管，冲洗干净再装表。"
        "表位不布线、不接电，装之前在表位看一下手机有没有信号，没有的告诉我方。做法见水施说明第七节和安装要求第五节。",
        "依据：GB 17167-2025《用能单位能源计量器具配备和管理通则》（2026-02-01 实施）——主要次级用能单位电力 ≥ 10 kW、单台主要用能设备 ≥ 100 kW 应配能源计量器具，"
        "配备率进出用能单位 100%、主要次级用能单位 100%、主要用能设备 95%；380 V 电能计量 1.0 级，次级单位和设备的表可低一级；宜配具有自动采集和远传功能的智能表。"], h=2.1)

    import dxf_view
    dxf_view.fit_view(doc)
    doc.saveas(path + ".tmp")
    ezdxf.readfile(path + ".tmp")
    os.replace(path + ".tmp", path)
    return frames, sheets


# ============================================================================================ 计量（12-16 第三版每层一路主干；12-17 用户「完全按照同事的来」）
# 同事的《计量补充》（12-16 晚，基于 17:22 那版图）：
#   电：每只配电箱进线一只多功能电表（柱边箱除外）；产线整线电源、注塑机主机、充磁机出线另加导轨电能表（三相，经 3 只开口互感器，4G＋RS485，表和互感器我方供）；
#       两栋电房低压柜总进线各一只多功能电表（面板式）；两栋一层电房各一台采集网关（4 路 RS485＋4G），旁边留 220 V 插座；
#       RS485 用 RVSP 2×1.0，一只箱接一只箱串过去、不分叉。同事说分几条见他们的《计量施工预留清单》（没给），这里按每层一条列参考分法（每条不超过 32 只表）。
#   水：make_water_system.floor_meters（每栋进楼总阀后一块，JL-1 每层支管，28栋 JL-3 三层；JL-2 不装；无线远传，不布线、不接电）。
FLS4 = ("1F", "2F", "3F", "楼顶")
BUS_FLOORS = (("1F",), ("2F",), ("3F", "楼顶"))          # 参考分法：每层一条，屋面并进三层


def meter_design(D):
    if D.get("meter"):
        return D["meter"]
    import make_water_system as WS
    WD = WS.get_design()
    boxes, H = D["boxes"], D["M"].HEIGHTS

    def z(bld, f):
        return sum(H[bld + g][0] / 1000.0 for g in FLS4[:FLS4.index(f)])
    elec, buses, gws = [], [], OrderedDict()
    for bld in ("26栋", "28栋"):
        gws[bld] = dict(id="%s-JX" % bld[:2], pos=SRC_POS[bld])
        elec.append(dict(id="%s-ZB" % bld[:2], kind="main", bld=bld, floor="1F", box="1F 电房", obj="本栋低压柜总进线", typ="多功能电表（面板式 96×96）",
                         ct="计量互感器 × 3，二次 5 A", pos=SRC_POS[bld], z=0.0, n=1))
        for b in boxes.values():
            if b["bld"] != bld:
                continue
            if b["meter"].startswith("进线设"):
                elec.append(dict(id=b["id"], kind="box", bld=bld, floor=b["floor"], box=b["id"], obj="%s 进线" % short_name(b["name"]), typ="多功能电表（RS485）",
                                 ct=("%d/5 A，随箱配" % ct_of(b["in_"])) if b["in_"] > 63 else "直接接入", pos=b["pos"], z=z(bld, b["floor"]), n=1, top=b["parent"] == "电房"))
            for c in b["circuits"]:
                if c.get("rail"):
                    elec.append(dict(id="%s-%s" % (b["id"], no_txt(c)), kind="rail", bld=bld, floor=b["floor"], box=b["id"],
                                     obj=c["name"] + ((" × %d 路" % c["n"]) if c["n"] > 1 else ""), typ="导轨电能表（4G＋RS485）",
                                     ct="开口互感器 × 3%s" % ((" × %d" % c["n"]) if c["n"] > 1 else ""), pos=b["pos"], z=z(bld, b["floor"]), n=c["n"]))
        # RS485：网关在一层电房 → 竖向引上点 → 本层各箱，就近一只接一只；导轨表在箱里，跟着本箱
        for k_, fls in enumerate(BUS_FLOORS, 1):
            devs = [e for e in elec if e["bld"] == bld and e["floor"] in fls]
            if not devs:
                continue
            nodes = OrderedDict()
            for e in devs:
                nodes.setdefault(e["box"], []).append(e)
            cur = SRC_POS[bld] if fls[0] == "1F" else RISE[bld]
            zc = z(bld, fls[0])
            L_ = (abs(RISE[bld][0] - SRC_POS[bld][0]) + abs(RISE[bld][1] - SRC_POS[bld][1]) + zc) if fls[0] != "1F" else 0.0
            left = list(nodes)
            order = []
            if "1F 电房" in left:                                 # 低压柜总表就在网关旁边，排第一个
                left.remove("1F 电房")
                order.append("1F 电房")
            while left:
                nx = min(left, key=lambda i: abs(nodes[i][0]["pos"][0] - cur[0]) + abs(nodes[i][0]["pos"][1] - cur[1]) + abs(nodes[i][0]["z"] - zc))
                e0 = nodes[nx][0]
                L_ += abs(e0["pos"][0] - cur[0]) + abs(e0["pos"][1] - cur[1]) + abs(e0["z"] - zc)
                cur, zc = e0["pos"], e0["z"]
                left.remove(nx)
                order.append(nx)
            bid_ = "%s-%d" % (gws[bld]["id"], k_)
            addr, ids = 0, []
            for nd in order:
                for e in sorted(nodes[nd], key=lambda e: {"main": 0, "box": 1, "rail": 2}[e["kind"]]):
                    addr += 1
                    e["bus"], e["addr"] = bid_, addr
                    addr += e["n"] - 1
                    ids.append(e["id"])
            n_dev = sum(e["n"] for e in devs)
            buses.append(dict(id=bid_, bld=bld, floors=fls, name="%s RS485" % "、".join(CN_FLOOR[f] for f in fls), boxes=order, meters=ids, n=n_dev,
                              len=int(math.ceil(L_ * 1.1 + 3.0 * len(order))), cable="RVSP 2×1.0"))
    water = []
    for m in WS.floor_meters(WD):
        water.append(dict(m, z=z(m["bld"], m["floor"])))
    stat = OrderedDict()
    for bld in ("26栋", "28栋"):
        for f in FLS4:
            e = [x["id"] for x in elec if x["bld"] == bld and x["floor"] == f and x.get("top")]
            w = [x["id"] for x in water if x["bld"] == bld and x["floor"] == f and not x["total"]]
            if e or w:
                stat[bld + f] = dict(e=e, w=w)
    n_box = sum(1 for e in elec if e["kind"] == "box")
    n_rail = sum(e["n"] for e in elec if e["kind"] == "rail")
    rail_boxes = sorted(set(e["box"] for e in elec if e["kind"] == "rail"))
    D["meter"] = dict(elec=elec, water=water, buses=buses, gws=gws, stat=stat, n_box=n_box, n_rail=n_rail, rail_boxes=rail_boxes,
                      n_main=sum(1 for e in elec if e["kind"] == "main"))
    return D["meter"]


def stat_txt(key, st):
    e = ("本层用电 = %s 进线表" % " + ".join(st["e"])) if st["e"] else "本层用电：无单独计量"
    w = ("本层用水 = %s" % " + ".join(st["w"])) if st["w"] else "本层用水：没有装表的给水点"
    if key.endswith("楼顶"):
        e, w = e.replace("本层", "屋面公用"), w.replace("本层", "屋面公用")
    return e, w


def materials(D):
    """主要设备材料（按图示统计）→ [[名称, 规格, 单位, 数量, 备注]]"""
    boxes = D["boxes"]
    mrows = []
    cnt_box = defaultdict(int)
    for b in boxes.values():
        cnt_box[(b["size"], b["mount"].split("，")[0], b["ip"])] += 1
    for (sz, mt, ip), n in sorted(cnt_box.items()):
        mrows.append(["配电箱 / 柜", "%s，%s，%s" % (sz, mt, ip), "台", n, "元件见各箱系统图；含进线浪涌保护器、多功能电表"])
    cab = defaultdict(float)
    for b in boxes.values():
        cab[cable_txt(1, b["s"])] += b["len"] * b["nc"]
    for nm, L_ in sorted(cab.items(), key=lambda t: -t[1]):
        mrows.append(["干线电缆", nm, "m", int(round(L_)), "估算长度，订货以实测为准"])
    brk_cnt = defaultdict(int)
    n_rcd = 0
    for b in boxes.values():
        for c in b["circuits"]:
            if c.get("prot") or c.get("feeder"):
                continue
            brk_cnt["%d A %s" % (c["in_"], poles(c))] += c["n"]
            n_rcd += c["n"] if c.get("rcd") else 0
    for nm, n in sorted(brk_cnt.items(), key=lambda t: (int(t[0].split(" ")[0]), t[0])):
        mrows.append(["出线断路器", nm, "只", n, ""])
    mrows.append(["其中带剩余电流保护的", "30 mA（产线整线 100 mA）", "只", n_rcd, ""])
    mrows.append(["浪涌保护器 SPD", "T2", "套", len(boxes), "每只箱一套，带后备保护"])
    MT = meter_design(D)                                         # 12-17 用户「完全按照同事的来」：材料行照同事的《计量补充》
    mrows.append(["多功能电表", "带 RS485", "只", MT["n_box"], "每只箱进线一只（柱边箱除外）；63 A 以上随箱配互感器"])
    mrows.append(["导轨电能表", "三相，经互感器接入，4G＋RS485", "只", MT["n_rail"], "我方供；回路见各箱系统图"])
    mrows.append(["开口电流互感器", "配导轨电能表，每路 3 只", "只", 3 * MT["n_rail"], "我方供"])
    mrows.append(["多功能电表", "电房低压柜总进线，带 RS485", "只", MT["n_main"], "我方供；两栋各一只"])
    mrows.append(["计量电流互感器", "低压柜总进线，二次 5 A", "只", 3 * MT["n_main"], "我方供"])
    mrows.append(["通信线", "RVSP 2×1.0 屏蔽双绞线", "m", sum(b_["len"] for b_ in MT["buses"]), "估算长度，走法见附注 2"])
    mrows.append(["采集网关", "4 路 RS485＋4G", "台", len(MT["gws"]), "我方供；两栋一层电房各一台"])
    lights, socks = D.get("lights") or {}, D.get("socks") or {}
    wire = defaultdict(float)
    for LD in lights.values():
        for c in LD["circuits"]:
            wire[("照明支线", c["s"])] += c["len"]
    for SD in socks.values():
        for c in SD["circuits"]:
            wire[("插座支线", c["s"])] += c["len"]
    for (nm, sec), L_ in sorted(wire.items()):
        mrows.append([nm, "WDZ-BYJ-3×%g，穿 JDG%d" % (sec, 25 if sec >= 6 else 20), "m", int(round(L_)), "估算长度（每路从配电箱到最远一只），订货以实测为准"])
    sw = defaultdict(int)
    for LD in lights.values():
        for q in LD["switches"]:
            sw["照明开关箱（%d 路）" % q["gang"] if q["kind"] == "箱" else "%d 联开关" % q["gang"]] += 1
    for nm, n in sorted(sw.items()):
        mrows.append(["照明开关", nm, "只", n, "距地 1.3 m；位置见照明平面图"])
    sk = defaultdict(int)
    for SD in socks.values():
        for k_, v_ in SD["n_by"].items():
            sk[k_] += v_
    import elec_points as EP
    for k_, n in sorted(sk.items()):
        mrows.append(["插座", "%s 型：%s" % (k_, EP.SOCK_NAME.get(k_, k_)), "只", n, "照匠芯 11-30 插座布置图；位置见插座平面图"])
    return mrows


def write_xlsx(D, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    FONT = "微软雅黑"
    f_n, f_b, f_t, f_s = Font(name=FONT, size=10), Font(name=FONT, size=10, bold=True), Font(name=FONT, size=14, bold=True), Font(name=FONT, size=9, color="666666")
    thin = Side(style="thin", color="C9CCD1")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    fill_h, fill_a, fill_m = PatternFill("solid", fgColor="E8EAED"), PatternFill("solid", fgColor="FFF2B3"), PatternFill("solid", fgColor="E3F0FF")
    wrap_ = Alignment(wrap_text=True, vertical="top")
    wb = Workbook()
    ws = wb.active
    ws.title = "配电箱"
    ws["A1"] = "稔田厂区配电箱一览（%s）" % DATE
    ws["A1"].font = f_t
    ws["A2"] = "和《配电系统图（电施）》同一套数。开关、电缆按计算电流初选，须电气设计复核；长度是估算，订货以现场实测为准。黄色 = 含假设值或预留，蓝色 = 楼层动力总箱（= 下面各分箱之和）。"
    ws["A2"].font = f_s
    H = ["配电箱", "用途", "楼栋", "楼层", "上一级", "装机 Pe kW", "计算有功 Pjs kW", "cosφ", "计算电流 Ijs A", "进线开关", "进线电缆", "估算长度 m", "电压降 %", "出线回路数", "备注"]
    Wd = [12, 44, 7, 7, 12, 12, 14, 8, 12, 16, 28, 10, 9, 10, 36]
    for c, (h, w) in enumerate(zip(H, Wd), 1):
        x = ws.cell(4, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(c)].width = w
    r = 5
    for bid, b in D["boxes"].items():
        ass = any(c.get("assumed") for c in b["circuits"])
        vals = [bid, b["name"], b["bld"], b["floor"].replace("楼顶", "屋面"), "1F 电房" if b["parent"] == "电房" else b["parent"], round(b["pe"], 1), round(b["pj"], 1), round(b["cos"], 2),
                round(b["ij"]), breaker_txt(b["in_"], "3P", feeder=True), cable_txt(b["nc"], b["s"]), b["len"], round(b["du"], 2),
                len(b["children"]) if b["kind"] == "MAIN" else b["n_out"], "；".join(t for t in b.get("prot", []) + [b["note"]] if t)]
        for c, v in enumerate(vals, 1):
            x = ws.cell(r, c, v)
            x.font, x.border, x.alignment = f_n, bd, wrap_
            if b["kind"] == "MAIN":
                x.fill = fill_m
            elif ass:
                x.fill = fill_a
        r += 1
    ws.freeze_panes = "A5"
    w2 = wb.create_sheet("回路")
    w2["A1"] = "各配电箱出线回路"
    w2["A1"].font = f_t
    H = ["配电箱", "回路", "负荷", "路数", "每路功率 kW", "相数", "相序", "回路电流 A", "开关", "电缆", "备注"]
    Wd = [12, 12, 46, 7, 12, 7, 14, 11, 24, 26, 44]
    for c, (h, w) in enumerate(zip(H, Wd), 1):
        x = w2.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w2.column_dimensions[get_column_letter(c)].width = w
    r = 4
    for bid, b in D["boxes"].items():
        for c in b["circuits"]:
            res = c.get("kw") is None and not c.get("prot")
            note = "；".join(t for t in (c.get("per", ""), c["note"]) if t)
            vals = [bid, no_txt(c), c["name"], c["n"], None if c.get("kw") is None else round(c["kw"], 2), "三相" if c["ph"] == 3 else "单相", c["phase"],
                    None if c.get("kw") is None else round(c["ib"], 1), c_breaker(c), c_cable(c), note]
            for k, v in enumerate(vals, 1):
                x = w2.cell(r, k, v)
                x.font, x.border, x.alignment = f_n, bd, wrap_
                if res or c.get("assumed"):
                    x.fill = fill_a
            r += 1
    w2.freeze_panes = "A4"
    w4 = wb.create_sheet("产线")
    w4["A1"] = "产线用电负荷表（一条线 = 线体 + 线边设备 + 工位，加 %d%% 余量，整线一路电）" % round(LINE_MARGIN * 100)
    w4["A1"].font = f_t
    H = ["楼层", "产线", "所在房间", "线体 kW", "线边设备（名称 单台 kW × 台数）", "设备 kW", "工位电烙铁 个", "电烙铁 kW", "小计 kW", "配电容量 kW", "电流 A", "开关", "电缆", "接自"]
    Wd = [9, 9, 26, 9, 70, 9, 12, 10, 10, 12, 9, 16, 22, 16]
    for c, (h, w) in enumerate(zip(H, Wd), 1):
        x = w4.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w4.column_dimensions[get_column_letter(c)].width = w
    r = 4
    for key in ORDER:
        for d in D["floors"][key].get("lines", []):
            b = D["boxes"][d["box"]]
            c = next(c for c in b["circuits"] if c.get("tag") == d["name"])
            eq = "；".join("%s %g × %d" % (nm, kw_, n) for (nm, kw_), n in d["eq"].items())
            vals = [key, d["name"], d["room"], d["conv"], eq, round(d["eq_kw"], 2), d["iron_n"], round(d["iron_kw"], 2), round(d["sum"], 2), d["cap"], round(c["ib"]),
                    c_breaker(c), c_cable(c), "%s-W%d" % (d["box"], c["no0"])]
            for k, v in enumerate(vals, 1):
                x = w4.cell(r, k, v)
                x.font, x.border, x.alignment = f_n, bd, wrap_
            r += 1
    w4.freeze_panes = "A4"
    w7 = wb.create_sheet("照明回路")
    w7["A1"] = "照明回路表（灯位照匠芯灯具布置图；每路不超过 1.5 kW、25 盏）"
    w7["A1"].font = f_b
    H7 = ["楼层", "配电箱", "回路", "房间", "盏数", "功率 kW", "电流 A", "开关", "导线", "估长 m", "压降 %", "开关位置"]
    for c, (h, w) in enumerate(zip(H7, [9, 11, 8, 44, 7, 9, 8, 12, 20, 8, 8, 40]), 1):
        x = w7.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w7.column_dimensions[get_column_letter(c)].width = w
    r7 = 4
    for key, LD in D["lights"].items():
        cir = dict((c["light"], c) for i_ in LD["boxes"] for c in D["boxes"][i_]["circuits"] if c.get("light"))
        for c in LD["circuits"]:
            bc = cir.get(c["no"])
            sws = [sw for sw in LD["switches"] if c["no"] in sw["circuits"]]
            where = "；".join("%s%s（%.1f，%.1f）" % (sw["room"].split("（大厅")[0], "照明开关箱" if sw["kind"] == "箱" else "%d 联开关" % sw["gang"], sw["pos"][0], sw["pos"][1]) for sw in sws)
            vals = [key, c["box"], no_txt(bc) if bc else "", c["label"], c["n"], round(c["kw"], 2), round(c["ib"], 1), "MCB 16A/2P", "WDZ-BYJ-3×%g JDG20" % c["s"], c["len"], round(c["du"], 2), where]
            for cc, v in enumerate(vals, 1):
                x = w7.cell(r7, cc, v)
                x.font, x.border, x.alignment = f_n, bd, wrap_
            r7 += 1
    w7.freeze_panes = "A4"
    import elec_points as EP
    wl = wb.create_sheet("照度估算")
    wl["A1"] = "照度估算（利用系数法；灯具效能按 %g lm/W）" % EP.LAMP_EFF
    wl["A1"].font = f_b
    HL = ["楼层", "房间", "按什么场所", "面积 ㎡", "计算高度 m", "室形指数", "利用系数", "维护系数", "原有灯数", "原照度 lx", "标准 lx", "补灯数", "补后 lx", "功率密度 W/㎡", "限值 W/㎡", "按标准每盏约需 W", "功率密度超限"]
    for c, (h, w) in enumerate(zip(HL, [9, 30, 26, 9, 10, 9, 9, 9, 9, 10, 9, 8, 9, 12, 10, 12, 10]), 1):
        x = wl.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        wl.column_dimensions[get_column_letter(c)].width = w
    rl = 4
    for key, LD in D["lights"].items():
        for q in LD.get("lux") or []:
            vals = [key, "公共区" if q["room"] == EP.PUBLIC else q["room"], q["kind"], q["area"], q["h_rc"], q["ri"], q["u"], q["k"], q["n0"], q["e0"], q["e_std"], q["n_add"], q["e1"], q["lpd"], q.get("lpd_lim"), q.get("w_each"), "超" if q.get("over") else ""]
            for cc, v in enumerate(vals, 1):
                x = wl.cell(rl, cc, v)
                x.font, x.border, x.alignment = f_n, bd, wrap_
                if q["n_add"]:
                    x.fill = fill_a
            rl += 1
    rl += 1
    for t in EP.LUX_SRC:
        x = wl.cell(rl, 1, t)
        x.font = f_s
        rl += 1
    wl.freeze_panes = "A4"
    w8 = wb.create_sheet("插座回路")
    w8["A1"] = "插座回路表（点位照匠芯 11-30 插座布置图；每路不超过 8 个，带 30 mA 剩余电流保护）"
    w8["A1"].font = f_b
    H8 = ["楼层", "配电箱", "回路", "房间", "个数", "计入功率 kW", "开关", "导线", "估长 m", "按 10 A 的压降 %"]
    for c, (h, w) in enumerate(zip(H8, [9, 11, 8, 44, 7, 10, 22, 20, 8, 12]), 1):
        x = w8.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w8.column_dimensions[get_column_letter(c)].width = w
    r8 = 4
    for key, SD in D["socks"].items():
        cir = dict((c["sock"], c) for i_ in SD["boxes"] for c in D["boxes"][i_]["circuits"] if c.get("sock"))
        for c in SD["circuits"]:
            bc = cir.get(c["no"])
            vals = [key, c["box"], no_txt(bc) if bc else "", c["label"], c["n"], c["kw"], "MCB 16A/2P + RCD 30 mA", "WDZ-BYJ-3×%g JDG%d" % (c["s"], 25 if c["s"] >= 6 else 20), c["len"], round(c["du"], 2)]
            for cc, v in enumerate(vals, 1):
                x = w8.cell(r8, cc, v)
                x.font, x.border, x.alignment = f_n, bd, wrap_
            r8 += 1
    w9 = wb.create_sheet("插座点位")
    w9["A1"] = "插座点位（楼内坐标 m；x0、y0 = 匠芯图上的位置，x、y = 按现行墙柱核对后的位置）"
    w9["A1"].font = f_b
    for c, (h, w) in enumerate(zip(["楼层", "类型", "x", "y", "x0", "y0", "房间", "回路", "状态"], [9, 7, 8, 8, 8, 8, 30, 8, 22]), 1):
        x = w9.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w9.column_dimensions[get_column_letter(c)].width = w
    r9 = 4
    for key, SD in D["socks"].items():
        cir = dict((c["sock"], c) for i_ in SD["boxes"] for c in D["boxes"][i_]["circuits"] if c.get("sock"))
        for q in SD["sockets"]:
            vals = [key, q["typ"], q["x"], q["y"], q["x0"], q["y0"], q["room"].split("（大厅")[0], ("%s %s" % (q.get("box", ""), no_txt(cir[q["c"]]))) if q.get("c") in cir else ("空调箱" if q["typ"] == "K" else ""), q["st"]]
            for cc, v in enumerate(vals, 1):
                x = w9.cell(r9, cc, v)
                x.font, x.border, x.alignment = f_n, bd, wrap_
            r9 += 1
    w6 = wb.create_sheet("材料")
    w6["A1"] = "主要设备材料表（按图示统计；干线电缆长度是按箱的位置估的，订货以实测为准）"
    w6["A1"].font = f_b
    for c, (h, w) in enumerate(zip(["序号", "名称", "规格", "单位", "数量", "备注"], [6, 24, 40, 7, 9, 56]), 1):
        x = w6.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w6.column_dimensions[get_column_letter(c)].width = w
    for i, m_ in enumerate(materials(D)):
        for c, v in enumerate([i + 1] + list(m_), 1):
            x = w6.cell(4 + i, c, v)
            x.font, x.border, x.alignment = f_n, bd, wrap_
    w5 = wb.create_sheet("安装")
    w5["A1"] = "配电箱安装表（位置是楼内坐标 m；安装方式、尺寸、防护等级是建议值）"
    w5["A1"].font = f_b
    H5 = ["配电箱", "用途", "楼层", "lx", "ly", "安装方式", "参考尺寸 宽×高×深", "防护等级", "回路数（含备用）", "电表", "备注"]
    for c, (h, w) in enumerate(zip(H5, [12, 44, 9, 8, 8, 28, 20, 14, 10, 40, 40]), 1):
        x = w5.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w5.column_dimensions[get_column_letter(c)].width = w
    mv = dict((m_[0], m_) for m_ in D["moved"])
    r = 4
    for bid, b in D["boxes"].items():
        vals = [bid, b["name"], b["key"].replace("楼顶", "屋面"), b["pos"][0], b["pos"][1], b["mount"], b["size"], b["ip"], b["ways"], b["meter"],
                ("位置比第一版挪过（%s）" % mv[bid][3]) if bid in mv else ""]
        for c, v in enumerate(vals, 1):
            x = w5.cell(r, c, v)
            x.font, x.border, x.alignment = f_n, bd, wrap_
            if bid in mv:
                x.fill = fill_a
        r += 1
    w5.freeze_panes = "A4"
    MT = meter_design(D)                                         # 12-17 同事的计量补充
    wm = wb.create_sheet("计量")
    wm["A1"] = ("计量（同事的《计量补充》）：每只箱进线一只多功能电表（柱边箱除外）%d 只；产线、注塑机主机、充磁机出线另加导轨电能表 %d 只；电房低压柜总进线 %d 只；"
                "水表 %d 块（无线）；两栋一层电房各一台采集网关" % (MT["n_box"], MT["n_rail"], MT["n_main"], len(MT["water"])))
    wm["A1"].font = f_b
    r = 3
    for title, heads, widths, rows in (
            ("电表", ["表号", "楼栋", "楼层", "装在", "计量对象", "表型", "互感器", "总线", "地址", "只数"], [18, 8, 8, 12, 50, 24, 22, 10, 7, 7],
             [[e["id"], e["bld"], CN_FLOOR[e["floor"]], e["box"], e["obj"], e["typ"], e["ct"], e["bus"], e["addr"], e["n"]] for e in MT["elec"]]),
            ("水表", ["表号", "楼栋", "楼层", "立管", "计量范围（用水点）", "设计流量 L/s", "表口径", "类型"], [16, 8, 8, 10, 60, 12, 9, 22],
             [[m["id"], m["bld"], CN_FLOOR[m["floor"]], m["riser"] or "入户", "本栋全部（进楼总阀后）" if m["total"] else "、".join(p["name"] for p in m["pts"]), round(m["q"], 2), "DN%d" % m["dn"],
               "无线远传，我方供"] for m in MT["water"]]),
            ("RS485 总线（参考分法：每层一条）", ["总线", "名称", "串接的箱（顺序）", "表数", "估长 m", "线材"], [12, 16, 70, 8, 9, 14],
             [[b_["id"], b_["name"], "、".join(b_["boxes"]), b_["n"], b_["len"], b_["cable"]] for b_ in MT["buses"]]),
            ("各层统计口径", ["楼层", "用电 =", "用水 ="], [12, 30, 60],
             [[k_, " + ".join(st["e"]) or "—", " + ".join(st["w"]) or "—"] for k_, st in MT["stat"].items()])):
        wm.cell(r, 1, title).font = f_b
        r += 1
        for c, (h, w) in enumerate(zip(heads, widths), 1):
            x = wm.cell(r, c, h)
            x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
            if (wm.column_dimensions[get_column_letter(c)].width or 0) < w:
                wm.column_dimensions[get_column_letter(c)].width = w
        r += 1
        for row in rows:
            for c, v in enumerate(row, 1):
                x = wm.cell(r, c, v)
                x.font, x.border, x.alignment = f_n, bd, wrap_
            r += 1
        r += 1
    w3 = wb.create_sheet("说明")
    w3.column_dimensions["A"].width = 150
    r = 1
    for h, ts in (("选型规则", RULES), ("多重保护（安全优先）", PROT), ("假设值和预留", D["assume"]), ("图上台数和清单不一致的", D["warn"])):
        w3.cell(r, 1, h).font = f_b
        r += 1
        for i, t in enumerate(ts):
            x = w3.cell(r, 1, "%d. %s" % (i + 1, t))
            x.font, x.alignment = f_n, wrap_
            r += 1
        r += 1
    wb.save(path)


def render_pdf(jobs, out_pdf, title="配电系统图（电施）"):
    import pymupdf
    from concurrent.futures import ProcessPoolExecutor
    import make_fire_dxf as F
    pages = {}
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        futs = [ex.submit(F._render_one, p, no, box) for p, no, box in jobs]
        for f in futs:
            no, pdf = f.result()
            pages[no] = pdf
            say("  render", no)
    out = pymupdf.open()
    for no in sorted(pages, key=lambda s: int(s.split("-")[1])):
        out.insert_pdf(pymupdf.open("pdf", pages[no]))
    out.set_metadata(dict(title="%s %s %s %s" % (OWNER, PROJECT, title, DATE), author="", subject="施工图"))
    out.save(out_pdf + ".tmp", garbage=3, deflate=True)
    os.replace(out_pdf + ".tmp", out_pdf)
    say("saved", out_pdf, len(pages), "pages")


def req_sheet_no(D):
    """「桥架、线管、电表、接地和验收要求」那张的图号（照明、插座平面图的说明写在它的下半页）：和 build_sheets 里的分页算法一致"""
    RH, HEAD, GAP, MINH = 5.0, 8.0, 7.0, 50.0
    AVAIL = 297 - 10 - 30 - 10 - 9.0
    n = 0
    for keys in (["26栋1F"], ["26栋2F"], ["26栋3F", "26栋楼顶"], ["28栋1F"], ["28栋2F"], ["28栋3F"]):
        cur, used = 0, 0.0
        for b in D["boxes"].values():
            if b["key"] not in keys:
                continue
            h = max(MINH, HEAD + (len(b["circuits"]) + 1) * RH + 2.5)
            if cur and used + h > AVAIL:
                n += 1
                cur, used = 0, 0.0
            cur += 1
            used += h + GAP
        if cur:
            n += 1
    return PLAN_NO0 + len(ORDER) * N_PLANSETS + n + int(math.ceil(len(D["boxes"]) / 30.0))


def _plan_run(tmp, kind, name, start, func, out, legend, layers, keep, ref=None):
    import subprocess
    ext = dict(kind=kind, name=name, start=start, disc="电气", pfx=PFX, keep=keep, layers=layers, module="make_power_system", func=func,
               out=out, legend=legend, ref=ref or "%s-01《设计说明》" % PFX)
    env = dict(os.environ, RT_CD="1", RT_FS_KIND=kind, RT_FS_EXT=json.dumps(ext, ensure_ascii=False), RT_FS_OUT=OUTDIR, RT_FS_LOG=os.path.join(tmp, kind + ".json"),
               PYTHONIOENCODING="utf-8", RT_CAD_DATE=DATE)
    for v in ("RT_CAD_ONLY", "RT_CD_LOG", "RT_CD_SET", "RT_CD_NO_START", "RT_CAD_OUT"):
        env.pop(v, None)
    say("%s（子进程）…" % name)
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "make_fitout_set.py")], cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = r.stdout.decode("utf-8", "replace")
    if r.returncode != 0:
        raise SystemExit("%s出错：\n" % name + log[-5000:])
    say("\n".join(ln for ln in log.splitlines() if name in ln or ln.startswith("saved")))
    return json.load(open(os.path.join(tmp, kind + ".json"), encoding="utf-8"))["recs"]


def main():
    import tempfile
    os.makedirs(OUTDIR, exist_ok=True)
    D = get_design()
    tmp = tempfile.mkdtemp(prefix="rt_ps_")
    only = os.environ.get("RT_PS_ONLY", "")                     # 试跑：只出某一套平面，逗号分开（pdist / plight / psock）
    sets = [("pdist", "配电平面图", PLAN_NO0, "plan_draw", "稔田厂区配电平面图_%s.dxf" % TAG, "本层配电箱", PLAN_LAYERS, PLAN_KEEP),
            ("plight", "照明平面图", LIGHT_NO0, "plan_light", "稔田厂区照明平面图_%s.dxf" % TAG, "本层照明回路", LIGHT_LAYERS, LIGHT_KEEP)]
    if "plan_socket" in globals():
        sets.append(("psock", "插座平面图", SOCK_NO0, "plan_socket", "稔田厂区插座平面图_%s.dxf" % TAG, "本层插座回路", SOCK_LAYERS, SOCK_KEEP))
    done = []
    for kind, name, start, func, fn, legend, layers, keep in sets:
        if only and kind not in only.split(","):
            continue
        out = os.path.join(OUTDIR, fn)
        ref = None if kind == "pdist" else "%s-%02d 下半页" % (PFX, req_sheet_no(D))
        done.append((name, _plan_run(tmp, kind, name, start, func, out, legend, layers, keep, ref), out))
    recs = next((r for n, r, _o in done if n == "配电平面图"), [])
    more = [(n, r) for n, r, _o in done if n != "配电平面图"]
    if only:
        more = [(nm, next((r for n, r, _o in done if n == nm), [])) for nm in ("照明平面图", "插座平面图")]
    sysdxf = os.path.join(OUTDIR, "稔田厂区配电系统图_%s.dxf" % TAG)
    jobs = [(out, r["no"], r["box"]) for _n, rs, out in done for r in rs]
    if not only or "sys" in only.split(","):
        frames, sheets = build_sheets(D, recs, sysdxf, more)
        say("saved", sysdxf, "%d 张" % len(frames))
        xlsx = os.path.join(OUTDIR, "稔田厂区配电箱及回路表_%s.xlsx" % TAG)
        write_xlsx(D, xlsx)
        say("saved", xlsx)
        jobs += [(sysdxf, no, box) for no, _t, box in frames]
    if os.environ.get("RT_PS_NOPDF") == "1":
        return
    jobs.sort(key=lambda j: j[1])
    render_pdf(jobs, os.path.join(OUTDIR, "稔田厂区配电系统图（电施）_%s.pdf" % TAG))


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        main()
