import * as THREE from 'three';

// Building coordinates use (east, height, −north), in metres. The 1F twin
// and the upper GLBs have different wall thicknesses and shaft positions.
const box = new THREE.BoxGeometry();
const round = new THREE.CylinderGeometry(.5, .5, 1, 20);
const hex = new THREE.CylinderGeometry(.5, .5, 1, 6);
const steel = new THREE.MeshStandardMaterial({ name: '货梯_不锈钢', roughness: .31, metalness: .68 });
const paint = new THREE.MeshStandardMaterial({ name: '货梯_粉末涂装', roughness: .48, metalness: .22 });
const light = new THREE.MeshBasicMaterial({ name: '货梯_指示灯', toneMapped: false });
const ink = 0x171d21, seal = 0x30373b, grey = 0x58656c, aluminium = 0xb6bfc3, edge = 0xe1e5e5;
const axisZ = Math.PI / 2, amber = 0xf9b25c;

// Long vertical polishing marks, soft variation across each leaf, contact
// darkening at the sill and under the lintel. Stable across camera moves.
function brushedSteel() {
  const w = 512, h = 512, bytes = new Uint8Array(w * h * 4);
  let seed = 197;
  function grain() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296 - .5;
  }
  for (let x = 0; x < w; x++) {
    const u = x / w;
    const stripe = grain() * 17 + 9 * Math.cos(9 * u) + 4 * Math.sin(23 * u);
    let smudge = 0;
    for (let y = 0; y < h; y++) {
      const t = y / h, i = (y * w + x) * 4;
      smudge = smudge * .91 + grain() * 5;
      const v = 201 + stripe + smudge + grain() * 6 - 46 * Math.exp(-t * 11)
        - 37 * Math.exp((t - 1) * 28) - 21 * Math.exp(-Math.min(u, 1 - u) * 130);
      bytes[i] = v; bytes[i + 1] = v + 4; bytes[i + 2] = v + 6; bytes[i + 3] = 255;
    }
  }
  const map = new THREE.DataTexture(bytes, w, h);
  map.colorSpace = THREE.SRGBColorSpace; map.generateMipmaps = true;
  map.minFilter = THREE.LinearMipmapLinearFilter; map.magFilter = THREE.LinearFilter;
  map.needsUpdate = true;
  return new THREE.MeshStandardMaterial({ name: '货梯_竖拉丝层门', map, metalness: .59, roughness: .34 });
}
let brushed: THREE.MeshStandardMaterial;

class Parts {
  private batches = new Map<THREE.Material, Map<THREE.BufferGeometry, [THREE.Matrix4, number][]>>();
  private part(shape: THREE.BufferGeometry, mat: THREE.Material, color: number,
    x: number, y: number, z: number, w: number, h: number, d: number, rx = 0, rz = 0) {
    if (!this.batches.has(mat)) this.batches.set(mat, new Map());
    const byShape = this.batches.get(mat)!;
    if (!byShape.has(shape)) byShape.set(shape, []);
    const m = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, 0, rz));
    m.scale(new THREE.Vector3(w, h, d)).setPosition(x, y, z);
    byShape.get(shape)!.push([m, color]);
  }
  block(x: number, y: number, z: number, w: number, h: number, d: number,
    color: number, mat: THREE.Material = paint, rz = 0) {
    this.part(box, mat, color, x, y, z, w, h, d, 0, rz);
  }
  pin(x: number, y: number, z: number, diameter: number, length: number, color: number,
    mat: THREE.Material = steel, axis: 'x'|'y'|'z' = 'z', shape = round) {
    this.part(shape, mat, color, x, y, z, diameter, length, diameter,
      axis === 'z' ? axisZ : 0, axis === 'x' ? axisZ : 0);
  }
  install(parent: THREE.Object3D, name: string, x: number, z: number, yaw = 0) {
    const group = new THREE.Group();
    group.name = name;
    group.position.set(x, 0, z); group.rotation.y = yaw;
    for (const [mat, shapes] of this.batches) for (const [shape, parts] of shapes) {
      const mesh = new THREE.InstancedMesh(shape, mat, parts.length);
      mesh.name = mat.name;
      parts.forEach(([m, color], i) => {
        mesh.setMatrixAt(i, m);
        mesh.setColorAt(i, new THREE.Color(color));
      });
      mesh.castShadow = mesh.receiveShadow = mat !== light;
      group.add(mesh);
    }
    parent.add(group);
  }
}

