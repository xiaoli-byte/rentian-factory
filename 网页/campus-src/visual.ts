// 目视化管理（11-27「给模型增加一些目视化管理和设计」）：按工厂 6S / 目视化的常用做法，每层加一套——
//   地面：通道线（黄）、品质分区（红 不合格 / 橙 返工 / 黄 待检 / 绿 合格·待出货 / 白 定置）、货梯口和叉车通道警示（黄黑）、
//         门口净空（红）、消防器材定置（红白）、疏散方向箭头（绿，按到安全出口的通道距离算）、产线线头来料位 / 线尾完成位；
//   立体：区域吊牌（中英双语）、安全出口牌、门旁安全标志（当心触电、禁止烟火、当心磁场、防静电、洁净区更衣风淋）、
//         注塑机机台号牌、产线安灯（三色灯）和生产管理板、26栋1F 生产状态电子看板、28栋1F 库区看板。
// 全部由布局数据算出来（campus_data.json 的房间和 vis、仓储系统布局），数量、位置是示意；颜色标准见 VM_STD（左栏「目视化标准」）。
// 坐标：世界 x 东、y 北（同 campus.ts），three 里是 (x, 高, −y)；每层一个组（root），campus.ts 按楼面标高摆，air 是离地的东西（平面图里藏掉）。
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Layout } from '../../无人仓储系统/web/src/twin/scene';
import DOORVM from './door_vm.json';    // 12-02 车间门目视化：模型/make_door_vm.py 生成（和 布局规划/车间门目视化模板 同一份数据）

type Bld = '26' | '28';
type Lv = '1F' | '2F' | '3F';
type P2 = [number, number];
export interface VRoom { name: string; name_en: string; rects: number[][]; area: number; kind: string; sub: boolean; dept: string; width?: number }
export interface VFloor {
  lines: Array<{ n: string; r: number[]; head: 'n' | 's' | 'w' | 'e' }>;
  doors: Array<{ id: string; s: number[]; t: string; swing?: string }>;
  entries: Array<{ n: string; r: number[]; dir: string }>;
}
export interface VisSrc {
  b: Bld; lv: Lv; rooms: VRoom[]; inner: number[]; vis?: VFloor; L: Layout;
  center: (r: VRoom) => P2;
  rails: P2[][];                                     // 天车轨道（世界坐标）：吊牌、看板让开
  obstacles?: number[][];                            // 1F 漫游碰撞盒（世界 [x0, y0, x1, y1]：机台、隔墙、柱子）：疏散距离绕开它们
}
export type AndonState = 'run' | 'wait' | 'stop';
export interface Andon { set(s: AndonState): void }
export interface VisObj { root: THREE.Group; air: THREE.Group; andons: Map<string, Andon>; counts: Record<string, number>; evac: (x: number, y: number) => number }

// ---------------------------------------------------------------- 颜色标准（同左栏说明、图例）
export const VM = {
  yellow: '#f2c12e', white: '#f3f3ee', green: '#2fa35a', red: '#d93a3a', orange: '#f08a24', black: '#1f2326',
  blue: '#2f6fd0', teal: '#21867a', purple: '#7b5ea7', grey: '#5f6e7a', exit: '#12a05c', mand: '#1f5fb4',
};
const HAZ_CSS = `repeating-linear-gradient(45deg, ${VM.yellow} 0 3px, ${VM.black} 3px 6px)`;
const FIRE_CSS = `repeating-linear-gradient(45deg, ${VM.red} 0 3px, #ffffff 3px 6px)`;
/** 图例 / 说明：[色块 CSS, 中文, 英文, 中文规格, 英文规格] */
export const VM_STD: Array<[string, string, string, string, string]> = [
  [VM.yellow, '通道线', 'Aisle line', '黄色实线 100 mm，划在通道两边（贴外墙的一边不划）', 'Solid yellow 100 mm on both sides of aisles (not along outer walls)'],
  [VM.white, '定置线', 'Location line', '白色 50 mm：物料暂放、备料、模具架、产线来料位', 'White 50 mm: material staging, kitting, mould racks, line infeed spots'],
  [VM.yellow, '待检区', 'Awaiting inspection', '黄色 80 mm 框 + 地贴：收货待 IQC、成品待 FQC、成品待放行', 'Yellow 80 mm frame + floor decal: receiving (IQC), finished goods awaiting FQC / release'],
  [VM.green, '合格 / 待出货', 'Accepted / to ship', '绿色 80 mm 框 + 地贴：码垛缠膜、出货装卸', 'Green 80 mm frame + decal: palletising, shipping'],
  [VM.red, '不合格 / 退货', 'Nonconforming / returns', '红色 80 mm 框 + 地贴，挂牌隔离；门口净空红框', 'Red 80 mm frame + decal, tagged and segregated; red keep-clear boxes at doors'],
  [VM.orange, '返工区', 'Rework', '橙色 80 mm 框 + 地贴', 'Orange 80 mm frame + decal'],
  [HAZ_CSS, '警示', 'Hazard', '黄黑斑马：货梯口 1.2 m 内禁止堆放、叉车通道边线', 'Yellow / black: 1.2 m keep-clear at freight-lift doors, forklift-lane edges'],
  [FIRE_CSS, '消防器材', 'Fire equipment', '红白斜纹定置框 + 灭火器（按约 15 m 半径覆盖布点，示意）', 'Red / white hatched box + extinguishers (placed for ~15 m coverage, indicative)'],
  [VM.exit, '疏散指示', 'Evacuation', '绿色箭头指向最近安全出口；出口上方绿色出口牌', 'Green arrows toward the nearest exit; green EXIT signs over exits'],
  [`linear-gradient(${VM.red} 0 33%, ${VM.yellow} 33% 66%, ${VM.green} 66%)`, '安灯', 'Andon', '线头三色灯：绿 正常、黄 叫料 / 待料、红 停线；线头上方挂生产管理板', 'Three-colour light at line heads: green running, yellow calling for material, red stopped; production board hung above the line'],
  [`linear-gradient(90deg, ${VM.blue} 0 60%, ${VM.orange} 60%)`, '车间门', 'Workshop doors', '门头 LED 条屏 + 43″ 竖屏放会变的内容（车间名、生产状态、温湿度压差）；画框放法规标志和受控文件；门口红框禁放、洁净区一侧粘尘垫。模板见 布局规划/车间门目视化模板', 'LED header strip + 43″ portrait screen for live content; frames for statutory signs and controlled documents; red keep-clear box, tacky mat on the cleanroom side'],
];

