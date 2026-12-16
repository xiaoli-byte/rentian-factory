import * as T from 'three';

// Visual context only. All tree bases and neighbouring building extents come
// from the existing GLB, in metres. No changes to the engineering site plan.
type V=T.Vector3;
const v=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const up=v(0,1),front=v(0,0,1);
function seed(n:number){return ()=>((n=(Math.imul(n,1664525)+1013904223)>>>0)/4294967296)}
function boxes(m:T.Mesh,step:number){
  const g=m.geometry,p=g.attributes.position,idx=g.index,count=idx?idx.count:p.count;
  const out:T.Box3[]=[],point=v();
  if(count%step)return out;
  for(let i=0;i<count;i+=step){
    const b=new T.Box3();
    for(let j=i;j<i+step;j++)b.expandByPoint(point.fromBufferAttribute(p,idx?idx.getX(j):j).applyMatrix4(m.matrixWorld));
    out.push(b);
  }
  return out;
}
const bark=new T.CylinderGeometry(.56,1,1,7,1,true);
const blade=new T.PlaneGeometry();
const wood=new T.MeshStandardMaterial({roughness:.94});
const leaf=new T.MeshStandardMaterial({roughness:.83,side:T.DoubleSide,alphaTest:.31,alphaToCoverage:true});
wood.name='街景_分枝';leaf.name='街景_枝叶';
// A narrow central shoot, alternating lateral shoots and individual leaves.
// Keep holes between the shoots, including at the silhouette of the bough.
function leafMap(){
  const canvas=document.createElement('canvas');canvas.width=canvas.height=384;
  const g=canvas.getContext('2d')!,r=seed(2037);
  g.translate(192,317);
  function line(x:number,y:number,a:number,b:number,w:number){
    g.strokeStyle='#79684e';g.lineWidth=w;g.beginPath();g.moveTo(x,y);g.lineTo(a,b);g.stroke();
  }
  line(0,55,0,-247,5);
  for(let j=0;j<13;j++){
    const s=j%2?1:-1, y=-j*19;
    const x=s*(53+r()*68)*(1-j*.038),t=y-47-r()*52;
    line(0,y,x,t,2.9);
    for(let i=0;i<11;i++){
      const f=(i+.55)/11;
      g.save();g.translate(f*x,y+(t-y)*f);
      g.rotate(Math.atan2(x,y-t)+(i%2?1:-1)*(.5+r()*.87));
      const l=24+r()*31,w=l*(.32+r()*.24);
      const c=Math.floor(152+f*40+r()*55);
      g.fillStyle='rgb('+c+','+Math.min(255,c+9)+','+Math.round(c*.83)+')';
      g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(-w,-.62*l,2,-l);
      g.quadraticCurveTo(w,-.39*l,0,0);g.fill();
      g.restore();
    }
  }
  const map=new T.CanvasTexture(canvas);
  map.colorSpace=T.SRGBColorSpace;map.anisotropy=2;
  return map;
}
leaf.onBeforeCompile=shader=>{
  // Thin leaves transmit skylight on the reverse face.
  shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',
    'outgoingLight+=diffuseColor.rgb*(gl_FrontFacing?.09:.26);\n#include <opaque_fragment>');
};

class Batch{
  poses:number[]=[];colors:number[]=[];
  put(p:V,q:T.Quaternion,s:V,c:T.Color){
    new T.Matrix4().compose(p,q,s).toArray(this.poses,this.poses.length);
    c.toArray(this.colors,this.colors.length);
  }
  stem(a:V,b:V,r:number,color:T.Color){
    const axis=b.clone().sub(a),len=axis.length();
    this.put(a.clone().lerp(b,.5),new T.Quaternion().setFromUnitVectors(up,axis.normalize()),v(r,len,r),color);
  }
  flush(g:T.Group,geo:T.BufferGeometry,mat:T.Material){
    if(!this.colors.length)return;
    const m=new T.InstancedMesh(geo,mat,this.colors.length/3);
    m.instanceMatrix.array.set(this.poses);
    m.instanceColor=new T.InstancedBufferAttribute(new Float32Array(this.colors),3);
    m.castShadow=m.receiveShadow=true;m.name=mat.name;g.add(m);
  }
}
function vegetation(trunks:T.Box3[],crowns:T.Box3[],shrubs:T.Box3[]){
  const rand=seed(16390),stems=new Batch(),tips=new Batch(),tau=Math.PI*2;
  const greens=[0x628451,0x557345,0x688751,0x778f4c,0x698653];
  function spray(p:V,reach:number,tint:T.Color,count:number){
    const spin=rand()*tau;
    for(let i=0;i<count;i++){
      const a=spin+i*2.39996,tilt=rand()*1.6-.41;
      const dir=v(Math.cos(a)*Math.cos(tilt),Math.sin(tilt),Math.sin(a)*Math.cos(tilt));
      // Align each cluster along its own twig and roll around that axis.
      const q=new T.Quaternion().setFromUnitVectors(up,dir);
      q.multiply(new T.Quaternion().setFromAxisAngle(up,rand()*Math.PI));
      const l=reach*(.71+.56*rand());
      tips.put(p.clone().addScaledVector(dir,l*.29),q,v(l*(.72+rand()*.21),l,1),
        tint.clone().multiplyScalar(.67+.54*rand()+.34*dir.y));
    }
  }
  for(const [i,b] of trunks.entries()){
    const base=b.getCenter(v());base.y=b.min.y;
    const top=crowns[3*i].getCenter(v());
    const h=top.y-base.y;
    const radius=crowns[3*i].getSize(v()).x*(.6+rand()*.19);
    const trunk=new T.Color(0x746451).multiplyScalar(.76+rand()*.46);
    const fork=base.clone().add(v(rand()*.22-.11,h*(.47+rand()*.12),rand()*.26-.13));
    stems.stem(base,fork,.177,trunk);
    const hue=new T.Color(greens[Math.floor(rand()*greens.length)]);
    const spin=tau*rand(),boughs=8+Math.floor(rand()*4);
    for(let j=0;j<boughs;j++){
      const a=spin+j*2.39996+rand()*.58;
      const f=j/(boughs-1),spread=radius*(.49+rand()*.52)*(1-.74*f*f);
      const end=top.clone().add(v(Math.cos(a)*spread,(f-.55)*radius*1.14,Math.sin(a)*spread));
      const knee=fork.clone().lerp(end,.54).add(v(.34*rand()-.17,rand()*.31,.33*rand()-.16));
      stems.stem(fork,knee,.079,trunk);stems.stem(knee,end,.046,trunk);
      const light=hue.clone().multiplyScalar(.61+.74*f);
      spray(end,radius*.61,light,6);
      for(const sign of [-1,1]){
        const twig=end.clone().add(v(-Math.sin(a)*sign,.8*rand()-.24,Math.cos(a)*sign).multiplyScalar(radius*(.21+.19*rand())));
        stems.stem(knee,twig,.026,trunk);
        spray(twig,radius*(.34+rand()*.24),light,5);
      }
    }
  }
  for(const box of shrubs)spray(box.getCenter(v()),box.getSize(v()).x*.67,new T.Color(0x63834c),15);
  leaf.map??=leafMap();
  const group=new T.Group();group.name='街景_乔木与平台绿植';
  stems.flush(group,bark,wood);tips.flush(group,blade,leaf);
  return group;
}

