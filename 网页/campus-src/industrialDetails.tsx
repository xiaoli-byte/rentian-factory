/**
 * Detail geometry for production cells and fitted workstations.
 * The layout remains authoritative. Dimensions are in metres, X east, Y north,
 * with the same THREE conversion (x, h, -y) used by the live twin.
 */
import * as THREE from 'three';
import type { CellDyn } from '../../无人仓储系统/web/src/twin/scene';

type Point = [number, number, number];
type Finish = 'paint' | 'metal' | 'soft' | 'lens';
type Form = 'block' | 'trim' | 'pin' | 'stud' | 'cushion' | 'back';
type Part = { matrix: THREE.Matrix4; color: number };
const V = (x: number, y: number, h: number) => new THREE.Vector3(x, h, -y);
const UP = V(0, 0, 1);
const ink = 0x23282c, graphite = 0x434c54, silver = 0xbac4c9, enamel = 0xd9dede, blue = 0x245886;
const finish: Record<Finish, THREE.MeshStandardMaterial> = {
  paint: new THREE.MeshStandardMaterial({ name: '近景_烤漆', roughness: 0.38, metalness: 0.19 }),
  metal: new THREE.MeshStandardMaterial({ name: '近景_拉丝钢', roughness: 0.27, metalness: 0.74 }),
  soft: new THREE.MeshStandardMaterial({ name: '近景_橡塑', roughness: 0.74 }),
  lens: new THREE.MeshStandardMaterial({ name: '近景_控制键', roughness: 0.22, metalness: 0.08 }),
};

// Rounded, extruded cross sections, unit bounds. No unique geometry per component.
function rounded(w: number, h: number, r: number) {
  const s = new THREE.Shape();
  s.moveTo(r, 0); s.lineTo(w - r, 0); s.quadraticCurveTo(w, 0, w, r);
  s.lineTo(w, h - r); s.quadraticCurveTo(w, h, w - r, h);
  s.lineTo(r, h); s.quadraticCurveTo(0, h, 0, h - r);
  s.lineTo(0, r); s.quadraticCurveTo(0, 0, r, 0);
  return new THREE.ExtrudeGeometry(s, { depth: 1, bevelEnabled: false, curveSegments: 3 })
    .translate(-w / 2, -h / 2, -0.5).scale(1 / w, 1 / h, 1);
}
function seatBack() {
  const geo = new THREE.BoxGeometry(1, 1, 1, 6, 3, 1);
  // Concave backrest, gently raked. Subdivide the wide face to bend the mesh
  // continuously, keeping both sides solid at grazing camera angles.
  const pos = geo.getAttribute('position');
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i);
    pos.setXYZ(i, x * (0.92 + 0.16 * y), y, pos.getZ(i) + y * 1.5 - 8 * x * x);
  }
  geo.computeVertexNormals();
  return geo;
}
const shapes: Record<Form, THREE.BufferGeometry> = {
  block: new THREE.BoxGeometry(),
  trim: rounded(1, 0.8, 0.04),
  pin: new THREE.CylinderGeometry(1, 1, 1, 16),
  stud: new THREE.CylinderGeometry(1, 1, 1, 6),
  cushion: rounded(1, 1, 0.15).rotateX(Math.PI / 2),
  back: seatBack(),
};

function markMesh(m: THREE.Mesh, label: string) {
  // Detail geometry is excluded by the existing fit-out filter in buildCollide.
  m.name = '装修_近景_' + label;
  m.userData.industrialDetail = true;
  m.receiveShadow = true;
}

