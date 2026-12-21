/**
 * 数字孪生的静态场景：28栋（仓库）和 26栋（注塑车间）首层、AGV 连廊、货架、注塑单元、输送线、工作站、充电桩、隔间等。
 * 坐标：平面 x 东、y 北（米），h 高度；three 坐标 = (x, h, -y)。几何参数全部来自后端 /api/layout。
 * 仓库（28栋）的货架、通道、工作站、输送线等用楼内局部坐标，画的时候加 L.WH（28栋原点）。
 */
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

export interface CellGeo {
  id: string; kind: string; row: string; wx: number; d: 1 | -1; yc: number; L: number; W: number; H: number;
  xr: number; ly: number; c0: number; ce: number; xv: number; xn: number; xb: number; xs: number; stop: { x: number; y: number; yaw: number };
}
export interface Room { name: string; kind: 'wall' | 'open' | 'walk' | 'core'; rects: number[][]; doors?: number[][]; area?: number; need?: number; note?: string; fence?: boolean; racks?: number[][]; benches?: number[][]; glazing?: 'full' | 'upper'; windows?: number[][] }
type Open = Record<string, Array<[number, number, number]>>;
export interface Layout {
  buildings: Array<{ id: string; model: string; use: string; ox: number; oy: number; w: number; d: number; open: Open; cols?: number[][] }>;
  /** 11-18 28栋实测外壳：最东一条巷道的东边（东墙壁柱内皮）、主通道车道东头 */
  EAST_AISLE_X1?: number; LANE_X1?: number;
  WH: { ox: number; oy: number }; B26: { ox: number; oy: number };
  XS: number[]; YB: number[]; LINK_X: [number, number]; LINK28_X: [number, number]; YARD_GAP: [number, number]; LINK_RECTS: number[][];
  YARD_WALL?: { x0: number; x1: number; y0: number; y1: number } | null;
  AX: number[]; SY: number | null; NY: number; LANE_HALF?: number; SY_FROM?: number; SY_X0?: number | null; SEGY: [number, number][]; LEV: number[]; RACK_CX: number[];
  /** 11-10：每排有哪几面（'E' / 'W' / 'WE'）、每排从第几列开始有货架；没有这两项时按双面、第 1 列 */
  RACK_SIDES?: string[]; RACK_FROM?: number[]; RACK_SEGS?: number[][]; RACK_SEG_GEO?: Record<string, { sides: string; y1: number; yW?: number; yE?: number }>; UNMANNED?: boolean; COLS_PER_SEG: number; SLOT_PITCH: number; SLOT_COUNT: number;
  /** 柱子占掉的箱位列 [排, 列] */
  /** [排, 列] 两面都不用（柱子）；[排, 列, 面] 只这一面不用 */
  SLOT_SKIP: Array<[number, number] | [number, number, string]>;
  INBOUND: { ly: number; h: number; drop: number; x0: number; x1: number; dockLy: number; pick: { A: number; B: number } };
  STAND: { x: number; ly: number; h: number; cap: number; dockLy: number };
  IDLE: Array<{ x: number; ly: number; face?: number }>;
  /** 工作站：(x, dockLy) 是机器人停靠点；u = (ux, uy) 是机器人 → 操作员方向（11-07 起朝东，操作员面朝西）；shelf 两个箱位，op 操作员位置（局部） */
  WORKSTATIONS: Array<{ id: number; x: number; dockLy: number; dir: 1 | -1; ux: number; uy: number; laneX: number; face: number;
    shelfLy: number; shelfH: number; slots: number[]; shelf: Array<[number, number]>; op: [number, number] }>;
  CHARGERS: Array<{ id: number; x: number; dockLy: number; face: number }>;
  /** cx / ax：11-21 连廊输送线时 26栋 东南角的充电位（车头朝东）：充电桩 x、车在东侧通道上转向的 x */
  AMR_QUEUE: Array<{ x: number; y: number; py: number; bay?: boolean; cx?: number; ax?: number; ay?: number }>;
  /** 11-21 连廊双层输送线（世界坐标，见后端 layout.ts LINK_CONV；null = AMR 过连廊） */
  LINK_CONV?: { hi?: { y0: number; y1: number; up: number; dn: number; clear: number; lift: number }; x: number; w: number; y26: number; y28: number; len: number; lin: number; hUp: number; hDn: number; capUp: number; capDn: number; dock: { x: number; y: number }; j: [number, number]; wait: [number, number] } | null;
  /** 11-12 南端重排：AMR 充电位模式下 AMR 间里的东西向车道（厂区坐标）；出货装卸区的横向车道 ly、地面备货位（在 SHIP.staging） */
  AMR_LANE?: { y: number; x0: number; x1: number } | null;
  /** 预留的 AMR 车位中心（厂区坐标）：台数减了以后空出来的，没有充电桩 */
  AMR_BAYS_SPARE?: Array<[number, number]>;
  FG_CROSS_LY?: number;
  SHIP?: { staging?: Array<{ x: number; ly: number }> } | null;
  AMR_LOOP: Array<[number, number]>;
  DOORS: Array<{ id: number; x: number; y: number; w: number; name: string }>;
  ROOMS28: Room[]; FENCE28: number[][][]; ROOMS26: Room[]; CHANGES26: string[];
  /** 11-27 26栋 只画墙的隔墙（东墙边功能区：模仓 + 保养维修一间、供料区一间；世界坐标，同 Room），没有地面、标签 */
  WALL26?: Array<Room & { h?: number; win?: number[][] }>;   // 12-03 h 墙高（默认 3.0）；12-03 晚 win 观察窗段 [x0, y, x1, y]
  /** 12-03 外墙上新开的门（厂区外壳模型没开洞）：rect 墙里面那一片、h 门高、wall 在哪面外墙上（门扇往外开） */
  XDOOR26?: Array<{ name: string; name_en: string; rect: number[]; h: number; wall?: 'W' | 'E' | 'S' | 'N' }>;
  /** 12-02 26栋1F 货淋门（货淋室，世界坐标，见后端 layout.ts CARGO26）：rect 外皮、axis 货走的方向、open 两头门洞 [起, 止, 门高]、H 外皮高、t 壁厚、seal 外墙门洞上部封板 [墙面, 起, 止, 下, 上] */
  CARGO26?: Array<{ name: string; name_en: string; at: string; at_en: string; rect: number[]; axis: 'x' | 'y'; open: number[][]; H: number; t: number; seal?: number[]; kind?: 'cargo' | 'person'; ports?: Array<[string, number, number, number]>; z0?: number }>;
  /** 12-02 封墙的外墙门洞（西侧装卸口）：rect 墙体范围、h 原门洞高 */
  SEAL26?: Array<{ name: string; rect: number[]; h: number }>;
  /** 12-02 西南楼梯间首层改更衣：stair 楼梯间整块、rect 更衣范围、keep 仍画实心块的楼梯部分、doorN 朝车间墙上的门洞（风淋室进门）、柜子 / 换鞋凳 / 洗手台 [x0, y0, x1, y1, 高] */
  GOWN26?: { name: string; name_en: string; stair: number[]; rect: number[]; keep: number[][]; doorN: number[]; lockers: number[][]; outLockers?: number[][]; outCanopy?: number[]; bench?: number[]; sink: number[]; area: number; part?: { door: number[]; t: number; newX?: number[]; demo?: number[] }; merged?: boolean } | null;   // 12-07 晚 part / merged：楼梯间北半截隔成更衣风淋室
  /** 12-04 四个楼梯间首层按实测图的格局（楼梯厅通道 + 双跑梯 + 平台），见 Stair1F */
  STAIRS1F?: Stair1F[];
  /** 12-02 平时关闭的疏散门：rect 门扇那一条、face 门在哪个方向的墙上、h 门扇高、hOpen 原门洞高（上面封板）、sign 安全出口灯位置 */
  EXIT26?: Array<{ name: string; name_en: string; at: string; at_en: string; rect: number[]; face: string; h: number; hOpen: number; sign: number[]; push?: number }>;
  /** 12-02 洁净吊顶：h 吊顶底面高、rects 范围、hepa 高效送风口中心、grilles 低位回风口 [x0, y0, x1, y1]、colWraps 包成回风柱的柱子 */
  CEIL26?: { cls: string; cls_en: string; none?: boolean; h: number | null; top?: number; low?: number; rects: number[][]; area: number; hepa: number[][]; grilles: number[][]; colWraps: number[][] } | null;
  /** 12-02 洁净隔墙（彩钢板到吊顶）：rect 墙体、h 高、win 观察窗段 [起, 止]（沿长边，窗台 1.0、窗顶 2.2） */
  PART26?: Array<{ name: string; rect: number[]; h: number; z0?: number; win: number[][]; fast?: number[][] }>;   // 12-03 z0 底高（门、风淋室、货淋室上面那截）
  /** 12-02 北头物流区（非洁净）：货梯门前、垂直输送机、北端通道 */
  BAND26?: { name: string; name_en: string; rects: number[][] } | null;
  /** 12-02 晚 货梯门快速卷帘门（和轿厢门互锁，平时关着）：rect 门帘那一条、h 门洞高 */
  LIFTFAST26?: { name: string; name_en: string; note: string; note_en: string; rect: number[]; h: number; jambs?: number[]; reveal?: number[] } | null;
  /** 28栋货架单元（一面的一格，局部坐标）、托盘地面位、ACR 分区规则（11-06） */
  SHELVES28?: Array<{ code: string; block: string; type: string; cat: string; rect: number[]; face: 'N' | 'S' | 'E' | 'W'; levels: number; h: number; pos: number; spare: boolean }>;
  FLOOR_PALLETS28?: Array<{ block: string; rect: number[] }>;
  /** 成品托盘货架的托位、货车（11-12，见后端 layout.ts 的 FG_POS / TRUCK） */
  FG_POS?: Array<{ code: string; x: number; ly: number; h: number; ax: number; dir: number }>;
  TRUCK?: { L: number; W: number; cab: number; deck: number; box: number; boxH: number; perTruck: number; slots: Array<{ f: number; s: number; row: number }> } | null;
  ACR_RULE?: { aCol: number; aMaxLevel: number; cCol: number; cLevel: number };
  /** 货架按物料类别分区（11-10）：每一类的颜色、箱位数、范围（28栋局部矩形） */
  CAT_ZONES?: Array<{ key: string; name: string; color: string; slots: number; need: number; rects: number[][]; label: [number, number] }>;
  /** 仓库办公桌（11-07 工作站兼仓库办公，局部坐标） */
  DESKS28?: number[][];
  /** 化学品间（11-16，28栋东北角）：房间、门、门外洗眼器的位置（局部坐标） */
  CHEM28?: { rect: number[]; door: number[]; eyewash: number[]; out?: number[]; outdoor?: boolean } | null;   // 11-19g outdoor：楼外东南角小房（化学品仓），out = 外皮
  /** 11-17 电子仓防静电房：围起机器人货架的电子仓巷道，doors = 两头快速卷帘门 */
  ESD28?: { rect: number[]; doors: number[][] } | null;
  /** 11-17 齐套区地面位（局部）：tote 齐套料箱架 / cart 推车位 / pallet 整托位 / out26 去 26栋 的整托、推车位 */
  KIT28?: Array<{ kind: string; rect: number[] }>;
  /** 11-17 26栋垂直输送机东面的齐套箱 AMR 对接口（世界坐标辊道台） */
  DOCK26?: { rect: number[]; amrX: number; amrY: number };
  /** 12-03 26栋1F 原料暂存间（防火墙小间，layout.ts FIRE26，世界坐标） */
  VLIFT26_LINK?: { lifter: number[]; h: number; bridge: number[]; z: number[]; bay: number[]; dock: number[] };   // 12-03 晚「无尘车间方案还需要加上垂直输送机，你自己找合适的位置放」
  FIRE26?: { name: string; name_en: string; rect: number[]; t: number; walls: Array<{ side: string; rect: number[]; top: number; z0?: number }>; leaves?: number[][]; door: number[]; doorW: number; doorH: number; feedDoor?: number[]; feedDoorW?: number; feedDoorOut?: boolean; win?: number[][]; winSill?: number; winHead?: number;
    doorX: number[]; room: Room; area: number; note: string };
  /** 11-17 26栋 注塑原料 / 中央供料区（建议，待注塑部确认；世界坐标）：原料托盘、色母 / 嵌件架、干燥桶 [x, y, 半径]、除湿机组、真空泵、分配站、管道（离地 pipeH） */
  RAW26?: { name: string; rect: number[]; pallets: number[][]; shelf: number[]; dryers: number[][]; dehum: number[]; pumps: number[][]; station: number[]; pipesLow?: number[][];
    riser: number[]; pipeH: number; pipes: number[][]; hoppers: number[][];
    /** 12-02 行车跨里那排走低处：pipeMidH 高的主管、支管，立管 drops [x, y, 下, 上]，每台下料管 hoppersMid [x, y, 料斗顶] */
    pipeMidH?: number; pipesMid?: number[][]; drops?: number[][]; hoppersMid?: number[][];
    /** 12-02 晚 供料带（中排和参观通道之间那一条）：x 主管位置、y0–y1 长度、h 物料主管高、taps 每台机 [料斗 x, y]；冷却水供 / 回、电缆桥架和物料管同走 */
    util?: Array<{ row: string; x: number; y0: number; y1: number; h: number; w?: number; z0?: number; z1?: number; cols?: number[][]; taps: number[][] }> };
  /** 12-02 26栋 两排行车（电动单梁，示意；世界坐标）：rails 两条轨道中心 x、faces 牛腿所在柱面 x、brackets 每条轨道的牛腿 y、runway 轨道梁南北、park 停放（主梁 y、葫芦 x）；
   *  posts = 有独立钢柱（brackets 给钢柱 y）；12-04 行车 3 另有 postMask（每个支点钢柱 / 牛腿）、beams（每条轨道梁南北）、braces（每条轨道哪几跨加交叉支撑）、ties（横梁 y） */
  CRANE26?: { z: Record<'beam0' | 'beam1' | 'rail' | 'car0' | 'car1' | 'gir0' | 'gir1' | 'hoist0' | 'hook', number>; car: number; girW: number; beam?: number;
    cranes: Array<{ name: string; name_en?: string; t: number; rails: number[]; row?: string; car?: number; posts?: boolean; faces: number[]; brackets: number[][]; runway: number[]; travel: number[]; hookX: number[]; park: { y: number; x: number };
      /** 这一排每台的模具（layout.ts CRANE26 说明）：中心 x / y、厚 t、宽 w、高 h、中心高 z，机台朝向 d、高 H、宽 W，操作侧 op（±y），m / lift / over 余量 */
      molds?: Array<{ id: string; ton: string; x: number; y: number; t: number; w: number; h: number; z: number; d: number; H: number; W: number; op: number; m: number; lift: number; over: number }> }> };
  VLIFTS?: Array<{ b: string; name: string; rect: number[]; inSide: 'E' | 'W' }>;
  ZONES26: Array<{ name: string; kind: string; rect: number[]; slots: number[][] }>;
  cells: CellGeo[];
  labels: Array<[string, [number, number, number], boolean?]>;
}

const M = (c: number, o: Partial<THREE.MeshStandardMaterialParameters> = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.78, metalness: 0.04, ...o });

export function materials() {
  return {
    ground: M(0xc9c6bd, { roughness: 0.96 }), floor1: M(0xdcdad4), floor2: M(0xcdd5cf), zone: M(0xd0d5d8), zoneW: M(0xe6dfcd), zoneG: M(0xcfdcc9), zoneR: M(0xe3e1da),
    lane: M(0xe7b93e), wall: M(0xeceeeb), part: M(0xf4f4f1), glass: M(0xa8c8da, { transparent: true, opacity: 0.2, roughness: 0.15, depthWrite: false }),
    conc: M(0xd6d8d4), core: M(0xb7bcbd), rackU: M(0x2c5c8c, { metalness: 0.3, roughness: 0.55 }), rackB: M(0xe2762a, { metalness: 0.2, roughness: 0.55 }),
    frame: M(0x8d969c, { metalness: 0.35, roughness: 0.5 }), belt: M(0x2f3539, { roughness: 0.6 }), dark: M(0x394045),
    mBody: M(0xe8eae8), mAcc: M(0x3f4b53), steel: M(0xbcc3c8, { metalness: 0.55, roughness: 0.38 }), picker: M(0xe1ae38),
    hood: M(0x283035), ng: M(0xd6404e), table: M(0xc9ced1), pallet: M(0xb48a58), carton: M(0xc9a06c), bag: M(0xece9e0),
    mold: M(0x6b7882, { metalness: 0.45, roughness: 0.45 }), white: M(0xf6f7f6), red: M(0xd6404e), vest: M(0xe8603a), skin: M(0xd9ae8c),
    roof: M(0xd7e4ec, { transparent: true, opacity: 0.3, depthWrite: false }), fence: M(0x9aa3a8, { transparent: true, opacity: 0.32, depthWrite: false }),
    door: M(0x4a555c, { metalness: 0.3 }), tote: M(0x2f6fd0, { roughness: 0.6 }), content: M(0xf2a23a, { roughness: 0.7 }),
    amr: M(0xf3f4f3), mast: M(0xc7cdd1, { metalness: 0.4, roughness: 0.45 }), basket: M(0x59636a), car: M(0xd6404e), tower: M(0xd2d8db),
    boxT: M(0xeef2f3, { transparent: true, opacity: 0.3, roughness: 0.5, depthWrite: false }),   // 厢式货车的厢板：半透明，看得见里面的托盘
    pipe: M(0x2e8c80, { metalness: 0.3, roughness: 0.45 }),   // 11-17 26栋中央供料管道（建议，示意）
    galv: M(0xd3d8db, { metalness: 0.6, roughness: 0.32 }),   // 12-02 夜 管廊的镀锌架、银色封板
    crane: M(0xf0b400, { metalness: 0.25, roughness: 0.5 }), runway: M(0x4b5662, { metalness: 0.35, roughness: 0.5 }),   // 12-02 26栋行车：主梁、端梁黄色，轨道梁、牛腿深灰
    // 12-02 26栋1F 货淋门：不锈钢箱体、快速卷帘门的 PVC 帘、门头蓝带、运行指示灯
    shower: M(0xdde2e5, { metalness: 0.5, roughness: 0.32 }), pvc: M(0x7fb2cc, { transparent: true, opacity: 0.45, roughness: 0.3, depthWrite: false }),
    band: M(0x1d4f8c, { roughness: 0.5 }), ledG: M(0x2fbf71, { emissive: 0x1f9f57, emissiveIntensity: 0.7 }),
    fireW: M(0xd8d1c6, { roughness: 0.92 }), fireD: M(0x8a3b34, { metalness: 0.35, roughness: 0.5 }),   // 12-03 防火墙（砌块抹灰）、甲级防火门（钢）
    stair: M(0xc6cac6, { roughness: 0.85 }),   // 12-04 1F 楼梯间按实测格局画：踏步、休息平台（水泥）
  };
}

/** 12-04 1F 楼梯间实测格局（后端 layout.ts STAIRS1F，世界坐标）：说明见那边 */
export interface Stair1F { b: string; name: string; H: number; fx0: number; fx1: number; land1: number; a: number[]; b2: number[]; na: number; nb: number; east?: number[]; room?: number[] }
/** 楼梯间首层几何：踏步宽 t、踢面高 r、平台高 zl；两跑各级踏步 [x0, x1, 顶高]；梯井 well [y0, y1]；第一跑、第二跑、平台的平面范围 */
export function stairParts(s: Stair1F) {
  const t = (s.fx1 - s.fx0) / s.na, nA = s.na + 1, nB = s.nb + 1, r = s.H / (nA + nB), zl = nA * r;
  const y0 = Math.min(s.a[0], s.b2[0]), y1 = Math.max(s.a[1], s.b2[1]), north = s.a[0] > s.b2[0];
  return {
    t, r, zl, y0, y1, well: north ? [s.b2[1], s.a[0]] : [s.a[1], s.b2[0]],
    stepsA: Array.from({ length: s.na }, (_, k) => [s.fx0 + k * t, s.fx0 + (k + 1) * t, (k + 1) * r]),
    stepsB: Array.from({ length: s.nb }, (_, k) => [s.fx1 - (k + 1) * t, s.fx1 - k * t, zl + (k + 1) * r]),
    flightA: [s.fx0, s.a[0], s.fx1, s.a[1]], flightB: [s.fx1 - s.nb * t, s.b2[0], s.fx1, s.b2[1]], landing: [s.fx1, y0, s.land1, y1],
  };
}
export type Mats = ReturnType<typeof materials>;

export const P = (x: number, y: number, h = 0) => new THREE.Vector3(x, h, -y);

