import os; os.environ['OMP_NUM_THREADS']='2'
import numpy as np, cv2, json, struct, sys, time
from scipy import ndimage as ni
cv2.setNumThreads(2)
import geom; from geom import parts,zw,K
HERE=os.path.dirname(os.path.abspath(__file__))+'/'; t0=time.time()
# ---------- 1. surfaces: union of each part's boxes -> merged exposed rectangles
Q=[]  # (part, axis, sign, plane, a0,a1, b0,b1)  axes order: x:(y,z) y:(x,z) z:(x,y)
OTH={0:(1,2),1:(0,2),2:(0,1)}
allb=np.array(geom.solids)
wf=lambda n,p: parts[n]['warp'](p.reshape(-1,3)).reshape(p.shape) if 'warp' in parts[n] else p
def solid(p):
    r=np.zeros(len(p),bool)
    for s in range(0,len(p),20000):
        q=p[s:s+20000]; o=np.zeros(len(q),bool)
        for b in allb: o|=(q[:,0]>b[0])&(q[:,0]<b[1])&(q[:,1]>b[2])&(q[:,1]<b[3])&(q[:,2]>b[4])&(q[:,2]<b[5])
        r[s:s+20000]=o
    return r
for n,p in parts.items():
    bs=np.round(np.array([b[:6] for b in p['boxes']]),4); E=[np.unique(np.r_[bs[:,2*a],bs[:,2*a+1]]) for a in range(3)]
    kn=p.get('knots',{})
    for a,k in kn.items(): E[a]=np.unique(np.round(np.r_[E[a],[x for x in k if E[a][0]<x<E[a][-1]]],4))
    stop=lambda a,x:a in kn and np.min(np.abs(np.array(kn[a])-x))<1e-3
    o=np.zeros([len(e)-1 for e in E],bool)
    for b in bs:
        s=[slice(np.searchsorted(E[a],b[2*a]),np.searchsorted(E[a],b[2*a+1])) for a in range(3)]; o[tuple(s)]=True
    pad=np.pad(o,1)
    for ax in range(3):
        for sg in(1,-1):
            ex=o&~np.roll(pad,-sg,ax)[1:-1,1:-1,1:-1]
            for i in range(o.shape[ax]):
                f=np.take(ex,i,ax).copy(); A,B=[E[k] for k in OTH[ax]]; pl=E[ax][i+(sg>0)]
                for u in range(f.shape[0]):
                    v=0
                    while v<f.shape[1]:
                        if not f[u,v]: v+=1; continue
                        v1=v
                        while v1<f.shape[1] and f[u,v1] and B[v1+1]-B[v]<2.2 and not(v1>v and stop(OTH[ax][1],B[v1])): v1+=1
                        v1=max(v1,v+1); u1=u+1
                        while u1<f.shape[0] and f[u1,v:v1].all() and A[u1+1]-A[u]<2.2 and not stop(OTH[ax][0],A[u1]): u1+=1
                        f[u:u1,v:v1]=False; Q.append((n,ax,sg,pl,A[u],A[u1],B[v],B[v1])); v=v1
def pts(q,a,b,off=0):
    n,ax,sg,pl=q[:4]; r=np.zeros(a.shape+(3,)); i,j=OTH[ax]; r[...,ax]=pl+sg*off; r[...,i]=a; r[...,j]=b; return r
keep=[];
smp=[];cnt=[]
for q in Q:
    na=max(2,int((q[5]-q[4])/.07)+1); nb=max(2,int((q[7]-q[6])/.07)+1)
    a,b=np.meshgrid(q[4]+(np.arange(na)+.5)/na*(q[5]-q[4]),q[6]+(np.arange(nb)+.5)/nb*(q[7]-q[6]),indexing='ij'); smp.append(wf(q[0],pts(q,a,b,.004)).reshape(-1,3)); cnt.append(na*nb)