class Parts {
  private batches = new Map<string, { shape: Form; surface: Finish; items: Part[] }>();
  private add(shape: Form, surface: Finish, color: number, center: THREE.Vector3, q: THREE.Quaternion, size: THREE.Vector3) {
    const key = shape + surface;
    let batch = this.batches.get(key);
    if (!batch) this.batches.set(key, batch = { shape, surface, items: [] });
    batch.items.push({ matrix: new THREE.Matrix4().compose(center, q, size), color });
  }
  box(x: number, y: number, h: number, w: number, d: number, t: number, color: number,
      surface: Finish = 'paint', form: Form = 'block', yaw = 0) {
    if (w <= 0 || d <= 0 || t <= 0) return;
    this.add(form, surface, color, V(x, y, h), new THREE.Quaternion().setFromAxisAngle(UP, yaw), new THREE.Vector3(w, t, d));
  }
  rod(a: Point, b: Point, r: number, color: number, surface: Finish = 'metal', hex = false) {
    const p = V(...a), v = V(...b).sub(p), len = v.length();
    if (len < 0.0001 || r <= 0) return;
    const q = new THREE.Quaternion().setFromUnitVectors(UP, v.divideScalar(len));
    this.add(hex ? 'stud' : 'pin', surface, color, p.addScaledVector(v, len / 2), q, new THREE.Vector3(r, len, r));
  }
  flush(root: THREE.Object3D) {
    let n = 0;
    for (const [key, { shape, surface, items }] of this.batches) {
      const mesh = new THREE.InstancedMesh(shapes[shape], finish[surface], items.length);
      markMesh(mesh, key);
      mesh.castShadow = surface !== 'lens' && shape !== 'stud';
      const c = new THREE.Color();
      items.forEach(({ matrix, color }, i) => { mesh.setMatrixAt(i, matrix); mesh.setColorAt(i, c.setHex(color)); });
      mesh.computeBoundingSphere();
      root.add(mesh);
      n += items.length;
    }
    return n;
  }
}

type Tile = [number, number, number, number];
const panel: Tile = [0, 0, 512, 320], barcode: Tile = [520, 0, 248, 124];
const vent: Tile = [520, 132, 248, 184], caution: Tile = [776, 0, 244, 120];
const fan: Tile = [786, 126, 190, 190];
const badge = (i: number): Tile => [(i % 4) * 256 + 3, 328 + Math.floor(i / 4) * 80, 250, 74];

// One small sRGB atlas and one indexed draw per floor, including all variable
// equipment tags. The panel is a diagram, explicitly marked as a simulation.
function artwork(ids: string[]) {
  if (typeof document === 'undefined') return null;
  const c = document.createElement('canvas');
  c.width = 1024; c.height = ids.length ? 1024 : 512;
  const ctx = c.getContext('2d');
  if (!ctx) return null;
  const rect = (x: number, y: number, w: number, h: number, col: string) => {
    ctx.fillStyle = col; ctx.fillRect(x, y, w, h);
  };
  const type = (x: number, y: number, s: string, px: number, col: string) => {
    ctx.font = 'bold ' + px + 'px Arial, sans-serif'; ctx.fillStyle = col; ctx.fillText(s, x, y);
  };
  rect(0, 0, 1024, c.height, '#172128');
  rect(4, 4, 504, 48, '#235579');
  type(18, 36, 'PROCESS   /   CYCLE', 25, '#e6f4ff');
  type(438, 36, 'SIM', 22, '#86e7de');
  for (let j = 0; j < 11; j++) rect(24 + j * 29, 76, 1, 162, '#426076');
  for (let j = 0; j <= 6; j++) rect(24, 76 + j * 27, 290, 1, '#426076');
  ['#74dfc9', '#f4b466'].forEach((color, k) => {
    ctx.beginPath(); ctx.lineWidth = 4; ctx.strokeStyle = color;
    for (let x = 0; x <= 290; x++) {
      const f = Math.max(0, x - 21 - k * 30);
      const a = (1 - Math.exp(-f / 13)) * Math.exp(-Math.max(0, f - 97 + 32 * k) / 48);
      ctx.lineTo(x + 24, 225 - a * (128 - 52 * k));
    }
    ctx.stroke();
  });
  for (let j = 0; j < 5; j++) {
    rect(335, 76 + j * 34, 146, 22, '#354753');
    rect(335, 76 + j * 34, [117, 81, 91, 56, 75][j], 22, j < 3 ? '#63a9ad' : '#729ebd');
    rect(10 + j * 100, 262, 91, 44, j === 0 ? '#316ca0' : '#354753');
    type(29 + j * 100, 290, ['AUTO', 'MIX', 'SET', 'LOG', 'I/O'][j], 17, '#e4eced');
  }
  rect(...barcode, '#f1efdf');
  for (let i = 0; i < 52; i++) rect(533 + i * 4.25, 43, 1 + (i * 7 + i * i) % 3, 68, '#292927');
  type(532, 29, 'LOT   /   MATERIAL', 18, '#23242a');
  rect(...vent, '#303739');
  for (let i = 0; i < 10; i++) {
    rect(526, 139 + i * 17, 236, 8, '#69737a');
    rect(526, 139 + i * 17, 236, 2, '#969fa4');
  }
  rect(...caution, '#eab441');
  ctx.beginPath(); ctx.moveTo(829, 18); ctx.lineTo(869, 95); ctx.lineTo(789, 95);
  ctx.closePath(); ctx.lineWidth = 7; ctx.strokeStyle = '#171a1e'; ctx.stroke();
  type(822, 84, '!', 52, '#171a1e'); type(880, 55, 'CAUTION', 26, '#171a1e'); type(880, 83, 'HOT SURFACE', 17, '#171a1e');
  ctx.strokeStyle = '#69747b'; ctx.lineWidth = 5;
  for (let i = 12; i <= 90; i += 10) {
    ctx.beginPath(); ctx.arc(881, 221, i, 0, Math.PI * 2); ctx.stroke();
  }
  for (const s of [-1, 1]) {
    ctx.beginPath(); ctx.moveTo(817, 221 - s * 64); ctx.lineTo(945, 221 + s * 64); ctx.stroke();
  }
  ids.slice(0, 32).forEach((id, i) => {
    const tile = badge(i), [x, y] = tile;
    rect(...tile, '#e7eaed'); rect(x, y, 67, 74, '#245482');
    type(x + 9, y + 48, '26', 40, '#fff'); type(x + 86, y + 56, id, 54, '#1e2b35');
  });
  const map = new THREE.CanvasTexture(c);
  map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 4;
  return map;
}

