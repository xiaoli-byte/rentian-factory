import { Injectable } from '@nestjs/common';
import { EventEmitter } from 'events';

/** 进程内事件总线：WMS 发出数据变化，实时推送网关转发给页面 */
@Injectable()
export class Bus extends EventEmitter {
  constructor() { super(); this.setMaxListeners(50); }
}
