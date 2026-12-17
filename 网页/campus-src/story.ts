// 流程演示（11-10）：点一个按钮，镜头跟着一箱货走完一段流程，旁边列出每一步。三段，都在 28栋：
//   call  产线叫料：2F 线头叫料 → 仓储系统下出库任务 → 机器人去货架取箱 → 备料工作站拣选 → 推到垂直输送机 → 送上 2F → 天车抓箱 → 放到线头
//   aging 产线完成进老化房：线尾下线装箱 → 推到老化房 → 上老化架老化 → 老化完经传递窗递进包装车间、上包装线
//   fg    28栋2F 包装完成进成品仓：封箱码托 → 地牛拉到货梯 → 下 1F → 放在货梯门前 → 叉车机器人经叉车通道来接 → 北主通道西头、成品仓东墙 AGV 门 → 上托盘货架
//         （11-18：成品只进成品仓的托盘货架，不进机器人货架；以前这段是上架站放箱、机器人上架到成品区，第 5 步会去下「成品入库」单，叫来的是卸货的货车，卡住）
//   fg26  26栋3F 包装完成进成品仓（11-19）：码垛位码托 → 缠膜 → 地牛进货梯 → 下 1F → 申请过连廊（等机器人让开）→ 1F 室内连廊东车道 →
//         28栋 AMR 间 → 北墙检修门 → 南侧通道 → 出货装卸区 → 成品仓南墙快速门 → 成品待放行区 → 品质放行 → 叉车机器人上架。
//         过连廊的联锁、待放行区、放行、叉车取托都是仓储仿真里的（sim.passStart / passTry / passEnd、holdArrive / holdRelease），路线见 layout PASS28
// 机器人取箱、送工作站、上架用的是仓储仿真里真的任务（live.order 下单，再盯着那一箱）；垂直输送机、天车用 vlift.ts / overhead.ts
// 里给演示留的接口（call / hold / story、request / pos）；人推车、地牛、货梯这几段仿真里没有，按写在这里的路线走，只是示意。
// 坐标：2F 的东西挂在楼上模型的组下面，用楼内局部 (lx, 高, −ly)；1F 的挂在 1F 场景组下面，用世界坐标 (lx + ox, 高, −(ly + oy))。
import * as THREE from 'three';
import type { Live } from '../demo-src/live';
import type { VLiftDemo } from './vlift';
import { OH_ROUTES, type Overhead } from './overhead';
import type { CraneDyn, CellDyn, Layout } from '../../无人仓储系统/web/src/twin/scene';

type Bld = '26' | '28';
type Lv = '1F' | '2F' | '3F';
type P = [number, number];
export type StoryName = 'call' | 'aging' | 'fg' | 'fg26' | 'moldE' | 'moldM' | 'hoist26';   // 12-02 moldE / moldM：26栋1F 行车换模（东排 / 中排）；12-04 hoist26：26栋2F 绣花机吊装进场
interface WS { id: number; shelf: number[][]; shelfH: number; op: number[] }
export interface StoryCtx {
  scene: THREE.Object3D; f1: THREE.Object3D;
  live(): Live | null; vl: VLiftDemo; oh: Overhead;
  WH: { ox: number; oy: number }; WORKSTATIONS: WS[]; NY: number; UNMANNED: boolean;
  /** 11-19 26栋 成品托走 1F 室内连廊的地牛路线（厂区坐标，layout.ts PASS28.route），没有时 null */
  PASS: { route: number[][] } | null;
  org(b: Bld): [number, number]; level(lv: Lv, b?: Bld): number;
  /** 楼上某层模型的组（没载入就载入） */
  up(b: Bld, lv: Lv): Promise<THREE.Object3D>;
  /** 切到鸟瞰、只看这栋（both = 两栋都看）、看到这一层 */
  view(b: Bld | 'both', lv: Lv): Promise<void>;
  /** 镜头飞到这个点附近（之后每帧跟着 focus() 走）；off = 镜头相对这个点的位置，默认 (−9, 11, 10)（西南上方） */
  fly(p: THREE.Vector3, off?: THREE.Vector3): void;
  tr(zh: string, en: string): string;
  /** 步骤变了，重画面板 */
  onChange(): void;
  /** 12-02 26栋1F 行车换模：行车数据（layout.ts CRANE26）、可动的桥架（scene.ts craneBridge）、注塑单元、26栋分区（世界坐标） */
  crane26?: Layout['CRANE26']; cranes?: CraneDyn[]; cells?: CellDyn[]; zones26?: Array<{ name: string; rect: number[] }>; loop26?: number[][];
  /** 12-02 晚 26栋 隔间（世界坐标）：模仓的模具架 racks、保养维修的台子 benches（行车 3 换模动画用） */
  rooms26?: Array<{ name: string; racks?: number[][]; benches?: number[][] }>;
}
export interface Step { zh: string; en: string; enter?: () => void; tick: (dt: number) => boolean; pos: () => THREE.Vector3 | null; note?: () => string }

const B: Bld = '28', UP: Lv = '2F', K = '28-2F';
// 2F 路线（楼内局部坐标）。11-17 起 28栋2F 按装修公司实测布置图还原（floors_upper.floor_cad）：
// 线5 = 中间西列南段（lx 11.5–12.9，线尾（南头）ly 7.902：12-04 晚为让开老化房西墙门北移 1 m）；老化房在东南角，西墙门 ly 5.8–7.4、北墙门 lx 18.38–19.88 通包装车间
// （12-03 按匠芯 11-30 施工图从北墙东头 lx 25.0–25.9 挪到西头，双开 1.5 m）；
// 包装台1 lx 21.2–22.0、ly 12.7–24.7；包装车间西墙北头的门（ly 42.7–44.5）通电梯厅，货梯门 lx 10.2–11.7
const AGING = {
  tail: [12.2, 7.35] as P,                                   // 线5 线尾南边（车身南北向，北头离线尾约 0.12 m）
  toRoom: [[12.2, 7.35], [12.2, 6.6], [19.6, 6.6]] as P[],   // 往南到线尾外的过道，正对老化房西墙的门进去
  toPack: [[19.6, 6.6], [19.0, 6.6], [19.0, 11.9], [21.6, 11.9]] as P[],   // 沿老化房西边过道（墙到老化架 1.6 m）往北，出北墙西头的门进包装车间，到包装台1 南头
  onLine: [[21.6, 13.05], [21.6, 13.65]] as P[], lineH: 1.0, // 包装台1 南头台面上
};
const FG = {
  pallet: [21.6, 25.9] as P,                                 // 包装台1 北头外
  toLift: [[21.6, 25.9], [19.3, 27.0], [19.3, 43.6], [16.8, 43.6], [10.92, 43.6], [10.92, 46.4]] as P[],   // 包装车间 → 西墙北头的门 → 电梯厅 → 货梯
  fromLift: [[11.6, 46.9], [11.6, 45.7], [10.92, 44.6]] as P[],   // 1F：出货梯 → 放在货梯门前（FORK28.lift，叉车机器人从南边朝北叉）
};
// 11-19 26栋3F 包装车间2 → 28栋1F 成品仓。楼上用楼内局部坐标（装修公司实测布置图，floors_upper CAD_PACK）：码垛位 1 lx 21.0–22.2、ly 33.0–34.0，
// 缠膜机 lx 21.0–22.7、ly 35.2–36.9；包装车间2 西墙北头的门 ly 43.6–45.4 通电梯厅，货梯门 lx 10.22–11.82（ly 46.04）。
// 1F（11-19「改走连廊」）按 ctx.PASS.route 走：26栋 货梯 → 连廊西边的地牛道 → 28栋 原 AMR 间 → 北墙检修门 → 地牛道（11-27 晚起，不再走南侧通道南车道）→ 出货装卸区（同平面图「26栋成品」那条线）
// 12-16 晚 26栋3F 套用 28栋2F 布局（floors_upper._mirror26_3f）：码垛位 1 lx 21.3–22.5、ly 33.08–34.08，缠膜机 lx 21.3–23.0、ly 35.52–37.22；
// 电梯厅南墙伸到 lx 20.9（ly 43.0），门在电梯厅东墙 lx 20.96、ly 43.63–45.31 → 地牛从缠膜机往北走到 ly 44.47，再往西穿这樘门到货梯（离墙、设备都 ≥ 0.4 m）。
// 此前 pallet [21.6, 33.5]、缠膜 [21.85, 36.05]、toLift 经 [19.6, 36.05] → [19.6, 44.5] → [11.02, 44.5] → [11.02, 47.4]（新布局里穿电梯厅南墙）
const FG26 = {
  pallet: [21.9, 33.58] as P,
  toWrap: [[21.9, 33.58], [22.15, 36.37]] as P[],
  toLift: [[22.15, 36.37], [22.15, 44.47], [11.04, 44.47], [11.04, 47.34]] as P[],
  link: 3,                                                   // route 里第 3 个点（0 起）在 28栋 原 AMR 间里检修门南边（ly 3.0），前面一段连廊、后面一段 28栋 里
};
const HOT = 0xe5532d;
/** 推车停的位置：操作员背后 0.6 m（从货架指向操作员的方向）。11-18 工作站朝北以后是主通道那一侧 */
const cartAt = (w: WS): P => { const sx = (w.shelf[0][0] + w.shelf[1][0]) / 2, sy = (w.shelf[0][1] + w.shelf[1][1]) / 2, dx = w.op[0] - sx, dy = w.op[1] - sy, n = Math.hypot(dx, dy) || 1; return [+(w.op[0] + 0.6 * dx / n).toFixed(2), +(w.op[1] + 0.6 * dy / n).toFixed(2)]; };

