"""Step 1: one hand-hinted + shading-cued depth map per picture. Step 2: fuse them (max of view SDFs) into a volume."""
import cv2,numpy as np
from scipy import ndimage as ni
K='/tmp/claude-0/s/076148211845/scratchpad/kit/'
V=.04; NX,NY,NZ=172,134,252; X0,Y0,Z0=-NX*V/2,-2.64,-.04
xc=X0+(np.arange(NX)+.5)*V; yc=Y0+(np.arange(NY)+.5)*V; zc=Z0+(np.arange(NZ)+.5)*V
col={n:cv2.cvtColor(cv2.imread(K+n+'_color.png'),cv2.COLOR_BGR2RGB) for n in('front','side','back')}
msk={n:cv2.medianBlur(cv2.imread(K+n+'_mask.png',0),7) for n in col}
lab={n:cv2.imread(K+n+'_labels.png',0) for n in col}
def smp(img,u,z,order=0):
    i=(np.asarray(u)+5.5)*200-.5; j=2200-(np.asarray(z)+.5)*200-.5
    return cv2.remap(img,i.astype(np.float32),j.astype(np.float32),[cv2.INTER_NEAREST,cv2.INTER_LINEAR][order],borderMode=cv2.BORDER_REPLICATE)
X,ZX=np.meshgrid(xc,zc,indexing='ij'); Y,ZY=np.meshgrid(yc,zc,indexing='ij'); A=abs(X)
ip=np.interp
mf=smp(msk['front'],X,ZX)>127; ms=smp(msk['side'],Y,ZY)>127
Lf,Ls,Lb=[cv2.GaussianBlur(cv2.cvtColor(col[n],cv2.COLOR_RGB2LAB)[...,0],(0,0),3).astype(np.float32) for n in('front','side','back')]
ysil=np.array([yc[c].min() if c.any() else 0 for c in ms.T]); ybak=np.array([yc[c].max() if c.any() else 0 for c in ms.T])
R=lambda U,Z,u0,u1,z0,z1:(U>=u0)&(U<u1)&(Z>=z0)&(Z<z1)
def cells(U,edges,val):
    """value of f at the facet centre, constant over each facet"""
    e=np.asarray(edges); k=np.clip(np.searchsorted(e,U,'right')-1,0,len(e)-2); return val((e[k]+e[k+1])/2)
def brick(L,U,Z,flip,reg,amp=.15,u0=.03,z0=3.61,p=.187,q=.183):
    """shading cue: a facet darker than its surroundings is recessed"""
    ku=np.floor((U-u0)/p); kz=np.floor((Z-z0)/q); s=np.linspace(.2,.8,4)
    m=np.mean([smp(L,flip*(u0+(ku+a)*p),z0+(kz+b)*q,1) for a in s for b in s],0)
    w=reg.astype(float); lo=ni.gaussian_filter(m*w,9)/np.maximum(ni.gaussian_filter(w,9),1e-3)
    d=np.clip((lo-m)/28.,-.45,1)*amp; return np.where(reg,np.round((d+.45*amp)/.04)*.04,0)
