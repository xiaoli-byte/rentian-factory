/**
 * 无人仓储运行演示：直接用仓储管理系统的布局（layout.ts）、调度仿真（SimEngine）和数字孪生场景（scene.ts），
 * 页面里用一个简化的「仓储管理」代替后端：分配箱位、生成转运 / 上架 / 出库 / 空箱任务。打包见 build.mjs。
 * 坐标：平面 x 东、y 北（米），h 高度；three 坐标 = (x, h, -y)。
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { SLOT_COUNT, layoutJson } from '../../无人仓储系统/server/src/layout/layout';
import { P, buildStatic, materials, type Layout } from '../../无人仓储系统/web/src/twin/scene';
import { createLive } from './live';

const $ = (s: string) => document.querySelector(s) as HTMLElement;
const PI = Math.PI;
const isNarrow = matchMedia('(max-width: 640px)').matches;
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
const fmt = (n: number) => n.toLocaleString('zh-CN');
const L = layoutJson() as unknown as Layout;

// ============================================================ 三维场景（同仓储系统的数字孪生）
const vp = $('#vp');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, isNarrow ? 1.5 : 2));
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
vp.prepend(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, 1, 0.3, 700);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.maxPolarAngle = 1.48; controls.minDistance = 3; controls.maxDistance = 240;
scene.add(new THREE.HemisphereLight(0xf4f7fa, 0x8a8e86, 1.35));
const sun = new THREE.DirectionalLight(0xfff6ea, 2.4);
sun.position.set(-38, 95, 18); sun.target.position.set(12, 0, -25); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -72, right: 72, top: 72, bottom: -72, near: 20, far: 260 });
sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.03;
scene.add(sun, sun.target);
const mats = materials();
const SCENE = {
  light: { bg: 0xe6ecef, ground: 0xc9c6bd, floor1: 0xdcdad4, floor2: 0xcdd5cf },
  dark: { bg: 0x1c2328, ground: 0x24292d, floor1: 0x2c3236, floor2: 0x2a3330 },
};
function applyTheme() {
  const t = document.documentElement.dataset.theme;
  const dark = t ? t === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  const S = SCENE[dark ? 'dark' : 'light'];
  scene.background = new THREE.Color(S.bg); scene.fog = new THREE.Fog(S.bg, 160, 420);
  mats.ground.color.setHex(S.ground); mats.floor1.color.setHex(S.floor1); mats.floor2.color.setHex(S.floor2);
}
applyTheme();
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', applyTheme);
new MutationObserver(applyTheme).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

const { cells, fgStatic } = buildStatic(scene, L, mats);
fgStatic.visible = false;   // 成品托盘货架上的货按仿真画（live.ts 的 FgDyn）
// 调度仿真 + 简化仓储管理 + 动态物体（和厂区三维页的演示模式共用，见 live.ts）
const live = createLive(scene, L, mats, cells);
const { sim, step, stats, logs, toteAt, toteSlot, toteTask, cellDyn, robots, conv, SL, slotIdx, label, clockStr } = live;

// 标签
const labEls = L.labels.map(([t, p, big]) => {
  const e = document.createElement('span'); e.className = 'lab' + (big ? ' big' : ''); e.textContent = t; $('#labels').appendChild(e);
  return { e, p: new THREE.Vector3(p[0], p[2], -p[1]), near: big ? Infinity : /^[AB]\d\d /.test(t) ? 30 : 60 };
});
const robotLabs = new Map<string, HTMLElement>();
const _v = new THREE.Vector3();
function place(el: HTMLElement, p: THREE.Vector3, w: number, h: number, near: number) {
  const dist = camera.position.distanceTo(p); _v.copy(p).project(camera);
  const vis = _v.z < 1 && Math.abs(_v.x) < 1.05 && Math.abs(_v.y) < 1.05 && dist < near;
  el.style.display = vis ? '' : 'none';
  if (vis) el.style.transform = `translate(${((_v.x + 1) / 2) * w}px, ${((1 - _v.y) / 2) * h}px) translate(-50%, -100%)`;
}
const syncScene = () => live.sync((id) => {
  const lab = document.createElement('span'); lab.className = 'lab'; lab.textContent = id; $('#labels').appendChild(lab); robotLabs.set(id, lab);
});

// ============================================================ 视角
// 26栋（注塑）在南、y -30–20；28栋（仓库）在北、y 30–80
const VIEWS: Record<string, { p: number[]; t: number[] }> = {
  all: { p: [-44, -46, 76], t: [12, 25, 0] }, inj: { p: [-16, -32, 28], t: [13.5, -6, 0] }, link: { p: [30, 6, 18], t: [13.5, 25, 0.5] },
  rack: { p: [-10, 22, 18], t: [13, 46.5, 1] }, ws: { p: [-6, 44, 12], t: [5.6, 56.5, 1] }, rooms: { p: [-10, 98, 28], t: [11.5, 67, 0] },
};
const P3 = ([x, y, h]: number[]) => new THREE.Vector3(x, h, -y);
const smooth = (k: number) => k * k * (3 - 2 * k);
let camAnim: { p0: THREE.Vector3; t0: THREE.Vector3; p1: THREE.Vector3; t1: THREE.Vector3; k: number } | null = null;
function setView(name: string, instant = false) {
  const v = VIEWS[name]; if (!v) return;
  const p = P3(v.p), t = P3(v.t);
  if (isNarrow) p.sub(t).multiplyScalar(1.35).add(t);
  if (instant || reduceMotion) { camera.position.copy(p); controls.target.copy(t); controls.update(); return; }
  camAnim = { p0: camera.position.clone(), t0: controls.target.clone(), p1: p, t1: t, k: 0 };
}
setView('all', true);
document.querySelectorAll<HTMLElement>('[data-view]').forEach((b) => b.addEventListener('click', () => {
  stopFollow(); document.querySelectorAll('[data-view]').forEach((x) => x.classList.toggle('on', x === b)); setView(b.dataset.view!);
}));

// ============================================================ 跟随一箱产品
const JOURNEY = [
  '注塑 · 机械手取件 · 视觉检测', '自动装箱', '满箱放缓存架，等 AMR', 'AMR 在 26栋车间取箱', '过连廊送到 28栋（两头的门自动开）',
  '28栋入库输送线', '机器人上架', '货架存储', '机器人出库，送到西北工作站', '工作站拣选，备料经货梯上楼', '空箱送回注塑机',
];
const jEl = $('#journey');
jEl.innerHTML = JOURNEY.map((t, i) => `<li${i === 8 ? ' class="sep"' : ''}><span class="n">${String(i + 1).padStart(2, '0')}</span><b>${t}</b><span class="c" id="jc${i}"></span></li>`).join('');
const jLis = [...jEl.children] as HTMLElement[];
const marker = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.36, 16).rotateX(PI), new THREE.MeshStandardMaterial({ color: 0xe84f5c, emissive: 0xe84f5c, emissiveIntensity: 0.6 }));
marker.visible = false; scene.add(marker);
const btnFollow = $('#follow'), ftag = $('#ftag');
let follow: { code: string; cell: string } | null = null;
/** AMR 还在 26栋里（北墙 y = 20）算取箱，出了 26栋就算过连廊送 28栋 */
const in26 = (y: number) => y < 20.2;
/** 箱子现在的世界坐标和所处环节 */
function where(code: string, out: THREE.Vector3): number {
  const ref = toteAt.get(code) ?? '', [kind, a, b] = ref.split(':');
  if (kind === 'cell') { const D = cellDyn.get(a); if (!D) return -1; (b === 'box' ? D.box : D.buf[b === 'buf1' ? 1 : 0]).getWorldPosition(out); return b === 'box' ? 1 : 2; }
  if (kind === 'amr' || kind === 'acr') {
    const R = robots.get(a); if (!R) return -1;
    const m = b === 'car' ? R.carTote : R.slots[+(b ?? '0').replace('b', '') || 0];
    (m ?? R.g).getWorldPosition(out);
    return kind === 'acr' ? 6 : in26(-out.z) ? 3 : 4;
  }
  if (kind === 'conveyor') { const i = sim.snapshot().conv.findIndex((t) => t.code === code); if (i >= 0) conv[i].getWorldPosition(out); else out.copy(P(L.INBOUND.drop + L.WH.ox, L.INBOUND.ly + L.WH.oy, L.INBOUND.h)); return 5; }
  if (kind === 'slot') { const s = SL[slotIdx.get(a) ?? -1]; if (s) out.set(s.x, s.h, -s.y); return 7; }
  return -1;
}
function startFollow() {
  const best = [...sim.cells].filter((c) => c.box && c.state === 'run').sort((p, q) => q.box!.fill - p.box!.fill)[0];
  if (!best?.box) return;
  follow = { code: best.box.code, cell: best.g.id };
  document.querySelectorAll('[data-view]').forEach((x) => x.classList.remove('on'));
  const tp = where(follow.code, new THREE.Vector3()) >= 0 ? new THREE.Vector3() : null;
  if (tp) { where(follow.code, tp); camAnim = { p0: camera.position.clone(), t0: controls.target.clone(), p1: tp.clone().add(new THREE.Vector3(-6, 6.5, 5)), t1: tp, k: 0 }; }
  btnFollow.textContent = '停止跟随'; btnFollow.classList.add('on');
}
function stopFollow() { follow = null; marker.visible = false; ftag.hidden = true; btnFollow.textContent = '跟随一箱产品'; btnFollow.classList.remove('on'); }
btnFollow.addEventListener('click', () => (follow ? stopFollow() : startFollow()));

