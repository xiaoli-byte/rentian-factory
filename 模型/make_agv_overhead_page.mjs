// 楼上送料三方案对比 → 网页（本地单文件 + 发布用片段）和打印版（转 PDF 用）。2026-12-03
// 数字全部取自 Excel 重算后的《楼上送料三方案成本对比_20261202.xlsx》（openpyxl 写的公式没有缓存值，必须让 Excel 算）：
//   1. python -X utf8 模型/make_agv_overhead_cost.py <xlsx>，再按 DLP 写回法另存明文；
//   2. PowerShell 内联 Excel COM（只读、CalculateFull、不保存）把「结论 / 运量与台数 / 费用对比 / 参数 / 价格出处」五页的单元格文本导成 JSON
//      （每页一个二维数组，结论 1–30 行 A–E，运量与台数 4–28 行 A–O，费用对比 4–28 行 A–Q，参数 3–30 行 A–D，价格出处 3–22 行 A–I）；
//   3. node 模型/make_agv_overhead_page.mjs <values.json> <输出目录> <文件名前缀>
//      → <前缀>.html（本地单文件，离线能打开）、<前缀>_artifact.html（发布网页用，不带 html/head/body）、<前缀>_print.html（明细全展开，转 PDF 用）；
//   4. node 施工计划/脚本/make_checklist_pdf.mjs <前缀>_print.html <前缀>.pdf
// 输出在本机是密文，交付前按 DLP 写回法另存明文。
import fs from 'node:fs';
import path from 'node:path';

const [, , SRC, OUTDIR, BASE] = process.argv;
if (!SRC || !OUTDIR || !BASE) {
  console.error('用法：node make_agv_overhead_page.mjs <values.json> <输出目录> <文件名前缀>');
  process.exit(1);
}
const D = JSON.parse(fs.readFileSync(SRC, 'utf8'));

// ---------------------------------------------------------------- 取数
const num = (s) => {
  const t = String(s ?? '').replace(/[,\s]/g, '').replace(/\.$/, '');
  if (t === '' || t === '-') return 0;
  const v = Number(t);
  if (!Number.isFinite(v)) throw new Error('不是数字：' + s);
  return v;
};
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const find = (sheet, test, what) => {
  const r = D[sheet].find(test);
  if (!r) throw new Error(`「${sheet}」找不到 ${what}`);
  return r;
};
const byA = (sheet, label) => find(sheet, (r) => r[0] === label, label);
const byB = (sheet, prefix) => find(sheet, (r) => (r[1] || '').startsWith(prefix), prefix);
const wan = (v) => (v / 10000).toFixed(1);
const rng = (a, b, f = (x) => String(x)) => (a === b ? f(a) : `${f(a)}–${f(b)}`);
const fmt = (v) => v.toLocaleString('en-US', { maximumFractionDigits: 2 });

const tot = byB('费用对比', '设备已知部分合计');
const TOT = [0, 1, 2].map((i) => [num(tot[9 + 2 * i]), num(tot[10 + 2 * i])]);
const tbdRow = byB('费用对比', '待询价的项数');
const TBDN = [0, 1, 2].map((i) => num(tbdRow[9 + 2 * i]));
const cmp = (p) => { const r = byB('费用对比', p); return [num(r[11]), num(r[12])]; };
const D21 = cmp('方案二 − 方案一');
const D31 = cmp('方案三 − 方案一');
const D23 = cmp('方案二 − 方案三');
const ITEMS = D['费用对比'].filter((r) => /^\d+$/.test(r[0]));

const q3 = (label) => { const r = byA('运量与台数', label); return [2, 3, 4].map((c) => num(r[c])); };
const AGV = q3('潜伏车台数');
const PPL = q3('搬运工人数');
const PTRUCK = q3('电动搬运车');
const RACK = q3('料架 / 物流台车（装料箱）');
const PALR = q3('托盘架');
const L26 = q3('26栋货梯');
const L28 = q3('28栋货梯');
const V = D['运量与台数'];
const vEnd = V.findIndex((r) => r[0] === '合计');
const VOL = V.slice(1, vEnd).filter((r) => r[0]);
const VT = V[vEnd];
const TRIPS1 = [num(VT[9]), num(VT[10])];
const TRIPS23 = [num(VT[11]), num(VT[12])];

const PAR = Object.fromEntries(D['参数'].slice(1).filter((r) => r[0]).map((r) => [r[0], r[1]]));
const par = (k) => { if (!(k in PAR)) throw new Error('参数页找不到 ' + k); return num(PAR[k]); };
const RAIL = par('天车轨道总长');
const CARTS = par('天车小车');
const STN = par('线头接料台');
const NVL = par('垂直输送机');
const HOLES = par('垂直输送机楼板开洞');
const LAMPS = par('天车避让要挪的灯');
const SPARE = par('备用潜伏车');

const SRCS = D['价格出处'].filter((r) => /^S\d+$/.test(r[0]));
const price = (id) => num(find('价格出处', (r) => r[0] === id, id)[2]);
const AGV_LO = price('S1');
const AGV_HI = price('S3');

