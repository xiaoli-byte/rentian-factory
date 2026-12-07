# -*- coding: utf-8 -*-
"""科孚注塑车间（26栋1F）+ 注塑仓库（二楼）三维模型和效果图。布局数据在 layout_26.py（fire() 按 1幢消防图、warehouse()）。
整栋首层按消防图：外墙、柱子（0.5 m 方柱）、南端现有附房（楼梯、盐雾室、品检室、电房）、北端楼梯货梯和走廊、
各出口（西侧装卸口、西北卷帘门、西北楼梯口、西南楼梯外门、东北出口）和北墙新开的 AGV 门洞。
机台外形是按占地尺寸做的示意（机座、合模防护罩、射台、料斗、操作屏），颜色区分品牌；新砌隔墙 3 m 高、不封顶，
现有附房的墙做到顶。窗、行车没有放；货架层数、门宽是假设值，见 layout_26.py。
模型坐标沿用注塑部草图的方向：x = u（从北端往南），y = D - v（东墙在 y = D）。

用法（Blender 读不了 DLP 加密的脚本文件，用 Git Bash 的 cat 管道拼接）：
  cd 模型 && cat layout_26.py build_injection_26.py | INJ_ACT=build,save,render \
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup \
    --python-expr "import sys;exec(sys.stdin.buffer.read().decode('utf-8'))"
环境变量：INJ_ACT（build / save / render / web），INJ_VIEWS（逗号分隔的视图名，空 = 全部），INJ_SAMPLES（默认 128）。
输出：效果图/26栋注塑车间/*.png、模型/26栋注塑车间.blend；web → 网页/26栋注塑车间/model/*.glb（再跑 export_injection_26_web.py）
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

ROOT = r"D:\稔田新办公楼"
OUT = os.path.join(ROOT, "效果图", "26栋注塑车间")
BLEND = os.path.join(ROOT, "模型", "26栋注塑车间.blend")
ACT = os.environ.get("INJ_ACT", "build,save,render").split(",")
VIEWS_SEL = [v for v in os.environ.get("INJ_VIEWS", "").split(",") if v]
SAMPLES = int(os.environ.get("INJ_SAMPLES", "128"))

LAY = fire()
L, D = LAY["L"], LAY["D"]           # 车间 42.4 × 26.6（消防图）；layout_26 顶部的 45 × 25.2 是草图尺寸，不能用来砌墙
BU0, BU1 = FU0 - 49.8, FU0 - 0.2                  # 整栋首层在 u 方向的外墙内皮（北墙、南墙）
WH = warehouse()
WH_OY = -34.0                       # 二楼仓库在场景里放到车间南边，单独出图
T_EXT = 0.24                        # 外墙厚
T_PART = 0.1                        # 隔墙厚
WALL_H = H


def P(u, v):
    """车间平面 (u, v) → 世界 (x, y)。"""
    return u, D - v


def PW(u, v):
    """仓库平面 → 世界。"""
    return u, WH_OY + WH_D - v


def srgb(c):
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c[:3]) + (1.0,)


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# =============================================================================== 网格
class MB:
    def __init__(self):
        self.v, self.f, self.fr = [], [], []

    def poly(self, pts, role):
        i = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(i, i + len(pts))))
        self.fr.append(role)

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
        """平面坐标的盒子。"""
        x0, y0 = pf(u0, v0)
        x1, y1 = pf(u1, v1)
        self.box(x0, y0, z0, x1, y1, z1, role, skip)

    def cyl(self, cx, cy, z0, z1, r, role, n=20, cap_role=None):
        vs = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z) for z in (z0, z1)
              for i in range(n)]
        i0 = len(self.v)
        self.v.extend(vs)
        for i in range(n):
            self.f.append((i0 + i, i0 + (i + 1) % n, i0 + n + (i + 1) % n, i0 + n + i))
            self.fr.append(role)
        self.f.append(tuple(i0 + i for i in range(n - 1, -1, -1)))
        self.fr.append(cap_role or role)
        self.f.append(tuple(i0 + n + i for i in range(n)))
        self.fr.append(cap_role or role)

    def cone(self, cx, cy, z0, z1, r0, r1, role, n=20):
        vs = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z) for z, r in
              ((z0, r0), (z1, r1)) for i in range(n)]
        i0 = len(self.v)
        self.v.extend(vs)
        for i in range(n):
            self.f.append((i0 + i, i0 + (i + 1) % n, i0 + n + (i + 1) % n, i0 + n + i))
            self.fr.append(role)
        self.f.append(tuple(i0 + i for i in range(n - 1, -1, -1)))
        self.fr.append(role)
        self.f.append(tuple(i0 + n + i for i in range(n)))
        self.fr.append(role)

    def build(self, name, coll):
        if not self.f:
            return None
        roles = sorted(set(self.fr))
        ridx = {r: i for i, r in enumerate(roles)}
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for poly, r in zip(me.polygons, self.fr):
            poly.material_index = ridx[r]
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(me)
        bm.free()
        for r in roles:
            me.materials.append(MATS[r])
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        self.v, self.f, self.fr = [], [], []
        return ob


# =============================================================================== 材质
MATS = {}
FONTS = {}


def mat(name, col, rough=0.5, metal=0.0, emit=None, emit_s=0.0, alpha=1.0, transmission=0.0):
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
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
        b.inputs["IOR"].default_value = 1.45
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
    m.diffuse_color = srgb(col)
    return m


BRAND = {"住友": "#2F5DA8", "日精": "#2E8B57", "震雄": "#0F8A96", "科腾": "#E07A1F"}


def build_materials():
    S = MATS
    S["floor"] = mat("地坪_环氧绿", (0.42, 0.6, 0.5), 0.32)
    S["floor_room"] = mat("地坪_房间", (0.78, 0.79, 0.77), 0.55)
    S["visit"] = mat("地坪_参观通道", (0.62, 0.78, 0.9), 0.4)
    S["aisle"] = mat("地坪_通道", (0.55, 0.68, 0.6), 0.32)
    S["mold_zone"] = mat("地坪_模具周转区", (0.78, 0.74, 0.9), 0.4)
    S["reserve"] = mat("地坪_增量预留", (0.97, 0.9, 0.62), 0.6)
    S["line_y"] = mat("地标线_黄", (0.98, 0.78, 0.1), 0.5)
    S["line_g"] = mat("地标线_绿", (0.35, 0.78, 0.2), 0.5)
    S["line_w"] = mat("地标线_白", (0.96, 0.96, 0.96), 0.5)
    S["line_k"] = mat("地标线_黑", (0.08, 0.08, 0.08), 0.5)
    S["line_r"] = mat("地标线_红", (0.86, 0.16, 0.16), 0.5)
    S["column"] = mat("柱子", (0.7, 0.71, 0.7), 0.85)
    S["stair"] = mat("楼梯", (0.66, 0.67, 0.66), 0.8)
    S["ground"] = mat("室外地面", (0.5, 0.5, 0.49), 0.9)
    S["wall"] = mat("外墙内侧", (0.92, 0.92, 0.9), 0.8)
    S["skirt"] = mat("踢脚", (0.45, 0.47, 0.48), 0.6)
    S["wall_top"] = mat("墙顶剖切", (0.25, 0.26, 0.28), 0.8)
    S["part"] = mat("隔墙_彩钢板", (0.95, 0.95, 0.96), 0.45)
    S["part_trim"] = mat("隔墙_铝收边", (0.55, 0.58, 0.62), 0.3, 0.7)
    S["glass"] = mat("玻璃", (0.75, 0.86, 0.9), 0.05, 0.0, alpha=0.25)
    S["roller"] = mat("卷帘", (0.6, 0.63, 0.66), 0.35, 0.6)
    S["ceiling"] = mat("顶棚", (0.86, 0.86, 0.85), 0.85)
    S["lamp"] = mat("灯管", (1, 1, 1), 0.3, emit=(1.0, 0.98, 0.95), emit_s=6.0)
    for k, h in BRAND.items():
        S["brand_" + k] = mat("机身_" + k, hexc(h), 0.35, 0.1)
    S["m_white"] = mat("机身_白", (0.9, 0.91, 0.9), 0.35)
    S["m_grey"] = mat("机身_浅灰", (0.72, 0.74, 0.75), 0.4)
    S["m_dark"] = mat("机身_深灰", (0.12, 0.13, 0.14), 0.5)
    S["m_steel"] = mat("不锈钢", (0.78, 0.79, 0.8), 0.25, 0.9)
    S["m_win"] = mat("防护窗", (0.15, 0.2, 0.25), 0.08, 0.3)
    S["m_screen"] = mat("操作屏", (0.1, 0.2, 0.3), 0.2, emit=(0.35, 0.6, 0.9), emit_s=1.5)
    S["ghost"] = mat("预留机位", (1.0, 1.0, 1.0), 0.5)
    S["rack_up"] = mat("货架立柱", (0.17, 0.3, 0.58), 0.4, 0.5)
    S["rack_beam"] = mat("货架横梁", (0.96, 0.52, 0.1), 0.4, 0.3)
    S["rack_deck"] = mat("货架层板", (0.75, 0.77, 0.78), 0.4, 0.6)
    S["mold"] = mat("模具", (0.45, 0.47, 0.5), 0.35, 0.8)
    S["tote"] = mat("周转箱", (0.13, 0.36, 0.78), 0.5)
    S["carton"] = mat("纸箱", (0.74, 0.58, 0.4), 0.8)
    S["pallet"] = mat("卡板", (0.62, 0.47, 0.3), 0.8)
    S["bag"] = mat("原料袋", (0.92, 0.92, 0.88), 0.8)
    S["desk"] = mat("台面", (0.9, 0.9, 0.88), 0.5)
    S["desk_leg"] = mat("桌脚", (0.35, 0.36, 0.38), 0.4, 0.6)
    S["chair"] = mat("椅子", (0.2, 0.22, 0.26), 0.6)
    S["cabinet"] = mat("柜体", (0.78, 0.79, 0.8), 0.4, 0.3)
    S["elec"] = mat("配电柜", (0.86, 0.86, 0.84), 0.4, 0.2)
    S["tv"] = mat("显示屏", (0.05, 0.05, 0.06), 0.15)
    S["txt"] = mat("文字_深", (0.08, 0.09, 0.1), 0.6)
    S["txt_red"] = mat("文字_红", (0.85, 0.15, 0.15), 0.6)
    S["txt_blue"] = mat("文字_蓝", (0.1, 0.3, 0.7), 0.6)


def font(key="cn"):
    paths = {"cn": r"C:\Windows\Fonts\simhei.ttf", "cnb": r"C:\Windows\Fonts\msyhbd.ttc"}
    if key not in FONTS:
        try:
            FONTS[key] = bpy.data.fonts.load(paths[key], check_existing=True)
        except Exception:
            FONTS[key] = None
    return FONTS[key]


def text(coll, body, size, x, y, z, rot_z=0.0, role="txt", fkey="cnb", extrude=0.004, align="CENTER"):
    cu = bpy.data.curves.new("字_" + body[:12], "FONT")
    cu.body = body
    f = font(fkey)
    if f:
        cu.font = f
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    ob = bpy.data.objects.new("字_" + body[:12], cu)
    cu.materials.append(MATS[role])
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, rot_z)
    ob.visible_shadow = False                            # 浮空标签不在地上投出重影
    coll.objects.link(ob)
    return ob


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


# =============================================================================== 车间
def wall_openings(wall):
    """外墙开口 → 沿墙坐标（W、E 墙沿 u，N、S 墙沿 v）的 (起, 止, 顶高, 类型)。"""
    out = []
    for d in LAY["doors"]:
        if d["wall"] != wall:
            continue
        a, b = (FU0 - d["s1"], FU0 - d["s0"]) if wall in ("W", "E") else (FV0 - d["s1"], FV0 - d["s0"])
        out.append((a, b, min(d["h"], WALL_H), d["kind"]))
    return sorted(out)


def shell(C):
    mb = MB()
    # 地坪（整栋首层）
    mb.pbox(BU0 - T_EXT, -T_EXT, BU1 + T_EXT, D + T_EXT, -0.2, 0.0, "floor")
    # 外墙：西墙在 v = D 一侧、东墙 v = 0、北墙 u = BU0、南墙 u = BU1；按消防图开出口和 AGV 门洞
    walls = {"W": ("u", D, D + T_EXT, BU0 - T_EXT, BU1 + T_EXT), "E": ("u", -T_EXT, 0.0, BU0 - T_EXT, BU1 + T_EXT),
             "N": ("v", BU0 - T_EXT, BU0, 0.0, D), "S": ("v", BU1, BU1 + T_EXT, 0.0, D)}
    for wall, (along, c0, c1, a0, a1) in walls.items():
        def piece(s0, s1, z0, z1, role="wall"):
            if along == "u":
                mb.pbox(s0, c0, s1, c1, z0, z1, role)
            else:
                mb.pbox(c0, s0, c1, s1, z0, z1, role)
        s = a0
        for s0, s1, top, kind in wall_openings(wall) + [(a1, a1, 0.0, None)]:
            piece(s, s0, 0.0, WALL_H)
            if kind:
                piece(s0, s1, top, WALL_H)
                if kind in ("roller", "dock"):                     # 卷帘收在门洞上方（开启状态）
                    if along == "u":
                        sgn = -1 if wall == "W" else 1
                        mb.pbox(s0 - 0.1, (D if wall == "W" else 0.0) + sgn * 0.45, s1 + 0.1, D if wall == "W" else 0.0, top - 0.45, top, "roller")
                    else:
                        sgn = 1 if wall == "N" else -1
                        mb.pbox(BU0 if wall == "N" else BU1, s0 - 0.1, (BU0 if wall == "N" else BU1) + sgn * 0.45, s1 + 0.1, top - 0.45, top, "roller")
            s = s1
        # 墙顶剖切面：深色，俯视时看得出墙厚
        if along == "u":
            mb.pbox(a0, c0, a1, c1, WALL_H, WALL_H + 0.01, "wall_top")
        else:
            mb.pbox(c0, a0, c1, a1, WALL_H, WALL_H + 0.01, "wall_top")
    mb.build("车间_外墙地坪", C)
    columns(C)
    # 室外地面
    mb.box(-60, -80, -0.25, 110, 70, -0.21, "ground")
    mb.build("室外地面", C)


def columns(C):
    """消防图柱网：离西墙 9 m、18 m 两条线上的内柱（0.5 m 方柱），两侧外墙上的壁柱；南北附房那两排柱子在附房墙里。"""
    mb = MB()
    ys = [3.6, 10.7333, 17.8667, 25.0, 32.1333, 39.2667, 46.4]
    for ly in ys:
        u = FU0 - ly
        for lx in (9.0, 18.0):
            v = FV0 - lx
            mb.pbox(u - 0.25, v - 0.25, u + 0.25, v + 0.25, 0.0, WALL_H, "column")
        mb.pbox(u - 0.25, 0.0, u + 0.25, 0.33, 0.0, WALL_H, "column")          # 东墙壁柱
        mb.pbox(u - 0.25, D - 0.33, u + 0.25, D, 0.0, WALL_H, "column")        # 西墙壁柱
    mb.build("柱子", C)


def ceiling(C):
    mb = MB()
    mb.pbox(BU0 - T_EXT, -T_EXT, BU1 + T_EXT, D + T_EXT, WALL_H, WALL_H + 0.25, "ceiling")
    mb.build("顶棚", C)
    for i in range(8):
        u = 2.8 + i * 5.6
        for j in range(5):
            v = 2.5 + j * 5.05
            mb.pbox(u - 0.6, v - 0.08, u + 0.6, v + 0.08, WALL_H - 0.06, WALL_H, "lamp")
            ld = bpy.data.lights.new("面光", "AREA")
            ld.shape = "RECTANGLE"
            ld.size, ld.size_y = 1.2, 0.3
            ld.energy = 60
            lo = bpy.data.objects.new("面光", ld)
            lo.location = (*P(u, v), WALL_H - 0.08)
            C.objects.link(lo)
    mb.build("灯管", C)


def floor_marks(C):
    mb = MB()
    z = 0.002
    role_of = {"visit": "visit", "aisle": "aisle", "reserve": "reserve", "mold": "mold_zone", "exit": "visit", "corridor": "visit"}
    for zd in LAY["zones"]:
        u0, v0, u1, v1 = zd["rect"]
        mb.pbox(u0, v0, u1, v1, 0.0, z, role_of[zd["kind"]])
    for r in LAY["rooms"]:
        u0, v0, u1, v1 = r["rect"]
        mb.pbox(u0, v0, u1, v1, 0.0, z + 0.001, "floor_room")
    # 参观通道两侧绿色虚线（同原图）
    for zd in LAY["zones"]:
        u0, v0, u1, v1 = zd["rect"]
        if zd["kind"] == "visit":
            for vv in (v0, v1 - 0.1):
                s = u0 + 0.2
                while s < u1:
                    mb.pbox(s, vv, min(s + 0.8, u1), vv + 0.1, 0.0, 0.006, "line_g")
                    s += 1.2
        elif zd["kind"] == "reserve":                       # 黄黑警示边 + 白色虚线预留机位
            for a, b, c, d in ((u0, v0, u1, v0 + 0.12), (u0, v1 - 0.12, u1, v1), (u0, v0, u0 + 0.12, v1),
                               (u1 - 0.12, v0, u1, v1)):
                n = max(1, int(max(c - a, d - b) / 0.4))
                for k in range(n):
                    if c - a > d - b:
                        mb.pbox(a + k * (c - a) / n, b, a + (k + 1) * (c - a) / n, d, 0.0, 0.006,
                                "line_y" if k % 2 == 0 else "line_k")
                    else:
                        mb.pbox(a, b + k * (d - b) / n, c, b + (k + 1) * (d - b) / n, 0.0, 0.006,
                                "line_y" if k % 2 == 0 else "line_k")
            for su0, sv0, su1, sv1 in zd.get("slots", []):
                for a, b, c, d in ((su0, sv0, su1, sv0 + 0.06), (su0, sv1 - 0.06, su1, sv1), (su0, sv0, su0 + 0.06, sv1),
                                   (su1 - 0.06, sv0, su1, sv1)):
                    if c - a > d - b:
                        s = a
                        while s < c:
                            mb.pbox(s, b, min(s + 0.3, c), d, 0.0, 0.007, "line_w")
                            s += 0.5
                    else:
                        s = b
                        while s < d:
                            mb.pbox(a, s, c, min(s + 0.3, d), 0.0, 0.007, "line_w")
                            s += 0.5
    # 出口净空：红色边框 + 斜线
    for zd in LAY["zones"]:
        if zd["kind"] == "exit":
            u0, v0, u1, v1 = zd["rect"]
            for a, b, c, d in ((u0, v0, u1, v0 + 0.12), (u0, v1 - 0.12, u1, v1), (u0, v0, u0 + 0.12, v1), (u1 - 0.12, v0, u1, v1)):
                mb.pbox(a, b, c, d, 0.0, 0.007, "line_r")
            k = u0 + 0.6
            while k < u1 - 0.3:
                mb.pbox(k, v0 + 0.3, k + 0.1, v1 - 0.3, 0.0, 0.006, "line_r")
                k += 0.6
    # 通道边黄线
    for zd in LAY["zones"]:
        if zd["kind"] in ("aisle",) and zd["name"]:
            u0, v0, u1, v1 = zd["rect"]
            if u1 - u0 > v1 - v0:
                for vv in (v0, v1 - 0.08):
                    mb.pbox(u0, vv, u1, vv + 0.08, 0.0, 0.006, "line_y")
            else:
                for uu in (u0, u1 - 0.08):
                    mb.pbox(uu, v0, uu + 0.08, v1, 0.0, 0.006, "line_y")
    # 机台黄色定位框
    for m in LAY["machines"]:
        u0, v0, u1, v1 = m["rect"]
        e = 0.35
        for a, b, c, d in ((u0 - e, v0 - e, u1 + e, v0 - e + 0.06), (u0 - e, v1 + e - 0.06, u1 + e, v1 + e),
                           (u0 - e, v0 - e, u0 - e + 0.06, v1 + e), (u1 + e - 0.06, v0 - e, u1 + e, v1 + e)):
            mb.pbox(max(a, 0), max(b, 0), min(c, L), min(d, D), 0.0, 0.006, "line_y")
    mb.build("地面分区标线", C)


GLASS_SIDES = {"meeting": ("top", "left"), "qc": ("top",), "office": ("left",)}   # 朝通道的一面做玻璃带


def wall_segments():
    """房间隔墙去重：同一条线上的墙段合并，扣掉门洞；外墙线上的边不做。"""
    lines = {}
    doors = {}
    glass = {}
    full = {}
    for r in LAY["rooms"]:
        u0, v0, u1, v1 = r["rect"]
        edges = {"top": ("h", v0, u0, u1), "bottom": ("h", v1, u0, u1), "left": ("v", u0, v0, v1),
                 "right": ("v", u1, v0, v1)}
        for side, (o, c, a, b) in edges.items():
            if (o == "h" and (abs(c) < 1e-6 or abs(c - D) < 1e-6)) or (o == "v" and (abs(c - BU0) < 1e-6 or abs(c - BU1) < 1e-6)):
                continue
            key = (o, round(c, 3))
            lines.setdefault(key, []).append((a, b))
            if r["kind"] in ("core", "existing"):                   # 现有附房的墙做到顶
                full.setdefault(key, []).append((a, b))
            if side in GLASS_SIDES.get(r["kind"], ()):
                glass.setdefault(key, []).append((a + 0.6, b - 0.6))
        for side, s0, s1 in r["doors"]:
            o, c, a, b = edges[side]
            doors.setdefault((o, round(c, 3)), []).append((s0, s1))
    out = []
    for key, iv in lines.items():
        iv.sort()
        merged = [list(iv[0])]
        for a, b in iv[1:]:
            if a <= merged[-1][1] + 1e-6:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        out.append((key, merged, sorted(doors.get(key, [])), glass.get(key, []), full.get(key, [])))
    return out


def partitions(C):
    mb = MB()
    t = T_PART / 2
    hp = PART_H
    hd = 2.3

    def piece(o, c, a, b, z0, z1, role):
        if b - a < 1e-4:
            return
        if o == "h":
            mb.pbox(a, c - t, b, c + t, z0, z1, role)
        else:
            mb.pbox(c - t, a, c + t, b, z0, z1, role)

    for (o, c), merged, drs, gls, fulls in wall_segments():
        for a, b in merged:
            hp = WALL_H if any(f0 <= a + 1e-6 and b <= f1 + 1e-6 for f0, f1 in fulls) else PART_H
            cuts = [(max(a, s0), min(b, s1)) for s0, s1 in drs if s1 > a and s0 < b]
            s = a
            for s0, s1 in cuts + [(b, b)]:
                # 实墙段：如有玻璃带，下 1.0 m 实墙 + 玻璃 + 上部实墙
                segs = [(s, s0)]
                for g0, g1 in gls:
                    nxt = []
                    for x0, x1 in segs:
                        if g1 <= x0 or g0 >= x1:
                            nxt.append((x0, x1))
                            continue
                        if g0 > x0:
                            nxt.append((x0, g0))
                        piece(o, c, max(g0, x0), min(g1, x1), 0, 1.0, "part")
                        piece(o, c, max(g0, x0), min(g1, x1), 1.0, 2.3, "glass")
                        piece(o, c, max(g0, x0), min(g1, x1), 2.3, hp, "part")
                        if g1 < x1:
                            nxt.append((g1, x1))
                    segs = nxt
                for x0, x1 in segs:
                    piece(o, c, x0, x1, 0, hp, "part")
                if s1 > s0:
                    piece(o, c, s0, s1, hd, hp, "part")          # 门头
                s = s1
            # 顶部铝收边
            if o == "h":
                mb.pbox(a, c - t - 0.01, b, c + t + 0.01, hp, hp + 0.04, "part_trim")
            else:
                mb.pbox(c - t - 0.01, a, c + t + 0.01, b, hp, hp + 0.04, "part_trim")
    mb.build("隔墙", C)


# ------------------------------------------------------------------ 注塑机（示意外形）
def machine(mb, m):
    u0, v0, u1, v1 = m["rect"]
    w, l = u1 - u0, v1 - v0
    brand = "brand_" + m["brand"]
    # 合模端朝通道：上排朝下（v 大），第三排、下排朝上（v 小）
    clamp_hi = m["row"] == "上排"
    uc = (u0 + u1) / 2

    def seg(a, b):                                       # 沿长度方向的比例段 → (va, vb)，0 = 合模端
        if clamp_hi:
            return v1 - b * l, v1 - a * l
        return v0 + a * l, v0 + b * l

    big = min(1.0, max(0.0, (w - 1.2) / 0.5))           # 0 = 90–120T，1 = 350–450T / 科腾宽机
    hb = 0.85 + 0.1 * big
    hg = min(2.45, hb + 0.95 + 0.5 * big)
    bw = min(w, 1.0 + 0.5 * big) / 2 if m["brand"] != "科腾" else w * 0.36
    # 机座
    va, vb = seg(0.0, 1.0)
    mb.pbox(uc - bw, va, uc + bw, vb, 0.0, 0.12, "m_dark")
    mb.pbox(uc - bw, va, uc + bw, vb, 0.12, hb, brand)
    # 合模部防护罩
    gw = min(w / 2, bw + 0.12)
    va, vb = seg(0.0, 0.46)
    mb.pbox(uc - gw, va, uc + gw, vb, hb, hg, "m_white")
    wa, wb = seg(0.06, 0.4)
    for side in (-1, 1):
        x = uc + side * gw
        mb.pbox(min(x, x + side * 0.01), wa, max(x, x + side * 0.01), wb, hb + 0.25, hg - 0.15, "m_win")
    # 射台 + 料筒罩
    va, vb = seg(0.48, 0.97)
    iw = bw * 0.55
    mb.pbox(uc - iw, va, uc + iw, vb, hb, hb + 0.55 + 0.15 * big, "m_grey")
    # 料斗干燥机
    hv = sum(seg(0.6, 0.7)) / 2
    x, y = P(uc, hv)
    r = 0.2 + 0.08 * big
    z0 = hb + 0.55 + 0.15 * big
    mb.cyl(x, y, z0, z0 + 0.45 + 0.2 * big, r, "m_steel")
    mb.cone(x, y, z0 + 0.45 + 0.2 * big, z0 + 0.6 + 0.2 * big, r, r * 0.45, "m_steel")
    # 操作屏（操作侧 u 小的一边）
    pa, pb = seg(0.44, 0.52)
    mb.pbox(uc - gw - 0.12, pa, uc - gw, pb, hb + 0.35, hb + 1.0, "m_dark")
    mb.pbox(uc - gw - 0.125, pa + 0.05, uc - gw - 0.12, pb - 0.05, hb + 0.45, hb + 0.9, "m_screen")
    # 机旁周转箱（操作侧）
    ta, tb = seg(0.05, 0.14)
    for k in range(2):
        mb.pbox(uc - gw - 0.75, ta, uc - gw - 0.3, tb, k * 0.3, k * 0.3 + 0.28, "tote")
    return hg


def machines(C, Ct):
    mb = MB()
    for m in LAY["machines"]:
        hg = machine(mb, m)
        u0, v0, u1, v1 = m["rect"]
        clamp_hi = m["row"] == "上排"
        uc = (u0 + u1) / 2
        vc = v1 - 0.23 * (v1 - v0) if clamp_hi else v0 + 0.23 * (v1 - v0)
        x, y = P(uc, vc)
        size = 0.4 if m["brand"] != "科腾" else 0.46
        text(Ct, m["label"], size, x, y, hg + 0.01, rot_z=math.pi / 2, role="txt_red" if m["moved"] else "txt")
    mb.build("注塑机", C)


# ------------------------------------------------------------------ 房间内陈设
def rack(mb, u0, v0, u1, v1, h, levels, pf=P, load=None):
    """货架：沿长边方向（自动判断）立柱 + 横梁 + 层板。load(mb, u0,v0,u1,v1,z) 放货。"""
    along_u = (u1 - u0) >= (v1 - v0)
    n_bay = max(1, int(round(((u1 - u0) if along_u else (v1 - v0)) / 2.0)))
    for k in range(n_bay + 1):
        if along_u:
            s = u0 + (u1 - u0) * k / n_bay
            for vv in (v0, v1 - 0.06):
                mb.pbox(min(s, u1 - 0.06), vv, min(s, u1 - 0.06) + 0.06, vv + 0.06, 0, h, "rack_up", pf)
        else:
            s = v0 + (v1 - v0) * k / n_bay
            for uu in (u0, u1 - 0.06):
                mb.pbox(uu, min(s, v1 - 0.06), uu + 0.06, min(s, v1 - 0.06) + 0.06, 0, h, "rack_up", pf)
    for j in range(levels):
        z = 0.12 + j * (h - 0.25) / max(1, levels - 1) if levels > 1 else 0.12
        mb.pbox(u0, v0, u1, v1, z, z + 0.03, "rack_deck", pf)
        if along_u:
            for vv in (v0, v1 - 0.05):
                mb.pbox(u0, vv, u1, vv + 0.05, z - 0.06, z + 0.03, "rack_beam", pf)
        else:
            for uu in (u0, u1 - 0.05):
                mb.pbox(uu, v0, uu + 0.05, v1, z - 0.06, z + 0.03, "rack_beam", pf)
        if load and j < levels - 1:
            for b in range(n_bay):
                if along_u:
                    a0, a1 = u0 + (u1 - u0) * b / n_bay, u0 + (u1 - u0) * (b + 1) / n_bay
                    load(mb, a0 + 0.1, v0 + 0.08, a1 - 0.1, v1 - 0.08, z + 0.03, j, b, pf)
                else:
                    a0, a1 = v0 + (v1 - v0) * b / n_bay, v0 + (v1 - v0) * (b + 1) / n_bay
                    load(mb, u0 + 0.08, a0 + 0.1, u1 - 0.08, a1 - 0.1, z + 0.03, j, b, pf)


def load_molds(mb, u0, v0, u1, v1, z, j, b, pf):
    n = 3
    for k in range(n):
        if (j + b + k) % 4 == 3:
            continue
        a = u0 + (u1 - u0) * k / n if (u1 - u0) > (v1 - v0) else u0
        bb = v0 if (u1 - u0) > (v1 - v0) else v0 + (v1 - v0) * k / n
        da = (u1 - u0) / n if (u1 - u0) > (v1 - v0) else (u1 - u0)
        db = (v1 - v0) if (u1 - u0) > (v1 - v0) else (v1 - v0) / n
        mb.pbox(a + 0.05, bb + 0.05, a + da - 0.05, bb + db - 0.05, z, z + 0.32 + 0.08 * ((k + j) % 2), "mold", pf)


def load_totes(mb, u0, v0, u1, v1, z, j, b, pf):
    along_u = (u1 - u0) > (v1 - v0)
    n = max(1, int(((u1 - u0) if along_u else (v1 - v0)) / 0.45))
    for k in range(n):
        if (j * 3 + b + k) % 7 == 5:
            continue
        if along_u:
            a = u0 + (u1 - u0) * k / n
            mb.pbox(a + 0.02, v0, a + (u1 - u0) / n - 0.02, v1, z, z + 0.26, "tote" if (j + k) % 3 else "carton", pf)
        else:
            a = v0 + (v1 - v0) * k / n
            mb.pbox(u0, a + 0.02, u1, a + (v1 - v0) / n - 0.02, z, z + 0.26, "tote" if (j + k) % 3 else "carton", pf)


def desk(mb, u0, v0, u1, v1, h=0.75):
    mb.pbox(u0, v0, u1, v1, h - 0.03, h, "desk")
    for uu in (u0 + 0.03, u1 - 0.07):
        for vv in (v0 + 0.03, v1 - 0.07):
            mb.pbox(uu, vv, uu + 0.04, vv + 0.04, 0, h - 0.03, "desk_leg")


def chair(mb, u, v):
    mb.pbox(u - 0.24, v - 0.24, u + 0.24, v + 0.24, 0.42, 0.48, "chair")
    mb.pbox(u - 0.03, v - 0.03, u + 0.03, v + 0.03, 0.0, 0.42, "desk_leg")


def furnish(C):
    mb = MB()
    rooms = {}
    for r in LAY["rooms"]:
        rooms.setdefault(r["name"], []).append(r)
    # 模仓：靠上墙一排、中间背靠背两排模具架
    u0, v0, u1, v1 = rooms["模仓"][0]["rect"]
    rack(mb, u0 + 0.3, v0 + 0.3, u1 - 0.3, v0 + 1.2, 2.2, 4, load=load_molds)
    rack(mb, u0 + 0.3, v0 + 3.2, u1 - 0.3, v0 + 4.1, 2.2, 4, load=load_molds)
    rack(mb, u0 + 0.3, v0 + 4.1, u1 - 0.3, v0 + 5.0, 2.2, 4, load=load_molds)
    rack(mb, u0 + 0.2, v0 + 5.9, u0 + 1.1, v1 - 0.3, 2.2, 4, load=load_molds)
    rack(mb, u1 - 1.1, v0 + 5.9, u1 - 0.2, v1 - 0.3, 2.2, 4, load=load_molds)
    # 修模间：钳工台、铣床、钻床、工具柜、模具车
    u0, v0, u1, v1 = rooms["修模间"][0]["rect"]
    desk(mb, u0 + 0.4, v0 + 0.3, u0 + 2.4, v0 + 1.1, 0.85)
    desk(mb, u0 + 2.8, v0 + 0.3, u0 + 4.8, v0 + 1.1, 0.85)
    mb.pbox(u1 - 1.8, v0 + 0.4, u1 - 0.4, v0 + 1.6, 0, 1.9, "m_grey")          # 铣床
    mb.pbox(u1 - 1.5, v0 + 0.7, u1 - 0.7, v0 + 1.3, 1.9, 2.2, "m_dark")
    mb.pbox(u1 - 1.2, v0 + 2.6, u1 - 0.5, v0 + 3.2, 0, 1.6, "m_grey")          # 钻床
    for k in range(3):
        mb.pbox(u1 - 0.6, v0 + 4.0 + k * 1.1, u1 - 0.1, v0 + 5.0 + k * 1.1, 0, 1.8, "cabinet")
    desk(mb, u0 + 2.2, v0 + 3.4, u0 + 4.2, v0 + 4.6, 0.8)
    mb.pbox(u0 + 2.6, v0 + 3.6, u0 + 3.8, v0 + 4.4, 0.8, 1.35, "mold")
    # 会议室：会议桌 + 椅子 + 显示屏
    u0, v0, u1, v1 = rooms["会议室/注塑办公室"][0]["rect"]
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    desk(mb, cu - 2.0, cv - 0.7, cu + 2.0, cv + 0.7)
    for k in range(5):
        uu = cu - 1.6 + k * 0.8
        chair(mb, uu, cv - 1.05)
        chair(mb, uu, cv + 1.05)
    mb.pbox(u0 + 0.05, cv - 0.9, u0 + 0.1, cv + 0.9, 1.0, 2.05, "tv")
    # 品质室：检测台 + 仪器
    u0, v0, u1, v1 = rooms["品质室"][0]["rect"]
    desk(mb, u0 + 0.3, v1 - 0.9, u1 - 1.5, v1 - 0.2, 0.8)
    for k in range(5):
        mb.pbox(u0 + 0.6 + k * 1.0, v1 - 0.75, u0 + 1.0 + k * 1.0, v1 - 0.4, 0.8, 1.1 + 0.1 * (k % 2), "m_grey")
    mb.pbox(u0 + 0.5, v0 + 0.5, u0 + 1.7, v0 + 1.5, 0, 1.6, "m_white")       # 影像测量仪
    mb.pbox(u0 + 0.9, v0 + 0.8, u0 + 1.3, v0 + 1.2, 1.6, 2.0, "m_dark")
    # 样品室：三面样品架
    u0, v0, u1, v1 = rooms["样品室"][0]["rect"]
    rack(mb, u0 + 0.2, v0 + 0.2, u1 - 0.2, v0 + 0.7, 2.0, 5, load=load_totes)
    rack(mb, u0 + 0.2, v0 + 1.3, u0 + 0.7, v1 - 0.2, 2.0, 5, load=load_totes)
    rack(mb, u0 + 1.3, v1 - 0.7, u1 - 1.6, v1 - 0.2, 2.0, 5, load=load_totes)
    # 办公室（现有品检室）：三张办公桌
    u0, v0, u1, v1 = rooms["办公室（现有品检室）"][0]["rect"]
    for k in range(3):
        desk(mb, u1 - 0.8, v0 + 0.6 + k * 1.6, u1 - 0.1, v0 + 2.0 + k * 1.6)
        mb.pbox(u1 - 0.3, v0 + 1.1 + k * 1.6, u1 - 0.25, v0 + 1.6 + k * 1.6, 0.8, 1.2, "tv")
        chair(mb, u1 - 1.15, v0 + 1.3 + k * 1.6)
    mb.pbox(u0 + 0.15, v0 + 0.6, u0 + 0.6, v0 + 1.6, 0, 1.9, "cabinet")
    # 电房（现有）：配电柜
    u0, v0, u1, v1 = rooms["电房（现有）"][0]["rect"]
    for k in range(9):
        mb.pbox(u1 - 0.7, v0 + 0.3 + k * 0.9, u1 - 0.1, v0 + 1.1 + k * 0.9, 0, 2.2, "elec")
    # 现有楼梯：双跑示意（两跑沿 v，各 12 步，从门口一端往西墙上），北端货梯井
    sv0, sv1 = FV0 - 6.9, D - 0.4                                                   # 门（lx 7.2–8.3）以西起步，西墙前是休息平台
    st = (sv1 - sv0) / 12
    for nm in ("楼梯（现有）", "楼梯 / 货梯（现有）"):
        u0, v0, u1, v1 = rooms[nm][0]["rect"]
        um = (u0 + u1) / 2
        for k in range(12):
            mb.pbox(u0 + 0.15, sv0 + k * st, um - 0.08, sv0 + (k + 1) * st, 0, 0.18 * (k + 1), "stair")
            mb.pbox(um + 0.08, sv1 - (k + 1) * st, u1 - 0.15, sv1 - k * st, 0, 2.2 + 0.18 * (k + 1), "stair")
        mb.pbox(u0 + 0.15, sv1, u1 - 0.15, D - 0.05, 2.06, 2.2, "stair")             # 休息平台
    u0, v0, u1, v1 = rooms["楼梯 / 货梯（现有）"][0]["rect"]
    lv0, lv1 = FV0 - 13.6, FV0 - 9.6                                                # 货梯井 lx 9.6–13.6
    mb.pbox(u0 + 0.3, lv0 + 0.3, u1 - 0.4, lv1 - 0.3, 0, 0.05, "m_dark")
    mb.pbox(u1 - 0.12, FV0 - 12.8, u1 - 0.06, FV0 - 10.4, 0, 2.6, "m_steel")       # 电梯门
    # 临时周转仓：靠墙两排货架 + 卡板货
    u0, v0, u1, v1 = rooms["临时周转仓"][0]["rect"]
    rack(mb, u0 + 0.2, v1 - 1.0, u1 - 0.2, v1 - 0.2, 2.4, 5, load=load_totes)
    rack(mb, u0 + 0.2, v0 + 0.6, u0 + 1.0, v1 - 1.6, 2.4, 5, load=load_totes)
    for i in range(5):
        for j in range(2):
            pu, pv = u0 + 1.8 + i * 1.5, v0 + 0.6 + j * 1.4
            if pu + 1.2 > u1 - 4.5 and j == 0:
                continue                                  # 门口留空
            mb.pbox(pu, pv, pu + 1.2, pv + 1.0, 0, 0.14, "pallet")
            hh = 0.6 + 0.3 * ((i + j) % 3)
            mb.pbox(pu + 0.05, pv + 0.05, pu + 1.15, pv + 0.95, 0.14, 0.14 + hh, "carton")
    # 模具周转区：模具车
    for zd in LAY["zones"]:
        if zd["kind"] == "mold":
            u0, v0, u1, v1 = zd["rect"]
            for uu in (u0 + 3.0, u0 + 10.2):
                desk(mb, uu, v0 + 0.5, uu + 1.2, v0 + 1.3, 0.7)
                mb.pbox(uu + 0.2, v0 + 0.6, uu + 1.0, v0 + 1.2, 0.7, 1.1, "mold")
    mb.build("房间陈设", C)


def labels(Ct):
    z = 0.012
    zr = PART_H + 0.06                                   # 房间名浮在隔墙顶高度，鸟瞰看得到、人视看不到
    for r in LAY["rooms"]:
        u0, v0, u1, v1 = r["rect"]
        x, y = P((u0 + u1) / 2, (v0 + v1) / 2)
        z_ = WALL_H + 0.06 if r["kind"] in ("core", "existing") else zr
        if (u1 - u0) < 3:
            text(Ct, r["name"], 0.42, x, y, z_, rot_z=math.pi / 2)
        else:
            sz = min(0.62, 0.95 * (u1 - u0) / max(1, len(r["name"])))
            text(Ct, r["name"], sz, x, y + 0.35, z_)
            if r["note"] and (v1 - v0) > 2.5:
                text(Ct, r["note"], min(0.36, 0.95 * (u1 - u0) / max(1, len(r["note"]))), x, y - 0.35, z_, role="txt_blue")
    for zd in LAY["zones"]:
        if not zd["name"]:
            continue
        u0, v0, u1, v1 = zd["rect"]
        if zd["kind"] == "visit":
            for uc in (6.0, 21.0, 36.0):
                x, y = P(uc, (v0 + v1) / 2)
                text(Ct, "参观通道 1.5m", 0.55, x, y, z)
        elif zd["kind"] == "reserve":
            x, y = P((u0 + u1) / 2, v0 + 0.8)
            text(Ct, zd["name"], 0.62, x, y, z)
        elif zd["kind"] == "mold":
            x, y = P(7.2, (v0 + v1) / 2)
            text(Ct, zd["name"], 0.45, x, y, z)
        elif zd["kind"] == "aisle":
            if u1 - u0 > v1 - v0:
                x, y = P((u0 + u1) / 2 + 3, (v0 + v1) / 2)
                text(Ct, zd["name"], 0.5, x, y, z)
            else:
                x, y = P((u0 + u1) / 2, 21.0)
                text(Ct, zd["name"], 0.5, x, y, z, rot_z=math.pi / 2)
        elif zd["kind"] == "exit":
            x, y = P((u0 + u1) / 2, (v0 + v1) / 2)
            text(Ct, zd["name"], 0.42, x, y, z, role="txt_red")
        elif zd["kind"] == "corridor":
            x, y = P((u0 + u1) / 2, (v0 + v1) / 2)
            text(Ct, zd["name"], 0.5, x, y, z, rot_z=math.pi / 2)
    # 外墙出口：墙外标名称（西墙在 y < 0 一侧，北墙在 x < BU0 一侧）
    for d in LAY["doors"]:
        if d["wall"] in ("W", "E"):
            u = FU0 - (d["s0"] + d["s1"]) / 2
            x, y = P(u, D + 1.4 if d["wall"] == "W" else -1.4)
            text(Ct, d["name"], 0.6, x, y, z - 0.2, role="txt_red")
        else:
            v = FV0 - (d["s0"] + d["s1"]) / 2
            x, y = P(BU0 - 1.4 if d["wall"] == "N" else BU1 + 1.4, v)
            text(Ct, d["name"], 0.6, x, y, z - 0.2, rot_z=math.pi / 2, role="txt_red")


# =============================================================================== 二楼仓库
def warehouse_model(C, Ct):
    mb = MB()
    pf = PW
    mb.pbox(-T_EXT, -T_EXT, WH_L + T_EXT, WH_D + T_EXT, -0.2, 0.0, "floor_room", pf)
    hh = 3.2
    mb.pbox(-T_EXT, -T_EXT, WH_L + T_EXT, 0.0, 0.0, hh, "wall", pf)
    mb.pbox(-T_EXT, 0.0, 0.0, WH_D, 0.0, hh, "wall", pf)
    mb.pbox(WH_L, 0.0, WH_L + T_EXT, WH_RACK_LEN, 0.0, hh, "wall", pf)   # 右端对着横通道和放置区留口：通往预留位置
    e0, e1 = WH["evac"]                                                    # 近侧墙剖低，便于看进去；疏散通道口留门洞
    mb.pbox(-T_EXT, WH_D, e0, WH_D + T_EXT, 0.0, 1.0, "wall", pf)
    mb.pbox(e1, WH_D, WH_L + T_EXT, WH_D + T_EXT, 0.0, 1.0, "wall", pf)
    mb.build("仓库_墙地", C)
    for g in WH["gaps"]:
        u0, v0, u1, v1 = g["rect"]
        mb.pbox(u0, v0, u1, v1, 0.0, 0.002, "visit" if g["evac"] else "aisle", pf)
    mb.pbox(0, WH_RACK_LEN, e0, WH_D, 0.0, 0.002, "aisle", pf)
    mb.pbox(e0, WH_RACK_LEN, e1, WH_D, 0.0, 0.002, "visit", pf)          # 疏散通道接着画到近侧墙
    mb.pbox(e1, WH_RACK_LEN, WH_L, WH_D, 0.0, 0.002, "aisle", pf)
    for z in WH["zones"]:
        u0, v0, u1, v1 = z["rect"]
        for a, b, c, d in ((u0, v0, u1, v0 + 0.07), (u0, v1 - 0.07, u1, v1), (u0, v0, u0 + 0.07, v1),
                           (u1 - 0.07, v0, u1, v1)):
            mb.pbox(a, b, c, d, 0.0, 0.005, "line_g", pf)
        # 放置区示意货物：卡板 + 纸箱 / 原料袋
        n = max(1, int((u1 - u0) / 1.4))
        for k in range(n):
            pu = u0 + 0.15 + k * (u1 - u0) / n
            pw_ = min(1.2, (u1 - u0) / n - 0.25)
            if pw_ < 0.5:
                continue
            mb.pbox(pu, v0 + 0.15, pu + pw_, v1 - 0.2, 0, 0.14, "pallet", pf)
            mb.pbox(pu + 0.04, v0 + 0.2, pu + pw_ - 0.04, v1 - 0.25, 0.14, 0.14 + 0.5 + 0.3 * (k % 2),
                    "bag" if z["name"] == "原料区域" else "carton", pf)
    mb.build("仓库_地面", C)
    for (u0, v0, u1, v1) in WH["racks"]:
        rack(mb, u0 + 0.03, v0 + 0.15, u1 - 0.03, v1, WH_RACK_H, WH_LEVELS, pf=pf, load=load_totes)
    mb.build("仓库_货架", C)
    z = 0.012
    for g in WH["gaps"]:
        u0, v0, u1, v1 = g["rect"]
        x, y = PW((u0 + u1) / 2, 3.2)
        text(Ct, ("疏散通道 " if g["evac"] else "") + "%gm" % g["w"], 0.3, x, y, z, rot_z=math.pi / 2,
             role="txt_red" if g["evac"] else "txt")
    for zd in WH["zones"]:
        u0, v0, u1, v1 = zd["rect"]
        x, y = PW((u0 + u1) / 2, v1 - 0.15)
        nm = zd["name"].replace("产品放置区", "").replace("放置区", "") if (u1 - u0) < 4 else zd["name"]
        text(Ct, nm, 0.28 if (u1 - u0) < 4 else 0.4, x, y, 1.0, role="txt")
    x, y = PW(WH_L / 2, WH_D + 1.4)
    text(Ct, "注塑仓库（二楼）37.5m × 8m = 300㎡", 0.9, x, y, -0.2)


# =============================================================================== 场景 / 渲染
def build_env():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("天空")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = srgb((0.78, 0.84, 0.92))
    bg.inputs["Strength"].default_value = 0.7
    C = bpy.data.collections.get("相机灯光") or coll("相机灯光")
    sun = bpy.data.lights.new("太阳", "SUN")
    sun.energy = 3.2
    sun.angle = math.radians(2.0)
    so = bpy.data.objects.new("太阳", sun)
    d = Vector((-0.35, -0.55, 0.76)).normalized()
    so.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    C.objects.link(so)


def setup_render():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
        sc.cycles.device = "GPU"
    except Exception as e:
        print("GPU setup failed", e)
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPTIX"
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


CX, CY = (BU0 + BU1) / 2, D / 2
VIEWS = {
    # 名称: (相机位置, 目标点, 焦距mm, 透视/正交, 是否封顶, 曝光, 分辨率)
    "鸟瞰_右下门口": ((60.0, -20.0, 30.0), (22.0, 11.5, 0.0), 26, "PERSP", False, 0.0, (1920, 1080)),
    "鸟瞰_左下门口": ((-14.0, -19.0, 27.0), (21.0, 12.0, 0.0), 26, "PERSP", False, 0.0, (1920, 1080)),
    "鸟瞰_上排机台": ((30.0, 47.0, 26.0), (24.0, 14.0, 0.0), 24, "PERSP", False, 0.0, (1920, 1080)),
    "俯视_平面": ((CX, CY, 60.0), (CX, CY, 0.0), 55.0, "ORTHO", False, 0.0, (2400, 1350)),
    "人视_参观通道": ((41.6, D - LAY["lanes"]["visit"], 1.65), (2.0, D - LAY["lanes"]["visit"], 1.25), 18, "PERSP", True, 0.6, (1920, 1080)),
    "人视_物流通道": ((41.6, D - LAY["lanes"]["logi"], 1.65), (8.0, D - LAY["lanes"]["logi"] + 0.6, 1.1), 18, "PERSP", True, 0.6, (1920, 1080)),
    "人视_上排机台": ((14.7, D - 10.7, 1.65), (38.0, D - 3.0, 1.3), 20, "PERSP", True, 0.6, (1920, 1080)),
    "仓库_鸟瞰": ((44.0, WH_OY - 18.0, 20.0), (17.0, WH_OY + 4.5, 0.0), 26, "PERSP", False, 0.0, (1920, 1080)),
    "仓库_俯视": ((WH_L / 2, WH_OY + WH_D / 2, 40.0), (WH_L / 2, WH_OY + WH_D / 2, 0.0), 40.0, "ORTHO", False, 0.0,
              (2400, 700)),
}


def set_visible(name, on):
    c = bpy.data.collections.get(name)
    if c:
        c.hide_render = not on
        c.hide_viewport = not on


def render_views():
    os.makedirs(OUT, exist_ok=True)
    sc = bpy.context.scene
    cam = bpy.data.objects.get("_相机")
    if cam is None:
        cam = bpy.data.objects.new("_相机", bpy.data.cameras.new("_相机"))
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 500
    cam.data.sensor_width = 36
    for name, (loc, look, lens, typ, roof, expo, res) in VIEWS.items():
        if VIEWS_SEL and name not in VIEWS_SEL:
            continue
        wh = name.startswith("仓库")
        set_visible("二楼仓库", wh)
        set_visible("二楼仓库_文字", wh)
        for cn in ("车间", "车间_灯光"):
            set_visible(cn, not wh)
        set_visible("车间_文字", not wh and not roof)          # 人视不显示地面文字（视线方向会倒字）
        set_visible("车间_顶棚", roof and not wh)
        sun = bpy.data.objects.get("太阳")
        sun.data.energy = 0.0 if roof else 3.2
        sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.05 if roof else 0.7
        cam.data.type = typ
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        if typ == "ORTHO":
            cam.data.ortho_scale = lens
        else:
            cam.data.lens = lens
        sc.view_settings.exposure = expo
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 100
        sc.render.film_transparent = typ == "ORTHO"
        sc.render.filepath = os.path.join(OUT, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("saved", sc.render.filepath)
    set_visible("车间_顶棚", False)
    for cn in ("车间", "车间_文字", "车间_灯光", "二楼仓库", "二楼仓库_文字"):
        set_visible(cn, True)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_materials()
    Cw = coll("车间")
    Ct = coll("车间_文字")
    Cl = coll("车间_灯光")
    Cr = coll("车间_顶棚")
    shell(Cw)
    floor_marks(Cw)
    partitions(Cw)
    machines(Cw, Ct)
    furnish(Cw)
    labels(Ct)
    ceiling(Cr)
    # 面光移到单独集合，鸟瞰时也开着补光
    for ob in list(Cr.objects):
        if ob.type == "LIGHT":
            Cr.objects.unlink(ob)
            Cl.objects.link(ob)
    Cwh = coll("二楼仓库")
    Cwt = coll("二楼仓库_文字")
    warehouse_model(Cwh, Cwt)
    build_env()
    setup_render()
    set_visible("车间_顶棚", False)
    info = {"machines": len(LAY["machines"]), "rooms": len(LAY["rooms"]), "wh_racks": len(WH["racks"])}
    print("BUILD_OK", json.dumps(info, ensure_ascii=False))


WEB_DIR = os.path.join(ROOT, "网页", "26栋注塑车间", "model")


def export_web():
    """网页用 GLB：文字转扁平网格（不挤出、降低曲线精度），车间和二楼仓库各一个文件；不导出顶棚、灯光、室外地面。"""
    os.makedirs(WEB_DIR, exist_ok=True)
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
    ground = bpy.data.objects.get("室外地面")
    if ground:
        ground.hide_set(True)
    for fn, show in (("workshop.glb", ("车间", "车间_文字")), ("warehouse.glb", ("二楼仓库", "二楼仓库_文字"))):
        for c in bpy.data.collections:
            on = c.name in show
            c.hide_viewport = not on
            for lc in bpy.context.view_layer.layer_collection.children:
                if lc.name == c.name:
                    lc.exclude = not on
        path = os.path.join(WEB_DIR, fn)
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_visible=True, export_apply=True,
                                  export_yup=True, export_texcoords=False, export_normals=True,
                                  export_cameras=False, export_lights=False)
        print("web saved", path, os.path.getsize(path))


if "build" in ACT:
    build()
if "save" in ACT:
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("saved", BLEND)
if "render" in ACT:
    render_views()
if "web" in ACT:                                        # 放最后：会把文字转成网格、改集合可见性
    export_web()
