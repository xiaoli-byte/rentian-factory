"""各专业出图前核对高度表中的已定做法和建议值。"""
import unittest

import floors_upper as fu
import height_table as ht
import make_fitout_set as fit
import make_hvac_system as hv
import make_mep_coord as mep


class HeightTableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        head, rows = ht.table()
        cls.rows = {name: dict(zip(head[1:-1], cells)) for name, cells, _ in rows}

    def test_cleanroom_ceiling_and_lights(self):
        ceiling = self.rows["吊顶做法、吊顶底标高"]
        self.assertIn("不吊顶", ceiling["26栋1F"])
        self.assertIn("白色乳胶漆", ceiling["26栋1F"])
        self.assertIsNone(fit.CEIL_GRID_H["26栋1F"])
        for k in ("26栋3F", "28栋2F"):
            self.assertEqual(fit.CEIL_GRID_H[k], 2800)
            self.assertEqual(hv.CEIL_H[k], 2800)
            self.assertEqual(mep.CEIL_H, 2800)
            self.assertIn("不上人密封无尘板吊顶，底 2800", ceiling[k])
            self.assertIn("不上人", hv.CEIL_TXT[k])
            self.assertEqual(ht.CLEAN_TOP, ht.CLEAN_MM + ht.CLEAN_PANEL)
            self.assertEqual(ht.track_z(k), (2680,2750))
            self.assertEqual(ht.STATIC_TOTE-20, ht.TRACK_FLOOR)
            self.assertLess(ht.CLEAN_VEHICLE, ht.CLEAN_MM)
            self.assertIn("顶 2850", ceiling[k])
            self.assertIn("嵌入，灯面齐平 2800", self.rows["灯具安装高度"][k])
            self.assertNotIn("待定", hv.CEIL_TXT[k])
        self.assertEqual(ht.CLEAN_MM+ht.CLEAN_PANEL, 2850)
        for k, height in (("28栋1F",3000),("28栋3F",2800)):
            self.assertEqual(fit.CEIL_GRID_H[k], height)
            self.assertIn("无尘板吊顶，底 %d"%height, ceiling[k])

    def test_toilet_and_office_finished_height(self):
        import make_cad_dxf as cad
        import ceiling_layout as cl
        self.assertEqual(set(cad.toilets()), set(ht.ORDER[1:]))
        for k, wc in cad.toilets().items():
            self.assertEqual(wc["ceil"]["h"], 2.8)
            self.assertIn("底 2800",self.rows["卫生间隔板及顶棚"][k])
            self.assertEqual(mep.ceil_zone(dict(key=k,cgap=50),"卫生间",2800), (2900,"卫浴吊顶",2800))
        self.assertEqual(hv.CEIL_H["28栋3F"], 2800)
        self.assertEqual(cl.ac_height("28栋3F","N03"),2800)
        self.assertEqual(fu.WIN28_3F_TOP, 2.8)
        self.assertEqual(fu.WC_PANEL_MM, 2100)

    def test_clean_workshop_scope(self):
        by_key = {c["key"]: c for c in hv.CLEAN}
        self.assertEqual(set(fu.UPPER_CLEAN_ROOMS), {"26栋3F", "28栋2F"})
        for key, area in (("26栋3F", 732.1), ("28栋2F", 710.0)):
            self.assertEqual(round(fu.upper_clean_area(key), 1), area)
            self.assertTrue(by_key[key]["decided"])
            self.assertEqual(by_key[key]["rooms"], (fu.CLEAN_WORKSHOP, "更衣区"))
            self.assertEqual(mep.CEIL_ROOMS[key], by_key[key]["rooms"])
            self.assertIn("十万级", self.rows["吊顶做法、吊顶底标高"][key])
            self.assertIn("净化空调", self.rows["空调、风口"][key])
            self.assertIn("十万级", hv.CEIL_TXT[key])

    def test_stair_and_toilet_finishes(self):
        import make_cad_dxf as cad
        for key in ht.ORDER:
            cores = fu.FLOORS[key]["cores"] if key in fu.FLOORS else cad.floor_data(key)["rooms"]
            stairs, toilets = fit.finish_rects(key, cores, cad.toilets().get(key))
            self.assertEqual(len(stairs), 2)
            self.assertTrue(all(q[2] < 9.1 for q in stairs))
            self.assertEqual(bool(toilets), key != "26栋1F")
            if toilets:
                self.assertTrue(all(q[0] >= 12.4 and q[1] > 45 for q in toilets))
                area = sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in toilets)
                self.assertTrue(19 <= area <= 21.2, (key, area))
        self.assertNotEqual(fit.FINISH_COLORS[fit.STAIR_LAYER], fit.FINISH_COLORS[fit.WC_LAYER])

    def test_recommendations_and_constraints(self):
        for cells in self.rows.values():
            self.assertEqual(list(cells), ht.ORDER)
            self.assertNotIn("【待定】", "".join(cells.values()))
        for k in ht.ORDER:
            for v in ("照明开关 1300", "A 型插座 350", "B 型插座 1100", "空调插座 2700"):
                self.assertIn(v, self.rows["开关、插座"][k])
            self.assertIn(ht.REVIEW, self.rows["桥架、线槽、管廊"][k])
        self.assertIn("≥4350", self.rows["灯具安装高度"]["26栋1F"])
        self.assertIn("高架巷道建议灯底 4000", self.rows["灯具安装高度"]["28栋1F"])
        self.assertIn("≥%d" % mep.RACK_CLEAR, self.rows["桥架、线槽、管廊"]["28栋1F"])
