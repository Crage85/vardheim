"""Cuts each picture into rough parallax layers and writes picture + rough depth cards. Usage: python build.py"""
import cv2,numpy as np
from scipy import ndimage as ni
import os; H=os.path.dirname(os.path.abspath(__file__)); K=H+'/../../kit/'; HORN=FAR=None
S0=1100; PX=100                                   # depth cards at 100 px/unit
j,i=np.mgrid[0:S0,0:S0]; A=-5.5+(i+.5)/PX; Z=-.5+(S0-j-.5)/PX
T=lambda pts:(lambda z,p=np.array(sorted(pts)):np.interp(z,p[:,0],p[:,1]))
def se(t,p): return np.clip(1-np.abs(t)**p,0,None)**(1/p)
Q=lambda d:np.round(d/.1)*.1                       # small steps so parallax edges stay blocky
# layer tables: z -> half width (x) / front y / back y
hel=dict(z=(4.12,8.42),W=T([(4.1,1.75),(4.25,1.85),(4.6,1.9),(5,1.87),(5.9,1.88),(5.95,1.93),(6.58,1.9),(6.62,1.72),(7,1.66),(7.2,1.6),(7.55,1.5),(7.75,1.42),(7.9,1.3),(8,1.12),(8.15,.92),(8.42,.6)]),
 F=T([(4.1,-2.0),(5,-2.12),(5.9,-2.15),(5.95,-2.24),(6.58,-2.2),(6.62,-2.08),(7,-2.05),(7.5,-1.97),(7.85,-1.85),(8,-1.65),(8.2,-1.4),(8.42,-.95)]),
 B=T([(4.1,2.55),(4.3,2.5),(4.6,2.38),(4.9,2.28),(5.9,2.22),(5.95,2.38),(6.58,2.36),(6.62,2.24),(7,2.24),(7.5,2.12),(7.85,1.9),(8,1.7),(8.2,1.4),(8.42,1.1)]),p=2.4)
cheek=dict(z=(3.55,4.6),W=T([(3.55,1.6),(4,1.8),(4.6,1.95)]),F=T([(3.55,-1.95),(4.6,-2.05)]),B=T([(3.55,1.9),(4.6,2.2)]),p=2.4)
beard=dict(z=(2.4,4.75),W=T([(2.4,1.3),(3,1.42),(3.6,1.68),(4,1.75),(4.75,1.75)]),F=T([(2.4,-2.2),(3,-2.3),(3.7,-2.25),(4,-2.15),(4.75,-2.1)]),
 B=T([(2.4,-1.0),(2.8,-.65),(3,-.45),(3.2,-.25),(3.6,.1),(4,.5),(4.75,.5)]),p=2.0,half=1)
mid=dict(z=(0,3.95),W=T([(0,.17),(.25,.2),(.26,.37),(.85,.36),(.95,.3),(1.0,.36),(1.38,.36),(1.45,.36),(1.7,.45),(2,.5),(2.5,.68),(3,.8),(3.6,.68),(3.95,.4)]),
 F=T([(0,-2.26),(.45,-2.33),(.5,-2.37),(1,-2.4),(2.1,-2.42),(2.2,-2.48),(3.1,-2.48),(3.6,-2.42),(3.95,-2.27)]),B=T([(0,-2.0),(.25,-1.72),(.85,-1.72),(1.5,-1.75),(2.2,-1.6),(3.95,-1.5)]),p=2.6,cx=T([(0,.06),(1,.04),(2,0)]))
hair=dict(z=(3.0,4.5),W=T([(3,1.45),(3.6,1.62),(4.5,1.75)]),F=T([(3,1.55),(3.2,1.25),(3.5,1.1),(4,.8),(4.5,.5)]),B=T([(3,2.27),(3.55,2.27),(3.6,2.2),(4.5,2.1)]),p=3.2,rear=1)
ridge=dict(z=(4.68,8.58),W=T([(4.68,.12),(4.88,.12),(4.9,.3),(8.58,.29)]),F=T([(4.68,-2.44),(5.2,-2.39),(6,-2.30),(7,-2.19),(7.48,-2.10),(7.5,-2.0),(7.85,-1.95),(8,-1.75),(8.2,-1.5),(8.35,-1.17),(8.45,-.8),(8.58,-.75)]),
 B=T([(4.68,2.5),(4.9,2.35),(6,2.4),(7,2.3),(7.5,2.17),(7.85,1.97),(8,1.77),(8.2,1.55),(8.35,1.38),(8.58,.85)]),p=8)
