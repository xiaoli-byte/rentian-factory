/** 装修模型以构件为单位控制。GLTFLoader 对多材质节点创建 Group，属性保存在父节点。 */
import * as THREE from 'three';

export interface BorrowedWindow {
  ref: string;
  seg: number[];
  depth: number;
  sill: number;
  top: number;
  external: number[];
}
export interface FitoutFloor {
  proposal?: BorrowedWindow[];
  scheduled?: boolean;
  exposed?: boolean;
  width: number;
  depth: number;
  origin: number[];
  level: number;
  slab: number;
  floor: string;
  details: Record<string, number[]>;
  lamps: number[][];
  ac: number[][];
  daylight: number[][];
  audit: { schedule: Record<string, number>; returns: number; leaves: number; ports: string[] };
}
export type Release = { floors: Record<string, FitoutFloor>; layout: Record<string, unknown> };
export type Layers = {
  top: boolean;
  ceiling: boolean;
  fixtures: boolean;
  mep: boolean;
  equipment: boolean;
  angle: number;
  returnsOnly?: boolean;
};
export function component(object: THREE.Object3D | null): THREE.Object3D | null {
  for (let n = object; n; n = n.parent) if (n.userData.layer) return n;
  return null;
}

export function fitoutParts(root: THREE.Object3D, live = false) {
  const groups = new Map<string, THREE.Object3D[]>();
  const put = (key: string, o: THREE.Object3D) => {
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(o);
  };
  const remove: THREE.Object3D[] = [];
  root.traverse((o) => {
    const layer = o.userData.layer;
    if (layer === 'equipment' && live) remove.push(o);
    else if (layer) put(layer, o);
    else if (/_(产线设备|家具|围网)$/.test(o.name)) put('equipment', o);
    if (!live && /^字_|_设备占位/.test(o.name)) o.visible = false;
    if (!(o instanceof THREE.Mesh)) return;
    const mat = o.material as THREE.MeshStandardMaterial;
    if (mat.transparent) {
      mat.depthWrite = false;
      o.castShadow = false;
      if (['pane', 'glass', 'clear', 'fireA', 'fireB', 'tempered', 'screen'].includes(mat.userData.finish)) {
        // 两面齐平采用两片独立玻璃，每片只计算正面，避免四次混合过暗。
        mat.side = THREE.FrontSide;
        o.renderOrder = 2;
      }
    }
  });
  for (const obj of remove) obj.removeFromParent();
  function set(options: Layers) {
    const { top, ceiling, fixtures, mep, equipment, angle, returnsOnly } = options;
    const toggle = (key: string, visible: boolean) => {
      for (const ob of groups.get(key) ?? []) ob.visible = visible;
    };
    toggle('top', top);
    toggle('ceiling', ceiling);
    toggle('beams', top || fixtures);
    toggle('plenum', ceiling || mep);
    toggle('lights', fixtures);
    toggle('terminal', fixtures);
    toggle('duct', mep);
    toggle('supply', mep && !returnsOnly);
    toggle('tray', mep && !returnsOnly);
    toggle('equipment', equipment);
    for (const ob of groups.get('leaf') ?? [])
      ob.rotation.y = THREE.MathUtils.degToRad(angle) * ob.userData.swing;
    // 卷帘进入上方卷箱后隐藏帘片，保持每片的厚度和截面。
    for (const strip of groups.get('curtain') ?? []) {
      const { row, rows, head } = strip.userData;
      strip.position.y = (head * angle) / 90;
      strip.visible = row / rows + angle / 90 < 1;
    }
  }
  return { set, groups };
}
