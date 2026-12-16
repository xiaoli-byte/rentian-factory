// 打包厂区三维页。12-16 用户定「不要再去区分版本了，保留一份三维网页就好了」：
// 这里不再单独出旧的轻量总览页（原 稔田厂区三维.html、_preview_campus.html、_test_campus.html，旧版在 网页/_旧版本/ 和 Git 历史里），
// 改为调用 buildTourV5.mts 写出唯一的 网页/稔田厂区三维.html（三维漫游，读工作区源码）和 网页/data/。参数原样传过去（如 --head、--assets <包>）。
// 楼上四层的模型照旧从 网页/楼上各层/model 复制到 网页/floors（三维监控页 campus-src/monitor 读这里）。
// 运行：python 模型/make_campus_data.py && node 网页/campus-src/build.mjs
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.resolve(HERE, '..');

fs.mkdirSync(path.join(WEB, 'floors'), { recursive: true });
for (const f of ['26-2F', '26-3F', '28-2F', '28-3F']) {
  const src = path.join(WEB, '楼上各层', 'model', f + '.json'), dst = path.join(WEB, 'floors', f + '.json');
  fs.writeFileSync(dst + '.tmp', fs.readFileSync(src)); fs.renameSync(dst + '.tmp', dst);
}
execFileSync(process.execPath, [path.join(HERE, 'buildTourV5.mts'), ...process.argv.slice(2)], { stdio: 'inherit' });
