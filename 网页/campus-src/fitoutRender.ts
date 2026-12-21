import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { fieldGLSL, fieldUniforms, useField } from './lightFieldV6';
import { daylightV6 } from './windowsV6';
import type { FitoutFloor } from './fitoutModel';

export function studio(stage: HTMLElement) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  const gl = renderer.getContext();
  const high = !!gl.getExtension('EXT_color_buffer_float');
  stage.prepend(renderer.domElement);
  const camera = new THREE.PerspectiveCamera(55, 1, 0.045, 175);
  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  scene.environment = pmrem.fromScene(room, 0.04).texture;
  room.dispose();
  pmrem.dispose();
  scene.environmentIntensity = 0.42;
  scene.background = new THREE.Color(0xdde6e7);
  const sky = new THREE.HemisphereLight(0xf2f7ff, 0xe3e3d9, 1.38);
  const key = new THREE.DirectionalLight(0xfff5e4, 1.26);
  key.position.set(-28, 45, 19);
  const fill = new THREE.DirectionalLight(0xe4f8ff, 0.45);
  fill.position.set(20, 12, -15);
  scene.add(sky, key, fill, key.target);
  const floor = new Reflector(new THREE.PlaneGeometry(1, 1), {
    textureWidth: 640,
    textureHeight: 384,
    multisample: 0,
    clipBias: 0.0004,
  });
  floor.rotation.x = -Math.PI / 2;
  floor.renderOrder = 1;
  const mirror = floor.material as THREE.ShaderMaterial;
  mirror.transparent = true;
  mirror.depthWrite = false;
  const img = floor.getRenderTarget().texture;
  img.generateMipmaps = true;
  img.minFilter = THREE.LinearMipmapLinearFilter;
  mirror.vertexShader =
    'varying vec3 worldPos;\n' +
    mirror.vertexShader
      .replace('#include <begin_vertex>', '')
      .replace('vUv = textureMatrix', 'worldPos=(modelMatrix*vec4(position,1.)).xyz; vUv = textureMatrix');
  mirror.fragmentShader = `
    uniform sampler2D tDiffuse;
    varying vec4 vUv;
    varying vec3 worldPos;
    void main(){
      vec3 ray=normalize(cameraPosition-worldPos);
      float fresnel=pow(1.-max(.0,ray.y),3.);
      vec2 at=vUv.xy/vUv.w;
      vec3 reflected=textureLod(tDiffuse,at,mix(2.25,1.0,fresnel)).rgb;
      gl_FragColor=vec4(reflected,.09+.25*fresnel);
    }`;
  scene.add(floor);
  function setup(id: string, data: FitoutFloor,proposed=true) {
    if(data.proposal?.length)id+=proposed?'-windows':'-original';
    const { width, depth, slab, lamps, daylight } = data;
    floor.scale.set(width - 0.4, depth - 0.4, 1);
    floor.position.set(width / 2, 0.0005, -depth / 2);
    daylightV6[id] = daylight;
    const height = lamps.map((l) => l[5]).sort((a, b) => a - b)[Math.floor(lamps.length / 2)] || slab;
    useField(
      id,
      lamps.map(([x, y, w, d, , h]) => ({ x, y, w, d, h })),
      0,
      0,
      0,
      height,
      width,
      depth,
      proposed?data.proposal:undefined,
    );
    key.target.position.set(width / 2, 0, -depth / 2);
    key.position.copy(key.target.position).add(new THREE.Vector3(-20, 42, 14));
  }
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 0.93;
  const rt = new THREE.WebGLRenderTarget(1, 1, {
    type: high ? THREE.HalfFloatType : THREE.UnsignedByteType,
    depthBuffer: true,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    depthTexture: new THREE.DepthTexture(1, 1, THREE.UnsignedIntType),
    samples: Math.min(4, renderer.capabilities.maxSamples),
  });
  // 以真实米制距离采样屏幕空间遮蔽，强调齐平密封条、百叶、交接阴角和踢脚。
  const uniforms = {
    ...fieldUniforms,
    detail: { value: 1 },
    frame: { value: rt.texture },
    depth: { value: rt.depthTexture },
    invProjection: { value: camera.projectionMatrixInverse },
    px: { value: new THREE.Vector2() },
    f: { value: 1 },
    radius: { value: 0.43 },
    strength: { value: 1.5 },
  };
  const pass = new FullScreenQuad(
    new THREE.ShaderMaterial({
      uniforms,
      depthWrite: false,
      depthTest: false,
      vertexShader: `varying vec2 tex;
      void main(){tex=uv;gl_Position=vec4(position.xy,0.,1.);}`,
      fragmentShader: `varying vec2 tex;
    ${fieldGLSL}
    uniform float detail;
    uniform sampler2D frame,depth;
    uniform mat4 invProjection;
    uniform float f,radius,strength;
    uniform vec2 px;
    vec3 pos(vec2 uv){
      vec4 v=invProjection*vec4(vec3(uv,texture2D(depth,uv).x)*2.-1.,1.);
      return v.xyz/v.w;
    }
    vec3 shortest(vec3 a,vec3 b){return dot(a,a)<dot(b,b)?a:b;}
    void main(){
      vec3 base=texture2D(frame,tex).rgb;
      vec3 p=pos(tex);
      if(p.z > -150.){
        vec2 x=vec2(px.x,0.), y=vec2(0.,px.y);
        vec3 dx=shortest(pos(tex+x)-p,p-pos(tex-x));
        vec3 dy=shortest(pos(tex+y)-p,p-pos(tex-y));
        vec3 n=normalize(cross(dx,dy));
        float ph=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.283185;
        vec2 ray=vec2(cos(ph),sin(ph));
        float ao=0.;
        float span=clamp(-f*radius/p.z,6.,96.);
        for(int i=0;i<26;i++){
          float k=(float(i)+.8)/26.;
          vec2 at=tex+floor(ray*(1.+k*k*span)+.5)*px;
          vec3 q=pos(at)-p;
          float dist=length(q);
          float dotN=max(0.,dot(n,q)/(dist+.0001)-.08);
          ao+=dotN*(1.-smoothstep(.0,radius,dist))*step(.001,dist);
          ray=mat2(-.73737,.67549,-.67549,-.73737)*ray;
        }
        float contact=max(.28,1.-strength*ao/26.);
        base*=contact;
        if(detail>.5)base=illuminate(base,p,n,contact);
      }else{
        base*=mix(.86,1.13,tex.y);
      }
      gl_FragColor=vec4(base,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
    }),
  );
  function resize() {
    const w = stage.clientWidth,
      h = stage.clientHeight;
    const scale = Math.min(devicePixelRatio, 2, Math.sqrt(3400000 / (w * h)));
    renderer.setPixelRatio(scale);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    rt.setSize(size.x, size.y);
    uniforms.px.value.set(1 / size.x, 1 / size.y);
  }
  function draw(isolated = false) {
    const overview = camera.position.y > 7;
    sky.intensity = overview ? 1.25 : 1.21;
    key.intensity = overview ? 1.35 : 0.9;
    camera.near = overview ? Math.min(6, camera.position.y * 0.08) : 0.045;
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    floor.visible = !isolated && !overview && high && camera.position.y > 0.1;
    uniforms.detail.value = overview ? 0 : 1;
    fieldUniforms.viewToWorld.value.copy(camera.matrixWorld);
    uniforms.radius.value = overview ? 1.35 : 0.42;
    uniforms.strength.value = overview ? 2.4 : 2.35;
    uniforms.f.value = (rt.height * camera.projectionMatrix.elements[5]) / 2;
    renderer.setRenderTarget(rt);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    pass.render(renderer);
  }
  resize();
  return { renderer, camera, scene, resize, draw, setup };
}

/** 不改变图纸材质代号。按世界坐标给涂层与金属添加细微粗糙度变化，不在环氧上画砖缝。 */
export function grain(root: THREE.Object3D) {
  const done = new Set<THREE.Material>();
  root.traverse((o) => {
    if (!(o instanceof THREE.Mesh)) return;
    const m = o.material as THREE.MeshStandardMaterial;
    if (!m.isMeshStandardMaterial || !m.userData.finish || done.has(m)) return;
    done.add(m);
    const code = m.userData.finish;
    if (['pane', 'glass', 'fireA', 'fireB', 'tempered', 'screen'].includes(code)) {
      m.envMapIntensity = 2.45;
      m.onBeforeCompile = (shader) => {
        shader.fragmentShader = shader.fragmentShader.replace(
          '#include <opaque_fragment>',
          `
          float grazing=pow(1.-abs(dot(normalize(vViewPosition),normal)),3.);
          diffuseColor.a=min(.70,diffuseColor.a+.32*grazing);
          outgoingLight+=vec3(.32,.44,.53)*grazing;
          #include <opaque_fragment>`,
        );
      };
      return;
    }
    if (code === 'light' || code === 'exit') return;
    const coarse = /^(block|plaster|concrete|masonry|column|inorganic|firewall|grout|wool)$/.test(code);
    const floor = /^(pu|puClean|dust|esd|paintFloor|paintFloorClean|aggregate|tile|step)$/.test(code);
    if (floor) m.envMapIntensity = 0.5;
    const scale = coarse ? 0.056 : floor ? 0.033 : 0.014;
    m.customProgramCacheKey = () => 'fitout-grain-' + scale;
    m.onBeforeCompile = (shader) => {
      shader.vertexShader =
        'varying vec3 rtPos;\n' +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          '#include <begin_vertex>\nrtPos=(modelMatrix*vec4(position,1.)).xyz;',
        );
      shader.fragmentShader =
        `varying vec3 rtPos;
        float rtRandom(vec3 p){p=fract(p*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
        float rtFine(vec3 p){
          vec3 i=floor(p),q=fract(p);q=q*q*(3.-2.*q);
          vec2 v=vec2(1.,0.);
          return mix(mix(mix(rtRandom(i),rtRandom(i+v.xyy),q.x),mix(rtRandom(i+v.yxy),rtRandom(i+v.xxy),q.x),q.y),
             mix(mix(rtRandom(i+v.yyx),rtRandom(i+v.xyx),q.x),mix(rtRandom(i+v.yxx),rtRandom(i+v.xxx),q.x),q.y),q.z);
        }\n` +
        shader.fragmentShader.replace(
          '#include <roughnessmap_fragment>',
          `
        #include <roughnessmap_fragment>
        float fade=1.-smoothstep(.004,.035,length(fwidth(rtPos)));
        float grit=(rtFine(rtPos*128.)-.5)*fade*.85+(rtFine(rtPos*3.)-.5)*.35;
        diffuseColor.rgb*=1.+grit*${scale};
        roughnessFactor=clamp(roughnessFactor+grit*.07,.04,1.);
        `,
        );
    };
  });
}
