import * as T from 'three';

// The GLBs share UVs between unrelated walls. Use metres in building space
// so repeated panels do not restart the finish or change its scale.
let micro:T.DataTexture;
function finishNoise(){
  if(micro)return micro;
  const n=512,bytes=new Uint8Array(n*n*4);let seed=71219;
  const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)>>>8)/16777216;
  const bands=[8,32,128,512].map(s=>({s,v:Float32Array.from({length:s*s},rand)}));
  for(let y=0,i=0;y<n;y++)for(let x=0;x<n;x++,i+=4){
    for(const [j,{s,v}] of bands.entries()){
      const a=x*s/n,b=y*s/n,k=Math.floor(a),l=Math.floor(b);
      const tx=a-k,ty=b-l;
      const next=(k+1)%s,down=((l+1)%s)*s;
      bytes[i+j]=255*((1-ty)*(v[l*s+k]*(1-tx)+v[l*s+next]*tx)+ty*(v[down+k]*(1-tx)+v[down+next]*tx));
    }
  }
  micro=new T.DataTexture(bytes,n,n);
  micro.wrapS=micro.wrapT=T.RepeatWrapping;
  micro.magFilter=T.LinearFilter;micro.minFilter=T.LinearMipmapLinearFilter;
  micro.generateMipmaps=true;micro.anisotropy=4;micro.needsUpdate=true;
  return micro;
}
type Finish='paving'|'epoxy'|'steel'|'paint'|'panel'|'column'|'terrazzo'|'roof';
function coat(mat:T.MeshStandardMaterial,kind:Finish){
  const prior=mat.onBeforeCompile,key=mat.customProgramCacheKey();
  mat.customProgramCacheKey=()=>key+'-rt6-'+kind;
  const horizontal=['paving','epoxy','terrazzo','roof'].includes(kind);
  const wall=kind==='panel'||kind==='column',panel=kind==='panel',steel=kind==='steel';
  const detail=horizontal?`
    float pitch=${kind==='terrazzo'?'.80':kind==='paving'?'4.50':kind==='roof'?'1.02':'4.'};
    vec2 div=mod(rtUv+vec2(.017,.009),pitch);
    vec2 edge=min(div,pitch-div);
    float px=max(.0008,length(fwidth(rtUv))*.6);
    float joint=1.-smoothstep(.0004,.0024+px,${kind==='roof'?'edge.x':'min(edge.x,edge.y)'});
    joint*=min(1.,.004/px);
    float speck=dot(rtGrain-vec4(.5),vec4(.075,.044,.045,${kind==='paving'?'.19':'.086'}));
    diffuseColor.rgb*=1.+speck-joint*${kind==='terrazzo'?'.39':'.23'};
    rtRough+=.083*(rtGrain.r-.5)+.054*(rtGrain.b-.5)+joint*.09;
  `:wall?`
    float lift=max(0.,rtPoint.y);
    float baseDirt=exp(-lift*8.);
    diffuseColor.rgb*=.982-.15*baseDirt+dot(vec3(.021,.028,.053),rtGrain.rgb-.5);
    // Coved base, metal top rail and a narrow recessed edge. The colour
    // follows only the wall itself so no baseboard runs across an opening.
    float px=max(.001,fwidth(lift));
    float base=1.-smoothstep(.1-px,.1+px,lift);
    float top=1.-smoothstep(.002,.003+px,abs(lift-.098));
    float seal=1.-smoothstep(.001,.002+px,abs(lift-.105));
    diffuseColor.rgb=mix(diffuseColor.rgb,${panel?'vec3(.225,.254,.26)':'vec3(.185,.204,.21)'}*(.89+.08*rtGrain.r),base);
    diffuseColor.rgb+=top*.16-seal*.089;
    rtRough+=.03*(rtGrain.a-.5)-.14*base;
  `:steel?`
    float h=max(rtPoint.y,0.);
    float roll=sin(rtUv.x*2.17+rtGrain.r*.035);
    diffuseColor.rgb*=1.+.047*roll+.11*(rtGrain.a-.5)-.2*exp(-h*5.);
    rtRough+=.044*(rtGrain.r-.5)+.026*roll;
  `:`
    float rinse=texture2D(rtNoise,rtUv*vec2(.58,.028)).g-.5;
    diffuseColor.rgb*=.997+.054*(rtGrain.g-.5)+.077*(rtGrain.a-.5)+.062*rinse;
    rtRough+=.08*(rtGrain.r-.5);
  `;
  mat.onBeforeCompile=function(shader,renderer){
    prior.call(this,shader,renderer);
    shader.uniforms.rtNoise={value:finishNoise()};
    shader.vertexShader='varying vec3 rtPoint;\n'+shader.vertexShader.replace('#include <project_vertex>',`
      #include <project_vertex>
      vec4 rtWorld=vec4(transformed,1.);
      #ifdef USE_INSTANCING
        rtWorld=instanceMatrix*rtWorld;
      #endif
      rtPoint=rtWorld.xyz;
    `);
    shader.fragmentShader='uniform sampler2D rtNoise; varying vec3 rtPoint;\n'+shader.fragmentShader
      .replace('#include <map_fragment>',`
        #include <map_fragment>
        float rtRough=0.;
        vec2 rtUv=${horizontal?'rtPoint.xz':'vec2(rtPoint.x+rtPoint.z,rtPoint.y)'};
        vec4 rtGrain=texture2D(rtNoise,rtUv*${horizontal?'.47':steel?'1.23':'.81'});
        ${detail}
      `)
      .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor+rtRough,.12,.98);');
  };
  mat.needsUpdate=true;
}

