"""按综合定位数据生成离线三维会审图。运行 mep_view.py --three <three@0.160.0 包目录> --out <目录>。
模型以本层完成地面为 Z0。建筑定位、交叉 CSV 和几何共用坐标，推演梁另分层，不代表实测，既有喷淋未建模。
"""
import argparse
import csv
import json
import math
from pathlib import Path
from itertools import combinations
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

import ceiling_layout as cl
import make_mep_coord as mc
import height_table as ht
import mep_beams as mb

GROUPS = ["送风","回风","排风","桥架","给水","冷媒","排水","灯具","末端","柱网","吊顶","运输","隔墙","试排","推演主梁","推演副梁","机组试占","检修带","观察窗","柱前留空"]
COLOR = ["077F89","1253AF","BC441D","CE8307","CE2B77","7F4DB9","61478B","DAC03B","47767C","7F92A4","96C7D9","566782","ACC0C9","D93B42","3D4963","986237","335A86","34AE8E","0AB5BC","E39528"]
BEAM = {"B":"走梁间","C":"避低梁","":"核梁底","P":"平面冲突","A":"空间不足"}


def family(a):
    if a["kind"].startswith("排水"):
        return 6
    if a["grp"] == "风管":
        return 1 if "回风" in a["kind"] else 2 if "排风" in a["kind"] else 0
    return {"桥架":3,"水管":4,"冷媒":5}[a["grp"]]


def profile(a,path,point):
    """从上游顺坡至末点，尺寸含支架。累计落差不在弯头处归零。"""
    dz=a.get("transition",0)
    if dz:
        f=path.project(Point(point),normalized=True)
        offset=round(abs(dz)*(f if dz>0 else 1-f))
        return a["under"]+offset,a["top"]-abs(dz)+offset
    if family(a)!=6:
        return a["under"],a["top"]
    fall=round(26*path.length)
    rise=min(fall,max(0,math.floor(26*(path.length-path.project(Point(point)))+1e-8)))
    return a["under"]+rise,a["top"]-fall+rise


def pieces(shape):
    if shape.is_empty:
        return
    if shape.geom_type=="Polygon":
        if not shape.interiors:
            yield shape
        else:
            from shapely.ops import triangulate
            for tri in triangulate(shape):
                if shape.covers(tri):
                    yield tri
    elif hasattr(shape,"geoms"):
        for g in shape.geoms:
            yield from pieces(g)


def inspect_paths(items):
    """复查同管网的几何交叉。只把端部接驳和已登记三通作为连接。"""
    shapes={}
    routes={}
    for a in items:
        path=LineString(a["pts"])
        routes[a["id"]]=path
        shapes[a["id"]]=path.buffer(a["w"]/2,cap_style=2,join_style=2)
    connections=[]
    for a,b in combinations(items,2):
        ai,bi=a["id"],b["id"]
        ga,gb=shapes[ai],shapes[bi]
        if not ga.intersects(gb):
            continue
        for part in pieces(ga.intersection(gb)):
            if part.area<1e-9:
                continue
            same=(a["sys"]==b["sys"] and a["kind"]==b["kind"]) or a["grp"]==b["grp"]=="桥架"
            joint=any(routes[i].distance(Point(pt))<.001 and part.distance(Point(pt))<max(a["w"],b["w"])/2+.002
                      for u,i in [(a,bi),(b,ai)] for pt in (u["pts"][0],u["pts"][-1]))
            if same and joint:
                connections.append([ai,bi])
                continue
            def span(it):
                vals=[profile(it,routes[it["id"]],pt) for pt in part.exterior.coords]
                return min(v[0] for v in vals),max(v[1] for v in vals)
            u,v=span(a)
            x,y=span(b)
            if max(x-v,u-y)<mc._gap(a,b):
                raise ValueError(("复核相交",ai,bi,part.bounds,max(x-v,u-y)))
    return routes,shapes,connections


