"""各专业出图前核对高度表中的已定做法和建议值。"""
import unittest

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
            self.assertEqual(fit.CEIL_GRID_H[k], 3000)
            self.assertEqual(hv.CEIL_H[k], 3000)
            self.assertEqual(mep.CEIL_H, 3000)
            self.assertIn("无尘板吊顶，底 3000", ceiling[k])
            self.assertIn("嵌入，灯面齐平 3000", self.rows["灯具安装高度"][k])
            self.assertNotIn("待定", hv.CEIL_TXT[k])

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