// The original closed-door slab remains behind this assembly. The digital
// number is the landing itself, not a simulated live car position.
function landing(parent: THREE.Object3D, floor: number, cx: number, z: number,
  w: number, offset: number, frame: number, height: number, exterior = false) {
  const p = new Parts(), b = p.block.bind(p), pin = p.pin.bind(p);
  // 28-1F keeps the shell for its façade. Its older 2.40 m slab projects
  // 50 mm past the core, outside the measured 1.50 m opening. Flush returns
  // cover only the two exposed strips without changing the shell mesh.
  const hasReturns = !exterior && floor === 1 && w === 1.50;
  if (hasReturns) {
    b(-1.195, 1.303, .028, .605, 2.606, .058, 0xb9c1c2);
    b(.927, 1.303, .028, .072, 2.606, .058, 0xb9c1c2);
    b(-1.482, 1.303, .059, .014, 2.606, .007, grey, steel);
  }
  const half = w / 2, front = frame + .015, top = height + .104;
  brushed ??= brushedSteel();
  b(0, height / 2, offset - .004, w, height, .018, ink);
  for (const side of [-1, 1]) {
    const x = side * half / 2;
    b(x, height / 2, offset + .011, half - .012, height - .033, .012,
      side < 0 ? 0xf4f4f2 : 0xffffff, brushed);
    b(side * .008, height / 2, offset + .018, .003, height - .034, .003, edge, steel);
    b(x, .087, offset + .019, half - .024, .128, .004, 0x90999c, steel);
    for (const dx of [-1, 1]) pin(x + dx * (half / 2 - .034), .087, offset + .022, .009, .003, grey);
    const post = side * (half + .071);
    b(post, top / 2, frame / 2, .158, top, frame, grey, steel);
    b(post, top / 2, frame + .006, .145, top, .015, aluminium, steel);
    b(side * (half - .002), height / 2, (frame + offset) / 2, .022, height, frame - offset + .008, seal);
    b(side * (half + .014), height / 2, front, .008, height, .006, edge, steel);
    b(post, .205, front + .002, .148, .39, .009, grey, steel);
    for (const y of [.06, .35]) pin(post, y, front + .008, .015, .003, aluminium);
    const skirt = hasReturns && side < 0 ? .596 : .35;
    const apron = side * (half + .15 + skirt / 2);
    const standOff = hasReturns ? .057 : 0;
    b(apron, .075, standOff + .009, skirt, .148, .024, 0x727f81, steel);
    b(apron, .021, standOff + .023, skirt, .024, .009, seal);
  }
  b(0, top, front - .045, w + .302, .21, .095, aluminium, steel);
  b(0, height + .013, front + .004, w, .017, .014, seal);
  b(0, height + .017, front + .012, w * .74, .006, .004, 0xfff0d3, light);
  b(0, top, front + .006, .306, .144, .018, grey, steel);
  b(0, top, front + .017, .289, .129, .006, ink);
  // A recessed 5 × 7 dot-matrix floor indicator.
  const digit = [[0], [4, 12, 4, 4, 4, 4, 14], [14, 17, 1, 2, 4, 8, 31], [30, 1, 1, 14, 1, 1, 30]][floor];
  for (const [x, glyph] of [[-.041, digit], [.041, [31, 16, 16, 30, 16, 16, 16]]] as const) {
    glyph.forEach((bits, row) => {
      for (let col = 0; col < 5; col++) if (bits & (16 >> col))
        b(x + (col - 2) * .013, top + (3 - row) * .013, front + .021, .010, .010, .003, amber, light);
    });
  }
  // Sill sits on the twin's thin floor finish. No new geometry in the aisle.
  const sill = exterior ? .039 : .015;
  b(0, sill - .005, (front + offset) / 2, w + .016, .012, front - offset + .065, aluminium, steel);
  for (const s of [.015, .037]) b(0, sill + .002, offset + s, w, .003, .008, ink);
  const x = half + .306;
  b(x, 1.13, .011, .142, .362, .027, seal);
  b(x, 1.13, .027, .135, .351, .012, aluminium, steel);
  b(x, 1.13, .035, .102, .274, .006, ink);
  for (const y of [.976, 1.284]) pin(x, y, .034, .009, .003, grey);
  for (const dir of floor === 2 ? [-1, 1] : [floor === 1 ? 1 : -1]) {
    const y = 1.13 + (floor === 2 ? dir * .055 : 0);
    pin(x, y, .041, .073, .007, edge);
    pin(x, y, .046, .062, .004, 0xf5bc71, light);
    pin(x, y, .050, .053, .007, grey);
    for (const side of [-1, 1]) b(x + side * .007, y, .054, .021, .004, .002, edge, light, -dir * side * .75);
  }
  p.install(parent, '货梯厅门 ' + floor + 'F', cx, z);
}

