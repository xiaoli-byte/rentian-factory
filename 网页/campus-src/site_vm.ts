// 室外目视化（12-04 用户「外面也需要搞目视化了，比如停车场，行车划线，访客路线标牌等等」）
// 人车分流按部门需求表（总表 261029）：26栋大门（G107 侧、门卫在南边）= 货车 + 私家车；28栋大门 = 只走人（人脸识别）。
//   车行道：26栋大门 → 往东 → 沿 26栋西墙往北 → 28栋西院（装卸作业），双向 6 m，黄色虚线中线 + 白箭头，限速 5 km/h；
//           大门里减速带、出口停车线；人行道过车道的地方画斑马线。
//   停车：26栋西院 11 位（北头 2 位访客，蓝底）、28栋西墙边 10 位（原来 14 位，收货卷帘门、西北楼梯新外门前的 4 位去掉）；
//         装卸区 4 处（26栋西侧装卸口、28栋出货 / 收货、26栋南边原料车 → 原材料仓东门），28栋西北楼梯新外门前禁停。
//   人行道：绿色 1.5 m（28栋大门 → 沿西围墙 → 往东过斑马线 → 28栋门廊；沿 26栋西墙 → 西南楼梯外门、门外衣柜），过装卸口、卷帘门的那段黄黑。
//   访客路线：蓝箭头。步行：28栋大门门卫登记 → 人行道 → 门廊 → 3F 前台；开车：26栋大门 → 访客车位 → 斑马线 → 门廊。
//   立牌：两个大门里各一块厂区导视图、门卫登记牌、大门外入口牌、指路牌 2 块、限速牌 2 块、门廊访客入口牌、紧急集合点（28栋西院约 140 ㎡）。
// 位置、数量是示意；车道宽、集合点面积、消防车道要按消防设计 / 现场复核。坐标同 visual.ts：世界 x 东、y 北，three 里 (x, 高, −y)。
import * as THREE from 'three';
import { VM, canvasTex, txt, rr, textW, stripes, roomSignTex, Flat, Solid, face, signMat } from './visual';

type P2 = [number, number];
type R4 = [number, number, number, number];

// ---------------------------------------------------------------- 场地数据（世界坐标 m）
const B26: R4 = [0, -30, 27.05, 20.07], B28: R4 = [0, 30, 26.69, 79.07];   // 两栋外壳（装修公司实测）
const H0 = 0.02, H1 = 0.024, H2 = 0.028;     // 漆面 / 漆面上的线和箭头 / 地贴（院子地坪顶 0.0，模型里旧停车线 0.012）
const LANE_W = 6;
const arc = (cx: number, cy: number, r: number, a0: number, a1: number, n = 8): P2[] =>
  Array.from({ length: n + 1 }, (_, i) => { const a = a0 + ((a1 - a0) * i) / n; return [cx + r * Math.cos(a), cy + r * Math.sin(a)] as P2; });
/** 车行道中线：大门（净宽约 5.5 m，伸缩门收在北柱边）进来往东，转弯半径 3.5 m 拐北，过两栋之间往西挪进 28栋西院 */
const LANE: P2[] = [[-39.8, -31.0], [-8.5, -31.0], ...arc(-8.5, -27.5, 3.5, -Math.PI / 2, 0).slice(1), [-5, 24.0], [-9, 29.5], [-9, 77.5]];
/** 车道白箭头 [x, y, 方向 x, 方向 y]：靠右行（往东走南半边、往北走东半边） */
const ARROWS: Array<[number, number, number, number]> = [
  [-33, -32.5, 1, 0], [-19, -32.5, 1, 0], [-28, -29.5, -1, 0], [-14, -29.5, -1, 0],
  [-3.5, -12, 0, 1], [-3.5, 5, 0, 1], [-6.5, -8, 0, -1], [-6.5, 8, 0, -1],
  [-7.5, 46, 0, 1], [-7.5, 61, 0, 1], [-10.5, 50, 0, -1], [-10.5, 65, 0, -1],
];
const SPEED_TXT: Array<[number, number, number, number]> = [[-25, -32.5, 1, 0], [-3.5, -16.5, 0, 1], [-7.5, 32.4, 0, 1]];
/** 斑马线（车南北走、人东西走：白条沿 y） */
const ZEBRA: R4[] = [[-12.0, 25.5, -1.6, 27.5], [-8.0, 15.0, -1.6, 17.0]];
const BUMP: R4 = [-37.8, -34.0, -37.4, -28.5];          // 减速带（大门里 2.2 m）
const STOP: R4 = [-36.3, -31.0, -36.0, -28.5];          // 出口停车线（出门方向那半边）
/** 人行道（绿 1.5 m） */
const WALK: R4[] = [
  [-22.15, 25.75, -20.65, 62.6],    // 28栋大门 → 沿西围墙往南（北头到门卫亭）
  [-20.65, 25.75, -12.0, 27.25],    // 往东到斑马线
  [-1.6, -32.2, -0.1, 28.9],        // 沿 26栋西墙：北到 28栋门廊、南到西南角
  [-0.1, -32.2, 6.4, -30.7],        // 沿 26栋南墙：西南楼梯外门、门外衣柜（雨棚下）
  [0.4, -30.7, 2.15, -30.05],       // 西南楼梯外门门口
];
const WALK_HAZ: R4[] = [[-1.6, -24.6, -0.1, -20.3], [-1.6, 11.84, -0.1, 14.64]];   // 过 26栋西侧装卸口、西北卷帘门：黄黑（12-16 西北卷帘门保持原样 2.8 m，此前按改窄的 2.4 m 画到 14.24）
const WALK_EDGE: Array<[P2, P2]> = [
  [[-20.65, 27.25], [-20.65, 62.6]], [[-20.65, 27.25], [-12.0, 27.25]], [[-22.15, 25.75], [-12.0, 25.75]],
  [[-1.6, -32.2], [-1.6, -24.6]], [[-1.6, -20.3], [-1.6, 11.84]], [[-1.6, 14.64], [-1.6, 15.0]], [[-1.6, 17.0], [-1.6, 25.5]], [[-1.6, 27.5], [-1.6, 28.9]],
  [[-1.6, -32.2], [6.4, -32.2]], [[6.4, -32.2], [6.4, -30.7]], [[2.15, -30.7], [6.4, -30.7]],
];
const WALK_TXT: Array<[number, number, number, number]> = [[-21.4, 38, 0, -1], [-0.85, -8, 0, -1], [-0.85, 5, 0, 1]];
/** 访客路线：A 步行（28栋大门 → 门廊 → 门），B 开车（访客车位 → 斑马线 → 接 A） */
const VISIT_A: P2[] = [[-21.4, 61.6], [-21.4, 26.5], [-0.85, 26.5], [-0.85, 32.0], [-0.3, 32.0]];
const VISIT_B: P2[] = [[-10.5, 11.8], [-10.5, 16.0], [-0.85, 16.0], [-0.85, 26.0]];
const VISIT_TXT: Array<[number, number, number, number]> = [[-21.4, 58.2, 0, -1], [-16.2, 26.5, 1, 0], [-0.85, 22.6, 0, 1]];
/** 停车位：排（x0 车尾、x1 车头或反过来）、起点 y、位数、宽 2.6 m；visitor = 访客车位的序号 */
interface Row { x0: number; x1: number; y0: number; n: number; first: number; front: 1 | -1; visitor: number[]; back: boolean }
const ROWS: Row[] = [
  { x0: -13, x1: -8, y0: -14, n: 11, first: 1, front: 1, visitor: [9, 10], back: true },      // 26栋西院（车头朝东，车道在东边）
  { x0: -5.6, x1: -1.2, y0: 42.2, n: 10, first: 12, front: -1, visitor: [], back: false },   // 28栋西墙边（车尾顶花池）
];
const PITCH = 2.6;
const BAYS: Array<{ r: R4; zh: string; en: string; top: P2 }> = [
  { r: [-10.5, -24.6, -1.6, -20.3], zh: '26栋 装卸口', en: 'Bldg 26 dock', top: [-1, 0] },
  { r: [-10.5, 35.5, -0.2, 39.4], zh: '28栋 出货', en: 'Bldg 28 shipping', top: [-1, 0] },
  { r: [-10.5, 70.6, -0.2, 75.0], zh: '28栋 收货', en: 'Bldg 28 receiving', top: [-1, 0] },
  { r: [16.0, -37.6, 28.0, -34.6], zh: '原料 → 东门', en: 'Resin → east door', top: [0, -1] },
];
const KEEP: R4 = [-4.0, 75.4, -0.2, 78.7];              // 28栋西北楼梯新外门前禁停
const ASSEMBLY: R4 = [-20.2, 29.0, -13.2, 49.0];         // 紧急集合点 7 × 20 m
// 12-07 晚 衣柜挪进楼梯间里隔出来的更衣风淋室，门外衣柜、雨棚去掉。此前 const LOCKERS: R4 = [2.0, -31.4, 6.0, -30.0]; 26栋西南楼梯门外衣柜雨棚（layout.ts GOWN26.outCanopy）：只在导视图上画