/** 按材质合并的静态几何 */
class Batcher {
  private m = new Map<keyof Mats, THREE.BufferGeometry[]>();
  constructor(private mats: Mats) {}
  private add(k: keyof Mats, g: THREE.BufferGeometry) { if (!this.m.has(k)) this.m.set(k, []); this.m.get(k)!.push(g); }
  B(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, k: keyof Mats, yaw = 0) {
    const g = new THREE.BoxGeometry(Math.max(0.005, Math.abs(x1 - x0)), Math.max(0.005, Math.abs(z1 - z0)), Math.max(0.005, Math.abs(y1 - y0)));
    if (yaw) g.rotateY(yaw);
    g.translate((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2); this.add(k, g);
  }
  C(x: number, y: number, z0: number, z1: number, r: number, k: keyof Mats, seg = 18) { const g = new THREE.CylinderGeometry(r, r, z1 - z0, seg); g.translate(x, (z0 + z1) / 2, -y); this.add(k, g); }
  S(x: number, y: number, z: number, r: number, k: keyof Mats) { const g = new THREE.SphereGeometry(r, 14, 10); g.translate(x, z, -y); this.add(k, g); }
  flush(scene: THREE.Scene) {
    const flat = new Set(['ground', 'floor1', 'floor2', 'zone', 'zoneW', 'zoneG', 'zoneR', 'lane']);
    for (const [k, arr] of this.m) {
      const mat = this.mats[k];
      const mesh = new THREE.Mesh(mergeGeometries(arr), mat);
      mesh.castShadow = !mat.transparent && !flat.has(k) && !String(k).startsWith('cat_'); mesh.receiveShadow = !mat.transparent;
      if (mat.transparent) mesh.renderOrder = 3;
      mesh.userData.static = true;
      scene.add(mesh); arr.forEach((g) => g.dispose());
    }
    this.m.clear();
  }
}

/** 周转箱几何：开口箱体 + 装载物（按装载比例缩放） */
export const toteGeo = (() => {
  const p: THREE.BufferGeometry[] = [];
  const add = (w: number, h: number, d: number, x: number, y: number, z: number) => { const g = new THREE.BoxGeometry(w, h, d); g.translate(x, y, z); p.push(g); };
  add(0.6, 0.02, 0.4, 0, 0.01, 0); add(0.6, 0.28, 0.02, 0, 0.14, 0.19); add(0.6, 0.28, 0.02, 0, 0.14, -0.19);
  add(0.02, 0.28, 0.36, 0.29, 0.14, 0); add(0.02, 0.28, 0.36, -0.29, 0.14, 0);
  return mergeGeometries(p);
})();
const contentGeo = new THREE.BoxGeometry(0.56, 1, 0.36).translate(0, 0.5, 0);

export class ToteMesh extends THREE.Group {
  c: THREE.Mesh;
  constructor(mats: Mats) {
    super();
    const b = new THREE.Mesh(toteGeo, mats.tote); b.castShadow = true;
    this.c = new THREE.Mesh(contentGeo, mats.content); this.c.position.y = 0.02;
    this.add(b, this.c); this.visible = false;
  }
  set(t: { fill: number; full?: boolean } | null) {
    this.visible = !!t;
    if (t) { const f = Math.max(0, Math.min(1, t.fill)); this.c.visible = f > 0.02; this.c.scale.y = Math.max(0.001, 0.235 * f); }
  }
}

export interface CellDyn { g: CellGeo; platen: THREE.Mesh; platX: number; arm: THREE.Group; vert: THREE.Group; light: THREE.MeshStandardMaterial; lamp: THREE.MeshStandardMaterial; box: ToteMesh; buf: ToteMesh[]; shotLocal: number; lastShot: number }

/** 机身可以宽于墙洞，核对穿墙的北门及洞口即可。 */
export function stairShowerPort(L: Layout, door: readonly number[]) {
  const [x0, y0, x1, y1] = door;
  for (const c of L.CARGO26 ?? []) {
    if (c.kind !== 'person' || Math.max(Math.abs(c.rect[3] - y0), Math.abs(c.rect[3] - y1)) >= 0.15) continue;
    const port = c.ports?.find(([face, a, b]) => face === 'N' && a >= Math.min(x0, x1) && a < b && b <= Math.max(x0, x1));
    if (port) return port;
  }
}

/** 匠芯 28 栋一楼北侧卫生间，三对蹲位及双盆台。隔板和门板高 2100 mm，离地 100 mm 仅作示意。 */
export function washroom28(x0: number, y0: number, y1: number) {
  const panelBottom = 0.10, panelTop = panelBottom + 2.10;
  const partitions: [number, number, number, number][] = [], pans: [number, number][] = [];
  const leaves: [number, number, number][] = [];
  for (const sign of [-1, 1]) {
    const wall = sign < 0 ? y0 + 0.1 : y1, front = wall - sign * 1.23;
    let last = x0 + 0.1;
    for (let i = 0; i < 3; i++) {
      const x = x0 + 0.625 + i * 1.07, end = x + 0.535;
      partitions.push([end - 0.01, Math.min(front, wall), end + 0.01, Math.max(front, wall)],
        [last, front - 0.01, x - 0.30, front + 0.01]);
      const yaw = sign * Math.PI / 12;
      leaves.push([x - 0.30 + 0.30 * Math.cos(yaw), front + 0.30 * Math.sin(yaw), yaw]);
      pans.push([x, wall - sign * 0.568]);
      last = x + 0.30;
    }
    partitions.push([last, front - 0.01, x0 + 3.31, front + 0.01]);
  }
  return { partitions, pans, leaves, panelBottom, panelTop, counter: [x0 + 3.31, y1 - 0.55, x0 + 4.84, y1] as const };
}

/** 区间相减：[a, b] 去掉 cuts 里的各段 */
function subtract(a: number, b: number, cuts: Array<[number, number]>) {
  let segs: Array<[number, number]> = [[a, b]];
  for (const [c0, c1] of cuts) {
    const out: Array<[number, number]> = [];
    for (const [s0, s1] of segs) {
      if (c1 <= s0 + 1e-6 || c0 >= s1 - 1e-6) { out.push([s0, s1]); continue; }
      if (c0 > s0) out.push([s0, c0]);
      if (c1 < s1) out.push([c1, s1]);
    }
    segs = out;
  }
  return segs.filter(([s0, s1]) => s1 - s0 > 0.05);
}

/**
 * 隔墙线段：每个房间矩形的四条边，去掉贴外墙的、和同一房间其他矩形共用的、门洞。
 * rects / doors 为世界坐标；inner 为楼内净空 [x0, y0, x1, y1]。
 */
function wallSegments(room: Room, inner: number[]) {
  const eq = (p: number, q: number, e = 0.02) => Math.abs(p - q) < e;
  const out: Array<[number, number, number, number]> = [];
  room.rects.forEach((r, i) => {
    const edges: Array<{ h: boolean; at: number; a: number; b: number }> = [
      { h: true, at: r[1], a: r[0], b: r[2] }, { h: true, at: r[3], a: r[0], b: r[2] },
      { h: false, at: r[0], a: r[1], b: r[3] }, { h: false, at: r[2], a: r[1], b: r[3] },
    ];
    for (const e of edges) {
      if (e.h ? (Math.abs(e.at - inner[1]) < 0.8 || Math.abs(e.at - inner[3]) < 0.8) : (Math.abs(e.at - inner[0]) < 0.8 || Math.abs(e.at - inner[2]) < 0.8)) continue;
      const cuts: Array<[number, number]> = [];
      room.rects.forEach((q, j) => {
        if (j === i) return;
        if (e.h && (eq(q[1], e.at) || eq(q[3], e.at))) cuts.push([q[0], q[2]]);
        if (!e.h && (eq(q[0], e.at) || eq(q[2], e.at))) cuts.push([q[1], q[3]]);
      });
      for (const d of room.doors ?? []) {
        if (e.h && eq(d[1], e.at) && eq(d[3], e.at)) cuts.push([d[0], d[2]]);
        if (!e.h && eq(d[0], e.at) && eq(d[2], e.at)) cuts.push([d[1], d[3]]);
      }
      for (const [s0, s1] of subtract(e.a, e.b, cuts)) out.push(e.h ? [s0, e.at, s1, e.at] : [e.at, s0, e.at, s1]);
    }
  });
  return out;
}

/** 工作站上的一块矩形：沿 u 从 o0 到 o1、沿 v 从 s0 到 s1（v = (uy, ux)），返回世界坐标的 [x0, y0] 或 [x1, y1] */
export function wsRect(ws: { x: number; dockLy: number; ux: number; uy: number }, off: { ox: number; oy: number }) {
  return (o0: number, o1: number, s0: number, s1: number, hi = false): [number, number] => {
    const xs = [o0, o1].flatMap((o) => [s0, s1].map((s) => ws.x + ws.ux * o + ws.uy * s + off.ox));
    const ys = [o0, o1].flatMap((o) => [s0, s1].map((s) => ws.dockLy + ws.uy * o + ws.ux * s + off.oy));
    return hi ? [Math.max(...xs), Math.max(...ys)] : [Math.min(...xs), Math.min(...ys)];
  };
}

/** 12-02 行车桥架（可动）：bridge 沿轨道走（世界 y），trolley（葫芦）沿主梁走（世界 x），hook 是吊钩顶的高度；set(y, x, h) 一起摆。
 *  hook 组下面可以挂东西（换模动画把模具挂上去，原点 = 吊钩顶） */
export interface CraneDyn { c: NonNullable<Layout['CRANE26']>['cranes'][number]; bridge: THREE.Group; trolley: THREE.Group; hook: THREE.Group; y: number; x: number; h: number; set(y: number, x: number, h: number): void }
function craneBridge(scene: THREE.Scene, K: NonNullable<Layout['CRANE26']>, c: NonNullable<Layout['CRANE26']>['cranes'][number], mats: Mats): CraneDyn {
  const z = K.z, half = (c.car ?? K.car) / 2, [r0, r1] = c.rails;   // 12-02 行车 3 端梁短（c.car）
  const box = (g: THREE.Object3D, x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, m: keyof Mats) => {   // 组内坐标：x 东、y 北（相对组原点）、z 高
    const me = new THREE.Mesh(new THREE.BoxGeometry(Math.abs(x1 - x0), Math.abs(z1 - z0), Math.abs(y1 - y0)), mats[m]);
    me.position.set((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2); me.castShadow = true; me.receiveShadow = true; me.name = '行车'; g.add(me); return me;
  };
  const cyl = (g: THREE.Object3D, x: number, y: number, z0: number, z1: number, r: number, m: keyof Mats, seg = 16) => {
    const me = new THREE.Mesh(new THREE.CylinderGeometry(r, r, z1 - z0, seg), mats[m]);
    me.position.set(x, (z0 + z1) / 2, -y); me.castShadow = true; me.name = '行车'; g.add(me); return me;
  };
  const bridge = new THREE.Group(); bridge.name = '行车'; scene.add(bridge);
  const gantry = (c as { gantry?: boolean }).gantry;
  if (gantry) for (const rx of c.rails) {   // 12-02 夜 移动龙门架：每边一根立柱 + 两根斜撑 + 底梁 + 两头脚轮（示意）
    box(bridge, rx - 0.07, -half, 0.12, rx + 0.07, half, 0.26, 'crane');                                              // 底梁
    for (const e of [-1, 1]) cyl(bridge, rx, e * (half - 0.1), 0, 0.12, 0.06, 'dark');                               // 脚轮
    box(bridge, rx - 0.06, -0.06, 0.26, rx + 0.06, 0.06, z.gir0, 'crane');                                            // 立柱
    for (const e of [-1, 1]) {                                                                                         // 斜撑：底梁两头到立柱 1.6 m 高
      const ya = e * (half - 0.15), za = 0.26, yb = 0, zb = 1.6, dy = yb - ya, dz = zb - za;
      const me = new THREE.Mesh(new THREE.BoxGeometry(0.05, Math.hypot(dy, dz), 0.05), mats.crane);
      me.position.set(rx, (za + zb) / 2, -(ya + yb) / 2); me.rotation.x = Math.atan2(-dy, dz); me.castShadow = true; me.name = '行车'; bridge.add(me);
    }
  }
  if (!gantry) for (const rx of c.rails) {
    box(bridge, rx - 0.13, -half, z.car0, rx + 0.13, half, z.car1, 'crane');                                          // 端梁
    for (const e of [-1, 1]) box(bridge, rx - 0.135, e * half - (e > 0 ? 0.12 : 0), z.car0 + 0.04, rx + 0.135, e * half + (e < 0 ? 0.12 : 0), z.car1 - 0.04, 'dark');   // 两头缓冲
  }
  box(bridge, r0 - 0.05, -K.girW / 2, z.gir0, r1 + 0.05, K.girW / 2, z.gir1, 'crane');                                // 主梁
  box(bridge, r0 + 0.1, -K.girW / 2 - 0.12, z.gir1 - 0.28, r0 + 0.5, -K.girW / 2, z.gir1 - 0.02, 'dark');             // 大车电控箱
  const trolley = new THREE.Group(); bridge.add(trolley);
  box(trolley, -0.42, -0.3, z.hoist0, 0.42, 0.3, z.gir0, 'dark');                                                     // 葫芦（低净空，挂在主梁下翼缘）
  cyl(trolley, 0.56, 0.1, z.hoist0 + 0.12, z.gir0 - 0.02, 0.14, 'crane');                                            // 起升电机
  cyl(trolley, -0.5, -0.2, 1.3, z.hoist0, 0.008, 'dark', 6);                                                         // 按钮盒吊线
  box(trolley, -0.56, -0.26, 1.05, -0.44, -0.14, 1.3, 'crane');                                                      // 按钮盒
  const cable = new THREE.Mesh(new THREE.BoxGeometry(0.03, 1, 0.03), mats.steel); cable.name = '行车'; trolley.add(cable);   // 钢丝绳（按吊钩高度伸缩）
  const hook = new THREE.Group(); trolley.add(hook);                                                                  // 原点 = 吊钩顶
  box(hook, -0.12, -0.1, 0.08, 0.12, 0.1, 0.25, 'crane');                                                             // 吊钩滑轮组
  cyl(hook, 0, 0, -0.1, 0.08, 0.035, 'dark');                                                                         // 吊钩
  const D: CraneDyn = {
    c, bridge, trolley, hook, y: c.park.y, x: c.park.x, h: z.hook,
    set(y, x, h) {
      D.y = y; D.x = x; D.h = h;
      bridge.position.z = -y; trolley.position.x = x; hook.position.y = h;
      const top = z.hoist0, bot = h + 0.25;
      cable.scale.y = Math.max(0.01, top - bot); cable.position.y = (top + bot) / 2;
    },
  };
  D.set(c.park.y, c.park.x, z.hook);
  return D;
}

export function buildStatic(scene: THREE.Scene, L: Layout, mats: Mats, opts: { site?: boolean; shell?: boolean; fitted?: boolean } = {}) {
  // 装修 GLB 自带门窗、楼梯、风淋和分区面层。保留设备、围网、物流和划线，不修改仿真共用的布局。
  if (opts.fitted) L = { ...L, WALL26: [], XDOOR26: [], SEAL26: [], CARGO26: [],
    PART26: [], EXIT26: [], FIRE26: undefined, CAT_ZONES: [] };
  const b = new Batcher(mats);
  const B: Batcher['B'] = (...args) => {
    if (opts.fitted && /^(zone|zoneW|zoneR|zoneG)$/.test(args[6])) return;
    b.B(...args);
  };
  const C = b.C.bind(b), S = b.S.bind(b);
  // 成品托盘货架上的货单独一组（fgStatic）：有仿真的页面把它藏掉，改由 FgDyn 按仿真画
  const fb = L.FG_POS?.length ? new Batcher(mats) : null;
  const [b28, b26] = L.buildings;
  const W28 = (lx: number, ly: number): [number, number] => [lx + L.WH.ox, ly + L.WH.oy];

  if (opts.site !== false) {        // 地面、两院之间的围墙（厂区三维页用厂区模型自带的，不画）
    B(-70, -70, -0.14, 100, 120, -0.06, 'ground');
    // 11-17：YARD_WALL = null 表示两院之间的围墙已整道拆除，不画；旧数据（没有这个字段）还按原来的位置画
    const YW = L.YARD_WALL === undefined ? { x0: -40, x1: 29, y0: 25.88, y1: 26.12 } : L.YARD_WALL;
    if (YW) {
      B(YW.x0, YW.y0, 0, L.YARD_GAP[0], YW.y1, 2.2, 'wall');
      B(L.YARD_GAP[1], YW.y0, 0, YW.x1, YW.y1, 2.2, 'wall');
    }
  }

  // 11-18：楼的宽、深、柱子按每栋自己的（28栋 = 实测 26.69 × 49.07、1F 实测柱框；26栋 还是 27 × 50 和 XS × YB）
  const building = (ox: number, oy: number, floor: keyof Mats, open: Open, BW = 27, BD = 50, cols?: number[][]) => {
    if (opts.shell === false) return;   // 11-17：厂区三维页用厂区模型按实测重建的楼外壳（外墙、柱子、楼板），这里不再画 27 × 50 的那套
    B(ox, oy, -0.06, ox + BW, oy + BD, 0, floor);
    const T = 0.24, H = 4.8;
    const seg = (side: string, a: number, c: number, z0: number, z1: number, k: keyof Mats) => {
      if (side === 'S') B(ox + a, oy - T, z0, ox + c, oy, z1, k);
      if (side === 'N') B(ox + a, oy + BD, z0, ox + c, oy + BD + T, z1, k);
      if (side === 'W') B(ox - T, oy + a, z0, ox, oy + c, z1, k);
      if (side === 'E') B(ox + BW, oy + a, z0, ox + BW + T, oy + c, z1, k);
    };
    for (const side of ['S', 'N', 'W', 'E']) {
      const len = side === 'S' || side === 'N' ? BW : BD;
      const ops = (open[side] || []).slice().sort((p, q) => p[0] - q[0]);
      let cur = 0; const solid: Array<[number, number]> = [];
      for (const [a, c, h] of ops) { if (a > cur) solid.push([cur, a]); seg(side, a, c, h, H, 'wall'); cur = c; }
      if (cur < len) solid.push([cur, len]);
      for (const [a, c] of solid) { seg(side, a, c, 0, 1.1, 'wall'); seg(side, a, c, 1.1, 3.5, 'glass'); seg(side, a, c, 3.5, H, 'wall'); }
    }
    if (cols) for (const [x0, y0, x1, y1] of cols) B(ox + x0, oy + y0, 0, ox + x1, oy + y1, H, 'conc');
    else for (const x of L.XS) for (const y of L.YB) B(ox + x - 0.25, oy + y - 0.25, 0, ox + x + 0.25, oy + y + 0.25, H, 'conc');
    const gm = new THREE.LineBasicMaterial({ color: 0x7f8b93, transparent: true, opacity: 0.35 });
    for (const [z0, z1] of [[4.8, 9.0], [9.0, 13.2], [13.2, 14.3]]) {
      const e = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(BW, z1 - z0, BD)), gm);
      e.position.set(ox + BW / 2, (z0 + z1) / 2, -(oy + BD / 2)); scene.add(e);
    }
  };
  building(b28.ox, b28.oy, 'floor1', b28.open, b28.w, b28.d, b28.cols);
  building(b26.ox, b26.oy, 'floor2', b26.open, b26.w, b26.d, b26.cols);   // 11-18 26栋 也按实测外壳、柱子
  // 12-16 两栋连廊门洞改 3.2 m 高（12-15 用户「按照3200」，layout.ts OPEN28 / layout_26.py；输送线底下净高同日调到 2.2 m，箱顶约 3.05 m）。
  // 厂区三维页（shell: false）的楼外壳是厂区模型（build_campus.py 11-19 导出的 网页/model/*.glb），连廊门洞还开到 3.6 m、墙厚 0.2 m →
  // 在洞口上面补一截墙（同 SEAL26 补墙）。自己画外壳的页面按 open 的高度开洞，不用补。厂区模型重新导出、门洞改到 3.2 以后删掉这段
  if (opts.shell === false && !opts.fitted) {
    const SHELL_LINK_H = 3.6, WT = 0.2;
    const heads: Array<[typeof b28, 'N' | 'S', [number, number]]> = [[b26, 'N', L.LINK_X], [b28, 'S', L.LINK28_X]];
    for (const [bd, side, lx] of heads) for (const [a, c, h] of bd.open[side] || []) {
      if (Math.abs(bd.ox + a - lx[0]) > 0.3 || Math.abs(bd.ox + c - lx[1]) > 0.3 || h >= SHELL_LINK_H - 0.01) continue;
      const f = side === 'N' ? bd.oy + bd.d : bd.oy, [y0, y1] = side === 'N' ? [f - WT - 0.01, f + 0.01] : [f - 0.01, f + WT + 0.01];
      B(bd.ox + a + 0.005, y0, h, bd.ox + c - 0.005, y1, SHELL_LINK_H + 0.01, 'wall');
    }
  }
  const inner = (bd: typeof b28) => [bd.ox + 0.24, bd.oy + 0.24, bd.ox + 26.76, bd.oy + 49.76];

