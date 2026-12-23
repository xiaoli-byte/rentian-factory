import * as T from 'three';
import {fitoutRelease} from './fitout';
import {bi,isEn,tip} from './bilingual';
import {capsEn,translateReader} from './equipmentEn';
const glyphs:any={
 cubes:'M12 2 3 7v10l9 5 9-5V7L12 2ZM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5v5',
 stack:'M2 8 12 3l10 5-10 5L2 8ZM2 12l10 5 10-5M2 16l10 5 10-5',
 up:'M4 4h16v16H4zM8 16l4-8 4 8-4-2z',
 redo:'M4 4v6h6M4 10a8 8 0 1 1 .8 6',
 close:'M5 5l14 14M19 5 5 19',
 more:'M5 12h14M12 5v14',less:'M5 12h14',
 right:'M8 5l7 7-7 7',left:'M16 5l-7 7 7 7',
 pics:'M3 5h18v14H3zM3 17l5-5 4 3 4-5 5 6M8 9h.2',
 screen:'M9 4H4v5M15 4h5v5M4 15v5h5M15 20h5v-5',
 turn:'M12 4v6M7 8c-3 1-5 2-5 5 0 6 20 6 20 0 0-2-2-4-5-5M8 14l4 4-4 3',
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z'
};
const ic=(id:string)=>'<svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.65" viewBox="0 0 24 24" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="'+glyphs[id]+'"/></svg>';
// Shot title, matching comparison frame, optional full model, shortcuts.
const data:any={
 site:['稔田厂区全景','Site overview',0,'',['gate','south']],
 gate:['26 栋外立面','Building 26 façade',0,'',['site','south','press']],
 south:['28 栋入口','Building 28 entrance',0,'',['site','gate','warehouse']],
 press:['注塑车间','Injection moulding',6,'press',['dual','bridge']],
 dual:['A06　280T 双色注塑机','A06 · Two-shot press',2,'dual',['press','bridge']],
 bridge:['双梁换模行车','Overhead crane',15,'crane',['press','dual']],
 warehouse:['智能仓储','Automated warehouse',11,'',['dock','racks','agv']],
 dock:['入库工作站','Receiving station',12,'',['warehouse','racks']],
 racks:['货架与取箱设备','Storage aisle',11,'',['warehouse','agv']],
 agv:['海康潜伏式 AGV','Hikrobot AGVs',9,'agv',['warehouse','racks']],
 sewing:['车缝与绣花','Sewing',21,'',['thread','rail26']],
 thread:['多头绣花机','Embroidery',21,'',['sewing','rail26']],
 production:['组装车间','Assembly',19,'',['rail28','trial']],
 packing:['包装车间','Packaging',22,'',['belt','line','oht']],
 belt:['封切包装线','Sealing line',22,'',['packing','oht','line']],
 line:['装配生产线','Assembly line',18,'',['packing','belt','oht']],
 oht:['宇钧空轨天车','Yujun overhead shuttle',18,'oht',['packing','rail28','line']],
 rail26:['宇钧空轨天车 · 选配','Optional overhead shuttle',20,'oht',['sewing','thread','oht']],
 rail28:['宇钧空轨天车','Yujun overhead shuttle',19,'oht',['production','oht']],
 office:['会议区','Meeting suite',0,'',['trial','test']],
 test:['测试间','Test room',0,'',['office','trial']],
 trial:['试产压装工位','Pilot press station',23,'',['office','test']],
};
if(fitoutRelease){
 data.press[4]=fitoutRelease.floors['26-1F'].exposed?['soffit','dustWall','dual','bridge']:['dustWall','dual','bridge'];
 data.warehouse[4]=['inspection','batteryDoor','racks','agv'];
 data.sewing[4]=fitoutRelease.floors['26-2F'].proposal?.length?['sewingLight','demountable','thread']:['demountable','thread'];
 data.production[4]=['observation','returnAir','trial'];
 data.packing[4]=['assemblyWall','belt','line'];
 data.office[4]=['officeGlass','trial','test'];
 for(const key of ['oht','rail26','rail28']){
   data[key][0]='宇钧空轨天车 · 本期不实施';
   data[key][1]='Optional overhead shuttle · future stage';
 }
}
const parent:any={south:'gate',dual:'press',bridge:'press',dock:'warehouse',racks:'warehouse',agv:'warehouse',thread:'sewing',line:'packing',oht:'packing',belt:'packing',rail26:'sewing',rail28:'production',test:'office',trial:'office'};
const extract=(k:string)=>document.getElementById('v5-'+k)!.textContent!;
export function ui5(api:any,block:Function){
 const {scene,cam,stage,tr,orbit,fetchGlb}=api;

 let nav:any,shots:any,go:any,shot:any,lastCam:any,repeat:Function;
 const $=(s:string)=>document.querySelector(s) as HTMLElement;
 const style=document.createElement('style');style.textContent=css;document.head.append(style);
 const pane=document.createElement('dialog');
 pane.id='view5';document.body.append(pane);
 let opening=0,caps:string[]=[],current=1,lastActive:any;
 const loadText=async(k:string)=>new TextDecoder().decode(await fetchGlb('v5-'+k));
 const back=()=>{opening++;pane.close();pane.replaceChildren();block(false);lastActive?.focus?.({preventScroll:true});api.markShadow()};
 pane.addEventListener('cancel',e=>{e.preventDefault();back()});
 function modal(title:string){
   lastActive=document.activeElement;block(true);opening++;
   pane.innerHTML='<div class="bar5"><button id="return5">'+ic('left')+tr('返回厂区','Back to tour')+'</button><span>'+title+'</span><button '+tip('关闭','Close')+' id="x5">'+ic('close')+'</button></div><div id="inner5"><span class="wait5">'+tr('正在打开…','Opening…')+'</span></div>';
   $('#return5').onclick=back;$('#x5').onclick=back;pane.showModal();return opening;
 }
 async function inspect(id:string){
   if(pane.open)return;
   const v=modal(tr('设备三维图鉴','Equipment models'));
   try{
    let html=await loadText('reader');if(v!==opening)return;
    html=html.replace('__OPEN__',id).replace('Fe||"dual"','Fe||"'+id+'"').replace('new URLSearchParams(location.search).get("model")||location.hash.slice(1)','""');
    // 五个模型的 base64 约 28 MB，不拼进 srcdoc：它会整份留在 iframe 的属性里，自动化工具每查一次这个节点就要传一遍，
    // 传多了 Chrome 的标签页进程会崩。阅读器要用哪个模型，再从外层页面取解压好的 GLB。
    const decode='let e=pe("bin-"+i.id).textContent,t=atob(e),n=new Uint8Array(t.length);for(let y=0;y<n.length;y++)n[y]=t.charCodeAt(y);let s=typeof DecompressionStream=="function"?await new Response(new Blob([n]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer():xu(n).buffer;';
    if(!html.includes(decode))throw Error('v5-reader: model loader changed');
    // 复制成 iframe 自己的 ArrayBuffer，GLTFLoader 用 instanceof 判断，不认外层页面的。
    html=html.replace(decode,()=>'let s=new Uint8Array(await frameElement.readModel(i.id)).slice().buffer;')
      .replace(/<script type="application\/octet-stream" id="bin-\w+">__M_\w+__<\/script>\n?/g,'');
    const frame:any=document.createElement('iframe');frame.title=tr('三维设备','3D equipment');
    frame.readModel=(k:string)=>fetchGlb('v5-'+k);
    // 图鉴是素材包里的独立网页，只有中文。英文版在它解析时逐处换字，不改它的程序和模型部件名。
    if(isEn()){
      frame.translateReader=translateReader;
      html=html.replace('<html lang="zh-CN">','<html lang="en">').replace('<head>','<head><script>frameElement.translateReader(document)</script>');
    }
    frame.allowFullscreen=true;
    frame.srcdoc=html;frame.onload=()=>{if(v!==opening)return;
        frame.contentWindow?.addEventListener('keydown',e=>{if(e.key==='Escape'&&!frame.contentDocument?.querySelector('dialog[open]')){e.preventDefault();back()}});
    };$('#inner5').replaceChildren(frame);
   }catch(e){if(v===opening)$('#inner5').textContent=String(e)}
 }
 function slide(pos:number){
    current=(pos+22)%23+1;
    const img=$('#image5') as HTMLImageElement;
    img.src='data:image/jpeg;base64,'+extract('pic'+current);
    const zh=caps[current-1],en=capsEn[zh]??zh;img.alt=tr(zh,en);
    $('#title5').textContent=String(current).padStart(2,'0')+' / 23　'+tr(zh,en);
 }
 async function still(pos:number){
   const v=modal(tr('渲染对照 · 机位示意','Reference renders'));
   if(!caps.length)caps=JSON.parse(await loadText('caps'));if(opening!==v)return;
   $('#inner5').innerHTML='<div id="pics5"><img id="image5"><div><button '+tip('上一张','Previous')+' id="prev5">'+ic('left')+'</button><span id="title5"></span><button '+tip('下一张','Next')+' id="next5">'+ic('right')+'</button></div></div>';
   $('#prev5').onclick=()=>slide(current-1);$('#next5').onclick=()=>slide(current+1);
   $('#image5').onclick=()=>slide(current+1);slide(pos||1);
 }
 document.addEventListener('keydown',(e:KeyboardEvent)=>{
   if(!pane.open)return;e.stopImmediatePropagation();
   if(e.key==='Escape'){e.preventDefault();back()}
   if(!$('#pics5'))return;
   if(e.key==='ArrowLeft')slide(current-1);if(e.key==='ArrowRight')slide(current+1);
 },true);

 // Independent tour playback follows the route points. The simulation's pending orders are not mutated.
 let trip:any=null;
 function endTrip(){
    if(!trip)return;
    const {C,home,delta,yaw}=trip;C.mesh.position.copy(home);C.mesh.rotation.y=yaw;
    cam.position.sub(delta);orbit.target.sub(delta);trip=null;
    const b=$('[data-jump=trip]');if(b)b.innerHTML=ic('turn')+bi('跟车演示','Ride along');
 }
 function runTrip(){
   if(trip){endTrip();return}
   const k=shot.b+'-'+shot.floor,C=api.oh.carts[k],route=api.routes[k];
   if(!C?.mesh||!route)return;
   const path=route.stations[0].path.map(([x,y]:any)=>new T.Vector3(x,0,-y));
   path.push(...path.slice(0,-1).reverse());
   const timeline:any[]=[];let time=0,angle=C.mesh.rotation.y;
   for(let i=1;i<path.length;i++){
      const from=path[i-1],to=path[i],u=to.clone().sub(from),next=Math.atan2(-u.z,u.x);
      const da=Math.atan2(Math.sin(next-angle),Math.cos(next-angle));
      if(Math.abs(da)>.01){timeline.push({time,d:.54,a:angle,b:angle+da,from,to:from});time+=.54}
      const d=u.length()/1.35+.48;timeline.push({time,d,a:next,b:next,from,to});time+=d;angle=next;
   }
   stop();trip={C,yaw:C.mesh.rotation.y,home:C.mesh.position.clone(),delta:new T.Vector3(),timeline,t:0,stamp:performance.now()};
   $('[data-jump=trip]').innerHTML=bi('结束跟车','Stop');
 }
 function ride(){
    if(!trip)return;
    const now=performance.now();trip.t+=Math.min(.15,(now-trip.stamp)/1000);trip.stamp=now;
    const {C,timeline,t,home,delta}=trip;const rec=timeline.find((v:any)=>v.time+v.d>t);
    if(!rec){endTrip();return}
    const dt=(t-rec.time)/rec.d,u=dt*dt*(3-2*dt);
    C.mesh.position.lerpVectors(rec.from,rec.to,u);C.mesh.rotation.y=rec.a+(rec.b-rec.a)*u;
    const offset=C.mesh.position.clone().sub(home),step=offset.clone().sub(delta);
    cam.position.add(step);orbit.target.add(step);delta.copy(offset);api.markShadow();
 }
 const pins:any[]=[];
 function pin(id:string,x:number,z:number,title:string){
    const button=document.createElement('button');button.innerHTML=ic('more')+title;button.onclick=()=>go(id);button.hidden=true;
    button.dataset.zone=id;$('#pins5').append(button);pins.push([button,new T.Vector3(x,16.3,z)]);
 }
 function update(c:any){
    ride();
    if(!pins.length)return;
    const rect=stage.getBoundingClientRect();
    if(shot?.id==='site'&&cam.aspect<.97&&!lastCam){
       const camDist=cam.position.distanceTo(orbit.target);
       if(camDist<153&&cam.fov<72){cam.fov=75;cam.updateProjectionMatrix()}
    }
    for(const [button,at] of pins){
       if(shot?.id!=='site'||!document.body.classList.contains('doc')){button.hidden=true;continue}
       const q=at.clone().project(c),mobile=rect.width<620;
       let x=(q.x+1)*rect.width*.5,y=(1-q.y)*rect.height*.5-29;
       if(mobile&&q.z<1&&q.x>-1.65&&q.x<1.65){x=Math.min(rect.width-90,Math.max(45,x))}
       button.hidden=q.z>1||q.z< -1||x<42||x>rect.width-53||y<85||y>rect.height-158;
       button.style.left=x+'px';button.style.top=y+'px';
    }
 }
 const set=(eye:any,target:any,fov:number)=>{
   cam.position.copy(eye);orbit.target.copy(target);cam.fov=fov;cam.updateProjectionMatrix();
   const damp=orbit.enableDamping;orbit.enableDamping=false;orbit.update();cam.position.copy(eye);orbit.target.copy(target);orbit.update();orbit.enableDamping=damp;api.markShadow();
 }
 const stop=()=>{orbit.autoRotate=false;$('#spin5')?.setAttribute('aria-pressed','false')};
 function bind(n:any,list:any,move:any){
    nav=n;shots=list;go=(id:string)=>{const s=list.find((s:any)=>s.id===id);if(s)void move(s)};
    nav.insertAdjacentHTML('beforeend','<div id="pins5"></div>');
    pin('press',12, -10,bi('26 栋','Bldg 26'));pin('warehouse',12,-49,bi('28 栋','Bldg 28'));
    const head=nav.querySelector('.doc-head');
    head.insertAdjacentHTML('afterbegin','<i class="badge5">'+ic('cubes')+'</i>');
    const main=nav.querySelector('.doc-tools');
    main.insertAdjacentHTML('afterbegin','<button id="catalog5">'+ic('cubes')+bi('设备图鉴','Models')+'</button>');
    const old=$('#doc-interface');old.innerHTML=ic('stack')+bi('楼层与演示','Floors');
    nav.insertAdjacentHTML('beforeend','<div id="info5"><span id="label5"></span><h1 id="heading5"></h1><div id="links5"></div></div><div id="tools5"></div><div id="busy5" role="status"></div>');
    $('#catalog5').onclick=()=>inspect(data[shot.id][3]||'dual');
    $('#tools5').innerHTML=[['spin','turn','旋转','Orbit'],['top','up','俯视','Top'],['reset','redo','复位','Reset'],['plus','more','放大','Zoom in'],['minus','less','缩小','Zoom out'],['full','screen','全屏','Full screen']].map(([a,b,c,d])=>'<button '+tip(c,d)+' id="'+a+'5">'+ic(b)+'</button>').join('');
    $('#spin5').onclick=()=>{orbit.autoRotate=!orbit.autoRotate;orbit.autoRotateSpeed=.58;$('#spin5').setAttribute('aria-pressed',String(orbit.autoRotate))};
    $('#top5').onclick=()=>{
       stop();endTrip();if(lastCam){set(...lastCam);lastCam=null;}
       else{
        lastCam=[cam.position.clone(),orbit.target.clone(),cam.fov];
        const outer=shot.floor==='all';
        const at=outer?new T.Vector3(11,0,-24):new T.Vector3(13.4,shot.eye.y-1.35,shot.b==='26'?4.95:-54.55);
        const dist=outer?Math.max(177,112/cam.aspect):Math.max(72,40/cam.aspect);
        set(at.clone().add(new T.Vector3(0,dist,.02)),at,49);
       }
       $('#top5').setAttribute('aria-pressed',String(!!lastCam))
    };
    $('#reset5').onclick=()=>{stop();repeat?.()};
    $('#full5').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.();
    for(const id of ['plus','minus'])$('#'+id+'5').onclick=()=>{cam.position.sub(orbit.target).multiplyScalar(id==='plus'?.78:1.28).add(orbit.target);orbit.update();api.markShadow()};
    for(const el of nav.querySelectorAll('.doc-shots button'))el.querySelector('small')!.textContent=el.querySelector('small')!.textContent.trim();
    const launch=document.createElement('button');launch.id='expert5';launch.innerHTML=bi('设备图鉴','Models');$('#doc-back').after(launch);launch.onclick=()=>inspect('dual');
 }

 let timed:any;
 function start(s:any){
    endTrip();shot=s;lastCam=null;stop();$('#top5')?.setAttribute('aria-pressed','false');
    clearTimeout(timed);$('#busy5').hidden=true;
    timed=setTimeout(()=>{$('#busy5').innerHTML=bi('载入中  ·  '+s.zh,'Loading  ·  '+s.en);$('#busy5').hidden=false},210);
 }
 function show(s:any,replay:any,scheme:string){
    clearTimeout(timed);$('#busy5').hidden=true;
    repeat=replay;shot=s;
    const [title,english,pic,model,links]=data[s.id];
    $('#heading5').innerHTML=bi(title,english);
    const idx=['asis','eco','s1','s2','s3'].indexOf(scheme);
    $('#label5').innerHTML=s.floor==='all'?bi('建筑外景   /   '+['现状','经济版','方案一','方案二','方案三'][idx],'EXTERIOR   /   '+['As is','Economy','Option 1','Option 2','Option 3'][idx]):s.id==='agv'?bi('物流初稿   /   方案对照','EARLY LAYOUT   /   STUDY'):bi(s.b+' 栋   /   '+s.floor,'BLDG '+s.b+'   /   '+s.floor);
    const box=$('#links5');box.replaceChildren();
    const action=(label:string,fn:any,glyph:string,id:string)=>{
      const btn=document.createElement('button');btn.innerHTML=(glyph?ic(glyph):'')+label;btn.onclick=fn;btn.dataset.jump=id;box.append(btn);
    };
    if(model==='oht')action(bi('跟车演示','Ride along'),runTrip,'turn','trip');
    if(model)action(bi('查看部件','Inspect'),()=>inspect(model),'cubes','inspect');
    for(const id of links){
       const next=shots.find((x:any)=>x.id===id);
       action(id==='agv'?bi('海康 · 初稿','AGV study'):bi(next.zh,next.en),()=>go(id),'',id)
    }
    action(pic?bi('渲染对照','Renders'):bi('设备图册','Gallery'),()=>still(pic||1),'pics','still');
    const selected=parent[s.id]||s.id;
    for(const b of nav.querySelectorAll('[data-shot]'))b.setAttribute('aria-pressed',String(b.dataset.shot===selected));
    $('#doc-level').textContent='V5';
 }
 return {start,show,bind,inspect,leave:()=>{stop();endTrip();clearTimeout(timed)},update};
}

