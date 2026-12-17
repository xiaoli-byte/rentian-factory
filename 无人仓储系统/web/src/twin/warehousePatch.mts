/**
 * 在打包入口注入新版仓储几何。保留原有调度、坐标和交互的业务源码。
 * 只匹配相应入口。若上游函数签名或原几何已变化，报出失配处。
 */
export function patchWarehouse(source:string, filename:string) {
  const file = '/'+filename.replaceAll('\\','/'), marker='/* warehouse detail v1 */';
  const live = file.endsWith('/demo-src/live.ts'), twin = file.endsWith('/twin/Twin3D.tsx');
  const rack = file.endsWith('/twin/Rack3D.tsx');
  if (!(live || twin || rack || file.endsWith('/twin/scene.ts')) || source.includes(marker)) return source;
  let out=source.replaceAll('\r\n','\n');
  const fail=(what:string) => { throw new Error('仓储模型接入点有变化 '+filename+' '+what.slice(0,95)); };
  const replace=(needle:string, code:string) => {
    if (out.indexOf(needle) < 0 || out.indexOf(needle)!==out.lastIndexOf(needle)) fail(needle);
    out=out.replace(needle,()=>code);
  };
  const between=(first:string, stop:string, code:string) => {
    const start=out.indexOf(first), end=out.indexOf(stop,start+first.length);
    if(start<0 || end<=start || start!==out.lastIndexOf(first)) fail(first);
    out=out.slice(0,start)+code+'\n'+out.slice(end);
  };
  const mod=live?'../../无人仓储系统/web/src/twin/warehouseDetails':'./warehouseDetails';
  const finish=()=>marker+"\nimport * as warehouseArt from '"+mod+"';\n"+out;

  if (live || twin) {
    const turn = live ? 'PI' : 'Math.PI';
    replace('t.rotation.y = w.face - '+turn+' / 2;', 't.rotation.y = w.face - (((w as { tableHalf?:number }).tableHalf ?? .9) < .66 ? 0 : '+turn+' / 2);');
  }

  if (live) {
    replace('new THREE.BoxGeometry(0.58, 0.27, 0.38).translate(0, 0.135, 0), new THREE.MeshStandardMaterial({ roughness: 0.6 })',
      'warehouseArt.slotShell, warehouseArt.slotFinish');
    return finish();
  }
  if (twin) {
    between('const solid = new THREE.BoxGeometry(0.58, 0.27, 0.38)', '      inst.castShadow',
      'const inst = new THREE.InstancedMesh(warehouseArt.slotShell, warehouseArt.toteFinish, slots.length);');
    replace('scene.add(sun, sun.target);','scene.add(sun, sun.target); warehouseArt.illumination(renderer,scene,sun);');
    replace('const mats = materials();','const mats = materials(), concrete = warehouseArt.floorFinish(mats);');
    replace('renderer.dispose();','concrete.dispose(); warehouseArt.releaseLight(scene); renderer.dispose();');
    return finish();
  }
  if (rack) {
    // 货架管理的层数、拾取区和锁定提示须与数字孪生一致。详图隔离时隐藏同排附件。
    replace('const UP_H = 3.3; // 立柱高','');
    replace('function build(L: Layout) {','let UP_H = 0; function build(L: Layout) { UP_H = L.LEV[L.LEV.length-1]+.4;');
    replace('slot: lam(0xffffff)', 'slot: warehouseArt.slotFinish.clone()');
    replace('new THREE.BoxGeometry(0.56, 0.27, 0.38).translate(0, 0.135, 0)','warehouseArt.slotShell.clone().scale(.56/.58,1,1)');
    replace('const { cx, k } = g;', 'const { cx, k } = g, structure = new warehouseArt.StorageDetail();');
    replace('for (const yy of ys) box(fa, xx - 0.035, yy - c.oy - 0.035, 0, xx + 0.035, yy - c.oy + 0.035, UP_H);',
      'for (const yy of ys) structure.post(xx, yy-c.oy, cx, UP_H, L.LEV, yy===ys[0] || yy===ys[ys.length-1]);');
    replace('const frame = add(fa, mat.frame), panel = add(pa, mat.panel);',
      'const frame = add(fa, mat.frame), panel = add(pa, mat.panel); structure.flush(frame);');
    replace('frame: lam(0x8a969c)', 'frame: lam(0xdc712a)');
    return finish();
  }
  between('export const toteGeo = (() => {', 'const contentGeo =', 'export const toteGeo = warehouseArt.toteShell;');
  replace('new THREE.Mesh(toteGeo, mats.tote)', 'new THREE.Mesh(toteGeo, warehouseArt.toteFinish)');
  replace('this.add(b, this.c); this.visible = false;', 'this.add(b, this.c); warehouseArt.labelTote(this); this.visible = false;');

  replace('const b = new Batcher(mats);',
    'const b = new Batcher(mats), logistics = new warehouseArt.StorageDetail(), outbound = new warehouseArt.StorageDetail(); warehouseArt.finishes(mats);');
  replace("for (const yy of ys) B(...W28(xx - 0.035, yy - 0.035), 0, ...W28(xx + 0.035, yy + 0.035), RACK_TOP(L), 'rackU');",
    "for (const yy of ys) logistics.post(...W28(xx, yy), cx+L.WH.ox, RACK_TOP(L), L.LEV, yy===ys[0] || yy===ys[ys.length-1]);");
  replace("B(x0 + 0.05, s0, h - 0.06, x1 - 0.05, s1, h, 'belt');",
    'logistics.conveyor(x0+.05, s0, x1-.05, s1, h, true);');
  replace("B(x0 + 0.05, a + 0.05, h - 0.06, x1 - 0.05, b2 - 0.05, h, 'belt');",
    'logistics.conveyor(x0+.05, a+.05, x1-.05, b2-.05, h, true);');
  replace("B(...W28(x0, IY - 0.45), 0, ...W28(x1, IY + 0.45), 0.7, 'frame'); B(...W28(x0, IY - 0.4), 0.7, ...W28(x1, IY + 0.4), 0.76, 'belt');",
    "const start = LC ? Math.max(x0,LC.x+LC.w/2-L.WH.ox) : x0; if(x1>start){ logistics.conveyor(...W28(start, IY-.4), ...W28(x1,IY+.4), .76, false, true); if(LC) logistics.conveyor(...W28(start,IY-.4), ...W28(x1,IY+.4), LC.hDn,false); }");
  between("B(...R(1.5, 2.4, -th, th), 0, ...R(", "    frames.push([ws.x - 0.75, ws.x + 0.75]);",
    "warehouseArt.station(scene,ws,L.WH,th);");
  replace("B(x0, y0, 0, x1, y1, 0.62, 'frame'); B(x0, y0 + 0.05, 0.62, x1, y1 - 0.05, 0.67, 'belt');",
    'logistics.conveyor(x0,y0+.05,x1,y1-.05,.67,false,true);');
  replace("B(t[0], t[1], 0, t[2], t[3], 0.62, 'frame'); B(t[0], t[1] + 0.05, 0.62, t[2], t[3] - 0.05, 0.67, 'belt');",
    'logistics.conveyor(t[0],t[1]+.05,t[2],t[3]-.05,.67,false,true);');
  replace("B(x - 0.6, y - 0.5, 0, x + 0.6, y + 0.5, 0.15, 'pallet'); B(x - 0.55, y - 0.45, 0.15, x + 0.55, y + 0.45, 0.9, 'carton');",
    "logistics.pallet(x-.6,y-.5,x+.6,y+.5,0,false,.75);");
  between("const PB = fb && s.block === 'FG' ? fb.B.bind(fb) : B;", "      }\n      continue;",
    "(fb && s.block === 'FG' ? outbound : logistics).pallet(r[0],r[1],r[2],r[3],z,alongY);");
  replace("B(x0 + 0.05, y0 + 0.05, 0, x1 - 0.05, y1 - 0.05, 0.14, 'pallet'); B(x0 + 0.1, y0 + 0.1, 0.14, x1 - 0.1, y1 - 0.1, 1.05, 'carton');",
    'logistics.pallet(x0+.05,y0+.05,x1-.05,y1-.05,0,false);');
  replace("B(x0 + 0.12, yy, z + 0.04, x1 - 0.12, yy + 0.42, z + 0.32, 'tote');",
    'logistics.tote(x0+.12,yy,x1-.12,yy+.42,z+.04,.28);');
  replace("B(x0 + 0.1, y0 + 0.15, 0.23, x1 - 0.1, y0 + 0.55, 0.5, 'tote'); B(x0 + 0.1, y0 + 0.6, 0.63, x1 - 0.1, y0 + 1.0, 0.9, 'tote');",
    'logistics.tote(x0+.1,y0+.15,x1-.1,y0+.55,.23,.27); logistics.tote(x0+.1,y0+.6,x1-.1,y0+1,.63,.27);');
  replace("B(cx - 0.28, cy - 0.19, z + 0.26 * s, cx + 0.28, cy + 0.19, z + 0.26 * s + 0.25, 'tote');",
    "logistics.tote(cx-.28,cy-.19,cx+.28,cy+.19,z+.26*s,.25);");
  replace('return { cells, fgStatic, cranes };',
    'logistics.flush(scene); outbound.flush(fgStatic); return { cells, fgStatic, cranes };');

  between('const add = (w: number, h: number, dp: number, x: number, y: number, z: number, m: THREE.Material) => {','  const slots = d.trays.slice','');
  between('const part = (w: number, h: number, dp: number, x: number, y: number, z: number) =>','  return { g, slots, car };',
    'warehouseArt.picker(g,car,d,TRAY_X);');
  between('const add = (geo: THREE.BufferGeometry, m: THREE.Material, to: THREE.Object3D = g) =>','  const setFork = ',
    'const car = new THREE.Group(), inner = new THREE.Group(), ih = H-.2; g.add(car,inner); warehouseArt.forklift(g,car,inner,L,W,H,fork);');
  between('export class PalletMesh extends THREE.Group {','/** 货车（',[
    'export class PalletMesh extends THREE.Group {',
    '  c: THREE.InstancedMesh;',
    '  constructor(mats:Mats) { super(); this.c=warehouseArt.movingPallet(this); this.visible=false; }',
    '  set(n:number) { this.c.visible=n>0; this.c.count=Math.max(0,Math.min(this.c.instanceMatrix.count,Math.floor(n))); }',
    '}'].join('\n'));
  replace('wheel(x0 + 3.2, 0.55);','wheel(x0 + 3.2, 0.55); warehouseArt.truckHardware(g,L,W,cab,deck,box,boxH);');
  return finish();
}