// ---------------------------------------------------------------- 画布贴图
const FONT = '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", "Source Han Sans SC", sans-serif';
const font = (px: number, wt = 400) => `${wt} ${px}px ${FONT}`;
const meas = document.createElement('canvas').getContext('2d')!;
export const textW = (s: string, px: number, wt = 400) => { meas.font = font(px, wt); return meas.measureText(s).width; };
export function fitPx(s: string, maxW: number, px: number, wt = 400) { while (px > 8 && textW(s, px, wt) > maxW) px -= 1; return px; }
export function canvasTex(w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, repeat = false) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d')!; draw(g);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; }
  return t;
}
export function rr(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
export function txt(g: CanvasRenderingContext2D, s: string, x: number, y: number, px: number, color: string, wt = 400, align: CanvasTextAlign = 'left', maxW = 0) {
  if (maxW) px = fitPx(s, maxW, px, wt);
  g.font = font(px, wt); g.fillStyle = color; g.textAlign = align; g.textBaseline = 'alphabetic'; g.fillText(s, x, y);
}
export const stripes = (a: string, b: string) => canvasTex(64, 64, (g) => {
  g.fillStyle = a; g.fillRect(0, 0, 64, 64); g.fillStyle = b;
  for (let i = -2; i <= 4; i++) { g.beginPath(); g.moveTo(i * 32, 0); g.lineTo(i * 32 + 16, 0); g.lineTo(i * 32 + 16 - 64, 64); g.lineTo(i * 32 - 64, 64); g.closePath(); g.fill(); }
}, true);

/** 区域吊牌：左边色条 + 中文名 + 英文名，宽度跟字走 */
export function roomSignTex(zh: string, en: string, color: string) {
  const H = 160, tab = 46, pad = 26;
  const zpx = fitPx(zh, 1000, 66, 700), epx = fitPx(en, 1000, 30);
  const tw = Math.max(textW(zh, zpx, 700), textW(en, epx));
  const W = Math.max(420, Math.ceil(tab + pad + tw + pad + 8));
  return {
    aspect: W / H,
    tex: canvasTex(W, H, (g) => {
      g.fillStyle = '#fbfbf8'; g.fillRect(0, 0, W, H);
      g.fillStyle = color; g.fillRect(0, 0, tab, H);
      g.fillStyle = '#d6dbd9'; g.fillRect(tab, H - 5, W - tab, 5);
      txt(g, zh, tab + pad, 80, zpx, '#1d2422', 700);
      txt(g, en, tab + pad, 132, epx, '#5b6662');
    }),
  };
}
/** 地贴：圆角色块 + 中英文 */
function plateTex(zh: string, en: string, bg: string, fg: string) {
  return canvasTex(512, 160, (g) => {
    rr(g, 4, 4, 504, 152, 22); g.fillStyle = bg; g.fill();
    g.lineWidth = 6; g.strokeStyle = fg; rr(g, 14, 14, 484, 132, 14); g.stroke();
    txt(g, zh, 256, 86, 62, fg, 700, 'center', 440);
    txt(g, en, 256, 128, 28, fg, 500, 'center', 440);
  });
}
function exitTex() {
  return canvasTex(256, 112, (g) => {
    g.fillStyle = VM.exit; g.fillRect(0, 0, 256, 112);
    g.strokeStyle = '#fff'; g.fillStyle = '#fff'; g.lineCap = 'round'; g.lineJoin = 'round';
    g.lineWidth = 5; g.strokeRect(14, 14, 50, 84);                                        // 门
    g.beginPath(); g.arc(40, 30, 7, 0, Math.PI * 2); g.fill();                           // 跑动的人
    g.lineWidth = 8; g.beginPath(); g.moveTo(38, 40); g.lineTo(32, 64); g.lineTo(44, 80); g.lineTo(40, 94); g.stroke();
    g.beginPath(); g.moveTo(32, 64); g.lineTo(20, 82); g.stroke();
    g.beginPath(); g.moveTo(38, 44); g.lineTo(52, 54); g.moveTo(37, 46); g.lineTo(24, 54); g.stroke();
    txt(g, '安全出口', 162, 54, 38, '#fff', 700, 'center', 170);
    txt(g, 'EXIT', 162, 94, 32, '#fff', 700, 'center', 170);
  });
}
type SignKind = 'elec' | 'fire' | 'mag' | 'esd' | 'clean';
const SIGN_TXT: Record<SignKind, [string, string]> = {
  elec: ['当心触电', 'Danger: electricity'], fire: ['禁止烟火', 'No naked flames'], mag: ['当心磁场', 'Caution: magnetic field'],
  esd: ['防静电区', 'ESD protected area'], clean: ['洁净区 更衣风淋', 'Gown up · air shower'],
};
/** 安全标志（竖版：上图形、下中英文字） */
function safetyTex(k: SignKind) {
  return canvasTex(200, 260, (g) => {
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, 200, 260);
    g.strokeStyle = '#c9cfcd'; g.lineWidth = 4; g.strokeRect(2, 2, 196, 256);
    const cx = 100, cy = 98;
    g.lineJoin = 'round'; g.lineCap = 'round';
    if (k === 'fire' || k === 'clean') {
      if (k === 'fire') {
        g.fillStyle = VM.black;                                                          // 火焰
        g.beginPath(); g.moveTo(cx, cy - 46); g.bezierCurveTo(cx + 30, cy - 10, cx + 34, cy + 22, cx, cy + 40); g.bezierCurveTo(cx - 34, cy + 22, cx - 26, cy - 4, cx - 8, cy - 18);
        g.bezierCurveTo(cx - 8, cy - 4, cx - 2, cy + 2, cx + 2, cy + 6); g.bezierCurveTo(cx + 6, cy - 14, cx + 4, cy - 30, cx, cy - 46); g.fill();
        g.strokeStyle = VM.red; g.lineWidth = 16; g.beginPath(); g.arc(cx, cy, 70, 0, Math.PI * 2); g.stroke();
        g.beginPath(); g.moveTo(cx - 49, cy - 49); g.lineTo(cx + 49, cy + 49); g.stroke();
      } else {
        g.fillStyle = VM.mand; g.beginPath(); g.arc(cx, cy, 76, 0, Math.PI * 2); g.fill();   // 洁净服人形
        g.fillStyle = '#fff'; g.beginPath(); g.arc(cx, cy - 34, 15, 0, Math.PI * 2); g.fill();
        rr(g, cx - 28, cy - 14, 56, 60, 14); g.fill();
        g.fillRect(cx - 22, cy + 40, 16, 22); g.fillRect(cx + 6, cy + 40, 16, 22);
      }
    } else {
      g.fillStyle = VM.yellow; g.strokeStyle = VM.black; g.lineWidth = 10;               // 警告三角
      g.beginPath(); g.moveTo(cx, cy - 72); g.lineTo(cx + 82, cy + 64); g.lineTo(cx - 82, cy + 64); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = VM.black;
      if (k === 'elec') { g.beginPath(); g.moveTo(cx + 10, cy - 38); g.lineTo(cx - 20, cy + 10); g.lineTo(cx - 2, cy + 10); g.lineTo(cx - 12, cy + 48); g.lineTo(cx + 22, cy - 2); g.lineTo(cx + 4, cy - 2); g.closePath(); g.fill(); }
      else if (k === 'mag') { g.strokeStyle = VM.black; g.lineWidth = 14; g.lineCap = 'butt'; g.beginPath(); g.arc(cx, cy + 4, 22, 0, Math.PI); g.stroke(); g.beginPath(); g.moveTo(cx - 22, cy + 4); g.lineTo(cx - 22, cy - 26); g.moveTo(cx + 22, cy + 4); g.lineTo(cx + 22, cy - 26); g.stroke(); }
      else txt(g, 'ESD', cx, cy + 40, 40, VM.black, 700, 'center');
    }
    const [zh, en] = SIGN_TXT[k];
    txt(g, zh, 100, 214, 30, VM.black, 700, 'center', 184);
    txt(g, en, 100, 244, 17, '#3a4046', 500, 'center', 184);
  });
}
function machinePlateTex(id: string, kind: string, future: boolean) {
  return canvasTex(256, 112, (g) => {
    g.fillStyle = future ? '#6b7680' : '#1f3b57'; g.fillRect(0, 0, 256, 112);
    g.fillStyle = future ? '#c9cfd3' : VM.yellow; g.fillRect(0, 0, 256, 10);
    txt(g, id, 128, 66, 50, '#fff', 700, 'center');
    txt(g, future ? kind.replace('未来增量', '预留') + ' · Reserved' : kind, 128, 98, 22, '#dce6ee', 500, 'center', 236);
  });
}
const LINE_EN = (n: string) => n.replace(/^线(\d+)$/, 'Line $1').replace(/^包装台(\d+)$/, 'Packing bench $1');
/** 产线生产管理板（逐时计划 / 实际，手填）：底板一张贴图，标题条另贴 */
let boardTpl: THREE.CanvasTexture | null = null;
function lineBoardTex() {
  return boardTpl ??= canvasTex(600, 400, (g) => {
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, 600, 400);
    g.fillStyle = VM.mand; g.fillRect(0, 0, 600, 60);
    const cols: Array<[string, string, number]> = [['时段', 'Hour', 92], ['计划', 'Plan', 84], ['实际', 'Actual', 84], ['差异', 'Gap', 76], ['异常 / 对策', 'Issue · action', 264]];
    const hours = ['08–09', '09–10', '10–11', '11–12', '13–14', '14–15', '15–16', '16–17'];
    const y0 = 70, rh = 30;
    g.fillStyle = '#e8eef6'; g.fillRect(0, y0, 600, 40);
    let x = 0;
    for (const [zh, en, w] of cols) { txt(g, zh, x + 8, y0 + 18, 16, '#1d2422', 700); txt(g, en, x + 8, y0 + 35, 12, '#5b6662'); x += w; }
    g.strokeStyle = '#9aa5ad'; g.lineWidth = 1.5;
    for (let i = 0; i <= hours.length; i++) { const y = y0 + 40 + i * rh; g.beginPath(); g.moveTo(0, y); g.lineTo(600, y); g.stroke(); }
    x = 0; for (const [, , w] of cols) { x += w; if (x < 600) { g.beginPath(); g.moveTo(x, y0); g.lineTo(x, y0 + 40 + hours.length * rh); g.stroke(); } }
    hours.forEach((h, i) => txt(g, h, 8, y0 + 40 + i * rh + 21, 15, '#3a4046', 500));
    const yb = y0 + 40 + hours.length * rh + 26;
    txt(g, '首件 First-off ☐    巡检 Patrol ☐    5S ☐    当班 Shift ____', 10, yb, 15, '#3a4046', 500, 'left', 580);
  });
}
function lineTitleTex(n: string) {
  return canvasTex(600, 60, (g) => {
    g.fillStyle = VM.mand; g.fillRect(0, 0, 600, 60);
    txt(g, `${n} · 生产管理板`, 14, 40, 30, '#fff', 700, 'left', 330);
    txt(g, `${LINE_EN(n)} · production board`, 586, 38, 18, '#d8e4f4', 500, 'right', 250);
  });
}
/** 12-02 产线标识牌：蓝底白字，左边线名（中英），右边长 × 宽（线体本身，不含天车接料台）；宽长比 3.2 */
const mfmt = (v: number) => (Math.abs(v * 10 - Math.round(v * 10)) < 1e-6 ? v.toFixed(1) : v.toFixed(2));
function lineSignTex(n: string, len: number, wid: number) {
  return canvasTex(768, 240, (g) => {
    rr(g, 4, 4, 760, 232, 20); g.fillStyle = VM.mand; g.fill();
    g.lineWidth = 6; g.strokeStyle = '#ffffff'; rr(g, 16, 16, 736, 208, 12); g.stroke();
    g.fillStyle = 'rgba(255,255,255,0.55)'; g.fillRect(286, 44, 4, 152);
    txt(g, n, 150, 134, 92, '#ffffff', 700, 'center', 236);
    txt(g, LINE_EN(n), 150, 186, 30, '#d8e4f4', 500, 'center', 236);
    txt(g, `长 ${mfmt(len)} m × 宽 ${mfmt(wid)} m`, 520, 118, 46, '#ffffff', 700, 'center', 440);
    txt(g, `L ${mfmt(len)} m × W ${mfmt(wid)} m`, 520, 172, 32, '#d8e4f4', 500, 'center', 440);
  });
}
/** 26栋1F 注塑生产状态电子看板（示意）：机台状态按布局（现有 / 新增 = 在用，未来增量 = 预留位） */
function injectionBoardTex(cells: Array<{ id: string; kind: string; status?: string }>) {
  return canvasTex(1024, 600, (g) => {
    g.fillStyle = '#0f1a24'; g.fillRect(0, 0, 1024, 600);
    txt(g, '注塑车间 · 生产状态看板', 28, 56, 38, '#ffffff', 700);
    txt(g, 'Molding hall · machine status', 28, 88, 20, '#8fa3b5');
    g.fillStyle = '#f08a24'; rr(g, 860, 30, 140, 36, 8); g.fill(); txt(g, '示意 MOCK-UP', 930, 55, 17, '#1d2422', 700, 'center');
    const kpi: Array<[string, string]> = [['计划', 'Plan'], ['实际', 'Output'], ['达成率', 'Attainment'], ['良率', 'Yield'], ['OEE', 'OEE']];
    kpi.forEach(([zh, en], i) => {
      const x = 28 + i * 196;
      g.fillStyle = '#1b2a38'; rr(g, x, 108, 180, 92, 8); g.fill();
      txt(g, `${zh} ${en === zh ? '' : en}`, x + 12, 134, 16, '#8fa3b5', 500);
      txt(g, '—', x + 12, 184, 40, '#ffffff', 700);
    });
    const rows: Array<[string, string, typeof cells]> = [['东排', 'East row', cells.filter((c) => c.id.startsWith('A'))], ['中排', 'Middle row', cells.filter((c) => c.id.startsWith('B'))]];
    rows.forEach(([zh, en, list], r) => {
      const y = 228 + r * 168;
      txt(g, `${zh} ${en}`, 28, y + 4, 16, '#8fa3b5', 500);
      const tw = (1024 - 56 - 10 * 8) / 11;
      list.forEach((c, i) => {
        const x = 28 + i * (tw + 8), fut = c.status === '未来增量';
        g.fillStyle = fut ? '#3a4550' : '#1f9d55'; rr(g, x, y + 14, tw, 128, 8); g.fill();
        txt(g, c.id, x + tw / 2, y + 52, 26, '#ffffff', 700, 'center');
        txt(g, (c.kind.match(/\d+T/) || [''])[0], x + tw / 2, y + 82, 18, '#e6f2ea', 500, 'center');
        txt(g, fut ? '预留' : '运行', x + tw / 2, y + 110, 17, '#ffffff', 700, 'center');
        txt(g, fut ? 'RESERVED' : 'RUN', x + tw / 2, y + 130, 12, '#d0e2d8', 500, 'center');
      });
    });
    const lg: Array<[string, string]> = [['#1f9d55', '运行 Running'], [VM.yellow, '待料 / 换模 Waiting · mould change'], [VM.red, '停机 / 品质异常 Stopped · quality'], ['#3a4550', '预留机位 Reserved']];
    let x = 28;
    for (const [c, s] of lg) { g.fillStyle = c; g.fillRect(x, 572, 16, 16); txt(g, s, x + 22, 586, 15, '#c4d0db', 500); x += 22 + textW(s, 15, 500) + 26; }
  });
}
const CAT_EN: Record<string, string> = { '五金 / 半成品': 'Hardware / WIP', 电子仓: 'Electronics', 线材: 'Cables', 硅胶: 'Silicone', 塑胶: 'Plastics', 包材: 'Packaging', 成品: 'Finished goods' };
/** 28栋1F 库区看板：货架分区（颜色、箱位数，取自布局）+ 当日数据栏（示意，空着） */
function warehouseBoardTex(cats: Array<{ name: string; color: string; slots: number }>, slots: number, pallets: number) {
  return canvasTex(1024, 600, (g) => {
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, 1024, 600);
    g.fillStyle = VM.teal; g.fillRect(0, 0, 1024, 96);
    txt(g, '智能仓储 · 库区看板', 28, 56, 38, '#ffffff', 700);
    txt(g, 'Warehouse zone board', 28, 84, 20, '#d4efea');
    txt(g, `${slots.toLocaleString('en-US')} 箱位 bins · ${pallets} 托位 pallet positions`, 996, 60, 22, '#ffffff', 700, 'right', 520);
    txt(g, '货架分区 Rack zones', 28, 136, 20, '#1d2422', 700);
    cats.forEach((c, i) => {
      const y = 152 + i * 52;
      g.fillStyle = c.color; rr(g, 28, y, 44, 40, 6); g.fill();
      txt(g, c.name, 86, y + 28, 24, '#1d2422', 700, 'left', 220);
      txt(g, CAT_EN[c.name] ?? '', 310, y + 28, 18, '#5b6662', 500, 'left', 170);
      txt(g, `${c.slots.toLocaleString('en-US')}`, 520, y + 28, 24, '#1d2422', 700, 'right');
    });
    const kpi: Array<[string, string]> = [['今日入库', 'In today'], ['今日出库', 'Out today'], ['待检 IQC', 'Awaiting IQC'], ['不合格', 'Nonconforming'], ['盘点差异', 'Count variance'], ['库容利用率', 'Utilisation']];
    kpi.forEach(([zh, en], i) => {
      const x = 572 + (i % 2) * 222, y = 120 + Math.floor(i / 2) * 120;
      g.fillStyle = '#eef3f2'; rr(g, x, y, 206, 104, 8); g.fill();
      txt(g, zh, x + 14, y + 30, 20, '#1d2422', 700); txt(g, en, x + 14, y + 52, 14, '#5b6662');
      txt(g, '—', x + 14, y + 92, 34, VM.teal, 700);
    });
    g.fillStyle = '#eef3f2'; g.fillRect(0, 540, 1024, 60);
    txt(g, '先进先出 FIFO · 账物一致 Book = stock · 不合格品隔离 NC segregated · 示意 Mock-up', 512, 578, 19, '#3a4046', 500, 'center', 980);
  });
}

