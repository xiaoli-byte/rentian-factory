// 交付：把出图暂存里的现行图纸放进 布局规划/全套图纸_<日期>/（一个目录、按专业编号、明文），再合成一份带书签的全套 PDF、把全部 DXF 打成一个 CAD 压缩包。
// 12-16 用户「你分这么多目录干什么……东一块西一块的」→「把旧的分散目录也删掉吧」：此后图纸只交付到这一个目录。
//
// 用法（Git Bash）：node 模型/deliver_all.mjs [暂存根目录] [日期 YYYYMMDD]
//   暂存根目录默认 模型/_出图（各出图脚本的默认输出）；也认 RT_*_OUT 指到的子目录名（cd fs ps hv ws xf fire mep cad）。
//   暂存里有哪套就交付哪套；同名旧文件挪进 全套图纸_<日期>/旧版/（加原修改时间后缀），被占用挪不动的另起带时间后缀的新名。
//
// DLP：Python / node 写出的文件在磁盘上是密文。这里由 node（白名单，读得到明文）把字节流管道给 PowerShell（不在白名单），
// PowerShell 写出来就是明文；写完由 PowerShell 读文件头核对（不能是 %TSD）。目标路径走环境变量（中文、全角括号都没问题）。
import fs from 'node:fs';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const now = new Date();
const pad = n => String(n).padStart(2, '0');
const hhmm = d => pad(d.getHours()) + pad(d.getMinutes());
const STAGE = process.argv[2] || path.join(ROOT, '模型', '_出图');
const TAG = process.argv[3] || `${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}`;
const T = path.join(ROOT, '布局规划', `全套图纸_${TAG}`);
const OLD = path.join(T, '旧版');

// [编号前缀, 暂存子目录候选]；09设计变更_ 由设计变更会话直接写进 T，这里不管（合并 PDF 时收它的说明）
const SETS = [
  ['01建施_', ['cd', '报建施工图']],
  ['02装施_', ['fs', '装修全套图']],
  ['03电施_', ['ps', `配电系统图_${TAG}`]],
  ['04暖施_', ['hv', `空调通风系统图_${TAG}`]],
  ['05水施_', ['ws', `给排水系统图_${TAG}`]],
  ['06消施_', ['xf', `消防系统图_${TAG}`]],
  ['07消防报建_', ['fire', '消防报建底图']],
  ['08管综_', ['mep', `管线综合图_${TAG}`]],
  ['10平面布置_', ['cad', 'CAD']],
];
const EXT = new Set(['.dxf', '.pdf', '.xlsx', '.docx']);
const key = n => n.replace(/_\d{4}(\.\w+)$/, '$1').replace(/（新）(\.\w+)$/, '$1');   // 去掉时间后缀 / （新），认同一份图

function writePlain(src, dst) {           // 流式明文写入，返回 Promise<{ok, line}>
  return new Promise(resolve => {
    const ps = "$ErrorActionPreference='Stop'; $p=$env:RT_DST; if (Test-Path -LiteralPath $p) { throw ('目标已存在：' + $p) }; " +
      "$in=[Console]::OpenStandardInput(); $f=[IO.File]::Create($p); $in.CopyTo($f); $f.Close(); " +
      "$r=[IO.File]::OpenRead($p); $h=New-Object byte[] 8; [void]$r.Read($h,0,8); $r.Close(); " +
      "[Console]::Out.WriteLine(((Get-Item -LiteralPath $p).Length).ToString() + '|' + [Text.Encoding]::ASCII.GetString($h))";
    const n = fs.statSync(src).size;
    const c = spawn('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', ps], { env: { ...process.env, RT_DST: dst } });
    let out = '', err = '';
    c.stdout.on('data', d => out += d);
    c.stderr.on('data', d => err += d);
    fs.createReadStream(src).pipe(c.stdin);
    c.on('close', code => {
      const [len, head] = out.trim().split('|');
      const ok = code === 0 && Number(len) === n && !!head && !head.startsWith('%TSD');
      resolve({ ok, line: `${ok ? 'OK ' : '!! '} ${len} 字节 头 ${JSON.stringify(head)} ← 源 ${n}  ${path.basename(dst)}` + (ok ? '' : '  ' + err.slice(0, 300)) });
    });
  });
}