class Plates {
  private pos: number[] = [];
  private uv: number[] = [];
  private index: number[] = [];
  constructor(private ids: string[] = []) {}
  face(tile: Tile, x: number, y: number, h: number, w: number, t: number, nx: number, ny: number) {
    const i = this.pos.length / 3, [a, b, tw, th] = tile;
    for (const [r, s] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
      const dx = w * (r - 0.5);
      this.pos.push(x - ny * dx, h + t * (s - 0.5), -y - nx * dx);
      this.uv.push((a + 2 + (tw - 4) * r) / 1024, 1 - (b + 2 + (th - 4) * (1 - s)) / (this.ids.length ? 1024 : 512));
    }
    this.index.push(i, i + 1, i + 2, i, i + 2, i + 3);
  }
  flush(root: THREE.Object3D) {
    if (!this.pos.length) return;
    const map = artwork(this.ids);
    if (!map) return;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setIndex(this.index); g.computeVertexNormals();
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({
      name: '近景_丝印', map, roughness: 0.42, emissiveMap: map, emissive: 0xffffff, emissiveIntensity: 0.14,
    }));
    // The hoist sequence removes the destination equipment by triangle.
    // Its screens must disappear and be restored with the same operation.
    markMesh(m, this.ids.length ? '标牌' : '产线设备_标牌');
    root.add(m);
  }
}

/** Fit details around the original static forms. Mould clearance, moving platen,
 * robot sweep and supply-pipe centres are deliberately left untouched. */
