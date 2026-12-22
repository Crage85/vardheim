"""Per-part visual-hull carve -> voxel grid (mat ids).  mats: 1 steel 2 horn 3 hair 4 gold 5 skin 6 glow"""
import cv2,numpy as np
from scipy import ndimage as ni
K='/tmp/claude-0/s/076148211845/scratchpad/kit/'
C=.05; BX,BY=.2,.185
NX,NY,NZ=int(round(6.8/C)),int(round(5.4/C)),int(round(10/C)); X0,Y0,Z0=-3.4,-2.7,0.
x=X0+(np.arange(NX)+.5)*C; y=Y0+(np.arange(NY)+.5)*C; z=Z0+(np.arange(NZ)+.5)*C
def pic(v,u,zz,kind='mask'):
    a=cv2.imread(K+f'{v}_{kind}.png',0 if kind!='color' else 1)
    i=np.clip(((u+5.5)*200).astype(int),0,2199); j=np.clip((2200-(zz+.5)*200).astype(int),0,2199)
    return a[j[:,None],i[None,:]]           # [z,u]
FM=pic('front',x,z)>127; SM=pic('side',y,z)>127
FL=pic('front',x,z,'labels'); SL=pic('side',y,z,'labels')
X,Y,Z=np.meshgrid(x,y,z,indexing='ij',sparse=True)
qx=np.round(X/BX)*BX; qy=np.round(Y/BY)*BY
V=np.zeros((NX,NY,NZ),np.uint8)
F3=FM.T[:,None,:]; S3=SM.T[None,:,:]        # masks as extruded volumes
def table(rows):   # rows (z0,z1,val..) -> per z arrays, NaN outside
    o=np.full((NZ,len(rows[0])-2),np.nan)
    for r in rows: o[(z>=r[0])&(z<r[1])]=r[2:]
    return o.T
def interp(pts): p=np.array(pts,float); return np.interp(z,p[:,0],p[:,1],left=np.nan,right=np.nan)
def plan(a,yf,yb,p=2.1,grow=.09):
    """rounded, block-stepped plan section between fine extents: half width a(z), front yf(z), back yb(z)"""
    a,yf,yb=[np.broadcast_to(np.asarray(v,float),(NZ,))[None,None,:] for v in(a,yf,yb)]
    c=(yf+yb)/2; b=(yb-yf)/2
    with np.errstate(invalid='ignore'):
        r=np.abs(qx/(a+grow))**p+np.abs((qy-c)/(b+grow))**p<=1
        return r&(np.abs(X)<=a)&(Y>=yf)&(Y<=yb)
def poly(kind,pts):   # stepped polygon in side (y,z) or front (x,z)
    from matplotlib.path import Path
    u=y if kind=='s' else x; g=np.stack(np.meshgrid(u,z,indexing='ij'),-1).reshape(-1,2)
    m=Path(pts).contains_points(g).reshape(len(u),NZ)
    return m[None,:,:] if kind=='s' else m[:,None,:]
def sbox(y0,y1,z0,z1): return (Y>=y0)&(Y<y1)&(Z>=z0)&(Z<z1)
def fbox(x0,x1,z0,z1): return (abs(X)>=x0)&(abs(X)<x1)&(Z>=z0)&(Z<z1)
def put(m,mat): V[np.broadcast_to(m,V.shape)]=mat
def ext(M,lo,hi,u):    # silhouette extents per z within a window
    a=np.full(NZ,np.nan);b=a.copy()
    w=(u>=lo)&(u<=hi)
    for k in range(NZ):
        i=np.where(M[k]&w)[0]
        if len(i): a[k]=u[i[0]]-C/2; b[k]=u[i[-1]]+C/2
    return a,b
SMh=SM.copy(); SMh[z>8.57]=False                      # helmet only: no horn above the crest
sy0,sy1=ext(SMh,-2.7,2.7,y)
def slab(a,edges):                                    # same value over each block-high tier
    a=a.copy()
    for lo,hi in zip(edges[:-1],edges[1:]):
        k=(z>lo)&(z<hi); 
        if np.isfinite(a[k]).any(): a[k]=np.nanmedian(a[k])
    return a
