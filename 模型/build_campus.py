# -*- coding: utf-8 -*-
"""稔田厂区（凯颜集团生产厂房）三维模型：1栋、2栋（3 层厂房，50 m × 27 m）、宿舍（5 层，33.7 m × 11.5 m）、
宿舍前底层平台（钢柱雨棚，33.7 m × 11.5 m）、货仓部平房、门卫、大门、围墙、道路。
同一套几何带四套外观：现状（米黄马赛克 + 蓝白腰线 + 绿玻璃 + 红色石材门柱）和三套外墙翻新方案
（同一风格：白墙 + 深灰窗带 + 开颜红点缀，中等改造力度）：
  方案一「横向窗带」：2F、3F 窗行各一条深灰铝板窗带，1F 浅灰，楼梯塔深灰 + 红色竖线；
  方案二「整层深灰 + 白色竖条」：2F~3F 窗带与窗间墙连成整片深灰，柱位加白色竖向铝条；
  方案三「白色体量 + 深灰窗套」：墙面全白，2F 以上每扇窗加深灰窗套，1F 整层深灰基座，楼梯塔浅灰。

数据来源：实景实拍/1栋1~3层平面图（消防疏散图，柱网与楼梯/电梯位置）、1栋.MP4、1栋楼外.MP4、2栋.MP4、
宿舍.JPG、2栋外景*.JPG；平面尺寸按给定（厂房 50×27 m、宿舍与平台 33.7×11.5 m）；
层高、窗洞尺寸为照片估算值；总平面按照片/视频 GPS + 拍摄方位推算（误差约 ±10 m）。

坐标：+Y = 厂房长轴方向（消防图上的"北"，真北偏东约 20°），+X = 东；单位 m；1栋 西南外角 = (0, -30)。

运行（Blender 读不了 DLP 加密文件，代码走 stdin）：
  RT_ACT=build,save,render "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup \
      --python-expr "import sys;exec(sys.stdin.buffer.read().decode('utf-8'))" < build_campus.py
方案一深化（RT_ACT 加 deep / elev / areas）：日景近景 + 夜景、正投影立面图、各材料面积统计。
环境变量：RT_ACT（build/save/render/plan/deep/elev/areas 组合）、RT_STATES（asis,reno1,reno2,reno3）、RT_VIEWS（视角名，逗号分隔，空=全部）、
          RT_SAMPLES、RT_RES（如 1920x1080）、RT_PCT（分辨率百分比）
"""
import bpy, bmesh, math, os, json, random
from mathutils import Vector

ACT = os.environ.get("RT_ACT", "build,save,render").split(",")
STATES = [s for s in os.environ.get("RT_STATES", "asis,reno1,reno2,reno3").split(",") if s]
VIEWS_SEL = [v for v in os.environ.get("RT_VIEWS", "").split(",") if v]
SAMPLES = int(os.environ.get("RT_SAMPLES", "160"))
RES = [int(v) for v in os.environ.get("RT_RES", "1920x1080").split("x")]
PCT = int(os.environ.get("RT_PCT", "100"))
WEB = os.environ.get("RT_WEB", "") == "1"        # 网页导出：低面数树、不建室内灯管
LINK = os.environ.get("RT_LINK", "") in ("1", "2")  # 生产布局：两栋之间开 AGV 连廊（围墙开口、1栋北墙 / 2栋南墙首层开门洞）
LINK2 = os.environ.get("RT_LINK", "") == "2"        # 2026-10-29 规划（26栋注塑 / 28栋仓库）：Z 形连廊，2栋南墙门洞西移
# 2026-11-11「AMR 通道可以做成直的吗」→「改成直的」：两栋东西错开 2 m、柱网对不上，26栋北墙能开洞的是 lx 14.0–17.75，
# 28栋南墙在世界 x 15.75–16.25（局部 lx 18）有承重柱、柱子东边是要还原的电房，所以直通道只能是柱子西侧 1.75 m 一条：
# 两栋门洞都是世界 x 14.0–15.75（28栋局部 lx 16.0–17.75），单车道。原来 Z 形的 28栋门洞（世界 x 9.2–12.2）封回去。
# 2026-11-17 按装修公司实测图（匠芯 V.1 2026.11.13）：两栋西墙对齐（2栋原点 x -2 → 0，原来是照片定位的估计）；
# 2栋南墙原门洞压在实测柱上 → 改用南墙现成窗洞 lx 14.15–15.92，门洞 lx 14.16–15.91，两栋门洞对齐；两院之间围墙在两栋正中（实测离两栋各约 4.9 m）。
# 同日「这个连廊不能再扩大吗」：连廊加宽到 x 13.96–17.32（东边顶到 2栋南墙实测柱），门洞 14.16–17.12，进出两条车道。
# 11-19「加宽到 4.65 m」：连廊 x 12.67–17.32（西边顶到 1栋货梯井东墙、东边顶到 2栋南墙柱），门洞 12.87–17.12（4.25 m），西边多一条地牛 / 人行道。
LINK_X = (12.87, 17.12) if LINK2 else (15.6, 19.6)  # 1栋（26栋）北墙 AGV 门洞（世界 x）
LINK26_X = (12.87, 17.12)                         # LINK2：2栋（28栋仓库）南墙门洞（世界 x；局部 lx = 世界 x − 2栋原点 x）
YARD_GAP = (12.67, 17.32) if LINK2 else (LINK_X[0] - 0.2, LINK_X[1] + 0.2)   # 两院之间围墙开口
YARD_Y = (24.9, 25.1)                             # 两院之间围墙（11-17 实测；此前 25.88–26.12）
ROOT = r"D:\稔田新办公楼"
MODEL_DIR = os.path.join(ROOT, "模型")
IMG_DIR = os.path.join(ROOT, "效果图")
STATE_CN = {"asis": "现状", "reno1": "方案一", "reno2": "方案二", "reno3": "方案三", "reno1n": "方案一夜景",
            "eco": "经济版"}
NIGHT_LIGHTS = []                         # (类型, 位置, 功率W, 朝向) —— 夜景灯光，build() 时生成
COLLIDE = []                              # (类别, x0, y0, x1, y1) 地面障碍物（Blender 坐标），网页漫游碰撞用；类别 reno = 只在方案一二三存在

T = 0.2                                   # 外墙厚
# ---- 厂房（1栋 / 2栋）
FW, FD = 27.0, 50.0                       # 东西宽、南北长
Z1, Z2, Z3 = 4.8, 9.0, 13.2               # 2F 楼面、3F 楼面、屋面
HP = 14.3                                 # 女儿墙顶
HS = 16.5                                 # 楼梯间出屋面女儿墙顶
YB = [0.0, 3.6] + [3.6 + 7.13333 * k for k in range(1, 7)] + [FD]   # 柱网（南→北）
XS = [0.0, 9.0, 18.0, 27.0]
# ---- 11-17 楼外壳按装修公司实测图（匠芯 V.1 2026-11-13）：两栋外形、柱网、层高、楼梯塔不一样，factory() 开头 use_bld() 切换上面这些全局量。
# 层高：图上表里是楼板底高度（1F 5320 / 2F、3F 4130 等），楼板厚图上没有，按 SLAB 0.15 估（同 floors_upper.FLOOR_CLEAR / SLAB）。
# YB：外墙上的柱中线（南→北，两头是外皮）；XS：柱列（西→东）；TSW = 西南楼梯间（北墙 ly，东墙 lx）；TNW = 西北楼梯 + 货梯（南墙 ly，货梯东墙 lx）；
# LIFT0 = 货梯西墙 lx，WC_E = 洗手间东墙 lx。
SLAB = 0.15
SHELL = {
    "1栋": dict(FW=27.05, FD=50.07, CLEAR=(5.32, 4.13, 4.13), XS=[0.0, 9.0, 18.0, 27.05],
               YB=[0.0, 4.0, 11.02, 18.02, 25.02, 32.04, 39.04, 46.06, 50.07], TSW=(3.94, 9.01), TNW=(46.08, 12.48), LIFT0=8.96, WC_E=17.98),
    "2栋": dict(FW=26.69, FD=49.07, CLEAR=(5.21, 3.955, 4.075), XS=[0.0, 8.85, 17.75, 26.69],
               YB=[0.0, 3.9, 10.75, 17.63, 24.51, 31.39, 38.27, 45.15, 49.07], TSW=(3.91, 8.58), TNW=(45.14, 12.43), LIFT0=8.87, WC_E=17.73),
}


def bld_levels(name):
    """(Z1, Z2, Z3, HP, HS)：2F 楼面、3F 楼面、屋面、女儿墙顶、楼梯间出屋面女儿墙顶。"""
    c = SHELL[name]["CLEAR"]
    z1 = round(c[0] + SLAB, 3)
    z2 = round(z1 + c[1] + SLAB, 3)
    z3 = round(z2 + c[2] + SLAB, 3)
    return z1, z2, z3, round(z3 + 1.1, 3), round(z3 + 3.3, 3)


def use_bld(name):
    global FW, FD, Z1, Z2, Z3, HP, HS, YB, XS
    b = SHELL[name]
    FW, FD, YB, XS = b["FW"], b["FD"], b["YB"], b["XS"]
    Z1, Z2, Z3, HP, HS = bld_levels(name)
# ---- 宿舍 / 平台
DW, DD = 11.5, 33.7
ZD = [0.0, 3.6, 6.6, 9.6, 12.6, 15.6]
DHP = 16.6
PC = [8.25, 16.85, 25.45]                 # 宿舍东立面三组阳台中心

ORIGIN = {
    "1栋": (0.0, -30.0), "2栋": (0.0, 30.0),       # 2栋 x：11-17 按实测图和 1栋西墙对齐（此前 -2.0）
    "宿舍": (-37.0, -12.5), "平台": (-25.5, -12.5), "货仓部": (-30.0, -23.0),
}


def srgb(c):
    out = []
    for v in c[:3]:
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


# =============================================================================== 网格构建
class MB:
    """收集面片，按"角色"分材质槽；build() 时生成一个物体，角色名存进 obj['roles']。"""

    def __init__(self):
        self.v, self.f, self.fr = [], [], []

    def poly(self, pts, role, normal=None):
        pts = [Vector(p) for p in pts]
        if normal is not None:
            n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if n.dot(Vector(normal)) < 0:
                pts.reverse()
        i = len(self.v)
        self.v.extend(tuple(p) for p in pts)
        self.f.append(tuple(range(i, i + len(pts))))
        self.fr.append(role)

    def box(self, x0, y0, z0, x1, y1, z1, role, skip=(), roles=None):
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        if x1 - x0 < 1e-6 or y1 - y0 < 1e-6 or z1 - z0 < 1e-6:
            return
        r = dict(roles or {})
        if role == "coping" and "-z" not in r:             # 压顶底面压在墙顶上，看不见
            r["-z"] = "hidden"
        F = {
            "-x": ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0)),
            "+x": ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
            "-y": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
            "+y": ([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], (0, 1, 0)),
            "-z": ([(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], (0, 0, -1)),
            "+z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
        }
        for k, (pts, n) in F.items():
            if k in skip:
                continue
            self.poly(pts, r.get(k, role), n)

    def mesh(self, verts, faces, role, off=(0, 0, 0)):
        i = len(self.v)
        self.v.extend((v[0] + off[0], v[1] + off[1], v[2] + off[2]) for v in verts)
        for f in faces:
            self.f.append(tuple(i + k for k in f))
            self.fr.append(role)

    def build(self, name, coll, loc=(0, 0, 0), merge=True, smooth=("leaf", "trunk")):
        if not self.f:
            return None
        roles = sorted(set(self.fr))
        ridx = {r: i for i, r in enumerate(roles)}
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for poly, r in zip(me.polygons, self.fr):
            poly.material_index = ridx[r]
            poly.use_smooth = r in smooth
        if merge:
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            bm.to_mesh(me)
            bm.free()
        for r in roles:
            me.materials.append(None)
        ob = bpy.data.objects.new(name, me)
        ob.location = loc
        ob["roles"] = json.dumps(roles, ensure_ascii=False)
        coll.objects.link(ob)
        self.v, self.f, self.fr = [], [], []
        return ob


class Fac:
    """轴对齐立面：axis='y' 表示墙面在 x=fixed、沿 y 延伸；nsign=±1 为外法线方向。
    局部坐标 (s 沿墙, z 高, w 由外皮向内)。"""

    def __init__(self, axis, fixed, nsign):
        self.axis, self.fixed, self.nsign = axis, fixed, nsign

    def P(self, s, z, w):
        if self.axis == "y":
            return (self.fixed - self.nsign * w, s, z)
        return (s, self.fixed - self.nsign * w, z)

    def out(self):
        return (self.nsign, 0, 0) if self.axis == "y" else (0, self.nsign, 0)

    def sdir(self):
        return (0, 1, 0) if self.axis == "y" else (1, 0, 0)

    def box(self, mb, s0, s1, z0, z1, w0, w1, role, roles=None):
        a, b = self.P(s0, z0, w0), self.P(s1, z1, w1)
        mb.box(a[0], a[1], a[2], b[0], b[1], b[2], role, roles=roles)

    def quad(self, mb, s0, s1, z0, z1, w, role, inward=False):
        n = self.out()
        if inward:
            n = tuple(-v for v in n)
        mb.poly([self.P(s0, z0, w), self.P(s1, z0, w), self.P(s1, z1, w), self.P(s0, z1, w)], role, n)

    def wall(self, mb, s0, s1, z0, z1, openings, rolefn, t=T, sbreaks=(), zbreaks=(), inner="int_wall"):
        S = {s0, s1}
        Z = {z0, z1}
        for o in openings:
            for v in (o[0], o[1]):
                if s0 < v < s1:
                    S.add(v)
            for v in (o[2], o[3]):
                if z0 < v < z1:
                    Z.add(v)
        for v in sbreaks:
            if s0 < v < s1:
                S.add(v)
        for v in zbreaks:
            if z0 < v < z1:
                Z.add(v)
        S, Z = sorted(S), sorted(Z)
        ns, nz = len(S) - 1, len(Z) - 1
        solid = [[True] * nz for _ in range(ns)]
        for i in range(ns):
            sc = (S[i] + S[i + 1]) / 2
            for j in range(nz):
                zc = (Z[j] + Z[j + 1]) / 2
                for o in openings:
                    if o[0] < sc < o[1] and o[2] < zc < o[3]:
                        solid[i][j] = False
                        break
        n_out = Vector(self.out())
        n_s = Vector(self.sdir())
        n_z = Vector((0, 0, 1))
        for i in range(ns):
            a, b = S[i], S[i + 1]
            for j in range(nz):
                if not solid[i][j]:
                    continue
                c, d = Z[j], Z[j + 1]
                role = rolefn((a + b) / 2, (c + d) / 2)
                P = self.P
                mb.poly([P(a, c, 0), P(b, c, 0), P(b, d, 0), P(a, d, 0)], role, n_out)
                mb.poly([P(a, c, t), P(b, c, t), P(b, d, t), P(a, d, t)], inner, -n_out)
                if i == 0 or not solid[i - 1][j]:
                    mb.poly([P(a, c, 0), P(a, d, 0), P(a, d, t), P(a, c, t)], role, -n_s)
                if i == ns - 1 or not solid[i + 1][j]:
                    mb.poly([P(b, c, 0), P(b, d, 0), P(b, d, t), P(b, c, t)], role, n_s)
                # 墙体最底面（贴地 / 坐在楼板上）和最顶面（压在压顶或楼板下）看不见，记为 hidden，不计入涂刷面积
                if j == 0 or not solid[i][j - 1]:
                    mb.poly([P(a, c, 0), P(b, c, 0), P(b, c, t), P(a, c, t)], "hidden" if j == 0 else role, -n_z)
                if j == nz - 1 or not solid[i][j + 1]:
                    mb.poly([P(a, d, 0), P(b, d, 0), P(b, d, t), P(a, d, t)], "hidden" if j == nz - 1 else role, n_z)


def zone_role(fam, towers=(), accents=(), stripes=(), bands=(), base=0.6, z1f=None, pairs=(), pair_z=(0, 99)):
    """立面分区 → 角色名 'fam/zone/layer/region'。
    zone：accent（红色竖线）/ tower（楼梯塔）/ pair（宿舍阳台组）/ 空；
    layer：只区分现状的腰线（stripe_w / stripe_b）和勒脚；
    region：按高度分段 base / 1f / gap（1F 顶到 2F 窗带）/ band（窗带）/ spandrel（2F、3F 窗带之间）/ top（3F 窗带以上）/ wall。
    翻新各方案按 zone + region 取材质（见 resolve）。"""

    def fn(s, z):
        zone = ""
        if any(a < s < b for a, b in accents) and z > base:
            zone = "accent"
        elif any(a < s < b for a, b in towers):
            zone = "tower"
        elif any(a < s < b for a, b in pairs) and pair_z[0] < z < pair_z[1]:
            zone = "pair"
        layer = "wall"
        hit = [k for (a, b, k) in stripes if a < z < b]
        if z < base:
            layer = "base"
        elif hit:
            layer = "stripe_" + hit[0]
        if z < base:
            region = "base"
        elif z1f is not None and z < z1f:
            region = "1f"
        elif bands:
            if any(a < z < b for a, b in bands):
                region = "band"
            elif z < bands[0][0]:
                region = "gap"
            elif z > bands[-1][1]:
                region = "top"
            else:
                region = "spandrel"
        else:
            region = "wall"
        return "%s/%s/%s/%s" % (fam, zone, layer, region)

    return fn


def zbreaks_of(stripes=(), bands=(), base=0.6, z1f=None):
    zs = [base]
    for a, b, _ in stripes:
        zs += [a, b]
    for a, b in bands:
        zs += [a, b]
    if z1f is not None:
        zs.append(z1f)
    return zs


# ------------------------------------------------------------------------------- 门窗
def window(fac, mb, s0, s1, z0, z1, cols=2, rows=2, top=0.36, inset=0.1, fw=0.06, mw=0.045, d=0.07,
           sill=True, glass="glass", frame="frame", sill_role="sill"):
    w0, w1 = inset - d / 2, inset + d / 2
    fac.box(mb, s0, s1, z0, z0 + fw, w0, w1, frame)
    fac.box(mb, s0, s1, z1 - fw, z1, w0, w1, frame)
    fac.box(mb, s0, s0 + fw, z0, z1, w0, w1, frame)
    fac.box(mb, s1 - fw, s1, z0, z1, w0, w1, frame)
    for k in range(1, cols):
        s = s0 + (s1 - s0) * k / cols
        fac.box(mb, s - mw / 2, s + mw / 2, z0, z1, w0, w1, frame)
    if rows >= 2:
        zt = z1 - (z1 - z0) * top
        fac.box(mb, s0, s1, zt - mw / 2, zt + mw / 2, w0, w1, frame)
    fac.quad(mb, s0, s1, z0, z1, inset, glass)
    if sill:
        fac.box(mb, s0 - 0.05, s1 + 0.05, z0 - 0.05, z0 + 0.005, -0.06, inset - d / 2, sill_role)


