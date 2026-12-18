export const siteView=false;
// Only the two local preview origins can request a short-lived process key.
// The static tour contains neither recorder details nor a usable session key.
export const localTour=['http://localhost:8776','http://127.0.0.1:8776'].includes(location.origin);
const service=localTour?'http://127.0.0.1:8796':'';
let session:Promise<string>|undefined;
async function ticket(){
  const r=await fetch(service+'/api/session',{cache:'no-store',credentials:'omit',redirect:'error',
    signal:AbortSignal.timeout(7000),headers:{'X-Campus-Key':'local-tour'}});
  if(!r.ok)throw Error(String(r.status));
  const {key}=await r.json();
  if(typeof key!=='string'||!key)throw Error('session');
  return key;
}
function keyForPage(){
  if(!localTour)return Promise.resolve('__CAMPUS_KEY__');
  return session??=ticket().catch(error=>{session=undefined;throw error});
}
export async function api(path:string,body?:unknown,signal?:AbortSignal){
  signal??=AbortSignal.timeout(12000);
  for(let attempt=0;;attempt++){
    const current=keyForPage(),key=await current;
    const r=await fetch(service+'/api/'+path,{signal,cache:'no-store',credentials:'omit',redirect:'error',
      headers:{'X-Campus-Key':key,...(body?{'Content-Type':'application/json'}:{})},method:body?'POST':'GET',
      body:body?JSON.stringify(body):undefined});
    if(r.ok)return r;
    if(r.status!==403||!localTour||attempt)throw Error(String(r.status));
    if(session===current)session=undefined;
  }
}
