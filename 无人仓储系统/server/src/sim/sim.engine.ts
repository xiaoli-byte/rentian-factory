/**
 * 内置仿真调度（SimEngine）：在还没有采购机器人之前，按 FleetAdapter 接口代替厂家调度系统运行。
 * - 注塑单元（26栋，20 台）：按节拍出模、逐模检测、计数装箱；满箱通知 WMS（真实系统由装箱线/MES 调用接口）。
 * - AMR：沿单向环线跑。在 28栋南侧排队待命（兼充电），排第一的领 TRANSPORT 任务，经连廊进 26栋，
 *   在机台缓存架取满箱、放空箱，绕出车间送到 28栋入库输送线，再从空箱回流架带空箱回来排队。
 *   11-21 连廊输送线（layout LINK_CONV）：AMR 只在 26栋 里转，北头对接台把满箱放上连廊输送线上层、从下层取空箱，充电位在东侧通道南头（mainConv）。
 * - 仓储机器人（ACR，28栋）：按任务组成一趟作业（入库上架 / 出库取箱 / 工作站回收），走巷道时锁巷道，避免两台进同一条巷道。
 * - 工作站：自动模式下由仿真操作员在 8 秒后确认拣选；人工模式下等页面确认。
 * 坐标：世界坐标 x 东 y 北（米）；仓储机器人用 28栋局部坐标 lx = x - WH.ox，ly = y - WH.oy。
 */
import { Logger } from '@nestjs/common';
import { FleetAdapter, FleetHost, FleetInit, FleetTask, RobotStatus, RobotView, ToteView, TwinSnapshot } from '../fleet/fleet.types';
import { ACR_COUNT, AMR_COUNT, AMR_LANE, AMR_LOOP, AMR_QUEUE, LOOP_SKIP, DOCK26_STUB, EAST26, LINK_CONV, LINK_LOCK, LINK_GAP, AX, CHARGERS, DOCK26, DOORS, FG_CROSS_LY, FG_POS, FORK, HOLD_POS, PASS, IDLE, SHIP, TRUCK, INBOUND, LANE_OFF, LOOP_SEG, NY, RACK_MID, STAND, SY, SY_FROM, WH, WORKSTATIONS, allCells, CellGeo, parseSlot } from '../layout/layout';
import { AMR_BATCH, KIT26 } from './kit26';

const PI = Math.PI;
const angDiff = (a: number, b: number) => { let d = a - b; while (d > PI) d -= 2 * PI; while (d < -PI) d += 2 * PI; return d; };
let seed = 20261020;
const rand = () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const rnd = (a: number, b: number) => a + (b - a) * rand();
const toW = (pts: [number, number][]) => pts.map(([lx, ly]) => [lx + WH.ox, ly + WH.oy] as [number, number]);
/** 11-17 机台在 AMR 环线上的先后（顺路多取用）：参观通道那条往南开（y 越小越靠后），物流通道那条往北开（y 越大越靠后），物流通道在参观通道之后 */
// 11-21 晚 EAST26：先走东侧通道往南（logi，不停）、再走参观通道往北（visit，停靠）——参观通道上越往北越靠后
// 12-02 晚 中排改在西墙边物流通道（lane west）停靠：参观通道之后、往南开（y 越小越靠后）
// 12-02 夜 东排掉头：东排在东车道（lane east，往南）收，物流通道那一段改成往北（WEST_N）
const WEST_N = AMR_LOOP.length > LOOP_SEG.logi && AMR_LOOP[(LOOP_SEG.logi + 1) % AMR_LOOP.length][1] > AMR_LOOP[LOOP_SEG.logi][1];
const laneSeg = (g: { lane: string }) => (g.lane === 'visit' || g.lane === 'east' ? LOOP_SEG.visit : LOOP_SEG.logi);
/** 12-02 夜 充电位所在那一段环线（原来写死成南北向的东侧通道；充电位挪到洁净区南头东西向那一段以后改成通用的）：
 *  s = 沿这一段的位置（从段起点量），lat = 离这条线的横向距离，at(s) = 线上的点；first / last = 各车位进出点里最靠前 / 最靠后的 s */
const BAYL = (() => {
  const qs = AMR_QUEUE.filter((q) => q.bay && q.ax != null);
  if (!qs.length) return null;
  const a = AMR_LOOP[qs[0].seg], b = AMR_LOOP[(qs[0].seg + 1) % AMR_LOOP.length], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const dx = (b[0] - a[0]) / len, dy = (b[1] - a[1]) / len;
  const sOf = (x: number, y: number) => (x - a[0]) * dx + (y - a[1]) * dy;
  const lat = (x: number, y: number) => Math.abs((x - a[0]) * dy - (y - a[1]) * dx);
  const at = (t: number): [number, number] => [+(a[0] + dx * t).toFixed(3), +(a[1] + dy * t).toFixed(3)];
  const ss = qs.map((q) => sOf(q.ax!, q.ay ?? q.y));
  return { s: sOf, lat, at, len, first: Math.min(...ss), last: Math.max(...ss) };
})();
const loopKey = (g: { lane: string; stop: { y: number } }) => (g.lane === 'east' ? 1000 - g.stop.y : g.lane === 'west' ? (WEST_N ? 3000 + g.stop.y : 3000 - g.stop.y) : EAST26
  ? (g.lane === 'visit' ? 1000 + g.stop.y : 100 - g.stop.y)
  : (g.lane === 'visit' ? 100 - g.stop.y : 1000 + g.stop.y));
const BH = [0.62, 1.22, 1.82]; // 背篓高度
const SHOT = 4.6;
const SHOTS_PER_TOTE = 20; // 每箱模数（示意，按产品换算）
const PRE = 2; // 自动拣选的工作站可以提前多派的箱数（一趟）

/** kit = 去 26栋 的齐套箱（11-17，满着、不当空箱用）；up = 26栋楼上用完下来的空箱（给到注塑机时计数） */
interface STote { code: string; full: boolean; fill: number; autoAsked?: boolean; atShelfT?: number; kit?: boolean; up?: boolean }
interface Act { run(a: any, dt: number): boolean }
const A = {
  wait: (cond: () => boolean): Act => ({ run: () => cond() }),
  delay: (T: number): Act => { let t = 0; return { run: (_a, dt) => (t += dt) >= T }; },
  call: (fn: () => void): Act => ({ run: () => { fn(); return true; } }),
  move: (pts: [number, number][]): Act => {
    const p = pts.map((q) => q.slice() as [number, number]);
    return { run(a: Robot, dt) { return a.moveAlong(p, dt); } };
  },
};

abstract class Actor {
  gen: Generator<Act, void, unknown>;
  act: Act | null = null;
  abstract main(): Generator<Act, void, unknown>;
  boot() { this.gen = this.main(); this.act = null; }
  step(dt: number) {
    for (let guard = 0; guard < 16; guard++) {
      if (!this.act) {
        const r = this.gen.next();
        if (r.done) { this.gen = this.main(); continue; }
        this.act = r.value as Act;
        if (!this.act) continue;
      }
      if (!this.act.run(this, dt)) return;
      this.act = null; dt = 0;
    }
  }
}

// ============================================================ 机器人
abstract class Robot extends Actor {
  speed: number; turn = PI * 0.6; half: number; look: number;
  waiting = false; waitT = 0; moved = false;
  /** 11-21 正在原地排队（等对接台 / 充电位那一段的锁，或者正停在对接台上）：后面的车不许等 4 秒就硬挤过来 */
  hold = false;
  blocker: Robot | null = null;
  enabled = true; state: RobotStatus = 'idle'; label = '待命'; charging = false;
  battery = rnd(0.6, 1.0); distAcc = 0; todayDist = 0; runSeconds = 0;
  taskCodes: string[] = [];
  constructor(public sim: SimEngine, public id: string, public kind: 'ACR' | 'AMR' | 'AGV', public x: number, public y: number, public yaw: number) {
    super();
    this.speed = kind === 'AMR' ? 1.5 : kind === 'AGV' ? SHIP?.speed ?? 1.2 : 1.6;
    // 11-10 按海柔真实尺寸（layout.ts ROBOT_SPEC）：half = 半车宽，look = 前后两车中心距下限（车长 + 0.3 m）
    this.half = kind === 'AMR' ? 0.45 : kind === 'AGV' ? 0.52 : 0.5;
    this.look = kind === 'AMR' ? 1.95 : kind === 'AGV' ? 1.5 : 2.05;
  }
  blocked(ux: number, uy: number) {
    for (const o of this.sim.bots) {
      if (o === this || (o.kind === 'AGV') !== (this.kind === 'AGV')) continue; // 潜伏顶升 AGV 走西墙通道，和料箱机器人不同区
      const dx = o.x - this.x, dy = o.y - this.y, f = dx * ux + dy * uy;
      if (f <= 0 || f > this.look) continue;
      // 12-02 晚 横着的车（在路口转向、或从岔路横穿过来）侧向伸出的是半个车长，不是半个车宽：按对方朝向算它在横向上占多宽（只管 AMR 之间，26栋 汇合口用）
      const oLat = this.kind === 'AMR' && o.kind === 'AMR'
        ? Math.abs(Math.sin(o.yaw - Math.atan2(uy, ux))) * 0.825 + Math.abs(Math.cos(o.yaw - Math.atan2(uy, ux))) * o.half : o.half;
      if (Math.abs(dx * uy - dy * ux) > this.half + oLat) continue;
      // 两台互相挡着时编号小的先走（解死锁）。11-21 连廊输送线：AMR 在 26栋 里是单向环线、几处共用点都有锁，前面的车一律等，不抢（不然排队时后车会从前车身上穿过去）
      if (o.waiting && o.id > this.id && o.kind === this.kind && o.waitT > 0.3 && !o.hold && !(o.blocker && o.blocker.hold) && !(LINK_CONV && this.kind === 'AMR')) continue;
      this.blocker = o;
      return true;
    }
    if (this.kind === 'AMR') for (const d of this.sim.doors) {
      if (Math.abs(this.x - d.x) > 2.2) continue;
      const ahead = (d.y - this.y) * uy;
      if (ahead > 0 && ahead < 1.0 && d.o < 0.96) return true;
    }
    return false;
  }
  moveAlong(pts: [number, number][], dt: number) {
    if (!pts.length) return true;
    const [tx, ty] = pts[0], dx = tx - this.x, dy = ty - this.y, dist = Math.hypot(dx, dy);
    if (dist < 1e-3) { pts.shift(); return !pts.length; }
    const want = Math.atan2(dy, dx), diff = angDiff(want, this.yaw);
    if (Math.abs(diff) > 0.01) { const s = this.turn * dt; this.yaw += Math.abs(diff) <= s ? diff : Math.sign(diff) * s; this.waiting = false; return false; }
    this.yaw = want;
    const ux = dx / dist, uy = dy / dist;
    // 11-19 地牛过连廊：禁入区外的车不进去（AMR 从申请起，仓储机器人、叉车从放行起），不像让车那样等 4 秒就硬走
    if (this.sim.keepOut(this, this.x + ux * Math.min(dist, 0.3), this.y + uy * Math.min(dist, 0.3))) { this.waiting = true; this.waitT += dt; return false; }
    if (this.blocked(ux, uy)) {
      this.waiting = true; this.waitT += dt;
      if (this.waitT > 60 && this.waitT - dt <= 60) this.sim.alarm('warn', this.id, `${this.id} 等待通行超过 60 秒`, `wait:${this.id}`);
      // 前面是在排队的车（hold），或者前车自己也被排队的车挡着：一直等，不硬走
      const b = this.blocker;
      // AMR 排队一律等前车；真要互相挡死了（等了 3 分钟），才硬走一步解开（实际由调度系统处理，这里只保证演示不停摆）
      if (this.waitT < 4 || (this.waitT < 180 && b && (b.hold || (b.blocker && b.waiting && b.blocker.hold) || (LINK_CONV && this.kind === 'AMR' && b.kind === 'AMR')))) return false;
    }
    this.waiting = false; this.waitT = 0; this.blocker = null;
    const st = Math.min(dist, this.speed * dt);
    this.x += ux * st; this.y += uy * st; this.moved = true; this.distAcc += st; this.todayDist += st;
    if (st >= dist - 1e-6) { this.x = tx; this.y = ty; pts.shift(); }
    return !pts.length;
  }
  /** 不转向直线倒车 / 平移到 (x, y)（厂区坐标）：AMR 倒车出充电位、叉车叉进退出货架和车厢 */
  *shift(x: number, y: number, v: number): Generator<Act, void, unknown> {
    yield { run: (_a, dt) => {
      const dx = x - this.x, dy = y - this.y, d = Math.hypot(dx, dy), st = v * dt;
      if (d <= st) { this.x = x; this.y = y; return true; }
      this.x += dx / d * st; this.y += dy / d * st; this.moved = true; this.distAcc += st; this.todayDist += st;
      return false;
    } };
  }
  *face(yaw: number): Generator<Act, void, unknown> {
    yield { run: (_a, dt) => { const d = angDiff(yaw, this.yaw), s = this.turn * dt; if (Math.abs(d) <= s) { this.yaw = yaw; return true; } this.yaw += Math.sign(d) * s; return false; } };
  }
  status(): RobotStatus { return !this.enabled && this.state !== 'busy' ? 'paused' : this.charging ? 'charging' : this.state; }
  abstract loads(): Array<STote | null>;
}