# ------------------------------------------------ guide dome (facets on the lines visible in the pictures)
zr=np.array([6.6,7.15,7.33,7.51,7.67,7.84,8.01,8.18,8.36]); wx=np.array([1.67,1.6,1.53,1.51,1.48,1.32,1.12,.61]); wy=np.array([2.02,1.98,1.93,1.76,1.56,1.38,1.1,.82])
xl=np.array([0,.3,.61,.98,1.18,1.36,1.53,1.7]); yl=np.array([0,.23,.44,.63,.82,1.0,1.2,1.37,1.56,1.76,1.93,2.05])
kz=np.clip(np.searchsorted(zr,ZX,'right')-1,0,7); dome=(ZX>=6.6)&(ZX<8.36)
def snap(v,l): l=np.asarray(l); return l[abs(np.asarray(v)[...,None]-l).argmin(-1)]
def ell(t,p=2.3): return np.clip(1-np.clip(t,0,1)**p,0,1)**(1/p)
dy=snap(cells(A,xl,lambda c:c)*0+wy[kz]*ell(cells(A,xl,lambda c:c)/(wx[kz]+.1)),yl)
kzy=np.clip(np.searchsorted(zr,ZY,'right')-1,0,7); domeS=(ZY>=6.6)&(ZY<8.36)
dx=snap((wx[kzy]+.02)*ell(cells(abs(Y),yl,lambda c:c)/(wy[kzy]+.1)),xl)
# ------------------------------------------------ horns
hm=mf&(A>1.93)&(ZX>6.2); ext=hm|((A>1.4)&(A<=1.95)&(ZX>6.45)&(ZX<7.4)); d=ni.distance_transform_edt(ext)*V
r=ni.grey_dilation(d,size=(11,11)); r=np.maximum(ni.gaussian_filter(r,2),.1); prof=np.sqrt(np.clip(1-(1-np.clip(d/r,0,1))**2,0,1))
prof=np.where(prof>.86,1,np.where(prof>.6,.72,.42)); 
hy0=np.where(zc<7.72,-.46,np.maximum(ysil,-.29)); hy1=np.where(zc<7.72,.87,np.where(zc>8.57,ybak,np.minimum(ybak,.67)))
hc=(hy0+hy1)/2; hr=(hy1-hy0)/2; prof=np.where(ZX>8.95,np.maximum(prof,.8),prof); prof=np.where(ZX>9.25,1,prof)
hornF=hc-hr*prof; hornB=hc+hr*prof
xmax=np.array([A[:,k][hm[:,k]].max()+V/2 if hm[:,k].any() else 0 for k in range(NZ)])
# ================================================= FRONT depth (y of first surface)
F=np.full(X.shape,-9.); 
F[dome]=-dy[dome]
boss=R(A,ZX,1.5,1.96,6.39,7.6); F[boss]=np.minimum(np.where(A>1.6,9,F),np.where((ZX>6.93)&(ZX<7.33),-.63,np.where(ZX<6.6,-.1,-.5)))[boss]
low=(ZX<6)&(ZX>4.6); F[low&(A>1.43)]=-1.33; F[low&(A>1.62)]=-1.0; F[low&(A>1.72)]=-.3
cheek=(ZX>=3.56)&(ZX<4.87)&(A>1.05); F[cheek]=-1.74
sk=R(A,ZX,0,1.27,3.95,5.06); F[sk]=np.where(A<.7,-1.87,np.where(A<.9,-1.8,-1.68))[sk]
F[R(A,ZX,0,.42,4.83,5.06)]=-2.2
F[R(A,ZX,1.05,1.27,3.56,4.87)]=-1.74
up=R(A,ZX,1.25,1.72,4.87,5.45); F[up]=np.where(ZX<5.03,-1.42,np.where(ZX<5.21,-1.21,-1.0))[up]
eye=R(A,ZX,.3,1.45,5.44,6.02); F[eye]=-1.62; F[R(A,ZX,.5,.97,5.63,5.84)]=-1.78; F[R(A,ZX,.3,1.3,5.84,6.02)]=-1.9
F[R(A,ZX,.3,.5,5.83,6.6)]=-2.17; 
bar=R(A,ZX,.3,1.22,5.06,5.46); F[bar]=np.where(A<.62,-2.21,np.where(A<1.05,-2.09,-1.92))[bar]
F[R(A,ZX,1.08,1.22,5.44,5.62)]=-1.75; F[R(A,ZX,1.2,1.43,5.24,5.62)]=-1.57; F[R(A,ZX,1.28,1.43,5.6,5.8)]=-1.47
# hair
wb=ip(ZX,[0,1.4,1.7,1.95,2.15,2.33,2.6,3.5,4.2],[.42,.42,.47,.5,.55,.62,.76,.76,.7])
by=ip(ZX,zc,ni.median_filter(ysil,5)); jaw=lambda a:ip(a,[.7,1.05,1.25,1.53,1.66,1.75,1.85],[-1.85,-1.72,-1.62,-1.1,-.78,-.5,-.1])
hair=(ZX<3.57)|((A>1.5)&(ZX<4.2))|(R(A,ZX,0,1.05,3.0,3.97))
F[hair]=cells(A,.03+.187*np.arange(-1,12),jaw)[hair]
cb=(A<wb)&(ZX<3.97); F[cb]=(np.minimum(by,-2.28)+.42*(1-ell(cells(A,.03+.187*np.arange(-1,6),lambda c:abs(c))/(wb+.12),2)))[cb]
cb2=R(A,ZX,0,.19,3.95,4.16); F[cb2]=-2.1
br=R(A,ZX,.8,1.4,.9,2.98); F[br]=np.where((A>.98)&(A<1.2),-1.56,-1.5)[br]
F[R(A,ZX,.6,.8,3.95,4.63)]=-1.97; F[R(A,ZX,.8,.98,3.4,4.46)]=-1.9; F[R(A,ZX,0,.6,4.31,4.76)]=-2.16; F[R(A,ZX,0,.2,4.42,4.76)]=-2.1
mo=R(A,ZX,0,.6,4.15,4.32); F[mo]=np.where(ZX>4.27,-1.8,-1.98)[mo]
hs=(smp(lab['front'],X,ZX)!=4)&((cb|br|(hair&~cheek))); F+=brick(Lf,X,ZX,1,hs)
F[hm]=hornF[hm]
# band
bl=[0,1.1,1.29,1.46,1.64,1.8,1.95]; bw=[0,.4,.63,.82,.93,.985]
bnd=R(A,ZX,.3,1.94,6.02,6.6); F[bnd]=cells(A,bl,lambda c:-2.15*np.where(c<1.1,1,ell(c/1.97,2.4)))[bnd]
F[R(A,ZX,.3,.5,6.02,6.6)]=-2.08; F[R(A,ZX,.3,.5,6.24,6.43)]=-2.28
st=(ZX>6.23)&(ZX<6.41)&(((A>1.11)&(A<1.29))|((A>1.57)&(A<1.63))|((A>1.75)&(A<1.81))); F[st]-=.05
# ridge / nose guard follows the side outline
ny=ip(ZX,[4.6,4.85,4.86,6.0,7.0,7.49,7.5,7.67,7.84,8.01,8.18,8.35],[-2.44,-2.46,-2.48,-2.34,-2.22,-2.13,-2.0,-1.95,-1.95,-1.75,-1.48,-1.17]); ny=np.where(ZX>7.5,by,ny)
nas=((A<.3)&(ZX>4.86))|((X>-.11)&(X<.12)&(ZX>4.66)&(ZX<4.9)); F[nas]=ny[nas]
F[(abs(X)<.11)&(((ZX>6.23)&(ZX<6.44))|((ZX>6.82)&(ZX<7.03)))]-=.06
crk=R(A,ZX,.58,1.15,6.8,7.2)&(smp(Lf,X,ZX)<78); F[crk]+=.1
# ================================================= BACK depth (y of last surface)
B=np.full(X.shape,9.); B[dome]=dy[dome]; b=boss&(A>1.6); B[b]=np.where((ZX>6.93)&(ZX<7.33),1.04,np.where(ZX<6.6,.5,.9))[b]
B[bnd|((A<.3)&(ZX>6.02)&(ZX<6.6))]=cells(A,bl,lambda c:2.3*np.where(c<1.1,1,ell(c/1.97,2.4)))[bnd|((A<.3)&(ZX>6.02)&(ZX<6.6))]
xs=[0,1.0,1.17,1.35,1.5,1.62,1.75,1.9,2.1]; sh=(ZX>=4.13)&(ZX<6.02); fl=np.where(ZX<4.32,.34,np.where(ZX<4.5,.24,np.where(ZX<4.69,.14,np.where(ZX<4.87,.07,0))))
shy=lambda c:2.18*np.where(c<1,1,ell(c/1.96,2.6)); B[sh]=(cells(A,xs,shy)+fl)[sh]
rb=(A<.28)&(ZX>4.69); B[rb]=ip(ZX,zc,ybak)[rb]; B[(A<.28)&sh&(ZX>4.69)]=2.26; B[R(A,ZX,.28,.47,4.69,4.87)]=2.3; B[R(A,ZX,0,.47,6.23,6.42)]=2.36; B[R(A,ZX,.12,.47,6.23,6.42)]=2.33; B[(A<.28)&(ZX>6.02)&(ZX<6.6)&~((ZX>6.23)&(ZX<6.42))]=2.33; B[(A<.11)&(ZX>6.23)&(ZX<6.42)]=2.4
st=(ZX>6.23)&(ZX<6.41)&(((A>1.08)&(A<1.27))|((A>1.57)&(A<1.63))|((A>1.75)&(A<1.81))); B[st]+=.05
hb=(ZX<4.13); B[hb]=cells(A,.03+.187*np.arange(-1,12),lambda c:2.16*ell(np.abs(c)/1.95,2.6))[hb]; B[hb&(A<.75)&(ZX<3.75)]+=.08
lo=ZX<2.99; B[lo]=9; B[lo&(A<wb+.03)]=np.where(ZX>1.78,-1.5,-1.72)[lo&(A<wb+.03)]; 
bk=hb&(smp(lab['back'],-X,ZX)!=4); off=brick(Lb,X,ZX,-1,bk&(ZX>=2.99)|(lo&(A<wb))); B-=off
B[hm]=hornB[hm]
crk=(ZX>5)&(ZX<7.6)&(A<1.4)&(A>.3)&(smp(Lb,-X,ZX)<72)&~((ZX>5.85)&(ZX<6.02)); B[crk]-=.08
# ================================================= SIDE depth (|x| of outermost surface)
S=np.full(Y.shape,9.); S[domeS]=dx[domeS]
bs=domeS&(R(Y,ZY,-.63,1.04,6.93,7.33)|R(Y,ZY,-.5,.9,6.6,7.5)); S[bs]=1.93; S[domeS&R(Y,ZY,-.82,1.24,6.6,7.15)&~bs]=1.67
bd=(ZY>=6.02)&(ZY<6.6); yb=[0,.6,1.0,1.37,1.55,1.75,1.95,2.1,2.25,2.45]; S[bd]=np.where(Y<0,cells(-Y,[0,.6,1.37,1.6,1.8,1.95,2.2],lambda c:1.92*ell(c/2.25,2.4)),cells(Y,[0,1.48,1.68,1.85,2.02,2.18,2.4],lambda c:1.92*np.where(c<1,1,ell(c/2.38,2.4))))[bd]
S[bd&(Y<-2.15)]=.5; S[bd&(Y<-2.29)]=.3
S[R(Y,ZY,-.1,.5,6.39,6.6)]=1.96
for c in(-1.78,-1.25,-.68,.2,.98,1.6,2.02): S[(abs(Y-c)<(.09 if c<1.9 else .04))&(ZY>6.23)&(ZY<6.41)]+=.05
s2=(ZY>=4.13)&(ZY<6.02); sf=np.where(ZY<4.32,.12,np.where(ZY<4.5,.1,np.where(ZY<4.69,.07,np.where(ZY<4.87,.04,0))))
m=s2&(Y>-.3); S[m]=(cells(Y,[-.3,1.43,1.62,1.8,1.95,2.07,2.26,2.42,2.62],lambda c:1.8*np.where(c<1,1,ell(np.clip(c,0,9)/2.36,2.6)))+sf)[m]
S[m&(Y>2.2)]=np.maximum(S,1.0+.8*sf/.12*.8)[m&(Y>2.2)]
S[R(Y,ZY,-1.33,-.28,5.4,6.02)]=1.7; S[R(Y,ZY,-.28,.1,5.4,6.02)]=1.64; S[R(Y,ZY,.1,.3,5.25,6.02)]=1.88
# upper-lip of the neck guard edge
for q in((.5,.69,4.69,5.25),(.1,.5,5.25,5.44),(.69,.9,4.5,4.7),(.89,1.29,4.32,4.5),(1.29,1.7,4.13,4.32)): S[R(Y,ZY,*q)]=1.9
S[R(Y,ZY,.1,.5,3.9,5.25)]=1.45; S[R(Y,ZY,.5,.69,3.9,4.69)]=1.5
hz=ZY<np.where(Y<.5,4.45,ip(Y,[.68,.69,.89,.9,1.28,1.29],[4.69,4.5,4.5,4.32,4.32,4.13])); 
Hj=lambda c:ip(c,[-1.85,-1.72,-1.62,-1.1,-.78,-.5,-.1,.2],[.7,1.05,1.2,1.5,1.62,1.72,1.78,1.7])
j=hz&(Y<.1)&(ZY<4.9); S[j]=cells(Y,-1.72+.187*np.arange(-5,12),Hj)[j]
j=hz&(Y>=.5); S[j]=cells(Y,.68+.187*np.arange(-1,10),lambda c:1.72*np.where(c<1,1,ell(c/2.45,2.4)))[j]
# face pixels
f=(Y<-1.33)&(ZY>5.44)&(ZY<6.02); S[f]=np.where(Y<-2.02,.5,1.3)[f]; S[R(Y,ZY,-1.8,-1.33,5.63,5.84)]=.98
S[R(Y,ZY,-2.25,-1.4,5.84,6.02)]=np.where(Y<-1.95,.5,1.35)[R(Y,ZY,-2.25,-1.4,5.84,6.02)]
f=R(Y,ZY,-2.24,-1.55,5.06,5.46); S[f]=np.where(Y<-2.08,.62,np.where(Y<-1.9,1.05,1.22))[f]
S[R(Y,ZY,-1.75,-1.45,5.44,5.62)]=1.22; S[R(Y,ZY,-1.58,-1.33,5.24,5.62)]=1.43; S[R(Y,ZY,-1.48,-1.33,5.6,5.8)]=1.43
f=(Y<-1.4)&(ZY>4.76)&(ZY<5.06); S[f]=np.where(Y<-1.87,.42,1.1)[f]
f=(Y<-1.7)&(ZY>3.4)&(ZY<=4.76); S[f]=np.where(Y<-2.02,.6,np.where(Y<-1.92,.8,.98))[f]
f=(Y<-1.72)&(ZY<3.97); wbY=ip(ZY,[0,1.4,1.7,1.95,2.15,2.33,2.6,3.5,4.2],[.42,.42,.47,.5,.55,.62,.76,.76,.7])
S[f]=(wbY*ell(cells(Y,-1.72+.187*np.arange(-5,1),lambda c:np.clip(-(c+2.03),0,1))/.47,2))[f]
f=(Y>=-1.72)&(ZY<2.98)&(ZY>.9); S[f]=np.where((Y>-1.48)&(Y<-1.2),1.36,1.28)[f]
hs=(ZY<4.5)&(smp(lab['side'],Y,ZY)==3)
S-=brick(Ls,Y,ZY,1,hs,u0=-1.72)
S[(Y<ip(ZY,[4.8,5.1,6.0],[-2.22,-2.24,-2.16]))&(ZY>4.6)&(ZY<6.02)]=.3
# cheek plate polygon, raised rim
cp=lambda c:ip(c,[-1.74,-1.1,-.78,-.55,-.3,-.1,.1],[1.27,1.5,1.62,1.7,1.76,1.82,1.88])
steps=[(-1.74,-1.42,3.56,4.86),(-1.42,-1.22,3.56,5.04),(-1.22,-1.1,3.56,5.23),(-1.1,-1.0,3.75,5.23),(-1.0,-.78,3.75,5.42),(-.78,-.68,3.94,5.42),(-.68,-.55,3.94,5.6),(-.55,-.48,4.12,5.6),(-.48,-.3,4.12,5.6),(-.3,-.1,4.3,5.62),(-.1,.1,4.49,5.6)]
pl=np.zeros(Y.shape,bool)
for q in steps: pl|=R(Y,ZY,*q)
S[pl]=cp(Y)[pl]; pad=np.pad(pl,8); er=ni.binary_erosion(pad,np.ones((9,9)))[8:-8,8:-8]; rim=pl&~er&~((Y>-.48)&(Y<-.1)&(ZY>5)); S[rim]+=.07
S[R(Y,ZY,-.28,-.09,4.49,5.1)]=1.94; S[R(Y,ZY,-.09,.1,4.49,5.6)]=1.99
# horn
k=ip(ZY,zc,xmax); hp=(Y>=ip(ZY,zc,hy0)-.02)&(Y<=ip(ZY,zc,hy1)+.02)&(ZY>6.57)&(k>0)
t=abs(Y-ip(ZY,zc,hc))/np.maximum(ip(ZY,zc,hr),.05); S[hp]=(k-np.where(ZY>9.25,0,np.where(t<.5,0,np.where(t<.8,.185,.37))))[hp]
# ================================================= FUSE
yy=yc[None,:,None]; ax=abs(xc)[:,None,None]
occ=mf[:,None,:]&ms[None]&(yy>=F[:,None,:])&(yy<=B[:,None,:])&(ax<=S[None])
def edges(o,p,lo,hi): return o+p*np.arange(np.floor((lo-o)/p),np.ceil((hi-o)/p)+1)
def regular(occ,reg,ex,ey,ez,th=.5,sym=True):
    """snap a region of the fused volume to the facet lattice seen in the pictures: a facet is solid if most of it is"""
    kx=np.searchsorted(ex,abs(xc) if sym else xc,'right'); 
    if sym: kx=np.where(xc<0,kx+len(ex)+2,kx)
    ky=np.searchsorted(ey,yc,'right'); kz=np.searchsorted(ez,zc,'right'); a,b,c=2*len(ex)+4,len(ey)+1,len(ez)+1
    idx=(kx[:,None,None]*b+ky[None,:,None])*c+kz[None,None,:]; w=np.bincount(idx[reg],minlength=a*b*c); v=np.bincount(idx[reg],weights=occ[reg],minlength=a*b*c)
    out=occ.copy(); out[reg]=(v/np.maximum(w,1)>th)[idx[reg]]; return out
