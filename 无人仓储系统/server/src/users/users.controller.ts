import { Body, Controller, Get, Param, ParseIntPipe, Post, Req } from '@nestjs/common';
import { AdminOnly, JwtUser } from '../auth/auth';
import { UsersService } from './users.service';

type R = { user: JwtUser };

/** 用户管理：只有管理员能用。改自己的密码在 POST /auth/password */
@AdminOnly()
@Controller('users')
export class UsersController {
  constructor(private users: UsersService) {}

  @Get() list() { return this.users.list(); }

  @Post()
  create(@Body() b: { username: string; displayName: string; role: string; password: string }, @Req() req: R) { return this.users.create(b, req.user); }

  @Post(':id')
  update(@Param('id', ParseIntPipe) id: number, @Body() b: { displayName?: string; role?: string }, @Req() req: R) { return this.users.update(id, b, req.user); }

  @Post(':id/disable') disable(@Param('id', ParseIntPipe) id: number, @Req() req: R) { return this.users.setActive(id, false, req.user); }

  @Post(':id/enable') enable(@Param('id', ParseIntPipe) id: number, @Req() req: R) { return this.users.setActive(id, true, req.user); }

  @Post(':id/reset-password')
  resetPassword(@Param('id', ParseIntPipe) id: number, @Body() b: { password: string }, @Req() req: R) { return this.users.resetPassword(id, b?.password, req.user); }
}