// ---------------------------------------------------------------- 车间门目视化（12-02）：贴图按 布局规划/车间门目视化模板 的示意内容画（简化）
interface DVM {
  id: string; fk: string; k: 'S' | 'P' | 'F' | 'X'; tpl: string; door: string; type: string; zh: string; en: string;
  c?: number[]; n: number[]; w?: number; z0?: number; z1?: number; booth?: boolean; sub?: string[]; rect?: number[];
}
const DOOR_ITEMS = (DOORVM as unknown as { items: DVM[] }).items;
function doorLedTex(d: DVM) {
  const [W, H] = d.tpl === 'S1-4' ? [512, 128] : d.tpl === 'S1-9' ? [1152, 128] : d.tpl === 'S3-9' ? [720, 80] : [768, 128];
  return canvasTex(W, H, (g) => {
    g.fillStyle = '#0b1620'; g.fillRect(0, 0, W, H);
    const m = H < 100 ? 4 : 6, ic = H - 2 * m, st = d.tpl === 'S1-4' ? 150 : 170, nx = m + ic + 12, nw = W - m - st - 10 - nx;
    g.fillStyle = VM.teal; rr(g, m + 4, m + 4, ic - 8, ic - 8, 8); g.fill();
    txt(g, d.fk.slice(3), m + ic / 2, m + ic * 0.64, ic * 0.42, '#fff', 700, 'center');
    const [l1, l2] = d.type === 'A' ? [d.sub![0], d.sub![1]]
      : d.tpl === 'S1-9' ? ['卷帘门 · 叉车出入', 'ROLLER DOOR · FORKLIFTS']
      : [d.zh, d.sub?.[0] ? `${d.sub[0]} · ${d.sub[1]}` : d.en.toUpperCase()];
    txt(g, l1, nx + 4, m + ic * 0.56, ic * 0.46, '#fff', 700, 'left', nw - 8);
    txt(g, l2, nx + 4, m + ic * 0.92, ic * 0.2, '#9fb4c6', 700, 'left', nw - 8);
    const fork = d.type === 'D', sx = W - m - st, fg = fork ? VM.black : '#fff';
    g.fillStyle = fork ? VM.yellow : '#1f9d55'; rr(g, sx + 4, m + 4, st - 8, ic - 8, 6); g.fill();
    txt(g, fork ? '注意叉车' : '生产中', sx + st / 2, m + ic * 0.56, ic * 0.36, fg, 700, 'center', st - 16);
    txt(g, fork ? 'FORKLIFTS' : 'RUNNING', sx + st / 2, m + ic * 0.86, ic * 0.16, fg, 700, 'center', st - 16);
  });
}
function doorLcdTex(d: DVM) {
  return canvasTex(540, 960, (g) => {
    g.fillStyle = '#f4f6f5'; g.fillRect(0, 0, 540, 960);
    g.fillStyle = '#12324f'; g.fillRect(0, 0, 540, 150);
    g.fillStyle = VM.teal; rr(g, 24, 30, 160, 34, 6); g.fill();
    txt(g, `${d.fk.replace('-', '栋 ')} · ${d.door}`, 104, 54, 18, '#fff', 700, 'center', 150);
    txt(g, d.zh, 24, 108, 42, '#fff', 700, 'left', 492);
    txt(g, d.en.toUpperCase(), 24, 136, 18, '#a9c3da', 700, 'left', 492);
    g.fillStyle = '#1f9d55'; g.fillRect(0, 150, 540, 110);
    txt(g, '生产中', 24, 212, 52, '#fff', 700); txt(g, 'RUNNING', 200, 212, 26, '#e6f4ea', 700);
    txt(g, '产品 Product ____   批号 Lot ____', 24, 244, 18, '#fff', 400, 'left', 492);
    txt(g, '进入要求 Entry requirements', 24, 300, 20, '#1d2422', 700);
    for (let i = 0; i < 6; i++) {
      const cx = 106 + (i % 3) * 164, cy = 370 + Math.floor(i / 3) * 140;
      g.fillStyle = VM.mand; g.beginPath(); g.arc(cx, cy, 44, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#c9d2cf'; g.fillRect(cx - 50, cy + 56, 100, 10);
    }
    const clean = d.type === 'A' || d.type === 'B';
    const tiles = clean ? [['温度 Temp', '— ℃'], ['湿度 RH', '— %'], ['压差 ΔP', '— Pa'], ['洁净级别 Class', '待定']] : [['计划 Plan', '—'], ['实际 Actual', '—'], ['达成率', '— %'], ['良率 Yield', '— %']];
    tiles.forEach(([a, b], i) => {
      const x = 24 + (i % 2) * 252, y = 640 + Math.floor(i / 2) * 100;
      g.fillStyle = '#fff'; rr(g, x, y, 240, 90, 8); g.fill(); g.strokeStyle = '#c9d2cf'; g.lineWidth = 2; g.stroke();
      txt(g, a, x + 12, y + 28, 16, '#5b6662', 700, 'left', 216); txt(g, b, x + 12, y + 74, 34, '#12324f', 700, 'left', 216);
    });
    g.fillStyle = '#d7dedb'; rr(g, 24, 855, 60, 76, 4); g.fill();
    txt(g, '负责人 Owner ____', 100, 884, 17, '#1d2422', 700); txt(g, '电话 Tel ____', 100, 914, 15, '#3a4046');
  });
}
const PRINT_MM: Record<string, [number, number]> = { P1: [420, 594], P3: [297, 210], P4: [594, 841], P5: [200, 300], P6: [420, 297], P7: [600, 800], P8: [1200, 400] };
function doorPrintTex(d: DVM) {
  const [mw, mh] = PRINT_MM[d.tpl], k = 520 / Math.max(mw, mh), W = Math.round(mw * k), H = Math.round(mh * k);
  return canvasTex(W, H, (g) => {
    g.fillStyle = '#fff'; g.fillRect(0, 0, W, H);
    const band = (c: string, h: number, zh: string, en: string, fg = '#fff') => {
      g.fillStyle = c; g.fillRect(0, 0, W, h);
      txt(g, zh, W * 0.06, h * 0.58, h * 0.36, fg, 700, 'left', W * 0.6); txt(g, en, W * 0.06, h * 0.86, h * 0.15, fg, 700, 'left', W * 0.88);
    };
    const dot = (cx: number, cy: number, r: number, c: string, ring = false) => {
      g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2);
      if (ring) { g.strokeStyle = c; g.lineWidth = r * 0.24; g.stroke(); g.beginPath(); g.moveTo(cx - r * 0.7, cy - r * 0.7); g.lineTo(cx + r * 0.7, cy + r * 0.7); g.stroke(); }
      else { g.fillStyle = c; g.fill(); }
    };
    const lines = (x: number, y: number, w: number, n: number, gap: number) => { g.fillStyle = '#c9d2cf'; for (let i = 0; i < n; i++) g.fillRect(x, y + i * gap, w * (i % 2 ? 0.7 : 0.9), gap * 0.3); };
    if (d.tpl === 'P1') {
      band('#12324f', H * 0.19, '进入须知', `ENTRY RULES · ${d.zh}`);
      for (let i = 0; i < 6; i++) dot(W * (0.2 + (i % 3) * 0.3), H * (0.3 + Math.floor(i / 3) * 0.15), W * 0.075, VM.mand);
      for (let i = 0; i < 3; i++) dot(W * (0.2 + i * 0.3), H * 0.65, W * 0.07, VM.red, true);
      lines(W * 0.08, H * 0.79, W * 0.84, 3, H * 0.04);
    } else if (d.tpl === 'P3') {
      band(VM.teal, H * 0.2, '区域责任卡', 'AREA OWNER');
      g.fillStyle = '#d7dedb'; g.fillRect(W * 0.06, H * 0.27, W * 0.2, H * 0.4); lines(W * 0.32, H * 0.32, W * 0.6, 4, H * 0.09);
    } else if (d.tpl === 'P4') {
      band('#12324f', H * 0.15, '更衣流程', 'GOWNING PROCEDURE');
      for (let i = 0; i < 8; i++) {
        const x = W * (0.05 + (i % 2) * 0.47), y = H * (0.18 + Math.floor(i / 2) * 0.195);
        g.fillStyle = '#eef1f0'; g.fillRect(x, y, W * 0.43, H * 0.18); g.fillStyle = '#d7dedb'; g.fillRect(x + W * 0.08, y + H * 0.015, W * 0.33, H * 0.11);
        dot(x + W * 0.04, y + H * 0.03, W * 0.025, VM.mand);
      }
    } else if (d.tpl === 'P5') {
      band('#12324f', H * 0.16, '风淋', 'AIR SHOWER');
      for (let i = 0; i < 4; i++) { dot(W * 0.14, H * (0.27 + i * 0.16), W * 0.06, VM.mand); lines(W * 0.26, H * (0.25 + i * 0.16), W * 0.66, 2, H * 0.035); }
    } else if (d.tpl === 'P6') {
      g.fillStyle = VM.exit; g.fillRect(0, 0, W, H * 0.5);
      txt(g, '紧急出口', W * 0.34, H * 0.27, H * 0.15, '#fff', 700, 'left', W * 0.62); txt(g, 'EMERGENCY EXIT', W * 0.34, H * 0.4, H * 0.07, '#fff', 700, 'left', W * 0.62);
      g.strokeStyle = '#fff'; g.lineWidth = 4; g.strokeRect(W * 0.05, H * 0.07, H * 0.36, H * 0.36);
      dot(W * 0.15, H * 0.75, H * 0.15, VM.red, true);
      txt(g, '非紧急情况禁止由此进入洁净区', W * 0.32, H * 0.76, H * 0.065, VM.red, 700, 'left', W * 0.64);
      txt(g, 'NO ENTRY TO THE CLEANROOM', W * 0.32, H * 0.86, H * 0.04, '#3a4046', 700, 'left', W * 0.64);
    } else if (d.tpl === 'P7') {
      band(VM.yellow, H * 0.19, '注意安全', 'CAUTION', VM.black);
      for (let i = 0; i < 4; i++) {
        const cx = W * (0.27 + (i % 2) * 0.46), cy = H * (0.36 + Math.floor(i / 2) * 0.32), r = W * 0.13;
        if (i === 1) { g.fillStyle = VM.yellow; g.strokeStyle = VM.black; g.lineWidth = 6; g.beginPath(); g.moveTo(cx, cy - r); g.lineTo(cx + r, cy + r * 0.8); g.lineTo(cx - r, cy + r * 0.8); g.closePath(); g.fill(); g.stroke(); }
        else if (i === 3) dot(cx, cy, r, VM.mand);
        else { dot(cx, cy, r, VM.red, i === 2); if (i === 0) { g.strokeStyle = VM.red; g.lineWidth = r * 0.22; g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.stroke(); txt(g, '5', cx, cy + r * 0.35, r, VM.black, 700, 'center'); } }
        g.fillStyle = '#c9d2cf'; g.fillRect(cx - r, cy + r * 1.1, r * 2, H * 0.02);
      }
    } else if (d.tpl === 'P8') {
      g.fillStyle = '#12324f'; g.fillRect(0, 0, W, H);
      g.fillStyle = '#1d4a72'; rr(g, W * 0.04, H * 0.12, W * 0.2, H * 0.76, 8); g.fill(); txt(g, 'LOGO', W * 0.14, H * 0.56, H * 0.14, '#fff', 700, 'center');
      txt(g, `${d.zh} · 卸货口`, W * 0.29, H * 0.5, H * 0.26, '#fff', 700, 'left', W * 0.66);
      txt(g, 'INJECTION MOLDING · LOADING DOCK', W * 0.29, H * 0.8, H * 0.09, '#a9c3da', 700, 'left', W * 0.44);
      g.fillStyle = VM.yellow; rr(g, W * 0.77, H * 0.64, W * 0.19, H * 0.24, 6); g.fill(); txt(g, '26-1F D1', W * 0.865, H * 0.82, H * 0.12, VM.black, 700, 'center', W * 0.17);
    }
  });
}