def trial_routes(h,k,s,items,shapes,mesh,add):
    """未取得设备数据的排风仅试留安装空间，不据此反推风量、下料或并入确定量。"""
    from shapely.geometry import Polygon
    spans={1:(4880,5100),2:(3900,4200),7:(3260,3560),10:(3260,3560),
           18:(3220,3430),21:(3280,3580),22:(3280,3580)}
    review=[]
    for e in h["exh"]:
        if e["key"]!=k or (e.get("size") and e.get("path")):
            continue
        tag="E%d"%e["no"]
        rec=dict(code=tag,name=e["short"],x=e["pos"][0],y=e["pos"][1],tests=[],path=e.get("path") or [])
        review.append(rec)
        if not rec["path"]:
            continue
        bottom,top=spans[e["no"]]
        g=LineString(rec["path"]).buffer(.25,cap_style=2,join_style=2)
        rec.update(lo=bottom,hi=top,width=500,beam=BEAM["B" if top+50>s["b_high"] else "C" if top+50>s["b_low"] else ""])
        if top+50>s["slab"]:
            raise ValueError(tag+" 超出板底")
        for a in items:
            for region in pieces(g.intersection(shapes[a["id"]])):
                ln=LineString(a["pts"])
                levels=[profile(a,ln,v) for v in region.exterior.coords]
                space=max(bottom-max(v[1] for v in levels),min(v[0] for v in levels)-top)
                check=mc._gap(a,{"grp":"风管"})
                if space<check:
                    raise ValueError((tag,a["id"],space,check))
                rec["tests"].append([a["id"].split("-")[-1],space,check])
        for code,fam,_,verts,_ in mesh:
            if fam<7 or fam==12:
                continue
            poly=Polygon([(x/1000,y/1000) for x,y,*_ in verts])
            if not poly.intersects(g):
                continue
            margin=max(bottom-max(v[3] for v in verts),min(v[2] for v in verts)-top)
            need={13:100,8:100,11:170}.get(fam,50)
            if margin<need:
                raise ValueError((tag,code,margin,need))
            rec["tests"].append([code,margin,need])
        add(tag,13,rec["name"]+" · 排风试排",g,bottom,top,note="仅校核空间，不作选型和下料依据")
    return review


