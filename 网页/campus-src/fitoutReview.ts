/** 施工会审专用的离线模型查看器，楼层按需解压。 */
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { component, fitoutParts, type FitoutFloor } from './fitoutModel';
import { grain, studio } from './fitoutRender';

const $ = <T extends HTMLElement = HTMLElement>(sel: string) => document.querySelector<T>(sel)!;
const all = (sel: string) => Array.from(document.querySelectorAll<HTMLButtonElement>(sel));
const press = (el: HTMLElement, on: boolean) => el.setAttribute('aria-pressed', String(on));
const manifest: Record<string, FitoutFloor> = JSON.parse($('#floors').textContent!);
const scheduled = !!manifest['26-2F']?.scheduled;
if (scheduled) {
  $('#date').innerHTML = '<b>2026.12.21</b><br />变更 05 会审';
  $('#proposed').textContent = '12.21 观察窗 × 3';
}
const stage = $('main');
const { scene, renderer, camera, resize, draw, setup } = studio(stage);
const controls = new OrbitControls(camera, renderer.domElement);
controls.minDistance = 0.24;
controls.maxDistance = 130;
controls.maxPolarAngle = Math.PI * 0.87;
controls.zoomToCursor = true;
controls.rotateSpeed = 0.52;
controls.panSpeed = 0.87;
const loader = new GLTFLoader();
const v = (x: number, y: number, h: number) => new THREE.Vector3(x, h, -y);
const home = new THREE.Vector3(),
  aim = new THREE.Vector3();
const range = $<HTMLInputElement>('#door');
const input = $<HTMLInputElement>('#search');
const label = (s: string) =>
  s
    .replace(/\.\d{3}$/, '')
    .replaceAll('_', ' ')
    .replace(/([·])/g, ' $1 ')
    .replace(/\s+/g, ' ')
    .trim();
const keyName = (k: string) => k.replace('-', ' 栋  ');
const params = new URLSearchParams(location.search);
const requested = params.get('floor') || '';
let key = Object.hasOwn(manifest, requested) ? requested : manifest['26-2F']?.proposal?.length?'26-2F':'28-2F',
  data = manifest[key];
let model: THREE.Group,
  parts: ReturnType<typeof fitoutParts>,
  loading = 0;
let state = { equipment: false, ceiling: true, mep: false, returnsOnly: false };
let named: THREE.Object3D[] = [];
let active = 0;
let pending = false;
// 原模型留在原位。单看时只复制所选节点的层级，网格和材质与原对象共用。
const soloButton = $<HTMLButtonElement>('#solo');
let selected: THREE.Object3D | undefined;
let isolated:
  | {
      group: THREE.Group;
      parts: ReturnType<typeof fitoutParts>;
      eye: THREE.Vector3;
      target: THREE.Vector3;
      fov: number;
    }
  | undefined;
function setSoloIcon() {
  soloButton.innerText = isolated ? '返回\n楼层' : '单看\n构件';
  press(soloButton, !!isolated);
  soloButton.setAttribute('aria-label', isolated ? '返回楼层' : '单看构件');
}
function restore() {
  if (!isolated) return;
  const { group, eye, target, fov } = isolated;
  isolated = undefined;
  group.removeFromParent();
  model.visible = true;
  camera.fov = fov;
  camera.updateProjectionMatrix();
  camera.position.copy(eye);
  controls.target.copy(target);
  controls.update();
  setSoloIcon();
  sync();
}
function members(obj: THREE.Object3D) {
  const id = obj.userData.assembly;
  return id ? named.filter((o) => o.userData.assembly === id) : [obj];
}
soloButton.onclick = () => {
  if (isolated) {
    restore();
    return;
  }
  if (!selected) return;
  const group = new THREE.Group();
  for (const obj of members(selected)) {
    const copy = obj.clone();
    copy.visible = true;
    group.add(copy);
  }
  scene.add(group);
  model.visible = false;
  isolated = {
    group,
    parts: fitoutParts(group),
    eye: camera.position.clone(),
    target: controls.target.clone(),
    fov: camera.fov,
  };
  setSoloIcon();
  sync();
  const box = new THREE.Box3();
  group.traverseVisible((obj) => {
    if (obj instanceof THREE.Mesh) box.expandByObject(obj);
  });
  const size = box.getSize(new THREE.Vector3()),
    center = box.getCenter(new THREE.Vector3());
  let dir = new THREE.Vector3(0.48, 0.24, 1);
  if (size.z > size.x) dir.set(1, 0.26, 0.46);
  if (selected.userData.layer === 'riser') dir.set(selected.userData.face === '西' ? -1 : 1, 0.17, 0.58);
  else if (selected.userData.layer.startsWith('shower')) dir.set(0.57, 0.25, -1);
  else if (size.y < 0.5) dir.set(0.15, 1, 0.34);
  else if (dir.dot(camera.position.clone().sub(center)) < 0) dir.set(-dir.x, dir.y, -dir.z);
  const extent = Math.max(size.x, size.y, size.z);
  const distance = Math.max(1, extent * 1.94, (Math.max(size.x, size.z) * 1.42) / camera.aspect);
  camera.fov = 47;
  camera.updateProjectionMatrix();
  camera.position.copy(center).addScaledVector(dir.normalize(), distance);
  controls.target.copy(center);
  controls.update();
  render();
};

