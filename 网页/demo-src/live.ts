/**
 * 运行仿真（演示页、厂区三维页共用）：仓储管理系统的调度仿真（SimEngine）加一个简化的「仓储管理」（代替后端：分配箱位、
 * 生成转运 / 上架 / 出库 / 空箱任务），并把仿真状态画进场景（机器人、周转箱、货架箱位、注塑机动作、AGV 门）。
 * 坐标：平面 x 东、y 北（米），h 高度；three 坐标 = (x, h, -y)。动态物体都加到 parent 下，parent 移动、隐藏时跟着走。
 */
import * as THREE from 'three';
import { SimEngine } from '../../无人仓储系统/server/src/sim/sim.engine';
import { KIT26, KitFeed, kitRand } from '../../无人仓储系统/server/src/sim/kit26';
import type { FleetHost, FleetTask, TaskType } from '../../无人仓储系统/server/src/fleet/fleet.types';
import { AMR_COUNT, SLOT_COUNT, STAND, allCells, allSlots } from '../../无人仓储系统/server/src/layout/layout';
import { FgDyn, P, PalletMesh, ToteMesh, acrMesh, agvMesh, amrMesh, materials, slotList, type CellDyn, type Layout } from '../../无人仓储系统/web/src/twin/scene';

const PI = Math.PI;
export type Live = ReturnType<typeof createLive>;