// ---------------------------------------------------------------- 标签（campus.ts 当浮动标签用：名字 + 一两个数）
export const SITE_LABELS: Array<{ zh: [string, string]; en: [string, string]; x: number; y: number; h: number; prio: number }> = [
  { zh: ['26栋大门', '车辆入口'], en: ['Gate 26', 'vehicles'], x: -40, y: -30.2, h: 4.2, prio: 470 },
  { zh: ['28栋大门', '人员入口 · 人脸识别'], en: ['Gate 28', 'pedestrians · face ID'], x: -22.35, y: 56.5, h: 4.0, prio: 470 },
  { zh: ['门卫', '访客登记'], en: ['Gatehouse', 'visitor check-in'], x: -20.4, y: 64.7, h: 3.4, prio: 340 },
  { zh: ['车行道', '双向 6 m · 限速 5'], en: ['Driveway', 'two-way 6 m · 5 km/h'], x: -21, y: -31.0, h: 1.0, prio: 360 },
  { zh: ['停车场', '11 位 · 访客 2'], en: ['Car park', '11 bays · 2 visitor'], x: -10.5, y: 0.6, h: 1.0, prio: 365 },
  { zh: ['停车场', '10 位'], en: ['Car park', '10 bays'], x: -3.4, y: 55.2, h: 1.0, prio: 360 },
  { zh: ['人行道', '宽 1.5 m'], en: ['Walkway', '1.5 m wide'], x: -0.85, y: -2, h: 0.8, prio: 330 },
  { zh: ['访客路线', '→ 28栋 3F 前台'], en: ['Visitor route', '→ Bldg 28 reception 3F'], x: -21.4, y: 44, h: 0.8, prio: 362 },
  { zh: ['紧急集合点', '约 140㎡'], en: ['Assembly point', 'about 140 m²'], x: -16.7, y: 39, h: 1.0, prio: 368 },
  ...BAYS.map((b) => ({ zh: ['装卸区', b.zh] as [string, string], en: ['Loading bay', b.en] as [string, string], x: (b.r[0] + b.r[2]) / 2, y: (b.r[1] + b.r[3]) / 2, h: 1.0, prio: 350 })),
];

