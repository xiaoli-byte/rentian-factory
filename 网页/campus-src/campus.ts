// 稔田厂区三维：两栋楼放在一个页面里看——外景（三种外墙方案）、各层室内（1F 用仓储系统的场景，2F / 3F 用楼上各层的模型）、
// 设计平面图（轴线、尺寸、房间名和面积）、分层、漫游（1F 经 AGV 连廊、3F 经人行连廊在两栋之间走）。
// 坐标：世界 x 往东、y 往北，three 里是 (x, 高, −y)；26栋原点 (0, −30)、28栋原点 (−2, 30)。
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { layoutJson } from '../../无人仓储系统/server/src/layout/layout';
import { buildStatic, materials, stairParts, stairShowerPort, type Layout } from '../../无人仓储系统/web/src/twin/scene';
import { walkBoxes } from '../../无人仓储系统/web/src/twin/walk';
import { createLive, type Live } from '../demo-src/live';
import { createVLift, setVLiftH1, VLIFT, PAD_KEYS } from './vlift';
import { createOverhead, OH_ROUTES, OH_COLOR } from './overhead';
import { createFitout, fitoutRelease, FIT_COLOR } from './fitout';
import { fitoutParts } from './fitoutModel';
import FIT_ADJ from './fit_adjust.json';
import { createCleanCeiling } from './clean';
import { createStory, type StoryName } from './story';
import { buildVisual, VM_STD, type VFloor, type VisObj } from './visual';
import { buildSiteVis, trimSite, SITE_STD, SITE_LABELS, type SiteVis } from './site_vm';   // 12-04 室外目视化（停车、车行道划线、人行道、访客路线、标牌）
import { firstLang, langChanged, saveLang, setTip } from './bilingual';
import DATA from './campus_data.json';

type Mode = 'bird' | 'plan' | 'walk' | 'layers';
type Lv = '1F' | '2F' | '3F';
type Bld = '26' | '28';
type Box = [number, number, number, number];          // three 坐标 [x0, z0, x1, z1]
interface Room { name: string; name_en: string; rects: number[][]; area: number; need: number | null; dept: string; kind: string; sub: boolean; width?: number;
  note: string; note_en: string; clear?: number;
  wd?: { ns: boolean; a: number[]; c: number[] | null; p: number; w: number; cw: number } }   // 12-02 通道宽度尺寸线（make_campus_data）：ns 南北向横着量 x，a 全宽、c 净宽起止，p 尺寸线位置
// 12-02 产线间距（floors_upper.line_pairs / line_gap，用户「全部都标」）：e 台边、c 椅背（每边 0.6）、n 线边单机处最窄的起止 x，y / ny 标注放的位置，都是世界坐标；w / cw / nw 三个宽度（m）
interface LGap { a: string; b: string; a_en: string; b_en: string; e: number[]; c: number[]; y: number; n: number[] | null; ny: number | null;
  by: string[] | null; by_en: string[] | null; w: number; cw: number; nw: number }
interface FloorInfo { title: string; title_en: string; sub: string; sub_en: string; rooms: Room[]; lgaps?: LGap[] }
const D = DATA as unknown as {
  levels: Record<Lv, number>; blevels?: Record<Bld, Record<Lv, number>>; axes: { x: number[]; y: number[] }; baxes?: Record<Bld, { x: number[]; y: number[] }>; floors: Record<string, FloorInfo>;
  buildings: Record<Bld, { name: string; name_en: string; origin: [number, number] }>;
  links: Record<string, { name: string; name_en: string; rects: number[][]; note: string; note_en: string }>;
  lobbies: Record<Bld, [number, number]>;
  vis?: Record<string, VFloor>;                        // 11-27 目视化：楼上各层产线台、门、风淋入口（make_campus_data.py）
};
const LVS: Lv[] = ['1F', '2F', '3F'];
const BLDS: Bld[] = ['26', '28'];
const ORG = (b: Bld) => D.buildings[b].origin;
const GAP = 9;                                         // 分层：每层再往上抬 9 m
const R = 0.3;
// 11-28 漫游改第三人称：人按中国成年男性平均身高 1.70 m（18~44 岁男性 169.7 cm，《中国居民营养与慢性病状况报告（2020）》），肩宽约 0.40 m
const PERSON_H = 1.70;
const TP_DIST = 3.0, TP_FOV = 58, ORBIT_FOV = 42;      // 镜头在人身后 3 m，室内视野放宽一点
const DEPT: Record<string, string> = { 生产部: '#c4e4be', 品质部: '#f7e49c', PE部: '#dac8ee', PMC: '#b2ded8', 大货采购: '#f2ccda', 法规部: '#e4d2ba', 人力资源部: '#f2beb8', 公共: '#d6d8da' };
const $ = <T extends HTMLElement = HTMLElement>(s: string) => document.querySelector(s) as T;
const clamp = THREE.MathUtils.clamp;

// ---------------------------------------------------------------- 状态
let mode: Mode = 'bird', floor: 'all' | Lv = 'all', bld: 'both' | Bld = 'both', scheme = 'eco';
let demo = false, live: Live | null = null, hudT = 0;     // 演示模式（见下面 setDemo）
const show = { labels: true, dims: true, vis: true, fit: false, ph: false, ceil: false };   // 12-03 用户：灯 / 空调、占位框、洁净吊顶默认不展示   // ceil：12-02 26栋1F 洁净吊顶（./clean.ts）     // vis：目视化（11-27，./visual.ts）；fit：装修公司的灯、空调（11-30，./fitout.ts）；ph：设备尺寸表的占位框（12-01）
const phObjs: THREE.Object3D[] = [];                                           // 楼上各层模型里的 <楼层>_设备占位
// 中英文（11-03：要中英双语）：模板里的静态文字写两份；这里的文字走 tr()，切换时重画标签、左栏、提示（平面图每帧重画）。
// 默认英文（11-04）；链接带 #zh 或上次选了中文就用中文。厂区三维页和监控页打包时把下面两行换成 firstLang()（./bilingual.ts，按地区定默认语言）。
let LANG: 'zh' | 'en' = location.hash === '#zh' ? 'zh' : 'en';
try { if (location.hash !== '#en' && localStorage.getItem('rt-lang') === 'zh') LANG = 'zh'; } catch { /* 隐私模式读不了，用默认 */ }
const tr = (zh: string, en: string) => (LANG === 'en' ? en : zh);
const DEPT_EN: Record<string, string> = { 生产部: 'Production', 品质部: 'Quality', PE部: 'PE', PMC: 'PMC', 大货采购: 'Purchasing', 法规部: 'Regulatory', 人力资源部: 'HR', 公共: 'Shared' };
const rn = (r: Room) => (LANG === 'en' ? r.name_en || r.name : r.name);
const bn = (b: Bld) => (LANG === 'en' ? D.buildings[b].name_en : D.buildings[b].name);
const curLv = (): Lv => (floor === 'all' ? '1F' : floor);
/** 楼面标高：11-17 起按栋（实测层高，26栋 2F 5.47 / 28栋 5.36 等）；不给楼就用通用的 */
const LVB = (lv: Lv, b?: Bld) => (b && D.blevels?.[b]?.[lv]) ?? D.levels[lv];
const bAtZ = (z: number): Bld => (z < -25 ? '28' : '26');           // three 的 z = −世界 y：28栋在 y 30 以北
const lift = (lv: Lv, b?: Bld) => LVB(lv, b) + (mode === 'layers' ? LVS.indexOf(lv) * GAP : 0);

// ---------------------------------------------------------------- 渲染器、相机、灯光
const stage = $('#stage');
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, logarithmicDepthBuffer: true });   // 场地里地面 / 路 / 草地只差 1~2 cm，远看时普通深度精度不够会频闪
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
// 11-27 阴影不再每帧重画：4096 阴影图 + 750 多个投影件，集显上每帧约 19 ms（整帧 28.7 ms）。太阳和阴影相机是固定的，转镜头阴影不变，
// 所以只在场景变了（apply / 开关演示 / 点按钮、按键之后几帧）时重画；演示时机器人、料箱在动，每 0.25 s 重画一次
renderer.shadowMap.autoUpdate = false;
let shadowDirty = 3, shadowT = 0;
const markShadow = () => { shadowDirty = Math.max(shadowDirty, 3); };
document.addEventListener('click', markShadow, true);
document.addEventListener('keydown', markShadow, true);
renderer.localClippingEnabled = true;              // 看室内时两栋外壳按高度切开（见 loadExt、apply）
renderer.setClearColor(0x000000, 0);
stage.prepend(renderer.domElement);
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(42, 1, 0.1, 1500);
const ocam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 800);
ocam.up.set(0, 0, -1);                                 // 平面图北朝上（世界 −z）
const orbit = new OrbitControls(cam, renderer.domElement);
orbit.enableDamping = true; orbit.dampingFactor = 0.08; orbit.maxPolarAngle = Math.PI * 0.495; orbit.maxDistance = 420; orbit.minDistance = 2;
scene.add(new THREE.HemisphereLight(0xffffff, 0x9aa39f, 1.8));
const sun = new THREE.DirectionalLight(0xffffff, 2.3);
sun.position.set(-50, 110, 70); sun.target.position.set(12, 0, -25);
sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03;
Object.assign(sun.shadow.camera, { left: -95, right: 95, top: 95, bottom: -95, near: 10, far: 400 });
scene.add(sun, sun.target);

// ---------------------------------------------------------------- 载入模型（Artifact 的 CSP 不许 fetch data:，自己把内嵌 glTF 拼成 GLB）
async function fetchGlb(url: string) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
  const gltf = await res.json();
  const uri: string = gltf.buffers[0].uri;
  const b64 = atob(uri.slice(uri.indexOf(',') + 1));
  const bin = new Uint8Array(b64.length);
  for (let i = 0; i < b64.length; i++) bin[i] = b64.charCodeAt(i);
  delete gltf.buffers[0].uri;
  const pad4 = (n: number) => (n + 3) & ~3;
  const json = new TextEncoder().encode(JSON.stringify(gltf));
  const jLen = pad4(json.length), bLen = pad4(bin.length);
  const out = new Uint8Array(12 + 8 + jLen + 8 + bLen);
  const dv = new DataView(out.buffer);
  dv.setUint32(0, 0x46546c67, true); dv.setUint32(4, 2, true); dv.setUint32(8, out.length, true);
  dv.setUint32(12, jLen, true); dv.setUint32(16, 0x4e4f534a, true);
  out.fill(0x20, 20, 20 + jLen); out.set(json, 20);
  dv.setUint32(20 + jLen, bLen, true); dv.setUint32(24 + jLen, 0x004e4942, true);
  out.set(bin, 28 + jLen);
  return out.buffer;
}
const loader = new GLTFLoader();
const parse = (buf: ArrayBuffer) => new Promise<THREE.Group>((ok, bad) => loader.parse(buf, '', (g) => ok(g.scene), bad));
// 12-03 用户「先把门都给我打开」：楼上模型里的门是关着建的（每层一个「…_门扇」物体，按材质分片：门扇 / 门框 / 拉手 / 门上墙 / 卷帘）。
// 载入时把门扇绕门轴转开（双开门两扇各绕外侧门轴、朝同一边开）；拉手跟着所在的门扇转；卷帘门卷到门头。
// 12-03 晚 用户「为什么会有这些穿模」，两处改：
//  1. 「…_门扇」载入后是一个组 + 按材质分的几块子网格，子网格名字也带「门扇」，原来遍历到子网格又转一次 → 门扇转了 180°、飘在门前。现在只处理最外层那个。
//  2. 原来一律朝北 / 朝东开，不管门后是墙、柱还是设备 → 按门后实际空间挑开法：本层别的模型（墙、柱、楼梯、产线设备、家具；地面、字、占位框不算）
//     离地 0.05–2.1 m 的三角形画进 5 cm 栅格；单扇门试 2 个开向 × 2 头门轴，双开门试 2 个开向，门扇每转 3° 查一次扫过的格子，
//     取开得最大的（都能开到 90° 时优先原来的朝北 / 朝东、门轴在小坐标那头）；开不到 90° 的开到碰上为止，记在 root.userData.doorLog。
//     开好的门扇也画进栅格，后面的门不和它叠。开向是示意，不代表实际开向。
// 12-16 用户「小的房间应该要往外面开门吧，不然太挤了」：模型里定了开向的门（门扇材质名带「开向东 / 南 / 西 / 北」，
//     build_floors_upper.DOOR_SWING_FIXED：28栋2F、26栋3F 老化房角上两间小房的门，开向老化房）只试那一边（两头门轴都试），不换边；记 doorLog.fix。
const DOOR_Y0 = 0.05, DOOR_Y1 = 2.1, DOOR_CELL = 0.05, DOOR_STEP = 3;
type DoorLog = { lx: number; ly: number; w: number; pair: boolean; deg: number; moved: boolean; tries: string[]; fix?: string };
type FixedSwing = { x: number; y: number; swing: string };
function openDoorLeaves(root: THREE.Object3D, fixed: FixedSwing[] = []) {
  const groups: THREE.Object3D[] = [];
  root.traverse((o) => { if (/门扇/.test(o.name) && !o.userData.doorsOpen && !/门扇/.test(o.parent?.name || '')) groups.push(o); });
  if (!groups.length) return;
  root.updateMatrixWorld(true);
  const log: DoorLog[] = root.userData.doorLog ??= [];
  for (const grp of groups) {
    const meshes: THREE.Mesh[] = [];
    grp.traverse((o) => { if ((o as THREE.Mesh).isMesh) meshes.push(o as THREE.Mesh); });
    if (!meshes.length) continue;
    grp.userData.doorsOpen = true;
    // ---- 障碍栅格（门扇网格自己的坐标系，y 向上）
    const inv = meshes[0].matrixWorld.clone().invert(), v3 = new THREE.Vector3();
    const tris: { a: Float32Array; idx: THREE.BufferAttribute | null; n: number; name: string }[] = [];
    let gx0 = Infinity, gz0 = Infinity, gx1 = -Infinity, gz1 = -Infinity;
    root.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh || meshes.includes(m)) return;
      if (/门扇|地面|设备占位|连廊门/.test(o.name) || /门扇|设备占位/.test(o.parent?.name || '') || /^字_/.test(o.name) || /^字_/.test(o.parent?.name || '')) return;
      const pos = m.geometry.attributes.position as THREE.BufferAttribute;
      if (!pos) return;
      const M = inv.clone().multiply(m.matrixWorld), a = new Float32Array(pos.count * 3);
      for (let i = 0; i < pos.count; i++) {
        v3.fromBufferAttribute(pos, i).applyMatrix4(M);
        a[i * 3] = v3.x; a[i * 3 + 1] = v3.y; a[i * 3 + 2] = v3.z;
        gx0 = Math.min(gx0, v3.x); gx1 = Math.max(gx1, v3.x); gz0 = Math.min(gz0, v3.z); gz1 = Math.max(gz1, v3.z);
      }
      tris.push({ a, idx: m.geometry.index, n: m.geometry.index ? m.geometry.index.count : pos.count, name: `${o.parent?.name || ''}/${o.name}` });
    });
    const nx = Math.max(1, Math.ceil((gx1 - gx0) / DOOR_CELL) + 1), nz = Math.max(1, Math.ceil((gz1 - gz0) / DOOR_CELL) + 1);
    const occ = new Uint16Array(nx * nz);   // 0 = 空；1… = 哪个物体（tris 序号 + 1）；0xffff = 已开好的门扇
    const ci = (x: number) => Math.floor((x - gx0) / DOOR_CELL), cj = (z: number) => Math.floor((z - gz0) / DOOR_CELL);
    for (const [ti, t] of tris.entries()) {
      for (let k = 0; k + 2 < t.n; k += 3) {
        const i0 = t.idx ? t.idx.getX(k) : k, i1 = t.idx ? t.idx.getX(k + 1) : k + 1, i2 = t.idx ? t.idx.getX(k + 2) : k + 2;
        const y0 = Math.min(t.a[i0 * 3 + 1], t.a[i1 * 3 + 1], t.a[i2 * 3 + 1]), y1 = Math.max(t.a[i0 * 3 + 1], t.a[i1 * 3 + 1], t.a[i2 * 3 + 1]);
        if (y1 < DOOR_Y0 || y0 > DOOR_Y1) continue;
        const xa = Math.min(t.a[i0 * 3], t.a[i1 * 3], t.a[i2 * 3]), xb = Math.max(t.a[i0 * 3], t.a[i1 * 3], t.a[i2 * 3]);
        const za = Math.min(t.a[i0 * 3 + 2], t.a[i1 * 3 + 2], t.a[i2 * 3 + 2]), zb = Math.max(t.a[i0 * 3 + 2], t.a[i1 * 3 + 2], t.a[i2 * 3 + 2]);
        for (let j = cj(za); j <= cj(zb); j++) for (let i = ci(xa); i <= ci(xb); i++) occ[j * nx + i] = ti + 1;
      }
    }
    let hit = '';   // 最近一次碰上的东西（记进 doorLog，查是谁挡的门）
    const blocked = (x: number, z: number) => {
      const i = ci(x), j = cj(z);
      if (i < 0 || j < 0 || i >= nx || j >= nz) { hit = '楼外'; return true; }
      const o = occ[j * nx + i];
      if (o) hit = o === 0xffff ? '另一扇门' : tris[o - 1].name;
      return o !== 0;
    };
    type Part = { m: THREE.Mesh; vs: number[]; b: number[] };   // 一个盒子：顶点序号、包围盒 [x0, y0, z0, x1, y1, z1]
    const parts = (m: THREE.Mesh): Part[] => {
      const pos = m.geometry.attributes.position as THREE.BufferAttribute, idx = m.geometry.index, n = pos.count;
      const par = Array.from({ length: n }, (_, i) => i);
      const find = (i: number): number => { while (par[i] !== i) { par[i] = par[par[i]]; i = par[i]; } return i; };
      const uni = (a: number, c: number) => { par[find(a)] = find(c); };
      const key = new Map<string, number>();
      for (let i = 0; i < n; i++) {
        const k = `${pos.getX(i).toFixed(3)},${pos.getY(i).toFixed(3)},${pos.getZ(i).toFixed(3)}`, j = key.get(k);
        if (j == null) key.set(k, i); else uni(i, j);
      }
      const tn = idx ? idx.count : n;
      for (let i = 0; i + 2 < tn; i += 3) { const a = idx ? idx.getX(i) : i, c = idx ? idx.getX(i + 1) : i + 1, d = idx ? idx.getX(i + 2) : i + 2; uni(a, c); uni(a, d); }
      const by = new Map<number, Part>();
      for (let i = 0; i < n; i++) {
        const r = find(i);
        let p = by.get(r);
        if (!p) by.set(r, p = { m, vs: [], b: [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity] });
        p.vs.push(i);
        const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
        p.b = [Math.min(p.b[0], x), Math.min(p.b[1], y), Math.min(p.b[2], z), Math.max(p.b[3], x), Math.max(p.b[4], y), Math.max(p.b[5], z)];
      }
      return [...by.values()];
    };
    const matName = (m: THREE.Mesh) => ((Array.isArray(m.material) ? m.material[0] : m.material) as THREE.Material)?.name || '';
    // ---- 门扇：一扇一个盒子。e = 沿墙方向，nv = 墙的法线（都是 [x, z]）
    type Leaf = Part & { ax: boolean; at: number; a0: number; a1: number; tt: number; hs: Part[] };
    const leaves: Leaf[] = [];
    for (const m of meshes.filter((q) => /实体门|玻璃门/.test(matName(q)))) for (const p of parts(m)) {
      const ax = p.b[3] - p.b[0] > p.b[5] - p.b[2];   // 门扇沿 x（东西向的墙）还是沿 z
      leaves.push({ ...p, ax, at: ax ? (p.b[2] + p.b[5]) / 2 : (p.b[0] + p.b[3]) / 2, a0: ax ? p.b[0] : p.b[2], a1: ax ? p.b[3] : p.b[5], tt: ax ? p.b[5] - p.b[2] : p.b[3] - p.b[0], hs: [] });
    }
    for (const h of meshes.filter((q) => /拉手/.test(matName(q))).flatMap(parts)) {   // 拉手归最近的门扇（门扇还没动）
      const cx = (h.b[0] + h.b[3]) / 2, cz = (h.b[2] + h.b[5]) / 2;
      let best: Leaf | null = null, bd = 0.12;
      for (const l of leaves) {
        const d = Math.max(l.b[0] - cx, cx - l.b[3], 0) + Math.max(l.b[2] - cz, cz - l.b[5], 0);
        if (d <= bd) { bd = d; best = l; }
      }
      best?.hs.push(h);
    }
    leaves.sort((p, q) => Number(p.ax) - Number(q.ax) || Math.round(p.at * 50) - Math.round(q.at * 50) || p.a0 - q.a0);
    const units: Leaf[][] = [];
    for (let i = 0; i < leaves.length; i++) {
      const p = leaves[i], q = leaves[i + 1];
      const pair = !!q && q.ax === p.ax && Math.abs(q.at - p.at) < 0.03 && q.a0 - p.a1 < 0.08 && q.a0 - p.a1 > -0.01;
      units.push(pair ? [p, q!] : [p]);
      if (pair) i++;
    }
    // 门扇转 deg 度后的位置：hinge 头（0 = a0、1 = a1），side = 往法线正 / 负那边开。门轴在门扇靠门框那条棱的开门一侧
    const frameOf = (l: Leaf, end: number, side: number) => {
      const e = l.ax ? [1, 0] : [0, 1], nv = l.ax ? [0, 1] : [1, 0];
      const u = end ? [-e[0], -e[1]] : e, n = [nv[0] * side, nv[1] * side];
      const h = end ? l.a1 : l.a0, t2 = l.tt / 2;
      const H = l.ax ? [h, l.at] : [l.at, h];
      return { u, n, P: [H[0] + (u[0] + n[0]) * t2, H[1] + (u[1] + n[1]) * t2], w: l.a1 - l.a0, nv };
    };
    const rot = (F: ReturnType<typeof frameOf>, deg: number, dx: number, dz: number) => {   // 相对门轴的 (dx, dz) 转 deg 度（u 转向 n）
      const c = Math.cos(deg * Math.PI / 180), s = Math.sin(deg * Math.PI / 180);
      const du = dx * F.u[0] + dz * F.u[1], dn = dx * F.n[0] + dz * F.n[1];
      const ru = du * c - dn * s, rn = du * s + dn * c;
      return [ru * F.u[0] + rn * F.n[0], ru * F.u[1] + rn * F.n[1]];
    };
    const leafPts = (l: Leaf, F: ReturnType<typeof frameOf>, deg: number, from = 0.1) => {   // 转开后门扇上的采样点（两个面）
      const pts: number[][] = [], t2 = l.tt / 2;
      for (let s = from; s <= F.w + 1e-6; s += 0.025) for (const t of [-t2, t2]) {
        const [dx, dz] = rot(F, deg, (s - t2) * F.u[0] + (t - t2) * F.n[0], (s - t2) * F.u[1] + (t - t2) * F.n[1]);
        pts.push([F.P[0] + dx, F.P[1] + dz]);
      }
      return pts;
    };
    let why = '';   // 开不到 90° 时碰上的东西和位置（局部 lx / ly）
    const freeDeg = (l: Leaf, end: number, side: number) => {   // 从关着转到碰上之前最大能开多少度（≤ 90）
      const F = frameOf(l, end, side);
      for (let d = DOOR_STEP; d <= 90; d += DOOR_STEP) {
        for (const [x, z] of leafPts(l, F, d)) {
          const off = l.ax ? Math.abs(z - l.at) : Math.abs(x - l.at);   // 还在门洞里（离墙中线 < 8 cm）的点不查：那是门框、墙头
          if (off >= 0.08 && blocked(x, z)) { why = `${hit} @ ${x.toFixed(2)}, ${(-z).toFixed(2)}`; return d - DOOR_STEP; }
        }
      }
      return 90;
    };
    const turn = (p: Part, F: ReturnType<typeof frameOf>, deg: number) => {
      const pos = p.m.geometry.attributes.position as THREE.BufferAttribute, nor = p.m.geometry.attributes.normal as THREE.BufferAttribute | undefined;
      for (const i of p.vs) {
        const [dx, dz] = rot(F, deg, pos.getX(i) - F.P[0], pos.getZ(i) - F.P[1]);
        pos.setX(i, F.P[0] + dx); pos.setZ(i, F.P[1] + dz);
        if (nor) { const [nx2, nz2] = rot(F, deg, nor.getX(i), nor.getZ(i)); nor.setX(i, nx2); nor.setZ(i, nz2); }
      }
      pos.needsUpdate = true; if (nor) nor.needsUpdate = true;
    };
    for (const un of units) {
      const ax = un[0].ax, defSide = ax ? -1 : 1;     // 原来的开法：东西向的墙往北（-z），南北向的墙往东（+x），门轴在小坐标那头
      let cands: { side: number; ends: number[] }[] = un.length === 2
        ? [{ side: defSide, ends: [0, 1] }, { side: -defSide, ends: [0, 1] }]
        : [{ side: defSide, ends: [0] }, { side: defSide, ends: [1] }, { side: -defSide, ends: [0] }, { side: -defSide, ends: [1] }];
      // 模型里定了开向（局部 +x = 东、+z = 南，ly = −z）：只留那一边
      // 楼层布置图指定的开向也用于已有模型，避免旧模型自动把相邻两门都转进包装车间。
      const l0 = un[0], l1 = un[un.length - 1], mid = (l0.a0 + l1.a1) / 2;
      const x = ax ? mid : l0.at, y = -(ax ? l0.at : mid);
      const fix = fixed.find((d) => Math.hypot(d.x - x, d.y - y) < 0.06)?.swing
        ?? un.map((l) => /开向([东南西北])/.exec(matName(l.m))?.[1]).find(Boolean);
      const fixSide = fix && (ax ? '南北' : '东西').includes(fix) ? ({ 南: 1, 北: -1, 东: 1, 西: -1 } as Record<string, number>)[fix] : 0;
      if (fixSide) cands = cands.filter((c) => c.side === fixSide);
      let best = cands[0], bestDeg = -1, bestEach: number[] = [];
      const tries: string[] = [];
      for (const c of cands) {
        const each = un.map((l, k) => freeDeg(l, c.ends[k], c.side)), deg = Math.min(...each);
        if (deg < 90) tries.push(`开向 ${c.side} 门轴 ${c.ends.join('')}：${deg}°，${why}`);
        if (deg > bestDeg) { best = c; bestDeg = deg; bestEach = each; }
        if (deg >= 90) break;
      }
      un.forEach((l, k) => {
        const F = frameOf(l, best.ends[k], best.side), deg = Math.max(bestEach[k], 0);
        turn(l, F, deg);
        for (const h of l.hs) turn(h, F, deg);
        for (const [x, z] of leafPts(l, F, deg, 0)) {   // 开好的门扇画进栅格（加宽一格）
          for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
            const i = ci(x) + di, j = cj(z) + dj;
            if (i >= 0 && j >= 0 && i < nx && j < nz) occ[j * nx + i] = 0xffff;
          }
        }
      });
      log.push({ lx: +x.toFixed(2), ly: +y.toFixed(2), w: +(l1.a1 - l0.a0).toFixed(2), pair: un.length === 2, deg: bestDeg, moved: best !== cands[0], tries, ...(fix ? { fix } : {}) });
    }
    for (const m of meshes.filter((q) => /卷帘/.test(matName(q)))) {   // 卷帘门：帘子卷到门头，只留最上面 0.3 m
      const pos = m.geometry.attributes.position as THREE.BufferAttribute;
      for (const p of parts(m)) { const [y0, y1] = [p.b[1], p.b[4]]; if (y1 - y0 > 0.5) for (const i of p.vs) pos.setY(i, y1 - 0.3 + ((pos.getY(i) - y0) / (y1 - y0)) * 0.3); }
      pos.needsUpdate = true;
    }
    for (const m of meshes) { m.geometry.computeBoundingBox(); m.geometry.computeBoundingSphere(); }
  }
}
function prep(root: THREE.Object3D, texts?: THREE.Object3D[]) {
  if(!fitoutRelease) openDoorLeaves(root, root.userData.fixedSwings);   // 12-03 门扇转开
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    if (/^字_/.test(o.name) || /^字_/.test(o.parent?.name || '')) {
      (m.material as THREE.Material).side = THREE.FrontSide;   // 字只从上面看得见，漫游时头顶的字不反着显示
      m.userData.en = /^字_en_/.test(o.name) || /^字_en_/.test(o.parent?.name || '');   // 模型里每段字中英各一份
      texts?.push(m);
      return;
    }
    m.castShadow = true; m.receiveShadow = true;
    const mt = m.material as THREE.Material;
    if (mt && mt.transparent) { mt.depthWrite = false; m.castShadow = false; }
  });
}

