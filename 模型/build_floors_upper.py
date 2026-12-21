# -*- coding: utf-8 -*-
"""26栋、28栋 2F / 3F 三维模型（网页漫游用）。排布数据在 floors_upper.py（FLOORS、CORES、CORRIDOR、COLS），本脚本只负责建模。
每层一个模型：外墙（东西两面按柱距开窗，28栋西墙按排布备注开吊装卷帘门）、柱子、楼梯、货梯、洗手间、各房间隔墙和门、
产线、设备和家具示意、房间名。坐标：x = lx（从西墙往东），y = ly（从南墙往北），z 向上，楼面 z = 0。
墙和门的规则：
  - 车间、房间（没有母车间的）都砌隔墙；子房间有门或是会议室、实验室、设备房才砌墙，没写门的自动在朝母车间的一面开门；
    共用办公区里的办公卡位、车间里的暂放区不砌墙，只在地上画色块。
  - 门洞是「这条线上的墙都开口」：子房间的门也会开在母车间的外墙上。
家具、设备都是示意尺寸；碰到柱子的不放。

用法（Blender 读不了 DLP 加密的脚本文件，用 Git Bash 的 cat 管道拼接）：
  cd 模型 && cat cad_upper_data.py floors_upper.py i18n_en.py build_floors_upper.py | FU_ACT=build,web \
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup \
    --python-expr "import sys;exec(sys.stdin.buffer.read().decode('utf-8'))"
FU_ACT：build / web（web 放最后，会把文字转成网格）。输出 网页/楼上各层/model/<26-2F 等>.glb，再跑 export_floors_upper_web.py。
"""
import json
import math
import os

import bmesh
import bpy

ROOT = r"D:\稔田新办公楼"
WEB_DIR = os.path.join(ROOT, "网页", "楼上各层", "model")
ACT = os.environ.get("FU_ACT", "build,web").split(",")

H_EXT = 3.9                         # 层内净高（层高 4.2 扣楼板）
T_EXT = 0.2                         # 外墙厚（外皮 0 / 27、0 / 50，内皮 0.2 / 26.8、0.2 / 49.8）
H_PART, T_PART = 3.0, 0.1           # 新砌隔墙 3 m 高、不封顶（同 1F）
SILL, HEAD = 0.9, 2.7               # 窗台、窗顶
FILE_KEY = {"26栋2F": "26-2F", "26栋3F": "26-3F", "28栋2F": "28-2F", "28栋3F": "28-3F"}
ROLLER = {"28栋2F": (26.4, 29.4), "28栋3F": (5.0, 8.0)}   # 西墙吊装卷帘门（ly 范围）：2栋现场有 2F 中部、3F 靠楼梯各一樘，位置按排布备注估
BAYS = [0.2] + WALL_COLS + [49.8]
EPS = 0.02
DEPT = {"注塑部": (246, 196, 150), "仓库": (176, 204, 236), "生产部": (196, 228, 190), "品质部": (247, 228, 156),
        "PE部": (218, 200, 238), "PMC": (178, 222, 216), "大货采购": (242, 204, 218), "法规部": (228, 210, 186),
        "人力资源部": (242, 190, 184), "公共": (214, 216, 218)}   # 同 make_floor_plans.py


def P(u, v):
    return u, v


def srgb(c):
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c[:3]) + (1.0,)