XX,YY,ZZ=np.meshgrid(xc,yc,zc,indexing='ij'); AA=abs(XX)
hz=edges(3.61,.183,-.1,4.5); hy=edges(-1.72,.1885,-2.7,2.7)
occ=regular(occ,(AA>1.93)&(ZZ>6.2)&(hm[:,None,:]),edges(2.14,.193,1.9,3.5),edges(-.08,.1885,-.6,1),edges(9.81,.186,6.1,10.1),.45)
hy2=edges(-1.72,.09425,-2.7,2.7)
raw=occ.copy(); occ=regular(occ,(AA<.8)&(ZZ<3.97)&(YY<0),edges(.035,.19,-1,1),hy2,hz,.36,False)
gold=(ZZ>1.03)&(ZZ<1.4)&(AA<.5); occ[gold]=((mf[:,None,:]&ms[None])&(YY<-1.7)&(YY>-2.45))[gold]
occ=regular(occ,(AA>.83)&(AA<1.42)&(ZZ<2.52),edges(.893,.195,.6,1.6),edges(-1.55,.105,-2,-1),hz,.36)
g2=(ZZ>1.79)&(ZZ<2.06)&(AA>.8)&(AA<1.45); occ[g2]=((mf[:,None,:]&ms[None])&(YY<-1.07)&(YY>-1.6))[g2]
occ=regular(occ,(ZZ>=2.52)&(ZZ<3.56)&(YY<.4)&(AA>=.8),edges(.8,.095,.7,2),hy2,hz,.36)
occ=regular(occ,(ZZ<4.13)&(YY>=.4),edges(.03,.187,0,2),edges(.68,.187,.3,2.7),hz,.45)
ye=np.array([.23,.44,.63,.82,1.0,1.2,1.37,1.56,1.76,1.93,2.05]); ysym=np.r_[-ye[::-1],0,ye]
occ=regular(occ,(ZZ>=6.6)&(ZZ<8.36)&(AA>.3)&(AA<1.72)&~((AA>1.5)&(YY>-.7)&(YY<1.1)),xl,ysym,zr)
def stair(y,pts):
    """|x| limit as function of y from (x,y) corner list, going outward from the flat back/front"""
    lim=np.full(np.shape(y),-1.); 
    for x_,y_ in pts: lim=np.where(y<=y_,np.maximum(lim,x_),lim)
    return lim
