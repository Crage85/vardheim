"""Extract crisp surface of the fused volume, bake picture colours into an atlas, write model.glb"""
import numpy as np,cv2,io,json,struct,sys
from scipy import ndimage as ni
from PIL import Image
cv2.setNumThreads(2)
from depth import K,V,NX,NY,NZ,X0,Y0,Z0,xc,yc,zc,col,occ
P=np.pad(occ,1)
def first(ax,rev):
    o=occ[tuple(slice(None,None,-1) if (i==ax and rev) else slice(None) for i in range(3))]
    a=o.argmax(ax); any_=o.any(ax); n=occ.shape[ax]; a=np.where(rev,n-1-a,a); return np.where(any_,a,-999)
FF,BB,LL,RR=first(1,False),first(1,True),first(0,True),first(0,False)   # front, back, +x, -x
ao=ni.gaussian_filter(occ.astype(np.float32),5)
T=4 # texels per voxel (100/unit)
img={n:cv2.resize(col[n],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA).astype(np.float32) for n in col}
if len(sys.argv)>1: pass
def pic(n,u,z):
    return cv2.remap(img[n],((u+5.5)*100-.5).astype(np.float32),(1100-(z+.5)*100-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def rects(M):
    """greedy rectangles of a boolean slice"""
    M=M.copy(); out=[]
    H,W=M.shape
    for i in range(H):
        j=0
        while j<W:
            if not M[i,j]: j+=1; continue
            w=1
            while j+w<W and M[i,j+w]: w+=1
            h=1
            while i+h<H and M[i+h,j:j+w].all(): h+=1
            M[i:i+h,j:j+w]=False; out.append((i,j,h,w)); j+=w
    return out
fold=lambda d,p=.11: p-abs((d%(2*p))-p)
def shade(ax,sg,I,J,Kk,px,py,pz):
    """colour for texels; I,J,Kk voxel index arrays, p* positions"""
    # distance from the visible surface of each picture, along its own viewing axis
    dF=py-(Y0+FF[I,Kk]*V); dB=(Y0+(BB[I,Kk]+1)*V)-py; dL=(X0+(LL[J,Kk]+1)*V)-px; dR=px-(X0+RR[J,Kk]*V)
    nx,ny,nz=[(sg if ax==a else 0) for a in range(3)]
    D=np.stack([dF,dB,dL,dR]).astype(np.float32); D=np.maximum(D,0)
    # match normals to pictures
    pen=np.array([.0 if ny<0 else 9 if ny>0 else .5,.0 if ny>0 else 9 if ny<0 else .5,.0 if nx>0 else 9 if nx<0 else .5,.0 if nx<0 else 9 if nx>0 else .5],np.float32)
    if nz: pen=np.array([.0,.12,.05,.05],np.float32)
    vis=np.stack([J-FF[I,Kk],BB[I,Kk]-J,LL[J,Kk]-I,I-RR[J,Kk]])<=1
    cost=D+pen[:,None,None]*np.where(vis,.12,1)+ (0 if nz else np.where(vis,0,.06))
    if ax==1: cost[2:]+=.25
    k=cost.argmin(0); C=np.zeros(k.shape+(3,),np.float32)
    f=fold(D+.02)
    dz=-nz*f if nz else 0*f
    fr=pic('front',px-nx*fold(D[0]+.03),pz-nz*fold(D[0]+.03)); ba=pic('back',-(px-nx*fold(D[1]+.03)),pz-nz*fold(D[1]+.03))
    le=pic('side',py-ny*fold(D[2]+.03),pz-nz*fold(D[2]+.03)); ri=pic('side',py-ny*fold(D[3]+.03),pz-nz*fold(D[3]+.03))
    for q,c in enumerate((fr,ba,le,ri)): C[k==q]=c[k==q]
    horn=(abs(px)>1.95)&(pz>6.25)
    if ax==0: C=np.where((horn&~vis[2]&~vis[3])[...,None],pic('side',py,pz)*.8,C)
    chk=cheek(I,J,Kk,ax)
    if ax<2 and chk.any(): C=np.where(chk[...,None],pic('side',py-(ny*.0),pz),C); k=np.where(chk,2,k); D[2]=np.where(chk,0,D[2])
    bz=(pz>6.0)&(pz<6.62)&(abs(px)<1.99)&(C[...,0]-C[...,2]>28)
    keep=np.zeros(bz.shape,bool)
    if ax==1:
        for c,w in((0,.14),(1.19,.11),(1.6,.05)): keep|=abs(abs(px)-c)<w
        keep&=(pz>6.2)&(pz<6.44)
    elif ax==0:
        for c in(-1.25,-.68,.2,.98,1.6): keep|=abs(py-c)<.1
        keep|=abs(px)<.2; keep&=(pz>6.2)&(pz<6.44)
    else: keep=(pz<6.1)&(py<-1.2)
    bz&=~keep; Lm=np.clip(C.mean(-1),90,135); C=np.where(bz[...,None],Lm[...,None]*np.array([.95,.99,1.06],np.float32),C)
    st=(pz>6.601)&(abs(px)<1.92)&~((abs(px)<.13)&(py<0))&((C[...,0]-C[...,2])>4)
    Lm=np.clip(C.mean(-1),70,175); C=np.where(st[...,None],Lm[...,None]*np.array([.95,.99,1.06],np.float32),C)
    hid=~np.take_along_axis(vis,k[None],0)[0]
    a=ao[np.clip(I+3*nx,0,NX-1),np.clip(J+3*ny,0,NY-1),np.clip(Kk+3*nz,0,NZ-1)]
    g=np.where(hid,np.clip(1.25-1.0*a,.35,1.0),1.)
    if nz>0: g=np.clip(1.32-.75*a,.5,1.08)
    if nz<0: g=np.clip(.95-.75*a,.25,.62)
    return C*g[...,None]
from depth import pl,rim,cp,ny as nyF
inner=pl&~rim
def cheek(I,J,Kk,ax=0): return (pl if ax==0 else inner)[J,Kk]&(abs(xc[I])>1.2)&(yc[J]<-.1)&(yc[J]>-1.72)
quads=[]; 
for ax in range(3):
    for sg in(-1,1):
        sh=[slice(1,-1)]*3; sh[ax]=slice(1+sg,P.shape[ax]-1+sg); E=occ&~P[tuple(sh)]
        a,b=[q for q in range(3) if q!=ax]
        for s in range(occ.shape[ax]):
            M=np.take(E,s,ax)
            if M.any(): quads+=[(ax,sg,s)+r for r in rects(M)]
print('quads',len(quads))
# shelf pack
Wt=4096; order=sorted(range(len(quads)),key=lambda q:(-quads[q][5]*0-min(quads[q][5:7]),-max(quads[q][5:7]))) if 0 else sorted(range(len(quads)),key=lambda q:(-quads[q][5],-quads[q][6]))
pos={};x=y=hh=0; pad=1
for q in order:
    h,w=quads[q][5]*T+2*pad,quads[q][6]*T+2*pad
    if x+w>Wt: x=0;y+=hh;hh=0
    pos[q]=(x+pad,y+pad); x+=w; hh=max(hh,h)
Ht=y+hh; print('atlas used height',Ht); Ht=int(np.ceil(Ht/256)*256)
tex=np.zeros((Ht,Wt,3),np.uint8); org=np.array([X0,Y0,Z0]); pv=[];uv=[];nn=[]
for q,(ax,sg,s,i,j,h,w) in enumerate(quads):
    a,b=[z for z in range(3) if z!=ax]; tx,ty=pos[q]
    ta=(np.arange(-pad,h*T+pad)+.5)/T; tb=(np.arange(-pad,w*T+pad)+.5)/T; ta=np.clip(ta,.05,h-.05);tb=np.clip(tb,.05,w-.05)
    TA,TB=np.meshgrid(ta,tb,indexing='ij'); idx=[None]*3; p=[None]*3
    idx[ax]=np.full(TA.shape,s); idx[a]=i+TA.astype(int); idx[b]=j+TB.astype(int)
    p[ax]=np.full(TA.shape,org[ax]+(s+(sg>0))*V); p[a]=org[a]+(i+TA)*V; p[b]=org[b]+(j+TB)*V
    tex[ty-pad:ty+h*T+pad,tx-pad:tx+w*T+pad]=np.clip(shade(ax,sg,*idx,*p),0,255)
    c=np.zeros((4,3)); c[:,ax]=org[ax]+(s+(sg>0))*V
    for t,(m,n) in enumerate(((0,0),(h,0),(h,w),(0,w))): c[t,a]=org[a]+(i+m)*V; c[t,b]=org[b]+(j+n)*V
    u=np.array([[tx,ty],[tx,ty+h*T],[tx+w*T,ty+h*T],[tx+w*T,ty]],float)/[Wt,Ht]
    flip=(sg>0)==(ax==1)
    if flip: c=c[::-1];u=u[::-1]
    pv.append(c);uv.append(u);n=np.zeros(3);n[ax]=sg
    mid=[0]*3; mid[ax]=s; mid[a]=i+h//2; mid[b]=j+w//2
    if ax<2 and cheek(*[np.array(t) for t in mid],ax): n=np.array([.92*np.sign(xc[mid[0]]),-.39,0])
    nn.append(np.tile(n,(4,1)))
pv=np.concatenate(pv);nn=np.concatenate(nn);uv=np.concatenate(uv).astype(np.float32)
# slanted plates: pull the 0.04 depth steps onto the true slope of the depth map
x,y,z=pv.T.copy(); jj=lambda q:np.clip(((y+q-Y0)/V).astype(int),0,NY-1); kk=lambda q:np.clip(((z+q-Z0)/V).astype(int),0,NZ-1)
near=np.zeros(len(x),bool)
for a in(-.02,.02):
    for b in(-.02,.02): near|=pl[jj(a),kk(b)]
c=cp(y); dd=abs(x)-c; on=near&(abs(dd-.02)<.10)&(y>-1.75)&(abs(x)>1.2)&(y<-.09)
pv[on,0]=np.sign(x[on])*(c+np.where(dd<.045,.0,.07))[on]
yn=np.interp(z,zc,nyF[0]); on=(abs(x)<.33)&(z>4.9)&(z<7.45)&(abs(y-yn)<.05); pv[on,1]=yn[on]
G=lambda v:np.stack([v[:,0],v[:,2],-v[:,1]],1).astype(np.float32); pv,nn=G(pv),G(nn)
I=(np.arange(len(quads))[:,None]*4+np.array([0,1,2,0,2,3])).astype(np.uint32).ravel()
bio=io.BytesIO(); Image.fromarray(tex).save(bio,'JPEG',quality=88,subsampling=0); jp=bio.getvalue(); Image.fromarray(tex).save('atlas.jpg',quality=80)
EM,AL=.80,.24
blob=b'';bv=[]
def add(b,t=None):
    global blob
    while len(blob)%4: blob+=b'\0'
    d=dict(buffer=0,byteOffset=len(blob),byteLength=len(b)); 
    if t:d['target']=t
    bv.append(d); blob+=b
add(pv.tobytes(),34962);add(nn.tobytes(),34962);add(uv.tobytes(),34962);add(I.tobytes(),34963);add(jp)
gl=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name='WardenHead')],
 meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],
 materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),baseColorFactor=[AL,AL,AL,1],metallicFactor=0,roughnessFactor=.8),emissiveTexture=dict(index=0),emissiveFactor=[EM]*3)],
 textures=[dict(source=0,sampler=0)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=[dict(bufferView=4,mimeType='image/jpeg')],bufferViews=bv,buffers=[dict(byteLength=0)],
 accessors=[dict(bufferView=0,componentType=5126,count=len(pv),type='VEC3',min=pv.min(0).tolist(),max=pv.max(0).tolist()),dict(bufferView=1,componentType=5126,count=len(pv),type='VEC3'),dict(bufferView=2,componentType=5126,count=len(uv),type='VEC2'),dict(bufferView=3,componentType=5125,count=len(I),type='SCALAR')])
while len(blob)%4: blob+=b'\0'
gl['buffers'][0]['byteLength']=len(blob); js=json.dumps(gl).encode(); js+=b' '*(-len(js)%4)
open('model.glb','wb').write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(blob))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(blob),0x004E4942)+blob)
print('tris',len(I)//3,'jpg MB',len(jp)/1e6)
