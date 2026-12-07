// 天车（空中输送小车）演示（11-10「把天车运输放到三维本地网页里」）：楼上每层一条吊在天花板下的轨道、一台小车，
// 在垂直输送机出箱口正上方放下吊具抓周转箱 → 收起 → 沿轨道开到某条产线的线头 → 把箱子放到线头台面的接料位 → 空车回来接下一箱。
// 代替原来楼上每层那台地面接箱机器人（vlift.ts 里的 bots，createVLift(..., { bots: false }) 关掉）。
// 只是示意动画：单轨往返、每层一台车，不进仓储系统的调度仿真；路线、台数、道岔和空箱回流待厂家设计。
// 路线数据在 overhead_routes.json（楼内局部 [lx, ly]）；three 里是 (lx, 高, −ly)，挂在各层模型的组下面。
// 核对脚本：python -X utf8 模型/check_overhead.py（柱子间隙、不穿墙、不从产线台面上方过、放箱点在线头台面上）。
import * as THREE from 'three';
import DATA from './overhead_routes.json';

type P = [number, number];
interface Station { line: string; at: P; path: P[]; stub?: number[] }
interface Route { pick: P; label: P; rails: P[][]; stations: Station[] }
export const OH_ROUTES = (DATA as unknown as { floors: Record<string, Route> }).floors;
export const OH_COLOR = '#e38b2c';

// 梁下净高（2026-11-13，同 无人仓储系统 layout.ts 的 BEAM_CLEAR）：二层最低梁底 3.2 m、三层 3.6 m。轨道、小车、吊着的箱子都要在梁下。
// 两层用同一个高度，按矮的二层定：梁底往下留 HANG 给吊挂件和小车轮架（0.35 m 是假设，待厂家定），轨道中心 2.85 m，吊具收起时箱底离地约 2.24 m。
// 此前按照片估算的楼板底 3.9 m 把轨道画在 3.05 m，离二层梁底只有 0.1 m，吊挂件放不下。核对：python -X utf8 模型/check_overhead.py 的第 ⑦ 项。
const BEAM_MIN = 3.2, HANG = 0.35;
const RAIL_Y = BEAM_MIN - HANG, CEIL = 3.9; // 轨道中心高；CEIL = 模型里画的楼板底（同 build_floors_upper.py 的 H_EXT，照片估算），只用来画吊杆
const SPEED = 1.0, HOIST = 0.6;             // 小车、吊具速度 m/s
const OUT_H = 0.82, DROP_H = 1.0;           // 箱子中心高：出箱辊道上（同 vlift.ts）、线头台面接料位上（台面 0.78 + 皮带 + 垫板）
const GRIP_UP = RAIL_Y - 0.29, GRIP_GAP = 0.17;      // 吊具收起时的高度（车身底下 0.04）；吊具到箱子中心
const BODY_Y = RAIL_Y - 0.16;               // 车身中心高
const KEEP = 45;                            // 放到线头的箱子多少秒后收走（当作产线领用了）

type Phase = 'idle' | 'down1' | 'up1' | 'go' | 'down2' | 'up2' | 'back';
interface Cart { k: string; x: number; y: number; yaw: number; h: number; phase: Phase; wait: number; pts: P[]; seg: number; s: number;
  target: number; carry: boolean; trip: number; done: number; keep: number[];
  // 流程演示（story.ts）：want 点名送哪个放箱点；story 车上这箱是不是演示跟着的；storyDone 送到过几箱；hot 哪个放箱点上放着那一箱（−1 没有）
  want: number | null; story: boolean; storyDone: number; hot: number;
  mesh: THREE.Group | null; grip: THREE.Group | null; cables: THREE.Mesh[]; tote: THREE.Mesh | null; left: THREE.Mesh[] }

