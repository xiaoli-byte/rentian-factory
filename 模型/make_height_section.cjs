// 26栋1F 注塑车间 高度层级草图（东西向剖面，向北看）——12-04 用户「给我一份注塑1F的以高度维度的层级高度草图，展示每个位置摆放什么，空调、行车、天花、灯光」
// 数据全部从 8775 模型取：无人仓储系统/server/dist/layout/layout.js（CRANE26 / CEIL26 / RAW26 / allCells / ROOMS26 / ZONES26 / PART26）、
// 网页/campus-src/campus_data.json（匠芯 1F 灯位）、fit_adjust.json（灯改吸顶 / 提高后的高度）。
// 用法（Git Bash，DLP 下 node 要从 Git Bash 跑）：OUT=<输出 html> node 模型/make_height_section.cjs
// 剖面：A02 450T / B02 130T 这一跨，世界 y 1.7–5.5 这一条里的东西投到一个东西向立面上（柱子是 y≈2.0 那一排）。水平、竖直同比例。
const fs = require('fs');
const ROOT = 'D:/稔田新办公楼';
const L = require(ROOT + '/无人仓储系统/server/dist/layout/layout.js');
const DATA = require(ROOT + '/网页/campus-src/campus_data.json');
const FA = (require(ROOT + '/网页/campus-src/fit_adjust.json')['26-1F']) || {};
const OUT = process.env.OUT || ROOT + '/布局规划/注塑1F高度层级草图.html';

const YB0 = 1.7, YB1 = 5.5;                      // 剖面取的这一条（世界 y）
const SLAB = 5.32, SLAB_T = 0.12;                // 楼板底（匠芯实测 26栋1F），板厚只是画法
const BEAM = L.BEAM_CLEAR.F1;                    // 最低梁底 4.3（用户 11-13；实测 4.41）
const BEAM_MEAS = 4.41;
const K = L.CRANE26, z = K.z, C = L.CEIL26;
const CH = C.h, CT = C.h + 0.05;                 // 吊顶底 / 上沿（clean.ts 板厚 0.05）
const cells = L.allCells();
const maxH = Math.max(...cells.map((c) => c.H)), minH = Math.min(...cells.map((c) => c.H));
const A = cells.find((c) => c.id === 'A02'), Bc = cells.find((c) => c.id === 'B02');
const util = L.RAW26.util[0];
const zone = (n) => (L.ZONES26.find((q) => q.name === n) || {}).rect;
const room = (n) => L.ROOMS26.find((r) => r.name === n);
const W26 = L.SHELL26.w;
const f2 = (v) => (+v).toFixed(2);
const cm = (v) => Math.round(v * 100);

// ---------- 图元（单位 m，x = 世界 x，z = 离地高度）
const P = [];
const R = (k, x0, z0, x1, z1, o = {}) => P.push({ t: 'r', k, x0: Math.min(x0, x1), z0: Math.min(z0, z1), x1: Math.max(x0, x1), z1: Math.max(z0, z1), ...o });
const Ln = (k, x0, z0, x1, z1) => P.push({ t: 'l', k, x0, z0, x1, z1 });
const Ci = (k, x, zc, r) => P.push({ t: 'c', k, x, z: zc, r });
const Pg = (k, pts) => P.push({ t: 'p', k, pts });

// 结构：柱、墙、壁柱、梁（示意）、楼板
const colsRow = L.COLS26.filter((c) => c[1] + L.B26.oy < YB1 && c[3] + L.B26.oy > YB0);
for (const c of colsRow) {
  const wall = c[0] < 1 || c[2] > W26 - 1;
  R(wall ? 'stb' : 'st', c[0], 0, c[2], BEAM);
}
R('st', 0, 0, 0.2, SLAB); R('st', W26 - 0.2, 0, W26, SLAB);
for (const c of colsRow) { const cx = (c[0] + c[2]) / 2, w = c[0] < 1 || c[2] > W26 - 1 ? 0.3 : 0.2; R('beam', cx - w, BEAM, cx + w, SLAB); }
R('slab', -0.3, SLAB, W26 + 0.3, SLAB + SLAB_T);

// 回风柱（大厅里两列柱包到 3.1）+ 低位回风口
for (const w of C.colWraps.filter((q) => q[1] < YB1 && q[3] > YB0)) { R('wrap', w[0], 0, w[2], Math.min(CH, 3.1)); R('grille', w[0] + 0.1, 0.1, w[2] - 0.1, 0.6); }
R('grille', 0.2, 0.1, 0.26, 0.6);

// 洁净吊顶、隔墙、观察窗
const xE = C.rects[0][2];
R('ceil', C.rects[0][0], CH, xE, CT);
const pe = L.PART26.find((p) => p.name.includes('东') && p.rect[1] < YB1 && p.rect[3] > YB0);
const xp0 = pe ? pe.rect[0] : xE, xp1 = pe ? pe.rect[2] : xE + 0.06;
R('part', xp0, 0, xp1, pe ? pe.h : CH);
R('win', xp0 - 0.02, 1.0, xp1 + 0.02, 2.2);
R('grille', xp0 - 0.06, 0.1, xp0, 0.6);

// 高效送风口：面板在吊顶面，HEPA 箱在吊顶上（梁间）
const hepa = C.hepa.filter(([, y]) => y > YB0 - 0.5 && y < YB1);
for (const [x] of hepa) { R('duct', x - 0.12, CT + 0.3, x + 0.12, CT + 0.62, { dash: 1 }); R('hepa', x - 0.3, CT, x + 0.3, CT + 0.3); R('hface', x - 0.31, CH - 0.03, x + 0.31, CH); }