h=solid(np.vstack(smp)); c=np.r_[0,np.cumsum(cnt)]
Q=[q for i,q in enumerate(Q) if not h[c[i]:c[i+1]].all()]
print('quads',len(Q),'area',sum((q[5]-q[4])*(q[7]-q[6]) for q in Q),time.time()-t0)
# ---------- 2. atlas
N=4096; PAD=2
def pack(ppu):
    sz=[(max(3,int(np.ceil((q[5]-q[4])*ppu))),max(3,int(np.ceil((q[7]-q[6])*ppu)))) for q in Q]; od=sorted(range(len(Q)),key=lambda i:(-sz[i][1],-sz[i][0])); x=y=rh=0; pos=[None]*len(Q)
    for i in od:
        w,hh=sz[i][0]+2*PAD,sz[i][1]+2*PAD
        if x+w>N: x=0;y+=rh;rh=0
        if y+hh>N: return None
        pos[i]=(x+PAD,y+PAD); x+=w; rh=max(rh,hh)
    return pos,sz
lo,hi=40,220
while hi-lo>1:
    m=(lo+hi)/2; lo,hi=(m,hi) if pack(m) else (lo,m)
pos,sz=pack(lo); print('ppu',lo)
# ---------- 3. visibility depth buffers (100 px/unit)
R=100; W=1100
depth={v:np.full((W,W),-99.) for v in('front','back','side','sideR')}
VIEW={(1,-1):'front',(1,1):'back',(0,1):'side',(0,-1):'sideR'}
for q in Q:
    v=VIEW.get((q[1],q[2]))
    if not v: continue
    s=-1 if v=='back' else 1; ax=q[1]; c=wf(q[0],pts(q,np.array([q[4],q[5]]),np.array([q[6],q[7]]))); a0,a1=sorted(s*c[:,1-ax]); i0,i1=round((a0+5.5)*R),round((a1+5.5)*R); j0,j1=round((10.5-q[7])*R),round((10.5-q[6])*R)
    if i1<=i0 or j1<=j0: continue
    a=q[4]+((np.arange(i1-i0)+.5)/(i1-i0))[::s]*(q[5]-q[4]); b=q[7]-(np.arange(j1-j0)+.5)/(j1-j0)*(q[7]-q[6]); A,Bm=np.meshgrid(a,b)
    d=q[2]*wf(q[0],pts(q,A,Bm))[...,ax]
    depth[v][j0:j1,i0:i1]=np.maximum(depth[v][j0:j1,i0:i1],d)
# ---------- 4. picture lookups with per-material colour bleed
VALID={'steel':lambda R,G,B:((R-B)<20)|((G<62)&(R-B<34)),'hair':lambda R,G,B:(((R-B)>20)&~((R>190)&(R-B>85))&((G-B)>7))|((G<72)&(R-B>-2)),'horn':lambda R,G,B:(R-B)>12,'gold':lambda R,G,B:(R>150)&(R-B>62),'skin':lambda R,G,B:(R-B)>8,'any':lambda R,G,B:R>=0}
img={v:cv2.imread(K+f'{v}_color.png')[...,::-1] for v in('front','side','back')}
msk={v:cv2.imread(K+f'{v}_mask.png',0)>127 for v in img}
_c={}
def bleed(v,cl):
    if (v,cl) not in _c:
        a=img[v]; s=cv2.GaussianBlur(a,(0,0),1.5).astype(int); ok=VALID[cl](s[...,0],s[...,1],s[...,2])&msk[v]
        ok=ni.binary_opening(ok,iterations=2); 
        if cl not in('any','gold'): ok=ni.binary_erosion(ok,iterations=2)|(ok&(ni.uniform_filter(ok.astype(np.float32),9)>.97))
        d,ix=ni.distance_transform_edt(~ok,return_indices=True); f=a[ix[0],ix[1]]; sm=cv2.GaussianBlur(f,(0,0),5); f=np.where(((d>3)&~ok)[...,None],sm,f)
        _c[v,cl]=(f.astype(np.uint8),d.astype(np.float32))
    return _c[v,cl]
OVR={'eye_guard':'any','ridge_noseguard':'any','face':'skin','eye_L':'any','eye_R':'any'}
pal={'steel':(146,152,163),'hair':(138,107,62),'horn':(196,178,146),'gold':(232,178,72),'skin':(150,98,82),'glow':(255,214,110)}
# ---------- 5. occlusion for texels no picture sees
V=.05; org=np.array([-3.6,-2.8,-.3]); dim=(145,112,212); oc=np.zeros(dim,np.float32)
for b in allb:
    s=[slice(max(0,round((b[2*a]-org[a])/V)),round((b[2*a+1]-org[a])/V)) for a in range(3)]; oc[tuple(s)]=1
