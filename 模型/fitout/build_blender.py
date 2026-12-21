"""在 Blender 后台生成分层 GLB 及可编辑总模型。输入由 prepare.py 在本地生成。"""

import json
import os
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("RT_FIT_DIR", HERE.parents[1] / ".local" / "fitout")).resolve()
DESIGN = Path(os.environ.get("RT_DESIGN_MODEL", HERE.parent)).resolve()
sys.path[:0] = [str(HERE.parents[1] / ".local" / "fitout-libs"), str(DESIGN), str(HERE)]
import floors_upper
import i18n_en
from verify_glb import verify_all

# 图纸约束材质种类，色号、光泽、密封条、金属配件是三维样板参数。
PALETTE = {
    "aggregate": ("PT-01 环氧金刚砂自流平", "a2adad", 0.42, 0),
    "dust": ("PT-01B 环氧金刚砂自流平·防尘", "8ea6a3", 0.35, 0.02),
    "pu": ("PT-01 环氧自流平＋聚氨酯超耐磨", "a9b5b9", 0.37, 0.02),
    "puClean": ("PT-01A 洁净环氧自流平＋聚氨酯超耐磨", "97afac", 0.30, 0.015),
    "paintFloor": ("PT-01 环氧地坪漆", "a8b5b6", 0.36, 0),
    "paintFloorClean": ("PT-01A 洁净环氧地坪漆", "90aaa7", 0.31, 0.015),
    "esd": ("PT-02 防静电环氧自流平·建议", "85aaa2", 0.38, 0.02),
    "tile": ("PT-03 防滑地砖", "bcbfbc", 0.67, 0),
    "step": ("PT-04 防滑踏步与平台", "b5b6b1", 0.69, 0),
    "ceramic": ("卫生间墙砖", "f1f0e9", 0.26, 0.02),
    "stall": ("厕位隔板与门板·待选样", "b0c0c7", 0.47, 0.04),
    "grout": ("砖缝与防滑槽·示意", "808785", 0.83, 0),
    "plaster": ("原墙抹灰", "e7e6df", 0.84, 0),
    "block": ("轻质砌块抹灰", "e6e4dc", 0.81, 0),
    "inorganic": ("楼梯间无机涂料", "eeede8", 0.72, 0),
    "masonry": ("通道侧砌块墙", "d9d8d0", 0.85, 0),
    "concrete": ("结构混凝土", "aaaead", 0.81, 0),
    "column": ("原柱涂层", "c9ccca", 0.67, 0),
    "firewall": ("防火砌块墙", "dfdcd3", 0.79, 0),
    "jq": ("洁净彩钢板·烤漆钢面", "edf3f2", 0.32, 0.115),
    "wool": ("A级岩棉芯", "cdbc90", 0.93, 0),
    "modular": ("装配式岩棉夹芯板", "c7d8e2", 0.42, 0.09),
    "seam": ("板缝密封胶", "889997", 0.65, 0.01),
    "cove": ("洁净区圆弧收口", "bed3d2", 0.34, 0.16),
    "trim": ("涂覆型材", "d2dddf", 0.32, 0.27),
    "al": ("铝合金压边", "8d9ea6", 0.29, 0.52),
    "steel": ("拉丝不锈钢", "b4bfc4", 0.32, 0.64),
    "jamb": ("门框烤漆", "6d808b", 0.32, 0.26),
    "anodized": ("阳极氧化型材", "475862", 0.33, 0.50),
    "gasket": ("密封胶条", "2e3c43", 0.63, 0),
    "pane": ("固定乙级防火观察窗·双面齐平", "93c2ce", 0.094, 0.10, 0.135),
    "glass": ("固定玻璃", "93c3d0", 0.105, 0.095, 0.225),
    "tempered": ("钢化玻璃固定窗", "9abcc6", 0.09, 0.08, 0.21),
    "fireA": ("固定甲级防火观察窗玻璃", "8fb2b9", 0.11, 0.105, 0.23),
    "fireB": ("固定乙级防火观察窗玻璃", "95b9bf", 0.10, 0.105, 0.23),
    "clear": ("拟增观察窗·透明固定玻璃示意", "b6d8da", 0.07, 0.045, 0.16),
    "screen": ("落地玻璃隔断", "95b8c3", 0.11, 0.09, 0.225),
    "door": ("平开门·涂层示意", "bccacb", 0.40, 0.07),
    "doorA": ("甲级防火门·钢面示意", "687a86", 0.34, 0.24),
    "doorB": ("乙级防火门·钢面示意", "84a4b4", 0.35, 0.18),
    "closer": ("闭门器", "475962", 0.32, 0.61),
    "exit": ("出口指示", "18835f", 0.4, 0.01),
    "blue": ("风淋设备饰边", "2b708c", 0.3, 0.24),
    "roller": ("快速卷帘·帘面示意", "e8b241", 0.5, 0),
    "slat": ("卷闸门·金属帘片示意", "9daeba", 0.35, 0.47),
    "return": ("回风柱·密封金属饰面示意", "d2e2e4", 0.30, 0.22),
    "ductDark": ("回风内腔", "263943", 0.82, 0.05),
    "vent": ("风口内衬", "5d7276", 0.68, 0.1),
    "sealPanel": ("窗内保温密封板", "ced8d7", 0.38, 0.12),
    "duct": ("回风管外包", "90a6b0", 0.40, 0.47),
    "rib": ("风管接缝·示意", "637984", 0.42, 0.52),
    "supply": ("送排风管外包", "c5cdcf", 0.4, 0.44),
    "tray": ("金属桥架", "7e8990", 0.43, 0.53),
    "sealed": ("600×600 密封无尘板·不上人", "f0f3f0", 0.58, 0.04),
    "damp": ("600×600 防潮板", "e5ebe9", 0.49, 0.03),
    "board": ("600×600 无尘板", "eceeea", 0.54, 0.02),
    "gypsum": ("石膏板", "f0eee7", 0.84, 0),
    "barrier": ("吊顶内防火分隔·待核", "c5cbc7", 0.72, 0.02),
    "latex": ("白色乳胶漆", "f1f1ed", 0.82, 0),
    "spray": ("原顶喷漆", "eaebe6", 0.73, 0),
    "light": ("灯面", "f7fbff", 0.32, 0.02),
}


