// Public tour. No session exchange, credentials, device address, or write routes.
export const localTour=false, siteView=true;
export async function api(path:string,body?:unknown,signal?:AbortSignal){
  if(body!==undefined||!/^(?:status|points|live\/(?:[1-9]|[1-3]\d|40)\/(?:sd|hd))$/.test(path))
    throw Error('read-only');
  const r=await fetch('/campus-live/'+path,{signal:signal??AbortSignal.timeout(12000),
    method:'GET',mode:'same-origin',redirect:'error',credentials:'same-origin',cache:'no-store'});
  if(!r.ok)throw Error(String(r.status));
  return r;
}
