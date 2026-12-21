import * as THREE from 'three';
import { FIT, fitoutRelease } from './fitout';
import ADJUST from './fit_adjust.json';
import DATA from './campus_data.json';
import { daylightV6 } from './windowsV6';

if(fitoutRelease) for(const [id,floor] of Object.entries(fitoutRelease.floors)){
  daylightV6[id]=floor.daylight;
}

type Lamp = { x:number; y:number; h:number; w:number; d:number; panel:boolean };
const positions = new Map<string,Lamp[]>();

// The two layout drawings predate coordination. Keep the AC points fixed and
// resolve clashes only in the film layer, sharing the result with its lights.
export function lampPositionsV6(id:string,height:number):Lamp[] {
  const fit=FIT[id], key=id+'@'+height;
  if(!fit) return [];
  const cached=positions.get(key);
  if(cached) return cached;
  if(fitoutRelease){
    const placed=fit.lamps.map(([x,y,w,d,panel,h])=>({x,y,h,w,d,panel:!!panel}));
    positions.set(key,placed);
    return placed;
  }
  const adjustments=(ADJUST as Record<string,Record<string,number[]>>)[id];
  const occupied=fit.ac.map(([x,y])=>({x,y,w:.95,d:.95}));
  const lamps=fit.lamps.map(([x0,y0,w,d,panel])=>{
    const [x,y,h]=adjustments?.[x0.toFixed(2)+','+y0.toFixed(2)]??[x0,y0,fit.h];
    return {x,y,h:Math.min(height-.015,h),w,d,panel:!!panel};
  });
  for(const lamp of lamps){
    const {x,y,w,d,panel}=lamp;
    const width=w+(panel ? .035:0), depth=d+(panel ? .035:0);
    const clashes=(a:number,b:number)=>occupied.find(v=>
      Math.abs(a-v.x)<(width+v.w)/2+.012 && Math.abs(b-v.y)<(depth+v.d)/2+.012);
    const hit=clashes(x,y);
    if(hit){
      const dx=(width+hit.w)/2+.024, dy=(depth+hit.d)/2+.024;
      const options=[[hit.x-dx,y],[hit.x+dx,y],[x,hit.y-dy],[x,hit.y+dy]];
      // Preserve a row of end-to-end battens when shortening the gap.
      const inRow=hit.x===x && width<depth && hit.w<hit.d;
      const dist=([a,b]:number[])=>Math.hypot((a-x)*(inRow?2:1),b-y);
      const best=options.sort((a,b)=>dist(a)-dist(b)).find(([a,b])=>!clashes(a,b));
      if(best) [lamp.x,lamp.y]=best;
    }
    occupied.push({x:lamp.x,y:lamp.y,w:width,d:depth});
  }
  positions.set(key,lamps);
  return lamps;
}