// ---------------------------------------------------------------- 图例 / 左栏说明（同 visual.ts VM_STD 的格式）
export const SITE_STD: Array<[string, string, string, string, string]> = [
  [`linear-gradient(90deg, #8d969e 0 40%, ${VM.yellow} 40% 60%, #8d969e 60%)`, '车行道', 'Driveway',
    '双向 6 m：黄色虚线中线、白箭头，限速 5 km/h；大门减速带、出口停车线；车辆只走 26栋大门',
    'Two-way 6 m: yellow dashed centre line, white arrows, 5 km/h; speed bump and stop line at the gate; vehicles use Gate 26 only'],
  ['#3e9b61', '人行道', 'Walkway', '绿色 1.5 m + 白边线；过车道走斑马线，过装卸口 / 卷帘门那段黄黑', 'Green 1.5 m with white edges; zebra crossings over the driveway, yellow / black across dock aprons'],
  [VM.blue, '访客路线', 'Visitor route', '蓝箭头：28栋大门登记 → 门廊 → 3F 前台；开车的停访客车位，走斑马线到门廊', 'Blue arrows: check in at Gate 28 → portico → reception 3F; drivers park in visitor bays and cross to the portico'],
  [`linear-gradient(90deg, #ffffff 0 50%, #3a74c9 50%)`, '停车位', 'Parking bays', '白线 2.6 m 宽，编号 P01–P21，车轮定位器；蓝底 = 访客车位', 'White lines, 2.6 m wide, numbered P01–P21, wheel stops; blue = visitor bays'],
  [VM.yellow, '装卸区', 'Loading bay', '黄框 + 地贴，货车停靠装卸；门前禁停黄黑斜纹', 'Yellow box + decal for trucks at doors; yellow / black hatch = keep clear'],
  [`radial-gradient(circle, #ffffff 0 28%, ${VM.exit} 30%)`, '紧急集合点', 'Assembly point', '绿框 + 地贴 + 立牌（28栋西院约 140 ㎡，示意）', 'Green box + decal + sign (west yard of Bldg 28, about 140 m², indicative)'],
];

