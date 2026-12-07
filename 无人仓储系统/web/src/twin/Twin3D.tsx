import { useEffect, useRef, useState } from 'react';
import { Segmented, Spin } from 'antd';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { api, rt } from '../lib/api';
import { SCENE } from '../lib/theme';
import { FgDyn, P, PalletMesh, ToteMesh, acrMesh, agvMesh, amrMesh, buildStatic, materials, slotList, type CellDyn, type Layout } from './scene';
import { Walker } from './walk';

export interface Snap {
  t: number; speed: number;
  robots: Array<{ id: string; kind: 'ACR' | 'AMR' | 'AGV'; x: number; y: number; yaw: number; ch: number; status: string; battery: number; waiting: boolean; loads: Array<{ code: string; fill: number } | null>; car: { code: string; fill: number } | null }>;
  cells: Array<{ id: string; state: string; box: { fill: number } | null; buf: Array<{ fill: number } | null>; shot: number; flash: string | null }>;
  conv: Array<{ code: string; x: number; fill: number }>;
  stand: Array<{ code: string }>;
  /** 11-21 连廊双层输送线上的箱子（世界坐标，z = 箱底高度） */
  link?: Array<{ code: string; fill: number; full: boolean; x: number; y: number; z: number; up: boolean }>;
  ws: Array<{ id: number; shelf: Array<{ code: string; fill: number } | null> }>;
  doors: number[];
  pallets?: Array<{ x: number; y: number; n: number; lift?: boolean; h?: number; yaw?: number }>;
  ship?: { cartons: number; pallets: number; trucks: number; fgIn?: number; fgOut?: number };
  /** 成品托盘货架各托位的箱数、货车（11-12） */
  fg?: number[];
  truck?: { x: number; y: number; yaw: number; kind: 'in' | 'out'; phase: 'in' | 'dock' | 'out'; bed: number[]; n: number; rev?: boolean; off?: number } | null;
}
/** 离线数据（只给临时检查页用）：给了就不请求后端、不连实时推送 */
export interface Offline { layout: Layout; bits?: string; snap?: Snap }

// 26栋（注塑）在南、y -30–20；28栋（仓库）在北、y 30–80
const VIEWS: Record<string, { p: [number, number, number]; t: [number, number, number] }> = {
  全景: { p: [-44, -46, 76], t: [12, 25, 0] },
  注塑车间: { p: [-16, -32, 28], t: [13.5, -6, 0] },
  连廊: { p: [30, 6, 18], t: [13.5, 25, 0.5] },
  库区: { p: [-10, 22, 18], t: [13, 46.5, 1] },
  工作站: { p: [-6, 44, 12], t: [5.6, 56.5, 1] },
  仓库功能区: { p: [-10, 98, 28], t: [11.5, 67, 0] },
};
const V3 = ([x, y, h]: [number, number, number]) => new THREE.Vector3(x, h, -y);
type Mode = 'orbit' | 'walk';
const MODES = [{ label: '环绕', value: 'orbit' }, { label: '漫游', value: 'walk' }];
const COARSE = typeof window !== 'undefined' && !!window.matchMedia?.('(pointer: coarse)').matches;
const HELP = COARSE
  ? '漫游：左下摇杆走动 · 拖动画面转向 · 点视角名称传送过去 · 点机器人选中'
  : '漫游：W/A/S/D 或 ↑↓ 走动，←→ 转向，按住 Shift 加速 · 拖动画面看四周 · 点视角名称传送过去 · 鼠标在画面上（或先点一下画面）键盘才起作用';