TIERS=[7.1,7.3,7.5,7.68,7.85,8.02,8.2,8.38,8.57]
def blk(a,w,n=4):                                     # block average of a over [z,x] with weights w, blocks centred on x=0
    H,W=a.shape; k=((np.arange(H)//n)[:,None]*1000+((np.arange(W)+n//2)//n)[None,:]).ravel(); u,inv=np.unique(k,return_inverse=True); inv=inv.ravel()
    return (np.bincount(inv,(a*w).ravel())/np.maximum(np.bincount(inv,w.ravel().astype(float)),1e-6))[inv].reshape(H,W)

# ---------- helmet shell plan (shared by cheek plates, temple, visor, neck guard) ----------
zz=(z>3.4)&(z<6.05)
A=np.where(zz,np.interp(z,[3.5,3.65,3.8,4.0,4.2,4.4],[1.5,1.56,1.66,1.74,1.81,1.86]),np.nan); YF=np.where(zz,-2.17,np.nan); YB=np.where(z<4.9,np.nan_to_num(sy1,nan=2.25),2.25); YB=np.where(zz,YB,np.nan)
A_g=np.where(z<4.3,1.93,np.where(z<4.5,1.9,1.86)); A_g=np.where(zz,A_g,np.nan)
shell =plan(A,YF,2.25,2.15); inner=plan(np.where(zz,A-.25,np.nan),-1.93,2.0,2.1)
guard =plan(A_g,YF,YB,2.35)
rimout=plan(A+.07,YF-.07,2.32,2.15)

# ---------- head core (skin) ----------
face=plan(np.where((z>3.9)&(z<6.3),1.5,np.nan),-1.8,1.9,2.1)
put(face&(Z>3.95),5)
put(sbox(.1,.66,3.94,5.3)&plan(np.where((z>3.9)&(z<5.4),1.66,np.nan),-1.9,2.0),5)       # ear / neck gap
put(fbox(0,.42,4.83,5.03)&sbox(-2.2,-1.6,0,9),5); put(fbox(0,.22,4.95,5.6)&sbox(-2.1,-1.6,0,9),5) # nose
put(fbox(0,.3,4.87,6.1)&sbox(-2.05,-1.5,0,9),5); put(fbox(0,.42,4.77,5.05)&sbox(-2.24,-1.5,0,9),5); put(fbox(0,.85,4.77,5.05)&sbox(-1.98,-1.5,0,9),5)
# eye sockets: hollow with a glowing slab at the back
sock=fbox(.31,1.32,5.45,6.05)&(Y<-1.0)&~plan(np.where((z>5)&(z<6.3),1.36,np.nan),-1.62,1.9,2.1)
V[np.broadcast_to(sock,V.shape)&(V==5)]=0
eye=((FL==6)|((FL==4)&(abs(z-5.74)[:,None]<.16)&(abs(abs(x)-.76)[None,:]<.3))); eye=ni.binary_closing(eye,iterations=2).T[:,None,:]
eyeplan=plan(np.where((z>5)&(z<6.3),1.42,np.nan),-1.74,1.9,2.1)
put(eye&eyeplan&(Y<-1.0)&(Z>5.55)&(Z<5.93),6)

# ---------- dome + ridge ----------
fx0,fx1=ext(FM,-1.7,1.7,x); hw=np.minimum(-fx0,fx1)
domea=np.where(z>7.62,hw,np.where(z>7.1,1.53,1.66)); 
domea=np.where(z>8.2,.6,domea); domea=np.where((z>6.4)&(z<8.36),domea,np.nan)
put(plan(slab(domea,TIERS),slab(sy0,TIERS)+np.where(z>7.5,.2,.32),slab(sy1,TIERS)-.17,2.15),1)
ridge=(abs(X)<=.3)&S3&(Z>4.87)&((Y<-1.55)|(Z>6.6)|(Y>1.9))&~((Y<0)&(Z<4.87))
put((abs(X)<=.3)&SMh.T[None]&(Z>6.55),1)                                                 # crest over the top
nose=(abs(X)<=np.where((z>5.9)|True,.3,.3)[None,None,:])&S3&(Z>4.87)&(Z<6.7)&(Y<np.interp(z,[4.87,6.7],[-2.27,-1.8])[None,None,:]); put(nose,1)
put((abs(X)<=.115)&S3&(Z>4.67)&(Z<=4.87)&(Y<-2.22),1)

# ---------- lower helmet ----------
neck=poly('s',[(.1,6.05),(.1,5.25),(.5,5.25),(.5,4.7),(.7,4.7),(.7,4.5),(.9,4.5),(.9,4.32),(1.3,4.32),(1.3,4.13),(2.7,4.13),(2.7,6.05)])
put(guard&neck&~(inner&(Z<4.75)),1)
put((abs(X)<=.3)&(Y>1.9)&(Y<=np.nan_to_num(sy1,nan=0)[None,None,:]+.05)&(Z>4.7)&(Z<6.6),1)   # back spine
put(fbox(0,.5,4.35,4.75)&guard&(Y>1.8),1)
temple=poly('s',[(-1.4,6.05),(-1.4,5.42),(-.7,5.42),(-.7,5.6),(-.46,5.6),(-.46,5.6),(-.28,5.6),(.12,5.5),(.12,6.05)])
put(shell&~inner&temple&~sbox(-1.0,-.68,5.43,5.62),1)
vis=sbox(-2.7,-1.6,5.05,5.45)|sbox(-1.68,-1.33,5.23,5.62)|sbox(-1.5,-1.33,5.23,5.8)
put(shell&~plan(np.where(zz,1.5,np.nan),-1.9,2,2.1)&vis,1)
put(fbox(.28,.48,5.83,6.05)&shell&(Y<-1.85),1)
CP=[(-1.75,3.57),(-1.75,4.86),(-1.42,4.86),(-1.42,5.04),(-1.21,5.04),(-1.21,5.23),(-1.0,5.23),(-1.0,5.43),(-.68,5.43),(-.68,5.6),(-.28,5.6),(-.28,5.95),(.12,5.95),(.12,4.5),(-.08,4.5),(-.08,4.32),(-.28,4.32),(-.55,4.32),(-.55,4.12),(-.8,4.12),(-.8,3.94),(-1.1,3.94),(-1.1,3.57)]
cp=poly('s',CP); put(shell&~inner&cp,1)
rim2=cp[0]&~ni.binary_erosion(cp[0],iterations=int(round(.15/C))); rim2&=~((y[:,None]>-.3)&(z[None,:]>4.55)); 
put(rimout&~inner&rim2[None],1)
put(rimout&~inner&(sbox(-.28,-.08,4.5,5.1)|sbox(-.08,.12,4.5,5.6)),1)
put(fbox(1.07,1.26,3.57,4.87)&sbox(-1.78,-1.4,0,9),1); put(fbox(1.07,1.5,3.57,3.75)&sbox(-1.78,-1.2,0,9),1); put(fbox(1.2,1.5,3.7,4.75)&sbox(-1.73,-1.2,0,9),1); put(fbox(1.2,1.34,4.7,4.87)&sbox(-1.75,-1.3,0,9),1)
put(fbox(1.7,2.0,4.47,4.67)&sbox(-.28,-.02,0,9),1)

# ---------- brow band ----------
bz=(z>6.02)&(z<6.6); band=plan(np.where(bz,1.93,np.nan),-2.17,2.33,2.15); put(band,1)
put(fbox(0,.48,6.23,6.44)&sbox(-2.28,-1.8,0,9),1); put(fbox(0,.48,6.23,6.44)&sbox(2.2,2.38,0,9),1)

# ---------- horn sockets + horns ----------
r=np.maximum(abs((np.round((Y-.2)/BY)*BY)/.9),abs((Z-6.98)/.6)); r2=((np.round((Y-.2)/BY)*BY)/.98)**2+((Z-6.98)/.75)**2
put((abs(X)>1.2)&(abs(X)<1.98)&(r<=1)&(r2<=1)&F3,1)
hm=FM&(z[:,None]>6.4)&(abs(x)[None,:]>1.95); hm=ni.binary_opening(hm,iterations=1)|(hm&(z[:,None]>9.5))
dt=ni.distance_transform_edt(hm)*C; R=ni.maximum_filter(dt,size=int(.8/C)|1); R=ni.gaussian_filter(R,2)
# block-stepped evaluation of the inflated thickness
f=max(1,int(round(BX/C/2))); t=np.sqrt(np.clip(1-(1-np.clip(dt/np.maximum(R,.05),0,1))**2,0,1))*np.maximum(R,.14)
hs0,hs1=ext(SM&((z[:,None]>8.6)|(SL==2)|(SL==1)),-.47,.9,y)
half=np.interp(z,[6.4,7.6,7.7,8.7,9.1,9.3,10],[.66,.66,.5,.48,.38,.22,.2])[:,None]; cen=np.interp(z,[6.4,7.65,8.7,9.1,9.35,9.79,9.8,10],[.21,.21,.2,.12,-.08,-.08,.01,.01])[:,None]
hh=np.where(hm,np.clip(t/np.maximum(R,.1),.45,1)*half,0); hh=np.where(hm,np.round(blk(hh,hm)/.1)*.1,0)
base=abs(x)[None,:]<2.75; 
horn=(abs(Y-cen.T[:,None,:].reshape(1,1,NZ))<=hh.T[:,None,:])&hm.T[:,None,:]
low=interp([(6.4,.3),(6.75,.45),(6.95,.7),(10,.7)]); horn&=abs(Y-cen.reshape(1,1,NZ))<=np.nan_to_num(low,nan=.7)[None,None,:]
put(horn,2)

# ---------- hair ----------
def relief(M):  # block-level push/pull from picture tone (dark crevice -> recessed)
    return M
g=cv2.cvtColor(cv2.imread(K+'front_color.png'),cv2.COLOR_BGR2GRAY).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),5)-cv2.GaussianBlur(g,(0,0),55)
i=((x+5.5)*200).astype(int); j=(2200-(z+.5)*200).astype(int); tone=g[j[:,None],i[None,:]]
tone=blk(tone,FM)
push=np.where(tone<-22,.2,np.where(tone<-9,.1,0.)); push=(np.round(push/C)*C).T[:,None,:]
def front_relief(m):   # shift the front surface of m back by push
    first=np.where(m.any(1),m.argmax(1),NY)[:,None,:]
    return m&(np.arange(NY)[None,:,None]>=first+np.round(np.maximum(push,0)/C))
