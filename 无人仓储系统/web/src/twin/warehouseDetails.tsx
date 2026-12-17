/**
 * 26 / 28 栋共用物流设备。长度单位为米。
 * 固定场景的设备锚点用平面 (x, y, h)，机械部件用 Three 本地 (x, h, z)。
 * 仅生成几何和表面，不控制仿真、货位、容量、装箱状态或车辆调度。
 */
import * as T from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Mats } from './scene';

const pi = Math.PI, signs = [-1, 1];
const dark = 0x242b30, seal = 0x131a1f, steel = 0xabb6bc, edge = 0xd5dade, charcoal = 0x46515a;
const paint = 0xf0f2ee, red = 0xc5313b, rail = 0x315778, amber = 0xf6af26, lens = 0x122530;

function surface(roughness: number, metalness: number) {
  return new T.MeshStandardMaterial({ vertexColors: true, roughness, metalness });
}
const coat = surface(.39, .13), alloy = surface(.29, .64), kraft = surface(.83, 0), polymer = surface(.47, 0);
const led = new T.MeshBasicMaterial({ vertexColors: true });

/** 三段分面，边沿法线沿半径插值。大平面保持平整，远处不产生条纹。 */
function roundBox(w: number, h: number, d: number, radius = 0) {
  if (!radius) return new T.BoxGeometry(w, h, d);
  const geom = new T.BoxGeometry(w, h, d, 3, 3, 3);
  const r = Math.min(radius, .45 * Math.min(w, h, d));
  const pos = geom.attributes.position, norm = geom.attributes.normal;
  const normal = new T.Vector3();
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    normal.set(Math.abs(x) > .4 * w ? Math.sign(x) : 0,
               Math.abs(y) > .4 * h ? Math.sign(y) : 0,
               Math.abs(z) > .4 * d ? Math.sign(z) : 0).normalize();
    pos.setXYZ(i, Math.sign(x) * (w / 2 - r) + normal.x * r,
      Math.sign(y) * (h / 2 - r) + normal.y * r, Math.sign(z) * (d / 2 - r) + normal.z * r);
    norm.setXYZ(i, normal.x, normal.y, normal.z);
  }
  return geom;
}

function tint(geom: T.BufferGeometry, color: number) {
  const c = new T.Color(color);
  const attr = new T.BufferAttribute(new Float32Array(geom.attributes.position.count * 3), 3);
  for (let i = 0; i < attr.count; i++) attr.setXYZ(i, c.r, c.g, c.b);
  geom.setAttribute('color', attr);
  return geom;
}

type Point = [number, number, number];
class Kit {
  parts: T.BufferGeometry[] = [];
  box(c: number, x: number, y: number, z: number, w: number, h: number, d: number, r = 0) {
    this.parts.push(tint(roundBox(w, h, d, r).translate(x, y, z), c));
  }
  wheel(c: number, x: number, y: number, z: number, r: number, depth: number, axis: 'x'|'y'|'z' = 'z', n = 16) {
    const geo = new T.CylinderGeometry(r, r, depth, n);
    if (axis === 'z') geo.rotateX(pi / 2);
    if (axis === 'x') geo.rotateZ(pi / 2);
    this.parts.push(tint(geo.translate(x, y, z), c));
  }
  rod(c: number, a: Point, b: Point, radius: number) {
    const x = new T.Vector3(...a), y = new T.Vector3(...b), length = x.distanceTo(y);
    if (length < 1e-5) return;
    const q = new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), y.sub(x).normalize());
    const mid = x.addScaledVector(y, length / 2);
    this.parts.push(tint(new T.CylinderGeometry(radius, radius, length, 8).applyQuaternion(q).translate(mid.x, mid.y, mid.z), c));
  }
  build() {
    const geometry = mergeGeometries(this.parts);
    this.parts.forEach(p => p.dispose());
    this.parts = [];
    return geometry;
  }
  attach(parent: T.Object3D, mat: T.Material, name: string) {
    const o = new T.Mesh(this.build(), mat);
    o.name = name;
    o.castShadow = o.receiveShadow = mat !== led;
    parent.add(o);
  }
}

