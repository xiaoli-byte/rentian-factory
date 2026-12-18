"""给单张新建墙体图叠加 R2，输入为同层 mep_view.build 结果和已发观察窗定位表。

在新生成的单张副本上调用，不读写已发图。origin 为西南角在原模型空间的
坐标，CAD 中北向左、东向上。平面窗、标注、三维不一致时拒绝出图。
"""
import math
from ezdxf.enums import TextEntityAlignment
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union

import floors_upper as fu


LAYERS = {
    "回风柱": 203, "改窗标记": 10, "注记": 10, "柱前净空": 33, "原窗位置勿施工": 9,
    "回风管安装外包": 156, "上翻试排禁止开孔": 10, "灯具联动": 44, "轨道预留": 141,
}


def draw_revision(doc, floor, old_windows, origin, frame, sheet):
    key = floor["k"]
    windows = fu.FLOORS[key]["clean_windows"]
    model = doc.modelspace()
    left, _, right, top = frame

    def xy(x, y):
        return origin[0]-y, origin[1]+x

    def text(label, point, size, layer, rgb):
        attrs = dict(layer="R2-"+layer, height=size, style="RT_HEI", true_color=rgb, width=.86)
        model.add_text(label, dxfattribs=attrs).set_placement(point, align=TextEntityAlignment.MIDDLE_CENTER)

    def path(points, layer, **extra):
        model.add_lwpolyline(points, close=True, dxfattribs=dict(layer="R2-"+layer, **extra))

    def fill(points, layer, color):
        hatch = model.add_hatch(dxfattribs={"layer":"R2-"+layer})
        hatch.set_solid_fill(rgb=color)
        hatch.paths.add_polyline_path(points, is_closed=True)

    if len(floor["risers"])!=8 or len(windows)!=11 or any("R2-"+name in doc.layers for name in LAYERS):
        raise ValueError((key, "需要未叠加的单张 R2 墙体底图和本层机电模型"))
    before = {w["定位索引"]:w for w in old_windows if w["楼层"]==key}
    panes = {tag:Polygon([p[:2] for p in points]) for tag,group,_,points,_ in floor["mesh"] if group==18}
    glass = [e.get_points("xy") for e in model.query('LWPOLYLINE[layer=="稔田-玻璃隔断"]') if len(e)==2]
    dims = [e for e in model.query("DIMENSION") if abs(e.get_measurement()-2000)<.05]
    moved = {}
    for w in windows:
        tag = w["ref"]
        x, y, u, v = (round(t*1000) for t in w["seg"])
        old = before[tag]
        old_y = int(old["Y1向北mm"])
        p, q = xy(x,y), xy(u,v)
        if not panes[tag].covers(LineString([(x,y),(u,v)])):
            raise ValueError((key, tag, "三维窗位偏移"))
        if not any(math.dist(p,a)<.05 and math.dist(q,b)<.05 for a,b in glass):
            raise ValueError((key, tag, "缺少与新窗轴重合的玻璃符号"))
        if not any(min(math.dist(p,tuple(t)[:2]) for t in (e.dxf.defpoint2,e.dxf.defpoint3))<.1 for e in dims):
            raise ValueError((key, tag, "缺少洞宽标注"))
        if (int(old["X1向东mm"]),int(old["X2向东mm"]),int(old["Y2向北mm"])-old_y)!=(x,u,v-y):
            raise ValueError((key, tag, "底版不符"))
        if y!=old_y:
            if x!=u or v-y!=2000:
                raise ValueError((key,tag,"移动窗方向或窗宽不符"))
            moved[tag] = x,y,v,old_y
    for layer,color in LAYERS.items():
        item = doc.layers.add("R2-"+layer,color=color)
        if layer not in ("回风柱","改窗标记","注记"):
            item.off()

    rails = []
    for tag,group,_,vertices,_ in floor["mesh"]:
        layer = {1:"回风管安装外包",7:"灯具联动",11:"轨道预留",19:"柱前净空"}.get(group)
        if not layer:
            continue
        pts = [xy(x,y) for x,y,*_ in vertices]
        if group==11:
            rails.append(Polygon(pts))
            continue
        center = Polygon(pts).centroid.coords[0]
        if group==1 and tag.startswith("R"):
            fill(pts, "回风柱", (117,36,156))
            text(tag, center, 222, "回风柱", 0xFFFAFF)
        else:
            if group==1 and tag.startswith("U"):
                layer = "上翻试排禁止开孔"
            path(pts, layer)
            if group in (1,7):
                text(tag, center, 110, layer, 0x435F81)
    # 三维环线为三角网格，平面只画轨道预留带内外边。
    merged = unary_union(rails)
    for region in getattr(merged,"geoms",[merged]):
        for ring in [region.exterior,*region.interiors]:
            path(list(ring.coords)[:-1], "轨道预留")

    for x,y,v,old_y in moved.values():
        path([xy(x-80,old_y),xy(x+80,old_y),xy(x+80,old_y+2000),xy(x-80,old_y+2000)],"原窗位置勿施工")
        path([xy(x-110,y),xy(x+110,y),xy(x+110,v),xy(x-110,v)],"改窗标记",true_color=0xC63519,const_width=19)
        for t in (y,v):
            fill([xy(x+130,t),xy(x+400,t-138),xy(x+400,t+138)],"改窗标记",(197,44,17))
    for e in model.query("TEXT MTEXT"):
        if e.dxf.text=="施工图":
            e.dxf.text="R2会审"
    title = (f'R2   /   {sheet}   /   回风柱及接管变更     紫色 R 柱 {len(floor["risers"])} 根'
             f'     窗位沿用 R1，红框对比首发图  {"、".join(moved)}     吊顶底 H2800     接管详 R2 专项     会审未签不得施工')
    text(title, ((left+right)/2,top-405),340,"注记",0xAB2916)
    text("R2   专项会审",(right-4600,top-2800),380,"注记",0xAB2916)
    return list(moved)