// 灯：匠芯 1F 灯位，按 fit_adjust 改后的位置 / 高度（洁净区吸顶 4.24；模仓提高）
const fit = DATA.fitout['26-1F'];
const lamps = [];
for (const [lx, ly, w] of fit.lamps) {
  const a = FA[`${lx.toFixed(2)},${ly.toFixed(2)}`];
  const x = a ? a[0] : lx, y = (a ? a[1] : ly) + L.B26.oy;
  if (y < YB0 || y > YB1) continue;
  const inClean = x > C.rects[0][0] && x < xE;
  const h = a ? a[2] : inClean ? CH - 0.01 : fit.h;
  lamps.push({ x, w, h, clean: inClean, hang: !inClean });
}
for (const l of lamps) {
  const zt = l.clean ? CH : l.h + 0.05, zb = l.clean ? CH - 0.03 : l.h;
  Pg('glow', [[l.x - l.w / 2, zb], [l.x + l.w / 2, zb], [l.x + l.w / 2 + 0.5, zb - 0.6], [l.x - l.w / 2 - 0.5, zb - 0.6]]);
  R('lamp', l.x - l.w / 2, zb, l.x + l.w / 2, zt);
  if (l.hang) for (const s of [-1, 1]) Ln('chain', l.x + s * l.w * 0.35, zt, l.x + s * l.w * 0.35, SLAB);
}

// 注塑机（同 scene.ts 的画法比例）+ 模具 + 机械手
function machine(c) {
  const X = (a) => c.wx + c.d * a, H = c.H, Lm = c.L;
  R('mach', X(0), 0, X(Lm), 0.9);
  R('mach2', X(0.04 * Lm), 0.9, X(0.46 * Lm), 1.45);
  R('mach2', X(0.3 * Lm) - 0.28, 1.45, X(0.3 * Lm) + 0.28, Math.min(H, 2.3));   // 料斗
  R('mach', X(0.5 * Lm), 0.9, X(0.56 * Lm), H); R('mach', X(0.92 * Lm), 0.9, X(0.98 * Lm), H);
  for (const zz of [1.15, H - 0.25]) Ln('tie', X(0.5 * Lm), zz, X(0.98 * Lm), zz);
  R('mach', X(0.58 * Lm), 0.9, X(0.66 * Lm), H - 0.1);
  const crane = K.cranes.find((q) => q.row === c.row), m = crane && crane.molds.find((q) => q.id === c.id);
  if (m) R('mould', m.x - m.t / 2, m.z - m.h / 2, m.x + m.t / 2, m.z + m.h / 2);
  R('cab', X(0.42 * Lm), 0, X(0.5 * Lm), 1.85);
  R('robot', c.xr - 0.17, H + 0.05, c.xr + 0.17, H + 0.28);
  R('robot', c.xr - 0.045, H - 1.0, c.xr + 0.045, H + 0.05);
  return m;
}
// 取件 / 装箱单元（输送线、视觉罩、装箱架、缓存架 + 箱子）
function cell(c) {
  const a = Math.min(c.c0, c.ce), b = Math.max(c.c0, c.ce);
  R('cell', a, 0.74, b, 0.8); for (const x of [a + 0.05, b - 0.05]) Ln('cellL', x, 0, x, 0.74);
  R('cell', c.xv - 0.4, 1.0, c.xv + 0.4, 1.75);
  for (const s of [-0.42, 0.42]) R('cell', c.xb + s - 0.03, 0, c.xb + s + 0.03, 1.5);
  R('cell', c.xb - 0.45, 1.42, c.xb + 0.45, 1.5);
  R('cell', c.xs - 0.35, 0, c.xs + 0.35, 0.62); R('tote', c.xs - 0.3, 0.62, c.xs + 0.3, 0.9);
}
cell(Bc); cell(A);
const mA = machine(A), mB = machine(Bc);

// AMR（海柔 A3-G，侧向停靠，截面宽 0.9）
const amrSpec = L.ROBOT_SPEC.AMR;
const laneW = zone('西车道（AMR）'), laneE = zone('东车道（AMR）');
const amr = (cx) => { R('amr', cx - amrSpec.W / 2, 0.06, cx + amrSpec.W / 2, 0.3); for (const s of [-1, 1]) R('amr', cx + s * amrSpec.W / 2 - (s > 0 ? 0.06 : 0), 0.3, cx + s * amrSpec.W / 2 + (s < 0 ? 0.06 : 0), amrSpec.H); R('amr', cx - amrSpec.W / 2, amrSpec.H - 0.06, cx + amrSpec.W / 2, amrSpec.H); R('tote', cx - 0.3, 0.76, cx + 0.3, 1.04); };
amr((laneW[0] + laneW[2]) / 2); amr((laneE[0] + laneE[2]) / 2);

// 人（1.7 m，比例参照）
const person = (x) => { Ci('person', x, 1.59, 0.11); R('person', x - 0.17, 0.85, x + 0.17, 1.45, { rx: 1 }); Ln('personL', x - 0.08, 0, x - 0.06, 0.86); Ln('personL', x + 0.08, 0, x + 0.06, 0.86); };
const walkW = zone('人行通道'), aisleE = zone('东侧通道');
person((walkW[0] + walkW[2]) / 2); person((aisleE[0] + aisleE[2]) / 2);

// 供料管廊（9 号柱列东面，搭在柱子牛腿上）+ 阀组
const ux0 = util.x - util.w / 2, ux1 = util.x + util.w / 2;
const colFace = util.cols && util.cols[0] ? util.cols[0][0] : ux0;
R('rackF', colFace, util.z0 - 0.4, colFace + 0.1, util.z0); R('rackF', colFace, util.z0 - 0.1, ux1, util.z0);
R('rack', ux0, util.z0, ux1, util.z1, { fillo: 1 });
[['pW', 0.07], ['pW', 0.15], ['pR', 0.23], ['pY', util.w - 0.08]].forEach(([k, dx]) => Ci(k, ux0 + dx, util.z0 + 0.13, 0.03));
Ci('pG', util.x, util.h, 0.05);
R('valve', ux0 + 0.03, 1.3, util.x - 0.03, 2.03, { fillo: 1 });

