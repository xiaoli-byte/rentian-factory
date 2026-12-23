// 设备图鉴和渲染对照的英文。图鉴阅读器、渲染图说明都在素材包（三维素材.zip）里，只有中文；这里按原文对照。
// 素材包更新后有新的中文，补到下面；没补的照原文显示中文。

/** 渲染对照：图片文件名就是说明。 */
export const capsEn: Record<string, string> = {
  双色注塑机: 'Two-shot injection press', 平行射台: 'Parallel injection units', 双料俯视: 'Two-material press from above',
  注塑机: 'Injection press', 机台控制面板: 'Press control panel', 注塑机组: 'Injection press line',
  AGV: 'AGV', 海康俯视: 'Hikrobot AGV from above', 海康车队: 'Hikrobot AGV fleet', AGV料箱交接: 'AGV tote handover',
  仓储料箱转运: 'Tote transfer in storage', 入库工作站: 'Receiving station', 行车: 'Overhead crane', 吊钩与链袋: 'Hook and chain bag',
  注塑区换模行车: 'Mould-change crane, injection area', 模仓双梁行车: 'Double-girder crane, mould store',
  宇钧空轨天车: 'Yujun overhead shuttle', 装配线空轨: 'Overhead rail, assembly lines', 包装线空轨: 'Overhead rail, packing lines',
  绣花区空轨选配: 'Overhead rail, embroidery area (optional)', 绣花机针组: 'Embroidery needle heads', 封切包装: 'Sealing and packing',
  试产压装台: 'Pilot press-fit station',
};

