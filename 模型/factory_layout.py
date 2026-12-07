# -*- coding: utf-8 -*-
"""稔田厂区 · 生产布局初稿（供老板确认用）。
2栋 1F：注塑区（每台：注塑机 → 取件机械手 → 视觉检测 → 不良剔除 → 自动装箱 → 满箱缓存）、原料与中央供料、模具区、空压机房、品质室；
1栋 1F：机器人货架仓储（箱式机器人 ACR）、入库口、拣选 / 打包工作站、发货区、中控室、充电区；
两栋之间：AGV 连廊（AMR 运满箱 / 空箱）。
设备数量、尺寸均为示意（按常见 120–260 t 注塑机外形），待老板确认机台清单、产量后再调整。

用法（追加在 build_campus.py 后面执行，需 RT_LINK=1；Blender 读不了 DLP 加密文件，用管道）：
  cat build_campus.py factory_layout.py | RT_LINK=1 RT_ACT=build,layout blender -b --factory-startup \
      --python-expr "import sys;exec(sys.stdin.buffer.read().decode('utf-8'))"
输出：效果图/生产布局初稿/*.png、模型/布局参数.json（标注脚本 make_layout_plans.py 用）、模型/稔田厂区_生产布局初稿.blend
"""
LAY_DIR = os.path.join(IMG_DIR, "生产布局初稿")
LAY = {"labels": [], "arrows": [], "plans": {}, "equipment": {}}
W2 = lambda lx, ly: (lx - 2.0, ly + 30.0)        # 2栋 局部 → 世界
W1 = lambda lx, ly: (lx, ly - 30.0)              # 1栋 局部 → 世界
ZF = 0.03                                        # 首层地面完成面


def eq_count(name, n=1):
    LAY["equipment"][name] = LAY["equipment"].get(name, 0) + n


def lab(plan, x, y, text, size=1):
    LAY["labels"].append({"plan": plan, "x": round(x, 2), "y": round(y, 2), "text": text, "size": size})


def arrow(kind, pts, plans=("site",)):
    LAY["arrows"].append({"kind": kind, "pts": [[round(a, 2), round(b, 2)] for a, b in pts], "plans": list(plans)})


def lay_materials():
    for k, col, r, m in (
            ("eq_body", (0.87, 0.88, 0.87), 0.45, 0.1), ("eq_accent", (0.13, 0.42, 0.64), 0.4, 0.2),
            ("eq_dark", (0.14, 0.15, 0.16), 0.5, 0.2), ("eq_steel", (0.78, 0.79, 0.8), 0.25, 0.9),
            ("eq_robot", (0.95, 0.6, 0.12), 0.4, 0.1), ("eq_frame", (0.72, 0.74, 0.75), 0.35, 0.6),
            ("eq_belt", (0.12, 0.13, 0.14), 0.7, 0.0), ("eq_vision", (0.2, 0.24, 0.3), 0.4, 0.2),
            ("eq_tote", (0.13, 0.36, 0.78), 0.5, 0.0), ("eq_ng", (0.86, 0.18, 0.15), 0.5, 0.0),
            ("eq_rack_up", (0.17, 0.3, 0.58), 0.4, 0.5), ("eq_rack_beam", (0.96, 0.52, 0.1), 0.4, 0.3),
            ("eq_amr", (0.93, 0.93, 0.91), 0.35, 0.1), ("eq_red", (0.91, 0.31, 0.36), 0.4, 0.0),
            ("eq_pallet", (0.62, 0.47, 0.3), 0.8, 0.0), ("eq_carton", (0.74, 0.58, 0.4), 0.8, 0.0),
            ("eq_bag", (0.92, 0.92, 0.88), 0.8, 0.0), ("eq_table", (0.86, 0.86, 0.84), 0.5, 0.0),
            ("eq_mold", (0.45, 0.47, 0.5), 0.35, 0.8), ("eq_part", (0.95, 0.95, 0.95), 0.4, 0.0),
            ("eq_partition", (0.9, 0.91, 0.92), 0.6, 0.0), ("eq_door", (0.55, 0.57, 0.6), 0.4, 0.5),
            ("eq_link", (0.3, 0.32, 0.34), 0.4, 0.6), ("eq_roof", (0.84, 0.87, 0.9), 0.5, 0.2),
            ("zone_resin", (0.93, 0.85, 0.62), 0.8, 0.0), ("zone_mold", (0.82, 0.78, 0.9), 0.8, 0.0),
            ("zone_qc", (0.76, 0.86, 0.96), 0.8, 0.0), ("zone_agv", (0.97, 0.93, 0.62), 0.8, 0.0),
            ("zone_ship", (0.76, 0.9, 0.76), 0.8, 0.0), ("zone_in", (0.7, 0.88, 0.88), 0.8, 0.0),
            ("zone_util", (0.83, 0.83, 0.83), 0.8, 0.0), ("zone_cell", (0.9, 0.92, 0.9), 0.8, 0.0),
            ("line_yel", (0.97, 0.76, 0.08), 0.6, 0.0), ("line_grn", (0.2, 0.62, 0.32), 0.6, 0.0)):
        MATS[k] = mk_simple("布局_" + k, col, r, m)
    MATS["eq_glass"] = mk_glass("布局_玻璃隔断", (0.82, 0.9, 0.93), 0.1)
    MATS["eq_light"] = mk_simple("布局_检测光源", (1.0, 1.0, 1.0), 0.3, emit=(1.0, 0.98, 0.94), emit_s=6.0)