const HOW = byA('结论', '怎么送').slice(1, 4);
const TBD = byA('结论', '待询价').slice(1, 4);
TBD[1] = TBD[1].replace(/^同左\s*\+\s*/, TBD[0] + '；加 ');
const TODO = find('结论', (r) => r[0].startsWith('要厂家确认'), '要厂家确认')[0].replace(/^要厂家确认 \/ 报价：/, '');
const SKIP = find('结论', (r) => r[0].startsWith('没算'), '没算')[0].replace(/^没算：/, '');

// ---------------------------------------------------------------- 文案片段
const SCH = [
  { k: 's1', no: '一', name: '潜伏车' },
  { k: 's2', no: '二', name: '天车 + 潜伏车' },
  { k: 's3', no: '三', name: '天车' },
];
// 12-04：哪栋的料箱坐货梯看「运量与台数」的「料箱坐货梯」列（没有垂直输送机的楼 = 1）；两栋都有输送机时不提坐货梯
const LIFT_B = [...new Set(VOL.filter((r) => num(r[8]) > 0).map((r) => r[1] + '栋'))].join('、');
const VIA26 = LIFT_B ? ['', `${LIFT_B} 的料箱由潜伏车拉料架坐货梯到天车取箱点`, `${LIFT_B} 的料箱由人推物流台车坐货梯到天车取箱点`]
  : ['', '料箱两栋都经垂直输送机上楼', '料箱两栋都经垂直输送机上楼'];
const chip = (i) => `<span class="chip ${SCH[i].k}" aria-hidden="true">${SCH[i].no}</span>`;
const schName = (i) => `${chip(i)}<span>方案${SCH[i].no} ${SCH[i].name}</span>`;
const moneyRange = (lo, hi) => `${wan(lo)}–${wan(hi)}`;
const diffWord = ([a, b]) => (a < 0 && b < 0 ? `少 ${moneyRange(-a, -b)}` : a > 0 && b > 0 ? `多 ${moneyRange(a, b)}` : `${wan(a)} 至 ${wan(b)}`);

function racks(i) {
  const parts = [];
  if (RACK[i]) parts.push(`${i === 2 ? '物流台车' : '料架'} ${RACK[i]} 个`);
  if (PALR[i]) parts.push(`托盘架 ${PALR[i]} 个`);
  return parts.join('、') || '—';
}

const factsOf = (i) => [
  ['潜伏车', AGV[i] ? `${AGV[i]} 台（含 ${SPARE} 台备用）` : '—'],
  ['搬运工', PPL[i] ? `${PPL[i]} 人（电动搬运车 ${PTRUCK[i]} 台）` : '—'],
  ['天车', i === 0 ? '不装' : `${Math.round(RAIL)} m 轨道、${CARTS} 台小车、${STN} 个接料台；垂直输送机 ${NVL} 台`],
  ['架子 / 台车', racks(i)],
];
const laborOf = (i, print) => (PPL[i]
  ? `<p class="extra">另加 ${PPL[i]} 个人的工资：<b${print ? '' : ' id="labor"'}>工资待填</b></p>`
  : '');

// 打印版：三栏卡片在 A4 竖版上太窄，改成一张对照表（行 = 项目，列 = 方案）
function schemeTable() {
  const cols = [0, 1, 2];
  const facts = cols.map(factsOf);
  const rows = [
    ['怎么送', cols.map((i) => `<p>${esc(HOW[i])}</p>${VIA26[i] ? `<span class="small">${VIA26[i]}</span>` : ''}`)],
    ...facts[0].map(([k], j) => [k, cols.map((i) => esc(facts[i][j][1]))]),
    ['查得到价的设备', cols.map((i) => `<span class="big">${wan(TOT[i][0])}–${wan(TOT[i][1])}</span> 万元`)],
    ['还没报价', cols.map((i) => `<p>${TBDN[i]} 项：${esc(TBD[i])}</p>${laborOf(i, true)}`)],
  ];
  return `
    <div class="panel"><table class="sumtbl">
      <thead><tr><th scope="col"></th>${cols.map((i) => `<th scope="col">${chip(i)}方案${SCH[i].no} ${SCH[i].name}</th>`).join('')}</tr></thead>
      <tbody>${rows.map(([k, vs]) => `<tr><th scope="row">${k}</th>${vs.map((v, i) => `<td class="${SCH[i].k}">${v}</td>`).join('')}</tr>`).join('')}</tbody>
    </table></div>`;
}

function card(i, print) {
  const facts = factsOf(i);
  const labor = laborOf(i, print);
  return `
  <article class="card ${SCH[i].k}">
    <h3 class="hd">${schName(i)}</h3>
    <div class="how"><p>${esc(HOW[i])}</p>${VIA26[i] ? `<p class="small">${VIA26[i]}</p>` : ''}</div>
    <dl class="facts">${facts.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join('')}</dl>
    <div class="money"><p class="lbl">查得到价的设备</p><p class="big">${wan(TOT[i][0])}<span class="dash">–</span>${wan(TOT[i][1])}<small>万元</small></p></div>
    <div class="tbd"><p class="lbl">还没报价（${TBDN[i]} 项）</p><p>${esc(TBD[i])}</p>${labor}</div>
  </article>`;
}