// 外景：厂区模型（场地 + 两栋外壳），三种外墙方案按需载入；看室内时藏楼名字、标识，场地留着。
// 11-17：1F 场景不再画自己 27 × 50 的外墙、柱子（scene.ts shell: false），1F 的外墙、柱子就是这里两栋外壳的下半截——
// 看室内时外壳不整栋藏，按高度切开：只看 1F 或分层时切在 1F 梁底以下（俯视看得见室内），上面还摆着 2F / 3F 时切到 2F 楼板底，接上楼上各层模型
const CUT_1F = 4.5;                                 // 厂区模型 1F 最低梁底：26栋 4.67、28栋 4.56
const cutPlane: Record<Bld, THREE.Plane> = { '26': new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e5), '28': new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e5) };
const isBody = (o: THREE.Object3D) => /^(1栋|2栋)_/.test(o.name);    // 模型 1栋 = 26栋，2栋 = 28栋
const ext: Record<string, Promise<{ root: THREE.Group; shells: THREE.Object3D[] }>> = {};
/**
 * 12-04 用户「这一块是有通道的，你直接做成了方块」：1F 四个楼梯间改按实测格局画（scene.ts，L.STAIRS1F）以后，厂区外壳模型里
 * build_campus.py 按示意画的 1F 楼梯（两跑都从西头起）和楼梯间内墙（门洞在东头 lx 7.0–8.6）会露出来、和实测对不上（以前被实心块盖着）
 * → 载入时把这几个楼梯间范围里、1F 那一截（最低点在 1F 剖切高度以下）的「楼梯」「室内墙」三角面删掉。贴外墙那一边留 0.1 m，不碰外墙内皮。
 */
function stripShellStairs(root: THREE.Object3D) {
  const boxes = (L.STAIRS1F ?? []).map((s) => {
    const p = stairParts(s), o = s.b === '26' ? L.B26 : L.WH, extS = Math.abs(p.y0 - (o.oy + 0.2)) < 0.3;   // 南边贴外墙（西南楼梯）还是北边贴外墙（西北楼梯）
    return [o.ox + 0.45, extS ? p.y0 + 0.1 : p.y0 - 0.3, s.land1 + 0.1, extS ? p.y1 + 0.3 : p.y1 - 0.1];
  });
  if (!boxes.length) return;
  root.updateMatrixWorld(true);
  const v = new THREE.Vector3();
  for (const body of root.children.filter(isBody)) body.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || Array.isArray(m.material) || !/^网页_(楼梯(\.|$)|室内墙)/.test(m.material.name)) return;   // 不动「楼梯塔」外墙涂料
    const g = m.geometry, pos = g.attributes.position, idx = g.index, n = idx ? idx.count : pos.count, keep: number[] = [];
    for (let t = 0; t + 2 < n; t += 3) {
      let cx = 0, cy = 0, zmin = 1e9;
      for (let j = 0; j < 3; j++) { v.fromBufferAttribute(pos, idx ? idx.getX(t + j) : t + j).applyMatrix4(m.matrixWorld); cx += v.x / 3; cy -= v.z / 3; zmin = Math.min(zmin, v.y); }
      if (zmin < CUT_1F && boxes.some((b) => cx > b[0] && cx < b[2] && cy > b[1] && cy < b[3])) continue;
      for (let j = 0; j < 3; j++) keep.push(idx ? idx.getX(t + j) : t + j);
    }
    if (keep.length < n) g.setIndex(keep);
  });
}
function loadExt(k: string) {
  ext[k] ??= fetchGlb(`model/${k}.json`).then(parse).then((root) => {
    prep(root);
    stripShellStairs(root);
    root.userData.oldPark = trimSite(root);   // 12-04 室外目视化：旧停车线、翻新方案 26栋西墙花带（开目视化时藏）；28栋西墙花池北头收到收货卷帘门南边
    const shells = root.children.filter((o) => isBody(o) || /^字_[12]栋|^标识_/.test(o.name));
    for (const s of shells.filter(isBody)) {        // 材质和场地共用，复制一份再挂切面（切掉的楼上也不投影子）
      const pl = cutPlane[/^1栋/.test(s.name) ? '26' : '28'];
      const cut = (mt: THREE.Material) => { const c = mt.clone(); c.clippingPlanes = [pl]; c.clipShadows = true; return c; };
      s.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.material = Array.isArray(m.material) ? m.material.map(cut) : cut(m.material); });
    }
    root.visible = false;
    scene.add(root);
    return { root, shells };
  });
  return ext[k];
}

// 1F：仓储系统的场景（两栋首层 + AGV 连廊），地面和院墙用厂区模型的
const L = Object.assign(layoutJson(),fitoutRelease?.layout) as unknown as Layout;
// 首层墙体和门用实时仓储布局，电池仓门凹的面积、选区与通道标注也须取同一版。
{
  const [ox, oy] = ORG('28');
  const rooms = D.floors['28-1F'].rooms;
  const personnel = L.ROOMS28.find(r => r.name === '电子仓防静电房')?.doors?.find(d => d[0] === d[2]);
  for (const source of L.ROOMS28) {
    if (source.name !== '电池仓' && source.name !== '电池仓通道') continue;
    const room = rooms.find(r => r.name === source.name);
    if (!room) continue;
    room.rects = source.rects.map(([x0, y0, x1, y1]) => [x0 + ox, y0 + oy, x1 + ox, y1 + oy]);
    room.area = source.area ?? room.area;
    if (room.name === '电池仓') {
      room.note = source.note ?? room.note;
      room.note_en = 'Recessed double-leaf Class A fire door opening into the aisle. Keep 2 m clear with both doors fully open, including hardware. Fire separation requires design review.';
    } else if (personnel) {
      const [, y0, x1, y1] = room.rects[0];
      const low = oy + personnel[1] + 0.25; // 与建施图一致，从人员门轴退 250 mm 留出门板、五金和安装余量
      room.width = +(y1 - y0).toFixed(3);
      room.clear = 2;
      room.wd = { ns: false, a: [y0, y1], c: [low, low + 2], p: x1 - 0.6, w: room.width, cw: room.clear };
      room.note = '两门全开后保留 2 m 净通道，门框及五金安装后复测。';
      room.note_en = 'Keep a 2 m clear aisle with both doors fully open. Verify after installing the frames and hardware.';
    }
  }
}
const f1 = new THREE.Group();
const mats1 = materials();
const { cells: cells1, fgStatic, cranes: cranes1 } = buildStatic(f1 as unknown as THREE.Scene, L, mats1, { site: false, shell: false, fitted: !!fitoutRelease });   // 12-02 cranes1：26栋 行车桥架（换模演示会动）
f1.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
f1.visible = false;
scene.add(f1);

// 2F / 3F：楼上各层模型（局部坐标），放到世界里；28栋 3F 的连廊和 26栋 3F 的是同一座，藏一份
const floorParts = new Map<string,ReturnType<typeof fitoutParts>>();
const firstFloors = new Map<Bld,Promise<THREE.Group>>();
function loadFirst(b:Bld){
  const k=b+'-1F';
  if(!firstFloors.has(b)) firstFloors.set(b,fetchGlb('floors/'+k+'.json').then(parse).then(root=>{
    const [ox,oy]=ORG(b);
    floorParts.set(k,fitoutParts(root,true));
    prep(root);
    root.position.set(ox,0,-oy);
    f1.add(root);
    return root;
  }).catch(err=>{firstFloors.delete(b);throw err;}));
  return firstFloors.get(b)!;
}
// 漫游时按实际层高显示顶面。剖切保留门窗和回风柱，机电与吊顶可单独开启。
let lastLayers='';
const optionalTracks:THREE.Object3D[]=[];
function fittedView(c:THREE.Camera) {
  if(!fitoutRelease)return;
  const doc=document.body.classList.contains('doc'), shot=document.body.dataset.shot;
  const conceptual=story.active||doc&&['rail26','rail28','oht'].includes(shot||'');
  const mask=[...floorParts.keys()].map(k=>{
    const b=k.slice(0,2) as Bld,lv=k.slice(3) as Lv;
    const eye=c.position.y-lift(lv,b);
    return (mode==='walk'||doc)&&eye>0&&eye<fitoutRelease.floors[k].slab;
  });
  const signature=[floorParts.size,show.ceil,show.fit,mode,conceptual,doc,...mask].join('/');
  if(signature===lastLayers)return;
  lastLayers=signature;
  for(const item of optionalTracks)item.visible=conceptual;
  let i=0;
  for(const group of floorParts.values()){
    const interior=mask[i++];
    group.set({top:interior&&!conceptual,ceiling:!conceptual&&(show.ceil||interior),
      fixtures:show.fit||show.ceil||interior,mep:!conceptual&&(show.fit||interior),
      equipment:true,angle:mode==='walk'||story.active?90:0});
  }
  markShadow();
}
const upTexts: THREE.Object3D[] = [];
const ups: Record<string, Promise<THREE.Group>> = {};
// 11-30 装修图层（灯、空调），挂在楼上各层模型上；空调照原图（凯颜自行定做）
const fit = createFitout((k, x, y) => (FIT_ADJ as Record<string, Record<string, number[]>>)[k]?.[`${x.toFixed(2)},${y.toFixed(2)}`] ?? null);   // 12-02 26栋1F 洁净吊顶：灯按「行车对装修的调整清单」改吸顶洁净灯（灯面在吊顶底面）、个别挪开送风口（fit_adjust.json）
fit.setVisible(show.fit);   // 12-03 默认关（createFitout 里 on 初值是 true）
function loadUp(b: Bld, lv: Lv) {
  const k = `${b}-${lv}`;
  ups[k] ??= fetchGlb(`floors/${k}.json`).then(parse).then((root) => {
    const texts: THREE.Object3D[] = [];
    const [ox, oy] = ORG(b);
    root.userData.fixedSwings = (D.vis?.[k]?.doors ?? []).flatMap(({ s, swing }) => swing
      ? [{ x: (s[0] + s[2]) / 2 - ox, y: (s[1] + s[3]) / 2 - oy, swing }] : []);
    if(fitoutRelease)floorParts.set(k,fitoutParts(root,true));
    prep(root, texts);
    // 模型地面上的楼层标题（字_题）、房间名（字_房）不显示，房间名改用浮动标签；产线名、风淋、传递窗这类小字保留，中英按语言显示一份
    for (const t of texts) {
      const nm = /^字_/.test(t.name) ? t.name : t.parent?.name || '';
      if (/^字_(en_)?(房|题)/.test(nm)) t.visible = false;
      else upTexts.push(t);
    }
    // 两栋 3F 模型各带一整座连廊，留 26栋 那份；两份连廊另一头的「关着的门」都藏掉，才走得过去
    root.traverse((o) => { if ((k === '28-3F' && /连廊/.test(o.name)) || /连廊门/.test(o.name)) o.visible = false; });
    root.traverse((o) => { if (/设备占位/.test(o.name)) { phObjs.push(o); o.visible = show.ph; } });   // 12-01 占位框：顶栏「占位框」开关
    const g = new THREE.Group();
    g.add(root);
    g.position.set(ox, LVB(lv, b), -oy);
    g.userData = { b, lv };
    g.visible = false;
    scene.add(g);
    vl.attach(k, g);                                    // 演示：出箱口的箱子
    oh.attach(k, g);                                    // 天车：轨道、线头接料位、小车（11-10，代替楼上接箱机器人）
    if(fitoutRelease){
      const track=g.children.find(o=>o.name==='天车');
      if(track){track.visible=false;optionalTracks.push(track);}
    }
    fit.attach(k, g);                                   // 11-30 装修公司的灯、空调天花机、冷媒管
    return g;
  });
  return ups[k];
}

