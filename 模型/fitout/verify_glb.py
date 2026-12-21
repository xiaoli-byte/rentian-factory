"""不依赖 Blender 的导出回读。检查 GLB 实际顶点，不只清点构件属性。"""

import argparse
import json
import math
import struct
from collections import Counter
from pathlib import Path

from checks import check


def near(a, b, eps=0.0001):
    return abs(a - b) < eps


def glb(file):
    content = file.read_bytes()
    magic, version, total, size, fmt = struct.unpack_from("<4sIII4s", content)
    check(magic == b"glTF" and version == 2 and total == len(content) and fmt == b"JSON", file, "GLB 文件头")
    doc = json.loads(content[20 : 20 + size])
    length, kind = struct.unpack_from("<I4s", content, 20 + size)
    check(length + 28 + size == total and kind == b"BIN\0", file, "几何块长度")
    return doc, memoryview(content)[28 + size :]


def vertices(doc, buf, primitive):
    accessor = doc["accessors"][primitive["attributes"]["POSITION"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    check(accessor["componentType"] == 5126 and accessor["type"] == "VEC3", "POSITION 数据类型")
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride", 12)
    for i in range(accessor["count"]):
        x, h, z = struct.unpack_from("<fff", buf, start + i * stride)
        check(all(map(math.isfinite, (x, h, z))), "非数值顶点")
        yield x, -z, h


def bounds(points):
    return [(min(axis), max(axis)) for axis in zip(*points)]


def verify_floor(file, expected, prepared):
    key = file.stem
    doc, buf = glb(file)
    count = Counter()
    layers = Counter()
    finishes = set()
    windows = set()
    ports = Counter()
    arcs = 0
    pending = 0
    curtains = {}
    assemblies = Counter()
    doors = Counter()
    for node in doc["nodes"]:
        prop = node.get("extras", {})
        layer = prop.get("layer")
        if not layer:
            continue
        layers[layer] += 1
        name = prop.get("displayName", node["name"])
        code = prop.get("code")
        if code and layer != "leaf":
            count[code] += 1
        primitives = doc["meshes"][node["mesh"]]["primitives"]
        attrs = {doc["materials"][it["material"]].get("extras", {}).get("finish"): it for it in primitives}
        finishes.update(attrs)
        if layer == "shower" and code == "FLS1424":
            check(prop.get("deviceArcs") == 2 and prop.get("clearWidth") == 790, key, name, "风淋设备门")
        if layer in ("portal", "leaf", "curtain", "showerLeaf") or prop.get("assembly"):
            ref = prop["assembly"]
            if layer in ("portal", "shower"):
                assemblies[ref] += 1
            else:
                doors[ref] += 1
        if layer == "curtain":
            ref, j, n, h = prop["door"], prop["row"], prop["rows"], prop["head"]
            role = "roller" if ref.startswith("KSM") else "slat"
            z, t = bounds(vertices(doc, buf, attrs[role]))[2]
            check(near(z, h * j / n) and near(t, h * (j + 1) / n), key, name, "卷帘帘片高度")
            check(j > 0 or "gasket" in attrs, key, name, "缺底边密封条")
            check(j not in curtains.setdefault(ref, {}), key, name, "帘片重复")
            curtains[ref][j] = n
        if layer == "showerLeaf":
            check({"glass", "anodized", "steel"} <= attrs.keys(), key, name, "风淋设备门")
            check(prop.get("source") == "新建墙体图门弧", key, name, "风淋门轴来源")
        if layer == "portal" and prop.get("checkSwing"):
            pending += 1
        if layer in ("leaf", "showerLeaf"):
            check(
                prop.get("source") in ("新建墙体图门弧", "卫生间详图", "现状梯间示意"),
                key,
                name,
                "开向来源缺失",
            )
            arcs += int(prop["source"] == "新建墙体图门弧")
            a, b = prop["pivot"]
            xyz = node["translation"]
            check(
                near(xyz[0], a) and near(xyz[1], 0) and near(xyz[2], -b) and prop["swing"] in (-1, 1),
                key,
                name,
                "门轴偏移",
            )
            if prop.get("fire"):
                check(
                    {"closer", "steel", ("doorA" if prop["fire"] == "甲级" else "doorB")} <= attrs.keys(),
                    key,
                    name,
                    "防火门五金",
                )
        if layer == "proposal":
            check(code == (prop["ref"] if expected.get("scheduled") else None), key, name, "观察窗表号")
            check({"clear", "gasket", "al"} <= attrs.keys(), key, name, "借光窗做法")
            (x, u), (y, v), (z, h) = bounds(p for a in primitives for p in vertices(doc, buf, a))
            (plan,) = [q for q in expected["proposal"] if q["ref"] == prop["ref"]]
            check(
                near((x + u) / 2, plan["seg"][0]) and near(y, plan["seg"][1]) and near(v, plan["seg"][3]),
                key,
                name,
                "借光窗位置",
            )
            check(near(v - y, 3.6) and near(z, 0.9) and near(h, 2.5), key, name, "借光窗尺寸")
            pane = doc["materials"][attrs["clear"]["material"]]
            check(pane.get("alphaMode") == "BLEND", key, name, "观察窗玻璃不透明")
        if layer == "beams":
            z, h = bounds(vertices(doc, buf, attrs["latex"]))[2]
            check(near(z, prop["head"]) and near(h, expected["slab"]), key, name, "梁底标高")
        if layer == "top":
            z, h = bounds(p for a in primitives for p in vertices(doc, buf, a))[2]
            check(near(z, expected["slab"]), key, name, "原顶不在板底")
        if layer == "window":
            material = (
                "pane"
                if prop["ref"]
                else "fireA"
                if code.startswith("FC甲")
                else "fireB"
                if code.startswith("FC乙")
                else ("screen" if code.startswith("BL") else "tempered" if code == "C2810" else "glass")
            )
            check({material, "gasket"} <= attrs.keys(), key, name, "玻璃或密封缺失")
            mat = doc["materials"][attrs[material]["material"]]
            check(
                mat.get("alphaMode") == "BLEND" and 0 < mat["pbrMetallicRoughness"]["baseColorFactor"][3] < 1,
                key,
                name,
                "玻璃不透明",
            )
            full = bounds([p for a in primitives for p in vertices(doc, buf, a)])
            (lo, hi) = full[2]
            check(near(lo, prop["sill"]) and near(hi, prop["head"]), key, name, "窗台或窗顶")
            w = max(b - a for a, b in full[:2])
            # 玻璃隔断采用图上两端净距，门窗表标称宽度按 50 mm 归整。
            check(near(w, prop["width"] / 1000, 0.0251), key, name, "窗洞宽度", w, prop["width"])
            if material == "pane":
                windows.add(prop["ref"])
                glass = list(vertices(doc, buf, attrs[material]))
                direction = 0 if full[0][1] - full[0][0] < 0.22 else 1
                levels = sorted({round(p[direction], 4) for p in glass})
                check(
                    len(levels) == 4
                    and near(levels[0], full[direction][0])
                    and near(levels[3], full[direction][1]),
                    key,
                    name,
                    "双面齐平",
                    levels,
                )
                check(near(w, 2) and near(lo, 1) and near(hi, 2.2), key, name, "洁净窗规格")
        if layer == "panel":
            check(
                {"wool", "trim"} <= attrs.keys() and ("jq" in attrs or "modular" in attrs),
                key,
                name,
                "岩棉夹芯构造",
            )
        if layer == "riser":
            (a, b), (c, d), (lo, hi) = bounds(vertices(doc, buf, attrs["return"]))
            (x, u), (y, v), (z, h) = bounds(vertices(doc, buf, attrs["al"]))
            check(
                near(b - a, 0.4) and near(d - c, 1.2) and near(lo, 0) and near(hi, prop["head"]) and hi > 2.8,
                key,
                name,
                "回风柱外形",
            )
            check(near(v - y, 1.1) and near(z, 0.15) and near(h, 1.05), key, name, "百叶尺寸或高度")
            check(
                (near(x, a) and prop["face"] == "西" and a > expected["width"] / 2)
                or (near(u, b) and prop["face"] == "东" and a < expected["width"] / 2),
                key,
                name,
                "百叶反向",
            )
            ports[prop["port"]] += 1
        if layer == "ceiling":
            low, high = bounds(vertices(doc, buf, attrs[prop["finish"]]))[2]
            check(near(low, prop["head"]), key, name, "吊顶净高", low)
            if prop["finish"] == "sealed":
                check(near(low, 2.8) and near(high, 2.85), key, name, "密封吊顶板厚")
        if layer == "floor":
            check(near(bounds(vertices(doc, buf, attrs[prop["finish"]]))[2][1], 0), key, name, "完成面")
    check(
        doors.keys() <= assemblies.keys() and all(n == 1 for n in assemblies.values()),
        key,
        "门扇或帘面缺少唯一门框",
    )
    audit = expected["audit"]
    check(layers["showerLeaf"] == 2 * count["FLS1424"], key, "风淋设备两端互锁门")
    check(set(curtains) == {c for c in count if c.startswith(("JLM", "KSM"))}, key, "卷帘未覆盖门洞")
    for ref, rows in curtains.items():
        check(
            set(rows.values()) == {len(rows)} and set(rows) == set(range(len(rows))),
            key,
            ref,
            "卷帘帘片不连续",
        )
    check(count == audit["schedule"], key, "门窗表与导出不符", count)
    check(layers["leaf"] == audit["leaves"] and layers["riser"] == audit["returns"], key, "漏导门扇或回风柱")
    for group, n in Counter(p["props"]["layer"] for p in prepared).items():
        check(layers[group] >= n, key, "缺少图层", group, n, layers[group])
    check(layers["shell"] and layers["top"] and layers["lights"] and layers["tray"], key, "缺少主体或机电")
    if key.endswith("1F"):
        check(layers["equipment"] > 0, key, "缺少首层设备")
    check(layers["proposal"] == len(expected.get("proposal", [])), key, "借光窗漏导")
    if key == "26-1F":
        check(layers["beams"] == 2 and near(expected["slab"], 5.2), key, "注塑原顶或梁缺失")
        check(
            not layers["ceiling"] and {"dust", "fireA", "fireB", "masonry", "jq"} <= finishes,
            key,
            "注塑区做法",
        )
    if audit["returns"]:
        check(windows == {f"J{i:02d}" for i in range(1, 12)}, key, "洁净窗编号")
        check(len(ports) == 4 and set(ports.values()) == {2}, key, "回风接管分组", ports)
        check(layers["joint"] == len(audit["ports"]), key, "接窗数量")
    print(
        key,
        "门窗和洞口",
        sum(count.values()),
        "平开门扇",
        layers["leaf"],
        "齐平观察窗",
        len(windows),
        "回风柱",
        layers["riser"],
    )
    return count, arcs, pending


def verify_all(path):
    release = json.loads((path / "release.json").read_text(encoding="utf-8"))
    check(len(release["floors"]) == 6, "楼层不全")
    total = Counter()
    arcs = pending = 0
    for key, floor in release["floors"].items():
        prepared = json.loads((path / (key + ".parts.json")).read_text(encoding="utf-8"))
        counts, n, review = verify_floor(path / (key + ".glb"), floor, prepared)
        total.update(counts)
        arcs += n
        pending += review
    check(arcs == release["arcCount"], "门弧数量", arcs, release["arcCount"])
    print("门弧", arcs, "段，标注开向复核", pending, "樘")
    check(total == release["schedule"], "未覆盖全部门窗表")
    print("GLB 实体核验通过", len(total), "种", sum(total.values()), "处")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "path", nargs="?", type=Path, default=Path(__file__).resolve().parents[2] / ".local" / "fitout"
    )
    verify_all(ap.parse_args().path)