// 区间条：0 到 MAX 万元
const MAXW = Math.ceil(Math.max(...TOT.map((t) => t[1])) / 10000 / 20) * 20;
const TICKS = Array.from({ length: MAXW / 20 + 1 }, (_, k) => k * 20);
const CHART_NOTE = [
  `另有 ${TBDN[0]} 项待询价`,
  `另有天车全套等 ${TBDN[1]} 项待询价`,
  `另有天车全套等 ${TBDN[2]} 项待询价，加 ${PPL[2]} 人工资`,
];
function bar(i) {
  const [lo, hi] = TOT[i].map((v) => v / 10000);
  const left = (lo / MAXW) * 100;
  const width = ((hi - lo) / MAXW) * 100;
  const narrow = width < 22;
  return `
    <div class="bl">${schName(i)}<span class="small">${CHART_NOTE[i]}</span></div>
    <div class="track"><div class="bar ${SCH[i].k}${narrow ? ' narrow' : ''}" style="left:${left.toFixed(2)}%;width:${width.toFixed(2)}%"><span class="v">${lo.toFixed(1)}–${hi.toFixed(1)}</span></div></div>`;
}

function cmpRow(a, b, d, text, extra = '') {
  return `
  <div class="r">
    <div class="pair">${chip(a)}<span>方案${SCH[a].no}</span><span class="vs">比</span>${chip(b)}<span>方案${SCH[b].no}</span></div>
    <p class="delta">${diffWord(d)}<small>万元</small></p>
    <div class="why"><p>${text}</p>${extra}</div>
  </div>`;
}

function calc(print) {
  if (print) {
    return `<p class="calc">工资待填：在网页版或 Excel 里填上就能算回本年数。</p>`;
  }
  return `
      <div class="calc">
        <label for="wage">搬运工每人每年人工成本</label>
        <span class="inp"><input id="wage" type="text" inputmode="numeric" autocomplete="off" placeholder="填数字"> 元</span>
        <output id="payback" for="wage">填上后算出几年回本</output>
      </div>`;
}

const NC = [
  ['每天坐货梯送料', [`${rng(...TRIPS1)} 趟（潜伏车）`, `${rng(...TRIPS23)} 趟（潜伏车）`, `${rng(...TRIPS23)} 趟（${LIFT_B ? '人推、人拉' : '人拉托盘、布卷'}）`]],
  ['26栋货梯被送料占用', L26.map((v) => `每小时约 ${v} 分钟`)],
  ['28栋货梯被送料占用', L28.map((v) => `每小时约 ${v} 分钟`)],
  ['进无尘组装车间', ['要进 28栋2F、26栋3F：门口做物料缓冲间，车和料架要清洁，要品质确认', '不进', '不进']],
  ['天花、楼板', ['不动', `天花吊轨道，挪 ${LAMPS} 盏灯，楼板开 ${HOLES} 个洞（要结构复核）`, '同方案二']],
];

function itemCell(r, i) {
  const q = num(r[4 + i]);
  if (!q) return '<td class="nil">—</td>';
  const unit = r[3];
  const qty = `<span class="q">${fmt(q)} ${esc(unit)}</span>`;
  if (r[15] === '待询价') return `<td>${qty}<span class="tbdchip">待询价</span></td>`;
  return `<td>${qty}<span class="a">${moneyRange(num(r[9 + 2 * i]), num(r[10 + 2 * i]))} 万</span></td>`;
}
function unitPrice(r) {
  if (r[15] === '待询价') return '<span class="tbdchip">待询价</span>';
  return `${fmt(num(r[7]))}–${fmt(num(r[8]))}`;
}
const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return ''; } };