  // 隔间：楼梯电梯是实心块，隔墙房间画 3 m 隔墙，其他画地面颜色
  const glazed: number[][] = [];   // 11-27 已画的玻璃隔断段（厂区坐标），共用墙只画一次
  // 12-03 晚 26栋1F 两间办公室在 ROOMS26 里是隔墙房间，WALL26 又按同一个矩形画了一遍到楼板的防火隔墙（带观察窗）：
  // rooms() 落在 WALL26 矩形边线上的段不画（此前两遍都画，3 m 实墙正好把办公室（南）北墙的两樘观察窗堵住）
  const onWall26 = (x0: number, y0: number, x1: number, y1: number) => (L.WALL26 ?? []).some((w) => w.rects.some((q) => (Math.abs(y0 - y1) < 1e-6
    ? (Math.abs(y0 - q[1]) < 0.03 || Math.abs(y0 - q[3]) < 0.03) && x0 >= q[0] - 0.03 && x1 <= q[2] + 0.03
    : (Math.abs(x0 - q[0]) < 0.03 || Math.abs(x0 - q[2]) < 0.03) && y0 >= q[1] - 0.03 && y1 <= q[3] + 0.03)));
  const rooms = (list: Room[], toW: (r: number[]) => number[], bd: typeof b28) => {
    for (const r0 of list) {
      const r: Room = { ...r0, rects: r0.rects.map(toW), doors: (r0.doors ?? []).map(toW), racks: (r0.racks ?? []).map(toW), windows: (r0.windows ?? []).map(toW) };
      if (opts.fitted && (r.kind === 'core' || r.name === '洗手间')) continue;
      if (r.kind === 'core' && (r.name.includes('楼梯') || r.name.includes('电房'))) {   // 电房（11-11：两栋的电房都不能拆）和楼梯间一样画成到顶的实心块
        // 12-04 用户截图框住两栋 1F 两个楼梯间朝车间那面「我记得两栋楼的这里都是有门的，为什么你不画出来，你先去看原始图纸」：
        // 匠芯 11-13 实测原始平面图（26栋、28栋 一楼）和 1幢消防图上，西北、西南楼梯间朝车间那面墙西头都有门，往楼梯间里开
        // （26栋 西北 1.3 m 双扇、西南原洞 1.27 m；28栋 西北 1.5 m 双扇、西南 0.94 m 单扇、合页在西头）。房间数据（r.doors）里一直有，
        // 但楼梯间画成到顶的实心块、只开了货梯门，所以看不见。改：实心块在门后挖一个楼梯厅（到顶敞开、浅色地面），门洞上补过梁，
        // 车间一侧画门框，门扇开着画（转 90° 贴着楼梯厅两侧，往楼梯间里开）。只处理开在南北两面上的门。
        const SD_H = 2.1, SD_T = 0.2;
        const leaves = (a: number, b: number, fi: number, sgn: number) => {   // fi = 门扇合页所在的墙里皮，sgn = 往楼梯间里的方向（±y）
          const n = b - a >= 1.1 ? 2 : 1, lw = (b - a) / n;
          B(a, fi, 0, a + 0.05, fi + sgn * lw, SD_H, 'door');
          if (n === 2) B(b - 0.05, fi, 0, b, fi + sgn * lw, SD_H, 'door');
          return lw;
        };
        const coreBlock = (x0: number, y0: number, x1: number, y1: number, ds: number[][]) => {
          const cuts: Array<{ p0: number; p1: number; a: number; b: number; fy: number; sgn: number; dep: number }> = [];
          for (const d of ds) {
            if (Math.abs(d[1] - d[3]) > 0.01) continue;
            const a = Math.min(d[0], d[2]), b = Math.max(d[0], d[2]), fy = d[1];
            const sgn = Math.abs(fy - y0) < 0.05 ? 1 : Math.abs(fy - y1) < 0.05 ? -1 : 0;
            if (!sgn || a < x0 - 0.01 || b > x1 + 0.01) continue;
            const lw = (b - a) / (b - a >= 1.1 ? 2 : 1);
            cuts.push({ p0: Math.max(x0 + 0.1, a - 0.1), p1: Math.min(x1 - 0.1, b + 0.1), a, b, fy, sgn, dep: Math.min(SD_T + lw + 0.15, y1 - y0 - 0.3) });
          }
          for (const [s0, s1] of subtract(x0, x1, cuts.map((c) => [c.p0, c.p1] as [number, number]))) B(s0, y0, 0, s1, y1, 4.8, 'core');
          for (const c of cuts) {
            const fi = c.fy + c.sgn * SD_T, back = c.fy + c.sgn * c.dep;
            if (c.sgn > 0) B(c.p0, back, 0, c.p1, y1, 4.8, 'core'); else B(c.p0, y0, 0, c.p1, back, 4.8, 'core');   // 楼梯厅后面照旧实心
            B(c.p0, c.fy, 0, c.a, fi, 4.8, 'core'); B(c.b, c.fy, 0, c.p1, fi, 4.8, 'core');                 // 门垛
            B(c.a, c.fy, SD_H + 0.1, c.b, fi, 4.8, 'core');                                                  // 过梁到顶
            B(c.p0, fi, 0, c.p1, back, 0.012, 'zoneW');                                                     // 楼梯厅地面
            const hy = c.fy - c.sgn * 0.05;                                                                   // 车间一侧门框
            B(c.a - 0.08, hy, 0, c.a, c.fy, SD_H + 0.1, 'frame'); B(c.b, hy, 0, c.b + 0.08, c.fy, SD_H + 0.1, 'frame'); B(c.a - 0.08, hy, SD_H, c.b + 0.08, c.fy, SD_H + 0.1, 'frame');
            leaves(c.a, c.b, fi, c.sgn);
          }
        };
        // 12-04 用户截图框住两栋西北楼梯间「为什么这一块不按照实际来建模呢？这一块是有通道的，你直接做成了方块」：有实测格局（L.STAIRS1F）的楼梯间
        // 不再画实心块——西头楼梯厅（通道）敞开、浅灰地面；朝车间那面墙（带门）、东墙到 4.8 m；双跑梯：第一跑实心踏步、东头休息平台、
        // 第二跑踏步板（剖到 4.8 m 为止），梯井一道栏板；26栋西南楼梯下的小间（带门）。没有实测格局的照旧用 coreBlock。
        const STS = L.STAIRS1F ?? [];
        const specIn = (q: number[]) => STS.find((s) => s.fx0 > q[0] && s.fx1 < q[2] && s.a[0] > q[1] - 0.3 && s.a[1] < q[3] + 0.3);
        const stairsIn = (s: Stair1F, q: number[], floorX0: number, noRoom = false) => {   // 12-07 晚 noRoom：楼梯下小间并进更衣风淋室，不画
          const p = stairParts(s), CUT = 4.8;
          B(floorX0, q[1], 0, q[2], q[3], 0.012, 'conc');                                                          // 楼梯间地面（楼梯厅 = 通道）
          for (const [a, b, z] of p.stepsA) if (z <= CUT) B(a, s.a[0], 0, b, s.a[1], z, 'stair');                  // 第一跑：实心踏步
          B(s.fx1, p.y0, p.zl - 0.2, s.land1, p.y1, p.zl, 'stair');                                                 // 休息平台
          for (const [a, b, z] of p.stepsB) if (z <= CUT) B(a, s.b2[0], z - 0.3, b, s.b2[1], z, 'stair');          // 第二跑：踏步板（下面斜板示意）
          const wc = (p.well[0] + p.well[1]) / 2;
          for (const [a, b, z] of [...p.stepsA, ...p.stepsB]) if (z <= CUT) B(a, wc - 0.02, z, b, wc + 0.02, Math.min(CUT, z + 0.9), 'frame');   // 梯井栏板
          B(s.fx1 - 0.02, p.well[0], p.zl, s.fx1 + 0.02, p.well[1], p.zl + 0.9, 'frame');
          if (s.east) B(s.east[0], q[1], 0, s.east[1], q[3], 4.8, 'core');                                         // 东墙（西南两个楼梯间）
          if (s.room && !noRoom) {                                                                                   // 楼梯下小间：西墙、南墙（2.0 m 门，门扇开着往里）、东墙
            const [x0, y0, x1, y1, d0, d1] = s.room, T = 0.12;
            B(x0, y0, 0, x0 + T, y1, 4.8, 'part'); B(x1 - T, y0, 0, x1, y1, 4.8, 'part');
            for (const [a, b] of subtract(x0, x1, [[d0, d1]])) B(a, y0, 0, b, y0 + T, 4.8, 'part');
            B(d0, y0, 2.0, d1, y0 + T, 4.8, 'part'); B(d0, y0 + T, 0, d0 + 0.05, y0 + T + (d1 - d0), 2.0, 'door');
          }
        };
        const hallWall = (x0: number, x1: number, fy: number, sgn: number, ds: number[][]) => {   // 朝车间那面墙：fy = 车间一侧墙面，sgn = 往楼梯间里（±y）；门上过梁、车间一侧门框、门扇往楼梯间里开
          const doors = ds.filter((d) => Math.abs(d[1] - d[3]) < 0.01 && Math.abs(d[1] - fy) < 0.12).map((d) => [Math.min(d[0], d[2]), Math.max(d[0], d[2])] as [number, number]).filter(([a, b]) => a >= x0 - 0.01 && b <= x1 + 0.01);
          const wy = fy + sgn * SD_T;
          for (const [a, b] of subtract(x0, x1, doors)) B(a, fy, 0, b, wy, 4.8, 'core');
          for (const [a, b] of doors) {
            B(a, fy, SD_H + 0.1, b, wy, 4.8, 'core');
            const hy = fy - sgn * 0.05;
            B(a - 0.08, hy, 0, a, fy, SD_H + 0.1, 'frame'); B(b, hy, 0, b + 0.08, fy, SD_H + 0.1, 'frame'); B(a - 0.08, hy, SD_H, b + 0.08, fy, SD_H + 0.1, 'frame');
            leaves(a, b, wy, sgn);
          }
        };
        const realStair = (q: number[], ds: number[][]) => {   // q = 楼梯那块（不含货梯）；朝车间那面 = 不贴外墙的那条南 / 北边
          const s = specIn(q);
          if (!s) return false;
          const south = Math.abs(q[1] - (bd.oy + 0.2)) > 0.3;   // 南边不是外墙 → 朝车间的墙在南边
          hallWall(q[0], q[2], south ? q[1] : q[3], south ? 1 : -1, ds);
          stairsIn(s, q, q[0]);
          return true;
        };
        for (const q of r.rects) {
          const G = L.GOWN26;
          if (G && r.name.includes('楼梯') && G.stair.every((v, i) => Math.abs(v - q[i]) < 0.05)) {   // 12-02 西南楼梯间首层做更衣：只把梯段、楼梯下小间画成实心块
            const gs = specIn(q);   // 12-04 有实测格局：梯段、平台、楼梯下小间按图画（不再是实心块）
            const P = G.part;   // 12-07 晚 楼梯间北半截隔成更衣风淋室：楼梯间地面整块画、房间地面盖在上面；南面隔墙（留门）、东墙（原楼梯下小间东墙）
            if (gs) stairsIn(gs, q, P ? q[0] : G.rect[2], !!G.merged); else for (const k of G.keep) B(k[0], k[1], 0, k[2], k[3], 4.8, 'core');
            const [gx0, gy0, gx1, gy1] = G.rect;
            B(gx0, gy0, 0, gx1, gy1, P ? 0.018 : 0.012, 'zoneW');                                       // 更衣地面
            if (P) {
              const [d0, d1] = P.door, T = P.t, sp = gs ? stairParts(gs) : null;
              // 12-07 晚 按实测图房间伸到第二跑底下（lx 6.51）：那一段隔墙（原楼梯下小间南墙）、东墙只砌到梯段底（踏步板底 z − 0.3）
              const top = (a: number, b: number) => { const st = sp?.stepsB.find((q) => a >= q[0] - 0.01 && b <= q[1] + 0.01); return st ? Math.min(4.8, st[2] - 0.3) : 4.8; };
              const cuts = sp ? sp.stepsB.map((q) => q[0]) : [];
              for (const [a, b] of subtract(gx0, gx1, [[d0, d1]])) {
                const xs = [a, ...cuts.filter((x) => x > a + 0.01 && x < b - 0.01).sort((p2, q2) => p2 - q2), b];
                for (let i = 0; i < xs.length - 1; i++) B(xs[i], gy0, 0, xs[i + 1], gy0 + T, top(xs[i], xs[i + 1]), 'part');
              }
              B(d0, gy0, 2.0, d1, gy0 + T, top(d0, d1), 'part'); B(d0, gy0 + T, 0, d0 + 0.05, gy0 + T + (d1 - d0), 2.0, 'door');   // 门头、门扇（往里开着）
              if (G.merged) B(gx1 - T, gy0, 0, gx1, gy1, sp ? sp.stepsB[0][2] - 0.3 : 4.8, 'part');
            } else if (G.merged && gs?.room) {
              // 拟拆范围只含西、南两面，保留原小间靠平台一侧的端墙。
              const [, y0, x1, y1] = gs.room;
              B(x1 - 0.12, y0, 0, x1, y1, stairParts(gs).stepsB[0][2] - 0.3, 'part');
            }
            // 北侧原洞与设备通行净口分别建模。
            const sd = (r.doors ?? []).find((d) => Math.abs(d[1] - gy1) < 0.05 && Math.abs(d[3] - gy1) < 0.05 && Math.min(d[0], d[2]) >= gx0 - 0.01 && Math.max(d[0], d[2]) <= G.keep[1][0] + 0.01);
            const [da, db] = sd ? [Math.min(sd[0], sd[2]), Math.max(sd[0], sd[2])] : [G.doorN[0], G.doorN[1]];
            for (const [a, b] of subtract(gx0, gs ? q[2] : G.keep[1][0], [[da, db]])) B(a, gy1 - 0.06, 0, b, gy1 + 0.06, 4.8, 'core');   // 朝车间那面墙，留门（风淋室进门）；12-04 有实测格局时整面画到东墙
            const port = stairShowerPort(L, [da, gy1, db, gy1]);
            B(da, gy1 - 0.06, port ? SD_H : SD_H + 0.1, db, gy1 + 0.06, 4.8, 'core');
            if (port) {
              for (const [a, b] of subtract(da, db, [[port[1], port[2]]])) B(a, gy1 - 0.06, 0, b, gy1 + 0.06, SD_H, 'shower');
            } else {
              B(da - 0.08, gy1 - 0.11, 0, da, gy1 - 0.06, SD_H + 0.1, 'frame'); B(db, gy1 - 0.11, 0, db + 0.08, gy1 - 0.06, SD_H + 0.1, 'frame'); B(da - 0.08, gy1 - 0.11, SD_H, db + 0.08, gy1 - 0.06, SD_H + 0.1, 'frame');
              leaves(da, db, gy1 - 0.06, -1);
            }
            for (const [x0, y0, x1, y1, h] of G.lockers) {   // 柜子 + 柜门缝（12-07 晚 沿 x 摆的柜子贴北墙、门朝南）
              B(x0, y0, 0, x1, y1, h, 'steel');
              if (x1 - x0 > y1 - y0) for (let x = x0 + 0.4; x < x1 - 0.05; x += 0.4) B(x - 0.006, y0 - 0.005, 0.05, x + 0.006, y0, h - 0.05, 'dark');
              else for (let y = y0 + 0.4; y < y1 - 0.05; y += 0.4) B(x1, y - 0.006, 0.05, x1 + 0.005, y + 0.006, h - 0.05, 'dark');
            }
            if (G.bench) { const [x0, y0, x1, y1, h] = G.bench; B(x0, y0, h - 0.05, x1, y1, h, 'table'); for (const x of [x0 + 0.1, (x0 + x1) / 2, x1 - 0.15]) B(x, y0 + 0.05, 0, x + 0.05, y1 - 0.05, h - 0.05, 'steel'); }   // 换鞋凳
            { const [x0, y0, x1, y1, h, ms] = G.sink; B(x0, y0, 0, x1, y1, h, 'white'); if (ms === 1) B(x0 + 0.05, y0, h + 0.3, x1 - 0.05, y0 + 0.02, h + 0.75, 'glass'); else B(x1 - 0.02, y0 + 0.1, h + 0.3, x1, y1 - 0.1, h + 0.75, 'glass'); }   // 洗手台 + 镜子（12-07 晚 ms = 1：镜子在南面）
            // 12-03 晚「衣柜可以搬到门外，然后更衣在楼梯间，做风淋门」：衣柜在楼梯外门外面（南外墙外）+ 雨棚
            for (const [x0, y0, x1, y1, h] of (G as { outLockers?: number[][] }).outLockers ?? []) { B(x0, y0, 0, x1, y1, h, 'steel'); for (let x = x0 + 0.4; x < x1 - 0.05; x += 0.4) B(x - 0.006, y0 - 0.005, 0.05, x + 0.006, y0, h - 0.05, 'dark'); }
            { const c = (G as { outCanopy?: number[] }).outCanopy; if (c) { B(c[0], c[1], c[4], c[2], c[3], c[4] + 0.08, 'steel'); for (const x of [c[0] + 0.1, c[2] - 0.15]) B(x, c[1] + 0.05, 0, x + 0.05, c[1] + 0.1, c[4], 'steel'); } }
            continue;
          }
          if (!r.name.includes('货梯')) { if (!(r.name.includes('楼梯') && realStair(q, r.doors ?? []))) coreBlock(q[0], q[1], q[2], q[3], r.name.includes('楼梯') ? r.doors ?? [] : []); continue; }   // 12-04 楼梯间朝车间的门 / 按实测格局
          // 北端「楼梯 / 货梯」数据里是一整块；11-10「画清楚货梯」：按 1幢消防图分开画（同 模型/floors_upper.py 的 CORES）——
          // 楼梯 lx 0.2–9.4 实心块；货梯井 lx 9.6–13.6，顶面深色；中间、东头 0.2 m 是隔墙；南面电梯门 lx 10.4–12.8（关着，2.4 m 高，带门框）
          // 11-27「不要挡住电梯」：原来按 1幢消防图写死（井 lx 9.6–13.6、门 10.4–12.8），28栋 比实测宽了 1.2 m、压到洗手间里。
          // 改按房间数据：电梯门 = 这块南墙上东边那樘门（实测 28栋 10.17–11.67、26栋 10.27–11.87），井从门西 1.2 m 到核心筒东墙内（q[2] − 0.12），楼梯 / 货梯之间 0.2 m 隔墙
          const ld = (r.doors ?? []).filter((d) => Math.abs(d[1] - q[1]) < 0.05 && Math.abs(d[3] - q[1]) < 0.05 && (d[0] + d[2]) / 2 > q[0] + 6).sort((a, b) => b[0] - a[0])[0];
          const [s1, l0, l1, d0, d1] = ld ? [ld[0] - 1.4, ld[0] - 1.2, q[2] - 0.12, ld[0], ld[2]] : [9.4, 9.6, 13.6, 10.4, 12.8].map((v) => bd.ox + v), y0 = q[1], y1 = q[3];
          { const sds = (r.doors ?? []).filter((d) => d !== ld && Math.max(d[0], d[2]) <= s1 + 0.01);   // 12-04 楼梯那块：朝车间的楼梯门（原始图上有）；有实测格局就按图画楼梯厅 + 双跑梯
            if (!realStair([q[0], y0, s1, y1], sds)) coreBlock(q[0], y0, s1, y1, sds); }
          B(l0, y0, 0, l1, y1, 4.8, 'core');
          B(l0 + 0.3, y0 + 0.3, 4.8, l1 - 0.3, y1 - 0.3, 4.83, 'dark');
          B(s1, y0, 0, l0, y1, 4.8, 'part'); if (q[2] > l1 + 0.01) B(l1, y0, 0, q[2], y1, 4.8, 'part');
          B(d0, y0 - 0.08, 0, d1, y0, 2.4, 'steel');
          B((d0 + d1) / 2 - 0.012, y0 - 0.09, 0, (d0 + d1) / 2 + 0.012, y0 - 0.08, 2.4, 'dark');   // 两扇门中缝
          B(d0 - 0.15, y0 - 0.14, 0, d0, y0, 2.6, 'frame'); B(d1, y0 - 0.14, 0, d1 + 0.15, y0, 2.6, 'frame');
          B(d0, y0 - 0.14, 2.4, d1, y0, 2.6, 'frame');
        }
        continue;
      }
      const ncZone = r.name === '退货区' || r.name === '不合格品区';   // 11-17 28栋1F 退货区、不合格品区：红色地面 + 红线划区（同 26栋 的不合格品区）
      const floor: keyof Mats = r.kind === 'walk' ? 'zoneG' : r.kind === 'open' && !r.fence && !ncZone ? 'zoneW' : 'zoneR';
      for (const q of r.rects) B(q[0], q[1], 0, q[2], q[3], 0.006, floor);
      if (ncZone) for (const [x0, y0, x1, y1] of r.rects) {
        const t = 0.06;
        B(x0, y0, 0, x1, y0 + t, 0.012, 'red'); B(x0, y1 - t, 0, x1, y1, 0.012, 'red'); B(x0, y0, 0, x0 + t, y1, 0.012, 'red'); B(x1 - t, y0, 0, x1, y1, 0.012, 'red');
      }
      if (r.name === '成品待放行区') for (const [x0, y0, x1, y1] of r.rects) {   // 11-18 成品待放行区：黄线划区
        const t = 0.06;
        B(x0, y0, 0, x1, y0 + t, 0.012, 'lane'); B(x0, y1 - t, 0, x1, y1, 0.012, 'lane'); B(x0, y0, 0, x0 + t, y1, 0.012, 'lane'); B(x1 - t, y0, 0, x1, y1, 0.012, 'lane');
      }
      for (const [x0, y0, x1, y1] of r.racks ?? []) {   // 11-19 26栋模仓的模具架：四根立柱、三层板，每层两副模具（深灰块）
        for (const [px, py] of [[x0, y0], [x1 - 0.06, y0], [x0, y1 - 0.06], [x1 - 0.06, y1 - 0.06]]) B(px, py, 0, px + 0.06, py + 0.06, 2.0, 'steel');
        const along = x1 - x0 >= y1 - y0;
        for (const z of [0.1, 0.8, 1.5]) {
          B(x0, y0, z, x1, y1, z + 0.04, 'frame');
          for (const k of [0, 1]) {
            const [a0, a1] = along ? [x0 + 0.15 + k * (x1 - x0) / 2, x0 - 0.15 + (k + 1) * (x1 - x0) / 2] : [y0 + 0.15 + k * (y1 - y0) / 2, y0 - 0.15 + (k + 1) * (y1 - y0) / 2];
            if (along) B(a0, y0 + 0.15, z + 0.04, a1, y1 - 0.15, z + 0.42, 'dark'); else B(x0 + 0.15, a0, z + 0.04, x1 - 0.15, a1, z + 0.42, 'dark');
          }
        }
      }
      for (const b of r0.benches ?? []) {   // 11-21 26栋模具保养维修区：[x0, y0, x1, y1, 高]；矮的画台子（台面 + 四条腿），高的画柜子
        const [x0, y0, x1, y1] = toW(b.slice(0, 4)), h = b[4] ?? 0.85;
        if (h > 1.2) { B(x0, y0, 0, x1, y1, h, 'steel'); continue; }
        B(x0, y0, h - 0.05, x1, y1, h, 'frame');
        for (const [px, py] of [[x0, y0], [x1 - 0.06, y0], [x0, y1 - 0.06], [x1 - 0.06, y1 - 0.06]]) B(px, py, 0, px + 0.06, py + 0.06, h - 0.05, 'steel');
        B(x0 + 0.05, y0 + 0.05, 0.15, x1 - 0.05, y1 - 0.05, 0.18, 'frame');
      }
      if (r.name === '洗手间') for (const [x0, y0, , y1] of r.rects) {
        const { partitions, pans, leaves, panelBottom, panelTop, counter: [a, b, c, d] } = washroom28(x0, y0, y1);
        for (const [l, s, e, n] of partitions) B(l, s, panelBottom, e, n, panelTop, 'table');
        for (const [x, y, yaw] of leaves) B(x - 0.30, y - 0.01, panelBottom, x + 0.30, y + 0.01, panelTop, 'door', yaw);
        for (const [x, y] of pans) {
          B(x - 0.25, y - 0.318, 0.01, x + 0.25, y + 0.318, 0.05, 'white');
          B(x - 0.11, y - 0.23, 0.05, x + 0.11, y + 0.23, 0.055, 'dark');
        }
        B(a, b, 0.78, c, d, 0.82, 'table');
        for (const x of [a + 0.4, c - 0.4]) B(x - 0.225, b + 0.08, 0.82, x + 0.225, d - 0.1, 0.87, 'white');
      }
      if (r.name === '会议室') for (const [x0, y0, x1, y1] of r.rects.slice(0, 1)) {   // 12-02 26栋1F 北头会议室还原：中间一张会议桌（顺长边，约 3.0 × 1.2）+ 8 把椅子（长边各 3、两头各 1）
        const along = x1 - x0 >= y1 - y0, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
        const tl = Math.min(3.0, (along ? x1 - x0 : y1 - y0) - 2.4), tw = 1.2;
        const R2 = (a0: number, b0: number, a1: number, b1: number, z0: number, z1: number, m: keyof Mats) =>   // a 沿长边、b 沿短边（相对房间中心）
          along ? B(cx + a0, cy + b0, z0, cx + a1, cy + b1, z1, m) : B(cx + b0, cy + a0, z0, cx + b1, cy + a1, z1, m);
        R2(-tl / 2, -tw / 2, tl / 2, tw / 2, 0.72, 0.76, 'table');
        for (const a of [-tl / 2 + 0.35, tl / 2 - 0.35]) R2(a - 0.08, -0.25, a + 0.08, 0.25, 0, 0.72, 'dark');
        const chair = (a: number, b: number, da: number, db: number) => {   // (da, db) = 椅背方向（离桌子）
          R2(a - 0.22, b - 0.22, a + 0.22, b + 0.22, 0.42, 0.47, 'dark');
          R2(a - 0.04, b - 0.04, a + 0.04, b + 0.04, 0, 0.42, 'steel');
          const ba = a + da * 0.2, bb = b + db * 0.2;
          R2(da ? ba - 0.03 : a - 0.22, db ? bb - 0.03 : b - 0.22, da ? ba + 0.03 : a + 0.22, db ? bb + 0.03 : b + 0.22, 0.47, 0.9, 'dark');
        };
        for (const a of [-tl / 3, 0, tl / 3]) { chair(a, -tw / 2 - 0.35, 0, -1); chair(a, tw / 2 + 0.35, 0, 1); }
        chair(-tl / 2 - 0.35, 0, -1, 0); chair(tl / 2 + 0.35, 0, 1, 0);
      }
      // 12-03 晚 用户「改名并加观察窗」：26栋1F 北头会议室改作注塑车间办公室——3 张办公桌（1.4 × 0.7）贴南墙、人朝南对着观察窗；西北角小会议桌（1.2 × 0.8）4 座；西墙 3 组文件柜。
      // 东墙 1.5 m 门往里开（两扇各 0.75，扫到 lx 23.25）、北外墙门（lx 21.0–22.2）之间留通路：桌椅都在 lx 22.8 以西、小会议桌在 20.4 以西
      if (r.name === '注塑车间办公室') for (const [x0, y0, , y1] of r.rects.slice(0, 1)) {
        const chair = (cx: number, cy: number, by: number) => {   // by = 椅背在哪边（+1 北、−1 南）
          B(cx - 0.22, cy - 0.22, 0.42, cx + 0.22, cy + 0.22, 0.47, 'dark'); B(cx - 0.04, cy - 0.04, 0, cx + 0.04, cy + 0.04, 0.42, 'steel');
          const yb = cy + by * 0.2; B(cx - 0.22, yb - 0.03, 0.47, cx + 0.22, yb + 0.03, 0.9, 'dark');
        };
        for (let k = 0; k < 3; k++) {   // 办公桌：桌面、两头侧板、显示器（压低，不挡窗）、椅子
          const a = x0 + 0.3 + k * 1.4, b = a + 1.4, d0 = y0 + 0.08, d1 = d0 + 0.7;
          B(a, d0, 0.72, b, d1, 0.75, 'table'); B(a, d0, 0, a + 0.04, d1, 0.72, 'steel'); B(b - 0.04, d0, 0, b, d1, 0.72, 'steel');
          B((a + b) / 2 - 0.28, d0 + 0.12, 0.8, (a + b) / 2 + 0.28, d0 + 0.15, 1.12, 'dark'); B((a + b) / 2 - 0.03, d0 + 0.15, 0.75, (a + b) / 2 + 0.03, d0 + 0.2, 0.8, 'steel');
          chair((a + b) / 2, d1 + 0.42, 1);
        }
        { const a = x0 + 0.95, b = a + 1.2, c0 = y1 - 1.57, c1 = c0 + 0.8;   // 小会议桌 + 4 把椅子（南北各 2）
          B(a, c0, 0.72, b, c1, 0.75, 'table'); for (const x of [a + 0.3, b - 0.3]) B(x - 0.04, (c0 + c1) / 2 - 0.2, 0, x + 0.04, (c0 + c1) / 2 + 0.2, 0.72, 'dark');
          for (const x of [a + 0.3, b - 0.3]) { chair(x, c0 - 0.35, -1); chair(x, c1 + 0.35, 1); } }
        for (let k = 0; k < 3; k++) {   // 文件柜：贴西墙，0.45 深 × 0.6 宽 × 1.8 高，柜门缝
          const c0 = y1 - 0.1 - (k + 1) * 0.6; B(x0 + 0.06, c0, 0, x0 + 0.51, c0 + 0.58, 1.8, 'steel'); B(x0 + 0.51, c0 + 0.285, 0.05, x0 + 0.515, c0 + 0.295, 1.75, 'dark');
        }
      }
      if (r.name === '化学品间') for (const [x0, y0, , y1] of r.rects.slice(0, 1)) {   // 11-18 L 形：柜子、托盘只放南边大块   // 11-16：东墙一排防爆柜（橙），南墙边一个防漏托盘
        const x1 = r.rects[0][2];
        for (let yy = y0 + 0.2; yy + 1.1 <= y1 - 0.2 + 1e-6; yy += 1.2) { B(x1 - 0.5, yy, 0, x1 - 0.04, yy + 1.1, 1.65, 'vest'); B(x1 - 0.52, yy + 0.53, 0.75, x1 - 0.5, yy + 0.57, 1.2, 'dark'); }
        B(x0 + 0.25, y0 + 0.1, 0, x0 + 1.55, y0 + 0.95, 0.3, 'dark');
      }
      if (opts.fitted && !r.fence) continue;
      const wallH = r.name === '电子仓防静电房' || r.name === '成品仓' ? 4.2 : 3.0;   // 11-17 防静电房的隔断在货架中缝、封到梁底（货架 3.4 m 高，3 m 的墙会埋在货架里）；11-18 成品仓隔墙到顶
      // 西墙人员门南端为轴向西开，电池仓双扇甲级防火门向南开，均画全开状态复核通道。门段已经换成世界坐标。
      const storageDoors = (r.doors ?? []).filter(([x0, y0, x1, y1]) =>
        (r.name === '电子仓防静电房' && Math.abs(x1 - x0) < 0.01) || (r.name === '电池仓' && Math.abs(y1 - y0) < 0.01));
      for (const [x0, y0, x1, y1] of storageDoors) {
        if (r.name === '电子仓防静电房') {
          B(x0 - 0.06, y0, 2.1, x0 + 0.06, y1, wallH, 'part');
          B(x0 - (y1 - y0), y0, 0.02, x0, y0 + 0.045, 2.09, 'door');
        } else {
          B(x0, y0 - 0.06, 2.1, x1, y0 + 0.06, wallH, 'part');
          for (const x of [x0, x1 - 0.045]) B(x, y0 - (x1 - x0) / 2, 0.02, x + 0.045, y0, 2.09, 'door');
        }
      }
      if (r.name === '成品仓' && r.kind === 'wall') for (const d of r.doors ?? []) {   // 11-18 成品仓快速门（南墙 2、东墙 AGV 门 1）：门头封板 + 卷帘箱 + 两边导轨，开着画
        const [a0, b0, a1, b1] = d;   // r.doors 已换成厂区坐标
        const rt = RACK_TOP(L);                          // 11-30 货架加到 9 层，隔断从货架顶起（原 3.4）
        if (Math.abs(b0 - b1) < 1e-6) { B(a0, b0 - 0.06, rt, a1, b0 + 0.06, 4.2, 'part'); B(a0, b0 - 0.2, rt, a1, b0 + 0.2, rt + 0.3, 'dark'); B(a0 - 0.08, b0 - 0.1, 0, a0, b0 + 0.1, rt, 'steel'); B(a1, b0 - 0.1, 0, a1 + 0.08, b0 + 0.1, rt, 'steel'); }
        else { B(a0 - 0.06, b0, rt, a0 + 0.06, b1, 4.2, 'part'); B(a0 - 0.2, b0, rt, a0 + 0.2, b1, rt + 0.3, 'dark'); B(a0 - 0.1, b0 - 0.08, 0, a0 + 0.1, b0, rt, 'steel'); B(a0 - 0.1, b1, 0, a0 + 0.1, b1 + 0.08, rt, 'steel'); }
      }
      if ((r.kind === 'wall' || r.kind === 'core') && r.glazing) for (const [x0, y0, x1, y1] of wallSegments(r, inner(bd))) {
        // 11-27 玻璃隔断：upper = 下部 1.2 m 实体防撞 + 上部玻璃（成品仓，有叉车）；full = 0.12 m 踢脚 + 整面玻璃（检验区）。
        // 和前面已画的隔断（玻璃或实体墙）重合的那段不再画（检验区南墙 = 成品仓北墙，11-27 起成品仓改回实体墙，这段按实体墙）
        const hz = Math.abs(y0 - y1) < 1e-6;
        if (glazed.some((g) => (hz ? Math.abs(g[1] - y0) < 0.05 && Math.abs(g[3] - y1) < 0.05 && g[0] <= x0 + 0.05 && g[2] >= x1 - 0.05
          : Math.abs(g[0] - x0) < 0.05 && Math.abs(g[2] - x1) < 0.05 && g[1] <= y0 + 0.05 && g[3] >= y1 - 0.05))) continue;
        glazed.push([x0, y0, x1, y1]);
        const sh = r.glazing === 'upper' ? 1.2 : 0.12;
        B(x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, sh, r.glazing === 'upper' ? 'part' : 'dark');
        B(x0 - 0.04, y0 - 0.04, sh, x1 + 0.04, y1 + 0.04, sh + 0.05, 'frame');
        B(x0 - 0.01, y0 - 0.01, sh + 0.05, x1 + 0.01, y1 + 0.01, wallH - 0.08, 'glass');
        B(x0 - 0.04, y0 - 0.04, wallH - 0.08, x1 + 0.04, y1 + 0.04, wallH, 'frame');
        const len = hz ? x1 - x0 : y1 - y0, n = Math.max(1, Math.round(len / 1.2));   // 竖框约 1.2 m 一根
        for (let k = 0; k <= n; k++) {
          const t = (hz ? x0 : y0) + (len * k) / n;
          if (hz) B(t - 0.025, y0 - 0.04, sh, t + 0.025, y0 + 0.04, wallH, 'frame'); else B(x0 - 0.04, t - 0.025, sh, x0 + 0.04, t + 0.025, wallH, 'frame');
        }
        if (r.glazing === 'upper') {   // 防撞警示条（黄）：玻璃 1.5 m 高一道
          if (hz) { B(x0, y0 - 0.02, 1.45, x1, y0 - 0.012, 1.55, 'lane'); B(x0, y0 + 0.012, 1.45, x1, y0 + 0.02, 1.55, 'lane'); }
          else { B(x0 - 0.02, y0, 1.45, x0 - 0.012, y1, 1.55, 'lane'); B(x0 + 0.012, y0, 1.45, x0 + 0.02, y1, 1.55, 'lane'); }
        }
      } else if (r.kind === 'wall' || r.kind === 'core') for (const [x0, y0, x1, y1] of wallSegments(r, inner(bd))) {
        glazed.push([x0, y0, x1, y1]);
        if (onWall26(x0, y0, x1, y1)) continue;   // 12-03 晚 这段由 WALL26 画（防火隔墙到楼板 + 观察窗），这里再画 3 m 实墙会把观察窗堵上
        // 11-27 实体墙上的观察窗（检验区北墙）：窗洞以外照画到顶的墙；窗洞里画窗下墙（0.9 m）、窗上墙（2.4 m 起）、窗框、竖梃和玻璃
        const hz = Math.abs(y0 - y1) < 1e-6, [a0, b0] = hz ? [x0, x1] : [y0, y1];
        const wins = (r.windows ?? []).filter((w) => (hz ? Math.abs(w[1] - y0) < 0.05 && Math.abs(w[3] - y0) < 0.05 : Math.abs(w[0] - x0) < 0.05 && Math.abs(w[2] - x0) < 0.05))
          .map((w): [number, number] => (hz ? [Math.max(w[0], a0), Math.min(w[2], b0)] : [Math.max(w[1], a0), Math.min(w[3], b0)])).filter(([w0, w1]) => w1 - w0 > 0.3);
        if (!wins.length) {
          // 两端的搭接只用在墙角，避免把这两樘门洞各缩窄 120 mm。
          const left = storageDoors.some((d) => Math.hypot(d[2] - x0, d[3] - y0) < 0.01);
          const right = storageDoors.some((d) => Math.hypot(d[0] - x1, d[1] - y1) < 0.01);
          B(x0 - (hz && left ? 0 : 0.06), y0 - (!hz && left ? 0 : 0.06), 0,
            x1 + (hz && right ? 0 : 0.06), y1 + (!hz && right ? 0 : 0.06), wallH, 'part');
          continue;
        }
        const W = (s0: number, s1: number, z0: number, z1: number, m: keyof Mats, t = 0.06) => (hz ? B(s0, y0 - t, z0, s1, y0 + t, z1, m) : B(x0 - t, s0, z0, x0 + t, s1, z1, m));
        for (const [s0, s1] of subtract(a0, b0, wins)) W(s0 - (s0 === a0 ? 0.06 : 0), s1 + (s1 === b0 ? 0.06 : 0), 0, wallH, 'part');
        for (const [w0, w1] of wins) {
          const [sill, head] = [0.9, 2.4];
          W(w0, w1, 0, sill, 'part'); W(w0, w1, head, wallH, 'part');
          W(w0, w1, sill, sill + 0.05, 'frame', 0.09); W(w0, w1, head - 0.05, head, 'frame', 0.07);
          W(w0, w0 + 0.05, sill, head, 'frame', 0.07); W(w1 - 0.05, w1, sill, head, 'frame', 0.07);
          const n = Math.max(1, Math.round((w1 - w0) / 1.4));   // 竖梃约 1.4 m 一根
          for (let k = 1; k < n; k++) { const t = w0 + ((w1 - w0) * k) / n; W(t - 0.025, t + 0.025, sill, head, 'frame', 0.05); }
          W(w0 + 0.05, w1 - 0.05, sill + 0.05, head - 0.05, 'glass', 0.01);
        }
      }
      else if (r.fence) for (const [x0, y0, x1, y1] of wallSegments(r, inner(bd))) {   // 11-09 可上锁围网（不砌墙），门洞处留围网门
        B(x0 - 0.03, y0 - 0.03, 0, x1 + 0.03, y1 + 0.03, 2.0, 'fence'); B(x0 - 0.05, y0 - 0.05, 1.96, x1 + 0.05, y1 + 0.05, 2.02, 'frame');
      }
    }
  };
  rooms(L.ROOMS28, (q) => [q[0] + b28.ox, q[1] + b28.oy, q[2] + b28.ox, q[3] + b28.oy], b28);
  if (!opts.fitted && L.ESD28) for (const [x0, y0, x1] of L.ESD28.doors) {   // 11-17 防静电房两头的快速卷帘门：门头封板 + 卷帘箱 + 两边导轨（门开着画，机器人照常进出）
    // 12-16 两樘合成一樘 3.69 × 4.0 m（wh28_unmanned.ts ESD28）：门洞净高 3.8 → 4.0（导轨到 4.0，门头封板 4.0 到隔墙顶 4.2，卷帘箱贴在门头外面）。此前门洞按 3.8 画
    const [a, b, y] = [x0 + b28.ox, x1 + b28.ox, y0 + b28.oy], dh = 4.0;
    B(a, y - 0.06, dh, b, y + 0.06, 4.2, 'part'); B(a, y - 0.2, dh, b, y + 0.2, 4.2, 'dark');
    B(a - 0.08, y - 0.1, 0, a, y + 0.1, dh, 'steel'); B(b, y - 0.1, 0, b + 0.08, y + 0.1, dh, 'steel');
  }
  if (L.CHEM28) {   // 化学品间门外的洗眼器（11-16）：立柱 + 白色洗眼盆
    const [ex, ey] = [L.CHEM28.eyewash[0] + b28.ox, L.CHEM28.eyewash[1] + b28.oy];
    B(ex - 0.05, ey - 0.05, 0, ex + 0.05, ey + 0.05, 1.0, 'steel'); B(ex - 0.18, ey - 0.18, 0.95, ex + 0.18, ey + 0.18, 1.05, 'white');
    const ch = L.CHEM28;
    if (ch.outdoor && ch.out) {   // 11-19g 化学品仓搬到楼外东南角小房：东墙一排防爆柜（橙）、西南角防漏托盘；厂区三维页的墙、门、屋顶在厂区模型里，只有自己画楼壳的页面（仓储演示）在这里画墙
      const [x0, y0, x1, y1] = [ch.rect[0] + b28.ox, ch.rect[1] + b28.oy, ch.rect[2] + b28.ox, ch.rect[3] + b28.oy];
      for (let yy = y0 + 0.2; yy + 1.1 <= y1 - 0.2 + 1e-6; yy += 1.2) { B(x1 - 0.5, yy, 0, x1 - 0.04, yy + 1.1, 1.65, 'vest'); B(x1 - 0.52, yy + 0.53, 0.75, x1 - 0.5, yy + 0.57, 1.2, 'dark'); }
      B(x0 + 0.25, y0 + 0.1, 0, x0 + 1.55, y0 + 0.95, 0.3, 'dark');
      if (opts.shell !== false) {
        const [o0, p0, o1, p1] = [ch.out[0] + b28.ox, ch.out[1] + b28.oy, ch.out[2] + b28.ox, ch.out[3] + b28.oy];
        const [d0, d1] = [ch.door[1] + b28.oy, ch.door[3] + b28.oy], H = 3.0;
        B(o0, p0, -0.06, o1, p1, 0, 'zoneR');
        B(o0, p0, 0, o1, y0, H, 'part'); B(o0, y1, 0, o1, p1, H, 'part'); B(x1, y0, 0, o1, y1, H, 'part');
        B(o0, y0, 0, x0, d0, H, 'part'); B(o0, d1, 0, x0, y1, H, 'part'); B(o0, d0, 2.2, x0, d1, H, 'part');
        // 12-03 用户「先把门都给我打开」：防火门画成开着的（往外、朝西开；≥ 1.5 m 双扇）。此前关着：B(o0 - 0.02, d0, 0, o0 + 0.04, d1, 2.2, 'steel')
        { const n = d1 - d0 >= 1.5 ? 2 : 1, w = (d1 - d0) / n; B(o0 - w, d0, 0, o0, d0 + 0.05, 2.2, 'steel'); if (n === 2) B(o0 - w, d1 - 0.05, 0, o0, d1, 2.2, 'steel'); }
      }
    }
  }
  rooms(L.ROOMS26, (q) => q, b26);
  for (const r of L.WALL26 ?? []) for (const [x0, y0, x1, y1] of wallSegments(r, inner(b26))) {   // 11-27 东墙边功能区砌墙（保养维修 / 供料区之间有横墙；AMR 充电区不隔）
    // 12-03 晚「注塑车间的办公室都是要加观察窗」：win = 墙线上的窗段 [x0, y, x1, y]，窗台 1.0、窗顶 2.2（玻璃 + 窗框竖挺），同洁净隔墙的观察窗
    const H = r.h ?? 3.0, hz = y0 === y1, [a0, a1] = hz ? [x0, x1] : [y0, y1];
    // 12-03 晚「改用原洞口」：win[4] / win[5] = 窗台 / 窗顶（缺省 1.0 / 2.2）
    const wins = (r.win ?? []).filter((w) => (hz ? w[1] === w[3] && Math.abs(w[1] - y0) < 0.02 : w[0] === w[2] && Math.abs(w[0] - x0) < 0.02))
      .map((w) => [...(hz ? [Math.max(a0, Math.min(w[0], w[2])), Math.min(a1, Math.max(w[0], w[2]))] : [Math.max(a0, Math.min(w[1], w[3])), Math.min(a1, Math.max(w[1], w[3]))]), w[4] ?? 1.0, w[5] ?? 2.2] as [number, number, number, number])
      .filter(([w0, w1]) => w1 > w0 + 0.1);
    const P = (s0: number, s1: number, z0: number, z1: number, m: keyof Mats) => (hz ? B(s0 - 0.06, y0 - 0.06, z0, s1 + 0.06, y1 + 0.06, z1, m) : B(x0 - 0.06, s0 - 0.06, z0, x1 + 0.06, s1 + 0.06, z1, m));
    if (!wins.length) { P(a0, a1, 0, H, 'part'); continue; }
    for (const [s0, s1] of subtract(a0, a1, wins.map(([w0, w1]) => [w0, w1] as [number, number]))) P(s0, s1, 0, H, 'part');
    for (const [w0, w1, zs, zh] of wins) {
      const Q = (s0: number, s1: number, z0: number, z1: number, m: keyof Mats) => (hz ? B(s0, y0 - 0.06, z0, s1, y1 + 0.06, z1, m) : B(x0 - 0.06, s0, z0, x1 + 0.06, s1, z1, m));
      Q(w0, w1, 0, zs, 'part'); Q(w0, w1, zh, H, 'part'); Q(w0, w1, zs, zh, 'glass');
      const n = Math.max(1, Math.round((w1 - w0) / 1.5));
      for (let i = 0; i <= n; i++) { const s = w0 + (w1 - w0) * i / n; Q(s - 0.03, s + 0.03, zs, zh, 'frame'); }   // 窗框竖挺（两头 + 中间等分）
    }
  }
  for (const d of L.XDOOR26 ?? []) {   // 12-03 外墙新开的门（厂区外壳模型没开洞）：墙里面一片深色门洞 + 往外开的门扇（≥ 1.5 m 双扇）
    const [x0, y0, x1, y1] = d.rect, alongY = y1 - y0 > x1 - x0, dw = alongY ? y1 - y0 : x1 - x0, dn = dw >= 1.5 ? 2 : 1, lw = dw / dn, lt = 0.05;
    B(x0, y0, 0, x1, y1, d.h, 'dark');
    if (!d.wall) continue;
    const ib = inner(b26), neg = d.wall === 'W' || d.wall === 'S';   // 往外：西 / 南墙朝坐标小的方向；外皮在内皮外约 0.25 m
    if (alongY) { const xf = neg ? ib[0] - 0.25 : ib[2] + 0.3, [q0, q1] = neg ? [xf - lw, xf] : [xf, xf + lw]; B(q0, y0, 0, q1, y0 + lt, d.h, 'door'); if (dn === 2) B(q0, y1 - lt, 0, q1, y1, d.h, 'door'); }
    else { const yf = neg ? ib[1] - 0.25 : ib[3] + 0.32, [q0, q1] = neg ? [yf - lw, yf] : [yf, yf + lw]; B(x0, q0, 0, x0 + lt, q1, d.h, 'door'); if (dn === 2) B(x1 - lt, q0, 0, x1, q1, d.h, 'door'); }
  }
  // 12-02 26栋1F 货淋门（货淋室）：两侧壁、顶板、两头门墙和门头；门里卷帘箱、两边导轨、卷起的 PVC 帘（门开着画）；两侧内壁喷嘴；
  // 顶上风机过滤箱；门头外面蓝带 + 绿色运行灯；外墙门洞比货淋室高的那一截封板
  for (const cs of L.CARGO26 ?? []) {
    const [x0, y0, x1, y1] = cs.rect, t = cs.t, H = cs.H, ax = cs.axis === 'x';
    if (cs.ports?.length) {   // 12-03 门不在一条直线上的货淋室（一面进、另一面出）：四面壁按门洞断开，顶板、风机过滤箱、门头蓝带和运行灯、卷起的帘子
      const on = (w: string) => cs.ports!.filter((p) => p[0] === w).map((p) => [p[1], p[2]] as [number, number]);
      if (cs.kind !== 'person') B(x0 + t, y0 + t, 0, x1 - t, y1 - t, 0.025, 'frame');
      B(x0, y0, H - 0.08, x1, y1, H, 'shower');
      for (const [a, b] of subtract(y0, y1, on('W'))) B(x0, a, 0, x0 + t, b, H, 'shower');
      for (const [a, b] of subtract(y0, y1, on('E'))) B(x1 - t, a, 0, x1, b, H, 'shower');
      for (const [a, b] of subtract(x0, x1, on('S'))) B(a, y0, 0, b, y0 + t, H, 'shower');
      for (const [a, b] of subtract(x0, x1, on('N'))) B(a, y1 - t, 0, b, y1, H, 'shower');
      for (const fx of [0.3, 0.7]) B(x0 + (x1 - x0) * fx - 0.3, y0 + 0.3, H, x0 + (x1 - x0) * fx + 0.3, y1 - 0.3, H + 0.12, 'frame');
      for (const [w, a, b, h] of cs.ports) {
        const vert = w === 'W' || w === 'E', f = w === 'W' ? x0 : w === 'E' ? x1 - t : w === 'S' ? y0 : y1 - t, o = w === 'W' || w === 'S' ? -1 : 1, fo = o < 0 ? f : f + t;   // fo = 朝外那一面
        const [o0, o1] = [Math.min(fo, fo + o * 0.012), Math.max(fo, fo + o * 0.012)], [l0, l1] = [Math.min(fo, fo + o * 0.03), Math.max(fo, fo + o * 0.03)];
        const lift = Math.min(1, (H - h) / 0.36);   // 状态灯与门楣收在机身内
        const pp = cs.kind === 'person';   // 12-07 晚 转角式人员风淋室：门画成关着的玻璃门（两樘互锁），不画卷起的帘子
        if (vert) { B(f, a, h, f + t, b, H - 0.08, 'shower'); B(o0, a, h + lift * 0.06, o1, b, h + lift * 0.26, 'band'); B(l0, (a + b) / 2 - 0.08, h + lift * 0.28, l1, (a + b) / 2 + 0.08, h + lift * 0.34, 'ledG'); if (pp) B(f + t * 0.35, a, 0.04, f + t * 0.65, b, h - 0.02, 'glass'); else B(f, a + 0.05, h - 0.12, f + t, b - 0.05, h, 'pvc'); }
        else { B(a, f, h, b, f + t, H - 0.08, 'shower'); B(a, o0, h + lift * 0.06, b, o1, h + lift * 0.26, 'band'); B((a + b) / 2 - 0.08, l0, h + lift * 0.28, (a + b) / 2 + 0.08, l1, h + lift * 0.34, 'ledG'); if (pp) B(a, f + t * 0.35, 0.04, b, f + t * 0.65, h - 0.02, 'glass'); else B(a + 0.05, f, h - 0.12, b - 0.05, f + t, h, 'pvc'); }
      }
      if (cs.kind === 'person') for (const fy of [0.3, 0.7]) {   // 12-07 晚 西壁内面两排喷嘴
        const y = y0 + (y1 - y0) * fy;
        B(x0 + t, y - 0.05, 0.25, x0 + t + 0.02, y + 0.05, 1.9, 'dark');
        for (let z = 0.4; z < 1.85; z += 0.3) S(x0 + t + 0.035, y, z, 0.03, 'steel');
      }
      continue;
    }
    const [S0, S1, A0, A1] = ax ? [x0, x1, y0, y1] : [y0, y1, x0, x1];   // S 沿货走的方向，A 横过去
    const zb = cs.z0 ?? 0;   // 12-04 下午 输送线货淋门架在输送线上（底 2.2 m）：下面所有高度都往上抬 zb
    const Q = (s0: number, a0: number, z0: number, s1: number, a1: number, z1: number, m: keyof Mats) => {
      const [sa, sb, aa, ab] = [Math.min(s0, s1), Math.max(s0, s1), Math.min(a0, a1), Math.max(a0, a1)];
      if (ax) B(sa, aa, z0 + zb, sb, ab, z1 + zb, m); else B(aa, sa, z0 + zb, ab, sb, z1 + zb, m);
    };
    if (zb > 0) {   // 架高的：底板实心（不锈钢），四角吊杆吊到楼板底（5.1 m），地上不立柱
      Q(S0, A0, 0, S1, A1, 0.03, 'shower');
      for (const s of [S0 + 0.1, S1 - 0.13]) for (const a of [A0 + 0.1, A1 - 0.13]) Q(s, a, H + 0.12, s + 0.03, a + 0.03, 5.1 - zb, 'steel');
    }
    const len = S1 - S0 - 2 * t, hmax = Math.max(...cs.open.map((o) => o[2]));
    Q(S0 + t, A0 + t, 0, S1 - t, A1 - t, 0.025, 'frame');                                 // 底板（格栅）
    Q(S0, A0, 0, S1, A0 + t, H, 'shower'); Q(S0, A1 - t, 0, S1, A1, H, 'shower');          // 两侧壁
    Q(S0, A0, H - 0.08, S1, A1, H, 'shower');                                              // 顶板
    for (const f of len > 2 ? [0.3, 0.7] : [0.5]) { const s = S0 + t + f * len; Q(s - 0.3, A0 + 0.15, H, s + 0.3, A1 - 0.15, H + 0.12, 'frame'); }   // 风机过滤箱
    for (const [e0, e1, inw] of [[S0, S0 + t, 1], [S1 - t, S1, -1]] as Array<[number, number, number]>) {
      for (const [a, b] of subtract(A0 + t, A1 - t, cs.open.map(([p, q]) => [p, q] as [number, number]))) Q(e0, a, 0, e1, b, H, 'shower');   // 门洞两边
      const out = inw > 0 ? e0 : e1, inn = inw > 0 ? e1 : e0;
      for (const [a, b, h] of cs.open) {
        Q(e0, a, h, e1, b, H - 0.08, 'shower');                                              // 门头
        Q(out, a, h + 0.06, out - inw * 0.012, b, h + 0.26, 'band');                         // 门头外面蓝带
        Q(out, (a + b) / 2 - 0.08, h + 0.28, out - inw * 0.03, (a + b) / 2 + 0.08, h + 0.34, 'ledG');   // 运行灯
        if (cs.kind === 'person') {   // 人员风淋室：门框（门扇开着、贴在门洞里侧，画一片半透明玻璃门扇）
          Q(out, a - 0.05, 0, out - inw * 0.02, a, h, 'dark'); Q(out, b, 0, out - inw * 0.02, b + 0.05, h, 'dark'); Q(out, a - 0.05, h, out - inw * 0.02, b + 0.05, h + 0.05, 'dark');
          Q(inn, b - 0.04, 0.05, inn + inw * 0.75, b, h - 0.05, 'glass');
          continue;
        }
        Q(inn, a - 0.04, h + 0.01, inn + inw * 0.26, b + 0.04, Math.min(H - 0.09, h + 0.3), 'dark');   // 卷帘箱
        Q(inn + inw * 0.08, a + 0.05, h - 0.12, inn + inw * 0.12, b - 0.05, h, 'pvc');       // 卷起的帘子下沿
        Q(inn, a, 0, inn + inw * 0.1, a + 0.05, h, 'dark'); Q(inn, b - 0.05, 0, inn + inw * 0.1, b, h, 'dark');   // 导轨
      }
    }
    for (const [face, dir] of [[A0 + t, 1], [A1 - t, -1]] as Array<[number, number]>) for (const f of len > 2 ? [0.2, 0.5, 0.8] : [0.3, 0.7]) {   // 两侧内壁喷嘴
      const s = S0 + t + f * len;
      Q(s - 0.05, face, 0.25, s + 0.05, face + dir * 0.02, hmax - 0.05, 'dark');
      for (let z = 0.4; z < hmax - 0.1; z += 0.3) { const a = face + dir * 0.035; if (ax) S(s, a, z + zb, 0.03, 'steel'); else S(a, s, z + zb, 0.03, 'steel'); }
    }
    if (cs.seal) { const [p, a, b, z0, z1] = cs.seal; if (z1 > z0 + 0.01) Q(p - 0.03, a, z0, p + 0.03, b, z1, 'part'); }   // 外墙门洞上部封板
  }
  for (const s of L.SEAL26 ?? []) { const [x0, y0, x1, y1] = s.rect; B(x0, y0, 0, x1, y1, s.h + 0.02, 'wall'); }   // 12-02 封墙的门洞（西侧装卸口）
  if (L.LIFTFAST26) {   // 12-02 晚 货梯门快速卷帘门（和轿厢门互锁，平时关着）：关着的 PVC 帘 + 门头卷帘箱 + 两边导轨 + 绿 / 红灯
    const [x0, y0, x1, y1] = L.LIFTFAST26.rect, h = L.LIFTFAST26.h;
    B(x0 + 0.08, y0 + 0.01, 0.02, x1 - 0.08, y1 - 0.01, h, 'pvc');
    B(x0, y0 - 0.12, h, x1, y1, h + 0.32, 'dark');
    B(x0, y0 - 0.04, 0, x0 + 0.08, y1, h, 'dark'); B(x1 - 0.08, y0 - 0.04, 0, x1, y1, h, 'dark');
    B(x1 + 0.05, y0 - 0.06, 1.3, x1 + 0.3, y0, 1.7, 'white'); B(x1 + 0.1, y0 - 0.07, 1.55, x1 + 0.17, y0 - 0.06, 1.62, 'ledG');   // 门旁控制盒（互锁指示）
    const J = L.LIFTFAST26.jambs, R = L.LIFTFAST26.reveal;
    if (J && R) {   // 同晚 改风淋门：门洞两侧墙垛面上各一列喷嘴（深色条 + 喷嘴），门头一排，都对着轿厢；门头外面蓝带
      const [r0, r1] = R, ym = (r0 + r1) / 2;
      for (const [xf, dir] of [[J[0], 1], [J[1], -1]] as Array<[number, number]>) {
        B(Math.min(xf, xf + dir * 0.02), r0 + 0.03, 0.25, Math.max(xf, xf + dir * 0.02), r1 - 0.03, h - 0.05, 'dark');
        for (let z = 0.4; z < h - 0.1; z += 0.3) S(xf + dir * 0.035, ym, z, 0.03, 'steel');
      }
      B(J[0] + 0.05, r0 + 0.03, h - 0.06, J[1] - 0.05, r1 - 0.03, h - 0.02, 'dark');
      for (let x = J[0] + 0.2; x < J[1] - 0.1; x += 0.3) S(x, ym, h - 0.08, 0.03, 'steel');
      B(x0, y0 - 0.135, h + 0.04, x1, y0 - 0.12, h + 0.24, 'band');
    }
  }
  for (const p of L.PART26 ?? []) {   // 12-02 洁净隔墙：彩钢板到吊顶，观察窗段窗台 1.0、窗顶 2.2（玻璃 + 窗框）
    const [x0, y0, x1, y1] = p.rect, alongY = y1 - y0 > x1 - x0, [a0, a1] = alongY ? [y0, y1] : [x0, x1];
    const P = (s0: number, s1: number, z0: number, z1: number, m: keyof Mats) => (alongY ? B(x0, s0, z0, x1, s1, z1, m) : B(s0, y0, z0, s1, y1, z1, m));
    for (const [f0, f1, fh] of p.fast ?? []) {   // 快速卷帘门（AMR 联动，开着画）：门洞上面的墙到吊顶、卷帘箱、两边导轨
      P(f0, f1, fh, L.CEIL26?.none ? (L.CEIL26.top ?? 5.32) : 4.25, 'part');   /* 12-16 不吊顶：门洞上面的墙封到楼板底 */ P(f0 - 0.05, f1 + 0.05, fh, fh + 0.3, 'dark'); P(f0, f0 + 0.06, 0, fh, 'dark'); P(f1 - 0.06, f1, 0, fh, 'dark');
      P(f0 + 0.06, f1 - 0.06, fh - 0.1, fh, 'pvc');
    }
    if (p.h <= 0) continue;
    // 12-17 win 第 3、4 位 = 窗台 / 窗顶（东隔墙 A 门南边那 3 樘窗台 0.8），缺省 1.0 / 2.2
    const wins = p.win.map(([w0, w1, zs = 1.0, zh = 2.2]) => [Math.max(a0, w0), Math.min(a1, w1), zs, zh] as [number, number, number, number]).filter(([w0, w1]) => w1 > w0 + 0.1);
    for (const [s0, s1] of subtract(a0, a1, wins.map(([w0, w1]) => [w0, w1] as [number, number]))) P(s0, s1, p.z0 ?? 0, p.h, 'part');   // 12-03 z0：门、风淋室、货淋室上面那截
    for (const [w0, w1, zs, zh] of wins) {
      P(w0, w1, 0, zs, 'part'); P(w0, w1, zh, p.h, 'part'); P(w0, w1, zs, zh, 'glass');
      for (let s = w0; s <= w1 + 1e-6; s += Math.max(1.2, (w1 - w0) / Math.round((w1 - w0) / 1.5))) P(s - 0.03, s + 0.03, zs, zh, 'frame');   // 窗框竖挺
    }
  }
  for (const e of L.EXIT26 ?? []) {   // 12-02 平时关闭的疏散门：两扇门（关着）、推杠、门上封板到原门洞高、门头绿色安全出口灯
    const [x0, y0, x1, y1] = e.rect, ax = e.face === 'x', mid = ax ? (y0 + y1) / 2 : (x0 + x1) / 2;
    const pp = (e.push ?? -1) > 0;   // 12-02 夜 推杠在哪一面：默认 x0 / y0 那面，push = 1 在 x1 / y1 那面（门往另一边开）
    // 12-03 用户「先把门都给我打开」：门扇画成开着的——绕两边门轴转 90°，朝推杠对面（疏散方向）开；≥ 1.2 m 双扇，窄的单扇；推杠不画。
    // 此前关着：两扇并在门洞里 + 推杠（mid 留着不用）
    void mid;
    const dw = ax ? y1 - y0 : x1 - x0, dn = dw >= 1.2 ? 2 : 1, lw = dw / dn, lt = 0.05, dir = pp ? -1 : 1;
    if (ax) {
      const xm = (x0 + x1) / 2, [q0, q1] = dir > 0 ? [xm, xm + lw] : [xm - lw, xm];
      B(q0, y0, 0, q1, y0 + lt, e.h, 'door'); if (dn === 2) B(q0, y1 - lt, 0, q1, y1, e.h, 'door');
      if (e.hOpen > e.h + 0.01) B(x0, y0, e.h, x1, y1, e.hOpen, 'wall');
    } else {
      const ym = (y0 + y1) / 2, [q0, q1] = dir > 0 ? [ym, ym + lw] : [ym - lw, ym];
      B(x0, q0, 0, x0 + lt, q1, e.h, 'door'); if (dn === 2) B(x1 - lt, q0, 0, x1, q1, e.h, 'door');
      if (e.hOpen > e.h + 0.01) B(x0, y0, e.h, x1, y1, e.hOpen, 'wall');
    }
    const [sx, sy] = e.sign; B(sx - (ax ? 0.03 : 0.18), sy - (ax ? 0.18 : 0.03), e.h + 0.1, sx + (ax ? 0.03 : 0.18), sy + (ax ? 0.18 : 0.03), e.h + 0.28, 'ledG');
  }
  // 26栋 区域：参观通道、走廊、模具周转区、出口净空（红框）、增量预留机位（虚框）
  const outline = (s: number[], k: keyof Mats, t = 0.05) => {
    B(s[0], s[1], 0, s[2], s[1] + t, 0.012, k); B(s[0], s[3] - t, 0, s[2], s[3], 0.012, k);
    B(s[0], s[1], 0, s[0] + t, s[3], 0.012, k); B(s[2] - t, s[1], 0, s[2], s[3], 0.012, k);
  };
  for (const z of L.ZONES26) {
    const [x0, y0, x1, y1] = z.rect;
    if (z.kind === 'visit' || z.kind === 'corridor') B(x0, y0, 0, x1, y1, 0.008, 'zoneG');
    else if (z.kind === 'mold') B(x0, y0, 0, x1, y1, 0.008, 'zoneW');
    else if (z.kind === 'exit') { B(x0, y0, 0, x1, y1, 0.008, 'zoneG'); outline(z.rect, 'red', 0.08); }
    else if (z.kind === 'nc') { B(x0, y0, 0, x1, y1, 0.008, 'zoneR'); outline(z.rect, 'red', 0.06); }   // 11-16 不合格品区：红线划区
    else if (z.kind === 'raw') { B(x0, y0, 0, x1, y1, 0.008, 'zoneW'); outline(z.rect, 'lane', 0.06); }   // 11-17 原料 / 中央供料区（建议）：黄线划区
    // 11-21 深夜 预留机位（两排加密后多出来的，按 120T 留）：浅色地面 + 黄线框
    if (z.kind === 'reserve') for (const s of z.slots) { B(s[0], s[1], 0, s[2], s[3], 0.007, 'zoneW'); outline(s, 'lane', 0.06); }
    else for (const s of z.slots) outline(s, 'frame');
  }

