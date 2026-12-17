/**
 * 三维孪生的「漫游」：人眼高度在两栋一楼和连廊里走，墙、柱、机台、货架、围栏等挡路，AMR、ACR 不挡。
 * 碰撞盒全部由布局数据算（和 scene.ts 画的位置一致）。平面坐标 x 东、y 北（米），three 坐标 = (x, h, -y)。
 * 手感照厂区翻新页（网页/index.template.html）的漫游：W/A/S/D 或 ↑↓ 走，←→ 转向，Shift 加速，拖动看四周，手机用摇杆。
 */
import * as THREE from 'three';
import { rackGeo, rackPart, stairParts, stairShowerPort, washroom28, subtract, wallSegments, wsRect, type Layout, type Room, type Stair1F } from './scene';

export const EYE = 1.65;
/** 人的半径 */
export const RAD = 0.3;
/** 碰撞盒 [x0, y0, x1, y1]（平面坐标） */
export type Box = [number, number, number, number];
export interface Pose { x: number; y: number; yaw: number; pitch: number }

const clamp = THREE.MathUtils.clamp;
// 地面（scene.ts 的 ground）范围内留几米
const BOUND: Box = [-66, -66, 96, 116];

/** 碰撞盒：院墙、外墙（门洞留开）、柱、隔墙（门留开）、楼梯间、连廊立柱、货架、输送线、工作站、围栏（工作站处留口）、充电桩、托盘、注塑单元 */
export function walkBoxes(L: Layout): Box[] {
  const out: Box[] = [];
  const add = (x0: number, y0: number, x1: number, y1: number) => { out.push([Math.min(x0, x1), Math.min(y0, y1), Math.max(x0, x1), Math.max(y0, y1)]); };
  const W28 = (lx: number, ly: number): [number, number] => [lx + L.WH.ox, ly + L.WH.oy];
  const A28 = (lx0: number, ly0: number, lx1: number, ly1: number) => add(...W28(lx0, ly0), ...W28(lx1, ly1));
  const [b28, b26] = L.buildings;

  // 院墙（连廊处开口）
  const YW = L.YARD_WALL === undefined ? { x0: -40, x1: 29, y0: 25.88, y1: 26.12 } : L.YARD_WALL;   // null = 已整道拆除（11-17）
  if (YW) { add(YW.x0, YW.y0, L.YARD_GAP[0], YW.y1); add(L.YARD_GAP[1], YW.y0, YW.x1, YW.y1); }
  // 外墙：门洞全高留开；柱子（靠墙的柱子比墙面凸出 0.25 m）
  const T = 0.24;
  for (const { ox, oy, open } of L.buildings) {
    for (const side of ['S', 'N', 'W', 'E']) {
      const len = side === 'S' || side === 'N' ? 27 : 50;
      for (const [a, c] of subtract(0, len, (open[side] || []).map(([p, q]) => [p, q] as [number, number]))) {
        if (side === 'S') add(ox + a, oy - T, ox + c, oy);
        if (side === 'N') add(ox + a, oy + 50, ox + c, oy + 50 + T);
        if (side === 'W') add(ox - T, oy + a, ox, oy + c);
        if (side === 'E') add(ox + 27, oy + a, ox + 27 + T, oy + c);
      }
    }
    for (const x of L.XS) for (const y of L.YB) add(ox + x - 0.25, oy + y - 0.25, ox + x + 0.25, oy + y + 0.25);
  }
  // 隔间：楼梯间是实心块；隔墙房间、电房按 scene.ts 的隔墙线段（门留开），开敞区、通道不挡
  const inner = (bd: Layout['buildings'][number]) => [bd.ox + 0.24, bd.oy + 0.24, bd.ox + 26.76, bd.oy + 49.76];
  const rooms = (list: Room[], toW: (q: number[]) => number[], bd: Layout['buildings'][number]) => {
    for (const r0 of list) {
      const r: Room = { ...r0, rects: r0.rects.map(toW), doors: (r0.doors ?? []).map(toW) };
      const G = L.GOWN26;
      // 12-04 楼梯间首层按实测格局（L.STAIRS1F，同 scene.ts）：楼梯厅（通道）能走，梯段、平台、楼梯下小间、东墙、朝车间那面墙（门留开）挡人
      const spec = (q: number[]) => (L.STAIRS1F ?? []).find((s) => s.fx0 > q[0] && s.fx1 < q[2] && s.a[0] > q[1] - 0.3 && s.a[1] < q[3] + 0.3);
      const stairBlock = (s: Stair1F, q: number[], noRoom = false) => {   // 12-07 晚 noRoom：楼梯下小间并进更衣风淋室
        const p = stairParts(s);
        for (const f of noRoom ? [p.flightA, p.landing] : [p.flightA, p.flightB, p.landing]) add(Math.min(f[0], f[2]), Math.min(f[1], f[3]), Math.max(f[0], f[2]), Math.max(f[1], f[3]));   // 12-07 晚 小间并进更衣风淋室：第二跑底下能走
        if (s.east) add(s.east[0], q[1], s.east[1], q[3]);
        if (s.room && !noRoom) add(s.room[0], s.room[1], s.room[2], s.room[3]);
      };
      const hallSide = (q: number[], ds: number[][]) => {   // 朝车间那面墙（不贴外墙的南 / 北边），门留开
        const south = Math.abs(q[1] - (bd.oy + 0.2)) > 0.3, fy = south ? q[1] : q[3], wy = fy + (south ? 0.2 : -0.2);
        const cuts = ds.filter((d) => Math.abs(d[1] - d[3]) < 0.01 && Math.abs(d[1] - fy) < 0.12).map((d) => [Math.min(d[0], d[2]), Math.max(d[0], d[2])] as [number, number]);
        for (const [a, b] of subtract(q[0], q[2], cuts)) add(a, Math.min(fy, wy), b, Math.max(fy, wy));
      };
      if (G && r.kind === 'core' && r.name.includes('楼梯') && r.rects.length === 1 && G.stair.every((v, i) => Math.abs(v - r.rects[0][i]) < 0.05)) {   // 12-02 西南楼梯间首层做更衣：梯段、小间、朝车间的墙（留风淋室进门）、柜子挡人
        const gs = spec(r.rects[0]);
        if (gs) stairBlock(gs, r.rects[0], !!G.merged); else for (const k of G.keep) add(k[0], k[1], k[2], k[3]);
        if (G.part) {   // 12-07 晚 楼梯间北半截隔成更衣风淋室：南面隔墙（门留开）、东墙（原楼梯下小间东墙）、换鞋凳也挡人
          const [gx0, gy0, gx1, gy1] = G.rect, [d0, d1] = G.part.door, T = G.part.t;
          for (const [a, b] of subtract(gx0, gx1, [[d0, d1]])) add(a, gy0, b, gy0 + T);
          if (G.merged) add(gx1 - T, gy0, gx1, gy1);
        } else if (G.merged && gs?.room) {
          const [, y0, x1, y1] = gs.room;
          add(x1 - 0.12, y0, x1, y1);
        }
        const port = stairShowerPort(L, [G.doorN[0], G.rect[3], G.doorN[1], G.rect[3]]);
        const [da, db] = port ? [port[1], port[2]] : G.doorN;
        for (const [a, b] of subtract(G.rect[0], gs ? r.rects[0][2] : G.keep[1][0], [[da, db]])) add(a, G.rect[3] - 0.06, b, G.rect[3] + 0.06);
        for (const q of [...G.lockers, G.bench, G.sink]) if (q) add(q[0], q[1], q[2], q[3]);
        continue;
      }
      if (r.kind === 'core' && r.name.includes('楼梯')) {
        for (const q of r.rects) {
          // 北端「楼梯 / 货梯」一整块：货梯那段照旧实心（东边那樘是货梯门，楼梯那块到门西 1.4 m，同 scene.ts）
          const ld = r.name.includes('货梯') ? (r.doors ?? []).filter((d) => Math.abs(d[1] - q[1]) < 0.05 && (d[0] + d[2]) / 2 > q[0] + 6).sort((a, b) => b[0] - a[0])[0] : undefined;
          const qs = ld ? [q[0], q[1], ld[0] - 1.4, q[3]] : q, s = spec(qs);
          if (!s) { add(q[0], q[1], q[2], q[3]); continue; }
          if (ld) add(qs[2], q[1], q[2], q[3]);
          stairBlock(s, qs); hallSide(qs, (r.doors ?? []).filter((d) => d !== ld));
        }
        continue;
      }
      if (r.name === '洗手间') for (const [x0, y0, , y1] of r.rects) {
        const { partitions, counter } = washroom28(x0, y0, y1);
        for (const part of partitions) add(...part);
        add(...counter);
      }
      if (r.kind === 'core' && r.name.includes('电房')) { for (const q of r.rects) add(q[0], q[1], q[2], q[3]); continue; }   // 电房同 scene.ts 画成实心块
      if (r.kind === 'wall' || r.kind === 'core') for (const [x0, y0, x1, y1] of wallSegments(r, inner(bd))) add(x0 - 0.06, y0 - 0.06, x1 + 0.06, y1 + 0.06);
    }
  };
  rooms(L.ROOMS28, (q) => [q[0] + b28.ox, q[1] + b28.oy, q[2] + b28.ox, q[3] + b28.oy], b28);
  rooms(L.ROOMS26, (q) => q, b26);
  rooms(L.WALL26 ?? [], (q) => q, b26);   // 11-27 东墙边功能区的隔墙
  for (const w of L.FIRE26?.walls ?? []) if ((w.z0 ?? 0) < 1.8) add(w.rect[0], w.rect[1], w.rect[2], w.rect[3]);
  if (L.VLIFT26_LINK) { const q = L.VLIFT26_LINK.lifter; add(q[0], q[1], q[2], q[3]); }   // 12-03 晚「无尘车间方案还需要加上垂直输送机，你自己找合适的位置放」：提升机挡人（架高辊道不挡）   // 12-03 门头（z0 ≥ 1.8）不挡人   // 12-03 原料暂存间的防火墙
  // 12-03 用户「这个门我蛮有的时候进不去」：疏散门现在画成开着的，漫游时走得过去（此前按关着的门挡人：add(e.rect…)）
  for (const s of L.SEAL26 ?? []) add(s.rect[0], s.rect[1], s.rect[2], s.rect[3]);   // 12-02 封墙的门洞
  for (const p of L.PART26 ?? []) if (p.h > 0 && (p.z0 ?? 0) < 1.8) add(p.rect[0], p.rect[1], p.rect[2], p.rect[3]);   // 12-03 门、风淋室、货淋室上面那截（z0 ≥ 1.8）不挡人   // 12-02 洁净隔墙（h 0 = 快速门洞，走得过去）
  for (const c of L.CEIL26?.colWraps ?? []) add(c[0], c[1], c[2], c[3]);              // 12-02 回风柱（柱子包一圈）
  for (const cs of L.CARGO26 ?? []) {     // 12-02 货淋门：两侧壁、两头门洞旁边的墙挡人，门洞走得过去（矮门洞 < 1.8 m 的输送线口也挡）
    if ((cs.z0 ?? 0) >= 1.8) continue;   // 12-04 下午 输送线货淋门架在 2.2 m，底下走得过去
    const [x0, y0, x1, y1] = cs.rect, t = cs.t, ax = cs.axis === 'x';
    if (cs.ports?.length) {   // 12-03 门不在一条直线上的货淋室：四面壁按门洞断开
      const on = (w: string) => cs.ports!.filter((p) => p[0] === w && p[3] >= 1.8).map((p) => [p[1], p[2]] as [number, number]);
      for (const [a, b] of subtract(y0, y1, on('W'))) add(x0, a, x0 + t, b);
      for (const [a, b] of subtract(y0, y1, on('E'))) add(x1 - t, a, x1, b);
      for (const [a, b] of subtract(x0, x1, on('S'))) add(a, y0, b, y0 + t);
      for (const [a, b] of subtract(x0, x1, on('N'))) add(a, y1 - t, b, y1);
      continue;
    }
    const [S0, S1, A0, A1] = ax ? [x0, x1, y0, y1] : [y0, y1, x0, x1];
    const Q = (s0: number, a0: number, s1: number, a1: number) => (ax ? add(s0, a0, s1, a1) : add(a0, s0, a1, s1));
    Q(S0, A0, S1, A0 + t); Q(S0, A1 - t, S1, A1);
    const cuts = cs.open.filter((o) => o[2] >= 1.8).map(([p, q]) => [p, q] as [number, number]);
    for (const [e0, e1] of [[S0, S0 + t], [S1 - t, S1]]) for (const [a, b] of subtract(A0 + t, A1 - t, cuts)) Q(e0, a, e1, b);
  }
  // 连廊立柱、AMR 充电桩
  for (const [x0, y0, x1, y1] of L.LINK_RECTS) for (const [px, py] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]) add(px - 0.09, py - 0.09, px + 0.09, py + 0.09);
  for (const q of L.AMR_QUEUE) { if (q.cx != null) add(q.cx - 0.07, q.y - 0.2, q.cx + 0.07, q.y + 0.2); else add(q.x - 0.2, q.py - 0.07, q.x + 0.2, q.py + 0.07); }
  if (L.LINK_CONV) {   // 11-21 连廊输送线；12-03「这里做抬高式的运输，2m高，不要遮挡过道」：架高那一段底下能走，只挡两头的提升机和 28栋 里的低位段
    const C = L.LINK_CONV, H = C.hi;
    if (H) { add(C.x - C.w / 2, H.y0 - 0.04, C.x + C.w / 2, H.y0 + H.lift); add(C.x - C.w / 2, H.y1 - H.lift, C.x + C.w / 2, C.y28); }
    else add(C.x - C.w / 2, C.y26 - 0.04, C.x + C.w / 2, C.y28);
  }

  // 28栋：货架（每排一个盒子，含立柱）、入库输送线、空箱回流架
  for (const g of rackGeo(L)) L.SEGY.forEach(([y0], j) => { if ((L.RACK_SEGS?.[g.k] ?? [j]).includes(j)) { const p = rackPart(L, g.k, j); for (const [bx0, bx1, by1] of p.boxes) A28(bx0, (j === 0 ? g.y0 : y0) - 0.035, bx1, by1 + 0.035); } });   // 11-16：一面短时两块
  const IY = L.INBOUND.ly;
  A28(L.INBOUND.x0, IY - 0.45, L.INBOUND.x1, IY + 0.45); A28(L.STAND.x - 0.9, IY - 0.45, L.STAND.x + 0.9, IY + 0.45);
  // 工作站：货架（含红色立柱）、操作台、操作员
  const frames: Array<[number, number]> = [];
  for (const d of L.DESKS28 ?? []) A28(d[0] - 0.05, d[1], d[2], d[3]);
  for (const ws of L.WORKSTATIONS) {
    const R = wsRect(ws, { ox: 0, oy: 0 });
    A28(...R(0.9, 1.5, -0.78, 0.78), ...R(0.9, 1.5, -0.78, 0.78, true));
    const th = (ws as { tableHalf?: number }).tableHalf ?? 0.9;
    A28(...R(1.5, 2.4, -th, th), ...R(1.5, 2.4, -th, th, true));
    A28(ws.op[0] - 0.2, ws.op[1] - 0.2, ws.op[0] + 0.2, ws.op[1] + 0.2);
    frames.push([ws.x - 0.75, ws.x + 0.75]);
  }
  // 机器人作业区围栏（工作站处留口，口子被工作站货架占住）
  for (const line of L.FENCE28) for (let i = 0; i + 1 < line.length; i++) {
    const [ax, ay] = line[i], [bx, by] = line[i + 1];
    if (Math.abs(ay - by) < 1e-6) {
      const onWs = L.WORKSTATIONS.some((w) => Math.abs(w.dockLy + w.dir * 0.7 - ay) < 0.1);
      for (const [s0, s1] of subtract(Math.min(ax, bx), Math.max(ax, bx), onWs ? frames : [])) A28(s0, ay - 0.03, s1, ay + 0.03);
    } else A28(ax - 0.03, Math.min(ay, by), ax + 0.03, Math.max(ay, by));
  }
  for (const c of L.CHARGERS) {   // 11-19c 充电位可以车头朝东西（同 scene.ts）
    const ex = Math.abs(Math.cos(c.face)) > Math.abs(Math.sin(c.face)), s = (ex ? Math.cos(c.face) : Math.sin(c.face)) >= 0 ? 1 : -1;
    if (ex) A28(Math.min(c.x + s * 0.9, c.x + s * 1.2), c.dockLy - 0.25, Math.max(c.x + s * 0.9, c.x + s * 1.2), c.dockLy + 0.25);
    else A28(c.x - 0.25, c.dockLy + s * 0.9, c.x + 0.25, c.dockLy + s * 1.2);
  }
  // 收货区的托盘货（位置同 scene.ts；成品仓原来的地面托盘 11-07 起已改成货架）
  for (const [lx, ly] of [[2.6, 42.2], [4.3, 42.2]]) A28(lx - 0.6, ly - 0.5, lx + 0.6, ly + 0.5);
  // 28栋层板、托盘货架和地面托盘位（11-06 起的 SHELVES28 / FLOOR_PALLETS28）
  for (const s of L.SHELVES28 ?? []) A28(s.rect[0], s.rect[1], s.rect[2], s.rect[3]);
  for (const p of L.FLOOR_PALLETS28 ?? []) A28(p.rect[0], p.rect[1], p.rect[2], p.rect[3]);

  // 12-02 夜 行车 3 的独立钢柱（站在地面）；12-04 柱间交叉支撑那一跨整段挡住（c.braces，见 scene.ts）
  for (const c of L.CRANE26?.cranes ?? []) if (c.posts) c.rails.forEach((rx, i) => {
    const X = c as { postRails?: boolean[]; postMask?: boolean[][]; braces?: number[] | number[][] };   // 12-04 行车 3：东轨是东墙壁柱牛腿（不在地面），只有钢柱算
    c.brackets[i].forEach((by, j) => { if (X.postMask ? X.postMask[i][j] : X.postRails ? X.postRails[i] : true) add(rx - 0.1, by - 0.1, rx + 0.1, by + 0.1); });
    const bays = X.braces ? (Array.isArray(X.braces[0]) ? (X.braces as number[][])[i] ?? [] : X.braces as number[]) : [];
    for (const k of bays) if (k + 1 < c.brackets[i].length) add(rx - 0.05, c.brackets[i][k], rx + 0.05, c.brackets[i][k + 1]);
  });
  // 26栋注塑单元：机身（含安全门、电控柜）、输送线、视觉罩、不良品盒、装箱位、满箱缓存架；机械手在头顶以上不算
  for (const g of L.cells) {
    const { wx, yc, L: Ln, W, d, ly } = g;
    const sg = Math.sign(ly - yc) || 1, op = -sg, X = (a: number) => wx + d * a;
    add(X(0), yc - W / 2, X(Ln), yc + W / 2);
    add(X(0.56 * Ln), yc + op * W / 2, X(0.92 * Ln), yc + op * (W / 2 + 0.03));
    // 12-02 电控柜画在机宽里面（机宽按官方整机宽），不另加碰撞盒
    add(g.c0, ly - 0.28, g.ce, ly + 0.28);
    add(g.xv - 0.4, ly - 0.42, g.xv + 0.4, ly + 0.42);
    add(g.xn - 0.25, ly + sg * 0.3, g.xn + 0.25, ly + sg * 0.5);
    add(g.xb - 0.45, ly - 0.48, g.xb + 0.45, ly + 0.48);
    add(g.xs - 0.35, ly - 0.47, g.xs + 0.35, ly + 0.47);
  }
  return out;
}

