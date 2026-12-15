import * as THREE from 'three';
import type { Layout } from '../../无人仓储系统/web/src/twin/scene';
import { layoutJson } from '../../无人仓储系统/server/src/layout/layout';

// Door leaves are boxes exported with a separate vertex per face, the same
// 24-vertex layout as the first-floor Batcher. Read the post-swing vertices
// (campus.openDoorLeaves), never an axis-aligned bound of the open door.
const V = THREE.Vector3;
type Vec = THREE.Vector3;
const up = new V(0,1,0);
const silver = 0xb1babd, nickel = 0x858f95, graphite = 0x384146, rubber = 0x1e2529;
const add = (v:Vec,u:Vec,d:number) => v.clone().addScaledVector(u,d);

function leaves(m:THREE.Mesh) {
  const pos = m.geometry.getAttribute('position');
  const out: { center:Vec; along:Vec; w:number; h:number; t:number }[] = [];
  if (!pos || pos.count%24) return out;
  for (let i=0; i<pos.count; i+=24) {
    const a = new V().fromBufferAttribute(pos,i), center = new V();
    let top=-Infinity, bottom=Infinity;
    const offsets:Vec[] = [];
    for (let j=i; j<i+24; j++) {
      const v = new V().fromBufferAttribute(pos,j);
      top=Math.max(top,v.y); bottom=Math.min(bottom,v.y);
      center.add(v);
      v.sub(a).setY(0);
      if(v.lengthSq()>1e-6) offsets.push(v);
    }
    const h=top-bottom;
    if(h<1.8 || h>3 || !offsets.length) continue;
    offsets.sort((a,b)=>a.lengthSq()-b.lengthSq());
    const t=offsets[0].length();
    const along=offsets.find(v=>v.length()>.32);
    if (!along || t<.025 || t>.09 || along.length()>2.25) continue;
    const w=along.length();
    out.push({ center:center.multiplyScalar(1/24).setY(bottom), along:along.normalize(), w,h,t });
  }
  return out;
}

