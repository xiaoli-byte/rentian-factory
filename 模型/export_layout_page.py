# -*- coding: utf-8 -*-
"""生产布局初稿网页：效果图转 JPG（网页/layout），设备清单从 模型/布局参数.json 注入模板 → 网页/生产布局初稿.html。
先运行 factory_layout.py（布局渲染）和 make_layout_plans.py（平面标注）。运行：python 模型/export_layout_page.py
"""
import json
import os
from PIL import Image

ROOT = r"D:\稔田新办公楼"
SRC = os.path.join(ROOT, "效果图", "生产布局初稿")
WEB = os.path.join(ROOT, "网页")
OUT = os.path.join(WEB, "layout")
os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(os.path.join(ROOT, "模型", "布局参数.json"), encoding="utf-8"))

IMGS = {"平面_物料流线总图": ("flow", 1800), "平面_2栋注塑车间": ("plan-b2", 1800), "平面_1栋机器人仓储": ("plan-b1", 1800),
        "鸟瞰_2栋注塑车间": ("aerial-b2", 1600), "鸟瞰_1栋机器人仓储": ("aerial-b1", 1600), "鸟瞰_两栋与连廊": ("aerial-both", 1600),
        "室内_注塑车间主通道": ("in-inj", 1600), "室内_仓储货架通道": ("in-rack", 1600), "室内_入库口与连廊": ("in-link", 1600)}
for src, (dst, w) in IMGS.items():
    im = Image.open(os.path.join(SRC, src + ".png")).convert("RGB")
    if im.size[0] > w:
        im = im.resize((w, round(im.size[1] * w / im.size[0])), Image.LANCZOS)
    im.save(os.path.join(OUT, dst + ".jpg"), quality=84, optimize=True, progressive=True)

E = LAY["equipment"]
OLD, NEW, BUILD = "现有 · 搬迁", "新增", "新建"
ROWS = [  # (区域, 设备键, 现有 / 新增, 说明)；设备键对应 布局参数.json 的 equipment
    ("2栋 注塑车间", "注塑机（120–160 t 型示意）", OLD, "西排 10 台 + 东排北侧 4 台；外形按约 5.2 m × 1.5 m 示意，按登记表替换"),
    ("2栋 注塑车间", "注塑机（200–260 t 型示意）", OLD, "东排南侧 6 台；外形按约 6.2 m × 1.7 m 示意，按登记表替换"),
    ("2栋 注塑车间", "取件机械手", OLD, "随机台搬迁；没有机械手的机台要新增"),
    ("2栋 注塑车间", "视觉检测站", NEW, "每台 1 套，逐模检测"),
    ("2栋 注塑车间", "自动装箱机", NEW, "每台 1 套，含不良剔除、计数装箱"),
    ("2栋 注塑车间", "满箱缓存辊道", NEW, "每台 1 个，放在主通道边，AMR 取放"),
    ("2栋 注塑车间", "中央供料系统", "待定", "现在用单机吸料机的话可先搬过来用，中央供料以后再上"),
    ("2栋 注塑车间", "干燥机（示意）", OLD, "原料区，台数按登记表"),
    ("2栋 注塑车间", "粉碎机", OLD, "水口料回收"),
    ("2栋 注塑车间", "空压机（示意）", OLD, "空压机房，含储气罐"),
    ("2栋 注塑车间", "模具架", OLD, "模具区，东北角卷帘门进出"),
    ("2栋 注塑车间", "品质检验室（三次元 / 检具 / 视觉标定）", OLD, "检测设备搬迁，玻璃隔断房间新做"),
    ("2栋 室外", "冷却塔（室外）", OLD, "2栋东侧与围墙之间；老旧或容量不够的要换"),
    ("2栋 室外", "冷水机组（室外）", OLD, "模具冷却"),
    ("1栋 机器人仓储", "周转箱货架（双面排）", NEW, "约 %d 个箱位（净高按约 4.0 m、喷淋净空 0.45 m 估算 9 层）；机器人仓储一般配专用货架" % LAY.get("rack_positions", 0)),
    ("1栋 机器人仓储", "箱式仓储机器人（ACR，示意）", NEW, "台数按每天出入库量计算"),
    ("1栋 机器人仓储", "入库输送线", NEW, "连廊进来的满箱上线，机器人取箱"),
    ("1栋 机器人仓储", "拣选 / 打包工作站", NEW, "机器人送箱到人"),
    ("1栋 机器人仓储", "中控室（WMS / WCS 服务器）", NEW, "仓储管理和调度系统"),
    ("1栋 机器人仓储", "ACR 充电桩", NEW, "南侧充电维护区"),
    ("两栋共用", "搬运 AMR（辊道式，示意）", NEW, "运满箱和空箱，台数按产量和距离计算"),
    ("两栋共用", "AMR 充电桩", NEW, "2栋 3 个、1栋 3 个"),
    ("两栋共用", "AGV 连廊（约 4 m 宽 × 10 m 长）", BUILD, "钢结构 + 采光板"),
    ("两栋共用", "防火卷帘（连廊两端）", BUILD, "仓库一侧可能要改为防火墙 + 甲级防火门，以消防设计为准"),
]
SHOW = {"防火卷帘（连廊两端）": "防火分隔（连廊两端）"}
EQ = [[a, SHOW.get(k, k).replace("（示意）", "").replace("（120–160 t 型示意）", "（120–160 t）").replace("（200–260 t 型示意）", "（200–260 t）"),
       st, E.get(k, 0), n] for a, k, st, n in ROWS]
tpl = open(os.path.join(WEB, "生产布局初稿.template.html"), encoding="utf-8").read()
html = tpl.replace("__EQ_JSON__", json.dumps(EQ, ensure_ascii=False)).replace("__RACK__", "{:,}".format(LAY.get("rack_positions", 0)))
tmp = os.path.join(WEB, "生产布局初稿.html.tmp")
open(tmp, "w", encoding="utf-8", newline="").write(html)
os.replace(tmp, os.path.join(WEB, "生产布局初稿.html"))
print("ok", len(EQ), "rows;", sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) // 1024, "KB images")