function render() {
  if (pending) return;
  pending = true;
  requestAnimationFrame(() => {
    pending = false;
    draw(!!isolated);
  });
}
controls.addEventListener('change', () => {
  if (parts) for (const obj of groups('top')) obj.visible = state.ceiling && camera.position.y < data.slab;
  render();
});
window.addEventListener('resize', () => {
  resize();
  render();
});
function sync() {
  if (!parts) return;
  const angle = Number(range.value);
  parts.set({
    ...state,
    angle,
    fixtures: state.ceiling || (state.mep && !state.returnsOnly),
    top: state.ceiling && camera.position.y < data.slab,
  });
  isolated?.parts.set({ angle, ceiling: true, top: true, fixtures: true, mep: true, equipment: true });
  $('output').textContent = angle + '°';
  for (const el of all('.switches button')) press(el, state[el.id as keyof typeof state]);
  model.updateMatrixWorld(true);
  render();
}
const groups = (key: string) => parts.groups.get(key) ?? [];
function bounds(o: THREE.Object3D) {
  const b = new THREE.Box3().setFromObject(o);
  return {
    x: (b.min.x + b.max.x) / 2,
    y: -(b.min.z + b.max.z) / 2,
    h: (b.max.y + b.min.y) / 2,
    w: b.max.x - b.min.x,
    d: b.max.z - b.min.z,
    z: b.max.y - b.min.y,
  };
}
const title = (o: THREE.Object3D) => o.userData.displayName || label(o.name);
function identify(o: THREE.Object3D, material?: THREE.MeshStandardMaterial) {
  const p = o.userData;
  if (!isolated) selected = o;
  let sample = material;
  if (!sample && p.layer === 'portal') {
    const piece = members(o).find((m) => ['leaf', 'curtain'].includes(m.userData.layer));
    piece?.traverse((c) => {
      if (
        c instanceof THREE.Mesh &&
        ['door', 'glass', 'doorA', 'doorB', 'slat', 'roller'].includes(c.material.userData.finish)
      )
        sample = c.material;
    });
  }
  if (!sample)
    o.traverse((c) => {
      if (!(c instanceof THREE.Mesh)) return;
      const m = c.material as THREE.MeshStandardMaterial;
      if (
        !sample ||
        [
          'jq',
          'modular',
          'glass',
          'clear',
          'pane',
          'screen',
          'tempered',
          'fireA',
          'fireB',
          'return',
          'doorA',
          'doorB',
          'masonry',
          'steel',
          'sealed',
          p.finish,
        ].includes(m.userData.finish)
      )
        sample = m;
    });
  const message =
    p.info ||
    (p.layer === 'floor'
      ? '图纸地面分区 · 投影约 ' + p.area + ' ㎡'
      : p.layer === 'panel'
        ? p.wall === '原墙洁净覆板'
          ? '保留原墙，洁净侧覆板'
          : p.wall + ' · 墙厚 ' + p.thickness + ' mm · 岩棉芯'
        : p.layer === 'riser'
          ? p.face + '向百叶'
          : p.layer === 'equipment'
            ? '沿用设备布置 · 外形及颜色示意'
            : p.member
              ? '注塑区外侧砌块墙 · 钢筋混凝土构件'
              : '点击其他构件可查看材质及编号');
  const source = p.source ? ' · ' + p.source + (p.checkSwing ? ' · 开向请消防设计复核' : '') : '';
  showInfo(
    title(o),
    message +
      (p.face ? ' · 朝' + p.face + '，前留 600 mm' : '') +
      (p.fire && !message.includes(p.fire) ? ' · ' + (p.fire==='待核'?'防火等级待核':p.fire) : '') +
      source,
    sample?.name ? label(sample.name) : data.floor,
    sample?.color?.getStyle() || '#c6d0cd',
    p.scheduleNote,
  );
  if(p.review)$('#notes').textContent+=' · '+p.review;
  soloButton.hidden = !isolated && !p.layer;
}
function showInfo(name: string, info: string, material: string, color: string, spec?: string) {
  soloButton.hidden = !isolated;
  const details = $<HTMLDetailsElement>('#spec');
  details.open = false;
  details.hidden = !spec;
  $('#spec p').textContent = spec || '';
  $('#tag').textContent =
    keyName(key) +
    '　/　' +
    (data.audit.returns
      ? '十万级组装车间及配套'
      : key === '26-1F'
        ? '注塑及供料区'
        : key === '28-1F'
          ? '仓储及检验区'
          : key === '26-2F'
            ? '生产车间'
            : '办公及实验区');
  $('h1').textContent = name;
  $('#notes').textContent = info;
  $('#finish span').textContent = material;
  $('#swatch').style.backgroundColor = color;
}