// One instanced draw per shape and surface finish, attached to the source
// mesh to inherit the shell clipping, floor transform and visibility.
function hardware(m:THREE.Mesh, exterior:boolean, residential:boolean, openings:Vec[]) {
  const panels=leaves(m);
  if (!panels.length) return 0;
  const parts = [[],[],[]] as {matrix:THREE.Matrix4; color:number}[][];
  function put(kind:number,color:number,c:Vec,q:THREE.Quaternion,x:number,y:number,z:number) {
    parts[kind].push({matrix:new THREE.Matrix4().compose(c,q,new V(x,y,z)),color});
  }
  function strut(a:Vec,b:Vec,r:number,color:number) {
    const d=b.clone().sub(a), length=d.length();
    if(length<.001) return;
    put(2,color,a.clone().lerp(b,.5),new THREE.Quaternion().setFromUnitVectors(up,d.normalize()),r,length,r);
  }
  function axes(origin:Vec,u:Vec) {
    const n=new V().crossVectors(u,up);
    const q=new THREE.Quaternion().setFromAxisAngle(up,Math.atan2(-u.z,u.x));
    const at=(x:number,y:number,z:number)=>add(origin,u,x).addScaledVector(n,z).addScaledVector(up,y);
    function plate(color:number,x:number,y:number,z:number,w:number,h:number,d:number,metal=false) {
      put(metal?1:0,color,at(x,y,z),q,w,h,d);
    }
    return {at,plate};
  }

  function leaf(o:Vec,u:Vec,w:number,h:number,t:number,back?:Vec,face=0) {
    const {at,plate}=axes(o,u);
    const a=t/2, latch=w-(exterior ? .085:.13);
    // Mortise lock on the free edge, three split knuckles at the jamb.
    plate(nickel,w+.001,.995,0,.003,.204,.024,true);
    plate(graphite,w+.004,1.024,0,.008,.017,.013);
    for(const y of [.235,h-.46,h-.18]){
      const z=a+.006;
      plate(nickel,.014,y,a+.001,.033,.103,.003,true);
      strut(at(.004,y-.055,z),at(.004,y+.055,z),.009,silver);
      strut(at(.004,y-.019,z),at(.004,y+.019,z),.0095,graphite);
    }
    for(const s of [-1,1]) {
      const pin=(x:number,y:number,z:number,d:number,r:number,col:number)=>
        strut(at(x,y,s*(a+z)),at(x,y,s*(a+z+d)),r,col);
      if(!residential) {
        // Brushed kick plate over a fine black seal, countersunk fasteners.
        plate(rubber,w/2,.118,s*(a+.001),w-.036,.209,.0025);
        plate(nickel,w/2,.118,s*(a+.0028),w-.04,.205,.002,true);
        for(const x of [.038,w-.038]) for (const y of [.033,.203])
          pin(x,y,.0035,.0015,.0042,graphite);
      }
      pin(latch,exterior ? .923:.703,0,.006,.027,silver);
      pin(latch,exterior ? .923:.703,.005,.004,.013,nickel);
      plate(rubber,latch,exterior ? .923:.703,s*(a+.01),.003,.016,.002);
      if(exterior) {
        pin(latch,1.025,0,.009,.03,nickel);
        pin(latch,1.025,.009,.052,.012,silver);
        strut(at(latch+.007,1.025,s*(a+.056)),at(latch-.118,1.025,s*(a+.056)),.011,silver);
        pin(latch-.112,1.025,.029,.027,.009,silver);
      } else {
        // Original upper-storey bars span 0.80–1.50 m above the floor.
        const y=1.15-o.y;
        strut(at(latch,y-.35,s*(a+.066)),at(latch,y+.35,s*(a+.066)),.016,silver);
        for(const dy of [-.27,.27]) {
          pin(latch,y+dy,0,.003,.026,rubber);
          pin(latch,y+dy,.003,.008,.024,nickel);
          pin(latch,y+dy,.011,.055,.012,silver);
        }
      }
    }
    if(!residential && back) {
      // Surface closer (245 x 60 x 46 mm, TS 83 reference). One end of
      // the articulated arm follows the leaf, the shoe stays on the header.
      const n=new V().crossVectors(u,up);
      const sign=face||(back.dot(n)<0?-1:1);
      const z=sign*(a+.023);
      plate(graphite,.201,h-.057,z,.25,.057,.041);
      plate(nickel,.201,h-.057,z,.245,.060,.046,true);
      plate(silver,.201,h-.037,z+sign*.023,.239,.005,.003,true);
      const spindle=at(.118,h+.018,z);
      strut(at(.118,h-.027,z),spindle,.012,graphite);
      const normal=new V().crossVectors(back,up);
      if(normal.dot(u)<-.001 || Math.abs(normal.dot(u))<.001 && normal.dot(n)<0) normal.negate();
      if(face && normal.dot(n)*face<0)normal.negate();
      const shoe=add(o,back,.316).addScaledVector(normal,exterior?.15:.063);
      axes(shoe,back).plate(nickel,0,h+.043,0,.065,.026,.024,true);
      const joint=add(o,back,.23).addScaledVector(normal,.218).addScaledVector(up,h+.024);
      strut(spindle,joint,.008,graphite);
      strut(joint,shoe.addScaledVector(up,h+.043),.009,nickel);
      strut(add(joint,up,-.012),add(joint,up,.012),.013,graphite);
    }
  }

  let count=0;
  for (const {center,along,w,h,t} of panels) {
    if(exterior) {
      const {plate}=axes(center,along);
      const pair=w>1.22;
      // The sheet sits back in the external reveal. Continue the jamb
      // and header to the outside face. Both closers face the same side.
      const out=new V().crossVectors(along,up);
      const outward=out.dot(center.clone().sub(new V(13.5,0,-25)))<0?-1:1;
      const face=outward*.086;
      for(const side of [-1,1]) {
        plate(graphite,side*(w/2+.024),h/2,face,.049,h,.159);
        plate(rubber,side*(w/2-.005),h/2,0,.01,h,t+.012);
        plate(nickel,side*(w/2+.009),h/2,face,.012,h,.163,true);
      }
      plate(graphite,0,h+.026,face,w+.096,.052,.159);
      plate(rubber,0,h-.005,0,w,.01,t+.01);
      plate(nickel,0,.008,face,w,.016,.155,true);
      if(pair) plate(rubber,0,h/2,0,.009,h,t+.007);
      for(const s of pair?[1,-1]:[1]) {
        const u=along.clone().multiplyScalar(s);
        leaf(add(center,u,-w/2),u,pair?w/2:w,h,t,u,outward*s);
        count++;
      }
      continue;
    }
    // Decide which stile meets a jamb using the original portal positions.
    // This also handles the single leaves whose hinge was flipped to clear equipment.
    let dist=Infinity, hinge=add(center,along,-w/2), direction=along, back:Vec|undefined;
    for(const p of openings) for(const side of [1,-1]){
      const end=add(center,along,-side*w/2), delta=p.clone().sub(end).setY(0);
      const score=delta.lengthSq();
      if(score>=dist) continue;
      dist=score; hinge=end; direction=along.clone().multiplyScalar(side);
      back = Math.abs(delta.x)>Math.abs(delta.z)?new V(Math.sign(delta.x),0,0):new V(0,0,Math.sign(delta.z));
    }
    leaf(hinge,direction,w,h,t,dist<1.7?back:undefined);
    count++;
  }

  parts.forEach((items,i)=>{
    if(!items.length)return;
    const geo=i===2?new THREE.CylinderGeometry(1,1,1,10):new THREE.BoxGeometry();
    const mat=new THREE.MeshStandardMaterial({roughness:i===0 ? .65:i===1 ? .42:.29,metalness:i===0 ? .15:.68});
    const mesh=new THREE.InstancedMesh(geo,mat,items.length);
    mesh.name=mat.name='门扇五金V6_'+['密封及框料','拉丝钢板','精车五金'][i];
    items.forEach(({matrix,color},j)=>{
      mesh.setMatrixAt(j,matrix);
      mesh.setColorAt(j,new THREE.Color(color));
    });
    mesh.receiveShadow=true;
    mesh.castShadow=i!==2;
    mesh.raycast=()=>{};
    m.add(mesh);
  });
  return count;
}

