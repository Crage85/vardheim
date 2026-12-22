"""Smooth light head geometry, Blender space (x left, -y front, z up). Returns list of parts (name, material, verts, faces)."""
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
P=[]
CY=.1
def add(n,mat,v,f): P.append((n,mat,np.asarray(v,float),[tuple(int(i) for i in q) for q in f]))
def tab(z,rows):
    r=np.array(sorted(rows)); 
    from scipy.interpolate import PchipInterpolator as I
    return [I(r[:,0],r[:,k])(np.clip(z,r[0,0],r[-1,0])) for k in range(1,r.shape[1])]
def ringpt(th,a,yf,yb,n=2.,cy=None):
    # th 0 front(-y), 90 = +x, 180 back
    s,c=np.sin(th),np.cos(th); cy=(np.clip(CY,yf+.02,yb-.02) if cy is None else cy)
    e=2/n; x=a*np.sign(s)*abs(s)**e; k=abs(c)**e
    y=np.where(c>=0,cy-(cy-yf)*k,cy+(yb-cy)*k); return x,y
def loft(n,mat,rows,zs,seg=40,ne=2.,mid=False,cap=True):
    zs=list(zs); a,yf,yb,*cc=tab(np.asarray(zs,float),rows); th=np.linspace(0,2*np.pi,seg,endpoint=False); v=[];f=[]
    for i,z in enumerate(zs):
        x,y=ringpt(th,a[i],yf[i],yb[i],ne,cc[0][i] if cc else (yf[i]+yb[i])/2 if mid else None); v+=list(zip(x,y,[z]*seg))
    m=len(zs)
    for i in range(m-1):
        for j in range(seg):
            k=(j+1)%seg; f.append((i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j) if zs[1]>zs[0] else (i*seg+k,i*seg+j,(i+1)*seg+j,(i+1)*seg+k))
    if cap:
        for i,flip in((0,1),(m-1,0)):
            c=len(v); q=np.array(v[i*seg:(i+1)*seg]).mean(0); v.append(tuple(q))
            up=(zs[1]>zs[0])
            for j in range(seg):
                k=(j+1)%seg; t=(i*seg+k,i*seg+j,c) if flip else (i*seg+j,i*seg+k,c); f.append(t if up else t[::-1])
    add(n,mat,v,f)
def tube(n,mat,pts,seg=14,sq=2.,mirror=False):
    # pts: (x,y,z,r_inplane,r_depth) ; section spans in-plane normal (xz) and y
    p=np.array(pts,float); from scipy.interpolate import PchipInterpolator as I
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:3],axis=0),axis=1))]; T=np.linspace(0,t[-1],max(len(p)*2+2,6)); q=I(t,p)(T); d=I(t,p).derivative()(T)[:,:3]
    v=[];f=[]
    for i in range(len(T)):
        dx,dz=d[i,0],d[i,2]; l=np.hypot(dx,dz); nx,nz=dz/l,-dx/l
        for j in range(seg):
            a=2*np.pi*j/seg; c,s=np.cos(a),np.sin(a); c=np.sign(c)*abs(c)**(2/sq); s=np.sign(s)*abs(s)**(2/sq)
            v.append((q[i,0]+nx*q[i,3]*c,q[i,1]+q[i,4]*s,q[i,2]+nz*q[i,3]*c))
    for i in range(len(T)-1):
        for j in range(seg): k=(j+1)%seg; f.append((i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j))
    f.append(tuple(range(seg))[::-1]); f.append(tuple((len(T)-1)*seg+j for j in range(seg)))
    add(n,mat,v,f)
def mirror(k=1):
    for n,mat,v,f in P[-k:]: 
        w=v.copy(); w[:,0]*=-1; P.append((n+'_R',mat,w,[q[::-1] for q in f]))
