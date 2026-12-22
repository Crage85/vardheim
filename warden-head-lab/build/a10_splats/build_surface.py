"""Step 1: estimate the head's surface as a fine occupancy grid (h=.05), traced from the 3 pictures. -> tmp/vol.npz"""
import numpy as np,cv2
from scipy import ndimage as ni
K='../../kit/'; h=.05
xs=np.arange(-3.5+h/2,3.5,h); ys=np.arange(-2.7+h/2,2.7,h); zs=np.arange(0+h/2,10.05,h)
X,Y,Z=np.meshgrid(xs,ys,zs,indexing='ij'); A=np.abs(X)
G=.2
sx=np.round(X/G)*G; sy=np.floor(Y/G)*G+G/2; sz=np.floor(Z/G)*G+G/2; sA=np.abs(sx)
rng=np.random.default_rng(3)
def cellnoise(a,b,c,seed): 
    r=np.random.default_rng(seed).random((64,64,64)); return r[(np.round(a/G).astype(int))%64,(np.floor(b/G).astype(int))%64,(np.floor(c/G).astype(int))%64]
STEEL,HORN,HAIR,GOLD,SKIN,GLOW=1,2,3,4,5,6
V=np.zeros(X.shape,np.uint8)
def put(m,p,over=True):
    if over: V[m]=p
    else: V[m&(V==0)]=p
def I(z,zz,vv): return np.interp(z,zz,vv)
def sec(x,y,a,yf,yb,n): 
    c=(yf+yb)/2;b=(yb-yf)/2
    return (np.abs(x)/np.maximum(a,1e-3))**n+(np.abs(y-c)/np.maximum(b,1e-3))**n
