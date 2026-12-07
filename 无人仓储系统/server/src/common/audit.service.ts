import { Injectable } from '@nestjs/common';
import { PrismaService } from './prisma.service';

/** 操作记录（谁、何时、做了什么）。表上有触发器，只能追加。 */
@Injectable()
export class AuditService {
  constructor(private db: PrismaService) {}

  async log(user: string, action: string, target = '', detail?: unknown) {
    await this.db.auditLog.create({
      data: { user, action, target, detail: detail == null ? '' : typeof detail === 'string' ? detail : JSON.stringify(detail) },
    });
  }

  async list(q: { user?: string; action?: string; from?: string; to?: string; page?: number; pageSize?: number }) {
    const where: any = {};
    if (q.user) where.user = { contains: q.user };
    if (q.action) where.action = { contains: q.action };
    if (q.from || q.to) where.at = { ...(q.from ? { gte: new Date(q.from) } : {}), ...(q.to ? { lte: new Date(q.to) } : {}) };
    const page = Math.max(1, +q.page || 1), pageSize = Math.min(200, Math.max(1, +q.pageSize || 50));
    const [total, rows] = await Promise.all([
      this.db.auditLog.count({ where }),
      this.db.auditLog.findMany({ where, orderBy: { id: 'desc' }, skip: (page - 1) * pageSize, take: pageSize }),
    ]);
    return { total, rows };
  }
}
