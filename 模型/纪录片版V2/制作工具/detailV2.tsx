import * as THREE from 'three';

// Local metres, (east,north,height). Visual dressing only; the source meshes,
// routing geometry, equipment counts and the linked production model stay intact.
type Shape = 'matte'|'alloy'|'thread';
type Top = {x:number; y:number; h:number; w:number; d:number; family:string};
const cuboid = new THREE.BoxGeometry(1,1,1);
const finishes = {
  matte: new THREE.MeshStandardMaterial({roughness:.69,metalness:.025}),
  alloy: new THREE.MeshStandardMaterial({roughness:.32,metalness:.56}),
  thread: new THREE.MeshStandardMaterial({roughness:.86}),
};
const cone = new THREE.CylinderGeometry(.40,.50,1,14);
const graphite=0x25343a, steel=0x9aa6ab, paper=0xeeeae0;

// Each horizontal face of the unmodified GLBs has two triangles. Work from its
// local extents instead of assuming any particular line spacing or room grid.
function collect(root:THREE.Object3D) {
  const found:Top[]=[], ids=new Set<string>();
  const a=new THREE.Vector3(), b=a.clone(), c=a.clone(), matrix=new THREE.Matrix4();
  root.updateWorldMatrix(true,true);
  const inv=root.matrixWorld.clone().invert();
  root.traverse(o=>{
    const mesh=o as THREE.Mesh;
    if(!mesh.isMesh || Array.isArray(mesh.material)||mesh.userData.industrialDetail) return;
    const family=mesh.material.name;
    if(!/^(防静电台垫|台面_白|流水线皮带)/.test(family)) return;
    const {index,attributes:{position}}=mesh.geometry;
    if(!position)return;
    matrix.multiplyMatrices(inv,mesh.matrixWorld);
    const at=(v:THREE.Vector3,i:number)=>v.fromBufferAttribute(position,index?index.getX(i):i).applyMatrix4(matrix);
    for(let i=0;i+2<(index?.count??position.count);i+=3) {
      at(a,i); at(b,i+1); at(c,i+2);
      const h=a.y;
      if(h<.744||h>.813||Math.abs(h-b.y)>.0002||Math.abs(h-c.y)>.0002) continue;
      const x0=Math.min(a.x,b.x,c.x),x1=Math.max(a.x,b.x,c.x);
      const y0=-Math.max(a.z,b.z,c.z),y1=-Math.min(a.z,b.z,c.z);
      const w=x1-x0,d=y1-y0;
      if(w<.42||d<.42||Math.abs((b.z-a.z)*(c.x-a.x)-(b.x-a.x)*(c.z-a.z)-w*d)>.0001)continue;
      const key=[x0,x1,y0,y1,h].map(q=>Math.round(q*1000)).join('/');
      if(ids.has(key))continue;
      ids.add(key);found.push({x:(x0+x1)/2,y:(y0+y1)/2,w,d,h,family});
    }
  });
  return found;
}

// Presentation screen and acoustic slats use the north face of the 28-3F
// meeting room. The screen shows a neutral title rather than live plant data.
function monitor(layer:THREE.Group) {
  const canvas=document.createElement('canvas');
  canvas.width=1024;canvas.height=576;
  const g=canvas.getContext('2d');if(!g)return;
  const shade=g.createLinearGradient(0,0,920,580);
  shade.addColorStop(0,'#13212c');shade.addColorStop(1,'#14455a');
  g.fillStyle=shade;g.fillRect(0,0,1024,576);
  for(let i=0;i<23;i++){
    g.beginPath();g.moveTo(346+i*19,612);
    g.bezierCurveTo(684+i*6,535,450+i*17,85+i*12,1019+i*12,8+i*10);
    g.strokeStyle='rgba(109,208,220,.46)';g.lineWidth=2;g.stroke();
  }
  g.fillStyle='#f3c477';g.fillRect(80,158,62,7);
  g.fillStyle='#e9f3fa';g.font='600 86px "Microsoft YaHei","PingFang SC",sans-serif';g.fillText('稔田厂区',75,275);
  g.font='32px Arial,sans-serif';g.fillText('RENTIAN  /  28  ·  3F',80,344);
  const image=new THREE.CanvasTexture(canvas);image.colorSpace=THREE.SRGBColorSpace;image.anisotropy=4;
  const mat=new THREE.MeshStandardMaterial({map:image,emissiveMap:image,emissive:0xffffff,emissiveIntensity:.44,roughness:.22});
  const screen=new THREE.Mesh(new THREE.PlaneGeometry(1.92,1.08),mat);
  screen.position.set(10.56,1.605,-15.567);
  screen.name='装修_会议显示屏';screen.userData.industrialDetail=true;layer.add(screen);
}