// ============================================================ 面板
const unitsEl = $('#units');
const ROB = sim.robots().map((r) => r.id);
unitsEl.innerHTML = ROB.map((id, i) => `<div class="u" id="u${i}"><b>${id.replace('ACR-', '机器人-')}</b><span></span></div>`).join('');
let speed = reduceMotion ? 0 : 3, lastSpeed = 3;
function refreshPanel() {
  $('#clock').textContent = clockStr(live.simT);
  $('#kIn').textContent = fmt(stats.put); $('#kOut').textContent = fmt(stats.out);
  $('#kInv').textContent = fmt(live.inventory); $('#kInvP').textContent = Math.round((live.inventory / SLOT_COUNT) * 100) + '%';
  $('#kPick').textContent = fmt(stats.pick);
  // 各环节现在有几箱
  const cnt = new Array(11).fill(0), v = new THREE.Vector3();
  for (const c of sim.cells) { if (c.box) cnt[1]++; cnt[2] += c.buf.filter((t) => t && t.full).length; }
  for (const r of sim.amrs) for (const t of r.slots) if (t && t.full) cnt[in26(r.y) ? 3 : 4]++;
  cnt[5] = sim.conv.A.length + sim.conv.B.length;
  for (const r of sim.acrs) for (const t of [...r.baskets, r.car]) if (t) { const tt = toteTask.get(t.code); if (tt === 'PUTAWAY') cnt[6]++; else if (tt === 'RETRIEVE') cnt[8]++; }
  for (const w of Object.values(sim.ws)) cnt[8] += w.shelf.filter(Boolean).length;
  let empty = sim.stand.length; for (const r of sim.amrs) empty += r.slots.filter((t) => t && !t.full).length;
  const pass = stats.inspected ? (100 * (1 - stats.ng / stats.inspected)).toFixed(1) + '% 合格' : '—';
  const vals = [pass, `${cnt[1]} 箱在装`, `${cnt[2]} 箱`, `${cnt[3]} 箱`, `${cnt[4]} 箱`, `${cnt[5]} 箱`, `${cnt[6]} 箱`, `${fmt(live.inventory)} / ${fmt(SLOT_COUNT)}`, `${cnt[8]} 箱`, `${fmt(stats.pick)} 箱次`, `${empty} 个空箱`];
  vals.forEach((t, i) => { const el = $('#jc' + i); if (el.textContent !== t) el.textContent = t; });
  sim.robots().forEach((r, i) => {
    const el = $('#u' + i), s = `${r.label} · ${Math.round(r.battery * 100)}%`, sp = el.lastChild as HTMLElement;
    if (sp.textContent !== s) sp.textContent = s;
    el.className = 'u ' + (r.label.includes('充电') ? 'chg' : r.label.includes('工作站') ? 'ws' : r.label === '待命' ? '' : 'run');
  });
  if (live.logDirty) { $('#log').innerHTML = logs.map(([t, m]) => `<li><time>${t}</time>${m}</li>`).join(''); live.logDirty = false; }
  let now = -1;
  if (follow) {
    now = where(follow.code, v);
    ftag.hidden = false;
    ftag.innerHTML = now === 7 ? `<b>已入库</b> · 箱位 ${toteSlot.get(follow.code) ?? ''}` : `<b>正在跟随</b> · 来自注塑机 ${label(follow.cell)} · ${JOURNEY[Math.max(0, now)]}`;
  }
  jLis.forEach((li, i) => li.classList.toggle('now', i === now));
  $('#spdTag').textContent = speed ? `${speed} 倍速` : '已暂停';
}
const playBtn = $('#play');
playBtn.textContent = speed ? '暂停' : '播放';
playBtn.addEventListener('click', () => { if (speed) { lastSpeed = speed; speed = 0; } else speed = lastSpeed || 3; playBtn.textContent = speed ? '暂停' : '播放'; });
document.querySelectorAll<HTMLElement>('[data-spd]').forEach((b) => b.addEventListener('click', () => {
  speed = +b.dataset.spd!; lastSpeed = speed; playBtn.textContent = '暂停';
  document.querySelectorAll('[data-spd]').forEach((x) => x.classList.toggle('on', x === b));
}));

