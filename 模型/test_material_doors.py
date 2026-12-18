"""26栋一层三樘双扇门回归检查。"""
import unittest

import door_codes
import make_cad_dxf as cad
import material_doors


class MaterialDoorTest(unittest.TestCase):
    def test_sizes_and_schedule(self):
        doors = {it["room"]: it for it in door_codes.floor_items("26栋1F")}
        for name, code, h in (("原材料仓", "FM甲2021", 2100), ("中央供料区", "FM甲2021", 2100),
                              (material_doors.DELIVERY, "WM2021", 2100)):
            d = doors[name]
            self.assertEqual((d["kind"], d["code"], d["w"], d["h"]), ("双扇平开门", code, 2000, h))
        self.assertTrue(doors["中央供料区"]["out"])
        self.assertFalse(doors[material_doors.DELIVERY]["evac"])
        self.assertAlmostEqual(doors[material_doors.DELIVERY]["mid"][1], 6.35)

    def test_jambs(self):
        f = cad._wms()["FIRE26"]
        for key, x0, x1, h in (("door", 21.06, 23.06, 2.1), ("feedDoor", 20.56, 22.56, 2.1)):
            a, y, b, _ = f[key]
            self.assertEqual((a, b), (x0, x1))
            walls = [w for w in f["walls"] if w["side"] == "N" and w["rect"][1] < y < w["rect"][3]]
            self.assertTrue(any(w["z0"] == h and w["rect"][::2] == [a, b] for w in walls))
            self.assertFalse(any(w["z0"] == 0 and w["rect"][0] < b and w["rect"][2] > a for w in walls))
        self.assertEqual(f["room"]["doors"], [f["door"]])
        self.assertEqual([leaf[4] for leaf in f["leaves"]], [2.1] * 4)
        self.assertEqual((f["doorH"], f["feedDoorH"]), (2.1, 2.1))

    def test_window(self):
        import ezdxf
        m = ezdxf.new().modelspace()
        sh = type("Sheet", (), {"P": staticmethod(lambda x, y: (x, y))})
        pane = m.add_line((26.93, 9.63), (26.93, 5.35))
        jamb = m.add_line((26.87, 4.26), (26.87, 5.35))
        outline = m.add_lwpolyline([(26.87, 5.35), (27.05, 5.35), (27.05, 9.63), (26.87, 9.63)], close=True)
        material_doors.trim_window(m, sh, lambda _, x, y: (x, y), [26.85, 5.35, 27.05, 7.35])
        self.assertAlmostEqual(pane.dxf.start.y - pane.dxf.end.y, 2.28)
        self.assertEqual(jamb.dxf.end.y, 5.35)
        self.assertEqual(min(pt[1] for pt in outline), 7.35)