f0,f1=ext(FM,-1.9,1.9,x); jw=np.minimum(-f0,f1)
jaw_a=np.where(z>2.75,np.minimum(jw,1.8),np.nan); jaw_a=np.where(z>4.2,np.nan,jaw_a)
jb=interp([(2.6,-1.15),(2.85,-.8),(3.2,-.35),(3.45,-.07),(3.75,.2),(3.9,.2),(4.5,.1)])
jawb=ext(SM,-2.7,.6,y)[1]; jawb=np.where(z<3.9,np.minimum(jawb,.2),.12)
jaw=plan(jaw_a,-2.12,jawb,2.3)&(S3|(Z>3.9))&F3; jaw&=~(cp&~plan(np.where(zz,A-.2,np.nan),-1.9,2.0,2.1)); jaw&=~((Z>3.57)&(Z<4.9)&(abs(X)>1.0)&(Y<-1.4)); jaw=front_relief(np.broadcast_to(jaw,V.shape))
put(jaw&(V==0),3)
# central plait
ca=interp([(0,.2),(.9,.4),(1.4,.38),(1.9,.55),(2.4,.7),(2.8,.8),(3.2,.72),(3.6,.62),(4.0,.36),(4.14,.2)])
cf=np.where(z>4.0,-2.15,np.nan_to_num(sy0,nan=-2.4)); cb=np.where(z<1.75,ext(SM,-2.7,-1.68,y)[1],-1.6)
cen_=plan(np.where(z<2.6,.95,ca),cf,cb,2.6)
c0,c1=ext(FM,-.86,.86,x); cen_&=(X>=np.where(z<2.6,c0,-9)[None,None,:])&(X<=np.where(z<2.6,c1,9)[None,None,:])
cw=np.where(z<2.6,np.maximum(-c0,c1),ca); cen_=plan(cw,cf,cb,2.5)&F3&(Z<4.14)
cen_=front_relief(np.broadcast_to(cen_,V.shape)); put(cen_,3)
# side braids
sb=fbox(.86,1.34,.9,2.95)&F3; sbd=np.where(z<1.95,-1.6,-1.55)
round4=(abs(np.round((abs(X)-1.1)/.13)*.13)/.27)**2.4+(abs(np.round((Y+1.36)/.13)*.13)/.31)**2.4<=1.12
br=sb&round4&(Y>-1.62)&(Y<-1.08)&(S3|(Z>2.0)); br=front_relief(np.broadcast_to(br,V.shape)); put(br,3)
# moustache
mz=fbox(0,.6,4.4,4.77)|fbox(.2,.6,4.3,4.77)&fbox(.42,.6,4.3,4.77)|fbox(.58,.78,3.95,4.62)|fbox(.78,.98,3.42,4.46)
mf=np.interp(np.broadcast_to(abs(qx),V[:,:1,:1].shape)[:,0,0],[0,.6,1.0],[-2.15,-2.12,-1.98])[:,None,None]
put(mz&(Y>mf)&(Y<-1.6),3)
mouth=fbox(0,.58,3.98,4.3)&(Y<-1.86); V[np.broadcast_to(mouth,V.shape)&(V!=0)&(V!=1)]=0
put(fbox(0,.58,3.98,4.32)&sbox(-1.9,-1.6,0,9),5)
lip=(abs(X)<np.interp(z,[3.9,4.14],[.4,.18])[None,None,:])&(Z>3.9)&(Z<4.14)&sbox(-2.12,-1.8,0,9); put(lip,3)
# back hair
ba=interp([(2.95,1.45),(3.4,1.6),(3.9,1.74),(4.35,1.8)]); hb=plan(ba,-1.9,np.where(z<4.15,np.nan_to_num(ext(SM,.6,2.7,y)[1],nan=2.2),2.2),2.3)&(Y>.5)&S3&(Z<4.72)&(F3|(Z>4.15))
put(np.broadcast_to(hb,V.shape)&(V==0),3)

