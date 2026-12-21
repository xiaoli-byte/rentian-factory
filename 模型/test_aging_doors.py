"""老化房两扇门的门窗表、引线与尺寸回归。运行 python 模型/test_aging_doors.py。"""
import unittest

import ezdxf

import door_codes as DC
import make_cad_dxf as M


class AgingDoorTest(unittest.TestCase):
    def setUp(self):
        doc = ezdxf.new()
        self.sh = M.Sheet.__new__(M.Sheet)
        self.sh.msp = doc.modelspace()
        self.sh.xr = self.sh.yb = 0

    def test_each_pair_gets_one_label_and_two_tips(self):
        for key in DC.ORDER:
            rooms = M.floor_data(key)["rooms"]
            segs = M.aging_openings(rooms)
            items = DC.floor_items(key)
            if key not in ("26栋3F", "28栋2F"):
                self.assertFalse(segs)
                continue
            self.assertEqual(len(segs), 2)
            for seg in segs:
                door = DC.find(key, seg)
                self.assertEqual((door["w"], door["h"], door["fire"]), (1000, 2100, "乙级"))
            for layer in (M.ELEV_LAYER, "报建-门标注"):
                with self.subTest(key=key, layer=layer):
                    self.sh.msp.delete_all_entities()
                    result = M.aging_pair_tag(self.sh, rooms, items, layer)
                    self.assertEqual(result, set(segs))
                    texts = [e.dxf.text for e in self.sh.msp.query("TEXT")]
                    self.assertEqual(texts.count("洞口宽1000×高2100"), 1)
                    self.assertEqual(sum("2樘同" in t for t in texts), 1)
                    self.assertEqual(texts.count(M.door_elev(2100)), 1)
                    for seg in segs:
                        tip = self.sh.P(*DC.find(key, seg)["mid"])
                        ends = [e.get_points("xy")[-1] for e in self.sh.msp.query("LWPOLYLINE")]
                        self.assertEqual(ends.count(tip), 1)

    def test_no_grouping_for_missing_or_different_door(self):
        key = "28栋2F"
        rooms = M.floor_data(key)["rooms"]
        a, b = [DC.find(key, seg) for seg in M.aging_openings(rooms)]
        for items in ([a], [a, dict(b, h=2200)], [a, dict(b, fire="甲级")]):
            self.assertFalse(M.aging_pair_tag(self.sh, rooms, items, M.ELEV_LAYER))
            self.assertEqual(len(self.sh.msp), 0)


if __name__ == "__main__":
    unittest.main()