  // AGV 连廊（带顶棚）和 AMR 环线标线
  for (const [x0, y0, x1, y1] of L.LINK_RECTS) {
    B(x0, y0, -0.03, x1, y1, 0.02, 'conc');
    B(x0 - 0.2, y0, 3.75, x1 + 0.2, y1, 3.88, 'roof');
    for (const [px, py] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]) B(px - 0.09, py - 0.09, 0, px + 0.09, py + 0.09, 3.75, 'frame');
  }
  L.AMR_LOOP.forEach(([xa, ya], i) => {
    const [xb, yb] = L.AMR_LOOP[(i + 1) % L.AMR_LOOP.length];
    // 斜着走的一段（掉头、进 26栋 后拐弯）画成先竖后横的折线；原来按外接矩形画，11-11 掉头那段变长后成了一大块黄色
    if (Math.abs(xa - xb) > 0.05 && Math.abs(ya - yb) > 0.05) {
      B(xa - 0.04, Math.min(ya, yb) - 0.04, 0, xa + 0.04, Math.max(ya, yb) + 0.04, 0.03, 'lane');
      B(Math.min(xa, xb) - 0.04, yb - 0.04, 0, Math.max(xa, xb) + 0.04, yb + 0.04, 0.03, 'lane');
      return;
    }
    B(Math.min(xa, xb) - 0.04, Math.min(ya, yb) - 0.04, 0, Math.max(xa, xb) + 0.04, Math.max(ya, yb) + 0.04, 0.03, 'lane');
  });
  for (const q of L.AMR_QUEUE) {   // AMR 充电桩
    if (q.cx == null) {
      B(q.x - 0.2, q.py - 0.07, 0, q.x + 0.2, q.py + 0.07, 0.45, 'dark');
      if (q.ay != null) {   // 12-04 下午 26栋 西北角充电位（车头朝南、从北横通道进）：车位黄线框（东、西、南三边，北边朝通道敞开）+ 从北横通道到车位的短线
        // 12-04 晚 车头朝北的也画：sg = 通道在车位哪边（+1 北、−1 南），框封充电桩那头、朝通道敞开；车位中心距 0.995，框宽收到 0.94
        const sg = Math.sign(q.ay - q.y) || 1, bx0 = q.x - 0.47, bx1 = q.x + 0.47, yC = q.py + sg * 0.1, yO = q.y + sg * 0.9, y0 = Math.min(yC, yO), y1 = Math.max(yC, yO);
        for (const [a, b2, c, d] of [[bx0, y0, bx0 + 0.04, y1], [bx1 - 0.04, y0, bx1, y1], [bx0, Math.min(yC, yC + sg * 0.04), bx1, Math.max(yC, yC + sg * 0.04)]]) B(a, b2, 0, c, d, 0.012, 'lane');
        B(q.x - 0.04, Math.min(yO, q.ay), 0, q.x + 0.04, Math.max(yO, q.ay), 0.03, 'lane');
      }
      continue;
    }
    // 11-21 26栋 东南角充电位（车头朝东）：充电桩在车头前；车位黄线框、从东侧通道中线进车位的短线
    B(q.cx - 0.07, q.y - 0.2, 0, q.cx + 0.07, q.y + 0.2, 0.45, 'dark');
    const bx0 = q.x - 0.9, bx1 = q.cx - 0.1, by0 = q.y - 0.52, by1 = q.y + 0.52;
    for (const [a, b2, c, d] of [[bx0, by0, bx1, by0 + 0.04], [bx0, by1 - 0.04, bx1, by1], [bx1 - 0.04, by0, bx1, by1]]) B(a, b2, 0, c, d, 0.012, 'lane');
    if (q.ax != null) B(q.ax, q.y - 0.04, 0, bx0, q.y + 0.04, 0.03, 'lane');
  }
  // 11-21 连廊双层输送线：两边梁、上下两层辊道、立柱（约 1.5 m 一对）；北头伸进入库线（顶升移载那一段）。26栋 端头前是 AMR 对接台（黄框）和从北横通道拐进去的那段线
  const LC = L.LINK_CONV;
  if (LC) {
    const x0 = LC.x - LC.w / 2, x1 = LC.x + LC.w / 2, ya = LC.y26, yb = LC.y28 + 0.45, HI = LC.hi;
    const run = (s0: number, s1: number, hu: number, hd: number, step: number, pw: number) => {   // 一段双层辊道：两边梁、两层台面、立柱（step 米一对，pw 粗）
      for (const h of [hu, hd]) {
        B(x0, s0, h - 0.12, x0 + 0.05, s1, h - 0.02, 'frame'); B(x1 - 0.05, s0, h - 0.12, x1, s1, h - 0.02, 'frame');
        B(x0 + 0.05, s0, h - 0.06, x1 - 0.05, s1, h, 'belt');
      }
      for (let y = s0; y < s1 - 0.3; y += step) for (const x of [x0, x1 - pw]) B(x, y, 0, x + pw, y + pw, hu - 0.02, 'frame');
    };
    if (HI) {   // 12-03「这里做抬高式的运输，2m高，不要遮挡过道」：y0…y1 这一段架高（立柱 3 m 一对，底下净高 2.0 m），两头各一台提升机，y1 以北（28栋 里）照旧低位
      const s0 = HI.y0 + HI.lift, s1 = HI.y1 - HI.lift, top = HI.up + 0.55;
      run(s0, s1, HI.up, HI.dn, 3.0, 0.08);
      run(HI.y1, yb, LC.hUp, LC.hDn, 1.5, 0.05);
      for (const [a, b2] of [[HI.y0, s0], [s1, HI.y1]]) {   // 提升机：四根立柱、顶框、两侧护板，里面高低两个台面
        for (const x of [x0 - 0.05, x1 - 0.03]) for (const y of [a, b2 - 0.08]) B(x, y, 0, x + 0.08, y + 0.08, top, 'frame');
        B(x0 - 0.05, a, top - 0.08, x1 + 0.05, b2, top, 'frame');
        B(x0 - 0.04, a + 0.08, 0.15, x0 - 0.02, b2 - 0.08, top - 0.08, 'dark'); B(x1 + 0.02, a + 0.08, 0.15, x1 + 0.04, b2 - 0.08, top - 0.08, 'dark');
        for (const h of [LC.hUp, LC.hDn, HI.up, HI.dn]) B(x0 + 0.05, a + 0.05, h - 0.06, x1 - 0.05, b2 - 0.05, h, 'belt');
      }
    } else run(ya, yb, LC.hUp, LC.hDn, 1.5, 0.05);
    B(x0, ya - 0.04, 0, x1, ya, LC.hUp, 'frame');   // 26栋 端头挡板
    const d = LC.dock;
    for (const [a, b2, c, e] of [[d.x - 0.5, d.y - 0.88, d.x + 0.5, d.y - 0.84], [d.x - 0.5, d.y + 0.84, d.x + 0.5, d.y + 0.88], [d.x - 0.5, d.y - 0.88, d.x - 0.46, d.y + 0.88], [d.x + 0.46, d.y - 0.88, d.x + 0.5, d.y + 0.88]]) B(a, b2, 0, c, e, 0.012, 'lane');
    B(LC.j[0] - 0.04, LC.j[1], 0, LC.j[0] + 0.04, d.y - 0.88, 0.03, 'lane');
  }
  if (L.AMR_LANE) {                       // 充电位模式（11-12）：AMR 间里的车道线、每个车位到车道的短线
    const A = L.AMR_LANE;
    B(A.x0 - 0.04, A.y - 0.04, 0, A.x1 + 0.04, A.y + 0.04, 0.03, 'lane');
    for (const q of L.AMR_QUEUE) B(q.x - 0.04, Math.min(q.y, A.y), 0, q.x + 0.04, Math.max(q.y, A.y), 0.03, 'lane');
  }
  for (const [sx, sy] of L.AMR_BAYS_SPARE ?? []) {   // 预留车位：只画一圈细框
    for (const [a, b2, c, d] of [[-0.55, -0.9, 0.55, -0.86], [-0.55, 0.86, 0.55, 0.9], [-0.55, -0.9, -0.51, 0.9], [0.51, -0.9, 0.55, 0.9]]) B(sx + a, sy + b2, 0, sx + c, sy + d, 0.012, 'frame');
  }

  // 28栋：库区地面、主通道线、货架
  const yN = L.SEGY[L.SEGY.length - 1][1];
  const RG = rackGeo(L);
  // 库区地面：每排货架从它的南头起；每条巷道从两边货架最南的可用箱位起（再往南是人行通道或南主通道，不画库区地面）
  const firstLy = (k: number, side: string) => { for (let c = RG[k].from; c <= L.COLS_PER_SEG; c++) if (!slotSkipped(L, k + 1, c, side)) return L.SEGY[0][0] + 0.25 + L.SLOT_PITCH * (c - 1); return yN; };
  // 无人版（11-10）货架分南北两段，中间隔着北主通道：每排只画它有的那几段（RACK_SEGS）
  const segsOf = (k: number) => L.RACK_SEGS?.[k] ?? L.SEGY.map((_, j) => j);
  const acrFloor: number[][] = [];
  RG.forEach((g, k) => { for (const j of segsOf(k)) { const p = rackPart(L, k, j); for (const [bx0, bx1, by1] of p.boxes) acrFloor.push([bx0, (j === 0 ? g.y0 : L.SEGY[j][0]) - 0.1, bx1, by1 + 0.1]); } });
  // 北段（第二段）巷道只画到两边货架最北一个可用箱位（11-10 16:50：R5 西面只用南头 22 列，再往北是备料区）
  const lastLy = (k: number, side: string, j: number) => { if (!segsOf(k).includes(j) || !rackHasSide(L, k + 1, side)) return -Infinity; for (let c = (j + 1) * L.COLS_PER_SEG; c > j * L.COLS_PER_SEG; c--) if (!slotSkipped(L, k + 1, c, side)) return L.SEGY[j][0] + 0.25 + L.SLOT_PITCH * ((c - 1) % L.COLS_PER_SEG); return -Infinity; };
  const hasR = (k: number) => k < RG.length;   // 11-18：最东一条巷道东边没有货架（到东墙壁柱 EAST_AISLE_X1）
  L.AX.forEach((_, a) => { for (const j of new Set([...segsOf(a), ...(hasR(a + 1) ? segsOf(a + 1) : [])])) {
    const yTop = j === 0 ? L.SEGY[j][1] + 0.1 : Math.min(L.SEGY[j][1] + 0.1, Math.max(lastLy(a, 'E', j), hasR(a + 1) ? lastLy(a + 1, 'W', j) : -Infinity) + 0.75);
    if (yTop > -1e9) acrFloor.push([RG[a].x1, j === 0 ? Math.min(firstLy(a, 'E'), hasR(a + 1) ? firstLy(a + 1, 'W') : Infinity) - 0.75 : L.SEGY[j][0] - 0.1, hasR(a + 1) ? RG[a + 1].x0 : (L.EAST_AISLE_X1 ?? 26.6), yTop]);
  } });
  if (L.SEGY.length > 1) acrFloor.push([RG[0].x0, L.SEGY[0][1] + 0.1, Math.max(L.EAST_AISLE_X1 ?? 26.8, RG[RG.length - 1].x1), L.SEGY[1][0] - 0.1]); // 两段之间的北主通道（11-19 R7 贴东墙后 EAST_AISLE_X1 = R7 西面，画到 R7 背面）
  for (const [x0, y0, x1, y1] of acrFloor) B(...W28(x0, y0), 0, ...W28(x1, y1), 0.006, 'zone');
  // 货架按物料类别分区（11-10「想看哪些区域是包材、哪些区域是成品、哪些区域是电子仓」）：每一类的巷道和货架底下铺一种颜色（颜色在 layout.ts CAT_ZONES）
  for (const z of L.CAT_ZONES ?? []) {
    const k = `cat_${z.key}`, bag = mats as unknown as Record<string, THREE.MeshStandardMaterial>;
    if (!bag[k]) bag[k] = M(parseInt(z.color.slice(1), 16), { roughness: 0.95 });
    for (const [x0, y0, x1, y1] of z.rects) B(...W28(x0, y0), 0, ...W28(x1, y1), 0.009, k as keyof Mats);
  }
  const LH = L.LANE_HALF ?? 1;
  for (const ly of [L.NY - LH, L.NY + LH]) B(...W28(L.AX[0] - 0.8, ly - 0.05), 0, ...W28(L.LANE_X1 ?? 26.6, ly + 0.05), 0.01, 'lane');
  if (L.SY != null) for (const ly of [L.SY - LH, L.SY + LH]) B(...W28(L.SY_X0 ?? L.AX[0] - 0.8, ly - 0.05), 0, ...W28(L.LANE_X1 ?? 26.6, ly + 0.05), 0.01, 'lane');   // 南主通道（11-10 起可能没有，或只有东半段）
  for (const g of RG) {
    const { cx, k } = g;
    // 柱子穿过的那一列不放箱：中间背梁在柱子处断开
    // （11-10 起按面：柱子只占一面时只断那一面的背梁；南头为人行通道空出来的列不是柱子，不断）
    const cutsOf = (side: string): Array<[number, number]> => L.SLOT_SKIP.filter(([r, col, sd]) => r === k + 1 && (!sd || sd === side) && L.YB.some((y) => Math.abs(L.SEGY[Math.floor((col - 1) / L.COLS_PER_SEG)][0] + 0.25 + L.SLOT_PITCH * ((col - 1) % L.COLS_PER_SEG) - y) < 0.45)).map(([, col]) => {
      const j = Math.floor((col - 1) / L.COLS_PER_SEG), ly = L.SEGY[j][0] + 0.25 + L.SLOT_PITCH * ((col - 1) % L.COLS_PER_SEG);
      return [ly - 0.3, ly + 0.3];
    });
    const cuts = { W: cutsOf('W'), E: cutsOf('E') };
    L.SEGY.forEach(([ys0], j) => {
      if (!segsOf(k).includes(j)) return;
      const part = rackPart(L, k, j), y1 = part.y1;   // 11-11：个别排的某一段只有一面、长度短（RACK_SEG_GEO）；11-16：一面短（yW / yE）
      // 每根立柱线、每根横梁线到哪里为止：外侧立柱 / 横梁到这一面的北头，中间那根到整段北头
      const ups: Array<[number, number]> = [...(part.hasW ? [[cx - 0.63, part.yW]] : []), [cx, y1], ...(part.hasE ? [[cx + 0.63, part.yE]] : [])] as Array<[number, number]>;
      const beams: Array<[number, number]> = [...(part.hasW ? [[cx - 0.62, part.yW], [cx - 0.03, part.yW]] : []), ...(part.hasE ? [[cx + 0.03, part.yE], [cx + 0.62, part.yE]] : [])] as Array<[number, number]>;
      const y0 = j === 0 ? g.y0 : ys0;
      for (const [xx, ye] of ups) {
        const ys: number[] = []; for (let y = y0; y <= ye + 1e-6; y += 2.0) ys.push(y); if (ye - ys[ys.length - 1] > 0.05) ys.push(ye);
        for (const yy of ys) B(...W28(xx - 0.035, yy - 0.035), 0, ...W28(xx + 0.035, yy + 0.035), RACK_TOP(L), 'rackU');   // 11-30 立柱高跟层数走（最高一层箱底 + 0.4）
      }
      for (const z of L.LEV) for (const [xf, ye] of beams) {
        for (const [a, c] of Math.abs(xf - cx) < 0.1 ? subtract(y0, ye, xf < cx ? cuts.W : cuts.E) : [[y0, ye]]) B(...W28(xf - 0.025, a), z - 0.05, ...W28(xf + 0.025, c), z, 'rackB');
      }
    });
  }
  // 入库输送线、空箱回流架
  const IY = L.INBOUND.ly, conv = (x0: number, x1: number) => {
    B(...W28(x0, IY - 0.45), 0, ...W28(x1, IY + 0.45), 0.7, 'frame'); B(...W28(x0, IY - 0.4), 0.7, ...W28(x1, IY + 0.4), 0.76, 'belt');
  };
  conv(L.INBOUND.x0, L.INBOUND.x1); conv(L.STAND.x - 0.9, L.STAND.x + 0.9);
  // 11-11 电房恢复：空箱从东头的空箱口沿输送线下层回到西头（STAND.amrX），AMR 在那里取。中间那一小段接上，西头南侧画一个下层出箱口
  const amrX = (L.STAND as { amrX?: number }).amrX;
  if (amrX != null && Math.abs(amrX - L.STAND.x) > 0.01) {
    conv(Math.min(L.INBOUND.x1, L.STAND.x - 0.9), Math.max(L.INBOUND.x1, L.STAND.x - 0.9));
    if (!L.LINK_CONV) { B(...W28(amrX - 0.35, IY - 0.75), 0, ...W28(amrX + 0.35, IY - 0.45), 0.3, 'frame'); B(...W28(amrX - 0.3, IY - 0.75), 0.3, ...W28(amrX + 0.3, IY - 0.45), 0.36, 'belt'); }   // 11-21 连廊输送线：下层出箱口改成接连廊下层，不画
  }
  for (const x of [L.INBOUND.pick.A, L.INBOUND.pick.B, L.STAND.x]) B(...W28(x - 0.35, L.INBOUND.dockLy - 0.04), 0, ...W28(x + 0.35, L.INBOUND.dockLy + 0.04), 0.01, 'lane');
  // 工作站：机器人停靠一侧是货架两个箱位，另一侧是操作台和操作员；按 u（机器人 → 操作员）、v（货架宽度方向）摆
  const frames: Array<[number, number]> = [];
  for (const ws of L.WORKSTATIONS) {
    const R = wsRect(ws, L.WH);
    const th = (ws as { tableHalf?: number }).tableHalf ?? 0.9;   // 11-11：站距 2 m、半宽 1.0 时相邻操作台连成一排
    B(...R(1.5, 2.4, -th, th), 0, ...R(1.5, 2.4, -th, th, true), 0.9, 'table');
    B(...R(0.9, 1.5, -0.7, 0.7), 0, ...R(0.9, 1.5, -0.7, 0.7, true), 1.2, 'frame'); // 11-10 货架前沿 0.7 → 0.9（A42 车头 0.875）
    B(...R(0.95, 1.45, -0.7, 0.7), 1.2, ...R(0.95, 1.45, -0.7, 0.7, true), 1.25, 'belt');
    B(...R(2.29, 2.35, -0.3, 0.3), 0.9, ...R(2.29, 2.35, -0.3, 0.3, true), 1.32, 'dark');
    for (const sv of [-0.75, 0.75]) B(...R(0.91, 0.97, sv - 0.03, sv + 0.03), 0, ...R(0.91, 0.97, sv - 0.03, sv + 0.03, true), 1.9, 'red');
    const [ox, oy] = [ws.op[0] + L.WH.ox, ws.op[1] + L.WH.oy];
    C(ox, oy, 0, 0.82, 0.13, 'dark'); C(ox, oy, 0.82, 1.42, 0.2, 'vest'); S(ox, oy, 1.58, 0.12, 'skin');
    frames.push([ws.x - 0.75, ws.x + 0.75]);
  }
  // 机器人作业区围栏（工作站处留口）
  const fence = (x0: number, y0: number, x1: number, y1: number) => { B(x0, y0, 0, x1, y1, 1.8, 'fence'); B(x0 - 0.02, y0 - 0.02, 1.76, x1 + 0.02, y1 + 0.02, 1.82, 'frame'); };
  for (const line of L.FENCE28) for (let i = 0; i + 1 < line.length; i++) {
    const [ax, ay] = line[i], [bx, by] = line[i + 1];
    if (Math.abs(ay - by) < 1e-6) {
      const onWs = L.WORKSTATIONS.some((w) => Math.abs(w.dockLy + w.dir * 0.7 - ay) < 0.1);
      for (const [s0, s1] of subtract(Math.min(ax, bx), Math.max(ax, bx), onWs ? frames : [])) fence(...W28(s0, ay - 0.03), ...W28(s1, ay + 0.03));
    } else fence(...W28(ax - 0.03, Math.min(ay, by)), ...W28(ax + 0.03, Math.max(ay, by)));
  }
  // 垂直输送机（11-04）：钢框井道到 2F 楼面，东西北三面围板、南面敞开；1F 进箱口一段辊道台
  for (const v of L.VLIFTS ?? []) {
    const [x0, y0, x1, y1] = v.rect, H = 4.8;
    for (const [px, py] of [[x0, y0], [x1 - 0.1, y0], [x0, y1 - 0.1], [x1 - 0.1, y1 - 0.1]]) B(px, py, 0, px + 0.1, py + 0.1, H, 'steel');
    B(x0 + 0.1, y1 - 0.06, 0, x1 - 0.1, y1, H, 'dark');
    B(x0, y0 + 0.1, 0, x0 + 0.04, y1 - 0.1, H, 'glass'); B(x1 - 0.04, y0 + 0.1, 0, x1, y1 - 0.1, H, 'glass');
    const t = v.inSide === 'E' ? [x1, y0 + 0.25, x1 + 0.7, y1 - 0.25] : [x0 - 0.7, y0 + 0.25, x0, y1 - 0.25];
    B(t[0], t[1], 0, t[2], t[3], 0.62, 'frame'); B(t[0], t[1] + 0.05, 0.62, t[2], t[3] - 0.05, 0.67, 'belt');
  }
  for (const c of L.CHARGERS) {
    // 充电桩在机器人车头前方 0.9–1.2 m（11-10 A42 车头 0.875）；11-19c 充电位可以车头朝东西（ACR 充电区车头朝西），按 face 的主方向画
    const ex = Math.abs(Math.cos(c.face)) > Math.abs(Math.sin(c.face));
    const s = (ex ? Math.cos(c.face) : Math.sin(c.face)) >= 0 ? 1 : -1, c0 = ex ? c.x : c.dockLy;
    const box = (a: number, b: number, w: number): [number, number, number, number] =>
      ex ? [Math.min(c0 + s * a, c0 + s * b), c.dockLy - w, Math.max(c0 + s * a, c0 + s * b), c.dockLy + w]
        : [c.x - w, Math.min(c0 + s * a, c0 + s * b), c.x + w, Math.max(c0 + s * a, c0 + s * b)];
    const a = box(0.9, 1.2, 0.25), p = box(0.88, 0.9, 0.1);
    B(...W28(a[0], a[1]), 0, ...W28(a[2], a[3]), 0.65, 'dark');
    B(...W28(p[0], p[1]), 0.35, ...W28(p[2], p[3]), 0.5, 'lane');
  }
  // 收货区放两托来料
  for (const [lx, ly] of [[2.6, 42.2], [4.3, 42.2]]) { const [x, y] = W28(lx, ly); B(x - 0.6, y - 0.5, 0, x + 0.6, y + 0.5, 0.15, 'pallet'); B(x - 0.55, y - 0.45, 0.15, x + 0.55, y + 0.45, 0.9, 'carton'); }
  // ACR 分区（11-06）：北头 A 区、南头 C 区地面着色
  if (L.ACR_RULE && !L.CAT_ZONES?.length) {     // 有类别分区时不再铺 A / C 区的颜色（两种颜色叠在一起看不清）
    const colLy = (c: number) => L.SEGY[0][0] + 0.25 + L.SLOT_PITCH * (c - 1);
    const x0 = RG[0].x0, x1 = RG[RG.length - 1].x1;
    B(...W28(x0, colLy(L.ACR_RULE.aCol) - 0.25), 0, ...W28(x1, L.SEGY[0][1] + 0.1), 0.008, 'zoneG');
    // C 区（南头）：只在有货架、有巷道的地方着色
    const yC = colLy(L.ACR_RULE.cCol) + 0.25;
    for (const [a, b, c] of acrFloor) if (b < yC) B(...W28(a, b), 0, ...W28(c, yC), 0.008, 'zoneR');
  }
  // 28栋货架（11-06）：药房式拣选架、平面架、重型层板、托盘货架；一个单元 = 一面的一格
  for (const s of L.SHELVES28 ?? []) {
    const [a, b, c, d] = s.rect, [x0, y0] = W28(a, b), [x1, y1] = W28(c, d);
    const alongY = s.face === 'E' || s.face === 'W';
    const pallet = s.type === 'pallet';
    const lv = pallet ? [0.0, 1.4, 2.7] : Array.from({ length: s.levels }, (_, i) => 0.1 + (s.h - 0.35) * i / Math.max(1, s.levels - 1));
    // 立柱：四角
    for (const [px, py] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]) B(px - 0.03, py - 0.03, 0, px + 0.03, py + 0.03, s.h, pallet ? 'rackU' : 'frame');
    for (const z of lv) {
      if (pallet) { if (z > 0) { B(x0, y0, z - 0.1, alongY ? x0 + 0.06 : x1, alongY ? y1 : y0 + 0.06, z, 'rackB'); B(alongY ? x1 - 0.06 : x0, alongY ? y0 : y1 - 0.06, z - 0.1, x1, y1, z, 'rackB'); } }
      else B(x0, y0, z - 0.03, x1, y1, z, 'table');
    }
    if (s.spare) continue;
    // 货：托盘货架两托一层；层板上按类别放小盒或纸箱（示意）
    const len = alongY ? y1 - y0 : x1 - x0, dep = alongY ? x1 - x0 : y1 - y0;
    if (pallet) {
      const np = Math.max(1, Math.round(s.pos / lv.length));   // 每层几托（11-19h 有单托格）
      for (const z of lv) for (let k = 0; k < np; k++) {
        const c0 = (np > 1 ? 0.15 : 0.08) + k * (len / np), c1 = c0 + len / np - (np > 1 ? 0.3 : 0.16);
        const r = alongY ? [x0 + 0.05, y0 + c0, x1 - 0.05, y0 + c1] : [x0 + c0, y0 + 0.05, x0 + c1, y1 - 0.05];
        const PB = fb && s.block === 'FG' ? fb.B.bind(fb) : B;
        PB(r[0], r[1], z, r[2], r[3], z + 0.14, 'pallet'); PB(r[0] + 0.03, r[1] + 0.03, z + 0.14, r[2] - 0.03, r[3] - 0.03, z + 1.05, 'carton');
      }
      continue;
    }
    const big = s.type === 'heavy', n = big ? 3 : s.type === 'flat' ? 8 : 4, gap = 0.04, w = (len - gap * (n + 1)) / n;
    const hh = big ? 0.42 : s.type === 'flat' ? 0.1 : 0.2, dd = Math.min(dep - 0.08, big ? 0.7 : 0.45);
    const mat: keyof Mats = big ? 'carton' : s.cat === '电池' ? 'red' : s.cat === '电子' ? 'basket' : 'content';
    for (const z of lv.slice(0, -1).concat(big ? [lv[lv.length - 1]] : [])) for (let k = 0; k < n; k++) {
      const c0 = gap + k * (w + gap);
      const r = alongY ? [x0 + (dep - dd) / 2, y0 + c0, x1 - (dep - dd) / 2, y0 + c0 + w] : [x0 + c0, y0 + (dep - dd) / 2, x0 + c0 + w, y1 - (dep - dd) / 2];
      B(r[0], r[1], z, r[2], r[3], z + hh, mat);
    }
  }
  // 仓库办公桌（工作站之间）：桌面 + 显示器 + 椅子（坐在西边，面朝东）
  for (const d of L.DESKS28 ?? []) {
    const [x0, y0] = W28(d[0], d[1]), [x1, y1] = W28(d[2], d[3]), cy = (y0 + y1) / 2;
    B(x0, y0, 0.72, x1, y1, 0.75, 'table'); B(x0 + 0.05, y0 + 0.05, 0, x0 + 0.1, y1 - 0.05, 0.72, 'frame'); B(x1 - 0.1, y0 + 0.05, 0, x1 - 0.05, y1 - 0.05, 0.72, 'frame');
    B(x1 - 0.35, cy - 0.25, 0.75, x1 - 0.3, cy + 0.25, 1.05, 'dark');
    B(x0 - 0.05, cy - 0.22, 0.42, x0 + 0.35, cy + 0.22, 0.47, 'dark'); B(x0 - 0.05, cy - 0.22, 0.47, x0 + 0.0, cy + 0.22, 0.9, 'dark');
  }
  // 出货装卸区的地面备货位（11-12）：只画黄线框，托盘由仿真画
  if (L.FG_POS?.length) for (const s of L.SHIP?.staging ?? []) {
    const [hx, hy] = s.ly < (L.FG_CROSS_LY ?? 0) ? [0.66, 0.56] : [0.56, 0.66], [cx, cy] = W28(s.x, s.ly);
    for (const [a, b2, c, d] of [[-hx, -hy, hx, -hy + 0.05], [-hx, hy - 0.05, hx, hy], [-hx, -hy, -hx + 0.05, hy], [hx - 0.05, -hy, hx, hy]]) B(cx + a, cy + b2, 0, cx + c, cy + d, 0.012, 'lane');
  }
  for (const p of L.FLOOR_PALLETS28 ?? []) {
    const [x0, y0] = W28(p.rect[0], p.rect[1]), [x1, y1] = W28(p.rect[2], p.rect[3]);
    if (p.block === 'HOLD' && L.FG_POS?.length) {   // 11-19 成品待放行区的托盘由仿真动态画（放进来 / 叉走），这里只画地面黄线框
      for (const [a, b2, c, d] of [[x0, y0, x1, y0 + 0.05], [x0, y1 - 0.05, x1, y1], [x0, y0, x0 + 0.05, y1], [x1 - 0.05, y0, x1, y1]]) B(a, b2, 0, c, d, 0.012, 'lane');
      continue;
    }
    B(x0, y0, 0, x1, y1, 0.14, 'pallet'); B(x0 + 0.05, y0 + 0.05, 0.14, x1 - 0.05, y1 - 0.05, 1.0, p.block === 'BAT' || p.block === 'NC' ? 'red' : 'carton');   // 11-17 不合格品区的托盘画红箱
  }
  // 11-17 齐套区：地面黄线框按去向分位；料箱架画两层流利架和料箱，推车位画齐套推车，整托位、去 26栋 的位画几托（不是每个位都满）
  (L.KIT28 ?? []).forEach((k, i) => {
    const [x0, y0] = W28(k.rect[0], k.rect[1]), [x1, y1] = W28(k.rect[2], k.rect[3]), t = 0.05;
    B(x0, y0, 0, x1, y0 + t, 0.012, 'lane'); B(x0, y1 - t, 0, x1, y1, 0.012, 'lane'); B(x0, y0, 0, x0 + t, y1, 0.012, 'lane'); B(x1 - t, y0, 0, x1, y1, 0.012, 'lane');
    if (k.kind === 'tote') {   // 两层流利架：四根立柱、两层斜辊道，每层几个料箱
      for (const [px, py] of [[x0 + 0.05, y0 + 0.05], [x1 - 0.1, y0 + 0.05], [x0 + 0.05, y1 - 0.1], [x1 - 0.1, y1 - 0.1]]) B(px, py, 0, px + 0.05, py + 0.05, 1.7, 'steel');
      for (const z of [0.45, 1.15]) {
        B(x0 + 0.05, y0 + 0.05, z, x1 - 0.05, y1 - 0.05, z + 0.04, 'frame');
        for (let yy = y0 + 0.12; yy + 0.42 <= y1 - 0.08; yy += 0.5) B(x0 + 0.12, yy, z + 0.04, x1 - 0.12, yy + 0.42, z + 0.32, 'tote');
      }
    } else if (k.kind === 'cart' || (k.kind === 'out26' && i % 4 === 2)) {   // 齐套推车：三层板、推手，上面放料箱
      for (const [px, py] of [[x0 + 0.05, y0 + 0.08], [x1 - 0.08, y0 + 0.08], [x0 + 0.05, y1 - 0.11], [x1 - 0.08, y1 - 0.11]]) B(px, py, 0.1, px + 0.03, py + 0.03, 1.0, 'steel');
      for (const z of [0.2, 0.6, 0.98]) B(x0 + 0.04, y0 + 0.07, z, x1 - 0.04, y1 - 0.07, z + 0.03, 'table');
      B(x0 + 0.1, y0 + 0.15, 0.23, x1 - 0.1, y0 + 0.55, 0.5, 'tote'); B(x0 + 0.1, y0 + 0.6, 0.63, x1 - 0.1, y0 + 1.0, 0.9, 'tote');
      B(x0 + 0.05, y1 - 0.1, 1.0, x1 - 0.05, y1 - 0.07, 1.04, 'steel');
    } else if (k.kind === 'pallet' || (k.kind === 'out26' && i % 2 === 1)) {
      B(x0 + 0.05, y0 + 0.05, 0, x1 - 0.05, y1 - 0.05, 0.14, 'pallet'); B(x0 + 0.1, y0 + 0.1, 0.14, x1 - 0.1, y1 - 0.1, 1.05, 'carton');
    } else if (k.kind === 'empty') {   // 11-17 楼上空箱缓存架：两层，每层 2 × 2 个箱位，空箱摞着放
      for (const [px, py] of [[x0 + 0.03, y0 + 0.03], [x1 - 0.07, y0 + 0.03], [x0 + 0.03, y1 - 0.07], [x1 - 0.07, y1 - 0.07]]) B(px, py, 0, px + 0.04, py + 0.04, 1.45, 'steel');
      [0.12, 0.8].forEach((z, lv) => {
        B(x0 + 0.03, y0 + 0.03, z - 0.03, x1 - 0.03, y1 - 0.03, z, 'frame');
        for (const cx of [x0 + 0.31, x1 - 0.31]) for (const cy of [y0 + 0.26, y1 - 0.26]) {
          const n = lv === 0 || cx < (x0 + x1) / 2 ? 2 : 1;   // 下层每位摞 2 个，上层有的位只放 1 个
          for (let s = 0; s < n; s++) B(cx - 0.28, cy - 0.19, z + 0.26 * s, cx + 0.28, cy + 0.19, z + 0.26 * s + 0.25, 'tote');
        }
      });
    }
  });
  if (L.DOCK26) {   // 11-17 26栋垂直输送机东面的齐套箱对接口：一段辊道台，AMR 停在物流通道里侧向放箱
    const [x0, y0, x1, y1] = L.DOCK26.rect;
    B(x0, y0, 0, x1, y1, 0.62, 'frame'); B(x0, y0 + 0.05, 0.62, x1, y1 - 0.05, 0.67, 'belt');
  }
  if (L.VLIFT26_LINK) {   // 12-03 晚「无尘车间方案还需要加上垂直输送机，你自己找合适的位置放」：提升机 + 架高辊道（井道本体在 campus vlift.ts 画）
    const V = L.VLIFT26_LINK, [x0, y0, x1, y1] = V.lifter, [bx0, by0, bx1, by1] = V.bridge;
    B(x0, y0, 0, x1, y1, 0.08, 'frame'); for (const [px, py] of [[x0, y0], [x1 - 0.08, y0], [x0, y1 - 0.08], [x1 - 0.08, y1 - 0.08]]) B(px, py, 0, px + 0.08, py + 0.08, V.h, 'steel');
    B(x0, y0, V.h - 0.08, x1, y1, V.h, 'frame'); B(x0 + 0.1, y0 + 0.1, 0.7, x1 - 0.1, y1 - 0.1, 0.78, 'belt');   // 提升机框架 + 低位托盘（AMR 取放箱高度）
    B(bx0, by0, V.z[0], bx1, by1, V.z[1], 'frame'); B(bx0 + 0.05, by0, V.z[1], bx1 - 0.05, by1, V.z[1] + 0.04, 'belt');   // 架高辊道
    for (const py of [by0 + 0.3, by1 - 0.3]) for (const px of [bx0, bx1 - 0.06]) B(px, py - 0.03, V.z[0] - 0.35, px + 0.06, py + 0.03, V.z[0], 'steel');   // 吊杆
  }
  if (L.FIRE26) {   // 12-03 原料暂存间：三道防火墙（南北到主梁底、西墙到楼板底），西墙门洞上面的门头，两扇甲级防火门开着贴在门洞两边（常开，火灾时自动关闭）
    const F = L.FIRE26;
    for (const w of F.walls) B(w.rect[0], w.rect[1], w.z0 ?? 0, w.rect[2], w.rect[3], w.top, 'fireW');
    for (const l of F.leaves ?? []) B(l[0], l[1], 0, l[2], l[3], l[4], 'fireD');   // 12-03 门不在西墙上时，开着的门扇位置直接给
    // 12-16 用户「为什么现在还只是看着像开了洞但是没有窗户」：供料间西墙的窗（win，墙中线上的线段）此前只画了窗台下 / 窗顶上两截墙，洞里是空的。
    // 同日用户「是观察窗，不是普通窗户」：按本项目观察窗画（同 WALL26 / PART26 的观察窗）——玻璃填满墙厚、两头和中间细竖挺，
    // windowsV6（campus-src）认出这种固定玻璃后补铝合金压条、密封条和窗台板。甲级防火是因为开在防火墙上（固定、不可开启）。此前画成红色钢框 + 竖挺，像普通钢窗
    for (const w of F.win ?? []) {
      const zs = F.winSill ?? 1.0, zh = F.winHead ?? 2.2, alongX = Math.abs(w[1] - w[3]) < 1e-6, c = alongX ? w[1] : w[0], d = F.t / 2;
      const [a0, a1] = alongX ? [Math.min(w[0], w[2]), Math.max(w[0], w[2])] : [Math.min(w[1], w[3]), Math.max(w[1], w[3])];
      const Q = (s0: number, s1: number, z0: number, z1: number, m: keyof Mats) => (alongX ? B(s0, c - d, z0, s1, c + d, z1, m) : B(c - d, s0, z0, c + d, s1, z1, m));
      Q(a0, a1, zs, zh, 'glass');
      const n = Math.max(1, Math.round((a1 - a0) / 1.5));
      for (let i = 0; i <= n; i++) { const s = a0 + (a1 - a0) * i / n; Q(s - 0.03, s + 0.03, zs, zh, 'frame'); }   // 窗框竖挺（两头 + 中间等分，同 WALL26）
    }
    if (F.doorX?.length === 2) {
      const [d0, d1] = [F.door[1], F.door[3]], [xa, xb] = F.doorX, top = Math.max(...F.walls.filter((w) => w.side === 'W').map((w) => w.top));
      B(xa, d0, F.doorH, xb, d1, top, 'fireW');
      const lw = (d1 - d0) / 2;
      B(xb, d0, 0, xb + lw, d0 + 0.05, F.doorH, 'fireD'); B(xb, d1 - 0.05, 0, xb + lw, d1, F.doorH, 'fireD');
    }
  }
  if (L.RAW26) {   // 11-17 26栋 原料 / 中央供料区（建议，待注塑部确认）：原料托盘、色母 / 嵌件架、集中干燥、真空泵、分配站，管道离地 pipeH 接到每台机的料斗
    const R = L.RAW26, h = R.pipeH;
    for (const [x0, y0, x1, y1] of R.pallets) {
      B(x0, y0, 0, x1, y1, 0.14, 'pallet');
      for (let k = 0; k < 4; k++) B(x0 + 0.06, y0 + 0.06, 0.14 + 0.24 * k, x1 - 0.06, y1 - 0.06, 0.14 + 0.24 * k + 0.22, 'bag');   // 25 kg 袋装料，码 4 层示意
    }
    { const [x0, y0, x1, y1] = R.shelf; for (const z of [0.1, 0.6, 1.1, 1.6]) B(x0, y0, z - 0.03, x1, y1, z, 'table');
      for (const [px, py] of [[x0, y0], [x1 - 0.05, y0], [x0, y1 - 0.05], [x1 - 0.05, y1 - 0.05]]) B(px, py, 0, px + 0.05, py + 0.05, 1.8, 'frame');
      for (const z of [0.1, 0.6, 1.1]) B(x0 + 0.05, y0 + 0.1, z, x1 - 0.05, y1 - 0.1, z + 0.3, 'carton'); }
    for (const [x, y, r] of R.dryers) { C(x, y, 0.5, 2.0, r, 'steel'); C(x, y, 0, 0.5, r * 0.5, 'frame'); C(x, y, 2.0, 2.25, r * 0.55, 'dark'); }   // 干燥桶 + 支架 + 顶上吸料机
    B(R.dehum[0], R.dehum[1], 0, R.dehum[2], R.dehum[3], 1.6, 'mBody');
    for (const [x0, y0, x1, y1] of R.pumps) B(x0, y0, 0, x1, y1, 1.1, 'mAcc');
    B(R.station[0], R.station[1], 0, R.station[2], R.station[3], 2.2, 'frame');
    B(R.riser[0] - 0.05, R.riser[1] - 0.05, 2.2, R.riser[0] + 0.05, R.riser[1] + 0.05, h + 0.05, 'pipe');
    for (const [x0, y0, x1, y1] of R.pipes) B(x0 - 0.05, y0 - 0.05, h - 0.05, x1 + 0.05, y1 + 0.05, h + 0.05, 'pipe');
    for (const [x0, y0, x1, y1] of R.pipesLow ?? []) B(x0 - 0.05, y0 - 0.05, 2.15, x1 + 0.05, y1 + 0.05, 2.25, 'pipe');   // 11-21 晚 供料站在楼东侧附房：站顶出附房西墙到室外立管那一段（附房只有约 3.5 m 高）
    for (const [x, y] of R.hoppers) B(x - 0.03, y - 0.03, 2.3, x + 0.03, y + 0.03, h, 'pipe');   // 每台机料斗上的下料管
    const hm = R.pipeMidH ?? 2.8;   // 12-02 行车跨里那排（中排）走低处
    for (const [x0, y0, x1, y1] of R.pipesMid ?? []) B(x0 - 0.05, y0 - 0.05, hm - 0.05, x1 + 0.05, y1 + 0.05, hm + 0.05, 'pipe');
    for (const [x, y, z0, z1] of R.drops ?? []) B(x - 0.05, y - 0.05, z0, x + 0.05, y + 0.05, z1 + 0.05, 'pipe');
    for (const [x, y, top] of R.hoppersMid ?? []) B(x - 0.03, y - 0.03, top, x + 0.03, y + 0.03, hm, 'pipe');
    // 12-02 夜 供料管廊（照用户发的别家注塑车间实拍画；尺寸、位置见 layout.ts FEED_STRIP26 / RACK26）：镀锌门形架 + 两侧纵梁，底下银色封板（接水槽）带两侧挡板；
    // 下层横担上四根管：冷却水两根（蓝）、回水（红）、压缩空气（黄）；中间是物料主管（绿，上面 pipesMid 已画）；上层电缆桥架（深色）。搭在 9 号柱列柱子的牛腿上。
    // 每台机一组阀组吊在管廊下面：吊架 + 四根支管落下来 → 阀门手轮、球阀 → 不锈钢分配箱（三块压力表）→ 底下快速接头；旁边一个插座箱，电缆从桥架落下来
    for (const u of R.util ?? []) {
      const { x, y0 } = u, y1 = u.y1 + 0.3, hw = (u.w ?? 0.6) / 2, zb = u.z0 ?? u.h - 0.35, zt = u.z1 ?? u.h + 0.15, xa = x - hw, xb = x + hw;
      B(xa, y0, zb, xb, y1, zb + 0.02, 'galv'); B(xa, y0, zb, xa + 0.012, y1, zb + 0.24, 'galv'); B(xb - 0.012, y0, zb, xb, y1, zb + 0.24, 'galv');
      for (let yy = y0; yy <= y1; yy += 1.2) { B(xa - 0.006, yy - 0.012, zb, xa + 0.014, yy + 0.012, zb + 0.24, 'frame'); B(xb - 0.014, yy - 0.012, zb, xb + 0.006, yy + 0.012, zb + 0.24, 'frame'); }   // 封板拼缝
      B(xa - 0.02, y0, zt - 0.06, xa + 0.02, y1, zt, 'galv'); B(xb - 0.02, y0, zt - 0.06, xb + 0.02, y1, zt, 'galv');                                   // 两侧纵梁
      for (let yy = y0 + 0.2; yy <= y1; yy += 2.4) {                                                                                                      // 门形架
        B(xa - 0.02, yy - 0.02, zb, xa + 0.02, yy + 0.02, zt, 'galv'); B(xb - 0.02, yy - 0.02, zb, xb + 0.02, yy + 0.02, zt, 'galv');
        B(xa, yy - 0.02, zb + 0.07, xb, yy + 0.02, zb + 0.1, 'galv'); B(xa, yy - 0.02, zt - 0.04, xb, yy + 0.02, zt, 'galv');
      }
      const P = (px: number, r: number, zc: number, k: keyof Mats) => B(px - r, y0, zc - r, px + r, y1, zc + r, k);
      P(xa + 0.07, 0.03, zb + 0.13, 'tote'); P(xa + 0.15, 0.03, zb + 0.13, 'tote'); P(xa + 0.23, 0.03, zb + 0.13, 'red'); P(xb - 0.08, 0.025, zb + 0.125, 'lane');
      B(xb - 0.24, y0, zt - 0.14, xb - 0.03, y1, zt - 0.125, 'dark'); B(xb - 0.24, y0, zt - 0.14, xb - 0.23, y1, zt - 0.07, 'dark'); B(xb - 0.04, y0, zt - 0.14, xb - 0.03, y1, zt - 0.07, 'dark');   // 电缆桥架
      for (const [fx, cy] of u.cols ?? []) { B(fx, cy - 0.06, zb - 0.1, xb, cy + 0.06, zb, 'runway'); B(fx, cy - 0.06, zb - 0.4, fx + 0.1, cy + 0.06, zb, 'runway'); }   // 柱子上的牛腿
      const C4: Array<keyof Mats> = ['tote', 'tote', 'red', 'lane'];
      for (const [hx, ty, py0, sd0] of u.taps) {
        const sd = sd0 ?? (hx > x ? 1 : -1), py = py0 ?? ty - 0.9, f = py >= ty ? 1 : -1;      // f：阀组朝人站的那一面（背对机台）
        const pa = sd > 0 ? x + 0.02 : xa, pb = sd > 0 ? xb : x - 0.02;
        const Y = (a: number, b: number): [number, number] => [py + Math.min(f * a, f * b), py + Math.max(f * a, f * b)];
        B(pa, py - 0.015, 1.3, pa + 0.03, py + 0.015, zb, 'galv'); B(pb - 0.03, py - 0.015, 1.3, pb, py + 0.015, zb, 'galv');                              // 吊架
        B(pa, py - 0.015, 1.3, pb, py + 0.015, 1.33, 'galv'); B(pa, py - 0.015, 2.0, pb, py + 0.015, 2.03, 'galv');
        C4.forEach((k, i) => { const px = pa + 0.06 + i * 0.055, [ya, yb] = Y(0.018, 0.05); B(px - 0.016, ya, 1.74, px + 0.016, yb, zb + 0.13, k); });     // 四根支管
        for (const i of [2, 3]) { const px = pa + 0.06 + i * 0.055, [ya, yb] = Y(0.05, 0.075); B(px - 0.032, ya, 1.77, px + 0.032, yb, 1.834, 'red'); }    // 阀门手轮
        { const [ya, yb] = Y(0.05, 0.065); B(pa + 0.035, ya, 1.79, pa + 0.13, yb, 1.812, 'band'); }                                                        // 球阀把手
        B(pa + 0.03, py - 0.05, 1.44, pb - 0.03, py + 0.05, 1.74, 'shower');                                                                               // 分配箱
        for (let i = 0; i < 3; i++) { const px = pa + 0.075 + i * 0.065, [ya, yb] = Y(0.05, 0.062); B(px - 0.027, ya, 1.56, px + 0.027, yb, 1.614, 'white'); B(px - 0.004, ya, 1.585, px + 0.004, yb + f * 0.002, 1.61, 'dark'); }   // 压力表
        C4.forEach((_, i) => { const px = pa + 0.06 + i * 0.055; B(px - 0.02, py - 0.02, 1.37, px + 0.02, py + 0.02, 1.44, 'red'); });                      // 快速接头（红帽）
        const sx0 = sd > 0 ? pb : pa - 0.1, sx1 = sx0 + 0.1, scx = (sx0 + sx1) / 2;
        B(sx0, py - 0.04, 1.5, sx1, py + 0.04, 1.68, 'shower'); { const [ya, yb] = Y(0.04, 0.05); B(scx - 0.025, ya, 1.56, scx + 0.025, yb, 1.61, 'band'); }   // 插座箱
        B(scx - 0.012, py - 0.012, 1.68, scx + 0.012, py + 0.012, zb, 'dark');                                                                             // 电缆
      }
    }
  }
  const cranes: CraneDyn[] = [];
  if (L.CRANE26) {   // 12-02 26栋 两排行车（电动单梁，示意）：柱子上的牛腿、轨道梁 + 钢轨、两头车挡（静态合并）；桥架、葫芦、吊钩见 craneBridge（可动）
    const K = L.CRANE26, z = K.z;
    for (const c of K.cranes) {
      if ((c as { gantry?: boolean }).gantry) { cranes.push(craneBridge(scene, K, c, mats)); continue; }   // 12-02 夜 移动龙门架：没有轨道梁、牛腿、钢柱，腿跟着桥架走
      const X = c as { postRails?: boolean[]; postMask?: boolean[][]; beams?: number[][]; braces?: number[] | number[][]; ties?: number[] };   // 12-04 行车 3：每个支点钢柱 / 牛腿、轨道梁南北、支撑、横梁
      c.rails.forEach((rx, i) => {
        const [y0, y1] = c.runway, face = c.faces[i], s = i === 0 ? 1 : -1;            // s：从柱面往跨里的方向
        const [b0, b1] = X.beams?.[i] ?? c.runway;                                      // 12-04 轨道梁伸到支点上（东轨南头伸到东墙壁柱），可以比钢轨长
        B(rx - 0.09, b0, z.beam0, rx + 0.09, b1, z.beam1, 'runway');                     // 轨道梁（H 型钢示意）
        B(rx - 0.03, y0, z.beam1, rx + 0.03, y1, z.rail, 'steel');                        // 钢轨
        const isPost = (j: number) => X.postMask ? X.postMask[i][j] : X.postRails ? X.postRails[i] : !!c.posts;   // 12-02 夜 行车 3：西轨钢柱、东轨牛腿；12-04 逐个支点
        c.brackets[i].forEach((by, j) => {
          if (isPost(j)) {                                                                    // 12-02 夜 行车 3：轨道梁坐新立的独立钢柱（站在地面），柱脚板 + 柱顶板
            B(rx - 0.075, by - 0.075, 0, rx + 0.075, by + 0.075, z.beam0, 'runway');
            B(rx - 0.15, by - 0.15, 0, rx + 0.15, by + 0.15, 0.02, 'steel');
            B(rx - 0.11, by - 0.11, z.beam0 - 0.02, rx + 0.11, by + 0.11, z.beam0, 'steel');
            return;
          }
          const ya = Math.min(Math.max(b0, by - 0.16), b1 - 0.32), yb = ya + 0.32;          // 牛腿：柱面伸出来托住轨道梁；两头那根柱子：牛腿收在轨道梁端头
          B(Math.min(face, rx + s * 0.12), ya, z.beam0 - 0.4, Math.max(face, rx + s * 0.12), yb, z.beam0, 'runway');
        });
        for (const [ya, yb] of [[y0, y0 + 0.14], [y1 - 0.14, y1]]) B(rx - 0.11, ya, z.rail, rx + 0.11, yb, z.rail + 0.22, 'red');   // 车挡
        // 剪刀撑（柱间交叉支撑）：c.braces 给每条轨道第几跨（第 k、k+1 个支点之间，12-04 行车 3）；没给就按 12-02 夜的老画法，钢柱那条轨道第 3、4 根钢柱之间一组（示意；位置、截面由厂家定）
        const bays = X.braces ? (Array.isArray(X.braces[0]) ? (X.braces as number[][])[i] ?? [] : X.braces as number[]) : (c.brackets[i].length >= 4 && isPost(2) ? [2] : []);
        for (const k of bays) {
          if (k + 1 >= c.brackets[i].length) continue;
          const [ya, yb] = [c.brackets[i][k], c.brackets[i][k + 1]];
          for (const [za, zb] of [[0.3, z.beam0 - 0.1], [z.beam0 - 0.1, 0.3]]) {
            const dy = yb - ya, dz = zb - za, me = new THREE.Mesh(new THREE.BoxGeometry(0.03, Math.hypot(dy, dz), 0.03), mats.steel);
            me.position.set(rx, (za + zb) / 2, -(ya + yb) / 2); me.rotation.x = Math.atan2(-dy, dz); me.castShadow = true; me.name = '行车'; scene.add(me);
          }
        }
      });
      // 12-04 行车 3：ties 那几个 ly 在两条轨道梁下面加一道横梁（北头两根钢柱连成门式框架；行车开不到轨道两头，不碰主梁、葫芦）
      for (const by of X.ties ?? []) B(c.rails[0] + 0.075, by - 0.075, z.beam0 - 0.25, c.rails[1] - 0.075, by + 0.075, z.beam0, 'runway');
      cranes.push(craneBridge(scene, K, c, mats));                                       // 桥架、葫芦、吊钩单独成组（12-02 换模动画要动）
    }
  }

  // 注塑单元（静态部分），动态部分返回给调用方；输送线一侧之外是操作侧（安全门、电控柜）
  const cells: CellDyn[] = [];
  for (const g of L.cells) {
    const { wx, L: Ln, H, d, ly } = g;
    // 12-03 晚「我说的是这些机台都要保持在这个机器的正右侧」→「对，全放右侧」：电控柜、安全门、指示灯和取件 / 装箱单元在同一侧（op = sg）。此前 op = -sg（操作侧在单元对面）
    const sg = Math.sign(ly - g.yc) || 1, op = sg;
    // 12-03 双色机（住友 280T，整机宽 3.0 m）：主机（锁模 + 主射台）按 1.9 m 宽画在操作侧，非操作侧（取件单元那边）并排画第二射台
    const two = g.kind.includes('双色') && g.W > 2.2, W = two ? 1.9 : g.W, yc = two ? g.yc + op * (g.W - 1.9) / 2 : g.yc;
    const X = (a: number) => wx + d * a, xs2 = (a: number, c: number): [number, number] => [Math.min(X(a), X(c)), Math.max(X(a), X(c))];
    let a: number, c: number;
    if (g.kind.includes('立式')) {
      // 11-19「有两台注塑机是不是显示不对」：立式机（百赞 80T）原来套用卧式机画法，被压成一台很短的卧式机。
      // 改成立式：底座 + 后立柱（射台端）+ 顶上锁模头和料斗，前面是滑台，下模在滑台上往前滑出（沿用卧式机动模板的动画）
      const Wi = W / 2;
      [a, c] = xs2(0, Ln); B(a, yc - Wi, 0, c, yc + Wi, 1.0, 'mBody');                       // 底座（油箱、电机）
      [a, c] = xs2(0.35 * Ln, 0.98 * Ln); B(a, yc - Wi + 0.1, 1.0, c, yc + Wi - 0.1, 1.05, 'steel');   // 滑台
      [a, c] = xs2(0, 0.3 * Ln); B(a, yc - Wi + 0.05, 1.0, c, yc + Wi - 0.05, H, 'mBody');      // 后立柱
      [a, c] = xs2(0, 0.86 * Ln); B(a, yc - Wi + 0.1, H - 0.55, c, yc + Wi - 0.1, H, 'mAcc');   // 锁模头
      for (const ax of [0.45, 0.86]) for (const oy of [-(Wi - 0.22), Wi - 0.22]) C(X(ax * Ln), yc + oy, 1.05, H - 0.55, 0.04, 'steel');   // 拉杆
      C(X(0.66 * Ln), yc, 1.65, H - 0.55, 0.11, 'steel');                                   // 锁模油缸
      [a, c] = xs2(0.5 * Ln, 0.84 * Ln); B(a, yc - Wi + 0.25, 1.5, c, yc + Wi - 0.25, 1.65, 'mAcc');   // 上模板
      C(X(0.3 * Ln), yc, H, H + 0.45, 0.22, 'steel');                                       // 料斗
      [a, c] = xs2(0.38 * Ln, 0.96 * Ln); B(a, yc + op * (Wi + 0.03), 1.05, c, yc + op * (Wi - 0.01), H - 0.6, 'glass');   // 光栅 / 护罩
      const cab = xs2(0, 0.3 * Ln); B(cab[0], yc + op * (Wi + 0.28), 0, cab[1], yc + op * Wi, 1.85, 'dark');
      B(g.xr - 0.1, Math.min(yc, ly) - 0.3, H + 0.05, g.xr + 0.1, Math.max(yc, ly) + 0.3, H + 0.28, 'picker');
      [a, c] = [Math.min(g.c0, g.ce), Math.max(g.c0, g.ce)];
      B(a, ly - 0.28, 0, c, ly + 0.28, 0.74, 'frame'); B(a, ly - 0.25, 0.74, c, ly + 0.25, 0.8, 'belt');
      B(g.xv - 0.4, ly - 0.42, 1.0, g.xv + 0.4, ly + 0.42, 1.75, 'hood');
      for (const sx of [-0.38, 0.38]) for (const sy of [-0.4, 0.4]) B(g.xv + sx - 0.02, ly + sy - 0.02, 0.8, g.xv + sx + 0.02, ly + sy + 0.02, 1.0, 'hood');
      B(g.xn - 0.25, ly + sg * 0.3, 0, g.xn + 0.25, ly + sg * 0.5, 0.6, 'ng');
      for (const sx of [-0.42, 0.42]) for (const sy of [-0.45, 0.45]) B(g.xb + sx - 0.03, ly + sy - 0.03, 0, g.xb + sx + 0.03, ly + sy + 0.03, 1.5, 'frame');
      for (const sy of [-0.45, 0.45]) B(g.xb - 0.45, ly + sy - 0.03, 1.42, g.xb + 0.45, ly + sy + 0.03, 1.5, 'frame');
      B(g.xb - 0.12, ly - 0.45, 1.36, g.xb + 0.12, ly + 0.45, 1.5, 'picker');
      B(g.xb - 0.33, ly - 0.23, 0, g.xb + 0.33, ly + 0.23, 0.35, 'frame');
      B(g.xs - 0.35, ly - 0.47, 0, g.xs + 0.35, ly + 0.47, 0.6, 'frame'); B(g.xs - 0.33, ly - 0.45, 0.6, g.xs + 0.33, ly + 0.45, 0.62, 'belt');
      [a, c] = xs2(0.52 * Ln, 0.82 * Ln);
      const platen = new THREE.Mesh(new THREE.BoxGeometry(c - a, 0.4, W - 0.5), mats.mAcc);   // 下模（在滑台上）
      const platX = (a + c) / 2; platen.position.set(platX, 1.05 + 0.2, -yc); platen.castShadow = true; scene.add(platen);
      const arm = new THREE.Group(); arm.position.set(g.xr, H + 0.05, -yc); scene.add(arm);
      const carr = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.22, 0.3), mats.picker); carr.position.y = 0.12; arm.add(carr);
      const vert = new THREE.Group(); arm.add(vert);
      const rod = new THREE.Mesh(new THREE.BoxGeometry(0.09, 1.05, 0.09).translate(0, -0.52, 0), mats.steel); rod.castShadow = true;
      const grip = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.06, 0.16), mats.dark); grip.position.y = -1.07;
      vert.add(rod, grip);
      const light = new THREE.MeshStandardMaterial({ color: 0x2b3238, emissive: 0x112217, emissiveIntensity: 1 });
      const strip = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.07, 0.88), light); strip.position.set(g.xv, 1.785, -ly); scene.add(strip);
      const lamp = new THREE.MeshStandardMaterial({ color: 0x2f9461, emissive: 0x2f9461, emissiveIntensity: 0.9 });
      const lm = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.16, 0.12), lamp); lm.position.set((cab[0] + cab[1]) / 2, 1.93, -(yc + op * (Wi + 0.14))); scene.add(lm);
      const box = new ToteMesh(mats); box.position.copy(P(g.xb, ly, 0.35)); scene.add(box);
      const buf = [-0.22, 0.22].map((o) => { const t = new ToteMesh(mats); t.position.copy(P(g.xs, ly + o, 0.62)); scene.add(t); return t; });
      cells.push({ g, platen, platX, arm, vert, light, lamp, box, buf, shotLocal: -1, lastShot: -1 });
      continue;
    }
    [a, c] = xs2(0, Ln); B(a, yc - W / 2, 0, c, yc + W / 2, 0.9, 'mBody');
    if (two) {   // 第二射台：底座、射台、料斗（示意，型号待定）
      const y2 = g.yc - sg * (g.W / 2 - 0.55);   // 第二射台在非操作侧（单元对面）
      [a, c] = xs2(0, 0.52 * Ln); B(a, y2 - 0.5, 0, c, y2 + 0.5, 0.9, 'mBody');
      [a, c] = xs2(0.06 * Ln, 0.5 * Ln); B(a, y2 - 0.32, 0.9, c, y2 + 0.32, 1.4, 'mAcc');
      C(X(0.28 * Ln), y2, 1.4, Math.min(H, 2.3), 0.24, 'steel');
    }
    [a, c] = xs2(0.04 * Ln, 0.46 * Ln); B(a, yc - 0.38, 0.9, c, yc + 0.38, 1.45, 'mAcc');
    C(X(0.3 * Ln), yc, 1.45, Math.min(H, 2.3), 0.28, 'steel');
    [a, c] = xs2(0.5 * Ln, 0.56 * Ln); B(a, yc - W / 2 + 0.05, 0.9, c, yc + W / 2 - 0.05, H, 'mBody');
    [a, c] = xs2(0.92 * Ln, 0.98 * Ln); B(a, yc - W / 2 + 0.05, 0.9, c, yc + W / 2 - 0.05, H, 'mBody');
    [a, c] = xs2(0.5 * Ln, 0.98 * Ln);
    for (const oy of [-(W / 2 - 0.16), W / 2 - 0.16]) for (const z of [1.15, H - 0.25]) B(a, yc + oy - 0.04, z - 0.04, c, yc + oy + 0.04, z + 0.04, 'steel');
    [a, c] = xs2(0.56 * Ln, 0.92 * Ln); B(a, yc + op * (W / 2 + 0.03), 1.0, c, yc + op * (W / 2 - 0.01), H - 0.12, 'glass');
    // 12-02 机宽改按官方整机宽（含电控柜），电控柜画在机宽里面（此前伸出机身 0.28 m）
    const cab = xs2(0.42 * Ln, 0.5 * Ln); B(cab[0], yc + op * (W / 2 - 0.28), 0, cab[1], yc + op * (W / 2 - 0.01), 1.85, 'dark');
    B(g.xr - 0.1, Math.min(yc, ly) - 0.3, H + 0.05, g.xr + 0.1, Math.max(yc, ly) + 0.3, H + 0.28, 'picker');
    [a, c] = [Math.min(g.c0, g.ce), Math.max(g.c0, g.ce)];
    B(a, ly - 0.28, 0, c, ly + 0.28, 0.74, 'frame'); B(a, ly - 0.25, 0.74, c, ly + 0.25, 0.8, 'belt');
    B(g.xv - 0.4, ly - 0.42, 1.0, g.xv + 0.4, ly + 0.42, 1.75, 'hood');
    for (const sx of [-0.38, 0.38]) for (const sy of [-0.4, 0.4]) B(g.xv + sx - 0.02, ly + sy - 0.02, 0.8, g.xv + sx + 0.02, ly + sy + 0.02, 1.0, 'hood');
    B(g.xn - 0.25, ly + sg * 0.3, 0, g.xn + 0.25, ly + sg * 0.5, 0.6, 'ng'); // 不良品盒在输送线外侧
    for (const sx of [-0.42, 0.42]) for (const sy of [-0.45, 0.45]) B(g.xb + sx - 0.03, ly + sy - 0.03, 0, g.xb + sx + 0.03, ly + sy + 0.03, 1.5, 'frame');
    for (const sy of [-0.45, 0.45]) B(g.xb - 0.45, ly + sy - 0.03, 1.42, g.xb + 0.45, ly + sy + 0.03, 1.5, 'frame');
    B(g.xb - 0.12, ly - 0.45, 1.36, g.xb + 0.12, ly + 0.45, 1.5, 'picker');
    B(g.xb - 0.33, ly - 0.23, 0, g.xb + 0.33, ly + 0.23, 0.35, 'frame');
    B(g.xs - 0.35, ly - 0.47, 0, g.xs + 0.35, ly + 0.47, 0.6, 'frame'); B(g.xs - 0.33, ly - 0.45, 0.6, g.xs + 0.33, ly + 0.45, 0.62, 'belt');
    // 动态：动模板、机械手竖臂、视觉灯、运行灯、箱子
    [a, c] = xs2(0.58 * Ln, 0.66 * Ln);
    const platen = new THREE.Mesh(new THREE.BoxGeometry(c - a, H - 1.0, W - 0.16), mats.mAcc);
    const platX = (a + c) / 2; platen.position.set(platX, 0.9 + (H - 1.0) / 2, -yc); platen.castShadow = true; scene.add(platen);
    const arm = new THREE.Group(); arm.position.set(g.xr, H + 0.05, -yc); scene.add(arm);
    const carr = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.22, 0.3), mats.picker); carr.position.y = 0.12; arm.add(carr);
    const vert = new THREE.Group(); arm.add(vert);
    const rod = new THREE.Mesh(new THREE.BoxGeometry(0.09, 1.05, 0.09).translate(0, -0.52, 0), mats.steel); rod.castShadow = true;
    const grip = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.06, 0.16), mats.dark); grip.position.y = -1.07;
    vert.add(rod, grip);
    const light = new THREE.MeshStandardMaterial({ color: 0x2b3238, emissive: 0x112217, emissiveIntensity: 1 });
    const strip = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.07, 0.88), light); strip.position.set(g.xv, 1.785, -ly); scene.add(strip);
    const lamp = new THREE.MeshStandardMaterial({ color: 0x2f9461, emissive: 0x2f9461, emissiveIntensity: 0.9 });
    const lm = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.16, 0.12), lamp); lm.position.set((cab[0] + cab[1]) / 2, 1.93, -(yc + op * (W / 2 - 0.14))); scene.add(lm);
    const box = new ToteMesh(mats); box.position.copy(P(g.xb, ly, 0.35)); scene.add(box);
    const buf = [-0.22, 0.22].map((o) => { const t = new ToteMesh(mats); t.position.copy(P(g.xs, ly + o, 0.62)); scene.add(t); return t; });
    cells.push({ g, platen, platX, arm, vert, light, lamp, box, buf, shotLocal: -1, lastShot: -1 });
  }
  b.flush(scene);
  const fgStatic = new THREE.Group();
  if (fb) { fb.flush(fgStatic as unknown as THREE.Scene); scene.add(fgStatic); }
  return { cells, fgStatic, cranes };
}