// 行车 1、2（轨道梁 + 牛腿 + 端梁 + 主梁 + 葫芦 + 吊钩，吊钩收到最高）、行车 3（12-04 改回行车：轨道梁坐落地独立钢柱，不用牛腿）
for (const c of K.cranes) {
  const [r0, r1] = c.rails;
  if (c.gantry) {
    for (const rx of c.rails) { R('crane', rx - 0.06, 0.26, rx + 0.06, z.gir0); R('crane', rx - 0.08, 0.12, rx + 0.08, 0.26); Ci('wheel', rx, 0.06, 0.06); }
  } else {
    c.rails.forEach((rx, i) => {
      const s = i === 0 ? 1 : -1, face = c.faces[i];
      // 12-04 行车 3：逐个支点看是钢柱还是牛腿（postMask），只画剖面这一条（世界 y YB0–YB1）附近的；行车 1、2 照旧画牛腿
      const isPost = (j) => (c.postMask ? c.postMask[i][j] : c.postRails ? c.postRails[i] : !!c.posts);
      const near = c.brackets[i].map((by, j) => [by, j]).filter(([by]) => by > YB0 - 1.5 && by < YB1 + 1.5);
      const kinds = near.length ? near.map(([, j]) => isPost(j)) : [isPost(0)];
      if (kinds.includes(true)) R('runway', rx - 0.075, 0, rx + 0.075, z.beam0);                            // 独立钢柱（站在地面）
      if (kinds.includes(false)) R('runway', Math.min(face, rx + s * 0.12), z.beam0 - 0.4, Math.max(face, rx + s * 0.12), z.beam0);   // 牛腿
      R('runway', rx - 0.09, z.beam0, rx + 0.09, z.beam1);                                               // 轨道梁
      R('rail', rx - 0.03, z.beam1, rx + 0.03, z.rail);
      R('crane2', rx - 0.13, z.car0, rx + 0.13, z.car1);                                                  // 端梁
    });
  }
  R('crane', r0 - 0.05, z.gir0, r1 + 0.05, z.gir1);                                                        // 主梁
  const hx = c.park.x;
  R('hoist', hx - 0.42, z.hoist0, hx + 0.42, z.gir0);
  Ln('rope', hx, z.hoist0, hx, z.hook + 0.17);
  R('crane', hx - 0.12, z.hook + 0.05, hx + 0.12, z.hook + 0.17);
  Pg('hook', [[hx - 0.05, z.hook + 0.05], [hx + 0.05, z.hook + 0.05], [hx + 0.05, z.hook - 0.06], [hx - 0.08, z.hook - 0.06], [hx - 0.08, z.hook - 0.02], [hx - 0.03, z.hook - 0.02], [hx - 0.05, z.hook + 0.05]]);
}

// 模仓：模具架（2.0 m，三层，每层一副模具）
const mr = room('模仓');
for (const [x0, y0, x1, y1] of (mr && mr.racks) || []) {
  if (y1 + L.B26.oy < YB0 || y0 + L.B26.oy > YB1) continue;
  // 同一 x 的架子只画一次
  if (P.some((p) => p.k === 'mrack' && Math.abs(p.x0 - x0) < 0.01)) continue;
  R('mrack', x0, 0, x0 + 0.06, 2.0); R('mrack', x1 - 0.06, 0, x1, 2.0);
  for (const zz of [0.1, 0.8, 1.5]) { R('mrack', x0, zz, x1, zz + 0.04); R('mould', x0 + 0.15, zz + 0.04, x1 - 0.15, zz + 0.42); }
}

// ---------- 渲染
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
const tw = (s, fs) => [...String(s)].reduce((a, ch) => a + (/[\u3000-\u9fff\uff00-\uffef]/.test(ch) ? fs : fs * 0.58), 0);
function mkView(o) { return { ...o, X: (x) => +(o.ml + (x - o.x0) * o.S).toFixed(1), Z: (zz) => +(o.mt + (o.z1 - zz) * o.S).toFixed(1) }; }
function prims(v, clip) {
  const out = [];
  for (const p of P) {
    if (p.t === 'r') {
      if (p.x1 < v.x0 - 0.5 || p.x0 > v.x1 + 0.5 || p.z1 < v.z0 - 0.5 || p.z0 > v.z1 + 0.5) continue;
      const x = v.X(p.x0), y = v.Z(p.z1), w = Math.max(+(v.X(p.x1) - x).toFixed(1), 0.8), h = Math.max(+(v.Z(p.z0) - y).toFixed(1), 0.8);
      out.push(`<rect class="${p.k}" x="${x}" y="${y}" width="${w}" height="${h}"${p.rx ? ` rx="${(0.08 * v.S).toFixed(1)}"` : ''}/>`);
    } else if (p.t === 'l') out.push(`<line class="${p.k}" x1="${v.X(p.x0)}" y1="${v.Z(p.z0)}" x2="${v.X(p.x1)}" y2="${v.Z(p.z1)}"/>`);
    else if (p.t === 'c') out.push(`<circle class="${p.k}" cx="${v.X(p.x)}" cy="${v.Z(p.z)}" r="${Math.max(1.2, p.r * v.S).toFixed(1)}"/>`);
    else if (p.t === 'p') out.push(`<polygon class="${p.k}" points="${p.pts.map(([x, zz]) => `${v.X(x)},${v.Z(zz)}`).join(' ')}"/>`);
  }
  return `<g clip-path="url(#${clip})">${out.join('')}</g>`;
}
// 右侧标高标签：按高度排开，引线从图边接到标签
function levelLabels(v, items, fs, gap) {
  const xe = v.X(v.x1), lx = xe + 34;
  const its = items.map((q) => ({ ...q, yd: v.Z(q.z) })).sort((a, b) => a.yd - b.yd);
  let prev = -Infinity; for (const q of its) { q.y = Math.max(q.yd, prev + gap); prev = q.y; }
  const over = its.length ? its[its.length - 1].y - (v.mt + (v.z1 - v.z0) * v.S + 6) : 0;
  if (over > 0) for (const q of its) q.y -= over;
  for (let i = its.length - 2; i >= 0; i--) if (its[i].y > its[i + 1].y - gap) its[i].y = its[i + 1].y - gap;
  return its.map((q) => {
    const g = q.from != null ? `<line class="guide" x1="${v.X(q.from)}" y1="${q.yd}" x2="${xe}" y2="${q.yd}"/>` : '';
    return `${g}<polyline class="leader" points="${xe},${q.yd} ${xe + 14},${q.yd} ${lx - 4},${q.y}"/>` +
      `<text class="lv${q.hot ? ' hot' : ''}" x="${lx}" y="${q.y + fs * 0.35}" font-size="${fs}"><tspan class="num">${q.n}</tspan> ${esc(q.t)}</text>`;
  }).join('');
}
const T = (v, x, zz, s, fs, cls = 'lab', anchor = 'middle') => `<text class="${cls}" x="${v.X(x)}" y="${v.Z(zz)}" font-size="${fs}" text-anchor="${anchor}">${esc(s)}</text>`;

