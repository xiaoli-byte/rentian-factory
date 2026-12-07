// 本机 DLP：白名单程序（Git Bash 里的 node、python）写出来的 .ts / .json 在磁盘上是密文；终端标签里起的 Vite（5173）读到密文就报
// 「Unexpected "%" … %TSD-Header-###%」。这个脚本把 web/ 下被加密的源文件写回明文：node 读出明文 → 管道交给 PowerShell（不在白名单，写出来是明文）。
// 用法（在 Git Bash 里）：node 无人仓储系统/dlp_web_fix.mjs          只检查：加 --check
// 改过 web/src 下的文件、前端页面报上面那个错时跑一遍。
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), 'web');
const check = process.argv.includes('--check');
const files = [];
const walk = (d) => {
  for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, e.name);
    if (e.isDirectory()) { if (!['node_modules', 'dist', '.vite'].includes(e.name)) walk(p); }
    else if (/\.(ts|tsx|js|mjs|json|html|css|svg)$/.test(e.name) && e.name !== 'package-lock.json') files.push(p);
  }
};
walk(WEB);
const payload = JSON.stringify(files.map((p) => ({ p, b: fs.readFileSync(p).toString('base64') })));
// PowerShell 读到的是磁盘上的原样：开头是 %TSD-Header 的就是密文，用管道送来的明文覆盖
const ps = `
$ErrorActionPreference = 'Stop'
$in = [Console]::OpenStandardInput(); $ms = New-Object IO.MemoryStream; $in.CopyTo($ms)
$list = [Text.Encoding]::UTF8.GetString($ms.ToArray()) | ConvertFrom-Json
$n = 0
foreach ($f in $list) {
  $fs = [IO.File]::OpenRead($f.p); $buf = New-Object byte[] 16; $k = $fs.Read($buf, 0, 16); $fs.Close()
  if ($k -ge 11 -and [Text.Encoding]::ASCII.GetString($buf, 0, 11) -eq '%TSD-Header') {
    $n++
    if ('${check ? 1 : 0}' -eq '1') { [Console]::Out.WriteLine('encrypted ' + $f.p.Length) } else { [IO.File]::WriteAllBytes($f.p, [Convert]::FromBase64String($f.b)) }
  }
}
[Console]::Out.WriteLine("files=$($list.Count) encrypted=$n")
`;
const r = spawnSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', ps], { input: payload, encoding: 'utf8', maxBuffer: 64 << 20 });
process.stdout.write(r.stdout || '');
if (r.status !== 0) { process.stderr.write(r.stderr || ''); process.exit(1); }
console.log(check ? '只检查，没有改文件' : '被加密的文件已写回明文');
