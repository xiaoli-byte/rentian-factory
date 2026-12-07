import { BadRequestException, Body, Controller, Get, Inject, NotFoundException, Param, ParseIntPipe, Post, Query, Req } from '@nestjs/common';
import { JwtUser, Roles } from '../auth/auth';
import { AuditService } from '../common/audit.service';
import { PrismaService } from '../common/prisma.service';
import { FLEET, FleetAdapter } from '../fleet/fleet.types';
import { allCells, allSlots, layoutJson } from '../layout/layout';
import { StatsService } from '../wms/stats.service';
import { WmsService } from '../wms/wms.service';

type R = { user: JwtUser };
const page = (q: any) => { const p = Math.max(1, +q.page || 1), s = Math.min(200, Math.max(1, +q.pageSize || 20)); return { skip: (p - 1) * s, take: s }; };
const SLOT_ORDER = allSlots().map((s) => s.code);
const CELL_GEO = new Map(allCells().map((c) => [c.id, c]));

@Controller()
export class LayoutController {
  @Get('layout') layout() { return layoutJson(); }
}

@Controller('slots')
export class SlotsController {
  constructor(private db: PrismaService, private wms: WmsService) {}

  /**
   * 全部箱位状态，一个字符一个箱位，顺序同 layout 生成规则。
   * bits：0 空 1 有箱 2 预留入库 3 预留出库，锁定的写 L（旧格式，保留兼容）
   * status：同上但不含锁定；locked：1 锁定；fill：箱里装载 - 无箱 f 满箱 p 余箱 e 空箱
   */
  @Get('bitmap')
  async bitmap() {
    const [rows, totes] = await Promise.all([
      this.db.slot.findMany({ select: { code: true, status: true, locked: true, toteCode: true } }),
      this.db.tote.findMany({ where: { locType: 'slot' }, select: { code: true, state: true } }),
    ]);
    const m = new Map(rows.map((r) => [r.code, r]));
    const ts = new Map(totes.map((t) => [t.code, t.state]));
    const ch: Record<string, string> = { empty: '0', occupied: '1', reserved_in: '2', reserved_out: '3' };
    const fc: Record<string, string> = { full: 'f', partial: 'p', empty: 'e' };
    const list = SLOT_ORDER.map((c) => m.get(c));
    return {
      order: 'layout',
      bits: list.map((r) => (!r ? '0' : r.locked ? 'L' : ch[r.status] ?? '0')).join(''),
      status: list.map((r) => (r ? ch[r.status] ?? '0' : '0')).join(''),
      locked: list.map((r) => (r?.locked ? '1' : '0')).join(''),
      fill: list.map((r) => (r?.toteCode ? fc[ts.get(r.toteCode) ?? ''] ?? 'f' : '-')).join(''),
    };
  }

  @Get('rack/:rack')
  async rack(@Param('rack', ParseIntPipe) rack: number) {
    const slots = await this.db.slot.findMany({ where: { rack }, orderBy: [{ side: 'asc' }, { level: 'desc' }, { col: 'asc' }] });
    const totes = await this.db.tote.findMany({ where: { code: { in: slots.map((s) => s.toteCode).filter(Boolean) } } });
    const tm = new Map(totes.map((t) => [t.code, t]));
    return slots.map((s) => ({ ...s, tote: s.toteCode ? tm.get(s.toteCode) : null }));
  }

  @Get()
  async list(@Query() q: any) {
    const where: any = {};
    if (q.aisle != null && q.aisle !== '') where.aisle = +q.aisle;
    if (q.rack) where.rack = +q.rack;
    if (q.status) where.status = q.status;
    if (q.locked === '1') where.locked = true;
    if (q.q) where.code = { contains: q.q };
    const [total, rows] = await Promise.all([this.db.slot.count({ where }), this.db.slot.findMany({ where, orderBy: { code: 'asc' }, ...page(q) })]);
    return { total, rows };
  }

  @Get(':code')
  async one(@Param('code') code: string) {
    const s = await this.db.slot.findUnique({ where: { code } });
    if (!s) throw new NotFoundException('箱位不存在');
    const tote = s.toteCode ? await this.db.tote.findUnique({ where: { code: s.toteCode } }) : null;
    const moves = await this.db.toteMove.findMany({ where: { OR: [{ to: `slot:${code}` }, { from: `slot:${code}` }] }, orderBy: { id: 'desc' }, take: 20 });
    return { ...s, tote, moves };
  }

