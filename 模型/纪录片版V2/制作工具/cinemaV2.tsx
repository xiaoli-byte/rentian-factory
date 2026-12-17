import * as THREE from 'three';

// Fixed, seamless daylight sky and sun, equirectangular linear HDR.
// Evaluate the cloud field along each viewing ray, with a perspective horizon.
const hash=(a:number,b:number)=>{
  let n=(Math.imul(a,19990303)^Math.imul(b,57897317))>>>0;
  n=Math.imul(n^(n>>>16),2246822507); n=Math.imul(n^(n>>>13),3266489909);
  return ((n^(n>>>16))>>>0)/4294967296;
};
function noise(x:number,z:number){
  const i=Math.floor(x),j=Math.floor(z);
  let u=x-i,v=z-j;u=u*u*(3-2*u);v=v*v*(3-2*v);
  return (1-v)*((1-u)*hash(i,j)+u*hash(i+1,j))+v*((1-u)*hash(i,j+1)+u*hash(i+1,j+1));
}
export function cinematicSky(){
  const w=1024,h=512,rgb=new Uint16Array(w*h*4);
  const d=new THREE.Vector3(-88,64,41).normalize(), c=new THREE.Color();
  const top=new THREE.Color(0x4a82bb), horizon=new THREE.Color(0xdbe6ef), ground=new THREE.Color(0x606058);
  const clouds=new THREE.Color(0xfff6e7);
  for(let y=0;y<h;y++){
    const theta=(y/h-.5)*Math.PI,up=Math.sin(theta),f=Math.cos(theta);
    for(let x=0;x<w;x++){
      const a=(x/w-.5)*Math.PI*2,X=f*Math.cos(a),Z=f*Math.sin(a),i=(x+y*w)*4;
      const dot=Math.max(0,X*d.x+up*d.y+Z*d.z);
      c.copy(horizon).lerp(up>0?top:ground,Math.min(1,Math.pow(Math.abs(up),.46)*1.2));
      if(up>.002){
        let u=X/(up+.05)*1.9,v=Z/(up+.05)*4.2,n=0,scale=.57;
        for(let k=0;k<5;k++){n+=scale*noise(u,v);const t=u;u=u*1.71-v*1.13;v=t*1.13+v*1.71;scale*=.47}
        c.lerp(clouds,Math.min(.93,Math.max(0,(n-.41)*2.66))*Math.min(1,up*9));
      }
      const l=Math.pow(dot,6)*.34+Math.pow(dot,68)*1.33+Math.pow(dot,9800)*52;
      rgb[i]=THREE.DataUtils.toHalfFloat(c.r+l);
      rgb[i+1]=THREE.DataUtils.toHalfFloat(c.g+l*.85);
      rgb[i+2]=THREE.DataUtils.toHalfFloat(c.b+l*.6);
      rgb[i+3]=THREE.DataUtils.toHalfFloat(1);
    }
  }
  const tex=new THREE.DataTexture(rgb,w,h,THREE.RGBAFormat,THREE.HalfFloatType);
  tex.mapping=THREE.EquirectangularReflectionMapping;tex.minFilter=tex.magFilter=THREE.LinearFilter;tex.needsUpdate=true;
  return tex;
}

