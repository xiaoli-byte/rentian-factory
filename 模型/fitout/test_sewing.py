"""用虚拟柱网验证会审图。无需正式图纸或设备数据。"""

import unittest
from io import StringIO

import ezdxf
from sewing_cad import corners, rectangle, update_plan
from sewing_schedule import CODES, FRAME, bounds, rows, validate, verify_plan


class SewingDrawingTest(unittest.TestCase):
    def setUp(self):
        self.doc = ezdxf.new("R2010", setup=True)
        self.doc.styles.add("RT_HEI", font="simhei.ttf")
        self.m = self.doc.modelspace()
        rectangle(self.m, 0, 0, 67200, 47520, "稔田-图框细线")
        self.m.add_text("26栋二层平面布置图", height=500).set_placement((2000, 2100))
        # 这张虚拟图向北为图纸左侧。四柱三跨，柱宽 400，柱间净距 6600。
        for x in (27000, 34000, 41000, 48000):
            for y in (5000, 10000, 15000, 20000, 25000):
                hatch = self.m.add_hatch(dxfattribs={"layer": "01-原建筑墙、柱填充"})
                hatch.paths.add_polyline_path(corners(x - 400, y, x, y + 500), is_closed=True)
        for x in (27000, 34000, 41000):
            rectangle(self.m, x - 50, 15200, x + 6650, 15300, "稔田-新建隔墙")
        self.windows = [
            {"ref": ref, "seg": [10.25, a, 10.25, a + 3.6], "sill": 0.9, "top": 2.5, "depth": 0.1}
            for ref, a in zip(CODES, [1.9, 8.9, 15.9])
        ]

    def draw(self):
        update_plan(self.m, "建施-17", self.windows, lambda m, points: None)

    def test_roundtrip(self):
        self.draw()
        out = StringIO()
        self.doc.write(out)
        out.seek(0)
        saved = ezdxf.read(out).modelspace()
        spans = verify_plan(saved, self.windows)
        for left, low, high, right, _ in spans:
            self.assertEqual([round(x) for x in (low - left, high - low, right - high)], [1500, 3600, 1500])
        self.assertEqual([r[0] for r in rows()], list(CODES))
        self.assertTrue(all(r[2] == "3600×1600" and r[4] == "待核" and r[5] == "1" for r in rows()))

    def test_missing_or_reordered_windows_are_not_a_revision(self):
        for broken in [self.windows[:-1], self.windows[::-1]]:
            with self.assertRaises(ValueError):
                validate(broken)
        self.windows[2]["top"] = 2.4
        with self.assertRaises(ValueError):
            validate(self.windows)

    def test_move_or_cover_glass_rejected(self):
        self.draw()
        first = next(e for e in self.m.query("LWPOLYLINE") if e.dxf.layer == FRAME)
        first.translate(15, 0, 0)
        with self.assertRaisesRegex(ValueError, "位置不符"):
            verify_plan(self.m, self.windows)
        first.translate(-15, 0, 0)
        rectangle(self.m, *bounds(first.get_points("xy")), "稔田-新建隔墙")
        with self.assertRaisesRegex(ValueError, "仍有实墙"):
            verify_plan(self.m, self.windows)

    def test_mismatched_tag_and_column_clash(self):
        self.draw()
        tag = next(e for e in self.m.query("TEXT") if e.dxf.text.startswith(CODES[0]))
        tag.dxf.text = CODES[-1]
        with self.assertRaisesRegex(ValueError, "编号"):
            verify_plan(self.m, self.windows)
        self.windows[0]["seg"] = [10.25, 0.2, 10.25, 3.8]
        with self.assertRaises(ValueError):
            verify_plan(self.m, self.windows)


if __name__ == "__main__":
    unittest.main()
