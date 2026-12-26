"""Exposed block faces -> merged rectangles."""
import numpy as np
from vox import C
OTH={0:(1,2),1:(0,2),2:(0,1)}
def faces(occ,maxc=14):
    """returns list of (axis,sign,cells[N,3],quad_id[N],quads[(plane,a0,a1,b0,b1)...]) for each direction"""
    out=[]; pad=np.pad(occ,1)
    for ax in range(3):
        for sg in(1,-1):
            ex=occ&~np.roll(pad,-sg,ax)[1:-1,1:-1,1:-1]; cells=[];qi=[];Q=[]
            for i in np.flatnonzero(ex.any(OTH[ax])):
                f=np.take(ex,i,ax).copy(); A,B=f.shape
                for u in np.flatnonzero(f.any(1)):
                    v=0
                    while v<B:
                        if not f[u,v]: v+=1; continue
                        v1=v
                        while v1<B and f[u,v1] and v1-v<maxc: v1+=1
                        u1=u+1
                        while u1<A and u1-u<maxc and f[u1,v:v1].all(): u1+=1
                        f[u:u1,v:v1]=False; a,b=np.meshgrid(np.arange(u,u1),np.arange(v,v1),indexing='ij'); c=np.zeros((a.size,3),int); c[:,ax]=i; c[:,OTH[ax][0]]=a.ravel(); c[:,OTH[ax][1]]=b.ravel()
                        cells.append(c); qi.append(np.full(a.size,len(Q))); Q.append((i+(sg>0),u,u1,v,v1)); v=v1
            if Q: out.append((ax,sg,np.concatenate(cells),np.concatenate(qi),np.array(Q)))
    return out
