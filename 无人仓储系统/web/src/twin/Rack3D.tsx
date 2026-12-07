/**
 * 库位 3D：28栋箱式机器人货架（排数、箱位数见 layout）。全库视角下点击货架的某一面，镜头转到这一面的正视图；
 * 正视图里点箱位看详情。坐标同 scene.ts：平面 x 东、y 北（米），three 坐标 = (x, h, -y)。
 */
import { useEffect, useRef, useState } from 'react';
import { Spin } from 'antd';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { api, rt } from '../lib/api';
import { SCENE, slotPalette } from '../lib/theme';
import { rackGeo, rackHasSide, rackPart, slotSkipped, wsRect, type Layout } from './scene';

export type Side = 'W' | 'E';
export interface Face { rack: number; side: Side }
/** 按由西向东的顺序。11-10 起 7 排：R1 只有东面、R7 只有西面（同 layout.ts 的 RACK_SIDES） */
// 11-10 无人版（layout.ts UNMANNED = true）9 排：西边加 R1（东面）、R2，原 R1 变 R3 并加西面；切回现行版要改回 ['E', 'WE', 'WE', 'WE', 'WE', 'WE', 'W']
const RACK_SIDES = ['E', 'WE', 'WE', 'WE', 'WE', 'WE', 'W'];   // 11-12 西区机器人货架撤掉（layout.ts WEST_ACR = false），回到 7 排
export const FACES: Face[] = RACK_SIDES.flatMap((sd, k) => (['W', 'E'] as const).filter((x) => sd.includes(x)).map((side) => ({ rack: k + 1, side })));
export const faceName = (f: Face) => `R${f.rack} ${f.side === 'W' ? '西面' : '东面'}`;

interface Bitmap { status: string; locked: string; fill: string }
interface SlotG { code: string; rack: number; side: Side; col: number; level: number; x: number; y: number; h: number; fx: number }

const ST_TEXT: Record<string, string> = { '0': '空', '1': '有箱', '2': '预留入库', '3': '预留出库' };
const FL_TEXT: Record<string, string> = { f: '满箱', p: '余箱', e: '空箱' };
const ST_CHAR: Record<string, string> = { empty: '0', occupied: '1', reserved_in: '2', reserved_out: '3' };
const FL_CHAR: Record<string, string> = { full: 'f', partial: 'p', empty: 'e' };
const UP_H = 3.3; // 立柱高
const FACE_X = 0.655; // 货架外侧面到货架中心线
// 全库视角：从西南方向斜看库区，距离按画布宽高比算（见 overviewCam）
const OVERVIEW = { dir: new THREE.Vector3(-26, 26, 24).normalize(), t: new THREE.Vector3(14.8, 0.5, -2.5), fov: 40 };
const FACE_FOV = 16;

const pad = (n: number) => String(n).padStart(2, '0');

