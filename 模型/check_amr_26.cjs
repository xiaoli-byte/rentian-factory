// 用法：先构建后端（node 无人仓储系统/server/node_modules/@nestjs/cli/bin/nest.js build），再 node 模型/check_amr_26.cjs
// 12-03 晚「无尘车间方案的过道需要满足AMR的条件」：海柔 A3-G-E2 车宽 0.9、原地转身 Ø1.65；ISO 3691-4 表 A.1 车身一侧离固定结构 > 0.5 m 给人躲。
// 输出：直段两侧净距（< 0.5 m 的逐类列出）、各原地转向点转身圆余量（要求 ≥ 0.1 m，我定的余量，待海柔确认）、停靠点车身到缓存架面距离（侧向取放）
const path = require('path');
const j = process.argv[2] ? require(path.resolve(process.argv[2])) : require(path.resolve(__dirname, '../无人仓储系统/server/dist/layout/layout.js')).layoutJson();
const OY = j.B26.oy, HW = 0.45, HL = 0.825, R = 0.825;
const ob = [];   // [name, x0, y0, x1, y1, fixed?]
const add = (n, r, fixed = true) => ob.push([n, Math.min(r[0], r[2]), Math.min(r[1], r[3]), Math.max(r[0], r[2]), Math.max(r[1], r[3]), fixed]);
for (const c of j.COLS26) add('柱', [c[0], c[1] + OY, c[2], c[3] + OY]);
const S = j.SHELL26; add('外墙W', [-1, -30, 0.2, 20.07]); add('外墙E', [26.85, -30, 28, 20.07]); add('外墙S', [-1, -31, 28, -29.8]);
for (const p of j.PART26) if (!(p.z0 > 1.7)) add(p.name, p.rect);
for (const r of j.ROOMS26) if (r.kind !== 'open') for (const q of r.rects) add(r.name, q);
for (const w of (j.FIRE26?.walls || [])) if (!(w.z0 > 1.7)) add('原材料仓墙', w.rect);
add('供料间', j.RAW26.rect);
for (const c of j.CARGO26) if (!(c.z0 > 1.7)) add(c.name, c.rect);   // 12-04 下午 架高的输送线货淋门（底 2.2 m）不挡车
for (const c of j.cells) {
  const x0 = c.d > 0 ? c.wx : c.wx - c.L, x1 = c.d > 0 ? c.wx + c.L : c.wx;
  add(c.id + ' 机身', [x0, c.yc - c.W / 2, x1, c.yc + c.W / 2]);
  add(c.id + ' 输送线', [c.c0, c.ly - 0.28, c.ce, c.ly + 0.28]);
  add(c.id + ' 装箱位', [c.xb - 0.42, c.ly - 0.45, c.xb + 0.42, c.ly + 0.45]);
  add(c.id + ' 缓存架', [c.xs - 0.35, c.ly - 0.47, c.xs + 0.35, c.ly + 0.47]);
}
const LC = j.LINK_CONV; add('连廊输送线', [LC.x - LC.w / 2, LC.y26, LC.x + LC.w / 2, LC.y26 + 3]);
// 12-04 下午 充电位挪西北角、车头朝南：桩在 (x, py)；停着的车（车身 0.9 × 1.65）也算障碍，转向点不算自己那个车位
for (const q of j.AMR_QUEUE) add('充电桩', q.cx != null ? [q.cx - 0.12, q.y - 0.3, q.cx + 0.15, q.y + 0.3] : (q.ay != null && q.ay < q.y ? [q.x - 0.3, q.py - 0.12, q.x + 0.3, q.py + 0.15] /* 12-04 晚 车头朝北 */ : [q.x - 0.3, q.py - 0.15, q.x + 0.3, q.py + 0.12]));
j.AMR_QUEUE.forEach((q, i) => { if (q.cx == null && q.ay != null) add('停着的车 ' + i, [q.x - HW, q.y - HL, q.x + HW, q.y + HL], false); });
const dRect = (x, y, o) => Math.hypot(Math.max(o[1] - x, 0, x - o[3]), Math.max(o[2] - y, 0, y - o[4]));
const f = (v) => v.toFixed(2);
// 1) 直段：车身扫过的带子，左右两侧到最近障碍的净距
const L = j.AMR_LOOP.concat([j.AMR_LOOP[0]]);
console.log('== 直段（车身两侧净距，m；只算车身长度范围内正对着的障碍）');
for (let i = 0; i < L.length - 1; i++) {
  const [a, b] = [L[i], L[i + 1]], horiz = Math.abs(a[1] - b[1]) < 1e-6;
  const lo = horiz ? Math.min(a[0], b[0]) : Math.min(a[1], b[1]), hi = horiz ? Math.max(a[0], b[0]) : Math.max(a[1], b[1]);
  const c = horiz ? a[1] : a[0];
  const sides = { neg: [9, ''], pos: [9, ''] };
  const hits = [];
  for (const o of ob) {
    const s0 = horiz ? o[1] : o[2], s1 = horiz ? o[3] : o[4], t0 = horiz ? o[2] : o[1], t1 = horiz ? o[4] : o[3];
    if (s1 <= lo - HL + 1e-6 || s0 >= hi + HL - 1e-6) continue;   // 车身沿行进方向够不着
    if (t1 <= c - HW) { const g = c - HW - t1; if (g < sides.neg[0]) sides.neg = [g, o[0]]; if (g < 0.5) hits.push(['neg', g, o[0], f(s0) + '–' + f(s1)]); }
    else if (t0 >= c + HW) { const g = t0 - c - HW; if (g < sides.pos[0]) sides.pos = [g, o[0]]; if (g < 0.5) hits.push(['pos', g, o[0], f(s0) + '–' + f(s1)]); }
    else hits.push(['撞', 0, o[0], f(s0) + '–' + f(s1)]);
  }
  const nm = horiz ? ['南', '北'] : ['西', '东'];
  console.log(`段${i} ${horiz ? 'y' : 'x'}=${f(c)} ${f(lo)}→${f(hi)}：${nm[0]}侧最近 ${f(sides.neg[0])}（${sides.neg[1]}），${nm[1]}侧最近 ${f(sides.pos[0])}（${sides.pos[1]}）`);
  const agg = {};
  for (const h of hits) { const k = h[0] + h[2].replace(/^[AB]\d\d /, '').replace(/^柱$/, '柱'); (agg[k] = agg[k] || []).push(h); }
  for (const k in agg) { const hs = agg[k].sort((p, q) => p[1] - q[1]); console.log(`    ${hs[0][0] === '撞' ? '撞' : nm[hs[0][0] === 'neg' ? 0 : 1] + '侧'} <0.5 m：${hs.length} 处 ${hs[0][2]} 最近 ${f(hs[0][1])} @${hs[0][3]}`); }
}
// 2) 原地转向点：Ø1.65 圆的余量
const pts = [];
for (let i = 0; i < j.AMR_LOOP.length; i++) pts.push(['拐角' + i, j.AMR_LOOP[i]]);
j.AMR_QUEUE.forEach((q, i) => pts.push(['进充电位 ' + i + (q.ay != null ? ' x' + q.x : ' y' + q.y), [q.ax, q.ay ?? q.y], '停着的车 ' + i]));
for (const c of j.cells) if (!c.stop || Math.abs(Math.abs(c.stop.yaw) - Math.PI / 2) > 0.01) pts.push(['停靠转向 ' + c.id, [c.stop.x, c.stop.y]]);
console.log('\n== 原地转向点（Ø1.65 圆边到最近障碍，m）');
for (const [n, p, self] of pts) {
  const near = ob.filter((o) => o[0] !== self).map((o) => [dRect(p[0], p[1], o) - R, o[0]]).sort((a, b) => a[0] - b[0]).slice(0, 3);
  console.log(`${n} (${f(p[0])}, ${f(p[1])} = ly ${f(p[1] - OY)})：` + near.map((x) => `${f(x[0])} ${x[1]}`).join('；'));
}
// 3) 侧向取放：车身边到缓存架面
console.log('\n== 停靠点：车身边到缓存架面（侧向取放）');
const gaps = j.cells.map((c) => { const face = c.lane === 'east' ? c.xs + 0.35 : c.xs - 0.35; return [c.id, Math.abs(c.stop.x - face) - HW]; });
console.log(gaps.map((g) => g[0] + ' ' + f(g[1])).join('，'));
