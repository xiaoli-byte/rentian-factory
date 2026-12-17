import * as THREE from 'three';

// 实测窗洞和分格来自 GLB。型材截面与执手按同类推拉窗处理，参考坚美 100 系列
// https://jma-aluminium.com/pdf/e-catalogue_01.pdf#page=21 。内部观察窗保持固定式。
type V = THREE.Vector3;
type Section = { c: V, s: V, n: V };
type Kind = 'alloy' | 'seal' | 'pane';
// 层内平面坐标（y = -z），宽度、窗台、窗顶、向外单位法向。首层由外壳提供。
export const daylightV6: Record<string, number[][]> = {};
const unit = new THREE.BoxGeometry(1, 1, 1);
const glazing = new THREE.PlaneGeometry(1, 1);

// 现有玻璃继续使用 cinemaV2 的天空反射。视线掠过玻璃时降低透射，
// 室内近景保留环境高光。复用原片，避免双层透明面在转动时互相遮盖。
function glass(mat: THREE.MeshStandardMaterial, exterior: boolean) {
  if (mat.userData.windowV6) return;
  mat.userData.windowV6 = true;
  mat.transparent = true;
  mat.depthWrite = false;
  if (exterior) {
    mat.side = THREE.DoubleSide;
    mat.forceSinglePass = true;
    mat.opacity = .64;
  } else {
    mat.roughness = .15;
    mat.metalness = .09;
    mat.envMapIntensity = 1.15;
  }
  const prior = mat.onBeforeCompile, key = mat.customProgramCacheKey();
  mat.customProgramCacheKey = () => key + '/windowV6';
  mat.onBeforeCompile = function (shader, renderer) {
    prior.call(this, shader, renderer);
    shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', `
      {
        vec3 sight = normalize(vViewPosition);
        float edge = pow(1.0 - clamp(abs(dot(normal, sight)), 0.0, 1.0), 4.0);
        vec3 bounce = (vec4(reflect(-sight, normal), 0.0) * viewMatrix).xyz;
        float haze = exp(-abs(bounce.y - .07) * 8.0);
        outgoingLight += vec3(.075,.091,.098) * haze * (.31 + edge);
        diffuseColor.a = mix(diffuseColor.a, .89, edge);
      }
      #include <opaque_fragment>`);
  };
  mat.needsUpdate = true;
}

// 每个建筑节点下最多两组型材实例及一组补缺玻璃，坐标保留在该节点内。
// 这样外壳剖切和楼层展开都跟随原模型，无需额外的逐帧同步。
class Frames {
  parts: Record<Kind, { m: THREE.Matrix4, tint: number }[]> = { alloy: [], seal: [], pane: [] };
  add(type: Kind, tint: number, x: number, y: number, z: number, w: number, h: number, d: number) {
    const m = new THREE.Matrix4();
    if (type === 'pane') {
      if (w < d) m.makeRotationY(Math.PI / 2);
      m.scale(new THREE.Vector3(Math.max(w,d), h, 1));
    } else m.makeScale(w,h,d);
    this.parts[type].push({ m: m.setPosition(x,y,z), tint });
  }
  mount(parent: THREE.Object3D, exterior: boolean) {
    const group = new THREE.Group();
    group.name = '窗构件V6';
    for (const type of ['alloy','seal','pane'] as const) {
      const batch = this.parts[type];
      if (!batch.length) continue;
      const mat = new THREE.MeshStandardMaterial(type === 'alloy' ? { roughness: .31, metalness: .54 } :
        type === 'seal' ? { roughness: .77 } : { side: THREE.DoubleSide, opacity: .24 });
      mat.name = { alloy:'窗扇型材与五金', seal:'窗扇密封与槽口', pane:'车间透光窗' }[type];
      if (type === 'pane') { mat.forceSinglePass = true; glass(mat, false); }
      const mesh = new THREE.InstancedMesh(type === 'pane' ? glazing : unit, mat, batch.length);
      mesh.name = mat.name;
      const color = new THREE.Color();
      batch.forEach(({m, tint},i) => { mesh.setMatrixAt(i,m); mesh.setColorAt(i,color.setHex(tint)); });
      mesh.receiveShadow = type !== 'pane';
      group.add(mesh);
    }
    if (!group.children.length) return;
    if (!exterior) { parent.add(group); return; }
    // 外景原模型已含外框、窗台、主梃和玻璃，远景仅去掉毫米级节点。
    const lod = new THREE.LOD();
    lod.name = '窗近景V6';
    lod.position.copy(new THREE.Box3().setFromObject(group).getCenter(new THREE.Vector3()));
    group.position.copy(lod.position).negate();
    lod.addLevel(group, 0).addLevel(new THREE.Group(), 78, .12);
    parent.add(lod);
  }
}