const words: Record<string, string> = {
  // 界面
  '稔田厂区 · 设备图鉴': 'Rentian site · Equipment models', 稔田厂区: 'Rentian site', 设备图鉴: 'Equipment models',
  显示设置: 'Display settings', 操作指南: 'How to use', 切换背景: 'Switch background', 全屏: 'Full screen', 退出全屏: 'Exit full screen',
  交互式三维模型: 'Interactive 3D model', 查看部件: 'View parts', 实物参考: 'References', 项目依据: 'Project basis', 返回整机: 'Back to full machine',
  拖动旋转: 'Drag to rotate', 拖动平移: 'Drag to pan', 滚轮缩放: 'Scroll to zoom', 双击聚焦: 'Double-click to focus',
  视角控制: 'View controls', 切换正交俯视图: 'Switch to top view', 返回立体视图: 'Back to 3D view', 俯视: 'Top view', 立体: '3D view',
  自动旋转: 'Auto-rotate', 暂停旋转: 'Pause rotation', 还原视角: 'Reset view', 缩小: 'Zoom out', 放大: 'Zoom in',
  正在准备三维视图: 'Preparing the 3D view', 选择设备: 'Choose equipment', 关闭: 'Close', 上一张: 'Previous', 下一张: 'Next', 关闭大图: 'Close photo',
  旋转: 'Rotate', '按住左键拖动，或单指滑动。': 'Drag with the left button, or swipe with one finger.',
  缩放: 'Zoom', '滚动滚轮，或双指捏合。': 'Scroll the wheel, or pinch.',
  平移: 'Pan', '按住右键拖动，或双指滑动。': 'Drag with the right button, or swipe with two fingers.',
  '从正上方查看设备轮廓。拖动平移，点击“立体”返回。': 'See the outline from directly above. Drag to pan; select “3D view” to go back.',
  聚焦: 'Focus', '双击设备上的位置，放大局部。': 'Double-click a spot on the machine to zoom in on it.',
  还原: 'Reset', '双击背景或按空格键。': 'Double-click the background or press Space.',
  切换: 'Switch', '点击底部设备，或按左右方向键。': 'Select a machine at the bottom, or use the left and right arrow keys.',
  '项目原始照片 · 点击查看大图。照片中的吨位标识仅供外观参考，设备额定载荷以项目技术文件为准。':
    'Original project photos · select one to enlarge. Tonnage markings in the photos are for appearance only; rated loads follow the project technical documents.',
  '照片中的吨位标识仅供外观参考，设备额定载荷以项目技术文件为准。':
    'Tonnage markings in the photos are for appearance only; rated loads follow the project technical documents.',
  '以下为建模参考资料，需联网打开原始页面。': 'References used for modelling. The original pages need an internet connection.',
  整机: 'Full machine', '图形资源暂不可用，请重新打开网页。': 'Graphics are unavailable. Please reopen the page.',
  '此设备暂时无法显示，请选择其他设备或重新打开文件。': 'This machine cannot be shown. Choose another one or reopen the file.',
  '无法启动三维显示，请用已启用硬件加速的新版 Chrome 或 Safari 打开。': '3D display could not start. Use a recent Chrome or Safari with hardware acceleration on.',
  // 双色注塑机
  双色注塑机: 'Two-shot injection press', '280T 独立样机 · 平行双射台': '280T stand-alone model · twin parallel injection units',
  '项目外廓 7.8 × 3 × 2.4 米，结构参考住友 SE280HS-CI。外罩和布管为示意，采购型号未核实。网页机位为 26 栋一层 A06。':
    'Project envelope 7.8 × 3 × 2.4 m, structure based on the Sumitomo SE280HS-CI. Covers and piping are indicative; the purchased model is not confirmed. Position on this site: Bldg 26 1F, A06.',
  '住友双色机资料 · SE-HS-CI': 'Sumitomo two-shot press data · SE-HS-CI', '住友 280 吨级双色机介绍': 'Sumitomo 280 t two-shot press overview',
  '机座、检修柜和支脚': 'Base, service cabinets and feet', '四拉杆、旋转模板和双工位模组': 'Four tie bars, rotary platen and two-station mould set',
  '蓝色滑门、双观察窗与侧检修罩': 'Blue sliding door, twin windows and side service cover',
  '前射台 · 料斗、螺杆护罩、驱动与温控管线': 'Front injection unit · hopper, screw guard, drive and temperature-control lines',
  '后射台 · 料斗、螺杆护罩、驱动与温控管线': 'Rear injection unit · hopper, screw guard, drive and temperature-control lines',
  设备控制柜与后侧接线箱: 'Control cabinet and rear junction box', 操作屏与按键: 'Operator screen and keys',
  // 卧式注塑机
  卧式注塑机: 'Horizontal injection press', '26 栋一层 · 注塑': 'Bldg 26 1F · Injection moulding',
  '参考住友 SE180EV-A，按资料校正四根拉杆间距、模板和操作屏比例。机械手、料斗及机身按项目空间组合，各机位实际型号待核。':
    'Based on the Sumitomo SE180EV-A, with tie-bar spacing, platens and screen proportions corrected from its data sheets. Robot, hopper and body are arranged to fit the project space; the actual model at each position is to be confirmed.',
  '住友 SE180EV-A 尺寸表': 'Sumitomo SE180EV-A dimensions', '住友 SE-EV-A 产品样本': 'Sumitomo SE-EV-A brochure',
  '住友 SE180EV-A 设备照片': 'Sumitomo SE180EV-A photos', 带机械手和输送带的实机图集: 'Photos of a press with robot and conveyor',
  '喷嘴护罩、分水器与观察门五金': 'Nozzle guard, water manifold and viewing-door hardware',
  '取件 · 横走滑台、拖链、导柱和吸盘': 'Take-out robot · traverse slide, cable chain, guide posts and suction cups',
  '射出单元 · 料斗、驱动及温控管束': 'Injection unit · hopper, drive and temperature-control lines',
  '操控台 · 触控、实体键及机台指示灯': 'Control station · touchscreen, keys and machine indicator lights',
  '辅机 · 调温水路、压力表与连接管': 'Auxiliaries · temperature-control water lines, gauges and hoses',
  '锁模箱背面 · 折边百叶与双开检修盖': 'Clamp housing, rear · folded louvres and double service covers',
  '锁模结构 · 钢架、拉杆和开合模透明防护窗': 'Clamp unit · steel frame, tie bars and clear safety windows',
  取件机械手: 'Take-out robot', 射出单元: 'Injection unit', 操控台: 'Control station',
  // 海康潜伏 AGV
  '海康潜伏 AGV': 'Hikrobot latent AGV', '地面物流 · 顶升搬运': 'Floor logistics · lift and carry',
  '按项目反馈重建长圆形车身。外廓尺寸参考海康 Q3-600D，具体型号和细节待核验。':
    'Rounded body rebuilt from project feedback. Outline dimensions follow the Hikrobot Q3-600D; the exact model and details are to be verified.',
  'Q3-600D 实机与尺寸': 'Q3-600D photos and dimensions', 物流仓内实拍: 'Photo in a logistics warehouse',
  '顶升台、转盘与防滑垫': 'Lift platform, turntable and anti-slip pads', 驱动轮与万向脚轮: 'Drive wheels and casters',
  前端测距组件与急停按钮: 'Front range sensors and emergency stop', 后端传感器与充电触片: 'Rear sensors and charging contacts',
  '车架、控制面板与防撞包边': 'Chassis, control panel and bumper',
  // 双梁换模行车
  双梁换模行车: 'Double-girder mould-change crane', '26 栋一层 · 换模': 'Bldg 26 1F · Mould change',
  '参照采购资料中的三张实拍建模。保留橙红双梁、梁间小车、黑色链袋和悬垂手柄。照片中的吨位仅作外观参考。':
    'Modelled from three photos in the purchasing file, keeping the orange-red twin girders, the trolley between them, the black chain bag and the pendant control. Tonnage in the photos is for appearance only.',
  双梁行车: 'Double-girder crane', 双梁行车和轨道: 'Double-girder crane and runway', 轨道立柱: 'Runway column',
  '双主梁、轨面与端梁行走轮': 'Twin girders, rail surface and end-truck wheels', '随行电缆、母线与桥上电气柜': 'Festoon cable, busbar and on-bridge electrical cabinet',
  '低净空小车、减速机和电机': 'Low-headroom trolley, gearbox and motor', '环链、下吊块与锻造吊钩': 'Chain, bottom block and forged hook',
  悬垂控制手柄: 'Pendant control', 梁面白字: 'White lettering on the girder', 柔性链袋与吊带: 'Flexible chain bag and strap',
  // 宇钧空轨天车
  宇钧空轨天车: 'Yujun overhead shuttle', '上层物流 · 料箱输送': 'Upper-floor logistics · tote transport',
  '合肥宇钧科技 · OTS-812-001。按项目报价记录采用单轨夹具式小车、50 kg 配置和铝合金轨道。车壳和配色为示意，未核验原厂外观。':
    'Hefei Yujun Technology · OTS-812-001. Single-rail gripper shuttle, 50 kg configuration and aluminium rail as in the project quotation. Housing and colours are indicative and not checked against the maker’s design.',
  供应商: 'Supplier', 合肥宇钧科技: 'Hefei Yujun Technology', 型号: 'Model', 报价记录: 'Quotation', 小车配置: 'Shuttle', '单轨夹具式，50 kg': 'Single-rail gripper type, 50 kg',
  轨道: 'Rail', 'AL6063 铝合金轨道': 'AL6063 aluminium rail', 供电: 'Power', '3P 滑触线': '3P conductor rail', 现行路径: 'Current route',
  '按 12 月 14 日询价资料，26 栋二层为选配。': 'As in the 14 December inquiry; Bldg 26 2F is optional.',
  外观说明: 'Appearance', '车壳和配色为示意，未核验原厂外观。': 'Housing and colours are indicative and not checked against the maker’s design.',
  '上吊架 · 托板与双吊杆': 'Upper hanger · plate and twin rods', '夹具小车 · 对开爪、导杆滑台与升降扁带': 'Gripper shuttle · split jaws, guide-rod slide and lifting belts',
  '小车 · 分体检修盖与底壳（外观示意）': 'Shuttle · split service covers and lower housing (indicative)',
  '料箱 · 加强筋、箱口、手扣与流转签': 'Tote · ribs, rim, handles and routing label', '滑触供电 · 三组受电滑块': 'Conductor-rail power · three collector shoes',
  '车体 · 传感端盖、控制模块、负载提示和缓冲条': 'Body · sensor end caps, control module, load marking and bumpers',
  '轨道 · AL6063 型材与 3P 220V 滑触线': 'Rail · AL6063 profile and 3P 220 V conductor rail', '驱动 · 双回转座与四承载轮': 'Drive · twin swivel bogies and four load wheels',
};