export default function Twin3D({ dark, selected, onSelect, offline }: { dark: boolean; selected?: string | null; onSelect?: (id: string | null) => void; offline?: Offline }) {
  const wrap = useRef<HTMLDivElement>(null);
  const labelsRef = useRef<HTMLDivElement>(null);
  const joyRef = useRef<HTMLDivElement>(null), knobRef = useRef<HTMLElement>(null);
  const [ready, setReady] = useState(false);
  const [view, setView] = useState('全景');
  const [mode, setMode] = useState<Mode>('orbit');
  const ctx = useRef<any>({});
  const selRef = useRef<string | null>(null);
  selRef.current = selected ?? null;

  // 初始化场景（只做一次）
  useEffect(() => {
    let disposed = false;
    const el = wrap.current!;
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    el.prepend(renderer.domElement);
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
    const v = VIEWS['全景'];
    camera.position.copy(V3(v.p)); controls.target.copy(V3(v.t)); controls.update();
    // 漫游：键盘、拖动转头、摇杆、碰撞都在 walk.ts
    const walk = new Walker(camera, renderer.domElement, el);
    if (joyRef.current && knobRef.current) walk.bindJoy(joyRef.current, knobRef.current);
    Object.assign(ctx.current, { renderer, scene, camera, controls, mats, robots: new Map(), anim: null, walk });

    (async () => {
      const [L, bm]: [Layout, { bits: string; status?: string }] = offline
        ? [offline.layout, { bits: offline.bits ?? '' }]
        : await Promise.all([api<Layout>('/layout'), api<{ bits: string; status?: string }>('/slots/bitmap')]);
      if (disposed) return;
      const { cells, fgStatic } = buildStatic(scene, L, mats);
      Object.assign(ctx.current, { fgStatic, fgDyn: new FgDyn(scene, L, mats) });   // 成品托盘货架上的托盘、货车：有仿真快照就按快照画
      walk.setLayout(L);
      // 货架上的箱子：实例化
      const slots = slotList(L);
      const solid = new THREE.BoxGeometry(0.58, 0.27, 0.38).translate(0, 0.135, 0);
      const inst = new THREE.InstancedMesh(solid, [mats.tote, mats.tote, mats.content, mats.tote, mats.tote, mats.tote], slots.length);
      inst.castShadow = true; inst.receiveShadow = true; inst.frustumCulled = false; scene.add(inst);
      const dummy = new THREE.Object3D();
      const idx = new Map(slots.map((s, i) => [s.code, i]));
      const setSlot = (i: number, on: boolean) => {
        const s = slots[i]; dummy.position.set(s.x, s.h, -s.y); dummy.scale.setScalar(on ? 1 : 0.0001); dummy.updateMatrix(); inst.setMatrixAt(i, dummy.matrix);
      };
      const st = bm.status ?? bm.bits; // status 不含锁定标记，锁定但有箱的箱位也要画出箱子
      for (let i = 0; i < slots.length; i++) setSlot(i, st[i] === '1' || st[i] === '3');
      inst.instanceMatrix.needsUpdate = true;
      // 输送线、空箱架、工作站上的箱子
      const conv = Array.from({ length: 14 }, () => { const t = new ToteMesh(mats); t.rotation.y = Math.PI / 2; scene.add(t); return t; });
      const stand = Array.from({ length: L.STAND.cap }, (_, k) => { const t = new ToteMesh(mats); t.rotation.y = Math.PI / 2; t.position.copy(P(L.STAND.x + L.WH.ox, L.STAND.ly + L.WH.oy, L.STAND.h + 0.26 * k)); scene.add(t); return t; });
      const ws = new Map(L.WORKSTATIONS.map((w) => [w.id, w.shelf.map(([sx, sy]) => { const t = new ToteMesh(mats); t.rotation.y = w.face - Math.PI / 2; t.position.copy(P(sx + L.WH.ox, sy + L.WH.oy, w.shelfH)); scene.add(t); return t; })]));
      // AGV 门：两扇对开，宽度按门洞
      const doors = L.DOORS.map((d) => {
        const Lm = new THREE.Mesh(new THREE.BoxGeometry(d.w / 2, 3.55, 0.1), mats.door), R = Lm.clone();
        [Lm, R].forEach((m) => { m.castShadow = true; m.position.set(d.x, 1.78, -d.y); scene.add(m); });
        return { L: Lm, R, d };
      });
      // 区域标签（大标签总显示，其余镜头靠近才显示；机台标签更近才显示）
      const labels = L.labels.map(([t, p, big]) => {
        const e = document.createElement('span'); e.className = 'twin-lab' + (big ? ' big' : ''); e.textContent = t; labelsRef.current?.appendChild(e);
        return { el: e, p: V3(p), near: big ? Infinity : /^[AB]\d\d /.test(t) ? 32 : 60 };
      });
      // 11-21 连廊输送线上的箱子（上层满箱、下层空箱）
      const link = L.LINK_CONV ? Array.from({ length: L.LINK_CONV.capUp + L.LINK_CONV.capDn }, () => { const t = new ToteMesh(mats); scene.add(t); return t; }) : [];
      Object.assign(ctx.current, { L, cells, inst, idx, setSlot, conv, stand, link, ws, doors, labels });
      // 地面颜色跟主题
      ctx.current.applyTheme?.();
      setReady(true);
    })().catch(() => undefined);

    const resize = () => { const r = el.getBoundingClientRect(); renderer.setSize(r.width, r.height, false); camera.aspect = r.width / Math.max(1, r.height); camera.updateProjectionMatrix(); };
    const ro = new ResizeObserver(resize); ro.observe(el); resize();

    // 点击机器人
    const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
    const onClick = (e: MouseEvent) => {
      if (walk.on && walk.moved > 6) return; // 漫游时拖动是转头，不算点击
      const r = renderer.domElement.getBoundingClientRect();
      mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(mouse, camera);
      const groups = [...ctx.current.robots.values()].map((x: any) => x.g);
      const hit = ray.intersectObjects(groups, true)[0];
      if (hit) { let o: THREE.Object3D | null = hit.object; while (o && !o.userData.robotId) o = o.parent; onSelect?.(o?.userData.robotId ?? null); }
    };
    renderer.domElement.addEventListener('click', onClick);

    // 实时数据（离线检查页不连，用给定的快照）
    const s = offline ? null : rt();
    const onTwin = (d: Snap) => { ctx.current.snap = d; ctx.current.snapAt = performance.now(); };
    const onSlots = (list: Array<{ code: string; status: string }>) => {
      const c = ctx.current; if (!c.inst) return;
      for (const x of list) { const i = c.idx.get(x.code); if (i != null) c.setSlot(i, x.status === 'occupied' || x.status === 'reserved_out'); }
      c.inst.instanceMatrix.needsUpdate = true;
    };
    s?.on('twin', onTwin); s?.on('slots', onSlots);
    if (offline?.snap) onTwin(offline.snap);

    // 标签
    const robotLabs = new Map<string, HTMLSpanElement>();
    const _v = new THREE.Vector3();
    const place = (el2: HTMLElement, p: THREE.Vector3, w: number, h: number, near = Infinity) => {
      const dist = camera.position.distanceTo(p); _v.copy(p).project(camera);
      const vis = _v.z < 1 && Math.abs(_v.x) < 1.05 && Math.abs(_v.y) < 1.05 && dist < near;
      el2.style.display = vis ? '' : 'none';
      if (vis) el2.style.transform = `translate(${((_v.x + 1) / 2) * w}px, ${((1 - _v.y) / 2) * h}px) translate(-50%, -100%)`;
    };

    let raf = 0, last = performance.now();
    const loop = (now: number) => {
      const dt = Math.min(0.1, (now - last) / 1000); last = now;
      const c = ctx.current;
      if (walk.on) walk.update(dt);
      else if (c.anim) {
        c.anim.k = Math.min(1, c.anim.k + dt / 1.2); const e = c.anim.k * c.anim.k * (3 - 2 * c.anim.k);
        camera.position.lerpVectors(c.anim.p0, c.anim.p1, e); controls.target.lerpVectors(c.anim.t0, c.anim.t1, e);
        if (c.anim.k >= 1) c.anim = null;
      }
      if (c.snap && c.L) update(c, dt, now);
      if (!walk.on) controls.update();
      renderer.render(scene, camera);
      const r = el.getBoundingClientRect();
      // 漫游时只显示近处的标签，远处的会叠成一堆
      for (const lb of (c.labels ?? []) as Array<{ el: HTMLElement; p: THREE.Vector3; near: number }>) place(lb.el, lb.p, r.width, r.height, walk.on ? Math.min(lb.near, 14) : lb.near);
      for (const [id, R] of c.robots as Map<string, any>) {
        let lab = robotLabs.get(id);
        if (!lab) { lab = document.createElement('span'); lab.className = 'twin-lab robot'; lab.textContent = id; lab.onclick = () => onSelect?.(id); labelsRef.current?.appendChild(lab); robotLabs.set(id, lab); }
        lab.classList.toggle('sel', selRef.current === id);
        place(lab, _v.set(R.g.position.x, R.kind === 'ACR' ? 4.0 : R.kind === 'AGV' ? 2.8 : 2.0, R.g.position.z).clone(), r.width, r.height, walk.on ? 25 : 90);
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);

    function update(c: any, dt: number, now: number) {
      const snap: Snap = c.snap;
      const k = 1 - Math.exp(-dt * 10);
      for (const r of snap.robots) {
        let R = c.robots.get(r.id);
        if (!R) {
          R = r.kind === 'AMR' ? amrMesh(c.mats) : r.kind === 'AGV' ? agvMesh(c.mats) : acrMesh(c.mats);
          R.kind = r.kind; R.g.userData.robotId = r.id; R.g.position.set(r.x, 0, -r.y); R.g.rotation.y = r.yaw;
          const ring = new THREE.Mesh(new THREE.RingGeometry(0.85, 1.0, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xd6404e, transparent: true, opacity: 0.85 }));
          ring.position.y = 0.02; ring.visible = false; R.g.add(ring); R.ring = ring;
          c.scene.add(R.g); c.robots.set(r.id, R);
        }
        R.g.position.x += (r.x - R.g.position.x) * k;
        R.g.position.z += (-r.y - R.g.position.z) * k;
        let dy = r.yaw - R.g.rotation.y; while (dy > Math.PI) dy -= 2 * Math.PI; while (dy < -Math.PI) dy += 2 * Math.PI;
        R.g.rotation.y += dy * k;
        if (R.setFork) { R.fh = (R.fh ?? 0) + (r.ch - (R.fh ?? 0)) * k; R.setFork(R.fh); }   // 叉车机器人：货叉高度
        else if (R.car) R.car.position.y += (Math.max(0.4, r.ch) - R.car.position.y) * k;
        r.loads.forEach((t, i) => R.slots[i]?.set(t));
        if (R.carTote) R.carTote.set(r.car);
        R.ring.visible = selRef.current === r.id;
      }
      const sinceSnap = (now - c.snapAt) / 1000 * (snap.speed || 1);
      for (const cs of snap.cells) {
        const D: CellDyn = c.cells.find((x: CellDyn) => x.g.id === cs.id);
        if (!D) continue;
        D.box.set(cs.box); cs.buf.forEach((t, i) => D.buf[i].set(t));
        const blocked = cs.state !== 'run';
        D.lamp.color.setHex(blocked ? 0xc98a12 : 0x2f9461); D.lamp.emissive.setHex(blocked ? 0xc98a12 : 0x2f9461);
        if (cs.flash) { D.light.emissive.setHex(cs.flash === 'ng' ? 0xd6404e : 0x3ddc84); D.light.emissiveIntensity = 2.2; } else { D.light.emissive.setHex(0x112217); D.light.emissiveIntensity = 1; }
        // 机械手：按出模后的时间算姿态（0–4.6 秒）
        const t = cs.shot < 0 ? 99 : cs.shot + sinceSnap;
        const g = D.g, d = g.d, H = g.H, drop = H - 1.8;
        const sm = (a: number, b: number) => Math.max(0, Math.min(1, (t - a) / (b - a)));
        const open = t < 0.6 ? sm(0, 0.6) : t < 1.2 ? 1 : 1 - sm(1.2, 1.7);
        D.platen.position.x = D.platX + d * 0.35 * open;
        let vy = 0, ay = g.yc;
        if (t < 1.2) vy = -0.7 * sm(0.6, 1.2);
        else if (t < 1.7) vy = -0.7 * (1 - sm(1.2, 1.7));
        else if (t < 2.7) ay = g.yc + (g.ly - g.yc) * sm(1.7, 2.7);
        else if (t < 3.1) { ay = g.ly; vy = -drop * sm(2.7, 3.1); }
        else if (t < 3.5) { ay = g.ly; vy = -drop * (1 - sm(3.1, 3.5)); }
        else if (t < 4.5) ay = g.ly + (g.yc - g.ly) * sm(3.5, 4.5);
        D.vert.position.y = vy; D.arm.position.z = -ay;
      }
      // 无人版：成品托盘（码托位、出货待发区、AGV 顶着的）
      const ps = snap.pallets ?? [], pool: PalletMesh[] = (c.pallets ??= []);
      while (pool.length < ps.length) { const m = new PalletMesh(c.mats); c.scene.add(m); pool.push(m); }
      pool.forEach((m, i) => { const p = ps[i]; m.visible = !!p; if (p) { m.position.set(p.x, p.h ?? 0, -p.y); m.rotation.y = p.yaw ?? 0; m.set(p.n); } });
      if (c.fgDyn && snap.fg) { c.fgStatic.visible = false; c.fgDyn.update(snap, k); }
      const L: Layout = c.L;
      c.conv.forEach((m: ToteMesh, i: number) => { const t = snap.conv[i]; m.set(t ?? null); if (t) m.position.copy(P(t.x, L.INBOUND.ly + L.WH.oy, L.INBOUND.h)); });
      c.stand.forEach((m: ToteMesh, i: number) => m.set(snap.stand[i] ? { fill: 0 } : null));
      (c.link ?? []).forEach((m: ToteMesh, i: number) => { const t = snap.link?.[i]; m.set(t ?? null); if (t) m.position.copy(P(t.x, t.y, t.z)); });
      for (const w of snap.ws) { const arr = c.ws.get(w.id); w.shelf.forEach((t, i) => arr?.[i]?.set(t)); }
      snap.doors.forEach((o, i) => { const dd = c.doors[i]; if (!dd) return; const q = dd.d.w / 4, s = (dd.d.w / 2 - 0.1) * o; dd.L.position.x = dd.d.x - q - s; dd.R.position.x = dd.d.x + q + s; });
    }

    return () => {
      disposed = true; cancelAnimationFrame(raf); ro.disconnect();
      s?.off('twin', onTwin); s?.off('slots', onSlots);
      renderer.domElement.removeEventListener('click', onClick);
      walk.dispose();
      renderer.dispose(); renderer.domElement.remove();
      labelsRef.current && (labelsRef.current.innerHTML = '');
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 主题
  useEffect(() => {
    const c = ctx.current;
    c.applyTheme = () => {
      const S = SCENE[dark ? 'dark' : 'light'];
      c.scene.background = new THREE.Color(S.bg);
      c.scene.fog = new THREE.Fog(S.fog, 160, 420);
      c.mats.ground.color.set(S.ground); c.mats.floor1.color.set(S.floor1); c.mats.floor2.color.set(S.floor2);
    };
    if (c.scene) c.applyTheme();
  }, [dark]);

  // 视角（漫游时传送到该区域的人眼高度起点）
  const go = (name: string) => {
    setView(name);
    const c = ctx.current, v = VIEWS[name];
    if (c.walk?.on) { c.walk.teleport(c.walk.start(name)); c.renderer.domElement.focus({ preventScroll: true }); return; }
    c.anim = { p0: c.camera.position.clone(), t0: c.controls.target.clone(), p1: V3(v.p), t1: V3(v.t), k: 0 };
  };
  // 环绕 / 漫游
  const switchMode = (m: Mode) => {
    const c = ctx.current, w: Walker | undefined = c.walk;
    if (!w || !c.L || m === (w.on ? 'walk' : 'orbit')) return;
    if (m === 'walk') {
      c.anim = null; c.controls.enabled = false;
      w.enter(w.start(view));
      c.renderer.domElement.focus({ preventScroll: true }); // 切过去就能用键盘走
    } else {
      // 进漫游前环绕的惯性（阻尼余量）还留着，清掉，回来时相机不动
      const oc = c.controls as any; oc._sphericalDelta?.set(0, 0, 0); oc._panOffset?.set(0, 0, 0);
      c.controls.target.copy(w.exit()); c.controls.enabled = true; c.controls.update();
    }
    setMode(m);
  };
  // 选中机器人时镜头移过去（漫游时原地转向它）
  useEffect(() => {
    const c = ctx.current;
    if (!selected || !c.robots) return;
    const R = c.robots.get(selected);
    if (!R) return;
    if (c.walk?.on) { c.walk.face(R.g.position.x, -R.g.position.z); return; }
    const t = R.g.position.clone(); t.y = 1;
    c.anim = { p0: c.camera.position.clone(), t0: c.controls.target.clone(), p1: t.clone().add(new THREE.Vector3(-6, 9, 9)), t1: t, k: 0 };
  }, [selected]);

  return (
    <div className={mode === 'walk' ? 'twin-wrap walking' : 'twin-wrap'} ref={wrap}>
      <div className="twin-labels" ref={labelsRef} />
      {!ready && <div style={{ position: 'absolute', inset: 0, display: 'grid', placeItems: 'center' }}><Spin size="large" /></div>}
      <div className="twin-tools">
        <Segmented size="small" value={view} onChange={(v) => go(v as string)} options={Object.keys(VIEWS)} />
        <Segmented size="small" value={mode} disabled={!ready} onChange={(v) => switchMode(v as Mode)} options={MODES} />
      </div>
      <div className="twin-walk" hidden={mode !== 'walk'}>
        <div className={dark ? 'twin-joy dark' : 'twin-joy'} ref={joyRef} hidden={!COARSE}><i ref={knobRef} /></div>
        <div className={dark ? 'twin-help dark' : 'twin-help'}>{HELP}</div>
      </div>
      <div className="twin-legend">
        <span><i style={{ background: '#2f6fd0' }} />周转箱</span>
        <span><i style={{ background: '#f2a23a' }} />箱内产品</span>
        <span><i style={{ background: '#d6404e' }} />机器人</span>
        <span><i style={{ background: '#2f9461' }} />注塑机运行</span>
        <span><i style={{ background: '#c98a12' }} />注塑机等待</span>
      </div>
    </div>
  );
}