// ---------------------------------------------------------------- 页面
const CSS = `
:root {
  /* 比选单：开头一段结论，三栏方案并排对照，一条刻度尺看钱，钱以外的差别一张表，明细收起来 */
  --bg: #EDF1F2; --paper: #FFFFFF; --ink: #15252B; --muted: #55666C; --line: #CAD5D8; --accent: #2D5566;
  --s1: #2B78AE; --s2: #7357B0; --s3: #B86F14; --on-s: #FFFFFF; --tbd: #75838A; --tbd-bg: #E6EBED;
  --note-bg: #FFF3CC; --note-ink: #5E4600;
  --font: "Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", system-ui, sans-serif;
  --num: "Bahnschrift", "DIN Alternate", "Roboto Condensed", "Arial Narrow", "Microsoft YaHei UI", sans-serif;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #0E1518; --paper: #162126; --ink: #E2EBED; --muted: #98A9AE; --line: #2B3B41; --accent: #86BACB;
    --s1: #5EA9DD; --s2: #A78DE0; --s3: #E4A24D; --on-s: #0E1518; --tbd: #8D9BA0; --tbd-bg: #222F34;
    --note-bg: #3A2F12; --note-ink: #F0D58E; color-scheme: dark;
  }
}
:root[data-theme="dark"] {
  --bg: #0E1518; --paper: #162126; --ink: #E2EBED; --muted: #98A9AE; --line: #2B3B41; --accent: #86BACB;
  --s1: #5EA9DD; --s2: #A78DE0; --s3: #E4A24D; --on-s: #0E1518; --tbd: #8D9BA0; --tbd-bg: #222F34;
  --note-bg: #3A2F12; --note-ink: #F0D58E; color-scheme: dark;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 15px/1.65 var(--font); }
[hidden] { display: none !important; }
p { margin: 0; }
.wrap { max-width: 1100px; margin: 0 auto; padding-block: 28px 48px;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px));
  display: grid; gap: 30px; }
.wrap > * { min-width: 0; }
.s1 { --c: var(--s1); } .s2 { --c: var(--s2); } .s3 { --c: var(--s3); }
.chip { display: inline-grid; place-items: center; width: 1.6em; height: 1.6em; border-radius: 5px; background: var(--c); color: var(--on-s);
  font-weight: 700; font-size: .9em; line-height: 1; flex: none; }
.small { display: block; font-size: 13px; color: var(--muted); font-weight: 400; }
.lbl { font-size: 12.5px; color: var(--muted); letter-spacing: .04em; }
h1, h2, h3 { text-wrap: balance; }
h2 { font-size: 18px; margin: 0 0 12px; display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
h2 .small { display: inline; font-size: 13px; }
.panel { background: var(--paper); border: 1px solid var(--line); border-radius: 10px; }

/* 抬头 */
header .eyebrow { font-size: 12.5px; letter-spacing: .1em; color: var(--muted); }
header h1 { font-size: clamp(26px, 4.2vw, 36px); line-height: 1.25; margin: 6px 0 8px; }
header .sub { color: var(--muted); max-width: 72ch; }

/* 结论 */
.verdict { padding: 20px 24px; display: grid; gap: 12px; }
.verdict h2 { margin: 0; }
.verdict ul { margin: 0; padding-left: 1.2em; display: grid; gap: 6px; max-width: 80ch; }
.verdict b { color: var(--accent); }
.next { background: var(--note-bg); color: var(--note-ink); border-radius: 8px; padding: 10px 14px; }

/* 三栏方案 */
.schemes { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); grid-template-rows: repeat(5, auto); column-gap: 16px; row-gap: 0; }
.card { grid-row: span 5; display: grid; grid-template-rows: subgrid; background: var(--paper); border: 1px solid var(--line); border-radius: 10px; padding: 0 18px; }
.card > * { padding-block: 12px; border-top: 1px solid var(--line); min-width: 0; }
.card > :first-child { border-top: 0; }
.card .hd { margin: 0; display: flex; align-items: center; gap: 10px; font-size: 17px; padding-block: 16px 12px; }
.card .how { display: grid; gap: 4px; }
.facts { margin: 0; display: grid; grid-template-columns: auto 1fr; gap: 4px 12px; align-content: start; }
.facts dt { color: var(--muted); font-size: 13.5px; white-space: nowrap; }
.facts dd { margin: 0; font-size: 14px; }
.money .big { font-family: var(--num); font-size: 32px; line-height: 1.2; font-weight: 600; color: var(--c); font-variant-numeric: tabular-nums; white-space: nowrap; }
.money .dash { margin: 0 .08em; }
.money small { font-family: var(--font); font-size: 13px; color: var(--muted); font-weight: 400; margin-left: 6px; }
.tbd { display: grid; gap: 4px; align-content: start; font-size: 14px; }
.tbd .extra { margin-top: 4px; background: var(--note-bg); color: var(--note-ink); border-radius: 6px; padding: 6px 10px; }

/* 区间条 */
.chart { padding: 20px 24px 16px; }
.bars { display: grid; grid-template-columns: 220px minmax(0, 1fr); column-gap: 18px; row-gap: 16px; align-items: center; }
.bl { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; font-weight: 600; }
.bl .small { flex-basis: 100%; padding-left: calc(1.6em * .9 + 8px); }
.track { position: relative; height: 34px; border-left: 1px solid var(--line); border-right: 1px solid var(--line);
  background-image: linear-gradient(to right, var(--line) 1px, transparent 1px); background-size: calc(100% / ${MAXW / 20}) 100%; }
.bar { position: absolute; top: 5px; bottom: 5px; background: var(--c); border-radius: 4px; }
.bar .v { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; color: var(--on-s);
  font-family: var(--num); font-size: 15px; font-weight: 600; white-space: nowrap; font-variant-numeric: tabular-nums; }
.bar.narrow .v { inset: 0 auto 0 100%; padding-left: 8px; color: var(--ink); }
.axis { position: relative; height: 20px; grid-column: 2; font-family: var(--num); font-size: 13px; color: var(--muted); }
.axis span { position: absolute; transform: translateX(-50%); }
.axis span:first-child { transform: none; }
.axis span:last-child { transform: translateX(-100%); }
.chart .foot { margin-top: 12px; font-size: 13.5px; color: var(--muted); max-width: 90ch; }

/* 两两比 */
.cmp .r { display: grid; grid-template-columns: 220px 190px minmax(0, 1fr); gap: 8px 18px; padding: 18px 24px; border-top: 1px solid var(--line); align-items: start; }
.cmp .r:first-child { border-top: 0; }
.pair { display: flex; align-items: center; gap: 6px; font-weight: 600; flex-wrap: wrap; }
.pair .vs { color: var(--muted); font-weight: 400; margin: 0 2px; }
.delta { font-family: var(--num); font-size: 24px; font-weight: 600; line-height: 1.3; white-space: nowrap; font-variant-numeric: tabular-nums; }
.delta small { font-family: var(--font); font-size: 13px; color: var(--muted); font-weight: 400; margin-left: 6px; }
.why { display: grid; gap: 10px; }
.calc { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; background: var(--note-bg); color: var(--note-ink); border-radius: 8px; padding: 10px 14px; }
.calc label { font-weight: 600; }
.calc .inp { white-space: nowrap; }
.calc input { width: 9em; font: inherit; font-family: var(--num); font-size: 16px; padding: 4px 8px; border: 1px solid var(--line); border-radius: 6px; background: var(--paper); color: var(--ink); }
.calc input:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
.calc output { font-weight: 600; }

/* 表 */
.scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th, td { text-align: left; vertical-align: top; padding: 10px 12px; border-bottom: 1px solid var(--line); }
thead th { font-size: 13px; color: var(--muted); font-weight: 600; white-space: nowrap; }
thead th .chip { margin-right: 6px; }
tbody th { font-weight: 600; white-space: nowrap; }
.nc { min-width: 640px; }
.nc td { width: 27%; }
.num, td.r { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.nil { color: var(--muted); }
.q { display: block; white-space: nowrap; }
.a { display: block; font-family: var(--num); font-variant-numeric: tabular-nums; white-space: nowrap; }
.tbdchip { display: inline-block; font-size: 12px; color: var(--tbd); background: var(--tbd-bg); border-radius: 4px; padding: 0 6px; white-space: nowrap; }
tfoot td, tfoot th { font-weight: 700; border-bottom: 0; }
.note { font-size: 13.5px; color: var(--muted); margin-top: 10px; max-width: 90ch; }

/* 明细 */
.details { display: grid; gap: 12px; }
details { background: var(--paper); border: 1px solid var(--line); border-radius: 10px; }
summary { list-style: none; cursor: pointer; padding: 14px 20px; font-weight: 600; display: flex; justify-content: space-between; gap: 12px; }
summary::-webkit-details-marker { display: none; }
summary::after { content: "展开"; color: var(--muted); font-weight: 400; font-size: 13px; white-space: nowrap; }
details[open] summary::after { content: "收起"; }
summary:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; border-radius: 10px; }
.dbody { padding: 0 20px 18px; display: grid; gap: 12px; }
.dbody table { font-size: 13.5px; }
.dbody ul { margin: 0; padding-left: 1.2em; display: grid; gap: 4px; }
.src td { min-width: 6em; }
.src .date { white-space: nowrap; }
.src a { color: var(--accent); }
footer { font-size: 13px; color: var(--muted); display: grid; gap: 4px; }

@media (max-width: 860px) {
  .bars { grid-template-columns: 170px minmax(0, 1fr); }
  .cmp .r { grid-template-columns: 1fr 1fr; }
  .cmp .why { grid-column: 1 / -1; }
}
@media (max-width: 640px) {
  .schemes { grid-template-columns: minmax(0, 1fr); }
  .card { margin-bottom: 14px; }
  .bars { grid-template-columns: minmax(0, 1fr); row-gap: 6px; }
  .track { margin-bottom: 10px; }
  .axis { grid-column: 1; }
  .cmp .r { grid-template-columns: minmax(0, 1fr); padding: 16px; }
  .verdict, .chart { padding: 16px; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }

@page { size: A4; margin: 12mm 11mm; }
@media print {
  :root:root:root {
    --bg: #FFFFFF; --paper: #FFFFFF; --ink: #15252B; --muted: #4F6067; --line: #C4D0D3; --accent: #2D5566;
    --s1: #2B78AE; --s2: #7357B0; --s3: #B86F14; --on-s: #FFFFFF; --tbd: #66747A; --tbd-bg: #E6EBED;
    --note-bg: #FFF3CC; --note-ink: #5E4600; color-scheme: light;
  }
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  body { font-size: 10pt; line-height: 1.55; }
  .wrap { max-width: none; padding: 0; gap: 16px; }
  header h1 { font-size: 22pt; }
  .money .big { font-size: 21pt; }
  .delta { font-size: 16pt; }
  .card .hd { font-size: 12.5pt; }
  .bars { grid-template-columns: 200px minmax(0, 1fr); }
  .cmp .r { grid-template-columns: 200px 150px minmax(0, 1fr); padding: 12px 16px; }
  .cmp .why { grid-column: auto; }
  .verdict, .chart { padding: 14px 18px; }
  .verdict ul { max-width: none; }
  .cmp .r, .verdict, .chart, tr, .bl, .track, h2 { break-inside: avoid; }
  h2 { break-after: avoid; }
  .details { break-before: page; }
  /* 滚动容器、网格在打印分页时会被截断，打印一律按普通块排 */
  .scroll { overflow: visible; }
  .details, .dbody, details { display: block; }
  .details > * + *, .dbody > * + * { margin-top: 10px; }
  summary { padding: 10px 16px; }
  summary::after, details[open] summary::after { content: none; }
  .dbody { padding: 0 16px 12px; }
  .wrap { gap: 12px; }
  .chart { padding: 12px 16px 10px; }
  .bars { row-gap: 8px; }
  .track { height: 28px; }
  .bar { top: 4px; bottom: 4px; }
  .chart .foot { margin-top: 6px; }
  .cmp .r { padding: 8px 14px; }
  .calc { padding: 6px 10px; }
  .nc th, .nc td { padding: 5px 8px; }
  .note { margin-top: 6px; }
  table, .dbody table { font-size: 8.8pt; }
  th, td { padding: 6px 8px; }
  .nc { min-width: 0; }
  .sumtbl { font-size: 9.5pt; }
  .sumtbl tbody th { width: 92px; color: var(--muted); font-weight: 600; white-space: normal; }
  .sumtbl td { width: 30%; }
  .sumtbl p { margin: 0; }
  .sumtbl .big { font-family: var(--num); font-size: 15pt; font-weight: 600; color: var(--c); white-space: nowrap; }
  .sumtbl .extra { margin-top: 4px; background: var(--note-bg); color: var(--note-ink); border-radius: 4px; padding: 3px 8px; }
  .src a { color: var(--ink); text-decoration: none; }
}
`;