def cyl(mb, cx, cy, z0, z1, r, role, n=16):
    vs = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z0) for i in range(n)]
    vs += [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z1) for i in range(n)]
    fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    fs += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    mb.mesh(vs, fs, role)


def zone(mb, x0, y0, x1, y1, role):
    mb.box(x0, y0, ZF, x1, y1, ZF + 0.004, role)


def tote(mb, x, y, z, role="eq_tote", along_y=True):
    a, b = (0.2, 0.3) if along_y else (0.3, 0.2)
    mb.box(x - a, y - b, z, x + a, y + b, z + 0.28, role)


# ------------------------------------------------------------------ 注塑单元
MACH = {"S": (5.2, 1.5, 2.0), "M": (6.2, 1.7, 2.2)}       # 示意外形：长、宽、高（m）


def inj_cell(mb, wx, yc, kind, d, aisle_x):
    """wx：机尾（靠墙）x；d=+1 机头朝 +x；aisle_x：满箱缓存所在的主通道边线 x。坐标为世界坐标。"""
    L, Wd, H = MACH[kind]
    X = lambda a, b: tuple(sorted((wx + d * a, wx + d * b)))
    a, b = X(0, L)
    mb.box(a, yc - Wd / 2, ZF, b, yc + Wd / 2, 0.9, "eq_body")                       # 机座
    a, b = X(0.04 * L, 0.46 * L)
    mb.box(a, yc - 0.38, 0.9, b, yc + 0.38, 1.45, "eq_accent")                      # 射台
    cyl(mb, wx + d * 0.3 * L, yc, 1.45, 2.35, 0.3, "eq_steel")                      # 干燥料斗
    a, b = X(0.5 * L, 0.98 * L)
    mb.box(a, yc - Wd / 2 + 0.05, 0.9, b, yc + Wd / 2 - 0.05, H, "eq_body")         # 合模部
    mb.box(a, yc - Wd / 2 + 0.03, H - 0.14, b, yc + Wd / 2 - 0.03, H - 0.02, "eq_accent")
    a, b = X(0.56 * L, 0.92 * L)
    mb.box(a, yc - Wd / 2 - 0.02, 1.05, b, yc - Wd / 2 + 0.02, H - 0.2, "eq_glass")  # 安全门（操作侧）
    a, b = X(0.42 * L, 0.5 * L)
    mb.box(a, yc - Wd / 2 - 0.28, 0.9, b, yc - Wd / 2, 1.85, "eq_dark")             # 控制柜
    # 取件机械手（横走式，装在定模板上，伸向非操作侧落料区）
    xr = wx + d * 0.66 * L
    ly = yc + Wd / 2 + 0.55                                                        # 输送线中心
    mb.box(xr - 0.42, yc - 0.3, H, xr + 0.42, yc + 0.3, H + 0.08, "eq_robot")
    mb.box(xr - 0.14, yc - 0.3, H + 0.08, xr + 0.14, ly + 0.25, H + 0.34, "eq_robot")
    mb.box(xr - 0.32, ly - 0.2, H + 0.34, xr + 0.32, ly + 0.2, H + 0.62, "eq_robot")
    mb.box(xr - 0.05, ly - 0.05, 1.25, xr + 0.05, ly + 0.05, H + 0.36, "eq_steel")
    # 输送线：机械手落料点 → 视觉检测 → 剔除 → 自动装箱 → 满箱缓存
    x_end = aisle_x - d * 0.15
    a, b = sorted((xr - d * 0.5, x_end))
    mb.box(a, ly - 0.28, ZF, b, ly + 0.28, 0.74, "eq_frame")
    mb.box(a, ly - 0.25, 0.74, b, ly + 0.25, 0.8, "eq_belt")
    span = abs(x_end - (xr - d * 0.5))
    xv = xr - d * 0.5 + d * 0.38 * span
    mb.box(xv - 0.4, ly - 0.42, 0.8, xv + 0.4, ly + 0.42, 1.75, "eq_vision")       # 视觉检测暗箱
    mb.box(xv - 0.42, ly - 0.44, 1.75, xv + 0.42, ly + 0.44, 1.82, "eq_light")
    xn = xr - d * 0.5 + d * 0.6 * span
    mb.box(xn - 0.25, ly + 0.32, ZF, xn + 0.25, ly + 0.78, 0.62, "eq_ng")           # 不良品箱
    xb = x_end - d * 0.65
    a, b = sorted((xb - 0.55, xb + 0.55))
    mb.box(a, ly - 0.5, ZF, b, ly - 0.3, 1.6, "eq_frame")                          # 装箱机架
    mb.box(a, ly - 0.5, 1.4, b, ly + 0.5, 1.6, "eq_frame")
    tote(mb, xb, ly, 0.5, along_y=False)
    # 满箱缓存（辊道架，主通道一侧，AMR 来取）
    xs = aisle_x + d * 0.55
    a, b = sorted((xs - 0.5, xs + 0.5))
    mb.box(a, ly - 0.38, ZF, b, ly + 0.38, 0.62, "eq_frame")
    tote(mb, xs - 0.22, ly, 0.62, along_y=False)
    tote(mb, xs + 0.22, ly, 0.62, along_y=False)
    for k in ("注塑机", "取件机械手", "视觉检测站", "自动装箱机", "满箱缓存辊道"):
        eq_count(k)
    eq_count("注塑机（%s 型示意）" % ("120–160 t" if kind == "S" else "200–260 t"))