const css=`
#view5{border:0;margin:0;padding:0;inset:0;width:100vw;height:100dvh;max-height:none;max-width:none;background:#101a22;color:#fff}
#view5[open]{display:flex;flex-direction:column}
#view5 button,#expert5{display:inline-flex;align-items:center;justify-content:center;gap:7px;background:#243740;border:0;border-radius:8px;color:white;min-height:34px;padding:4px 12px;cursor:pointer}
.bar5{display:flex;align-items:center;justify-content:space-between;gap:9px;padding:8px 18px;font:500 14px system-ui}
.bar5>span{margin-right:auto;padding-left:16px}
#inner5{position:relative;flex:1;min-height:0}
#inner5 iframe,#pics5{border:0;width:100%;height:100%;display:block}
#pics5{display:flex;flex-direction:column;align-items:center;background:#0b1116}
#pics5 img{height:calc(100% - 60px);object-fit:contain;max-width:100%;cursor:pointer}
#pics5>div{display:flex;align-items:center;justify-content:center;gap:27px;height:60px}
#cinema #info5{position:absolute;bottom:120px;left:34px;color:#fff;text-shadow:0 2px 8px #0008}
#info5 h1{font-weight:570;font-size:32px;color:white;letter-spacing:.01em;line-height:1.24;margin:7px 0 15px}
#links5,#tools5{display:flex;gap:7px;pointer-events:auto}
#links5 button,#tools5 button,#catalog5,#doc-interface{display:inline-flex;align-items:center;gap:6px;background:#101f2bdd;padding:9px 13px;border-radius:9px;color:#fff;border:1px solid #ffffff35;cursor:pointer;white-space:nowrap}
#tools5{position:absolute;right:24px;bottom:27px}
#tools5 button{padding:10px}
#busy5{position:absolute;left:50%;top:12%;transform:translate(-50%,0);padding:8px 19px;border-radius:99px;background:#0c202cdd;color:white}
.doc #cinema{background:linear-gradient(#09141b80,transparent 16%,transparent 60%,#08141bcc)}

:root{--five-accent:#fcb780;--five-ink:#10212a}
.doc #cinema{background:linear-gradient(180deg,#05151e73 0%,transparent 18%,transparent 56%,#06121d23 64%,#031420a8 100%),linear-gradient(37deg,#071b29a3,transparent 39%);box-shadow:inset 0 0 62px #152e3519;font-size:14px}
#cinema .doc-head{left:2.6vw;gap:10px;top:25px}
#cinema .doc-head strong{font-size:20px;letter-spacing:.06em}
#cinema #doc-level{border:1px solid #fff5;background:#11293185;border-radius:6px;padding:3px 6px;font:600 11px ui-monospace,monospace;letter-spacing:.1em}
#cinema #doc-level:empty{display:none}
.badge5{display:flex;align-items:center;justify-content:center;color:var(--five-accent)}
.badge5 svg{width:26px;height:26px}
#cinema .doc-tools{top:19px;right:2.6vw;align-items:stretch}
#cinema .doc-tools>*{background:#0c212add;min-height:41px;border-radius:11px;font-size:14px;border:1px solid #e8faff38;padding:9px 14px;font-weight:510;box-shadow:0 3px 16px #04132018;backdrop-filter:blur(14px)}
#cinema #doc-scheme[hidden]{display:none}
#cinema #info5{left:3.2vw;bottom:clamp(104px,15.5vh,174px);text-shadow:0 2px 14px #03171faa;max-width:calc(100vw - 112px)}
#heading5{font-weight:600!important;font-size:clamp(25px,2.55vw,49px)!important;margin:8px 0 16px!important;letter-spacing:.035em!important}
#label5{display:flex;gap:11px;align-items:center;font-size:12px;font-weight:600;letter-spacing:.15em;white-space:pre}
#label5:before{content:'';display:block;width:25px;height:2px;background:var(--five-accent);box-shadow:0 1px 5px #55403485}
#links5{flex-wrap:wrap;gap:7px}
#links5 button{background:#12232dd9;border-radius:8px;color:#fff;border:1px solid #fff4;font:500 13px system-ui;padding:9px 14px;backdrop-filter:blur(14px)}
#links5 [data-jump=inspect],#links5 [data-jump=trip]{background:#f8f9f4;color:#10232c;border-color:#fff8}
#links5 [data-jump=still]{color:#ffe0bf}
#cinema #tools5{right:2.6vw;bottom:50%;transform:translateY(50%);flex-direction:column;padding:5px;gap:2px;border-radius:13px;border:1px solid #fff4;background:#0a1c26d9;box-shadow:0 2px 16px #071b2825;backdrop-filter:blur(14px)}
#tools5 button{border:0;background:none;border-radius:8px;padding:10px}
#tools5 button[aria-pressed=true]{background:#f6f7f1;color:#0c2228}
#cinema .doc-shots{padding:6px;bottom:max(22px,3vh);border:1px solid #fff4;border-radius:14px;gap:3px;background:#0d1f29e8;box-shadow:0 5px 25px #06162329}
#cinema .doc-shots button{padding:12px clamp(10px,1.1vw,22px);font-size:14px;font-weight:550;border-radius:9px}
#cinema .doc-shots small{color:#b0bec4;font-size:11px;letter-spacing:.015em}
#cinema .doc-shots [aria-pressed=true]{background:#f5f6f2;color:#0e222b}
#cinema .doc-shots [aria-pressed=true] small{color:#a54c25}
#cinema button,#view5 button{transition:background-color .16s,color .16s}
#cinema button:hover,#view5 button:hover,#links5 button:hover{background:#3d5964;color:white}
#cinema button:focus-visible,#view5 button:focus-visible{outline:3px solid #ffbe80;outline-offset:1px}
#pins5{position:absolute;inset:0;overflow:hidden;pointer-events:none}
#pins5 button{position:absolute;display:flex;align-items:center;gap:8px;transform:translate(-50%,-100%);border-radius:20px;color:white;background:#0b222cdd;padding:8px 11px 8px 9px;font:550 13px system-ui;box-shadow:0 4px 12px #07132430;border:1px solid #fffb;backdrop-filter:blur(12px);cursor:pointer}
#pins5 button:after{content:'';position:absolute;height:29px;width:1px;background:#fff;top:100%;left:50%}
#pins5 button:before{content:'';width:7px;height:7px;position:absolute;background:#ffc396;border:2px solid white;border-radius:50%;top:calc(100% + 24px);left:calc(50% - 5px);box-shadow:0 1px 6px #2336}
#pins5 button svg{width:13px;height:13px;color:#ffc395}
#pins5 button[hidden],#busy5[hidden]{display:none}
#busy5,.wait5{font:500 14px system-ui}
.wait5{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%)}
@media(max-width:900px){
 #cinema .doc-shots button{padding:10px 11px;font-size:13px;gap:5px}
 #cinema #info5{bottom:107px}
 #cinema .doc-head{top:20px}#cinema .doc-tools{top:15px}
}
@media(max-width:700px){
 #cinema .doc-head{left:14px;top:18px;gap:5px}
 #cinema .doc-head strong{font-size:15px}.badge5 svg{width:19px;height:19px}
 #cinema .doc-tools{right:10px;top:11px;gap:4px}
 #cinema .doc-tools>*{padding:7px 8px;font:500 12px system-ui;min-height:34px;border-radius:8px}
 #cinema .doc-tools svg{display:none}
 #cinema .doc-shots{padding:4px;bottom:max(env(safe-area-inset-bottom),14px);width:calc(100vw - 24px);max-width:500px;border-radius:12px;gap:2px;grid-template-columns:repeat(4,minmax(0,1fr))}
 #cinema .doc-shots button{padding:10px 0;font-size:13px}
 #cinema #info5{left:16px;bottom:calc(max(env(safe-area-inset-bottom),14px) + 108px);max-width:calc(100vw - 30px)}
 #heading5{font-size:23px!important;margin:5px 0 12px!important}
 #label5{font-size:11px;gap:7px}
 #links5{gap:5px}#links5 button{font-size:12px;padding:8px 10px;gap:4px}
 #links5 button svg{width:14px;height:14px}
 #cinema #tools5{right:10px;bottom:55%;padding:3px}
 #tools5 button{padding:9px}#tools5 svg{width:16px;height:16px}
 #pins5 button{font-size:11px;padding:6px 8px;gap:2px}
 .bar5{font-size:12px;padding:8px 10px}.bar5>span{padding-left:2px}
 #pics5>div{font-size:13px;gap:14px}
}
@media(max-width:398px){#cinema .doc-tools>*{font-size:11px;padding:6px}.badge5{display:none}#cinema .doc-head strong{font-size:14px;letter-spacing:.025em}}
@media(max-width:351px){#cinema .doc-head{display:none}#cinema .doc-tools{right:50%;transform:translateX(50%)}}
@media(max-height:570px){
 #cinema #info5{bottom:70px;left:18px;max-width:calc(100vw - 100px)}
 #cinema #tools5{padding:2px;bottom:50%}
 #tools5 button{padding:7px}
 #cinema .doc-shots{display:flex;bottom:9px;max-width:96vw;width:auto}
 #cinema .doc-shots button{font-size:12px;padding:7px 11px}
 #cinema .doc-shots small,#label5{display:none}
 #heading5{font-size:20px!important;margin-bottom:9px!important}
 #links5 button{padding:7px 10px}
 #cinema .doc-tools{top:8px}#cinema .doc-head{top:14px}
 #cinema .doc-tools>*{min-height:32px;padding:7px 10px;font-size:12px}
}

#cinema .doc-head i{font-style:normal}
#doc-back,#expert5{font-size:12px!important;white-space:nowrap}
#busy5{width:max-content;max-width:88vw}
@media(min-width:701px){#links5 button{box-shadow:0 1px 6px #1b2c341a}}
@media(max-width:700px){#info5 #links5{max-width:calc(100vw - 32px)}#cinema #tools5{bottom:56%;padding:3px;gap:2px}}
@media(max-width:700px) and (max-height:570px){#cinema .doc-shots{max-width:96vw}#cinema #tools5{bottom:50%}#links5 button{padding:5px 7px}}
`;