export function detailCellFloor(root: THREE.Object3D, cells: readonly CellDyn[]) {
  if (root.userData.cellDetailCount !== undefined) return;
  const p = new Parts(), labels = new Plates(cells.map(c => c.g.id));
  cells.forEach(({ g }, index) => {
    const { d, L, H, ly, xv } = g;
    const op = Math.sign(ly - g.yc) || 1;
    const twin = g.kind.includes('双色') && g.W > 2.2;
    const vertical = g.kind.includes('立式');
    const yc = twin ? g.yc + op * (g.W - 1.9) / 2 : g.yc;
    const R = twin ? 0.95 : g.W / 2;
    const X = (u: number) => g.wx + d * u * L;
    const accent = g.kind.includes('日精') ? 0x41787b : blue;

    // Plinth, folded service panels and recessed handles, both faces.
    for (const side of [-1, 1]) {
      const y = yc + side * R;
      const n = Math.max(3, Math.round(L / 0.98));
      const width = L / n;
      p.box(X(0.5), y, 0.07, L, 0.018, 0.14, ink, 'soft');
      p.box(X(0.5), y, 0.821, L, 0.021, 0.06, accent);
      for (let i = 0; i < n; i++) {
        const x = X((i + 0.5) / n);
        p.box(x, y + side * 0.003, 0.46, width - 0.01, 0.009, 0.625, graphite);
        p.box(x, y + side * 0.01, 0.46, width - 0.02, 0.012, 0.614, i % 3 ? enamel : 0xcfd6d8, 'paint', 'trim');
        p.box(x + d * (width / 2 - 0.098), y + side * 0.017, 0.625, 0.095, 0.015, 0.033, ink, 'soft');
        if (i === 0 || i === n - 1) labels.face(vent, x, y + side * 0.019, 0.42, Math.min(0.46, width - 0.11), 0.275, 0, side);
        for (const h of [0.26, 0.66]) p.box(x - d * (width / 2 - 0.025), y + side * 0.019, h, 0.029, 0.017, 0.069, silver, 'metal');
      }
    }

    // Sliding guard trim and handle. The inspection window stays transparent.
    const u0 = vertical ? 0.38 : 0.56, u1 = vertical ? 0.96 : 0.92;
    const z0 = vertical ? 1.05 : 1, z1 = vertical ? H - 0.6 : H - 0.12;
    const front = yc + op * (R + 0.028);
    for (const h of [z0, z1]) {
      p.box(X((u0 + u1) / 2), front, h, L * (u1 - u0), 0.04, 0.065, graphite);
      p.box(X((u0 + u1) / 2), front + op * 0.021, h + 0.009, L * (u1 - u0), 0.006, 0.009, silver, 'metal');
    }
    for (const u of [u0, u1]) p.box(X(u), front, (z1 + z0) / 2, 0.057, 0.044, z1 - z0, graphite);
    const handleX = X(u0) + d * 0.055, hz = (z0 + z1) / 2;
    for (const h of [hz - 0.135, hz + 0.135]) p.rod([handleX, front, h], [handleX, front + op * 0.073, h], 0.014, silver);
    p.rod([handleX, front + op * 0.073, hz - 0.14], [handleX, front + op * 0.073, hz + 0.14], 0.014, graphite, 'soft');

    if (!vertical) {
      // Machined tie-bar ends on the fixed platens. No geometry is attached
      // to the sliding centre plate or suspended in the crane path.
      for (const [u, dx] of [[0.5, -d], [0.98, d]]) {
        for (const dy of [-R + 0.16, R - 0.16]) for (const h of [1.15, H - 0.25]) {
          p.rod([X(u), yc + dy, h], [X(u) + dx * 0.021, yc + dy, h], 0.079, graphite);
          p.rod([X(u) + dx * 0.021, yc + dy, h], [X(u) + dx * 0.054, yc + dy, h], 0.059, silver, 'metal', true);
        }
      }
      const barrel = (y: number, from: number, to: number, r: number, roof: number, u: number, radius: number) => {
        const x = X(u), top = Math.min(2.3, H);
        // Spun steel barrel rims, gasket and sight window.
        for (const h of [roof + 0.026, top - 0.065, top - 0.018]) {
          p.rod([x, y, h - 0.012], [x, y, h + 0.012], radius + 0.011, h === top - 0.065 ? graphite : silver);
        }
        const windowH = (top - roof) * 0.53;
        p.box(x, y + op * radius, (top + roof) / 2, 0.062, 0.013, windowH, ink, 'soft');
        p.box(x, y + op * (radius + 0.007), (top + roof) / 2, 0.039, 0.007, windowH * 0.84, 0x95adbc, 'lens');
        for (const sign of [-1, 1]) {
          const by = y + sign * r;
          p.box(X((from + to) / 2), by, 1.135, L * (to - from), 0.028, 0.369, 0x81919b, 'metal');
          for (let j = 0; j <= 6; j++) {
            const sx = X(from + (to - from) * j / 6);
            p.box(sx, by + sign * 0.017, 1.135, 0.024, 0.022, 0.375, silver, 'metal');
          }
          labels.face(caution, X(from + (to - from) * 0.25), by + sign * 0.018, 1.15, 0.174, 0.086, 0, sign);
          labels.face(vent, X(from + (to - from) * 0.75), by + sign * 0.018, 1.15, 0.229, 0.14, 0, sign);
        }
      };
      barrel(yc, 0.04, 0.46, 0.38, 1.45, 0.3, 0.28);
      if (twin) barrel(g.yc - op * (g.W / 2 - 0.55), 0.06, 0.5, 0.32, 1.4, 0.28, 0.24);
      const plateEnd = X(0.98);
      const spanH = Math.min(0.365, (H - 1) * 0.45);
      p.box(plateEnd + d * 0.007, yc, (H + 0.9) / 2, 0.021, R * 1.24, spanH + 0.045, graphite);
      p.box(plateEnd + d * 0.017, yc, (H + 0.9) / 2, 0.022, R * 1.22, spanH + 0.025, enamel);
      if (index < 32) labels.face(badge(index), plateEnd + d * 0.032, yc, (H + 0.9) / 2, R * 1.02, spanH * 0.77, d, 0);
    }

    // Operator console, selector keys, mushroom stop, status-light foot.
    const cx = X(vertical ? 0.15 : 0.46), cy = yc + op * (R + (vertical ? 0.28 : 0.018));
    const cw = Math.min(0.405, (vertical ? 0.3 : 0.08) * L - 0.018);
    p.box(cx, cy, 1.385, cw, 0.065, 0.839, ink, 'soft', 'trim');
    p.box(cx, cy + op * 0.033, 1.385, cw - 0.024, 0.014, 0.814, graphite, 'paint', 'trim');
    labels.face(panel, cx, cy + op * 0.044, 1.548, cw - 0.052, 0.264, 0, op);
    if (index < 32) labels.face(badge(index), cx, cy + op * 0.044, 1.732, cw * 0.72, 0.066, 0, op);
    for (let i = -2; i <= 2; i++) {
      const px = cx + i * cw * 0.155;
      for (const h of [1.28, 1.35]) p.box(px, cy + op * 0.043, h, 0.04, 0.018, 0.042, i === 2 ? 0x76a0a3 : 0xa6afb0, 'lens');
    }
    for (const [k, tint] of [[-1, 0xb61d16], [0, ink], [1, 0x37a879]]) {
      const x = cx + cw * 0.285 * k, r = k < 0 ? 0.036 : 0.022;
      p.rod([x, cy + op * 0.033, 1.117], [x, cy + op * 0.058, 1.117], r + 0.014, k < 0 ? 0xe6b339 : silver, 'paint');
      p.rod([x, cy + op * 0.058, 1.117], [x, cy + op * 0.082, 1.117], r, tint, 'lens');
    }
    const lampY = yc + op * (R + (vertical ? 0.14 : -0.14));
    p.rod([cx, lampY, 1.83], [cx, lampY, 1.863], 0.086, ink, 'soft');

    // Vision tunnel and belt return. Keep the original animated scan lamp.
    for (const sign of [-1, 1]) {
      const y = ly + sign * 0.42, mid = (g.ce + g.c0) / 2, width = Math.abs(g.ce - g.c0);
      for (const offset of [-0.377, 0.377]) p.box(xv + offset, y, 1.38, 0.032, 0.037, 0.755, silver, 'metal');
      p.box(xv, y + sign * 0.007, 1.385, 0.7, 0.025, 0.67, 0x3c484e, 'paint', 'trim');
      labels.face(fan, xv - 0.133, y + sign * 0.023, 1.444, 0.237, 0.237, 0, sign);
      labels.face(barcode, xv + 0.172, y + sign * 0.023, 1.218, 0.178, 0.09, 0, sign);
      for (const h of [0.697, 0.758, 0.793]) p.box(mid, ly + sign * 0.28, h, width, 0.036, 0.024, h < 0.75 ? ink : silver, 'metal');
      for (let x = Math.min(g.ce, g.c0) + 0.091; x < Math.max(g.ce, g.c0); x += 0.425) {
        p.rod([x, ly + sign * 0.297, 0.758], [x, ly + sign * 0.305, 0.758], 0.013, graphite, 'metal', true);
      }
    }
  });
  labels.flush(root);
  root.userData.cellDetailCount = p.flush(root);
}

