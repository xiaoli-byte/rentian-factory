"""核查上层彩钢板、窗洞、墙段尺寸及其他专业共用的几何。"""
import os
import unittest
from collections import Counter

from shapely.geometry import LineString, box
from shapely.ops import unary_union

import clean_partitions as cp
import floors_upper as fu
import make_cad_dxf as cad


class CleanPartitionTest(unittest.TestCase):
    def test_wall_palette_and_monochrome_patterns(self):
        self.addCleanup(setattr, cad, "DRAW_XDOORS", cad.DRAW_XDOORS)
        import make_permit_walls as permit
        from ezdxf.colors import aci2rgb
        import itertools
        import math
        names = ("稔田-洁净隔墙", "稔田-新建隔墙", "稔田-井道隔墙", "稔田-玻璃隔断")
        layers = {layer: c for layer, c, *_ in cad.LAYERS + permit.PW_LAYERS}
        self.assertEqual(layers["报建-窗"], layers[names[-1]])
        self.assertEqual(layers["稔田-原墙洁净覆板"], layers[names[0]])
        self.assertEqual([permit.FILL[n][0] for n in names], ["SOLID", "ANSI31", "ANSI37", None])
        # 避免青蓝相近、黑白后同纹及图例/实际窗线颜色漂移。
        for src in (layers, {n: permit.FILL[n][2] for n in names}):
            for a, b in itertools.combinations(names, 2):
                self.assertGreater(math.dist(aci2rgb(src[a]), aci2rgb(src[b])), 160)
        for n in names[1:]:
            self.assertEqual(permit.FILL[n][2], layers[n])

    def test_actual_clean_legend(self):
        self.addCleanup(setattr, cad, "DRAW_XDOORS", cad.DRAW_XDOORS)
        import make_permit_walls as pw
        import ezdxf
        from unittest.mock import patch
        for key in fu.UPPER_CLEAN_ROOMS:
            msp = ezdxf.new().modelspace()
            sh = cad.Sheet.__new__(cad.Sheet)
            sh.msp, sh.key = msp, key
            with patch.object(pw, "KIND", "new"):
                pw.legend(sh, msp, (0, 0, 42000, 29700), 100)
            shapes = list(msp.query('HATCH[layer=="报建-新建墙填充"]'))
            symbols = [e for e in msp.query("HATCH") if e.dxf.layer == pw.GLASS_FILL]
            self.assertEqual(len(symbols), 6)
            for base in symbols[::3]:
                self.assertEqual((base.dxf.pattern_name, base.dxf.color, base.rgb),
                                 ("SOLID", cad.GLASS_COLOR, None))
            self.assertEqual(sum(e.rgb == (248, 254, 255) for e in symbols), 4)
            samples = [e for e in shapes if e.paths[0].vertices[0][0] < 26900]
            panes = [box(*p.paths[0].vertices[0][:2], *p.paths[0].vertices[2][:2])
                     for p in shapes if p not in samples]
            self.assertEqual(len(panes), 4)
            self.assertAlmostEqual(unary_union(panes).area, (24*16.8 - 12*7.2)*100**2)
            self.assertFalse(unary_union(panes).contains(box(27600, 27600, 28600, 28100)))
            self.assertCountEqual([(e.dxf.pattern_name, e.dxf.color) for e in samples],
                                  [("SOLID", cad.PANEL_FILL), ("ANSI31", cad.BRICK_COLOR),
                                   ("ANSI37", cad.SHAFT_COLOR)])
            self.assertEqual(len(msp.query('LINE[layer=="报建-窗"]')), 3)
            texts = [e.dxf.text for e in msp.query("TEXT")]
            self.assertTrue(any("窗上 600" in s and "2800" in s for s in texts))
            self.assertTrue(any("H+2.800" in s for s in texts))
            self.assertEqual(sum("J01～J11" in s for s in texts), 1)
            self.assertEqual(sum("洁净彩钢板" in s for s in texts), 1)

    def test_wall_and_lining(self):
        for key, fl in fu.FLOORS.items():
            with self.subTest(floor=key):
                counts = Counter(w[-1] for w in fl["walls"])
                if key not in fu.UPPER_CLEAN_ROOMS:
                    self.assertEqual(counts[cp.PANEL] + counts[cp.LINED], 0)
                    self.assertFalse(fl.get("clean_windows"))
                    continue
                self.assertEqual((counts[cp.PANEL], counts[cp.LINED]),
                                 (18, 1) if key == "28栋2F" else (19, 0))
                cores = unary_union([box(*q) for c in fl["cores"] for q in c["rects"]])
                for h, axis, a, b, t, kind in fl["walls"]:
                    if kind not in (cp.PANEL, cp.LINED):
                        continue
                    mid = (a+b)/2
                    line = LineString([(a, axis), (b, axis)] if h else [(axis, a), (axis, b)])
                    self.assertFalse(cores.contains(line.interpolate(mid-a)))
                    if kind == cp.LINED:
                        self.assertEqual((axis, a, b), (17.75, .43, 3.67))
                self.assertEqual(cad.WALL_LAYER[cp.PANEL], "稔田-洁净隔墙")
                self.assertEqual(sum(d["id"] == fu.CLEAN_WORKSHOP and "乙级" in d["type"]
                                     for d in fl["doors_cad"] if d.get("id")), 4)

    def test_same_windows_in_plan_elevation_and_chain(self):
        for key in fu.UPPER_CLEAN_ROOMS:
            fl = fu.FLOORS[key]
            fd = cad.floor_upper(key)
            self.assertEqual([w["ref"] for w in fd["wins"]], [f"J{i:02}" for i in range(1, 12)])
            parts = []
            for h, axis, a, b, _, kind in fl["walls"]:
                if kind != cp.PANEL:
                    continue
                pieces = list(cp.panel_parts(fl, h, axis, a, b))
                self.assertAlmostEqual(sum(v-u for u, v, _ in pieces), b-a)
                parts.extend(win["ref"] for _, _, win in pieces if win)
            self.assertCountEqual(parts, [w["ref"] for w in fd["wins"]])
            obstacles = unary_union([box(*q) for q in fl["col_rects"]] +
                                    [LineString([s[:2], s[2:]]) for s in (d["seg"] for d in fd["doors"])] +
                                    [box(*q) for r in fl["rooms"] if r["name"]=="更衣区" for q in r["rects"]])
            for w in fd["wins"]:
                x, y, u, v = w["seg"]
                self.assertEqual((w["sill"], w["top"], w["fire"]), (1., 2.2, "乙级"))
                self.assertAlmostEqual(abs(x-u)+abs(y-v), 2.0)
                self.assertGreater(LineString([(x, y), (u, v)]).distance(obstacles), .15)
                axis, lo, hi = (y, x, u) if y == v else (x, y, v)
                chain = cp.dimension_chain(fl, y == v, axis+.0005)
                self.assertIn((lo, hi), list(zip(chain, chain[1:])))
            gaps = []
            for i, win in enumerate(fd["wins"]):
                x, y, u, v = win["seg"]
                for other in fd["wins"][:i]:
                    a, b, c, d = other["seg"]
                    if x == u == a == c or y == v == b == d:
                        gaps.append(round(1000 * LineString([(x,y),(u,v)]).distance(
                            LineString([(a,b),(c,d)]))))
            self.assertEqual(min(gaps), 850 if key=="28栋2F" else 1500)
            self.assertGreater(min(gaps), cp.MIN_PIER_MM)
            for name, q, *_ in fl["entries"]:
                if name == "风淋":
                    at = next(w[1] for w in fl["walls"] if w[0] and abs(w[1]-q[3]) < .1)
                    stations = cp.dimension_chain(fl, True, at)
                    self.assertIn((q[0], q[2]), list(zip(stations, stations[1:])))

    @unittest.skipUnless(os.environ.get("RT_WMS_DATA"), "需完整六层模型")
    def test_schedule_and_return_columns(self):
        import ceiling_layout as cl
        import door_codes as dc
        import make_hvac_system as hv
        air = hv.get_design()
        row, = [r for r in dc.schedule_rows() if r[0] == "FC乙2012"]
        self.assertEqual((row[2], row[5]), ("2000×1200", "22"))
        for key in fu.UPPER_CLEAN_ROOMS:
            columns = unary_union([box(*q) for _, q in cl.returns(air, key)])
            for w in dc.all_wins()[key]:
                a, b, u, v = w["seg"]
                self.assertGreater(LineString([(a, b), (u, v)]).buffer(w.get("t", .12)/2,
                                   cap_style="flat").distance(columns), .15)


if __name__ == "__main__":
    unittest.main()