// ---------------------------------------------------------------- 材质（各层共用）
type Mats = ReturnType<typeof makeMats>;
let MATS: Mats | null = null;
function makeMats() {
  const flat = (c: string) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.72, side: THREE.DoubleSide });
  const flatTex = (t: THREE.Texture) => new THREE.MeshStandardMaterial({ map: t, roughness: 0.72, side: THREE.DoubleSide });
  const haz = stripes(VM.yellow, VM.black), fire = stripes('#ffffff', VM.red);
  const solid = (c: string, o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.55, ...o });
  // 安灯：不亮的一节是暗色罩子，亮的那节发光（[灭, 亮]）
  const lamp = (c: string) => [solid('#' + new THREE.Color(c).multiplyScalar(0.22).getHexString(), { roughness: 0.35 }), solid(c, { emissive: c, emissiveIntensity: 2.2 })] as const;
  return {
    yellow: flat(VM.yellow), white: flat(VM.white), green: flat(VM.green), red: flat(VM.red), orange: flat(VM.orange), exit: flat(VM.exit), mat: flat('#b9d6ec'),
    hazTape: flatTex(haz), hazZone: flatTex(haz), fire: flatTex(fire),
    frame: solid('#3a4046', { metalness: 0.3 }), wire: solid('#8a9198', { metalness: 0.5 }), steel: solid('#9aa3a8', { metalness: 0.5 }),
    ext: solid('#c8282c', { roughness: 0.35 }), cap: solid('#1f2326'),
    lampG: lamp('#22c55e'), lampY: lamp('#facc15'), lampR: lamp('#ef4444'),
  };
}
const H_FLAT = 0.016;            // 地面标线离楼面高度：盖在分区地面色、模型自带细线上面；1F 的 AMR 车道线（0.03）还在它上面

/** 地面平片（按材质合并）：UV 用世界坐标 / 周期，斑马纹、斜纹跨段连续 */
export class Flat {
  private m = new Map<THREE.Material, { p: number[]; per: number }>();
  poly(mat: THREE.Material, pts: P2[], per = 1, h = H_FLAT) {
    let e = this.m.get(mat);
    if (!e) { e = { p: [], per }; this.m.set(mat, e); }
    for (let i = 1; i + 1 < pts.length; i++) for (const q of [pts[0], pts[i], pts[i + 1]]) e.p.push(q[0], h, -q[1]);
  }
  rect(mat: THREE.Material, x0: number, y0: number, x1: number, y1: number, per = 1, h = H_FLAT) {
    if (x1 - x0 < 1e-3 || y1 - y0 < 1e-3) return;
    this.poly(mat, [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], per, h);
  }
  flush(parent: THREE.Object3D) {
    for (const [mat, e] of this.m) {
      const pos = new Float32Array(e.p), n = pos.length / 3, nor = new Float32Array(n * 3), uv = new Float32Array(n * 2);
      for (let i = 0; i < n; i++) { nor[i * 3 + 1] = 1; uv[i * 2] = pos[i * 3] / e.per; uv[i * 2 + 1] = -pos[i * 3 + 2] / e.per; }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
      const me = new THREE.Mesh(g, mat); me.receiveShadow = true; me.name = '目视化_地面';
      parent.add(me);
    }
    this.m.clear();
  }
}
/** 立体小件（按材质合并）：盒子、圆柱，世界坐标 */
export class Solid {
  private m = new Map<THREE.Material, THREE.BufferGeometry[]>();
  private add(mat: THREE.Material, g: THREE.BufferGeometry) { if (!this.m.has(mat)) this.m.set(mat, []); this.m.get(mat)!.push(g); }
  box(mat: THREE.Material, x0: number, y0: number, z0: number, x1: number, y1: number, z1: number) {
    const g = new THREE.BoxGeometry(Math.max(0.004, x1 - x0), Math.max(0.004, z1 - z0), Math.max(0.004, y1 - y0));
    g.translate((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2); this.add(mat, g);
  }
  cyl(mat: THREE.Material, x: number, y: number, z0: number, z1: number, r: number, seg = 14) {
    const g = new THREE.CylinderGeometry(r, r, z1 - z0, seg); g.translate(x, (z0 + z1) / 2, -y); this.add(mat, g);
  }
  flush(parent: THREE.Object3D) {
    for (const [mat, arr] of this.m) {
      const me = new THREE.Mesh(mergeGeometries(arr), mat); me.castShadow = true; me.receiveShadow = true; me.name = '目视化_件';
      parent.add(me); arr.forEach((g) => g.dispose());
    }
    this.m.clear();
  }
}
export const signMat = (t: THREE.Texture, glow = 0.28) => new THREE.MeshStandardMaterial({ map: t, roughness: 0.6, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: glow });
/** 竖直贴图面：在 (x, y) 处、中心高 h、朝世界方向 (nx, ny)（只用东南西北） */
export function face(parent: THREE.Object3D, mat: THREE.Material, x: number, y: number, h: number, w: number, hh: number, nx: number, ny: number) {
  const me = new THREE.Mesh(new THREE.PlaneGeometry(w, hh), mat);
  me.position.set(x, h, -y); me.rotation.y = Math.atan2(nx, -ny); me.name = '目视化_牌';
  parent.add(me);
  return me;
}

// ---------------------------------------------------------------- 几何小工具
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
  return segs.filter(([s0, s1]) => s1 - s0 > 0.15);
}
const inR = (x: number, y: number, q: number[], e = 0) => x >= q[0] - e && x <= q[2] + e && y >= q[1] - e && y <= q[3] + e;
const hit = (p: number[], q: number[], e = 0) => p[0] < q[2] + e && q[0] < p[2] + e && p[1] < q[3] + e && q[1] < p[3] + e;
const biggest = (rs: number[][]) => rs.reduce((a, b) => ((b[2] - b[0]) * (b[3] - b[1]) > (a[2] - a[0]) * (a[3] - a[1]) ? b : a));
function segDist(x: number, y: number, a: P2, b: P2) {
  const dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy;
  const t = l2 ? Math.max(0, Math.min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / l2)) : 0;
  return Math.hypot(x - a[0] - t * dx, y - a[1] - t * dy);
}
/** 门段 s 在矩形 q 的哪条边上：返回朝外的法向（不在边上返回 null） */
function doorOut(s: number[], q: number[], e = 0.3): P2 | null {
  const mx = (s[0] + s[2]) / 2, my = (s[1] + s[3]) / 2;
  if (!inR(mx, my, q, e)) return null;
  const hz = Math.abs(s[1] - s[3]) < 0.02;
  if (hz) { if (Math.abs(my - q[1]) < e) return [0, -1]; if (Math.abs(my - q[3]) < e) return [0, 1]; }
  else { if (Math.abs(mx - q[0]) < e) return [-1, 0]; if (Math.abs(mx - q[2]) < e) return [1, 0]; }
  return null;
}

