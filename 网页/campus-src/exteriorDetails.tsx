// 外景细化。新增件沿用场地与各栋外壳的坐标和剖切规则。
import * as THREE from 'three';

// 只用模型现有构件推导窗、落水管和屋面收边，不修改 CAD 开口、层高或道路。
// 细节、邻楼窗格和绿化是渲染示意，不用于出工程量。世界坐标 (东, 高, -北)。
type V = THREE.Vector3;
const v = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const up = v(0, 1, 0), front = v(0, 0, 1);
const cube = new THREE.BoxGeometry(), cylinder = new THREE.CylinderGeometry(1, 1, 1, 12);
const twig = new THREE.CylinderGeometry(0.38, 1, 1, 5), card = new THREE.PlaneGeometry();
function seeded(seed: number) {
  return () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
}

// 同栋、同几何和同材质共享 draw call。小压条不投射阴影，保留天际线及大构件投影。
const surfaces = {
  joint: ['分缝与密封条', cube, 0.8, 0.04, false],
  trim: ['金属压条', cube, 0.4, 0.46, true],
  tube: ['落水管与管箍', cylinder, 0.42, 0.32, true],
  branch: ['树枝', twig, 0.93, 0, true],
  frond: ['常绿树叶簇', card, 0.83, 0, true],
  window: ['邻楼玻璃', card, 0.32, 0.2, false],
  wall: ['邻楼檐口', cube, 0.84, 0.04, true],
} as const;
type Surface = keyof typeof surfaces;

class Batch {
  rows = new Map<Surface, { matrices: number[]; colors: number[] }>();
  put(key: Surface, color: number, center: V, size: V, q?: THREE.Quaternion) {
    if (Math.min(size.x, size.y, size.z) <= 0) return;
    let row = this.rows.get(key);
    if (!row) this.rows.set(key, row = { matrices: [], colors: [] });
    const m = new THREE.Matrix4();
    if (q) m.makeRotationFromQuaternion(q);
    m.scale(size).setPosition(center).toArray(row.matrices, row.matrices.length);
    new THREE.Color(color).toArray(row.colors, row.colors.length);
  }
  box(key: Surface, color: number, x: number, y: number, z: number, w: number, h: number, d: number) {
    this.put(key, color, v(x, y, z), v(w, h, d));
  }
  stem(a: V, b: V, r: number) {
    const axis = b.clone().sub(a);
    this.put('branch', 0x52483c, a.clone().lerp(b, 0.5), v(r, axis.length(), r),
      new THREE.Quaternion().setFromUnitVectors(up, axis.normalize()));
  }
  flush(parent: THREE.Group, name: string) {
    const group = new THREE.Group(); group.name = name;
    for (const [key, { matrices, colors }] of this.rows) {
      const [title, geometry, roughness, metalness, shadow] = surfaces[key];
      const mat = new THREE.MeshStandardMaterial({ roughness, metalness });
      mat.name = '外景细化_' + title;
      if (key === 'frond') {
        mat.map = leafTexture(); mat.side = THREE.DoubleSide;
        mat.alphaTest = 0.29; mat.alphaToCoverage = true;
      }
      const mesh = new THREE.InstancedMesh(geometry, mat, colors.length / 3);
      mesh.name = mat.name;
      mesh.instanceMatrix.array.set(matrices);
      mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(colors), 3);
      mesh.castShadow = shadow; mesh.receiveShadow = true;
      group.add(mesh);
    }
    if (group.children.length) parent.add(group);
  }
}