interface Top { name: string; x: number; y: number; z: number; w: number; d: number }
const near = (a: number, b: number) => Math.abs(a - b) < 0.001;

// The exported GLBs group many separate parts in each material. Read the
// original flat rectangular faces instead of guessing positions from room grids.
// Both constituent triangles have the same extrema regardless of diagonal.
function workSurfaces(root: THREE.Object3D, plates: Plates) {
  const tops: Top[] = [], seen = new Set<string>();
  const a = new THREE.Vector3(), b = a.clone(), c = a.clone();
  const ab = a.clone(), ac = a.clone(), normal = a.clone();
  root.updateWorldMatrix(true, true);
  const inverse = root.matrixWorld.clone().invert(), m = new THREE.Matrix4();
  root.traverse(o => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || Array.isArray(mesh.material) || !/产线设备|家具/.test(o.name + o.parent?.name)) return;
    const name = mesh.material.name;
    if (!/^(网椅_灰|台面_白|防静电台垫_绿|铝型材|周转箱|纸箱|柜体|屏幕|LED灯管|沙发_布|缝纫机头_白)/.test(name)) return;
    const { index, attributes: { position } } = mesh.geometry;
    if (!position) return;
    const point = (i: number, vec: THREE.Vector3) => vec.fromBufferAttribute(position, index ? index.getX(i) : i).applyMatrix4(m);
    m.multiplyMatrices(inverse, mesh.matrixWorld);
    for (let i = 0; i + 2 < (index?.count ?? position.count); i += 3) {
      point(i, a); point(i + 1, b); point(i + 2, c);
      const screen = name.startsWith('屏幕');
      if (!screen && (!near(a.y, b.y) || !near(a.y, c.y))) continue;
      normal.crossVectors(ab.subVectors(b, a), ac.subVectors(c, a));
      if (!screen && normal.y <= 0) continue;
      const x0 = Math.min(a.x, b.x, c.x), x1 = Math.max(a.x, b.x, c.x);
      const y0 = -Math.max(a.z, b.z, c.z), y1 = -Math.min(a.z, b.z, c.z);
      const z0 = Math.min(a.y, b.y, c.y), z = Math.max(a.y, b.y, c.y);
      const x = (x0 + x1) / 2, y = (y0 + y1) / 2, w = x1 - x0, d = y1 - y0;
      const key = name + [x, y, z, w, d].map(q => Math.round(q * 1000)).join('/');
      if (seen.has(key)) continue;
      seen.add(key);
      if (screen) {
        if (Math.max(w, d) < 0.08 || Math.min(w, d) > 0.0001 || z - z0 < 0.055) continue;
        const nx = Math.sign(normal.x), ny = -Math.sign(normal.z);
        plates.face(panel, x + nx * 0.001, y + ny * 0.001, (z + z0) / 2, Math.max(w, d) * 0.985, (z - z0) * 0.984, nx, ny);
      } else if (Math.abs(normal.y - w * d) < 0.00001) tops.push({ name, x, y, z, w, d });
    }
  });
  return tops;
}

