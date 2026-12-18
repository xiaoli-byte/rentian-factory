// Start the same Node preview as the campus designer. Keep it in this
// process so Windows applies the same document access rules on cold start.
import { once } from 'node:events';
import { existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import type { Server } from 'node:http';

export async function ensurePreview(port = 8776):Promise<Server | undefined>{
  const url='http://localhost:'+port+'/'+encodeURIComponent('稔田厂区三维.html');
  async function check(){
    const r=await fetch(url,{redirect:'error',signal:AbortSignal.timeout(8500)});
    if(!r.ok)throw Error('Campus page HTTP '+r.status);
    const page=await r.text();
    if(!page.includes('tour-live')||!page.includes('cam-panel'))
      throw Error('Check the campus page and the live build on port '+port);
  }
  try{await check();return}
  catch(error){
    const cause=(error as any).cause;
    if(cause?.code!=='ECONNREFUSED'&&!cause?.errors?.every((e:any)=>e.code==='ECONNREFUSED'))throw error;
  }
  process.env.PORT=String(port);
  process.argv.push('--local');
  const {previewServer}=await import('../../serve_preview.mjs');
  try{
    if(!previewServer.listening)await once(previewServer,'listening');
    await check();
    return previewServer;
  }catch(error){
    previewServer.close();
    throw error;
  }
}

async function start(){
  // The generated tour is optional. A new checkout can build the standalone
  // 3D monitor directly from the tracked model and source files.
  const tour=existsSync(new URL('../../稔田厂区三维.html',import.meta.url));
  const preview=tour?await ensurePreview():undefined;
  try{
    const script=fileURLToPath(new URL('./serve.py',import.meta.url));
    const child=spawn('python',['-B',script,...(tour?['--tour']:[]),'--open'],{stdio:'inherit',windowsHide:true});
    const [code]=await once(child,'exit');
    if(code!==0)throw Error('The local monitor failed to start');
    // An existing video service returns immediately. Keep a newly opened
    // preview running in this case until the user closes the launcher.
  }catch(error){
    preview?.close();throw error;
  }
}
if(import.meta.main)await start();