// ------------------------------------------------------------ AMR：26栋注塑车间 ↔ 28栋入库口，单向环线
class AMR extends Robot {
  /** 车上箱位：行驶中最多带 KIT26.amrTrays 箱，在机台换箱时另占一个（默认 1 + 1 = 原来的两个） */
  slots: Array<STote | null> = Array.from({ length: Math.max(KIT26.amrTrays, AMR_BATCH.totes) + 1 }, () => null);
  /** 当前所在环线段（段 i：AMR_LOOP[i] → AMR_LOOP[i+1]），qi 为排队位序号（-1 不在队里） */
  seg = LOOP_SEG.toStand;
  qi = -1;
  /** 停进充电位的时刻（充电位模式：等得最久的先领任务） */
  idleAt = 0;
  /** 11-17 已经为空箱回流架上的一个齐套箱出车位（sim.kitRes 里算了一个） */
  kitRsv = false;
  /** 11-21 连廊输送线：已经为对接台上的一个空箱出车位（sim.fetchRes 里算了一个） */
  fetchRsv = false;
  loads() { return this.slots; }
  /** 车上的箱数、齐套箱数 */
  load() { return this.slots.filter(Boolean).length; }
  kits() { return this.slots.filter((s) => s && s.kit).length; }
  /** 11-17 能不能去机台换箱：先取满箱再放空箱，换完车上的箱数不超过 amrTrays（单托盘车带着齐套箱就不行） */
  canSwap() { return this.load() + 1 - (this.slots.some((s) => s && !s.full) ? 1 : 0) <= this.capN(); }
  /** 11-17 行驶中最多带几箱（齐套两托盘、顺路多取满箱，取大的） */
  capN() { return Math.max(KIT26.amrTrays, AMR_BATCH.totes); }
  /** 车上的满箱（不算齐套箱） */
  fulls() { return this.slots.filter((s) => s && s.full && !s.kit).length; }
  /** 沿环线往前走到第 toSeg 段上的点 pt（只往前，不倒车） */
  *follow(toSeg: number, pt: [number, number]): Generator<Act, void, unknown> {
    // 11-11 连廊改直：连廊是单车道，走到 LINK_LOCK 里的点之前先等连廊空出来，过了再放
    let pts: [number, number][] = [];
    // 12-02 夜 充电位和东排停靠点在同一段（东车道）：从车位出来的车已经在这一段南头，要去的点在它后面（北边）——不倒着开，绕一整圈回来（lap）
    let lap = false;
    if (LINK_CONV && toSeg === this.seg) {
      const a = AMR_LOOP[toSeg], b = AMR_LOOP[(toSeg + 1) % AMR_LOOP.length], len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      lap = ((pt[0] - this.x) * (b[0] - a[0]) + (pt[1] - this.y) * (b[1] - a[1])) / len < -0.05;
    }
    for (let s = this.seg; lap || s !== toSeg;) {
      lap = false;
      s = (s + 1) % AMR_LOOP.length;
      // 12-02 夜 一个圈以后，不进对接台的车（从充电位出来绕圈去东排的）也要路过对接台那个拐点（第 0 点）：和进对接台的车一样在等候点拿对接台的锁，
      // 过了拐点 1.7 m 再放——不然会撞上正从对接台倒车出来的车
      if (LINK_CONV && s === 0 && AMR_LOOP.length > 1) {
        const J = LINK_CONV.j;
        pts.push(LINK_CONV.wait); yield A.move(pts); pts = [];
        if (!this.sim.lockDock(this)) { this.hold = true; yield A.wait(() => this.sim.lockDock(this)); this.hold = false; }
        yield A.move([[J[0], J[1]], [J[0] + 1.7, J[1]]]);
        this.sim.unlockDock(this);
        continue;
      }
      if (LINK_LOCK.some((l) => l.at === s)) { yield* this.waitLink(s, pts); pts = []; }
      pts.push(AMR_LOOP[s]);
      if (LINK_LOCK.some((l) => l.until === s)) { yield A.move(pts); pts = []; this.sim.unlockLink(this); }
      // 12-02 晚 捷径（LOOP_SKIP）：第 s 点和第 k 点重合，要去的段不在 s … k−1（西边物流通道那一圈）就直接跳到 k
      const k = LOOP_SKIP[s];
      if (k != null && !(toSeg >= s && toSeg < k)) s = k;
    }
    pts.push(pt);
    this.seg = toSeg;
    yield A.move(pts);
  }
  /** 11-17「改成两车道」：走到 LINK_LOCK 的 at 点之前要拿锁。拿不到就在前一段车道上排队（先到先进，前后隔 LINK_GAP），
   *  前面的车进去了就往前挪；已经拿着锁（从车位出来）的直接走。pts = 还没走的点（最后一个是排队的头位） */
  *waitLink(s: number, pts: [number, number][]): Generator<Act, void, unknown> {
    const S = this.sim, n = AMR_LOOP.length;
    if (S.linkLock === this) { if (pts.length) yield A.move(pts); return; }
    // 先真的开到排队那段车道的尾端（第 s−2 点），再排队、拿锁——不然车还在 26栋 里就占了队位甚至锁，锁空着别人也进不去
    if (pts.length > 1) yield A.move(pts.slice(0, -1));
    if (!S.linkQ.length && S.lockLink(this)) { if (pts.length) yield A.move(pts.slice(-1)); return; }
    const head = AMR_LOOP[(s - 1 + n) % n], tail = AMR_LOOP[(s - 2 + n) % n];
    const L = Math.hypot(tail[0] - head[0], tail[1] - head[1]) || 1, ux = (tail[0] - head[0]) / L, uy = (tail[1] - head[1]) / L;
    const spot = (i: number): [number, number] => { const d = Math.min(i * LINK_GAP, L - 0.5); return [head[0] + ux * d, head[1] + uy * d]; };
    S.linkQ.push(this);
    let i = S.linkQ.indexOf(this);
    yield A.move([spot(i)]);
    while (true) {
      yield A.wait(() => S.linkQ.indexOf(this) !== i || (i === 0 && S.lockLink(this)));
      const j = S.linkQ.indexOf(this);
      if (j === 0 && S.lockLink(this)) { S.linkQ.shift(); return; }
      if (j !== i) { i = j; yield A.move([spot(i)]); }
    }
  }
  *main(): Generator<Act, void, unknown> {
    if (LINK_CONV) { yield* this.mainConv(); return; }   // 11-21 连廊输送线：另一套走法
    while (true) {
      if (!this.enabled) { this.state = 'idle'; this.label = '暂停'; yield A.wait(() => this.enabled); }
      let claim: { task: FleetTask; cell: SCell } | null = this.sim.mayClaim(this) && this.canSwap() ? this.sim.claimTransport(this) : null;
      // 11-12 补空箱（充电位模式）：没有满箱可运时，给箱子不够的注塑机送一个空箱。need = 要去补的机台
      let need: SCell | null = null;
      const hasEmpty = () => this.slots.some((s) => s && !s.full);
      if (!claim && AMR_LANE && this.qi < 0 && hasEmpty()) need = this.sim.claimRefill(this);
      // 11-17 车上有齐套箱、又领不到满箱 / 补空箱：不停进车位，专跑一趟送去 26栋（下面 kitRun）
      if (!claim && !need && !this.kits()) {
        // 待命：在 28栋南侧排队（同时充电），只有排在最前面的（或没人排队时）领任务，前面空出位置就往前挪
        this.state = 'idle'; this.label = '待命';
        if (AMR_LANE) {
          // 11-12 充电位模式：每台车一个靠南墙的车位（车头朝墙），不在车道上排队。连廊和 AMR 间共用一把锁：进门后一直拿着，停进车位才放；
          // 出车位前先拿到锁。等得最久的那台先领任务
          if (this.qi < 0) {
            let gap = -1;
            yield A.wait(() => (gap = this.sim.queueSpotFor(this)) >= 0);
            this.sim.takeQueue(this, gap);
            const q = AMR_QUEUE[gap];
            yield A.wait(() => this.sim.lockLink(this));
            yield A.move([[q.x, AMR_LANE.y], [q.x, q.y]]);
            yield* this.face(q.yaw);
            this.seg = q.seg; this.idleAt = this.sim.now;
            this.sim.unlockLink(this);
          }
          this.charging = true;
          yield A.wait(() => {
            if (!this.enabled || this.sim.passHold() || !this.sim.lockLink(this)) return false;   // 11-19 地牛申请过连廊时车位上的不出来（同 keepOut 的 5 分钟）
            claim = this.sim.mayClaim(this) ? this.sim.claimTransport(this) : null;
            if (!claim && (hasEmpty() || this.sim.stand.length > 0)) need = this.sim.claimRefill(this);   // 车上或空箱架上有空箱才去补
            // 11-17 空箱架上有齐套箱还没车去拿、这台车上放得下（单托盘车要空车）：等得最久的那台出车位去拿
            if (!claim && !need && this.load() < this.capN() && this.sim.kitStand.length > this.sim.kitRes && this.sim.mayClaim(this)) { this.kitRsv = true; this.sim.kitRes++; }
            if (!claim && !need && !this.kitRsv) this.sim.unlockLink(this);
            return !!(claim || need || this.kitRsv);
          });
          this.charging = false;
          const q = AMR_QUEUE[this.qi];
          yield* this.shift(q.x, AMR_LANE.y, this.speed * 0.6);                 // 倒车出车位到车道上
          yield A.move([[AMR_LOOP[q.seg][0], AMR_LOOP[q.seg][1]]]);             // 往东到取空箱点，接着走环线出门
          yield* this.takeEmpty();                                               // 路过空箱架：车上没有空箱就拿一个（原来停进车位时没拿到的，出门也不再拿，机台就少一个箱）
        }
        while (!claim && !need) {                                              // 旧的排队方式（不是充电位模式时才会走到）
          const gap = this.sim.queueSpotFor(this);
          if (gap >= 0) {
            this.sim.takeQueue(this, gap); this.charging = false;
            yield* this.follow(AMR_QUEUE[gap].seg ?? LOOP_SEG.queue, [AMR_QUEUE[gap].x, AMR_QUEUE[gap].y]); // 11-11：排队位不都在同一段环线上
            if (AMR_QUEUE[gap].yaw != null) yield* this.face(AMR_QUEUE[gap].yaw);
          }
          this.charging = this.qi >= 0;
          yield A.wait(() => (this.enabled && this.sim.mayClaim(this) && (claim = this.sim.claimTransport(this)) != null) || this.sim.queueSpotFor(this) >= 0);
        }
        this.charging = false;
      }
      this.sim.leaveQueue(this);
      if (need) {
        if (hasEmpty()) yield* this.refill(need); else need.refill = null;       // 架上的空箱被别的车先拿走了：这次不去
        continue;
      }
      if (!claim) { if (this.kits()) yield* this.kitRun(); continue; }        // 11-17 只有齐套箱要送（没有齐套箱时走不到这里）
      // 11-17 AMR_BATCH > 1：取完一个满箱还没装满，就领环线上前面最近一台有满箱的注塑机，顺路再取
      const picked: FleetTask[] = [];
      this.state = 'busy'; this.taskCodes = [];
      let cur: { task: FleetTask; cell: SCell } | null = claim;
      while (cur) {
        const { task, cell } = cur;
        this.label = picked.length ? '顺路取满箱' : '去取满箱'; this.taskCodes.push(task.code);
        this.sim.host.onTaskStarted(task.code, this.id);
        const g = cell.g;
        yield* this.follow(laneSeg(g), [g.stop.x, g.stop.y]);
        yield* this.face(g.stop.yaw);
        const fi = cell.buf.findIndex((t) => t && t.code === task.toteCode);
        if (fi < 0) { this.sim.fail(task, '满箱不在机台缓存位'); cell.claimed = null; this.taskCodes = this.taskCodes.filter((c) => c !== task.code); }
        else {
          cell.res[fi] = true;
          yield A.delay(0.9);
          const ft = cell.buf[fi]; cell.buf[fi] = null;
          const si = this.slots.findIndex((s) => !s);
          this.slots[si] = ft; this.sim.moved(ft, `amr:${this.id}:${si}`, task.code);
          const ei = this.slots.findIndex((s) => s && !s.full);
          if (ei >= 0) {
            yield A.delay(0.9);
            const et = this.slots[ei]; this.slots[ei] = null; cell.buf[fi] = et;
            this.sim.upUsed(et);
            this.sim.moved(et, `cell:${g.id}:buf${fi}`);
          }
          cell.res[fi] = false; cell.claimed = null;
          picked.push(task);
        }
        const more = AMR_BATCH.totes > 1 && this.fulls() < AMR_BATCH.totes && (this.slots.some((s) => s && !s.full && !s.kit) || this.load() < this.capN());
        cur = more ? this.sim.claimTransportAhead(this, loopKey(g)) : null;
      }
      if (!picked.length) { this.taskCodes = []; continue; }
      this.label = '运满箱';
      yield* this.atDock();
      yield* this.follow(LOOP_SEG.toDrop, AMR_LOOP[LOOP_SEG.toDrop + 1]);
      if (AMR_LANE) yield* this.face(Math.PI / 2);                            // 11-17 门洞西移以后是沿车道往东开到放箱点的，转回车头朝北对着输送线
      for (const task of picked) {                                            // 11-17 顺路多取的满箱在这里一个一个放上输送线
        yield A.wait(() => this.sim.conv.canAdd());
        yield A.delay(0.9);
        const bi = this.slots.findIndex((s) => s && s.code === task.toteCode), bt = this.slots[bi];
        this.slots[bi] = null;
        const side = this.sim.conv.add(bt);
        this.sim.moved(bt, `conveyor:${side}`, task.code);
        this.sim.done(task);
      }
      this.taskCodes = [];
      this.label = '取空箱';
      yield* this.follow(LOOP_SEG.toStand, AMR_LOOP[LOOP_SEG.toStand + 1]);
      if (AMR_LANE) yield* this.face(Math.PI / 2);
      yield* this.takeEmpty();
      this.state = 'idle';
    }
  }
  /** 11-21 连廊输送线（LINK_CONV）：AMR 只在 26栋 里转。领到满箱 → 参观通道取箱（顺路的话路过垂直输送机对接口）→ 北头对接台把满箱放上输送线上层、
   *  从下层取空箱（或齐套箱）→ 电量够、还有满箱就接着跑，没有就到东侧通道南头的充电位停着充电。
   *  车位里的车：有满箱、有缺箱的注塑机（车上有空箱）、对接台上有齐套箱、或者有缺箱的注塑机而对接台上有空箱，等得最久的那台出来 */
  *mainConv(): Generator<Act, void, unknown> {
    const S = this.sim, LC = S.link!;
    const hasEmpty = () => this.slots.some((s) => s && !s.full);
    while (true) {
      if (!this.enabled) { this.state = 'idle'; this.label = '暂停'; yield A.wait(() => this.enabled); }
      let claim: { task: FleetTask; cell: SCell } | null = this.qi < 0 && S.mayClaim(this) && this.canSwap() ? S.claimTransport(this) : null;
      let need: SCell | null = null, fetch = false;
      if (!claim && this.qi < 0 && hasEmpty() && S.mayClaim(this)) need = S.claimRefill(this);
      if (!claim && !need && !this.kits()) {
        this.state = 'idle'; this.label = '待命';
        if (this.qi < 0) {
          // 回充电位：环线上不在北横通道东段 / 东侧通道（段 0、1）的车，要先经过对接台那个拐点——顺便进对接台取个空箱（一次一台，不在拐点跟倒车的车抢）
          // 12-02 夜 充电位那一段可以不是段 1：已经过了充电位那一段（或者就在那一段上、过了等候点）的车，先去对接台再绕回来
          const BL = BAYL!, sTop = Math.max(BL.first - 1.2, 0.05);
          if (this.seg > LOOP_SEG.queue || (this.seg === LOOP_SEG.queue && BL.s(this.x, this.y) > sTop + 0.05)) yield* this.linkDock([]);
          let gap = -1;
          yield A.wait(() => (gap = S.queueSpotFor(this)) >= 0);
          S.takeQueue(this, gap);
          const q = AMR_QUEUE[gap];
          this.label = '回充电位';
          // 充电位那一段一次一台进出（bayLock）：在最前面那个车位前 1.2 m 等，拿到锁再开到自己车位前、转向开进去
          const pa: [number, number] = [q.ax ?? q.x, q.ay ?? q.y];
          yield* this.follow(LOOP_SEG.queue, BL.at(sTop));
          this.hold = true;
          yield A.wait(() => S.lockBay(this));
          this.hold = false;
          yield A.move([pa, [q.x, q.y]]);                              // 原地转向朝车位、直着开进去
          S.unlockBay(this);
          this.idleAt = S.now; this.label = '待命';
        }
        this.charging = true;
        yield A.wait(() => {
          if (!this.enabled || !S.mayClaim(this)) return false;
          claim = this.canSwap() ? S.claimTransport(this) : null;
          if (!claim && hasEmpty()) need = S.claimRefill(this);
          if (!claim && !need && this.load() < KIT26.amrTrays && LC.kits(S) > S.kitRes) { this.kitRsv = true; S.kitRes++; fetch = true; }
          // 车上没空箱、有缺箱的注塑机、对接台那头有空箱（没被别的车订走）：出车位去取
          if (!claim && !need && !fetch && !hasEmpty() && LC.empties() > S.fetchRes && S.cells.some((c) => !c.refill && c.totes() < 2)) { this.fetchRsv = true; S.fetchRes++; fetch = true; }
          return !!(claim || need || fetch);
        });
        this.charging = false;
        const q = AMR_QUEUE[this.qi], BL = BAYL!, pa: [number, number] = [q.ax ?? q.x, q.ay ?? q.y], sq = BL.s(pa[0], pa[1]);
        // 倒回车道之前：拿充电位那一段的锁（一次一台进出），再等车道里这一段没有别的车（车位往前 2.2 m、往后 5 m——后面开过来的车 1.5 m/s，倒车出来约 2 秒）
        // 12-02 夜 车位离车道远了（东车道到车位约 6.4 m，倒出来约 7 秒）：往后看的距离按倒车时间算（后面的车 1.5 m/s）再加 2.5 m，不少于原来的 5 m
        const back = Math.max(5.0, Math.hypot(this.x - pa[0], this.y - pa[1]) / 0.6 + 2.5);
        yield A.wait(() => S.lockBay(this) && !S.amrs.some((o) => { if (o === this || BL.lat(o.x, o.y) >= 1.3) return false; const d = BL.s(o.x, o.y) - sq; return d > -back && d < 2.2; }));
        yield* this.shift(pa[0], pa[1], this.speed * 0.6);                  // 倒回车道
        this.seg = q.seg;
        // 往南开过最南那个车位再放锁（不越过南横通道的拐点）。最南那个车位出来已经在这个点南边了，就不往回走
        // （11-21 第 4 个车位：原来会掉头往北挪 0.1 m，和北边开过来的车面对面互相挡住，整队卡死）
        const sRel = Math.min(BL.last + 1.0, BL.len - 0.05);
        if (sRel > sq + 0.05) yield A.move([BL.at(sRel)]);
        S.unlockBay(this);
      }
      S.leaveQueue(this);
      if (fetch && !claim && !need) {
        this.state = 'busy'; this.label = this.kitRsv ? '去取齐套箱' : '去取空箱';
        yield* this.linkDock([]);
        this.state = 'idle';
        continue;
      }
      if (need) { if (hasEmpty()) yield* this.refill(need); else need.refill = null; continue; }
      if (!claim) { if (this.kits()) yield* this.kitRun(); continue; }
      const picked: FleetTask[] = [];
      this.state = 'busy'; this.taskCodes = [];
      let cur: { task: FleetTask; cell: SCell } | null = claim;
      while (cur) {
        const { task, cell } = cur;
        this.label = picked.length ? '顺路取满箱' : '去取满箱'; this.taskCodes.push(task.code);
        S.host.onTaskStarted(task.code, this.id);
        const g = cell.g;
        yield* this.follow(laneSeg(g), [g.stop.x, g.stop.y]);
        yield* this.face(g.stop.yaw);
        const fi = cell.buf.findIndex((t) => t && t.code === task.toteCode);
        if (fi < 0) { S.fail(task, '满箱不在机台缓存位'); cell.claimed = null; this.taskCodes = this.taskCodes.filter((c) => c !== task.code); }
        else {
          cell.res[fi] = true;
          yield A.delay(0.9);
          const ft = cell.buf[fi]; cell.buf[fi] = null;
          const si = this.slots.findIndex((s) => !s);
          this.slots[si] = ft; S.moved(ft, `amr:${this.id}:${si}`, task.code);
          const ei = this.slots.findIndex((s) => s && !s.full);
          if (ei >= 0) {
            yield A.delay(0.9);
            const et = this.slots[ei]; this.slots[ei] = null; cell.buf[fi] = et;
            S.upUsed(et);
            S.moved(et, `cell:${g.id}:buf${fi}`);
          }
          cell.res[fi] = false; cell.claimed = null;
          picked.push(task);
        }
        const more = AMR_BATCH.totes > 1 && this.fulls() < AMR_BATCH.totes && (this.slots.some((s) => s && !s.full && !s.kit) || this.load() < this.capN());
        cur = more ? S.claimTransportAhead(this, loopKey(g)) : null;
      }
      if (!picked.length) { this.taskCodes = []; continue; }
      this.label = '运满箱';
      yield* this.atDock();
      yield* this.linkDock(picked);
      this.state = 'idle';
    }
  }
  /** 11-21 北头对接台：在北横通道上等对接台空出来（一次一台）→ 拐进去车头朝北对着输送线端头 → 满箱一个个放上上层（上层排满了就等）→
   *  从下层取空箱 / 齐套箱（takeRet）→ 倒车回拐点 → 往东开出 1.7 m 才放对接台（后面的车不在拐点跟它的转身圆抢） */
  *linkDock(picked: FleetTask[]): Generator<Act, void, unknown> {
    const S = this.sim, C = LINK_CONV!, LC = S.link!, J = C.j, B = (C as unknown as { booth?: { x: number; yIn: number; yOut: number; mid: number; door: number; showerIn: number; showerOut: number } }).booth;
    // 12-02 夜 对接台在洁净区外（过货淋门）：没带满箱、也没订空箱 / 齐套箱的车（回充电位、送完空箱）不专门跑一趟
    if (B && !picked.length && !this.kitRsv && !this.fetchRsv) return;
    yield* this.follow(LOOP_SEG.toDrop, C.wait);
    const t0 = S.now;
    // 先拿货淋门的锁（门里或对接台有车就在等候点等，不占拐点），再拿拐点的锁——顺序固定，回来的车在门里拿拐点不会和等候的车互相等
    if (B && !S.lockBooth(this)) { this.hold = true; yield A.wait(() => S.lockBooth(this)); this.hold = false; }
    if (!S.lockDock(this)) { this.hold = true; yield A.wait(() => S.lockDock(this)); this.hold = false; }
    LC.stat.dockWaitS += S.now - t0;
    const tB = S.now;
    if (B) {
      const V = (C as unknown as { via: Array<[number, number]> }).via;
      this.label = '过货淋门';
      yield A.move([[J[0], J[1]]]);
      yield* this.face(PI / 2);
      yield A.delay(B.door);                                       // 里门开
      yield A.move([[B.x, B.mid]]);
      S.unlockDock(this);                                          // 整车进了货淋室，拐点放给环线上的车
      yield A.delay(B.door + B.showerOut + B.door);                // 里门关 →（出洁净区）→ 外门开
      this.label = picked.length ? '运满箱' : '去取空箱';
      yield A.move([...V, [C.dock.x, C.dock.y]]);
    }
    else yield A.move([[J[0], J[1]], [C.dock.x, C.dock.y]]);
    yield* this.face(PI / 2);
    for (const task of picked) {
      if (!LC.canAdd()) { const t0 = S.now; yield A.wait(() => LC.canAdd()); LC.stat.upWaitS += S.now - t0; }
      yield A.delay(0.9);
      const bi = this.slots.findIndex((s) => s && s.code === task.toteCode), bt = this.slots[bi];
      this.slots[bi] = null;
      LC.add(bt);
      S.moved(bt, 'conveyor:L', task.code);
      S.done(task);
    }
    this.taskCodes = [];
    this.label = '取空箱';
    yield* this.takeRet();
    if (B) {
      const V = (C as unknown as { via: Array<[number, number]> }).via;
      yield* this.shift(V[V.length - 1][0], V[V.length - 1][1], this.speed * 0.6);   // 倒出对接台
      this.label = '过货淋门';
      yield A.move(V.slice(0, -1).reverse());
      yield* this.face(-PI / 2);
      yield A.delay(B.door);                                       // 外门开
      yield A.move([[B.x, B.mid]]);
      yield A.delay(B.door + B.showerIn + B.door);                 // 外门关 → 吹淋 → 里门开
      if (!S.lockDock(this)) { const t1 = S.now; this.hold = true; yield A.wait(() => S.lockDock(this)); this.hold = false; LC.stat.dockWaitS += S.now - t1; }
      this.seg = 0;
      yield A.move([[J[0], J[1]]]);
      S.unlockBooth(this);
      LC.stat.boothN++; LC.stat.boothS += S.now - tB;
      yield A.move([[J[0] + 1.7, J[1]]]);
      S.unlockDock(this);
      return;
    }
    yield* this.shift(J[0], J[1], this.speed * 0.6);
    this.seg = 0;
    yield A.move([[J[0] + 1.7, J[1]]]);
    S.unlockDock(this);
  }
  /** 11-21 从连廊输送线下层端头取箱（先到先取，下层是一条线、只能拿最前面那个）：齐套箱——车上箱数没到 amrTrays 才拿（同 takeEmpty）；
   *  空箱——车上没有空箱就拿一个（顺路多取时按批量）。端头上那个拿不了就不拿 */
  *takeRet(): Generator<Act, void, unknown> {
    const S = this.sim, LC = S.link!, cap = KIT26.amrTrays, kitMax = Math.max(1, cap - 1);
    if (this.kitRsv) { this.kitRsv = false; S.kitRes--; }
    if (this.fetchRsv) { this.fetchRsv = false; S.fetchRes--; }
    while (true) {
      const h = LC.head();
      // 车上没空箱、下层最前面那个离端头不到 1 m（约 2 秒）：等它到了再走
      if (!h && !this.slots.some((s) => s && !s.full) && LC.dn.length && LC.dn[0].s > LC.dnLen - 1.0 && this.load() < KIT26.amrTrays) { yield A.wait(() => !!LC.head()); continue; }
      if (!h) { if (!this.slots.some((s) => s && !s.full)) LC.stat.noEmpty++; break; }
      if (h.kit) { if (this.load() >= cap || this.kits() >= kitMax) break; }
      else {
        const emp = this.slots.filter((s) => s && !s.full).length;
        if (AMR_BATCH.totes > 1 ? emp >= AMR_BATCH.totes || this.load() >= this.capN() : emp > 0 || this.load() >= cap) break;
      }
      yield A.delay(0.9);
      const t = LC.take();
      if (!t) break;
      const k = this.slots.findIndex((s) => !s);
      this.slots[k] = t; S.moved(t, `amr:${this.id}:${k}`);
    }
  }
  /** 在空箱回流架前（取空箱点）：车上没有空箱、还有空位、架上有箱，就拿一个。
   *  11-17 齐套箱先拿：车上的箱数没到 amrTrays 才拿（单托盘车要空车，拿了这一趟专送齐套箱）；两托盘时最多带 1 个齐套箱，留一个位置带空箱。
   *  「还有空位」按行驶中的箱数（amrTrays）算，没有齐套箱时和原来一样 */
  *takeEmpty(): Generator<Act, void, unknown> {
    const S = this.sim, cap = KIT26.amrTrays, kitMax = Math.max(1, cap - 1);
    if (this.kitRsv) { this.kitRsv = false; S.kitRes--; }
    while (S.kitStand.length > S.kitRes && this.load() < cap && this.kits() < kitMax) {
      yield A.delay(0.9);
      if (S.kitStand.length <= S.kitRes) break;
      const kt = S.kitStand.shift(), k = this.slots.findIndex((s) => !s);
      this.slots[k] = kt; this.sim.moved(kt, `amr:${this.id}:${k}`);
    }
    if (AMR_BATCH.totes > 1) {                                            // 11-17 顺路多取：空箱按批量带（下一圈每台注塑机换一个）
      const emp = () => this.slots.filter((s) => s && !s.full).length;
      while (S.stand.length && emp() < AMR_BATCH.totes && this.load() < this.capN()) {
        yield A.delay(0.9);
        const et = S.stand.pop(), s2 = this.slots.findIndex((s) => !s);
        if (et) { this.slots[s2] = et; this.sim.moved(et, `amr:${this.id}:${s2}`); }
      }
      return;
    }
    if (!S.stand.length || this.slots.some((s) => s && !s.full) || this.load() >= cap) return;
    yield A.delay(0.9);
    const et = this.sim.stand.pop(), s2 = this.slots.findIndex((s) => !s);
    if (et) { this.slots[s2] = et; this.sim.moved(et, `amr:${this.id}:${s2}`); }
  }
  /** 11-17 出物流通道北头路过 26栋垂直输送机东面的对接口（DOCK26）：车上有齐套箱就停下放上辊道（上楼）；
   *  对接口上有楼上下来的空箱、车上没有空箱又带得下，就带走（下一圈给注塑机）。都没有就不停。
   *  只在对接口之前调用：26栋车间里（段 5–7）或 28栋 / 连廊（kitRun，绕车间一圈过来） */
  *atDock(): Generator<Act, void, unknown> {
    const S = this.sim;
    // 11-17 顺路多取（AMR_BATCH > 1）时车上本来就带着几个空箱：没到批量就照样带楼上的空箱
    const emp = () => this.slots.filter((s) => s && !s.full).length;
    const take = () => S.dockEmpty.length > 0 && (AMR_BATCH.totes > 1 ? emp() < AMR_BATCH.totes : emp() === 0) && this.load() - this.kits() < this.capN();
    if (!this.kits() && !take()) return;
    this.label = this.kits() ? '放齐套箱' : '取楼上空箱';
    // 11-21 晚 DOCK26_STUB：对接口不在环线上——走到参观通道北头，往西拐过去，办完原路回到北头再接着走环线
    const top = AMR_LOOP[LOOP_SEG.visit + 1];
    if (DOCK26_STUB) {
      // 11-21 岔道是一条进出共用的单车道：一次一台（stubLock）。在参观通道北头往南 2 m 处等（已经在更北边的机台前就原地等），不堵拐点
      if (!(this.seg === LOOP_SEG.visit && this.y > top[1] - 2.0)) yield* this.follow(LOOP_SEG.visit, [top[0], top[1] - 2.0]);
      if (!S.lockStub(this)) { this.hold = true; yield A.wait(() => S.lockStub(this)); this.hold = false; }
      this.seg = LOOP_SEG.visit;
      yield A.move([top, [DOCK26.amrX, DOCK26.amrY]]);
    }
    else yield* this.follow(LOOP_SEG.logi, [DOCK26.amrX, DOCK26.amrY]);
    yield* this.face(DOCK26.rect[0] < DOCK26.amrX ? PI : 0);          // 对接口在车的西边，同机台一样车头对着放
    for (let i = 0; i < this.slots.length; i++) {
      const t = this.slots[i];
      if (!t || !t.kit) continue;
      yield A.delay(0.9);
      this.slots[i] = null; S.kitArrive(t);
    }
    if (take()) {
      yield A.delay(0.9);
      const t = S.dockEmpty.shift(), k = this.slots.findIndex((s) => !s);
      this.slots[k] = t; S.kitStat.upTaken++; S.moved(t, `amr:${this.id}:${k}`);
    }
    // 对接口在物流通道转北横通道的拐点（环线第 8 点）北边 0.2 m：当作已经到了第 8 段，接着往东走
    // 11-21 晚 DOCK26_STUB：原路回到参观通道北头，接着走北横通道往东那一段
    if (DOCK26_STUB) { yield A.move([top]); this.seg = LOOP_SEG.visit + 1; S.unlockStub(this); }
    else this.seg = LOOP_SEG.logi + 1;
  }
  /** 11-17 专跑一趟送齐套箱（单托盘车带着齐套箱不能换满箱，或者没有满箱可运、也没有机台缺空箱）：
   *  绕 26栋车间一圈到对接口放下，带上楼上下来的空箱回 28栋，路过空箱架时照常拿箱 */
  *kitRun(): Generator<Act, void, unknown> {
    this.state = 'busy'; this.label = '送齐套箱';
    this.sim.kitStat.runs++;
    yield* this.atDock();
    if (LINK_CONV) { yield* this.linkDock([]); this.state = 'idle'; return; }   // 11-21 连廊输送线：放完齐套箱去北头对接台取空箱
    this.label = '回空箱架';
    yield* this.follow(LOOP_SEG.toStand, AMR_LOOP[LOOP_SEG.toStand + 1]);
    if (AMR_LANE) yield* this.face(Math.PI / 2);
    yield* this.takeEmpty();
    this.state = 'idle';
  }
  /** 给箱子不够的注塑机送一个空箱（不取满箱）：开到机台缓存架前放下，再回 28栋的空箱架前，路过再拿一个 */
  *refill(cell: SCell): Generator<Act, void, unknown> {
    const g = cell.g;
    this.state = 'busy'; this.label = '送空箱';
    yield* this.follow(laneSeg(g), [g.stop.x, g.stop.y]);
    yield* this.face(g.stop.yaw);
    const ei = this.slots.findIndex((s) => s && !s.full);
    if (ei >= 0 && cell.totes() < 2) {                       // 到了以后要是已经不缺了（别的车换箱时带来了），就不放
      let k = -1;
      yield A.wait(() => (k = cell.buf.findIndex((t, i) => !t && !cell.res[i])) >= 0);
      cell.res[k] = true;
      yield A.delay(0.9);
      const et = this.slots[ei]; this.slots[ei] = null; cell.buf[k] = et; cell.res[k] = false;
      this.sim.upUsed(et);
      this.sim.moved(et, `cell:${g.id}:buf${k}`);
    }
    cell.refill = null;
    yield* this.atDock();
    if (LINK_CONV) { yield* this.linkDock([]); this.state = 'idle'; return; }   // 11-21 连廊输送线：去北头对接台再取一个空箱
    this.label = '回空箱架';
    yield* this.follow(LOOP_SEG.toStand, AMR_LOOP[LOOP_SEG.toStand + 1]);
    if (AMR_LANE) yield* this.face(Math.PI / 2);
    yield* this.takeEmpty();
    this.state = 'idle';
  }
}

