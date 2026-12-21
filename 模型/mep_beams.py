"""柱网假设的敏感性检查。独立于正式管综，不能把假设当成结构底图。"""
import csv
from statistics import mean

from shapely import get_coordinates
from shapely.geometry import Polygon, Point
from height_stack import beams

CASES = {
    "A": "X 向主梁，Y 向副梁",
    "B": "X 向副梁，Y 向主梁",
    "C": "A 加 X 向跨中副梁",
}
WIDTH = 300
STATE = ["未遇本组梁", "满足顶留", "顶留不足", "外包碰梁"]


def axes(cols, coord):
    """柱心近似共线，每列或每排用平均值，坐标 mm。"""
    groups = []
    for pt in sorted(500*(r[coord]+r[coord+2]) for r in cols):
        if not groups or pt-groups[-1][0] > 200:
            groups.append([])
        groups[-1].append(pt)
    return [round(mean(row)) for row in groups]


def rect(x, y, u, v, bottom, top):
    return [[a, b, bottom, top] for a, b in [(x,y),(u,y),(u,v),(x,v)]]


def grid(cols, s, mode):
    xs, ys = axes(cols,0), axes(cols,1)
    if len(xs)*len(ys) != len(cols) or mode not in CASES:
        raise ValueError("不规则柱网或未知工况，不能自动推演")
    main, sub = beams(s)
    out = []
    def lines(axis, coords, primary):
        lo = main if primary else sub
        h = WIDTH//2
        for i,c in enumerate(coords,1):
            r = (c-h,0,c+h,round(s["D"]*1000)) if axis == "Y" else (0,c-h,round(s["W"]*1000),c+h)
            code = "%s%s%02d" % (mode,axis,i)
            out.append([code,14 if primary else 15,"推演主梁" if primary else "推演副梁",
                        rect(*r,lo,s["slab"]),f"仅假设 · 轴线 {c} · 宽 {WIDTH} · 梁顶暂取板底"])
    lines("X",ys,mode!="B")
    lines("Y",xs,mode=="B")
    if mode=="C":
        lines("M", [round((a+b)/2) for a,b in zip(ys,ys[1:])],False)
    return out


def footprint(v):
    return Polygon([(x/1000,y/1000) for x,y,*_ in v])


def assess(code, region, top_at, reserve, refs):
    """每个构件对每道梁按相交面最不利顶值计算。零面积贴边不计穿入。"""
    for beam, area, bottom in refs:
        if not area.intersects(region):
            continue
        hit = region.intersection(area)
        if hit.area < 1e-9:
            continue
        top = max(top_at(xy) for xy in get_coordinates(hit))
        delta = bottom - top
        pt = hit.representative_point()
        if top_at((pt.x,pt.y)) < top-1:
            pt = Point(max(get_coordinates(hit),key=top_at))
        yield dict(id=code,bm=beam,x=round(pt.x,3),y=round(pt.y,3),bottom=bottom,top=top,
                   gap=delta,need=reserve,left=delta-reserve,
                   st=3 if delta<0 else 2 if delta<reserve else 1)



HEAD = ["楼层","梁号","类别","X1","Y1","X2","Y2","梁底","来源"]


def read_beams(path, spaces):
    """可选梁边表。两对角是梁的实际外边，不是轴线，平面及本层标高均为 mm。"""
    import re
    result={}
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=HEAD:
            raise ValueError("请使用梁位补录模板")
        for r in reader:
            k,tag,role,source=(r[c].strip() for c in ("楼层","梁号","类别","来源"))
            if k not in spaces or role not in ("主梁","副梁") or not source or not re.fullmatch(r"[\w.-]{1,24}",tag):
                raise ValueError(f"梁位表第 {reader.line_num} 行缺楼层、有效梁号、类型或来源")
            s=spaces[k]
            x,y,u,v,lo=(int(r[c]) for c in HEAD[3:8])
            if not (-1000<=x<u<=s["W"]*1000+1000 and -1000<=y<v<=s["D"]*1000+1000 and 0<lo<s["slab"]):
                raise ValueError(f"梁位表第 {reader.line_num} 行超界或角点次序错误")
            rows=result.setdefault(k,[])
            if any(b[0]=="D-"+tag for b in rows):
                raise ValueError(f"梁号重复 {k} {tag}")
            rows.append(["D-"+tag,14 if role=="主梁" else 15,"补录"+role,
                         rect(x,y,u,v,lo,s["slab"]),source+" · 上沿暂取板底"])
    if not result:
        raise ValueError("补录表中没有梁")
    return result