  @Roles('manager') @Post(':code/lock')
  lock(@Param('code') code: string, @Body() b: { reason?: string }, @Req() req: R) { return this.wms.setSlotLock(code, true, b?.reason || '', req.user.displayName); }

  @Roles('manager') @Post(':code/unlock')
  unlock(@Param('code') code: string, @Req() req: R) { return this.wms.setSlotLock(code, false, '', req.user.displayName); }
}

@Controller()
export class InventoryController {
  constructor(private db: PrismaService) {}

  @Get('skus') skus() { return this.db.sku.findMany({ orderBy: { code: 'asc' } }); }

  @Get('inventory/summary')
  async summary() {
    const skus = await this.db.sku.findMany();
    const g = await this.db.tote.groupBy({ by: ['skuCode', 'state'], where: { locType: 'slot', skuCode: { not: null } }, _count: { _all: true }, _sum: { qty: true }, _min: { producedAt: true } });
    return skus.map((s) => {
      const rows = g.filter((x) => x.skuCode === s.code);
      const oldest = rows.map((r) => r._min.producedAt).filter(Boolean).sort((a, b) => +a - +b)[0] ?? null;
      return {
        ...s,
        totes: rows.reduce((a, r) => a + r._count._all, 0),
        partialTotes: rows.filter((r) => r.state === 'partial').reduce((a, r) => a + r._count._all, 0),
        qty: rows.reduce((a, r) => a + (r._sum.qty || 0), 0),
        oldest,
      };
    });
  }

  @Get('totes')
  async totes(@Query() q: any) {
    const where: any = {};
    if (q.q) where.code = { contains: q.q };
    if (q.sku) where.skuCode = q.sku;
    if (q.state) where.state = q.state;
    if (q.locType) where.locType = q.locType;
    if (q.batch) where.batch = { contains: q.batch };
    if (q.machine) where.machine = q.machine;
    const [total, rows] = await Promise.all([this.db.tote.count({ where }), this.db.tote.findMany({ where, orderBy: [{ producedAt: 'asc' }, { code: 'asc' }], ...page(q) })]);
    return { total, rows };
  }

  @Get('totes/:code')
  async tote(@Param('code') code: string) {
    const t = await this.db.tote.findUnique({ where: { code } });
    if (!t) throw new NotFoundException('周转箱不存在');
    const [moves, picks, tasks] = await Promise.all([
      this.db.toteMove.findMany({ where: { toteCode: code }, orderBy: { id: 'desc' }, take: 100 }),
      this.db.pick.findMany({ where: { toteCode: code }, orderBy: { id: 'desc' }, take: 20 }),
      this.db.task.findMany({ where: { toteCode: code }, orderBy: { id: 'desc' }, take: 20 }),
    ]);
    return { ...t, moves, picks, tasks };
  }
}