/** 料箱的翻边、底沿、拔模斜度、内腔。货架上数千个实例共用这一份剖面。 */
function crateShell(w: number, h: number, d: number, ribbed: boolean) {
  const vertices: number[] = [], indices: number[] = [], uv: number[] = [], colors: number[] = [];
  // [底面起高, 从最大轮廓内缩, 这一面的明度]。口沿下面收窄、箱底收脚，摞箱带出暗缝。
  const profile = !ribbed ? [[0,.016,.71],[.01,.012,.98],[h-.038,.01,.70],[h-.033,0,1],[h,0,1],[h,.019,.68],[.02,.023,.58]] : [[0,.015,.69],[.017,.015,.74],[.021,.008,.96],[.043,.008,.95],[.044,.012,.93],
    [h-.037,.009,.76],[h-.033,0,1],[h-.008,0,1],[h,.004,1],[h,.018,.7],[.02,.023,.57]];
  for (let j = 0; j + 1 < profile.length; j++) {
    const [y, b, tone] = profile[j], [y1, b1] = profile[j + 1];
    const ring = (v: number): Point[] => [[w/2-v,0,d/2-v],[-w/2+v,0,d/2-v],[-w/2+v,0,-d/2+v],[w/2-v,0,-d/2+v]];
    const a = ring(b), t = ring(b1);
    for (let s = 0; s < 4; s++) {
      const k = (s + 1) % 4, n = vertices.length / 3;
      vertices.push(a[s][0], y, a[s][2], t[s][0], y1, t[s][2], t[k][0], y1, t[k][2], a[k][0], y, a[k][2]);
      uv.push(0, y/h, 0, y1/h, 1, y1/h, 1, y/h);
      for (let q = 0; q < 4; q++) colors.push(tone,tone,tone);
      indices.push(n,n+1,n+2, n,n+2,n+3);
    }
  }
  const g = new T.BufferGeometry();
  g.setIndex(indices);
  g.setAttribute('position', new T.Float32BufferAttribute(vertices, 3));
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  g.setAttribute('color', new T.Float32BufferAttribute(colors, 3));
  g.computeVertexNormals();
  const trim = new Kit();
  trim.parts.push(g);
  trim.box(0xc3c3c3, 0, .0105, 0, w-.031, .021, d-.031);
  for (const s of signs) {
    trim.box(0x535353, s*(w/2-.008), h-.074, 0, .004, .046, .128);
    if (ribbed) {
      for (const x of [-.257,-.16,.16,.257]) trim.box(0xfefefe,x,h/2,s*(d/2-.007),.008,h-.078,.013);
      for (const z of [-.155,-.075,.075,.155]) trim.box(0xfafafa,s*(w/2-.007),h/2,z,.012,h-.078,.008);
      trim.box(0xe9e9e9,s*(w/2-.008),h-.047,0,.013,.01,.157);
      trim.box(0xeaeaea,0,h-.084,s*(d/2-.008),w-.022,.009,.012);
    }
  }
  return trim.build();
}

export const toteShell = crateShell(.60,.28,.40,true), slotShell = crateShell(.58,.27,.38,false);
export const slotFinish = new T.MeshStandardMaterial({ vertexColors:true, roughness:.49, metalness:0 });
// 成千上万的静态货箱共用一张注塑筋与磨砂凹槽图，避免为每件增加几十个几何体。
if(typeof document!=='undefined'){
  const canvas=document.createElement('canvas');
  canvas.width=512;canvas.height=320;
  const g=canvas.getContext('2d')!;
  const v=g.createLinearGradient(0,0,0,320);
  for(const [p,c] of [[0,255],[.12,231],[.14,178],[.19,234],[.53,249],[.86,240],[1,180]]){
    v.addColorStop(p,'rgb('+c+','+c+','+c+')');
  }
  g.fillStyle=v;g.fillRect(0,0,512,320);
  for(const x of [29,92,419,482]){
    g.fillStyle='#bbbbbb';g.fillRect(x,44,9,253);
    g.fillStyle='#ffffff';g.fillRect(x,44,6,253);
  }
  for(const h of [52,125,291]){
    g.fillStyle='#b0b0b0';g.fillRect(11,h,490,5);
    g.fillStyle='#fcfcfc';g.fillRect(11,h,490,3);
  }
  g.fillStyle='#d2d2d2';g.fillRect(148,151,216,102);
  g.fillStyle='#fcfcfc';g.fillRect(151,154,210,96);
  g.fillStyle='#383838';
  for(let x=163;x<345;x+=4+(x%7))g.fillRect(x,172,1+x%5,43);
  g.fillStyle='#686868';g.fillRect(165,223,121,4);
  const tex=new T.CanvasTexture(canvas);tex.anisotropy=4;tex.colorSpace=T.SRGBColorSpace;
  slotFinish.map=tex;slotFinish.bumpMap=tex;slotFinish.bumpScale=.0012;
}
const label = new Kit();
for (const s of signs) {
  label.box(0xe6e5dd, s*.292, .107, 0, .003, .076, .118);
  for (let j = 0; j < 15; j++) label.box(dark, s*.294, .114, -.042 + j*.006, .0014, .037, j%4 ? .002 : .0045);
  label.box(0x344955,s*.294,.084,-.01,.0014,.005,.068);
}
const labelGeometry = label.build();
export const toteFinish = new T.MeshStandardMaterial({ color:0x306bc0, vertexColors:true, roughness:.46, metalness:0 });
export function labelTote(obj:T.Object3D) {
  const l = new T.Mesh(labelGeometry, kraft);
  l.name = '料箱签';
  obj.add(l);
}

// 同规格车体只造一次，复用合批后的几何；货叉和内门架独立跟随仿真。
const machines = new Map<string, T.Group>();
function cached(key: string, parent: T.Object3D, make: (o:T.Group) => void) {
  let base = machines.get(key);
  if (!base) { base = new T.Group(); make(base); machines.set(key,base); }
  parent.add(base.clone());
}

