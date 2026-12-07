// 垂直输送机演示（11-04 加、同日删；11-05「现在可以加上打通天花板的那个运输机了」恢复，位置按现在的布局）：每栋一台料箱提升机，1F 备料后装箱 → 井道往上 → 2F / 3F 南面出箱，
// 楼上每层一台机器人在出箱口接箱，送到各条产线线头，放下后回来接下一箱。只是示意动画，不进仓储系统的调度仿真。
// 11-10「把天车运输放到三维本地网页里」：楼上接箱改由天车（overhead.ts）做，campus.ts 用 { bots: false } 关掉这里的地面机器人；机器人的代码和路线留着，想换回去把那个开关去掉。
// 坐标：楼上各层用楼内局部 (lx, ly)，three 里是 (lx, 高, −ly)，挂在各层模型的组下面；1F 用世界坐标，挂在 1F 场景组下面。
import * as THREE from 'three';
import OHR from './overhead_routes.json';

type Bld = '26' | '28';
type Up = '2F' | '3F';
type P = [number, number];

/** 井道（楼内局部 [lx0, ly0, lx1, ly1]，同 floors_upper.py 的 VLIFT）；出箱口都在南面，1F 进箱口 28栋朝东（备料区）、26栋朝东（货梯前通道，12-03 晚） */
export const VLIFT: Partial<Record<Bld, { rect: number[]; inSide: 'E' | 'W' | 'S' }>> = {
  '28': { rect: [5.0, 44.6, 6.8, 46.2], inSide: 'E' },
  // 12-03 晚「无尘车间方案还需要加上垂直输送机，你自己找合适的位置放」：8775 用回原来的井道（一度从南面的架高辊道接洁净区里的提升机，inSide 'S'）；
  // 同晚 用户「这里的垂直输送机是给外面仓库的货物送上楼用的」→ 1F 在货梯前通道（非洁净）装箱，进箱口朝东（layout.ts VLIFTS 那一段辊道台）
  '26': { rect: [4.6, 44.6, 6.4, 46.2], inSide: 'E' },
  // 12-02 晚 用户「不要这个提升机了」→「整台拆，改走货梯」：26栋 那台（原 [4.6, 44.6, 6.4, 46.2]）1F–3F 整台拆掉，见下面 PADS
};
/** 12-02 晚 没有垂直输送机的楼层：天车取箱点（overhead_routes.json 的 pick）下面放一张人工接料台，齐套箱推车从货梯送上来，
 *  每隔 PAD_REFILL 秒补一箱（示意）；天车照旧在这里取箱 */
const PAD_REFILL = 14, PAD_TOP = 0.67;
const PADS: Record<string, P> = Object.fromEntries(Object.entries((OHR as unknown as { floors: Record<string, { pick: P }> }).floors)
  .filter(([k]) => !VLIFT[k.slice(0, 2) as Bld]).map(([k, r]) => [k, r.pick]));
