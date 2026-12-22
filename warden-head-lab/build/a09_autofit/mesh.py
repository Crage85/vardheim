"""python mesh.py in.npz : occupancy(+labels) -> model.glb. Blocky surface; each face takes its colour from the picture that looks at it."""
import sys,numpy as np,cv2,json,struct
from scipy import ndimage as ni
from scipy.spatial import cKDTree
from init import *
d=np.load(sys.argv[1]); L=d['lab']; occ=L>0; PX=150; K='../../kit/'
occ=np.pad(occ,1); L=np.pad(L,1); O=np.array([X0-H,Y0-H,Z0-H]); N=occ.shape
# picture windows at PX px/unit: u range, rows from top z
zt=Z0+(NZ+0)*H; 
def pic(v,u0,u1,flip=False):
    a=cv2.imread(K+v+'_color.png'); w=int(round((u1-u0)*PX)); h=int(round((zt-Z0)*PX))
    i=(u0+(np.arange(w)+.5)/PX+5.5)*200-.5; j=2200-(zt-(np.arange(h)+.5)/PX+.5)*200-.5
    mx,my=np.meshgrid(i.astype(np.float32),j.astype(np.float32)); r=cv2.remap(cv2.GaussianBlur(a,(0,0),.6),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return r[:,::-1] if flip else r
XR=-X0; F=pic('front',X0,-X0); Bk=pic('back',X0,-X0); S=pic('side',Y0,Y0+NY*H)
AW,AH=4096,2048; atlas=np.zeros((AH,AW,3),np.uint8); W1=F.shape[1]; WS=S.shape[1]; HH=F.shape[0]
atlas[:HH,0:W1]=F; atlas[:HH,W1+4:2*W1+4]=Bk; atlas[:HH,2*W1+8:2*W1+8+WS]=S
# small tiles for faces no picture sees
T=4; cur=[2*W1+WS+16,0,0]; cells=[]
regions=[[2*W1+WS+16,0,AW,AH,2*W1+WS+16,0],[0,HH+4,2*W1+WS+8,AH,0,HH+4]]  # x0,y0,x1,y1,cursor x,row y ; shelf packing
rowh=[0,0]
def slot(w,h):
    for r,R in enumerate(regions):
        if R[4]+w>R[2]: R[4]=R[0]; R[5]+=rowh[r]+2; rowh[r]=0
        if R[4]+w<=R[2] and R[5]+h<=R[3]:
            p=(R[4],R[5]); R[4]+=w+2; rowh[r]=max(rowh[r],h); return p
    raise SystemExit('atlas full')
dirs=[(1,-1,'F'),(1,1,'B'),(0,1,'L'),(0,-1,'R'),(2,1,'U'),(2,-1,'D')]
def uvpic(name,P):
    v=(zt-P[:,2])*PX
    if name=='F': u=(P[:,0]-X0)*PX
    elif name=='B': u=W1+4+(-X0-P[:,0])*PX
    else: u=2*W1+8+(P[:,1]-Y0)*PX
    return np.stack([u,v],1)
faces={}; seenP=[];seenC=[];seenL=[]
for ax,s,n in dirs:
    f=occ&~np.roll(occ,-s,ax); 
    c=np.cumsum(f if s<0 else np.flip(f,ax),ax); c=c if s<0 else np.flip(c,ax); faces[n]=(f,np.where(f,c,0))
    if n in 'FBLR':
        q=np.argwhere(f&(c==1)); P=O+(q+.5)*H; uv=uvpic(n,P).astype(int); b=cv2.blur(atlas,(5,5)); col=b[np.clip(uv[:,1],0,AH-1),np.clip(uv[:,0],0,AW-1)]
        lb=L[tuple(q.T)]; v={'F':'front','B':'back'}.get(n,'side'); u={'F':P[:,0],'B':-P[:,0]}.get(n,P[:,1]); kl=cv2.imread(K+v+'_labels.png',0)
        pl=kl[np.clip((2200-(P[:,2]+.5)*200).astype(int),0,2199),np.clip(((u+5.5)*200).astype(int),0,2199)]; warm=col[:,2].astype(int)-col[:,0]
        ok=np.where(lb==1,(pl==1)&(warm<12),np.where(lb==3,(warm>18)&(pl!=4),pl==lb)); seenP.append(P[ok]);seenC.append(col[ok]);seenL.append(lb[ok])
P=np.vstack(seenP);C=np.vstack(seenC).astype(float);Lb=np.hstack(seenL)
trees={l:(cKDTree(P[Lb==l]),C[Lb==l]) for l in np.unique(Lb)}
def fill(q,gain,sm=12):
    out=np.zeros((len(q),3)); l=L[tuple(q.T)]; p=O+(q+.5)*H
    for k in np.unique(l):
        t,c=trees.get(k,trees[1]); m=l==k; D,i=t.query(p[m],k=min(sm,len(c))); w=1/(D+.04)**2; out[m]=(c[i]*w[...,None]).sum(1)/w.sum(1)[:,None]
    rng=np.random.default_rng(1); return np.clip(out*gain*(1+.05*rng.standard_normal((len(q),1))),0,255)
V=[];UV=[];NR=[];IDX=[];tri=0
def quad(ax,s,k,a0,a1,b0,b1,uvf):
    A,B=[i for i in range(3) if i!=ax]; p=np.zeros((4,3)); p[:,ax]=O[ax]+(k+(1 if s>0 else 0))*H
    p[:,A]=O[A]+np.array([a0,a1,a1,a0])*H; p[:,B]=O[B]+np.array([b0,b0,b1,b1])*H
    nn=np.zeros(3); nn[ax]=s; o=np.cross(p[1]-p[0],p[2]-p[0])@nn>0; i=len(V)*4; V.append(p);UV.append(uvf(p));NR.append(np.tile(nn,(4,1))); IDX.append([i,i+1,i+2,i,i+2,i+3] if o else [i,i+2,i+1,i,i+3,i+2])
def greedy(m,cb):
    m=m.copy(); 
    for a in range(m.shape[0]):
        b=0
        while b<m.shape[1]:
            if not m[a,b]: b+=1; continue
            e=b
            while e<m.shape[1] and m[a,e]: e+=1
            g=a+1
            while g<m.shape[0] and m[g,b:e].all(): g+=1
            m[a:g,b:e]=0; cb(a,g,b,e); b=e
for ax,s,n in dirs:
    f,c=faces[n]; A,B=[i for i in range(3) if i!=ax]
    for lay in range(1,c.max()+1):
        lm=c==lay
        if n in 'FBLR' and lay==1: uvf=lambda p,n=n:uvpic(n,p)
        else:
            q=np.argwhere(lm); col=fill(q,{'U':1.13,'D':.6}.get(n,.8)); im=np.zeros((N[A],N[B],3)); has=np.zeros((N[A],N[B]),bool); im[q[:,A],q[:,B]]=col; has[q[:,A],q[:,B]]=1
            a0,b0=q[:,A].min(),q[:,B].min(); im=im[a0:q[:,A].max()+1,b0:q[:,B].max()+1]; has=has[a0:q[:,A].max()+1,b0:q[:,B].max()+1]
            idx=ni.distance_transform_edt(~has,return_indices=True)[1]; im=im[idx[0],idx[1]].astype(np.uint8); t=2 if lay<3 else 1
            im=np.repeat(np.repeat(im,t,0),t,1); sx,sy=slot(im.shape[0],im.shape[1]) ; atlas[sy:sy+im.shape[1],sx:sx+im.shape[0]]=im.transpose(1,0,2)
            uvf=lambda p,a0=a0,b0=b0,sx=sx,sy=sy,A=A,B=B,t=t:np.stack([sx+((p[:,A]-O[A])/H-a0)*t,sy+((p[:,B]-O[B])/H-b0)*t],1)
        for k in np.where(lm.any((A,B)))[0]: greedy(np.take(lm,k,ax),lambda a,g,b,e:quad(ax,s,k,a,g,b,e,uvf))
V=np.vstack(V);UV=np.vstack(UV)/[AW,AH];NR=np.vstack(NR);IDX=np.hstack(IDX).astype(np.uint32)
g=lambda p:np.stack([p[:,0],p[:,2],-p[:,1]],1).astype(np.float32)
V,NR,UV=g(V),g(NR),UV.astype(np.float32); jpg=cv2.imencode('.jpg',atlas,[1,91])[1].tobytes()
E_=float(sys.argv[2]) if len(sys.argv)>2 else .78
bl=[IDX.tobytes(),V.tobytes(),NR.tobytes(),UV.tobytes(),jpg]; off=0;bv=[];blob=b''
for i,b in enumerate(bl):
    e=dict(buffer=0,byteOffset=len(blob),byteLength=len(b)); 
    if i<4:e['target']=34963 if i==0 else 34962
    bv.append(e); blob+=b+b'\0'*(-len(b)%4)
ac=[dict(bufferView=0,componentType=5125,count=len(IDX),type='SCALAR')]+[dict(bufferView=i,componentType=5126,count=len(V),type=t) for i,t in((1,'VEC3'),(2,'VEC3'),(3,'VEC2'))]
ac[1].update(min=V.min(0).tolist(),max=V.max(0).tolist()); bf=1-E_
js=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name='warden_head')],meshes=[dict(primitives=[dict(attributes=dict(POSITION=1,NORMAL=2,TEXCOORD_0=3),indices=0,material=0)])],
 materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),baseColorFactor=[bf,bf,bf,1],metallicFactor=0,roughnessFactor=1),emissiveTexture=dict(index=0),emissiveFactor=[E_]*3)],
 textures=[dict(source=0,sampler=0)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=[dict(bufferView=4,mimeType='image/jpeg')],accessors=ac,bufferViews=bv,buffers=[dict(byteLength=len(blob))])
j=json.dumps(js).encode(); j+=b' '*(-len(j)%4)
open('model.glb','wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(blob))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(blob),0x004E4942)+blob)
print('tris',len(IDX)//3,'MB',(28+len(j)+len(blob))/1e6)