type XYH = [number, number, number];
type View = {
  name: string;
  eye: XYH;
  target: XYH;
  title: string;
  note: string;
  surface: string;
  color: string;
  mep?: boolean;
  noTop?: boolean;
  gear?: boolean;
  returnsOnly?: boolean;
  fov?: number;
};
let views: View[] = [];
function at(layer: string, term: string) {
  const obj = groups(layer).find(
    (o) => o.userData.ref === term || o.userData.code === term || title(o).includes(term),
  );
  if (!obj) throw Error('缺少视角锚点 ' + layer + ' ' + term);
  return bounds(obj);
}
// 与原图对比时补回同厚度、同饰面的墙体，不移相机、设备和光源。
let proposed=params.get('scheme')!=='issued';
const hasOption=()=>!!data.proposal?.length;
function addOriginalWalls(){
  if(!data.proposal?.length)return;
  let plaster:THREE.Material|undefined;
  model.traverse(obj=>{
    if(obj instanceof THREE.Mesh&&obj.material.userData.finish==='block')plaster=obj.material;
  });
  if(!plaster)throw Error('缺少原墙材质');
  for(const q of data.proposal){
    const [x,a,,b]=q.seg;
    const filler=new THREE.Mesh(new THREE.BoxGeometry(q.depth,q.top-q.sill,b-a),plaster);
    filler.name='车缝与裁切隔墙 · 原墙';
    filler.userData={layer:'issued',info:'12.20 发图 · 原墙未开观察窗'};
    filler.position.set(x,(q.top+q.sill)/2,-(a+b)/2);
    model.add(filler);
  }
}
function countLabel() {
  const original=data.scheduled&&!proposed;
  const count=Object.values(data.audit.schedule).reduce((a, b) => a + b, 0) - (original ? 3 : 0);
  return count + ' 处' + (original?'（12.20 原墙）':data.scheduled?'（含 3 樘借光窗）':hasOption()?'　另拟增 3 樘':'');
}
function totals(){
  $('#total').textContent = keyName(key) + '　门窗及洞口 ' + countLabel() +
    (data.audit.returns ? '　回风柱 ' + data.audit.returns + ' 根' : '');
}
function optionInfo(){
  if(proposed)showInfo(data.scheduled?'车缝区借光 · 变更 05 会审':'车缝区借光 · 拟增 3 樘观察窗',
    (data.scheduled?'GC-01 至 GC-03 已列入建施-03。':'')+
    '每樘 3,600 × 1,600 mm，窗台 900 mm，窗顶 2,500 mm。开洞及防火要求待设计复核。',
    '固定透明玻璃　/　铝合金三分格（拟选）','#b6d8da');
  else showInfo('12.20 原图 · 车缝与裁切隔墙',
    '原墙三跨未开窗，南端通行洞口保留。切换到开窗方案可在同一视角比较。','原隔墙　/　厚 100 mm','#e6e4dc');
}
function scheme(next:boolean,announce=true){
  if(!hasOption())return;
  restore();
  proposed=next;
  for(const obj of groups('proposal')) obj.visible=proposed;
  for(const obj of groups('issued')) obj.visible=!proposed;
  press($('#proposed'),proposed);press($('#issued'),!proposed);
  setup(key,data,proposed);
  totals();
  if(announce){views=presets();selected=undefined;optionInfo();}
  render();
}
$('#issued').onclick=()=>scheme(false);
$('#proposed').onclick=()=>scheme(true);
function presets() {
  const list: View[] = [];
  const add = (
    name: string,
    eye: XYH,
    target: XYH,
    title: string,
    note: string,
    surface: string,
    color: string,
    extras: Partial<View> = {},
  ) => list.push({ name, eye, target, title, note, surface, color, ...extras });
  const x = data.width / 2,
    y = data.depth / 2;
  const a = data.audit;
  if (a.returns) {
    const j = at('window', 'J05'),
      r = at('riser', key === '28-2F' ? 'R04' : 'R09');
    const s = at('shower', 'FLS1424');
    add(
      '洁净车间',
      [j.x - (camera.aspect < 0.83 ? 8.16 : 5.18), j.y - 2.14, 1.52],
      [j.x, j.y + 0.04, 1.23],
      '洁净隔墙与观察窗',
      'J01–J11 固定乙级防火窗，双面齐平密封。窗台 1,000 mm，窗顶 2,200 mm。',
      'A级岩棉芯洁净彩钢板　/　密封无尘板吊顶',
      '#ecf2f0',
      { fov: 49 },
    );
    add(
      '回风柱',
      [r.x - (camera.aspect < 0.83 ? 4.06 : 3.13), r.y - 1.29, 1.37],
      [r.x, r.y + 0.24, 1.21],
      '低位回风百叶',
      '本层 8 根回风柱，截面 1,200 × 400 mm。百叶底高 150 mm，柱前留空 600 mm。',
      '密封金属饰面示意　/　铝合金百叶',
      '#c6d9da',
    );
    add(
      '更衣风淋',
      [s.x - 1.32, s.y + 4.15, 1.56],
      [s.x - 0.55, s.y + 0.8, 1.18],
      '更衣区与风淋室',
      '更衣隔墙不设观察窗。风淋两端互锁，洁净区地面连续收口。',
      data.floor + '（洁净型）',
      '#97afac',
    );
    if (a.ports.length) {
      const q = at('joint', 'WX02');
      add(
        '柱背接窗',
        [q.x - 4.12, q.y - 3.7, 2.37],
        [q.x, q.y, 1.97],
        '西侧原窗内密封接驳',
        'WX01–WX04 共四组，利用原窗洞接出。每组连接东西两根回风柱。',
        '保温密封板　/　接管金属包边',
        '#a6bbbf',
        { mep: true, noTop: true, returnsOnly: true },
      );
    }
    add(
      '回风管路',
      [x + 33, y - 5.5, 38],
      [x - 3, y, 2.1],
      a.ports.length ? '四组柱背接窗' : '四组板底接口',
      a.ports.length
        ? '扁管外包下沿 2,860 mm，上沿 3,040 mm。此视角单独显示回风系统。'
        : '按图保留回风柱跳号，回风经 U01–U04 接至板底，屋面接口待复核。',
      '回风管外包　/　通顶回风柱',
      '#90a6b0',
      { mep: true, noTop: true, returnsOnly: true, fov: 46 },
    );
  } else if (key === '26-1F') {
    const j = at('window', 'C2014'),
      w = at('window', 'FC甲2014'),
      b = at('panel', '东');
    const exit = groups('portal')
      .filter((o) => o.userData.code === 'M1221a')
      .map(bounds)
      .find((q) => q.d > q.w)!;
    if(data.exposed)add('注塑原顶',[x-1.8,y-17.1,2.2],[x+1.8,y-5.75,4.04],
      '注塑一层 · 原顶明装，无吊顶','保留原梁板，17 台空调明装，机面高 4,400 mm。梁底 4,410 / 4,850 mm，梁位按柱网示意，待实测。',
      '原结构板底刷白　/　明装灯具与桥架','#dadfdf',{fov:63,gear:true,mep:true});
    add(
      '防尘车间',
      [b.x - (camera.aspect < 0.83 ? 7.45 : 3.61), exit.y - 4.33, 1.62],
      [b.x, exit.y - 2.23, 1.35],
      '注塑区东隔墙',
      '东、北两面各设 4 樘 C2014 观察窗，窗台 800 mm。隔墙封至梁底或板底，车间不吊顶。',
      '车间侧岩棉芯彩钢板　/　环氧金刚砂自流平',
      '#e4eceb',
      { mep: true },
    );
    add(
      '砌块外侧',
      [j.x + 1.38, j.y + 3.7, 1.76],
      [j.x + 2.26, j.y, 1.92],
      '北隔墙通道侧',
      '200 mm 砌块墙与内侧彩钢板共用洞口。腰梁 300 × 300 mm，梁底 2,200 mm。',
      '砌块墙　/　构造柱与腰梁',
      '#d9d8d0',
    );
    add(
      '供料防火墙',
      [w.x - 3.45, w.y + 0.75, 1.6],
      [w.x, w.y + 2.2, 1.55],
      '原材料仓与中央供料区',
      '8 樘甲级固定防火观察窗，两樘 FM甲2021 双扇门，门高 2,100 mm。',
      '防火砌块墙　/　固定防火玻璃',
      '#dedfd8',
    );
    const s = at('shower', 'FLS-SW');
    add(
      '西南风淋',
      [s.x + 0.92, s.y + 4.16, 1.45],
      [s.x, s.y + 0.9, 1.22],
      '西南直通风淋',
      '南进北出，风淋设备嵌入原楼梯间开口。门净高 2,100 mm。',
      '不锈钢箱体　/　玻璃门',
      '#b4bfc4',
    );
  } else if (key === '28-1F') {
    const j = at('window', 'C2810'),
      e = at('portal', 'M1221b'),
      d = at('portal', 'KSM37');
    add(
      '检验区',
      [j.x + 1.32, j.y - 4.19, 1.6],
      [j.x - 0.75, j.y, 1.34],
      '检验区观察窗',
      'C2810 固定观察窗 2,800 × 950 mm，窗台 900 mm，窗顶 1,850 mm。',
      '固定玻璃　/　铝合金窗框',
      '#96bcc7',
    );
    add(
      '电池仓门凹',
      [e.x - 2.8, e.y - 1.6, 1.57],
      [e.x - 0.54, e.y + 1.46, 1.24],
      '电池仓与防静电房',
      '电池仓甲级双扇门朝通道开。防静电房人员门单扇外开，可拖动开度滑块核对。',
      '钢制门扇示意　/　闭门器',
      '#687a86',
    );
    add(
      '快速卷帘',
      [d.x - 2.42, d.y - 5.0, 1.73],
      [d.x, d.y, 2.1],
      '电子仓防静电房',
      'KSM37 卷帘门洞高 4,000 mm。拖动开度滑块查看帘面升降，颜色待选样。',
      '防静电环氧自流平（建议）',
      '#85aaa2',
    );
  } else if (key === '26-2F') {
    if(data.proposal?.length){
      const q=at('proposal','GC-02');
      const mobile=camera.aspect<.83;
      add('车缝借光',mobile?[q.x-7.12,q.y+.3,1.92]:[q.x-6.94,q.y-3.85,1.93],
        [q.x,q.y+.21,1.56],'车缝区借光',data.scheduled?'固定借光观察窗 · 变更 05':'固定观察窗比选','透明玻璃','#b6d8da',{fov:58,gear:true});
      add('三跨全景',mobile?[q.x-24.6,q.y-.6,17.6]:[q.x-14.7,q.y-.6,11.1],[q.x,q.y-.25,1.33],
        '三跨墙与两侧机位','保留结构柱、南端通行洞口和现有设备。北侧窗避开高周波机位。',data.scheduled?'三跨固定窗 · 变更 05':'柱间固定窗比选','#b6d8da',
        {fov:mobile?58:49,noTop:true,gear:true});
      add('窗边细节',[q.x-3.45,q.y-1.65,1.58],[q.x,q.y,1.58],
        'GC-02 · 车缝侧','三分格固定观察窗，不改动对面外墙窗洞。','透明玻璃','#b6d8da',{fov:52});
      list.unshift(list.splice(1,1)[0]);
    }
    const j = at('portal', '冲磁房'),
      s = at('portal', '南楼梯'),
      t = at('portal', 'JLM32');
    add(
      '装配式隔墙',
      [j.x - 3.49, j.y - 2.82, 1.62],
      [j.x, j.y + 0.41, 1.53],
      '冲磁房与排废房',
      '装配式可拆装隔墙，面板分格和压条为示意。车间保留原顶，卫生间单独吊顶。',
      '岩棉夹芯板　/　铝合金压条',
      '#c7d8e2',
    );
    add(
      '楼梯间',
      [s.x - 2.1, s.y + 3.9, 1.52],
      [s.x, s.y, 1.24],
      '楼梯防火门',
      '乙级双扇门，图上门弧向北开启，开向请消防设计复核。楼梯踏步、平台采用防滑面层。',
      '防滑砖　/　无机涂料',
      '#b5b6b1',
    );
    add(
      '吊装口',
      [t.x - 1.65, t.y + 5.27, 1.65],
      [t.x, t.y, 1.6],
      '南侧吊装口',
      'JLM32 卷闸门，洞口 3,250 × 3,400 mm。',
      data.floor,
      '#a9b5b9',
    );
  } else {
    const j = at('window', 'BL6028'),
      d = at('portal', '接待会议室');
    add(
      '实验室',
      [j.x + 2.02, j.y - 2.8, 1.53],
      [j.x, j.y + 0.02, 1.35],
      '实验室玻璃隔断',
      '玻璃隔断落地至 2,800 mm，吊顶上封板收口。可点选每段查看门窗表规格。',
      '固定玻璃　/　金属型材',
      '#93c3d0',
      { gear: true },
    );
    add(
      '接待会议室',
      [d.x + 1.4, d.y - 3.04, 1.52],
      [d.x - 0.8, d.y, 1.37],
      '接待会议室',
      '落地玻璃与平开门，接待会议室做石膏板吊顶。',
      '玻璃隔断　/　石膏板吊顶',
      '#c7d9dc',
      { gear: true },
    );
    add(
      '综合管线',
      [x + 33, y - 9, 40],
      [x, y, 2.0],
      '桥架与送排风管',
      '按变更 04 的合槽路径，局部 150 × 75 mm 槽体底高 2,800 mm。',
      '金属桥架　/　风管外包',
      '#90a6b0',
      { mep: true, noTop: true, fov: 46 },
    );
  }
  const wide = camera.aspect > 1.14;
  add(
    '全层俯视',
    wide ? [x - 43, y - 10, 43] : [x + 3, y - 25, 58],
    [x, y, 0.6],
    keyName(key) + ' · 全层布置',
    '本层门窗及洞口 ' + countLabel() + '，平开门扇 ' +
      a.leaves +
      ' 片。' +
      (a.returns ? '回风柱 ' + a.returns + ' 根。' : '') +
      '点击构件可查看做法。',
    data.floor,
    '#b1bdbc',
    {
      noTop: true,
      gear: true,
      fov: wide ? Math.max(42, 56 / camera.aspect) : Math.max(52, 30 / camera.aspect),
    },
  );
  return list;
}