// Project a continuous dirt wash and a sky/ground reflection response across
// adjacent exterior panels. Respect the original maps and all material UVs.
function facade(mat:THREE.MeshStandardMaterial,glass:boolean) {
  mat.customProgramCacheKey=()=>glass?'facade-glass-v2':'facade-masonry-v2';
  mat.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec3 facadePoint;\n'+shader.vertexShader.replace(
      '#include <project_vertex>',
      '#include <project_vertex>\nvec4 panelPos=vec4(transformed,1.);\n#ifdef USE_INSTANCING\npanelPos=instanceMatrix*panelPos;\n#endif\nfacadePoint=(modelMatrix*panelPos).xyz;');
    const surface=glass?`
      vec3 ray=normalize(facadePoint-cameraPosition);
      vec3 r=reflect(ray,normalize(vec3(vec4(normal,0.)*viewMatrix)));
      float skyLevel=smoothstep(-.28,.22,r.y);
      float fresnel=pow(1.-clamp(dot(normalize(vViewPosition),normal),0.,1.),3.);
      outgoingLight+=mix(vec3(.049,.054,.049),vec3(.17,.247,.29),skyLevel)*(.38+fresnel);
    `:`
      float alt=max(0.,facadePoint.y);
      vec2 xz=facadePoint.xz;
      float runoff=sin(xz.x*10.2+xz.y*8.3)+cos(xz.y*15.7-xz.x*18.12);
      float tint=.975-.17*exp(-alt*1.12)+.009*runoff;
      tint+=.011*sin(alt*.91+xz.x*.35)*cos(xz.y*.82-alt*.24);
      outgoingLight*=tint;
    `;
    shader.fragmentShader='varying vec3 facadePoint;\n'+shader.fragmentShader.replace(
      '#include <opaque_fragment>',surface+'\n#include <opaque_fragment>');
  };
}
export function finishScene(root:THREE.Object3D,k:string) {
  const seen=new Set<THREE.Material>();
  root.traverse(node=>{
    const m=node as THREE.Mesh;
    if(!m.isMesh || m.userData.en || m.name.startsWith('字_'))return;
    for(const mat of (Array.isArray(m.material)?m.material:[m.material]) as THREE.MeshStandardMaterial[]){
      if(!mat.isMeshStandardMaterial || seen.has(mat))continue;seen.add(mat);
      const n=mat.name;
      if(/LowE玻璃|绿玻璃|邻楼玻璃/.test(n))facade(mat,true);
      if(/真石漆|周边建筑白模|楼梯塔铝板|卷帘门/.test(n))facade(mat,false);
      if(/周边建筑白模/.test(n)){
        mat.color.set(0x98978e);mat.roughness=.82;
      } else if(/沥青/.test(n)){
        mat.color.set(0x535657);mat.roughness=.75;mat.metalness=.03;
      } else if(/邻楼玻璃/.test(n)){
        mat.metalness=.53;mat.roughness=.21;
      } else if(/邻楼檐口/.test(n)){
        mat.color.set(0xacab9f);mat.roughness=.78;
      } else if(/低辐射|LowE玻璃|绿玻璃/.test(n)){
        mat.roughness=.12;mat.metalness=.53;mat.color.set(/绿/.test(n)?0x608582:0x527286);mat.envMapIntensity=1.29;
        mat.opacity=.83;
      } else if(/远景地面/.test(n)) mat.color.set(0x8f9188);
      else if(/外墙|顶棚|涂料|屋面|柱子|装配式岩棉板|彩钢板|地坪/.test(n)){
        mat.color.multiplyScalar(/地坪/.test(n)?.79:.87);
        if(/地坪/.test(n))mat.roughness=.44;
      } else if(/设备|缝纫机头|台面_白|金属压条|柜体/.test(n)){
        mat.color.multiplyScalar(.90);mat.roughness=.34;mat.metalness=.16;
      } else if(/拉丝钢|不锈钢|铝型材/.test(n)){
        mat.roughness=.26;mat.metalness=.73;
      }
      for(const tex of [mat.map,mat.normalMap,mat.roughnessMap,mat.aoMap])if(tex)tex.anisotropy=4;
    }
  })
}

// Screen-space near contact shadows from the original logarithmic depth, without
// a second scene traversal or depth-only material override. The offsets are fixed
// in screen space (no temporal flicker), split across near and broad kernels.
const vtx='varying vec2 screenUV;void main(){screenUV=uv;gl_Position=vec4(position.xy,0.,1.);}';
const frag = `
uniform sampler2D frameColor,frameDepth;
uniform vec2 stepUV,tanHalfFov;
uniform float logScale, keyScale, outdoor;
varying vec2 screenUV;
float linearZ(vec2 u){
  return exp2(textureLod(frameDepth,u,0.).x*logScale)-1.0;
}
vec3 xyz(vec2 uv){return vec3((2.*uv-1.)*tanHalfFov,-1.)*linearZ(uv);}
float rng(vec2 p) {return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
float accessibility(vec3 p) {
  if(-p.z>230.)return 1.;
  vec2 du=vec2(stepUV.x,0.),dv=vec2(0.,stepUV.y);
  vec3 a=xyz(screenUV+du)-p,b=p-xyz(screenUV-du);
  vec3 c=xyz(screenUV+dv)-p,d=p-xyz(screenUV-dv);
  vec3 dx=abs(a.z)<abs(b.z)?a:b,dy=abs(c.z)<abs(d.z)?c:d;
  vec3 n=normalize(cross(dx,dy)+vec3(0.,0.,1.e-10));
  float metresPerPixel=max(.00001,-p.z*2.*stepUV.y*tanHalfFov.y);
  float radius=mix(.46,2.45,outdoor);
  float kernel=clamp(radius/metresPerPixel,5.,52.);
  float bias=max(.0014,.28*metresPerPixel);
  float phi=6.2831853*rng(gl_FragCoord.xy);
  vec2 dir=vec2(cos(phi),sin(phi));
  mat2 rotate=mat2(-.73736888,.6754903,-.6754903,-.73736888);
  float ao=0.;
  for(int i=0;i<14;i++) {
    float t=(float(i)+.5)/14.;
    vec2 uv=screenUV+stepUV*floor(dir*(1.7+kernel*t*t)+.5);
    vec3 q=xyz(uv)-p;
    float len2=dot(q,q)+.0000001;
    float cosv=max(0.,(dot(n,q)-bias)*inversesqrt(len2)-.034);
    ao+=cosv*max(0.,1.-len2/(radius*radius*2.));
    dir=rotate*dir;
  }
  return mix(exp2(-ao*.43),1.,smoothstep(135.,230.,-p.z));
}
void main(){
  vec3 src=texture2D(frameColor,screenUV).rgb;
  vec3 P=xyz(screenUV);
  float contact=accessibility(P);
  vec2 px=stepUV*1.1;
  vec3 blur=(texture2D(frameColor,screenUV+vec2(px.x,0.)).rgb+texture2D(frameColor,screenUV-vec2(px.x,0.)).rgb
     +texture2D(frameColor,screenUV+vec2(0.,px.y)).rgb+texture2D(frameColor,screenUV-vec2(0.,px.y)).rgb)*.25;
  vec3 col=max(src*.93,src+(src-blur)*.05);
  col*=mix(vec3(.96,.99,1.),vec3(1.),contact)*(.075+.925*contact);
  float luma=dot(col,vec3(.2126,.7152,.0722));
  col=mix(vec3(luma),col,.91);
  col*=mix(vec3(.91,.987,1.07),vec3(1.023,1.,.97),smoothstep(.025,.70,luma));
  vec2 diag=stepUV*2.2;
  vec3 glow=(texture2D(frameColor,screenUV+diag).rgb+texture2D(frameColor,screenUV-diag).rgb
      +texture2D(frameColor,screenUV+diag*vec2(1.,-1.)).rgb+texture2D(frameColor,screenUV+diag*vec2(-1.,1.)).rgb)*.25;
  col+=max(blur*.58+glow*.42-.76,vec3(0.))*.072;
  col*=1.-.14*pow(length(screenUV-.5)*1.414,2.4);
  gl_FragColor=vec4(col*keyScale,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  gl_FragColor.rgb+=(rng(gl_FragCoord.xy+vec2(44.,23.))-.5)*.006;
}
`;