export const PAD_KEYS = Object.keys(PADS);
/** 楼上机器人路线：第 0 点是出箱口前的接箱位，stops 是放箱的点（路线上的序号），每趟去一个，轮流 */
const ROUTES: Record<string, { path: P[]; stops: number[] }> = {
  // 28栋2F / 26栋3F 同一格局：西带北段线头、中间北线线头、中间横过道、西带横过道
  '28-2F': { path: [[5.9, 43.35], [4.5, 41.6], [10.25, 42.4], [14.4, 42.6], [10.25, 40.0], [10.25, 26.1], [14.4, 26.1], [4.5, 27.9]], stops: [1, 3, 6, 7] },
  '26-3F': { path: [[5.5, 43.35], [4.5, 41.6], [10.25, 42.4], [14.4, 42.6], [10.25, 40.0], [10.25, 26.1], [14.4, 26.1], [4.5, 27.9]], stops: [1, 3, 6, 7] },
  // 11-17「多余的提升机需要移除掉」：28栋 那台只到 2F，原来 28栋3F 的出箱口和接箱路线去掉（见 STOPS）
  // 26栋2F：西带北段两条线线头（11-09 线头缩到 41.4，北边是排废房），再经走廊到两段之间的横过道
  '26-2F': { path: [[5.5, 43.35], [5.5, 42.0], [3.55, 42.0], [8.0, 42.0], [8.0, 30.5], [3.55, 30.5]], stops: [2, 5] },
};
/** 每栋停哪几层（同 floors_upper.py 的 VLIFT_STOPS）：11-17 起 28栋 只到 2F */
const STOPS: Record<Bld, Up[]> = { '28': ['2F'], '26': ['2F', '3F'] };   // 12-03 晚「无尘车间方案还需要加上垂直输送机，你自己找合适的位置放」：26栋恢复 2F / 3F 出箱。此前 '26': []
const IN_S_H = 2.2;   // 1F 南面进箱口高（架高辊道）   // 12-02 晚 26栋 垂直输送机拆掉
const SPEED = 1.2, OUT_H = 0.82;                       // 机器人 m/s；出箱辊道面高
/** 1F 层高（到 2F 楼面），按栋；11-17 起由 campus.ts 按实测层高设（setVLiftH1） */
const H1: Record<string, number> = { 26: 4.8, 28: 4.8 };
export function setVLiftH1(m: Record<string, number>) { Object.assign(H1, m); }

interface Bot { k: string; mesh: THREE.Group | null; tote: THREE.Mesh | null; pts: P[]; seg: number; s: number; wait: number;
  phase: 'idle' | 'go' | 'drop' | 'back' | 'pick'; trip: number; x: number; y: number; yaw: number; carry: boolean }
// want：流程演示（story.ts）点名下一趟送哪层；story：这一趟送的是演示跟着的那一箱；storyAt：那一箱现在停在哪层出箱口；hold：这层先不送平常的箱子
interface Lift { b: Bld; t: number; dest: Up; ready: Record<Up, boolean>; next: Up; want: Up | null; story: boolean; storyAt: Up | null; hold: Record<Up, boolean> }

