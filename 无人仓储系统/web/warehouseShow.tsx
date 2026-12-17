/** 26、28 栋物流镜头预览。复用模型、布局和调度仿真，不连接生产数据。 */
import * as T from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { SLOT_COUNT,layoutJson } from '../server/src/layout/layout';
import { createLive } from '../../网页/demo-src/live';
import { detailCellFloor } from '../../网页/campus-src/industrialDetails';
import { buildStatic, materials, type Layout } from './src/twin/scene';
import { illumination, floorFinish } from './src/twin/warehouseDetails';

const $=(id:string)=>document.getElementById(id)!;
const L=layoutJson() as unknown as Layout;
const small=matchMedia('(max-width:760px)'), reduced=matchMedia('(prefers-reduced-motion:reduce)').matches;
const render=new T.WebGLRenderer({antialias:true, powerPreference:'high-performance'});
$('stage').appendChild(render.domElement);
render.outputColorSpace=T.SRGBColorSpace;
render.shadowMap.enabled=true;
render.shadowMap.type=T.PCFSoftShadowMap;
const scene=new T.Scene();
scene.background=new T.Color(0xd4dbe0);
const mist=new T.FogExp2(0xd8dfe1,.008);
scene.fog=mist;
const camera=new T.PerspectiveCamera(46,1,.08,400);
const orbit=new OrbitControls(camera,render.domElement);
orbit.enableDamping=true;
orbit.dampingFactor=.13;
orbit.maxPolarAngle=1.558;
orbit.minDistance=.55;
orbit.maxDistance=136;
scene.add(new T.HemisphereLight(0xf2f8ff,0xb7a994,1.44));
const sun=new T.DirectionalLight(0xfff8e8,2.0);
sun.castShadow=true;
sun.shadow.mapSize.set(small.matches?1024:2048,small.matches?1024:2048);
scene.add(sun,sun.target);
illumination(render,scene,sun);
const mats=materials();
floorFinish(mats);
mats.floor1.color.setHex(0xb2babd);
mats.floor2.color.setHex(0xb7bcb8);
mats.zone.color.setHex(0x9da7aa);
mats.wall.color.setHex(0xe9eae6);
const {cells,fgStatic}=buildStatic(scene,L,mats);
detailCellFloor(scene,cells);
fgStatic.visible=false;
const live=createLive(scene,L,mats,cells);
live.sync();

// 室内机位展示轻质吊顶和成排线灯，鸟瞰自动隐去。沿货架巷道对齐，便于检查设备。
const ceiling=new T.Group();
function batch(boxes:number[][],mat:T.Material) {
  const cube=new T.BoxGeometry(1,1,1);
  const mesh=new T.InstancedMesh(cube,mat,boxes.length);
  const mx=new T.Matrix4();
  boxes.forEach(([x,y,h,w,d,t],i)=>mesh.setMatrixAt(i,mx.makeScale(w,t,d).setPosition(x,h,-y)));
  mesh.receiveShadow=true;
  ceiling.add(mesh);
}
const shell:number[][]=[[13.5,55,4.44,27,50,.08]],metal:number[][]=[],panels:number[][]=[];
for(let x=1.5;x<27;x+=3) {
  shell.push([x,55,4.38,.026,50,.065]);
  for(let y=32.2;y<80;y+=4.45) {
    metal.push([x,y,4.25,.26,3.45,.061]);
    panels.push([x,y,4.215,.215,3.37,.03]);
    for(const end of [-1,1])metal.push([x,y+end*1.33,4.335,.019,.016,.13]);
  }
}
for(let y=30;y<80;y+=5.6) {
  metal.push([13.5,y,4.336,27,.07,.08]);
  metal.push([13.5,y+.17,4.336,27,.15,.07]);
}
batch(shell,new T.MeshStandardMaterial({color:0xc5c8c6,roughness:.77}));
batch(metal,new T.MeshStandardMaterial({color:0x7f8c94,metalness:.47,roughness:.44}));
batch(panels,new T.MeshBasicMaterial({color:0xf5fcff,toneMapped:false}));
scene.add(ceiling);

