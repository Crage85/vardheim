"""voxels -> greedy quads, painted straight from the pictures (visible faces) or shaded material tiles (faces no picture shows)"""
import cv2,json,struct,numpy as np
from scipy import ndimage as ni
K='/tmp/claude-0/s/076148211845/scratchpad/kit/'
d=np.load('vox.npz'); V=d['V']; C=float(d['C']); O=d['O']; NX,NY,NZ=V.shape
AW,AH=4096,2048; at=np.zeros((AH,AW,3),np.float32)
pics={v:cv2.imread(K+f'{v}_color.png') for v in('front','side','back')}
def crop(v,h): a=pics[v]; c0=int((5.5-h)*200); return a[100:2100,c0:2200-c0]     # z 10..0
cols={'front':(0,3.4),'back':(1364,3.4),'side':(2728,2.7)}
for v,(cx,h) in cols.items(): c=crop(v,h); at[8:2008,cx:cx+c.shape[1]]=c; at[:8,cx:cx+c.shape[1]]=c[:1]; at[2008:,cx:cx+c.shape[1]]=c[-1:]
def pat(v,u0,u1,z0,z1):
    a=pics[v][int(2200-(z1+.5)*200):int(2200-(z0+.5)*200),int((u0+5.5)*200):int((u1+5.5)*200)].astype(np.float32)
    lo=cv2.GaussianBlur(a,(0,0),40); return cv2.resize(a-lo,(88,88),interpolation=cv2.INTER_AREA)