// 外景模式下的两条连廊（看室内时连廊在各层模型里）
const links = new THREE.Group();
scene.add(links);
(function buildLinks() {
  const M = (c: number, o: Partial<THREE.MeshStandardMaterialParameters> = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6, ...o });
  const white = M(0xe9ecec), steel = M(0x3a4046, { metalness: 0.5 }), roof = M(0xd8dee2), glass = M(0x9fc4d4, { transparent: true, opacity: 0.35, depthWrite: false });
  const box = (x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, m: THREE.Material) => {
    const me = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, z1 - z0, y1 - y0), m);
    me.position.set((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2);
    me.castShadow = m !== glass; me.receiveShadow = true;
    links.add(me);
  };
  const tube = (rects: number[][], z: number, ends: number[], hWall: number) => {
    for (const [x0, y0, x1, y1] of rects) { box(x0, y0, z - 0.4, x1, y1, z, steel); box(x0 - 0.1, y0, z + hWall + 0.1, x1 + 0.1, y1, z + hWall + 0.25, roof); }
    rects.forEach((r, i) => {
      const edges: Array<[boolean, number, number, number]> = [[true, r[1], r[0], r[2]], [true, r[3], r[0], r[2]], [false, r[0], r[1], r[3]], [false, r[2], r[1], r[3]]];
      for (const [h, at, a, b] of edges) {
        if (h && ends.some((e) => Math.abs(at - e) < 0.3)) continue;
        let segs: Array<[number, number]> = [[a, b]];
        rects.forEach((q, j) => {
          if (j === i) return;
          const share = h ? (Math.abs(q[1] - at) < 0.01 || Math.abs(q[3] - at) < 0.01) && [q[0], q[2]] : (Math.abs(q[0] - at) < 0.01 || Math.abs(q[2] - at) < 0.01) && [q[1], q[3]];
          if (!share) return;
          segs = segs.flatMap(([s0, s1]) => [[s0, Math.min(s1, share[0])], [Math.max(s0, share[1]), s1]] as Array<[number, number]>).filter(([s0, s1]) => s1 - s0 > 0.05);
        });
        for (const [s0, s1] of segs) {
          for (const [z0, z1, m] of [[z, z + 1.0, white], [z + 1.0, z + hWall - 0.3, glass], [z + hWall - 0.3, z + hWall + 0.1, steel]] as Array<[number, number, THREE.Material]>) {
            if (h) box(s0, at - 0.05, z0, s1, at + 0.05, z1, m); else box(at - 0.05, s0, z0, at + 0.05, s1, z1, m);
          }
        }
      }
    });
  };
  tube(D.links['1F'].rects, 0.05, [20.0, 29.76], 3.3);
  // 3F 人行连廊：11-04「3F连廊也要去掉」
})();

// ---------------------------------------------------------------- 浮动标签（同开颜新办公楼系统）：房间名 + 面积、楼名、连廊、分层楼层牌
// 按屏幕像素大小显示，远近都看得清；每帧按优先级摆，和已摆的重叠就不显示（大房间、车间先摆）
type LabKind = 'room' | 'lv' | 'bld' | 'link' | 'site';   // site：12-04 室外目视化（开「目视化」时，看外景或 1F 时显示）
interface Lab { el: HTMLElement; x: number; y: number; h: number; lv: Lv | null; b: Bld | null; prio: number; kind: LabKind; w: number;
  zh: [string, string]; en: [string, string] }
const labs: Lab[] = [];
const labRoot = $('#labels');
const textW = (s: string, px: number) => [...s].reduce((a, ch) => a + (ch.charCodeAt(0) < 128 ? px * 0.58 : px), 0);
// 12-03 晚 用户「你这些标注也太长了啊！」：标签只写名字 + 一两个关键数（尺寸、面积），说明性的话不往标签上写。
// 兜底：小字按「 · 」分段，超过约 190 px（中文约 18 字 / 英文约 30 个字符）后面的段丢掉
const LAB_SUB_MAX = 190;
const clipSub = (s: string) => {
  if (!s || textW(s, 10.5) <= LAB_SUB_MAX) return s;
  const seg = s.split(' · ');
  let out = seg[0];
  for (const t of seg.slice(1)) { if (textW(`${out} · ${t}`, 10.5) > LAB_SUB_MAX) break; out = `${out} · ${t}`; }
  return out;
};
function labText(lb: Lab) {                         // 名字和小字（面积等）按当前语言写进标签，宽度跟着算
  const [name, sub] = LANG === 'en' ? lb.en : lb.zh, extra = clipSub(sub);
  lb.el.textContent = name;
  if (extra) { const s = document.createElement('small'); s.textContent = extra; lb.el.appendChild(s); }
  lb.w = textW(name, 12) + (extra ? textW(extra, 10.5) + 5 : 0) + 16;
}
function addLab(zh: [string, string], en: [string, string], x: number, y: number, h: number, lv: Lv | null, b: Bld | null, prio: number, kind: LabKind,
  cls: string) {
  const el = document.createElement('span');
  el.className = 'lab ' + cls;
  labRoot.appendChild(el);
  const lb: Lab = { el, x, y, h, lv, b, prio, kind, w: 0, zh, en };
  labText(lb);
  labs.push(lb);
}
/** 宽度写法：整分米写一位小数（2.5），否则两位（1.67） */
const wfmt = (w: number) => (Math.abs(w * 10 - Math.round(w * 10)) < 1e-6 ? w.toFixed(1) : w.toFixed(2));
// 名字放在扣掉子房间后最大的一块空地中间（母车间最大的那块可能被子房间占满，同平面图）；1F 大厅照旧放最大一块中间
const center = (r: Room, all: Room[]) => {
  const A = (t: number[]) => Math.max(0, t[2] - t[0]) * Math.max(0, t[3] - t[1]);
  const kids = r.sub || r.kind === 'hall' ? [] : all.filter((s) => s.sub && s.kind !== 'core').flatMap((s) => s.rects);
  let best = r.rects.reduce((a, b) => (A(b) > A(a) ? b : a)), free = kids.length ? 0 : A(best);
  for (let q of kids.length ? r.rects : []) {
    for (const k of kids) {
      if (!(k[0] < q[2] && q[0] < k[2] && k[1] < q[3] && q[1] < k[3])) continue;
      q = [[q[0], q[1], k[0], q[3]], [k[2], q[1], q[2], q[3]], [q[0], q[1], q[2], k[1]], [q[0], k[3], q[2], q[3]]].reduce((a, b) => (A(b) > A(a) ? b : a));
    }
    if (A(q) > free) { best = q; free = A(q); }
  }
  return [(best[0] + best[2]) / 2, (best[1] + best[3]) / 2];
};
for (const b of BLDS) {
  const [ox, oy] = ORG(b);
  for (const lv of LVS) {
    for (const r of D.floors[`${b}-${lv}`].rooms) {
      if (r.width && r.kind === 'gap') {            // 货架间距、主通道净宽（11-11）：两位小数，只在 1F 室内视角有意义
        const [gx, gy] = [(r.rects[0][0] + r.rects[0][2]) / 2, (r.rects[0][1] + r.rects[0][3]) / 2];
        addLab([r.name, `${wfmt(r.width)} m`], [r.name_en, `${wfmt(r.width)} m`], gx, gy, 1.2, lv, b, r.name === '货架间距' ? 300 : 360, 'room', 'room sub');
        continue;
      }
      if (r.width) {                                // 通道、走廊、电梯厅：标宽度（11-05）
        const [wx, wy] = center(r, D.floors[`${b}-${lv}`].rooms);
        if (r.clear != null) {                      // 11-28 产线座位压进通道：同时标原宽和净宽
          addLab([r.name, `宽 ${r.width.toFixed(1)} m · 净 ${r.clear.toFixed(2)} m`], [r.name_en, `${r.width.toFixed(1)} m wide · ${r.clear.toFixed(2)} m clear`], wx, wy, 2.2, lv, b, 420, 'room', 'room sub');
          continue;
        }
        addLab([r.name, `宽 ${r.width.toFixed(1)} m`], [r.name_en, `${r.width.toFixed(1)} m wide`], wx, wy, 2.2, lv, b, 350, 'room', 'room sub');
        continue;
      }
      if (r.kind === 'core' || r.kind === 'passage' || r.area < 6) continue;
      const [x, y] = center(r, D.floors[`${b}-${lv}`].rooms);
      const hall = r.kind === 'hall', big = !r.sub && r.area >= 100;
      const bd = D.buildings[b];
      addLab([hall ? `${bd.name} · ${r.name}` : r.name, `${r.area.toFixed(0)}㎡`], [hall ? `${bd.name_en} · ${r.name_en}` : r.name_en, `${r.area.toFixed(0)} m²`],
        x, y, hall ? 5.0 : 3.4, lv, b,
        hall ? 900 : (r.sub ? 0 : 400) + r.area, 'room', hall || big ? 'room big' : r.sub ? 'room sub' : 'room');
    }
    for (const g of D.floors[`${b}-${lv}`].lgaps ?? []) {   // 12-02「标出这两条产线的间隔」：台边间距 · 椅背间净宽 · 线边单机处最窄
      // 12-03 晚 标签太长：三维标签只写间距 + 净宽，「最窄」只在平面模式里标（planDraw 的 lgaps）
      addLab([`${g.a} ↔ ${g.b}`, `${wfmt(g.w)} m · 净 ${wfmt(g.cw)} m`], [`${g.a_en} ↔ ${g.b_en}`, `${wfmt(g.w)} m · ${wfmt(g.cw)} m clear`],
        (g.e[0] + g.e[1]) / 2, g.y, 1.2, lv, b, 380, 'room', 'room sub');
    }
    addLab([`${D.buildings[b].name} ${lv}`, ''], [`${D.buildings[b].name_en} ${lv}`, ''], ox - 1.5, oy + 2, 4.2, lv, b, 2000, 'lv', 'lv');
  }
}
// 12-02「做两排行车」：标签挂在停放处的主梁上方（行车数据在仓储系统 layout.ts 的 CRANE26，scene.ts 画）
type Crane = { name: string; name_en: string; t: number; rails: number[]; span: number; travel: number[]; hookX: number[]; park: { y: number; x: number } };
const CRANES = ((L as unknown as { CRANE26?: { cranes: Crane[] } }).CRANE26?.cranes ?? []);
for (const c of CRANES) addLab([c.name.replace(/（.*）/, ''), `${c.t} t · 跨度 ${wfmt(c.span)} m`], [c.name_en.replace(/\s*\(.*\)/, ''), `${c.t} t · span ${wfmt(c.span)} m`], /* 12-03 晚 名字去掉括号里的说明（「中排」「模仓 / 保养」） */ (c.rails[0] + c.rails[1]) / 2, c.park.y, 4.7, '1F', '26', 440, 'room', 'room sub');
// 12-02 26栋1F 货淋门（12-03 只剩西北角一处，layout.ts CARGO26，scene.ts 画）：名字 + 位置，门净宽 × 净高
for (const cs of L.CARGO26 ?? []) {
  const [x0, y0, x1, y1] = cs.rect, pt = (cs as { ports?: Array<[string, number, number, number]> }).ports?.[0], o = cs.open[0] ?? (pt ? [pt[1], pt[2], pt[3]] : [0, 0, 0]) /* 12-03 门不在一条直线上的货淋室用 ports */, dim = `${wfmt(o[1] - o[0])} × ${wfmt(o[2])} m`;
  // 12-04 下午「货淋门2.5」：南门加宽到 2.5 m 以后各门宽度不一样，有 ports 的按门列出（西 2.0 · 东 2.0 · 南 2.5 m，高 2.5）。此前只标第一樘门
  const ports = (cs as { ports?: Array<[string, number, number, number]> }).ports ?? [], SZ: Record<string, string> = { W: '西', E: '东', S: '南', N: '北' };
  // 标签小字有宽度上限（clipSub）：同宽的门并成一组、宽的在前，如「南 2.5 · 西东 2.0 m」
  const grp = (tr: (w: string) => string, sep: string) => { const m = new Map<number, string[]>(); for (const q of ports) { const w = +(q[2] - q[1]).toFixed(2); m.set(w, [...(m.get(w) ?? []), tr(q[0])]); } return [...m].sort((p, q) => q[0] - p[0]).map(([w, ss]) => `${ss.join(sep)} ${wfmt(w)}`).join(' · ') + ' m'; };
  const many = ports.length > 1 && cs.kind !== 'person';   // 12-07 晚 转角式人员风淋室（东进北出，门一样大）合并标注门净尺寸
  const zh = many ? grp((w) => SZ[w] ?? w, '') : cs.kind === 'person' ? `门净 ${dim}` : `门 ${dim}`, en = many ? grp((w) => w, '/') : `door ${dim}`;
  addLab([cs.name, zh], [cs.name_en, en], /* 12-03 晚 位置说明（cs.at）不写进标签 */ (x0 + x1) / 2, (y0 + y1) / 2, ((cs as { z0?: number }).z0 ?? 0) + cs.H + 0.5 /* 12-04 下午 架高的输送线货淋门 */, '1F', '26', 450, 'room', 'room sub');
}
// 12-02 夜 供料管廊（照别家车间实拍画，layout.ts FEED_STRIP26 / RAW26.util）
for (const u of L.RAW26?.util ?? []) addLab(['供料管廊', '料 · 水 · 气 · 电'], ['Utility bridge', 'resin · water · air · power'], u.x, (u.y0 + u.y1) / 2 - 9, (u.z1 ?? u.h) + 0.4, '1F', '26', 432, 'room', 'room sub');
if (L.GOWN26) {   // 12-02 西南楼梯间首层更衣（人员入口：外门 → 一更 → 换鞋凳 → 二更 → 风淋室 → 车间）
  const g = L.GOWN26, [x0, y0, x1, y1] = g.rect;
  // 12-07 晚 楼梯间北半截隔成一间更衣风淋室（g.part）：标在屋子东半边（西头是风淋室，有自己的标签），小字带上衣柜
  if (g.part) addLab([g.name, `约 ${g.area.toFixed(0)}㎡ · 衣柜`], [g.name_en, `about ${g.area.toFixed(0)} m² · lockers`], 4.2, (y0 + y1) / 2, 2.4, '1F', '26', 455, 'room', 'room sub');
  else if (g.merged && g.lockers.length) {
    const [a, b, c, d] = g.lockers[0];
    addLab(['拟设更衣柜', '梯下净高及消防待核'], ['Proposed lockers', 'Headroom and fire review pending'], (a + c) / 2, (b + d) / 2, 2.1, '1F', '26', 455, 'room', 'room sub');
  } else if (g.area > 0) addLab(['更衣', `约 ${g.area.toFixed(0)}㎡`], ['Gowning', `about ${g.area.toFixed(0)} m²`], (x0 + 2.7) / 2, (y0 + y1) / 2, 2.4, '1F', '26', 455, 'room', 'room sub');
  const ol = (g as { outLockers?: number[][] }).outLockers?.[0];   // 12-03 晚「衣柜可以搬到门外，然后更衣在楼梯间，做风淋门」
  if (ol) addLab(['衣柜', '带雨棚'], ['Lockers', 'under a canopy'], (ol[0] + ol[2]) / 2, ol[1] - 0.6, 2.4, null, '26', 454, 'room', 'room sub');
}
{ // 12-04 用户「我记得两栋楼的这里都是有门的」：两栋 1F 楼梯间通车间的门（匠芯实测原始平面图上就有；scene.ts 在楼梯间实心块上挖了门洞、门扇开着画）
  const b28 = L.buildings[0];
  const sets: Array<[Bld, typeof L.ROOMS26, number, number]> = [['26', L.ROOMS26, 0, 0], ['28', L.ROOMS28, b28.ox, b28.oy]];
  for (const [bk, list, ox, oy] of sets) for (const r of list) {
    if (r.kind !== 'core' || !r.name.includes('楼梯')) continue;
    for (const q0 of r.rects) for (const d0 of r.doors ?? []) {
      const q = [q0[0] + ox, q0[1] + oy, q0[2] + ox, q0[3] + oy], d = [d0[0] + ox, d0[1] + oy, d0[2] + ox, d0[3] + oy];
      if (Math.abs(d[1] - d[3]) > 0.01) continue;
      const sgn = Math.abs(d[1] - q[1]) < 0.05 ? 1 : Math.abs(d[1] - q[3]) < 0.05 ? -1 : 0;   // 门在楼梯间南面 → 车间在南边（标签往车间那边挪）
      if (!sgn || (r.name.includes('货梯') && (d[0] + d[2]) / 2 > q[0] + 6)) continue;          // 货梯门不算
      // 12-04「这里还是做进里面吧」：西南楼梯这樘门洞里现在是风淋室出口（风淋室缩进楼梯间），不再标「楼梯门」，风淋室自己有标签
      if (stairShowerPort(L, d)) continue;
      const w = Math.abs(d[2] - d[0]);
      // 优先级 456：压过旁边的货淋门 / 风淋室 / 更衣（450–455），总览里也看得到这几樘门；标签挂在楼梯间实心块顶上（5.2 m，块高 4.8），少挡旁边那几个
      addLab(['楼梯门', `${wfmt(w)} m`], ['Stair door', `${wfmt(w)} m`], (d[0] + d[2]) / 2, d[1] + sgn * 0.6, 5.2, '1F', bk, 456, 'room', 'room sub');
    }
  }
}
if (L.CEIL26) addLab([fitoutRelease?'注塑防尘区':'百万级无尘车间', L.CEIL26.none ? `约 ${L.CEIL26.area}㎡ · 不吊顶` : `约 ${L.CEIL26.area}㎡ · 吊顶 ${wfmt(L.CEIL26.h ?? 0)} m`], [fitoutRelease?'Dust-controlled injection area':'Class 1M cleanroom', L.CEIL26.none ? `${L.CEIL26.area} m² · no suspended ceiling` : `${L.CEIL26.area} m² · ceiling ${wfmt(L.CEIL26.h ?? 0)} m`], 5.0, 1.0, 4.6, '1F', '26', 470, 'room', 'room sub');   // 12-02 洁净区（机台区 + 北端通道）
{ // 12-02 夜 东边长隔墙（带观察窗）拆掉，只剩货淋室南边过道上那一段（带疏散门）：标签跟着这段走。此前固定在 (20.33, −6.0)「彩钢板到吊顶 · 观察窗」
  const pw = (L.PART26 ?? []).filter((p) => p.name.includes('东') && p.h > 0 && p.rect[3] - p.rect[1] > 5);   // 12-02 夜 洁净区缩回机台区：标签放东侧隔墙中段（此前在东北过道那一段）
  if (pw.length) { const q = pw.reduce((a, b) => (b.rect[3] - b.rect[1] > a.rect[3] - a.rect[1] ? b : a)); addLab([fitoutRelease?'注塑复合隔墙':'洁净隔墙', L.CEIL26?.none ? '到梁底 / 楼板底' : '到吊顶'], [fitoutRelease?'Lined masonry wall':'Cleanroom wall', L.CEIL26?.none ? 'to beam / slab soffit' : 'to ceiling'], q.rect[2] + 0.5, (q.rect[1] + q.rect[3]) / 2 + 3.0, 3.2, '1F', '26', 430, 'room', 'room sub'); }
}
// 12-04 用户「补 A 门」：洁净区的平开疏散门（北隔墙西头、东隔墙中段）标名字 + 净宽；东西向墙上的门标在门东边（东侧通道上方），南北向墙上的标在门北边
for (const e of L.EXIT26 ?? []) {
  const [x0, y0, x1, y1] = e.rect, ax = e.face === 'x', w = ax ? y1 - y0 : x1 - x0;
  addLab(['疏散门', `${wfmt(w)} m · 平时关闭`], ['Emergency exit', `${wfmt(w)} m · normally closed`], ax ? x1 + 0.8 : (x0 + x1) / 2, ax ? (y0 + y1) / 2 : y1 + 0.8, 2.6, '1F', '26', 449, 'room', 'room sub');
}
// 12-04 用户「风淋门旁边开一个疏散门」：楼上门型带「疏散门」的（28栋2F 更衣区北墙、风淋室西边，floors_upper._chg28_1204_edit）同样标名字 + 门宽，标在车间那侧（东西向墙标门北边，南北向墙标门东边）
for (const [k, v] of Object.entries(D.vis ?? {})) {
  const [b, lv] = k.split('-') as [Bld, Lv];
  if (lv === '1F') continue;
  for (const d of v.doors) {
    if (!/疏散门/.test(d.t)) continue;
    const [x0, y0, x1, y1] = d.s, ax = Math.abs(x1 - x0) < 0.02, w = ax ? Math.abs(y1 - y0) : Math.abs(x1 - x0);
    addLab(['疏散门', `${wfmt(w)} m · 平时关闭`], ['Emergency exit', `${wfmt(w)} m · normally closed`], ax ? Math.max(x0, x1) + 0.8 : (x0 + x1) / 2, ax ? (y0 + y1) / 2 : Math.max(y0, y1) + 0.8, 2.6, lv, b, 449, 'room', 'room sub');
  }
}
{ // 12-03 晚 用户「这里的垂直输送机是给外面仓库的货物送上楼用的」：1F 在货梯前通道（非洁净）装箱，进箱口朝东；原来接进洁净区的提升机 + 架高辊道撤掉
  const v = ((L as { VLIFTS?: Array<{ b: string; rect: number[]; inSide: string }> }).VLIFTS ?? []).find((x) => x.b === '26');
  if (v) { const q = v.rect; addLab(['垂直输送机', '1F–3F'], ['Vertical conveyor', '1F–3F'], q[2] + 1.6, q[1] - 1.2, 2.6, '1F', '26', 452, 'room', 'room sub'); }
}
if (L.FIRE26) {   // 12-03 原料暂存间（防火墙小间）：房名、面积在楼层房间标签里，这里标墙和门（放在西墙门口外，东侧通道上方）
  // 12-04 下午 门可能在横墙上也可能在竖墙上：横墙的标在门中间往北 0.8，竖墙的标在门中间往西 0.8。此前固定放在西墙外（F.rect[0] - 0.4, 门中线 y）
  const F = L.FIRE26, at = (q: number[]): [number, number] => (Math.abs(q[2] - q[0]) < 0.01 ? [q[0] - 0.8, (q[1] + q[3]) / 2] : [(q[0] + q[2]) / 2, q[1] + 0.8]);
  addLab(['防火墙 3 h', `甲级门 ${wfmt(F.doorW)} m`], ['Fire wall 3 h', `class A door ${wfmt(F.doorW)} m`], ...at(F.door), 3.2, '1F', '26', 452, 'room', 'room sub');
  const fd = (F as { feedDoor?: number[]; feedDoorW?: number }).feedDoor, fw = (F as { feedDoorW?: number }).feedDoorW;   // 12-03 晚 中央供料区砌墙：北墙那樘门
  if (fd && fw) addLab(['供料区防火墙', `甲级门 ${wfmt(fw)} m`], ['Feed room fire wall', `class A door ${wfmt(fw)} m`], ...at(fd), 3.2, '1F', '26', 451, 'room', 'room sub');
}
// 12-03 晚 用户截图（办公室（南）北墙西头）「1.5米的门」：办公室（南）通车间那樘门的标签
// 12-03 晚 用户「常闭只疏散」→ 同晚用户截图「这个是要用于通行的」：改成日常通行门（兼作疏散），带闭门器、过人后自己关上（洁净区保压，不做常开），去掉推杠 + 开门报警
// 同晚用户「注塑车间的办公室都是要加观察窗」→「改用原洞口」：北墙观察窗用原洞口（layout.ts WALL26 win）
// 12-17「这里还原回去原来的两间布局」：南头拆成品质办公室（西）、注塑办公室（东）两间，各标自己的门和窗。此前按一间「办公室（南）」标：门「办公室门」、窗「观察窗 × 2 原洞口 0.91 + 2.08 m」
for (const [nm, en] of [['品质办公室', 'QA office'], ['注塑办公室', 'Molding office']] as const) {
  const w = (L.WALL26 ?? []).find((r) => r.name.startsWith(nm)), d = w?.doors?.[0];
  if (d) addLab([`${nm}门`, `乙级门 ${wfmt(Math.abs(d[2] - d[0]))} m`], [`${en} door`, `class B door ${wfmt(Math.abs(d[2] - d[0]))} m`], (d[0] + d[2]) / 2, d[1] + 0.8, 2.6, '1F', '26', 450, 'room', 'room sub');
  const ws = (w as { win?: number[][] } | undefined)?.win ?? [];
  if (ws.length) { const x0 = Math.min(...ws.map((q) => Math.min(q[0], q[2]))), x1 = Math.max(...ws.map((q) => Math.max(q[0], q[2])));
    const wd = ws.map((q) => wfmt(Math.abs(q[2] - q[0]))).join(' + ');
    addLab([ws.length > 1 ? `观察窗 × ${ws.length}` : '观察窗', `原洞口 ${wd} m`], [ws.length > 1 ? `Windows × ${ws.length}` : 'Window', `existing opening ${wd} m`], (x0 + x1) / 2, ws[0][1] + 0.8, 3.4, '1F', '26', 449, 'room', 'room sub'); }
}
// 12-04 下午 用户截图东南角「品质」「观察窗」「1.2疏散门」：品质室西墙疏散门、观察窗的标签。12-17 品质室并进原材料仓，门封掉、窗并进原材料仓西墙那一排（FIRE26.win），这组标签去掉
{ // 12-16 用户「是观察窗，不是普通窗户」：中央供料间西墙（防火墙）的观察窗（layout.ts FIRE26.win），开在防火墙上所以是甲级防火、固定式。标签放在墙西边人行道上方
  // 12-17「这里全部都要开观察窗，离地面80的距离开始装」：原材料仓西墙也开了（共 6 樘），窗台 0.8 写进标签。此前 `甲级防火 · 固定 ${wd} m`
  // 同日「观察窗要从离地800mm开始，然后窗户要1.8m的竖向高度」+ 防火墙挪到壁柱北面后两间窗宽不同（1.95 / 2.25 m）：标签写窗台和窗高，不写宽。此前 `甲级防火 · ${wd} m · 窗台 ${sill} m`
  const ws = L.FIRE26?.win ?? [], sill = L.FIRE26?.winSill ?? 1.0, hh = (L.FIRE26?.winHead ?? 2.2) - sill;
  if (ws.length) { const y0 = Math.min(...ws.map((q) => Math.min(q[1], q[3]))), y1 = Math.max(...ws.map((q) => Math.max(q[1], q[3])));
    addLab([ws.length > 1 ? `观察窗 × ${ws.length}` : '观察窗', `甲级防火 · 窗台 ${wfmt(sill)} · 高 ${wfmt(hh)} m`], [ws.length > 1 ? `Windows × ${ws.length}` : 'Window', `fire-rated · sill ${wfmt(sill)} · ${wfmt(hh)} m high`], ws[0][0] - 0.8, (y0 + y1) / 2, 3.4, '1F', '26', 444, 'room', 'room sub'); }
}
{ // 12-17 同上：东隔墙的观察窗（layout.ts WIN_E26，第 3、4 位 = 窗台 / 窗顶），标签放在墙西边人行道上方。东隔墙每段都带全部窗位，按起止去重
  // 同日「观察窗要从离地800mm开始…1.8m的竖向高度」：东隔墙 5 樘都是 0.8–2.6，标签写窗台和窗高。此前只标 A 门南边 3 樘「2.1 m · 窗台 0.8 m」
  const e = (L.PART26 ?? []).find((p) => p.name === '洁净隔墙（东）' && p.rect[3] - p.rect[1] > p.rect[2] - p.rect[0]), seen = new Set<string>();
  const ws = (L.PART26 ?? []).filter((p) => p.name === '洁净隔墙（东）').flatMap((p) => p.win).filter((w) => w.length > 2 && !seen.has(`${w[0]},${w[1]}`) && !!seen.add(`${w[0]},${w[1]}`));
  if (e && ws.length) { const s = ws[0][2], hh = ws[0][3] - s;
    addLab([`观察窗 × ${ws.length}`, `窗台 ${wfmt(s)} · 高 ${wfmt(hh)} m`], [`Windows × ${ws.length}`, `sill ${wfmt(s)} · ${wfmt(hh)} m high`], e.rect[0] - 0.8, (ws[0][0] + ws[ws.length - 1][1]) / 2, 3.4, '1F', '26', 443, 'room', 'room sub'); }
}
if (L.BAND26) addLab(['货梯前通道', '非洁净'], ['Lift lobby', 'non-clean'], 7.0, 14.95, 2.6, '1F', '26', 445, 'room', 'room sub');   // 12-02 北头划出洁净区（同晚撤回，BAND26 = null）   // 12-02 夜 北头横隔墙以北
if (L.LIFTFAST26) { const q = L.LIFTFAST26.rect; addLab([L.LIFTFAST26.name, `${L.LIFTFAST26.note} · 门 ${wfmt(q[2] - q[0])} × ${wfmt(L.LIFTFAST26.h)} m`], [L.LIFTFAST26.name_en, `${L.LIFTFAST26.note_en} · ${wfmt(q[2] - q[0])} × ${wfmt(L.LIFTFAST26.h)} m`], (q[0] + q[2]) / 2, q[1] - 0.3, L.LIFTFAST26.h + 0.7, '1F', '26', 446, 'room', 'room sub'); }   // 12-02 晚 货梯加快速门
// 12-02 夜 快速门口可以带自己的标签（fastLab：连廊输送线穿墙口），没有就按 AMR 快速门
for (const p of L.PART26 ?? []) for (const [f0, f1, fh] of p.fast ?? []) addLab((p as { fastLab?: string[] }).fastLab ? [(p as { fastLab?: string[] }).fastLab![0], `口 ${wfmt(f1 - f0)} × ${wfmt(fh)} m`] : ['AMR 快速门', `${wfmt(f1 - f0)} × ${wfmt(fh)} m`], (p as { fastLab?: string[] }).fastLab ? [(p as { fastLab?: string[] }).fastLab![1], `${wfmt(f1 - f0)} × ${wfmt(fh)} m`] : ['AMR fast door', `${wfmt(f1 - f0)} × ${wfmt(fh)} m`], (f0 + f1) / 2, p.rect[1], fh + 0.6, '1F', '26', 440, 'room', 'room sub');
// 12-03「这里做抬高式的运输，2m高，不要遮挡过道」：连廊输送线架高那一段的标签（layout.ts LINK_CONV.hi）
{ const lc = L.LINK_CONV, hi = lc?.hi; if (lc && hi) addLab(['连廊输送线', `架高 · 下净 ${hi.clear.toFixed(1)} m`], ['Link conveyor', `raised · ${hi.clear.toFixed(1)} m clear`], lc.x, 15.4 /* 12-04 下午 让开输送线货淋门（ly 43.19–44.79）。此前 14.5 */, hi.up + 0.75, '1F', '26', 452, 'room', 'room sub'); }
// 12-02 夜 封墙标签：同名的只标一次（原西北卷帘门两边两块），英文用 name_en
// 12-03 晚 标签太长：名字统一写「补墙」，括号里的那句（如「卷帘门改 2.4 m」）放小字
const paren = (s: string) => s.match(/[（(]([^）)]*)[）)]/)?.[1] ?? '';
for (const s of (L.SEAL26 ?? []).filter((q, k, a) => a.findIndex((r) => r.name === q.name) === k)) addLab(['补墙', paren(s.name)], ['Infill wall', paren((s as { name_en?: string }).name_en ?? '')], s.rect[2] + 0.6, (s.rect[1] + s.rect[3]) / 2, 2.4, '1F', '26', 300, 'room', 'room sub');
addLab(['26栋', '注塑 · 生产'], ['Bldg 26', 'Molding · production'], 13.5, -5, 16.5, null, '26', 3000, 'bld', 'big');
addLab(['28栋', '仓库 · 生产 · 办公'], ['Bldg 28', 'Warehouse · production · offices'], 11.5, 55, 16.5, null, '28', 3000, 'bld', 'big');
// 11-23「把这些设备都摆到模型上面」：注塑用的空压机、冷干机、冷却塔、水泵放 26栋 楼顶（10-29 需求表「26栋楼顶 空压机、水塔独立房间」），只在外景显示。
// 台数、尺寸、位置都是示意（车间设备清单里没有这些设备，用电是按注塑机装机 15 % 预留的），楼顶承载要结构复核；东半边，让开西头两个出屋面楼梯间
(function roofPlant() {
  const [ox, oy] = ORG('26'), z = LVB('3F', '26') + 4.13 + 0.15;      // 26栋 屋面：3F 楼面 + 层高 4.13 + 板厚 0.15（同 build_campus.bld_levels）
  const M = (c: number, o: Partial<THREE.MeshStandardMaterialParameters> = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6, ...o });
  const panel = M(0xdfe5ea), steel = M(0x5a636c, { metalness: 0.4 }), dark = M(0x3a4046), tower = M(0xcfd8dd), pipe = M(0x2f7fb8, { metalness: 0.3 });
  const box = (x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, m: THREE.Material) => {
    const me = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, z1 - z0, y1 - y0), m);
    me.position.set(ox + (x0 + x1) / 2, (z0 + z1) / 2, -(oy + (y0 + y1) / 2));
    me.castShadow = true; me.receiveShadow = true;
    links.add(me);
  };
  box(18.5, 2.0, z, 24.5, 6.0, z + 0.2, steel);                          // 空压机房：钢基座 + 彩板房（6 × 4 × 3 m），西面一樘门、北面百叶
  box(18.6, 2.1, z + 0.2, 24.4, 5.9, z + 3.0, panel);
  box(18.45, 1.95, z + 3.0, 24.55, 6.05, z + 3.12, steel);
  box(18.55, 3.4, z + 0.2, 18.6, 4.6, z + 2.3, dark);
  box(19.4, 5.9, z + 1.6, 23.6, 5.95, z + 2.6, dark);
  for (const [cx, cy] of [[20.5, 10.0], [24.0, 10.0]]) {                  // 冷却塔两台（圆形，直径 3 m、高约 3.6 m）
    box(cx - 1.6, cy - 1.6, z, cx + 1.6, cy + 1.6, z + 0.25, steel);
    const t = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 1.5, 3.0, 28), tower);
    t.position.set(ox + cx, z + 0.25 + 1.5, -(oy + cy)); t.castShadow = true; links.add(t);
    const f = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 0.9, 0.35, 20), dark);
    f.position.set(ox + cx, z + 3.25 + 0.17, -(oy + cy)); links.add(f);
  }
  box(18.5, 6.9, z, 19.5, 8.1, z + 1.0, steel);                           // 冷却水泵组
  box(18.95, 8.1, z + 0.5, 19.1, 10.0, z + 0.65, pipe);                   // 泵到冷却塔的水管（示意）
  box(19.1, 9.93, z + 0.5, 24.0, 10.07, z + 0.65, pipe);
  addLab(['空压机房', '示意'], ['Compressor room', 'concept'], ox + 21.5, oy + 4.0, z + 3.6, null, '26', 2400, 'link', 'link');
  addLab(['冷却塔 · 水泵', '示意'], ['Cooling towers · pumps', 'concept'], ox + 22.25, oy + 10.0, z + 4.2, null, '26', 2390, 'link', 'link');
})();
for (const b of BLDS) {                               // 垂直输送机（11-05 恢复）：三层同一位置，面积小，房间标签不会给它，另加
  const v = VLIFT[b];
  if (!v) continue;                                   // 12-02 晚 26栋 那台拆掉
  const [ox, oy] = ORG(b), q = v.rect;
  for (const lv of LVS) {
    if (b === '26' && lv === '1F') continue;          // 12-03 晚 26栋1F 另有一条带说明的「垂直输送机（1F–3F）」标签（在货梯前通道装箱），不重复
    addLab(['垂直输送机', ''], ['Vertical conveyor', ''], (q[0] + q[2]) / 2 + ox, (q[1] + q[3]) / 2 + oy, 3.6, lv, b, 380, 'room', 'room sub');
  }
}
if(!fitoutRelease) for (const k of PAD_KEYS) {                           // 12-02 晚 没有垂直输送机的楼层：天车取箱点下面的人工接料台（齐套箱推车从货梯送上来）
  const b = k.slice(0, 2) as Bld, lv = k.slice(3) as Lv, [ox, oy] = ORG(b), p = OH_ROUTES[k].pick;
  addLab(['天车接料台', '推车从货梯送上来'], ['Overhead-cart pickup table', 'carts bring totes up by the freight lift'], p[0] + ox, p[1] + oy, 1.6, lv, b, 382, 'room', 'room sub');
}
if(!fitoutRelease) for (const k of Object.keys(OH_ROUTES)) {             // 天车（空中输送小车，11-10）：每层在干线上标一个
  const b = k.slice(0, 2) as Bld, lv = k.slice(3) as Lv, [ox, oy] = ORG(b), p = OH_ROUTES[k].label;
  addLab(['天车轨道', '示意'], ['Overhead cart rail', 'concept'], p[0] + ox, p[1] + oy, 3.6, lv, b, 385, 'room', 'room sub');
}
// 货梯、洗手间（11-10「画清楚货梯」「洗手间呢」）：楼梯电梯洗手间（core）不出房间标签，这两个另加，位置取各层数据
// （2F / 3F 同 floors_upper.CORES；1F 只有货梯，洗手间 1F 没有）。1F 楼梯货梯是 4.8 m 实心块，标签放块顶上
for (const b of BLDS) for (const lv of LVS) for (const r of D.floors[`${b}-${lv}`].rooms) {
  if (r.kind !== 'core' || (r.name !== '货梯' && r.name !== '洗手间' && r.name !== '电房')) continue;   // 电房：11-11「两栋楼的电房都不能够拆除」，1F 东南角，实心块顶上标名字
  const q = r.rects[0];
  addLab([r.name, ''], [r.name_en, ''], (q[0] + q[2]) / 2, (q[1] + q[3]) / 2, lv === '1F' ? 5.0 : 3.6, lv, b, 390, 'room', 'room sub');
}
for (const s of SITE_LABELS) addLab(s.zh, s.en, s.x, s.y, s.h, null, null, s.prio, 'site', 'room sub');   // 12-04 室外目视化
for (const [lv, h] of [['1F', 4.4]] as Array<[Lv, number]>) {
  const lk = D.links[lv], q = lk.rects[1] ?? lk.rects[0];   // 11-11 连廊改直后只有一段
  addLab([lk.name, ''], [lk.name_en, ''], (q[0] + q[2]) / 2, (q[1] + q[3]) / 2, h, null, null, 2500, 'link', 'link');
}
const _v = new THREE.Vector3();
function labVisible(lb: Lab) {
  if (!show.labels || mode === 'plan') return false;
  if (lb.b && bld !== 'both' && mode !== 'walk' && lb.b !== bld) return false;
  const extView = visibleLvs().length === 0;
  switch (lb.kind) {
    case 'bld': case 'link': return extView;
    case 'lv': return mode === 'layers';
    case 'site': return show.vis && mode !== 'layers' && (extView || visibleLvs().includes('1F'));
    default:
      if (mode === 'walk') return lb.lv === curLv();
      if (mode === 'layers') return floor === 'all' ? lb.prio >= 550 : lb.lv === floor;
      return !extView && lb.lv === floor;
  }
}
function placeLabels(c: THREE.Camera, w: number, h: number) {
  const cand: Array<{ lb: Lab; px: number; py: number; d: number }> = [];
  for (const lb of labs) {
    let vis = labVisible(lb);
    if (vis) {
      _v.set(lb.x, (lb.lv ? lift(lb.lv, lb.y > 25 ? '28' : '26') : 0) + lb.h, -lb.y);
      const d = c.position.distanceTo(_v);
      _v.project(c);
      vis = _v.z < 1 && Math.abs(_v.x) < 1.05 && Math.abs(_v.y) < 1.05 && (mode !== 'walk' || d < 25);
      if (vis) cand.push({ lb, px: ((_v.x + 1) / 2) * w, py: ((1 - _v.y) / 2) * h, d });
    }
    if (!vis) lb.el.style.display = 'none';
  }
  cand.sort((a, b) => b.lb.prio - a.lb.prio || a.d - b.d);
  const placed: Box[] = [];
  for (const { lb, px, py } of cand) {
    const r: Box = [px - lb.w / 2 - 2, py - 24, px + lb.w / 2 + 2, py];
    if (placed.some((p) => p[0] < r[2] && r[0] < p[2] && p[1] < r[3] && r[1] < p[3])) { lb.el.style.display = 'none'; continue; }
    placed.push(r);
    lb.el.style.display = '';
    lb.el.style.transform = `translate(${px.toFixed(1)}px, ${py.toFixed(1)}px) translate(-50%, -100%)`;
  }
}