// Blender 批量导出的六面体为 36 个索引，玻璃薄片为 6 个。取真实坐标，
// 不依赖顶点顺序或材质编号。首层 buildStatic 的 mergeGeometries 也保留该结构。
function sections(mesh: THREE.Mesh, parent: THREE.Object3D, count: 6|36): Section[] {
  const g = mesh.geometry, p = g.attributes.position, n = g.attributes.normal;
  const ix = g.index, total = ix ? ix.count : p.count;
  if (total % count || !n) return [];
  const local = new THREE.Matrix4().copy(parent.matrixWorld).invert().multiply(mesh.matrixWorld);
  const out: Section[] = [], pt = new THREE.Vector3(), box = new THREE.Box3();
  const at = (i:number) => ix ? ix.getX(i) : i;
  for (let i = 0; i < total; i += count) {
    box.makeEmpty();
    for (let j = 0; j < count; j++) box.expandByPoint(pt.fromBufferAttribute(p,at(i+j)).applyMatrix4(local));
    out.push({ c:box.getCenter(new THREE.Vector3()), s:box.getSize(new THREE.Vector3()),
      n:new THREE.Vector3().fromBufferAttribute(n,at(i)).transformDirection(local) });
  }
  return out;
}

const gasket = 0x283238;
function strip(batch: Frames, c: V, alongX: boolean, sign: number) {
  return (type: Kind, tint: number, u: number, y: number, f: number, w: number, h: number, d: number) =>
    batch.add(type, tint, c.x + (alongX ? u : sign*f), c.y+y, c.z + (alongX ? sign*f : u),
      alongX ? w : d, h, alongX ? d : w);
}

function windowUnit(batch: Frames, opening: Section, frames: Section[], exterior: boolean, pale: boolean, fill: boolean) {
  const { c,s,n } = opening;
  const alongX = s.x > s.z, axis = alongX ? 'x' : 'z', depth = alongX ? 'z' : 'x';
  const w = s[axis], h = s.y;
  if (w < .55 || h < .6 || c.y - h/2 < .3 || s[depth] > .035) return;
  const normal = exterior ? n[depth] : c.x < 1 ? -1 : 1;
  if (Math.abs(normal) < .99) return;
  const put = strip(batch,c,alongX,Math.sign(normal));
  const alloy = pale ? 0xc5c9c6 : 0x727e85, cap = pale ? 0xe0e1dc : 0x929ea5;
  const half = exterior ? .035 : frames[0].s.x/2;
  const jamb = exterior ? .06 : .048, clear = w - 2*jamb;
  const divisions: number[] = [];
  let transom = h/2;
  for (const bar of frames) {
    const u = bar.c[axis] - c[axis], y = bar.c.y - c.y;
    if (Math.abs(bar.c[depth]-c[depth]) > .006 || Math.abs(u) > clear/2 || Math.abs(y) > h/2-.06) continue;
    if (bar.s[axis] > .03 && bar.s[axis] < .075 && Math.abs(bar.s.y-h) < .015) divisions.push(u);
    if (Math.abs(bar.s[axis] - w) < .012 && bar.s.y < .06) transom = y;
  }
  if (fill) put('pane',0xabcad2,0,0,0,w,h,.001);
  if (!exterior) {
    // 楼层简模只有下轨和竖梃。补边框、上亮窗、内窗板和收边。
    for (const a of [-1,1]) put('alloy',alloy,a*(w-jamb)/2,0,0,jamb,h,2*half);
    put('alloy',alloy,0,(h-jamb)/2,0,clear,jamb,2*half);
    transom = h*.19;
    put('alloy',alloy,0,transom,0,clear,.046,2*half+.004);
  }
  // 外景已有 exteriorDetails 的外侧压条及窗台滴水边。此处只做室内反口。
  const base = -h/2, lift = exterior ? .06 : 0;
  put('alloy',alloy,0,base-.021,-.089,w+.042,.042,.108);
  put('seal',0x555d60,0,base-.043,-.137,w+.04,.009,.013);
  put('alloy',cap,0,base+lift-.008,-half-.009,clear,.018,.02);
  put('seal',gasket,0,base+lift+.005,-.012,clear,.011,.02);
  for (const a of [-1,1]) {
    put('seal',gasket,a*(clear/2-.005),0,-.012,.011,h-.115,.02);
    put('alloy',cap,a*(w/2-.016),0,-half-.004,.016,h-.008,.012);
    if (transom < h/2) put('seal',gasket,0,transom+a*.027,0,clear,.009,.032);
  }
  put('seal',gasket,0,h/2-jamb-.005,-.012,clear,.01,.02);
  if (transom < h/2) put('alloy',cap,0,transom,-half-.005,clear,.017,.012);
  divisions.sort((a,b)=>a-b);
  for (let i=0; i<divisions.length; i++) {
    const u = divisions[i], radius = exterior ? .0225 : .03;
    for (const a of [-1,1]) {
      put('seal',gasket,u+a*(radius+.005),0,0,.011,h-.122,.035);
      put('alloy',a>0 ? alloy : cap,u,0,a*(half+.004),radius*1.25,h-.127,.011);
    }
    if (i%2) continue;
    // 扇梃内侧锁座、短柄和指槽。手柄位于下扇，避开上部固定玻璃。
    const y = base + Math.min(.63,(transom-base)*.52);
    put('seal',0x363f43,u,y,-half-.014,.032,.129,.017);
    put('alloy',0xbec3c5,u,y+.026,-half-.033,.023,.029,.031);
    put('alloy',cap,u,y-.017,-half-.049,.019,.106,.015);
  }
}