/**
 * 机器人外形尺寸（米）。供应商选用海柔创新（2026-11-10），数字来自《海柔创新产品手册 20260310》参数表，
 * 和后端 server/src/layout/layout.ts 的 ROBOT_SPEC 是同一组数（改一处要同步另一处）：
 * ACR = HaiPick A42-G-E4S 抱取式：长 1750 × 宽 1000，高度可定制 1920–6320（标准 4320），这里按 3.6 m；背篓 6+1（仿真只用下面 3 层）。
 * AMR = HaiPick A3-G-E2 托举式：长 1650 × 宽 900，高 1600–4300，这里取 1.6 m、2 层背篓。
 */
/** 机器人料箱货架顶高：最高一层箱底 + 0.4（箱高 0.3 + 顶横梁） */
export const RACK_TOP = (L: { LEV: number[] }) => +(L.LEV[L.LEV.length - 1] + 0.4).toFixed(2);
export const ROBOT_DIM = {
  ACR: { model: 'HaiPick A42-G-E4S', L: 1.75, W: 1.0, H: 3.57, trays: [0.62, 1.07, 1.52, 1.97, 2.42, 2.87], used: 3 },
  AMR: { model: 'HaiPick A3-G-E2', L: 1.65, W: 0.9, H: 1.6, trays: [0.55, 1.0], used: 2 },
  /** 无人版搬整托：海康 F4U-1000 (3m) 堆高式叉车机器人，官网 1570 × 1040 × 2434（11-12 由海柔 K1200 换过来）；fork = 货叉长 */
  AGV: { model: 'F4U-1000', L: 1.57, W: 1.04, H: 2.434, fork: 1.15 },
};
const TRAY_X = -0.36, FORK_X = 0.4; // 背篓在门架后面、货叉在门架前面（车头 +x）

