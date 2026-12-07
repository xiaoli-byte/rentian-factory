import { Injectable, Logger, OnModuleDestroy, OnModuleInit } from '@nestjs/common';
import { PrismaClient } from '@prisma/client';
import * as fs from 'fs';
import * as path from 'path';

/**
 * 数据库连接。启动时由 Node 自己执行 prisma/migrations 下还没执行过的 SQL，
 * 不调用 Prisma 的 schema-engine：本机装有 DLP 透明加密，非白名单程序读到的数据库文件是密文。
 * 上线换 PostgreSQL 时改用标准的 `prisma migrate deploy`。
 */
@Injectable()
export class PrismaService extends PrismaClient implements OnModuleInit, OnModuleDestroy {
  private log = new Logger('Prisma');

  async onModuleInit() {
    await this.$connect();
    await this.$queryRawUnsafe('PRAGMA journal_mode=WAL');
    await this.$queryRawUnsafe('PRAGMA busy_timeout=5000');
    await this.migrate();
  }

  async onModuleDestroy() { await this.$disconnect(); }

  private async migrate() {
    await this.$executeRawUnsafe('CREATE TABLE IF NOT EXISTS "_app_migrations" ("name" TEXT PRIMARY KEY, "at" DATETIME DEFAULT CURRENT_TIMESTAMP)');
    const dir = path.resolve(__dirname, '..', '..', 'prisma', 'migrations');
    const rows = await this.$queryRawUnsafe<Array<{ name: string }>>('SELECT name FROM "_app_migrations"');
    const done = new Set(rows.map((r) => r.name));
    const names = fs.readdirSync(dir).filter((d) => fs.existsSync(path.join(dir, d, 'migration.sql'))).sort();
    for (const name of names) {
      if (done.has(name)) continue;
      const sql = fs.readFileSync(path.join(dir, name, 'migration.sql'), 'utf8');
      const stmts = sql.split(/;\s*(?:\r?\n|$)/).map((s) => s.replace(/^\s*--.*$/gm, '').trim()).filter(Boolean);
      await this.$transaction(stmts.map((s) => this.$executeRawUnsafe(s)));
      await this.$executeRawUnsafe('INSERT INTO "_app_migrations"(name) VALUES (?)', name);
      this.log.log(`已执行数据库迁移 ${name}（${stmts.length} 条语句）`);
    }
    // 操作记录只能追加：禁止修改和删除
    await this.$executeRawUnsafe(`CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON "AuditLog" BEGIN SELECT RAISE(ABORT, 'AuditLog is append-only'); END`);
    await this.$executeRawUnsafe(`CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON "AuditLog" BEGIN SELECT RAISE(ABORT, 'AuditLog is append-only'); END`);
  }
}
