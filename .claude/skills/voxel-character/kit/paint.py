"""Blocks -> painted surface. Every colour is mixed here from the material list; no picture is copied."""
import numpy as np
from scipy import ndimage as ni
import vox
OTH={0:(1,2),1:(0,2),2:(0,1)}
def faces(occ,maxc=14):
    """exposed block faces merged into rectangles: (axis, sign, cells[N,3], rectangle of each cell[N], rectangles[(plane,a0,a1,b0,b1)])"""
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
R1=np.random.RandomState(1).randn(64,64,64).astype(np.float32); R2=ni.gaussian_filter(np.random.RandomState(2).randn(64,64,64),1,mode='wrap').astype(np.float32); R2/=R2.std()
def cellrand(p,s): i=np.floor(p/s+.013).astype(int)%64; return R1[i[...,0],i[...,1],i[...,2]]
def smooth(p,s): return ni.map_coordinates(R2,((p/s)%63).reshape(-1,3).T,order=1).reshape(p.shape[:-1])
def mix(p,mat,tint,ax,c):
    """paint for texels at local positions p[cells,s,s,3]"""
    kind=np.array(vox.KIND)[mat]; P=np.array(vox.RGB,np.float32); h=(p[...,1] if ax==0 else p[...,0]); v=p[...,2] if ax!=2 else p[...,1]; col=np.broadcast_to((P[mat]*tint[:,None])[:,None,None,:],p.shape).copy(); m=np.ones(p.shape[:-1],np.float32)
    k=kind=='metal'
    if k.any(): q=p[k]; a=smooth(q,.9); b=smooth(q+9,.35); m[k]=1+.085*a+.05*b+.035*cellrand(q,.2)+.03*cellrand(q,.034)-.16*np.clip(b-1.45,0,1)+.10*np.clip(a*b-1.2,0,1)
    k=kind=='mail'
    if k.any():
        a=h[k]/.4; b=v[k]/.36; row=np.floor(b); a=a+.5*(row%2); r=np.hypot(a-np.floor(a)-.5,(b-row-.5)*.9); r2=np.hypot(a+.5-np.floor(a+.5)-.5,(b+.5-np.floor(b+.5)-.5)*.9)
        ring=np.clip(1-np.abs(r-.36)/.12,0,1); ring2=np.clip(1-np.abs(r2-.36)/.12,0,1); m[k]=.34+1.15*np.maximum(ring,.62*ring2)*(1+.25*(b-row-.5))+.05*cellrand(p[k],.034)
    k=kind=='fur'
    if k.any(): q=p[k]; m[k]=1+.10*cellrand(q*np.array([1,1,.25]),.034)+.06*smooth(q,.5)+(.10*((q[...,2]/c)%1-.5) if ax!=2 else 0)
    k=kind=='leather'
    if k.any(): q=p[k]; m[k]=1+.10*smooth(q,.6)+.06*smooth(q+5,.2)+.05*cellrand(q,.034)+.03*cellrand(q,.2)
    k=np.isin(kind,('cloth','skin'))
    if k.any(): q=p[k]; m[k]=1+np.where((kind[k]=='skin')[:,None,None],.6,1.)*(.12*smooth(q,.8)+.06*cellrand(q,.034))
    k=kind=='wood'
    if k.any(): q=p[k]; pl=np.floor((q[...,0]+5.8)/1.4); s=q*np.array([1,1,.12]); m[k]=1+.13*np.sin(pl*37.7)+.10*cellrand(s,.05)+.06*smooth(s,.3)
    k=kind=='crystal'
    if k.any(): q=p[k]; m[k]=1+.07*smooth(q,.8)+.05*cellrand(q,.2); w=np.clip(.35+.25*smooth(q+3,1.1)+.5*(np.abs(q[...,0])<.2),0,1)[...,None]; col[k]=(col[k]*(1-w)+np.array([225,250,255])*w)*np.array([.62,.90,1.])
    k=kind=='plain'
    if k.any(): m[k]=1+.04*smooth(p[k],.5)
    return col*m[...,None]