def glass_door(fac, mb, s0, s1, z0, z1, leaves=2, frame="stainless", glass="glass"):
    window(fac, mb, s0, s1, z0, z1, cols=leaves, rows=1, inset=0.12, fw=0.05, mw=0.06, sill=False,
           frame=frame, glass=glass)
    for k in range(leaves):                                   # 竖向拉手
        sc = s0 + (s1 - s0) * (k + 0.5) / leaves + (0.25 if k == 0 else -0.25) * (1 if leaves == 2 else 0)
        fac.box(mb, sc - 0.015, sc + 0.015, z0 + 0.8, z0 + 1.6, 0.03, 0.08, frame)


def roller(fac, mb, s0, s1, z0, z1, closed=True, role="roller"):
    if closed:
        fac.box(mb, s0, s1, z0, z1, 0.14, 0.17, role)
    else:                                                     # 卷起：只露出最下一节
        fac.box(mb, s0, s1, z1 - 0.32, z1, 0.14, 0.17, role)
    fac.box(mb, s0 - 0.04, s0 + 0.02, z0, z1, 0.1, 0.19, "frame")
    fac.box(mb, s1 - 0.02, s1 + 0.04, z0, z1, 0.1, 0.19, "frame")


def louver(fac, mb, s0, s1, z0, z1, role="frame"):
    n = max(3, int((z1 - z0) / 0.12))
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        fac.box(mb, s0, s1, z - 0.02, z + 0.02, 0.06, 0.16, role)
    fac.quad(mb, s0, s1, z0, z1, 0.18, "dark")


def fill_openings(fac, mb, ops, state_mb=None):
    """ops: (s0, s1, z0, z1, kind, cols)；state_mb = {'asis': MB, 'reno': MB} 放只属于某一状态的门。"""
    for o in ops:
        s0, s1, z0, z1, kind = o[:5]
        cols = o[5] if len(o) > 5 else 2
        if kind == "win":
            rows = 2 if (z1 - z0) > 1.3 else 1
            window(fac, mb, s0, s1, z0, z1, cols=cols, rows=rows)
        elif kind == "door_glass":
            glass_door(fac, mb, s0, s1, z0, z1, leaves=cols)
        elif kind == "door_metal":
            fac.box(mb, s0, s1, z0, z1, 0.12, 0.16, "door_metal")
        elif kind == "louver":
            louver(fac, mb, s0, s1, z0, z1)
        elif kind == "roller":
            roller(fac, mb, s0, s1, z0, z1, closed=True)
        elif kind in ("roller_up", "open_dock"):
            # 现状：卷帘卷起 / 敞开；翻新：新换灰色快速卷帘门（关闭）
            if state_mb:
                if kind == "roller_up":
                    roller(fac, state_mb["asis"], s0, s1, z0, z1, closed=False)
                roller(fac, state_mb["reno"], s0, s1, z0, z1, closed=True, role="door_new")
        elif kind == "open":
            pass



# ---- 11-17 外墙门窗按实测图：CAD_FACADE[栋]["floors"][层]["openings"]（下面「CAD 外墙门窗」数据块，make_cad_facade_block.py 生成）
# ==== CAD 外墙门窗 BEGIN（make_cad_facade_block.py 生成，不要手改）
CAD_FACADE = json.loads(r'''{"1栋":{"floors":{"1F":{"openings":[{"wall":"S","s0":0.6,"s1":1.95,"kind":"门","sill":0,"height":2.1,"src":"门槛抬高150mm / H :2100MM","note":"西南楼梯间对外门；墙线在 0.60（角柱边）和 1.95 分段，右侧尺寸线也标 1950；图上没画门扇；门槛抬高 150 mm，门高 2.1 m 是否从抬高后的门槛算起未注明"},{"wall":"S","s0":6.81,"s1":8.56,"kind":"窗","sill":1.15,"height":2.14,"src":"CH:2140MM LD:1150MM","note":""},{"wall":"S","s0":14.29,"s1":16.04,"kind":"窗","sill":1.12,"height":2.16,"src":"CH:2160MM LD:1120MM","note":""},{"wall":"E","s0":1.23,"s1":2.98,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":5.35,"s1":9.63,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":12.37,"s1":16.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":19.37,"s1":23.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":26.37,"s1":30.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":33.39,"s1":37.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":40.39,"s1":44.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":47.33,"s1":48.83,"kind":"门洞","sill":0,"height":3.0,"src":"H :3000MM","note":"东墙北头；墙线在 47.33、48.83 分段，H:3000 文字落在这段里，按 1.50 m 宽记。但东侧尺寸线只标到 47.33（2740 = 47.33 到北端外皮），没标 48.83；若门一直开到北端角柱（49.63）则宽 2.30 m，待现场核"},{"wall":"N","s0":6.81,"s1":8.56,"kind":"窗","sill":1.15,"height":2.14,"src":"CH:2140MM LD:1150MM","note":""},{"wall":"N","s0":13.37,"s1":14.82,"kind":"窗","sill":1.8,"height":1.18,"src":"CH:1180MM LD:1800MM","note":"北墙一组 4 个高窗之一（窗台 1.8 m）"},{"wall":"N","s0":15.67,"s1":17.12,"kind":"窗","sill":1.8,"height":1.18,"src":"CH:1180MM LD:1800MM","note":"北墙一组 4 个高窗之一（窗台 1.8 m）"},{"wall":"N","s0":22.5,"s1":23.95,"kind":"窗","sill":1.8,"height":1.18,"src":"CH:1180MM LD:1800MM","note":"北墙一组 4 个高窗之一（窗台 1.8 m）"},{"wall":"N","s0":24.71,"s1":26.16,"kind":"窗","sill":1.8,"height":1.18,"src":"CH:1180MM LD:1800MM","note":"北墙一组 4 个高窗之一（窗台 1.8 m）"},{"wall":"W","s0":0.47,"s1":3.74,"kind":"窗","sill":1.78,"height":1.14,"src":"CH:1140MM LD:1780MM","note":"西南楼梯间外墙的窗，窗台 1.78 m（高窗）"},{"wall":"W","s0":5.41,"s1":9.71,"kind":"卷帘门","sill":0,"height":4.7,"src":"H :4700MM","note":"墙线在 5.41、9.71 分段，H:4700 文字落在这段里；没画门扇、没写类型。宽 4.30 m、高 4.7 m，疑为装卸口 / 卷帘门，待现场核"},{"wall":"W","s0":12.37,"s1":16.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":19.37,"s1":23.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":26.37,"s1":30.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":33.39,"s1":37.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":41.84,"s1":44.64,"kind":"卷帘门","sill":0,"height":3.0,"src":"H :3000MM","note":"墙线在 41.84、44.64 分段，H:3000 文字落在这段里；没画门扇、没写类型。宽 2.80 m，疑为卷帘门，待现场核"},{"wall":"W","s0":46.32,"s1":49.63,"kind":"门洞","sill":0,"height":3.0,"src":"H :3000MM","note":"西北楼梯间外墙，两根柱之间整段（3.31 m）只标了 H:3000，没画门扇；是门还是门洞、实际宽多少待现场核"}]},"2F":{"openings":[{"wall":"S","s0":6.81,"s1":8.56,"kind":"窗","sill":1.15,"height":2.14,"src":"CH:2140MM LD:1150MM","note":""},{"wall":"S","s0":10.82,"s1":12.57,"kind":"窗","sill":1.12,"height":2.16,"src":"CH:2160MM LD:1120MM","note":""},{"wall":"S","s0":14.29,"s1":16.04,"kind":"窗","sill":1.12,"height":2.16,"src":"CH:2160MM LD:1120MM","note":""},{"wall":"S","s0":19.85,"s1":21.6,"kind":"窗","sill":1.12,"height":2.16,"src":"CH:2160MM LD:1120MM","note":""},{"wall":"S","s0":23.2,"s1":26.45,"kind":"卷帘门","sill":0,"height":3.4,"src":"吊装口 卷闸门 H：3400mm","note":"吊装口（卷闸门）；墙中只有一条线，从 23.20 一直到东南角柱边 26.45"},{"wall":"E","s0":1.23,"s1":2.98,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":5.35,"s1":9.63,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":12.37,"s1":16.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":19.37,"s1":23.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":26.37,"s1":30.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":33.39,"s1":37.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":40.39,"s1":44.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"N","s0":6.81,"s1":8.56,"kind":"窗","sill":1.15,"height":2.14,"src":"CH:2140MM LD:1150MM","note":""},{"wall":"N","s0":18.95,"s1":20.72,"kind":"窗","sill":1.16,"height":2.13,"src":"CH:2130MM LD:1160MM","note":""},{"wall":"W","s0":5.35,"s1":9.63,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":12.37,"s1":16.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":19.37,"s1":23.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":26.37,"s1":30.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":33.39,"s1":37.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":40.39,"s1":44.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""}]},"3F":{"openings":[{"wall":"S","s0":6.81,"s1":8.56,"kind":"窗","sill":1.15,"height":2.14,"src":"CH:2140MM LD:1150MM","note":""},{"wall":"S","s0":10.82,"s1":12.57,"kind":"窗","sill":1.12,"height":2.16,"src":"CH:2160MM LD:1120MM","note":""},{"wall":"S","s0":14.29,"s1":16.04,"kind":"窗","sill":1.12,"height":2.16,"src":"CH:2160MM LD:1120MM","note":""},{"wall":"S","s0":19.85,"s1":21.6,"kind":"窗","sill":1.12,"height":2.16,"src":"CH:2160MM LD:1120MM","note":""},{"wall":"S","s0":23.2,"s1":24.95,"kind":"窗","sill":1.12,"height":2.16,"src":"CH:2160MM LD:1120MM","note":""},{"wall":"E","s0":1.23,"s1":2.98,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":5.35,"s1":9.63,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":12.37,"s1":16.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":19.37,"s1":23.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":26.37,"s1":30.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":33.39,"s1":37.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"E","s0":40.39,"s1":44.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"N","s0":6.81,"s1":8.56,"kind":"窗","sill":1.15,"height":2.14,"src":"CH:2140MM LD:1150MM","note":""},{"wall":"N","s0":18.95,"s1":20.72,"kind":"窗","sill":1.16,"height":2.13,"src":"CH:2130MM LD:1160MM","note":""},{"wall":"W","s0":5.35,"s1":9.63,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":12.37,"s1":16.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":19.37,"s1":23.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":26.37,"s1":30.65,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":33.39,"s1":37.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""},{"wall":"W","s0":40.39,"s1":44.67,"kind":"窗","sill":1.15,"height":2.16,"src":"CH:2160MM LD:1150MM","note":""}]}}},"2栋":{"floors":{"1F":{"openings":[{"wall":"S","s0":6.59,"s1":8.35,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"S","s0":10.65,"s1":12.415,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"S","s0":14.155,"s1":15.92,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"S","s0":19.55,"s1":21.325,"kind":"门","sill":0,"height":2.2,"src":"门块 SDM_1775（双开）","note":"双开门，门扇向内开；图上没有门高文字。门旁有「CH:2040 LD:1000」，和 2F、3F 同一位置的窗标注一模一样，疑为从楼上复制过来的，和门矛盾，按门记；门高待现场核；洞口高图上没标，按 2.2 m 估"},{"wall":"S","s0":22.985,"s1":24.74,"kind":"门","sill":0,"height":2.2,"src":"门块 SDM_1755（双开）","note":"双开门（门块的门扇在 DXF 里转换错位，只剩门套），图上没有门高文字。门旁同样有「CH:2040 LD:1000」，疑为复制的窗标注，按门记；门高待现场核；洞口高图上没标，按 2.2 m 估"},{"wall":"E","s0":1.09,"s1":2.72,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":5.17,"s1":9.37,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":12.05,"s1":16.25,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":18.93,"s1":23.13,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":25.81,"s1":30.01,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":32.69,"s1":36.89,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":39.57,"s1":43.87,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"N","s0":6.59,"s1":8.35,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":13.38,"s1":14.53,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":15.53,"s1":16.68,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":18.8,"s1":20.52,"kind":"窗","sill":1.05,"height":2.04,"src":"CH:2040 LD:1050","note":""},{"wall":"N","s0":22.259,"s1":23.64,"kind":"窗","sill":2.0,"height":2.04,"src":"LD:2000","note":"文字只有 LD、没有 CH，窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":24.389,"s1":25.77,"kind":"窗","sill":2.0,"height":2.04,"src":"LD:2000","note":"文字只有 LD、没有 CH，窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":1.14,"s1":2.91,"kind":"门","sill":0,"height":2.2,"src":"门块 SDM_1770（双开）","note":"西南楼梯间出口双开门，门外是门廊（见 porch）；图上没有门高文字；洞口高图上没标，按 2.2 m 估；玻璃门（门廊下进楼梯厅）"},{"wall":"W","s0":12.05,"s1":16.25,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":18.93,"s1":23.13,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":25.81,"s1":30.01,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":32.69,"s1":36.89,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":41.14,"s1":44.47,"kind":"卷帘门","sill":0,"height":3.0,"src":"卷闸门","note":"外皮线断开、内皮线连续，旁注「卷闸门」；图上没有门高；洞口高图上没标，按 3.0 m 估"}]},"2F":{"openings":[{"wall":"S","s0":6.72,"s1":8.48,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"S","s0":10.67,"s1":12.435,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"S","s0":14.175,"s1":15.94,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"S","s0":19.57,"s1":21.325,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"S","s0":22.985,"s1":24.74,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":1.09,"s1":2.72,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":5.17,"s1":9.47,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":12.05,"s1":16.35,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":18.93,"s1":23.23,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":25.81,"s1":30.11,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":32.69,"s1":36.99,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":39.57,"s1":43.87,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"N","s0":6.72,"s1":8.48,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":13.38,"s1":14.53,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":15.53,"s1":16.68,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":18.82,"s1":20.52,"kind":"窗","sill":1.05,"height":2.04,"src":"CH:2040 LD:1050","note":""},{"wall":"N","s0":22.259,"s1":23.64,"kind":"窗","sill":2.0,"height":2.04,"src":"LD:2000","note":"文字只有 LD、没有 CH，窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":24.389,"s1":25.77,"kind":"窗","sill":2.0,"height":2.04,"src":"LD:2000","note":"文字只有 LD、没有 CH，窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":1.14,"s1":2.91,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":5.17,"s1":9.47,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":12.05,"s1":16.35,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":18.93,"s1":23.23,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":25.94,"s1":29.98,"kind":"卷帘门","sill":0,"height":3.4,"src":"卷闸门","note":"外皮线断开、内皮线连续，旁注「卷闸门」（布置图上写「吊装口/卷闸门」）；图上没有门高；洞口高图上没标，按 3.4 m 估"},{"wall":"W","s0":32.69,"s1":36.99,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":39.57,"s1":43.87,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":46.16,"s1":47.93,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"}]},"3F":{"openings":[{"wall":"S","s0":6.78,"s1":8.54,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"S","s0":10.67,"s1":12.435,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"S","s0":14.175,"s1":15.94,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"S","s0":19.57,"s1":21.325,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"S","s0":22.985,"s1":24.74,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":1.09,"s1":2.72,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":5.17,"s1":9.47,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":12.05,"s1":16.35,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":18.93,"s1":23.23,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":25.81,"s1":30.11,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":32.69,"s1":36.99,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"E","s0":39.57,"s1":43.87,"kind":"窗","sill":1.0,"height":2.04,"src":"CH:2040 LD:1000","note":""},{"wall":"N","s0":6.78,"s1":8.54,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":13.38,"s1":14.53,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":15.53,"s1":16.68,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":18.82,"s1":20.52,"kind":"窗","sill":1.05,"height":2.04,"src":"CH:2040 LD:1050","note":""},{"wall":"N","s0":22.259,"s1":23.64,"kind":"窗","sill":2.0,"height":2.04,"src":"LD:2000","note":"文字只有 LD、没有 CH，窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"N","s0":24.389,"s1":25.77,"kind":"窗","sill":2.0,"height":2.04,"src":"LD:2000","note":"文字只有 LD、没有 CH，窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":1.14,"s1":2.91,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":4.13,"s1":7.6,"kind":"卷帘门","sill":0,"height":3.4,"src":"卷闸门","note":"外皮线断开、内皮线连续，旁注「卷闸门」；图上没有门高。北边紧挨着 7.60–9.47 的窗，中间没有墙垛；2F 同一跨是 5.17–9.47 的整樘窗，3F 像是把窗的南半段和窗间墙改成了卷闸门洞，待现场核；洞口高图上没标，按 3.4 m 估"},{"wall":"W","s0":7.6,"s1":9.47,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":12.05,"s1":16.35,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":18.93,"s1":23.23,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":25.81,"s1":30.11,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":32.69,"s1":36.99,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":39.57,"s1":43.87,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"},{"wall":"W","s0":46.16,"s1":47.93,"kind":"窗","sill":1.0,"height":2.04,"src":"","note":"图上没有 CH / LD 文字，窗台、窗高不详；窗台 / 窗高图上没标，按本栋典型 1.00 / 2.04"}]}}}}''')
# ==== CAD 外墙门窗 END


def cad_ops(name, variant, wall, old):
    """一面外墙的开洞：有实测数据就用图上的门窗（各层标高 + 窗台 / 洞口高），另外保留出屋面楼梯间的窗和生产布局模型（LINK）开的门洞；
    没有数据就原样返回 old。"""
    data = CAD_FACADE.get(name)
    if not data:
        return old
    lv = {"1F": 0.0, "2F": Z1, "3F": Z2}
    keep = [o for o in old if o[2] >= Z3 - 0.01]                       # 出屋面楼梯间
    if LINK and ((wall == "S" and variant == "2") or (wall == "N" and variant == "1")):
        keep += [o for o in old if o[4] == "open" and o[2] < 0.01]      # 连廊门洞
    if LINK2 and wall == "W" and variant == "2":
        keep.append((5.07, 9.27, 0.0, 3.6, "open_dock"))                # 西南 RFID 出库门（仓储系统 OPEN28，货车停在门外）
    out = []
    for f, fd in data["floors"].items():
        for o in fd.get("openings", []):
            if o["wall"] != wall:
                continue
            s0, s1 = o["s0"], o["s1"]
            kind = o.get("kind", "窗")
            if kind == "窗":
                z0 = lv[f] + (o["sill"] if o.get("sill") is not None else 1.0)
                h = o["height"] if o.get("height") is not None else 2.0
                op = (s0, s1, z0, z0 + h, "win", max(1, min(6, int(round((s1 - s0) / 0.85)))))
            else:
                h = o["height"] if o.get("height") is not None else 2.2
                z0 = lv[f] + (o.get("sill") or 0.0)
                k = {"卷帘门": "roller", "门洞": "open"}.get(kind, "door_metal")
                if kind == "门" and s1 - s0 >= 1.5 and "玻璃" in (o.get("note", "") + o.get("src", "")):
                    k = "door_glass"
                if kind == "卷帘门" and f == "1F" and wall == "W" and h >= 4.0:
                    k = "open_dock"                                              # 西侧装卸口
                op = (s0, s1, z0, z0 + h, k, 2)
            if any(min(s1, q[1]) - max(s0, q[0]) > 0.05 and min(op[3], q[3]) - max(op[2], q[2]) > 0.05 for q in keep):
                continue                                                         # 和保留的门洞重叠：以门洞为准
            out.append(op)
    return out + keep

