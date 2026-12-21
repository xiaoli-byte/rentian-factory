// 从三维静态包还原六层装修模型的暂存目录（.local/fitout），给 buildTourV5.mts 打包厂区三维页用。
// 六个楼层 GLB 由 模型/fitout 的 Blender 流程生成，不进仓库。本机没跑那条流程时 .local/fitout 不存在，
// 打包脚本不报错、退回旧楼层模型（12-21 重新生成三维页时就这样漏过一次）。deploy/ 的静态包里有同一批 GLB 和清单，从那里取回来。
// 运行（仓库根目录）：先 python deploy/unpack.py（.local/ 里已有同名目录说明解过了，跳过这一步），
//   再 node 网页/campus-src/restoreFitout.mjs [www 目录] [输出目录] [--force]，然后 node 网页/campus-src/build.mjs
// 默认 www 目录 = .local/<deploy/release.json 的 archive 去掉 .zip>/www（deploy/unpack.py 的默认输出），输出目录 = .local/fitout。
// GLB 取自 www/data/floors-<层>.json.bin（gzip），清单取自首页内嵌的 fitoutRelease（构建时 ready.json 的 layout、floors）。
// 每个 GLB 的 SHA-256 前 16 位要和首页登记的版本号一致，否则停。
// 输出目录已存在时：是本脚本以前还原的（里面有 来源.txt）就替换；否则当作本机 Blender 流程的产物，停下不动，确认不要了再加 --force。
// 还原出来的目录没有 release.json、*.parts.json、稔田厂区装修.blend，不能跑 verify_glb.py 和 buildFitout.mjs。
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { gunzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';

const root = path.resolve(import.meta.dirname, '../..');
const args = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const force = process.argv.includes('--force');
const KEYS = ['26-1F', '26-2F', '26-3F', '28-1F', '28-2F', '28-3F'];
const MARK = '来源.txt';

const archive = JSON.parse(fs.readFileSync(path.join(root, 'deploy/release.json'), 'utf8')).archive;
const www = path.resolve(args[0] || path.join(root, '.local', archive.replace(/\.zip$/, ''), 'www'));
const out = path.resolve(args[1] || path.join(root, '.local/fitout'));
const page = path.join(www, 'index.html');
if (!fs.existsSync(page)) throw Error('没有 ' + page + '：先在仓库根目录运行 python deploy/unpack.py');
if (fs.existsSync(out) && !fs.existsSync(path.join(out, MARK)) && !force)
  throw Error(out + ' 已存在，而且不是本脚本还原的（没有 ' + MARK + '），可能是本机 Blender 流程的产物，原文件已保留。确认不要了再加 --force');
const html = fs.readFileSync(page, 'utf8');
const rev = (html.match(/<meta name="rentian-revision" content="([^"]+)">/) || [])[1] || '未标版本';

// 取出 fitoutRelease:{...} 这个对象字面量：按括号配对，跳过字符串。它是打包时压进页面的纯数据，放在空上下文里求值。
const at = html.indexOf('fitoutRelease:{layout:');
if (at < 0) throw Error('首页里没有 fitoutRelease：这个静态包不是用六层装修模型打的');
const start = html.indexOf('{', at);
let depth = 0, end = -1;
for (let j = start; j < html.length; j++) {
  const c = html[j];
  if (c === '"' || c === "'" || c === '`') {
    for (j++; html[j] !== c; j++) if (html[j] === '\\') j++;
  } else if (c === '{' || c === '[') depth++;
  else if ((c === '}' || c === ']') && --depth === 0) { end = j + 1; break; }
}
if (end < 0) throw Error('fitoutRelease 括号不配对');
const release = JSON.parse(JSON.stringify(vm.runInNewContext('(' + html.slice(start, end) + ')', Object.create(null), { timeout: 5000 })));
if (Object.keys(release).join() !== 'layout,floors') throw Error('fitoutRelease 结构不符：' + Object.keys(release));
if (KEYS.some((k) => !release.floors[k]?.lamps?.length || !release.floors[k]?.audit)) throw Error('清单楼层不全：' + Object.keys(release.floors));

// 先写到临时目录，六层都核对过再换上去
const tmp = out + '.restoring';
fs.rmSync(tmp, { recursive: true, force: true });
fs.mkdirSync(tmp, { recursive: true });
for (const k of KEYS) {
  const glb = gunzipSync(fs.readFileSync(path.join(www, 'data', 'floors-' + k + '.json.bin')));
  if (glb.toString('ascii', 0, 4) !== 'glTF' || glb.readUInt32LE(8) !== glb.length) throw Error(k + ' 不是完整的 GLB');
  const sha = createHash('sha256').update(glb).digest('hex').slice(0, 16);
  if (!html.includes('"floors/' + k + '.json":"' + sha + '"')) throw Error(k + ' 的哈希和首页登记的版本号不一致：' + sha);
  fs.writeFileSync(path.join(tmp, k + '.glb'), glb);
  const q = release.floors[k];
  console.log(k, (glb.length / 1048576).toFixed(1) + ' MB', sha, '灯', q.lamps.length, '空调', q.ac?.length ?? 0, '标高', q.level);
}
fs.writeFileSync(path.join(tmp, 'ready.json'), JSON.stringify(release));
fs.writeFileSync(path.join(tmp, MARK),
  '本目录不是本机 Blender 流程生成的：六个 GLB 和 ready.json 由 网页/campus-src/restoreFitout.mjs 从三维静态包 ' + rev + ' 还原，供 buildTourV5.mts 打包厂区三维页用。\n' +
  '没有 release.json、*.parts.json、稔田厂区装修.blend，不能跑 verify_glb.py 和 buildFitout.mjs。静态包出新版后重新还原；本机跑完整流程（模型/fitout/README.md）时会覆盖这里。\n');
fs.rmSync(out, { recursive: true, force: true });
fs.renameSync(tmp, out);
console.log('已还原', out, '版本', rev, '。接着运行 node 网页/campus-src/build.mjs，输出里要有「六层装修模型」一行');