function portals(l:Layout) {
  const list: Vec[]=[];
  function addPortal(p:number[],x=0,y=0){
    list.push(new V(x+(p[0]+p[2])/2,0,-y-(p[1]+p[3])/2));
  }
  for(const q of [...(l.XDOOR26??[]),...(l.EXIT26??[])])addPortal(q.rect);
  if(l.FIRE26) {
    addPortal(l.FIRE26.door);
    if(l.FIRE26.feedDoor)addPortal(l.FIRE26.feedDoor);
  }
  for(const r of [...(l.ROOMS26??[]),...(l.WALL26??[])]) for(const p of r.doors??[])addPortal(p);
  for(const r of l.ROOMS28??[]) for(const p of r.doors??[])addPortal(p,l.WH.ox,l.WH.oy);
  return list;
}

export function doorsV6(root:THREE.Object3D,k:string,layout?:Layout) {
  if(root.userData.doorsV6) return;
  const exterior=/^(s[123]|asis|eco)$/.test(k), first=k==='1F';
  const openings:Vec[]=first ? portals(layout ?? layoutJson() as unknown as Layout) :
    (root.userData.doorLog ?? []).map((d:{lx:number;ly:number})=>new V(d.lx,0,-d.ly));
  const meshes:THREE.Mesh[]=[], oldBars:THREE.Mesh[]=[];
  root.traverse(obj=>{
    const m=obj as THREE.Mesh;
    if(!m.isMesh || Array.isArray(m.material))return;
    if(exterior) {
      // Reject elevator panels (2.4 x 2.6 m) in leaves(). Shutters retain
      // the existing ribbing in exteriorDetails, never put pull bars on them.
      if(/深灰钢门|钢板门/.test(m.material.name))meshes.push(m);
    } else if(first){
      if(m.material.userData.leafV6 && m.userData.static)meshes.push(m);
    } else if(/门扇/.test(m.name+' '+m.parent?.name)){
      if(/实体门/.test(m.material.name))meshes.push(m);
      if(/门拉手/.test(m.material.name))oldBars.push(m);
    }
  });
  let count=0;
  for(const m of meshes) count+=hardware(m,exterior,/宿舍|场地/.test(m.name+' '+m.parent?.name),openings);
  // Only retire the old square pulls if every pair has a replacement.
  if(count && oldBars.reduce((n,m)=>n+m.geometry.attributes.position.count,0)===48*count)
    for(const m of oldBars) m.visible=false;
  root.userData.doorsV6={count};
}
