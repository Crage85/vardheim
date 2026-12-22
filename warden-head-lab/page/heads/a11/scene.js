// Flat, camera-facing card. Each pixel picks from the pictures nearest the viewing angle, shifted by their rough depth cards.
const V=`varying vec3 vP; void main(){ vP=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`;
const F=`precision highp float; varying vec3 vP;
uniform sampler2D cU,cF,cS,cB,dF,dS,dB; uniform vec3 eye,dir; uniform float ortho; uniform vec4 act; uniform vec2 px; uniform mat4 vpm;
// view ids: 0 front, 1 left, 2 back, 3 right. local space: Y up, +Z face
vec3 toV(int k,vec3 p){ return k==0?vec3(p.x,p.y,p.z):k==1?vec3(-p.z,p.y,p.x):k==2?vec3(-p.x,p.y,-p.z):vec3(-p.z,p.y,-p.x); }
vec2 uvOf(vec3 q){ return vec2((q.x+3.45)/6.9,(q.y+.15)/10.3); }
vec3 dep(int k,vec2 u){ if(any(lessThan(u,vec2(0.)))||any(greaterThan(u,vec2(1.)))) return vec3(-9.,-9.,0.); vec3 t=k==0?textureLod(dF,u,0.).rgb:k==2?textureLod(dB,u,0.).rgb:textureLod(dS,u,0.).rgb; return vec3(t.r*8.-4.,t.g*8.-4.,t.b); }
bool inK(int k,vec3 p){ vec3 q=toV(k,p),d=dep(k,uvOf(q)); return d.z>.06&&q.z<=d.x+.004&&q.z>=d.y; }
bool mk(int k,vec3 p){ return dep(k,uvOf(toV(k,p))).z>.06; }
bool inside(vec3 p){ if((act.x>0.&&!mk(0,p))||(act.y>0.&&!mk(1,p))||(act.z>0.&&!mk(2,p))||(act.w>0.&&!mk(3,p))) return false;
  return (act.x>0.&&inK(0,p))||(act.y>0.&&inK(1,p))||(act.z>0.&&inK(2,p))||(act.w>0.&&inK(3,p)); }
vec3 colr(int k,vec2 u,vec2 gx,vec2 gy){ return k==0?textureGrad(cF,u,gx,gy).rgb:k==2?textureGrad(cB,u,gx,gy).rgb:textureGrad(cS,u,gx,gy).rgb; }
vec4 trace(vec3 o,vec3 r,out vec3 hit){
  vec3 a=(vec3(-3.4,0.,-2.7)-o)/r,b=(vec3(3.4,10.05,2.7)-o)/r,mn=min(a,b),mx=max(a,b); float t0=max(max(mn.x,mn.y),mn.z),t1=min(min(mx.x,mx.y),mx.z);
  hit=vec3(0.); if(t1<=t0) return vec4(0.); float s=.06,t=t0; bool h=false; for(int i=0;i<170;i++){ if(t>t1) break; if(inside(o+r*t)){h=true;break;} t+=s; }
  if(!h) return vec4(0.); float lo=t-s,hi=t; for(int i=0;i<7;i++){ float m=.5*(lo+hi); if(inside(o+r*m)) hi=m; else lo=m; } vec3 p=o+r*hi; hit=p;
  vec3 c=vec3(0.); float w=0.; float foot=length(px);
  for(int k=0;k<4;k++){ float A=k==0?act.x:k==1?act.y:k==2?act.z:act.w; if(A<=0.) continue; vec3 q=toV(k,p); if(k==1||k==3) q.z=abs(q.z); vec2 u=uvOf(q); vec3 d=dep(k,u); if(d.z<.06) continue; bool un=(k==1||k==3)&&q.z<d.x-.3&&p.y>6.35&&abs(p.x)<1.75;
    float e=un?1.:(q.z-d.x)/.09; float g=d.z*(A+.15); float ww=pow(g,10.)*pow(1.+e*e,-3.)+1e-12; vec2 f=vec2(foot/6.9,foot/10.3); c+=ww*(un?textureGrad(cU,u,vec2(f.x,0.),vec2(0.,f.y)).rgb:colr(k,u,vec2(f.x,0.),vec2(0.,f.y))); w+=ww; }
  return vec4(c/max(w,1e-20),1.);
}
void main(){
  vec4 sum=vec4(0.); vec3 h,H=vec3(0.); vec3 dx=dFdx(vP),dy=dFdy(vP);
  for(int i=0;i<4;i++){ vec2 j=(i==0?vec2(-.125,-.375):i==1?vec2(.375,-.125):i==2?vec2(.125,.375):vec2(-.375,.125)); vec3 p=vP+dx*j.x+dy*j.y;
    vec3 r=ortho>.5?dir:normalize(p-eye); r+=vec3(1e-5); vec3 o=ortho>.5?p-dir*12.:eye; vec4 c=trace(o,r,h); sum+=vec4(c.rgb*c.a,c.a); if(c.a>0.) H=h; }
  if(sum.a<.5) discard; gl_FragColor=vec4(sum.rgb/sum.a,sum.a/4.); vec4 cp=vpm*vec4(H,1.); gl_FragDepth=clamp(cp.z/cp.w*.5+.5,0.,1.);
  #include <colorspace_fragment>
}`;
export async function build(THREE,{base}){
  const L=new THREE.TextureLoader(),n=['front','side','back'];
  const c=await Promise.all([...n,'side_under'].map(v=>L.loadAsync(base+v+'.webp'))),d=await Promise.all(n.map(v=>L.loadAsync(base+v+'_d.png')));
  c.forEach(t=>{t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8}); d.forEach(t=>{t.minFilter=t.magFilter=THREE.NearestFilter;t.generateMipmaps=false;t.colorSpace=THREE.NoColorSpace});
  const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(12),3)); g.setIndex([0,1,2,0,2,3]); g.boundingSphere=new THREE.Sphere(new THREE.Vector3(0,5,0),6.2);
  const U={cU:c[3],cF:c[0],cS:c[1],cB:c[2],dF:d[0],dS:d[1],dB:d[2],eye:new THREE.Vector3,dir:new THREE.Vector3,ortho:0,act:new THREE.Vector4,px:new THREE.Vector2,vpm:new THREE.Matrix4};
  const m=new THREE.Mesh(g,new THREE.ShaderMaterial({vertexShader:V,fragmentShader:F,uniforms:Object.fromEntries(Object.entries(U).map(([k,v])=>[k,{value:v}])),transparent:true,side:THREE.DoubleSide}));
  m.frustumCulled=false; const u=m.material.uniforms,inv=new THREE.Matrix4,q=new THREE.Vector3,rt=new THREE.Vector3,up=new THREE.Vector3,C=new THREE.Vector3(0,5,0),sz=new THREE.Vector2;
  const update=cam=>{ m.updateWorldMatrix(true,false); inv.copy(m.matrixWorld).invert(); const e=u.eye.value.setFromMatrixPosition(cam.matrixWorld).applyMatrix4(inv);
    const o=cam.isOrthographicCamera; u.ortho.value=o?1:0; const f=u.dir.value; if(o) f.set(0,0,-1).transformDirection(cam.matrixWorld).transformDirection(inv); else f.copy(C).sub(e).normalize();
    rt.set(1,0,0).transformDirection(cam.matrixWorld).transformDirection(inv); up.crossVectors(rt,f).normalize(); rt.crossVectors(f,up).normalize();
    const R=6.4; [[-1,-1],[1,-1],[1,1],[-1,1]].forEach(([a,b],i)=>{q.copy(C).addScaledVector(rt,a*R).addScaledVector(up,b*R);g.attributes.position.setXYZ(i,q.x,q.y,q.z)}); g.attributes.position.needsUpdate=true;
    const h=Math.hypot(f.x,f.z)||1,x=-f.x/h,z=-f.z/h,s=a=>a>-.12?Math.max(a,.02):0; u.act.value.set(s(z),s(x),s(-z),s(-x)); // only the pictures nearest this angle switch on
    const dist=e.distanceTo(C),pp=o?(cam.right-cam.left)/cam.zoom:2*dist*Math.tan(cam.fov*Math.PI/360)/1; u.px.value.set(pp/(update.h||1100)/1.414,pp/(update.h||1100)/1.414);
    u.vpm.value.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse).multiply(m.matrixWorld); };
  m.onBeforeRender=(r,s,cam)=>{ r.getDrawingBufferSize(sz); update.h=sz.y; update(cam); };
  return {object:m,update};
}
