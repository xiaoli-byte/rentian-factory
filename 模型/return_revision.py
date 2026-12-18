"""给单张新建墙体图叠加 R1，输入为同层 mep_view.build 结果和已发观察窗定位表。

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
        attrs = dict(layer="R1-"+layer, height=size, style="RT_HEI", true_color=rgb, width=.86)
        model.add_text(label, dxfattribs=attrs).set_placement(point, align=TextEntityAlignment.MIDDLE_CENTER)

    def path(points, layer, **extra):
        model.add_lwpolyline(points, close=True, dxfattribs=dict(layer="R1-"+layer, **extra))

    def fill(points, layer, color):
        hatch = model.add_hatch(dxfattribs={"layer":"R1-"+layer})
        hatch.set_solid_fill(rgb=color)
        hatch.paths.add_polyline_path(points, is_closed=True)

    if not floor["risers"] or len(windows)!=11 or any("R1-"+name in doc.layers for name in LAYERS):
        raise ValueError((key, "需要未叠加的单张 R1 墙体底图和本层机电模型"))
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
        item = doc.layers.add("R1-"+layer,color=color)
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
            e.dxf.text="R1会审"
    title = (f'R1   /   {sheet}   /   回风柱与观察窗专项变更     紫色 R 柱 {len(floor["risers"])} 根'
             f'     红框移窗 {"、".join(moved)}     吊顶底 H2800     机电定位见 R1 专项     会审未签不得施工')
    text(title, ((left+right)/2,top-405),340,"注记",0xAB2916)
    text("R1   专项会审",(right-4600,top-2800),380,"注记",0xAB2916)
    return list(moved)
