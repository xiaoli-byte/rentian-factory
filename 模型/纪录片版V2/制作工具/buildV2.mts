/**
 * node 模型/纪录片版V2/制作工具/buildV2.mts
 * Read the project's checked-in floor plans, dynamic modules and template.
 * Use --draft to inspect the source GLBs before the PBR exports are available.
 * The deliverable is a single-page ZIP. It needs no HTTP or CDN to run.
 */
import { readFileSync, existsSync, statSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import path from 'node:path';
import { gzipSync, gunzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import { patchWarehouse } from '../../../无人仓储系统/web/src/twin/warehousePatch.mts';

const root = path.resolve(import.meta.dirname, '../../..');
const draft = process.argv.includes('--draft');
const fromRoot = (...parts: string[]) => path.join(root,...parts);
const require = createRequire(fromRoot('无人仓储系统/web/package.json'));
const threePath = fromRoot('无人仓储系统/web/node_modules/three');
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
    try { return readFileSync(path.join(threePath,name),'utf8'); }
    catch { threePackage=offline('1502be2c4a587347c10fe27c83aa12132c8dce3a7e43b2acd42e7af1659aa0c44b5be4e434d5a67a759e1a0263575d3919dfa9ff6aa5d5972362f3623d9061b9'); }
  }
  return threePackage.get(name)!.toString('utf8');
}

const git=(args:string[],input?:string)=>execFileSync('git',args,{cwd:root,input,maxBuffer:140*1024*1024});
const relDirs=['网页/campus-src','网页/demo-src','无人仓储系统/server/src','无人仓储系统/web/src/twin','网页/img','网页/layout2'];
if(draft) relDirs.push('网页/model','网页/floors');
const files=git(['ls-tree','-r','--name-only','-z','HEAD','--',...relDirs]).toString('utf8').split('\0')
  .filter(f=>/\.(tsx?|json|jpg|html)$/.test(f) && (!f.startsWith('网页/layout2/') || f.endsWith('aerial-both.jpg')));
const stream=git(['cat-file','--batch'],files.map(f=>'HEAD:'+f+'\n').join(''));
const content=new Map<string,Buffer>();
let offset=0;
for(const file of files){
  const i=stream.indexOf(10,offset),size=Number(stream.toString('utf8',offset,i).split(' ')[2]);
  if(!Number.isSafeInteger(size)) throw new Error(file);
  content.set(file,stream.subarray(i+1,i+1+size));
  offset=i+size+2;
}
for(const file of ['网页/campus-src/industrialDetails.tsx','网页/campus-src/exteriorDetails.tsx',
  '网页/campus-src/documentary.tsx','无人仓储系统/web/src/twin/warehouseDetails.tsx']) {
  content.set(file,readFileSync(fromRoot(file)));
}
for(const item of ['cinemaV2','detailV2']){const f=path.join(import.meta.dirname,item+'.tsx'); if(existsSync(f))content.set('网页/campus-src/'+item+'.tsx',readFileSync(f));}
const get=(file:string)=>{if(!content.has(file)) throw new Error('Missing '+file);return content.get(file)!;};
const base='网页/campus-src/';
const source=get(base+'campus.ts').toString('utf8').replaceAll('\r\n','\n');
const section=(s:string,first:string,last:string,payload:string)=>{
  const a=s.indexOf(first),b=s.indexOf(last,a+first.length);
  if(a<0||b<0||a!==s.lastIndexOf(first)) throw new Error('Check campus.ts anchor '+first);
  return s.slice(0,a)+payload+'\n'+s.slice(b);
};
let main=section(source,'async function fetchGlb(','const loader =',`import { dataModel as fetchGlb, studioLighting, studioControls, factoryFinish } from './documentary';
import { addExteriorDetails } from './exteriorDetails';
import { detailCellFloor, detailUpperFloor } from './industrialDetails';
import { cinemaV2, finishScene } from './cinemaV2';
import { microDetail } from './detailV2';
const lights = studioLighting(scene,renderer,sun);
const cinema=cinemaV2(scene,renderer,sun);`);
function inject(before:string, after:string) {
  if(!main.includes(before)||main.indexOf(before)!==main.lastIndexOf(before)) throw new Error('Check campus.ts anchor '+before);
  main=main.replace(before,()=>after);
}
inject('scene.add(new THREE.HemisphereLight(0xffffff, 0x9aa39f, 1.8));','');
inject('const shells = root.children.filter','addExteriorDetails(root,k); finishScene(root,k);\n    const shells = root.children.filter');
inject('prep(root, texts);','prep(root, texts); detailUpperFloor(root);microDetail(root,k);finishScene(root,k);');
inject('f1.visible = false;', 'factoryFinish(mats1, f1, cells1); detailCellFloor(f1,cells1);finishScene(f1,"1F"); f1.visible = false;');
inject('const exterior = lvs.length === 0;', 'const exterior = lvs.length === 0; lights.view(exterior, mode); cinema.view(exterior,mode);');
inject('renderer.render(scene, c);','lights.shadow(c,orbit.target,mode,markShadow); cinema.draw(c, mode);');
inject('void apply().then(() => { frame(); ui(); if (!/nodemo/.test(location.hash)) void setDemo(true); });',
  `studioControls({
    scene,cam,orbit,stage, apply,frame,ui,resize,setDemo,story,show, tr,
    reset:(bb,ff,ss)=>{mode='bird';bld=bb;floor=ff;scheme=ss;tween=null;OBS=null;keys.clear();},
    getScheme:()=>scheme, getDemo:()=>demo,
  });`);