type Picker = {L:number; W:number; H:number; trays:number[]};
export function picker(g:T.Group, car:T.Group, d:Picker, tx:number) {
  const {L, W, H} = d;
  cached('body/'+[L,W,H,tx,...d.trays].join('/'),g, o => {
    const body = new Kit(), metal = new Kit(), lights = new Kit();
    body.box(dark,0,.066,0,L-.105,.074,W-.095,.032);
    body.box(red,0,.114,0,L,.053,W,.025);
    body.box(paint,0,.204,0,L-.022,.129,W-.024,.042);
    body.box(charcoal,0,.273,0,L-.151,.014,W-.090,.006);
    for (const s of signs) {
      const x = s*(L/2-.018), z = s*(W/2-.06);
      body.box(seal,x,.197,0,.032,.100,W*.48,.013);
      body.box(lens,x+s*.012,.201,0,.013,.047,.211,.005);
      body.wheel(0x325161,x+s*.017,.205,0,.018,.011,'x');
      for (const t of signs) {
        lights.box(0xb8ebe6, x+s*.004,.205,t*W*.335,.009,.022,.103);
        body.wheel(seal,t*(L/2-.249),.077,s*(W/2-.068),.077,.086);
        metal.wheel(steel,t*(L/2-.249),.077,s*(W/2-.025),.039,.009);
      }
      // 轮组检修盖、散热槽和急停按钮。
      body.box(charcoal,-.208,.202,s*(W/2-.012),.343,.089,.006);
      for(let j=0;j<12;j++)body.box(seal,-.334+j*.023,.201,s*(W/2-.008),.008,.055,.003);
      body.wheel(amber,-L/2+.177,.288,z-s*.075,.051,.018,'y');
      body.wheel(red,-L/2+.177,.311,z-s*.075,.034,.034,'y');
      // 立柱、凹槽、同步带、抛光导轨、顶滑轮。
      body.box(steel,0,(H+.28)/2,z,.14,H-.28,.08,.007);
      body.box(dark,0,(H+.28)/2,z+s*.040,.095,H-.34,.008);
      body.box(seal,-.005,(H+.28)/2,z+s*.045,.032,H-.44,.005);
      metal.rod(edge,[.05,.31,z+s*.04],[.05,H-.07,z+s*.04],.009);
      metal.rod(edge,[.076,.31,z],[.076,H-.07,z],.012);
      for (const y of [.39,H-.113]) {
        metal.wheel(charcoal,0,y,z+s*.044,.048,.017);
        metal.wheel(steel,0,y,z+s*.053,.025,.008,'z',8);
      }
      // 背篓双侧框：支臂连接立柱，后立柱一直落到底盘。
      body.box(charcoal,tx-.218,(d.trays[d.trays.length-1]+.298)/2,s*.329,.023,d.trays[d.trays.length-1]-.248,.022);
      for (const h of d.trays) {
        body.box(charcoal,tx+.045,h-.026,s*.324,.54,.045,.029);
        body.box(steel,tx,h+.014,s*.334,.46,.028,.012);
        body.box(steel,-.096,h-.027,s*(.33+Math.abs(z))/2,.115,.046,Math.abs(z)-.294);
        metal.wheel(edge,-.089,h-.025,s*(Math.abs(z)+.021),.012,.016,'z',6);
      }
    }
    body.box(steel,0,H-.036,0,.156,.072,W-.04,.01);
    body.box(charcoal,0,.411,0,.106,.052,W-.197);
    for (const h of d.trays) {
      body.box(charcoal,tx,h-.015,0,.46,.03,.676);
      for (let k=0;k<4;k++) metal.box(steel,tx-.18+k*.12,h-.001,0,.031,.003,.62);
      body.box(dark,tx-.218,h+.017,0,.012,.034,.662);
    }
    lights.box(0x82d8cb,.08,H-.038,0,.006,.021,.169);
    body.attach(o,coat,'箱式机器人 · 底盘与框架'); metal.attach(o,alloy,'驱动轮与升降导轨'); lights.attach(o,led,'状态灯');
  });
  cached('car/'+W,car,o=>{
    const frame = new Kit(), metal = new Kit();
    frame.box(red,0,-.023,0,.50,.044,.741,.008);
    frame.box(red,-.27,.13,0,.04,.30,.74,.008);
    for (const s of signs) {
      frame.box(red,0,.06,s*.385,.5,.14,.03,.007);
      frame.box(dark,.015,.063,s*.40,.37,.071,.007);
      metal.box(steel,.018,.066,s*.404,.291,.024,.003);
      frame.box(charcoal,-.294,.106,s*(W/2-.098),.049,.222,.124,.006);
      for(const y of [.023,.188]) metal.wheel(steel,-.31,y,s*(W/2-.022),.026,.031);
      for(const x of [-.162,.162])metal.wheel(edge,x,.062,s*.406,.009,.007,'z',6);
    }
    for(let j=0;j<6;j++) metal.wheel(steel,-.19+j*.075,-.016,0,.015,.674,'z',10);
    frame.attach(o,coat,'抱叉架'); metal.attach(o,alloy,'托辊与导轮');
  });
}

