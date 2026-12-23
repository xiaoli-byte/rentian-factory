import type {Vector3, Camera} from 'three';
import {api,viewer,siteView} from './player';
import {bi,langButton,onLang,setTip,switchLang,tip,tr} from '../bilingual';
import {basisText,placeName} from './places';

type Point={site:string;x:number;y:number;angle:number|null;name:string;tilt?:number|null;pending?:boolean;basis?:string};
const compass=[['北','N'],['东北','NE'],['东','E'],['东南','SE'],['南','S'],['西南','SW'],['西','W'],['西北','NW']];
function heading(a:number|null){
  if(a===null)return '';
  const [zh,en]=compass[Math.round(a/45)%8];
  return tr(zh,en)+' '+a+'°';
}
function inclination(a?:number|null){
  return a==null?'':a===0?tr('平视','level'):(a<0?tr('仰','up '):tr('俯','down '))+Math.abs(a)+'°';
}
const direction=(p:Point)=>[heading(p.angle),inclination(p.tilt)].filter(Boolean).join(' · ');
type Model={
  stage:HTMLElement;canvas:HTMLCanvasElement;vector:Vector3;enter():void;leave():Promise<void>;
  names(on:boolean):void;
  axes(site:string):{x:number[];y:number[]};
  change(site:string,plan:boolean):Promise<void>;height(site:string):number;
  ground(x:number,y:number,site:string):{x:number;y:number}|null;fit():void;
};
const sites:Record<string,[string,string]>={yard:['室外','Outdoor']};
for(const b of ['26','28'])for(const lv of ['1F','2F','3F'])sites[b+'-'+lv]=[b+' 栋 '+lv,'Bldg '+b+' '+lv];
const siteName=(site:string)=>tr(...sites[site]);
const filters=[['all','全部通道','All channels'],['pending','待确认','Pending'],['free','待定位','Not placed'],
  ['placed','已定位','Placed'],['here','当前区域','This area'],['down','离线','Offline']];
const channels=Array.from({length:40},(_,i)=>i+1);
const code=(id:number)=>'D'+String(id).padStart(2,'0');
const icon=(path:string)=>'<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>';
const camera=icon('M3 6h12v12H3z M15 10l6-3v10l-6-3');
const pin=icon('M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0z M14 10a2 2 0 1 1-4 0a2 2 0 0 1 4 0');
const fit=icon('M3 9V4h5 M16 4h5v5 M21 15v5h-5 M8 20H3v-5');
const $=<T extends HTMLElement=HTMLElement>(id:string)=>document.getElementById(id) as T;

