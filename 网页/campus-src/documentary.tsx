import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import type { CellDyn } from '../../无人仓储系统/web/src/twin/scene';
import type { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { bi, langButton, onLang, switchLang } from './bilingual';
const V = (x:number,y:number,z:number)=>new THREE.Vector3(x,y,z);
const q = new URLSearchParams(location.search);
const embedded=(window as any).__filmEmbedded || q.get('film')==='1';

export async function dataModel(id:string) {
  const node=document.getElementById(id);
  if(!node) throw Error('Missing embedded model '+id);
  const raw=atob(node.textContent!), bytes=new Uint8Array(raw.length);
  for(let i=0;i<raw.length;i++) bytes[i]=raw.charCodeAt(i);
  const data=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  return data;
}

// Diffuse skylight, a softened solar disc and low-contrast haze. Fixed in the world
// rather than the viewport, so the horizon and glossy reflections rotate together.
function daylight() {
  const w=1024,h=512, rgb=new Uint16Array(w*h*4);
  const sky=new THREE.Color(0x5084b4), fog=new THREE.Color(0xe3edf1), soil=new THREE.Color(0x93938a);
  const d=V(-72,89,62).normalize(), c=new THREE.Color();
  for(let y=0;y<h;y++) {
    const lat=(y+.5)/h*Math.PI-Math.PI/2, v=Math.sin(lat), f=Math.cos(lat);
    for(let x=0;x<w;x++){
      const u=((x+.5)/w-.5)*Math.PI*2, i=(x+y*w)*4;
      const dot=Math.max(0,Math.cos(u)*f*d.x+v*d.y+Math.sin(u)*f*d.z);
      c.copy(fog).lerp(v>0?sky:soil,Math.pow(Math.abs(v),.44)).multiplyScalar(v>0?1.17:.53);
      const glow=0.57*dot**12+2.4*dot**256+36*dot**17000;
      rgb[i]=THREE.DataUtils.toHalfFloat(c.r+glow);
      rgb[i+1]=THREE.DataUtils.toHalfFloat(c.g+glow*.89);
      rgb[i+2]=THREE.DataUtils.toHalfFloat(c.b+glow*.72);
      rgb[i+3]=THREE.DataUtils.toHalfFloat(1);
    }
  }
  const tex=new THREE.DataTexture(rgb,w,h,THREE.RGBAFormat,THREE.HalfFloatType);
  tex.mapping=THREE.EquirectangularReflectionMapping;
  tex.minFilter=tex.magFilter=THREE.LinearFilter; tex.needsUpdate=true;
  return tex;
}

export function studioLighting(scene:THREE.Scene,renderer:THREE.WebGLRenderer,sun:THREE.DirectionalLight){
  const hemi=new THREE.HemisphereLight(0xe4f1ff,0xd5cabb,.38);
  scene.add(hemi);
  const sky=daylight(), pm=new THREE.PMREMGenerator(renderer);
  const env=pm.fromEquirectangular(sky), room=new RoomEnvironment();
  const shop=pm.fromScene(room,.033);
  pm.dispose();room.dispose();
  const fog=new THREE.Fog(0xd7e2e5, 90,340);
  scene.background=sky; scene.backgroundIntensity=.93; scene.fog=fog;
  scene.environment=env.texture; scene.environmentIntensity=.65;
  renderer.toneMapping=THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.00;
  sun.color.set(0xffeed6);sun.intensity=2.7;
  sun.shadow.radius=3;
  const lightDir=V(-72,89,62);
  let outdoor=true, planned=false;
  const setSun=(t:THREE.Vector3,size:number)=>{
    sun.position.copy(t).add(lightDir);sun.target.position.copy(t);
    Object.assign(sun.shadow.camera,{left:-size,right:size,top:size,bottom:-size,near:4,far:280});
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.bias=-(size>60?.00014:.000044);
    sun.shadow.normalBias=size>60?.036:.009;
  };
  setSun(V(12,0,-25),95);
  return {
    view(isExterior:boolean,mode:string){
      outdoor=isExterior; planned=mode==='plan';
      scene.background=planned?new THREE.Color(0xedeff0):sky;
      scene.environment=isExterior?env.texture:shop.texture;
      scene.environmentIntensity=isExterior?.57:.48;
      scene.fog=planned?null:fog;
      fog.near=isExterior?85:57;fog.far=isExterior?290:190;
      hemi.intensity=isExterior?.47:.37;
      sun.color.set(isExterior?0xffeed6:0xfff5e7);
      sun.intensity=isExterior?2.62:1.17;
      renderer.toneMappingExposure=isExterior?1.04:.91;
    },
    shadow(camera:THREE.Camera, target:THREE.Vector3, mode:string, mark:()=>void) {
      const r=camera.position.distanceTo(target);
      const tight=!planned && mode==='bird' && r<35;
      const size=tight?(r<15?18:43):95;
      const aim=tight?target:V(12,0,-25);
      if(size!==sun.shadow.camera.right||aim.distanceToSquared(sun.target.position)>size*size*.07) {
        setSun(aim,size);
        mark();
      }
    }
  };
}

// The ground floor is dynamic geometry, unlike the glTF upper storeys.
// Project a single world-space epoxy finish and contact mask across its batches.
export function factoryFinish(mats:Record<string,THREE.MeshStandardMaterial>,root:THREE.Group,cells:CellDyn[]) {
  const w=768,h=3072;
  const cvs=document.createElement('canvas'); cvs.width=w;cvs.height=h;
  const g=cvs.getContext('2d')!;
  g.fillStyle='#ffffff';g.fillRect(0,0,w,h);
  g.scale(w/32,h/128);g.translate(2,85);
  let seed=28391;
  const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
  for(let y=-85;y<43;y+=4)for(let x=-2;x<30;x+=4) {
    g.fillStyle='rgba(20,25,24,'+(.01+rand()*.043)+')';
    g.fillRect(x,y,4,4);
    g.strokeStyle='rgba(20,25,24,.17)';g.lineWidth=.018;g.strokeRect(x,y,4,4);
  }
  const shadow=(x:number,z:number,w:number,d:number)=>{
    g.save();g.filter='blur(3px)';g.fillStyle='rgba(11,19,27,.58)';
    g.fillRect(x-w/2,z-d/2,w,d);g.restore();
  };
  for(const {g:c} of cells)shadow(c.wx+c.d*c.L*.5,-c.yc,c.L+.08,c.W+.11);
  root.updateMatrixWorld(true);
  const matrix=new THREE.Matrix4(),bm=new THREE.Matrix4(),box=new THREE.Box3();
  root.traverse(m=>{
    if(!(m instanceof THREE.InstancedMesh)||m.count>3000)return;
    if(!m.geometry.boundingBox)m.geometry.computeBoundingBox();
    for(let i=0;i<m.count;i++){
      m.getMatrixAt(i,matrix);bm.multiplyMatrices(m.matrixWorld,matrix);
      box.copy(m.geometry.boundingBox!).applyMatrix4(bm);
      const a=box.max.x-box.min.x,b=box.max.z-box.min.z;
      if(box.min.y>.06||box.max.y<.23||a*b>20||a>10||b>10)continue;
      shadow((box.max.x+box.min.x)/2,(box.max.z+box.min.z)/2,a+.11,b+.11);
    }
  });
  const pixels=g.getImageData(0,0,w,h);
  for(let i=0;i<pixels.data.length;i+=4) {
    const k=rand()*10+rand()*7;
    pixels.data[i]-=k;pixels.data[i+1]-=k;pixels.data[i+2]-=k;
  }
  g.putImageData(pixels,0,0);
  const f=new THREE.CanvasTexture(cvs);f.flipY=false;f.anisotropy=8;f.colorSpace=THREE.SRGBColorSpace;
  for(const key of ['floor1','floor2','zone','zoneW','zoneG','zoneR']) {
    const mat=mats[key];if(!mat)continue;
    mat.roughness=.38; mat.metalness=.055;
    mat.onBeforeCompile=shader=>{
      shader.uniforms.coatMask={value:f};
      shader.vertexShader='varying vec2 vCoat;\n'+shader.vertexShader.replace('#include <project_vertex>',
        '#include <project_vertex>\nvec4 wc=vec4(transformed,1.0);\n#ifdef USE_INSTANCING\nwc=instanceMatrix*wc;\n#endif\nvCoat=((modelMatrix*wc).xz+vec2(2.,85.))/vec2(32.,128.);');
      shader.fragmentShader='uniform sampler2D coatMask; varying vec2 vCoat;\n'+shader.fragmentShader.replace('#include <map_fragment>',
        '#include <map_fragment>\ndiffuseColor.rgb*=texture2D(coatMask,vCoat).rgb;');
    };
  }
  for(const key of ['mBody','mAcc','picker','pipe','crane','door','runway','table']) {
    mats[key].roughness=.39;mats[key].metalness=.24;
  }
}

type Shot={id:string, zh:string,en:string,b:'26'|'28'|'both',floor:'1F'|'2F'|'3F'|'all',eye:THREE.Vector3,aim:THREE.Vector3};
const shots:Shot[]=[
  {id:'site',zh:'全景',en:'Campus',b:'both',floor:'all',eye:V(-85,56,42),aim:V(11,5,-24)},
  {id:'gate',zh:'外立面',en:'Façade',b:'26',floor:'all',eye:V(-24,6,41),aim:V(6,6,17)},
  {id:'press',zh:'注塑',en:'Moulding',b:'26',floor:'1F',eye:V(10.4,2.46,13.65),aim:V(16.5,1.27,8.55)},
  {id:'warehouse',zh:'仓储',en:'Storage',b:'28',floor:'1F',eye:V(10.7,2.05,-38.72),aim:V(12.6,1.8,-47.3)},
  {id:'sewing',zh:'车缝',en:'Sewing',b:'26',floor:'2F',eye:V(10.1,7.32,24.65),aim:V(14.4,6.38,15.5)},
  {id:'production',zh:'组装',en:'Assembly',b:'28',floor:'2F',eye:V(7.85,7.53,-42),aim:V(5.4,6.7,-49)},
  {id:'packing',zh:'包装',en:'Packing',b:'26',floor:'3F',eye:V(20.35,11.72,13.55),aim:V(23.4,10.91,4.1)},
  {id:'office',zh:'会议',en:'Meeting',b:'28',floor:'3F',eye:V(9.33,11.15,-37.85),aim:V(11,10.46,-41.3)}
];

export function studioControls(api:{
  scene:THREE.Scene,cam:THREE.PerspectiveCamera,orbit:OrbitControls,stage:HTMLElement,apply:()=>Promise<void>,frame:()=>void,ui:()=>void,
  resize:()=>void,setDemo:(on:boolean)=>Promise<void>,story:any,show:{labels:boolean},tr:(zh:string,en:string)=>string,
  reset:(b:Shot['b'],f:Shot['floor'],s:string)=>void,getScheme:()=>string,getDemo:()=>boolean
}){
  const {cam,orbit,stage,apply,frame,ui,resize,tr}=api;
  const noDemo=(window as any).__noDemo || /nodemo/.test(location.hash);
  if(embedded){
    void apply().then(()=>{frame();ui();if(!noDemo) void api.setDemo(true);});
    return;
  }
  const interior=shotInterior(api.scene);
  const style=document.createElement('style');
  style.textContent=STYLE;
  document.head.append(style);
  const controls=document.createElement('nav');
  controls.id='cinema';
  const schemeNames=['asis','eco','s1','s2','s3'];
  controls.innerHTML='<div class="doc-head"><strong>'+bi('稔田厂区','Rentian')+'</strong><span id="doc-level"></span></div>'+
    '<div class="doc-tools"><select id="doc-scheme" aria-label="外墙方案 / Facade">'+
    schemeNames.map(id=>'<option value="'+id+'"></option>').join('')+
    '</select><button id="doc-interface">'+bi('楼层与演示','Floor controls')+'</button>'+langButton('doc-lang')+'</div>'+
    '<div class="doc-shots">'+shots.map((s,i)=>'<button data-shot="'+s.id+'"><small>0'+(i+1)+'</small>'+bi(s.zh,s.en)+'</button>').join('')+'</div>';
  stage.append(controls);
  const select=controls.querySelector('select')!;
  const title=document.title;
  onLang(()=>{
    document.title=tr(title,'Rentian site in 3D');
    schemeNames.forEach((_,i)=>select.options[i].text=tr(['现状','经济版','方案一','方案二','方案三'][i],['As is','Economy','Option 1','Option 2','Option 3'][i]));
  });
  controls.querySelector<HTMLElement>('#doc-lang')!.onclick=switchLang;
  const back=document.createElement('button');back.id='doc-back';back.innerHTML='<span lang="zh">镜头</span><span lang="en">Shots</span>';
  document.querySelector('header .brand')!.after(back);
  let current=shots.find(s=>s.id===q.get('shot'))??shots[0];
  let scheme=schemeNames.includes(q.get('scheme')||'')?q.get('scheme')!:'s1';
  let serial=0,oldLabels=api.show.labels;
  const stamp=(s:Shot)=>{controls.querySelector('#doc-level')!.innerHTML=s.floor==='all'?bi('建筑外景','Exterior'):bi(s.b+' 栋  ·  '+s.floor,s.b+'  /  '+s.floor);};
  async function move(s:Shot,repeat=false){
    const n=++serial;current=s;
    const first=!document.body.classList.contains('doc');
    if(first) oldLabels=api.show.labels;
    document.body.classList.add('doc');
    controls.querySelectorAll('button[data-shot]').forEach(e=>e.setAttribute('aria-pressed',String((e as HTMLElement).dataset.shot===s.id)));
    select.hidden=s.floor!=='all';select.value=scheme;stamp(s);
    if(api.story.active)api.story.stop();
    if(api.getDemo() && s.floor!=='1F')await api.setDemo(false);
    if(n!==serial)return;
    api.show.labels=false;api.reset(s.b,s.floor,scheme);
    await apply();if(n!==serial)return;
    if(s.floor==='1F'&&!noDemo&&!api.getDemo())await api.setDemo(true);
    if(n!==serial)return;
    interior(s);resize();ui();
    if(!repeat){
      cam.position.copy(s.eye);orbit.target.copy(s.aim);
      const damping=orbit.enableDamping;orbit.enableDamping=false;orbit.update();orbit.enableDamping=damping;
      cam.position.copy(s.eye);orbit.target.copy(s.aim);orbit.update();
    }
      const factor=cam.aspect<1.1?1.4:1;
      cam.fov=Math.min(77,(s.floor==='all'?43:56)*factor);cam.updateProjectionMatrix();
    document.body.dataset.shot=s.id;
  }
  controls.querySelectorAll('button[data-shot]').forEach((el,i)=>el.addEventListener('click',()=>void move(shots[i])));
  select.onchange=()=>{scheme=select.value;void move(current,true);};
  const leave=async()=>{
    interior();serial++;document.body.classList.remove('doc');delete document.body.dataset.shot;
    api.show.labels=oldLabels;
    await apply();resize();ui();frame();
  };
  controls.querySelector('#doc-interface')!.addEventListener('click',()=>void leave());
  back.onclick=()=>{scheme=api.getScheme();void move(current);};
  document.addEventListener('keydown',ev=>{
    if(!document.body.classList.contains('doc')||ev.target===select||ev.metaKey||ev.ctrlKey||ev.altKey)return;
    if(ev.key==='Escape')void leave();
    if(/^[1-8]$/.test(ev.key))void move(shots[Number(ev.key)-1]);
  });
  void move(current);
}

const STYLE=`
#cinema{display:none}
.doc #app{display:block}
.doc #app>header,.doc #app>aside,.doc #stage>.card,.doc #stage>#labels{display:none!important}
.doc #stage{height:100dvh;width:100vw;position:relative;background:#c4cfd3}
#doc-back{border-radius:8px;background:#244c4b;color:white;padding:7px 12px;font:inherit;cursor:pointer;border:0}
.doc #cinema{display:block;position:absolute;inset:0;z-index:2;pointer-events:none;font-family:system-ui,"Microsoft YaHei",sans-serif;color:white;box-shadow:inset 0 0 90px #19222735;background:linear-gradient(180deg,#0d1c275e,transparent 16%,transparent 82%,#0d1c2752)}
#cinema button,#cinema select,#cinema .doc-shots{pointer-events:auto}
#cinema .doc-head{position:absolute;top:24px;left:30px;display:flex;gap:16px;align-items:center;text-shadow:0 1px 3px #0006}
.doc-head strong{letter-spacing:.09em;font-size:19px;font-weight:650}
.doc-head>span{font-size:13px;border-left:1px solid #ffffff80;padding-left:16px}
.doc-tools{position:absolute;top:20px;right:24px;display:flex;gap:7px}
.doc-tools select,.doc-tools button,.doc-shots{border:1px solid #ffffff38;color:#f6f9f9;background:#0a1a24df;border-radius:9px;backdrop-filter:blur(17px);box-shadow:0 4px 16px #15202314}
.doc-tools select,.doc-tools button{padding:9px 14px;font:inherit;cursor:pointer}
.doc-tools select option{background:#142833}
.doc-shots{position:absolute;bottom:24px;left:50%;transform:translateX(-50%);max-width:calc(100vw - 32px);display:flex;gap:3px;padding:5px;overflow:auto;scrollbar-width:thin}
.doc-shots button{color:white;display:flex;gap:8px;align-items:baseline;background:none;border:0;border-radius:5px;white-space:nowrap;cursor:pointer;font:inherit;padding:10px 14px}
.doc-shots button small{font:11px Consolas,monospace;color:#adbcc4}
.doc-shots button:hover,.doc-tools button:hover{background:#43585f}
.doc-shots button[aria-pressed=true]{background:#f3f6f4;color:#0c2025}
.doc-shots button[aria-pressed=true] small{color:#387c77}
@media(max-width:700px){#cinema .doc-head{left:15px;top:17px;gap:9px}.doc-head>span{display:none}.doc-head strong{font-size:16px}.doc-tools{top:12px;right:12px}.doc-tools select,.doc-tools button{padding:7px 10px;font-size:12px}.doc-shots{bottom:14px;display:grid;grid-template-columns:repeat(4,minmax(50px,1fr));width:min(95vw,410px)}.doc-shots button{padding:9px 0;justify-content:center;font-size:12px}.doc-shots button small{display:none}}
`;
import { FIT, fitoutRelease } from './fitout';
import ADJUST from './fit_adjust.json';
import DATA from './campus_data.json';

// Only for interior camera presets. Fixture positions come from the same fitout
// schedule and crane adjustments as the engineering view. One-sided surfaces
// automatically reveal the plan when a visitor orbits above the ceiling.
function shotInterior(scene:THREE.Scene){
  const cache=new Map<string,THREE.Group>();
  const key=new THREE.PointLight(0xeff7ff,0,8,2), fill=new THREE.PointLight(0xfff0dd,0,8,2);
  scene.add(key,fill);
  const base=new THREE.MeshStandardMaterial({color:0xd8dedd,roughness:.82,emissive:0x43494b,emissiveIntensity:.42});
  const trim=new THREE.MeshStandardMaterial({color:0x7d8a8e,roughness:.46,metalness:.26});
  const lamp=new THREE.MeshStandardMaterial({color:0xf5fbff,emissive:0xf7ffff,emissiveIntensity:6});
  const channel=new THREE.MeshStandardMaterial({color:0x465054,roughness:.75});
  const plate=new THREE.PlaneGeometry(1,1).rotateX(Math.PI/2);
  return (s?:Shot)=>{
    for(const g of cache.values())g.visible=false;
    key.intensity=fill.intensity=0;
    if(!s||s.b==='both'||s.floor==='all')return;
    const id=s.b+'-'+s.floor, fit=FIT[id];
    if(!fit)return;
    const info=DATA.buildings[s.b], [xx,yy]=info.origin,[width,depth]=info.size;
    const floor=DATA.blevels[s.b][s.floor]+(s.floor==='1F'?.035:0);
    const fitted=fitoutRelease?.floors[id];
    const height=fitted ? fitted.slab : id==='26-1F'?4.25:id==='28-1F'?4.43:fit.ceiling?3.02:3.34;
    const lampCoords:THREE.Vector3[]=[];
    const rows=new Map<THREE.Material,THREE.Matrix4[]>();
    const hangers:THREE.Matrix4[]=[];
    function plane(mat:THREE.Material,x:number,y:number,h:number,w:number,d:number){
      if(!rows.has(mat))rows.set(mat,[]);
      rows.get(mat)!.push(new THREE.Matrix4().makeScale(w,1,d).setPosition(x,h,-y));
    }
    if(!fitted){
      plane(base,width/2,depth/2,height,width,depth);
      const step=fit.ceiling?1.2:3;
      for(let x=step;x<width;x+=step)plane(trim,x,depth/2,height-.002,.011,depth);
      for(let y=step;y<depth;y+=step)plane(trim,width/2,y,height-.003,width,.011);
    }
    for(const [x0,y0,w,d] of fit.lamps){
      const [x,y,z]=(ADJUST as Record<string,Record<string,number[]>>)[id]?.[x0.toFixed(2)+','+y0.toFixed(2)]??[x0,y0,fit.h];
      const h=Math.min(height-.015,z);
      plane(trim,x,y,h+.009,w+.055,d+.055);
      plane(lamp,x,y,h,w,d);
      lampCoords.push(V(xx+x,floor+h-.26,-yy-y));
      if(h<height-.1&&!cache.get(id)?.parent) {
        for(const sign of [-1,1]){
          hangers.push(new THREE.Matrix4().makeScale(.008,height-h,.008)
            .setPosition(x+(w>=d?sign*w*.35:0),(height+h)*.5,-y+(w<d?sign*d*.35:0)));
        }
      }
    }
    for(const [x,y] of fit.ac){
      const h=Math.min(height-.016,fit.h);
      plane(trim,x,y,h,.97,.97);plane(base,x,y,h-.004,.945,.945);
      plane(channel,x,y,h-.009,.48,.48);
      for(let i=-7;i<=7;i++)plane(trim,x+i*.031,y,h-.012,.012,.48);
      for(const t of [-1,1]){
        plane(channel,x+t*.364,y,h-.008,.064,.66);plane(channel,x,y+t*.364,h-.008,.66,.064);
      }
    }
    if(!cache.has(id))cache.set(id,new THREE.Group());
    const group=cache.get(id)!;
    group.visible=!fitted;
    if(group.visible && !group.parent){
      group.name='装修_镜头顶面_'+id;
      if(hangers.length){
        const m=new THREE.InstancedMesh(new THREE.BoxGeometry(),trim,hangers.length);
        hangers.forEach((matrix,i)=>m.setMatrixAt(i,matrix)); group.add(m);
      }
      for(const [mat,matrices] of rows) {
        const m=new THREE.InstancedMesh(plate,mat,matrices.length);
        matrices.forEach((matrix,i)=>m.setMatrixAt(i,matrix));group.add(m);
      }
      group.position.set(xx,floor,-yy);scene.add(group);
    }
    for(const [light,p,k] of [[key,s.eye.clone().lerp(s.aim,.33),1],[fill,s.aim,.57]] as const){
      const near=lampCoords.sort((a,b)=>a.distanceToSquared(p)-b.distanceToSquared(p))[0];
      if(near) {
        light.position.copy(near);
        light.intensity=k*(height>4?5:2.2);
        lampCoords.shift();
      }
    }
  };
}