# =============================================================================== 厂房
def factory(name, variant, colls):
    ox, oy = ORIGIN[name]
    use_bld(name)
    sh = SHELL[name]
    ysw, xsw = sh["TSW"]
    ynw, xnw = sh["TNW"]
    L0, WCE = sh["LIFT0"], sh["WC_E"]
    M, A, R = MB(), MB(), MB()          # 主体 / 仅现状 / 仅翻新
    AS = MB()                           # 现状标语、招工横幅（经济版铲除）
    SM = {"asis": A, "reno": R}
    fam = "f"
    stripes = [(Z1 + 0.45, Z1 + 0.57, "w"), (Z1 + 0.57, Z1 + 0.63, "b"),
               (Z2 + 0.45, Z2 + 0.57, "w"), (Z2 + 0.57, Z2 + 0.63, "b"),
               (Z3 - 0.75, Z3 - 0.63, "w"), (Z3 - 0.63, Z3 - 0.57, "b")]
    head_stripes = [(HS - 0.42, HS - 0.3, "w"), (HS - 0.3, HS - 0.24, "b")]
    bands = [(Z1 + 0.8, Z1 + 3.2), (Z2 + 0.8, Z2 + 3.2)]
    zb = zbreaks_of(stripes + head_stripes, bands, 0.6, Z1)
    t_sw, t_nw = (T, ysw), (ynw, FD - T)                  # 西立面上的两座楼梯塔
    acc_sw, acc_nw = (ysw - 0.35, ysw), (ynw, ynw + 0.35)  # 塔与主体交接处的红色竖线（翻新）

    # ---------------- 西立面（主立面，朝院子）
    fw_ = Fac("y", 0.0, -1)
    ops = []
    for k in range(1, 7):
        a, b = YB[k], YB[k + 1]
        c = (a + b) / 2
        if k == 1:
            if variant == "1":
                ops.append((c - 2.1, c + 2.1, 0.0, 4.2, "open_dock"))
            elif LINK2:                                   # 11-07：2栋（28栋）这扇原来封住的门洞重新打开，做 RFID 出库门（只在生产布局模型里开）
                ops.append((c - 2.1, c + 2.1, 0.0, 3.6, "open_dock"))
        elif k == 6:
            ops.append((c - 2.1, c + 2.1, 0.0, 4.2, "roller_up"))
        else:
            ops.append((c - 1.7, c + 1.7, 1.2, 2.9, "win", 4))
        if variant == "2" and k == 4:                     # 2栋 2F 中部吊装卷帘门
            ops.append((c - 2.05, c + 2.05, Z1 + 0.3, Z1 + 3.6, "roller"))
        else:
            ops.append((c - 1.7, c + 1.7, Z1 + 1.0, Z1 + 3.0, "win", 4))
        if variant == "2" and k == 1:                     # 2栋 3F 靠楼梯一侧卷帘门 + 窄窗
            ops.append((a + 0.4, a + 3.4, Z2 + 1.0, Z2 + 3.6, "roller"))
            ops.append((a + 4.0, b - 0.5, Z2 + 1.0, Z2 + 3.0, "win", 2))
        else:
            ops.append((c - 1.7, c + 1.7, Z2 + 1.0, Z2 + 3.0, "win", 4))
    if variant == "1":
        ops.append((0.45, 3.25, 1.2, 2.6, "win", 4))          # 西南楼梯间 1F 窗（招工横幅下）
    else:
        ops.append((0.9, 2.9, 0.0, 2.6, "door_glass", 2))      # 2栋 门廊玻璃门 → 楼梯厅
    ops.append((47.0, 49.4, 0.0, 3.0, "open"))                 # 西北楼梯间入口（敞口）
    for c in ((T + ysw) / 2, (ynw + FD - T) / 2):
        for zz in (Z1 + 1.6, Z2 + 1.6):
            ops.append((c - 0.75, c + 0.75, zz, zz + 1.8, "win", 2))
        ops.append((c - 0.75, c + 0.75, Z3 + 1.2, Z3 + 2.5, "win", 2))
    ops = cad_ops(name, variant, "W", ops)                 # 11-17：有实测门窗就换成图上的
    rf = zone_role(fam, towers=[t_sw, t_nw], accents=[acc_sw, acc_nw], stripes=stripes + head_stripes,
                   bands=bands, z1f=Z1)
    sb = [ysw - 0.35, ysw, ynw, ynw + 0.35]
    fw_.wall(M, T, ysw, 0, HS, ops, rf, sbreaks=sb, zbreaks=zb)
    fw_.wall(M, ysw, ynw, 0, HP, ops, rf, sbreaks=sb, zbreaks=zb)
    fw_.wall(M, ynw, FD - T, 0, HS, ops, rf, sbreaks=sb, zbreaks=zb)
    fill_openings(fw_, M, ops, SM)
    for o in ops:                                          # 1F 窗顶滴水线（现状可见）
        if o[4] == "win" and o[2] < 2 and o[1] - o[0] > 3:
            fw_.box(M, o[0] - 0.25, o[1] + 0.25, o[3] + 0.25, o[3] + 0.35, -0.12, 0.0, "ledge")

    # ---------------- 东立面
    fe = Fac("y", FW, +1)
    ops_e = []
    for k in range(1, 7):
        c = (YB[k] + YB[k + 1]) / 2
        ops_e.append((c - 1.7, c + 1.7, 1.2, 2.9, "win", 4))
        ops_e.append((c - 1.7, c + 1.7, Z1 + 1.0, Z1 + 3.0, "win", 4))
        ops_e.append((c - 1.7, c + 1.7, Z2 + 1.0, Z2 + 3.0, "win", 4))
    ops_e.append((0.6, 3.0, 1.6, 2.8, "louver"))               # 东南电房百叶
    if variant == "1":                                         # 东北角出口卷帘：1栋（26栋）消防图有；2栋（28栋）实拍没有（11-09）
        ops_e.append((46.9, 49.7, 0.0, 3.6, "roller"))
    for zz in (Z1 + 1.0, Z2 + 1.0):
        ops_e.append((0.8, 2.8, zz, zz + 1.8, "win", 2))
        ops_e.append((47.2, 49.2, zz, zz + 1.8, "win", 2))
    ops_e = cad_ops(name, variant, "E", ops_e)
    rf_e = zone_role(fam, stripes=stripes, bands=bands, z1f=Z1)
    fe.wall(M, T, FD - T, 0, HP, ops_e, rf_e, zbreaks=zb)
    fill_openings(fe, M, ops_e, SM)

    # ---------------- 雨水管：现状按实拍位置（白色 PVC），翻新集中到楼梯塔边、刷深灰
    def pipe(fac, mb, s_, top):
        fac.box(mb, s_ - 0.06, s_ + 0.06, 0.12, top, -0.17, -0.05, "pipe")
        fac.box(mb, s_ - 0.09, s_ + 0.09, top - 0.05, top + 0.12, -0.2, -0.02, "pipe")
    for s_ in (ysw + 0.15, YB[3] + 0.5, ynw - 0.15):
        pipe(fw_, A, s_, HP - 0.15)
    for s_ in (ysw + 0.15, YB[5] - 0.5, ynw - 0.15):
        pipe(fe, A, s_, HP - 0.15)
    for s_ in (ysw + 0.15, ynw - 0.15):
        pipe(fw_, R, s_, HP - 0.15)
    for s_ in (ysw + 0.15, YB[4], ynw - 0.15):
        pipe(fe, R, s_, HP - 0.15)

    # ---------------- 南立面
    fs = Fac("x", 0.0, -1)
    ops_s = [(3.6, 5.4, 0.0, 2.4, "door_metal")]
    for c in (4.5,):
        for zz in (Z1 + 1.6, Z2 + 1.6):
            ops_s.append((c - 0.75, c + 0.75, zz, zz + 1.8, "win", 2))
        ops_s.append((c - 0.75, c + 0.75, Z3 + 1.2, Z3 + 2.5, "win", 2))
    for c in (13.5, 22.5):
        if LINK2 and variant == "2" and c == 13.5:       # 11-17：AMR 间南墙按实测图是两扇窗 lx 10.65–12.41、14.15–15.92，东边那扇拆到地面做连廊门洞
            ops_s.append((10.65, 12.41, 1.2, 2.9, "win", 2))
        elif not (LINK and variant == "2" and not LINK2 and c == 22.5):   # 连廊门洞处拆除首层窗（旧 Z 形连廊）
            ops_s.append((c - 1.5, c + 1.5, 1.2, 2.9, "win", 4))
        ops_s.append((c - 1.7, c + 1.7, Z1 + 1.0, Z1 + 3.0, "win", 4))
        ops_s.append((c - 1.7, c + 1.7, Z2 + 1.0, Z2 + 3.0, "win", 4))
    if LINK and variant == "2":                                # 2栋南墙 AGV 门洞（局部坐标 = 世界 x − 2栋原点 x）
        lx0, lx1 = LINK26_X if LINK2 else LINK_X
        ops_s.append((lx0 - ORIGIN["2栋"][0], lx1 - ORIGIN["2栋"][0], 0.0, 3.6, "open"))
    ops_s = cad_ops(name, variant, "S", ops_s)
    rf_s = zone_role(fam, towers=[(0, xsw)], accents=[(xsw - 0.35, xsw)], stripes=stripes + head_stripes,
                     bands=bands, z1f=Z1)
    fs.wall(M, 0, xsw, 0, HS, ops_s, rf_s, sbreaks=[xsw - 0.35], zbreaks=zb)
    fs.wall(M, xsw, FW, 0, HP, ops_s, rf_s, zbreaks=zb)
    fill_openings(fs, M, ops_s, SM)

    # ---------------- 北立面
    fn_ = Fac("x", FD, +1)
    ops_n = []
    for c in (4.5,):
        for zz in (Z1 + 1.6, Z2 + 1.6):
            ops_n.append((c - 0.75, c + 0.75, zz, zz + 1.8, "win", 2))
        ops_n.append((c - 0.75, c + 0.75, Z3 + 1.2, Z3 + 2.5, "win", 2))
    if not (LINK and variant == "1"):                          # 连廊门洞处拆除首层窗
        ops_n.append((14.6, 16.6, 1.2, 2.9, "win", 2))
    for zz in (Z1, Z2):
        ops_n.append((14.6, 16.6, zz + 1.9, zz + 2.9, "win", 2))   # 洗手间高窗
    for zz in (1.2, Z1 + 1.0, Z2 + 1.0):
        ops_n.append((20.8, 24.2, zz, zz + (1.7 if zz < 2 else 2.0), "win", 4))
    if LINK and variant == "1":                                # 1栋北墙 AGV 门洞（1栋局部 x = 世界 x）
        ops_n.append((LINK_X[0], LINK_X[1], 0.0, 3.6, "open"))
    ops_n = cad_ops(name, variant, "N", ops_n)
    rf_n = zone_role(fam, towers=[(0, xnw)], accents=[(xnw - 0.35, xnw)], stripes=stripes + head_stripes,
                     bands=bands, z1f=Z1)
    fn_.wall(M, 0, xnw, 0, HS, ops_n, rf_n, sbreaks=[xnw - 0.35], zbreaks=zb)
    fn_.wall(M, xnw, FW, 0, HP, ops_n, rf_n, zbreaks=zb)
    fill_openings(fn_, M, ops_n, SM)

    # ---------------- 楼梯间出屋面（内侧两面墙）
    rf_t = zone_role(fam, towers=[(-99, 99)], stripes=head_stripes)
    f1 = Fac("x", ysw, +1)
    d1 = [(6.8, 7.9, Z3, Z3 + 2.2, "door_metal")]
    f1.wall(M, T, xsw, Z3, HS, d1, rf_t, zbreaks=zbreaks_of(head_stripes))
    fill_openings(f1, M, d1)
    f2 = Fac("y", xsw, +1)
    w2 = [(1.2, 2.6, Z3 + 1.2, Z3 + 2.4, "win", 2)]
    f2.wall(M, T, ysw - 0.2, Z3, HS, w2, rf_t, zbreaks=zbreaks_of(head_stripes))
    fill_openings(f2, M, w2)
    f3 = Fac("x", ynw, -1)
    d3 = [(6.8, 7.9, Z3, Z3 + 2.2, "door_metal"), (xnw - 2.8, xnw - 1.7, Z3, Z3 + 2.2, "door_metal")]
    f3.wall(M, T, xnw, Z3, HS, d3, rf_t, zbreaks=zbreaks_of(head_stripes))
    fill_openings(f3, M, d3)
    f4 = Fac("y", xnw, +1)
    f4.wall(M, ynw + 0.2, FD - T, Z3, HS, [], rf_t, zbreaks=zbreaks_of(head_stripes))

    # ---------------- 楼板、屋面、压顶
    M.box(T, T, -0.05, FW - T, FD - T, 0.03, "floor_in")
    for zf in (Z1, Z2):
        M.box(T, T, zf - 0.15, FW - T, FD - T, zf, "slab", roles={"+z": "floor_in"})
    M.box(T, T, Z3 - 0.2, FW - T, FD - T, Z3, "slab", roles={"+z": "roof"})
    M.box(T, T, HS - 0.5, xsw - 0.2, ysw - 0.2, HS - 0.3, "slab", roles={"+z": "roof"})
    M.box(T, ynw + 0.2, HS - 0.5, xnw - 0.2, FD - T, HS - 0.3, "slab", roles={"+z": "roof"})
    cop = "coping"
    for (s0, s1, h) in ((0, xsw, HS), (xsw, FW, HP)):
        fs.box(M, s0, s1, h, h + 0.07, -0.04, T + 0.03, cop)
    for (s0, s1, h) in ((0, xnw, HS), (xnw, FW, HP)):
        fn_.box(M, s0, s1, h, h + 0.07, -0.04, T + 0.03, cop)
    for (s0, s1, h) in ((T, ysw, HS), (ysw, ynw, HP), (ynw, FD - T, HS)):
        fw_.box(M, s0, s1, h, h + 0.07, -0.04, T + 0.03, cop)
    fe.box(M, T, FD - T, HP, HP + 0.07, -0.04, T + 0.03, cop)
    f1.box(M, T, xsw, HS, HS + 0.07, -0.03, T + 0.03, cop)
    f2.box(M, T, ysw - 0.2, HS, HS + 0.07, -0.03, T + 0.03, cop)
    f3.box(M, T, xnw, HS, HS + 0.07, -0.03, T + 0.03, cop)
    f4.box(M, ynw + 0.2, FD - T, HS, HS + 0.07, -0.03, T + 0.03, cop)

    # ---------------- 柱、梁（室内，透过窗可见）
    for zf0, zf1 in ((0.0, Z1), (Z1, Z2), (Z2, Z3)):
        top = zf1 - 0.15
        for y in YB[1:-1]:
            for x in XS[1:3]:
                M.box(x - 0.25, y - 0.25, zf0, x + 0.25, y + 0.25, top, "column")
            for x in (T + 0.15, FW - T - 0.15):
                M.box(x - 0.18, y - 0.25, zf0, x + 0.18, y + 0.25, top, "column")
            M.box(T, y - 0.15, top - 0.65, FW - T, y + 0.15, top, "slab")
        for x in XS[1:3]:
            M.box(x - 0.15, T, top - 0.65, x + 0.15, FD - T, top, "slab")
        for k in range(1, 7):
            for fr in (1 / 3, 2 / 3):
                y = YB[k] + (YB[k + 1] - YB[k]) * fr
                M.box(T, y - 0.1, top - 0.45, FW - T, y + 0.1, top, "slab")

    # ---------------- 室内灯管（夜景点亮），避开柱位
    for zf0, zf1 in (() if WEB else ((0.0, Z1), (Z1, Z2), (Z2, Z3))):
        zl = zf1 - 0.15 - 0.72
        y = 2.0
        while y < FD - 1.5:
            for x in (2.2, 5.6, 11.6, 15.0, 20.6, 24.0):
                M.box(x - 0.6, y - 0.06, zl - 0.05, x + 0.6, y + 0.06, zl, "lamp_tube")
            y += 2.4

    # ---------------- 楼梯间、电梯井、洗手间（内墙 + 简化梯段）
    def iwall(x0, y0, x1, y1, z0, z1):
        M.box(x0, y0, z0, x1, y1, z1, "int_wall")

    for zf0, zf1 in ((0.0, Z1), (Z1, Z2), (Z2, Z3)):
        h = zf1 - zf0 - 0.15
        iwall(T, ysw - 0.2, 7.0, ysw, zf0, zf0 + h)            # 西南楼梯间北墙（留门洞）
        iwall(8.6, ysw - 0.2, xsw, ysw, zf0, zf0 + h)
        iwall(xsw - 0.2, T, xsw, ysw - 0.2, zf0, zf0 + h)
        iwall(T, ynw, 7.0, ynw + 0.2, zf0, zf0 + h)            # 西北楼梯间南墙
        iwall(8.6, ynw, xnw, ynw + 0.2, zf0, zf0 + h)
        iwall(L0, ynw + 0.2, L0 + 0.2, FD - T, zf0, zf0 + h)   # 电梯井
        iwall(xnw - 0.2, ynw + 0.2, xnw, FD - T, zf0, zf0 + h)
        if zf0 > 0:
            iwall(WCE - 0.2, ynw + 0.2, WCE, FD - T, zf0, zf0 + h)   # 洗手间
            iwall(xnw, ynw, xnw + 1.4, ynw + 0.2, zf0, zf0 + h)
            iwall(xnw + 2.4, ynw, WCE, ynw + 0.2, zf0, zf0 + h)
        for (ya, yb, xr) in ((T, ysw - 0.2, xsw - 0.2), (ynw + 0.2, FD - T, L0)):
            # 双跑梯：第一跑沿 +x，第二跑沿 -x，休息平台在东端
            n = 14
            rise = (zf1 - zf0) / (2 * n)
            ym = (ya + yb) / 2
            x_start, x_end = 1.4, xr - 1.6
            run = (x_end - x_start) / n
            for i in range(n):
                M.box(x_start + i * run, ya, zf0, x_start + (i + 1) * run, ym - 0.05, zf0 + (i + 1) * rise, "stair")
            M.box(x_end, ya, zf0 + n * rise - 0.2, xr, yb, zf0 + n * rise, "stair")
            for i in range(n):
                M.box(x_end - (i + 1) * run, ym + 0.05, zf0 + n * rise, x_end - i * run, yb,
                      zf0 + n * rise + (i + 1) * rise, "stair")
            M.box(T, ya, zf1 - 0.2, x_start, yb, zf1, "stair")
    # 电梯门
    for zf in (0.0, Z1, Z2):
        lc = (L0 + xnw) / 2
        M.box(lc - 1.2, ynw - 0.05, zf, lc + 1.2, ynw - 0.01, zf + 2.6, "door_metal")

    # ---------------- 雨棚 / 门廊
    def canopy(s0, s1, depth, zc, coll_extra=True):
        fw_.box(M, s0, s1, zc - 0.15, zc, -depth, 0.0, "canopy_soffit", roles={"+z": "roof"})
        fw_.box(M, s0, s1, zc - 0.5, zc + 0.08, -depth - 0.12, -depth, "canopy")
        fw_.box(M, s0, s0 + 0.12, zc - 0.5, zc + 0.08, -depth, 0.0, "canopy")
        fw_.box(M, s1 - 0.12, s1, zc - 0.5, zc + 0.08, -depth, 0.0, "canopy")
        # 翻新：铝板封檐 + 开颜红灯带
        fw_.box(R, s0 - 0.05, s1 + 0.05, zc - 0.62, zc + 0.12, -depth - 0.2, -depth - 0.12, "canopy")
        fw_.box(R, s0 - 0.05, s1 + 0.05, zc - 0.36, zc - 0.29, -depth - 0.215, -depth - 0.2, "accent_light")
        s = s0 + 1.2
        while s < s1 - 0.6:                                  # 雨棚底筒灯
            fw_.box(R, s - 0.1, s + 0.1, zc - 0.17, zc - 0.15, -depth / 2 - 0.1, -depth / 2 + 0.1, "downlight")
            s += 2.4

    if variant == "1":
        canopy(0.0, YB[2], 2.8, 4.7)
    else:
        canopy(YB[1], YB[2], 2.5, 4.6)
    canopy(YB[6], FD, 2.8, 4.7)
    if variant == "2":                                       # 2栋 南端主入口门廊
        ya, yb, dep, zc = -1.09, 5.23, 4.3, 5.0           # 11-17 按实测外墙图：门廊 lx -4.30–0、ly -1.09–5.23
        fw_.box(M, ya, yb, zc - 0.25, zc, -dep, 0.0, "canopy_soffit", roles={"+z": "roof"})
        fw_.box(M, ya, yb, zc - 0.65, zc + 0.05, -dep - 0.12, -dep, "portico_fascia")
        fw_.box(M, ya - 0.12, ya, zc - 0.65, zc + 0.05, -dep - 0.12, 0.0, "portico_fascia")
        fw_.box(M, yb, yb + 0.12, zc - 0.65, zc + 0.05, -dep - 0.12, 0.0, "portico_fascia")
        for yc in (-0.55, 4.35):
            fw_.box(M, yc - 0.32, yc + 0.32, 0.15, zc - 0.25, -dep + 0.15, -dep + 0.79, "portico_pillar")
        fw_.box(M, ya, yb, 0.0, 0.15, -dep - 0.3, 0.0, "step")
        for yc in (0.0, 3.6):                                # 两侧矮花池
            fw_.box(M, yc - 0.6 if yc == 0 else yc, yc if yc == 0 else yc + 0.6, 0.15, 0.6, -2.6, -0.4, "planter")
        # 翻新：门廊柱、檐口整体包深灰铝板，檐口上立开颜标识（另由 sign 函数加）
        fw_.box(R, ya - 0.2, yb + 0.2, zc - 0.75, zc + 0.15, -dep - 0.25, -dep - 0.12, "canopy")
        for yc in (-0.55, 4.35):
            fw_.box(R, yc - 0.36, yc + 0.36, 0.15, zc - 0.25, -dep + 0.11, -dep + 0.83, "canopy")
        fw_.box(R, ya - 0.2, yb + 0.2, zc - 0.72, zc - 0.66, -dep - 0.265, -dep - 0.25, "accent_light")
        for yy in (0.4, 1.9, 3.4):                           # 门廊顶筒灯
            for ww in (-1.2, -2.8):
                fw_.box(R, yy - 0.1, yy + 0.1, zc - 0.27, zc - 0.25, ww - 0.1, ww + 0.1, "downlight")

    # ---------------- 现状招牌 / 标语
    if variant == "1":
        fw_.box(AS, 0.3, 3.4, 3.0, 3.65, -0.03, 0.0, "banner")

    # ---------------- 方案二：柱位白色竖向铝条（压在 2F~3F 整片深灰上）
    R2, R3 = MB(), MB()
    for fac, lines in ((fw_, YB[2:7]), (fe, YB[2:7]), (fs, [XS[2]])):
        for s in lines:
            fac.box(R2, s - 0.22, s + 0.22, Z1 + 0.62, Z3 - 0.82, -0.32, 0.0, "fin")
    # ---------------- 方案三：2F 以上每扇窗 / 卷帘门加深灰窗套
    e, dd = 0.22, -0.16
    for fac, ol in ((fw_, ops), (fe, ops_e), (fs, ops_s), (fn_, ops_n)):
        for o in ol:
            s0, s1, z0, z1, kind = o[:5]
            if kind in ("win", "roller") and z0 > Z1:
                fac.box(R3, s0 - e, s1 + e, z1, z1 + e, dd, 0.0, "surround")
                fac.box(R3, s0 - e, s1 + e, z0 - e, z0, dd, 0.0, "surround")
                fac.box(R3, s0 - e, s0, z0, z1, dd, 0.0, "surround")
                fac.box(R3, s1, s1 + e, z0, z1, dd, 0.0, "surround")
    return M, A, R, R2, R3, AS


