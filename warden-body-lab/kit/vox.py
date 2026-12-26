"""Small block-sculpting kit. Units: 32 sheet pixels = 1 unit, one block = 0.2 units. x = character's left, y = back, z = up."""
import numpy as np
C=.2
MATS=['none','steel','trim','steel_d','mail','fur','fur_l','leather','belt','cloth','tunic','tan','bone','gold','rune','blade','wood','blue','white','dark','glove','boot','iron']
M={n:i for i,n in enumerate(MATS)}
grids={}
class G:
    def __init__(s,name,bone,x,y,z,seed=0):
        s.name,s.bone=name,bone; s.lo=np.array([np.floor(v[0]/C+1e-6) for v in(x,y,z)])*C; hi=np.array([np.ceil(v[1]/C-1e-6) for v in(x,y,z)])*C
        s.n=np.round((hi-s.lo)/C).astype(int); s.m=np.zeros(s.n,np.uint8); s.t=np.ones(s.n,np.float32)
        ax=[s.lo[k]+(np.arange(s.n[k])+.5)*C for k in range(3)]; s.x,s.y,s.z=np.meshgrid(*ax,indexing='ij'); s.i=np.indices(s.n); s.rng=np.random.RandomState(seed+len(name)); grids[name]=s
    def put(s,k,mat,t=1.):
        k=np.broadcast_to(k,s.m.shape); s.m[k]=M[mat]; s.t[k]=np.broadcast_to(t,s.m.shape)[k]
    def cut(s,k): s.m[np.broadcast_to(k,s.m.shape)]=0
    def noise(s,kx=1,ky=1,kz=1,q=0):
        """random value per little brick of blocks"""
        T=np.random.RandomState(q+7).rand(97,89,83); return T[(s.i[0]//kx)%97,(s.i[1]//ky)%89,(s.i[2]//kz)%83]
    def strand(s,L=3,q=0):
        """random value per hanging tuft: 1 block wide, L blocks long, staggered"""
        r=np.random.RandomState(q+3); O=r.randint(0,9,(97,89)); T=r.rand(97,89,83); a,b,c=s.i; o=O[a%97,b%89]; return T[a%97,b%89,((c+o)//L)%83]
    def fur(s,f,mat='fur',amp=.45,L=3,q=0,mask=True):
        """f = signed distance-like field (<0 inside). Tufts stick out by up to amp."""
        n=s.strand(L,q); s.put((f<n*amp)&mask,mat,.58+.78*s.strand(L,q+50)**1.35+.2*(s.noise(q=q)-.5))
def I(z,zs,vs): return np.interp(z,zs,vs)
def sec(x,y,a,bf,bb=None,p=2.4):
    """distance-like field of a rounded-box cross-section: <0 inside"""
    b=np.where(y<0,bf,bf if bb is None else bb); r=(np.abs(x/a)**p+np.abs(y/b)**p)**(1/p); return (r-1)*np.minimum(a,b)
def mirror(src,name,bone):
    s=grids[src]; g=object.__new__(G); g.__dict__.update(s.__dict__); g.name,g.bone=name,bone; g.m=s.m[::-1].copy(); g.t=s.t[::-1].copy(); g.lo=s.lo.copy(); g.lo[0]=-(s.lo[0]+s.n[0]*C); g.mirror=src; grids[name]=g; return g