// ---- 主图
const V = mkView({ x0: -0.3, x1: W26 + 0.3, z0: 0, z1: 5.62, S: 40, ml: 52, mt: 46 });
const VW = V.ml + (V.x1 - V.x0) * V.S + 218, VH = V.mt + (V.z1 - V.z0) * V.S + 66;
const yFloor = V.Z(0);
const axis = [0, 1, 2, 3, 4, 5].map((h) => `<line class="tick" x1="${V.ml - 6}" y1="${V.Z(h)}" x2="${V.ml}" y2="${V.Z(h)}"/><text class="axis" x="${V.ml - 10}" y="${V.Z(h) + 4}" text-anchor="end" font-size="11">${h}</text>`).join('') +
  `<line class="tick" x1="${V.ml}" y1="${V.Z(0)}" x2="${V.ml}" y2="${V.Z(5.62)}"/><text class="axis" x="${V.ml - 10}" y="${V.Z(5.62) + 4}" text-anchor="end" font-size="11">m</text>`;
// 地面 + 下方分区
const zones = [
  ['人行', walkW[0], walkW[2]], ['AMR', laneW[0], laneW[2]],
  ['中排：B02 130T + 取件单元', laneW[2], Bc.wx], ['东排：A02 450T + 取件单元', A.wx, A.wx + A.L],
  ['AMR', laneE[0], laneE[2]], ['人行', zone('东侧人行道')[0], zone('东侧人行道')[2]],
  ['通道', aisleE[0], aisleE[2]], ['模仓（非洁净）', mr.rects[0][0], mr.rects[0][2]],
];
const zoneSvg = zones.map(([n, a, b]) => {
  const xa = V.X(a), xb = V.X(b), wpx = xb - xa, label = wpx > 120 ? n : n, w = `${(b - a).toFixed(1)} m`;
  const fs = wpx < 60 ? 10.5 : 12;
  return `<line class="zt" x1="${xa}" y1="${yFloor + 6}" x2="${xa}" y2="${yFloor + 16}"/><line class="zt" x1="${xb}" y1="${yFloor + 6}" x2="${xb}" y2="${yFloor + 16}"/>` +
    `<line class="zl" x1="${xa}" y1="${yFloor + 11}" x2="${xb}" y2="${yFloor + 11}"/>` +
    `<text class="zn" x="${(xa + xb) / 2}" y="${yFloor + 30}" font-size="${fs}" text-anchor="middle">${esc(label)}</text>` +
    `<text class="zw" x="${(xa + xb) / 2}" y="${yFloor + 45}" font-size="10.5" text-anchor="middle">${w}</text>`;
}).join('') + `<text class="zw" x="${V.X(util.x)}" y="${yFloor + 30}" font-size="10.5" text-anchor="middle">管廊</text>` +
  `<text class="zw" x="${V.X((xp0 + xp1) / 2)}" y="${yFloor + 60}" font-size="10.5" text-anchor="middle">隔墙</text>`;
// 顶部：洁净区 / 非洁净
const bracket = (a, b, s, cls) => `<polyline class="br ${cls}" points="${V.X(a)},${V.mt - 12} ${V.X(a)},${V.mt - 20} ${V.X(b)},${V.mt - 20} ${V.X(b)},${V.mt - 12}"/><text class="brt ${cls}" x="${(V.X(a) + V.X(b)) / 2}" y="${V.mt - 26}" font-size="12.5" text-anchor="middle">${esc(s)}</text>`;
const top = bracket(C.rects[0][0], xE, `洁净区（百万级）· 吊顶底 ${f2(CH)}`, 'clean') + bracket(xp1, W26, '非洁净 · 不做吊顶', 'plain');
// 图内标签
const c1 = K.cranes[0], c2 = K.cranes[1], g3 = K.cranes[2];
const mid = (c) => (c.rails[0] + c.rails[1]) / 2;
const inLabels = [
  T(V, mid(c2) + 1.2, z.gir0 + 0.13, `行车 2 · ${c2.t} t · 跨 ${c2.span} m`, 11.5, 'lab ink'),
  T(V, mid(c1) - 1.4, z.gir0 + 0.13, `行车 1 · ${c1.t} t · 跨 ${c1.span} m`, 11.5, 'lab ink'),
  T(V, mid(g3), z.gir0 + 0.13, g3.gantry ? `移动龙门架 · ${g3.t} t` : `行车 3 · ${g3.t} t · 跨 ${g3.span} m`, 11.5, 'lab ink'),
  T(V, c2.park.x + 0.55, z.hook - 0.02, `吊钩最高 ${f2(z.hook)}`, 11.5, 'lab', 'start'),
  T(V, ux1 + 0.12, util.z1 + 0.05, `供料管廊 ${f2(util.z0)}–${f2(util.z1)}`, 11.5, 'lab', 'start'),
  T(V, A.xr, A.H + 0.42, `机械手顶 ${f2(A.H + 0.28)}`, 11, 'lab'),
  T(V, Bc.wx - Bc.L * 0.5, 0.36, `B02 130T · 机高 ${f2(Bc.H)}`, 11.5, 'lab inv'),
  T(V, A.wx + A.L * 0.5, 0.36, `A02 450T · 机高 ${f2(A.H)}`, 11.5, 'lab inv'),
  T(V, (laneW[0] + laneW[2]) / 2, amrSpec.H + 0.12, `AMR ${f2(amrSpec.H)}`, 10.5, 'lab'),
  T(V, (laneE[0] + laneE[2]) / 2, amrSpec.H + 0.12, `AMR ${f2(amrSpec.H)}`, 10.5, 'lab'),
  T(V, mid(g3), 2.12, '模具架 2.00', 11, 'lab'),
];
const hangLamp = lamps.find((l) => l.hang);
if (hangLamp) inLabels.push(T(V, hangLamp.x + 0.75, hangLamp.h + 0.06, `吊灯 ${f2(hangLamp.h)}`, 11, 'lab', 'start'));
const lvMain = levelLabels(V, [
  { z: SLAB, n: f2(SLAB), t: '楼板底（实测）' },
  { z: BEAM, n: f2(BEAM), t: `最低梁底（实测 ${f2(BEAM_MEAS)}）`, from: W26 - 0.2 },
  { z: CH, n: f2(CH), t: '洁净吊顶底', from: xE, hot: 1 },
  { z: z.gir1, n: f2(z.gir1), t: g3.gantry ? '行车 / 龙门架主梁顶' : '行车主梁顶', from: g3.rails[1] + 0.05, hot: 1 },
  { z: z.hook, n: f2(z.hook), t: '吊钩最高', from: g3.park.x + 0.15 },
  { z: A.H, n: f2(A.H), t: '最高机台（450T）', from: A.wx + A.L },
], 11.5, 15);
const svgMain = `<svg viewBox="0 0 ${Math.round(VW)} ${Math.round(VH)}" role="img" aria-label="26栋1F 注塑车间东西向剖面：从地面设备、管廊、行车、洁净吊顶到梁底和楼板底的高度层级" class="sec">
<defs><clipPath id="cm"><rect x="${V.ml}" y="${V.mt - 2}" width="${(V.x1 - V.x0) * V.S}" height="${(V.z1 - V.z0) * V.S + 2}"/></clipPath>
<pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="hl" x1="0" y1="0" x2="0" y2="6"/></pattern></defs>
${top}${axis}${prims(V, 'cm')}<line class="floor" x1="${V.X(V.x0)}" y1="${yFloor}" x2="${V.X(V.x1)}" y2="${yFloor}"/>${inLabels.join('')}${lvMain}${zoneSvg}</svg>`;