def build(d,h,p,k,recorded=None):
    import floors_upper as fu
    import make_cad_dxf as cad
    s=d["space"][k]
    items=d["items"][k]
    paths,shapes,joints=inspect_paths(items)
    mesh=[]
    def add(id_,group,name,g,lo,hi,route=None,note=""):
        for shape in pieces(g):
            outline=[]
            for x,y in list(shape.exterior.coords)[:-1]:
                u,v=profile(route,paths[id_],(x,y)) if route else (lo,hi)
                outline.append([round(x*1000),round(y*1000),u,v])
            if len(outline)>=3:
                mesh.append([id_.split("-")[-1] if route else id_,group,name,outline,note])
    def avoid(tag,g,lo,hi,allowed):
        for a in items:
            if allowed(a) or a["top"]<=lo or a["under"]>=hi:
                continue
            if g.intersection(shapes[a["id"]]).area>1e-7:
                raise ValueError((k,tag,a["id"],"立体冲突"))
    for a in items:
        need=a["top"]+a["ct"]
        if need>s["slab"] or a["under"]<a["floor_min"]:
            raise ValueError(a["id"])
        code="B" if a.get("bay_only") or need>s["b_high"] else "C" if need>s["b_low"] else ""
        info="宽 %d · 顶留 %d · %s"%(round(a["w"]*1000),a["ct"],BEAM[code])
        if a.get("source") and a["kind"]=="净化回风管":
            info+=" · %s 至 %s · %g m³/h"%(a["source"],a["port"],a["flow"])
        add(a["id"],family(a),a["label"],shapes[a["id"]],a["under"],a["top"],a,info)
    risers=[]
    openings=[]
    cols=fu.fl_cols(fu.FLOORS[k]) if k in fu.FLOORS else h["W"]["COLS"+k[:2]]
    band=cl.track(k).buffer(ht.TRACK_HALF)
    outlets=h["cducts"]["JK-28-2"]["units"][0]["outlets"] if k=="28栋2F" else []
    for port in outlets:
        pid=port["port"]
        throat=box(*port["rect"])
        avoid(pid,throat,port["under"],port["top"],lambda a:False)
        add(pid,1,"西墙密闭接管 550×750",throat,port["under"],port["top"],
            note="%s + %s · %g m³/h · 室外预留 500，非外总管"%(port["west"],port["east"],port["flow"]))
    # WX03、WX04 共用一跨原窗，按洞口切分，避免封板盖住相邻套管。
    for i,(start,end) in enumerate(sorted({o["span"] for o in outlets}),1):
        sill=h["win"][k]["ld"]
        head=sill+h["win"][k]["ch"]
        cursor=start
        cuts=[]
        for outlet in sorted((o for o in outlets if o["span"]==(start,end)),key=lambda o:o["y"]):
            _,lo,_,hi=outlet["rect"]
            if cursor>lo:
                raise ValueError("窗内接管相互重叠")
            cuts.extend([(cursor,lo,sill,head),(lo,hi,sill,outlet["under"]),(lo,hi,outlet["top"],head)])
            cursor=hi
        cuts.append((cursor,end,sill,head))
        for j,(a,b,lo,hi) in enumerate(cuts):
            add("FP%d%d"%(i,j),12,"窗洞范围示意，接管处密封",box(.08,a,.12,b),lo,hi)
    for tag,r in cl.returns(h,k):
        g=box(*r)
        branch,=[a for a in items if a["kind"]=="净化回风管" and tag in (a.get("riser"),a.get("receiver"))]
        pair=next((o for o in outlets if tag in (o["east"],o["west"])),None)
        # 柱身密封接至横管外包底，转向段计入横管。R05 柱身与上方送风 009 分层。
        body_top=branch["under"] if pair else branch["top"]
        avoid(tag,g,0,body_top,lambda a:a["kind"]=="净化回风管")
        if pair and tag==pair["west"]:
            west=box(*pair["rect"])
            if west.distance(g)>1e-7 or not g.bounds[1]<=west.bounds[1]<west.bounds[3]<=g.bounds[3]:
                raise ValueError((pair["port"],"柱背接驳超界"))
        if g.intersection(shapes[branch["id"]]).area<.05:
            raise ValueError((k,tag,"接管没有落在柱顶"))
        add(tag,1,"通顶回风柱",g,0,body_top,note="密封接 "+branch["id"])
        x,y,u,v=r
        front=box(u,y,u+.6,v) if x<9 else box(x-.6,y,x,v)
        gap,ci=min((g.distance(box(*c)),j+1) for j,c in enumerate(cols))
        connected=[a["id"].split("-")[-1] for a in items if a.get("source")==branch["source"] and a["kind"]=="净化回风管"]
        n,w,h0=(1,*branch["size"]) if len(branch["size"])==2 else branch["size"]
        meta={}
        if pair:
            meta=dict(receiver=pair["west"],remote=pair["east"],total=pair["flow"],portY=pair["y"])
        risers.append(dict(**meta,segments=connected,port=branch["port"],
                           flow=pair["local"] if pair and tag==pair["west"] else branch["flow"],
                           speed=round(branch["flow"]/3600*1.e6/(n*w*h0),3),
                           spec=("%d 根 "%n if n>1 else "")+"%d×%d"%(w,h0),id=tag,x=round(g.centroid.x,3),y=round(g.centroid.y,3),
                           col="C%02d"%ci,dist=round(gap*1000),track=round(g.distance(band)*1000),
                           access=round(front.distance(band)*1000),top=body_top,
                           seg=branch["id"].split("-")[-1],clear=list(front.bounds)))
    # 26 栋三层室内段止于板底。上翻外包计入沿程复核，不能当作穿板开洞图。
    if k=="26栋3F":
        unit,=h["cducts"]["JK-26-3"]["units"]
        for i,((x,y),(w,height),q) in enumerate(unit["takeoffs"],1):
            dx,dy=(w+100)/2000,(height+100)/2000
            g=box(x-dx,y-dy,x+dx,y+dy)
            top=max(a["top"] for a in items if a["kind"]=="净化回风管"
                    and shapes[a["id"]].intersection(g).area>1.e-6)
            tag="U%02d"%i
            avoid(tag,g,top,s["slab"],lambda a:False)
            if any(g.intersects(box(*c)) for c in cols):
                raise ValueError((tag,"接管碰柱"))
            add(tag,1,"回风接至板底",g,top,s["slab"],note="%.1f m³/h · 屋面接口试排，禁止据此开洞"%q)
    for e in h["exh"]:
        if e["key"]!=k or not e.get("neck"):
            continue
        for tag,label,b,lo in [("F16","E16 风机检修预留","fan_box",ht.WC_MM),("K16","E16 变径箱","turn_box",e["neck"]["base"])]:
            g=box(*e[b])
            avoid(tag,g,lo,3410,lambda a:a["sys"]=="E16")
            add(tag,2,label,g,lo,3410,note="梁间 · 详 GD-14")
    for i,r in enumerate(cols):
        g=box(*r)
        avoid("柱",g,0,s["slab"],lambda a:False)
        add("C%02d"%(i+1),9,"结构柱",g,0,s["slab"])
    wall=h["fds"][k]
    if risers:
        for win in wall["wins"]:
            x,y,u,v=win["seg"]
            outline=LineString([(x,y),(u,v)]).buffer(win["t"]/2,cap_style=2)
            openings.append((win,outline))
    cutouts=unary_union([g for _,g in openings])
    for i,a in enumerate(wall["walls"] or cad.walls_from_rooms(wall)):
        g=LineString(a["seg"]).buffer(a["t"]/2,cap_style=2)
        if openings and (a.get("kind")=="洁净隔墙" or g.intersection(cutouts).area>1e-5):
            add("W%d"%i,12,"隔墙定位",g.difference(cutouts),0,ht.CLEAN_MM,note="围护示意 · 防火分隔另核")
        else:
            add("W%d"%i,12,"隔墙定位",g,0,1100,note="截短示意 · 非墙顶标高")
    for tag,(z,rs) in s["ceil"].items():
        thickness=ht.CLEAN_PANEL if k in ht.CLEAN_KEYS and tag!="卫生间" else ht.GRID_DEPTH
        for r in rs:
            avoid(tag,box(*r),z,z+thickness,lambda a:False)
            add("CH",10,tag,box(*r),z,z+thickness,note="下表面标高固定 · 末端开孔未扣")
    track=cl.track(k)
    if not track.is_empty:
        band=track.buffer(ht.TRACK_HALF,quad_segs=4).simplify(.015)
        avoid("运输预留",band,ht.TRACK_FLOOR,ht.track_z(k)[1],lambda a:False)
        add("TR",11,"载箱及轨道占位",band,ht.TRACK_FLOOR,ht.track_z(k)[1],note="含运行带及端站，非设备实物")
    for r in s.get("over",(0,[]))[1]:
        add("CR",11,"行车运行区",box(*r),3700,4180)
    for r in s["racks"]:
        add("RK",11,"货架预留",box(*r),0,3600)
    blocked=cl.lamp_obstacles(d,k)
    for l in p["lights"][k]["lamps"]:
        x,y,w,t,z=l["x"],l["y"],l["w"]/2,l["h"]/2,l["face_mm"]
        g=box(x-w,y-t,x+w,y+t)
        if blocked(l,g) or l.get("conflict"):
            raise ValueError((k,l["i"],"照明避让失败"))
        add("L%03d"%(l["i"]+1),7,l["room"]+" "+l["typ"],g,z,z+150,note="接线上另留 50")
    for i,(kind,x,y,r,lab) in enumerate(cl.terminals(h,k)):
        if not r or lab=="E16":
            continue
        area=box(x-r,y-r,x+r,y+r)
        z=next((level for level,rs in s["ceil"].values() if any(box(*q).covers(Point(x,y)) for q in rs)),None)
        if kind=="exhaust" and not z:
            continue
        z=cl.ac_height(k,lab) if kind=="ac" else z or 3000
        t={"ac":350,"hepa":300,"fresh":250,"exhaust":250}[kind]
        avoid(lab,area,z,z+t,lambda a:a["sys"]==lab or (kind=="hepa" and a["kind"]=="净化送风管") or (kind=="ac" and a["grp"]=="冷媒"))
        add("T%03d"%(i+1),8,dict(ac="天花机",fresh="新风口",hepa="高效口",exhaust="排风口")[kind]+" "+lab,
            area,z,z+t,note="末端暂占高度，设备及支管须按样本核实")
    entries=[]
    sections=[]
    for q in d["res"][k]["cross"]:
        a,b=q["a"],q["b"]
        hit=shapes[a["id"]].intersection(shapes[b["id"]])
        section=min(pieces(hit),key=lambda g:g.centroid.distance(Point(q["x"],q["y"])))
        sections.append(section)
        pt=section.centroid
        if family(a)==6:
            pt=max((Point(pt) for pt in section.exterior.coords),key=paths[a["id"]].project)
        entries.append(dict(mx=round(pt.x,3),my=round(pt.y,3),a=a["id"].split("-")[-1],b=b["id"].split("-")[-1],
                            x=q["x"],y=q["y"],z=q["upper_base"],base=b["top"],gap=q["clear_gap"],
                            req=mc._gap(a,b),head=q["headroom"],beam=BEAM[q["cls"]]))
    trials=trial_routes(h,k,s,items,shapes,mesh,add)
    study=mb.study(cols,s,items,paths,shapes,mesh,entries,sections,profile,recorded)
    for win,g in openings:
        uid=win["ref"]
        lo,hi=round(win["sill"]*1000),round(win["top"]*1000)
        add(uid,18,win["where"]+"观察窗",g,lo,hi,note="2000×1200 · 双面齐平")
        add("W"+uid,12,"窗下板",g,0,lo)
        add("W"+uid,12,"窗上板",g,hi,ht.CLEAN_MM)
    for r in risers:
        add("F"+r["id"],19,"百叶前检修带",box(*r["clear"]),0,1050,note="600 留空 · 非实体")
    return dict(risers=risers,outlets=outlets,study=study,plant=mb.unit_zone(h,k),trials=trials,k=k,w=s["W"],d=s["D"],slab=s["slab"],low=s["b_low"],high=s["b_high"],mesh=mesh,
                joints=len(joints),num=len(items),cross=sorted(entries,key=lambda x:x["gap"]-x["req"]))