def study(cols,s,items,paths,shapes,mesh,entries,sections,profile,recorded=None):
    routes = {a["id"].split("-")[-1]:a for a in items}
    def route(code, ref, part=None):
        a=routes[code]
        path=paths[a["id"]]
        region=shapes[a["id"]] if part is None else part
        return assess(code,region,lambda v:profile(a,path,v)[1],a["ct"],ref)
    modes={}
    cases=dict(CASES)
    if recorded:
        cases["D"]="补录梁边（仅已录部分）"
    for key, label in cases.items():
        solids=recorded if key=="D" else grid(cols,s,key)
        refs=[(b[0],footprint(b[3]),b[3][0][2]) for b in solids]
        for rec,part in zip(entries,sections,strict=True):
            checks=[t for code in (rec["a"],rec["b"]) for t in route(code,refs,part)]
            rec.setdefault("checks",{})[key]=max(checks,key=lambda t:(t["st"],-t["left"]),default={"st":0})
        runs=[t for code in routes for t in route(code,refs) if t["st"]>1]
        # 附件、末端与占位件分列。排除墙、柱、标高参照面和管线本身。
        extra=[]
        for code,group,_,v,_ in mesh:
            if code in routes or group in (9,10,12):
                continue
            top=max(p[3] for p in v)
            reserve=50 if group!=11 else 0
            extra.extend(t for t in assess(code,footprint(v),lambda xy:top,reserve,refs) if t["st"]>1)
        def ordered(rows):
            unique={(t["id"],t["bm"]):t for t in rows}
            return sorted(unique.values(),key=lambda t:(-t["st"],t["left"],t["id"],t["bm"]))
        modes[key]=dict(title=label,beams=solids,runs=ordered(runs),extra=ordered(extra))
    return modes


def unit_zone(h,k):
    """独立屋面局部坐标。柜体、维修带为试占，不把接管点当设备位置。"""
    plant=h["cducts"].get(f"JK-{k[:2]}-{k[-2]}")
    if not plant:
        return
    unit,=plant["units"]
    _,w1,h1=unit["head_size"]
    _,w2,h2=unit["rhead_size"]
    i=1 if plant["axis"]=="x" else 0
    delta=round(1000*abs(unit["head"][0][i]-unit["rhead"][0][i]))
    outer=(w1+w2)//2
    # 以检修侧为 -Y，X 为沿机组长度方向。只演示同一平行直段。
    z=500
    sep=300
    cases={}
    for name,spacing in [("原轴距",delta),("错开试排",outer+sep)]:
        shapes=[]
        def add(code,g,lab,r,note):
            shapes.append([code,g,lab,rect(*r),note])
        add("BASE",9,"示意基座",(0,0,7000,2800,0,300),"基础尺寸、减振另核")
        add(unit["id"],16,"屋面机组占位",(0,0,7000,2800,300,2800),"7000 × 2800 × 2500 试占，非厂家尺寸")
        add("SVC",17,"检修与抽芯带",(0,-3000,7000,0,0,2800),"侧向暂留 3000，核盘管抽出和搬运尺寸")
        add("S",0,"送风直段",(-6500,-w1//2,-500,w1//2,z,z+h1),"未含保温及支架")
        add("R",1,"回风直段",(-6500,spacing-w2//2,-500,spacing+w2//2,z,z+h2),"未含保温及支架")
        cases[name]=dict(mesh=shapes,space=spacing,gap=spacing-outer)
    return dict(code=unit["id"],ducts=[[w1,h1],[w2,h2]],flow=round(unit["q"]),fresh=round(unit["q_fresh"]),ret=round(unit["q_ret"]),
                route=plant["where_head"]+"，"+plant["pass_txt"],cases=cases)


def write_checks(out,floors):
    def save(name,head,rows):
        with (out/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.writer(f)
            w.writerow(head)
            w.writerows(rows)
    def detail(t):
        fields=("id","bm","bottom","top","gap","need","left")
        return [STATE[t["st"]]]+[t.get(f,"") for f in fields]
    fields=["筛查结论","构件","梁号","梁底","局部外包顶","净距","要求顶留","扣留后"]
    keys=list(dict.fromkeys(key for s in floors for key in s["study"]))
    save("梁位补录模板_mm",HEAD,[])
    save("交叉区逐点复核",["楼层","上段","下段","X m","Y m","原条件","管间净距","管间控制"]+
         [key+" "+j for key in keys for j in fields],
         ([s["k"],q["a"],q["b"],q["x"],q["y"],q["beam"],q["gap"],q["req"]]+
          [v for key in keys for v in (detail(q["checks"][key]) if key in s["study"] else ["未补录"]+[""]*7)] for s in floors for q in s["cross"]))
    save("沿程预警_按构件与梁计",["楼层","工况","范围","名称","X m","Y m"]+fields,
         ([s["k"],key,title,next(m[2] for m in s["mesh"] if m[0]==t["id"]),t["x"],t["y"]]+detail(t)
          for s in floors for key,mode in s["study"].items()
          for kind,title in [("runs","管线"),("extra","附属与试排")] for t in mode[kind]))
    save("梁轮廓_推演与补录分列",["楼层","工况","编号","类别","轮廓 X Y 底 顶 mm","假设说明"],
         ([s["k"],m["title"],b[0],b[2],str(b[3]),b[4]] for s in floors for m in s["study"].values() for b in m["beams"]))
