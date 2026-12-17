# -*- coding: utf-8 -*-
"""稔田厂区 监控摄像机点位图（六层各一张，A3 1:160）+ 说明汇总页 + 点位表。

2026-12-10 Alain 提议「装修开始前先装海康监控，既做安防，也录 VR / 宣传素材」→ 我们的建议是不另买一套，改匠芯 11-26 弱电预算书里
已有的 82 台摄像机（海康 DS-IPC-B12HV3-LA，200 万）：关键点位升 800 万，其余用报价机型 → 用户「出摄像机点位图」。

点位按楼层模型自动排（和平面布置图同一个模型）。2026-12-11 用户「尽量覆盖全面」→ 覆盖目标从 90% 提到 99%，办公类房间、楼梯间、电房、
室外四周都排上；办公类房间里的点位同日确认保留。规则：
  1. 出入口：1F 外墙卷帘门、装卸口、疏散门、连廊门洞用 800 万，对着门；每层楼梯口、货梯口用 200 万，对着门。
  2. 大厅全景：150 ㎡ 以上的车间 / 大厅每个 1 台 800 万（400 ㎡ 以上 2 台），只装在外墙或结构柱上，
     而且离要新砌的隔墙、外墙洞口不少于 1 m（12-11 用户：现在还没有砌墙，结构会有改动——这批要先装，不能挡着砌墙、开洞）。
  3. 仓库：名字带「仓」的仓房和留样室先用 800 万补到 90%，再用 200 万补到 99%；28栋1F 机器人货架区按车间算，用 200 万。
  4. 其余车间、通道、功能房、办公类房间（办公、会议、培训、接待、文控）：用 200 万（2.8 / 4 / 6 mm）补到每个区域 99%；再加一台增加不到 3.5 ㎡ 就停（先装那批让开新墙以后，3 ㎡ 要 130 台，超过两台录像机的 128 路；3.5 ㎡ 是 126 台，各层覆盖率仍是 98–99%）。
  5. 不设：卫生间、更衣、茶水间；6 ㎡ 以下的小间。也不正对卫生间、更衣区的门口（8 m 以内、门正面 45° 以内、看得到门口的朝向不用）。
  6. 楼梯间、电房（核心筒，内部没有建模）：每间 1 台，位置示意；首层带外门的楼梯间用 800 万对着外门，其余 200 万。
  7. 室外：四周外墙。东、西外墙中部各 2 台背靠背沿墙看南北；26栋南端、28栋北端各 1 台；两栋之间连廊两侧各 1 台。800 万 4 mm。
  8. 施工前先装（12-11 用户：还是要先装一部分拍视频；现在还没砌墙、结构会有改动；先只考虑施工前安装的点位）：
     按现在的状态选——新墙没砌、设备没进场，只有外墙、柱、核心筒挡视线。800 万 2.8 mm，只装在现有外墙 / 结构柱上，离待砌的墙和
     外墙洞口不少于 1 m。目标是现在看得到的地面最多，同时兼顾隔墙砌完以后还有用；每层看到 90% 或再加一台增加不到 40 ㎡ 就停，
     每层最多 5 台（共 34 台；12-14 用户：28 台也可以，40 台以内可以接受）。另加西侧室外 4 台。编号带 E。
     只出先装时另出《施工前先装设备采购清单》（12-14 用户：把设备清单给我，包括设备型号，要采购了）：型号核实情况逐项写明。完工后留作正式监控，完整方案围绕它们排（先装的排在最前面）。
不到 0.9 m 宽的夹缝（货架背后、柱子和墙之间）不算要覆盖的地面。
「覆盖」= 这一点在画面上每米不少于 62.5 像素（DORI「观察」级：看得清人在做什么），按镜头水平视场角、分辨率和距离算，30 m 封顶；
出入口按「辨认」级（每米 125 像素）算，离门不超过 10 m，摄像机在门正面 65° 以内。安装点只取墙面、柱面、核心筒墙，不装在货架上（12-10 用户：点位别放到货架上）。
墙、门（按关着算，门洞除外）、柱、楼梯间 / 卫生间等核心筒、28栋1F 货架挡视线；注塑机、产线等设备不挡（摄像机 3 m 以上，从上面看），但注塑机和 3 ㎡ 以上设备占的地不算要覆盖的面积。
读：make_cad_dxf.floor_data / draw_floor（墙、门、房间、设备、货架），make_fire_dxf.exits_1f / exits_upper（出入口、楼梯口、核心筒）。
出：布局规划/监控点位图_<日期>/ 下 稔田厂区监控点位图_<日期>.dxf、.pdf（首页说明汇总 + 六层），稔田厂区监控点位表_<日期>.xlsx。
用法：python -X utf8 模型/make_cctv_points.py          RT_CCTV_OUT=<目录> 改输出目录
      RT_CCTV_ONLY=early 只出施工前先装的那批（12-11 用户：你先只考虑施工前安装的点位）：图上只画先装的点位，
      浅蓝 = 现在（新墙还没砌、设备没进场）看得到，绿 = 隔墙砌完后仍看得到；另出一页说明和一张先装点位表。
      文件名 稔田厂区施工前先装摄像机点位图_<日期> / 点位表，英文版 Rentian CCTV Early-Install Camera Plan / Schedule。编号和完整方案一致。
      RT_CCTV_LANG=en 出单独的英文版（12-11 用户：再做一个单独的英文版本）：点位完全一样，图上的字、首页、点位表换成英文，
      文件名 Rentian CCTV Camera Plan_<日期>.dxf / .pdf、Rentian CCTV Camera Schedule_<日期>.xlsx。房间名查 i18n_en.py，其余在本文件的词表里。
本机 DLP：Python 写出的 dxf / pdf / xlsx 是密文，交付前按管道写回法另存明文（见用户 CLAUDE.md）。
"""
import datetime
import io
import math
import os
import re
import sys
from collections import Counter, OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
os.environ["RT_CD"] = "1"                                 # 施工图图框；make_cad_dxf 在 import 时读

DATE = os.environ.get("RT_CCTV_DATE") or datetime.date.today().isoformat()
TAG = DATE.replace("-", "")
OUTDIR = os.environ.get("RT_CCTV_OUT") or os.path.join(ROOT, "布局规划", "监控点位图_%s" % TAG)
LANG = os.environ.get("RT_CCTV_LANG") or "zh"            # zh / en
EN = LANG == "en"
T = lambda zh, en: en if EN else zh
PFX = "监控"
SET_NAME = "监控点位图"
OWNER = "深圳市开颜医疗器械有限公司"
PROJECT = "稔田厂区（26栋、28栋）装修工程"
OWNER_D = T(OWNER, "Shenzhen Kaiyan Medical Equipment Co., Ltd.")       # 英文名按通行写法，正式文件前请按营业执照 / 对外英文名核对
PROJECT_D = T(PROJECT, "Rentian Plant (Bldg 26 & 28) Fit-out")
PFX_D = T(PFX, "CCTV")
FN_PLAN = T("稔田厂区%s_%s" % (SET_NAME, TAG), "Rentian CCTV Camera Plan_%s" % TAG)
FN_TABLE = T("稔田厂区监控点位表_%s" % TAG, "Rentian CCTV Camera Schedule_%s" % TAG)
ONLY = os.environ.get("RT_CCTV_ONLY") or ""               # "early" = 只出施工前先装的那批
EARLY_ONLY = ONLY == "early"
if EARLY_ONLY:
    PFX = "先装"
    SET_NAME = "施工前先装摄像机点位图"
    PFX_D = T(PFX, "PRE")
    FN_PLAN = T("稔田厂区%s_%s" % (SET_NAME, TAG), "Rentian CCTV Early-Install Camera Plan_%s" % TAG)
    FN_TABLE = T("稔田厂区施工前先装摄像机点位表_%s" % TAG, "Rentian CCTV Early-Install Camera Schedule_%s" % TAG)
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
CN_FLOOR = {"1F": "一层", "2F": "二层", "3F": "三层"}

# 匠芯 11-26 弱电预算书（装修报价核对/匠芯报价市场比价_20261127.xlsx）
CONTRACT = dict(cams=82, cam_model="海康 DS-IPC-B12HV3-LA（200 万）", cam_price=220, nvr=2, nvr_ch=64,
                nvr_model="海康 DS-8864N-R16/4K", hdd=8, hdd_tb=6)
PRICE_8MP = 633          # 800 万参考价：DS-2CD3T86FWDA4-LS，取自 Alain 那份 PDF（szlcsc），未核实

SPEC = OrderedDict([      # 代码 → 名称、水平像素、水平视场角（度）
    ("A", dict(name="800万 2.8 mm", hres=3840, hfov=102)),
    ("A4", dict(name="800万 4 mm", hres=3840, hfov=79)),
    ("B", dict(name="200万 2.8 mm", hres=1920, hfov=103)),
    ("B4", dict(name="200万 4 mm", hres=1920, hfov=86)),
    ("B6", dict(name="200万 6 mm", hres=1920, hfov=54)),
])
MBPS = {"A": 6.0, "A4": 6.0, "B": 2.0, "B4": 2.0, "B6": 2.0}      # H.265 连续录像的估计码流
PPM_AREA, PPM_DOOR = 62.5, 125.0
MAX_R, MIN_R = 30.0, 1.0
DOOR_MAX, DOOR_FRONT = 10.0, 65.0
GRID = 0.6                # 覆盖计算的网格（m）
COVER_KEY = 0.90          # 仓库先用 800 万补到这个比例
COVER_GOAL = float(os.environ.get("RT_CCTV_GOAL") or 0.99)       # 再用 200 万把每个区域补到这个比例（12-11 用户：尽量覆盖全面）
MIN_GAIN_KEY_M2 = 8.0     # 800 万（大厅全景、仓库）：再加一台增加不到这么多就停
MIN_GAIN_M2 = float(os.environ.get("RT_CCTV_MIN_GAIN") or 3.5)   # 200 万补点：再加一台增加不到这么多就停
NOTE_LOW = 0.95           # 说明里点名的：覆盖率低于这个数的区域
HALL_M2, HALL2_M2 = 150.0, 400.0
TINY_ROOM_M2 = 6.0        # 这么小的围合小间（工具间等）不进屋
SLIVER = 0.35             # 夹缝：网格区先缩 0.1 再缩这么多、再放回去，不到 0.9 m 宽的条带不算要覆盖的地面
CAND_STEP = 1.2           # 墙面、柱面上候选安装点的间距（m）
MOUNT_OFF = 0.15
RETAIN_DAYS = 30
EARLY_CLEAR_M = 1.0       # 先装的：离本方案要新砌 / 新装的墙、外墙洞口至少这么远
EARLY_NOW_GOAL = float(os.environ.get("RT_CCTV_EARLY_NOW") or 0.90)       # 先装的：现在（新墙没砌）看得到本层地面的这个比例
EARLY_LATER_GOAL = float(os.environ.get("RT_CCTV_EARLY_LATER") or 0.90)   # 先装的：隔墙砌完后还看得到完工地面的这个比例；两个都到了才停
EARLY_MIN_GAIN_M2 = float(os.environ.get("RT_CCTV_EARLY_MIN") or 40.0)    # 先装的：再加一台，多看到的地面（现在的 + 0.5 × 砌墙后的）不到这么多就停
EARLY_MAX = int(os.environ.get("RT_CCTV_EARLY_MAX") or 5)        # 先装的：每层最多几台（室内）。试算现在看到：2 台 67–75%，3 台 83–88%，4 台 89–93%，5 台 93–97%，6 台 94–97%
EARLY_LATER_W = 0.5       # 先装的：选点时「隔墙砌完后还看得到」相对「现在看得到」的权重
EARLY_ROOMS = (os.environ.get("RT_CCTV_ROOMS") or "1") != "0"     # 12-14 Alain 看了先装点位图：关键是每个房间都要覆盖，要提前规划 → 每个围合的房间至少一台
# 12-14 用户：要保证覆盖率、保证全覆盖 → 按装修期间的状态（隔墙砌完，货架、设备还没进场）保证：每个房间、每层的大厅和通道都看到 ROOM_GOAL
NOW_GOAL = float(os.environ.get("RT_CCTV_NOW_GOAL") or 0.99)       # 12-14 用户：优先保证砌墙前全部覆盖 → 现在的敞开楼面要看到这个比例
NOW_MIN_GAIN_M2 = float(os.environ.get("RT_CCTV_NOW_MIN") or 3.5)  # 砌墙前补点：再加一台多看不到这么多就停（剩下的列出来）
NOW_MID_W = 0.25          # 砌墙前补点选位置时，「砌墙后也有用」的权重
ROOM_GOAL = float(os.environ.get("RT_CCTV_ROOM_GOAL") or 0.99)
ROOM_MIN_GAIN_M2 = 4.0    # 还没有摄像机的房间：加一台至少要多看到这么多
ROOM_MORE_GAIN_M2 = float(os.environ.get("RT_CCTV_ROOM_MORE") or 3.5)    # 已经有的再加：至少要多看到这么多，不然就停（剩下的逐间列出）
ROOM_PER_M2 = 30.0        # 每个房间最多 1 + 面积 / 这个数 台
ROOM_HANG = os.environ.get("RT_CCTV_HANG") == "1"                  # 吊装候选点：默认不用（装在这间的隔墙上看得更全，房间砌好之前这块地面大厅的摄像机看得到）
ROOM_RING = (1.2, 0.9, 0.6)                                        # 吊装候选点离房间四周（墙、货架）的距离，先试大的
ROOM_STRUCT_PREF = 0.95   # 都到不了 ROOM_GOAL 时：现有墙、柱上的位置看到的不少于隔墙位置的这个比例，就用现有墙、柱（现在就能装）
EARLY_MBPS, EARLY_HOURS, EARLY_DAYS = 8.0, 12, 50          # 施工期先装那批估硬盘用：按拍摄设的码流、每天录几小时、装修期天数
PRIV_R, PRIV_FRONT = 8.0, 45.0            # 不用的朝向：卫生间 / 更衣区门口 8 m 以内、在门正面 45° 以内、看得到门口
PRIV_WARN_R, PRIV_WARN_FRONT = 12.0, 60.0  # 点位表「注意」栏：12 m、60° 以内还在视野里的
PRIVATE = ("卫", "洗手间", "更衣", "茶水", "淋浴", "休息")
OFFICE = ("办公", "会议", "接待", "培训", "文控", "法规", "吧台")
KEYW = ("仓", "留样")
DEFAULT_REGION = {"26栋1F": "注塑车间（机台区及通道）", "28栋1F": "仓库大厅（货架区及通道）"}
POLICY_CN = {"key": "800 万打底，200 万补齐", "cover": "200 万", "office": "200 万（办公类房间）", "private": "不设（隐私）",
             "tiny": "不设（6 ㎡ 以下小间）"}
COVERED = ("key", "cover", "office")
ROLE_ORDER = ["施工先装", "房间先装", "出入口", "大厅全景", "仓库", "补点", "办公类", "楼梯间", "电房", "室外"]
COMPASS = ["北", "东北", "东", "东南", "南", "西南", "西", "西北"]


def say(*a):
    print(*a, flush=True)


def rng(code, ppm):
    s = SPEC[code]
    return min(MAX_R, s["hres"] / (2 * math.tan(math.radians(s["hfov"] / 2)) * ppm))


def polys(g):
    if g is None or g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon" and not p.is_empty]


def policy(name, area, walled, default=False):
    if any(k in name for k in PRIVATE):
        return "private"
    if any(k in name for k in OFFICE):
        return "office"
    if default:                                           # 本层没单独分区的大厅、通道（如 28栋1F 货架区）：按车间补点，用 200 万
        return "cover"
    if any(k in name for k in KEYW) and "通道" not in name:
        return "key"
    if walled and area < TINY_ROOM_M2:
        return "tiny"
    return "cover"


# ============================================================================================ 英文版：词表
VOC_EN = {   # 内部一直用中文当键（用途、安装面、方位…），显示时才换
    "施工先装": "Early install", "房间先装": "Early install (room)", "顶板": "Slab soffit (hung)", "出入口": "Entrance", "大厅全景": "Hall overview", "仓库": "Store", "补点": "Fill-in", "办公类": "Office", "楼梯间": "Stairwell",
    "电房": "Electrical room", "室外": "Outdoor",
    "柱": "Column", "外墙": "Outer wall", "核心筒墙": "Core wall", "隔墙": "Partition", "货架": "Rack", "楼梯间墙": "Stairwell wall",
    "电房墙": "Electrical-room wall", "外墙（室外）": "Outer wall (outside)",
    "北": "N", "东北": "NE", "东": "E", "东南": "SE", "南": "S", "西南": "SW", "西": "W", "西北": "NW",
}
POLICY_EN = {"key": "8 MP first, topped up with 2 MP", "cover": "2 MP", "office": "2 MP (office-type room)", "private": "None (privacy)",
             "tiny": "None (room under 6 m²)"}
NAME_EN = {  # i18n_en.py 里没有的：本脚本自己起的区域名、出入口名、隐私房间
    "注塑车间（机台区及通道）": "Injection molding hall (machines and aisles)", "仓库大厅（货架区及通道）": "Warehouse hall (racking and aisles)",
    "其它通道及零星区域": "Other aisles and leftover areas",
    "西北楼梯间": "NW stairwell", "西南楼梯间": "SW stairwell",
    "西侧室外（装卸场地）北段": "West side (loading yard), north half", "西侧室外（装卸场地）南段": "West side (loading yard), south half",
    "东侧室外（东院墙一侧）北段": "East side (boundary-wall side), north half", "东侧室外（东院墙一侧）南段": "East side (boundary-wall side), south half",
    "南端室外": "South end, outdoors", "北端室外": "North end, outdoors",
    "两栋之间（连廊西侧）": "Between the buildings (west of the bridge)", "两栋之间（连廊东侧）": "Between the buildings (east of the bridge)",
    "西侧装卸口": "West loading door", "西北卷帘门": "NW roller door", "西北卷帘门旁疏散门": "Escape door beside the NW roller door",
    "西北楼梯口": "NW stair door", "西南楼梯口": "SW stair door", "西南楼梯外门": "SW stair outer door", "东北出口": "NE exit",
    "连廊门洞": "Bridge opening", "原材料仓进料门": "Raw-material store goods door", "外墙卷帘门": "Roller door", "电房外门": "Electrical room outer door",
    "西北楼梯首层外门（新开）": "NW stair ground-floor outer door (new)", "货梯口": "Freight lift door",
    "楼梯门（楼梯间一侧）": "Stair door (seen from inside the stairwell)",
    "卫生间入口": "Toilet entrance", "卫生间前室": "Toilet lobby", "更衣风淋室": "Gowning / air shower", "风淋室出口净空": "Air-shower exit clearance",
    "（丙类中间仓库）": "(Class C intermediate store)",
}
DXF_EN = {   # 图框、底图和平面布置图上的注记（整句对整句）
    "建设单位": "Client", "工程名称": "Project", "图名": "Title", "图号": "Dwg no.", "比例": "Scale", "日期": "Date", "阶段": "Stage",
    "专业": "Discipline", "设计": "Designed", "校对": "Checked", "审核": "Reviewed", "审定": "Approved", "设计单位出图章 / 注册章": "Designer's stamp / seal",
    "建筑面积": "Floor area", "层高": "Storey height", "主梁底 / 副梁底": "Beam soffit, main / sec.", "北": "N",
    OWNER: "Shenzhen Kaiyan Medical Equipment Co., Ltd.", PROJECT: "Rentian Plant (Bldg 26 & 28) Fit-out",
    "点位方案": "Camera scheme", "弱电（监控点位）": "ELV (CCTV points)",
    "上": "UP", "下": "DN", "女": "F", "男": "M",
    r"\W1;卷闸门": r"\W1;Roller door", r"原墙面贴砖\PH :2000MM": r"Existing wall tiles\PH: 2000 mm",
    r"吊装口\P卷闸门\PH：3400mm": r"Hoist opening\Proller door\PH: 3400 mm", "门槛抬高150mm": "Threshold raised 150 mm",
    "西北卷帘门洞北端补墙": "Infill wall at N end of NW roller-door opening", "连廊门洞 4250": "Bridge opening 4250",
    "连廊门洞 4250（南墙现成窗洞拆到地面）": "Bridge opening 4250 (existing south-wall window cut down to the floor)",
    "供料间：砌墙到楼板底；北墙甲级防火门 1600 双扇（常开，火灾时自动关闭）":
        "Feed room: blockwork to slab soffit; class A fire door 1600 double-leaf in north wall (held open, closes on fire alarm)",
    "甲级防火门 2400 双扇（常开，火灾时自动关闭）": "Class A fire door 2400 double-leaf (held open, closes on fire alarm)",
    "防火墙 ≥3.00h（200 厚砌块，砌到梁底 / 楼板底）": "Fire wall ≥3.00 h (200 mm blockwork to beam / slab soffit)",
    "北头物流区（非洁净）· 洁净隔墙（北）到吊顶": "North logistics area (non-clean) · cleanroom partition (north) to ceiling",
    # 12-16 甲方「注塑车间不做吊顶了」（洁净区保留、不吊顶）：make_cad_dxf 这四句的不吊顶写法
    "北头物流区（非洁净）· 洁净隔墙（北）到梁底 / 楼板底": "North logistics area (non-clean) · cleanroom partition (north) to beam / slab soffit",
    "不吊顶，隔墙封到梁底 / 楼板底，点划线内": "No suspended ceiling; partitions sealed to beam / slab soffit; inside the dash-dot line",
    "洁净隔墙（东）到梁底 / 楼板底 · 外侧是非洁净区": "Cleanroom partition (east) to beam / slab soffit · non-clean area outside",
    "洁净隔墙（彩钢板到梁底 / 楼板底）· 观察窗 窗台 1.0 m / 窗顶 2.2 m": "Cleanroom partition (sandwich panel to beam / slab soffit) · viewing window, sill 1.0 m / head 2.2 m",
    "洁净隔墙（彩钢板到梁底 / 楼板底）· 观察窗 窗台 0.8 m / 窗顶 2.6 m": "Cleanroom partition (sandwich panel to beam / slab soffit) · viewing window, sill 0.8 m / head 2.6 m",   # 12-17
    "彩钢板吊顶底 4.25 m，点划线内": "Sandwich-panel ceiling at 4.25 m, inside the dash-dot line",
    "洁净隔墙（东）到吊顶 · 外侧是非洁净区": "Cleanroom partition (east) to ceiling · non-clean area outside",
    "洁净隔墙（彩钢板到吊顶）· 观察窗 窗台 1.0 m / 窗顶 2.2 m": "Cleanroom partition (sandwich panel to ceiling) · viewing window, sill 1.0 m / head 2.2 m",
    "观察窗 ×1（固定式乙级防火窗，窗台 1.0 / 窗顶 2.2 m）": "Viewing window ×1 (fixed class B fire window, sill 1.0 / head 2.2 m)",
    "观察窗 ×2（固定式乙级防火窗，用原有洞口；离地 0.88–2.10 m、0.88–2.78 m）":
        "Viewing windows ×2 (fixed class B fire windows in existing openings; 0.88–2.10 m and 0.88–2.78 m above floor)",
    "井道防火隔墙 ≥1.00h · 进出箱口防火卷帘": "Shaft fire partition ≥1.00 h · fire shutters at the tote ports",
}
DXF_PAT = [
    (re.compile(r"^S:([\d.]+)㎡$"), r"S:\1 m²"),
    (re.compile(r"^([\d,.]+) ㎡$"), r"\1 m²"),
    (re.compile(r"^监控-(\d\d)$"), r"CCTV-\1"),
    (re.compile(r"^先装-(\d\d)$"), r"PRE-\1"),
    (re.compile(r"^说明：先装.*$"),
     "Notes: procedure and counts: see PRE-00; coordinates: see the Early-Install Camera Schedule. North is to the left."),
    (re.compile(r"^百万级洁净区（ISO 9）约 (\d+) ㎡$"), r"Class 1,000,000 cleanroom (ISO 9), about \1 m²"),
    (re.compile(r"^更衣风淋室 约 (\d+) ㎡$"), r"Gowning / air shower, about \1 m²"),
    (re.compile(r"^楼板开洞 (\d+)×(\d+)（新开，须结构复核）$"), r"Slab opening \1×\2 (new; structural check required)"),
    (re.compile(r"^说明：点位规则.*$"),
     "Notes: rules, camera types and counts: see CCTV-00. Coordinates and directions: see the Camera Schedule. North is to the left."),
]
_CJK = re.compile("[\u2e80-\u9fff\u3000-\u303f\uff00-\uffef㎡]")
MISSING_EN = []


def _noceil26():
    """12-16 甲方「注塑车间不做吊顶了」：26栋1F 洁净区保留、不吊顶（布局数据 CEIL26.none）"""
    import make_cad_dxf as M
    return M.clean26()["none"]


def V(s):
    """用途、安装面、方位这些固定词"""
    return VOC_EN.get(s, s) if EN else s


def K(key):
    """26栋1F → Bldg 26 1F"""
    return "Bldg %s %s" % (key[:2], key[3:]) if EN else key


def N(s):
    """房间、区域、出入口的名字；查不到的原样返回并记下来（跑完打印，补进词表）"""
    if not EN or not s:
        return s
    if s in NAME_EN:
        return NAME_EN[s]
    import i18n_en
    e = i18n_en.en(s)
    if e is None:
        if s not in MISSING_EN:
            MISSING_EN.append(s)
        return s
    return e.replace("㎡", "m²")


def NJ(s, sep="、"):
    """用「、」连起来的一串名字"""
    return ", ".join(N(x) for x in s.split(sep)) if EN and s else s


def spec_name(code):
    return SPEC[code]["name"].replace("800万", "8 MP").replace("200万", "2 MP") if EN else SPEC[code]["name"]


