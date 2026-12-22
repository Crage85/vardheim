// Gaussian splat head: every splat is a soft disk lying on the surface, sorted back-to-front per view. No textures, no lights.
const VS=`
precision highp float; precision highp usampler2D;
uniform usampler2D data; uniform int W; uniform float spread; uniform mat4 modelViewMatrix,projectionMatrix;
in vec3 position; in uint idx; out vec2 q; out vec4 col;
void main(){ int i=int(idx); uvec4 d=texelFetch(data,ivec2(i%W,i/W),0);
 vec3 b=vec3(float(d.x&0xffffu),float(d.x>>16),float(d.y&0xffffu))/65535.*12.-vec3(4,4,1);
 vec3 c=vec3(b.x,b.z,-b.y); uint m=(d.z>>24)&255u; col=vec4(vec3(float(d.z&255u),float((d.z>>8)&255u),float((d.z>>16)&255u))/255.,1.);
 vec4 mv;
 if(m==255u){ q=position.xy*3.; col.a=0.; mv=modelViewMatrix*vec4(c,1.); mv.xy+=position.xy*.5; }
 else { float s=float(m)/2000.; vec3 N=vec3(float((d.y>>16)&255u),0.,float((d.y>>24)&255u))/127.-1.; { vec2 e=N.xz; N=vec3(e,1.-abs(e.x)-abs(e.y)); if(N.z<0.) N.xy=(1.-abs(N.yx))*vec2(N.x>=0.?1.:-1.,N.y>=0.?1.:-1.); N=normalize(vec3(N.x,N.z,-N.y)); }
  vec3 T=normalize(abs(N.y)>.7?cross(vec3(0,0,1),N):cross(vec3(0,1,0),N)), B=cross(N,T);
  q=position.xy*spread; mv=modelViewMatrix*vec4(c+(T*q.x+B*q.y)*s,1.); }
 gl_Position=projectionMatrix*mv; }`;
const FS=`precision highp float; in vec2 q; in vec4 col; out vec4 o; uniform float sigma,peak;
void main(){ float r=dot(q,q);
 if(col.a<.5){ float g=exp(-r*1.1)*.22; o=vec4(col.rgb*g,0.); return; }
 float a=min(1.,peak*exp(-r/(2.*sigma*sigma))); if(a<.03) discard; o=vec4(col.rgb*a,a); }`;