// ------------------------------------------------------------ AGV：搬整托的叉车机器人（海康 F4U-1000）
// 11-12 以前是海柔 K1200 潜伏顶升，只把码满的托盘送到出货待发区；现在：码好的托盘上架、货车来了卸货上架 / 下架装车
const FORK_V = 0.4, SLIDE_V = 0.5, FORK_CLR = 0.12; // 货叉升降、叉进退出的速度（假设：官网只给了最大举升 3.0 m、行驶 1.2 m/s）；叉着托盘时比横梁 / 车板 / 地面高出的量
type FgSlot = SimEngine['fg'][number];
interface BedSlot { f: number; s: number; row: number; n: number; res: boolean }
type StageSlot = SimEngine['staging'][number];
/** 叉车的活：OUT 货架 → 车尾；IN 车尾 → 货架（备货位满了才直接上架）；PRE 货架 → 备货位（货车还没到）；LOAD 备货位 → 车尾；
 *  UNLOAD 车尾 → 备货位；PUT 备货位 → 货架；BUILD 码托位 → 货架 */
type PalletJob = { kind: 'OUT'; fg: FgSlot } | { kind: 'IN'; fg: FgSlot; slot: BedSlot } | { kind: 'PRE'; fg: FgSlot; st: StageSlot } | { kind: 'LOAD'; st: StageSlot }
  | { kind: 'UNLOAD'; slot: BedSlot; st: StageSlot } | { kind: 'PUT'; st: StageSlot; fg: FgSlot } | { kind: 'BUILD'; fg: FgSlot; b: SimEngine['build'][number] }
  | { kind: 'LIFT'; fg: FgSlot }   // 11-18 货梯门前（楼上包装车间下来的成品托）→ 叉车通道 → 成品仓 AGV 门 → 货架
  | { kind: 'REL'; hd: HoldSlot; fg: FgSlot };   // 11-19 成品待放行区（已放行）→ 货架
type HoldSlot = SimEngine['hold'][number];
const FG_EAST_X = FG_POS.length ? Math.max(...FG_POS.map((p) => p.ax)) : 0;   // 托盘货架东巷道的中线
const FG_MID_X = FG_POS.length ? (Math.min(...FG_POS.map((p) => p.ax)) + FG_EAST_X) / 2 : 0;   // 西、东两条巷道中间（11-17 按实测外壳重排后两条巷道在 lx 3.06、7.31）
/** 货车路线：累计长度，按走过的距离取位置和车头方向 */
const mkPath = (pts: [number, number][]) => {
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const at = (s: number): [number, number] => {
    s = Math.max(0, Math.min(cum[cum.length - 1], s));
    let i = 1; while (i < cum.length - 1 && cum[i] < s) i++;
    const k = (s - cum[i - 1]) / Math.max(1e-6, cum[i] - cum[i - 1]);
    return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * k, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * k];
  };
  return { len: cum[cum.length - 1], at, yaw: (s: number) => { const a = at(s - 1.5), b = at(s + 1.5); return Math.atan2(b[1] - a[1], b[0] - a[0]); } };
};
const TRUCK_IN = TRUCK ? mkPath(TRUCK.inPath) : null, TRUCK_OUT = TRUCK ? mkPath(TRUCK.outPath) : null;
/** 倒车那一段：从 inPath 的终点直线倒到停车位 */
const TRUCK_BACK = TRUCK ? (() => { const a = TRUCK.inPath[TRUCK.inPath.length - 1], b = TRUCK.park; return { a, len: Math.hypot(b.x - a[0], b.y - a[1]) }; })() : null;
const SHIFT_T = 6; // 车上的托盘整排挪一个位置用的时间（秒，假设）