def tr_text(s):
    """图上的一行字 → 英文"""
    if s in DXF_EN:
        return DXF_EN[s]
    for pat, r in DXF_PAT:
        if pat.match(s):
            return pat.sub(r, s)
    m = re.match(r"^(\d\d)栋(一|二|三)层(监控点位图|施工前先装摄像机点位图)(?:（(.+)）)?$", s)
    if m:
        return "Bldg %s %dF %s%s" % (m.group(1), "一二三".index(m.group(2)) + 1,
                                    "CCTV camera layout" if m.group(3) == "监控点位图" else "early-install camera layout",
                                    " (%s)" % N(m.group(4)) if m.group(4) else "")
    e = N(s)
    for a, b in (("（", " ("), ("）", ")"), ("：", ": "), ("，", ", "), ("；", "; "), ("、", ", "), ("㎡", "m²")):
        e = e.replace(a, b)
    return e


def translate_sheet(M, ents):
    """英文版：这一张图上带中文的字全部换成英文。英文比原来宽的按比例缩小字高（房间名最多缩到 0.55 倍，免得小到看不见）。"""
    for e in ents:
        if not e.is_alive:
            continue
        t = e.dxftype()
        if t == "TEXT":
            s0 = e.dxf.text
            if not _CJK.search(s0):
                continue
            s2 = tr_text(s0)
            if s2 == s0:
                continue
            s2 = s2.replace("m²", "m2")                          # 图上的字体（黑体）没有上标 2
            r = M.text_w(s0, 1.0) / max(M.text_w(s2, 1.0), 1e-6)
            if r < 1:                                            # 房间名、图签里的短标签（格子有余量）不缩到太小；长的值严格按原宽度缩
                lo = 0.55 if e.dxf.layer == "稔田-房间名称" else (0.7 if len(s0) <= 8 else 0.0)
                e.dxf.height *= max(r, lo)
            e.dxf.text = s2
        elif t == "MTEXT":
            s0 = e.text
            if _CJK.search(s0):
                e.text = tr_text(s0).replace("m²", "m2")


def pct(v):
    """覆盖率显示：向下取整，免得 89.6% 显示成 90% 又被列进「没到 90%」"""
    return "%d%%" % int(math.floor(v * 100 + 1e-9))


def azimuth(theta):
    """数学角（x 向东、y 向北，逆时针）→ 方位角（北 = 0，顺时针）"""
    return (90.0 - theta) % 360.0


