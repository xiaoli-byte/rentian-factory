/**
 * node 网页/campus-src/buildTourV5.mts
 * 12-16 用户定：三维网页只留一份，不再分 V5 / V6。默认直接写出 网页/稔田厂区三维.html（最新漫游，含原 V6 的建筑细节和摄影布光），
 * 模型和渲染图写到 网页/data/，经 HTTP 打开（node 网页/serve_preview.mjs），不能双击。
 * 默认读工作区里的源码（改了不用先提交）；加 --head 改读当前 Git 提交。
 * 模型和渲染图默认取 网页/campus-src/三维素材.zip（原 V5 离线包），也可用 --assets <离线包> 指定。此路径无需 Blender 和 Pillow。
 * 也可从原工程构建：准备 V4 的两份 ZIP、纪录片版 9 个 GLB 及 Pillow（没有素材包时自动走这条路）。
 * 楼层明细由 exportTourV5.mts 从本地 V4 Blender 工程提取。
 * 其他输出：--zip <文件> 出单文件离线包（影片页、发给别人用）；--split <新目录> 出到别的目录（页面叫 index.html）。
 * --v61 另加注塑东墙观察窗方案，只用于方案比较，别覆盖首页：配 --split 或 --zip 用。
 * --split <新目录> --site-monitor 生成同源只读监控页，须配合监控服务和反向代理。
 * 运行环境：Node 24、Python 3.11。首次运行先在 无人仓储系统/web 中执行 npm ci。
 * 按仓库约定，实拍、效果图及含这些素材的成品仅在本地使用。
 * 校验：node 网页/campus-src/checkTourV5.mts <单文件包>
 */
