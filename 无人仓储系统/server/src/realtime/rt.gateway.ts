import { Inject, Logger, OnModuleDestroy, UnauthorizedException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { OnGatewayConnection, OnGatewayInit, WebSocketGateway, WebSocketServer } from '@nestjs/websockets';
import { Server, Socket } from 'socket.io';
import { Bus } from '../common/bus';
import { FLEET, FleetAdapter } from '../fleet/fleet.types';
import { TokenPayload, UsersService } from '../users/users.service';
import { StatsService } from '../wms/stats.service';
import { WmsService } from '../wms/wms.service';

/**
 * 实时推送：
 *  twin  每 200 ms：机器人位姿、车上箱子、产线、输送线、工作站、防火门（数字孪生）
 *  kpi   每 2 s：运行总览数字
 *  slots 每 1 s：这一秒内变化的箱位
 *  task / alarm / order / station：数据变化时
 *  logout：账号被停用、密码被重置或角色被修改，随后断开连接
 */
@WebSocketGateway({ cors: { origin: true } })
export class RtGateway implements OnGatewayInit, OnGatewayConnection, OnModuleDestroy {
  @WebSocketServer() server: Server;
  private log = new Logger('Realtime');
  private timers: NodeJS.Timeout[] = [];
  private slotBuf = new Map<string, unknown>();

  constructor(
    private jwt: JwtService, private users: UsersService, private bus: Bus, private stats: StatsService, private wms: WmsService, @Inject(FLEET) private fleet: FleetAdapter,
  ) {}

  afterInit() {
    this.server.use(async (socket, next) => {
      try { (socket as any).user = await this.users.session(await this.jwt.verifyAsync<TokenPayload>(socket.handshake.auth?.token || '')); next(); }
      catch (e) { next(new Error(e instanceof UnauthorizedException ? e.message : '请先登录')); }
    });
    this.bus.on('session-revoked', ({ userId }: { userId: number }) => {
      for (const s of this.server.sockets.sockets.values()) {
        if ((s as any).user?.sub !== userId) continue;
        s.emit('logout', '账号已停用或登录已失效，请重新登录');
        s.disconnect(true);
      }
    });
    this.bus.on('slot', (s: { code: string }) => this.slotBuf.set(s.code, s));
    for (const ev of ['task', 'alarm', 'order', 'station']) this.bus.on(ev, (d) => this.server.emit(ev, d));
    this.timers.push(setInterval(() => { if (this.wms.ready && this.server.engine.clientsCount) this.server.emit('twin', this.fleet.snapshot()); }, 200));
    this.timers.push(setInterval(async () => {
      if (!this.wms.ready || !this.server.engine.clientsCount) return;
      try { this.server.emit('kpi', { overview: await this.stats.overview(), running: await this.stats.runningTasks(), robots: await this.stats.robots() }); } catch (e) { this.log.warn(e?.message); }
    }, 2000));
    this.timers.push(setInterval(() => { if (this.slotBuf.size) { this.server.emit('slots', [...this.slotBuf.values()]); this.slotBuf.clear(); } }, 1000));
  }

  handleConnection(socket: Socket) { this.log.log(`页面连接：${(socket as any).user?.displayName ?? '?'}`); }

  onModuleDestroy() { this.timers.forEach(clearInterval); }
}