BK=[(1.08,2.3),(1.27,2.18),(1.46,2.02),(1.64,1.85),(1.8,1.67),(1.92,1.48)]; FR=[(1.1,2.15),(1.29,1.95),(1.46,1.8),(1.64,1.6),(1.8,1.37),(1.92,.9)]
band=(ZZ>=6.02)&(ZZ<6.6)&(AA>.5)&(AA<1.95); occ[band]=(AA<=np.where(YY>0,stair(YY,BK),stair(-YY,FR)))[band]
kk=np.flatnonzero((zc>6.02)&(zc<6.6)); k0=np.flatnonzero(zc>6.1)[0]
base=occ[:,:,k0].copy(); far=(abs(xc)>.5)[:,None]
from scipy.ndimage import binary_dilation as bd_
grow=bd_(base,np.ones((3,3)))
for q in kk:
    z=zc[q]; o=base.copy()
    if 6.23<z<6.41:
        sx=np.zeros_like(o)
        for c in(1.2,1.6): sx|=((abs(abs(xc)-c)<(.09 if c==1.2 else .035))[:,None]&(abs(yc)>1.0)[None])
        for c in(-1.25,-.68,.2,.98,1.6): sx|=((abs(yc-c)<.09)[None]&(abs(xc)>1.4)[:,None])
        o=o|(grow&sx)
    occ[:,:,q]=np.where(far&~((abs(xc)>1.93)[:,None]),o,occ[:,:,q])