def box(n,mat,c,s,yaw=0.,bev=.0):
    v=np.array([(x,y,z) for x in(-.5,.5) for y in(-.5,.5) for z in(-.5,.5)])*s; r=np.array([[np.cos(yaw),-np.sin(yaw),0],[np.sin(yaw),np.cos(yaw),0],[0,0,1]])
    add(n,mat,v@r.T+c,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
def plate(n,mat,poly,rows,ne=2.,by='y',thick=.12,grid=.22,out=0.):
    """poly in (y,z) [side view, +x half] or (x,z) [front view, front half] or ('t' degrees,z); laid on ring surface, given thickness"""
    zz=np.linspace(*[min(r[0] for r in rows),max(r[0] for r in rows)],200)
    def S(th,z):
        a,yf,yb=tab(z,rows); return ringpt(th,a+out,yf-out,yb+out,ne)
    def inv(q,z):
        if by=='t': return np.radians(q)
        t=np.linspace(-np.pi/2,np.pi/2,721) if by=='x' else np.linspace(0,np.pi,721)
        x,y=S(t,np.full_like(t,z)); return np.interp(q,x,t) if by=='x' else np.interp(q,y,t)
    R=2.; pts=[]
    m=len(poly)
    for i in range(m):   # densify boundary
        a,b=np.array(poly[i],float),np.array(poly[(i+1)%m],float); A=np.array([inv(*a)*R,a[1]]);B=np.array([inv(*b)*R,b[1]]); k=max(1,int(np.ceil(np.linalg.norm(B-A)/grid)))
        for j in range(k): q=a+(b-a)*j/k; pts.append((inv(*q)*R,q[1]))
    B=np.array(pts); nb=len(B); lo,hi=B.min(0),B.max(0)
    from matplotlib.path import Path as MP
    g=np.stack(np.meshgrid(np.arange(lo[0]+grid/2,hi[0],grid),np.arange(lo[1]+grid/2,hi[1],grid)),-1).reshape(-1,2)
    g=g[MP(B).contains_points(g)]; 
    if len(g): g=g[np.min(np.linalg.norm(g[:,None]-B[None],axis=2),1)>grid*.45]
    al=np.vstack([B,g]); vo,_,fa,_,_,_=delaunay_2d_cdt([Vector(p) for p in al],[(i,(i+1)%nb) for i in range(nb)],[],1,1e-6)
    vo=np.array([tuple(p) for p in vo]); 
    be={} 
    x,y=S(vo[:,0]/R,vo[:,1]); v=np.c_[x,y,vo[:,1]]
    e=1e-3; x1,y1=S(vo[:,0]/R+e,vo[:,1]);x2,y2=S(vo[:,0]/R,vo[:,1]+e); N=np.cross(np.c_[x1,y1,vo[:,1]]-v,np.c_[x2,y2,vo[:,1]+e]-v); N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
    N*=np.sign((N*np.c_[x,y-CY,0*x]).sum(1))[:,None]
    f=[]
    for t in fa:
        t=list(t); n_=np.cross(v[t[1]]-v[t[0]],v[t[2]]-v[t[0]]); 
        if n_@N[t].sum(0)<0: t=t[::-1]
        f.append(tuple(t))
    for t in f:
        for i in range(3): be[(t[i],t[(i+1)%3])]=1
    M=len(v); full=np.vstack([v,v-N*thick]); F=f+[tuple(i+M for i in t[::-1]) for t in f]
    for (a,b) in be:
        if (b,a) not in be: F.append((b,a,a+M,b+M))
    add(n,mat,full,F)

def build():
    P.clear()
    DOME=[(6.2,1.76,-2.1,2.25),(6.9,1.7,-2.08,2.17),(7.3,1.62,-1.99,2.08),(7.6,1.5,-1.86,1.95),(7.9,1.29,-1.64,1.72),(8.1,1.06,-1.36,1.45),(8.25,.78,-1.0,1.08),(8.36,.4,-.5,.55),(8.4,.02,-.02,.04)]
    loft('dome','steel',DOME,[6.5,6.8,7.05,7.3,7.5,7.7,7.87,8.0,8.1,8.18,8.25,8.31,8.36,8.39,8.4],64,2.15)
    # crest ridge + nasal
    L=[(-2.47,4.68),(-2.44,4.88),(-2.40,5.4),(-2.33,6.),(-2.29,6.5),(-2.23,7.),(-2.12,7.45),(-1.93,7.8),(-1.6,8.1),(-1.15,8.33),(-.6,8.49),(0,8.55),(.6,8.51),(1.15,8.36),(1.6,8.13),(1.95,7.8),(2.14,7.4),(2.24,6.95),(2.3,6.4),(2.3,5.9),(2.3,5.2),(2.34,4.75),(2.42,4.5)]
    L=np.array(L); d=np.gradient(L,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; I=L+np.c_[d[:,1],-d[:,0]]*.24; v=[];f=[]
    for i in range(len(L)):
        w=.11 if i==0 else (.29 if i<20 else .29); v+=[(-w,*L[i]),(w,*L[i]),(w,*I[i]),(-w,*I[i])]
    for i in range(len(L)-1):
        for j in range(4): f.append((4*i+(j+1)%4,4*i+j,4*i+4+j,4*i+4+(j+1)%4))
    f+=[(0,1,2,3),tuple(4*(len(L)-1)+j for j in(3,2,1,0))]; f=[q[::-1] for q in f] ; add('ridge','steel',v,f)
    BAND=[(5.9,1.92,-2.2,2.33),(6.7,1.88,-2.17,2.33)]
    plate('band_f','steel',[(-90,6.02),(90,6.02),(90,6.6),(-90,6.6)],BAND,2.15,'t',.22,.3); plate('band_b','steel',[(90,6.02),(270,6.02),(270,6.6),(90,6.6)],BAND,2.15,'t',.22,.3)
    WB=[(4.1,1.86,-2.2,2.58),(4.3,1.9,-2.2,2.52),(4.55,1.92,-2.2,2.36),(4.9,1.88,-2.2,2.27),(5.5,1.85,-2.2,2.24),(6.1,1.83,-2.2,2.24)]
    plate('neckguard','steel',[(k,z) for k,z in (lambda h:h+[(360-t,z) for t,z in h[::-1]])([(88,6.06),(88,5.35),(98,5.3),(99.5,4.72),(107,4.5),(112,4.32),(117,4.3),(117,4.14)])],WB,2.3,'t',.14,.25)
    WC=[(3.5,1.52,-2.28,2.2),(3.9,1.7,-2.28,2.2),(4.2,1.81,-2.28,2.2),(4.6,1.87,-2.28,2.2),(5.,1.87,-2.28,2.2),(6.1,1.84,-2.2,2.2)]
    plate('cheek','steel',[(-1.74,3.58),(-1.1,3.58),(-.75,3.92),(-.25,4.33),(-.05,4.5),(.11,4.5),(.11,6.06),(-1.35,6.06),(-1.35,5.42),(-.85,5.42),(-.62,5.5),(-1.05,5.23),(-1.42,4.98),(-1.74,4.85)],WC,2.1,'y',.11,.24); mirror()
    WM=[(5.,1.86,-2.25,2.2),(6.1,1.84,-2.2,2.2)]
    plate('mask','steel',[(.2,5.06),(1.22,5.06),(1.4,5.24),(1.4,6.05),(1.27,6.05),(1.26,5.65),(1.09,5.62),(1.06,5.47),(.2,5.47)],WM,2.1,'x',.14,.2); mirror()
    plate('brow','steel',[(.2,5.84),(.48,5.84),(.48,6.06),(.2,6.06)],WM,2.1,'x',.14,.2); mirror()
    # skin
    loft('face','skin',[(3.85,1.3,-1.5,1.3),(4.1,1.42,-1.95,1.5),(4.4,1.5,-2.02,1.6),(4.9,1.55,-1.95,1.7),(5.3,1.6,-1.82,1.8),(6.1,1.6,-1.74,1.9)],[3.85,4.1,4.4,4.7,5.0,5.3,5.7,6.1],32,2.2)
    loft('nose','skin',[(4.78,.36,-2.2,-1.7),(4.9,.42,-2.24,-1.7),(5.06,.3,-2.2,-1.7)],[4.78,4.9,5.06],12,2.5,True)
    loft('bridge','skin',[(5.0,.46,-2.14,-1.4),(6.1,.44,-2.1,-1.4)],[5.0,5.3,5.6,6.1],14,3.,True)
    add('eye','glow',[(.5,-1.80,5.65),(.96,-1.62,5.65),(1.0,-1.60,5.80),(.9,-1.66,5.86),(.48,-1.82,5.86),(.5,-1.5,5.65),(.96,-1.4,5.65),(1.0,-1.4,5.80),(.9,-1.4,5.86),(.48,-1.5,5.86)],[(0,1,2,3,4),(0,4,9,5),(4,3,8,9),(3,2,7,8),(2,1,6,7),(1,0,5,6)]); mirror()
    # hair
    BEARD=[(4.15,1.3,-1.9,.0,-.3),(3.98,1.42,-2.14,.12,-.2),(3.7,1.52,-2.34,.1,-.2),(3.45,1.53,-2.42,-.02,-.3),(3.3,1.5,-2.43,-.15,-.42),(3.1,1.41,-2.45,-.42,-.72),(2.8,1.15,-2.47,-.78,-1.15),(2.5,.80,-2.46,-1.15,-1.6),(2.2,.61,-2.45,-1.5,-1.95),(1.9,.48,-2.41,-1.68,-2.04),(1.6,.41,-2.4,-1.72,-2.06),(1.3,.33,-2.39,-1.74,-2.06),(1.0,.32,-2.37,-1.76,-2.06),(.8,.38,-2.37,-1.71,-2.04),(.4,.38,-2.31,-1.71,-2.),(.2,.27,-2.28,-1.88,-2.08),(.01,.15,-2.27,-2.05,-2.16)]
    loft('beard','hair',BEARD,[4.15,4.0,3.85,3.7,3.55,3.4,3.25,3.1,2.9,2.7,2.5,2.3,2.1,1.9,1.6,1.3,1.0,.8,.6,.4,.25,.12,.01],44,2.1)
    MS=[(3.3,1.55,-2.50,.2),(3.9,1.62,-2.30,.2),(4.3,1.6,-2.2,.2),(4.8,1.6,-2.18,.2)]
    plate('moustache','hair',[(0,4.72),(.56,4.76),(.78,4.6),(.96,4.42),(.96,3.42),(.79,3.42),(.76,3.95),(.6,3.96),(.55,4.28),(.4,4.32),(0,4.38),(-.4,4.32),(-.55,4.28),(-.6,3.96),(-.76,3.95),(-.79,3.42),(-.96,3.42),(-.96,4.42),(-.78,4.6),(-.56,4.76)],MS,2.2,'x',.2,.2)
    tube('sidebraid','hair',[(1.2,-1.2,3.3,.2,.3),(1.08,-1.33,2.6,.2,.25),(1.09,-1.32,2.05,.21,.24),(1.1,-1.32,1.7,.19,.22),(1.12,-1.31,1.4,.21,.22),(1.13,-1.27,1.05,.14,.12)],10,2.6); mirror()
    HR=[(2.95,1.42,-2,2.29),(3.4,1.58,-2,2.27),(3.8,1.68,-2,2.15),(4.8,1.7,-2,2.05)]
    plate('backhair','hair',[(95,4.75),(98,4.3),(103,3.75),(118,3.4),(128,3.12),(136,3.0),(224,3.0),(232,3.12),(242,3.4),(257,3.75),(262,4.3),(265,4.75)],HR,2.3,'t',.3,.26)
    # horns
    tube('horn','horn',[(1.85,.2,6.98,.50,.66),(2.3,.2,7.06,.53,.64),(2.62,.19,7.3,.53,.58),(2.83,.18,7.7,.48,.5),(2.93,.17,8.12,.38,.46),(2.86,.15,8.5,.33,.42),(2.68,.12,8.85,.32,.38),(2.45,.05,9.15,.27,.3),(2.28,-.02,9.42,.17,.2),(2.22,-.07,9.68,.1,.18),(2.29,-.08,9.85,.09,.12),(2.40,-.08,9.95,.07,.1)],14,2.5); mirror()
    tube('socket','steel',[(1.35,.2,6.95,.6,.82),(1.8,.2,6.95,.6,.82),(1.98,.2,6.95,.57,.76)],16,2.8); mirror()
    # gold
    for k,z in((0,1.32),(1,1.09)): loft(f'cband{k}','gold',[(z-.11,.38,-2.44,-1.7),(z+.11,.38,-2.44,-1.7)],[z-.11,z+.11],16,3.2,True)
    tube('sband','gold',[(1.1,-1.32,2.03,.24,.27),(1.1,-1.32,1.79,.24,.27)],14,3); mirror()
    for s in(1,-1):
        for y in(-1.80,-1.25,-.68,.2,.98,1.59,1.97,2.22):
            a,yf,yb=1.9,-2.19,2.33; t=np.linspace(0,np.pi,2001); X,Y=ringpt(t,a,yf,yb,2.15); i=int(np.argmin(abs(Y-y))); tx,ty=X[i+1]-X[i-1],Y[i+1]-Y[i-1]
            if y>1.9: y=Y[i]
            box('stud','gold',(s*X[i],Y[i],6.32),(.17,.1,.17),s*np.arctan2(ty,tx))
    for c in((0,-2.31,6.32),(0,-2.25,6.93),(0,2.3,6.32)): box('stud','gold',c,(.2,.12,.19))
    for s in(1,-1): box('nub','steel',(s*.38,-2.2,6.32),(.2,.2,.19)); box('nubb','steel',(s*.38,2.28,6.32),(.2,.2,.19))
    return P
