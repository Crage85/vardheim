"""Block sculpting. Axes while sculpting: x = character's LEFT, y = BACK (so the face looks toward -y), z = UP from the ground.
A character file does `from vox import *`, declares joints with joint(), then fills G() grids that hang on those joints."""
import sys,importlib.util,numpy as np
from pathlib import Path
AB=np.abs; I=np.interp
C=.2                 # default block size in units
J={}                 # joint -> (parent, pivot in picture pose, 3x3 rotation in picture pose)
grids={}             # piece name -> G
MATS=['none']; RGB=[(0,0,0)]; KIND=['none']; GLOW=[0.]; M={'none':0}
def material(name,rgb,kind,glow=0.):
    """kind: metal mail fur leather cloth wood crystal skin plain. It picks how the paint is mixed. glow 0..1 stays lit in the dark."""
    if name in M: i=M[name]; RGB[i],KIND[i],GLOW[i]=rgb,kind,glow
    else: M[name]=len(MATS); MATS.append(name); RGB.append(rgb); KIND.append(kind); GLOW.append(glow)
for n,c,k in(('steel',(118,126,135),'metal'),('trim',(158,162,168),'metal'),('steel_d',(98,107,117),'metal'),('iron',(124,130,136),'metal'),('gold',(226,185,110),'metal'),('bone',(178,166,142),'metal'),('mail',(84,89,96),'mail'),
             ('fur',(112,96,82),'fur'),('fur_l',(142,127,112),'fur'),('hair',(150,112,62),'fur'),('leather',(82,60,47),'leather'),('belt',(88,62,48),'leather'),('tunic',(84,64,55),'leather'),('tan',(136,115,92),'leather'),('glove',(62,46,36),'leather'),('boot',(98,70,53),'leather'),
             ('cloth',(46,43,36),'cloth'),('wood',(128,97,72),'wood'),('blade',(170,225,245),'crystal'),('skin',(176,132,104),'skin'),('blue',(111,160,185),'plain'),('white',(225,225,220),'plain'),('dark',(30,28,26),'plain')): material(n,c,k)
material('eye',(255,190,90),'plain',1.)
def rot(ax,d):
    c,s=np.cos(np.radians(d)),np.sin(np.radians(d)); return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])
def aim(p,q,front=(0,-1,0)):
    """rotation for a limb that runs from point p to point q, both read from the pictures. front = the way the limb's own front (-y) should face.
    For a weapon, which grows along +z, swap p and q: aim(tip, grip, the way the edge faces)."""
    z=np.array(p,float)-np.array(q,float); z/=np.linalg.norm(z); y=-np.array(front,float); y-=y@z*z; y/=np.linalg.norm(y); return np.stack([np.cross(y,z),y,z],1)
def blocks(size):
    """default block size for pieces made after this call"""
    global C; C=size
def joint(name,parent,pos,R=None):
    """pos and R are where the joint sits in the PICTURE pose. Inside a limb's own space the limb always hangs straight down (-z)."""
    J[name]=(parent,np.array(pos,float),np.eye(3) if R is None else np.asarray(R,float))
def below(name,d):
    """world point d units down the limb that hangs on joint `name`"""
    return J[name][1]+J[name][2]@np.array([0,0,-d],float)