// 接触阴影只沿实际架体展开，主通道与隔断不额外着色。
const shadeCanvas=document.createElement('canvas');
shadeCanvas.width=256;shadeCanvas.height=256;
const ctx=shadeCanvas.getContext('2d')!;
const shade=ctx.createImageData(256,256);
for(let j=0;j<256;j++)for(let i=0;i<256;i++){
  const edge=(n:number)=>Math.min(1,n/41,(255-n)/41);
  const v=Math.min(edge(i),edge(j)*4);
  shade.data[(j*256+i)*4+3]=Math.round(125*v*v*(3-2*v));
}
ctx.putImageData(shade,0,0);
const ao=new T.MeshBasicMaterial({map:new T.CanvasTexture(shadeCanvas),color:0x111c26,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1});
const floorPlane=new T.PlaneGeometry(1,1).rotateX(-Math.PI/2);
function contact(parent:T.Object3D,x:number,y:number,w:number,d:number){
  const m=new T.Mesh(floorPlane,ao);
  m.scale.set(w,1,d);m.position.set(x,.014,-y);parent.add(m);
}
for(const rob of live.robots.values())contact(rob.g,rob.kind==='AGV'?-.5:0,0,1.91,1.25);
contact(scene,(L.INBOUND.x0+L.INBOUND.x1)/2,L.INBOUND.ly+L.WH.oy,8.47,1.18);
for(const ws of L.WORKSTATIONS)contact(scene,ws.x,ws.dockLy+L.WH.oy+1.65,1.3,1.87);

// 货架端牌从实际排号生成。纹理按排复用。
for(const [k,cx] of L.RACK_CX.entries()){
  const canvas=document.createElement('canvas');
  canvas.width=384;canvas.height=156;
  const g=canvas.getContext('2d')!;
  g.fillStyle='#182936';g.fillRect(0,0,384,156);
  g.fillStyle='#d28728';g.fillRect(0,135,384,21);
  g.fillStyle='#ffffff';g.textAlign='center';g.font='bold 115px Arial';g.fillText('R'+String(k+1).padStart(2,'0'),192,114);
  const tex=new T.CanvasTexture(canvas);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
  const endX=cx+(k===0?.31:k===L.RACK_CX.length-1?-.31:0);
  const s=new T.Mesh(new T.BoxGeometry(.57,.235,.029),new T.MeshStandardMaterial({map:tex,roughness:.57}));
  const y=L.SEGY[0][0]+((L.RACK_FROM?.[k]??1)-1)*L.SLOT_PITCH+L.WH.oy;
  const end=L.SEGY[0][1]+L.WH.oy;
  contact(scene,endX,(y+end)/2,k===0||k===L.RACK_CX.length-1?1.1:1.94,end-y+.78);
  s.position.set(endX+L.WH.ox,3.435,-y+.07);
  scene.add(s);
}

