import { BadRequestException, HttpException, Inject, Injectable, Logger, NotFoundException, OnApplicationBootstrap, OnModuleDestroy } from '@nestjs/common';
import { AuditService } from '../common/audit.service';
import { Bus } from '../common/bus';
import { PrismaService } from '../common/prisma.service';
import { SeedService } from '../common/seed.service';
import { FLEET, FleetAdapter, FleetHost, FleetTask, TaskType } from '../fleet/fleet.types';
import { ACR_RULE, AX, STAND, parseSlot } from '../layout/layout';

type Zone = 'A' | 'B' | 'C';
/** ACR 分区对应的箱位查询条件（规则同 layout.ts slotZone） */
const ZONE_WHERE: Record<Zone, object> = {
  A: { col: { gte: ACR_RULE.aCol }, level: { lte: ACR_RULE.aMaxLevel } },
  B: { col: { gt: ACR_RULE.cCol }, level: { lt: ACR_RULE.cLevel }, NOT: { col: { gte: ACR_RULE.aCol }, level: { lte: ACR_RULE.aMaxLevel } } },
  C: { OR: [{ level: { gte: ACR_RULE.cLevel } }, { col: { lte: ACR_RULE.cCol } }] },
};
/** 先放本档，满了往下一档；A 类满了先放 B，B 类满了先放 C（把 A 区留给 A 类） */
const ZONE_ORDER: Record<Zone, Zone[]> = { A: ['A', 'B', 'C'], B: ['B', 'C', 'A'], C: ['C', 'B', 'A'] };
/** 物料 ABC：示例物料编码里带 A / B / C（SK-A01…）；接入金蝶物料主数据后改成按近 12 月出库次数算（见 模型/wh28_kd.json） */
const skuZone = (sku?: string | null): Zone | null => { const m = /^SK-([ABC])/.exec(sku ?? ''); return m ? (m[1] as Zone) : null; };