// Bent edge around the perimeter. Keep the horizontal surfaces flat while the
// shallow return catches the reflection from the environment map.
function shell(rx:number,rz:number) {
  const points:number[]=[], uvs:number[]=[], indices:number[]=[];
  const rim=[[1-rx,1],[-1+rx,1],[-1,1-rz],[-1,-1+rz],
    [-1+rx,-1],[1-rx,-1],[1,-1+rz],[1,1-rz]];
  for(const [y,f] of [[-.5,.52],[-.24,0],[.5,0]]){
    for(const [x,z] of rim){
      const a=x*(1-f*rx), b=z*(1-f*rz);
      points.push(a*.5,y,b*.5); uvs.push(.5+a*.5,.5+b*.5);
    }
  }
  for(let i=0;i<8;i++){
    const j=(i+1)%8;
    for(const n of [0,8]) indices.push(i+n,i+n+8,j+n, j+n,i+n+8,j+n+8);
    if(i>0&&i<7) indices.push(0,i,i+1,16,i+17,i+16);
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(points,3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(uvs,2));
  g.setIndex(indices);
  const flat=g.toNonIndexed();
  flat.computeVertexNormals();
  return flat;
}

// Small mipmapped masks, generated once and usable in the offline page.
function mask(opal:boolean){
  const n=256, data=new Uint8Array(n*n*4);
  for(let i=0;i<n*n;i++){
    const x=(i%n+.5)/n*2-1, z=(Math.floor(i/n)+.5)/n*2-1;
    const edge=Math.max(Math.abs(x),Math.abs(z));
    const a=opal ? .93-.56*edge**16+.045*Math.cos(z*185)*Math.cos(x*185)
      : Math.max(0,1-x*x-z*z)**2;
    data.fill(Math.round(a*255),4*i,4*i+3);
    data[4*i+3]=255;
  }
  const tex=new THREE.DataTexture(data,n,n);
  tex.generateMipmaps=true;
  tex.magFilter=THREE.LinearFilter;
  tex.minFilter=THREE.LinearMipmapLinearFilter;
  tex.needsUpdate=true;
  return tex;
}

function palette(){
  const metal=new THREE.MeshStandardMaterial({roughness:.39,metalness:.56});
  const enamel=new THREE.MeshStandardMaterial({roughness:.41,metalness:.12});
  const opal=new THREE.MeshStandardMaterial({color:0xd2dcdf,roughness:.55,
    emissive:0xf5fcff,emissiveIntensity:3.9,emissiveMap:mask(true)});
  const indicator=new THREE.MeshBasicMaterial({toneMapped:false});
  const soft=mask(false);
  const spot=new THREE.MeshBasicMaterial({alphaMap:soft,color:0xdeefff,
    opacity:.27,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending});
  const contact=new THREE.MeshBasicMaterial({alphaMap:soft,color:0x1b2530,
    opacity:.52,transparent:true,depthWrite:false});
  const box=new THREE.BoxGeometry(), panel=shell(.025,.025), strip=shell(.018,.16);
  const disk=new THREE.CylinderGeometry(.5,.5,1,8);
  const plate=new THREE.PlaneGeometry().rotateX(Math.PI/2);
  return {metal,enamel,opal,indicator,spot,contact,box,panel,strip,disk,plate};
}
let shared:ReturnType<typeof palette>|undefined;

export function fixturesV6(group:THREE.Group,id:string,height:number){
  const fit=FIT[id];
  if(!fit) return;
  const {metal,enamel,opal,indicator,spot,contact,box,panel,strip,disk,plate}=shared??=palette();
  type Batch={geo:THREE.BufferGeometry;mat:THREE.Material;poses:THREE.Matrix4[];colors:number[]};
  const batches:Batch[]=[];
  const pose=new THREE.Object3D(), root=new THREE.Object3D();
  function anchor(x:number,h:number,y:number,turn=0){
    root.position.set(x,h,-y);
    root.rotation.y=turn;
    root.updateMatrix();
  }
  function part(geo:THREE.BufferGeometry,mat:THREE.Material,color:number,
                x:number,y:number,z:number,w:number,t:number,d:number,turn=0,tilt=0){
    let batch=batches.find(b=>b.geo===geo&&b.mat===mat);
    if(!batch){
      batch={geo,mat,poses:[],colors:[]};
      batches.push(batch);
    }
    pose.position.set(x,y,z);
    pose.rotation.set(tilt,turn,0,'YXZ');
    pose.scale.set(w,t,d);
    pose.updateMatrix();
    batch.poses.push(new THREE.Matrix4().multiplyMatrices(root.matrix,pose.matrix));
    batch.colors.push(color);
  }
  const signs=[-1,1], white=0xe4e8e7, seam=0x445158, zinc=0x929fa4, voidColor=0x1d292e;
  const screw=(x:number,y:number,z:number)=>{
    part(disk,metal,0x849096,x,y,z,.009,.002,.009);
    part(box,enamel,seam,x,y-.0013,z,.005,.0007,.0013,.65);
  };

  const [span,depth]=DATA.buildings[id.split('-')[0] as keyof typeof DATA.buildings].size;
  // The schedule gives the lens elevation. Suspended fixtures use a full
  // chassis. The cleanroom and grid fittings have only the reveal below deck.
  for(const {x,y,w,d,h,panel:square} of lampPositionsV6(id,height)){
    anchor(x,h,y,d>w?Math.PI/2:0);
    const drop=height-h, hanging=drop>.1;
    const length=Math.max(w,d)+(square ? .035:0), width=Math.min(w,d)+(square ? .035:0);
    const tall=hanging?(square ? .04:.073):drop;
    const lip=square ? .018:.009, cap=square?lip:.033;
    const lens=square ? .003:hanging ? .026:.005;
    const shape=square?panel:strip;
    part(shape,enamel,white,0,(tall+lens)/2,0,length,tall-lens,width);
    part(shape,enamel,seam,0,lens-.001,0,length-cap*2+.006,.002,width-lip*2+.005);
    part(shape,opal,0xffffff,0,(lens-.002)/2,0,length-cap*2,lens-.002,width-lip*2);
    const dx=2*Math.max(0,Math.min(x,span-x)), dz=2*Math.max(0,Math.min(y,depth-y));
    const limitX=d>w?dz:dx, limitZ=d>w?dx:dz;
    if(limitX && limitZ) part(plate,spot,0xffffff,0,drop-.004,0,
      Math.min(length+1.24,limitX),1,Math.min(width+1.14,limitZ));
    for(const s of signs){
      if(square){
        for(const k of signs) screw(s*(length/2-.011),lens-.001,k*(width/2-.011));
      } else {
        part(box,enamel,0xcbd2d2,s*(length/2-.017),lens*.55,0,.03,lens*.9,width*.84);
        for(const k of signs){
          part(box,metal,zinc,s*length*.32,lens+.001,k*(width/2-.003),
            .024,Math.min(tall*.55,.024),.008);
        }
      }
      if(!hanging) continue;
      const xx=s*length*.35;
      part(box,metal,zinc,xx,tall+.005,0,.049,.01,.062);
      part(disk,metal,zinc,xx,(drop+tall)/2,0,.006,drop-tall,.006);
      part(disk,metal,seam,xx,tall+.018,0,.015,.018,.015);
      part(disk,metal,zinc,xx,drop-.006,0,.058,.012,.058);
    }
    if(hanging){
      const xx=-length*.35+.042;
      part(disk,enamel,seam,xx,(drop+tall)/2,0,.009,drop-tall,.009);
      part(disk,enamel,zinc,xx,tall+.009,0,.021,.018,.021);
      part(disk,enamel,seam,xx,drop-.004,0,.031,.008,.031);
    }
  }

  // Four-way cassette. 950 mm fascia, 840 mm body and 492 mm return.
  // Reference profiles: Gree CASGRILLE1LG and Signify CoreLine WT120C.
  for(const [x,y] of fit.ac){
    const h=Math.min(height-.016,fit.h), drop=height-h;
    anchor(x,h,y);
    const top=Math.min(.04,drop);
    part(plate,contact,0xffffff,0,drop-.004,0,1.78,1,1.78);
    part(panel,enamel,0xb7c2c5,0,(top+.009)/2,0,.95,top-.009,.95);
    part(panel,enamel,white,0,.003,0,.944,.012,.944);
    part(panel,enamel,seam,0,-.004,0,.551,.002,.551);
    part(panel,enamel,0xd1d9da,0,-.006,0,.544,.002,.544);
    part(box,enamel,voidColor,0,-.008,0,.492,.002,.492);
    for(const s of signs){
      part(box,enamel,0x657176,s*.119,-.011,0,.006,.004,.49);
      part(box,enamel,seam,s*.18,-.008,.26,.046,.004,.009);
    }
    for(let i=-13;i<=13;i++){
      part(box,enamel,0xdfe6e5,0,-.015,i*.018,.492,.009,.007,0,.22);
    }
    // Move the local frame around the four edges so the blades tip outward.
    for(let side=0;side<4;side++){
      anchor(x,h,y,side*Math.PI/2);
      part(strip,enamel,voidColor,0,-.0045,.37,.616,.003,.092);
      for(const s of signs){
        part(box,enamel,seam,s*.286,-.012,.37,.007,.012,.049);
      }
      part(strip,enamel,0xcbd7da,0,-.019,.377,.6,.006,.059,0,.36);
      part(strip,enamel,0x9faeb0,0,-.012,.34,.594,.005,.018,0,.36);
      part(panel,enamel,0x839093,.39,-.004,.39,.125,.002,.125);
      part(panel,enamel,white,.39,-.006,.39,.121,.002,.121);
      screw(.427,-.008,.427);
    }
    anchor(x,h,y);
    part(strip,enamel,voidColor,.38,-.009,.38,.066,.004,.024);
    part(disk,indicator,0x58efb2,.36,-.012,.38,.007,.002,.007);
    part(disk,enamel,0x899094,.38,-.012,.38,.006,.002,.006);
    if(drop<=top) continue;
    const body=Math.min(.25,drop-top);
    part(panel,metal,zinc,0,top+body/2,0,.84,body,.84);
    for(let i=0;i<4;i++){
      anchor(x,h,y,i*Math.PI/2);
      for(const s of signs){
        part(box,metal,0xbac3c6,0,top+body*(.5+s*.397),.423,.81,.016,.006);
      }
      part(box,metal,zinc,.39,.11,.432,.046,.01,.041);
      part(disk,metal,zinc,.39,(drop+.096)/2,.441,.011,drop-.096,.011);
      part(disk,metal,seam,.39,.1,.441,.023,.011,.023);
      part(disk,metal,zinc,.39,drop-.007,.441,.046,.014,.046);
    }
  }
  const tint=new THREE.Color();
  for(const {geo,mat,poses,colors} of batches){
    const mesh=new THREE.InstancedMesh(geo,mat,poses.length);
    mesh.name='装修 · '+id+' · 灯具与四向天花机';
    poses.forEach((p,i)=>{
      mesh.setMatrixAt(i,p);
      mesh.setColorAt(i,tint.setHex(colors[i]));
    });
    mesh.receiveShadow=mat===metal||mat===enamel;
    group.add(mesh);
  }
}