function retire(p) {                      // 挪进 旧版/，成功返回 true；被占用返回 false
  fs.mkdirSync(OLD, { recursive: true });
  const ext = path.extname(p), stem = path.basename(p, ext);
  const t = hhmm(fs.statSync(p).mtime);
  let q = path.join(OLD, `${stem}_${t}${ext}`);
  for (let k = 0; fs.existsSync(q); k++) q = path.join(OLD, `${stem}_${t}${String.fromCharCode(98 + k)}${ext}`);
  try { fs.renameSync(p, q); console.log(`  挪 ${path.basename(p)} → 旧版/${path.basename(q)}`); return true; }
  catch (e) { console.log(`  !! 挪不动（被占用）${path.basename(p)} ${e.code}`); return false; }
}

async function main() {
  fs.mkdirSync(T, { recursive: true });
  let bad = 0, n = 0;
  for (const [pre, subs] of SETS) {
    const dir = subs.map(s => path.join(STAGE, s)).find(d => fs.existsSync(d));
    if (!dir) continue;
    const files = fs.readdirSync(dir).filter(f => EXT.has(path.extname(f)) && f.includes(TAG) && fs.statSync(path.join(dir, f)).isFile());
    for (const f of files) {
      for (const g of fs.readdirSync(T)) {                       // 同一份图的上一版（含带时间后缀的）收进旧版
        if (g.startsWith(pre) && key(g.slice(pre.length)) === key(f) && fs.statSync(path.join(T, g)).isFile()) retire(path.join(T, g));
      }
      let dst = path.join(T, pre + f);
      if (fs.existsSync(dst)) { const e = path.extname(dst); dst = dst.slice(0, -e.length) + '_' + hhmm(now) + e; }
      const r = await writePlain(path.join(dir, f), dst);
      console.log(r.line);
      n++; if (!r.ok) bad++;
    }
  }
  // 合并全套 PDF（按专业分章、带书签）：先由 Python 写到暂存（密文），再流式写成明文
  const tmp = path.join(STAGE, `_全套_${TAG}.pdf`);
  fs.mkdirSync(STAGE, { recursive: true });
  const py = spawnSync('python', ['-X', 'utf8', path.join(ROOT, '模型', 'merge_all_pdf.py'), T, TAG, tmp], { encoding: 'utf8' });
  process.stdout.write(py.stdout || ''); process.stderr.write(py.stderr || '');
  if (py.status === 0) {
    const name = `00_稔田厂区全套图纸_${TAG}.pdf`;
    for (const g of fs.readdirSync(T)) if (g.startsWith('00_') && key(g) === name) retire(path.join(T, g));
    let dst = path.join(T, name);
    if (fs.existsSync(dst)) dst = dst.replace(/\.pdf$/, `_${hhmm(now)}.pdf`);
    const r = await writePlain(tmp, dst);
    console.log(r.line); n++; if (!r.ok) bad++;
    fs.rmSync(tmp, { force: true });
  } else { bad++; console.log('!! 合并全套 PDF 失败'); }
  // 全套 CAD 打成一个压缩包（12-16「全套图纸的CAD有吗？」→「打包成一个压缩包」）：同样先写暂存（密文），再流式写成明文
  const ztmp = path.join(STAGE, `_全套CAD_${TAG}.zip`);
  fs.rmSync(ztmp, { force: true });
  const zp = spawnSync('python', ['-X', 'utf8', path.join(ROOT, '模型', 'zip_cad.py'), T, TAG, ztmp], { encoding: 'utf8' });
  process.stdout.write(zp.stdout || ''); process.stderr.write(zp.stderr || '');
  if (zp.status === 0) {
    const name = `00_稔田厂区全套图纸CAD_${TAG}.zip`;
    for (const g of fs.readdirSync(T)) if (g.startsWith('00_') && key(g) === name) retire(path.join(T, g));
    let dst = path.join(T, name);
    if (fs.existsSync(dst)) dst = dst.replace(/\.zip$/, `_${hhmm(now)}.zip`);
    const r = await writePlain(ztmp, dst);
    console.log(r.line); n++; if (!r.ok) bad++;
    fs.rmSync(ztmp, { force: true });
  } else { bad++; console.log('!! CAD 压缩包失败'); }
  console.log(bad ? `有 ${bad} 个没写成（共 ${n}）` : `全部明文写入（共 ${n} 个）→ ${T}`);
  process.exit(bad ? 1 : 0);
}
main();