/** 疏散：0.5 m 栅格上从安全出口灌距离（8 邻域 Dijkstra），返回查距离的函数 */
function evacField(walk: number[][], exits: P2[], inner: number[], block: number[][] = []) {
  const C = 0.5, [x0, y0, x1, y1] = inner;
  const nx = Math.ceil((x1 - x0) / C), ny = Math.ceil((y1 - y0) / C), N = nx * ny;
  const ok = new Uint8Array(N), dist = new Float64Array(N).fill(Infinity);   // 要 64 位：32 位存进去会舍入，出堆时 d > dist 就把这一格跳过、灌不下去
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const x = x0 + (i + 0.5) * C, y = y0 + (j + 0.5) * C;
    if (walk.some((q) => inR(x, y, q, 0.05)) && !block.some((q) => inR(x, y, q, 0.15))) ok[j * nx + i] = 1;
  }
  const hp: Array<[number, number]> = [];
  const push = (d: number, c: number) => {
    hp.push([d, c]); let k = hp.length - 1;
    while (k > 0) { const p = (k - 1) >> 1; if (hp[p][0] <= hp[k][0]) break; [hp[p], hp[k]] = [hp[k], hp[p]]; k = p; }
  };
  const pop = () => {
    const top = hp[0], last = hp.pop()!;
    if (hp.length) {
      hp[0] = last; let k = 0;
      for (;;) { const l = 2 * k + 1, r = l + 1; let m = k; if (l < hp.length && hp[l][0] < hp[m][0]) m = l; if (r < hp.length && hp[r][0] < hp[m][0]) m = r; if (m === k) break; [hp[m], hp[k]] = [hp[k], hp[m]]; k = m; }
    }
    return top;
  };
  for (const [ex, ey] of exits) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const c = j * nx + i; if (!ok[c]) continue;
    const d = Math.hypot(x0 + (i + 0.5) * C - ex, y0 + (j + 0.5) * C - ey);
    if (d <= 1.6 && d < dist[c]) { dist[c] = d; push(d, c); }
  }
  const NB: Array<[number, number, number]> = [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, Math.SQRT2], [1, -1, Math.SQRT2], [-1, 1, Math.SQRT2], [-1, -1, Math.SQRT2]];
  while (hp.length) {
    const [d, c] = pop(); if (d > dist[c]) continue;
    const i = c % nx, j = (c / nx) | 0;
    for (const [di, dj, w] of NB) {
      const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= nx || b >= ny) continue;
      const n = b * nx + a; if (!ok[n]) continue;
      const nd = d + w * C; if (nd < dist[n]) { dist[n] = nd; push(nd, n); }
    }
  }
  return (x: number, y: number) => {
    const i = Math.floor((x - x0) / C), j = Math.floor((y - y0) / C);
    return i < 0 || j < 0 || i >= nx || j >= ny ? Infinity : dist[j * nx + i];
  };
}

// ---------------------------------------------------------------- 主体
const ZONE: Array<[RegExp, 'red' | 'orange' | 'yellow' | 'green' | 'white']> = [
  [/不合格|退货/, 'red'], [/返工/, 'orange'], [/待检|FQC|待放行|收货/, 'yellow'], [/码垛|缠膜|出货装卸/, 'green'],
  [/暂放|备料|大件包材|模仓|预留自动化产线|模具保养/, 'white'],
];
const zoneOf = (n: string) => ZONE.find(([re]) => re.test(n))?.[1] ?? null;
function signColor(r: VRoom) {
  const z = zoneOf(r.name);
  if (z && z !== 'white') return VM[z];
  if (r.kind === 'lab' || /检验|实验|老化|验货/.test(r.name)) return VM.purple;
  if (/货架区|防静电房|成品仓|电池仓|化学品|收货|备料|包材|物料|样品|资料|治具|模具|模仓|工具|输送线|充电/.test(r.name) || r.kind === 'store') return VM.teal;
  if (['office', 'meeting', 'rest'].includes(r.kind) || /办公|会议|前厅|接待|培训|更衣|机房|洗手间|预留房间/.test(r.name)) return VM.grey;
  return VM.blue;                                     // 生产
}
const WALK = new Set(['walk', 'passage', 'corridor']);
const SPECIAL: Array<[RegExp, SignKind]> = [[/电房/, 'elec'], [/刷胶房|化学品|电池仓/, 'fire'], [/冲磁房/, 'mag'], [/防静电/, 'esd']];

