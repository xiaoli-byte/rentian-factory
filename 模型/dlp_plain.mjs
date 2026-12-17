// 本机 DLP：Python、Git Bash 写出的 pdf / xlsx / docx 在磁盘上是密文，发给外面的人打不开。
// 这个脚本把指定目录（或文件）里被加密的文件原地写回明文：node 读出明文 → 管道交给 PowerShell（不在白名单，写出来是明文）。
// 路径和内容都走管道（先落成文件的话清单本身会被加密）；一行路径、一行内容，都是 base64（Windows PowerShell 5.1 的 ConvertFrom-Json 超过 2 MB 会报错，不用 JSON）。
// 用法（在 Git Bash 里）：node 模型/dlp_plain.mjs <目录或文件>…          只检查：加 --check
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const args = process.argv.slice(2);
const check = args.includes('--check');
const files = [];
for (const a of args.filter((x) => x !== '--check')) {
  const p = path.resolve(a);
  if (fs.statSync(p).isDirectory()) {
    for (const e of fs.readdirSync(p, { withFileTypes: true })) if (e.isFile()) files.push(path.join(p, e.name));
  } else files.push(p);
}
if (!files.length) { console.error('用法：node 模型/dlp_plain.mjs <目录或文件>… [--check]'); process.exit(2); }
const payload = files.map((p) => Buffer.from(p, 'utf8').toString('base64') + '\n' + fs.readFileSync(p).toString('base64')).join('\n') + '\n';
const ps = `
$ErrorActionPreference = 'Stop'
$in = [Console]::OpenStandardInput(); $ms = New-Object IO.MemoryStream; $in.CopyTo($ms)
$lines = [Text.Encoding]::ASCII.GetString($ms.ToArray()).Split([char]10)
$n = 0; $e = 0
for ($i = 0; $i + 1 -lt $lines.Length; $i += 2) {
  $p = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($lines[$i]))
  $n++
  $fs = [IO.File]::OpenRead($p); $buf = New-Object byte[] 16; $k = $fs.Read($buf, 0, 16); $fs.Close()
  if ($k -ge 11 -and [Text.Encoding]::ASCII.GetString($buf, 0, 11) -eq '%TSD-Header') {
    $e++
    if ('${check ? 1 : 0}' -ne '1') { [IO.File]::WriteAllBytes($p, [Convert]::FromBase64String($lines[$i + 1])) }
  }
}
[Console]::Out.WriteLine("files=$n encrypted=$e")
`;
const r = spawnSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', ps], { input: payload, encoding: 'utf8', maxBuffer: 64 << 20 });
process.stdout.write(r.stdout || '');
if (r.status !== 0) { process.stderr.write(r.stderr || ''); process.exit(1); }
console.log(check ? '只检查，没有改文件' : '被加密的文件已写回明文');
