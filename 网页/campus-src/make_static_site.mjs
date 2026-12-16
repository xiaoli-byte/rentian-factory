// 把厂区三维页（首页）和楼上各层页打成可以放到普通 nginx 的静态目录：three.js 改为本站提供，去掉 Google 字体（国内打不开会卡页面）。
// 用法：node make_rentian_site.mjs <网页目录> <three 包目录> <输出目录>
import fs from 'node:fs';
import path from 'node:path';

const [WEB, THREE, OUT] = process.argv.slice(2);
fs.rmSync(OUT, { recursive: true, force: true });
const cp = (src, dst) => { fs.mkdirSync(path.dirname(path.join(OUT, dst)), { recursive: true }); fs.copyFileSync(src, path.join(OUT, dst)); };
const put = (dst, text) => { fs.mkdirSync(path.dirname(path.join(OUT, dst)), { recursive: true }); fs.writeFileSync(path.join(OUT, dst), text); };

// three 0.170.0：主模块 + 页面用到的三个扩展（GLTFLoader 依赖 BufferGeometryUtils）
for (const f of ['build/three.module.js', 'examples/jsm/loaders/GLTFLoader.js', 'examples/jsm/controls/OrbitControls.js',
  'examples/jsm/utils/BufferGeometryUtils.js']) cp(path.join(THREE, f), 'vendor/three/' + f);

function page(file, vendor, title) {
  let s = fs.readFileSync(file, 'utf8');
  s = s.replace(/<meta http-equiv="Content-Security-Policy"[^>]*>/, '');
  s = s.replace(/<link rel="preconnect" href="https:\/\/fonts\.(googleapis|gstatic)\.com"[^>]*>\s*/g, '');
  s = s.replace(/<link rel="stylesheet" href="https:\/\/fonts\.googleapis\.com[^>]*>\s*/g, '');
  s = s.replace(/https:\/\/cdn\.jsdelivr\.net\/npm\/three@0\.1[67]0\.0\//g, vendor);
  if (/googleapis|gstatic|jsdelivr/.test(s)) throw new Error(file + ' 还有外部地址');
  if (!/^<!doctype html>/i.test(s.trimStart())) throw new Error(file + ' 没有 doctype 外壳');
  if (title && !/<title>/.test(s)) s = s.replace('<head>', `<head><title>${title}</title>`);
  return s;
}

// 首页：厂区三维。12-16 起只有一份：稔田厂区三维.html（三维漫游，three 已打进页面）+ data/（模型、渲染图，按需下载）。
// 先运行 node 网页/campus-src/build.mjs。注意 data/ 里有渲染图，按仓库约定只放在自己的服务器上。
const home = fs.readFileSync(path.join(WEB, '稔田厂区三维.html'), 'utf8');
if (/googleapis|gstatic|jsdelivr/.test(home)) throw new Error('稔田厂区三维.html 还有外部地址');
put('index.html', home);
for (const f of fs.readdirSync(path.join(WEB, 'data'))) cp(path.join(WEB, 'data', f), 'data/' + f);
const html = home;
for (const m of new Set(html.match(/img\/[a-z0-9-]+\.jpg/g))) cp(path.join(WEB, m), m);
for (const f of ['aerial-both.jpg']) cp(path.join(WEB, 'layout2', f), 'layout2/' + f);

// 楼上各层
const UP = path.join(WEB, '楼上各层');
put('upper-floors/index.html', page(path.join(UP, '_preview.html'), '../vendor/three/', 'Rentian upper floors'));
for (const f of fs.readdirSync(path.join(UP, 'model'))) if (f.endsWith('.json')) cp(path.join(UP, 'model', f), 'upper-floors/model/' + f);
for (const f of fs.readdirSync(path.join(UP, 'img'))) if (f.endsWith('.jpg')) cp(path.join(UP, 'img', f), 'upper-floors/img/' + f);

let n = 0, bytes = 0;
const walk = (d) => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, e.name); if (e.isDirectory()) walk(p); else { n++; bytes += fs.statSync(p).size; } } };
walk(OUT);
console.log(`ok ${n} files, ${(bytes / 1048576).toFixed(1)} MB → ${OUT}`);
