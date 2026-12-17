// This adapter runs in the scope of campus.ts. All geometry and navigation
// still use the original model, including building-specific floor heights.
import {installMonitor} from './monitor/monitor';
let priorView: {mode:Mode; floor:typeof floor; bld:typeof bld; dims:boolean; labels:boolean; demo:boolean; lang:typeof LANG};
const monitor=installMonitor({
  stage, canvas:renderer.domElement, vector:cam.position.clone(),
  enter(){
    priorView={mode,floor,bld,dims:show.dims,labels:show.labels,demo,lang:LANG};
    if(demo) void setDemo(false);
    if(LANG!=='zh')setLang('zh');
    show.dims=false; show.labels=false;
    if(document.pointerLockElement)document.exitPointerLock();
  },
  async leave(){
    show.dims=priorView.dims; show.labels=priorView.labels;
    if(LANG!==priorView.lang)setLang(priorView.lang);
    floor=priorView.floor; bld=priorView.bld;
    await setMode(priorView.mode);
    if(priorView.demo)await setDemo(true);
  },
  axes(site:string){
    const b=site.slice(0,2) as Bld;
    const {x,y}=D.baxes?.[b]??D.axes,[ox,oy]=ORG(b);
    return {x:x.map(t=>ox+t),y:y.map(t=>oy+t)};
  },
  names(on:boolean){
    show.labels=on;
    for(const t of upTexts)t.visible=on&&mode!=='plan'&&t.userData.en===(LANG==='en');
  },
  async change(site:string, plan:boolean){
    const outside=site==='yard';
    bld=outside?'both':site.slice(0,2) as Bld;
    floor=outside?(plan?'1F':'all'):site.slice(3) as Lv;
    tween=null; resize();
    await setMode(plan?'plan':'bird');
    this.fit();
  },
  height(site:string){
    return site==='yard'?0:LVB(site.slice(3) as Lv,site.slice(0,2) as Bld);
  },
  ground(x:number,y:number,site:string){
    const bounds=renderer.domElement.getBoundingClientRect();
    const ndc=new THREE.Vector2(2*(x-bounds.left)/bounds.width-1,1-2*(y-bounds.top)/bounds.height);
    const ray=new THREE.Raycaster();
    ray.setFromCamera(ndc,mode==='plan'?ocam:cam);
    const v=ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0,1,0),-this.height(site)),new THREE.Vector3());
    return v?{x:+v.x.toFixed(2),y:+(-v.z).toFixed(2)}:null;
  },
  fit(){
    if(mode==='plan'){
      fitPlan();
      if(bld==='both'){
        // Keep the two west-facing yard camera positions inside the plan.
        pv.cx=-4;pv.cy=24;pv.k=Math.min(W/90,H/124)*.90;
      }else{
        pv.cx=13.5;pv.cy=bld==='26'?-5:54.5;
        pv.k=Math.min(W/39,H/60)*.93;
      }
      updateOcam();
      return;
    }
    const yard=bld==='both';
    const h=yard?0:LVB(curLv(),bld as Bld);
    const target=new THREE.Vector3(yard?3:13,h+1,yard?-25:bld==='26'?5:-55);
    const delta=yard?new THREE.Vector3(-84,91,82):new THREE.Vector3(-40,54,37);
    delta.multiplyScalar(Math.max(1,1.24/Math.max(.42,cam.aspect)));
    tween=null;
    flyTo(target.clone().add(delta),target);
  },
});