// ---- 放大图：吊顶这一层（行车 1 东头 + 18 号柱 + 隔墙）
const I = mkView({ x0: 14.5, x1: 22.0, z0: 3.3, z1: 5.5, S: 140, ml: 20, mt: 18 });
const IW = I.ml + (I.x1 - I.x0) * I.S + 262, IH = I.mt + (I.z1 - I.z0) * I.S + 18;
const lampIn = lamps.filter((l) => l.clean && l.x > I.x0 + 0.8 && l.x < xE).sort((a, b) => a.x - b.x);
const hIn = hepa.map(([x]) => x).filter((x) => x > I.x0 && x < I.x1)[0];
const col18 = colsRow.find((c) => c[0] > 17 && c[2] < 19);
const lvIn = levelLabels(I, [
  { z: SLAB, n: f2(SLAB), t: '楼板底' },
  ...(hIn != null ? [{ z: CT + 0.3, n: f2(CT + 0.3), t: '高效箱顶', from: hIn + 0.3 }] : []),
  { z: BEAM, n: f2(BEAM), t: `梁底 = 吊顶上沿（实测梁底 ${f2(BEAM_MEAS)}）`, hot: 1, from: col18 ? col18[2] : null },
  { z: CH, n: f2(CH), t: `吊顶底 · 离主梁顶 ${cm(CH - z.gir1)} cm`, hot: 1, from: xE },
  { z: CH - 0.03, n: f2(CH - 0.03), t: `灯 / 送风口面 · 离主梁顶 ${cm(CH - 0.03 - z.gir1)} cm`, hot: 1, from: lampIn.length ? lampIn[lampIn.length - 1].x + lampIn[lampIn.length - 1].w / 2 : null },
  { z: z.gir1, n: f2(z.gir1), t: '行车主梁顶', from: c1.rails[1] + 0.05 },
  { z: z.car1, n: f2(z.car1), t: '端梁顶', from: c1.rails[1] + 0.13 },
  { z: z.gir0, n: f2(z.gir0), t: '主梁底 / 葫芦挂点' },
  { z: z.rail, n: f2(z.rail), t: '轨顶', from: c1.rails[1] + 0.03 },
  { z: z.beam1, n: `${f2(z.beam0)}–${f2(z.beam1)}`, t: '轨道梁（坐柱子牛腿）', from: c1.rails[1] + 0.09 },
], 12.5, 17);
const inIn = [
  T(I, (c1.rails[1] - 1.6), z.gir0 + 0.2, '行车 1 主梁', 13, 'lab ink'),
  col18 ? T(I, (col18[0] + col18[2]) / 2, 3.55, '18 号柱', 13, 'lab on') : '',
  col18 ? T(I, (col18[0] + col18[2]) / 2 + 0.55, 4.82, '梁（位置 / 宽度示意）', 12, 'lab', 'start') : '',
  T(I, (xp1 + I.x1) / 2, 3.9, '东侧通道', 13, 'lab'),
  T(I, (xp1 + I.x1) / 2, 3.72, '不做吊顶', 12, 'lab mut'),
  T(I, xp0 - 0.08, 3.55, '洁净隔墙', 12.5, 'lab', 'end'),
  hIn != null ? T(I, hIn, CT + 0.86, '风管接口（暖通定）', 12, 'lab mut') : '',
  hIn != null ? T(I, hIn + 0.42, CT + 0.12, '高效箱', 12.5, 'lab', 'start') : '',
  T(I, 20.35, 4.95, `梁与梁之间约 ${(SLAB - BEAM).toFixed(1)} m`, 13, 'lab'),
  T(I, 20.35, 4.73, '风管、喷淋管、线槽都只能走这里', 12, 'lab mut'),
  lampIn.length ? T(I, lampIn[lampIn.length - 1].x, CH - 0.22, '吸顶洁净灯', 12.5, 'lab') : '',
];
const svgIn = `<svg viewBox="0 0 ${Math.round(IW)} ${Math.round(IH)}" role="img" aria-label="吊顶层放大：行车主梁顶 4.18、灯和送风口面 4.22、吊顶 4.25 到 4.30、最低梁底 4.30、楼板底 5.32" class="sec">
<defs><clipPath id="ci"><rect x="${I.ml}" y="${I.mt}" width="${(I.x1 - I.x0) * I.S}" height="${(I.z1 - I.z0) * I.S}"/></clipPath>
<pattern id="hatch2" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="hl" x1="0" y1="0" x2="0" y2="7"/></pattern></defs>
<rect class="frame" x="${I.ml}" y="${I.mt}" width="${(I.x1 - I.x0) * I.S}" height="${(I.z1 - I.z0) * I.S}"/>
${prims(I, 'ci').replace(/class="slab"/g, 'class="slab s2"')}${inIn.join('')}${lvIn}</svg>`;