inject("location.hash === '#zh' ? 'zh' : 'en'", "location.hash === '#en' ? 'en' : 'zh'");
inject("if (location.hash !== '#en' && localStorage.getItem('rt-lang') === 'zh') LANG = 'zh';", "if (!location.hash && localStorage.getItem('rt-lang') === 'en') LANG = 'en';");
inject('get obs() { return OBS; }','get obs() { return OBS; },cells1,loadExt,apply');
inject('const cap = tr(...c); return','const cap = tr(...c); src = (document.getElementById(src) as HTMLScriptElement).textContent!; return');
inject('renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));','renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));');
inject('renderer.setSize(W, H, false);','renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5,Math.sqrt(2250000/(W*H))));renderer.setSize(W, H, false);');
const doc=base+'documentary.tsx';
content.set(doc,Buffer.from(get(doc).toString('utf8')
 .replace('const sky=daylight()', 'const sky=cinematicSky()')
 .replace("import { FIT }", "import { cinematicSky } from './cinemaV2';\nimport { FIT }")
 .replace("V(-24,6,41),aim:V(6,6,17)","V(-23,5.3,40),aim:V(4,7.7,15)")
 .replace("V(-85,56,42),aim:V(11,5,-24)", "V(-91,50,39),aim:V(11,6,-24)")
 .replace('V(-72,89,62)','V(-88,64,41)')
 .replace('light.intensity=k*(height>4?5:2.2)','light.intensity=k*(height>4?8.5:4.5)')
 .replace('emissiveIntensity:6','emissiveIntensity:3.1')
));
content.set(base+'campus.ts',Buffer.from(main));

const {outputFiles}=await esbuild.build({
  entryPoints:[base+'campus.ts'], bundle:true, write:false, minify:true, charset:'utf8',
  format:'iife', target:'es2020', legalComments:'inline', tsconfigRaw:'{}',define:{__DEBUG__:'true'},
  plugins:[{name:'checked-sources',setup(b){
    b.onResolve({filter:/.*/}, a=>{
      if (a.path==='@nestjs/common') return {path:'stub',namespace:'stub'};
      if (a.path==='three') return {path:'build/three.module.js',namespace:'three'};
      if (a.path.startsWith('three/')) return {path:a.path.slice(6),namespace:'three'};
      const file=path.posix.join(path.posix.dirname(a.importer),a.path);
      if(a.namespace==='three') return {path:file,namespace:'three'};
      for(const ext of ['', '.ts','.tsx','.js','/index.ts']) if(content.has(file+ext))return {path:file+ext,namespace:'src'};
      throw new Error('Unresolved '+file+' from '+a.importer);
    });
    b.onLoad({filter:/.*/,namespace:'stub'},()=>({contents:'export class Logger {log(){} warn(){} error(){}}',loader:'js'}));
    b.onLoad({filter:/.*/,namespace:'three'},a=>({contents:three(a.path),loader:'js'}));
    b.onLoad({filter:/.*/,namespace:'src'},a=>({contents:patchWarehouse(get(a.path).toString('utf8'),a.path),loader:path.extname(a.path).slice(1)}));
  }}]
});
const script=outputFiles[0].text.replace(/<\/script/gi,'<\\/script');
const bin=(id:string,data:string)=>'<script type="application/octet-stream" id="'+id+'">'+data+'</script>\n';
let embed='';
for(const file of new Set([...source.matchAll(/'((?:img|layout2)\/[\w-]+\.jpg)'/g)].map(m=>m[1]))) {
  embed+=bin(file,'data:image/jpeg;base64,'+get('网页/'+file).toString('base64'));
}
for(const name of ['asis','eco','s1','s2','s3','26-2F','26-3F','28-2F','28-3F']) {
  const key=(name.includes('-')?'floors/':'model/')+name+'.json';
  const raw=draft?get('网页/'+key):readFileSync(fromRoot('模型/纪录片版/GLB/'+name+'.glb'));
  if(!draft && (raw.toString('ascii',0,4)!=='glTF'||raw.readUInt32LE(8)!==raw.length))throw new Error('Bad GLB '+name);
  embed+=bin(key,gzipSync(raw,{level:6}).toString('base64'));
}
const title='<title>稔田厂区 · 工业纪录片 V2 | Rentian</title>';
const tpl=get(base+'campus.template.html').toString('utf8').replace(/<title>.*?<\/title>/,title).replace(/<link [^>]*>/g,'')
  .replace(/<script type="importmap">[\s\S]*?<\/script>/,'')
  .replace(/(<button data-v="s1"[^]*?<\/button>)/,'$1'+['2','3'].map((n,i)=>'<button data-v="s'+n+'" aria-pressed="false"><span lang="zh">方案'+'二三'[i]+'</span><span lang="en">Option '+n+'</span></button>').join(''))
  .replace('<script type="module">/*__BUNDLE__*/</script>',()=>embed+'<script>'+script+'</script>');
const html='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'+tpl.replace('</style>','</style></head><body>')+'<!--\n'+three('LICENSE')+'\n--></body></html>';
const out=process.env.CAMPUS_OUTPUT || fromRoot('模型/纪录片版V2/稔田厂区_三维漫游V2.zip');
const zip=`import sys,zipfile,io,os
html=sys.stdin.buffer.read()
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z: z.writestr("index.html",html)
with zipfile.ZipFile(buf) as z: assert z.read('index.html')==html
with open(sys.argv[1],'wb') as f: f.write(buf.getvalue())
print('ZIP',len(buf.getvalue()),'HTML',len(html))`;
console.log(execFileSync('python',['-c',zip,out],{input:Buffer.from(html)}).toString(),out);
