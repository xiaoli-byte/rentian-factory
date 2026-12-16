import * as THREE from 'three';
import type { Layout, Mats } from '../../无人仓储系统/web/src/twin/scene';

// Dimensions in building 26's local plan (metres), north is increasing Y.
// The five openings in FIRE26 are for visual review only. Never change the
// underlying fire compartment, egress or collision model used by layoutJson.
type Span = [number, number];
type Run = {name:string; bounds:Span; windows:Span[]; fire:boolean};
const runs:Run[]=[
  {name:'模仓侧',bounds:[24.76,32.30],windows:[[25.66,28.06],[28.66,31.06]],fire:false},
  {name:'中央供料间',bounds:[13.46,24.76],windows:[[14.50,16.90],[18.56,20.96],[21.26,23.66]],fire:true},
  {name:'原材料仓',bounds:[7.10,13.46],windows:[[8.90,10.40],[11.52,13.02]],fire:true},
];
const near=(a:number,b:number)=>Math.abs(a-b)<.002;
const cube=new THREE.BoxGeometry(1,1,1);
const pane=new THREE.PlaneGeometry(1,1).rotateY(Math.PI/2);
type Material=THREE.MeshStandardMaterial;
type Row={geo:THREE.BufferGeometry; m:Material; poses:THREE.Matrix4[]};
class MemberBatch {
  rows=new Map<Material,Row>();
  put(m:Material,x:number,z:number,y:number,dx:number,dz:number,dy:number,geo:THREE.BufferGeometry=cube){
    if(!this.rows.has(m))this.rows.set(m,{geo,m,poses:[]});
    this.rows.get(m)!.poses.push(new THREE.Matrix4().makeScale(dx,dy,dz).setPosition(x,y,-z));
  }
  mount(parent:THREE.Group){
    for(const {m,geo,poses} of this.rows.values()){
      const mesh=new THREE.InstancedMesh(geo,m,poses.length);
      mesh.name=m.name||'墙面';
      poses.forEach((p,i)=>mesh.setMatrixAt(i,p));
      mesh.castShadow=mesh.receiveShadow=geo!==pane;
      parent.add(mesh);
    }
  }
}

export function observationStudy(layout:Layout,mats:Mats){
  const {ox,oy}=layout.B26;
  const root=new THREE.Group();root.name='26栋1F_东侧观察窗方案';
  const rail=new THREE.MeshStandardMaterial({name:'观察窗铝合金压条',color:0x89969c,roughness:.34,metalness:.53});
  const seal=new THREE.MeshStandardMaterial({name:'观察窗密封条',color:0x222c2e,roughness:.72});
  const cap=new THREE.MeshStandardMaterial({name:'观察窗下框',color:0xc1c9c9,roughness:.36,metalness:.46});
  const glass=new THREE.MeshStandardMaterial({name:'观察窗玻璃',color:0x86b2c2,transparent:true,opacity:.23,depthWrite:false,
    metalness:.12,roughness:.13,side:THREE.DoubleSide,envMapIntensity:1.2});
  glass.forceSinglePass=true;
  const options=runs.map(run=>{
    const [start,end]=run.bounds;
    const matches=(r:{rect:number[]})=>near(r.rect[0],ox+20.36)&&near(r.rect[1],oy+start)&&near(r.rect[3],oy+end);
    const wall=run.fire?layout.FIRE26?.walls.find(w=>w.side==='W'&&matches(w)):layout.PART26?.find(matches);
    if(!wall || wall.z0 || ('win' in wall && wall.win.some(([a,b])=>a<oy+end&&b>oy+start)))
      throw Error('复核观察窗所在墙段 '+run.name);
    const [x0,,x1]=wall.rect,depth=x1-x0,cx=(x0+x1)/2,H='top' in wall?wall.top:wall.h;
    const finish=run.fire?mats.fireW:mats.part;
    const base=new THREE.Group(), proposal=new THREE.Group();
    base.name=run.name+'_原墙';proposal.name=run.name+'_拟增观察窗';
    const solid=new MemberBatch(),b=new MemberBatch();
    const masonry=(batch:MemberBatch,a:number,d:number,z0:number,z1:number)=>
      batch.put(finish,cx,oy+(a+d)/2,(z0+z1)/2,depth,d-a,z1-z0);
    masonry(solid,start,end,0,H);
    let cursor=start;
    for(const [a,d] of run.windows){
      if(a<=cursor||d>=end||d<=a)throw Error('观察窗超出墙段 '+run.name);
      masonry(b,cursor,a,0,H);masonry(b,a,d,0,1);masonry(b,a,d,2.2,H);
      const y=oy+(a+d)/2,w=d-a;
      // Both faces have a continuous reveal, return lip and rubber seal.
      // A single transparent sheet avoids stacking translucent box faces.
      for(const sign of [-1,1]){
        b.put(rail,cx,y+sign*(w/2-.026),1.60,depth+.014,.052,1.2);
        b.put(rail,cx,y,1.6+sign*.577,depth+.014,w-.104,.046);
        b.put(seal,cx,y,1.6+sign*.548,.058,w-.104,.012);
        b.put(seal,cx,y+sign*(w/2-.058),1.60,.058,.012,1.093);
        b.put(cap,cx+sign*(depth*.5+.009),y,1.026,.006,w-.022,.033);
      }
      b.put(rail,cx,y,1.6,.068,.048,1.106);
      b.put(cap,cx,y,.990,depth+.044,w+.05,.020);
      b.put(glass,cx,y,1.60,1,w-.106,1.096,pane);
      cursor=d;
    }
    masonry(b,cursor,end,0,H);solid.mount(base);b.mount(proposal);
    root.add(base,proposal);
    return {wall,base,proposal,run};
  });
  // Omit only these three spans from the static render batch. All other
  // components (including the two old windows north of the exit) stay intact.
  const keep=(wall:unknown)=>options.every(r=>r.wall!==wall);
  const staticLayout={...layout,PART26:layout.PART26?.filter(keep),
    FIRE26:layout.FIRE26?{...layout.FIRE26,walls:layout.FIRE26.walls.filter(keep)}:undefined};
  function choose(mode:number){
    for(const {run,proposal,base} of options){
      proposal.visible=mode===7||(mode===2&&!run.fire);
      base.visible=!proposal.visible;
    }
    root.userData.added=mode;
  }
  choose(7);
  return {root,staticLayout,choose};
}