def surface(g,PP,decal=None):
    """yields (axis, sign, cells, rect ids, rects, colour[N,PP,PP,3], glow[N,PP,PP], edge tilt[N,PP,PP,2]) for one piece; also returns its origin"""
    c=g.c; o=np.pad(g.m,2); occ=ni.binary_fill_holes(o>0); lo=g.lo-2*c
    if not occ.any(): return lo,[]
    near=ni.distance_transform_edt(o==0,return_distances=False,return_indices=True); mm=o[tuple(near)]; tt=np.pad(g.t,2,mode='edge')[tuple(near)]; f=.2/c
    blur=ni.gaussian_filter(occ.astype(np.float32),2.2*f)*.55+ni.gaussian_filter(occ.astype(np.float32),5*f)*.45; crystal=np.array([k=='crystal' for k in vox.KIND]); glowm=np.array(vox.GLOW,np.float32); names=np.array(vox.MATS); out=[]; oo=np.pad(occ,1)
    for ax,sg,cells,qi,Q in faces(occ):
        o1,o2=OTH[ax]; s=(np.arange(PP)+.5)/PP; N=len(cells); p=np.broadcast_to((lo+cells*c)[:,None,None,:],(N,PP,PP,3)).copy(); p[...,ax]+=c*(sg>0); p[...,o1]+=c*s[None,:,None]; p[...,o2]+=c*s[None,None,:]
        mat=mm[tuple(cells.T)]; tint=tt[tuple(cells.T)]; col=np.concatenate([mix(p[i:i+30000],mat[i:i+30000],tint[i:i+30000],ax,c) for i in range(0,N,30000)]).astype(np.float32); glow=np.maximum(glowm[mat],crystal[mat])[:,None,None]*np.ones((1,PP,PP),np.float32)
        if decal: decal(g.name,p,names[mat],ax,sg,col,glow)
        # raised rims catch light, inner corners go dark, and the edge tilt goes into the normal map as a softened corner
        E=np.zeros((N,PP,PP),np.float32); nx=np.zeros((N,PP,PP,2),np.float32); up=np.zeros(3,int); up[ax]=sg; c1=cells+1
        for k,oax in enumerate((o1,o2)):
            for sd in(1,-1):
                d=np.zeros(3,int); d[oax]=sd; conc=oo[tuple((c1+d+up).T)]; conv=~oo[tuple((c1+d).T)]&~conc; dist=(1-s if sd>0 else s)*.2; sh=[1,1,1]; sh[k+1]=PP
                rim=(dist<max(.034,.2/PP*.51)).astype(np.float32).reshape(sh); w2=np.clip(1-dist/.11,0,1).reshape(sh); E+=conv[:,None,None]*rim*.13-conc[:,None,None]*w2*.30; nx[...,k]+=sd*conv[:,None,None]*rim*.55
        q=np.array([.2,.8]); e=np.zeros((N,2,2,3)); e[:]=(cells-.5)[:,None,None,:]; e[...,ax]+=(sg>0)+sg*.9; e[...,o1]+=q[None,:,None]; e[...,o2]+=q[None,None,:]
        b=ni.map_coordinates(blur,e.reshape(-1,3).T,order=1,mode='nearest').reshape(N,2,2); w=(s-.2)/.6; b=b[:,:1]*(1-w)[None,:,None]+b[:,1:]*w[None,:,None]; b=b[...,:1]*(1-w)[None,None,:]+b[...,1:]*w[None,None,:]
        ao=np.clip(1.12-(b-.26)*1.5,.42,1.12)*(1.10 if ax==2 and sg>0 else .66 if ax==2 else 1.)*(1+E); ao=ao*(1-glow)+glow*np.maximum(ao,1)
        out.append((ax,sg,cells,qi,Q,np.clip(col*ao[...,None],0,250).astype(np.uint8),(np.clip(glow,0,1)*255).astype(np.uint8),nx))
    return lo,out