type Pt=[number,number,number];
type Shot={name:string,desc:string,pos:Pt,aim:Pt,fov?:number};
const shots:Shot[]=[
 {name:'立体库区',desc:'28 栋 · 箱式机器人巷道',pos:[13.43,35.81,1.27],aim:[13.1,39.31,1.65],fov:56},
 {name:'输送线',desc:'28 栋 · 满箱入库与空箱回流',pos:[22.4,36.0,1.49],aim:[19.84,34.45,.88],fov:46},
 {name:'拣选台',desc:'28 栋 · 三联工作站',pos:[12.35,68.3,1.78],aim:[15.34,69.34,1.23],fov:41},
 {name:'成品仓',desc:'28 栋 · 整托存储与堆高作业',pos:[3.14,39.45,1.37],aim:[2.56,47,1.94],fov:54},
 {name:'连廊',desc:'26 栋至 28 栋 · 双层输送',pos:[14.42,24.5,2.71],aim:[16.87,30.12,2.16],fov:48},
 {name:'注塑车间',desc:'26 栋 · 取件与装箱',pos:[19.36,-8.92,1.85],aim:[14.9,-6.12,1.57],fov:50},
 {name:'全景',desc:'26 栋与 28 栋 · 物流动线',pos:[-55,-1,62],aim:[13.5,25,.63],fov:48},
];
const vector=([x,y,h]:Pt)=>new T.Vector3(x,h,-y);
let playing=!reduced, speed=1, current=0, dirty=true;
const nav=$('nav');
function resize(){
  const w=innerWidth,h=innerHeight;
  camera.aspect=w/h;
  camera.updateProjectionMatrix();
  render.setPixelRatio(Math.min(devicePixelRatio,1.65,Math.sqrt(3200000/(w*h))));
  render.setSize(w,h,false);
  dirty=true;
}
function select(n:number) {
  current=(n+shots.length)%shots.length;
  const shot=shots[current];
  orbit.reset();
  orbit.target.copy(vector(shot.aim));
  camera.position.copy(vector(shot.pos));
  if(current===6){
    if(camera.aspect<1.0) camera.position.set(13.5,94,64);
    else if(camera.aspect<1.62) camera.position.sub(orbit.target).multiplyScalar(Math.min(1.42,1.62/camera.aspect)).add(orbit.target);
  }
  camera.fov=(shot.fov??46)+(small.matches?12:0);
  camera.updateProjectionMatrix();
  orbit.update();
  $('desc').textContent=shot.desc;
  $('num').textContent=String(current+1).padStart(2,'0');
  const wide=current===6;
  mist.density=wide?.0020:.010;
  const r=wide?70:19;
  sun.target.position.copy(orbit.target);
  sun.position.copy(orbit.target).add(new T.Vector3(-24,49,14));
  Object.assign(sun.shadow.camera,{left:-r,right:r,top:r,bottom:-r,near:.4,far:140});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.normalBias=wide?.039:.012;
  nav.querySelectorAll('button').forEach((b,i)=>{b.setAttribute('aria-pressed',String(i===current));if(i===current)b.scrollIntoView({block:'nearest',inline:'nearest'});});
  dirty=true;
}
shots.forEach((s,i)=>{
  const b=document.createElement('button');
  b.textContent=s.name;
  b.onclick=()=>select(i);
  nav.appendChild(b);
});
function updatePlay(){ $('play').textContent=playing?'暂停':'播放'; }
function toggle(){playing=!playing;updatePlay();dirty=true}
$('play').onclick=toggle;
$('speed').onclick=()=>{speed=speed===1?3:speed===3?10:1;$('speed').textContent=speed+'×';playing=true;updatePlay();};
$('clean').onclick=()=>document.body.classList.toggle('clean');
$('resume').onclick=()=>document.body.classList.remove('clean');
$('reset').onclick=()=>select(current);
window.addEventListener('keydown',e=>{
  if(e.key==='Escape')document.body.classList.remove('clean');
  else if(e.key==='ArrowLeft')select(current-1);
  else if(e.key==='ArrowRight')select(current+1);
  else if(e.code==='Space' && !(e.target instanceof HTMLButtonElement)){e.preventDefault();toggle();}
  else if(/^[1-7]$/.test(e.key))select(Number(e.key)-1);
  else if(e.key.toLowerCase()==='h')document.body.classList.toggle('clean');
});
orbit.addEventListener('change',()=>{dirty=true;});
window.addEventListener('resize',resize);
resize();select(0);updatePlay();
let last=performance.now(),timer=0;
function frame(now:number){
  requestAnimationFrame(frame);
  const dt=Math.max(0,Math.min(.15,(now-last)/1000));last=now;
  if(document.hidden)return;
  if(playing){
    let delta=dt*speed;
    while(delta>1e-6){const d=Math.min(.1,delta);live.step(d);delta-=d;}
    live.sync();dirty=true;
  }
  orbit.update();
  if(!dirty)return;
  dirty=false;
  ceiling.visible=camera.position.y<4.18 && camera.position.z<-30 && camera.position.z>-80 && camera.position.x>0 && camera.position.x<27;
  if(timer<=now){
    timer=now+240;
    $('clock').textContent=live.clockStr(live.simT);
    $('inv').textContent=live.inventory.toLocaleString('zh-CN')+' / '+SLOT_COUNT.toLocaleString('zh-CN');
    $('out').textContent=String(live.stats.out);
    $('in').textContent=String(live.stats.put);
  }
  render.render(scene,camera);
  $('loading').hidden=true;
}
requestAnimationFrame(frame);