export function forklift(g:T.Group, car:T.Group, inner:T.Group, L:number, W:number, H:number, fork:number) {
  const xb = -fork/2, b = L-fork, x = xb-b/2, ih = H-.2;
  cached('forklift/'+[L,W,H,fork].join('/'),g,o=>{
    const body = new Kit(), metal = new Kit(), light = new Kit();
    body.box(charcoal,x,.093,0,b-.039,.079,W-.02,.023);
    body.box(dark,x,.14,0,b,.063,W,.027);
    body.box(paint,x,.364,0,b-.022,.40,W-.023,.058);
    body.box(red,x,.56,0,b-.072,.045,W-.096,.019);
    body.wheel(seal,x,.622,0,.078,.078,'y',24);
    body.wheel(red,x,.667,0,.074,.015,'y',24);
    body.box(dark,xb-.07,H-.04,0,.1,.08,.76);
    body.box(0x313941,xb-.072,(H+.6)/2,0,.126,H-.60,.112);
    metal.wheel(edge,xb-.07,(H+.6)/2,0,.029,H-.61,'y');
    for(const s of signs) {
      body.wheel(seal,x,.092,s*.385,.092,.11);
      metal.wheel(steel,x,.092,s*.448,.049,.01);
      body.box(dark,xb-.07,H/2,s*.33,.1,H,.1,.009);
      metal.box(steel,xb-.057,(H+.55)/2,s*.38,.039,H-.67,.006);
      for (const y of [.66,H-.124]) {
        metal.wheel(steel,xb-.069,y,s*.388,.042,.02);
        metal.wheel(dark,xb-.069,y,s*.401,.017,.014,'z',6);
      }
      body.box(seal,x,.335,s*(W/2-.013),.233,.196,.012,.005);
      for(let j=0;j<6;j++)body.box(charcoal,x,.273+j*.025,s*(W/2-.005),.182,.01,.007);
      light.box(0x96e3cf,xb-b+.009,.313,s*.303,.01,.04,.168);
      body.wheel(amber,x,.59,s*.385,.045,.019,'y');
      body.wheel(red,x,.608,s*.385,.032,.021,'y');
    }
    body.attach(o,coat,'堆高车 · 车体'); metal.attach(o,alloy,'外门架滑道'); light.attach(o,led,'车尾灯');
  });
  const slide = new Kit(), tines = new Kit();
  for (const s of signs) {
    slide.box(steel,xb-.07,ih/2,s*.23,.07,ih,.07);
    slide.box(dark,xb-.035,ih/2,s*.23,.007,ih-.10,.039);
    slide.rod(edge,[xb-.068,.14,s*.144],[xb-.068,ih-.047,s*.144],.014);
    tines.box(charcoal,0,.06,s*.27,fork,.045,.14,.009);
    tines.box(dark,xb+.03,.36,s*.27,.06,.605,.087);
    tines.box(charcoal,xb+.025,.417,s*.098,.036,.53,.028);
    for (const y of [.137,.598]) tines.wheel(steel,xb-.007,y,s*.27,.035,.09);
  }
  slide.box(steel,xb-.07,ih-.035,0,.07,.07,.53);
  for (const h of [.135,.65]) tines.box(dark,xb+.032,h,0,.069,.068,.625);
  slide.attach(inner,alloy,'内门架'); tines.attach(car,alloy,'货叉与挡货架');
}

/** 木托三道纵梁、九片铺板和退入的钉孔。外包络与仿真中的叉取方向一致。 */
const deck = new Kit();
for (const x of [-.53,0,.53]) deck.box(0x996c45,x,.05,0,.12,.10,1);
for (let i=0;i<9;i++) {
  const z = (i-4)*.112;
  deck.box([0xb88a59,0xbe9363,0xb78752,0xc0986a][i%4],0,.12,z,1.2,.04,.104);
  for (const x of [-.53,0,.53]) deck.box(0x675846,x,.1402,z,.012,.001,.012);
}
const skid = deck.build();
const pack = new Kit();
pack.box(0xc99f70,0,.111,0,.542,.222,.442);
pack.box(0xdab98c,0,.199,0,.044,.051,.444);
pack.box(0xb78d60,0,.224,0,.002,.001,.441);
for (const s of signs) {
  pack.box(0xeee9d6,s*.271, .128, .068, .0016,.083,.13);
  pack.box(0x5e574e,s*.272, .145, .067, .001,.017,.077);
  pack.box(0xeee9d6,.133, .128, s*.221, .13,.083,.0016);
  pack.box(0x5e574e,.128, .139, s*.222, .078,.022,.001);
}
const carton = pack.build();

function boxMatrix(i:number, out:T.Matrix4) {
  return out.makeTranslation(i%2 ? .275 : -.275, .225*Math.floor(i/4), (i&2) ? .225 : -.225);
}
export function movingPallet(parent:T.Object3D) {
  const base = new T.Mesh(skid,kraft);
  base.name='木托盘'; base.castShadow = base.receiveShadow = true;
  const boxes = new T.InstancedMesh(carton,kraft,16);
  boxes.name='码放纸箱'; boxes.castShadow = boxes.receiveShadow = true; boxes.position.y=.14;
  const matrix = new T.Matrix4();
  for(let j=0;j<16;j++) {
    boxes.setMatrixAt(j,boxMatrix(j,matrix));
    boxes.setColorAt(j,new T.Color().setScalar(.94+.019*(j*3%6)));
  }
  // 固定上界，零箱再装载时仍能正确裁剪。
  boxes.computeBoundingSphere();
  parent.add(base,boxes);
  return boxes;
}