/** 海柔这两款车是同一种构型：平底盘 + 中间门架 + 后面一摞背篓 + 前面一副升降货叉 */
function haiRobot(mats: Mats, d: { L: number; W: number; H: number; trays: number[]; used: number }) {
  const g = new THREE.Group();
  const add = (w: number, h: number, dp: number, x: number, y: number, z: number, m: THREE.Material) => {
    const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, dp).translate(x, y, z), m); o.castShadow = true; g.add(o); return o;
  };
  const { L, W, H } = d;
  add(L - 0.02, 0.25, W - 0.02, 0, 0.155, 0, mats.amr);                         // 底盘（离地 30 mm）
  add(L, 0.06, W, 0, 0.11, 0, mats.red);                          // 防撞条（最外沿 = 车身长宽）
  add(0.05, 0.1, W * 0.5, L / 2 - 0.03, 0.2, 0, mats.dark);       // 车头激光避障
  add(0.05, 0.1, W * 0.5, -L / 2 + 0.03, 0.2, 0, mats.dark);
  for (const pz of [-(W / 2 - 0.06), W / 2 - 0.06]) add(0.14, H - 0.28, 0.08, 0, (H + 0.28) / 2, pz, mats.mast); // 门架立柱
  add(0.16, 0.07, W - 0.04, 0, H - 0.035, 0, mats.mast);          // 顶横梁
  add(0.1, 0.05, W - 0.2, 0, 0.42, 0, mats.mast);
  for (const h of d.trays) add(0.46, 0.03, 0.68, TRAY_X, h - 0.015, 0, mats.basket);
  const slots = d.trays.slice(0, d.used).map((h) => { const t = new ToteMesh(mats); t.position.set(TRAY_X, h, 0); t.rotation.y = Math.PI / 2; g.add(t); return t; });
  // 货叉（抱叉 / 托举叉）：底板 + 两侧夹臂 + 背板
  const car = new THREE.Group(); car.position.set(FORK_X, 0.62, 0); g.add(car);
  const part = (w: number, h: number, dp: number, x: number, y: number, z: number) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, dp).translate(x, y, z), mats.car); o.castShadow = true; car.add(o); };
  part(0.5, 0.04, 0.74, 0, -0.02, 0);
  for (const pz of [-0.385, 0.385]) part(0.5, 0.14, 0.03, 0, 0.06, pz);
  part(0.04, 0.3, 0.74, -0.27, 0.13, 0);
  return { g, slots, car };
}