// ---------------------------------------------------------------- 可见性、相机
const loadingEl = $('#loading');
let busy = 0, loadFailed = false;
async function withLoading<T>(p: Promise<T>) {
  busy++; loadingEl.hidden = false; loadingEl.textContent = tr('正在载入模型…', 'Loading model…');
  try { return await p; } catch (e) {
    loadFailed = true; loadingEl.textContent = tr('模型载入失败，请刷新页面重试', 'The model failed to load; please refresh the page'); console.error(e); throw e;
  } finally { if (--busy === 0 && !loadFailed) loadingEl.hidden = true; }
}
const visibleLvs = (): Lv[] => (mode === 'layers' ? LVS : mode === 'plan' || mode === 'walk' ? [curLv()] : floor === 'all' ? [] : LVS.slice(0, LVS.indexOf(floor) + 1));
async function apply() {
  const lvs = visibleLvs();
  const exterior = lvs.length === 0;
  const e = await withLoading(loadExt(scheme));
  for (const k of Object.keys(ext)) (await ext[k]).root.visible = k === scheme;
  const has1F = lvs.includes('1F');
  if(has1F&&fitoutRelease)await withLoading(Promise.all(BLDS.map(loadFirst)));
  for (const s of e.shells) s.visible = exterior || (!fitoutRelease && has1F && isBody(s));
  for (const o of (e.root.userData.oldPark ?? []) as THREE.Object3D[]) o.visible = !show.vis;   // 12-04 室外目视化（./site_vm.ts）：开着时场地按新画法
  if (show.vis && !siteVis) { siteVis = buildSiteVis(); scene.add(siteVis.root); }
  if (siteVis) { siteVis.root.visible = show.vis; siteVis.air.visible = mode !== 'plan'; }
  const low = mode === 'layers' || lvs.length === 1;          // 上面没有楼层压着（只看 1F，或分层拉开了）
  for (const b of BLDS) cutPlane[b].constant = exterior ? 1e5 : low ? CUT_1F : LVB('2F', b) - 0.2;   // 楼上各层模型的楼板底在楼面下 0.2 m
  links.visible = exterior;
  f1.visible = lvs.includes('1F');
  f1.position.y = lift('1F') + 0.035;            // 11-18 抬 3.5 cm（原 1.5 cm）：11-17 起 1F 用厂区模型按实测重建的楼外壳，它的楼内地面顶面在 +0.03，分区地面色和划线（0.6–1.2 cm 厚）被盖在下面看不见。原说明：仓储场景的地面和厂区模型楼内地面同在 0 高度，空地会互相抢着显示（转视角时频闪）
  const need = lvs.filter((lv) => lv !== '1F').flatMap((lv) => BLDS.map((b) => loadUp(b, lv)));
  await withLoading(Promise.all(need));
  for (const k of Object.keys(ups)) {
    const g = await ups[k];
    const { lv } = g.userData as { lv: Lv };
    g.visible = lvs.includes(lv);
    g.position.y = lift(lv, g.userData.b);
  }
  for (const t of upTexts) t.visible = show.labels && mode !== 'plan' && t.userData.en === (LANG === 'en');
  for (const b of BLDS) for (const lv of LVS) {            // 目视化：看得到的楼层才建（第一次用到时建），平面图里只留地面标线
    const k = `${b}-${lv}`, on = show.vis && lvs.includes(lv);
    if (!on && !visObjs[k]) continue;
    const v = visFor(b, lv);
    v.root.visible = on; v.air.visible = mode !== 'plan';
    v.root.position.y = lift(lv, b) + (lv === '1F' ? 0.035 : 0);   // 1F 同 f1 抬 3.5 cm
  }
  markShadow();
  ui();
}

