"""梁间交叉与屋面机组试占。仅用合成尺寸，不依赖项目快照。"""
import csv
import tempfile
import unittest
from pathlib import Path

from shapely.geometry import box
import mep_beams as mb


class BeamTest(unittest.TestCase):
    def setUp(self):
        self.cols=[(x-.2,y-.2,x+.2,y+.2) for x in (1,7) for y in (1,9)]
        self.s=dict(W=8,D=10,slab=3950,b_low=3200,b_high=3400,deep="主梁")

    def test_scenarios(self):
        a,b,c=[mb.grid(self.cols,self.s,k) for k in mb.CASES]
        self.assertEqual([len(a),len(b),len(c)],[4,4,5])
        self.assertEqual([g[0][3][0][2] for g in [a,b]],[3200,3400])
        self.assertEqual(c[-1][3][0][1],5000-mb.WIDTH//2)

    def test_area_local_crown_and_margin(self):
        refs=[("beam",box(1,1,2,2),3200)]
        def probe(g,z):
            return list(mb.assess("P",g,lambda p:z+round(10*p[0]),50,refs))
        self.assertEqual(probe(box(0,0,1,1),3400),[])
        area=box(1,1,12,2)
        self.assertEqual([probe(area,z)[0]["st"] for z in (3130,3131,3180,3181)],[1,2,2,3])
        self.assertEqual(probe(area,3181)[0]["gap"],-1)

    def test_check_whole_route_outside_pair(self):
        items=[dict(id="k-"+code,ct=50) for code in ("01","02")]
        sections=[box(2,3,3,4)]
        entries=[dict(a="01",b="02")]
        areas={"k-01":box(0,3,4,4),"k-02":sections[0]}
        modes=mb.study(self.cols,self.s,items,dict.fromkeys(areas),areas,[],entries,sections,
                       lambda a,path,v:(2900,3500))
        self.assertEqual(entries[0]["checks"]["A"]["st"],0)
        self.assertEqual([(t["id"],t["bm"]) for t in modes["A"]["runs"]],[("01","AY01")])

    def test_import_isolated_and_validated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"input.csv"
            row=["k","L1","副梁",1200,3000,5000,3300,3280,"示例"]
            def read(*rows):
                with p.open("w",encoding="utf-8-sig",newline="") as f:
                    csv.writer(f).writerows([mb.HEAD,*rows])
                return mb.read_beams(p,{"k":self.s})
            self.assertEqual(read(row)["k"][0][3][2],[5000,3300,3280,3950])
            for rs in [[],[row,row],[row[:-1]+[""]],[row[:3]+[5100]+row[4:]]]:
                with self.assertRaises(ValueError):
                    read(*rs)

    def test_roof_parallel_clearance(self):
        u=dict(head_size=(1,1600,400),rhead_size=(1,1000,500),head=[(0,1)],rhead=[(0,2)],
               id="U",q=100,q_fresh=20,q_ret=80)
        m=dict(units=[u],axis="x",where_head="外",pass_txt="示意")
        v=mb.unit_zone(dict(cducts={"JK-00-3":m}),"00栋3F")
        a,b=v["cases"].values()
        self.assertEqual((a["gap"],b["gap"]),(-300,300))
        for plan in [a,b]:
            x,y=[mb.footprint(r[3]) for r in plan["mesh"][-2:]]
            self.assertEqual(x.intersects(y),plan["gap"]<0)
