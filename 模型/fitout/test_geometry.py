"""不依赖项目图纸、Blender 或现场资料的几何回归。"""

from types import SimpleNamespace
import unittest

import ezdxf
from shapely.geometry import box
from shapely.ops import unary_union

from door_arcs import Plan
from geometry import Part, Run, glazing, leaf, rectangles, union, borrowed_light


class PanelTest(unittest.TestCase):
    def test_split_floor_leaves_holes(self):
        plate = box(0, 0, 7, 6).difference(union([(1, 1, 2, 4), (4, 0, 5, 6), (6, 3, 7, 4)]))
        pieces = [box(*q) for q in rectangles(plate)]
        self.assertTrue(plate.equals(unary_union(pieces)))
        self.assertAlmostEqual(sum(q.area for q in pieces), plate.area)

    def test_every_skin_and_cove_stops_at_door(self):
        cuts = [(0.7, 0, 1.9, 2.1), (2.3, 1, 4.3, 2.2)]
        holes = union(cuts)
        for horizontal in (True, False):
            r = Run(horizontal, 2, 0, 4.6, 0.06)
            p = Part("示例隔墙", "panel")
            r.panel(p, 0, 2.8, cuts)
            area = 0
            for mat, x, y, z, u, v, h in p.boxes:
                lo, hi = (x, u) if horizontal else (y, v)
                face = box(lo, z, hi, h)
                self.assertLess(holes.intersection(face).area, 1e-9, mat)
                if mat == "wool":
                    area += face.area
            self.assertAlmostEqual(area, 4.6 * 2.8 - holes.area)
            self.assertTrue(p.faces)
            for material, pts in p.faces:
                coords = [p[0] if horizontal else p[1] for p in pts]
                self.assertEqual(material, "cove")
                self.assertTrue(max(coords) <= 0.7 or min(coords) >= 1.9)

    def test_flush_gaskets_and_two_sides(self):
        for horizontal in (True, False):
            r = Run(horizontal, 4, 1, 3, 0.05)
            p = Part("固定窗", "window")
            glazing(p, r, 1, 2.2, "flush")
            self.assertEqual({b[0] for b in p.boxes}, {"pane", "gasket", "trim"})
            sheets = [b for b in p.boxes if b[0] == "pane"]
            self.assertEqual(len(sheets), 2)
            n = 2 if horizontal else 1
            self.assertAlmostEqual(sheets[0][n], r.axis - r.t / 2)
            self.assertAlmostEqual(sheets[1][n + 3], r.axis + r.t / 2)
            self.assertLess(sheets[0][n + 3], sheets[1][n])

    def test_door_mirrors(self):
        for horizontal in (True, False):
            r = Run(horizontal, 3, 1, 3, 0.1)
            for toward in (-1, 1):
                for high in (False, True):
                    p = Part("门扇", "leaf")
                    leaf(p, r, 1, 2, 2.1, high, toward, "doorA", fire=True)
                    self.assertEqual(tuple(p.props["pivot"]), r.xy(2 if high else 1, toward * 0.022))
                    # 平面按开向转 90 度后，门锁与门轴应在正确的一侧。
                    s = (-1 if high else 1) * p.props["swing"]
                    self.assertEqual(s if horizontal else -s, toward)
                    self.assertTrue({"steel", "closer", "doorA"} <= {b[0] for b in p.boxes})


class WindowStudyTest(unittest.TestCase):
    def plan(self):
        # 虚拟的三跨墙、南端通行口及北侧机位。
        return SimpleNamespace(
            depth=48,
            doors=[dict(code="DK3421", seg=(11, 0.3, 11, 3))],
            walls=[(Run(False, 11, a, a + 6.6, 0.1), "隔墙") for a in (3.5, 10.5, 17.5)],
            fl={"equip": [("高周波设备", [9, 22.6, 10, 23.3])]},
            daylight=[[20, y, 4.2, 1.2, 3.2, 1, 0] for y in (6.8, 13.8, 20.8)],
        )

    def test_three_spans_and_machine_offset(self):
        f = self.plan()
        windows = borrowed_light(f)
        self.assertEqual(len(windows), 3)
        self.assertEqual(windows[-1]["seg"][3], 21.9)
        for (r, _), win in zip(f.walls, windows):
            x, a, u, b = win["seg"]
            self.assertEqual(x, u)
            self.assertAlmostEqual(b - a, 3.6)
            self.assertAlmostEqual(win["top"] - win["sill"], 1.6)
            self.assertGreaterEqual(min(a - r.a, r.b - b), 0.6)
            self.assertNotIn("code", win)

    def test_changed_layout_stops_study(self):
        f = self.plan()
        f.walls.pop()
        with self.assertRaises(ValueError):
            borrowed_light(f)

    def test_shift_blocked_by_pier_stops_study(self):
        f = self.plan()
        f.fl["equip"][0][1][1] = 20
        with self.assertRaises(ValueError):
            borrowed_light(f)


class CadTest(unittest.TestCase):
    def model(self):
        doc = ezdxf.new()
        m = doc.modelspace()
        for x, y, angle in [(3, 2, 90), (5, 2, 180), (8, 6, 0)]:
            m.add_arc(
                (10000 - y * 1000, 12000 + x * 1000), 1000, angle, angle + 90, dxfattribs={"layer": "稔田-门"}
            )
        floor = SimpleNamespace(
            key="测试层",
            fd={"doors": []},
            doors=[
                dict(seg=(3, 2, 5, 2), kind="双扇平开门", room="车间"),
                dict(seg=(8, 5, 8, 6), kind="单扇平开门", room="内室"),
            ],
        )
        return doc, floor

    def test_rotated_frame(self):
        doc, floor = self.model()
        plan = Plan(doc)
        matches = plan.match(floor)
        self.assertEqual(matches[(3, 2, 5, 2)][0], 1)
        self.assertEqual(matches[(8, 5, 8, 6)], (1, True))
        plan.check()

    def test_missing_leaf_must_stop(self):
        doc, floor = self.model()
        m = doc.modelspace()
        m.delete_entity(m.query("ARC")[0])
        with self.assertRaises(ValueError):
            Plan(doc).match(floor)

    def test_unassigned_arc_must_stop(self):
        doc, floor = self.model()
        doc.modelspace().add_arc((0, 0), 1700, 0, 90, dxfattribs={"layer": "稔田-门"})
        plan = Plan(doc)
        plan.match(floor)
        with self.assertRaises(ValueError):
            plan.check()


if __name__ == "__main__":
    unittest.main()