// ---------------------------------------------------------------- 贴图
/** 地面字：透明底（或圆角色底）、一到两行居中 */
function groundTex(lines: Array<[string, number, number]>, color: string, bg?: string) {
  const pad = 14, lh = lines.map(([, px]) => px * 1.16);
  const W = Math.ceil(Math.max(...lines.map(([s, px, wt]) => textW(s, px, wt))) + pad * 2), H = Math.ceil(lh.reduce((a, b) => a + b, 0) + pad * 2);
  const tex = canvasTex(W, H, (g) => {
    if (bg) { rr(g, 2, 2, W - 4, H - 4, 12); g.fillStyle = bg; g.fill(); }
    let y = pad;
    lines.forEach(([s, px, wt], i) => { y += lh[i]; txt(g, s, W / 2, y - px * 0.18, px, color, wt, 'center'); });
  });
  return { tex, aspect: W / H };
}
function arrowGlyph(g: CanvasRenderingContext2D, d: 'l' | 'r' | 'u', cx: number, cy: number, r: number, c: string) {
  g.save(); g.translate(cx, cy); g.rotate(d === 'r' ? 0 : d === 'l' ? Math.PI : -Math.PI / 2);
  g.fillStyle = c; g.beginPath();
  g.moveTo(r, 0); g.lineTo(0, -r); g.lineTo(0, -r * 0.4); g.lineTo(-r, -r * 0.4); g.lineTo(-r, r * 0.4); g.lineTo(0, r * 0.4); g.lineTo(0, r);
  g.closePath(); g.fill(); g.restore();
}
/** 指路牌：深蓝底，每行 箭头 + 中文 + 英文（箭头按看牌人面对的方向：l 左、r 右、u 前） */
function wayTex(rows: Array<['l' | 'r' | 'u', string, string]>) {
  const W = 720, RH = 128, H = rows.length * RH + 16;
  return {
    aspect: W / H,
    tex: canvasTex(W, H, (g) => {
      g.fillStyle = '#12324f'; g.fillRect(0, 0, W, H);
      rows.forEach(([d, zh, en], i) => {
        const y = 8 + i * RH;
        if (i) { g.fillStyle = 'rgba(255,255,255,0.35)'; g.fillRect(18, y, W - 36, 3); }
        arrowGlyph(g, d, 72, y + RH / 2, 42, '#ffffff');
        txt(g, zh, 140, y + 66, 48, '#ffffff', 700, 'left', W - 160);
        txt(g, en, 140, y + 106, 26, '#a9c3da', 500, 'left', W - 160);
      });
    }),
  };
}
function speedTex() {
  return canvasTex(256, 256, (g) => {
    g.fillStyle = '#ffffff'; g.beginPath(); g.arc(128, 128, 124, 0, Math.PI * 2); g.fill();
    g.strokeStyle = VM.red; g.lineWidth = 26; g.beginPath(); g.arc(128, 128, 108, 0, Math.PI * 2); g.stroke();
    txt(g, '5', 128, 168, 132, '#111111', 700, 'center');
    txt(g, 'km/h', 128, 204, 22, '#111111', 700, 'center');
  });
}
function assemblyTex() {
  return canvasTex(300, 390, (g) => {
    g.fillStyle = VM.exit; g.fillRect(0, 0, 300, 390);
    g.strokeStyle = '#ffffff'; g.lineWidth = 8; g.strokeRect(34, 30, 232, 232);
    const cx = 150, cy = 146;
    for (let k = 0; k < 4; k++) {                                     // 四角箭头指向中间
      g.save(); g.translate(cx, cy); g.rotate(Math.PI / 4 + (k * Math.PI) / 2);
      g.fillStyle = '#ffffff'; g.beginPath(); g.moveTo(58, 0); g.lineTo(80, -18); g.lineTo(80, -7); g.lineTo(108, -7); g.lineTo(108, 7); g.lineTo(80, 7); g.lineTo(80, 18); g.closePath(); g.fill();
      g.restore();
    }
    g.fillStyle = '#ffffff';                                          // 一群人
    for (const [dx, s] of [[-22, 0.8], [22, 0.8], [0, 1]] as Array<[number, number]>) {
      g.beginPath(); g.arc(cx + dx, cy - 22 * s, 9 * s, 0, Math.PI * 2); g.fill();
      rr(g, cx + dx - 11 * s, cy - 10 * s, 22 * s, 38 * s, 7 * s); g.fill();
    }
    txt(g, '紧急集合点', 150, 322, 46, '#ffffff', 700, 'center', 270);
    txt(g, 'ASSEMBLY POINT', 150, 364, 24, '#ffffff', 700, 'center', 270);
  });
}
/** 厂区导视图：东朝上（两个大门进来都是面朝东），北在左；here = 「您在这里」，tag = 红色字条放在点的上边还是下边（让开别的字） */
function siteMapTex(here: P2, tag: 'up' | 'down') {
  const W = 1280, H = 760;
  return canvasTex(W, H, (g) => {
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, W, H);
    g.fillStyle = '#12324f'; g.fillRect(0, 0, W, 76);
    txt(g, '稔田厂区 · 导视图', 28, 52, 38, '#ffffff', 700);
    txt(g, 'SITE MAP', 46 + textW('稔田厂区 · 导视图', 38, 700), 52, 24, '#a9c3da', 700);
    txt(g, '限速 5 km/h · 人车分流', W - 28, 50, 26, '#ffffff', 700, 'right');
    const s = 7.9, X1 = 35, Y1 = 81, u0 = 24, v0 = 92;
    const P = (x: number, y: number): P2 => [u0 + (Y1 - y) * s, v0 + (X1 - x) * s];
    const box = (r: number[], fill: string, stroke = '', lw = 2) => {
      const [u1, v1] = P(r[2], r[3]), [u2, v2] = P(r[0], r[1]);
      if (fill) { g.fillStyle = fill; g.fillRect(u1, v1, u2 - u1, v2 - v1); }
      if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw; g.strokeRect(u1, v1, u2 - u1, v2 - v1); }
    };
    const line = (pts: P2[], color: string, lw: number, dash: number[] = []) => {
      g.strokeStyle = color; g.lineWidth = lw; g.setLineDash(dash); g.lineJoin = 'round'; g.lineCap = dash.length ? 'butt' : 'round';
      g.beginPath(); pts.forEach((p, i) => { const [u, v] = P(p[0], p[1]); if (i) g.lineTo(u, v); else g.moveTo(u, v); }); g.stroke(); g.setLineDash([]);
    };
    const head = (a: P2, b: P2, color: string, r: number) => {     // a → b 方向的箭头头
      const [u1, v1] = P(a[0], a[1]), [u2, v2] = P(b[0], b[1]), ang = Math.atan2(v2 - v1, u2 - u1);
      g.save(); g.translate(u2, v2); g.rotate(ang); g.fillStyle = color; g.beginPath(); g.moveTo(r, 0); g.lineTo(-r, -r * 0.8); g.lineTo(-r, r * 0.8); g.closePath(); g.fill(); g.restore();
    };
    const label = (x: number, y: number, zh: string, en: string, px = 22, color = '#1d2422') => {
      const [u, v] = P(x, y);
      txt(g, zh, u, v + (en ? 0 : px * 0.35), px, color, 700, 'center');
      if (en) txt(g, en, u, v + px * 0.92, Math.round(px * 0.6), '#56616a', 500, 'center');
    };
    // 路、院子
    box([-46, -41, -44, 81], '#6b7177'); box([-44, -41, -40, 81], '#d8d2c6');
    box([-40.2, 25, -22.35, 81], '#f4f4f2');
    box([-40, -38, 33.05, 25], '#e6e9e6'); box([-22.35, 25, 32.64, 79.07], '#e6e9e6');
    g.strokeStyle = '#8f979c'; g.lineWidth = 3;
    for (const r of [[-40, -38, 33.05, 25], [-22.35, 25, 32.64, 79.07]]) box(r, '', '#8f979c', 3);
    box([-40.8, -34.0, -39.2, -28.5], '#ffffff'); box([-23.1, 52.15, -21.6, 60.82], '#ffffff');   // 两个大门的门洞
    // 车行道
    line(LANE, '#b3bbc2', LANE_W * s); line(LANE, VM.yellow, 2.5, [12, 9]);
    for (const [x, y, ux, uy] of ARROWS) head([x - ux, y - uy], [x + ux, y + uy], '#ffffff', 9);
    // 建筑
    const bld = (r: number[], fill = '#cfd8e1', stroke = '#5b6f82') => box(r, fill, stroke, 2);
    bld(B26); bld(B28); bld([12.67, 20.07, 17.32, 30]);
    for (const r of [[-37, -12.5, -25.5, 21.2], [-30, -23, -14, -12.5], [29.55, -26.46, 33.05, 21.14], [22.05, 23.14, 33.05, 24.94], [28.31, 26.03, 32.54, 38.58], [-39.6, -37.6, -36.2, -34.8], [-22.25, 62.8, -18.58, 66.69]]) bld(r, '#dcdcdc', '#9a9a9a');
    bld([-25.5, -12.5, -14, 21.2], '#ececec', '#b4b4b4');
    // 12-07 晚 门外衣柜雨棚去掉。此前 bld(LOCKERS, '#ececec', '#b4b4b4');
    label(13.5, -5, '26栋', '注塑 · 生产车间', 34);
    label(13.3, 54.5, '28栋', '仓库 · 车间 · 前台 3F', 34);
    label(-31.25, 4.4, '宿舍', '', 22);
    // 停车、装卸、集合点
    for (const rw of ROWS) for (let k = 0; k < rw.n; k++) {
      const y = rw.y0 + k * PITCH;
      box([Math.min(rw.x0, rw.x1), y, Math.max(rw.x0, rw.x1), y + PITCH], rw.visitor.includes(k) ? '#3a74c9' : '#ffffff', '#7d868e', 1);
    }
    for (const rw of ROWS) { const yc = rw.y0 + (rw.n * PITCH) / 2, xm = (rw.x0 + rw.x1) / 2; const [u, v] = P(xm, yc); g.fillStyle = '#2f6fd0'; rr(g, u - 15, v - 15, 30, 30, 6); g.fill(); txt(g, 'P', u, v + 9, 24, '#ffffff', 700, 'center'); }
    for (const b of BAYS) box(b.r, 'rgba(242,193,46,0.55)', VM.yellow, 3);
    box(ASSEMBLY, 'rgba(18,160,92,0.18)', VM.exit, 4);
    label((ASSEMBLY[0] + ASSEMBLY[2]) / 2, (ASSEMBLY[1] + ASSEMBLY[3]) / 2, '紧急集合点', 'Assembly', 20, VM.exit);
    // 人行道、访客路线
    for (const r of WALK) box(r, '#3e9b61');
    for (const z of ZEBRA) box(z, '#ffffff', '#3e9b61', 2);
    for (const pl of [VISIT_A, VISIT_B]) {
      line(pl, VM.blue, 5, [14, 8]);
      head(pl[pl.length - 2], pl[pl.length - 1], VM.blue, 11);
    }
    // 大门
    label(-42.2, -31.2, '26栋大门 · 车辆', 'Gate 26 · vehicles', 19, '#ffffff');
    label(-33, 56.5, '28栋大门 · 人员', 'Gate 28 · pedestrians', 19);
    label(-20.4, 70.0, '门卫 · 访客登记', '', 16);
    // 您在这里
    const [hu, hv] = P(here[0], here[1]);
    g.fillStyle = '#ffffff'; g.beginPath(); g.arc(hu, hv, 16, 0, Math.PI * 2); g.fill();
    g.fillStyle = VM.red; g.beginPath(); g.arc(hu, hv, 11, 0, Math.PI * 2); g.fill();
    const ty = tag === 'up' ? hv - 62 : hv + 22;
    g.fillStyle = VM.red; rr(g, hu - 75, ty, 150, 38, 8); g.fill();
    txt(g, '您在这里', hu, ty + 27, 22, '#ffffff', 700, 'center');
    // 指北（北在左）
    g.fillStyle = '#12324f'; g.beginPath(); g.moveTo(40, 120); g.lineTo(72, 104); g.lineTo(72, 136); g.closePath(); g.fill();
    txt(g, '北 N', 80, 129, 22, '#12324f', 700);
    // 图例
    const lx = 1010;
    g.fillStyle = '#f3f5f7'; g.fillRect(lx - 6, 92, W - lx - 14, H - 112);
    txt(g, '图例 Legend', lx + 10, 128, 24, '#1d2422', 700);
    const items: Array<[string, string, string]> = [
      ['#b3bbc2', '车行道', 'Driveway'], ['#3e9b61', '人行道', 'Walkway'], [VM.blue, '访客路线', 'Visitor route'], ['#ffffff', '停车位', 'Parking'],
      ['#3a74c9', '访客车位', 'Visitor parking'], [VM.yellow, '装卸区', 'Loading bay'], [VM.exit, '紧急集合点', 'Assembly point'], [VM.red, '您在这里', 'You are here'],
    ];
    items.forEach(([c, zh, en], i) => {
      const y = 152 + i * 62;
      g.fillStyle = c; g.fillRect(lx + 10, y, 40, 26); g.strokeStyle = '#8f979c'; g.lineWidth = 1.5; g.strokeRect(lx + 10, y, 40, 26);
      txt(g, zh, lx + 64, y + 20, 22, '#1d2422', 700, 'left', 180);
      txt(g, en, lx + 64, y + 44, 15, '#56616a', 500, 'left', 180);
    });
  });
}