// ---------------------------------------------------------------- 目视化（11-27，./visual.ts）：每层一组，按需建
const visObjs: Partial<Record<string, VisObj>> = {};
let siteVis: SiteVis | null = null;              // 12-04 室外目视化（./site_vm.ts），第一次打开目视化时建
function visFor(b: Bld, lv: Lv) {
  const k = `${b}-${lv}`;
  return (visObjs[k] ??= (() => {
    const [ox, oy] = ORG(b), sz = (D.buildings[b] as { size?: number[] }).size ?? [27, 50], fl = D.floors[k];
    const rails = (OH_ROUTES[k]?.rails ?? []).map((pl) => pl.map(([x, y]) => [x + ox, y + oy] as [number, number]));
    const v = buildVisual({ b, lv, rooms: fl.rooms, inner: [ox + 0.2, oy + 0.2, ox + sz[0] - 0.2, oy + sz[1] - 0.2], vis: D.vis?.[k], L,
      center: (r) => center(r as Room, fl.rooms) as [number, number], rails, obstacles: lv === '1F' ? walkBoxes(L) : undefined });
    v.root.visible = false;
    scene.add(v.root);
    return v;
  })());
}
/** 安灯跟演示走：天车正往哪条线送箱（go / down2），那条线亮黄灯（叫料），其他绿灯；不演示全绿 */
let andonLive = false;
function updateAndons() {
  if (!demo && !andonLive) return;
  andonLive = demo;
  for (const k of Object.keys(OH_ROUTES)) {
    const v = visObjs[k];
    if (!v) continue;
    const C = (oh.carts as Record<string, { phase: string; target: number } | undefined>)[k];
    const calling = demo && C && (C.phase === 'go' || C.phase === 'down2') ? OH_ROUTES[k].stations[C.target]?.line : null;
    for (const [n, a] of v.andons) a.set(n === calling ? 'wait' : 'run');
  }
}

function viewBird(focus: 'both' | Bld, lvH: number) {
  const tgt = focus === '26' ? new THREE.Vector3(13.5, lvH, 5) : focus === '28' ? new THREE.Vector3(11.5, lvH, -55) : new THREE.Vector3(12, lvH, -25);
  const off = focus === 'both' ? new THREE.Vector3(-78, 82, 72) : new THREE.Vector3(-46, 48, 40);
  flyTo(tgt.clone().add(off.multiplyScalar(narrowK())), tgt);
}
// 12-15 竖屏（手机）：竖向视角固定，画面窄了左右就看不全——按宽高比把镜头拉远，横屏 / 电脑不变
function narrowK() {
  const r = stage.getBoundingClientRect();
  return Math.min(1.45, Math.max(1, 1.2 * Math.max(1, r.height) / Math.max(1, r.width)));
}
let tween: { p0: THREE.Vector3; p1: THREE.Vector3; t0: THREE.Vector3; t1: THREE.Vector3; k: number } | null = null;
function flyTo(pos: THREE.Vector3, tgt: THREE.Vector3) {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { cam.position.copy(pos); orbit.target.copy(tgt); orbit.update(); return; }
  tween = { p0: cam.position.clone(), p1: pos, t0: orbit.target.clone(), t1: tgt, k: 0 };
}
function frame() {
  if (mode === 'plan') { fitPlan(); return; }
  if (mode === 'walk') return;
  const lvs = visibleLvs();
  const top = lvs.length ? lift(lvs[lvs.length - 1]) : 0;
  if (mode === 'layers') {
    const tgt = new THREE.Vector3(bld === '28' ? 11.5 : bld === '26' ? 13.5 : 12, floor === 'all' ? 12 : lift(floor), bld === '28' ? -55 : bld === '26' ? 5 : -25);
    flyTo(tgt.clone().add((bld === 'both' ? new THREE.Vector3(-92, 70, 62) : new THREE.Vector3(-58, 44, 40)).multiplyScalar(narrowK())), tgt);
  } else viewBird(bld, top);
}

// ---------------------------------------------------------------- 平面图（正交俯视 + SVG 标注）
const svg = $('#plan') as unknown as SVGSVGElement;
const pv = { cx: 12, cy: -5, k: 8 };                     // 平面视图中心（世界 x、y）和比例（像素 / 米）
let W = 1, H = 1;
function fitPlan() {
  const [x0, y0, x1, y1] = bld === '26' ? [-10, -38, 33, 22] : bld === '28' ? [-12, 22, 31, 82] : [-12, -38, 33, 82];
  pv.cx = (x0 + x1) / 2; pv.cy = (y0 + y1) / 2;
  pv.k = Math.min(W / (x1 - x0), H / (y1 - y0)) * 0.94;
}
function updateOcam() {
  ocam.left = -W / 2 / pv.k; ocam.right = W / 2 / pv.k; ocam.top = H / 2 / pv.k; ocam.bottom = -H / 2 / pv.k;
  ocam.position.set(pv.cx, 300, -pv.cy); ocam.lookAt(pv.cx, 0, -pv.cy); ocam.updateProjectionMatrix();
}
const sx = (x: number) => W / 2 + (x - pv.cx) * pv.k;
const sy = (y: number) => H / 2 - (y - pv.cy) * pv.k;
const esc = (s: string) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c] as string));
function drawPlan() {
  const lv = curLv(), o: string[] = [];
  const line = (x0: number, y0: number, x1: number, y1: number, st: string) => o.push(`<line x1="${sx(x0).toFixed(1)}" y1="${sy(y0).toFixed(1)}" x2="${sx(x1).toFixed(1)}" y2="${sy(y1).toFixed(1)}" ${st}/>`);
  const text = (x: number, y: number, s: string, st: string, rot = 0) => o.push(`<text x="${sx(x).toFixed(1)}" y="${sy(y).toFixed(1)}" ${st}${rot ? ` transform="rotate(${rot} ${sx(x).toFixed(1)} ${sy(y).toFixed(1)})"` : ''}>${esc(s)}</text>`);
  const DIM = 'style="stroke:var(--dim);stroke-width:1"', AX = 'style="stroke:var(--axis);stroke-width:0.8;stroke-dasharray:8 3 2 3"';
  const fs = clamp(pv.k * 0.55, 9, 13);
  const placed: Box[] = [];                                  // 已放的字（屏幕矩形），用来避让
  const fine = pv.k >= 5;                                    // 比例太小时只画外轮廓尺寸，不画轴距
  for (const b of BLDS) {
    if (bld !== 'both' && bld !== b) continue;
    const AXB = D.baxes?.[b] ?? D.axes, BW = AXB.x[AXB.x.length - 1], BD = AXB.y[AXB.y.length - 1];   // 11-18：轴线、外形按每栋实测
    const [ox, oy] = ORG(b), ax = AXB.x.map((v) => v + ox), ay = AXB.y.map((v) => v + oy);
    if (show.dims) {
      ax.forEach((x, i) => { line(x, oy - 6.6, x, oy + BD + 0.8, AX); o.push(`<circle cx="${sx(x)}" cy="${sy(oy - 7.6)}" r="${fs * 0.85}" style="fill:var(--stage);stroke:var(--axis)"/>`); text(x, oy - 7.6, String(i + 1), `font-size="${fs}" text-anchor="middle" dominant-baseline="central" style="fill:var(--ink-2)"`); });
      ay.forEach((y, i) => { line(ox - 6.6, y, ox + BW + 0.8, y, AX); o.push(`<circle cx="${sx(ox - 7.6)}" cy="${sy(y)}" r="${fs * 0.85}" style="fill:var(--stage);stroke:var(--axis)"/>`); text(ox - 7.6, y, 'ABCDEFGHI'[i], `font-size="${fs}" text-anchor="middle" dominant-baseline="central" style="fill:var(--ink-2)"`); });
      // 尺寸：西边两道（轴距、总长），南边两道（轴距、总宽），单位 mm
      const tick = (x: number, y: number) => line(x - 0.35, y - 0.35, x + 0.35, y + 0.35, 'style="stroke:var(--dim);stroke-width:1.6"');
      for (const [xd, list] of ([[ox - 2.6, ay], [ox - 4.6, [ay[0], ay[ay.length - 1]]]] as Array<[number, number[]]>).slice(fine ? 0 : 1)) {
        line(xd, list[0], xd, list[list.length - 1], DIM);
        list.forEach((y) => tick(xd, y));
        for (let i = 0; i + 1 < list.length; i++) text(xd - 0.5, (list[i] + list[i + 1]) / 2, String(Math.round((list[i + 1] - list[i]) * 1000)), `font-size="${fs * 0.9}" text-anchor="middle" style="fill:var(--dim)"`, -90);
      }
      for (const [yd, list] of ([[oy - 2.6, ax], [oy - 4.6, [ax[0], ax[ax.length - 1]]]] as Array<[number, number[]]>).slice(fine ? 0 : 1)) {
        line(list[0], yd, list[list.length - 1], yd, DIM);
        list.forEach((x) => tick(x, yd));
        for (let i = 0; i + 1 < list.length; i++) text((list[i] + list[i + 1]) / 2, yd + 0.4, String(Math.round((list[i + 1] - list[i]) * 1000)), `font-size="${fs * 0.9}" text-anchor="middle" style="fill:var(--dim)"`);
      }
      // 12-02 产线间距、通道宽度共用：字带底色描边（压在设备上也看得清），放下的字记进 placed，房间名会让开
      const f = fs * 0.85, ST = `font-size="${f}" text-anchor="middle" paint-order="stroke" stroke-width="3.5" stroke-linejoin="round" style="fill:var(--dim);stroke:var(--stage)"`;
      const put = (x: number, y: number, s: string, below: boolean, ff = f, rot = 0) => {
        text(x, y, s, ST.replace(`font-size="${f}"`, `font-size="${ff}"`) + (below ? ' dominant-baseline="hanging"' : ''), rot);
        const w = textW(s, ff) / 2 + 2, X = sx(x), Y = sy(y);
        placed.push(rot ? [below ? X : X - ff, Y - w, below ? X + ff * 1.1 : X + 2, Y + w]
          : [X - w, below ? Y : Y - ff, X + w, below ? Y + ff * 1.1 : Y + 2]);
      };
      const dimH = (x0: number, x1: number, y: number, ext: number) => {
        line(x0, y, x1, y, DIM);
        for (const x of [x0, x1]) { line(x, y - ext, x, y + ext, DIM); tick(x, y); }
      };
      const dimV = (y0: number, y1: number, x: number, ext: number) => {
        line(x, y0, x, y1, DIM);
        for (const y of [y0, y1]) { line(x - ext, y, x + ext, y, DIM); tick(x, y); }
      };
      // 产线间距（floors_upper.line_pairs，每对相邻产线）：一道尺寸线量台边到台边（线上方写总宽），中间两个短刻度是椅背、线下方写净宽；
      // 线边单机比椅子深的地方另一道，写最窄净宽和是哪台机器。单位 mm
      for (const g of fine ? D.floors[`${b}-${lv}`]?.lgaps ?? [] : []) {
        dimH(g.e[0], g.e[1], g.y, 0.5);
        for (const x of g.c) line(x, g.y - 0.3, x, g.y + 0.3, DIM);    // 椅背：只画短竖线（离台边 0.6 m，再加斜刻度会叠在一起）
        put((g.e[0] + g.e[1]) / 2, g.y + 0.22, String(Math.round(g.w * 1000)), false);
        put((g.c[0] + g.c[1]) / 2, g.y - 0.22, `${tr('净', 'clear')} ${Math.round(g.cw * 1000)}`, true);
        if (g.n && g.ny != null) {
          dimH(g.n[0], g.n[1], g.ny, 0.3);
          const mx = (g.n[0] + g.n[1]) / 2;
          put(mx, g.ny + 0.22, `${tr('最窄', 'min')} ${Math.round(g.nw * 1000)}`, false);
          put(mx, g.ny - 0.22, tr(`${g.by!.join("、")}处`, `at ${g.by_en!.join(", ")}`), true, f * 0.85);
        }
      }
      // 12-02 用户「主通道宽度这么重要的信息为什么不标注？」：宽度原来只在鸟瞰标签里，平面只写名字和面积 → 每条通道、走廊、电梯厅画宽度尺寸线
      // （make_campus_data wd）：全宽两端斜刻度、一侧写「宽」；有座位 / 线边单机压进来的，净宽边上画短线、另一侧写「净」。单位 mm
      for (const r of fine ? D.floors[`${b}-${lv}`]?.rooms.filter((r) => r.wd) ?? [] : []) {
        const d = r.wd!, wt = `${tr('宽', 'width')} ${Math.round(d.w * 1000)}`, ct = `${tr('净', 'clear')} ${Math.round(d.cw * 1000)}`;
        const cs = d.c ? d.c.filter((v, k) => Math.abs(v - d.a[k]) > 0.01) : [];
        if (d.ns) {
          dimH(d.a[0], d.a[1], d.p, 0.5);
          for (const x of cs) line(x, d.p - 0.3, x, d.p + 0.3, DIM);
          put((d.a[0] + d.a[1]) / 2, d.p + 0.22, wt, false);
          if (d.c) put((d.c[0] + d.c[1]) / 2, d.p - 0.22, ct, true);
        } else {
          dimV(d.a[0], d.a[1], d.p, 0.5);
          for (const y of cs) line(d.p - 0.3, y, d.p + 0.3, y, DIM);
          put(d.p - 0.22, (d.a[0] + d.a[1]) / 2, wt, false, f, -90);
          if (d.c) put(d.p + 0.22, (d.c[0] + d.c[1]) / 2, ct, true, f, -90);
        }
      }
    }
    // 12-02「把每条产线的宽度长度都标出来，用目视化的那种」：和目视化图层线头的产线标识牌一样蓝底白字，每条线中间一块
    // 「线1 · 16.8 × 1.4 m」（线体本身，不含天车接料台），南北向的线字顺着线竖排；开「目视化」才画
    if (show.vis && fine) for (const ln of D.vis?.[`${b}-${lv}`]?.lines ?? []) {
      const q = ln.r, ns = q[3] - q[1] > q[2] - q[0];
      const len = ns ? q[3] - q[1] : q[2] - q[0], wid = ns ? q[2] - q[0] : q[3] - q[1];
      const nm = tr(ln.n, ln.n.replace(/^线(\d+)$/, 'Line $1').replace(/^包装台(\d+)$/, 'Packing bench $1'));
      const s = `${nm} · ${wfmt(len)} × ${wfmt(wid)} m`;
      const f = clamp(fs * 0.9, 9, 12), tw = textW(s, f) + 10, th = f + 7;
      // 先放线中间，压到已放的尺寸字（线间距「最窄」那几个字比间隔宽）就沿线往两头挪（每次 4 px，离中间近的优先）；
      // 整条线都躲不开（比例小）就放压得最少的位置
      const X0 = sx((q[0] + q[2]) / 2), Y0 = sy((q[1] + q[3]) / 2), room = Math.max(0, (len * pv.k - tw) / 2 - 3);
      const boxAt = (d: number): Box => (ns ? [X0 - th / 2, Y0 + d - tw / 2, X0 + th / 2, Y0 + d + tw / 2] : [X0 + d - tw / 2, Y0 - th / 2, X0 + d + tw / 2, Y0 + th / 2]);
      const over = (bx: Box) => placed.reduce((a, p) => a + Math.max(0, Math.min(p[2], bx[2]) - Math.max(p[0], bx[0])) * Math.max(0, Math.min(p[3], bx[3]) - Math.max(p[1], bx[1])), 0);
      let d = 0, best = over(boxAt(0));
      for (let k = 1; best > 0 && k * 4 <= room; k++) for (const sg of [1, -1]) { const v = over(boxAt(sg * k * 4)); if (v < best) { best = v; d = sg * k * 4; } }
      const X = ns ? X0 : X0 + d, Y = ns ? Y0 + d : Y0;
      o.push(`<g transform="rotate(${ns ? -90 : 0} ${X.toFixed(1)} ${Y.toFixed(1)})"><rect x="${(X - tw / 2).toFixed(1)}" y="${(Y - th / 2).toFixed(1)}" width="${tw.toFixed(1)}" height="${th.toFixed(1)}" rx="3" fill="#1f5fb4" stroke="#ffffff" stroke-width="1.2"/>`
        + `<text x="${X.toFixed(1)}" y="${Y.toFixed(1)}" font-size="${f}" font-weight="700" text-anchor="middle" dominant-baseline="central" fill="#ffffff">${esc(s)}</text></g>`);
      placed.push(ns ? [X - th / 2, Y - tw / 2, X + th / 2, Y + tw / 2] : [X - tw / 2, Y - th / 2, X + tw / 2, Y + th / 2]);
    }
    // 12-02 26栋 两排行车：虚线框 = 吊钩够得到的范围（两条轨道各让开极限位置、南北按行程），框里西边竖着写名字、吨位、跨度
    if (b === '26' && lv === '1F' && show.labels) for (const c of CRANES) {
      const [x0, x1] = c.hookX, [y0, y1] = c.travel, f = clamp(fs * 0.85, 9, 12);
      o.push(`<rect x="${sx(x0).toFixed(1)}" y="${sy(y1).toFixed(1)}" width="${((x1 - x0) * pv.k).toFixed(1)}" height="${((y1 - y0) * pv.k).toFixed(1)}" fill="none" stroke="#d98a00" stroke-width="1.5" stroke-dasharray="8 4"/>`);
      const s = tr(`${c.name} ${c.t} t · 跨度 ${wfmt(c.span)} m · 虚线框 = 吊钩范围`, `${c.name_en} ${c.t} t · span ${wfmt(c.span)} m · dashed = hook reach`);
      const X = sx(x0) + f * 0.9, Y = sy((y0 + y1) / 2), w = textW(s, f) / 2 + 3;
      o.push(`<text x="${X.toFixed(1)}" y="${Y.toFixed(1)}" font-size="${f}" font-weight="700" text-anchor="middle" paint-order="stroke" stroke-width="3.5" stroke-linejoin="round" style="fill:#b06e00;stroke:var(--stage)" transform="rotate(-90 ${X.toFixed(1)} ${Y.toFixed(1)})">${esc(s)}</text>`);
      placed.push([X - f, Y - w, X + 3, Y + w]);
    }
    if (show.labels) {
      // 房间名 + 面积：大房间先放，和已放的字重叠就不放；比例小时只写名字
      // 货架间距、主通道净宽（kind gap）：平面模式只写数字
      for (const g of D.floors[`${b}-${lv}`].rooms.filter((r) => r.kind === 'gap' && r.width)) {
        const gx = (g.rects[0][0] + g.rects[0][2]) / 2, gy = (g.rects[0][1] + g.rects[0][3]) / 2, t = `${wfmt(g.width!)} m`, f = fs * 0.8;
        const box: Box = [sx(gx) - textW(t, f) / 2 - 2, sy(gy) - f, sx(gx) + textW(t, f) / 2 + 2, sy(gy) + f * 0.3];
        placed.push(box);
        text(gx, gy, t, `font-size="${f}" text-anchor="middle" style="fill:var(--dim)"`);
      }
      const rooms = D.floors[`${b}-${lv}`].rooms.filter((r) => !(r.kind === 'hall' && lv !== '1F') && r.kind !== 'gap')
        .sort((p, q) => Number(p.sub) - Number(q.sub) || q.area - p.area);
      for (const r of rooms) {
        const [x, y] = center(r, D.floors[`${b}-${lv}`].rooms);
        const f = r.sub || r.kind === 'core' ? fs * 0.85 : fs;
        const withArea = r.kind !== 'core' && r.area > 0 && pv.k >= 6;
        const sub2 = withArea ? `${r.area.toFixed(0)} ㎡${r.need ? tr(`（需求 ${r.need}）`, ` (need ${r.need})`) : ''}` : '';
        const nm = rn(r);
        const wpx = Math.max(textW(nm, f), sub2.length * f * 0.55) + 6, hpx = f * (withArea ? 2.4 : 1.3);
        const box: Box = [sx(x) - wpx / 2, sy(y) - f, sx(x) + wpx / 2, sy(y) - f + hpx];
        if (placed.some((p) => p[0] < box[2] && box[0] < p[2] && p[1] < box[3] && box[1] < p[3])) continue;
        placed.push(box);
        const col = r.kind === 'core' ? 'var(--ink-2)' : 'var(--ink)';
        text(x, y, nm, `font-size="${f}" font-weight="${r.sub ? 400 : 700}" text-anchor="middle" style="fill:${col}"`);
        if (withArea) text(x, y, sub2, `font-size="${f * 0.82}" text-anchor="middle" dy="${f * 1.15}" style="fill:var(--ink-2)"`);
      }
    }
    text(ox + 13.5, oy - 10.6, `${bn(b)} · ${lv} ${tr('平面图', 'plan')}`, `font-size="${fs * 1.35}" font-weight="700" text-anchor="middle" style="fill:var(--ink)"`);
  }
  const lk = D.links[lv];
  if (lk && bld === 'both') {
    for (const [x0, y0, x1, y1] of lk.rects) o.push(`<rect x="${sx(x0)}" y="${sy(y1)}" width="${(x1 - x0) * pv.k}" height="${(y1 - y0) * pv.k}" fill="none" stroke="#2f6fb5" stroke-width="1.4" stroke-dasharray="5 3"/>`);
    const r0 = lk.rects[1] ?? lk.rects[0];
    text((r0[0] + r0[2]) / 2, (r0[1] + r0[3]) / 2, tr(lk.name, lk.name_en), `font-size="${fs}" font-weight="700" text-anchor="middle" dominant-baseline="central" fill="#2f6fb5"`);
  }
  // 比例尺
  const m = [5, 10, 20, 50].find((v) => v * pv.k > 70) ?? 50, bx = 18, by = H - 22;
  o.push(`<line x1="${bx}" y1="${by}" x2="${bx + m * pv.k}" y2="${by}" style="stroke:var(--ink);stroke-width:3"/><text x="${bx}" y="${by - 7}" font-size="11" style="fill:var(--ink)">0</text><text x="${bx + m * pv.k}" y="${by - 7}" font-size="11" text-anchor="end" style="fill:var(--ink)">${m} m</text>`);
  svg.innerHTML = o.join('');
}
// 平面：拖动平移、滚轮以光标为中心缩放、双指缩放
let pdrag: { x: number; y: number } | null = null;
const pinch = new Map<number, { x: number; y: number }>();
renderer.domElement.addEventListener('pointerdown', (e) => {
  if (mode !== 'plan') return;
  pinch.set(e.pointerId, { x: e.clientX, y: e.clientY });
  pdrag = { x: e.clientX, y: e.clientY };
  renderer.domElement.setPointerCapture(e.pointerId);
});
renderer.domElement.addEventListener('pointermove', (e) => {
  if (mode !== 'plan' || !pdrag) return;
  if (pinch.size === 2) {
    const [a, b] = [...pinch.values()];
    const d0 = Math.hypot(a.x - b.x, a.y - b.y);
    pinch.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const [c, d] = [...pinch.values()];
    const d1 = Math.hypot(c.x - d.x, c.y - d.y);
    if (d0 > 0) pv.k = clamp(pv.k * d1 / d0, 1.5, 120);
    return;
  }
  pv.cx -= (e.clientX - pdrag.x) / pv.k; pv.cy += (e.clientY - pdrag.y) / pv.k;
  pdrag = { x: e.clientX, y: e.clientY };
});
const pend = (e: PointerEvent) => { pinch.delete(e.pointerId); if (!pinch.size) pdrag = null; };
renderer.domElement.addEventListener('pointerup', pend);
renderer.domElement.addEventListener('pointercancel', pend);
renderer.domElement.addEventListener('wheel', (e) => {
  if (mode !== 'plan') return;
  e.preventDefault();
  const r = renderer.domElement.getBoundingClientRect();
  const wx = pv.cx + (e.clientX - r.left - W / 2) / pv.k, wy = pv.cy - (e.clientY - r.top - H / 2) / pv.k;
  const k1 = clamp(pv.k * Math.exp(-e.deltaY * 0.0015), 1.5, 120);
  pv.cx = wx - (e.clientX - r.left - W / 2) / k1; pv.cy = wy + (e.clientY - r.top - H / 2) / k1; pv.k = k1;
}, { passive: false });

