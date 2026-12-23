/**
 * buildTourV5.mts always applies this upgrade since 12-16 (one page, no versions; --v6 is no longer needed).
 * Keep the same model archive, mobile layout, units and engineering overlays.
 */
import {readFileSync} from 'node:fs';
import path from 'node:path';

type Context={
  base:string; doc:string; content:Map<string,Buffer>;
  patch:(file:string,fn:(text:string)=>string)=>void;
  inject:(anchor:string,replacement:string)=>void;
};
export function upgrade({base,doc,content,patch,inject}:Context){
  for (const name of ['liftV6','doorsV6','windowsV6','fixturesV6','surfacesV6','lightFieldV6','closeupsV6','streetV6']){
    const file=name+'.tsx';
    content.set(base+file,readFileSync(path.join(import.meta.dirname,file)));
  }
  inject('import { makeTour }',[
    "import { liftV6 } from './liftV6';",
    "import { doorsV6 } from './doorsV6';",
    "import { windowsV6 } from './windowsV6';",
    "import { streetV6 } from './streetV6';",
    "import { surfacesV6 } from './surfacesV6';",
    'function detailBuilding(root:THREE.Object3D,k:string){',
    '  if(fitoutRelease && (k==="1F" || fitoutRelease.floors[k]))return;',
    '  surfacesV6(root,k,k==="1F"?mats1:undefined); doorsV6(root,k,k==="1F"?L:undefined); windowsV6(root,k); liftV6(root,k);',
    '}', 'import { makeTour }'
  ].join('\n'));
  inject('addExteriorDetails(root,k); finishScene(root,k);','addExteriorDetails(root,k); finishScene(root,k); detailBuilding(root,k); streetV6(root,k);');
  inject('microDetail(root,k);finishScene(root,k);','microDetail(root,k);finishScene(root,k);detailBuilding(root,k);');
  inject('finishScene(f1,"1F");','finishScene(f1,"1F"); mats1.door.userData.leafV6=true; mats1.fireD.userData.leafV6=true; detailBuilding(f1,"1F");');
  // Three.js clone intentionally drops shader callbacks. Keep them on the clipped shells.
  inject('c.clippingPlanes = [pl];','c.onBeforeCompile=mt.onBeforeCompile; c.customProgramCacheKey=mt.customProgramCacheKey; c.clippingPlanes = [pl];');
  inject('studioControls({tour,','studioControls({tour,fit,');
  // The tote must end at the same pickup coordinates as the real shaft and overhead routes.
  patch(base+'vlift.ts',s=>s.replace('rect: [5.0, 44.6, 6.8, 46.2]','rect: [4.97, 44.04, 6.17, 45.04]')
    .replace('rect: [4.6, 44.6, 6.4, 46.2]','rect: [5.07, 45.02, 6.27, 46.02]'));
  patch(doc,s=>s
    .replace('import ADJUST from \'./fit_adjust.json\';', "import { fixturesV6,lampPositionsV6 } from './fixturesV6';\nimport { useField } from './lightFieldV6';")
    .replace(/  const lamp=new THREE\.MeshStandardMaterial.*\n  const channel=.*\n/,'')
    .replace('    key.intensity=fill.intensity=0;', '    key.intensity=fill.intensity=0;useField();')
    .replace('const lampCoords:THREE.Vector3[]=[];', 'const lamps=lampPositionsV6(id,height);\n    const lampCoords=lamps.map(({x,y,h})=>V(xx+x,floor+h-.26,-yy-y));\n    useField(id,lamps,xx,-yy,floor,height,width,depth,fitted?.proposal);')
    .replace('    const hangers:THREE.Matrix4[]=[];\n','')
    .replace(/    for\(const \[x0,y0,w,d\] of fit\.lamps\)\{[\s\S]*?(?=    if\(!cache\.has\(id\)\))/,'')
    .replace(/      if\(hangers\.length\)\{[\s\S]*?(?=      for\(const \[mat,matrices\])/,'      fixturesV6(group,id,height);\n')
    .replace('0x7d8a8e','0x97a0a0')
    .replace('0xd8dedd','0xe0e3df')
    .replace('emissiveIntensity:.42','emissiveIntensity:.55')
    .replace('height>4?8.5:4.5','height>4?5.8:2.35')
    .replace('api.show.labels=false;', 'api.fit.setVisible(false);api.show.labels=false;')
    .replace('api.show.labels=oldLabels;', 'api.fit.setVisible(api.show.fit);api.show.labels=oldLabels;')
    .replace('ev.target===select','ev.target instanceof HTMLSelectElement')
    .replace("if(!s||s.b==='both'||s.floor==='all')return;", "if(s?.id==='entrance'){key.position.copy(s.eye).add(V(-1.2,1.4,.2));key.intensity=13.5;} if(!s||s.b==='both'||s.floor==='all')return;")
    .replace("Math.min(77,(s.floor==='all'?43:56)*factor)", "s.lens&&cam.aspect<.68?(s.id==='cassette'||s.id==='linear'?89:80):Math.min(77,(s.lens??(s.floor==='all'?43:56))*factor)"));
  patch(base+'cinemaV2.tsx',s=>"import { fieldGLSL,fieldUniforms } from './lightFieldV6';\n"+s
    .replace('const uniforms={','const uniforms={...fieldUniforms,')
    .replace('uniform sampler2D frameColor,frameDepth;', '$'+'{fieldGLSL}\nuniform sampler2D frameColor,frameDepth;')
    .replace('float accessibility(vec3 p) {','float accessibility(vec3 p,inout vec3 surfaceN) {')
    .replace('  float metresPerPixel=', '  surfaceN=n;\n  float metresPerPixel=')
    .replace('float contact=accessibility(P);','vec3 surfaceN=vec3(0.,0.,1.); float contact=accessibility(P,surfaceN);')
    .replace('float luma=dot(col,','if(lightBounds.z>0. && -P.z<86.) col=illuminate(col,P,surfaceN,contact);\n  float luma=dot(col,')
    .replace('uniforms.stepUV.value.set(', 'fieldUniforms.viewToWorld.value.copy(cam.matrixWorld);\n    uniforms.stepUV.value.set(')
    .replace('outdoor?.42:.32','outdoor?.44:.295')
    .replace('outdoor?3.28:1.02','outdoor?3.28:.72')
    .replace('outdoor?.38:.32','outdoor?.39:.35')
    .replace('outdoor?1.04:1.03','outdoor?1.03:1.08')
    .replace('outdoor?110:38','outdoor?150:34')
    .replace('outdoor?333:162','outdoor?435:139'));
  patch(base+'tourV5.tsx',s=>"import { closeups } from './closeupsV6';\n"+s
    .replace('for(const [id,zh,en,b,floor,a,v] of extra)', 'for(const {id,zh,en,b,floor,eye,aim,lens} of closeups)shots.push({id,zh,en,b,floor,eye:V(...eye),aim:V(...aim),lens});\n   for(const [id,zh,en,b,floor,a,v] of extra)'));
  patch(base+'tourShellV5.tsx',s=>"import { closeups,detailsMenu } from './closeupsV6';\n"+s
    .replace('export function ui5(', 'for(const item of closeups){data[item.id]=[item.title,item.full,0,"",item.links];parent[item.id]=item.parent;}\nexport function ui5(')
    .replace("const main=nav.querySelector('.doc-tools');", "const main=nav.querySelector('.doc-tools'); detailsMenu(main,tr,(id:string)=>go(id));")
    .replace("$('#doc-level').textContent='V5';","$('#doc-level').textContent=''; ($('#details6') as HTMLSelectElement).value=closeups.some(x=>x.id===s.id)?s.id:'';")   // 12-16 不再显示版本号；角标空着就隐藏（documentary 的楼层角标会滞后，位置看左下标题）
    .replace("['gate','south']", "['gate','south','lift']")
    .replace("['site','gate','warehouse']", "['site','gate','entrance']")
    .replace("['thread','rail26']", "['thread','rail26','linear']")
    .replace("['rail28','trial']", "['rail28','trial','cassette']")
    .replace("['trial','test']", "['trial','test','hardware']"));
}

// A visual option only. Engineering quantities and collision geometry still
// use the original layout. The screenshot is viewed from west to east.
export function addObservationStudy({base,doc,content,patch,inject}:Context){
  const src='observationV61.tsx';
  content.set(base+src,readFileSync(path.join(import.meta.dirname,src)));
  inject('const mats1 = materials();',
    "import { observationStudy,compareWall } from './observationV61';\n"+
    "const mats1 = materials();const study61=observationStudy(L,mats1);");
  inject('buildStatic(f1 as unknown as THREE.Scene, L, mats1,',
    'buildStatic(f1 as unknown as THREE.Scene, study61.staticLayout, mats1,');
  inject('detailBuilding(f1,"1F");',
    'detailBuilding(f1,"1F"); f1.add(study61.root);const wallPanel=compareWall(stage,study61,tr,markShadow);');
  inject('studioControls({tour,fit,','studioControls({tour,fit,wallPanel,');
  inject("f1.visible = lvs.includes('1F');",
    "f1.visible = lvs.includes('1F'); wallPanel(!document.body.classList.contains('doc') && bld!=='28' && floor==='1F' && mode!=='plan');");
  patch(base+'closeupsV6.tsx',s=>s.replace('export const closeups=[',[
    'export const closeups=[',
    "  {id:'observation',zh:'观察窗',en:'Windows',title:'注塑车间东侧观察窗',full:'East wall · viewing windows',b:'26',floor:'1F',eye:[-7,9.55,10.4],aim:[20.4,1.65,9.75],lens:37,parent:'press',links:['windowDetail','windowFeed','windowStore','site']},",
    "  {id:'windowDetail',zh:'模仓侧',en:'Moulds',title:'模仓侧观察窗',full:'Windows by the mould store',b:'26',floor:'1F',eye:[18.58,1.73,-2.31],aim:[20.4,1.51,0.4],lens:59,parent:'press',links:['observation','windowFeed','windowStore']},",
    "  {id:'windowFeed',zh:'供料间',en:'Feed',title:'中央供料间观察窗',full:'Central feed room windows',b:'26',floor:'1F',eye:[17.7,1.78,6.1],aim:[20.39,1.6,8.6],lens:54,parent:'press',links:['observation','windowDetail','windowStore']},",
    "  {id:'windowStore',zh:'原料仓',en:'Materials',title:'原材料仓观察窗',full:'Raw materials store windows',b:'26',floor:'1F',eye:[18.38,1.72,16.31],aim:[20.36,1.53,19.04],lens:56,parent:'press',links:['observation','windowDetail','windowFeed']},"
  ].join('\n')));
  patch(base+'tourShellV5.tsx',s=>s
    .replace("['dual','bridge']","['dual','bridge','observation']")
    .replace("['gate','south','lift']","['gate','south','observation','lift']")
    .replace("    action(pic?bi(", "    if(s.id!=='observation'&&!s.id.startsWith('window'))action(pic?bi("));
  patch(doc,s=>s
    .replace("s.id===q.get('shot')","s.id===(q.get('shot')||'observation')")
    .replace("s.floor!=='1F'||s.id==='agv'","s.floor!=='1F'||s.id==='agv'||s.id==='observation'||s.id.startsWith('window')")
    .replace("s.id!=='agv'&&!noDemo","s.id!=='agv'&&s.id!=='observation'&&!s.id.startsWith('window')&&!noDemo")
    .replace('interior(s);resize();ui();',"interior(s.id==='observation'?undefined:s);resize();ui();api.wallPanel(s.id==='observation'||s.id.startsWith('window'));")
    .replace("api.tour.leave();","api.tour.leave();api.wallPanel(false);")
    .replace('cam.updateProjectionMatrix();', "if(s.id==='observation'){const dist=s.eye.distanceTo(s.aim);const height=15.68/cam.aspect;const scale=Math.max(1,height/(dist*.81));cam.fov=Math.max(24,114.59156*Math.atan(height/(dist*scale)));cam.position.copy(s.aim).lerp(s.eye,scale);orbit.update();}cam.updateProjectionMatrix();"));
}