export async function build(THREE,{base}){
 const buf=Uint8Array.from(atob((await (await fetch(base+'splats.json')).json()).b64),c=>c.charCodeAt(0)).buffer, n0=buf.byteLength/12, dv=new DataView(buf), glow=[[-.72,-2.0,5.75],[.72,-2.0,5.75]], n=n0+glow.length;
 const W=1024,H=Math.ceil(n/W),tex=new Uint32Array(W*H*4),pos=new Float32Array(n*3),nor=new Float32Array(n*3);
 const put=(i,x,y,z,r,g,b,m,u,v)=>{tex[i*4]=(x|(y<<16))>>>0;tex[i*4+1]=(z|(u<<16)|(v<<24))>>>0;tex[i*4+2]=(r|(g<<8)|(b<<16)|(m<<24))>>>0;const X=x/65535*12-4,Y=y/65535*12-4,Z=z/65535*12-1;pos[i*3]=X;pos[i*3+1]=Z;pos[i*3+2]=-Y;if(m<255){let a=u/127-1,c=v/127-1,w=1-Math.abs(a)-Math.abs(c);if(w<0){const p=a;a=(1-Math.abs(c))*(p>=0?1:-1);c=(1-Math.abs(p))*(c>=0?1:-1);}const l=Math.hypot(a,c,w);nor[i*3]=a/l;nor[i*3+1]=w/l;nor[i*3+2]=-c/l;}};
 for(let i=0;i<n0;i++){const o=i*12;put(i,dv.getUint16(o,true),dv.getUint16(o+2,true),dv.getUint16(o+4,true),dv.getUint8(o+6),dv.getUint8(o+7),dv.getUint8(o+8),dv.getUint8(o+9),dv.getUint8(o+10),dv.getUint8(o+11));}
 glow.forEach((g,k)=>put(n0+k,...[g[0]+4,g[1]+4,g[2]+1].map(v=>Math.round(v/12*65535)),255,150,50,255,0,0));
 const t=new THREE.DataTexture(tex,W,H,THREE.RGBAIntegerFormat,THREE.UnsignedIntType);t.internalFormat='RGBA32UI';t.needsUpdate=true;
 const g=new THREE.InstancedBufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array([-1,-1,0,1,-1,0,1,1,0,-1,1,0]),3));g.setIndex([0,1,2,0,2,3]);
 const order=new Uint32Array(n),ia=new THREE.InstancedBufferAttribute(order,1);ia.gpuType=THREE.IntType;ia.setUsage(THREE.DynamicDrawUsage);g.setAttribute('idx',ia);g.instanceCount=0;
 g.boundingBox=new THREE.Box3(new THREE.Vector3(-3.35,0,-2.6),new THREE.Vector3(3.35,10,2.55));g.boundingSphere=g.boundingBox.getBoundingSphere(new THREE.Sphere());
 const m=new THREE.RawShaderMaterial({glslVersion:THREE.GLSL3,vertexShader:VS,fragmentShader:FS,uniforms:{data:{value:t},W:{value:W},spread:{value:1.25},sigma:{value:.5},peak:{value:1.7}},transparent:true,depthWrite:false,depthTest:true,side:THREE.DoubleSide,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor});
 const mesh=new THREE.Mesh(g,m);mesh.frustumCulled=false;mesh.customDepthMaterial=new THREE.ShaderMaterial({vertexShader:'void main(){gl_Position=vec4(2.,2.,2.,1.);}',fragmentShader:'void main(){discard;}'});
 const BINS=65536,cnt=new Uint32Array(BINS+1),key=new Uint32Array(n),inv=new THREE.Matrix4(),e=new THREE.Vector3(),dir=new THREE.Vector3(),last=new THREE.Vector4(9e9);
 
 const update=cam=>{ // sort in the head's own space; splats facing away are dropped (the surface is closed)
  mesh.updateWorldMatrix(true,false);inv.copy(mesh.matrixWorld).invert();e.setFromMatrixPosition(cam.matrixWorld).applyMatrix4(inv);cam.getWorldDirection(dir).transformDirection(inv);
  const ortho=!!cam.isOrthographicCamera,now=new THREE.Vector4(e.x+dir.x*50,e.y+dir.y*50,e.z+dir.z*50,ortho?1:0);if(now.equals(last))return;last.copy(now);
  let lo=1e9,hi=-1e9;for(const x of[-3.4,3.4])for(const y of[0,10])for(const z of[-2.7,2.7]){const q=(x-e.x)*dir.x+(y-e.y)*dir.y+(z-e.z)*dir.z;lo=Math.min(lo,q);hi=Math.max(hi,q);}
  const k=(BINS-1)/(hi-lo);cnt.fill(0);
  for(let i=0;i<n;i++){const x=pos[i*3],y=pos[i*3+1],z=pos[i*3+2],a=nor[i*3],bn=nor[i*3+1],c=nor[i*3+2];
   if(i<n0){const f=ortho?-(a*dir.x+bn*dir.y+c*dir.z):a*(e.x-x)+bn*(e.y-y)+c*(e.z-z);if(f<=.02){key[i]=BINS;continue;}}
   let b=((hi-((x-e.x)*dir.x+(y-e.y)*dir.y+(z-e.z)*dir.z))*k)|0;b=b<0?0:b>=BINS?BINS-1:b;key[i]=b;cnt[b+1]++;}
  for(let b=0;b<BINS;b++)cnt[b+1]+=cnt[b];const tot=cnt[BINS];
  for(let i=0;i<n;i++)if(key[i]<BINS)order[cnt[key[i]]++]=i;
  g.instanceCount=tot;ia.needsUpdate=true;};
 mesh.onBeforeRender=(r,s,cam)=>{};
 return{object:mesh,update};
}