/** 楼内和连廊范围（含外墙厚度，门洞算在内；切到漫游时判断相机正下方能不能直接落地） */
export function indoorRects(L: Layout): Box[] {
  return [...L.buildings.map((b): Box => [b.ox - 0.24, b.oy - 0.24, b.ox + 27.24, b.oy + 50.24]), ...L.LINK_RECTS.map((r): Box => [r[0], r[1], r[2], r[3]])];
}

/** 各视角在漫游时的起点（人眼高度），键名同 Twin3D 的 VIEWS */
export function walkStarts(L: Layout): Record<string, Pose> {
  const W28 = (lx: number, ly: number): [number, number] => [lx + L.WH.ox, ly + L.WH.oy];
  const look = ([x, y]: number[], [tx, ty]: number[], pitch = -0.04): Pose => ({ x, y, yaw: Math.atan2(ty - y, tx - x), pitch });
  // 12-02 夜 参观通道去掉：起点改用东车道（AMR 收东排的车道，洁净隔墙里侧）
  const visit = (L.ZONES26.find((z) => z.kind === 'visit') ?? L.ZONES26.find((z) => z.name.startsWith('东车道')))?.rect ?? [15.3, -26.2, 16.8, 16.2];
  const vx = (visit[0] + visit[2]) / 2;
  const lx = (L.LINK28_X[0] + L.LINK28_X[1]) / 2, link = L.LINK_RECTS[1] ?? L.LINK_RECTS[0];   // 11-11 连廊改直后只有一段
  // 库区：离 28栋 AGV 门最近的一条巷道
  const ax = L.AX.reduce((p, a) => (Math.abs(a + L.WH.ox - lx) < Math.abs(p + L.WH.ox - lx) ? a : p));
  const ws = L.WORKSTATIONS[Math.floor(L.WORKSTATIONS.length / 2)];
  const rcv = L.ROOMS28.find((r) => r.name === '收货区')?.rects[0] ?? [0.2, 39.27, 7.0, 46.2];
  return {
    全景: look([vx, visit[3] + 2.0], [vx, visit[1]]), // 26栋 北墙门内，顺参观通道朝南看整个车间
    注塑车间: look([vx, visit[1] + 0.9], [vx, visit[3]]), // 参观通道南端朝北
    连廊: look([lx, link[1] + 0.6], [lx, L.WH.oy]), // 连廊转角，朝 28栋 南墙门
    库区: look(W28(ax, L.NY), W28(ax, L.SEGY[0][0])), // 北主通道，顺巷道朝南（11-10 起南主通道可能没有）
    工作站: look(W28(ws.x + ws.ux * 2.95 + ws.uy * 1.7, ws.dockLy + ws.uy * 2.95 + ws.ux * 1.7), W28(...ws.shelf[1]), -0.12), // 操作员那条线上、两个工作站之间，斜看中间工作站的货架（11-09 工作站贴墙，人背后没地方站）
    仓库功能区: look(W28(rcv[0] + 1.0, (rcv[1] + rcv[3]) / 2 + 1.0), W28(rcv[0] + 12, (rcv[1] + rcv[3]) / 2 + 1.0)), // 西北卷帘门内朝东：收货、备料、通道、成品仓
  };
}

