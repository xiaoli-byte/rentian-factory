# -*- coding: utf-8 -*-
"""稔田厂区 给排水系统图（水施）：给水系统图、排水系统图、各层给排水平面图、用水点一览表。

2026-12-15 用户：「我们要给施工单位提供系统图」「不是说弱电，而是整套施工图纸」→ 配电系统图（电施）出完后「出给排水系统图」。
匠芯 11-30 施工图的给排水图每层只画了卫生间、茶水间的给水点 / 排水点，写「接原入户给水主管」「排水管 DN50 接就近排水点」，
没有立管、没有系统图，也没有更衣洗手、实验室、吧台、设备排水和空调冷凝水 → 按现行布局出一套。

数从哪来（不写死的不写死）：
  · 房间位置、设备位置：现行模型（make_cad_dxf.floor_data，施工图模式），和 建施 / 装施 / 电施 同一套底图。
  · 卫生间及茶水间的器具以匠芯图和 POINTS 变更为准。28 栋三层男、女卫各有一处蹲改坐。
  · 更衣洗手台、实验室洗手盆、吧台、洗眼器：现行布局里有这些功能（layout_26.py / floors_upper.py 的说明），数量是我按功能定的，待生产确认。
  · 要排水的设备：《设备清单及用电（按楼栋楼层）》「排水」页的判断（make_equipment_power_by_floor.DRAIN_RULES），位置取现行模型。
  · 器具的额定流量、当量、同时使用百分数、管径和立管通水能力：GB 50015-2019《建筑给水排水设计标准》的表值（FIX / STD，2026-12-15 查证，出处见各项注释）。
  · 立管怎么分、放哪：本脚本 RISERS（我定的；既有给水主管、排水立管、化粪池的位置没有资料，全部标「待现场核实」）。
管径按规范表值初选，不是有资质的给排水设计：图签的设计、校对、审核、审定和出图章留空。

2026-12-17 水表照同事的《计量补充》（用户「完全按照同事的来」）：每栋进楼总阀后一块，JL-1 每层支管（26栋另加屋面）、28栋 JL-3 三层各一块，JL-2 不装（NO_METER）；
无线远传，我方供、装修公司装；设计说明第七节、系统图、接管大样、安装要求第五节（带示意）、材料表、各层平面图的表位都按他的写。

用法：python -X utf8 模型/make_water_system.py            # 出 DXF ×2 + 合并 PDF + xlsx
      python -X utf8 模型/make_water_system.py --check     # 只算，打印用水点和各段管径
      RT_WS_OUT=<目录> 试跑
出：布局规划/给排水系统图_<日期>/…。PDF / xlsx 由 Python 写出会被 DLP 加密，交付前用 node 模型/dlp_plain.mjs 写回明文。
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
OUTDIR = os.environ.get("RT_WS_OUT") or os.path.join(ROOT, "模型", "_出图", "给排水系统图_%s" % TAG)
PFX = "水施"
OWNER = "深圳市开颜医疗器械有限公司"
PROJECT = "稔田厂区（26栋、28栋）装修工程"
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
FLOORS = ["楼顶", "3F", "2F", "1F"]
CN_FLOOR = {"1F": "一层", "2F": "二层", "3F": "三层", "楼顶": "屋面"}
EXT_NO0 = 13                    # 12-16 新增三张：接管大样、安装和试验要求、主要设备材料表（排在平面图后面）
PLAN_NO0 = 7                    # 平面图起始图号：前面是 目录、说明、用水点一览表、26栋给水、26栋排水、28栋给水、28栋排水


def say(*a):
    print(*a, flush=True)


# ============================================================================================ 规范表值（GB 50015-2019）
# 2026-12-15 查证：住建部官网公开的标准 PDF（mohurd.gov.cn/file/old/2019/20191209/830561 建筑给水排水设计标准 GB 50015-2019.pdf）
# 和消防规范网的转载（gf.cabr-fire.com/article-31326 / 31356 / 31366 / 31367 / 31368）逐项一致。
# q 给水额定流量 L/s、N 给水当量、dn 连接管（表 3.2.12）；b 同时给水百分数 %（表 3.7.8-1 工业企业生活间）；
# qd 排水流量 L/s、Nd 排水当量、dnd 排水管径（表 4.5.1，给的是范围时取上限）；bd 同时排水百分数 %（4.5.3 条：同给水百分数，冲洗水箱大便器 12%）。
# 表里没有的（开水器、设备给水 / 排水、冷凝水、洗眼器、机台排水）是我按假设留的，assume=True，说明里写明。
FIX = OrderedDict([
    ("坐便器", dict(name="坐便器", q=0.10, N=0.5, dn=15, b=30, qd=1.50, Nd=4.5, dnd=100, bd=12, wc=True, count=True)),  # 冲洗水箱，GB 50015 表 3.2.12、3.7.8-1、4.5.1 和 4.5.3 条
    ("蹲便器", dict(name="蹲便器", q=1.20, N=6.0, dn=25, b=2, flush_valve=True, qd=1.20, Nd=3.6, dnd=100, bd=2, wc=True, count=True)),      # 大便器，延时自闭式冲洗阀
    ("小便器", dict(name="小便器", q=0.10, N=0.5, dn=15, b=10, qd=0.10, Nd=0.3, dnd=50, bd=10, count=True)),                              # 自闭式冲洗阀
    ("洗手盆", dict(name="洗手盆", q=0.10, N=0.5, dn=15, b=50, qd=0.10, Nd=0.3, dnd=50, bd=50, count=True)),                              # 感应水嘴
    ("洗涤盆", dict(name="洗涤盆", q=0.20, N=1.0, dn=15, b=33, qd=0.33, Nd=1.0, dnd=50, bd=33, count=True)),                              # 单阀水嘴，流量取 0.15–0.20 的上限
    ("拖布池", dict(name="拖布池", q=0.20, N=1.0, dn=15, b=33, qd=0.33, Nd=1.0, dnd=50, bd=33, count=True)),                              # 给水同洗涤盆一行；百分数表里没有拖布池，按洗涤盆
    ("地漏", dict(name="地漏", dnd=50, count=True)),                                                                                      # 不计入设计流量；DN50 泄水能力 0.8 L/s（表 4.3.8）
    ("开水器", dict(name="开水器", q=0.10, dn=15, b=50, qd=0.05, dnd=50, bd=50, assume=True)),                                            # 排水流量借饮水器 0.05；间接排水（4.4.12）
    ("洗眼器", dict(name="洗眼器", q=0.20, dn=20, b=100, assume=True)),
    ("设备给水", dict(name="设备给水点", q=0.20, dn=20, b=100, assume=True)),
    ("设备排水", dict(name="设备排水点", qd=0.33, dnd=50, bd=100, assume=True)),
    ("机台排水", dict(name="机台边排水点", qd=0.33, dnd=50, bd=12.5, assume=True, count=True)),                                           # bd 在 design() 里按「同时 2 台」改
    ("地漏75", dict(name="直通式地漏 DN75", qd=1.67, dnd=75, bd=100, assume=True)),                                                       # 淋雨箱：按 IPX6 喷水量 100 L/min
    ("冷凝水", dict(name="冷凝水接入", qd=0.10, dnd=40, bd=100, assume=True)),
    ("废液收集", dict(name="废液桶收集（不接管）")),
])
STD = dict(
    v_max=[(20, 1.0), (40, 1.2), (70, 1.5), (9999, 1.8)],      # 表 3.7.13 生活给水管道流速 m/s
    q_fv_min=1.2,                                              # 3.7.9：自闭式冲洗阀大便器单列，小于 1.2 L/s 取 1.2
    stack_cap=[(75, 1.0), (100, 4.0), (150, 6.4)],             # 表 4.5.7 伸顶通气立管最大设计排水能力 L/s（DN75 取厨房的 1.0，比卫生间的 2.0 保守）
    dn_cond_stack=50,
    q_branch50=0.66,                                           # 本图的做法：一处多个器具、流量超过这个数的横支管放大到 DN75（不是规范条文）
    n_mach_sim=2,                                              # 注塑机同时放水的台数（假设）
    outlet={"W": "排出管和立管同径，接室外污水检查井，进既有化粪池", "F": "排出管和立管同径，接室外污水检查井",
            "N": "底部间接排水：排到 1F 地漏或室外雨水口，排水口留空气间隙不小于 100 mm", "P": "接室外污水检查井；含油时先经隔油"},
    rules=[
        "给水：由各栋既有入户给水主管供水，下行上给；既有主管的位置、管径和水压没有资料，待现场核实。生活冷水用 PP-R 同系列热熔管件，按实测压力、水温选管系列，涉饮用水核卫生证明，立管底和每层支管起点设阀门。"
        "水表（12-17，按同事的《计量补充》）：每栋进楼总阀后一块，JL-1 每层支管（26栋另加屋面支管）、28栋 JL-3 三层支管各一块，JL-2 不装；表在支管起点阀门后，本层的管都从表后接；详见第七节。",
        "给水设计流量按 GB 50015-2019 第 3.7.8、3.7.9 条工业企业生活间的算法：q = Σ（器具额定流量 × 数量 × 同时给水百分数）；小于最大一个器具的额定流量时取该流量；"
        "自闭式冲洗阀大便器单列，小于 1.2 L/s 时取 1.2 L/s。额定流量和连接管径取表 3.2.12，百分数取表 3.7.8-1。",
        "蹲便器按延时自闭式冲洗阀（1.20 L/s、DN25、2%），坐便器按冲洗水箱（0.10 L/s、DN15、30%）。小便器自闭式冲洗阀（0.10 L/s、DN15、10%），洗手盆感应水嘴（0.10 L/s、DN15、50%）。"
        "洗涤盆、拖布池单阀水嘴（0.20 L/s、DN15、33%；百分数表里没有拖布池，按洗涤盆取）。",
        "给水管径按流速选（表 3.7.13）：DN15–20 不超过 1.0 m/s，DN25–40 不超过 1.2 m/s，DN50–70 不超过 1.5 m/s，DN80 以上不超过 1.8 m/s。按公称直径算，没有扣管壁，也没有做水压计算。",
        "排水：污水（带大便器）和废水（洗手、洗涤、实验设备）分开设立管；空调冷凝水走外墙冷凝水立管（每个室外机位一根，见暖施），不进本套的排水立管；生活排水用建筑排水 PVC-U 实壁管。含盐、腐蚀、热废水分质收集，经相容性和排放审查后另接。设计流量按第 4.5.3 条：q = Σ（器具排水流量 × 数量 × 同时排水百分数，百分数同给水），"
        "小于最大一个器具的排水流量时取该流量；排水流量和管径取表 4.5.1。",
        "排水管径：大便器排水管、带大便器的横支管和立管 DN100（第 4.5.8 条：不得小于 100 mm）；洗手盆、小便器、洗涤盆、地漏 DN50；连 3 个及以上小便器的支管 DN75（第 4.5.12 条）；"
        "一处有多个器具、流量超过 0.66 L/s 的横支管放大到 DN75（这是本图的做法，不是规范条文）。立管伸顶通气，通水能力按表 4.5.7：DN75 取 1.0 L/s、DN100 取 4.0 L/s、DN150 取 6.4 L/s；排出管和立管同径。",
        "坡度：塑料排水横支管 0.026（第 4.5.6 条）；de110 横干管通用坡度 0.012、最小 0.004，de160 通用坡度 0.007。",
        "没有资料的设备用水按假设留，要按设备资料改：设备给水每处 0.20 L/s、DN20；设备排水每处 0.33 L/s、DN50；淋雨试验箱排水按 IPX6 喷水量 100 L/min（1.67 L/s）、DN75 直通式地漏；"
        "开水器给水 0.10 L/s；空调冷凝水每处 0.10 L/s、支干管 DN40、立管 DN50；注塑机机台边排水按同时 2 台放水；洗眼器 0.20 L/s、DN20。",
    ],
    safety=[
        "间接排水（第 4.4.12–4.4.14 条）：空调冷凝水、开水器的排水不直接接生活排水管，排到地漏、洗涤盆或排水漏斗，排水口留空气间隙（排水管径 32–50 mm 时不小于 100 mm）。",
        "水封（第 4.3.10、4.3.11 条）：所有器具和地漏的水封深度不小于 50 mm，不用钟式地漏，不用机械活瓣代替水封；洁净区（无尘车间、更衣区）用密封地漏；设备排水用直通式地漏并在下面设存水弯。",
        "防回流：给水接冷却塔补水、试验设备、模具清洗机这些设备的地方设倒流防止器或真空破坏器，不让设备里的水倒流进生活给水；洗眼器接生活饮用水。",
        "不进排水管的：盐雾试验废液（含盐）、化学品仓的泄漏物用容器或围堰收集后专门处理；空压机、冷干机的含油冷凝水和模具清洗废水先经油水分离或隔油再排。这些都不接雨水管。",
        "防漏：卫生间、茶水间、洗手台、实验室用水处的楼地面做防水，管道穿楼板处设套管并做防水和防火封堵；配电箱、电房、机房、电子仓和仓库货架上方不走给排水管，避不开时在管下加接水盘。",
        "保温：冷凝水管和吊顶内的给水管做防结露保温；洁净区内的管道尽量暗敷，穿洁净板处密封。",
        "试验：给水管装完做水压试验，排水管做灌水和通球试验，卫生间做闭水试验，合格后才封板、贴砖。",
    ],
    todo=[
        "1. 现场核实两栋既有入户给水主管（位置、管径、水压、水表）、既有排水立管和出户管、室外检查井、化粪池的位置和容量，据此确定新增立管的位置和出户方式。",
        "2. 给水做水力计算（最不利点水压够不够、要不要加压）；排水按实际路由核横管坡度和充满度。",
        "3. 消防给水（原喷淋保留，不含二次喷淋）、雨水、注塑冷却水和压缩空气等工艺管道另行设计。",
        "4. 洁具选型（冲洗阀还是水箱、是否感应式）、卫生间通风、无障碍设施按建筑和业主要求定。",
        "5. 规范版本：GB 50015-2019 第 4.3.10、4.3.11 条和 GB 50242-2002 第 4.2.3、5.2.1、3.3.16 条这些强制性条文，已由 GB 55020-2021《建筑给水排水与节水通用规范》的对应条文取代（2022-04-01 起），"
        "本套的数值是 2026-12-16 从消防规范网转载的原文查的，多数只有一处来源、表格是看图抄的，定稿时由设计单位对照正式文本核对。",
    ],
)


# 施工和验收要求（2026-12-16 子代理查自消防规范网转载的规范原文；多数只有一处来源，表格是看图抄的；GB 50242-2002 的强制性条文已由 GB 55020-2021 取代）
STD2 = dict(
    install=[
        "给水管试压（GB 50242-2002 第 4.2.1 条）：设计未注明时，试验压力为工作压力的 1.5 倍，但不得小于 0.6 MPa。塑料管（PPR）在试验压力下稳压 1 h，压力降不得超过 0.05 MPa，"
        "然后在工作压力的 1.15 倍下稳压 2 h，压力降不得超过 0.03 MPa，各连接处不得渗漏；金属及复合管在试验压力下观测 10 min，压力降不应大于 0.02 MPa，再降到工作压力检查，不渗不漏。",
        "通水、冲洗和消毒：给水系统交付使用前必须做通水试验并做记录（第 4.2.2 条）；生活给水管道交付使用前必须冲洗和消毒，水质见证取样检验，符合《生活饮用水卫生标准》GB 5749 才能用（GB 55020-2021 第 8.3.7 条）。",
        "排水管灌水和通球：隐蔽或埋地的排水管道在隐蔽前必须做灌水试验，灌水高度不低于底层卫生器具的上边缘或底层地面高度，满水 15 min 水面下降后再灌满观察 5 min，液面不降、管道及接口无渗漏为合格（第 5.2.1 条）；"
        "排水主立管及水平干管均应做通球试验，球径不小于排水管管径的 2/3，通球率必须达到 100%（第 5.2.5 条）；卫生器具交工前做满水和通水试验（第 7.2.2 条）。",
        "伸缩节（第 5.2.4 条）：排水塑料管按设计位置装伸缩节，设计无要求时间距不得大于 4 m。本工程排水立管每层设一个，层高超过 4 m 的楼层（两栋一层 5.2～5.3 m、26栋二三层 4.13 m、28栋三层 4.08 m）设两个；横管直线段超过 4 m 的也设。",
        "检查口和清扫口（第 5.2.6 条）：立管每隔一层设一个检查口，最底层和有卫生器具的最高层必须设，检查口中心距操作地面 1 m（允许偏差 ±20 mm），暗装立管在检查口处装检修门；"
        "连接 2 个及以上大便器或 3 个及以上卫生器具的污水横管设清扫口，转角小于 135° 的污水横管上设检查口或清扫口；污水管起点的清扫口离与管道垂直的墙面不得小于 200 mm。",
        "坡度：设计按 GB 50015-2019 第 4.5.6 条（塑料排水横支管 0.026）；验收按 GB 50242-2002 表 5.2.3（见右表），不得小于最小坡度。器具排水管的管径和最小坡度（表 7.4.4）："
        "洗涤盆、污水盆 50 mm、25‰，洗手盆 32～50 mm、20‰，大便器 100 mm、12‰，小便器 40～50 mm、20‰。给水水平管做 2‰～5‰ 的坡度坡向泄水装置（第 4.2.7 条）。",
        "支吊架：间距不大于右表（PPR 给水管按表 3.3.9，UPVC 排水管按表 5.2.9）；金属支架和塑料管之间加衬非金属垫或套管（第 3.3.9 条）。",
        "套管（第 3.3.13 条）：管道穿墙、穿楼板设金属或塑料套管。楼板内的套管顶部高出装饰地面 20 mm，卫生间、茶水间里的高出 50 mm，底部和楼板底面相平；墙内的套管两端和饰面相平。"
        "穿楼板的套管和管道之间的缝隙用阻燃密实材料和防水油膏填实，接口不得设在套管内。穿防火分隔的还要按消防要求封堵。",
        "给水管和排水管的净距（第 4.2.5 条）：给水引入管和排水排出管的水平净距不得小于 1 m；室内平行敷设时不得小于 0.5 m，交叉时垂直净距不得小于 0.15 m，给水管在排水管上面。",
        "地漏和水封：水封深度不得小于 50 mm，卫生器具排水管段上不得重复设水封（GB 55020-2021 第 4.2.2 条）；严禁用钟罩式结构地漏、严禁用活动机械活瓣代替水封（第 4.2.3 条）。"
        "不经常排水的地方用密闭地漏，设备排水用直通式地漏（GB 50015-2019 第 4.3.6 条）；地漏设在易溅水的器具附近、地面最低处（第 4.3.7 条）。洁净区用密封地漏。",
        "通气管（第 5.2.10 条）：伸顶通气管高出屋面 300 mm，且必须大于最大积雪厚度；经常有人停留的平屋顶上高出屋面 2 m。两栋屋面有冷却塔、空调机组，只有检修的人上去的按 300 mm，业主定为上人屋面的按 2 m。",
        "卫生器具用预埋螺栓或膨胀螺栓固定（第 7.1.2 条）；安装高度设计无要求时按右表（表 7.1.3、7.1.4）。蹲便器的冲洗阀高度从台阶面算起。",
    ],
    sup_ppr=[(20, 0.9, 0.6), (25, 1.0, 0.7), (32, 1.1, 0.8), (40, 1.3, 0.9), (50, 1.6, 1.0), (63, 1.8, 1.1), (75, 2.0, 1.2)],     # 表 3.3.9：管径 mm、立管、水平冷水管（m）
    sup_pvc=[(50, 1.2, 0.5, 25, 12), (75, 1.5, 0.75, 15, 8), (110, 2.0, 1.10, 12, 6), (160, 2.0, 1.6, 7, 4)],                    # 表 5.2.9：立管、横管（m）；表 5.2.3：标准坡度、最小坡度（‰）
    height=[("洗手盆", "上边缘距地 800", "水龙头中心距地 1000"), ("洗涤盆（茶水间）", "上边缘距地 800", "水龙头中心距地 1000"),
            ("拖布池（落地式污水盆）", "上边缘距地 500", "水龙头中心距地 800"), ("蹲式大便器", "—", "自闭式冲洗阀距台阶面：手动式 600，脚踏式 150"),
            ("挂式小便器", "下边缘距地 600", "角阀及截止阀中心距地 1050"),
            ("水箱坐便器", "落地式，按成品样本", "复测坑距，角阀位置按水箱接口")],
    de_ppr={15: 20, 20: 25, 25: 32, 32: 40, 40: 50, 50: 63, 65: 75, 70: 75, 80: 90},              # 公称直径 → PPR 公称外径（常规对应，订货按厂家样本核）
    de_pvc={32: 32, 40: 40, 50: 50, 75: 75, 100: 110, 150: 160},
)


def pipe_txt(kind, dn):
    de = (STD2["de_ppr"] if kind == "ppr" else STD2["de_pvc"]).get(dn)
    return "DN%d（de%d）" % (dn, de) if de else "DN%d" % dn


def materials(D):
    """主要设备材料：按图示统计，给报价和备料用 → [(名称, 规格, 单位, 数量, 备注)]"""
    H = D["M"].HEIGHTS
    risers, pts, hv = D["risers"], D["pts"], D["hv"]
    rows = []
    cnt = OrderedDict()
    for p in pts:
        for k, n in p["fix"]:
            cnt[k] = cnt.get(k, 0) + n
    SPEC = OrderedDict([("蹲便器", ("延时自闭式冲洗阀，给水 DN25", "套")), ("小便器", ("挂式，自闭式冲洗阀", "套")), ("洗手盆", ("感应水嘴", "套")), ("洗涤盆", ("单阀水嘴", "套")),
                        ("拖布池", ("落地式", "套")), ("开水器", ("功率待选型；排水间接排到地漏或洗涤盆", "台")), ("洗眼器", ("接生活饮用水 DN20", "套")),
                        ("地漏", ("DN50，水封深度不小于 50 mm；洁净区和不常排水的地方用密闭型", "个")), ("地漏75", ("直通式 DN75，下面设存水弯", "个"))])
    SPEC["坐便器"] = ("短款落地水箱式，给水 DN15，排水 DN100", "套")
    for k, (spec, unit) in SPEC.items():
        if cnt.get(k):
            rows.append((FIX[k]["name"], spec, unit, cnt[k], "型号、品牌按《材料设备品牌档次表》和业主要求"))

    def flh(bld, f):
        return H[bld + f][0] / 1000.0
    pipe = defaultdict(float)
    n_valve = n_check = n_clean = n_exp = n_vent = 0
    for r in risers.values():
        fl = [f for f in ("1F", "2F", "3F") if f in r["floors"]]                    # 从下到上
        if r["kind"] == "J":
            seq = [f for f in ("1F", "2F", "3F", "楼顶") if f in r["floors"]]
            for a_, b_ in zip(seq, seq[1:]):                                          # a_ 层层高这一段，带的是 b_ 层及以上的用水点
                pipe[("PPR 冷水管（立管）", pipe_txt("ppr", r["seg"][b_]["dn"]))] += flh(r["bld"], a_)
            pipe[("PPR 冷水管（立管）", pipe_txt("ppr", r["seg"][seq[-1]]["dn"]))] += 1.5      # 最高一层只到支管高度
            n_valve += 1 + sum(1 for f in r["floors"] if r["pts"][f])
        elif r["kind"] in ("W", "F"):
            L = sum(flh(r["bld"], f) for f in fl) + 1.0                                # 加伸顶通气 1 m
            pipe[("UPVC 排水管（立管）", pipe_txt("pvc", r["dn"]))] += L
            n_exp += sum(2 if flh(r["bld"], f) > 4.0 else 1 for f in fl)
            with_pts = [f for f in fl if r["pts"][f]]
            n_check += len(set([fl[0]] + ([with_pts[-1]] if with_pts else [])))
            n_vent += 1
    for p in pts:
        for rid, kind in ((p["js"], "s"), (p["ws"], "d"), (p.get("nl"), "n")):
            if not rid:
                continue
            q = (risers.get(rid) or hv[rid])["pos"]
            a = tuple(v + (0 if kind == "s" else .22) for v in p["pos"])
            path = branch_path(p, a, q, kind != "s")
            L = sum(math.dist(x,y) for x,y in zip(path,path[1:])) * 1.2 + 2.0
            if kind == "s" and p["dn_s"]:
                pipe[("PPR 冷水管（支管）", pipe_txt("ppr", p["dn_s"]))] += L
            elif kind == "d" and p["dn_d"]:
                pipe[("UPVC 排水管（横支管）", pipe_txt("pvc", p["dn_d"]))] += L
            elif kind == "n" and p["dn_d"]:
                pipe[("UPVC 冷凝水管（保温）", pipe_txt("pvc", p["dn_d"]))] += L
        n_wc = sum(n for k, n in p["fix"] if FIX[k].get("wc"))
        n_fx = sum(n for k, n in p["fix"] if FIX[k].get("count") and not k.startswith("地漏"))
        if p["ws"] and (n_wc >= 2 or n_fx >= 3):
            n_clean += 1
    for bld, path in MAIN_1F.items():
        qt = sum(r["q"] for r in risers.values() if r["bld"] == bld and r["kind"] == "J")
        L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])) * 1.1
        pipe[("PPR 冷水管（一层干管）", pipe_txt("ppr", supply_dn(qt, 25)[0]))] += L
    ORD = ["PPR 冷水管（一层干管）", "PPR 冷水管（立管）", "PPR 冷水管（支管）", "UPVC 排水管（立管）", "UPVC 排水管（横支管）", "UPVC 冷凝水管（保温）"]
    for (nm, spec), L in sorted(pipe.items(), key=lambda t: (ORD.index(t[0][0]), -int(t[0][1][2:].split("（")[0]))):
        rows.append((nm, spec, "m", int(math.ceil(L)), "按图上走向估的长度，订货以实测为准"))
    rows.append(("阀门（截止阀或球阀）", "和所在管段同径", "只", n_valve, "每根给水立管底一只，每层支管起点一只"))
    fm = floor_meters(D)                                                         # 12-17 同事的计量补充（材料行照他的）
    rows.append(("总阀、水表", "和入户管同径", "套", 2, "每栋一套；既有的能用就利用；表用第 %d 行我方的" % (len(rows) + 2)))
    rows.append(("远传水表", "无线，表径同所在管段", "只", len(fm), "我方供，装修公司装；位置见水施-03、05"))
    rows.append(("活接（表接头）", "和水表同径", "对", len(fm), "每块表两端各一个"))
    n_bf = sum(n for p in pts for k, n in p["fix"] if k == "设备给水")
    rows.append(("倒流防止器 / 真空破坏器", "和设备给水支管同径", "只", n_bf, "冷却塔补水、试验设备、模具清洗机等设备给水处"))
    rows.append(("排水立管检查口", "和立管同径", "个", n_check, "最底层和有卫生器具的最高层"))
    rows.append(("清扫口", "和横管同径", "个", n_clean, "连 2 个及以上大便器或 3 个及以上器具的横管起点"))
    rows.append(("排水管伸缩节", "和立管同径", "个", n_exp, "立管每层一个，层高超过 4 m 的两个；横管另计"))
    rows.append(("通气帽", "和立管同径", "个", n_vent, "伸顶通气"))
    rows.append(("注塑机排水干管 26-PL-1", "DN100", "m", "待定", "做地漏加埋地管还是排水沟，待注塑部和现场定"))
    rows.append(("外墙冷凝水立管", "UPVC DN32", "根", len(hv), "在暖施材料表里计量，本表不重复计"))
    rows.append(("支吊架、套管、保温、封堵", "含防水和防火封堵", "项", 1, "投标方按图和现场计量"))
    return rows



# ============================================================================================ 立管和用水点（我定的：按现行布局；pos = 楼内坐标 m，示意）
# 立管 kind：J 生活给水 / W 生活污水（带大便器）/ F 废水（洗手、洗涤、实验设备）/ N 空调冷凝水 / P 车间设备排水（不上楼，只在 1F）
def R(id_, bld, kind, name, pos, floors, note=""):
    return dict(id=id_, bld=bld, kind=kind, name=name, pos=pos, floors=floors, note=note)


# 按多层现状墙线和洁具共同试排，图上表示接入侧，不代表原管实测点或穿板孔位。
# 首层总表、干管和管综都从同一根 JL-1 取基点，避免挪位后首层仍连往旧点。
WC_STACKS = {
    "26-JL-1": (12.77, 47.63), "26-WL-1": (12.77, 48.48), "26-FL-1": (17.72, 47.92),
    "28-JL-1": (12.66, 48.40), "28-WL-1": (12.66, 47.40), "28-FL-1": (17.53, 47.08),
}
WC_STACK_MARK_MM = 90  # 平面图示意圆半径，非实物管径或套管尺寸

RISERS = [
    R("26-JL-1", "26栋", "J", "给水立管（卫生间一带，接原入户给水主管）", WC_STACKS["26-JL-1"], ["1F", "2F", "3F", "楼顶"], "沿墙试排，实测原管位置、管径及水压后定接驳"),
    R("26-JL-2", "26栋", "J", "给水立管（西南楼梯间，新增）", (8.7, 0.7), ["1F", "2F", "3F"], "新增；从 1F 给水干管接出"),
    R("26-WL-1", "26栋", "W", "污水立管（卫生间，利用既有立管）", WC_STACKS["26-WL-1"], ["1F", "2F", "3F", "楼顶"], "沿墙试排，复核原管位置、管径和状况后定接驳，禁止直接开孔"),
    R("26-FL-1", "26栋", "F", "废水立管（茶水间，立在卫生间一侧的墙边）", WC_STACKS["26-FL-1"], ["1F", "2F", "3F", "楼顶"], "沿墙试排，一层靠模具保养区西侧，实测原管和设备后接入"),
    R("26-FL-2", "26栋", "F", "废水立管（西南楼梯间，新增）", (8.7, 1.6), ["1F", "2F", "3F", "楼顶"], "新增；出户位置待现场核实"),
    R("26-PL-1", "26栋", "P", "车间设备排水干管（1F 注塑机排水）", (1.2, 21.0), ["1F"], "只在 1F；做地漏加埋地管还是排水沟、往哪边出户，待注塑部和现场定"),
    R("28-JL-1", "28栋", "J", "给水立管（卫生间一带，接原入户给水主管）", WC_STACKS["28-JL-1"], ["1F", "2F", "3F"], "沿墙试排，实测原管位置、管径及水压后定接驳"),
    R("28-JL-2", "28栋", "J", "给水立管（西南楼梯间内东南角，新增）", (7.9, 0.45), ["1F", "2F", "3F"], "新增；从 1F 给水干管接出；让开楼梯间的门"),
    R("28-JL-3", "28栋", "J", "给水立管（实验室西墙，新增）", (0.5, 29.4), ["1F", "2F", "3F"], "新增；从 1F 给水干管接出。一、二层这一段贴西墙内侧走（一层在成品仓里），管下不放货架或设接水盘，离门洞边不小于 0.5 m"),
    R("28-WL-1", "28栋", "W", "污水立管（卫生间，利用既有立管）", WC_STACKS["28-WL-1"], ["1F", "2F", "3F", "楼顶"], "沿墙试排，复核原管位置、管径和状况后定接驳，禁止直接开孔"),
    R("28-FL-1", "28栋", "F", "废水立管（茶水间，立在卫生间东墙内侧）", WC_STACKS["28-FL-1"], ["1F", "2F", "3F", "楼顶"], "新增或利用既有，待现场核实；一层这一段在洗手间里，不进电池仓"),
    R("28-FL-2", "28栋", "F", "废水立管（西南楼梯间内东南角，新增）", (8.5, 0.45), ["1F", "2F", "3F", "楼顶"], "新增；出户位置待现场核实；让开楼梯间的门"),
    R("28-FL-3", "28栋", "F", "废水立管（实验室西墙，新增）", (0.5, 30.0), ["1F", "2F", "3F", "楼顶"], "新增；出户位置待现场核实。一、二层这一段贴西墙内侧走，要求同 JL-3"),
]


# 用水点：fix = [(器具, 数量)]；js / ws = 接哪根给水 / 排水立管（None = 不接）；src = 数量依据；st = "定" / "待确认"
def P(key, name, pos, fix, js=None, ws=None, src="", note="", st="定"):
    return dict(key=key, bld=key[:3], floor=key[3:], name=name, pos=pos, fix=fix, js=js, ws=ws, src=src, note=note, st=st)


SRC_JX = "匠芯 11-30 给排水图"
SRC_LY = "现行布局"
SRC_EQ = "设备清单「排水」页"
SRC_HV = "暖施（空调通风系统图）"
from injection_air import BAYS as IND_BAYS
POINTS = [
    # ---- 26栋 1F
    P("26栋1F", "更衣洗手台（西南梯下待核）", None, [("洗手盆", 1)], "26-JL-2", "26-FL-2", SRC_LY,
      "仅预留，原小间拟拆。位置、净高、楼梯间分隔、管线走向和穿墙封堵待设计核定", "待确认"),
    P("26栋1F", "注塑机机台边排水", (10.6, 21.0), [("机台排水", "N_MACH")], None, "26-PL-1", SRC_EQ,
      "冷却水闭式循环。每机一处供换模检修排水，设密封地漏。含油污水分流收集", "待确认"),
    P("26栋1F", "模具清洗机（模具保养维修·北）", (21.5, 48.6), [("设备给水", 1), ("设备排水", 1)], "26-JL-1", "26-FL-1", SRC_EQ, "水洗、超声波清洗才要。给水绕开输送带和货淋门，设漏水报警。含油废水隔油后按水质另核去向", "待确认"),
    *[P("26栋1F", "工业补风机 SF%02d 冷凝水接口" % n, (-.45, bay[0]), [("冷凝水", 1)], None, None, SRC_HV,
        "西侧室外单独引下。逐机设水封、检修口及防结露保温，按机外负压定封高，间接排水，不接工艺废水")
      for n, bay in enumerate(IND_BAYS, 1)],
    # ---- 26栋 2F
    P("26栋2F", "卫生间", (15.3, 48.0), [("蹲便器", 6), ("洗手盆", 2), ("地漏", 2)], "26-JL-1", "26-WL-1", SRC_JX, "现有卫生间翻新，洁具位置按匠芯图，地漏数量待复核"),
    P("26栋2F", "茶水间", (19.4, 48.6), [("洗涤盆", 1), ("开水器", 1), ("地漏", 1)], "26-JL-1", "26-FL-1", SRC_JX, "匠芯图上给水、排水各一处；开水器按一台留"),
    P("26栋2F", "冰水机（裁切 / 绣花车间）", (25.7, 20.6), [("设备排水", 1)], None, "NL", SRC_EQ, "风冷式只有少量冷凝水，接就近的外墙冷凝水立管；水冷式还要接冷却水", "待确认"),
    # ---- 26栋 3F
    P("26栋3F", "男卫", (16.5, 48.1), [("小便器", 2), ("蹲便器", 2), ("洗手盆", 1), ("地漏", 1)], "26-JL-1", "26-WL-1", SRC_JX, "现有卫生间翻新"),
    P("26栋3F", "女卫", (14.4, 47.8), [("蹲便器", 3), ("地漏", 1)], "26-JL-1", "26-WL-1", SRC_JX, "现有卫生间翻新"),
    P("26栋3F", "茶水间", (19.4, 48.6), [("洗涤盆", 1), ("开水器", 1), ("地漏", 1)], "26-JL-1", "26-FL-1", SRC_JX, "匠芯图上给水、排水各一处"),
    P("26栋3F", "更衣区洗手台（无尘车间入口）", (11.2, 2.0), [("洗手盆", 2)], "26-JL-2", "26-FL-2", SRC_LY, "进无尘车间前洗手消毒；数量待生产确认；洁净区内地漏用密封地漏"),
    P("26栋楼顶", "净化空调机组冷凝水（JK-26-3A，屋面）", (22.6, 24.6), [("冷凝水", 1)], None, None, SRC_HV, "机组在屋面（见暖施）；冷凝水管带水封，就近排到屋面雨水口"),
    # ---- 26栋 屋面
    P("26栋楼顶", "冷却塔补水、空压机房用水", (15.0, 44.0), [("设备给水", 2)], "26-JL-1", None, SRC_EQ, "注塑冷却水是屋面闭式循环，这里只是补水；设倒流防止器"),
    P("26栋楼顶", "冷却塔排污和溢流", (15.0, 42.6), [("设备排水", 1)], None, "26-FL-1", SRC_EQ, "接废水立管，不接雨水"),
    P("26栋楼顶", "空压机、冷干机、储气罐冷凝水", (17.0, 42.6), [("设备排水", 1)], None, "26-FL-1", SRC_EQ, "含油，先过油水分离器再排"),
    # ---- 28栋 1F
    P("28栋1F", "卫生间", (15.0, 47.0), [("蹲便器", 6), ("洗手盆", 2), ("地漏", 2)], "28-JL-1", "28-WL-1", "匠芯 11-28 平面第8页", "双盆按平面计，给排水接口及地漏数量待复核"),
    P("28栋1F", "洗眼器（楼外化学品仓门外）", (27.5, 1.6), [("洗眼器", 1)], None, None, SRC_LY, "化学品仓是楼外东南角的小房；洗眼器装在仓门外就近处，从室外给水管接 DN20（不从楼内穿电房、仓库引），排水就地散排或接雨水口；位置和室外给水管待现场核实", "待确认"),
    # ---- 28栋 2F
    P("28栋2F", "男卫", (16.45, 47.55), [("小便器", 2), ("蹲便器", 2), ("洗手盆", 1), ("地漏", 1)], "28-JL-1", "28-WL-1", SRC_JX, "现有卫生间翻新"),
    P("28栋2F", "女卫", (14.25, 46.95), [("蹲便器", 3), ("地漏", 1)], "28-JL-1", "28-WL-1", SRC_JX, "现有卫生间翻新"),
    P("28栋2F", "卫生间外一处用水点", (12.9, 45.5), [("拖布池", 1)], "28-JL-1", "28-WL-1", SRC_JX, "匠芯图在男卫外柱边画了给水、排水各一处，没写用途，暂按拖布池", "待确认"),
    P("28栋2F", "茶水间", (18.15, 47.5), [("洗涤盆", 1), ("开水器", 1), ("地漏", 1)], "28-JL-1", "28-FL-1", SRC_LY, "靠卫生间侧做同层排水，地漏在局部架空防水层内接入，电池仓顶不穿板，设接水盘及漏水报警"),
    P("28栋2F", "更衣区洗手台（无尘车间入口）", (10.9, 2.0), [("洗手盆", 2)], "28-JL-2", "28-FL-2", SRC_LY, "进无尘车间前洗手消毒；数量待生产确认；洁净区内地漏用密封地漏"),
    P("28栋2F", "冰水机（组装车间西北角）", (4.2, 44.1), [("设备排水", 1)], None, "NL", SRC_EQ, "风冷式只有少量冷凝水，接就近的外墙冷凝水立管；水冷式还要接冷却水", "待确认"),
    P("26栋3F", "冰水机（组装车间西北角）", (4.23, 44.98), [("设备排水", 1)], None, "NL", SRC_EQ, "12-16 晚 布局同 28栋2F；风冷式只有少量冷凝水，接就近的外墙冷凝水立管；水冷式还要接冷却水", "待确认"),
    # ---- 28栋 3F
    P("28栋3F", "男卫", (16.45, 47.55), [("小便器", 2), ("蹲便器", 1), ("坐便器", 1), ("洗手盆", 1), ("地漏", 1)], "28-JL-1", "28-WL-1", SRC_JX + "，业主变更", "靠洗手台改坐便器，复测坑距、门扇净距"),
    P("28栋3F", "女卫", (14.25, 46.95), [("蹲便器", 2), ("坐便器", 1), ("地漏", 1)], "28-JL-1", "28-WL-1", SRC_JX + "，业主变更", "南端改坐便器，复测坑距、门扇净距"),
    P("28栋3F", "接待区 / 吧台（水吧）", (3.4, 7.6), [("洗涤盆", 1), ("开水器", 1)], "28-JL-2", "28-FL-2", SRC_LY, "11-27 定吧台靠北墙一排操作柜（水吧），上下水待确认", "待确认"),
    P("28栋3F", "实验室洗手盆", (0.52, 28.2), [("洗手盆", 1)], "28-JL-3", "28-FL-3", SRC_LY, ""),
    P("28栋3F", "淋雨试验箱 IPX3–X6", (0.52, 32.3), [("设备给水", 1), ("地漏75", 1)], "28-JL-3", "28-FL-3", SRC_EQ, "试验用水，排水量在实验室里最大，箱边设地漏；用水量待设备资料"),
    P("28栋3F", "恒温恒湿箱", (0.52, 30.7), [("设备给水", 1), ("设备排水", 1)], "28-JL-3", "28-FL-3", SRC_EQ, "加湿用水和冷凝水，水量小；也可以用自带水箱"),
    P("28栋3F", "盐雾试验机", (1.15, 34.1), [("废液收集", 1)], None, None, SRC_EQ, "盐雾废液含盐，用桶单独收集，不接排水管，更不能接雨水"),
    P("28栋3F", "密封试验机、低温恒温槽", (0.52, 37.5), [("设备给水", 1), ("设备排水", 1)], "28-JL-3", "28-FL-3", SRC_EQ, "浸水检漏、水冷式才要", "待确认"),
    P("28栋楼顶", "净化空调机组冷凝水（JK-28-2A，屋面）", (1.0, 45.6), [("冷凝水", 1)], None, None, SRC_HV, "机组在屋面（见暖施）；冷凝水管带水封，就近排到屋面雨水口"),
]


# ============================================================================================ 计算：每根立管各段的流量和管径
DN_SUPPLY = [15, 20, 25, 32, 40, 50, 65, 80, 100]


def v_limit(dn):
    for dmax, v in STD["v_max"]:
        if dn <= dmax:
            return v
    return STD["v_max"][-1][1]


def supply_flow(fx):
    """工业企业生活间：q = Σ q0 × n × b（GB 50015-2019 3.7.8）；fx = {器具: 数量}。自闭式冲洗阀大便器单列，小于 1.2 L/s 按 1.2 L/s。
    算出来小于其中最大一个器具的额定流量时，取最大器具的额定流量。"""
    q_fv = q_oth = 0.0
    qmax = 0.0
    for k, n in fx.items():
        f = FIX[k]
        if not f.get("q"):
            continue
        qmax = max(qmax, f["q"])
        if f.get("flush_valve"):
            q_fv += f["q"] * n * f["b"] / 100.0
        else:
            q_oth += f["q"] * n * f["b"] / 100.0
    if any(FIX[k].get("flush_valve") for k in fx):
        q_fv = max(q_fv, STD["q_fv_min"])
    return max(q_fv + q_oth, qmax)


def supply_dn(q, dmin=15):
    for dn in DN_SUPPLY:
        if dn < dmin:
            continue
        v = q / 1000.0 / (math.pi * (dn / 1000.0) ** 2 / 4)
        if v <= v_limit(dn):
            return dn, v
    return DN_SUPPLY[-1], q / 1000.0 / (math.pi * (DN_SUPPLY[-1] / 1000.0) ** 2 / 4)


def drain_flow(fx):
    """工业企业生活间：q = Σ q0 × n × b（GB 50015-2019 4.5.3）；小于其中最大一个器具的排水流量时取最大器具的排水流量。"""
    q, qmax = 0.0, 0.0
    for k, n in fx.items():
        f = FIX[k]
        if not f.get("qd"):
            continue
        qmax = max(qmax, f["qd"])
        q += f["qd"] * n * f["bd"] / 100.0
    return max(q, qmax)


def add_fx(a, fix):
    for k, n in fix:
        a[k] = a.get(k, 0) + n


def fx_txt(fix):
    return "、".join("%s %d" % (FIX[k]["name"], n) if n > 1 or FIX[k].get("count") else FIX[k]["name"] for k, n in fix)


def design():
    assert FIX and STD, "规范表值还没填"
    import make_cad_dxf as M
    risers = OrderedDict((r["id"], dict(r, pts=defaultdict(list), seg={})) for r in RISERS)
    n_mach = sum(1 for o in M.floor_data("26栋1F")["objs"] if o["cls"] == "mach")
    FIX["机台排水"]["bd"] = round(100.0 * STD["n_mach_sim"] / max(1, n_mach), 1)          # 按同时 2 台放水
    pts = [dict(p, fix=[(k, n_mach if n == "N_MACH" else n) for k, n in p["fix"]]) for p in POINTS]
    W = M._wms()
    for p in pts:
        if p["key"] == "26栋1F" and p["name"].startswith("更衣洗手台"):
            x0, y0, x1, y1 = W["GOWN26"]["sink"][:4]
            p["pos"] = ((x0 + x1) / 2, round((y0 + y1) / 2 - W["B26"]["oy"], 3))
    # 12-16 空调冷凝水不再另设一根室内立管：照暖施第二版，每个室外机位一根外墙冷凝水立管
    import make_hvac_system as HV
    HD = HV.get_design()
    shells = dict((b_, M.floor_data(b_ + "1F")["shell"]) for b_ in ("26栋", "28栋"))
    hv = OrderedDict()
    for rid, r in HD["risers"].items():
        Wd, Dp = shells[r["bld"]]["W"], shells[r["bld"]]["D"]
        pos = {"W": (-0.35, r["s"]), "E": (Wd + 0.35, r["s"]), "N": (r["s"], Dp + 0.35), "S": (r["s"], -0.35)}[r["wall"]]
        hv[rid] = dict(id=rid, bld=r["bld"], wall=r["wall"], s=r["s"], pos=pos, floors=list(r["floors"]), n=r["n"], extra=[])
    for i, p in enumerate(pts):
        p["no"] = i + 1
        for k, _n in p["fix"]:
            assert k in FIX, k
        if p["ws"] == "NL":                                      # 接就近的外墙冷凝水立管
            h_ = min((h_ for h_ in hv.values() if h_["bld"] == p["bld"]), key=lambda h_: math.hypot(h_["pos"][0] - p["pos"][0], h_["pos"][1] - p["pos"][1]))
            p["nl"], p["ws"] = h_["id"], None
            h_["extra"].append("%s %s" % (p["floor"], p["name"]))
            if p["floor"] not in h_["floors"]:
                h_["floors"].append(p["floor"])
        for rid in (p["js"], p["ws"]):
            if rid:
                assert rid in risers and risers[rid]["bld"] == p["bld"], (p["name"], rid)
                risers[rid]["pts"][p["floor"]].append(p)
        # 这一处的给水支管、排水支管
        fx = {}
        add_fx(fx, p["fix"])
        qs = supply_flow(fx) if p["js"] else 0.0
        p["qs"] = qs
        p["dn_s"] = max([supply_dn(qs)[0]] + [FIX[k]["dn"] for k in fx if FIX[k].get("dn")]) if p["js"] and qs else None
        qd = drain_flow(fx) if p["ws"] else 0.0
        p["qd"] = qd
        dmin = max([FIX[k]["dnd"] for k in fx if FIX[k].get("dnd")] or [0])
        if fx.get("小便器", 0) >= 3:                              # 4.5.12 第 3 款：连 3 个及以上小便器的支管不宜小于 75
            dmin = max(dmin, 75)
        if p["ws"] and dmin and dmin < 75 and qd > STD["q_branch50"]:
            dmin = 75
        p["dn_d"] = (dmin or None) if (p["ws"] or p.get("nl")) else None
    order = {f: i for i, f in enumerate(FLOORS)}                 # 楼顶 0 … 1F 3
    for rid, r in risers.items():
        fls = sorted(r["floors"], key=lambda f: order[f])        # 从上到下
        kind = r["kind"]
        if kind == "J":                                          # 给水：从下往上供，某层以下那一段带它和它上面各层
            acc = {}
            for f in fls:                                        # 自上而下累加
                for p in r["pts"][f]:
                    add_fx(acc, p["fix"])
                q = supply_flow(acc) if acc else 0.0
                dn, v = supply_dn(q, 20) if q else (20, 0.0)
                r["seg"][f] = dict(q=q, dn=dn, v=v, fx=dict(acc))  # 这一层楼板以下、到下一层支管之间的立管段
            r["q"], r["dn"] = r["seg"][fls[-1]]["q"], r["seg"][fls[-1]]["dn"]
        else:                                                    # 排水：自上而下累加，立管通长一个管径
            acc = {}
            for f in fls:
                for p in r["pts"][f]:
                    add_fx(acc, p["fix"])
                r["seg"][f] = dict(q=drain_flow(acc) if acc else 0.0, fx=dict(acc))
            q = r["seg"][fls[-1]]["q"]
            has_wc = any(FIX[k].get("wc") for k in acc)
            if kind == "N":
                dn = STD["dn_cond_stack"]
            elif kind == "P":
                dn = 100
            else:
                dn = 100 if has_wc else 75
                for d, cap in STD["stack_cap"]:
                    if d >= dn and cap >= q:
                        dn = d
                        break
            r["q"], r["dn"], r["has_wc"] = q, dn, has_wc
            r["cap"] = dict(STD["stack_cap"]).get(dn) if kind in ("W", "F") else None
    return dict(risers=risers, pts=pts, M=M, hv=hv, issues=riser_issues(risers, pts, M))


def riser_issues(risers, pts, M):
    """立管、用水点的位置和现行布局核对：不进电房、电池仓、机房、电子仓、老化房；不压设备、货架；离门不小于 0.6 m"""
    BAD = ("电房", "电池仓", "机房", "电子仓", "老化房", "弱电")
    out = []
    fds = dict((k, M.floor_data(k)) for k in ORDER)

    def dseg(px, py, sg):
        x0_, y0_, x1_, y1_ = sg
        dx_, dy_ = x1_ - x0_, y1_ - y0_
        L2 = dx_ * dx_ + dy_ * dy_
        t_ = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x0_) * dx_ + (py - y0_) * dy_) / L2))
        return math.hypot(px - x0_ - t_ * dx_, py - y0_ - t_ * dy_)

    def test(key, pos, what):
        fd = fds[key]
        x, y = pos
        for r_ in fd["rooms"]:
            if any(t in r_["name"] for t in BAD) and any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in r_["rects"]):
                out.append("%s %s 在「%s」里" % (key, what, r_["name"]))
        for o in fd["objs"]:
            q = o["rect"]
            if o["cls"] != "unit" and q[0] <= x <= q[2] and q[1] <= y <= q[3]:
                out.append("%s %s 压在设备 / 货架上（%s）" % (key, what, o.get("name") or o["cls"]))
                break
        for d in list(fd["doors"]) + list(fd.get("newdoors") or []) + list(fd.get("xdoors") or []):
            if d.get("seg") and dseg(x, y, d["seg"]) < 0.6:
                out.append("%s %s 离门不到 0.6 m（%s）" % (key, what, d.get("room") or d.get("type") or ""))
                break
    for rid, r in risers.items():
        for f in r["floors"]:
            if r["bld"] + f in fds:
                key = r["bld"] + f
                test(key, r["pos"], "立管 " + rid)
                # 用水点本身可位于洁具上。这里只筛查立管符号和洁具外框。
                x, y = r["pos"]
                radius = (WC_STACK_MARK_MM if rid in WC_STACKS else 230) / 1000
                for fixture in M.toilets().get(key, {}).get("fixtures", []):
                    x0, y0, x1, y1 = fixture["box"]
                    dist = math.hypot(max(x0-x, x-x1, 0), max(y0-y, y-y1, 0))
                    if dist < radius:
                        out.append("%s 立管 %s 示意圆压住%s" % (key, rid, fixture["kind"]))
    for p_ in pts:
        if p_["key"] in fds and 0 <= p_["pos"][0] <= fds[p_["key"]]["shell"]["W"]:
            test(p_["key"], p_["pos"], "用水点 %d %s" % (p_["no"], p_["name"]))
    return out


_D = None


def get_design():
    global _D
    if _D is None:
        _D = design()
    return _D


# 12-17 用户「完全按照同事的来」（同事的《计量补充》）：JL-2 不装表；表是无线远传的（我方供，装修公司装，不布线、不接电）
NO_METER = ("26-JL-2", "28-JL-2")
METER_RULES = [
    "共 %d 块，位置见 %s、%s 和 %s～%s：每栋进楼总阀后一块；JL-1 每层支管各一块（26栋另加屋面支管一块）；28栋 JL-3 三层支管一块。JL-2 不装。",
    "表装在支管起点阀门后面。本层卫生间、茶水间、实验室的管都从表后接，不再另从立管上开口（%s 大样同此）。",
    "表我方供（无线远传），装修公司装：明装，不封进吊顶、不埋地；两端用活接；表前后留直管段；试压、冲洗时先装短管，冲洗干净再装表（见 %s 第五节）。",
    "表位不布线、不接电；装之前在表位看一下手机有没有信号，没有的告诉我方。",
]


def floor_meters(D):
    """分层计量（2026-12-16 用户：「我们的水和电还需要按照楼层来统计出用水用电，需要安装智能水电表」）：
    每根给水立管在每层只开一个支管口，依次装阀门、Y 型过滤器、远传水表，表后再分到本层各用水点；每栋入户处一只远传总表。
    口径 = 这一层这根立管带的用水点合起来的支管管径（按 3.7.8 条算流量，按表 3.7.13 的流速选），不小于其中最大一处的支管。
    → [dict(id, bld, floor, riser, pos, q, dn, pts, total)]；电施《水电分层计量系统图》《计量表及通讯线路表》用同一份。"""
    out = []
    for rid, r in D["risers"].items():
        if r["kind"] != "J" or rid in NO_METER:
            continue
        for f in [f for f in ("1F", "2F", "3F", "楼顶") if f in r["floors"]]:
            ps = [p for p in r["pts"][f] if p["js"] == rid]
            if not ps:
                continue
            fx = {}
            for p in ps:
                add_fx(fx, p["fix"])
            q = supply_flow(fx)
            dn = max([supply_dn(q)[0]] + [p["dn_s"] for p in ps if p["dn_s"]])
            out.append(dict(id="SB-%s-%s-%s" % (r["bld"][:2], {"楼顶": "RF"}.get(f, f), rid.split("-", 1)[1].replace("-", "")), bld=r["bld"], floor=f, riser=rid,
                            pos=r["pos"], q=q, dn=dn, pts=ps, total=False))
    for bld, path in MAIN_1F.items():
        qt = sum(r["q"] for r in D["risers"].values() if r["bld"] == bld and r["kind"] == "J")
        out.append(dict(id="SB-%s-Z" % bld[:2], bld=bld, floor="1F", riser=None, pos=path[0], q=qt, dn=supply_dn(qt, 25)[0], pts=[], total=True))
    return out


def dn_txt(dn):
    return "DN%d" % dn if dn else "—"


def ws_txt(p, short=True):
    """排水去向：本套的立管，或者暖施的外墙冷凝水立管"""
    if p.get("nl"):
        return "暖施 " + p["nl"][3:]
    return (p["ws"][3:] if short else p["ws"]) if p["ws"] else "—"


def check():
    D = get_design()
    say("外墙冷凝水立管（暖施）%d 根；接到它的：%s" % (len(D["hv"]), "；".join("%s ← %s" % (h["id"], "、".join(h["extra"])) for h in D["hv"].values() if h["extra"]) or "无"))
    say("位置核对：%s" % ("；".join(D["issues"]) or "没有问题"))
    for p in D["pts"]:
        say("%2d %s %-26s %-30s 给水 %-8s %-5s q=%.2f  排水 %-8s %-5s q=%.2f  [%s] %s" % (
            p["no"], p["key"], p["name"], fx_txt(p["fix"]), p["js"] or "—", dn_txt(p["dn_s"]), p["qs"], ws_txt(p, False), dn_txt(p["dn_d"]), p["qd"], p["src"], p["st"]))
    for rid, r in D["risers"].items():
        say("\n== %s %s  %s  q=%.2f L/s%s" % (rid, r["name"], dn_txt(r["dn"]), r["q"], "，通水能力 %.1f L/s" % r["cap"] if r.get("cap") else ""))
        for f in sorted(r["seg"], key=lambda f: FLOORS.index(f)):
            s = r["seg"][f]
            say("   %-3s %s q=%.2f %s  %s" % (f, "、".join(p["name"] for p in r["pts"][f]) or "—", s["q"],
                                             ("%s v=%.2f m/s" % (dn_txt(s["dn"]), s["v"])) if "dn" in s else "", {FIX[k]["name"]: n for k, n in s["fx"].items()}))


# ============================================================================================ 平面图（make_fitout_set 子进程里调：RT_FS_EXT）
PLAN_LAYERS = [["水-干管", 5, "Continuous", 50], ["水-给水", 5, "Continuous", 25], ["水-排水", 30, "DASHED", 25], ["水-立管", 1, "Continuous", 35], ["水-标注", 1, "Continuous", 13],
               ["水-用水点", 5, "Continuous", 18], ["水-冷凝", 3, "DASHED", 18], ["水-计量", 6, "Continuous", 25]]
PLAN_KEEP = ["稔田-产线台", "稔田-设备", "稔田-货架", "稔田-洁净区", "稔田-卫生间"]   # 12-17 加卫生间蹲位、小便斗、洗手台（给排水点位对着看）
KIND_CN = {"J": "给水", "W": "污水", "F": "废水", "N": "冷凝水", "P": "设备排水"}


def side_waste(p):
    """茶水间地漏及洗涤盆只走本层架空区，不在下层电池仓顶接管。"""
    return p["key"] == "28栋2F" and p["name"] == "茶水间"


def branch_mid(p, a, b, drain):
    """水施和管综共用转折点。先横向接到立管侧，避开配电箱和生产设备。"""
    if (p["js"] == "28-JL-3" or side_waste(p)
            or (drain and (p.get("nl") or p["name"].startswith(("更衣区洗手台", "茶水间"))))
            or p["name"].startswith("模具清洗机")):
        return b[0], a[1]
    return a[0], b[1]


def branch_path(p, a, b, drain):
    """立管不动，按实际转折共用节点，排水按全展开长度计算坡降。"""
    if p["key"] == "26栋1F" and not drain and p["name"].startswith("模具清洗机"):
        return [a, (a[0],37.17), (14.05,37.17), (14.05,b[1]), b]
    if p["key"] in ("26栋2F","26栋3F") and not drain and p["name"].startswith("茶水间"):
        return [a, (18.60,a[1]), (18.60,b[1]), b]
    if p["key"] == "28栋2F" and p["js"] == "28-JL-1" and not drain and a[0] > 13:
        # 先向南退至卫生间排风口以外。茶水与厕位供水共用立管侧走向。
        return [a, (a[0],45.48), (b[0],45.48), b]
    if p["js"] == "28-JL-3" and a[1] > 31.0:
        if drain:
            return [a, (.9,a[1]), (.9,b[1]), b]
        # 在两排设备侧边空隙转至实验台前，避开西墙柱、恒温箱和淋雨箱。
        return [a, (a[0],33.19), (2.48,33.19), (2.48,30.09), (b[0],30.09), b]
    if not drain and p["js"] == "28-JL-2" and a[0] > 9.2:
        return [a, (a[0],.85), (b[0],.85), b]
    return [a, branch_mid(p, a, b, drain), b]


MAIN_1F = {"26栋": [WC_STACKS["26-JL-1"], (WC_STACKS["26-JL-1"][0], 46.5), (3.24, 46.5), (3.24, 38.22), (1.52, 38.22), (1.52, 4.48), (3.0, 4.48), (3.0, 3.5), (8.7, 3.5), (8.7, 0.7)],          # 一层给水干管走向（示意）：从卫生间一带的入户点沿西墙到西南楼梯间
           "28栋": [WC_STACKS["28-JL-1"], (WC_STACKS["28-JL-1"][0], 46.0), (1.52, 46.0), (1.52, 4.6), (7.9, 4.6), (7.9, 0.45)]}
SLOPE = {50: "0.026", 75: "0.026", 100: "0.026", 150: "0.007"}                                              # 排水横支管坡度（GB 50015-2019 第 4.5.6 条，见设计说明）


def plan_draw(sh, msp, key, fd, ctx):
    D = get_design()
    TA = ctx["TA"]
    bld, fl = key[:3], key[3:]
    Wd, Dp = fd["shell"]["W"], fd["shell"]["D"]

    def P_(p):
        return sh.P(p[0], p[1])

    def seg_label(a, b, txt, lay, side=1):
        """沿一段管线写管径：a、b 楼内坐标；段太短不写"""
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 1.6:
            return False
        pa, pb = P_(a), P_(b)
        mx, my = (pa[0] + pb[0]) / 2.0, (pa[1] + pb[1]) / 2.0
        if abs(pa[1] - pb[1]) < 1:                               # 图上水平
            sh.text(txt, mx, my + side * 190, 200, lay, align=TA.MIDDLE_CENTER)
        else:
            sh.text(txt, mx - side * 190, my, 200, lay, rot=90, align=TA.MIDDLE_CENTER)
        return True

    rs = [r for r in D["risers"].values() if r["bld"] == bld and fl in r["floors"]]
    mine = [p for p in D["pts"] if p["key"] == key]
    # 三层变更后，器具数量与水表说明排在右侧。其余两处男女卫仅在原位标房名。
    wc = [p for p in mine if key == "28栋3F" and p["name"] in ("男卫", "女卫")]
    if wc or key in ("26栋3F", "28栋2F"):
        rooms = ctx["M"].toilets()[key]["rooms"]
        for e in list(msp.query('TEXT[layer=="稔田-卫生间"]')):
            pt = e.get_placement()[1]
            x, y = ctx["M"].to_local(sh, pt.x, pt.y)
            if any(x0 < x < x1 and y0 < y < y1 for r in rooms for x0, y0, x1, y1 in r["rects"]):
                if not wc and e.dxf.text in ("男卫", "女卫"):
                    continue
                msp.delete_entity(e)
    if wc:
        for p in wc:
            x = 17.12 if p["name"] == "男卫" else 15.88
            no = p["no"]
            counts = "  ".join("%s %d" % (FIX[k]["name"], n) for k, n in p["fix"]
                               if k in ("蹲便器", "坐便器", "小便器"))
            sh.text("%d   %s    %s" % (no, p["name"], counts), *sh.P(x, 44.38), 210,
                    "水-用水点", align=TA.MIDDLE_LEFT)
            sh.text("给水  %s    %s" % (p["js"][3:], dn_txt(p["dn_s"])),
                    *sh.P(x-.37, 44.38), 195, "水-给水", align=TA.MIDDLE_LEFT)
            sh.text("排水  %s    %s   i=%s" % (ws_txt(p), dn_txt(p["dn_d"]), SLOPE[p["dn_d"]]),
                    *sh.P(x-.70, 44.38), 195, "水-排水", align=TA.MIDDLE_LEFT)
        sh.text("水箱坐便器接管详水施-13，复测坑距", *sh.P(13.53, 44.38), 190,
                "水-标注", align=TA.MIDDLE_LEFT)
        sh.text("立管沿墙试排，实测原管后接入，禁止据此开孔", *sh.P(13.18, 44.38), 190,
                "水-标注", align=TA.MIDDLE_LEFT)
    # 一层给水干管（示意）
    if fl == "1F":
        js = [r for r in D["risers"].values() if r["bld"] == bld and r["kind"] == "J"]
        qt = sum(r["q"] for r in js)
        dn_main = supply_dn(qt, 25)[0]
        path = MAIN_1F[bld]
        msp.add_lwpolyline([P_(q) for q in path], dxfattribs=dict(layer="水-干管"))
        k = max(range(len(path) - 1), key=lambda i: math.hypot(path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1]))
        seg_label(path[k], path[k + 1], "1F 给水干管 %s（顶板下敷设，走向示意）" % dn_txt(dn_main), "水-干管", -1)
        main_txt = "蓝粗线 = 一层给水干管 %s（顶板下敷设，走向示意）；起点接原入户给水主管，设总阀、水表" % dn_txt(dn_main)
        for r in js:                                             # 干管到各给水立管的短接
            q = min(((x, y) for i in range(len(path) - 1) for x, y in [_near_on(path[i], path[i + 1], r["pos"])]), key=lambda q: math.hypot(q[0] - r["pos"][0], q[1] - r["pos"][1]))
            if math.hypot(q[0] - r["pos"][0], q[1] - r["pos"][1]) > 0.05:
                msp.add_lwpolyline([P_(q), P_(r["pos"])], dxfattribs=dict(layer="水-干管"))
    # 支管走向（示意）：用水点 → 立管，直角；沿线写管径、坡度
    for p in mine:
        for rid, lay, off in ((p["js"], "水-给水", 0.0), (p["ws"] or p.get("nl"), None, 0.22)):
            if not rid:
                continue
            r = D["risers"].get(rid) or D["hv"][rid]
            nl = rid in D["hv"]
            lay = lay or ("水-冷凝" if nl else "水-排水")
            a, b = (p["pos"][0] + off, p["pos"][1] + off), r["pos"]
            if math.hypot(a[0] - b[0], a[1] - b[1]) > 60:
                continue
            path = branch_path(p, a, b, bool(off))
            msp.add_lwpolyline([P_(pt) for pt in path], dxfattribs=dict(layer=lay))
            if rid in WC_STACKS and p["pos"][1] > 45:
                # 卫生间短管的规格已逐点列于表中，避免在洁具与门洞上重复标字。
                continue
            if lay == "水-给水":
                txt = dn_txt(p["dn_s"])
            elif nl:
                txt = "%s i≥0.01" % dn_txt(p["dn_d"])
            else:
                txt = "%s i=%s" % (dn_txt(p["dn_d"]), SLOPE.get(p["dn_d"], "0.026"))
            side = 1 if lay == "水-给水" else -1
            segs = sorted(zip(path, path[1:]), key=lambda t: -math.hypot(t[0][0] - t[1][0], t[0][1] - t[1][1]))
            seg_label(segs[0][0], segs[0][1], txt, lay, side)
    # 外墙冷凝水立管（暖施）：本层有接入的、或者从上面下来经过本层的
    order = {"1F": 0, "2F": 1, "3F": 2}
    n_hv = 0
    for h in D["hv"].values():
        if h["bld"] != bld or max(order[f] for f in h["floors"]) < order[fl]:
            continue
        c = P_(h["pos"])
        msp.add_circle(c, 150, dxfattribs=dict(layer="水-冷凝"))
        dx, dy, al = {"E": (0, 420, TA.MIDDLE_CENTER), "W": (0, -420, TA.MIDDLE_CENTER), "N": (-260, 0, TA.MIDDLE_RIGHT), "S": (260, 0, TA.MIDDLE_LEFT)}[h["wall"]]
        sh.text(h["id"][3:], c[0] + dx, c[1] + dy, 200, "水-冷凝", align=al)
        n_hv += 1
    # 立管
    for r in rs:
        c = P_(r["pos"])
        at_core = r["id"] in WC_STACKS
        rad = WC_STACK_MARK_MM if at_core else 230
        msp.add_circle(c, rad, dxfattribs=dict(layer="水-立管"))
        msp.add_line((c[0]-rad, c[1]), (c[0]+rad, c[1]), dxfattribs=dict(layer="水-立管"))
        up = r["kind"] == "J"
        if not up:
            msp.add_line((c[0], c[1]-rad), (c[0], c[1]+rad), dxfattribs=dict(layer="水-立管"))
        if at_core:
            # 同墙两根分别引往上、下空白处，外侧尺寸线不动。
            x, y = r["pos"]
            dx = {"26-JL-1": -.51, "26-WL-1": .60 if fl == "2F" else .85, "26-FL-1": .83,
                  "28-JL-1": .51, "28-WL-1": -.48, "28-FL-1": .37 if fl == "2F" else .72}[r["id"]]
            at = x + dx
            dn = r["seg"][fl]["dn"] if up else r["dn"]
            if r["kind"] == "F":
                via = [(x + rad/1000, y), (at, y+.32)]
            elif r["id"] == "28-JL-1":
                via = [(x, y+rad/1000), (x, y+.30), (at, Dp+.10)]
            else:
                via = [(x+math.copysign(rad/1000, dx), y), (at, y+.28)]
            sh.poly([P_(a) for a in via + [(at, Dp+.16)]], "水-立管", closed=False)
            if bld == "26栋":
                # 北墙外两道尺寸线间仅约 900，编号与管径分行。
                for off, txt in ((.132, r["id"][3:]), (-.132, dn_txt(dn))):
                    sh.text(txt, *sh.P(at+off, Dp+.48), 162, "水-标注", align=TA.MIDDLE_CENTER)
            else:
                sh.text("%s %s" % (r["id"][3:], dn_txt(dn)), *sh.P(at, Dp+.23),
                        167, "水-标注", align=TA.MIDDLE_RIGHT)
            continue
        sh.text("%s %s" % (r["id"][3:], dn_txt(r["seg"][fl]["dn"] if up and fl in r["seg"] else r["dn"])), c[0], c[1] + (640 if up else -640), 300, "水-标注", align=TA.MIDDLE_CENTER)
    # 水表位置（12-17 同事的计量补充，品红）：楼层表在立管旁，进楼总表在入户点；屋面那块画在三层图上
    n_wm = 0
    stack = defaultdict(int)                                     # 同一处有几块表（一层 JL-1 旁边有楼层表和进楼总表）：往图上方叠，不压下面的排水立管编号
    for m in sorted(floor_meters(D), key=lambda m: (m["total"], m["floor"] == "楼顶")):
        if m["bld"] != bld or not (m["floor"] == fl or (fl == "3F" and m["floor"] == "楼顶")):
            continue
        nm = "、".join(p["name"].split("（")[0] for p in m["pts"])
        base = MAIN_1F[bld][0] if m["total"] else D["risers"][m["riser"]]["pos"]
        k_ = (round(base[0], 1), round(base[1], 1))
        dy = 1100 + 1500 * stack[k_]
        stack[k_] += 1
        if m["total"]:
            c = P_(base)
            lab1, lab2 = "进楼总表 %s DN%d" % (m["id"], m["dn"]), "总阀后，JL-1 和干管分开之前"
        else:
            c = P_(base)
            where = "屋面" if m["floor"] == "楼顶" else CN_FLOOR[fl]
            lab1 = "%s水表 %s DN%d%s" % (where, m["id"], m["dn"], "（在屋面）" if m["floor"] == "楼顶" else "")
            lab2 = "%s %s支管起点阀门后（%s）" % (m["riser"][3:], where, nm if len(nm) <= 16 else nm[:15] + "…")
        mx, my = c[0] + 700, c[1] + dy
        # 立管旁的示意符号与表号分开排。卫生间内不压洁具、隔间门和器具数量。
        core_meter = m["total"] or m["riser"] in WC_STACKS
        if core_meter:
            extra = m["total"] or m["floor"] == "楼顶"
            symbols = {"26栋1F": (13.51, 48.60), "26栋2F": (14.06, 47.63), "26栋3F": (14.03, 47.63),
                       "28栋1F": (13.52, 48.40), "28栋2F": (14.48, 48.40), "28栋3F": (14.48, 48.40)}
            offsets = {"26栋1F": (13.96, 46.18), "26栋2F": (14.63, 44.97), "26栋3F": (14.64, 44.99),
                       "28栋1F": (11.94, 44.73), "28栋2F": (15.32, 44.55), "28栋3F": (14.56, 44.38)}
            pos = symbols[key]
            if m["total"]:
                pos = (base[0], base[1]-.48)
            mx, my = sh.P(*pos)
            x, y = offsets[key]
            if extra:
                x += .91 if key != "28栋1F" else -.91
            if key in ("26栋3F", "28栋2F"):
                # 电梯厅窄处缩成两行，表位与支管对应关系另见水施系统图。
                lab1, lab2 = "%s表 DN%d" % (where, m["dn"]), m["id"]
            if m["floor"] == "楼顶":
                # 屋面水表只在水施-09 旁注，不能把屋面表画成女卫隔间内的楼层表。
                mx, my = sh.P(x+.32, y-.17)
            sh.text(lab1, *sh.P(x, y), 183, "水-计量", align=TA.MIDDLE_LEFT)
            sh.text(lab2, *sh.P(x-.34, y), 165, "水-计量", align=TA.MIDDLE_LEFT)
        half_w, half_h = (160, 115) if core_meter else (300, 210)
        msp.add_lwpolyline([(mx-half_w, my-half_h), (mx+half_w, my-half_h),
                            (mx+half_w, my+half_h), (mx-half_w, my+half_h)], close=True,
                           dxfattribs=dict(layer="水-计量"))
        sh.text("表", mx, my, 148 if core_meter else 230, "水-计量", align=TA.MIDDLE_CENTER)
        n_wm += 1
        if core_meter:
            continue
        sh.text(lab1, mx + 450, my + 150, 260, "水-计量", align=TA.MIDDLE_LEFT)
        sh.text(lab2, mx + 450, my - 230, 220, "水-计量", align=TA.MIDDLE_LEFT)
    # 用水点
    for p in mine:
        c = P_(p["pos"])
        radius = 190 if p["pos"][1] > 45 and p["js"] in WC_STACKS else 300
        msp.add_circle(c, radius, dxfattribs=dict(layer="水-用水点"))
        sh.text("%d" % p["no"], c[0], c[1], radius, "水-用水点", align=TA.MIDDLE_CENTER)
    # 左上角：本层用水点表
    rows = []
    for p in mine:
        t = "%d %s：给 %s，排 %s%s" % (p["no"], p["name"], ("%s %s" % (p["js"][3:], dn_txt(p["dn_s"]))) if p["js"] else "—",
                                     ("%s %s" % (ws_txt(p), dn_txt(p["dn_d"]))) if (p["ws"] or p.get("nl")) else "—", "（待确认）" if p["st"] != "定" else "")
        if side_waste(p):
            t += "  同层侧排，电池仓顶禁穿板"
        rows.append((("circle", "水-用水点"), t))
    rows.append((("line", "水-给水"), "蓝实线 给水，橙虚线 排水，绿虚线 冷凝水；线旁 = 管径、坡度（走向示意）"))
    rows.append((("circle", "水-立管"), "红圈为立管试排，实测原管后定接驳，禁止据此开孔"))
    if n_wm:
        rows.append((("box", "水-计量"), "品红 = 水表（我方供，无线，不布线、不接电），装在支管起点阀门后；JL-2 不装"))
    if fl == "1F":
        rows.append((("line", "水-干管"), main_txt))
    if n_hv:
        rows.append((("circle", "水-冷凝"), "绿圈 = 外墙冷凝水立管（UPVC DN32，暖施定，共 %d 根）" % n_hv))
    notes = ["圆圈里的数字 = 用水点编号，同《用水点一览表》；红圈 = 立管，蓝实线 = 给水支管、橙虚线 = 排水支管、绿虚线 = 冷凝水管，都是走向示意；线旁的字 = 这一段的管径和坡度（i），接管做法见《卫生间、茶水间接管大样》。"
             "给水支管沿墙或吊顶内敷设（标高：贴梁底或吊顶内，接器具处沿墙下到配件高度）；除 28 栋二层茶水间同层侧排外，排水横支管在本层楼板下（下一层吊顶内）敷设，按坡度坡向立管，穿楼板处做防水套管和防火封堵；具体路由由施工单位深化。",
             "空调冷凝水不进本套的排水立管：每个室外机位一根外墙冷凝水立管（绿圈，编号和位置同暖施空调平面图），室内机的冷凝水管随冷媒管到外墙接入，立管底部排到室外雨水沟。",
             "卫生间立管沿墙试排。实测原管、结构和检修空间后定接驳与防水收口，禁止按示意坐标开孔。复核室外检查井和化粪池。"]
    if any(side_waste(p) for p in mine):
        notes.append("茶水间靠卫生间侧局部架空，地漏及洗涤盆同层侧排至 28-FL-1，禁穿电池仓顶板。复测立管接口、存水弯、坡降和防水收口后定架空高度。设接水盘和漏水报警。")
    if fl == "1F":
        notes.append("一层给水干管（蓝粗线）是走向示意：从卫生间一带的入户点沿西墙内侧到西南楼梯间，把各给水立管连起来；在顶板下敷设，不从配电箱、电房上方过，经过仓库货架上方的管段下面设接水盘；"
                     "既有入户管的位置核实以后再定走向和管径。" + (("26栋一层这条干管有一段在洁净区里（洁净区不吊顶，甲方 12-16 定，管道是露明的）：贴西墙、贴梁底敷设，做防结露保温，接头下面设接水盘，行车运行范围内管底不低于 %d；"
                                                          "洁净区里露明的水管越少越好，建议改走西外墙外侧，现场定。" % __import__("make_cad_dxf").clean26()["low"]
                                                          if __import__("make_cad_dxf").clean26()["none"] else
                                                          "26栋一层这条干管有一段在洁净区上方：走洁净吊顶以上、贴西墙敷设，洁净区内不露明，接头下面设接水盘；也可以改走西外墙外侧，现场定。") if bld == "26栋" else ""))
    return notes, rows, dict(用水点=len(mine), 立管=len(rs), 外墙冷凝水立管=n_hv)


def _near_on(a, b, p):
    """线段 a-b 上离 p 最近的点"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return a[0] + t * dx, a[1] + t * dy