class AGV extends Robot {
  /** 车上托盘的箱数（0 = 空车）、货叉高度（= 叉着的托盘底面离地） */
  pallet = 0;
  fh = 0;
  /** 所在的车道（一条链）：N 西墙通道（整托区、待命位）—— W 托盘货架西巷道（西南门也从它过去）—— Z 出货装卸区里的横向车道 —— E 东巷道。叉车不出门 */
  reg: 'N' | 'W' | 'Z' | 'E' = 'N';
  loads() { return [] as Array<STote | null>; }
  get lx() { return this.x - WH.ox; }
  get ly() { return this.y - WH.oy; }
  *forkTo(h: number): Generator<Act, void, unknown> {
    const h0 = this.fh, T = Math.abs(h - h0) / FORK_V;
    if (T < 0.01) { this.fh = h; return; }
    let t = 0;
    yield { run: (_a, dt) => { t += dt; const k = Math.min(1, t / T); this.fh = h0 + (h - h0) * k; return k >= 1; } };
  }
  /** 不转向直线平移（叉进、退出货架或车厢），车头方向不变 */
  *slide(lx: number, ly: number): Generator<Act, void, unknown> { yield* this.shift(lx + WH.ox, ly + WH.oy, SLIDE_V); }
  /** 开到 reg 车道上的 (lx, ly)。车道是一条链 N —(jogLy)— W —(横向车道)— Z —— E：从当前车道一节节走到目的车道，再到点上 */
  *go(reg: AGV['reg'], lx: number, ly: number): Generator<Act, void, unknown> {
    const S = SHIP, wx = S.laneX, C = FG_CROSS_LY, chain: Array<AGV['reg']> = ['N', 'W', 'Z', 'E'], pts: [number, number][] = [];
    // 11-18 成品仓中间有一条横通道（ly 23.0–26.45）：西巷道 ↔ 东巷道离它近就走它，不绕到南头出货装卸区。11-19 AGV 门往北挪以后门中线不在横通道正中，改用 FORK.cross
    const MID = FORK ? FORK.cross : null, west = (r: AGV['reg']) => r === 'W' || r === 'N';
    if (MID != null && ((west(this.reg) && reg === 'E') || (this.reg === 'E' && west(reg))) && Math.abs(this.ly - MID) + Math.abs(ly - MID) < Math.abs(this.ly - C) + Math.abs(ly - C)) {
      yield A.move(toW([[this.lx, MID], [reg === 'E' ? FG_EAST_X : wx, MID], [lx, ly]]));
      this.reg = reg;
      return;
    }
    const i = chain.indexOf(this.reg), j = chain.indexOf(reg), d = j > i ? 1 : -1;
    for (let k = i; k !== j; k += d) {
      const lo = Math.min(k, k + d);                        // 这一节连的是 chain[lo] 和 chain[lo + 1]
      if (lo === 0) pts.push(...(d > 0 ? [[S.laneN, S.jogLy], [wx, S.jogLy]] : [[wx, S.jogLy], [S.laneN, S.jogLy]]) as [number, number][]);
      else pts.push(lo === 1 ? [wx, C] : [FG_EAST_X, C]);
    }
    pts.push([lx, reg === 'Z' ? C : ly]);
    yield A.move(toW(pts));
    this.reg = reg;
  }
  /** 备货位上取（take）或放一托：靠楼梯北墙那一排从横向车道朝南叉，门北边那一个从西巷道朝西叉 */
  *stageOp(st: StageSlot, take: boolean): Generator<Act, void, unknown> {
    const S = SHIP, south = st.ly < FG_CROSS_LY;
    if (south) { yield* this.go('Z', st.x, FG_CROSS_LY); yield* this.face(-PI / 2); }
    else { yield* this.go('W', S.laneX, st.ly); yield* this.face(st.x > S.laneX ? 0 : PI); }   // 11-18：巷道东边的备货位朝东叉
    yield* this.forkTo(take ? 0 : FORK_CLR);
    yield* this.slide(st.x, st.ly);
    if (take) { this.pallet = st.n; st.n = 0; st.kind = null; st.loading = false; yield* this.forkTo(FORK_CLR); }
    else { yield* this.forkTo(0); st.n = this.pallet; this.pallet = 0; }
    yield* this.slide(south ? st.x : S.laneX, south ? FG_CROSS_LY : st.ly);
    yield* this.forkTo(this.pallet ? FORK_CLR : 0);
    st.res = false;
  }
  /** 货架托位上取（take）或放一托：开到巷道里正对托位，转向货架，升叉，叉进去，取 / 放，退出来，降叉 */
  *rackOp(p: FgSlot, take: boolean): Generator<Act, void, unknown> {
    yield* this.go(p.ax < FG_MID_X ? 'W' : 'E', p.ax, p.ly);
    yield* this.face(p.dir > 0 ? 0 : PI);
    yield* this.forkTo(take ? p.h : p.h + FORK_CLR);
    yield* this.slide(p.x, p.ly);
    if (take) { this.pallet = p.n; p.n = 0; yield* this.forkTo(p.h + FORK_CLR); }
    else { yield* this.forkTo(p.h); p.n = this.pallet; this.pallet = 0; }
    yield* this.slide(p.ax, p.ly);
    yield* this.forkTo(this.pallet ? FORK_CLR : 0);
    p.res = false;
  }
  /** 货车车尾取（给了 slot）或放一托（slot = null，到了门里再挑车尾的空位）：叉车不出门，在门里朝西正对车尾的托位，
   *  等货车倒到位、车上的托盘挪好，升叉，把货叉伸到车尾，取 / 放，退回来 */
  *truckOp(slot: BedSlot | null): Generator<Act, void, unknown> {
    const T = TRUCK, S = SHIP, c = Math.cos(T.park.yaw), sn = Math.sin(T.park.yaw), take = !!slot;
    if (!slot) {
      yield* this.go('W', S.laneX, T.doorLy);
      yield A.wait(() => { const t = this.sim.truck; if (!t || t.phase !== 'dock' || t.move) return false; slot = t.slots.find((x) => x.row === 0 && !x.n && !x.res); return !!slot; });
      slot.res = true;
    }
    const px = T.park.x + slot.f * c + slot.s * sn - WH.ox, ly = T.park.y + slot.f * sn - slot.s * c - WH.oy;   // 车尾那一排的托位（28栋局部）
    if (take) yield* this.go('W', S.laneX, ly);
    yield A.move(toW([[T.standX, ly]]));
    yield* this.face(PI);
    yield* this.forkTo(take ? T.deck : T.deck + FORK_CLR);
    yield* this.slide(px, ly);
    if (take) { this.pallet = slot.n; slot.n = 0; yield* this.forkTo(T.deck + FORK_CLR); }
    else { yield* this.forkTo(T.deck); slot.n = this.pallet; this.pallet = 0; this.sim.truck.inflight--; }
    yield* this.slide(T.standX, ly);
    yield* this.forkTo(this.pallet ? FORK_CLR : 0);
    yield* this.slide(S.laneX, ly);                         // 倒回西巷道再转向
    slot.res = false;
  }
  /** 11-18 去货梯门前接楼上下来的成品托：东巷道 → 成品仓东墙 AGV 门 → 北主通道西头 → 叉车通道往北 → 货梯门前朝北叉，原路回到东巷道 */
  *liftPick(): Generator<Act, void, unknown> {
    const F = FORK!, dy = (F.door[1] + F.door[3]) / 2, sx = (F.spine[0] + F.spine[2]) / 2, [px, py] = F.lift;
    // 11-19k 北段（spineN）往西错开：南段走到 ly 30.6，斜着接到北段中线
    const nx = F.spineN ? (F.spineN[0] + F.spineN[2]) / 2 : sx, jog: Array<[number, number]> = F.spineN ? [[sx, F.spineN[1] - 0.4], [nx, F.spineN[1] + 0.4]] : [];
    yield* this.go('E', FG_EAST_X, dy);
    yield A.move(toW([[F.door[0], dy], [sx, dy], ...jog, [nx, py - 2.6], [px, py - 1.8]]));
    yield* this.face(PI / 2);
    yield* this.forkTo(0);
    yield* this.slide(px, py);
    this.pallet = TRUCK?.cartons ?? 16; this.sim.liftQ = Math.max(0, this.sim.liftQ - 1); this.sim.liftRes = false;
    yield* this.forkTo(FORK_CLR);
    yield* this.slide(px, py - 1.8);
    yield A.move(toW([[nx, py - 2.6], ...jog.slice().reverse(), [sx, dy], [F.door[0], dy], [FG_EAST_X, dy]]));
    this.reg = 'E';
  }
  /** 11-19 成品待放行区取一托（已放行的）：开到离它近的那条巷道里正对着它，转过去叉进去取，退回巷道 */
  *holdPick(hd: HoldSlot): Generator<Act, void, unknown> {
    yield* this.go(hd.ax < FG_MID_X ? 'W' : 'E', hd.ax, hd.ly);
    yield* this.face(hd.dir > 0 ? 0 : PI);
    yield* this.forkTo(0);
    yield* this.slide(hd.x, hd.ly);
    this.pallet = hd.n; hd.n = 0; hd.rel = false;
    yield* this.forkTo(FORK_CLR);
    yield* this.slide(hd.ax, hd.ly);
    hd.res = false;
  }
  /** 到码托位把码好的一托叉走（从整托区南侧通道朝北叉进去） */
  *buildPick(b: SimEngine['build'][number]): Generator<Act, void, unknown> {
    const S = SHIP;
    yield* this.go('N', S.laneN, S.aisleLy);
    yield A.move(toW([[b.x, S.aisleLy]]));
    yield* this.face(PI / 2);
    yield* this.forkTo(0);
    yield* this.slide(b.x, b.ly);
    this.pallet = S.cartonsPerPallet; b.n -= S.cartonsPerPallet; b.ready = b.n >= S.cartonsPerPallet; b.claimed = false;
    yield* this.forkTo(FORK_CLR);
    yield* this.slide(b.x, S.aisleLy);
    yield A.move(toW([[S.laneN, S.aisleLy]]));
  }
  *main(): Generator<Act, void, unknown> {
    const S = SHIP;
    if (!this.sim.fg.length) { yield* this.mainStaging(); return; }
    while (true) {
      this.state = 'idle'; this.label = this.enabled ? '待命' : '暂停';
      let job: PalletJob | null = null;
      yield A.wait(() => this.enabled && (job = this.sim.palletJob()) != null);
      this.state = 'busy';
      const j = job as PalletJob;
      switch (j.kind) {
        case 'BUILD':
          this.label = '去码托位'; yield* this.buildPick(j.b);
          this.label = '成品托上架'; yield* this.rackOp(j.fg, false);
          this.sim.shipStat.pallets++;
          break;
        case 'OUT':
          this.label = '成品托下架'; yield* this.rackOp(j.fg, true);
          this.label = '送去装车'; yield* this.truckOp(null);
          this.sim.shipStat.fgOut++;
          break;
        case 'PRE':
          this.label = '成品托下架'; yield* this.rackOp(j.fg, true);
          this.label = '放到备货位'; yield* this.stageOp(j.st, false);
          break;
        case 'LOAD':
          this.label = '备货位取托'; yield* this.stageOp(j.st, true);
          this.label = '送去装车'; yield* this.truckOp(null);
          this.sim.shipStat.fgOut++;
          break;
        case 'UNLOAD':
          this.label = '卸车'; yield* this.truckOp(j.slot);
          this.label = '放到备货位'; yield* this.stageOp(j.st, false);
          break;
        case 'LIFT':
          this.label = '去货梯门前接托'; yield* this.liftPick();
          this.label = '成品托上架'; yield* this.rackOp(j.fg, false);
          this.sim.shipStat.fgIn++; this.sim.liftDone.push(j.fg.code);
          break;
        case 'REL':
          this.label = '待放行区取托（已放行）'; yield* this.holdPick(j.hd);
          this.label = '成品托上架'; yield* this.rackOp(j.fg, false);
          this.sim.shipStat.fgIn++; this.sim.holdDone.push(j.fg.code);
          break;
        case 'PUT':
          this.label = '备货位取托'; yield* this.stageOp(j.st, true);
          this.label = '成品托上架'; yield* this.rackOp(j.fg, false);
          this.sim.shipStat.fgIn++;
          break;
        default:
          this.label = '卸车'; yield* this.truckOp(j.slot);
          this.label = '成品托上架'; yield* this.rackOp(j.fg, false);
          this.sim.shipStat.fgIn++;
      }
      if (!this.sim.palletJob(false) && !this.sim.truckWork()) { this.label = '回待命位';   // 货车还有没装 / 没卸完的就在原地等
        yield* this.go('N', S.park.x, S.park.ly); yield* this.face(PI / 2); }
    }
  }
  /** 西区还是机器人货架的版本（WEST_ACR = true）：只把码满的托盘从码托位送到出货待发区 */
  *mainStaging(): Generator<Act, void, unknown> {
    const S = SHIP!, lane = S.laneX, laneN = S.laneN ?? S.laneX, jog = S.jogLy;   // 11-12：北段走西墙通道 laneN，jogLy 以南走托盘货架的巷道 laneX
    const south = (ly: number): [number, number][] => (jog != null && laneN !== lane ? [[laneN, jog], [lane, jog], [lane, ly]] : [[lane, ly]]);
    const north = (ly: number): [number, number][] => (jog != null && laneN !== lane ? [[lane, jog], [laneN, jog], [laneN, ly]] : [[lane, ly]]);
    while (true) {
      this.state = 'idle'; this.label = this.enabled ? '待命' : '暂停';
      let b: SimEngine['build'][number] | undefined, slot: SimEngine['staging'][number] | undefined;
      yield A.wait(() => this.enabled && (b = this.sim.build.find((x) => x.ready && !x.claimed)) != null && (slot = this.sim.staging.find((s) => s.n === 0 && !s.claimed)) != null);
      b!.claimed = true; slot!.claimed = true;
      this.state = 'busy'; this.label = '去码托位';
      yield A.move(toW([[laneN, S.aisleLy], [b!.x, S.aisleLy], [b!.x, b!.ly]]));
      yield A.delay(4);
      this.pallet = S.cartonsPerPallet; this.fh = FORK_CLR; b!.n -= S.cartonsPerPallet; b!.ready = b!.n >= S.cartonsPerPallet; b!.claimed = false;
      this.label = '送成品托';
      yield A.move(toW([[b!.x, S.aisleLy], [laneN, S.aisleLy], ...south(slot!.ly), [slot!.x, slot!.ly]]));
      yield A.delay(4);
      slot!.n = this.pallet; slot!.claimed = false; this.pallet = 0; this.fh = 0; this.sim.shipStat.pallets++; this.sim.checkTruck();
      this.label = '回待命位';
      yield A.move(toW([[lane, slot!.ly], ...north(S.park.ly)]));
    }
  }
}

// ------------------------------------------------------------ ACR：28栋箱式仓储机器人
type Zone = 'N' | 'S' | 'A';
interface Spot { x: number; ly: number; zone: Zone; aisle?: number; slotLy?: number }
interface Trip { kind: 'INBOUND' | 'RETRIEVE' | 'STATION' | 'SUPPLY'; tasks: FleetTask[]; side?: 'A' | 'B'; station?: number }

class ACR extends Robot {
  baskets: Array<STote | null> = [null, null, null];
  car: STote | null = null;
  ch = 0.62;
  zone: Zone = 'N';
  aisle = -1;
  spot: { x: number; ly: number; owner: any } | null = null;
  loads() { return this.baskets; }
  get lx() { return this.x - WH.ox; }
  get ly() { return this.y - WH.oy; }

  /** 11-21 轮流充电：原来电量低于 30 % 才去充、充到 97 %，几台车电量差不多，会同时去充（16 小时仿真里第 9 小时 6 台几乎都在充电或等充电位，
   *  出库停了一个多小时，空箱回流断掉、注塑机等箱）。改成：电量低于 55 % 就可以去充，但同一时间主动去充的只有 1 台（电量最低的那台先去），
   *  低于 40 % 时可以有 2 台，低于 20 % 不管名额；充到 90 % 就回来干活 */
  wantCharge(): boolean {
    if (this.battery < 0.2) return true;
    if (this.battery >= 0.55) return false;
    const others = this.sim.acrs.filter((r) => r !== this);
    const busy = others.filter((r) => r.charging || r.label === '去充电' || r.label === '出充电位').length;
    if (busy >= (this.battery < 0.4 ? 2 : 1)) return false;
    return !others.some((r) => !r.charging && r.label !== '去充电' && r.battery < this.battery - 1e-9);
  }
  *main(): Generator<Act, void, unknown> {
    while (true) {
      if (!this.enabled) { this.state = 'idle'; this.label = '暂停'; yield A.wait(() => this.enabled); }
      if (this.wantCharge()) { yield* this.goCharge(); continue; }
      let trip: Trip | null = this.sim.planTrip(this);
      if (!trip) {
        this.state = 'idle'; this.label = '待命';
        if (!this.spot) {
          const sp = this.sim.idle.find((q) => !q.owner);
          if (sp) { sp.owner = this; this.spot = sp; yield* this.goTo({ x: sp.x, ly: sp.ly, zone: sp.zone }); yield* this.face(sp.face); }
        }
        yield A.wait(() => !this.enabled || this.wantCharge() || (trip = this.sim.planTrip(this)) != null);
        if (!trip) continue;
      }
      if (this.spot) { this.spot.owner = null; this.spot = null; }
      this.state = 'busy';
      this.taskCodes = trip.tasks.map((t) => t.code);
      for (const t of trip.tasks) this.sim.host.onTaskStarted(t.code, this.id);
      if (trip.kind === 'INBOUND') yield* this.runInbound(trip);
      else if (trip.kind === 'RETRIEVE') yield* this.runRetrieve(trip);
      else if (trip.kind === 'SUPPLY') yield* this.runSupply(trip);
      else yield* this.runStation(trip);
      this.taskCodes = [];
      this.state = 'idle';
    }
  }