// ---------------------------------------------------------------- 漫游（碰撞盒：1F 用仓储系统布局；2F / 3F 从模型三角形现算）
// ---- 碰撞盒（同楼上各层页）：三角形裁到身体高度、画进 5 cm 栅格、灌水填实空腔、合并成矩形；seeds = 楼内空地
function buildCollide(root: THREE.Object3D, floorY: number, seeds: number[][]): Box[] {
  const C = 0.05, lo = floorY + 0.15, hi = floorY + 1.8;
  root.updateMatrixWorld(true);
  const rects: number[] = [];
  let bx0 = Infinity, bz0 = Infinity, bx1 = -Infinity, bz1 = -Infinity;
  const v = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  const bb = new THREE.Box3();
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || !o.visible || /^字_/.test(o.name) || /^字_/.test(o.parent?.name || '')) return;
    if (/门扇|天车|装修|设备占位/.test(o.name) || /门扇|设备占位/.test(o.parent?.name || '')) return;   // 12-01 占位框只是尺寸示意，不算障碍   // 门扇（玻璃门 / 实体门，11-10 起画成关着的，12-03 载入时转开），漫游时照样走得进去；天车在头顶上，放下来的吊具不算障碍
    const g = m.geometry, pos = g.attributes.position, idx = g.index;
    if (!g.boundingBox) g.computeBoundingBox();
    bb.copy(g.boundingBox!).applyMatrix4(o.matrixWorld);
    if (bb.max.y - bb.min.y < 0.02 || bb.max.y < lo || bb.min.y > hi) return;
    const n = idx ? idx.count : pos.count;
    for (let i = 0; i + 2 < n; i += 3) {
      for (let k = 0; k < 3; k++) v[k].fromBufferAttribute(pos, idx ? idx.getX(i + k) : i + k).applyMatrix4(o.matrixWorld);
      let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
      const add = (x: number, z: number) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); };
      for (let k = 0; k < 3; k++) {
        const a = v[k], b = v[(k + 1) % 3];
        if (a.y >= lo && a.y <= hi) add(a.x, a.z);
        for (const h of [lo, hi]) if ((a.y - h) * (b.y - h) < 0) { const t = (h - a.y) / (b.y - a.y); add(a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t); }
      }
      if (x0 > x1) continue;
      rects.push(x0, z0, x1, z1);
      bx0 = Math.min(bx0, x0); bz0 = Math.min(bz0, z0); bx1 = Math.max(bx1, x1); bz1 = Math.max(bz1, z1);
    }
  });
  if (!rects.length) return [];
  const ox = Math.floor(bx0 / C) * C - 1, oz = Math.floor(bz0 / C) * C - 1;
  const Wg = Math.ceil((bx1 - ox) / C) + 21, Hg = Math.ceil((bz1 - oz) / C) + 21;
  const grid = new Uint8Array(Wg * Hg);
  for (let t = 0; t < rects.length; t += 4) {
    const i0 = Math.floor((rects[t] - ox) / C), j0 = Math.floor((rects[t + 1] - oz) / C), i1 = Math.floor((rects[t + 2] - ox) / C), j1 = Math.floor((rects[t + 3] - oz) / C);
    for (let j = j0; j <= j1; j++) grid.fill(1, j * Wg + i0, j * Wg + i1 + 1);
  }
  const stack = new Int32Array(Wg * Hg);
  let sp = 0;
  stack[sp++] = 0; grid[0] = 2;
  for (const [x, z] of seeds) { const c = Math.floor((z - oz) / C) * Wg + Math.floor((x - ox) / C); if (c >= 0 && c < Wg * Hg && !grid[c]) { grid[c] = 2; stack[sp++] = c; } }
  while (sp) {
    const c = stack[--sp], i = c % Wg;
    if (i > 0 && !grid[c - 1]) { grid[c - 1] = 2; stack[sp++] = c - 1; }
    if (i < Wg - 1 && !grid[c + 1]) { grid[c + 1] = 2; stack[sp++] = c + 1; }
    if (c >= Wg && !grid[c - Wg]) { grid[c - Wg] = 2; stack[sp++] = c - Wg; }
    if (c < Wg * (Hg - 1) && !grid[c + Wg]) { grid[c + Wg] = 2; stack[sp++] = c + Wg; }
  }
  const boxes: Box[] = [];
  for (let j = 0; j < Hg; j++) for (let i = 0; i < Wg; i++) {
    if (grid[j * Wg + i] >= 2) continue;
    let i1 = i;
    while (i1 + 1 < Wg && grid[j * Wg + i1 + 1] < 2) i1++;
    let j1 = j;
    for (;;) {
      if (j1 + 1 >= Hg) break;
      let ok = true;
      for (let k = i; k <= i1 && ok; k++) ok = grid[(j1 + 1) * Wg + k] < 2;
      if (!ok) break;
      j1++;
    }
    for (let jj = j; jj <= j1; jj++) grid.fill(3, jj * Wg + i, jj * Wg + i1 + 1);
    boxes.push([ox + i * C, oz + j * C, ox + (i1 + 1) * C, oz + (j1 + 1) * C]);
  }
  return boxes;
}
function blocked(obs: Box[], x: number, z: number, r = R) {
  for (const [x0, z0, x1, z1] of obs) { const dx = x - clamp(x, x0, x1), dz = z - clamp(z, z0, z1); if (dx * dx + dz * dz < r * r) return true; }
  return false;
}
function resolve(p: { x: number; z: number }, obs: Box[], bound: Box) {
  for (let pass = 0; pass < 3; pass++) for (const [x0, z0, x1, z1] of obs) {
    const cx = clamp(p.x, x0, x1), cz = clamp(p.z, z0, z1), dx = p.x - cx, dz = p.z - cz, d2 = dx * dx + dz * dz;
    if (d2 >= R * R) continue;
    if (d2 > 1e-9) { const d = Math.sqrt(d2); p.x = cx + (dx / d) * R; p.z = cz + (dz / d) * R; }
    else { const l = p.x - x0, r = x1 - p.x, b = p.z - z0, t = z1 - p.z, m = Math.min(l, r, b, t); if (m === l) p.x = x0 - R; else if (m === r) p.x = x1 + R; else if (m === b) p.z = z0 - R; else p.z = z1 + R; }
  }
  p.x = clamp(p.x, bound[0], bound[2]); p.z = clamp(p.z, bound[1], bound[3]);
}
function freeSpot(obs: Box[], bound: Box, x: number, z: number): [number, number] {
  const ok = (px: number, pz: number) => px >= bound[0] && px <= bound[2] && pz >= bound[1] && pz <= bound[3] && !blocked(obs, px, pz, R + 0.1);
  if (ok(x, z)) return [x, z];
  for (let r = 0.2; r <= 10; r += 0.2) { const n = Math.ceil(r * 20); for (let k = 0; k < n; k++) { const a = (k / n) * Math.PI * 2, px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r; if (ok(px, pz)) return [px, pz]; } }
  return [x, z];
}
// ---- 碰撞盒结束
const BOUND: Record<Lv, Box> = { '1F': [-16, -90, 42, 40], '2F': [-3, -81, 28, 31], '3F': [-3, -81, 28, 31] };
const obsCache: Partial<Record<Lv, Promise<Box[]>>> = {};
function obsFor(lv: Lv) {
  obsCache[lv] ??= (async () => {
    if (lv === '1F') return walkBoxes(L).map(([x0, y0, x1, y1]) => [x0, -y1, x1, -y0] as Box);
    const out: Box[] = [];
    for (const b of BLDS) {
      const g = await loadUp(b, lv);
      const y = g.position.y; g.position.y = LVB(lv, b);        // 按真实标高算
      const [ox, oy] = ORG(b);
      out.push(...buildCollide(g, LVB(lv, b), [[8 + ox, -(5 + oy)], [8 + ox, -(40 + oy)]]));
      g.position.y = y;
    }
    return out;
  })();
  return obsCache[lv]!;
}
const st = { x: 0, z: 0, yaw: 0, pitch: -0.18 };      // pitch：镜头俯仰（负 = 往下看人），第三人称绕人转
let OBS: Box[] | null = null;
const whichBld = (): Bld => (st.z > -25 ? '26' : '28');
function lobby(b: Bld, lv: Lv): [number, number] {
  const [ox, oy] = ORG(b);
  const [lx, ly] = lv === '1F' ? (b === '26' ? [15.0, 48.0] : [12.0, 44.0]) : D.lobbies[b];
  return [lx + ox, -(ly + oy)];
}
async function enterWalk(b: Bld, lv: Lv, keepYaw = false) {
  OBS = null;
  const obs = await withLoading(obsFor(lv));
  const [x, z] = lobby(b, lv);
  [st.x, st.z] = freeSpot(obs, BOUND[lv], x, z);
  if (!keepYaw) { st.yaw = Math.PI; st.pitch = -0.18; }                    // 电梯厅朝南，往车间里看
  camDist = TP_DIST;
  OBS = obs;
}

// ---- 第三人称的人（简单几何体拼的，身高 PERSON_H；脸朝 −z，和镜头朝向一致）
const person = new THREE.Group();
const legL = new THREE.Group(), legR = new THREE.Group(), armL = new THREE.Group(), armR = new THREE.Group();
{
  const H = PERSON_H / 1.70;                                         // 各段按 1.70 m 的比例写，改身高时整体缩放
  const mat = (c: number) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.8 });
  const skin = mat(0xe3bf98), shirt = mat(0x34557f), pants = mat(0x2a2e35), shoe = mat(0x1c1c1e), hair = mat(0x161616);
  const cap = (r: number, len: number, m: THREE.Material) => new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 4, 10), m);
  const hip = 0.86, sh = 1.40;
  for (const [g, x] of [[legL, -0.095], [legR, 0.095]] as const) {    // 腿：髋关节为轴摆
    g.position.set(x, hip, 0);
    const leg = cap(0.068, hip - 0.14, pants); leg.position.y = -(hip - 0.07) / 2 - 0.02; g.add(leg);
    const foot = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.07, 0.25), shoe); foot.position.set(0, -hip + 0.035, -0.04); g.add(foot);
    person.add(g);
  }
  const torso = cap(0.16, 0.34, shirt); torso.scale.set(1.18, 1, 0.68); torso.position.y = (hip + sh) / 2 + 0.03; person.add(torso);
  const pelvis = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.14, 0.2), pants); pelvis.position.y = hip + 0.02; person.add(pelvis);
  for (const [g, x] of [[armL, -0.225], [armR, 0.225]] as const) {     // 手臂：肩关节为轴摆
    g.position.set(x, sh, 0);
    const arm = cap(0.045, 0.5, shirt); arm.position.y = -0.27; g.add(arm);
    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.048, 10, 8), skin); hand.position.y = -0.58; g.add(hand);
    person.add(g);
  }
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.055, 0.1, 10), skin); neck.position.y = 1.5; person.add(neck);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.105, 18, 14), skin); head.scale.set(0.95, 1.1, 1); head.position.y = 1.585; person.add(head);
  const hairCap = new THREE.Mesh(new THREE.SphereGeometry(0.112, 18, 10, 0, Math.PI * 2, 0, Math.PI * 0.55), hair);
  hairCap.scale.set(0.97, 1.08, 1.04); hairCap.position.set(0, 1.6, 0.012); hairCap.rotation.x = -0.25; person.add(hairCap);   // 头发往后压一点，看得出脸朝哪
  person.scale.setScalar(H);
  person.traverse((o) => { (o as THREE.Mesh).castShadow = false; });   // 阴影图不是每帧重画（见上），人走动时不投影
  person.visible = false;
  scene.add(person);
}
let camDist = TP_DIST, walkPhase = 0, walkAmt = 0;
const _ctr = new THREE.Vector3(), _look = new THREE.Vector3();
/** 第三人称镜头：绕人头部转，墙挡住就拉近（碰撞盒 OBS 里沿后方往回找第一个空位） */
function placeWalkCam(dt: number, moved: number) {
  const fy = LVB(curLv(), bAtZ(st.z));
  person.position.set(st.x, fy, st.z); person.rotation.y = st.yaw;
  // 走路摆腿摆臂：按实际走过的距离推步频
  walkAmt += ((moved > 1e-4 ? 1 : 0) - walkAmt) * Math.min(1, dt * 10);
  walkPhase += moved * 4.2;
  const sw = Math.sin(walkPhase) * 0.55 * walkAmt;
  legL.rotation.x = sw; legR.rotation.x = -sw; armL.rotation.x = -sw * 0.8; armR.rotation.x = sw * 0.8;
  const sy = Math.sin(st.yaw), cy = Math.cos(st.yaw), cp = Math.cos(st.pitch), sp = Math.sin(st.pitch);
  _ctr.set(st.x + cy * 0.35, fy + PERSON_H * 0.92, st.z - sy * 0.35);    // 看点在右肩上方一点，人偏在画面左下
  const bx = sy * cp, bz = cy * cp, by = -sp;                             // 从看点往镜头的方向（人身后、往上）
  let want = TP_DIST;
  if (OBS) for (let d = 0.3; d <= TP_DIST; d += 0.1) if (blocked(OBS, _ctr.x + bx * d, _ctr.z + bz * d, 0.15)) { want = Math.max(0.5, d - 0.25); break; }
  camDist += (want - camDist) * Math.min(1, dt * (want < camDist ? 18 : 3));   // 撞墙马上拉近，离开时慢慢退回
  cam.position.set(_ctr.x + bx * camDist, Math.max(fy + 0.4, _ctr.y + by * camDist), _ctr.z + bz * camDist);
  _look.copy(_ctr); cam.lookAt(_look);
  person.visible = camDist > 0.9;                                         // 贴墙拉得太近就不画人，免得镜头钻进头里
}
const keys = new Set<string>();
let hover = false, active = false, wdrag: { id: number; x: number; y: number } | null = null;
document.addEventListener('pointerdown', (e) => { active = stage.contains(e.target as Node); });
stage.addEventListener('pointerenter', () => { hover = true; });
stage.addEventListener('pointerleave', () => { hover = false; });
window.addEventListener('keydown', (e) => {
  if (mode !== 'walk' || !(active || hover || document.pointerLockElement === renderer.domElement) || e.ctrlKey || e.metaKey || e.altKey) return;
  const t = e.target as HTMLElement;
  if (t.closest && t.closest('input, select, textarea, [contenteditable]')) return;
  keys.add(e.code);
  if (/^Arrow|^Space$|^Page/.test(e.code) && !(e.code === 'Space' && t.closest && t.closest('button'))) e.preventDefault();
});
window.addEventListener('keyup', (e) => keys.delete(e.code));
window.addEventListener('blur', () => keys.clear());
const cv = renderer.domElement;
// 11-28 视角像 FPS：点一下画面锁定鼠标，之后不用按键、移动鼠标就转视角，Esc 松开。
// 嵌在不许锁鼠标的框里（锁定失败）就退一步：鼠标在画面上移动照样转。触屏没有鼠标，仍是拖动画面看四周。
const PITCH_MIN = -0.75, PITCH_MAX = 0.45;
let lockFailed = false;
const locked = () => document.pointerLockElement === cv;
const look = (dx: number, dy: number, k: number) => { st.yaw -= dx * k; st.pitch = clamp(st.pitch - dy * k, PITCH_MIN, PITCH_MAX); };
cv.addEventListener('pointerdown', (e) => {
  if (mode !== 'walk') return;
  if (e.pointerType === 'mouse') {
    if (!locked() && !lockFailed && cv.requestPointerLock) {
      try { const p = cv.requestPointerLock() as unknown as Promise<void> | undefined; p?.catch?.(() => { lockFailed = true; ui(); }); } catch { lockFailed = true; ui(); }
    }
    return;
  }
  wdrag = { id: e.pointerId, x: e.clientX, y: e.clientY }; cv.setPointerCapture(e.pointerId);
});
document.addEventListener('pointerlockerror', () => { lockFailed = true; ui(); });
document.addEventListener('pointerlockchange', () => { if (!locked()) keys.clear(); ui(); });
cv.addEventListener('pointermove', (e) => {
  if (mode !== 'walk') return;
  if (e.pointerType === 'mouse') { if (locked() || lockFailed) look(e.movementX, e.movementY, 0.0024); return; }
  if (!wdrag || e.pointerId !== wdrag.id) return;
  look(e.clientX - wdrag.x, e.clientY - wdrag.y, 0.004);
  wdrag.x = e.clientX; wdrag.y = e.clientY;
});
const wend = (e: PointerEvent) => { if (wdrag && e.pointerId === wdrag.id) wdrag = null; };
cv.addEventListener('pointerup', wend); cv.addEventListener('pointercancel', wend);
const joyEl = $('#joy'), knob = $('#knob');
let joy = { x: 0, y: 0 }, joyId: number | null = null;
const coarse = window.matchMedia('(pointer: coarse)').matches;
function joyMove(e: PointerEvent) {
  const r = joyEl.getBoundingClientRect();
  let dx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2), dy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
  const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
  joy = { x: dx, y: dy }; knob.style.transform = `translate(${dx * 34}px, ${dy * 34}px)`;
}
const resetJoy = () => { joyId = null; joy = { x: 0, y: 0 }; knob.style.transform = ''; };
joyEl.addEventListener('pointerdown', (e) => { joyId = e.pointerId; joyEl.setPointerCapture(e.pointerId); joyMove(e); });
joyEl.addEventListener('pointermove', (e) => { if (e.pointerId === joyId) joyMove(e); });
joyEl.addEventListener('pointerup', (e) => { if (e.pointerId === joyId) resetJoy(); });
joyEl.addEventListener('pointercancel', (e) => { if (e.pointerId === joyId) resetJoy(); });
function moveStep(dt: number): number {
  if (!OBS) return 0;
  let f = 0, s = 0, turn = 0;
  if (keys.has('KeyW') || keys.has('ArrowUp')) f += 1;
  if (keys.has('KeyS') || keys.has('ArrowDown')) f -= 1;
  if (keys.has('KeyD')) s += 1;
  if (keys.has('KeyA')) s -= 1;
  if (keys.has('ArrowLeft')) turn += 1;
  if (keys.has('ArrowRight')) turn -= 1;
  f -= joy.y; s += joy.x;
  st.yaw += turn * 1.6 * dt;
  const m = Math.hypot(f, s);
  if (m < 0.05) return 0;
  if (m > 1) { f /= m; s /= m; }
  const dist = 3.2 * (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 3 : 1) * dt;
  const sy_ = Math.sin(st.yaw), cy = Math.cos(st.yaw);
  const mx = (-sy_ * f + cy * s) * dist, mz = (-cy * f - sy_ * s) * dist;
  const n = Math.max(1, Math.ceil(Math.hypot(mx, mz) / 0.1));
  const x0 = st.x, z0 = st.z;
  for (let i = 0; i < n; i++) { st.x += mx / n; st.z += mz / n; resolve(st, OBS, BOUND[curLv()]); }
  return Math.hypot(st.x - x0, st.z - z0);
}