def solid_cad(s,out):
    """原坐标、毫米制分层 MESH。以构件编号为扩展数据，推演工况各自成层，仅 A 默认显示。"""
    import ezdxf
    from ezdxf import colors
    from shapely import constrained_delaunay_triangles, Polygon
    doc=ezdxf.new("R2013",units=4)
    doc.appids.add("RENTIAN")
    m=doc.modelspace()
    for i,name in enumerate(GROUPS):
        layer=doc.layers.add("M-"+name)
        layer.rgb=colors.int2rgb(int(COLOR[i],16))
        if name in ("运输","隔墙","吊顶"):
            layer.off()
    rows=list(s["mesh"])
    for key,mode in s["study"].items():
        for g in (14,15):
            layer=doc.layers.add("补录-D-"+GROUPS[g][2:] if key=="D" else "假设-"+key+"-"+GROUPS[g])
            layer.rgb=colors.int2rgb(int(COLOR[g],16))
            if key!="A":
                layer.off()
        rows.extend(mode["beams"])
    for id_,group,name,pts,note in rows:
        poly=[(x,y) for x,y,*_ in pts]
        if not Polygon(poly).exterior.is_ccw:
            poly.reverse()
            pts=pts[::-1]
        indexes={v:i for i,v in enumerate(poly)}
        n=len(poly)
        faces=[]
        for tri in constrained_delaunay_triangles(Polygon(poly)).geoms:
            ring=tuple(indexes[v] for v in list(tri.exterior.coords)[:-1])
            if not tri.exterior.is_ccw:
                ring=ring[::-1]
            faces.extend([ring[::-1],tuple(i+n for i in ring)])
        if not faces:
            raise ValueError((s["k"],id_,"空轮廓"))
        faces.extend([(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
        layer=("假设-"+id_[0]+"-" if group in (14,15) else "M-")+GROUPS[group]
        if group in (14,15) and id_.startswith("D-"):
            layer="补录-D-"+GROUPS[group][2:]
        mesh=m.add_mesh(dxfattribs={"layer":layer})
        with mesh.edit_data() as data:
            data.vertices=[(pt[0],pt[1],pt[j]) for j in (2,3) for pt in pts]
            data.faces=faces
        mesh.set_xdata("RENTIAN",[(1000,v) for v in (s["k"],id_,name[:55],note[:55]) if v])
    doc.set_modelspace_vport(s["d"]*1120,(s["w"]*500,s["d"]*500))
    filename=out/(s["k"]+"_管线三维会审.dxf")
    doc.saveas(filename)
    checked=ezdxf.readfile(filename)
    if len(checked.modelspace())!=len(rows) or checked.audit().has_errors:
        raise ValueError(filename)


def export(out,three,beam_csv=None,revision=False,west=False):
    import make_hvac_system as hv
    import make_power_system as ps
    d,h,p=mc.get_design(),hv.get_design(),ps.get_design()
    records=mb.read_beams(beam_csv,d["space"]) if beam_csv else {}
    keys=[k for k in mc.ORDER if not revision or k in ht.CLEAN_KEYS]
    if west:
        keys=["28栋2F"]
    data=[build(d,h,p,k,records.get(k)) for k in keys]
    title="R3_28栋二层回风" if west else "R3_两层回风" if revision else "六层"
    out.mkdir(exist_ok=True,parents=True)
    with (out/(title+"三维构件坐标.csv")).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(["楼层","编号","图层","名称","外包轮廓顶点 X,Y,底Z,顶Z（mm）","说明"])
        for s in data:
            solid_cad(s,out)
            print(s["k"],s["num"],len(s["cross"]),len(s["mesh"]),s["joints"])
            for code,group,name,points,note in s["mesh"]:
                w.writerow([s["k"],code,GROUPS[group],name,json.dumps(points),note])
    with (out/"排风预留试排及接口.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(["楼层","排风","区域","仅供协调","X m","Y m","试留宽 mm","底","顶","梁位条件","邻近构件 / 净距 / 试排控制 mm","路径 m"])
        for s in data:
            for t in s["trials"]:
                w.writerow([s["k"],t["code"],t["name"],"试排，非下料尺寸" if t["path"] else "仅有位置，无管路",
                            round(t["x"],3),round(t["y"],3),t.get("width"),t.get("lo"),t.get("hi"),t.get("beam"),
                            "、".join("%s / %d / %d"%tuple(a) for a in t["tests"]),json.dumps(t["path"])])
    mb.write_checks(out,data)
    view=Path(__file__).with_name("mep_view.html").read_text(encoding="utf-8")
    payload=json.dumps(dict(floors=data,groups=GROUPS,colors=COLOR,states=mb.STATE,width=mb.WIDTH),ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    library=(three/"build/three.min.js").read_text()
    page=view.replace("/*ENGINE*/","/*! "+(three/"LICENSE").read_text()+" */\n"+library).replace("/*MODEL*/",payload)
    (out/(title+"管线三维复核.html")).write_text(page,encoding="utf-8")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--three",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--beam-csv",type=Path,help="补录矩形梁的西南、东北外边角与本层梁底，单位 mm，输出单独 D 工况")
    ap.add_argument("--return-review",action="store_true",help="仅导出两层回风专项")
    ap.add_argument("--west-review",action="store_true",help="仅导出 28 栋二层回风改线专项")
    args=ap.parse_args()
    export(args.out,args.three,args.beam_csv,args.return_review,args.west_review)