// 以 glTF 索引三角形为准，而非依赖 Blender 导出时的顶点编号。
// 只处理原版成对三角形组成的平面、六面体，跳过不匹配的后续模型。
function groups(mesh: THREE.Mesh, count: number, visit: (bounds: THREE.Box3, normal: V) => void) {
  const g = mesh.geometry, pos = g.attributes.position, norm = g.attributes.normal;
  const n = g.index ? g.index.count : pos.count;
  if (!n || n % count !== 0 || !norm) return;
  const at = (i: number) => g.index ? g.index.getX(i) : i;
  const p = new THREE.Vector3(), normal = new THREE.Vector3();
  for (let i = 0; i < n; i += count) {
    const bounds = new THREE.Box3();
    for (let j = 0; j < count; j++) {
      bounds.expandByPoint(p.fromBufferAttribute(pos, at(i + j)).applyMatrix4(mesh.matrixWorld));
    }
    visit(bounds, normal.fromBufferAttribute(norm, at(i)).transformDirection(mesh.matrixWorld));
  }
}

const size = (b: THREE.Box3) => b.getSize(new THREE.Vector3());
const center = (b: THREE.Box3) => b.getCenter(new THREE.Vector3());
const alongX = (n: V) => Math.abs(n.z) > 0.999;
function facade(batch: Batch, b: THREE.Box3, n: V) {
  const c = center(b), s = size(b), x = alongX(n), w = x ? s.x : s.z, h = s.y;
  const strip = (material: Surface, color: number, u: number, y: number, f: number, width: number, height: number, depth: number) =>
    batch.box(material, color, c.x + (x ? u : f * n.x), c.y + y, c.z + (x ? f * n.z : u),
      x ? width : depth, height, x ? depth : width);
  return { w, h, strip };
}

function glazing(batch: Batch, b: THREE.Box3, n: V, painted: boolean) {
  if (Math.abs(n.y) > 0.001 || Math.min(size(b).x, size(b).z) > 0.001) return;
  const { w, h, strip } = facade(batch, b, n);
  if (w < 0.5 || h < 0.45) return;
  const door = b.min.y < 0.2;
  const frame = door ? 0.05 : 0.06, alloy = painted ? 0xb3b8b5 : 0x69747c;
  // 玻璃压条在原窗框内侧，外层框保留原来的颜色与开口。
  for (const a of [-1, 1]) {
    strip('joint', 0x293135, a * (w / 2 - frame - 0.006), 0, 0.013, 0.014, h - 2 * frame, 0.024);
    strip('joint', 0x293135, 0, a * (h / 2 - frame - 0.006), 0.013, w - 2 * frame, 0.014, 0.024);
  }
  if (door) return;
  // 底框双轨、窗台前端折边、排水孔。
  strip('trim', alloy, 0, -h / 2 + 0.052, 0.041, w - 0.08, 0.014, 0.019);
  strip('trim', alloy, 0, -h / 2 - 0.018, 0.163, w + 0.096, 0.037, 0.012);
  strip('joint', 0x454e52, 0, -h / 2 - 0.043, 0.159, w + 0.096, 0.011, 0.009);
  if (w > 1.2) for (const sign of [-1, 1])
    strip('joint', 0x333938, sign * (w / 2 - 0.19), -h / 2 + 0.025, 0.036, 0.043, 0.009, 0.004);
}

function shutter(batch: Batch, b: THREE.Box3, n: V) {
  if (Math.abs(n.y) > 0.001 || Math.min(size(b).x, size(b).z) > 0.001) return;
  const { w, h, strip } = facade(batch, b, n);
  if (w < 0.7 || h < 0.28) return;
  // 两个可见面都留出导轨与底部密封条。对卷起的门只加最后几节。
  const count = Math.max(2, Math.round(h / 0.086));
  for (let i = 1; i < count; i++) {
    const y = i * h / count - h / 2;
    strip('joint', 0x475158, 0, y, 0.002, w - 0.065, 0.009, 0.005);
    strip('trim', 0x8d979b, 0, y + 0.011, 0.006, w - 0.065, 0.012, 0.014);
  }
  strip('joint', 0x252b2b, 0, -h / 2 + 0.021, 0.01, w - 0.07, 0.042, 0.025);
  for (const sign of [-1, 1])
    strip('trim', 0x697277, sign * (w / 2 - 0.019), 0, 0.013, 0.032, h, 0.036);
}