def draw(data, col, builder):
    mb = builder()
    for m, *box in data["boxes"]:
        mb.box(*box, "rt_" + m)
    for m, pts in data["faces"]:
        mb.poly(pts, "rt_" + m)
    for axis, a, b, start, end, radius, m in data["cylinders"]:
        mb.cyl(axis, a, b, start, end, radius, "rt_" + m)
    ob = mb.build(data["name"], col)
    if ob is None:
        raise ValueError(data["name"])
    ob["displayName"] = data["name"]
    for key, value in data["props"].items():
        ob[key] = value
    if "pivot" in ob:
        x, y = ob["pivot"]
        ob.data.transform(Matrix.Translation((-x, -y, 0)))
        ob.location = (x, y, 0)


def equipment(code, parent, make_collection):
    """独立交付模型的设备可单独隐藏。厂区漫游改用相同布置的实时设备。"""
    source = OUT / (code + ".equipment.glb")
    if not source.is_file():
        raise FileNotFoundError("先运行 node 模型/fitout/equipment.mjs")
    col = make_collection(code.replace("-", "栋") + "_设备", parent)
    before = set(bpy.data.objects)
    collections = set(bpy.data.collections)
    bpy.ops.import_scene.gltf(filepath=str(source))
    bpy.context.view_layer.update()
    objects = set(bpy.data.objects) - before
    for ob in objects:
        if ob.type != "MESH":
            continue
        transform = ob.matrix_world.copy()
        ob.parent = None
        ob.matrix_world = transform
        ob["layer"] = "equipment"
        for group in list(ob.users_collection):
            group.objects.unlink(ob)
        col.objects.link(ob)
    for ob in objects:
        if ob.type != "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)
    for group in set(bpy.data.collections) - collections:
        if not group.all_objects:
            bpy.data.collections.remove(group)
    if not col.objects:
        raise ValueError(code + " 未导入设备")