SH=[(1.0,2.19),(1.17,2.07),(1.35,1.93),(1.5,1.8),(1.62,1.62),(1.75,1.43),(1.84,.95)]
flz=ip(zc,[4.13,4.319,4.32,4.499,4.5,4.689,4.69,4.869,4.87],[.34,.34,.24,.24,.14,.14,.07,.07,0])[None,None]; sfz=ip(zc,[4.13,4.319,4.32,4.499,4.5,4.689,4.69,4.869,4.87],[.1,.1,.08,.08,.06,.06,.03,.03,0])[None,None]
sh3=(ZZ>=4.13)&(ZZ<6.02)&(YY>.95)&~((AA<.48)&(YY>2.0)); occ[sh3]=((AA<=stair(YY-flz,SH)+sfz)&ms[None])[sh3]
h3=(AA>1.93)&(ZZ>6.2)&hm[:,None,:]; op=ni.binary_opening(occ,np.ones((1,1,4)))&ni.binary_opening(occ,np.ones((3,1,1)))&ni.binary_opening(occ,np.ones((1,3,1))); occ[h3]=op[h3]
hr3=(ZZ<3.56); occ[hr3]&=(mf[:,None,:]&ms[None])[hr3]
l,n=ni.label(occ,np.ones((3,3,3))); sz=ni.sum(occ,l,range(1,n+1)); print('components',n,sorted(sz.astype(int))[-6:])
occ=np.isin(l,1+np.flatnonzero(sz>150)); occ=ni.binary_fill_holes(occ)
np.savez_compressed('vol.npz',occ=occ); print('voxels',occ.sum())