/** 车辆采用原有货箱、轴距和透明车厢。增加可见的锁杆、灯组、侧踏和轮毂。 */
export function truckHardware(g:T.Group, L:number, W:number, cab:number, deck:number, box:number, boxH:number) {
  const x0=-L/2, front=L/2, cx=front-cab/2, body=new Kit(), metal=new Kit(), glow=new Kit();
  body.box(0x192126,front+.018,1.31,0,.063,.47,W*.59,.021);
  for(let j=0;j<5;j++)metal.box(j===4?edge:charcoal,front+.052,1.13+j*.087,0,.017,.032,W*.56);
  for(const s of signs) {
    const z=s*W/2;
    for(const x of [front-1.2,x0+1.9,x0+3.2]) {
      metal.wheel(steel,x,.5,z-s*.022,.301,.052,'z',24);
      metal.wheel(charcoal,x,.5,z+s*.009,.238,.012,'z',24);
      metal.wheel(steel,x,.5,z+s*.024,.156,.040,'z',24);
      for(let j=0;j<8;j++)metal.wheel(edge,x+.17*Math.cos(j*pi/4),.5+.17*Math.sin(j*pi/4),z+s*.036,.024,.026,'z',6);
      body.box(seal,x-.544,.396,z-s*.17,.036,.574,.287);
    }
    for(let x=x0+.32;x<x0+box-.15;x+=.58)body.box(paint,x,deck-.167,z+s*.003,.277,.071,.009);
    // 后门已经打开，锁杆和合页跟在两片门外侧。
    for (const y of [deck+.23,deck+boxH/2,deck+boxH-.23])metal.box(steel,x0+.079,y,z+s*.062,.144,.074,.038);
    metal.rod(steel,[x0+W*.4,deck+.13,z+s*.073],[x0+W*.4,deck+boxH-.13,z+s*.073],.019);
    metal.box(charcoal,x0+W*.40,deck+.743,z+s*.077,.213,.041,.045);
    for(const y of [.43,.63])metal.box(steel,cx+.213,y,z-s*.043,.55,.053,.126);
    body.box(charcoal,cx-.234,1.727,z-s*.049,.217,.044,.025);
    metal.rod(charcoal,[front-.21,2.55,z-s*.047],[front-.33,2.55,z+s*.117],.022);
    body.box(seal,front-.34,2.37,z+s*.117,.116,.413,.163,.042);
    body.box(0x536773,front-.34,2.38,z+s*.20,.071,.334,.012);
    body.box(charcoal,front+.052,.88,s*.35*W,.063,.211,.427,.026);
    glow.box(0xfaf6e0,front+.09,.881,s*.35*W,.017,.134,.297);
    glow.box(0xfb942d,front+.09,.881,s*(.35*W+.18),.015,.127,.045);
    glow.box(red,x0-.003,deck-.187,z-s*.222,.014,.105,.32);
    body.rod(dark,[front+.049,1.75,z*.15],[front+.049,1.97,z*.5],.014);
    body.rod(dark,[front+.054,1.914,z*.21],[front+.054,2.015,z*.72],.013);
  }
  body.attach(g,coat,'驾驶室与轮罩'); metal.attach(g,alloy,'车厢五金'); glow.attach(g,led,'前后灯组');
}

/** 半径为 1/2 的标准筒体和单元立方体，按批次共用顶点和索引。 */
const cube = tint(new T.BoxGeometry(), 0xffffff);
const roll = tint(new T.CylinderGeometry(.5,.5,1,10), 0xffffff);
const lintel = tint(new T.PlaneGeometry(1,1),0xffffff);
const q0 = new T.Quaternion(), qX = new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),pi/2), vY = new T.Vector3(0,1,0);
class Copies {
  all:T.Matrix4[] = []; colors:number[]=[];
  geo:T.BufferGeometry; mat:T.Material; name:string; shadow:boolean;
  constructor(geo:T.BufferGeometry, mat:T.Material, name:string, shadow=true) { this.geo=geo; this.mat=mat; this.name=name; this.shadow=shadow; }
  place(x:number,y:number,z:number,w:number,h:number,d:number,color=0xffffff,q=q0) {
    if (Math.min(w,h,d)<1e-5) return;
    this.all.push(new T.Matrix4().compose(new T.Vector3(x,y,z),q,new T.Vector3(w,h,d)));
    this.colors.push(color);
  }
  flush(group:T.Object3D) {
    const n=this.all.length;
    if (!n) return;
    const mesh = new T.InstancedMesh(this.geo,this.mat,n);
    mesh.name=this.name; mesh.userData.static=true;
    mesh.castShadow=this.shadow; mesh.receiveShadow=true;
    const c=new T.Color();
    for (let i=0;i<n;i++) {
      mesh.setMatrixAt(i,this.all[i]); mesh.setColorAt(i,c.setHex(this.colors[i]));
    }
    mesh.computeBoundingSphere();
    group.add(mesh);
    this.all=[]; this.colors=[];
  }
}

export class StorageDetail {
  frame = new Copies(cube,coat,'货架框架 · 梁夹与护脚');
  holes = new Copies(lintel,coat,'货架立柱孔位',false);
  rollers = new Copies(roll,alloy,'输送辊筒');
  pins = new Copies(roll,alloy,'柱脚锚栓与连接件',false);
  skids = new Copies(skid,kraft,'库存木托');
  cartons = new Copies(carton,kraft,'库存纸箱');
  cases = new Copies(toteShell,toteFinish,'齐套周转箱');