def configure_views(floors, manifest):
    """每层保留独立视图，开文件即可从右上角切换到相应楼层。"""
    scene = bpy.context.scene
    scene.view_layers[0].name = "全厂 · 剖视"
    all_layers = [(scene.view_layers[0], False)]
    for k in floors:
        layer = scene.view_layers.new(k + " · 剖视")
        for name in list(layer.layer_collection.children.keys()):
            if name != k:
                layer.layer_collection.children[name].exclude = True
        layer.update()
        all_layers.append((layer, False))
    all_layers.append((scene.view_layers.new("全厂 · 含吊顶和管线"), True))
    hidden = {"top", "beams", "ceiling", "lights", "supply", "tray", "duct", "terminal", "plenum"}
    for layer, full in all_layers:
        bpy.context.window.view_layer = layer
        layer.update()
        for ob in list(layer.objects):
            if (not full and ob.get("layer") in hidden) or "设备占位" in ob.name or ob.name.startswith("字_"):
                ob.hide_set(True, view_layer=layer)
    bpy.context.window.view_layer = scene.view_layers[0]
    ranges = [[], [], []]
    for d in manifest["floors"].values():
        for out, start, size in zip(ranges, [*d["origin"], d["level"]], [d["width"], d["depth"], d["slab"]]):
            out.extend((start, start + size))
    mid = Vector([(max(r) + min(r)) / 2 for r in ranges])
    span = max(max(r) - min(r) for r in ranges)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.type = "SOLID"
            space.shading.color_type = "MATERIAL"
            space.shading.show_cavity = True
            space.shading.cavity_type = "BOTH"
            space.shading.show_object_outline = False
            space.clip_start = 0.01
            space.clip_end = 1000
            view = space.region_3d
            view.view_perspective = "ORTHO"
            view.view_location = mid
            view.view_rotation = Vector((-1, 0.2, -1.02)).to_track_quat("-Z", "Y")
            view.view_distance = span * 0.91
    bpy.context.view_layer.update()


def build():
    manifest = json.loads((OUT / "release.json").read_text(encoding="utf8"))
    (OUT / "ready.json").unlink(missing_ok=True)
    os.environ["FU_ACT"] = ""
    os.environ["RT_TOILETS"] = str(DESIGN / "卫生间_匠芯1128.json")
    for font in [
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ]:
        if Path(font).exists():
            os.environ.setdefault("FU_FONT", font)
    for k, title in floors_upper.FLOOR_TITLES.items():
        if "十万级无尘" in title:
            i18n_en.NAMES[title] = f"Bldg {k[:2]} {k[-2:]} · Class 100,000 assembly, packaging and aging"
    env = {k: v for mod in (floors_upper, i18n_en) for k, v in vars(mod).items() if not k.startswith("__")}
    program = runpy.run_path(str(HERE.parent / "build_floors_upper.py"), init_globals=env)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    program["build_materials"]()
    mats = program["MATS"]
    for name, (label, rgb, rough, metal, *alpha) in PALETTE.items():
        color = tuple(v / 255 for v in bytes.fromhex(rgb))
        light = name in ("light", "exit")
        mat = program["mat"](
            label,
            color,
            rough,
            metal,
            emit=color if light else None,
            emit_s=2.4 if light else 0,
            alpha=alpha[0] if alpha else 1,
        )
        mat["finish"] = name
        mat.diffuse_color = (*mat.diffuse_color[:3], alpha[0] if alpha else 1)
        mats["rt_" + name] = mat
    mats["stair"] = mats["rt_step"]
    mats["part"] = mats["door"] = mats["rt_stall"]
    floors = {}
    for code in manifest["floors"]:
        k = code.replace("-", "栋")
        if k in floors_upper.FLOORS:
            program["build_floor"](k, fitted=True)
            col = bpy.data.collections[k]
        else:
            col = program["coll"](k)
            equipment(code, col, program["coll"])
            if k == "28栋1F":
                fixtures = program["MB"]()
                program["toilet_fixtures"](fixtures, k)
                fixtures.build(k + "_洁具", col)["layer"] = "wet"
        groups = {}
        for part in json.loads((OUT / (code + ".parts.json")).read_text(encoding="utf8")):
            layer = part["props"]["layer"]
            if layer not in groups:
                groups[layer] = program["coll"](k + "_" + layer, col)
            draw(part, groups[layer], program["MB"])
        floors[k] = code

    # 转网格后保留层名、门轴和材质属性，网页按层显隐、定位和切换状态。
    program["export_web"](extras=True, keys=floors, output=str(OUT))
    verify_all(OUT)
    # 单独保存可编辑模型。首层局部坐标归位，楼上按工程标高堆叠。
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.update()
    for k, code in floors.items():
        ox, oy = manifest["floors"][code]["origin"]
        level = manifest["floors"][code]["level"]
        for name in [k, k + "_文字"]:
            if name not in bpy.data.collections:
                continue
            col = bpy.data.collections[name]
            for ob in col.all_objects:
                ob.location.x += ox
                ob.location.y += oy
                ob.location.z += level
                if "设备占位" in ob.name or name.endswith("_文字"):
                    ob.hide_render = True
    configure_views(floors, manifest)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "稔田厂区装修.blend"), compress=True)
    (OUT / "ready.json").write_bytes((OUT / "release.json").read_bytes())


build()