function stationSeat(p: Parts, seat: Top, desks: Top[]) {
  const { x, y } = seat;
  let best = 0.76, nx = 0, ny = 1;
  for (const table of desks) {
    const dx = table.x - x, dy = table.y - y;
    const u = Math.max(0, Math.abs(dx) - table.w / 2), v = Math.max(0, Math.abs(dy) - table.d / 2);
    const gap = Math.hypot(u, v);
    if (gap >= best) continue;
    best = gap;
    const useX = gap ? u > v : Math.abs(dx) / table.w > Math.abs(dy) / table.d;
    nx = useX ? Math.sign(dx) : 0; ny = useX ? 0 : Math.sign(dy);
  }
  const yaw = Math.atan2(-nx, ny);
  const backX = x - nx * 0.204, backY = y - ny * 0.204;
  p.box(backX, backY, 0.692, 0.396, 0.022, 0.336, 0x3e464e, 'soft', 'back', yaw);
  p.box(backX, backY, 0.5, 0.076, 0.023, 0.19, ink, 'soft', 'block', yaw);
  p.box(x, y, 0.48, 0.448, 0.448, 0.031, 0x626a70, 'soft', 'cushion');
  p.box(x, y, 0.408, 0.237, 0.205, 0.035, ink, 'soft');
  p.rod([x, y, 0.056], [x, y, 0.225], 0.049, graphite, 'paint', true);
  for (let j = 0; j < 5; j++) {
    const angle = yaw + j * Math.PI * 0.4;
    const dx = Math.cos(angle), dy = Math.sin(angle);
    p.box(x + 0.11 * dx, y + 0.11 * dy, 0.063, 0.202, 0.035, 0.03, graphite, 'paint', 'block', angle);
    p.box(x + 0.19 * dx, y + 0.19 * dy, 0.03, 0.05, 0.04, 0.056, ink, 'soft', 'block', angle);
  }
}