// Preserve the original window positions. Simulate sill and reveal shadows in
// the shared glazing texture to avoid thousands of extra distant meshes.
let glazing:T.CanvasTexture|undefined;
function glazingMap(){
  const canvas=document.createElement('canvas');canvas.width=128;canvas.height=192;
  const g=canvas.getContext('2d')!;
  const grad=g.createLinearGradient(0,0,0,192);
  for(const [t,c] of [[0,'#393d44'],[.12,'#8796a0'],[.18,'#c5d1d6'],[.59,'#909ca1'],[1,'#636768']] as const)grad.addColorStop(t,c);
  g.fillStyle=grad;g.fillRect(0,0,128,192);
  g.strokeStyle='#51575b';g.lineWidth=6;g.strokeRect(0,0,128,192);
  g.fillStyle='#aeb3b2';g.fillRect(4,50,120,4);g.fillRect(0,186,128,6);
  const map=new T.CanvasTexture(canvas);map.colorSpace=T.SRGBColorSpace;return map;
}
function neighbours(m:T.Mesh){
  const geo=m.geometry,idx=geo.index,pos=geo.attributes.position;
  if(geo.attributes.color)return;
  const blocks=boxes(m,36),colors=new T.BufferAttribute(new Float32Array(pos.count*3).fill(1),3);
  const palette=[0xb9c1c3,0xd7d2c6,0xb6b9b7,0xcbcdc7,0xc1c9cd];
  for(const [i,box] of blocks.entries()){
    const col=new T.Color(palette[(i*3)%palette.length]);
    const roof=new T.Color(0x929998);
    for(let j=i*36;j<i*36+36;j++){
      const k=idx?idx.getX(j):j;
      const ratio=(pos.getY(k)-box.min.y)/Math.max(.1,box.max.y-box.min.y);
      const tint=geo.attributes.normal.getY(k)>.96?roof:col.clone().multiplyScalar(.74+.32*ratio);
      colors.setXYZ(k,tint.r,tint.g,tint.b);
    }
  }
  if(!blocks.length)return;
  geo.setAttribute('color',colors);
  const mat=m.material as T.MeshStandardMaterial;
  mat.vertexColors=true;mat.color.set(0xe2e4e4);mat.needsUpdate=true;
}
export function streetV6(root:T.Object3D,k:string){
  if(root.userData.streetV6||!['s1','s2','s3','eco','asis'].includes(k))return;
  root.userData.streetV6=true;
  root.updateMatrixWorld(true);
  const old:T.Mesh[]=[],trunks:T.Box3[]=[],crowns:T.Box3[]=[],shrubs:T.Box3[]=[];
  root.traverse(o=>{
    const m=o as T.Mesh;
    if(!m.isMesh||Array.isArray(m.material))return;
    const mat=m.material as T.MeshStandardMaterial;
    if(/周边建筑白模/.test(mat.name))neighbours(m);
    if(mat.name==='外景细化_邻楼玻璃'){
      mat.map=glazing??=glazingMap();mat.roughness=.34;mat.metalness=.21;mat.envMapIntensity=.43;mat.needsUpdate=true;
    }
    if(/树干/.test(mat.name)){
      trunks.push(...boxes(m,48));old.push(m);
    }
    if(/树冠/.test(mat.name)){
      let parent:T.Object3D|null=m,platform=false;
      while(parent&&parent!==root){if(/^平台/.test(parent.name))platform=true;parent=parent.parent}
      if(platform)shrubs.push(...boxes(m,240));else crowns.push(...boxes(m,60));
      old.push(m);
    }
    if(/^外景细化_(常绿树叶簇|树枝)$/.test(mat.name))old.push(m);
  });
  // Leave the previous planting intact for future exports with different topology.
  if(!trunks.length||crowns.length!==3*trunks.length||!trunks.every((b,i)=>{
    const a=b.getCenter(v()),p=crowns[3*i].getCenter(v());
    return b.getSize(v()).y>2&&Math.hypot(a.x-p.x,a.z-p.z)<.4;
  }))return;
  const group=vegetation(trunks,crowns,shrubs);
  for(const m of old)m.visible=false;
  root.add(group);
}
