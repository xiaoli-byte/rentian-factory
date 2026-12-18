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

    def test_same_network_is_not_automatically_a_joint(self):
        import mep_view
        main=dict(id="01",grp="水管",kind="给水管",sys="A",pts=[(0,0),(5,0)],w=.06,under=3000,top=3100)
        branch=dict(main,id="02",pts=[(2,0),(2,3)])
        self.assertEqual(len(mep_view.inspect_paths([main,branch])[2]),1)
        branch["pts"]=[(2,-1),(2,3)]
        with self.assertRaises(ValueError):
            mep_view.inspect_paths([main,branch])

    def test_slope_across_bend(self):
        import mep_view
        a=dict(kind="排水横支管",under=3300,top=3690)
        path=LineString([(0,0),(4,0),(4,6)])
        self.assertEqual(mep_view.profile(a,path,(4,1)),(3430,3560))
        self.assertEqual(mep_view.profile(a,path,(4,6)),(3300,3430))

    def test_parallel_rail(self):
        self.assertFalse(mc.rail_parallel((0,0),(10,0),(5,5),(5,-5)))
        self.assertTrue(mc.rail_parallel((0,0),(10,0),(5,0),(1,0)))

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

    def test_bathroom_services(self):
        by_floor = {r["key"]: r for r in self.h["exh"] if r.get("ach")=="wc"}
        self.assertEqual(set(by_floor),set(mc.ORDER[1:]))
        for k,e in by_floor.items():
            sp = self.m["space"][k]
            ceiling, rects = sp["ceil"]["卫生间"]
            self.assertEqual(ceiling,2800)
            self.assertTrue(any(box(*r).covers(Point(*e["pos"])) for r in rects))
            self.assertAlmostEqual(e["q"],50*math.ceil(e["area"]*2.8*10/50))
            seg, = [i for i in self.m["items"][k] if i.get("wc_exhaust")]
            self.assertGreaterEqual(seg["under"],2900)
            self.assertEqual(seg["under"],e["under"])
            if k!="28栋2F":
                self.assertLessEqual(seg["top"]+seg["ct"],sp["b_low"])
                continue
            self.assertTrue(seg["bay_only"])
            self.assertEqual((seg["under"],seg["top"]),(3150,3410))
            self.assertGreater(seg["under"]-2900,200)
            self.assertLessEqual(seg["top"]+seg["ct"],sp["slab"])
            short,=[i for i in self.m["items"][k] if i.get("window_link")]
            self.assertEqual(short["pts"][0],seg["pts"][-1])
            self.assertEqual(short["pts"][-1],e["louver"]["pos"])
            self.assertGreaterEqual(short["under"]-2900,40)
            self.assertGreaterEqual(sp["b_low"]-short["top"]-short["ct"],35)
            self.assertTrue(all(a["sys"]!=seg["sys"] for q in self.m["res"][k]["cross"] for a in (q["a"],q["b"])))
        self.assertTrue(all(z == 2800 for z, _ in self.m["space"]["28栋3F"]["ceil"].values()))

    def test_vertical_obstacles(self):
        for k in mc.ORDER:
            items=self.m["items"][k]
            risers=[(code,box(*r)) for code,r in cl.returns(self.h,k)]
            for e in self.h["exh"]:
                if e["key"]==k and e.get("neck"):
                    for name in ("fan_box","turn_box"):
                        g=box(*e[name])
                        self.assertFalse(cl.obstacles(self.h,k).intersects(g))
                        risers.append(("E16",g))
            # 柱身与高位风管可以平面错层，须由模型中的实际柱顶复核垂直余量。
            import mep_view
            tops={r["id"]:r["top"] for r in mep_view.build(self.m,self.h,self.p,k)["risers"]} if risers else {}
            for code,g in risers:
                for a in items:
                    if a["sys"]==code or (code.startswith("R") and a["kind"]=="净化回风管"):
                        continue
                    path=LineString(a["pts"]).buffer(a["w"]/2,cap_style=2,join_style=2)
                    if g.distance(path)<.05:
                        self.assertIn(code,tops)
                        self.assertGreaterEqual(a["under"]-tops[code],100,(k,code,a["id"]))
                for l in self.p["lights"][k]["lamps"]:
                    x,y,w,h=l["x"],l["y"],l["w"]/2,l["h"]/2
                    self.assertFalse(g.intersects(box(x-w,y-h,x+w,y+h)),(k,code,l))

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
                            self.assertGreaterEqual(track.distance(q), cl.TRACK_HALF)
                            if kind == "ac":
                                self.assertGreaterEqual(track.distance(Point(x,y)), 1)
                        occupied.append(q)
                blocked=cl.lamp_obstacles(self.m,k)
                for l in self.p["lights"][k]["lamps"]:
                    self.assertFalse(l.get("conflict"), l)
                    x,y,a,b = l["x"],l["y"],l["w"]/2,l["h"]/2
                    q = box(x-a,y-b,x+a,y+b)
                    self.assertEqual(l["face_mm"], cl.lamp_level(self.m["space"][k],l,q))
                    self.assertFalse(blocked(l,q),l)
                    self.assertFalse(q.intersects(fixed) or q.intersects(pts))
                    self.assertFalse(any(q.intersects(p) for p in occupied))
                    if not track.is_empty:
                        self.assertGreaterEqual(track.distance(q), cl.TRACK_HALF)
                    occupied.append(q)
                result = self.m["res"][k]
                self.assertEqual((result["cnt"]["A"],result["cnt"]["P"]), (0,0))
                self.assertFalse(any(s["kind"] in ("室内机和管线重叠", "和空中输送轨道重合") for s in result["special"]))
                heights = cl.heights(k)[1]
                z = next(s for s in self.m["scheme"][k] if s["zt"] == "不吊顶区")
                for t in ["duct_bot","tray_bot","small_top"]:
                    if t == "duct_bot" and k == "26栋1F":
                        self.assertNotIn("风管", z["svc"])
                        self.assertIsNone(z["elev"][t])
                    else:
                        self.assertIn(str(z["elev"][t]), heights)

    def test_underside_service(self):
        import height_table as ht
        import hvac_layout as hl
        for k in ht.CLEAN_KEYS:
            cd = self.h["cducts"]["JK-%s-%s"%(k[:2],k[3])]
            data = self.m["items"][k]
            clear = self.h["clear"][k]
            self.assertEqual(clear["panel_top"],2850)
            self.assertEqual(min(clear["gap_main"],clear["gap_sub"]),490 if k=="26栋3F" else 315)
            self.assertEqual(len(cd["hepa"]),36)
            self.assertEqual(len(cd["tails"]),sum("末端接管" in a["label"] for a in data))
            for a in data:
                if a["kind"]=="净化送风管":
                    self.assertGreaterEqual(a["under"],ht.CLEAN_MM+300)
                if a["grp"]=="桥架":
                    self.assertGreater(a["under"],ht.CLEAN_TOP)
            for x,y in cd["hepa"]:
                # 600 面板及下拆箱体的平面内不穿其他系统。
                hit=box(x-.30,y-.30,x+.30,y+.30)
                others=[a["id"] for a in data if a["kind"]!="净化送风管" and
                        hit.intersects(LineString(a["pts"]).buffer(a["w"]/2+.025,cap_style=2))]
                self.assertFalse(others,(k,x,y,others))
            if k=="28栋2F":
                for run in cd["units"][0]["lat"]:
                    self.assertEqual(run["size"][-1],200)
                    y=run["a"]
                    r=hl.bank_width(run["size"])/2000+.025
                    if min(abs(yn-y) for yn in cd["new_open"])>1:
                        self.assertTrue(any(lo<=y-r and y+r<=hi for lo,hi in self.h["win"][k]["W"]))
                self.assertEqual(sum(a["size"][-2]==500 for a in cd["tails"]),1)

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
            self.assertEqual(floor["n_spr"], 0)
            self.assertNotIn("spine", floor)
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
                self.assertFalse(r.get("spr"))
                self.assertFalse(r.get("spr_rows"))
                self.assertFalse(r.get("spr_link"))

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

    def test_three_dimensional_paths(self):
        import mep_view
        missing={f"E{e['no']}" for e in self.h['exh'] if not (e.get('size') and e.get('path'))}
        trials={}
        for k in mc.ORDER:
            model=mep_view.build(self.m,self.h,self.p,k)
            trials.update((t["code"],t) for t in model["trials"])
            for _,group,name,pts,_ in model["mesh"]:
                if group==8 and name.startswith("天花机"):
                    self.assertEqual(pts[0][2],cl.ac_height(k,name.split()[-1]))
            self.assertEqual(model["num"],len(self.m["items"][k]))
            self.assertTrue(all(t["gap"]>=t["req"] for t in model["cross"]))
            self.assertEqual(len({o[0] for o in model["mesh"] if o[1]<=6 and o[0][:1].isdigit()}),model["num"])
        self.assertEqual(missing,set(trials))
        self.assertEqual({t["code"] for t in trials.values() if not t["path"]},{"E3","E15"})
        self.assertIn(["060",130,100],trials["E18"]["tests"])
        self.assertIn(["L109",70,50],trials["E18"]["tests"])
        k="28栋2F"
        import make_water_system as ws
        num, = [p["no"] for p in ws.get_design()["pts"] if p["key"] == k and p["name"] == "卫生间外一处用水点"]
        mop,=[i for i in self.m["items"][k] if "用水点 %d）" % num in i["label"] and i["kind"]=="给水管"]
        self.assertTrue(mop.get("tee"))
        self.assertLess(mop["L"],.3)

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
                self.assertGreaterEqual(access.distance(cl.track(k)),cl.TRACK_HALF)

    def test_return_revision(self):
        from shapely.geometry import Polygon
        import mep_view
        for k,n,adjacent,taps in [("26栋3F",8,5,4),("28栋2F",8,2,0)]:
            model=mep_view.build(self.m,self.h,self.p,k)
            self.assertEqual(len(model["risers"]),n)
            self.assertEqual(sum(r["dist"]==50 for r in model["risers"]),adjacent)
            self.assertTrue(all(r["dist"]>=50 and min(r["track"],r["access"])>0 for r in model["risers"]))
            mesh=model["mesh"]
            self.assertEqual(sum(g==18 for _,g,*_ in mesh),11)
            self.assertEqual(sum(g==1 and a.startswith("U") for a,g,*_ in mesh),taps)
            ids={a for a,g,*_ in mesh if g==1}
            for mode,case in model["study"].items():
                self.assertFalse(ids.intersection(t["id"] for t in case["runs"]+case["extra"]),(k,mode))
            solids=[(a,g,Polygon([v[:2] for v in vertices]),min(p[2] for p in vertices),max(p[3] for p in vertices))
                    for a,g,_,vertices,_ in mesh]
            # 回风管、柱和上翻段与其他外包逐件复核。穿吊顶的收口及检修带不按实体计。
            for a,g,shape,lo,hi in solids:
                if g!=1:
                    continue
                for b,f,region,bot,top in solids:
                    if f not in (1,10,19) and min(hi,top)>max(lo,bot):
                        self.assertLess(shape.intersection(region).area,1,(k,a,b))
            # 保证每段回风都有来源，立管两端接入的确是该组的两条支路。
            used=set()
            for r in model["risers"]:
                self.assertIn(r["seg"],r["segments"])
                # 西柱同时接入东侧横管和本地低位百叶，横管按东柱只计一次。
                if r["id"]!=r.get("receiver"):
                    self.assertFalse(used.intersection(r["segments"]))
                    used.update(r["segments"])
                port=r["port"]
                if port.startswith("U"):
                    g,=[s[2] for s in solids if s[0]==port]
                    end,=[s[2] for s in solids if s[0]==r["segments"][-1]]
                    self.assertGreater(g.intersection(end).area,0)
                else:
                    start,=[s[2] for s in solids if s[0]==r["segments"][0]]
                    self.assertGreaterEqual(start.bounds[0],200)
                    west,=[g for tag,_,g,*_ in solids if tag==r["receiver"]]
                    stub,=[g for tag,_,g,*_ in solids if tag==port]
                    self.assertGreater(start.intersection(west).area,0)
                    self.assertTrue(west.touches(stub))
                    self.assertLess(stub.bounds[0],0)
            self.assertEqual(used,{a for a in ids if a.isdecimal()})
            routes=[item["id"] for item in self.m["items"][k]]
            self.assertEqual(len(routes),len(set(routes)))

    def test_return_branch_capacity_and_path(self):
        import mep_view
        import hvac_layout as hl
        for k,system in mc.CLEAN_FLOOR.items():
            cd=self.h["cducts"][k]
            unit,=cd["units"]
            branches=[a for a in self.m["items"][system] if a["kind"]=="净化回风管"]
            ports={r["source"] for r in branches}
            receivers={r["receiver"] for r in branches if r.get("receiver")}
            self.assertEqual(ports|receivers,set(cd["ret_ids"]))
            self.assertFalse(ports & receivers)
            local=sum(t["local"] for t in unit.get("outlets",[]))
            self.assertAlmostEqual(local+sum(r["flow"] for r in branches if r["riser"]),unit["q_ret"])
            self.assertEqual(len({r["port"] for r in branches}),4)
            for tag in ports:
                pipes=[a for a in branches if a["source"]==tag]
                leg,=[r for r in pipes if r["riser"]]
                for a in pipes:
                    n,w,h=(1,*a["size"]) if len(a["size"])==2 else a["size"]
                    self.assertGreaterEqual(hl.duct_v(a["flow"]/n,(w,h)),2)
                    self.assertLessEqual(hl.duct_v(a["flow"]/n,(w,h)),5)
                    self.assertEqual(a["flow"],leg["flow"])
                    self.assertGreaterEqual(a["under"]-2850,70)
                # 相邻分段的水平外包须相接，高程须连续，弯头按完整转角外包检查。
                shapes=[LineString(a["pts"]).buffer(a["w"]/2,cap_style=2) for a in pipes]
                for j,(a,b) in enumerate(zip(pipes,pipes[1:])):
                    self.assertLess(shapes[j].distance(shapes[j+1]),1.e-6)
                    def ends(r):
                        return [mep_view.profile(r,LineString(r["pts"]),p) for p in r["pts"]]
                    self.assertEqual(ends(a)[-1],ends(b)[0])
            for i,a in enumerate(branches):
                g=LineString(a["pts"]).buffer(a["w"]/2,cap_style=2)
                for b in branches[i+1:]:
                    if a["source"]!=b["source"]:
                        self.assertLess(g.intersection(LineString(b["pts"]).buffer(b["w"]/2,cap_style=2)).area,1.e-8)
                if g.intersects(cl.track(system).buffer(cl.TRACK_HALF)):
                    self.assertGreaterEqual(a["under"],3050)
            for _,size,flow in unit.get("takeoffs",[]):
                self.assertLessEqual(hl.duct_v(flow,size),5)

    def test_west_outlets(self):
        import hvac_layout as hl
        import mep_view
        k="28栋2F"
        model=mep_view.build(self.m,self.h,self.p,k)
        win=self.h["win"][k]
        self.assertEqual(len(model["outlets"]),4)
        self.assertEqual(len({tuple(t["span"]) for t in model["outlets"]}),3)
        self.assertEqual(len({r["port"] for r in model["risers"]}),4)
        self.assertAlmostEqual(sum(o["flow"] for o in model["outlets"]),model["plant"]["ret"])
        for o in model["outlets"]:
            pair=[r for r in model["risers"] if r["port"]==o["port"]]
            self.assertEqual({r["id"] for r in pair},{o["west"],o["east"]})
            self.assertAlmostEqual(sum(r["flow"] for r in pair),o["flow"])
            self.assertLessEqual(hl.duct_v(o["flow"],o["size"]),5)
            x,y,u,v=o["rect"]
            self.assertAlmostEqual(u,.21)
            self.assertTrue(any(lo+.10<=y and v+.10<=hi for lo,hi in win["W"]))
            self.assertGreaterEqual(win["ch"]+win["ld"]-o["top"],500)
            self.assertGreaterEqual(o["under"]-win["ld"],500)
        for r in model["risers"]:
            self.assertEqual(r["top"],2920)
        for tag,group,_,v,_ in model["mesh"]:
            if group==1 and tag.isdecimal():
                self.assertGreaterEqual(min(p[0] for p in v),200)
                self.assertGreaterEqual(min(p[2] for p in v),2920)

    def test_return_transitions(self):
        import mep_view
        rows=[r for r in self.m["items"]["28栋2F"] if r.get("transition")]
        self.assertEqual(len(rows),8)
        for r in rows:
            start,end=r["pts"]
            levels=[mep_view.profile(r,LineString(r["pts"]),v) for v in (start,end)]
            self.assertEqual(sorted(levels),[(2920,3100),(3060,3240)])
            self.assertEqual(levels[1][0]-levels[0][0],r["transition"])

    def test_power_and_air(self):
        key = "26栋1F"
        t = self.h["injection_heat"]
        self.assertEqual(sum(t["kw"].values()), self.p["floors"][key]["mach_kw"])
        f = self.h["floors"][key]
        self.assertEqual((f["n_plan"], f["hp"], f["n_cancel"]), (9, 45, 0))
        out = {o["no"]:o["indoor"] for o in f["cf"]["outdoor"] if o["st"]=="保留"}
        self.assertEqual(len(out), 5)
        circuits = self.p["boxes"][hv.AK_BOX[key]]["circuits"]
        self.assertEqual(sorted(c["tag"] for c in circuits if c["tag"].startswith("KW")), sorted("K"+no for no in out))
        self.assertEqual(out["W04"], ["N02","N04"])
        self.assertEqual(out["W05"], ["N06","N08"])
        self.assertFalse(any(r["sugg"] for r in f["noac"]))
        for no in out["W04"] + out["W05"]:
            self.assertGreaterEqual(cl.ac_height(key, no), 4350)
        self.assertEqual(sum(self.h["floors"][k]["n_cancel"] for k in hv.ORDER), 16)
        for c in self.h["clean"]:
            cd = self.h["cducts"][c["id"]]
            self.assertAlmostEqual(sum(u["q_ret"]+u["q_fresh"] for u in cd["units"]), c["v_hi"])
            self.assertAlmostEqual(sum(u["q_fresh"] for u in cd["units"]), c["fresh"])