import { readFileSync, existsSync, statSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import path from 'node:path';
import { gzipSync, gunzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import { patchWarehouse } from '../../无人仓储系统/web/src/twin/warehousePatch.mts';

const root = path.resolve(import.meta.dirname, '../..');
const argPath=(name:string)=>{
  const i=process.argv.indexOf(name);
  if(i===-1)return '';
  if(!process.argv[i+1]||process.argv[i+1].startsWith('--'))throw Error(name+' 需要路径');
  return path.resolve(process.argv[i+1]);
};
const ASSETS_DEFAULT=path.join(root,'网页/campus-src/三维素材.zip');
const assetInput=argPath('--assets')||(existsSync(ASSETS_DEFAULT)?ASSETS_DEFAULT:'');
const fromHead=process.argv.includes('--head');
// --zip（或环境变量 CAMPUS_OUTPUT）：单文件离线包。否则拆分：页面只含程序（约 1.4 MB），模型、渲染图写到 data/，用到哪个再下载。
// 设置 CAMPUS_SITE_ZIP 时拆分结果直接写进部署压缩包，--split 给出临时资源目录。
const zipOut=argPath('--zip')||(process.env.CAMPUS_OUTPUT?path.resolve(process.env.CAMPUS_OUTPUT):'');
const PAGE_DIR=path.join(root,'网页');
const splitDir=zipOut?'':(argPath('--split')||PAGE_DIR);
const inPlace=splitDir===PAGE_DIR;
const PAGE_NAME=inPlace?'稔田厂区三维.html':'index.html';
if(inPlace&&process.argv.includes('--v61'))throw Error('--v61 是方案比较，请配 --split <新目录> 或 --zip <文件>，别覆盖首页');
const assetFile=(id:string)=>'data/'+id.replace(/[^\w.-]/g,'-')+(/^v5-pic/.test(id)?'.jpg':'.bin');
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

const wanted=(f:string)=>/\.(tsx?|json|jpg|html)$/.test(f) && (!f.startsWith('网页/layout2/') || f.endsWith('aerial-both.jpg'));
const content=new Map<string,Buffer>();
if(fromHead){
  const files=git(['ls-tree','-r','--name-only','-z','HEAD','--',...relDirs]).toString('utf8').split('\0').filter(wanted);
  const stream=git(['cat-file','--batch'],files.map(f=>'HEAD:'+f+'\n').join(''));
  let offset=0;
  for(const file of files){
    const i=stream.indexOf(10,offset),size=Number(stream.toString('utf8',offset,i).split(' ')[2]);
    if(!Number.isSafeInteger(size)) throw new Error(file);
    content.set(file,stream.subarray(i+1,i+1+size));
    offset=i+size+2;
  }
}else{
  // 12-16 默认读工作区（已跟踪的和新加未忽略的文件），改了布局不用先提交就能看到。node 在 DLP 白名单里，读到的是明文。
  const files=git(['ls-files','-z','--cached','--others','--exclude-standard','--',...relDirs]).toString('utf8').split('\0')
    .filter(f=>f&&wanted(f)&&existsSync(fromRoot(f)));
  for(const file of files)content.set(file,readFileSync(fromRoot(file)));
}
// 门开向在本地生成的楼层数据中，随当前模型读取。
for(const file of ['网页/campus-src/campus_data.json','网页/campus-src/industrialDetails.tsx','网页/campus-src/exteriorDetails.tsx',
  '网页/campus-src/documentary.tsx','无人仓储系统/web/src/twin/warehouseDetails.tsx']) {
  content.set(file,readFileSync(fromRoot(file)));
}
for(const item of ['cinemaV2','detailV2']){const f=fromRoot('模型/纪录片版V2/制作工具',item+'.tsx'); if(existsSync(f))content.set('网页/campus-src/'+item+'.tsx',readFileSync(f));}
const get=(file:string)=>{if(!content.has(file)) throw new Error('Missing '+file);return content.get(file)!;};
const base='网页/campus-src/';
// 同一批生成的六层必须一起加载。旧素材包和观察窗比选仍可单独构建。
const staging=argPath('--fitout')||process.env.RT_FIT_DIR||fromRoot('.local/fitout');
const ready=path.join(staging,'ready.json');
const useRelease=!process.argv.includes('--v61')&&!process.argv.includes('--pbr-floors')
  && !process.argv.includes('--legacy-floors') && (!!argPath('--fitout')||(!fromHead&&existsSync(ready)));
const floorKeys=['26-1F','26-2F','26-3F','28-1F','28-2F','28-3F'];
let rev05=false;
const modelVersions:Record<string,string>={};
if(useRelease){
  const release=JSON.parse(readFileSync(ready,'utf8'));
  rev05=!!release.floors['26-2F']?.scheduled;
  const filename=base+'campus_data.json';
  const data=JSON.parse(get(filename).toString('utf8'));
  for(const k of floorKeys){
    const q=release.floors[k], [b,lv]=k.split('-');
    if(!q?.lamps?.length||!q?.audit||!existsSync(path.join(staging,k+'.glb'))) throw Error('缺少本批装修模型 '+k);
    const model=readFileSync(path.join(staging,k+'.glb'));
    modelVersions['floors/'+k+'.json']=createHash('sha256').update(model).digest('hex').slice(0,16);
    if(rev05 && k==='26-2F'){
      const ids=['GC-01','GC-02','GC-03'];
      const scene=JSON.parse(model.toString('utf8',20,20+model.readUInt32LE(12)));
      const windows=scene.nodes.filter((n:any)=>n.extras?.layer==='proposal');
      if(q.proposal?.length!==3||windows.length!==3||ids.some(id=>q.audit.schedule[id]!==1||
        !q.proposal.some((item:any)=>item.ref===id)||!windows.some((n:any)=>n.extras.code===id)))
        throw Error('变更 05 门窗表与 26-2F 实际模型不符');
    }
    data.blevels[b][lv]=q.level;
    data.fitout[k]={...data.fitout[k],lamps:q.lamps,ac:q.ac,pipes:[],ceiling:q.audit.returns>0||k==='28-3F'};
    if(q.audit.returns)data.floors[k].title=data.floors[k].title.replace('（无尘）','（十万级无尘）');
  }
  data.fitoutRelease={layout:release.layout,floors:release.floors};
  content.set(filename,Buffer.from(JSON.stringify(data)));
  console.log('六层装修模型',staging);
}
if(process.argv.includes('--revision-05')&&!rev05)
  throw Error('变更 05 需要用新版 CAD 生成的 --fitout 目录或 RT_FIT_DIR，不能回退到旧模型');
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
inject("if (location.hash !== '#en' && localStorage.getItem('rt-lang') === 'zh') LANG = 'zh';", "if (location.hash !== '#zh' && !/[?&]film=1/.test(location.search) && localStorage.getItem('rt-lang') === 'en') LANG = 'en';");
inject('get obs() { return OBS; }','get obs() { return OBS; },cells1,loadExt,apply');
if(!splitDir) inject('const cap = tr(...c); return','const cap = tr(...c); src = (document.getElementById(src) as HTMLScriptElement).textContent!; return');
inject('renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));','renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));');
inject('renderer.setSize(W, H, false);','renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5,Math.sqrt(2250000/(W*H))));renderer.setSize(W, H, false);');
const doc=base+'documentary.tsx';
content.set(doc,Buffer.from("import { cinematicSky } from './cinemaV2';\n"+get(doc).toString('utf8')
 .replace('const sky=daylight()', 'const sky=cinematicSky()')
 .replace("V(-24,6,41),aim:V(6,6,17)","V(-23,5.3,40),aim:V(4,7.7,15)")
 .replace("V(-85,56,42),aim:V(11,5,-24)", "V(-91,50,39),aim:V(11,6,-24)")
 .replace('V(-72,89,62)','V(-88,64,41)')
 .replace('light.intensity=k*(height>4?5:2.2)','light.intensity=k*(height>4?8.5:4.5)')
 .replace('emissiveIntensity:6','emissiveIntensity:3.1')
));

// Connect upgrades to the production layout, scene layers and the existing motion controller.
const patch=(file:string,fn:(src:string)=>string)=>{
 const src=get(file).toString('utf8').replaceAll('\r\n','\n');
 const result=fn(src);
 if(src===result)throw Error('No changes for '+file);
 content.set(file,Buffer.from(result));
};
content.set(base+'tourV5.tsx',readFileSync(path.join(import.meta.dirname,'tourV5.tsx')));
content.set(base+'tourShellV5.tsx',readFileSync(path.join(import.meta.dirname,'tourShellV5.tsx')));
patch(base+'industrialDetails.tsx',s=>s.replace('    for (const side of [-1, 1]) {\n      const y = yc','    if(vertical){\n    for (const side of [-1, 1]) {\n      const y = yc').replace('    // Vision tunnel','    }\n    // Vision tunnel'));
patch('无人仓储系统/web/src/twin/scene.ts',s=>{
 const start='    [a, c] = xs2(0, Ln); B(a, yc - W / 2, 0, c, yc + W / 2, 0.9,';
 const rest=s.indexOf('    B(g.xr - 0.1',s.indexOf(start));if(rest<0||s.indexOf(start)<0)throw Error('Machine bounds');
 return (s.slice(0,s.indexOf(start))+
 '    const cab=xs2(.42*Ln,.5*Ln);\n'+s.slice(rest)).replace('lamp); lm.position.set((cab[0] + cab[1]) / 2, 1.93, -(yc + op * (W / 2 - 0.14)))','lamp); lm.visible=false; lm.position.set((cab[0] + cab[1]) / 2, 1.93, -(yc + op * (W / 2 - 0.14)))');
});
patch(base+'overhead.ts',s=>s.replace('grp.add(rail);',`
 rail.material=new THREE.MeshStandardMaterial({color:0xb8c2c6,roughness:.36,metalness:.61});
 grp.add(rail);
 const flange=new THREE.Mesh(new THREE.BoxGeometry(len+.14,.015,.173),rail.material);
 flange.position.copy(rail.position);flange.rotation.copy(rail.rotation);flange.position.y-=.05;grp.add(flange);
 const bus=new THREE.Mesh(new THREE.BoxGeometry(len+.14,.032,.143),mDark);bus.position.copy(rail.position);bus.rotation.copy(rail.rotation);grp.add(bus);`));
patch(base+'cinemaV2.tsx',s=>s.replace('outdoor?310:215','outdoor?333:162').replace('outdoor?89:64','outdoor?110:38').replace('col,.91','col,.966').replace('(.075+.925*contact)','(.145+.855*contact)').replace('outdoor?1.00:1.17','outdoor?1.04:1.03').replace('src+(src-blur)*.05','src+(src-blur)*.095')
 .replace('scene.fog=f;','if(!outdoor&&!document.body.classList.contains("doc")){f.near=170;f.far=640}scene.fog=f;'));
patch('无人仓储系统/web/src/twin/warehouseDetails.tsx',s=>s
 .replace('body.box(dark,tx-.218,h+.017,0,.012,.034,.662);',`body.box(dark,tx-.218,h+.017,0,.012,.034,.662);
 for(const side of signs){
  body.box(0xdf9b22,tx-.184,h+.036,side*.307,.071,.042,.021,.004);
  metal.box(steel,tx+.204,h+.008,side*.298,.048,.018,.056);
  metal.wheel(charcoal,tx-.165,h+.036,side*.32,.009,.008,'z',8);
 }`)
 .replace('frame.attach(o,coat,\'抱叉架\');',`for(const dir of signs){
    frame.box(charcoal,.168,.122,dir*.396,.113,.057,.03,.007);
    metal.wheel(steel,.182,.12,dir*.414,.021,.013,'z');
    frame.wheel(0x132734,.182,.12,dir*.425,.016,.011,'z');
    frame.box(0x21bb86,.141,.12,dir*.412,.011,.014,.009);
    metal.rod(steel,[-.213,.087,dir*.372],[.215,.087,dir*.372],.009);
 }
 frame.attach(o,coat,'抱叉架');`));
patch(doc,s=>s
 .replace('isExterior?.57:.48','isExterior?.52:.44')
 .replace('isExterior?2.62:1.17','isExterior?3.05:1.04')

 .replace('V(-91,50,39)','V(-90,53,45)')

 .replace('    interior(s);resize();ui();',`    interior(s);resize();ui();orbit.maxPolarAngle=s.floor==='all'?Math.PI*.62:Math.PI*.85;orbit.minDistance=s.floor==='all'?2:.20;`)


 .replace('const first=!document.body.classList.contains(\'doc\');','api.tour.start(s);const first=!document.body.classList.contains(\'doc\');')
 .replace("if(api.getDemo() && s.floor!=='1F')","if(api.getDemo() && (s.floor!=='1F'||s.id==='agv'))")
 .replace("if(s.floor==='1F'&&!noDemo","await api.tour.ready(s);if(n!==serial)return; if(s.floor==='1F'&&s.id!=='agv'&&!noDemo")
 .replace("interior(s);resize();ui();","interior(s);resize();ui();")
 .replace("document.body.dataset.shot=s.id;", "document.body.dataset.shot=s.id;api.tour.show(s,()=>move(s),scheme);")
 .replace('interior();serial++;','api.tour.leave();orbit.minDistance=2;orbit.maxPolarAngle=Math.PI*.495;interior();serial++;')
 .replace('    if(!document.body.classList.contains(\'doc\')||','    if(api.tour.blocked()||!document.body.classList.contains(\'doc\')||')
 .replace("  void move(current);","  api.tour.bind(controls,shots,move);void move(current);")
 .replace("  let current=shots.find","  api.tour.extend(shots);let current=shots.find"));
inject('studioControls({',`import { makeTour } from './tourV5';
const tour=makeTour({scene,cam,orbit,stage,fetchGlb,loader,loadUp,routes:OH_ROUTES,cells:cells1,f1,cranes:cranes1,oh,markShadow,tr,getDemo:()=>demo,getMode:()=>mode,show});
studioControls({tour,`);
inject('const dt = Math.min(clock.getDelta(), 0.1);','const dt = Math.min(clock.getDelta(), 0.1); if(tour.blocked())return;');
inject('lights.shadow(c,orbit.target,mode,markShadow);','tour.update(c); lights.shadow(c,orbit.target,mode,markShadow);');
inject('f1.visible = lvs.includes(\'1F\');','f1.visible = lvs.includes(\'1F\'); if(f1.visible)void tour.firstFloor();');
inject('fit.attach(k, g);','fit.attach(k, g); void tour.attach(k,g);');
inject("get obs() { return OBS; },cells1,loadExt,apply","get obs() { return OBS; },cells1,loadExt,apply,get tour(){return tour;}");

if(splitDir){
 // 模型：原来从页面里的 base64 块解码，改成按需下载同名文件（内容仍是 gzip，后面的解压不变）
 patch(doc,s=>s.replace(/const node=document\.getElementById\(id\);[\s\S]*?bytes\[i\]=raw\.charCodeAt\(i\);/,
   "const res=await fetch(assetUrl(id));if(!res.ok)throw Error('Missing model '+id);const bytes=new Uint8Array(await res.arrayBuffer());")
  .replace('export async function dataModel',
    'const modelVersions:Record<string,string>='+JSON.stringify(modelVersions)+';\n'+
    "const assetUrl=(id:string)=>'data/'+id.replace(/[^\\w.-]/g,'-')+'.bin'+(modelVersions[id]?'?v='+modelVersions[id]:'');\nexport async function dataModel"));
 // 渲染图直接用图片地址；设备图鉴打开时才取五个设备模型，转成它要的 base64
 patch(base+'tourShellV5.tsx',s=>s
  .replace("img.src='data:image/jpeg;base64,'+extract('pic'+current)","img.src='data/v5-pic'+current+'.jpg'")
  .replace("html=html.replace(/__M_(\\w+)__/g,(_,k)=>extract(k));",
   `const keys=[...new Set([...html.matchAll(/__M_(\\w+)__/g)].map(m=>m[1]))];
    const b64=async(k:string)=>{const r=await fetch('data/v5-'+k+'.bin');if(!r.ok)throw Error('Missing model '+k);const blob=await r.blob();
      return await new Promise<string>((ok,no)=>{const fr=new FileReader();fr.onload=()=>ok(String(fr.result).split(',')[1]);fr.onerror=()=>no(fr.error);fr.readAsDataURL(blob)})};
    const got:any=Object.fromEntries(await Promise.all(keys.map(async k=>[k,await b64(k)])));if(v!==opening)return;
    html=html.replace(/__M_(\\w+)__/g,(_,k)=>got[k]);`));
 const shell=get(base+'tourShellV5.tsx').toString('utf8');
 if(shell.includes("extract('pic'")||shell.includes('=>extract(k)'))throw Error('split: tourShellV5 anchors');
}
// 12-16 不再分版本：原 V6 的建筑细节和摄影布光总是打进去（--v6 不用再加）。--v61 另加观察窗方案。
const v61=process.argv.includes('--v61');
{
  const {upgrade,addObservationStudy}=await import('./tourUpgradeV6.mts');
  upgrade({base,doc,content,patch,inject});
  if(v61)addObservationStudy({base,doc,content,patch,inject});
}
// Shared live mode is opt-in. Do not replace the editable workstation page.
const siteMonitor=process.argv.includes('--site-monitor');
if(siteMonitor && (!splitDir || inPlace || process.argv.includes('--local-monitor')))
  throw Error('--site-monitor 需单独指定 --split <新目录>');
if(siteMonitor || (splitDir && !process.env.CAMPUS_SITE_ZIP && (inPlace || process.argv.includes('--local-monitor')))){
  for(const file of ['preview.tsx','monitor.tsx','player.tsx','places.ts','styles.mts','transport.tsx']){
    const sourceFile=siteMonitor && file==='transport.tsx'?'siteTransport.tsx':file;
    const src=readFileSync(path.join(import.meta.dirname,'monitor',sourceFile),'utf8');
    content.set(base+'monitor/'+file.replace(/\.mts$/,'.ts'),Buffer.from(src.replace('__CAMPUS_KEY__','')));
  }
  inject('const clock = new THREE.Clock();',`import {mountPreview} from './monitor/preview';
let cameraMonitor:ReturnType<typeof mountPreview>;
const clock = new THREE.Clock();`);
  inject('placeLabels(c, W, H);\n});','placeLabels(c, W, H); cameraMonitor?.project(c,W,H);\n});');
  main+=`
cameraMonitor=mountPreview({
  stage,canvas:renderer.domElement,cam,show,data:D,resize,setDemo,upTexts,pv,flyTo,
  state:()=>({mode,bld,floor,demo,lang:LANG}),
  select:(b,f,m)=>{bld=b as typeof bld;floor=f as typeof floor;tween=null;return setMode(m as Mode)}
});`;
}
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
if (assetInput) {
  // Read only the inert model and picture blocks. Rebuild all site code from the current sources.
  const reuse=String.raw`
from pathlib import Path
import re,sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
 if z.getinfo('index.html').file_size > 256*1024*1024: raise ValueError('V5 file too large')
 content=z.read('index.html')
found=set()
for row in re.finditer(rb'<script type="application/octet-stream" id="((?:model/|floors/|v5-)[a-zA-Z0-9./-]+)">[0-9a-zA-Z+/=]+</script>',content):
 key=row.group(1).decode()
 if key in found: raise ValueError('duplicate embedded asset')
 found.add(key)
 sys.stdout.buffer.write(row.group(0)+b'\n')
assert {'v5-dual','v5-press','v5-oht','v5-crane','v5-agv','v5-reader','v5-initial','v5-old','v5-caps'}<=found
assert all('model/'+s+'.json' in found for s in ('asis','eco','s1','s2','s3'))
assert all('floors/'+k+'.json' in found and 'v5-'+k in found for k in ('26-2F','26-3F','28-2F','28-3F'))
assert all('v5-pic'+str(i) in found for i in range(1,24))
`;
  embed+=execFileSync('python',['-X','utf8','-c',reuse,assetInput],{cwd:root,maxBuffer:160000000}).toString('utf8');
} else {
for(const name of ['asis','eco','s1','s2','s3','26-2F','26-3F','28-2F','28-3F']) {
  const key=(name.includes('-')?'floors/':'model/')+name+'.json';
  const raw=readFileSync(fromRoot('模型/纪录片版/GLB/'+name+'.glb'));
  if((raw.toString('ascii',0,4)!=='glTF'||raw.readUInt32LE(8)!==raw.length))throw new Error('Bad GLB '+name);
  embed+=bin(key,gzipSync(raw,{level:6}).toString('base64'));
}

const pack=String.raw`
from pathlib import Path
import io,json,re,gzip,base64,zipfile,sys
from PIL import Image
c=Path('网页/campus-src');v=Path('模型/设备核验V4')
h=zipfile.ZipFile(next(v.glob('*三维浏览*.zip'))).read('index.html').decode()
def bin(id,val):
 sys.stdout.buffer.write(('<script type="application/octet-stream" id="v5-'+id+'">'+val+'</script>\n').encode())
def compact(id,b):bin(id,base64.b64encode(gzip.compress(b,compresslevel=4)).decode())
for k in ['dual','press','crane','oht','agv']:
 start=h.index('id="bin-'+k+'">')+len('id="bin-'+k+'">')
 end=h.index('</script>',start);bin(k,h[start:end])
 h=h[:start]+'__M_'+k+'__'+h[end:]
h=h.replace('Fe||"dual"','Fe||"__OPEN__"')
h=h.replace('暂未放入旧版车间。','网页机位为 26 栋一层 A06。')
compact('reader',h.encode())
with zipfile.ZipFile(c/'tourDataV5.zip') as z:
 for n in z.namelist():compact(n.split('.')[0],z.read(n))
caps=[]
with zipfile.ZipFile(next(v.glob('*图册*.zip'))) as z:
 for n in sorted(z.namelist()):
    if not n.endswith('.png'):continue
    im=Image.open(io.BytesIO(z.read(n))).convert('RGB')
    im.thumbnail((1920,1080),Image.Resampling.LANCZOS)
    buf=io.BytesIO();im.save(buf,'JPEG',quality=91,optimize=True)
    caps.append(Path(n).stem[3:])
    bin('pic'+str(len(caps)),base64.b64encode(buf.getvalue()).decode())
assert len(caps)==23
compact('caps',json.dumps(caps).encode())
`;
embed+=execFileSync('python',['-X','utf8','-c',pack],{cwd:root,maxBuffer:150000000}).toString('utf8');

}
// 12-16 楼上 2F / 3F 换成 楼上各层 的现行模型（布局一改 build_floors_upper 就重导），不用素材包里 12-14 的纪录片版 PBR 快照，
// 否则三维页会落后于楼上各层的修改（同 buildDocumentary.mts --draft 的做法）。加 --pbr-floors 保留素材包里的快照。
if(!process.argv.includes('--pbr-floors'))for(const k of floorKeys){
  if(!useRelease && k.endsWith('1F'))continue;
  const raw=readFileSync(useRelease?path.join(staging,k+'.glb'):fromRoot('网页/楼上各层/model/'+k+'.glb'));
  if(raw.toString('ascii',0,4)!=='glTF'||raw.readUInt32LE(8)!==raw.length)throw Error('Bad GLB 楼上各层 '+k);
  const id='floors/'+k+'.json';
  const block=new RegExp('<script type="application/octet-stream" id="'+id.replace(/[./-]/g,'\\$&')+'">[^<]*</script>\\n');
  if(k.endsWith('1F')&&!block.test(embed)){
    embed+=bin(id,gzipSync(raw,{level:6}).toString('base64'));
    continue;
  }
  if(!block.test(embed))throw Error('素材里没有 '+id);
  embed=embed.replace(block,()=>bin(id,gzipSync(raw,{level:6}).toString('base64')));
}
if(splitDir){
  // 默认写进 网页/ 本身：data/ 每次清掉重写；外景图 img/、layout2/ 本来就在 网页/ 里，内容相同的不重写。
  // 指定 --split 时要求全新目录，保留既有部署文件。
  if(inPlace)rmSync(path.join(splitDir,'data'),{recursive:true,force:true});
  else if(existsSync(splitDir))throw Error('--split 请指定全新目录，保留既有部署文件');
  let count=0,bytes=0;
  for(const m of embed.matchAll(/<script type="application\/octet-stream" id="([^"]+)">([^<]*)<\/script>/g)){
    const isPicture=m[2].startsWith('data:image/jpeg;base64,');
    const file=path.join(splitDir,isPicture?m[1]:assetFile(m[1]));      // 外景图保持 img/xx.jpg 原路径
    const data=Buffer.from(isPicture?m[2].slice(23):m[2],'base64');
    count++;
    if(existsSync(file)&&readFileSync(file).equals(data))continue;
    mkdirSync(path.dirname(file),{recursive:true});writeFileSync(file,data);bytes+=data.length;
  }
  if(count<60)throw Error('split: 只拆出 '+count+' 个资源');
  console.log('SPLIT',count,'files',(bytes/1048576).toFixed(1),'MB');
  embed='';
}
const title='<title>稔田厂区三维'+(v61?' · 观察窗方案':'')+'</title>'+
  (rev05?'<meta name="rentian-revision" content="20261221-05-review">':'');
const tpl=get(base+'campus.template.html').toString('utf8').replace(/<title>.*?<\/title>/,title).replace(/<link [^>]*>/g,'')
  .replace(/<script type="importmap">[\s\S]*?<\/script>/,'')
  .replace(/(<button data-v="s1"[^]*?<\/button>)/,'$1'+['2','3'].map((n,i)=>'<button data-v="s'+n+'" aria-pressed="false"><span lang="zh">方案'+'二三'[i]+'</span><span lang="en">Option '+n+'</span></button>').join(''))
  .replace('<script type="module">/*__BUNDLE__*/</script>',()=>embed+'<script>'+script+'</script>');
const html='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'+tpl.replace('</style>','</style></head><body>')+'<!--\n'+three('LICENSE')+'\n--></body></html>';
if(splitDir){
  if(process.env.CAMPUS_SITE_ZIP){
    const archive=path.resolve(process.env.CAMPUS_SITE_ZIP);
    if(existsSync(archive))throw Error('部署包已存在，请另选文件名');
    const packSite=`from pathlib import Path
import sys,zipfile
site=Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'x',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 z.writestr('index.html',sys.stdin.buffer.read())
 for folder in ['data','img','layout2']:
  for item in sorted((site/folder).glob('*')):
   if item.is_file(): z.write(item,item.relative_to(site).as_posix())
with zipfile.ZipFile(sys.argv[2]) as z: assert z.testzip() is None and len(z.namelist())>60
`;
    execFileSync('python',['-c',packSite,splitDir,archive],{input:Buffer.from(html)});
    console.log('ZIP',archive);
  }else{
    writeFileSync(path.join(splitDir,PAGE_NAME),html);
    console.log('HTML',Buffer.byteLength(html),path.join(splitDir,PAGE_NAME));
  }
  process.exit(0);
}
const out=zipOut;
if(assetInput && path.resolve(out)===assetInput)throw Error('请用 CAMPUS_OUTPUT 指定与本地素材包不同的输出路径');
const zip=`import sys,zipfile,io,os
html=sys.stdin.buffer.read()
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z: z.writestr("index.html",html)
with zipfile.ZipFile(buf) as z: assert z.read('index.html')==html
with open(sys.argv[1],'wb') as f: f.write(buf.getvalue())
print('ZIP',len(buf.getvalue()),'HTML',len(html))`;
console.log(execFileSync('python',['-c',zip,out],{input:Buffer.from(html)}).toString(),out);
