# -*- coding: utf-8 -*-
"""稔田厂区 · 生产布局（2026-10-30 按 1幢消防图重排）：26栋1F 科孚注塑车间、28栋1F 仓库（智能仓储），两栋之间 Z 形 AGV 连廊。
布局和无人仓储系统同源（无人仓储系统/server/src/layout/layout.ts → _wms_layout_data.py 的 WMS），26栋机台来自 layout_26.py 的 fire()。
楼栋对应（2026-10-29 确认）：26栋 = 模型 1栋（靠 G107 大门，消防图那栋），28栋 = 模型 2栋。

用法（拼在 build_campus.py、factory_layout.py 后面执行；Blender 读不了 DLP 加密文件，用管道）：
  node 模型/export_wms_layout.mjs
  cd 模型 && cat build_campus.py factory_layout.py _wms_layout_data.py factory_layout_v2.py | RT_LINK=2 RT_ACT=build,layout2 \
      blender -b --factory-startup --python-expr "import sys;exec(sys.stdin.buffer.read().decode('utf-8'))"
输出：效果图/生产布局v2/*.png、模型/布局参数v2.json（标注脚本 make_layout_plans_v2.py 用）、模型/稔田厂区_生产布局v2.blend
"""
LAY_DIR = os.path.join(IMG_DIR, "生产布局v2")
LAY = {"labels": [], "arrows": [], "plans": {}, "equipment": {}}
WHO = WMS["WH"]
W28 = lambda lx, ly: (lx + WHO["ox"], ly + WHO["oy"])        # 28栋（模型 2栋）局部 → 世界
P28 = "28栋"
P26 = "26栋"



def wtxt(q):
    """通道宽度标签后缀：矩形的短边。"""
    return " · 宽 %.1f m" % min(q[2] - q[0], q[3] - q[1])