export function installMonitor(model:Model){
  const {stage,canvas}=model;
  const home=document.querySelector('header.top')!;
  home.insertAdjacentHTML('afterbegin','<button id="goLive">'+camera+' '+bi('实时监控','Live view')+'</button>');
  home.insertAdjacentHTML('beforeend',`
    <div id="cam-nav" class="cam-ui">
      <div id="cam-sites">${Object.entries(sites).map(([k,v])=>'<button data-site="'+k+'">'+bi(...v)+'</button>').join('')}</div>
      <div id="cam-views"><button id="cam-3d">${bi('三维','3D')}</button><button id="cam-plan">${bi('俯视','Plan')}</button></div>
      <button id="cam-structure" aria-pressed="false">${bi('柱网','Grid')}</button>
      <button id="cam-labels" aria-pressed="false">${bi('标注','Labels')}</button>
      <button id="cam-fit" ${tip('视图复位','Reset view')}>${fit}</button>
    </div>
    <div id="cam-end" class="cam-ui">${langButton('cam-lang')}<button id="cam-exit">${bi('返回模型','Back to model')}</button></div>`);
  $('side').insertAdjacentHTML('afterend',`
  <aside id="cam-panel" class="cam-ui">
    <div class="cam-head"><b>${camera} ${bi('实时监控','Live view')}</b><span id="cam-online" aria-live="polite">${bi('获取通道状态…','Checking channels…')}</span></div>
    <section id="cam-video" data-state="wait">
      <canvas width="640" height="360" ${tip('摄像头实时画面','Live camera picture')}></canvas>
      <div class="cam-message" role="status"></div>
      <div class="cam-caption"><b id="cam-id"></b><span class="cam-state"></span></div>
      <div class="cam-controls">
        <button id="cam-prev" ${tip('上一通道','Previous channel')}>${icon('M15 5l-7 7 7 7')}</button>
        <button id="cam-next" ${tip('下一通道','Next channel')}>${icon('M9 5l7 7-7 7')}</button>
        <button class="cam-quality" aria-pressed="false"></button>
        <button class="cam-reload" ${tip('重新连接','Reconnect')}>${icon('M20 10a8 8 0 1 0 0 5 M20 4v6h-6')}</button>
        <button class="cam-expand" ${tip('全屏 / 退出全屏','Full screen on / off')}>${fit}</button>
      </div>
    </section>
    <div id="cam-location"><div><b id="cam-place"></b><small id="cam-desc"></small></div>
      <button id="cam-edit" class="cam-primary">${pin}<span id="cam-action"></span></button></div>
    <div id="cam-evidence" hidden>
      <div><b id="cam-source"></b><span id="cam-basis"></span></div>
      <button id="cam-confirm">${bi('确认位置','Confirm position')}</button>
    </div>
    <div id="cam-editor" hidden>
      <div><b id="cam-edit-name"></b><button id="cam-cancel">${bi('取消','Cancel')}</button></div>
      <input id="cam-name" maxlength="40" ${tip('位置名称','Place name')}>
      <div class="cam-fields">
        <label>${bi('朝向 °','Heading °')} <input id="cam-angle" type="number" min="0" max="359" step="1" ${tip('朝向角度，从北顺时针','Heading in degrees, clockwise from north')}></label>
        <label>${bi('俯仰 °','Tilt °')} <input id="cam-tilt" type="number" min="-90" max="90" step="1" ${tip('俯仰角度，向下为正','Tilt in degrees, down is positive')}></label>
        <button id="cam-remove">${bi('解除定位','Remove position')}</button>
      </div>
      <small id="cam-bearings">${bi('北 0° · 东 90° · 南 180° · 西 270°　俯视为正，仰视为负','N 0° · E 90° · S 180° · W 270°　Tilt: down positive, up negative')}</small>
      <div><button id="cam-save">${bi('保存位置','Save position')}</button><button id="cam-forward" class="cam-primary">${bi('保存并定位下一路','Save and place next')}</button></div>
    </div>
    <div id="cam-alert" role="status" hidden></div>
    <div class="cam-listhead">
      <b>${bi('通道','Channels')} <span id="cam-count"></span></b>
      <select id="cam-filter" ${tip('筛选通道','Filter channels')}>${filters.map(([key])=>'<option value="'+key+'"></option>').join('')}</select>
    </div>
    <div id="cam-grid"></div>
    <div id="cam-empty" hidden></div>
    <div id="cam-progress"></div>
  </aside>`);
  stage.insertAdjacentHTML('beforeend',`
    <svg id="cam-axes" class="cam-ui" aria-hidden="true"></svg>
    <div id="cam-pins" class="cam-ui"></div>
    <div id="cam-north" class="cam-ui" ${tip('模型北向','Model north')}><i></i><b>${bi('北','N')}</b></div>
    <div id="cam-tip" class="cam-ui"></div>`);
  const player=viewer($('cam-video'));
  const filter=$<HTMLSelectElement>('cam-filter'),title=$<HTMLInputElement>('cam-name'),angle=$<HTMLInputElement>('cam-angle'),tilt=$<HTMLInputElement>('cam-tilt');
  const value=(input:HTMLInputElement)=>input.value===''?null:Number(input.value);
  const validAngles=()=>angle.validity.valid&&tilt.validity.valid;
  const initial=location.hash.match(/^#D(0[1-9]|[1-3]\d|40)$/i);
  let active=false, selected=initial?Number(initial[1]):1, site='yard', plan=false, busy=false, editing=false, saving=false;
  let draft:Point|null=null, status:Record<number,boolean>={},points:Record<number,Point>={},revision=-1;
  let cycle=0, refresh=0, transition=Promise.resolve(), loaded=false;
  const buttons=new Map<number,HTMLButtonElement>();
  const pins=new Map<number,{el:HTMLButtonElement;anchor:HTMLElement;line:HTMLElement;arrow:HTMLElement;point:Point}>();
  let lastProjection='',axesOn=false;
  const v=model.vector;
  function note(zh='',en=''){
    $('cam-alert').innerHTML=zh&&bi(zh,en);$('cam-alert').hidden=!zh;
  }
  function grid(){
    const known=Object.values(status);
    const count=known.filter(Boolean).length;
    $('cam-online').textContent=known.length?count+' / 40 '+tr('在线','online')+(known.length<40?' · '+(40-known.length)+' '+tr('未知','unknown'):''):tr('在线状态未知','Status unknown');
    $('cam-online').classList.toggle('warn',count!==40);
    const total=Object.keys(points).length;
    const pending=Object.values(points).filter(p=>p.pending).length;
    $('cam-count').textContent=total+' / 40 '+tr('已标','placed')+(pending?' · '+pending+' '+tr('待确认','pending'):'');
    filters.forEach(([key,zh,en],i)=>{
      const text=tr(zh,en)+(key==='pending'?' ('+pending+')':'');
      if(filter.options[i].text!==text)filter.options[i].text=text;
    });
    $('cam-progress').style.setProperty('--done',total/40*100+'%');
    let visible=0;
    for(const [id,btn] of buttons){
      const p=points[id];
      const show=({all:true,pending:!!p?.pending,free:!p,placed:!!p,here:p?.site===site,down:status[id]===false})[filter.value];
      if(show)visible++;
      btn.hidden=!show;
      btn.setAttribute('aria-pressed',String(id===selected));
      btn.dataset.online=String(status[id]);
      btn.classList.toggle('placed',!!p);btn.classList.toggle('pending',!!p?.pending);
      btn.title=[code(id),status[id]===undefined?tr('状态未知','status unknown'):status[id]?tr('在线','online'):tr('离线','offline'),p?siteName(p.site):tr('待定位','not placed'),p&&placeName(p.name),p?direction(p):'',p?.pending?tr('待确认','pending'):''].filter(Boolean).join(' · ');
      btn.setAttribute('aria-label',btn.title);
      btn.disabled=saving;
    }
    $('cam-empty').hidden=visible>0;
    $('cam-empty').textContent=filter.value==='down'?(known.length===40?tr('所有通道在线','All channels are online'):tr('暂无已确认离线的通道','No channel is confirmed offline')):filter.value==='pending'?tr('没有待确认的点位','No positions pending'):filter.value==='free'?tr('全部通道已定位','All channels are placed'):tr('暂无匹配的通道','No matching channels');
  }
  function rebuild(){
    pins.clear();$('cam-pins').replaceChildren();lastProjection='';
    for(const id of channels){
      const point=editing&&id===selected?draft:points[id];
      if(!point||point.site!==site)continue;
      const el=document.createElement('button');
      const state=(id===selected?' selected':'')+(editing&&id===selected?' draft':point.pending?' pending':'');
      el.className='cam-pin'+state;
      el.innerHTML=camera+code(id);
      el.dataset.id=String(id);el.setAttribute('aria-pressed',String(id===selected));
      el.title=[code(id),placeName(point.name),direction(point),point.pending?tr('待确认','pending'):''].filter(Boolean).join(' · ');
      el.setAttribute('aria-label',el.title);el.hidden=true;el.disabled=editing;
      el.onclick=()=>choose(id,false);
      const anchor=document.createElement('div');
      anchor.className='cam-anchor'+state;anchor.hidden=true;
      const line=document.createElement('span'),arrow=document.createElement('i');
      anchor.append(line,arrow);
      $('cam-pins').append(anchor,el);pins.set(id,{el,anchor,line,arrow,point});
    }
  }
  function drawAxes(c:Camera,w:number,h:number){
    const svg=$('cam-axes');
    if(!axesOn||site==='yard'){svg.style.display='none';return}
    const {x:xs,y:ys}=model.axes(site);
    const z=model.height(site);
    const xy=(x:number,y:number)=>{
      v.set(x,z,-y).project(c);
      return ((v.x+1)*w/2).toFixed(1)+','+((1-v.y)*h/2).toFixed(1);
    };
    const east=xs[xs.length-1],north=ys[ys.length-1];
    const path=xs.map(x=>'M'+xy(x,ys[0])+'L'+xy(x,north))
      .concat(ys.map(y=>'M'+xy(xs[0],y)+'L'+xy(east,y))).join('');
    const border='M'+[xy(xs[0],ys[0]),xy(east,ys[0]),xy(east,north),xy(xs[0],north)].join('L')+'Z';
    let marks='';
    for(const x of xs.slice(1,-1))for(const y of ys.slice(1,-1)){
      const [u,t]=xy(x,y).split(',');
      marks+='<rect x="'+(+u-4)+'" y="'+(+t-4)+'" width="8" height="8" rx="1"/>';
    }
    svg.style.display='block';
    svg.innerHTML='<path d="'+border+'" fill="#f7fafc" fill-opacity="'+(plan ? .77 : .42)+'" stroke="#274d76" stroke-width="2"/>'+
      '<path d="'+path+'" fill="none" stroke="#244f84" stroke-width="1.3" stroke-dasharray="6 4"/>'+
      '<g stroke="white" stroke-width="1.5" fill="#194987">'+marks+'</g>';
  }
  function distances(p:Point){
    const {x,y}=model.axes(p.site);
    const a=p.x-x[0],b=x[x.length-1]-p.x,d=p.y-y[0],e=y[y.length-1]-p.y;
    if(Math.min(a,b,d,e)<0)return '';
    const we=Math.min(a,b).toFixed(1),sn=Math.min(d,e).toFixed(1);
    return tr('距'+(a<=b?'西':'东')+'墙约 '+we+' m · 距'+(d<=e?'南':'北')+'墙约 '+sn+' m',
      'about '+we+' m from the '+(a<=b?'west':'east')+' wall, '+sn+' m from the '+(d<=e?'south':'north')+' wall');
  }
  // Draw each arrow in the projected floor plane. Only the callout is
  // displaced to avoid neighbours. The dot stays on the measured x/y.
  function project(c:Camera,w:number,h:number){
    if(!active||busy)return;
    const key=[w,h,...c.matrixWorld.elements,...c.projectionMatrix.elements].join(',');
    if(key===lastProjection)return;
    lastProjection=key;
    drawAxes(c,w,h);
    v.set(0,0,-1).transformDirection(c.matrixWorldInverse);
    $('cam-north').style.setProperty('--north',Math.atan2(v.x,v.y)+'rad');
    const labels=[];
    const short=Math.min(w,h)<440;
    $('cam-pins').classList.toggle('compact',short);
    for(const [id,item] of pins){
      const {el,anchor,arrow,point:p}=item;
      const z=model.height(p.site);
      v.set(p.x,z,-p.y).project(c);
      const x=(v.x+1)*w/2,y=(1-v.y)*h/2;
      el.hidden=anchor.hidden=v.z>1||v.z< -1||x<0||x>w||y<0||y>h;
      if(el.hidden)continue;
      anchor.style.transform='translate('+x.toFixed(1)+'px,'+y.toFixed(1)+'px)';
      arrow.hidden=p.angle===null;
      let dx=0,dy=0;
      if(p.angle!==null){
        const a=p.angle*Math.PI/180;
        v.set(p.x+Math.sin(a),z,-p.y-Math.cos(a)).project(c);
        const angle=Math.atan2((1-v.y)*h/2-y,(v.x+1)*w/2-x);
        dx=Math.cos(angle);dy=Math.sin(angle);
        arrow.style.transform='rotate('+angle+'rad)';
      }
      labels.push({id,x,y,dx,dy,...item});
    }
    const used:{x:number;y:number}[]=[];
    const positions=[[0,-29],[0,29],[-49,0],[49,0],[-41,-26],[41,-26],[-41,26],[41,26],
      [0,-56],[0,56],[-64,-38],[64,-38],[-64,38],[64,38],[-78,0],[78,0],[0,-85],[0,85]];
    // Place the active camera first, then keep every label off all arrow tips.
    labels.sort((a,b)=>Number(b.id===selected)-Number(a.id===selected)||a.id-b.id);
    for(const m of labels){
      let best=Infinity,lx=m.x,ly=m.y;
      for(const [ox,oy] of positions){
        const x=Math.max(34,Math.min(w-34,m.x+ox)),y=Math.max(17,Math.min(h-17,m.y+oy));
        let score=Math.hypot(ox,oy)+Math.hypot(x-m.x-ox,y-m.y-oy)*4;
        for(const u of used){
          if(Math.abs(u.x-x)<68&&Math.abs(u.y-y)<32)score+=1000;
        }
        for(const p of labels){
          const len=short?(p.id===selected?26:21):(p.id===selected?46:33);
          for(const t of [0,.5,1]){
            if(Math.abs(p.x+p.dx*len*t-x)<36&&Math.abs(p.y+p.dy*len*t-y)<18)
              score+=p.id===m.id?150:70;
          }
        }
        if(y>h-66&&Math.abs(x-w/2)<125)score+=80;
        if(y<66&&x>w-88)score+=90;
        if(score<best){best=score;lx=x;ly=y}
      }
      used.push({x:lx,y:ly});
      m.el.style.transform='translate('+lx.toFixed(1)+'px,'+ly.toFixed(1)+'px) translate(-50%,-50%)';
      m.line.style.width=Math.hypot(lx-m.x,ly-m.y)+'px';
      m.line.style.transform='rotate('+Math.atan2(ly-m.y,lx-m.x)+'rad)';
    }
  }
  function refreshPanel(){
    const p=points[selected];
    $('cam-id').textContent=code(selected);
    $('cam-place').textContent=$('cam-place').title=p?(p.name?placeName(p.name):siteName(p.site)):tr('待定位','Not placed');
    $('cam-desc').textContent=p?[p.name?siteName(p.site):tr('已定位','Placed'),direction(p)].filter(Boolean).join(' · '):tr('对照实时画面，在模型上标记位置','Compare with the live picture and mark the position on the model');
    $('cam-evidence').hidden=editing||(!p?.basis&&!p?.pending);
    $('cam-evidence').classList.toggle('pending',!!p?.pending);
    $('cam-basis').textContent=basisText(p?.basis);
    $('cam-source').textContent=p?.pending?tr('待确认','Pending'):tr('画面估算','Estimated');
    $('cam-confirm').hidden=siteView||!p?.pending;
    $('cam-edit').hidden=siteView;
    $('cam-confirm').toggleAttribute('disabled',saving||busy||!loaded||revision<0||site!==p?.site);
    $('cam-action').textContent=p?tr('调整','Adjust'):tr('定位','Place');
    $('cam-location').hidden=editing;$('cam-editor').hidden=!editing;
    $('cam-remove').hidden=!p;
    $('cam-edit-name').textContent=code(selected)+' · '+siteName(site);
    const next=channels.some(i=>i!==selected&&!points[i]);
    $('cam-forward').hidden=!next;
    for(const key of ['cam-forward','cam-save'])$(key).toggleAttribute('disabled',!draft||saving||busy||!loaded||!validAngles());
    $('cam-edit').toggleAttribute('disabled',revision<0||saving);
    for(const key of ['cam-prev','cam-next','cam-remove','cam-cancel','cam-exit','cam-3d','cam-plan','cam-name','cam-angle','cam-tilt','cam-filter'])$(key).toggleAttribute('disabled',saving);
    for(const btn of document.querySelectorAll<HTMLButtonElement>('#cam-sites button')){
      btn.setAttribute('aria-pressed',String(btn.dataset.site===site));btn.disabled=saving;
    }
    $('cam-3d').setAttribute('aria-pressed',String(!plan));$('cam-plan').setAttribute('aria-pressed',String(plan));
    $('cam-structure').hidden=site==='yard';
    $('cam-structure').setAttribute('aria-pressed',String(axesOn&&site!=='yard'));
    $('cam-north').hidden=plan;
    const current=editing?draft:p;
    const hint=axesOn&&site!=='yard'&&current?.site===site?distances(current):'';
    $('cam-tip').textContent=busy?tr('切换模型中…','Switching model…'):hint?code(selected)+' · '+hint:
      editing?(draft?tr('再次点击可调整位置，确认后保存','Click again to move it, then save'):tr('选择上方区域，再点击摄像头的安装位置','Choose an area above, then click where the camera is mounted')):
      pins.size?(plan?tr('圆点为安装位置 · 箭头为镜头朝向','Dot: mounting position · Arrow: camera direction'):tr('点击点位看实时画面 · 箭头为朝向','Select a camera for its live picture · Arrow: direction')):'';
    $('cam-tip').hidden=!$('cam-tip').textContent;
    stage.classList.toggle('cam-editing',editing);
    grid();
  }
  function view(area:string,top:boolean){
    if(saving)return;
    if(editing&&area!==site)draft=null;
    site=area;plan=top;busy=true;loaded=false;
    const seq=++cycle;
    $('cam-axes').style.display='none';
    $('cam-pins').replaceChildren();pins.clear();refreshPanel();
    transition=transition.then(async()=>{
      if(!active||seq!==cycle)return;
      try{await model.change(area,top);loaded=true}
      catch{note('模型加载失败，请刷新网页。实时通道可继续使用。','The model failed to load. Refresh the page; live channels still work.')}
      if(seq===cycle){busy=false;rebuild();refreshPanel()}
    });
  }
  function cancel(){
    editing=false;draft=null;note();rebuild();refreshPanel();
  }
  function canDrop(){
    return !editing||!draft||confirm(tr('放弃当前未保存的位置更改？','Discard the unsaved position change?'));
  }
  function choose(id:number,follow=true){
    if(saving||!canDrop())return;
    const changed=selected!==id;
    selected=id;cancel();
    if(changed)player(id);
    if($('cam-panel').scrollTop>0)$('cam-panel').scrollTop=0;
    if(follow&&points[id]&&(site!==points[id].site||!loaded))view(points[id].site,plan);
    else if(follow&&points[id])requestAnimationFrame(()=>{
      if(selected===id&&pins.get(id)?.el.hidden&&!busy)model.fit();
    });
    if(buttons.get(id)!.hidden){filter.value='all';grid()}
  }
  function edit(){
    if(siteView||saving||revision<0)return;
    const p=points[selected];
    editing=true;draft=p?{...p}:null;
    title.value=p?.name||'';angle.value=String(p?.angle??'');tilt.value=String(p?.tilt??'');
    note();view(p?.site??site,true);
  }
  function sync(data:{revision:number;points:Record<number,Point>}){
    revision=data.revision;points=data.points;
  }
  async function reload(){
    const data=await (await api('points')).json();
    sync(data);rebuild();refreshPanel();
  }
  async function save(action:'next'|'stay'|'remove'|'confirm'){
    const confirmOnly=action==='confirm',remove=action==='remove';
    if(siteView||saving||revision<0||(confirmOnly?(editing||!points[selected]?.pending||points[selected].site!==site):!editing))return;
    if(remove&&!confirm(tr('解除 '+code(selected)+' 的位置关联？实时画面不受影响。','Remove the position of '+code(selected)+'? The live picture is not affected.')))return;
    if(!remove&&(busy||!loaded||(!confirmOnly&&(!draft||!validAngles()))))return;
    // A manual save or confirmation supersedes the inferred position.
    let point:Point|null=null;
    if(!remove){
      const p=confirmOnly?points[selected]:draft!;
      point={site:p.site,x:p.x,y:p.y,name:confirmOnly?p.name:title.value.trim(),
        angle:confirmOnly?p.angle:value(angle),tilt:confirmOnly?p.tilt??null:value(tilt)};
    }
    saving=true;refreshPanel();note();
    try{
      sync(await (await api('points',{id:selected,revision,point})).json());
      saving=false;cancel();
      if(action==='next'){
        const next=channels.map(i=>(selected+i-1)%40+1).find(i=>!points[i]);
        if(next){filter.value='free';choose(next);edit();return}
      }
      if(filter.value==='pending'||filter.value==='free'){
        const next=channels.map(i=>(selected+i-1)%40+1).find(i=>!buttons.get(i)!.hidden);
        if(next!==undefined){choose(next);return}
        filter.value='all';grid();
      }
      if(!confirmOnly)view(site,false);
    }catch(e){
      saving=false;
      if((e as Error).message==='409'){
        try{await reload();cancel();note('其他窗口已修改点位，已重新加载。请核对后再定位。','Positions were changed in another window and have been reloaded. Check them before placing again.')}
        catch{note('读取位置失败，请刷新重试。','Positions could not be read. Refresh and try again.')}
      }else note('位置未保存，请检查本机服务后重试。','Position not saved. Check the local service and try again.');
    }finally{saving=false;refreshPanel()}
  }
  let start:{x:number;y:number;pointer:number}|null=null;
  canvas.addEventListener('pointerdown',e=>{
    start=e.isPrimary&&e.button===0?{x:e.clientX,y:e.clientY,pointer:e.pointerId}:null;
  });
  canvas.addEventListener('pointermove',e=>{
    if(start&&Math.hypot(e.clientX-start.x,e.clientY-start.y)>5)start=null;
  });
  canvas.addEventListener('pointercancel',()=>start=null);
  canvas.addEventListener('pointerup',e=>{
    if(!active||!editing||saving||busy||!loaded||!start||start.pointer!==e.pointerId)return;
    start=null;
    const p=model.ground(e.clientX,e.clientY,site);
    if(!p)return;
    if(site==='yard'?(p.x< -40||p.x>65||p.y< -60||p.y>110):
      (p.x< -6||p.x>34||(site.startsWith('26')?(p.y< -36||p.y>26):(p.y<24||p.y>85)))){
      note('超出所选区域，请切换楼栋或重新点选。','Outside the selected area. Switch building or click again.');return;
    }
    draft={...p,name:title.value.trim(),site,angle:value(angle),tilt:value(tilt)};
    note();rebuild();refreshPanel();
  });
    angle.oninput=tilt.oninput=()=>{
    if(draft&&validAngles()){draft.angle=value(angle);draft.tilt=value(tilt);lastProjection=''}
    refreshPanel();
  };
  for(const id of channels){
    const btn=document.createElement('button');btn.textContent=code(id);btn.onclick=()=>choose(id);
    btn.dataset.id=String(id);$('cam-grid').append(btn);buttons.set(id,btn);
  }
  filter.onchange=()=>{
    grid();
    if(!editing&&buttons.get(selected)!.hidden){
      const id=channels.find(i=>!buttons.get(i)!.hidden);
      if(id)choose(id);
    }
  };
  function step(by:number){
    for(let n=1;n<=40;n++){
      const id=(selected-1+40+by*n)%40+1;
      if(!buttons.get(id)!.hidden){choose(id);return}
    }
  }
  $('cam-prev').onclick=()=>step(-1);
  $('cam-next').onclick=()=>step(1);
  $('cam-confirm').onclick=()=>void save('confirm');
  $('cam-edit').onclick=edit;$('cam-cancel').onclick=cancel;
  $('cam-remove').onclick=()=>void save('remove');
  $('cam-save').onclick=()=>void save('stay');
  $('cam-forward').onclick=()=>void save('next');
  $('cam-fit').onclick=()=>model.fit();
  $('cam-structure').onclick=()=>{axesOn=!axesOn;lastProjection='';refreshPanel()};
  $('cam-labels').onclick=()=>{
    const on=$('cam-labels').getAttribute('aria-pressed')!=='true';
    $('cam-labels').setAttribute('aria-pressed',String(on));model.names(on);
  };
  window.addEventListener('keydown',event=>{
    if(!active||editing||event.altKey||event.metaKey||event.ctrlKey||event.repeat)return;
    if((event.target as HTMLElement).closest('select,input,textarea'))return;
    if(event.key==='ArrowLeft'||event.key==='ArrowRight'){
      event.preventDefault();$(event.key==='ArrowLeft'?'cam-prev':'cam-next').click();
    }
  });
  $('cam-3d').onclick=()=>view(site,false);
  $('cam-plan').onclick=()=>view(site,true);
  for(const btn of document.querySelectorAll<HTMLButtonElement>('#cam-sites button')){
    btn.onclick=()=>{
      if(btn.dataset.site===site||!canDrop())return;
      const area=btn.dataset.site!;
      note();view(area,plan);
      if(!editing&&points[selected]?.site!==area){
        const first=channels.find(i=>points[i]?.site===area&&!buttons.get(i)!.hidden)
          ??channels.find(i=>points[i]?.site===area);
        if(first)choose(first,false);
      }
    };
  }
  async function updateStatus(){
    try{status=await (await api('status')).json()}catch{status={}}
    grid();
  }
  async function open(){
    if(active)return;
    active=true;document.body.classList.add('cam-on');$('side').classList.remove('open');
    model.enter();$('cam-labels').setAttribute('aria-pressed','false');note();player(selected);
    void updateStatus();refresh=window.setInterval(()=>{if(!document.hidden)void updateStatus()},20000);
    const seq=cycle;refreshPanel();
    try{
      await reload();
      if(!active||editing||cycle!==seq)return;
      if(location.hash==='#review'&&Object.values(points).some(p=>p.pending)){
        filter.value='pending';grid();
        choose(channels.find(i=>points[i]?.pending)!,false);
      }
      view(points[selected]?.site??site,false);
    }catch{revision=-1;view(site,false);siteView?note('点位暂时无法加载，请稍后重新进入监控。','Camera positions are unavailable. Reopen the live view later.'):
      note('无法读取点位。请运行“启动稔田三维监控”，再重新进入监控。','Camera positions could not be read. Run “启动稔田三维监控.cmd”, then reopen the live view.')}
  }
  window.addEventListener('hashchange',()=>{
    if(!active||editing||saving)return;
    const match=location.hash.match(/^#D(0[1-9]|[1-3]\d|40)$/i);
    if(match){filter.value='all';choose(Number(match[1]));return}
    if(location.hash==='#review'){
      const first=channels.find(i=>points[i]?.pending);
      filter.value='pending';grid();if(first)choose(first);
    }
  });
  onLang(()=>{
    title.placeholder=tr('位置名称（选填，例如西门入口）','Place name (optional, e.g. West gate)');
    angle.placeholder=tilt.placeholder=tr('未设','Not set');
    if(active){rebuild();refreshPanel()}
  });
  $('cam-lang').onclick=switchLang;
  setTip($('cam-structure'),'显示楼层实测柱网与点位距墙距离','Show the surveyed column grid and distances to the walls');
  $('goLive').onclick=()=>void open();
  $('cam-exit').onclick=async()=>{
    if(saving||!canDrop())return;
    active=false;cycle++;player(0);clearInterval(refresh);cancel();
    document.body.classList.remove('cam-on');
    $('goLive').toggleAttribute('disabled',true);
    try{await transition;await model.leave()}finally{$('goLive').toggleAttribute('disabled',false)}
  };
  window.addEventListener('beforeunload',e=>{if(editing&&draft){e.preventDefault();e.returnValue=true}});
  return {open,project};
}
