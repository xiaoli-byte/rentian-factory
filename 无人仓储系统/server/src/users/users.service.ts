import { BadRequestException, ConflictException, Injectable, NotFoundException, UnauthorizedException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import type { JwtUser } from '../auth/auth';
import { AuditService } from '../common/audit.service';
import { Bus } from '../common/bus';
import { PrismaService } from '../common/prisma.service';
import { hashPassword, passwordProblem, verifyPassword } from '../common/security';

type Role = JwtUser['role'];
/** token 里还带登录版本 ver，对应 User.tokenVersion；旧 token 没有 ver，按 0 算 */
export type TokenPayload = JwtUser & { ver?: number };

export const ROLE_NAMES: Record<Role, string> = { admin: '管理员', manager: '仓库主管', operator: '工作站操作员' };
/** 返回给页面的字段（不含密码哈希） */
const PUBLIC = { id: true, username: true, displayName: true, role: true, active: true, lastLoginAt: true, passwordChangedAt: true, createdAt: true } as const;
const SESSION = { id: true, username: true, displayName: true, role: true, active: true, tokenVersion: true } as const;
const CACHE_MS = 10_000;

/**
 * 用户、登录和登录状态。
 * 每次请求由 AuthGuard 调 session() 核对账号是否还启用、token 的登录版本是否还有效。
 * 查询结果缓存 10 秒；经这里改用户时立即清掉缓存，所以停用、重置密码在下一次请求就生效。
 * 停用、重置密码、改角色时发出 session-revoked，实时推送网关据此断开该用户的连接。
 */
@Injectable()
export class UsersService {
  private cache = new Map<number, { at: number; u: { id: number; username: string; displayName: string; role: string; active: boolean; tokenVersion: number } | null }>();

  constructor(private db: PrismaService, private jwt: JwtService, private audit: AuditService, private bus: Bus) {}

  async session(p: TokenPayload): Promise<JwtUser> {
    const id = Number(p?.sub);
    if (!Number.isInteger(id)) throw new UnauthorizedException('请先登录');
    let c = this.cache.get(id);
    if (!c || Date.now() - c.at > CACHE_MS) {
      c = { at: Date.now(), u: await this.db.user.findUnique({ where: { id }, select: SESSION }) };
      this.cache.set(id, c);
    }
    const u = c.u;
    if (!u) throw new UnauthorizedException('账号不存在，请重新登录');
    if (!u.active) throw new UnauthorizedException('账号已停用，请联系管理员');
    if ((p.ver ?? 0) !== u.tokenVersion) throw new UnauthorizedException('登录已失效，请重新登录');
    return { sub: u.id, username: u.username, displayName: u.displayName, role: u.role as Role };
  }

  async login(username: string, password: string) {
    const name = String(username ?? '').trim().toLowerCase();
    const u = name ? await this.db.user.findUnique({ where: { username: name } }) : null;
    const ok = !!u && verifyPassword(String(password ?? ''), u.passwordHash);
    if (!ok || !u.active) {
      await this.audit.log(name || '?', '登录失败', name, ok ? '账号已停用' : '');
      // 密码对了才告诉对方账号已停用，不让人借此试探账号
      throw new UnauthorizedException(ok ? '账号已停用，请联系管理员' : '用户名或密码不对');
    }
    await this.db.user.update({ where: { id: u.id }, data: { lastLoginAt: new Date() } });
    await this.audit.log(u.displayName, '登录', u.username);
    return { token: await this.sign(u), user: { sub: u.id, username: u.username, displayName: u.displayName, role: u.role as Role } };
  }

  /** 任何登录用户改自己的密码；其他已登录的页面失效，当前页面换用返回的新 token */
  async changeOwnPassword(me: JwtUser, oldPassword: string, newPassword: string) {
    const u = await this.get(me.sub);
    if (!verifyPassword(String(oldPassword ?? ''), u.passwordHash)) {
      await this.audit.log(me.displayName, '修改密码失败', u.username, '旧密码不对');
      throw new BadRequestException('旧密码不对');
    }
    const bad = passwordProblem(newPassword, u.username);
    if (bad) throw new BadRequestException(bad);
    if (verifyPassword(newPassword, u.passwordHash)) throw new BadRequestException('新密码不能和旧密码相同');
    const r = await this.db.user.update({ where: { id: u.id }, data: { passwordHash: hashPassword(newPassword), tokenVersion: { increment: 1 }, passwordChangedAt: new Date() } });
    this.forget(u.id, false);
    await this.audit.log(me.displayName, '修改密码', u.username, '其他已登录的页面需要重新登录');
    return { token: await this.sign(r) };
  }

  // ============================================================ 管理员

  list() { return this.db.user.findMany({ select: PUBLIC, orderBy: { id: 'asc' } }); }

  async create(b: { username?: string; displayName?: string; role?: string; password?: string }, actor: JwtUser) {
    const username = String(b?.username ?? '').trim().toLowerCase();
    if (!/^[a-z0-9][a-z0-9_.-]{1,31}$/.test(username)) throw new BadRequestException('账号用 2–32 位小写字母、数字或 . _ -，以字母或数字开头');
    const displayName = this.name(b?.displayName), role = this.role(b?.role);
    const bad = passwordProblem(b?.password, username);
    if (bad) throw new BadRequestException(bad);
    if (await this.db.user.findUnique({ where: { username } })) throw new ConflictException(`账号 ${username} 已存在`);
    const u = await this.db.user.create({ data: { username, displayName, role, passwordHash: hashPassword(b.password) }, select: PUBLIC });
    await this.audit.log(actor.displayName, '新建用户', username, `${displayName}，${ROLE_NAMES[role]}`);
    return u;
  }

  /** 改姓名、角色。改角色后该用户要重新登录，页面菜单才和新权限一致 */
  async update(id: number, b: { displayName?: string; role?: string }, actor: JwtUser) {
    const u = await this.get(id);
    const displayName = b?.displayName === undefined ? u.displayName : this.name(b.displayName);
    const role = b?.role === undefined ? u.role : this.role(b.role);
    const roleChanged = role !== u.role;
    if (roleChanged && u.id === actor.sub) throw new BadRequestException('不能修改自己的角色');
    if (!roleChanged && displayName === u.displayName) return this.one(id);
    const r = await this.db.user.update({ where: { id }, data: { displayName, role, ...(roleChanged ? { tokenVersion: { increment: 1 } } : {}) }, select: PUBLIC });
    this.forget(id, roleChanged);
    const changes = [
      displayName !== u.displayName ? `姓名 ${u.displayName} → ${displayName}` : '',
      roleChanged ? `角色 ${ROLE_NAMES[u.role as Role] ?? u.role} → ${ROLE_NAMES[role as Role]}` : '',
    ].filter(Boolean).join('；');
    await this.audit.log(actor.displayName, '修改用户', u.username, changes);
    return r;
  }

  async setActive(id: number, active: boolean, actor: JwtUser) {
    const u = await this.get(id);
    if (!active && u.id === actor.sub) throw new BadRequestException('不能停用自己的账号');
    if (u.active === active) return this.one(id);
    // 停用时登录版本加 1：之后再启用，停用前签发的 token 也不会复活
    const r = await this.db.user.update({ where: { id }, data: active ? { active } : { active, tokenVersion: { increment: 1 } }, select: PUBLIC });
    this.forget(id, !active);
    await this.audit.log(actor.displayName, active ? '启用用户' : '停用用户', u.username, u.displayName);
    return r;
  }

  async resetPassword(id: number, password: string, actor: JwtUser) {
    const u = await this.get(id);
    if (u.id === actor.sub) throw new BadRequestException('修改自己的密码请用右上角的「修改密码」');
    const bad = passwordProblem(password, u.username);
    if (bad) throw new BadRequestException(bad);
    // passwordChangedAt 清空：表示现在用的是管理员给的密码，本人还没改过
    const r = await this.db.user.update({ where: { id }, data: { passwordHash: hashPassword(password), tokenVersion: { increment: 1 }, passwordChangedAt: null }, select: PUBLIC });
    this.forget(id, true);
    await this.audit.log(actor.displayName, '重置密码', u.username, `${u.displayName}，已登录的页面需要重新登录`);
    return r;
  }

  // ============================================================ 内部

  private sign(u: { id: number; username: string; displayName: string; role: string; tokenVersion: number }) {
    const p: TokenPayload = { sub: u.id, username: u.username, displayName: u.displayName, role: u.role as Role, ver: u.tokenVersion };
    return this.jwt.signAsync(p);
  }

  private async get(id: number) {
    const u = await this.db.user.findUnique({ where: { id } });
    if (!u) throw new NotFoundException('用户不存在');
    return u;
  }

  private one(id: number) { return this.db.user.findUnique({ where: { id }, select: PUBLIC }); }

  /** 清掉登录状态缓存；revoke=true 时让实时推送断开该用户的连接 */
  private forget(id: number, revoke: boolean) {
    this.cache.delete(id);
    if (revoke) this.bus.emit('session-revoked', { userId: id });
  }

  private name(v: unknown) {
    const s = String(v ?? '').trim();
    if (!s || s.length > 32) throw new BadRequestException('姓名要填，最多 32 个字');
    return s;
  }

  private role(v: unknown): Role {
    if (v === 'admin' || v === 'manager' || v === 'operator') return v;
    throw new BadRequestException('角色只能是管理员、仓库主管或工作站操作员');
  }
}