  // ---- 路线：竖向通道（巷道、工作站、取箱口）↔ 主通道（北 NY、南 SY，靠右行驶）
  // 11-09 方案 C：南主通道只从 AX[SY_FROM] 往东才有，西头巷道只能走北主通道进出，换道也只走通的巷道
  // 11-10：南主通道取消（SY = null、SY_FROM = 巷道数），所有巷道都是尽头式，只走北主通道；下面用到 SY 的分支不会走到
  *goTo(d: Spot): Generator<Act, void, unknown> {
    const northOnly = (a?: number) => a != null && a >= 0 && a < SY_FROM;
    if (this.zone === 'A') {
      if (d.zone === 'A' && d.aisle === this.aisle) { yield A.move(toW([[d.x, this.stopLy(d)]])); return; }
      const lane = d.zone === 'N' || northOnly(this.aisle) || (d.zone === 'A' && northOnly(d.aisle)) ? NY : d.zone === 'S' ? SY
        : (Math.abs(this.ly - SY) + Math.abs(SY - (d.slotLy ?? d.ly)) <= Math.abs(this.ly - NY) + Math.abs(NY - (d.slotLy ?? d.ly)) ? SY : NY);
      const cy = lane + (d.x > this.lx ? -LANE_OFF : LANE_OFF);
      yield A.move(toW([[this.lx, cy]]));
      this.sim.unlockAisle(this.aisle, this);
      this.aisle = -1; this.zone = lane === NY ? 'N' : 'S';
    }
    let lane = this.zone === 'N' ? NY : SY;
    const targetLane = d.zone === 'N' ? NY : d.zone === 'S' ? SY : d.zone === 'A' && northOnly(d.aisle) ? NY : lane;
    if (targetLane !== lane) {
      let t = -1;
      this.label = this.label || '换区';
      yield A.wait(() => (t = this.sim.lockFreeAisleNear((this.lx + d.x) / 2, this)) >= 0);
      const cy1 = lane + (AX[t] > this.lx ? -LANE_OFF : LANE_OFF);
      yield A.move(toW([[this.lx, cy1], [AX[t], cy1]]));
      const cy2 = targetLane + (d.x > AX[t] ? -LANE_OFF : LANE_OFF);
      yield A.move(toW([[AX[t], cy2]]));
      this.sim.unlockAisle(t, this);
      lane = targetLane; this.zone = lane === NY ? 'N' : 'S';
    }
    if (d.zone === 'A') {
      if (Math.abs(this.lx - d.x) > 0.01) { const cy = lane + (d.x > this.lx ? -LANE_OFF : LANE_OFF); yield A.move(toW([[this.lx, cy], [d.x, cy]])); }
      yield A.wait(() => this.sim.lockAisle(d.aisle, this));
      this.zone = 'A'; this.aisle = d.aisle;
      yield A.move(toW([[d.x, this.stopLy(d)]]));
    } else {
      if (Math.abs(this.lx - d.x) > 0.01) { const cy = lane + (d.x > this.lx ? -LANE_OFF : LANE_OFF); yield A.move(toW([[this.lx, cy], [d.x, cy], [d.x, d.ly]])); }
      else yield A.move(toW([[d.x, d.ly]]));
      this.zone = d.zone;
    }
  }
  /** 取箱机构在车头前 0.3 m：按行驶方向算停车位置，让取箱机构对准箱位 */
  stopLy(d: Spot) {
    if (d.slotLy == null) return d.ly;
    const dir = Math.sign(d.slotLy - this.ly) || (Math.cos(this.yaw - PI / 2) >= 0 ? 1 : -1);
    return d.slotLy - 0.3 * dir;
  }
  slotSpot(code: string): Spot {
    const s = parseSlot(code);
    return { x: AX[s.aisle], ly: s.ly, slotLy: s.ly, zone: 'A', aisle: s.aisle };
  }
  *carTo(h: number): Generator<Act, void, unknown> {
    const h0 = this.ch, T = Math.abs(h - h0) / 0.8;
    if (T < 0.01) return;
    let t = 0;
    yield { run: (_a, dt) => { t += dt; const k = Math.min(1, t / T); this.ch = h0 + (h - h0) * k; return k >= 1; } };
  }
  *toBasket(t: STote): Generator<Act, void, unknown> {
    const b = this.baskets.findIndex((x) => !x);
    yield* this.carTo(BH[b]); yield A.delay(0.45);
    this.baskets[b] = t; this.car = null; this.sim.moved(t, `acr:${this.id}:b${b}`);
  }
  *fromBasket(code: string): Generator<Act, STote, unknown> {
    const b = this.baskets.findIndex((x) => x && x.code === code);
    yield* this.carTo(BH[b]); yield A.delay(0.45);
    const t = this.baskets[b]; this.baskets[b] = null; this.car = t; this.sim.moved(t, `acr:${this.id}:car`);
    return t;
  }
  /** 按巷道分组、沿行驶方向排序的放箱或取箱顺序 */
  orderBySlots(tasks: FleetTask[], key: 'from' | 'to') {
    const withSlot = tasks.map((t) => ({ t, s: parseSlot(t[key].slice(5)) }));
    const aisles = [...new Set(withSlot.map((w) => w.s.aisle))].sort((a, b) => Math.abs(AX[a] - this.lx) - Math.abs(AX[b] - this.lx));
    const out: FleetTask[] = [];
    for (const a of aisles) {
      const grp = withSlot.filter((w) => w.s.aisle === a);
      const fromNorth = this.zone === 'N' || (this.zone === 'A' && this.ly > RACK_MID);
      grp.sort((p, q) => (fromNorth ? q.s.ly - p.s.ly : p.s.ly - q.s.ly));
      out.push(...grp.map((w) => w.t));
    }
    return out;
  }
  *putToSlots(tasks: FleetTask[]): Generator<Act, void, unknown> {
    for (const task of this.orderBySlots(tasks, 'to')) {
      const code = task.to.slice(5), s = parseSlot(code);
      this.label = task.type === 'RETURN' ? '余箱回库' : '上架';
      yield* this.goTo(this.slotSpot(code));
      const t = yield* this.fromBasket(task.toteCode);
      yield* this.carTo(s.h); yield A.delay(0.7);
      this.car = null;
      this.sim.moved(t, task.to, task.code);
      this.sim.forget(t.code);
      this.sim.done(task);
    }
  }
  *runInbound(trip: Trip): Generator<Act, void, unknown> {
    const side = trip.side, x = INBOUND.pick[side];
    this.label = '取满箱';
    // 11-10 南主通道取消：取箱口在巷道南头，进这条巷道一直开到头（占着巷道锁）
    yield* this.goTo({ x, ly: INBOUND.dockLy, zone: INBOUND.zone, aisle: INBOUND.aisle?.[side] });
    yield* this.face(INBOUND.face);
    const taken: FleetTask[] = [];
    for (const task of trip.tasks) {
      let w = 0;
      yield { run: (_a, dt) => { w += dt; return this.sim.conv.headIs(side, task.toteCode) || w > 30; } };
      if (!this.sim.conv.headIs(side, task.toteCode)) { this.sim.release(task); continue; }
      yield* this.carTo(INBOUND.h); yield A.delay(0.6);
      const t = this.sim.conv.take(side); this.car = t; this.sim.moved(t, `acr:${this.id}:car`, task.code);
      yield* this.toBasket(t);
      taken.push(task);
    }
    this.sim.convLock[side] = null;
    yield* this.putToSlots(taken);
  }
  *runRetrieve(trip: Trip): Generator<Act, void, unknown> {
    const n = trip.station, ws = WORKSTATIONS[n - 1];
    for (const task of this.orderBySlots(trip.tasks, 'from')) {
      const code = task.from.slice(5), s = parseSlot(code);
      this.label = '出库取箱';
      yield* this.goTo(this.slotSpot(code));
      yield* this.carTo(s.h); yield A.delay(0.7);
      const t: STote = { code: task.toteCode, full: (task as any).toteFill > 0, fill: (task as any).toteFill ?? 1 };
      this.sim.totes.set(t.code, t);
      this.car = t; this.sim.moved(t, `acr:${this.id}:car`, task.code);
      yield* this.toBasket(t);
    }
    this.label = '送工作站';
    yield* this.goTo({ x: ws.laneX, ly: ws.waitLy, zone: ws.zone }); // 在车道里本站南边等（1 号站在北主通道北边等，不压人行横道）
    yield A.wait(() => !this.sim.wsDock[n] || this.sim.wsDock[n] === this);
    this.sim.wsDock[n] = this;
    yield* this.dockAt(ws);
    this.label = '工作站';
    // 11-12 一次停靠既送又收：货架满着（上一趟送来的箱子刚拣完）就先把拣完的箱子收到空背篓里，再放新送来的；走的时候顺路回库 / 送空箱
    const shelf = this.sim.ws[n].shelf, back: FleetTask[] = [];
    const takeBack = function* (this: ACR, bt: FleetTask): Generator<Act, void, unknown> {
      const p2 = shelf.findIndex((x) => x && x.code === bt.toteCode);
      yield* this.carTo(ws.shelfH); yield A.delay(0.6);
      const ot = shelf[p2]; shelf[p2] = null;
      this.car = ot; this.sim.moved(ot, `acr:${this.id}:car`, bt.code);
      yield* this.toBasket(ot);
      back.push(bt); this.taskCodes.push(bt.code); this.sim.host.onTaskStarted(bt.code, this.id);
    }.bind(this);
    for (const task of trip.tasks) {
      let pos = -1;
      for (;;) {
        let bt: FleetTask | null = null;
        yield A.wait(() => (pos = shelf.findIndex((x) => !x)) >= 0 || (this.baskets.some((b) => !b) && (bt = this.sim.claimReturnAt(n, this)) != null));
        if (pos >= 0) break;
        yield* takeBack(bt);
      }
      const t = yield* this.fromBasket(task.toteCode);
      yield* this.carTo(ws.shelfH); yield A.delay(0.6);
      this.car = null; t.atShelfT = this.sim.now; t.autoAsked = false;
      this.sim.ws[n].shelf[pos] = t;
      this.sim.moved(t, `station:${n}:${pos}`, task.code);
      this.sim.done(task);
    }
    for (let bt: FleetTask | null; this.baskets.some((b) => !b) && (bt = this.sim.claimReturnAt(n, this)) != null;) yield* takeBack(bt);
    yield* this.undock(ws);
    this.sim.wsDock[n] = null;
    this.sim.wsIncoming[n] = Math.max(0, this.sim.wsIncoming[n] - trip.tasks.length);
    if (back.length) {
      yield* this.putToSlots(back.filter((t) => t.to.startsWith('slot:')));
      const toStand = back.filter((t) => t.to === 'stand');
      if (toStand.length) yield* this.dropAtStand(toStand);
    }
  }
  /** 工作站停靠（11-07 工作站竖排）：沿西边车道开到本站那一排，横移进停靠位，车头朝货架 */
  *dockAt(ws: typeof WORKSTATIONS[number]): Generator<Act, void, unknown> {
    yield* this.goTo({ x: ws.laneX, ly: ws.dockLy, zone: ws.zone });
    yield A.move(toW([[ws.x, ws.dockLy]]));
    yield* this.face(ws.face);
  }
  /** 离开工作站：先退回车道，再走（不从别的工作站停靠位穿过） */
  *undock(ws: typeof WORKSTATIONS[number]): Generator<Act, void, unknown> {
    yield A.move(toW([[ws.laneX, ws.dockLy]]));
  }
  *runStation(trip: Trip): Generator<Act, void, unknown> {
    const n = trip.station, ws = WORKSTATIONS[n - 1];
    this.label = '工作站收箱';
    yield* this.dockAt(ws);
    for (const task of trip.tasks) {
      const pos = this.sim.ws[n].shelf.findIndex((x) => x && x.code === task.toteCode);
      if (pos < 0) { this.sim.fail(task, '工作站上没有这个箱子'); continue; }
      yield* this.carTo(ws.shelfH); yield A.delay(0.6);
      const t = this.sim.ws[n].shelf[pos]; this.sim.ws[n].shelf[pos] = null;
      this.car = t; this.sim.moved(t, `acr:${this.id}:car`, task.code);
      yield* this.toBasket(t);
    }
    yield* this.undock(ws);
    this.sim.wsDock[n] = null;
    const toSlots = trip.tasks.filter((t) => t.to.startsWith('slot:'));
    const toStand = trip.tasks.filter((t) => t.to === 'stand');
    yield* this.putToSlots(toSlots);
    if (toStand.length) yield* this.dropAtStand(toStand);
  }
  /** 空箱补给：从货架取存着的空箱，送到空箱回流架 */
  *runSupply(trip: Trip): Generator<Act, void, unknown> {
    for (const task of this.orderBySlots(trip.tasks, 'from')) {
      const code = task.from.slice(5), s = parseSlot(code);
      this.label = '取空箱补给';
      yield* this.goTo(this.slotSpot(code));
      yield* this.carTo(s.h); yield A.delay(0.7);
      const t: STote = { code: task.toteCode, full: false, fill: 0 };
      this.sim.totes.set(t.code, t);
      this.car = t; this.sim.moved(t, `acr:${this.id}:car`, task.code);
      yield* this.toBasket(t);
    }
    yield* this.dropAtStand(trip.tasks);
  }
  *dropAtStand(tasks: FleetTask[]): Generator<Act, void, unknown> {
    this.label = '送空箱';
    if (STAND.zone === 'A') {
      // 11-10：空箱回流架在巷道南头，进了这条巷道（巷道锁只给一台）就是排到了
      yield* this.goTo({ x: STAND.x, ly: STAND.dockLy, zone: 'A', aisle: STAND.aisle });
      this.sim.standLock = this;
    } else {
      yield* this.goTo({ x: STAND.x, ly: STAND.dockLy + (STAND.zone === 'S' ? 1.6 : -1.6), zone: STAND.zone }); // 在主通道一侧等
      yield A.wait(() => !this.sim.standLock || this.sim.standLock === this);
      this.sim.standLock = this;
      yield* this.goTo({ x: STAND.x, ly: STAND.dockLy, zone: STAND.zone });
    }
    yield* this.face(STAND.face);
    for (const task of tasks) {
      yield A.wait(() => this.sim.stand.length + this.sim.kitStand.length < STAND.cap);   // 11-17 齐套箱和空箱共用回流架的位置
      const t = yield* this.fromBasket(task.toteCode);
      yield* this.carTo(STAND.h + 0.26 * this.sim.stand.length); yield A.delay(0.6);
      this.car = null;
      if (t.kit) this.sim.kitStand.push(t);                                  // 11-17 齐套箱照样满着，等 AMR 回程带去 26栋
      else { t.full = false; t.fill = 0; this.sim.stand.push(t); }
      this.sim.moved(t, 'stand', task.code); this.sim.done(task);
    }
    this.sim.standLock = null;
  }
  *goCharge(): Generator<Act, void, unknown> {
    if (this.spot) { this.spot.owner = null; this.spot = null; }
    this.label = '去充电';
    let ch: typeof CHARGERS[number] = null;
    yield A.wait(() => (ch = CHARGERS.find((c) => !this.sim.chargerLock[c.id])) != null);
    this.sim.chargerLock[ch.id] = this;
    this.sim.alarm('info', this.id, `${this.id} 电量 ${Math.round(this.battery * 100)}%，去充电`, `chg:${this.id}`);
    if (ch.via != null) {
      // 11-19c 充电位在叉车通道西边、车头朝西：沿通道中线开到本位正东，原地转向朝西，直着开进去；充完不转身，原路倒出来
      yield* this.goTo({ x: ch.via, ly: ch.dockLy, zone: ch.zone });
      yield* this.face(ch.face);
      yield* this.shift(ch.x + WH.ox, ch.dockLy + WH.oy, 0.6);
    } else {
      yield* this.goTo({ x: ch.x, ly: ch.dockLy, zone: ch.zone });
      yield* this.face(ch.face);
    }
    this.label = '充电'; this.charging = true;
    yield A.wait(() => this.battery >= 0.9 || !this.enabled);   // 11-21 轮流充电：充到 90 %（原 97 %）
    this.charging = false;
    if (ch.via != null) { this.label = '出充电位'; yield* this.shift(ch.via + WH.ox, ch.dockLy + WH.oy, 0.6); }
    this.sim.chargerLock[ch.id] = null;
  }
}

// ============================================================ 注塑单元
class SCell extends Actor {
  box: STote | null = null;
  buf: Array<STote | null> = [null, null];
  res = [false, false];
  state = 'run';
  pending = 0;
  cycle = rnd(30, 40);
  shotAt = -1;
  flash: string | null = null;
  flashT = 0;
  claimed: AMR | null = null;
  /** 正去给这台机补空箱的 AMR */
  refill: AMR | null = null;
  /** 这台机手上的箱子数（装箱位 + 缓存位）。正常是 2 个：一个在装、一个空箱或满箱在缓存位 */
  totes() { return (this.box ? 1 : 0) + this.buf.filter(Boolean).length; }
  constructor(public sim: SimEngine, public g: CellGeo) { super(); }
  *main(): Generator<Act, void, unknown> {
    while (true) {
      if (!this.box) {
        this.state = 'wait'; let i = -1;
        yield A.wait(() => (i = this.buf.findIndex((t, k) => t && !t.full && !this.res[k])) >= 0);
        this.res[i] = true; yield A.delay(0.8);
        const t = this.buf[i]; this.buf[i] = null; this.res[i] = false;
        this.box = t; t.fill = 0; this.sim.moved(t, `cell:${this.g.id}:box`);
      }
      this.state = 'run';
      while (this.box.fill + this.pending / SHOTS_PER_TOTE < 0.999) { yield A.delay(this.cycle - SHOT); yield* this.shot(); }
      yield A.wait(() => this.pending === 0);
      let j = -1; this.state = 'full';
      yield A.wait(() => (j = this.buf.findIndex((t, k) => !t && !this.res[k])) >= 0);
      this.state = 'run'; this.res[j] = true; yield A.delay(0.8);
      const t = this.box; this.box = null; t.full = true; t.fill = 1; this.buf[j] = t; this.res[j] = false;
      this.sim.moved(t, `cell:${this.g.id}:buf${j}`);
      this.sim.host.onToteFull(this.g.id, t.code);
    }
  }
  *shot(): Generator<Act, void, unknown> {
    this.shotAt = this.sim.now;
    yield A.delay(3.1);
    this.pending++;
    this.sim.parts.push({ cell: this, flashAt: this.sim.now + 2.5, doneAt: this.sim.now + 5.5, ng: rand() < 0.03, flashed: false });
    yield A.delay(SHOT - 3.1);
  }
}

