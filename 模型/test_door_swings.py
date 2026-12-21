"""按 CAD 实际绘制的门弧检查相邻门扇。运行 python 模型/test_door_swings.py。"""
import unittest
from itertools import combinations

import ezdxf
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import door_codes as DC
import floors_upper as FU
import make_cad_dxf as M


def sweep(door, rooms):
    """取一樘门各扇从关闭到全开的扇形并集，返回楼层局部坐标（m）。"""
    sh = M.Sheet.__new__(M.Sheet)
    sh.msp = ezdxf.new().modelspace()
    sh.xr = sh.yb = 0
    M.draw_door(sh, door, rooms)

    def local(p):
        return p.y / 1000, -p.x / 1000

    return unary_union([Polygon([local(a.dxf.center)] + [local(p) for p in a.flattening(0.01)])
                        for a in sh.msp.query("ARC")])


class DoorSwingTest(unittest.TestCase):
    def test_adjacent_swings(self):
        for key in M.ORDER:
            fd = M.floor_data(key)
            doors = list(fd["doors"])
            if M.DRAW_XDOORS:
                for d in fd.get("xdoors", []):
                    doors.append(dict(seg=d["seg"], type="单开" if d["w"] < 1.5 else "双开"))
            # 同一洞口可能同时来自房间表和防火隔墙，不能作为两樘门互撞。
            unique = {}
            for door in doors:
                seg = tuple(door["seg"])
                g = sweep(door, fd["rooms"])
                if not g.is_empty:
                    if seg in unique:
                        self.assertTrue(g.equals(unique[seg]), (key, seg))
                    unique[seg] = g
            for (a, ga), (b, gb) in combinations(unique.items(), 2):
                self.assertTrue(ga.disjoint(gb), (key, a, b))

    def test_aging_out_to_packaging(self):
        for key in FU.UPPER_CLEAN_ROOMS:
            fd, fl = M.floor_data(key), FU.FLOORS[key]
            door, = [d for d in fd["doors"] if d["room"] == "老化房" and d.get("out")]
            x, y, u, v = door["seg"]
            original, = [d for d in fl["doors_cad"] if d["seg"] == door["seg"]]
            self.assertEqual(original["swing"], "北")
            it = DC.find(key, door["seg"])
            self.assertEqual((it["code"], it["w"], it["h"], it["out"]), ("M1521", 1500, 2100, True))
            self.assertIn("向包装车间", it["note"])
            sweep_area = sweep(door, fd["rooms"])
            self.assertEqual(len(sweep_area.geoms), 2)
            for found, target in zip(sweep_area.bounds, (x, y, u, y + .75)):
                self.assertAlmostEqual(found, target)
            solids = unary_union([box(*q) for q in fl["col_rects"]] +
                                 [box(*o["rect"]) for o in fd["objs"]])
            self.assertTrue(sweep_area.disjoint(solids))
            for w in fl['clean_windows']:
                s = w["seg"]
                pane = LineString([s[:2], s[2:]]).buffer(w["t"]/2, cap_style="flat")
                self.assertGreaterEqual(sweep_area.distance(pane), .2999)

    def test_personnel_door(self):
        key = "28栋1F"
        fd = M.floor_data(key)
        seg = M._wms()["ESD28"]["pdoor"]
        door = next(d for d in fd["doors"] if d["seg"] == seg)
        other = next(d for d in fd["doors"] if d["room"] == "电池仓")
        it = DC.find(key, seg)
        self.assertEqual((it["kind"], it["w"], it["h"], it["evac"]), ("单扇平开门", 1200, 2100, True))
        battery = DC.find(key, other["seg"])
        self.assertEqual((battery["code"], battery["kind"], battery["fire"], battery["w"], battery["h"]),
                         ("FM甲1521", "双扇平开门", "甲级", 1500, 2100))
        self.assertTrue(it["out"] and battery["out"] and battery["evac"])
        g = sweep(door, fd["rooms"])
        self.assertAlmostEqual(g.bounds[0], seg[0] - 1.2)
        self.assertAlmostEqual(g.bounds[2], seg[0])
        pair = sweep(other, fd["rooms"])
        self.assertAlmostEqual(pair.bounds[1], other["seg"][1] - 0.75)
        self.assertAlmostEqual(pair.bounds[3], other["seg"][1])
        self.assertTrue(g.disjoint(pair))
        self.assertGreater(g.distance(pair), 1.25)

    def test_battery_recess(self):
        fd = M.floor_data("28栋1F")
        rooms = {r["name"]: r for r in fd["rooms"]}
        battery, aisle = rooms["电池仓"], rooms["电池仓通道"]
        x0, y, x1, _ = battery["doors"][0]
        self.assertAlmostEqual(y - rooms["电子仓防静电房"]["rects"][0][3], 1.10)
        self.assertEqual((x0, x1), (18.35, 19.85))
        store, path = [unary_union([box(*q) for q in room["rects"]]) for room in (battery, aisle)]
        bay = box(17.77, 42.90, 20.09, y)
        self.assertTrue(path.covers(bay))
        self.assertAlmostEqual(store.intersection(path).area, 0)
        self.assertTrue(store.union(bay).equals(box(17.77, 42.90, 26.49, 48.87)))
        walls = unary_union([LineString(w["seg"]) for w in M.walls_from_rooms(fd)])
        self.assertTrue(walls.covers(LineString([(20.09, 42.9), (20.09, y)])))
        self.assertTrue(walls.disjoint(LineString([(x0 + 0.01, y), (x1 - 0.01, y)])))
        self.assertTrue(walls.disjoint(LineString([(17.9, 42.9), (20, 42.9)])))

    def test_battery_passage(self):
        key = "28栋1F"
        fd = M.floor_data(key)
        (bx, by), (ex, ey) = M.battery_gap(DC.floor_items(key))
        self.assertAlmostEqual(bx - ex, 0.96)
        self.assertAlmostEqual(by - ey, 2.45)
        # 90° 全开。人员门板占 45 mm，电池仓门板平行于测宽方向，两侧另各预留 150 mm。
        lo, hi = M.battery_clear_band(ey)
        self.assertAlmostEqual(hi - lo, 2)
        self.assertGreaterEqual(lo - ey - 0.045, 0.15)
        self.assertGreaterEqual(by - hi, 0.15)
        # 备料区 2 m 主通道与门前净空错位 450 mm，沿折线两侧各量 1 m，检查整段。
        axis = M.battery_passage_axis(ey)
        strip = axis.buffer(1, cap_style="flat", join_style="mitre")
        floor = unary_union([box(*q) for r in fd["rooms"] if r["name"] in ("电池仓通道", "备料区")
                             for q in r["rects"]])
        self.assertTrue(floor.buffer(1e-7).covers(strip))
        for w in M.walls_from_rooms(fd):
            self.assertAlmostEqual(strip.intersection(LineString(w["seg"]).buffer(w["t"] / 2)).area, 0)
        for q in [o["rect"] for o in fd["objs"]] + M._wms()["COLS28"]:
            self.assertAlmostEqual(strip.intersection(box(*q)).area, 0)
        leaves = [box(x, by, x + 0.045, by + 0.75) for x in (bx - 1.5, bx - 0.045)]
        leaves.append(box(ex, ey, ex + 1.2, ey + 0.045))
        for leaf in leaves:
            self.assertTrue(strip.disjoint(leaf.buffer(0.15, join_style="mitre")))

    def test_toilet_entrances(self):
        for key in ("26栋3F", "28栋2F", "28栋3F"):
            fd = M.floor_data(key)
            for name in ("女卫门", "男卫门"):
                d, = [d for d in fd["doors"] if d["room"] == name]
                item = DC.find(key, d["seg"])
                x, y, u, v = d["seg"]
                self.assertAlmostEqual(abs(x-u) + abs(y-v), 0.8)
                self.assertEqual((item["kind"], item["code"], item["h"]), ("门洞", "DK0821", 2100))
                self.assertIn("不装门扇", item["note"])
                model, = [r for r in FU.cad_doors(FU.FLOORS[key]) if r["seg"] == d["seg"]]
                self.assertEqual(model["opening_h"] * 1000, item["h"])
                self.assertFalse({"swing", "hinge_end"} & model.keys())
                self.assertTrue(sweep(d, fd["rooms"]).is_empty)
                self.assertIn("无门扇", d["type"])
                line = LineString([(x, y), (u, v)])
                # 两端净开口内都是空的，复核墙厚和门垛，不能只检验中点。
                for wall in fd["walls"]:
                    poly = LineString(wall["seg"]).buffer(wall["t"]/2, cap_style="flat")
                    self.assertLess(line.intersection(poly).length, .00001, (key, name, wall))
            if key.startswith("28"):
                tool, = [it for it in DC.floor_items(key) if it["room"] == "工具间"]
                self.assertEqual(tool["kind"], "单扇平开门")
        row, = [r for r in DC.schedule_rows() if r[0] == "DK0821"]
        self.assertEqual(row[5], "6")
        self.assertEqual(set(row[6].split("、")), {"26栋3F×2", "28栋2F×2", "28栋3F×2"})

    def test_wc_26_3f_wash_recess(self):
        fd = M.floor_data("26栋3F")
        walls = unary_union([LineString(w["seg"]).buffer(w["t"]/2, cap_style="flat")
                             for w in fd["walls"]])
        # 匠芯 PM-04 的台盆、背墙和两侧折墙，单位 m。
        for q in ((14.92, 47.71, 16.16, 47.81), (16.06, 47.21, 16.16, 47.81),
                  (17.16, 47.21, 17.26, 47.81), (17.26, 47.71, 17.88, 47.81),
                  (14.82, 46.13, 14.92, 46.23)):
            self.assertTrue(walls.buffer(1e-7).covers(box(*q)))
        key = "26栋3F"
        spans = M.wc_dimensions.measurements(key, fd, M.toilets()[key], M.toilet_segments(key))
        self.assertEqual([spans[k].mm for k in ("男卫至台背墙", "盥洗台深", "分隔墙长")],
                         [2080, 500, 2860])
        sink = box(14.92, 47.21, 16.06, 47.71)
        self.assertAlmostEqual(walls.intersection(sink).area, 0)
        self.assertAlmostEqual(walls.intersection(box(14.92, 46.13, 16.16, 47.21)).area, 0)

    def test_toilet_panel_height(self):
        import height_table as ht
        self.assertNotIn("隔板", ht.wc_row("26栋1F"))
        labels = 0
        for key, wc in M.toilets().items():
            self.assertIn("隔板及隔间门板高2100", ht.wc_row(key))
            for room in wc["rooms"]:
                if room.get("label"):
                    self.assertEqual(M.toilet_lines(key, room).count("隔板高2100"), 1)
                    labels += 1
        self.assertEqual(labels, 8)

    def test_toilet_fixtures_match_plumbing(self):
        import make_water_system as ws
        from collections import Counter
        expected = {"26栋2F": (6, 0, 0, 2), "26栋3F": (5, 0, 2, 1), "28栋1F": (6, 0, 0, 2),
                    "28栋2F": (5, 0, 2, 1), "28栋3F": (3, 2, 2, 1)}
        for k, (pans, seated, urinals, sinks) in expected.items():
            wc = M.toilets()[k]
            counts = Counter(x["kind"] for x in wc["fixtures"])
            self.assertEqual((counts["蹲便器"], counts["坐便器"], counts["小便斗"]), (pans, seated, urinals))
            rows = [p for p in ws.POINTS if p["key"] == k and {"蹲便器", "坐便器"}.intersection(dict(p["fix"]))]
            self.assertEqual([sum(dict(p["fix"]).get(f, 0) for p in rows)
                              for f in ("蹲便器", "坐便器", "小便器", "洗手盆")], [pans, seated, urinals, sinks])
            segs = list(M.toilet_segments(k))
            # 每个便器前须有一扇斜向门，排除工具间的门。
            doors = [s for s in segs if len(s) == 5 and s[0] == s[-1] and
                     any(0.59 < ((x-u)**2+(y-v)**2)**0.5 < 0.61 and min(abs(x-u), abs(y-v)) > 0.1
                         for (x, y), (u, v) in zip(s, s[1:])) and s[0][0] < 16.8]
            self.assertEqual(len(doors), pans + seated, k)

    def test_wc_opening_label_keeps_hall_separate(self):
        self.addCleanup(setattr, M, "DRAW_XDOORS", M.DRAW_XDOORS)
        from make_permit_walls import wc_opening_tags
        for key in ("28栋2F", "28栋3F", "26栋3F"):
            sh = M.Sheet.__new__(M.Sheet)
            sh.msp = ezdxf.new().modelspace()
            sh.xr = sh.yb = 0
            items = DC.floor_items(key)
            tagged = [it for it in items if it["room"] in ("男卫门", "女卫门", "工具间")
                      or it["code"] == "DK1221"]
            self.assertFalse(wc_opening_tags(sh, [it for it in items if it["room"] != "女卫门"], key))
            self.assertEqual(wc_opening_tags(sh, items, key), {tuple(it["seg"]) for it in tagged})
            labels = [e.dxf.text for e in sh.msp.query("TEXT")]
            self.assertEqual(labels.count("宽1240×高2100"), 1)
            self.assertEqual(labels.count("DK1221 电梯厅"), 1)
            self.assertEqual(sum("DK0821" in t for t in labels), 1)
            self.assertEqual(sum("宽800×高2100" in t for t in labels), 1)
            self.assertEqual(sum("无门扇" in t for t in labels), 1)
            self.assertEqual(sum("宽780×高2100" in t for t in labels), 0)
            self.assertEqual(sum("工具间" in t for t in labels), int(key.startswith("28")))
            for it in tagged:
                self.assertAlmostEqual(LineString([it["seg"][:2], it["seg"][2:]]).length*1000, it["w"])
        main, = [it for it in DC.floor_items("26栋2F") if it["room"] == "卫生间门"]
        self.assertEqual(main["w"], 880)

    def test_wc_dimensions_between_faces(self):
        expected = {
            "28栋2F": (5100, 3630, 2760, 100, 2240, 1220, 1070, 1000, 950, 2800),
            "28栋3F": (5160, 3630, 2760, 100, 2300, 1220, 1070, 1060, 950, None),
            "26栋3F": (5300, 3760, 2960, 100, 2240, 1420, 1270, 1000, 1080, 2866),
            "26栋2F": (5300, 3760, 1340, 3160),
            "28栋1F": (5140, 3630, 1150, 3080),
        }
        for key, values in expected.items():
            wc = M.toilets()[key]
            fd = M.floor_data(key)
            spans = M.wc_dimensions.measurements(key, fd, wc, M.toilet_segments(key))
            fields = ("墙内总距", "进深")
            if "双排过道" in spans:
                fields += ("双排过道", "台前墙间")
            else:
                fields += ("男卫墙间", "隔墙", "女卫墙间", "男卫斗前", "男卫屏端", "女卫过道", "台前至洞内边", "厅内墙间")
                self.assertEqual(sum(spans[n].mm for n in fields[2:5]), spans["墙内总距"].mm)
                self.assertEqual(spans["男卫斗前"].mm-spans["男卫屏端"].mm, 150)
            self.assertEqual(tuple(spans[n].mm if n in spans else None for n in fields), values, key)
            hall = [r for r in fd["rooms"] if r["name"] == "电梯厅"]
            self.assertEqual(sum(M.wc_dimensions.hall_section(r, q, key)
                                 for r in hall for q in r["rects"]), int("厅内墙间" in spans))
            # 写 DXF 后读数必须等于实体两端距离，兼容只显示 TEXT 的查看器。
            sh = M.Sheet.__new__(M.Sheet)
            sh.msp = ezdxf.new().modelspace()
            sh.xr, sh.yb = 301725.2, -392169.6
            sh.msp.doc.dimstyles.new("RT_WDIM")
            n = M.wc_dimensions.draw(sh, key, fd, wc, M.toilet_segments(key), wall_plan=True)
            dims = list(sh.msp.query("DIMENSION"))
            self.assertEqual(n, len(dims))
            self.assertCountEqual([round(d.get_measurement()) for d in dims], [s.mm for s in spans.values()])
            for d in dims:
                self.assertEqual(d.dxf.layer, M.wc_dimensions.DIM_LAYER)
                note, = list(d.get_geometry_block().query("TEXT MTEXT"))
                self.assertEqual((note.dxftype(), note.dxf.text), ("TEXT", str(round(d.get_measurement()))))

    def test_wc_door_leaves_and_aisles(self):
        for key in ("28栋2F", "26栋3F", "28栋3F"):
            fd = M.floor_data(key)
            spans = M.wc_dimensions.measurements(key, fd, M.toilets()[key], M.toilet_segments(key))
            doors = {d["room"]: sweep(d, fd["rooms"]) for d in fd["doors"]
                     if d["room"] in ("男卫门", "女卫门")}
            self.assertEqual(len(doors), 2)
            self.assertTrue(all(d.is_empty for d in doors.values()))
            for name in ("男卫斗前", "男卫屏端", "女卫过道", "台前至洞内边"):
                s = spans[name]
                section = LineString([s.point(a, s.at) for a in (s.lo, s.hi)])
                self.assertTrue(section.disjoint(unary_union(list(doors.values()))), (key, name))

    def test_wc_open_leaf_spans_from_lines(self):
        expected = {"28栋2F": [], "26栋3F": [], "28栋3F": [],
                    "26栋2F": [2370], "28栋1F": [2330]}
        for key, values in expected.items():
            sh = M.Sheet.__new__(M.Sheet)
            sh.xr = sh.yb = 0
            sh.msp = ezdxf.new().modelspace()
            fd = M.floor_data(key)
            for d in fd["doors"]:
                if d["room"] in ("男卫门", "女卫门", "卫生间门", "洗手间"):
                    M.draw_door(sh, d, fd["rooms"])
            leaves = [[M.to_local(sh, x, y) for x, y in e.get_points("xy")]
                      for e in sh.msp.query("LWPOLYLINE")]
            spans = M.wc_dimensions.measurements(key, fd, M.toilets()[key], M.toilet_segments(key))
            rem = M.wc_dimensions.open_leaf_spans(spans, leaves)
            self.assertCountEqual([q.mm for q in rem.values()], values, key)

    def test_wc_dimensions_follow_partition(self):
        from copy import deepcopy
        import dxf_view
        key = "28栋2F"
        fd = deepcopy(M.floor_data(key))
        for w in fd["walls"]:
            if all(abs(p[0]-14.82) < .001 for p in w["seg"]):
                w["t"] += .02
        # 同轴但不相交的墙不改变本处的取值。
        fd["walls"].append({"kind": "隔墙", "t": .4, "seg": [(14.82, 5), (14.82, 13)]})
        spans = M.wc_dimensions.measurements(key, fd, M.toilets()[key], M.toilet_segments(key))
        self.assertEqual([spans[k].mm for k in ("墙内总距", "男卫墙间", "隔墙", "女卫墙间", "女卫过道")],
                         [5100, 2750, 120, 2230, 990])
        sh = M.Sheet.__new__(M.Sheet)
        sh.xr = sh.yb = 0
        doc = ezdxf.new()
        sh.msp = doc.modelspace()
        sh.msp.add_line((0, 0), (100, 100))
        M.wc_dimensions.add_view(sh, key, fd, M.toilets()[key])
        dxf_view.fit_view(doc)
        self.assertTrue(doc.views.has_entry("WC-28-2F"))
        self.assertTrue(doc.views.has_entry("ALL-PLANS"))
        self.assertEqual(tuple(doc.views.get("ALL-PLANS").dxf.center)[:2], (50, 50))

    def test_wc_trim_base_only_at_opening(self):
        key = "28栋2F"
        sh = M.Sheet.__new__(M.Sheet)
        sh.msp = ezdxf.new().modelspace()
        sh.xr = sh.yb = 0
        for y in (45.04, 45.24, 48.87):
            sh.msp.add_line(sh.P(17.76, y), sh.P(11.67, y), dxfattribs={"layer": "01-原建筑墙、柱"})
        M.clean_toilet_base(sh, key, list(sh.msp), M.floor_data(key)["doors"])
        lines = [(p.dxf.start.y, p.dxf.end.y, -p.dxf.start.x) for p in sh.msp.query("LINE")]
        for y in (45040, 45240):
            self.assertIn((11670, 14870, y), lines)
            self.assertIn((16110, 17760, y), lines)
        self.assertIn((17760, 11670, 48870), lines)
        self.assertEqual(len(lines), 5)

    def test_wc_water_legend_shares_points_without_covering_fixtures(self):
        from ezdxf.enums import TextEntityAlignment as TA
        import make_water_system as ws
        key = "28栋3F"
        sh = M.Sheet.__new__(M.Sheet)
        sh.msp = ezdxf.new().modelspace()
        sh.xr = sh.yb = 0
        M.draw_toilets(sh, key)
        sh.text("其他楼层", *sh.P(-50, 0), 150, "稔田-卫生间")
        ws.plan_draw(sh, sh.msp, key, M.floor_data(key), {"M": M, "TA": TA})
        tags = list(sh.msp.query("TEXT"))
        self.assertEqual([e.dxf.text for e in tags if e.dxf.layer == "稔田-卫生间"], ["其他楼层"])
        for p in ws.get_design()["pts"]:
            if p["key"] == key and p["name"] in ("男卫", "女卫"):
                tag, = [e for e in tags if e.dxf.text.startswith("%d   %s " % (p["no"], p["name"]))]
                self.assertIn("坐便器 1", tag.dxf.text)
                pos = tag.get_placement()[1]
                self.assertLess(M.to_local(sh, pos.x, pos.y)[1], 45.14)
                self.assertEqual(sum(e.dxf.text == str(p["no"]) for e in tags), 1)

    def test_wc_stacks_clear_fixtures_and_connect_to_main(self):
        import make_water_system as ws
        from shapely.geometry import Point
        from ezdxf.enums import TextEntityAlignment as TA
        design = ws.get_design()
        for bld, path in ws.MAIN_1F.items():
            self.assertEqual(path[0], design["risers"][bld[:2]+"-JL-1"]["pos"])
            self.assertEqual(path[0][0], path[1][0])
        for k in ws.ORDER:
            sh = M.Sheet.__new__(M.Sheet)
            sh.msp = ezdxf.new().modelspace()
            sh.xr = sh.yb = 0
            M.draw_toilets(sh, k)
            ws.plan_draw(sh, sh.msp, k, M.floor_data(k), {"M": M, "TA": TA})
            marks = [e for e in sh.msp.query('CIRCLE[layer=="水-立管"]')
                     if e.dxf.radius == ws.WC_STACK_MARK_MM]
            self.assertEqual(len(marks), 3, k)
            for mark in marks:
                c = mark.dxf.center
                pos = M.to_local(sh, c.x, c.y)
                self.assertTrue(any(Point(pos).distance(Point(xy)) < .0001
                                    for rid, xy in ws.WC_STACKS.items() if rid[:2] == k[:2]))
                for fx in M.toilets().get(k, {}).get("fixtures", []):
                    self.assertGreater(Point(pos).distance(box(*fx["box"])), mark.dxf.radius/1000, k)
            wc_issues = [s for s in design["issues"] if s.startswith(k+" 立管 ") and
                         any(rid in s for rid in ws.WC_STACKS)]
            self.assertEqual(wc_issues, [], k)
            self.assertFalse(any("示意点与蹲位重叠" in e.dxf.text for e in sh.msp.query("TEXT")))

    def test_wc_stacks_report_collision_in_each_affected_floor(self):
        import make_water_system as ws
        design = ws.get_design()
        old = dict(design["risers"]["28-JL-1"], pos=(12.9, 48.4))
        issues = ws.riser_issues({"28-JL-1": old}, [], M)
        for key in ("28栋1F", "28栋2F", "28栋3F"):
            self.assertIn(key + " 立管 28-JL-1 示意圆压住蹲便器", issues)

    def test_seated_wc_locations_and_clearance(self):
        import json
        import os
        import make_water_system as ws
        k = "28栋3F"
        with open(os.path.join(M.HERE, "卫生间_匠芯1128.json"), encoding="utf8") as f:
            original = json.load(f)[k]
        wc = M.toilets()[k]
        for room in wc["rooms"]:
            fixtures = [item for item in wc["fixtures"] if item["kind"] != "小便斗"
                        and any(box(*rect).contains(box(*item["box"]).centroid) for rect in room["rects"])]
            seat, = [q for q in fixtures if q["kind"] == "坐便器"]
            self.assertEqual(seat, min(fixtures, key=lambda q: q["box"][1]))
            self.assertEqual(room["count"]["坐便器"], 1)
            pt, = [p for p in ws.POINTS if p["key"] == k and p["name"] == room["name"]]
            self.assertEqual(dict(pt["fix"])["坐便器"], 1)
            shape = box(*seat["box"])
            old, = [q for q in original["fixtures"] if q["kind"] == "蹲便器" and
                    abs(box(*q["box"]).centroid.y - shape.centroid.y) < .001]
            self.assertFalse(any(box(*old["box"]).covers(LineString(s)) for s in wc["segs"]))
            front = 16.15 if room["name"] == "男卫" else 13.75
            # 整个门扇的 600 mm 转动半径外仍有不少于 30 mm 的图面余量。
            self.assertGreaterEqual(round((front-shape.bounds[2])*1000), 630)
        tool, = [d for d in M.floor_data(k)["doors"] if d["room"] == "工具间"]
        self.assertEqual(tool["type"], "单开")

    def test_packaging_doors(self):
        for key in ("26栋3F", "28栋2F"):
            fd = M.floor_data(key)
            openings = {r["name"]: r["doors"] for r in fd["rooms"]}
            for room, direction in (("电梯厅", "西"), ("治具房", "南")):
                seg, = [s for s in openings[room] if s in openings["包装车间"]]
                door = next(d for d in fd["doors"] if d["seg"] == seg)
                original = next(d for d in FU.cad_doors(FU.FLOORS[key]) if d["seg"] == seg)
                self.assertEqual(original["swing"], direction)
                g = sweep(door, fd["rooms"])
                axis = 0 if direction == "西" else 1
                self.assertAlmostEqual(g.bounds[axis + 2], seg[axis])
                self.assertAlmostEqual(g.bounds[axis], seg[axis] - (0.9 if axis == 0 else 0.75))


if __name__ == "__main__":
    unittest.main()
