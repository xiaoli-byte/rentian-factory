import type {Camera,PerspectiveCamera,Vector3} from 'three';
import {installMonitor} from './monitor';
import {localTour,siteView} from './player';
import styles from './styles';
import {setTip} from '../bilingual';

type View={mode:string;bld:string;floor:string;demo:boolean;lang:string};
type Host={
  stage:HTMLElement; canvas:HTMLCanvasElement; cam:PerspectiveCamera;
  show:{labels:boolean;dims:boolean}; state():View; resize():void;
  data:{axes:{x:number[];y:number[]};baxes?:Record<string,{x:number[];y:number[]}>;
    buildings:Record<string,{origin:[number,number]}>;blevels?:Record<string,Record<string,number>>;
    levels:Record<string,number>};
  upTexts:Array<{visible:boolean;userData:{en:boolean}}>;
  pv:{cx:number;cy:number;k:number};
  setDemo(on:boolean):Promise<void>; select(building:string,floor:string,mode:string):Promise<void>;
  flyTo(eye:Vector3,target:Vector3):void;
};

// Use the existing tour renderer and the camera it rendered with this frame.
// Live video and installation records are never part of the static tour.
export function mountPreview(h:Host){
  if(!(localTour||siteView)||window.top!==window.self||document.getElementById('cam-panel'))return;
  const {stage,canvas,cam,show,pv,data}=h;
  const css=document.createElement('style');
  css.textContent=styles+`
    .cam-on :is(#cinema,#doc-back,#expert5,#details6,#links5,#tools5){display:none!important}
    #cinema #tour-live{display:inline-flex;align-items:center;justify-content:center;gap:7px;
      white-space:nowrap;cursor:pointer;color:#fff;background:#106247ed;border-color:#c1f8dc57}
    #cinema #tour-live:hover,#cinema #tour-live:focus-visible{background:#0d805b}
    #cinema #tour-live:focus-visible{outline:2px solid #8fdbbc;outline-offset:2px}
    #goLive{font-size:13px;flex:none}
    @media (max-width:1080px){#cinema .doc-head #doc-level{display:none}}
    @media (max-width:900px){#cinema .doc-head{display:none}#cinema .doc-tools{flex-wrap:wrap;justify-content:center;max-width:96vw}}
    @media (max-width:700px){#goLive{padding:6px;font-size:12px}#goLive svg{display:none}}
  `;
  document.head.append(css);
  const button=(id:string)=>document.getElementById(id) as HTMLButtonElement|null;
  let prior:View&{doc:boolean;labels:boolean;dims:boolean;fov:number};
  let current:Camera=cam;
  const height=(site:string)=>{
    const b=site.slice(0,2),lv=site.slice(3);
    return site==='yard'?0:data.blevels?.[b]?.[lv]??data.levels[lv];
  };
  const monitor=installMonitor({
    stage,canvas,vector:cam.position.clone(),
    enter(){
      const doc=document.body.classList.contains('doc');
      const before=h.state();
      if(doc)button('doc-interface')?.click();
      prior={...before,doc,labels:show.labels,dims:show.dims,fov:cam.fov};
      if(before.demo)void h.setDemo(false);
      if(document.pointerLockElement)document.exitPointerLock();
      show.dims=false;show.labels=false;cam.fov=46;
      h.resize();
    },
    async leave(){
      show.dims=prior.dims;show.labels=prior.labels;cam.fov=prior.fov;
      h.resize();
      if(prior.doc&&button('doc-back')){
        button('doc-back')!.click();
      }else{
        await h.select(prior.bld,prior.floor,prior.mode);
        if(prior.demo)await h.setDemo(true);
      }
    },
    names(on){
      const {mode,lang}=h.state();
      show.labels=on;
      for(const t of h.upTexts)t.visible=on&&mode!=='plan'&&t.userData.en===(lang==='en');
    },
    height,
    axes(site){
      const b=site.slice(0,2),[ox,oy]=data.buildings[b].origin;
      const {x,y}=data.baxes?.[b]??data.axes;
      return {x:x.map(t=>ox+t),y:y.map(t=>oy+t)};
    },
    async change(site,plan){
      const yard=site==='yard';
      h.resize();
      await h.select(yard?'both':site.slice(0,2),yard?(plan?'1F':'all'):site.slice(3),plan?'plan':'bird');
      this.fit();
    },
    ground(x,y,site){
      const bounds=canvas.getBoundingClientRect();
      const u=2*(x-bounds.left)/bounds.width-1,v=1-2*(y-bounds.top)/bounds.height;
      const start=cam.position.clone().set(u,v,-1).unproject(current);
      const ray=cam.position.clone().set(u,v,1).unproject(current).sub(start);
      const t=(height(site)-start.y)/ray.y;
      if(!Number.isFinite(t)||t<0||t>1)return null;
      const hit=start.addScaledVector(ray,t);
      return {x:+hit.x.toFixed(2),y:+(-hit.z).toFixed(2)};
    },
    fit(){
      const {bld,floor,mode}=h.state(),yard=bld==='both';
      if(mode==='plan'){
        const {width:w,height:v}=canvas.getBoundingClientRect();
        pv.cx=yard?-4:13.5;pv.cy=yard?24:bld==='26'?-5:54.5;
        pv.k=yard?Math.min(w/90,v/124)*.90:Math.min(w/39,v/60)*.93;
        return;
      }
      const z=yard?0:height(bld+'-'+floor);
      const target=cam.position.clone().set(yard?3:13,z+1,yard?-25:bld==='26'?5:-55);
      const delta=yard?cam.position.clone().set(-84,91,82):cam.position.clone().set(-40,54,37);
      delta.multiplyScalar(Math.max(1,1.24/Math.max(.42,cam.aspect)));
      h.flyTo(target.clone().add(delta),target);
    }
  });
  const toolbar=document.querySelector('#cinema .doc-tools');
  if(toolbar){
    const live=document.createElement('button');
    live.id='tour-live';live.type='button';
    live.innerHTML=button('goLive')!.innerHTML;
    setTip(live,'查看 40 路实时画面及安装位置','40 live cameras and where they are mounted');
    live.onclick=()=>button('goLive')!.click();
    toolbar.prepend(live);
  }
  if(/^#(?:live|review|D(?:0[1-9]|[1-3]\d|40))$/i.test(location.hash))void monitor.open();
  return {project(c:Camera,w:number,v:number){current=c;monitor.project(c,w,v)}};
}