ob=ni.gaussian_filter(oc,3.2)*.6+ni.gaussian_filter(oc,8)*.4
def ao(p): return np.clip(1.06-(ni.map_coordinates(ob,((p-org)/V-.5).reshape(-1,3).T,order=1).reshape(p.shape[:-1])-.30)*1.7,.34,1.08)
rng=np.random.RandomState(1); T1=rng.randn(64,64,64); T2=rng.randn(64,64,64)
def mott(p): # pixelly two-scale mottling, like the pictures
    f=lambda T,s:T[tuple((np.floor(p[...,k]/s+.013).astype(int)%64) for k in range(3))]
    smooth=ni.map_coordinates(T2,((p/.33)%63).reshape(-1,3).T,order=1).reshape(p.shape[:-1])
    return f(T1,.185)*.045+f(T2,.03)*.022+smooth*.05
atlas=np.zeros((N,N,3),np.float32); atlas[:]=120
seenpx=np.zeros(3)
for qi,q in enumerate(Q):
    n,ax,sg,pl,a0,a1,b0,b1=q; (px,py),(w,hh)=pos[qi],sz[qi]
    ii=(np.arange(-PAD,w+PAD)+.5)/w; jj=(np.arange(-PAD,hh+PAD)+.5)/hh
    a,b=np.meshgrid(a0+np.clip(ii,.5/w,1-.5/w)*(a1-a0),b0+np.clip(jj,.5/hh,1-.5/hh)*(b1-b0)); p=wf(n,pts(q,a,b)); cl=parts[n]['cls']
    # synthetic paint
    base=np.array(pal[cl],np.float32); sh=(1+mott(p+.007))*ao(wf(n,pts(q,a,b,.12)))
    if ax==2: sh=sh*(1.10 if sg>0 else .62)
    if ax==0: sh=sh*.93
    e=np.minimum.reduce([a-a0,a1-a,b-b0,b1-b]); sh=sh*np.where(e<.013,1.12 if not(ax==2 and sg<0) else 1,1)
    syn=base*sh[...,None]
    # narrow edges of hair locks take the colour of the lock they belong to, so a lock reads as one piece when it turns
    lock=cl=='hair' and n!='back_hair' and ((ax==0 and a1-a0<.30 and a0<-1.2) or (ax==2 and b1-b0<.36 and b0<-1.2))
    if lock:
        if ('L',0) not in _c: _c['L',0]=cv2.GaussianBlur(bleed('front','hair')[0],(0,0),6)
        fx=np.full_like(a,pl-sg*.07) if ax==0 else a; fz=b if ax==0 else np.full_like(a,pl-sg*.07)
        lc=cv2.remap(_c['L',0],((fx+5.5)*200-.5).astype(np.float32),((10.5-fz)*200-.5).astype(np.float32),cv2.INTER_LINEAR).astype(np.float32)
        lc=lc*.75+np.array(pal['hair'],np.float32)*.25
        f=(.92 if sg<0 else .8) if ax==0 else (1.04 if sg>0 else .5)      # light from the picture's upper left
        zq=(b0+b1)/2 if ax==0 else pl
        if n=='beard' and zq<2.9 and (a1-a0 if ax==0 else b1-b0)<.12: f=.42 if ax==0 or sg<0 else .55   # walls of a gap in the weave stay dark
        lc=np.maximum(lc,np.array(pal['hair'],np.float32)*.55)
        syn=lc*f*(1+mott(p+.007)*.5)[...,None]
    if cl=='glow': syn=np.zeros_like(syn)+np.array([255,226,140],np.float32)
    v=None if lock else VIEW.get((ax,sg)); al=0
    if v:
        s=-1 if v=='back' else 1; pv='side' if v=='sideR' else v
        u=(p[...,0]*s if ax==1 else p[...,1]); dv=sg*p[...,ax]
        z=p[...,2]; D=depth[v]; ua=u
        vis=(dv>=D[np.clip(((10.5-z)*R).astype(int),0,W-1),np.clip(((ua+5.5)*R).astype(int),0,W-1)]-.025)
        t=zw.get(n,{}).get(pv); zp=np.interp(z,*t) if t else z
        c,d=bleed(pv,OVR.get(n,cl)); mx=((u+5.5)*200-.5).astype(np.float32); my=((10.5-zp)*200-.5).astype(np.float32)
        pic=cv2.remap(c,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); dd=cv2.remap(d,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        al=(vis&(dd<22)).astype(np.float32); seenpx+=[al.sum(),(vis&(dd>=22)).sum(),(~vis).sum()]
        if 0<al.mean()<1:
            k=pic[al>0].mean(0)/np.maximum(syn[al>0].mean(0),1); syn=syn*(1+(np.clip(k,.6,1.5)-1)*.7)
            al=np.minimum(al,cv2.blur(al,(9,9)))
        al=al[...,None]; syn=pic*al+syn*(1-al)
    atlas[py-PAD:py+hh+PAD,px-PAD:px+w+PAD]=syn
print('texels seen / colour-rejected / occluded',seenpx/seenpx.sum(),time.time()-t0)
atlas=np.clip(atlas,0,255).astype(np.uint8); used=max(pos[i][1]+sz[i][1] for i in range(len(Q))); print('used rows',used)
cv2.imwrite(HERE+'atlas.png',atlas[...,::-1])
# ---------- 6. Blender: one named object per part, export
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
im=bpy.data.images.load(HERE+'atlas.png'); im.name='head_paint'
def mat(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; t=nt.nodes.new('ShaderNodeTexImage'); t.image=im
    nt.links.new(t.outputs[0],b.inputs['Base Color']); nt.links.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=1; b.inputs['Roughness'].default_value=.8; b.inputs['Metallic'].default_value=0; m.use_backface_culling=True; return m
mats={k:mat(k) for k in('painted','eye_glow')}
root=bpy.data.objects.new('warden_head',None); bpy.context.scene.collection.objects.link(root)
for n in parts:
    vs=[];uv=[];fs=[]
    for i,q in enumerate(Q):
        if q[0]!=n: continue
        ax,sg=q[1],q[2]; (px,py),(w,hh)=pos[i],sz[i]
        co=[(q[4],q[6]),(q[5],q[6]),(q[5],q[7]),(q[4],q[7])]; t=[(px,py),(px+w,py),(px+w,py+hh),(px,py+hh)]
        v=pts(q,np.array([x[0] for x in co]),np.array([x[1] for x in co]))
        v=wf(n,v)
        # (y,z)->+x ok, (x,z)->-y, (x,y)->+z
        if (ax==0 and sg<0) or (ax==1 and sg>0) or (ax==2 and sg<0): v=v[::-1]; t=t[::-1]
        k=len(vs); vs+=v.tolist(); fs.append((k,k+1,k+2,k+3)); uv+=[(x/N,1-y/N) for x,y in t]
    if not fs: continue
    me=bpy.data.meshes.new(n); me.from_pydata(vs,[],fs); l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array(uv,np.float32).ravel()); me.materials.append(mats['eye_glow' if parts[n]['cls']=='glow' else 'painted'])
    o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o); o.parent=root