def compass(theta):
    return COMPASS[int(((azimuth(theta) + 22.5) % 360) // 45)]


# ============================================================================================ 排点位（纯几何）
def plan_floor(key, fd, final, cols, core_rects, exits, cores):
    import numpy as np
    import shapely
    from shapely.geometry import LineString, Point, Polygon, box as sbox
    from shapely.ops import unary_union
    from shapely.strtree import STRtree

    S = fd["shell"]
    t = S.get("t", 0.2)
    Wd, Dp = S["W"], S["D"]
    inner = sbox(t, t, Wd - t, Dp - t)
    core = unary_union([sbox(*q) for q in core_rects]) if core_rects else Polygon()
    colu = unary_union([sbox(*c) for c in cols]) if cols else Polygon()
    racks = [sbox(*o["rect"]) for o in fd["objs"] if o["cls"] == "rack"]
    rackU = unary_union(racks) if racks else Polygon()
    door_lines = []                                       # 室内门按关着算（挡视线），只画门框没有门扇的「门洞」除外
    for d in fd.get("doors") or []:
        sg = d.get("seg")
        if not sg or "洞" in str(d.get("type", "")) or "无门" in str(d.get("type", "")):      # 和 draw_door 一样：带「洞」的没有门扇
            continue
        (x0, y0), (x1, y1) = (sg[:2], sg[2:]) if len(sg) == 4 else sg
        door_lines.append(LineString([(x0, y0), (x1, y1)]))
    door_obs = [g.buffer(0.06, cap_style="square") for g in door_lines]
    obst = polys(final) + polys(colu) + polys(core) + racks + door_obs
    free = inner.difference(unary_union(obst))

    # ---------------------------------------------------------------- 区域：围合房间 > 有名字的分区 > 楼上的走廊 > 本层默认
    byname = OrderedDict()
    for r in fd["rooms"]:
        if r.get("core") or r.get("wallonly"):
            continue
        nm = r["name"]
        poly = unary_union([sbox(*q) for q in r["rects"]])
        if r.get("walled") and not r.get("sub"):
            prio, walled = 0, True
        elif not r.get("aisle") and (not r.get("sub") or any(k in nm for k in KEYW)):
            prio, walled = 1, False
        elif r.get("aisle") and not key.endswith("1F"):
            prio, walled = 2, False
        else:
            continue
        if nm in byname:
            byname[nm]["poly"] = byname[nm]["poly"].union(poly)
        else:
            byname[nm] = dict(name=nm, poly=poly, prio=prio, walled=walled)
    regions = sorted(byname.values(), key=lambda R: (R["prio"], R["poly"].area))
    taken = unary_union([R["poly"] for R in regions]) if regions else Polygon()
    regions.append(dict(name=DEFAULT_REGION.get(key, "其它通道及零星区域"), poly=inner.difference(taken), prio=9, walled=False))
    wall_like = unary_union(polys(final) + door_obs + polys(core) + polys(colu) + [inner.exterior.buffer(0.3)]).buffer(0.25)
    for R in regions:
        if R["walled"]:                                   # 数据里算房间、但四周 75% 以上不是墙 / 门 / 柱 / 外墙的，按敞开区域算（如 28栋3F 试产物料暂放区「不做隔断」）
            ring = R["poly"].boundary
            if ring.length > 0 and ring.intersection(wall_like).length / ring.length < 0.75:
                R["walled"] = False
        R["gross"] = R["poly"].intersection(inner).difference(core).area
        R["free"] = R["poly"].intersection(free)
        R["policy"] = policy(R["name"], R["gross"], R["walled"], default=R["prio"] == 9)
    excl = unary_union([R["free"] for R in regions if R["policy"] in ("private", "tiny")] or [Polygon()])

    # ---------------------------------------------------------------- 要覆盖的点（网格）
    xs = np.arange(t + GRID / 2, Wd - t, GRID)
    ys = np.arange(t + GRID / 2, Dp - t, GRID)
    X, Y = [a.ravel() for a in np.meshgrid(xs, ys)]
    tarea = free.buffer(-0.1)
    foot = [sbox(*o["rect"]) for o in fd["objs"]
            if o["cls"] == "mach" or (o["cls"] == "equip" and (o["rect"][2] - o["rect"][0]) * (o["rect"][3] - o["rect"][1]) > 3.0)]
    if foot:
        tarea = tarea.difference(unary_union(foot))
    tarea = tarea.buffer(-SLIVER).buffer(SLIVER)             # 不到 0.9 m 宽的夹缝（货架背后、柱子和墙之间、设备和墙之间）走不了人，不算
    ok = shapely.contains_xy(tarea, X, Y)
    X, Y = X[ok], Y[ok]
    reg = np.full(len(X), -1)
    for i, R in enumerate(regions):
        m = (reg == -1) & shapely.contains_xy(R["poly"], X, Y)
        reg[m] = i
    reg[reg == -1] = len(regions) - 1
    pol = np.array([regions[i]["policy"] for i in reg])
    need = np.isin(pol, COVERED)
    X, Y, reg, pol = X[need], Y[need], reg[need], pol[need]
    nt = len(X)
    cell_pts = max(1, int(round(MIN_GAIN_M2 / GRID ** 2)))
    key_pts = max(1, int(round(MIN_GAIN_KEY_M2 / GRID ** 2)))

    # ---------------------------------------------------------------- 出入口（门前 0.7–0.8 m 一点）
    doors = []
    inward = {"W": (1, 0), "E": (-1, 0), "S": (0, 1), "N": (0, -1)}
    open_segs = []
    for e in exits:
        if e.get("wall") not in inward:
            continue
        x0, y0, x1, y1 = e["seg"]
        open_segs.append(LineString([(x0, y0), (x1, y1)]))
        if e["kind"] not in ("roller", "door", "link", "room"):
            continue
        n = inward[e["wall"]]
        px, py = (x0 + x1) / 2 + n[0] * 0.8, (y0 + y1) / 2 + n[1] * 0.8
        if free.contains(Point(px, py)):
            doors.append(dict(name=e["name"], x=px, y=py, nx=n[0], ny=n[1], codes=("A",), kind="外门"))
    priv = unary_union([R["free"] for R in regions if R["policy"] == "private"] or [Polygon()])
    door_skip = []                                        # 开在更衣区等隐私房间里的楼梯口：不设摄像机，记进说明
    for c in cores:
        nm = c["name"]
        if not any(k in nm for k in ("楼梯", "货梯", "电梯")):
            continue
        r0 = c["rects"][0]
        north = (r0[1] + r0[3]) / 2 > Dp / 2
        for d in c.get("doors") or []:
            x0, y0, x1, y1 = d
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            lift = ("货梯" in nm or "电梯" in nm) and ("楼梯" not in nm or mx > 8.5)
            label = "货梯口" if lift else ("西北楼梯口" if north else "西南楼梯口")
            nn = [(0, 1), (0, -1)] if abs(y0 - y1) < 0.05 else [(1, 0), (-1, 0)]
            for n in nn:
                px, py = mx + n[0] * 0.7, my + n[1] * 0.7
                if free.contains(Point(px, py)) and not core.contains(Point(px, py)):
                    inr = next((R["name"] for R in regions if R["policy"] == "private" and R["free"].buffer(0.1).contains(Point(px, py))), None)
                    if inr:
                        door_skip.append((label, inr))
                    else:
                        doors.append(dict(name=label, x=px, y=py, nx=n[0], ny=n[1], codes=("B", "B4", "B6"), kind="楼梯货梯口"))
                    break
    nd = len(doors)
    DX = np.array([d["x"] for d in doors]) if nd else np.zeros(0)
    DY = np.array([d["y"] for d in doors]) if nd else np.zeros(0)

    # ---------------------------------------------------------------- 候选安装点：墙面、柱面、核心筒墙（离面 0.15 m；不装在货架上）
    fin = free.buffer(-MOUNT_OFF)
    pts = []
    for g in polys(fin):
        if g.area < 1.0:
            continue
        for ring in [g.exterior] + list(g.interiors):
            L = ring.length
            n = max(4, int(L / CAND_STEP))
            for i in range(n):
                p = ring.interpolate(i * L / n)
                pts.append((p.x, p.y))
    P = np.array(pts)
    keep = np.ones(len(P), bool)
    if not excl.is_empty:
        keep &= ~shapely.contains_xy(excl.buffer(0.05), P[:, 0], P[:, 1])
    if open_segs:
        ou = unary_union(open_segs).buffer(0.7)
        keep &= ~shapely.contains_xy(ou, P[:, 0], P[:, 1])
    if door_lines:                                        # 不装在门扇上、门框边
        keep &= ~shapely.contains_xy(unary_union(door_lines).buffer(0.5), P[:, 0], P[:, 1])
    P = P[keep]
    shell_ring = inner.exterior

    wallU = unary_union(polys(final) + door_obs) if (polys(final) or door_obs) else Polygon()

    def mount(x, y):
        """贴着哪个面：取最近的那个（0.3 m 以内）；最近的是货架就不要这个点（12-10 用户：点位别放到货架上）"""
        p = Point(x, y)
        d = [(g.distance(p), nm) for g, nm in ((colu, "柱"), (shell_ring, "外墙"), (core, "核心筒墙"), (wallU, "隔墙"), (rackU, "货架"))
             if not g.is_empty]
        near = [v for v in d if v[0] < 0.3]
        return min(near)[1] if near else "隔墙"
    MT = [mount(x, y) for x, y in P]
    keep = np.array([m != "货架" for m in MT], bool)
    P = P[keep]
    MT = [m for m in MT if m != "货架"]
    # ---------------------------------------------------------------- 房间（12-14 Alain：每个房间都要覆盖）
    # 单元 = 数据里围合的房间；再加被墙和门围死、又不属于哪个房间的空间（最大的那块是大厅和通道，不算）
    comps = sorted([g for g in polys(free) if g.area >= 1.0], key=lambda g: -g.area)
    comp = np.full(nt, -1)
    for ci, g in enumerate(comps):
        m = (comp == -1) & shapely.contains_xy(g, X, Y)
        comp[m] = ci
    units = []
    in_room = np.zeros(nt, bool)
    for ri, R in enumerate(regions):
        if R["walled"] and R["policy"] in COVERED and (reg == ri).any():
            units.append(dict(name=R["name"], m=reg == ri, poly=R["free"], kind="room", policy=R["policy"]))
            in_room |= reg == ri
    used = Counter(U["name"] for U in units)
    for ci, g in enumerate(comps):
        m = (comp == ci) & ~in_room
        if ci == 0 or m.sum() * GRID ** 2 < TINY_ROOM_M2:
            continue
        nm = Counter(regions[i]["name"] for i in reg[m]).most_common(1)[0][0]
        used[nm] += 1
        units.append(dict(name=nm if used[nm] == 1 else "%s（第 %d 处）" % (nm, used[nm]), m=m, poly=g, kind="space",
                          policy=Counter(pol[m].tolist()).most_common(1)[0][0]))
    hall_m = ~in_room & (comp == 0) if nt else np.zeros(0, bool)
    hall_u = dict(name=DEFAULT_REGION.get(key, "其它通道及零星区域"), m=hall_m, kind="hall", policy="cover")
    Pc, Pc_unit = [], []
    for ui, U in enumerate(units if ROOM_HANG else []):   # 吊装候选点：房间里离四周 ROOM_RING 的一圈
        for off in ROOM_RING:
            g = U["poly"].buffer(-off)
            if not g.is_empty and g.area > 0.3:
                break
        else:
            continue
        for q in polys(g):
            L = q.exterior.length
            for i in range(max(4, int(L / CAND_STEP))):
                pt = q.exterior.interpolate(i * L / max(4, int(L / CAND_STEP)))
                Pc.append((pt.x, pt.y))
                Pc_unit.append(ui)
    n_wallpos = len(P)
    if Pc:
        Pc, Pc_unit = np.array(Pc), np.array(Pc_unit)
        kc = shapely.contains_xy(free, Pc[:, 0], Pc[:, 1])
        if not excl.is_empty:
            kc &= ~shapely.contains_xy(excl.buffer(0.05), Pc[:, 0], Pc[:, 1])
        if door_lines:
            kc &= ~shapely.contains_xy(unary_union(door_lines).buffer(0.5), Pc[:, 0], Pc[:, 1])
        Pc, Pc_unit = Pc[kc], Pc_unit[kc]
        P = np.vstack([P, Pc])
        MT = MT + ["顶板"] * len(Pc)
    pos_unit = np.full(len(P), -1)
    pos_unit[n_wallpos:] = Pc_unit if len(Pc) else []
    npos = len(P)
    neww = unary_union(polys(final)) if polys(final) else None           # 本方案要新砌 / 新装的墙（现有的外墙、柱、核心筒不算）
    openu = unary_union(open_segs) if open_segs else None                 # 外墙洞口（卷帘门、新开门洞、连廊门洞）
    d_wall = np.array([neww.distance(Point(x, y)) if neww is not None else 99.0 for x, y in P])
    d_open = np.array([openu.distance(Point(x, y)) if openu is not None else 99.0 for x, y in P])

    # ---------------------------------------------------------------- 视线（墙、柱、核心筒、货架挡）
    TT = np.column_stack([np.concatenate([X, DX]), np.concatenate([Y, DY])])
    tree = STRtree(obst)
    vis = np.zeros((npos, len(TT)), bool)
    dist = np.zeros((npos, len(TT)), np.float32)
    ang = np.zeros((npos, len(TT)), np.float32)
    for i, (px, py) in enumerate(P):
        dx, dy = TT[:, 0] - px, TT[:, 1] - py
        d = np.hypot(dx, dy)
        dist[i] = d
        ang[i] = np.degrees(np.arctan2(dy, dx))
        idx = np.nonzero(d <= MAX_R)[0]
        if not len(idx):
            continue
        co = np.empty((len(idx), 2, 2))
        co[:, 0, 0], co[:, 0, 1] = px, py
        co[:, 1] = TT[idx]
        hit = tree.query(shapely.linestrings(co), predicate="intersects")
        blocked = np.zeros(len(idx), bool)
        blocked[np.unique(hit[0])] = True
        vis[i, idx[~blocked]] = True

    # ---------------------------------------------------------------- 候选（位置 × 朝向 × 镜头）和它覆盖的点
    codes = ["A", "B", "B4", "B6"]
    TH = np.arange(0.0, 360.0, 15.0)
    rows_pos, rows_th, rows_code = [], [], []
    for i, (px, py) in enumerate(P):
        okd = shapely.contains_xy(free, px + 0.8 * np.cos(np.radians(TH)), py + 0.8 * np.sin(np.radians(TH)))
        for th in TH[okd]:
            for c in (codes if i < n_wallpos else codes[:1]):     # 吊装候选点只配 800 万 2.8 mm
                rows_pos.append(i)
                rows_th.append(th)
                rows_code.append(c)
    rows_pos, rows_th, rows_code = np.array(rows_pos), np.array(rows_th), np.array(rows_code)
    nc = len(rows_pos)
    CA = np.zeros((nc, nt), bool)
    CD = np.zeros((nc, nd), bool)
    hf = np.array([SPEC[c]["hfov"] / 2 for c in rows_code])
    ra = np.array([rng(c, PPM_AREA) for c in rows_code])
    rd = np.array([min(DOOR_MAX, rng(c, PPM_DOOR)) for c in rows_code])
    for i in range(npos):
        rr = np.nonzero(rows_pos == i)[0]
        if not len(rr):
            continue
        dif = np.abs((ang[i][None, :] - rows_th[rr][:, None] + 180.0) % 360.0 - 180.0)
        inf = dif <= hf[rr][:, None]
        base = vis[i][None, :] & inf & (dist[i][None, :] >= MIN_R)
        CA[rr] = base[:, :nt] & (dist[i][None, :nt] <= ra[rr][:, None])
        if nd:
            vx, vy = P[i, 0] - DX, P[i, 1] - DY
            vn = np.hypot(vx, vy) + 1e-9
            nx = np.array([d["nx"] for d in doors])
            ny = np.array([d["ny"] for d in doors])
            front = (vx * nx + vy * ny) / vn >= math.cos(math.radians(DOOR_FRONT))
            allowed = np.array([[c in d["codes"] for d in doors] for c in rows_code[rr]])
            CD[rr] = base[:, nt:] & (dist[i][None, nt:] <= rd[rr][:, None]) & front[None, :] & allowed
    # ---------------------------------------------------------------- 隐私：不正对卫生间、更衣区的门口（开门时会拍到里面）
    PRIVK = ("卫", "洗手间", "更衣", "淋浴")
    pz = [R["poly"] for R in regions if R["policy"] == "private"]
    psrc = []
    for c in cores:
        if any(k in c["name"] for k in PRIVK):
            pz += [sbox(*q) for q in c["rects"]]
            psrc += [(c["name"], d) for d in c.get("doors") or []]
    for d in fd.get("doors") or []:
        nm = str(d.get("room") or "")
        if any(k in nm for k in PRIVK) and d.get("seg"):
            psrc.append((nm, d["seg"]))
    pz_u = unary_union(pz) if pz else Polygon()
    pdoors, seen = [], set()
    for nm, sg in psrc:
        (x0, y0), (x1, y1) = (sg[:2], sg[2:]) if len(sg) == 4 else sg
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if (round(mx, 1), round(my, 1)) in seen:
            continue
        for n in ([(0, 1), (0, -1)] if abs(y0 - y1) < 0.05 else [(1, 0), (-1, 0)]):
            pin, pout = Point(mx - n[0] * 0.4, my - n[1] * 0.4), Point(mx + n[0] * 0.4, my + n[1] * 0.4)
            if pz_u.contains(pin) and not pz_u.contains(pout) and free.contains(pout):     # 只管从隐私房间通到外面的门
                seen.add((round(mx, 1), round(my, 1)))
                pdoors.append(dict(name=nm[:-1] if nm.endswith("门") else nm, x=mx, y=my, nx=n[0], ny=n[1]))
                break
    bad = np.zeros(nc, bool)
    pwarn = {}
    if pdoors:
        PDm = np.array([[d["x"], d["y"]] for d in pdoors])
        PDn = np.array([[d["nx"], d["ny"]] for d in pdoors])
        PDt = PDm + PDn * 0.3
        for i, (px, py) in enumerate(P):
            v = np.array([px, py]) - PDm
            dd = np.hypot(v[:, 0], v[:, 1])
            fr = (v * PDn).sum(1) / (dd + 1e-9)
            idx = np.nonzero((dd <= PRIV_WARN_R) & (fr >= math.cos(math.radians(PRIV_WARN_FRONT))))[0]
            if not len(idx):
                continue
            co = np.empty((len(idx), 2, 2))
            co[:, 0, 0], co[:, 0, 1] = px, py
            co[:, 1] = PDt[idx]
            hit = tree.query(shapely.linestrings(co), predicate="intersects")
            blocked = np.zeros(len(idx), bool)
            blocked[np.unique(hit[0])] = True
            idx = idx[~blocked]
            if not len(idx):
                continue
            a = np.degrees(np.arctan2(PDm[idx, 1] - py, PDm[idx, 0] - px))
            pwarn[i] = (idx, dd[idx], a)
            rr = np.nonzero(rows_pos == i)[0]
            inv = np.abs((a[None, :] - rows_th[rr][:, None] + 180.0) % 360.0 - 180.0) <= hf[rr][:, None]
            strict = (dd[idx] <= PRIV_R) & (fr[idx] >= math.cos(math.radians(PRIV_FRONT)))
            bad[rr[(inv & strict[None, :]).any(1)]] = True
        CA[bad] = False
        CD[bad] = False
    isA = rows_code == "A"
    isB = np.isin(rows_code, ["B", "B4", "B6"])
    MTa = np.array(MT)
    struct = np.isin(MTa[rows_pos], ["外墙", "柱"]) & (d_wall[rows_pos] >= EARLY_CLEAR_M) & (d_open[rows_pos] >= EARLY_CLEAR_M)   # 先装：不挡砌墙、开洞

    isC = MTa[rows_pos] == "顶板"                           # 吊装候选点：只给「每个房间」那一步用，别的步骤不选
    CD[isC] = False
    hang_ok = isA & isC & ~bad & (d_open[rows_pos] >= EARLY_CLEAR_M)

    # 装修期间（隔墙砌完，货架、设备还没进场）800 万 2.8 mm 的候选各看得到哪些点：完工状态看得到的一定看得到，只补算被货架挡住的那些
    obst_mid = polys(final) + polys(colu) + polys(core) + door_obs
    tree_mid = STRtree(obst_mid) if obst_mid else None
    CM = np.zeros((nc, nt), bool)
    rA_ = rng("A", PPM_AREA)
    for i, (px, py) in enumerate(P):
        rr = np.nonzero((rows_pos == i) & isA)[0]
        if not len(rr) or not nt:
            continue
        v = vis[i, :nt].copy()
        idx = np.nonzero(~v & (dist[i, :nt] <= rA_))[0]
        if len(idx):
            if tree_mid is not None:
                co = np.empty((len(idx), 2, 2))
                co[:, 0, 0], co[:, 0, 1] = px, py
                co[:, 1, 0], co[:, 1, 1] = X[idx], Y[idx]
                hit = tree_mid.query(shapely.linestrings(co), predicate="intersects")
                blocked = np.zeros(len(idx), bool)
                blocked[np.unique(hit[0])] = True
                idx = idx[~blocked]
            v[idx] = True
        dif = np.abs((ang[i][None, :nt] - rows_th[rr][:, None] + 180.0) % 360.0 - 180.0)
        CM[rr] = v[None, :] & (dif <= hf[rr][:, None]) & (dist[i][None, :nt] >= MIN_R) & (dist[i][None, :nt] <= rA_)
    CM[bad] = False

    covered = np.zeros(nt, bool)
    cov_mid = np.zeros(nt, bool)                          # 先装的那批在装修期间看得到的点
    dcov = np.full(nd, -1)
    chosen = []

    def pick(r, role, pre=False):
        chosen.append(dict(row=int(r), role=role, pre=pre))
        covered[CA[r]] = True
        if pre:
            cov_mid[CM[r]] = True
        for j in np.nonzero(CD[r])[0]:
            if dcov[j] < 0:
                dcov[j] = len(chosen) - 1

    def gain(rows_mask, tmask):
        g = np.zeros(nc, np.int32)
        if tmask.any():
            g[rows_mask] = CA[np.ix_(np.nonzero(rows_mask)[0], np.nonzero(tmask)[0])].sum(1)
        return g

    # 0. 施工前先装：按现在的状态选（新墙没砌、设备没进场，只有柱、核心筒挡视线），兼顾隔墙砌完以后还有用
    now_obst = polys(colu) + polys(core)
    open_now = inner.difference(unary_union(now_obst)) if now_obst else inner
    gx, gy = [a.ravel() for a in np.meshgrid(xs, ys)]
    okn = shapely.contains_xy(open_now.buffer(-0.1), gx, gy)
    gx, gy = gx[okn], gy[okn]
    tree_now = STRtree(now_obst) if now_obst else None
    struct3 = (np.isin(MTa[rows_pos], ["外墙", "柱", "核心筒墙"])        # 现在就有的面：外墙、柱、楼梯间 / 电梯井 / 卫生间的墙
               & (d_wall[rows_pos] >= EARLY_CLEAR_M) & (d_open[rows_pos] >= EARLY_CLEAR_M))
    erows = np.nonzero(isA & struct3 & ~bad)[0]
    e0 = struct[erows]                                    # 原来那 5 台只在外墙 / 柱里选，保持不变
    NOWC = np.zeros((len(erows), len(gx)), bool)
    rA = rng("A", PPM_AREA)
    for i in np.unique(rows_pos[erows]):
        dx, dy = gx - P[i, 0], gy - P[i, 1]
        d = np.hypot(dx, dy)
        a = np.degrees(np.arctan2(dy, dx))
        idx = np.nonzero((d >= MIN_R) & (d <= rA))[0]
        v = np.zeros(len(gx), bool)
        if len(idx):
            if tree_now is not None:
                co = np.empty((len(idx), 2, 2))
                co[:, 0, 0], co[:, 0, 1] = P[i, 0], P[i, 1]
                co[:, 1, 0], co[:, 1, 1] = gx[idx], gy[idx]
                hit = tree_now.query(shapely.linestrings(co), predicate="intersects")
                blocked = np.zeros(len(idx), bool)
                blocked[np.unique(hit[0])] = True
                idx = idx[~blocked]
            v[idx] = True
        jj = np.nonzero(rows_pos[erows] == i)[0]
        dif = np.abs((a[None, :] - rows_th[erows[jj]][:, None] + 180.0) % 360.0 - 180.0)
        NOWC[jj] = v[None, :] & (dif <= SPEC["A"]["hfov"] / 2)
    seen_now = np.zeros(len(gx), bool)
    n_early = 0
    while len(erows) and len(gx) and n_early < EARLY_MAX:
        if seen_now.mean() >= EARLY_NOW_GOAL and (not nt or covered.mean() >= EARLY_LATER_GOAL):
            break
        g_now = NOWC[:, ~seen_now].sum(1)
        g_later = CA[erows][:, ~covered].sum(1) if nt else np.zeros(len(erows))
        sc = np.where(e0, g_now + EARLY_LATER_W * g_later, -1.0)
        j = int(np.argmax(sc))
        if sc[j] * GRID ** 2 < EARLY_MIN_GAIN_M2:
            break
        pick(int(erows[j]), "施工先装", pre=True)
        seen_now |= NOWC[j]
        n_early += 1
    # 0a. 砌墙前全覆盖（12-14 用户：优先保证砌墙前全部覆盖）：现在的敞开楼面补到 NOW_GOAL，只用现在就有的面，现在就装
    if EARLY_ROOMS and len(erows) and len(gx):
        CMe = CM[erows]
        while seen_now.mean() < NOW_GOAL:
            g_now = NOWC[:, ~seen_now].sum(1)
            sc = g_now + NOW_MID_W * (CMe[:, ~cov_mid].sum(1) if nt else 0)
            sc = np.where(g_now * GRID ** 2 >= NOW_MIN_GAIN_M2, sc, -1.0)
            j = int(np.argmax(sc))
            if sc[j] < 0:
                break
            pick(int(erows[j]), "施工先装", pre=True)
            chosen[-1]["batch"] = 1
            seen_now |= NOWC[j]
        if os.environ.get("RT_CCTV_DIAG") == "1":
            say("      [砌墙前] E 共 %d 台，现在看到 %.1f%%（差 %.1f ㎡），砌墙后 %.0f%%" % (
                len(chosen), seen_now.mean() * 100, (~seen_now).sum() * GRID ** 2, cov_mid.mean() * 100 if nt else 0))
    # 0b. 保证覆盖率（12-14 Alain：每个房间都要覆盖、要提前规划；用户：要保证覆盖率）
    # 按装修期间的状态：每个房间、本层的大厅和通道都看到 ROOM_GOAL。一台能到的先用现有墙、柱上的位置（现在就能装），
    # 到不了就用这间待砌隔墙上的位置（这面墙砌好后装）；再加一台多看不到 ROOM_MORE_GAIN_M2 就停。
    diag = os.environ.get("RT_CCTV_DIAG") == "1"
    if EARLY_ROOMS and nt:
        okop = d_open[rows_pos] >= EARLY_CLEAR_M
        isS = isA & ~bad & np.isin(MTa[rows_pos], ["外墙", "柱", "核心筒墙"]) & (d_wall[rows_pos] >= EARLY_CLEAR_M) & okop
        isP = isA & ~bad & (MTa[rows_pos] == "隔墙") & okop

        def gain_mid(rows_mask, tmask):
            g = np.zeros(nc, np.int32)
            if tmask.any() and rows_mask.any():
                g[rows_mask] = CM[np.ix_(np.nonzero(rows_mask)[0], np.nonzero(tmask)[0])].sum(1)
            return g
        for U in sorted([hall_u] + units, key=lambda U: -int(U["m"].sum())):
            m = U["m"]
            npt = int(m.sum())
            area = npt * GRID ** 2
            if area < TINY_ROOM_M2:
                continue
            U["before"] = float(cov_mid[m].mean())
            added = []
            while cov_mid[m].mean() < ROOM_GOAL and len(added) < 1 + int(area // ROOM_PER_M2):
                left = m & ~cov_mid
                have = int((m & cov_mid).sum())
                g1, g3 = gain_mid(isS, left), gain_mid(isP, left)
                r1, r3 = int(np.argmax(g1)), int(np.argmax(g3))
                if (have + g1[r1]) / npt >= ROOM_GOAL:                 # 现有墙、柱上的一台就够
                    r = r1
                elif (have + g3[r3]) / npt >= ROOM_GOAL:               # 隔墙上的一台就够
                    r = r3
                else:
                    r = r1 if g1[r1] > 0 and g1[r1] >= ROOM_STRUCT_PREF * g3[r3] else r3
                g = max(g1[r], g3[r])
                first = not added and U["before"] < 0.3
                if g * GRID ** 2 < (ROOM_MIN_GAIN_M2 if first else ROOM_MORE_GAIN_M2):
                    break
                pick(r, "房间先装", pre=True)
                chosen[-1]["unit"] = U["name"]
                added.append(r)
            if diag:
                left = np.nonzero(m & ~cov_mid)[0]
                g1, g3 = gain_mid(isS, m & ~cov_mid), gain_mid(isP, m & ~cov_mid)
                never = int((~CM[np.nonzero(isS | isP)[0]][:, left].any(0)).sum()) if len(left) else 0
                say("      [保证] %-20s %-5s %6.1f ㎡  砌墙后看到 %3.0f%% → %3.0f%%（差 %4.1f ㎡，谁也看不到的 %4.1f ㎡；再加一台最多 墙柱 %.1f / 隔墙 %.1f ㎡） 加 %s" % (
                    U["name"], U["kind"], area, U["before"] * 100, cov_mid[m].mean() * 100, len(left) * GRID ** 2, never * GRID ** 2,
                    g1.max() * GRID ** 2, g3.max() * GRID ** 2, "、".join(MT[rows_pos[r]] for r in added) or "—"))
    # 1. 出入口
    while nd and (dcov < 0).any():
        left = dcov < 0
        gd = CD[:, left].sum(1)
        if gd.max() == 0:
            break
        score = gd.astype(np.int64) * 100000 + gain(np.ones(nc, bool), ~covered)
        pick(int(np.argmax(score)), "出入口")
    # 2. 大厅全景（外墙 / 结构柱上的 800 万）
    for ri in sorted(range(len(regions)), key=lambda i: -regions[i]["gross"]):
        R = regions[ri]
        if R["policy"] not in ("key", "cover") or R["gross"] < HALL_M2:
            continue
        for _ in range(2 if R["gross"] >= HALL2_M2 else 1):
            g = gain(isA & struct, (reg == ri) & ~covered)
            if g.max() < key_pts:
                break
            pick(int(np.argmax(g)), "大厅全景")

    # 3 / 4. 仓库先用 800 万补到 COVER_KEY，再和其余区域一起用 200 万补到 COVER_GOAL
    def fill(pols, rows_mask, role, goal, min_pts):
        while True:
            todo = [ri for ri in range(len(regions)) if regions[ri]["policy"] in pols
                    and (reg == ri).any() and covered[reg == ri].mean() < goal]
            if not todo:
                break
            g = gain(rows_mask, np.isin(reg, todo) & ~covered)
            if g.max() < min_pts:
                break
            pick(int(np.argmax(g)), role)
    fill(("key",), isA & ~isC, "仓库", COVER_KEY, key_pts)
    fill(COVERED, isB, "补点", COVER_GOAL, cell_pts)

    cams = []
    for k, c in enumerate(chosen):
        r = c["row"]
        i = rows_pos[r]
        cnt = Counter(reg[CA[r]].tolist())
        dn = [doors[j]["name"] for j in np.nonzero(CD[r])[0]]
        if cnt:                                           # 记在它主要看的区域；只看门的记在门所在的区域，再不行按安装位置
            ri = cnt.most_common(1)[0][0]
        else:
            pts_ = [Point(doors[j]["x"], doors[j]["y"]) for j in np.nonzero(CD[r])[0]] + [Point(*P[i])]
            ri = next((m for pt in pts_ for m, R in enumerate(regions) if R["poly"].buffer(0.35).contains(pt)), len(regions) - 1)
        note, pn = "", []
        if i in pwarn:
            idx, dd, a = pwarn[i]
            inv = np.abs((a - rows_th[r] + 180.0) % 360.0 - 180.0) <= SPEC[str(rows_code[r])]["hfov"] / 2
            if inv.any():
                pn = list(OrderedDict.fromkeys(pdoors[k]["name"] for k in idx[inv]))
                dm = ["%.0f m" % v for v in sorted(dd[inv])[:2]]
                note = T("视野里有%s门口（%s），安装时把镜头压低或偏开，开门时不要拍到里面" % ("、".join(pn), "、".join(dm)),
                         "%s door in view (%s): tilt the lens down or aside so it cannot see inside when the door opens" % (
                             ", ".join(N(x) for x in pn), ", ".join(dm)))
        role = "办公类" if c["role"] == "补点" and regions[ri]["policy"] == "office" else c["role"]
        cams.append(dict(note=note, priv=pn, wall_d=float(d_wall[i]), code=str(rows_code[r]), x=float(P[i, 0]), y=float(P[i, 1]), theta=float(rows_th[r]), mount=MT[i],
                         role=role, region=regions[ri]["name"], area=float(CA[r].sum() * GRID ** 2),
                         doors="、".join(OrderedDict.fromkeys(dn)), pre=bool(c.get("pre")),
                         unit=c.get("unit", ""), batch=int(c.get("batch", 0))))

    # 统计、画图用的多边形
    half = GRID / 2
    tpoly = free.buffer(-0.05)

    def cells(m):
        if not m.any():
            return Polygon()
        return shapely.union_all(shapely.box(X[m] - half, Y[m] - half, X[m] + half, Y[m] + half)).intersection(tpoly)
    reg_stats = []
    for ri, R in enumerate(regions):
        m = reg == ri
        if R["policy"] in COVERED and not m.any():
            continue
        if R["policy"] not in COVERED and R["free"].area < 0.5:
            continue
        reg_stats.append(dict(name=R["name"], policy=R["policy"], area=float(m.sum() * GRID ** 2) if m.any() else float(R["free"].area),
                              cover=float(covered[m].mean()) if m.any() else None, ncam=sum(1 for c in cams if c["region"] == R["name"])))
    # 先装那批（大厅全景机）：现在——新墙还没砌、设备货架还没进场，只有外墙、柱、核心筒挡视线——和隔墙砌完以后，各看得到多少
    pre_k = [k for k, c in enumerate(cams) if c["pre"]]
    cov_now = np.zeros(len(gx), bool)
    cov_later = np.zeros(nt, bool)
    for k in pre_k:
        c = cams[k]
        dx, dy = gx - c["x"], gy - c["y"]
        d = np.hypot(dx, dy)
        a = np.degrees(np.arctan2(dy, dx))
        idx = np.nonzero((d >= MIN_R) & (d <= rng(c["code"], PPM_AREA))
                         & (np.abs((a - c["theta"] + 180.0) % 360.0 - 180.0) <= SPEC[c["code"]]["hfov"] / 2))[0]
        if len(idx) and tree_now is not None:
            co = np.empty((len(idx), 2, 2))
            co[:, 0, 0], co[:, 0, 1] = c["x"], c["y"]
            co[:, 1, 0], co[:, 1, 1] = gx[idx], gy[idx]
            hit = tree_now.query(shapely.linestrings(co), predicate="intersects")
            blocked = np.zeros(len(idx), bool)
            blocked[np.unique(hit[0])] = True
            idx = idx[~blocked]
        later_wall = c["mount"] == "隔墙"                    # 装在待砌隔墙上的：砌墙前还没有它
        c["area_now"] = 0.0 if later_wall else float(len(idx) * GRID ** 2)
        if not later_wall:
            cov_now[idx] = True
        cov_later |= CA[chosen[k]["row"]]
        c["area_mid"] = float(CM[chosen[k]["row"]].sum() * GRID ** 2)
    now_poly = Polygon()
    if cov_now.any():
        now_poly = shapely.union_all(shapely.box(gx[cov_now] - half, gy[cov_now] - half, gx[cov_now] + half, gy[cov_now] + half)).intersection(open_now.buffer(-0.05))
    early_cov = dict(now_poly=now_poly, later_poly=cells(cov_later), now=float(cov_now.mean()) if len(gx) else 0.0,
                     later=float(cov_later.mean()) if nt else 0.0, mid=float(cov_mid.mean()) if nt else 0.0, mid_poly=cells(cov_mid))
    # 每个房间：隔墙砌完后先装的看到多少、是哪几台
    unit_stats = []
    rows_pre = [(cams[k], CM[chosen[k]["row"]]) for k in pre_k]
    for U in [hall_u] + units:
        m = U["m"]
        if not m.any():
            continue
        area = float(m.sum() * GRID ** 2)
        if U["kind"] == "hall" and area < TINY_ROOM_M2:      # 整层几乎都是房间时，大厅只剩几平米的零头，不列
            continue
        see = [c for c, ca in rows_pre if ca[m].sum() * GRID ** 2 >= max(3.0, 0.15 * area)]
        unit_stats.append(dict(name=U["name"], kind=U["kind"], policy=U["policy"], area=area, cover=float(cov_later[m].mean()),
                               mid=float(cov_mid[m].mean()), miss=float((m & ~cov_mid).sum() * GRID ** 2), cams=see))
    skipped = [(R["name"], R["policy"]) for R in regions if R["policy"] in ("private", "tiny") and R["free"].area >= 0.5]
    pdraw = [sbox(*q) for c in cores if any(k in c["name"] for k in PRIVATE) for q in c["rects"]]
    pdraw += [sbox(*q) for r in fd["rooms"] if any(k in r["name"] for k in PRIVATE) for q in r["rects"]]
    excl = unary_union([excl] + pdraw).intersection(inner).difference(colu)
    return dict(key=key, cams=cams, regions=reg_stats, doors=[dict(d, cam=int(dcov[j])) for j, d in enumerate(doors)], door_skip=door_skip,
                cov_poly=cells(covered), miss_poly=cells(~covered), excl=excl, nt=nt, cover=float(covered.mean()) if nt else 1.0,
                n_bad=int(bad.sum()), n_pdoors=len(pdoors), early=early_cov, units=unit_stats, skipped=skipped,
                ncand=nc, npos=npos, shell=S)


def _best_inside(allowed, tgt, n, rmax=8.0, front=60.0, step=0.25):
    """核心筒里找一个对着 tgt（门的中点，n = 门往里的方向）的位置：在门正面 front° 以内、直线看得到门、离门最远（不超过 rmax）"""
    from shapely.geometry import LineString, Point
    inner = allowed.buffer(-0.35)
    if inner.is_empty:
        return None
    hull = allowed.buffer(0.05)
    t2 = (tgt[0] + n[0] * 0.3, tgt[1] + n[1] * 0.3)
    x0, y0, x1, y1 = inner.bounds
    best = None
    for i in range(int((x1 - x0) / step) + 1):
        for j in range(int((y1 - y0) / step) + 1):
            x, y = x0 + i * step, y0 + j * step
            vx, vy = x - tgt[0], y - tgt[1]
            d = math.hypot(vx, vy)
            if not 1.5 <= d <= rmax or (vx * n[0] + vy * n[1]) / d < math.cos(math.radians(front)):
                continue
            if inner.contains(Point(x, y)) and hull.contains(LineString([(x, y), t2])) and (best is None or d > best[0]):
                best = (d, x, y)
    return (best[1], best[2]) if best else None


def core_cams(key, S, exits, cores, private_rects, door_skip):
    """楼梯间、电房（核心筒，内部没有建模）：每间 1 台，位置示意。
    首层带外门的楼梯间用 800 万对着外门；其余楼梯间 200 万对着楼梯门；楼梯门外面是更衣区的，背对门只看楼梯。"""
    from shapely.geometry import box as sbox
    from shapely.ops import unary_union
    Dp = S["D"]
    inward = {"W": (1, 0), "E": (-1, 0), "S": (0, 1), "N": (0, -1)}
    priv = unary_union([sbox(*q) for q in private_rects]).buffer(0.1) if private_rects else None
    skip = {lab for lab, _ in door_skip}
    mid = lambda q: ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
    inr = lambda pt, r, m=0.5: r[0] - m <= pt[0] <= r[2] + m and r[1] - m <= pt[1] <= r[3] + m
    out = []
    for c in cores:
        nm = c["name"]
        r = list(c["rects"][0])
        if "楼梯" in nm:
            if "货梯" in nm or "电梯" in nm:
                r[2] = min(r[2], 8.8)                          # 楼梯和货梯合在一个核心筒里：只取楼梯那一段
            north = (r[1] + r[3]) / 2 > Dp / 2
            label = "西北楼梯间" if north else "西南楼梯间"
            allowed = sbox(*r)
            gown = priv is not None and allowed.intersects(priv)      # 这个楼梯间里有更衣风淋室（26栋1F 西南楼梯）
            if gown:
                allowed = allowed.difference(priv)
            ext = [e for e in exits if e.get("kind") == "stairext" and inr(mid(e["seg"]), r)]
            ds = [d for d in c.get("doors") or [] if mid(d)[0] <= r[2] + 0.1]
            note = T("楼梯间内部没有建模，位置示意，现场按梯段和平台定",
                     "Stairwell interior not modelled: position indicative, fix on site to suit the flights and landings")
            if ext:
                tgt, n, code, what = mid(ext[0]["seg"]), inward[ext[0]["wall"]], "A", ext[0]["name"]
                if gown:
                    note += T("；镜头不要带到更衣风淋室的门", "; keep the gowning-room door out of view")
            elif ds:
                tgt, code, what = mid(ds[0]), "B", "楼梯门（楼梯间一侧）"
                nn = [(0, 1), (0, -1)] if abs(ds[0][1] - ds[0][3]) < 0.05 else [(1, 0), (-1, 0)]
                n = next((v for v in nn if inr((tgt[0] + v[0] * 0.5, tgt[1] + v[1] * 0.5), r, 0.0)), nn[0])
            else:
                continue
            if not ext and ("西北楼梯口" if north else "西南楼梯口") in skip:     # 门外是更衣区：不对着门，装在门内侧上方只看楼梯
                pos, theta, what = (tgt[0] + n[0] * 0.5, tgt[1] + n[1] * 0.5), math.degrees(math.atan2(n[1], n[0])) % 360, ""
                note = T("楼梯门外面是更衣区：装在门内侧上方、背对门，只看楼梯；位置示意",
                         "The stair door opens into a gowning area: mount above the door inside the stairwell, facing away from it, "
                         "to view the stairs only; position indicative")
            else:
                pos = _best_inside(allowed, tgt, n)
                if pos is None:
                    continue
                theta = math.degrees(math.atan2(tgt[1] - pos[1], tgt[0] - pos[0])) % 360
            out.append(dict(code=code, x=pos[0], y=pos[1], theta=round(theta, 1), mount="楼梯间墙", role="楼梯间", region=label, area=0.0,
                            doors=what, pre=False, note=note))
        elif "电房" in nm or "配电" in nm:
            ext = [e for e in exits if e.get("wall") in inward and inr(mid(e["seg"]), r)]
            corners = [(r[0] + 0.4, r[3] - 0.4), (r[2] - 0.4, r[3] - 0.4), (r[0] + 0.4, r[1] + 0.4), (r[2] - 0.4, r[1] + 0.4)]
            pos = max(corners, key=lambda q: min([math.dist(q, mid(e["seg"])) for e in ext] or [0.0]))    # 离外门最远的角；没有门的数据取西北角
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            out.append(dict(code="B", x=pos[0], y=pos[1], theta=round(math.degrees(math.atan2(cy - pos[1], cx - pos[0])) % 360, 1), mount="电房墙",
                            role="电房", region="电房", area=0.0, doors="、".join(OrderedDict.fromkeys(e["name"] for e in ext)), pre=False,
                            note=T("电房内部没有建模，位置示意，避开配电柜上方",
                                   "Electrical room interior not modelled: position indicative, keep clear of the space above the switchgear")))
    return out


def outdoor_cams(key, S, exits, link):
    """室外四周：东、西外墙中部各 2 台背靠背沿墙看南北（往外偏 30°）；26栋南端、28栋北端各 1 台；两栋之间在 28栋南墙、连廊两侧各 1 台。
    室外场地没有建模，不算覆盖；看到的门取所在外墙上的洞口。只有西侧 4 台算施工期先装。"""
    Wd, Dp = S["W"], S["D"]
    o, ym = 0.35, S["D"] / 2
    out = []

    def add(tag, x, y, theta, wall, lo, hi, region, pre):
        ms = []
        for e in exits:
            if e.get("wall") == wall:
                m = (e["seg"][1] + e["seg"][3]) / 2 if wall in "WE" else (e["seg"][0] + e["seg"][2]) / 2
                if lo <= m <= hi:
                    ms.append((abs(m - (y if wall in "WE" else x)), e["name"]))
        out.append(dict(tag=tag, code="A4", x=x, y=y, theta=theta, mount="外墙（室外）", role="室外", region=region, area=0.0,
                        doors="、".join(OrderedDict.fromkeys(nm for _, nm in sorted(ms))), pre=pre, note=""))
    add("W1", -o, ym, 120.0, "W", ym, Dp, "西侧室外（装卸场地）北段", True)
    add("W2", -o, ym, 240.0, "W", 0, ym, "西侧室外（装卸场地）南段", True)
    add("E1", Wd + o, ym, 60.0, "E", ym, Dp, "东侧室外（东院墙一侧）北段", False)
    add("E2", Wd + o, ym, 300.0, "E", 0, ym, "东侧室外（东院墙一侧）南段", False)
    if key.startswith("26"):
        add("S1", Wd - 0.5, -o, 210.0, "S", 0, Wd, "南端室外", False)          # 北面是两栋之间，由 28栋 南墙上的 G1、G2 看
    else:
        add("N1", Wd - 0.5, Dp + o, 150.0, "N", 0, Wd, "北端室外", False)
        add("G1", link[0] - 0.5, -o, 210.0, "S", 0, link[0], "两栋之间（连廊西侧）", False)
        add("G2", link[1] + 0.5, -o, 330.0, "S", link[1], Wd, "两栋之间（连廊东侧）", False)
    return out


def number(key, cams):
    b, f = key[:2], key[3]
    order = lambda c: (round(c["y"], 1), c["x"])
    first = sorted([c for c in cams if c["role"] == "施工先装"], key=lambda c: (c.get("batch", 0),) + order(c))   # 原来的 5 台在前，编号不变        # 施工前先装的单独编号（带 E），以后完整方案怎么重排都不变
    for k, c in enumerate(first):
        c["id"] = "%s-%s-E%d" % (b, f, k + 1)
        c["short"] = "E%d" % (k + 1)
    rooms = sorted([c for c in cams if c["role"] == "房间先装"], key=order)          # 12-14 每个房间一台：编 R，原来的 E 不动
    for k, c in enumerate(rooms):
        c["id"] = "%s-%s-R%d" % (b, f, k + 1)
        c["short"] = "R%d" % (k + 1)
    stairs = sorted([c for c in cams if c["role"] in ("楼梯间", "电房") and c["pre"]], key=order)     # 先装的楼梯间、电房：编 S
    for k, c in enumerate(stairs):
        c["id"] = "%s-%s-S%d" % (b, f, k + 1)
        c["short"] = "S%d" % (k + 1)
    rest = sorted([c for c in cams if c["role"] not in ("室外", "施工先装", "房间先装") and not (c["role"] in ("楼梯间", "电房") and c["pre"])], key=order)
    for k, c in enumerate(rest):
        c["id"] = "%s-%s-%02d" % (b, f, k + 1)
        c["short"] = "%02d" % (k + 1)
    inside = first + rooms + stairs + rest
    outside = [c for c in cams if c["role"] == "室外"]
    for c in outside:
        c["id"] = "%s-%s" % (b, c["tag"])
        c["short"] = c["tag"]
    return inside + outside


# ============================================================================================ 画图（DXF）
LAYERS = [("监控-A", 1, "Continuous", 30), ("监控-B", 5, "Continuous", 30), ("监控-视场A", 1, "Continuous", 13),
          ("监控-视场B", 5, "Continuous", 13), ("监控-先装", 6, "Continuous", 35), ("监控-覆盖", 3, "Continuous", 0),
          ("监控-未覆盖", 30, "Continuous", 0), ("监控-不设", 8, "Continuous", 13), ("监控-图例", 7, "Continuous", 18),
          ("监控-问题", 1, "Continuous", 35)]
RGB_COV, RGB_MISS = (205, 236, 205), (255, 214, 186)
RGB_NOW = (206, 226, 247)               # 只出先装时：现在看得到、隔墙砌完后被挡住的范围


def draw_plan(sh, msp, PL, cams, low, early=False):
    """low：填色实体的（句柄, 先后）——主流程最后统一设成最先画（set_redraw_order 每调一次会整表替换，不能每层各调一次）。
    early=True：只画先装那批，底色换成「现在看得到」（浅蓝）和「隔墙砌完后仍看得到」（绿）。"""

    def fill(poly, layer, rgb=None, pattern=None, key="1"):
        for g in polys(poly):
            if g.area < 0.05:
                continue
            h = msp.add_hatch(color=8, dxfattribs=dict(layer=layer))
            if pattern:
                h.set_pattern_fill(pattern, scale=45, color=8, style=0)
            else:
                h.set_solid_fill(color=7, style=0, rgb=rgb)          # style 0 = 奇偶规则，设备、货架、柱子留白
            h.paths.add_polyline_path([sh.P(x, y) for x, y in list(g.exterior.coords)[:-1]], is_closed=True, flags=1)
            for ring in g.interiors:
                h.paths.add_polyline_path([sh.P(x, y) for x, y in list(ring.coords)[:-1]], is_closed=True, flags=0)
            low.append((h.dxf.handle, key))
    if early:
        fill(PL["early"]["now_poly"], "监控-覆盖", RGB_NOW, key="1")
        fill(PL["early"].get("mid_poly", PL["early"]["later_poly"]), "监控-覆盖", RGB_COV, key="2")
    else:
        fill(PL["cov_poly"], "监控-覆盖", RGB_COV)
        fill(PL["miss_poly"], "监控-未覆盖", RGB_MISS)
        fill(PL["excl"], "监控-不设", pattern="ANSI31")

    for c in cams:
        A = c["code"].startswith("A")
        lay = "监控-A" if A else "监控-B"
        x, y, th = c["x"], c["y"], math.radians(c["theta"])
        hf = math.radians(SPEC[c["code"]]["hfov"] / 2)
        R = 3.0
        wedge = [sh.P(x, y)] + [sh.P(x + R * math.cos(th + a), y + R * math.sin(th + a)) for a in [-hf + k * hf / 4 for k in range(9)]]
        sh.poly(wedge, "监控-视场A" if A else "监控-视场B")
        ring = [sh.P(x + 0.28 * math.cos(k * math.pi / 8), y + 0.28 * math.sin(k * math.pi / 8)) for k in range(16)]
        h = msp.add_hatch(color=256, dxfattribs=dict(layer=lay))
        h.set_solid_fill(color=256)
        h.paths.add_polyline_path(ring, is_closed=True, flags=1)
        sh.poly(ring, lay)
        lx, ly = x + 1.9 * math.cos(th), y + 1.9 * math.sin(th)
        cx, cy = sh.P(lx, ly)
        sh.text("%s %s%s" % (c["short"], c["code"], T(" 先装", " early") if c["pre"] and not early else ""), cx, cy, 210, lay)
        if (c["pre"] and not early) or (early and c.get("mount") in ("顶板", "隔墙")):       # 只出先装时：方框 = 装在待砌隔墙上（或吊装）的
            sh.poly(sh.rect_pts([x - 0.45, y - 0.45, x + 0.45, y + 0.45]), "监控-先装")
    for d in PL["doors"]:
        if d["cam"] < 0 and not early:
            msp.add_circle(sh.P(d["x"], d["y"]), 600, dxfattribs=dict(layer="监控-问题"))


def legend(sh, msp, fr, sc, rows, top):
    from ezdxf.enums import TextEntityAlignment as TA
    fx0, fy0, fx1, fy1 = fr
    x00, y1 = fx0 + 30 * sc, fy1 - 10 * sc
    sh.text(T("图例", "Legend"), x00, y1, 3.2 * sc, "监控-图例", align=TA.TOP_LEFT)
    per = max(2, min(7, int(((fy1 - top) / sc - 18.6) / 4.6) + 1))
    colw = 165
    while per < 9 and math.ceil(len(rows) / per) * colw > 385:
        per += 1
    for i, (sym, txt) in enumerate(rows):
        x0 = x00 + (i // per) * colw * sc
        y = y1 - (6 + 4.6 * (i % per)) * sc
        box = [(x0, y - 1.6 * sc), (x0 + 9 * sc, y - 1.6 * sc), (x0 + 9 * sc, y + 1.6 * sc), (x0, y + 1.6 * sc)]
        k = sym[0] if sym else None
        if k == "cam":
            lay = "监控-A" if sym[1].startswith("A") else "监控-B"
            cx = x0 + 2 * sc
            msp.add_lwpolyline([(cx, y), (x0 + 9 * sc, y + 1.6 * sc), (x0 + 9 * sc, y - 1.6 * sc)], close=True,
                               dxfattribs=dict(layer="监控-视场A" if lay == "监控-A" else "监控-视场B"))
            h = msp.add_hatch(color=256, dxfattribs=dict(layer=lay))
            h.set_solid_fill(color=256)
            h.paths.add_polyline_path([(cx + 0.9 * sc * math.cos(a * math.pi / 8), y + 0.9 * sc * math.sin(a * math.pi / 8)) for a in range(16)], is_closed=True)
        elif k == "pre":
            msp.add_lwpolyline([(x0 + 2.5 * sc, y - 2 * sc), (x0 + 6.5 * sc, y - 2 * sc), (x0 + 6.5 * sc, y + 2 * sc), (x0 + 2.5 * sc, y + 2 * sc)],
                               close=True, dxfattribs=dict(layer="监控-先装"))
        elif k == "fill":
            msp.add_lwpolyline(box, close=True, dxfattribs=dict(layer="监控-图例"))
            h = msp.add_hatch(dxfattribs=dict(layer="监控-图例"))
            h.set_solid_fill(color=7, rgb=sym[1])
            h.paths.add_polyline_path(box, is_closed=True)
        elif k == "hatch":
            msp.add_lwpolyline(box, close=True, dxfattribs=dict(layer="监控-图例"))
            h = msp.add_hatch(color=8, dxfattribs=dict(layer="监控-不设"))
            h.set_pattern_fill("ANSI31", scale=45, color=8)
            h.paths.add_polyline_path(box, is_closed=True)
        elif k == "circle":
            msp.add_circle((x0 + 4.5 * sc, y), 1.6 * sc, dxfattribs=dict(layer="监控-问题"))
        sh.text(txt.replace("m²", "m2"), x0 + 11 * sc, y, 2.4 * sc, "监控-图例", align=TA.MIDDLE_LEFT)


def legend_rows(PL, cams):
    cnt = Counter(c["code"] for c in cams)
    longer = T("同档长焦，报价机型有无此焦距待确认", "same class, longer lens; availability in the quoted model TBC")
    use = {"A": T("出入口、楼梯间外门、仓库、大厅全景", "entrances, stair outer doors, stores, hall overview"),
           "A4": T("室外，沿外墙", "outdoor, along the outer walls"), "B": T("报价机型", "quoted model"), "B4": longer, "B6": longer}
    rows = []
    for code in SPEC:
        if cnt.get(code):
            rows.append((("cam", code), T("%s  %s（%s）  %d 台", "%s  %s (%s)  ×%d") % (code, spec_name(code), use[code], cnt[code])))
    npre = sum(1 for c in cams if c["pre"])
    if npre:
        rows.append((("pre",), T("施工期先装（装在外墙 / 结构柱上，装修期间拍摄、做延时记录）  %d 台",
                                 "Install early (on outer walls / structural columns; filming and time-lapse during the fit-out)  ×%d") % npre))
    rows.append((("fill", RGB_COV), T("看得清人在做什么的范围（每米 ≥62.5 像素）  本层要覆盖的地面 %s",
                                      "Observation-level coverage (≥62.5 px/m)  %s of this floor's target area") % pct(PL["cover"])))
    rows.append((("fill", RGB_MISS), T("要覆盖但没覆盖到的地面（设备占地、不到 0.9 m 的夹缝不计）",
                                       "Target area not covered (equipment footprints and gaps under 0.9 m excluded)")))
    rows.append((("hatch",), T("不设摄像机：卫生间、更衣、茶水间（隐私），6 ㎡ 以下小间",
                               "No cameras: toilets, gowning areas, pantry (privacy); rooms under 6 m²")))
    if any(d["cam"] < 0 for d in PL["doors"]):
        rows.append((("circle",), T("出入口没有摄像机正面看到（需人工补点）", "Entrance with no camera facing it (add one manually)")))
    if any(c["role"] in ("楼梯间", "电房", "室外") for c in cams):
        rows.append((None, T("楼梯间、电房、室外的点位是示意（没有建模，不算覆盖），现场定位置",
                             "Stairwell, electrical-room and outdoor cameras are indicative (not modelled, not in the coverage figure)")))
    rows.append((None, T("扇形 = 镜头朝向和水平视场角（只画 3 m 长）；编号旁的字母 = 机型代码，见 监控-00",
                         "Wedge = lens direction and horizontal field of view (drawn 3 m long); letter after the number = camera type, see CCTV-00")))
    return rows


# ============================================================================================ 首页（说明汇总）和点位表
def legend_rows_early(PL, cams):
    cnt = Counter(c["code"] for c in cams)
    E = PL["early"]
    n_e = sum(1 for c in cams if c["role"] == "施工先装")
    n_r = sum(1 for c in cams if c["role"] == "房间先装")
    n_s = sum(1 for c in cams if c["role"] in ("楼梯间", "电房"))
    n_p = sum(1 for c in cams if c.get("mount") == "隔墙")
    use = {"A": T("室内：E %d 台，R %d 台，S %d 台" % (n_e, n_r, n_s), "indoor: E ×%d, R ×%d, S ×%d" % (n_e, n_r, n_s)),
           "A4": T("室外，西外墙", "outdoor, on the west wall")}
    rows = []
    for code in SPEC:
        if cnt.get(code):
            rows.append((("cam", code), T("%s  %s（%s）  %d 台", "%s  %s (%s)  ×%d") % (code, spec_name(code), use.get(code, ""), cnt[code])))
    if n_p:
        rows.append((("pre",), T("方框 = 装在待砌的隔墙上，这面墙砌好后再装  %d 台；其余现在就装" % n_p,
                                 "Square = on a partition still to be built: install once it is up  ×%d; all others install now" % n_p)))
    rows.append((("fill", RGB_NOW), T("砌墙前看得到、隔墙砌完后被挡住的范围（砌墙前看得到本层地面的 %s）",
                                      "Seen before the partitions, blocked once they are built (%s of the floor is seen before)") % pct(E["now"])))
    rows.append((("fill", RGB_COV), T("隔墙砌完后仍看得到的范围（要覆盖地面的 %s；货架设备进场后 %s）",
                                      "Still seen after the partitions are built (%s of the target area; %s once racks and equipment are in)")
                 % (pct(E.get("mid", E["later"])), pct(E["later"]))))
    rows.append((None, T("图上的隔墙、设备、货架是完工后的布置，现在还没有", "Partitions, equipment and racks are drawn as finished; they are not there yet")))
    rows.append((None, T("装在现有墙、柱上的都离待砌的墙和外墙洞口 %g m 以上", "Cameras on existing walls / columns are at least %g m from walls still to be built and outer-wall openings")
                 % EARLY_CLEAR_M))
    if n_s or any(c["role"] == "室外" for c in cams):
        rows.append((None, T("S（楼梯间、电房）和室外的点位是示意：没有建模，不算进覆盖率",
                             "S (stairs, electrical rooms) and outdoor cameras are indicative: not modelled, not in the coverage")))
    rows.append((None, T("扇形 = 镜头朝向和水平视场角（只画 3 m 长）；E = 看砌墙前的敞开楼面，R = 为砌墙后的房间加的",
                         "Wedge = lens direction and field of view (3 m long); E = open floor before partitions, R = for the rooms")))
    return rows


def early_checks():
    """装之前现场要核对的（只出先装时的说明页和点位表共用）"""
    return [
        T("R 是按现在的布局图定的：哪间房的隔墙位置改了，那间的 R 要跟着改。装在隔墙上的，等墙砌好后按实际的墙定位置，装在离墙角 0.5 m 以内、对着房间对角。",
          "The R cameras follow the current layout drawing: if a room's partitions move, its R camera moves with them. Those on partitions are positioned on the wall as actually built, within 0.5 m of the corner and aimed at the opposite corner."),
        T("还没拆的旧隔墙：本图按现有的外墙、柱、楼梯间、卫生间算视线，没有算要拆的旧隔墙。拆除之前有的机位会被旧墙挡住一部分，拆完就看得到。",
          "Old partitions not yet demolished: sight lines here are worked out from the existing outer walls, columns, stairs and toilets only, not from the old partitions due for demolition. Until those come down some cameras will be partly blocked."),
        T("26栋1F 行车的牛腿和轨道梁、柱子包板、外墙内侧贴板：先装的点位碰上了就往旁边挪，或用可拆的支架。",
          "Crane corbels and runway beams on Bldg 26 1F, column cladding and wall lining: where an early camera clashes with one of these, shift it sideways or use a removable bracket."),
        (T("以后的吊顶：装在吊顶底标高以下（有 3.0 m 吊顶的房间装在 2.8 m 左右），免得封吊顶时再动；26栋1F 洁净区不吊顶（甲方 12-16 定），不受这一条限制。",
           "Future ceilings: mount below the finished ceiling level (about 2.8 m in rooms with a 3.0 m ceiling), so nothing has to move when the ceilings are closed. The Bldg 26 1F cleanroom will have no suspended ceiling (owner's decision, 16 Dec), so this does not apply there.")
         if _noceil26() else
         T("以后的吊顶：装在吊顶底标高以下（26栋1F 洁净吊顶底 4.25 m；有 3.0 m 吊顶的房间装在 2.8 m 左右），免得封吊顶时再动。",
           "Future ceilings: mount below the finished ceiling level (the Bldg 26 1F cleanroom ceiling is at 4.25 m; in rooms with a 3.0 m ceiling mount at about 2.8 m), so nothing has to move when the ceilings are closed.")),
        T("室外 4 台和外墙翻新的先后：外墙翻新时要拆下来或做好保护。",
          "The four outdoor cameras and the facade renovation: take them down or protect them while the facade is being renovated."),
        T("布局如果再改：重新出这套图，核对这批点位离新墙的距离；已装的位置尽量不动。",
          "If the layout changes again: re-issue this set and check each camera's distance to the new walls, keeping the installed positions where possible."),
        T("各入口和每层张贴「视频监控区域」告知牌；工人出镜用于宣传、纪录片，要另签书面同意。",
          "Post \"CCTV in operation\" notices at every entrance and on every floor; using footage of workers in promotion or documentaries needs their separate written consent."),
    ]


def early_summary(results):
    rows = []
    part = lambda c: c.get("mount") == "隔墙"
    for R in results:
        cs = [c for c in R["cams"] if c["pre"]]
        us = [u for u in R.get("units", []) if u["kind"] != "hall"]
        rows.append(dict(key=R["key"], inn=sum(1 for c in cs if c["role"] != "室外"), out=sum(1 for c in cs if c["role"] == "室外"), n=len(cs),
                         now=R["early"]["now"], mid=R["early"].get("mid", 0.0), later=R["early"]["later"],
                         e=sum(1 for c in cs if c["role"] == "施工先装"), r=sum(1 for c in cs if c["role"] == "房间先装"),
                         r_now=sum(1 for c in cs if c["role"] == "房间先装" and not part(c)), r_wall=sum(1 for c in cs if part(c)),
                         s=sum(1 for c in cs if c["role"] in ("楼梯间", "电房")),
                         rooms=len(us), rooms_ok=sum(1 for u in us if u["cams"]), miss=[u["name"] for u in us if not u["cams"]],
                         low=[(u["name"], u["mid"], u["miss"]) for u in R.get("units", []) if u["miss"] > 3.0],
                         worst=max([u["miss"] for u in R.get("units", [])] or [0.0])))
    return rows


def cover_html_early(results):
    E = early(results)
    ES = early_summary(results)
    mt = Counter(c["mount"] for _, c in E["cams"])
    h = ["<h1>%s</h1>" % T("稔田厂区施工前先装摄像机点位图 · 说明（先装-00）", "Rentian Plant Early-Install Camera Plan · Notes (PRE-00)"),
         "<p class='sub'>%s</p>" % esc(T(
             "%s　%s　出图日期 %s　拍摄用，共 %d 台：%d 台现在装，保证砌墙前全部覆盖；%d 台等所在的隔墙砌好后装，保证每个房间。完整的监控方案暂时放在一边，之前出的《监控点位图》先不要用。",
             "%s · %s · Issued %s · For filming, %d cameras: %d to install now, for full coverage before the partitions are built; %d to install once their partitions are up, so that every room is covered. "
             "The full CCTV scheme is set aside for now; do not use the CCTV Camera Plan issued earlier.") % (OWNER_D, PROJECT_D, DATE, E["n"], E["n_now"], E["n_wall"]))]
    h.append("<h2>%s</h2><table><tr>%s</tr>" % (T("一、各层先装台数和覆盖率", "1. Early cameras and coverage by floor"), "".join("<th>%s</th>" % esc(x) for x in (
        T("楼层", "Floor"), T("E 现在装", "E, now"), T("R 现在装", "R, now"), T("R 砌墙后装", "R, after its wall"), T("S 楼梯间、电房", "S, stairs / elec."),
        T("室外", "Outdoor"), T("合计", "Total"), T("砌墙前看得到", "Seen before the partitions"), T("隔墙砌完后看得到", "Seen after the partitions"),
        T("货架设备进场后", "Once racks / equipment are in")))))
    for r in ES:
        h.append("<tr><td>%s</td><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td><b>%d</b></td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            K(r["key"]), r["e"], r["r_now"] or "", r["r_wall"] or "", r["s"] or "", r["out"] or "", r["n"], pct(r["now"]), pct(r["mid"]), pct(r["later"])))
    h.append("<tr class='tot'><td>%s</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td><b>%d</b></td><td></td><td></td><td></td></tr></table>" % (
        T("合计", "Total"), sum(r["e"] for r in ES), sum(r["r_now"] for r in ES), sum(r["r_wall"] for r in ES), sum(r["s"] for r in ES),
        sum(r["out"] for r in ES), E["n"]))
    h.append("<p class='n'>%s</p>" % esc(T(
        "「砌墙前」= 现在：新墙还没砌、设备和货架还没进场，只有外墙、柱、楼梯间和卫生间挡视线，按整层地面算，只算现在装的。"
        "「隔墙砌完后」= 装修期间：隔墙和门都有了，货架、设备还没进场，按要覆盖的地面算。「货架设备进场后」= 完工布局。"
        "楼梯间、电房和室外没有建模，不在这三列里。图上浅蓝是砌墙前看得到、砌墙后被挡住的范围，绿色是砌墙后仍看得到的范围。",
        "\"Before the partitions\" is now: the new walls are not built and no equipment or racks are in; only the outer walls, columns, stairs and toilets block the view. It is a share of the whole floor and counts only the cameras installed now. "
        "\"After the partitions\" is the fit-out period: partitions and doors are in, racks and equipment are not; it is a share of the target area. \"Once racks / equipment are in\" is the finished layout. "
        "Stairwells, electrical rooms and the outdoors are not modelled and are not in these three columns. On the drawings, light blue is what is seen before the partitions but blocked afterwards, and green is what is still seen afterwards.")))
    miss = ["%s %s" % (K(r["key"]), N(x)) for r in ES for x in r["miss"]]
    low = ["%s %s %s%s" % (K(r["key"]), N(nm), pct(v), T("（差 %.1f ㎡）", " (%.1f m² short)") % a) for r in ES for nm, v, a in r["low"]]
    h.append("<p class='n'>%s</p>" % esc(T(
        "房间：围合的房间共 %d 个（不算卫生间、更衣区、茶水间和 6 ㎡ 以下的小间），隔墙砌完后%s"
        % (sum(r["rooms"] for r in ES), "每间都有摄像机看着。" if not miss else "有摄像机看着的 %d 个，没有的：%s。" % (sum(r["rooms_ok"] for r in ES), "、".join(miss))),
        "Rooms: %d enclosed rooms (toilets, gowning areas, the pantry and rooms under 6 m² excluded); after the partitions are built %s"
        % (sum(r["rooms"] for r in ES), "every one has a camera on it. " if not miss else "%d have a camera on them; without one: %s. " % (sum(r["rooms_ok"] for r in ES), ", ".join(miss))))
        + T("每个房间、每层的大厅和通道，隔墙砌完后没看到的地面都不超过 %.1f ㎡。超过 3 ㎡ 的：%s。逐间见点位表「房间核对」页。"
            % (max(r["worst"] for r in ES), "；".join(low) if low else "没有"),
            "In every room and every floor's halls and aisles, the floor not seen after the partitions is at most %.1f m². Over 3 m²: %s. The room-by-room list is on the schedule's \"Room check\" sheet."
            % (max(r["worst"] for r in ES), "; ".join(low) if low else "none"))))
    h.append("<h2>%s</h2><ol>" % T("二、这批点位怎么选的", "2. How these positions were chosen"))
    for item in [
        T("第一优先，砌墙前全部覆盖（E）：现在楼面是敞开的。E 只装在现在就有的面上（外墙内侧、结构柱、楼梯间 / 电梯井 / 卫生间的墙），目标是每层地面看到 %.0f%%，再加一台多看不到 %g ㎡ 就停。"
          "E1–E%d 是 12-14 早上那版的，位置没有变；后面的 E 是为全覆盖补的。" % (NOW_GOAL * 100, NOW_MIN_GAIN_M2, EARLY_MAX),
          "First priority, full coverage before the partitions (E): the floors are open now. E cameras go only on surfaces that exist today (inside of the outer walls, structural columns, stair / lift-shaft / toilet walls); "
          "the aim is %.0f%% of each floor, stopping when one more camera would add less than %g m². E1–E%d are those of the plan issued on the morning of 14 Dec, unmoved; the later E numbers were added for full coverage."
          % (NOW_GOAL * 100, NOW_MIN_GAIN_M2, EARLY_MAX)),
        T("第二优先，隔墙砌完后每个房间、每层也看到 %.0f%%（R）：按隔墙和门都有了、货架设备还没进场的状态算。E 看不全的房间加 R：房间里现成的墙、柱上看得全，就装在上面，现在装；"
          "否则装在这间待砌的隔墙上（图上带方框），这面墙砌好当天装。墙没砌好之前这块地面是敞开的，E 看得到。再加一台多看不到 %g ㎡ 就停。" % (ROOM_GOAL * 100, ROOM_MORE_GAIN_M2),
          "Second priority, %.0f%% of every room and every floor after the partitions are built (R): worked out with partitions and doors in place and no racks or equipment yet. Rooms the E cameras cannot see fully get an R camera: "
          "on an existing wall or column in the room where that sees enough (install now); otherwise on the room's partition still to be built (marked with a square), installed the day that wall is up. "
          "Until then that floor area is open and seen by the E cameras. Adding stops when one more camera would gain less than %g m²." % (ROOM_GOAL * 100, ROOM_MORE_GAIN_M2)),
        T("楼梯间、电房（S）：每间一台，现在装。内部没有建模，位置是示意，现场定。", "Stairwells and electrical rooms (S): one each, installed now. Their interiors are not modelled; positions are indicative and fixed on site."),
        T("不装的：卫生间、更衣区、茶水间（隐私），6 ㎡ 以下的小间。正对卫生间、更衣区门口 8 m 以内的朝向不用。",
          "No cameras in toilets, gowning areas or the pantry (privacy), or in rooms under 6 m². Directions facing a toilet or gowning-area door within 8 m are not used."),
        T("装在现有墙、柱上的离要新砌的隔墙和外墙洞口（卷帘门、新开门洞、连廊门洞）都不少于 %g m，砌墙、开洞时不碍事。安装面：结构柱 %d 台、外墙内侧 %d 台、楼梯间等现有墙 %d 台、待砌隔墙 %d 台、楼梯间和电房里 %d 台、室外 %d 台。"
          % (EARLY_CLEAR_M, mt["柱"], mt["外墙"], mt["核心筒墙"], mt["隔墙"], mt["楼梯间墙"] + mt["电房墙"], mt["外墙（室外）"]),
          "Cameras on existing walls and columns are at least %g m from every partition still to be built and from every outer-wall opening (roller doors, new door openings, bridge openings), so they are not in the way of the masonry. "
          "Mounting: %d on structural columns, %d on the inside of the outer walls, %d on existing stair-core walls, %d on partitions still to be built, %d inside stairwells and electrical rooms, %d outdoors."
          % (EARLY_CLEAR_M, mt["柱"], mt["外墙"], mt["核心筒墙"], mt["隔墙"], mt["楼梯间墙"] + mt["电房墙"], mt["外墙（室外）"])),
        T("货架、设备进场后，货架之间会挡住一部分（每层还看得到多少见上表最后一列），由后面的正式监控补。",
          "Once racks and equipment are in they block part of the view (see the last column above for what is still seen); the permanent system fills that in later."),
        T("室外：两栋西外墙中部各 2 台，背靠背沿墙看南北，拍装卸场地和西立面。",
          "Outdoor: two back to back at the middle of each building's west wall, looking north and south along it, to film the loading yard and the west facade."),
        T("都是 800 万，室内一种型号（2.8 mm）。完工后留作正式监控，不用拆，完整方案到时候围绕它们重排。",
          "All are 8 MP, with one indoor model (2.8 mm). After completion they stay as part of the permanent system, and the full scheme will be re-laid around them."),
    ]:
        h.append("<li>%s</li>" % esc(item))
    h.append("</ol><h2>%s</h2><ol>" % T("三、怎么做", "3. How to run them"))
    for item in early_steps(results):
        h.append("<li>%s</li>" % esc(item))
    h.append("</ol><h2>%s</h2><ul>" % T("四、装之前现场要核对的", "4. To check on site before installing"))
    for item in early_checks():
        h.append("<li>%s</li>" % esc(item))
    h.append("</ul><h2>%s</h2><ul>" % T("五、看得到的范围怎么算的", "5. How the coverage is worked out"))
    for item in [
        T("「看得到」= 这一点在画面上每米不少于 62.5 像素（DORI 标准的「观察」级，看得清人在做什么）：800 万 2.8 mm 约 %.0f m。更远的地方画面里也有，只是人更小。" % rng("A", PPM_AREA),
          "\"Seen\" means at least 62.5 pixels per metre at that point (the DORI \"observe\" level: enough to see what a person is doing): about %.0f m for 8 MP 2.8 mm. Farther areas are still in the picture, only smaller." % rng("A", PPM_AREA)),
        T("按 0.6 m 的网格算；设备占地和不到 0.9 m 宽的夹缝不算要覆盖的地面。视场角按海康 DS-2CD3T86FWDA4-LS 的官方规格书：2.8 mm 102.2°、4 mm 79°。换别的型号要重新核对。",
          "Worked out on a 0.6 m grid; equipment footprints and gaps under 0.9 m wide are not counted as floor to cover. Fields of view are from the official Hikvision data sheet for DS-2CD3T86FWDA4-LS: 2.8 mm 102.2°, 4 mm 79°. Check again if another model is chosen."),
        T("坐标：X 从西墙外皮往东、Y 从南墙外皮往北（m），和平面布置图同一套。",
          "Coordinates: X runs east from the outer face of the west wall and Y north from the outer face of the south wall (m), as on the layout plans."),
    ]:
        h.append("<li>%s</li>" % esc(item))
    h.append("</ul>")
    return "\n".join(h)


def write_xlsx_early(results, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    FONT = T("微软雅黑", "Arial")
    f_n, f_b, f_t = Font(name=FONT, size=10), Font(name=FONT, size=10, bold=True), Font(name=FONT, size=14, bold=True)
    f_s = Font(name=FONT, size=9, color="666666")
    fill_h = PatternFill("solid", fgColor="E8EAED")
    thin = Side(style="thin", color="C8CCD0")
    BD = Border(left=thin, right=thin, top=thin, bottom=thin)
    WRAP = Alignment(wrap_text=True, vertical="top")

    def table(ws, r0, head, rows, widths=None):
        for j, v in enumerate(head, 1):
            c = ws.cell(r0, j, v)
            c.font, c.fill, c.border, c.alignment = f_b, fill_h, BD, WRAP
        for i, row in enumerate(rows, 1):
            for j, v in enumerate(row, 1):
                c = ws.cell(r0 + i, j, v)
                c.font, c.border, c.alignment = f_n, BD, WRAP
        if widths:
            for j, w in enumerate(widths, 1):
                ws.column_dimensions[get_column_letter(j)].width = w
        return r0 + len(rows) + 1

    E = early(results)
    wb = Workbook()
    ws = wb.active
    ws.title = T("先装点位表", "Early cameras")
    ws.cell(1, 1, T("稔田厂区施工前先装摄像机点位表（%s）", "Rentian Plant early-install camera schedule (%s)") % DATE).font = f_t
    ws.cell(2, 1, T("和《稔田厂区施工前先装摄像机点位图_%s》同一次生成，编号带 E 的是室内先装的。坐标 X 从西墙外皮往东、Y 从南墙外皮往北（m）；朝向按方位角（北 = 0°，顺时针）。",
                    "Generated together with \"Rentian CCTV Early-Install Camera Plan_%s\"; numbers with E are the indoor early cameras. X runs east from the outer face of the west wall, "
                    "Y north from the outer face of the south wall (m); direction is a bearing (north = 0°, clockwise).") % TAG).font = f_s
    rows = []
    for k, c in E["cams"]:
        out = c["role"] == "室外"
        core = c["role"] in ("楼梯间", "电房")
        onp = c["mount"] == "隔墙"
        hgt = T("室外 3.5–4.0", "Outdoor 3.5–4.0") if out else T("现场定", "On site") if core else (
            "3.5" if k.endswith("1F") else T("2.8（以后的吊顶底以下）", "2.8 (below the future ceiling)"))
        wall = T("室外", "outdoor") if out else "" if core else T("装在新墙上", "on the new wall") if onp else (
            T("本层没有", "none on this floor") if c.get("wall_d", 99) >= 99 else round(c["wall_d"], 1))
        rows.append([c["id"], T(k[:3], k[:2]), k[3:], c["code"], spec_name(c["code"]), V(c["mount"]), hgt, V(compass(c["theta"])), round(azimuth(c["theta"])),
                     round(c["x"], 2), round(c["y"], 2), wall, "" if out or core or onp else round(c.get("area_now", 0)),
                     "" if out or core else round(c.get("area_mid", c["area"])),
                     N(c["region"]), NJ(c["doors"]),
                     T("现在装；室外", "Install now; outdoor") if out else T("现在装；位置示意，现场定", "Install now; position indicative, fix on site") if core
                     else T("现在装；看砌墙前的敞开楼面", "Install now; open floor before the partitions") if c["role"] == "施工先装"
                     else T("等这面隔墙砌好后装；装在这间房的新墙上", "Install once this partition is built; on the room's new wall") if onp
                     else T("现在装；为隔墙砌完后的房间加的", "Install now; added for the room after the partitions")])
    r = table(ws, 4, T(["编号", "楼栋", "楼层", "机型代码", "像素 / 镜头", "安装面", "建议安装高度 m", "朝向", "方位角 °", "X m", "Y m", "离最近的新砌隔墙 m",
                        "砌墙前看得到 ㎡", "隔墙砌完后看得到 ㎡", "主要看的区域", "看到的出入口", "什么时候装 / 用途"],
                       ["No.", "Bldg", "Floor", "Type", "Resolution / lens", "Mounted on", "Suggested height (m)", "Facing", "Bearing (°)", "X (m)", "Y (m)",
                        "Distance to nearest partition still to be built (m)", "Area seen before the partitions (m²)", "Area seen after the partitions are built (m²)",
                        "Main area viewed", "Entrances in view", "When to install / purpose"]),
              rows, T([10, 7, 6, 8, 14, 12, 16, 7, 8, 7, 7, 12, 10, 12, 26, 30, 34], [10, 6, 6, 6, 14, 20, 18, 7, 9, 7, 7, 20, 11, 16, 36, 40, 44]))
    ws.freeze_panes = "B5"
    ES = early_summary(results)
    r = table(ws, r + 1, T(["楼层", "E 现在装", "R 现在装", "R 砌墙后装", "S 楼梯间、电房", "室外", "合计", "砌墙前看得到", "隔墙砌完后看得到", "货架设备进场后"],
                           ["Floor", "E, now", "R, now", "R, after its wall", "S, stairs / elec.", "Outdoor", "Total", "Seen before the partitions",
                            "Seen after the partitions", "Once racks / equipment are in"]),
              [[K(x["key"]), x["e"], x["r_now"], x["r_wall"], x["s"], x["out"], x["n"], pct(x["now"]), pct(x["mid"]), pct(x["later"])] for x in ES]
              + [[T("合计", "Total"), sum(x["e"] for x in ES), sum(x["r_now"] for x in ES), sum(x["r_wall"] for x in ES), sum(x["s"] for x in ES),
                  sum(x["out"] for x in ES), E["n"], "", "", ""]])
    ws.cell(r + 1, 1, T("怎么做", "How to run them")).font = f_b
    steps = early_steps(results)
    for i, step in enumerate(steps, 1):
        ws.cell(r + 1 + i, 1, "%d. %s" % (i, step)).font = f_n
    r = r + 2 + len(steps)
    ws.cell(r + 1, 1, T("装之前现场要核对的", "To check on site before installing")).font = f_b
    for i, step in enumerate(early_checks(), 1):
        ws.cell(r + 1 + i, 1, "%d. %s" % (i, step)).font = f_n
    w2 = wb.create_sheet(T("房间核对", "Room check"))                # 12-14 Alain：每个房间都要覆盖；用户：保证全覆盖
    w2.cell(1, 1, T("每个房间隔墙砌完后看得到多少", "Coverage room by room after the partitions are built")).font = f_t
    w2.cell(2, 1, T("按装修期间算：隔墙和关着的门挡视线，货架、设备还没进场。面积是这间房里要覆盖的地面（不算设备占的地方和不到 0.9 m 的夹缝）。「看得到它的」只列看到 3 ㎡ 或 15% 以上的。",
                    "Worked out for the fit-out period: partitions and closed doors block the view; racks and equipment are not in yet. The area is the floor to be covered in that room "
                    "(equipment footprints and gaps under 0.9 m excluded). Only cameras seeing at least 3 m² or 15% of the room are listed.")).font = f_s
    rr = []
    for R in results:
        for u in R.get("units", []):
            rr.append([K(R["key"]), N(u["name"]), T("大厅和通道", "Halls and aisles") if u["kind"] == "hall" else T("房间", "Room"), round(u["area"]),
                       T("、", ", ").join(c["id"] for c in u["cams"]) or T("无", "None"), pct(u["mid"]), round(u["miss"], 1), pct(u["cover"]),
                       "" if u["cams"] else T("没有先装的摄像机看得到", "No early camera sees it")])
        for c in R["cams"]:
            if c["pre"] and c["role"] in ("楼梯间", "电房"):
                rr.append([K(R["key"]), N(c["region"]), T("楼梯间 / 电房", "Stairwell / electrical room"), "", c["id"], "", "", "",
                           T("内部没有建模，位置示意", "Interior not modelled; position indicative")])
        for nm, pol in R.get("skipped", []):
            rr.append([K(R["key"]), N(nm), T("房间", "Room"), "", T("不装", "None"), "", "", "",
                       T("隐私：卫生间、更衣区、茶水间不装", "Privacy: no cameras in toilets, gowning areas or the pantry") if pol == "private"
                       else T("6 ㎡ 以下的小间不装", "Rooms under 6 m² get no camera")])
    table(w2, 4, T(["楼层", "房间", "类型", "要覆盖的地面 ㎡", "看得到它的先装摄像机", "隔墙砌完后看得到", "没看到的 ㎡", "货架设备进场后看得到", "说明"],
                   ["Floor", "Room", "Type", "Floor to cover (m²)", "Early cameras that see it", "Seen after the partitions", "Not seen (m²)",
                    "Seen once racks / equipment are in", "Note"]),
          rr, T([10, 26, 14, 14, 40, 16, 12, 18, 30], [10, 36, 22, 16, 44, 18, 14, 22, 44]))
    w2.freeze_panes = "A5"
    tmp = path + ".tmp"
    wb.save(tmp)
    os.replace(tmp, path)


# ============================================================================================ 施工前先装：采购清单
CAM_MODEL = "海康威视 DS-2CD3T86FWDA4-LS"        # 12-14 按海康官方中文规格书核实
CAM_SPEC = ("800 万，1/1.8\" CMOS，最高 3840×2160 @20 帧/秒，F1.6，白光 30 m / 红外 50 m，1 个内置麦克风 + 扬声器，"
            "MicroSD 卡槽（最大 256 GB），PoE 802.3at（最大 15 W）或 DC 12 V，IP66，码率 32 Kbps–16 Mbps")
BOX_M = 305                 # 一箱网线的米数
CABLE_PER_CAM_M = 35        # 每台摄像机的网线估算：临时明敷到本层的交换机，含上下、预留和每层到 2F 的上联线（12-14 改成每层一台交换机；原来到 2F 弱电箱按 55 m）
CAM_POE_W = 15              # 所选摄像机的 PoE 最大功耗
DISK_TB = 8
DISK_MARGIN = 1.25          # 硬盘留 25% 余量


def disk_plan(tb):
    """硬盘怎么配：两台录像机平分，每台 16 个盘位；8 TB 放不下就换 16 TB。返回（单盘 TB，总块数）"""
    for size in (DISK_TB, 16):
        per = int(math.ceil(tb * DISK_MARGIN / 2.0 / size))
        if per <= 16:
            break
    return size, per * 2


def equipment_rows(results):
    """采购清单的行：(类别, 名称, 品牌型号, 关键规格, 数量, 单位, 怎么来, 型号核实情况, 备注)。数量跟着先装的点位算。
    文字都是 T(中文, 英文)，双语版把两种各取一遍再拼。12-14 用户：不考虑匠芯合同 → 全部自购。"""
    E = early(results)
    n_in, n_out, n = E["hall"], E["out"], E["n"]
    by_b = Counter(k[:3] for k, _ in E["cams"])
    E = dict(E, col=sum(1 for _, c in E["cams"] if c["mount"] == "柱"))
    n_b = max(by_b.values()) if by_b else 0
    by_f = Counter(k for k, _ in E["cams"])                    # 每层的台数（室外的算在 1F）
    sw_f = OrderedDict((k, int(math.ceil(v / 24.0))) for k, v in sorted(by_f.items()))       # 临时阶段每层一台 24 口 PoE 交换机，一台最多带 24 台
    n_sw, n_fmax = sum(sw_f.values()), max(list(by_f.values()) or [0])
    ups_w = int(math.ceil((n_fmax * CAM_POE_W + 40 + 150) / 50.0) * 50)                      # 一层：摄像机的 PoE + 交换机自身，2F 再加录像机
    ups_kva = 1 if ups_w <= 700 else 2
    need_tb = E["tb"]
    disk_tb, disks = disk_plan(need_tb)
    boxes = int(math.ceil(n * CABLE_PER_CAM_M * 1.1 / BOX_M))
    OWN = T("自购", "Buy")
    OPT = T("自购（可选）", "Buy (optional)")
    OK, PART, NO = T("已核实", "Verified"), T("部分核实", "Partly verified"), T("未核实", "Not verified")
    NA, SPEC_ONLY = T("不涉及型号", "No model involved"), T("按规格买，不指定型号", "Buy to the specification; no model named")
    CAM, C_CAM = T("摄像机", "Cameras"), T("海康威视 DS-2CD3T86FWDA4-LS", "Hikvision DS-2CD3T86FWDA4-LS")
    TMP = T("临时安装", "Temporary install")
    REC, NET, V360, SCAN, SITE = T("录像", "Recording"), T("网络供电", "Network & power"), T("360 拍摄", "360 capture"), T("扫描和备份", "Scanning & backup"), T("现场", "Site")
    spec = T(CAM_SPEC, "8 MP, 1/1.8\" CMOS, up to 3840×2160 @20 fps, F1.6, white light 30 m / IR 50 m, 1 built-in microphone + speaker, "
                       "MicroSD slot (up to 256 GB), PoE 802.3at (max 15 W) or 12 V DC, IP66, bitrate 32 Kbps–16 Mbps")
    U = lambda zh, en: T(zh, en)
    if disk_tb == DISK_TB:
        disk_model = T("西部数据 紫盘 WD85PURZ（8 TB）", "Western Digital WD Purple WD85PURZ (8 TB)")
        disk_spec = T("8 TB，CMR，5640 转，256 MB 缓存，3 年质保", "8 TB, CMR, 5640 rpm, 256 MB cache, 3-year warranty")
        disk_chk = OK + T("：西部数据官网", ": Western Digital website")
    else:                                                      # 8 TB 的放不下（两台录像机共 32 个盘位）
        disk_model = T("监控级 %d TB 硬盘（如西部数据紫盘 Pro 系列）" % disk_tb, "Surveillance-grade %d TB disk (e.g. the WD Purple Pro series)" % disk_tb)
        disk_spec = T("%d TB，CMR，监控级。8 TB 的要 %d 块，两台录像机共 32 个盘位放不下" % (disk_tb, int(math.ceil(need_tb * DISK_MARGIN / 2.0 / DISK_TB)) * 2),
                      "%d TB, CMR, surveillance grade. 8 TB disks would need %d, more than the 32 bays of the two recorders" % (disk_tb, int(math.ceil(need_tb * DISK_MARGIN / 2.0 / DISK_TB)) * 2))
        disk_chk = NO + T("：具体型号问经销商；录像机单盘能不能到 %d TB 也要确认（同系列 32 路机型是 16 TB）" % disk_tb,
                          ": ask the dealer for the exact model, and confirm the recorder accepts %d TB disks (the 32-channel model of the series takes 16 TB)" % disk_tb)
    bw = n_b * EARLY_MBPS
    bw_warn = T("。超过了同系列 32 路机型的 320 Mbps：下单前一定要确认这台的接入带宽；不够就把码率降到 %d Mbps，或每栋再加一台录像机" % int(320 // max(n_b, 1)),
                ". This is above the 320 Mbps of the series' 32-channel model: confirm this recorder's incoming bandwidth before ordering; if it is not enough, lower the bitrate to %d Mbps or add a recorder per building"
                % int(320 // max(n_b, 1))) if bw > 320 else ""
    return [
        (CAM, T("室内摄像机（2.8 mm）", "Indoor camera (2.8 mm)"), C_CAM + "(2.8mm)", spec + T("；水平视场角 102.2°", "; horizontal field of view 102.2°"), n_in, U("台", "pcs"), OWN,
         OK + T("：海康官方中文规格书", ": official Hikvision data sheet (Chinese)"), T("订货型号要带镜头焦距", "The ordering model must include the lens focal length")),
        (CAM, T("室外摄像机（4 mm）", "Outdoor camera (4 mm)"), C_CAM + "(4mm)", T("同上；水平视场角 79°", "As above; horizontal field of view 79°"), n_out, U("台", "pcs"), OWN,
         OK + T("：海康官方中文规格书", ": official Hikvision data sheet (Chinese)"), T("和室内同一型号，只是镜头不同", "Same model as indoors, different lens")),
        (CAM, T("备用机", "Spare cameras"), C_CAM + "(2.8mm)", T("同室内机", "Same as the indoor camera"), 2, U("台", "pcs"), OPT, OK,
         T("施工期容易碰坏，建议备 2 台；不要可以删", "Cameras get knocked during construction, so two spares are suggested; delete if not wanted")),
        (CAM, T("存储卡", "Memory cards"), T("监控专用 microSD 256 GB（如海康 HS-TF-P1(STD)/256G 或同级高耐久卡）", "Surveillance-grade microSD 256 GB (e.g. Hikvision HS-TF-P1(STD)/256G or an equivalent high-endurance card)"),
         T("摄像机最大支持 256 GB；按 8 Mbps 每天录 12 小时约能存 6 天", "The camera takes up to 256 GB; at 8 Mbps and 12 hours a day that holds about 6 days"), E["n_now"], U("张", "pcs"), OWN,
         PART + T("：型号存在，有经销商标注已停售，买前问清", ": the model exists, but one dealer lists it as discontinued; check before buying"),
         T("按现在装的 %d 台配：网线和录像机接好之前先录在卡里，到货当天就能开拍；接好以后卡留在机器里当备份" % E["n_now"],
           "One for each of the %d cameras installed now: until the cable and recorder are connected the camera records to its card, so filming can start the day it arrives; afterwards the card stays in as a backup" % E["n_now"])),
        (CAM, T("壁装支架 / 接线盒", "Wall bracket / junction box"), T("按现场选，规格书推荐配件有 DS-1292ZJ-K（金属壁装支架）等", "Choose on site; the data sheet's recommended accessories include DS-1292ZJ-K (metal wall bracket)"),
         T("摄像机自带万向支架，可直接装在墙面、柱面", "The camera has its own adjustable bracket and can be fixed straight to a wall or column"), n, U("套", "sets"), T("自购（按需）", "Buy (as needed)"),
         PART + T("：配件型号取自规格书，哪种合适问经销商", ": accessory model taken from the data sheet; ask the dealer which one suits"),
         T("室外 4 台另配防水接线盒", "The four outdoor cameras also need waterproof junction boxes")),
        (TMP, T("12 V 电源适配器", "12 V DC power adapter"), T("DC 12 V 2 A，带 5.5×2.1 mm 插头", "12 V DC, 2 A, 5.5×2.1 mm plug"),
         T("摄像机支持 DC 12 V 供电（最大 15 W），出厂不带适配器", "The camera accepts 12 V DC (max 15 W); no adapter is supplied with it"), E["n_now"], U("个", "pcs"), OPT, SPEC_ONLY,
         T("过渡用：到货当天网线来不及拉的，先用它接临时电开拍。网线当天能拉好就不用买", "Stop-gap: powers a camera from site power when its cable cannot be run the day it arrives. Not needed if the cables go in the same day")),
        (TMP, T("柱用抱箍 / 不锈钢扎带", "Column clamps / stainless-steel straps"), T("不锈钢抱箍或扎带，配摄像机抱柱支架", "Stainless clamps or straps with a pole-mount bracket for the camera"),
         T("把摄像机绑在结构柱上，不打孔", "Straps the camera to a structural column without drilling"), E["col"], U("套", "sets"), OWN, SPEC_ONLY,
         T("先装的点位里有 %d 台在柱上。柱子要批灰刷漆时松开挪一下" % E["col"], "%d of the early cameras are on columns. Loosen and shift them when the column is plastered or painted" % E["col"])),
        (TMP, T("吊杆支架", "Drop-rod (pendant) bracket"), T("可调长度吊杆 + 摄像机转接座，杆长按层高现场定", "Adjustable drop rod with a camera adapter plate; rod length to suit the storey height on site"),
         T("房间里没有现成墙、柱的机位（点位图上带方框），从顶板吊下来", "For positions in rooms with no existing wall or column (marked with a square on the plan): hung from the slab"),
         E["hang"], U("套", "sets"), OWN, T("未核实", "Not verified") + T("：要和所选筒机的底座配得上，型号问经销商", ": must fit the base of the chosen bullet camera; ask the dealer for the model"),
         T("也可以等这间的隔墙砌好后直接装到墙上，那就不用吊杆", "Alternatively fix the camera to the wall once that room's partition is built; then no rod is needed")),
        (TMP, T("落地灯架 + 沙袋", "Floor light stand + sandbag"), T("钢制灯架，升到 2.8 m 以上，带 1/4 英寸螺口；每个配 1 个沙袋", "Steel light stand rising to 2.8 m or more with a 1/4-inch stud; one sandbag each"),
         T("墙和柱都不方便固定的位置临时立一台", "A temporary position where neither wall nor column can be used"), 6, U("套", "sets"), T("自购（按需）", "Buy (as needed)"), SPEC_ONLY,
         T("数量是估的，按每层 1 个。Alain 12-14 在群里要求可用落地支架、不要挡装修", "Quantity is an estimate, one per floor. Alain asked on 14 Dec for floor stands that keep out of the fit-out crews' way")),
        (TMP, T("电源线盘 / 排插", "Extension reels / power strips"), T("30 m 线盘，带漏电保护", "30 m reel with residual-current protection"),
         T("从临时配电箱把电引到每层的交换机和 UPS", "Brings site power to each floor's switch and UPS"), len(sw_f), U("个", "pcs"), OWN, SPEC_ONLY,
         T("每层 1 个。摄像机走网线供电，不用单独拉电；线沿墙脚或柱子走，别横在通道上", "One per floor. The cameras are powered over the network cable and need no supply of their own; run the lead along walls and columns, not across walkways")),
        (REC, T("录像机 NVR", "Network video recorder (NVR)"), T("海康威视 DS-8864N-R16/4K", "Hikvision DS-8864N-R16/4K"), T("64 路，16 个盘位", "64 channels, 16 disk bays"), 2, U("台", "pcs"), OWN,
         PART + T("：型号存在，但官方规格书没查到；同系列 32 路机型接入带宽 320 Mbps、单盘最大 16 TB。下单前向经销商要规格书，确认接入带宽和单盘上限",
                  ": the model exists but no official data sheet was found; the 32-channel model of the same series has 320 Mbps incoming bandwidth and takes disks up to 16 TB. "
                  "Ask the dealer for the data sheet before ordering and confirm the incoming bandwidth and the maximum disk size"),
         T("两栋各 1 台，放 2F，本栋三层的交换机各一根网线连过来，各录本栋的 %d 台，这样先不用等楼间光纤。每栋约 %d Mbps" % (n_b, n_b * EARLY_MBPS),
           "One per building, on 2F, with one cable from each of the building's three floor switches; each records that building's %d cameras, so no fibre between the buildings is needed yet. About %d Mbps per building"
           % (n_b, n_b * EARLY_MBPS)) + bw_warn),
        (REC, T("监控硬盘", "Surveillance hard disks"), disk_model, disk_spec, disks, U("块", "pcs"), OWN, disk_chk,
         T("按 %d 台、每台 %.0f Mbps、每天录 %d 小时、%d 天估要约 %.0f TB，留 %d%% 余量；两台录像机各 %d 块。以后并入正式系统继续用"
           % (n, EARLY_MBPS, EARLY_HOURS, EARLY_DAYS, need_tb, round((DISK_MARGIN - 1) * 100), disks // 2),
           "About %.0f TB for %d cameras at %.0f Mbps, %d hours a day over %d days, plus %d%% margin; %d disks per recorder. They carry on into the permanent system"
           % (need_tb, n, EARLY_MBPS, EARLY_HOURS, EARLY_DAYS, round((DISK_MARGIN - 1) * 100), disks // 2))),
        (REC, T("显示器", "Monitor"), T("任意 HDMI 显示器", "Any HDMI monitor"), T("调试和回看用", "For set-up and playback"), 1, U("台", "pc"), OWN, NA, ""),
        (NET, T("PoE 交换机", "PoE switch"), T("24 口千兆 PoE+，参考海康威视 DS-3E1526P-EI", "24-port gigabit PoE+; reference: Hikvision DS-3E1526P-EI"),
         T("24 个千兆 PoE 口（802.3at，单口 30 W），PoE 总功率 370 W，1 个千兆电口 + 1 个千兆光口", "24 gigabit PoE ports (802.3at, 30 W per port), 370 W PoE budget, 1 gigabit RJ45 + 1 gigabit fibre port"),
         n_sw, U("台", "pcs"), OWN,
         PART + T("：海康官方规格书（海外版，2026-01）；国内渠道有没有货要问经销商。DS-3E1526P-E 已停产，不要买",
                  ": official Hikvision data sheet (overseas edition, Jan 2026); ask the dealer whether it is sold in China. DS-3E1526P-E is discontinued; do not buy it"),
         T("每层 1 台，临时放在本层楼梯间门口附近，带本层的摄像机（最多的一层 %d 台）；上联口用一根网线连到本栋 2F 的录像机。摄像机要 802.3at；每台交换机最多带 24 台（24 × %d W = %d W，在 370 W 以内）"
           % (n_fmax, CAM_POE_W, 24 * CAM_POE_W),
           "One per floor, placed temporarily near that floor's stair door and feeding that floor's cameras (%d on the busiest floor); its uplink port runs on one cable to the recorder on the building's 2F. "
           "The cameras need 802.3at; each switch carries at most 24 cameras (24 × %d W = %d W, within the 370 W budget)" % (n_fmax, CAM_POE_W, 24 * CAM_POE_W))),
        (NET, T("六类网线", "Cat 6 cable"), T("六类非屏蔽，23 AWG 纯铜，低烟无卤", "Cat 6 UTP, 23 AWG solid copper, LSZH"), T("每台按 %d m 估" % CABLE_PER_CAM_M, "Estimated at %d m per camera" % CABLE_PER_CAM_M),
         boxes, T("箱（%d m）" % BOX_M, "boxes (%d m)" % BOX_M), OWN, SPEC_ONLY,
         T("临时明敷：沿柱子、墙和梁用扎带固定，接到本层的交换机，不要横在地面和通道上。长度是估算（含每层到 2F 的上联线），以现场实测为准；单根不超过 90 m。正式弱电布线时再改进线管",
           "Temporary surface run: tied along columns, walls and beams to the floor's switch, never across the floor or walkways. Lengths are estimates (including each floor's uplink to 2F), to be measured on site; no single run over 90 m. "
           "Move into conduit when the permanent ELV cabling is done")),
        (NET, T("水晶头、扎带、线卡", "RJ45 plugs, cable ties and clips"), T("六类水晶头；尼龙扎带、钢钉线卡", "Cat 6 RJ45 plugs; nylon ties and nail-in clips"),
         T("临时明敷网线用", "For the temporary cable runs"), int(math.ceil(n * 2 * 1.3 / 100.0) * 100), U("个（水晶头）", "plugs"), OWN, SPEC_ONLY,
         T("水晶头每根线两头各 1 个，多备三成；扎带、线卡按现场用量买", "Two plugs per cable plus 30% spare; buy ties and clips to suit the site")),
        (NET, T("楼层弱电箱", "Floor ELV cabinet"), T("12U 挂墙机柜 600×450，带锁、PDU、风扇", "12U wall-mounted cabinet 600×450 with lock, PDU and fan"),
         T("放 2F 的交换机和录像机，防尘防盗", "Houses the 2F switch and the recorder; dust and theft protection"), 2, U("只", "pcs"), OWN, SPEC_ONLY,
         T("就是以后 2F 的楼层弱电箱，先装", "These are the future 2F floor cabinets, installed early")),
        (NET, T("小机柜", "Small cabinet"), T("6U 挂墙或落地小机柜，带锁、风扇", "6U wall-mounted or floor-standing cabinet with lock and fan"),
         T("1F、3F 放本层的交换机，防尘防盗", "Houses the switch on 1F and 3F; dust and theft protection"), max(0, len(sw_f) - 2), U("只", "pcs"), OWN, SPEC_ONLY,
         T("临时放在楼梯间门口附近，不挡施工", "Placed temporarily near the stair door, out of the way of the works")),
        (NET, "UPS", T("在线式 %d kVA" % ups_kva, "Online UPS, %d kVA" % ups_kva),
         T("每层 1 台，带本层的交换机（含给摄像机供的电），2F 的同时带录像机；最大的一层约 %d W" % ups_w,
           "One per floor for that floor's switch (including the power fed to the cameras); the 2F unit also carries the recorder; about %d W on the busiest floor" % ups_w),
         len(sw_f), U("台", "pcs"), OWN, SPEC_ONLY,
         T("工地临时电不稳，断电会丢录像", "Site power is unreliable; an outage loses recordings")),
        (NET, T("网络防雷器", "Network surge protector"), T("RJ45 千兆 PoE 型", "RJ45, gigabit, PoE type"), T("室外摄像机用", "For the outdoor cameras"), n_out, U("个", "pcs"), OWN, SPEC_ONLY, ""),
        (NET, T("室外防水接线盒", "Outdoor waterproof junction box"), T("IP66 以上", "IP66 or better"), T("室外摄像机接线用", "For the outdoor camera connections"), n_out, U("个", "pcs"), OWN, SPEC_ONLY, ""),
        (V360, T("全景相机", "360 camera"), T("影石 Insta360 X6", "Insta360 X6"), T("8K 全景，双 1/1.1 英寸传感器", "8K 360 video, dual 1/1.1-inch sensors"), 2, U("台", "pcs"), OWN,
         PART + T("：2026-08-12 发布，美国起售价 699.99 美元；国行价没查到", ": launched 12 Aug 2026 from US$699.99; no China price found"),
         T("做 VR 素材用：每天早晚各一次，按同一条路线把每层和楼梯间走拍一遍（Alain 12-14 的要求）。1 台用、1 台备，也可以两栋同时拍。到货后先试拍，把参数定下来不再改（Mike 的要求）",
           "For VR footage: twice a day, morning and evening, walk the same route through every floor and the stairs (Alain's request of 14 Dec). One in use and one spare, or one per building at the same time. "
           "Test on arrival, then lock the settings (Mike's request)")),
        (V360, T("隐形自拍杆 / 独脚架", "Invisible selfie stick / monopod"), T("和 X6 配套的官方配件", "Official accessory for the X6"), T("走拍时举到 1.6 m 眼高", "Holds the camera at 1.6 m eye height on the walk"),
         2, U("根", "pcs"), OWN, NA, ""),
        (V360, T("备用电池、存储卡", "Spare batteries and memory cards"), T("X6 原装电池；microSD 512 GB（V30 以上）", "Original X6 battery; microSD 512 GB (V30 or better)"),
         T("一次走完六层和楼梯间；每天两次", "Enough to walk all six floors and the stairs in one go, twice a day"), 4, U("套", "sets"), OWN, NO + T("：X6 支持的最大卡容量买前看官网", ": check the X6's maximum card size on the official site before buying"), ""),
        (V360, T("全景声录音机", "Ambisonic (360) audio recorder"), T("Zoom H3-VR，配防风罩和 microSD 卡", "Zoom H3-VR with windscreen and microSD card"),
         T("四个麦克风头，录一阶 Ambisonics 全景声", "Four capsules, records first-order Ambisonics"), 1, U("台", "pc"), OWN,
         NO + T("：产品存在，国内现在有没有货、多少钱没查", ": the product exists; current availability and price in China were not checked"),
         T("Alain 12-14 要求要 360 度声音。走拍时和相机固定在同一根杆上，开拍先拍一下手方便对齐。X6 机身自带的录音能不能出全景声没有核实，所以单列这台",
           "Alain asked on 14 Dec for 360-degree sound. Fix it on the same pole as the camera and clap once at the start to sync. "
           "Whether the X6's own audio can deliver spatial sound was not verified, hence this separate recorder")),
        (SCAN, T("开工前空场扫描", "Baseline scan of the empty buildings"), T("买服务，不买设备：激光 / 高斯泼溅扫描，交付 E57 点云和泼溅模型", "A service, not equipment: laser / Gaussian-splat scan, delivering an E57 point cloud and a splat model"),
         T("两栋六层各扫一遍；空楼的状态拆改后补不回来，要尽快", "All six floors of both buildings; the empty state cannot be recaptured once the works start, so do it soon"), 1, U("次", "job"),
         T("外包服务", "Outsourced service"), NA,
         T("取自 Alain 的方案。他估 3 万元一批，价格没核实；吊顶封板前、搬入后可各再扫一次",
           "From Alain's plan. He estimates RMB 30,000 for the lot; price not verified. Further scans before the ceilings close and after move-in are optional")),
        (SCAN, T("素材备份硬盘", "Backup disks for footage"), T("桌面硬盘，每块 16 TB 以上", "Desktop hard disks, 16 TB or more each"),
         T("每天把 360 素材和收回来的存储卡拷两份，其中一块放到别处", "Copy the 360 footage and the collected camera cards to both disks daily; keep one disk off site"), 2, U("块", "pcs"), OWN, SPEC_ONLY,
         T("容量是估的：每天早晚走拍合计约 1 小时，8K 素材按每小时约 100 GB 估，50 天约 5 TB，再加存储卡里的录像。X6 的实际码率没有核实，试拍一天后按实际大小再算",
           "Capacity is an estimate: about one hour of 360 walks a day at roughly 100 GB per hour of 8K footage is about 5 TB over 50 days, plus the camera-card recordings. "
           "The X6's actual bitrate was not verified; recalculate from one day's real footage")),
        (SITE, T("视频监控告知牌", "CCTV notice signs"), T("A3，文字用 Alain 方案里的中英文样稿", "A3, using the bilingual wording in Alain's plan"), T("各入口和每层电梯厅", "Every entrance and each floor's lift lobby"),
         14, U("块", "pcs"), OWN, NA, T("数量是估的", "Quantity is an estimate")),
        (SITE, T("拍摄同意书", "Filming consent form"), T("按 Alain 方案的要点：用途、可撤回、发布渠道、期限、联系人", "Per the points in Alain's plan: purpose, right to withdraw, publication channels, duration, contact"),
         T("工人入场培训时签；不同意不影响用工", "Signed at site induction; refusing has no effect on employment"), 1, T("份（模板）", "template"), T("自己起草", "Draft in-house"), NA,
         T("事后补签很难，从第一天就签。分包工人也要签，请施工方配合", "Consent is hard to obtain afterwards, so collect it from day one. Subcontractor workers sign too; ask the contractor to cooperate")),
        (SITE, T("防尘罩", "Dust covers"), T("透明防尘袋或保鲜膜", "Clear dust bags or cling film"), T("喷涂、打磨时包住摄像机，不挡镜头", "Wrap the cameras during spraying and sanding, leaving the lens clear"),
         n, U("个", "pcs"), OWN, NA, ""),
    ]


def equipment_notes():
    return [
        T("1. 帧率。DS-2CD3T86FWDA4-LS 在任何分辨率下最高都是 20 帧/秒（官方规格书）。做延时记录、看施工过程没有问题；直接剪进宣传片会比 25 帧的素材略卡。"
          "要 25 帧，可以问经销商有没有 DS-2CD3T87G3-LISU：海康海外版规格书写的是 800 万、F1.0、3840×2160 @25 帧（50 Hz）、2.8 / 4 mm、PoE 802.3af。它在国内渠道有没有货、国内型号叫什么，没有查到。",
          "1. Frame rate. DS-2CD3T86FWDA4-LS tops out at 20 fps at every resolution (official data sheet). That is fine for time-lapse and for following the works; cut straight into a promotional film it will look slightly less smooth than 25 fps footage. "
          "For 25 fps, ask the dealer about DS-2CD3T87G3-LISU: the Hikvision overseas data sheet gives 8 MP, F1.0, 3840×2160 @25 fps (50 Hz), 2.8 / 4 mm, PoE 802.3af. Whether it is sold in China, and under what model name, was not found."),
        T("2. 全部自购。清单里的东西都按自己买来列，没有哪一项由装修公司提供。布线、打孔、装摄像机由谁做还没有定：要找一家弱电施工方，把这份清单和点位图给他们报安装费。",
          "2. Everything is bought directly. Nothing on this list is supplied by a fit-out contractor. Who will do the cabling, drilling and mounting is not yet decided: find an ELV installer and give them this list and the camera plan to quote the installation."),
        T("3. 码率。按每台 8 Mbps 算，每栋一台录像机带得动。调到规格书上限 16 Mbps 画质更好，但硬盘要加一倍，而且要先确认录像机的接入带宽（没有查到官方数据）。",
          "3. Bitrate. At 8 Mbps per camera one recorder per building copes. The data sheet maximum of 16 Mbps gives better pictures but doubles the disks, and the recorder's incoming bandwidth must be confirmed first (no official figure was found)."),
        T("4. 360 相机是单独的一件事：它不接这套系统，人拿着按固定路线走拍，素材用来做 VR。固定安装的鱼眼摄像机不需要。",
          "4. The 360 camera is separate: it is not connected to this system. Someone carries it along a fixed route and the footage is used for VR. Fixed fisheye cameras are not needed."),
        T("5. 型号核实的范围：摄像机看的是海康官方中文规格书；硬盘看的是西部数据官网；交换机看的是海康官方规格书（海外版）；录像机、存储卡、360 相机只核实到表里写的程度。价格都没有核实，表里不写单价。",
          "5. What was verified: cameras against the official Hikvision data sheet (Chinese); disks against the Western Digital website; the switch against the official Hikvision data sheet (overseas edition); the recorder, memory cards and 360 camera only as far as the list states. No prices were verified, so the list carries no unit prices."),
        T("6. 数量跟着点位图走：点位再改，这张表要重出。", "6. Quantities follow the camera plan: if the positions change, re-issue this list."),
        T("7. 取自 Alain 方案、不花钱但要做的：① 对时——把录像机设成校时服务器，所有摄像机和走拍用的手机都对它，多机位素材才能对齐，不用买北斗校时服务器；"
          "② 摄像机参数——用 H.265 不用 H.265+、关补光灯、开 50 Hz 防闪烁、固定曝光和白平衡、每分钟抓一张图；"
          "③ 360 走拍——每天早晚各一次，固定路线（含楼梯间）、固定时间、相机举到 1.6 m 眼高、走慢，参数定好后不再改；④ 文件按「楼-层-设备-日期时间-类型」命名。",
          "7. From Alain's plan, free but to be done: (1) time sync: make the recorder the time server and sync every camera and the phone used for the 360 walks to it, so multi-camera footage lines up; no BeiDou time server is needed; "
          "(2) camera settings: H.265 rather than H.265+, supplementary lights off, 50 Hz anti-flicker on, fixed exposure and white balance, one snapshot a minute; "
          "(3) 360 walks: twice a day, morning and evening, on a fixed route (stairs included) at fixed times, camera at 1.6 m eye height, walk slowly, settings locked once chosen; (4) name files as building-floor-device-datetime-type."),
        T("8. Alain 方案里没有加进来的：12 台鱼眼和全景摄像机、标靶和全站仪测量、逐台标定、4D 重建、GPU 工作站、自购扫描仪、北斗校时服务器。拾音器、全景声录音机、头显、租 VR180 设备是可选项，需要时再加。",
          "8. Not taken from Alain's plan: the 12 fisheye and panoramic cameras, coded targets and total-station survey, per-camera calibration, 4D reconstruction, the GPU workstation, buying a scanner, the BeiDou time server. "
          "Pickup microphones, an ambisonic recorder, a headset and renting VR180 gear are optional and can be added when needed."),
        T("9. 临时阶段的做法和先后顺序（12-14 定：现在先保证临时全覆盖）：① 当天——买到 360 相机就开始早晚走拍，不用等别的设备；"
          "② 摄像机到货——每层放一台 PoE 交换机，网线沿柱子、墙和梁明敷到本层各台摄像机，供电和录像都走这根线；每栋一台录像机放 2F，三层的交换机各一根网线连过去。"
          "先装点位图上不带方框的（现在装的那批），柱上用抱箍、墙上打 4 个膨胀螺丝，不方便的位置用落地灯架；"
          "③ 当天网线来不及拉的——先插存储卡、接 12 V 适配器开拍，网线接上后卡留在机器里当备份；④ 隔墙砌好一间，当天装这间带方框的那台；"
          "⑤ 正式弱电布线时把明敷的线改进线管，摄像机不用动。",
          "9. How to run the temporary phase, in order (decided 14 Dec: full temporary coverage first): (1) the same day: start the morning and evening 360 walks as soon as a 360 camera is bought; nothing else is needed; "
          "(2) when the cameras arrive: put one PoE switch on each floor and run the network cables along columns, walls and beams to that floor's cameras, so that power and recording both go over the one cable; "
          "one recorder per building on 2F, with one cable from each floor's switch. Install the cameras shown without a square on the plan (the install-now batch): clamps on columns, four anchors on walls, floor stands where neither works; "
          "(3) where a cable cannot be run that day: insert a memory card and connect a 12 V adapter, and leave the card in as a backup once the cable is on; "
          "(4) as each room's partition is built, install that room's camera (marked with a square) the same day; "
          "(5) when the permanent ELV cabling is done, move the surface cables into conduit; the cameras stay where they are."),
    ]


def write_equipment_xlsx(results, path, bilingual=False):
    """bilingual=True：中英对照，每格上面中文、下面英文。"""
    global EN
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    FONT = "微软雅黑"
    f_n, f_b, f_t = Font(name=FONT, size=10), Font(name=FONT, size=10, bold=True), Font(name=FONT, size=14, bold=True)
    f_s = Font(name=FONT, size=9, color="666666")
    fill_h, fill_w = PatternFill("solid", fgColor="E8EAED"), PatternFill("solid", fgColor="FFF4E5")
    thin = Side(style="thin", color="C8CCD0")
    BD = Border(left=thin, right=thin, top=thin, bottom=thin)
    WRAP = Alignment(wrap_text=True, vertical="top")

    def both(fn):
        """同一段内容按中文、英文各取一遍"""
        global EN
        keep = EN
        try:
            EN = False
            zh = fn()
            EN = True
            en = fn()
        finally:
            EN = keep
        return zh, en

    def J(a, b):
        if not bilingual or a == b or b in ("", None):
            return a
        return "%s\n%s" % (a, b)
    E = early(results)
    rows_zh, rows_en = both(lambda: [r for r in equipment_rows(results) if r[4]])        # 数量是 0 的行（如不用吊杆时）不列
    notes_zh, notes_en = both(equipment_notes)
    wb = Workbook()
    ws = wb.active
    ws.title = "采购清单" if not bilingual else "采购清单 Purchase list"
    ws.cell(1, 1, J("稔田厂区施工前先装设备采购清单（%s）" % DATE, "Rentian Plant early-install equipment purchase list (%s)" % DATE)).font = f_t
    c = ws.cell(2, 1, J("数量按《稔田厂区施工前先装摄像机点位图_%s》：先装 %d 台（室内 %d、室外 %d；其中 %d 台现在装，%d 台等隔墙砌好后装；12-14 定：一次买齐）。黄色 = 型号没有完全核实，下单前按「型号核实情况」一栏确认。没有单价，请按型号询价。"
                        % (TAG, E["n"], E["hall"], E["out"], E["n_now"], E["n_wall"]),
                        "Quantities follow the Early-Install Camera Plan of %s: %d cameras (%d indoor, %d outdoor; %d to install now and %d once their partitions are built; decided on 14 Dec: buy them all in one go). Yellow = model not fully verified; confirm as the \"Model check\" column says before ordering. "
                        "No unit prices: ask for quotes by model." % (TAG, E["n"], E["hall"], E["out"], E["n_now"], E["n_wall"])))
    c.font, c.alignment = f_s, Alignment(wrap_text=False, vertical="top")
    head = list(zip(["序号", "类别", "名称", "品牌型号", "关键规格", "数量", "单位", "怎么来", "型号核实情况", "备注"],
                    ["No.", "Category", "Item", "Brand / model", "Key specification", "Qty", "Unit", "Source", "Model check", "Remarks"]))
    for j, (a, b) in enumerate(head, 1):
        c = ws.cell(4, j, J(a, b))
        c.font, c.fill, c.border, c.alignment = f_b, fill_h, BD, WRAP
    for i, (rz, re_) in enumerate(zip(rows_zh, rows_en), 1):
        warn = not rz[7].startswith(("已核实", "不涉及", "按规格"))
        for j, (a, b) in enumerate(zip((i,) + rz, (i,) + re_), 1):
            c = ws.cell(4 + i, j, J(a, b) if isinstance(a, str) else a)
            c.font, c.border, c.alignment = f_n, BD, WRAP
            if warn:
                c.fill = fill_w
    for j, w in enumerate([6, 12, 22, 38, 50, 7, 11, 16, 50, 54] if bilingual else [6, 10, 20, 34, 46, 7, 10, 12, 44, 50], 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "D5"
    w2 = wb.create_sheet("下单前要定的" if not bilingual else "下单前要定的 Before ordering")
    w2.column_dimensions["A"].width = 150
    w2.cell(1, 1, J("下单前要定的几件事", "To settle before ordering")).font = f_t
    for i, (a, b) in enumerate(zip(notes_zh, notes_en), 3):
        c = w2.cell(i, 1, J(a, b))
        c.font, c.alignment = f_n, WRAP
    tmp = path + ".tmp"
    wb.save(tmp)
    os.replace(tmp, path)


def storage(results):
    out = OrderedDict()
    for bld in ("26栋", "28栋"):
        cams = [c for R in results if R["key"].startswith(bld) for c in R["cams"]]
        n8 = sum(1 for c in cams if c["code"].startswith("A"))
        n2 = len(cams) - n8
        mbps = sum(MBPS[c["code"]] for c in cams)
        tb_day = mbps * 86400 / 8 / 1e6
        out[bld] = dict(n=len(cams), n8=n8, n2=n2, mbps=mbps, tb_day=tb_day, tb_need=tb_day * RETAIN_DAYS,
                        days_now=CONTRACT["hdd"] // CONTRACT["nvr"] * CONTRACT["hdd_tb"] / tb_day if tb_day else 0)
    return out


def summary(results):
    rows = []
    for R in results:
        cs = R["cams"]
        role = Counter(c["role"] for c in cs)
        rows.append(dict(key=R["key"], cnt=Counter(c["code"] for c in cs), n=len(cs), pre=sum(1 for c in cs if c["pre"]),
                         door=role["出入口"], core=role["楼梯间"] + role["电房"], office=role["办公类"], out=role["室外"], cover=R["cover"],
                         miss_doors=[d["name"] for d in R["doors"] if d["cam"] < 0]))
    return rows


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def early(results):
    """施工期先装的那批：台数，和按拍摄参数估的硬盘"""
    cs = [(R["key"], c) for R in results for c in R["cams"] if c["pre"]]
    gb_day = len(cs) * EARLY_MBPS * 3600 * EARLY_HOURS / 8 / 1000
    tb = gb_day * EARLY_DAYS / 1000
    return dict(cams=cs, n=len(cs), hall=sum(1 for _, c in cs if c["role"] != "室外"), out=sum(1 for _, c in cs if c["role"] == "室外"),
                hang=sum(1 for _, c in cs if c.get("mount") == "顶板"), room=sum(1 for _, c in cs if c["role"] == "房间先装"),
                n_wall=sum(1 for _, c in cs if c.get("mount") == "隔墙"), n_now=sum(1 for _, c in cs if c.get("mount") != "隔墙"),
                n_s=sum(1 for _, c in cs if c["role"] in ("楼梯间", "电房")),
                gb_day=gb_day, tb=tb, disks=disk_plan(tb)[1], disk_tb=disk_plan(tb)[0])       # 和采购清单同一个算法：留余量，两台录像机平分


def early_steps(results):
    """先装怎么做（首页和点位表共用）"""
    E = early(results)
    return [
        T("先装 %d 台，分两步。现在装 %d 台：室内 %d 台（装在现有的墙、柱上和楼梯间、电房里）加两栋西外墙共 %d 台，保证砌墙前全部覆盖。等隔墙砌好后装 %d 台：装在各自房间的新墙上，哪面墙砌好就装哪台。逐台见%s的「什么时候装」栏。"
          % (E["n"], E["n_now"], E["n_now"] - E["out"], E["out"], E["n_wall"], "《先装摄像机点位表》" if EARLY_ONLY else "点位表「施工期先装」页"),
          "Install %d cameras in two steps. Now, %d: %d indoors (on existing walls and columns and in the stairwells and electrical rooms) plus the %d on the two buildings' west walls, for full coverage before the partitions are built. "
          "Once their partitions are up, %d more: each on its own room's new wall, installed as soon as that wall is built. See the \"When to install\" column %s." % (
              E["n"], E["n_now"], E["n_now"] - E["out"], E["out"], E["n_wall"],
              "of the Early-Install Camera Schedule" if EARLY_ONLY else "on the schedule's \"Install early\" sheet")),
        T("墙还没砌、布局还可能改：现在装的都在现有的墙、柱上，离要新砌的隔墙和外墙洞口都不少于 %.0f m（逐台距离见点位表）。R 是按现在的布局图定的，哪间房的隔墙改了，那间的 R 要跟着改；装在隔墙上的等墙砌好后按实际的墙定位置。隔墙砌完后视野会变，逐台重新对一次角度；布局有改动就重新出图核对，已装的位置尽量不动。"
          % EARLY_CLEAR_M,
          "The partitions are not built yet and the layout may still change: everything installed now is on existing walls and columns, at least %.0f m from any partition still to be built and from any opening in the outer walls (each distance is in the schedule). "
          "The R cameras follow the current layout drawing: if a room's partitions move, its R camera moves with them, and those on partitions are positioned on the wall as actually built. "
          "Views will change once the partitions are up, so re-aim each camera then; if the layout changes, re-issue this plan and check them against it, keeping the installed positions where possible."
          % EARLY_CLEAR_M),
        T("设备一次买齐（12-14 定）：摄像机、录像机、硬盘、交换机按采购清单买，每层一台交换机、每栋一台录像机。",
          "Buy the equipment in one go (decided 14 Dec): cameras, recorders, disks and switches as on the purchase list, with one switch per floor and one recorder per building."),
        T("临时先走明线：每层放一台 PoE 交换机，网线沿柱子、墙和梁明敷到本层各台摄像机，供电和录像都走这一根线；每栋的录像机放 2F，三层的交换机各一根网线连过去。线不要横在地面和通道上。正式弱电布线时再把线改进线管，摄像机不用动。",
          "Temporary surface cabling first: put one PoE switch on each floor and run the network cables along columns, walls and beams to that floor's cameras, so that power and recording both go over the one cable; "
          "each building's recorder sits on 2F, with one cable from each floor's switch. Keep the cables off the floor and out of walkways. Move them into conduit when the permanent ELV cabling is done; the cameras stay where they are."),
        T("到货当天网线来不及拉的：先插存储卡、接 12 V 适配器开拍（所选型号带存储卡槽，最大 256 GB）；网线接上后卡留在机器里当备份。",
          "Where a cable cannot be run on the day the cameras arrive: insert a memory card and power the camera from a 12 V adapter (the chosen model has a card slot, up to 256 GB); once the cable is connected, leave the card in as a backup."),
        T("按拍摄设参数，不按安防设：主码流 4K、码率 %.0f Mbps（硬盘和录像机带宽都是按这个数算的，要调高先核对这两样）、编码用 H.265 不用 H.265+、固定曝光和白平衡、关补光灯、开 50 Hz 防闪烁；另外每分钟抓一张图做延时。" % EARLY_MBPS,
          "Set them up for filming, not for security: 4K main stream at %.0f Mbps (the disks and the recorder bandwidth are sized for this figure; check both before raising it), H.265 rather than H.265+, "
          "fixed exposure and white balance, supplementary lights off, 50 Hz anti-flicker on; plus one snapshot a minute for the time-lapse." % EARLY_MBPS),
        T("硬盘：按 %d 台、每台 %.0f Mbps、每天录 %d 小时估，每天约 %.0f GB，%d 天约 %.0f TB，留余量配 %d 块 %d TB（两台录像机平分）。码率调高一倍，容量也要加一倍。"
          % (E["n"], EARLY_MBPS, EARLY_HOURS, E["gb_day"], EARLY_DAYS, E["tb"], E["disks"], E["disk_tb"]),
          "Disks: at %d cameras, %.0f Mbps each and %d hours a day, that is about %.0f GB a day and about %.0f TB over %d days: with a margin, fit %d × %d TB disks (split between the two recorders). "
          "Doubling the bitrate doubles the storage." % (E["n"], EARLY_MBPS, EARLY_HOURS, E["gb_day"], E["tb"], EARLY_DAYS, E["disks"], E["disk_tb"])),
        T("防护：喷天花、刷墙面漆、打磨的那几天，把摄像机包起来或临时摘下，请施工方写进当天的工作单；这几天会缺画面。",
          "Protection: on the days of ceiling spraying, wall painting and sanding, wrap the cameras or take them down temporarily, and have the contractor put this on that day's work sheet. "
          "There will be no footage for those days."),
    ]


def cover_html(results, notes_by_floor):
    SM = summary(results)
    ST = storage(results)
    tot = Counter()
    for r in SM:
        tot.update(r["cnt"])
    n_all = sum(tot.values())
    n8 = sum(v for k, v in tot.items() if k.startswith("A"))
    n2 = n_all - n8
    S_ = lambda k: sum(r[k] for r in SM)
    npre = S_("pre")
    h = ["<h1>%s</h1>" % T("稔田厂区监控点位图 · 说明及点位汇总（%s-00）" % PFX, "Rentian Plant CCTV Camera Plan · Notes and Summary (CCTV-00)"),
         "<p class='sub'>%s</p>" % esc(T(
             "%s　%s　出图日期 %s　阶段：点位方案（尽量覆盖全面版；给匠芯改弱电清单用，安装前由弱电深化）",
             "%s · %s · Issued %s · Stage: camera scheme (maximum-coverage version; the basis for revising the fit-out contractor Jiangxin's ELV list, "
             "to be detailed by the ELV installer before installation)") % (OWNER_D, PROJECT_D, DATE))]
    heads = [T("合计", "Total"), T("出入口", "Entrances"), T("楼梯间、电房", "Stairwells, electrical rooms"), T("办公类房间", "Office-type rooms"),
             T("室外", "Outdoor"), T("施工期先装", "Install early"), T("覆盖率", "Coverage")]
    h.append("<h2>%s</h2><table><tr><th>%s</th>%s%s</tr>" % (
        T("一、各层台数", "1. Cameras by floor"), T("楼层", "Floor"), "".join("<th>%s<br/>%s</th>" % (k, esc(spec_name(k))) for k in SPEC),
        "".join("<th>%s</th>" % esc(x) for x in heads)))
    for r in SM:
        h.append("<tr><td>%s</td>%s<td><b>%d</b></td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%s</td></tr>" % (
            K(r["key"]), "".join("<td>%s</td>" % (r["cnt"].get(k) or "") for k in SPEC), r["n"], r["door"], r["core"], r["office"], r["out"], r["pre"],
            pct(r["cover"])))
    h.append("<tr class='tot'><td>%s</td>%s<td><b>%d</b></td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td></td></tr></table>" % (
        T("合计", "Total"), "".join("<td>%s</td>" % (tot.get(k) or "") for k in SPEC), n_all, S_("door"), S_("core"), S_("office"), S_("out"), npre))
    h.append("<p class='n'>%s</p>" % esc(T(
        "「出入口」到「室外」是合计里的分项，其余是大厅全景、仓库和补点；室外 %d 台算在各自 1F。覆盖率只算要覆盖的地面：不含卫生间、更衣、茶水间、6 ㎡ 以下小间，注塑机、3 ㎡ 以上设备、货架占的地，和不到 0.9 m 宽的夹缝；楼梯间、电房、室外没有建模，不在覆盖率里。",
        "\"Entrances\" to \"Outdoor\" are subsets of the total; the rest are hall-overview, store and fill-in cameras. The %d outdoor cameras are counted under each building's 1F. "
        "Coverage counts target floor area only. It excludes toilets, gowning areas, the pantry and rooms under 6 m²; the footprints of molding machines, equipment over 3 m² and racks; "
        "and gaps narrower than 0.9 m. Stairwells, electrical rooms and outdoor areas are not modelled and are not in the coverage figure.") % S_("out")))

    d_cam = (n8 * PRICE_8MP + n2 * CONTRACT["cam_price"]) - CONTRACT["cams"] * CONTRACT["cam_price"]
    n26, n28 = ST["26栋"]["n"], ST["28栋"]["n"]
    cap = CONTRACT["nvr"] * CONTRACT["nvr_ch"]
    cam_model = T(CONTRACT["cam_model"], "Hikvision DS-IPC-B12HV3-LA (2 MP)")
    nvr_model = T(CONTRACT["nvr_model"], "Hikvision DS-8864N-R16/4K")
    if max(n26, n28) <= CONTRACT["nvr_ch"]:
        rec = T("每栋 1 台够用", "One recorder per building is enough")
    elif n_all <= cap:
        big = "26栋" if n26 > n28 else "28栋"
        over = max(n26, n28) - CONTRACT["nvr_ch"]
        rec = T("两台共 %d 路够用，但%s超过 %d 路，多出的 %d 路要接到另一台（两台放同一机房、接同一网络）" % (cap, big, CONTRACT["nvr_ch"], over),
                "The two recorders' %d channels are enough, but Bldg %s exceeds %d, so %d cameras go on the other recorder (both recorders in the same room, on the same network)"
                % (cap, big[:2], CONTRACT["nvr_ch"], over))
    else:
        rec = T("合计 %d 路，超过两台共 %d 路，要加 1 台录像机（或换成 128 路机型）" % (n_all, cap),
                "%d channels in total exceeds the two recorders' %d: add a recorder (or use 128-channel units)" % (n_all, cap))
    tb_day = sum(v["tb_day"] for v in ST.values())
    tb_need = tb_day * RETAIN_DAYS
    tb_now = CONTRACT["hdd"] * CONTRACT["hdd_tb"]
    h.append("<h2>%s</h2><table><tr>%s</tr>" % (
        T("二、和匠芯弱电报价对比", "2. Compared with Jiangxin's ELV quote"),
        "".join("<th>%s</th>" % x for x in (T("项目", "Item"), T("匠芯 11-26 预算书", "Jiangxin quote, 26 Nov"), T("本点位图", "This plan"), T("说明", "Notes")))))
    h.append(T(
        "<tr><td>摄像机</td><td>%d 台 %s，%d 元/台</td><td>%d 台：800 万 %d 台、200 万 %d 台</td><td>比报价多 %d 台。800 万型号待定；参考 DS-2CD3T86FWDA4-LS 约 %d 元/台（价格取自 Alain 那份 PDF，未核实），按此估摄像机差价约 %s 元，不含多出点位的布线和安装</td></tr>",
        "<tr><td>Cameras</td><td>%d × %s at ¥%d each</td><td>%d: %d × 8 MP, %d × 2 MP</td><td>%d more than quoted. The 8 MP model is still to be chosen; the reference is DS-2CD3T86FWDA4-LS at about ¥%d each (price taken from Alain's PDF, not verified). On that basis the camera cost difference is about RMB %s, excluding cabling and installation for the extra points</td></tr>")
        % (CONTRACT["cams"], esc(cam_model), CONTRACT["cam_price"], n_all, n8, n2, n_all - CONTRACT["cams"], PRICE_8MP, format(d_cam, "+,d")))
    h.append(T(
        "<tr><td>录像机</td><td>%d 台 %d 路 %s</td><td>26栋 %d 路、28栋 %d 路，合计 %d 路</td><td>%s；接入带宽按录像机规格书核对（26栋 %.0f Mbps、28栋 %.0f Mbps）</td></tr>",
        "<tr><td>Recorders</td><td>%d × %d-channel %s</td><td>Bldg 26: %d, Bldg 28: %d, total %d channels</td><td>%s. Check the incoming bandwidth against the recorder data sheet (Bldg 26 %.0f Mbps, Bldg 28 %.0f Mbps)</td></tr>")
        % (CONTRACT["nvr"], CONTRACT["nvr_ch"], esc(nvr_model), n26, n28, n_all, rec, ST["26栋"]["mbps"], ST["28栋"]["mbps"]))
    if EN:
        h.append("<tr><td>Hard disks</td><td>%d × %d TB = %d TB</td><td>About %.0f TB for %d days</td><td>The quoted %d TB holds about %.0f days. %d days needs about %.0f TB (for example %d × 8 TB, split between the two recorders). Check the maximum disk size against the recorder data sheet</td></tr>"
                 % (CONTRACT["hdd"], CONTRACT["hdd_tb"], tb_now, tb_need, RETAIN_DAYS, tb_now, tb_now / tb_day, RETAIN_DAYS, tb_need, math.ceil(tb_need / 8.0)))
    else:
        h.append("<tr><td>硬盘</td><td>%d 块 × %d TB = %d TB</td><td>存 %d 天共要约 %.0f TB</td><td>现在的 %d TB 只能存约 %.0f 天；按 %d 天要约 %.0f TB（例如 %d 块 8 TB，两台录像机分着放）。单盘容量上限按录像机规格核对</td></tr>"
                 % (CONTRACT["hdd"], CONTRACT["hdd_tb"], tb_now, RETAIN_DAYS, tb_need, tb_now, tb_now / tb_day, RETAIN_DAYS, tb_need, math.ceil(tb_need / 8.0)))
    h.append("</table><p class='n'>%s</p>" % esc(T(
        "码流按 H.265 连续录像估：800 万 %.0f Mbps、200 万 %.0f Mbps，24 小时录。改成移动侦测录像能存更久，但安防一般要求连续录。",
        "Bitrates assumed for continuous H.265 recording: 8 MP %.0f Mbps, 2 MP %.0f Mbps, 24 hours a day. Motion-triggered recording would last longer, but security recording is normally continuous.")
        % (MBPS["A"], MBPS["B"])))

    h.append("<h2>%s</h2><ol>" % T("三、点位怎么定的（尽量覆盖全面）", "3. How the positions were chosen (maximum coverage)"))
    for item in [
        T("出入口：1F 外墙卷帘门、装卸口、疏散门、连廊门洞用 800 万，对着门；每层楼梯口、货梯口用 200 万，对着门。按「辨认」级（每米 125 像素）算，离门不超过 %.0f m，摄像机在门的正面 %.0f° 以内。",
          "Entrances: 8 MP cameras face the 1F roller doors, loading doors, escape doors and bridge openings in the outer walls; 2 MP cameras face the stair doors and the freight-lift door on every floor. They are sized for recognition (125 px/m): no more than %.0f m from the door and within %.0f° of square-on.")
        % (DOOR_MAX, DOOR_FRONT),
        T("大厅全景：%.0f ㎡ 以上的车间 / 大厅每个 1 台 800 万（%.0f ㎡ 以上 2 台），只装在现有的外墙或结构柱上，而且离要新砌的隔墙和外墙洞口不少于 %.0f m，砌墙、开洞时不碍事，装修中、完工后都不用挪。",
          "Hall overview: one 8 MP camera in each workshop or hall of %.0f m² or more (two above %.0f m²), mounted only on the existing outer walls or structural columns and at least %.0f m from any partition still to be built and from any opening in the outer walls, so they are not in the way of the masonry and stay put during and after the fit-out.")
        % (HALL_M2, HALL2_M2, EARLY_CLEAR_M),
        T("仓库：名字带「仓」的仓房（成品仓、电子仓、电池仓、原材料仓、模仓）和留样室先用 800 万补到 %.0f%%，再用 200 万补到 %.0f%%；28栋1F 机器人货架区按车间算，用 200 万。",
          "Stores: the store rooms (finished goods, electronics, battery, raw material, mold store) and the retained-sample room are covered to %.0f%% with 8 MP cameras, then topped up to %.0f%% with 2 MP. The robotic racking area on Bldg 28 1F is treated as a workshop and uses 2 MP.")
        % (COVER_KEY * 100, COVER_GOAL * 100),
        T("其余车间、通道、功能房：用 200 万把每个区域补到 %.0f%%，再加一台增加不到 %g ㎡ 就停。2.8 mm 是报价机型；4 / 6 mm 是同档长焦，报价机型有没有这两种焦距待匠芯确认，没有就换海康同档的 200 万机型。",
          "Other workshops, aisles and function rooms: 2 MP cameras bring every area to %.0f%%; a further camera is added only if it gains at least %g m². The 2.8 mm lens is the quoted model; 4 and 6 mm are longer lenses of the same class. Whether the quoted model comes in those focal lengths is to be confirmed with Jiangxin; if not, use an equivalent Hikvision 2 MP model.")
        % (COVER_GOAL * 100, MIN_GAIN_M2),
        T("办公类房间（办公、会议、培训、接待、文控）这次也按同样的办法覆盖，共 %d 台，点位表「用途」栏写「办公类」（12-11 确认保留）。",
          "Office-type rooms (offices, meeting, training, reception, document control) are covered the same way: %d cameras, marked \"Office\" in the schedule (confirmed on 11 Dec).")
        % S_("office"),
        T("面积门槛（150 / 400 ㎡ 的大厅、6 ㎡ 的小间）按图上房间名下标的面积算；名义上是房间、四周不到 75% 有墙的按敞开区域算。",
          "Area thresholds (150 / 400 m² halls, 6 m² rooms) use the areas printed under the room names. A nominal room with walls on less than 75% of its perimeter is treated as open floor."),
        T("不设：卫生间、更衣、茶水间（隐私）；6 ㎡ 以下的小间。不正对卫生间、更衣区的门口：%.0f m 以内、在门正面 %.0f° 以内、看得到门口的朝向不用（开门时会拍到里面）；%.0f m 以内仍在视野里的，点位表「注意」栏写明，安装时调角度。",
          "No cameras in toilets, gowning areas or the pantry (privacy), nor in rooms under 6 m². Cameras do not look straight at toilet or gowning-area doors: views within %.0f m of such a door, within %.0f° of square-on and with a clear line to it are not used, because they would see inside when the door opens. A camera with such a door still in view within %.0f m is flagged in the schedule's Remarks column; adjust its angle on installation.")
        % (PRIV_R, PRIV_FRONT, PRIV_WARN_R),
        T("楼梯间、电房：每间 1 台，共 %d 台。首层带外门的楼梯间用 800 万对着外门，其余楼梯间用 200 万对着楼梯门。楼梯间、电房内部没有建模，图上的位置是示意，现场按梯段、平台、配电柜定。",
          "Stairwells and electrical rooms: one camera each, %d in all. A ground-floor stairwell with an outer door gets an 8 MP camera facing that door; the others get a 2 MP camera facing the stair door. Their interiors are not modelled, so the positions drawn are indicative; fix them on site to suit the flights, landings and switchgear.")
        % S_("core"),
        T("室外：四周外墙共 %d 台 800 万 4 mm。东、西外墙中部各 2 台，背靠背沿墙看南北；26栋南端、28栋北端各 1 台；两栋之间在 28栋南墙、连廊两侧各 1 台。园区总图还没到，围墙、邻楼、树木的遮挡没有核对，这 %d 台没有算覆盖，现场可增减。",
          "Outdoor: %d × 8 MP 4 mm cameras around the outer walls. Two back to back at the middle of each east and west wall, looking north and south along the wall; one at the south end of Bldg 26 and one at the north end of Bldg 28; one on each side of the bridge on Bldg 28's south wall, covering the gap between the buildings. The site plan has not been received, so boundary walls, adjacent buildings and trees have not been checked. These %d cameras are not in the coverage figure and can be adjusted on site.")
        % (S_("out"), S_("out")),
        T("施工期先装：全部大厅全景机加西侧室外 4 台，共 %d 台。装修期间拍摄、做延时记录，完工后直接转为正式监控，不用拆。做法见第四节。",
          "Install early: all the hall-overview cameras plus the four outdoor cameras on the west side, %d in all. They film and record a time-lapse during the fit-out and then become part of the permanent system without being moved. See section 4 for how.")
        % npre,
    ]:
        h.append("<li>%s</li>" % esc(item))
    h.append("</ol><h2>%s</h2><ol>" % T("四、施工期先装的 %d 台怎么做" % npre, "4. How to run the %d early cameras" % npre))
    for item in early_steps(results):
        h.append("<li>%s</li>" % esc(item))
    h.append("</ol><h2>%s</h2><ul>" % T("五、覆盖怎么算的", "5. How coverage is calculated"))
    for item in [
        T("「覆盖」= 这一点在画面上每米不少于 62.5 像素（DORI 标准的「观察」级，看得清人在做什么）。按镜头水平视场角、水平像素和距离算：800 万 2.8 mm 约 %.0f m，200 万 2.8 / 4 / 6 mm 约 %.0f / %.0f / %.0f m，最远按 30 m 封顶。",
          "\"Covered\" means at least 62.5 pixels per metre at that point (the DORI \"observe\" level: enough to see what a person is doing), worked out from the lens's horizontal field of view, the horizontal resolution and the distance: about %.0f m for 8 MP 2.8 mm, and about %.0f / %.0f / %.0f m for 2 MP 2.8 / 4 / 6 mm, capped at 30 m.")
        % (rng("A", PPM_AREA), rng("B", PPM_AREA), rng("B4", PPM_AREA), rng("B6", PPM_AREA)),
        T("视场角按海康同类定焦机的常见值：800 万 2.8 mm 102°、4 mm 84°；200 万 2.8 mm 103°、4 mm 86°、6 mm 54°。下单前按选定型号的规格书核对。",
          "Fields of view are typical values for Hikvision fixed-lens cameras of this class: 8 MP 2.8 mm 102°, 4 mm 84°; 2 MP 2.8 mm 103°, 4 mm 86°, 6 mm 54°. Check them against the data sheet of the model actually ordered."),
        T("墙、柱、楼梯间和卫生间等核心筒、28栋1F 货架挡视线；室内门按关着算，也挡（所以房间里的点要由房间里的摄像机看）。注塑机、产线等设备不挡（摄像机装 3 m 以上，从上面看）。玻璃隔断按挡视线算（偏保守）。",
          "Walls, columns, the stair and toilet cores and the racks on Bldg 28 1F block the view. Interior doors are taken as closed and block it too, so points inside a room must be seen by a camera in that room. Molding machines and production lines do not block it (cameras are mounted above 3 m and look over them). Glass partitions are treated as blocking, which is conservative."),
        T("不算要覆盖的地面：注塑机、3 ㎡ 以上设备、货架占的地；不到 0.9 m 宽的夹缝（货架背后、柱子和墙之间），人走不进去。",
          "Not counted as target area: the footprints of molding machines, equipment over 3 m² and racks; and gaps narrower than 0.9 m (behind racks, between columns and walls) that nobody can walk into."),
        T("安装点只取墙面、柱面、核心筒墙，不装在货架上，间距 %.1f m；每个点试 24 个朝向（每 15°）和 4 种镜头，按覆盖增加最多的依次选（贪心算法），不是最优解，现场可按实际微调。",
          "Mounting points are taken only on walls, columns and core walls, never on racks, at %.1f m spacing. Each point is tried with 24 directions (every 15°) and 4 lenses, and cameras are picked one at a time by the largest gain in coverage (a greedy method). The result is not optimal and can be adjusted on site.")
        % CAND_STEP,
        T("坐标：X 从西墙外皮往东、Y 从南墙外皮往北（m），和平面布置图同一套；点位表里有每台的坐标、朝向、安装面。",
          "Coordinates: X runs east from the outer face of the west wall and Y north from the outer face of the south wall (m), as on the layout plans. The schedule gives each camera's coordinates, direction and mounting surface."),
    ]:
        h.append("<li>%s</li>" % esc(item))
    h.append("</ul><h2>%s</h2><ul>" % T("六、各层说明", "6. Notes by floor"))
    for k, lst in notes_by_floor.items():
        for item in lst:
            h.append("<li><b>%s</b>%s%s</li>" % (K(k), T("：", ": "), esc(item)))
    h.append("</ul><h2>%s</h2><ul>" % T("七、这套图没有包含的", "7. Not included in this set"))
    for item in [
        T("货梯轿厢里（两栋各 1 台）：要电梯厂家配随行网线或无线网桥，不在本图台数里。",
          "Inside the freight-lift cars (one per building): needs a travelling cable or a wireless bridge from the lift supplier; not in the camera count."),
        T("连廊内部：连廊主体节后才做，届时在连廊里加 1–2 台。",
          "Inside the bridge: the bridge structure will be built after the Spring Festival; add one or two cameras there then."),
        T("楼顶设备区（空压机、冷却水）和通楼顶的门、园区大门、道路、宿舍楼：没有图纸数据，不在本图范围。",
          "Roof plant areas (air compressors, cooling water) and the roof access doors, the site gate, the roads and the dormitory: no drawing data, outside this plan."),
    ]:
        h.append("<li>%s</li>" % esc(item))
    h.append("</ul><h2>%s</h2><ul>" % T("八、安装前要确认的", "8. To confirm before installation"))
    for item in [
        T("800 万的型号、200 万的镜头焦距；改型号、加台数、加录像机、换硬盘都按匠芯的弱电清单改单，计入弱电造价。",
          "The 8 MP model and the 2 MP lens focal lengths. A change of model, the extra cameras, an extra recorder and larger disks all go through a variation to Jiangxin's ELV list and are charged to the ELV works."),
        T("安装高度：1F 约 3.5 m，楼上约 3.0 m，避开梁、风管、桥架、吊顶和天车、行车；26栋1F 洁净区内用吸顶半球或洁净型，穿吊顶处密封，摄像机算进洁净区验收。",
          "Mounting height: about 3.5 m on 1F and 3.0 m upstairs, clear of beams, ducts, cable trays, ceilings, the overhead conveyors and the cranes. In the Bldg 26 1F cleanroom use flush ceiling domes or cleanroom-rated cameras, seal the ceiling penetrations, and include the cameras in the cleanroom qualification."),
        T("各入口和每层张贴「视频监控区域」告知牌；录像用于安防和施工管理，用于宣传、纪录片、培训游戏须另行征得本人书面同意。",
          "Post \"CCTV in operation\" notices at every entrance and on every floor. Footage is for security and construction management; using it in promotion, documentaries or training games needs each person's separate written consent."),
        T("本图是点位方案，不是弱电施工图：线路、交换机、机柜、供电由匠芯弱电深化出图。",
          "This is a camera scheme, not an ELV construction drawing: cabling, switches, cabinets and power are to be detailed by Jiangxin's ELV designer."),
    ]:
        h.append("<li>%s</li>" % esc(item))
    h.append("</ul>")
    return "\n".join(h)


CSS = """
@font-face { font-family: hei; src: url(simhei.ttf); }
* { font-family: hei; }
body { font-size: 8.6pt; line-height: 1.38; }
h1 { font-size: 15pt; margin: 0 0 2pt 0; }
h2 { font-size: 10.5pt; margin: 7pt 0 3pt 0; }
p.sub { font-size: 8.4pt; margin: 0 0 4pt 0; }
p.n { font-size: 7.8pt; margin: 2pt 0 2pt 0; }
table { border-collapse: collapse; margin: 2pt 0; }
td, th { border: 0.6pt solid #888; padding: 1.6pt 3.5pt; font-size: 8pt; vertical-align: top; }
th { background-color: #e8eaed; }
tr.tot td { background-color: #f3f4f6; }
ol, ul { margin: 0 0 0 12pt; padding: 0; }
li { margin: 0 0 2.2pt 0; }
"""


def cover_pdf(html):
    import pymupdf
    css = CSS                                                    # 英文版用 Arial，字号小一点，一页放完
    if EN:
        css = css.replace("simhei.ttf", "arial.ttf").replace("font-size: 8.6pt; line-height: 1.38", "font-size: 8.1pt; line-height: 1.33")
    story = pymupdf.Story(html=html, user_css=css, archive=pymupdf.Archive(r"C:\Windows\Fonts"))
    buf = io.BytesIO()
    wr = pymupdf.DocumentWriter(buf)
    page = pymupdf.paper_rect("a3-l")
    m = 34
    colw = (page.width - 2 * m - 24) / 2
    cols = [pymupdf.Rect(m, m, m + colw, page.height - m), pymupdf.Rect(m + colw + 24, m, page.width - m, page.height - m)]
    more = 1
    while more:
        dev = wr.begin_page(page)
        for r in cols:
            more, _ = story.place(r)
            story.draw(dev)
            if not more:
                break
        wr.end_page()
    wr.close()
    return buf.getvalue()


def write_xlsx(results, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    FONT = T("微软雅黑", "Arial")
    f_n, f_b, f_t = Font(name=FONT, size=10), Font(name=FONT, size=10, bold=True), Font(name=FONT, size=14, bold=True)
    f_s = Font(name=FONT, size=9, color="666666")
    fill_h, fill_w = PatternFill("solid", fgColor="E8EAED"), PatternFill("solid", fgColor="FFF4E5")
    thin = Side(style="thin", color="C8CCD0")
    BD = Border(left=thin, right=thin, top=thin, bottom=thin)
    WRAP = Alignment(wrap_text=True, vertical="top")
    YES = T("是", "Yes")

    def table(ws, r0, head, rows, widths=None, warn=None):
        for j, v in enumerate(head, 1):
            c = ws.cell(r0, j, v)
            c.font, c.fill, c.border, c.alignment = f_b, fill_h, BD, WRAP
        for i, row in enumerate(rows, 1):
            for j, v in enumerate(row, 1):
                c = ws.cell(r0 + i, j, v)
                c.font, c.border, c.alignment = f_n, BD, WRAP
                if warn and warn(row):
                    c.fill = fill_w
        if widths:
            for j, w in enumerate(widths, 1):
                ws.column_dimensions[get_column_letter(j)].width = w
        return r0 + len(rows) + 1

    wb = Workbook()
    ws = wb.active
    ws.title = T("点位表", "Cameras")
    ws.cell(1, 1, T("稔田厂区监控点位表（%s）", "Rentian Plant CCTV camera schedule (%s)") % DATE).font = f_t
    ws.cell(2, 1, T("和《稔田厂区监控点位图_%s》同一次生成。坐标 X 从西墙外皮往东、Y 从南墙外皮往北（m）；朝向按方位角（北 = 0°，顺时针）。黄色 = 施工期先装。",
                    "Generated together with \"Rentian CCTV Camera Plan_%s\". X runs east from the outer face of the west wall, Y north from the outer face of the south wall (m); "
                    "direction is a bearing (north = 0°, clockwise). Yellow = install early.") % TAG).font = f_s
    head = T(["编号", "楼栋", "楼层", "机型代码", "像素 / 镜头", "用途", "主要看的区域", "安装面", "建议安装高度 m", "朝向", "方位角 °", "X m", "Y m",
              "覆盖面积 ㎡", "正面看到的出入口", "施工期先装", "注意"],
             ["No.", "Bldg", "Floor", "Type", "Resolution / lens", "Purpose", "Main area viewed", "Mounted on", "Suggested height (m)", "Facing", "Bearing (°)",
              "X (m)", "Y (m)", "Area covered (m²)", "Entrances faced", "Install early", "Remarks"])
    rows = []
    for R in results:
        for c in R["cams"]:
            hgt = T("室外 3.5–4.0", "Outdoor 3.5–4.0") if c["role"] == "室外" else (
                T("现场定", "On site") if c["role"] in ("楼梯间", "电房") else ("3.5" if R["key"].endswith("1F") else "3.0"))
            rows.append([c["id"], T(R["key"][:3], R["key"][:2]), R["key"][3:], c["code"], spec_name(c["code"]), V(c["role"]), N(c["region"]), V(c["mount"]), hgt,
                         V(compass(c["theta"])), round(azimuth(c["theta"])), round(c["x"], 2), round(c["y"], 2),
                         round(c["area"]) if c["area"] else "", NJ(c["doors"]), YES if c["pre"] else "", c.get("note", "")])
    table(ws, 4, head, rows, T([10, 7, 6, 8, 14, 9, 24, 10, 10, 7, 8, 7, 7, 9, 26, 9, 40], [10, 6, 6, 6, 14, 13, 34, 20, 11, 7, 8, 7, 7, 9, 34, 8, 60]),
          warn=lambda r: r[-2] == YES)
    ws.freeze_panes = "B5"

    w2 = wb.create_sheet(T("区域覆盖", "Area coverage"))
    w2.cell(1, 1, T("各区域的处理方式和覆盖率", "How each area is handled, and its coverage")).font = f_t
    w2.cell(2, 1, T("要覆盖的地面 = 区域面积扣掉注塑机、3 ㎡ 以上设备、货架占的地和不到 0.9 m 宽的夹缝。黄色 = 要覆盖但没到 %.0f%%（剩下的在柱子、货架或核心筒背后，现场可加点或接受）。楼梯间、电房、室外没有建模，不在本表。",
                    "Target area = the area less the footprints of molding machines, equipment over 3 m² and racks, and gaps narrower than 0.9 m. Yellow = target area below %.0f%% "
                    "(what remains is behind columns, racks or cores; add a camera on site or accept it). Stairwells, electrical rooms and outdoor areas are not modelled and are not in this sheet.")
            % (NOTE_LOW * 100)).font = f_s
    rows = []
    for R in results:
        for g in R["regions"]:
            rows.append([K(R["key"]), N(g["name"]), T(POLICY_CN[g["policy"]], POLICY_EN[g["policy"]]), round(g["area"], 1),
                         "" if g["cover"] is None else pct(g["cover"]), g["ncam"]])
    table(w2, 4, T(["楼层", "区域", "处理方式", "面积 ㎡（不设的按房间面积）", "覆盖率", "主要看这个区域的摄像机"],
                   ["Floor", "Area", "Treatment", "Area (m²; room area where there are no cameras)", "Coverage", "Cameras mainly viewing it"]),
          rows, T([9, 28, 22, 16, 9, 12], [12, 40, 30, 18, 10, 14]), warn=lambda r: r[4] and float(r[4].rstrip("%")) < NOTE_LOW * 100)

    w3 = wb.create_sheet(T("汇总和存储", "Summary & storage"))
    w3.cell(1, 1, T("各层台数、和匠芯报价对比、录像存储", "Cameras by floor, recorders and storage")).font = f_t
    SM = summary(results)
    ks = ["n", "door", "core", "office", "out", "pre"]
    rows = [[K(r["key"])] + [r["cnt"].get(k, 0) for k in SPEC] + [r[k] for k in ks] + [pct(r["cover"])] for r in SM]
    tot = [T("合计", "Total")] + [sum(r["cnt"].get(k, 0) for r in SM) for k in SPEC] + [sum(r[k] for r in SM) for k in ks] + [""]
    r = table(w3, 3, [T("楼层", "Floor")] + ["%s %s" % (k, spec_name(k)) for k in SPEC]
              + T(["合计", "出入口", "楼梯间、电房", "办公类房间", "室外", "施工期先装", "覆盖率"],
                  ["Total", "Entrances", "Stairwells, electrical rooms", "Office-type rooms", "Outdoor", "Install early", "Coverage"]),
              rows + [tot], [12, 12, 12, 12, 12, 12, 8, 10, 12, 12, 8, 10, 9])
    ST = storage(results)
    rows = [[T(b, "Bldg " + b[:2]), v["n"], v["n8"], v["n2"], round(v["mbps"]), round(v["tb_day"], 2), round(v["tb_need"], 1),
             CONTRACT["hdd"] // CONTRACT["nvr"] * CONTRACT["hdd_tb"], round(v["days_now"], 1)] for b, v in ST.items()]
    r = table(w3, r + 2, T(["录像机", "路数", "800 万", "200 万", "码流 Mbps", "每天 TB", "存 %d 天要 TB" % RETAIN_DAYS, "现报价每台 TB", "现在能存天数"],
                           ["Recorder", "Channels", "8 MP", "2 MP", "Bitrate (Mbps)", "TB per day", "TB for %d days" % RETAIN_DAYS, "Quoted TB per recorder",
                            "Days it holds now"]), rows)
    w3.cell(r + 1, 1, T("码流按 H.265 连续录像估：800 万 %.0f Mbps、200 万 %.0f Mbps。匠芯 11-26 预算书：%d 台 %s、%d 台 64 路录像机、%d 块 %d TB 硬盘（按每台录像机一半算）。"
                        % (MBPS["A"], MBPS["B"], CONTRACT["cams"], CONTRACT["cam_model"], CONTRACT["nvr"], CONTRACT["hdd"], CONTRACT["hdd_tb"]),
                        "Bitrates assumed for continuous H.265 recording: 8 MP %.0f Mbps, 2 MP %.0f Mbps. Jiangxin quote of 26 Nov: %d × Hikvision DS-IPC-B12HV3-LA (2 MP), "
                        "%d × 64-channel recorders, %d × %d TB disks (half taken for each recorder)."
                        % (MBPS["A"], MBPS["B"], CONTRACT["cams"], CONTRACT["nvr"], CONTRACT["hdd"], CONTRACT["hdd_tb"]))).font = f_s
    E = early(results)
    w4 = wb.create_sheet(T("施工期先装", "Install early"))
    w4.cell(1, 1, T("施工期先装的 %d 台（装修期间拍摄用，完工后转为正式监控）",
                    "The %d cameras to install early (for filming during the fit-out; part of the permanent system afterwards)") % E["n"]).font = f_t
    wd = lambda c: T("室外", "outdoor") if c["role"] == "室外" else (T("本层没有", "none on this floor") if c.get("wall_d", 99) >= 99 else round(c["wall_d"], 1))
    rows = [[c["id"], T(k[:3], k[:2]), k[3:], c["code"], spec_name(c["code"]), V(c["role"]), N(c["region"]), V(c["mount"]), V(compass(c["theta"])),
             round(azimuth(c["theta"])), round(c["x"], 2), round(c["y"], 2), wd(c)] for k, c in E["cams"]]
    r = table(w4, 3, T(["编号", "楼栋", "楼层", "机型代码", "像素 / 镜头", "用途", "主要看的区域", "安装面", "朝向", "方位角 °", "X m", "Y m", "离最近的新砌隔墙 m"],
                       ["No.", "Bldg", "Floor", "Type", "Resolution / lens", "Purpose", "Main area viewed", "Mounted on", "Facing", "Bearing (°)", "X (m)", "Y (m)",
                        "Distance to nearest partition still to be built (m)"]),
              rows, T([10, 7, 6, 8, 14, 10, 30, 12, 7, 8, 7, 7, 12], [10, 6, 6, 6, 14, 14, 38, 20, 7, 10, 7, 7, 20]))
    w4.cell(r + 1, 1, T("怎么做", "How to run them")).font = f_b
    for i, step in enumerate(early_steps(results), 1):
        w4.cell(r + 1 + i, 1, "%d. %s" % (i, step)).font = f_n
    tmp = path + ".tmp"
    wb.save(tmp)
    os.replace(tmp, path)


# ============================================================================================ 主流程
def floor_notes(key, PL, cams):
    out = []
    low = [g for g in PL["regions"] if g["policy"] in COVERED and g["cover"] is not None and g["cover"] < NOTE_LOW and g["area"] >= 10]   # 10 ㎡ 以下的零星角落只进点位表
    if low:
        out.append(T("覆盖率还不到 %.0f%% 的区域：%s（剩下的在柱子、货架或核心筒背后，再加一台增加不到 %g ㎡）。",
                     "Areas still below %.0f%% coverage: %s (what remains is behind columns, racks or cores; one more camera would gain less than %g m²).") % (
            NOTE_LOW * 100, T("、", ", ").join("%s %s" % (N(g["name"]), pct(g["cover"])) for g in low), MIN_GAIN_M2))
    for lab, rn in PL.get("door_skip", []):
        out.append(T("%s开在%s里，%s不设摄像机，所以这个楼梯口外面没有对着它的摄像机；上下这个楼梯的人由楼梯间里那台看（背对门装，只看楼梯）。" % (lab, rn, rn),
                     "The %s opens into the %s, which has no cameras, so no camera faces this stair door from outside; people using this stair are seen by the camera "
                     "inside the stairwell (mounted with its back to the door, viewing the stairs only)." % (N(lab), N(rn).lower())))
    pv = [c for c in cams if c.get("priv")]                      # 楼梯间、电房那几台的「注意」是位置示意，不算这一条
    if pv:
        out.append(T("视野里有卫生间 / 更衣区门口的（已避开 %.0f m 以内正对门口的朝向，这几台在 %.0f m 以内斜对着）：%s；安装时把镜头压低或偏开，开门时不要拍到里面。",
                     "Toilet / gowning-area doors in view (views straight at such a door within %.0f m are avoided; these cameras see one at an angle within %.0f m): %s. "
                     "Tilt the lens down or aside on installation so it cannot see inside when the door opens.") % (
            PRIV_R, PRIV_WARN_R, T("、", ", ").join("%s%s%s%s" % (c["id"], T("（", " ("), T("、", ", ").join(N(x) for x in c["priv"]), T("）", ")")) for c in pv)))
    miss = [d["name"] for d in PL["doors"] if d["cam"] < 0]
    if miss:
        out.append(T("没有摄像机能正面看到的出入口：%s，图上画红圈，需人工补点。", "Entrances no camera can face: %s; circled in red on the drawing, add a camera manually.")
                   % T("、", ", ").join(N(x) for x in miss))
    if key == "26栋1F":
        out.append(T("洁净区（百万级）内的摄像机用半球或洁净型；洁净区不吊顶（甲方 12-16 定），线管贴梁、板明敷，穿洁净隔墙处密封。",
                     "Cameras inside the cleanroom (Class 1,000,000) are domes or cleanroom-rated. The cleanroom has no suspended ceiling (owner's decision, 16 Dec): "
                     "run the conduits exposed along beams and slab and seal them where they pass through the cleanroom partitions.") if _noceil26() else
                   T("洁净区（百万级）内的摄像机用吸顶半球或洁净型，穿吊顶处密封；洁净吊顶计划 12-31 封板，封板前把线管预留到位。",
                     "Cameras inside the cleanroom (Class 1,000,000) are flush ceiling domes or cleanroom-rated, with sealed ceiling penetrations. "
                     "The cleanroom ceiling is due to be closed on 31 Dec: have the conduits in place before then."))
    if key == "28栋1F":
        out.append(T("摄像机不装在货架上；机器人货架挡视线，货架巷道由巷道两端墙、柱上的摄像机顺着巷道看。货架上方的机器人作业高度不在覆盖计算内。",
                     "No cameras are mounted on racks. The robotic racks block the view, so each rack aisle is viewed along its length by cameras on the walls and columns at its ends. "
                     "The robots' working height above the racks is not part of the coverage calculation."))
    return out


def main():
    import ezdxf
    from ezdxf import bbox, xref
    import floors_upper as FU
    import make_cad_dxf as M
    import make_fire_dxf as F

    M.NO = {k: "%s-%02d" % (PFX, i + 1) for i, k in enumerate(M.ORDER)}
    M.CD_LOG = None
    W = M._wms()
    WL = set(M.PLAN_WALL_LAYERS) | {"稔田-门", "稔田-快速门卷帘", "稔田-新开门洞", "稔田-围网隔断", "稔田-楼板开洞"}
    KEEP = WL | {"稔田-说明", "稔田-图框", "稔田-图框细线", "稔田-房间名称", "稔田-产线台", "稔田-设备", "稔田-货架", "稔田-洁净区"}
    os.makedirs(OUTDIR, exist_ok=True)
    OUT = os.path.join(OUTDIR, FN_PLAN + ".dxf")

    def cores_of(key, fd):
        if key in FU.FLOORS:
            return M.core_rects(key, fd)
        nm1 = ("洗手间", "卫生间", "男卫", "女卫", "楼梯", "货梯", "电梯")
        return [q for r in fd["rooms"] if r.get("core") or any(t in r["name"] for t in nm1) for q in r["rects"]]

    def cols_of(key):
        return FU.fl_cols(FU.FLOORS[key]) if key in FU.FLOORS else (W["COLS28"] if key == "28栋1F" else W["COLS26"])

    say("读原图", M.SRC)
    src = ezdxf.readfile(M.SRC)
    picked = defaultdict(list)
    for e in src.modelspace():
        if e.dxf.layer not in M.KEEP:
            continue
        p = M.anchor(e)
        if p is None:
            continue
        for k, bx in M.SHEET_BOX.items():
            if bx[0] <= p[0] <= bx[2] and bx[1] <= p[1] <= bx[3]:
                picked[k].append(e)
                break
    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.header["$INSUNITS"] = 4
    doc.styles.add("RT_HEI", font="simhei.ttf")
    doc.styles.add("RT_NUM", font="arial.ttf")
    for name, col, lt, lw in M.LAYERS + LAYERS:
        if name not in doc.layers:
            doc.layers.add(name, color=col, linetype=lt, lineweight=lw)
    base_ds = dict(dimtxt=200, dimasz=100, dimtsz=80, dimexe=80, dimexo=60, dimgap=40, dimdec=0, dimtad=1, dimtih=0, dimtoh=0,
                   dimclrd=1, dimclre=1, dimclrt=1, dimlfac=1, dimtxsty="RT_NUM")
    ds = doc.dimstyles.new("RT_DIM")
    for k, v in base_ds.items():
        setattr(ds.dxf, k, v)
    doc.header["$LTSCALE"] = 60
    msp = doc.modelspace()
    loader = xref.Loader(src, doc, conflict_policy=xref.ConflictPolicy.KEEP)
    allh = {e.dxf.handle for k in M.ORDER for e in picked[k]}
    loader.load_modelspace(filter_fn=lambda e: e.dxf.handle in allh)
    loader.execute()
    base = M.base_by_sheet(msp, M.ORDER)

    results, recs, notes_by_floor, low = [], [], OrderedDict(), []
    for key in M.ORDER:
        n0 = len(msp)
        sh, fd = M.draw_floor(doc, msp, key, picked[key])
        ents = list(msp)[n0:]
        by_layer, final = M.plan_walls(sh, ents)
        M.strip_demolished(sh, key, fd, base[key], final)
        for e in [e for e in ents if e.dxf.layer.startswith("稔田-") and e.dxf.layer not in KEEP]:
            msp.delete_entity(e)
        ex, cores, _ = F.exits_1f(key) if key.endswith("1F") else F.exits_upper(key)
        PL = plan_floor(key, fd, final, cols_of(key), cores_of(key, fd), ex, cores)
        gown = W.get("GOWN26") if key == "26栋1F" else None            # 26栋 西南楼梯下的更衣风淋室：楼梯间那台不装在里面
        priv_core = [[gown["rect"][0], gown["rect"][1] - W["B26"]["oy"], gown["rect"][2], gown["rect"][3] - W["B26"]["oy"]]] if gown else []
        cc = core_cams(key, fd["shell"], ex, cores, priv_core, PL["door_skip"])
        if EARLY_ROOMS:                                          # 12-14 用户：保证全覆盖 → 楼梯间、电房也先装，和别的同一种 800 万机型
            for c in cc:
                c["pre"], c["code"] = True, "A"
        cams = PL["cams"] + cc
        if key.endswith("1F"):
            cams += outdoor_cams(key, fd["shell"], ex, W["LINK28_X"])
        cams = number(key, cams)
        PL["cams"] = cams
        results.append(PL)
        say("  %s：%d 台 %s，覆盖 %.0f%%，候选 %d 个位置 / %d 种组合，出入口 %d 个（漏 %d）" % (
            key, len(cams), dict(Counter(c["code"] for c in cams)), PL["cover"] * 100, PL["npos"], PL["ncand"],
            len(PL["doors"]), sum(1 for d in PL["doors"] if d["cam"] < 0)))
        say("      先装（室内）%d 台：现在看得到 %.0f%%，装修期间 %.0f%%，货架设备进场后 %.0f%%；其中 R %d 台（装在待砌隔墙上的 %d）" % (
            sum(1 for c in cams if c["pre"] and c["role"] != "室外"), PL["early"]["now"] * 100, PL["early"]["mid"] * 100, PL["early"]["later"] * 100,
            sum(1 for c in cams if c["role"] == "房间先装"), sum(1 for c in cams if c["role"] == "房间先装" and c["mount"] == "隔墙")))
        show = [c for c in cams if c["pre"]] if EARLY_ONLY else cams      # 只出先装：图上只画先装那批（编号仍按完整方案）
        draw_plan(sh, msp, PL, show, low, early=EARLY_ONLY)
        notes_by_floor[key] = floor_notes(key, PL, cams)
        fd["notes"], fd["n_notes"], fd["cad"] = [], 0, False
        ext = bbox.extents([e for e in picked[key] if e.dxf.layer in ("01-原建筑墙、柱", "01-平面外尺寸")])
        M.CD_SET = "新建墙体图"                                   # frame_cd 认这个册名：图往下挪，左上角留图例的位置
        n1 = len(msp)
        fr, sc = M.frame(sh, key, fd, ((ext.extmin.x, ext.extmin.y), (ext.extmax.x, ext.extmax.y)))
        title = None
        for e in list(msp)[n1:]:
            if e.dxftype() != "TEXT":
                continue
            s = e.dxf.text
            if "施工图设计说明" in s and EARLY_ONLY:
                s2 = "说明：先装的做法和各层台数见 %s-00，每台坐标、朝向见《先装摄像机点位表》；图左为北。" % PFX
            elif "施工图设计说明" in s:
                s2 = "说明：点位规则、机型和各层台数见 %s-00《说明及点位汇总》，每台坐标、朝向见《监控点位表》；图左为北。" % PFX
            elif s == "施工图":
                s2 = "点位方案"
            else:
                s2 = s.replace("平面布置图", SET_NAME).replace("建筑（装修）", "弱电（监控点位）")
            if s2 != s:
                if len(s2) > len(s) and "说明：" not in s2:
                    e.dxf.height = e.dxf.height * len(s) / len(s2)
                e.dxf.text = s2
                if SET_NAME in s2 and "栋" in s2 and title is None:
                    title = s2
        legend(sh, msp, fr, sc, legend_rows_early(PL, show) if EARLY_ONLY else legend_rows(PL, cams), ext.extmax.y)
        if EN:                                                   # 图框、房间名、底图注记 → 英文
            translate_sheet(M, list(base[key]) + list(msp)[n0:])
        recs.append(dict(key=key, no=M.NO[key], title=title or "%s%s" % (key, SET_NAME), box=list(fr)))

    msp.set_redraw_order(low)                                  # 覆盖填色压在最底下，不盖住墙、设备和货架
    import dxf_view
    dxf_view.fit_view(doc)
    tmp = OUT + ".tmp"
    doc.saveas(tmp)
    ezdxf.readfile(tmp)
    os.replace(tmp, OUT)
    say("saved", OUT)

    SM = summary(results)
    say("合计 %d 台：%s；出入口 %d、楼梯间电房 %d、办公类 %d、室外 %d、先装 %d" % (
        sum(r["n"] for r in SM), dict(sum((r["cnt"] for r in SM), Counter())), sum(r["door"] for r in SM), sum(r["core"] for r in SM),
        sum(r["office"] for r in SM), sum(r["out"] for r in SM), sum(r["pre"] for r in SM)))
    for b, v in storage(results).items():
        say("  %s：%d 路，%.0f Mbps，%d 天要 %.1f TB" % (b, v["n"], v["mbps"], RETAIN_DAYS, v["tb_need"]))
    if os.environ.get("RT_CCTV_NOPDF") == "1":               # 试参数用：只排点位、出 DXF，不渲染 PDF、不出表
        return
    # PDF：首页说明汇总 + 六层
    import pymupdf
    from concurrent.futures import ProcessPoolExecutor
    pages = {}
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 4)) as exe:
        futs = [exe.submit(F._render_one, OUT, r["no"], r["box"]) for r in recs]
        for f in futs:
            no, pdf = f.result()
            pages[no] = pdf
    out = pymupdf.open("pdf", cover_pdf(cover_html_early(results) if EARLY_ONLY else cover_html(results, notes_by_floor)))
    n_cover = out.page_count
    for r in recs:
        out.insert_pdf(pymupdf.open("pdf", pages[r["no"]]))
    out.set_metadata(dict(title=T("%s %s 监控点位图 %s", "%s %s CCTV camera plan %s") % (OWNER_D, PROJECT_D, DATE), author="",
                          subject=T("监控点位方案", "CCTV camera scheme")))
    pdf = os.path.join(OUTDIR, FN_PLAN + ".pdf")
    out.save(pdf + ".tmp", garbage=3, deflate=True)
    os.replace(pdf + ".tmp", pdf)
    say("saved", pdf, out.page_count, "pages（说明 %d 页）" % n_cover)
    xl = os.path.join(OUTDIR, FN_TABLE + ".xlsx")
    if EARLY_ONLY:
        write_xlsx_early(results, xl)
        if not EN:                                               # 采购清单只出中文
            eq = os.path.join(OUTDIR, "稔田厂区施工前先装设备采购清单_%s.xlsx" % TAG)
            write_equipment_xlsx(results, eq)
            say("saved", eq)
            eq2 = os.path.join(OUTDIR, "稔田厂区施工前先装设备采购清单（中英）_%s.xlsx" % TAG)      # 12-14 用户：顺便出一份双语版本
            write_equipment_xlsx(results, eq2, bilingual=True)
            say("saved", eq2)
    else:
        write_xlsx(results, xl)
    say("saved", xl)
    if EN:
        left = []                                                # 核对：英文版里还剩没有中文
        for e in msp:
            if e.dxftype() == "TEXT" and _CJK.search(e.dxf.text):
                left.append(e.dxf.text)
            elif e.dxftype() == "MTEXT" and _CJK.search(e.text):
                left.append(e.text)
        say("英文版没翻到的名字：%s" % (MISSING_EN or "无"))
        say("英文版图上还带中文的字：%s" % (sorted(set(left)) or "无"))


if __name__ == "__main__":
    main()