/** src：垂直输送机那边的出箱口（vlift.ts）——ready(k) 出箱口有没有箱，take(k) 抓走 */
export function createOverhead(src: { ready(k: string): boolean; take(k: string): boolean | void }) {
  const M = (c: number, o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.55, ...o });
  const mRail = M(0xe38b2c, { metalness: 0.2 }), mRod = M(0x8a9198), mBody = M(0xf2c230), mDark = M(0x30363c), mTote = M(0x2f6fd0), mHot = M(0xe5532d), mPad = M(0xf0b46a), mStub = M(0x9aa3ad, { metalness: 0.3 });
  const toteGeo = new THREE.BoxGeometry(0.6, 0.3, 0.4);
  const mesh = (geo: THREE.BufferGeometry, mat: THREE.Material, shadow = true) => {
    const m = new THREE.Mesh(geo, mat); m.name = '天车'; m.castShadow = shadow; return m;   // 名字带「天车」：漫游碰撞不算它（campus.ts buildCollide）
  };
  const yawOf = (a: P, b: P) => Math.atan2(b[1] - a[1], b[0] - a[0]);   // three 里 −y 是北：atan2(dy, dx) 直接当绕竖轴的角

  const carts: Record<string, Cart> = {};
  for (const k of Object.keys(OH_ROUTES)) {
    const r = OH_ROUTES[k];
    carts[k] = { k, x: r.pick[0], y: r.pick[1], yaw: yawOf(r.rails[0][0], r.rails[0][1]), h: GRIP_UP, phase: 'idle', wait: Math.random() * 2,
      pts: [], seg: 0, s: 0, target: 0, carry: false, trip: 0, done: 0, keep: r.stations.map(() => 0), want: null, story: false, storyDone: 0, hot: -1,
      mesh: null, grip: null, cables: [], tote: null, left: [] };
  }

  function attach(k: string, g: THREE.Object3D) {       // 楼上某层模型载入后挂上去；轨道、接料位一直显示，小车只在演示时动
    const r = OH_ROUTES[k], C = carts[k];
    if (!r || C.mesh) return;
    const grp = new THREE.Group(); grp.name = '天车'; g.add(grp);
    for (const line of r.rails) {
      for (let i = 0; i + 1 < line.length; i++) {
        const a = line[i], b = line[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
        const rail = mesh(new THREE.BoxGeometry(len + 0.14, 0.1, 0.14), mRail);
        rail.position.set((a[0] + b[0]) / 2, RAIL_Y, -(a[1] + b[1]) / 2); rail.rotation.y = yawOf(a, b);
        grp.add(rail);
        const n = Math.max(1, Math.round(len / 2.4));                     // 吊杆：约 2.4 m 一根，吊到楼板底
        for (let j = 0; j <= n; j++) {
          if (j === 0 && i > 0) continue;
          const t = j / n, rod = mesh(new THREE.BoxGeometry(0.04, CEIL - RAIL_Y - 0.05, 0.04), mRod, false);
          rod.position.set(a[0] + (b[0] - a[0]) * t, (RAIL_Y + 0.05 + CEIL) / 2, -(a[1] + (b[1] - a[1]) * t));
          grp.add(rod);
        }
      }
    }
    for (const st of r.stations) {                      // 线头接料位：台面上一块垫板；放下的箱子先藏着
      const yaw = yawOf(st.path[st.path.length - 2], st.path[st.path.length - 1]);
      if (st.stub) {                                    // 11-30 线头外接的接料台（延伸辊道）：台面和线头一样高，四条腿
        const [x0, y0, x1, y1] = st.stub, w = x1 - x0, d = y1 - y0, top = DROP_H - 0.18;
        const deck = mesh(new THREE.BoxGeometry(w, 0.06, d), mStub);
        deck.position.set((x0 + x1) / 2, top - 0.03, -(y0 + y1) / 2); grp.add(deck);
        for (const [lx, ly] of [[x0 + 0.05, y0 + 0.05], [x1 - 0.05, y0 + 0.05], [x0 + 0.05, y1 - 0.05], [x1 - 0.05, y1 - 0.05]]) {
          const leg = mesh(new THREE.BoxGeometry(0.04, top - 0.06, 0.04), mStub, false);
          leg.position.set(lx, (top - 0.06) / 2, -ly); grp.add(leg);
        }
      }
      const pad = mesh(new THREE.BoxGeometry(0.66, 0.03, 0.46), mPad, false);
      pad.position.set(st.at[0], DROP_H - 0.165, -st.at[1]); pad.rotation.y = yaw; pad.receiveShadow = true;
      const t = mesh(toteGeo, mTote);
      t.position.set(st.at[0], DROP_H, -st.at[1]); t.rotation.y = yaw; t.visible = false;
      grp.add(pad, t); C.left.push(t);
    }
    const cart = new THREE.Group(); cart.name = '天车';
    const body = mesh(new THREE.BoxGeometry(0.62, 0.18, 0.42), mBody); body.position.y = BODY_Y;
    const truck = mesh(new THREE.BoxGeometry(0.5, 0.1, 0.2), mDark); truck.position.y = RAIL_Y + 0.02;
    const grip = new THREE.Group();                     // 吊具：一块抓板 + 抓着的箱子，整体上下
    const plate = mesh(new THREE.BoxGeometry(0.64, 0.04, 0.44), mDark);
    const tote = mesh(toteGeo, mTote); tote.position.y = -GRIP_GAP; tote.visible = false;
    grip.add(plate, tote);
    const cables = [-0.22, 0.22].map((dx) => { const c = mesh(new THREE.BoxGeometry(0.02, 1, 0.02), mDark, false); c.position.x = dx; return c; });
    cart.add(body, truck, grip, ...cables);
    grp.add(cart);
    C.mesh = cart; C.grip = grip; C.cables = cables; C.tote = tote;
    sync();
  }

  function travel(C: Cart, dt: number) {                // 沿折线走，走完返回 true
    let d = SPEED * dt;
    while (d > 0 && C.seg < C.pts.length - 1) {
      const [ax, ay] = C.pts[C.seg], [bx, by] = C.pts[C.seg + 1];
      const len = Math.hypot(bx - ax, by - ay) || 1e-6;
      const step = Math.min(d, len - C.s);
      C.s += step; d -= step;
      C.x = ax + (bx - ax) * (C.s / len); C.y = ay + (by - ay) * (C.s / len);
      C.yaw = Math.atan2(by - ay, bx - ax);
      if (C.s >= len - 1e-6) { C.seg++; C.s = 0; }
    }
    return C.seg >= C.pts.length - 1;
  }
  function hoist(C: Cart, to: number, dt: number) {     // 吊具升降到 to，高度到了返回 true
    const d = HOIST * dt;
    if (Math.abs(C.h - to) <= d) { C.h = to; return true; }
    C.h += Math.sign(to - C.h) * d;
    return false;
  }
  function stepCart(C: Cart, dt: number) {
    const R = OH_ROUTES[C.k];
    for (let i = 0; i < C.keep.length; i++) if (C.keep[i] > 0) C.keep[i] = Math.max(0, C.keep[i] - dt);
    if (C.wait > 0) { C.wait -= dt; return; }
    switch (C.phase) {
      case 'idle':                                      // 停在出箱口上方，等出箱口有箱
        if (src.ready(C.k)) C.phase = 'down1';
        break;
      case 'down1':
        if (hoist(C, OUT_H + GRIP_GAP, dt)) { C.story = src.take(C.k) === true; C.carry = true; C.wait = 1.0; C.phase = 'up1'; }
        break;
      case 'up1':
        if (hoist(C, GRIP_UP, dt)) {
          if (C.story && C.want != null) { C.target = C.want; C.want = null; }   // 演示那一箱送到点名的线头
          else { C.target = C.trip % R.stations.length; C.trip++; }
          C.pts = R.stations[C.target].path; C.seg = 0; C.s = 0; C.phase = 'go';
        }
        break;
      case 'go':
        if (travel(C, dt)) { C.keep[C.target] = 0; if (C.hot === C.target) C.hot = -1; C.phase = 'down2'; }   // 上一箱还在接料位的话先当作领走了
        break;
      case 'down2':
        if (hoist(C, DROP_H + GRIP_GAP, dt)) {
          C.carry = false; C.keep[C.target] = KEEP; C.done++; C.wait = 1.0; C.phase = 'up2';
          if (C.story) { C.story = false; C.storyDone++; C.hot = C.target; }
        }
        break;
      case 'up2':
        if (hoist(C, GRIP_UP, dt)) { C.pts = R.stations[C.target].path.slice().reverse(); C.seg = 0; C.s = 0; C.phase = 'back'; }
        break;
      case 'back':
        if (travel(C, dt)) C.phase = 'idle';
        break;
    }
  }
  function sync() {
    for (const k of Object.keys(carts)) {
      const C = carts[k];
      if (!C.mesh || !C.grip || !C.tote) continue;
      C.mesh.position.set(C.x, 0, -C.y);
      C.mesh.rotation.y = C.yaw;
      C.grip.position.y = C.h;
      C.tote.visible = C.carry; C.tote.material = C.story ? mHot : mTote;
      const top = BODY_Y - 0.09, len = Math.max(0.01, top - C.h);
      for (const c of C.cables) { c.scale.y = len; c.position.y = (top + C.h) / 2; }
      C.left.forEach((t, i) => { t.visible = C.keep[i] > 0; t.material = i === C.hot ? mHot : mTote; });
    }
  }
  const railLen = (r: Route) => r.rails.reduce((s, line) => s + line.slice(1).reduce((t, p, i) => t + Math.hypot(p[0] - line[i][0], p[1] - line[i][1]), 0), 0);
  return {
    attach, sync,
    step(dt: number) { for (const k of Object.keys(carts)) stepCart(carts[k], dt); },
    /** 天车已放到各线线头的箱数（HUD 用） */
    get delivered() { return Object.values(carts).reduce((s, C) => s + C.done, 0); },
    /** 各层轨道长度 m、放箱点数（说明文字、调试用） */
    get info() { return Object.fromEntries(Object.keys(OH_ROUTES).map((k) => [k, { rail: +railLen(OH_ROUTES[k]).toFixed(1), stations: OH_ROUTES[k].stations.length }])); },
    carts,
    // ---- 流程演示（story.ts）用
    /** 演示那一箱（出箱口上等着的）送到第 i 个放箱点 */
    request(k: string, i: number) { const C = carts[k]; if (C) C.want = i; },
    /** 小车吊着的箱子现在的世界坐标（模型没载入时 null） */
    pos(k: string) {
      const C = carts[k];
      if (!C || !C.grip) return null;
      const v = C.grip.getWorldPosition(new THREE.Vector3()); v.y -= GRIP_GAP;
      return v;
    },
  };
}
export type Overhead = ReturnType<typeof createOverhead>;
