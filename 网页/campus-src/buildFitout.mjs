/** 输出含六个 GLB 的单文件，file:// 下无需服务器和外部资源。 */
import { createRequire } from 'node:module';
import { mkdirSync, readFileSync, writeFileSync, copyFileSync } from 'node:fs';
import path from 'node:path';
import { gzipSync } from 'node:zlib';

const here = import.meta.dirname;
const root = path.resolve(here, '../..');
const src = path.resolve(process.env.RT_FIT_DIR || path.join(root, '.local/fitout'));
const dest = path.resolve(process.argv[2] || path.join(src, '交付'));
const web = path.join(root, '无人仓储系统/web');
const { build } = createRequire(path.join(web, 'package.json'))('esbuild');
const release = JSON.parse(readFileSync(path.join(src, 'ready.json'), 'utf8'));
const { outputFiles } = await build({
  entryPoints: [path.join(here, 'fitoutReview.ts')],
  bundle: true,
  write: false,
  nodePaths: [path.join(web, 'node_modules')],
  minify: true,
  charset: 'utf8',
  format: 'iife',
  target: 'es2020',
});
mkdirSync(path.join(dest, '分层模型'), { recursive: true });
const packed = [];
for (const key of Object.keys(release.floors)) {
  const file = key + '.glb';
  const glb = readFileSync(path.join(src, file));
  if (glb.toString('ascii', 0, 4) !== 'glTF' || glb.readUInt32LE(8) !== glb.length)
    throw Error(file + ' 格式不正确');
  copyFileSync(path.join(src, file), path.join(dest, '分层模型', file));
  packed.push(
    '<script type="application/octet-stream" id="' +
      key +
      '">' +
      gzipSync(glb, { level: 8 }).toString('base64') +
      '</script>',
  );
}
if (packed.length !== 6) throw Error('楼层不全');
const manifest = JSON.stringify(release.floors).replaceAll('<', '\\u003c');
const html = readFileSync(path.join(here, 'fitoutReview.html'), 'utf8')
  .replace('<!--MODELS-->', () => packed.join('\n'))
  .replace('/*FLOORS*/', () => manifest)
  .replace('/*VIEWER*/', () => outputFiles[0].text.replace(/<\/script/gi, '<\\/script'));
writeFileSync(path.join(dest, '稔田厂区材质会审.html'), html);
copyFileSync(path.join(src, '稔田厂区装修.blend'), path.join(dest, '稔田厂区装修.blend'));
console.log(dest, (Buffer.byteLength(html) / 1048576).toFixed(1), 'MB');
