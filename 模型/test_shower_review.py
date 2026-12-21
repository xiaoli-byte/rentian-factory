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
        for key, expected in [("26栋1F", [1.4 * 2, 2.55 * 1.95, 1.30 * 1.28]),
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

    def test_installed_clearance_and_door_schedule(self):
        sw = M.stair_shower("26栋1F", M._wms())
        x0, y0, x1, y1 = sw["rect"]
        self.assertEqual(sw["width"], 1270)
        self.assertAlmostEqual(x1-x0, 1.4)
        self.assertAlmostEqual(y1-y0, 2.0)
        self.assertAlmostEqual(y1, sw["seg"][1] - 0.06)
        self.assertEqual(set(sw["ports"]), {"E", "N"})
        for a, b, h in sw["ports"].values():
            self.assertAlmostEqual(b-a, 0.8)
            self.assertEqual(round(h*1000), 2100)
            self.assertGreater(sw["height"], h)
        a, b, _ = sw["ports"]["N"]
        self.assertAlmostEqual(a+b, sw["seg"][0]+sw["seg"][2])
        self.assertEqual(DC.SHOWER_CLEAR, 2100)
        self.assertEqual(DC.SHOWER_H, 2400)
        self.assertEqual(sum(it["code"] == "FLS1424" for k in M.ORDER for it in DC.floor_items(k)), 2)
        low = [(k, it["code"], it["h"], it.get("sill")) for k in M.ORDER
               for it in DC.floor_items(k) if it["h"] < 2100]
        self.assertEqual(low, [("26栋1F", "HLS1012", 1200, 2.15)])

    def test_open_locker_area_below_return_flight(self):
        key = "26栋1F"
        w = M._wms()
        g = w["GOWN26"]
        self.assertTrue(g["merged"])
        self.assertNotIn("part", g)
        self.assertFalse(any(it["room"] == "更衣风淋室" for it in DC.floor_items(key)))
        self.assertEqual([m["rect"] for m in M.MANUAL_DEMO[key]],
                         [[2.61, 2.22, 2.73, 3.98], [2.61, 2.10, 6.51, 2.22]])
        stair = next(s for s in w["STAIRS1F"] if s["b"] == "26" and s["name"] == "西南楼梯")
        (x0, y0, x1, y1, height), = g["lockers"]
        self.assertEqual([round(1000 * v) for v in (x1 - x0, y1 - y0, height)], [2400, 450, 1800])
        self.assertAlmostEqual(x0 - M.stair_shower(key, w)["rect"][2], 1.15)
        self.assertAlmostEqual(y0 - stair["a"][1], 1.49)
        self.assertLessEqual(x1, stair["fx1"])
        self.assertLessEqual(y1, stair["b2"][1] + 1e-6)
        self.assertFalse(box(x0, y0, x1, y1).intersects(box(*g["sink"][:4])))

    def test_cargo_shower_opens_on_left_and_right(self):
        key = "26栋1F"
        sh = M.Sheet.__new__(M.Sheet)
        sh.doc = ezdxf.new("R2010")
        sh.doc.styles.new("RT_HEI")
        sh.msp, sh.xr, sh.yb = sh.doc.modelspace(), 0, 0
        M.shower_detail(sh, key, DC.floor_items(key))
        lines = [[(round(x), round(y)) for x, y in e.get_points("xy")]
                 for e in sh.msp.query("LWPOLYLINE") if e.dxf.layer == M.SHOWER_MARK]
        # 图左北端进，图右南端出。箭头穿过两道门，门帘之间不能画实墙。
        self.assertTrue(any(len(p) == 2 and p[0][0] < -41700 and p[1][0] > -39750
                            and p[0][1] == p[1][1] == 1475 for p in lines))
        for face in (-41700, -39750):
            curtain = [(a[1], b[1]) for p in lines for a, b in zip(p, p[1:])
                       if a[0] == b[0] == face and min(a[1], b[1]) >= 275
                       and max(a[1], b[1]) <= 2675]
            self.assertGreater(len(curtain), 1)
            self.assertLess(sum(abs(b - a) for a, b in curtain), 2400)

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
        self.assertEqual([d["name"] for d in PW.wms_doors(key)], ["原材料仓进料门"])
        self.assertFalse(any("进料门" in d["name"] for d in ff["targets"]))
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