/** 该点能不能站人（离所有碰撞盒都不小于半径） */
export function isFree(x: number, y: number, boxes: Box[]) {
  return boxes.every(([x0, y0, x1, y1]) => { const dx = x - clamp(x, x0, x1), dy = y - clamp(y, y0, y1); return dx * dx + dy * dy >= RAD * RAD - 1e-9; });
}

/** 圆（人）和碰撞盒：把人推到盒子外面 */
export function resolve(p: { x: number; y: number }, boxes: Box[]) {
  for (let pass = 0; pass < 3; pass++) {
    let hit = false;
    for (const [x0, y0, x1, y1] of boxes) {
      if (p.x < x0 - RAD || p.x > x1 + RAD || p.y < y0 - RAD || p.y > y1 + RAD) continue;
      const cx = clamp(p.x, x0, x1), cy = clamp(p.y, y0, y1);
      const dx = p.x - cx, dy = p.y - cy, d2 = dx * dx + dy * dy;
      if (d2 >= RAD * RAD) continue;
      hit = true;
      if (d2 > 1e-9) { const d = Math.sqrt(d2); p.x = cx + (dx / d) * RAD; p.y = cy + (dy / d) * RAD; }
      else {
        const l = p.x - x0, r = x1 - p.x, b = p.y - y0, t = y1 - p.y, m = Math.min(l, r, b, t);
        if (m === l) p.x = x0 - RAD; else if (m === r) p.x = x1 + RAD; else if (m === b) p.y = y0 - RAD; else p.y = y1 + RAD;
      }
    }
    if (!hit) break;
  }
  p.x = clamp(p.x, BOUND[0], BOUND[2]); p.y = clamp(p.y, BOUND[1], BOUND[3]);
}