  /** 立柱的轮廓、底板、排孔、快插梁端及沿货架深度方向的斜撑；不越过巷道线。 */
  post(x:number,y:number,cx:number,h:number,levels:number[],end:boolean) {
    const z=-y, dir=Math.sign(x-cx);
    this.frame.place(x,.025,z,.117,.025,.125,charcoal);
    for(const s of signs)this.pins.place(x+.042*s,.041,z+.044*s,.019,.013,.019,steel);
    this.frame.place(x,h/2,z,.057,h,.065,rail);
    for(const s of signs) this.frame.place(x,h/2,z+s*.029,.07,h,.012,0x376493);
    if (!dir) return;
    const face = new T.Quaternion().setFromAxisAngle(vY,dir*pi/2);
    for (let h0=.10;h0<h-.05;h0+=.070) {
      if(levels.some(l=>h0>l-.079 && h0<l+.002))continue;
      this.holes.place(x+dir*.0295,h0,z,.013,.029,1,0x12263e,face);
    }
    for(const l of levels) {
      this.frame.place(x,l-.037,z,.073,.074,.094,0xc85e22);
      this.pins.place(x+dir*.039,l-.036,z,.014,.006,.014,0xd0c9bf,qX);
    }
    const steps=Math.max(2,Math.round(h/.74)), step=(h-.2)/steps, dx=Math.abs(cx-x)-.05;
    for(let k=0;k<steps;k++) {
      const angle=Math.atan2(dx*(k%2?1:-1),step);
      const q=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),angle);
      this.frame.place((cx+x)/2,.1+step*(k+.5),z,.032,Math.hypot(dx,step),.023,0x8d9da6,q);
    }
    for (const hh of [.09,h-.09]) this.frame.place((cx+x)/2,hh,z,dx,.033,.028,rail);
    if (end) {
      this.frame.place(x,.181,z,.081,.27,.091,amber);
      for(const h0 of [.132,.22])this.frame.place(x,h0,z,.084,.042,.094,seal);
    }
  }

  /** 按原输送面标高生成筒体。顶点在原皮带最高面，箱子不会悬空。 */
  conveyor(a:number,b:number,c:number,d:number,h:number,alongY:boolean,legs=false) {
    const w=c-a, depth=d-b, x=(a+c)/2, z=-(b+d)/2, length=alongY?depth:w, span=alongY?w:depth;
    if (length<.025 || span<.04) return;
    const q=new T.Quaternion().setFromAxisAngle(alongY ? new T.Vector3(0,0,1) : new T.Vector3(1,0,0),pi/2);
    const n=Math.max(1,Math.ceil(length/.078)), ds=length/n, diameter=Math.min(.056,.82*ds);
    for (let i=0;i<n;i++) {
      const offset=-length/2+ds*(i+.5);
      this.rollers.place(x+(alongY?0:offset),h-diameter/2,z+(alongY?offset:0),diameter,span,diameter,i%7?0xbcc8cf:0x83959e,q);
    }
    if (legs) {
      for(const s of signs) {
        const p=z+s*(depth/2+.022);
        this.frame.place(x,h-.065,p,w,.105,.044,0x81909a);
        this.frame.place(x,h-.027,p+s*.022,w,.016,.009,charcoal);
        this.frame.place(x,.22,p,w,.033,.035,0x7e8991);
        const n=Math.max(1,Math.ceil(w/1.5));
        for(let i=0;i<=n;i++) {
          const px=x+(i/n-.5)*(w-.079);
          this.frame.place(px,h*.5-.025,p,.046,h-.082,.043,steel);
          this.frame.place(px,.022,p,.089,.033,.074,dark);
          this.pins.place(px,h-.073,p+s*.027,.018,.013,.018,edge,q);
        }
      }
    }
  }

  /** 静态托盘和实况托盘的父组分开，由原场景的 fgStatic.visible 控制切换。 */
  pallet(a:number,b:number,c:number,d:number,h:number,alongY:boolean,height=.90) {
    const x=(a+c)/2,z=-(b+d)/2,sx=(alongY?d-b:c-a)/1.2,sy=height/.9,sz=alongY?c-a:d-b;
    const q=new T.Quaternion().setFromAxisAngle(vY,alongY?pi/2:0);
    this.skids.place(x,h,z,sx,1,sz,0xffffff,q);
    const matrix=new T.Matrix4(),v=new T.Vector3();
    for(let i=0;i<16;i++){
      v.setFromMatrixPosition(boxMatrix(i,matrix)).multiply(new T.Vector3(sx,sy,sz)).applyQuaternion(q);
      this.cartons.place(x+v.x,h+.14+v.y,z+v.z,sx,sy,sz,[0xfdfdfd,0xffffff,0xeff0ee,0xf7f3eb][(i+Math.abs(Math.floor(x+z)))%4],q);
    }
  }
  tote(a:number,b:number,c:number,d:number,h:number,high:number) {
    this.cases.place((a+c)/2,h,-(b+d)/2,(c-a)/.6,high/.28,(d-b)/.4);
  }
  flush(parent:T.Object3D) {
    for (const copies of [this.frame,this.holes,this.rollers,this.pins,this.skids,this.cartons,this.cases]) copies.flush(parent);
  }
}

export function finishes(mats:Mats) {
  mats.rackU.color.setHex(rail); mats.rackU.roughness=.43; mats.rackU.metalness=.16;
  mats.rackB.color.setHex(0xdc712a); mats.rackB.roughness=.42; mats.rackB.metalness=.12;
  mats.amr.roughness=.38; mats.tote.roughness=.47; mats.carton.roughness=.86;
  mats.belt.color.setHex(0x303639); mats.belt.roughness=.69; mats.belt.metalness=0;
}