def route_plan(doc, floor, origin):
    '''独立 1:1 管线底图。在空白毫米 DXF 中复用建施平面坐标。'''
    from ezdxf import units
    doc.units=units.MM
    m=doc.modelspace()
    if len(m) or len(floor["risers"])!=8:
        raise ValueError("需要空白底图和本层八根回风柱")
    ox,oy=origin

    def xy(p):
        return ox-p[1],oy+p[0]

    def label(pt,s,h,layer,angle=0):
        attrs=dict(layer=layer,height=h,width=.86,rotation=angle,style="RT_HEI")
        m.add_text(s,dxfattribs=attrs).set_placement(pt,align=TextEntityAlignment.MIDDLE_CENTER)

    doc.styles.add("RT_HEI",font="simhei.ttf")
    layers={0:"送风",1:"回风",2:"排风",3:"桥架",4:"给水",5:"冷媒",6:"排水",7:"灯具",
            8:"末端",9:"柱网",10:"吊顶",11:"运输",12:"隔墙",13:"试排",18:"观察窗",19:"柱前检修"}
    colors={0:9,1:151,2:44,3:31,4:160,5:41,6:213,7:33,8:51,9:8,10:9,11:133,12:9,13:218,18:121,19:31}
    for g,n in layers.items():
        layer=doc.layers.add("R2-"+n,color=colors[g])
        if g not in (0,1,9,11,12,18):
            layer.off()
    for name,color in [("变高及跨轨",10),("柱",202),("接口",10),("管号",7),("说明",7)]:
        doc.layers.add("R2-"+name,color=color)
    paths={}
    for tag,g,_,vs,_ in floor["mesh"]:
        if g not in layers:
            continue
        layer="R2-"+layers[g]
        pts=list(map(xy,vs))
        if g in (11,12):
            paths.setdefault(layer,[]).append(Polygon(pts))
            continue
        width=0
        if g==1:
            width=27
            if tag.startswith("R"):
                layer="R2-柱"
            elif tag.startswith("U"):
                layer="R2-接口"
            elif any(v[3]==3280 for v in vs):
                layer="R2-变高及跨轨"
            footprint=Polygon(pts)
            mid=footprint.centroid.coords[0]
            x0,y0,x1,y1=footprint.bounds
            angle=90 if tag.isdecimal() and y1-y0>x1-x0 else 0
            label(mid,tag,145 if tag.isdecimal() else 175,"R2-管号",angle)
        elif g==9:
            label(Polygon(pts).centroid.coords[0],tag,128,layer)
        elif g==7:
            label(Polygon(pts).centroid.coords[0],tag,85,layer)
        m.add_lwpolyline(pts,close=True,dxfattribs=dict(layer=layer,const_width=width))
    for layer,polys in paths.items():
        merged=unary_union(polys)
        for shape in getattr(merged,"geoms",[merged]):
            for ring in [shape.exterior,*shape.interiors]:
                m.add_lwpolyline(list(ring.coords)[:-1],close=True,dxfattribs=dict(layer=layer))
    # 西接口逐段取实际过墙中心，不能用回风柱轴线代替偏移后的墙口。
    for r in floor["risers"]:
        if r["port"].startswith("W"):
            verts,=[v for tag,g,_,v,_ in floor["mesh"] if g==1 and tag==r["segments"][0]]
            cx=ox-sum(v[1] for v in verts)/len(verts)
            label((cx,oy-2520),r["port"],185,"R2-接口")
        x,y=r["x"],r["y"]
        desc="%s   %s    %s    %g m³/h"%(r["id"],r["port"],r["spec"],r["flow"])
        label((ox-y*1000,oy+(20400 if x>9 else -3400)),desc,166,"R2-说明")
    limits=("蓝线外包 H2920–3270    U01 至 U04 板底试接，禁止开孔" if floor["k"]=="26栋3F" else
            "蓝线 H2880–3100    红线含过渡及跨轨 H3060–3280    W01 至 W08 西墙试接，禁止开孔")
    for j,t in enumerate([floor["k"]+"   R2    通顶回风柱与接管定位    /    八根    /    图左为北    /    单位 mm",
                          limits,"同建施图原点    洁净吊顶下表面 H2800    梁位按三维假设工况复核    会审未签不得施工"]):
        label((ox-25000,oy-5200-j*720),t,365 if j==0 else 305,"R2-说明")
    doc.set_modelspace_vport(height=40500,center=(ox-25000,oy+10400))