# ---------- gold: bands / studs stand proud ----------
V=ni.median_filter(V,size=1)
def grow(m,mat,n=1): V[ni.binary_dilation(m,iterations=n)&(V==0)]=mat
for zb0,zb1,xr in((1.78,2.06,(.8,1.4)),(1.27,1.42,(0,.5)),(1.02,1.18,(0,.5))):
    s=np.zeros_like(V,bool); k=(z>zb0)&(z<zb1); w=(abs(x)>=xr[0])&(abs(x)<=xr[1]); s[np.ix_(w,np.ones(NY,bool),k)]=True
    m=s&(V==3); V[m]=4; d=ni.binary_dilation(m,structure=np.ones((3,3,1)))&s&(V==0); V[d]=4
solid=V>0
def stud(cx,cz,axis,w=.1):   # push a stud out of the outermost surface
    k=abs(z-cz)<=w
    if axis in('f','b'):
        for a in np.where(abs(x-cx)<=w)[0]:
            for c in np.where(k)[0]:
                o=np.where(solid[a,:,c])[0]
                if len(o): e=o[0]-1 if axis=='f' else o[-1]+1; V[a,e,c]=4
    else:
        for a in np.where(abs(y-cx)<=w)[0]:
            for c in np.where(k)[0]:
                o=np.where(solid[:,a,c])[0]
                if len(o): V[o[0]-1,a,c]=4; V[o[-1]+1,a,c]=4