export function createStory(ctx: StoryCtx) {
  const V = () => new THREE.Vector3();
  const M = (c: number, o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6, ...o });
  const mHot = M(HOT), mGrey = M(0x8a9198), mDark = M(0x30363c), mWood = M(0xb08a5a), mCarton = M(0xcda873), mGlow = M(0xf2a23a, { emissive: 0xf2a23a, emissiveIntensity: 0.9 }), mFilm = M(0xd8eef8, { transparent: true, opacity: 0.45, depthWrite: false, roughness: 0.2 });
  const toteGeo = new THREE.BoxGeometry(0.6, 0.3, 0.4);
  const box = (w: number, h: number, d: number, m: THREE.Material, x = 0, y = 0, z = 0) => {
    const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = true; o.name = '流程演示'; return o;
  };
  /** 手推车：车身沿 x，扶手在 −x 一头；上面 n 个箱子叠着 */
  function trolley(n: number) {
    const g = new THREE.Group();
    g.add(box(0.85, 0.06, 0.52, mGrey, 0, 0.24, 0), box(0.04, 0.75, 0.04, mDark, -0.42, 0.6, -0.22), box(0.04, 0.75, 0.04, mDark, -0.42, 0.6, 0.22), box(0.04, 0.04, 0.48, mDark, -0.42, 0.98, 0));
    for (const [x, z] of [[-0.32, -0.2], [0.32, -0.2], [-0.32, 0.2], [0.32, 0.2]]) g.add(box(0.1, 0.16, 0.06, mDark, x, 0.11, z));
    const totes = Array.from({ length: n }, (_, i) => { const t = new THREE.Mesh(toteGeo, mHot); t.castShadow = true; t.position.set(0.05, 0.42 + 0.31 * i, 0); g.add(t); return t; });
    return { g, totes };
  }
  /** 地牛 + 托盘：托盘沿 x 1.2 m，纸箱一层 4 个、两层；set(n) 显示前 n 个 */
  function palletJack() {
    const g = new THREE.Group();
    g.add(box(1.2, 0.14, 1.0, mWood, 0, 0.17, 0), box(0.3, 0.2, 0.5, mDark, -0.78, 0.2, 0), box(0.05, 0.9, 0.05, mDark, -0.9, 0.65, 0), box(0.05, 0.05, 0.4, mDark, -0.9, 1.1, 0));
    const cartons: THREE.Mesh[] = [];
    for (let l = 0; l < 2; l++) for (const [x, z] of [[-0.29, -0.24], [0.29, -0.24], [-0.29, 0.24], [0.29, 0.24]]) { const c = box(0.55, 0.34, 0.45, mCarton, x, 0.42 + 0.35 * l, z); c.visible = false; cartons.push(c); g.add(c); }
    const film = box(1.2, 0.74, 1.0, mFilm, 0, 0.6, 0); film.castShadow = false; film.visible = false; g.add(film);   // 11-19 缠绕膜
    return { g, set(n: number) { cartons.forEach((c, i) => { c.visible = i < n; }); }, film(on: boolean) { film.visible = on; } };
  }
  /** 沿折线走（pts 是楼内局部坐标）；place 把局部点换成物体在它父组里的 x、z；走完返回 true */
  function mover(obj: THREE.Object3D, pts: P[], speed: number, place: (p: P) => [number, number]) {
    let seg = 0, s = 0;
    const put = (x: number, y: number) => { const [X, Z] = place([x, y]); obj.position.x = X; obj.position.z = Z; };
    put(pts[0][0], pts[0][1]);
    if (pts.length > 1) obj.rotation.y = Math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]);
    return (dt: number) => {
      let d = speed * dt;
      while (d > 0 && seg < pts.length - 1) {
        const [ax, ay] = pts[seg], [bx, by] = pts[seg + 1], len = Math.hypot(bx - ax, by - ay) || 1e-6, st = Math.min(d, len - s);
        s += st; d -= st;
        put(ax + (bx - ax) * (s / len), ay + (by - ay) * (s / len));
        obj.rotation.y = Math.atan2(by - ay, bx - ax);          // three 里 −y 是北：atan2(dy, dx) 直接当绕竖轴的角
        if (s >= len - 1e-6) { seg++; s = 0; }
      }
      return seg >= pts.length - 1;
    };
  }
  const loc2 = (p: P): [number, number] => [p[0], -p[1]];                                   // 2F：挂在楼上模型组下
  const loc1 = (p: P): [number, number] => [p[0] + ctx.org(B)[0], -(p[1] + ctx.org(B)[1])];   // 1F：挂在 1F 场景组下（世界坐标）
  const w1 = (lx: number, ly: number, h: number) => V().set(lx + ctx.org(B)[0], h + ctx.level('1F'), -(ly + ctx.org(B)[1]));
  const w2 = (lx: number, ly: number, h: number) => V().set(lx + ctx.org(B)[0], h + ctx.level(UP), -(ly + ctx.org(B)[1]));
  const wp = (o: THREE.Object3D, dy = 0) => { const v = o.getWorldPosition(V()); v.y += dy; return v; };

  // ---- 盯着仓储仿真里的一箱：在货架上、在工作站上、还是在哪台机器人身上
  const onRobot = (code: string) => {
    const live = ctx.live(); if (!live || !code) return null;
    return live.sim.snapshot().robots.find((r) => r.car?.code === code || r.loads.some((t) => t && t.code === code)) ?? null;
  };
  const atStation = (code: string) => (ctx.live()?.toteAt.get(code) ?? '').startsWith('station:');
  const stationPos = (id: number, pos: number) => {
    const w = ctx.WORKSTATIONS.find((x) => x.id === id) ?? ctx.WORKSTATIONS[0], [sx, sy] = w.shelf[pos] ?? w.shelf[0];
    return w1(sx, sy, w.shelfH + 0.15);
  };
  let lastAt: THREE.Vector3 | null = null;
  function locate(code: string) {
    const live = ctx.live(); if (!live || !code) return lastAt;
    const at = live.toteAt.get(code) ?? '';
    if (at.startsWith('slot:')) {
      const i = live.slotIdx.get(at.slice(5)); if (i != null) { const s = live.SL[i]; lastAt = V().set(s.x, s.h + 0.15 + ctx.level('1F'), -s.y); }
    } else if (at.startsWith('station:')) { const [, id, pos] = at.split(':'); lastAt = stationPos(+id, +pos); } else {
      const r = onRobot(code); if (r) lastAt = V().set(r.x, 1.5 + ctx.level('1F'), -r.y);
    }
    return lastAt;
  }

  // ---- 运行状态
  let steps: Step[] = [], cur = -1, name: StoryName | null = null, simT = 0, total = 0, callSeq = 0, building = false;
  let why = '';   // 12-11 排不出步骤时写在面板里的原因（见 start）
  let cleanup: Array<() => void> = [];
  const marker = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.5, 4), new THREE.MeshBasicMaterial({ color: HOT }));
  marker.rotation.x = Math.PI; marker.visible = false; marker.name = '流程演示'; ctx.scene.add(marker);
  const active = () => cur >= 0 && cur < steps.length;
  const hold = (sec: number) => { let t = sec; return (dt: number) => (t -= dt) <= 0; };
  function own(parent: THREE.Object3D, o: THREE.Object3D) { parent.add(o); cleanup.push(() => parent.remove(o)); return o; }

  // ============================================================ 产线叫料
  async function buildCall(): Promise<Step[]> {
    const up = await ctx.up(B, UP), live = ctx.live()!;
    const R = OH_ROUTES[K], idx = callSeq++ % R.stations.length, st = R.stations[idx];
    const lineEn = st.line.replace('试产线', 'Pilot line ').replace('线', 'Line ');
    const head = () => w2(st.at[0], st.at[1], 1.0);
    const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.13, 12, 8), new THREE.MeshBasicMaterial({ color: 0xe02020 })); lamp.name = '流程演示';
    lamp.position.set(st.at[0], 1.55, -st.at[1]); own(up, lamp);
    const blink = () => { lamp.visible = Math.floor(simT * 2) % 2 === 0; };
    const cart = trolley(1); cart.g.visible = false; own(ctx.f1, cart.g);
    const base = ctx.oh.carts[K].storyDone;
    let code = '', ws = ctx.WORKSTATIONS[Math.min(2, ctx.WORKSTATIONS.length - 1)], wsPos = 0, wait = hold(0), move: ((dt: number) => boolean) | null = null, upView = false;
    // 跟哪一箱：仓储仿真里出库任务要排队（先清工作站、入库口，工作站货架还得有空位），机器人一趟还要取两三箱，
    // 盯死某一箱可能等好几分钟（试过：领了任务的机器人 3 分钟没去取）。所以自己先下一单，同时把所有「要出库、还在物料区货架上」的箱子
    // 都当候选（物料区 = 南区货架，送的是备料站），哪一箱先被机器人取走就跟哪一箱；等的时候镜头看已经领了任务的那台机器人。
    let mine = '';
    const pool = new Set<string>();
    const taskTote = new Map<string, string>();            // 任务号 → 箱号：任务还在排队时记下（被领走以后仿真里只剩 任务号 → 机器人）
    const isMat = (slot: string) => {
      const i = live.slotIdx.get(slot); if (i == null) return false;
      const s = live.SL[i];
      return !ctx.UNMANNED || (s.y - ctx.WH.oy <= ctx.NY && s.x - ctx.WH.ox >= 8.7);     // 同 live.ts 的 blockOf：北区包材、西区成品、其余物料
    };
    const inSlot = (t: string) => (live.toteAt.get(t) ?? '').startsWith('slot:');
    const scan = () => {
      for (const t of (live.sim.queued as Map<string, { code: string; type: string; toteCode: string }>).values()) if (t.type === 'RETRIEVE') taskTote.set(t.code, t.toteCode);
      for (const [t, type] of live.toteTask) if (type === 'RETRIEVE' && !pool.has(t) && inSlot(t) && isMat((live.toteAt.get(t) ?? '').slice(5))) pool.add(t);
    };
    /** 候选里有没有哪一箱已经有机器人领了：返回 [箱号, 机器人]；没有就返回自己下的那一箱 */
    const watching = (): [string, { x: number; y: number; id: string } | null] => {
      const claimed = live.sim.claimed as Map<string, string>;
      for (const [task, tote] of taskTote) {
        const id = pool.has(tote) ? claimed.get(task) : undefined;
        if (!id) continue;
        const r = live.sim.snapshot().robots.find((x) => x.id === id);
        if (r) return [tote, r];
      }
      return [pool.has(mine) ? mine : [...pool][0] ?? '', null];
    };
    ctx.vl.hold(B, UP, true);                              // 这层先不送平常的箱子，等演示那一箱
    cleanup.push(() => { ctx.vl.hold(B, UP, false); ctx.vl.uncall(B); ctx.oh.carts[K].want = null; });
    const inlet = ctx.vl.inlet(B);
    return [
      { zh: `28栋 2F ${st.line} 线头缺料，按下叫料`, en: `Bldg 28 2F ${lineEn}: the line head runs low and calls for material`,
        enter() { wait = hold(5); void ctx.view(B, UP).then(() => ctx.fly(head())); },
        tick(dt) { blink(); return wait(dt); }, pos: head },
      { zh: '仓储系统下出库任务，机器人去货架取这一箱', en: 'The warehouse system issues a retrieval task; a robot goes to the rack for the tote',
        enter() {
          const before = new Set(live.toteTask.keys());
          live.order('mat', 'out', 1);                         // 自己下一单（优先级高）
          mine = [...live.toteTask.keys()].find((c) => !before.has(c)) ?? '';
          scan(); lastAt = null;
          void ctx.view(B, '1F').then(() => { const [t, r] = watching(); const p = r ? V().set(r.x, 1.5 + ctx.level('1F'), -r.y) : locate(t); if (p) ctx.fly(p); });
        },
        tick() {
          blink();
          scan();
          for (const t of pool) {
            if (inSlot(t)) { if (live.toteTask.get(t) !== 'RETRIEVE') pool.delete(t); continue; }   // 任务没了（取消、失败）
            if (live.toteTask.get(t) === 'RETRIEVE' && (onRobot(t) || atStation(t))) { code = t; lastAt = null; return true; }   // 这一箱被机器人取走了：就跟它
            pool.delete(t);
          }
          return pool.size === 0 && !mine;                     // 一箱候选都没有（货架上没有物料箱）：跳过
        },
        pos: () => { const [t, r] = watching(); return r ? V().set(r.x, 1.5 + ctx.level('1F'), -r.y) : locate(t); },
        note: () => { const [t, r] = watching(); return t ? `${t}${r ? ` · ${r.id}` : ''}` : ctx.tr('货架上没有可出的物料箱，跳过', 'no material tote in stock, skipped'); } },
      { zh: '机器人把箱子送到备料工作站', en: 'The robot brings the tote to a kitting workstation',
        tick() { blink(); return !code || atStation(code); }, pos: () => locate(code) },
      { zh: '工作站拣选备料，装进配送箱，放上推车', en: 'The operator picks the kit into a delivery tote and puts it on a trolley',
        enter() {
          const at = (code && ctx.live()?.toteAt.get(code)) || '';
          if (at.startsWith('station:')) { const [, id, pos] = at.split(':'); ws = ctx.WORKSTATIONS.find((x) => x.id === +id) ?? ws; wsPos = +pos; }
          const [X, Z] = loc1(cartAt(ws)); cart.g.position.set(X, 0, Z); cart.g.rotation.y = Math.PI / 2; cart.g.visible = true;
          wait = hold(6);
        },
        tick(dt) { blink(); return wait(dt); }, pos: () => stationPos(ws.id, wsPos) },
      { zh: '推到垂直输送机进箱口', en: 'The trolley goes to the vertical-conveyor inlet',
        enter() { const c = cartAt(ws); move = mover(cart.g, [c, [c[0], 41.6], [6.2, 41.6], [6.2, inlet[1] - 1.2], [inlet[0] + 0.6, inlet[1] - 1.2]], 1.2, loc1); },   // 11-18 工作站朝北：操作员背后上主通道往西，再往北到进箱口南边
        tick(dt) { blink(); return move!(dt); }, pos: () => wp(cart.g, 0.5) },
      { zh: '垂直输送机把箱子送上 2F', en: 'The vertical conveyor lifts the tote to 2F',
        enter() { ctx.vl.call(B, UP); },
        tick() {
          blink();
          const s = ctx.vl.story(B);
          if (s.stage && s.stage !== 'wait') cart.totes[0].visible = false;       // 箱子上了输送机
          if (!upView && (s.stage === 'up' || s.stage === 'out' || s.stage === 'ready')) { upView = true; cart.g.visible = false; void ctx.view(B, UP); }
          if (s.stage !== 'ready') return false;
          ctx.oh.request(K, idx);
          return true;
        },
        pos: () => ctx.vl.story(B).pos ?? w1(inlet[0], inlet[1], 0.9),
        note: () => (ctx.vl.story(B).stage === 'wait' ? ctx.tr('等输送机空出来', 'waiting for the conveyor') : '') },
      { zh: `天车抓箱，沿轨道送到 ${st.line} 线头`, en: `The overhead cart grips the tote and carries it along the rail to ${lineEn}`,
        tick() { blink(); return ctx.oh.carts[K].storyDone > base; },
        pos: () => (ctx.oh.carts[K].story ? ctx.oh.pos(K) : ctx.vl.story(B).pos) ?? head(),
        note: () => (ctx.oh.carts[K].story ? '' : ctx.tr('等天车回到出箱口', 'waiting for the cart to return to the outlet')) },
      { zh: '箱子放到线头接料位，产线接料', en: 'The tote is set down at the line head; the line takes the material',
        enter() { (lamp.material as THREE.MeshBasicMaterial).color.setHex(0x2fb45a); lamp.visible = true; wait = hold(5); },
        tick: (dt) => wait(dt), pos: head },
    ];
  }

  // ============================================================ 产线完成 → 老化房 → 传递窗 → 包装线
  async function buildAging(): Promise<Step[]> {
    const up = await ctx.up(B, UP);
    const cart = trolley(2); own(up, cart.g);
    { const [X, Z] = loc2(AGING.tail); cart.g.position.set(X, 0, Z); cart.g.rotation.y = -Math.PI / 2; }
    const home = cart.totes.map((t) => t.position.clone());
    let wait = hold(0), move: ((dt: number) => boolean) | null = null, k = 0, left = 0;
    const AGE = 30;
    /** 箱子从车上挪到世界外的某点：先把它改挂到楼层组下，再从 from 滑到 to（局部坐标） */
    const slide = (t: THREE.Mesh, from: THREE.Vector3, to: THREE.Vector3, a: number) => { t.position.lerpVectors(from, to, Math.min(1, Math.max(0, a))); };
    const lineAt = (i: number) => V().set(AGING.onLine[i][0], AGING.lineH, -AGING.onLine[i][1]);
    let from: THREE.Vector3[] = [];
    const detach = () => { from = cart.totes.map((t) => { const p = up.worldToLocal(t.getWorldPosition(V())); up.add(t); t.position.copy(p); t.rotation.set(0, 0, 0); return p; }); cleanup.push(() => cart.totes.forEach((t) => up.remove(t))); };
    const attach = () => { cart.totes.forEach((t, i) => { cart.g.add(t); t.position.copy(home[i]); t.rotation.set(0, 0, 0); t.material = mHot; }); };
    return [
      { zh: '28栋 2F 线5 这一批做完，在线尾装箱放上推车', en: 'Bldg 28 2F Line 5 finishes a batch; it is boxed at the line tail and put on a trolley',
        enter() { wait = hold(4); void ctx.view(B, UP).then(() => ctx.fly(wp(cart.g, 0.5))); }, tick: (dt) => wait(dt), pos: () => wp(cart.g, 0.5) },
      { zh: '推到东南角老化房（从西墙的门进）', en: 'The trolley goes to the burn-in room in the SE corner (through the west-wall door)',
        enter() { move = mover(cart.g, AGING.toRoom, 1.1, loc2); }, tick: (dt) => move!(dt), pos: () => wp(cart.g, 0.5) },
      // 11-17：装修图上老化房里没画老化架，推车停在房里接电老化
      { zh: `推车停在老化房里，接电老化（演示 ${AGE} 秒，实际按工艺时间）`, en: `The trolley parks in the burn-in room and is powered up (${AGE} s in the demo; the real time follows the process)`,
        enter() { k = 1.3; left = AGE; cart.totes.forEach((t) => { t.material = mGlow; }); },
        tick(dt) { left -= dt; return left <= 0; },
        pos: () => wp(cart.totes[0]), note: () => ctx.tr(`老化中，还剩 ${Math.max(0, Math.ceil(left))} 秒`, `burning in, ${Math.max(0, Math.ceil(left))} s left`) },
      { zh: '老化完成，从老化房北墙的门推进包装车间', en: "Burn-in done; out through the burn-in room's north door into the packaging room",
        enter() { attach(); move = mover(cart.g, AGING.toPack, 1.1, loc2); }, tick: (dt) => move!(dt), pos: () => wp(cart.g, 0.5) },
      { zh: '放上包装台 1 南头', en: 'Onto the south end of packing bench 1',
        enter() { detach(); k = 0; },
        tick(dt) { k += dt / 3; cart.totes.forEach((t, i) => slide(t, from[i], lineAt(i), k - i * 0.3)); return k >= 1.4; }, pos: () => wp(cart.totes[0]) },
      { zh: '到包装台，等包装', en: 'At the packing bench, waiting to be packed',
        enter() { wait = hold(4); }, tick: (dt) => wait(dt), pos: () => wp(cart.totes[0]) },
    ];
  }

  // ============================================================ 包装完成 → 货梯 → 1F 货梯门前 → 叉车机器人 → 成品仓托盘货架（11-18 重写）
  async function buildFg(): Promise<Step[]> {
    const up = await ctx.up(B, UP), live = ctx.live()!, sim = live.sim as any;
    const p2 = palletJack(); own(up, p2.g);
    { const [X, Z] = loc2(FG.pallet); p2.g.position.set(X, 0, Z); p2.g.rotation.y = Math.PI / 2; }
    const p1 = palletJack(); p1.g.visible = false; own(ctx.f1, p1.g);
    let wait = hold(0), move: ((dt: number) => boolean) | null = null, k = 0, q0 = 0, in0 = 0, done0 = 0, slot = '';
    const liftDoor = () => w1(11.6, 46.4, 1.0);
    const agv = () => (sim.agvs ?? [])[0] as { x: number; y: number; pallet: number; label: string } | undefined;
    const agvPos = () => { const a = agv(); return a ? w1(a.x - ctx.org(B)[0], a.y - ctx.org(B)[1], 1.2) : liftDoor(); };
    return [
      { zh: '28栋 2F 包装台 1 包装完成：封箱后码到托盘上、缠膜', en: 'Bldg 28 2F packing bench 1: cartons are sealed, stacked on a pallet and stretch-wrapped',
        enter() { k = 0; void ctx.view(B, UP).then(() => ctx.fly(wp(p2.g, 0.5))); },
        tick(dt) { k += dt; p2.set(Math.min(8, Math.floor(k / 0.8))); return k > 8; }, pos: () => wp(p2.g, 0.5) },
      { zh: '地牛拉托盘，经包装车间西墙北头的门、电梯厅进货梯', en: "A pallet truck takes it through the packaging room's north-west door and the lift lobby into the freight lift",
        enter() { move = mover(p2.g, FG.toLift, 1.1, loc2); }, tick: (dt) => move!(dt), pos: () => wp(p2.g, 0.5) },
      { zh: '货梯下到 1F', en: 'The freight lift goes down to 1F',
        enter() { p2.g.visible = false; wait = hold(7); void ctx.view(B, '1F'); }, tick: (dt) => wait(dt), pos: liftDoor },
      { zh: '出货梯，地牛把托盘放在货梯门前（叉车通道北头）', en: 'Out of the lift, the pallet truck leaves the pallet in front of the lift door (north end of the forklift aisle)',
        enter() { p1.set(8); p1.g.visible = true; move = mover(p1.g, FG.fromLift, 1.1, loc1); },
        tick(dt) {
          if (!move!(dt)) return false;
          p1.g.visible = false; q0 = sim.liftQ ?? 0; in0 = sim.shipStat?.fgIn ?? 0; done0 = (sim.liftDone ?? []).length;
          if (!sim.liftArrive?.()) { slot = ''; }
          return true;
        },
        pos: () => wp(p1.g, 0.5) },
      { zh: '叉车机器人从成品仓东墙 AGV 门出来，经北主通道西头、叉车通道开到货梯门前，把托盘叉起来', en: 'The forklift robot leaves the FG room by the east-wall AGV door, crosses the west end of the north main aisle, drives up the forklift aisle to the lift door and picks up the pallet',
        tick() { return (sim.liftQ ?? 0) <= q0; },
        pos: agvPos, note: () => agv()?.label ?? '' },
      { zh: '叉车原路回去，经 AGV 门进成品仓，上托盘货架（实际先放成品待放行区，品质放行后再上架；演示里直接上架）', en: 'It drives back the same way into the FG room through the AGV door and puts the pallet in the pallet racking (in practice it waits in the release-hold area until QA releases it; the demo puts it straight away)',
        tick() {
          const d = sim.liftDone ?? [];
          if (d.length > done0 && (sim.shipStat?.fgIn ?? 0) > in0) { slot = d[d.length - 1]; return true; }
          return false;
        },
        pos: agvPos, note: () => agv()?.label ?? '' },
      { zh: '成品入库完成', en: 'Finished goods put away',
        enter() { wait = hold(5); }, tick: (dt) => wait(dt), pos: agvPos, note: () => (slot ? ctx.tr(`托位 ${slot}`, `pallet position ${slot}`) : '') },
    ];
  }

  // ============================================================ 26栋3F 包装完成 → 货梯 → 1F 西北卷帘门 → 室外 → 28栋 西南门 → 成品仓待放行区 → 放行 → 叉车上架（11-19）
  async function buildFg26(): Promise<Step[]> {
    const up = await ctx.up('26', '3F'), live = ctx.live()!, sim = live.sim as any;
    const o26 = ctx.org('26'), o28 = ctx.org('28');
    const g26 = (p: P): P => [p[0] + o26[0], p[1] + o26[1]], g28 = (p: P): P => [p[0] + o28[0], p[1] + o28[1]];   // 楼内局部 → 世界
    const lw = (p: P): [number, number] => [p[0], -p[1]];                                                       // 世界 → 1F 场景组
    const p3 = palletJack(); own(up, p3.g);
    { const [X, Z] = loc2(FG26.pallet); p3.g.position.set(X, 0, Z); p3.g.rotation.y = Math.PI / 2; }
    const p1 = palletJack(); p1.g.visible = false; p1.set(8); p1.film(true); own(ctx.f1, p1.g);
    let wait = hold(0), move: ((dt: number) => boolean) | null = null, k = 0, wrapped = false;
    let hd: { code: string; x: number; ly: number; ax: number } | null = null, in0 = 0, done0 = 0, slot = '', waitT = 0;
    const R0 = (ctx.PASS?.route ?? []) as P[];                                                                  // 地牛过连廊的路线（厂区坐标）
    const liftDoor = () => { const [x, y] = g26([11.02, 46.4]); return V().set(x, ctx.level('1F', '26') + 1.0, -y); };
    const agv = () => (sim.agvs ?? [])[0] as { x: number; y: number; pallet: number; label: string } | undefined;
    const agvPos = () => { const a = agv(); return a ? V().set(a.x, ctx.level('1F') + 1.2, -a.y) : wp(p1.g, 0.5); };
    const holdPos = () => (hd ? w1(hd.x, hd.ly, 0.8) : wp(p1.g, 0.5));
    return [
      { zh: '26栋 3F 包装车间：两条包装台下来的成品封箱、过 FQC 抽检后，在码垛位码托', en: 'Bldg 26 3F packaging workshop: cartons from the two packing benches are sealed, pass the FQC sample check and are stacked on a pallet at the palletizing spot',
        enter() { k = 0; void ctx.view('26', '3F').then(() => ctx.fly(wp(p3.g, 0.5))); },
        tick(dt) { k += dt; p3.set(Math.min(8, Math.floor(k / 0.8))); return k > 8; }, pos: () => wp(p3.g, 0.5) },
      { zh: '推到缠膜机缠膜（托盘稳，过连廊、进成品仓不散）', en: 'Pushed to the stretch wrapper and wrapped (keeps the pallet stable through the link and into the FG room)',
        enter() { wrapped = false; move = mover(p3.g, FG26.toWrap, 0.8, loc2); },
        tick(dt) {
          if (!wrapped) { if (!move!(dt)) return false; wrapped = true; p3.film(true); wait = hold(5); }
          return wait(dt);
        },
        pos: () => wp(p3.g, 0.5) },
      { zh: '地牛拉托盘，经包装车间西墙北头的门、电梯厅进货梯', en: "A pallet truck takes it through the packaging workshop's north-west door and the lift lobby into the freight lift",
        enter() { move = mover(p3.g, FG26.toLift, 1.1, loc2); }, tick: (dt) => move!(dt), pos: () => wp(p3.g, 0.5) },
      { zh: '货梯下到 1F', en: 'The freight lift goes down to 1F',
        enter() { p3.g.visible = false; wait = hold(9); void ctx.view('26', '1F'); }, tick: (dt) => wait(dt), pos: liftDoor },
      { zh: '出货梯，在货梯门里按申请按钮过连廊：系统让 26栋 北头的 AMR、要进 / 出充电位的仓储机器人先停住、让开', en: 'Out of the lift, the operator presses the request button for the link: the system holds the AMRs at the north end of Bldg 26 and any storage robot about to enter or leave a charging bay until the way is clear',
        enter() {
          p1.g.visible = true; hd = null; move = null; waitT = 0;
          const [X, Z] = lw(R0[0]); p1.g.position.set(X, 0, Z); p1.g.rotation.y = -Math.PI / 2;
        },
        tick(dt) {
          waitT += dt;
          if (!hd) { const h = sim.holdFree?.(); if (!h) return false; hd = h; h.res = true; sim.passStart?.(); }   // 先占待放行区的位（两个都满就等），再申请
          return !!sim.passTry?.();
        },
        pos: () => wp(p1.g, 0.5), note: () => ctx.tr(`等了 ${Math.round(waitT)} 秒`, `waited ${Math.round(waitT)} s`) },
      { zh: '放行：出梯往东一拐，沿连廊西边的地牛道一直往北（连廊里是输送线，AMR 不进连廊），进 28栋 原 AMR 间', en: 'Cleared: a short turn east out of the lift, then straight north along the pallet-truck lane on the west side of the link (the link carries the conveyor; AMRs do not use it) into the former AMR room of Bldg 28',
        enter() { void ctx.view('both', '1F'); move = mover(p1.g, R0.slice(0, FG26.link + 1), 1.1, lw); }, tick: (dt) => move!(dt), pos: () => wp(p1.g, 0.5) },
      { zh: '从北墙检修门（约 1.25 m）出去，沿地牛道往西到出货装卸区（不上仓储机器人的车道，只在充电位进出口那一段横过）', en: 'Out through the service door in the north wall (about 1.25 m) and west along the pallet-truck lane to the shipping & loading area (it keeps off the storage-robot lanes and only crosses the way into the charging bays)',
        enter() { void ctx.view('28', '1F'); move = mover(p1.g, R0.slice(FG26.link), 1.0, lw); }, tick: (dt) => move!(dt), pos: () => wp(p1.g, 0.5) },
      { zh: '经成品仓南墙快速门推进去，放在成品待放行区；地牛出来以后机器人恢复', en: "Through the FG room's south fast door into the FG release-hold area, where the pallet is left; once the pallet truck is out the robots resume",
        enter() {
          const h = hd!, e = R0[R0.length - 1], [sx, sy] = [e[0] - o28[0], e[1] - o28[1]];   // 出货装卸区那一点（28栋局部）
          move = mover(p1.g, ([[sx, sy], [h.ax, sy], [h.ax, h.ly], [h.x, h.ly]] as P[]).map(g28), 0.9, lw);   // 西边那个从西巷道口、东边那个从东巷道口的南门进
        },
        tick(dt) {
          if (!move!(dt)) return false;
          p1.g.visible = false; (hd as any).res = false; in0 = sim.shipStat?.fgIn ?? 0; done0 = (sim.holdDone ?? []).length;
          sim.holdArrive(hd!.code); sim.passEnd?.();
          return true;
        },
        pos: () => wp(p1.g, 0.5), note: () => (hd ? ctx.tr(`待放行区 ${hd.code.replace('HOLD-', '')} 号位`, `hold spot ${hd.code.replace('HOLD-', '')}`) : '') },
      { zh: '品质放行：系统把这托的状态从「待放行」改成「合格」（RFID 带状态；演示里等几秒）', en: 'QA release: the system switches this pallet from "awaiting release" to "released" (status travels with the RFID tag; the demo just waits a few seconds)',
        enter() { wait = hold(5); },
        tick(dt) { if (!wait(dt)) return false; sim.holdRelease(hd!.code); return true; }, pos: holdPos },
      { zh: '叉车机器人开到巷道里叉起这托，上托盘货架', en: 'The forklift robot comes down the aisle, picks the pallet up and puts it in the pallet racking',
        tick() {
          const d = sim.holdDone ?? [];
          if (d.length > done0 && (sim.shipStat?.fgIn ?? 0) > in0) { slot = d[d.length - 1]; return true; }
          return false;
        },
        pos: agvPos, note: () => agv()?.label ?? '' },
      { zh: '成品入库完成', en: 'Finished goods put away',
        enter() { wait = hold(5); }, tick: (dt) => wait(dt), pos: agvPos, note: () => (slot ? ctx.tr(`托位 ${slot}`, `pallet position ${slot}`) : '') },
    ];
  }

  // ============================================================ 12-02 换模（26栋1F 两排行车）
  // 模具车从模仓出来（东侧通道 → 北头横通道 → 参观通道 / 物流通道），停在机台旁；行车开到机台上方 → 停机开模、机械手退开 →
  // 吊钩挂旧模具 → 从上面两根拉杆中间吊起 → 往操作侧挪出机台（让开机械手横梁）→ 开到通道上方放上模具车 → 吊新模具 → 原路吊进机台 →
  // 合模开机 → 行车回停放位，模具车把旧模具拉回模仓。东排 A04 住友 180T（行车 1，车停参观通道）、中排 B03 日精 180T（行车 2，车停物流通道）。
  // 模具尺寸、吊钩高度、速度都是示意（layout.ts CRANE26）。AMR 仿真不知道换模占了通道，会从模具车上穿过去
  // 12-02 夜「东排掉头，去掉参观通道」：东排锁模端朝东，模具车不再停参观通道。用户发来别家车间实拍（行车一跨盖住机台和锁模端外侧过道）「照照片改」→ 东排换模（moldE）按 180T 重做：
  // 模具车过货淋门（12-02 夜挪到车间北头）→ 东车道北头 → 沿东车道往南（和 AMR 同向）→ 拐到 A05 锁模端后面、18 号柱列以西停下（车身东西向，两个模具位都在行车 1 吊钩范围里）；
  // 行车把旧模具从拉杆中间吊出来 → 往操作侧挪一点 → 从锁模端上方开到车上方放下 → 吊新模具原路回去。250T / 350T / 450T 锁模端后面放不下车（到吊钩极限以外），buildMold 返回空。
  // 中排（moldM）：货淋门挪到东侧通道里（供料区南头外面），模具车过货淋门 → 东南角那一块 → 南头横通道往西 → 跟 AMR 环线一样在 lx 8.0 往北拐 2.1 m（让开人员风淋室）→ 物流通道
  function buildMold(n: 'moldE' | 'moldM'): Step[] {
    // 12-02 晚：加行车 3（模仓 / 保养维修那一间里）——开头行车 3 从模具架吊新模具放上门口的模具车，最后把拉回来的旧模具吊到保养台；
    // 洁净隔墙（lx 20.3）砌了以后模具车不再走北头：模仓门（12-02 挪到 ly 37.8–39.8）出来沿东侧通道往南，从东边隔墙南头货淋门（ly 4.44–5.74）进洁净区，
    // 沿南头横通道往西，再沿参观通道 / 物流通道往北到机台旁
    const K = ctx.crane26, C = ctx.cranes?.[n === 'moldE' ? 0 : 1], C3 = ctx.cranes?.find((q) => q.c.row === '模仓'), E = n === 'moldE', id = E ? 'A04' : 'B01';   // 12-07 东排最北那台去掉、编号顺延：同一台住友 180T（现有，ly 23.9）现在是 A04。此前 A05   // 12-03 晚 用户「这台机无法被行车覆盖换模」「这里能挤一挤吗？」：东排重排后 A07 是 280T，换模演示改用 A05（180T）   // 12-03 晚 单元改南侧、8775 东排重排后 A06 是 350T（吊钩够不着），换模演示改用 A07（180T）。此前 A06   // 12-02 夜 按 16 台重排后编号变了：A06 = 东排 180T（锁模端后面那一段没有 18 号柱列的柱子挡路），B01 = 中排日精 180T（原 B03）
    const m = C?.c.molds?.find((q) => q.id === id), D = ctx.cells?.find((q) => q.g.id === id) as (CellDyn & { hold?: boolean }) | undefined;
    const zone = (nm: string) => ctx.zones26?.find((z) => z.name === nm)?.rect;
    const ais = zone(E ? '东车道（AMR）' : '人行通道') ?? zone('物流通道'), east = zone('东侧通道');
    const store = ctx.rooms26?.find((r) => r.name === '模仓'), shop = ctx.rooms26?.find((r) => r.name === '模具保养维修');
    if (!K || !C || !C3 || !m || !D || !ais || !east || !store?.racks?.length || !shop?.benches?.length) return [];
    const RIG = 0.2, DECK = 0.72, HMAX = K.z.hook, VB = 0.5, VT = 0.35, VH = 0.15, VC = 0.9;   // 吊具高；车台面高；大车、小车、起升、模具车速度 m/s（示意）
    const [ox, oy] = ctx.org('26');
    // 中排：模具车停在物流通道中线（吊钩够得到）。东排：车停在锁模端后面，车身东西向（长 1.7 m，离锁模端 0.15 m），两个模具位（车中心 ± 0.42）都要在吊钩东极限以内
    const clampX = D.g.wx + D.g.d * D.g.L, cx0 = clampX + 0.15 + 0.85, cx1 = C.c.hookX[1] - 0.05 - 0.42;
    if (E && cx0 > cx1 + 1e-6) {   // 12-11 排不下时说明差多少（此前只 return []，start 里接着读 steps[0] 抛 TypeError，按钮点了没反应）
      why = ctx.tr(`东排换模演示排不出来：${id} ${m.ton} 锁模端后面停模具车（车长 1.7 m，离锁模端 0.15 m），靠东那个模具位超出${C.c.name}吊钩东极限 ${(cx0 - cx1).toFixed(2)} m（按模型尺寸）。中排换模可以演示`,
        `The east-row mould change cannot be laid out: with the mould cart (1.7 m long, 0.15 m off the clamp end) behind ${id} ${m.ton}, its east mould position is ${(cx0 - cx1).toFixed(2)} m beyond the hook limit of ${C.c.name_en ?? 'Crane 1'} (by the model dimensions). The middle-row demo works`);
      return [];
    }
    const ax = E ? (cx0 + cx1) / 2 : Math.max((ais[0] + ais[2]) / 2, C.c.hookX[0] + 0.05);
    const ys = m.y + m.op * (0.35 + m.w / 2);                            // 往操作侧挪出机台的那条线（模具让开机械手横梁）
    const ex = (east[0] + east[2]) / 2, DY = 31.8 + oy, X0 = 23.9 + ox;   // 12-04 行车 3 改回行车，西轨坐独立钢柱、模具架背后那一跨（ly 32.95–36.75）有交叉支撑：模具车改从西排模具架中间那个 2 m 口（ly 30.8–32.8）进出，中线 31.8（此前 35.6 会从西排架子和支撑中间穿过去）   // 12-02 夜 模仓按柱子分（ly 32.04–39.04），模具车进出的口在 ly 34.39–36.79，中线 35.6。此前 36.6   // 12-02 夜 货淋门做大、模仓门再南移 0.7 m（37.3 → 36.6）；   // 12-02 夜 模仓门南移 1.5 m（38.8 → 37.3）；   // 东侧通道中线；模仓门口；南头横通道（过货淋门）；车在模仓里停的位置
    const lp = ctx.loop26 ?? [];
    // 12-02 夜 货淋门挪到车间北头（东侧通道北头，贴会议室南墙、东西向）：模具车出模仓门往北到过道（货淋室南边那半，中线 ly 43.38）→ 往东绕到货淋室东头（lx 24.6）→
    // 掉头朝西穿过货淋室（中线 ly 45.14）→ 进洁净区就是东车道北头。东排：顺着 AMR 的方向沿东车道往南，拐到锁模端后面；中排：沿北头横通道往西、再沿物流通道往南（这两段逆着 AMR）
    const XE = lp.length >= 2 ? lp[1][0] : (ais[0] + ais[2]) / 2, CY = 42.71 + oy, XT = 25.2 + ox, BY = 44.82 + oy;   // 东车道中线；过道中线；货淋室东门外；货淋室中线
    // 12-02 夜 东边洁净隔墙拆掉、模仓也在洁净区里：模具车出模仓门直接往西穿过东侧通道到东车道，不再绕去过货淋门。东排顺着 AMR 往南；中排沿东车道往北、北头横通道往西、物流通道往南。
    // 此前 inn = [[X0, DY], [ex, DY], [ex, CY], [XT, CY], [XT, BY], [XE, BY]]（往北到过道、绕到货淋室东头、穿过货淋室），中排 out 接 [ax, BY]
    void CY; void XT;
    // 12-02 夜 洁净区缩回机台区（东侧隔墙、北头横隔墙，货淋门在横隔墙上、连廊输送线东边 lx 17.7–19.9）：模具车出模仓门 → 东侧通道往北到北头物流区（中线 ly 44.95）→
    // 往西到货淋门外 → 往南穿过货淋门进洁净区 → 北横通道（lp[1] 那条线）→ 东排：往东到东车道再往南；中排：往西到物流通道再往南。此前（同晚）出模仓门直接穿东侧通道到东车道
    // 12-02 夜 模具改走东北角货淋门 2（东侧隔墙北端，外门朝东）：出模仓门 → 东侧通道往北到 ly 40.1 → 往东绕到货淋室东头（lx 24.0）→ 往北到货淋室中线 ly 42.3 →
    // 往西穿过货淋室 → 出来在东车道北头（lx 19.6）→ 东排：沿东车道往南；中排：往南到北横通道、往西到物流通道再往南。此前走北头横隔墙上的货淋门（NB 44.95、XB 18.8）
    const NA = lp.length >= 2 ? lp[1][1] : BY;
    // 12-03「货淋门移动到另外一边」：货淋室只剩西北角一个，模仓在东边、中间隔着洁净区和会议室，楼里没有不进洁净区的路 → 模具车走楼外（路线是我排的，待定）：
    // 出模仓 → 东侧通道往北 → 过道 → 东北出口（东墙 ly 47.33–48.83）出楼 → 绕到两栋之间的院子往西 → 从连廊东边钻过架高的输送线（底下净高 2.0 m）进连廊 →
    // 26栋 北墙门洞 → 北端通道 → 货梯前通道往西 → 货淋室东门 → 南门出到物流通道。东排再沿北横通道往东、东车道往南；中排沿物流通道往南。
    // 此前（东北角货淋室）：S2 40.1、XT2 24.0、BY2 42.3、XI2 19.6，inn = [[X0, DY], [ex, DY], [ex, S2], [XT2, S2], [XT2, BY2], [XI2, BY2]]
    // 12-03「拉成一个包括提升机的墙」：北隔墙拉直以后东侧通道北头和货梯前通道连通，模具车不用出楼——出模仓 → 东侧通道往北 → 北头通道往西（从架高的输送线底下过）→ 货淋室东门
    const YB3 = 44.3 + oy, XJ = 5.0 + ox, YC = 43.2 + oy, XS = 1.4 + ox;
    const inn: P[] = [[X0, DY], [ex, DY], [ex, YB3], [XJ, YB3], [XJ, YC], [XS, YC]];
    const out: P[] = E ? [...inn, [XS, NA], [XE, NA], [XE, m.y], [ax, m.y]] : [...inn, [XS, ys + 0.42], [ax, ys + 0.42]];
    const VC2 = 1.2;   // 演示里模具车的速度（示意）
    const rack = store.racks.filter((q) => q[0] > 24 + ox).reduce((a, b) => (Math.abs((b[1] + b[3]) / 2 - DY) < Math.abs((a[1] + a[3]) / 2 - DY) ? b : a));
    const [rkx, rky, RT] = [(rack[0] + rack[2]) / 2, (rack[1] + rack[3]) / 2, 2.0];   // 门口对面贴东墙那格模具架，模具放在架顶（立柱 2.0 m）
    const bench = shop.benches.filter((b) => (b[4] ?? 0.85) < 1.2).reduce((a, b) => ((b[2] - b[0]) * (b[3] - b[1]) > (a[2] - a[0]) * (a[3] - a[1]) ? b : a));
    const [bx, by, BT] = [(bench[0] + bench[2]) / 2, (bench[1] + bench[3]) / 2, bench[4] ?? 0.75];   // 保养台
    const hIn = m.z + m.h / 2 + RIG, hCart = DECK + m.h + RIG;           // 吊钩顶高：挂机台里的模具、挂车上的模具
    const loc = (p: P): [number, number] => [p[0], -p[1]];
    const mStl = (c: number) => M(c, { metalness: 0.45, roughness: 0.4 });
    function mold(c: number) {                                          // 模具：沿机台轴向厚 t、宽 w、高 h，中间一道分型线，顶上吊环；挂上吊钩时显示吊链
      const g = new THREE.Group(); g.name = '流程演示';
      g.add(box(m!.t, m!.h, m!.w, mStl(c)), box(0.012, m!.h + 0.01, m!.w + 0.01, mDark), box(0.06, 0.06, 0.06, mHot, 0, m!.h / 2 + 0.03, 0));
      const sling = new THREE.Group(); sling.visible = false; g.add(sling);
      for (const s of [-1, 1]) sling.add(box(0.012, RIG - 0.1, 0.012, mDark, 0, m!.h / 2 + 0.03 + (RIG - 0.1) / 2, s * 0.02));
      return { g, sling };
    }
    const old = mold(0x8b7d6b), neu = mold(0x3f74b5);
    own(ctx.f1, old.g); old.g.position.set(m.x, m.z, -m.y);
    own(ctx.f1, neu.g); neu.g.position.set(rkx, RT + m.h / 2, -rky);
    const cart = new THREE.Group(); cart.name = '流程演示';             // 模具车：车身沿 x 1.7 m（朝前进方向）、宽 0.8 m，台面 0.72 m，后头推把
    cart.add(box(1.7, 0.06, 0.8, mGrey, 0, DECK - 0.03, 0), box(1.7, 0.08, 0.04, mDark, 0, DECK + 0.02, 0.38), box(1.7, 0.08, 0.04, mDark, 0, DECK + 0.02, -0.38));
    for (const [x, z] of [[-0.75, -0.33], [0.75, -0.33], [-0.75, 0.33], [0.75, 0.33]]) cart.add(box(0.05, DECK - 0.15, 0.05, mDark, x, (DECK - 0.15) / 2 + 0.12, z), box(0.14, 0.14, 0.06, mDark, x, 0.07, z));
    cart.add(box(0.04, 0.4, 0.7, mDark, -0.87, DECK + 0.2, 0), box(0.04, 0.04, 0.7, mHot, -0.89, DECK + 0.42, 0));
    own(ctx.f1, cart); cart.position.set(X0, 0, -DY); cart.rotation.y = Math.PI;   // 先停在模仓里门口，车头朝西（朝门）
    const go = (a: number, b: number, v: number, dt: number) => (Math.abs(b - a) <= v * dt ? b : a + Math.sign(b - a) * v * dt);
    type Mold = { g: THREE.Group; sling: THREE.Group };
    const ops = (Q: CraneDyn) => ({
      to: (y: number | null, x: number | null, h: number | null) => (dt: number) => {
        const ny = y == null ? Q.y : go(Q.y, y, VB, dt), nx = x == null ? Q.x : go(Q.x, x, VT, dt), nh = h == null ? Q.h : go(Q.h, h, VH, dt);
        Q.set(ny, nx, nh);
        return (y == null || ny === y) && (x == null || nx === x) && (h == null || nh === h);
      },
      on: (o: Mold) => now(() => { Q.hook.attach(o.g); o.g.position.set(0, -(RIG + m.h / 2), 0); o.g.rotation.set(0, 0, 0); o.sling.visible = true; }),
    });
    const seq = (...fs: Array<(dt: number) => boolean>) => { let i = 0; return (dt: number) => { while (i < fs.length && fs[i](dt)) { i++; dt = 0; } return i >= fs.length; }; };
    const now = (f: () => void) => () => { f(); return true; };
    const off = (o: Mold, x: number, y: number, z: number) => now(() => { ctx.f1.attach(o.g); o.g.position.set(x, z, -y); o.g.rotation.set(0, 0, 0); o.sling.visible = false; });
    const offCart = (o: Mold, x: number, y: number) => now(() => { ctx.f1.attach(o.g); o.g.position.set(x, DECK + m.h / 2, -y); o.g.rotation.set(0, 0, 0); o.sling.visible = false; cart.attach(o.g); });
    const at = (o: Mold) => { const p = ctx.f1.worldToLocal(o.g.getWorldPosition(V())); return [p.x, -p.z] as P; };   // 模具现在的世界平面坐标
    const A1 = ops(C), A3 = ops(C3), to = A1.to, to3 = A3.to;
    let k = 0;                                                           // 开模程度 0–1：动模板往锁模端退 0.6 m，机械手退到输送线上方
    const press = (dir: 1 | -1, sec: number) => (dt: number) => {
      k = Math.max(0, Math.min(1, k + dir * dt / sec));
      D.platen.position.x = D.platX + D.g.d * 0.6 * k; D.vert.position.y = 0; D.arm.position.z = -(D.g.yc + (D.g.ly - D.g.yc) * k);
      return dir > 0 ? k >= 1 : k <= 0;
    };
    cleanup.push(() => { D.hold = false; C.set(C.c.park.y, C.c.park.x, HMAX); C3.set(C3.c.park.y, C3.c.park.x, HMAX); });
    const hookPos = (Q: CraneDyn) => () => { const v = Q.hook.getWorldPosition(V()); v.y -= 0.4; return v; };
    const cartPos = () => wp(cart, 1.0);
    const aisleZh = E ? '模具车' : '人行通道', aisleEn = E ? 'cart' : 'walkway';   // 12-03 晚 用户截图「物流通道」→「人行通道」
    const lbl = `${id} ${m.ton}`, crEn = C.c.name_en ?? 'Crane', c3En = C3.c.name_en ?? 'Crane 3';
    let carGo: (dt: number) => boolean = () => true, craneGo: (dt: number) => boolean = () => true, tk: (dt: number) => boolean = () => true;
    let slotNew: P = [0, 0];
    return [
      { zh: `${C3.c.name}开到门口对面的模具架上方，吊起新模具`, en: `${c3En} picks the new mould off the rack opposite the door`,
        tick: seq(to3(rky, rkx, HMAX), to3(null, null, RT + m.h + RIG), A3.on(neu), to3(null, null, HMAX)), pos: hookPos(C3) },
      { zh: '放到模仓门口的模具车上', en: 'Sets it on the mould cart at the store door',
        tick: seq(to3(DY, X0 - 0.42, null), to3(null, null, hCart), offCart(neu, X0 - 0.42, DY), to3(null, null, HMAX)), pos: hookPos(C3) },
      { zh: `模具车出模仓，沿东侧通道往北，拐进北头通道往西（从架高的连廊输送线底下过），到西北角货淋室，过货淋进洁净区，${E ? `沿北横通道往东、东车道往南，拐到 ${lbl} 锁模端后面（18 号柱列以西）` : `沿人行通道往南，送到 ${lbl} 旁边`}；${C.c.name}开到机台上方`,
        en: `Cart leaves the mould store, goes north up the east aisle, turns west along the north passage (under the elevated link conveyor) to the NW cargo air shower and through it into the clean zone, ${E ? `east along the north cross aisle, south down the east lane and in behind the clamp end of ${lbl} (west of column line 18)` : `south down the walkway to ${lbl}`}; ${crEn} moves over the machine`,
        enter() { carGo = mover(cart, out, VC2, loc); craneGo = to(m.y, m.x, HMAX); }, tick: (dt) => { const a = carGo(dt), b = craneGo(dt); return a && b; }, pos: cartPos },
      { zh: `${lbl} 停机、开模，机械手退到输送线那边`, en: `${lbl} stops and opens; the take-out robot moves aside`,
        enter() { D.hold = true; }, tick: press(1, 2.5), pos: hookPos(C) },
      { zh: '吊钩落下，挂上旧模具的吊环', en: 'Hook down onto the old mould lifting eye', tick: seq(to(null, null, hIn), A1.on(old)), pos: hookPos(C) },
      { zh: '旧模具从上面两根拉杆中间吊出来', en: 'Old mould lifted out between the upper tie bars', tick: to(null, null, HMAX), pos: hookPos(C),
        note: () => ctx.tr(`吊钩最高约 ${HMAX.toFixed(2)} m`, `hook up to about ${HMAX.toFixed(2)} m`) },
      { zh: E ? '往操作侧挪一点（让开机械手横梁），从锁模端上方开到模具车上方' : `往操作侧挪出机台，开到${aisleZh}上方`, en: E ? 'Shift to the operator side (clear of the robot beam), then out over the clamp end to above the cart' : `Move out on the operator side, then over the ${aisleEn}`, tick: seq(to(ys, null, null), to(null, ax, null)), pos: hookPos(C) },
      { zh: '旧模具放到模具车空着的那半边', en: 'Old mould set down on the free half of the cart',
        enter() {                                                        // 车到了以后才知道新模具在车的哪半边：旧模具放另一半
          slotNew = at(neu); const oxS = 2 * cart.position.x - slotNew[0], oyS = 2 * -cart.position.z - slotNew[1];   // 12-02 夜 车可以是东西向停的（东排）：两个模具位按车中心对称
          tk = seq(to(oyS, null, null), to(null, oxS, null), to(null, null, hCart), offCart(old, oxS, oyS), to(null, null, HMAX));
        }, tick: (dt) => tk(dt), pos: hookPos(C) },
      { zh: '吊起新模具', en: 'Pick up the new mould', enter() { tk = seq(to(slotNew[1], null, null), to(null, slotNew[0], null), to(null, null, hCart), A1.on(neu), to(null, null, HMAX)); },
        tick: (dt) => tk(dt), pos: hookPos(C) },
      { zh: `吊进 ${lbl}，落到定模板上`, en: `Into ${lbl}, down onto the fixed platen`,
        tick: seq(to(ys, null, null), to(null, m.x, null), to(m.y, null, null), to(null, null, hIn), off(neu, m.x, m.y, m.z), to(null, null, HMAX)), pos: hookPos(C) },
      { zh: '装夹、合模，机械手回位，开机', en: 'Clamp, close, robot back, restart', tick: seq(press(-1, 2.5), now(() => { D.hold = false; })), pos: hookPos(C) },
      { zh: `${C.c.name}回停放位，模具车把旧模具原路拉回模仓`, en: `${crEn} back to its parking spot; the cart takes the old mould back to the store`,
        enter() { carGo = mover(cart, [...out].reverse(), VC2, loc); craneGo = to(C.c.park.y, C.c.park.x, HMAX); },
        tick: (dt) => { const a = carGo(dt), b = craneGo(dt); return a && b; }, pos: cartPos },
      { zh: `${C3.c.name}把旧模具吊到保养台上`, en: `${c3En} lifts the old mould onto the maintenance bench`,
        enter() {
          const [x, y] = at(old);
          tk = seq(to3(y, x, HMAX), to3(null, null, hCart), A3.on(old), to3(null, null, HMAX), to3(by, bx, null), to3(null, null, BT + m.h + RIG), off(old, bx, by, BT + m.h / 2), to3(null, null, HMAX));
        }, tick: (dt) => tk(dt), pos: hookPos(C3) },
      { zh: `${C3.c.name}回停放位`, en: `${c3En} back to its parking spot`, tick: to3(C3.c.park.y, C3.c.park.x, HMAX), pos: hookPos(C3) },
    ];
  }

  // ============================================================ 12-04 26栋2F 绣花机吊装进场
  // 用户「我记得这一层有一个卷帘大门，然后我们用吊车把机器吊进去，做一个动画」。
  // 吊装口：南外墙 lx 23.2–26.45（宽 3.25）、高 3.4、落地（匠芯 11-14 图「吊装口 卷闸门 H：3400mm」）。2F 楼面 5.47 m。
  // 绣花机 7.7 × 2 × 1.6（设备尺寸表）：只能长边朝门、一头先进，两边各约 0.6 m。车间里没有独立柱（西边柱子在 lx 18 墙线上）。
  // 门里东边那条路（lx 23.8–25.8）上有小液压机、切布台、激光机、冰水机 → 绣花机要先进（演示里先藏起来，最后一步放回）；
  // 2 号（东，lx 21.5–23.5）挡 1 号（西）横移 → 先进 1 号。汽车吊、平板车、吊具、速度都是示意；南墙外空地模型 8 m，实测图楼后南边界约 5.1 m，待现场量。
  // 方法：吊梁 + 两根吊带吊到 2F 楼面高 → 机头伸进门洞落在搬运坦克上 → 摘前吊点，手拉葫芦往里拉、吊车拉住后吊点跟着送 →
  // 重心进门后后段垫坦克、摘钩 → 坦克推到位、转 90° 横移、落地。机头 = 绣花机北头（操作屏那头），1 号就位后和模型里的方向一致。
  async function buildHoist(): Promise<Step[]> {
    const up = await ctx.up('26', '2F');
    const [ox, oy] = ctx.org('26'), FL = ctx.level('2F', '26');
    const P3 = (x: number, y: number, h: number) => V().set(x, h, -y);              // 世界平面 (x, y) + 高 → three
    const EL = 7.7, EW = 2.0, EH = 1.6, HALF = EL / 2;
    const D0 = 23.2, D1 = 26.45, DH = 3.4, XL = (D0 + D1) / 2 + ox;                 // 吊装口；进门那条路的中线（世界 x）
    const WALL = oy, TW = 0.22;                                                       // 南外墙外皮（世界 y）、墙厚
    const FIN = { x: 19.7 + ox, y: 16.45 + oy }, FIN2X = 22.5 + ox;                  // 1 号绣花机 [18.7, 12.6, 20.7, 20.3] 中心；2 号中心 x
    const SK = 0.12, FS = 1.0, RS = 4.4, LP = 1.95;                                   // 坦克高；前 / 后两组坦克离机头；吊点离中心（四分点）
    const S: P = [16.0 + ox, WALL - 4.0];                                            // 汽车吊回转中心：南墙外 4 m，车身东西向、驾驶室朝西
    const TX = 25.1 + ox, TY = WALL - 4.0, DECK = 1.35, SKID = 0.15;                 // 平板车上机器中心、车台面高、木方
    const PX = -1.4, PY = 3.3;                                                        // 吊臂根部铰点（相对回转中心，沿吊臂方向往后）
    const G = new THREE.Group(); G.name = '流程演示'; own(ctx.scene, G);
    const mYel = M(0xf0b323), mYel2 = M(0xe0a414), mCab = M(0xe9ecec), mGlass = M(0x9fc4d4, { roughness: 0.15, metalness: 0.2 }), mTire = M(0x1e2124, { roughness: 0.9 });
    const mTeal = M(0x1d8a86), mWhite = M(0xf1f2ee), mDesk = M(0xe6e9e7), mFab = M(0x3d6fb8), mAl = M(0xb8c0c8, { metalness: 0.6, roughness: 0.35 }), mChrome = M(0xd0d6dc, { metalness: 0.8, roughness: 0.25 });
    const mScreen = M(0x1b2a3a, { emissive: 0x1d4f7a, emissiveIntensity: 0.6 }), mSkate = M(0xc23b22), mRope = M(0x2c3e8c), mChain = M(0xe5532d), mSteel = M(0x5d656c, { metalness: 0.5, roughness: 0.4 });
    const mTh = [0xd23a3a, 0xf2c230, 0x2f6fd6, 0x2fa35a, 0xf4f4f0, 0x222222, 0xb04fc0].map((c) => M(c));
    const unit = new THREE.BoxGeometry(1, 1, 1), cyl = new THREE.CylinderGeometry(1, 1, 1, 10), coneGeo = new THREE.CylinderGeometry(0.026, 0.026, 0.11, 8);
    const add = (p: THREE.Object3D, o: THREE.Object3D) => { p.add(o); return o; };

    // ---- 楼上模型里先藏掉：2 台绣花机（1 号到最后才放回），挡路的小液压机、切布台、激光机、冰水机（最后一步放回）；吊装口关着的卷帘（自己画会动的）
    // 按三角形中心落在哪个框里删索引（楼上模型的设备合成了一个物体），停下时把原索引放回。框 [lx0, ly0, lx1, ly1, 高0, 高1]（楼内局部）
    function hideIn(match: RegExp, boxes: number[][]) {
      const back: Array<() => void> = [];
      up.updateWorldMatrix(true, true);
      const inv = new THREE.Matrix4().copy(up.matrixWorld).invert(), mm = new THREE.Matrix4(), v = V();
      up.traverse((o) => {
        const me = o as THREE.Mesh;
        if (!me.isMesh) return;
        let p: THREE.Object3D | null = me, hit = false;
        while (p && p !== up) { if (match.test(p.name)) { hit = true; break; } p = p.parent; }
        if (!hit) return;
        const g = me.geometry as THREE.BufferGeometry, pos = g.getAttribute('position'), idx = g.getIndex();
        if (!pos) return;
        mm.multiplyMatrices(inv, me.matrixWorld);
        const n = idx ? idx.count : pos.count, keep: number[] = [];
        let drop = 0;
        for (let i = 0; i + 2 < n; i += 3) {
          let cx = 0, cy = 0, cz = 0;
          for (let k = 0; k < 3; k++) { v.fromBufferAttribute(pos, idx ? idx.getX(i + k) : i + k).applyMatrix4(mm); cx += v.x; cy += v.y; cz += v.z; }
          cx /= 3; cy /= 3; const ly = -cz / 3;
          if (boxes.some((b) => cx > b[0] && cx < b[2] && ly > b[1] && ly < b[3] && cy > b[4] && cy < b[5])) { drop++; continue; }
          for (let k = 0; k < 3; k++) keep.push(idx ? idx.getX(i + k) : i + k);
        }
        if (!drop) return;
        g.setIndex(keep);
        back.push(() => g.setIndex(idx));
      });
      return () => { for (const f of back.splice(0)) f(); };
    }
    const BOX1 = [[18.6, 12.5, 20.8, 20.4, -0.05, 2.5]];
    const BOXO = [[21.4, 12.5, 23.6, 20.4, -0.05, 2.5], [23.7, 4.9, 25.4, 7.2, -0.05, 3.5], [22.0, 7.9, 24.2, 9.7, -0.05, 2.5],
      [24.3, 16.9, 26.1, 19.5, -0.05, 2.5], [25.3, 19.6, 26.1, 20.3, -0.05, 2.5]];
    const showM1 = hideIn(/产线设备|设备占位/, BOX1), showOthers = hideIn(/产线设备|设备占位/, BOXO), showRoller = hideIn(/结构/, [[D0 + 0.05, -0.15, D1 - 0.05, 0.5, -0.01, DH - 0.02]]);
    let labs: THREE.Object3D[] = [];
    const hideLabs = () => {                                     // 设备名的字（中英各一份）：在藏掉的框里的也藏
      labs = [];
      up.traverse((o) => {
        const me = o as THREE.Mesh;
        if (!me.isMesh || me.userData.en === undefined || !me.visible) return;
        const p = up.worldToLocal(me.getWorldPosition(V())), ly = -p.z;
        if (BOXO.some((b) => p.x > b[0] - 0.4 && p.x < b[2] + 0.4 && ly > b[1] - 0.4 && ly < b[3] + 0.4)) { me.visible = false; labs.push(me); }
      });
    };
    const showLabs = () => { for (const t of labs.splice(0)) t.visible = true; };            // 只藏过原来显示着的那份
    let othersBack = false;
    cleanup.push(() => { showM1(); if (!othersBack) { showOthers(); showLabs(); } showRoller(); });

    // ---- 小工具
    const _up = new THREE.Vector3(0, 1, 0), _d = V();
    function rope(r: number, m: THREE.Material, parent: THREE.Object3D = G) { const o = new THREE.Mesh(cyl, m); o.scale.set(r, 1, r); o.visible = false; o.name = '流程演示'; o.castShadow = true; parent.add(o); return o; }
    function span(o: THREE.Mesh, a: THREE.Vector3, b: THREE.Vector3) {     // 圆柱从 a 拉到 b（在 o 的父坐标里）
      _d.subVectors(b, a); const len = _d.length();
      if (len < 1e-4) { o.visible = false; return; }
      o.visible = true; o.position.addVectors(a, b).multiplyScalar(0.5); o.quaternion.setFromUnitVectors(_up, _d.divideScalar(len)); o.scale.y = len;
    }
    const wheel = (p: THREE.Object3D, x: number, z: number, r = 0.5) => { const w = new THREE.Mesh(cyl, mTire); w.scale.set(r, 0.4, r); w.rotation.x = Math.PI / 2; w.position.set(x, r, z); w.castShadow = true; p.add(w); };
    const ease = (t: number) => t * t * (3 - 2 * t), lerp = (a: number, b: number, t: number) => a + (b - a) * t;
    const seq = (...fs: Array<(dt: number) => boolean>) => { let i = 0; return (dt: number) => { while (i < fs.length && fs[i](dt)) { i++; dt = 0; } return i >= fs.length; }; };
    const now = (f: () => void) => () => { f(); return true; };
    const both = (...fs: Array<(dt: number) => boolean>) => { const d = fs.map(() => false); return (dt: number) => { fs.forEach((f, i) => { if (!d[i]) d[i] = f(dt); }); return d.every(Boolean); }; };
    const tween = (sec: number, f: (k: number) => void) => { let t = 0; return (dt: number) => { t = Math.min(sec, t + dt); f(t / sec); return t >= sec; }; };

    // ---- 绣花机（照 build_floors_upper.m_embroidery 简化）：组原点在机器底面中心，x 沿长边（+x = 机头 / 北头），z = 操作侧（东）为 +
    const mach = new THREE.Group(); mach.name = '流程演示'; G.add(mach);
    {
      const L = EL, W = EW, tz = 0.95;
      const eb = (u0: number, v0: number, u1: number, v1: number, z0: number, z1: number, m: THREE.Material) => { mach.add(box(u1 - u0, z1 - z0, v1 - v0, m, (u0 + u1) / 2 - L / 2, (z0 + z1) / 2, W / 2 - (v0 + v1) / 2)); };
      const nLeg = Math.max(2, Math.round((L - 0.4) / 1.25) + 1);
      for (let k = 0; k < nLeg; k++) {
        const u = 0.2 + (L - 0.48) * k / (nLeg - 1);
        eb(u, 0.12, u + 0.08, 0.2, 0, tz - 0.03, mTeal); eb(u, W - 0.35, u + 0.08, W - 0.27, 0, tz - 0.03, mTeal); eb(u - 0.02, 0.08, u + 0.1, W - 0.22, 0, 0.05, mDark);
      }
      eb(0.2, W * 0.45, L - 0.2, W * 0.45 + 0.08, 0.22, 0.3, mTeal);
      eb(0.15, 0, L - 0.15, W - 0.3, tz - 0.03, tz, mDesk);
      eb(0.15, W - 0.3, L - 0.15, W - 0.02, 0.55, 1.08, mTeal);
      eb(0.15, W - 0.62, L - 0.15, W - 0.02, 1.2, 1.4, mWhite);
      eb(0.15, W - 0.63, L - 0.15, W - 0.62, 1.3, 1.38, mTeal);
      const u0 = 0.45, u1 = L - 0.75, f0 = 0.18, f1 = W - 0.75;
      eb(u0, f0, u1, f1, tz, tz + 0.006, mFab);
      for (const [a, b, c, d] of [[u0, f0, u1, f0 + 0.05], [u0, f1 - 0.05, u1, f1], [u0, f0, u0 + 0.05, f1], [u1 - 0.05, f0, u1, f1]]) eb(a, b, c, d, tz, tz + 0.03, mAl);
      const pitch = 0.45, n = Math.floor((L - 1.3) / pitch) + 1, ua = (L - 0.55 - (n - 1) * pitch) / 2 + 0.05;
      for (let k = 0; k < n; k++) {
        const uc = ua + k * pitch;
        eb(uc - 0.11, W - 1.0, uc + 0.11, W - 0.6, 1.2, 1.4, mWhite);
        eb(uc - 0.13, W - 1.08, uc + 0.13, W - 0.98, 1.02, 1.42, mWhite);
        eb(uc - 0.13, W - 1.09, uc + 0.13, W - 1.08, 1.12, 1.36, mTeal);
        eb(uc - 0.04, W - 1.07, uc + 0.04, W - 1.01, tz + 0.03, 1.02, mChrome);
        eb(uc - 0.16, W - 0.55, uc + 0.16, W - 0.1, 1.4, 1.42, mAl);
        for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
          const c = new THREE.Mesh(coneGeo, mTh[(k + i * 3 + j) % mTh.length]); c.position.set(uc - 0.1 + 0.1 * i - L / 2, 1.475, W / 2 - (W - 0.48 + 0.14 * j)); mach.add(c);
        }
      }
      eb(ua - 0.2, W - 0.14, ua + (n - 1) * pitch + 0.2, W - 0.1, 1.57, 1.6, mChrome);
      eb(L - 0.5, 0.05, L - 0.44, 0.11, tz, 1.25, mDark);
      eb(L - 0.7, 0.02, L - 0.3, 0.08, 1.2, 1.45, mDark);
      eb(L - 0.68, 0.015, L - 0.32, 0.02, 1.22, 1.43, mScreen);
      eb(L - 0.15, W - 0.62, L - 0.02, W - 0.02, 0.3, 1.42, mTeal);
      eb(0.02, W - 0.62, 0.15, W - 0.02, 0.3, 1.42, mTeal);
    }
    const skates = [HALF - FS, HALF - RS].map((x) => {           // 搬运坦克：前 / 后两组，每组左右两个
      const g = new THREE.Group(); g.visible = false; mach.add(g);
      for (const z of [-0.62, 0.62]) { g.add(box(0.6, SK - 0.02, 0.32, mSkate, x, -SK / 2 - 0.01, z)); g.add(box(0.5, 0.05, 0.36, mDark, x, -SK + 0.025, z)); }
      return g;
    });
    let mx = TX, my = TY, mz = DECK + SKID, myaw = 0;
    const put = () => { mach.position.set(mx, mz, -my); mach.rotation.y = myaw; };
    put();

    // ---- 平板车（车头朝东，停在吊装口前偏东）
    {
      const t = new THREE.Group(); t.name = '流程演示'; t.position.copy(P3(25.1 + ox, TY, 0)); G.add(t);
      t.add(box(9.0, 0.25, 2.5, mSteel, 0, DECK - 0.125, 0), box(9.0, 0.35, 1.0, mDark, 0, DECK - 0.42, 0));
      t.add(box(2.2, 2.1, 2.5, M(0x2f6fb4), 5.75, 2.05, 0), box(0.06, 0.8, 2.3, mGlass, 6.86, 2.45, 0), box(0.25, 2.0, 2.5, mDark, 4.55, 2.2, 0));
      for (const x of [-3.6, -2.4, 3.0, 5.9]) for (const z of [-1.0, 1.0]) wheel(t, x, z, 0.5);
      for (const x of [-2.6, 2.6]) t.add(box(0.2, SKID, 2.3, mWood, x, DECK + SKID / 2, 0));   // 木方
    }

    // ---- 汽车吊（车身东西向、驾驶室朝西；示意尺寸）：底盘 + 支腿；上车（回转）+ 伸缩吊臂；钢丝绳、吊钩、吊梁画在世界坐标里
    const cr = new THREE.Group(); cr.name = '流程演示'; cr.position.copy(P3(S[0], S[1], 0)); G.add(cr);
    cr.add(box(12.4, 0.55, 2.5, mGrey, -3.3, 1.15, 0), box(9.6, 0.3, 2.5, mYel, -2.6, 1.57, 0));
    cr.add(box(2.1, 2.0, 2.5, mYel, -8.45, 2.0, 0), box(0.06, 0.8, 2.3, mGlass, -9.52, 2.45, 0), box(1.6, 0.06, 0.3, mDark, -8.6, 3.03, 0));
    for (const x of [-8.0, -6.6, -0.9, 0.5]) for (const z of [-1.05, 1.05]) wheel(cr, x, z);
    const legs = [-6.0, 1.9].flatMap((x) => [-1, 1].map((s) => {
      const arm = box(0.28, 0.28, 1, mYel2, x, 1.0, 0), jack = box(0.22, 0.95, 0.22, mDark, x, 0.52, 0), pad = box(0.6, 0.06, 0.6, mDark, x, 0.03, 0);
      cr.add(arm, jack, pad);
      return (e: number) => { arm.scale.z = e; arm.position.z = s * e / 2; jack.position.z = pad.position.z = s * e; };
    }));
    const setLegs = (e: number) => legs.forEach((f) => f(e));
    setLegs(1.25);
    const sup = new THREE.Group(); cr.add(sup);
    { const tt = new THREE.Mesh(cyl, mDark); tt.scale.set(1.15, 0.35, 1.15); tt.position.y = 1.9; sup.add(tt); }
    sup.add(box(3.2, 1.2, 2.3, mYel, -1.2, 2.65, 0), box(0.9, 1.05, 2.4, mGrey, -3.1, 2.55, 0), box(1.6, 1.5, 0.9, mCab, 0.8, 2.85, 1.05), box(0.06, 0.9, 0.8, mGlass, 1.61, 3.05, 1.05));
    const bm = new THREE.Group(); bm.position.set(PX, PY, 0); sup.add(bm);
    const sec = (h: number, w: number, m: THREE.Material) => { const o = new THREE.Mesh(unit, m); o.scale.set(1, h, w); o.castShadow = true; bm.add(o); return o; };
    const s1 = sec(0.8, 0.7, mYel), s2 = sec(0.64, 0.56, mYel2), s3 = sec(0.5, 0.42, mYel), head = box(0.75, 0.8, 0.55, mYel); bm.add(head);
    const luff = rope(0.17, mSteel, sup);
    const cable = rope(0.025, mDark);
    const hookG = new THREE.Group(); hookG.name = '流程演示'; G.add(hookG);
    hookG.add(box(0.42, 0.5, 0.3, mYel, 0, 0.45, 0), box(0.08, 0.2, 0.08, mDark, 0, 0.1, 0));
    let phi = Math.PI, alpha = 0.06, blen = 9.6, drop = 1.2;   // 回转角（同 mover：atan2(dy, dx)）、吊臂仰角、臂长、臂头到吊钩的绳长；开始收在驾驶室上方
    const tip = V(), hookAt = V();
    function crApply() {
      sup.rotation.y = phi; bm.rotation.z = alpha;
      const a1 = Math.min(blen, 8.6), e = Math.max(0, blen - 8.6), a2 = 0.6 + e * 0.5, b2 = Math.min(a2 + 7.6, blen - 0.3), a3 = Math.max(0.3, blen - 7.0);
      s1.scale.x = a1; s1.position.x = a1 / 2; s2.scale.x = Math.max(0.1, b2 - a2); s2.position.x = (a2 + b2) / 2; s3.scale.x = blen - a3; s3.position.x = (a3 + blen) / 2; head.position.x = blen;
      const ca = Math.cos(alpha), sa = Math.sin(alpha), r = PX + blen * ca;
      tip.copy(P3(S[0] + r * Math.cos(phi), S[1] + r * Math.sin(phi), PY + blen * sa));
      hookAt.copy(tip); hookAt.y -= drop;
      span(cable, V().copy(tip).setY(tip.y - 0.35), V().copy(hookAt).setY(hookAt.y + 0.7));
      hookG.position.copy(hookAt);
      span(luff, V().set(0.5, 2.3, 0), V().set(PX + 3.6 * ca, PY + 3.6 * sa, 0));
    }
    /** 吊钩（吊带汇到的那点）要到 H：反算回转、仰角、臂长；臂头在吊钩正上方 3 m */
    function aim(H: THREE.Vector3, around = phi): [number, number, number, number] {
      const dx = H.x - S[0], dy = -H.z - S[1];
      let ph = Math.atan2(dy, dx);
      while (ph - around > Math.PI) ph -= 2 * Math.PI;
      while (ph - around < -Math.PI) ph += 2 * Math.PI;
      const R = Math.hypot(dx, dy) - PX, hz = H.y + 3.0 - PY;
      return [ph, Math.atan2(hz, R), Math.hypot(R, hz), 3.0];
    }
    const craneTo = (H: THREE.Vector3) => { [phi, alpha, blen, drop] = aim(H); crApply(); };
    crApply();

    // ---- 吊具：吊梁 + 两根吊带（two）、只挂后吊点（rear）、不挂（none）
    let rigMode: 'two' | 'rear' | 'none' = 'none';
    const spr = box(2 * LP + 0.3, 0.16, 0.16, mYel); spr.visible = false; G.add(spr);
    const vs = [rope(0.03, mRope), rope(0.03, mRope)], hs = [rope(0.03, mRope), rope(0.03, mRope)], rr = rope(0.035, mRope);
    const liftPt = (s: 1 | -1) => { mach.updateMatrixWorld(); return mach.localToWorld(V().set(s * LP, EH, 0)); };
    const hookFor = (w: 'mid' | 'rear') => { mach.updateMatrixWorld(); return mach.localToWorld(V().set(w === 'mid' ? 0 : -LP, EH + 2.6, 0)); };
    function rig() {
      for (const o of [...vs, ...hs, rr]) o.visible = false;
      spr.visible = rigMode === 'two';
      if (rigMode === 'two') {
        const pF = liftPt(1), pR = liftPt(-1), sF = pF.clone().setY(pF.y + 1.4), sR = pR.clone().setY(pR.y + 1.4);
        spr.position.addVectors(sF, sR).multiplyScalar(0.5); spr.rotation.set(0, myaw, 0);
        span(vs[0], pF, sF); span(vs[1], pR, sR); span(hs[0], sF, hookAt); span(hs[1], sR, hookAt);
      } else if (rigMode === 'rear') span(rr, liftPt(-1), hookAt);
    }
    /** 机器从现在的位姿走到 to（sec 秒，缓动）；follow 时吊钩跟着 */
    const pose = (to: { x?: number; y?: number; z?: number; yaw?: number }, sec: number, follow: 'mid' | 'rear' | null) => {
      let t = -1, f = { x: 0, y: 0, z: 0, yaw: 0 };
      return (dt: number) => {
        if (t < 0) { t = 0; f = { x: mx, y: my, z: mz, yaw: myaw }; }
        t = Math.min(sec, t + dt); const k = ease(t / sec);
        mx = lerp(f.x, to.x ?? f.x, k); my = lerp(f.y, to.y ?? f.y, k); mz = lerp(f.z, to.z ?? f.z, k); myaw = lerp(f.yaw, to.yaw ?? f.yaw, k);
        put(); if (follow) craneTo(hookFor(follow)); rig();
        return t >= sec;
      };
    };
    /** 只动吊钩：从现在的位置挪到 to()（开始那一刻定目标） */
    const hookTo = (to: () => THREE.Vector3, sec: number) => {
      let t = -1; const f = V(), g = V();
      return (dt: number) => {
        if (t < 0) { t = 0; f.copy(hookAt); g.copy(to()); }
        t = Math.min(sec, t + dt);
        craneTo(V().lerpVectors(f, g, ease(t / sec))); rig();
        return t >= sec;
      };
    };
    /** 吊车原始参数插值（起臂、收臂用）：回转角由调用方给，都经南边转（不扫北边的楼）；起臂时仰角先起，收臂时仰角最后落 */
    const crRaw = (to: [number, number, number, number], sec: number) => {
      let t = -1, f: number[] = [];
      return (dt: number) => {
        if (t < 0) { t = 0; f = [phi, alpha, blen, drop]; }
        t = Math.min(sec, t + dt); const k = ease(t / sec), ka = to[1] >= f[1] ? Math.sqrt(t / sec) : (t / sec) ** 2;
        phi = lerp(f[0], to[0], k); alpha = lerp(f[1], to[1], ka); blen = lerp(f[2], to[2], k); drop = lerp(f[3], to[3], k);
        crApply(); rig();
        return t >= sec;
      };
    };

    // ---- 卷帘门（挂楼上模型组，楼内局部坐标）：帘子下沿从 0 升到门头，门头里面画卷筒
    const shut = new THREE.Group(); shut.name = '流程演示'; own(up, shut);
    const slat = box(D1 - D0, 1, 0.05, M(0xc9d0d6, { metalness: 0.4, roughness: 0.45 })); shut.add(slat);
    shut.add(box(D1 - D0 + 0.2, 0.4, 0.4, mSteel, (D0 + D1) / 2, DH + 0.22, -(TW + 0.2)));
    let sh = 0;                                                    // 帘子下沿高
    const setShut = (h: number) => { sh = h; const len = Math.max(0.05, DH - h); slat.scale.y = len; slat.position.set((D0 + D1) / 2, DH - len / 2, -TW / 2); };
    setShut(0);
    const shutTo = (h: number, sec: number) => { let t = -1, f = 0; return (dt: number) => { if (t < 0) { t = 0; f = sh; } t = Math.min(sec, t + dt); setShut(lerp(f, h, ease(t / sec))); return t >= sec; }; };

    // ---- 人（比例参考）：门里两个拉葫芦的、门外一个指挥
    const person = (x: number, y: number, h: number, face: number, vest = 0xf08a24) => {
      const g = new THREE.Group(); g.name = '流程演示'; g.position.copy(P3(x, y, h)); g.rotation.y = face;
      g.add(box(0.3, 0.8, 0.2, mDark, 0, 0.4, 0), box(0.4, 0.6, 0.26, M(vest), 0, 1.1, 0));
      const hd = new THREE.Mesh(new THREE.SphereGeometry(0.12, 12, 8), M(0xe8c39e)); hd.position.y = 1.55; g.add(hd);
      const hm = new THREE.Mesh(new THREE.SphereGeometry(0.14, 12, 6, 0, Math.PI * 2, 0, Math.PI / 2), mYel); hm.position.y = 1.6; g.add(hm);
      G.add(g); return g;
    };
    const crew = [person(23.0 + ox, WALL + 2.2, FL, 0), person(26.5 + ox, WALL + 2.2, FL, Math.PI)];
    crew.forEach((c) => { c.visible = false; });
    person(20.3 + ox, WALL - 0.9, 0, -0.4, 0xe03a2a);              // 地面指挥
    const chains = [rope(0.025, mChain), rope(0.025, mChain)];
    const ANCH = [P3(18.3 + ox, WALL + 11.02, FL + 0.45), P3(26.7 + ox, WALL + 11.02, FL + 0.45)];   // 葫芦拴在 ly 11.02 那排柱子上（西墙线、东墙线）
    const pull = () => { mach.updateMatrixWorld(); chains.forEach((c, i) => span(c, mach.localToWorld(V().set(HALF, 0.45, i === 0 ? -0.8 : 0.8)), ANCH[i])); };

    // ---- 关键位姿
    const ZS = FL + SK;                                                       // 机器底面（落在坦克上）
    const YAPP = WALL - 0.8 - HALF;                                           // 对准门洞时机器中心：机头离外墙 0.8 m
    const front = () => my + HALF;                                            // 机头（世界 y）
    const inDoor = () => front() - WALL;                                      // 机头进门多深
    const machPos = () => V().set(mx, mz + 1.0, -my);
    let tk: (dt: number) => boolean = () => true;
    const OFF_OUT = V().set(11, 19, 12), OFF_IN = V().set(6, 16, 10);   // 镜头：东南上方（高过南边邻厂白模 12–14 m、不进它们里面）看南立面；进屋后高一点往下看（墙不挡）
    return [
      { zh: '汽车吊停在 26栋 南墙外空地，打开支腿、起臂；平板车把绣花机运到吊装口前', en: 'A truck crane sets up in the yard south of Bldg 26 (outriggers out, boom up); a flatbed brings the embroidery machine to the hoisting door',
        enter() {
          void ctx.view('26', '2F').then(() => { hideLabs(); ctx.fly(P3(21.5 + ox, WALL - 2.0, 3.0), OFF_OUT); });
          const over = aim(hookFor('mid').setY(DECK + SKID + EH + 2.6 + 1.5), 2 * Math.PI);   // 回转经南边：π → 2π
          tk = seq(tween(3, (k) => setLegs(lerp(1.25, 3.0, ease(k)))), crRaw([Math.PI, 1.2, 9.6, 1.2], 3), crRaw([2 * Math.PI, 1.2, 9.6, 1.2], 5), crRaw(over, 4));   // 先起臂、再经南边回转、再放臂伸臂到车上方
        },
        tick: (dt) => tk(dt),
        pos: () => P3(21.5 + ox, WALL - 2.0, 3.0), note: () => ctx.tr('南墙外空地：模型约 8 m，实测图约 5.1 m，待现场量', 'Yard south of the wall: ~8 m in the model, ~5.1 m on the survey; to be measured') },
      { zh: '2F 吊装口卷帘门升起：门洞宽 3.25 m、高 3.4 m，落地', en: 'The 2F hoisting roller door goes up: opening 3.25 m wide, 3.4 m high, at floor level',
        tick: shutTo(DH - 0.05, 4), pos: () => P3(XL, WALL, FL + 1.7) },
      { zh: '挂吊梁和两根吊带，把绣花机吊离车台（7.7 × 2 × 1.6 m，重量看铭牌）', en: 'Spreader beam and two slings; the machine (7.7 × 2 × 1.6 m, weight per nameplate) is lifted off the flatbed',
        tick: seq(hookTo(() => hookFor('mid'), 4), now(() => { rigMode = 'two'; rig(); }), pose({ z: FL + 0.75 }, 14, 'mid')), pos: machPos },
      { zh: '升过 2F 楼面，转成长边垂直南墙、对准门洞（只能一头先进，两边各留约 0.6 m）', en: 'Above 2F floor level it is turned end-on to the south wall and lined up with the opening (end first only, about 0.6 m clear each side)',
        tick: pose({ x: XL, y: YAPP, yaw: Math.PI / 2 }, 12, 'mid'), pos: machPos },
      { zh: '降到 2F 楼面高，往北送，机头伸进门洞约 1.6 m', en: 'Down to 2F floor level and north; the leading end goes about 1.6 m through the opening',
        tick: seq(pose({ z: ZS + 0.03 }, 4, 'mid'), pose({ y: WALL + 1.6 - HALF }, 9, 'mid')), pos: machPos,
        note: () => ctx.tr(`进门 ${Math.max(0, inDoor()).toFixed(1)} m`, `${Math.max(0, inDoor()).toFixed(1)} m in`) },
      { zh: '机头落在门里的搬运坦克上，摘掉前面那根吊带，吊钩移到后吊点', en: 'The leading end is set on machinery skates inside the door; the front sling comes off and the hook moves over the rear lifting point',
        enter() { skates[0].visible = true; crew.forEach((c) => { c.visible = true; }); ctx.fly(machPos(), OFF_IN); },
        tick: seq(pose({ z: ZS }, 2, 'mid'), now(() => { rigMode = 'rear'; rig(); }), hookTo(() => hookFor('rear'), 5)), pos: machPos },
      { zh: '两台手拉葫芦拴在柱子上往里拉，吊车拉住后吊点跟着送', en: 'Two chain hoists anchored to columns pull it in while the crane holds the rear lifting point and follows',
        enter() { const go = pose({ y: WALL + 4.8 - HALF }, 16, 'rear'); tk = (dt) => { const d = go(dt); pull(); return d; }; },
        tick: (dt) => tk(dt), pos: machPos,
        note: () => ctx.tr(`进门 ${inDoor().toFixed(1)} m`, `${inDoor().toFixed(1)} m in`) },
      { zh: '重心进了门，后段再垫一组坦克，摘钩，吊车收臂', en: 'With the centre of gravity inside, a second pair of skates goes under the rear; unhook and the crane stows',
        enter() { skates[1].visible = true; chains.forEach((c) => { c.visible = false; }); rigMode = 'none'; rig(); },
        tick: seq(hookTo(() => hookAt.clone().setY(hookAt.y + 2.0), 3), crRaw([2 * Math.PI, 1.2, 9.6, 2.0], 5)), pos: machPos },
      { zh: '坦克推着往北，沿东边进门这条路推到 1 号位旁（这时小液压机、切布台、激光机、冰水机还没进场）', en: 'Rolled north on the skates along the east side to beside position 1 (the small press, cutting table, laser and chiller are not in yet)',
        enter() { crew.forEach((c) => { c.visible = false; }); tk = both(pose({ y: FIN.y }, (FIN.y - my) / 0.4, null), seq(crRaw([Math.PI, 1.2, 9.6, 1.2], 6), crRaw([Math.PI, 0.06, 9.6, 1.2], 4))); },   // 收回驾驶室上方：臂竖着经南边转回 π，再放平
        tick: (dt) => tk(dt), pos: machPos,
        note: () => ctx.tr(`还剩 ${Math.max(0, FIN.y - my).toFixed(1)} m`, `${Math.max(0, FIN.y - my).toFixed(1)} m to go`) },
      { zh: '坦克转 90°，横移往西约 5.1 m 到 1 号位', en: 'Skates turned 90°; it slides about 5.1 m west into position 1',
        tick: pose({ x: FIN.x }, (XL - FIN.x) / 0.3, null), pos: machPos },
      { zh: '顶起、撤坦克、落地调平', en: 'Jacked up, skates out, set down and levelled',
        tick: seq(pose({ z: ZS + 0.02 }, 1, null), now(() => skates.forEach((s) => { s.visible = false; })), pose({ z: FL }, 2, null)), pos: machPos },
      { zh: `2 号绣花机照同样路线吊进来，横移约 ${(XL - FIN2X).toFixed(1)} m 到东边位置；之后再进激光机、冰水机、液压机、切布台（都挡在进门这条路上）`,
        en: `Machine 2 comes in the same way and slides about ${(XL - FIN2X).toFixed(1)} m west to the east position; then the laser, chiller, presses and cutting table (all on the entry route)`,
        enter() { showOthers(); showLabs(); othersBack = true; ctx.fly(P3(22.0 + ox, WALL + 11.0, FL + 1.0), OFF_IN); },
        tick: seq(shutTo(0, 4), hold(4)), pos: () => P3(22.0 + ox, WALL + 11.0, FL + 1.0) },
    ];
  }

  // ============================================================ 对外
  function stop() {
    for (const f of cleanup.splice(0)) f();
    steps = []; cur = -1; name = null; marker.visible = false; lastAt = null; why = '';
    ctx.onChange();
  }
  async function start(n: StoryName) {
    if (building || !ctx.live()) return;
    stop();
    building = true;
    try {
      const built = await (n === 'call' ? buildCall() : n === 'aging' ? buildAging() : n === 'fg26' ? buildFg26() : n === 'moldE' || n === 'moldM' ? buildMold(n) : n === 'hoist26' ? buildHoist() : buildFg());
      if (!built.length) {   // 12-11 按现在的布局排不出步骤：面板里写原因，不往下走
        name = n; why = why || ctx.tr('这段演示按现在的布局排不出来（缺行车、机台或通道的数据）', 'This demo cannot be laid out with the current layout (crane, machine or aisle data missing)');
      } else {
        steps = built; name = n; cur = 0; simT = 0; total = 0;
        steps[0].enter?.();
      }
    } finally { building = false; }
    ctx.onChange();
  }
  function step(dt: number) {
    if (!active()) return;
    simT += dt;
    if (!steps[cur].tick(dt)) return;
    cur++;
    if (cur < steps.length) steps[cur].enter?.();
    else { total = simT; marker.visible = false; for (const f of cleanup.splice(0)) f(); }   // 走完：道具收掉，步骤列表留着
    ctx.onChange();
  }
  /** 镜头要跟的点（世界坐标）；没在演示时 null。顺便把头顶的箭头摆过去 */
  function focus() {
    if (!active()) return null;
    const p = steps[cur].pos();
    marker.visible = !!p;
    if (p) marker.position.set(p.x, p.y + 0.95 + 0.1 * Math.sin(performance.now() / 260), p.z);
    return p;
  }
  const mmss = (t: number) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
  const esc = (s: string) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c] as string));
  /** 步骤列表（面板里画） */
  function html() {
    if (!steps.length) return why ? `<div class="tm">${esc(why)}</div>` : '';
    const done = cur >= steps.length;
    return '<ol>' + steps.map((s, i) => {
      const note = i === cur || (done && i === steps.length - 1) ? s.note?.() ?? '' : '';
      return `<li class="${i < cur ? 'done' : i === cur ? 'cur' : ''}">${esc(ctx.tr(s.zh, s.en))}${note ? ` <small>${esc(note)}</small>` : ''}</li>`;
    }).join('') + '</ol><div class="tm">' + (done ? ctx.tr(`走完了，全程 ${mmss(total)}（仿真时间）`, `Done, ${mmss(total)} in total (simulated time)`)
      : ctx.tr(`已用 ${mmss(simT)}（仿真时间）`, `${mmss(simT)} elapsed (simulated time)`)) + '</div>';
  }
  return { start, stop, step, focus, html, get active() { return active(); }, get name() { return name; }, get shown() { return steps.length > 0 || !!why; } };
}
export type Story = ReturnType<typeof createStory>;