/** 搬整托的车：海康 F4U-1000 堆高式叉车机器人（11-12 前是海柔 K1200 潜伏顶升） */
export function agvMesh(mats: Mats) {
  // 原点 = 货叉中心（托盘就画在车的位置上），车头朝 +x：货叉 x ±fork/2，车身和门架在后面
  const g = new THREE.Group(), { L, W, H, fork } = ROBOT_DIM.AGV, body = L - fork, xb = -fork / 2;
  const add = (geo: THREE.BufferGeometry, m: THREE.Material, to: THREE.Object3D = g) => { const o = new THREE.Mesh(geo, m); o.castShadow = true; to.add(o); };
  add(new THREE.BoxGeometry(body, 0.55, W).translate(xb - body / 2, 0.03 + 0.275, 0), mats.amr);                          // 车身
  add(new THREE.BoxGeometry(body, 0.06, W).translate(xb - body / 2, 0.1, 0), mats.dark);                                  // 防撞条
  for (const z of [-0.33, 0.33]) add(new THREE.BoxGeometry(0.1, H - 0.03, 0.1).translate(xb - 0.07, 0.03 + (H - 0.03) / 2, z), mats.dark);   // 外门架
  add(new THREE.BoxGeometry(0.1, 0.08, 0.76).translate(xb - 0.07, H - 0.04, 0), mats.dark);
  add(new THREE.CylinderGeometry(0.07, 0.07, 0.08, 16).translate(xb - body / 2, 0.62, 0), mats.red);                      // 激光头
  // 货叉架（跟着升降，高度 = 叉着的托盘底面）：两根货叉插在托盘里 + 挡货架
  const car = new THREE.Group(); g.add(car);
  for (const z of [-0.27, 0.27]) add(new THREE.BoxGeometry(fork, 0.045, 0.14).translate(0, 0.06, z), mats.dark, car);
  add(new THREE.BoxGeometry(0.06, 0.62, 0.62).translate(xb + 0.03, 0.4, 0), mats.belt, car);
  // 内门架：举高时从外门架里伸出来（官网最大举升 3.0 m，外门架高 2.434 m）
  const inner = new THREE.Group(), ih = H - 0.2; g.add(inner);
  for (const z of [-0.23, 0.23]) add(new THREE.BoxGeometry(0.07, ih, 0.07).translate(xb - 0.07, ih / 2, z), mats.mast, inner);
  add(new THREE.BoxGeometry(0.07, 0.07, 0.53).translate(xb - 0.07, ih - 0.035, 0), mats.mast, inner);
  const setFork = (h: number) => { car.position.y = h; inner.position.y = Math.max(0, h + 0.85 - ih); };
  return { g, slots: [] as ToteMesh[], car: null as THREE.Group | null, carTote: null as ToteMesh | null, setFork };
}