for c in(0,): stud(c,6.34,'f'); stud(c,6.93,'f'); stud(c,6.34,'b')
# corner studs are one block seen by two pictures: a one-cell plate on its front/back face and one on its side face
for c in(1.21,1.62): stud(c,6.32,'f',.09); stud(-c,6.32,'f',.09)
for c in(1.13,1.55): stud(c,6.32,'b',.09); stud(-c,6.32,'b',.09)
for c in(-1.78,-1.25,-.68,.2,.98,1.6,2.03): stud(c,6.32,'s',.09)
# drop floating crumbs
l,n=ni.label(V>0,structure=np.ones((3,3,3))); s=ni.sum(V>0,l,range(1,n+1)); print('components',n,sorted(s)[-3:]); V[~np.isin(l,1+np.where(s>400)[0])]=0
np.savez_compressed('vox.npz',V=V,C=C,O=np.array([X0,Y0,Z0]))
fm=V.any(1).T; sm=V.any(0).T
print('front iou',(fm&FM).sum()/(fm|FM).sum(),'side iou',(sm&SM).sum()/(sm|SM).sum())
o=np.zeros((NZ,NX+NY+4,3),np.uint8)
o[:,:NX]=np.stack([FM*255,fm*255,FM*255],-1); o[:,NX+4:]=np.stack([SM*255,sm*255,SM*255],-1)
cv2.imwrite('dbg/sil.png',cv2.resize(o[::-1],None,fx=4,fy=4,interpolation=0))
