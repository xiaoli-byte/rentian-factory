// Run the same campus scene as 稔田厂区三维.html, with a local-only live mode.
// Follow buildTourV5.mts: use the checked-in snapshot (the working TS files
// are DLP-managed), load npm assets locally and emit only to the server pipe.
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '../../..');
const require = createRequire(path.join(root,'无人仓储系统/web/package.json'));
import styles from './styles.mts';
import {gunzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';

// Some launchers cannot read the DLP-managed node_modules files. Reuse the
// same integrity-checked npm cache fallback as buildTourV5.mts.
import {existsSync} from 'node:fs';
const fromRoot=(p:string)=>path.join(root,p);
const threePath=fromRoot('无人仓储系统/web/node_modules/three');
const binary = fromRoot('无人仓储系统/web/node_modules/@esbuild/win32-x64/esbuild.exe');
if (existsSync(binary)) process.env.ESBUILD_BINARY_PATH = binary;
// Offline dependency fallback for systems with npm's package store but no global npm.
// Use only the two pinned public npm tarballs and check the full hash before use.
const offline = (sha: string) => {
  const cache = process.env.npm_config_cache || path.join(process.env.USERPROFILE!, 'AppData/Local/npm-cache');
  const pkg = readFileSync(path.join(cache, '_cacache/content-v2/sha512',sha.slice(0,2),sha.slice(2,4),sha.slice(4)));
  if (createHash('sha512').update(pkg).digest('hex') !== sha) throw new Error('npm integrity mismatch');
  const buf = gunzipSync(pkg), map = new Map<string, Buffer>();
  for (let i=0; i+512<=buf.length && buf[i];) {
    const filename = buf.toString('utf8',i,i+100).split('\0')[0];
    const size = parseInt(buf.toString('ascii',i+124,i+136),8);
    if(!Number.isFinite(size)) throw new Error('Invalid tar header');
    map.set(filename.slice(8), buf.subarray(i+512,i+512+size));
    i+=512+Math.ceil(size/512)*512;
  }
  return map;
};
let esbuild;
try { esbuild = require('esbuild'); }
catch (err) {
  const cached = offline('6db3c1618aed65b92de8eb3a1624cb093171beae2db7724a6a5975bd1c2c840ddf755cedb0b01ab45699a1b864042f3f06b3deb686b4a24b18a0a5e81b8af226');
  const cjs={exports:{}};
  const dir=path.dirname(require.resolve('node:path'));
  const main=cached.get('lib/main.js')!.toString('utf8');
  new Function('require','module','exports','__dirname','__filename',main)(require,cjs,cjs.exports,dir,'main.js');
  esbuild=cjs.exports;
}
let threePackage: Map<string, Buffer> | undefined;
function three(name:string) {
  if(!threePackage) {
    try { const source=readFileSync(path.join(threePath,name),'utf8'); if(source.startsWith('%TSD'))throw Error('Module unavailable');return source; }
    catch { threePackage=offline('1502be2c4a587347c10fe27c83aa12132c8dce3a7e43b2acd42e7af1659aa0c44b5be4e434d5a67a759e1a0263575d3919dfa9ff6aa5d5972362f3623d9061b9'); }
  }
  return threePackage.get(name)!.toString('utf8');
}
const local = (file:string) => readFileSync(path.join(import.meta.dirname,file),'utf8');
const git = (args:string[], input?:string) => execFileSync('git',args,{cwd:root,input,maxBuffer:48*1024*1024});
const base='网页/campus-src/';
const files = git(['ls-tree','-r','--name-only','-z','HEAD','--',base,'网页/demo-src','无人仓储系统/server/src','无人仓储系统/web/src/twin'])
  .toString().split('\0').filter(f=>/\.(ts|tsx|json|html)$/.test(f) && !f.includes('/monitor/'));
const blobs=git(['cat-file','--batch'], files.map(f=>'HEAD:'+f+'\n').join(''));
const sources=new Map<string,string>();
let pos=0;
for (const file of files) {
  const end=blobs.indexOf(10,pos), len=Number(blobs.toString('utf8',pos,end).split(' ')[2]);
  if(!Number.isSafeInteger(len))throw Error(file);
  sources.set(file,blobs.toString('utf8',end+1,end+1+len).replaceAll('\r\n','\n'));
  pos=end+len+2;
}
let main=sources.get(base+'campus.ts')!.replace("location.hash === '#zh' ? 'zh' : 'en'", "location.hash === '#en' ? 'en' : 'zh'")
  .replace("if (location.hash !== '#en' && localStorage.getItem('rt-lang') === 'zh') LANG = 'zh';", "if (localStorage.getItem('rt-lang') === 'en') LANG = 'en';");
const insert=(marker:string, code:string)=>{
  if(!main.includes(marker)||main.indexOf(marker)!==main.lastIndexOf(marker))throw Error('Check campus.ts: '+marker);
  main=main.replace(marker,()=>code);
};
insert('const clock = new THREE.Clock();', local('bridge.tsx')+'\nconst clock = new THREE.Clock();');
insert('placeLabels(c, W, H);\n});','placeLabels(c, W, H); monitor.project(c,W,H);\n});');
insert('void apply().then(() => { frame(); ui(); if (!/nodemo/.test(location.hash)) void setDemo(true); });','monitor.open();');
sources.set(base+'campus.ts',main);
for(const file of ['monitor.tsx','player.tsx','places.ts','transport.tsx'])sources.set(base+'monitor/'+file,local(file));
const {outputFiles}=await esbuild.build({
  entryPoints:[base+'campus.ts'],write:false,bundle:true,minify:true,charset:'utf8',format:'iife',
  target:'es2020',legalComments:'inline',tsconfigRaw:'{}',define:{__DEBUG__:'false'},
  plugins:[{name:'local-campus',setup(b){
    b.onResolve({filter:/.*/},a=>{
      if(a.path==='@nestjs/common')return {path:'stub',namespace:'stub'};
      if(a.path==='three')return {path:'build/three.module.js',namespace:'three'};
      if(a.path.startsWith('three/'))return {path:a.path.slice(6),namespace:'three'};
      const file=path.posix.join(path.posix.dirname(a.importer),a.path);
      if(a.namespace==='three')return {path:file,namespace:'three'};
      for(const ext of ['','.ts','.tsx','.js','/index.ts'])if(sources.has(file+ext))return {path:file+ext,namespace:'src'};
      throw Error('Missing '+file);
    });
    b.onLoad({filter:/.*/,namespace:'stub'},()=>({contents:'export class Logger {log(){} warn(){} error(){}}',loader:'js'}));
    b.onLoad({filter:/.*/,namespace:'three'},a=>({contents:three(a.path),loader:'js'}));
    b.onLoad({filter:/.*/,namespace:'src'},a=>({contents:sources.get(a.path),loader:path.extname(a.path).slice(1)}));
  }}]
});
const html=sources.get(base+'campus.template.html')!
 .replace(/<link [^>]+>/g,'')
 .replace(/<script type="importmap">[\s\S]*?<\/script>/,'')
 .replace('<title>稔田厂区三维</title>','<title>稔田厂区 · 三维监控</title><link rel="icon" href="data:,">')
 .replace('</style>',()=>styles+'\n</style></head><body>')
 .replace('/*__BUNDLE__*/',()=>outputFiles[0].text.replace(/<\/script/gi,'<\\/script'));
process.stdout.write('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+html+'</body></html>');
