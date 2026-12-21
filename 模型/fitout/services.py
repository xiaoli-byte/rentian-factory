"""暖施、装施共用标高。风管只画图示外包，未定的管件和设备接口不作加工依据。"""

import math
from shapely.geometry import Point, box, LineString

import ceiling_layout as cl
import height_table as ht
from architecture import grid
from geometry import Run, union


def risers(f, hvac, ducts):
    masks = []
    for tag, rect in cl.returns(hvac, f.key):
        (branch,) = [
            u for u in ducts if u["kind"] == "净化回风管" and tag in (u.get("riser"), u.get("receiver"))
        ]
        x, y, u, v = rect
        east = x > f.width / 2
        sign = -1 if east else 1
        top = (branch["under"] if f.outlets else branch["top"]) / 1000
        port = branch["port"]
        p = f.part(
            tag + " · 通顶回风柱",
            "riser",
            ref=tag,
            head=top,
            port=port,
            info=f"1200×400 mm · 百叶 1100×900 mm · 底高 150 mm · 接 {port}",
            face="西" if east else "东",
            center=[(x + u) / 2, (y + v) / 2],
        )
        masks.append(rect)
        wall = Run.rect(rect, False)
        a, b = y + 0.05, v - 0.05
        wall.fill(p, 0, top, "return", [(a, 0.15, b, 1.05)])
        edge = sign * 0.2
        wall.frame(p, a, b, 0.15, 1.05, "al", 0.025, edge - sign * 0.014, 0.028)
        wall.band(p, a + 0.025, b - 0.025, 0.175, 1.025, "ductDark", 0, 0.012)
        for i in range(24):
            z = 0.175 + (i + 0.5) * 0.85 / 24
            # 百叶折面保留进风间隙，叶片与框料不超出柱前控制面。
            wall.band(p, a + 0.025, b - 0.025, z - 0.006, z + 0.006, "trim", edge - sign * 0.025, 0.041)
            wall.band(p, a + 0.025, b - 0.025, z - 0.011, z - 0.006, "al", edge - sign * 0.009, 0.009)
        center = (a + b) / 2
        wall.band(p, center - 0.01, center + 0.01, 0.175, 1.025, "al", edge - sign * 0.002, 0.004)
        for z in (0.075, 1.115, ht.CLEAN_MM / 1000 - 0.045):
            wall.band(p, y, v, z, z + 0.006, "seam", edge, 0.001)
        # 柱顶接口与实际接管投影重合，勿按吊顶底截短。
        path = LineString(branch["pts"]).buffer(branch["w"] / 2, cap_style=2)
        if path.intersection(box(*rect)).area < 0.05:
            raise ValueError((f.key, tag, "回风支管未落在柱顶"))
        for side in (-1, 1):
            b0 = y if side < 0 else v - 0.012
            wall.band(p, b0, b0 + 0.012, 0.075, top, "trim", edge, 0.002)
        p.props["clear"] = [x - 0.6 if east else u, y, x if east else u + 0.6, v]
    for q in f.outlets:
        p = f.part(
            q["port"] + " · 柱背接窗",
            "joint",
            ref=q["port"],
            info=f"{q['west']} + {q['east']} · 550×750 mm · 原窗内密封接驳",
        )
        x, y, u, v = q["rect"]
        lo, hi = q["under"] / 1000, q["top"] / 1000
        run = Run(False, (x + u) / 2, y, v, u - x)
        run.frame(p, y, v, lo, hi, "duct", 0.05)
        run.frame(p, y - 0.03, v + 0.03, lo - 0.03, hi + 0.03, "al", 0.034, -run.axis - 0.02, 0.035)
        run.band(p, y + 0.05, v - 0.05, lo + 0.05, hi - 0.05, "ductDark", 0, 0.008)
    if f.jq and not f.outlets:
        cd = hvac["cducts"][next(c["id"] for c in hvac["clean"] if c["key"] == f.key)]
        for i, ((x, y), (w, h), _) in enumerate(cd["units"][0]["takeoffs"], 1):
            a, b = (w + 100) / 2000, (h + 100) / 2000
            tag = f"U{i:02}"
            top = max(q["top"] for q in ducts if q.get("port") == tag) / 1000
            p = f.part(tag + " · 回风板底接口", "duct", ref=tag, info="至板底 · 屋面接口待核")
            p.block((x - a, y - b, x + a, y + b), top, f.slab, "duct")
    return masks