T=88; TP=96; TX=3812; NL=8
base={1:((150,140,133),pat('side',.7,1.3,5.,5.9)),2:((142,172,188),pat('side',-.2,.6,7.75,8.4)),3:((58,102,134),pat('side',-1.05,-.6,3.3,3.75)),4:((72,176,230),pat('side',-2.3,-1.85,1.28,1.4)),5:((92,110,160),pat('side',.2,.55,4.1,4.8)),6:((150,235,255),np.zeros((T,T,3)))}
rng=np.random.default_rng(3); slot={}
for n,(m,(c,p)) in enumerate(base.items()):
    for l in range(NL):
        k=n*NL+l; ox=TX+(k%2)*TP+4; oy=8+(k//2)*(TP-16+4); 
        t=cv2.resize(np.array(c,np.float32)+p*.9,(T-8,T-8)); 
        j=rng.uniform(.93,1.07,(5,5,1)).repeat((T-8)//5,0).repeat((T-8)//5,1); t=t*j
        for q in range(0,T-8,(T-8)//5): t[q]*=.9; t[:,q]*=.93; t[q+1]*=1.04
        t*=[.26,.38,.52,.66,.8,.92,1.04,1.16][l]
        S=T-8; at[oy-2:oy+S+2,ox-2:ox+S+2]=np.pad(t,((2,2),(2,2),(0,0)),mode='edge'); slot[m,l]=(ox,oy)
P=np.pad(V,1); occ=ni.gaussian_filter((P>0).astype(np.float32),3.2)+.6*ni.gaussian_filter((P>0).astype(np.float32),9)
quads=[]; G=20
WARM={v:cv2.GaussianBlur(a[...,2].astype(np.float32)-a[...,0],(0,0),4) for v,a in pics.items()}
def faces(ax,sg):
    s=P>0; nb=np.roll(s,-sg,ax); f=s&~nb
    o=np.roll(occ,-sg*3,ax); lit={(2,1):1.12,(2,-1):.5,(0,1):.85,(0,-1):.95,(1,1):.85,(1,-1):.95}[ax,sg]
    ao=np.clip(1.28-1.05*o,.12,1)*lit; lev=np.clip((ao*NL-.35).round(),0,NL-1).astype(int)
    vis=np.zeros_like(s)
    if ax!=2:
        c=np.cumsum(s if sg<0 else np.flip(s,ax),axis=ax); c=c if sg<0 else np.flip(c,ax); vis=s&(c==1)
    if ax!=2:                                          # picture shows a different material than this voxel -> use the tile
        kx=O[0]+(np.arange(NX)+.5)*C; ky=O[1]+(np.arange(NY)+.5)*C; kz=O[2]+(np.arange(NZ)+.5)*C
        u=kx if ax==1 and sg<0 else (-kx if ax==1 else ky); w=WARM['front' if ax==1 and sg<0 else 'back' if ax==1 else 'side']
        w=w[np.ix_(np.clip((2200-(kz+.5)*200).astype(int),0,2199),np.clip(((u+5.5)*200).astype(int),0,2199))].T; wl=np.pad(ni.minimum_filter(w,3),1); wh=np.pad(ni.maximum_filter(w,3),1)
        wl=np.expand_dims(wl,ax); wh=np.expand_dims(wh,ax); vis&=~(((P==1)&(wl>24))|(((P==2)|(P==3)|(P==5))&(wh<0)))
    key=np.where(f,np.where(vis,1000,P*10+lev),0)[1:-1,1:-1,1:-1]
    # smooth noisy AO levels
    for i in range(key.shape[ax]):
        k=np.take(key,i,ax).copy()
        if not k.any(): continue
        n0,n1=k.shape
        for a in range(n0):
            b=0
            while b<n1:
                q=k[a,b]
                if not q: b+=1; continue
                tile=q<1000; m1=min(n1,(b//G+1)*G) if tile else n1; m0=min(n0,(a//G+1)*G) if tile else n0
                e=b
                while e<m1 and k[a,e]==q: e+=1
                h=a+1
                while h<m0 and (k[h,b:e]==q).all(): h+=1
                k[a:h,b:e]=0; quads.append((ax,sg,i,a,h,b,e,q)); b=e
for ax in range(3):
    for sg in(-1,1): faces(ax,sg)
pos=[];nor=[];uv=[];idx=[]
for ax,sg,i,a0,a1,b0,b1,q in quads:
    lv=(i+(sg>0))*C; oth=[k for k in range(3) if k!=ax]; vs=[]
    for a,b in((a0,b0),(a1,b0),(a1,b1),(a0,b1)):
        p=np.zeros(3); p[ax]=lv; p[oth[0]]=a*C; p[oth[1]]=b*C; p+=O; vs.append(p)
        if q>=1000:
            if ax==1: v='front' if sg<0 else 'back'; u=p[0] if sg<0 else -p[0]
            else: v='side'; u=p[1]
            cx,h=cols[v]; uv.append(((cx+(u+h)*200)/AW,(8+(10-p[2])*200)/AH))
        else:
            ox,oy=slot[q//10,q%10]; S=80; la=(a-a0//G*G)/G; lb=(b-b0//G*G)/G
            uv.append(((ox+la*S)/AW,(oy+(1-lb)*S)/AH))
    n=np.zeros(3); n[ax]=sg
    flip=(np.dot(np.cross(vs[1]-vs[0],vs[2]-vs[0]),n)<0); s=len(pos)
    pos+=[(p[0],p[2],-p[1]) for p in vs]; nor+=[(n[0],n[2],-n[1])]*4
    idx+=[s,s+2,s+1,s,s+3,s+2] if flip else [s,s+1,s+2,s,s+2,s+3]
import sys; DIFF,EMI=[float(v) for v in(sys.argv[1:3] or(.3,.74))]
ok,j=cv2.imencode('.jpg',np.clip(at,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,91]); j=j.tobytes()
cv2.imwrite('dbg/atlas.jpg',cv2.resize(np.clip(at,0,255).astype(np.uint8),None,fx=.35,fy=.35))
pos=np.array(pos,np.float32);nor=np.array(nor,np.float32);uv=np.array(uv,np.float32);idx=np.array(idx,np.uint32)
bl=[pos.tobytes(),nor.tobytes(),uv.tobytes(),idx.tobytes(),j+b'\0'*(-len(j)%4)]; off=np.cumsum([0]+[len(b) for b in bl])
g=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name='warden_head')],
 meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],
 materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),baseColorFactor=[DIFF]*3+[1],metallicFactor=0,roughnessFactor=.85),emissiveTexture=dict(index=0),emissiveFactor=[EMI]*3)],
 textures=[dict(source=0,sampler=0)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=[dict(bufferView=4,mimeType='image/jpeg')],
 bufferViews=[dict(buffer=0,byteOffset=int(off[i]),byteLength=len(bl[i]) if i<4 else len(j)) for i in range(5)],buffers=[dict(byteLength=int(off[-1]))],
 accessors=[dict(bufferView=0,componentType=5126,count=len(pos),type='VEC3',min=pos.min(0).tolist(),max=pos.max(0).tolist()),dict(bufferView=1,componentType=5126,count=len(pos),type='VEC3'),dict(bufferView=2,componentType=5126,count=len(pos),type='VEC2'),dict(bufferView=3,componentType=5125,count=len(idx),type='SCALAR')])
h=json.dumps(g).encode(); h+=b' '*(-len(h)%4); b=b''.join(bl)
open('model.glb','wb').write(struct.pack('<III',0x46546C67,2,28+len(h)+len(b))+struct.pack('<II',len(h),0x4E4F534A)+h+struct.pack('<II',len(b),0x004E4942)+b)
print('quads',len(quads),'tris',len(idx)//3,'MB',round((len(b)+len(h))/1e6,2))