export default function Rack3D({ dark, face, onFace, selected, onSlot }: {
  dark: boolean; face: Face | null; onFace: (f: Face | null) => void; selected: string | null; onSlot: (code: string) => void;
}) {
  const wrap = useRef<HTMLDivElement>(null);
  const labsRef = useRef<HTMLDivElement>(null);
  const tipRef = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(false);
  const c = useRef<any>({}).current;
  const cb = useRef({ onFace, onSlot });
  cb.current = { onFace, onSlot };
  c.wantFace = face;
  c.sel = selected;
  c.dark = dark;

  useEffect(() => {
    let disposed = false;
    const el = wrap.current!;
    // 只在有变化时重画，保留绘制缓冲，截图和页面切回来时画面不空白
    const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    el.prepend(renderer.domElement);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(OVERVIEW.fov, 1, 0.5, 600);
    camera.position.copy(OVERVIEW.t).addScaledVector(OVERVIEW.dir, 50);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.target.copy(OVERVIEW.t);
    controls.enableDamping = true; controls.maxPolarAngle = 1.53; controls.minDistance = 1.5; controls.maxDistance = 180;
    controls.update();
    controls.addEventListener('change', () => { c.dirty = true; });
    controls.addEventListener('start', () => { c.userMoved = true; c.anim = null; });
    // 光照按竖直面（箱位正面）接近原色来配，状态色才准
    scene.add(new THREE.HemisphereLight(0xffffff, 0xc8c6c0, 2.5));
    const sun = new THREE.DirectionalLight(0xffffff, 1.4); sun.position.set(-40, 25, 15); scene.add(sun);
    const fill = new THREE.DirectionalLight(0xffffff, 1.2); fill.position.set(40, 25, -10); scene.add(fill);

    const lam = (hex: number) => new THREE.MeshLambertMaterial({ color: hex });
    const basic = (o: THREE.MeshBasicMaterialParameters) => new THREE.MeshBasicMaterial(o);
    const mat = {
      floor: lam(0xdcdad4), zone: lam(0xd0d5d8), lane: lam(0xe7b93e), equip: lam(0xb9c0c3), frame: lam(0x8a969c), panel: lam(0xf4f3ef),
      slot: lam(0xffffff), lock: basic({ color: 0xc98a12 }),
      pick: basic({ visible: false, side: THREE.DoubleSide }),
      faceHl: basic({ color: 0xd6404e, transparent: true, opacity: 0.14, depthWrite: false, side: THREE.DoubleSide }),
      hover: basic({ color: 0x1d2226, transparent: true, opacity: 0.28, depthTest: false, depthWrite: false }),
      sel: basic({ color: 0xd6404e, transparent: true, opacity: 0.45, depthTest: false, depthWrite: false }),
    };
    Object.assign(c, { renderer, scene, camera, controls, mat, dirty: true, anim: null, face: null, built: false });

    // ---------- 场景
    function build(L: Layout) {
      // 本视图用 28栋局部坐标，y 平移到货架中心约在 2.45（OVERVIEW 视角按这个位置定）
      c.oy = (L.SEGY[0][0] + L.SEGY[L.SEGY.length - 1][1]) / 2 - 2.45;
      const yS = L.SEGY[0][0] - c.oy, yN = L.SEGY[L.SEGY.length - 1][1] - c.oy, yC = (yS + yN) / 2;
      const RG = rackGeo(L);
      const xW = RG[0].x0 - 0.14, xE = RG[RG.length - 1].x1 + 0.05;
      const box = (arr: THREE.BufferGeometry[], x0: number, y0: number, z0: number, x1: number, y1: number, z1: number) => {
        const g = new THREE.BoxGeometry(Math.max(0.005, Math.abs(x1 - x0)), Math.max(0.005, Math.abs(z1 - z0)), Math.max(0.005, Math.abs(y1 - y0)));
        g.translate((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2); arr.push(g);
      };
      const add = (arr: THREE.BufferGeometry[], m: THREE.Material) => { const mesh = new THREE.Mesh(mergeGeometries(arr), m); arr.forEach((g) => g.dispose()); scene.add(mesh); return mesh; };

      // 地面、库区、主通道线
      const fl: THREE.BufferGeometry[] = [], zn: THREE.BufferGeometry[] = [], ln: THREE.BufferGeometry[] = [], eq: THREE.BufferGeometry[] = [];
      box(fl, 0, -c.oy, -0.06, 27, 50 - c.oy, 0);
      box(zn, xW, yS - 0.1, 0, xE, yN + 0.1, 0.004);
      for (const ly of [L.NY - (L.LANE_HALF ?? 1), L.NY + (L.LANE_HALF ?? 1)]) box(ln, L.AX[0] - 0.8, ly - c.oy - 0.05, 0, 26.6, ly - c.oy + 0.05, 0.008);
      if (L.SY != null) for (const ly of [L.SY - 1, L.SY + 1]) box(ln, L.SY_X0 ?? L.AX[0] - 0.8, ly - c.oy - 0.05, 0, 26.6, ly - c.oy + 0.05, 0.008);
      // 方位参照：西北工作站、南侧入库输送线和空箱回流架、库区里的柱子
      for (const w of L.WORKSTATIONS) { const R = wsRect(w, { ox: 0, oy: -c.oy }), [x0, y0] = R(0.9, 2.4, -0.9, 0.9), [x1, y1] = R(0.9, 2.4, -0.9, 0.9, true); box(eq, x0, y0, 0, x1, y1, 1.2); }
      box(eq, L.INBOUND.x0, L.INBOUND.ly - c.oy - 0.45, 0, L.INBOUND.x1, L.INBOUND.ly - c.oy + 0.45, 0.76);
      box(eq, L.STAND.x - 0.9, L.STAND.ly - c.oy - 0.45, 0, L.STAND.x + 0.9, L.STAND.ly - c.oy + 0.45, 0.76);
      for (const x of L.XS.slice(1, -1)) for (const y of L.YB) if (y > L.SEGY[0][0] - 2 && y < L.NY + 2) box(eq, x - 0.25, y - c.oy - 0.25, 0, x + 0.25, y - c.oy + 0.25, UP_H + 0.6);
      add(fl, mat.floor); add(zn, mat.zone); add(ln, mat.lane);
      c.equip = add(eq, mat.equip);

      // 货架：每排一组（立柱、横梁、中间背板）+ 一个不可见的拾取盒
      c.racks = RG.map((g) => {
        const { cx, k } = g;
        const fa: THREE.BufferGeometry[] = [], pa: THREE.BufferGeometry[] = [];
        L.SEGY.forEach(([ys0], j) => {
          if (!(L.RACK_SEGS?.[k] ?? [j]).includes(j)) return;   // 无人版：这排没有这一段
          const part = rackPart(L, k, j), y1 = part.y1;         // 11-11：个别段只有一面、长度短；11-16：一面短（yW / yE）
          const y0 = j === 0 ? g.y0 : ys0;   // 个别排南头不装货架
          for (const [xx, ye] of [...(part.hasW ? [[cx - 0.63, part.yW]] : []), [cx, y1], ...(part.hasE ? [[cx + 0.63, part.yE]] : [])] as Array<[number, number]>) {
            const ys: number[] = []; for (let y = y0; y <= ye + 1e-6; y += 2.0) ys.push(y); if (ye - ys[ys.length - 1] > 0.05) ys.push(ye);
            for (const yy of ys) box(fa, xx - 0.035, yy - c.oy - 0.035, 0, xx + 0.035, yy - c.oy + 0.035, UP_H);
          }
          for (const z of [...L.LEV, L.LEV[L.LEV.length - 1] + 0.35]) for (const [xf, ye] of [...(part.hasW ? [[cx - 0.62, part.yW]] : []), ...(part.hasE ? [[cx + 0.62, part.yE]] : [])] as Array<[number, number]>) box(fa, xf - 0.025, y0 - c.oy, z - 0.05, xf + 0.025, ye - c.oy, z);
          box(pa, cx - 0.012, y0 - c.oy, 0.3, cx + 0.012, y1 - c.oy, UP_H - 0.05);
        });
        const frame = add(fa, mat.frame), panel = add(pa, mat.panel);
        // 拾取盒只盖有货架的那几面（单面排只有半边）
        const pick = new THREE.Mesh(new THREE.BoxGeometry((g.hasW ? FACE_X : 0.02) + (g.hasE ? FACE_X : 0.02), UP_H, yN - yS), mat.pick);
        pick.position.set(cx + ((g.hasE ? FACE_X : 0.02) - (g.hasW ? FACE_X : 0.02)) / 2, UP_H / 2, -yC); pick.userData.rack = k + 1; scene.add(pick);
        return { cx, frame, panel, pick };
      });

      // 箱位（顺序同后端 allSlots）
      const slots: SlotG[] = [];
      L.RACK_CX.forEach((cx, k) => (['W', 'E'] as const).forEach((side) => {
        if (!rackHasSide(L, k + 1, side)) return;
        const s = side === 'W' ? -1 : 1;
        L.SEGY.forEach(([y0], j) => { for (let i = 0; i < L.COLS_PER_SEG; i++) L.LEV.forEach((h, l) => {
          const col = j * L.COLS_PER_SEG + i + 1, ly = y0 + 0.25 + L.SLOT_PITCH * i;
          if (slotSkipped(L, k + 1, col, side)) return; // 柱子占的列、这一面不用的列
          slots.push({ code: `R${k + 1}-${side}-${pad(col)}-${l + 1}`, rack: k + 1, side, col, level: l + 1, x: cx + s * 0.33, y: ly - c.oy, h, fx: cx + s * FACE_X });
        }); });
      }));
      const n = slots.length;
      const toteGeo = new THREE.BoxGeometry(0.56, 0.27, 0.38).translate(0, 0.135, 0);
      const totes = new THREE.InstancedMesh(toteGeo, mat.slot, n);
      totes.frustumCulled = false; scene.add(totes);
      for (let i = 0; i < n; i++) totes.setColorAt(i, new THREE.Color(0xffffff));
      // 锁定：箱位口一圈警示色框
      const lf: THREE.BufferGeometry[] = [];
      const bar = (h: number, w: number, z: number, y: number) => { const g = new THREE.BoxGeometry(0.03, h, w); g.translate(0, y, z); lf.push(g); };
      bar(0.035, 0.46, 0, 0.0175); bar(0.035, 0.46, 0, 0.3125); bar(0.33, 0.035, -0.2125, 0.165); bar(0.33, 0.035, 0.2125, 0.165);
      const locks = new THREE.InstancedMesh(mergeGeometries(lf), mat.lock, n);
      lf.forEach((g) => g.dispose());
      locks.frustumCulled = false; scene.add(locks);

      // 高亮：悬停的一面、悬停的箱位、选中的箱位
      const faceGeo = new THREE.PlaneGeometry(yN - yS + 0.2, UP_H + 0.1).rotateY(Math.PI / 2);
      const faceHl = new THREE.Group();
      faceHl.add(new THREE.Mesh(faceGeo, mat.faceHl));
      faceHl.add(new THREE.LineSegments(new THREE.EdgesGeometry(faceGeo), new THREE.LineBasicMaterial({ color: 0xd6404e })));
      faceHl.visible = false; scene.add(faceHl);
      const facePlane = new THREE.Mesh(faceGeo, mat.pick); facePlane.visible = true; scene.add(facePlane);
      const cellGeo = new THREE.BoxGeometry(0.62, 0.33, 0.48).translate(0, 0.165, 0);
      const mkHl = (m: THREE.MeshBasicMaterial) => { const g = new THREE.Mesh(cellGeo, m); g.renderOrder = 10; g.visible = false; scene.add(g); return g; };
      const hoverHl = mkHl(mat.hover), selHl = mkHl(mat.sel);

      Object.assign(c, {
        L, yS, yN, yC, xW, xE, slots, idx: new Map(slots.map((s, i) => [s.code, i])), totes, locks, faceHl, facePlane, hoverHl, selHl,
        st: new Array(n).fill('0'), lk: new Array(n).fill('0'), fl: new Array(n).fill('-'), built: true,
      });
    }

    // ---------- 箱位数据
    const dummy = new THREE.Object3D(), col = new THREE.Color();
    c.applySlot = (i: number) => {
      const s: SlotG = c.slots[i], st = c.st[i], fl = c.fl[i], pal = slotPalette(c.dark);
      const inFace = !c.face || c.face.rack === s.rack;
      const show = inFace && (fl !== '-' || st !== '0');
      dummy.position.set(s.x, s.h, -s.y); dummy.scale.setScalar(show ? 1 : 0); dummy.updateMatrix();
      c.totes.setMatrixAt(i, dummy.matrix);
      c.totes.setColorAt(i, col.set(st === '2' ? pal.reservedIn : st === '3' ? pal.reservedOut : fl === 'p' ? pal.partial : fl === 'e' ? pal.emptyTote : pal.full));
      dummy.position.set(s.fx, s.h, -s.y); dummy.scale.setScalar(inFace && c.lk[i] === '1' ? 1 : 0); dummy.updateMatrix();
      c.locks.setMatrixAt(i, dummy.matrix);
    };
    c.refreshSlots = () => {
      if (!c.built) return;
      for (let i = 0; i < c.slots.length; i++) c.applySlot(i);
      c.totes.instanceMatrix.needsUpdate = true; c.totes.instanceColor.needsUpdate = true; c.locks.instanceMatrix.needsUpdate = true;
      c.dirty = true;
    };
    c.loadBitmap = (bm: Bitmap & { bits: string }) => {
      // 旧版后端只有 bits（锁定写 L，没有装载量）：按满箱画
      const status = bm.status ?? bm.bits.replace(/L/g, '1');
      c.st = status.split('');
      c.lk = (bm.locked ?? bm.bits.replace(/[^L]/g, '0').replace(/L/g, '1')).split('');
      c.fl = (bm.fill ?? status.replace(/[13]/g, 'f').replace(/[02]/g, '-')).split('');
      c.refreshSlots();
    };

    // ---------- 视角
    c.faceCam = (f: Face) => {
      const cx = c.L.RACK_CX[f.rack - 1], s = f.side === 'W' ? -1 : 1;
      const t = Math.tan((FACE_FOV / 2) * Math.PI / 180);
      const halfW = (c.yN - c.yS) / 2 + 1.4, halfH = 2.6;
      const dist = Math.max(halfW / (t * camera.aspect), halfH / t);
      const target = new THREE.Vector3(cx + s * FACE_X, 1.55, -c.yC);
      return { p: target.clone().add(new THREE.Vector3(s * dist, 0, 0)), t: target, fov: FACE_FOV };
    };
    // 库区 8 个角点投影到画面里：二分找最近的距离，再把画面中心对准库区投影的中心
    c.overviewCam = () => {
      const cam = camera.clone(); cam.fov = OVERVIEW.fov; cam.updateProjectionMatrix();
      const pts: THREE.Vector3[] = [];
      for (const x of [c.xW, c.xE]) for (const h of [0, 3.7]) for (const z of [-c.yN - 0.4, -c.yS + 0.4]) pts.push(new THREE.Vector3(x, h, z));
      const t = OVERVIEW.t.clone(), v = new THREE.Vector3();
      const bounds = (d: number) => {
        cam.position.copy(t).addScaledVector(OVERVIEW.dir, d); cam.lookAt(t); cam.updateMatrixWorld();
        let x0 = 9, x1 = -9, y0 = 9, y1 = -9;
        for (const q of pts) { v.copy(q).project(cam); x0 = Math.min(x0, v.x); x1 = Math.max(x1, v.x); y0 = Math.min(y0, v.y); y1 = Math.max(y1, v.y); }
        return { x0, x1, y0, y1 };
      };
      let d = 60;
      for (let pass = 0; pass < 3; pass++) {
        let lo = 8, hi = 300;
        for (let it = 0; it < 28; it++) { const m = (lo + hi) / 2, b = bounds(m); if (b.x1 - b.x0 < 1.84 && b.y1 - b.y0 < 1.7) hi = m; else lo = m; }
        d = hi;
        const b = bounds(d), mx = (b.x0 + b.x1) / 2, my = (b.y0 + b.y1) / 2 - 0.04;
        const hh = Math.tan((OVERVIEW.fov * Math.PI) / 360) * d, hw = hh * cam.aspect;
        const right = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
        t.addScaledVector(right, mx * hw).addScaledVector(up, my * hh);
      }
      return { p: t.clone().addScaledVector(OVERVIEW.dir, d), t, fov: OVERVIEW.fov };
    };
    c.applyFace = (f: Face | null, instant: boolean) => {
      c.face = f; c.userMoved = false;
      for (const r of c.racks) { const on = !f || r.pick.userData.rack === f.rack; r.frame.visible = on; r.panel.visible = on; }
      c.equip.visible = !f;
      if (f) {
        const cx = c.L.RACK_CX[f.rack - 1], s = f.side === 'W' ? -1 : 1;
        c.facePlane.position.set(cx + s * FACE_X, UP_H / 2, -c.yC);
      }
      c.faceHl.visible = false; c.hoverHl.visible = false; c.hover = null;
      if (tipRef.current) tipRef.current.style.display = 'none';
      c.refreshSlots(); c.applySel(); c.buildLabels();
      const v = f ? c.faceCam(f) : c.overviewCam();
      if (instant) { camera.position.copy(v.p); controls.target.copy(v.t); camera.fov = v.fov; camera.updateProjectionMatrix(); controls.update(); }
      else c.anim = { p0: camera.position.clone(), t0: controls.target.clone(), f0: camera.fov, p1: v.p.clone(), t1: v.t.clone(), f1: v.fov, k: 0 };
      c.dirty = true;
    };
    c.applySel = () => {
      if (!c.built) return;
      const i = c.sel ? c.idx.get(c.sel) : undefined;
      const s: SlotG | undefined = i != null ? c.slots[i] : undefined;
      c.selHl.visible = !!s && (!c.face || c.face.rack === s.rack);
      if (s) c.selHl.position.set(s.x, s.h - 0.03, -s.y);
      c.dirty = true;
    };

    // ---------- 标签
    c.labs = [] as Array<{ el: HTMLElement; p: THREE.Vector3; a: 'b' | 't' | 'l'; lv?: number }>;
    c.buildLabels = () => {
      const box = labsRef.current; if (!box) return;
      box.innerHTML = ''; c.labs = [];
      const mk = (text: string, x: number, y: number, h: number, a: 'b' | 't' | 'l', cls: string, lv?: number) => {
        const e = document.createElement('span'); e.className = cls; e.textContent = text; box.appendChild(e);
        c.labs.push({ el: e, p: new THREE.Vector3(x, h, -y), a, lv });
      };
      const L: Layout = c.L, f: Face | null = c.face;
      const gaps = L.SEGY.slice(1).map(([y0], j) => (L.SEGY[j][1] + y0) / 2 - c.oy); // 段与段之间的横向通道
      const nCol = L.SEGY.length * L.COLS_PER_SEG;
      if (!f) {
        L.RACK_CX.forEach((cx, k) => mk(`R${k + 1}`, cx, c.yN + 0.3, UP_H + 0.1, 'b', 'twin-lab big'));
        const w0 = L.WORKSTATIONS[Math.floor(L.WORKSTATIONS.length / 2)];
        mk('西北 · 工作站', w0.shelf[1][0], w0.shelf[1][1] - c.oy, 1.4, 'b', 'twin-lab');
        mk(`${L.INBOUND.ly < L.SEGY[0][0] ? '南' : '北'} · 入库口`, (L.INBOUND.x0 + L.INBOUND.x1) / 2, L.INBOUND.ly - c.oy, 1.0, 'b', 'twin-lab');
        if (L.SY != null) mk('南 · 主通道', ((L.SY_X0 ?? c.xW) + c.xE) / 2, L.SY - c.oy, 0.05, 'b', 'rack-lab');
        for (const g of gaps) mk('横向通道', (c.xW + c.xE) / 2, g, 0.05, 'b', 'rack-lab');
        return;
      }
      const cx = L.RACK_CX[f.rack - 1], s = f.side === 'W' ? -1 : 1, fx = cx + s * (FACE_X + 0.05);
      // 西面从西往东看，南端在右；东面从东往西看，南端在左。层号放在画面左端
      const leftY = f.side === 'W' ? c.yN + 0.35 : c.yS - 0.35;
      L.LEV.forEach((h, l) => mk(`${l + 1} 层`, fx, leftY, h + 0.16, 'l', 'rack-lab', l));
      for (const colN of [...new Set([1, ...Array.from({ length: Math.floor(nCol / 5) }, (_, k) => 5 * (k + 1)), ...L.SEGY.map((_, j) => j * L.COLS_PER_SEG + 1), nCol])].sort((a, b) => a - b)) {
        const j = Math.floor((colN - 1) / L.COLS_PER_SEG), i = (colN - 1) % L.COLS_PER_SEG;
        mk(String(colN), fx, L.SEGY[j][0] + 0.25 + L.SLOT_PITCH * i - c.oy, 0.32, 't', 'rack-lab');
      }
      mk('南端', fx, c.yS - 0.2, UP_H + 0.15, 'b', 'twin-lab');
      mk('北端', fx, c.yN + 0.2, UP_H + 0.15, 'b', 'twin-lab');
      for (const g of gaps) mk('横向通道', fx, g, UP_H + 0.15, 'b', 'rack-lab');
      c.applyLabColor();
    };
    c.applyLabColor = () => { for (const l of c.labs) if (l.el.className === 'rack-lab') l.el.style.color = c.dark ? '#aab4b8' : '#56616a'; };
    const _v = new THREE.Vector3();
    const _w = new THREE.Vector3();
    const placeLabels = (w: number, h: number) => {
      // 层号挤在一起时隔层显示
      const lv = c.labs.filter((l: any) => l.lv != null);
      let step = 1;
      if (lv.length > 1) { _v.copy(lv[0].p).project(camera); _w.copy(lv[1].p).project(camera); const gap = Math.abs(_v.y - _w.y) * h / 2; step = gap >= 12 ? 1 : gap >= 6 ? 2 : 7; }
      for (const l of c.labs) {
        _v.copy(l.p).project(camera);
        const vis = _v.z < 1 && Math.abs(_v.x) < 1.02 && Math.abs(_v.y) < 1.02 && (l.lv == null || l.lv % step === 0);
        l.el.style.display = vis ? '' : 'none';
        if (!vis) continue;
        const px = ((_v.x + 1) / 2) * w, py = ((1 - _v.y) / 2) * h;
        l.el.style.transform = `translate(${px}px, ${py}px) ${l.a === 'b' ? 'translate(-50%, -100%)' : l.a === 't' ? 'translate(-50%, 2px)' : 'translate(calc(-100% - 4px), -50%)'}`;
      }
    };

    // ---------- 悬停和点击
    const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
    const hitAt = (e: PointerEvent) => {
      const r = renderer.domElement.getBoundingClientRect();
      mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(mouse, camera);
      if (!c.built) return null;
      if (!c.face) {
        const hit = ray.intersectObjects(c.racks.map((x: any) => x.pick), false)[0];
        if (!hit) return null;
        const rack = hit.object.userData.rack as number;
        const sd = (hit.point.x < c.L.RACK_CX[rack - 1] ? 'W' : 'E') as Side;
        return { kind: 'face' as const, face: { rack, side: rackHasSide(c.L, rack, sd) ? sd : ((sd === 'W' ? 'E' : 'W') as Side) } };
      }
      const hit = ray.intersectObject(c.facePlane, false)[0];
      if (!hit) return null;
      const L: Layout = c.L, ly = -hit.point.z + c.oy, h = hit.point.y;
      const j = L.SEGY.findIndex(([y0]) => ly >= y0 && ly < y0 + L.COLS_PER_SEG * L.SLOT_PITCH);
      const l = L.LEV.findIndex((z) => h >= z - 0.04 && h < z + 0.31);
      if (j < 0 || l < 0) return null;
      const colN = j * L.COLS_PER_SEG + Math.floor((ly - L.SEGY[j][0]) / L.SLOT_PITCH) + 1;
      if (slotSkipped(L, c.face.rack, colN, c.face.side)) return null;
      const code = `R${c.face.rack}-${c.face.side}-${pad(colN)}-${l + 1}`;
      return { kind: 'slot' as const, code, i: c.idx.get(code) as number };
    };
    const showTip = (e: PointerEvent, html: string | null) => {
      const t = tipRef.current; if (!t) return;
      if (!html) { t.style.display = 'none'; return; }
      const r = el.getBoundingClientRect();
      t.innerHTML = html; t.style.display = '';
      const x = e.clientX - r.left + 14, y = e.clientY - r.top + 14;
      t.style.transform = `translate(${Math.min(x, r.width - t.offsetWidth - 6)}px, ${Math.min(y, r.height - t.offsetHeight - 6)}px)`;
    };
    let down: { x: number; y: number } | null = null;
    const onMove = (e: PointerEvent) => {
      if (e.buttons) { showTip(e, null); return; }
      const h = hitAt(e);
      const key = !h ? null : h.kind === 'face' ? `${h.face.rack}${h.face.side}` : h.code;
      renderer.domElement.style.cursor = h ? 'pointer' : '';
      if (!h) { showTip(e, null); } else if (h.kind === 'face') {
        showTip(e, `<b>${faceName(h.face)}</b><br/>点击查看这一面`);
      } else {
        const st = c.st[h.i], fl = c.fl[h.i];
        showTip(e, `<b>${h.code}</b><br/>${ST_TEXT[st]}${fl !== '-' && st !== '2' ? ` · ${FL_TEXT[fl] ?? ''}` : ''}${c.lk[h.i] === '1' ? ' · 锁定' : ''}`);
      }
      if (key === c.hover) return;
      c.hover = key;
      c.faceHl.visible = h?.kind === 'face';
      if (h?.kind === 'face') { const cx = c.L.RACK_CX[h.face.rack - 1]; c.faceHl.position.set(cx + (h.face.side === 'W' ? -1 : 1) * (FACE_X + 0.02), UP_H / 2, -c.yC); }
      c.hoverHl.visible = h?.kind === 'slot';
      if (h?.kind === 'slot') { const s: SlotG = c.slots[h.i]; c.hoverHl.position.set(s.x, s.h - 0.03, -s.y); }
      c.dirty = true;
    };
    const onDown = (e: PointerEvent) => { down = { x: e.clientX, y: e.clientY }; };
    const onUp = (e: PointerEvent) => {
      if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 5) { down = null; return; }
      down = null;
      const h = hitAt(e);
      if (h?.kind === 'face') cb.current.onFace(h.face);
      else if (h?.kind === 'slot') cb.current.onSlot(h.code);
    };
    const onLeave = () => { if (tipRef.current) tipRef.current.style.display = 'none'; if (c.hover) { c.hover = null; c.faceHl && (c.faceHl.visible = false); c.hoverHl && (c.hoverHl.visible = false); c.dirty = true; } };
    renderer.domElement.addEventListener('pointermove', onMove);
    renderer.domElement.addEventListener('pointerdown', onDown);
    renderer.domElement.addEventListener('pointerup', onUp);
    renderer.domElement.addEventListener('pointerleave', onLeave);

    const resize = () => {
      const r = el.getBoundingClientRect(); renderer.setSize(r.width, r.height, false); camera.aspect = r.width / Math.max(1, r.height); camera.updateProjectionMatrix(); c.dirty = true;
      // 用户还没动过镜头：按新尺寸重新取景
      if (c.built && !c.userMoved) {
        const v = c.face ? c.faceCam(c.face) : c.overviewCam();
        if (c.anim) { c.anim.p1 = v.p; c.anim.t1 = v.t; } else { camera.position.copy(v.p); controls.target.copy(v.t); controls.update(); }
      }
    };
    const ro = new ResizeObserver(resize); ro.observe(el); resize();

    // ---------- 数据
    (async () => {
      const [L, bm] = await Promise.all([api<Layout>('/layout'), api<Bitmap & { bits: string }>('/slots/bitmap')]);
      if (disposed) return;
      build(L);
      c.applyTheme();
      c.loadBitmap(bm);
      c.applyFace(c.wantFace, true);
      setReady(true);
    })().catch(() => undefined);
    const s = rt();
    const onSlots = (list: Array<{ code: string; status: string; fill?: string; locked?: boolean }>) => {
      if (!c.built) return;
      for (const x of list) {
        const i = c.idx.get(x.code); if (i == null) continue;
        c.st[i] = ST_CHAR[x.status] ?? c.st[i];
        if (x.status === 'empty' || x.status === 'reserved_in') c.fl[i] = '-';
        else if (x.fill) c.fl[i] = FL_CHAR[x.fill] ?? 'f';
        else if (c.fl[i] === '-') c.fl[i] = 'f';
        if (x.locked != null) c.lk[i] = x.locked ? '1' : '0';
        c.applySlot(i);
      }
      c.totes.instanceMatrix.needsUpdate = true; c.totes.instanceColor.needsUpdate = true; c.locks.instanceMatrix.needsUpdate = true;
      c.dirty = true;
    };
    s.on('slots', onSlots);
    // 断线期间漏掉的变化：每分钟整体校正一次
    const timer = window.setInterval(() => { if (c.built) api<Bitmap & { bits: string }>('/slots/bitmap').then((bm) => !disposed && c.loadBitmap(bm)).catch(() => undefined); }, 60000);

    // ---------- 渲染（只在有变化时画）
    let raf = 0, last = performance.now();
    const loop = (now: number) => {
      const dt = Math.min(0.1, (now - last) / 1000); last = now;
      if (c.anim) {
        const a = c.anim; a.k = Math.min(1, a.k + dt / 0.9); const e = a.k * a.k * (3 - 2 * a.k);
        camera.position.lerpVectors(a.p0, a.p1, e); controls.target.lerpVectors(a.t0, a.t1, e);
        camera.fov = a.f0 + (a.f1 - a.f0) * e; camera.updateProjectionMatrix();
        if (a.k >= 1) c.anim = null;
        c.dirty = true;
      }
      if (controls.update()) c.dirty = true;
      if (c.dirty) {
        c.dirty = false;
        renderer.render(scene, camera);
        const r = el.getBoundingClientRect();
        placeLabels(r.width, r.height);
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);

    return () => {
      disposed = true; cancelAnimationFrame(raf); ro.disconnect(); clearInterval(timer);
      s.off('slots', onSlots);
      renderer.domElement.removeEventListener('pointermove', onMove);
      renderer.domElement.removeEventListener('pointerdown', onDown);
      renderer.domElement.removeEventListener('pointerup', onUp);
      renderer.domElement.removeEventListener('pointerleave', onLeave);
      controls.dispose();
      scene.traverse((o: any) => { o.geometry?.dispose?.(); });
      Object.values(mat).forEach((m) => m.dispose());
      renderer.dispose(); renderer.domElement.remove();
      if (labsRef.current) labsRef.current.innerHTML = '';
      c.built = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 主题
  useEffect(() => {
    c.applyTheme = () => {
      if (!c.scene) return;
      const S = SCENE[dark ? 'dark' : 'light'];
      c.scene.background = new THREE.Color(S.bg);
      c.mat.floor.color.set(S.floor1);
      c.mat.zone.color.set(dark ? '#30373b' : '#d0d5d8');
      c.mat.frame.color.set(dark ? '#66737a' : '#8a969c');
      c.mat.panel.color.set(dark ? '#23282c' : '#f4f3ef');
      c.mat.equip.color.set(dark ? '#3b4246' : '#b9c0c3');
      c.mat.lock.color.set(slotPalette(dark).locked);
      c.mat.hover.color.set(dark ? '#ffffff' : '#1d2226');
      c.refreshSlots?.(); c.applyLabColor?.();
      c.dirty = true;
    };
    if (c.built) c.applyTheme();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dark]);

  // 切换全库 / 某一面
  useEffect(() => { if (c.built) c.applyFace(face, false); }, [face?.rack, face?.side]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { c.applySel?.(); }, [selected]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="twin-wrap" ref={wrap}>
      <div className="twin-labels" ref={labsRef} />
      <div className="rack-tip" ref={tipRef} style={{ display: 'none' }} />
      {!ready && <div style={{ position: 'absolute', inset: 0, display: 'grid', placeItems: 'center' }}><Spin size="large" /></div>}
      <div className={dark ? 'rack-hint dark' : 'rack-hint'}>{face ? '点箱位看详情 · 拖动旋转 · 滚轮缩放 · 右键平移' : '点击货架的一面放大查看 · 拖动旋转 · 滚轮缩放'}</div>
    </div>
  );
}
