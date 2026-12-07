import { Body, CanActivate, Controller, ExecutionContext, ForbiddenException, Get, Injectable, Post, Req, SetMetadata, UnauthorizedException } from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import { JwtService } from '@nestjs/jwt';
import { TokenPayload, UsersService } from '../users/users.service';

export interface JwtUser { sub: number; username: string; displayName: string; role: 'admin' | 'manager' | 'operator' }

export const IS_PUBLIC = 'isPublic';
export const Public = () => SetMetadata(IS_PUBLIC, true);
export const ROLES = 'roles';
/** 允许的角色；管理员始终允许 */
export const Roles = (...r: Array<'manager' | 'operator'>) => SetMetadata(ROLES, r);
/** 只有管理员 */
export const AdminOnly = () => SetMetadata(ROLES, []);

@Injectable()
export class AuthGuard implements CanActivate {
  constructor(private jwt: JwtService, private reflector: Reflector, private users: UsersService) {}
  async canActivate(ctx: ExecutionContext) {
    if (this.reflector.getAllAndOverride<boolean>(IS_PUBLIC, [ctx.getHandler(), ctx.getClass()])) return true;
    const req = ctx.switchToHttp().getRequest();
    const h: string = req.headers.authorization || '';
    const token = h.startsWith('Bearer ') ? h.slice(7) : '';
    if (!token) throw new UnauthorizedException('请先登录');
    let p: TokenPayload;
    try { p = await this.jwt.verifyAsync<TokenPayload>(token); } catch { throw new UnauthorizedException('登录已过期，请重新登录'); }
    // 用数据库里的账号状态：停用、重置密码后旧 token 在这里失效；姓名、角色以数据库为准
    req.user = await this.users.session(p);
    const roles = this.reflector.getAllAndOverride<string[]>(ROLES, [ctx.getHandler(), ctx.getClass()]);
    if (roles && req.user.role !== 'admin' && !roles.includes(req.user.role)) throw new ForbiddenException('当前账号没有这个操作的权限');
    return true;
  }
}

@Controller('auth')
export class AuthController {
  constructor(private users: UsersService) {}

  @Public()
  @Post('login')
  login(@Body() body: { username: string; password: string }) { return this.users.login(body?.username, body?.password); }

  @Get('me')
  me(@Req() req: { user: JwtUser }) { return req.user; }

  /** 改自己的密码，要输入旧密码；返回新 token，其他已登录的页面失效 */
  @Post('password')
  password(@Body() b: { oldPassword: string; newPassword: string }, @Req() req: { user: JwtUser }) {
    return this.users.changeOwnPassword(req.user, b?.oldPassword, b?.newPassword);
  }
}