export function surfacesV6(root:T.Object3D,k:string,mats?:Record<string,T.MeshStandardMaterial>){
  const seen=new Set<T.Material>();
  if(mats){
    for(const key of ['floor1','floor2','zone','zoneW','zoneG','zoneR']){
      const m=mats[key];if(!m||seen.has(m))continue;
      seen.add(m);coat(m,'epoxy');
    }
    for(const key of ['door','fireD']){
      const m=mats[key];if(!m||seen.has(m))continue;
      seen.add(m);m.roughness=.4;m.metalness=.25;coat(m,'steel');
    }
  }
  root.traverse(node=>{
    const o=node as T.Mesh;if(!o.isMesh || o.userData.en || /^字_/.test(o.name))return;
    for(const m of (Array.isArray(o.material)?o.material:[o.material]) as T.MeshStandardMaterial[]){
      if(!m.isMeshStandardMaterial||seen.has(m))continue;
      seen.add(m);const name=m.name;
      if(/深灰钢门|钢板门/.test(name)){
        if(/深灰/.test(name))m.color.set(0x56626a);
        m.metalness=.19;m.roughness=.38;m.normalScale.setScalar(.08);coat(m,'steel');
      }else if(/隔墙_|外墙内侧|^柱子$|室内柱/.test(name)){
        m.normalScale.setScalar(/隔墙/.test(name)?.072:.125);
        if(/隔墙/.test(name)){m.roughness=.52;m.metalness=.065;}
        coat(m,/柱/.test(name)?'column':'panel');
      }else if(/地坪_|室内地坪/.test(name)){
        m.normalScale.setScalar(.088);m.roughness=.36;m.metalness=.047;
        coat(m,/走廊|楼梯间|_meeting|_office|_rest/.test(name)?'terrazzo':'epoxy');
      }else if(/真石漆|外墙漆|楼梯塔铝板/.test(name)){
        m.normalScale.multiplyScalar(.6);coat(m,'paint');
      }else if(/屋面防水/.test(name)){
        m.normalScale.setScalar(.12);m.roughness=.81;coat(m,'roof');
      }else if(/翻新_地坪|水泥地|沥青/.test(name)){
        m.roughness=.76;m.normalScale.setScalar(.29);coat(m,'paving');
      }
    }
  });
}