# =============================================================================== 宿舍
def dormitory(colls):
    M, A, R = MB(), MB(), MB()
    fam = "d"
    stripes = []
    for zf in ZD[2:]:
        stripes += [(zf - 0.4, zf - 0.28, "w"), (zf - 0.28, zf - 0.22, "b")]
    stripes += [(DHP - 0.55, DHP - 0.43, "w"), (DHP - 0.43, DHP - 0.37, "b")]
    pairs = [(c - 3.15, c + 3.15) for c in PC]
    zb = zbreaks_of(stripes, (), 0.5, ZD[1]) + [ZD[1], ZD[5]]
    rf = zone_role(fam, stripes=stripes, base=0.5, z1f=ZD[1], pairs=pairs, pair_z=(ZD[1], ZD[5]))
    sb = [v for p in pairs for v in p]

    # 东立面（朝平台 / 1栋）
    fe = Fac("y", DW, +1)
    ops = []
    for s in (4.2, 12.5, 21.2, 29.5):
        ops.append((s - 1.2, s + 1.2, 0.0, 2.7, "roller"))
    for s in (8.4, 16.85, 25.3):
        ops.append((s - 1.2, s + 1.2, 1.0, 2.5, "win", 3))
    recesses = []
    for i, zf in enumerate(ZD[1:5]):
        for c in PC:
            if i == 1:          # 3F：大窗
                ops.append((c - 2.6, c - 0.45, zf + 0.95, zf + 2.45, "win", 3))
                ops.append((c + 0.45, c + 2.6, zf + 0.95, zf + 2.45, "win", 3))
            else:               # 2F、4F、5F：内凹阳台
                for (a, b) in ((c - 2.75, c - 0.3), (c + 0.3, c + 2.75)):
                    ops.append((a, b, zf + 1.0, zf + 2.75, "open"))
                    recesses.append((a, b, zf))
            for sc in (c - 3.55, c + 3.55):
                ops.append((sc - 0.38, sc + 0.38, zf + 1.25, zf + 2.45, "win", 1))
        for sc in (2.2, 31.5):
            ops.append((sc - 0.75, sc + 0.75, zf + 1.0, zf + 2.4, "win", 2))
    fe.wall(M, T, DD - T, 0, DHP, ops, rf, sbreaks=sb, zbreaks=zb)
    fill_openings(fe, M, ops)

    # 阳台凹口：后墙（门 + 窗）、侧墙
    for (a, b, zf) in recesses:
        fb = Fac("y", DW - 1.5, +1)
        dops = [(a + 0.3, a + 1.2, zf, zf + 2.1, "door_metal"), (a + 1.5, b - 0.25, zf + 1.0, zf + 2.2, "win", 2)]
        fb.wall(M, a, b, zf, zf + 2.85, dops, lambda s, z: "recess", t=0.15)
        fill_openings(fb, M, dops)
        M.box(DW - 1.5, a - 0.12, zf, DW - T, a, zf + 3.0, "recess")
        M.box(DW - 1.5, b, zf, DW - T, b + 0.12, zf + 3.0, "recess")

    # 西立面（背面，朝道路）
    fw_ = Fac("y", 0.0, -1)
    ops_w = []
    for k in range(10):
        sc = 1.69 + 3.37 * k
        if k == 4:
            ops_w.append((sc - 0.8, sc + 0.8, 0.0, 2.5, "door_metal"))
        else:
            ops_w.append((sc - 0.9, sc + 0.9, 1.0, 2.4, "win", 2))
        for zf in ZD[1:5]:
            ops_w.append((sc - 0.75, sc + 0.75, zf + 1.0, zf + 2.4, "win", 2))
    fw_.wall(M, T, DD - T, 0, DHP, ops_w, zone_role(fam, stripes=stripes, base=0.5, z1f=ZD[1]), zbreaks=zb)
    fill_openings(fw_, M, ops_w)
    # 南、北山墙
    surr = [(fe, ops), (fw_, ops_w)]
    for fac, s_ in ((Fac("x", 0.0, -1), 0), (Fac("x", DD, +1), 1)):
        ops_g = [(8.0, 9.6, 0.0, 2.5, "door_metal")]
        surr.append((fac, ops_g))
        for zf in ZD[1:5]:
            ops_g.append((8.0, 9.5, zf + 1.0, zf + 2.4, "win", 2))
            ops_g.append((2.0, 2.8, zf + 1.3, zf + 2.3, "win", 1))
        fac.wall(M, 0, DW, 0, DHP, ops_g, zone_role(fam, stripes=stripes, base=0.5, z1f=ZD[1]), zbreaks=zb)
        fill_openings(fac, M, ops_g)
        fac.box(M, 0, DW, DHP, DHP + 0.07, -0.04, T + 0.03, "coping")
    fe.box(M, T, DD - T, DHP, DHP + 0.07, -0.04, T + 0.03, "coping")
    fw_.box(M, T, DD - T, DHP, DHP + 0.07, -0.04, T + 0.03, "coping")

    # 楼板、隔墙
    M.box(T, T, -0.05, DW - T, DD - T, 0.03, "floor_in")
    for zf in ZD[1:5]:
        M.box(T, T, zf - 0.15, DW - T, DD - T, zf, "slab", roles={"+z": "floor_in"})
        for k in range(1, 10):
            y = 3.37 * k
            M.box(T, y - 0.06, zf, DW - 1.5, y + 0.06, zf + 2.85, "int_wall")
        M.box(5.0, T, zf, 5.12, DD - T, zf + 2.85, "int_wall")
        M.box(6.5, T, zf, 6.62, DD - T, zf + 2.85, "int_wall")
    M.box(T, T, ZD[5] - 0.2, DW - T, DD - T, ZD[5], "slab", roles={"+z": "roof"})
    # 房间吸顶灯（夜景约七成点亮）、一层食堂灯管
    rng = random.Random(11)
    for zf in ([] if WEB else ZD[1:5]):
        for k in range(10):
            yc = 1.69 + 3.37 * k
            for xc in (2.6, 8.4):
                role = "lamp_tube" if rng.random() < 0.7 else "lamp_off"
                M.box(xc - 0.3, yc - 0.3, zf + 2.78, xc + 0.3, yc + 0.3, zf + 2.83, role)
    for k in range(0 if WEB else 10):
        yc = 1.69 + 3.37 * k
        for xc in (3.0, 8.5):
            M.box(xc - 0.6, yc - 0.06, 3.2, xc + 0.6, yc + 0.06, 3.25, "lamp_tube")
    # 出屋面楼梯间 / 水箱间
    for (x0, y0, x1, y1, h) in ((5.0, 0.0, DW, 5.5, 19.0), (3.5, 18.0, 9.5, 24.4, 18.0), (5.0, 30.2, DW, DD, 18.6)):
        # 与外墙同面的部分内收 3 cm，避免和女儿墙外皮重面闪烁；不要底面（埋在屋面里，也不计面积）
        M.box(x0, max(y0, 0.03), ZD[5], min(x1, DW - 0.03), min(y1, DD - 0.03), h, "d/head/wall",
              roles={"+z": "roof"}, skip=("-z",))
        M.box(x0 - 0.04, y0 - 0.04, h, x1 + 0.04, y1 + 0.04, h + 0.07, "coping")
    for (x0, y0, x1, y1, h) in ((5.0, 0.0, DW, 5.5, 19.0), (5.0, 30.2, DW, DD, 18.6)):
        f = Fac("y", DW, +1)
        yc = (y0 + y1) / 2
        window(f, M, yc - 0.6, yc + 0.6, h - 2.3, h - 1.1, cols=2, rows=1, inset=-0.02)
    for xc in (5.0, 7.6):                                   # 不锈钢水箱
        M.box(xc - 0.9, 19.0, 18.0, xc + 0.9, 21.6, 19.6, "stainless")
    # 方案三：2F 以上窗洞、阳台洞口加深灰窗套
    R3 = MB()
    e, dd = 0.15, -0.12
    for fac, ol in surr:
        for o in ol:
            s0, s1, z0, z1, kind = o[:5]
            if kind in ("win", "open") and z0 > ZD[1]:
                fac.box(R3, s0 - e, s1 + e, z1, z1 + e, dd, 0.0, "surround")
                fac.box(R3, s0 - e, s1 + e, z0 - e, z0, dd, 0.0, "surround")
                fac.box(R3, s0 - e, s0, z0, z1, dd, 0.0, "surround")
                fac.box(R3, s1, s1 + e, z0, z1, dd, 0.0, "surround")
    return M, A, R, R3


# =============================================================================== 平台（宿舍前钢柱雨棚）
def platform():
    M, A, R = MB(), MB(), MB()
    M.box(0.0, 0.0, 3.35, DW, DD, 3.6, "plat_slab", roles={"+z": "deck"})
    M.box(DW - 0.25, 0.0, 3.05, DW + 0.05, DD, 3.35, "steel")
    M.box(0.0, -0.05, 3.05, DW + 0.05, 0.25, 3.35, "steel")
    M.box(0.0, DD - 0.25, 3.05, DW + 0.05, DD + 0.05, 3.35, "steel")
    ys = [0.3 + (DD - 0.6) * k / 8 for k in range(9)]
    for y in ys:
        M.box(DW - 0.35, y - 0.1, 0.0, DW - 0.15, y + 0.1, 3.05, "steel")
        M.box(0.0, y - 0.07, 3.12, DW - 0.25, y + 0.07, 3.35, "steel")
    for y in (8.6, 16.85, 25.1):
        M.box(0.0, y - 0.1, 0.0, 8.5, y + 0.1, 3.35, "d//wall")
    # 翻新：檐口铝板 + 红色灯带、钢柱刷深灰（材质切换）、屋面加栏杆和花池做宿舍二层屋顶花园
    R.box(DW + 0.05, -0.1, 2.95, DW + 0.12, DD + 0.1, 3.75, "canopy")
    R.box(DW + 0.12, -0.1, 3.3, DW + 0.135, DD + 0.1, 3.37, "accent_light")
    for (x0, y0, x1, y1) in ((-0.1, -0.12, DW + 0.12, -0.05), (-0.1, DD + 0.05, DW + 0.12, DD + 0.12)):
        R.box(x0, y0, 2.95, x1, y1, 3.75, "canopy")
    rail_x = DW - 0.3
    n = int(DD / 1.5)
    for k in range(n + 1):
        y = DD * k / n
        R.box(rail_x - 0.03, y - 0.03, 3.6, rail_x + 0.03, y + 0.03, 4.7, "railing")
    R.box(rail_x - 0.04, 0.0, 4.66, rail_x + 0.04, DD, 4.74, "railing")
    R.box(rail_x - 0.01, 0.0, 3.75, rail_x + 0.01, DD, 4.6, "glass_rail")
    for y0 in (0.3, DD - 0.3):
        R.box(1.5, y0 - 0.03, 3.6, rail_x, y0 + 0.03, 4.7, "railing")
    rng = random.Random(3)
    for y in (4.2, 12.5, 21.2, 29.5):
        R.box(rail_x - 1.6, y - 1.6, 3.6, rail_x - 0.4, y + 1.6, 4.05, "planter")
        R.box(rail_x - 1.5, y - 1.5, 4.05, rail_x - 0.5, y + 1.5, 4.15, "soil")
        for k in range(5):                                   # 花池灌木
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rng.uniform(0.35, 0.5))
            vs = [tuple(v.co) for v in bm.verts]
            fs = [tuple(v.index for v in f.verts) for f in bm.faces]
            bm.free()
            R.mesh(vs, fs, "leaf", off=(rail_x - 1.0 + rng.uniform(-0.2, 0.2), y - 1.1 + k * 0.55, 4.35))
        for yb in (y - 3.6, y + 2.4):                        # 木座椅
            if 0.8 < yb < DD - 2.0:
                R.box(rail_x - 1.5, yb, 3.6, rail_x - 0.9, yb + 1.6, 4.05, "planter")
                R.box(rail_x - 1.55, yb - 0.05, 4.05, rail_x - 0.85, yb + 1.65, 4.1, "wood")
    return M, A, R


# =============================================================================== 货仓部平房、门卫、大门
def small_building(M, x0, y0, x1, y1, h, ops_by_side, fam="w"):
    """x0..x1, y0..y1 外轮廓；ops_by_side: {'E': [...], 'W': [...], 'S': [...], 'N': [...]}（各自沿轴绝对坐标）"""
    rf = zone_role(fam, base=0.45)
    zb = [0.45]
    sides = {
        "W": (Fac("y", x0, -1), y0 + T, y1 - T), "E": (Fac("y", x1, +1), y0 + T, y1 - T),
        "S": (Fac("x", y0, -1), x0, x1), "N": (Fac("x", y1, +1), x0, x1),
    }
    for k, (fac, a, b) in sides.items():
        ops = ops_by_side.get(k, [])
        fac.wall(M, a, b, 0, h, ops, rf, zbreaks=zb)
        fill_openings(fac, M, ops)
        fac.box(M, a, b, h, h + 0.07, -0.04, T + 0.03, "coping")
    M.box(x0 + T, y0 + T, h - 0.5, x1 - T, y1 - T, h - 0.3, "slab", roles={"+z": "roof"})
    M.box(x0 + T, y0 + T, -0.05, x1 - T, y1 - T, 0.03, "floor_in")
    zl = h - 0.56
    x = x0 + 1.5
    while x < x1 - 1.0 and not WEB:
        y = y0 + 1.4
        while y < y1 - 0.9:
            M.box(x - 0.6, y - 0.06, zl - 0.05, x + 0.6, y + 0.06, zl, "lamp_tube")
            y += 2.5
        x += 3.0



