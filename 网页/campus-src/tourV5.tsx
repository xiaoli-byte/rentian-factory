import * as T from 'three';
import {ui5} from './tourShellV5';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const add=(p:any,c:any,x=0,y=0,z=0)=>{p.add(c);c.position.set(x,y,z);return c;};
const label=(o:any)=>o.userData.name||o.name||'';
// Bake only the small set of visible surface finishes. Draw repeated machines with shared buffers.
// The original named parts and full-resolution materials remain available in the inspector.
function pack(root:any,match:RegExp,grid=0,raw=false){
 const result=new T.Group(),bins:any={};root.updateMatrixWorld(true);
 const a=V(),n=V(),on=new T.Matrix3();
 for(const part of root.children){
   if(!match.test(label(part)))continue;
   part.traverse((ob:any)=>{
    if(!ob.isMesh)return;
    const m=ob.material,c=m.color,geo=ob.geometry,vs=geo.attributes.position,ns=geo.attributes.normal;
    const glass=m.transmission>.3||m.transparent&&m.opacity<.86;
    const type=glass?'lens':m.metalness>.59?'metal':m.emissiveIntensity>0&&m.emissive?.getHex()?'lit':'enamel';
    const b=bins[type]??={xyz:[],rgb:[],normal:[],tri:[]};
    const idx=new Int32Array(vs.count),lut=new Map<number,number>();on.getNormalMatrix(ob.matrixWorld);
    for(let i=0;i<vs.count;i++){
     a.fromBufferAttribute(vs,i);if(!raw)a.applyMatrix4(ob.matrixWorld);
     if(grid){
        const q=Math.round(a.x/grid)*1000000+Math.round(a.y/grid)*1000+Math.round(a.z/grid);
        if(lut.has(q)){idx[i]=lut.get(q)!;continue}
        lut.set(q,b.xyz.length/3);
     }
     idx[i]=b.xyz.length/3;b.xyz.push(a.x,a.y,a.z);
     if(ns)n.fromBufferAttribute(ns,i);else n.set(0,1,0);
     if(!raw)n.applyNormalMatrix(on);
     b.normal.push(n.x,n.y,n.z);
     b.rgb.push(c.r,c.g,c.b);
    }
    const ii=geo.index?.array||null;for(let i=0;i<(ii?ii.length:vs.count);i+=3){
      const x=idx[ii?ii[i]:i],y=idx[ii?ii[i+1]:i+1],z=idx[ii?ii[i+2]:i+2];
      if(x!==y&&y!==z&&x!==z)b.tri.push(x,y,z);
    }
   })
 }
 for(const [k,b] of Object.entries(bins) as any){
    if(!b.tri.length)continue;
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(b.xyz,3));
    geo.setAttribute('color',new T.Float32BufferAttribute(b.rgb,3));
    geo.setAttribute('normal',new T.Float32BufferAttribute(b.normal,3));geo.setIndex(b.tri);
    geo.computeBoundingSphere();
    const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:k==='lens'?.16:k==='metal'?.33:.427,metalness:k==='metal'?.69:.135,
       envMapIntensity:1.05,transparent:k==='lens',opacity:k==='lens'?.69:1,depthWrite:k!=='lens'});
    const mesh=new T.Mesh(geo,mat);mesh.castShadow=k!=='lens'&&!grid;mesh.receiveShadow=true;result.add(mesh);
 }
 return result;
}
function lod(proto:any,key:string){
 const g=new T.LOD();g.addLevel(proto[0].clone(),0);g.addLevel(proto[1].clone(),key==='agv'?6:13,.1);g.name='V5 · '+key;g.userData.v5=key;return g;
}
function simple(p:any,x:number,y:number,z:number,w:number,h:number,d:number,c:number){
 const mesh=new T.Mesh(new T.BoxGeometry(w,h,d),new T.MeshStandardMaterial({color:c,roughness:.42,metalness:.14}));
 mesh.receiveShadow=true;return add(p,mesh,x,y,z);
}
export function makeTour(api:any){
 const {scene,cam,orbit,stage,cells,f1,cranes,oh,fetchGlb,loader,tr}=api;
 const tasks=new Map<string,Promise<any>>(),callbacks:Function[]=[];
 const once=(k:string,fn:Function)=>{if(!tasks.has(k))tasks.set(k,Promise.resolve().then(()=>fn()));return tasks.get(k)!;};
 const json=async(k:string)=>JSON.parse(new TextDecoder().decode(await fetchGlb('v5-'+k)));
 const read=async(k:string)=>(await loader.parseAsync(await fetchGlb('v5-'+k),'')).scene;
 const model=(k:string)=>once('model:'+k,async()=>{
    const root=await read(k),filter=k==='press'?/^(?!取件)/:/.*/;
    return [pack(root,filter),pack(root,filter,k==='agv'?.016:.048)];
 });
 const hooks:any[]=[];
 function fitCell(c:any,proto:any,key:string){
   const g=c.g,face=Math.sign(g.ly-g.yc)||1;
   const x=g.wx+g.d*g.L*.5, z=-g.yc;
   const o=add(f1,lod(proto,key),x,0,z);o.name='V5 · '+g.id+'  '+g.kind;
   o.scale.set(-g.d*g.L/(key==='dual'?7.8:5.65),g.H/(key==='dual'?2.4:2.1),-face*g.W/(key==='dual'?3:1.48));
   // Preserve the transverse takeout arm and the belt motion from the live plant simulation.
   c.platen.visible=false;
   const base=add(f1,new T.Group(),g.xr,g.H+.04,-(g.yc+g.ly)/2);
   const len=Math.abs(g.yc-g.ly)+.53;
   for(const y of [.024,.23])simple(base,0,y,0,.216,.022,len,0xb9c3c8);
   for(const dx of [-.095,.095])simple(base,dx,.18,0,.025,.035,len,0x57738b);
   for(const end of [-1,1])simple(base,0,.135,end*(len/2-.082),.235,.276,.167,0x235e9c);
   for(let q=-.086;q<.1;q+=.085)simple(c.arm,q,.227,0,.016,.035,.37,0xbcc9ce);
   for(let q of [-1,1])simple(c.vert,q*.088,-.547,0,.028,.938,.034,0xb1b9c3);
 }
 async function fitCranes(){
   const gl=await read('crane');
   const beam=pack(gl,/^(01|02|06)/,0,true),trol=pack(gl,/^(03|05|07)/,0,true),sling=pack(gl,/^04/,0,true);
   for(const D of cranes){
     if(D.c.gantry)continue;
     const {bridge,trolley,hook}=D;
     const [lo,hi]=D.c.rails;
     for(const ob of bridge.children)if(ob!==trolley)ob.visible=false;
     for(const ob of trolley.children)ob.visible=false;
     const m=add(bridge,beam.clone(),(lo+hi)/2,0,0);m.scale.x=(hi-lo)/7.8;m.userData.v5='crane';
     const l=add(trolley,trol.clone());l.userData.v5='crane';
     const line=add(trolley,sling.clone());line.userData.v5='crane';
     // The forged end stays at full size. Only links above the block change length.
     const links=line.children.map((part:any)=>{
       part.geometry=part.geometry.clone();part.frustumCulled=false;
       const pos=part.geometry.attributes.position;
       return {pos,initial:pos.array.slice()};
     });let prev=-1;
     callbacks.push(()=>{
       if(prev===D.h)return;prev=D.h;
       for(const {pos,initial} of links){
         const shift=D.h-2.58;
         for(let j=1;j<initial.length;j+=3)pos.array[j]=initial[j]+shift*T.MathUtils.clamp((3.669-initial[j])/.86,0,1);
         pos.needsUpdate=true;
       }
     });
   }
 }
 const firstFloor=()=>once('first',async()=>{
    const p=await model('press');for(const c of cells)if(!/立式|双色/.test(c.g.kind))fitCell(c,p,'press');
    await fitCranes();
    const dual=cells.filter((c:any)=>/双色/.test(c.g.kind));
    for(const c of dual)fitCell(c,await model('dual'),'dual');
    api.markShadow();
 });
 const oht=()=>once('skyrail',async()=>{
   const gl=await read('oht');
   return [pack(gl,/^(小车|驱动|车体|项目配置|滑触)/,0,true),pack(gl,/^夹具/,0,true),pack(gl,/^(V4|料箱)/,0,true)];
 });
 const attach=(k:string,g:any)=>once(k,async()=>{
   const layer=await read(k);layer.name='V5 · '+k+' 精细工装';
   layer.traverse((ob:any)=>{if(ob.isMesh){ob.receiveShadow=true;ob.castShadow=false;}});
   g.add(layer);
   const C=oh.carts[k];if(!C?.mesh)return;
   const [car,grip,tote]=await oht();
   for(const item of C.mesh.children)if(item!==C.grip&&!C.cables.includes(item))item.visible=false;
   C.grip.children[0].visible=false;
   const body=add(C.mesh,car.clone(),0,2.85-.696,0);body.userData.v5='oht';
   const jaw=add(C.grip,grip.clone(),0,-.277,0);jaw.userData.v5='oht';
   const box=add(C.grip,tote.clone(),0,-.296,0);box.userData.v5='oht';
   callbacks.push(()=>{
     C.tote.visible=false;box.visible=C.carry||!api.getDemo();
   });
   oh.sync();api.markShadow();
 });

 const legacy=add(scene,new T.Group());legacy.name='V5 · 海康潜伏车早期方案';legacy.visible=false;
 async function initial(){
   return once('initial',async()=>{
     const ground=await read('initial');
     // Reuse the single shared architectural envelope. This layer supplies the old internal equipment only.
     for(const child of ground.children)if(label(child).includes('主体'))child.visible=false;
     legacy.add(ground);
     const car=await model('agv'),press=await model('press');
     const records=await json('old');
     for(const a of records){
       const m=a.mat,x=m[0][3],z=-m[1][3];if(-z<29.95||-z>79)continue;
       const isCar=a.id==='agv',o=lod(isCar?car:press,a.id);
       if(isCar){
         add(legacy,o,x,m[2][3]+.003,z);o.rotation.y=Math.atan2(m[1][0],m[0][0]);
         const w=simple(legacy,x,.036,z,.86,.001,.56,0x303535);
         w.material.transparent=true;w.material.opacity=.26;w.rotation.y=o.rotation.y;
       }else{
         add(legacy,o,x-2.795*m[0][0],m[2][3],z);
         o.scale.set(m[0][0],m[2][2],m[1][1]);
       }
     }
     for(let i=0;i<3;i++){
       const z=-30.90-.9*i;
       const cg=add(legacy,new T.Group(),7.78,.035,z);
       simple(cg,0,.279,0,.375,.558,.48,0x536170);
       simple(cg,.192,.412,0,.018,.17,.45,0x20292f);
       simple(cg,.205,.442,0,.013,.031,.148,0x78ead6);
       for(let k=0;k<6;k++)simple(cg,.206,.276-k*.022,0,.012,.012,.302,0x171f27);
       for(let side of [-1,1])simple(cg,.217,.103,side*.137,.057,.068,.12,0xad8950);


     }
     api.markShadow();
   })
 }
 let requested='',last='',block=false;
 const ui=ui5(api,(v:boolean)=>{block=v});
 const primary=cells.find((c:any)=>c.g.kind.includes('双色')).g;
 const cx=primary.wx+primary.d*primary.L/2,cz=-primary.yc;
 const extra:any[]=[
  ['dual','双色注塑','Two-shot','26','1F',[11.31,2.82,cz+2.84],[cx-.10,1.52,cz-.07]],
  ['bridge','换模行车','Cranes','26','1F',[14.65,2.15,5.9],[14,2.88,3.06]],
  ['agv','海康车队','AGV study','28','1F',[10.09,1.14,-32.85],[7.85,-.23,-31.41]],
  ['thread','绣花针组','Embroidery','26','2F',[21.25,7.01,18.03],[20.08,6.73,15.28]],
  ['oht','宇钧空轨','Overhead','26','3F',[5.26,11.41,7.46],[7.08,12.52,5.35]],
  ['rail26','绣花空轨','Optional rail','26','2F',[4.38,7.14,3.07],[6.24,8.17,5.19]],
  ['rail28','包装空轨','OHT line','28','2F',[10.67,7.1,-54.4],[12.59,8.08,-52.31]],
  ['trial','试产压装','Pilot line','28','3F',[13.76,11.045,-52.29],[12.14,10.775,-54.8]],
  ['belt','封切包装','Sealing','26','3F',[20.28,11.31,17.53],[20.99,11.16,14.62]],
  ['dock','入库工作站','Receiving','28','1F',[9.4,1.65,-72.3],[11.21,1.49,-69.92]],
  ['racks','仓储巷道','Aisle','28','1F',[16.2,1.55,-38.4],[16.23,1.59,-41.4]],
  ['test','测试间','Test room','28','3F',[4.13,10.955,-59.24],[2.75,10.805,-61.9]],
  ['line','装配线','Line','26','3F',[8.1,11.33,6.7],[6.69,11.2,9.34]],
  ['south','28 栋入口','Entrance','28','all',[-23,4.4,-29],[1.6,6.8,-36]],
 ];
 function extend(shots:any[]){
   const wh=shots.find(s=>s.id==='warehouse');
   wh.eye.set(9,2.03,-35.3);wh.aim.set(14,1.6,-36.75);
   const front=shots.find(s=>s.id==='gate');front.eye.set(-26,5.7,42);
   const site=shots.find(s=>s.id==='site');site.eye.set(-94,52,45);
   for(const [id,zh,en,b,floor,a,v] of extra)shots.push({id,zh,en,b,floor,eye:V(...a),aim:V(...v)});
 }
 const ids=['agv','press','dual','oht','crane'];
 let start:any=null;
 stage.addEventListener('pointerdown',(e:any)=>{start=e.target.tagName==='CANVAS'?[e.clientX,e.clientY]:null},true);
 stage.addEventListener('pointerup',(e:any)=>{
    if(!start||block||e.button!==0||!document.body.classList.contains('doc')||Math.hypot(e.clientX-start[0],e.clientY-start[1])>4)return;
    start=null;
    const rect=stage.getBoundingClientRect(),ray=new T.Raycaster();
    ray.setFromCamera(new T.Vector2(2*(e.clientX-rect.x)/rect.width-1,1-2*(e.clientY-rect.y)/rect.height),cam);
    const picks:any[]=[];
    scene.traverseVisible((x:any)=>{if(!x.isMesh)return;
       for(let p=x;p;p=p.parent)if(p.userData.v5){picks.push(x);break}
    });
    const hit=ray.intersectObjects(picks,false)[0];if(!hit||hit.distance>22)return;
    for(let node:any=hit.object;node;node=node.parent)if(ids.includes(node.userData.v5)){ui.inspect(node.userData.v5);break}
 });
 return {
  attach,firstFloor,extend,bind:ui.bind,blocked:()=>block,
  async ready(s:any){
    if(s.floor==='1F'){
      if(s.id==='agv'){
       await initial();if(requested===s.id){f1.visible=false;legacy.visible=true;}
      }else await firstFloor();
    }else if(s.floor!=='all'){
      const key=s.b+'-'+s.floor;
      await attach(key,await api.loadUp(s.b,s.floor));
      const C=oh.carts[key];
      if(C?.mesh&&(s.id==='oht'||s.id==='rail28'||s.id==='rail26')){
         const r=api.routes[key],p0=r.rails[0][0],p1=r.rails[0][1];
         C.mesh.position.set(r.pick[0],0,-r.pick[1]);C.mesh.rotation.y=Math.atan2(p1[1]-p0[1],p1[0]-p0[0]);
         C.grip.position.y=2.56;
         for(const cable of C.cables){cable.position.y=2.58;cable.scale.y=.04}
         C.mesh.updateWorldMatrix(true,true);
         const center=C.mesh.getWorldPosition(V());

         s.aim.copy(center).add(V(0,2.54,0));s.eye.copy(center).add(V(-1.4,1.74,1.45));
      }
    }
    api.markShadow();
  },
  start(s:any){
     requested=s.id;legacy.visible=false;ui.start(s);oh.sync();
  },
  show(s:any,replay:Function,scheme:string){last=s.id;ui.show(s,replay,scheme);},
  leave(){legacy.visible=false;if(last==='agv')f1.visible=true;ui.leave();oh.sync()},
  update(c:any){for(const cb of callbacks)cb();ui.update(c)},
 };
}
