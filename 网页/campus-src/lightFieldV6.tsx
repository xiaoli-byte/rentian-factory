import * as T from 'three';
import { daylightV6 } from './windowsV6';
import type {BorrowedWindow} from './fitoutModel';

// In plan coordinates R is wide LED irradiance, G the near field, B the
// daylight contribution from openings and A the undiffused emitter footprint.
// Pack and cache a 2-D field for each storey instead of hundreds of PointLights.
const size=12;
const cache=new Map<string,T.DataTexture>();
const openings=new Map<string,T.DataTexture>();
const tex=(bytes:Uint8Array<ArrayBuffer>,w:number,h:number)=>{
  const m=new T.DataTexture(bytes,w,h);
  m.magFilter=T.LinearFilter;m.minFilter=T.LinearMipmapLinearFilter;
  m.generateMipmaps=true;m.needsUpdate=true;
  return m;
};
const blank=tex(new Uint8Array(4),1,1);
export const fieldUniforms={
  windowMask:{value:blank},lightPlan:{value:blank},lightBounds:{value:new T.Vector4()},
  ceilingRange:{value:new T.Vector2()},viewToWorld:{value:new T.Matrix4()},
};
type Fixture={x:number;y:number;h:number;w:number;d:number};
export function useField(id='',lamps:Fixture[]=[],x0=0,z0=0,floor=0,height=0,width=0,depth=0,borrowed?:BorrowedWindow[]){
  const u=fieldUniforms;
  u.lightBounds.value.set(x0,z0,width,depth);
  u.ceilingRange.value.set(floor,height);
  if(!id){u.lightPlan.value=u.windowMask.value=blank;return}
  if(!cache.has(id)){
    const w=Math.ceil(width*size),h=Math.ceil(depth*size);
    const bytes=new Uint8Array(w*h*4);
    function stamp(x:number,y:number,r:number,fn:(i:number,a:number,b:number)=>void){
      const l=Math.max(0,Math.floor((x-r)*w/width)),t=Math.max(0,Math.floor((y-r)*h/depth));
      const e=Math.min(w,Math.ceil((x+r)*w/width)),s=Math.min(h,Math.ceil((y+r)*h/depth));
      for(let j=t;j<s;j++)for(let k=l;k<e;k++)fn((j*w+k)*4,(k+.5)*width/w-x,(j+.5)*depth/h-y);
    }
    for(const source of lamps){
      const {x,y,w:a,d:b}=source,rad=Math.max(1.4,source.h*.55);
      stamp(x,y,rad*2.45,(i,dx,dy)=>{
        const q=dx*dx+dy*dy;
        const R=Math.max(0,Math.abs(dx)-a*.47),S=Math.max(0,Math.abs(dy)-b*.47);
        bytes[i]=Math.min(255,bytes[i]+Math.round(114*Math.exp(-q/(rad*rad))));
        bytes[i+1]=Math.min(255,bytes[i+1]+Math.round(210*Math.exp(-(R*R+S*S)*1.6)));
        bytes[i+3]=Math.max(bytes[i+3],255*Math.exp(-54*(R*R+S*S)));
      });
    }
    for(const [x,y,span,base,top,nx,ny] of daylightV6[id]||[]){
      const aperture=Math.min(1.1,Math.max(.25,(top-base)*.59));
      stamp(x,y,Math.min(17,span*.5+8),(i,dx,dy)=>{
        const inset=-dx*nx-dy*ny;
        if(inset<-.25)return;
        const side=Math.max(0,Math.abs(dx*ny-dy*nx)-span*.5);
        const b=aperture*Math.exp(-Math.max(0,inset)*.393-side*side/(.32+inset*inset*.33));
        bytes[i+2]=Math.min(255,Math.max(bytes[i+2],Math.round(b*255)));
      });
    }
    // 仅按内外窗水平、竖向视角的交集估算漫射借光。两方案灯位和曝光一致，不作照度计算。
    for(const q of borrowed||[]){
      const [x,a,,b]=q.seg, [xe,ye,width,base,top]=q.external;
      const mid=(a+b)*.5;
      stamp(x,mid,10,(i,dx,dy)=>{
        if(dx>=0)return;
        const inside=Math.max(.01,-dx),outside=xe-x-dx,y=mid+dy,z=1.22;
        const field=(l:number,r:number,lo:number,hi:number)=>Math.max(0,
          Math.atan(Math.min(r/inside,hi/outside))-Math.atan(Math.max(l/inside,lo/outside)));
        const span=field(a+.05-y,b-.05-y,ye-width/2-y,ye+width/2-y);
        const rise=field(q.sill+.05-z,q.top-.05-z,base-z,top-z);
        bytes[i+2]=Math.min(255,bytes[i+2]+Math.round(255*span*rise*.85));
      });
    }
    // Project the west elevation along the sun vector. The horizontal
    // transom follows the upper-storey frame, with a soft penumbra.
    const sw=1536,sh=144,facade=new Uint8Array(sw*sh*4);
    for(const [x,y,span,base,top,nx] of daylightV6[id]||[]){
      if(x>.72 || Math.abs(nx)<.99)continue;
      const left=y-span/2,right=y+span/2;
      const start=Math.max(0,Math.floor(left*sw/depth));
      const end=Math.min(sw,Math.ceil(right*sw/depth));
      for(let i=start;i<end;i++)for(let j=0;j<sh;j++){
        const a=(i+.5)*depth/sw,z=(j+.5)*height/sh;
        if(a<left+.05||a>right-.05||z<base+.06||z>top-.06)continue;
        let transmission=Math.min(1,Math.abs(z-(base+.69*(top-base)))*18);
        const pitch=span/Math.max(1,Math.round(span/1.18));
        transmission*=Math.min(1,Math.abs((a-left)/pitch-Math.round((a-left)/pitch))*16);
        facade[4*(i+j*sw)]=255*transmission;
      }
    }
    openings.set(id,tex(facade,sw,sh));
    cache.set(id,tex(bytes,w,h));
  }
  u.lightPlan.value=cache.get(id)!;
  u.windowMask.value=openings.get(id)!;
}