// ---- 文字部分（数都从模型取）
const lampsClean = lamps.filter((l) => l.clean).length;
const ladder = [
  ['st', '结构', [[f2(SLAB), '楼板底（匠芯实测）'], [f2(BEAM), `最低梁底（你们给的数；实测 ${f2(BEAM_MEAS)}）`]]],
  ['ceil', '吊顶层 · 洁净区', [[`${f2(CH)}–${f2(CT)}`, '洁净吊顶'], [`${f2(CH - 0.03)}–${f2(CH)}`, '吸顶洁净灯、高效送风口面板'], [`${f2(CT)}–${f2(CT + 0.3)}`, `高效箱（${C.hepa.length} 个，在梁间）`], ['吊顶面', '喷淋、烟感（待消防设计，模型里没有）']]],
  ['crane', '行车层', [[`${f2(z.gir0)}–${f2(z.gir1)}`, g3.gantry ? '主梁（行车 1、2、龙门架）' : '主梁（行车 1、2、3）'], [`${f2(z.car0)}–${f2(z.car1)}`, '端梁'], [`${f2(z.beam0)}–${f2(z.rail)}`, '轨道梁 + 轨'], [`${f2(z.beam0 - 0.4)}–${f2(z.beam0)}`, g3.postMask ? '柱子牛腿（行车 1、2，行车 3 东轨）' : '柱子牛腿（行车 1、2）'], ...(g3.posts ? [[`0–${f2(z.beam0)}`, g3.postMask ? '行车 3 西轨独立钢柱（东轨坐东墙壁柱牛腿）' : '行车 3 落地独立钢柱']] : []), [f2(z.hook), '吊钩收到最高']]],
  ['pipe', '管线层', [[`${f2(util.z0)}–${f2(util.z1)}`, `供料管廊（料管 ${f2(util.h)}、冷却水、压缩空气、桥架）`], ['1.30–2.03', '每台机的阀组'], ['0–3.10', '回风柱（中间两列柱子包一圈）']]],
  ['mach', '设备层', [[`${f2(minH)}–${f2(maxH)}`, '注塑机（含料斗）'], [`≈ 机高 + 0.28`, `机械手（450T ${f2(A.H + 0.28)}）`], ['1.85', '电控柜'], ['1.50–1.75', '装箱架、视觉罩'], [f2(amrSpec.H), 'AMR'], ['0.62 / 0.90', '缓存架面 / 箱顶'], ['2.00', '模仓模具架']]],
  ['grille', '墙脚 / 隔墙', [['0.10–0.60', '低位回风口（西墙、隔墙、回风柱）'], ['1.00–2.20', '隔墙观察窗'], [`0–${f2(CH)}`, '洁净隔墙（到吊顶）']]],
];
const ladderHtml = ladder.map(([k, name, rows]) => `<div class="layer"><div class="lh"><span class="sw ${k}"></span>${esc(name)}</div><dl>${rows.map(([h, t]) => `<dt>${esc(h)}</dt><dd>${esc(t)}</dd>`).join('')}</dl></div>`).join('');
const acInHall = fit.ac.length;

const watch = [
  `<b>梁位、梁宽要现场量。</b>吊顶上沿就贴着最低梁底，高效箱、风管、喷淋管、线槽只能在梁与梁之间那约 ${(SLAB - BEAM).toFixed(1)} m 里走。`,
  `<b>行车主梁顶离吊顶只有 ${cm(CH - z.gir1)} cm，离灯 ${cm(CH - 0.03 - z.gir1)} cm。</b>先装行车，按行车实际最高点再定吊顶标高。`,
  `<b>空调：</b>洁净区靠吊顶高效送风口送风、墙脚和回风柱回风；机组、风管你们定做，图上没画。匠芯原图 1F 的 ${acInHall} 台天花机面板约 ${f2(fit.h)} m，比行车主梁顶低，不能照原图装。`,
  `<b>450T 模具吊出拉杆只余约 ${cm(mA ? mA.lift : 0)} cm</b>，也不能从机台顶上平移（吊钩最高 ${f2(z.hook)}，模具尺寸是估的，按实模核）。`,
];
const chips = [
  [`${cm(CH - z.gir1)} cm`, '行车主梁顶 → 吊顶底'],
  ['0 cm', `吊顶上沿 → 最低梁底（按实测梁底 ${f2(BEAM_MEAS)} 有 ${cm(BEAM_MEAS - CT)} cm）`],
  [`${(SLAB - BEAM).toFixed(1)} m`, '梁间夹层：风管 / 喷淋 / 线槽'],
];

