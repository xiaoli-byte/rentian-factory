// 打包厂区三维页：campus.ts + campus_data.json + 仓储系统的布局、三维场景、碰撞代码 → 一个 ES 模块，嵌进 campus.template.html，
// 写出 网页/稔田厂区三维.html（发布用）和 网页/_preview_campus.html（本地预览：加 doctype 外壳和仿 Artifact 的 CSP）。
// 楼上四层的模型从 网页/楼上各层/model 复制到 网页/floors（发布路径不用中文）。
// 运行：python 模型/make_campus_data.py && node 网页/campus-src/build.mjs
// 本机 DLP：esbuild 进程读到的源文件是密文，所以所有文件都由 node 读出来经插件交给 esbuild，不让它自己读盘。
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.resolve(HERE, '..');
const require = createRequire(path.resolve(HERE, '../../无人仓储系统/web/package.json'));
const esbuild = require('esbuild');

const NEST_STUB = 'export class Logger { constructor() {} log() {} warn() {} error() {} }';
const LOADER = { '.tsx': 'tsx', '.js': 'js', '.json': 'json' };
const dlpFs = {
  name: 'dlp-fs',
  setup(b) {
    b.onResolve({ filter: /^three(\/.*)?$/ }, (a) => ({ path: a.path, external: true }));
    b.onResolve({ filter: /^@nestjs\/common$/ }, () => ({ path: 'nest-stub', namespace: 'stub' }));
    b.onLoad({ filter: /.*/, namespace: 'stub' }, () => ({ contents: NEST_STUB, loader: 'js' }));
    b.onResolve({ filter: /^\./ }, (a) => {
      const base = path.resolve(a.namespace === 'src' ? path.dirname(a.importer) : a.resolveDir, a.path);
      for (const ext of ['', '.ts', '.tsx', '.js', '/index.ts']) {
        const p = base + ext;
        if (fs.existsSync(p) && fs.statSync(p).isFile()) return { path: p, namespace: 'src' };
      }
      return { errors: [{ text: `找不到 ${a.path}（从 ${a.importer}）` }] };
    });
    b.onLoad({ filter: /.*/, namespace: 'src' }, (a) => ({
      contents: fs.readFileSync(a.path, 'utf8'), loader: LOADER[path.extname(a.path)] ?? 'ts',
    }));
  },
};

const bundle = async (debug) => {
  const res = await esbuild.build({
    stdin: { contents: fs.readFileSync(path.join(HERE, 'campus.ts'), 'utf8'), loader: 'ts', resolveDir: HERE, sourcefile: 'campus.ts' },
    bundle: true, format: 'esm', target: 'es2020', write: false, minify: true, legalComments: 'none', define: { __DEBUG__: String(debug) },
    plugins: [dlpFs], tsconfigRaw: '{}', logLevel: 'warning', charset: 'utf8',
  });
  return res.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
};
const tpl = fs.readFileSync(path.join(HERE, 'campus.template.html'), 'utf8');
if (!tpl.includes('/*__BUNDLE__*/')) throw new Error('模板里没有 /*__BUNDLE__*/');
const js = await bundle(false);
const page = tpl.replace('/*__BUNDLE__*/', () => js);
const write = (name, text) => {
  const p = path.join(WEB, name);
  fs.writeFileSync(p + '.tmp', text, 'utf8');
  try { fs.renameSync(p + '.tmp', p); }
  catch (e) { if (e.code !== 'EPERM') throw e; fs.copyFileSync(p + '.tmp', p); fs.unlinkSync(p + '.tmp'); }   // 11-30 预览页被占用时（Windows 不让覆盖改名）直接覆盖写
  return p;
};
write('稔田厂区三维.html', page);
const CSP = "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; " +
  "font-src https://fonts.gstatic.com; img-src 'self' data: blob:; connect-src 'self'";
const shell = (body) => '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">' +
  `<meta http-equiv="Content-Security-Policy" content="${CSP}"><style>:root{color-scheme:light}body{margin:0;font:14px system-ui}img{max-width:100%}[hidden]{display:none!important}</style></head><body>` +
  body + '</body></html>';
write('_preview_campus.html', shell(page));
const jsDbg = await bundle(true);                     // 本地测试页：带 window.__c 调试入口，不发布
write('_test_campus.html', shell(tpl.replace('/*__BUNDLE__*/', () => jsDbg)));
fs.mkdirSync(path.join(WEB, 'floors'), { recursive: true });
for (const f of ['26-2F', '26-3F', '28-2F', '28-3F']) {
  const src = path.join(WEB, '楼上各层', 'model', f + '.json'), dst = path.join(WEB, 'floors', f + '.json');
  fs.writeFileSync(dst + '.tmp', fs.readFileSync(src)); fs.renameSync(dst + '.tmp', dst);
}
console.log('ok', (page.length / 1024).toFixed(0), 'KB; bundle', (js.length / 1024).toFixed(0), 'KB');