export function compareWall(stage:HTMLElement,study:ReturnType<typeof observationStudy>,tr:(a:string,b:string)=>string,dirty:()=>void){
  const hud=document.createElement('section');
  hud.id='compare61';hud.hidden=true;
  const row=document.createElement('div');
  const caption=document.createElement('span');
  hud.append(row,caption);
  const buttons=new Map<number,HTMLButtonElement>();
  function select(n:number){
    study.choose(n);dirty();
    for(const [num,b] of buttons)b.setAttribute('aria-pressed',String(num===n));
    caption.textContent=n===7?tr('其中 5 樘涉及防火墙，待消防设计复核','5 openings in fire walls require design review'):
      n===2?tr('仅模仓侧新增 2 樘，防火墙保持原状','2 new windows on the mould side only'):
      tr('保留原有观察窗，不新增开口','Existing windows only');
  }
  for(const [n,zh,en] of [[0,'原墙','Original'],[2,'仅隔墙 · 2 樘','Partition · 2'],[7,'全段 · 7 樘','Full run · 7']] as const){
    const btn=document.createElement('button');btn.type='button';btn.dataset.panes=String(n);
    btn.textContent=tr(zh,en);btn.onclick=()=>select(n);
    buttons.set(n,btn);row.append(btn);
  }
  const css=document.createElement('style');
  css.textContent=`
    #compare61{position:absolute;top:14px;left:50%;transform:translateX(-50%);z-index:19;pointer-events:auto;padding:5px 6px 7px;
      color:#fff;background:rgba(12,32,41,.92);border:1px solid #ffffff47;border-radius:13px;box-shadow:0 3px 18px #00101825;
      font:500 13px system-ui,sans-serif;white-space:nowrap;text-align:center}
    #compare61[hidden]{display:none}
    body:not(.doc) #compare61{left:16px;transform:none}
    .doc #compare61{top:76px}
    @media(max-width:1100px){body:not(.doc) #compare61{top:55px}}
    #compare61>div{display:flex;gap:3px}
    #compare61 button{font:inherit;color:inherit;padding:7px 13px;cursor:pointer;background:none;border-radius:8px;border:0;flex:auto}
    #compare61 button[aria-pressed=true]{background:#f4f7f1;color:#17333c;font-weight:650}
    #compare61 span{font-size:12px;color:#ffd7ac;display:block;margin-top:5px}
    @media(max-width:700px){#compare61{font-size:12px;top:44px}#compare61 button{padding:6px 9px}#compare61 span{font-size:11px}}
    @media(max-width:700px) and (orientation:portrait){.doc #compare61{top:110px}}
    @media(max-height:560px){.doc #compare61{top:48px}#compare61{padding:3px 5px}#compare61 button{padding:4px 8px}}
  `;
  document.head.append(css);stage.append(hud);select(7);
  for(const name of ['pointerdown','wheel','dblclick'])hud.addEventListener(name,e=>e.stopPropagation());
  return (active:boolean)=>{hud.hidden=!active;};
}
