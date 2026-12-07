// 打包无人仓储演示页：demo.ts + 仓储系统的布局、仿真、三维场景代码 → 一个 ES 模块，嵌进 demo.template.html，
// 写出 网页/无人仓储演示.html（发布用）和 网页/_preview_demo.html（本地预览：加 doctype 外壳和仿 Artifact 的 CSP）。
// 运行：node 网页/demo-src/build.mjs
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
      contents: fs.readFileSync(a.path, 'utf8'), loader: a.path.endsWith('.tsx') ? 'tsx' : a.path.endsWith('.js') ? 'js' : 'ts',
    }));
  },
};

const res = await esbuild.build({
  stdin: { contents: fs.readFileSync(path.join(HERE, 'demo.ts'), 'utf8'), loader: 'ts', resolveDir: HERE, sourcefile: 'demo.ts' },
  bundle: true, format: 'esm', target: 'es2020', write: false, minify: true, legalComments: 'none',
  plugins: [dlpFs], tsconfigRaw: '{}', logLevel: 'warning', charset: 'utf8',
});
const js = res.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const tpl = fs.readFileSync(path.join(HERE, 'demo.template.html'), 'utf8');
if (!tpl.includes('/*__BUNDLE__*/')) throw new Error('模板里没有 /*__BUNDLE__*/');
const page = tpl.replace('/*__BUNDLE__*/', () => js);
const write = (name, text) => { const p = path.join(WEB, name); fs.writeFileSync(p + '.tmp', text, 'utf8'); fs.renameSync(p + '.tmp', p); return p; };
write('无人仓储演示.html', page);
// 本地预览：加上 Artifact 发布时的外壳，CSP 也仿 Artifact
const CSP = "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; " +
  "font-src https://fonts.gstatic.com; img-src 'self' data: blob:; connect-src 'self'";
write('_preview_demo.html', '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">' +
  `<meta http-equiv="Content-Security-Policy" content="${CSP}"><style>:root{color-scheme:light}body{margin:0;font:14px system-ui}img{max-width:100%}[hidden]{display:none!important}</style></head><body>` +
  page + '</body></html>');
console.log('ok', (page.length / 1024).toFixed(0), 'KB; bundle', (js.length / 1024).toFixed(0), 'KB');