function drains(batch: Batch, mesh: THREE.Mesh, white: boolean) {
  const parts: THREE.Box3[] = [];
  groups(mesh, 36, b => parts.push(b));
  if (!parts.length || !parts.every(b => {
    const s = size(b);
    return s.x < 0.23 && s.z < 0.23 && s.x > 0.08 && Math.abs(s.x - s.z) < 0.004;
  })) return;
  for (const b of parts) {
    const p = center(b), s = size(b), color = white ? 0xd7d6cd : 0x596268;
    batch.put('tube', color, p, v(s.x / 2, s.y, s.x / 2));
    if (s.y < 2) continue;
    // 原管中心离墙 110 mm，卡座向墙伸至背板。
    const wall = p.x < 0 ? 1 : -1;
    for (let h = b.min.y + 0.44; h < b.max.y - 0.21; h += 1.82) {
      batch.box('tube', 0x828789, p.x, h, p.z, 0.068, 0.042, 0.068);
      batch.box('trim', 0x747a7a, p.x + wall * 0.086, h, p.z, 0.058, 0.04, 0.05);
      batch.box('trim', 0x646b70, p.x + wall * 0.103, h, p.z, 0.015, 0.11, 0.103);
    }
    for (let h = b.min.y + 0.19; h < b.max.y - 0.2; h += 3.64)
      batch.box('tube', color, p.x, h, p.z, 0.066, 0.102, 0.066);
  }
  // 只替换完全识别的方管。根节点的 visible 会随楼层切换，因此保留原节点和层级。
  mesh.geometry.setDrawRange(0, 0);
}

function roofing(batch: Batch, b: THREE.Box3, n: V) {
  const p = center(b), s = size(b);
  if (s.y > 0.001 || n.y < 0.999 || Math.min(s.x, s.z) < 1.1) return;
  const thin = Math.min(s.x, s.z) < 3.1, step = thin ? 1.3 : 4.25;
  const nx = Math.ceil(s.x / step), nz = Math.ceil(s.z / step);
  for (let i = 1; i < nx; i++)
    batch.box('joint', 0x727774, b.min.x + i * s.x / nx, p.y + 0.003, p.z, 0.018, 0.007, s.z);
  for (let i = 1; i < nz; i++)
    batch.box('joint', 0x717574, p.x, p.y + 0.004, b.min.z + i * s.z / nz, s.x, 0.02, 0.017);
  if (p.y < 10) return; // 雨棚敞口不做女儿墙收边。
  for (const sign of [-1, 1]) {
    const x = p.x + sign * (s.x / 2 - 0.015), z = p.z + sign * (s.z / 2 - 0.015);
    batch.box('trim', 0x7a8080, x, p.y + 0.08, p.z, 0.032, 0.16, s.z);
    batch.box('trim', 0x7a8080, p.x, p.y + 0.08, z, s.x - 0.06, 0.16, 0.032);
    batch.box('joint', 0x575e5d, x - sign * 0.067, p.y + 0.008, p.z, 0.104, 0.018, s.z);
    batch.box('joint', 0x575e5d, p.x, p.y + 0.008, z - sign * 0.067, s.x - 0.23, 0.018, 0.104);
  }
}