class G:
    """A box of blocks on one joint. Coordinates are relative to that joint, in the limb's own space. Later puts overwrite earlier ones."""
    def __init__(s,name,bone,x,y,z,seed=0,c=None):
        s.c=c or C; s.name,s.bone=name,bone; s.lo=np.array([np.floor(v[0]/s.c+1e-6) for v in(x,y,z)])*s.c; hi=np.array([np.ceil(v[1]/s.c-1e-6) for v in(x,y,z)])*s.c
        s.n=np.round((hi-s.lo)/s.c).astype(int); s.m=np.zeros(s.n,np.uint8); s.t=np.ones(s.n,np.float32); s._ax(); s.seed=seed+len(name); grids[name]=s
    def _ax(s): s.x,s.y,s.z=np.meshgrid(*[s.lo[k]+(np.arange(s.n[k])+.5)*s.c for k in range(3)],indexing='ij'); s.i=np.indices(s.n)
    def put(s,where,mat,tint=1.):
        """fill the blocks where the condition is true; tint >1 lighter, <1 darker"""
        k=np.broadcast_to(where,s.m.shape); s.m[k]=M[mat]; s.t[k]=np.broadcast_to(tint,s.m.shape)[k]
    def cut(s,where): s.m[np.broadcast_to(where,s.m.shape)]=0
    def noise(s,kx=1,ky=1,kz=1,q=0):
        """random 0..1 per brick of kx*ky*kz blocks"""
        T=np.random.RandomState(q+7).rand(97,89,83); return T[(s.i[0]//kx)%97,(s.i[1]//ky)%89,(s.i[2]//kz)%83]
    def strand(s,L=3,q=0):
        """random 0..1 per hanging tuft: 1 block wide, L blocks long, staggered"""
        r=np.random.RandomState(q+3); O=r.randint(0,9,(97,89)); T=r.rand(97,89,83); a,b,c=s.i; o=O[a%97,b%89]; return T[a%97,b%89,((c+o)//L)%83]
    def fur(s,f,mat='fur',amp=.45,L=3,q=0,mask=True):
        """f = distance-like field (<0 inside). Tufts stick out by up to amp and vary in tone."""
        n=s.strand(L,q); s.put((f<n*amp)&mask,mat,.58+.78*s.strand(L,q+50)**1.35+.2*(s.noise(q=q)-.5))
    def scatter(s,on,mat,share=.05,size=(1,1,1),tint=1.,q=0):
        """turn about this share of the blocks made of material `on` (a name or a list) into `mat`, in patches of size blocks: rivets, rust, moss, spots"""
        s.put(np.isin(s.m,[M[k] for k in([on] if isinstance(on,str) else on)])&(s.noise(*size,q=q+31)<share),mat,tint)
    def bar(s,p,q,r,mat,tint=1.):
        """square rod of half-width r from p to q"""
        p,q=np.array(p,float),np.array(q,float); d=q-p; L=np.linalg.norm(d); d/=L; X=np.stack([s.x,s.y,s.z],-1)-p; u=X@d; r2=np.abs(X-u[...,None]*d).max(-1); s.put((u>0)&(u<L)&(r2<r),mat,tint)
def sec(x,y,a,bf,bb=None,p=2.4):
    """distance-like field of a rounded-box cross-section: <0 inside. a half-width, bf half-depth to the front, bb to the back, p 2=ellipse..4=boxy"""
    b=np.where(y<0,bf,bf if bb is None else bb); r=(np.abs(x/a)**p+np.abs(y/b)**p)**(1/p); return (r-1)*np.minimum(a,b)
def ball(x,y,z,a,b,c,p=2): 
    """<1 inside an ellipsoid"""
    return (np.abs(x/a)**p+np.abs(y/b)**p+np.abs(z/c)**p)**(1/p)
def mirror(src,name,bone):
    """copy a right-side piece to the left side"""
    s=grids[src]; g=object.__new__(G); g.__dict__.update(s.__dict__); g.name,g.bone=name,bone; g.m=s.m[::-1].copy(); g.t=s.t[::-1].copy(); g.lo=s.lo.copy(); g.lo[0]=-(s.lo[0]+s.n[0]*s.c); g._ax(); g.mirror=src; grids[name]=g; return g
def coarse(k=2):
    """swap every piece for one with blocks k times bigger (a far-away version)"""
    for n,g in list(grids.items()):
        c=g.c*k; lo=np.floor(g.lo/c+1e-6)*c; off=np.round((g.lo-lo)/g.c).astype(int); N=np.ceil((off+g.n)/k).astype(int); m=np.zeros(N*k,np.uint8); t=np.ones(N*k,np.float32); sl=tuple(slice(o,o+q) for o,q in zip(off,g.n)); m[sl]=g.m; t[sl]=g.t
        f=lambda a:a.reshape(N[0],k,N[1],k,N[2],k).transpose(0,2,4,1,3,5).reshape(*N,-1); a,b=f(m),f(t); full=(a>0).sum(-1); best=np.zeros((*N,len(MATS)),np.int16)
        for q in np.unique(a): 
            if q: best[...,q]=(a==q).sum(-1)
        need=.5*np.median(full[full>0]) if (full>0).any() else 1   # thin pieces never fill a whole block, so judge each piece by its own typical block
        g.m=np.where(full>=need,best.argmax(-1),0).astype(np.uint8); g.t=((b*(a>0)).sum(-1)/np.maximum(full,1)).astype(np.float32); g.t[full==0]=1; g.c,g.lo,g.n=c,lo,N; g._ax()
def load(folder):
    """run <folder>/source/character.py and return its settings"""
    p=Path(folder)/'source'/'character.py'
    if not p.exists(): sys.exit(f'No character file at {p}')
    sys.path.insert(0,str(p.parent)); s=importlib.util.spec_from_file_location('character',p); m=importlib.util.module_from_spec(s); m.HERE=p.parent; s.loader.exec_module(m)
    for g in grids.values():
        if g.bone not in J: sys.exit(f'Piece {g.name} hangs on joint {g.bone}, which was never declared with joint()')
    return m