const han = /[\u4e00-\u9fff]/;
function english(text: string): string {
  if (!han.test(text)) return text;
  const s = text.trim();
  let out = words[s], m: RegExpExecArray | null;
  if (!out && (m = /^部件 (\d+)　(.+)$/.exec(s))) out = `Part ${m[1]}　${words[m[2]] ?? m[2]}`;
  if (!out && (m = /^正在载入(.+)$/.exec(s))) out = `Loading ${words[m[1]] ?? m[1]}`;
  if (!out && (m = /^(\d+ \/ \d+)　(.+)$/.exec(s))) out = `${m[1]}　${words[m[2]] ?? m[2]}`;   // 照片大图的标题
  return out ? text.replace(s, () => out) : text;
}
const ATTRS = ['title', 'aria-label', 'alt'];

/** 阅读器一开始解析就调用。之后它自己改的文字（换设备、看部件）也由观察器在显示之前换掉。 */
export function translateReader(doc: Document) {
  const visit = (node: Node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      if (/^(SCRIPT|STYLE)$/.test(node.parentElement?.tagName ?? '')) return;
      const now = node.nodeValue!, en = english(now);
      if (en !== now) node.nodeValue = en;
      return;
    }
    if (node.nodeType !== Node.ELEMENT_NODE) return;
    const el = node as Element;
    for (const name of ATTRS) {
      const now = el.getAttribute(name);
      if (now && han.test(now)) { const en = english(now); if (en !== now) el.setAttribute(name, en); }
    }
    el.childNodes.forEach(visit);
  };
  new MutationObserver((list) => {
    for (const change of list) { if (change.type === 'childList') change.addedNodes.forEach(visit); else visit(change.target); }
  }).observe(doc, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
}
