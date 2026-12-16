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
export function detailsMenu(main:HTMLElement,tr:(zh:string,en:string)=>string,go:(id:string)=>void){
  const menu=document.createElement('select');menu.id='details6';
  const title=tr('建筑细节','Details');menu.setAttribute('aria-label',title);
  const opt=new Option(title,'');opt.disabled=true;menu.add(opt);
  for(const item of closeups)menu.add(new Option(tr(item.zh,item.en),item.id));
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
      #cinema .doc-tools>*{padding:6px;font-size:11px}
    }
  `;
  document.head.append(style);
}
