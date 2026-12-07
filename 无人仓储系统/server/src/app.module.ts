import { Module } from '@nestjs/common';
import { APP_GUARD } from '@nestjs/core';
import { JwtModule } from '@nestjs/jwt';
import { ServeStaticModule } from '@nestjs/serve-static';
import * as fs from 'fs';
import * as path from 'path';
import {
  AlarmsController, AuditController, CellsController, InventoryController, LayoutController, OrdersController,
  RobotsController, SlotsController, StationsController, StatsController, SystemController, TasksController,
} from './api/api.controllers';
import { AuthController, AuthGuard } from './auth/auth';
import { AuditService } from './common/audit.service';
import { Bus } from './common/bus';
import { PrismaService } from './common/prisma.service';
import { SeedService } from './common/seed.service';
import { FLEET } from './fleet/fleet.types';
import { RtGateway } from './realtime/rt.gateway';
import { SimEngine } from './sim/sim.engine';
import { UsersController } from './users/users.controller';
import { UsersService } from './users/users.service';
import { StatsService } from './wms/stats.service';
import { WmsService } from './wms/wms.service';

const webDist = path.resolve(__dirname, '..', '..', 'web', 'dist');

/** 调度系统：现在只有内置仿真；接入厂家调度系统后按 FLEET_ADAPTER 选择 */
function fleetFactory() {
  const kind = process.env.FLEET_ADAPTER || 'sim';
  if (kind !== 'sim') throw new Error(`FLEET_ADAPTER=${kind} 还没有实现，见 docs/对接说明.md`);
  return new SimEngine();
}

@Module({
  imports: [
    JwtModule.register({ global: true, secret: process.env.JWT_SECRET, signOptions: { expiresIn: '12h' } }),
    ...(fs.existsSync(webDist) ? [ServeStaticModule.forRoot({ rootPath: webDist, exclude: ['/api{/*path}', '/socket.io{/*path}'] })] : []),
  ],
  controllers: [
    AuthController, LayoutController, SlotsController, InventoryController, CellsController, TasksController,
    OrdersController, StationsController, RobotsController, StatsController, AlarmsController, AuditController, SystemController, UsersController,
  ],
  providers: [
    PrismaService, Bus, AuditService, UsersService, SeedService, WmsService, StatsService, RtGateway,
    { provide: FLEET, useFactory: fleetFactory },
    { provide: APP_GUARD, useClass: AuthGuard },
  ],
})
export class AppModule {}