// 道路地面细节高度均小于原停车线 (12 mm)，不遮挡导视、编号或人行道。
// 仅在已建模的混凝土院坪范围内画分仓缝，避开厂房与宿舍的占地。
function paving(batch: Batch) {
  function yard(x0: number, y0: number, x1: number, y1: number) {
    for (let x = Math.floor(x0 / 4.5 + 1) * 4.5; x < x1; x += 4.5)
      batch.box('joint', 0x777876, x, 0.001, -(y0 + y1) / 2, 0.019, 0.003, y1 - y0);
    for (let y = Math.floor(y0 / 4.5 + 1) * 4.5; y < y1; y += 4.5)
      batch.box('joint', 0x777876, (x0 + x1) / 2, 0.0016, -y, x1 - x0, 0.003, 0.019);
  }
  yard(-40, -38, 33.05, -30); yard(-14, -30, 0, 25); yard(27.05, -30, 33.05, 25);
  yard(0, 20.07, 27.05, 25); yard(-40.2, 25, 32.64, 30); yard(-40.2, 30, 0, 79.07);
  yard(26.69, 30, 32.64, 79.07);
  for (const [x, y] of [[-1.82, -17], [-1.82, -4], [-1.82, 9.5], [-1.82, 19.5], [-5.82, 42.8],
    [-5.82, 53], [-5.82, 64.5], [29, -25], [29, -4], [29, 15], [29, 35], [29, 52], [29, 73]]) {
    batch.box('joint', 0x313536, x, 0.0035, -y, 0.306, 0.005, 0.556);
    for (let i = -7; i <= 7; i++) batch.box('trim', 0x747b7d, x, 0.0065, -y + i * 0.037, 0.305, 0.005, 0.018);
    for (const sign of [-1, 1]) batch.box('trim', 0x787b79, x + sign * 0.145, 0.0075, -y, 0.02, 0.005, 0.556);
  }
  // 原有钢柱脚板、地脚螺栓。
  for (let i = 0; i < 9; i++) {
    const x = -14.25, z = 12.2 - (33.1 / 8) * i;
    batch.box('trim', 0x62696b, x, 0.021, z, 0.39, 0.044, 0.39);
    for (const a of [-1, 1]) for (const c of [-1, 1])
      batch.box('tube', 0x949694, x + a * 0.139, 0.06, z + c * 0.139, 0.022, 0.042, 0.022);
  }
}

// 按原白模体量添加远景窗洞层次。背景材质比主楼低对比，不增加场地碰撞体。
function backdrop(batch: Batch, b: THREE.Box3, rand: () => number) {
  const p = center(b), s = size(b);
  if (Math.min(s.x, s.z, s.y) < 5 || Math.max(s.x, s.z) > 100) return;
  const high = s.y > 25, floors = Math.max(2, Math.round(s.y / (high ? 3.05 : 4.2)));
  const pitch = (s.y - 0.65) / floors;
  const glass = [0x87989e, 0x768990, 0x8a989a, 0x9ba7a7, 0xa6afaf, 0x738389];
  for (const n of [front, v(1, 0, 0), v(0, 0, -1), v(-1, 0, 0)]) {
    const x = alongX(n), len = x ? s.x : s.z, half = (x ? s.z : s.x) / 2;
    const columns = Math.max(2, Math.round(len / (high ? 3.3 : 5.7)));
    const q = new THREE.Quaternion().setFromUnitVectors(front, n);
    const band = (h: number, height: number, color: number) =>
      batch.box('wall', color, p.x + n.x * half, h, p.z + n.z * half, x ? len : 0.24, height, x ? 0.24 : len);
    band(b.max.y, 0.24, 0xb8b7af);
    band(0.34, 0.68, 0x8a8f8f);
    for (let i = 0; i < floors; i++) {
      const h = b.min.y + pitch * (i + 0.57);
      const width = (len - 1) / columns * (high ? 0.57 : 0.7), height = Math.min(2, pitch * 0.48);
      if (!high || i % 3 === 2) band(h - height / 2 - 0.12, 0.14, 0xbec1be);
      for (let j = 0; j < columns; j++) {
        const u = (len - 1) * ((j + 0.5) / columns - 0.5);
        const panes = high ? 2 : 3;
        for (let k = 0; k < panes; k++) {
          const a = u + width * ((k + 0.5) / panes - 0.5);
          batch.put('window', glass[Math.floor(rand() * glass.length)],
            v(p.x + (x ? a : (half + 0.024) * n.x), h, p.z + (x ? (half + 0.024) * n.z : a)),
            v(width / panes - 0.085, height, 1), q);
        }
      }
    }
  }
  batch.box('wall', 0xc4c3bc, p.x + 0.15 * s.x, b.max.y + 1, p.z - 0.11 * s.z, 0.23 * s.x, 2, 0.2 * s.z);
}

