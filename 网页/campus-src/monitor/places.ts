// 点位名称的英文。名称存在点位库里，按「安装位置 · 望向」写，这里按 · 分段对照；有一段对不上就整条显示原文。
// 改了点位名称、出现新的说法，补到下面。
import {tr} from '../bilingual';
const words:Record<string,string>={
  // 安装位置
  '西墙北段':'West wall, north','西墙中段':'West wall, middle','西墙中南段':'West wall, mid-south',
  '东墙北段':'East wall, north','东墙中段':'East wall, middle','东墙南段':'East wall, south',
  '北墙中段':'North wall, middle','北墙东段':'North wall, east','南墙中段':'South wall, middle',
  '北区东排柱':'North area, east columns','北区西排柱':'North area, west columns',
  '中部东排柱':'Middle, east columns','中部西排柱':'Middle, west columns','南区东排柱':'South area, east columns',
  '南端东排柱':'South end, east columns','南端西排柱':'South end, west columns','南区隔墙中段':'South area partition, middle',
  '北端货梯旁':'By the north freight lift','东南角':'Southeast corner','东南窗边':'By the southeast windows','东南侧窗边':'By the southeast windows',
  '西侧走道':'West aisle','26 栋南外墙':'Bldg 26 south facade','26 栋旗杆旁':'By the Bldg 26 flagpoles',
  '28 栋西门':'Bldg 28 west gate','28 栋西南门廊':'Bldg 28 southwest porch',
  // 望向
  '望东北':'facing northeast','望东南':'facing southeast','望西北':'facing northwest','望西南':'facing southwest',
  '望北区':'facing the north area','望东窗':'facing the east windows','望西窗':'facing the west windows',
  '正对东墙':'facing the east wall','正对西墙':'facing the west wall','沿柱向南':'south along the columns',
  '望货梯':'facing the freight lift','望卷帘门':'facing the roller door','望卸货口':'facing the unloading bay','望西南卸货口':'facing the southwest unloading bay',
  '望侧门':'facing the side door','望隔墙门':'facing the partition door','望南端房门':'facing the south room doors','望西门':'facing the west gate',
  '望北端楼梯':'facing the north stairs','望南楼梯':'facing the south stairs','望南通道':'facing the south aisle',
  '望南院墙':'facing the south boundary wall','望楼体':'facing the building',
};
export function placeName(name:string){
  const parts=name.split(' · ').map(part=>words[part.trim()]);
  return tr(name,parts.every(Boolean)?parts.join(' · '):name);
}
// 公开站点只发这两句（site_server.py）；本机点位库里手写的判断依据没有英文，照原文显示。
const notes:Record<string,string>={
  '安装位置与镜头朝向根据现场画面估算。':'Position and camera direction estimated from the live picture.',
  '安装位置与镜头朝向为画面估算，待现场核实。':'Position and camera direction estimated from the live picture; to be checked on site.',
};
export const basisText=(text='')=>tr(text,notes[text]??text);