def route(p, data, mat, tray=False):
    """分段截面沿线扫掠。桥架横担与槽体分开，转接段按首尾标高插值。"""
    under = data["under"] / 1000
    delta = data.get("transition", 0) / 1000
    height = (data["top"] - data["under"]) / 1000 - abs(delta)
    path = LineString(data["pts"])
    w = data["w"]
    for a, b in zip(data["pts"], data["pts"][1:]):
        length = math.dist(a, b)
        if length < 0.001:
            continue
        nx, ny = (a[1] - b[1]) / length, (b[0] - a[0]) / length

        def point(s, off, z):
            x, y = a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s
            base = under - min(0, delta)
            if delta:
                base += path.project(Point(x, y), normalized=True) * delta
            return x + nx * off, y + ny * off, base + z

        def prism(start, end, left, right, lo, hi, material):
            pts = [
                point(s, o, t)
                for t in (lo, hi)
                for s, o in ((start, left), (end, left), (end, right), (start, right))
            ]
            for face in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                p.quad([pts[i] for i in face], material)

        if tray:
            prism(0, 1, -w / 2, w / 2, 0.04, height, mat)
            prism(0, 1, -w / 2 - 0.004, w / 2 + 0.004, height - 0.012, height, "steel")
            for j in range(max(1, round(length / 1.8))):
                s = (j + 0.5) / max(1, round(length / 1.8))
                ds = min(0.5, 0.018 / length)
                prism(s - ds, s + ds, -w / 2 - 0.04, w / 2 + 0.04, 0, 0.04, "anodized")
        else:
            spec = data.get("size") or data.get("bank", ())
            n = spec[0] if len(spec) == 3 else 1
            pitch = w / n
            for i in range(n):
                x = -w / 2 + i * pitch
                gap = 0.008 if n > 1 else 0
                prism(0, 1, x + gap, x + pitch - gap, 0, height, mat)
            for j in range(1, math.ceil(length / 1.5)):
                s = j / math.ceil(length / 1.5)
                prism(
                    s - 0.008 / length,
                    s + 0.008 / length,
                    -w / 2 - 0.004,
                    w / 2 + 0.004,
                    -0.002,
                    height + 0.002,
                    "rib",
                )


def structure(f):
    """结构底图未给梁边。沿用管综梁位比选 A，在实测梁底标高上表达明装空间。"""
    if f.key != "26栋1F":
        return []
    import mep_beams as beams

    if f.zones:
        raise ValueError("注塑一层不可生成吊顶区")
    bands = []
    columns = union(f.cols)
    for tag, _, role, corners, _ in beams.grid(f.cols, f.space, "A"):
        lo = corners[0][2] / 1000
        footprint = beams.footprint(corners).intersection(f.inside).difference(columns)
        # 同标高的结构柱与梁不重叠。十字相交时仅保留较深的梁体。
        bands.append((lo, role, footprint))
    runs = []
    occupied = columns
    for z, role, shape in sorted(bands, key=lambda b: b[0]):
        runs.append((shape.difference(occupied), z, role))
        occupied = occupied.union(shape)
    for label in sorted({name for _, _, name in runs}):
        items = [(shape, z) for shape, z, role in runs if role == label]
        z = items[0][1]
        part = f.part(
            label + " · 原顶明梁",
            "beams",
            head=z,
            info=f"梁底 H{round(z * 1000)} mm · 柱网方案 A 示意，梁位待复测 · 无吊顶",
        )
        for shape, _ in items:
            part.plate(shape, z, f.slab, "latex")
    return runs


def supports(f, p, runs, x, y, base):
    # 明装灯、空调吊杆落在梁或板底。不得从灯前画一张连续的平面。
    h = min([f.slab] + [z for shape, z, _ in runs if shape.covers(Point(x, y))])
    if h > base + 0.002:
        p.cyl("z", x, y, base, h, 0.006, "steel")
        p.block((x - 0.036, y - 0.036, x + 0.036, y + 0.036), max(base, h - 0.018), h, "anodized")