// ============================================================ 入库输送线
class Conveyor {
  A: Array<STote & { cx: number }> = [];
  B: Array<STote & { cx: number }> = [];
  fullSince = -1;
  /** 取箱口前第 i 个箱子的位置：后面的箱子排在取箱口靠放箱点的那一边（11-11 电房恢复后放箱点在西头，两个口的箱子都排在口的西边） */
  target(side: 'A' | 'B', i: number) { const p = INBOUND.pick[side]; return p + (INBOUND.drop < p ? -0.5 : 0.5) * i; }
  canAdd() { return (this.A.length < INBOUND.capA || this.B.length < INBOUND.capB) && ![...this.A, ...this.B].some((t) => Math.abs(t.cx - INBOUND.drop) < 0.45); }
  add(t: STote): 'A' | 'B' {
    const side: 'A' | 'B' = this.A.length < INBOUND.capA && this.A.length <= this.B.length - 1 ? 'A' : this.B.length < INBOUND.capB ? 'B' : 'A';
    this[side].push(Object.assign(t, { cx: INBOUND.drop }));
    return side;
  }
  headIs(side: 'A' | 'B', code: string) { const q = this[side]; return q.length > 0 && q[0].code === code && Math.abs(q[0].cx - INBOUND.pick[side]) < 0.03; }
  take(side: 'A' | 'B') { return this[side].shift(); }
  update(dt: number) {
    for (const side of ['A', 'B'] as const) this[side].forEach((t, i) => {
      const tg = this.target(side, i), d = tg - t.cx, st = 0.6 * dt;
      t.cx += Math.abs(d) <= st ? d : Math.sign(d) * st;
    });
  }
}

// ============================================================ 11-21 连廊双层输送线（layout LINK_CONV）
type LTote = STote & { s: number };
class LinkConv {
  /** 上层满箱：s = 离 26栋 端头走了多远（0 → len，到头转进入库输送线）；up[0] 走在最前面 */
  up: LTote[] = [];
  /** 下层空箱 / 齐套箱：s = 离空箱口走了多远（0 → lin 是入库线下层往西，lin → lin + len 是连廊下层往南到 26栋 端头）；dn[0] 走在最前面 */
  dn: LTote[] = [];
  /** 累计：上层进 / 出箱数、下层进箱数、两层最多同时几箱；上层到头、入库线满着等转进去的时间；AMR 等对接台、等上层空位的时间；AMR 到对接台车上没空箱、端头也没有的次数 */
  stat = { upIn: 0, upOut: 0, dnIn: 0, maxUp: 0, maxDn: 0, mergeWaitS: 0, dockWaitS: 0, upWaitS: 0, noEmpty: 0, boothN: 0, boothS: 0 };   // 12-02 夜 boothN / boothS = AMR 去对接台的趟数、占着货淋门（连对接台）的总秒数
  constructor(public C: NonNullable<typeof LINK_CONV>) {}
  get dnLen() { return this.C.lin + this.C.len; }
  canAdd() { return this.up.length < this.C.capUp && !this.up.some((t) => t.s < this.C.pitch - 1e-6); }
  add(t: STote) { this.up.push(Object.assign(t, { s: 0 })); this.stat.upIn++; }
  /** 下层到了 26栋 端头的那个箱子（没有返回 null） */
  head() { const h = this.dn[0]; return h && h.s >= this.dnLen - 0.01 ? h : null; }
  take() { const h = this.head(); if (h) this.dn.shift(); return h; }
  /** 下层（含还在空箱口等着上线的）齐套箱数、下层空箱数 */
  kits(S: SimEngine) { return this.dn.filter((t) => t.kit).length + S.kitStand.length; }
  empties() { return this.dn.filter((t) => !t.kit).length; }
  update(dt: number, S: SimEngine) {
    const C = this.C, st = C.v * dt;
    this.up.forEach((t, i) => { const tg = C.len - i * C.pitch; if (t.s < tg) t.s = Math.min(tg, t.s + st); });
    const h = this.up[0];
    if (h && h.s >= C.len - 1e-6) {
      if (S.conv.canAdd()) { this.up.shift(); const side = S.conv.add(h); S.moved(h, `conveyor:${side}`); this.stat.upOut++; }
      else this.stat.mergeWaitS += dt;
    }
    // 下层进箱：空箱口上等着的齐套箱先上，再上空箱（仓储机器人放到空箱口的，还记在 stand / kitStand 里）
    if (this.dn.length < C.capDn && !this.dn.some((t) => t.s < C.pitch - 1e-6)) {
      const t = S.kitStand.shift() ?? S.stand.shift();
      if (t) { this.dn.push(Object.assign(t, { s: 0 })); this.stat.dnIn++; }
    }
    const L2 = this.dnLen;
    this.dn.forEach((t, i) => { const tg = L2 - i * C.pitch; if (t.s < tg) t.s = Math.min(tg, t.s + st); });
    this.stat.maxUp = Math.max(this.stat.maxUp, this.up.length); this.stat.maxDn = Math.max(this.stat.maxDn, this.dn.length);
  }
  /** 三维显示：上层箱子都画；下层只画连廊那一段（入库线下层那一段在机架里面） */
  view() {
    const C = this.C, out: Array<{ code: string; full: boolean; fill: number; x: number; y: number; z: number; up: boolean }> = [];
    const zc = (y: number, lo: number, hi: number) => (y > C.hi.y0 + C.hi.lift / 2 && y < C.hi.y1 - C.hi.lift / 2 ? hi : lo);   // 12-03「这里做抬高式的运输，2m高，不要遮挡过道」：架高那一段箱子画在高位
    for (const t of this.up) out.push({ code: t.code, full: t.full, fill: +t.fill.toFixed(2), x: C.x, y: +(C.y26 + t.s).toFixed(3), z: zc(C.y26 + t.s, C.hUp, C.hi.up), up: true });
    for (const t of this.dn) if (t.s >= C.lin) out.push({ code: t.code, full: t.full, fill: +t.fill.toFixed(2), x: C.x, y: +(C.y28 - (t.s - C.lin)).toFixed(3), z: zc(C.y28 - (t.s - C.lin), C.hDn, C.hi.dn), up: false });
    return out;
  }
}

// ============================================================ 仿真主体
export class SimEngine implements FleetAdapter {
  readonly name = 'sim';
  private log = new Logger('SimEngine');
  host: FleetHost;
  now = 0;
  speed = 1;
  bots: Robot[] = [];
  amrs: AMR[] = [];
  acrs: ACR[] = [];
  agvs: AGV[] = [];
  /** 仓储机器人台数（仿真对比时可以在 start 之前改） */
  static acrCount = ACR_COUNT;
  /** 11-17 28栋 AMR 间（LINK_LOCK）一次一台；false = 完全不加锁（只用于对比），仿真对比时在 start 之前改 */
  static linkLock = true;
  /** 无人版成品出货：码托位（n = 已码箱数）、出货待发位（n = 托上的箱数，0 = 空）、累计、装车时刻 */
  build = (SHIP?.build ?? []).map((b) => ({ ...b, n: 0, ready: false, claimed: false }));
  /** 备货位（出货待发位）：n = 托上的箱数（0 = 空）；res = 叉车已经占了；kind = 这一托是等装车的（out）还是卸下来等上架的（in）；loading = 正被叉去装车 */
  staging = (SHIP?.staging ?? []).map((s) => ({ ...s, n: 0, claimed: false, res: false, kind: null as 'in' | 'out' | null, loading: false }));
  shipStat = { cartons: 0, pallets: 0, trucks: 0, fgIn: 0, fgOut: 0 };
  truckAt = -1;
  /** 成品托盘货架的托位（n = 托上的箱数，0 = 空；res = 叉车已经占了）。开局约六成有货（固定花样，不用随机数） */
  fg = FG_POS.map((p, i) => ({ ...p, n: (i * 37 + 11) % 100 < 62 ? TRUCK?.cartons ?? 16 : 0, res: false }));
  /** 货车：正在场的一辆（s = 沿路线走过的距离，slots = 车上的托位，n = 这一车要装 / 卸的托数，move = 车上的托盘正在整排挪：dir 1 往里、-1 往车尾，k 进度）、排队的车 */
  truck: { kind: 'in' | 'out'; phase: 'in' | 'dock' | 'out'; s: number; wait: number; n: number; slots: BedSlot[]; move: { dir: 1 | -1; k: number } | null; inflight: number } | null = null;   // inflight = 已经下架、还没放到车上的托数
  truckQ: Array<{ kind: 'in' | 'out'; n: number }> = [];
  /** 11-18 货梯门前等叉车来接的成品托数、有没有叉车已经在去的路上、接走上架后放到了哪个托位（演示看结果用） */
  liftQ = 0;
  liftRes = false;
  liftDone: string[] = [];
  /** 11-19 成品待放行区（成品仓南头 2 托）：n = 箱数（0 = 空），rel = 品质已放行，res = 叉车已经在来取的路上；holdDone = 放行后上架到了哪个托位 */
  hold = HOLD_POS.map((p) => ({ ...p, n: 0, rel: false, res: false }));
  holdDone: string[] = [];
  cells: SCell[] = [];
  cellById = new Map<string, SCell>();
  parts: Array<{ cell: SCell; flashAt: number; doneAt: number; ng: boolean; flashed: boolean }> = [];
  conv = new Conveyor();
  /** 11-21 连廊双层输送线（没有时 null）、26栋 对接台（一次一台 AMR）、为对接台上的空箱出车位的车数 */
  link = LINK_CONV ? new LinkConv(LINK_CONV) : null;
  dockLock: Robot | null = null;
  fetchRes = 0;
  lockDock(r: Robot) { if (!this.dockLock || this.dockLock === r) { this.dockLock = r; return true; } return false; }
  /** 12-02 夜 货淋门 + 北头物流区 + 对接台一把锁：一次一台车出去放箱、回来（北头物流区窄，出去和回来的车不能错车） */
  boothLock: Robot | null = null;
  lockBooth(r: Robot) { if (!this.boothLock || this.boothLock === r) { this.boothLock = r; return true; } return false; }
  unlockBooth(r: Robot) { if (this.boothLock === r) this.boothLock = null; }
  unlockDock(r: Robot) { if (this.dockLock === r) this.dockLock = null; }
  /** 11-21 26栋 垂直输送机对接口那条岔道（参观通道北头往西 3.2 m，进出共用）：一次一台 */
  stubLock: Robot | null = null;
  lockStub(r: Robot) { if (!this.stubLock || this.stubLock === r) { this.stubLock = r; return true; } return false; }
  unlockStub(r: Robot) { if (this.stubLock === r) this.stubLock = null; }
  /** 11-21 26栋 东南角充电位那一段东侧通道：进、出车位一次一台 */
  bayLock: Robot | null = null;
  lockBay(r: Robot) { if (!this.bayLock || this.bayLock === r) { this.bayLock = r; return true; } return false; }
  unlockBay(r: Robot) { if (this.bayLock === r) this.bayLock = null; }
  convLock: Record<'A' | 'B', Robot | null> = { A: null, B: null };
  stand: STote[] = [];
  standLock: Robot | null = null;
  /** 11-17 齐套箱：回流架上等 AMR 的（和空箱共用 STAND.cap 个位置）、已有 AMR 为它出车位的个数 */
  kitStand: STote[] = [];
  kitRes = 0;
  /** 26栋对接口上楼上下来的空箱（最多 KIT26.dockCap 个）；还在楼上的（at = 下来的时刻，按送达顺序） */
  dockEmpty: STote[] = [];
  upQ: Array<{ t: STote; at: number }> = [];
  /** 齐套箱累计：装好、送到对接口、AMR 专跑的趟数；楼上下来的空箱、被 AMR 带走的、给到注塑机的 */
  kitStat = { made: 0, delivered: 0, runs: 0, upDown: 0, upTaken: 0, upUsed: 0 };
  ws: Record<number, { shelf: Array<STote | null> }> = {};
  wsDock: Record<number, Robot | null> = {};
  wsIncoming: Record<number, number> = {};
  stationAuto: Record<number, boolean> = {};
  chargerLock: Record<number, Robot | null> = {};
  aisleLock: Array<Robot | null> = AX.map(() => null);
  queue: Array<AMR | null> = AMR_QUEUE.map(() => null);
  idle = IDLE.map((p) => ({ ...p, owner: null as any }));
  doors = DOORS.map((d) => ({ ...d, o: 0 }));
  totes = new Map<string, STote>();
  /** 已提交、还没被领取的任务；领取后移到 claimed */
  queued = new Map<string, FleetTask>();
  claimed = new Map<string, string>();
  private timer: NodeJS.Timeout = null;
  private last = 0;
  private alarmed = new Map<string, number>();

  attach(host: FleetHost) { this.host = host; }

  start(init: FleetInit) {
    this.speed = init.speed || 1;
    for (const ws of WORKSTATIONS) { this.ws[ws.id] = { shelf: [null, null] }; this.wsDock[ws.id] = null; this.wsIncoming[ws.id] = 0; this.stationAuto[ws.id] = init.stationAuto[ws.id] ?? true; }
    for (const c of CHARGERS) this.chargerLock[c.id] = null;
    for (const g of allCells()) { const c = new SCell(this, g); this.cells.push(c); this.cellById.set(g.id, c); }
    // AMR：前 4 台在排队位，其余停在空箱回流架旁
    for (let i = 0; i < AMR_COUNT; i++) {
      const q = AMR_QUEUE[i], at = q ?? { x: AMR_LOOP[LOOP_SEG.afterStand][0], y: AMR_LOOP[LOOP_SEG.afterStand][1] };
      const r = new AMR(this, `AMR-${i + 1}`, 'AMR', at.x, at.y, q ? q.yaw ?? PI : PI / 2);
      if (q) { r.seg = q.seg ?? LOOP_SEG.queue; r.idleAt = i; this.takeQueue(r, i); }
      this.amrs.push(r);
    }
    // 仓储机器人：先占待命位，多出来的停充电位，再多的停在北区最东一条巷道里（11-10 16:50：原来停的那条现在是 R5 / R6 之间的货架巷道）
    const extra = [...CHARGERS.map((c) => ({ x: c.x, ly: c.dockLy, zone: c.zone, face: c.face })), ...Array.from({ length: 6 }, (_, i) => ({ x: AX[AX.length - 1], ly: NY + 4 + 2.2 * i, zone: 'N' as Zone, face: PI / 2 }))];
    for (let i = 0; i < Math.min(SimEngine.acrCount, this.idle.length + extra.length); i++) {
      const s = this.idle[i], e = s ?? extra[i - this.idle.length];
      const r = new ACR(this, `ACR-${i + 1}`, 'ACR', e.x + WH.ox, e.ly + WH.oy, e.face); r.zone = e.zone;
      if (s) { s.owner = r; r.spot = s; }
      this.acrs.push(r);
    }
    if (SHIP) this.agvs.push(new AGV(this, 'AGV-1', 'AGV', SHIP.park.x + WH.ox, SHIP.park.ly + WH.oy, PI / 2));
    this.bots = [...this.amrs, ...this.acrs, ...this.agvs];
    for (const r of this.bots) r.enabled = init.robotsEnabled[r.id] ?? true;
    // 按数据库里的位置摆放周转箱
    const convInit: Array<{ t: STote; side: 'A' | 'B' }> = [];
    for (const it of init.totes) {
      const t: STote = { code: it.code, full: it.full, fill: it.fill };
      const [kind, a, b] = it.ref.split(':');
      if (kind === 'cell') {
        const c = this.cellById.get(a); if (!c) continue;
        if (b === 'box' && !c.box) c.box = t;
        else { const i = b === 'buf1' ? 1 : 0; if (!c.buf[i]) c.buf[i] = t; else if (!c.buf[1 - i]) c.buf[1 - i] = t; else continue; }
      } else if (kind === 'conveyor' && a === 'L' && this.link) { if (this.link.up.length >= this.link.C.capUp) continue; this.link.up.push(Object.assign(t, { s: 0 })); }   // 11-21 连廊输送线上层（开局都从端头开始走）
      else if (kind === 'conveyor') convInit.push({ t, side: a === 'A' ? 'A' : 'B' });
      else if (kind === 'stand') {
        if (this.stand.length < STAND.cap) this.stand.push(t);
        else if (this.link && this.link.dn.length < this.link.C.capDn) this.link.dn.push(Object.assign(t, { s: Math.max(0, this.link.dnLen - this.link.dn.length * this.link.C.pitch) }));   // 11-21 回流里多出来的放在连廊输送线下层
        else continue;
      }
      else if (kind === 'station') { const n = +a, p = +b || 0; if (this.ws[n] && !this.ws[n].shelf[p]) { t.atShelfT = 0; this.ws[n].shelf[p] = t; } else continue; }
      else if (kind === 'amr') { const r = this.amrs.find((x) => x.id === a); const i = +b || 0; if (r && !r.slots[i]) r.slots[i] = t; else continue; }
      else continue;
      this.totes.set(t.code, t);
    }
    for (const { t, side } of convInit) {
      const q = this.conv[side];
      if (q.length >= (side === 'A' ? INBOUND.capA : INBOUND.capB)) continue;
      q.push(Object.assign(t, { cx: this.conv.target(side, q.length) }));
    }
    for (const c of this.cells) {
      if (!c.box) { const i = c.buf.findIndex((x) => x && !x.full); if (i >= 0) { c.box = c.buf[i]; c.buf[i] = null; c.box.fill = 0; } }
      if (c.box && c.box.fill > 0.95) c.box.fill = 0.9;
      c.boot();
    }
    for (const r of this.bots) r.boot();
    for (const t of init.tasks) this.submit(t);
    this.last = Date.now();
    this.timer = setInterval(() => this.tick(), 100);
    this.log.log(`仿真启动：${this.cells.length} 台注塑机，${this.amrs.length} 台 AMR，${this.acrs.length} 台仓储机器人，${init.tasks.length} 个待执行任务`);
  }