export function microDetail(root:THREE.Object3D,k:string) {
  if(root.userData.microDetailV2!==undefined || !/^(26|28)-[23]F$/.test(k)) return;
  const layer=new THREE.Group();layer.name='装修_摄影陈设_'+k;
  const rows=new Map<Shape,Array<[THREE.Matrix4,number]>>();
  const add=(x:number,y:number,h:number,w:number,d:number,t:number,col:number,kind:Shape='matte',angle=0)=>{
    if(!rows.has(kind))rows.set(kind,[]);
    const m=new THREE.Matrix4().makeRotationY(angle).scale(new THREE.Vector3(w,t,d)).setPosition(x,h,-y);
    rows.get(kind)!.push([m,col]);
  };
  const tops=collect(root);
  const threadColors=[0x315778,0x627e89,0xe5dcca,0x8e4342,0x264456];
  for(const {x,y,h,w,d,family} of tops){
    const seed=Math.abs(Math.round(x*137+y*373));
    if(family.startsWith('防静电')&&d>2&&Math.abs(w-.46)<.003) {
      // Low ESD component trays and PCB carriers only on the work mats,
      // leaving the central strip of moving conveyor clear.
      for(let j=0;j<Math.floor(d/2.75);j++) {
        if((seed+j)%4===0&&d>4)continue;
        const a=x+(seed%2?.032:-.032),b=y-d*.5+1.02+j*2.75;
        const col=(j+seed)%3===0?0x516672:0x29557a;
        add(a,b,h+.008,.226,.297,.016,col);
        for(const s of [-1,1]){
          add(a+s*.107,b,h+.033,.012,.297,.046,col);
          add(a,b+s*.142,h+.033,.206,.012,.046,col);
        }
        add(a,b,h+.031,.2,.01,.034,col);
        for(const s of [-1,1]){
          add(a,b+s*.069,h+.023,.16,.092,.014,s===1?0x336b63:0xc8c5bd);
          add(a+.024,b+s*.069,h+.038,.068,.045,.017,graphite);
          add(a-.055,b+s*.069,h+.04,.018,.082,.02,steel,'alloy');
        }
        if((seed+j)%2===1){
          add(a,b+.36,h+.003,.172,.229,.006,0xc6d3d0);
          add(a,b+.36,h+.0068,.151,.209,.002,paper);
          add(a,b+.456,h+.011,.082,.018,.007,steel,'alloy');
          add(a+.115,b+.36,h+.006,.012,.148,.012,0x2c445f,'matte',.07);
        }
      }
    }else if(k==='26-2F'&&family==='台面_白'&&Math.abs(h-.76)<.003&&Math.abs(d-.55)<.003&&w>=.99){
      // Stacks of pre-cut cloth and pairs of cones clear the machine head.
      const a=x+w*.5-.158,b=y-.083, tone=threadColors[seed%threadColors.length];
      for(let i=0;i<4;i++){
        add(a+i*.002,b+i*.003,h+.006+i*.012,.223,.235,.012,i===2?0xadc0c1:tone,'matte',(i-1)*.018);
        add(a+i*.002,b-.109+i*.003,h+.012+i*.012,.218,.003,.0015,0x8c9ca4);
      }
      for(const s of [-1,1]){
        const xx=a+s*.051,yy=y+.154;
        add(xx,yy,h+.006,.072,.072,.012,graphite,'thread');
        add(xx,yy,h+.073,.063,.063,.124,s===1?tone:paper,'thread');
        add(xx,yy,h+.143,.024,.024,.016,0xc5baa4,'thread');
      }
    }else if(family==='流水线皮带'&&Math.abs(h-.81)<.002&&Math.abs(w-.6)<.002&&d>=3){
      // Sealed cartons on the unobstructed sections of the packing belts.
      const count=d>5?2:1;
      for(let j=0;j<count;j++){
        const a=x+(j===0?.015:-.023),b=y+(count===1?0:(j-.5)*d*.43),hh=.208+(seed%3)*.019;
        add(a,b,h+hh/2,.352,.39,hh,seed%2?0xbf9263:0xb98e60);
        add(a,b,h+hh+.001,.053,.391,.002,0xd6ab77);
        for(const s of [-1,1]){
          add(a,b+.1958*s,h+hh-.032,.053,.0016,.064,0xd6ab77);
          add(a+s*.1768,b+.048,h+hh*.57,.002,.147,.088,paper);
          add(a+s*.178,b+.048,h+hh*.63,.001,.105,.022,graphite);
        }
        add(a+.086,b-.086,h+hh+.001,.092,.125,.002,paper);
        for(let i=0;i<13;i++) add(a+.061+.004*i,b-.064,h+hh+.0028,i%3===0?.0028:.0013,.038,.001,graphite);
      }
    }else if(k==='28-3F'&&family==='台面_白'&&Math.abs(w-1.103)<.003&&Math.abs(d-3.798)<.003){
      add(10.56,15.684,1.48,3.55,.027,2.96,0x38322e);
      for(let i=0;i<53;i++)add(8.829+i*.06655,15.654,1.486,.055,.032,2.94,
        [0x946f51,0x966e4c,0x967456,0x8f6a49,0x9c7756][i%5]);
      add(10.56,15.606,1.605,1.978,.073,1.138,graphite);
      add(10.56,15.585,.934,1.04,.087,.064,0x1b2328);
      add(10.56,15.568,2.202,.169,.082,.05,graphite);
      add(10.56,15.523,2.202,.045,.009,.038,0x080e12);
      add(12.36,11.5,.052,.018,8.32,.104,0x636b70,'alloy');
      for(let i=0;i<7;i++)add(12.365,7.84+i*1.14,1.54,.009,.009,2.86,0x989c9a);
      monitor(layer);
    }
  }
  let count=0;
  const color=new THREE.Color();
  for(const [kind,parts] of rows){
    const mesh=new THREE.InstancedMesh(kind==='thread'?cone:cuboid,finishes[kind],parts.length);
    mesh.name='装修_实景陈设_'+kind;mesh.userData.industrialDetail=true;
    mesh.castShadow=mesh.receiveShadow=true;
    parts.forEach(([matrix,col],i)=>{mesh.setMatrixAt(i,matrix);mesh.setColorAt(i,color.setHex(col));});
    mesh.computeBoundingSphere();count+=parts.length;layer.add(mesh);
  }
  if(count)root.add(layer);
  root.userData.microDetailV2=count;
}
