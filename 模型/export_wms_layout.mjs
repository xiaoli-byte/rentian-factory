// 把无人仓储系统的布局（server/dist/layout/layout.js 的 layoutJson）写成 Python 数据，给 Blender 布局脚本（factory_layout_v2.py）用。
// Blender 读不了 DLP 加密的文件，所以这个文件也和其他脚本一起经管道传进去。先构建后端（npm --prefix 无人仓储系统/server run build）。
// 运行：node 模型/export_wms_layout.mjs
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const L = require(path.resolve(HERE, '../无人仓储系统/server/dist/layout/layout.js'));
const data = { ...L.layoutJson(), SLOTS: L.allSlots().map((s) => [s.code, s.x, s.y, s.h]), LINK_RECTS: L.LINK_RECTS, AMR_QUEUE: L.AMR_QUEUE };
const json = JSON.stringify(data);
if (json.includes("'''")) throw new Error('布局数据里有三引号');
const out = path.join(HERE, '_wms_layout_data.py');
fs.writeFileSync(out + '.tmp', `# -*- coding: utf-8 -*-\n# 生成文件，勿手改：node 模型/export_wms_layout.mjs（来自 无人仓储系统 server/src/layout/layout.ts）\nWMS = json.loads(r'''${json}''')\n`, 'utf8');
fs.renameSync(out + '.tmp', out);
console.log('wrote', out, (json.length / 1024).toFixed(0), 'KB;', data.cells.length, 'cells,', data.SLOTS.length, 'slots');