function partsTray(p: Parts, labels: Plates, top: Top) {
  const { x, y, z, w, d } = top;
  if (!near(z, 1.34) || !near(Math.max(w, d), 0.3) || !near(Math.min(w, d), 0.24)) return;
  const along = w > d;
  p.box(x, y, z, w + 0.009, d + 0.009, 0.014, 0x23528c, 'soft');
  p.box(x, y, z + 0.008, w - 0.018, d - 0.018, 0.004, 0x16345a, 'soft');
  for (const sign of [-1, 1]) {
    const nx = along ? 0 : sign, ny = along ? sign : 0;
    labels.face(barcode, x + nx * 0.122, y + ny * 0.122, z - 0.051, 0.104, 0.051, nx, ny);
  }
  const variant = Math.abs(Math.round(x * 23 + y * 17)) % 4;
  if (variant < 3) {
    const tint = [0x9ca7aa, 0xd5d6ce, 0x587386][variant];
    for (const sign of [-1, 1]) p.box(x + sign * (along ? 0.057 : 0), y + sign * (along ? 0 : 0.057), z + 0.014,
      along ? 0.089 : 0.131, along ? 0.131 : 0.089, 0.018 + (sign === 1 ? 0.005 : 0), tint, 'soft');
  }
}

/** Local floor-space details stay inside the equipment or furniture footprints. */
export function detailUpperFloor(root: THREE.Object3D) {
  if (root.userData.upperDetailCount !== undefined) return;
  const p = new Parts(), labels = new Plates();
  const tops = workSurfaces(root, labels);
  const desks = tops.filter(t => /^(台面_白|防静电台垫_绿)/.test(t.name) && t.z >= 0.74 && t.z <= 0.8);
  for (const top of tops) {
    const { x, y, z, w, d, name } = top;
    const along = w > d;
    if (name.startsWith('网椅') && near(z, 0.48) && near(w, 0.46) && near(d, 0.46)) {
      stationSeat(p, top, desks);
    } else if (name.startsWith('缝纫机头') && near(w,.46) && near(d,.13)) {
      p.box(x,y-.066,z-.023,.411,.005,.013,blue);
      p.box(x-.18,y-.069,z-.056,.082,.007,.043,graphite,'paint','trim');
      for(const dx of [-.199,-.167]) p.rod([x+dx,y-.074,z-.056],[x+dx,y-.088,z-.056],.011,silver,'metal');
      labels.face(barcode,x+.118,y-.069,z-.061,.085,.031,0,-1);
      p.box(x-.195,y,z+.006,.082,.044,.013,graphite,'soft','trim');
      for(const off of [-.014,.014]) p.rod([x-.195+off,y,z+.012],[x-.195+off,y,z+.048],.008,silver,'metal');
    } else if (name.startsWith('台面_白') && near(z,.75) && d>2.9 && w>1 && w<1.6) {
      // Shared table, with recessed power covers and a few meeting notebooks.
      for(const sign of [-1,1]){
        p.box(x,y+sign*d*.22,z+.0015,.115,.238,.003,graphite,'soft','trim');
        p.box(x,y+sign*d*.22,z+.004,.108,.219,.003,silver,'metal','trim');
        for(const j of [-1,0,1]){
          if(j===sign)continue;
          const xx=x+sign*(w/2-.181), yy=y+j*.607;
          p.box(xx,yy,z+.009,.197,.146,.018,sign===1?0x36536b:0x486b63,'soft','trim');
          p.box(xx,yy,z+.019,.187,.139,.002,0xece8d9);
          p.rod([xx-.068,yy+.088,z+.005],[xx+.07,yy+.088,z+.005],.005,ink,'metal');
        }
      }
      p.rod([x,y,z],[x,y,z+.024],.094,graphite,'soft');
      p.rod([x,y,z+.024],[x,y,z+.027],.078,ink,'metal');
    } else if (name.startsWith('周转箱')) {
      partsTray(p, labels, top);
    } else if (name.startsWith('铝型材') && near(w, 0.04) && near(d, 0.04)) {
      if (near(z, 0.72) || near(z, 0.75)) {
        p.rod([x, y, 0.001], [x, y, 0.023], 0.041, ink, 'soft', true);
        p.rod([x, y, 0.023], [x, y, 0.057], 0.033, silver, 'metal', true);
      }
      if (near(z, 1.95)) for (const s of [-1, 1]) {
        p.box(x + s * 0.02, y, 1.362, 0.003, 0.007, 1.074, graphite, 'metal');
        p.box(x, y + s * 0.02, 1.362, 0.007, 0.003, 1.074, graphite, 'metal');
      }
    } else if (name.startsWith('LED灯管') && near(z, 1.86)) {
      for (const s of [-1, 1]) {
        p.box(x + (along ? 0 : s * 0.067), y + (along ? s * 0.067 : 0), 1.866,
          along ? w : 0.01, along ? 0.01 : d, 0.02, silver, 'metal');
        p.box(x + (along ? s * w / 2 : 0), y + (along ? 0 : s * d / 2), 1.876,
          along ? 0.035 : 0.14, along ? 0.14 : 0.035, 0.047, graphite, 'soft');
      }
    } else if (name.startsWith('纸箱') && Math.min(w, d) > 0.21) {
      p.box(x, y, z + 0.0015, along ? w : 0.052, along ? 0.052 : d, 0.003, 0xb08b60);
      labels.face(barcode, x, y - d / 2 - 0.002, z - 0.085, 0.139, 0.071, 0, -1);
    } else if (name.startsWith('柜体') && z > 0.87 && Math.min(w, d) > 0.26) {
      const n = Math.ceil(Math.max(w, d) / (z > 1.65 ? 0.371 : 0.53));
      const pitch = Math.max(w, d) / n;
      for (const s of [-1, 1]) {
        const nx = along ? 0 : s, ny = along ? s : 0;
        const at = (u: number, h: number, width: number, height: number, c: number) => {
          p.box(x + (along ? u : nx * w / 2), y + (along ? ny * d / 2 : u), h,
            along ? width : 0.012, along ? 0.012 : width, height, c);
        };
        at(0, 0.044, pitch * n, 0.085, graphite);
        for (let i = 0; i < n; i++) {
          const u = (i - n / 2 + 0.5) * pitch;
          if (i) at(u - pitch / 2, z / 2 + 0.04, 0.006, z - 0.085, graphite);
          at(u + (i % 2 ? -1 : 1) * (pitch / 2 - 0.045), z * 0.65, 0.018, 0.113, ink);
          if (z > 1.65) labels.face(vent, x + (along ? u : nx * (w / 2 + 0.003)), y + (along ? ny * (d / 2 + 0.003) : u), z - 0.163, pitch * 0.54, 0.11, nx, ny);
        }
      }
    }
  }
  labels.flush(root);
  root.userData.upperDetailCount = p.flush(root);
}
