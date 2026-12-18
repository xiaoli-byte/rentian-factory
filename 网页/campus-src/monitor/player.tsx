import {api} from './transport';
export {api,localTour,siteView} from './transport';

export function viewer(shell:HTMLElement){
  const canvas=shell.querySelector('canvas')!;
  const context=canvas.getContext('2d',{alpha:false})!;
  const label=shell.querySelector<HTMLElement>('.cam-state')!;
  const info=shell.querySelector<HTMLElement>('.cam-message')!;
  const quality=shell.querySelector<HTMLButtonElement>('.cam-quality')!;
  const expand=shell.querySelector<HTMLButtonElement>('.cam-expand')!;
  const retry=shell.querySelector<HTMLButtonElement>('.cam-reload')!;
  let active=0,hd=false,controller:AbortController|undefined,reconnect=0,watch=0,errors=0;
  function display(state:string,text:string){
    shell.dataset.state=state;
    label.textContent=state==='live'?'实时':state==='error'?'中断':state==='wait'?'连接中':'已暂停';
    info.textContent=text;
    info.hidden=state==='live';
    if(state!=='live')context.clearRect(0,0,canvas.width,canvas.height);
  }
  function stop(){
    controller?.abort();controller=undefined;
    clearTimeout(reconnect);clearTimeout(watch);
    display('off','已暂停');
  }
  async function play(){
    stop();
    if(!active||document.hidden)return;
    const task=controller=new AbortController();
    display('wait','正在连接 '+(hd?'高清':'流畅')+' 画面…');
    watch=window.setTimeout(()=>task.abort(),13000);
    try{
      const r=await api('live/'+active+'/'+(hd?'hd':'sd'),undefined,task.signal);
      if(r.status===204){
        clearTimeout(watch);
        if(controller===task)display('off','本机未配置录像机或视频组件，可查看和调整点位。');
        return;
      }
      const reader=r.body!.getReader();
      // Length prefix and JPEG payload can span any number of HTTP chunks.
      const header=new Uint8Array(4);
      let used=0,payload:Uint8Array|undefined;
      for(;;){
        const {value,done}=await reader.read();
        if(done||!value)throw Error('end');
        let offset=0;
        while(offset<value.length){
          const dest=payload||header;
          const count=Math.min(dest.length-used,value.length-offset);
          dest.set(value.subarray(offset,offset+count),used);
          offset+=count;used+=count;
          if(used<dest.length)continue;
          used=0;
          if(!payload){
            const n=new DataView(header.buffer).getUint32(0);
            if(n<32||n>5000000)throw Error('invalid frame');
            payload=new Uint8Array(n);
            continue;
          }
          const image=await createImageBitmap(new Blob([payload],{type:'image/jpeg'}));
          payload=undefined;
          if(controller!==task||task.signal.aborted){image.close();throw Error('superseded')}
          if(canvas.width!==image.width||canvas.height!==image.height){
            canvas.width=image.width;canvas.height=image.height;
          }
          context.drawImage(image,0,0);image.close();
          if(shell.dataset.state!=='live')display('live','');
          errors=0;
          clearTimeout(watch);watch=window.setTimeout(()=>task.abort(),5500);
        }
      }
    }catch{
      if(task!==controller)return;
      task.abort();clearTimeout(watch);
      display('error',hd?'高清中断，正在重连。可切换至流畅':'画面中断，正在重连…');
      reconnect=window.setTimeout(play,Math.min(15000,2000*++errors));
    }
  }
  quality.onclick=()=>{
    hd=!hd;quality.textContent=hd?'高清':'流畅';
    quality.title=hd?'切换到流畅子码流':'切换到高清主码流';
    quality.setAttribute('aria-pressed',String(hd));void play();
  };
  retry.onclick=()=>void play();
  expand.onclick=async()=>{
    try{
      if(document.fullscreenElement)await document.exitFullscreen();
      else if(shell.requestFullscreen&&!shell.classList.contains('maximized'))await shell.requestFullscreen();
      else shell.classList.toggle('maximized');
    }catch{shell.classList.toggle('maximized')}
  };
  document.addEventListener('keydown',ev=>{if(ev.key==='Escape')shell.classList.remove('maximized')});
  document.addEventListener('visibilitychange',()=>void play());
  window.addEventListener('pagehide',stop);
  window.addEventListener('pageshow',e=>{if(e.persisted)void play()});
  return (id:number)=>{
    const switching=!!active&&!!id&&active!==id;
    active=id;errors=0;
    if(!id)shell.classList.remove('maximized');
    if(!switching){void play();return}
    // Clear the old channel immediately but coalesce rapid floor or arrow changes.
    stop();
    display('wait','切换通道中…');
    reconnect=window.setTimeout(play,260);
  };
}
