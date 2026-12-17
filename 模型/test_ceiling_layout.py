"""天花末端、轨道和管线净空的复算。完整六层校验使用本地出图快照。"""
import math
import os
import unittest
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

import ceiling_layout as cl
import make_hvac_system as hv
import make_mep_coord as mc


class CoordinationTest(unittest.TestCase):
    def test_grade_crossing(self):
        # 10m 末端累计降 260，前 2m 处取下游边，不能把整段坡降算到上游。
        a = mc._item("楼层", "水", "排水", "排水管", "水管", [(0, 0), (10, 0)], .1, 310, "支管",
                     rank=mc.RANK["排水"])
        b = mc._item("楼层", "暖", "风", "送风", "风管", [(1, -1), (1, 1)], 2, 200, "送风")
        path = LineString(a["pts"])
        start = mc.crossing_height(a, b, box(0, -.05, 2, .05), path)
        end = mc.crossing_height(a, b, box(8, -.05, 10, .05), path)
        self.assertEqual(end - start, 208)
        self.assertEqual(end, a["ct"] + a["hb"] + mc._gap(a, b) + b["hb"])

    def test_rail_clearance(self):
        for key in ("26栋3F", "28栋2F", "26栋2F"):
            track = cl.track(key)
            self.assertTrue(track.covers(Point(cl.route(key)["pick"])))
            for s in cl.route(key)["stations"]:
                self.assertTrue(track.covers(box(*s["stub"])))
        self.assertTrue(cl.loop_allowance("26栋3F").is_ring)
        self.assertTrue(cl.track("26栋1F").is_empty)

    def test_heat_balance(self):
        m = [{"name": "A01 280T"}]
        th = hv.injection_heat(m, [], {"G01": .5, "G04": .6}, 5, 100, 600, 3000, 450)
        self.assertEqual(th["machine"], 17.5)
        for case in th["cases"]:
            q = case["sensible"]
            self.assertAlmostEqual(q, sum(th["loads"].values()) + th["machine"] * case["frac"])
            self.assertEqual(case["flow"], math.ceil(3600*q/1.206/10))
            self.assertGreaterEqual(th["reserve"], case["coil"])
        self.assertGreaterEqual(th["reserve"], th["index"])


