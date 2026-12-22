"""Inverse rendering: a signed-distance grid + colour grid rendered along the front, back, left and right axes, fitted to the pictures."""
import torch,numpy as np,cv2,sys,time
import torch.nn.functional as Fn
from scipy import ndimage as ni
from init import *
torch.set_num_threads(2); IT=int(sys.argv[1]); 
L=np.load('init.npz')['lab']; occ0=L>0
sd=lambda o:np.clip((ni.distance_transform_edt(~o)-ni.distance_transform_edt(o)+np.where(o,.5,-.5))*H,-.4,.4).astype(np.float32)
def picg(v,u,flipu=False):
    a=cv2.imread(K+v+'_color.png').astype(np.float32)/255; a=cv2.blur(a,(10,10)); i=((u+5.5)*200).astype(int); j=(2200-(z+.5)*200).astype(int); return a[np.clip(j,0,2199)][:,i].transpose(1,0,2)
def edges(v,u,sgn=1):
    """cost of a depth step between neighbouring cells: cheap on cube edges seen in the picture, dear elsewhere"""
    g=cv2.cvtColor(cv2.imread(K+v+'_color.png'),cv2.COLOR_BGR2GRAY).astype(np.float32); out=[]
    for ax in(0,1):
        k=(1,41) if ax==0 else (41,1)          # average along the edge direction (rows for u-steps)
        s=cv2.blur(g,k[::1]) ; d=np.abs(cv2.Sobel(s,cv2.CV_32F,1 if ax==0 else 0,0 if ax==0 else 1,ksize=3))
        d=d/(cv2.blur(d,(81,81))+5)
        # strongest response within +-4 px of every cell boundary
        d=cv2.dilate(d,np.ones((1,9),np.uint8) if ax==0 else np.ones((9,1),np.uint8))
        if ax==0:
            i=np.round((u+sgn*H/2+5.5)*200).astype(int); j=(2200-(z+.5)*200).astype(int)
        else:
            i=((u+5.5)*200).astype(int); j=np.round(2200-(z+H/2+.5)*200).astype(int)
        e=d[np.clip(j,0,2199)][:,np.clip(i,0,2199)].T
        mx=ni.maximum_filter1d(e,5,axis=ax); e=np.where(e>=mx-1e-6,e,0)
        out.append(torch.tensor(np.clip(np.exp(-2.2*e),.03,1).astype(np.float32)))
    return out
T=torch.tensor
views={ # axis, reversed?, mask, colour, edge weights, gain index
 'front':(1,False,MF,picg('front',x),edges('front',x),0),'back':(1,True,MB,picg('back',-x),edges('back',-x,-1),1),
 'left':(0,True,MS,picg('side',y),edges('side',y),2),'right':(0,False,MS,picg('side',y),edges('side',y),2)}
s=T(sd(occ0)).requires_grad_()
if __name__!='__main__': raise SystemExit
mean={k:np.array(c)/255 for k,c in {1:(135,122,115),2:(135,165,180),3:(55,95,125),4:(80,175,225),5:(95,115,165),6:(170,230,255)}.items()}
idx=ni.distance_transform_edt(L==0,return_indices=True)[1]; Lf=L[tuple(idx)]
c=np.zeros(L.shape+(3,),np.float32); 
for k,v in mean.items(): c[Lf==k]=v
c=T(c).requires_grad_(); g=torch.ones(L.shape+(3,)).requires_grad_()
opt=torch.optim.Adam([dict(params=[s],lr=.005),dict(params=[c],lr=.02),dict(params=[g],lr=.02)],betas=(.8,.99))
box=lambda t:Fn.avg_pool2d(t[None,None],9,1,4)[0,0]
def render(occ,ax,rev,col=None):
    o=occ.flip(ax) if rev else occ; lt=torch.log1p(-o.clamp(max=.9995)); cs=torch.cumsum(lt,ax); tr=torch.exp(cs-lt); w=tr*o
    A=1-torch.exp(cs.select(ax,-1)); sh=[1,1,1]; sh[ax]=-1; t=((torch.arange(o.shape[ax])+.5)*H).view(sh); D=(w*t).sum(ax)/(A+1e-4)
    C=None
    if col is not None: q=col.flip(ax) if rev else col; C=(w[...,None]*q).sum(ax)
    return A,D,C
d0={}
with torch.no_grad():
    for n,(ax,rev,*_) in views.items():
        A,D,_c=render(torch.sigmoid(-s/.02),ax,rev); d0[n]=(D,(A>.5).float())
t0=time.time(); hist={}
for it in range(IT):
    p=it/IT; tau=.035*(1-p)+.015*p; opt.zero_grad(); occ=torch.sigmoid(-s/tau); tot=0; log={}
    for n in (['front','left'],['back','right'],['front','right'],['back','left'])[it%4]:
        ax,rev,M,pc,(eu,ez),gi=views[n]; A,D,C=render(occ,ax,rev,c*g[...,gi:gi+1]); M=T(M.astype(np.float32)); pc=T(pc); wv=.35 if n=='back' else 1.
        A=A.clamp(1e-4,1-1e-4); ls=wv*Fn.binary_cross_entropy(A,M)
        m=(M>.5).float(); lc=((C-pc).abs().mean(-1)*m).mean()
        du=(D[1:]-D[:-1]).abs(); dz=(D[:,1:]-D[:,:-1]).abs(); a=(A.detach()>.6).float()
        le=((eu[:-1]*du*a[1:]*a[:-1]).mean()+(ez[:,:-1]*dz*a[:,1:]*a[:,:-1]).mean())
        r,ma=d0[n]; dm=(D-r).clamp(-.5,.5)*ma*a; ld=(box(dm)**2).mean()
        tot=tot+3*ls+1.0*lc+9*le+25*ld; hist[n]=[round(float(v),4) for v in(ls,lc,le,ld)]
    sm=((s[1:]-s[:-1]).abs().mean()+(s[:,1:]-s[:,:-1]).abs().mean()+(s[:,:,1:]-s[:,:,:-1]).abs().mean())
    sy=(s-s.flip(0)).abs().mean(); tot=tot+.05*sm+.6*sy+.02*((g-1)**2).mean()
    tot.backward(); opt.step()
    with torch.no_grad(): s.clamp_(-.4,.4); c.clamp_(0,1); g.clamp_(.3,1.7)
    if it%40==39 and it<IT-60:
        with torch.no_grad(): s.copy_(.5*s+.5*T(sd(s.numpy()<0)))
    if it%20==0 or it==IT-1: print(it,round(time.time()-t0),round(float(tot),4),hist,flush=True)
o=s.detach().numpy()<0
lb,n=ni.label(o); sz=ni.sum(o,lb,range(1,n+1)); o=np.isin(lb,1+np.where(sz>150)[0]); print('changed',(o!=occ0).sum(),'comps',n)
np.savez_compressed('fit.npz',lab=np.where(o,Lf,0).astype(np.uint8))