  stop() { if (this.timer) clearInterval(this.timer); }

  private tick() {
    const nowMs = Date.now();
    let sim = Math.min(1.0, (nowMs - this.last) / 1000) * this.speed;
    this.last = nowMs;
    while (sim > 1e-6) { const d = Math.min(0.1, sim); this.step(d); sim -= d; }
  }

  step(dt: number) {
    this.now += dt;
    for (const c of this.cells) {
      c.step(dt);
      if (c.flashT > 0) { c.flashT -= dt; if (c.flashT <= 0) c.flash = null; }
    }
    for (let i = this.parts.length - 1; i >= 0; i--) {
      const p = this.parts[i];
      if (!p.flashed && this.now >= p.flashAt) { p.flashed = true; p.cell.flash = p.ng ? 'ng' : 'ok'; p.cell.flashT = 0.5; this.host.onShot(p.cell.g.id, p.ng); }
      if (this.now >= p.doneAt) {
        this.parts.splice(i, 1); p.cell.pending--;
        if (!p.ng && p.cell.box) p.cell.box.fill = Math.min(1, p.cell.box.fill + 1 / SHOTS_PER_TOTE);
      }
    }
    for (const r of this.bots) {
      r.moved = false;
      r.step(dt);
      if (r.state === 'busy' || r.moved) r.runSeconds += dt;
      // 电池：行驶约 6 小时耗尽，待机缓慢耗电，充电 10%→95% 约 1.6 小时（示意，以厂家参数为准）
      r.battery = Math.max(0.05, Math.min(1, r.battery + (r.charging ? 0.00015 : r.moved ? -0.000046 : -0.00001) * dt));
      if (r.battery < 0.2 && !r.charging) this.alarm('warn', r.id, `${r.id} 电量低于 20%`, `bat:${r.id}`);
    }
    // 11-17 楼上用完的齐套箱变空箱，从垂直输送机下来到对接口（对接口放满了先在楼上存着）
    while (this.upQ.length && this.upQ[0].at <= this.now && this.dockEmpty.length < KIT26.dockCap) {
      const { t } = this.upQ.shift();
      this.dockEmpty.push(t); this.kitStat.upDown++; this.moved(t, 'dock26');
    }
    this.conv.update(dt);
    if (this.link) this.link.update(dt, this);
    if (!this.conv.canAdd()) { if (this.conv.fullSince < 0) this.conv.fullSince = this.now; else if (this.now - this.conv.fullSince > 60) this.alarm('warn', '入库口', '入库输送线已满超过 60 秒，AMR 在排队', 'conv-full'); }
    else this.conv.fullSince = -1;
    for (const d of this.doors) {
      const near = this.amrs.some((m) => Math.abs(m.x - d.x) < 3 && Math.abs(m.y - d.y) < 4.2);
      d.o = LINK_CONV ? 1 : Math.max(0, Math.min(1, d.o + (near ? 1.4 : -0.9) * dt));   // 11-21 连廊输送线：两头门洞常开（防火卷帘平时收着）
    }
    // 仿真操作员：自动模式下，箱子到工作站 8 秒后确认拣选
    for (const ws of WORKSTATIONS) {
      if (!this.stationAuto[ws.id]) continue;
      for (const t of this.ws[ws.id].shelf) {
        if (t && !t.autoAsked && this.now - (t.atShelfT ?? 0) > 8) { t.autoAsked = true; this.host.onStationAuto(ws.id, t.code); this.shipCarton(ws.id); }
      }
    }
    if (TRUCK) this.stepTruck(dt);
    // 无人版：出货待发区攒够一车，2 分钟后装车清空
    if (this.truckAt >= 0 && this.now >= this.truckAt) { for (const s of this.staging) if (!s.claimed) s.n = 0; this.truckAt = -1; this.shipStat.trucks++; }
  }
  /** 出货码托站确认一箱：码到本站的托盘上，码满一托等 AGV 来取 */
  /** 人把一箱放到工作站货架上等机器人来取（来料、包材、成品在上架站入库）；货架没空位（含正往这送的箱子）返回 false */
  feedStation(n: number, code: string, fill: number) {
    const w = this.ws[n];
    if (!w || 2 - w.shelf.filter(Boolean).length - (this.wsIncoming[n] ?? 0) <= 0) return false;
    const pos = w.shelf.findIndex((x) => !x);
    const t: STote = { code, full: fill > 0, fill, autoAsked: true, atShelfT: this.now }; // autoAsked：这箱是要上架的，仿真操作员不去拣它
    this.totes.set(code, t); w.shelf[pos] = t;
    this.host.onToteMoved(code, `station:${n}:${pos}`);
    return true;
  }
  /** 11-17 齐套站（KIT26.station）装好一个去 26栋 的齐套箱，放到本站货架上等仓储机器人送去空箱回流架
   *  （WMS 另下一条 EMPTY_RETURN 任务，终点 stand；回流架上按齐套箱处理，不倒空）。货架没有空位返回 -1，否则返回箱位。
   *  空位同 feedStation 要扣掉正往这台站送的箱子：不扣的话，停靠的机器人刚收走一个齐套箱腾出位置，又被新的齐套箱占上，背篓满了就卡死 */
  feedKit(n: number, code: string) {
    const w = this.ws[n];
    if (!w || 2 - w.shelf.filter(Boolean).length - (this.wsIncoming[n] ?? 0) <= 0) return -1;
    const pos = w.shelf.findIndex((x) => !x);
    const t: STote = { code, full: true, fill: 1, autoAsked: true, atShelfT: this.now, kit: true };   // autoAsked：仿真操作员不去拣它
    this.totes.set(code, t); w.shelf[pos] = t; this.kitStat.made++;
    this.host.onToteMoved(code, `station:${n}:${pos}`);
    return pos;
  }
  /** 11-17 AMR 把齐套箱放到 26栋对接口：上楼（up26），KIT26.upLagS 秒后同一个箱子作为空箱下来 */
  kitArrive(t: STote) {
    this.kitStat.delivered++;
    this.moved(t, 'up26');
    t.kit = false; t.full = false; t.fill = 0; t.up = true;
    this.upQ.push({ t, at: this.now + KIT26.upLagS });
  }
  /** 11-17 楼上下来的空箱给到了注塑机 */
  upUsed(t: STote) { if (t.up) { t.up = false; this.kitStat.upUsed++; } }
  /** 成品整托出入库：叫一辆货车来（kind = 'in' 卸 n 托上架，'out' 从货架取 n 托装车），排在前面的车走了才进场；返回排进去的托数 */
  orderTruck(kind: 'in' | 'out', n = TRUCK?.perTruck ?? 0) {
    if (!TRUCK || !this.fg.length || n <= 0) return 0;
    n = Math.min(n, TRUCK.slots.length);
    this.truckQ.push({ kind, n });
    return n;
  }
  private stepTruck(dt: number) {
    const t = this.truck;
    if (!t) {
      const q = this.truckQ.shift();
      if (!q) return;
      const n = Math.min(q.n, this.fg.filter((p) => !p.res && (p.n > 0) === (q.kind === 'out')).length);   // 货架上没那么多货 / 空位就少装少卸
      if (n > 0) this.truck = { kind: q.kind, phase: 'in', s: 0, wait: 0, n, move: null, inflight: 0, slots: TRUCK.slots.map((s, i) => ({ ...s, n: q.kind === 'in' && i < n ? TRUCK.cartons : 0, res: false })) };
      return;
    }
    if (t.phase === 'dock') {
      const busy = t.slots.some((s) => s.res), onBed = t.slots.filter((s) => s.n > 0).length, tail = t.slots.filter((s) => s.row === 0);
      if (t.move) {                                           // 车上的托盘整排挪一个位置
        t.move.k += dt / SHIFT_T;
        if (t.move.k >= 1) {
          const at = (row: number, s: number) => t.slots.find((x) => x.row === row && x.s === s);
          const rows = TRUCK.rows, order = t.move.dir > 0 ? Array.from({ length: rows }, (_, i) => rows - 1 - i) : Array.from({ length: rows }, (_, i) => i);
          for (const r of order) for (const x of t.slots.filter((y) => y.row === r)) { const from = at(r - t.move.dir, x.s); x.n = from ? from.n : 0; }
          t.move = null;
        }
        return;
      }
      if (!busy && t.kind === 'in' && onBed > 0 && tail.every((s) => !s.n)) { t.move = { dir: -1, k: 0 }; return; }     // 卸：车尾一排空了，里面的往车尾挪
      if (!busy && t.kind === 'out' && onBed < t.n && tail.every((s) => s.n > 0)) { t.move = { dir: 1, k: 0 }; return; }  // 装：车尾一排满了，往里挪
      const done = !busy && (t.kind === 'in' ? onBed === 0 : onBed >= t.n);
      t.wait = done ? t.wait + dt : 0;
      if (t.wait > 8) { t.phase = 'out'; t.s = 0; }   // 装 / 卸完停 8 秒再走
      return;
    }
    if (t.phase === 'in') {
      const lf = TRUCK_IN.len, len = lf + TRUCK_BACK.len;
      const v = t.s < lf ? Math.min(TRUCK.speed, 0.6 + 0.9 * (lf - t.s)) : Math.min(TRUCK.backSpeed, 0.3 + 0.9 * (len - t.s));   // 前进到位前慢下来；倒车慢
      t.s = Math.min(len, t.s + v * dt);
      if (t.s >= len) { t.phase = 'dock'; t.wait = 0; }
      return;
    }
    t.s += Math.min(TRUCK.speed, 0.6 + 0.9 * t.s) * dt;       // 起步慢
    if (t.s >= TRUCK_OUT.len) { this.truck = null; this.shipStat.trucks++; }
  }
  /** 在场的货车还有没有没装 / 没卸完的托盘（有的话叉车做完手上的不回待命位） */
  truckWork() {
    const t = this.truck;
    if (!t || t.phase === 'out') return false;
    const onBed = t.slots.filter((s) => s.n > 0).length;
    return t.kind === 'in' ? onBed > 0 : onBed + t.inflight < t.n;
  }
  /** 叉车的下一件事：装车 / 卸车（货车在场时优先，先用备货位）> 备货位上卸下来的托盘上架 > 码好的托盘上架。claim = false 只看有没有（返回 true），不占位 */
  palletJob(claim?: true): PalletJob | null;
  palletJob(claim: false): boolean;
  palletJob(claim = true): PalletJob | boolean | null {
    const t = this.truck;
    // 挑托位：离西南门近、层低、在西巷道的优先，前 10 个里随机挑一个
    const cost = (p: FgSlot) => Math.abs(p.ly - TRUCK.doorLy) + p.h * 2 + (p.ax > FG_MID_X ? 8 : 0);
    const pickFg = (occ: boolean) => {
      const c = this.fg.filter((p) => !p.res && (p.n > 0) === occ).sort((a, b) => cost(a) - cost(b)).slice(0, 10);
      const fg = c[Math.floor(rand() * c.length)];
      fg.res = true;
      return fg;
    };
    const has = (occ: boolean) => this.fg.some((p) => !p.res && (p.n > 0) === occ);
    const stFree = () => this.staging.find((s) => !s.n && !s.res);
    const stOf = (k: 'in' | 'out') => this.staging.find((s) => s.n > 0 && !s.res && s.kind === k);
    if (t && t.phase !== 'out') {
      const tail = t.slots.filter((s) => s.row === 0), onBed = t.slots.filter((s) => s.n > 0).length;
      if (t.kind === 'out') {
        const staged = this.staging.filter((s) => s.kind === 'out' && !s.loading).length;   // 已经备好 / 正在往备货位送的
        if (t.phase === 'dock') {                 // 货车到了：先装备货位上的，再从货架直接送（一次只在途一托，车上的托盘往里挪时也照送，到门里等）
          if (!t.inflight) {
            const st = stOf('out');
            if (st) { if (!claim) return true; st.res = true; st.loading = true; t.inflight++; return { kind: 'LOAD', st }; }
            if (onBed + staged < t.n && has(true)) { if (!claim) return true; t.inflight++; return { kind: 'OUT', fg: pickFg(true) }; }
          }
        } else {                                  // 货车还在路上：先把货从货架备到备货位
          const st = stFree();
          if (st && onBed + t.inflight + staged < t.n && has(true)) { if (!claim) return true; st.res = true; st.kind = 'out'; return { kind: 'PRE', fg: pickFg(true), st }; }
        }
      } else if (t.phase === 'dock' && !t.move) { // 卸车：先卸到备货位（货车早点走），备货位满了才直接上架
        const slot = tail.find((s) => s.n > 0 && !s.res), st = stFree();
        if (slot && st) { if (!claim) return true; slot.res = true; st.res = true; st.kind = 'in'; return { kind: 'UNLOAD', slot, st }; }
        if (slot && has(false)) { if (!claim) return true; slot.res = true; return { kind: 'IN', fg: pickFg(false), slot }; }
      }
    }
    if (FORK && this.liftQ > 0 && !this.liftRes && has(false)) { if (!claim) return true; this.liftRes = true; return { kind: 'LIFT', fg: pickFg(false) }; }   // 11-18 货梯门前的成品托
    const hd = this.hold.find((h) => h.n > 0 && h.rel && !h.res);   // 11-19 待放行区里品质已放行的
    if (hd && has(false)) { if (!claim) return true; hd.res = true; return { kind: 'REL', hd, fg: pickFg(false) }; }
    const st = stOf('in');
    if (st && has(false)) { if (!claim) return true; st.res = true; return { kind: 'PUT', st, fg: pickFg(false) }; }
    const b = this.build.find((x) => x.ready && !x.claimed);
    if (b && has(false)) { if (!claim) return true; b.claimed = true; return { kind: 'BUILD', fg: pickFg(false), b }; }
    return claim ? null : false;
  }
  /** 11-18 楼上包装车间的成品托坐货梯下到 1F，地牛放到货梯门前：排给叉车机器人去接（没有叉车通道的布局返回 false） */
  liftArrive() {
    if (!FORK || !this.fg.length) return false;
    this.liftQ++;
    return true;
  }
  /** 11-19 待放行区的空位（没有给 null）：26栋3F 下来的成品托由人推进来，先看放哪一个 */
  holdFree() { return this.hold.find((h) => !h.n && !h.res) ?? null; }
  /** 一托成品放进待放行区（code = 哪个位，不给就挑第一个空位）；返回位号，放不下返回 null */
  holdArrive(code?: string, n = TRUCK?.cartons ?? 16) {
    const h = code ? this.hold.find((x) => x.code === code && !x.n) : this.holdFree();
    if (!h) return null;
    h.n = n; h.rel = false;
    return h.code;
  }
  /** 品质放行（不给 code 就放行待放行区里所有的）：放行后叉车机器人来取、上架 */
  holdRelease(code?: string) {
    let k = 0;
    for (const h of this.hold) if (h.n > 0 && !h.rel && (!code || h.code === code)) { h.rel = true; k++; }
    return k;
  }
  shipCarton(station: number) {
    const b = this.build.find((x) => x.station === station);
    if (!b || !SHIP) return;
    b.n++; this.shipStat.cartons++;
    if (b.n >= SHIP.cartonsPerPallet) b.ready = true;
  }
  checkTruck() { if (SHIP && this.truckAt < 0 && this.staging.filter((s) => s.n > 0).length >= SHIP.truckEvery) this.truckAt = this.now + 120; }