# =============================================================================== 网格（同 build_injection_26.py）
class MB:
    def __init__(self):
        self.v, self.f, self.fr, self.fs = [], [], [], []

    def poly(self, pts, role, smooth=False):
        i = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(i, i + len(pts))))
        self.fr.append(role)
        self.fs.append(smooth)

    def cyl(self, axis, a, b, s0, s1, r, role, n=12, caps=True):
        """12-01 轴向圆柱（侧面平滑着色）：axis 'z' 时 (a, b) = (x, y)、s 是 z；'x' 时 (a, b) = (y, z)、s 是 x；'y' 时 (a, b) = (x, z)、s 是 y。"""
        s0, s1 = sorted((s0, s1))
        if s1 - s0 < 1e-5 or r < 1e-5:
            return
        flip = axis == "y"                               # (x, z) 平面逆时针在 y 轴向看是反的，翻一下保证法线朝外

        def p3(s, t):
            c, d = a + r * math.cos(t), b + r * math.sin(t)
            return (c, d, s) if axis == "z" else ((s, c, d) if axis == "x" else (c, s, d))
        ts = [2 * math.pi * k / n for k in range(n)]
        for k in range(n):
            q = [p3(s0, ts[k]), p3(s0, ts[(k + 1) % n]), p3(s1, ts[(k + 1) % n]), p3(s1, ts[k])]
            self.poly(q[::-1] if flip else q, role, smooth=True)
        if caps:
            top, bot = [p3(s1, t) for t in ts], [p3(s0, t) for t in ts[::-1]]
            self.poly(top[::-1] if flip else top, role)
            self.poly(bot[::-1] if flip else bot, role)

    def box(self, x0, y0, z0, x1, y1, z1, role, skip=()):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        z0, z1 = sorted((z0, z1))
        if x1 - x0 < 1e-5 or y1 - y0 < 1e-5 or z1 - z0 < 1e-5:
            return
        F = {
            "-x": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
            "+x": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            "-y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            "+y": [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
            "-z": [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
            "+z": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        }
        for k, pts in F.items():
            if k not in skip:
                self.poly(pts, role)

    def pbox(self, u0, v0, u1, v1, z0, z1, role, pf=P, skip=()):
        x0, y0 = pf(u0, v0)
        x1, y1 = pf(u1, v1)
        self.box(x0, y0, z0, x1, y1, z1, role, skip)

    def build(self, name, coll):
        if not self.f:
            return None
        roles = sorted(set(self.fr))
        ridx = {r: i for i, r in enumerate(roles)}
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for poly, r, sm in zip(me.polygons, self.fr, self.fs):
            poly.material_index = ridx[r]
            poly.use_smooth = sm
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(me)
        bm.free()
        for r in roles:
            me.materials.append(MATS[r])
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        self.v, self.f, self.fr, self.fs = [], [], [], []
        return ob


# =============================================================================== 材质、文字
MATS = {}
FONTS = {}


def mat(name, col, rough=0.5, metal=0.0, emit=None, emit_s=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        o = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(b.outputs[0], o.inputs[0])
    b.inputs["Base Color"].default_value = srgb(col)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = srgb(emit)
        b.inputs["Emission Strength"].default_value = emit_s
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
    m.diffuse_color = srgb(col)
    return m


def build_materials():
    S = MATS
    S["slab"] = mat("楼板", (0.62, 0.63, 0.62), 0.9)
    S["corr"] = mat("地坪_走廊", (0.91, 0.91, 0.89), 0.5)
    S["core_fl"] = mat("地坪_楼梯间", (0.8, 0.81, 0.82), 0.7)
    S["wall"] = mat("外墙内侧", (0.93, 0.93, 0.91), 0.8)
    S["core"] = mat("现有墙", (0.83, 0.83, 0.81), 0.8)
    S["part"] = mat("隔墙_彩钢板", (0.97, 0.97, 0.98), 0.45)
    S["wall_top"] = mat("墙顶剖切", (0.25, 0.26, 0.28), 0.8)
    S["panel"] = mat("隔墙_装配式岩棉板", (0.45, 0.62, 0.85), 0.35, 0.1)      # 11-19 装配式可拆装隔墙（冲磁房、排废房）：浅蓝，和普通隔墙分开
    S["panel_seam"] = mat("装配式墙板_铝条", (0.2, 0.25, 0.32), 0.4, 0.5)
    S["glass"] = mat("玻璃", (0.7, 0.84, 0.9), 0.05, alpha=0.3)
    S["fence"] = mat("围网_玻璃隔断", (0.74, 0.84, 0.9), 0.1, alpha=0.28)
    S["glass_door"] = mat("玻璃门", (0.55, 0.8, 0.9), 0.05, alpha=0.42)     # 比固定玻璃深一点，看得出是门扇（11-10）
    S["door"] = mat("实体门_木", (0.66, 0.5, 0.36), 0.55)
    for d_ in "东南西北":                                # 12-16 定了开向的门（DOOR_SWING_FIXED）：材质名带「开向X」，厂区三维页照它开，不自己挑
        S["door_" + d_] = mat("实体门_木_开向" + d_, (0.66, 0.5, 0.36), 0.55)
    S["slide_door"] = mat("推拉门扇", (0.55, 0.8, 0.9), 0.05, alpha=0.42)   # 12-03 推拉门：名字不带「实体门 / 玻璃门」，厂区三维页不会把它当平开门转开
    S["handle"] = mat("门拉手", (0.82, 0.83, 0.84), 0.25, 0.9)
    S["frame"] = mat("窗框", (0.55, 0.58, 0.62), 0.3, 0.7)
    S["roller"] = mat("卷帘", (0.6, 0.63, 0.66), 0.35, 0.6)
    S["column"] = mat("柱子", (0.72, 0.73, 0.72), 0.85)
    S["stair"] = mat("楼梯", (0.66, 0.67, 0.66), 0.8)
    S["void"] = mat("楼梯井", (0.22, 0.23, 0.24), 0.9)
    S["rail"] = mat("栏杆", (0.3, 0.32, 0.35), 0.4, 0.6)
    S["lift"] = mat("电梯门", (0.78, 0.79, 0.8), 0.25, 0.9)
    S["toilet"] = mat("洁具", (0.97, 0.97, 0.97), 0.2)
    S["bench"] = mat("工作台", (0.86, 0.87, 0.86), 0.5)
    S["belt"] = mat("流水线皮带", (0.15, 0.16, 0.17), 0.6)
    S["desk"] = mat("台面_白", (0.95, 0.95, 0.93), 0.5)
    S["desk_leg"] = mat("桌脚", (0.35, 0.36, 0.38), 0.4, 0.6)
    S["chair"] = mat("网椅_灰", (0.42, 0.44, 0.47), 0.7)
    S["sofa"] = mat("沙发_布", (0.52, 0.43, 0.36), 0.9)       # 11-27 接待区沙发、吧凳坐垫
    S["cabinet"] = mat("柜体", (0.8, 0.81, 0.82), 0.4, 0.3)
    S["locker"] = mat("更衣柜", (0.62, 0.7, 0.78), 0.4, 0.3)
    S["m_white"] = mat("设备_白", (0.9, 0.91, 0.9), 0.35)
    S["m_grey"] = mat("设备_浅灰", (0.7, 0.72, 0.74), 0.4)
    S["m_dark"] = mat("设备_深灰", (0.14, 0.15, 0.16), 0.5)
    S["m_teal"] = mat("设备_青", (0.15, 0.5, 0.55), 0.4)
    S["screen"] = mat("屏幕", (0.1, 0.2, 0.3), 0.2, emit=(0.35, 0.6, 0.9), emit_s=1.2)
    S["aging"] = mat("老化工位灯", (0.95, 0.75, 0.3), 0.4, emit=(1.0, 0.7, 0.25), emit_s=1.5)
    S["shower"] = mat("风淋室", (0.82, 0.84, 0.87), 0.3, 0.8)
    S["rack_up"] = mat("货架立柱", (0.17, 0.3, 0.58), 0.4, 0.5)
    S["rack_beam"] = mat("货架横梁", (0.96, 0.52, 0.1), 0.4, 0.3)
    S["rack_deck"] = mat("货架层板", (0.75, 0.77, 0.78), 0.4, 0.6)
    S["carton"] = mat("纸箱", (0.74, 0.58, 0.4), 0.8)
    S["tote"] = mat("周转箱", (0.13, 0.36, 0.78), 0.5)
    S["pallet"] = mat("卡板", (0.62, 0.47, 0.3), 0.8)
    S["fabric"] = mat("布料", (0.85, 0.8, 0.88), 0.9)
    S["zone"] = mat("预留区虚线", (0.24, 0.43, 0.75), 0.5)
    S["aisle_line"] = mat("通道线_黄", (0.98, 0.78, 0.1), 0.5)
    # 12-01 设备外观（照实物：铝型材线体、防静电台垫、工业缝纫机头、裁断机、绣花机线锥、热收缩炉……）和占位框
    S["al"] = mat("铝型材", (0.78, 0.8, 0.82), 0.35, 0.8)
    S["esd"] = mat("防静电台垫_绿", (0.2, 0.48, 0.36), 0.65)
    S["belt_g"] = mat("PVC皮带_绿", (0.1, 0.34, 0.2), 0.5)
    S["led"] = mat("LED灯管", (0.98, 0.98, 0.95), 0.3, emit=(1.0, 0.98, 0.92), emit_s=1.6)
    S["sew_head"] = mat("缝纫机头_白", (0.94, 0.94, 0.91), 0.28)
    S["chrome"] = mat("镀铬", (0.86, 0.87, 0.89), 0.15, 1.0)
    S["steel"] = mat("不锈钢", (0.72, 0.73, 0.74), 0.3, 0.9)
    S["paint_blue"] = mat("设备漆_蓝", (0.12, 0.36, 0.7), 0.45)
    S["paint_olive"] = mat("设备漆_军绿", (0.42, 0.48, 0.36), 0.55)
    S["paint_orange"] = mat("设备漆_橙", (0.93, 0.45, 0.12), 0.45)
    S["pp_board"] = mat("裁断板_PP白", (0.95, 0.95, 0.92), 0.7)
    S["btn_red"] = mat("急停_红", (0.85, 0.08, 0.08), 0.4, emit=(0.9, 0.1, 0.1), emit_s=0.3)
    S["btn_green"] = mat("按钮_绿", (0.1, 0.7, 0.2), 0.4, emit=(0.1, 0.8, 0.25), emit_s=0.3)
    S["lamp_y"] = mat("三色灯_黄", (0.95, 0.75, 0.1), 0.4, emit=(1.0, 0.75, 0.1), emit_s=0.6)
    S["glass_dark"] = mat("观察窗_深色", (0.12, 0.14, 0.18), 0.05, 0.3)
    S["leadglass"] = mat("铅玻璃窗", (0.55, 0.45, 0.2), 0.08, 0.2)
    S["film"] = mat("收缩膜卷", (0.84, 0.9, 0.95), 0.12)
    S["tunnel_red"] = mat("热收缩炉_红", (0.72, 0.12, 0.1), 0.4)
    S["curtain"] = mat("炉口门帘", (0.08, 0.08, 0.09), 0.8)
    S["uv_glow"] = mat("UV灯光", (0.45, 0.3, 0.9), 0.3, emit=(0.55, 0.35, 1.0), emit_s=1.2)
    S["amber"] = mat("胶筒_琥珀", (0.85, 0.55, 0.15), 0.2)
    S["tape"] = mat("封箱胶带", (0.7, 0.55, 0.32), 0.5)
    S["fabric2"] = mat("布料_蓝", (0.32, 0.45, 0.66), 0.9)
    S["foam"] = mat("海绵垫料_灰", (0.62, 0.64, 0.66), 0.95)
    for k, c in (("r", (0.82, 0.12, 0.14)), ("y", (0.95, 0.78, 0.12)), ("b", (0.12, 0.3, 0.8)), ("g", (0.12, 0.6, 0.3)),
                 ("w", (0.95, 0.95, 0.93)), ("k", (0.1, 0.1, 0.11)), ("p", (0.9, 0.45, 0.65))):
        S["th_" + k] = mat("绣花线_" + k, c, 0.7)
    S["ph"] = mat("设备占位框", (0.18, 0.55, 1.0), 0.4, emit=(0.18, 0.55, 1.0), emit_s=0.8)   # 设备尺寸表的长 × 宽 × 高（网页可开关）
    S["txt"] = mat("文字_深", (0.08, 0.09, 0.1), 0.6)
    S["txt_grey"] = mat("文字_灰", (0.4, 0.42, 0.45), 0.6)
    S["txt_red"] = mat("文字_红", (0.85, 0.15, 0.15), 0.6)
    S["txt_blue"] = mat("文字_蓝", (0.15, 0.35, 0.72), 0.6)


def tint(dept, kind, sub):
    """地面颜色：同平面图（仓位深一点，休息、会议浅一点，子房间略深）；无尘车间偏蓝。"""
    c = DEPT.get(dept, DEPT["公共"])
    if kind == "store":
        c = tuple(int(v * 0.86) for v in c)
    elif kind in ("rest", "meeting"):
        c = tuple(int(v + (255 - v) * 0.55) for v in c)
    elif kind in ("room", "lab") and sub:
        c = tuple(int(v * 0.93) for v in c)
    elif kind == "clean":
        c = tuple(int(v * 0.6 + w * 0.4) for v, w in zip(c, (205, 228, 248)))
    return c


def floor_mat(dept, kind, sub):
    key = "fl_%s_%s_%d" % (dept, kind, sub)
    if key not in MATS:
        MATS[key] = mat("地坪_%s_%s%s" % (dept, kind, "_子" if sub else ""), tuple(v / 255 for v in tint(dept, kind, sub)), 0.45)
    return key


def font(key="cnb"):
    paths = {"cn": r"C:\Windows\Fonts\msyh.ttc", "cnb": r"C:\Windows\Fonts\msyhbd.ttc"}
    if key not in FONTS:
        try:
            FONTS[key] = bpy.data.fonts.load(os.environ.get("FU_FONT") or paths[key], check_existing=True)
        except Exception:
            FONTS[key] = None
    return FONTS[key]


def _wu(s):
    """字宽估算（按字号倍数）：汉字 1，其余约 0.56；多行取最长一行。"""
    return max(sum(1.0 if "一" <= ch <= "鿿" or ch in "，（）：；、→" else 0.56 for ch in ln) for ln in s.split("\n"))


def _text1(coll, name, body, size, x, y, z, rot_z, role, fkey):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    f = font(fkey)
    if f:
        cu.font = f
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = 0.004
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(MATS[role])
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, rot_z)
    ob.visible_shadow = False
    coll.objects.link(ob)
    return ob


def text(coll, body, size, x, y, z, rot_z=0.0, role="txt", fkey="cnb", body_en=None, size_en=None, tag=""):
    """地上 / 墙顶的字。中英文各一份（11-03：要中英双语）：中文物体名「字_<tag><前 12 字>」，英文「字_en_<tag>…」，网页按语言只显示一份。
    tag：「房」= 房间名（厂区三维页另用浮动标签，把它藏掉），「题」= 楼层标题。英文没给就查术语表，查不到就停，免得模型漏英文。"""
    ob = _text1(coll, "字_" + tag + body[:12], body, size, x, y, z, rot_z, role, fkey)
    if body_en is None:
        body_en = en(body)
        if body_en is None:
            raise SystemExit("术语表缺：" + body)
    if size_en is None:                                  # 英文字母窄：按字宽比缩，不小于中文字号的 0.6
        size_en = size * max(0.6, min(1.0, _wu(body) / max(0.1, _wu(body_en))))
    _text1(coll, "字_en_" + tag + body_en[:12], body_en, size_en, x, y, z, rot_z, role, fkey)
    return ob


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


# =============================================================================== 平面几何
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


def union(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1] + 1e-6:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def edges_of(rects, split=False):
    """房间外框 → [(h, at, a, b)]：h = 水平线（y = at，x 从 a 到 b）。同一房间多个矩形的共边不算（split 的房间各矩形各成一间，共边保留）。"""
    out = []
    for i, r in enumerate(rects):
        for h, at, a, b in ((True, r[1], r[0], r[2]), (True, r[3], r[0], r[2]), (False, r[0], r[1], r[3]), (False, r[2], r[1], r[3])):
            cuts = []
            if not split:
                for j, q in enumerate(rects):
                    if j == i:
                        continue
                    if h and (abs(q[1] - at) < EPS or abs(q[3] - at) < EPS):
                        cuts.append((q[0], q[2]))
                    if not h and (abs(q[0] - at) < EPS or abs(q[2] - at) < EPS):
                        cuts.append((q[1], q[3]))
            out += [(h, at, s0, s1) for s0, s1 in subtract(a, b, cuts)]
    return out


CUR = {"inner": (0.2, 26.8, 0.2, 49.8), "fl": None}   # 正在建的楼层（11-17 起每层外形不同）


def on_exterior(h, at):
    x0, x1, y0, y1 = CUR["inner"]
    return (h and (abs(at - y0) < EPS or abs(at - y1) < EPS)) or (not h and (abs(at - x0) < EPS or abs(at - x1) < EPS))


def inside(pt, rects, m=0.0):
    return any(r[0] + m <= pt[0] <= r[2] - m and r[1] + m <= pt[1] <= r[3] - m for r in rects)


def overlaps(q, r, m=0.0):
    return min(q[2], r[2]) - max(q[0], r[0]) > -m and min(q[3], r[3]) - max(q[1], r[1]) > -m


COL_RECTS = [[x - 0.25, y - 0.25, x + 0.25, y + 0.25] for x, y in COLS] \
    + [[0.2, y - 0.25, 0.55, y + 0.25] for y in WALL_COLS] + [[26.45, y - 0.25, 26.8, y + 0.25] for y in WALL_COLS]


AVOID = []                          # 摆家具时另外要让开的矩形（母车间里的子房间）


def clear_of_cols(q, m=0.05):
    return not any(overlaps(q, c, m) for c in COL_RECTS + AVOID)


def parent_of(fl, r):
    return next((p for p in fl["rooms"] if p["name"] == r.get("parent")), None)


def walled(fl, r):
    return room_walled(fl, r)                           # 规则在 floors_upper.py，围网计算和平面图共用


def auto_door(fl, r):
    """没写门的子房间：在朝母车间（且不朝别的房间）的最长一面中间开 1 m 门。"""
    par = parent_of(fl, r)
    others = [q for q in fl["rooms"] if q is not r and q is not par and walled(fl, q)]
    best = None
    for h, at, a, b in edges_of(r["rects"], r.get("split")):
        if b - a < 1.4 or on_exterior(h, at):
            continue
        m = (a + b) / 2
        for sgn in (-1, 1):
            pt = (m, at + sgn * 0.4) if h else (at + sgn * 0.4, m)
            if inside(pt, r["rects"]) or not inside(pt, par["rects"]) or any(inside(pt, q["rects"]) for q in others):
                continue
            # 一般选最长的一面；会议室选最短的一面——门对着桌子一头，长边两侧是椅子，门开在长边会被椅子堵住
            shorter = r["kind"] == "meeting"
            if best is None or ((b - a < best[3] - best[2]) if shorter else (b - a > best[3] - best[2])):
                best = (h, at, a, b)
    if best is None:
        return []
    h, at, a, b = best
    m = (a + b) / 2
    if h:
        for cx in (9.0, 18.0):                          # 门别开在柱子上
            if abs(m - cx) < 0.8:
                m = cx + (0.8 if m >= cx else -0.8)
        return [[m - 0.5, at, m + 0.5, at]]
    return [[at, m - 0.5, at, m + 0.5]]


def room_doors(fl, r):
    return r["doors"] or (auto_door(fl, r) if walled(fl, r) and r.get("parent") else [])


def door_line(d):
    if abs(d[1] - d[3]) < EPS:
        return True, d[1], min(d[0], d[2]), max(d[0], d[2])
    return False, d[0], min(d[1], d[3]), max(d[1], d[3])


def far_edge(q, doors):
    """矩形离门最远的长边：'s' / 'n' / 'w' / 'e'。"""
    cands = ["s", "n"] if (q[2] - q[0]) >= (q[3] - q[1]) else ["w", "e"]
    def dist(side):
        p = {"s": ((q[0] + q[2]) / 2, q[1]), "n": ((q[0] + q[2]) / 2, q[3]), "w": (q[0], (q[1] + q[3]) / 2), "e": (q[2], (q[1] + q[3]) / 2)}[side]
        return min((math.hypot(p[0] - (d[0] + d[2]) / 2, p[1] - (d[1] + d[3]) / 2) for d in doors), default=99)
    return max(cands, key=dist)


# =============================================================================== 结构：楼板、外墙、柱子、楼梯、货梯、洗手间
def rollers_of(key):
    """外墙上的吊装卷帘门 [(墙 S/N/W/E, 起, 止)]：按实测还原的层取图上标的「卷闸门」；老数据按 ROLLER（西墙）。"""
    fl = FLOORS[key]
    if fl.get("source") != "cad":
        return [("W",) + ROLLER[key]] if key in ROLLER else []
    W_, D_ = fl_shell(fl)["W"], fl_shell(fl)["D"]
    out = []
    for e in fl.get("equip_cad", []):
        q = e.get("seg")
        if not q or "卷" not in e["name"]:
            continue
        if abs(q[1] - q[3]) < 0.05:
            side = "S" if q[1] < D_ / 2 else "N"
            out.append((side, min(q[0], q[2]), max(q[0], q[2])))
        else:
            side = "W" if q[0] < W_ / 2 else "E"
            out.append((side, min(q[1], q[3]), max(q[1], q[3])))
    return out


def shell(mb, key):
    fl = FLOORS[key]
    sh = fl_shell(fl)
    W_, D_, t_ = sh["W"], sh["D"], sh["t"]
    mb.pbox(0, 0, W_, D_, -0.2, 0.0, "slab")
    rl = rollers_of(key)
    # 南北外墙整面（3F 连廊处开 2.6 m 高门洞、卷帘门处开洞）；东西外墙按柱距开窗（窗台 0.9、窗顶 2.7）
    door = BRIDGE_DOORS.get(key)
    for side, y0, y1 in (("S", 0.0, t_), ("N", D_ - t_, D_)):
        mb.pbox(0, y0, W_, y1, H_EXT, H_EXT + 0.02, "wall_top")
        cuts = [(a, b, 2.6, "door") for sd, a, b in ([door] if door else []) if sd == side] + [(a, b, 3.4, "roller") for sd, a, b in rl if sd == side]
        x = 0.0
        for a, b, hh, kind in sorted(cuts):
            mb.pbox(x, y0, a, y1, 0, H_EXT, "wall")
            mb.pbox(a, y0, b, y1, hh, H_EXT, "wall")
            if kind == "door":
                for xx in (a - 0.08, b):                 # 防火门门框
                    mb.pbox(xx, y0 - 0.05, xx + 0.08, y1 + 0.05, 0, 2.6, "frame")
            else:
                mb.pbox(a, y0 + 0.05, b, y1 - 0.05, 0, hh, "roller")
            x = b
        mb.pbox(x, y0, W_, y1, 0, H_EXT, "wall")
    if fl.get("col_rects"):                             # 按实测还原的层：窗间按西墙上的柱子分（柱子之间开窗）
        wc = sorted(q for q in fl["col_rects"] if q[0] < 1.0)
        bays = [t_] + [v for q in wc for v in (q[1], q[3]) if t_ + 0.3 < q[1] and q[3] < D_ - t_ - 0.3] + [D_ - t_]
    else:
        bays = BAYS
    for x0, x1, west in ((0.0, t_, True), (W_ - t_, W_, False)):
        roller = next(((a, b) for sd, a, b in rl if sd == ("W" if west else "E")), None)
        mb.pbox(x0, t_, x1, D_ - t_, H_EXT, H_EXT + 0.02, "wall_top")
        for a, b in zip(bays[:-1], bays[1:]):
            wa, wb = a + 0.6, b - 0.6
            if roller and a < roller[0] < b:
                ra, rb = roller
                mb.pbox(x0, a, x1, ra, 0, H_EXT, "wall")
                mb.pbox(x0, rb, x1, b, 0, H_EXT, "wall")
                mb.pbox(x0, ra, x1, rb, 3.0, H_EXT, "wall")
                mb.pbox(x0 + 0.05, ra, x1 - 0.05, rb, 0, 3.0, "roller")
                mb.pbox(x1, ra - 0.1, x1 + 0.35, rb + 0.1, 3.0, 3.35, "roller")
                continue
            if wb - wa < 1.2:
                mb.pbox(x0, a, x1, b, 0, H_EXT, "wall")
                continue
            mb.pbox(x0, a, x1, wa, 0, H_EXT, "wall")
            mb.pbox(x0, wb, x1, b, 0, H_EXT, "wall")
            mb.pbox(x0, wa, x1, wb, 0, SILL, "wall")
            mb.pbox(x0, wa, x1, wb, HEAD, H_EXT, "wall")
            mb.pbox(x0 + 0.09, wa, x1 - 0.09, wb, SILL, HEAD, "glass")
            mb.pbox(x0 + 0.06, wa, x1 - 0.06, wb, SILL - 0.04, SILL, "frame")
            n = max(1, round((wb - wa) / 1.5))
            for k in range(1, n):
                y = wa + (wb - wa) * k / n
                mb.pbox(x0 + 0.06, y - 0.03, x1 - 0.06, y + 0.03, SILL, HEAD, "frame")
    for c in COL_RECTS:
        mb.pbox(c[0], c[1], c[2], c[3], 0, H_EXT, "column")


def stairs(mb, r, door):
    """现有楼梯：门口一侧是平台，往西两跑——一跑上楼（台阶），一跑下楼（梯井，栏杆挡住）。"""
    x0, y0, x1, y1 = r
    xl = x0 + 0.674 * (x1 - x0)                         # 平台和梯段的分界（老数据 0.2–9.4 时就是 6.4）
    ym = (y0 + y1) / 2
    near_s = door[1] > ym                               # 门在北边（南楼梯）：上楼跑放北半边，下楼跑放南半边
    up = (ym, y1) if near_s else (y0, ym)
    down = (y0, ym) if near_s else (ym, y1)
    n = 12
    st = (xl - x0 - 0.2) / n
    for k in range(n):
        mb.pbox(xl - (k + 1) * st, up[0] + 0.08, xl - k * st, up[1] - 0.08, 0, 0.175 * (k + 1), "stair")
    mb.pbox(x0, down[0], xl, down[1], 0.0, 0.006, "void")
    for k in range(n):                                  # 往下的台阶画成井里一级级的深色条
        mb.pbox(xl - (k + 1) * st + 0.02, down[0] + 0.1, xl - k * st - 0.02, down[1] - 0.1, 0.006, 0.008, "stair")
    yr = down[1] if near_s else down[0]
    mb.pbox(x0 + 0.2, yr - 0.03, xl, yr + 0.03, 0, 1.05, "rail")       # 两跑之间的栏杆
    mb.pbox(xl - 0.03, down[0] + 0.05, xl + 0.03, down[1] - 0.05, 0, 1.05, "rail")   # 平台边栏杆


# 仅在漫游中示意 100 mm 离地间隙，板材实高从底边算起。
WC_BOTTOM = 0.10
WC_TOP = WC_BOTTOM + WC_PANEL_MM / 1000


def cubicle_leaf(mb, x, y, angle):
    """与匠芯平面一致，600 宽的隔间门向内微启 15°。"""
    c, s = math.cos(angle), math.sin(angle)
    xy = [(x + u*c - v*s, y + u*s + v*c) for u, v in
          ((0, -0.01), (0.60, -0.01), (0.60, 0.01), (0, 0.01))]
    low = [(a, b, WC_BOTTOM) for a, b in xy]
    high = [(a, b, WC_TOP) for a, b in xy]
    mb.poly(low[::-1], "door")
    mb.poly(high, "door")
    for j in range(4):
        mb.poly([low[j-1], low[j], high[j], high[j-1]], "door")


def seated_wc(mb, bounds):
    """落地式短款水箱和座圈，外缘与平面占位共用。"""
    x0, y0, x1, y1 = bounds
    y = (y0+y1)/2
    mb.pbox(x0, y0, x0+.125, y1, .04, .74, "toilet")
    mb.pbox(x0+.125, y-.125, x0+.24, y+.125, .15, .36, "toilet")
    mb.cyl("z", x0+.0625, y, .74, .746, .023, "m_dark")
    def ring(cx, rx, ry, h):
        return [(cx+rx*math.cos(i*math.pi/16), y+ry*math.sin(i*math.pi/16), h) for i in range(32)]
    rings = [ring(x1-.25, .145, .116, .005), ring(x1-.25, .14, .109, .16),
             ring(x1-.216, .216, .171, .34), ring(x1-.216, .216, .171, .40),
             ring(x1-.216, .164, .124, .40), ring(x1-.216, .115, .079, .24)]
    for low, high in zip(rings, rings[1:]):
        for i in range(len(low)):
            mb.poly([low[i-1], low[i], high[i], high[i-1]], "toilet", smooth=True)
    mb.poly(rings[0][::-1], "toilet")
    mb.poly(rings[-1], "m_dark")


def toilet_fixtures(mb, key):
    """按匠芯平面的洁具外轮廓建模。洁具安装高度只供漫游示意。"""
    path = os.environ.get("RT_TOILETS") or os.path.join(ROOT, "模型", "卫生间_匠芯1128.json")
    if not os.path.isfile(path):
        path = os.path.join(os.path.dirname(globals().get("__file__", "")), "卫生间_匠芯1128.json")
    with open(path, encoding="utf-8") as src:
        wc = toilet_layout(key, json.load(src)[key])
    for fx in wc["fixtures"]:
        x0, y0, x1, y1 = fx["box"]
        if fx["kind"] == "小便斗":
            mb.pbox(x0, y0, x1, y1, 0.46, 1.04, "toilet")
            continue
        x, y = (x0+x1)/2, (y0+y1)/2
        if key == "28栋1F":
            north = y > sum(wc["clip"][1::2]) / 2
            front = wc["clip"][3] - 1.23 if north else wc["clip"][1] + 1.33
            cubicle_leaf(mb, x-.30, front, math.radians(15 if north else -15))
        elif key == "26栋2F":
            north = y > 48
            cubicle_leaf(mb, x+0.30, 48.69 if north else 47.35, math.radians(165 if north else 195))
        else:
            if key == "26栋3F":
                front = 13.82 if x < 14 else 16.16
            else:
                front = 13.77 if x < 14 else (16.11 if key == "28栋2F" else 16.17)
            cubicle_leaf(mb, front, y-0.30, math.radians(105))
        if fx["kind"] == "坐便器":
            seated_wc(mb, fx["box"])
            continue
        mb.pbox(x0, y0, x1, y1, 0.012, 0.05, "toilet")
        mb.pbox(x0+0.13, y0+0.13, x1-0.13, y1-0.13, 0.05, 0.055, "m_dark")

    def counter(a, b, c, d, basins):
        mb.pbox(a, b, c, d, 0.78, 0.82, "desk")
        for x in basins:
            mb.pbox(x-0.225, b+0.06, x+0.225, b+0.41, 0.82, 0.86, "toilet")

    if key == "28栋1F":
        x0, y0, _, y1 = wc["clip"]
        counter(x0+3.31, y1-.55, x0+4.84, y1, [x0+3.70, x0+4.45])
        for north in (True, False):
            wall = y1 if north else y0+.10
            front = wall + (-1.23 if north else 1.23)
            start = x0+.1
            for fx in sorted(wc["fixtures"], key=lambda f: f["box"][0]):
                a,b,c,d = fx["box"]
                if ((b+d) > y0+y1) != north:
                    continue
                x = (a+c)/2
                mb.pbox(x+.525, min(front,wall), x+.545, max(front,wall), WC_BOTTOM, WC_TOP, "part")
                mb.pbox(start, front-.01, x-.30, front+.01, WC_BOTTOM, WC_TOP, "part")
                start = x+.30
            mb.pbox(start, front-.01, x0+3.31, front+.01, WC_BOTTOM, WC_TOP, "part")
    elif key == "26栋2F":
        counter(15.60, 49.29, 17.72, 49.89, [16.241, 17.086])
        for wall, front in [(46.13, 47.30), (49.89, 48.74)]:
            end = 12.58
            for x, edge in [(13.033, 13.537), (14.04, 14.543), (15.047, 15.55)]:
                mb.pbox(edge-0.05, min(wall, front), edge+0.05, max(wall, front), WC_BOTTOM, WC_TOP, "part")
                mb.pbox(end, front-0.05, x-0.30, front+0.05, WC_BOTTOM, WC_TOP, "part")
                end = x + 0.30
            mb.pbox(end, front-0.05, 15.60, front+0.05, WC_BOTTOM, WC_TOP, "part")
    elif key == "26栋3F":
        counter(14.92, 47.21, 16.06, 47.71, [15.49])
        for left, front, lo, hi, centers in [(12.58, 13.81, 46.13, 49.89, [46.85, 48.06, 49.28]),
                                            (14.92, 16.15, 47.71, 49.89, [48.325, 49.375])]:
            end = lo
            for n, y in enumerate(centers):
                if n:
                    joint = (y + centers[n-1])/2
                    mb.pbox(left, joint-0.01, front, joint+0.01, WC_BOTTOM, WC_TOP, "part")
                mb.pbox(front-0.01, end, front+0.01, y-0.30, WC_BOTTOM, WC_TOP, "part")
                end = y + 0.30
            mb.pbox(front-0.01, end, front+0.01, hi, WC_BOTTOM, WC_TOP, "part")
        mb.pbox(17.43, 48.84, 17.88, 48.86, WC_BOTTOM, WC_TOP, "part")
    else:
        # 28 栋两层隔间和小便斗隔板均已有 CAD 线段。
        dx = 0.06 if key == "28栋3F" else 0
        counter(14.87+dx, 46.19, 16.01+dx, 46.69, [15.44+dx])


def cores(mb, Ct, fitted=False):
    toilet_fixtures(mb, CUR["key"])
    for c in fl_cores(CUR["fl"]):
        r = c["rects"][0]
        if not fitted:
            mb.pbox(r[0], r[1], r[2], r[3], 0, 0.004, "core_fl")
        cdoor = c["doors"][0] if c["doors"] else [r[0], r[3], r[2], r[3]]
        if "楼梯" in c["name"]:
            stairs(mb, r, cdoor)
        elif "货梯" in c["name"] or "电梯" in c["name"]:
            mb.pbox(r[0] + 0.3, r[1] + 0.4, r[2] - 0.3, r[3] - 0.3, 0.004, 0.01, "m_dark")
            d = cdoor
            mb.pbox(d[0], d[1] + 0.06, d[2], d[1] + 0.14, 0, 2.4, "lift")       # 电梯门（关着）
            mb.pbox(d[0] - 0.15, d[1] + 0.06, d[0], d[1] + 0.2, 0, 2.6, "frame")
            mb.pbox(d[2], d[1] + 0.06, d[2] + 0.15, d[1] + 0.2, 0, 2.6, "frame")
        x, y = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        text(Ct, c["name"].replace("（现有）", ""), 0.55, x, y + (0.6 if "楼梯" in c["name"] else 0), H_EXT + 0.05, role="txt_grey")


def bridge(mb, Ct, key, C):
    """3F 连廊（Z 形）：桥面、两侧下实上玻璃、玻璃顶；本楼这头接外墙门洞，对面楼那头画成关着的门（楼上各层页走到这里切到对面楼）。
    那扇门单独成一个物体「<楼层>_连廊门」：厂区三维页把两栋放在一起，要藏掉它才走得过去。"""
    if key not in BRIDGE_DOORS:
        return
    rects = bridge_local(key)
    own = 50.0 if key.startswith("26") else 0.0          # 本楼外墙外皮
    far = 60.0 if key.startswith("26") else -10.0        # 对面楼外墙外皮
    for q in rects:
        mb.pbox(q[0], q[1], q[2], q[3], -0.35, 0.0, "slab")
        mb.pbox(q[0], q[1], q[2], q[3], 0.0, 0.004, "corr")
        mb.pbox(q[0], q[1], q[2], q[3], 2.9, 2.95, "glass")
    for h, at, a, b in edges_of(rects):
        if h and abs(at - own) < EPS:
            continue
        m = (a + b) / 2
        sgn = 1 if inside((m, at + 0.2) if h else (at + 0.2, m), rects) else -1   # 墙往桥里收 0.1
        lo, hi = sorted((at, at + sgn * 0.1))
        box = (lambda z0, z1, role: mb.pbox(a, lo, b, hi, z0, z1, role)) if h else (lambda z0, z1, role: mb.pbox(lo, a, hi, b, z0, z1, role))
        if h and abs(at - far) < EPS:                    # 对面楼的门：整面墙 + 关着的门扇，单独成物体
            md = MB()
            md.pbox(a, lo, b, hi, 0, 2.95, "wall")
            ca = (a + b) / 2
            md.pbox(ca - 1.2, lo - 0.02, ca + 1.2, hi + 0.02, 0, 2.6, "lift")
            md.build(key + "_连廊门", C)
            continue
        box(0, 1.0, "wall")
        box(1.0, 2.6, "glass")
        box(2.6, 2.95, "frame")
    to = "28栋 3F" if key.startswith("26") else "26栋 3F"
    b = rects[1]
    text(Ct, "3F 连廊 → " + to, 0.42, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 0.02)


# =============================================================================== 隔墙和门
def walls(mb, fl, extra_doors):
    """隔墙 3 m 高、不封顶；无尘车间外墙做到顶（实际还要封吊顶、装高效送风，模型不画吊顶，方便看里面）。"""
    if cad_walls(fl) is not None:                       # 按实测还原的层：图上的隔墙原样（门洞已经断开），3 m 高、不封顶
        for h, at, a, b, t, typ in cad_walls(fl):
            if typ == "其它" and CUR["key"].startswith("28") and (at if h else a) >= 45.2 and 12.5 <= (a if h else at) <= 17.3:
                q = (a, at-t/2, b, at+t/2) if h else (at-t/2, a, at+t/2, b)
                mb.pbox(*q, WC_BOTTOM, WC_TOP, "part")
                continue
            t = max(0.08, t)
            if typ == "洁净隔墙":
                from clean_partitions import panel_parts
                for lo, hi, win in panel_parts(fl, h, at, a, b):
                    rect = (lo, at-t/2, hi, at+t/2) if h else (at-t/2, lo, at+t/2, hi)
                    if win is None:
                        mb.pbox(*rect, 0, H_PART, "part")
                    else:
                        mb.pbox(*rect, 0, win["sill"], "part")
                        mb.pbox(*rect, win["sill"], win["top"], "glass")
                        mb.pbox(*rect, win["top"], H_PART, "part")
                continue
            if typ == "玻璃":
                for z0, z1, mr in ((0, 0.1, "part"), (0.1, H_PART - 0.05, "glass"), (H_PART - 0.05, H_PART, "wall_top")):
                    mb.pbox(*((a, at - t / 2, b, at + t / 2) if h else (at - t / 2, a, at + t / 2, b)), z0, z1, mr)
                continue
            q = (a, at - t / 2, b, at + t / 2) if h else (at - t / 2, a, at + t / 2, b)
            if typ == "装配式":                          # 11-19 装配式可拆装隔墙：浅蓝墙板，底边铝踢脚，每 1.2 m 一道竖向铝条（板缝）
                mb.pbox(*q, 0.1, H_PART, "panel")
                g = (a, at - t / 2 - 0.006, b, at + t / 2 + 0.006) if h else (at - t / 2 - 0.006, a, at + t / 2 + 0.006, b)
                mb.pbox(*g, 0, 0.1, "panel_seam")
                n = max(1, int(round((b - a) / 1.2)))
                for i in range(1, n):
                    s_ = a + (b - a) * i / n
                    mb.pbox(*((s_ - 0.012, g[1], s_ + 0.012, g[3]) if h else (g[0], s_ - 0.012, g[2], s_ + 0.012)), 0.1, H_PART, "panel_seam")
                mb.pbox(*q, H_PART, H_PART + 0.02, "wall_top")
                continue
            mb.pbox(*q, 0, H_PART, "part")
            mb.pbox(*q, H_PART, H_PART + 0.02, "wall_top")
        return
    part, full, core, glass, priv = [], [], [], [], []
    for c in fl_cores(fl):
        core += [e for e in edges_of(c["rects"]) if not on_exterior(e[0], e[1])]
    for r in fl["rooms"]:
        if walled(fl, r):
            (full if r["kind"] == "clean" else priv if r.get("private") else glass if r.get("glass") else part).extend(
                e for e in edges_of(r["rects"], r.get("split")) if not on_exterior(e[0], e[1]))
    doors = [door_line(d) for d in extra_doors] + [door_line(d) for d in fl.get("open", [])]   # open：整段敞开，不砌墙
    for c in fl_cores(fl):
        doors += [door_line(d) for d in c["doors"]]
    for r in fl["rooms"]:
        doors += [door_line(d) for d in room_doors(fl, r)]

    def lines(segs):
        g = {}
        for h, at, a, b in segs:
            g.setdefault((h, round(at, 2)), []).append((a, b))
        return {k: union(v) for k, v in g.items()}

    core_l, full_l, part_l, glass_l, priv_l = lines(core), lines(full), lines(part), lines(glass), lines(priv)

    def merged(*maps):
        return {k: [iv for m in maps for iv in m.get(k, [])] for k in set().union(*maps)}

    def emit(lmap, hgt, role, minus=None):
        for (h, at), ivs in lmap.items():
            for a, b in ivs:
                cuts = [(d[2], d[3]) for d in doors if d[0] == h and abs(d[1] - at) < 0.06]
                if minus:
                    cuts += minus.get((h, at), [])
                for s0, s1 in subtract(a, b, cuts):
                    t = T_PART if role in ("part", "glass") else 2 * T_PART
                    if role == "glass":                  # 玻璃隔断（11-05）：底座 + 玻璃 + 顶框
                        for z0, z1, mr in ((0, 0.1, "part"), (0.1, hgt - 0.05, "glass"), (hgt - 0.05, hgt, "wall_top")):
                            if h:
                                mb.pbox(s0, at - t / 2, s1, at + t / 2, z0, z1, mr)
                            else:
                                mb.pbox(at - t / 2, s0, at + t / 2, s1, z0, z1, mr)
                        continue
                    if h:
                        mb.pbox(s0, at - t / 2, s1, at + t / 2, 0, hgt, role)
                        mb.pbox(s0, at - t / 2, s1, at + t / 2, hgt, hgt + 0.02, "wall_top")
                    else:
                        mb.pbox(at - t / 2, s0, at + t / 2, s1, 0, hgt, role)
                        mb.pbox(at - t / 2, s0, at + t / 2, s1, hgt, hgt + 0.02, "wall_top")

    emit(core_l, H_EXT, "core")
    emit(full_l, H_EXT, "part", minus=core_l)
    # 和现有墙、无尘车间外墙重合的部分不再砌一道
    # 有隐私需要的房间（private，11-10）四面都是实墙：和玻璃隔断房间共用的那段也砌实墙
    emit(priv_l, H_PART, "part", minus=merged(core_l, full_l))
    emit(glass_l, H_PART, "glass", minus=merged(core_l, full_l, priv_l))
    # 其余和玻璃隔断重合的段按玻璃算，不再砌实墙
    emit(part_l, H_PART, "part", minus=merged(core_l, full_l, priv_l, glass_l))


DOOR_H = 2.1                        # 门高：12-03 按匠芯 11-30 施工图门型（1600×2100、900×2100）改 2.1 m（原 2.2）；和 make_door_vm.UPPER_DOOR_H 一致
OPEN_H = 2.35                       # 没门扇的门洞高：匠芯图注「门洞无特别标注高度为 2350 mm」
SHOWER_TOP = 2.35                   # 风淋室顶面（entries_model：侧板 2.2 m、顶板 2.2–2.35）


def door_swing_fixed(key):
    """12-16 用户「小的房间应该要往外面开门吧，不然太挤了」：老化房角上两间小房（floors_upper.XFMR28 / XFMR26，带电池半成品间、老化房变压房）
    的门固定往外开（开向老化房），门扇不进小房间。返回 [(门段, 开向 东 / 南 / 西 / 北)]，开向 = 门扇开好后在墙的哪一边，按门在小房的哪道墙上定。
    别的门还由厂区三维页按门后空间自己挑开向（示意）。"""
    src = (FLOORS.get(key) or {}).get("mirror_of") or key   # 12-16 晚 26栋3F 套用 28栋2F（floors_upper._mirror26_3f）：两间小房和门从 28栋2F 映射过来
    cfg = globals().get({"28栋2F": "XFMR28", "26栋3F": "XFMR26"}.get(src, ""))
    if not cfg:
        return []
    x0, y0, x1, y1 = cfg["rect"]
    ds = [cfg["door_bat"], cfg["door_xf"]]
    if src != key:                                       # 同 _mirror26_3f：墙按柱网映射（mir26），门只平移中心、宽度不变
        (x0, y0), (x1, y1) = mir26(x0, y0), mir26(x1, y1)
        def md(s):
            (cx, cy), hx, hy = mir26((s[0] + s[2]) / 2, (s[1] + s[3]) / 2), (s[2] - s[0]) / 2, (s[3] - s[1]) / 2
            return [cx - hx, cy - hy, cx + hx, cy + hy]
        ds = [md(d) for d in ds]
    out = []
    for d in ds:
        h, at, a, b = door_line(d)
        out.append(((h, at, a, b), ("南" if abs(at - y0) <= abs(at - y1) else "北") if h else ("西" if abs(at - x0) <= abs(at - x1) else "东")))
    return out


def door_leaves(mb, fl):
    """门扇（11-10）：玻璃隔断的房间配玻璃门，有隐私需要的房间（private）配实体门；别的房间还是只留门洞。
    门画成关着的：门框（两边立梃 + 门楣）、门扇、拉手，门楣以上接玻璃亮子或实墙；洞口宽 ≥ 1.5 m 做双开。
    单独成一个物体「<楼层>_门扇」，厂区三维页算漫游碰撞时跳过它，人照样走得进去。"""
    if fl.get("source") == "cad":
        showers = [e[1] for e in fl.get("entries", []) if e[0] == "风淋"]
        hwalls = [w for w in (cad_walls(fl) or []) if w[0]]
        done_fill = set()
        swings = door_swing_fixed(CUR.get("key", ""))      # 12-16 定了开向的门（老化房角上两间小房，往外开）
        for dr in cad_doors(fl):
            h, at, a, b = door_line(dr["seg"])

            def box(s0, s1, z0, z1, role, t=T_PART, off=0.0):
                if h:
                    mb.pbox(s0, at + off - t / 2, s1, at + off + t / 2, z0, z1, role)
                else:
                    mb.pbox(at + off - t / 2, s0, at + off + t / 2, s1, z0, z1, role)

            typ = dr.get("type", "")
            # 12-04 风淋室两头的门（门段在风淋室南 / 北面上）：门头上面原来按隔墙砌到 3 m，风淋室没靠墙的那头就在顶上竖出一块（28栋2F 南门、26栋3F 北门）。
            # 改成门头只砌到风淋室顶（SHOWER_TOP）；这一面贴着隔墙线的（隔墙在风淋室东 / 西边接上），风淋室顶上整宽补一段墙到 3 m，墙不断
            sq = next((q for q in showers if h and q[0] - 0.05 <= a and b <= q[2] + 0.05 and min(abs(at - q[1]), abs(at - q[3])) < 0.1), None)
            if sq is not None:
                wl = next((w for w in hwalls if abs(w[1] - at) < 0.12 and (abs(w[3] - sq[0]) < 0.12 or abs(w[2] - sq[2]) < 0.12)), None)
                box(a, a + 0.05, 0, DOOR_H, "frame", 0.12)
                box(b - 0.05, b, 0, DOOR_H, "frame", 0.12)
                box(a, b, DOOR_H, DOOR_H + 0.06, "frame", 0.12)
                box(a, b, DOOR_H + 0.06, SHOWER_TOP, "part")
                if wl is not None and (round(wl[1], 2), tuple(sq)) not in done_fill:
                    done_fill.add((round(wl[1], 2), tuple(sq)))
                    mb.pbox(sq[0], wl[1] - T_PART / 2, sq[2], wl[1] + T_PART / 2, SHOWER_TOP, H_PART, "part")
                    mb.pbox(sq[0], wl[1] - T_PART / 2, sq[2], wl[1] + T_PART / 2, H_PART, H_PART + 0.02, "wall_top")
                w = b - a - 0.1
                box(a + 0.06, a + 0.05 + w - 0.01, 0.02, DOOR_H - 0.01, "door", 0.045)
                for off in (-0.05, 0.05):
                    box(a + 0.05 + w - 0.155, a + 0.05 + w - 0.125, 0.8, 1.5, "handle", 0.03, off)
                continue
            if "卷" in typ:
                box(a, b, 0.02, 2.6, "roller", 0.06)
                continue
            # 12-03 晚：原来只认「卷闸」，图上没有门扇的门洞（洞口 / 门洞 / 敞开 / 只画门套）和货梯门也都画成了平开门扇
            # （28栋2F 更衣区 3 m 敞口画成两扇 1.45 m 的门），厂区三维页把门扇转开后到处穿模 → 这些只画门头（门套、货梯门带门框），不画门扇
            if "敞开" in typ:                               # 图上只一条单线：整段敞开，门头也不砌
                continue
            leafless = "无门" in typ or "洞" in typ or "电梯" in typ
            if not leafless or "门套" in typ or "电梯" in typ:
                fh = 2.4 if "电梯" in typ else DOOR_H        # 货梯层门 2.4 m（cores 画的电梯门），门头在它上面
                box(a, a + 0.05, 0, fh, "frame", 0.12)
                box(b - 0.05, b, 0, fh, "frame", 0.12)
                box(a, b, fh, fh + 0.06, "frame", 0.12)
                box(a, b, fh + 0.06, H_PART, "part")
            else:                                           # 有明确洞高时按门窗表建门头
                box(a, b, dr.get("opening_h", OPEN_H), H_PART, "part")
            if leafless:
                continue
            if "推拉" in typ:                               # 推拉门画成开着：两头的扇不动（里轨），中间的扇推到两头、叠在外侧（外轨）
                k = 4 if "四" in typ else 2
                pw = (b - a - 0.1) / k + 0.03
                fixed = [(a + 0.05, a + 0.05 + pw)] + ([(b - 0.05 - pw, b - 0.05)] if k == 4 else [])
                for s0, s1 in fixed:
                    box(s0, s1, 0.02, DOOR_H - 0.01, "slide_door", 0.03, -0.03)
                    q0, q1 = (s0 + 0.04, s1 + 0.04) if s0 < (a + b) / 2 else (s0 - 0.04, s1 - 0.04)
                    box(q0, q1, 0.02, DOOR_H - 0.01, "slide_door", 0.03, 0.03)
                continue
            n = 2 if ("双" in typ or b - a >= 1.5) else 1
            w = (b - a - 0.1) / n
            sw = dr.get("swing") or next((s for (h2, at2, a2, b2), s in swings if h2 == h and max(abs(at2 - at), abs(a2 - a), abs(b2 - b)) < 0.02), "")
            for k in range(n):
                s0 = a + 0.05 + k * w
                box(s0 + 0.01, s0 + w - 0.01, 0.02, DOOR_H - 0.01, "door_" + sw if sw else "door", 0.045)
                hx = (s0 + w - 0.14) if k == 0 and not dr.get("hinge_end") else (s0 + 0.14)
                for off in (-0.05, 0.05):
                    box(hx - 0.015, hx + 0.015, 0.8, 1.5, "handle", 0.03, off)
        return
    for r in fl["rooms"]:
        if not walled(fl, r) or not (r.get("glass") or r.get("private")):
            continue
        solid = bool(r.get("private"))
        for d in room_doors(fl, r):
            h, at, a, b = door_line(d)

            def box(s0, s1, z0, z1, role, t=T_PART, off=0.0):
                if h:
                    mb.pbox(s0, at + off - t / 2, s1, at + off + t / 2, z0, z1, role)
                else:
                    mb.pbox(at + off - t / 2, s0, at + off + t / 2, s1, z0, z1, role)

            box(a, a + 0.05, 0, DOOR_H, "frame", 0.12)
            box(b - 0.05, b, 0, DOOR_H, "frame", 0.12)
            box(a, b, DOOR_H, DOOR_H + 0.06, "frame", 0.12)
            if solid:
                box(a, b, DOOR_H + 0.06, H_PART, "part")
                box(a, b, H_PART, H_PART + 0.02, "wall_top")
            else:
                box(a, b, DOOR_H + 0.06, H_PART - 0.05, "glass")
                box(a, b, H_PART - 0.05, H_PART, "wall_top")
            n = 2 if b - a >= 1.5 else 1
            w = (b - a - 0.1) / n
            for k in range(n):
                s0 = a + 0.05 + k * w
                box(s0 + 0.01, s0 + w - 0.01, 0.02, DOOR_H - 0.01, "door" if solid else "glass_door", 0.045)
                hx = (s0 + w - 0.14) if k == 0 else (s0 + 0.14)   # 拉手靠合缝一侧，门两面各一根
                for off in (-0.05, 0.05):
                    box(hx - 0.015, hx + 0.015, 0.8, 1.5, "handle", 0.03, off)


def fences(mb, fl):
    """围网 / 玻璃隔断（走廊、电梯厅经过敞开车间和暂放区的几段，上锁的围笼）：立柱、上下横杆 + 玻璃，看得见里面、人过不去。"""
    for h, at, a, b in fence_lines(fl):
        def box(s0, s1, z0, z1, role, w=0.04):
            if h:
                mb.pbox(s0, at - w, s1, at + w, z0, z1, role)
            else:
                mb.pbox(at - w, s0, at + w, s1, z0, z1, role)
        box(a, b, 0.0, 0.12, "frame")
        box(a, b, FENCE_H - 0.06, FENCE_H, "frame")
        box(a, b, 0.12, FENCE_H - 0.06, "fence", 0.015)
        n = max(1, math.ceil((b - a) / 1.5 - 1e-6))
        for k in range(n + 1):
            s = a + (b - a) * k / n
            box(max(a, s - 0.03), min(b, s + 0.03), 0.0, FENCE_H, "frame")


# =============================================================================== 地面
def floors(mb, fl):
    for c in corridors(fl):
        for q in c["rects"]:
            mb.pbox(q[0], q[1], q[2], q[3], 0, 0.004, "corr")
    # 走廊两边画黄色通道线：两侧不砌墙的地方（敞开车间、货架区）靠它保证疏散通道畅通；有墙的地方被墙盖住
    if CORRIDOR[0] in corridors(fl):
        for x in (7.1, 8.9):
            mb.pbox(x - 0.04, 3.8, x + 0.04, 43.4, 0, 0.012, "aisle_line")
    for r in sorted(fl["rooms"], key=lambda r: 1 if r.get("parent") else 0):
        sub = bool(r.get("parent"))
        role = "corr" if r["kind"] == "passage" else floor_mat(r["dept"], r["kind"], sub)
        for q in r["rects"]:
            mb.pbox(q[0], q[1], q[2], q[3], 0, 0.008 if sub else 0.006, role)
        if sub and not walled(fl, r):                   # 不砌墙的分区：地上画一圈细线（11-19 返工区：黄线，宽一点）
            w_, mr_ = (0.08, "aisle_line") if r.get("rework") else (0.06, "txt_grey")
            for q in r["rects"]:
                for a in ((q[0], q[1], q[2], q[1] + w_), (q[0], q[3] - w_, q[2], q[3]),
                          (q[0], q[1], q[0] + w_, q[3]), (q[2] - w_, q[1], q[2], q[3])):
                    mb.pbox(a[0], a[1], a[2], a[3], 0, 0.011, mr_)


# =============================================================================== 家具、设备
def desk(mb, x0, y0, x1, y1, h=0.75, role="desk"):
    mb.pbox(x0, y0, x1, y1, h - 0.03, h, role)
    for xx in (x0 + 0.03, x1 - 0.07):
        for yy in (y0 + 0.03, y1 - 0.07):
            mb.pbox(xx, yy, xx + 0.04, yy + 0.04, 0, h - 0.03, "desk_leg")


def sofa(mb, q, face):
    """沙发：坐垫到 0.42，靠背 0.2 厚到 0.8（face = 坐着的人朝哪边），两头扶手到 0.6。"""
    x0, y0, x1, y1 = q
    mb.pbox(x0, y0, x1, y1, 0.0, 0.42, "sofa")
    bk, ar = 0.2, 0.15
    back = {"n": (x0, y0, x1, y0 + bk), "s": (x0, y1 - bk, x1, y1), "e": (x0, y0, x0 + bk, y1), "w": (x1 - bk, y0, x1, y1)}[face]
    mb.pbox(*back, 0.42, 0.8, "sofa")
    if face in ("n", "s"):
        arms = [(x0, y0, x0 + ar, y1), (x1 - ar, y0, x1, y1)]
    else:
        arms = [(x0, y0, x1, y0 + ar), (x0, y1 - ar, x1, y1)]
    for a in arms:
        mb.pbox(*a, 0.42, 0.6, "sofa")


def chair(mb, x, y):
    if not clear_of_cols((x - 0.25, y - 0.25, x + 0.25, y + 0.25), 0.0):
        return
    mb.pbox(x - 0.23, y - 0.23, x + 0.23, y + 0.23, 0.42, 0.48, "chair")
    mb.pbox(x - 0.03, y - 0.03, x + 0.03, y + 0.03, 0.0, 0.42, "desk_leg")


def rack(mb, x0, y0, x1, y1, h=2.2, levels=4, load="carton"):
    along_x = (x1 - x0) >= (y1 - y0)
    L = (x1 - x0) if along_x else (y1 - y0)
    n = max(1, int(round(L / 2.0)))
    for k in range(n + 1):
        s = (x0 if along_x else y0) + L * k / n
        s = min(s, (x1 if along_x else y1) - 0.06)
        for t in ((y0, y1 - 0.06) if along_x else (x0, x1 - 0.06)):
            if along_x:
                mb.pbox(s, t, s + 0.06, t + 0.06, 0, h, "rack_up")
            else:
                mb.pbox(t, s, t + 0.06, s + 0.06, 0, h, "rack_up")
    for j in range(levels):
        z = 0.12 + j * (h - 0.25) / max(1, levels - 1)
        mb.pbox(x0, y0, x1, y1, z, z + 0.03, "rack_deck")
        if j < levels - 1 and load:
            for b in range(n):
                if (j + b) % 3 == 2:
                    continue
                a0 = (x0 if along_x else y0) + L * b / n + 0.1
                a1 = (x0 if along_x else y0) + L * (b + 1) / n - 0.1
                hh = 0.3 + 0.12 * ((j + b) % 2)
                if along_x:
                    mb.pbox(a0, y0 + 0.05, a1, y1 - 0.05, z + 0.03, z + 0.03 + hh, load)
                else:
                    mb.pbox(x0 + 0.05, a0, x1 - 0.05, a1, z + 0.03, z + 0.03 + hh, load)


def rows_in(q, depth, aisle, margin):
    """矩形里沿长边方向排的行：[(x0, y0, x1, y1)]，行深 depth、行间 aisle、四周留 margin。"""
    x0, y0, x1, y1 = q[0] + margin, q[1] + margin, q[2] - margin, q[3] - margin
    if x1 - x0 < 0.8 or y1 - y0 < 0.8:
        return []
    out = []
    if (x1 - x0) >= (y1 - y0):
        y = y0
        while y + depth <= y1 + 1e-6:
            out.append((x0, y, x1, y + depth))
            y += depth + aisle
    else:
        x = x0
        while x + depth <= x1 + 1e-6:
            out.append((x, y0, x + depth, y1))
            x += depth + aisle
    return out


def split_by_cols(seg, along_x):
    """把一段货架 / 工作台按柱子断开。"""
    x0, y0, x1, y1 = seg
    cuts = [((c[0] - 0.1, c[2] + 0.1) if along_x else (c[1] - 0.1, c[3] + 0.1)) for c in COL_RECTS + AVOID if overlaps(seg, c, 0.05)]
    return [((a, y0, b, y1) if along_x else (x0, a, x1, b)) for a, b in subtract(x0 if along_x else y0, x1 if along_x else y1, cuts)
            if b - a > 0.8]


def wall_row(q, side, depth, margin_end=0.3):
    if side == "s":
        return (q[0] + margin_end, q[1] + 0.05, q[2] - margin_end, q[1] + 0.05 + depth)
    if side == "n":
        return (q[0] + margin_end, q[3] - 0.05 - depth, q[2] - margin_end, q[3] - 0.05)
    if side == "w":
        return (q[0] + 0.05, q[1] + margin_end, q[0] + 0.05 + depth, q[3] - margin_end)
    return (q[2] - 0.05 - depth, q[1] + margin_end, q[2] - 0.05, q[3] - margin_end)


def furnish_office(mb, q):
    """办公：两两相对的白色办公桌 + 灰色网椅（工位桌椅已采购，统一这一款），行间 1.0 m 过道，四周留 1 m。"""
    along_x = (q[2] - q[0]) >= (q[3] - q[1])
    for row in rows_in(q, 2.6, 1.0, 1.0):
        x0, y0, x1, y1 = row
        L = (x1 - x0) if along_x else (y1 - y0)
        n = int(L // 1.4)
        for k in range(n):
            if along_x:
                a = x0 + k * 1.4
                blk = (a, y0 + 0.6, a + 1.4, y1 - 0.6)
            else:
                a = y0 + k * 1.4
                blk = (x0 + 0.6, a, x1 - 0.6, a + 1.4)
            if not clear_of_cols(blk, 0.3):
                continue
            desk(mb, *blk)
            if along_x:
                mb.pbox(blk[0] + 0.1, (blk[1] + blk[3]) / 2 - 0.01, blk[2] - 0.1, (blk[1] + blk[3]) / 2 + 0.01, 0.75, 1.1, "part")
                chair(mb, a + 0.7, y0 + 0.3)
                chair(mb, a + 0.7, y1 - 0.3)
                mb.pbox(a + 0.5, blk[1] + 0.15, a + 0.9, blk[1] + 0.18, 0.75, 1.05, "m_dark")
                mb.pbox(a + 0.5, blk[3] - 0.18, a + 0.9, blk[3] - 0.15, 0.75, 1.05, "m_dark")
            else:
                mb.pbox((blk[0] + blk[2]) / 2 - 0.01, blk[1] + 0.1, (blk[0] + blk[2]) / 2 + 0.01, blk[3] - 0.1, 0.75, 1.1, "part")
                chair(mb, x0 + 0.3, a + 0.7)
                chair(mb, x1 - 0.3, a + 0.7)
                mb.pbox(blk[0] + 0.15, a + 0.5, blk[0] + 0.18, a + 0.9, 0.75, 1.05, "m_dark")
                mb.pbox(blk[2] - 0.18, a + 0.5, blk[2] - 0.15, a + 0.9, 0.75, 1.05, "m_dark")


def furnish_meeting(mb, q, name, doors):
    w, d = q[2] - q[0], q[3] - q[1]
    if "培训" in name:                                  # 培训室：课桌成排，朝北墙的投影
        for row in rows_in([q[0], q[1] + 1.2, q[2], q[3] - 2.0], 0.5, 1.0, 0.9):
            x0, y0, x1, y1 = row
            if (x1 - x0) < (y1 - y0):
                continue
            for seg in split_by_cols((x0, y0, x1, y1), True):
                desk(mb, *seg, h=0.75)
                k = seg[0] + 0.35
                while k < seg[2] - 0.2:
                    chair(mb, k, y0 - 0.35)
                    k += 0.7
        mb.pbox(q[0] + 2, q[3] - 0.12, q[2] - 2, q[3] - 0.08, 1.0, 2.6, "m_white")
        return
    along_x = w >= d
    L, W = (w, d) if along_x else (d, w)
    tl, tw = max(1.2, L - 2.6), min(1.2, max(0.8, W - 2.6))          # 桌宽按进深留够两侧椅子后的过道
    cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
    if W < 3.4:                                         # 窄间：桌子靠离门最远的长墙，椅子只放一侧，门口留出过道
        side = far_edge(q, doors)
        t = wall_row(q, side, 0.8, 1.3)
        if not clear_of_cols(t, 0.3):
            return
        desk(mb, *t, h=0.75)
        k, lt = 0.5, (t[2] - t[0]) if side in ("s", "n") else (t[3] - t[1])
        while k < lt - 0.2:
            if side == "s":
                chair(mb, t[0] + k, t[3] + 0.3)
            elif side == "n":
                chair(mb, t[0] + k, t[1] - 0.3)
            elif side == "w":
                chair(mb, t[2] + 0.3, t[1] + k)
            else:
                chair(mb, t[0] - 0.3, t[1] + k)
            k += 0.8
        return
    if along_x:
        t = (cx - tl / 2, cy - tw / 2, cx + tl / 2, cy + tw / 2)
    else:
        t = (cx - tw / 2, cy - tl / 2, cx + tw / 2, cy + tl / 2)
    if not clear_of_cols(t, 0.3):
        return
    desk(mb, *t, h=0.75)
    n = int(tl // 0.8)
    for k in range(n):
        s = -tl / 2 + 0.4 + k * tl / n
        if along_x:
            chair(mb, cx + s, t[1] - 0.35)
            chair(mb, cx + s, t[3] + 0.35)
        else:
            chair(mb, t[0] - 0.35, cy + s)
            chair(mb, t[2] + 0.35, cy + s)
    # 端墙显示屏
    if along_x:
        mb.pbox(q[2] - 0.12, cy - 0.8, q[2] - 0.08, cy + 0.8, 1.0, 1.9, "m_dark")
    else:
        mb.pbox(cx - 0.8, q[3] - 0.12, cx + 0.8, q[3] - 0.08, 1.0, 1.9, "m_dark")


def furnish_store(mb, q, doors, name):
    w, d = q[2] - q[0], q[3] - q[1]
    if min(w, d) < 3.2:                                 # 窄间：靠离门最远的长边一排柜子 / 货架
        side = far_edge(q, doors)
        seg = wall_row(q, side, 0.5, 0.3)
        along_x = side in ("s", "n")
        for s in split_by_cols(seg, along_x):
            if "档案" in name or "资料" in name:
                mb.pbox(*s, 0, 2.0, "cabinet")
            else:
                rack(mb, *s, h=2.0, levels=4)
        return
    along_x = w >= d
    for row in rows_in(q, 0.6, 1.3, 1.0):
        for s in split_by_cols(row, along_x):
            if "档案" in name or "资料" in name:
                mb.pbox(*s, 0, 2.0, "cabinet")
            else:
                rack(mb, *s, h=2.2, levels=5, load="tote" if "治具" in name or "辅料" in name else "carton")


def furnish_zone(mb, q, keep=()):
    """不砌墙的暂放区：卡板 + 纸箱。keep：门口留空的矩形（11-04「不要有东西挡住门口」，门两侧各 1.5 m）。"""
    x0, y0, x1, y1 = q[0] + 0.6, q[1] + 0.6, q[2] - 0.6, q[3] - 0.6
    nx, ny = int((x1 - x0 + 0.3) // 1.5), int((y1 - y0 + 0.3) // 1.3)
    for i in range(max(0, nx)):
        for j in range(max(0, ny)):
            p = (x0 + i * 1.5, y0 + j * 1.3, x0 + i * 1.5 + 1.2, y0 + j * 1.3 + 1.0)
            if not clear_of_cols(p, 0.1) or (i + 2 * j) % 4 == 3:
                continue
            if any(p[0] < k[2] and k[0] < p[2] and p[1] < k[3] and k[1] < p[3] for k in keep):
                continue
            mb.pbox(*p, 0, 0.14, "pallet")
            mb.pbox(p[0] + 0.05, p[1] + 0.05, p[2] - 0.05, p[3] - 0.05, 0.14, 0.14 + 0.5 + 0.35 * ((i + j) % 3), "carton")


def furnish_lab(mb, q, doors, name, bench=None):
    w, d = q[2] - q[0], q[3] - q[1]
    along_x = w >= d
    if "老化" in name:                                  # 老化房：成排老化架，每层亮灯
        for row in rows_in(q, 0.8, 1.4, 1.0):
            for s in split_by_cols(row, along_x):
                mb.pbox(*s, 0, 0.1, "m_grey")
                for j in range(4):
                    z = 0.3 + j * 0.45
                    mb.pbox(*s, z, z + 0.04, "rack_deck")
                    mb.pbox(s[0] + 0.05, s[1] + 0.05, s[2] - 0.05, s[3] - 0.05, z + 0.04, z + 0.2, "aging")
                for k, (a, b) in enumerate(((s[0], s[1]), (s[2] - 0.05, s[3] - 0.05))):
                    mb.pbox(a, b, a + 0.05, b + 0.05, 0, 2.0, "rack_up")
        return
    side = bench or far_edge(q, doors)                 # 敞开的区域（返工区）指定靠哪面墙，别挡住进口
    for s in split_by_cols(wall_row(q, side, 0.75, 0.3), side in ("s", "n")):
        mb.pbox(*s, 0, 0.85, "bench")
        L = (s[2] - s[0]) if side in ("s", "n") else (s[3] - s[1])
        for k in range(int(L // 1.6)):
            a = k * 1.6 + 0.4
            if side in ("s", "n"):
                mb.pbox(s[0] + a, s[1] + 0.15, s[0] + a + 0.5, s[3] - 0.15, 0.85, 1.25, "m_white")
            else:
                mb.pbox(s[0] + 0.15, s[1] + a, s[2] - 0.15, s[1] + a + 0.5, 0.85, 1.25, "m_white")
    if min(w, d) >= 5.0:                                # 大间加一张中岛台
        cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
        L = (w if along_x else d) - 4.0
        isl = (cx - L / 2, cy - 0.75, cx + L / 2, cy + 0.75) if along_x else (cx - 0.75, cy - L / 2, cx + 0.75, cy + L / 2)
        for s in split_by_cols(isl, along_x):
            mb.pbox(*s, 0, 0.85, "bench")
            mb.pbox(s[0] + 0.3, s[1] + 0.3, s[2] - 0.3, s[3] - 0.3, 0.85, 1.0, "m_grey")


def furnish_rest(mb, q, doors, name, booths=(), force=None):
    side = far_edge(q, doors)
    along = side in ("s", "n")
    if "更衣" in name:                                  # 更衣：靠墙一排更衣柜 + 长凳
        hits = lambda s: any(overlaps(wall_row(q, s, 0.5, 0.4), b) for b in booths)
        has_door = lambda s: any(door_line(d)[0] == (s in ("s", "n")) and
                                 abs(door_line(d)[1] - q[{"s": 1, "n": 3, "w": 0, "e": 2}[s]]) < 0.06 for d in doors)
        if force in ("s", "n", "w", "e"):              # R(bench=…) 指定更衣柜靠哪面墙（28栋2F 11-04：挪东墙）
            side = force
            along = side in ("s", "n")
        elif hits(side) or has_door(side):              # 风淋靠在这面墙上、或这面开了门：柜子换到别的一面
            side = next((s for s in ("e", "w", "n", "s") if not hits(s) and not has_door(s)), side)
            along = side in ("s", "n")
        for s in split_by_cols(wall_row(q, side, 0.5, 0.4), along):
            mb.pbox(*s, 0, 1.8, "locker")
        b = wall_row(q, side, 0.35, 0.8)
        off = 1.1
        b = (b[0], b[1] + off, b[2], b[3] + off) if side == "s" else (b[0], b[1] - off, b[2], b[3] - off) if side == "n" \
            else (b[0] + off, b[1], b[2] + off, b[3]) if side == "w" else (b[0] - off, b[1], b[2] - off, b[3])
        for bt in booths:                               # 长凳别伸进风淋
            if overlaps(b, bt):
                if along:
                    b = (b[0], b[1], bt[0] - 0.3, b[3]) if bt[0] > (b[0] + b[2]) / 2 else (bt[2] + 0.3, b[1], b[2], b[3])
                else:
                    b = (b[0], b[1], b[2], bt[1] - 0.3) if bt[1] > (b[1] + b[3]) / 2 else (b[0], bt[3] + 0.3, b[2], b[3])
        if b[2] - b[0] > 0.6 or b[3] - b[1] > 0.6:
            mb.pbox(*b, 0, 0.45, "bench")
        return
    if "前台" in name:                                  # 前台：门口一张接待台，后墙柜子
        for s in split_by_cols(wall_row(q, side, 0.5, 0.3), along):
            mb.pbox(*s, 0, 1.2, "cabinet")
        cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
        if along:
            mb.pbox(cx - 1.5, cy - 0.35, cx + 1.5, cy + 0.35, 0, 1.05, "m_white")
        else:
            mb.pbox(cx - 0.35, cy - 1.5, cx + 0.35, cy + 1.5, 0, 1.05, "m_white")
        return
    w, d = q[2] - q[0], q[3] - q[1]                     # 休息区：几张桌子 + 椅子
    along_x = w >= d
    L = w if along_x else d
    n = max(1, min(4, int((L - 1.6) // 2.4)))
    cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
    for k in range(n):
        s = -((n - 1) * 2.4) / 2 + k * 2.4
        x, y = (cx + s, cy) if along_x else (cx, cy + s)
        t = (x - 0.6, y - 0.4, x + 0.6, y + 0.4)
        if not clear_of_cols(t, 0.5):
            continue
        desk(mb, *t, h=0.74)
        for dx in (-0.3, 0.3):
            chair(mb, x + dx, y - 0.7)
            chair(mb, x + dx, y + 0.7)


def furnish_room(mb, q, doors, name):
    """设备房（排废、充磁、刷胶、电晕、镭雕、超声）：靠里两台设备 + 一张工作台。物料缓冲间只放一张拆包、擦拭台。"""
    side = far_edge(q, doors)
    if "缓冲" in name:                                  # 台子靠没开门的一面
        on = lambda s: any(door_line(d)[0] == (s in ("s", "n")) and
                           abs(door_line(d)[1] - q[{"s": 1, "n": 3, "w": 0, "e": 2}[s]]) < 0.06 for d in doors)
        side = next((s for s in (side, "s", "n", "w", "e") if not on(s)), side)
        mb.pbox(*wall_row(q, side, 0.6, 0.4), 0, 0.85, "bench")
        return
    seg = wall_row(q, side, 0.9, 0.5)
    along = side in ("s", "n")
    L = (seg[2] - seg[0]) if along else (seg[3] - seg[1])
    n = max(1, min(3, int(L // 1.8)))
    for k in range(n):
        a = k * L / n + 0.2
        b = a + min(1.2, L / n - 0.4)
        box = (seg[0] + a, seg[1], seg[0] + b, seg[3]) if along else (seg[0], seg[1] + a, seg[2], seg[1] + b)
        if clear_of_cols(box, 0.05):
            mb.pbox(*box, 0, 1.45, "m_teal" if k % 2 else "m_white")
            mb.pbox(box[0] + 0.1, box[1] + 0.1, box[2] - 0.1, box[3] - 0.1, 1.45, 1.6, "m_dark")


SEAT_PITCH = 0.8   # 11-28 用户「0.8」：产线工位沿线每 0.8 m 一人


# =============================================================================== 12-01 设备外观（照实物）
# 用户「去查询这些设备的真实外观或模型，把我们的模型进行替换，尽量显得真实，并且保持我们的设备尺寸」→「保持设备尺寸这块用占位表示就好」：
# 设备尺寸表里的设备外面套一个按表 长 × 宽 × 高 画的蓝色细线框（物体 <楼层>_设备占位，网页可开关），框里是照实物画的模型，平面上不出框。
# 表里的「高」对裁断机、花样机、激光机、缝纫台看着是台面 / 机身高度：实物的摇臂、机头、上盖、线架会高出框顶。
# 外观参照（12-01 查的产品图）：摇臂式液压裁断机（底柜 + 裁断板 + 后立柱摇臂压头）、精密四柱液压裁断机（底座 + 四根导柱 + 上压板 + 前后送料台）、
# 全自动 L 型封切 + 热收缩一体机（封切段透明罩、膜卷，后接热收缩炉、出料辊道）、多头电脑绣花机（长台板 + 后梁一排机头 + 线架）、
# 电脑花样机（铝型材机架 + 大机头 + XY 压框）、自动送料布料激光切割机（白机身蓝饰条、上盖观察窗、后送料卷、前收料台）、
# 工业平车 / 高车 / 人字车 / 长臂车（台板 + 机头 + 手轮 + 线架 + 台下伺服电机 + 踏板）、皮带流水线（铝型材架、防静电台面、中间皮带、上方灯架和物料架）。
SIZE_H = {"绣花机": 1.6, "激光机": 0.8, "花样机": 0.8}   # 设备尺寸表的高（DEV 里有的用 DEV）
SIZE_TABLE = ("包装过膜机（大）", "包装过膜机（小）", "绣花机", "摇臂裁切机", "花样机", "激光机", "四柱液压机（大）", "四柱液压机（小）",
              "切布台", "平车", "高车", "人字车", "长臂车")
FRONT = {"摇臂裁切机": "s", "四柱液压机（大）": "s", "四柱液压机（小）": "s", "切布台": "s", "花样机": "s",
         "绣花机": "e", "激光机": "w"}   # 操作工站哪一侧（26栋2F 裁切 / 绣花车间：绣花机西边贴墙、操作面朝东；激光机送料卷在东墙那边）
LBL = {}   # 设备名字标签位置覆盖：tuple(q) → (x, y, z, 可用宽)
OPP = {"n": "s", "s": "n", "e": "w", "w": "e"}
FLOW_FRONT = {"n": "e", "s": "w", "e": "s", "w": "n"}   # 局部 u 顺着物流方向时 front 取哪边


class Fr:
    """设备局部坐标：u 沿设备「长」（操作工的右手方向），v 从操作工那一侧往里，z 向上；front = 操作工站在设备哪一侧（n / s / e / w）。"""
    def __init__(self, q, front):
        self.q, self.f = q, front
        x0, y0, x1, y1 = q
        self.L, self.W = ((x1 - x0), (y1 - y0)) if front in ("n", "s") else ((y1 - y0), (x1 - x0))

    def xy(self, u, v):
        x0, y0, x1, y1 = self.q
        return {"s": (x0 + u, y0 + v), "n": (x1 - u, y1 - v), "e": (x1 - v, y0 + u), "w": (x0 + v, y1 - u)}[self.f]

    def box(self, mb, u0, v0, u1, v1, z0, z1, role):
        a, b = self.xy(u0, v0), self.xy(u1, v1)
        mb.box(a[0], a[1], z0, b[0], b[1], z1, role)

    def cz(self, mb, u, v, z0, z1, r, role, n=12):          # 竖直圆柱
        x, y = self.xy(u, v)
        mb.cyl("z", x, y, z0, z1, r, role, n)

    def cu(self, mb, v, z, u0, u1, r, role, n=12):          # 沿 u 的水平圆柱
        a, b = self.xy(u0, v), self.xy(u1, v)
        if self.f in ("n", "s"):
            mb.cyl("x", a[1], z, a[0], b[0], r, role, n)
        else:
            mb.cyl("y", a[0], z, a[1], b[1], r, role, n)

    def cv(self, mb, u, z, v0, v1, r, role, n=12):          # 沿 v 的水平圆柱
        a, b = self.xy(u, v0), self.xy(u, v1)
        if self.f in ("n", "s"):
            mb.cyl("y", a[0], z, a[1], b[1], r, role, n)
        else:
            mb.cyl("x", a[1], z, a[0], b[0], r, role, n)

    def lbl(self, u, v, z, width):
        x, y = self.xy(u, v)
        LBL[tuple(self.q)] = (x, y, z, width)


def placeholder(mb, q, h, t=0.014, m=0.008):
    """设备尺寸表的长 × 宽 × 高：12 条边的细线框（往外放 8 mm，免得和模型的面重叠闪烁）。"""
    x0, y0, x1, y1 = q[0] - m, q[1] - m, q[2] + m, q[3] + m
    z0, z1 = 0.012, h + m
    for a, b in ((x0, y0), (x1 - t, y0), (x0, y1 - t), (x1 - t, y1 - t)):
        mb.box(a, b, z0, a + t, b + t, z1, "ph")
    for z in (z0, z1 - t):
        mb.box(x0, y0, z, x1, y0 + t, z + t, "ph")
        mb.box(x0, y1 - t, z, x1, y1, z + t, "ph")
        mb.box(x0, y0 + t, z, x0 + t, y1 - t, z + t, "ph")
        mb.box(x1 - t, y0 + t, z, x1, y1 - t, z + t, "ph")


def line_of(fl, q):
    """设备 q 骑在哪条线上（'on'）或贴在哪条线的哪一边（'lo' 西 / 南、'hi' 东 / 北）。"""
    for ln in fl.get("lines", []):
        r = ln["rect"]
        if (r[3] - r[1]) > (r[2] - r[0]):
            if q[1] < r[3] - 1e-3 and q[3] > r[1] + 1e-3:
                if abs(q[2] - r[0]) < 0.01:
                    return ln, "lo"
                if abs(q[0] - r[2]) < 0.01:
                    return ln, "hi"
                if q[0] >= r[0] - 0.5 and q[2] <= r[2] + 0.5:
                    return ln, "on"
        elif q[0] < r[2] - 1e-3 and q[2] > r[0] + 1e-3:
            if abs(q[3] - r[1]) < 0.01:
                return ln, "lo"
            if abs(q[1] - r[3]) < 0.01:
                return ln, "hi"
            if q[1] >= r[1] - 0.5 and q[3] <= r[3] + 0.5:
                return ln, "on"
    return None, None


def line_flow(ln):
    """线上物料往哪边走：包装台按 out；南北向产线线头在北（OH_HEAD_SOUTH 的在南）往另一头走，东西向线头在西。"""
    r = ln["rect"]
    ns = (r[3] - r[1]) > (r[2] - r[0])
    if ln["name"].startswith("包装"):
        return ln.get("out", "n" if ns else "e")
    if ns:
        return "n" if ln["name"] in OH_HEAD_SOUTH.get(CUR.get("key", ""), ()) else "s"
    return "e"


def dev_front(fl, q, default="s"):
    """线上设备：u 顺着物流；线边单机：正面朝线头（操作工坐它上游那个位子，从皮带拿件、做完放回）。"""
    ln, rel = line_of(fl, q)
    if ln is None:
        return default
    fw = line_flow(ln)
    return FLOW_FRONT[fw] if rel == "on" else OPP[fw]


# ---- 设备尺寸表里的设备
def m_sewing(mb, q, kind):
    """工业缝纫工位（人坐北侧）：台板、H 形铁脚、抽屉、台下伺服电机、踏板、右后角线架；机头照实物：平车 / 人字车平板，
    高车机头架在柱座上（针板在柱顶），长臂车机臂约 0.9 m、后面接一张同高的托布台。"""
    F = Fr(q, "n")
    L, W = F.L, F.W
    th = 0.76
    tw = 0.6 if kind == "长臂车" else W
    F.box(mb, 0, 0, L, tw, th - 0.03, th, "desk")
    if kind == "长臂车":
        F.box(mb, 0.05, tw + 0.03, L - 0.05, W, th - 0.03, th, "desk")
        for u in (0.1, L - 0.14):
            F.box(mb, u, W - 0.14, u + 0.04, W - 0.1, 0, th - 0.03, "desk_leg")
    for u in (0.06, L - 0.1):
        for v in (0.05, tw - 0.09):
            F.box(mb, u, v, u + 0.04, v + 0.04, 0.03, th - 0.03, "desk_leg")
        F.box(mb, u - 0.01, 0.02, u + 0.05, tw - 0.02, 0, 0.03, "desk_leg")
    F.box(mb, 0.1, tw - 0.08, L - 0.1, tw - 0.05, 0.3, 0.34, "desk_leg")
    F.box(mb, 0.12, 0.04, 0.4, 0.38, th - 0.13, th - 0.03, "cabinet")            # 抽屉（操作工左手边）
    arm = 0.9 if kind == "长臂车" else 0.42                                       # 针杆到立柱
    un = (L - arm) / 2 - 0.02 if kind == "长臂车" else L / 2 - 0.06               # 针位
    v0, v1 = 0.2, 0.36
    base = th
    if kind == "高车":
        F.box(mb, un - 0.1, v0 - 0.01, un + arm + 0.06, v1 + 0.01, th, th + 0.07, "sew_head")
        F.cz(mb, un, (v0 + v1) / 2, th + 0.07, th + 0.2, 0.028, "sew_head", 12)
        base = th + 0.18
    else:
        F.box(mb, un - 0.14, v0 - 0.02, un + arm + 0.06, v1 + 0.02, th, th + 0.012, "sew_head")
    F.box(mb, un + arm - 0.08, v0, un + arm + 0.06, v1, base, base + 0.33, "sew_head")       # 立柱
    F.box(mb, un - 0.04, v0 + 0.015, un + arm, v1 - 0.015, base + 0.22, base + 0.33, "sew_head")   # 机臂
    F.box(mb, un - 0.07, v0, un + 0.06, v1, base + 0.12, base + 0.34, "sew_head")             # 机头
    F.cz(mb, un - 0.01, v0 + 0.03, base + 0.03, base + 0.12, 0.006, "chrome", 6)              # 针杆 / 压脚
    F.box(mb, un - 0.03, v0 + 0.01, un + 0.01, v0 + 0.06, base + 0.005, base + 0.02, "chrome")
    F.cu(mb, (v0 + v1) / 2, base + 0.24, un + arm + 0.06, un + arm + 0.09, 0.065, "m_dark", 16)   # 手轮（操作工右手边）
    F.box(mb, un + arm - 0.07, v0 - 0.012, un + arm + 0.02, v0, base + 0.15, base + 0.25, "screen")
    if kind == "人字车":
        F.cv(mb, un + 0.15, base + 0.2, v0 - 0.03, v0, 0.025, "m_dark", 10)                  # 针幅调节钮
    F.box(mb, un + 0.05, 0.22, un + 0.35, 0.42, th - 0.2, th - 0.03, "m_dark")               # 台下伺服电机
    F.box(mb, L / 2 - 0.15, 0.08, L / 2 + 0.1, 0.34, 0.03, 0.07, "m_dark")                   # 踏板
    pu, pv = L - 0.12, tw - 0.08
    F.cz(mb, pu, pv, th, 1.45, 0.008, "chrome", 6)
    F.box(mb, pu - 0.14, pv - 0.01, pu + 0.04, pv + 0.01, 1.42, 1.44, "chrome")
    for du, c in ((-0.11, "th_w"), (-0.03, "th_k")):
        F.cz(mb, pu + du, pv - 0.02, th, th + 0.13, 0.03, c, 10)
    if kind == "长臂车":
        F.box(mb, 0.3, tw + 0.15, L - 0.4, W - 0.2, th, th + 0.04, "foam")                # 托布台上待缝的垫子
    F.lbl((un - 0.16) / 2, 0.12, th + 0.006, un - 0.18)


def m_swing_cutter(mb, q):
    """摇臂式液压裁断机：军绿底柜 + 工作台 + PP 裁断板（台面 0.8 = 表上的高），后面立柱上一根橙色摇臂压头，压头前沿两个双手按钮。"""
    F = Fr(q, FRONT["摇臂裁切机"])
    L, W = F.L, F.W
    F.box(mb, 0.12, 0.12, L - 0.12, W - 0.05, 0, 0.05, "m_dark")
    F.box(mb, 0.16, 0.16, L - 0.16, W - 0.08, 0.05, 0.68, "paint_olive")
    F.box(mb, 0.3, 0.155, L - 0.3, 0.16, 0.2, 0.55, "m_dark")
    F.box(mb, 0.0, 0.0, L, 0.72, 0.68, 0.76, "m_dark")
    F.box(mb, 0.02, 0.02, L - 0.02, 0.7, 0.76, 0.8, "pp_board")
    F.box(mb, 0.25, 0.72, L - 0.25, W - 0.02, 0.05, 0.92, "paint_olive")
    F.cz(mb, L / 2, W - 0.16, 0.92, 1.18, 0.065, "chrome", 16)
    F.box(mb, L / 2 - 0.26, 0.1, L / 2 + 0.26, W - 0.04, 1.18, 1.32, "paint_orange")
    F.box(mb, L / 2 - 0.28, 0.08, L / 2 + 0.28, 0.62, 1.14, 1.18, "steel")
    for u in (L / 2 - 0.2, L / 2 + 0.2):
        F.cz(mb, u, 0.14, 1.32, 1.36, 0.028, "btn_green", 10)
    F.box(mb, 0.25, 0.12, 0.72, 0.5, 0.8, 0.84, "fabric2")
    F.box(mb, 0.33, 0.18, 0.62, 0.42, 0.84, 0.865, "chrome")
    F.lbl(L / 2, 0.55, 1.325, 0.48)


def m_press4(mb, q, nm):
    """精密四柱液压裁断机：蓝色底座 + 工作台 + 裁断板，四根镀铬导柱，上压板（升起）、顶梁（顶 = 表上的高 1.1）；前后各一张送料台，前面放叠好的布料和刀模。"""
    F = Fr(q, FRONT[nm])
    L, W = F.L, F.W
    p0 = (W - 1.0) / 2
    p1 = p0 + 1.0
    F.box(mb, 0.04, p0 + 0.04, L - 0.04, p1 - 0.04, 0, 0.06, "m_dark")
    F.box(mb, 0.06, p0 + 0.06, L - 0.06, p1 - 0.06, 0.06, 0.64, "paint_blue")
    F.box(mb, 0.2, p0 + 0.055, L - 0.2, p0 + 0.06, 0.15, 0.55, "m_dark")
    F.box(mb, 0, p0, L, p1, 0.64, 0.72, "m_dark")
    F.box(mb, 0.03, p0 + 0.03, L - 0.03, p1 - 0.03, 0.72, 0.76, "pp_board")
    for u in (0.1, L - 0.1):
        for v in (p0 + 0.1, p1 - 0.1):
            F.cz(mb, u, v, 0.76, 1.0, 0.045, "chrome", 14)
    F.box(mb, 0.03, p0 + 0.03, L - 0.03, p1 - 0.03, 0.86, 0.93, "steel")
    for u in (L * 0.3, L * 0.7):
        F.cz(mb, u, (p0 + p1) / 2, 0.93, 1.0, 0.07, "chrome", 14)
    F.box(mb, 0, p0, L, p1, 1.0, 1.1, "paint_blue")
    F.box(mb, L - 0.34, p0 - 0.03, L - 0.08, p0, 0.98, 1.08, "m_grey")
    F.cv(mb, L - 0.14, 1.03, p0 - 0.05, p0 - 0.03, 0.025, "btn_red", 10)
    F.cv(mb, L - 0.26, 1.03, p0 - 0.05, p0 - 0.03, 0.02, "btn_green", 10)
    for a, b in ((0.0, p0), (p1, W)):
        F.box(mb, 0.08, a + 0.02, L - 0.08, b - 0.02, 0.7, 0.74, "steel")
        for u in (0.12, L - 0.16):
            for v in (a + 0.04, b - 0.08):
                F.box(mb, u, v, u + 0.04, v + 0.04, 0, 0.7, "al")
    F.box(mb, 0.3, 0.06, L - 0.3, p0 - 0.06, 0.74, 0.8, "fabric2")
    F.box(mb, L / 2 - 0.25, 0.12, L / 2 + 0.25, p0 - 0.12, 0.8, 0.825, "chrome")
    F.lbl(L / 2, (p0 + p1) / 2, 1.105, L * 0.9)


def m_cut_table(mb, q):
    """切布台：PP 白台面、钢架六条腿和下层搁板（放布料、海绵），台面上铺开的布料和纸样、一台直刀电剪，一头布卷架。"""
    F = Fr(q, FRONT["切布台"])
    L, W = F.L, F.W
    F.box(mb, 0, 0, L, W, 0.76, 0.8, "pp_board")
    for a, b, c, d in ((0.02, 0.02, L - 0.02, 0.05), (0.02, W - 0.05, L - 0.02, W - 0.02), (0.02, 0.05, 0.05, W - 0.05), (L - 0.05, 0.05, L - 0.02, W - 0.05)):
        F.box(mb, a, b, c, d, 0.68, 0.76, "m_grey")
    for u in (0.05, L / 2 - 0.03, L - 0.11):
        for v in (0.05, W - 0.11):
            F.box(mb, u, v, u + 0.06, v + 0.06, 0, 0.68, "m_grey")
    F.box(mb, 0.08, 0.08, L - 0.08, W - 0.08, 0.18, 0.21, "m_grey")
    F.box(mb, 0.2, 0.2, 0.85, 1.0, 0.21, 0.36, "fabric")
    F.box(mb, 1.0, 0.3, 1.65, 1.1, 0.21, 0.3, "foam")
    F.box(mb, 0.08, 0.12, L - 0.25, W - 0.12, 0.8, 0.85, "fabric2")
    F.box(mb, 0.2, 0.3, 0.7, 0.8, 0.85, 0.852, "desk")
    F.box(mb, 1.15, 0.55, 1.33, 0.75, 0.85, 0.865, "chrome")
    F.box(mb, 1.22, 0.62, 1.26, 0.68, 0.865, 1.12, "steel")
    F.cz(mb, 1.24, 0.65, 1.1, 1.26, 0.07, "paint_orange", 14)
    F.box(mb, 1.2, 0.6, 1.28, 0.7, 1.26, 1.3, "m_dark")
    for v in (0.08, W - 0.12):
        F.box(mb, L - 0.16, v, L - 0.08, v + 0.04, 0.8, 0.95, "m_grey")
    F.cv(mb, L - 0.12, 0.95, 0.15, W - 0.15, 0.09, "fabric2", 16)
    F.lbl(L * 0.3, W / 2, 0.855, L * 0.45)


def m_embroidery(mb, q):
    """多头电脑绣花机（7.7 × 2 m）：绿色机架 + 白台板 + 铝绣框夹布，后梁上一排机头（0.45 m 一头），机头顶上线架插着各色线锥，右端操作屏。"""
    F = Fr(q, FRONT["绣花机"])
    L, W = F.L, F.W
    tz = 0.95
    n_leg = max(2, int(round((L - 0.4) / 1.25)) + 1)
    for k in range(n_leg):
        u = 0.2 + (L - 0.48) * k / (n_leg - 1)
        F.box(mb, u, 0.12, u + 0.08, 0.2, 0, tz - 0.03, "m_teal")
        F.box(mb, u, W - 0.35, u + 0.08, W - 0.27, 0, tz - 0.03, "m_teal")
        F.box(mb, u - 0.02, 0.08, u + 0.1, W - 0.22, 0, 0.05, "m_dark")
    F.box(mb, 0.2, W * 0.45, L - 0.2, W * 0.45 + 0.08, 0.22, 0.3, "m_teal")
    F.box(mb, 0.15, 0.0, L - 0.15, W - 0.3, tz - 0.03, tz, "desk")
    F.box(mb, 0.15, W - 0.3, L - 0.15, W - 0.02, 0.55, 1.08, "m_teal")
    F.box(mb, 0.15, W - 0.62, L - 0.15, W - 0.02, 1.2, 1.4, "m_white")
    F.box(mb, 0.15, W - 0.63, L - 0.15, W - 0.62, 1.3, 1.38, "m_teal")
    u0, u1, f0, f1 = 0.45, L - 0.75, 0.18, W - 0.75
    F.box(mb, u0, f0, u1, f1, tz, tz + 0.005, "fabric2")
    for a, b, c, d in ((u0, f0, u1, f0 + 0.05), (u0, f1 - 0.05, u1, f1), (u0, f0, u0 + 0.05, f1), (u1 - 0.05, f0, u1, f1)):
        F.box(mb, a, b, c, d, tz, tz + 0.03, "al")
    pitch = 0.45
    n = int((L - 1.3) // pitch) + 1
    ua = (L - 0.55 - (n - 1) * pitch) / 2 + 0.05
    cols = ("th_r", "th_y", "th_b", "th_g", "th_w", "th_k", "th_p", "th_r", "th_b")
    for k in range(n):
        uc = ua + k * pitch
        F.box(mb, uc - 0.11, W - 1.0, uc + 0.11, W - 0.6, 1.2, 1.4, "sew_head")
        F.box(mb, uc - 0.13, W - 1.08, uc + 0.13, W - 0.98, 1.02, 1.42, "m_white")
        F.box(mb, uc - 0.13, W - 1.09, uc + 0.13, W - 1.08, 1.12, 1.36, "m_teal")
        F.box(mb, uc - 0.04, W - 1.07, uc + 0.04, W - 1.01, tz + 0.03, 1.02, "chrome")
        F.box(mb, uc - 0.1, W - 1.1, uc + 0.1, W - 0.98, tz + 0.005, tz + 0.012, "m_dark")
        F.cv(mb, uc, tz - 0.1, W - 1.05, W - 0.3, 0.035, "m_dark", 8)
        F.box(mb, uc - 0.16, W - 0.55, uc + 0.16, W - 0.1, 1.4, 1.42, "al")
        for i in range(3):
            for j in range(3):
                F.cz(mb, uc - 0.1 + 0.1 * i, W - 0.48 + 0.14 * j, 1.42, 1.53, 0.026, cols[(k + i * 3 + j) % len(cols)], 8)
        F.cz(mb, uc, W - 0.12, 1.42, 1.58, 0.006, "chrome", 6)
    F.box(mb, ua - 0.2, W - 0.14, ua + (n - 1) * pitch + 0.2, W - 0.1, 1.57, 1.6, "chrome")    # 导线横杆（顶 1.6 = 表上的高）
    F.box(mb, L - 0.5, 0.05, L - 0.44, 0.11, tz, 1.25, "m_dark")
    F.box(mb, L - 0.7, 0.02, L - 0.3, 0.08, 1.2, 1.45, "m_dark")
    F.box(mb, L - 0.68, 0.015, L - 0.32, 0.02, 1.22, 1.43, "screen")
    F.box(mb, L - 0.15, W - 0.62, L - 0.02, W - 0.02, 0.3, 1.42, "m_teal")
    F.box(mb, 0.02, W - 0.62, 0.15, W - 0.02, 0.3, 1.42, "m_teal")


def m_laser(mb, q):
    """自动送料布料激光切割机：白机身蓝饰条（机身顶 0.72，表上的高 0.8 按机身算），上盖带深色观察窗（关着），后面送料布卷，前面收料台，右前角操作面板，后面排烟管。"""
    F = Fr(q, FRONT["激光机"])
    L, W = F.L, F.W
    b0, b1 = 0.28, W - 0.3
    for u in (0.08, L - 0.12):
        for v in (b0 + 0.04, b1 - 0.08):
            F.box(mb, u, v, u + 0.05, v + 0.05, 0, 0.08, "m_dark")
    F.box(mb, 0.02, b0, L - 0.02, b1, 0.08, 0.66, "m_white")
    F.box(mb, 0.02, b0 - 0.005, L - 0.02, b0, 0.58, 0.66, "paint_blue")
    F.box(mb, 0.15, b0 - 0.004, L * 0.48, b0, 0.15, 0.52, "m_grey")
    F.box(mb, L * 0.52, b0 - 0.004, L - 0.15, b0, 0.15, 0.52, "m_grey")
    F.box(mb, 0.0, b0, L, b1, 0.66, 0.72, "paint_blue")
    F.box(mb, 0.15, b0 + 0.08, L - 0.15, b1 - 0.08, 0.72, 0.74, "m_dark")
    F.box(mb, 0.0, b0, 0.15, b1, 0.72, 0.98, "paint_blue")
    F.box(mb, L - 0.15, b0, L, b1, 0.72, 0.98, "paint_blue")
    F.box(mb, 0.15, b0 + 0.02, L - 0.15, b1 - 0.02, 0.92, 0.98, "paint_blue")
    F.box(mb, 0.25, b0 + 0.1, L - 0.25, b1 - 0.1, 0.98, 0.99, "glass_dark")
    F.box(mb, 0.15, b0 + 0.02, L - 0.15, b0 + 0.05, 0.72, 0.92, "glass_dark")
    F.box(mb, L * 0.4, b0 - 0.03, L * 0.6, b0, 0.92, 0.95, "al")
    F.box(mb, L - 0.15, b0 - 0.1, L - 0.01, b0, 0.72, 0.9, "m_dark")
    F.box(mb, L - 0.14, b0 - 0.105, L - 0.02, b0 - 0.1, 0.75, 0.87, "screen")
    F.box(mb, 0.15, 0.02, L - 0.15, b0, 0.66, 0.69, "steel")
    F.box(mb, 0.3, 0.06, L * 0.55, b0 - 0.02, 0.69, 0.7, "fabric2")
    for u in (0.17, L - 0.21):
        F.box(mb, u, 0.04, u + 0.04, 0.08, 0, 0.66, "al")
    for u in (0.12, L - 0.16):
        F.box(mb, u, b1, u + 0.04, W - 0.02, 0.0, 0.62, "m_grey")
    F.cu(mb, W - 0.15, 0.48, 0.18, L - 0.18, 0.12, "fabric2", 18)
    F.cu(mb, b1 + 0.05, 0.66, 0.16, L - 0.16, 0.025, "chrome", 10)
    F.cv(mb, L / 2, 0.85, b1 - 0.02, b1 + 0.12, 0.08, "al", 14)


def m_pattern(mb, q):
    """电脑花样机：铝型材机架 + 台面（顶 0.8 = 表上的高），大机头横在后半，前面 XY 送料压框夹着布，右前角操作屏，台下控制箱、踏板、线架。"""
    F = Fr(q, FRONT["花样机"])
    L, W = F.L, F.W
    th = 0.8
    for u in (0.03, L - 0.07):
        for v in (0.06, W - 0.1):
            F.box(mb, u, v, u + 0.04, v + 0.04, 0, th - 0.03, "al")
    for v in (0.06, W - 0.1):
        F.box(mb, 0.03, v, L - 0.03, v + 0.04, 0.12, 0.16, "al")
    F.box(mb, 0.0, 0.0, L, W - 0.05, th - 0.03, th, "m_grey")
    hv0, hv1 = W - 0.42, W - 0.2
    un = L * 0.45
    F.box(mb, un - 0.18, hv0 - 0.02, L - 0.1, hv1 + 0.02, th, th + 0.04, "sew_head")
    F.box(mb, L - 0.3, hv0, L - 0.1, hv1, th + 0.04, th + 0.5, "sew_head")
    F.box(mb, un - 0.05, hv0 + 0.02, L - 0.1, hv1 - 0.02, th + 0.36, th + 0.5, "sew_head")
    F.box(mb, un - 0.1, hv0 - 0.03, un + 0.08, hv1, th + 0.2, th + 0.52, "sew_head")
    F.box(mb, un - 0.03, hv0 - 0.02, un + 0.01, hv0 + 0.02, th + 0.06, th + 0.2, "chrome")
    F.box(mb, L - 0.31, hv1, L - 0.13, hv1 + 0.12, th + 0.15, th + 0.4, "m_dark")
    F.box(mb, 0.08, hv0 - 0.1, L - 0.35, hv0 - 0.04, th, th + 0.07, "m_dark")
    fu0, fu1, fv0, fv1 = 0.12, L - 0.4, 0.08, hv0 - 0.12
    F.box(mb, fu0, fv0, fu1, fv1, th + 0.005, th + 0.01, "fabric")
    for a, b, c, d in ((fu0, fv0, fu1, fv0 + 0.035), (fu0, fv1 - 0.035, fu1, fv1), (fu0, fv0, fu0 + 0.035, fv1), (fu1 - 0.035, fv0, fu1, fv1)):
        F.box(mb, a, b, c, d, th + 0.01, th + 0.03, "al")
    F.box(mb, (fu0 + fu1) / 2 - 0.02, fv1, (fu0 + fu1) / 2 + 0.02, hv0 - 0.04, th + 0.03, th + 0.05, "al")
    F.cz(mb, L - 0.08, 0.08, th, th + 0.22, 0.015, "al", 8)
    F.box(mb, L - 0.2, 0.02, L - 0.02, 0.07, th + 0.18, th + 0.32, "m_dark")
    F.box(mb, L - 0.19, 0.015, L - 0.03, 0.02, th + 0.2, th + 0.3, "screen")
    F.box(mb, L * 0.4, W * 0.35, L * 0.8, W - 0.15, th - 0.3, th - 0.03, "m_dark")
    F.box(mb, L * 0.4, 0.05, L * 0.6, 0.3, 0.0, 0.06, "m_dark")
    F.cz(mb, 0.1, W - 0.12, th, 1.5, 0.008, "chrome", 6)
    F.cz(mb, 0.1, W - 0.2, th, th + 0.13, 0.03, "th_w", 10)


def m_film_wrapper(mb, q, big, front):
    """全自动 L 型封切 + 热收缩包装机（一体，u 顺着物流）：进料皮带 → 封切段（白机柜、透明防护罩、L 形封刀、背面膜卷、挂臂操作屏、三色灯（顶 = 表上的高））
    → 热收缩炉（不锈钢炉膛、红顶、炉口门帘、顶上热风电机）→ 出料辊道；台上一件待封、出口一件包好膜的。"""
    F = Fr(q, front)
    L, W = F.L, F.W
    H = 1.9 if big else 1.8
    cw = min(W - 0.6, 1.05) if big else W - 0.25
    c0 = 0.05
    c1 = c0 + cw
    vc = (c0 + c1) / 2
    z = 0.84
    F.box(mb, 0.0, vc - 0.3, 0.6, vc + 0.3, z - 0.02, z, "belt")
    for a, b in ((vc - 0.33, vc - 0.3), (vc + 0.3, vc + 0.33)):
        F.box(mb, 0.0, a, 0.6, b, z - 0.12, z + 0.02, "steel")
    for u in (0.05, 0.5):
        F.box(mb, u, vc - 0.28, u + 0.04, vc - 0.24, 0, z - 0.12, "steel")
        F.box(mb, u, vc + 0.24, u + 0.04, vc + 0.28, 0, z - 0.12, "steel")
    s0, s1 = 0.6, 2.2
    F.box(mb, s0, c0, s1, c1, 0, 0.05, "m_dark")
    F.box(mb, s0 + 0.02, c0 + 0.02, s1 - 0.02, c1 - 0.02, 0.05, z - 0.03, "m_white")
    F.box(mb, s0 + 0.1, c0 + 0.015, (s0 + s1) / 2 - 0.02, c0 + 0.02, 0.12, z - 0.12, "m_grey")
    F.box(mb, (s0 + s1) / 2 + 0.02, c0 + 0.015, s1 - 0.1, c0 + 0.02, 0.12, z - 0.12, "m_grey")
    F.box(mb, s0, c0, s1, c1, z - 0.03, z, "steel")
    F.box(mb, s0 + 0.15, c1 - 0.2, s1 - 0.15, c1 - 0.14, z + 0.08, z + 0.13, "m_dark")
    F.box(mb, s1 - 0.21, c0 + 0.12, s1 - 0.15, c1 - 0.14, z + 0.08, z + 0.13, "m_dark")
    for u in (s0 + 0.02, s1 - 0.06):
        for v in (c0 + 0.02, c1 - 0.06):
            F.box(mb, u, v, u + 0.04, v + 0.04, z, 1.5, "al")
    F.box(mb, s0 + 0.02, c0 + 0.02, s1 - 0.02, c1 - 0.02, 1.46, 1.5, "al")
    F.box(mb, s0 + 0.06, c0 + 0.02, s1 - 0.06, c0 + 0.03, z + 0.25, 1.46, "glass")
    F.box(mb, s0 + 0.06, c1 - 0.03, s1 - 0.06, c1 - 0.02, z + 0.25, 1.46, "glass")
    F.box(mb, s0 + 0.06, c0 + 0.06, s1 - 0.06, c1 - 0.06, 1.44, 1.46, "glass")
    rv, rr = (c1 + 0.14, 0.12) if big else (c1 + 0.1, 0.09)
    for u in (s0 + 0.2, s1 - 0.24):
        F.box(mb, u, rv - 0.03, u + 0.04, rv + 0.03, 0.05, z - 0.1, "steel")
    F.cu(mb, rv, z - 0.1, s0 + 0.26, s1 - 0.26, rr, "film", 18)
    F.cu(mb, rv, z - 0.1, s0 + 0.18, s1 - 0.18, 0.02, "chrome", 8)
    F.cz(mb, s0 + 0.1, c0 + 0.08, 1.5, 1.6, 0.02, "al", 8)
    F.box(mb, s0 + 0.0, c0 + 0.0, s0 + 0.34, c0 + 0.06, 1.55, 1.75, "m_dark")
    F.box(mb, s0 + 0.02, c0 - 0.005, s0 + 0.32, c0, 1.57, 1.73, "screen")
    tu, tv = s1 - 0.1, c1 - 0.1
    F.cz(mb, tu, tv, 1.5, H - 0.24, 0.015, "al", 8)
    for i, c in enumerate(("btn_red", "lamp_y", "btn_green")):
        F.cz(mb, tu, tv, H - 0.24 + 0.08 * i, H - 0.16 + 0.08 * i, 0.035, c, 12)
    t0, t1 = 2.3, 3.95
    k0, k1 = max(vc - (0.5 if big else 0.36), 0.02), min(vc + (0.5 if big else 0.36), W - 0.02)
    for u in (t0, t1 - 0.05):
        for v in (k0 + 0.02, k1 - 0.07):
            F.box(mb, u, v, u + 0.05, v + 0.05, 0, 0.78, "steel")
    F.box(mb, t0, k0 + 0.02, t1, k1 - 0.02, 0.3, 0.33, "steel")
    F.box(mb, t0 - 0.1, vc - 0.3, t1 + 0.1, vc + 0.3, z - 0.02, z, "m_dark")
    F.box(mb, t0 + 0.05, k0, t1 - 0.05, k1, 0.78, z - 0.02, "steel")
    F.box(mb, t0 + 0.05, k0, t1 - 0.05, k0 + 0.06, z, 1.4, "steel")
    F.box(mb, t0 + 0.05, k1 - 0.06, t1 - 0.05, k1, z, 1.4, "steel")
    F.box(mb, t0 + 0.05, k0, t1 - 0.05, k1, 1.12, 1.4, "steel")
    F.box(mb, t0 + 0.03, k0 - 0.01, t1 - 0.03, k1 + 0.01, 1.4, 1.48, "tunnel_red")
    for u in (t0 + 0.045, t1 - 0.055):
        F.box(mb, u, k0 + 0.06, u + 0.01, k1 - 0.06, z + 0.02, 1.12, "curtain")
    for u in (t0 + 0.45, t1 - 0.45):
        F.cz(mb, u, vc, 1.48, 1.62, 0.09, "m_grey", 14)
    F.box(mb, t1 - 0.6, k0 - 0.008, t1 - 0.2, k0, 0.95, 1.08, "screen")
    o0 = 4.0
    for a, b in ((vc - 0.34, vc - 0.3), (vc + 0.3, vc + 0.34)):
        F.box(mb, o0, a, L, b, z - 0.1, z, "al")
    u = o0 + 0.04
    while u < L - 0.03:
        F.cv(mb, u, z - 0.03, vc - 0.3, vc + 0.3, 0.025, "chrome", 8)
        u += 0.08
    for u in (o0 + 0.03, L - 0.07):
        F.box(mb, u, vc - 0.33, u + 0.04, vc - 0.29, 0, z - 0.1, "al")
        F.box(mb, u, vc + 0.29, u + 0.04, vc + 0.33, 0, z - 0.1, "al")
    F.box(mb, 1.1, vc - 0.15, 1.45, vc + 0.12, z, z + 0.12, "carton")
    F.box(mb, L - 0.42, vc - 0.15, L - 0.07, vc + 0.12, z, z + 0.12, "carton")
    F.box(mb, L - 0.425, vc - 0.155, L - 0.065, vc + 0.125, z + 0.12, z + 0.125, "film")
    F.lbl((t0 + t1) / 2, vc, 1.63, 1.4)


# ---- 车间设备清单里的线上 / 线边设备（DEV，示意尺寸，不画占位框）
def m_marker(mb, F, h):
    """紫外镭雕机（柜式）：机柜 + 工作台面，后立柱上挂激光头（场镜朝下），侧边显示器。"""
    L, W = F.L, F.W
    F.box(mb, 0.02, 0.02, L - 0.02, W - 0.02, 0, 0.05, "m_dark")
    F.box(mb, 0.03, 0.06, L - 0.03, W - 0.03, 0.05, 0.78, "m_white")
    F.box(mb, 0.08, 0.055, L - 0.08, 0.06, 0.15, 0.7, "m_grey")
    F.box(mb, 0, 0, L, W, 0.78, 0.82, "steel")
    F.box(mb, L / 2 - 0.12, W * 0.25, L / 2 + 0.12, W * 0.55, 0.82, 0.85, "m_teal")
    F.box(mb, L / 2 - 0.05, W - 0.16, L / 2 + 0.05, W - 0.06, 0.82, h - 0.06, "al")
    F.box(mb, L / 2 - 0.09, W * 0.3, L / 2 + 0.09, W - 0.05, 1.05, 1.25, "m_dark")
    F.cz(mb, L / 2, W * 0.4, 0.96, 1.05, 0.04, "m_dark", 12)
    F.box(mb, L / 2 - 0.07, W - 0.17, L / 2 + 0.07, W - 0.04, h - 0.06, h, "m_dark")
    F.box(mb, 0.03, W - 0.14, 0.3, W - 0.1, 1.0, 1.25, "m_dark")
    F.box(mb, 0.05, W - 0.145, 0.28, W - 0.14, 1.02, 1.23, "screen")


def m_robot(mb, F, h, tool):
    """桌面三轴机器人（自动点胶 / 锁螺丝）放在机柜上：白机柜、门缝，龙门架 + Z 轴头（点胶筒 / 电批），螺丝机带供料器，顶上示教屏。"""
    L, W = F.L, F.W
    F.box(mb, 0.02, 0.02, L - 0.02, W - 0.02, 0, 0.05, "m_dark")
    F.box(mb, 0.03, 0.03, L - 0.03, W - 0.03, 0.05, 0.8, "m_white")
    F.box(mb, L / 2 - 0.005, 0.025, L / 2 + 0.005, 0.03, 0.1, 0.75, "m_grey")
    F.box(mb, 0, 0, L, W, 0.8, 0.83, "m_grey")
    F.box(mb, 0.1, 0.12, L - 0.1, W - 0.1, 0.83, 0.9, "m_white")
    F.box(mb, L * 0.25, 0.1, L * 0.75, W * 0.55, 0.9, 0.92, "al")
    F.box(mb, L * 0.33, 0.16, L * 0.67, W * 0.45, 0.92, 0.95, "m_teal")
    for u in (0.1, L - 0.2):
        F.box(mb, u, W * 0.55, u + 0.1, W - 0.12, 0.9, 1.32, "m_white")
    F.box(mb, 0.1, W * 0.55, L - 0.1, W - 0.12, 1.22, 1.32, "m_white")
    F.box(mb, L / 2 - 0.06, W * 0.5, L / 2 + 0.06, W * 0.57, 1.0, 1.36, "m_dark")
    if tool == "glue":
        F.cz(mb, L / 2, W * 0.47, 1.0, 1.2, 0.022, "amber", 10)
        F.cz(mb, L / 2, W * 0.47, 0.96, 1.0, 0.004, "chrome", 6)
    else:
        F.cz(mb, L / 2, W * 0.47, 0.97, 1.24, 0.025, "m_dark", 10)
        F.box(mb, 0.08, 0.08, 0.26, 0.3, 0.9, 1.02, "m_grey")
        F.cz(mb, 0.17, 0.19, 1.02, 1.06, 0.07, "steel", 14)
    F.box(mb, L - 0.32, W - 0.12, L - 0.04, W - 0.08, h - 0.2, h, "m_dark")
    F.box(mb, L - 0.3, W - 0.125, L - 0.06, W - 0.12, h - 0.18, h - 0.02, "screen")


def m_5axis(mb, F, h):
    """五轴落地式点胶机：下机柜 + 上部铝框透明罩，罩里龙门和点胶头，顶盖、三色灯、侧边显示器。"""
    L, W = F.L, F.W
    F.box(mb, 0.02, 0.02, L - 0.02, W - 0.02, 0, 0.05, "m_dark")
    F.box(mb, 0.03, 0.03, L - 0.03, W - 0.03, 0.05, 0.85, "m_white")
    F.box(mb, L / 2 - 0.005, 0.025, L / 2 + 0.005, 0.03, 0.1, 0.8, "m_grey")
    F.box(mb, 0.15, 0.15, L - 0.15, W - 0.15, 0.85, 0.9, "al")
    for u in (0.02, L - 0.06):
        for v in (0.02, W - 0.06):
            F.box(mb, u, v, u + 0.04, v + 0.04, 0.85, h - 0.17, "al")
    for a, b, c, d in ((0.06, 0.02, L - 0.06, 0.03), (0.06, W - 0.03, L - 0.06, W - 0.02), (0.02, 0.06, 0.03, W - 0.06), (L - 0.03, 0.06, L - 0.02, W - 0.06)):
        F.box(mb, a, b, c, d, 0.87, h - 0.19, "glass")
    F.box(mb, 0.0, 0.0, L, W, h - 0.17, h - 0.07, "m_white")
    F.box(mb, 0.15, W / 2 - 0.04, L - 0.15, W / 2 + 0.04, h - 0.45, h - 0.35, "m_grey")
    F.box(mb, L / 2 - 0.07, W / 2 - 0.08, L / 2 + 0.07, W / 2 + 0.08, h - 0.75, h - 0.35, "m_dark")
    F.cz(mb, L / 2 + 0.03, W / 2 - 0.1, h - 0.85, h - 0.62, 0.02, "amber", 10)
    F.cz(mb, L - 0.1, W - 0.1, h - 0.07, h - 0.03, 0.03, "btn_green", 10)
    F.cz(mb, L - 0.1, W - 0.1, h - 0.03, h, 0.03, "lamp_y", 10)
    F.box(mb, 0.06, 0.0, 0.42, 0.03, 0.95, 1.2, "m_dark")
    F.box(mb, 0.08, -0.004, 0.4, 0.0, 0.97, 1.18, "screen")


def m_ultrasonic(mb, F, h):
    """超声波焊接机（落地）：下面发生器机柜、工作台和治具，后立柱 + 焊头机箱 + 顶上气缸，焊头朝下；台前双手按钮、急停。"""
    L, W = F.L, F.W
    F.box(mb, 0.04, 0.14, L - 0.04, W - 0.02, 0, 0.05, "m_dark")
    F.box(mb, 0.06, 0.16, L - 0.06, W - 0.04, 0.05, 0.78, "m_white")
    F.box(mb, L * 0.2, 0.155, L * 0.8, 0.16, 0.55, 0.7, "screen")
    F.box(mb, 0, 0, L, W * 0.78, 0.78, 0.82, "steel")
    F.box(mb, L / 2 - 0.08, 0.36, L / 2 + 0.08, 0.52, 0.82, 0.88, "m_teal")
    F.cz(mb, L / 2, W - 0.14, 0.82, h - 0.26, 0.05, "chrome", 14)
    F.box(mb, L / 2 - 0.13, 0.32, L / 2 + 0.13, W - 0.02, 1.2, 1.64, "m_white")
    F.box(mb, L / 2 - 0.13, 0.315, L / 2 + 0.13, 0.32, 1.5, 1.6, "m_teal")
    F.cz(mb, L / 2, W - 0.22, 1.64, h, 0.06, "al", 14)
    F.cz(mb, L / 2, 0.44, 0.92, 1.2, 0.035, "chrome", 12)
    for u in (0.08, L - 0.08):
        F.cz(mb, u, 0.05, 0.82, 0.86, 0.025, "btn_green", 10)
    F.cz(mb, L / 2, 0.05, 0.82, 0.86, 0.022, "btn_red", 10)


def m_plasma(mb, F, h):
    """等离子 / 电晕处理机（单机）：发生器机柜（面板、按钮），台面上治具，后角立杆横臂挂着喷枪朝下。"""
    L, W = F.L, F.W
    F.box(mb, 0.02, 0.02, L - 0.02, W - 0.02, 0, 0.05, "m_dark")
    F.box(mb, 0.03, 0.03, L - 0.03, W - 0.03, 0.05, 0.9, "m_grey")
    F.box(mb, L * 0.2, 0.025, L * 0.6, 0.03, 0.7, 0.82, "screen")
    F.cv(mb, L * 0.75, 0.76, 0.01, 0.03, 0.02, "btn_red", 10)
    F.box(mb, 0, 0, L, W, 0.9, 0.93, "steel")
    F.box(mb, L * 0.25, W * 0.25, L * 0.55, W * 0.6, 0.93, 0.97, "m_teal")
    F.cz(mb, L - 0.12, W - 0.12, 0.93, h - 0.04, 0.025, "al", 10)
    F.box(mb, L * 0.35, W - 0.15, L - 0.09, W - 0.09, h - 0.1, h - 0.04, "al")
    F.cz(mb, L * 0.4, W - 0.12, 1.05, h - 0.1, 0.03, "chrome", 10)
    F.cz(mb, L * 0.4, W - 0.12, 1.0, 1.05, 0.015, "m_dark", 8)


def m_vacuum(mb, F, h):
    """抽真空机：不锈钢机柜（散热格栅、面板），台面上真空腔、透明盖、把手。"""
    L, W = F.L, F.W
    F.box(mb, 0.02, 0.02, L - 0.02, W - 0.02, 0, 0.8, "steel")
    F.box(mb, 0.1, 0.015, L - 0.1, 0.02, 0.15, 0.35, "m_dark")
    F.box(mb, L * 0.55, 0.015, L - 0.08, 0.02, 0.6, 0.75, "screen")
    F.box(mb, 0.05, 0.05, L - 0.05, W - 0.05, 0.8, 0.86, "steel")
    F.box(mb, 0.06, 0.06, L - 0.06, W - 0.06, 0.86, h - 0.08, "glass")
    F.box(mb, 0.05, 0.05, L - 0.05, W - 0.05, h - 0.08, h - 0.05, "al")
    F.box(mb, L / 2 - 0.1, 0.03, L / 2 + 0.1, 0.06, h - 0.05, h, "m_dark")
    F.box(mb, 0.15, 0.15, L - 0.15, W - 0.15, 0.86, 0.95, "m_teal")


def m_xray(mb, F, h):
    """X 光检测机（柜式，线尾抽检）：铅防护柜、前门铅玻璃窗、斜面操作台、顶上显示器和警示灯。"""
    L, W = F.L, F.W
    F.box(mb, 0.02, 0.02, L - 0.02, W - 0.02, 0, 0.05, "m_dark")
    F.box(mb, 0.03, 0.03, L - 0.03, W - 0.03, 0.05, h - 0.25, "m_white")
    F.box(mb, 0.2, 0.025, L - 0.38, 0.03, 0.85, 1.3, "leadglass")
    F.box(mb, 0.2, 0.02, 0.24, 0.025, 0.9, 1.25, "al")
    F.box(mb, L - 0.34, 0.0, L - 0.05, 0.25, 0.9, 1.0, "m_grey")
    F.box(mb, L - 0.32, -0.004, L - 0.07, 0.0, 0.92, 0.98, "screen")
    F.box(mb, 0.1, W * 0.4, 0.62, W * 0.45, h - 0.25, h - 0.02, "m_dark")
    F.box(mb, 0.12, W * 0.4 - 0.004, 0.6, W * 0.4, h - 0.23, h - 0.04, "screen")
    F.cz(mb, L - 0.1, W - 0.1, h - 0.25, h - 0.1, 0.03, "lamp_y", 10)


def m_uv_oven(mb, F, h):
    """UV 固化炉（输送式，骑在线上）：四条腿、网带、白色灯箱（UV 紫光观察窗）、进出口门帘、顶上排风、侧面控制盒。u 顺着物流。"""
    L, W = F.L, F.W
    for u in (0.02, L - 0.07):
        for v in (0.02, W - 0.07):
            F.box(mb, u, v, u + 0.05, v + 0.05, 0, 0.8, "steel")
    F.box(mb, 0, 0.1, L, W - 0.1, 0.8, 0.83, "m_dark")
    for a, b in ((0.05, 0.1), (W - 0.1, W - 0.05)):
        F.box(mb, 0, a, L, b, 0.76, 0.86, "steel")
    F.box(mb, 0.25, 0.005, L - 0.25, W, 0.86, h - 0.05, "m_white")
    F.box(mb, 0.4, 0.15, L - 0.4, W - 0.15, h - 0.05, h, "m_grey")
    for u in (0.245, L - 0.25):
        F.box(mb, u, 0.12, u + 0.005, W - 0.12, 0.83, 0.95, "curtain")
    F.box(mb, 0.55, 0.0, L - 0.55, 0.005, 1.0, 1.08, "uv_glow")
    F.box(mb, L - 0.24, 0.0, L - 0.04, 0.12, 0.88, 1.15, "m_grey")
    F.box(mb, L - 0.22, -0.004, L - 0.06, 0.0, 0.95, 1.1, "screen")


def m_enclosed_inline(mb, F, h, kind):
    """骑在线上的自动机（视觉流水线式点胶机 / 自动等离子清洗）：铝框透明罩，罩里龙门和工作头（点胶筒 + 相机 / 等离子喷枪），
    线体从下面穿过去；顶盖、三色灯、前柱上显示器。u 顺着物流。"""
    L, W = F.L, F.W
    for u in (0.02, L - 0.06):
        for v in (0.02, W - 0.06):
            F.box(mb, u, v, u + 0.04, v + 0.04, 0, h - 0.12, "al")
    F.box(mb, 0.0, 0.25, L, W - 0.25, 0.8, 0.83, "belt_g")
    for a, b, c, d in ((0.06, 0.02, L - 0.06, 0.03), (0.06, W - 0.03, L - 0.06, W - 0.02)):
        F.box(mb, a, b, c, d, 0.78, 0.95, "m_white")
        F.box(mb, a, b, c, d, 0.95, h - 0.14, "glass")
    for u in (0.02, L - 0.03):
        F.box(mb, u, 0.06, u + 0.01, W - 0.06, 1.05, h - 0.14, "glass")
    F.box(mb, 0.0, 0.0, L, W, h - 0.12, h - 0.04, "m_white")
    F.box(mb, 0.08, W / 2 - 0.05, L - 0.08, W / 2 + 0.05, h - 0.45, h - 0.35, "m_grey")
    F.box(mb, L / 2 - 0.08, W / 2 - 0.08, L / 2 + 0.08, W / 2 + 0.08, h - 0.7, h - 0.35, "m_dark")
    if kind == "glue":
        F.cz(mb, L / 2 + 0.03, W / 2 - 0.1, h - 0.8, h - 0.6, 0.02, "amber", 10)
        F.cz(mb, L / 2 - 0.04, W / 2 - 0.1, h - 0.78, h - 0.7, 0.025, "m_dark", 10)     # 相机
    else:
        for du in (-0.05, 0.05):
            F.cz(mb, L / 2 + du, W / 2, h - 0.85, h - 0.7, 0.025, "chrome", 10)
        F.box(mb, 0.15, 0.15, L - 0.15, W - 0.15, h - 0.04, h, "m_grey")               # 顶上等离子发生器
    if kind == "glue":
        F.cz(mb, 0.08, 0.08, h - 0.04, h, 0.03, "btn_green", 10)
    F.box(mb, 0.06, -0.03, 0.4, 0.0, 1.0, 1.25, "m_dark")
    F.box(mb, 0.08, -0.034, 0.38, -0.03, 1.02, 1.23, "screen")


def m_weigher(mb, F, h):
    """在线检重秤（骑在包装台上）：进料、称重、出料三段皮带，不锈钢机架，侧边立杆上显示仪表。u 顺着物流。"""
    L, W = F.L, F.W
    for u in (0.03, L - 0.07):
        for v in (0.05, W - 0.09):
            F.box(mb, u, v, u + 0.04, v + 0.04, 0, 0.7, "steel")
    F.box(mb, 0.3, 0.12, L - 0.3, W - 0.12, 0.1, 0.7, "steel")
    for a, b in ((0.0, 0.36), (0.38, L - 0.38), (L - 0.36, L)):
        F.box(mb, a, 0.1, b, W - 0.1, 0.76, 0.8, "belt")
    for a, b in ((0.05, 0.1), (W - 0.1, W - 0.05)):
        F.box(mb, 0, a, L, b, 0.7, 0.82, "steel")
    F.cz(mb, L / 2, 0.06, 0.82, h - 0.18, 0.02, "steel", 8)
    F.box(mb, L / 2 - 0.15, 0.0, L / 2 + 0.15, 0.1, h - 0.2, h, "m_white")
    F.box(mb, L / 2 - 0.12, -0.004, L / 2 + 0.12, 0.0, h - 0.17, h - 0.03, "screen")


def m_case_sealer(mb, F):
    """封箱机（包装台出口）：不锈钢机架、辊床、两侧夹送皮带，门形架上胶带机芯和胶带卷，侧面控制盒，里面一个正在封的纸箱。u 顺着物流。"""
    L, W = F.L, F.W
    z = 0.62
    for u in (0.03, L - 0.08):
        for v in (0.06, W - 0.11):
            F.box(mb, u, v, u + 0.05, v + 0.05, 0, z - 0.04, "steel")
    F.box(mb, 0.03, 0.06, L - 0.03, W - 0.06, z - 0.06, z - 0.03, "steel")
    u = 0.08
    while u < L - 0.05:
        F.cv(mb, u, z - 0.01, 0.1, W - 0.1, 0.02, "chrome", 8)
        u += 0.1
    for a, b in ((0.05, 0.13), (W - 0.13, W - 0.05)):
        F.box(mb, 0.15, a, L - 0.15, b, z, z + 0.32, "m_dark")
    for a, b in ((0.0, 0.07), (W - 0.07, W)):
        F.box(mb, L / 2 - 0.08, a, L / 2 + 0.08, b, 0, 1.42, "m_white")
    F.box(mb, L / 2 - 0.2, 0.0, L / 2 + 0.2, W, 1.32, 1.45, "m_white")
    F.box(mb, L / 2 - 0.2, W / 2 - 0.12, L / 2 + 0.2, W / 2 + 0.12, 1.02, 1.32, "m_dark")
    F.cv(mb, L / 2 + 0.05, 1.22, W / 2 - 0.04, W / 2 + 0.04, 0.09, "tape", 14)
    F.box(mb, L - 0.3, 0.0, L - 0.08, 0.05, 0.75, 1.0, "m_grey")
    F.cv(mb, L - 0.19, 0.95, -0.02, 0.0, 0.02, "btn_red", 10)
    F.box(mb, 0.18, W / 2 - 0.22, L / 2 + 0.1, W / 2 + 0.22, z, z + 0.38, "carton")


DEV_MODEL = {"紫外镭雕机": m_marker, "等离子清洗设备（电晕机）": m_plasma, "三轴自动点胶机": lambda mb, F, h: m_robot(mb, F, h, "glue"),
             "三轴自动螺丝机": lambda mb, F, h: m_robot(mb, F, h, "screw"), "五轴落地式点胶机": m_5axis, "超声波机": m_ultrasonic,
             "抽真空机": m_vacuum, "X光检测设备": m_xray, "UV炉": m_uv_oven, "在线检重称": m_weigher,
             "视觉流水线式点胶机": lambda mb, F, h: m_enclosed_inline(mb, F, h, "glue"),
             "自动等离子清洗设备": lambda mb, F, h: m_enclosed_inline(mb, F, h, "plasma")}


def line_bench(mb, F, motor=None):
    """流水线一段（u 沿线）：两边防静电台面、中间绿色 PVC 皮带和两条铝边框、铝型材腿（约 1.6 m 一对）和横撑、底下纵向拉杆；motor = 'u0' / 'u1' 在那头装驱动电机。"""
    L, W = F.L, F.W
    bw = min(0.4, W * 0.35)
    r0, r1 = W / 2 - bw / 2 - 0.04, W / 2 + bw / 2 + 0.04
    F.box(mb, 0, 0, L, r0, 0.75, 0.78, "esd")
    F.box(mb, 0, r1, L, W, 0.75, 0.78, "esd")
    F.box(mb, 0, 0, L, 0.012, 0.72, 0.785, "al")
    F.box(mb, 0, W - 0.012, L, W, 0.72, 0.785, "al")
    F.box(mb, 0, r0, L, r0 + 0.04, 0.68, 0.82, "al")
    F.box(mb, 0, r1 - 0.04, L, r1, 0.68, 0.82, "al")
    F.box(mb, 0, r0 + 0.04, L, r1 - 0.04, 0.77, 0.795, "belt_g")
    n = max(2, int(L / 1.6) + 1)
    for k in range(n):
        u = 0.03 + (L - 0.1) * k / (n - 1)
        F.box(mb, u, 0.03, u + 0.04, 0.07, 0, 0.72, "al")
        F.box(mb, u, W - 0.07, u + 0.04, W - 0.03, 0, 0.72, "al")
        F.box(mb, u, 0.03, u + 0.04, W - 0.03, 0.66, 0.7, "al")
    for a, b in ((0.03, 0.07), (W - 0.07, W - 0.03)):
        F.box(mb, 0.05, a, L - 0.05, b, 0.1, 0.14, "al")
    if motor:
        u0 = 0.06 if motor == "u0" else L - 0.4
        F.box(mb, u0, W / 2 - 0.12, u0 + 0.34, W / 2 + 0.12, 0.44, 0.66, "m_dark")
        F.cz(mb, u0 + 0.17, W / 2, 0.36, 0.44, 0.08, "m_grey", 12)


def pack_bench(mb, F):
    """包装台一段（u 沿线）：白台面、满宽 0.6 m 皮带、铝腿。"""
    L, W = F.L, F.W
    F.box(mb, 0, 0, L, W, 0.75, 0.78, "bench")
    F.box(mb, 0, W / 2 - 0.3, L, W / 2 + 0.3, 0.78, 0.81, "belt")
    n = max(2, int(L / 1.6) + 1)
    for k in range(n):
        u = 0.03 + (L - 0.1) * k / (n - 1)
        for v in (0.03, W - 0.07):
            F.box(mb, u, v, u + 0.04, v + 0.04, 0, 0.75, "al")
        F.box(mb, u, 0.03, u + 0.04, W - 0.03, 0.15, 0.19, "al")


def line_frame(mb, F, keep):
    """流水线上方的灯架和物料架（u 沿线；keep(u) = 这个位置能不能立柱）：两根立柱骑在皮带两边框上，顶上横担、
    两条 LED 灯照着两边台面（离地 1.86 m），中段 1.2 m 高两边各一块物料板放蓝色零件盒；线上设备那几段不放物料板。"""
    L, W = F.L, F.W
    bw = min(0.4, W * 0.35)
    r0, r1 = W / 2 - bw / 2 - 0.04, W / 2 + bw / 2 + 0.04
    m = max(2, int(round(L / 2.4)) + 1)
    us = [0.05 + (L - 0.14) * k / (m - 1) for k in range(m)]
    us = [u for u in us if keep(u + 0.02, 0.15)]
    if len(us) < 2:
        return
    for u in us:
        F.box(mb, u, r0, u + 0.04, r0 + 0.04, 0.82, 1.95, "al")
        F.box(mb, u, r1 - 0.04, u + 0.04, r1, 0.82, 1.95, "al")
        F.box(mb, u, r0 - 0.34, u + 0.04, r1 + 0.34, 1.91, 1.95, "al")
    F.box(mb, us[0], W / 2 - 0.02, us[-1] + 0.04, W / 2 + 0.02, 1.91, 1.95, "al")
    for a, b in zip(us, us[1:]):
        for v0, v1 in ((r0 - 0.34, r0 - 0.2), (r1 + 0.2, r1 + 0.34)):
            F.box(mb, a + 0.06, v0, b - 0.02, v1, 1.86, 1.91, "m_white")
            F.box(mb, a + 0.08, v0 + 0.02, b - 0.04, v1 - 0.02, 1.855, 1.86, "led")
        if not keep((a + b) / 2, (b - a) / 2):
            continue
        for v0, v1 in ((r0 - 0.3, r0), (r1, r1 + 0.3)):
            F.box(mb, a + 0.04, v0, b, v1, 1.2, 1.22, "m_grey")
            u = a + 0.12
            while u + 0.3 < b - 0.05:
                F.box(mb, u, v0 + 0.03, u + 0.3, v1 - 0.03, 1.22, 1.34, "tote")
                u += 0.6


def lines_model(mb, fl, Ct):
    """产线（12-01 照实物重画）：铝型材流水线（防静电台面 + 中间皮带 + 线头驱动电机），线体两头各空 1.5 m（天车接料、进出料），
    中间立柱挂 LED 灯架、物料架；两侧每 0.8 m 一把椅子（11-28），线边单机占的位子和线上设备那段不放椅子。
    包装台：白台面 + 满宽皮带，过膜机、检重秤那段让给机器（机器自带输送）；出口外的封箱机在 equip 里。"""
    eq = fl.get("equip", [])
    side_r = [e for nm, e in eq if nm in SIDE_DEV]
    for ln in fl.get("lines", []):
        q = ln["rect"]
        along_x = (q[2] - q[0]) >= (q[3] - q[1])
        pack = ln["name"].startswith("包装")
        a0, a1 = (q[0], q[2]) if along_x else (q[1], q[3])
        fw = line_flow(ln)
        spans = []
        for nm, e in eq:
            if nm in INLINE_DEV:
                l2, rel = line_of(fl, e)
                if l2 is ln and rel == "on":
                    spans.append((e[0], e[2]) if along_x else (e[1], e[3]))
        # 12-01 包装台出口的封箱机只画 equip 里那台（CAD_PACK，接在台子外头，平面图上也是它）；原来台尾这里还画了一台，重复了
        head_end = (a0 if fw == "e" else a1) if along_x else (a1 if fw == "s" else a0)   # 线头那一端

        def keep(p, half, s_lo):
            g = s_lo + p                                 # 换成沿线坐标
            if g - half < a0 + 1.5 or g + half > a1 - 1.5:
                return False
            return all(g + half <= c0 - 0.1 or g - half >= c1 + 0.1 for c0, c1 in spans)
        for s in split_by_cols(q, along_x):
            s_lo, s_hi = (s[0], s[2]) if along_x else (s[1], s[3])
            fr = "s" if along_x else "e"
            for p0, p1 in subtract(s_lo, s_hi, spans):
                if p1 - p0 < 0.3:
                    continue
                seg = (p0, s[1], p1, s[3]) if along_x else (s[0], p0, s[2], p1)
                F = Fr(seg, fr)
                if pack:
                    pack_bench(mb, F)
                else:
                    mot = ("u0" if abs(p0 - head_end) < 1e-6 else "u1") if (abs(p0 - head_end) < 1e-6 or abs(p1 - head_end) < 1e-6) else None
                    line_bench(mb, F, mot)
            if not pack and s_hi - s_lo > 3.0:
                line_frame(mb, Fr(s, fr), lambda p, h, s_lo=s_lo: keep(p, h, s_lo))
            if pack:
                continue

            def seat_ok(x, y):
                r = (x - 0.25, y - 0.25, x + 0.25, y + 0.25)
                if any(r[0] < e[2] and e[0] < r[2] and r[1] < e[3] and e[1] < r[3] for e in side_r):
                    return False
                g = x if along_x else y
                return all(g + 0.25 <= c0 or g - 0.25 >= c1 for c0, c1 in spans)
            k = s_lo + 0.4
            while k < s_hi - 0.3:                        # 椅子贴着台面（中心离台边 0.3），两线之间留出过道；11-28 用户：工位宽 0.8 m（原 1.2）
                for x, y in (((k, s[1] - 0.3), (k, s[3] + 0.3)) if along_x else ((s[0] - 0.3, k), (s[2] + 0.3, k))):
                    if seat_ok(x, y):
                        chair(mb, x, y)
                k += SEAT_PITCH
        if ln["name"]:
            x, y = ((q[0] + q[2]) / 2, q[1] - 0.6) if not along_x else (q[0] - 0.9, (q[1] + q[3]) / 2)
            text(Ct, ln["name"], 0.3, x, y, 0.02, role="txt_grey")


EQUIP = {  # 设备示意：(机身高, 顶部件高, 机身色, 顶部件色)
    "绣花机": (1.05, 0.55, "m_white", "m_teal"), "裁布台": (0.88, 0.02, "bench", "fabric"), "激光机": (0.65, 0.15, "m_dark", "m_grey"),   # 11-28 高度按设备尺寸表：绣花机 1.6、激光机 0.8、花样机 0.8
    "裁切机": (1.0, 0.45, "m_grey", "m_teal"), "花样机": (0.55, 0.25, "m_white", "m_dark"), "缝纫机": (0.75, 0.32, "desk", "m_white"),
    "返工台": (0.78, 0.0, "bench", "bench"), "待返工架": (1.5, 0.0, "cabinet", "cabinet"), "返工后待检架": (1.5, 0.0, "cabinet", "cabinet"),   # 11-19 返工区
    "标签柜": (1.9, 0.0, "cabinet", "cabinet"), "隔挡": (1.5, 0.0, "part", "part"), "静电测试": (1.0, 0.25, "m_white", "m_teal"), "封箱机": (0.72, 0.55, "m_grey", "m_dark"),   # 11-17 包装台北头的封箱机
}


def equip_model(mb, fl, mbp=None):
    for nm, q in fl.get("equip", []):
        if not clear_of_cols(q, 0.02):
            continue
        if nm in SIZE_TABLE and mbp is not None:          # 12-01 设备尺寸表的长 × 宽 × 高（蓝色线框）
            placeholder(mbp, q, SIZE_H.get(nm) or DEV[nm][2])
        if nm in SEWING:                                  # 12-01 照实物：平车 / 高车 / 人字车 / 长臂车，人坐北侧
            m_sewing(mb, q, nm)
            chair(mb, (q[0] + q[2]) / 2, q[3] + 0.3)
            continue
        real = {"摇臂裁切机": lambda: m_swing_cutter(mb, q), "四柱液压机（大）": lambda: m_press4(mb, q, nm),
                "四柱液压机（小）": lambda: m_press4(mb, q, nm), "切布台": lambda: m_cut_table(mb, q),
                "绣花机": lambda: m_embroidery(mb, q), "激光机": lambda: m_laser(mb, q), "花样机": lambda: m_pattern(mb, q),
                "包装过膜机（大）": lambda: m_film_wrapper(mb, q, True, dev_front(fl, q, "e")),
                "包装过膜机（小）": lambda: m_film_wrapper(mb, q, False, dev_front(fl, q, "e")),
                "封箱机": lambda: m_case_sealer(mb, Fr(q, "e"))}           # 封箱机接在包装台北头外（包装台都往北出）
        if nm in real:
            real[nm]()
            continue
        if nm in DEV_MODEL:                               # 12-01 线上 / 线边设备照实物（示意尺寸，正面朝向见 dev_front）
            DEV_MODEL[nm](mb, Fr(q, dev_front(fl, q)), DEV[nm][2])
            continue
        h, top, c0, c1 = EQUIP.get(nm, (1.0, 0.3, "m_grey", "m_dark"))
        if nm in SEWING:                                  # 11-28 平车 / 高车 / 人字车 / 长臂车：缝纫台 + 机头 + 椅子（人坐北侧）
            h, top = 0.75, 0.15
            desk(mb, *q, h=h)
            mb.pbox(q[0] + 0.25, q[1] + 0.12, q[0] + 0.65, min(q[3] - 0.12, q[1] + 0.43), h, h + top, "m_white")
            chair(mb, (q[0] + q[2]) / 2, q[3] + 0.3)
            continue
        if nm in DEV:                                     # 11-23 车间设备清单里的设备（floors_upper.DEV，示意尺寸）：机身 + 顶上一块青色面板
            hh, body = DEV[nm][2], {"w": "m_white", "g": "m_grey", "d": "m_dark"}[DEV[nm][5]]
            if nm == "排气扇":                            # 挂墙，离地 2.1 m
                mb.pbox(*q, 2.1, 2.1 + hh, body)
                mb.pbox(q[0], q[1] + 0.08, q[2], q[3] - 0.08, 2.18, 2.1 + hh - 0.08, "m_dark")
                continue
            if nm == "老化架":                            # 四层搁板 + 立柱，搁板上一排待老化的产品
                for px, py in ((q[0], q[1]), (q[2] - 0.05, q[1]), (q[0], q[3] - 0.05), (q[2] - 0.05, q[3] - 0.05)):
                    mb.pbox(px, py, px + 0.05, py + 0.05, 0, hh, "m_dark")
                for z in (0.15, 0.6, 1.05, 1.5):
                    mb.pbox(q[0], q[1], q[2], q[3], z, z + 0.03, body)
                    mb.pbox(q[0] + 0.1, q[1] + 0.12, q[2] - 0.1, q[3] - 0.12, z + 0.03, z + 0.2, "m_white")
                continue
            mb.pbox(*q, 0, hh - 0.12, body)
            mb.pbox(q[0] + 0.04, q[1] + 0.04, q[2] - 0.04, q[3] - 0.04, hh - 0.12, hh, "m_teal")
            continue
        if nm == "垂直输送机":                          # 料箱垂直输送机（11-04）：钢框井道到顶，东西北三面围板，南面敞开出箱，外面一段出箱辊道
            x0, y0, x1, y1 = q
            for px, py in ((x0, y0), (x1 - 0.1, y0), (x0, y1 - 0.1), (x1 - 0.1, y1 - 0.1)):
                mb.pbox(px, py, px + 0.1, py + 0.1, 0, H_EXT, "m_dark")
            mb.pbox(x0 + 0.1, y1 - 0.06, x1 - 0.1, y1, 0, H_EXT, "m_grey")
            for xa in (x0, x1 - 0.04):
                mb.pbox(xa, y0 + 0.1, xa + 0.04, y1 - 0.1, 0, H_EXT, "m_grey")
            mb.pbox(x0 + 0.2, y0 - 0.7, x1 - 0.2, y0, 0, 0.62, "m_grey")
            mb.pbox(x0 + 0.25, y0 - 0.7, x1 - 0.25, y0, 0.62, 0.67, "m_dark")
            continue
        if nm == "码垛位":                                # 11-17 包装车间线尾：托盘 + 码了一半的纸箱
            mb.pbox(*q, 0, 0.14, "pallet")
            mb.pbox(q[0] + 0.05, q[1] + 0.05, q[2] - 0.05, q[3] - 0.05, 0.14, 1.1, "carton")
            continue
        if nm == "缠膜机":                                # 11-17 26栋3F：圆转盘（方块示意）+ 东北角立柱 + 转盘上一托缠好的
            x0, y0, x1, y1 = q
            mb.pbox(x0, y0, x1, y1, 0, 0.09, "m_grey")
            mb.pbox(x1 - 0.22, y1 - 0.22, x1, y1, 0, 2.4, "m_dark")
            mb.pbox(x0 + 0.25, y0 + 0.25, x1 - 0.35, y1 - 0.35, 0.09, 0.23, "pallet")
            mb.pbox(x0 + 0.3, y0 + 0.3, x1 - 0.4, y1 - 0.4, 0.23, 1.3, "carton")
            continue
        if nm == "缝纫机":                                # 台面沿 x，机头在台面中间偏左，人坐北侧
            desk(mb, *q, h=h)
            mb.pbox(q[0] + 0.25, q[1] + 0.12, q[0] + 0.65, q[3] - 0.12, h, h + top, c1)
            chair(mb, (q[0] + q[2]) / 2, q[3] + 0.3)
            continue
        mb.pbox(*q, 0, h, c0)
        if nm == "绣花机":                                # 多头绣花机：沿长边一排机头
            n = int((q[3] - q[1]) // 0.5)
            for k in range(n):
                y = q[1] + 0.1 + k * (q[3] - q[1] - 0.2) / n
                mb.pbox(q[0] + 0.3, y, q[0] + 0.8, y + 0.3, h, h + top, c1)
        elif top > 0:
            mb.pbox(q[0] + 0.1, q[1] + 0.1, q[2] - 0.1, q[3] - 0.1, h, h + top, c1)


CAD_EQUIP_3D = ("降压变压器 380/110V", "110V 配电箱", "半成品充电架")


def cad_equip_model(mb, fl):
    """12-16 老化房变压房 / 带电池半成品间的设备（28栋2F、26栋3F 两层，floors_upper._xfmr_edit 加在读图数据 equip 里，进的是 equip_cad，
    equip_model 不画）：只认 CAD_EQUIP_3D 这几种名字，示意尺寸，平面位置照 rect；不分层，哪层 equip_cad 里有就画。"""
    for e in fl.get("equip_cad", []):
        nm, q = (e.get("name"), e.get("rect")) if isinstance(e, dict) else (None, None)
        if nm not in CAD_EQUIP_3D or not q:
            continue
        x0, y0, x1, y1 = q
        if nm == "半成品充电架":                         # 四层搁板 + 立柱（同老化架），搁板上一排充电中的半成品
            for px, py in ((x0, y0), (x1 - 0.05, y0), (x0, y1 - 0.05), (x1 - 0.05, y1 - 0.05)):
                mb.pbox(px, py, px + 0.05, py + 0.05, 0, 1.8, "m_dark")
            for z in (0.15, 0.6, 1.05, 1.5):
                mb.pbox(x0, y0, x1, y1, z, z + 0.03, "m_grey")
                mb.pbox(x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1, z + 0.03, z + 0.18, "m_white")
        elif nm == "110V 配电箱":                        # 挂墙箱：底边离地 0.8 m，高 1.0 m
            mb.pbox(x0, y0, x1, y1, 0.8, 1.8, "m_grey")
            mb.pbox(x1 - 0.01, y0 + 0.03, x1 + 0.005, y1 - 0.03, 0.83, 1.77, "m_dark")
        else:                                             # 降压变压器：底座 + 柜体 + 顶盖
            mb.pbox(x0, y0, x1, y1, 0, 0.1, "m_dark")
            mb.pbox(x0 + 0.03, y0 + 0.03, x1 - 0.03, y1 - 0.03, 0.1, 1.4, "m_grey")
            mb.pbox(x0, y0, x1, y1, 1.4, 1.45, "m_dark")


def dev_labels(Ct, fl):
    """11-23 车间设备清单里的设备：顶面写短名（中英各一份，网页按语言显示）。"""
    for nm, q in fl.get("equip", []):
        if nm not in DEV or not clear_of_cols(q, 0.02):
            continue
        _l, _w, hh, zh, en_, _c = DEV[nm]
        size = max(0.12, min(0.24, 0.85 * (q[2] - q[0]) / len(zh)))
        z = (2.1 + hh + 0.02) if nm == "排气扇" else hh + 0.02
        x, y = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
        if tuple(q) in LBL:                               # 12-01 照实物的模型：标签放在不被机头 / 摇臂挡住的地方
            x, y, z, wd = LBL[tuple(q)]
            size = max(0.08, min(0.24, 0.85 * wd / len(zh)))
        text(Ct, zh, size, x, y, z, role="txt", body_en=en_)


def entries_model(mb, fl, Ct):
    """风淋室：两侧壁 + 顶，前后通透（人从更衣进车间穿过去）；物料入口在地上写字。"""
    extra = []
    for e in fl.get("entries", []):
        kind, q = e[0], e[1]
        if kind == "风淋":
            x0, y0, x1, y1 = q
            thru_x = (y1 - y0) >= (x1 - x0)              # 窄边方向穿过
            out = e[2] if len(e) > 2 else ("e" if thru_x else "n")   # 进车间那头（墙上开门），默认东头或北头
            if thru_x:
                mb.pbox(x0, y0, x1, y0 + 0.1, 0, 2.2, "shower")
                mb.pbox(x0, y1 - 0.1, x1, y1, 0, 2.2, "shower")
                mb.pbox(x0, y0, x1, y1, 2.2, 2.35, "shower")
                x = x1 if out == "e" else x0
                extra.append([x, y0 + 0.1, x, y1 - 0.1])
            else:
                mb.pbox(x0, y0, x0 + 0.1, y1, 0, 2.2, "shower")
                mb.pbox(x1 - 0.1, y0, x1, y1, 0, 2.2, "shower")
                mb.pbox(x0, y0, x1, y1, 2.2, 2.35, "shower")
                y = y1 if out == "n" else y0
                extra.append([x0 + 0.1, y, x1 - 0.1, y])
            text(Ct, "风淋", 0.32, (x0 + x1) / 2, (y0 + y1) / 2, 2.4, role="txt_red")
        elif kind == "传递窗":                            # 无尘车间墙上的传递窗：产品从这里递出去，人不能过
            x0, y0, x1, y1 = q
            mb.pbox(x0, y0 - 0.1, x1, y1 + 0.1, 0.8, 1.6, "lift")
            mb.pbox(x0 + 0.1, y0 - 0.11, x1 - 0.1, y1 + 0.11, 0.9, 1.5, "glass")
            text(Ct, "传递窗", 0.28, (x0 + x1) / 2, y1 + 0.6, 0.02, role="txt_blue")
        elif kind == "逃生门":                            # 逃生门（11-04）：只出不进，地上写字
            text(Ct, "逃生门", 0.3, (q[0] + q[2]) / 2, q[1] + 0.5, 0.02, role="txt_red")
        else:
            x, y = q[0], (q[1] + q[3]) / 2
            text(Ct, "物料入口（货梯来）", 0.32, x + 1.9, y, 0.02, role="txt_blue")
    return extra


def zones_model(mb, fl, Ct):
    for z in fl.get("zones", []):
        q = z["rect"]
        for a, b, h in ((q[0], q[2], True), (q[1], q[3], False)):
            k = a
            while k < b:
                e = min(b, k + 0.6)
                if h:
                    mb.pbox(k, q[1], e, q[1] + 0.08, 0, 0.012, "zone")
                    mb.pbox(k, q[3] - 0.08, e, q[3], 0, 0.012, "zone")
                else:
                    mb.pbox(q[0], k, q[0] + 0.08, e, 0, 0.012, "zone")
                    mb.pbox(q[2] - 0.08, k, q[2], e, 0, 0.012, "zone")
                k += 1.0
        text(Ct, z["name"], 0.55, (q[0] + q[2]) / 2, (q[1] + q[3]) / 2, 0.02, rot_z=math.pi / 2 if (q[3] - q[1]) > (q[2] - q[0]) else 0,
             role="txt_blue")


def furnish(mb, fl):
    if fl.get("source") == "cad":                       # 按实测还原的层：只放图上画了的家具（办公桌椅、会议桌、前台、更衣柜）
        for f in fl.get("furniture", []):
            q, typ = f["rect"], f["type"]
            if typ == "椅子":
                chair(mb, (q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
            elif typ in ("办公桌", "会议桌"):
                desk(mb, *q, h=0.75)
            elif typ == "前台":
                mb.pbox(*q, 0, 1.05, "desk")
            elif typ == "更衣柜":
                mb.pbox(*q, 0, 1.8, "cabinet")
            elif typ == "沙发":                           # 11-27 接待区沙发组
                sofa(mb, q, f.get("face", "n"))
            elif typ == "茶几":
                desk(mb, *q, h=0.42)
            elif typ == "吧凳":
                x, y = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2
                mb.pbox(x - 0.19, y - 0.19, x + 0.19, y + 0.19, 0.72, 0.78, "sofa")
                mb.pbox(x - 0.03, y - 0.03, x + 0.03, y + 0.03, 0.03, 0.72, "desk_leg")
                mb.pbox(x - 0.18, y - 0.18, x + 0.18, y + 0.18, 0.0, 0.03, "desk_leg")
            elif "柜" in f.get("name", ""):                 # 矮柜等（吧台后柜在窗台下，0.9 m）
                mb.pbox(*q, 0, f.get("h", 1.0), "cabinet")
            else:
                mb.pbox(*q, 0, 0.75, "desk")
        return
    # 门口留空：所有房间门、核心筒门、物料门 / 逃生门，门两侧各 1.5 m 不放卡板
    alld = [d for r in fl["rooms"] for d in room_doors(fl, r)] + [d for c in fl_cores(fl) for d in c["doors"]] + \
        [e[1] for e in fl.get("entries", []) if e[0] in ("物料门", "逃生门")]
    keep = [[min(d[0], d[2]) - 1.5, min(d[1], d[3]) - 1.5, max(d[0], d[2]) + 1.5, max(d[1], d[3]) + 1.5] for d in alld]
    for r in fl["rooms"]:
        if r["kind"] in ("work", "clean"):
            continue                                     # 车间里放的是产线、设备（另画）
        doors = room_doors(fl, r)
        # 子房间让开（再留 0.8 m 给它的门）；几个矩形拼成的房间只在最大的一块里摆，split 的各间各摆
        AVOID[:] = [[q[0] - 0.8, q[1] - 0.8, q[2] + 0.8, q[3] + 0.8] for s in fl["rooms"] if s.get("parent") == r["name"] for q in s["rects"]]
        rects = r["rects"] if r.get("split") or r["kind"] == "office" else [max(r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))]
        for q in rects:
            if r["kind"] == "office":
                furnish_office(mb, q)
            elif r["kind"] == "meeting":
                furnish_meeting(mb, q, r["name"], doors)
            elif r["kind"] == "store" and (walled(fl, r) or r.get("cage") or "治具" in r["name"]):   # 治具区、围笼不砌墙也是货架
                furnish_store(mb, q, doors, r["name"])
            elif r["kind"] == "store":
                furnish_zone(mb, q, keep)
            elif r["kind"] == "lab":
                furnish_lab(mb, q, doors, r["name"], r.get("bench"))
            elif r["kind"] == "rest":
                furnish_rest(mb, q, doors, r["name"], [e[1] for e in fl.get("entries", []) if e[0] == "风淋"], r.get("bench"))
            elif r["kind"] == "room":
                furnish_room(mb, q, doors, r["name"])
        AVOID.clear()


# =============================================================================== 文字
def label_spot(fl, r):
    """名字放在房间（扣掉子房间后）最大的一块空地中间。"""
    kids = [q for s in fl["rooms"] if s.get("parent") == r["name"] for q in s["rects"]]
    best = None
    for q in r["rects"]:
        for fx in (0.5, 0.3, 0.7):
            for fy in (0.5, 0.25, 0.75, 0.12, 0.88):
                pt = (q[0] + (q[2] - q[0]) * fx, q[1] + (q[3] - q[1]) * fy)
                if inside(pt, kids):
                    continue
                a = (q[2] - q[0]) * (q[3] - q[1])
                if best is None or a > best[0]:
                    best = (a, pt, q)
                break
            else:
                continue
            break
    if best is None:
        q = max(r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        return ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2), q
    return best[1], best[2]


def labels(Ct, fl, key):
    for r in fl["rooms"]:
        kids = any(s.get("parent") == r["name"] for s in fl["rooms"])
        a = group_total(fl, r) if kids else room_area(fl, r)
        tag = "（无尘）" if r["kind"] == "clean" else ""
        body = "%s%s\n%d ㎡" % (r["name"], tag, round(a))
        (x, y), q = label_spot(fl, r)
        w, d = q[2] - q[0], q[3] - q[1]
        n = max(len(r["name"]) + len(tag), 4)
        rot = d > w * 1.6 and w < n * 0.55               # 窄长条竖着写
        span = d if rot else w
        size = max(0.28, min(0.75 if not r.get("parent") else 0.5, 0.85 * span / n))
        z = H_PART + 0.06 if walled(fl, r) else 1.6
        body_en, size_en = label_en(r, a, span, (w if rot else d), 0.75 if not r.get("parent") else 0.5)
        text(Ct, body, size, x, y, z, rot_z=math.pi / 2 if rot else 0.0,
             role="txt" if walled(fl, r) else "txt_grey", body_en=body_en, size_en=size_en, tag="房")
    if CORRIDOR[0] in corridors(fl):
        text(Ct, "走廊", 0.45, 8.0, 24.0, 0.02, rot_z=math.pi / 2, role="txt_grey")
    if CORRIDOR[1] in corridors(fl):
        text(Ct, "电梯厅", 0.45, 12.5, 44.8, 0.02, role="txt_grey")
    sh = fl_shell(fl)
    for side, a, b in rollers_of(key):
        if side in ("W", "E"):
            text(Ct, "吊装卷帘门", 0.32, 1.4 if side == "W" else sh["W"] - 1.4, (a + b) / 2, 0.02, rot_z=math.pi / 2, role="txt_grey")
        else:
            text(Ct, "吊装卷帘门", 0.32, (a + b) / 2, 1.0 if side == "S" else sh["D"] - 1.0, 0.02, role="txt_grey")
    text(Ct, FLOOR_TITLES[key], 1.0, sh["W"] / 2, -2.4, 0.0, tag="题")


def label_en(r, a, span, cross, cap):
    """英文房间名：长名字按词拆成 1–3 行，取字最大的那种（行数多了字要放得下另一个方向）；第二行起是面积。"""
    name = en(r["name"])
    if name is None:
        raise SystemExit("术语表缺：" + r["name"])
    name += " (cleanroom)" if r["kind"] == "clean" else ""
    words = name.split(" ")
    best = None
    for n in (1, 2, 3):
        if n > len(words):
            break
        target = len(name) / n                          # 尽量等长地分成 n 行
        rows, cur = [], ""
        for wd in words:
            if cur and len(cur) + 1 + len(wd) > target * 1.15 and len(rows) < n - 1:
                rows.append(cur)
                cur = wd
            else:
                cur = (cur + " " + wd).strip()
        rows.append(cur)
        sz = min(cap, 0.85 * span / (max(len(t) for t in rows) * 0.56), 0.8 * cross / ((len(rows) + 1) * 1.25))
        if best is None or sz > best[0] * 1.1:
            best = (sz, rows)
    sz, rows = best
    return "\n".join(rows) + "\n%d m²" % round(a), max(0.2, sz)


# =============================================================================== 组装、导出
def build_floor(key, fitted=False):
    """fitted 时由 fitout 程序按门窗表和最新机电数据提供围护及装修层。"""
    global H_EXT
    fl = FLOORS[key]
    H_EXT = fl.get("clear_h", 3.9)                      # 11-17：层内净高按实测图（楼板底）
    CUR["fl"], CUR["inner"], CUR["key"] = fl, fl_inner(fl), key
    COL_RECTS[:] = fl_cols(fl)
    C = coll(key)
    Ct = coll(key + "_文字")
    mb = MB()
    if not fitted:
        shell(mb, key)
        mb.build(key + "_结构", C)
        floors(mb, fl)
        mb.build(key + "_地面", C)
    cores(mb, Ct, fitted)
    mb.build(key + "_楼梯电梯", C)
    bridge(mb, Ct, key, C)
    mb.build(key + "_连廊", C)
    if not fitted:
        extra = entries_model(mb, fl, Ct)
        walls(mb, fl, extra)
        fences(mb, fl)
        mb.build(key + "_隔墙", C)
        door_leaves(mb, fl)
        mb.build(key + "_门扇", C)
    else:
        fences(mb, fl)
        mb.build(key + "_围网", C)
    lines_model(mb, fl, Ct)
    mbp = MB()
    equip_model(mb, fl, mbp)
    cad_equip_model(mb, fl)                             # 12-16 28栋2F、26栋3F 变压器、配电箱、充电架（在 equip_cad 里）
    dev_labels(Ct, fl)
    zones_model(mb, fl, Ct)
    mb.build(key + "_产线设备", C)
    mbp.build(key + "_设备占位", C)                     # 12-01 设备尺寸表的占位框（网页「占位框」开关按物体名找它）
    furnish(mb, fl)
    mb.build(key + "_家具", C)
    labels(Ct, fl, key)
    auto = {r["name"]: room_doors(fl, r) for r in fl["rooms"] if walled(fl, r) and r.get("parent") and not r["doors"]}
    print("FLOOR", key, json.dumps(auto, ensure_ascii=False))


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_materials()
    for key in FLOORS:
        build_floor(key)
    print("BUILD_OK")


def export_web(extras=False, keys=None, output=None):
    """每层一个 GLB：文字转扁平网格（不挤出、降低曲线精度）。"""
    output = output or WEB_DIR
    os.makedirs(output, exist_ok=True)
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in [o for o in bpy.data.objects if o.type == "FONT"]:
        ob.data.extrude = 0.0
        ob.data.resolution_u = 3
    dg.update()
    for ob in [o for o in bpy.data.objects if o.type == "FONT"]:
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        nob = bpy.data.objects.new(ob.name, me)
        nob.matrix_world = ob.matrix_world.copy()
        for c in ob.users_collection:
            c.objects.link(nob)
        bpy.data.objects.remove(ob)
    for key, fk in (keys or FILE_KEY).items():
        show = (key, key + "_文字")
        if extras:
            # 新版按工种分多级子集合，避免顶层 exclude 影响子集合的可见性。
            bpy.context.view_layer.update()
            bpy.ops.object.select_all(action="DESELECT")
            for name in show:
                if name in bpy.data.collections:
                    for ob in bpy.data.collections[name].all_objects:
                        ob.select_set(True)
        else:
            for lc in bpy.context.view_layer.layer_collection.children:
                lc.exclude = lc.name not in show
        path = os.path.join(output, fk + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=extras, use_visible=True, export_apply=True,
                                  export_yup=True, export_texcoords=False, export_normals=True,
                                  export_cameras=False, export_lights=False, export_extras=extras)
        print("web saved", path, os.path.getsize(path))


if "build" in ACT:
    build()
if "web" in ACT:
    export_web()