def services(f, hvac, mep, power):
    beams = structure(f)
    routes = mep["items"][f.key]
    holes = risers(f, hvac, routes)
    trays = f.part("配电桥架 · 横担及槽体", "tray")
    supply = f.part("风管 · 送风与排风", "supply")
    for it in routes:
        if it["grp"] == "桥架":
            route(trays, it, "tray", True)
        elif it["kind"] == "净化回风管":
            ref = it["id"].split("-")[-1]
            p = f.part(
                "回风 " + ref + " · " + it.get("port", ""),
                "duct",
                ref=ref,
                info=f"{it['label']} · 外包 H{it['under']} 至 {it['top']}",
                low=it["under"],
                high=it["top"],
                port=it.get("port", ""),
            )
            route(p, it, "duct")
        elif it["grp"] == "风管":
            route(supply, it, "supply")
    fixtures = f.part("灯具 · 密闭灯及吊灯", "lights")
    lamps = power["lights"][f.key]["lamps"]
    f.lamps = []
    for l in lamps:
        x, y, h = l["x"], l["y"], l["face_mm"] / 1000
        f.lamps.append([x, y, l["w"], l["h"], int(l["typ"] == "板灯"), h])
        a, b = l["w"] / 2, l["h"] / 2
        r = x - a, y - b, x + a, y + b
        holes.append(r)
        fixtures.block(r, h, h + 0.049, "trim")
        fixtures.block(
            (x - a + 0.018, y - b + 0.018, x + a - 0.018, y + b - 0.018), h - 0.0015, h + 0.001, "light"
        )
        if h > ht.CLEAN_MM / 1000 + 0.01:
            for side in (-1, 1):
                xx, yy = (x + side * a * 0.72, y) if a > b else (x, y + side * b * 0.72)
                supports(f, fixtures, beams, xx, yy, h + 0.049)
    f.ac = []
    terminals = {}
    for kind, x, y, r, no in cl.terminals(hvac, f.key):
        if kind == "return":
            continue
        if kind == "wall":
            p = f.part(no + " · 壁挂机", "terminal", terminal=kind)
            p.block((x - 0.45, y - 0.11, x + 0.45, y + 0.11), 2.31, 2.61, "trim")
            p.block((x - 0.38, y - 0.12, x + 0.38, y + 0.12), 2.33, 2.37, "ductDark")
            continue
        z = next(
            (level for level, rs in f.zones.values() if any(box(*q).covers(Point(x, y)) for q in rs)), None
        )
        if kind == "exhaust" and not z:
            continue
        z = (cl.ac_height(f.key, no) if kind == "ac" else z or 3000) / 1000
        if kind == "ac":
            f.ac.append([x, y])
        label = {"ac": "四向天花机", "hepa": "高效送风口", "fresh": "新风口", "exhaust": "排风口"}[kind]
        if kind not in terminals:
            terminals[kind] = f.part(label, "terminal", terminal=kind, count=0)
        p = terminals[kind]
        p.props["count"] += 1
        rect = x - r, y - r, x + r, y + r
        holes.append(rect)
        p.block(rect, z, z + 0.035, "trim")
        p.block(
            (x - r + 0.025, y - r + 0.025, x + r - 0.025, y + r - 0.025),
            z + 0.035,
            z + (0.35 if kind == "ac" else 0.3),
            "duct",
        )
        inner = r * 0.50 if kind == "ac" else r - 0.044
        p.block((x - inner, y - inner, x + inner, y + inner), z - 0.004, z, "vent")
        for j in range(-7, 8):
            offset = j * inner / 8
            p.block(
                (x - inner, y + offset - 0.006, x + inner, y + offset + 0.006), z - 0.008, z - 0.004, "trim"
            )
        if kind == "ac":
            if beams:
                # 明装四向天花机，保留箱体、吊点和面板之间的立体关系。
                if abs(z - 4.4) > 0.001:
                    raise ValueError((f.key, no, "空调面高应为 4400", z))
                p.props["info"] = "明装四向天花机 · 设备面 H4400 mm · 无吊顶"
                for i in (-1, 1):
                    for j in (-1, 1):
                        supports(f, p, beams, x + i * (r - 0.065), y + j * (r - 0.065), z + 0.35)
            for side in [-1, 1]:
                s = side * r * 0.83
                p.block((x + s - 0.028, y - 0.29, x + s + 0.028, y + 0.29), z - 0.005, z, "ductDark")
                p.block((x - 0.29, y + s - 0.028, x + 0.29, y + s + 0.028), z - 0.005, z, "ductDark")
    # 600 模数只沿各房间的板面布置。灯、风口、回风柱和结构柱扣洞。
    excluded = union(holes + list(f.cols))
    remaining = f.inside
    for name, (h, rects) in f.zones.items():
        clean = name in f.jq
        gypsum = name == "接待会议室"
        material = "sealed" if clean else "damp" if name == "卫生间" else "gypsum" if gypsum else "board"
        z = h / 1000
        depth = (ht.CLEAN_PANEL if clean else ht.GRID_DEPTH) / 1000
        zone = union(rects).intersection(remaining)
        remaining = remaining.difference(zone)
        plane = zone.difference(excluded)
        p = f.part(
            name + " · 吊顶",
            "ceiling",
            head=z,
            finish=material,
            info=f"下表面 H{h} mm" + (" · 600×600 密封无尘板 · 不上人" if clean else ""),
        )
        p.plate(plane, z, z + depth, material)
        if not gypsum:
            grid(p, plane, 0.6, z - 0.001, z, "seam")
            grid(p, plane, 0.6, z + depth, z + depth + 0.001, "seam")