function observation(batch: Frames, pane: Section) {
  const { c,s } = pane, alongX = s.x > s.z, w = Math.max(s.x,s.z), t = Math.min(s.x,s.z);
  const bottom = c.y-s.y/2, top = c.y+s.y/2;
  // 仅取固定观察窗及整段玻璃隔断，排除设备护罩、人员门和镜面。
  // 12-17 26栋1F 注塑车间的观察窗（洁净隔墙、供料间 / 原材料仓西墙）窗台 0.8、窗顶 2.6（「从离地800mm开始」「1.8m的竖向高度」），按这个尺寸单独放行，别的仍要底 ≥ 0.84、顶 ≤ 2.5
  const fixed = t >= .05 && ((bottom >= .84 && top <= 2.5) || (Math.abs(bottom-.8)<.005 && Math.abs(top-2.6)<.005));
  const partition = Math.abs(t-.02)<.002 && (Math.abs(bottom-1.25)<.005 || Math.abs(bottom-.17)<.005);
  const inset = t < .018 && Math.abs(bottom-.95)<.005 && Math.abs(top-2.35)<.005;
  if (!(fixed || partition || inset) || s.y < .85 || w < .55) return;
  const put = strip(batch,c,alongX,1);
  for (const a of [-1,1]) {
    if (fixed) put('alloy',0xa5afb3,0,a*(s.y/2-.022),0,w,.044,t+.014);
    put('seal',gasket,0,a*(s.y/2-(fixed?.049:.006)),0,w,.012,t+.007);
    put('seal',gasket,a*(w/2-(inset?.005:.036)),0,0,.011,s.y-(fixed?.09:.024),t+.006);
  }
  if (!partition) put('alloy',0xc0c6c6,0,-s.y/2-.012,0,w+.068,.024,Math.max(t+.044,.146));
}

export function windowsV6(root: THREE.Object3D, k: string) {
  if (root.userData.windowsV6) return;
  const ext = /^(s[123]|asis|eco)$/.test(k);
  if (!ext && k !== '1F' && !/^(26|28)-[23]F$/.test(k)) return;
  root.updateWorldMatrix(true,true);
  const holders = k === '1F' ? [root] : root.children.filter(o => (ext ? /_主体/ : /_结构/).test(o.name));
  for (const holder of holders) {
    const batch = new Frames(), frames: Section[] = [], panes: Section[] = [];
    holder.traverse(o => {
      const mesh = o as THREE.Mesh<THREE.BufferGeometry,THREE.MeshStandardMaterial>;
      if (!mesh.isMesh || !mesh.material.isMeshStandardMaterial) return;
      const mat = mesh.material;
      if (k === '1F') {
        if (!mesh.userData.static || !mat.transparent || Math.abs(mat.opacity-.2) > .001) return;
        const count = batch.parts.alloy.length;
        for (const p of sections(mesh,holder,36)) observation(batch,p);
        if (batch.parts.alloy.length > count) { glass(mat,false); mesh.castShadow = false; }
      } else if ((ext ? /LowE玻璃|绿玻璃/ : /^玻璃$/).test(mat.name)) {
        panes.push(...sections(mesh,holder,ext ? 6 : 36));
        glass(mat,ext);
        mesh.castShadow = false;
      } else if ((ext ? /深灰铝型材|白色铝窗框/ : /^窗框$/).test(mat.name)) {
        frames.push(...sections(mesh,holder,36).filter(({s})=>Math.min(s.x,s.z)<.091));
      }
    });
    const openings: number[][] = [];
    if (ext) {
      for (const p of panes) {
        windowUnit(batch,p,frames,true,k==='asis'||k==='eco',false);
        const {c,s,n} = p, bottom = c.y - s.y/2, top = c.y + s.y/2;
        if (bottom > .3 && top < 4.5 && Math.abs(n.y)<.01)
          openings.push([c.x,-c.z,Math.max(s.x,s.z),bottom,top,n.x,-n.z]);
      }
      const id = /^1栋_/.test(holder.name) ? '26-1F' : /^2栋_/.test(holder.name) ? '28-1F' : '';
      if (id && openings.length) daylightV6[id] ??= openings;
    } else if (k !== '1F') {
      for (const f of frames) {
        if (Math.abs(f.c.y-.88)>.002 || f.s.z<.6 || f.s.x>.09) continue;
        const pane = panes.find(p=>Math.abs(p.c.x-f.c.x)<.005 && Math.abs(p.c.z-f.c.z)<.005);
        const opening = pane ?? { c:new THREE.Vector3(f.c.x,1.8,f.c.z), s:new THREE.Vector3(0,1.8,f.s.z), n:f.n };
        const {c,s} = opening;
        openings.push([c.x,-c.z,s.z,c.y-s.y/2,c.y+s.y/2,c.x < 1 ? -1 : 1,0]);
        windowUnit(batch,opening,frames,false,true,!pane);
      }
      if (openings.length) daylightV6[k] ??= openings;
    }
    batch.mount(holder,ext);
  }
  root.userData.windowsV6 = true;
}