function move(eye: XYH, target: XYH, fov: number) {
  camera.fov = Math.min(91, camera.aspect < 1 ? Math.max(65, fov + 12) : fov);
  camera.updateProjectionMatrix();
  home.copy(v(...eye));
  aim.copy(v(...target));
  reset();
}
function reset() {
  camera.position.copy(home);
  controls.target.copy(aim);
  controls.update();
  sync();
}
function view(i: number) {
  restore();
  selected = undefined;
  if (!Number.isInteger(i) || !views[i]) i = 0;
  active = i;
  const shot = views[i];
  all('#views button').forEach((btn, j) => press(btn, i === j));
  state = { equipment: !!shot.gear, ceiling: !shot.noTop, mep: !!shot.mep, returnsOnly: !!shot.returnsOnly };
  showInfo(shot.title, shot.note, shot.surface, shot.color);
  if(hasOption()&&(i===0||i===1||!proposed&&i===2))optionInfo();
  move(shot.eye, shot.target, shot.fov || 53);
  stage.dataset.view = String(active);
}
function focus(o: THREE.Object3D) {
  restore();
  if(o.userData.layer==='proposal')scheme(true,false);
  const b = bounds(o),
    p = o.userData,
    l = p.layer;
  const air = l === 'duct' || l === 'joint',
    large = l === 'floor' || l === 'ceiling' || l === 'tray' || l === 'supply';
  const sign =
    l === 'joint'
      ? -1
      : p.face === '东'
        ? 1
        : p.face === '西'
          ? -1
          : b.d > b.w
            ? b.x > data.width / 2
              ? -1
              : 1
            : b.y > data.depth / 2
              ? -1
              : 1;
  const step = Math.min(
    5,
    Math.max(l === 'portal' ? p.head * 1.13 : l === 'riser' ? 2.85 : 1.6, Math.max(b.w, b.d) * 0.84 + 0.9),
  );
  const front = b.d > b.w || l === 'joint';
  const target: XYH = [b.x, b.y, Math.min(b.h, l === 'riser' ? 1.08 : air ? 4 : 1.7)];
  let eye: XYH = front ? [b.x + sign * step, b.y - 0.37, 1.5] : [b.x + 0.49, b.y + sign * step, 1.5];
  if(l==='proposal'){
    eye=[b.x-3.45,b.y-1.15,1.6];target[2]=1.65;
  }
  if (l === 'shower') {
    eye = [b.x + 0.83, b.y + (p.code.startsWith('FLS') ? 4.13 : -4.28), Math.max(1.52, b.h)];
    target[1] += p.code.startsWith('FLS') ? 0.82 : -0.49;
    target[2] = p.code.startsWith('FLS') ? 1.21 : b.h;
  }
  if(l==='beams'){
    eye=[data.width/2-3,data.depth/2-7,2.4];
    target[2]=p.head;target[0]=data.width/2;
  }
  if (p.code === 'BL6028') {
    eye = [b.x + 2.02, b.y - 2.8, 1.53];
  }
  if (large || l === 'duct' || (l === 'panel' && Math.max(b.d, b.w) > 9)) {
    const d = Math.max(b.d, b.w, 4);
    eye = [b.x - d * 0.4, b.y - d * 0.35, Math.max(d * 0.98, 5) + b.h];
    target[2] = b.h;
  }
  state = {
    equipment: false,
    ceiling: l === 'ceiling' || (!air && !large && eye[2] < data.slab),
    mep: air || l === 'tray' || l === 'supply',
    returnsOnly: air,
  };
  all('#views button').forEach((el) => press(el, false));
  move(eye, target, 55);
  identify(o);
  $('#list').hidden = true;
}
function materialNames(o: THREE.Object3D) {
  const names: string[] = [];
  o.traverse((obj) => {
    if (obj instanceof THREE.Mesh) {
      const mats: THREE.Material[] = Array.isArray(obj.material) ? obj.material : [obj.material];
      names.push(...mats.map((m) => m.name));
    }
  });
  return names.join(' ');
}
function list() {
  const container = $('#rows');
  container.replaceChildren();
  const match = input.value.toLowerCase().trim();
  for (const [key, group] of Object.entries({
    [data.scheduled?'车缝观察窗（建施-03）':'拟增观察窗（不计入原图）']:['proposal'],
    门与洞口: ['portal', 'shower'],
    观察窗与玻璃隔断: ['window'],
    回风柱与接口: ['riser', 'joint'],
    '墙板、砌体与地坪': ['panel', 'backing', 'floor'],
    顶面与管路: ['beams','ceiling', 'duct', 'tray', 'supply'],
  })) {
    const results = named.filter(
      (o) =>
        group.includes(o.userData.layer) &&
        [
          title(o),
          o.userData.info,
          o.userData.wall,
          o.userData.fire,
          o.userData.scheduleNote,
          o.userData.checkSwing ? '开向复核' : '',
          o.userData.source,
          o.userData.layer === 'panel' ? '岩棉芯彩钢板' : '',
          materialNames(o),
        ]
          .join(' ')
          .toLowerCase()
          .includes(match),
    );
    if (!results.length) continue;
    const heading = document.createElement('strong');
    heading.textContent = key + '　' + results.length;
    container.append(heading);
    for (const o of results) {
      const button = document.createElement('button'),
        txt = document.createElement('b'),
        info = document.createElement('span');
      const p = o.userData;
      txt.textContent = title(o);
      info.textContent = p.info
        ? p.info + (p.checkSwing ? ' · 开向复核' : '')
        : p.layer === 'panel'
          ? p.thickness + ' mm · ' + p.wall
          : p.area
            ? '分区面积约 ' + p.area + ' ㎡'
            : '';
      button.append(txt, info);
      button.onclick = () => focus(o);
      container.append(button);
    }
  }
  if (!container.children.length) container.textContent = '当前楼层没有匹配构件';
}
function dispose(root: THREE.Group) {
  root.removeFromParent();
  const materials = new Set<THREE.Material>();
  root.traverse((o) => {
    if (o instanceof THREE.Mesh) {
      o.geometry.dispose();
      materials.add(o.material);
    }
  });
  for (const m of materials) m.dispose();
}
async function load(k: string, index = 0) {
  const job = ++loading;
  const status = $('#loading');
  $('#list').hidden = true;
  stage.dataset.ready = '';
  status.textContent = '正在载入 ' + keyName(k) + '…';
  status.hidden = false;
  try {
    const encoded = document.getElementById(k)!.textContent!;
    const bytes = Uint8Array.from(atob(encoded), (c) => c.charCodeAt(0));
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
    const buffer = await new Response(stream).arrayBuffer();
    const root = (await loader.parseAsync(buffer, '')).scene;
    if (job !== loading) {
      dispose(root);
      return;
    }
    restore();
    if (model) dispose(model);
    model = root;
    key = k;
    data = manifest[key];
    scene.add(model);
    addOriginalWalls();
    $('#compare').hidden=!hasOption();
    $('#soffit').textContent=data.exposed?'原顶':'顶面';
    if(!hasOption())setup(key, data);
    parts = fitoutParts(model);
    grain(model);
    model.updateMatrixWorld(true);
    named = [...parts.groups.values()]
      .flat()
      .sort((a, b) => a.name.localeCompare(b.name, 'zh-CN', { numeric: true }));
    if(hasOption())scheme(proposed,false);
    views = presets();
    all('#building button').forEach((el) => press(el, el.dataset.b === key.slice(0, 2)));
    all('#floor button').forEach((el) => press(el, el.dataset.f === key.slice(3)));
    $('#views').replaceChildren(
      ...views.map((item, i) => {
        const button = document.createElement('button');
        button.textContent = item.name;
        button.onclick = () => view(i);
        return button;
      }),
    );
    totals();
    view(index);
    draw();
    status.hidden = true;
    stage.dataset.ready = key;
  } catch (e) {
    if (job !== loading) return;
    status.textContent = '载入失败。请用新版浏览器打开文件。' + String(e);
    console.error(e);
  }
}
all('#building button').forEach(
  (el) =>
    (el.onclick = () => {
      if (!key.startsWith(el.dataset.b!)) void load(el.dataset.b + key.slice(2));
    }),
);
all('#floor button').forEach(
  (el) =>
    (el.onclick = () => {
      if (!key.endsWith(el.dataset.f!)) void load(key.slice(0, 3) + el.dataset.f);
    }),
);
for (const prop of ['equipment', 'ceiling', 'mep'] as const)
  $('#' + prop).onclick = () => {
    restore();
    state[prop] = !state[prop];
    if (prop === 'mep') state.returnsOnly = false;
    sync();
  };