def outbuildings(M, A, R):
    """11-19 按装修公司实测图加的楼外小房子（世界坐标 = 楼局部 + 原点；26栋 = 1栋 (0, -30)，28栋 = 2栋 (0, 30)）。
    高度图上只有 28栋东侧北间「原顶 4.6」，其余按 3.0–3.5 m 估；电房、保安亭图上没画门，模型里也不开。"""
    def sb(x0, y0, x1, y1, h, ops=None):
        COLLIDE.append(("all", x0, y0, x1, y1))
        small_building(M, x0, y0, x1, y1, h, ops or {})
    # ---- 26栋（1栋）东侧：南头电房（3.50 × 9.12），北面一长条
    sb(29.55, -26.46, 33.05, -17.34, 3.5)
    if LINK:                                     # 生产布局（规划）：装修方案的「仓库 130 ㎡」（3.50 × 38.48），西墙两樘 1.8 m 双开门
        sb(29.55, -17.34, 33.05, 21.14, 3.5, {"W": [(-8.36, -6.56, 0.0, 2.2, "door_metal"), (17.33, 19.13, 0.0, 2.2, "door_metal")]})
    else:                                        # 现状：电房北边只有一间 3.50 × 5.48 的小房（地面抬高 240），西墙 0.8 m 门洞
        sb(29.55, -17.34, 33.05, -11.86, 3.0, {"W": [(-15.0, -14.2, 0.0, 2.1, "door_metal")]})
    # ---- 26栋北侧室外厕所（8 个厕位，11.00 × 1.80，后墙贴 ly 54.94 那条线），南墙 8 樘 0.75 m 门
    xs = (22.444, 23.781, 25.119, 26.456, 27.794, 29.131, 30.469, 31.806)
    sb(22.05, 23.14, 33.05, 24.94, 2.8, {"S": [(x, x + 0.75, 0.0, 2.0, "door_metal") for x in xs]})
    for x in (23.5, 24.84, 26.17, 27.5, 28.84, 30.17, 31.5):          # 厕位隔断
        M.box(x - 0.025, 23.34, 0.0, x + 0.025, 24.74, 2.0, "int_wall")
    # ---- 28栋（2栋）：西院墙内侧保安亭（3.67 × 3.89，在大门北边），东南角外两间小房（贴东院墙）
    sb(-22.25, 62.80, -18.58, 66.69, 3.0)
    if LINK:                                     # 11-19g 生产布局（规划）：北间作化学品仓（仓储系统 CHEM28），西墙门洞装常闭甲级防火门（双扇 1.8 m）；柜子、洗眼器由布局脚本 / 网页画
        sb(28.31, 34.28, 32.54, 38.58, 4.9, {"W": [(35.63, 37.43, 0.0, 2.4, "door_metal")]})
    else:                                        # 现状：北间，原顶 4.6，西墙 1.8 m 门洞
        sb(28.31, 34.28, 32.54, 38.58, 4.9, {"W": [(35.63, 37.43, 0.0, 2.4, "open")]})
    sb(28.31, 26.03, 32.54, 34.28, 4.9, {"S": [(28.66, 32.54, 0.0, 3.0, "open")]})      # 南间：南边图上只有单线，按敞开


def site():
    M, A, R = MB(), MB(), MB()
    # ---- 地面
    M.box(-3000, -3000, -0.3, 3000, 3000, -0.02, "ground_far")
    context(M)
    # 11-19 按实测图：1栋（26栋）院子东边到 x 33.05；2栋（28栋）院子 x -22.35 ~ 32.64、北边界就是楼北墙（y 79.07）
    M.box(-40.0, -38.0, -0.02, 33.05, 25.0, 0.0, "yard")
    M.box(-22.35, 25.0, -0.02, 32.64, 79.07, 0.0, "yard")
    M.box(-40.2, 25.0, -0.02, -22.35, 88.0, 0.0, "yard")      # 2栋院子西墙外的空地（原来在院子里）
    M.box(-68.0, -220, -0.02, -44.0, 300, 0.0, "asphalt")
    M.box(-44.0, -220, 0.0, -40.0, 300, 0.15, "paving")
    M.box(-72.0, -220, 0.0, -68.0, 300, 0.15, "paving")
    for k in range(-40, 60):                                     # 车道线
        y = k * 6.0
        for x in (-62.0, -50.0):
            M.box(x - 0.08, y, 0.0, x + 0.08, y + 3.0, 0.012, "line_white")
    M.box(-56.15, -220, 0.0, -55.85, 300, 0.25, "curb")
    COLLIDE.append(("all", -56.15, -220, -55.85, 300))
    for k in range(-110, 150):                                   # 中央隔离栏
        y = k * 2.0
        M.box(-56.04, y - 0.03, 0.25, -55.96, y + 0.03, 1.1, "stainless")
    M.box(-56.03, -220, 1.0, -55.97, 300, 1.06, "stainless")
    M.box(-56.03, -220, 0.55, -55.97, 300, 0.6, "stainless")
    # 远处对面地块（空地 + 低矮围墙，不做具体建筑）
    M.box(-140, -220, 0.0, -72.0, 300, 0.02, "ground_far")
    # ---- 1栋 院子 停车线（现状黄、翻新白）
    for k in range(12):
        y = -14.0 + k * 2.6
        A.box(-13.0, y - 0.06, 0.0, -8.0, y + 0.06, 0.012, "line_yellow")
        R.box(-13.0, y - 0.06, 0.0, -8.0, y + 0.06, 0.012, "line_white")
    A.box(-8.06, -14.0, 0.0, -7.94, 14.6, 0.012, "line_yellow")
    R.box(-8.06, -14.0, 0.0, -7.94, 14.6, 0.012, "line_white")
    # 2栋 沿立面停车位 + 花池（现状杂草 / 翻新绿篱）
    # 11-12 生产布局（LINK）：西墙南端的门洞重新打开做出库门（28栋局部 ly 5.07–9.27 = y 35.07–39.27），门前的花池和头两格车位去掉，货车在门外装卸
    HY0 = 39.6 if LINK else 36.5
    D2 = ORIGIN["2栋"][0] + 2.0                  # 11-17：2栋西墙从 x -2 挪到 0，贴着它的车位、花池、护栏一起挪
    for k in range(2 if LINK else 0, 17):
        y = 37.0 + k * 2.6
        A.box(-7.6 + D2, y - 0.06, 0.0, -3.2 + D2, y + 0.06, 0.012, "line_yellow")
        R.box(-7.6 + D2, y - 0.06, 0.0, -3.2 + D2, y + 0.06, 0.012, "line_white")
    M.box(-3.2 + D2, HY0, 0.0, -2.0 + D2, 79.0, 0.3, "curb")
    A.box(-3.1 + D2, HY0 + 0.1, 0.3, -2.1 + D2, 78.9, 0.55, "weeds")
    R.box(-3.1 + D2, HY0 + 0.1, 0.3, -2.1 + D2, 78.9, 0.9, "hedge")
    if LINK:                                     # 11-12 南端重排：门廊（人进楼梯厅）和西南门外货车倒车位之间加一道护栏，人、车分开
        for k in range(6):
            M.box(-6.44 + D2 + k * 0.85, 35.31, 0.0, -6.36 + D2 + k * 0.85, 35.39, 1.05, "stainless")
        for z in (0.5, 1.0):
            M.box(-6.4 + D2, 35.32, z, -2.15 + D2, 35.38, z + 0.06, "stainless")
        COLLIDE.append(("all", -6.45 + D2, 35.25, -2.1 + D2, 35.45))
    # 1栋 西立面花带（翻新新增）
    for (y0, y1) in ((-19.0, -1.2), (2.8, 9.0)):
        R.box(-1.4, y0, 0.0, -0.2, y1, 0.35, "curb")
        R.box(-1.3, y0 + 0.1, 0.35, -0.3, y1 - 0.1, 0.95, "hedge")
    # ---- 围墙
    def bwall(x0, y0, x1, y1, h=2.4):
        COLLIDE.append(("all", x0, y0, x1, y1))
        M.box(x0, y0, 0.0, x1, y1, h, "b//wall", skip=("-z", "+z"))    # 顶面在压顶下、底面贴地
        M.box(x0 - 0.05, y0 - 0.05, h, x1 + 0.05, y1 + 0.05, h + 0.08, "coping")
    bwall(-40.12, -38.0, -39.88, -34.6)          # 1栋 西墙（大门 -34.6 ~ -25.4）
    bwall(-40.12, -25.4, -39.88, 26.0)
    bwall(-40.12, -38.12, 33.05, -37.88)         # 南墙（11-19 东头接到实测东院墙；实测图只在楼后画了一段南边界 y -35.1，西半边没画，南墙仍按照片）
    bwall(32.85, -38.0, 33.05, YARD_Y[0])        # 东墙：11-19 按实测图 lx 33.05（线 = 外皮；此前 x 31），仓库、电房东墙贴着它
    if LINK2:                                    # 11-17「中间那个外墙要完完全全的拆除」：两栋之间的院墙整道拆掉，只留西头一小段接 2栋西围墙
        bwall(-40.0, YARD_Y[0], -22.25, YARD_Y[1])
    elif LINK:                                   # 两院之间围墙在连廊处开口（旧 Z 形连廊）
        bwall(-40.0, YARD_Y[0], YARD_GAP[0], YARD_Y[1])
        bwall(YARD_GAP[1], YARD_Y[0], 32.74, YARD_Y[1])
    else:
        bwall(-40.0, YARD_Y[0], 32.74, YARD_Y[1])    # 两院之间（实测：28栋南院墙，内皮离 28栋南墙 4.89 m）
    # 2栋（28栋）院墙：11-19 按实测外墙平面图（28栋局部 + 原点 (0, 30)），墙厚 0.20；大门 y 52.15–60.82（净宽 8.67），门柱 0.81 见方
    bwall(-22.45, YARD_Y[1], -22.25, 51.34)      # 西墙南段（到南门柱）
    bwall(-22.45, 61.63, -22.25, 79.07)          # 西墙北段（从北门柱起）
    bwall(-22.45, 78.87, 0.0, 79.07)             # 北墙西段：外皮和楼北墙外皮齐平，接楼西北角
    bwall(26.69, 78.87, 31.69, 79.07)            # 北墙东段：接楼东北角
    bwall(31.49, 64.98, 31.69, 79.07, 2.14)      # 东墙北段（图上「LD:2140」，按墙高）
    bwall(31.49, 64.88, 32.74, 65.08, 2.14)      # 东墙折角：往西收 1.05 m
    bwall(32.54, 25.0, 32.74, 64.98, 2.5)        # 东墙南段（图上「LD:2500」，按墙高）
    # ---- 大门（1栋）：门柱 + 伸缩门；门卫
    COLLIDE.extend([("all", -40.6, -35.2, -39.4, -34.0), ("all", -40.6, -26.0, -39.4, -24.8),
                    ("all", -40.4, -28.5, -39.6, -25.6), ("all", -39.6, -37.6, -36.2, -34.8),
                    ("all", -22.58, 51.34, -21.77, 52.15), ("all", -22.58, 60.82, -21.77, 61.63),
                    ("all", -22.45, 58.4, -22.25, 60.82),
                    ("all", -13.2, -19.2, -11.9, -14.3)])
    for yc in (-34.6, -25.4):
        M.box(-40.6, yc - 0.6, 0.0, -39.4, yc + 0.6, 3.4, "gate_pillar")
        M.box(-40.7, yc - 0.7, 3.4, -39.3, yc + 0.7, 3.6, "gate_pillar")
        A.box(-40.15, yc - 0.15, 3.6, -39.85, yc + 0.15, 3.95, "lamp")
    for k in range(14):                                           # 伸缩门收在北柱旁
        y = -26.2 - k * 0.16
        M.box(-40.05, y - 0.03, 0.08, -39.95, y + 0.03, 1.7, "stainless")
    M.box(-40.1, -28.5, 1.62, -39.9, -26.0, 1.72, "stainless")
    M.box(-40.4, -26.0, 0.0, -39.6, -25.6, 1.8, "stainless")
    small_building(M, -39.6, -37.6, -36.2, -34.8, 3.0,
                   {"E": [(-36.8, -35.8, 0.0, 2.2, "door_metal")], "N": [(-38.9, -37.2, 1.0, 2.1, "win", 2)],
                    "W": [(-37.2, -35.6, 1.0, 2.1, "win", 2)]})
    M.box(-39.9, -37.9, 2.85, -35.9, -34.5, 3.05, "coping")
    # 2栋 大门：11-19 按实测图——西院墙 x -22.35 上，门柱 0.81 见方（y 51.34–52.15、60.82–61.63），中间 8.67 m 伸缩门（收在北柱旁）
    for (y0, y1) in ((51.34, 52.15), (60.82, 61.63)):
        M.box(-22.58, y0, 0.0, -21.77, y1, 3.2, "portico_pillar")
        M.box(-22.68, y0 - 0.1, 3.2, -21.67, y1 + 0.1, 3.35, "portico_pillar")
        M.box(-22.28, (y0 + y1) / 2 - 0.2, 3.35, -22.08, (y0 + y1) / 2 + 0.2, 3.75, "lamp")
    for k in range(14):
        y = 60.7 - k * 0.16
        M.box(-22.4, y - 0.03, 0.08, -22.3, y + 0.03, 1.7, "stainless")
    outbuildings(M, A, R)
    # ---- 路灯（G107 人行道，现状已有）
    for y in range(-105, 160, 30):
        COLLIDE.append(("all", -41.5, y - 0.2, -41.14, y + 0.2))
        M.box(-41.4, y - 0.08, 0.15, -41.24, y + 0.08, 9.0, "lamp_pole")
        M.box(-43.2, y - 0.05, 8.8, -41.3, y + 0.05, 8.9, "lamp_pole")
        M.box(-43.6, y - 0.18, 8.62, -42.8, y + 0.18, 8.8, "lamp_head")
        NIGHT_LIGHTS.append(("POINT", (-43.2, y, 8.4), 900, None))
    # ---- 翻新：庭院灯（两个院子 + 大门内）
    for (x, y) in ((-7.2, -22.0), (-7.2, -4.0), (-7.2, 14.0), (-34.0, -30.0),
                   (-9.5, 40.0), (-9.5, 58.0), (-9.5, 76.0), (-15.0, 45.0)):   # 11-19：2栋院子西墙挪到 x -22.35，原来 (-28, 45) 那盏挪进院子
        COLLIDE.append(("reno", x - 0.2, y - 0.2, x + 0.2, y + 0.2))
        R.box(x - 0.06, y - 0.06, 0.0, x + 0.06, y + 0.06, 4.2, "lamp_pole")
        R.box(x - 0.22, y - 0.22, 4.2, x + 0.22, y + 0.22, 4.5, "lamp_head")
        NIGHT_LIGHTS.append(("POINT", (x, y, 3.95), 160, None))
    # ---- 翻新：大门北侧开颜标识墙（深灰石材，标识朝 G107），底部红色灯带
    COLLIDE.append(("reno", -40.5, -24.8, -39.7, -16.6))
    R.box(-40.5, -24.8, 0.0, -39.7, -16.6, 3.0, "stone_dark")
    R.box(-40.58, -24.88, 3.0, -39.62, -16.52, 3.08, "railing")
    R.box(-40.52, -24.8, 0.22, -40.5, -16.6, 0.28, "accent_light")
    for y in (-23.0, -18.4):
        NIGHT_LIGHTS.append(("SPOT", (-41.7, y, 0.25), 250, (0.55, 0.0, 1.0)))
    # ---- 翻新：楼梯塔洗墙灯（夜景）
    for (x, y) in ((-1.4, -28.2), (-1.4, 18.2), (-3.4, 78.2)):
        NIGHT_LIGHTS.append(("SPOT", (x, y, 0.3), 1200, (0.18, 0.0, 1.0)))
    # ---- 旗杆（货仓部东侧）
    for k, col in enumerate(("flag_red", "flag_white", "flag_white")):
        y = -18.5 + k * 1.6
        M.box(-12.6, y - 0.05, 0.0, -12.5, y + 0.05, 9.0, "stainless")
        M.box(-12.58, y + 0.05, 7.6, -12.52, y + 1.9, 8.85, col)
    M.box(-13.2, -19.2, 0.0, -11.9, -14.3, 0.25, "step")
    # ---- 树
    rng = random.Random(7)
    trees = [(-42.0, y) for y in range(-110, 160, 9) if not -38 <= y <= -13 and not (LINK and 53 <= y <= 67)]   # 大门、标识墙前不种；11-12 生产布局：28栋大门（y 55.4–64.6）前也不种，货车要进出
    trees += [(-70.0, y) for y in range(-105, 160, 11)]
    trees += [(-30.0, 82.0), (-26.0, 84.5), (-31.5, 74.0), (24.0, 84.0), (16.0, 85.0), (34.0, -20.0),
              (34.5, -5.0), (35.0, 10.0),
              (6.0, -36.3), (36.0, 40.0), (35.5, 60.0)]
    for (x, y) in trees:
        COLLIDE.append(("all", x - 0.3, y - 0.3, x + 0.3, y + 0.3))
        tree(M, x, y, rng)
    return M, A, R


def context(M):
    """周边建筑白模（照片里看到的邻厂、对面住宅楼，只做体量）。"""
    blocks = [
        (-30, -64, 22, -44, 14.0), (26, -64, 60, -44, 12.0), (-28, -100, 30, -72, 18.0),
        (38, -34, 66, 22, 13.0), (38, 30, 66, 84, 13.0), (74, -40, 104, 40, 22.0),
        (-28, 96, 24, 118, 8.0), (-100, -70, -78, 0, 12.0), (-100, 12, -80, 60, 15.0),
        (-104, 72, -84, 92, 52.0), (-104, 102, -84, 122, 58.0), (-8, 128, 14, 148, 56.0),
        (24, 120, 44, 140, 50.0), (-150, -40, -128, -18, 60.0), (-150, -4, -128, 18, 54.0),
        (60, 96, 96, 130, 16.0), (-60, 150, -30, 175, 40.0), (100, 60, 130, 95, 30.0),
    ]
    for (x0, y0, x1, y1, h) in blocks:
        COLLIDE.append(("all", x0, y0, x1, y1))
        M.box(x0, y0, 0.0, x1, y1, h, "context")