@Controller('cells')
export class CellsController {
  constructor(private db: PrismaService, private wms: WmsService) {}
  @Get()
  async list() {
    const d = new Date(), day = `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;
    const [cells, counts, skus] = await Promise.all([this.db.cell.findMany({ orderBy: { id: 'asc' } }), this.db.productionCount.findMany({ where: { day } }), this.db.sku.findMany()]);
    const cm = new Map(counts.map((c) => [c.cell, c])), sm = new Map(skus.map((s) => [s.code, s]));
    return cells.map((c) => { const g = CELL_GEO.get(c.id); return { ...c, row: g?.row ?? '', size: g?.size ?? '', moved: g?.moved ?? false, sku: sm.get(c.skuCode) ?? null, today: cm.get(c.id) ?? { inspected: 0, ng: 0, totes: 0 } }; });
  }
  @Roles('manager') @Post(':id/sku')
  setSku(@Param('id') id: string, @Body() b: { skuCode: string }, @Req() req: R) { return this.wms.setCellSku(id, b?.skuCode, req.user.displayName); }
}

@Controller('tasks')
export class TasksController {
  constructor(private db: PrismaService, private wms: WmsService) {}
  @Get()
  async list(@Query() q: any) {
    const where: any = {};
    if (q.status) where.status = { in: String(q.status).split(',') };
    if (q.type) where.type = { in: String(q.type).split(',') };
    if (q.robot) where.robotId = q.robot;
    if (q.q) where.OR = [{ code: { contains: q.q } }, { toteCode: { contains: q.q } }, { from: { contains: q.q } }, { to: { contains: q.q } }];
    if (q.from || q.to) where.createdAt = { ...(q.from ? { gte: new Date(q.from) } : {}), ...(q.to ? { lte: new Date(q.to) } : {}) };
    const [total, rows] = await Promise.all([this.db.task.count({ where }), this.db.task.findMany({ where, orderBy: { id: 'desc' }, ...page(q) })]);
    return { total, rows };
  }
  @Get(':code')
  async one(@Param('code') code: string) {
    const t = await this.db.task.findUnique({ where: { code } });
    if (!t) throw new NotFoundException('任务不存在');
    const moves = await this.db.toteMove.findMany({ where: { taskCode: code }, orderBy: { id: 'asc' } });
    const order = t.orderId ? await this.db.outboundOrder.findUnique({ where: { id: t.orderId } }) : null;
    return { ...t, moves, order };
  }
  @Roles('manager') @Post(':code/cancel') cancel(@Param('code') code: string, @Req() req: R) { return this.wms.cancelTask(code, req.user.displayName); }
  @Roles('manager') @Post(':code/retry') retry(@Param('code') code: string, @Req() req: R) { return this.wms.retryTask(code, req.user.displayName); }
  @Roles('manager') @Post(':code/priority') prio(@Param('code') code: string, @Body() b: { priority: number }, @Req() req: R) { return this.wms.setPriority(code, b?.priority, req.user.displayName); }
}

@Controller('orders')
export class OrdersController {
  constructor(private db: PrismaService, private wms: WmsService) {}
  @Get()
  async list(@Query() q: any) {
    const where: any = {};
    if (q.status) where.status = { in: String(q.status).split(',') };
    if (q.simulated === '0') where.simulated = false;
    if (q.q) where.OR = [{ code: { contains: q.q } }, { customer: { contains: q.q } }];
    const [total, rows] = await Promise.all([this.db.outboundOrder.count({ where }), this.db.outboundOrder.findMany({ where, orderBy: { id: 'desc' }, include: { lines: true }, ...page(q) })]);
    return { total, rows };
  }
  @Get(':id')
  async one(@Param('id', ParseIntPipe) id: number) {
    const o = await this.db.outboundOrder.findUnique({ where: { id }, include: { lines: { include: { picks: true } } } });
    if (!o) throw new NotFoundException('出库单不存在');
    return o;
  }
  @Roles('manager') @Post()
  create(@Body() b: { customer?: string; lines: Array<{ skuCode: string; qty: number }> }, @Req() req: R) { return this.wms.createOrder(b, req.user.displayName); }
  @Roles('manager') @Post(':id/cancel')
  cancel(@Param('id', ParseIntPipe) id: number, @Req() req: R) { return this.wms.cancelOrder(id, req.user.displayName); }
}

@Controller('stations')
export class StationsController {
  constructor(private db: PrismaService, private wms: WmsService) {}
  @Get()
  async list() {
    const [stations, totes, skus] = await Promise.all([this.db.station.findMany({ orderBy: { id: 'asc' } }), this.db.tote.findMany({ where: { locType: 'station' } }), this.db.sku.findMany()]);
    const sm = new Map(skus.map((s) => [s.code, s]));
    const picks = await this.db.pick.findMany({ where: { toteCode: { in: totes.map((t) => t.code) }, status: 'at_station' } });
    const orders = await this.db.outboundOrder.findMany({ where: { id: { in: picks.map((p) => p.orderId) } } });
    const om = new Map(orders.map((o) => [o.id, o]));
    const incoming = await this.db.task.findMany({ where: { type: 'RETRIEVE', status: { in: ['pending', 'assigned', 'running'] } }, select: { to: true, status: true } });
    const busy = await this.db.task.findMany({ where: { toteCode: { in: totes.map((t) => t.code) }, status: { in: ['pending', 'assigned', 'running'] } }, select: { toteCode: true } });
    const leaving = new Set(busy.map((b) => b.toteCode));
    return stations.map((s) => ({
      ...s,
      incoming: incoming.filter((t) => t.to === `station:${s.id}`).length,
      shelf: [0, 1].map((pos) => {
        const t = totes.find((x) => x.locRef === `${s.id}:${pos}`);
        if (!t) return null;
        return {
          pos, tote: t, sku: t.skuCode ? sm.get(t.skuCode) : null, leaving: leaving.has(t.code),
          picks: picks.filter((p) => p.toteCode === t.code).map((p) => ({ ...p, orderCode: om.get(p.orderId)?.code, customer: om.get(p.orderId)?.customer })),
        };
      }),
    }));
  }
  @Roles('operator', 'manager') @Post(':id/confirm')
  confirm(@Param('id', ParseIntPipe) id: number, @Body() b: { toteCode: string; qty?: number }, @Req() req: R) {
    if (!b?.toteCode) throw new BadRequestException('请扫描或选择周转箱');
    return this.wms.confirmPick(id, b.toteCode, b.qty == null || (b.qty as any) === '' ? null : +b.qty, req.user.displayName);
  }
  @Roles('manager') @Post(':id/mode')
  mode(@Param('id', ParseIntPipe) id: number, @Body() b: { mode: 'auto' | 'manual' }, @Req() req: R) { return this.wms.setStationMode(id, b?.mode, req.user.displayName); }
}

@Controller('robots')
export class RobotsController {
  constructor(private stats: StatsService, private wms: WmsService) {}
  @Get() list() { return this.stats.robots(); }
  @Roles('manager') @Post(':id/pause') pause(@Param('id') id: string, @Req() req: R) { return this.wms.setRobotEnabled(id, false, req.user.displayName); }
  @Roles('manager') @Post(':id/resume') resume(@Param('id') id: string, @Req() req: R) { return this.wms.setRobotEnabled(id, true, req.user.displayName); }
}

@Controller('stats')
export class StatsController {
  constructor(private stats: StatsService) {}
  @Get('overview') overview() { return this.stats.overview(); }
  @Get('daily') daily(@Query('days') days?: string) { return this.stats.daily(Math.min(31, Math.max(1, +days || 7))); }
  @Get('running') running() { return this.stats.runningTasks(20); }
}

@Controller('alarms')
export class AlarmsController {
  constructor(private db: PrismaService, private wms: WmsService) {}
  @Get()
  async list(@Query() q: any) {
    const where: any = {};
    if (q.acked === '0') where.acked = false;
    if (q.acked === '1') where.acked = true;
    const [total, rows] = await Promise.all([this.db.alarm.count({ where }), this.db.alarm.findMany({ where, orderBy: { id: 'desc' }, ...page(q) })]);
    return { total, rows };
  }
  @Post(':id/ack') ack(@Param('id', ParseIntPipe) id: number, @Req() req: R) { return this.wms.ackAlarm(id, req.user.displayName); }
}

@Controller('audit')
export class AuditController {
  constructor(private audit: AuditService) {}
  @Roles('manager') @Get() list(@Query() q: any) { return this.audit.list(q); }
}

@Controller()
export class SystemController {
  constructor(private wms: WmsService, @Inject(FLEET) private fleet: FleetAdapter) {}
  @Get('system/info')
  async info() {
    return {
      name: '稔田厂区无人仓储系统', version: '0.1.0', fleet: this.fleet.name, mode: this.fleet.name === 'sim' ? '仿真' : '实机',
      sim: { speed: +(await this.wms.getSetting('sim.speed', '1')), autoOrders: (await this.wms.getSetting('sim.autoOrders', '1')) === '1' },
      ready: this.wms.ready,
    };
  }
  @Post('system/sim')
  async sim(@Body() b: { speed?: number; autoOrders?: boolean }, @Req() req: R) {
    if (req.user.role !== 'admin') throw new BadRequestException('只有管理员能修改仿真设置');
    await this.wms.setSim(b || {}, req.user.displayName);
    return this.info();
  }
  /** 产线接口：装箱线或 MES 报一箱装满 */
  @Post('production/tote-full')
  toteFull(@Body() b: { cell: string; toteCode: string; skuCode?: string; qty?: number }, @Req() req: R) {
    if (req.user.role !== 'admin') throw new BadRequestException('产线接口只给系统账号或管理员调用');
    if (!b?.cell || !b?.toteCode) throw new BadRequestException('cell 和 toteCode 必填');
    return this.wms.productionToteFull(b, req.user.displayName);
  }
}