# ============================================================================================ 系统图册（图纸空间，单位 mm，每张 A3）
def build_sheets(D, plan_recs, path):
    import ezdxf
    from ezdxf.enums import TextEntityAlignment as TA
    import make_fitout_set as FS
    risers, pts = D["risers"], D["pts"]

    def tw(s, h):
        return sum(h * (1.12 if ord(c) > 0x7F else 0.6) for c in s)

    def wrap_tok(s, h, maxw):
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

    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.header["$INSUNITS"] = 4
    doc.styles.add("RT_HEI", font="simhei.ttf")
    for nm, col, lw in (("稔田-图框", 7, 50), ("稔田-图框细线", 7, 18), ("稔田-说明", 7, 18), ("水-给水", 5, 50), ("水-排水", 30, 50), ("水-冷凝", 3, 35),
                        ("水-支管", 7, 25), ("水-文字", 7, 18), ("水-表格", 8, 13), ("水-箱", 5, 30), ("水-假设", 1, 18), ("水-分层", 8, 13)):
        doc.layers.add(nm, color=col, lineweight=lw)
    msp = doc.modelspace()
    frames = []

    def T(s, x, y, h, align=TA.BOTTOM_LEFT, lay="水-文字", maxw=None):
        if maxw:
            while tw(s, h) > maxw and h > 1.2:
                h -= 0.05
        if not str(s).strip():                                   # 空格子不留空文字实体（CAD 审查会当成零长度文字报）
            return h
        t = msp.add_text(s, height=h, dxfattribs=dict(layer=lay, style="RT_HEI", width=0.8))
        t.set_placement((x, y), align=align)
        return h

    def L(pts_, lay="水-支管", close=False):
        msp.add_lwpolyline(pts_, close=close, dxfattribs=dict(layer=lay))

    def Rr(x0, y0, x1, y1, lay="稔田-图框细线"):
        L([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], lay, True)

    def sheet(no, title):
        i = len(frames)
        fx0, fy0 = i * 460.0, 0.0
        fx1, fy1 = fx0 + 420, 297.0
        Rr(fx0, fy0, fx1, fy1)
        ix0, iy0, ix1, iy1 = fx0 + 25, 5.0, fx1 - 5, fy1 - 5
        Rr(ix0, iy0, ix1, iy1, "稔田-图框")
        th = 30.0
        ty = iy0 + th
        stamp_w, sign_w = 50.0, 46.0
        mx1 = ix1 - stamp_w - sign_w
        mw = mx1 - ix0
        hr = th / 2
        L([(ix0, ty), (ix1, ty)], "稔田-图框")

        def cell(x, y, w, h, k, v, hv=3.4):
            Rr(x, y, x + w, y + h)
            T(k, x + 1.5, y + h - 1.2, 2.0, TA.TOP_LEFT, "稔田-说明")
            if v:
                T(v, x + w / 2, y + h * 0.42, hv, TA.MIDDLE_CENTER, "稔田-说明", maxw=w - 3)
        x = ix0
        for k, v, f in (("建设单位", OWNER, 0.30), ("工程名称", PROJECT, 0.32), ("图名", title, 0.38)):
            cell(x, iy0 + hr, mw * f, hr, k, v)
            x += mw * f
        x = ix0
        for k, v, f in (("图号", no, 0.18), ("比例", "—", 0.18), ("日期", DATE, 0.20), ("阶段", "施工图", 0.18), ("专业", "给排水", 0.26)):
            cell(x, iy0, mw * f, hr, k, v)
            x += mw * f
        for j, k in enumerate(("设计", "校对", "审核", "审定")):
            y = iy0 + th - (j + 1) * th / 4
            Rr(mx1, y, mx1 + sign_w, y + th / 4)
            msp.add_line((mx1 + 12, y), (mx1 + 12, y + th / 4), dxfattribs=dict(layer="稔田-图框细线"))
            T(k, mx1 + 6, y + th / 8, 2.2, TA.MIDDLE_CENTER, "稔田-说明")
        Rr(ix1 - stamp_w, iy0, ix1, ty)
        T("设计单位出图章 / 注册章", ix1 - stamp_w / 2, ty - 2.2, 2.2, TA.TOP_CENTER, "稔田-说明")
        frames.append((no, title, (fx0, fy0, fx1, fy1)))
        return ix0 + 6, ty + 5, ix1 - 6, iy1 - 5

    sheets = [("%s-00" % PFX, "图纸目录", "—"), ("%s-01" % PFX, "设计说明", "—"), ("%s-02" % PFX, "用水点一览表", "—"),
              ("%s-03" % PFX, "26栋给水系统图", "—"), ("%s-04" % PFX, "26栋排水系统图", "—"),
              ("%s-05" % PFX, "28栋给水系统图", "—"), ("%s-06" % PFX, "28栋排水系统图", "—")]
    for i, key in enumerate(ORDER):
        rec = next((r for r in plan_recs if r["key"] == key), None)
        sheets.append(("%s-%02d" % (PFX, PLAN_NO0 + i), rec["title"] if rec else "%s%s给排水平面图" % (key[:3], CN_FLOOR[key[3:]]), "1:160"))
    assert len(sheets) == EXT_NO0
    sheets += [("%s-%02d" % (PFX, EXT_NO0), "卫生间、茶水间接管大样（示意）", "—"), ("%s-%02d" % (PFX, EXT_NO0 + 1), "管道安装、试验要求和冷凝水立管表", "—"),
               ("%s-%02d" % (PFX, EXT_NO0 + 2), "主要设备材料表", "—")]

    # ---------------------------------------------------------------- 水施-00 图纸目录
    x0, y0, x1, y1 = sheet(*sheets[0][:2])
    T("%s  %s" % (OWNER, PROJECT), (x0 + x1) / 2, y1 - 4, 5.6, TA.MIDDLE_CENTER)
    T("给排水系统图（水施）· 图纸目录", (x0 + x1) / 2, y1 - 14, 4.8, TA.MIDDLE_CENTER)
    cw = [24, 112, 14, 20]
    xs = [x0 + 100]
    for w in cw:
        xs.append(xs[-1] + w)
    rh, y = 6.4, y1 - 24
    for row in [("图号", "图名", "图幅", "比例")] + [(a, b, "A3", sc) for a, b, sc in sheets]:
        Rr(xs[0], y - rh, xs[-1], y)
        for j, v in enumerate(row):
            if j:
                msp.add_line((xs[j], y - rh), (xs[j], y), dxfattribs=dict(layer="稔田-图框细线"))
            T(v, xs[j] + 1.5, y - rh / 2, 2.7, TA.MIDDLE_LEFT, maxw=cw[j] - 2.5)
        y -= rh
    foot = ["本套供会审、估价和深化使用，禁止据此备料或开孔。管径按 GB 50015-2019《建筑给水排水设计标准》的表值初选，是设计底稿，",
            "图签的设计、校对、审核、审定和出图章留空，须经有资质的给排水设计单位复核、签字、盖章后才能作为施工依据。带「※」「待确认」的是假设或没定的。",
            "配套：《建筑施工图（报建）》建施、《装修全套图（补充）》装施、《配电系统图》电施、《用水点一览表》xlsx。",
            "本套不含：消防给水（原喷淋保留，不含二次喷淋）、注塑冷却水和压缩空气等工艺管道、雨水、室外管网和化粪池；这些另行出图。匠芯 11-30 施工图的给排水图以本套为准。"]
    for i, t in enumerate(foot):
        T(t, x0 + 6, y0 + 18 - i * 4.6, 2.7, maxw=x1 - x0 - 10)

    # ---------------------------------------------------------------- 水施-01 设计说明
    n_fix = defaultdict(int)
    for p in pts:
        for k, n in p["fix"]:
            n_fix[k] += n
    paras = [("h", "一、范围和依据"),
             ("p", "本套是 %s %s 的室内生活给水、排水和空调冷凝水、设备排水系统图：两栋的给水系统图、排水系统图，六层的给排水平面图和用水点一览表，共 %d 张。"
              "范围从各栋既有入户给水主管开始，到室内排水出户为止。" % (OWNER, PROJECT, len(sheets))),
             ("p", "卫生间及茶水间以匠芯图为底。28栋三层男、女卫各改一台水箱坐便器，两处内入口敞开。更衣洗手台、实验室、吧台、洗眼器按现行布局列入。"
              "要排水的设备取《设备清单及用电（按楼栋楼层）》「排水」页。两栋合计：%s。" % "、".join("%s %d" % (FIX[k]["name"], n) for k, n in n_fix.items() if FIX[k].get("count"))),
             ("h", "二、系统和管径规则")]
    paras.insert(len(paras) - 1, ("p", "第二版（2026-12-16）比第一版多的：空调冷凝水改成接暖施的外墙冷凝水立管（%d 根），取消原来每栋一根的室内冷凝水立管；28栋的茶水间废水立管、西南角给水和废水立管挪了位置，"
                                  "不进电池仓、不立在通道上；洗眼器改到楼外化学品仓门外；系统图补楼面标高、阀门、检查口、清扫口和地漏；平面图补一层给水干管、各支管的管径和坡度；"
                                  "新增接管大样、管道安装和试验要求、主要设备材料表。" % len(D["hv"])))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["rules"])]
    paras.append(("h", "三、安全和卫生要求"))
    paras += [("p", "%d. %s" % (i + 1, t)) for i, t in enumerate(STD["safety"])]
    paras.append(("h", "四、假设和待确认（图上带「待确认」）"))
    k = 0
    for p in pts:
        if p["st"] != "定" or "待" in p["note"]:
            k += 1
            paras.append(("p", "%d. %s %s：%s" % (k, p["key"], p["name"], p["note"])))
    for r in risers.values():
        if r["note"]:
            k += 1
            paras.append(("p", "%d. %s %s：%s。" % (k, r["id"], r["name"], r["note"])))
    paras.append(("h", "五、给排水平面图（%s～%s）" % (sheets[PLAN_NO0][0], sheets[PLAN_NO0 + len(ORDER) - 1][0])))
    seen = []
    for r in plan_recs:
        for t in r["notes"]:
            if t not in seen:
                seen.append(t)
    paras += [("p", t) for t in seen]
    paras.append(("h", "六、要给排水设计单位补的"))
    paras += [("p", t) for t in STD["todo"]]
    fm_ = floor_meters(D)                                        # 12-17 同事的计量补充：七、水表
    paras.append(("h", "七、水表（2026-12-17 补，按同事的《计量补充》）"))
    mt_args = [(len(fm_), sheets[3][0], sheets[5][0], sheets[PLAN_NO0][0], sheets[PLAN_NO0 + len(ORDER) - 1][0]), (sheets[EXT_NO0][0],), (sheets[EXT_NO0 + 1][0],), ()]
    paras += [("p", "%d. %s" % (i + 1, t % a_)) for i, (t, a_) in enumerate(zip(METER_RULES, mt_args))]
    a = sheet(*sheets[1][:2])
    ncol = 3
    cwid = (a[2] - a[0] - 7 * (ncol - 1)) / ncol
    cols = [(a[0] + k_ * (cwid + 7), a[1], a[0] + k_ * (cwid + 7) + cwid, a[3] - 9) for k_ in range(ncol)]
    T("给排水系统图（水施）设计说明", (a[0] + a[2]) / 2, a[3] - 3, 4.8, TA.MIDDLE_CENTER)
    fh = 2.5
    while True:
        lines = []
        for kind, t in paras:
            h = fh * (1.15 if kind == "h" else 1.0)
            lines += [(kind, ln, h) for ln in wrap_tok(t, h, cwid / 1.05)]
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

    # ---------------------------------------------------------------- 水施-02 用水点一览表
    x0, y0, x1, y1 = sheet(*sheets[2][:2])
    T("用水点一览表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    heads = ["编号", "楼层", "位置 / 用水点", "器具、设备", "给水立管", "给水支管", "排水立管", "排水支管", "数量依据", "备注"]
    cw = [10, 15, 56, 62, 17, 15, 17, 15, 34, 137]
    kk = (x1 - x0) / sum(cw)
    cw = [w * kk for w in cw]
    xs = [x0]
    for w in cw:
        xs.append(xs[-1] + w)
    rh = min(6.0, (y1 - 10 - y0 - 8) / (len(pts) + 1))
    y = y1 - 9
    ytop = y
    Rr(xs[0], y - rh, xs[-1], y, "水-表格")
    for j, v in enumerate(heads):
        T(v, (xs[j] + xs[j + 1]) / 2, y - rh / 2, 2.2, TA.MIDDLE_CENTER, maxw=cw[j] - 1.5)
    y -= rh
    for p in pts:
        lay = "水-假设" if p["st"] != "定" else "水-文字"
        row = ["%d" % p["no"], p["key"], p["name"], fx_txt(p["fix"]), p["js"][3:] if p["js"] else "—", dn_txt(p["dn_s"]), ws_txt(p), dn_txt(p["dn_d"]),
               p["src"], ("待确认；" if p["st"] != "定" else "") + p["note"]]
        Rr(xs[0], y - rh, xs[-1], y, "水-表格")
        for j, v in enumerate(row):
            al = TA.MIDDLE_LEFT if j in (2, 3, 8, 9) else TA.MIDDLE_CENTER
            xx = xs[j] + 1.2 if al == TA.MIDDLE_LEFT else (xs[j] + xs[j + 1]) / 2
            T(v, xx, y - rh / 2, 2.0, al, lay, maxw=cw[j] - 2)
        y -= rh
    for j in range(1, len(xs) - 1):
        msp.add_line((xs[j], ytop), (xs[j], y), dxfattribs=dict(layer="水-表格"))
    T("支管管径 = 这一处用水点接到立管那一段；器具自己的连接管径见设计说明第二节。红字 = 待确认。", x0, y0 + 0.5, 2.2, maxw=x1 - x0)

    # ---------------------------------------------------------------- 水施-03～06 给水 / 排水系统图
    def valve(x, y, horiz=True, lay="水-给水"):
        """阀门符号：两个对顶三角"""
        a_ = 1.2
        if horiz:
            L([(x - a_, y - a_ * 0.7), (x + a_, y + a_ * 0.7), (x + a_, y - a_ * 0.7), (x - a_, y + a_ * 0.7)], lay, True)
        else:
            L([(x - a_ * 0.7, y - a_), (x + a_ * 0.7, y + a_), (x - a_ * 0.7, y + a_), (x + a_ * 0.7, y - a_)], lay, True)

    H = D["M"].HEIGHTS
    FM = dict((("Z", m["bld"]) if m["total"] else (m["riser"], m["floor"]), m) for m in floor_meters(D))    # 12-16 分层计量的水表
    ELEV = {}
    for b_ in ("26栋", "28栋"):
        e1, e2 = H[b_ + "1F"][0], H[b_ + "1F"][0] + H[b_ + "2F"][0]
        e3 = e2 + H[b_ + "3F"][0]
        ELEV[b_] = {"1F": "±0.000", "2F": "%.3f" % (e1 / 1000.0), "3F": "%.3f" % (e2 / 1000.0), "楼顶": "%.3f" % (e3 / 1000.0)}

    def sys_sheet(si, bld, supply):
        x0, y0, x1, y1 = sheet(*sheets[si][:2])
        T(sheets[si][1], (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
        rs = [r for r in risers.values() if r["bld"] == bld and (r["kind"] == "J") == supply]
        band_x0 = x0 + 16
        top, bot = y1 - 12, y0 + 34                               # 楼层带的上、下
        hb = (top - bot) / len(FLOORS)
        ys = {f: top - (i + 0.5) * hb for i, f in enumerate(FLOORS)}
        for i, f in enumerate(FLOORS):
            L([(x0, top - (i + 1) * hb), (x1, top - (i + 1) * hb)], "水-分层")
            T(CN_FLOOR[f], x0 + 1, top - i * hb - 2.0, 3.0, TA.TOP_LEFT)
            T("楼面 %s" % ELEV[bld][f], x0 + 1, top - i * hb - 7.6, 2.0, TA.TOP_LEFT, "水-表格")
        colw = (x1 - band_x0) / len(rs)
        for ci, r in enumerate(rs):
            xr = band_x0 + ci * colw + 9
            lay = "水-给水" if supply else ("水-冷凝" if r["kind"] == "N" else "水-排水")
            fls = sorted(r["floors"], key=lambda f: FLOORS.index(f))
            vent = (not supply) and r["kind"] in ("W", "F")
            tee0 = top - FLOORS.index(fls[0]) * hb - 11.0          # 最上面一层的支管接入点
            y_top = ys[fls[0]] + hb * 0.36 if vent else (tee0 if supply else tee0 + 5.0)
            y_bot = bot - 9
            L([(xr, y_bot), (xr, y_top)], lay)
            T("%s  %s" % (r["id"], dn_txt(r["dn"]) if not supply else ""), xr - 6, top + 2.8, 3.0, TA.MIDDLE_LEFT, "水-箱", maxw=colw - 4)
            if vent:                                              # 伸顶通气
                L([(xr - 2.2, y_top), (xr + 2.2, y_top)], lay)
                T("伸顶通气 %s" % dn_txt(r["dn"]), xr + 3.5, y_top, 2.2, TA.MIDDLE_LEFT, "水-表格", maxw=colw - 16)
            for f in fls:
                yy = top - FLOORS.index(f) * hb - (hb * 0.62 if vent and f == "楼顶" else 11.0)       # 屋面的接入点在通气帽下面，不和通气帽画在一起
                ps = r["pts"][f]
                seg = r["seg"][f]
                if supply:                                        # 这一层楼面以下的立管段管径
                    T("立管 %s  %.2f L/s" % (dn_txt(seg["dn"]), seg["q"]), xr + 1.5, top - (FLOORS.index(f) + 1) * hb + 2.8, 2.3, TA.MIDDLE_LEFT, "水-箱", maxw=colw - 12)
                if not ps:
                    continue
                fm = FM.get((r["id"], f)) if supply else None
                xt = xr + (13.5 if fm else 8.0)                   # 12-16 分层计量：阀门后面接远传水表，支管文字往右让
                L([(xr, yy), (xt - 1.0, yy)], lay)
                msp.add_circle((xr, yy), 0.5, dxfattribs=dict(layer=lay))
                if supply:                                        # 每层支管起点的阀门
                    valve(xr + 3.6, yy, True, lay)
                if fm:
                    L([(xr + 7.0, yy - 1.5), (xr + 11.0, yy - 1.5), (xr + 11.0, yy + 1.5), (xr + 7.0, yy + 1.5)], lay, True)
                    T("表", xr + 9.0, yy, 1.8, TA.MIDDLE_CENTER, "水-表格")
                    T(fm["id"], xr + 1.0, yy - 3.4, 1.5, TA.MIDDLE_LEFT, "水-表格", maxw=xt - xr - 2.0)      # 只写表号，不压右边的器具文字（表口径同支管）
                yt = yy + 1.2
                for p in ps:
                    dn = p["dn_s"] if supply else p["dn_d"]
                    fx = [(k, n) for k, n in p["fix"] if (FIX[k].get("q") if supply else (FIX[k].get("qd") or FIX[k].get("dnd")))]
                    t1 = "%d %s  支管 %s" % (p["no"], p["name"], dn_txt(dn))
                    if not supply:
                        n_wc = sum(n for k, n in p["fix"] if FIX[k].get("wc"))
                        n_fx = sum(n for k, n in p["fix"] if FIX[k].get("count") and not k.startswith("地漏"))
                        t1 += " i=%s" % SLOPE.get(dn, "0.026") + ("，起点设清扫口" if (n_wc >= 2 or n_fx >= 3) else "")
                    t2 = fx_txt(fx) if fx else ""
                    layt = "水-假设" if p["st"] != "定" else "水-文字"
                    T(t1, xt, yt, 2.5, TA.MIDDLE_LEFT, layt, maxw=colw - 11 - (xt - xr))
                    if t2:
                        T(t2, xt, yt - 3.2, 2.1, TA.MIDDLE_LEFT, "水-表格", maxw=colw - 11 - (xt - xr))
                    yt -= 7.8
            if vent:                                              # 检查口：最底层和有卫生器具的最高层必须设，中间每隔一层（GB 50242-2002 第 5.2.6 条）
                inner = [f for f in fls if f != "楼顶"]
                with_pts = [f for f in inner if r["pts"][f]]
                need = set([inner[-1]] + ([with_pts[0]] if with_pts else []))
                for f in inner:
                    if f in need:
                        yf = top - (FLOORS.index(f) + 1) * hb + 6.0
                        L([(xr - 1.3, yf - 1.0), (xr + 1.3, yf - 1.0), (xr + 1.3, yf + 1.0), (xr - 1.3, yf + 1.0)], lay, True)
                        T("检查口，中心距地 1.0 m", xr + 2.2, yf, 1.9, TA.MIDDLE_LEFT, "水-表格", maxw=colw - 14)
            # 底部
            yb = bot - 9
            if supply:
                L([(xr - 5, yb), (xr, yb)], lay)
                valve(xr, yb + 4.0, False, lay)
                T("接 1F 给水干管，立管底设阀门和泄水口", xr + 1.5, yb - 3.0, 2.2, TA.MIDDLE_LEFT, "水-表格", maxw=colw - 12)
            else:
                L([(xr, yb), (xr + 6, yb)], lay)
                t = STD["outlet"][r["kind"]]
                for i, ln in enumerate(wrap_tok("%s，q=%.2f L/s%s。%s" % (dn_txt(r["dn"]), r["q"], "，立管通水能力 %.1f L/s" % r["cap"] if r.get("cap") else "", t), 2.0, colw - 12)[:5]):
                    T(ln, xr + 7.5, yb + 1.0 - i * 3.0, 2.0, TA.MIDDLE_LEFT, "水-表格")
        if supply:
            qt = sum(r["q"] for r in rs)
            yb = bot - 9
            L([(x0 + 2, yb), (band_x0 + (len(rs) - 1) * colw + 9, yb)], "水-给水")
            T("接原入户给水主管", x0 + 2, yb - 3.2, 2.2, TA.MIDDLE_LEFT, "水-假设")
            T("总阀后用我方的无线表 %s（位置待现场核实）" % next((m["id"] for m in FM.values() if m["total"] and m["bld"] == bld), ""), x0 + 2, yb - 6.4, 2.0, TA.MIDDLE_LEFT, "水-表格")
            valve(x0 + 8, yb, True, "水-给水")
            L([(x0 + 11.5, yb - 1.5), (x0 + 15.5, yb - 1.5), (x0 + 15.5, yb + 1.5), (x0 + 11.5, yb + 1.5)], "水-给水", True)
            T("表", x0 + 13.5, yb, 1.8, TA.MIDDLE_CENTER, "水-表格")
            note = ("1F 给水干管沿顶板下敷设，把各立管连起来；各立管流量简单相加 %.2f L/s，干管管径和既有入户管够不够由给排水设计按水压核算。每层支管起点设阀门，卫生间、茶水间、实验室各自能单独关。"
                    "水表（12-17 补）：JL-1 每层支管和屋面支管各装一块，28栋 JL-3 三层支管一块，装在支管起点阀门后；本层卫生间、茶水间、设备的管都从表后接，不另从立管上开口。JL-2 不装。"
                    "表我方供，装修公司装：明装，两端用活接，表前后留直管段（见 %s 第五节）；表是无线的，不布线、不接电。"
                    "立管段旁的数 = 这一层楼面以下那段的管径和设计流量。" % (qt, sheets[EXT_NO0 + 1][0]))
        else:
            note = "除 28 栋二层茶水间同层侧排外，排水横支管在本层楼板下敷设，坡度见设计说明；立管的检查口和横管的清扫口按规范设，立管底部转弯宜用两个 45° 弯头。空调冷凝水、开水器排水是间接排水，不直接接污水管。出户位置、室外检查井和化粪池待现场核实。"
            note += ("立管上的方框 = 检查口；塑料排水立管每层设伸缩节（层高超过 4 m 的设两个）。空调冷凝水不进本图的立管：每个室外机位一根外墙冷凝水立管（UPVC DN32，%s 共 %d 根，见暖施和 %s），底部排到室外雨水沟。"
                     % (bld, sum(1 for h in D["hv"].values() if h["bld"] == bld), sheets[EXT_NO0 + 1][0]))
        for i, ln in enumerate(wrap_tok(note, 2.2, (x1 - x0) / 1.04)[:4]):
            T(ln, x0, y0 + 9.8 - i * 3.2, 2.2)

    sys_sheet(3, "26栋", True)
    sys_sheet(4, "26栋", False)
    sys_sheet(5, "28栋", True)
    sys_sheet(6, "28栋", False)

    # ---------------------------------------------------------------- 12-16 新增：接管大样、安装和试验要求、材料表
    def tbl(x0, x1, ytop, heads, cw, rows, rh=4.8, hh=2.0, left=()):
        k_ = (x1 - x0) / float(sum(cw))
        cw = [w * k_ for w in cw]
        xs = [x0]
        for w in cw:
            xs.append(xs[-1] + w)
        y = ytop
        for ri, row in enumerate([heads] + rows):
            Rr(xs[0], y - rh, xs[-1], y, "水-表格")
            for j, v in enumerate(row):
                v = "" if v is None else str(v)
                if j in left and ri:
                    T(v, xs[j] + 1.2, y - rh / 2, hh, TA.MIDDLE_LEFT, maxw=cw[j] - 2)
                else:
                    T(v, (xs[j] + xs[j + 1]) / 2, y - rh / 2, hh, TA.MIDDLE_CENTER, maxw=cw[j] - 1.6)
            y -= rh
        for j in range(1, len(xs) - 1):
            msp.add_line((xs[j], ytop), (xs[j], y), dxfattribs=dict(layer="水-表格"))
        return y

    # ---- 接管大样
    x0, y0, x1, y1 = sheet(*sheets[EXT_NO0][:2])
    T("卫生间、茶水间接管大样（示意，不按比例）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    SAN = ("蹲便器", "坐便器", "小便器", "洗手盆", "洗涤盆", "拖布池", "开水器", "地漏")
    groups = OrderedDict()
    for p in pts:
        if (p["js"] or p["ws"]) and all(k in SAN for k, _n in p["fix"]) and sum(n for _k, n in p["fix"]) >= 2:
            groups.setdefault(tuple(p["fix"]), []).append(p)
    ncol = 2
    nrow = int(math.ceil(len(groups) / float(ncol)))
    cw_ = (x1 - x0 - 8) / ncol
    ch_ = min(62.0, (y1 - 10 - y0 - 18) / max(1, nrow))
    for gi, (fix, plist) in enumerate(groups.items()):
        cx0 = x0 + (gi % ncol) * (cw_ + 8)
        ctop = y1 - 10 - (gi // ncol) * ch_
        Rr(cx0, ctop - ch_ + 2, cx0 + cw_, ctop, "水-表格")
        T("%s 型：%s" % ("ABCDEFGHJK"[gi], "；".join("%s %s（用水点 %d）" % (p["key"], p["name"], p["no"]) for p in plist)), cx0 + 2, ctop - 3.2, 2.4, TA.MIDDLE_LEFT, maxw=cw_ - 4)
        T("器具：%s" % fx_txt(list(fix)), cx0 + 2, ctop - 7.0, 2.0, TA.MIDDLE_LEFT, "水-表格", maxw=cw_ - 4)
        taps = [k for k in SAN for kk, n in fix if kk == k for _i in range(n)]
        n = len(taps)
        xr = cx0 + 14
        dx = min(15.0, (cw_ - 44) / max(1, n))
        xs_ = [xr + 13 + i * dx for i in range(n)]
        ysup, yfix, ydr = ctop - 17, ctop - 29, ctop - 42
        js = sorted(set(p["js"][3:] for p in plist if p["js"]))
        ws = sorted(set(p["ws"][3:] for p in plist if p["ws"]))
        if js:
            L([(xr - 4, ysup + 5), (xr - 4, ydr - 7)], "水-给水")
            T(" / ".join(js), xr - 4, ysup + 7, 2.0, TA.MIDDLE_CENTER, "水-给水")
        if ws:
            L([(xr + 1, ysup + 5), (xr + 1, ydr - 7)], "水-排水")
            T(" / ".join(ws), xr + 1, ydr - 9, 2.0, TA.MIDDLE_CENTER, "水-排水")
        sup = [i for i, k in enumerate(taps) if FIX[k].get("q")] if js else []
        drn = [i for i, k in enumerate(taps) if FIX[k].get("dnd")] if ws else []
        for i, k in enumerate(taps):
            Rr(xs_[i] - 4.2, yfix - 2.6, xs_[i] + 4.2, yfix + 2.6, "水-用水点")
            T(FIX[k]["name"].replace("直通式", ""), xs_[i], yfix, 1.7, TA.MIDDLE_CENTER, maxw=7.8)
        if sup:
            L([(xr - 4, ysup), (xs_[sup[-1]], ysup)], "水-给水")
            valve(xr + 3, ysup, True, "水-给水")
            last = None
            for j, i in enumerate(sup):
                L([(xs_[i], ysup), (xs_[i], yfix + 2.6)], "水-给水")
                fx = {}
                add_fx(fx, [(taps[t], 1) for t in sup[j:]])
                dn = max([supply_dn(supply_flow(fx))[0]] + [FIX[k].get("dn") or 0 for k in fx])
                xa = xs_[sup[j - 1]] if j else xr + 6
                if dn != last:
                    T(dn_txt(dn), (xa + xs_[i]) / 2, ysup + 1.9, 1.8, TA.MIDDLE_CENTER, "水-给水")
                    last = dn
        if drn:
            L([(xr + 1, ydr), (xs_[drn[-1]], ydr)], "水-排水")
            last = None
            for j, i in enumerate(drn):
                L([(xs_[i], yfix - 2.6), (xs_[i], ydr)], "水-排水")
                fx = {}
                add_fx(fx, [(taps[t], 1) for t in drn[j:]])
                dn = max(FIX[k]["dnd"] for k in fx)
                if any(FIX[k].get("wc") for k in fx):
                    dn = max(dn, 100)
                if fx.get("小便器", 0) >= 3 or (dn < 75 and drain_flow(fx) > STD["q_branch50"]):
                    dn = max(dn, 75)
                xa = xs_[drn[j - 1]] if j else xr + 1
                if dn != last:
                    T("%s i=%s" % (dn_txt(dn), SLOPE.get(dn, "0.026")), (xa + xs_[i]) / 2, ydr - 2.1, 1.8, TA.MIDDLE_CENTER, "水-排水", maxw=max(8.0, xs_[i] - xa + 6))
                    last = dn
            n_wc = sum(1 for k in taps if FIX[k].get("wc"))
            n_fx = sum(1 for k in taps if FIX[k].get("count") and not k.startswith("地漏"))
            if n_wc >= 2 or n_fx >= 3:
                xe = xs_[drn[-1]]
                L([(xe, ydr), (xe + 4, ydr)], "水-排水")
                L([(xe + 4, ydr - 1.2), (xe + 4, ydr + 1.2)], "水-排水")
                T("清扫口", xe + 5, ydr, 1.8, TA.MIDDLE_LEFT, "水-排水")
        if drn:
            T("← 坡向立管", xr + 8, ydr + 1.9, 1.7, TA.MIDDLE_LEFT, "水-排水")
    foot = ["接管示意不按比例，器具位置见现行建筑平面图。28栋三层 F、G 型各设一台短款水箱坐便器，复测坑距并核隔间门净距。蓝线为给水（PPR），橙线为排水（UPVC）。",
            "给水横管沿墙或吊顶内走，到器具处沿墙下到配件高度（见 %s 的安装高度表），支管起点设阀门；除 28 栋二层茶水间同层侧排外，排水横支管在本层楼板下（下一层吊顶内），按 i 坡向立管。大便器排水管和带大便器的横管 DN100。" % sheets[EXT_NO0 + 1][0],
            "开水器的排水是间接排水：排到旁边的地漏或洗涤盆，不直接接排水管。地漏水封深度不小于 50 mm；卫生间、茶水间楼地面做防水，蓄水试验合格后再贴砖。"]
    lt = "ABCDEFGHJK"                                            # 12-17 同事的计量补充：哪些型接在本层水表后面
    on_m = [lt[gi] for gi, (_f, pl) in enumerate(groups.items()) if any(p["js"] and p["js"] not in NO_METER for p in pl)]
    off_m = [lt[gi] for gi, (_f, pl) in enumerate(groups.items()) if pl and all((p["js"] or "") in NO_METER for p in pl if p["js"])]
    foot.append("水表（2026-12-17 补）：%s 型都接在本层水表后面（表在本层支管起点阀门后，见 %s、%s），不单独从立管上开口%s。"
                % ("、".join(on_m) or "—", sheets[3][0], sheets[5][0], ("；%s 型接 JL-2，不装表" % "、".join(off_m)) if off_m else ""))
    for i, t in enumerate(foot):
        T(t, x0, y0 + 13.2 - i * 3.6, 2.2, maxw=x1 - x0)

    # ---- 管道安装、试验要求和冷凝水立管表
    x0, y0, x1, y1 = sheet(*sheets[EXT_NO0 + 1][:2])
    T("管道安装、试验要求和冷凝水立管表", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    xm = x0 + (x1 - x0) * 0.54
    y = y1 - 13
    T("一、安装和试验要求", x0, y, 2.9)
    y -= 5.0
    for i, t in enumerate(STD2["install"]):
        for j, ln in enumerate(wrap_tok("%d. %s" % (i + 1, t), 2.15, (xm - 6 - x0) / 1.05)):
            T(ln if j == 0 else "   " + ln, x0, y, 2.15)
            y -= 3.35
        y -= 0.9
    T("以上数值 2026-12-16 查自消防规范网转载的规范原文，多数只有一处来源，表格是看图抄的，定稿前由设计单位对照正式文本核对。", x0, y - 1.0, 2.0, TA.BOTTOM_LEFT, "水-假设", maxw=xm - 6 - x0)
    yr = y1 - 13
    T("二、外墙冷凝水立管（位置和编号同暖施空调平面图；UPVC DN32，底部排到室外雨水沟）", xm, yr, 2.6, maxw=x1 - xm)
    yr -= 3.0
    WALL = {"E": "东", "W": "西", "S": "南", "N": "北"}
    half = (x1 - xm - 4) / 2.0
    ybs = []
    for k, bld in enumerate(("26栋", "28栋")):
        rows = [[h["id"], WALL[h["wall"]] + "墙外", "%.1f" % h["s"], "、".join(sorted(h["floors"])), "%d" % h["n"], "；".join(h["extra"])] for h in D["hv"].values() if h["bld"] == bld]
        xa = xm + k * (half + 4)
        ybs.append(tbl(xa, xa + half, yr, ["编号", "位置", "沿墙 m", "接入层", "室内机", "另接"], [17, 12, 11, 16, 10, 22], rows, rh=4.2, hh=1.9, left=(5,)))
    yr = min(ybs) - 2.5
    T("沿墙 m = 从南墙（东、西墙）或西墙（南、北墙）内边起量的距离；室内机台数是暖施按匠芯 11-30 图统计的。", xm, yr, 1.9, TA.TOP_LEFT, "水-表格", maxw=x1 - xm)
    yr -= 7.5
    T("三、支吊架最大间距（m）和排水横管坡度（‰）", xm, yr, 2.6)
    yr -= 3.0
    yr = tbl(xm, x1, yr, ["PPR 给水管 管径 mm"] + ["%d" % q[0] for q in STD2["sup_ppr"]], [40] + [14] * len(STD2["sup_ppr"]),
             [["立管"] + ["%g" % q[1] for q in STD2["sup_ppr"]], ["水平管（冷水）"] + ["%g" % q[2] for q in STD2["sup_ppr"]]], rh=4.4)
    yr = tbl(xm, x1, yr - 2.5, ["UPVC 排水管 管径 mm"] + ["%d" % q[0] for q in STD2["sup_pvc"]], [40] + [24.5] * len(STD2["sup_pvc"]),
             [["立管支架间距"] + ["%g" % q[1] for q in STD2["sup_pvc"]], ["横管支架间距"] + ["%g" % q[2] for q in STD2["sup_pvc"]],
              ["标准坡度 ‰"] + ["%d" % q[3] for q in STD2["sup_pvc"]], ["最小坡度 ‰"] + ["%d" % q[4] for q in STD2["sup_pvc"]]], rh=4.4)
    T("塑料管的管径指公称外径：DN15、20、25、32、40、50 的 PPR 管常规对应 de20、25、32、40、50、63；DN50、75、100、150 的 UPVC 管对应 de50、75、110、160（订货按厂家样本核）。",
      xm, yr - 1.5, 1.9, TA.TOP_LEFT, "水-表格", maxw=x1 - xm)
    yr -= 10.5
    T("四、卫生器具和给水配件的安装高度（mm，设计无要求时）", xm, yr, 2.6)
    yr -= 3.0
    yr = tbl(xm, x1, yr, ["器具", "器具安装高度", "给水配件高度"], [44, 40, 80], [list(q) for q in STD2["height"]], rh=4.6, left=(0, 2))
    # 五、水表安装（12-17 用户「完全按照同事的来」：同事的《计量补充》）
    yr -= 7.0
    T("五、水表安装（2026-12-17 补）", xm, yr, 2.6)
    ys_ = yr - 11.0
    xs0 = xm + 3
    xe_ = min(x1 - 4, xs0 + 150)
    L([(xs0, ys_), (xe_, ys_)], "水-给水")
    L([(xe_ - 2.2, ys_ + 1.0), (xe_, ys_), (xe_ - 2.2, ys_ - 1.0)], "水-给水")
    T("来水", xs0, ys_ + 1.6, 1.8, TA.BOTTOM_LEFT, "水-表格")
    T("去本层用水点", xe_, ys_ + 1.6, 1.8, TA.BOTTOM_RIGHT, "水-表格")
    valve(xs0 + 15, ys_, True, "水-给水")
    T("支管起点阀门", xs0 + 15, ys_ - 4.2, 1.7, TA.TOP_CENTER, "水-表格")
    T("（已有）", xs0 + 15, ys_ - 6.6, 1.7, TA.TOP_CENTER, "水-表格")

    def union_(x):
        L([(x - 0.6, ys_ - 1.6), (x - 0.6, ys_ + 1.6)], "水-给水")
        L([(x + 0.6, ys_ - 1.6), (x + 0.6, ys_ + 1.6)], "水-给水")
        T("活接", x, ys_ - 2.4, 1.6, TA.TOP_CENTER, "水-表格")
    xu1, xmt, xu2 = xs0 + 27, xs0 + 82, xs0 + 117
    union_(xu1)
    union_(xu2)
    Rr(xmt - 5, ys_ - 2.2, xmt + 5, ys_ + 2.2, "水-给水")
    T("表", xmt, ys_, 2.0, TA.MIDDLE_CENTER, "水-给水")
    T("水表（我方供，无线）", xmt, ys_ - 3.2, 1.7, TA.TOP_CENTER, "水-表格")
    for xa_, xb2, txt in ((xu1 + 2, xmt - 6, "表前直管段：长 ≥ 10 倍管径"), (xmt + 6, xu2 - 2, "表后直管段：长 ≥ 5 倍管径")):
        yd = ys_ + 4.5
        L([(xa_, yd), (xb2, yd)], "水-表格")
        L([(xa_, yd - 1.0), (xa_, yd + 1.0)], "水-表格")
        L([(xb2, yd - 1.0), (xb2, yd + 1.0)], "水-表格")
        T(txt, (xa_ + xb2) / 2, yd + 1.0, 1.7, TA.BOTTOM_CENTER, "水-表格", maxw=xb2 - xa_)
    yr = ys_ - 12.5
    for i, t in enumerate(["位置：支管起点阀门后；进楼总表在总阀后。本层的管都从表后接，不另从立管上开口。",
                           "明装：不封进吊顶、不埋地，表盘朝外，能看到、能换。",
                           "表和管同径，前后不变径；两端用活接，换表不用动管。直管段长度以所选表的说明书为准，例：DN40 表前约 0.4 m、表后约 0.2 m。",
                           "试压、冲洗时先装一段短管代替表，冲洗干净后再装表。",
                           "表是无线的：不布线、不接电；装之前在表位看一下手机有没有信号。"]):
        for j, ln in enumerate(wrap_tok("%d. %s" % (i + 1, t), 2.0, (x1 - xm - 2) / 1.05)):
            T(ln if j == 0 else "   " + ln, xm, yr, 2.0)
            yr -= 3.1

    # ---- 主要设备材料表
    x0, y0, x1, y1 = sheet(*sheets[EXT_NO0 + 2][:2])
    T("主要设备材料表（按图示统计，给报价和备料用）", (x0 + x1) / 2, y1 - 3, 4.6, TA.MIDDLE_CENTER)
    mrows = [[str(i + 1)] + list(m_) for i, m_ in enumerate(materials(D))]
    half_n = int(math.ceil(len(mrows) / 2.0))
    wcol = (x1 - x0 - 6) / 2.0
    ybs = []
    for k, part in enumerate((mrows[:half_n], mrows[half_n:])):
        xa = x0 + k * (wcol + 6)
        ybs.append(tbl(xa, xa + wcol, y1 - 9, ["序号", "名称", "规格", "单位", "数量", "备注"], [9, 40, 52, 9, 12, 66], part, rh=min(6.0, (y1 - 9 - y0 - 14) / (half_n + 1.0)), left=(1, 2, 5)) if part else y1 - 9)
    T("管长是按平面图上的走向估的（支管 = 用水点到立管的直角距离 × 1.2 + 2 m，立管 = 层高之和），只用来估价，订货以现场实测为准。de = 塑料管公称外径，按常规对应写的。", x0, min(ybs) - 4.5, 2.2, maxw=x1 - x0)

    import dxf_view
    dxf_view.fit_view(doc)
    doc.saveas(path + ".tmp")
    ezdxf.readfile(path + ".tmp")
    os.replace(path + ".tmp", path)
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
    ws = wb.active
    ws.title = "用水点"
    ws["A1"] = "稔田厂区用水点一览（%s）" % DATE
    ws["A1"].font = f_t
    ws["A2"] = "和《给排水系统图（水施）》同一套数。管径按 GB 50015-2019 表值初选，须给排水设计复核；黄色 = 待确认。"
    ws["A2"].font = f_s
    H = ["编号", "楼栋楼层", "位置 / 用水点", "器具、设备", "给水立管", "给水支管", "给水流量 L/s", "排水立管", "排水支管", "排水流量 L/s", "数量依据", "状态", "备注"]
    Wd = [6, 10, 30, 34, 10, 9, 10, 10, 9, 10, 20, 8, 60]
    for c, (h, w) in enumerate(zip(H, Wd), 1):
        x = ws.cell(4, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(c)].width = w
    r = 5
    for p in D["pts"]:
        vals = [p["no"], p["key"], p["name"], fx_txt(p["fix"]), p["js"] or "", dn_txt(p["dn_s"]) if p["dn_s"] else "", round(p["qs"], 2) or None,
                ws_txt(p, False) if (p["ws"] or p.get("nl")) else "", dn_txt(p["dn_d"]) if p["dn_d"] else "", round(p["qd"], 2) or None, p["src"], p["st"], p["note"]]
        for c, v in enumerate(vals, 1):
            x = ws.cell(r, c, v)
            x.font, x.border, x.alignment = f_n, bd, wrap_
            if p["st"] != "定":
                x.fill = fill_a
        r += 1
    ws.freeze_panes = "A5"
    w2 = wb.create_sheet("立管")
    H = ["立管", "楼栋", "类别", "说明", "管径", "设计流量 L/s", "通水能力 L/s", "各层所带的用水点", "备注"]
    Wd = [12, 7, 9, 36, 8, 12, 12, 70, 50]
    for c, (h, w) in enumerate(zip(H, Wd), 1):
        x = w2.cell(1, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w2.column_dimensions[get_column_letter(c)].width = w
    r = 2
    for rid, rr in D["risers"].items():
        per = "；".join("%s：%s" % (f, "、".join(p["name"] for p in rr["pts"][f])) for f in FLOORS if rr["pts"].get(f))
        vals = [rid, rr["bld"], KIND_CN[rr["kind"]], rr["name"], dn_txt(rr["dn"]), round(rr["q"], 2), rr.get("cap"), per, rr["note"]]
        for c, v in enumerate(vals, 1):
            x = w2.cell(r, c, v)
            x.font, x.border, x.alignment = f_n, bd, wrap_
        r += 1
    w4 = wb.create_sheet("材料")
    w4["A1"] = "主要设备材料表（按图示统计，管长是估的，订货以实测为准）"
    w4["A1"].font = f_b
    for c, (h, w) in enumerate(zip(["序号", "名称", "规格", "单位", "数量", "备注"], [6, 30, 44, 7, 9, 56]), 1):
        x = w4.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w4.column_dimensions[get_column_letter(c)].width = w
    for i, m_ in enumerate(materials(D)):
        for c, v in enumerate([i + 1] + list(m_), 1):
            x = w4.cell(4 + i, c, v)
            x.font, x.border, x.alignment = f_n, bd, wrap_
    w5 = wb.create_sheet("外墙冷凝水立管")
    w5["A1"] = "外墙冷凝水立管（位置和编号同暖施；UPVC DN32，底部排到室外雨水沟）"
    w5["A1"].font = f_b
    for c, (h, w) in enumerate(zip(["编号", "楼栋", "所在外墙", "沿墙位置 m", "接入楼层", "室内机台数", "本套另接的"], [12, 8, 10, 12, 14, 12, 50]), 1):
        x = w5.cell(3, c, h)
        x.font, x.fill, x.border, x.alignment = f_b, fill_h, bd, Alignment(horizontal="center", vertical="center", wrap_text=True)
        w5.column_dimensions[get_column_letter(c)].width = w
    for i, h in enumerate(D["hv"].values()):
        for c, v in enumerate([h["id"], h["bld"], {"E": "东", "W": "西", "S": "南", "N": "北"}[h["wall"]], h["s"], "、".join(sorted(h["floors"])), h["n"], "；".join(h["extra"])], 1):
            x = w5.cell(4 + i, c, v)
            x.font, x.border, x.alignment = f_n, bd, wrap_
    w6 = wb.create_sheet("安装和试验")
    w6.column_dimensions["A"].width = 150
    w6["A1"] = "管道安装和试验要求（查自规范原文的转载，定稿前由设计单位核对）"
    w6["A1"].font = f_b
    for i, t in enumerate(STD2["install"]):
        x = w6.cell(3 + i, 1, "%d. %s" % (i + 1, t))
        x.font, x.alignment = f_n, wrap_
    w3 = wb.create_sheet("说明")
    w3.column_dimensions["A"].width = 150
    r = 1
    for h, ts in (("系统和管径规则", STD["rules"]), ("安全和卫生要求", STD["safety"]), ("要给排水设计单位补的", STD["todo"])):
        w3.cell(r, 1, h).font = f_b
        r += 1
        for t in ts:
            x = w3.cell(r, 1, t)
            x.font, x.alignment = f_n, wrap_
            r += 1
        r += 1
    wb.save(path)


def main():
    import subprocess
    import tempfile
    import make_power_system as PS
    os.makedirs(OUTDIR, exist_ok=True)
    D = get_design()
    tmp = tempfile.mkdtemp(prefix="rt_ws_")
    plan = os.path.join(OUTDIR, "稔田厂区给排水平面图_%s.dxf" % TAG)
    ext = dict(kind="wplan", name="给排水平面图", start=PLAN_NO0, disc="给排水", pfx=PFX, keep=PLAN_KEEP, layers=PLAN_LAYERS, module="make_water_system", func="plan_draw",
               out=plan, legend="本层用水点", ref="%s-01《设计说明》" % PFX)
    env = dict(os.environ, RT_CD="1", RT_FS_KIND="wplan", RT_FS_EXT=json.dumps(ext, ensure_ascii=False), RT_FS_OUT=OUTDIR, RT_FS_LOG=os.path.join(tmp, "wplan.json"),
               PYTHONIOENCODING="utf-8", RT_CAD_DATE=DATE)
    for v in ("RT_CAD_ONLY", "RT_CD_LOG", "RT_CD_SET", "RT_CD_NO_START", "RT_CAD_OUT"):
        env.pop(v, None)
    say("给排水平面图（子进程）…")
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "make_fitout_set.py")], cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = r.stdout.decode("utf-8", "replace")
    if r.returncode != 0:
        raise SystemExit("给排水平面图出错：\n" + log[-5000:])
    say("\n".join(ln for ln in log.splitlines() if "给排水平面图" in ln or ln.startswith("saved")))
    recs = json.load(open(os.path.join(tmp, "wplan.json"), encoding="utf-8"))["recs"]
    sysdxf = os.path.join(OUTDIR, "稔田厂区给排水系统图_%s.dxf" % TAG)
    frames, sheets = build_sheets(D, recs, sysdxf)
    say("saved", sysdxf, "%d 张" % len(frames))
    xlsx = os.path.join(OUTDIR, "稔田厂区用水点一览表_%s.xlsx" % TAG)
    write_xlsx(D, xlsx)
    say("saved", xlsx)
    if os.environ.get("RT_WS_NOPDF") == "1":
        return
    jobs = [(sysdxf, no, box) for no, _t, box in frames] + [(plan, r_["no"], r_["box"]) for r_ in recs]
    out_pdf = os.path.join(OUTDIR, "稔田厂区给排水系统图（水施）_%s.pdf" % TAG)
    PS.render_pdf(jobs, out_pdf, title="给排水系统图（水施）")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        main()