// ---------------------------------------------------------------- 材质
type Mats = ReturnType<typeof makeMats>;
let MATS: Mats | null = null;
function makeMats() {
  const flat = (c: string) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.82, side: THREE.DoubleSide });
  const solid = (c: string, o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.55, ...o });
  return {
    white: flat('#f1f1ec'), yellow: flat(VM.yellow), walk: flat('#3e9b61'), blue: flat(VM.blue), visitBay: flat('#3a74c9'), exit: flat(VM.exit),
    haz: new THREE.MeshStandardMaterial({ map: stripes(VM.yellow, VM.black), roughness: 0.8, side: THREE.DoubleSide }),
    post: solid('#4a5258', { metalness: 0.4 }), black: solid('#1f2326'), stopper: solid(VM.yellow), disc: solid('#9aa3a8', { metalness: 0.5 }),
  };
}

// ---------------------------------------------------------------- 画
export interface SiteVis { root: THREE.Group; air: THREE.Group }
const inR = (x: number, y: number, r: number[], e = 0) => x >= r[0] - e && x <= r[2] + e && y >= r[1] - e && y <= r[3] + e;

export function buildSiteVis(): SiteVis {
  const M = (MATS ??= makeMats());
  const root = new THREE.Group(); root.name = '室外目视化';
  const air = new THREE.Group(); air.name = '室外目视化_立牌'; root.add(air);
  const F = new Flat(), S = new Solid();
  /** Flat.poly 只认逆时针（从上往下看）为正面；反过来的画出来是背面、发暗 → 统一转成逆时针 */
  const poly = (mat: THREE.Material, pts: P2[], per = 1, h = H1) => {
    let A = 0; for (let i = 0; i < pts.length; i++) { const p = pts[i], q = pts[(i + 1) % pts.length]; A += p[0] * q[1] - q[0] * p[1]; }
    F.poly(mat, A < 0 ? [...pts].reverse() : pts, per, h);
  };
  /** 任意方向的一段线（矩形条） */
  const seg = (mat: THREE.Material, a: P2, b: P2, w: number, h: number, per = 1) => {
    const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy);
    if (l < 1e-4) return;
    const nx = (-dy / l) * (w / 2), ny = (dx / l) * (w / 2);
    poly(mat, [[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx, b[1] - ny], [a[0] - nx, a[1] - ny]], per, h);
  };
  /** 沿折线的虚线，跳过 skip 里的矩形（斑马线、装卸区） */
  const dashed = (mat: THREE.Material, pts: P2[], w: number, dash: number, gap: number, h: number, skip: number[][]) => {
    const cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const total = cum[cum.length - 1];
    const at = (s: number): P2 => {
      let k = 0; while (k < cum.length - 2 && cum[k + 1] < s) k++;
      const t = (s - cum[k]) / Math.max(1e-6, cum[k + 1] - cum[k]);
      return [pts[k][0] + (pts[k + 1][0] - pts[k][0]) * t, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * t];
    };
    for (let s0 = 0; s0 < total; s0 += dash + gap) {
      const e = Math.min(s0 + dash, total);
      let a = s0;
      while (a < e - 1e-6) {
        let k = 0; while (k < cum.length - 2 && cum[k + 1] <= a + 1e-9) k++;
        const b = Math.min(e, cum[k + 1]), p = at(a), q = at(b);
        if (!skip.some((r) => inR((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, r, 0.3))) seg(mat, p, q, w, h);
        a = b;
      }
    }
  };
  const decal = (tex: THREE.Texture, cx: number, cy: number, w: number, h: number, top: P2, hh = H2) => {
    const me = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8, alphaTest: 0.45 }));
    me.rotation.set(-Math.PI / 2, Math.atan2(-top[0], top[1]), 0, 'YXZ');     // 平放，字头朝 top（世界方向）
    me.position.set(cx, hh, -cy); me.receiveShadow = true; me.name = '室外目视化_地贴';
    root.add(me);
  };
  /** 地面字：高 hM 米，宽按字算 */
  const groundText = (lines: Array<[string, number, number]>, color: string, x: number, y: number, hM: number, top: P2, bg?: string) => {
    const { tex, aspect } = groundTex(lines, color, bg);
    decal(tex, x, y, hM * aspect, hM, top);
  };
  const frame = (mat: THREE.Material, r: number[], w: number, h: number) => {
    F.rect(mat, r[0], r[1], r[2], r[1] + w, 1, h); F.rect(mat, r[0], r[3] - w, r[2], r[3], 1, h);
    F.rect(mat, r[0], r[1] + w, r[0] + w, r[3] - w, 1, h); F.rect(mat, r[2] - w, r[1] + w, r[2], r[3] - w, 1, h);
  };

  // ---- 车行道：中线（黄虚线）、箭头、限速字、减速带、停车线
  const laneSkip = [...ZEBRA, ...BAYS.map((b) => b.r)];
  dashed(M.yellow, LANE, 0.12, 1.5, 1.5, H1, laneSkip);
  for (const [x, y, ux, uy] of ARROWS) {
    const vx = -uy, vy = ux, P = (a: number, b: number): P2 => [x + ux * a + vx * b, y + uy * a + vy * b];
    poly(M.white, [P(-1.25, -0.12), P(0.35, -0.12), P(0.35, 0.12), P(-1.25, 0.12)], 1, H1);
    poly(M.white, [P(0.35, -0.45), P(1.25, 0), P(0.35, 0.45)], 1, H1);
  }
  for (const [x, y, ux, uy] of SPEED_TXT) groundText([['限速 5', 120, 700], ['km/h', 46, 700]], '#f1f1ec', x, y, 1.5, [ux, uy]);
  S.box(M.black, BUMP[0], BUMP[1], 0, BUMP[2], BUMP[3], 0.035);
  F.rect(M.haz, BUMP[0], BUMP[1], BUMP[2], BUMP[3], 0.5, 0.037);
  F.rect(M.white, STOP[0], STOP[1], STOP[2], STOP[3], 1, H1);
  groundText([['停', 120, 700]], '#f1f1ec', -34.9, -29.75, 1.1, [-1, 0]);
  // 斑马线：白条 0.45 m、间隔 0.45 m，沿车走的方向
  for (const z of ZEBRA) for (let x = z[0] + 0.2; x + 0.45 <= z[2] - 0.1; x += 0.9) F.rect(M.white, x, z[1], x + 0.45, z[3], 1, H1);

  // ---- 停车位：白线、车轮定位器、编号、访客蓝底
  for (const rw of ROWS) {
    const xa = Math.min(rw.x0, rw.x1), xb = Math.max(rw.x0, rw.x1), yEnd = rw.y0 + rw.n * PITCH;
    for (let k = 0; k <= rw.n; k++) { const y = rw.y0 + k * PITCH; F.rect(M.white, xa, y - 0.06, xb, y + 0.06, 1, H1); }
    if (rw.back) F.rect(M.white, rw.x0 - 0.06, rw.y0 - 0.06, rw.x0 + 0.06, yEnd + 0.06, 1, H1);
    for (let k = 0; k < rw.n; k++) {
      const y0 = rw.y0 + k * PITCH, yc = y0 + PITCH / 2, vis = rw.visitor.includes(k), top: P2 = [-rw.front, 0];   // 字头朝车位里面（站在车道上看是正的）
      if (vis) {
        F.rect(M.visitBay, xa + 0.08, y0 + 0.08, xb - 0.08, y0 + PITCH - 0.08, 1, H0);
        groundText([['访客', 120, 700], ['VISITOR', 44, 700]], '#ffffff', (rw.x0 + rw.x1) / 2, yc, 1.3, top);
      }
      const xs = rw.x0 + (rw.x1 - rw.x0) * 0.13;                       // 车轮定位器：离车尾约 0.65 m
      S.box(M.stopper, xs - 0.08, yc - 0.8, 0, xs + 0.08, yc + 0.8, 0.1);
      groundText([[`P${String(rw.first + k).padStart(2, '0')}`, 110, 700]], '#ffffff', rw.x1 - rw.front * 0.55, yc, 0.5, top);
    }
  }

  // ---- 装卸区、禁停、集合点
  for (const b of BAYS) {
    frame(M.yellow, b.r, 0.15, H1);
    const along = Math.abs(b.top[0]) > 0.5 ? b.r[3] - b.r[1] : b.r[2] - b.r[0];
    groundText([['装卸区', 110, 700], [b.zh, 56, 700]], VM.yellow, (b.r[0] + b.r[2]) / 2, (b.r[1] + b.r[3]) / 2, Math.min(1.5, along * 0.4), b.top);
  }
  F.rect(M.haz, KEEP[0], KEEP[1], KEEP[2], KEEP[3], 0.6, H0);
  frame(M.yellow, KEEP, 0.1, H1);
  groundText([['禁止停车', 110, 700], ['KEEP CLEAR', 48, 700]], VM.black, (KEEP[0] + KEEP[2]) / 2, (KEEP[1] + KEEP[3]) / 2, 1.1, [-1, 0], VM.yellow);
  frame(M.exit, ASSEMBLY, 0.2, H1);
  for (const [cx, cy, sx, sy] of [[ASSEMBLY[0], ASSEMBLY[1], 1, 1], [ASSEMBLY[2], ASSEMBLY[1], -1, 1], [ASSEMBLY[0], ASSEMBLY[3], 1, -1], [ASSEMBLY[2], ASSEMBLY[3], -1, -1]]) {
    poly(M.exit, [[cx, cy], [cx + sx * 1.6, cy], [cx, cy + sy * 1.6]], 1, H1);          // 四角绿三角
  }
  groundText([['紧急集合点', 120, 700], ['ASSEMBLY POINT', 52, 700]], '#ffffff', (ASSEMBLY[0] + ASSEMBLY[2]) / 2, (ASSEMBLY[1] + ASSEMBLY[3]) / 2, 1.5, [0, 1], VM.exit);

  // ---- 人行道：绿底、白边、过装卸口 / 卷帘门那段黄黑、地面字
  for (const r of WALK) {
    // 扣掉黄黑段
    const cuts = WALK_HAZ.filter((h) => h[0] < r[2] && r[0] < h[2] && h[1] < r[3] && r[1] < h[3]);
    let y = r[1];
    for (const h of cuts.sort((a, b) => a[1] - b[1])) { F.rect(M.walk, r[0], y, r[2], h[1], 1, H0); y = h[3]; }
    F.rect(M.walk, r[0], y, r[2], r[3], 1, H0);
  }
  for (const h of WALK_HAZ) { F.rect(M.haz, h[0], h[1], h[2], h[3], 0.5, H0); }
  for (const [a, b] of WALK_EDGE) seg(M.white, a, b, 0.1, H1);
  for (const [x, y, ux, uy] of WALK_TXT) groundText([['人行道', 110, 700]], '#ffffff', x, y, 0.5, [ux, uy]);
  groundText([['注意车辆', 100, 700]], VM.black, -0.85, -22.45, 0.42, [0, 1], VM.yellow);

  // ---- 访客路线：蓝箭头（每 2.4 m 一个，斑马线、地面字处跳过）+ 地面字
  const vSkip = [...ZEBRA, ...VISIT_TXT.map(([x, y]) => [x - 0.9, y - 0.9, x + 0.9, y + 0.9])];
  for (const pl of [VISIT_A, VISIT_B]) {
    for (let i = 1; i < pl.length; i++) {
      const [ax, ay] = pl[i - 1], [bx, by] = pl[i], l = Math.hypot(bx - ax, by - ay), ux = (bx - ax) / l, uy = (by - ay) / l, vx = -uy, vy = ux;
      for (let t = 0.9; t < l - 0.3; t += 2.4) {
        const x = ax + ux * t, y = ay + uy * t;
        if (vSkip.some((r) => inR(x, y, r))) continue;
        const P = (a: number, b: number): P2 => [x + ux * a + vx * b, y + uy * a + vy * b];
        poly(M.blue, [P(-0.3, 0.32), P(-0.08, 0.32), P(0.3, 0), P(0.08, 0)], 1, H1);
        poly(M.blue, [P(0.08, 0), P(0.3, 0), P(-0.08, -0.32), P(-0.3, -0.32)], 1, H1);
      }
    }
  }
  for (const [x, y, ux, uy] of VISIT_TXT) groundText([['访客路线', 110, 700], ['VISITOR ROUTE', 46, 700]], '#ffffff', x, y, 0.62, [ux, uy], VM.blue);

  // ---- 立牌
  const postBox = (x: number, y: number, z1: number, r = 0.04) => S.box(M.post, x - r, y - r, 0, x + r, y + r, z1);
  /** 立式板：板面中心 (x, y)、朝 n、宽 w、高 h、中心高 hc；板后 2 根（或 1 根）立柱 */
  const board = (tex: THREE.Texture, p: P2, n: P2, w: number, h: number, hc: number, posts: 1 | 2 = 2) => {
    const [x, y] = p, [nx, ny] = n, tx = -ny, ty = nx, d = 0.03, bx = x - nx * d, by = y - ny * d;
    const hw = w / 2 + 0.03, hh = h / 2 + 0.03;
    if (Math.abs(nx) > 0.5) S.box(M.post, bx - d, by - hw, hc - hh, bx + d, by + hw, hc + hh); else S.box(M.post, bx - hw, by - d, hc - hh, bx + hw, by + d, hc + hh);
    for (const o of posts === 1 ? [0] : [-w / 2 + 0.15, w / 2 - 0.15]) postBox(x - nx * 0.1 + tx * o, y - ny * 0.1 + ty * o, hc + h / 2);
    face(air, signMat(tex, 0.22), x + nx * 0.006, y + ny * 0.006, hc, w, h, nx, ny);
  };
  /** 墙上的牌：贴在墙面外 2 cm */
  const wallSign = (zh: string, en: string, color: string, p: P2, n: P2, hc: number, w: number) => {
    const { tex, aspect } = roomSignTex(zh, en, color);
    face(air, signMat(tex, 0.22), p[0] + n[0] * 0.02, p[1] + n[1] * 0.02, hc, w, w / aspect, n[0], n[1]);
  };
  // 厂区导视图（两个大门里）
  board(siteMapTex([-21.0, 56.2], 'down'), [-19.5, 51.0], [-1, 0], 1.7, 1.01, 1.55);
  board(siteMapTex([-37.0, -31.0], 'up'), [-35.8, -26.9], [0, -1], 1.7, 1.01, 1.55);
  // 指路牌
  const way = (rows: Array<['l' | 'r' | 'u', string, string]>, p: P2, n: P2) => { const { tex, aspect } = wayTex(rows); board(tex, p, n, 1.0, 1.0 / aspect, 1.75, 1); };
  way([['l', '28栋 · 前台 3F', 'Bldg 28 · Reception 3F'], ['r', '26栋 · 生产车间', 'Bldg 26 · Workshops']], [0.7, 25.2], [-1, 0]);
  way([['r', '28栋 · 前台 3F（访客）', 'Bldg 28 · Reception 3F'], ['r', '26栋 · 楼梯 2F / 3F', 'Bldg 26 · Stairs 2F / 3F']], [-11.4, 16.7], [0, -1]);
  // 门卫、大门外、门廊
  wallSign('门卫 · 访客登记', 'Gatehouse · Visitor check-in', VM.blue, [-20.4, 62.8], [0, -1], 2.15, 1.5);
  wallSign('门卫 · 车辆登记', 'Gatehouse · Vehicle check-in', VM.blue, [-37.9, -34.8], [0, 1], 2.25, 1.5);
  wallSign('人员入口（人脸识别）', 'Pedestrian entrance · face ID', VM.exit, [-22.45, 49.9], [-1, 0], 2.0, 1.7);
  wallSign('车辆请走 26栋大门', 'Vehicles: please use Gate 26', VM.orange, [-22.45, 49.9], [-1, 0], 1.45, 1.5);
  wallSign('车辆入口 · 限速 5 km/h', 'Vehicle entrance · 5 km/h', VM.orange, [-40.12, -36.4], [-1, 0], 1.9, 1.6);
  wallSign('访客入口 · 前台 3F', 'Visitor entrance · Reception 3F', VM.blue, [0, 33.95], [-1, 0], 1.8, 1.1);
  // 限速牌
  const spTex = speedTex(), speedMat = new THREE.MeshStandardMaterial({ map: spTex, roughness: 0.6, emissive: 0xffffff, emissiveMap: spTex, emissiveIntensity: 0.22, alphaTest: 0.5 });
  for (const [x, y, nx, ny] of [[-34.4, -34.5, -1, 0], [-1.85, 21.8, 0, -1]] as Array<[number, number, number, number]>) {
    postBox(x - nx * 0.05, y - ny * 0.05, 2.2);
    face(air, speedMat, x + nx * 0.012, y + ny * 0.012, 1.95, 0.6, 0.6, nx, ny);
    const back = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.015, 28), M.disc);
    back.rotation.set(Math.PI / 2, Math.atan2(nx, -ny), 0, 'YXZ');      // 圆柱轴转到朝 n
    back.position.set(x, 1.95, -y); back.castShadow = true; air.add(back);
  }
  // 紧急集合点立牌
  board(assemblyTex(), [-16.7, 49.3], [0, -1], 0.6, 0.78, 1.9, 1);

  F.flush(root); S.flush(air);
  root.traverse((o) => { if ((o as THREE.Mesh).isMesh && o.name === '目视化_地面') o.name = '室外目视化_地面'; });
  return { root, air };
}