def tree(M, x, y, rng):
    h = rng.uniform(6.5, 9.5)
    n = 8
    rb, rt = 0.17, 0.1
    vs = [(x + rb * math.cos(2 * math.pi * i / n), y + rb * math.sin(2 * math.pi * i / n), 0.0) for i in range(n)]
    vs += [(x + rt * math.cos(2 * math.pi * i / n), y + rt * math.sin(2 * math.pi * i / n), h * 0.7) for i in range(n)]
    M.mesh(vs, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "trunk")
    ph = [rng.uniform(0, 6.3) for _ in range(6)]
    for k in range(3 if WEB else 6):
        r = rng.uniform(1.1, 1.9) * (1.15 if WEB else 1.0)
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.3, 1.4) if k else 0.0
        cx, cy = x + rr * math.cos(a), y + rr * math.sin(a)
        cz = h * rng.uniform(0.66, 0.92)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1 if WEB else 3, radius=r)
        for v in bm.verts:
            c = v.co
            f = 1.0 + 0.13 * math.sin(3.1 * c.x + ph[0]) * math.cos(2.7 * c.y + ph[1])                 + 0.1 * math.sin(4.3 * c.z + ph[2]) + rng.uniform(-0.04, 0.04)
            v.co = Vector((c.x * f, c.y * f, c.z * f * 0.82))
        verts = [tuple(v.co) for v in bm.verts]
        faces = [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
        M.mesh(verts, faces, "leaf", off=(cx, cy, cz))


# =============================================================================== 文字 / 标识
FONTS = {}


def font(key):
    paths = {"cn": r"C:\Windows\Fonts\simhei.ttf", "cnb": r"C:\Windows\Fonts\msyhbd.ttc",
             "lat": r"C:\Windows\Fonts\GOTHIC.TTF", "latb": r"C:\Windows\Fonts\GOTHICB.TTF"}
    if key not in FONTS:
        try:
            FONTS[key] = bpy.data.fonts.load(paths[key], check_existing=True)
        except Exception:
            FONTS[key] = None
    return FONTS[key]


def text(coll, body, size, role, fkey="cn", extrude=0.04, align="CENTER", name=None):
    cu = bpy.data.curves.new(name or ("字_" + body), "FONT")
    cu.body = body
    f = font(fkey)
    if f:
        cu.font = f
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    ob = bpy.data.objects.new(name or ("字_" + body), cu)
    ob["roles"] = json.dumps([role], ensure_ascii=False)
    cu.materials.append(None)
    coll.objects.link(ob)
    return ob


def place(ob, origin, facing, u, z, off=0.0):
    """把文字放到立面上：origin=(x, y) 为立面上 u=0 的点；facing ∈ -x/+x/-y/+y；u 为阅读方向坐标。"""
    x0, y0 = origin
    if facing == "-x":
        ob.location = (x0 - off, y0 - u, z)
        ob.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    elif facing == "+x":
        ob.location = (x0 + off, y0 + u, z)
        ob.rotation_euler = (math.pi / 2, 0, math.pi / 2)
    elif facing == "-y":
        ob.location = (x0 + u, y0 - off, z)
        ob.rotation_euler = (math.pi / 2, 0, 0)
    else:
        ob.location = (x0 - u, y0 + off, z)
        ob.rotation_euler = (math.pi / 2, 0, math.pi)


def fpt(origin, facing, u, z, d):
    """立面贴字坐标 → 世界坐标；d 为离墙面向外的距离。"""
    x0, y0 = origin
    return {"-x": (x0 - d, y0 - u, z), "+x": (x0 + d, y0 + u, z),
            "-y": (x0 + u, y0 - d, z), "+y": (x0 - u, y0 + d, z)}[facing]


def k_mark(coll, origin, facing, uc, zc, size, ext=None, off0=0.02):
    """开颜 K 标：红色 K + 白色横纹切成条纹（按官网 LOGO 造型）。返回宽度。off0：离墙距离（喷涂时很小）。"""
    ext = ext if ext is not None else 0.04 * size
    k = text(coll, "K", size, "logo_red", "latb", ext, name="标识_K")
    bpy.context.view_layer.update()
    kw, kh = k.dimensions.x, k.dimensions.y
    place(k, origin, facing, uc, zc, off0 + ext)
    mb = MB()
    th = kh * 0.022
    d = off0 + 2 * ext + 0.003
    for i in range(1, 7):
        zz = zc - kh / 2 + i * kh / 7
        a = fpt(origin, facing, uc - kw / 2 - 0.01, zz - th, d - 0.003)
        b = fpt(origin, facing, uc + kw / 2 + 0.01, zz + th, d + 0.003)
        mb.box(a[0], a[1], a[2], b[0], b[1], b[2], "logo_white")
    mb.build("标识_K条纹", coll, merge=False)
    return kw


def kaiyan_logo(coll, origin, facing, uc, zc, scale=1.0, with_cn=True, plate=None, flat=False):
    """开颜标识：红色条纹 K + 深蓝 kaiyan medical（+ 凯颜集团）。uc 为整体中心。flat=True 为墙面喷涂（几乎无厚度）。"""
    ext = 0.002 if flat else 0.05 * scale
    off0 = 0.004 if flat else 0.02
    t1 = text(coll, "kaiyan medical", 0.95 * scale, plate or "logo_navy", "lat", ext, "LEFT",
              name="标识_kaiyan medical")
    t2 = None
    if with_cn:
        t2 = text(coll, "凯颜集团", 0.9 * scale, plate or "logo_navy", "cnb", ext, "LEFT", name="标识_凯颜集团")
    probe = text(coll, "K", 1.5 * scale, "logo_red", "latb", ext, name="_probe")
    bpy.context.view_layer.update()
    kw = probe.dimensions.x
    bpy.data.objects.remove(probe, do_unlink=True)
    w1 = t1.dimensions.x
    gap = 0.45 * scale
    total = kw + gap + w1 + ((gap * 2 + t2.dimensions.x) if t2 else 0)
    u = uc - total / 2
    k_mark(coll, origin, facing, u + kw / 2, zc, 1.5 * scale, ext, off0)
    place(t1, origin, facing, u + kw + gap, zc - 0.12 * scale, off0 + ext)
    if t2:
        place(t2, origin, facing, u + kw + gap + w1 + gap * 2, zc - 0.1 * scale, off0 + ext)
    return total


# =============================================================================== 材质
MATS = {}


def sock(node, ident, out=False):
    for s in (node.outputs if out else node.inputs):
        if s.identifier == ident:
            return s
    raise KeyError(ident)


class NB:
    def __init__(self, mat):
        try:
            mat.use_nodes = True
        except Exception:
            pass
        self.nt = mat.node_tree
        self.N = self.nt.nodes
        self.L = self.nt.links
        for n in list(self.N):
            self.N.remove(n)
        self.out = self.N.new("ShaderNodeOutputMaterial")

    def new(self, t, **kw):
        n = self.N.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.L.new(a, b)

    def setin(self, s, v):
        if hasattr(v, "is_output"):
            self.link(v, s)
        else:
            s.default_value = v

    def pos(self):
        if not hasattr(self, "_pos"):
            g = self.new("ShaderNodeNewGeometry")
            self._pos = g.outputs["Position"]
        return self._pos

    def planar(self, sx=1.0, sz=1.0):
        """立面平面坐标 (X+Y, Z)。"""
        sep = self.new("ShaderNodeSeparateXYZ")
        self.link(self.pos(), sep.inputs[0])
        add = self.math("ADD", sep.outputs[0], sep.outputs[1])
        u = self.math("MULTIPLY", add, sx)
        v = self.math("MULTIPLY", sep.outputs[2], sz)
        c = self.new("ShaderNodeCombineXYZ")
        self.link(u, c.inputs[0])
        self.link(v, c.inputs[1])
        return c.outputs[0]

    def math(self, op, a, b=0.0):
        n = self.new("ShaderNodeMath", operation=op)
        self.setin(n.inputs[0], a)
        self.setin(n.inputs[1], b)
        return n.outputs[0]

    def noise(self, vec, scale, detail=2.0, rough=0.5):
        n = self.new("ShaderNodeTexNoise")
        self.link(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs["Fac"]

    def ramp(self, fac, stops):
        n = self.new("ShaderNodeValToRGB")
        self.link(fac, n.inputs[0])
        el = n.color_ramp.elements
        el[0].position, el[0].color = stops[0][0], stops[0][1]
        el[1].position, el[1].color = stops[-1][0], stops[-1][1]
        for p, c in stops[1:-1]:
            e = el.new(p)
            e.color = c
        return n.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.new("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.setin(sock(n, "Factor_Float"), fac)
        self.setin(sock(n, "A_Color"), a)
        self.setin(sock(n, "B_Color"), b)
        return sock(n, "Result_Color", True)

    def bsdf(self, color, rough=0.5, metal=0.0, normal=None, spec=0.5, emit=None, emit_s=0.0):
        b = self.new("ShaderNodeBsdfPrincipled")
        self.setin(b.inputs["Base Color"], color)
        self.setin(b.inputs["Roughness"], rough)
        b.inputs["Metallic"].default_value = metal
        try:
            b.inputs["Specular IOR Level"].default_value = spec
        except Exception:
            pass
        if normal is not None:
            self.link(normal, b.inputs["Normal"])
        if emit is not None:
            b.inputs["Emission Color"].default_value = emit
            b.inputs["Emission Strength"].default_value = emit_s
        self.link(b.outputs[0], self.out.inputs[0])
        return b

    def bump(self, height, strength=0.2, dist=0.02):
        n = self.new("ShaderNodeBump")
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = dist
        self.link(height, n.inputs["Height"])
        return n.outputs["Normal"]


def C(r, g, b):
    return srgb((r, g, b))


def webtag(m, col, rough=0.6, metal=0.0, alpha=1.0):
    """记录网页（glTF）导出用的纯色材质参数：sRGB 颜色、粗糙度、金属度、透明度。"""
    m["web"] = [float(col[0]), float(col[1]), float(col[2]), float(rough), float(metal), float(alpha)]


def mk_tiles(name, col, tile=0.1, mortar=None, dirt=0.35, spots=0.0, streak=0.3, var=0.05, rough=0.55):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    uv = nb.planar()
    br = nb.new("ShaderNodeTexBrick", offset=0.0, squash=1.0)
    nb.link(uv, br.inputs["Vector"])
    c1 = C(*[min(1, max(0, v * (1 + var))) for v in col])
    c2 = C(*[min(1, max(0, v * (1 - var))) for v in col])
    br.inputs["Color1"].default_value = c1
    br.inputs["Color2"].default_value = c2
    mc = mortar or tuple(v * 0.82 for v in col)
    br.inputs["Mortar"].default_value = C(*mc)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = tile * 0.06
    br.inputs["Brick Width"].default_value = tile
    br.inputs["Row Height"].default_value = tile
    color = br.outputs["Color"]
    if dirt > 0:
        n = nb.noise(nb.pos(), 0.35, 4, 0.6)
        r = nb.ramp(n, [(0.35, (1, 1, 1, 1)), (0.75, (1 - dirt, 1 - dirt * 1.05, 1 - dirt * 1.25, 1))])
        color = nb.mix(1.0, color, r, "MULTIPLY")
    if streak > 0:
        sv = nb.planar(3.0, 0.12)
        n2 = nb.noise(sv, 1.0, 3, 0.55)
        r2 = nb.ramp(n2, [(0.45, (1, 1, 1, 1)), (0.8, (1 - streak, 1 - streak, 1 - streak * 1.1, 1))])
        color = nb.mix(1.0, color, r2, "MULTIPLY")
    if spots > 0:
        n3 = nb.noise(nb.pos(), 1.6, 3, 0.65)
        r3 = nb.ramp(n3, [(0.66 - spots * 0.12, (0, 0, 0, 1)), (0.7 - spots * 0.12, (1, 1, 1, 1))])
        color = nb.mix(r3, color, C(0.9, 0.9, 0.88))
    nrm = nb.bump(br.outputs["Fac"], 0.25, 0.01)
    nb.bsdf(color, rough, normal=nrm)
    webtag(m, col, rough)
    return m


def mk_paint(name, col, rough=0.75, grain=0.02, dirt=0.0, seams=None, metal=0.0):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    n = nb.noise(nb.pos(), 18.0, 6, 0.6)
    c = nb.ramp(n, [(0.3, C(*[v * (1 - grain) for v in col])), (0.7, C(*[min(1, v * (1 + grain)) for v in col]))])
    if dirt > 0:
        n2 = nb.noise(nb.pos(), 0.3, 3, 0.5)
        r = nb.ramp(n2, [(0.4, (1, 1, 1, 1)), (0.8, (1 - dirt, 1 - dirt, 1 - dirt * 1.1, 1))])
        c = nb.mix(1.0, c, r, "MULTIPLY")
    h = n
    if seams:
        axis, step = seams
        uv = nb.planar()
        sep = nb.new("ShaderNodeSeparateXYZ")
        nb.link(uv, sep.inputs[0])
        coord = sep.outputs[1] if axis == "h" else sep.outputs[0]
        fr = nb.math("FRACT", nb.math("DIVIDE", coord, step))
        line = nb.math("LESS_THAN", fr, 0.012 / step * 2)
        c = nb.mix(line, c, C(*[v * 0.55 for v in col]))
        h = nb.math("SUBTRACT", 1.0, line)
    nrm = nb.bump(h, 0.12 if not seams else 0.3, 0.01)
    nb.bsdf(c, rough, metal=metal, normal=nrm)
    webtag(m, col, rough, metal)
    return m


def mk_simple(name, col, rough=0.5, metal=0.0, emit=None, emit_s=0.0):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    nb.bsdf(C(*col), rough, metal, emit=C(*emit) if emit else None, emit_s=emit_s)
    webtag(m, col, rough, metal)
    return m


def mk_glass(name, tint, refl=0.08):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    tr = nb.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = C(*tint)
    gl = nb.new("ShaderNodeBsdfPrincipled")
    gl.inputs["Base Color"].default_value = C(*tint)
    gl.inputs["Metallic"].default_value = 1.0
    gl.inputs["Roughness"].default_value = 0.02
    lw = nb.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.12
    f = nb.math("ADD", lw.outputs["Fresnel"], refl)
    f = nb.math("MINIMUM", f, 1.0)
    mx = nb.new("ShaderNodeMixShader")
    nb.link(f, mx.inputs[0])
    nb.link(tr.outputs[0], mx.inputs[1])
    nb.link(gl.outputs[0], mx.inputs[2])
    nb.link(mx.outputs[0], nb.out.inputs[0])
    try:
        m.blend_method = "HASHED"
    except Exception:
        pass
    webtag(m, tint, 0.05, 0.4, 0.35)
    return m


def mk_context(name, col):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    uv = nb.planar()
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.link(uv, sep.inputs[0])
    fz = nb.math("FRACT", nb.math("DIVIDE", sep.outputs[1], 3.2))
    fu = nb.math("FRACT", nb.math("DIVIDE", sep.outputs[0], 3.6))
    win = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("GREATER_THAN", fz, 0.35), nb.math("LESS_THAN", fz, 0.78)),
                  nb.math("GREATER_THAN", fu, 0.22))
    g = nb.new("ShaderNodeNewGeometry")
    nz = nb.new("ShaderNodeSeparateXYZ")
    nb.link(g.outputs["Normal"], nz.inputs[0])
    wall = nb.math("LESS_THAN", nb.math("ABSOLUTE", nz.outputs[2]), 0.5)
    f = nb.math("MULTIPLY", win, wall)
    c = nb.mix(f, C(*col), C(0.5, 0.56, 0.62))
    nb.bsdf(c, 0.7)
    webtag(m, col, 0.8)
    return m


def mk_deck(name, col, step=0.6):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.link(nb.pos(), sep.inputs[0])
    lx = nb.math("LESS_THAN", nb.math("FRACT", nb.math("DIVIDE", sep.outputs[0], step)), 0.02)
    ly = nb.math("LESS_THAN", nb.math("FRACT", nb.math("DIVIDE", sep.outputs[1], step)), 0.02)
    line = nb.math("MAXIMUM", lx, ly)
    n = nb.noise(nb.pos(), 3.0, 3, 0.5)
    c = nb.ramp(n, [(0.3, C(*[v * 0.94 for v in col])), (0.7, C(*[min(1, v * 1.05) for v in col]))])
    c = nb.mix(line, c, C(*[v * 0.6 for v in col]))
    nb.bsdf(c, 0.7, normal=nb.bump(nb.math("SUBTRACT", 1.0, line), 0.2, 0.01))
    webtag(m, col, 0.7)
    return m


def mk_dado(name, top=(0.86, 0.86, 0.84), low=(0.55, 0.78, 0.62), h=1.2):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.link(nb.pos(), sep.inputs[0])
    f = nb.math("LESS_THAN", sep.outputs[2], h)
    c = nb.mix(f, C(*top), C(*low))
    nb.bsdf(c, 0.8)
    webtag(m, top, 0.8)
    return m


def mk_concrete(name, col, dirt=0.3, scale=0.25, rough=0.85):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    n = nb.noise(nb.pos(), scale, 5, 0.65)
    c = nb.ramp(n, [(0.3, C(*[v * (1 - dirt) for v in col])), (0.55, C(*col)), (0.8, C(*[min(1, v * 1.08) for v in col]))])
    n2 = nb.noise(nb.pos(), 6.0, 4, 0.6)
    nb.bsdf(c, rough, normal=nb.bump(n2, 0.08, 0.01))
    webtag(m, col, rough)
    return m


def mk_marble(name, col, vein=(0.95, 0.9, 0.88)):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    w = nb.new("ShaderNodeTexWave")
    nb.link(nb.pos(), w.inputs["Vector"])
    w.inputs["Scale"].default_value = 1.2
    w.inputs["Distortion"].default_value = 14.0
    w.inputs["Detail"].default_value = 6.0
    r = nb.ramp(w.outputs["Fac"], [(0.0, C(*vein)), (0.06, C(*col)), (1.0, C(*[v * 0.8 for v in col]))])
    nb.bsdf(r, 0.18)
    webtag(m, col, 0.2)
    return m


def mk_roller(name, col, pitch=0.08, metal=0.5):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.link(nb.pos(), sep.inputs[0])
    s = nb.math("SINE", nb.math("MULTIPLY", sep.outputs[2], 2 * math.pi / pitch))
    nb.bsdf(C(*col), 0.4, metal, normal=nb.bump(s, 0.35, 0.01))
    webtag(m, col, 0.4, metal)
    return m


def mk_mosaic_rw(name):
    m = bpy.data.materials.new(name)
    nb = NB(m)
    uv = nb.planar()
    br = nb.new("ShaderNodeTexBrick", offset=0.0)
    nb.link(uv, br.inputs["Vector"])
    br.inputs["Brick Width"].default_value = 0.08
    br.inputs["Row Height"].default_value = 0.08
    br.inputs["Mortar Size"].default_value = 0.004
    br.inputs["Color1"].default_value = C(0.92, 0.9, 0.88)
    br.inputs["Color2"].default_value = C(0.55, 0.12, 0.1)
    br.inputs["Bias"].default_value = -0.5
    nb.bsdf(br.outputs["Color"], 0.4)
    webtag(m, (0.8, 0.6, 0.58), 0.4)
    return m


def build_materials():
    S = {}
    S["mosaic_cream"] = mk_tiles("现状_米黄马赛克", (0.86, 0.84, 0.68), 0.1, dirt=0.25, spots=0.12, streak=0.22)
    S["mosaic_ochre"] = mk_tiles("现状_宿舍黄马赛克", (0.78, 0.71, 0.48), 0.1, dirt=0.28, spots=0.35, streak=0.25)
    S["tile_white"] = mk_tiles("现状_白色瓷片", (0.86, 0.87, 0.86), 0.2, mortar=(0.7, 0.7, 0.68), dirt=0.2, streak=0.15)
    S["tile_white_s"] = mk_tiles("现状_白色腰线", (0.9, 0.9, 0.88), 0.05, dirt=0.15, streak=0.0, spots=0.0)
    S["tile_blue"] = mk_tiles("现状_蓝色腰线", (0.18, 0.32, 0.68), 0.05, dirt=0.15, streak=0.0, spots=0.0)
    S["conc_dirty"] = mk_concrete("现状_旧围墙", (0.66, 0.65, 0.6), dirt=0.45, scale=0.4)
    S["conc_old"] = mk_concrete("现状_旧水泥", (0.68, 0.66, 0.6), dirt=0.3)
    S["paint_white"] = mk_paint("翻新_外墙白真石漆", (0.88, 0.88, 0.86))
    S["paint_grey"] = mk_paint("翻新_浅灰真石漆", (0.64, 0.65, 0.65))
    S["paint_grey_light"] = mk_paint("翻新_暖灰真石漆", (0.76, 0.75, 0.72))
    S["paint_dark"] = mk_paint("翻新_深灰勒脚", (0.24, 0.25, 0.26), rough=0.8)
    S["paint_charcoal"] = mk_paint("翻新_炭灰基座", (0.34, 0.35, 0.36), rough=0.8)
    for key, nm, col in (
            ("eco_white", "经济版_外墙白涂料", (0.88, 0.88, 0.86)), ("eco_grey", "经济版_1F浅灰涂料", (0.64, 0.65, 0.65)),
            ("eco_pair", "经济版_阳台组暖灰涂料", (0.76, 0.75, 0.72)), ("eco_base", "经济版_深灰勒脚涂料", (0.24, 0.25, 0.26)),
            ("eco_band", "经济版_深灰窗带涂料", (0.23, 0.24, 0.26)), ("eco_tower", "经济版_楼梯塔深灰涂料", (0.34, 0.36, 0.38)),
            ("eco_red", "经济版_开颜红涂料", (0.91, 0.31, 0.36)), ("eco_canopy", "经济版_雨棚门廊深灰涂料", (0.26, 0.27, 0.29)),
            ("eco_soffit", "经济版_雨棚底白涂料", (0.9, 0.9, 0.88)), ("eco_coping", "经济版_压顶深灰涂料", (0.24, 0.25, 0.26)),
            ("eco_slab", "经济版_平台板底白涂料", (0.88, 0.88, 0.86)), ("eco_steel", "经济版_钢构深灰漆", (0.2, 0.21, 0.22)),
            ("eco_recess", "经济版_阳台内墙涂料", (0.9, 0.86, 0.79)), ("eco_pipe", "经济版_雨水管深灰漆", (0.24, 0.25, 0.26)),
            ("eco_bwall", "经济版_围墙灰涂料", (0.64, 0.65, 0.65)), ("eco_bbase", "经济版_围墙勒脚深灰涂料", (0.24, 0.25, 0.26))):
        S[key] = mk_paint(nm, col, rough=0.8)
    S["panel_light"] = mk_paint("翻新_浅灰铝板楼梯塔", (0.7, 0.71, 0.71), rough=0.4, seams=("v", 0.6), metal=0.25)
    S["fin_white"] = mk_simple("翻新_白色竖向铝条", (0.93, 0.93, 0.92), 0.35, 0.2)
    S["downlight"] = mk_simple("筒灯", (1.0, 0.95, 0.85), 0.3, emit=(1.0, 0.92, 0.8), emit_s=6.0)
    S["pvc"] = mk_simple("现状_白色PVC雨水管", (0.88, 0.88, 0.86), 0.45)
    S["lamp_head_day"] = mk_simple("灯杆灯具", (0.3, 0.31, 0.32), 0.4, 0.5)
    S["tube_on"] = mk_simple("室内灯_亮", (1.0, 0.95, 0.88), 0.4, emit=(1.0, 0.93, 0.82), emit_s=14.0)
    S["head_on"] = mk_simple("路灯庭院灯_亮", (1.0, 0.95, 0.88), 0.4, emit=(1.0, 0.88, 0.7), emit_s=30.0)
    S["downlight_night"] = mk_simple("筒灯_夜", (1.0, 0.95, 0.85), 0.3, emit=(1.0, 0.9, 0.75), emit_s=60.0)
    S["accent_night"] = mk_simple("开颜红灯带_夜", (0.91, 0.31, 0.36), 0.3, emit=(0.95, 0.3, 0.35), emit_s=18.0)
    S["logo_red_n"] = mk_simple("开颜红_发光字", (0.91, 0.31, 0.36), 0.35, emit=(0.95, 0.32, 0.38), emit_s=5.0)
    S["logo_white_n"] = mk_simple("标识白_发光", (0.97, 0.97, 0.97), 0.4, emit=(1.0, 0.98, 0.95), emit_s=6.0)
    S["logo_navy_n"] = mk_simple("开颜深蓝_发光字", (0.09, 0.1, 0.33), 0.35, emit=(0.35, 0.42, 0.95), emit_s=3.0)
    S["panel_band"] = mk_paint("翻新_深灰铝板窗带", (0.17, 0.18, 0.2), rough=0.35, seams=("v", 1.2), metal=0.45)
    S["panel_tower"] = mk_paint("翻新_楼梯塔铝板", (0.32, 0.34, 0.36), rough=0.4, seams=("v", 0.6), metal=0.35)
    S["paint_red"] = mk_paint("翻新_开颜红", (0.91, 0.31, 0.36), rough=0.5)
    S["alu_white"] = mk_simple("现状_白色铝窗框", (0.83, 0.85, 0.85), 0.35, 0.5)
    S["alu_dark"] = mk_simple("翻新_深灰铝型材", (0.13, 0.14, 0.15), 0.32, 0.6)
    S["glass_green"] = mk_glass("现状_绿玻璃", (0.52, 0.74, 0.6), 0.1)
    S["glass_new"] = mk_glass("翻新_LowE玻璃", (0.78, 0.84, 0.88), 0.12)
    S["int_wall"] = mk_dado("室内墙_绿墙裙")
    S["floor_in"] = mk_concrete("室内地坪", (0.42, 0.5, 0.45), dirt=0.3, scale=0.5, rough=0.5)
    S["slab"] = mk_simple("室内顶棚梁柱", (0.86, 0.86, 0.84), 0.85)
    S["column"] = mk_dado("室内柱", h=1.5)
    S["stair"] = mk_concrete("楼梯", (0.62, 0.62, 0.6), dirt=0.15)
    S["roof_old"] = mk_concrete("现状_屋面", (0.5, 0.49, 0.46), dirt=0.4, scale=0.2)
    S["roof_new"] = mk_concrete("翻新_屋面防水涂层", (0.58, 0.62, 0.62), dirt=0.08, rough=0.6)
    S["steel_rust"] = mk_concrete("现状_锈红钢构", (0.55, 0.25, 0.12), dirt=0.35, scale=2.0, rough=0.7)
    S["steel_dark"] = mk_simple("翻新_深灰钢构", (0.16, 0.17, 0.18), 0.4, 0.4)
    S["marble_red"] = mk_marble("现状_红色石材门柱", (0.45, 0.07, 0.06))
    S["stone_dark"] = mk_concrete("翻新_深灰石材", (0.2, 0.2, 0.21), dirt=0.1, scale=3.0, rough=0.45)
    S["tile_redbrown"] = mk_tiles("现状_红褐瓷砖柱", (0.45, 0.12, 0.1), 0.2, dirt=0.1, streak=0.0)
    S["mosaic_rw"] = mk_mosaic_rw("现状_红白马赛克檐口")
    S["roller_old"] = mk_roller("现状_卷帘门", (0.66, 0.68, 0.66))
    S["door_new"] = mk_roller("翻新_灰色快速卷帘门", (0.42, 0.45, 0.47), pitch=0.5, metal=0.3)
    S["stainless"] = mk_simple("不锈钢", (0.82, 0.82, 0.82), 0.22, 1.0)
    S["door_metal"] = mk_simple("钢板门", (0.7, 0.68, 0.62), 0.5, 0.2)
    S["door_metal_new"] = mk_simple("翻新_深灰钢门", (0.22, 0.23, 0.24), 0.45, 0.3)
    S["dark"] = mk_simple("暗部", (0.05, 0.05, 0.05), 0.9)
    S["recess_old"] = mk_concrete("现状_阳台内墙", (0.84, 0.82, 0.76), dirt=0.25)
    S["recess_new"] = mk_paint("翻新_阳台内墙暖白", (0.9, 0.86, 0.79))
    S["yard"] = mk_concrete("现状_水泥地坪", (0.62, 0.62, 0.59), dirt=0.35, scale=0.12)
    S["yard_new"] = mk_concrete("翻新_地坪", (0.56, 0.57, 0.56), dirt=0.12, scale=0.12)
    S["asphalt"] = mk_concrete("沥青", (0.17, 0.17, 0.17), dirt=0.2, scale=0.5, rough=0.9)
    S["paving"] = mk_concrete("人行道", (0.6, 0.56, 0.5), dirt=0.2)
    S["line_yellow"] = mk_simple("黄线", (0.85, 0.66, 0.12), 0.6)
    S["line_white"] = mk_simple("白线", (0.92, 0.92, 0.9), 0.6)
    S["curb"] = mk_concrete("路缘石", (0.7, 0.7, 0.68), dirt=0.2)
    S["ground_far"] = mk_concrete("远景地面", (0.47, 0.49, 0.44), dirt=0.12, scale=0.02, rough=0.95)
    S["context"] = mk_context("周边建筑白模", (0.84, 0.83, 0.8))
    S["weeds"] = mk_concrete("杂草", (0.3, 0.42, 0.18), dirt=0.4, scale=3.0, rough=0.9)
    S["hedge"] = mk_concrete("绿篱", (0.16, 0.36, 0.12), dirt=0.3, scale=4.0, rough=0.85)
    S["leaf"] = mk_concrete("树冠", (0.17, 0.33, 0.12), dirt=0.35, scale=1.5, rough=0.8)
    S["trunk"] = mk_simple("树干", (0.32, 0.26, 0.2), 0.9)
    S["planter"] = mk_concrete("花池", (0.58, 0.58, 0.56), dirt=0.2)
    S["soil"] = mk_concrete("花池绿植", (0.2, 0.4, 0.14), dirt=0.3, scale=5.0)
    S["logo_red"] = mk_simple("开颜红_标识", (0.91, 0.31, 0.36), 0.35)
    S["logo_navy"] = mk_simple("开颜深蓝_标识", (0.09, 0.1, 0.33), 0.35)
    S["logo_white"] = mk_simple("标识白", (0.97, 0.97, 0.97), 0.4)
    S["accent_light"] = mk_simple("开颜红灯带", (0.91, 0.31, 0.36), 0.3, emit=(0.95, 0.35, 0.38), emit_s=2.0)
    S["sign_red"] = mk_simple("现状_红色标语字", (0.78, 0.08, 0.06), 0.4)
    S["banner"] = mk_simple("现状_招工横幅", (0.82, 0.5, 0.46), 0.7)
    S["flag_red"] = mk_simple("红旗", (0.85, 0.08, 0.06), 0.7)
    S["flag_white"] = mk_simple("白旗", (0.92, 0.92, 0.95), 0.7)
    S["lamp"] = mk_simple("门柱灯", (0.95, 0.93, 0.85), 0.3)
    S["step"] = mk_concrete("台阶", (0.7, 0.68, 0.64), dirt=0.2)
    S["railing"] = mk_simple("翻新_栏杆", (0.14, 0.15, 0.16), 0.35, 0.6)
    S["deck"] = mk_deck("翻新_平台屋面铺装", (0.66, 0.62, 0.56))
    S["wood"] = mk_simple("木饰面", (0.6, 0.42, 0.26), 0.55)
    S["glass_rail"] = mk_glass("翻新_栏板玻璃", (0.85, 0.9, 0.9), 0.1)
    MATS.update(S)


SIMPLE = {                         # 角色 → (现状, 翻新)
    "glass": ("glass_green", "glass_new"),
    "frame": ("alu_white", "alu_dark"),
    "sill": ("conc_old", "alu_dark"),
    "ledge": ("conc_old", "alu_dark"),
    "coping": ("conc_old", "alu_dark"),
    "int_wall": ("int_wall", "int_wall"),
    "floor_in": ("floor_in", "floor_in"),
    "slab": ("slab", "slab"),
    "column": ("column", "column"),
    "stair": ("stair", "stair"),
    "roof": ("roof_old", "roof_new"),
    "canopy": ("conc_old", "alu_dark"),
    "canopy_soffit": ("conc_old", "paint_white"),
    "portico_pillar": ("tile_redbrown", "stone_dark"),
    "portico_fascia": ("mosaic_rw", "alu_dark"),
    "gate_pillar": ("marble_red", "stone_dark"),
    "step": ("step", "stone_dark"),
    "planter": ("tile_white", "planter"),
    "plat_slab": ("conc_old", "paint_white"),
    "deck": ("roof_old", "deck"),
    "steel": ("steel_rust", "steel_dark"),
    "roller": ("roller_old", "door_new"),
    "door_new": ("door_new", "door_new"),
    "door_metal": ("door_metal", "door_metal_new"),
    "stainless": ("stainless", "stainless"),
    "dark": ("dark", "dark"),
    "hidden": ("dark", "dark"),
    "recess": ("recess_old", "recess_new"),
    "yard": ("yard", "yard_new"),
    "banner": ("banner", "banner"),
    "lamp": ("lamp", "lamp"),
    "fin": ("alu_white", "fin_white"),
    "surround": ("alu_dark", "alu_dark"),
    "pipe": ("pvc", "alu_dark"),
    "lamp_tube": ("lamp", "lamp"),
    "lamp_off": ("lamp", "lamp"),
    "lamp_head": ("lamp_head_day", "lamp_head_day"),
    "lamp_pole": ("lamp_head_day", "lamp_head_day"),
}

# 翻新方案：楼梯塔 / 宿舍阳台组 / 各高度分段的材质
SCHEME_ZONE = {
    1: {"tower": "panel_tower", "pair": "paint_grey_light"},
    2: {"tower": "panel_tower", "pair": "panel_tower"},
    3: {"tower": "panel_light", "pair": "paint_white"},
}
SCHEME_REGION = {
    1: {"base": "paint_dark", "1f": "paint_grey", "gap": "paint_white", "band": "panel_band",
        "spandrel": "paint_white", "top": "paint_white", "wall": "paint_white"},
    2: {"base": "paint_dark", "1f": "paint_grey_light", "gap": "paint_white", "band": "panel_band",
        "spandrel": "panel_band", "top": "paint_white", "wall": "paint_white"},
    3: {"base": "paint_dark", "1f": "paint_charcoal", "gap": "paint_white", "band": "paint_white",
        "spandrel": "paint_white", "top": "paint_white", "wall": "paint_white"},
}


NIGHT_SWAP = {"lamp_tube": "tube_on", "lamp_head": "head_on", "lamp": "head_on", "downlight": "downlight_night",
              "accent_light": "accent_night", "logo_red": "logo_red_n", "logo_white": "logo_white_n",
              "logo_navy": "logo_navy_n"}
SKY_DAY = [(0.86, 0.9, 0.95), (0.7, 0.8, 0.92), (0.42, 0.62, 0.9)]
SKY_NIGHT = [(0.5, 0.42, 0.5), (0.17, 0.21, 0.38), (0.04, 0.06, 0.15)]


def scheme_of(state):
    if state.startswith("asis"):
        return 0
    if state.startswith("eco"):
        return 4
    return int(state[4])


# 经济版：原窗、原门、原屋面保持现状，只把墙面、雨棚、门廊、压顶、钢构、雨水管刷涂料 / 漆
ECO_SIMPLE = {
    "sill": "eco_white", "ledge": "eco_canopy", "coping": "eco_coping", "canopy": "eco_canopy",
    "canopy_soffit": "eco_soffit", "portico_pillar": "eco_canopy", "portico_fascia": "eco_canopy",
    "plat_slab": "eco_slab", "steel": "eco_steel", "recess": "eco_recess", "pipe": "eco_pipe",
}


def is_night(state):
    return state.endswith("n")


def resolve(state, role):
    sc = scheme_of(state)
    if is_night(state) and role in NIGHT_SWAP:
        return MATS[NIGHT_SWAP[role]]
    if sc == 4 and role in ECO_SIMPLE:
        return MATS[ECO_SIMPLE[role]]
    if role in SIMPLE:
        return MATS[SIMPLE[role][0 if sc in (0, 4) else 1]]
    if role in MATS:
        return MATS[role]
    fam, zone, layer, region = (role.split("/") + ["", "", ""])[:4]
    if sc == 0:
        if layer == "stripe_b":
            return MATS["tile_blue"]
        if layer == "stripe_w":
            return MATS["tile_white_s"]
        return MATS[{"f": "mosaic_cream", "d": "mosaic_ochre", "w": "tile_white", "b": "conc_dirty"}[fam]]
    if sc == 4:
        if fam == "b":
            return MATS["eco_bbase"] if layer == "base" else MATS["eco_bwall"]
        if layer == "base" or region == "base":
            return MATS["eco_base"]
        if zone == "accent":
            return MATS["eco_red"]
        if zone in ("tower", "head"):
            return MATS["eco_tower"]
        if zone == "pair":
            return MATS["eco_pair"]
        if fam == "w":
            return MATS["eco_white"]
        return MATS[{"band": "eco_band", "1f": "eco_grey"}.get(region, "eco_white")]
    if fam == "b":
        return MATS["paint_dark"] if layer == "base" else MATS["paint_grey"]
    if layer == "base" or region == "base":
        return MATS["paint_dark"]
    if zone == "accent":
        return MATS["paint_red"]
    if zone in ("tower", "head"):
        return MATS[SCHEME_ZONE[sc]["tower"]]
    if zone == "pair":
        return MATS[SCHEME_ZONE[sc]["pair"]]
    if fam == "w":
        return MATS["paint_white"]
    return MATS[SCHEME_REGION[sc].get(region or "wall", "paint_white")]


def apply_state(state):
    for ob in bpy.data.objects:
        if "roles" not in ob.keys():
            continue
        roles = json.loads(ob["roles"])
        data = ob.data
        for i, r in enumerate(roles):
            m = resolve(state, r)
            if i < len(data.materials):
                data.materials[i] = m
    sc = scheme_of(state)
    night = is_night(state)
    for name, vis in (("仅现状", sc in (0, 4)), ("现状标语", sc == 0), ("仅翻新", sc in (1, 2, 3)),
                      ("仅方案二", sc == 2), ("仅方案三", sc == 3), ("仅经济版", sc == 4), ("夜景灯光", night)):
        c = bpy.data.collections.get(name)
        if c:
            c.hide_render = not vis
            c.hide_viewport = not vis
    w = bpy.context.scene.world
    if w and w.node_tree:
        rp = w.node_tree.nodes.get("天空渐变")
        bg = w.node_tree.nodes.get("天空背景")
        if rp:
            els = sorted(rp.color_ramp.elements, key=lambda e: e.position)
            for e, col in zip(els, SKY_NIGHT if night else SKY_DAY):
                e.color = srgb(col)
        if bg:
            bg.inputs["Strength"].default_value = 0.3 if night else 1.0
    sun = bpy.data.objects.get("太阳")
    if sun:
        sun.data.energy = 0.0 if night else 4.2
    bpy.context.scene.view_settings.exposure = 1.1 if night else 0.0


# =============================================================================== 组装
def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in [x.name for x in (parent or bpy.context.scene.collection).children]:
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_materials()
    CA = coll("仅现状")
    CR = coll("仅翻新")
    C2 = coll("仅方案二")
    C3 = coll("仅方案三")
    CAS = coll("现状标语")
    CE = coll("仅经济版")
    for name, var in (("1栋", "1"), ("2栋", "2")):
        cb = coll(name)
        M, A, R, R2, R3, AS = factory(name, var, None)
        ox, oy = ORIGIN[name]
        M.build(name + "_主体", cb, (ox, oy, 0))
        A.build(name + "_现状构件", CA, (ox, oy, 0))
        R.build(name + "_翻新构件", CR, (ox, oy, 0))
        R2.build(name + "_方案二竖条", C2, (ox, oy, 0))
        R3.build(name + "_方案三窗套", C3, (ox, oy, 0))
        AS.build(name + "_现状标语", CAS, (ox, oy, 0))
    cd = coll("宿舍")
    M, A, R, R3d = dormitory(None)
    ox, oy = ORIGIN["宿舍"]
    M.build("宿舍_主体", cd, (ox, oy, 0))
    R3d.build("宿舍_方案三窗套", C3, (ox, oy, 0))
    cp = coll("底层平台")
    M, A, R = platform()
    ox, oy = ORIGIN["平台"]
    M.build("平台_主体", cp, (ox, oy, 0))
    R.build("平台_翻新构件", CR, (ox, oy, 0))
    cw = coll("货仓部")
    M = MB()
    small_building(M, 0.0, 0.0, 16.0, 10.5, 4.3, {
        "E": [(0.8, 2.2, 0.0, 2.4, "door_glass", 1), (2.8, 3.9, 0.0, 2.4, "door_metal"),
              (4.6, 7.2, 1.0, 2.4, "win", 4), (7.8, 10.0, 1.0, 2.4, "win", 3)],
        "S": [(1.5, 4.0, 1.0, 2.4, "win", 3), (5.5, 8.0, 1.0, 2.4, "win", 3), (9.5, 10.8, 0.0, 2.4, "door_metal"),
              (12.0, 14.5, 1.0, 2.4, "win", 3)],
        "W": [(2.0, 4.0, 1.2, 2.2, "win", 2), (6.5, 8.5, 1.2, 2.2, "win", 2)],
    })
    ox, oy = ORIGIN["货仓部"]
    M.build("货仓部_主体", cw, (ox, oy, 0))
    cs = coll("场地")
    M, A, R = site()
    M.build("场地_主体", cs)
    A.build("场地_现状构件", CA)
    R.build("场地_翻新构件", CR)

    # ---- 文字：现状标语 / 招工横幅；翻新标识
    o1 = ORIGIN["1栋"]
    o2 = ORIGIN["2栋"]
    t = text(CAS, "本厂大量招聘男女普工", 0.36, "logo_white", "cnb", 0.01)
    place(t, (o1[0], o1[1]), "-x", -1.85, 3.33, 0.04)
    for body, yc in (("以诚信为根本", 39.0), ("用品质赢未来", 17.5)):
        t = text(CAS, body, 0.95, "sign_red", "cnb", 0.06)
        place(t, (o2[0], o2[1]), "-x", -yc, bld_levels("2栋")[1] - 0.25, 0.02)
    # 翻新：1栋/2栋 西立面女儿墙标识带
    for o, nm_ in ((o1, "1栋"), (o2, "2栋")):
        kaiyan_logo(CR, (o[0] - 0.0, o[1]), "-x", -SHELL[nm_]["FD"] / 2, bld_levels(nm_)[2] + 0.02, 1.2)
    # 楼号（深灰楼梯塔上，3F 楼梯窗与出屋面窗之间）
    for o, num in ((o1, "1栋"), (o2, "2栋")):
        sh_ = SHELL[num]
        for u in (-(T + sh_["TSW"][0]) / 2, -(sh_["TNW"][0] + sh_["FD"] - T) / 2):
            t = text(CR, num, 0.95, "logo_white", "cnb", 0.03)
            place(t, (o[0], o[1]), "-x", u, bld_levels(num)[2] + 0.2, 0.05)
    # 2栋 门廊檐口标识
    kaiyan_logo(CR, (o2[0] - 4.45, o2[1]), "-x", -1.9, 4.72, 0.42, with_cn=False, plate="logo_white")
    # 大门柱：北柱竖排「凯颜集团」，南柱 K 标
    t = text(CR, "开\n颜\n集\n团", 0.5, "logo_white", "cnb", 0.02)
    place(t, (-40.6, 0.0), "-x", 25.4, 1.85, 0.03)
    k_mark(CR, (-40.6, 0.0), "-x", 34.6, 2.3, 0.8)
    # 平台檐口：员工生活区
    t = text(CR, "凯颜集团  员工生活区", 0.34, "logo_white", "cnb", 0.02)
    place(t, (ORIGIN["平台"][0] + DW + 0.135, ORIGIN["平台"][1]), "+x", DD / 2, 3.56, 0.02)

    # 经济版：女儿墙、门廊檐口喷涂开颜标识，楼梯塔喷涂楼号（平涂，不做发光字）
    for o in (o1, o2):
        nm_ = "1栋" if o is o1 else "2栋"
        sh_ = SHELL[nm_]
        kaiyan_logo(CE, (o[0], o[1]), "-x", -sh_["FD"] / 2, bld_levels(nm_)[2] + 0.02, 1.2, flat=True)
        for u in (-(T + sh_["TSW"][0]) / 2, -(sh_["TNW"][0] + sh_["FD"] - T) / 2):
            t = text(CE, nm_, 0.95, "logo_white", "cnb", 0.003)
            place(t, (o[0], o[1]), "-x", u, bld_levels(nm_)[2] + 0.2, 0.007)
    kaiyan_logo(CE, (o2[0] - 4.32, o2[1]), "-x", -1.9, 4.72, 0.42, with_cn=False, plate="logo_white", flat=True)

    # ---- 地面障碍物：主体建筑外轮廓、2栋门廊柱、平台钢柱与板下隔墙、货仓部
    for nm in ("1栋", "2栋"):
        ox, oy = ORIGIN[nm]
        COLLIDE.append(("all", ox, oy, ox + SHELL[nm]["FW"], oy + SHELL[nm]["FD"]))
    ox, oy = ORIGIN["2栋"]
    for yc in (-0.55, 4.35):
        COLLIDE.append(("all", ox - 4.05, oy + yc - 0.32, ox - 3.41, oy + yc + 0.32))
    for y0, y1 in ((-0.6, 0.0), (3.6, 4.2)):
        COLLIDE.append(("all", ox - 2.6, oy + y0, ox - 0.4, oy + y1))
    ox, oy = ORIGIN["宿舍"]
    COLLIDE.append(("all", ox, oy, ox + DW, oy + DD))
    ox, oy = ORIGIN["平台"]
    for k in range(9):
        y = 0.3 + (DD - 0.6) * k / 8
        COLLIDE.append(("all", ox + DW - 0.35, oy + y - 0.1, ox + DW - 0.15, oy + y + 0.1))
    for y in (8.6, 16.85, 25.1):
        COLLIDE.append(("all", ox, oy + y - 0.1, ox + 8.5, oy + y + 0.1))
    ox, oy = ORIGIN["货仓部"]
    COLLIDE.append(("all", ox, oy, ox + 16.0, oy + 10.5))

    # 大门北侧标识墙（朝 G107）
    kaiyan_logo(CR, (-40.5, 0.0), "-x", 20.7, 1.75, 0.46, with_cn=True, plate="logo_white")

    CL = coll("夜景灯光")
    for k, (typ, loc, energy, d) in enumerate(NIGHT_LIGHTS):
        ld = bpy.data.lights.new("夜景灯_%d" % k, typ)
        ld.energy = energy
        ld.color = (1.0, 0.87, 0.7)
        ld.shadow_soft_size = 0.15
        if typ == "SPOT":
            ld.spot_size = math.radians(42)
            ld.spot_blend = 0.6
        ob = bpy.data.objects.new("夜景灯_%d" % k, ld)
        ob.location = loc
        if d:
            ob.rotation_euler = Vector(d).normalized().to_track_quat("-Z", "Y").to_euler()
        CL.objects.link(ob)
    build_env()


def build_env():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("天空")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.name = "天空背景"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.02
    mr.inputs["From Max"].default_value = 0.7
    nt.links.new(sep.outputs[2], mr.inputs["Value"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.name = "天空渐变"
    el = rp.color_ramp.elements
    el[0].position, el[0].color = 0.0, srgb((0.86, 0.9, 0.95))
    el[1].position, el[1].color = 1.0, srgb((0.42, 0.62, 0.9))
    e = el.new(0.25)
    e.color = srgb((0.7, 0.8, 0.92))
    nt.links.new(mr.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs[0], out.inputs[0])

    C_ = coll("相机灯光")
    sun = bpy.data.lights.new("太阳", "SUN")
    sun.energy = 4.2
    sun.angle = math.radians(1.2)
    so = bpy.data.objects.new("太阳", sun)
    d = Vector((-0.54, -0.643, 0.545)).normalized()       # 10 月中旬 15:30 左右的太阳方向（已换算到场地坐标）
    so.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    C_.objects.link(so)


# =============================================================================== 渲染
VIEWS = {
    # 名称: (相机位置, 目标点, 焦距mm)
    "鸟瞰_西南": ((-80.0, -74.0, 50.0), (-4.0, 8.0, 3.0), 30),
    "鸟瞰_西北": ((-82.0, 118.0, 48.0), (-4.0, 20.0, 2.0), 30),
    "1栋_大门": ((-17.0, -36.0, 1.65), (0.0, -17.0, 6.5), 22),
    "宿舍_平台": ((-0.3, 4.5, 14.9), (-31.0, 4.5, 6.8), 19),
    "2栋_外景": ((-23.0, 52.4, 1.65), (-2.0, 58.5, 6.5), 18),
    "2栋_入口": ((-17.5, 41.5, 1.65), (-2.0, 33.0, 5.0), 22),
    # 方案一深化：近景
    "大门_近景": ((-50.0, -37.0, 1.65), (-36.0, -23.5, 3.2), 24),
    "1栋_卸货口": ((-13.5, -31.5, 1.65), (0.0, -24.5, 3.6), 24),
    "平台_屋顶花园": ((-19.6, -11.9, 5.25), (-21.5, 10.0, 6.0), 22),
}
BASE_VIEWS = ["鸟瞰_西南", "鸟瞰_西北", "1栋_大门", "宿舍_平台", "2栋_外景", "2栋_入口"]
DEEP_DAY = BASE_VIEWS + ["大门_近景", "1栋_卸货口", "平台_屋顶花园"]
DEEP_NIGHT = ["鸟瞰_西南", "1栋_大门", "2栋_入口", "大门_近景"]
# 正投影立面：相机位置、视线方向、横向宽度(m)、分辨率、保留物体的平面范围、立面图专用太阳方向
ELEVS = {
    "1栋西立面": dict(cam=(-80.0, -5.0, 8.0), look=(1, 0, 0), scale=58.0, res=(3480, 1200),
                    keep=((-4.5, -31.5), (28.0, 21.5)), sun=(-0.62, -0.38, 0.69)),
    "2栋西立面": dict(cam=(-80.0, 54.5, 8.0), look=(1, 0, 0), scale=60.0, res=(3600, 1200),
                    keep=((-7.5, 28.0), (26.0, 81.5)), sun=(-0.62, -0.38, 0.69)),
    "宿舍东立面": dict(cam=(60.0, 4.35, 9.5), look=(-1, 0, 0), scale=44.0, res=(2800, 1400),
                    keep=((-37.5, -13.5), (-13.5, 22.5)), sun=(0.62, -0.38, 0.69)),
}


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
    sc.cycles.transparent_max_bounces = 24
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0


def camera():
    cam = bpy.data.objects.get("_效果图相机")
    if cam is None:
        cam = bpy.data.objects.new("_效果图相机", bpy.data.cameras.new("_效果图相机"))
        bpy.context.scene.collection.objects.link(cam)
    cam.data.clip_end = 3000
    cam.data.sensor_width = 36
    bpy.context.scene.camera = cam
    return cam


def render_views(state):
    os.makedirs(IMG_DIR, exist_ok=True)
    apply_state(state)
    cam = camera()
    cam.data.type = "PERSP"
    sc = bpy.context.scene
    for name in BASE_VIEWS:
        loc, look, lens = VIEWS[name]
        if VIEWS_SEL and name not in VIEWS_SEL:
            continue
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.shift_y = 0.0
        sub = os.path.join(IMG_DIR, STATE_CN[state])
        os.makedirs(sub, exist_ok=True)
        sc.render.filepath = os.path.join(sub, "%s_%s.png" % (STATE_CN[state], name))
        bpy.ops.render.render(write_still=True)
        print("saved", sc.render.filepath)


def render_named(state, names, folder, prefix):
    os.makedirs(folder, exist_ok=True)
    apply_state(state)
    cam = camera()
    cam.data.type = "PERSP"
    sc = bpy.context.scene
    for name in names:
        if VIEWS_SEL and name not in VIEWS_SEL:
            continue
        loc, look, lens = VIEWS[name]
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        sc.render.filepath = os.path.join(folder, "%s_%s.png" % (prefix, name))
        bpy.ops.render.render(write_still=True)
        print("saved", sc.render.filepath)


def render_elevations(state="reno1"):
    """正投影立面（透明背景），只保留落在 keep 范围内的物体；参数写到 模型/立面参数.json 供标注脚本用。"""
    apply_state(state)
    sc = bpy.context.scene
    cam = camera()
    cam.data.type = "ORTHO"
    sc.render.film_transparent = True
    rx, ry, pct = sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage
    sun = bpy.data.objects.get("太阳")
    sun_rot = sun.rotation_euler.copy()
    folder = os.path.join(IMG_DIR, "方案一深化")
    os.makedirs(folder, exist_ok=True)
    meta = {}
    for name, e in ELEVS.items():
        if VIEWS_SEL and name not in VIEWS_SEL:
            continue
        (x0, y0), (x1, y1) = e["keep"]
        hidden = []
        for ob in bpy.data.objects:
            if ob.type not in ("MESH", "FONT") or ob.hide_render:
                continue
            bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            xs, ys = [q.x for q in bb], [q.y for q in bb]
            if not (min(xs) >= x0 and max(xs) <= x1 and min(ys) >= y0 and max(ys) <= y1):
                ob.hide_render = True
                hidden.append(ob)
        cam.location = Vector(e["cam"])
        cam.rotation_euler = Vector(e["look"]).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = e["scale"]
        sun.rotation_euler = (-Vector(e["sun"]).normalized()).to_track_quat("-Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y = e["res"]
        sc.render.resolution_percentage = 100
        sc.render.filepath = os.path.join(folder, "立面_%s_raw.png" % name)
        bpy.ops.render.render(write_still=True)
        print("saved", sc.render.filepath)
        for ob in hidden:
            ob.hide_render = False
        meta[name] = {k: list(v) if isinstance(v, tuple) else v for k, v in e.items()}
    with open(os.path.join(MODEL_DIR, "立面参数.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    sun.rotation_euler = sun_rot
    sc.render.film_transparent = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, pct
    cam.data.type = "PERSP"


def export_areas(state="reno1", fname="方案一_面积统计.json", site_too=False):
    """按材质统计各楼外立面等面积（m²）与面数 → 模型/<fname>；site_too=True 时把场地（围墙等）也统计进去。"""
    apply_state(state)
    groups = {"1栋": "1栋_", "2栋": "2栋_", "宿舍": "宿舍_", "底层平台": "平台_", "货仓部": "货仓部_"}
    if site_too:
        groups["场地"] = "场地_"
    res = {}
    for ob in bpy.data.objects:
        if ob.type != "MESH" or any(c.hide_render for c in ob.users_collection):
            continue
        b = next((k for k, pre in groups.items() if ob.name.startswith(pre)), None)
        if not b:
            continue
        me = ob.data
        for poly in me.polygons:
            if poly.material_index >= len(me.materials) or me.materials[poly.material_index] is None:
                continue
            d = res.setdefault(b, {}).setdefault(me.materials[poly.material_index].name, [0.0, 0])
            d[0] += poly.area
            d[1] += 1
    with open(os.path.join(MODEL_DIR, fname), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("areas saved")


def export_web(state, path):
    """导出网页用 GLB：文字转网格、换成纯色材质（程序纹理在网页里不可用），只导出当前状态可见的物体。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    apply_state(state)
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in [o for o in bpy.data.objects if o.type == "FONT" and o.visible_get()]:
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        me.materials.clear()
        me.materials.append(ob.data.materials[0] if ob.data.materials else None)
        nob = bpy.data.objects.new(ob.name + "_网格", me)
        nob.matrix_world = ob.matrix_world.copy()
        nob["roles"] = ob["roles"]
        for c in ob.users_collection:
            c.objects.link(nob)
        ob.hide_viewport = True
    cache = {}

    def web_mat(m):
        if m is None:
            return None
        if m.name not in cache:
            w = m.get("web") or [0.8, 0.8, 0.8, 0.6, 0.0, 1.0]
            nm = bpy.data.materials.new("网页_" + m.name)
            try:
                nm.use_nodes = True
            except Exception:
                pass
            b = nm.node_tree.nodes.get("Principled BSDF") or nm.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value = srgb(w[:3])
            b.inputs["Roughness"].default_value = w[3]
            b.inputs["Metallic"].default_value = w[4]
            b.inputs["Alpha"].default_value = w[5]
            cache[m.name] = nm
        return cache[m.name]

    saved = {}
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.data and len(ob.data.materials):
            saved[ob.name] = list(ob.data.materials)
            for i, m in enumerate(ob.data.materials):
                ob.data.materials[i] = web_mat(m)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_visible=True, export_apply=True,
                              export_yup=True, export_texcoords=False, export_normals=True,
                              export_cameras=False, export_lights=False)
    for name, mats in saved.items():
        ob = bpy.data.objects.get(name)
        for i, m in enumerate(mats):
            ob.data.materials[i] = m
    print("web saved", path, os.path.getsize(path))


def render_plan(state="reno1"):
    """总平面（正交俯视）——核对厂区布局用。"""
    apply_state(state)
    cam = camera()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 175
    cam.location = (-18.0, 25.0, 200.0)
    cam.rotation_euler = (0, 0, 0)
    sc = bpy.context.scene
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1600
    sc.render.filepath = os.path.join(IMG_DIR, "总平面_俯视.png")
    bpy.ops.render.render(write_still=True)
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    cam.data.type = "PERSP"


if "build" in ACT:
    build()
    setup_render()
if "save" in ACT:
    os.makedirs(MODEL_DIR, exist_ok=True)
    for st in ("asis", "reno1", "reno2", "reno3", "eco"):
        apply_state(st)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODEL_DIR, "稔田厂区_%s.blend" % STATE_CN[st]),
                                    compress=True, copy=True)
    print("blend saved")
if "render" in ACT:
    for st in STATES:
        render_views(st)
if "plan" in ACT:
    render_plan()
if "deep" in ACT:
    render_named("reno1", DEEP_DAY, os.path.join(IMG_DIR, "方案一深化"), "日景")
    render_named("reno1n", DEEP_NIGHT, os.path.join(IMG_DIR, "方案一深化"), "夜景")
if "elev" in ACT:
    render_elevations()
if "areas" in ACT:
    export_areas()
if "areas_eco" in ACT:
    export_areas("eco", "经济版_面积统计.json", site_too=True)
if "eco" in ACT:
    render_views("eco")
    render_named("eco", ["大门_近景", "1栋_卸货口"], os.path.join(IMG_DIR, "经济版"), "经济版")
    export_areas("eco", "经济版_面积统计.json", site_too=True)
if "web" in ACT:
    for st, fn in (("asis", "asis.glb"), ("reno1", "s1.glb"), ("eco", "eco.glb"), ("reno2", "s2.glb"), ("reno3", "s3.glb")):
        export_web(st, os.path.join(ROOT, "网页", "model", fn))
    with open(os.path.join(ROOT, "网页", "model", "collision.json"), "w", encoding="utf-8") as f:
        json.dump([[k] + [round(v, 2) for v in r] for k, *r in COLLIDE], f)
    print("collision", len(COLLIDE))
print("objects:", len(bpy.data.objects))
