import './env';
import 'reflect-metadata';
import { Logger } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule, { logger: ['log', 'warn', 'error'] });
  app.setGlobalPrefix('api');
  app.enableCors({ origin: true });
  app.enableShutdownHooks();
  const port = +(process.env.PORT || 3200);
  await app.listen(port, '0.0.0.0');
  new Logger('Main').log(`无人仓储系统已启动：http://localhost:${port}/api（模式：${process.env.FLEET_ADAPTER || 'sim'}）`);
}
bootstrap();