function page(mode) {
  const print = mode === 'print';
  const verdict = `
  <section class="verdict panel" aria-labelledby="h-verdict">
    <h2 id="h-verdict">先看结论</h2>
    <ul>
      <li>三个方案差在<b>天车</b>和<b>人工</b>。天车查不到公开价，要天车厂家报价才能定哪个最省。</li>
      <li>天车全套（含楼板开洞、挪灯）报价<b>低于 ${moneyRange(-D21[0], -D21[1])} 万元</b>，方案二比方案一省；高于这个数，方案一省。</li>
      <li>方案三设备最省，但要 <b>${PPL[2]} 个人</b>专门送料；方案二比方案三多花的 ${moneyRange(D23[0], D23[1])} 万元，就是用 ${AGV[1]} 台潜伏车替掉这 ${PPL[2]} 个人。</li>
    </ul>
    <p class="next">下一步：请天车厂家、潜伏车厂家按本页的数量各报一次价；填上搬运工每人每年人工成本。</p>
  </section>`;

  const schemes = `
  <section aria-labelledby="h-sch">
    <h2 id="h-sch">三个方案<span class="small">数量按现行楼上布局和每天来料高值算</span></h2>
    ${print ? schemeTable() : `<div class="schemes">${[0, 1, 2].map((i) => card(i, print)).join('')}
    </div>`}
  </section>`;

  const chart = `
  <section class="chart panel" aria-labelledby="h-chart">
    <h2 id="h-chart">查得到价的设备<span class="small">万元，条的左端按低价算、右端按高价算</span></h2>
    <div class="bars">${[0, 1, 2].map(bar).join('')}
      <div class="axis" aria-hidden="true">${TICKS.map((t) => `<span style="left:${((t / MAXW) * 100).toFixed(2)}%">${t}</span>`).join('')}</div>
    </div>
    <p class="foot">低价和高价差这么多，主要是潜伏车：公开成交价 ${wan(AGV_LO).replace(/\.0$/, '')}–${wan(AGV_HI).replace(/\.0$/, '')} 万元/台。条里没有待询价的项，三个方案都还要加。</p>
  </section>`;

  const compare = `
  <section class="page2" aria-labelledby="h-cmp">
    <h2 id="h-cmp">两两怎么比<span class="small">只比查得到价的设备</span></h2>
    <div class="cmp panel">${
      cmpRow(1, 0, D21, `差在天车。天车全套（含楼板开洞、挪灯）报价低于这个数，方案二更省；高于这个数，方案一更省。两个方案的托盘架、货梯对接数量一样，不影响这个比较。`)
    }${
      cmpRow(1, 2, D23, `两个方案的天车一样。多出的钱买 ${AGV[1]} 台潜伏车、调度系统、充电桩${RACK[1] ? '和料架' : ''}，替掉方案三的 ${PPL[2]} 个搬运工。方案二还有托盘架、货梯对接、地面导航没报价，报价进来后差额更大。`, calc(print))
    }${
      cmpRow(2, 0, D31, `方案三不买潜伏车，但要加天车全套和 ${PPL[2]} 个人的工资。天车全套加上几年人工超过这个数，方案三就比方案一贵。`)
    }
    </div>
  </section>`;

  const nonCost = `
  <section aria-labelledby="h-nc">
    <h2 id="h-nc">钱以外的差别</h2>
    <div class="panel scroll">
      <table class="nc">
        <thead><tr><th scope="col"></th>${[0, 1, 2].map((i) => `<th scope="col">${chip(i)}方案${SCH[i].no} ${SCH[i].name}</th>`).join('')}</tr></thead>
        <tbody>${NC.map(([k, vs]) => `<tr><th scope="row">${k}</th>${vs.map((v) => `<td>${esc(v)}</td>`).join('')}</tr>`).join('')}</tbody>
      </table>
    </div>
    <p class="note">${LIFT_B ? `${LIFT_B} 的料箱三个方案都坐货梯，货梯停用楼上就断料` : '方案一所有料箱坐货梯，货梯停用楼上就断料；方案二、三的料箱走垂直输送机，货梯只送托盘、布卷'}；员工、成品托用梯没算。</p>
  </section>`;

  const assumptions = [
    `每天送料 ${par('每天送料时长')} 小时；来料按生产部 12-01《物料周转统计》的高值。`,
    `潜伏车、人工一趟都按 ${par('潜伏车一趟周期')} 分钟：1F 装好 → 等梯、坐货梯上楼 → 线头放下、带空的回 → 坐货梯下楼。`,
    `每个料架 / 物流台车装 ${par('每个料架 / 物流台车放标准料箱')} 个标准料箱（600×400×300）；旧周转箱 1 个折 ${par('每个旧周转箱折成标准料箱')} 个。`,
    `车和人最多忙 ${Math.round(par('忙闲上限（车和人）') * 100)}%；潜伏车另加 ${SPARE} 台备用，每 ${par('每个充电桩带几台车')} 台车配 1 个充电桩。`,
    `每趟占货梯 ${par('每趟占货梯')} 分钟（满的上楼、空的下楼）。`,
    `天车 ${RAIL} m 轨道、${CARTS} 台小车、${STN} 个接料台，是按三维页的示意路线量的，没经过厂家设计。`,
    `这些都能在 Excel「参数」页的黄色格子里改，改完自动重算。`,
  ];
  const volRows = VOL.map((r) => `<tr><th scope="row">${esc(r[0])}</th>
      <td class="r">${num(r[3]) ? rng(num(r[2]), num(r[3])) : '—'}</td>
      <td class="r">${num(r[5]) ? rng(num(r[4]), num(r[5])) : '—'}</td>
      <td class="r">${num(r[7]) ? fmt(num(r[7])) : '—'}</td>
      <td class="r">${num(r[10]) ? rng(num(r[9]), num(r[10])) : '—'}</td>
      <td class="r">${num(r[12]) ? rng(num(r[11]), num(r[12])) : '—'}</td></tr>`).join('');
  const op = print ? ' open' : '';

  const details = `
  <section class="details" aria-labelledby="h-det">
    <h2 id="h-det">明细<span class="small">${print ? '' : '点开看'}</span></h2>
    <details${op}>
      <summary>数量是怎么算的</summary>
      <div class="dbody">
        <ul>${assumptions.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>
        <div class="scroll"><table>
          <thead><tr><th scope="col">楼层 / 车间</th><th scope="col" class="num">托盘/天</th><th scope="col" class="num">布卷/天</th><th scope="col" class="num">标准料箱/天</th><th scope="col" class="num">方案一 趟/天</th><th scope="col" class="num">方案二、三 趟/天</th></tr></thead>
          <tbody>${volRows}</tbody>
          <tfoot><tr><th scope="row">合计</th><td class="r">${rng(num(VT[2]), num(VT[3]))}</td><td class="r">${rng(num(VT[4]), num(VT[5]))}</td><td class="r">${fmt(num(VT[7]))}</td><td class="r">${rng(...TRIPS1)}</td><td class="r">${rng(...TRIPS23)}</td></tr></tfoot>
        </table></div>
        <p class="note">一趟 = 送一个满的上去、带一个空的下来。${LIFT_B ? `方案二、三的料箱：有垂直输送机的楼不算趟数；${LIFT_B} 坐货梯到天车取箱点，算趟数。` : '方案二、三的料箱两栋都经垂直输送机上楼，不算趟数。'}</p>
      </div>
    </details>
    <details${op}>
      <summary>费用明细（${ITEMS.length} 项）</summary>
      <div class="dbody">
        <div class="scroll"><table>
          <thead><tr><th scope="col">项目</th><th scope="col" class="num">单价（元，低–高）</th>${[0, 1, 2].map((i) => `<th scope="col">${chip(i)}方案${SCH[i].no}</th>`).join('')}</tr></thead>
          <tbody>${ITEMS.map((r) => `<tr><th scope="row">${esc(r[1])}${r[2] ? `<span class="small">${esc(r[2])}</span>` : ''}</th><td class="r">${unitPrice(r)}</td>${[0, 1, 2].map((i) => itemCell(r, i)).join('')}</tr>`).join('')}</tbody>
          <tfoot><tr><th scope="row">查得到价的合计</th><td></td>${[0, 1, 2].map((i) => `<td><span class="a">${moneyRange(...TOT[i])} 万</span></td>`).join('')}</tr>
          <tr><th scope="row">待询价</th><td></td>${TBDN.map((n) => `<td>${n} 项</td>`).join('')}</tr></tfoot>
        </table></div>
        <p class="note">每格上一行是数量，下一行是金额（按低价–高价）。三个方案用同一档价格比。</p>
      </div>
    </details>
    <details${op}>
      <summary>价格出处（${SRCS.length} 条）</summary>
      <div class="dbody">
        <div class="scroll"><table class="src">
          <thead><tr><th scope="col">编号</th><th scope="col">名称 / 规格</th><th scope="col" class="num">价格</th><th scope="col">来源</th><th scope="col">日期</th><th scope="col">链接</th></tr></thead>
          <tbody>${SRCS.map((r) => `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}${r[8] ? `<span class="small">${esc(r[8])}</span>` : ''}</td><td class="r">${r[2] ? `${fmt(num(r[2]))} ${esc(r[3])}` : '<span class="tbdchip">没查到</span>'}</td><td>${esc(r[4])}</td><td class="date">${esc(r[5] || '—')}<span class="small">核对 ${esc(r[6])}</span></td><td>${r[7] ? `<a href="${esc(r[7])}" target="_blank" rel="noopener">${esc(host(r[7]))}</a>` : '—'}</td></tr>`).join('')}</tbody>
        </table></div>
        <p class="note">只收打开核对过的页面，搜索摘要不算，查不到的写待询价，不估价。</p>
      </div>
    </details>
    <details${op}>
      <summary>还要厂家确认的、没算进去的</summary>
      <div class="dbody">
        <p><b>要厂家确认、报价：</b>${esc(TODO)}</p>
        <p><b>没算：</b>${esc(SKIP)}</p>
      </div>
    </details>
  </section>`;

  const footer = `
  <footer>
    <p>数据：布局规划/楼上送料三方案成本对比_20261202.xlsx（2026-12-02）。改参数、看公式请打开这个 Excel。</p>
    <p>数量按 2026-12-02 的楼上布局；天车路线是示意，没经过厂家设计。价格只用公开成交价、挂牌价。</p>
  </footer>`;

  const script = print ? '' : `
<script>
(function () {
  var P = ${PPL[2]}, LO = ${D23[0]}, HI = ${D23[1]};
  var inp = document.getElementById('wage'), out = document.getElementById('payback'), lab = document.getElementById('labor');
  if (!inp || !out || !lab) return;
  function wan(v) { return (v / 10000).toFixed(1); }
  function upd(save) {
    var w = parseFloat(String(inp.value).replace(/[,，\\s]/g, ''));
    if (!(w > 0)) { out.textContent = '填上后算出几年回本'; lab.textContent = '工资待填'; return; }
    var y = P * w;
    lab.textContent = P + ' 人每年约 ' + wan(y) + ' 万元';
    out.textContent = P + ' 人每年约 ' + wan(y) + ' 万元；方案二多花的钱约等于 ' + (LO / y).toFixed(1) + '–' + (HI / y).toFixed(1) + ' 年人工';
    if (save) { try { localStorage.setItem('rt-agv3-wage', String(w)); } catch (e) {} }
  }
  try { var v = localStorage.getItem('rt-agv3-wage'); if (v) inp.value = v; } catch (e) {}
  inp.addEventListener('input', function () { upd(true); });
  upd(false);
})();
</script>`;

  const body = `
<div class="wrap">
  <header>
    <p class="eyebrow">凯颜集团 稔田厂区 · 楼上送料</p>
    <h1>楼上送料三方案对比</h1>
    <p class="sub">潜伏车、天车 + 潜伏车、天车三个方案，把物料从 1F 送到 26栋 2F/3F、28栋 2F 的线头。价格只用查得到的公开成交价、挂牌价，查不到的写待询价。</p>
  </header>
  ${verdict}
  ${schemes}
  ${chart}
  ${compare}
  ${nonCost}
  ${details}
  ${footer}
</div>${script}
`;
  const title = '<title>楼上送料三方案对比</title>';
  if (mode === 'artifact') {
    return `${title}\n<meta name="claude:viewport-fit-sides" content="cover">\n<style>${CSS}</style>\n${body}`;
  }
  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
${title}
<style>${CSS}</style>
</head>
<body>${body}</body>
</html>
`;
}

fs.mkdirSync(OUTDIR, { recursive: true });
for (const [mode, suffix] of [['local', ''], ['artifact', '_artifact'], ['print', '_print']]) {
  const f = path.join(OUTDIR, `${BASE}${suffix}.html`);
  fs.writeFileSync(f, page(mode), 'utf8');
  console.log('wrote', f, fs.statSync(f).size);
}
console.log('TOT', TOT, 'D21', D21, 'D23', D23, 'D31', D31, 'AGV', AGV, 'PPL', PPL, 'L26', L26, 'L28', L28, 'TBDN', TBDN);