/** 走一步：每小步不超过 0.1 m（小于半径），快跑时也穿不过 0.06 m 的围栏 */
export function moveCircle(p: { x: number; y: number }, dx: number, dy: number, boxes: Box[]) {
  const n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 0.1));
  for (let i = 0; i < n; i++) { p.x += dx / n; p.y += dy / n; resolve(p, boxes); }
}

const lerpAngle = (a: number, b: number, t: number) => a + ((((b - a + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI) - Math.PI) * t;
const MOVE_KEYS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ShiftLeft', 'ShiftRight']);
/** 输入框等可编辑元素里的按键不抢 */
const editable = (t: EventTarget | null) => t instanceof Element && !!t.closest('input, textarea, select, [contenteditable]:not([contenteditable="false"]), [role="textbox"], [role="combobox"]');

type P3 = Pose & { z: number };

/** 漫游控制：键盘、拖动转头、摇杆、碰撞、传送动画；相机由它每帧摆放 */
export class Walker {
  on = false;
  /** 本次按下后拖动了多少像素：Twin3D 用它区分点击（选中）和拖动（转头） */
  moved = 0;
  private st: P3 = { x: 0, y: 0, z: EYE, yaw: 0, pitch: 0 };
  private boxes: Box[] = [];
  private inside: Box[] = [];
  private starts: Record<string, Pose> = {};
  private keys = new Set<string>();
  private joy = { x: 0, y: 0 };
  private anim: { a: P3; b: P3; k: number; dur: number; hop: number } | null = null;
  private drag: { id: number; x: number; y: number } | null = null;
  private hover = false;
  private offs: Array<() => void> = [];

  constructor(private camera: THREE.PerspectiveCamera, private canvas: HTMLCanvasElement, wrap: HTMLElement) {
    canvas.tabIndex = -1; // 点一下画面就能拿到键盘焦点
    // 键盘：画面有焦点或鼠标在画面上时才走
    this.listen(window, 'keydown', (e: KeyboardEvent) => {
      if (!this.on || e.ctrlKey || e.metaKey || e.altKey || !MOVE_KEYS.has(e.code)) return;
      if (!this.hover && document.activeElement !== canvas) return;
      if (editable(e.target)) return;
      this.keys.add(e.code);
      if (e.code.startsWith('Arrow')) e.preventDefault();
    });
    this.listen(window, 'keyup', (e: KeyboardEvent) => { this.keys.delete(e.code); });
    this.listen(window, 'blur', () => this.keys.clear());
    this.listen(wrap, 'pointerenter', () => { this.hover = true; });
    this.listen(wrap, 'pointerleave', () => { this.hover = false; });
    // 拖动画面转头
    this.listen(canvas, 'pointerdown', (e: PointerEvent) => {
      this.moved = 0;
      if (!this.on || this.drag || (e.pointerType === 'mouse' && e.button !== 0)) return;
      this.drag = { id: e.pointerId, x: e.clientX, y: e.clientY };
      canvas.setPointerCapture(e.pointerId); canvas.focus({ preventScroll: true }); canvas.style.cursor = 'grabbing';
    });
    this.listen(canvas, 'pointermove', (e: PointerEvent) => {
      const d = this.drag;
      if (!d || e.pointerId !== d.id) return;
      const dx = e.clientX - d.x, dy = e.clientY - d.y;
      d.x = e.clientX; d.y = e.clientY; this.moved += Math.abs(dx) + Math.abs(dy);
      this.st.yaw -= dx * 0.004; this.st.pitch = clamp(this.st.pitch - dy * 0.004, -1.45, 1.45);
    });
    const end = (e: PointerEvent) => { if (this.drag && e.pointerId === this.drag.id) { this.drag = null; if (this.on) canvas.style.cursor = 'grab'; } };
    this.listen(canvas, 'pointerup', end); this.listen(canvas, 'pointercancel', end);
  }

  private listen(t: EventTarget, ev: string, fn: (e: any) => void) { t.addEventListener(ev, fn); this.offs.push(() => t.removeEventListener(ev, fn)); }

  /** 手机摇杆（只在 pointer: coarse 时显示） */
  bindJoy(el: HTMLElement, knob: HTMLElement) {
    let id: number | null = null;
    const move = (e: PointerEvent) => {
      const r = el.getBoundingClientRect();
      let dx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2), dy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
      const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
      this.joy = { x: dx, y: dy }; knob.style.transform = `translate(${dx * 34}px, ${dy * 34}px)`;
    };
    const stop = (e: PointerEvent) => { if (e.pointerId !== id) return; id = null; this.joy = { x: 0, y: 0 }; knob.style.transform = ''; };
    this.listen(el, 'pointerdown', (e: PointerEvent) => { e.preventDefault(); id = e.pointerId; el.setPointerCapture(e.pointerId); move(e); });
    this.listen(el, 'pointermove', (e: PointerEvent) => { if (e.pointerId === id) move(e); });
    this.listen(el, 'pointerup', stop); this.listen(el, 'pointercancel', stop);
  }

  setLayout(L: Layout) { this.boxes = walkBoxes(L); this.inside = indoorRects(L); this.starts = walkStarts(L); }
  /** 视角预设对应的漫游起点 */
  start(name: string): Pose { return this.starts[name] ?? this.starts['全景']; }

  /** 进入漫游：相机正下方是楼内或连廊里的空地就从那里落地，否则落到 fallback */
  enter(fallback: Pose) {
    const p = this.camera.position, d = this.camera.getWorldDirection(new THREE.Vector3());
    const cur: P3 = { x: p.x, y: -p.z, z: p.y, yaw: Math.atan2(-d.z, d.x), pitch: Math.asin(clamp(d.y, -1, 1)) };
    const here = this.inside.some((r) => cur.x > r[0] && cur.x < r[2] && cur.y > r[1] && cur.y < r[3]) && isFree(cur.x, cur.y, this.boxes);
    this.on = true; this.keys.clear(); this.st = cur;
    this.fly(here ? { x: cur.x, y: cur.y, yaw: cur.yaw, pitch: clamp(cur.pitch, -0.15, 0.15) } : fallback, 1.2, false);
    this.camera.near = 0.1; this.camera.updateProjectionMatrix();
    this.canvas.style.cursor = 'grab';
  }

  /** 回到环绕：相机不动，返回 OrbitControls 的 target（视线前方几米） */
  exit(): THREE.Vector3 {
    this.on = false; this.anim = null; this.drag = null; this.keys.clear(); this.joy = { x: 0, y: 0 };
    this.camera.near = 0.3; this.camera.updateProjectionMatrix(); this.canvas.style.cursor = '';
    // OrbitControls 的 maxPolarAngle 是 1.48：视线至少朝下 0.1 rad，否则相机会被拉高；朝下看时 target 落在地面上（3.5–6 m）
    const { x, y, z, yaw } = this.st, q = Math.min(this.st.pitch, -0.1), c = Math.cos(q);
    const dist = clamp(z / Math.sin(-q), 3.5, 6);
    return new THREE.Vector3(x + c * Math.cos(yaw) * dist, z + Math.sin(q) * dist, -(y + c * Math.sin(yaw) * dist));
  }

  /** 传送到某个起点（远的话从楼顶上跳过去） */
  teleport(to: Pose) { this.fly(to, 1.2, true); }

  /** 原地转向某点（选中机器人时） */
  face(x: number, y: number) {
    const b = this.anim?.b ?? this.st;
    if (Math.hypot(x - b.x, y - b.y) < 0.5) return;
    const yaw = Math.atan2(y - b.y, x - b.x);
    if (this.anim) this.anim.b.yaw = yaw;
    else this.fly({ ...this.st, yaw }, 0.6, false);
  }

  private fly(to: Pose, dur: number, hop: boolean) {
    const a = { ...this.st }, b: P3 = { ...to, z: EYE }, dist = Math.hypot(b.x - a.x, b.y - a.y);
    this.anim = { a, b, k: 0, dur, hop: hop && dist > 8 ? Math.min(24, dist * 0.3) : 0 };
  }

  /** 每帧：动画或按键移动，再摆相机 */
  update(dt: number) {
    const st = this.st, A = this.anim;
    if (A) {
      A.k = Math.min(1, A.k + dt / A.dur);
      const e = A.k * A.k * (3 - 2 * A.k), a = A.a, b = A.b;
      st.x = a.x + (b.x - a.x) * e; st.y = a.y + (b.y - a.y) * e;
      st.z = a.z + (b.z - a.z) * e + A.hop * Math.sin(Math.PI * e);
      st.yaw = lerpAngle(a.yaw, b.yaw, e); st.pitch = a.pitch + (b.pitch - a.pitch) * e;
      if (A.k >= 1) { this.anim = null; resolve(st, this.boxes); }
    } else {
      const k = this.keys;
      let f = 0, s = 0, turn = 0;
      if (k.has('KeyW') || k.has('ArrowUp')) f += 1;
      if (k.has('KeyS') || k.has('ArrowDown')) f -= 1;
      if (k.has('KeyD')) s += 1;
      if (k.has('KeyA')) s -= 1;
      if (k.has('ArrowRight')) turn -= 1;
      if (k.has('ArrowLeft')) turn += 1;
      f -= this.joy.y; s += this.joy.x;
      st.yaw += turn * 1.6 * dt;
      const m = Math.hypot(f, s);
      if (m > 0.02) {
        const sp = (3.2 * (k.has('ShiftLeft') || k.has('ShiftRight') ? 3 : 1) * dt) / Math.max(1, m);
        const cy = Math.cos(st.yaw), sy = Math.sin(st.yaw);
        moveCircle(st, (cy * f + sy * s) * sp, (sy * f - cy * s) * sp, this.boxes);
      }
      st.z = EYE;
    }
    const c = Math.cos(st.pitch);
    this.camera.position.set(st.x, st.z, -st.y);
    this.camera.lookAt(st.x + c * Math.cos(st.yaw), st.z + Math.sin(st.pitch), -(st.y + c * Math.sin(st.yaw)));
  }

  dispose() { this.offs.forEach((f) => f()); this.offs = []; this.keys.clear(); }
}