// Transfer tables retain the 0.67 m roller crown from vlift.ts. The 600 ×
// 400 mm tote travels on the east inlet at 1F and the south outlets above.
function conveyor(parent: THREE.Object3D, x: number, z: number, height: number,
  inlet: boolean, topStop: boolean, depth = 1) {
  const p = new Parts(), b = p.block.bind(p), pin = p.pin.bind(p);
  const d = depth / 2, rear = -d + .11;
  for (const side of [-1, 1]) {
    const post = side * .55;
    b(post, height / 2, d + .004, .104, height, .024, 0x354650);
    b(post - side * .025, height / 2, d + .018, .011, height, .007, aluminium, steel);
    b(side * .425, height / 2, rear, .105, height, .091, grey, steel);
    b(side * .425, height / 2, rear + .06, .036, height, .03, aluminium, steel);
    b(side * .378, height / 2, rear + .044, .021, height, .023, 0xb64b37);
    for (let y = .24; y < height - .1; y += .52) {
      b(side * .431, y, rear + .006, .21, .064, .055, grey);
      pin(post + side * .015, y, d + .02, .022, .011, aluminium, steel, 'z', hex);
    }
    b(post, .069, d + .028, .107, .136, .041, grey, steel);
    b(post, 1.01, d + .025, .076, .259, .03, 0xd99d38);
    b(post, 1.01, d + .044, .049, .173, .014, seal);
    pin(post, 1.051, d + .052, .024, .006, 0x74ddb3, light);
  }
  for (const y of [1.72, height - .17]) {
    b(0, y, d - .046, 1.12, .091, .068, 0x46565e);
    b(0, y - .033, d - .009, 1.11, .009, .008, aluminium, steel);
  }
  if (topStop) {
    pin(0, height - .31, -.21, .056, .96, aluminium, steel, 'x');
    for (const s of [-1, 1]) pin(s * .402, height - .31, -.21, .244, .057, grey, steel, 'x');
    b(.11, height - .31, -.21, .201, .274, .262, 0x58666a);
    pin(-.132, height - .31, -.21, .215, .294, 0x315d73, paint, 'x');
    for (let i = 0; i < 9; i++) pin(-.04 - i * .024, height - .31, -.21, .234, .009, 0x39677d, paint, 'x');
  }
  p.install(parent, '垂直输送机 · 立柱与导轨', x, z);

  const table = new Parts(), rail = inlet ? d - .252 : .375;
  for (const s of [-1, 1]) {
    table.block(s * rail, .639, .35, .046, .094, .696, 0x52616a, steel);
    table.block(s * rail, .688, .35, .049, .012, .694, aluminium, steel);
    for (const t of [.095, .607]) table.block(s * rail, .663, t, .051, .064, .074, 0xdd9f30);
  }
  for (let i = 0; i < 11; i++) {
    const t = .035 + i * .063;
    table.pin(0, .648, t, .055, rail * 2 - .046, i % 2 ? 0xadb8be : 0xc6cbcd, steel, 'x');
  }
  table.block(0, .571, .705, rail * 2 + .05, .09, .018, 0x40515b);
  for (const s of [-1, 1]) table.pin(s * (rail - .04), .571, .719, .019, .012, edge, steel, 'z', hex);
  table.install(parent, inlet ? '入料辊道' : '出料辊道', x + (inlet ? .6 : 0), z + (inlet ? 0 : d), inlet ? axisZ : 0);
}

export function liftV6(root: THREE.Object3D, k: string) {
  const exterior = /^(s[123]|asis|eco)$/.test(k);
  if (!exterior && !/^(1F|2[68]-[23]F)$/.test(k)) return;
  // The campus shell filter hides the entire exterior bank in floor views.
  const name = exterior ? '标识_货梯V6' : '货梯与垂直输送机V6_' + k;
  if (root.children.some(c => c.name === name)) return;
  const bank = new THREE.Group();
  bank.name = name;
  if (exterior) {
    // 模型/build_campus.py uses separate, wider display doors in the shell.
    for (const [cx, z, levels] of [[10.72, -16.08, [0, 5.47, 9.75]], [10.65, -75.14, [0, 5.36, 9.465]]] as const) {
      levels.forEach((level, index) => {
        const floor = new THREE.Group();
        floor.position.y = level;
        landing(floor, index + 1, cx, z, 2.40, .054, .111, 2.60, true);
        bank.add(floor);
      });
    }
  } else if (k === '1F') {
    // PLANT26.frame (U0=45.9, V0=26.85) and wh28_unmanned.ts, world coordinates.
    landing(bank, 1, 11.07, -16, 1.60, .093, .147, 2.40);
    landing(bank, 1, 10.92, -75.14, 1.50, .093, .147, 2.40);
    conveyor(bank, 5.67, -15.41, 4.8, true, false, .98);
    conveyor(bank, 5.57, -74.54, 4.8, true, false);
  } else {
    // Upper GLB door and shaft bounds. 28-3F has a freight lift only.
    const floor = Number(k[3]);
    if (k.startsWith('26')) {
      landing(bank, floor, 11.02, -45.95, 1.60, -.083, .041, 2.40);
      conveyor(bank, 5.67, -45.52, 4.13, false, floor === 3);
    } else {
      landing(bank, floor, 10.92, -45.04, 1.50, -.083, .041, 2.40);
      if (floor === 2) conveyor(bank, 5.57, -44.54, 3.955, false, true);
    }
  }
  root.add(bank);
}