// Reconstruct world position with the camera used to render this depth buffer.
// The emitter projection provides a soft, view-dependent sheen on level floors.
export const fieldGLSL=`
uniform sampler2D lightPlan,windowMask;
uniform mat4 viewToWorld;
uniform vec4 lightBounds;
uniform vec2 ceilingRange;
vec2 lightUV(vec3 w){
  return (w.xz-lightBounds.xy)*vec2(1.,-1.)/max(lightBounds.zw,vec2(.01));
}
vec3 illuminate(vec3 src,vec3 p,vec3 normal,float ao){
  vec3 pt=(viewToWorld*vec4(p,1.)).xyz;
  vec2 uv=lightUV(pt);
  float h=pt.y-ceilingRange.x,H=ceilingRange.y;
  if(h<-.09 || h>H+.09 || any(lessThan(uv,vec2(-.001))) || any(greaterThan(uv,vec2(1.001))))return src;
  vec3 N=normalize(mat3(viewToWorld)*normal);
  vec3 field=textureLod(lightPlan,uv,0.).rgb;
  float t=clamp(h/H,0.,1.);
  float ceiling=smoothstep(.85,.99,t);
  float wall=1.-abs(N.y);
  float pool=field.r*(1.-.40*t)+field.g*(.32+.65*t);
  float base=mix(.79,.64,t)+.17*ceiling;
  float response=.42+.28*N.y+.24*wall+.11*t;
  float shadow=1.-wall*(.28*exp(-h*6.8)+.20*exp((h-H)*10.));
  vec3 light=vec3(base)+vec3(.99,1.025,1.055)*pool*response;
  light+=field.b*vec3(.58,.76,1.02)*(.97-.13*t);
  float dx=pt.x-lightBounds.x-.11;
  if(dx>.08 && dx<5.8 && field.b>.04){
    vec2 hit=vec2(uv.y-.466*dx/lightBounds.w,(h+.727*dx)/H);
    float sun=textureLod(windowMask,hit,.7+dx*.33).r;
    float visible=max(0.,dot(N,normalize(vec3(-88.,64.,41.))));
    light+=vec3(1.36,1.17,.88)*sun*visible*smoothstep(.1,.45,dx)*smoothstep(.045,.35,field.b)*ao;
  }
  // Emissive diffusers and display pixels keep their calibrated brightness.
  vec3 col=src*mix(light*shadow,vec3(1.),smoothstep(.78,2.,max(max(src.r,src.g),src.b)));
  if(h<.09 && N.y>.96){
    vec3 ray=normalize(mat3(viewToWorld)*p);
    vec3 spec=reflect(ray,vec3(0.,1.,0.));
    float lengthToLight=(H-h)/max(spec.y,.09);
    vec2 reflection=lightUV(pt+lengthToLight*spec);
    vec2 edge=min(reflection,1.-reflection);
    float valid=smoothstep(0.,.02,min(edge.x,edge.y));
    vec4 gloss=textureLod(lightPlan,reflection,clamp(1.1+lengthToLight*.24,1.3,4.4));
    float coat=.026+.13*pow(1.-clamp(-ray.y,0.,1.),3.);
    col+=vec3(.9,.963,1.)*valid*coat*(gloss.a*1.12+gloss.g*.21)*ao;
  }
  return col;
}
`;
