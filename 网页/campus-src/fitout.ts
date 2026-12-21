// 装修公司的灯、空调（11-30）：楼上各层按匠芯 11-28 天花布置图、11-24 空调布置图读出来的灯位、空调天花机、冷媒管
// （模型/天车装修调整/export_ceiling_items.py → ceiling_items.json → make_campus_data.py → campus_data.json 的 fitout）。
// 楼内局部坐标，挂在楼上各层模型的组里（同 overhead.ts）。高度是示意：灯板、天花机面板都画在 3.0 m（28栋2F 图上 CH 3000，其他层图上没标），
// 冷媒管画在 3.1 m。只显示，不参与漫游碰撞（名字带「装修」，见 campus.ts buildCollide）。
import * as THREE from 'three';
import DATA from './campus_data.json';
import type {Release} from './fitoutModel';

export const fitoutRelease=(DATA as unknown as {fitoutRelease?: Release}).fitoutRelease;

type FitFloor = { ceiling: boolean; h: number; lamps: number[][]; ac: number[][]; pipes: number[][][] };
export const FIT = ((DATA as unknown as { fitout?: Record<string, FitFloor> }).fitout ?? {}) as Record<string, FitFloor>;
export const FIT_COLOR = { lamp: '#ffe58a', ac: '#8fc3ee', pipe: '#3d8fe0' };

/** adjust(k, x, y)：这盏灯改到哪、装多高 [x, y, 灯面高]（楼内局部坐标），null 照原图——12-02 26栋1F 洁净吊顶：灯全部改吸顶洁净灯、
 *  个别避开送风口挪位（行车调整清单，模型/行车装修调整/crane_fitout.py 写的 fit_adjust.json，campus.ts 给）；改过的灯吸顶，不画吊链 */
export function createFitout(adjust?: (k: string, x: number, y: number) => number[] | null) {
  const mLamp = new THREE.MeshStandardMaterial({ color: 0xfffbe8, emissive: 0xfff2b0, emissiveIntensity: 0.9, roughness: 0.4 });
  const mFrame = new THREE.MeshStandardMaterial({ color: 0xffe58a, emissive: 0xffd34d, emissiveIntensity: 0.45, roughness: 0.5 });   // 灯框也带点亮黄：鸟瞰从上面看得出灯
  const mChain = new THREE.MeshStandardMaterial({ color: 0x8a9198, roughness: 0.6 });
  const mAcPanel = new THREE.MeshStandardMaterial({ color: 0xf4f6f8, roughness: 0.5 });
  const mAcBody = new THREE.MeshStandardMaterial({ color: 0x8fc3ee, roughness: 0.5, metalness: 0.1 });   // 机身浅蓝：鸟瞰从上面看得出天花机
  const mVent = new THREE.MeshStandardMaterial({ color: 0x5b6670, roughness: 0.7 });
  const mPipe = new THREE.MeshStandardMaterial({ color: 0x3d8fe0, roughness: 0.5 });
  const groups: THREE.Group[] = [];
  let on = true;

  function attach(k: string, g: THREE.Object3D) {
    if(fitoutRelease)return; // 新 GLB 内已按房间裁切吊顶，包含设备与灯具。
    const f = FIT[k];
    if (!f) return;
    const grp = new THREE.Group(); grp.name = '装修'; grp.visible = on;
    const H = f.h;
    const add = (geo: THREE.BufferGeometry, mat: THREE.Material, x: number, y: number, z: number, rotY = 0) => {
      const m = new THREE.Mesh(geo, mat); m.name = '装修'; m.position.set(x, y, z); m.rotation.y = rotY; m.castShadow = false; m.receiveShadow = false;
      grp.add(m); return m;
    };
    for (const [x0, y0, w, d, panel] of f.lamps) {         // 灯：方板灯 0.6 × 0.6、条形灯约 1.2 长；灯面朝下发光，灯框一圈灰
      const a = adjust?.(k, x0, y0) ?? null, x = a ? a[0] : x0, y = a ? a[1] : y0;
      const t = panel ? 0.04 : 0.06, H = a ? a[2] : f.h;
      add(new THREE.BoxGeometry(w + 0.03, t, d + 0.03), mFrame, x, H + t / 2 + 0.005, -y);
      add(new THREE.BoxGeometry(w, 0.012, d), mLamp, x, H + 0.004, -y);
      if (!f.ceiling && !a) {                                // 不做吊顶的层：灯是吊装的，画两根吊链到 0.3 m 上方（改成吸顶的不画）
        for (const s of [-1, 1]) {
          const along = w >= d, dx = along ? s * w * 0.35 : 0, dz = along ? 0 : s * d * 0.35;
          add(new THREE.BoxGeometry(0.01, 0.3, 0.01), mChain, x + dx, H + t + 0.15, -y + dz);
        }
      }
    }
    for (const [x, y] of f.ac) {                            // 空调天花机（5 匹四面出风）：面板 0.95 方，机身 0.84 方 × 0.25 高
      add(new THREE.BoxGeometry(0.95, 0.04, 0.95), mAcPanel, x, H + 0.02, -y);
      add(new THREE.BoxGeometry(0.84, 0.25, 0.84), mAcBody, x, H + 0.04 + 0.125, -y);
      add(new THREE.BoxGeometry(0.42, 0.012, 0.42), mVent, x, H - 0.001, -y);                   // 中间回风口
      for (const [dx, dz, w, d] of [[0, 0.36, 0.6, 0.07], [0, -0.36, 0.6, 0.07], [0.36, 0, 0.07, 0.6], [-0.36, 0, 0.07, 0.6]]) {
        add(new THREE.BoxGeometry(w, 0.012, d), mVent, x + dx, H - 0.001, -y + dz);           // 四边出风口
      }
    }
    for (const [a, b] of f.pipes) {                         // 冷媒管 / 冷凝水管：示意，画在吊顶上方 0.1 m
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (len < 0.05) continue;
      add(new THREE.BoxGeometry(len, 0.035, 0.035), mPipe, (a[0] + b[0]) / 2, H + 0.1, -(a[1] + b[1]) / 2, Math.atan2(b[1] - a[1], b[0] - a[0]));
    }
    g.add(grp); groups.push(grp);
  }
  function setVisible(v: boolean) { on = v; for (const g of groups) g.visible = v; }
  const count = Object.fromEntries(Object.entries(FIT).map(([k, f]) => [k, { lamps: f.lamps.length, ac: f.ac.length }]));
  return { attach, setVisible, count };
}