// ---------------------------------------------------------------- 界面
const HELP = (): Record<Mode, string> => (LANG === 'en' ? HELP_EN : HELP_ZH);
const HELP_EN: Record<Mode, string> = {
  bird: 'Drag to rotate · scroll to zoom · right-drag to pan · pick a floor to see inside (the floors above are removed)',
  plan: 'Drag to pan · scroll to zoom · dimensions in mm, grid lines on outer wall faces and column centres · areas measured on plan',
  walk: coarse ? 'Joystick (bottom right) to move · drag to look around (third-person) · pick a floor to change level (you arrive at the lift lobby) · cross to the other building over the 1F AGV bridge or the 3F footbridge'
    : '<b>Click the view, then move the mouse to look around (no button needed); <kbd>Esc</kbd> frees the mouse</b><br>'
      + '<kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> walk, <kbd>←</kbd><kbd>→</kbd> turn, hold <kbd>Shift</kbd> to go faster · third-person, 1.70 m figure<br>'
      + 'Pick a floor to change level (you arrive at the lift lobby) · walk to the other building over the 1F AGV bridge or the 3F footbridge',
  layers: 'Each floor lifted 9 m apart to show how they stack · drag to rotate, scroll to zoom',
};
const HELP_ZH: Record<Mode, string> = {
  bird: '拖动旋转 · 滚轮缩放 · 右键拖动平移 · 选楼层看室内（上面的楼层会拿掉）',
  plan: '拖动平移 · 滚轮缩放 · 尺寸单位 mm，轴线在外墙外皮和柱中 · 面积是平面上量的',
  walk: coarse ? '右下角摇杆走动 · 拖动画面看四周（第三人称）· 点楼层换层（到电梯厅）· 1F 经 AGV 连廊、3F 经人行连廊到对面楼'
    : '<b>点一下画面，之后移动鼠标就转视角（不用按键），<kbd>Esc</kbd> 松开鼠标</b><br><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> 走动，<kbd>←</kbd><kbd>→</kbd> 转向，按住 <kbd>Shift</kbd> 加速 · 第三人称，人高 1.70 m<br>点楼层换层（到电梯厅）· 1F 经 AGV 连廊、3F 经人行连廊走到对面楼',
  layers: '每层往上抬开 9 m，看上下关系 · 拖动旋转、滚轮缩放',
};
const seg = (id: string, v: string) => document.querySelectorAll(`#${id} button`).forEach((b) => b.setAttribute('aria-pressed', String((b as HTMLElement).dataset.v === v)));
function ui() {
  seg('modes', mode); seg('floors', floor); seg('blds', bld); seg('schemes', scheme);
  document.querySelectorAll('#shows button').forEach((b) => b.setAttribute('aria-pressed', String(show[(b as HTMLElement).dataset.v as keyof typeof show])));
  seg('demoSeg', demo ? 'demo' : '');
  $('#demoHud').hidden = !demo;
  $('#demoIO').hidden = !demo;
  $('#demoFlow').hidden = !demo;
  const extView = visibleLvs().length === 0;
  $('#schemes').hidden = !extView; $('#schemeLbl').hidden = !extView;
  $('#help').innerHTML = HELP()[mode];
  svg.toggleAttribute('hidden', mode !== 'plan');
  $('#north').hidden = mode !== 'plan';
  stage.classList.toggle('walking', mode === 'walk');
  stage.classList.toggle('mlock', mode === 'walk' && document.pointerLockElement === renderer.domElement);
  person.visible = mode === 'walk';
  if (mode !== 'walk' && document.pointerLockElement) document.exitPointerLock();
  const fov = mode === 'walk' ? TP_FOV : ORBIT_FOV;
  if (cam.fov !== fov) { cam.fov = fov; cam.updateProjectionMatrix(); }
  joyEl.hidden = !(coarse && mode === 'walk');
  $('#legend').hidden = extView;
  orbit.enabled = mode === 'bird' || mode === 'layers';
  document.querySelectorAll('#floorsPane .row').forEach((r) => {
    const el = r as HTMLElement;
    el.setAttribute('aria-current', String(el.dataset.lv === (mode === 'walk' || mode === 'plan' ? curLv() : floor) && (bld === 'both' || el.dataset.b === bld || el.dataset.b === 'link')));
  });
}
function renderLegend() {
  $('#legend').innerHTML = Object.entries(DEPT).map(([k, c]) => `<span><i style="background:${c}"></i>${LANG === 'en' ? DEPT_EN[k] : k}</span>`).join('')
    + `<span><i style="background:#c8e4d5"></i>${tr('无尘车间', 'Cleanroom')}</span>`
    + (fitoutRelease ? `<span><i style="background:#a2b8b7"></i>${tr('岩棉芯洁净彩钢板','Cleanroom panels')}</span>` : `<span><i style="background:${OH_COLOR}"></i>${tr('天车轨道（示意）', 'Overhead cart rail (concept)')}</span>`)
    + `<span><i style="background:#b3cfed"></i>${tr('装配式可拆装隔墙', 'Demountable modular partition')}</span>`   // 11-19 26栋2F 冲磁房、排废房
    + (show.ph ? `<span><i style="background:transparent;border:2px solid #2e8cff"></i>${tr('设备占位框（设备尺寸表 长×宽×高）', 'Equipment size box (L × W × H from the size list)')}</span>` : '')
    + (show.fit ? `<span class="br"></span><b class="vmh">${fitoutRelease?tr('装修及机电','Finishes and MEP'):tr('装修（匠芯图）', 'Fit-out (contractor)')}</b>`
      + `<span><i style="background:${FIT_COLOR.lamp};border:1px solid #c9b96a"></i>${tr('灯具', 'Lights')}</span>`
      + `<span><i style="background:${FIT_COLOR.ac};border:1px solid #8a96a2"></i>${tr('空调天花机', 'AC cassette')}</span>`
      + `<span><i style="background:${FIT_COLOR.pipe}"></i>${fitoutRelease?tr('风管与桥架','Ducts and cable trays'):tr('冷媒管（示意）', 'Refrigerant pipe (indicative)')}</span>` : '')
    + (show.ceil && !fitoutRelease && L.CEIL26 ? `<span class="br"></span><b class="vmh">${(L.CEIL26.none ? tr(`26栋1F 洁净区送回风（${L.CEIL26.cls}，不吊顶，示意）`, `Bldg 26 1F cleanroom air terminals (${L.CEIL26.cls_en}, no suspended ceiling, concept)`) : tr(`26栋1F 洁净吊顶（${L.CEIL26.cls}，示意）`, `Bldg 26 1F clean ceiling (${L.CEIL26.cls_en}, concept)`))}</b>`
      + `<span><i style="background:#ffffff;border:1px solid #9fb4c2"></i>${tr('高效送风口', 'HEPA supply diffuser')}</span>`
      + `<span><i style="background:#4a555c"></i>${tr('低位回风口 / 回风柱', 'Low-level return grille / return-air column')}</span>` : '')
    + (show.vis ? `<span class="br"></span><b class="vmh">${tr('目视化', 'Visual mgmt')}</b>` + [...VM_STD, ...SITE_STD].map(([sw, zh, en]) => `<span><i style="background:${sw}"></i>${tr(zh, en)}</span>`).join('') : '');
}

async function setMode(m: Mode) {
  const prev = mode;
  mode = m;
  if (m === 'walk') {
    await apply();
    const b = bld === '28' ? '28' : bld === '26' ? '26' : prev === 'walk' ? whichBld() : '26';
    await enterWalk(b, curLv());
  } else {
    OBS = null; keys.clear();
    await apply();
    frame();
  }
  ui();
}
async function setFloor(f: 'all' | Lv) {
  floor = f;
  await apply();
  if (mode === 'walk') await enterWalk(bld === 'both' ? whichBld() : bld, curLv(), true);
  else frame();
  ui();
}
async function setBld(b: 'both' | Bld) {
  bld = b;
  if (mode === 'walk' && b !== 'both') await enterWalk(b, curLv());
  else frame();
  ui();
}
const bind = (id: string, fn: (v: string) => void) => document.querySelectorAll(`#${id} button`).forEach((b) => b.addEventListener('click', () => fn((b as HTMLElement).dataset.v!)));
bind('modes', (v) => void setMode(v as Mode));
bind('floors', (v) => void setFloor(v as 'all' | Lv));
bind('blds', (v) => void setBld(v as 'both' | Bld));
bind('schemes', (v) => { scheme = v; void apply(); });
if(fitoutRelease) {
  for(const [v,zh,en] of [['ceil','吊顶','Ceilings'],['fit','灯 / 机电','Lights / MEP']]){
    const button=document.querySelector<HTMLElement>('#shows [data-v="'+v+'"]')!;
    setTip(button,zh,en);
    button.querySelector('[lang=zh]')!.textContent=zh;
    button.querySelector('[lang=en]')!.textContent=en;
  }
}
bind('shows', (v) => { const k = v as keyof typeof show; show[k] = !show[k]; if (k === 'vis' || k === 'fit' || k === 'ph' || k === 'ceil') renderLegend(); if (k === 'fit') fit.setVisible(show.fit); if (k === 'ceil') ceil1.visible = show.ceil; if (k === 'ph') phObjs.forEach((o) => { o.visible = show.ph; }); void apply(); });

// ---------------- 演示模式（11-04）：1F 跑仓储系统同一套调度仿真，AMR、仓储机器人按路线搬运、上架、出库，一直播放
// 仿真和动态物体见 ../demo-src/live.ts（和无人仓储演示页共用）；第一次打开时建好并预热 8 分钟，之后只是显示 / 隐藏
const DEMO_SPEED = 3;
const dyn = new THREE.Group();
f1.add(dyn);
// 垂直输送机演示（./vlift.ts）：1F 装箱上升、楼上出箱；跟着演示模式显示，楼上各层模型载入时挂上去
// 天车（./overhead.ts，11-10）：楼上每层一条轨道、一台小车，在出箱口上方抓箱，沿轨道送到各线线头放下；代替原来每层一台地面接箱机器人（bots: false）。
// 轨道和接料位一直显示，小车只在演示模式里动
setVLiftH1({ 26: LVB('2F', '26'), 28: LVB('2F', '28') });   // 11-17：1F 层高按栋（实测）
const vl = createVLift(f1, ORG, { bots: false });
const oh = createOverhead(vl);
const ceil1 = createCleanCeiling(fitoutRelease?null:L.CEIL26);           // 12-02 26栋1F 百万级无尘车间的洁净吊顶（顶栏「洁净吊顶」开关）
ceil1.visible = show.ceil; f1.add(ceil1);
for (const b of BLDS) {                                // 11-30 1F 也挂装修图层（灯、空调）：1F 的场景在 f1 里，用世界坐标，按楼的原点平移
  const [ox, oy] = ORG(b), g1 = new THREE.Group();
  g1.position.set(ox, 0, -oy); f1.add(g1); fit.attach(`${b}-1F`, g1);
}
// 流程演示（./story.ts，11-10）：产线叫料 / 产线完成进老化房 / 包装完成进成品仓，镜头跟着一箱货走，右上角面板列步骤
const story = createStory({
  scene, f1, live: () => live, vl, oh, WH: L.WH, WORKSTATIONS: L.WORKSTATIONS as never, NY: L.NY, UNMANNED: !!(L as unknown as { UNMANNED?: boolean }).UNMANNED,
  PASS: (L as unknown as { PASS28?: { route: number[][] } | null }).PASS28 ?? null,   // 11-19 26栋 成品托走 1F 室内连廊
  org: ORG, level: (lv: Lv, b?: Bld) => lift(lv, b ?? '28'),   // 不给楼就是 28栋（11-19 加了 26栋3F 成品那段）
  up: (b, lv) => loadUp(b, lv),
  view: async (b, lv) => { if (mode !== 'bird') { mode = 'bird'; OBS = null; keys.clear(); } bld = b; floor = lv; await apply(); ui(); },
  fly: (p, off) => flyTo(p.clone().add(off ?? new THREE.Vector3(-9, 11, 10)), p.clone()),   // 12-04 off：吊装演示从东南看南立面
  tr, onChange: renderFlow,
  crane26: L.CRANE26, cranes: cranes1, cells: cells1, zones26: L.ZONES26, loop26: (L as unknown as { AMR_LOOP?: number[][] }).AMR_LOOP, rooms26: (L as unknown as { ROOMS26: Array<{ name: string; racks?: number[][]; benches?: number[][] }> }).ROOMS26,   // 12-02 26栋1F 行车换模（moldE / moldM）
});
function renderFlow() {
  $('#flowSteps').innerHTML = story.html();
  $('#flowStop').hidden = !story.shown;
  document.querySelectorAll('#demoFlow button[data-s]').forEach((b) => {
    (b as HTMLButtonElement).disabled = story.active;
    b.setAttribute('aria-pressed', String(story.shown && story.name === (b as HTMLElement).dataset.s));
  });
}
const _fd = new THREE.Vector3();
async function setDemo(on: boolean) {
  demo = on;
  if (on && !live) {
    loadingEl.hidden = false; loadingEl.textContent = tr('正在启动演示…', 'Starting the demo…');
    await new Promise((r) => setTimeout(r, 30));                      // 先让提示画出来，预热要约 1 秒
    live = createLive(dyn, L, mats1, cells1);
    live.sync();
    if (!busy) loadingEl.hidden = true;
  }
  dyn.visible = on;
  fgStatic.visible = !on;                               // 成品托盘货架上的货：演示时按仿真画（dyn 里），不演示时画满
  vl.setVisible(on);
  if (!on) { story.stop(); updateAndons(); }               // 安灯回到全绿
  if (on && !visibleLvs().includes('1F')) { if (mode === 'plan') mode = 'bird'; await setFloor('1F'); }
  markShadow();
  renderHud();
  ui();
}
function renderHud() {
  if (!live) return;
  const s = live.stats;
  // 成品 / 物料 / 包材 出入库按钮旁的计数：已完成 + 排队中
  const TK = live.truckInfo();
  for (const c of ['fg', 'mat', 'pack'] as const) {
    if (c === 'fg' && TK.on) {       // 成品整托：货车 + 叉车机器人（11-12）
      const t = TK.truck, q = TK.queued;
      const st = t ? (t.phase === 'in' ? (t.rev ? ['货车倒车到门口', 'truck backing up to the door'] : ['货车进场', 'truck arriving']) : t.phase === 'out' ? ['货车离场', 'truck leaving']
        : t.kind === 'in' ? [`卸货 ${t.done}/${t.n}`, `unloading ${t.done}/${t.n}`] : [`装车 ${t.done}/${t.n}`, `loading ${t.done}/${t.n}`]) : null;
      const sg = TK.staged ? [` · 备货位 ${TK.staged} 托`, ` · ${TK.staged} staged`] : ['', ''];
      $('#io-fg').innerHTML = tr(`入 <b>${TK.fgIn}</b> 托 · 出 <b>${TK.fgOut}</b> 托${st ? ' · ' + st[0] : ''}${sg[0]}${q ? ` · 排队 ${q} 车` : ''}`,
        `in <b>${TK.fgIn}</b> · out <b>${TK.fgOut}</b> pallets${st ? ' · ' + st[1] : ''}${sg[1]}${q ? ` · ${q} queued` : ''}`);
      continue;
    }
    const v = live.io[c], q = v.pin + (v.pout - v.out);
    $('#io-' + c).innerHTML = tr(`入 <b>${v.in}</b> · 出 <b>${v.out}</b>${q > 0 ? ` · 排队 ${q}` : ''}`, `in <b>${v.in}</b> · out <b>${v.out}</b>${q > 0 ? ` · queued ${q}` : ''}`);
  }
  $('#demoHud').innerHTML = tr(
    `演示中 · <b>${live.clockStr(live.simT)}</b> · ${DEMO_SPEED} 倍速 · 入库 <b>${s.put}</b> 箱 · 出库 <b>${s.out}</b> 箱 · 拣选 <b>${s.pick}</b> 次 · 天车送到楼上线头 <b>${oh.delivered}</b> 箱`,
    `Demo running · <b>${live.clockStr(live.simT)}</b> · ${DEMO_SPEED}× · put away <b>${s.put}</b> · retrieved <b>${s.out}</b> · picks <b>${s.pick}</b> · overhead carts to line heads <b>${oh.delivered}</b>`);
}
bind('demoSeg', () => void setDemo(!demo));
document.querySelectorAll('#demoFlow button[data-s]').forEach((b) => b.addEventListener('click', () => void story.start((b as HTMLElement).dataset.s as StoryName)));
$('#flowStop').addEventListener('click', () => story.stop());
// 成品 / 物料 / 包材 出入库按钮（11-10）：每点一次下 6 箱，见 ../demo-src/live.ts 的 order()
document.querySelectorAll('#demoIO button').forEach((b) => b.addEventListener('click', () => {
  const d = (b as HTMLElement).dataset;
  if (!live) return;
  const idle = !live.truckInfo().truck && !live.truckInfo().queued;
  live.order(d.c as 'fg' | 'mat' | 'pack', d.d as 'in' | 'out', 6);
  // 成品整托：第一辆车叫来时把镜头转到西南门口（货车倒车停的地方、门里的托盘货架都看得到）
  if (d.c === 'fg' && live.truckInfo().on && idle && mode !== 'walk' && mode !== 'plan') flyTo(new THREE.Vector3(-22, 26, -20), new THREE.Vector3(-4, 0, -38));
  renderHud();
}));

