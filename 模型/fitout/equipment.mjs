// 从现有首层场景生成独立模型的设备快照，主漫游继续使用动态设备，不导出旧墙和色块。
import path from 'node:path';
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, rmSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const root = path.resolve(import.meta.dirname, '../..');
const dir = path.resolve(process.argv[2] || path.join(root, '.local/fitout'));
const modules = path.join(root, '无人仓储系统/web/node_modules');
const { build } = createRequire(path.join(modules, '../package.json'))('esbuild');
const release = JSON.parse(readFileSync(path.join(dir, 'release.json'), 'utf8'));
const bundle = path.join(dir, 'equipment-bundle.mjs');
await build({
  stdin: {
    contents: `
    export * as THREE from 'three';
    export { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js';
    export { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
    export { layoutJson } from './无人仓储系统/server/src/layout/layout';
    export { buildStatic, materials } from './无人仓储系统/web/src/twin/scene';`,
    resolveDir: root,
  },
  outfile: bundle,
  bundle: true,
  platform: 'node',
  format: 'esm',
  nodePaths: [modules],
  plugins: [
    {
      name: 'offline',
      setup(b) {
        b.onResolve({ filter: /^@nestjs\/common$/ }, () => ({ path: 'logger', namespace: 'logger' }));
        b.onLoad({ filter: /.*/, namespace: 'logger' }, () => ({
          contents: 'export class Logger {log(){} warn(){} error(){}}',
        }));
      },
    },
  ],
});
const { THREE, GLTFExporter, mergeGeometries, layoutJson, buildStatic, materials } = await import(
  pathToFileURL(bundle)
);
rmSync(bundle);
const scene = new THREE.Scene(),
  mat = materials();
for (const [key, m] of Object.entries(mat)) m.name = '设备 · ' + key;
const L = { ...layoutJson(), ...release.layout };
buildStatic(scene, L, mat, { site: false, shell: false, fitted: true });
scene.updateMatrixWorld(true);

// 所有几何转到世界坐标，分栋后按材质合批。跨院的连廊整段归南楼。
const a = release.floors['26-1F'],
  b = release.floors['28-1F'];
const center = (a.origin[1] + a.depth + b.origin[1]) / 2;
const floors = [new Map(), new Map()];
scene.traverseVisible((o) => {
  if (!o.isMesh) return;
  const m = o.material;
  const g = o.geometry.clone().applyMatrix4(o.matrixWorld);
  g.deleteAttribute('uv');
  g.clearGroups();
  const positions = g.getAttribute('position');
  const indices = g.index?.array ?? Array.from({ length: positions.count }, (_, i) => i);
  const bins = [[], []];
  for (let i = 0; i < indices.length; i += 3) {
    const x = indices[i],
      y = indices[i + 1],
      z = indices[i + 2];
    const south = Math.min(-positions.getZ(x), -positions.getZ(y), -positions.getZ(z));
    bins[+(south >= center)].push(x, y, z);
  }
  for (const [floor, idx] of bins.entries()) {
    if (!idx.length) continue;
    const [ox, oy] = [a, b][floor].origin;
    const sub = new THREE.BufferGeometry();
    const old = [...new Set(idx)],
      remap = new Map(old.map((id, i) => [id, i]));
    for (const key of ['position', 'normal']) {
      const attr = g.getAttribute(key),
        data = new Float32Array(old.length * 3);
      old.forEach((id, i) => {
        data.set([attr.getX(id), attr.getY(id), attr.getZ(id)], i * 3);
      });
      sub.setAttribute(key, new THREE.BufferAttribute(data, 3));
    }
    sub.setIndex(idx.map((id) => remap.get(id)));
    sub.translate(-ox, 0, oy);
    const bag = floors[floor];
    const key = m.name || m.color.getHexString();
    if (!bag.has(key)) bag.set(key, { m, parts: [] });
    bag.get(key).parts.push(sub);
  }
});

// Three 的 GLTFExporter 在 Node 中也通过 FileReader 读取 Blob。
globalThis.FileReader = class {
  async readAsArrayBuffer(blob) {
    this.result = await blob.arrayBuffer();
    this.onloadend();
  }
};
for (const [i, bag] of floors.entries()) {
  const name = i ? '28-1F' : '26-1F';
  const group = new THREE.Group();
  for (const [key, { m, parts }] of bag) {
    const mesh = new THREE.Mesh(mergeGeometries(parts), m);
    mesh.name = key;
    group.add(mesh);
  }
  if (!group.children.length) throw Error(name + ' 缺少设备');
  const out = await new GLTFExporter().parseAsync(group, { binary: true });
  writeFileSync(path.join(dir, name + '.equipment.glb'), Buffer.from(out));
  console.log(name, group.children.length, '组设备', out.byteLength, 'bytes');
}