// ============================================================ 主循环
let W = 1, Hh = 1;
function resize() {
  const r = vp.getBoundingClientRect(); W = Math.max(1, Math.round(r.width)); Hh = Math.max(1, Math.round(r.height));
  renderer.setSize(W, Hh, false); camera.aspect = W / Hh; camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(vp); resize();
let last = performance.now(), uiT = 0;
const _tp = new THREE.Vector3();
function frame(now: number) {
  const real = Math.min(0.05, (now - last) / 1000); last = now;
  let simDt = real * speed;
  while (simDt > 1e-6) { const d = Math.min(0.1, simDt); step(d); simDt -= d; }
  syncScene();
  if (camAnim) {
    camAnim.k = Math.min(1, camAnim.k + real / 1.3); const e = smooth(camAnim.k);
    camera.position.lerpVectors(camAnim.p0, camAnim.p1, e); controls.target.lerpVectors(camAnim.t0, camAnim.t1, e);
    if (camAnim.k >= 1) camAnim = null;
  }
  if (follow) {
    if (where(follow.code, _tp) < 0) stopFollow();
    else {
      marker.visible = true; marker.position.set(_tp.x, _tp.y + 0.75 + Math.sin(now / 250) * 0.06, _tp.z);
      if (!camAnim) { const k = 1 - Math.exp(-real * 3), d = _tp.clone().sub(controls.target).multiplyScalar(k); controls.target.add(d); camera.position.add(d); }
    }
  }
  controls.update();
  renderer.render(scene, camera);
  for (const l of labEls) place(l.e, l.p, W, Hh, l.near);
  for (const [id, el] of robotLabs) { const R = robots.get(id); if (R) place(el, _v.set(R.g.position.x, R.kind === 'ACR' ? 4.0 : 2.0, R.g.position.z).clone(), W, Hh, 60); }
  uiT += real; if (uiT > 0.25) { uiT = 0; refreshPanel(); }
  requestAnimationFrame(frame);
}
syncScene();
refreshPanel();
requestAnimationFrame(frame);
(window as any).__demo = { sim, step, setView, syncScene, frame: () => { syncScene(); controls.update(); renderer.render(scene, camera); for (const l of labEls) place(l.e, l.p, W, Hh, l.near); refreshPanel(); } };