export function cinemaV2(scene:THREE.Scene,renderer:THREE.WebGLRenderer,sun:THREE.DirectionalLight){
  const gl=renderer.getContext() as WebGL2RenderingContext;
  const useHDR=renderer.extensions.has('EXT_color_buffer_float') && renderer.extensions.has('OES_texture_float_linear');
  const rt=new THREE.WebGLRenderTarget(2,2,{
    type:useHDR?THREE.HalfFloatType:THREE.UnsignedByteType,
    minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,
    depthTexture:new THREE.DepthTexture(2,2,THREE.UnsignedIntType),
    samples:Math.min(4,renderer.capabilities.maxSamples)
  });
  const uniforms={
    frameColor:{value:rt.texture},frameDepth:{value:rt.depthTexture},stepUV:{value:new THREE.Vector2()},
    tanHalfFov:{value:new THREE.Vector2()},logScale:{value:0},outdoor:{value:1},keyScale:{value:1},
  };
  const pass=new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.ShaderMaterial({
    vertexShader:vtx,fragmentShader:frag,uniforms,depthTest:false,depthWrite:false,toneMapped:true,
  }));
  pass.frustumCulled=false;
  const quad=new THREE.Scene();quad.add(pass);
  const oCam=new THREE.OrthographicCamera(-1,1,1,-1,0.,1.);
  const resolution=new THREE.Vector2();
  let enabled=!(new URLSearchParams(location.search)).has('lite');
  const hemi=scene.children.find(o=>o instanceof THREE.HemisphereLight) as THREE.HemisphereLight;
  const f=new THREE.Fog(0xc4ced5,100,315);
  function view(outdoor:boolean,mode:string){
    if(mode==='plan')return;
    uniforms.outdoor.value=outdoor?1:0;
    scene.environmentIntensity=outdoor?.42:.32;
    scene.backgroundIntensity=1.12;
    sun.intensity=outdoor?3.28:1.02;
    sun.color.set(outdoor?0xffe3bc:0xffefdd);
    hemi.intensity=outdoor?.38:.32;
    renderer.toneMappingExposure=outdoor?1.00:1.17;
    f.near=outdoor?89:64;f.far=outdoor?310:215;scene.fog=f;
  }
  function draw(cam:THREE.Camera,mode:string) {
    if(!enabled || mode==='plan'|| !(cam instanceof THREE.PerspectiveCamera)){
      renderer.render(scene,cam);return;
    }
    renderer.getDrawingBufferSize(resolution);
    const {x:w,y:h}=resolution;
    if(w<2||h<2)return;
    const sizeChange=rt.width!==w || rt.height!==h;
    if(sizeChange)rt.setSize(w,h);
    uniforms.stepUV.value.set(1/w,1/h);
    const t=Math.tan(THREE.MathUtils.degToRad(cam.fov/2));
    uniforms.tanHalfFov.value.set(t*cam.aspect,t);
    uniforms.logScale.value=Math.log2(cam.far+1);
    renderer.setRenderTarget(rt);
    if(sizeChange&&gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE) {
      renderer.setRenderTarget(null);enabled=false;rt.dispose();renderer.render(scene,cam);return;
    }
    renderer.render(scene,cam);
    renderer.setRenderTarget(null);
    renderer.render(quad,oCam);
  }
  return {view,draw}
}