/** 成品托盘：落地木托盘 1.2 × 1.0 × 0.14（11-12 换叉车机器人以前带支架，给潜伏顶升车钻）+ 纸箱（每层 4 箱，n 箱堆 ceil(n / 4) 层，16 箱高 0.9 m）。
 *  货叉沿托盘的 1.0 m 方向（本地 z）叉进去，所以三条纵梁沿 z */
export class PalletMesh extends THREE.Group {
  c: THREE.Mesh;
  constructor(mats: Mats) {
    super();
    const p = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.04, 1.0).translate(0, 0.12, 0), mats.pallet); p.castShadow = true;
    for (const x of [-0.53, 0, 0.53]) this.add(new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.1, 1.0).translate(x, 0.05, 0), mats.pallet));
    this.c = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1, 0.9).translate(0, 0.5, 0), mats.carton); this.c.position.y = 0.14; this.c.castShadow = true;
    this.add(p, this.c); this.visible = false;
  }
  set(n: number) { this.c.visible = n > 0; this.c.scale.y = Math.max(0.001, 0.225 * Math.ceil(n / 4)); }
}

/** 货车（演示用的示意）：厢式货车，原点 = 车身中心落地，车头朝 +x；尺寸取后端 layout.ts 的 TRUCK。
 *  厢板画成半透明（看得见里面的托盘），后门两扇打开贴在厢体两侧 */
export function truckMesh(mats: Mats, T: NonNullable<Layout['TRUCK']>) {
  const g = new THREE.Group(), { L, W, cab, deck, box, boxH } = T, x0 = -L / 2, cx = L / 2 - cab / 2, top = deck + boxH, bx = x0 + box / 2;
  const add = (geo: THREE.BufferGeometry, m: THREE.Material) => {
    const o = new THREE.Mesh(geo, m); o.castShadow = !m.transparent; o.receiveShadow = !m.transparent; if (m.transparent) o.renderOrder = 3; g.add(o);
  };
  add(new THREE.BoxGeometry(L - 0.5, 0.24, W - 1.1).translate(-0.15, deck - 0.32, 0), mats.dark);                 // 车架
  add(new THREE.BoxGeometry(box, 0.12, W).translate(bx, deck - 0.06, 0), mats.frame);                             // 厢底板
  add(new THREE.BoxGeometry(box, 0.1, 0.06).translate(bx, deck - 0.17, W / 2 - 0.03), mats.red);                  // 两侧边梁
  add(new THREE.BoxGeometry(box, 0.1, 0.06).translate(bx, deck - 0.17, -W / 2 + 0.03), mats.red);
  // 厢体：前板实心，两侧板和顶板半透明，棱边加框
  add(new THREE.BoxGeometry(0.06, boxH, W).translate(x0 + box - 0.03, deck + boxH / 2, 0), mats.white);
  for (const z of [-(W / 2 - 0.02), W / 2 - 0.02]) add(new THREE.BoxGeometry(box, boxH, 0.04).translate(bx, deck + boxH / 2, z), mats.boxT);
  add(new THREE.BoxGeometry(box, 0.04, W).translate(bx, top - 0.02, 0), mats.boxT);
  for (const z of [-(W / 2 - 0.03), W / 2 - 0.03]) {
    add(new THREE.BoxGeometry(box, 0.07, 0.07).translate(bx, top - 0.035, z), mats.white);                        // 顶边
    add(new THREE.BoxGeometry(0.07, boxH, 0.07).translate(x0 + 0.035, deck + boxH / 2, z), mats.white);           // 后门框立柱
    add(new THREE.BoxGeometry(W / 2 - 0.08, boxH - 0.1, 0.04).translate(x0 + 0.04 + (W / 2 - 0.08) / 2, deck + boxH / 2, z + Math.sign(z) * 0.06), mats.white);   // 打开的后门，贴在侧板外面
  }
  add(new THREE.BoxGeometry(0.07, 0.07, W).translate(x0 + 0.035, top - 0.035, 0), mats.white);                    // 后门框上梁
  add(new THREE.BoxGeometry(cab, 2.25, W - 0.1).translate(cx, 0.6 + 1.125, 0), mats.white);                       // 驾驶室
  add(new THREE.BoxGeometry(0.05, 0.85, W - 0.4).translate(L / 2 + 0.01, 2.15, 0), mats.dark);                    // 前挡风
  add(new THREE.BoxGeometry(0.9, 0.7, W - 0.07).translate(cx + 0.3, 2.2, 0), mats.dark);                          // 侧窗
  add(new THREE.BoxGeometry(0.2, 0.35, W - 0.1).translate(L / 2 + 0.02, 0.62, 0), mats.dark);                     // 保险杠
  add(new THREE.BoxGeometry(cab, 0.12, W - 0.08).translate(cx, 1.05, 0), mats.red);                               // 腰线
  add(new THREE.BoxGeometry(cab * 0.7, 0.5, W - 0.5).translate(cx - 0.1, 3.05, 0), mats.white);                   // 导流罩
  const wheel = (x: number, w: number) => { for (const z of [-(W / 2 - w / 2 - 0.02), W / 2 - w / 2 - 0.02]) add(new THREE.CylinderGeometry(0.5, 0.5, w, 20).rotateX(Math.PI / 2).translate(x, 0.5, z), mats.belt); };
  wheel(L / 2 - 1.2, 0.32); wheel(x0 + 1.9, 0.55); wheel(x0 + 3.2, 0.55);
  return g;
}

/** 跟着仿真画的成品整托：托盘货架各托位上的托盘、货车和车上的托盘（快照里的 fg / truck；页面要把 buildStatic 返回的 fgStatic 藏掉） */
export class FgDyn {
  private rack: PalletMesh[] = [];
  private bed: PalletMesh[] = [];
  private slots: Array<{ f: number; s: number }> = [];
  truck: THREE.Group | null = null;
  constructor(parent: THREE.Object3D, L: Layout, mats: Mats) {
    for (const p of L.FG_POS ?? []) {
      const m = new PalletMesh(mats); m.rotation.y = Math.PI / 2;        // 货架里托盘的 1.2 m 边沿巷道方向（南北）
      m.position.copy(P(p.x + L.WH.ox, p.ly + L.WH.oy, p.h)); parent.add(m); this.rack.push(m);
    }
    if (L.TRUCK) {
      const g = truckMesh(mats, L.TRUCK); g.visible = false; parent.add(g); this.truck = g; this.slots = L.TRUCK.slots;
      // 车上托盘的 1.2 m 边横着（沿车宽），两托并排；从车尾叉取
      for (const s of this.slots) { const m = new PalletMesh(mats); m.rotation.y = Math.PI / 2; m.position.set(s.f, L.TRUCK.deck, s.s); g.add(m); this.bed.push(m); }
    }
  }
  /** k：位置平滑系数（1 = 直接到位；实时孪生按帧间隔给一个小于 1 的数） */
  update(snap: { fg?: number[]; truck?: { x: number; y: number; yaw: number; bed: number[]; off?: number } | null }, k = 1) {
    snap.fg?.forEach((n, i) => { const m = this.rack[i]; if (!m) return; m.visible = n > 0; if (n > 0) m.set(n); });
    const g = this.truck, t = snap.truck;
    if (!g) return;
    if (!t) { g.visible = false; return; }
    if (!g.visible || k >= 1) { g.position.set(t.x, 0, -t.y); g.rotation.y = t.yaw; }
    else {
      g.position.x += (t.x - g.position.x) * k; g.position.z += (-t.y - g.position.z) * k;
      let d = t.yaw - g.rotation.y; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
      g.rotation.y += d * k;
    }
    g.visible = true;
    t.bed.forEach((n, i) => { const m = this.bed[i]; if (!m) return; m.visible = n > 0; if (n > 0) { m.set(n); m.position.x = this.slots[i].f + (t.off ?? 0); } });
  }
}

/** 搬运 AMR：海柔 A3-G 托举式（货叉不随仿真升降，固定在输送线 / 缓存架的高度） */
export function amrMesh(mats: Mats) {
  const { g, slots, car } = haiRobot(mats, ROBOT_DIM.AMR);
  car.position.y = 0.76;
  return { g, slots, car: null as THREE.Group | null, carTote: null as ToteMesh | null };
}

/** 箱式仓储机器人：海柔 A42 抱取式 */
export function acrMesh(mats: Mats) {
  const { g, slots, car } = haiRobot(mats, ROBOT_DIM.ACR);
  const carTote = new ToteMesh(mats); carTote.rotation.y = Math.PI / 2; car.add(carTote);
  return { g, slots, car: car as THREE.Group | null, carTote: carTote as ToteMesh | null };
}

/** 货架每排的几何（11-10 起两头是单面排，个别排南头不装货架）：有哪几面、两个外侧面的 x、货架南头的 ly、从第几列起 */
export function rackGeo(L: Layout) {
  return L.RACK_CX.map((cx, k) => {
    const sd = L.RACK_SIDES?.[k] ?? 'WE', hasW = sd.includes('W'), hasE = sd.includes('E'), from = L.RACK_FROM?.[k] ?? 1;
    return { k, cx, hasW, hasE, from, x0: cx - (hasW ? 0.665 : 0), x1: cx + (hasE ? 0.665 : 0), y0: L.SEGY[0][0] + (from - 1) * L.SLOT_PITCH };
  });
}
/** 第 k 排（0 起）第 j 段货架的实际外形：有哪几面、两个外侧面的 x、北头 y（个别段和整排不一样，见 layout.ts RACK_SEG_GEO） */
export function rackPart(L: Layout, k: number, j: number) {
  const ov = L.RACK_SEG_GEO?.[`${k}:${j}`], sd = ov?.sides ?? L.RACK_SIDES?.[k] ?? 'WE', cx = L.RACK_CX[k];
  const hasW = sd.includes('W'), hasE = sd.includes('E'), y1 = ov?.y1 ?? L.SEGY[j][1];
  // yW / yE：这一面的北头（11-16 化学品间：R6 东面比西面短）；boxes = 平面外形（一面短时是两块）
  const yW = ov?.yW ?? y1, yE = ov?.yE ?? y1, x0 = cx - (hasW ? 0.665 : 0), x1 = cx + (hasE ? 0.665 : 0);
  const yLo = Math.min(hasW ? yW : y1, hasE ? yE : y1);
  const boxes: Array<[number, number, number]> = yLo < y1 - 1e-6   // [x0, x1, 北头]，南头都是这一段的南头
    ? [[x0, x1, yLo], yW > yE ? [x0, cx + 0.035, y1] : [cx - 0.035, x1, y1]] : [[x0, x1, y1]];
  return { hasW, hasE, x0, x1, y1, yW, yE, boxes };
}
/** 这排有没有这一面 */
export const rackHasSide = (L: Layout, rack: number, side: string) => (L.RACK_SIDES?.[rack - 1] ?? 'WE').includes(side);

/** 不放箱的箱位列：柱子占掉的（两面）、这排货架南头没装的；给了 side 时也算只这一面不用的 */
export const slotSkipped = (L: Layout, rack: number, col: number, side?: string) =>
  col < (L.RACK_FROM?.[rack - 1] ?? 1) || L.SLOT_SKIP.some(([r, c, sd]) => r === rack && c === col && (!sd || sd === side));

/** 货架箱位顺序（和后端 allSlots 一致），世界坐标 */
export function slotList(L: Layout) {
  const out: Array<{ code: string; x: number; y: number; h: number }> = [];
  for (let k = 0; k < L.RACK_CX.length; k++) for (const side of ['W', 'E']) for (let j = 0; j < L.SEGY.length; j++) for (let i = 0; i < L.COLS_PER_SEG; i++) {
    const col = j * L.COLS_PER_SEG + i + 1;
    if (!rackHasSide(L, k + 1, side) || slotSkipped(L, k + 1, col, side)) continue;
    for (let l = 0; l < L.LEV.length; l++) {
      const cx = L.RACK_CX[k], s = side === 'W' ? -1 : 1, ly = L.SEGY[j][0] + 0.25 + L.SLOT_PITCH * i;
      out.push({ code: `R${k + 1}-${side}-${String(col).padStart(2, '0')}-${l + 1}`, x: cx + s * 0.33 + L.WH.ox, y: ly + L.WH.oy, h: L.LEV[l] });
    }
  }
  return out;
}

/** 漫游碰撞（walk.ts）用同一套隔墙、围栏留口算法 */
export { subtract, wallSegments };