def amr(mb, x, y, yaw=0.0, load=True):
    a, b = (0.5, 0.33) if abs(math.cos(yaw)) > 0.5 else (0.33, 0.5)
    mb.box(x - a, y - b, ZF, x + a, y + b, 0.33, "eq_amr")
    mb.box(x - a - 0.01, y - b - 0.01, 0.12, x + a + 0.01, y + b + 0.01, 0.18, "eq_red")
    mb.box(x - a + 0.05, y - b + 0.05, 0.33, x + a - 0.05, y + b - 0.05, 0.43, "eq_dark")   # 辊道顶
    if load:
        tote(mb, x, y, 0.43, along_y=a < b)


# ------------------------------------------------------------------ 2栋：注塑车间
def hall_injection(mb):
    # 地面分区
    zone(mb, *W2(9.3, 0.4), *W2(17.7, 46.2), "zone_agv")                          # 中央主通道 / AGV
    zone(mb, *W2(9.3, 0.4), *W2(21.6, 3.5), "zone_agv")                           # 通往连廊
    zone(mb, *W2(0.6, 39.6), *W2(8.7, 46.0), "zone_resin")
    zone(mb, *W2(13.9, 46.5), *W2(18.5, 49.7), "zone_util")
    zone(mb, *W2(18.7, 46.5), *W2(26.6, 49.7), "zone_mold")
    zone(mb, *W2(22.0, 0.4), *W2(26.6, 10.2), "zone_qc")
    for x in (10.9, 16.1):                                                        # AGV 车道线
        a, b = W2(x - 0.05, 0.6), W2(x + 0.05, 45.8)
        mb.box(a[0], a[1], ZF + 0.004, b[0], b[1], ZF + 0.008, "line_yel")
    # 注塑机：西排（120–160 t 示意 ×10，第 1–5 跨），东排（第 2–6 跨，前 3 跨 200–260 t，后 2 跨 120–160 t）
    for k in range(1, 6):
        for off in (1.6, 5.15):
            yc = YB[k] + off
            x, y = W2(0.9, yc)
            inj_cell(mb, x, y, "S", +1, W2(9.25, 0)[0])
    for k in range(2, 7):
        for off in (1.6, 5.15):
            yc = YB[k] + off
            kind = "M" if k <= 4 else "S"
            x, y = W2(26.1, yc)
            inj_cell(mb, x, y, kind, -1, W2(17.75, 0)[0])
    # 中央供料管道（示意）：原料区 → 两排机台上方
    for lx in (2.9, 24.0):
        a, b = W2(lx - 0.05, 4.2), W2(lx + 0.05, 44.5)
        mb.box(a[0], a[1], 3.05, b[0], b[1], 3.13, "eq_steel")
    a, b = W2(2.9, 44.4), W2(24.0, 44.6)
    mb.box(a[0], a[1], 3.05, b[0], b[1], 3.13, "eq_steel")
    # 原料区：吨袋托盘 + 干燥机 + 中央真空上料站
    for (lx, ly) in ((1.3, 40.3), (2.7, 40.3), (1.3, 41.7), (2.7, 41.7)):
        x, y = W2(lx, ly)
        mb.box(x - 0.6, y - 0.5, ZF, x + 0.6, y + 0.5, 0.17, "eq_pallet")
        cyl(mb, x, y, 0.17, 1.25, 0.45, "eq_bag", 12)
    for lx in (5.2, 6.5, 7.8):
        x, y = W2(lx, 44.8)
        cyl(mb, x, y, ZF, 1.9, 0.45, "eq_steel")
        mb.box(x - 0.5, y - 0.5, ZF, x + 0.5, y + 0.5, 0.5, "eq_body")
    x0, y0 = W2(5.0, 40.2)
    mb.box(x0, y0, ZF, x0 + 2.4, y0 + 1.0, 1.6, "eq_body")
    mb.box(x0, y0 + 1.0, 1.2, x0 + 2.4, y0 + 1.04, 1.5, "eq_dark")
    eq_count("干燥机（示意）", 3)
    eq_count("中央供料系统", 1)
    # 粉碎 / 回料
    x, y = W2(10.6, 40.6)
    mb.box(x - 0.6, y - 0.5, ZF, x + 0.6, y + 0.5, 1.4, "eq_accent")
    eq_count("粉碎机", 1)
    # 空压机房（隔墙 + 2 台空压机 + 储气罐）
    pa, pb = W2(13.9, 46.5), W2(18.5, 49.7)
    mb.box(pb[0] - 0.1, pa[1], ZF, pb[0], pb[1], 3.0, "eq_partition")
    mb.box(pa[0], pa[1], ZF, pb[0] - 1.3, pa[1] + 0.1, 3.0, "eq_partition")
    for lx in (14.8, 16.6):
        x, y = W2(lx, 48.6)
        mb.box(x - 0.7, y - 0.5, ZF, x + 0.7, y + 0.5, 1.5, "eq_accent")
    x, y = W2(17.8, 47.4)
    cyl(mb, x, y, ZF, 2.0, 0.35, "eq_steel")
    eq_count("空压机（示意）", 2)
    # 模具区：模具架 + 维修台
    for lx in (19.6, 23.4):
        x, y = W2(lx, 49.0)
        mb.box(x - 1.5, y - 0.45, ZF, x + 1.5, y + 0.45, 0.08, "eq_rack_beam")
        for zz in (0.08, 0.9, 1.7):
            mb.box(x - 1.5, y - 0.45, zz, x + 1.5, y + 0.45, zz + 0.06, "eq_rack_beam")
            for i in range(3):
                mx = x - 1.0 + i * 1.0
                mb.box(mx - 0.32, y - 0.3, zz + 0.06, mx + 0.32, y + 0.3, zz + 0.5, "eq_mold")
        for dx in (-1.5, 1.5):
            mb.box(x + dx - 0.04, y - 0.45, ZF, x + dx + 0.04, y + 0.45, 2.3, "eq_rack_up")
    x, y = W2(21.5, 47.2)
    mb.box(x - 0.9, y - 0.4, ZF, x + 0.9, y + 0.4, 0.9, "eq_table")
    eq_count("模具架", 2)
    # 品质检验室（玻璃隔断）
    a, b = W2(22.0, 0.4), W2(26.6, 10.2)
    mb.box(a[0], a[1], ZF, a[0] + 0.06, W2(0, 8.4)[1], 3.0, "eq_glass")          # 西墙，8.4–9.4 留门
    mb.box(a[0], W2(0, 9.4)[1], ZF, a[0] + 0.06, b[1], 3.0, "eq_glass")
    mb.box(a[0], b[1] - 0.06, ZF, b[0], b[1], 3.0, "eq_glass")
    for (lx, ly, w, dpt) in ((24.2, 2.0, 1.6, 0.8), (24.2, 5.0, 1.6, 0.8), (24.6, 8.4, 1.2, 1.0)):
        x, y = W2(lx, ly)
        mb.box(x - w / 2, y - dpt / 2, ZF, x + w / 2, y + dpt / 2, 0.8 if ly < 8 else 1.3, "eq_table")
    eq_count("品质检验室（三次元 / 检具 / 视觉标定）", 1)
    # AMR 充电 + 成品缓存
    for ly in (0.9, 1.8, 2.7):
        x, y = W2(9.7, ly)
        mb.box(x - 0.2, y - 0.25, ZF, x + 0.2, y + 0.25, 0.5, "eq_dark")
        amr(mb, x + 0.75, y, 0.0, load=False)
    x0, y0 = W2(11.2, 0.4)
    mb.box(x0, y0, ZF, x0 + 3.2, y0 + 0.9, 0.6, "eq_frame")
    for i in range(6):
        tote(mb, x0 + 0.3 + i * 0.5, y0 + 0.45, 0.6, along_y=True)
    eq_count("AMR 充电桩", 3)
    # 主通道上的 AMR
    for (lx, ly, yw) in ((12.0, 14.0, math.pi / 2), (15.0, 27.0, -math.pi / 2), (12.0, 33.5, math.pi / 2)):
        x, y = W2(lx, ly)
        amr(mb, x, y, yw)
    # 室外：冷却塔、冷水机组（2栋 东侧与围墙之间）
    for yy in (68.5, 73.5):
        cyl(mb, 27.0, yy, 0.0, 0.6, 1.3, "eq_body", 20)
        cyl(mb, 27.0, yy, 0.6, 3.2, 1.25, "eq_accent", 20)
    mb.box(26.2, 62.0, 0.0, 27.8, 65.2, 2.0, "eq_body")
    eq_count("冷却塔（室外）", 2)
    eq_count("冷水机组（室外）", 1)

    # 标注
    P2 = "2栋"
    for plan in (P2, "site"):
        lab(plan, *W2(4.6, 22.0), "注塑区 · 西排 10 台（120–160 t 示意）")
        lab(plan, *W2(22.4, 28.0), "注塑区 · 东排 10 台（6 台 200–260 t + 4 台 120–160 t 示意）")
        lab(plan, *W2(13.5, 21.0), "主通道 / AMR 车道")
    lab(P2, *W2(4.6, 43.0), "原料区 + 中央供料（干燥、真空上料）")
    lab(P2, *W2(10.8, 42.0), "粉碎 / 回料")
    lab(P2, *W2(16.2, 48.1), "空压机房")
    lab(P2, *W2(22.7, 47.8), "模具区")
    lab(P2, *W2(24.3, 6.5), "品质检验室")
    lab(P2, *W2(10.4, 3.2), "AMR 充电")
    lab(P2, *W2(12.8, 1.9), "成品缓存")
    lab(P2, *W2(4.6, 1.9), "楼梯（现有）")
    lab(P2, *W2(5.0, 48.1), "楼梯（现有）")
    lab(P2, *W2(11.6, 48.1), "货梯（现有）")
    lab(P2, -6.5, 72.8, "装卸口：原料进", 0)
    lab(P2, 29.8, 71.0, "冷却塔 / 冷水机（室外）", 0)
    lab(P2, 29.6, 78.3, "模具进出", 0)
    lab(P2, *W2(13.5, 34.5), "单机流程：注塑 → 机械手取件 → 视觉检测 → 不良剔除 → 自动装箱 → 满箱缓存 → AMR 取走", 0)
    lab(P2, 17.6, 27.5, "AGV 连廊 → 1栋", 0)