braid=dict(z=(1.0,2.95),W=lambda z:np.where(abs(z-1.92)<.13,.22,.2),F=lambda z:np.where(abs(z-1.92)<.13,-1.6,-1.55),B=lambda z:np.where(abs(z-1.92)<.13,-1.07,-1.12),p=5,cx=lambda z:0*z+1.1)
m={v:cv2.resize(cv2.imread(K+v+'_mask.png',0),(S0,S0),interpolation=cv2.INTER_AREA)>127 for v in('front','side','back')}
def sil(mask,test):
    lo=np.full(S0,np.nan);hi=lo.copy()
    for r in range(S0):
        c=np.where(mask[r]&test[r])[0]
        if len(c): lo[r],hi[r]=A[r,c[0]]-.005,A[r,c[-1]]+.005
    return lo,hi
hu0,hu1=sil(m['front'],(A>1.92)&(Z>6.4)); hy0,hy1=sil(m['side'],(Z>7)&(A>-.5)&(A<.95)&((Z>8.58)|True))
hy=T([(6.4,-.15),(6.6,-.3),(6.9,-.45),(7.65,-.45),(7.7,-.27),(9.8,-.27),(9.82,-.1),(10,-.1)]); hyb=T([(6.4,.5),(6.6,.68),(6.95,.85),(7.65,.85),(7.7,.67),(8.75,.67),(8.8,.48),(9.1,.48),(9.12,.3),(9.28,.3),(9.3,.1),(10,.1)])
def paint(view):
    D=np.full((S0,S0),-9.);M=D.copy()      # D: surface distance toward the viewer, M: how far back the card's relief reaches
    def put(d,mid,ok):
        s=ok&(d>D); D[s]=d[s]; M[s]=mid[s]
    sg={'front':-1,'back':1}.get(view)
    for L,name in((hel,'h'),(cheek,'c'),(beard,'b'),(mid,'m'),(hair,'r'),(ridge,'n'),(braid,'s')):
        z=Z; ok=(z>=L['z'][0])&(z<=L['z'][1]); W,F,B=L['W'](z),L['F'](z),L['B'](z); cx=L.get('cx',lambda z:0*z)(z); c=(F+B)/2;r=(B-F)/2
        if L.get('half'): c,r=B,B-F
        if L.get('rear'): c,r=F+.0,B-F
        if view!='side':
            for s in((1,-1) if name=='s' else (1,)):
                u=A*(1 if sg<0 else -1)*s; t=(u-cx)/W; h=se(t,L['p'])
                if L.get('half') and sg>0: y=c+0*h
                elif L.get('rear') and sg<0: y=c+0*h
                else: y=c+sg*r*h
                thick=.3 if name=='n' else None
                put(sg*(y if name=='n' else Q(y)),sg*(y-sg*thick) if thick else sg*c,ok&(abs(t)<=1))
        else:
            t=(A-c)/r; o=ok&(A>=F)&(A<=B); x=W*se(np.clip(t,-1,1),L['p'])+cx
            put(Q(x),(2*cx-x if name=='s' else -x),o)
            if name=='h': FAR=np.where(o,-x,9.)
            if name=='n': FAR=np.minimum(FAR,np.where(o,-x,9.))
    # horns + sockets
    c,r=(hy(Z)+hyb(Z))/2,(hyb(Z)-hy(Z))/2; uc=((hu0+hu1)/2)[:,None]+0*A; ur=((hu1-hu0)/2)[:,None]+0*A; ok=(Z>6.4)&np.isfinite(uc)
    if view!='side':
        a=abs(A); t=(a-uc)/ur; put(sg*Q(c+sg*r*se(np.nan_to_num(t,nan=2),4)),sg*c,ok&(abs(t)<=1))
        put(sg*Q(.2+sg*.75*se(np.clip((Z-7)/.62,-1,1),3)),0*Z+sg*.2,(a>1.4)&(a<1.97)&(abs(Z-7)<.6))
    else:
        t=(A-c)/r; put(Q(uc+ur*se(np.clip(t,-1,1),3)),np.minimum(uc-ur*.9,FAR),ok&(abs(t)<=1)); HORN=ok&(abs(t)<=1.12)
        q=se(np.clip(np.hypot((A-.2)/.85,(Z-6.95)/.65),0,1),4); put(Q(1.4+.56*(q>0)),np.minimum(FAR,1.),q>0)
    # insets
    def push(ok,d): D[ok]-=d
    if view=='front':
        a=abs(A); push((a>.42)&(a<1.25)&(Z>5.47)&(Z<6.0),.35); push((a>.3)&(a<1.05)&(Z>4.72)&(Z<5.05),.3); push((a<.42)&(Z>4.02)&(Z<4.3),.3)
        push((a>.93)&(a<1.05)&(Z>3.6)&(Z<4.9),.35)
    if view=='side':
        push((A>-2.08)&(A<-1.4)&(Z>5.45)&(Z<5.98),.4); push((A>.12)&(A<.5)&(Z>3.95)&(Z<5.2),.35); push((A<-1.75)&(Z>4.6)&(Z<5.02),.25)
        ck=(A>-1.74)&(A<-.0)&(Z>3.57+np.clip((A+1.1)*.75,0,9))&(Z<4.85+np.clip((A+1.7)*.75,0,.9)); D[ck]+=.1
    if view=='side': np.save(H+'/_horn.npy',HORN|(q>0))
    return D,M