const html = `<title>注塑1F 高度层级</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* 版式：一张工程剖面为主，上面三个关键间隙，下面放大图 + 分层表。颜色按「层」分，图、图例、表同一套 */
:root{
  --bg:#f3f5f4; --paper:#ffffff; --fg:#1b2220; --muted:#5f6a65; --line:#cfd6d2;
  --st:#a3aaa6; --st2:#d3d8d5; --ceil:#7fb0d3; --ceilf:#d9e9f5; --lamp:#f1c21b; --crane:#e8962a; --runway:#56616b;
  --pipe:#2e9d6d; --mach:#4f6d8a; --mach2:#91a8bd; --mould:#24323f; --cell:#bfcad3; --amr:#2f6fd0; --wrap:#e7ece9; --grille:#3d4844;
  --hot:#c2410c; --accent:#1f6f9f; --ink:#1b2220;
  --sans:"PingFang SC","Microsoft YaHei","Noto Sans SC","Hiragino Sans GB",system-ui,sans-serif;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#111514; --paper:#181d1c; --fg:#e2e8e5; --muted:#99a49f; --line:#36403c;
  --st:#727b77; --st2:#3c4542; --ceil:#6aa6cf; --ceilf:#1f3446; --lamp:#f5d04a; --crane:#f0a640; --runway:#9aa6b1;
  --pipe:#43c08a; --mach:#6d8fb0; --mach2:#3f566b; --mould:#c3d3e1; --cell:#46545f; --amr:#5d95ec; --wrap:#28302e; --grille:#aab6b0;
  --hot:#fb8b4b; --accent:#6cb6e3; color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#111514; --paper:#181d1c; --fg:#e2e8e5; --muted:#99a49f; --line:#36403c;
  --st:#727b77; --st2:#3c4542; --ceil:#6aa6cf; --ceilf:#1f3446; --lamp:#f5d04a; --crane:#f0a640; --runway:#9aa6b1;
  --pipe:#43c08a; --mach:#6d8fb0; --mach2:#3f566b; --mould:#c3d3e1; --cell:#46545f; --amr:#5d95ec; --wrap:#28302e; --grille:#aab6b0;
  --hot:#fb8b4b; --accent:#6cb6e3; color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:var(--sans);font-size:15px;line-height:1.6;font-variant-numeric:tabular-nums}
.wrap{max-width:1380px;margin:0 auto;padding-block:28px 48px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:grid;gap:22px}
header{display:grid;gap:8px}
.eyebrow{font-size:12.5px;letter-spacing:.08em;color:var(--muted)}
h1{font-size:28px;line-height:1.25;margin:0;text-wrap:balance;font-weight:700}
.lede{margin:0;max-width:62em;color:var(--fg)}
.chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:6px}
.chip{display:grid;gap:0;padding:8px 14px;border:1px solid var(--line);border-left:3px solid var(--hot);background:var(--paper);border-radius:4px;min-width:0}
.chip b{font-size:22px;line-height:1.2;color:var(--hot)}
.chip span{font-size:13px;color:var(--muted)}
figure{margin:0;background:var(--paper);border:1px solid var(--line);border-radius:6px;padding:14px 14px 10px;display:grid;gap:8px;min-width:0}
.scroll{overflow-x:auto}
svg.sec{display:block;width:100%;height:auto;min-width:980px}
figcaption{font-size:13px;color:var(--muted)}
figcaption b{color:var(--fg);font-weight:600}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--muted)}
.legend span{display:inline-flex;align-items:center;gap:6px}
.sw{display:inline-block;width:14px;height:10px;border-radius:2px;border:1px solid var(--line)}
.sw.st{background:var(--st)}.sw.ceil{background:var(--ceil)}.sw.lamp{background:var(--lamp)}.sw.crane{background:var(--crane)}.sw.pipe{background:var(--pipe)}.sw.mach{background:var(--mach)}.sw.amr{background:var(--amr)}.sw.grille{background:var(--grille)}.sw.cell{background:var(--cell)}
.two{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:22px;align-items:start}
@media (max-width:860px){.two{grid-template-columns:minmax(0,1fr)}}
h2{font-size:17px;margin:0 0 10px;font-weight:700}
.panel{background:var(--paper);border:1px solid var(--line);border-radius:6px;padding:16px 18px;min-width:0}
.layers{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px 22px}
.layer .lh{display:flex;align-items:center;gap:8px;font-weight:600;font-size:14px;margin-bottom:4px}
dl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:0;font-size:13.5px}
dt{color:var(--fg);font-weight:600;white-space:nowrap}
dd{margin:0;color:var(--muted)}
ol{margin:0;padding-left:1.3em;display:grid;gap:9px;font-size:14px}
ol b{font-weight:600}
.src{font-size:12.5px;color:var(--muted);margin:0}
/* SVG */
svg .lab{fill:var(--fg)} svg .lab.inv{fill:var(--paper);font-weight:600} svg .lab.ink{fill:var(--ink);font-weight:600} svg .lab.mut{fill:var(--muted)} svg .lab.on{fill:var(--fg);font-weight:600}
svg .axis{fill:var(--muted)} svg .tick{stroke:var(--muted);stroke-width:1}
svg .floor{stroke:var(--fg);stroke-width:2}
svg .zt,svg .zl{stroke:var(--muted);stroke-width:1} svg .zn{fill:var(--fg)} svg .zw{fill:var(--muted)}
svg .br{fill:none;stroke-width:1.5} svg .br.clean{stroke:var(--ceil)} svg .br.plain{stroke:var(--muted)}
svg .brt.clean{fill:var(--accent);font-weight:600} svg .brt.plain{fill:var(--muted)}
svg .guide{stroke:var(--muted);stroke-width:.8;stroke-dasharray:3 3;opacity:.7} svg .leader{fill:none;stroke:var(--muted);stroke-width:.8}
svg .lv{fill:var(--fg)} svg .lv .num{font-weight:700} svg .lv.hot{fill:var(--hot)}
svg .frame{fill:none;stroke:var(--line)}
svg .st{fill:var(--st)} svg .stb{fill:var(--st2)} svg .beam{fill:var(--st2);stroke:var(--st);stroke-width:1;stroke-dasharray:4 3}
svg .slab{fill:url(#hatch);stroke:var(--st);stroke-width:1} svg .slab.s2{fill:url(#hatch2)} svg .hl{stroke:var(--st);stroke-width:1.2}
svg .wrap{fill:var(--wrap);stroke:var(--st2);stroke-width:1} svg .grille{fill:var(--grille)}
svg .ceil{fill:var(--ceilf);stroke:var(--ceil);stroke-width:1.2} svg .part{fill:var(--ceil)} svg .win{fill:none;stroke:var(--ceil);stroke-width:1;stroke-dasharray:3 2}
svg .hepa{fill:var(--ceilf);stroke:var(--ceil);stroke-width:1} svg .hface{fill:var(--paper);stroke:var(--ceil);stroke-width:1} svg .duct{fill:none;stroke:var(--ceil);stroke-width:1;stroke-dasharray:3 2}
svg .lamp{fill:var(--lamp);stroke:var(--fg);stroke-width:.5} svg .glow{fill:var(--lamp);opacity:.13} svg .chain{stroke:var(--muted);stroke-width:.8;stroke-dasharray:2 2}
svg .crane{fill:var(--crane)} svg .crane2{fill:var(--crane);opacity:.75} svg .hoist{fill:var(--runway)} svg .rope{stroke:var(--runway);stroke-width:1.2} svg .hook{fill:var(--runway)}
svg .runway{fill:var(--runway)} svg .rail{fill:var(--fg)} svg .wheel{fill:var(--runway)}
svg .rack{fill:none;stroke:var(--pipe);stroke-width:1.5} svg .rackF{fill:var(--runway)} svg .valve{fill:none;stroke:var(--pipe);stroke-width:1;stroke-dasharray:2 2}
svg .pW{fill:var(--amr)} svg .pR{fill:#d9534f} svg .pY{fill:var(--lamp)} svg .pG{fill:var(--pipe)}
svg .mach{fill:var(--mach)} svg .mach2{fill:var(--mach2);stroke:var(--mach);stroke-width:1} svg .tie{stroke:var(--mach);stroke-width:2}
svg .mould{fill:var(--mould)} svg .cab{fill:var(--mach);opacity:.55} svg .robot{fill:var(--crane);stroke:var(--runway);stroke-width:.6}
svg .cell{fill:var(--cell)} svg .cellL{stroke:var(--cell);stroke-width:2} svg .tote{fill:var(--amr);opacity:.55}
svg .amr{fill:var(--amr)} svg .mrack{fill:var(--runway)}
svg .person{fill:var(--muted)} svg .personL{stroke:var(--muted);stroke-width:2.2;stroke-linecap:round}
</style>
<div class="wrap">
<header>
  <div class="eyebrow">稔田 26栋1F · 注塑车间 · 高度层级草图</div>
  <h1>从地面到楼板底，每一层放什么</h1>
  <p class="lede">从下往上：注塑机最高 ${f2(maxH)}、机械手到约 ${f2(maxH + 0.28)} → 供料管廊 ${f2(util.z0)}–${f2(util.z1)} → 行车 ${f2(z.beam0 - 0.4)}–${f2(z.gir1)} → 洁净吊顶 ${f2(CH)}（灯、送风口在吊顶面）→ 最低梁底 ${f2(BEAM)} → 楼板底 ${f2(SLAB)}。吊顶这一层最挤：</p>
  <div class="chips">${chips.map(([n, t]) => `<div class="chip"><b>${esc(n)}</b><span>${esc(t)}</span></div>`).join('')}</div>
</header>
<figure>
  <div class="scroll">${svgMain}</div>
  <div class="legend"><span><i class="sw st"></i>结构</span><span><i class="sw ceil"></i>洁净吊顶 / 送风 / 隔墙</span><span><i class="sw lamp"></i>灯</span><span><i class="sw crane"></i>行车 / 机械手</span><span><i class="sw pipe"></i>供料管廊</span><span><i class="sw mach"></i>注塑机</span><span><i class="sw cell"></i>取件 / 装箱单元</span><span><i class="sw amr"></i>AMR / 料箱</span><span><i class="sw grille"></i>低位回风口</span></div>
  <figcaption><b>东西向剖面，向北看</b>：A02 450T / B02 130T 这一跨，柱子是南起第 5 排。竖向、横向同一比例（1 格 = 1 m）。行车画在停放位、吊钩收到最高；梁只画了柱子上方（示意）。</figcaption>
</figure>
<figure>
  <div class="scroll">${svgIn}</div>
  <figcaption><b>吊顶层放大</b>（行车 1 东头、18 号柱、东隔墙，${f2(I.z0)}–${f2(I.z1)} m）：主梁顶 ${f2(z.gir1)}、灯和送风口面 ${f2(CH - 0.03)}、吊顶 ${f2(CH)}–${f2(CT)}、梁底 ${f2(BEAM)} 挤在 ${cm(BEAM - z.gir1)} cm 里。</figcaption>
</figure>
<div class="two">
  <section class="panel"><h2>每一层的高度（m）</h2><div class="layers">${ladderHtml}</div></section>
  <section class="panel"><h2>要盯的事</h2><ol>${watch.map((w) => `<li>${w}</li>`).join('')}</ol></section>
</div>
<p class="src">数据：8775 三维模型（2026-12-04）。行车${g3.gantry ? '、龙门架' : ''}、机械手、模具的高度是估的，待厂家；梁底按 ${f2(BEAM)}（实测最低 ${f2(BEAM_MEAS)}），楼板底按匠芯实测 ${f2(SLAB)}；梁的位置和宽度是示意。洁净区里这一跨 ${lampsClean} 盏灯都是吸顶洁净灯（行车调整清单）。</p>
</div>`;
fs.writeFileSync(OUT, html);
// 本地直接打开用的完整版（带 doctype / charset；发布到 Artifact 用上面那份，平台自己包外壳）
if (process.env.OUT_FULL) fs.writeFileSync(process.env.OUT_FULL, `<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n${html.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', '').replace('<style>', '<style>\nbody{margin:0}')}\n</html>\n`);
console.log('written', OUT, html.length, 'chars; lamps', lamps.length, 'hepa', hepa.length, 'mouldA', mA && [mA.lift, mA.over], 'mouldB', mB && [mB.lift, mB.over]);