bpy.ops.export_scene.gltf(filepath=HERE+'model.glb',export_image_format='JPEG',export_image_quality=88,export_yup=True,export_animations=False)
# share light between "already lit in the picture" (emissive) and live light (base)
d=open(HERE+'model.glb','rb').read(); L=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+L]); rest=d[20+L:]
for m in j['materials']:
    g=m['name']=='eye_glow'; e,b=(1.0,.12) if g else (float(os.environ.get('EMI','.62')),float(os.environ.get('BAS','.42')))
    m['emissiveFactor']=[e]*3; m['pbrMetallicRoughness']['baseColorFactor']=[b,b,b,1]; m.pop('extensions',None)
    if g: m['extensions']={'KHR_materials_emissive_strength':{'emissiveStrength':1.15}}; j.setdefault('extensionsUsed',[]); j['extensionsUsed']=sorted(set(j['extensionsUsed'])|{'KHR_materials_emissive_strength'})
s=json.dumps(j,separators=(',',':')).encode(); s+=b' '*(-len(s)%4)
open(HERE+'model.glb','wb').write(d[:8]+struct.pack('<I',20+len(s)+len(rest))+struct.pack('<I',len(s))+b'JSON'+s+rest)
print('done',time.time()-t0,os.path.getsize(HERE+'model.glb')/1e6,'MB')