// ---------------------------------------------------------------- 厂区模型的配合修改（campus.ts loadExt 里调用）
/**
 * ① 模型里旧的停车线（现状 / 经济版黄线、翻新方案白线，只有停车位用这两种材质）→ 返回，开目视化时藏起来（新停车位按本文件画）；
 * ② 28栋西墙花池（路缘石 + 杂草 / 绿篱，y 39.6–79.0）原来一直通到北头，挡住了收货卷帘门（ly 41.14–44.47）和西北楼梯新外门（ly 46.0–47.5）
 *    → 北头收到 y 70.6（把北端那几个顶点往南挪 8.4 m），所有方案都这样；
 * ③ 翻新方案 26栋西墙两段花带（x −1.4 ~ −0.2）和沿西墙的人行道重叠 → 拆成单独的网格返回，开目视化时藏。
 */
export function trimSite(root: THREE.Object3D): THREE.Object3D[] {
  root.updateMatrixWorld(true);
  const hide: THREE.Object3D[] = [], meshes: THREE.Mesh[] = [];
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (m.isMesh && !Array.isArray(m.material) && /(^|\s)场地_/.test(`${m.name} ${m.parent?.name ?? ''}`)) meshes.push(m);
  });
  const v = new THREE.Vector3();
  for (const m of meshes) {
    const mn = (m.material as THREE.Material).name, grp = `${m.name} ${m.parent?.name ?? ''}`;
    if (/^网页_(黄线|白线)/.test(mn) && /(现状|翻新)构件/.test(grp)) { hide.push(m); continue; }
    if (!/^网页_(路缘石|杂草|绿篱)/.test(mn)) continue;
    const g = m.geometry, pos = g.attributes.position as THREE.BufferAttribute, inv = m.matrixWorld.clone().invert();
    let moved = 0;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld);
      if (v.x > -1.25 && v.x < 0.05 && -v.z > 78.8 && -v.z < 79.1 && v.y < 1.2) { v.z += 8.4; v.applyMatrix4(inv); pos.setXYZ(i, v.x, v.y, v.z); moved++; }
    }
    if (moved) { pos.needsUpdate = true; g.computeBoundingBox(); g.computeBoundingSphere(); }
    if (/翻新构件/.test(grp)) {                         // ③
      const idx = g.index, n = idx ? idx.count : pos.count, keep: number[] = [], out: number[] = [];
      for (let t = 0; t + 2 < n; t += 3) {
        let cx = 0, cy = 0;
        for (let j = 0; j < 3; j++) { v.fromBufferAttribute(pos, idx ? idx.getX(t + j) : t + j).applyMatrix4(m.matrixWorld); cx += v.x / 3; cy -= v.z / 3; }
        (cx > -1.5 && cx < -0.1 && cy > -19.1 && cy < 9.1 ? out : keep).push(...[0, 1, 2].map((j) => (idx ? idx.getX(t + j) : t + j)));
      }
      if (out.length) {
        g.setIndex(keep);
        const g2 = new THREE.BufferGeometry();
        for (const k of Object.keys(g.attributes)) g2.setAttribute(k, g.attributes[k]);
        g2.setIndex(out); g2.computeBoundingSphere();
        const m2 = new THREE.Mesh(g2, m.material); m2.name = `${m.name}_26栋西墙花带`;
        m2.castShadow = m.castShadow; m2.receiveShadow = m.receiveShadow;
        m2.position.copy(m.position); m2.quaternion.copy(m.quaternion); m2.scale.copy(m.scale);
        m.parent?.add(m2);
        hide.push(m2);
      }
    }
  }
  return hide;
}