// 漫游和离线样片共用一张小型的室内反射贴图。漫反射的主要来源仍为场景灯。
// 以贴图表达高窗和顶灯，只在金属上形成反射，不改变厂房或净空。
const lightMaps = new WeakMap<T.Scene,T.WebGLRenderTarget>();
export function releaseLight(scene:T.Scene) {
  const target=lightMaps.get(scene);
  if(target && scene.environment===target.texture) scene.environment=null;
  target?.dispose();
  lightMaps.delete(scene);
}
export function illumination(renderer:T.WebGLRenderer,scene:T.Scene,sun:T.DirectionalLight) {
  if(lightMaps.has(scene)) return;
  renderer.toneMapping=T.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.07;
  sun.intensity=2.03;
  sun.color.setHex(0xfff1db);
  sun.shadow.bias=-.00022;
  sun.shadow.normalBias=.018;
  if(!renderer.extensions.has('EXT_color_buffer_float')) return;
  const w=512,h=256,data=new Uint16Array(w*h*4);
  for(let j=0;j<h;j++){
    const phi=(j/h-.5)*pi, a=Math.sin(phi), b=Math.cos(phi);
    for(let i=0;i<w;i++){
      const p=(j*w+i)*4, theta=(i/w-.5)*2*pi;
      const ux=b*Math.cos(theta), uz=b*Math.sin(theta);
      const x=ux/Math.max(.01,a), z=uz/Math.max(.01,a);
      const strip=a>.24 && Math.abs(x-Math.round(x/.66)*.66)<.029 && Math.abs(z)<2.8 && Math.abs(z%1.15)>.04;
      const glass=a>.076 && a<.47 && Math.abs(uz)>.55 && Math.abs((ux/uz)%.22)>.022;
      const value=strip?5.6:glass?2.1:a<0?.117:.28;
      data[p]=T.DataUtils.toHalfFloat(value*(glass?.83:1));
      data[p+1]=T.DataUtils.toHalfFloat(value);
      data[p+2]=T.DataUtils.toHalfFloat(value*(glass?1.13:a<0?.87:1.02));
      data[p+3]=T.DataUtils.toHalfFloat(1);
    }
  }
  const texture=new T.DataTexture(data,w,h,T.RGBAFormat,T.HalfFloatType);
  texture.mapping=T.EquirectangularReflectionMapping;
  texture.needsUpdate=true;
  const gen=new T.PMREMGenerator(renderer);
  try {
    const target=gen.fromEquirectangular(texture);
    scene.environment=target.texture;
    scene.environmentIntensity=.51;
    lightMaps.set(scene,target);
  } finally { gen.dispose(); texture.dispose(); }
}

// 混凝土/环氧地面采用可平铺的低对比度色差与施工缝，保留原明暗主题的色调。
export function floorFinish(mats:Mats) {
  const n=512, buf=new Uint8Array(n*n*4);
  let state=8531;
  function noise() { state=(1664525*state+1013904223)>>>0; return state/4294967296-.5; }
  for(let j=0;j<n;j++) for(let i=0;i<n;i++) {
    const k=(j*n+i)*4;
    const vein=2.7*Math.cos(2*pi*(i+2*j)/n)+1.9*Math.sin(2*pi*(i*3-j)/n);
    const v=232+vein+noise()*12-(i===1||j===1?49:0);
    buf[k]=v; buf[k+1]=v+1; buf[k+2]=v+2; buf[k+3]=255;
  }
  const tex=new T.DataTexture(buf,n,n,T.RGBAFormat);
  tex.wrapS=tex.wrapT=T.RepeatWrapping;
  tex.repeat.set(5,9);
  tex.colorSpace=T.SRGBColorSpace;
  tex.generateMipmaps=true;
  tex.minFilter=T.LinearMipmapLinearFilter;
  tex.magFilter=T.LinearFilter;
  tex.anisotropy=4;
  tex.needsUpdate=true;
  for(const mat of [mats.floor1,mats.floor2,mats.zone,mats.zoneW,mats.zoneG,mats.zoneR]){
    mat.map=tex;
    mat.roughness=.57;
    mat.metalness=.02;
    mat.needsUpdate=true;
  }
  return tex;
}