// 叶簇用一张确定性生成的透明纹理，枝杈沿三维冠层展开，近景能看到透光的空隙。
// 同一棵树在各方案和影片镜头间固定，不逐帧改变形状。
let leaves: THREE.CanvasTexture | undefined;
function leafTexture() {
  if (leaves) return leaves;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 512;
  const ctx = canvas.getContext('2d')!, rand = seeded(2826);
  ctx.translate(256, 256);
  for (let i = 0; i < 22; i++) {
    ctx.save(); ctx.rotate(i * 2.39996);
    const length = 108 + rand() * 111, slope = rand() * 35 - 17;
    ctx.strokeStyle = '#706550'; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.quadraticCurveTo(-8, -length * 0.5, slope, -length); ctx.stroke();
    for (let j = 0; j < 18; j++) {
      const f = (j + 1) / 19, sign = j % 2 ? 1 : -1;
      const x = f * f * slope - 16 * f * (1 - f), y = -length * f;
      ctx.save(); ctx.translate(x, y); ctx.rotate((0.38 + rand() * 0.86) * sign);
      const a = 17 + rand() * 24, w = a * (0.22 + rand() * 0.21);
      ctx.fillStyle = ['#bbbf97', '#bcc9a9', '#99a17e', '#e8e6b8', '#c4d2a8', '#9aa786'][Math.floor(6 * rand())];
      ctx.beginPath(); ctx.moveTo(0, 0);
      ctx.quadraticCurveTo(w, -a * 0.48, 0, -a); ctx.quadraticCurveTo(-w, -a * 0.4, 0, 0);
      ctx.fill(); ctx.restore();
    }
    ctx.restore();
  }
  leaves = new THREE.CanvasTexture(canvas);
  leaves.colorSpace = THREE.SRGBColorSpace; leaves.anisotropy = 4;
  return leaves;
}
function canopy(batch: Batch, mesh: THREE.Mesh, shrubs: boolean) {
  const clusters: THREE.Box3[] = [], rand = seeded(20261214);
  groups(mesh, shrubs ? 240 : 60, b => clusters.push(b));
  if (!clusters.length || !clusters.every(b => {
    const s = size(b);
    return Math.min(s.x, s.y, s.z) > 0.25 && Math.max(s.x, s.y, s.z) < 6;
  })) return;
  const greens = [0x688051, 0x829664, 0x537452, 0x496849, 0x91a467, 0x6b8559];
  for (const [i, b] of clusters.entries()) {
    const c = center(b), s = size(b);
    // 场地原模型每棵树 3 个相交的树冠，第一簇位于树干中轴。
    const trunk = center(clusters[i - i % 3]);
    if (!shrubs) {
      const fork = trunk.clone(); fork.y = Math.min(c.y * 0.68, trunk.y * 0.69);
      batch.stem(fork, c, 0.086);
      for (let j = 0; j < 4; j++) {
        const angle = (j + rand() * 0.7) * Math.PI / 2;
        batch.stem(fork.clone().lerp(c, 0.53), v(c.x + Math.cos(angle) * s.x * 0.33,
          c.y + (rand() - 0.15) * s.y * 0.3, c.z + Math.sin(angle) * s.z * 0.33), 0.045);
      }
    }
    const count = shrubs ? 24 : 46;
    const rotation = rand() * Math.PI * 2;
    for (let j = 0; j < count; j++) {
      const y = (j + 0.5) * 2 / count - 1, r = Math.sqrt(1 - y * y), angle = j * 2.39996 + rotation;
      const normal = v(r * Math.sin(angle), y, r * Math.cos(angle));
      const f = 0.11 + 0.33 * Math.sqrt(rand());
      const origin = normal.clone().multiply(s).multiplyScalar(f).add(c);
      const scale = (0.46 + rand() * 0.29) * Math.max(s.x, s.z);
      const q = new THREE.Quaternion().setFromUnitVectors(front, normal);
      q.multiply(new THREE.Quaternion().setFromAxisAngle(front, rand() * Math.PI * 2));
      const tint = y < -0.45 ? 0x456448 : greens[Math.floor(rand() * greens.length)];
      batch.put('frond', tint, origin, v(scale, scale * (0.74 + rand() * 0.31), 1), q);
    }
  }
  mesh.geometry.setDrawRange(0, 0);
}