/** opts.bots = false：楼上不要地面接箱机器人（11-10 改用天车接箱，见 overhead.ts），出箱口的箱子由 ready / take 交给天车 */
export function createVLift(f1: THREE.Object3D, origin: (b: Bld) => [number, number], opts: { bots?: boolean } = {}) {
  const BOTS = opts.bots !== false;
  const M =(c: number) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6 });
  const mTote = M(0x2f6fd0), mHot = M(0xe5532d), mBody = M(0x3b4148), mTop = M(0xd9dde0), mLamp = M(0x35c46a);
  const toteGeo = new THREE.BoxGeometry(0.6, 0.3, 0.4);
  const newTote = () => { const m = new THREE.Mesh(toteGeo, mTote); m.castShadow = true; return m; };

  // 1F：进箱台上的箱子 → 推进井道 → 往上出 1F 顶（看着像上楼了）
  const g1 = new THREE.Group(); g1.visible = false; f1.add(g1);
  const SHAFTS = (['28', '26'] as Bld[]).filter((b) => VLIFT[b]);   // 12-02 晚 只剩 28栋 那台
  const lifts: Lift[] = SHAFTS.map((b, i) => ({ b, t: i * 5, dest: '2F', ready: { '2F': false, '3F': false }, next: '2F', want: null, story: false, storyAt: null, hold: { '2F': false, '3F': false } }));
  const tote1 = Object.fromEntries(SHAFTS.map((b) => [b, newTote()])) as Record<Bld, THREE.Mesh>;
  for (const b of SHAFTS) g1.add(tote1[b]);
  const pads: Record<string, { ready: boolean; t: number }> = Object.fromEntries(PAD_KEYS.map((k, i) => [k, { ready: false, t: i * 5 }]));
  // 楼上：出箱口的箱子（井道里升上来 → 推到辊道上）和机器人
  const ups: Record<string, THREE.Group> = {};
  const toteUp: Record<string, THREE.Mesh> = {};
  const bots: Record<string, Bot> = {};
  for (const k of Object.keys(ROUTES)) {
    const r = ROUTES[k];
    bots[k] = { k, mesh: null, tote: null, pts: [], seg: 0, s: 0, wait: Math.random() * 2, phase: 'idle', trip: 0, x: r.path[0][0], y: r.path[0][1], yaw: Math.PI / 2, carry: false };
  }
  function attach(k: string, g: THREE.Object3D) {   // 楼上某层模型载入后挂上去
    if (PADS[k] && !ups[k]) {                          // 12-02 晚 人工接料台（一直显示）+ 台上的箱子（演示时出现）
      const [x, y] = PADS[k], pad = new THREE.Group(); pad.name = '天车接料台'; g.add(pad);
      const top = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.05, 0.7), mTop); top.position.set(x, PAD_TOP - 0.025, -y); top.castShadow = true;
      pad.add(top);
      for (const [dx, dz] of [[-0.4, -0.3], [0.4, -0.3], [-0.4, 0.3], [0.4, 0.3]]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(0.05, PAD_TOP - 0.05, 0.05), mBody); leg.position.set(x + dx, (PAD_TOP - 0.05) / 2, -y + dz); pad.add(leg); }
      const grp = new THREE.Group(); grp.visible = g1.visible; g.add(grp); ups[k] = grp;
      toteUp[k] = newTote(); toteUp[k].visible = false; toteUp[k].position.set(x, PAD_TOP + 0.15, -y); grp.add(toteUp[k]);
      return;
    }
    if (!ROUTES[k] || ups[k]) return;
    const grp = new THREE.Group(); grp.visible = g1.visible; g.add(grp); ups[k] = grp;
    toteUp[k] = newTote(); toteUp[k].visible = false; grp.add(toteUp[k]);
    if (!BOTS) return;
    const bot = new THREE.Group();
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.85, 0.28, 0.62), mBody); body.position.y = 0.16; body.castShadow = true;
    const top = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.04, 0.5), mTop); top.position.y = 0.32;
    const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.05, 0.4), mLamp); lamp.position.set(0.43, 0.2, 0);
    bot.add(body, top, lamp);
    const t = newTote(); t.position.y = 0.49; t.visible = false; bot.add(t);
    grp.add(bot);
    bots[k].mesh = bot; bots[k].tote = t;
  }

  const P3 = (b: Bld, lx: number, ly: number, h: number) => { const [ox, oy] = origin(b); return new THREE.Vector3(lx + ox, h, -(ly + oy)); };
  // 井道一趟 12 s：0–2 进箱台推进井道，2–6 在 1F 往上升，6–9 到楼上（从楼面升到出箱高度），9–10.5 推到出箱辊道
  const CYCLE = 12;
  function stepLift(L: Lift, dt: number) {
    const { rect, inSide } = VLIFT[L.b]!;
    const cx = (rect[0] + rect[2]) / 2, cy = (rect[1] + rect[3]) / 2;
    const k = (lv: Up) => `${L.b}-${lv}`;
    if (L.t === 0) {                                   // 这一趟送哪层：轮流，出箱口还压着箱子的那层先不送
      if (L.want) {                                    // 流程演示点名的一箱：等那层出箱口空出来就送，优先于平常的箱子
        if (L.ready[L.want]) return;
        L.dest = L.want; L.want = null; L.story = true;
      } else {
        const order: Up[] = (L.next === '2F' ? ['2F', '3F'] as Up[] : ['3F', '2F'] as Up[]).filter((lv) => STOPS[L.b].includes(lv));
        const d = order.find((lv) => !L.ready[lv] && !L.hold[lv]);
        if (!d) return;                                // 两层都没人接，等着
        L.dest = d; L.next = d === '2F' && STOPS[L.b].includes('3F') ? '3F' : '2F'; L.story = false;
      }
      const mat = L.story ? mHot : mTote;              // 演示跟着的那一箱换个颜色
      tote1[L.b].material = mat; const up0 = toteUp[`${L.b}-${L.dest}`]; if (up0) up0.material = mat;
    }
    L.t += dt;
    const t = L.t, m1 = tote1[L.b];
    const inS = inSide === 'S', inH = inS ? IN_S_H : OUT_H;   // 12-03 晚「无尘车间方案还需要加上垂直输送机，你自己找合适的位置放」：南面进箱（架高）
    const inX = inSide === 'E' ? rect[2] + 0.35 : inSide === 'W' ? rect[0] - 0.35 : cx, inY = inS ? rect[1] - 0.35 : cy;
    if (t < 2) { const a = t / 2; m1.visible = true; m1.position.copy(P3(L.b, inX + (cx - inX) * a, inY + (cy - inY) * a, inH)); }
    else if (t < 6) { m1.visible = true; m1.position.copy(P3(L.b, cx, cy, inH + (H1[L.b] - inH) * ((t - 2) / 4))); }
    else m1.visible = false;
    const tu = toteUp[k(L.dest)];
    if (tu) {
      if (t >= 6 && t < 9) { tu.visible = true; tu.position.set(cx, 0.05 + (OUT_H - 0.05) * ((t - 6) / 3), -cy); }
      else if (t >= 9 && t < 10.5) { const a = (t - 9) / 1.5; tu.visible = true; tu.position.set(cx, OUT_H, -(cy - (cy - rect[1] + 0.35) * a)); }
    }
    if (t >= 10.5 && !L.ready[L.dest]) { L.ready[L.dest] = true; if (L.story) L.storyAt = L.dest; if (tu) tu.position.set(cx, OUT_H, -(rect[1] - 0.35)); }
    if (t >= CYCLE) L.t = 0;
  }
  function stepBot(B: Bot, dt: number) {
    const R = ROUTES[B.k], b = B.k.slice(0, 2) as Bld, lv = B.k.slice(3) as Up;
    const L = lifts.find((l) => l.b === b);
    if (!L) return;                                    // 12-02 晚 这栋没有垂直输送机
    if (B.wait > 0) { B.wait -= dt; return; }
    if (B.phase === 'idle') {                          // 在接箱位等出箱口有箱
      if (!L.ready[lv]) return;
      B.phase = 'pick'; B.wait = 2.5; return;
    }
    if (B.phase === 'pick') {                          // 接走：出箱口空出来，井道可以再送这层
      L.ready[lv] = false; B.carry = true;
      const tu = toteUp[B.k]; if (tu) tu.visible = false;
      const stop = R.stops[B.trip % R.stops.length]; B.trip++;
      B.pts = R.path.slice(0, stop + 1); B.seg = 0; B.s = 0; B.phase = 'go'; return;
    }
    if (B.phase === 'drop') { B.carry = false; B.pts = B.pts.slice().reverse(); B.seg = 0; B.s = 0; B.phase = 'back'; return; }
    // go / back：沿折线走
    let d = SPEED * dt;
    while (d > 0 && B.seg < B.pts.length - 1) {
      const [ax, ay] = B.pts[B.seg], [bx, by] = B.pts[B.seg + 1];
      const len = Math.hypot(bx - ax, by - ay) || 1e-6;
      const step = Math.min(d, len - B.s);
      B.s += step; d -= step;
      B.x = ax + (bx - ax) * (B.s / len); B.y = ay + (by - ay) * (B.s / len);
      const want = Math.atan2(by - ay, bx - ax);
      B.yaw = want;
      if (B.s >= len - 1e-6) { B.seg++; B.s = 0; }
    }
    if (B.seg >= B.pts.length - 1) {
      if (B.phase === 'go') { B.phase = 'drop'; B.wait = 3; }
      else { B.phase = 'idle'; B.yaw = Math.PI / 2; }
    }
  }
  return {
    attach,
    setVisible(on: boolean) { g1.visible = on; for (const k of Object.keys(ups)) ups[k].visible = on; },
    step(dt: number) {
      for (const L of lifts) stepLift(L, dt);
      for (const k of PAD_KEYS) {                      // 12-02 晚 人工接料台：空了以后过 PAD_REFILL 秒推车送来一箱
        const S = pads[k];
        if (S.ready) continue;
        S.t += dt;
        if (S.t >= PAD_REFILL) { S.ready = true; S.t = 0; const tu = toteUp[k]; if (tu) tu.visible = true; }
      }
      if (BOTS) for (const k of Object.keys(bots)) stepBot(bots[k], dt);
    },
    /** 某层（'28-2F' 这样的键）出箱口上现在有没有箱子等着接 */
    ready(k: string) { if (pads[k]) return pads[k].ready; const L = lifts.find((l) => l.b === k.slice(0, 2)); return !!L && L.ready[k.slice(3) as Up]; },
    /** 把出箱口的箱子接走（天车用）：出箱口空出来，井道可以再送这层 */
    take(k: string) {
      if (pads[k]) { pads[k].ready = false; pads[k].t = 0; const tp = toteUp[k]; if (tp) tp.visible = false; return false; }   // 12-02 晚 人工接料台
      const L = lifts.find((l) => l.b === k.slice(0, 2)), lv = k.slice(3) as Up;
      const was = !!L && L.storyAt === lv;               // 接走的是不是流程演示跟着的那一箱
      if (L) { L.ready[lv] = false; if (was) L.storyAt = null; }
      const tu = toteUp[k]; if (tu) tu.visible = false;
      return was;
    },
    // ---- 流程演示（story.ts）用
    /** 下一趟把演示跟着的那一箱送到 lv（等那层出箱口空出来） */
    call(b: Bld, lv: Up) { const L = lifts.find((l) => l.b === b); if (L) L.want = lv; },
    /** 这层先不送平常的箱子（演示那一箱来之前把出箱口和天车空出来）；演示结束要放开 */
    hold(b: Bld, lv: Up, on: boolean) { const L = lifts.find((l) => l.b === b); if (L) L.hold[lv] = on; },
    /** 取消还没开始送的点名 */
    uncall(b: Bld) { const L = lifts.find((l) => l.b === b); if (L) L.want = null; },
    /** 演示那一箱走到哪了：wait 等井道 / in 推进井道 / rise 在 1F 往上 / up 到了楼上 / out 推到出箱口 / ready 在出箱口等天车；pos 是世界坐标 */
    story(b: Bld): { stage: 'wait' | 'in' | 'rise' | 'up' | 'out' | 'ready' | null; lv: Up | null; pos: THREE.Vector3 | null } {
      const L = lifts.find((l) => l.b === b);
      if (!L) return { stage: null, lv: null, pos: null };
      if (L.want) return { stage: 'wait', lv: L.want, pos: null };
      const up = (lv: Up) => { const m = toteUp[`${b}-${lv}`]; return m ? m.getWorldPosition(new THREE.Vector3()) : null; };
      if (L.storyAt) return { stage: 'ready', lv: L.storyAt, pos: up(L.storyAt) };
      if (!L.story || L.t <= 0) return { stage: null, lv: null, pos: null };
      const t = L.t, stage = t < 2 ? 'in' : t < 6 ? 'rise' : t < 9 ? 'up' : t < 10.5 ? 'out' : 'ready';
      return { stage, lv: L.dest, pos: t < 6 ? tote1[b].getWorldPosition(new THREE.Vector3()) : up(L.dest) };
    },
    /** 1F 进箱口的位置（楼内局部 [lx, ly]） */
    inlet(b: Bld): [number, number] { const v = VLIFT[b]; if (!v) return [0, 0]; const { rect, inSide } = v; if (inSide === 'S') return [(rect[0] + rect[2]) / 2, rect[1] - 0.35]; return [inSide === 'E' ? rect[2] + 0.35 : rect[0] - 0.35, (rect[1] + rect[3]) / 2]; },
    sync() {
      for (const k of Object.keys(bots)) {
        const B = bots[k];
        if (!B.mesh) continue;
        B.mesh.position.set(B.x, 0.0, -B.y);
        B.mesh.rotation.y = B.yaw;                      // three 里 −y 是北：atan2(dy, dx) 直接当绕竖轴的角
        if (B.tote) B.tote.visible = B.carry;
      }
    },
    /** 楼上各层已送到产线的箱数（HUD 用） */
    get delivered() { return Object.values(bots).reduce((s, B) => s + Math.max(0, B.trip - (B.carry ? 1 : 0)), 0); },
  };
}
export type VLiftDemo = ReturnType<typeof createVLift>;