# ------------------------------------------------------------------ 1栋：机器人仓储
RACK_X = (3, 6, 9, 12, 15, 18, 21, 24)
RACK_Y = ((11.1, 24.0), (26.0, 38.9))
# 9 层：箱顶最高约 3.43 m。GB 50084-2017 表 7.1.8，普通喷头溅水盘距储物顶面 ≥ 0.45 m；净高约 4.0 m、溅水盘约 3.9 m 时
# 储物顶面 ≤ 约 3.45 m（见 参考资料/research_storage_agv.md）。净高、喷淋标高实测后再调整层数
LEVELS = [0.3 + 0.35 * i for i in range(9)]


def storage_hall(mb):
    rng = random.Random(5)
    # 分区
    zone(mb, *W1(13.9, 46.5), *W1(26.6, 49.7), "zone_in")
    zone(mb, *W1(9.3, 39.6), *W1(17.7, 46.4), "zone_agv")
    zone(mb, *W1(0.6, 39.6), *W1(8.7, 46.0), "zone_ship")
    zone(mb, *W1(0.6, 4.0), *W1(8.7, 10.4), "zone_ship")
    zone(mb, *W1(18.6, 4.0), *W1(26.6, 10.4), "zone_util")
    zone(mb, *W1(9.4, 4.0), *W1(18.3, 10.9), "zone_cell")
    zone(mb, *W1(9.4, 0.4), *W1(26.6, 3.4), "zone_util")
    positions = 0
    for cx in RACK_X:
        for (y0, y1) in RACK_Y:
            a0, b0 = W1(cx - 0.65, y0)
            a1, b1 = W1(cx + 0.65, y1)
            # 立柱
            ys = [y0 + 2.0 * i for i in range(int((y1 - y0) / 2.0) + 1)] + [y1]
            for yy in ys:
                for xx in (cx - 0.63, cx, cx + 0.63):
                    p = W1(xx, yy)
                    mb.box(p[0] - 0.035, p[1] - 0.035, ZF, p[0] + 0.035, p[1] + 0.035, 3.85, "eq_rack_up")
            # 层梁 + 周转箱
            npos = int((y1 - y0) / 0.5)
            for z in LEVELS:
                for side in (-1, 1):
                    xf = cx + side * 0.62
                    p, q = W1(xf - 0.025, y0), W1(xf + 0.025, y1)
                    mb.box(p[0], p[1], z - 0.06, q[0], q[1], z, "eq_rack_beam")
                    for i in range(npos):
                        positions += 1
                        if rng.random() < 0.78:
                            tx, ty = W1(cx + side * 0.33, y0 + 0.25 + i * 0.5)
                            mb.box(tx - 0.3, ty - 0.2, z, tx + 0.3, ty + 0.2, z + 0.28, "eq_tote")
    LAY["rack_positions"] = positions
    eq_count("周转箱货架（双面排）", len(RACK_X))
    # 箱式机器人（ACR）
    for (lx, ly) in ((4.5, 18.0), (7.5, 30.0), (10.5, 14.5), (13.5, 34.0), (19.5, 21.0), (22.5, 31.0)):
        x, y = W1(lx, ly)
        mb.box(x - 0.4, y - 0.55, ZF, x + 0.4, y + 0.55, 0.32, "eq_amr")
        mb.box(x - 0.41, y - 0.56, 0.1, x + 0.41, y + 0.56, 0.16, "eq_red")
        mb.box(x - 0.08, y - 0.4, 0.32, x + 0.08, y - 0.28, 3.9, "eq_frame")
        mb.box(x - 0.08, y + 0.28, 0.32, x + 0.08, y + 0.4, 3.9, "eq_frame")
        for z in (0.9, 1.6, 2.3):
            mb.box(x - 0.32, y - 0.25, z, x + 0.32, y + 0.25, z + 0.04, "eq_frame")
            tote(mb, x, y, z + 0.04, along_y=False)
    eq_count("箱式仓储机器人（ACR，示意）", 6)
    # 入库口：连廊进来 → 辊道输送线 → 机器人取箱
    a, b = W1(13.9, 46.7), W1(21.6, 47.6)
    mb.box(a[0], a[1], ZF, b[0], b[1], 0.7, "eq_frame")
    mb.box(a[0], a[1] + 0.05, 0.7, b[0], b[1] - 0.05, 0.76, "eq_belt")
    for i in range(7):
        tx, ty = W1(14.5 + i * 1.0, 47.15)
        tote(mb, tx, ty, 0.76, along_y=False)
    for lx in (14.4, 21.1):
        x, y = W1(lx, 46.3)
        mb.box(x - 0.5, y - 0.5, ZF, x + 0.5, y + 0.4, 1.2, "eq_frame")
    eq_count("入库输送线", 1)
    # 空箱回收
    for i in range(3):
        for j in range(5):
            tx, ty = W1(23.0 + i * 0.7, 48.0 + (j % 2) * 0.9)
            for k in range(4):
                tote(mb, tx, ty, ZF + k * 0.28, along_y=True)
    # 收货区（外购件、包材）
    for (lx, ly) in ((1.8, 41.0), (3.4, 41.0), (5.0, 41.0), (1.8, 43.6), (3.4, 43.6)):
        x, y = W1(lx, ly)
        mb.box(x - 0.6, y - 0.5, ZF, x + 0.6, y + 0.5, 0.17, "eq_pallet")
        mb.box(x - 0.55, y - 0.45, 0.17, x + 0.55, y + 0.45, 1.1, "eq_carton")
    # 拣选 / 打包工作站 ×3（机器人送箱到人）
    for lx in (11.0, 14.0, 17.0):
        x, y = W1(lx, 6.0)
        mb.box(x - 0.9, y - 0.45, ZF, x + 0.9, y + 0.45, 0.9, "eq_table")
        mb.box(x - 0.9, y + 0.45, ZF, x + 0.9, y + 1.25, 1.25, "eq_frame")
        tote(mb, x - 0.45, y + 0.85, 1.25, along_y=False)
        tote(mb, x + 0.45, y + 0.85, 1.25, along_y=False)
        mb.box(x - 0.35, y - 0.05, 0.9, x + 0.35, y + 0.0, 1.35, "eq_dark")
    eq_count("拣选 / 打包工作站", 3)
    # 发货区：托盘 + 打包台
    for (lx, ly) in ((1.8, 5.0), (3.4, 5.0), (5.0, 5.0), (1.8, 8.8), (3.4, 8.8), (5.0, 8.8)):
        x, y = W1(lx, ly)
        mb.box(x - 0.6, y - 0.5, ZF, x + 0.6, y + 0.5, 0.17, "eq_pallet")
        mb.box(x - 0.55, y - 0.45, 0.17, x + 0.55, y + 0.45, 1.3, "eq_carton")
    x, y = W1(7.3, 7.0)
    mb.box(x - 0.6, y - 1.2, ZF, x + 0.6, y + 1.2, 0.85, "eq_table")
    # 包材 / 空箱
    for (lx, ly) in ((20.0, 5.5), (21.6, 5.5), (23.2, 5.5), (20.0, 8.6), (21.6, 8.6)):
        x, y = W1(lx, ly)
        mb.box(x - 0.6, y - 0.5, ZF, x + 0.6, y + 0.5, 0.17, "eq_pallet")
        mb.box(x - 0.55, y - 0.45, 0.17, x + 0.55, y + 0.45, 1.0, "eq_carton")
    # 南侧：中控室、ACR 充电维护、AMR 充电、配电房（待核实）
    a, b = W1(9.4, 0.4), W1(14.0, 3.4)
    mb.box(b[0] - 0.06, a[1], ZF, b[0], b[1], 3.0, "eq_glass")
    mb.box(a[0], b[1] - 0.06, ZF, b[0] - 1.2, b[1], 3.0, "eq_glass")
    x, y = W1(11.6, 1.6)
    mb.box(x - 1.2, y - 0.4, ZF, x + 1.2, y + 0.4, 0.75, "eq_table")
    for lx in (14.8, 16.0, 17.2):
        x, y = W1(lx, 0.8)
        mb.box(x - 0.25, y - 0.2, ZF, x + 0.25, y + 0.2, 0.6, "eq_dark")
    for lx in (19.0, 20.4, 21.8):
        x, y = W1(lx, 0.8)
        mb.box(x - 0.2, y - 0.2, ZF, x + 0.2, y + 0.2, 0.5, "eq_dark")
        amr(mb, x, y + 0.75, math.pi / 2, load=False)
    a, b = W1(22.4, 0.4), W1(26.6, 3.4)
    mb.box(a[0], b[1] - 0.1, ZF, b[0], b[1], 3.0, "eq_partition")
    mb.box(a[0], a[1], ZF, a[0] + 0.1, b[1] - 1.2, 3.0, "eq_partition")
    eq_count("中控室（WMS / WCS 服务器）", 1)
    eq_count("ACR 充电桩", 3)
    eq_count("AMR 充电桩", 3)
    # 入库口前 AMR
    for (lx, ly, yw) in ((16.6, 48.6, math.pi / 2), (18.6, 44.0, math.pi / 2)):
        x, y = W1(lx, ly)
        amr(mb, x, y, yw)

    P1 = "1栋"
    for plan in (P1, "site"):
        lab(plan, *W1(13.5, 17.5), "机器人货架区（8 排双面，约 %d 箱位示意）" % (positions // 100 * 100))
        lab(plan, *W1(14.0, 7.0), "拣选 / 打包工作站 ×3")
        lab(plan, *W1(4.6, 7.2), "发货区（托盘暂存）")
    lab(P1, *W1(13.5, 25.0), "横向通道")
    lab(P1, *W1(17.6, 48.9), "入库口（输送线）")
    lab(P1, *W1(23.9, 46.0), "空箱回收")
    lab(P1, *W1(13.5, 43.0), "机器人取放区")
    lab(P1, *W1(4.6, 42.8), "收货区（外购件、包材）")
    lab(P1, *W1(22.6, 7.2), "包材 / 空箱")
    lab(P1, *W1(11.7, 2.4), "中控室")
    lab(P1, *W1(16.0, 2.4), "ACR 充电维护")
    lab(P1, *W1(20.4, 2.6), "AMR 充电")
    lab(P1, *W1(24.5, 1.9), "配电房（待核实）")
    lab(P1, *W1(4.6, 1.9), "楼梯（现有）")
    lab(P1, *W1(5.0, 48.1), "楼梯（现有）")
    lab(P1, *W1(11.6, 48.1), "货梯（现有）")
    lab(P1, -6.0, -22.8, "装卸口：发货", 0)
    lab(P1, -6.0, 12.9, "装卸口：收货", 0)
    lab(P1, 17.6, 22.5, "AGV 连廊 ← 2栋", 0)


# ------------------------------------------------------------------ 连廊
def link_corridor(mb, mbroof):
    x0, x1 = LINK_X
    y0, y1 = 20.0, 30.0
    mb.box(x0, y0, -0.02, x1, y1, 0.03, "eq_partition")
    for xx in (x0, x1):
        yy = y0
        while yy <= y1 + 1e-6:
            mb.box(xx - 0.1, yy - 0.1, ZF, xx + 0.1, yy + 0.1, 3.7, "eq_link")
            yy += 2.5
        mb.box(xx - 0.02, y0, 0.3, xx + 0.02, y1, 3.5, "eq_glass")
    mbroof.box(x0 - 0.3, y0, 3.7, x1 + 0.3, y1, 3.85, "eq_roof")
    mbroof.box(x0 - 0.3, y0, 3.55, x0 - 0.15, y1, 3.85, "eq_link")
    mbroof.box(x1 + 0.15, y0, 3.55, x1 + 0.3, y1, 3.85, "eq_link")
    # 两端防火卷帘箱
    for (ya, yb) in ((19.6, 20.0), (30.0, 30.4)):
        mb.box(x0, ya, 3.6, x1, yb, 4.1, "eq_door")
    for (lx, ly, yw, ld) in ((16.6, 23.5, math.pi / 2, True), (18.6, 26.5, -math.pi / 2, False)):
        amr(mb, lx, ly, yw, load=ld)
    eq_count("AGV 连廊（约 4 m 宽 × 10 m 长）", 1)
    eq_count("防火卷帘（连廊两端）", 2)
    eq_count("搬运 AMR（辊道式，示意）", 7)


# ------------------------------------------------------------------ 物流线
def flows():
    arrow("raw", [(-48, 60), (-30, 60), (-14, 66), (-8, 72.8), (-2.2, 72.8), (3.0, 72.8)], ("site", "2栋"))
    arrow("raw", [(3.0, 73.6), (3.0, 74.4), (10.0, 74.4), (22.0, 74.4)], ("2栋",))
    arrow("product", [(11.5, 70.0), (11.5, 34.0), (14.5, 32.0), (16.6, 31.0), (16.6, 17.0), (16.6, 16.0)], ("site", "2栋", "1栋"))
    arrow("product", [(15.0, 16.5), (13.5, 12.0), (13.5, 8.0)], ("site", "1栋"))
    arrow("ship", [(13.5, -21.0), (13.5, -23.0), (8.5, -23.0), (2.0, -22.8), (-2.0, -22.8), (-14.0, -26.0), (-36.0, -30.0), (-50.0, -30.0)], ("site", "1栋"))
    arrow("empty", [(18.6, 17.0), (18.6, 31.0), (16.5, 33.5), (15.5, 40.0)], ("site", "2栋", "1栋"))
    arrow("mold", [(28.0, 78.3), (25.2, 78.3), (21.0, 78.0)], ("2栋",))
    arrow("raw", [(-8.0, 13.0), (-1.5, 13.0), (3.0, 13.0)], ("site", "1栋"))


# ------------------------------------------------------------------ 剖切与渲染
def make_cutaway(z=3.5):
    pairs = []
    for ob in list(bpy.data.objects):
        if ob.type != "MESH" or not (ob.name.startswith("1栋_") or ob.name.startswith("2栋_")):
            continue
        me = ob.data.copy()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z),
                               plane_no=(0, 0, 1), clear_outer=True)
        bm.to_mesh(me)
        bm.free()
        nob = bpy.data.objects.new(ob.name + "_剖切", me)
        nob.location = ob.location
        nob["roles"] = ob["roles"]
        for c in ob.users_collection:
            c.objects.link(nob)
        nob.hide_render = True
        pairs.append((ob, nob))
    return pairs


