"""按建施、装施和机电共用的楼内坐标生成可单独选择的装修构件。"""

import math
from dataclasses import replace

import door_codes as dc
import height_table as ht
import make_cad_dxf as cad
import make_fitout_set as finish
from geometry import (
    Part,
    Run,
    borrowed_light,
    glazing,
    leaf,
    rectangles,
    same_line,
    union,
)
from shapely.geometry import box


class Floor:
    def __init__(self, key, hvac, mep):
        self.key, self.b = key, key[:2]
        self.first = key.endswith("1F")
        self.layout = hvac["W"]
        self.fd = hvac["fds"][key]
        self.fl = cad.FU.FLOORS.get(key)
        self.space = mep["space"][key]
        self.width, self.depth, self.t = (self.fd["shell"][i] for i in ("W", "D", "t"))
        self.slab = self.space["slab"] / 1000
        self.origin = next((b["ox"], b["oy"]) for b in self.layout["buildings"] if b["id"] == key[:3])
        self.parts = []
        self.doors, self.windows = dc.floor_items(key), dc.all_wins()[key]
        self.walls = [
            (Run.segment([*w["seg"][0], *w["seg"][1]], w["t"]), w["kind"])
            for w in self.fd["walls"] or cad.walls_from_rooms(self.fd)
        ]
        self.cols = self.layout["COLS" + self.b] if self.first else cad.FU.fl_cols(self.fl)
        self.cores = self.fd["rooms"] if self.first else self.fl["cores"]
        self.stairs, self.wet = finish.finish_rects(key, self.cores, cad.toilets().get(key))
        self.zones = self.space["ceil"]
        self.inside = box(self.t, self.t, self.width - self.t, self.depth - self.t)
        self.outlets = hvac["cducts"]["JK-28-2"]["units"][0]["outlets"] if key == "28栋2F" else []
        self.jq = cad.FU.UPPER_CLEAN_ROOMS.get(key, ())
        self.sw = cad.stair_shower(key, self.layout)
        self.upper_showers = [] if self.sw else dc._showers(self.key)
        self.arcs = {}
        self.panels = []
        self.joints = []
        self.daylight = []
        self.options = []

    def part(self, name, layer="fabric", **props):
        part = Part(name, layer, **props)
        self.parts.append(part)
        return part

    def local(self, rect):
        return tuple(round(v - self.origin[i % 2], 6) for i, v in enumerate(rect))

    def fit(self, sewing_windows=False, scheduled=False):
        self.scheduled = scheduled
        self.ground()
        self.envelope()
        if sewing_windows and self.key == "26栋2F":
            self.options = borrowed_light(self)
        self.partitions()
        if self.first:
            self.core_1f()
        if self.key == "26栋1F":
            self.injection()
        self.openings()
        self.showers()
        self.finishes()

    def ground(self):
        name = finish.FLOOR_FIN[self.key]
        mat = "aggregate" if self.first else "pu" if self.b == "26" else "paintFloor"
        p = self.part("楼板", "base")
        p.block((0, 0, self.width, self.depth), -0.12, -0.012, "concrete")
        areas = [
            ("PT-03 卫生间防滑砖", union(self.wet), "tile"),
            ("PT-04 楼梯间防滑砖", union(self.stairs), "step"),
        ]
        cores = [
            q for r in self.cores if "货梯" in r["name"] or r["name"].startswith("电房") for q in r["rects"]
        ]
        areas.append(("货梯井及电房原状", union(cores), "concrete"))
        if self.jq:
            clean = union([r for n in self.jq for r in self.zones[n][1]])
            areas.append(("PT-01A 洁净型 " + name, clean, mat + "Clean"))
        if self.key == "26栋1F":
            areas.append(
                (
                    "PT-01B 注塑防尘区 " + name,
                    union([self.local(q) for q in self.layout["CEIL26"]["rects"]]),
                    "dust",
                )
            )
        if self.key == "28栋1F":
            areas.append(("PT-02 防静电环氧自流平（建议）", box(*self.layout["ESD28"]["rect"]), "esd"))
        areas.append(("PT-01 " + name, self.inside, mat))
        rest = self.inside
        for title, shape, role in areas:
            zone = shape.intersection(rest)
            if zone.area < 0.001:
                continue
            p = self.part(title, "floor", area=round(zone.area, 2), finish=role)
            p.plate(zone, -0.012, 0, role)
            if role in ("tile", "step"):
                grid(p, zone, 0.30 if role == "tile" else 0.60, 0, 0.001, "grout")
            rest = rest.difference(zone)

    def envelope(self):
        w, d, t = self.width, self.depth, self.t
        p = self.part("原结构柱", "shell")
        for q in self.cols:
            p.block(q, 0, self.slab, "column")
        runs = {
            "W": Run(False, t / 2, 0, d, t),
            "E": Run(False, w - t / 2, 0, d, t),
            "S": Run(True, t / 2, t, w - t, t),
            "N": Run(True, d - t / 2, t, w - t, t),
        }
        p = self.part("原外墙与外窗", "shell")
        existing = self.part("原外门与卷帘箱", "existing", info="原洞口 · 保留外门示意，未计入新增门窗表")
        facade = cad.base_openings(self.key)
        if not facade:
            raise ValueError((self.key, "缺少原外墙门窗提取数据"))
        for side, wall in runs.items():
            cuts = []
            for it in self.doors:
                if not (it.get("ext") or it.get("link") or it["code"].startswith("JLM")):
                    continue
                r = Run.segment(it["seg"], t)
                if same_line(r, wall, t + 0.01):
                    cuts.append((r.a, 0, r.b, it["h"] / 1000))
            if self.first:
                opened = next(b["open"] for b in self.layout["buildings"] if b["id"] == self.key[:3])
                for a, b, h in opened.get(side, []):
                    if not any(
                        o["wall"] == side and o["kind"] != "窗" and min(b, o["s1"]) - max(a, o["s0"]) > 0.10
                        for o in facade
                    ):
                        cuts.append((a, 0, b, h))
            for o in sorted(facade, key=lambda item: item["kind"] == "窗"):
                if o["wall"] != side:
                    continue
                a, b = o["s0"], o["s1"]
                if any(min(b, v) - max(a, u) > 0.01 for u, _, v, _ in cuts) and o["kind"] != "窗":
                    continue
                if o["kind"] != "窗":
                    cuts.append((a, 0, b, o["height"]))
                    h = o["height"]
                    wall.frame(
                        existing, a - 0.035, b + 0.035, 0, h + 0.035, "anodized", 0.035, 0, t + 0.01, False
                    )
                    if "卷" in o["kind"] or o["kind"] == "门洞" and h >= 3:
                        wall.band(existing, a - 0.06, b + 0.06, h, h + 0.21, "al", 0.014, t + 0.11)
                        wall.band(existing, a, b, h - 0.075, h, "jamb", 0, 0.032)
                    elif o["kind"] == "门":
                        # 现状外门未列入新增门窗表，保留框和玻璃。
                        n = 2 if b - a > 1.2 else 1
                        for j in range(n):
                            s0, s1 = a + (b - a) * j / n, a + (b - a) * (j + 1) / n
                            wall.frame(existing, s0, s1, 0, h, "jamb", 0.074, 0, 0.046)
                            wall.band(existing, s0 + 0.074, s1 - 0.074, 0.074, h - 0.074, "glass", 0, 0.008)
                    continue
                # 新门只改所在窗的一段，保留未改的余窗。接管所在跨统一封板。
                reserved = union([(u, 0, v, 1) for u, _, v, _ in cuts])
                for lo, _, hi, _ in rectangles(box(a, 0, b, 1).difference(reserved)):
                    if hi - lo < 0.20:
                        continue
                    z, h = o["sill"], o["sill"] + o["height"]
                    cuts.append((lo, z, hi, h))
                    r = replace(wall, a=lo, b=hi)
                    ports = [q for q in self.outlets if side == "W" and lo <= q["y"] <= hi]
                    if ports:
                        holes = [
                            (q["rect"][1], q["under"] / 1000, q["rect"][3], q["top"] / 1000) for q in ports
                        ]
                        replace(r, t=0.04).fill(p, z, h, "sealPanel", holes)
                        for q in ports:
                            self.joints.append(q["port"])
                    else:
                        glazing(p, r, z, h, "exterior")
                        nx, ny = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}[side]
                        self.daylight.append([*r.xy((lo + hi) / 2, 0), hi - lo, z, h, nx, ny])
            wall.fill(p, 0, self.slab, "plaster", cuts)

    def partitions(self):
        p = self.part("新砌隔墙及原墙")
        liners = self.part("吊顶上封板", "plenum")
        for i, (r, typ) in enumerate(self.walls):
            cuts = []
            for win in self.windows + self.options:
                s = Run.segment(win["seg"], r.t)
                if same_line(s, r) and s.a >= r.a - 0.001 and s.b <= r.b + 0.001:
                    cuts.append((s.a, win["sill"], s.b, win["top"]))
            if typ == "玻璃":
                if not cuts:
                    raise ValueError((self.key, "玻璃未入门窗表", r))
                if self.first:
                    # 检验区墙段在绘图时已经按窗洞断开，补回窗上下实体和墙端。
                    replace(r, a=r.a - r.t / 2, b=r.b + r.t / 2).fill(p, 0, self.slab, "block", cuts)
                else:
                    r.fill(liners, ht.OFFICE_MM / 1000, self.slab, "gypsum")
            elif typ == "其它":
                r.fill(p, 0.1, 0.1 + cad.FU.WC_PANEL_MM / 1000, "stall")
            elif typ in ("洁净隔墙", "装配式", "原墙洁净覆板"):
                label = f"JQ{round(r.t * 1000)}" if typ == "洁净隔墙" else typ
                g = self.part(f"{label} · {i + 1:02d}", "panel", wall=typ, thickness=round(r.t * 1000))
                if typ == "原墙洁净覆板":
                    # 仅在洁净侧覆板，保留原墙另一侧，无开口。
                    replace(r, t=r.t - 0.012, axis=r.axis + 0.006).fill(p, 0, self.slab, "block")
                    r = replace(r, axis=r.axis - r.t / 2 + 0.006, t=0.012)
                top = ht.CLEAN_MM / 1000 if self.jq else self.slab
                r.panel(g, 0, top, cuts, -1 if typ == "原墙洁净覆板" else 0, typ == "装配式")
                if top < self.slab:
                    r.fill(liners, top, self.slab, "barrier")
            else:
                r.fill(p, 0, self.slab, "block", cuts)

    def injection(self):
        # 两道墙各自用真实厚度，两者共用 BRICK26 的洞口立面。
        for spec in self.layout["BRICK26"]:
            hor = spec["dir"] == "x"
            block = Run.rect(self.local(spec["rect"]), hor)
            skin = next(item for item in self.layout["PART26"] if ("北" if hor else "东") in item["name"])
            panel = Run.rect(self.local(skin["rect"]), hor)
            segments = [
                Run.rect(self.local(item["rect"]), hor)
                for item in self.layout["PART26"]
                if skin["name"] == item["name"]
            ]
            panel = replace(panel, a=min(s.a for s in segments), b=max(s.b for s in segments))
            holes = []
            for o in spec["opens"]:
                run = Run.rect(self.local(o["rect"]), hor)
                holes.append((run.a, o["lo"], run.b, o["hi"]))
            g = self.part(
                "注塑防尘区 · " + skin["name"].replace("洁净", "彩钢板"),
                "panel",
                thickness=round(panel.t * 1000),
                wall="彩钢板",
            )
            self.panels.append(panel)
            panel.panel(g, 0, self.slab, holes)
            p = self.part(
                spec["name"],
                "backing",
                thickness=round(block.t * 1000),
                info=f"通道面 {round(block.t * 1000)} mm 砌块 · 与车间侧洞口对齐",
            )
            beam = spec["beam"]
            z, h = beam["z0"], beam["z0"] + beam["h"]
            lintels = [Run.rect(self.local(q), hor) for q in beam["segs"]]
            omit = [(r.a, z, r.b, h) for r in lintels]
            for j, (q, structural) in enumerate(zip(spec["gz"], spec["gzAxis"], strict=True)):
                r = Run.rect(self.local(q), hor)
                omit.append((r.a, 0, r.b, self.slab))
                gz = self.part(
                    f"{'GZ3' if structural else 'GZ1'} · {spec['name'][0]}{j + 1}",
                    "backing",
                    member="GZ3" if structural else "GZ1",
                )
                r.fill(gz, 0, self.slab, "concrete", holes + [(v.a, z, v.b, h) for v in lintels])
            block.fill(p, 0, self.slab, "masonry", holes + omit)
            for r in lintels:
                r.fill(
                    self.part(
                        "QL · " + spec["name"], "backing", member="QL", info="腰梁 300×300 mm · 梁底 H2200 mm"
                    ),
                    z,
                    h,
                    "concrete",
                    holes,
                )
        p = self.part("原材料仓及中央供料区防火墙")
        for w in self.layout["FIRE26"]["walls"]:
            p.block(self.local(w["rect"]), w["z0"], min(self.slab, w["top"]), "firewall")

    def core_1f(self):
        p = self.part("首层楼梯及货梯间", "core")
        for r in self.cores:
            if "楼梯" not in r["name"] and not r["name"].startswith("电房"):
                continue
            x, y, u, v = r["rects"][0]
            north = y > self.depth / 2
            yp = y if north else v
            if r["name"].startswith("电房"):
                p.block((x - 0.06, y, x + 0.06, v), 0, self.slab, "firewall")
                p.block((x + 0.06, v - 0.06, u, v + 0.06), 0, self.slab, "firewall")
                continue
            slots = [(min(s[0], s[2]), 0, max(s[0], s[2]), 2.4 if s[0] > 8.5 else 2.1) for s in r["doors"]]
            if not north and self.sw:
                cx = (self.sw["seg"][0] + self.sw["seg"][2]) / 2
                radius = self.sw["opening"]["width"] / 2
                slots = [(cx - radius, 0, cx + radius, self.sw["opening"]["height"])]
            wall = Run(True, yp, x, u, 0.12)
            wall.fill(p, 0, self.slab, "inorganic", slots)
            if north:
                a, _, b, z = slots[-1]
                wall.band(p, a, b, 0, z, "steel")
                wall.band(p, (a + b) / 2 - 0.01, (a + b) / 2 + 0.01, 0, z, "gasket", -0.063, 0.01)
            s = next(s for s in self.layout["STAIRS1F"] if s["b"] == self.b and ("北" in s["name"]) == north)
            a, b, c = (s[i] - self.origin[0] for i in ("fx0", "fx1", "land1"))
            p.block((c, y, c + 0.12, v), 0, self.slab, "inorganic")
            if north:
                p.block((u - 0.12, y, u, v), 0, self.slab, "plaster")
            rise = s["H"] / (s["na"] + s["nb"] + 2)
            step_width = (b - a) / s["na"]
            well = (max(s["a"][0], s["b2"][0]) + min(s["a"][1], s["b2"][1])) / 2 - self.origin[1]
            for n, (start, end, lane, first) in enumerate(((a, b, "a", 0), (b, a, "b2", s["na"] + 1))):
                lo, hi = [coord - self.origin[1] for coord in s[lane]]
                step = step_width if end > start else -step_width
                for j in range(s["nb" if n else "na"]):
                    xa, xb = sorted((start + j * step, start + (j + 1) * step))
                    top = (first + j + 1) * rise
                    p.block((xa, lo, xb, hi), max(0, top - rise - 0.14) if n else 0, top, "step")
                    front = xb - 0.023 if n else xa + 0.01
                    p.block((front, lo, front + 0.013, hi), top, top + 0.002, "grout")
                    z = min(top + 0.9, self.slab - 0.01)
                    if top < z:
                        p.cyl("z", (xa + xb) / 2, well, top, z, 0.018, "steel")
                        p.block((xa, well - 0.028, xb, well + 0.028), z - 0.042, z, "steel")
            top = (s["na"] + 1) * rise
            p.block((b, y + 0.06, c, v - 0.06), top - 0.18, top, "step")
        if self.sw:
            g = self.layout["GOWN26"]
            p = self.part("西南入口 · 储物柜及洗手台", "core")
            for q in g["lockers"]:
                x, y, u, v = self.local(q[:4])
                p.block((x, y, u, v), 0, q[4], "trim")
                for j in range(round((u - x) / 0.4)):
                    xx = x + 0.4 * j
                    p.block((xx, y - 0.004, xx + 0.004, y), 0.05, q[4] - 0.05, "seam")
                    p.block((xx + 0.32, y - 0.012, xx + 0.345, y), 0.91, 1.02, "jamb")
            x, y, u, v = self.local(g["sink"][:4])
            p.block((x, y, u, v), 0, g["sink"][4], "ceramic")
            p.cyl("z", (x + u) / 2, v - 0.08, 0.89, 1.09, 0.016, "steel")

    def finishes(self):
        if self.wet:
            # 墙砖贴到吊顶，只在墙的卫生间一面铺贴。
            wet = union(self.wet)
            p = self.part("卫生间墙砖", "wet")
            # 直接取已裁洞的墙体立面，连原外墙、梯间侧墙一起处理，保留外窗。
            for host in self.parts:
                if host.props["layer"] not in ("shell", "fabric", "core", "portal"):
                    continue
                for material, x, y, z, u, v, h in host.boxes:
                    if material not in ("block", "plaster", "inorganic") or z >= ht.WC_MM / 1000:
                        continue
                    r = Run.rect((x, y, u, v), u - x > v - y)
                    for sign in (-1, 1):
                        edge = sign * (r.t / 2 + 0.003)
                        face = box(*r.rect_at(r.a, r.b, edge, 0.004)).intersection(wet)
                        for a, b, c, d in rectangles(face):
                            hi = min(h, ht.WC_MM / 1000)
                            p.block((a, b, c, d), z, hi, "ceramic")
                            for j in range(1, 10):
                                if z < j * 0.30 < hi:
                                    p.block(
                                        (a - 0.0005, b - 0.0005, c + 0.0005, d + 0.0005),
                                        j * 0.30,
                                        j * 0.30 + 0.002,
                                        "grout",
                                    )
                            t = Run.rect((a, b, c, d), r.horizontal)
                            for j in range(1, int(t.b / 0.6) + 1):
                                if t.a < j * 0.6 < t.b:
                                    t.band(p, j * 0.6, j * 0.6 + 0.002, z, hi, "grout", 0, 0.005)
        # 原顶分开建模，俯视时可隐藏，不将整层误画为吊顶。
        top = self.part(
            "原结构板底 · " + finish.CEIL_ORIG[self.b],
            "top",
            info=f"结构板底 H{round(self.slab * 1000)} mm · " + finish.CEIL_ORIG[self.b],
        )
        top.plate(
            self.inside.difference(union(self.stairs)),
            self.slab,
            self.slab + 0.02,
            "latex" if self.b == "26" else "spray",
        )
        top.plate(union(self.stairs), self.slab, self.slab + 0.02, "inorganic")

    def openings(self):
        for w in self.options:
            r = Run.segment(w["seg"], w["depth"])
            p = self.part(
                w["ref"] + (" · 固定借光观察窗" if self.scheduled else " · 拟增借光观察窗"),
                "proposal",
                ref=w["ref"],
                head=w["top"],
                sill=w["sill"],
                width=round((r.b - r.a) * 1000),
                depth=w["depth"],
                info=("固定借光观察窗" if self.scheduled else "拟增固定观察窗")
                + " · 3600×1600 mm · 窗台 900 mm · 窗顶 2500 mm",
                review=(
                    "变更-05 会审稿，详见建施-03、11、17、22。"
                    if self.scheduled
                    else "借光比选，未列入建施-03。"
                )
                + "开洞条件、过梁、玻璃及防火要求待设计复核。",
                **({"code": w["ref"], "fire": "待核"} if self.scheduled else {}),
            )
            glazing(p, r, w["sill"], w["top"], "borrowed", glass="clear")
        for i, w in enumerate(self.windows):
            code = w["code"]
            r = Run.segment(w["seg"], 0.12)
            hosts = [
                (s, t) for s, t in self.walls if same_line(r, s) and s.a <= r.a + 0.001 and s.b >= r.b - 0.001
            ]
            if code == "C2014":
                r = replace(r, t=next(x.t for x in self.panels if same_line(x, r)))
            elif code.startswith("FC甲"):
                r = replace(r, t=self.layout["FIRE26"]["t"])
            elif len(hosts) == 1:
                r = replace(r, axis=hosts[0][0].axis, t=hosts[0][0].t)
            else:
                raise ValueError((self.key, "未能唯一匹配窗与墙", code, r, hosts))
            tag = next(
                (g["ref"] for g in (self.fl or {}).get("clean_windows", []) if g["seg"] == w["seg"]), ""
            )
            kind = "flush" if tag else "partition" if code.startswith("BL") else "fixed"
            note = "固定双面齐平 · 周边密封" if tag else w["kind"]
            desc = f"{note}  {w['size']} mm  ·  H{round(w['sill'] * 1000)} 至 {round(w['top'] * 1000)}"
            p = self.part(
                f"{tag or ('窗%02d' % (i + 1))} · {code}",
                "window",
                code=code,
                ref=tag,
                info=desc,
                width=w["w"],
                sill=w["sill"],
                head=w["top"],
                fire=w["fire"],
            )
            glass = (
                "fireA"
                if w["fire"] == "甲级"
                else "fireB"
                if w["fire"] == "乙级"
                else ("screen" if kind == "partition" else "tempered" if code == "C2810" else "glass")
            )
            glazing(p, r, w["sill"], w["top"], kind, 0.2 if code == "C2014" else 0, glass)

        for i, d in enumerate(self.doors):
            code, name = d["code"], d["room"]
            h = d["h"] / 1000
            z = d.get("sill") or 0
            run = Run.segment(d["seg"], 0.12)
            title = f"{code} · {name or d['kind']}"
            props = dict(
                code=code,
                assembly=f"door-{i + 1}",
                info=f"{d['kind']}  {d['w']}×{d['h']} mm  {d['fire']}",
                width=d["w"],
                head=h + z,
                fire=d["fire"],
            )
            if code.startswith(("FLS", "HLS")):
                continue
            if d.get("link"):
                p = self.part(title, "portal", **props)
                run.frame(p, run.a, run.b, 0, h, "trim", 0.022, 0, self.t + 0.02, False)
                continue
            hosts = sorted(
                [
                    (min(abs(s.b - run.a), abs(s.a - run.b)), s, t)
                    for s, t in self.walls
                    if same_line(run, s, 0.10)
                ],
                key=lambda x: x[0],
            )
            host = hosts[0] if hosts and hosts[0][0] < 0.24 else None
            if host:
                run = replace(run, axis=host[1].axis, t=host[1].t)
            is_stair = self.first and name == "楼梯间"
            is_shutter = code.startswith(("KSM", "JLM"))
            injection = self.key == "26栋1F" and code == "M1221a"
            if injection:
                panel = next(s for s in self.panels if same_line(run, s, 0.05))
                run = replace(panel, a=run.a, b=run.b)
            if code.startswith("FM甲2021"):
                run = replace(run, t=self.layout["FIRE26"]["t"])
            if d["ext"]:
                run = replace(run, t=self.t, axis=self.t / 2 if run.axis < 1 else self.width - self.t / 2)
            a, b = run.a, run.b
            p = self.part(title, "portal", **props)
            wall = host[2] if host else "隔墙"
            glass = wall == "玻璃" and not d["fire"]
            if not (d["ext"] or is_stair or code.startswith(("FM甲2021", "JLM")) or injection):
                if wall in ("洁净隔墙", "装配式"):
                    cap = ht.CLEAN_MM / 1000 if self.jq else self.slab
                    run.panel(p, h, cap, demountable=wall == "装配式")
                    if cap < self.slab:
                        run.fill(self.part(title + " · 封堵", "plenum"), cap, self.slab, "barrier")
                elif glass:
                    run.fill(p, h, ht.OFFICE_MM / 1000, "glass")
                    run.fill(self.part(title + " · 封板", "plenum"), ht.OFFICE_MM / 1000, self.slab, "gypsum")
                else:
                    run.fill(p, h, self.slab, "block")
            if code.startswith("DK"):
                # 仅洞边收口，不产生门轴和叶片。
                run.frame(p, a - 0.012, b + 0.012, 0, h + 0.012, "trim", 0.012, 0, run.t + 0.01, False)
                continue
            if is_shutter:
                run.frame(p, a - 0.06, b + 0.06, 0, h + 0.06, "anodized", 0.06, 0, 0.14, False)
                run.band(p, a - 0.06, b + 0.06, h, h + 0.23, "al", 0.15, 0.26)
                # 分段上卷时每个条带保持原高。最上一段在卷箱内隐去。
                quick = code.startswith("KSM")
                n = math.ceil(h / (0.2 if quick else 0.1))
                for j in range(n):
                    strip = self.part(
                        f"{code} · 帘面 {j + 1:02}",
                        "curtain",
                        door=code,
                        assembly=props["assembly"],
                        info=props["info"] + " · 帘面材色待选样",
                        row=j,
                        rows=n,
                        head=h,
                    )
                    base = h * j / n
                    run.band(strip, a, b, base, base + h / n, "roller" if quick else "slat", 0, 0.025)
                    if j == 0:
                        run.band(strip, a, b, base, base + 0.045, "gasket", 0, 0.042)
                    elif not quick or j % 2 == 0:
                        run.band(
                            strip,
                            a,
                            b,
                            base,
                            base + (0.021 if quick else 0.009),
                            "jamb" if quick else "al",
                            0,
                            0.031,
                        )
                continue
            double = "双扇" in d["kind"]
            fire = bool(d["fire"])
            metal = "anodized" if glass else "jamb"
            run.frame(p, a, b, 0, h, metal, 0.045, 0, run.t + 0.014, False)
            run.frame(p, a + 0.039, b - 0.039, 0, h - 0.039, "gasket", 0.008, 0, 0.064, False)
            if fire and double:
                mid = (a + b) / 2
                run.band(p, mid - 0.145, mid + 0.145, h - 0.042, h - 0.009, "steel", run.t / 2 + 0.015, 0.026)
            if injection:
                run.frame(p, a, b, 0, h, "trim", 0.02, (run.t + 0.2) / 2, 0.2, False)
                run.band(
                    p,
                    (a + b) / 2 - 0.18,
                    (a + b) / 2 + 0.18,
                    h + 0.08,
                    h + 0.23,
                    "exit",
                    -run.t / 2 - 0.017,
                    0.034,
                )
            toward, hinge = self.swing(d, run)
            source = (
                "新建墙体图门弧"
                if tuple(d["seg"]) in self.arcs
                else "卫生间详图"
                if name == "工具间"
                else "现状梯间示意"
            )
            side = ("北" if toward == 1 else "南") if run.horizontal else ("东" if toward == 1 else "西")
            props["info"] += f" · 向{side}开"
            props["source"] = source
            # 门弧按图建模，单独提示需结合疏散方向复核的双扇门。
            props["checkSwing"] = bool(
                fire and double and ("组装车间" in name or (self.key == "26栋2F" and "南楼梯" in name))
            )
            p.props.update(props)
            m = "doorA" if d["fire"] == "甲级" else "doorB" if fire else "door"
            for j in range(2 if double else 1):
                s = a + 0.049 if j == 0 else (a + b) / 2 + 0.002
                e = (a + b) / 2 - 0.002 if double and j == 0 else b - 0.049
                obj = self.part(f"门扇 {i + 1}.{j + 1} · {title}", "leaf", **props)
                leaf(obj, run, s, e, h, bool(j) if double else hinge, toward, m, fire, glass)

    def swing(self, d, r):
        if tuple(d["seg"]) in self.arcs:
            return self.arcs[tuple(d["seg"])]
        if self.first and d["room"] == "楼梯间":
            return (1 if r.axis > self.depth / 2 else -1), False
        if d["room"] == "工具间":
            return -1, False
        raise ValueError((self.key, "门未匹配到开向", d))

    def showers(self):
        for q in [self.sw["rect"]] if self.sw else self.upper_showers:
            x, y, u, v = q
            p = self.part(
                "FLS-SW · 直通人员风淋" if self.sw else "FLS1424 · 人员风淋",
                "shower",
                code="FLS-SW" if self.sw else "FLS1424",
                assembly="shower",
                info=(
                    "原洞扩至 1450×2400 mm · 净宽 800 mm · 净高 2100 mm"
                    if self.sw
                    else "洞口 1400×2400 mm · 两端互锁 · 门净高 2100 mm"
                ),
            )
            if self.sw:
                start, end, _ = self.sw["ports"]["S"]
            else:
                # 设备门 790，轴线在整机宽度内偏置，按建施两端门弧取值。
                ports = [
                    s
                    for s in self.arcs
                    if x <= s[0] < s[2] <= u
                    and abs(s[1] - s[3]) < 0.001
                    and min(abs(s[1] - y), abs(s[1] - v)) < 0.06
                ]
                if len(ports) != 2 or len({(s[0], s[2]) for s in ports}) != 1:
                    raise ValueError((self.key, "风淋两端门弧", ports))
                start, _, end, _ = ports[0]
                p.props["info"] += f" · 门宽 {round((end - start) * 1000)} mm"
                p.props["deviceArcs"] = len(ports)
            p.props["clearWidth"] = round(1000 * (end - start))
            p.block(q, 2.16, 2.35, "steel")
            for side in (-1, 1):
                a, b = (x, start - 0.04) if side < 0 else (end + 0.04, u)
                p.block((a, y, b, v), 0, 2.16, "steel")
                for j in range(3):
                    for z in (0.48, 0.93, 1.38, 1.83):
                        s = b if side < 0 else a
                        p.cyl("x", y + (j + 1) * (v - y) / 4, z, s - 0.03, s + 0.03, 0.05, "anodized")
            for s in (y + 0.02, v - 0.02):
                r = Run(True, s, start - 0.04, end + 0.04, 0.035)
                r.frame(p, r.a, r.b, 0, 2.16, "jamb", 0.04, 0, 0.04, False)
                if self.sw:
                    # 首层两端按门净宽留洞，厂家未定，仅表达固定观看时的玻璃门外观。
                    r.frame(p, start, end, 0.01, 2.1, "anodized", 0.051, 0, 0.03)
                    r.band(p, start + 0.051, end - 0.051, 0.061, 2.049, "glass", 0, 0.01)
                    r.band(p, end - 0.118, end - 0.097, 0.89, 1.21, "steel", 0.034, 0.035)
                else:
                    seg = min(ports, key=lambda q: abs(q[1] - s))
                    toward, hinge = self.arcs[seg]
                    door = self.part(
                        "风淋互锁门 · " + ("南" if s < (y + v) / 2 else "北"),
                        "showerLeaf",
                        door="FLS1424",
                        assembly=p.props["assembly"],
                        info="风淋设备互锁门 · 闭合展示",
                        source="新建墙体图门弧",
                    )
                    leaf(
                        door,
                        replace(r, axis=seg[1]),
                        start + 0.002,
                        end - 0.002,
                        2.15,
                        hinge,
                        toward,
                        "steel",
                        glazed=True,
                    )
                r.band(p, r.a, r.b, 2.1, 2.14, "blue")
            if not self.sw:
                wall = next(
                    s
                    for s, t in self.walls
                    if s.horizontal and abs(s.axis - v) < 0.11 and min(abs(s.a - u), abs(s.b - x)) < 0.15
                )
                r = replace(wall, a=x, b=u)
                r.fill(p, 2.35, 2.40, "trim")
                r.panel(p, 2.4, ht.CLEAN_MM / 1000)
                r.fill(self.part("风淋门头封堵", "plenum"), ht.CLEAN_MM / 1000, self.slab, "barrier")
        if self.key == "26栋1F":
            for c in self.layout["CARGO26"]:
                if c.get("kind") == "person":
                    continue
                x, y, u, v = self.local(c["rect"])
                low = c.get("z0", 0)
                high = low + c["H"]
                a, b, z = c["open"][0]
                a, b = a - self.origin[0], b - self.origin[0]
                door = next(d for d in self.doors if d["room"] == c["name"])
                code = door["code"]
                p = self.part(
                    code + " · " + c["name"],
                    "shower",
                    code=code,
                    info=f"{door['kind']} {door['w']}×{door['h']} mm · 洞底 H{round((door.get('sill') or 0) * 1000)} mm",
                )
                for edge in (x, u - c["t"]):
                    p.block((edge, y, edge + c["t"], v), low, high, "steel")
                p.block((x, y, u, v), high - 0.07, high, "steel")
                if low:
                    p.block((x, y, u, v), low, low + 0.04, "steel")
                for s in (y + 0.03, v - 0.03):
                    r = Run(True, s, x, u, 0.06)
                    r.fill(p, low, high, "steel", [(a, low, b, low + z)])
                    r.band(p, a, b, low + z, low + z + 0.095, "blue", 0, 0.075)


def grid(p, shape, pitch, lo, hi, mat):
    if shape.is_empty:
        return
    x, y, u, v = shape.bounds
    for r in rectangles(shape):
        a, b, c, d = r
        for i in range(1, int((u - x) / pitch) + 1):
            s = x + i * pitch
            if a <= s < c:
                p.block((s - 0.002, b, s + 0.002, d), lo, hi, mat)
        for j in range(1, int((v - y) / pitch) + 1):
            s = y + j * pitch
            if b <= s < d:
                p.block((a, s - 0.002, c, s + 0.002), lo, hi, mat)