def v2_materials():
    # 11-16 的 29 台清单多了百赞立式、预留（以后增加的位置）、新购（扩产的 180T）三种「品牌」；没列到的品牌在 cell2 里退回灰色
    for k, hexc in (("brand_住友", "2F5DA8"), ("brand_日精", "2E8B57"), ("brand_震雄", "0F8A96"), ("brand_科腾", "E07A1F"),
                    ("brand_百赞立式", "7A5BB5"), ("brand_预留", "9AA0A6"), ("brand_新购", "D98A1F"), ("brand_其它", "8A9096")):
        r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4))
        MATS[k] = mk_simple("布局_" + k, (r, g, b), 0.4, 0.2)
    for k, col in (("zone_visit", (0.78, 0.9, 0.76)), ("zone_room", (0.9, 0.9, 0.88)), ("zone_store", (0.86, 0.82, 0.92)),
                   ("zone_recv", (0.95, 0.86, 0.62)), ("zone_walk", (0.97, 0.93, 0.7))):
        MATS[k] = mk_simple("布局_" + k, col, 0.8, 0.0)
    MATS["eq_pipe"] = mk_simple("布局_供料管道", (0.18, 0.55, 0.5), 0.45, 0.3)   # 11-17 26栋中央供料管道（建议，示意；同 scene.ts 的 pipe）
    for z in WMS.get("CAT_ZONES") or []:           # 11-10 货架按物料类别分区：每一类一种地面颜色（同 layout.ts CAT_ZONES 的 color，换成线性值）
        MATS["cat_" + z["key"]] = mk_simple("布局_类别_" + z["key"], tuple((int(z["color"][i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)), 0.85, 0.0)


def subtract(a, b, cuts):
    segs = [(a, b)]
    for c0, c1 in cuts:
        out = []
        for s0, s1 in segs:
            if c1 <= s0 + 1e-6 or c0 >= s1 - 1e-6:
                out.append((s0, s1))
                continue
            if c0 > s0:
                out.append((s0, c0))
            if c1 < s1:
                out.append((c1, s1))
        segs = out
    return [(s0, s1) for s0, s1 in segs if s1 - s0 > 0.05]


def wall_segments(rects, doors, inner):
    """隔墙：矩形四边去掉贴外墙的、同一房间其他矩形共用的、门洞（同 scene.ts 的 wallSegments）"""
    eq = lambda p, q: abs(p - q) < 0.02
    out = []
    for i, r in enumerate(rects):
        for h, at, a, b in ((True, r[1], r[0], r[2]), (True, r[3], r[0], r[2]), (False, r[0], r[1], r[3]), (False, r[2], r[1], r[3])):
            if (h and (abs(at - inner[1]) < 0.8 or abs(at - inner[3]) < 0.8)) or (not h and (abs(at - inner[0]) < 0.8 or abs(at - inner[2]) < 0.8)):
                continue
            cuts = []
            for j, q in enumerate(rects):
                if j == i:
                    continue
                if h and (eq(q[1], at) or eq(q[3], at)):
                    cuts.append((q[0], q[2]))
                if not h and (eq(q[0], at) or eq(q[2], at)):
                    cuts.append((q[1], q[3]))
            for d in doors:
                if h and eq(d[1], at) and eq(d[3], at):
                    cuts.append((d[0], d[2]))
                if not h and eq(d[0], at) and eq(d[2], at):
                    cuts.append((d[1], d[3]))
            for s0, s1 in subtract(a, b, cuts):
                out.append((s0, at, s1, at) if h else (at, s0, at, s1))
    return out


def partitions(mb, rects, doors, inner, h=3.0):
    for x0, y0, x1, y1 in wall_segments(rects, doors, inner):
        mb.box(x0 - 0.06, y0 - 0.06, ZF, x1 + 0.06, y1 + 0.06, h, "eq_partition")


def cage(mb, rects, doors, inner, h=2.0):
    """可上锁围网（11-09 退货区、不合格品区拆隔墙后）：钢立柱约 1.5 m 一根 + 顶横杆 + 网片（用玻璃隔断材质示意），门洞留围网门"""
    for x0, y0, x1, y1 in wall_segments(rects, doors, inner):
        mb.box(x0 - 0.02, y0 - 0.02, ZF + 0.1, x1 + 0.02, y1 + 0.02, h - 0.05, "eq_glass")
        mb.box(x0 - 0.04, y0 - 0.04, h - 0.06, x1 + 0.04, y1 + 0.04, h, "eq_frame")
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(round(L / 1.5)))
        for i in range(n + 1):
            px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            mb.box(px - 0.04, py - 0.04, ZF, px + 0.04, py + 0.04, h, "eq_frame")


def outline(mb, r, role, t=0.06):
    for bx in ((r[0], r[1], r[2], r[1] + t), (r[0], r[3] - t, r[2], r[3]), (r[0], r[1], r[0] + t, r[3]), (r[2] - t, r[1], r[2], r[3])):
        mb.box(bx[0], bx[1], ZF, bx[2], bx[3], ZF + 0.008, role)


def ctr(r):
    return (r[0] + r[2]) / 2, (r[1] + r[3]) / 2


def zone_of(name, kind):
    """先按名字找（11-21 有了两条 aisle：东侧通道、物流通道，按类型会取到第一条），找不到再按类型"""
    for z in WMS["ZONES26"]:
        if z["name"] == name:
            return z["rect"]
    for z in WMS["ZONES26"]:
        if z["kind"] == kind:
            return z["rect"]
    return None


# ------------------------------------------------------------------ 注塑单元（按仓储系统的 CellGeo，世界坐标）
def cell2(mb, g):
    Ln, Wd, H, wx, d, yc, ly = g["L"], g["W"], g["H"], g["wx"], g["d"], g["yc"], g["ly"]
    sg = 1 if ly > yc else -1
    op = -sg                                                                       # 操作侧在输送线对面
    X = lambda a, b: tuple(sorted((wx + d * a, wx + d * b)))
    brand = "brand_" + g["brand"] if "brand_" + g["brand"] in MATS else "brand_其它"
    if "立式" in g["brand"]:
        # 11-19 立式机（百赞 80T）原来套用卧式机画法、被压成很短的卧式机 → 底座 + 后立柱 + 顶上锁模头和料斗 + 前面滑台
        a, b = X(0, Ln)
        mb.box(a, yc - Wd / 2, ZF, b, yc + Wd / 2, 1.0, "eq_body")                    # 底座
        a, b = X(0.35 * Ln, 0.98 * Ln)
        mb.box(a, yc - Wd / 2 + 0.1, 1.0, b, yc + Wd / 2 - 0.1, 1.05, "eq_steel")     # 滑台
        a, b = X(0.52 * Ln, 0.82 * Ln)
        mb.box(a, yc - Wd / 2 + 0.25, 1.05, b, yc + Wd / 2 - 0.25, 1.45, brand)       # 下模
        a, b = X(0, 0.3 * Ln)
        mb.box(a, yc - Wd / 2 + 0.05, 1.0, b, yc + Wd / 2 - 0.05, H, "eq_body")       # 后立柱
        a, b = X(0, 0.86 * Ln)
        mb.box(a, yc - Wd / 2 + 0.1, H - 0.55, b, yc + Wd / 2 - 0.1, H, brand)        # 锁模头
        for ax in (0.45, 0.86):
            for oy in (-(Wd / 2 - 0.22), Wd / 2 - 0.22):
                cyl(mb, wx + d * ax * Ln, yc + oy, 1.05, H - 0.55, 0.04, "eq_steel")  # 拉杆
        cyl(mb, wx + d * 0.66 * Ln, yc, 1.65, H - 0.55, 0.11, "eq_steel")             # 锁模油缸
        a, b = X(0.5 * Ln, 0.84 * Ln)
        mb.box(a, yc - Wd / 2 + 0.25, 1.5, b, yc + Wd / 2 - 0.25, 1.65, "eq_body")    # 上模板
        cyl(mb, wx + d * 0.3 * Ln, yc, H, H + 0.45, 0.22, "eq_steel")                 # 料斗
        y_op = yc + op * Wd / 2
        a, b = X(0.38 * Ln, 0.96 * Ln)
        mb.box(a, min(y_op, y_op + op * 0.04), 1.05, b, max(y_op, y_op + op * 0.04), H - 0.6, "eq_glass")
        a, b = X(0, 0.3 * Ln)
        mb.box(a, min(y_op, y_op + op * 0.28), 0.9, b, max(y_op, y_op + op * 0.28), 1.85, "eq_dark")
    else:
        _cell2_horizontal(mb, g, Ln, Wd, H, wx, d, yc, op, X, brand)
    _cell2_auto(mb, g, Ln, Wd, H, wx, d, yc, ly, sg, op)


def _cell2_horizontal(mb, g, Ln, Wd, H, wx, d, yc, op, X, brand):
    a, b = X(0, Ln)
    mb.box(a, yc - Wd / 2, ZF, b, yc + Wd / 2, 0.9, "eq_body")                       # 机座
    a, b = X(0.04 * Ln, 0.46 * Ln)
    mb.box(a, yc - 0.38, 0.9, b, yc + 0.38, 1.45, brand)                            # 射台（品牌色）
    cyl(mb, wx + d * 0.3 * Ln, yc, 1.45, min(H, 2.35), 0.28, "eq_steel")            # 干燥料斗
    a, b = X(0.5 * Ln, 0.98 * Ln)
    mb.box(a, yc - Wd / 2 + 0.05, 0.9, b, yc + Wd / 2 - 0.05, H, "eq_body")         # 合模部
    mb.box(a, yc - Wd / 2 + 0.03, H - 0.14, b, yc + Wd / 2 - 0.03, H - 0.02, brand)
    a, b = X(0.56 * Ln, 0.92 * Ln)
    y_op = yc + op * Wd / 2
    mb.box(a, min(y_op, y_op + op * 0.04), 1.05, b, max(y_op, y_op + op * 0.04), H - 0.2, "eq_glass")   # 安全门
    a, b = X(0.42 * Ln, 0.5 * Ln)
    mb.box(a, min(y_op, y_op + op * 0.28), 0.9, b, max(y_op, y_op + op * 0.28), 1.85, "eq_dark")        # 控制柜


def _cell2_auto(mb, g, Ln, Wd, H, wx, d, yc, ly, sg, op):
    # 取件机械手：横梁从机身中线伸到输送线上方
    xr = g["xr"]
    y_lo, y_hi = min(yc, ly) - 0.3, max(yc, ly) + 0.3
    mb.box(xr - 0.42, yc - 0.3, H, xr + 0.42, yc + 0.3, H + 0.08, "eq_robot")
    mb.box(xr - 0.14, y_lo, H + 0.08, xr + 0.14, y_hi, H + 0.34, "eq_robot")
    mb.box(xr - 0.32, ly - 0.2, H + 0.34, xr + 0.32, ly + 0.2, H + 0.6, "eq_robot")
    mb.box(xr - 0.05, ly - 0.05, 1.25, xr + 0.05, ly + 0.05, H + 0.36, "eq_steel")
    # 输送线 → 视觉检测 → 不良剔除（输送线外侧红色剔除箱）→ 自动装箱 → 满箱缓存架
    a, b = sorted((g["c0"], g["ce"]))
    mb.box(a, ly - 0.28, ZF, b, ly + 0.28, 0.74, "eq_frame")
    mb.box(a, ly - 0.25, 0.74, b, ly + 0.25, 0.8, "eq_belt")
    xv, xn = g["xv"], g["xn"]
    mb.box(xv - 0.4, ly - 0.42, 0.8, xv + 0.4, ly + 0.42, 1.75, "eq_vision")
    mb.box(xv - 0.42, ly - 0.44, 1.75, xv + 0.42, ly + 0.44, 1.82, "eq_light")
    mb.box(xn - 0.25, min(ly + sg * 0.3, ly + sg * 0.5), ZF, xn + 0.25, max(ly + sg * 0.3, ly + sg * 0.5), 0.62, "eq_ng")
    xb = g["xb"]
    mb.box(xb - 0.45, ly - 0.5, ZF, xb + 0.45, ly - 0.42, 1.6, "eq_frame")         # 装箱机架
    mb.box(xb - 0.45, ly + 0.42, ZF, xb + 0.45, ly + 0.5, 1.6, "eq_frame")
    mb.box(xb - 0.45, ly - 0.5, 1.45, xb + 0.45, ly + 0.5, 1.6, "eq_frame")
    mb.box(xb - 0.33, ly - 0.23, ZF, xb + 0.33, ly + 0.23, 0.35, "eq_frame")
    tote(mb, xb, ly, 0.35, along_y=False)
    xs = g["xs"]
    mb.box(xs - 0.35, ly - 0.47, ZF, xs + 0.35, ly + 0.47, 0.62, "eq_frame")       # 满箱缓存架（两个箱位）
    tote(mb, xs, ly - 0.22, 0.62, along_y=False)
    tote(mb, xs, ly + 0.22, 0.62, along_y=False)
    for k in ("取件机械手", "视觉检测站", "自动装箱机", "满箱缓存架"):
        eq_count(k)
    eq_count("注塑机 " + g["kind"])


ROLE26 = {"模仓": "zone_mold", "修模间": "zone_mold", "模具保养维修": "zone_mold", "品质室": "zone_qc", "样品室": "zone_qc", "临时周转仓": "zone_store"}
LAB26_Y = -24.9                                                                    # 26栋两条通道标签的 y（世界坐标）：最南一台机和 AMR 环线南边之间的空处


def hall26(mb):
    inner = [0.24, -29.76, 26.76, 19.76]                                           # 模型 1栋 楼内净空（世界坐标）
    for z in WMS["ZONES26"]:
        r = z["rect"]
        if z["kind"] in ("visit", "corridor"):
            zone(mb, *r, "zone_visit")
        elif z["kind"] == "mold":
            zone(mb, *r, "zone_mold")
        elif z["kind"] == "aisle":
            zone(mb, *r, "zone_agv")
        elif z["kind"] == "exit":                                                 # 出口净空：绿地 + 红框
            zone(mb, *r, "zone_visit")
            outline(mb, r, "eq_red", 0.1)
        elif z["kind"] == "nc":                                                   # 11-16 不合格品区：红线划区
            zone(mb, *r, "zone_util")
            outline(mb, r, "eq_red", 0.06)
        elif z["kind"] == "raw":                                                  # 11-17 原料 / 中央供料区：黄线划区
            zone(mb, *r, "zone_resin")
            outline(mb, r, "line_yel", 0.06)
        for s in z["slots"]:                                                      # 增量预留机台位：黄色框线
            outline(mb, s, "line_yel", 0.05)
    for r in WMS["ROOMS26"]:
        q = r["rects"][0]
        if r["kind"] == "core" and "楼梯" in r["name"]:
            mb.box(q[0], q[1], ZF, q[2], q[3], 3.4, "zone_util")
            continue
        role = next((v for k, v in ROLE26.items() if r["name"].startswith(k)), "zone_util" if "电房" in r["name"] else "zone_room")
        zone(mb, *q, role)
        if r["kind"] != "open":                                                   # 11-19 模仓开放式：不画隔墙
            partitions(mb, r["rects"], r["doors"], inner)
        for x0, y0, x1, y1 in r.get("racks", []):                                 # 11-19 模具架：四根立柱、三层板，每层两副模具
            for px, py in ((x0, y0), (x1 - 0.06, y0), (x0, y1 - 0.06), (x1 - 0.06, y1 - 0.06)):
                mb.box(px, py, ZF, px + 0.06, py + 0.06, 2.0, "eq_rack_up")
            along = (x1 - x0) >= (y1 - y0)
            for zz in (0.1, 0.8, 1.5):
                mb.box(x0, y0, zz, x1, y1, zz + 0.04, "eq_rack_beam")
                for k in (0, 1):
                    if along:
                        a0, a1 = x0 + 0.15 + k * (x1 - x0) / 2, x0 - 0.15 + (k + 1) * (x1 - x0) / 2
                        mb.box(a0, y0 + 0.15, zz + 0.04, a1, y1 - 0.15, zz + 0.42, "eq_steel")
                    else:
                        a0, a1 = y0 + 0.15 + k * (y1 - y0) / 2, y0 - 0.15 + (k + 1) * (y1 - y0) / 2
                        mb.box(x0 + 0.15, a0, zz + 0.04, x1 - 0.15, a1, zz + 0.42, "eq_steel")
        if r.get("racks"):
            eq_count("模具架（26栋模仓）", len(r["racks"]))
        for x0, y0, x1, y1, h in r.get("benches", []):                            # 11-21 模具保养维修：矮的画台子（台面 + 四条腿），高的画柜子
            if h > 1.2:
                mb.box(x0, y0, ZF, x1, y1, h, "eq_steel")
                continue
            mb.box(x0, y0, h - 0.05, x1, y1, h, "eq_table")
            for px, py in ((x0, y0), (x1 - 0.06, y0), (x0, y1 - 0.06), (x1 - 0.06, y1 - 0.06)):
                mb.box(px, py, ZF, px + 0.06, py + 0.06, h - 0.05, "eq_frame")
        if r.get("benches"):
            eq_count("模具保养维修台 / 柜（26栋）", len(r["benches"]))
    for g in WMS["cells"]:
        cell2(mb, g)
    RW = WMS.get("RAW26")
    if RW:                                                                         # 11-17 原料 / 中央供料区（建议，待注塑部确认；layout.ts RAW26，世界坐标）
        h = RW["pipeH"]
        for x0, y0, x1, y1 in RW["pallets"]:                                       # 原料托盘：25 kg 袋装料码 4 层示意
            mb.box(x0, y0, ZF, x1, y1, 0.14, "eq_pallet")
            for k in range(4):
                mb.box(x0 + 0.06, y0 + 0.06, 0.14 + 0.24 * k, x1 - 0.06, y1 - 0.06, 0.14 + 0.24 * k + 0.22, "eq_bag")
        x0, y0, x1, y1 = RW["shelf"]                                               # 色母 / 嵌件层板架
        for z in (0.1, 0.6, 1.1, 1.6):
            mb.box(x0, y0, z - 0.03, x1, y1, z, "eq_table")
        for px, py in ((x0, y0), (x1 - 0.05, y0), (x0, y1 - 0.05), (x1 - 0.05, y1 - 0.05)):
            mb.box(px, py, ZF, px + 0.05, py + 0.05, 1.8, "eq_frame")
        for z in (0.1, 0.6, 1.1):
            mb.box(x0 + 0.05, y0 + 0.1, z, x1 - 0.05, y1 - 0.1, z + 0.3, "eq_carton")
        for x, y, r in RW["dryers"]:                                               # 集中干燥桶 + 支架 + 顶上吸料机
            cyl(mb, x, y, 0.5, 2.0, r, "eq_steel")
            cyl(mb, x, y, ZF, 0.5, r * 0.5, "eq_frame")
            cyl(mb, x, y, 2.0, 2.25, r * 0.55, "eq_dark")
        mb.box(RW["dehum"][0], RW["dehum"][1], ZF, RW["dehum"][2], RW["dehum"][3], 1.6, "eq_body")   # 除湿机组
        for x0, y0, x1, y1 in RW["pumps"]:                                         # 真空泵
            mb.box(x0, y0, ZF, x1, y1, 1.1, "eq_accent")
        mb.box(RW["station"][0], RW["station"][1], ZF, RW["station"][2], RW["station"][3], 2.2, "eq_frame")   # 分配站
        rx, ry = RW["riser"]
        mb.box(rx - 0.05, ry - 0.05, 2.2, rx + 0.05, ry + 0.05, h + 0.05, "eq_pipe")
        for x0, y0, x1, y1 in RW["pipes"]:                                         # 供料管道（示意）：横管、三根主管、每台支管
            mb.box(x0 - 0.05, y0 - 0.05, h - 0.05, x1 + 0.05, y1 + 0.05, h + 0.05, "eq_pipe")
        for x, y in RW["hoppers"]:
            mb.box(x - 0.03, y - 0.03, 2.3, x + 0.03, y + 0.03, h, "eq_pipe")
        eq_count("原料托盘位（建议）", len(RW["pallets"]))
        eq_count("集中干燥机（建议，示意）", len(RW["dryers"]))
        eq_count("真空泵（中央供料，建议）", len(RW["pumps"]))
        eq_count("中央供料分配站（建议）", 1)
        eq_count("色母 / 嵌件层板架（建议）", 1)
    # 标注；通道类标签带宽度（11-05「过道和电梯厅、走道等等都要标出宽度」）
    vz = zone_of("参观通道", "visit")
    for plan in (P26, "site"):
        lab(plan, (vz[0] + vz[2]) / 2, LAB26_Y, "参观通道（兼 AMR 通道）" + wtxt(vz), 0)   # 11-16：29 台三排后车间中段全是机台标签，两条通道的标签挪到南头空处
    for r in WMS["ROOMS26"]:
        cx, cy = ctr(r["rects"][0])
        if r["name"] in ("办公室（北）", "会议室"):                               # 11-21 东边 1.5 m 过道的标签放北头，办公室标签往南让（12-02 这间还原成「会议室」）
            cy -= 0.6
        lab(P26, cx, cy, r["name"], 0)
    for z in WMS["ZONES26"]:
        if z["kind"] == "reserve":                                                 # 11-21 两排加密后的预留机位：每个框一个标签
            for s_ in z["slots"]:
                lab(P26, *ctr(s_), "预留机位", 0)
            continue
        if z["name"] == "东侧通道":                                                 # 11-21 东墙边功能区和东排之间的通道（AMR 往南）
            lab(P26, *ctr(z["rect"]), "东侧通道" + wtxt(z["rect"]), 0)
            continue
        if z["name"] and z["kind"] in ("mold", "exit", "corridor", "nc", "raw"):
            cx, cy = ctr(z["rect"])
            if z["kind"] == "mold":                                                # 11-16 模具周转区挪进修模间：标签放到这一条的南头，不压「修模间」
                cy = z["rect"][1] + 1.6
            if z["kind"] == "nc":                                                  # 11-16 不合格品区：标签放北头，南头 ly -23.6 是「物流通道」标签
                cy = z["rect"][3] - 0.55
            if z["kind"] == "raw":                                                 # 11-17 原料 / 中央供料区：标签压在真空泵那一排上，南边的托盘、干燥桶和北边的分配站、进料箭头露出来
                cx, cy = z["rect"][0] + 1.2, cy + 1.5                                # 11-21 供料区在东墙边：设备都贴东墙，标签放靠通道那半边的空处
            if z["name"].startswith("过道"):                                       # 11-21 过道只有 1.5 m 宽、紧贴办公室（北）：标签放北头
                cy = z["rect"][1] + 0.9                                            # 11-27 办公室（北）删了：改放南头，北头让给「北端通道」「东北出口」
            if z["name"].startswith("北端通道") and WMS.get("LINK_CONV"):          # 11-23 东边是连廊输送线和对接台：标签往西挪，英文 / 并列版不压「办公室（北）」
                cx, cy = (z["rect"][0] + z["rect"][2]) / 2 - 0.3, z["rect"][3] - 0.6   # 放北头贴北墙：南边左右是「楼梯 / 货梯」「办公室（北）」的标签
            lab(P26, cx, cy, z["name"] + (wtxt(z["rect"]) if z["kind"] == "corridor" else ""), 0)
    for g in WMS["cells"]:
        lab(P26, g["wx"] + g["d"] * g["L"] * 0.72, g["yc"], "%s %s" % (g["id"], g["ton"]), 0)
    _lg = zone_of("人行通道", None) or zone_of("物流通道", "aisle")   # 12-03 晚 用户截图「物流通道」→「人行通道」（8776 也改）
                                                  # 11-21 物流通道贴西墙：标签放通道中线、车间中段（AMR 不走这条了）
    lab(P26, (_lg[0] + _lg[2]) / 2, -2.0, ("人行通道" if zone_of("人行通道", None) else "物流通道") + wtxt(_lg), 0)
    lab(P26, -3.0, -22.8, "西侧装卸口（消防出口）", 0)
    if WMS.get("RAW26"):                                                           # 11-17 供料管道（建议，示意）：标在横管东头、电房北边（西边是「参观通道」标签）
        lab(P26, 22.4, WMS["RAW26"]["pipes"][1][1] - 0.1, "供料管道（示意）", 0)
    lab(P26, -3.0, 12.8, "西北卷帘门（消防出口）", 0)
    lab(P26, 29.5, 18.3, "东北出口", 0)


# ------------------------------------------------------------------ 28栋 仓库
# 机器人外形按海柔创新真实尺寸（2026-11-10 定供应商；《海柔创新产品手册 20260310》参数表），
# 和 无人仓储系统 layout.ts 的 ROBOT_SPEC、scene.ts 的 ROBOT_DIM 同一组数：
#   ACR = HaiPick A42-G-E4S 抱取式：长 1.75 × 宽 1.0，高度定制 3.6 m（可定制 1.92–6.32），背篓 6+1
#   AMR = HaiPick A3-G-E2 托举式：长 1.65 × 宽 0.9，高 1.6 m（1.6–4.3 可选），背篓 2 层
HAI_ACR = dict(L=1.75, W=1.0, H=3.57,   # 11-30 象田参数表：高 3570、取货 400–3200
               trays=(0.62, 1.07, 1.52, 1.97, 2.42, 2.87))
HAI_AMR = dict(L=1.65, W=0.9, H=1.6, trays=(0.55, 1.0))


def hai_robot(mb, x, y, yaw, d, totes=(), fork_h=0.62, fork_tote=False):
    """海柔 A42 / A3 同一种构型：平底盘 + 中间门架 + 后面一摞背篓 + 前面一副货叉。yaw 取 90° 的倍数，车头朝 (cos, sin)。"""
    c, s = round(math.cos(yaw)), round(math.sin(yaw))

    def bx(f0, l0, z0, f1, l1, z1, mat):          # 车身坐标（f 向前、l 向左）→ 世界
        xa, ya = x + f0 * c - l0 * s, y + f0 * s + l0 * c
        xb, yb = x + f1 * c - l1 * s, y + f1 * s + l1 * c
        mb.box(min(xa, xb), min(ya, yb), z0, max(xa, xb), max(ya, yb), z1, mat)

    L, W, H = d["L"], d["W"], d["H"]
    bx(-L / 2 + 0.01, -W / 2 + 0.01, ZF + 0.03, L / 2 - 0.01, W / 2 - 0.01, 0.28, "eq_amr")
    bx(-L / 2, -W / 2, 0.08, L / 2, W / 2, 0.14, "eq_red")
    for sd in (-1, 1):
        bx(-0.07, sd * (W / 2 - 0.06) - 0.04, 0.28, 0.07, sd * (W / 2 - 0.06) + 0.04, H, "eq_frame")
    bx(-0.08, -W / 2 + 0.02, H - 0.07, 0.08, W / 2 - 0.02, H, "eq_frame")
    for i, z in enumerate(d["trays"]):
        bx(-0.59, -0.34, z - 0.03, -0.13, 0.34, z, "eq_dark")
        if i < len(totes) and totes[i]:
            tote(mb, x - 0.36 * c, y - 0.36 * s, z, along_y=(s == 0))
    bx(0.15, -0.37, fork_h - 0.04, 0.65, 0.37, fork_h, "eq_red")       # 货叉底板
    for sd in (-1, 1):
        bx(0.15, sd * 0.385 - 0.015, fork_h, 0.65, sd * 0.385 + 0.015, fork_h + 0.13, "eq_red")
    if fork_tote:
        tote(mb, x + 0.4 * c, y + 0.4 * s, fork_h, along_y=(s == 0))


def acr(mb, x, y, yaw=math.pi / 2, totes=(True, True, False)):
    hai_robot(mb, x, y, yaw, HAI_ACR, totes)


def amr(mb, x, y, yaw=0.0, load=True):
    """搬运 AMR = 海柔 A3-G（覆盖 factory_layout.py 里旧的辊道式示意）"""
    hai_robot(mb, x, y, yaw, HAI_AMR, (load, False), fork_h=0.76)


ROLE28 = {"收货区": "zone_recv", "检验区": "zone_qc", "成品仓": "zone_ship", "电子仓": "zone_in", "半成品仓": "zone_store",
          "电池仓": "zone_util", "仓库办公": "zone_room", "备料区": "zone_in", "电房（现有）": "zone_util", "附房（现有）": "zone_room",
          "AMR 维修间": "zone_util", "工作站操作区": "zone_walk", "退货区": "zone_util", "不合格品区": "zone_util",
          # 11-06 按金蝶 KY 数据重排（warehouse_28.py）
          "药房式拣选区": "zone_in", "备料 / 发料区": "zone_in", "齐套区": "zone_in", "包材拣选区": "zone_store", "西侧层板架": "zone_store",
          "出货待发区": "zone_ship", "入库暂存区": "zone_recv", "工作站操作区": "zone_walk", "北墙层板架": "zone_store",
          "包材仓": "zone_store",
          "整托 / 大件包材区": "zone_store", "工作站操作区": "zone_walk",                       # 11-10 重排
          "化学品间": "zone_util"}                                                               # 11-16 东北角


UN = bool(WMS.get("UNMANNED"))          # 28栋1F 无人 / 少人版（layout.ts UNMANNED）：成品仓、包材仓改机器人货架


GAP_DY = {(3, 1): -6.0} if WMS.get("WEST_ACR", True) else {(1, 1): -7.5, (0, 0): -2.5, (2, 1): -1.5}          # 货架间距标签的南北偏移：{(巷道号 0 起, 段号): 米}


def rack_part(k, j):
    """第 k 排第 j 段货架的实际外形（个别段只有一面、长度短，见 layout.ts RACK_SEG_GEO）：(有西面, 有东面, x0, x1, y1)"""
    ov = (WMS.get("RACK_SEG_GEO") or {}).get("%d:%d" % (k, j))
    sd = ov["sides"] if ov else (WMS.get("RACK_SIDES") or ["WE"] * len(WMS["RACK_CX"]))[k]
    cx = WMS["RACK_CX"][k]
    return "W" in sd, "E" in sd, cx - (0.665 if "W" in sd else 0), cx + (0.665 if "E" in sd else 0), (ov["y1"] if ov else WMS["SEGY"][j][1])


def rack_face_y(k, j):
    """第 k 排第 j 段西面、东面的北头（11-16 化学品间：R6 东面比西面短，见 layout.ts RACK_SEG_GEO 的 yW / yE）"""
    ov = (WMS.get("RACK_SEG_GEO") or {}).get("%d:%d" % (k, j)) or {}
    y1 = rack_part(k, j)[4]
    return ov.get("yW", y1), ov.get("yE", y1)


def rack_boxes(k, j):
    """第 k 排第 j 段货架的平面外形 [(x0, x1, 北头)]：一面短时是两块（同 scene.ts rackPart 的 boxes）"""
    pW, pE, x0, x1, y1 = rack_part(k, j)
    yW, yE = rack_face_y(k, j)
    cx = WMS["RACK_CX"][k]
    lo = min(yW if pW else y1, yE if pE else y1)
    if lo < y1 - 1e-6:
        return [(x0, x1, lo), (x0, cx + 0.035, y1) if yW > yE else (cx - 0.035, x1, y1)]
    return [(x0, x1, y1)]


def rack_segs(k):
    """第 k 排（0 起）有哪几段货架"""
    return (WMS.get("RACK_SEGS") or [list(range(len(WMS["SEGY"])))] * len(WMS["RACK_CX"]))[k]


def rack_geo():
    """机器人货架每排的几何（11-10 重排起两头是单面排、个别排南头不装货架；同 scene.ts 的 rackGeo）"""
    out = []
    for k, cx in enumerate(WMS["RACK_CX"]):
        sd = (WMS.get("RACK_SIDES") or ["WE"] * len(WMS["RACK_CX"]))[k]
        fr = (WMS.get("RACK_FROM") or [1] * len(WMS["RACK_CX"]))[k]
        out.append(dict(k=k, cx=cx, hasW="W" in sd, hasE="E" in sd, fr=fr, x0=cx - (0.665 if "W" in sd else 0), x1=cx + (0.665 if "E" in sd else 0),
                        y0=WMS["SEGY"][0][0] + (fr - 1) * WMS["SLOT_PITCH"]))
    return out


def acr_floor():
    """机器人区地面（货架 + 巷道，从最南的可用箱位起；南头不装货架的地方是人行通道或南主通道）"""
    RG, yN = rack_geo(), WMS["SEGY"][-1][1]
    skip = WMS.get("SLOT_SKIP") or []

    def first_ly(k, side):
        for col in range(RG[k]["fr"], WMS["COLS_PER_SEG"] + 1):
            if not any(q[0] == k + 1 and q[1] == col and (len(q) < 3 or q[2] == side) for q in skip):
                return WMS["SEGY"][0][0] + 0.25 + WMS["SLOT_PITCH"] * (col - 1)
        return yN
    # 无人版（11-10）货架分南北两段、中间隔着北主通道：每排只算它有的那几段（RACK_SEGS）
    SEG = WMS["SEGY"]
    out = [[bx0, (g["y0"] if j == 0 else SEG[j][0]) - 0.1, bx1, by1 + 0.1] for g in RG for j in rack_segs(g["k"]) for bx0, bx1, by1 in rack_boxes(g["k"], j)]   # 11-16：一面短时两块
    sides = WMS.get("RACK_SIDES") or ["WE"] * len(WMS["RACK_CX"])
    ncol = WMS["COLS_PER_SEG"]

    def last_ly(k, side, j):                      # 第 j 段里这一面最北一个可用箱位（11-10 16:50：R5 西面只用南头 22 列，再往北是备料区）
        if j not in rack_segs(k) or side not in sides[k]:
            return None
        for col in range((j + 1) * ncol, j * ncol, -1):
            if not any(q[0] == k + 1 and q[1] == col and (len(q) < 3 or q[2] == side) for q in skip):
                return SEG[j][0] + 0.25 + WMS["SLOT_PITCH"] * ((col - 1) % ncol)
        return None
    NR = len(RG)                                     # 11-18：最东一条巷道东边没有货架（到东墙壁柱 EAST_AISLE_X1）
    for a in range(len(WMS["AX"])):
        has = a + 1 < NR
        xe = RG[a + 1]["x0"] if has else WMS.get("EAST_AISLE_X1", 26.6)
        for j in sorted(set(rack_segs(a)) | (set(rack_segs(a + 1)) if has else set())):
            if j == 0:
                out.append([RG[a]["x1"], min(first_ly(a, "E"), first_ly(a + 1, "W") if has else 1e9) - 0.75, xe, SEG[j][1] + 0.1])
                continue
            tops = [v for v in (last_ly(a, "E", j), last_ly(a + 1, "W", j) if has else None) if v is not None]
            if tops:
                out.append([RG[a]["x1"], SEG[j][0] - 0.1, xe, min(SEG[j][1] + 0.1, max(tops) + 0.75)])
    if len(SEG) > 1:
        out.append([RG[0]["x0"], SEG[0][1] + 0.1, 26.8, SEG[1][0] - 0.1])
    return out


def shelves28(mb):
    """28栋货架（11-06，warehouse_28.py → layout.ts SHELVES28）：药房式拣选架、平面架、重型层板、托盘货架，ACR 分区地面着色，标注。"""
    import collections
    S = WMS.get("SHELVES28", [])
    for s in S:
        x0, y0 = W28(s["rect"][0], s["rect"][1])
        x1, y1 = W28(s["rect"][2], s["rect"][3])
        along_y = s["face"] in ("E", "W")
        pallet = s["type"] == "pallet"
        lv = [0.0, 1.4, 2.7] if pallet else [0.1 + (s["h"] - 0.35) * i / max(1, s["levels"] - 1) for i in range(s["levels"])]
        for px, py in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            mb.box(px - 0.035, py - 0.035, ZF, px + 0.035, py + 0.035, s["h"], "eq_rack_up" if pallet else "eq_frame")
        for z in lv:
            if pallet:
                if z > 0:
                    mb.box(x0, y0, z - 0.1, x0 + 0.06 if along_y else x1, y1 if along_y else y0 + 0.06, z, "eq_rack_beam")
                    mb.box(x1 - 0.06 if along_y else x0, y0 if along_y else y1 - 0.06, z - 0.1, x1, y1, z, "eq_rack_beam")
            else:
                mb.box(x0, y0, z - 0.03, x1, y1, z, "eq_table")
        if s.get("spare"):
            continue
        ln, dp = (y1 - y0, x1 - x0) if along_y else (x1 - x0, y1 - y0)
        if pallet:
            npl = max(1, round(s["pos"] / len(lv)))      # 每层几托（11-19h 有单托格）
            m0, m1 = (0.15, 0.3) if npl > 1 else (0.08, 0.16)
            for z in lv:
                for k in range(npl):
                    c0, c1 = m0 + k * ln / npl, m0 + k * ln / npl + ln / npl - m1
                    r = (x0 + 0.05, y0 + c0, x1 - 0.05, y0 + c1) if along_y else (x0 + c0, y0 + 0.05, x0 + c1, y1 - 0.05)
                    mb.box(r[0], r[1], z + ZF, r[2], r[3], z + 0.14, "eq_pallet")
                    mb.box(r[0] + 0.03, r[1] + 0.03, z + 0.14, r[2] - 0.03, r[3] - 0.03, z + 1.05, "eq_carton")
            continue
        big = s["type"] == "heavy"
        n = 3 if big else 8 if s["type"] == "flat" else 4
        gap = 0.04
        w = (ln - gap * (n + 1)) / n
        hh = 0.42 if big else 0.1 if s["type"] == "flat" else 0.2
        dd = min(dp - 0.08, 0.7 if big else 0.45)
        role = "eq_carton" if big else "eq_red" if s["cat"] == "电池" else "eq_dark" if s["cat"] == "电子" else "eq_tote"
        for z in (lv if big else lv[:-1]):
            for k in range(n):
                c0 = gap + k * (w + gap)
                r = (x0 + (dp - dd) / 2, y0 + c0, x1 - (dp - dd) / 2, y0 + c0 + w) if along_y else (x0 + c0, y0 + (dp - dd) / 2, x0 + c0 + w, y1 - (dp - dd) / 2)
                mb.box(r[0], r[1], z, r[2], r[3], z + hh, role)
    # 仓库办公桌（11-07 工作站兼仓库办公）：桌面、桌腿、显示器、椅子（坐西边面朝东）
    for d in WMS.get("DESKS28", []):
        x0, y0 = W28(d[0], d[1])
        x1, y1 = W28(d[2], d[3])
        cy = (y0 + y1) / 2
        mb.box(x0, y0, 0.72, x1, y1, 0.75, "eq_table")
        mb.box(x0 + 0.05, y0 + 0.05, ZF, x0 + 0.1, y1 - 0.05, 0.72, "eq_frame")
        mb.box(x1 - 0.1, y0 + 0.05, ZF, x1 - 0.05, y1 - 0.05, 0.72, "eq_frame")
        mb.box(x1 - 0.35, cy - 0.25, 0.75, x1 - 0.3, cy + 0.25, 1.05, "eq_dark")
        mb.box(x0 - 0.05, cy - 0.22, 0.42, x0 + 0.35, cy + 0.22, 0.47, "eq_dark")
        mb.box(x0 - 0.05, cy - 0.22, 0.47, x0 + 0.0, cy + 0.22, 0.9, "eq_dark")
    eq_count("仓库办公桌（工作站之间）", len(WMS.get("DESKS28", [])))
    if UN and WMS.get("FG_POS"):               # 11-12 出货装卸区的地面备货位：黄线框
        for s_ in WMS["SHIP"]["staging"]:
            hx, hy = (0.66, 0.56) if s_["ly"] < WMS.get("FG_CROSS_LY", 0) else (0.56, 0.66)
            outline(mb, [*W28(s_["x"] - hx, s_["ly"] - hy), *W28(s_["x"] + hx, s_["ly"] + hy)], "line_yel", 0.05)
    for p in WMS.get("FLOOR_PALLETS28", []):
        x0, y0 = W28(p["rect"][0], p["rect"][1])
        x1, y1 = W28(p["rect"][2], p["rect"][3])
        mb.box(x0, y0, ZF, x1, y1, 0.14, "eq_pallet")
        mb.box(x0 + 0.05, y0 + 0.05, 0.14, x1 - 0.05, y1 - 0.05, 1.0, "eq_red" if p["block"] in ("BAT", "NC") else "eq_carton")   # 11-17 不合格品区的托盘画红箱
    for i, k in enumerate(WMS.get("KIT28") or []):   # 11-17 齐套区：地面黄线框按去向分位；料箱架画两层流利架和料箱，推车位画推车，整托 / 去 26栋 的位画几托
        x0, y0 = W28(k["rect"][0], k["rect"][1])
        x1, y1 = W28(k["rect"][2], k["rect"][3])
        outline(mb, [x0, y0, x1, y1], "line_yel", 0.05)
        if k["kind"] == "tote":
            for px, py in ((x0 + 0.05, y0 + 0.05), (x1 - 0.1, y0 + 0.05), (x0 + 0.05, y1 - 0.1), (x1 - 0.1, y1 - 0.1)):
                mb.box(px, py, ZF, px + 0.05, py + 0.05, 1.7, "eq_frame")
            for z in (0.45, 1.15):
                mb.box(x0 + 0.05, y0 + 0.05, z, x1 - 0.05, y1 - 0.05, z + 0.04, "eq_frame")
                yy = y0 + 0.12
                while yy + 0.42 <= y1 - 0.08:
                    mb.box(x0 + 0.12, yy, z + 0.04, x1 - 0.12, yy + 0.42, z + 0.32, "eq_tote")
                    yy += 0.5
        elif k["kind"] == "cart" or (k["kind"] == "out26" and i % 4 == 2):
            for px, py in ((x0 + 0.05, y0 + 0.08), (x1 - 0.08, y0 + 0.08), (x0 + 0.05, y1 - 0.11), (x1 - 0.08, y1 - 0.11)):
                mb.box(px, py, 0.1, px + 0.03, py + 0.03, 1.0, "eq_frame")
            for z in (0.2, 0.6, 0.98):
                mb.box(x0 + 0.04, y0 + 0.07, z, x1 - 0.04, y1 - 0.07, z + 0.03, "eq_table")
            mb.box(x0 + 0.1, y0 + 0.15, 0.23, x1 - 0.1, y0 + 0.55, 0.5, "eq_tote")
            mb.box(x0 + 0.1, y0 + 0.6, 0.63, x1 - 0.1, y0 + 1.0, 0.9, "eq_tote")
        elif k["kind"] == "pallet" or (k["kind"] == "out26" and i % 2 == 1):
            mb.box(x0 + 0.05, y0 + 0.05, ZF, x1 - 0.05, y1 - 0.05, 0.14, "eq_pallet")
            mb.box(x0 + 0.1, y0 + 0.1, 0.14, x1 - 0.1, y1 - 0.1, 1.05, "eq_carton")
        elif k["kind"] == "empty":                    # 11-17 楼上空箱缓存架：两层，每层 2 × 2 个箱位，空箱摞着放（同 scene.ts）
            for px, py in ((x0 + 0.03, y0 + 0.03), (x1 - 0.07, y0 + 0.03), (x0 + 0.03, y1 - 0.07), (x1 - 0.07, y1 - 0.07)):
                mb.box(px, py, ZF, px + 0.04, py + 0.04, 1.45, "eq_frame")
            for lv, z in enumerate((0.12, 0.8)):
                mb.box(x0 + 0.03, y0 + 0.03, z - 0.03, x1 - 0.03, y1 - 0.03, z, "eq_frame")
                for cx in (x0 + 0.31, x1 - 0.31):
                    for cy in (y0 + 0.26, y1 - 0.26):
                        for s in range(2 if lv == 0 or cx < (x0 + x1) / 2 else 1):
                            mb.box(cx - 0.28, cy - 0.19, z + 0.26 * s, cx + 0.28, cy + 0.19, z + 0.26 * s + 0.25, "eq_tote")
    if WMS.get("KIT28"):
        eq_count("齐套推车", sum(1 for i, k in enumerate(WMS["KIT28"]) if k["kind"] == "cart" or (k["kind"] == "out26" and i % 4 == 2)))
        eq_count("齐套料箱架（两层流利架）", sum(1 for k in WMS["KIT28"] if k["kind"] == "tote"))
        if any(k["kind"] == "empty" for k in WMS["KIT28"]):
            eq_count("楼上空箱缓存架（备料区）", sum(1 for k in WMS["KIT28"] if k["kind"] == "empty"))
    D26 = WMS.get("DOCK26")
    if D26:                                          # 11-17 26栋垂直输送机东面的齐套箱 AMR 对接口：一段辊道台（世界坐标）
        x0, y0, x1, y1 = D26["rect"]
        mb.box(x0, y0, ZF, x1, y1, 0.62, "eq_frame")
        mb.box(x0, y0 + 0.05, 0.62, x1, y1 - 0.05, 0.67, "eq_belt")
        lab(P26, x1 + 1.6, y1 + 0.75, "齐套箱对接口", 0)
        eq_count("齐套箱对接辊道台（26栋垂直输送机东面）", 1)
    # ACR 分区：北头 A 区、南头 C 区地面着色
    R = WMS.get("ACR_RULE")
    CATZ = WMS.get("CAT_ZONES") or []             # 11-10 货架按物料类别分区（「想看哪些区域是包材、哪些区域是成品、哪些区域是电子仓」）
    for z in CATZ:                                # 每一类的巷道和货架底下铺一种颜色（比机器人区的地面色高一层，不然两层重合，渲染时哪层在上面不一定）
        for q in z["rects"]:
            mb.box(*W28(q[0], q[1]), ZF + 0.004, *W28(q[2], q[3]), ZF + 0.009, "cat_" + z["key"])
    if R and not CATZ:                            # 有类别分区时不再铺 A / C 区的颜色
        col_ly = lambda c: WMS["SEGY"][0][0] + 0.25 + WMS["SLOT_PITCH"] * (c - 1)
        RG = rack_geo()
        xa, xb = RG[0]["x0"], RG[-1]["x1"]
        zone(mb, *W28(xa, col_ly(R["aCol"]) - 0.25), *W28(xb, WMS["SEGY"][0][1] + 0.1), "zone_visit")
        yc = col_ly(R["cCol"]) + 0.25
        for q in acr_floor():                         # C 区只在有货架、有巷道的地方着色（11-10 重排）
            if q[1] < yc:
                zone(mb, *W28(q[0], q[1]), *W28(q[2], yc), "zone_room")
    # 统计和标注
    cnt = collections.Counter()
    pos = collections.Counter()
    for s in S:
        cnt[(s["block"], s["type"])] += 1
        pos[s["block"]] += s["pos"]
    nb = lambda b: sum(v for (k, t), v in cnt.items() if k == b)
    eq_count("药房式拣选架（中型层板，贴 NFC）", cnt[("P", "pick")] + cnt[("P", "pick_e")])
    eq_count("平面货架（零件盒，放螺丝等散件）", cnt[("P", "flat")])
    eq_count("重型层板货架（包材、布料）", nb("K") + nb("N") + nb("W"))
    eq_count("横梁式托盘货架（成品，3 层）", nb("FG"))
    if nb("PK"):                                  # 11-18 整托 / 大件包材区改 3 层托盘货架
        eq_count("横梁式托盘货架（整托 / 大件包材，3 层）", nb("PK"))
        pk_w = sum(s["pos"] for s in S if s["block"] == "PK" and s["rect"][0] < 10)       # 11-18 整托区（检验区东边）和大件包材区（北段）分开标
        if pk_w:                                  # 11-19j 西边整托区撤掉以后不标
            lab(P28, *W28(7.75, 37.05), "托盘货架 %d 托位" % pk_w, 0)
        if pos["PK"] > pk_w:
            for grp, at in ((lambda x: 10 <= x < 15, None), (lambda x: x >= 15, (18.84, 35.45))):   # 11-19l 中排（叉车通道东边）、东排（R4 柱列上）分开标
                g = [s for s in S if s["block"] == "PK" and grp(s["rect"][0])]
                if g:
                    q0 = g[0]["rect"]
                    lab(P28, *W28(*(at or ((q0[0] + q0[2]) / 2, (min(s["rect"][1] for s in g) + max(s["rect"][3] for s in g)) / 2))), "托盘货架 %d 托位" % sum(s["pos"] for s in g), 0)   # 11-27 中排南头加 PK11 后标在整排中间（北头让给工作站标签）   # 中排标在北头，南头是 ACR 充电区标签   # 11-19c 货架朝东、叉车走东边那条，标在东边巷道里
    eq_count("中型层板货架（电池仓）", nb("BAT"))
    zc = collections.Counter()
    for code, x, y, h in WMS["SLOTS"]:
        _, _, col, lvl = code.split("-")
        col, lvl = int(col), int(lvl)
        zc["C" if lvl >= R["cLevel"] or col <= R["cCol"] else "A" if col >= R["aCol"] and lvl <= R["aMaxLevel"] else "B"] += 1
    LAY["wh28"] = dict(units={b: nb(b) for b in ("P", "K", "N", "W", "BAT", "FG", "PK")}, pos=dict(pos), acr=dict(zc),
                       flat=cnt[("P", "flat")])
    if nb("N"):                                   # 11-10 重排：N 块 = 包材仓第一排最西一格的两面，放布料
        lab(P28, *W28(13.7, 36.4), "布料层板 %d 格" % nb("N"), 0)
    if nb("K"):
        lab(P28, *W28(22.5, 43.7), "包材层板 %d 格 · %d 位" % (nb("K"), pos["K"]), 0)          # 11-10 重排：标在包材仓北巷道
    if nb("FG"):
        lab(P28, *(W28(3.2, 15.2) if UN else W28(4.3, 33.45)), "成品托盘货架 %d 格 · %d 托位" % (nb("FG"), pos["FG"]), 0)   # 11-12 南端重排：原来标在货架南头，那里现在是出货装卸区   # 11-10 重排：标在成品仓北头横通道
    if nb("W"):
        lab(P28, *W28(2.3, 12.4), "西侧层板 %d 格（包材 %d、布料 %d）" % (nb("W"), sum(1 for s in S if s["block"] == "W" and s["cat"] == "包材"),
                                                       sum(1 for s in S if s["block"] == "W" and s["cat"] == "布料")), 0)
    xr = WMS["RACK_CX"][-1] + 1.3
    if R and not CATZ:
        col_ly = lambda c: WMS["SEGY"][0][0] + 0.25 + WMS["SLOT_PITCH"] * (c - 1)
        lab(P28, *W28(15.0, col_ly(R["aCol"] + 4)), "ACR A 区 %d 箱位" % zc["A"], 0)
        lab(P28, *W28(15.0, col_ly(max(2, R["cCol"] // 2))), "ACR C 区 %d 箱位" % zc["C"], 0)
    # 类别分区的标签：南区五条巷道挨得近（3 m 一条），标签错开三排放，不互相压；成品、包材标在各自那一片的中间
    # 11-17 电子仓挪到北段最东一条巷道（东北角防静电房），南段原来那条巷道是「包材（南）」：错开的 y 按 (类别, 片) 取
    CAT_LY = {"hw": 22.9, ("pack", "南"): 20.9, "wire": 18.9, "sil": 20.9, "pla": 22.9, "elec": 33.6}   # 电子仓比包材（北）往南错开（英文标签长），北边 ly 39.0 是「间距」
    for z in CATZ:
        for p in z.get("parts") or [z]:           # 一类货可以有几片（成品：西区 + 北区最西两条巷道，11-11），每片各标一个
            ly = CAT_LY.get((z["key"], p.get("tag")), CAT_LY.get(z["key"], p["label"][1]))
            lab(P28, *W28(p["label"][0], ly), "%s %s 箱位" % (z["name"], format(p["slots"], ",")), 0)
    if UN and WMS.get("KIT28"):                   # 11-17 齐套区（原备料 / 发料区）按去向分的地面位，一组一个标签
        # 11-17 加楼上空箱缓存架（两组「去 26栋」位中间）：「去 26栋」标签从 ly 41.05 挪到西边那两个位上，ly 40.65 一带让给空箱流线
        for kd, txt, (lx, ly) in (("tote", "齐套料箱架 ×%d", (8.9, 44.35)), ("cart", "推车 ×%d", (9.43, 42.95)), ("pallet", "整托 ×%d", (12.9, 42.75)),
                                  ("out26", "去 26栋 ×%d", (8.1, 40.35)), ("empty", "楼上空箱缓存", (15.9, 37.58) if next(k["rect"] for k in WMS["KIT28"] if k["kind"] == "empty")[1] < 38.0 else (15.0, 45.2) if next(k["rect"] for k in WMS["KIT28"] if k["kind"] == "empty")[1] > 42.6 else (14.9, 37.95))):   # 11-19c 挪到主通道北边，标在它南边的主通道北沿   # 11-19 挪到大件包材巷道北头   # 11-18 工作站挪到主通道南边以后，去 26栋 的位在叉车通道西边、空箱缓存在工作站东头
            n = sum(1 for k in WMS["KIT28"] if k["kind"] == kd)
            if n:
                lab(P28, *W28(lx, ly), txt % n if "%d" in txt else txt, 0)
    else:
        lab(P28, *W28(10.0 if not UN else 10.6, 43.0 if not UN else 43.4), "发料口", 0)             # 11-10：往西 0.4 m，并列版里原来和「备料 / 发料区」标签边压边


def hall28(mb):
    rng = random.Random(29)
    ox, oy = WHO["ox"], WHO["oy"]
    inner = [ox + 0.24, oy + 0.24, ox + 26.76, oy + 49.76]
    for r in WMS["ROOMS28"]:
        rects = [[q[0] + ox, q[1] + oy, q[2] + ox, q[3] + oy] for q in r["rects"]]
        doors = [[q[0] + ox, q[1] + oy, q[2] + ox, q[3] + oy] for q in r.get("doors", [])]
        if r["kind"] == "core" and "楼梯" in r["name"]:
            for q in rects:
                mb.box(q[0], q[1], ZF, q[2], q[3], 3.4, "zone_util")
            continue
        for q in rects:
            zone(mb, q[0], q[1], q[2], q[3], "zone_walk" if r["kind"] == "walk" else ROLE28.get(r["name"], "zone_room"))
        if r["kind"] in ("wall", "core"):
            partitions(mb, rects, doors, inner, 4.2 if r["name"] in ("电子仓防静电房", "成品仓") else 3.0)   # 11-17 防静电房隔断在货架中缝、封到梁底；11-18 成品仓隔墙到顶
        elif r.get("fence"):
            cage(mb, rects, doors, inner)
        if r["name"] == "成品待放行区":                    # 11-18 黄线划区
            for q in rects:
                outline(mb, q, "line_yel", 0.06)
        if r["name"] in ("退货区", "不合格品区"):          # 11-17 28栋1F 退货区、不合格品区（品质反馈）：红线划区，同 26栋 的不合格品区
            for q in rects:
                outline(mb, q, "eq_red", 0.06)
        for x0, y0, x1, y1, h in r.get("benches", []):     # 11-23 检验区的检验台、量具柜（车间设备清单 IQC 来料检设备、电脑）：同 26栋 模具保养维修的画法
            x0, y0, x1, y1 = x0 + ox, y0 + oy, x1 + ox, y1 + oy
            if h > 1.2:
                mb.box(x0, y0, ZF, x1, y1, h, "eq_steel")
                continue
            mb.box(x0, y0, h - 0.05, x1, y1, h, "eq_table")
            for px, py in ((x0, y0), (x1 - 0.06, y0), (x0, y1 - 0.06), (x1 - 0.06, y1 - 0.06)):
                mb.box(px, py, ZF, px + 0.06, py + 0.06, h - 0.05, "eq_frame")
        if r.get("benches"):
            eq_count("%s 台 / 柜（28栋）" % r["name"], len(r["benches"]))
    for d in (WMS.get("ESD28") or {}).get("doors", []):   # 11-17 防静电房两头的快速卷帘门：门头封板 + 卷帘箱 + 导轨（开着画）
        (a, y), (b, _) = W28(d[0], d[1]), W28(d[2], d[3])
        mb.box(a, y - 0.06, 3.8, b, y + 0.06, 4.2, "eq_partition")
        mb.box(a, y - 0.2, 3.8, b, y + 0.2, 4.1, "eq_dark")
        mb.box(a - 0.08, y - 0.1, ZF, a, y + 0.1, 3.8, "eq_frame")
        mb.box(b, y - 0.1, ZF, b + 0.08, y + 0.1, 3.8, "eq_frame")
    fgr = next((r for r in WMS["ROOMS28"] if r["name"] == "成品仓" and r["kind"] == "wall"), None)
    if fgr:                                          # 11-18 成品仓隔墙：南墙两樘、东墙一樘（AGV 门）快速门，画法同防静电房（门头封板 + 卷帘箱 + 导轨，开着画）
        for d in fgr.get("doors", []):
            (a, b_), (c, e) = W28(d[0], d[1]), W28(d[2], d[3])
            if abs(b_ - e) < 1e-6:
                mb.box(a, b_ - 0.06, 3.4, c, b_ + 0.06, 4.2, "eq_partition"); mb.box(a, b_ - 0.2, 3.4, c, b_ + 0.2, 3.7, "eq_dark")
                mb.box(a - 0.08, b_ - 0.1, ZF, a, b_ + 0.1, 3.4, "eq_frame"); mb.box(c, b_ - 0.1, ZF, c + 0.08, b_ + 0.1, 3.4, "eq_frame")
            else:
                mb.box(a - 0.06, b_, 3.4, a + 0.06, e, 4.2, "eq_partition"); mb.box(a - 0.2, b_, 3.4, a + 0.2, e, 3.7, "eq_dark")
                mb.box(a - 0.1, b_ - 0.08, ZF, a + 0.1, b_, 3.4, "eq_frame"); mb.box(a - 0.1, e, ZF, a + 0.1, e + 0.08, 3.4, "eq_frame")
        eq_count("成品仓快速门（南墙 2、东墙 AGV 门 1）", len(fgr.get("doors", [])))
    CH = WMS.get("CHEM28")
    if CH:                                           # 11-16 化学品间：东墙一排防爆柜、西南角防漏托盘；门外的洗眼器（贴洗手间南墙）
        x0, y0, x1, y1 = CH["rect"]
        yy = y0 + 0.2
        while yy + 1.1 <= y1 - 0.2 + 1e-6:
            p, q = W28(x1 - 0.5, yy), W28(x1 - 0.04, yy + 1.1)
            mb.box(p[0], p[1], ZF, q[0], q[1], 1.65, "eq_robot")      # 防爆柜（橙黄）
            yy += 1.2
        p, q = W28(x0 + 0.25, y0 + 0.1), W28(x0 + 1.55, y0 + 0.95)
        mb.box(p[0], p[1], ZF, q[0], q[1], 0.3, "eq_frame")
        ex, ey = W28(*CH["eyewash"])
        mb.box(ex - 0.05, ey - 0.05, ZF, ex + 0.05, ey + 0.05, 1.0, "eq_frame")
        mb.box(ex - 0.2, ey - 0.2, 0.95, ex + 0.2, ey + 0.2, 1.05, "eq_ng")         # 洗眼盆（红，平面上好认）
    # 机器人区地面、主通道线
    for q in acr_floor():
        zone(mb, *W28(q[0], q[1]), *W28(q[2], q[3]), "zone_cell")
    LH = WMS.get("LANE_HALF", 1)
    lanes = [(WMS["NY"] - LH, WMS["AX"][0] - 0.8), (WMS["NY"] + LH, WMS["AX"][0] - 0.8)]
    if WMS.get("SY") is not None:                                                     # 11-10 重排：南主通道可能没有，或只有东半段（SY_X0 起）
        lanes += [(WMS["SY"] - LH, WMS.get("SY_X0") or WMS["AX"][0] - 0.8), (WMS["SY"] + LH, WMS.get("SY_X0") or WMS["AX"][0] - 0.8)]
    for ly, x0 in lanes:
        mb.box(*W28(x0, ly - 0.05), ZF, *W28(WMS.get("LANE_X1", 26.6), ly + 0.05), ZF + 0.006, "line_yel")
    # 货架 + 周转箱（约六成有箱）；R2、R5 压在柱列上，柱子那一列不放箱
    LEV = WMS["LEV"]
    for g in rack_geo():                                  # 11-10 重排：两头单面排只画一半，个别排从 g["y0"] 起
        cx = g["cx"]
        for j, (ys0, y1) in enumerate(WMS["SEGY"]):
            if j not in rack_segs(g["k"]):
                continue
            y0 = g["y0"] if j == 0 else ys0
            pW, pE, _, _, y1 = rack_part(g["k"], j)        # 11-11：个别段只有一面、长度短
            yW, yE = rack_face_y(g["k"], j)                # 11-16：一面短（化学品间）——外侧立柱、横梁到这一面的北头，中间立柱到整段北头
            for xx, ye in ([(cx - 0.63, yW)] if pW else []) + [(cx, y1)] + ([(cx + 0.63, yE)] if pE else []):
                for yy in [y0 + 2.0 * i for i in range(int((ye - y0) / 2.0) + 1)] + [ye]:
                    p = W28(xx, yy)
                    mb.box(p[0] - 0.035, p[1] - 0.035, ZF, p[0] + 0.035, p[1] + 0.035, LEV[-1] + 0.4, "eq_rack_up")   # 11-30 立柱高跟层数走
            for z in LEV:
                for side, ye in ([(-1, yW)] if pW else []) + ([(1, yE)] if pE else []):
                    xf = cx + side * 0.62
                    p, q = W28(xf - 0.025, y0), W28(xf + 0.025, ye)
                    mb.box(p[0], p[1], z - 0.06, q[0], q[1], z, "eq_rack_beam")
    for code, x, y, h in WMS["SLOTS"]:
        if rng.random() < 0.62:
            mb.box(x - 0.3, y - 0.2, h, x + 0.3, y + 0.2, h + 0.28, "eq_tote")
    eq_count("周转箱货架（双面排）", sum(1 for g in rack_geo() if g["hasW"] and g["hasE"]))
    if any(not (g["hasW"] and g["hasE"]) for g in rack_geo()):
        eq_count("周转箱货架（单面排，贴柱列 / 贴墙）", sum(1 for g in rack_geo() if not (g["hasW"] and g["hasE"])))
    LAY["rack_positions"] = len(WMS["SLOTS"])
    # 入库输送线（AMR 在南面放箱，机器人在北面两个取箱口取箱）、空箱回流架
    INB, ST = WMS["INBOUND"], WMS["STAND"]
    p, q = W28(INB["x0"], INB["ly"] - 0.45), W28(INB["x1"], INB["ly"] + 0.45)
    mb.box(p[0], p[1], ZF, q[0], q[1], 0.7, "eq_frame")
    p, q = W28(INB["x0"], INB["ly"] - 0.4), W28(INB["x1"], INB["ly"] + 0.4)
    mb.box(p[0], p[1], 0.7, q[0], q[1], 0.76, "eq_belt")
    for i in range(6):
        tote(mb, *W28(INB["x0"] + 0.8 + i * 1.1, INB["ly"]), 0.76, along_y=False)
    p, q = W28(ST["x"] - 0.9, ST["ly"] - 0.45), W28(ST["x"] + 0.9, ST["ly"] + 0.45)
    mb.box(p[0], p[1], ZF, q[0], q[1], 0.7, "eq_frame")
    for k in range(4):
        tote(mb, *W28(ST["x"], ST["ly"]), 0.76 + 0.28 * k, along_y=False)
    eq_count("入库输送线", 1)
    eq_count("空箱回流架", 1)
    # 工作站（11-07 南北一列：机器人沿西边车道停靠、车头朝东，操作员在东边面朝西；u = 机器人 → 操作员，v = (uy, ux)）
    for ws in WMS["WORKSTATIONS"]:
        ux, uy = ws["ux"], ws["uy"]

        def R(o0, o1, s0, s1, ws=ws, ux=ux, uy=uy):
            xs = [ws["x"] + ux * o + uy * t + ox for o in (o0, o1) for t in (s0, s1)]
            ys = [ws["dockLy"] + uy * o + ux * t + oy for o in (o0, o1) for t in (s0, s1)]
            return min(xs), min(ys), max(xs), max(ys)
        th = ws.get("tableHalf", 0.9)          # 11-11：半宽 1.0 = 站距一半，相邻操作台连成一排
        a = R(1.5, 2.4, -th, th); mb.box(a[0], a[1], ZF, a[2], a[3], 0.9, "eq_table")
        a = R(0.9, 1.5, -0.7, 0.7); mb.box(a[0], a[1], ZF, a[2], a[3], 1.2, "eq_frame")   # 11-10 货架前沿让到 A42 车头前
        for sx, sy in ws["shelf"]:
            tote(mb, sx + ox, sy + oy, 1.25, along_y=uy != 0)
        a = R(2.29, 2.35, -0.3, 0.3); mb.box(a[0], a[1], 0.9, a[2], a[3], 1.32, "eq_dark")
        for sv in (-0.75, 0.75):
            a = R(0.91, 0.97, sv - 0.03, sv + 0.03); mb.box(a[0], a[1], ZF, a[2], a[3], 1.9, "eq_red")
    eq_count("拣选 / 备料工作站", len(WMS["WORKSTATIONS"]))
    # 机器人作业区围栏（工作站处留口）
    frames = [(w["x"] - 0.75, w["x"] + 0.75) for w in WMS["WORKSTATIONS"]]
    for line in WMS["FENCE28"]:
        for (ax, ay), (bx, by) in zip(line[:-1], line[1:]):
            if abs(ay - by) < 1e-6:
                on_ws = any(abs(w["dockLy"] + w["dir"] * 0.7 - ay) < 0.1 for w in WMS["WORKSTATIONS"])
                for s0, s1 in subtract(min(ax, bx), max(ax, bx), frames if on_ws else []):
                    p, q = W28(s0, ay - 0.03), W28(s1, ay + 0.03)
                    mb.box(p[0], p[1], ZF, q[0], q[1], 1.8, "eq_glass")
            else:
                p, q = W28(ax - 0.03, min(ay, by)), W28(ax + 0.03, max(ay, by))
                mb.box(p[0], p[1], ZF, q[0], q[1], 1.8, "eq_glass")
    # 垂直输送机（11-04）：两栋各一台料箱提升机，1F 装箱 → 2F / 3F；进箱口 28栋朝东（备料区）、26栋朝西（AMR 车道）
    for v in WMS.get("VLIFTS", []):
        x0, y0, x1, y1 = v["rect"]
        mb.box(x0, y0, ZF, x1, y1, 4.6, "eq_frame")
        t = (x1, y0 + 0.25, x1 + 0.7, y1 - 0.25) if v["inSide"] == "E" else (x0 - 0.7, y0 + 0.25, x0, y1 - 0.25)
        mb.box(t[0], t[1], ZF, t[2], t[3], 0.67, "eq_table")
        lab(P28 if v["b"] == "28" else P26, (x0 + x1) / 2 - (0.4 if UN and v["b"] == "28" else 0), y0 + 0.3 if UN and v["b"] == "28" else y0 - 1.0, "垂直输送机", 0.8)   # 11-17 28栋标在输送机上，南边让给「收货区」标签
    # 充电桩（车头前方）、待命机器人、作业中的机器人
    for c in WMS["CHARGERS"]:
        ex = abs(math.cos(c["face"])) > abs(math.sin(c["face"]))   # 11-19c ACR 充电区车头朝西：桩在车头前方 0.9–1.2 m，按 face 主方向画
        s = 1 if (math.cos(c["face"]) if ex else math.sin(c["face"])) >= 0 else -1
        if ex:
            a0, a1 = sorted((c["x"] + s * 0.9, c["x"] + s * 1.2))
            p, q = W28(a0, c["dockLy"] - 0.25), W28(a1, c["dockLy"] + 0.25)
        else:
            a0, a1 = sorted((c["dockLy"] + s * 0.9, c["dockLy"] + s * 1.2))
            p, q = W28(c["x"] - 0.25, a0), W28(c["x"] + 0.25, a1)
        mb.box(p[0], p[1], ZF, q[0], q[1], 0.65, "eq_dark")
    eq_count("ACR 充电桩", len(WMS["CHARGERS"]))
    for s in WMS["IDLE"][:3]:
        acr(mb, *W28(s["x"], s["ly"]), math.pi / 2, (False, False, False))
    acr(mb, *W28(WMS["WORKSTATIONS"][1]["x"], WMS["WORKSTATIONS"][1]["dockLy"]), WMS["WORKSTATIONS"][1]["face"], (True, False, False))
    acr(mb, *W28(WMS["AX"][3], 15.0), math.pi / 2, (True, True, False))
    acr(mb, *W28(INB["pick"]["A"], INB["dockLy"]), math.pi / 2, (True, False, False))
    eq_count("箱式仓储机器人（ACR，示意）", 6)
    if UN and WMS.get("SHIP"):                    # 无人版：K1200 潜伏顶升（1.15 × 0.82 × 0.26）停在西墙通道，码托位上各一托
        S_ = WMS["SHIP"]
        kx, ky = W28(S_["park"]["x"], S_["park"]["ly"])
        # 11-12 换成海康 F4U-1000 堆高式叉车机器人(3m)（官网 1570 × 1040 × 2434）：车头朝南，货叉 1.15 m 在南、车身和门架在北
        mb.box(kx - 0.52, ky, ZF + 0.03, kx + 0.52, ky + 0.42, 1.3, "eq_amr")
        for dx in (-0.33, 0.33):
            mb.box(kx + dx - 0.05, ky - 0.02, ZF + 0.03, kx + dx + 0.05, ky + 0.08, 2.434, "eq_dark")
            mb.box(kx + dx * 0.82 - 0.07, ky - 1.15, 0.05, kx + dx * 0.82 + 0.07, ky, 0.10, "eq_dark")
        mb.box(kx - 0.38, ky - 0.02, 2.35, kx + 0.38, ky + 0.08, 2.434, "eq_dark")
        for b in S_["build"]:
            bx_, by_ = W28(b["x"], b["ly"])
            mb.box(bx_ - 0.6, by_ - 0.5, ZF, bx_ + 0.6, by_ + 0.5, 0.14, "eq_pallet")      # 11-12 落地托盘（叉车机器人叉取；以前带支架给潜伏顶升车钻）
            mb.box(bx_ - 0.55, by_ - 0.45, 0.14, bx_ + 0.55, by_ + 0.45, 1.04, "eq_carton")
        eq_count("叉车机器人（海康 F4U-1000，搬整托）", 1)
        lab(P28, *W28(1.5, 29.2), "F4U-1000", 0)
    shelves28(mb)
    # 收货区的托盘来料
    for (lx, ly) in ((2.6, 42.2), (4.3, 42.2)) if UN else ((2.6, 42.2), (4.3, 42.2), (2.6, 44.6)):   # 11-17 无人版北边那一条改不合格品区，第三托不画了
        x, y = W28(lx, ly)
        mb.box(x - 0.6, y - 0.5, ZF, x + 0.6, y + 0.5, 0.17, "eq_pallet")
        mb.box(x - 0.55, y - 0.45, 0.17, x + 0.55, y + 0.45, 0.9, "eq_carton")
    # 标注
    n = len(WMS["SLOTS"])
    for plan in (P28, "site"):
        if UN:
            lab(plan, *W28(17.7, 14.0), "机器人货架 %d 排 × %d 层 · 共 %s 箱位" % (len(WMS["RACK_CX"]), len(LEV), format(n, ",")), 1)
        else:
            lab(plan, *W28(17.7, 14.0), "机器人货架区 · %d 排（两头单面）× %d 列 × %d 层 · %s 箱位" % (len(WMS["RACK_CX"]), WMS["COLS_PER_SEG"], len(LEV), format(n, ",")), 1)
    if UN:                                        # 三片货架各自的箱位数：北区 = 第二段；西区 = R1、R2 和 R3 的西面
        nn = sum(1 for c, *_ in WMS["SLOTS"] if int(c.split("-")[2]) > WMS["COLS_PER_SEG"])
        nw = sum(1 for c, *_ in WMS["SLOTS"] if c[:2] in ("R1", "R2") or c.startswith("R3-W"))
        if not WMS.get("CAT_ZONES"):                # 有类别分区（成品 = 西区、包材 = 北区、南区分五类）时标类别，不再标东南西北
            if nw:
                lab(P28, *W28(5.4, 18.5), "西区货架 %s 箱位（原成品仓）" % format(nw, ","), 0)
            lab(P28, *W28(21.7, 38.0), "北区货架 %s 箱位（原包材仓）" % format(nn, ","), 0)
            lab(P28, *W28(20.5, 9.2), "南区货架 %s 箱位" % format(n - nn - nw, ","), 0)
    for r in WMS["ROOMS28"]:
        if r["name"] in ("西侧层板架", "北墙层板架", "工作站操作区", "AMR 排队充电 / 入库输送线", "入库输送线 / 连廊输送线接入"):     # 窄条区名字放不下，用货架、工作站标注代替
            continue
        big = max(r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        cx, cy = ctr(big)
        cx, cy = {"出货通道": (1.8, 9.3), "物流通道": (10.25, 39.2), "收货区": (2.7, 40.95), "成品仓": (6.6, 22.0), "检验区": (3.4, 36.3),
                  "备料 / 发料区": (14.3, 43.6), "退货区": (4.5, 10.9)}.get(r["name"] if not UN else None, (cx, cy))
        if UN:
            cx, cy = {"通道（检验区东边）": (7.1, 33.1), "叉车通道": (10.5, 35.7), "检验区": (3.1, 35.2), "收货区": (3.6, 42.4), "出货通道": (1.8, 8.7), "出货装卸区": (2.3, 7.7), "退货区": (5.2, 9.2), "成品待放行区": (5.18, 10.75), "不合格品区": (3.4, 40.45), "电子仓防静电房": (23.3, 28.0), "西墙通道": (1.45, 15.0) if WMS.get("WEST_ACR", True) else (1.45, 25.4), "成品仓": (3.1, 21.5), "南侧通道": (6.8, 7.15), "电池仓通道": (17.2, 43.6), "出货待发区": (5.4, 10.1),
                      "整托 / 大件包材区": (7.9, 33.4) if any(q[0] > 5.0 for q in r["rects"]) else (5.6, 29.2), "南侧通道": (11.8, 7.5), "备料 / 发料区": (11.6, 45.4), "齐套区": (12.0, 41.6), "备料区": (12.6, 41.4), "叉车通道": (11.75, 35.1), "大件包材区": (18.84, 36.75), "ACR 充电区": (10.85, 2.4)}.get(r["name"], (cx, cy))   # 11-18 整托区挪到原工作站操作区；齐套区改回备料区；叉车通道标在北主通道北边那段   # 11-10 16:50 截图：检验区贴西墙、工作站西移后重摆   # 11-10：退货区标签往北挪，原来盖住「出货通道 · 宽 3.2 m」的「m」   # 11-10 重排重摆：收货区让开垂直输送机的标注，成品仓标在东巷道，备料区让开发料口   # 11-06 窄条区标签挪开，免得叠在一起；11-09 晚东西分重摆；11-10 检验区给门宽让位；11-10 主通道取消，北头留物流通道
        need = r.get("need")
        txt = r["name"] + (" · 宽 %.1f m" % (WMS["FORK28"]["spine"][2] - WMS["FORK28"]["spine"][0]) if r["name"] == "叉车通道" and WMS.get("FORK28") else wtxt(next((q for q in r["rects"] if q[0] <= cx <= q[2] and q[1] <= cy <= q[3]), big) if r["name"] == "电池仓通道" else big)) if r["kind"] == "walk" else r["name"] if not need else "%s %s㎡%s" % (r["name"], ("%.1f" % r["area"]).rstrip("0").rstrip(".") if r["area"] < 20 else "%d" % round(r["area"]), "（需求 %d）" % need if r["area"] < need - 3 else "")   # 11-18 小房间带一位小数（化学品间 15.5）
        lab(P28, cx + ox, cy + oy, txt, 1 if need else 0)
    w1 = WMS["WORKSTATIONS"][1]
    wz = next(r for r in WMS["ROOMS28"] if r["name"] == "工作站操作区")
    if UN:
        if w1["uy"] > 0.5:                         # 11-18 工作站挪到备料区南边一排、朝北：标在三条机器人车道上（工作站南边）
            lab(P28, *W28(16.5, 39.2), "工作站 ×%d · %d㎡（朝北，兼仓库办公）" % (len(WMS["WORKSTATIONS"]), round(wz["area"])), 1)
        else:
            lab(P28, *(W28(11.8, 39.5) if not WMS.get("KIT28") else W28(12.65, 36.9)), "工作站 ×%d · %d㎡（1 号包材拣选）" % (len(WMS["WORKSTATIONS"]), round(wz["area"])), 1)   # 11-10 16:50：工作站西移，标在最北一台的北边；11-17 那里是齐套区去 26栋 的位，改标在最北一台东边（车道、货架上）
    else:
        lab(P28, *W28(16.8, 32.75), "工作站 ×3 · 兼仓库办公 %d㎡（人面朝南）" % round(wz["area"]), 1)   # 11-10：往东 2.2 m，原来盖住「成品托盘货架 … 托位」标签的右头   # 11-10 重排：标在工作站背后的巷道
    lab(P28, *W28((INB["x0"] + INB["x1"]) / 2, INB["ly"] + 0.9), "入库口（输送线）", 0)
    lab(P28, *W28(ST["x"], ST["ly"] + 0.9), "空箱回流", 0)
    if WMS.get("LINK_CONV"):                     # 11-21 连廊输送线：AMR 充电位挪到 26栋 东南角（车头朝东一排），标在车位上
        qs = WMS["AMR_QUEUE"]
        lab(P26, qs[0]["x"], (qs[0]["y"] + qs[-1]["y"]) / 2, "AMR 充电位 ×%d" % len(qs), 0)
    else:
        q0 = WMS["AMR_QUEUE"][1]
        lab(P28, q0["x"] + 0.5, q0["y"] - 0.2, "AMR 排队充电", 0)
    c1 = WMS["CHARGERS"][1]
    if not any(r["name"] == "ACR 充电区" for r in WMS["ROOMS28"]):   # 11-19c 有「ACR 充电区」这一块时房名就是标签，不再另标
        lab(P28, *W28(c1["x"], c1["dockLy"]), "ACR 充电", 0)
    i2 = WMS["IDLE"][1 if len(WMS["IDLE"]) > 2 else 0]   # 11-09 晚：北边那组待命位（南边的会压到入库口标签）；11-27 标在检修门东边三个待命位的中间那个上，让开地牛道标签
    lab(P28, *W28(i2["x"], i2["ly"]), "ACR 待命", 0)
    if WMS.get("SY") is not None:
        lab(P28, *W28(((WMS.get("SY_X0") or 14.5) + 26.6) / 2, WMS["SY"]), "南主通道" + " · 宽 2.2 m", 0)
    lab(P28, *W28(19.5 if UN else 14.5, WMS["NY"]), "北主通道" + " · 宽 2.2 m", 0)
    # 11-11「货架之间的间隔距离、通道的宽度也要标注出来」：每条巷道、每段标货架间距（两排货架外沿之间的净宽），
    # 相邻巷道的标签南北错开；两段货架之间（北主通道）另标货架头净距。GAP_DY 可以按巷道单独挪标签（check_plan_labels.py 报相压时用）
    _cx, _sd, _fr = WMS["RACK_CX"], WMS["RACK_SIDES"], (WMS.get("RACK_FROM") or [1] * len(WMS["RACK_CX"]))
    _x0 = lambda k: _cx[k] - (0.665 if "W" in _sd[k] else 0)
    _x1 = lambda k: _cx[k] + (0.665 if "E" in _sd[k] else 0)
    for a in range(len(_cx) - 1):
        for j in sorted(set(rack_segs(a)) & set(rack_segs(a + 1))):
            if not (rack_part(a, j)[1] and rack_part(a + 1, j)[0]):     # 这一段巷道两边都要有货架面才标间距
                continue
            y0, y1 = WMS["SEGY"][j]
            if j == 0:
                y0 += (max(_fr[a], _fr[a + 1]) - 1) * WMS["SLOT_PITCH"]
            ym = ((13.5 if a == 0 else 11.4 if a % 2 == 0 else 16.4) if j == 0 else (31.0 if a % 2 == 0 else 39.0)) if UN else (y0 + y1) / 2 + (5.0 if a % 2 else -5.0)
            ym = min(max(ym, y0 + 0.6), y1 - 0.6) + GAP_DY.get((a, j), 0.0)   # 无人版按现有标签的空当定了两排位置（南段 11.4 / 16.4，北段 31 / 39）
            lab(P28, *W28((_x1(a) + _x0(a + 1)) / 2, ym), "间距 %.2f m" % (rack_part(a + 1, j)[2] - rack_part(a, j)[3]), 0)
    if len(WMS["SEGY"]) > 1:
        lab(P28, *W28(12.6, WMS["NY"]), "货架头净距 %.1f m" % (WMS["SEGY"][1][0] - WMS["SEGY"][0][1]), 0)
    LAY["unmanned"] = UN
    # 11-10「检验区需要做隔断，但是门要大一些」：隔间门标出门宽（北门标在收货区一侧，让开来料流线）
    for r in WMS["ROOMS28"]:
        if r["name"] != "检验区":
            continue
        for d in r.get("doors", []):
            w = max(d[2] - d[0], d[3] - d[1])
            pos = (d[0] + w / 2 + 2.0, d[1] + 0.75) if d[1] == d[3] else (d[0] - 1.6, (d[1] + d[3]) / 2 + 0.65)
            if UN:                                # 无人版：门宽标在检验区里、紧挨着门，让开工作站标签（11-10 16:50 多了一扇南门，标在门的北边）
                south = abs(d[1] - min(q[1] for q in r["rects"])) < 1e-6
                pos = (d[0] + w / 2 + (1.0 if south else 0.0), d[1] + (0.8 if south else -0.8))
            lab(P28, *W28(*pos), "门宽 %.1f m" % w, 0)
    CHo = WMS.get("CHEM28")
    if CHo and CHo.get("outdoor"):                   # 11-19g 化学品仓搬到楼外东南角小房：平面上是屋顶（楼外小房不剖切），名字标在屋顶上，洗眼器标在房北边的院子里
        q = CHo["rect"]
        lab(P28, *W28((CHo["out"][0] + CHo["out"][2]) / 2, (CHo["out"][1] + CHo["out"][3]) / 2), "化学品仓 %.1f㎡" % ((q[2] - q[0]) * (q[3] - q[1])), 1)
        lab(P28, *W28(CHo["eyewash"][0] + 0.9, CHo["eyewash"][1] + 1.15), "洗眼器", 0)
    elif CHo:                                        # 化学品间门外的洗眼器（11-18 15 ㎡ 那间：门开北墙，洗眼器在门西边）：标在它西北边的主通道里，不压门、不压房名
        lab(P28, *W28(CHo["eyewash"][0] - 1.2, CHo["eyewash"][1] + 0.45), "洗眼器", 0)
    if (WMS.get("ESD28") or {}).get("pdoor"):       # 11-18 防静电房北墙的人员门（申请进入、和机器人联锁）：标在门里那条巷道的北头
        d = WMS["ESD28"]["pdoor"]
        lab(P28, *(W28(d[0] - 1.6, (d[1] + d[3]) / 2) if abs(d[0] - d[2]) < 1e-6 else W28((d[0] + d[2]) / 2, d[1] - 1.3)), "人员门（联锁）", 0)   # 11-27 门改开在西墙：标在门外通道里
    lab(P28, -5.5, 72.8, "西北卷帘门：只进（RFID 入库门）", 0)
    lab(P28, -5.5, 37.2, "西南门：只出（RFID 出库门）", 0)
    if UN and WMS.get("FG_POS"):               # 11-12 南端重排：备货位、门廊北沿的护栏
        lab(P28, *W28(6.9, 6.3), "备货位 %d 托" % len(WMS["SHIP"]["staging"]), 0)
        lab(P28, -6.2, 34.2, "护栏（人车分开）", 0)


# ------------------------------------------------------------------ 连廊（Z 形）和 AMR
def link2(mb, mbroof):
    for x0, y0, x1, y1 in WMS["LINK_RECTS"]:
        mb.box(x0, y0, -0.02, x1, y1, 0.03, "eq_partition")
        mbroof.box(x0 - 0.2, y0, 3.7, x1 + 0.2, y1, 3.85, "eq_roof")
        for px, py in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            mb.box(px - 0.1, py - 0.1, ZF, px + 0.1, py + 0.1, 3.7, "eq_link")
    for (a, b, y) in ((WMS["LINK_X"][0], WMS["LINK_X"][1], 19.6), (WMS["LINK28_X"][0], WMS["LINK28_X"][1], 30.0)):
        mb.box(a, y, 3.6, b, y + 0.4, 4.1, "eq_door")                               # 两头的门（卷帘箱 / 防火门）
    LC = WMS.get("LINK_CONV")
    if LC:                                     # 11-21 连廊双层辊道输送线：从 26栋 北头端头一直到 28栋 入库线（顶升移载接进去）；上层满箱、下层空箱
        x0_, x1_ = LC["x"] - LC["w"] / 2, LC["x"] + LC["w"] / 2
        mb.box(x0_, LC["y26"], ZF, x1_, LC["y28"] + 0.45, 0.7, "eq_frame")
        mb.box(x0_ + 0.05, LC["y26"], 0.7, x1_ - 0.05, LC["y28"] + 0.45, 0.76, "eq_belt")
        for k in range(5):
            tote(mb, LC["x"], LC["y26"] + 2.2 + k * 3.1, 0.76, along_y=False)
        d_ = LC["dock"]
        outline(mb, [d_["x"] - 0.5, d_["y"] - 0.88, d_["x"] + 0.5, d_["y"] + 0.88], "line_yel", 0.04)   # AMR 对接台（车位黄框）
        mb.box(LC["j"][0] - 0.04, LC["j"][1], ZF, LC["j"][0] + 0.04, d_["y"] - 0.88, ZF + 0.01, "line_yel")
        eq_count("连廊双层辊道输送线（上层满箱、下层空箱）", 1)
        eq_count("AMR 对接台（26栋 北头，输送线端头）", 1)
    # AMR 环线标线（车间、连廊、仓库南侧）
    pts = WMS["AMR_LOOP"]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        mb.box(min(xa, xb) - 0.04, min(ya, yb) - 0.04, ZF, max(xa, xb) + 0.04, max(ya, yb) + 0.04, ZF + 0.01, "line_yel")
    D26_ = WMS.get("DOCK26")
    if LC and D26_:                            # 11-21 参观通道北头往西到垂直输送机对接口的岔道
        mb.box(D26_["amrX"] - 0.04, D26_["amrY"] - 0.04, ZF, pts[-1][0] + 0.04, D26_["amrY"] + 0.04, ZF + 0.01, "line_yel")
    for q in WMS["AMR_QUEUE"]:
        if q.get("cx") is not None:            # 11-21 26栋 东南角充电位（车头朝东）：充电桩在车头前，车位黄框，东侧通道中线到车位一段线
            mb.box(q["cx"] - 0.07, q["y"] - 0.2, ZF, q["cx"] + 0.07, q["y"] + 0.2, 0.45, "eq_dark")
            outline(mb, [q["x"] - 0.9, q["y"] - 0.52, q["cx"] - 0.1, q["y"] + 0.52], "line_yel", 0.04)
            mb.box(q["ax"], q["y"] - 0.04, ZF, q["x"] - 0.9, q["y"] + 0.04, ZF + 0.01, "line_yel")
        else:
            mb.box(q["x"] - 0.2, q["py"] - 0.07, ZF, q["x"] + 0.2, q["py"] + 0.07, 0.45, "eq_dark")   # 待命位充电桩
    eq_count("AMR 充电桩（26栋 东南角）" if LC else "AMR 充电桩（待命位）", len(WMS["AMR_QUEUE"]))
    # AMR（台数取 WMS["AMR_COUNT"]，11-12 起 3 台）：1 台在充电位，1 台在入库口放箱，1 台在北头 A11 取箱；5 台时充电位 2 台、参观通道再 1 台
    NA = WMS.get("AMR_COUNT", 5)
    for q in WMS["AMR_QUEUE"][:max(1, NA - 3)]:
        amr(mb, q["x"], q["y"], q.get("yaw", math.pi), load=True)
    L = WMS["AMR_LOOP"]
    if LC:                                     # 11-21：1 台停在对接台（车头朝北对着输送线端头）
        amr(mb, LC["dock"]["x"], LC["dock"]["y"], math.pi / 2, load=True)
    else:
        amr(mb, L[13][0], L[13][1], math.pi / 2 if WMS.get("AMR_LANE") else 0.0, load=True)
    if WMS.get("AMR_LANE"):                    # 11-12 充电位模式：AMR 间里的车道线和每个车位到车道的短线
        A_ = WMS["AMR_LANE"]
        mb.box(A_["x0"] - 0.04, A_["y"] - 0.04, ZF, A_["x1"] + 0.04, A_["y"] + 0.04, ZF + 0.01, "line_yel")
        for q in WMS["AMR_QUEUE"]:
            mb.box(q["x"] - 0.04, min(q["y"], A_["y"]), ZF, q["x"] + 0.04, max(q["y"], A_["y"]), ZF + 0.01, "line_yel")
    g = next((c for c in WMS["cells"] if c["id"] == "A11"), [c for c in WMS["cells"] if c["id"].startswith("A")][-1])   # 11-18 东排只有 8 台时取最南一台
    amr(mb, g["stop"]["x"], g["stop"]["y"], math.pi / 2 if LC else -math.pi / 2, load=True)   # 11-21 参观通道里 AMR 往北开
    if LC and NA >= 4:                         # 4 台时第 4 台在东侧通道往南
        amr(mb, L[1][0], (L[1][1] + L[2][1]) / 2, -math.pi / 2, load=True)
    if NA >= 5:
        g = next((c for c in WMS["cells"] if c["id"] == "A05"), WMS["cells"][0])
        amr(mb, g["stop"]["x"], g["stop"]["y"] - 3.0, -math.pi / 2, load=True)
    eq_count("搬运 AMR（辊道式，示意）", NA)
    for (sx, sy) in WMS.get("AMR_BAYS_SPARE", []):     # 预留车位：白线框
        outline(mb, [sx - 0.55, sy - 0.9, sx + 0.55, sy + 0.9], "line_yel", 0.04)
    if WMS.get("AMR_BAYS_SPARE"):
        sp = WMS["AMR_BAYS_SPARE"]
        lab(P28, sum(p[0] for p in sp) / len(sp), sp[0][1] + 1.75, "预留车位 ×%d" % len(sp), 0)
    LW = WMS.get("LINK_WALK")
    if LW:                                     # 11-19 连廊加宽到 4.65 m：西边地牛 / 人行道，和 AMR 车道之间一道黄线（建议做护栏）
        y0_, y1_ = WMS["LINK_RECTS"][0][1], WMS["LINK_RECTS"][0][3]
        if not LC:                             # 11-21 连廊输送线：输送线本身隔开，不再画黄线和护栏
            mb.box(LW["x1"] - 0.04, y0_, ZF, LW["x1"] + 0.04, y1_, ZF + 0.01, "line_yel")
            for yy in (y0_ + 1.2, y1_ - 1.2):
                mb.box(LW["x1"] - 0.03, yy - 0.03, ZF, LW["x1"] + 0.03, yy + 0.03, 1.1, "eq_dark")   # 护栏立柱（示意）
        lab("site", LW["x"], (y0_ + y1_) / 2 + 1.6, "地牛 / 人行", 0)
    dw = WMS["LINK_X"][1] - WMS["LINK_X"][0]
    if LC:
        eq_count("连廊（直的，双层输送线 + 地牛 / 人行道）", 1)
        eq_count("防火分隔（连廊两端门洞，卷帘下输送线断开段）", 2)
        lab("site", 14.5, 24.8, "连廊（新建）", 1)
        lab(P28, 18.9, 27.6, "连廊输送线 → 26栋 · 门洞 %.2f m" % dw, 0)
        lab(P26, 19.0, 22.4, "连廊输送线 → 28栋 · 门洞 %.2f m" % dw, 0)
        lab(P26, LC["dock"]["x"] - 1.75, LC["dock"]["y"] - 0.35, "AMR 对接台", 0)
        return
    eq_count("AGV 连廊（直的，进出两条车道 + 地牛道）" if LW else "AGV 连廊（直的，进出两条车道）", 1)
    eq_count("防火分隔（连廊两端 AGV 门）", 2)
    lab("site", 14.5, 24.8, "AGV 连廊（新建）", 1)
    lab(P28, 18.9, 27.6, ("AGV 连廊 → 26栋 · 两条车道 + 地牛道 %.2f m" if WMS.get("LINK_WALK") else "AGV 连廊 → 26栋 · 进出两条车道 %.2f m") % dw, 0)        # 11-11 连廊改直（世界 x 14.0–15.75）
    lab(P26, 19.0, 22.4, ("AGV 连廊 → 28栋 · 两条车道 + 地牛道 %.2f m" if WMS.get("LINK_WALK") else "AGV 连廊 → 28栋 · 进出两条车道 %.2f m") % dw, 0)


def flows2():
    L = WMS["AMR_LOOP"]
    LC = WMS.get("LINK_CONV")
    if LC:
        # 11-21 连廊输送线：满箱 = 参观通道往北取箱 → 北横通道 → 对接台 → 输送线上层往北 → 28栋 入库线往东到取箱口；
        # 空箱 = 东头空箱口 → 入库线下层往西 → 输送线下层往南 → 对接台 → AMR 沿东侧通道往南、南横通道往西、参观通道往北送回注塑机
        INB_, ST_, d_ = WMS["INBOUND"], WMS["STAND"], LC["dock"]
        arrow("product", [L[3], L[4], (LC["j"][0] - 0.25, L[4][1]), (d_["x"] - 0.25, d_["y"]), (LC["x"] - 0.2, LC["y26"]), (LC["x"] - 0.2, LC["y28"] + 0.15),
                          W28(INB_["pick"]["A"], INB_["ly"] + 0.15)], ("site", P26, P28))
        arrow("empty", [W28(ST_["x"], ST_["ly"] - 0.15), (LC["x"] + 0.2, LC["y28"] - 0.15), (LC["x"] + 0.2, LC["y26"]), (d_["x"] + 0.25, d_["y"]),
                        (LC["j"][0] + 0.25, L[0][1]), L[1], L[2], L[3], (L[3][0], L[3][1] + 10.0)], ("site", P26, P28))
    else:
        arrow("product", [L[i] for i in range(5, 14)], ("site", P26, P28))            # 26栋车间里取满箱 → 连廊 → 28栋入库口
        arrow("empty", [L[14], L[15], L[0], L[1], L[2], L[3], L[4], L[5]], ("site", P26, P28))   # 空箱架 → 排队 → 连廊 → 26栋
    # 11-07：工作站（拣选）→ 入库暂存区旁 → 发料口 → 垂直输送机 / 货梯；去 26栋 的料走西侧、南侧通道到南墙门
    if UN:                                        # 无人版：工作站 3–4（备料）→ 操作员背后 → 备料区发料口 → 垂直输送机
        if WMS.get("KIT28"):                       # 11-17 齐套区：2 号站配好 → 操作员背后往北 → 齐套料箱架 → 垂直输送机；整托位 → 货梯
            if WMS["WORKSTATIONS"][0]["uy"] > 0.5:   # 11-18 工作站朝北一排：2 号站（东头）操作员背后上主通道 → 往西 → 齐套料箱架
                w2 = next(w for w in WMS["WORKSTATIONS"] if w["id"] == 2)
                arrow("pick", [W28(w2["op"][0], w2["op"][1] + 0.1), W28(w2["op"][0], 41.9), W28(8.2, 41.9), W28(8.2, 42.7)], ("site", P28))
            else:
                arrow("pick", [W28(6.6, 34.84), W28(6.6, 42.35), W28(7.7, 42.35), W28(7.7, 42.7)], ("site", P28))   # 11-17 料箱架加到 2 个，南边那个挡住原来的斜线；操作员通道里往东挪 0.15 m，西边让给空箱回 2 号站那条
            arrow("pick", [W28(7.2, 43.85), W28(7.2, 44.55), W28(6.8, 44.55)], (P28,))
            arrow("pick", [W28(12.1, 43.9), W28(10.9, 43.9), W28(10.9, 45.3)], (P28,))   # 11-18 整托齐套位挪到货梯门前留空带东边
            if any(k["kind"] == "empty" for k in WMS["KIT28"]):
                # 11-17 楼上空箱（建议）：垂直输送机 1F 口（双向）出来 → 两组「去 26栋」位中间的空箱缓存架 → 操作员通道往南回 2 号站
                eb = next(k["rect"] for k in WMS["KIT28"] if k["kind"] == "empty")
                if eb[1] > 42.6:                   # 11-19c 空箱缓存架在主通道北边、整托齐套位东边：输送机口 → 主通道北沿往东 → 缓存架；缓存架 → 洗手间门前往南 → 2 号站
                    arrow("empty28", [W28(6.25, 43.95), W28(6.25, 42.4), W28((eb[0] + eb[2]) / 2, 42.4), W28((eb[0] + eb[2]) / 2, eb[1] - 0.08)], (P28,))
                    w2e = next(w for w in WMS["WORKSTATIONS"] if w["id"] == 2)
                    arrow("empty28", [W28(eb[2] + 0.08, (eb[1] + eb[3]) / 2), W28(16.3, (eb[1] + eb[3]) / 2), W28(16.3, w2e["op"][1] + 0.45)], (P28,))
                elif eb[0] > 15.0 and eb[3] <= 38.3:   # 11-19 空箱缓存架在大件包材巷道北头：输送机口 → 主通道往东 → 工作站一排东头和化学品间之间往南 → 缓存架
                    arrow("empty28", [W28(6.25, 43.95), W28(6.25, 41.25), W28(15.55, 41.25), W28(15.55, eb[3] + 0.08)], (P28,))
                elif eb[0] > 12.0:                 # 11-18 空箱缓存架在工作站一排东头：输送机口 → 主通道往东 → 缓存架 → 2 号站
                    arrow("empty28", [W28(6.25, 43.95), W28(6.25, 41.25), W28((eb[0] + eb[2]) / 2, 41.25), W28((eb[0] + eb[2]) / 2, eb[3] + 0.1)], (P28,))
                    arrow("empty28", [W28(eb[0] - 0.05, eb[3] + 0.35), W28(eb[0] - 0.55, eb[3] + 0.35)], (P28,))
                else:
                    arrow("empty28", [W28(6.25, 43.95), W28(6.25, 39.9), W28(7.5, 39.9), W28(7.5, 39.3)], (P28,))
                    arrow("empty28", [W28(6.95, 38.75), W28(6.3, 38.75), W28(6.3, 35.6)], (P28,))
        else:
            arrow("pick", [W28(6.55, 35.2), W28(6.55, 43.2), W28(7.8, 45.4), W28(7.0, 45.4)], ("site", P28))   # 11-10 16:50：操作员背后（lx 7.0）往北
    else:
        arrow("pick", [W28(12.4, 32.3), W28(10.7, 32.3), W28(10.7, 43.0), W28(7.9, 45.4), W28(7.2, 45.4)], ("site", P28))   # 11-10 重排：工作站 → 物流通道 → 发料口 → 垂直输送机
    # 11-10 主通道取消改放成品货架：物流通道 → 成品仓东巷道（lx 5.6–7.6）→ 东排南头空出的那块 → 原主通道南头（并进南侧通道，避开 lx 9 柱子）
    # 11-10 重排：备料区 → 物流通道 → 成品仓北头横通道 → 东巷道（lx 5.6–7.6）直通南侧通道 → 南墙门内（避开 lx 9 柱子）→ 连廊
    if UN:
        # 11-10 16:50 检验区贴西墙以后：备料区 → 工作站操作员背后（lx 7.2）→ 整托区中间通道 → 西墙通道往南 → 南侧通道 → 南墙门（人、小车；检验区只留北门，整托不走这条）
        # 11-11 连廊改直成单车道，人和地牛不再走连廊：去 26栋 的料从西南门出、走室外到 26栋 西北卷帘门（或交给 AMR 带过去，待定）
        if WMS.get("KIT28"):
            # 11-17 齐套区：去 26栋 的整托 / 推车位 → 收货区 → 西北卷帘门出（操作员身后 0.6 m 整托过不去）→ 室外往南 → 26栋 西北卷帘门 → 物流通道北头、
            # 和 AMR 共用垂直输送机南边那段（machines 北头到楼梯间只有约 2 m）→ 26栋 货梯门 → 上 2F / 3F；26栋3F 成品原路回、从 28栋 西南门进成品仓
            o26 = [k["rect"] for k in WMS["KIT28"] if k["kind"] == "out26"]
            ox26 = (min(q[0] for q in o26) + max(q[2] for q in o26)) / 2       # 11-18 去 26栋 的位挪到叉车通道西边（从两个位中间起）
            # 11-19 26栋1F 按实测柱位、B01 机位：进卷帘门后 ly 43.75 往东，斜插过 B01 北头，货梯西边那根柱子南边进货梯（原来 ly 45.45 那条托盘会擦柱子）
            arrow("kit26", [W28(ox26, max(q[3] for q in o26) + 0.05), W28(ox26, 41.6), W28(1.2, 41.6), W28(-2.5, 41.6), (-4.5, 68.0), (-4.5, 13.75), (8.0, 13.75), (9.4, 14.8), (11.6, 14.8), (11.6, 16.9)], ("site", P28, P26))
            # 11-17 去 26栋 的料箱齐套：2 号站 → 仓储机器人 → 南头空箱回流架 → 输送线回程层 → AMR 回程（连廊那段同空箱回流）→ 26栋 物流通道北头的对接口 → 垂直输送机
            w2 = next(w for w in WMS["WORKSTATIONS"] if w["id"] == 2)
            k0 = [W28(w2["x"], w2["dockLy"]), W28(w2["x"], 26.12)] if w2["uy"] > 0.5 else [W28(9.6, 34.84), W28(10.61, 34.84), W28(10.61, 26.12)]   # 11-18 2 号站朝北：顺本站车道往南
            if WMS.get("LINK_CONV"):           # 11-21 齐套箱跟空箱一起走输送线下层回 26栋 对接台，AMR 绕一圈送到垂直输送机对接口
                LC_ = WMS["LINK_CONV"]
                arrow("kit26b", k0 + [W28(13.245, 26.12), W28(13.245, 8.17), W28(25.6, 8.17), W28(25.6, 4.32), (LC_["x"] + 0.35, LC_["y28"] - 0.25), (LC_["x"] + 0.35, LC_["y26"])], ("site", P28, P26))
            else:
                arrow("kit26b", k0 + [W28(13.245, 26.12), W28(13.245, 8.17), W28(25.6, 8.17), W28(25.6, 4.57), W28(14.6, 4.57), W28(14.6, 3.1)], ("site", P28))
            FK = WMS.get("FORK28")
            if FK:                                 # 11-18 楼上下来的成品整托：货梯 → 叉车通道 → 北主通道西头 → 成品仓东墙 AGV 门 → 东巷道
                sx, dy = (FK["spine"][0] + FK["spine"][2]) / 2, (FK["door"][1] + FK["door"][3]) / 2
                nx = (FK["spineN"][0] + FK["spineN"][2]) / 2 if FK.get("spineN") else sx   # 11-19k 北段西移，ly 31 处错开
                jog = [W28(nx, FK["spineN"][1] + 0.4), W28(sx, FK["spineN"][1] - 0.4)] if FK.get("spineN") else []
                arrow("fork28", [W28(10.92, 45.3), W28(10.92, 42.4), W28(nx, 41.8)] + jog + [W28(sx, dy), W28(FK["door"][0] - 0.99, dy), W28(FK["door"][0] - 0.99, 19.0)], (P28,))
                pkn = [s for s in WMS.get("SHELVES28", []) if s["block"] == "PK" and s["rect"][0] > 15]   # 11-27 中排东移到 lx 12.72，只取东排
                pe = [s["rect"][2] for s in pkn if s.get("face") == "E"]
                pw = [s["rect"][0] for s in pkn if s.get("face") == "W"]
                spN = (WMS.get("FORK28") or {}).get("spineN")
                if spN and pkn and all(abs(s["rect"][0] - spN[2]) < 0.05 or abs(s["rect"][2] - spN[0]) < 0.05 for s in pkn):
                    pkn = []                       # 11-19k 大件包材货架就在叉车通道两边，fork28 那条已经画了
                if pkn and (not pe or not pw or min(pw) - max(pe) >= 1.8):   # 11-19j 两排面对面、中间不够叉车（< 1.8 m）就不画叉车进巷道
                    pass
                else:
                    pkn = []
                if pkn:                            # 11-18 大件包材（北）：叉车通道 → 北主通道西段往东 → 货架西边的巷道（11-19c 货架朝东：东边 lx 18.28–20.09 那条）
                    ax = pkn[0]["rect"][2] + 1.2 if pkn[0].get("face") == "E" else min(pkn[0]["rect"][0] - 1.025, WMS["WORKSTATIONS"][1]["laneX"])   # 11-19f 东边巷道 2.4 m，走中线；11-27 东排贴墙朝西，叉车借最东那条工作站车道从柱子西边过
                    arrow("fork28b", [W28(sx + 0.4, 28.6), W28(sx + 0.4, 26.0), W28(ax, 26.0), W28(ax, max(s["rect"][3] for s in pkn) - 1.0)], (P28,))
            # 11-17 26栋3F 成品回 28栋：货梯下 1F → 西北卷帘门 → 室外（比去程线靠西 0.8 m）→ 28栋 西南门 → 出货装卸区 → 成品仓
            PS = WMS.get("PASS28")
            if PS:                                 # 11-19「改走连廊」：货梯 → 连廊（加宽后走西边地牛道 x 13.72；旧路线借东车道时画在车道东边 0.3 m）→ AMR 间 → 检修门 → 南侧通道 → 出货装卸区 → 东巷道口南门
                rt = [(x + 0.3, y) if abs(x - 16.37) < 0.01 else (x, y) for x, y in PS["route"]]
                arrow("ship26", rt + [W28(7.305, rt[-1][1] - 30.0), W28(7.305, 10.3)], ("site", P28, P26))
            else:
                arrow("ship26", [(11.0, 16.9), (11.0, 14.45), (9.7, 14.45), (8.0, 13.4), (-0.6, 13.4), (-5.3, 13.4), (-5.3, 38.4), (-0.6, 38.4), W28(1.9, 8.4)], ("site", P28, P26))   # 11-19 同三维演示：出货梯往南、贴 B01 北头斜插到 ly 43.4 出卷帘门（原 ly 45.6 / 42.4 那条擦柱子和 B01）
            D26 = WMS.get("DOCK26")
            if D26:
                # 11-17 对接口双向：26栋 楼上的空箱从垂直输送机下来，AMR 放下齐套箱后带走，下一圈给注塑机
                arrow("empty", [(D26["rect"][0] + 0.3, D26["amrY"] - 0.45), (D26["amrX"] + 0.45, D26["amrY"] - 0.45)], ("site", P26))
                arrow("kit26b", [(D26["amrX"], D26["amrY"] - 4.0), (D26["amrX"], D26["amrY"]), ((D26["rect"][0] + D26["rect"][2]) / 2, D26["amrY"])], ("site", P26))
        else:
            arrow("kit26", [W28(9.8, 42.9), W28(6.55, 42.9), W28(6.55, 31.05), W28(2.4, 31.05), W28(2.4, 7.6), W28(-2.5, 7.6), (-4.5, 30.0), (-4.5, 13.0), (-0.6, 13.0)], ("site", P28))   # 11-12：西墙通道 → 托盘货架西巷道
    else:
        arrow("kit26", [W28(9.8, 42.0), W28(9.8, 33.6), W28(6.6, 33.6), W28(6.6, 7.1), W28(10.1, 7.1), W28(10.1, 2.0),
                        W28(11.6, 2.0), W28(11.6, -1.5)], ("site", P28))
    arrow("raw", [(-48.0, 60.0), (-30.0, 60.0), (-14.0, 66.0), (-8.0, 72.8), (-2.2, 72.8), (0.6, 72.8), W28(1.6 if UN else 4.5, 42.8), W28(1.6 if UN else 4.5, 38.4)], ("site", P28))  # 28栋大门 → 西北卷帘门 → 收货 → 检验区（11-10 隔断，经北门进）
    if WMS.get("RAW26"):                          # 11-17 注塑原料（建议，待注塑部确认）：货车停西侧装卸口 → 进门贴楼梯北墙往东 → 原料区 → 干燥 / 中央供料站
        rt = WMS["RAW26"]["route"]
        arrow("resin", rt, (P26,))
        arrow("resin", [(-46.0, -29.8), (-12.0, -29.8), (-12.0, rt[0][1])] + rt, ("site",))   # 总图从 26栋大门（G107）画起
    # 11-07 北进南出：成品仓 → 北头主通道 → 人行通道（11-09 车道东边，南头横穿车道）、西侧通道 → 西南出货门（RFID 出库门）
    if UN:                                        # 无人版：码托位 → 整托区中间通道 → 西墙通道（K1200）→ 出货待发区 → 西南门
        arrow("ship", [W28(3.055, 22.0), W28(3.055, 7.0), W28(-2.5, 7.0)], ("site", P28))   # 11-12：码托位 → K1200 → 托盘货架西巷道 → 西南门
    else:
        arrow("ship", [W28(2.4, 26.0), W28(2.4, 8.6), W28(1.9, 7.2), W28(-2.5, 7.2)], ("site", P28))   # 11-09 晚东西分：成品仓在西半边，往南直接到西南出货门
    # 11-09 东北角没有出口（按实拍纠正）：东北角往西 → 包材北巷道 → 通道 → 备料区 → 收货区 → 西北卷帘门（示意，待消防设计）
    arrow("evac", ([W28(25.0, 44.0), W28(19.1, 44.0), W28(19.1, 41.95), W28(-0.8, 41.95)] if WMS.get("KIT28") else [W28(26.0, 45.4), W28(13.0, 45.4), W28(13.0, 42.6), W28(-0.8, 42.6)]) if UN else [W28(26.0, 45.0), W28(15.6, 45.0), W28(15.6, 41.8), W28(-0.8, 41.8)], (P28,))   # 11-09 方案 C：东北角是电池仓，从包材北巷道东头算


# ------------------------------------------------------------------ 渲染
# ------------------------------------------------------------------ 3F 连廊（26栋3F ↔ 28栋3F）
BRIDGE_3F = [[19.4, 20.0, 22.4, 23.4], [7.2, 23.4, 22.4, 26.4], [7.2, 26.4, 10.2, 30.0]]   # 同 floors_upper.py，世界坐标
BRIDGE_COLS = [(7.4, 23.35), (13.0, 23.35), (19.6, 23.35), (22.2, 23.35), (7.4, 26.6), (13.0, 26.6), (19.0, 26.6), (22.2, 26.6)]  # 避开 1F 连廊


def bridge3f(mb):
    """Z 形封闭连廊：钢桥面、下实上玻璃、浅色屋面；两头接外墙（26栋北墙 y 20、28栋南墙 y 30）；钢柱避开 1F AGV 连廊。"""
    rects = BRIDGE_3F
    for x0, y0, x1, y1 in rects:
        mb.box(x0, y0, Z2 - 0.5, x1, y1, Z2, "eq_link")
        mb.box(x0 - 0.1, y0, Z2 + 3.0, x1 + 0.1, y1, Z2 + 3.15, "eq_roof")
    for i, r in enumerate(rects):
        for h, at, a, b in ((True, r[1], r[0], r[2]), (True, r[3], r[0], r[2]), (False, r[0], r[1], r[3]), (False, r[2], r[1], r[3])):
            if h and (abs(at - 20.0) < 0.01 or abs(at - 30.0) < 0.01):
                continue                                                # 接外墙的两头
            segs = [(a, b)]
            for j, q in enumerate(rects):                             # 和相邻一段共用的边不砌
                if j == i:
                    continue
                if h and (abs(q[1] - at) < 0.01 or abs(q[3] - at) < 0.01):
                    c0, c1 = q[0], q[2]
                elif not h and (abs(q[0] - at) < 0.01 or abs(q[2] - at) < 0.01):
                    c0, c1 = q[1], q[3]
                else:
                    continue
                segs = [s for s0, s1 in segs for s in ((s0, min(s1, c0)), (max(s0, c1), s1)) if s[1] - s[0] > 0.05]
            for s0, s1 in segs:
                lo, hi = at - 0.05, at + 0.05
                for z0, z1, role in ((Z2, Z2 + 1.0, "eq_partition"), (Z2 + 1.0, Z2 + 2.7, "eq_glass"), (Z2 + 2.7, Z2 + 3.0, "eq_link")):
                    if h:
                        mb.box(s0, lo, z0, s1, hi, z1, role)
                    else:
                        mb.box(lo, s0, z0, hi, s1, z1, role)
    for x, y in BRIDGE_COLS:
        mb.box(x - 0.2, y - 0.2, 0.0, x + 0.2, y + 0.2, Z2 - 0.5, "eq_link")
    for a, b, y in ((19.7, 22.1, 20.0), (7.5, 9.9, 30.0)):              # 两头的防火门
        mb.box(a, y - 0.12, Z2, b, y + 0.12, Z2 + 2.6, "eq_door")
    eq_count("3F 连廊（26栋3F ↔ 28栋3F，Z 形约 22 m，外宽 3 m，示意）", 1)


def render_layout2():
    os.makedirs(LAY_DIR, exist_ok=True)
    sc = bpy.context.scene
    apply_state("eco")
    cam = camera()
    sun = bpy.data.objects.get("太阳")
    sun_rot = sun.rotation_euler.copy()
    pairs = make_cutaway(3.5)
    roof = bpy.data.objects.get("连廊_屋面")
    b3 = bpy.data.objects.get("连廊_3F")                 # 3F 连廊：剖切图（平面、鸟瞰）里楼只剩 1F，不画；另出一张不剖切的外景
    sun.rotation_euler = (-Vector((-0.22, -0.3, 0.93)).normalized()).to_track_quat("-Z", "Y").to_euler()
    set_cut(pairs, True, roof)
    if b3:
        b3.hide_render = True
    cam.data.type = "ORTHO"
    PLANS = {P26: (13.5, -5.0, 64.0, (2000, 3000)), P28: (13.5 + WHO["ox"], 55.0, 64.0, (2000, 3000)),   # 28栋居中（11-17 起 ox = 0）
             "site": (-4.0, 25.0, 132.0, (2200, 3300))}
    for name, (cx, cy, scale, res) in PLANS.items():
        LAY["plans"][name] = {"cx": cx, "cy": cy, "scale": scale, "res": list(res)}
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
    cam.data.type = "PERSP"
    sun.rotation_euler = sun_rot
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    AERIAL = {
        "鸟瞰_26栋注塑车间": ((-28.0, -36.0, 40.0), (13.5, -4.0, 0.0), 26),
        "鸟瞰_28栋仓库": ((-36.0 + WHO["ox"], 14.0, 44.0), (13.5 + WHO["ox"], 56.0, 0.0), 26),
        "鸟瞰_两栋与连廊": ((-48.0, -42.0, 70.0), (11.0, 26.0, 0.0), 24),
        "近景_连廊": ((29.0, 11.0, 12.0), ((WMS["LINK_X"][0] + WMS["LINK_X"][1]) / 2 - 2.4, 26.0, 0.5), 22),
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
    set_cut(pairs, False, roof)
    if b3 and not (VIEWS_SEL and "外景_3F连廊" not in VIEWS_SEL):
        b3.hide_render = False
        cam.location = Vector((33.0, 31.0, 30.0))                   # 东北高处往两栋之间的院子看下去
        cam.rotation_euler = (Vector((14.5, 25.0, 9.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 24
        sc.render.filepath = os.path.join(LAY_DIR, "外景_3F连廊.png")
        bpy.ops.render.render(write_still=True)
        print("saved", sc.render.filepath)
    lamps_on(True)
    sc.view_settings.exposure = 0.7
    XL = WMS["AMR_LOOP"][3][0] if WMS.get("LINK_CONV") else WMS["AMR_LOOP"][7][0]   # 参观通道（11-21 连廊输送线时环线只有 5 个点）
    INTERIOR = {
        "室内_注塑车间物流通道": ((XL, -24.6, 1.7), (XL, 15.0, 1.4), 18),
        "室内_仓储货架巷道": ((W28(WMS["AX"][3], 0)[0], 38.4, 1.9), (W28(WMS["AX"][3], 0)[0], 60.0, 1.7), 20),
        # 无人版 11-10 16:50（工作站挨着检验区）：站在备料区南沿、工作站车道北头，往西南看一列工作站（右手检验区隔断，左手 R5 货架）
        # 11-18 工作站挪到备料区南边一排、朝北：站在主通道西头（货梯门前西边），往东南看工作站一排、叉车通道和三条机器人车道
        # 11-19c 工作站一排和叉车通道东移 1.33 m：看的点跟着往东 1.3 m
        "室内_工作站与备料区": ((W28(9.4, 42.3)[0], W28(9.4, 42.3)[1], 1.75), (W28(14.5, 35.6)[0], W28(14.5, 35.6)[1], 0.9), 20) if UN and WMS["WORKSTATIONS"][0]["uy"] > 0.5 else
        ((W28(12.0, 43.2)[0], W28(12.0, 43.2)[1], 1.75), (W28(8.8, 33.5)[0], W28(8.8, 33.5)[1], 1.0), 20) if UN else
        ((W28(10.2, 38.2)[0], W28(10.2, 38.2)[1], 1.75), (W28(12.8, 30.6)[0], W28(12.8, 30.6)[1], 1.0), 20),   # 11-10 重排：从物流通道往东南看货架北头的工作站（左手是包材仓）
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
    with open(os.path.join(MODEL_DIR, "布局参数v2.json"), "w", encoding="utf-8") as f:
        json.dump(LAY, f, ensure_ascii=False, indent=1)
    print("layout json saved")


def build_layout2():
    lay_materials()
    v2_materials()
    C = coll("生产布局v2")
    mb, mbroof = MB(), MB()
    hall26(mb)
    hall28(mb)
    link2(mb, mbroof)
    mb.build("生产布局_设备", C, merge=False)
    mbroof.build("连廊_屋面", C, merge=False)
    # bridge3f(mb)   # 3F 连廊 11-04 已去掉
    mb.build("连廊_3F", C, merge=False)
    flows2()


if "layout2" in ACT:
    build_layout2()
    apply_state("eco")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODEL_DIR, "稔田厂区_生产布局v2.blend"), compress=True, copy=True)
    render_layout2()