  // ---------------- 供机器人调用
  moved(t: STote, to: string, taskCode?: string) { this.host.onToteMoved(t.code, to, taskCode); }
  forget(code: string) { this.totes.delete(code); }
  done(task: FleetTask) { this.claimed.delete(task.code); this.host.onTaskDone(task.code); }
  fail(task: FleetTask, reason: string) { this.claimed.delete(task.code); this.host.onTaskFailed(task.code, reason); }
  /** 领取后没能执行（箱子没到），退回队列 */
  release(task: FleetTask) { this.claimed.delete(task.code); this.queued.set(task.code, task); }
  alarm(level: 'info' | 'warn' | 'error', source: string, msg: string, key: string) {
    const last = this.alarmed.get(key);
    if (last != null && this.now - last < 600) return;
    this.alarmed.set(key, this.now);
    this.host.onAlarm(level, source, msg, key);
  }
  /** 直连廊（单车道）一次只让一台 AMR 走 */
  linkLock: Robot | null = null;
  /** 11-17 在西边车道上排队等进 AMR 间的车（先到先进） */
  linkQ: Robot[] = [];
  lockLink(r: Robot) { if (!SimEngine.linkLock) return true; if (!this.linkLock || this.linkLock === r) { this.linkLock = r; return true; } return false; }
  // ---- 11-19 地牛过连廊（26栋 成品托走 1F 室内连廊，见 layout.ts PASS）：passStart 申请 → passTry 每帧问一次，区里的车都走空、AMR 间的锁空着
  // 就拿锁放行（返回 true）→ 地牛走完 passEnd 放锁恢复。AMR 从申请起不进禁入区、车位上的不出来；仓储机器人、叉车放行后不进
  passReq = false;
  passOn = false;
  private passT = 0;
  private passOwner = { id: 'PASS', kind: 'PASS' } as unknown as Robot;
  passStat = { n: 0, waitS: 0, maxWaitS: 0, onS: 0 };
  private inZones(kind: string, x: number, y: number) { return (PASS?.zones[kind] ?? []).some((z) => x > z[0] && x < z[2] && y > z[1] && y < z[3]); }
  /** AMR 从申请起就不进（先把区里走空）；申请 5 分钟还没放行（区里有车卡住）就不再挡 AMR，照常跑、等空档。拿着 AMR 间锁的车不挡，让它开完放锁 */
  keepOut(r: Robot, nx: number, ny: number) {
    if (!PASS || this.linkLock === r) return false;
    if (!(this.passOn || (r.kind === 'AMR' && this.passHold()))) return false;
    return this.inZones(r.kind, nx, ny) && !this.inZones(r.kind, r.x, r.y);
  }
  passHold() { return this.passOn || (this.passReq && this.now - this.passT < 300); }
  passStart() { if (!PASS) return false; if (!this.passReq) { this.passReq = true; this.passT = this.now; } return true; }
  passTry() {
    if (this.passOn) return true;
    if (!this.passReq || this.linkLock || this.linkQ.length) return false;
    if (this.bots.some((b) => this.inZones(b.kind, b.x, b.y))) return false;
    this.linkLock = this.passOwner; this.passOn = true;
    const w = this.now - this.passT; this.passStat.waitS += w; this.passStat.maxWaitS = Math.max(this.passStat.maxWaitS, w); this.passT = this.now;
    return true;
  }
  passEnd() {
    if (this.passOn) { this.passStat.onS += this.now - this.passT; this.passStat.n++; }
    if (this.linkLock === this.passOwner) this.linkLock = null;
    this.passOn = false; this.passReq = false;
  }
  unlockLink(r: Robot) { if (this.linkLock === r) this.linkLock = null; }
  lockAisle(a: number, r: Robot) { if (!this.aisleLock[a] || this.aisleLock[a] === r) { this.aisleLock[a] = r; return true; } return false; }
  unlockAisle(a: number, r: Robot) { if (a >= 0 && this.aisleLock[a] === r) this.aisleLock[a] = null; }
  lockFreeAisleNear(x: number, r: Robot) {
    const free = AX.map((ax, i) => ({ ax, i })).filter((p) => p.i >= SY_FROM && (!this.aisleLock[p.i] || this.aisleLock[p.i] === r)).sort((p, q) => Math.abs(p.ax - x) - Math.abs(q.ax - x));
    if (!free.length) return -1;
    this.aisleLock[free[0].i] = r;
    return free[0].i;
  }
  /** 停靠在工作站的机器人顺手收走拣完的箱子：领一条这台站货架上箱子的回库 / 空箱回流任务（没有返回 null） */
  claimReturnAt(n: number, r: Robot): FleetTask | null {
    const onShelf = new Set(this.ws[n].shelf.filter(Boolean).map((t) => t.code));
    const t = this.sorted((x) => (x.type === 'RETURN' || x.type === 'EMPTY_RETURN') && x.from.startsWith(`station:${n}`) && onShelf.has(x.toteCode))[0];
    if (!t) return null;
    this.take([t], r);
    return t;
  }
  private take(tasks: FleetTask[], r: Robot) { for (const t of tasks) { this.queued.delete(t.code); this.claimed.set(t.code, r.id); } }
  private sorted(pred: (t: FleetTask) => boolean) {
    return [...this.queued.values()].filter(pred).sort((p, q) => q.priority - p.priority || (p.code < q.code ? -1 : 1));
  }

  /** 排队规则：排在最前面的可用 AMR 领任务；不在队里的只有队里没人时才领 */
  mayClaim(r: AMR) {
    const q = this.queue.filter((x) => x && x.enabled);
    // 充电位模式：刚取完空箱的车电量够（> 40%）就接着领下一单，不进车位（少一进一出，连廊那把锁占得短）；电量不够才停进去充电。
    // 车位里的车，等得最久的先领
    if (AMR_LANE || LINK_CONV) return r.qi >= 0 ? q.length > 0 && q.reduce((a, b) => (b.idleAt < a.idleAt ? b : a)) === r : r.battery > 0.4 || q.length === 0;
    if (r.qi >= 0) return q.length > 0 && q.reduce((a, b) => (b.qi < a.qi ? b : a)) === r;
    return q.length === 0;
  }
  /** 能挪去的排队位：队里的往前挪一格；不在队里的排到最后一个有车的后面 */
  queueSpotFor(r: AMR) {
    if (AMR_LANE || LINK_CONV) return r.qi >= 0 ? -1 : this.queue.findIndex((x) => !x);   // 充电位模式：不挪位，没车位的占离门最近的空位
    if (r.qi === 0) return -1;
    if (r.qi > 0) return this.queue[r.qi - 1] ? -1 : r.qi - 1;
    let last = -1;
    this.queue.forEach((x, i) => { if (x) last = i; });
    return last + 1 < this.queue.length ? last + 1 : -1;
  }
  takeQueue(r: AMR, i: number) { if (r.qi >= 0) this.queue[r.qi] = null; this.queue[i] = r; r.qi = i; }
  leaveQueue(r: AMR) { if (r.qi >= 0) { this.queue[r.qi] = null; r.qi = -1; } }

  /** 找一台箱子不够（不到 2 个）、还没有车去补的注塑机，记给 r。先挑已经停下来等空箱的；
   *  正有车带着空箱来换满箱的不算（换箱那一下机台上暂时只有 1 个箱） */
  claimRefill(r: AMR): SCell | null {
    const c = this.cells
      .filter((x) => !x.refill && x.totes() < 2 && !(x.claimed && x.claimed.slots.some((s) => s && !s.full)))
      .sort((a, b) => (a.state === 'wait' ? 0 : 1) - (b.state === 'wait' ? 0 : 1) || a.totes() - b.totes())[0];
    if (!c) return null;
    c.refill = r;
    return c;
  }
  /** 11-17 顺路多取：环线上 fromKey 前面最近一台有满箱、没人领的注塑机（loopKey 越大越靠后） */
  claimTransportAhead(r: AMR, fromKey: number): { task: FleetTask; cell: SCell } | null {
    let best: { task: FleetTask; cell: SCell } | null = null, bk = Infinity;
    for (const task of this.sorted((t) => t.type === 'TRANSPORT')) {
      const c = this.cellById.get(task.from.split(':')[1]);
      if (!c || c.claimed || !c.buf.some((t) => t && t.code === task.toteCode)) continue;
      const k = loopKey(c.g);
      if (k <= fromKey + 0.01 || k >= bk) continue;
      best = { task, cell: c }; bk = k;
    }
    if (best) { best.cell.claimed = r; this.take([best.task], r); }
    return best;
  }
  claimTransport(r: AMR): { task: FleetTask; cell: SCell } | null {
    for (const task of this.sorted((t) => t.type === 'TRANSPORT')) {
      const cellId = task.from.split(':')[1];
      const c = this.cellById.get(cellId);
      if (!c || c.claimed) continue;
      if (!c.buf.some((t) => t && t.code === task.toteCode)) continue;
      c.claimed = r; this.take([task], r);
      return { task, cell: c };
    }
    return null;
  }

  /** 给仓储机器人排一趟作业：先清工作站（腾货架位），再取入库口满箱，最后出库取箱 */
  planTrip(r: ACR): Trip | null {
    // 1) 工作站：拣完的箱子回库或送空箱回流
    for (const ws of WORKSTATIONS) {
      if (this.wsDock[ws.id]) continue;
      if (this.stationAuto[ws.id] && this.wsIncoming[ws.id] > 0) continue;   // 正有机器人往这台站送箱子：让它停靠时顺手收走，不另派一台
      const onShelf = new Set(this.ws[ws.id].shelf.filter(Boolean).map((t) => t.code));
      const tasks = this.sorted((t) => (t.type === 'RETURN' || t.type === 'EMPTY_RETURN') && t.from.startsWith(`station:${ws.id}`) && onShelf.has(t.toteCode)).slice(0, 2);
      if (tasks.length) { this.wsDock[ws.id] = r; this.take(tasks, r); return { kind: 'STATION', tasks, station: ws.id }; }
    }
    // 2) 入库口：队首的满箱上架
    for (const side of ['A', 'B'] as const) {
      if (this.convLock[side]) continue;
      const q = this.conv[side];
      const out: FleetTask[] = [];
      for (const t of q.slice(0, 3)) {
        const task = [...this.queued.values()].find((x) => x.type === 'PUTAWAY' && x.toteCode === t.code && x.to.startsWith('slot:'));
        if (!task) break;
        out.push(task);
      }
      if (out.length) { this.convLock[side] = r; this.take(out, r); return { kind: 'INBOUND', tasks: out, side }; }
    }
    // 3) 空箱补给：回流架缺空箱时从货架取
    if (!this.standLock) {
      const sup = this.sorted((t) => t.type === 'EMPTY_SUPPLY').slice(0, 3);
      if (sup.length) { this.take(sup, r); return { kind: 'SUPPLY', tasks: sup }; }
    }
    // 4) 出库：同一个工作站的取箱任务，一趟最多 3 箱，不超过工作站空位
    const groups = new Map<number, FleetTask[]>();
    for (const t of this.sorted((x) => x.type === 'RETRIEVE')) {
      const n = +t.to.split(':')[1];
      if (!groups.has(n)) groups.set(n, []);
      groups.get(n).push(t);
    }
    let best: { n: number; tasks: FleetTask[] } = null;
    for (const [n, list] of groups) {
      // 自动拣选的站可以提前多派一趟（PRE 箱）：货架上的箱子还没拣完，下一趟已经在路上，到了以后一停靠既送又收。人工拣选的站还是等货架有空位再派
      const free = 2 + (this.stationAuto[n] ? PRE : 0) - this.ws[n].shelf.filter(Boolean).length - this.wsIncoming[n];
      if (free <= 0) continue;
      const tasks = list.slice(0, Math.min(2, free));
      // 先看优先级（11-12：原来只比任务号，加急的单排不到别的工作站的普通单前面），再比任务号
      if (!best || tasks[0].priority > best.tasks[0].priority || (tasks[0].priority === best.tasks[0].priority && tasks[0].code < best.tasks[0].code)) best = { n, tasks };
    }
    if (best) { this.wsIncoming[best.n] += best.tasks.length; this.take(best.tasks, r); return { kind: 'RETRIEVE', tasks: best.tasks, station: best.n }; }
    return null;
  }

  // ---------------- FleetAdapter
  submit(task: FleetTask) {
    if (this.claimed.has(task.code)) return;
    this.queued.set(task.code, task);
  }
  cancel(code: string) { return this.queued.delete(code); }
  setRobotEnabled(id: string, on: boolean) { const r = this.bots.find((x) => x.id === id); if (r) r.enabled = on; }
  setStationAuto(id: number, on: boolean) { this.stationAuto[id] = on; for (const t of this.ws[id]?.shelf ?? []) if (t && on) { t.autoAsked = false; t.atShelfT = this.now; } }
  setToteFill(code: string, fill: number, full: boolean) {
    for (const ws of WORKSTATIONS) for (const t of this.ws[ws.id].shelf) if (t && t.code === code) { t.fill = fill; t.full = full; }
    const t = this.totes.get(code); if (t) { t.fill = fill; t.full = full; }
  }
  setSpeed(x: number) { this.speed = Math.max(0, Math.min(20, x)); }

    robots(): RobotView[] {
    return this.bots.map((r) => ({
      id: r.id, kind: r.kind, status: r.status(), label: r.label, battery: +r.battery.toFixed(3),
      x: +r.x.toFixed(2), y: +r.y.toFixed(2), yaw: +r.yaw.toFixed(3), waiting: r.waiting && r.waitT > 2,
      taskCodes: r.taskCodes, todayDist: Math.round(r.todayDist), runSeconds: Math.round(r.runSeconds),
    }));
  }
  /** 里程增量（由 WMS 定期写入数据库后清零） */
  takeDistance() { const out = this.bots.map((r) => ({ id: r.id, dist: r.distAcc, run: r.runSeconds })); for (const r of this.bots) r.distAcc = 0; return out; }
  resetToday() { for (const r of this.bots) r.todayDist = 0; }

  /** 货车现在的位置和车上的托盘（没有车在场返回 null） */
  truckView(): TwinSnapshot['truck'] {
    const t = this.truck;
    if (!t) return null;
    const P = TRUCK.park, lf = TRUCK_IN.len, rev = t.phase === 'in' && t.s > lf;
    let x = P.x, y = P.y, yaw = P.yaw;
    if (rev) { const k = Math.min(1, (t.s - lf) / TRUCK_BACK.len); x = TRUCK_BACK.a[0] + (P.x - TRUCK_BACK.a[0]) * k; y = TRUCK_BACK.a[1] + (P.y - TRUCK_BACK.a[1]) * k; }
    else if (t.phase !== 'dock') { const R = t.phase === 'in' ? TRUCK_IN : TRUCK_OUT; [x, y] = R.at(t.s); yaw = R.yaw(t.s); }
    return {
      x: +x.toFixed(3), y: +y.toFixed(3), yaw: +yaw.toFixed(4), kind: t.kind, phase: t.phase, bed: t.slots.map((s) => s.n), n: t.n, rev,
      off: t.move ? +(t.move.dir * Math.min(1, t.move.k) * TRUCK.pitch).toFixed(3) : 0,
    };
  }
  snapshot(): TwinSnapshot {
    const tv = (t: STote | null) => (t ? { code: t.code, full: t.full, fill: +t.fill.toFixed(2) } : null);
    return {
      t: Date.now(), speed: this.speed,
      robots: this.bots.map((r) => ({
        id: r.id, kind: r.kind, x: +r.x.toFixed(3), y: +r.y.toFixed(3), yaw: +r.yaw.toFixed(3),
        ch: r instanceof ACR ? +r.ch.toFixed(3) : r instanceof AGV ? +r.fh.toFixed(3) : 0, status: r.status(), battery: +r.battery.toFixed(2), waiting: r.waiting && r.waitT > 2,
        loads: r.loads().map(tv), car: r instanceof ACR ? tv(r.car) : null,
      })),
      cells: this.cells.map((c) => ({ id: c.g.id, state: c.state, box: tv(c.box), buf: c.buf.map(tv), shot: c.shotAt < 0 ? -1 : +(this.now - c.shotAt).toFixed(2), flash: c.flash })),
      conv: [...this.conv.A, ...this.conv.B].map((t) => ({ code: t.code, full: t.full, fill: +t.fill.toFixed(2), x: +(t.cx + WH.ox).toFixed(3) })),
      stand: [...this.stand, ...this.kitStand].map(tv),   // 11-17 齐套箱排在空箱后面
      ...(this.link ? { link: this.link.view() } : {}),
      ws: WORKSTATIONS.map((w) => ({ id: w.id, shelf: this.ws[w.id].shelf.map(tv) })),
      doors: this.doors.map((d) => +d.o.toFixed(2)),
      ...(SHIP ? {
        pallets: [
          ...this.build.map((b) => ({ x: +(b.x + WH.ox).toFixed(2), y: +(b.ly + WH.oy).toFixed(2), n: Math.min(b.n, SHIP.cartonsPerPallet) })),
          ...this.staging.filter((s) => s.n > 0).map((s) => ({ x: +(s.x + WH.ox).toFixed(2), y: +(s.ly + WH.oy).toFixed(2), n: s.n, yaw: s.ly < FG_CROSS_LY ? 0 : +(PI / 2).toFixed(3) })),
          ...this.hold.filter((h) => h.n > 0).map((h) => ({ x: +(h.x + WH.ox).toFixed(2), y: +(h.ly + WH.oy).toFixed(2), n: h.n, yaw: +(PI / 2).toFixed(3) })),   // 11-19 成品待放行区
          ...(FORK && this.liftQ > 0 ? [{ x: +(FORK.lift[0] + WH.ox).toFixed(2), y: +(FORK.lift[1] + WH.oy).toFixed(2), n: TRUCK?.cartons ?? 16, yaw: +(PI / 2).toFixed(3) }] : []),   // 11-18 货梯门前等叉车的成品托
          ...this.agvs.filter((a) => a.pallet > 0).map((a) => ({ x: +a.x.toFixed(3), y: +a.y.toFixed(3), n: a.pallet, lift: true, h: +a.fh.toFixed(3), yaw: +(a.yaw + PI / 2).toFixed(3) })),
        ],
        ship: { ...this.shipStat },
        ...(this.fg.length ? { fg: this.fg.map((p) => p.n), truck: this.truckView() } : {}),
      } : {}),
    };
  }
}