type Station = {x:number;dockLy:number;ux:number;uy:number;shelfH:number;op:number[];id:number};
/** 拣选台局部 x 轴沿机器人到工人的方向。站面、左右箱位及站人中心取自布置图。 */
export function station(parent:T.Object3D,ws:Station,wh:{ox:number;oy:number},th:number) {
  const root=new T.Group();
  root.position.set(ws.x+wh.ox,0,-ws.dockLy-wh.oy);
  root.rotation.y=Math.atan2(ws.uy,ws.ux);
  root.name='拣选工作站 '+ws.id;
  parent.add(root);
  const sx=(ws.op[0]-ws.x)*ws.ux+(ws.op[1]-ws.dockLy)*ws.uy, h=ws.shelfH;
  cached('station/'+[th,h].join('/'),root,o=>{
    const frame=new Kit(), parts=new Kit(), signal=new Kit();
    frame.box(0xd6dad8,1.95,.874,0,.90,.052,th*2,.01);
    frame.box(charcoal,1.95,.828,0,.83,.051,th*2-.043);
    frame.box(0x68757a,2.168,.903,0,.444,.006,.79);
    // 现版三联台中心距 1.10 米。窄台纵向摆放料箱，护栏和显示器收进本台轮廓。
    const edgeZ=Math.min(th-.032,.75), beamZ=edgeZ-.04;
    frame.box(dark,1.20,h-.072,0,.566,.041,beamZ*2);
    for(const s of signs) {
      for (const [u,v,top] of [[.94,edgeZ,1.89],[1.46,beamZ,h-.06],[1.56,th-.06,.822],[2.34,th-.06,.822]]) {
        const c = u===.94 ? red : 0x849097;
        frame.box(c,u,top/2+.017,s*v,.055,top-.034,.054);
        frame.box(dark,u,.021,s*v,.105,.042,.062,.007);
        if(u===.94) signal.box(0x94ddd2,u,top+.006,s*v,.051,.012,.051);
      }
      frame.box(charcoal,1.19,.243,s*beamZ,.565,.058,.044);
      frame.box(0x9babb2,1.19,h-.083,s*(edgeZ-.019),.602,.15,.052);
      frame.box(charcoal,1.95,.246,s*(th-.06),.783,.061,.055);
      frame.box(dark,1.504,h+.027,s*.325,.008,.057,Math.min(.53,th-.17));
      for(let j=0;j<8;j++)parts.wheel(steel,.96+j*.068,h-.024,s*beamZ/2,.024,beamZ-.01,'z',12);
    }
    frame.box(steel,1.48,.555,0,.052,.062,beamZ*2);
    // 支臂、显示器、状态条与纸箱上的热敏签。
    const monitor=Math.max(-.565,.24-th);
    frame.box(charcoal,1.924,1.161,monitor,.044,.526,.041);
    frame.box(charcoal,1.96,1.384,monitor,.085,.032,.042);
    frame.box(seal,1.991,1.38,monitor,.049,.295,.447,.014);
    signal.box(0x264459,2.017,1.38,monitor,.006,.263,.414);
    for(let j=0;j<4;j++) {
      signal.box(j===0?0x5cc5a0:0x8399a8,2.021,1.455-.05*j,monitor,.002,.026,.348);
      signal.box(0x344655,2.023,1.455-.05*j,monitor+.015+.018*j,.002,.028,.017);
    }
    frame.box(0xb28a61,2.207,.969,0,.281,.123,.392);
    frame.box(0xd7ae79,2.207,1.032,0,.038,.004,.39);
    frame.box(0xece9dc,2.257,1.034,-.081,.103,.004,.151);
    for(let j=0;j<13;j++)frame.box(dark,2.263,1.037,-.132+.008*j,.037,.001,j%3===0?.005:.002);
    frame.attach(o,coat,'拣选台与工作架'); parts.attach(o,alloy,'分道辊组'); signal.attach(o,led,'拣选终端');
  });
  const human=new T.Group();
  human.position.x=sx;
  root.add(human);
  const pose=(ws.id%3)-1;
  cached('picker-staff/'+pose,human,o=>{
    const k=new Kit(), denim=0x313e4a, sleeve=0x54606c, hi=0xd86b2d, reflect=0xdfd9b6;
    const oval=(c:number,[x,y,z]:Point,a:number,b:number,d:number,tilt=0) => {
      k.parts.push(tint(new T.SphereGeometry(1,16,12).scale(a,b,d).rotateZ(tilt).translate(x,y,z),c));
    };
    const taper=(c:number,a:Point,b:Point,r:number,t:number) => {
      const v=new T.Vector3(...a), d=new T.Vector3(...b).sub(v), len=d.length();
      const q=new T.Quaternion().setFromUnitVectors(vY,d.normalize());
      const m=v.addScaledVector(d,len/2);
      k.parts.push(tint(new T.CylinderGeometry(t,r,len,14).applyQuaternion(q).translate(m.x,m.y,m.z),c));
    };
    oval(denim,[0,.904,0],.131,.128,.173);
    for(const s of signs) {
      const f=.067*s*(pose || .66), knee:Point=[-.058+f/2,.501,s*.123], ankle:Point=[f,.105,s*.139];
      k.box(seal,f-.055,.039,s*.14,.27,.045,.113,.02);
      oval(dark,[f-.052,.084,s*.14],.135,.061,.059);
      taper(denim,ankle,knee,.065,.075);
      oval(denim,knee,.078,.093,.074);
      taper(denim,knee,[0,.904,s*.081],.074,.092);
      taper(charcoal,[f,.115,s*.139],[f-.007,.146,s*.138],.069,.071);
    }
    // 轻微向前探身，前臂在台面上方，头部向料箱一侧低垂。
    oval(hi,[-.069,1.196,0],.131,.313,.197,.245);
    oval(hi,[-.112,1.352,0],.121,.128,.215,.174);
    for(const y of [1.087,1.166]) {
      const x=-.069-.244*(y-1.196), a=y<1.1?.126:.134, d=y<1.1?.187:.201;
      const tape=new T.CylinderGeometry(1,1,.038,20).scale(a,1,d).rotateZ(.245).translate(x,y,0);
      k.parts.push(tint(tape,reflect));
    }
    for(const s of signs) {
      const shoulder:Point=[-.13,1.361,s*.189],elbow:Point=[-.331+.026*pose*s,1.151,s*.205];
      const cuff:Point=[-.572,1.10+pose*s*.028,s*.122], hand:Point=[-.616,1.075+pose*s*.022,s*.098];
      oval(sleeve,shoulder,.079,.086,.064);
      taper(sleeve,shoulder,elbow,.076,.052);
      oval(sleeve,elbow,.053,.058,.052);
      taper(sleeve,elbow,cuff,.053,.036);
      oval(0xc3cad0,hand,.090,.035,.044,.30);
    }
    taper(denim,[-.12,1.418,0],[-.17,1.516,0],.085,.063);
    oval(0xb58666,[-.187,1.562,0],.096,.126,.088,.4);
    oval(seal,[-.153,1.584,0],.087,.115,.091,.32);
    oval(0xcae0df,[-.236,1.514,0],.067,.061,.088,.29);
    oval(0x2f4350,[-.247,1.569,0],.048,.027,.091,.31);
    for(const side of signs){
      k.rod(dark,[-.251,1.568,side*.081],[-.141,1.603,side*.086],.007);
      k.rod(0xd8ddd6,[-.236,1.512,side*.081],[-.135,1.552,side*.092],.005);
      k.rod(0x394651,[-.095,1.605,side*.085],[-.203,1.453,side*.066],.009);
    }
    oval(0xecefe7,[-.18,1.646,0],.122,.095,.111,.28);
    oval(0xdaddd8,[-.204,1.617,0],.156,.016,.117,.27);
    k.attach(o,kraft,'拣选员');
  });
}