/** cells：buildStatic 返回的注塑单元动态部件；预热 warmup 秒（打开时设备已经在运转） */
export function createLive(parent: THREE.Object3D, L: Layout, mats: ReturnType<typeof materials>, cells: CellDyn[], warmup = 480) {
  let seed = 20261029;
  const rand = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };

  // ============================================================ 简化的仓储管理（代替后端 WMS）
  const CELLS = allCells();
  const CELL = new Map(CELLS.map((c) => [c.id, c]));
  const SLOTS = allSlots();
  const SLOT_CAT = new Map<string, 'fg' | 'mat' | 'pack'>();
  /** 箱位：空 / 有箱 / 预留入库 / 预留出库；有箱时记箱号和装载比例（1 满箱，0 存放的空箱） */
  const slotSt = new Map<string, 'empty' | 'occ' | 'resIn' | 'resOut'>();
  const slotTote = new Map<string, string>();
  const toteSlot = new Map<string, string>();
  const toteFill = new Map<string, number>();
  const toteAt = new Map<string, string>();
  const tasks = new Map<string, FleetTask>();
  const toteTask = new Map<string, TaskType>();
  const stats = { put: 0, out: 0, pick: 0, inspected: 0, ng: 0, full: 0 };
  // ---- 按钮指令（11-10「在三维页加一些按钮来模拟成品、物料、包材出入库」）
  // 三类货各占一片货架，按 layout.ts 的类别分区（箱位的 cat）：成品 = fg（西区 + 北区最西两条巷道，11-11），包材 = pack（北区其余），
  // 物料 = 其余各类（电子、线材、硅胶、五金 / 半成品、塑胶）；不是无人版布局（只有一片货架）时三类都用全部货架。
  // 出库：成品送出货码托站（SHIP.stations），物料、包材送备料站；入库：人在上架站（最后一台）把箱子放上货架，机器人取走上架到本类的分区。
  type Cat = 'fg' | 'mat' | 'pack';
  const CATS: Cat[] = ['fg', 'mat', 'pack'];
  const LX = L as Layout & { UNMANNED?: boolean; SHIP?: { stations: number[] } | null };
  const blockOf = (s: { cat?: string }): Cat => (!LX.UNMANNED ? 'mat' : s.cat === 'fg' ? 'fg' : s.cat === 'pack' ? 'pack' : 'mat');
  const WS_IDS = L.WORKSTATIONS.map((w) => w.id);
  const SHIP_WS = LX.UNMANNED && LX.SHIP ? LX.SHIP.stations : [];
  const IN_WS = LX.UNMANNED ? WS_IDS[WS_IDS.length - 1] : 0;                 // 上架站（无人版 5 号）；0 = 没有专门的上架站
  const KIT_WS = WS_IDS.filter((i) => !SHIP_WS.includes(i) && i !== IN_WS);
  const io = { fg: { in: 0, out: 0, pin: 0, pout: 0 }, mat: { in: 0, out: 0, pin: 0, pout: 0 }, pack: { in: 0, out: 0, pin: 0, pout: 0 } };
  const toteCat = new Map<string, Cat>();                                     // 按钮下的指令在途的箱子 → 类别（完成后计数）
  let wsShip = 0, wsKit = 0;
  const logs: Array<[string, string]> = [];
  let warming = true, logDirty = true, simT = 0, seq = 0, toteSeq = 0;
  const clockStr = (t: number) => { const m = Math.floor(8 * 60 + t / 60) % (24 * 60); return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; };
  const log = (msg: string) => { if (warming) return; logs.unshift([clockStr(simT), msg]); if (logs.length > 6) logs.pop(); logDirty = true; };
  const newTote = () => `T${String(++toteSeq).padStart(6, '0')}`;
  const label = (cellId: string) => { const c = CELL.get(cellId); return c ? `${c.id} ${c.kind}` : cellId; };

  // 初始库存约 62%，其中少量余箱和存放的空箱
  for (const s of SLOTS) {
    if (rand() < 0.62) {
      const code = newTote(), r = rand(), f = r < 0.08 ? 0 : r < 0.22 ? 0.2 + rand() * 0.6 : 1;
      slotSt.set(s.code, 'occ'); slotTote.set(s.code, code); toteSlot.set(code, s.code); toteFill.set(code, f); toteAt.set(code, `slot:${s.code}`);
    } else slotSt.set(s.code, 'empty');
  }
  let inventory = [...slotSt.values()].filter((v) => v === 'occ' || v === 'resOut').length;
  const slotDirty = new Set<string>();
  const setSlot = (code: string, st: 'empty' | 'occ' | 'resIn' | 'resOut') => {
    const was = slotSt.get(code);
    const on = (v?: string) => v === 'occ' || v === 'resOut';
    if (on(was) !== on(st)) { inventory += on(st) ? 1 : -1; slotDirty.add(code); }
    slotSt.set(code, st);
  };
  /** 选箱位：先挑进行中任务最少的巷道，再随机挑空位 */
  function allocate(cat?: Cat): string | null {
    const load = new Map<number, number>();
    for (const t of tasks.values()) for (const loc of [t.from, t.to]) if (loc.startsWith('slot:')) { const s = SLOTS.find((x) => x.code === loc.slice(5)); if (s) load.set(s.aisle, (load.get(s.aisle) ?? 0) + 1); }
    const aisles = [...new Set(SLOTS.map((s) => s.aisle))].sort((a, b) => (load.get(a) ?? 0) + rand() * 0.5 - (load.get(b) ?? 0) - rand() * 0.5);
    for (const a of aisles) {
      const c = SLOTS.filter((s) => s.aisle === a && slotSt.get(s.code) === 'empty' && (!cat || SLOT_CAT.get(s.code) === cat));
      if (c.length) { const s = c[Math.floor(rand() * c.length)].code; setSlot(s, 'resIn'); return s; }
    }
    return null;
  }

  for (const s of SLOTS) SLOT_CAT.set(s.code, blockOf(s));
  const CAT_ZH: Record<Cat, string> = { fg: '成品', mat: '物料', pack: '包材' };
  const sim = new SimEngine();
  function mk(type: TaskType, toteCode: string, from: string, to: string, fill?: number) {
    const t: FleetTask = { code: `${type}-${++seq}`, type, toteCode, from, to, priority: type === 'RETRIEVE' ? 6 : 5, toteFill: fill };
    tasks.set(t.code, t); toteTask.set(toteCode, type); sim.submit(t);
    return t;
  }
  /** 11-21 26栋 加到 21 台以后查出来的：注塑每小时出多少满箱，下游就得腾出多少空箱（空箱收支平衡），不然货架里存的备用空箱几小时就用光、注塑机等箱。
   *  演示里按「下游用料跟着注塑产量走」：备用空箱（货架里存的空箱 + 回流线上的）低于 SPARE_TARGET 时，工作站拣选更多是整箱用完（箱子变空箱回流），
   *  缺得越多比例越高（最多每箱都用完）；够了就回到原来的约 55 %。实际要靠生产计划保证，三个工作站每小时最多腾出约 105–115 个空箱 */
  const SPARE_TARGET = 160;
  const spareEmpties = () => { let n = standLoad(); for (const [s, t] of slotTote) if (slotSt.get(s) === 'occ' && toteFill.get(t) === 0) n++; return n; };
  const pickEmptyRate = () => Math.max(0.55, Math.min(1, 0.55 + (SPARE_TARGET - spareEmpties()) / 100));
  let spareWarnT = -1e9;
  const standLoad = () => sim.stand.length + sim.kitStand.length + (sim.link ? sim.link.dn.length : 0) + [...tasks.values()].filter((t) => t.to === 'stand').length;   // 11-17 齐套箱也占回流架的位置；11-21 连廊输送线下层上的也算（仓储管理只看到「空箱回流」一处）
  // 11-17 去 26栋 的齐套箱：按 KIT26（默认平均日约 2.3 箱 / 时）下齐套单，齐套站装好一箱放上货架，下任务让仓储机器人送到空箱回流架，
  // AMR 回程带去 26栋对接口；楼上用完的空箱从对接口下来，AMR 带走给注塑机（搬运在 sim.engine.ts）
  const KIT_ST = WS_IDS.includes(KIT26.station) ? KIT26.station : 0;
  const kitFeed = new KitFeed(kitRand(20261117));
  const kitPending: string[] = [];
  function putaway(code: string, from: string, type: 'PUTAWAY' | 'RETURN', cat?: Cat) {
    const s = allocate(cat) ?? (cat ? allocate() : null);
    if (s) mk(type, code, from, `slot:${s}`);
  }

  const host: FleetHost = {
    onTaskStarted(code, robotId) {
      const t = tasks.get(code);
      if (t?.type === 'TRANSPORT') log(`${robotId} 去取 ${label(t.from.split(':')[1])} 的满箱`);
    },
    onToteMoved(code, to) {
      toteAt.set(code, to);
      if (to === 'up26') log('AMR 把齐套箱放到 26栋对接口，上楼');
      else if (to === 'dock26') log('26栋楼上用完的空箱下到对接口，等 AMR 带走');
      const s = toteSlot.get(code);
      if (s && !to.startsWith('slot:')) { toteSlot.delete(code); slotTote.delete(s); setSlot(s, 'empty'); }
    },
    onTaskDone(code) {
      const t = tasks.get(code); if (!t) return;
      tasks.delete(code); toteTask.delete(t.toteCode);
      if (t.type === 'TRANSPORT') { putaway(t.toteCode, 'inbound', 'PUTAWAY'); log(`${label(t.from.split(':')[1])} 的满箱进入 28栋入库口`); }
      else if (t.type === 'PUTAWAY' || t.type === 'RETURN') {
        const s = t.to.slice(5);
        setSlot(s, 'occ'); slotTote.set(s, t.toteCode); toteSlot.set(t.toteCode, s);
        if (t.type === 'PUTAWAY') { stats.put++; log(`上架 ${s}`); }
        const c = toteCat.get(t.toteCode);
        if (c && t.from.startsWith('station:')) { toteCat.delete(t.toteCode); io[c].in++; log(`${CAT_ZH[c]}入库：上架 ${s}`); }
      } else if (t.type === 'RETRIEVE') {
        stats.out++;
        const c = toteCat.get(t.toteCode);
        if (c) { toteCat.delete(t.toteCode); io[c].out++; log(`${CAT_ZH[c]}出库：${t.toteCode} 送到工作站 ${t.to.split(':')[1]}`); }
        else log(`${t.toteCode} 送到工作站 ${t.to.split(':')[1]}`);
      }
    },
    onTaskFailed(code, reason) { const t = tasks.get(code); tasks.delete(code); if (t) toteTask.delete(t.toteCode); log(`任务失败：${reason}`); },
    onToteFull(cellId, code) {
      stats.full++; toteFill.set(code, 1);
      const ref = toteAt.get(code) ?? `cell:${cellId}:buf0`;
      mk('TRANSPORT', code, ref, 'inbound');
      if (rand() < 0.25) log(`${label(cellId)} 装满一箱，放缓存架等 AMR`);
    },
    onShot(_cell, ng) { stats.inspected++; if (ng) stats.ng++; },
    onStationAuto(ws, code) {
      // 拣选：一半左右拣空（空箱回空箱架，空箱架满了就存货架），其余余箱回库
      stats.pick++;
      const from = toteAt.get(code) ?? `station:${ws}:0`;
      if (SHIP_WS.includes(ws)) {                 // 出货码托站：箱里的货码到托盘上，空箱回流
        toteFill.set(code, 0); sim.setToteFill(code, 0, false);
        if (standLoad() < STAND.pool - 1) mk('EMPTY_RETURN', code, from, 'stand'); else putaway(code, from, 'RETURN');
        log(`工作站 ${ws} 码托一箱成品`);
        return;
      }
      if (rand() < pickEmptyRate()) {
        toteFill.set(code, 0); sim.setToteFill(code, 0, false);
        if (standLoad() < STAND.pool - 1) mk('EMPTY_RETURN', code, from, 'stand'); else putaway(code, from, 'RETURN');   // 11-21 pool：连廊输送线时 18
        log(`工作站 ${ws} 拣空一箱，空箱回流`);
      } else {
        const f = 0.2 + rand() * 0.5; toteFill.set(code, f); sim.setToteFill(code, f, true);
        putaway(code, from, 'RETURN');
        log(`工作站 ${ws} 拣选备料，余箱回库`);
      }
    },
    onAlarm(level, _source, msg) { if (level !== 'info' || msg.includes('充电')) log(msg); },
  };
  sim.attach(host);

  // 初始：每台机装箱位 1 个、缓存架 1 个空箱；AMR（AMR_COUNT 台，11-12 起 3 台）各带 1 个空箱；空箱架 5 个
  const init: Array<{ code: string; ref: string; full: boolean; fill: number }> = [];
  for (const c of CELLS) {
    const a = newTote(), b = newTote();
    init.push({ code: a, ref: `cell:${c.id}:box`, full: false, fill: rand() * 0.8 }, { code: b, ref: `cell:${c.id}:buf0`, full: false, fill: 0 });
    toteAt.set(a, `cell:${c.id}:box`); toteAt.set(b, `cell:${c.id}:buf0`);
  }
  for (let i = 1; i <= AMR_COUNT; i++) { const t = newTote(); init.push({ code: t, ref: `amr:AMR-${i}:0`, full: false, fill: 0 }); toteAt.set(t, `amr:AMR-${i}:0`); }
  for (let i = 0; i < 5; i++) { const t = newTote(); init.push({ code: t, ref: 'stand', full: false, fill: 0 }); toteAt.set(t, 'stand'); }
  sim.start({ totes: init, tasks: [], stationAuto: Object.fromEntries(L.WORKSTATIONS.map((w) => [w.id, true])), robotsEnabled: {}, speed: 1 });
  sim.stop(); // 不用仿真自带的定时器，由页面按倍速推进

  // 出库（生产要料）：按库存高低调节，库存维持在六成左右；空箱架缺箱时从货架补
  let outAcc = 0, supAcc = 0, feedAcc = 0, feedRR = 0;
  const BG_CAP = 3;
  /** 这类货出库送哪个工作站：成品轮流送出货码托站，其余轮流送备料站（没有分工时全部工作站轮流） */
  /** 各工作站在手的出库单数（排队的 + 机器人正在送的） */
  function stLoad() {
    const m = new Map<number, number>();
    for (const t of tasks.values()) if (t.type === 'RETRIEVE') { const n = +t.to.split(':')[1]; m.set(n, (m.get(n) ?? 0) + 1); }
    return m;
  }
  /** 11-12：只剩 3 台工作站以后，物料、包材全压在 2 号备料站一台上（每台一小时只过得了 30 箱左右），单越积越多，按钮下的单一直排队。
   *  改成：平常的单按工作站的能力下（见 wmsStep 的 BG_CAP），不再积压；按钮下的单（urgent）在上架站（3 号）没有入库单时也送去它那里，在几台里挑在手单数最少的一台。
   *  平常的单不占上架站，按钮下入库单时它马上能用 */
  function stationFor(cat: Cat, urgent = false) {
    const ld = stLoad(), least = (pool: number[], rr: number) => pool.map((n, i) => ({ n, k: (ld.get(n) ?? 0) + ((i - rr % pool.length + pool.length) % pool.length) * 0.01 })).sort((a, b) => a.k - b.k)[0].n;
    if (cat === 'fg' && SHIP_WS.length) return least(SHIP_WS, wsShip++);
    const inbound = CATS.some((c) => io[c].pin > 0);
    const pool = KIT_WS.length ? [...KIT_WS, ...(urgent && IN_WS && !inbound ? [IN_WS] : [])] : WS_IDS;
    return least(pool, wsKit++);
  }
  /** 成品整托（11-12）：西南角是托盘货架时，成品的按钮不走料箱机器人，改成叫一辆厢式货车倒车停到西南门口：入库 = 卸 6 托、叉车机器人在门里从车尾叉下来上架，出库 = 下架 6 托装车 */
  const FG_TRUCK = sim.fg.length > 0;
  /** 货车和整托的进度（给页面显示）：累计入 / 出的托数、在场的车（kind、phase、已做 / 这一车的托数）、排队的车数 */
  function truckInfo() {
    const t = sim.truck, n = t ? t.n : 0;
    const left = t ? (t.kind === 'in' ? t.slots.filter((s) => s.n > 0).length : n - t.slots.filter((s) => s.n > 0).length) : 0;
    return { on: FG_TRUCK, fgIn: sim.shipStat.fgIn, fgOut: sim.shipStat.fgOut, truck: t ? { kind: t.kind, phase: t.phase, n, done: n - left, rev: !!sim.truckView()?.rev } : null, queued: sim.truckQ.length,
      staged: sim.staging.filter((s) => s.n > 0).length };   // 备货位上的托数（等装车的 + 卸下来等上架的）
  }
  /** 按钮指令：这类货出库 / 入库 n 箱（排队执行，返回排进去的箱数）；成品在托盘货架版里是一车整托 */
  function order(cat: Cat, dir: 'in' | 'out', n = 6) {
    if (cat === 'fg' && FG_TRUCK) {
      const k = sim.orderTruck(dir);
      log(dir === 'in' ? `成品入库：货车送来 ${k} 托，倒车到西南门口卸货` : `成品出库：叫车，下架 ${k} 托装车`);
      return k;
    }
    if (dir === 'in') { io[cat].pin += n; log(`${CAT_ZH[cat]}入库 ${n} 箱：在上架站等机器人取`); return n; }
    const cand = [...slotTote.entries()].filter(([s, t]) => slotSt.get(s) === 'occ' && (toteFill.get(t) ?? 1) > 0 && SLOT_CAT.get(s) === cat);
    let k = 0;
    while (k < n && cand.length) {
      const [s, t] = cand.splice(Math.floor(rand() * cand.length), 1)[0];
      setSlot(s, 'resOut'); toteCat.set(t, cat);
      // 按钮下的单优先于平常的出库（优先级 6）。同一类里越靠后的单优先级越低（每多一个没出完的降 0.1），
      // 这样几类同时有单时是「每类的第 1 箱 → 每类的第 2 箱 → …」轮着出，不会先点的那一类全出完才轮到后点的（11-11：包材总排在物料后面）
      mk('RETRIEVE', t, `slot:${s}`, `station:${stationFor(cat, true)}`, toteFill.get(t) ?? 1).priority = Math.max(7, 9 - 0.1 * (io[cat].pout - io[cat].out + k));
      k++;
    }
    io[cat].pout += k;
    log(k ? `${CAT_ZH[cat]}出库 ${k} 箱：机器人去${cat === 'fg' ? '成品区' : cat === 'pack' ? '包材区' : '物料区'}货架取` : `${CAT_ZH[cat]}货架上没有可出的箱子`);
    return k;
  }
  /** 入库排队：上架站货架有空位就放一箱，并下上架任务到这类货的分区 */
  function feedInbound() {
    const st = IN_WS || WS_IDS[WS_IDS.length - 1];
    for (let i = 0; i < CATS.length; i++) {             // 三类轮流喂（11-11：原来固定 成品 → 物料 → 包材，包材要等前两类全喂完）
      const cat = CATS[(feedRR + i) % CATS.length];
      if (io[cat].pin <= 0) continue;
      const code = newTote();
      if (!sim.feedStation(st, code, 1)) { toteSeq--; return; }
      io[cat].pin--; toteFill.set(code, 1); toteCat.set(code, cat);
      putaway(code, toteAt.get(code) ?? `station:${st}:0`, 'RETURN', cat);
      feedRR = (feedRR + i + 1) % CATS.length;
      return;
    }
  }
  function wmsStep(dt: number) {
    feedAcc += dt;
    if (feedAcc > 2) { feedAcc = 0; feedInbound(); }
    if (KIT_ST) {
      for (let n = kitFeed.step(dt); n > 0; n--) kitPending.push(newTote());
      while (kitPending.length) {
        const code = kitPending[0], pos = sim.feedKit(KIT_ST, code);
        if (pos < 0) break;
        kitPending.shift(); toteFill.set(code, 1);
        mk('EMPTY_RETURN', code, `station:${KIT_ST}:${pos}`, 'stand');
        log(`${KIT_ST} 号站装好一箱去 26栋的齐套箱`);
      }
    }
    const occ = inventory / SLOT_COUNT;
    // 按钮下的单还没做完时，平常的出库单先停下，机器人都去做按钮的单
    const urgent = CATS.some((c) => io[c].pin > 0 || io[c].pout > io[c].out) || toteCat.size > 0;
    if (urgent) outAcc = 0; else outAcc += dt * (110 / 3600) * Math.max(0.3, Math.min(2, 1 + (occ - 0.6) * 6));
    while (outAcc >= 1) {
      outAcc -= 1;
      const cand = [...slotTote.entries()].filter(([s, t]) => slotSt.get(s) === 'occ' && (toteFill.get(t) ?? 1) > 0);
      if (!cand.length) break;
      const [s, t] = cand[Math.floor(rand() * cand.length)];
      // 平常的出库单按工作站的能力下：这台站手上已经有 BG_CAP 单没送到就先不下（原来按 110 箱 / 时一直下，积压只增不减）
      const ws = stationFor(SLOT_CAT.get(s) ?? 'mat');
      // 11-17 齐套箱等着上齐套站货架时，平常的单先不往这台站派（货架位要扣掉在途的箱子，不停的话齐套箱一直放不上去）
      if ((stLoad().get(ws) ?? 0) >= BG_CAP || (ws === KIT_ST && kitPending.length > 0)) { outAcc = 0; break; }
      setSlot(s, 'resOut');
      mk('RETRIEVE', t, `slot:${s}`, `station:${ws}`, toteFill.get(t) ?? 1);
    }
    supAcc += dt;
    if (supAcc > 5) {
      supAcc = 0;
      if (standLoad() < STAND.low) {   // 11-21 连廊输送线时 8（原 3）
        if (simT - spareWarnT > 1800 && spareEmpties() < 20) { spareWarnT = simT; log('备用空箱快用完了：下游腾空箱跟不上注塑出箱，注塑机会等空箱'); }
        const e = [...slotTote.entries()].find(([s, t]) => slotSt.get(s) === 'occ' && toteFill.get(t) === 0);
        if (e) { setSlot(e[0], 'resOut'); mk('EMPTY_SUPPLY', e[1], `slot:${e[0]}`, 'stand'); }
      }
    }
  }
  function step(dt: number) { simT += dt; wmsStep(dt); sim.step(dt); }
  for (let i = 0; i < warmup * 10; i++) step(0.1);
  warming = false;
  for (const k of Object.keys(stats) as Array<keyof typeof stats>) stats[k] = 0;

  // ============================================================ 动态物体（同仓储系统 Twin3D）
  const cellDyn = new Map<string, CellDyn>(cells.map((c) => [c.g.id, c]));
  // 货架上的箱子：实例化，颜色区分满箱、余箱、空箱
  const SL = slotList(L);
  const slotIdx = new Map(SL.map((s, i) => [s.code, i]));
  const inst = new THREE.InstancedMesh(new THREE.BoxGeometry(0.58, 0.27, 0.38).translate(0, 0.135, 0), new THREE.MeshStandardMaterial({ roughness: 0.6 }), SL.length);
  inst.castShadow = true; inst.receiveShadow = true; inst.frustumCulled = false; parent.add(inst);
  const dummy = new THREE.Object3D(), col = new THREE.Color();
  function drawSlot(code: string) {
    const i = slotIdx.get(code); if (i == null) return;
    const s = SL[i], st = slotSt.get(code), on = st === 'occ' || st === 'resOut';
    dummy.position.set(s.x, s.h, -s.y); dummy.scale.setScalar(on ? 1 : 0.0001); dummy.updateMatrix(); inst.setMatrixAt(i, dummy.matrix);
    const f = toteFill.get(slotTote.get(code) ?? '') ?? 1;
    inst.setColorAt(i, col.setHex(f === 0 ? 0x9fb3bd : f < 1 ? 0x6f95c9 : 0x2f6fd0));
  }
  for (const s of SL) drawSlot(s.code);
  inst.instanceMatrix.needsUpdate = true; if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
  // 输送线、空箱架、工作站上的箱子，AGV 门
  const conv = Array.from({ length: 14 }, () => { const t = new ToteMesh(mats); t.rotation.y = PI / 2; parent.add(t); return t; });
  // 11-21 连廊输送线上的箱子（上层满箱 26栋 → 28栋、下层空箱 / 齐套箱回 26栋；长边横着，同入库线）
  const LCV = (L as { LINK_CONV?: { capUp: number; capDn: number } | null }).LINK_CONV;
  const linkT = LCV ? Array.from({ length: LCV.capUp + LCV.capDn }, () => { const t = new ToteMesh(mats); parent.add(t); return t; }) : [];
  const stand = Array.from({ length: STAND.cap }, (_, k) => { const t = new ToteMesh(mats); t.rotation.y = PI / 2; t.position.copy(P(L.STAND.x + L.WH.ox, L.STAND.ly + L.WH.oy, L.STAND.h + 0.26 * k)); parent.add(t); return t; });
  // 11-17 26栋对接口辊道台上楼上下来的空箱（台长 1.1 m，画 2 个；台面高 0.67 同 scene.ts）
  const D26 = L.DOCK26?.rect;
  const dock = D26 ? [0, 1].map((k) => { const t = new ToteMesh(mats); t.position.copy(P((D26[0] + D26[2]) / 2, D26[1] + 0.3 + 0.5 * k, 0.67)); parent.add(t); return t; }) : [];
  const wsT = new Map(L.WORKSTATIONS.map((w) => [w.id, w.shelf.map(([sx, sy]) => { const t = new ToteMesh(mats); t.rotation.y = w.face - PI / 2; t.position.copy(P(sx + L.WH.ox, sy + L.WH.oy, w.shelfH)); parent.add(t); return t; })]));
  const doors = L.DOORS.map((d) => {
    const a = new THREE.Mesh(new THREE.BoxGeometry(d.w / 2, 3.55, 0.1), mats.door), b = a.clone();
    [a, b].forEach((m) => { m.castShadow = true; m.position.set(d.x, 1.78, -d.y); parent.add(m); });
    return { a, b, d };
  });
  const robots = new Map<string, ReturnType<typeof amrMesh> & { kind: string }>();
  const pallets: PalletMesh[] = [];
  const fgDyn = new FgDyn(parent, L, mats);          // 成品托盘货架上的托盘、货车（页面把静态画的那份 fgStatic 藏掉）

  /** 把仿真状态画到场景里（同仓储系统 Twin3D 的 update）；onRobot：新建机器人时回调（加标签用） */
  function sync(onRobot?: (id: string, kind: string) => void) {
    const snap = sim.snapshot();
    for (const r of snap.robots) {
      let R = robots.get(r.id);
      if (!R) {
        R = Object.assign(r.kind === 'AMR' ? amrMesh(mats) : r.kind === 'AGV' ? agvMesh(mats) : acrMesh(mats), { kind: r.kind });
        parent.add(R.g); robots.set(r.id, R);
        onRobot?.(r.id, r.kind);
      }
      R.g.position.set(r.x, 0, -r.y); R.g.rotation.y = r.yaw;
      const sf = (R as { setFork?: (h: number) => void }).setFork;   // 叉车机器人：货叉高度
      if (sf) sf(r.ch); else if (R.car) R.car.position.y = Math.max(0.4, r.ch);
      r.loads.forEach((t, i) => R!.slots[i]?.set(t));
      R.carTote?.set(r.car);
    }
    const ps = snap.pallets ?? [];
    while (pallets.length < ps.length) { const m = new PalletMesh(mats); parent.add(m); pallets.push(m); }
    pallets.forEach((m, i) => { const p = ps[i]; m.visible = !!p; if (p) { m.position.set(p.x, p.h ?? 0, -p.y); m.rotation.y = p.yaw ?? 0; m.set(p.n); } });
    fgDyn.update(snap);
    for (const cs of snap.cells) {
      const D = cellDyn.get(cs.id); if (!D) continue;
      D.box.set(cs.box); cs.buf.forEach((t, i) => D.buf[i].set(t));
      const blocked = cs.state !== 'run';
      D.lamp.color.setHex(blocked ? 0xc98a12 : 0x2f9461); D.lamp.emissive.setHex(blocked ? 0xc98a12 : 0x2f9461);
      if (cs.flash) { D.light.emissive.setHex(cs.flash === 'ng' ? 0xd6404e : 0x3ddc84); D.light.emissiveIntensity = 2.2; } else { D.light.emissive.setHex(0x112217); D.light.emissiveIntensity = 1; }
      if ((D as { hold?: boolean }).hold) continue;   // 12-02 换模演示接管这台（开模、机械手停开），仿真照跑、不再动它的模板和机械手
      // 机械手：按出模后的时间算姿态（0–4.6 秒）
      const t = cs.shot < 0 ? 99 : cs.shot, g = D.g, drop = g.H - 1.8;
      const sm = (a: number, b: number) => Math.max(0, Math.min(1, (t - a) / (b - a)));
      const open = t < 0.6 ? sm(0, 0.6) : t < 1.2 ? 1 : 1 - sm(1.2, 1.7);
      D.platen.position.x = D.platX + g.d * 0.35 * open;
      let vy = 0, ay = g.yc;
      if (t < 1.2) vy = -0.7 * sm(0.6, 1.2);
      else if (t < 1.7) vy = -0.7 * (1 - sm(1.2, 1.7));
      else if (t < 2.7) ay = g.yc + (g.ly - g.yc) * sm(1.7, 2.7);
      else if (t < 3.1) { ay = g.ly; vy = -drop * sm(2.7, 3.1); }
      else if (t < 3.5) { ay = g.ly; vy = -drop * (1 - sm(3.1, 3.5)); }
      else if (t < 4.5) ay = g.ly + (g.yc - g.ly) * sm(3.5, 4.5);
      D.vert.position.y = vy; D.arm.position.z = -ay;
    }
    conv.forEach((m, i) => { const t = snap.conv[i]; m.set(t ?? null); if (t) m.position.copy(P(t.x, L.INBOUND.ly + L.WH.oy, L.INBOUND.h)); });
    stand.forEach((m, i) => m.set(snap.stand[i] ? { fill: snap.stand[i].fill } : null));   // 11-17 齐套箱满着（空箱 fill 0）
    linkT.forEach((m, i) => { const t = snap.link?.[i]; m.set(t ? { fill: t.fill } : null); if (t) m.position.copy(P(t.x, t.y, t.z)); });
    dock.forEach((m, i) => m.set(sim.dockEmpty[i] ? { fill: 0 } : null));
    for (const w of snap.ws) wsT.get(w.id)?.forEach((m, i) => m.set(w.shelf[i]));
    snap.doors.forEach((o, i) => { const dd = doors[i]; if (!dd) return; const q = dd.d.w / 4, s = (dd.d.w / 2 - 0.1) * o; dd.a.position.x = dd.d.x - q - s; dd.b.position.x = dd.d.x + q + s; });
    if (slotDirty.size) {
      for (const c of slotDirty) drawSlot(c);
      slotDirty.clear(); inst.instanceMatrix.needsUpdate = true; if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
    }
    return snap;
  }

  return {
    sim, step, sync, stats, logs, order, io, truckInfo, kit: sim.kitStat, fgDyn, toteAt, toteSlot, toteTask, cellDyn, robots, conv, SL, slotIdx, label, clockStr,
    get simT() { return simT; }, get inventory() { return inventory; },
    get logDirty() { return logDirty; }, set logDirty(v: boolean) { logDirty = v; },
  };
}