range.oninput = sync;
$('#catalog').onclick = () => {
  $('#list').hidden = !$('#list').hidden;
  if (!$('#list').hidden) {
    input.value = '';
    list();
    $('#list').scrollTop = 0;
    if (window.innerWidth > 700) input.focus();
  }
};
$('#close').onclick = () => ($('#list').hidden = true);
input.oninput = list;
$('#home').onclick = () => view(active);
if (!document.fullscreenEnabled) $('#full').hidden = true;
$('#full').onclick = () =>
  document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    if (!$('#list').hidden) $('#list').hidden = true;
    else restore();
  }
  if (e.key === 'Home' && document.activeElement !== input) view(active);
});
const canvas = renderer.domElement;
let touch = new THREE.Vector2();
canvas.addEventListener('pointerdown', (e) => touch.set(e.clientX, e.clientY));
canvas.addEventListener('pointerup', (e) => {
  if (!model || e.button !== 0 || Math.hypot(e.clientX - touch.x, e.clientY - touch.y) > 4) return;
  if (!$('#list').hidden) {
    $('#list').hidden = true;
    return;
  }
  const rect = canvas.getBoundingClientRect(),
    ray = new THREE.Raycaster();
  ray.setFromCamera(
    new THREE.Vector2(
      ((e.clientX - rect.x) / rect.width) * 2 - 1,
      1 - ((e.clientY - rect.y) / rect.height) * 2,
    ),
    camera,
  );
  const objs: THREE.Object3D[] = [];
  (isolated?.group ?? model).traverseVisible((o) => {
    if (o instanceof THREE.Mesh) objs.push(o);
  });
  const pick = ray.intersectObjects(objs, false)[0];
  if (pick) {
    const obj = component(pick.object) ?? pick.object;
    identify(obj, (pick.object as THREE.Mesh).material as THREE.MeshStandardMaterial);
  }
});
void load(key, Number(params.get('view')) || 0);