def set_cut(pairs, on, roof):
    for ob, nob in pairs:
        ob.hide_render = on
        nob.hide_render = not on
    roof.hide_render = on
    for ob in bpy.data.objects:                      # 立面上的高处文字、标识在剖切图里隐藏
        if ob.name.startswith("标识") or ob.type == "FONT":
            bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            if min(v.z for v in bb) > 3.0:
                ob.hide_render = on


def lamps_on(on):
    for ob in bpy.data.objects:
        if "roles" not in ob.keys() or ob.type != "MESH":
            continue
        roles = json.loads(ob["roles"])
        for i, r in enumerate(roles):
            if r == "lamp_tube" and i < len(ob.data.materials):
                ob.data.materials[i] = MATS["tube_on" if on else "lamp"]


def render_layout():
    os.makedirs(LAY_DIR, exist_ok=True)
    sc = bpy.context.scene
    apply_state("eco")
    cam = camera()
    sun = bpy.data.objects.get("太阳")
    sun_rot = sun.rotation_euler.copy()
    pairs = make_cutaway(3.5)
    roof = bpy.data.objects.get("连廊_屋面")
    # ---- 平面图（正交俯视，剖切 3.5 m，太阳调高减少阴影）
    sun.rotation_euler = (-Vector((-0.22, -0.3, 0.93)).normalized()).to_track_quat("-Z", "Y").to_euler()
    set_cut(pairs, True, roof)
    cam.data.type = "ORTHO"
    PLANS = {"2栋": (11.5, 55.0, 64.0, (2000, 3000)), "1栋": (13.5, -5.0, 64.0, (2000, 3000)),
             "site": (-4.0, 25.0, 132.0, (2200, 3300))}
    for name, (cx, cy, scale, res) in PLANS.items():
        if VIEWS_SEL and name not in VIEWS_SEL:
            continue
        cam.location = (cx, cy, 120.0)
        cam.rotation_euler = (0, 0, 0)
        cam.data.ortho_scale = scale
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = PCT
        sc.render.filepath = os.path.join(LAY_DIR, "平面_%s_raw.png" % name)
        bpy.ops.render.render(write_still=True)
        print("saved", sc.render.filepath)
        LAY["plans"][name] = {"cx": cx, "cy": cy, "scale": scale, "res": list(res)}
    # ---- 剖切鸟瞰
    cam.data.type = "PERSP"
    sun.rotation_euler = sun_rot
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    AERIAL = {
        "鸟瞰_2栋注塑车间": ((-30.0, 22.0, 40.0), (12.0, 58.0, 0.0), 26),
        "鸟瞰_1栋机器人仓储": ((-38.0, -50.0, 44.0), (13.0, -4.0, 0.0), 26),
        "鸟瞰_两栋与连廊": ((-48.0, -42.0, 70.0), (11.0, 26.0, 0.0), 24),
    }
    for name, (loc, look, lens) in AERIAL.items():
        if VIEWS_SEL and name not in VIEWS_SEL:
            continue
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        sc.render.filepath = os.path.join(LAY_DIR, "%s.png" % name)
        bpy.ops.render.render(write_still=True)
        print("saved", sc.render.filepath)
    # ---- 室内人视（不剖切，开灯）
    set_cut(pairs, False, roof)
    lamps_on(True)
    sc.view_settings.exposure = 0.7
    INTERIOR = {
        "室内_注塑车间主通道": ((11.5, 35.6, 1.7), (11.5, 75.0, 1.5), 18),
        "室内_仓储货架通道": ((10.5, -19.6, 1.9), (10.5, 20.0, 1.7), 20),
        "室内_入库口与连廊": ((15.0, 10.5, 1.7), (18.0, 40.0, 1.9), 20),
    }
    for name, (loc, look, lens) in INTERIOR.items():
        if VIEWS_SEL and name not in VIEWS_SEL:
            continue
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        sc.render.filepath = os.path.join(LAY_DIR, "%s.png" % name)
        bpy.ops.render.render(write_still=True)
        print("saved", sc.render.filepath)
    lamps_on(False)
    sc.view_settings.exposure = 0.0
    with open(os.path.join(MODEL_DIR, "布局参数.json"), "w", encoding="utf-8") as f:
        json.dump(LAY, f, ensure_ascii=False, indent=1)
    print("layout json saved")


def build_layout():
    lay_materials()
    C = coll("生产布局")
    mb, mbroof = MB(), MB()
    hall_injection(mb)
    storage_hall(mb)
    link_corridor(mb, mbroof)
    mb.build("生产布局_设备", C, merge=False)
    mbroof.build("连廊_屋面", C, merge=False)
    flows()


if "layout" in ACT:
    build_layout()
    if True:                                         # 每次都存一份布局模型
        apply_state("eco")
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODEL_DIR, "稔田厂区_生产布局初稿.blend"), compress=True, copy=True)
    render_layout()
