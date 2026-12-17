"""运行 python -m unittest discover -s 模型 -p 'test_*.py'。"""
import unittest

import ezdxf
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import door_codes as DC
import make_cad_dxf as M
from test_door_swings import sweep


class ShowerReviewTest(unittest.TestCase):
    def test_footprints_and_drawing_order(self):
        doc = ezdxf.new("R2010")
        doc.styles.new("RT_HEI")
        sh = M.Sheet.__new__(M.Sheet)
        sh.doc, sh.msp = doc, doc.modelspace()
        sh.xr = sh.yb = 0
        for key, expected in [("26栋1F", [1.88, 2.55 * 1.95, 1.30 * 1.28]),
                              ("26栋3F", [2.8]), ("28栋2F", [2.8])]:
            before = len(sh.msp)
            M.shower_detail(sh, key, DC.floor_items(key))
            areas = [Polygon([p[:2] for p in e.paths[0].vertices]).area / 1e6
                     for e in list(sh.msp)[before:] if e.dxftype() == "HATCH"]
            self.assertEqual(len(areas), len(expected))
            for actual, target in zip(sorted(areas), sorted(expected)):
                self.assertAlmostEqual(actual, target)
        order = dict(sh.msp.get_redraw_order())
        for hatch in sh.msp.query("HATCH"):
            self.assertEqual(hatch.dxf.layer, M.SHOWER_FILL)
            self.assertEqual(order[hatch.dxf.handle], "1")
            self.assertGreater(hatch.transparency, 0)
        self.assertEqual(len(order), 5)

    def test_openings(self):
        for key in ("26栋3F", "28栋2F"):
            fd = M.floor_data(key)
            sh = M.Sheet.__new__(M.Sheet)
            sh.msp = ezdxf.new().modelspace()
            sh.xr = sh.yb = 0
            M.draw_walls(sh, fd["walls"], M.shower_wall_cuts(key, fd["doors"]))
            walls = unary_union([Polygon([(y / 1000, -x / 1000) for x, y in e.get_points("xy")])
                                 for e in sh.msp.query("LWPOLYLINE")])
            x0, _, x1, y = DC._showers(key)[0]
            self.assertAlmostEqual(x1 - x0, 1.4)
            self.assertLess(walls.intersection(box(x0, y - 0.13, x1, y)).area, 1e-7)
        fd = M.floor_data("26栋1F")
        walls = unary_union([Polygon(pts) for lay, pts, closed, *_ in fd["plines"]
                             if lay == "稔田-洁净隔墙" and closed])
        for it in DC._cargo26():
            a, y, b, _ = it["seg"]
            section = box(a, y, b, y + 0.05)
            self.assertAlmostEqual(walls.intersection(section).area, section.area if it["sill"] else 0)

    def test_shower_not_an_escape_door(self):
        key = "26栋1F"
        M_, F = DC._mods()
        sw = M_.stair_shower(key, M_._wms())
        self.assertIsNone(DC.find(key, sw["seg"]))
        self.assertEqual(sum(r[0] == "FLS-SW" for r in DC.schedule_rows()), 1)
        ff = F.floor_fire(key, M_.floor_data(key))
        self.assertTrue(any(e["kind"] == "discharge" for e in ff["ex"]))
        self.assertFalse(any(list(e["seg"]) == sw["seg"] for e in ff["targets"]))
        self.assertFalse(any(e["kind"] == "discharge" for e in ff["ok"]))

    def test_exit_notes_follow_current_layout(self):
        import make_permit_walls as PW
        _, fire = DC._mods()
        key = "26栋1F"
        ff = fire.floor_fire(key, M.floor_data(key))
        self.assertEqual(len(ff["ok"]), 1)
        self.assertFalse(PW.wms_doors(key))
        self.assertIn("维持原洞口", "".join(PW.FLOOR_NOTES["new"][key]))
        for count in (1, 2):
            data = {key: dict(ff, ok=ff["ok"] * count)}
            row, = [s for k, _, s in fire.review_rows(data) if k == key]
            self.assertIn("候选外出口 %d 处" % count, row)
            self.assertEqual("须核定独立第二出口" in row, count < 2)

    def test_esd_inward_swing_hits_rack(self):
        fd = M.floor_data("28栋1F")
        door = next(d for d in fd["doors"] if d["seg"] == M._wms()["ESD28"]["pdoor"])
        rack = unary_union([box(*o["rect"]) for o in fd["objs"] if o["name"] == "R5"])
        self.assertTrue(sweep(door, fd["rooms"]).disjoint(rack))
        self.assertGreater(sweep(dict(door, out=False), fd["rooms"]).intersection(rack).area, 0)


if __name__ == "__main__":
    unittest.main()