// Historical scene indices 1/2 map to the site numbers 26/28. Keep GLBs
// unmodified and replace only the lettering on the west-facing sign anchors.
function updateSigns(root: THREE.Group) {
  const boards = new Map<string, THREE.MeshStandardMaterial>();
  for (const original of root.children.slice()) {
    const name = original.name.replace(/[\s_]+/g, '');
    const number = name.match(/^字([12])栋/);
    const vertical = name.startsWith('字开颜集团');
    if (!number && !vertical) continue;
    const label = vertical ? '凯颜集团' : number![1] === '1' ? '26栋' : '28栋';
    const bounds = new THREE.Box3().setFromObject(original), origin = bounds.getCenter(v(0, 0, 0));
    if (bounds.isEmpty()) continue;
    origin.x = bounds.min.x - 0.003;
    if (!boards.has(label)) {
      const canvas = document.createElement('canvas');
      canvas.width = vertical ? 256 : 1024; canvas.height = vertical ? 1024 : 512;
      const ctx = canvas.getContext('2d')!;
      ctx.font = 'bold ' + (vertical ? 209 : 409) + 'px "Microsoft YaHei", "PingFang SC", sans-serif';
      ctx.fillStyle='#ffffff'; ctx.textAlign='center'; ctx.textBaseline='middle';
      if (vertical) Array.from(label).forEach((char,i)=>ctx.fillText(char,128,128+256*i));
      else ctx.fillText(label,512,256,980);
      const texture = new THREE.CanvasTexture(canvas);
      texture.colorSpace = THREE.SRGBColorSpace; texture.anisotropy = 8;
      const material = new THREE.MeshStandardMaterial({map:texture, alphaTest:.28, roughness:.43, metalness:.13,
        emissive:0xffffff, emissiveIntensity:.17});
      material.name='门牌_'+label;
      boards.set(label,material);
    }
    const board=new THREE.Mesh(new THREE.PlaneGeometry(vertical?.45:1.78,vertical?1.9:.87),boards.get(label));
    board.position.copy(root.worldToLocal(origin)); board.rotation.y=-Math.PI/2;
    board.name='标识_门牌_'+label;
    board.castShadow=true; board.receiveShadow=true;
    root.remove(original); root.add(board);
  }
}

/** 在 trimSite 之后、提取 shells 和复制剖切材质之前调用一次。 */
export function addExteriorDetails(root: THREE.Group, scheme: string) {
  if (root.userData.exteriorDetails) return;
  root.updateMatrixWorld(true);
  updateSigns(root);
  const b26 = new Batch(), b28 = new Batch(), site = new Batch();
  const paint = scheme === 'asis' || scheme === 'eco', rand = seeded(26);
  for (const part of root.children) {
    const target = /^1栋_/.test(part.name) ? b26 : /^2栋_/.test(part.name) ? b28 : site;
    part.traverse(o => {
      const m = o as THREE.Mesh;
      if (!m.isMesh || Array.isArray(m.material)) return;
      const name = m.material.name;
      if (/绿玻璃|LowE玻璃/.test(name)) groups(m, 6, (b, n) => glazing(target, b, n, paint));
      else if (/卷帘门/.test(name)) groups(m, 6, (b, n) => shutter(target, b, n));
      else if (/屋面/.test(name)) groups(m, 6, (b, n) => roofing(target, b, n));
      else if (/雨水管/.test(name) && target !== site) drains(target, m, scheme === 'asis');
      else if (/周边建筑白模/.test(name)) groups(m, 36, b => backdrop(site, b, rand));
      else if (/树冠/.test(name)) canopy(site, m, /^平台/.test(part.name));
    });
  }
  paving(site);
  b26.flush(root, '1栋_外立面细节'); b28.flush(root, '2栋_外立面细节'); site.flush(root, '场地_外景细节');
  root.userData.exteriorDetails = true;
}
