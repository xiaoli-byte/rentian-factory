/**
 * 生成 tourDataV5.zip。命令为 BLENDER=/path/to/blender node 网页/campus-src/exportTourV5.mts
 * 仅提取四个楼层的工装及初稿物流区。保留 V4 文件，所有网格操作在内存副本中完成。
 */
import {execFileSync} from 'node:child_process';
import path from 'node:path';
const source=String.raw`
from pathlib import Path
import tempfile,json,zipfile
work=tempfile.TemporaryDirectory()
root=Path.cwd()
d=Path(work.name)
c=root/'网页/campus-src'
v4=root/'模型/设备核验V4'
import bpy,math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=str(next(v4.glob('*.blend'))))
ss={int(s.name[:2]):s for s in bpy.data.scenes}
def bb(ob):return [tuple(round(f(x),3) for x in zip(*[ob.matrix_world@Vector(k) for k in ob.bound_box])) for f in (min,max)]
def sel(s,i=1):bpy.context.window.scene=s;s.frame_set(i);bpy.context.view_layer.update()

for i,k in [(8,'26-2F'),(9,'26-3F'),(10,'28-2F'),(11,'28-3F')]:
 s=ss[i];sel(s);bpy.ops.object.select_all(action='DESELECT')
 for o in s.objects:
    if o.type=='MESH' and o.name.startswith(('V3 · 电控','V4 · 绣花机','V4 · 封切机','V4 · 压装治具')):o.select_set(True)
 assert len(bpy.context.selected_objects)>1
 bpy.ops.export_scene.gltf(filepath=str(d/(k+'.glb')),export_format='GLB',export_yup=True,export_animations=False,export_apply=False,use_selection=True,use_active_scene=True,export_extras=False,export_attributes=False)
s=ss[7];sel(s)
bpy.ops.object.select_all(action='DESELECT')
out=[]
for o in s.objects:
 if o.name.startswith('海康 · 椭圆') or o.name.startswith('卧式机 '):
    out.append(dict(id='agv' if '海康' in o.name else 'press',name=o.name,mat=[list(row) for row in o.matrix_world]))
 if o.type=='MESH' and (o.name.startswith(('生产布局_设备','仓储 ·','注塑机侧','盘点标签','入库 ·','2栋_主体','1栋_主体')) or '地面' in o.name and len(o.data.vertices)>40):
    o.select_set(True)


with zipfile.ZipFile(d/'old.zip','w') as z:z.writestr('old.json',json.dumps(out))
import bmesh
for o in list(bpy.context.selected_objects):
 if o.name.startswith(('1栋','盘点标签','入库 ·')):o.select_set(False);continue
 if '2栋_' in o.name:continue
 bm=bmesh.new();bm.from_mesh(o.data)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if (o.matrix_world@v.co).y<23],context='VERTS')
 bm.to_mesh(o.data);bm.free()
 if not len(o.data.polygons):o.select_set(False)


for m in bpy.data.materials:
 if m.node_tree:
    for b in m.node_tree.nodes:
        if b.type=='BSDF_PRINCIPLED':
            for inp in b.inputs:
                for link in list(inp.links):m.node_tree.links.remove(link)
bpy.ops.export_scene.gltf(filepath=str(d/'initial.glb'),export_format='GLB',export_yup=True,export_animations=False,export_apply=False,use_selection=True,use_active_scene=True,export_extras=False,export_attributes=False)

with zipfile.ZipFile(c/'tourDataV5.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
    for p in sorted(d.glob('*.glb')):z.write(p,p.name)
    z.writestr('old.json',json.dumps(out))
assert len(list(d.glob('*.glb')))==5
work.cleanup()
`;
execFileSync(process.env.BLENDER||'blender',['-b','--factory-startup','--disable-autoexec','--python-exit-code','1','--python-expr',source],{cwd:path.resolve(import.meta.dirname,'../..'),stdio:'inherit'});