for v in('front','side','back'):
    D,M=paint(v); k=m[v]; have=(D>-8)&k
    n=ni.distance_transform_edt(~have,return_indices=True)[1]; print(v,'filled %.3f'%((k&~have).sum()/k.sum()))
    D=np.where(have,D,D[n[0],n[1]]); M=np.where(have,M,M[n[0],n[1]]); D=ni.median_filter(D,7); M=np.minimum(ni.median_filter(M,7),D-.2)
    g=np.hypot(*np.gradient(cv2.GaussianBlur(D,(0,0),4),1/PX)); cf=1/np.sqrt(1+g*g)
    if v=='side': cf=np.where((Z>4.6)&(Z<8.5)&(A<hel['F'](Z)+.12),cf*.35,cf); cf=np.where((Z>5.4)&(Z<6.02)&(A<-1.3),np.minimum(cf,.35),cf)
    e=lambda x:np.clip((x+4)/8*255,0,255).round().astype(np.uint8)
    c=slice(35,1065),slice(205,895)     # u +-3.45, z -.15 .. 10.15
    cv2.imwrite(f'{H}/{v}_d.png',np.dstack([np.where(k,(cf*225+30),0).astype(np.uint8),e(M),e(D)])[c])
    col=cv2.imread(K+v+'_color.png'); core=ni.binary_erosion(cv2.imread(K+v+'_mask.png',0)>127,iterations=5)   # drop the grey rim left by the cut-out
    ix=ni.distance_transform_edt(~core,return_indices=True)[1]; near=(cv2.imread(K+v+'_mask.png',0)>127)&~core; col=np.where(((near)|(~core))[...,None],col[ix[0],ix[1]],col)[70:2130,410:1790]
    cv2.imwrite(f'{H}/{v}.webp',col,[cv2.IMWRITE_WEBP_QUALITY,92])

# second parallax layer for the side picture: helmet as it would look with the horn lifted off (steel copied from either side)
h=ni.binary_dilation(np.load(H+'/_horn.npy'),iterations=6); os.remove(H+'/_horn.npy'); h=cv2.resize(h.astype(np.uint8),(2200,2200),interpolation=0)>0
a=cv2.imread(K+'side_color.png'); o=a.copy(); zz=-.5+(2200-np.arange(2200)-.5)/200
for r in np.where((zz<8.75)&(zz>6.2))[0]:
    c=np.where(h[r])[0]
    if len(c)==0: continue
    l,e=c[0],c[-1]; half=(l+e)//2; o[r,l:half]=a[r,2*l-half:l][::-1]; w=e-half+1; o[r,half:e+1]=a[r,e+1:e+1+w][::-1]
cv2.imwrite(H+'/side_under.webp',o[70:2130,410:1790],[cv2.IMWRITE_WEBP_QUALITY,88])
