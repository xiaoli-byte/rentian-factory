/**
 * 设备调度接口：仓储管理（WMS）只决定「把哪个箱子从哪里送到哪里」，由调度系统（RCS）决定用哪台机器人、怎么走。
 * 现在用内置仿真（SimEngine）实现；选定机器人厂家后，按同一接口接入厂家调度系统（如仙工 RDS、海康 RCS、海柔 HaiQ）。
 *
 * 位置写法（WMS 和调度系统共用）：
 *   cell:A01:box | cell:A01:buf0 | cell:A01:buf1   注塑单元的装箱位、满箱缓存位（26栋，A01–A13 / B01–B07）
 *   amr:AMR-1:0|1          AMR 车顶两个箱位
 *   acr:ACR-1:b0|b1|b2|car 仓储机器人的背篓和取箱机构
 *   conveyor:A|B           入库输送线的两个取箱口队列
 *   conveyor:L             11-21 连廊输送线上层（满箱从 26栋 往 28栋 送，到头转进入库输送线）
 *   stand                  空箱回流架（11-21 连廊输送线时也含入库线下层、连廊下层上往 26栋 送的空箱 / 齐套箱）
 *   station:1:0|1          工作站货架两个箱位
 *   slot:R1-W-01-1         货架箱位
 *   inbound                入库口（TRANSPORT 任务的终点、PUTAWAY 任务的起点）
 */

export type TaskType = 'TRANSPORT' | 'PUTAWAY' | 'RETRIEVE' | 'RETURN' | 'EMPTY_RETURN' | 'EMPTY_SUPPLY';

export interface FleetTask {
  code: string;
  type: TaskType;
  toteCode: string;
  from: string;
  to: string;
  priority: number;
  /** 出库取箱时箱子的装载比例（0–1），给数字孪生显示用 */
  toteFill?: number;
}

export type RobotStatus = 'idle' | 'busy' | 'charging' | 'paused' | 'fault' | 'offline';

export interface RobotView {
  id: string;
  kind: 'ACR' | 'AMR' | 'AGV';
  status: RobotStatus;
  label: string;
  battery: number;
  x: number;
  y: number;
  yaw: number;
  waiting: boolean;
  taskCodes: string[];
  todayDist: number;
  runSeconds: number;
}

export interface ToteView { code: string; full: boolean; fill: number }

export interface TwinSnapshot {
  t: number;
  speed: number;
  robots: Array<{ id: string; kind: 'ACR' | 'AMR' | 'AGV'; x: number; y: number; yaw: number; ch: number; status: RobotStatus; battery: number; waiting: boolean; loads: Array<ToteView | null>; car: ToteView | null }>;
  cells: Array<{ id: string; state: string; box: ToteView | null; buf: Array<ToteView | null>; shot: number; flash: string | null }>;
  conv: Array<ToteView & { x: number }>;
  stand: ToteView[];
  /** 11-21 连廊双层输送线上的箱子（世界坐标，z = 箱底高度；up = 上层满箱 26栋 → 28栋，否则下层空箱 / 齐套箱回 26栋），没有连廊输送线时不给 */
  link?: Array<ToteView & { x: number; y: number; z: number; up: boolean }>;
  ws: Array<{ id: number; shelf: Array<ToteView | null> }>;
  doors: number[];
  /** 无人版：成品托盘（世界坐标，n = 箱数；lift = 在 AGV 上顶着） */
  pallets?: Array<{ x: number; y: number; n: number; lift?: boolean; h?: number; yaw?: number }>;
  /** 无人版：成品出货累计（码托箱数、码好送走的托数、货车车次；fgIn / fgOut = 货车卸下来上架、下架装车的托数） */
  ship?: { cartons: number; pallets: number; trucks: number; fgIn?: number; fgOut?: number };
  /** 成品托盘货架各托位上的箱数（顺序同 layout 的 FG_POS，0 = 空） */
  fg?: number[];
  /** 货车（厂区坐标；bed = 车上各托位的箱数，顺序同 layout 的 TRUCK.slots；phase：in 进场、dock 停好装卸、out 离场；rev = 正在倒车；
   *  off = 车上的托盘正在整排挪动时沿车头方向的位移，米） */
  truck?: { x: number; y: number; yaw: number; kind: 'in' | 'out'; phase: 'in' | 'dock' | 'out'; bed: number[]; n: number; rev?: boolean; off?: number } | null;
}

/** 调度系统回调给 WMS 的事件 */
export interface FleetHost {
  onTaskStarted(code: string, robotId: string): void;
  onToteMoved(toteCode: string, to: string, taskCode?: string): void;
  onTaskDone(code: string): void;
  onTaskFailed(code: string, reason: string): void;
  /** 产线：一箱装满（真实系统由视觉装箱线或 MES 调用 POST /api/production/tote-full） */
  onToteFull(cellId: string, toteCode: string): void;
  /** 产线：每模检测结果 */
  onShot(cellId: string, ng: boolean): void;
  /** 仿真操作员在自动模式下确认拣选 */
  onStationAuto(stationId: number, toteCode: string): void;
  onAlarm(level: 'info' | 'warn' | 'error', source: string, message: string, key: string): void;
}

export interface FleetInit {
  /** 各位置上的周转箱（不含货架上的箱子） */
  totes: Array<{ code: string; ref: string; full: boolean; fill: number }>;
  /** 待执行任务 */
  tasks: FleetTask[];
  stationAuto: Record<number, boolean>;
  robotsEnabled: Record<string, boolean>;
  speed: number;
}

export interface FleetAdapter {
  readonly name: string;
  attach(host: FleetHost): void;
  start(init: FleetInit): void;
  submit(task: FleetTask): void;
  /** 任务还没开始执行时可以取消，返回 true */
  cancel(code: string): boolean;
  setRobotEnabled(id: string, on: boolean): void;
  setStationAuto(id: number, on: boolean): void;
  setToteFill(code: string, fill: number, full: boolean): void;
  setSpeed(x: number): void;
  robots(): RobotView[];
  snapshot(): TwinSnapshot;
}

export const FLEET = Symbol('FLEET_ADAPTER');