const PREFIX: Record<TaskType, string> = { TRANSPORT: 'TR', PUTAWAY: 'PA', RETRIEVE: 'RT', RETURN: 'RR', EMPTY_RETURN: 'ER', EMPTY_SUPPLY: 'ES' };
const ACTIVE = ['pending', 'assigned', 'running'];
const ymd = (d = new Date()) => `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;

/**
 * 仓储管理核心：决定箱子去哪（库位分配、出库分配、任务生成），记录箱子在哪（移动记录、库存），
 * 把任务交给调度系统（FleetAdapter）执行，并处理调度系统回报的事件。
 * 所有改数据的操作都排进一个串行队列执行，避免并发改同一个箱位或箱子。
 */
@Injectable()
export class WmsService implements FleetHost, OnApplicationBootstrap, OnModuleDestroy {
  private log = new Logger('WMS');
  private q: Promise<unknown> = Promise.resolve();
  private seq = new Map<string, number>();
  private cellSku = new Map<string, string>();
  private units = new Map<string, number>();
  private prod = new Map<string, { inspected: number; ng: number; totes: number }>();
  private timers: NodeJS.Timeout[] = [];
  private day = ymd();
  private orderAcc = 0;
  ready = false;

  constructor(
    private db: PrismaService,
    private audit: AuditService,
    private seed: SeedService,
    private bus: Bus,
    @Inject(FLEET) public fleet: FleetAdapter,
  ) {}

  /** 串行执行：所有写操作排队 */
  run<T>(fn: () => Promise<T>): Promise<T> {
    const p = this.q.then(fn);
    // 业务校验（4xx）由调用方处理，这里只记录意外错误
    this.q = p.catch((e) => { if (!(e instanceof HttpException)) this.log.error(e?.stack || e); });
    return p;
  }

  async onApplicationBootstrap() {
    await this.seed.ensure();
    await this.loadMasters();
    await this.reconcile();
    this.fleet.attach(this);
    const init = await this.fleetInit();
    this.fleet.start(init);
    this.ready = true;
    this.timers.push(setInterval(() => this.run(() => this.every5s()), 5000));
    this.timers.push(setInterval(() => this.run(() => this.every60s()), 60000));
    this.timers.push(setInterval(() => this.run(() => this.simOrders()), 15000));
  }

  onModuleDestroy() { this.timers.forEach(clearInterval); (this.fleet as any).stop?.(); }

  async loadMasters() {
    for (const s of await this.db.sku.findMany()) this.units.set(s.code, s.unitsPerTote);
    for (const c of await this.db.cell.findMany()) this.cellSku.set(c.id, c.skuCode);
  }

  // ============================================================ 启动自检：把重启前没做完的状态理顺
  private async reconcile() {
    const db = this.db;
    await db.task.updateMany({ where: { status: { in: ['assigned', 'running'] } }, data: { status: 'pending', robotId: null } });
    const active = await db.task.findMany({ where: { status: { in: ACTIVE } } });
    const byTote = new Map(active.filter((t) => t.toteCode).map((t) => [t.toteCode, t]));
    // 在机器人身上的箱子：退回到任务起点
    for (const tote of await db.tote.findMany({ where: { locType: { in: ['acr', 'amr'] } } })) {
      const t = byTote.get(tote.code);
      if (t) {
        const [kind, ...rest] = t.from.split(':');
        if (kind === 'slot') { await db.tote.update({ where: { code: tote.code }, data: { locType: 'slot', locRef: rest.join(':') } }); await db.slot.update({ where: { code: rest.join(':') }, data: { toteCode: tote.code, status: 'reserved_out' } }); }
        else if (kind === 'inbound') await db.tote.update({ where: { code: tote.code }, data: { locType: 'conveyor', locRef: 'B' } });
        else await db.tote.update({ where: { code: tote.code }, data: { locType: kind, locRef: rest.join(':') || null } });
      } else if (tote.locType === 'acr') {
        if (tote.state === 'empty') await db.tote.update({ where: { code: tote.code }, data: { locType: 'stand', locRef: null } });
        else await db.tote.update({ where: { code: tote.code }, data: { locType: 'conveyor', locRef: 'B' } });
      }
    }
    // 机台缓存位上的满箱没有转运任务 → 补任务
    for (const tote of await db.tote.findMany({ where: { locType: 'cell', state: 'full' } })) {
      if (!active.some((t) => t.toteCode === tote.code)) await this.createTask('TRANSPORT', tote.code, `cell:${tote.locRef}`, 'inbound', { submit: false });
    }
    // 入库口上的箱子没有上架任务 → 补任务
    for (const tote of await db.tote.findMany({ where: { locType: 'conveyor' } })) {
      if (!active.some((t) => t.toteCode === tote.code && (t.type === 'PUTAWAY'))) await this.createPutaway(tote.code, 'inbound', 'PUTAWAY', false);
    }
    // 工作站上的箱子：还有待拣的就等确认，否则回库或回流
    for (const tote of await db.tote.findMany({ where: { locType: 'station' } })) {
      const pickWaiting = await db.pick.count({ where: { toteCode: tote.code, status: 'at_station' } });
      if (pickWaiting || active.some((t) => t.toteCode === tote.code)) continue;
      if (tote.qty <= 0) await this.returnEmpty(tote.code, `station:${tote.locRef}`, false);
      else await this.createPutaway(tote.code, `station:${tote.locRef}`, 'RETURN', false);
    }
    // 预留了但没有任务的箱位 → 释放
    const reservedIn = await db.slot.findMany({ where: { status: 'reserved_in' } });
    for (const s of reservedIn) if (!active.some((t) => t.to === `slot:${s.code}`)) await db.slot.update({ where: { code: s.code }, data: { status: 'empty' } });
    const reservedOut = await db.slot.findMany({ where: { status: 'reserved_out' } });
    for (const s of reservedOut) if (!active.some((t) => t.from === `slot:${s.code}`)) await db.slot.update({ where: { code: s.code }, data: { status: s.toteCode ? 'occupied' : 'empty' } });
  }

  private async fleetInit() {
    const totes = await this.db.tote.findMany({ where: { locType: { in: ['cell', 'conveyor', 'stand', 'station', 'amr'] } }, orderBy: { updatedAt: 'asc' } });
    const tasks = await this.db.task.findMany({ where: { status: 'pending', NOT: { to: 'unassigned' } }, orderBy: { id: 'asc' } });
    const stations = await this.db.station.findMany();
    const robots = await this.db.robot.findMany();
    const speed = +(await this.getSetting('sim.speed', '1'));
    const fillOf = (t: { qty: number; skuCode: string | null; state: string }) => (t.state === 'filling' ? 0.3 : t.skuCode ? Math.min(1, t.qty / (this.units.get(t.skuCode) || 100)) : 0);
    const toteFill = new Map<string, number>();
    for (const t of tasks.filter((x) => x.type === 'RETRIEVE')) {
      const tote = await this.db.tote.findUnique({ where: { code: t.toteCode } });
      if (tote) toteFill.set(tote.code, fillOf(tote));
    }
    return {
      totes: totes.map((t) => ({ code: t.code, ref: `${t.locType}${t.locRef ? ':' + t.locRef : ''}`, full: t.state === 'full' || t.state === 'partial', fill: fillOf(t) })),
      tasks: tasks.map((t) => this.toFleet(t, toteFill.get(t.toteCode))),
      stationAuto: Object.fromEntries(stations.map((s) => [s.id, s.mode === 'auto'])),
      robotsEnabled: Object.fromEntries(robots.map((r) => [r.id, r.enabled])),
      speed,
    };
  }

  private toFleet(t: { code: string; type: string; toteCode: string | null; from: string; to: string; priority: number }, fill?: number): FleetTask {
    return { code: t.code, type: t.type as TaskType, toteCode: t.toteCode, from: t.from, to: t.to, priority: t.priority, toteFill: fill };
  }

  // ============================================================ 任务
  private async nextCode(type: TaskType) {
    const day = ymd().slice(2), key = PREFIX[type] + day;
    if (!this.seq.has(key)) this.seq.set(key, await this.db.task.count({ where: { code: { startsWith: key } } }));
    const n = this.seq.get(key) + 1;
    this.seq.set(key, n);
    return `${key}${String(n).padStart(5, '0')}`;
  }

  async createTask(type: TaskType, toteCode: string, from: string, to: string, opt: { orderId?: number; priority?: number; note?: string; submit?: boolean; fill?: number } = {}) {
    const code = await this.nextCode(type);
    const t = await this.db.task.create({ data: { code, type, toteCode, from, to, orderId: opt.orderId ?? null, priority: opt.priority ?? (type === 'RETRIEVE' ? 6 : 5), note: opt.note ?? null } });
    if (opt.submit !== false && to !== 'unassigned') this.fleet.submit(this.toFleet(t, opt.fill));
    this.bus.emit('task', t);
    return t;
  }

  /** 上架/回库：分配箱位后建任务；暂时没有空箱位就记为待分配，定时重试 */
  private async createPutaway(toteCode: string, from: string, type: 'PUTAWAY' | 'RETURN', submit = true) {
    const slot = await this.allocateSlot(await this.toteZone(toteCode));
    return this.createTask(type, toteCode, from, slot ? `slot:${slot}` : 'unassigned', { submit, note: slot ? null : '暂无空箱位，等待分配' });
  }

  /** 空箱回流架上的箱子 + 正在送去的箱子 */
  private async standLoad() {
    const [on, coming] = await Promise.all([
      this.db.tote.count({ where: { locType: 'stand' } }),
      this.db.task.count({ where: { to: 'stand', status: { in: ACTIVE } } }),
    ]);
    return on + coming;
  }

  /** 拣空的箱子：回流架还有位置就送回流架给 AMR 带回产线，满了就存到货架空箱位 */
  private async returnEmpty(toteCode: string, from: string, submit = true) {
    if ((await this.standLoad()) < STAND.pool - 1) return this.createTask('EMPTY_RETURN', toteCode, from, 'stand', { submit });   // 11-21 按整个空箱回流（连廊输送线时含输送线下层）算
    const slot = await this.allocateSlot('C'); // 空箱放南头 C 区，离空箱回流架、入库口近
    return this.createTask('RETURN', toteCode, from, slot ? `slot:${slot}` : 'unassigned', { submit, note: '空箱回流架已满，空箱存货架' });
  }

  /** 箱子该去 ACR 哪个区：空箱 C 区，有货按物料 ABC */
  private async toteZone(toteCode: string | null): Promise<Zone | null> {
    if (!toteCode) return null;
    const t = await this.db.tote.findUnique({ where: { code: toteCode }, select: { skuCode: true, state: true } });
    if (!t || t.state === 'empty' || !t.skuCode) return 'C';
    return skuZone(t.skuCode);
  }

  /** 选箱位：按物料 ABC 先选对应区（A 北头靠工作站），区里先挑进行中任务最少的巷道，再在这条巷道的空箱位里随机挑一个 */
  async allocateSlot(zone: Zone | null = null): Promise<string | null> {
    const busy = await this.db.task.findMany({ where: { status: { in: ACTIVE }, type: { in: ['PUTAWAY', 'RETURN', 'RETRIEVE'] } }, select: { from: true, to: true } });
    const load = new Array(AX.length).fill(0);
    for (const t of busy) for (const loc of [t.from, t.to]) if (loc.startsWith('slot:')) { const s = parseSlot(loc.slice(5)); if (s) load[s.aisle]++; }
    const order = load.map((l, a) => ({ a, l: l + Math.random() * 0.5 })).sort((p, q) => p.l - q.l);
    for (const z of zone ? ZONE_ORDER[zone] : [null]) {
      for (const { a } of order) {
        const cands = await this.db.slot.findMany({ where: { aisle: a, status: 'empty', locked: false, ...(z ? ZONE_WHERE[z] : {}) }, select: { code: true }, take: 60 });
        if (!cands.length) continue;
        const pick = cands[Math.floor(Math.random() * cands.length)].code;
        await this.db.slot.update({ where: { code: pick }, data: { status: 'reserved_in' } });
        this.bus.emit('slot', { code: pick, status: 'reserved_in' });
        return pick;
      }
    }
    return null;
  }

  // ============================================================ 调度系统回调（FleetHost）
  onTaskStarted(code: string, robotId: string) {
    this.run(async () => {
      const t = await this.db.task.update({ where: { code }, data: { status: 'running', robotId, startedAt: new Date() } });
      this.bus.emit('task', t);
    });
  }

  onToteMoved(toteCode: string, to: string, taskCode?: string) {
    this.run(async () => {
      const [kind, ...rest] = to.split(':');
      const locRef = rest.join(':') || null;
      let tote = await this.db.tote.findUnique({ where: { code: toteCode } });
      if (!tote) tote = await this.db.tote.create({ data: { code: toteCode, state: 'empty' } });
      const from = `${tote.locType}${tote.locRef ? ':' + tote.locRef : ''}`;
      if (tote.locType === 'slot' && kind !== 'slot' && tote.locRef) {
        await this.db.slot.updateMany({ where: { code: tote.locRef, toteCode }, data: { status: 'empty', toteCode: null } });
        this.bus.emit('slot', { code: tote.locRef, status: 'empty' });
      }
      if (kind === 'slot') {
        await this.db.slot.update({ where: { code: locRef }, data: { status: 'occupied', toteCode } });
        this.bus.emit('slot', { code: locRef, status: 'occupied', fill: tote.state });
      }
      await this.db.tote.update({ where: { code: toteCode }, data: { locType: kind, locRef } });
      await this.db.toteMove.create({ data: { toteCode, from, to, taskCode: taskCode ?? null } });
    });
  }

  onTaskDone(code: string) {
    this.run(async () => {
      const t = await this.db.task.update({ where: { code }, data: { status: 'done', finishedAt: new Date() } });
      this.bus.emit('task', t);
      if (t.type === 'TRANSPORT') await this.createPutaway(t.toteCode, 'inbound', 'PUTAWAY');
      else if (t.type === 'RETRIEVE') {
        const st = +t.to.split(':')[1];
        await this.db.pick.updateMany({ where: { toteCode: t.toteCode, status: 'planned', taskCode: t.code }, data: { status: 'at_station', stationId: st } });
        this.bus.emit('station', { id: st });
      }
    });
  }

  onTaskFailed(code: string, reason: string) {
    this.run(async () => {
      const t = await this.db.task.update({ where: { code }, data: { status: 'failed', error: reason, finishedAt: new Date() } });
      this.bus.emit('task', t);
      await this.raiseAlarm('error', t.robotId || '调度', `任务 ${code} 失败：${reason}`, `fail:${code}`);
    });
  }

  onToteFull(cellId: string, toteCode: string) {
    this.run(async () => {
      const sku = this.cellSku.get(cellId);
      const now = new Date();
      const tote = await this.db.tote.update({
        where: { code: toteCode },
        data: { state: 'full', skuCode: sku, qty: this.units.get(sku) || 100, batch: `${cellId}-${ymd(now)}`, machine: cellId, producedAt: now },
      });
      this.bump(cellId, 'totes');
      await this.createTask('TRANSPORT', toteCode, `cell:${tote.locRef}`, 'inbound');
    });
  }

  onShot(cellId: string, ng: boolean) { this.bump(cellId, 'inspected'); if (ng) this.bump(cellId, 'ng'); }

  onStationAuto(stationId: number, toteCode: string) {
    this.run(() => this.confirmPickInner(stationId, toteCode, null, '仿真操作员', true)).catch(() => undefined);
  }

  onAlarm(level: 'info' | 'warn' | 'error', source: string, message: string, key: string) {
    this.run(() => this.raiseAlarm(level, source, message, key));
  }

  private bump(cell: string, k: 'inspected' | 'ng' | 'totes') {
    const key = `${ymd()}|${cell}`;
    const v = this.prod.get(key) || { inspected: 0, ng: 0, totes: 0 };
    v[k]++; this.prod.set(key, v);
  }

  async raiseAlarm(level: string, source: string, message: string, key?: string) {
    if (key) {
      const exist = await this.db.alarm.findFirst({ where: { key, acked: false, at: { gte: new Date(Date.now() - 30 * 60000) } } });
      if (exist) return;
    }
    const a = await this.db.alarm.create({ data: { level, source, message, key: key ?? null } });
    this.bus.emit('alarm', a);
  }

  // ============================================================ 定时任务
  private async every5s() {
    // 产线计数写库
    for (const [key, v] of this.prod) {
      const [day, cell] = key.split('|');
      await this.db.productionCount.upsert({
        where: { day_cell: { day, cell } },
        create: { day, cell, ...v },
        update: { inspected: { increment: v.inspected }, ng: { increment: v.ng }, totes: { increment: v.totes } },
      });
    }
    this.prod.clear();
    // 待分配箱位的上架任务
    for (const t of await this.db.task.findMany({ where: { status: 'pending', to: 'unassigned' }, take: 20 })) {
      const slot = await this.allocateSlot(await this.toteZone(t.toteCode));
      if (!slot) { await this.raiseAlarm('warn', '库位', '货架没有空箱位，上架任务在等待', 'no-slot'); break; }
      const u = await this.db.task.update({ where: { id: t.id }, data: { to: `slot:${slot}`, note: null } });
      this.fleet.submit(this.toFleet(u));
    }
    // 空箱补给：回流架上空箱少于 3 个时，从货架取存着的空箱
    const load = await this.standLoad();
    if (load < STAND.low) {   // 11-21 连廊输送线时 8（原 3）
      const empties = await this.db.tote.findMany({ where: { locType: 'slot', state: 'empty' }, take: 6 });
      // 11-21 空箱收支：货架里一个备用空箱都没有了还要补，说明下游腾空箱的速度跟不上注塑出箱（注塑机接着就会等空箱），报出来让计划 / 仓库处理
      if (!empties.length) await this.raiseAlarm('warn', '空箱', '货架里没有备用空箱了：下游腾出空箱的速度跟不上注塑出箱，注塑机会等空箱', 'no-spare-empty');
      const slots = await this.db.slot.findMany({ where: { code: { in: empties.map((t) => t.locRef) }, status: 'occupied', locked: false } });
      for (const s of slots.slice(0, STAND.low - load)) {
        await this.db.slot.update({ where: { code: s.code }, data: { status: 'reserved_out' } });
        this.bus.emit('slot', { code: s.code, status: 'reserved_out' });
        await this.createTask('EMPTY_SUPPLY', s.toteCode, `slot:${s.code}`, 'stand', { priority: 7, fill: 0 });
      }
    }
    // 超时提醒
    const old = await this.db.task.findMany({ where: { status: 'pending', createdAt: { lt: new Date(Date.now() - 15 * 60000) } }, take: 5 });
    for (const t of old) await this.raiseAlarm('warn', '任务', `任务 ${t.code} 等待超过 15 分钟`, `old:${t.code}`);
    // 缺货的出库单重新分配
    if (Math.random() < 0.2) for (const o of await this.db.outboundOrder.findMany({ where: { status: 'short' }, take: 10 })) await this.allocateOrder(o.id);
  }

  private async every60s() {
    const sim: any = this.fleet;
    if (sim.takeDistance) {
      for (const r of sim.takeDistance()) await this.db.robot.update({ where: { id: r.id }, data: { odometer: { increment: r.dist }, runSeconds: r.run } }).catch(() => undefined);
    }
    const today = ymd();
    if (today !== this.day) { this.day = today; sim.resetToday?.(); }
  }

  /** 仿真订单：按入库速度和库存高低自动下出库单，让仿真里库存保持在六成多 */
  private async simOrders() {
    if ((await this.getSetting('sim.autoOrders', '1')) !== '1') return;
    if ((await this.db.task.count({ where: { type: 'RETRIEVE', status: 'pending' } })) >= 10) return;
    const total = await this.db.slot.count();
    const occ = (await this.db.slot.count({ where: { status: { in: ['occupied', 'reserved_out'] } } })) / total;
    const speed = +(await this.getSetting('sim.speed', '1'));
    const factor = Math.max(0.3, Math.min(2, 1 + (occ - 0.62) * 6));
    this.orderAcc += 0.85 * (20 / 350) * 15 * speed * factor;
    let guard = 0;
    while (this.orderAcc >= 1 && guard++ < 6) {
      const stock = await this.db.tote.groupBy({ by: ['skuCode'], where: { locType: 'slot', skuCode: { not: null }, qty: { gt: 0 } }, _sum: { qty: true } });
      if (!stock.length) break;
      const pick = stock[Math.floor(Math.random() * stock.length)];
      const units = this.units.get(pick.skuCode) || 100;
      const totes = 0.6 + Math.random() * 1.2;
      const qty = Math.max(1, Math.min(pick._sum.qty, Math.round(units * totes)));
      await this.createOrderInner({ customer: '仿真客户', lines: [{ skuCode: pick.skuCode, qty }] }, '仿真', true);
      this.orderAcc -= totes;
    }
  }

  async getSetting(key: string, def: string) { return (await this.db.setting.findUnique({ where: { key } }))?.value ?? def; }
  async setSetting(key: string, value: string) { await this.db.setting.upsert({ where: { key }, create: { key, value }, update: { value } }); }

  // ============================================================ 出库
  createOrder(body: { customer?: string; lines: Array<{ skuCode: string; qty: number }> }, user: string) {
    return this.run(() => this.createOrderInner(body, user, false));
  }

  private async createOrderInner(body: { customer?: string; lines: Array<{ skuCode: string; qty: number }> }, user: string, simulated: boolean) {
    const lines = (body.lines || []).filter((l) => l.skuCode && +l.qty > 0);
    if (!lines.length) throw new BadRequestException('出库单至少要有一行，数量大于 0');
    for (const l of lines) if (!this.units.has(l.skuCode)) throw new BadRequestException(`物料 ${l.skuCode} 不存在`);
    const day = ymd().slice(2);
    const cnt = await this.db.outboundOrder.count({ where: { code: { startsWith: `CK${day}` } } });
    const order = await this.db.outboundOrder.create({
      data: { code: `CK${day}${String(cnt + 1).padStart(4, '0')}`, customer: body.customer || '', createdBy: user, simulated, lines: { create: lines.map((l) => ({ skuCode: l.skuCode, qty: Math.round(+l.qty) })) } },
    });
    if (!simulated) await this.audit.log(user, '新建出库单', order.code, lines);
    await this.allocateOrder(order.id);
    this.bus.emit('order', { id: order.id });
    return this.db.outboundOrder.findUnique({ where: { id: order.id }, include: { lines: true } });
  }

  /** 按生产日期先进先出分配箱子，每个箱子生成一个出库取箱任务 */
  private async allocateOrder(id: number) {
    const order = await this.db.outboundOrder.findUnique({ where: { id }, include: { lines: true } });
    if (!order || ['done', 'cancelled'].includes(order.status)) return;
    let short = false;
    for (const line of order.lines) {
      let need = line.qty - line.allocatedQty;
      if (need <= 0) continue;
      const totes = await this.db.tote.findMany({ where: { skuCode: line.skuCode, locType: 'slot', qty: { gt: 0 } }, orderBy: { producedAt: 'asc' }, take: 80 });
      const slots = await this.db.slot.findMany({ where: { code: { in: totes.map((t) => t.locRef) } } });
      const okSlot = new Map(slots.filter((s) => s.status === 'occupied' && !s.locked).map((s) => [s.code, s]));
      for (const tote of totes) {
        if (need <= 0) break;
        if (!okSlot.has(tote.locRef)) continue;
        const qty = Math.min(need, tote.qty);
        const station = await this.chooseStation();
        await this.db.slot.update({ where: { code: tote.locRef }, data: { status: 'reserved_out' } });
        this.bus.emit('slot', { code: tote.locRef, status: 'reserved_out' });
        const task = await this.createTask('RETRIEVE', tote.code, `slot:${tote.locRef}`, `station:${station}`, { orderId: order.id, fill: Math.min(1, tote.qty / (this.units.get(tote.skuCode) || 100)) });
        await this.db.pick.create({ data: { lineId: line.id, orderId: order.id, toteCode: tote.code, qty, taskCode: task.code } });
        await this.db.orderLine.update({ where: { id: line.id }, data: { allocatedQty: { increment: qty } } });
        need -= qty;
      }
      if (need > 0) short = true;
    }
    const status = short ? 'short' : 'picking';
    if (order.status !== status) await this.db.outboundOrder.update({ where: { id }, data: { status } });
    if (short && !order.simulated) await this.raiseAlarm('warn', '出库', `出库单 ${order.code} 库存不足，已分配的先出库，到货后自动补分配`, `short:${order.code}`);
  }

  private async chooseStation() {
    const open = await this.db.station.findMany({ where: { open: true } });
    const ids = open.length ? open.map((s) => s.id) : [1, 2, 3];
    const tasks = await this.db.task.findMany({ where: { type: 'RETRIEVE', status: { in: ACTIVE } }, select: { to: true } });
    const load = new Map(ids.map((i) => [i, 0]));
    for (const t of tasks) { const n = +t.to.split(':')[1]; if (load.has(n)) load.set(n, load.get(n) + 1); }
    return [...load.entries()].sort((a, b) => a[1] - b[1] || a[0] - b[0])[0][0];
  }

  cancelOrder(id: number, user: string) {
    return this.run(async () => {
      const order = await this.db.outboundOrder.findUnique({ where: { id }, include: { lines: true } });
      if (!order) throw new NotFoundException('出库单不存在');
      if (['done', 'cancelled'].includes(order.status)) throw new BadRequestException('这张出库单已经结束');
      let kept = 0;
      for (const p of await this.db.pick.findMany({ where: { orderId: id, status: 'planned' } })) {
        const task = p.taskCode ? await this.db.task.findUnique({ where: { code: p.taskCode } }) : null;
        if (task && task.status === 'pending' && this.fleet.cancel(task.code)) {
          await this.db.task.update({ where: { id: task.id }, data: { status: 'cancelled', finishedAt: new Date(), note: '出库单取消' } });
          const slotCode = task.from.slice(5);
          await this.db.slot.update({ where: { code: slotCode }, data: { status: 'occupied' } });
          this.bus.emit('slot', { code: slotCode, status: 'occupied' });
          await this.db.pick.update({ where: { id: p.id }, data: { status: 'cancelled' } });
          await this.db.orderLine.update({ where: { id: p.lineId }, data: { allocatedQty: { decrement: p.qty } } });
          this.bus.emit('task', { ...task, status: 'cancelled' });
        } else kept++;
      }
      await this.db.outboundOrder.update({ where: { id }, data: { status: 'cancelled', finishedAt: new Date() } });
      await this.audit.log(user, '取消出库单', order.code, kept ? `${kept} 个箱子已在途，送到工作站后按正常流程回库` : '');
      this.bus.emit('order', { id });
      return { kept };
    });
  }

  // ============================================================ 工作站
  confirmPick(stationId: number, toteCode: string, qty: number | null, user: string) {
    return this.run(() => this.confirmPickInner(stationId, toteCode, qty, user, false));
  }

  private async confirmPickInner(stationId: number, toteCode: string, qty: number | null, user: string, auto: boolean) {
    const tote = await this.db.tote.findUnique({ where: { code: toteCode } });
    if (!tote || tote.locType !== 'station' || !tote.locRef?.startsWith(`${stationId}:`)) throw new BadRequestException('这个箱子不在该工作站');
    const active = await this.db.task.count({ where: { toteCode, status: { in: ACTIVE } } });
    if (active) throw new BadRequestException('这个箱子已经确认过，正在回库');
    if (!auto) {
      const st = await this.db.station.findUnique({ where: { id: stationId } });
      if (st?.mode === 'auto') throw new BadRequestException('工作站处于自动（仿真）模式，请先切换到人工模式');
    }
    const picks = await this.db.pick.findMany({ where: { toteCode, status: 'at_station' }, include: { line: true } });
    let left = tote.qty;
    for (const [i, p] of picks.entries()) {
      const want = i === 0 && qty != null ? Math.round(qty) : p.qty;
      const q = Math.max(0, Math.min(want, left));
      left -= q;
      await this.db.pick.update({ where: { id: p.id }, data: { pickedQty: q, status: 'done', doneAt: new Date(), doneBy: user } });
      await this.db.orderLine.update({ where: { id: p.lineId }, data: { pickedQty: { increment: q } } });
      await this.finishOrderIfDone(p.orderId);
    }
    const units = tote.skuCode ? this.units.get(tote.skuCode) || 100 : 100;
    const from = `station:${tote.locRef}`;
    if (left <= 0) {
      await this.db.tote.update({ where: { code: toteCode }, data: { qty: 0, state: 'empty', skuCode: null, batch: null, machine: null, producedAt: null } });
      this.fleet.setToteFill(toteCode, 0, false);
      await this.returnEmpty(toteCode, from);
    } else {
      await this.db.tote.update({ where: { code: toteCode }, data: { qty: left, state: 'partial' } });
      this.fleet.setToteFill(toteCode, Math.min(1, left / units), true);
      await this.createPutaway(toteCode, from, 'RETURN');
    }
    if (!auto) await this.audit.log(user, '确认拣选', toteCode, { station: stationId, picked: tote.qty - left, left });
    this.bus.emit('station', { id: stationId });
    return { picked: tote.qty - left, left };
  }

  private async finishOrderIfDone(orderId: number) {
    const o = await this.db.outboundOrder.findUnique({ where: { id: orderId }, include: { lines: true } });
    if (!o || o.status === 'done') return;
    if (o.lines.every((l) => l.pickedQty >= l.qty)) {
      await this.db.outboundOrder.update({ where: { id: orderId }, data: { status: 'done', finishedAt: new Date() } });
      this.bus.emit('order', { id: orderId });
    }
  }

  setStationMode(id: number, mode: 'auto' | 'manual', user: string) {
    return this.run(async () => {
      if (!['auto', 'manual'].includes(mode)) throw new BadRequestException('模式只能是 auto 或 manual');
      await this.db.station.update({ where: { id }, data: { mode } });
      this.fleet.setStationAuto(id, mode === 'auto');
      await this.audit.log(user, '切换工作站模式', `工作站 ${id}`, mode === 'auto' ? '自动（仿真操作员）' : '人工');
      this.bus.emit('station', { id });
    });
  }

  // ============================================================ 任务、库位、设备控制
  cancelTask(code: string, user: string) {
    return this.run(async () => {
      const t = await this.db.task.findUnique({ where: { code } });
      if (!t) throw new NotFoundException('任务不存在');
      if (t.type !== 'RETRIEVE') throw new BadRequestException('只有还没开始的出库取箱任务能取消；入库和回库任务要等箱子放到货架');
      if (t.status !== 'pending' || !this.fleet.cancel(code)) throw new BadRequestException('任务已经开始执行，不能取消');
      await this.db.task.update({ where: { code }, data: { status: 'cancelled', finishedAt: new Date(), note: `${user} 取消` } });
      const slot = t.from.slice(5);
      await this.db.slot.update({ where: { code: slot }, data: { status: 'occupied' } });
      this.bus.emit('slot', { code: slot, status: 'occupied' });
      for (const p of await this.db.pick.findMany({ where: { taskCode: code, status: 'planned' } })) {
        await this.db.pick.update({ where: { id: p.id }, data: { status: 'cancelled' } });
        await this.db.orderLine.update({ where: { id: p.lineId }, data: { allocatedQty: { decrement: p.qty } } });
        await this.db.outboundOrder.update({ where: { id: p.orderId }, data: { status: 'short' } });
      }
      await this.audit.log(user, '取消任务', code);
      this.bus.emit('task', { ...t, status: 'cancelled' });
    });
  }

  retryTask(code: string, user: string) {
    return this.run(async () => {
      const t = await this.db.task.findUnique({ where: { code } });
      if (!t) throw new NotFoundException('任务不存在');
      if (t.status !== 'failed') throw new BadRequestException('只有失败的任务能重试');
      const u = await this.db.task.update({ where: { code }, data: { status: 'pending', error: null, robotId: null, finishedAt: null } });
      this.fleet.submit(this.toFleet(u));
      await this.audit.log(user, '重试任务', code);
      this.bus.emit('task', u);
    });
  }

  setPriority(code: string, priority: number, user: string) {
    return this.run(async () => {
      const p = Math.max(1, Math.min(9, Math.round(+priority)));
      const t = await this.db.task.findUnique({ where: { code } });
      if (!t) throw new NotFoundException('任务不存在');
      if (t.status !== 'pending') throw new BadRequestException('只有待执行的任务能调整优先级');
      const u = await this.db.task.update({ where: { code }, data: { priority: p } });
      if (u.to !== 'unassigned') this.fleet.submit(this.toFleet(u));
      await this.audit.log(user, '调整任务优先级', code, `${t.priority} → ${p}`);
      this.bus.emit('task', u);
    });
  }

  setSlotLock(code: string, locked: boolean, reason: string, user: string) {
    return this.run(async () => {
      const s = await this.db.slot.findUnique({ where: { code } });
      if (!s) throw new NotFoundException('箱位不存在');
      if (locked && s.status.startsWith('reserved')) throw new BadRequestException('箱位有进行中的任务，任务完成后再锁定');
      await this.db.slot.update({ where: { code }, data: { locked, lockReason: locked ? reason || '人工锁定' : null } });
      await this.audit.log(user, locked ? '锁定箱位' : '解锁箱位', code, reason || '');
      this.bus.emit('slot', { code, status: s.status, locked });
    });
  }

  setRobotEnabled(id: string, enabled: boolean, user: string) {
    return this.run(async () => {
      await this.db.robot.update({ where: { id }, data: { enabled } });
      this.fleet.setRobotEnabled(id, enabled);
      await this.audit.log(user, enabled ? '恢复设备' : '暂停设备', id, enabled ? '' : '当前作业完成后停下');
    });
  }

  setCellSku(id: string, skuCode: string, user: string) {
    return this.run(async () => {
      if (!this.units.has(skuCode)) throw new BadRequestException('物料不存在');
      await this.db.cell.update({ where: { id }, data: { skuCode } });
      this.cellSku.set(id, skuCode);
      await this.audit.log(user, '设置注塑机生产物料', id, skuCode);
    });
  }

  setSim(body: { speed?: number; autoOrders?: boolean }, user: string) {
    return this.run(async () => {
      if (body.speed != null) { const s = Math.max(0, Math.min(20, +body.speed)); await this.setSetting('sim.speed', String(s)); this.fleet.setSpeed(s); }
      if (body.autoOrders != null) await this.setSetting('sim.autoOrders', body.autoOrders ? '1' : '0');
      await this.audit.log(user, '修改仿真设置', '仿真', body);
    });
  }

  /** 产线接口：装箱线 / MES 报一箱装满（真实系统使用；仿真模式下由仿真产线调用 onToteFull） */
  productionToteFull(body: { cell: string; toteCode: string; skuCode?: string; qty?: number }, user: string) {
    return this.run(async () => {
      const tote = await this.db.tote.findUnique({ where: { code: body.toteCode } });
      if (!tote) throw new BadRequestException('周转箱不存在');
      if (tote.locType === 'slot') throw new BadRequestException('这个周转箱在货架上，不能报满箱');
      const ref = tote.locRef?.startsWith(body.cell) ? tote.locRef : `${body.cell}:buf0`;
      const sku = body.skuCode || this.cellSku.get(body.cell);
      if (!this.units.has(sku)) throw new BadRequestException('物料不存在');
      const now = new Date();
      await this.db.tote.update({ where: { code: body.toteCode }, data: { state: 'full', skuCode: sku, qty: body.qty ?? this.units.get(sku), batch: `${body.cell}-${ymd(now)}`, machine: body.cell, producedAt: now, locType: 'cell', locRef: ref } });
      const t = await this.createTask('TRANSPORT', body.toteCode, `cell:${ref}`, 'inbound');
      await this.audit.log(user, '产线报满箱', body.toteCode, body);
      return t;
    });
  }

  ackAlarm(id: number, user: string) {
    return this.run(async () => {
      await this.db.alarm.update({ where: { id }, data: { acked: true, ackedBy: user, ackedAt: new Date() } });
      await this.audit.log(user, '确认告警', String(id));
    });
  }
}
