"""按 CAD 实际绘制的门弧检查相邻门扇。运行 python 模型/test_door_swings.py。"""
import unittest
from itertools import combinations

import ezdxf
from shapely.geometry import Polygon, box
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
        self.assertAlmostEqual(g.distance(pair), 0.171, places=3)

    def test_battery_passage(self):
        key = "28栋1F"
        fd = M.floor_data(key)
        aisle = next(r for r in fd["rooms"] if r["name"] == "电池仓通道")
        (bx, by), (ex, ey) = M.battery_gap(DC.floor_items(key))
        # 全开时电池仓东扇端点和人员门外缘在同一断面。线距未扣扇厚和五金。
        self.assertAlmostEqual(bx - ex, 0.96)
        self.assertAlmostEqual(by - ey, 1.35)
        strip = box(min(q[0] for q in aisle["rects"]), ey, bx, by)
        self.assertTrue(unary_union([box(*q) for q in aisle["rects"]]).covers(strip))
        for q in [o["rect"] for o in fd["objs"]] + M._wms()["COLS28"]:
            self.assertAlmostEqual(strip.intersection(box(*q)).area, 0)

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
