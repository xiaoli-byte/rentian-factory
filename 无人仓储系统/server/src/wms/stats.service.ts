import { Inject, Injectable } from '@nestjs/common';
import { PrismaService } from '../common/prisma.service';
import { FLEET, FleetAdapter } from '../fleet/fleet.types';

const startOfDay = (d = new Date()) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const dayKey = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

/** 运行总览用的统计数据 */
@Injectable()
export class StatsService {
  private dailyCache: { at: number; data: unknown } = { at: 0, data: null };
  constructor(private db: PrismaService, @Inject(FLEET) private fleet: FleetAdapter) {}

  async overview() {
    const db = this.db, s = startOfDay();
    const [created, done, failed, running, pending, inbound, outbound, picks, occupied, reserved, empty, locked, totalSlots, prod, alarms] = await Promise.all([
      db.task.count({ where: { createdAt: { gte: s } } }),
      db.task.count({ where: { status: 'done', finishedAt: { gte: s } } }),
      db.task.count({ where: { status: 'failed', finishedAt: { gte: s } } }),
      db.task.count({ where: { status: { in: ['assigned', 'running'] } } }),
      db.task.count({ where: { status: 'pending' } }),
      db.task.count({ where: { status: 'done', type: 'PUTAWAY', finishedAt: { gte: s } } }),
      db.task.count({ where: { status: 'done', type: 'RETRIEVE', finishedAt: { gte: s } } }),
      db.pick.count({ where: { status: 'done', doneAt: { gte: s } } }),
      db.slot.count({ where: { status: 'occupied' } }),
      db.slot.count({ where: { status: { in: ['reserved_in', 'reserved_out'] } } }),
      db.slot.count({ where: { status: 'empty', locked: false } }),
      db.slot.count({ where: { locked: true } }),
      db.slot.count(),
      db.productionCount.aggregate({ where: { day: dayKey(new Date()).replace(/-/g, '') }, _sum: { inspected: true, ng: true, totes: true } }),
      db.alarm.count({ where: { acked: false } }),
    ]);
    const robots = this.fleet.robots();
    const dist: Record<string, number> = { busy: 0, idle: 0, charging: 0, paused: 0, fault: 0, offline: 0 };
    for (const r of robots) dist[r.status] = (dist[r.status] || 0) + 1;
    const doneOfCreated = await db.task.count({ where: { createdAt: { gte: s }, status: 'done' } });
    return {
      mode: this.fleet.name === 'sim' ? '仿真' : '实机',
      tasks: { created, done, failed, running, pending, rate: created ? doneOfCreated / created : 0 },
      flow: { inbound, outbound, picks },
      slots: { total: totalSlots, occupied, reserved, empty, locked },
      production: { inspected: prod._sum.inspected || 0, ng: prod._sum.ng || 0, totes: prod._sum.totes || 0 },
      robots: { total: robots.length, dist },
      alarms,
    };
  }

  /** 近 N 天每天完成的任务数（按类型） */
  async daily(days = 7) {
    if (Date.now() - this.dailyCache.at < 30000 && this.dailyCache.data) return this.dailyCache.data;
    const from = startOfDay(new Date(Date.now() - (days - 1) * 86400000));
    const rows = await this.db.task.findMany({ where: { finishedAt: { gte: from }, status: { in: ['done', 'failed'] } }, select: { type: true, status: true, finishedAt: true } });
    const out: Array<{ day: string; done: number; failed: number; byType: Record<string, number> }> = [];
    for (let i = 0; i < days; i++) out.push({ day: dayKey(new Date(from.getTime() + i * 86400000)), done: 0, failed: 0, byType: {} });
    const idx = new Map(out.map((d, i) => [d.day, i]));
    for (const r of rows) {
      const d = out[idx.get(dayKey(r.finishedAt))];
      if (!d) continue;
      if (r.status === 'done') { d.done++; d.byType[r.type] = (d.byType[r.type] || 0) + 1; } else d.failed++;
    }
    this.dailyCache = { at: Date.now(), data: out };
    return out;
  }

  /** 进行中的任务和已等待/执行时长 */
  async runningTasks(limit = 12) {
    const rows = await this.db.task.findMany({ where: { status: { in: ['pending', 'assigned', 'running'] } }, orderBy: [{ status: 'desc' }, { createdAt: 'asc' }], take: limit });
    const now = Date.now();
    return rows.map((t) => ({ ...t, ageSec: Math.round((now - t.createdAt.getTime()) / 1000), runSec: t.startedAt ? Math.round((now - t.startedAt.getTime()) / 1000) : 0 }));
  }

  async robots() {
    const db = await this.db.robot.findMany();
    const live = new Map(this.fleet.robots().map((r) => [r.id, r]));
    return db.map((r) => ({ ...r, ...live.get(r.id), model: r.model, odometer: Math.round(r.odometer) }));
  }
}
