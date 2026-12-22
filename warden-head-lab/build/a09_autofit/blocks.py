"""Clean-up: snap the fitted surface to the cut planes that the fit itself found, part by part (irregular blocks, ~0.19 units)."""
import sys,numpy as np
from scipy import ndimage as ni
from init import *
L=np.load(sys.argv[1])['lab'].astype(int); L0=np.load('init.npz')['lab'].astype(int); occ=L>0
m=(z>9.7)[None,None]&(L0>0)&~occ; L[m]=L0[m]; occ=L>0
Xs,Ys,Zs=np.meshgrid(x,y,z,indexing='ij'); P=np.zeros_like(L)
idx=ni.distance_transform_edt(L0==0,return_indices=True)[1]; Q=np.where(L0>0,L0,L0[tuple(idx)])
P[Q==1]=1; P[(Q==1)&(Zs>6.6)]=2; P[(Q==1)&(Zs<6.0)]=3; P[(Q==1)&(Zs<6.0)&(Ys>.1)]=4
P[(Q==2)&(Xs>0)]=5; P[(Q==2)&(Xs<0)]=6
P[(Q==3)]=7; P[(Q==3)&(Ys>.3)]=8; P[(Q==3)&(Zs>4.0)&(Ys<.3)]=9; P[(Q==3)&(abs(Xs)>.85)&(Zs<2.9)&(Ys<.3)]=10
P[Q==4]=11; P[Q==5]=12; P[Q==6]=13
def cuts(h,lo,hi,a=3,b=5):  # dynamic programme: planes a..b cells apart collecting the most step area
    n=len(h); h=h/(h.mean()+1e-9); best=np.full(n,-1e9); prev=np.full(n,-1)
    for i in range(n):
        if i<=lo+1: best[i]=h[i]; continue
        for s in range(a,b+1):
            if i-s>=0 and best[i-s]+h[i]-.35*(s!=4)>best[i]: best[i]=best[i-s]+h[i]-.35*(s!=4); prev[i]=i-s
    i=min(n-1,hi)+int(np.argmax(best[min(n-1,hi):min(n-1,hi)+5])); r=[]
    while i>=0: r.append(i); i=prev[i]
    return sorted(set([0]+r+[n-1]))
out=np.zeros_like(L); core=ni.binary_erosion(occ,iterations=4); out[core]=L[core]
for p in range(1,14):
    if p in(11,13): m=(P==p)&occ; m=ni.binary_opening(ni.binary_closing(m,iterations=1),iterations=1); 
    M=(P==p)
    if p in(11,13):
        m0=(L0>0)&M; out[m0]=L0[m0]; continue   # bands and eyes: keep the simple start shape, the fit only frays them
    o=occ&M
    if not o.any(): continue
    ids=[]
    for ax in range(3):
        f=np.diff(occ.astype(int),axis=ax,prepend=0)!=0; f&=ni.binary_dilation(M,iterations=1)
        h=f.sum(tuple(i for i in range(3) if i!=ax)).astype(float); w=np.where(o.any(tuple(i for i in range(3) if i!=ax)))[0]
        c=cuts(h,w[0],w[-1]+1); ids.append(np.searchsorted(c,np.arange(L.shape[ax]),side='right')-1)
        if ax<2: print(p,'xyz'[ax],[round(float(([X0,Y0,Z0][ax]+k*H)),2) for k in c if w[0]-2<=k<=w[-1]+2])
    n=[i.max()+1 for i in ids]; cell=(ids[0][:,None,None]*n[1]+ids[1][None,:,None])*n[2]+ids[2][None,None,:]
    N=np.prod(n); tot=np.bincount(cell.ravel(),minlength=N); fo=np.bincount(cell[occ],minlength=N)/np.maximum(tot,1); fp=np.bincount(cell[o],minlength=N)/np.maximum(tot,1)
    # which part owns a cell: at least a fifth of the filled volume
    if p in(1,3,4,9,12): fi=np.bincount(cell[L0>0],minlength=N)/np.maximum(tot,1); fq=np.bincount(cell[(L0>0)&M],minlength=N)/np.maximum(tot,1); fo=.3*fo+.7*fi; fp=.3*fp+.7*fq  # thin plates: the fit frays them, lean on the start shape
    good=(fo>.45)&(fp>.2*fo); g=good[cell]; w=g&((out==0)|M); lab={1:1,2:1,3:1,4:1,5:2,6:2,7:3,8:3,9:3,10:3,12:5}[p]; out[w&~((L0==4)|(L0==6))]=lab
lb,k=ni.label(out>0,np.ones((3,3,3))); sz=np.bincount(lb.ravel()); out[(sz[lb]<60)]=0
print('voxels',(L>0).sum(),'->',(out>0).sum()); np.savez_compressed('blocks.npz',lab=out.astype(np.uint8))