// 左侧：楼层清单
const LV_ORDER: Lv[] = ['1F', '2F', '3F'];
function chipsOf(f: FloorInfo) {
  return f.rooms.filter((r) => !r.sub && r.kind !== 'core' && r.kind !== 'passage' && r.area >= 10).sort((a, b) => b.area - a.area).slice(0, 6)
    .map((r) => `<span><i style="background:${DEPT[r.dept] ?? DEPT['公共']}"></i>${esc(rn(r))} ${r.area.toFixed(0)}</span>`).join('');
}
const USE: Record<Bld, [string, string]> = { '26': ['注塑 · 生产', 'Molding · production'], '28': ['仓库 · 生产 · 办公', 'Warehouse · production · offices'] };
function renderFloors() {
$('#floorsPane').innerHTML = BLDS.map((b) => `<div class="bld">${bn(b)}<small>${tr(...USE[b])} · ${(D.buildings[b] as { size?: number[] }).size?.[0] ?? 27} × ${(D.buildings[b] as { size?: number[] }).size?.[1] ?? 50} m</small></div>` + LV_ORDER.map((lv) => {
  const f = D.floors[`${b}-${lv}`];
  const chips = lv === '1F' ? f.rooms.filter((r) => r.sub && r.kind !== 'core' && !r.width && r.area >= 12).sort((x, y) => y.area - x.area).slice(0, 6).map((r) => `<span><i style="background:${DEPT['公共']}"></i>${esc(rn(r))} ${r.area.toFixed(0)}</span>`).join('') : chipsOf(f);
  const title = tr(f.title, f.title_en), sub = tr(f.sub, f.sub_en);
  return `<button class="row" data-b="${b}" data-lv="${lv}"><div class="h"><b>${lv}</b><span>${esc(title)}</span></div>${sub ? `<div class="s">${esc(sub)}</div>` : ''}<div class="chips">${chips}</div></button>`;
}).join('')).join('') + `<div class="bld">${tr('连廊', 'Bridges')}<small>${tr('两栋之间', 'between the buildings')}</small></div>` + (['1F'] as Lv[]).map((lv) =>
  `<button class="row" data-b="link" data-lv="${lv}"><div class="h"><b>${lv}</b><span>${esc(tr(D.links[lv].name, D.links[lv].name_en))}</span></div><div class="s">${esc(tr(D.links[lv].note, D.links[lv].note_en))}</div></button>`).join('') +
  `<p class="note">${tr('面积单位 m²，是平面图上量的，不是报价。1F 按仓储系统的布局；2F / 3F 按装修公司实测平面布置图（2026-11-13）还原，面积按隔墙中心线算，比图上标的内净面积大 1–5 %。',
    'Areas in m², measured on plan; not a quotation. 1F follows the warehouse-system layout; 2F / 3F are reproduced from the contractor\'s surveyed layout plans (2026-11-13), with areas to wall centrelines, 1–5 % above the net figures on the drawings.')}</p>`
  + `<p class="note">${tr('天车（空中输送小车）是示意：在有产线的 26栋2F、26栋3F、28栋2F（26栋2F 的产线台装修图上没有，是按旧排布补的），每层一条吊在梁下的轨道、一台小车，在垂直输送机出箱口抓周转箱（26栋 那台 12-02 拆掉，改在原位置的人工接料台抓，箱子推车从货梯送上来），送到各条产线线头的接料位。最低梁底二层 3.2 m、三层 3.6 m（2026-11-13 提供），两层的轨道都按 3.2 m 定在 2.85 m 高，吊着的箱底离地约 2.24 m；梁下留多少给吊挂件待厂家定。12-16 起避开人流：主干不沿主通道、走廊走（26栋2F 在走廊东边的车间（中），26栋3F、28栋2F 在线1/线2 和线3/线4 之间的背靠背过道），主通道、走廊每层只垂直横穿两处；小车不从工位头顶过，箱子放在线头外接的接料台上；路线、台数、道岔和空箱回流待厂家设计。1F 没有天车（最低梁底 4.3 m，仓储机器人高 3.6 m，上方净空不够）。',
    'The overhead carts are a concept, on the floors with production lines, Bldg 26 2F and 3F and Bldg 28 2F (the Bldg 26 2F line benches are not on the contractor\'s plan and were added back from the earlier layout): each has one rail hung below the beams and one cart; it picks totes at the vertical-conveyor outlet (in Bldg 26 that conveyor was removed on 2 Dec: the cart picks at a manual table in the same place, totes come up by trolley in the freight lift) and sets them down at the head of each line. The lowest beam soffit is 3.2 m on 2F and 3.6 m on 3F (provided 2026-11-13); on both floors the rail is set for 3.2 m, at 2.85 m, with the bottom of a carried tote about 2.24 m above the floor; the hanger allowance under the beams is for the vendor to confirm. Since 16 Dec the route keeps clear of foot traffic: the trunk does not run along the main aisle or corridor (Bldg 26 2F: in the middle workshop east of the corridor; Bldg 26 3F and Bldg 28 2F: in the back-to-back aisle between lines 1/2 and 3/4), crossing the main aisle or corridor at right angles only twice per floor; carts never pass over operators, and totes are set down on transfer tables outside the line heads. Route, number of carts, switches and empty-tote return are for the vendor to design. No overhead carts on 1F (lowest beam soffit 4.3 m, warehouse robots 3.6 m tall, too little headroom).')}</p>`
  // 12-02 26栋 1F 两排行车
  + (CRANES.length ? `<p class="note">${tr('26栋 1F 两排行车（换模用，示意）：行车开不过柱子，所以各占一个柱跨——行车 1 在 9、18 号柱列之间、东排上方：东排 12-02 掉头（射台朝西、去掉参观通道）以后，吊钩还够得到东排模具位；180T（东排 5 台，含清单外加的 1 台，机身长 5.6 m）锁模端东边到 18 号柱列还有约 1.9 m，模具车可以从东车道拐进来停在这里（吊钩够得到，按模型尺寸算，见流程演示「东排换模」）；250T、280T 双色机、350T、450T 的锁模端已经到吊钩极限或以外，这四台怎么换模待注塑部定；行车 2 在西墙和 9 号柱列之间管中排，吊钩够得到人行通道和中排模具位（西侧装卸口 12-02 封过、12-03 恢复开门）。轨道梁坐在柱子上新加的钢牛腿上（要结构复核），平面图上虚线框是吊钩够得到的范围。最低梁底 4.3 m，主梁顶约 4.18 m，用低净空葫芦，吊钩收到最高约 3.05 m；模具能不能从拉杆上方吊进去、吨位（东排 5 t、中排 3 t 是估的），待行车厂家和注塑部按实机、最重的模具核。两排射台背对背，共用中间一条架空管廊（照别家注塑车间的做法：物料主管、冷却水、压缩空气、电缆桥架，底下封板；底约 2.25 m、顶约 2.75 m），每台机旁边落一组阀门、压力表和插座。管廊上面是行车，不能从楼板吊，画成搭在 9 号柱列柱子的牛腿上（要结构复核）。东排射台头在 lx 10.15，锁模端朝东：180T、250T 整台在 18 号柱列以西，350T、450T 伸到柱列线上（插在柱子之间）。东墙边模仓 + 模具保养维修那两跨（洁净隔墙外）装行车 3（电动单梁，约 3 t，跨度约 3.66 m）：东轨借东墙四根壁柱（ly 25.02–46.06），柱上加牛腿（和行车 1、2 一样）；西轨坐 5 根新立的独立钢柱（东侧通道和西排模具架之间），模具架背后那一跨加交叉支撑；不吊楼板，整个模仓和保养区都吊得到。从模具架、保养台吊上吊下，放上模具车。牛腿、钢柱、柱脚由行车厂家出图，要结构复核。',
    'Two overhead cranes in Bldg 26 1F (for mould changes, indicative): a crane cannot pass the columns, so each takes one column bay — Crane 1 sits between column lines 9 and 18 above the east row: since the east row was turned round on 2 Dec (injection ends west, visitor aisle removed) its hook still reaches the east-row mould positions; behind the clamp end of each 180 t machine (5 in the east row, including 1 added beyond the list, 5.6 m long) there is about 1.9 m up to column line 18 where a mould cart can pull in from the east lane, inside the hook reach (by the model dimensions; see the “east row mould change” demo); the clamp ends of the 250 t, 280 t two-shot, 350 t and 450 t machines are at or beyond the hook limit, so how those four change moulds is for the moulding department to decide; Crane 2 between the west wall and column line 9 serves the middle row, reaching the walkway and the middle-row mould positions (the west loading dock was walled up on 2 Dec and reopened on 3 Dec). Runway beams sit on new steel brackets on the existing columns (structural check needed); the dashed outline on the plan is the hook reach. Lowest beam soffit 4.3 m, girder top about 4.18 m, low-headroom hoist, hook at most about 3.05 m; whether moulds can be lifted in over the tie bars, and the capacities (5 t east, 3 t middle, estimates), are for the crane vendor and the moulding department to check against the real machines and the heaviest moulds. The two rows stand back to back and share one overhead utility bridge between them (as in other moulding shops: material main, cooling water, compressed air, cable tray, closed underneath; about 2.25 m to 2.75 m above the floor) with a set of valves, gauges and a socket dropped at each machine. With the cranes above it cannot hang from the slab, so it is drawn on brackets off the columns of line 9 (structural check needed). The east row\'s injection ends are at lx 10.15 with the clamp ends to the east: the 180 t and 250 t machines are wholly west of column line 18; the 350 t / 450 t reach the column line (set between the columns). The mould store / maintenance bays by the east wall (outside the clean partition) get Crane 3 (single girder, about 3 t, span about 3.66 m): the east runway sits on new steel corbels on four east-wall pilasters (y 25.02–46.06, like cranes 1 and 2); the west runway sits on 5 new steel posts between the east aisle and the west row of racks, cross-braced in the bay behind the racks. Nothing hangs from the slab, and it covers the whole mould store and maintenance bay. It lifts moulds on and off the racks and the bench and onto the mould cart. Corbels, posts and footings to be designed by the crane vendor and checked by a structural engineer.')}</p>` : '')
  // 11-27 目视化标准（./visual.ts 的 VM_STD）
  + `<div class="bld">${tr('目视化标准', 'Visual management standard')}<small>${tr('顶栏「目视化」开关', 'top bar: Visual mgmt')}</small></div><ul class="vmstd">`
  + [...VM_STD, ...SITE_STD].map(([sw, zh, en, szh, sen]) => `<li><i style="background:${sw}"></i><span><b>${tr(zh, en)}</b> ${tr(szh, sen)}</span></li>`).join('') + '</ul>'
  + `<p class="note">${tr('另有：区域吊牌（中英双语，色条 蓝 生产、青 仓储、紫 检验 / 实验、灰 办公 / 公共，品质区同地面颜色）、门旁安全标志（当心触电、禁止烟火、当心磁场、防静电区、洁净区更衣风淋）、注塑机机台号牌、26栋1F 生产状态电子看板、28栋1F 库区看板、产线线头来料位 / 线尾完成位。'
    + '全部由布局数据自动生成，跟着布局改；位置、数量是示意，看板数据栏空着待填（机台状态按布局里的现有 / 新增 / 预留）。灭火器按直线 15 m 半径覆盖布点（GB 50140 中危险级 A 类场所手提式最大保护距离 20 m），疏散指示、安全标志要由消防设计按 GB 51309、GB 2894 复核。演示时天车往哪条线送箱，那条线的安灯亮黄（叫料）。',
    'Also: hanging zone signs (Chinese / English; colour tab blue production, teal storage, purple inspection / lab, grey office / shared, quality zones as on the floor), safety signs by doors (electricity, no naked flames, magnetic field, ESD area, cleanroom gowning), moulding-machine number plates, a status screen in Bldg 26 1F, a zone board in Bldg 28 1F, and infeed / output spots at the line ends. '
    + 'Everything is generated from the layout data and follows it; positions and quantities are indicative and the board figures are left blank (machine status follows existing / new / reserved in the layout). Extinguishers are placed for a 15 m straight-line radius (GB 50140 allows 20 m for portable units in ordinary-hazard class A areas); evacuation signs and safety signs are for the fire-protection design to check against GB 51309 and GB 2894. In the demo, the line an overhead cart is delivering to shows a yellow andon (calling for material).')}</p>`;
document.querySelectorAll('#floorsPane .row').forEach((r) => r.addEventListener('click', async () => {
  const el = r as HTMLElement;
  bld = el.dataset.b === 'link' ? 'both' : (el.dataset.b as Bld);
  if (mode === 'bird' || mode === 'layers' || mode === 'plan' || mode === 'walk') await setFloor(el.dataset.lv as Lv);
  $('#side').classList.remove('open');
}));
}

// 左侧：外景图
// 外景图：[方案键, 中文标题, 英文标题, [[图, 中文说明, 英文说明]]]
const SW: [string, string] = ['西南鸟瞰', 'SW aerial'], NW: [string, string] = ['西北鸟瞰', 'NW aerial'], GATE: [string, string] = ['大门', 'Main gate'];
const B1G: [string, string] = ['26栋 大门侧', 'Bldg 26, gate side'], B1D: [string, string] = ['26栋 卸货口', 'Bldg 26, loading dock'];
const B2E: [string, string] = ['28栋 门廊', 'Bldg 28, entrance'], B2Y: [string, string] = ['28栋 院子', 'Bldg 28, yard'], DORM: [string, string] = ['宿舍', 'Dormitory'];
const GAL: Array<[string, string, string, Array<[string, [string, string]]>]> = [
  ['eco', '经济版（只刷漆，窗和门不动）', 'Economy (repaint only, windows and doors unchanged)', [['img/eco-aerial-sw.jpg', SW], ['img/eco-aerial-nw.jpg', NW],
    ['img/eco-gate.jpg', GATE], ['img/eco-b1-gate.jpg', B1G], ['img/eco-b1-dock.jpg', B1D], ['img/eco-b2-entry.jpg', B2E], ['img/eco-b2-yard.jpg', B2Y], ['img/eco-dorm.jpg', DORM]]],
  ['s1', '方案一（横向窗带）', 'Option 1 (horizontal window bands)', [['img/s1-aerial-sw.jpg', SW], ['img/s1-aerial-nw.jpg', NW], ['img/s1-gate.jpg', GATE],
    ['img/s1-b1-gate.jpg', B1G], ['img/s1-b1-dock.jpg', B1D], ['img/s1-b2-entry.jpg', B2E], ['img/s1-b2-yard.jpg', B2Y], ['img/s1-roof-garden.jpg', ['平台屋顶花园', 'Platform roof garden']]]],
  ['', '方案一 · 夜景', 'Option 1 · night', [['img/night-aerial-sw.jpg', SW], ['img/night-gate.jpg', GATE], ['img/night-b1-gate.jpg', B1G], ['img/night-b2-entry.jpg', B2E]]],
  ['asis', '现状', 'As is', [['img/asis-aerial-sw.jpg', SW], ['img/asis-aerial-nw.jpg', NW], ['img/asis-b1-gate.jpg', B1G], ['img/asis-b2-entry.jpg', B2E],
    ['img/asis-b2-yard.jpg', B2Y], ['img/asis-dorm.jpg', DORM]]],
  ['', '首层布局', 'Ground-floor layout', [['layout2/aerial-both.jpg', ['1F 剖切鸟瞰：注塑、仓库、AGV 连廊', '1F cutaway aerial: molding, warehouse, AGV bridge']]]],
  ['', '总平面', 'Site plan', [['img/siteplan.jpg', ['厂区总平面（俯视）', 'Site plan (top view)']]]],
];
function renderExt() {
$('#extPane').innerHTML = '<div class="gal">' + GAL.map(([k, hz, he, imgs]) => {
  const h = tr(hz, he);
  return `<h3>${esc(h)}${k ? ` <button class="seg" data-scheme="${k}" style="font:inherit;font-size:0.75rem;padding:0 8px;border-radius:5px;cursor:pointer;color:var(--accent)">${tr('在三维里看', 'View in 3D')}</button>` : ''}</h3><div class="g">` +
    imgs.map(([src, c]) => { const cap = tr(...c); return `<figure data-src="${src}" data-cap="${esc(h)} · ${esc(cap)}"><img src="${src}" alt="${esc(cap)}" loading="lazy"><figcaption>${esc(cap)}</figcaption></figure>`; }).join('') + '</div>';
}).join('') +
  `<p class="note" style="padding:0">${tr('外景效果图（11-04 按凯颜集团标识重新渲染）没有画 1F AGV 连廊；三维里有。外墙方案还没定。',
    'The exterior renders (re-rendered on 11-04 with the 凯颜集团 signage) do not show the 1F AGV bridge; the 3D model does. The facade option is not decided yet.')}</p></div>`;
document.querySelectorAll('#extPane figure').forEach((f) => f.addEventListener('click', () => {
  const el = f as HTMLElement; ($('#lbImg') as HTMLImageElement).src = el.dataset.src!; $('#lbCap').textContent = el.dataset.cap!; $('#lb').hidden = false;
}));
$('#lb').addEventListener('click', () => { $('#lb').hidden = true; });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') $('#lb').hidden = true; });
document.querySelectorAll('#extPane [data-scheme]').forEach((b) => b.addEventListener('click', async () => {
  scheme = (b as HTMLElement).dataset.scheme!; floor = 'all';
  if (mode !== 'bird') await setMode('bird'); else { await apply(); frame(); }
  $('#side').classList.remove('open');
}));
}
document.querySelectorAll('.tab').forEach((t) => t.addEventListener('click', () => {
  document.querySelectorAll('.tab').forEach((x) => x.setAttribute('aria-selected', String(x === t)));
  document.querySelectorAll('aside .pane').forEach((p) => { (p as HTMLElement).hidden = p.id !== (t as HTMLElement).dataset.p; });
}));
$('#sideToggle').addEventListener('click', () => $('#side').classList.toggle('open'));

function setLang(l: 'zh' | 'en') {
  LANG = l;
  document.documentElement.dataset.lang = l;
  document.documentElement.lang = l === 'en' ? 'en' : 'zh-CN';
  seg('langs', l);
  for (const lb of labs) labText(lb);
  renderLegend(); renderFloors(); renderExt(); renderFlow();
  if (!loadingEl.hidden && !loadFailed) loadingEl.textContent = tr('正在载入模型…', 'Loading model…');
  $('#north').title = tr('北', 'N');
  for (const t of upTexts) t.visible = show.labels && mode !== 'plan' && t.userData.en === (l === 'en');
  langChanged();
  ui();
}
bind('langs', (v) => { saveLang(v as 'zh' | 'en'); setLang(v as 'zh' | 'en'); });
setLang(LANG);

// ---------------------------------------------------------------- 循环
function resize() {
  const r = stage.getBoundingClientRect();
  W = Math.max(1, r.width); H = Math.max(1, r.height);
  renderer.setSize(W, H, false);
  cam.aspect = W / H; cam.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(stage);
resize();
const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.1);
  if (demo && live) {
    let simDt = dt * DEMO_SPEED;
    while (simDt > 1e-6) { const d = Math.min(0.1, simDt); live.step(d); vl.step(d); oh.step(d); story.step(d); simDt -= d; }
    live.sync(); vl.sync(); oh.sync(); updateAndons();
    hudT += dt; if (hudT > 0.5) { hudT = 0; renderHud(); if (story.active) renderFlow(); }
    if (story.active && mode !== 'bird') story.stop();            // 换到平面 / 漫游 / 分层就不跟了
  }
  let c: THREE.Camera = cam;
  if (mode === 'plan') {
    updateOcam(); c = ocam;
    drawPlan();
  } else if (mode === 'walk') {
    placeWalkCam(dt, moveStep(dt));
  } else {
    if (tween) {
      tween.k = Math.min(1, tween.k + dt / 1.0);
      const e = tween.k < 0.5 ? 2 * tween.k * tween.k : 1 - Math.pow(-2 * tween.k + 2, 2) / 2;
      cam.position.lerpVectors(tween.p0, tween.p1, e); orbit.target.lerpVectors(tween.t0, tween.t1, e);
      if (tween.k >= 1) tween = null;
    }
    const fp = demo ? story.focus() : null;                       // 流程演示：镜头和观察点一起平移着跟那一箱，拖动、缩放照常能用
    if (fp && !tween) { _fd.copy(fp).sub(orbit.target).multiplyScalar(1 - Math.exp(-dt * 3.5)); orbit.target.add(_fd); cam.position.add(_fd); }
    orbit.update();
  }
  shadowT += dt;
  if (shadowDirty > 0 || (demo && shadowT >= 0.25)) { renderer.shadowMap.needsUpdate = true; shadowT = 0; if (shadowDirty > 0) shadowDirty--; }
  fittedView(c);
  renderer.render(scene, c);
  placeLabels(c, W, H);
});
orbit.addEventListener('start', () => { tween = null; });
cam.position.set(12, 0, -25).add(new THREE.Vector3(-78, 70, 72).multiplyScalar(narrowK())); orbit.target.set(12, 0, -25); orbit.update();
void apply().then(() => { frame(); ui(); if (!/nodemo/.test(location.hash)) void setDemo(true); });   // 默认进演示模式；#nodemo 可关

// 本地测试页（build.mjs 另打一份 __DEBUG__ = true 的 _test_campus.html）用：直接摆漫游位置、按住键、单步走
declare const __DEBUG__: boolean;
if (__DEBUG__) (window as unknown as Record<string, unknown>).__c = { st, keys, moveStep, curLv, get obs() { return OBS; }, setDemo, get live() { return live; }, get dyn() { return dyn; }, vl, oh, story, cam, orbit, visObjs, renderer, scene, loadUp, wb: () => walkBoxes(L), draw: () => { renderer.render(scene, cam); placeLabels(cam, W, H); } };