@unittest.skipUnless(os.environ.get("RT_WMS_DATA"), "六层出图数据未加载")
class ProjectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import make_power_system as ps
        cls.h = hv.get_design()
        cls.p = ps.get_design()
        cls.m = mc.get_design()

    def test_six_floors(self):
        for k in mc.ORDER:
            with self.subTest(k=k):
                fixed = cl.obstacles(self.h, k)
                track = cl.track(k)
                pts = unary_union([box(x-.15,y-.15,x+.15,y+.15) for x,y in cl.fire_points(k)])
                occupied = [box(*r) for _,r in cl.returns(self.h,k)]
                for kind,x,y,w,_ in cl.terminals(self.h,k):
                    if w:
                        q = box(x-w,y-w,x+w,y+w)
                        self.assertFalse(q.intersects(fixed) or q.intersects(pts))
                        self.assertFalse(any(q.intersects(p) for p in occupied))
                        if not track.is_empty:
                            self.assertGreaterEqual(track.distance(q), .35)
                            if kind == "ac":
                                self.assertGreaterEqual(track.distance(Point(x,y)), 1)
                        occupied.append(q)
                for l in self.p["lights"][k]["lamps"]:
                    self.assertFalse(l.get("conflict"))
                    x,y,a,b = l["x"],l["y"],l["w"]/2,l["h"]/2
                    q = box(x-a,y-b,x+a,y+b)
                    self.assertFalse(q.intersects(fixed) or q.intersects(pts))
                    self.assertFalse(any(q.intersects(p) for p in occupied))
                    if not track.is_empty:
                        self.assertGreaterEqual(track.distance(q), .35)
                    occupied.append(q)
                result = self.m["res"][k]
                self.assertEqual((result["cnt"]["A"],result["cnt"]["P"]), (0,0))
                self.assertFalse(any(s["kind"] in ("室内机和管线重叠", "和空中输送轨道重合") for s in result["special"]))
                heights = cl.heights(k)[1]
                z = next(s for s in self.m["scheme"][k] if s["zt"] == "不吊顶区")
                for t in ["duct_bot","spr","tray_bot","small_top"]:
                    self.assertIn(str(z["elev"][t]), heights)

    def test_fire_clearances(self):
        import make_fire_system as fire
        from shapely.geometry import MultiPoint
        params = fire.STD["P"]
        for key, floor in fire.get_design()["floors"].items():
            fixed = cl.obstacles(self.h, key)
            track = cl.track(key)
            supply = unary_union([box(x-w, y-w, x+w, y+w)
                                  for typ, x, y, w, _ in cl.terminals(self.h, key)
                                  if typ in ("hepa", "ac", "fresh")])
            pitch = params["spr_s_wh" if floor["wh"] else "spr_s"]
            for r in floor["regs"]:
                for pt in map(Point, r["det"]):
                    self.assertGreaterEqual(pt.distance(fixed), .5)
                    self.assertGreaterEqual(pt.distance(supply), 1.5)
                    if not track.is_empty:
                        self.assertGreaterEqual(pt.distance(track), .5)
                if r["det"]:
                    big = r["area"] > params["det_s_small"]
                    radius = params["det_r_big" if big else "det_r_small"]
                    protected = MultiPoint(r["det"]).buffer(radius, quad_segs=48)
                    self.assertLess(r["poly"].difference(protected).area, .0001)
                    self.assertGreaterEqual(len(r["det"]), r["det_need"])
                src = {b: a for a, b in r.get("spr_taps", [])}
                for i, a in enumerate(r["spr"]):
                    self.assertGreaterEqual(Point(a).distance(fixed), .1)
                    if not track.is_empty:
                        self.assertGreaterEqual(Point(a).distance(track), .35)
                    for b in r["spr"][i+1:]:
                        self.assertGreaterEqual(math.dist(a, b), 1.8)
                        if math.dist(src.get(a, a), src.get(b, b)) <= pitch+.001:
                            self.assertLessEqual(math.dist(a, b), pitch+.001)

    def test_water_routes(self):
        import make_water_system as ws
        for k, result in self.m["res"].items():
            self.assertFalse([s for s in result["special"]
                              if s["kind"] in ("水管和配电箱", "水管进电房、电池仓")], k)
        side = [p for p in ws.get_design()["pts"] if ws.side_waste(p)]
        self.assertEqual(len(side), 1)
        p = side[0]
        self.assertEqual(p["ws"], "28-FL-1")
        self.assertFalse(any("用水点 %d）" % p["no"] in i["label"]
                             for i in self.m["items"]["28栋1F"]))
        self.assertEqual(ws.branch_mid(p, (18.37, 47.72), (17.45, 48.5), True), (17.45, 47.72))

    def test_access(self):
        import floors_upper as fu
        import door_codes
        for k in fu.UPPER_CLEAN_ROOMS:
            fd = self.h["fds"][k]
            obs = [box(*q) for q in fu.fl_cols(fu.FLOORS[k]) + door_codes._showers(k)]
            obs += [box(*o["rect"]) for o in fd["objs"] if o.get("rect")]
            obs += [box(*r) for o in fd["rooms"] if "通道" in o["name"] for r in o["rects"]]
            obs += [LineString([s["seg"][:2], s["seg"][2:]]).buffer(.9) for s in fd["doors"]+fd["newdoors"]]
            obs += [box(b["pos"][0]-.35,b["pos"][1]-.45,b["pos"][0]+.35,b["pos"][1]+.45)
                    for b in self.p["boxes"].values() if b["key"] == k]
            for code,(x,y,u,v) in cl.returns(self.h,k):
                access = box(x,y,u+.6,v) if x < 9 else box(x-.6,y,u,v)
                self.assertFalse(any(access.intersects(o) for o in obs), (k,code))
                self.assertGreaterEqual(access.distance(cl.track(k)),.35)

    def test_power_and_air(self):
        t = self.h["clean"][0]["thermal"]
        self.assertEqual(sum(t["kw"].values()), self.p["floors"]["26栋1F"]["mach_kw"])
        self.assertGreaterEqual(t["capacity"], t["cases"][1]["sensible"])
        for c in self.h["clean"]:
            cd = self.h["cducts"][c["id"]]
            self.assertAlmostEqual(sum(u["q_ret"]+u["q_fresh"] for u in cd["units"]), c["v_hi"])
            self.assertAlmostEqual(sum(u["q_fresh"] for u in cd["units"]), c["fresh"])