export function buildVisual(s: VisSrc): VisObj {
  const M = (MATS ??= makeMats());
  const L = s.L as Layout & { SLOT_COUNT: number; FG_POS?: unknown[]; CAT_ZONES?: Array<{ name: string; color: string; slots: number }>; UNMANNED?: boolean };
  const root = new THREE.Group(); root.name = `目视化_${s.b}-${s.lv}`;
  const air = new THREE.Group(); root.add(air);
  const F = new Flat(), S = new Solid();
  const andons = new Map<string, Andon>();
  const counts: Record<string, number> = {};
  const cnt = (k: string, n = 1) => { counts[k] = (counts[k] ?? 0) + n; };
  const is1F = s.lv === '1F';
  const [ix0, iy0, ix1, iy1] = s.inner;
  const CEIL = is1F ? 4.5 : 3.9;                       // 吊杆上端：1F 梁底以上；楼上同天车（overhead.ts 的 CEIL）
  const nearRail = (x: number, y: number, d: number) => s.rails.some((pl) => pl.some((p, i) => i > 0 && segDist(x, y, pl[i - 1], p) < d));
  const dodge = (x: number, y: number, d: number): P2 => {
    if (!nearRail(x, y, d)) return [x, y];
    for (let r = 0.4; r <= 3.2; r += 0.2) for (let k = 0; k < 16; k++) {
      const a = (k / 16) * Math.PI * 2, px = x + Math.cos(a) * r, py = y + Math.sin(a) * r;
      if (!nearRail(px, py, d)) return [px, py];
    }
    return [x, y];
  };
  // 12-02 26栋1F 两排行车（L.CRANE26）：行车跨里（两条轨道外侧各让 0.2 m、轨道梁南北之间）不能从顶上吊东西下来——主梁 3.7–4.18 m 整跨扫过，
  // 葫芦、吊钩到 3.05 m。吊牌挪到跨外，机台号牌改装在机台上（立杆），电子看板挪到行车北头行程以外
  const cranes = is1F && s.b === '26' ? L.CRANE26?.cranes ?? [] : [];
  const inCrane = (x: number, y: number, hw = 0) => cranes.some((c) => x + hw > c.rails[0] - 0.2 && x - hw < c.rails[1] + 0.2 && y > c.runway[0] && y < c.runway[1]);
  // 吊牌落在行车跨里：挪到这个 y 上各台行车跨的两边（离跨 0.1 m）里离原位最近、又不在别的跨里、不出楼的那个位置；都不行就不挪
  // （12-02 加行车 3（模仓 / 保养那一间）以后，「挪到最东那台的东边」会挪出楼外，改成这样）
  const outCraneX = (x: number, y: number, hw: number) => {
    if (!inCrane(x, y, hw)) return x;
    const cand = cranes.filter((c) => y > c.runway[0] && y < c.runway[1]).flatMap((c) => [c.rails[0] - 0.3 - hw, c.rails[1] + 0.3 + hw])
      .filter((cx) => cx - hw > ix0 + 0.1 && cx + hw < ix1 - 0.1 && !inCrane(cx, y, hw));
    return cand.length ? cand.reduce((p, q) => (Math.abs(q - x) < Math.abs(p - x) ? q : p)) : x;
  };

  // ---- 门：楼上取装修图门洞，1F 取仓储系统布局里各房间的门（28栋 局部 → 世界）
  const doors: Array<{ id: string; s: number[]; t: string }> = [];
  if (s.vis) doors.push(...s.vis.doors);
  else if (s.b === '28') {
    const [ox, oy] = [L.WH.ox, L.WH.oy];
    for (const r of L.ROOMS28) for (const d of r.doors ?? []) doors.push({ id: r.name, s: [d[0] + ox, d[1] + oy, d[2] + ox, d[3] + oy], t: '' });
    const ch = L.CHEM28;
    if (ch?.outdoor && ch.out) doors.push({ id: '化学品仓', s: [ch.out[0] + ox, ch.door[1] + oy, ch.out[0] + ox, ch.door[3] + oy], t: '' });
  } else for (const r of L.ROOMS26) for (const d of r.doors ?? []) doors.push({ id: r.name, s: d, t: '' });
  const doorMid = doors.map((d) => [(d.s[0] + d.s[2]) / 2, (d.s[1] + d.s[3]) / 2] as P2);

  // ---- 通道（人行）、叉车通道、1F 28栋 可通行的开敞区
  const walkRects = s.rooms.filter((r) => WALK.has(r.kind) && !/叉车/.test(r.name)).flatMap((r) => r.rects);
  if (is1F && s.b === '26') for (const z of L.ZONES26) if (z.kind === 'corridor') walkRects.push(z.rect);
  const forkRects = s.rooms.filter((r) => /叉车通道/.test(r.name)).flatMap((r) => r.rects);
  const openRects = is1F && s.b === '28' ? s.rooms.filter((r) => r.kind === 'open' && !/输送线|充电/.test(r.name)).flatMap((r) => r.rects) : [];
  const onOuter = (hz: boolean, at: number) => (hz ? Math.abs(at - iy0) < 0.4 || Math.abs(at - iy1) < 0.4 : Math.abs(at - ix0) < 0.4 || Math.abs(at - ix1) < 0.4);
  /** 矩形组的边线：去掉贴外墙的、被组里其他矩形盖住的段；线中心在边内 inset 处 */
  const edgeLines = (rects: number[][], cutBy: number[][], mat: THREE.Material, w: number, inset: number, per = 1) => {
    for (const q of rects) {
      const edges: Array<[boolean, number, number, number, number]> = [[true, q[1], q[0], q[2], 1], [true, q[3], q[0], q[2], -1], [false, q[0], q[1], q[3], 1], [false, q[2], q[1], q[3], -1]];
      for (const [hz, at, a, b, dir] of edges) {
        if (onOuter(hz, at)) continue;
        const cuts: Array<[number, number]> = [];
        for (const o of cutBy) {
          if (o === q) continue;
          if (hz ? o[1] - 0.05 <= at && at <= o[3] + 0.05 : o[0] - 0.05 <= at && at <= o[2] + 0.05) cuts.push(hz ? [o[0], o[2]] : [o[1], o[3]]);
        }
        const c = at + dir * inset;
        for (const [s0, s1] of subtract(a, b, cuts)) {
          if (hz) F.rect(mat, s0, c - w / 2, s1, c + w / 2, per); else F.rect(mat, c - w / 2, s0, c + w / 2, s1, per);
        }
      }
    }
  };
  // 通道线：黄 100 mm，中心在边内 0.1 m（和楼上模型自带的走廊线 lx 7.1 / 8.9 重合）
  edgeLines(walkRects, [...walkRects, ...forkRects], M.yellow, 0.1, 0.1);
  cnt('aisle', walkRects.length);
  // 叉车通道：两边黄黑警示线 + 地贴
  edgeLines(forkRects, [...walkRects, ...forkRects], M.hazTape, 0.12, 0.1, 0.4);
  const decal = (t: THREE.Texture, cx: number, cy: number, w: number, h: number, rot: boolean, parent: THREE.Object3D = root) => {
    const me = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: 0.7, alphaTest: 0.5 }));
    me.rotation.set(-Math.PI / 2, rot ? Math.PI / 2 : 0, 0, 'YXZ');     // 平放，字头朝北；竖长的再转 90°，字头朝西
    me.position.set(cx, H_FLAT + 0.002, -cy); me.receiveShadow = true; me.name = '目视化_地贴';
    parent.add(me);
  };
  /** 在矩形里放一张地贴（3.2 : 1），放不下就不放；竖长的矩形字转 90° */
  const decalIn = (t: THREE.Texture, q: number[], maxW = 2.2) => {
    const w = q[2] - q[0], h = q[3] - q[1], rot = h > w * 1.3;
    const [a, b] = rot ? [h, w] : [w, h];
    let pw = Math.min(a - 0.4, maxW), ph = pw / 3.2;
    if (ph > b - 0.3) { ph = b - 0.3; pw = ph * 3.2; }
    if (pw < 0.7) return false;
    decal(t, (q[0] + q[2]) / 2, (q[1] + q[3]) / 2, pw, ph, rot);
    return true;
  };
  for (const q of forkRects) decalIn(plateTex('叉车通道', 'FORKLIFT LANE', VM.yellow, VM.black), q, 2.0);

  // ---- 品质分区、定置区：色框 + 地贴（白色定置区只画框）
  const zoneDecals = new Map<string, THREE.Texture>();
  for (const r of s.rooms) {
    if (r.kind === 'core' || r.kind === 'gap') continue;
    const z = zoneOf(r.name);
    if (!z) continue;
    const mat = M[z];
    const [w, inset] = z === 'white' ? [0.05, 0.08] : [0.08, 0.1];
    edgeLines(r.rects, r.rects, mat, w, inset);
    cnt('zone');
    if (z === 'white') continue;
    const fg = z === 'yellow' ? VM.black : '#ffffff';
    const key = `${r.name}|${z}`;
    const t = zoneDecals.get(key) ?? plateTex(r.name.replace(/\s*\/\s*/g, ' / '), r.name_en, VM[z], fg);
    zoneDecals.set(key, t);
    decalIn(t, biggest(r.rects), 2.0);
  }
  if (is1F && s.b === '26') for (const z of L.ZONES26) if (z.kind === 'exit') decalIn(plateTex('保持畅通 禁止堆放', 'KEEP CLEAR', VM.red, '#ffffff'), z.rect, 2.0);   // 卷帘门、装卸口净空（场景里已有红框）

  // ---- 货梯口：门外 1.2 m 黄黑斑马（禁止堆放）
  for (const lift of s.rooms.filter((r) => r.kind === 'core' && /货梯/.test(r.name))) {
    for (const d of doors) {
      const q = lift.rects[0], n = doorOut(d.s, q);
      if (!n) continue;
      const hz = n[0] === 0, a0 = hz ? Math.min(d.s[0], d.s[2]) - 0.3 : Math.min(d.s[1], d.s[3]) - 0.3, a1 = hz ? Math.max(d.s[0], d.s[2]) + 0.3 : Math.max(d.s[1], d.s[3]) + 0.3;
      const at = hz ? d.s[1] : d.s[0], b0 = at + (hz ? n[1] : n[0]) * 0.05, b1 = at + (hz ? n[1] : n[0]) * 1.25;
      if (hz) F.rect(M.hazZone, a0, Math.min(b0, b1), a1, Math.max(b0, b1), 0.8); else F.rect(M.hazZone, Math.min(b0, b1), a0, Math.max(b0, b1), a1, 0.8);
      cnt('lift');
    }
  }

  // ---- 安全出口：楼上 = 楼梯间的门；1F = 外墙门洞（AGV 连廊那两樘不算）
  const exits: Array<{ p: P2; n: P2; w: number; h: number; hz: boolean }> = [];
  if (!is1F) {
    for (const st of s.rooms.filter((r) => r.kind === 'core' && /楼梯/.test(r.name))) {
      for (const d of doors) {
        const n = doorOut(d.s, st.rects[0]);
        if (!n || /电梯门/.test(d.t)) continue;
        exits.push({ p: [(d.s[0] + d.s[2]) / 2, (d.s[1] + d.s[3]) / 2], n, w: Math.hypot(d.s[2] - d.s[0], d.s[3] - d.s[1]), h: 2.1, hz: n[0] === 0 });
      }
    }
  } else {
    const bd = L.buildings.find((x) => x.id.startsWith(s.b));
    const lk = L.LINK_RECTS[0];
    if (bd) for (const side of ['S', 'N', 'W', 'E']) for (const [a, c, h] of bd.open[side] ?? []) {
      const x0 = bd.ox + a, x1 = bd.ox + c;
      if ((side === 'S' || side === 'N') && lk && x0 < lk[2] && lk[0] < x1 && c - a > 3.5) continue;    // AGV 连廊门
      if (h < 2.0) continue;
      const p: P2 = side === 'S' ? [(x0 + x1) / 2, bd.oy] : side === 'N' ? [(x0 + x1) / 2, bd.oy + bd.d] : side === 'W' ? [bd.ox, bd.oy + (a + c) / 2] : [bd.ox + bd.w, bd.oy + (a + c) / 2];
      const n: P2 = side === 'S' ? [0, 1] : side === 'N' ? [0, -1] : side === 'W' ? [1, 0] : [-1, 0];     // 朝楼里
      exits.push({ p, n, w: c - a, h, hz: side === 'S' || side === 'N' });
    }
  }
  const exitT = exitTex(), exitM = signMat(exitT, 0.9);
  for (const e of exits) {
    const [px, py] = e.p, [nx, ny] = e.n;
    let x = px + nx * 0.07, y = py + ny * 0.07, h = Math.min(e.h + 0.28, 2.6);
    if (e.h > 2.9) {                                    // 高大门洞（卷帘门）：牌子挂在门边的墙上
      const off = e.w / 2 + 0.5;
      if (e.hz) x += off; else y += off;
      h = 2.4;
    }
    face(air, exitM, x + nx * 0.006, y + ny * 0.006, h, 0.5, 0.22, nx, ny);
    S.box(M.frame, Math.min(x, x - nx * 0.04) - (e.hz ? 0.27 : 0), Math.min(y, y - ny * 0.04) - (e.hz ? 0 : 0.27), h - 0.13, Math.max(x, x - nx * 0.04) + (e.hz ? 0.27 : 0), Math.max(y, y - ny * 0.04) + (e.hz ? 0 : 0.27), h + 0.13);
    cnt('exit');
  }

  // ---- 疏散箭头：通道中线每 4 m 一个，朝到出口距离变短的方向
  // 1F 26栋 注塑大厅是敞开的，机台之间都能走：整个大厅算可走，扣掉机台、隔墙、柱子（漫游碰撞盒）
  const hallRects = is1F && s.b === '26' ? s.rooms.filter((r) => r.kind === 'hall' || r.kind === 'open').flatMap((r) => r.rects) : [];
  const evacWalk = [...walkRects, ...openRects, ...hallRects];
  const dist = evacField(evacWalk, exits.map((e) => [e.p[0] + e.n[0] * 0.3, e.p[1] + e.n[1] * 0.3] as P2), s.inner, is1F ? s.obstacles ?? [] : []);
  const arrow = (x: number, y: number, ux: number, uy: number) => {
    const vx = -uy, vy = ux, P = (a: number, b: number): P2 => [x + ux * a + vx * b, y + uy * a + vy * b];
    F.poly(M.exit, [P(-0.3, -0.07), P(0.05, -0.07), P(0.05, 0.07), P(-0.3, 0.07)], 1, H_FLAT + 0.001);
    F.poly(M.exit, [P(0.05, -0.17), P(0.3, 0), P(0.05, 0.17)], 1, H_FLAT + 0.001);
  };
  for (const q of walkRects) {
    const w = q[2] - q[0], h = q[3] - q[1], alongX = w >= h, len = alongX ? w : h, wid = alongX ? h : w;
    if (len < 2.5 || wid < 0.9) continue;
    const n = Math.max(1, Math.floor((len - 1) / 4)), step = len / n, off = wid >= 1.6 ? -Math.min(0.45, wid / 4) : 0;
    for (let k = 0; k < n; k++) {
      const t = (alongX ? q[0] : q[1]) + step * (k + 0.5);
      const [x, y] = alongX ? [t, (q[1] + q[3]) / 2 + off] : [(q[0] + q[2]) / 2 + off, t];
      const d0 = dist(x, y);
      if (!isFinite(d0) || d0 < 1.8) continue;
      const [ux, uy] = alongX ? [1, 0] : [0, 1];
      const dp = dist(x + ux, y + uy), dm = dist(x - ux, y - uy);
      if (!(Math.min(dp, dm) < d0 - 0.3)) continue;
      if (dp < dm) arrow(x, y, ux, uy); else arrow(x, y, -ux, -uy);
      cnt('arrow');
    }
  }

  // ---- 消防器材点：候选在通道边（离边 0.4 m、每 1.5 m），贪心覆盖楼内各分区的采样点（半径 15 m）
  {
    const R = 15, samples: P2[] = [];
    const areaRects = s.rooms.filter((r) => r.kind !== 'core' && r.kind !== 'gap' && inR((r.rects[0][0] + r.rects[0][2]) / 2, (r.rects[0][1] + r.rects[0][3]) / 2, s.inner)).flatMap((r) => r.rects);
    const seen = new Set<string>();
    for (const q of areaRects) for (let x = q[0] + 1; x < q[2]; x += 2) for (let y = q[1] + 1; y < q[3]; y += 2) {
      const k = `${Math.round(x)}:${Math.round(y)}`; if (seen.has(k)) continue; seen.add(k); samples.push([x, y]);
    }
    const lifts = s.rooms.filter((r) => r.kind === 'core').flatMap((r) => r.rects);
    const cand: Array<{ p: P2; alongX: boolean }> = [];
    for (const q of [...walkRects, ...openRects]) {
      const alongX = q[2] - q[0] >= q[3] - q[1];
      for (const side of [0, 1]) {
        const c = alongX ? (side ? q[3] - 0.4 : q[1] + 0.4) : (side ? q[2] - 0.4 : q[0] + 0.4);
        const [a, b] = alongX ? [q[0], q[2]] : [q[1], q[3]];
        for (let t = a + 0.8; t <= b - 0.8; t += 1.5) {
          const p: P2 = alongX ? [t, c] : [c, t];
          if (doorMid.some((m) => Math.hypot(m[0] - p[0], m[1] - p[1]) < 1.6)) continue;
          if (lifts.some((l) => inR(p[0], p[1], l, 1.4))) continue;
          if (forkRects.some((f) => inR(p[0], p[1], f, 0.3))) continue;
          cand.push({ p, alongX });
        }
      }
    }
    const covered = new Uint8Array(samples.length);
    const picked: typeof cand = [];
    for (let it = 0; it < 18 && cand.length; it++) {
      let best = -1, gain = 0;
      cand.forEach((c, i) => {
        if (picked.some((p) => Math.hypot(p.p[0] - c.p[0], p.p[1] - c.p[1]) < 6)) return;
        let g = 0; for (let k = 0; k < samples.length; k++) if (!covered[k] && Math.hypot(samples[k][0] - c.p[0], samples[k][1] - c.p[1]) <= R) g++;
        if (g > gain) { gain = g; best = i; }
      });
      if (best < 0 || gain < 3) break;
      const c = cand[best]; picked.push(c);
      for (let k = 0; k < samples.length; k++) if (Math.hypot(samples[k][0] - c.p[0], samples[k][1] - c.p[1]) <= R) covered[k] = 1;
    }
    for (const { p: [x, y], alongX } of picked) {
      const [hx, hy] = alongX ? [0.35, 0.22] : [0.22, 0.35];
      F.rect(M.fire, x - hx, y - hy, x + hx, y + hy, 0.4);
      for (const k of [-1, 1]) {
        const [cx, cy] = alongX ? [x + k * 0.14, y] : [x, y + k * 0.14];
        S.cyl(M.ext, cx, cy, 0.02, 0.52, 0.075); S.cyl(M.cap, cx, cy, 0.52, 0.6, 0.035, 8);
      }
      cnt('fire');
    }
  }

  // ---- 门旁安全标志（墙上，离地 1.6 m）
  const signTex = new Map<SignKind, THREE.MeshStandardMaterial>();
  const sign = (k: SignKind, x: number, y: number, h: number, nx: number, ny: number) => {
    const m = signTex.get(k) ?? signMat(safetyTex(k), 0.3); signTex.set(k, m);
    face(air, m, x + nx * 0.03, y + ny * 0.03, h, 0.3, 0.39, nx, ny);
    cnt('safety');
  };
  for (const r of s.rooms) {
    const sp = WALK.has(r.kind) ? null : SPECIAL.find(([re]) => re.test(r.name));   // 「电池仓通道」不算电池仓
    if (!sp) continue;
    let done = false;
    for (const d of doors) {
      for (const q of r.rects) {
        const n = doorOut(d.s, q);
        if (!n) continue;
        const hz = n[0] === 0, half = Math.hypot(d.s[2] - d.s[0], d.s[3] - d.s[1]) / 2 + 0.35;
        const [mx, my] = [(d.s[0] + d.s[2]) / 2, (d.s[1] + d.s[3]) / 2];
        sign(sp[1], hz ? mx + half : mx + n[0] * 0.12, hz ? my + n[1] * 0.12 : my + half, 1.6, n[0], n[1]);
        done = true; break;
      }
    }
    if (!done) {                                      // 没有门的数据（电房）：标在朝楼里最长的一面墙中间
      const q = r.rects[0];
      const sides: Array<[number, number, number, number, number]> = [[q[0], (q[1] + q[3]) / 2, -1, 0, q[3] - q[1]], [q[2], (q[1] + q[3]) / 2, 1, 0, q[3] - q[1]], [(q[0] + q[2]) / 2, q[1], 0, -1, q[2] - q[0]], [(q[0] + q[2]) / 2, q[3], 0, 1, q[2] - q[0]]];
      const inside = sides.filter(([x, y, nx, ny]) => inR(x + nx * 0.6, y + ny * 0.6, s.inner, -0.2)).sort((a, b) => b[4] - a[4]);
      if (inside.length) { const [x, y, nx, ny] = inside[0]; sign(sp[1], x + nx * 0.04, y + ny * 0.04, 1.6, nx, ny); }
    }
  }
  for (const e of s.vis?.entries ?? []) {               // 洁净区入口（风淋）：进门方向的外侧墙上
    const q = e.r, d = e.dir;
    const [x, y, nx, ny] = d === 'n' ? [(q[0] + q[2]) / 2 + 0.55, q[1], 0, -1] : d === 's' ? [(q[0] + q[2]) / 2 + 0.55, q[3], 0, 1] : d === 'e' ? [q[0], (q[1] + q[3]) / 2 + 0.55, -1, 0] : [q[2], (q[1] + q[3]) / 2 + 0.55, 1, 0];
    sign('clean', x + nx * 0.03, y + ny * 0.03, 1.6, nx, ny);
  }

  // ---- 区域吊牌（双面、中英双语）：每个房间 / 分区一块，挂在标签点上方；楼上让开天车轨道
  const hSign = is1F ? (s.b === '26' ? 3.45 : 3.95) : 2.55, SH = 0.32;
  for (const r of s.rooms) {
    if (r.kind === 'core' || r.kind === 'gap' || WALK.has(r.kind) || r.area < 6 || /预留机位/.test(r.name)) continue;
    if (is1F && s.b === '28' && r.kind === 'hall') continue;          // 28栋1F 货架大区按类别分区各挂一块
    if (!inR(...s.center(r), s.inner, 0.5)) continue;                 // 楼外附房（化学品仓、预留房间）不挂
    const { tex, aspect } = roomSignTex(r.name.replace(/\s*\/\s*/g, ' / '), r.name_en, signColor(r));
    const w = SH * aspect;
    const [x0, y] = is1F ? s.center(r) : dodge(...s.center(r), w / 2 + 0.35), x = outCraneX(x0, y, w / 2);
    const m = signMat(tex);
    face(air, m, x, y - 0.016, hSign, w, SH, 0, -1);
    face(air, m, x, y + 0.016, hSign, w, SH, 0, 1);
    S.box(M.frame, x - w / 2 - 0.02, y - 0.012, hSign - SH / 2 - 0.02, x + w / 2 + 0.02, y + 0.012, hSign + SH / 2 + 0.02);
    for (const k of [-1, 1]) S.box(M.wire, x + k * w * 0.38 - 0.006, y - 0.006, hSign + SH / 2, x + k * w * 0.38 + 0.006, y + 0.006, CEIL);
    cnt('sign');
  }

  // ---- 产线：线头安灯 + 生产管理板（吊在线上，离线头约 2.2 m），线头来料位 / 线尾完成位
  const lines = s.vis?.lines ?? [];
  const passRects = s.rooms.filter((r) => WALK.has(r.kind)).flatMap((r) => r.rects);
  const inT = plateTex('来料', 'INFEED', '#ffffff', VM.black), outT = plateTex('完成', 'OUTPUT', VM.green, '#ffffff');
  const boardM = signMat(lineBoardTex(), 0.3);
  for (const ln of lines) {
    const q = ln.r, ns = ln.head === 'n' || ln.head === 's';
    const u: P2 = ln.head === 'n' ? [0, -1] : ln.head === 's' ? [0, 1] : ln.head === 'w' ? [1, 0] : [-1, 0];   // 线头 → 线尾
    const head: P2 = ln.head === 'n' ? [(q[0] + q[2]) / 2, q[3]] : ln.head === 's' ? [(q[0] + q[2]) / 2, q[1]] : ln.head === 'w' ? [q[0], (q[1] + q[3]) / 2] : [q[2], (q[1] + q[3]) / 2];
    const len = ns ? q[3] - q[1] : q[2] - q[0], wid = ns ? q[2] - q[0] : q[3] - q[1];
    const tail: P2 = [head[0] + u[0] * len, head[1] + u[1] * len];
    // 来料位、完成位：线外 0.1 m 起 0.6 m 深、和台面同宽；压到别的线、通道、门口就不画
    for (const [p, sgn, t, mat] of [[head, -1, inT, M.white], [tail, 1, outT, M.green]] as Array<[P2, number, THREE.Texture, THREE.Material]>) {
      const c: P2 = [p[0] + u[0] * sgn * 0.42, p[1] + u[1] * sgn * 0.42];
      const hx = ns ? Math.max(0.4, wid / 2) : 0.3, hy = ns ? 0.3 : Math.max(0.4, wid / 2);
      const box = [c[0] - hx, c[1] - hy, c[0] + hx, c[1] + hy];
      if (lines.some((o) => o !== ln && hit(box, o.r, 0.05)) || passRects.some((o) => hit(box, o, -0.05)) || doorMid.some((m) => inR(m[0], m[1], box, 0.6))) continue;
      edgeLines([box], [], mat, 0.05, 0.025);
      decal(t, c[0], c[1], 0.62, 0.19, false);
      cnt('wip');
    }
    // 安灯：线头一角的立杆 + 三色灯（让开线头接料位的箱子）
    const side: P2 = ns ? [q[0] + 0.06, head[1] + u[1] * 0.12] : [head[0] + u[0] * 0.12, q[1] + 0.06];
    S.cyl(M.steel, side[0], side[1], 0.78, 1.9, 0.02, 8);
    const lamps = (['lampG', 'lampY', 'lampR'] as const).map((k, i) => {
      const me = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.075, 16), M[k][i === 0 ? 1 : 0]);
      me.position.set(side[0], 1.94 + i * 0.08, -side[1]); me.name = '目视化_安灯'; air.add(me);
      return me;
    });
    S.cyl(M.cap, side[0], side[1], 2.14, 2.17, 0.05, 12);
    andons.set(ln.n, {
      set(st) { lamps[0].material = M.lampG[st === 'run' ? 1 : 0]; lamps[1].material = M.lampY[st === 'wait' ? 1 : 0]; lamps[2].material = M.lampR[st === 'stop' ? 1 : 0]; },
    });
    cnt('andon');
    // 生产管理板：0.9 × 0.6 m，朝线头方向（从线头那边的通道看），底边 2.05 m
    let at = Math.min(2.2, len * 0.3);
    let bx = head[0] + u[0] * at, by = head[1] + u[1] * at;
    while (at < len - 1 && nearRail(bx, by, 0.75)) { at += 0.4; bx = head[0] + u[0] * at; by = head[1] + u[1] * at; }
    const BH = 2.35, nx = -u[0], ny = -u[1], titleM = signMat(lineTitleTex(ln.n), 0.35);
    for (const k of [1, -1]) {                         // 双面：线头那边、线尾那边都看得到
      face(air, boardM, bx + k * nx * 0.018, by + k * ny * 0.018, BH, 0.9, 0.6, k * nx, k * ny);
      face(air, titleM, bx + k * nx * 0.021, by + k * ny * 0.021, BH + 0.25, 0.9, 0.09, k * nx, k * ny);
    }
    const [ex, ey] = ns ? [0.47, 0.016] : [0.016, 0.47];
    S.box(M.frame, bx - ex, by - ey, BH - 0.32, bx + ex, by + ey, BH + 0.32);
    for (const k of [-1, 1]) { const [wx, wy] = ns ? [bx + k * 0.36, by] : [bx, by + k * 0.36]; S.box(M.wire, wx - 0.006, wy - 0.006, BH + 0.32, wx + 0.006, wy + 0.006, CEIL); }
    cnt('board');
    // 产线标识牌（12-02「把每条产线的宽度长度都标出来，用目视化的那种」）：1.2 × 0.375 m，双面，吊在线头里 0.6 m（线体两头 1.5 m 没有灯架），
    // 牌面朝线头通道和线尾；碰天车轨道就挂线尾那头，再不行沿线往里挪（不碰生产管理板）
    const SW = 1.2, SHH = SW / 3.2, SHC = 2.4;
    const cands: P2[] = [[head[0] + u[0] * 0.6, head[1] + u[1] * 0.6], [tail[0] - u[0] * 0.6, tail[1] - u[1] * 0.6]];
    for (let k = 0.9; k < at - 0.9; k += 0.3) cands.push([head[0] + u[0] * k, head[1] + u[1] * k]);
    const [lx, ly] = cands.find(([x, y]) => !nearRail(x, y, 0.75)) ?? cands[0];
    const lm = signMat(lineSignTex(ln.n, len, wid), 0.35);
    for (const k of [1, -1]) face(air, lm, lx + k * nx * 0.014, ly + k * ny * 0.014, SHC, SW, SHH, k * nx, k * ny);
    const [fx, fy] = ns ? [SW / 2 + 0.02, 0.012] : [0.012, SW / 2 + 0.02];
    S.box(M.frame, lx - fx, ly - fy, SHC - SHH / 2 - 0.02, lx + fx, ly + fy, SHC + SHH / 2 + 0.02);
    for (const k of [-1, 1]) { const [wx, wy] = ns ? [lx + k * SW * 0.38, ly] : [lx, ly + k * SW * 0.38]; S.box(M.wire, wx - 0.006, wy - 0.006, SHC + SHH / 2, wx + 0.006, wy + 0.006, CEIL); }
    cnt('linesign');
  }

  // ---- 26栋1F：机台号牌（双面，朝两头通道）+ 生产状态电子看板
  if (is1F && s.b === '26') {
    for (const c of L.cells as Array<(typeof L.cells)[number] & { status?: string }>) {
      const x = c.wx + c.d * c.L * 0.93, y = c.yc, onM = inCrane(x, y, 0.05), h = onM ? c.H + 0.3 : 3.2;   // 12-02 行车跨里：装在机台尾板上的立杆上
      const m = signMat(machinePlateTex(c.id, c.kind, c.status === '未来增量'), 0.35);
      face(air, m, x - 0.016, y, h, 0.62, 0.27, -1, 0);
      face(air, m, x + 0.016, y, h, 0.62, 0.27, 1, 0);
      S.box(M.frame, x - 0.012, y - 0.33, h - 0.155, x + 0.012, y + 0.33, h + 0.155);
      if (onM) S.box(M.frame, x - 0.02, y - 0.02, c.H, x + 0.02, y + 0.02, h - 0.155);
      else for (const k of [-1, 1]) S.box(M.wire, x - 0.006, y + k * 0.24 - 0.006, h + 0.155, x + 0.006, y + k * 0.24 + 0.006, 4.6);
      cnt('plate');
    }
    // 参观通道北头上方，朝南（面向车间，从通道里往北看；背后是北头楼梯货梯）。12-02 有行车：挪到行车 1 北头行程（主梁）以北 0.35 m
    const crN = Math.max(-Infinity, ...cranes.filter((c) => 10.75 > c.rails[0] && 10.75 < c.rails[1]).map((c) => c.travel[1] + 0.16 + 0.35));
    const [bx, by, h] = [10.75, Math.max(14.4, crN), 2.95];
    face(air, signMat(injectionBoardTex(L.cells as never), 0.75), bx, by - 0.035, h, 1.8, 1.055, 0, -1);
    S.box(M.frame, bx - 0.94, by - 0.03, h - 0.57, bx + 0.94, by + 0.03, h + 0.57);
    for (const k of [-1, 1]) S.box(M.wire, bx + k * 0.7 - 0.008, by - 0.008, h + 0.57, bx + k * 0.7 + 0.008, by + 0.008, 4.6);
    cnt('eboard');
  }
  // ---- 28栋1F：库区看板（备料区北侧上方，朝南）
  if (is1F && s.b === '28') {
    const [bx, by, h] = [L.WH.ox + 9.5, L.WH.oy + 40.3, 2.95];
    const cats = (L.CAT_ZONES ?? []).map((z) => ({ name: z.name, color: z.color, slots: z.slots }));
    face(air, signMat(warehouseBoardTex(cats, L.SLOT_COUNT, L.FG_POS?.length ?? 0), 0.45), bx, by - 0.035, h, 1.8, 1.055, 0, -1);
    S.box(M.frame, bx - 0.94, by - 0.03, h - 0.57, bx + 0.94, by + 0.03, h + 0.57);
    for (const k of [-1, 1]) S.box(M.wire, bx + k * 0.7 - 0.008, by - 0.008, h + 0.57, bx + k * 0.7 + 0.008, by + 0.008, 4.6);
    cnt('eboard');
  }

  // ---- 车间门目视化（12-02，模型/make_door_vm.py → door_vm.json）：门头条屏、43″ 竖屏、画框 / 贴纸 / 户外牌，门口禁放框、粘尘垫、黄黑带、护角、防撞柱
  {
    const key = `${s.b}-${s.lv}`;
    /** 贴墙的盒子：沿墙宽 w、居中 (cx, cy)，从墙面往外 d0 → d1 */
    const wallBox = (mat: THREE.Material, cx: number, cy: number, nx: number, ny: number, w: number, z0: number, z1: number, d0: number, d1: number) => {
      const alongX = Math.abs(ny) > 0.5;
      const [x0, x1, y0, y1] = alongX ? [cx - w / 2, cx + w / 2, cy + ny * d0, cy + ny * d1] : [cx + nx * d0, cx + nx * d1, cy - w / 2, cy + w / 2];
      S.box(mat, Math.min(x0, x1), Math.min(y0, y1), z0, Math.max(x0, x1), Math.max(y0, y1), z1);
    };
    for (const d of DOOR_ITEMS) {
      if (d.fk !== key) continue;
      const [nx, ny] = d.n;
      if (d.rect) {
        const [x0, y0, x1, y1] = d.rect;
        if (d.tpl === 'F0') {                            // 红色禁放框 80 mm + 地贴
          const w = 0.08;
          F.rect(M.red, x0, y0, x1, y0 + w); F.rect(M.red, x0, y1 - w, x1, y1); F.rect(M.red, x0, y0 + w, x0 + w, y1 - w); F.rect(M.red, x1 - w, y0 + w, x1, y1 - w);
          const t = d.type === 'B' ? plateTex('物料入口 · 保持畅通', 'MATERIAL ENTRY · KEEP CLEAR', '#ffffff', VM.red) : plateTex('保持畅通 禁止堆放', 'KEEP CLEAR', '#ffffff', VM.red);
          // 字头朝门：走向门口的人正着读（n = 观察者一侧，字头方向 = −n）
          const me = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.28), new THREE.MeshStandardMaterial({ map: t, roughness: 0.7, alphaTest: 0.5 }));
          me.rotation.set(-Math.PI / 2, Math.atan2(nx, -ny), 0, 'YXZ');
          me.position.set((x0 + x1) / 2, H_FLAT + 0.002, -(y0 + y1) / 2); me.receiveShadow = true; me.name = '目视化_地贴';
          root.add(me);
        } else if (d.tpl === 'F2') F.rect(M.mat, x0, y0, x1, y1, 1, H_FLAT + 0.003);
        else if (d.tpl === 'F5') F.rect(M.hazZone, x0, y0, x1, y1, 0.8);
        else if (d.tpl === 'X1') {                       // 门框两侧护角（门段两端）
          for (const [px, py] of [[x0, y0], [x1, y1]]) {
            const alongX = Math.abs(ny) > 0.5;
            S.box(M.hazTape, px - (alongX ? 0.04 : 0.13), py - (alongX ? 0.13 : 0.04), 0, px + (alongX ? 0.04 : 0.13), py + (alongX ? 0.13 : 0.04), 1.2);
          }
        } else if (d.tpl === 'X2') for (const py of [y0, y1]) { S.cyl(M.hazTape, (x0 + x1) / 2, py, 0, 1.0, 0.07, 16); S.cyl(M.cap, (x0 + x1) / 2, py, 1.0, 1.03, 0.072, 16); }
        cnt('doorvm');
        continue;
      }
      // 墙面件：楼上隔墙按中线给的（墙厚 0.1–0.2）→ 离线 0.11；风淋室正面、1F 外墙面就在给的线上 → 0.02
      const off = d.booth || is1F ? 0.02 : 0.11;
      const cx = d.c![0] + nx * off, cy = d.c![1] + ny * off, w = d.w!, z0 = d.z0!, z1 = d.z1!, zc = (z0 + z1) / 2, h = z1 - z0;
      if (d.k === 'S') {
        if (d.tpl === 'S2') {                            // 43″ 竖屏：机身 570×985、可视区 535×952
          wallBox(M.cap, cx, cy, nx, ny, w, z0, z1, 0, 0.05);
          face(air, signMat(doorLcdTex(d), 0.85), cx + nx * 0.052, cy + ny * 0.052, zc, 0.535, 0.952, nx, ny);
        } else {                                         // LED 条屏：箱体每边 +20 mm
          wallBox(M.cap, cx, cy, nx, ny, w + 0.04, z0 - 0.02, z1 + 0.02, 0, 0.08);
          face(air, signMat(doorLedTex(d), 1.1), cx + nx * 0.082, cy + ny * 0.082, zc, w, h, nx, ny);
        }
      } else {
        const framed = d.tpl === 'P1' || d.tpl === 'P4' || d.tpl === 'P3', lip = d.tpl === 'P3' ? 0.01 : 0.025;
        const sticker = d.tpl === 'P5' || d.tpl === 'P6', depth = framed ? 0.02 : sticker ? 0.002 : 0.004;
        if (!sticker) wallBox(framed ? M.steel : M.white, cx, cy, nx, ny, w, z0, z1, 0, depth);
        const [fw, fh] = framed ? [w - 2 * lip, h - 2 * lip] : [w, h];
        face(air, signMat(doorPrintTex(d), 0.3), cx + nx * (depth + 0.002), cy + ny * (depth + 0.002), zc, fw, fh, nx, ny);
      }
      cnt('doorvm');
    }
  }

  F.flush(root);
  S.flush(root);
  return { root, air, andons, counts, evac: dist };
}
