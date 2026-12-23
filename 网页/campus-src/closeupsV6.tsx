import {fitoutRelease} from './fitout';
import {onLang} from './bilingual';

// Eye and aim are in the campus coordinate system, metres, +Y up.
export const closeups=[
  {id:'lift',zh:'货梯',en:'Lift',title:'货梯厅门',full:'Freight lift landing',b:'26',floor:'2F',eye:[9.44,6.91,-12.95],aim:[10.94,6.87,-16],lens:56,parent:'sewing',links:['hardware','conveyor','cassette']},
  {id:'conveyor',zh:'提升机',en:'Conveyor',title:'料箱提升机',full:'Vertical tote conveyor',b:'26',floor:'2F',eye:[7.2,7.04,-12.65],aim:[5.67,6.90,-15.02],lens:57,parent:'sewing',links:['lift','rail26','linear']},
  {id:'entrance',zh:'双开门',en:'Entry',title:'入口双扇钢门',full:'Double steel doors',b:'28',floor:'all',eye:[19.3,1.45,-26.77],aim:[20.44,1.25,-30.14],lens:49,parent:'gate',links:['fenestration','hardware','south']},
  {id:'hardware',zh:'门五金',en:'Hardware',title:'楼梯厅门与五金',full:'Stair lobby door hardware',b:'26',floor:'2F',eye:[9.27,6.85,-13.65],aim:[7.91,6.81,-16.08],lens:50,parent:'sewing',links:['entrance','lift','inside']},
  {id:'fenestration',zh:'外窗',en:'Windows',title:'外窗框与窗台',full:'Window frames and sills',b:'26',floor:'all',eye:[-4.9,2.06,12.95],aim:[.1,2.1,15.49],lens:46,parent:'gate',links:['inside','entrance','gate']},
  {id:'inside',zh:'窗边',en:'Glazing',title:'室内窗边',full:'Glazing from inside',b:'28',floor:'3F',eye:[1.94,10.965,-42.79],aim:[.1,10.98,-44.33],lens:56,parent:'office',links:['fenestration','office','cassette']},
  {id:'cassette',zh:'天花机',en:'Cassette',title:'嵌入灯与四向天花机',full:'Recessed lighting and air conditioning',b:'28',floor:'2F',eye:[14.22,7.32,-38.36],aim:[14.18,8.36,-40.36],lens:49,parent:'production',links:['linear','lift','production']},
  {id:'linear',zh:'吊灯',en:'Lighting',title:'线性灯具与吊装件',full:'Suspended linear lighting',b:'26',floor:'2F',eye:[19.12,7.52,-5.19],aim:[19.33,8.46,-7.3],lens:48,parent:'sewing',links:['cassette','sewing','hardware']},
];
if(fitoutRelease){
  type Spot = [number,number,number];
  const items:typeof closeups=[];
  function add(key:string,ref:string,id:string,zh:string,en:string,title:string,full:string,parent:string,
      links:string[],eye:Spot,aim:Spot,lens=54){
    const f=fitoutRelease!.floors[key];
    const opening=f.proposal?.find(p=>p.ref===ref);
    const xy=opening?[opening.seg[0],(opening.seg[1]+opening.seg[3])/2]:
      ref==='center'?[f.width/2,f.depth/2]:f.details[ref];
    if(!xy)throw Error('缺少导览构件 '+key+' '+ref);
    const world=([dx,dy,h]:Spot)=>[f.origin[0]+xy[0]+dx,f.level+h,-f.origin[1]-xy[1]-dy];
    const [b,floor]=key.split('-');
    items.push({id,zh,en,title,full,parent,links,b,floor,eye:world(eye),aim:world(aim),lens});
  }
  if(fitoutRelease.floors['26-2F'].proposal?.length){
    const revised=fitoutRelease.floors['26-2F'].scheduled;
    add('26-2F','GC-02','sewingLight','车缝借光','Sewing windows',
      revised?'车缝区 · 3 樘固定观察窗（变更 05 会审）':'车缝区 · 拟增观察窗',
      revised?'Sewing area · three windows (Rev. 05, for review)':'Sewing area · proposed internal windows',
      'sewing',['sewing','demountable','observation'],[-6.94,-3.85,1.93],[0,.21,1.56],58);
  }
  if(fitoutRelease.floors['26-1F'].exposed){
    add('26-1F','center','soffit','注塑原顶','Open soffit','注塑一层 · 明装无吊顶（梁位示意）','Injection area · exposed soffit, indicative beam positions',
      'press',['dustWall','press','bridge'],[-1.8,-17.1,2.2],[1.8,-5.75,4.04],63);
  }
  add('28-2F','J05','observation','洁净观察窗','Flush glazing','双面齐平乙级防火窗 · J05','Flush fire-rated observation window · J05',
    'production',['returnAir','assemblyWall','production'],[-1.46,1.36,1.53],[0,-.14,1.42],63);
  add('28-2F','R04','returnAir','回风柱','Air return','低位回风百叶 · R04','Low-level return grille · R04',
    'production',['observation','assemblyWall','production'],[-1.17,1.46,1.12],[-.16,-.15,.68],66);
  add('26-3F','J05','assemblyWall','岩棉彩钢板','Steel panels','岩棉芯洁净彩钢板与观察窗','Rock wool cleanroom panels and glazing',
    'packing',['returnAir','observation','packing'],[-1.48,2.38,1.54],[0,.18,1.36],60);
  add('26-1F','M1221a','dustWall','注塑隔墙','Injection area','注塑防尘区 · 彩钢板与砌块复合隔墙','Injection area · lined masonry wall',
    'press',['press','inspection','assemblyWall'],[-1.95,-3.48,1.57],[0,-1.3,1.46],62);
  add('28-1F','C2810','inspection','检验窗','Inspection','检验区观察窗 · C2810','Inspection window · C2810',
    'warehouse',['batteryDoor','dustWall','warehouse'],[.8,-2.66,1.56],[-.25,0,1.34],56);
  add('28-1F','M1221b','batteryDoor','电池仓门','Fire doors','电池仓甲级防火门与防静电房单扇门','Battery store and ESD room doors',
    'warehouse',['inspection','hardware','warehouse'],[-2.8,-1.6,1.57],[-.54,1.46,1.24]);
  add('26-2F','demag','demountable','装配式隔墙','Partitions','冲磁房与排废房 · 装配式隔墙','Demountable partitions',
    'sewing',['sewing','assemblyWall','hardware'],[-1.65,-.92,1.52],[0,.15,1.29],64);
  add('28-3F','BL6028','officeGlass','玻璃隔断','Glass wall','实验室落地玻璃隔断 · BL6028','Full height glass partition · BL6028',
    'office',['office','inside','inspection'],[2.02,-2.8,1.53],[0,.02,1.35]);
  closeups.unshift(...items);
}
export function detailsMenu(main:HTMLElement,tr:(zh:string,en:string)=>string,go:(id:string)=>void){
  const menu=document.createElement('select');menu.id='details6';
  const opt=new Option('','');opt.disabled=true;menu.add(opt);
  for(const item of closeups)menu.add(new Option('',item.id));
  onLang(()=>{
    opt.text=tr('建筑细节','Details');menu.setAttribute('aria-label',opt.text);
    closeups.forEach((item,i)=>menu.options[i+1].text=tr(item.zh,item.en));
  });
  menu.onchange=()=>go(menu.value);
  main.prepend(menu);
  const style=document.createElement('style');
  style.textContent=`
    #cinema #details6{color:white;width:122px;cursor:pointer;text-overflow:ellipsis}
    #details6 option{color:#182630;background:#fff}
    @media(max-width:760px){
      #cinema #details6{width:82px}
      #cinema .doc-tools{gap:4px;right:10px}
      #cinema .doc-tools>*{padding:6px 7px;font-size:12px}
    }
    @media(max-width:700px) and (orientation:portrait){
      #cinema #tools5{top:max(57px,calc(env(safe-area-inset-top) + 48px));bottom:auto;left:50%;right:auto;transform:translateX(-50%);flex-direction:row;gap:1px}
      #cinema #tools5 button{padding:9px}
    }
    @media(max-width:552px){
      #cinema .doc-head{display:none}
      #cinema .doc-tools{left:0;right:0;justify-content:center;transform:none;gap:4px;flex-wrap:wrap}
      #cinema #details6{width:81px}
      /* 一行放不下，切换语言的按钮放到第二行右边，和视角按钮并排 */
      #cinema #doc-lang{position:absolute;right:10px;top:calc(max(57px,env(safe-area-inset-top) + 48px) - 11px);min-height:42px;padding:6px 10px}
      #cinema .doc-tools>*{padding:6px;font-size:11px}
    }
  `;
  document.head.append(style);
}