def rect(y0,y1,z0,z1): return (Y>y0)&(Y<y1)&(Z>z0)&(Z<z1)
def box(x0,x1,y0,y1,z0,z1): return (A>x0)&(A<x1)&rect(y0,y1,z0,z1)
# ---- face
yf=np.where(Z>5.05,-1.7,-1.9); put((sec(X,Y,1.52,yf,1.2,2.8)<1)&(Z>3.93)&(Z<6.1),SKIN)
put(box(0,.42,-2.28,-1.5,4.72,5.03),SKIN)
put(box(.42,.98,-1.80,-1.5,5.64,5.86),GLOW)
# ---- hair at the back
zf=[2.9,3.0,3.18,3.19,3.37,3.38,3.55,3.56,3.75,3.76,3.95,3.96,4.3,4.31,4.7]; yy=[1.6,1.6,1.6,1.22,1.22,1.02,1.02,.85,.85,.68,.68,.68,.68,.5,.5]
nh=cellnoise(sx,sy,0*sz,5)*.0+cellnoise(sx,0*sy,sz//.6*.2,7)*.12
put((sec(sx,sy,I(sz,[3,3.5,4,4.6],[1.42,1.62,1.75,1.78])-nh,-1.5,I(sz,[3,3.5,3.75,4,4.6],[2.32,2.32,2.2,2.12,2.1])-nh*.6,2.7)<1)&(Y>I(Z,zf,yy))&(Z>3)&(Z<4.7),HAIR)
# ---- jaw beard, centre braid, side braids
n1=cellnoise(sx,sy*0,sz//.4*.2,11); n2=cellnoise(sx,sy,0*sz,12); n3=cellnoise(sx,sy*0,sz,13); ns=cellnoise(sx*0,sy,sz//.6*.2,14)
jz=[2.5,2.7,2.9,3.0,3.2,3.4,3.6,3.8,4.0,4.5]
jaw=(sec(sx,sy,I(sz,[2.5,2.75,3,3.2,3.5,3.9,4.5],[1.2,1.32,1.42,1.5,1.66,1.78,1.8])-.12*ns,-1.95-.12*n1+.1,I(sz,jz,[-1.0,-.8,-.55,-.42,-.2,0,.1,.3,.35,.3]),2.6)<1)&(Z>2.5)&(Z<4.6)
put(jaw,HAIR,False)
cz=[0,.25,.9,1.0,1.4,1.5,1.7,2,2.2,2.5,3,3.5,3.9,4.15]
ca=[.42,.42,.40,.36,.36,.40,.47,.56,.68,.86,.80,.78,.60,.3]
cb=[-1.7,-1.7,-1.72,-1.78,-1.78,-1.8,-1.65,-1.5,-1.4,-1.3,-1.3,-1.4,-1.6,-1.7]
cyf=[-2.45,-2.45,-2.45,-2.35,-2.35,-2.42,-2.45,-2.48,-2.5,-2.5,-2.5,-2.42,-2.25,-2.1]
q=cellnoise(sx,sy*0,sz//.6*.2+.2*(np.round(sx/G)%2),21)*.14+n3*.05
put((sec(sx,np.floor(Y/.1)*.1+.05,I(sz,cz,ca),I(sz,cz,cyf)+q-.05,I(sz,cz,cb),3)<1)&(Z<4.17),HAIR)
for z0,z1 in((1.03,1.18),(1.24,1.40)): put(box(0,.40,-2.42,-1.73,z0,z1),GOLD)
put(box(0,.36,-2.36,-1.78,1.18,1.24),GOLD)
put((A>.88+.0*Z)&(A<1.31)&(Y>-1.56+.08*(n3>.6))&(Y<-1.1)&(Z>.95)&(Z<3.0),HAIR)
put(box(.86,1.33,-1.6,-1.07,1.81,2.06),GOLD)
# ---- moustache and mouth
put(box(0,.97,-2.6,-1.88,3.95,4.32)&(A<.58),0)
put(box(0,.55,-2.05,-1.5,3.9,4.36),SKIN); put(box(0,.55,-2.07,-1.85,4.33,4.40),HAIR)
put(box(0,.2,-2.18,-1.5,4.40,4.76),HAIR); put(box(.2,.6,-2.22,-1.5,4.29,4.76),HAIR)
put(box(.58,.79,-2.14,-1.5,3.94,4.62),HAIR); put(box(.77,.97,-2.05,-1.5,3.40,4.45),HAIR)
put(box(0,.2,-2.2,-1.8,3.9,4.16),HAIR)
# ---- helmet dome
dz=[6.5,7,7.5,7.8,8.0,8.2,8.4,8.5]; da=[1.75,1.70,1.55,1.36,1.16,.9,.62,.4]
df=[-2.06,-2.02,-1.92,-1.75,-1.55,-1.25,-.95,-.7]; db=[2.28,2.22,2.08,1.92,1.72,1.5,1.15,.8]
dome=lambda g:sec(sx if g==0 else 0*X,sy if g==0 else Y,I(sz,dz,da),I(sz,dz,df)-g,I(sz,dz,db)+g,2.35)
put((dome(0)<1)&(Z>6.4)&(Z<8.42),STEEL)
line=lambda z:np.interp(z,[4.6,4.87,7.5],[-2.49,-2.48,-2.02])
rf=I(Z,[7.5,7.7,7.85,8.05,8.2,8.4,8.58],[-2.02,-1.95,-1.93,-1.65,-1.38,-1.15,-.78]); rb=I(Z,[4.1,6.6,7.5,7.8,8.0,8.2,8.4,8.58],[2.32,2.32,2.2,2.0,1.8,1.55,1.4,.85])
put((A<.29)&(Y>np.where(Z<7.5,line(Z),rf))&(Y<rb)&(Z>6.0)&(Z<8.58),STEEL)
# ---- side plane helpers: shell of the helmet wall
wall=lambda a,f,b,n=2.55:sec(sx,sy,a,f,b,n)
out=wall(1.88,-2.2,2.3); 
def shell(m,g=0.,t=.55,p=STEEL): 
    put((sec(X if g else sx,Y if g else sy,1.86+g,-2.16-g,2.28+g,2.55)<1)&(sec(X,Y,1.86+g-t,-2.16-g+t,2.28,2.55)>1)&m,p)
eyehole=(A>.42)&(A<1.13)&(Y<-1.4)&(Z>5.46)&(Z<6.04)
shell(rect(-2.4,-1.5,5.05,5.46)&(A<1.28)); gog=(rect(-1.73,-1.54,5.05,5.65)|rect(-1.57,-1.33,5.24,5.82)|rect(-1.33,-.28,5.6,6.04)|rect(-1.33,-.98,5.43,6.04)|rect(-.68,-.46,5.43,5.7)|rect(-.3,.12,5.4,6.04))
# goggle side strip: inner backing only, skin is made of smooth oriented splats
put(gog&(sec(X,Y,1.78,-2.09,2.2,2.55)<1)&(sec(X,Y,1.35,-1.6,1.9,2.55)>1)&(A>1.1),STEEL); shell(rect(-.3,.12,4.5,5.45),t=.45)
# neck guard, flaring steps
ng=rect(.1,2.8,5.43,6.02)|rect(.3,2.8,5.25,5.5)|rect(.5,2.8,4.7,5.3)|rect(.68,2.8,4.5,4.72)|rect(.88,2.8,4.33,4.52)|rect(1.28,2.8,4.13,4.35)
fl=np.select([Z<4.33,Z<4.5,Z<4.7,Z<4.88],[.27,.18,.12,.06],0.)
put((sec(sx,sy,1.86+fl*.2,-2.16,2.28+fl,2.55)<1)&ng,STEEL)
put((A<.28)&(Y>1)&(Y<2.36)&(Z>4.9)&(Z<6.6),STEEL)
put(rect(.48,.7,4.7,5.25)&(sec(X,Y,1.95,-2.2,2.36,2.55)<1)&(A>1.3),STEEL)
# cheek plate drawn as a side-view outline, raised rim
st=[(-1.75,3.57),(-1.1,3.57),(-1.1,3.76),(-.78,3.76),(-.78,3.94),(-.55,3.94),(-.55,4.13),(-.29,4.13),(-.29,4.31),(-.08,4.31),(-.08,4.5),(.1,4.5),(.1,5.58),(-.08,5.58),(-.08,5.6),(-.46,5.6),(-.46,5.43),(-.67,5.43),(-.67,5.25),(-1.0,5.25),(-1.0,5.05),(-1.2,5.05),(-1.2,4.87),(-1.75,4.87)]
S=20; im=np.zeros((int(10.05/h)*4,len(ys)*4),np.uint8)
cv2.fillPoly(im,[np.array([[(y+2.7)/h*4,z/h*4] for y,z in st],np.int32)],1)
poly=ni.zoom(im,1/4,order=0)[:len(zs),:].T>0; core=ni.binary_erosion(poly,iterations=3)
P=np.broadcast_to(poly[None],V.shape);C=np.broadcast_to(core[None],V.shape)
V[P&(sec(X,Y,1.72,-2.05,2.2,2.55)>1)&(A>1.05)]=0
V[(A>1.0)&(Y<-1.72)&(Z>3.5)&(Z<4.95)]=0
put(P&(sec(X,Y,1.76,-2.07,2.17,2.55)<1)&(sec(X,Y,1.55,-1.85,2,2.55)>1)&(A>1.05),STEEL)
put(box(1.6,1.95,-.08,.1,4.5,5.58)|box(1.6,1.9,-.27,-.08,4.5,5.1)|box(1.6,2.0,-.3,-.08,4.31,4.5+.18),STEEL)
# ---- brow band, cross, studs, nasal
put((sec(sx,sy,1.93,-2.2,2.36,2.6)<1)&(Z>6.02)&(Z<6.6),STEEL)
put(box(.28,.48,-2.15,-1.7,5.83,6.05),STEEL)
put((A<.30)&(Y>line(Z))&(Y<-1.75)&(Z>4.87)&(Z<6.1),STEEL); put(box(0,.12,-2.49,-2.2,4.67,4.9),STEEL)
put(box(0,.49,-2.29,-1.9,6.24,6.44),STEEL)
for z in(6.34,6.93): put((A<.1)&(np.abs(Z-z)<.1)&(Y>line(Z)-.06)&(Y<-1.9),GOLD)
kz=np.argmin(np.abs(zs-6.33)); band=V[:,:,kz]>0
def stud(x,y): put((np.abs(A-x)<.09)&(np.abs(Y-y)<.09)&(np.abs(Z-6.33)<.09),GOLD)
for y in(-1.2,-.68,.2,.98,1.6): stud(np.abs(xs[band[:,np.argmin(np.abs(ys-y))]]).max()-.03,y)
for x,sg in((1.22,-1),(1.2,1)):
    yy_=ys[band[np.argmin(np.abs(xs-x))]]; stud(x,yy_.min()+.03 if sg<0 else yy_.max()-.03)
put((A<.1)&(np.abs(Z-6.33)<.1)&(Y>2)&(Y<2.42),GOLD); put(box(0,.46,2.0,2.38,6.24,6.44),STEEL,False)
# ---- horn sockets + horns
put((A>1.3)&(A<1.98)&(((np.abs(sy-.2)/.86)**2.6+(np.abs(sz-7.0)/.62)**2.6)<1)&(Z>6.4),STEEL)
fm=cv2.imread(K+'front_mask.png',0)>127; sm=cv2.imread(K+'side_mask.png',0)>127; fm=fm|fm[:,::-1]
def look(m,u,z): 
    # majority of the voxel footprint
    f=cv2.blur(m.astype(np.float32),(9,9)); return f[np.clip(((2200)-(z+.5)*200).astype(int),0,2199),np.clip(((u+5.5)*200).astype(int),0,2199)]>.5
fv=look(fm,X[:,0,:],Z[:,0,:]); sv=look(sm,Y[0],Z[0])
hm=fv.copy(); hm[(np.abs(X[:,0,:])<1.96)|(Z[:,0,:]<6.38)]=0
d=ni.distance_transform_cdt(np.pad(hm,1),'chessboard')[1:-1,1:-1]*h
hy0=[6.4,6.6,6.75,7.0,7.66,7.67,8.75,8.76,9.1,9.11,9.3,9.31,10]; hb=[.68,.68,.84,.9,.9,.68,.68,.5,.5,.3,.3,.12,.12]; hf=[-.28,-.28,-.42,-.47,-.47,-.29,-.29,-.29,-.29,-.29,-.29,-.29,-.29]
F=I(Z,hy0,hf);B=I(Z,hy0,hb); out_=np.clip((A-2.5)/.6,0,1)*(Z<7.7); F=F+.17*out_;B=B-.2*out_
r=np.where(d<.17,.2,np.where((d<.36)&(Z[:,0,:]<8),.1,0)); r=np.where(Z[:,0,:]>9.08,0,r)[:,None,:]
r=np.minimum(r,(B-F)*.28)
put((hm[:,None,:])&(Y>F+r)&(Y<B-r)&((Z<9.8)|(Y>-.1)),HORN)
# ---- carve with the picture outlines (side outline applies to everything; horns give the front outline)
V[~np.broadcast_to(fv[:,None,:],V.shape)]=0; V[~np.broadcast_to(sv[None],V.shape)]=0
# drop crumbs
l,n=ni.label(V>0); c=np.bincount(l.ravel()); V[np.isin(l,np.where(c<60)[0])]=0
fr=(V>0).any(1); sd=(V>0).any(0); print('front IoU',(fr&fv).sum()/(fr|fv).sum(),'side IoU',(sd&sv).sum()/(sd|sv).sum())
np.savez_compressed('tmp/vol.npz',gog=gog[0],poly=poly,core=core,V=V,xs=xs,ys=ys,zs=zs)
# quick look: depth maps + part ids
pal=np.array([[60,60,60],[180,140,120],[150,210,230],[30,100,150],[0,200,255],[140,140,240],[255,255,255]],np.uint8)
def pv(ax,rev,flipu):
    W=V if not rev else np.flip(V,ax); o=W>0; k=o.argmax(ax); hit=o.any(ax); p=np.take_along_axis(W,np.expand_dims(k,ax),ax).squeeze(ax)
    dd=k*h; gz=np.gradient(dd,axis=1); gu=np.gradient(dd,axis=0); s=np.clip(1-.5*dd/3+np.clip(gz*1.2,-.5,.4)+np.clip(gu*.5,-.3,.3),.25,1.3)
    im=np.clip(pal[p]*s[...,None],0,255)*hit[...,None]+90*(~hit[...,None]); im=im.transpose(1,0,2)[::-1]; return (im[:,::-1] if flipu else im).astype(np.uint8)
q=[pv(1,False,False),pv(0,True,False),pv(1,True,True)]; cv2.imwrite('tmp/vol.png',cv2.resize(np.hstack(q),None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST))
