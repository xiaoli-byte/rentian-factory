// 12-02 26栋1F 百万级无尘车间的洁净吊顶（示意，数据在仓储系统 layout.ts 的 CEIL26）：
// 半透明吊顶板（底面 h）、高效送风口（白色风口面板 + 上面的 HEPA 箱）、低位回风口（深灰格栅，离地 0.1–0.6 m）、回风柱（中间两列柱子包一圈）。
// 顶栏「洁净吊顶」开关；名字带「装修」，漫游碰撞不算（同 fitout.ts，campus.ts buildCollide 按名字跳过）。
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

type Ceil = { none?: boolean; h: number | null; low?: number; rects: number[][]; hepa: number[][]; grilles: number[][]; colWraps: number[][] };

export function createCleanCeiling(C: Ceil | null | undefined) {
  const g = new THREE.Group(); g.name = '装修·洁净吊顶';
  if (!C) return g;
  const parts = new Map<THREE.Material, THREE.BufferGeometry[]>();
  const box = (m: THREE.Material, x0: number, y0: number, z0: number, x1: number, y1: number, z1: number) => {
    const geo = new THREE.BoxGeometry(Math.abs(x1 - x0), Math.abs(z1 - z0), Math.abs(y1 - y0));
    geo.translate((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2);
    if (!parts.has(m)) parts.set(m, []); parts.get(m)!.push(geo);
  };
  const mPanel = new THREE.MeshStandardMaterial({ color: 0xeef3f6, transparent: true, opacity: 0.16, roughness: 0.6, depthWrite: false, side: THREE.DoubleSide });
  const mEdge = new THREE.MeshStandardMaterial({ color: 0x8fa3b0, roughness: 0.6 });
  const mFace = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xdfeefa, emissiveIntensity: 0.35, roughness: 0.5 });
  const mHepa = new THREE.MeshStandardMaterial({ color: 0x9fb4c2, roughness: 0.5, metalness: 0.2 });
  const mGrille = new THREE.MeshStandardMaterial({ color: 0x4a555c, roughness: 0.7 });
  const mWrap = new THREE.MeshStandardMaterial({ color: 0xf2f4f3, roughness: 0.7 });
  // 12-16 用户「注塑车间不做吊顶了」（CEIL26.none）：不画吊顶板和收边；高效送风口明装在梁窝里，出风面在 low（4.35 m，行车主梁顶以上）
  const H = C.none ? (C.low ?? 4.35) : (C.h ?? 4.25);
  if (!C.none) for (const [x0, y0, x1, y1] of C.rects) {
    box(mPanel, x0, y0, H, x1, y1, H + 0.05);                                    // 吊顶板（彩钢板，半透明画，看得见下面）
    for (const [a0, b0, a1, b1] of [[x0, y0, x1, y0 + 0.05], [x0, y1 - 0.05, x1, y1], [x0, y0, x0 + 0.05, y1], [x1 - 0.05, y0, x1, y1]]) box(mEdge, a0, b0, H - 0.04, a1, b1, H);   // 收边
  }
  for (const [x, y] of C.hepa) {                                                // 高效送风口 0.6 方 + HEPA 箱
    box(mFace, x - 0.31, y - 0.31, H - 0.03, x + 0.31, y + 0.31, H);
    box(mHepa, x - 0.3, y - 0.3, H + 0.05, x + 0.3, y + 0.3, H + 0.35);
  }
  for (const [x0, y0, x1, y1] of C.grilles) box(mGrille, x0 - 0.01, y0, 0.1, x1 + 0.01, y1, 0.6);   // 低位回风口
  for (const [x0, y0, x1, y1] of C.colWraps) {                                   // 回风柱：柱子包一圈（只包到行车牛腿下面 3.1 m，上面怎么接回风夹道待暖通），四面下部回风口
    box(mWrap, x0, y0, 0, x1, y1, Math.min(H, 3.1));
    box(mGrille, x0 - 0.01, y0 + 0.1, 0.1, x1 + 0.01, y1 - 0.1, 0.6);
    box(mGrille, x0 + 0.1, y0 - 0.01, 0.1, x1 - 0.1, y1 + 0.01, 0.6);
  }
  for (const [m, arr] of parts) {
    const mesh = new THREE.Mesh(mergeGeometries(arr), m); mesh.name = '装修·洁净吊顶';
    mesh.castShadow = false; mesh.receiveShadow = !m.transparent; if (m.transparent) mesh.renderOrder = 4;
    g.add(mesh); arr.forEach((q) => q.dispose());
  }
  return g;
}
