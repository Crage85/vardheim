"""Step 2: seed Gaussian splats on every exposed face of the surface, colour them from the picture that faces them. -> splats.bin, tmp/sp.npz"""
import numpy as np,cv2
from scipy import ndimage as ni
from scipy.spatial import cKDTree
K='../../kit/';d=np.load('tmp/vol.npz');V=d['V'];h=.05;O=np.array([d['xs'][0],d['ys'][0],d['zs'][0]]);o=V>0
R={v:cv2.cvtColor(cv2.imread(K+f'{v}_color.png'),cv2.COLOR_BGR2RGB).astype(np.float32) for v in('front','side','back')}
# local detail per picture
D={v:(lambda g:np.sqrt(np.maximum(cv2.blur(g*g,(11,11))-cv2.blur(g,(11,11))**2,0)))(cv2.GaussianBlur(a.mean(2),(0,0),1)) for v,a in R.items()}
B={v:cv2.GaussianBlur(a,(0,0),1.3) for v,a in R.items()}
def px(v,p):
    u={'front':p[:,0],'side':p[:,1],'back':-p[:,0]}[v]; return np.clip((2200-(p[:,2]+.5)*200).astype(int),0,2199),np.clip(((u+5.5)*200).astype(int),0,2199)
vis={ '+x':(np.cumsum(o[::-1],0)[::-1]==1),'-x':(np.cumsum(o,0)==1),'-y':(np.cumsum(o,1)==1),'+y':(np.cumsum(o[:,::-1],1)[:,::-1]==1)}
occ=ni.gaussian_filter(np.pad(o.astype(np.float32),8),4.5)
N=[('+x',(1,0,0),'side'),('-x',(-1,0,0),'side'),('+y',(0,1,0),'back'),('-y',(0,-1,0),'front'),('+z',(0,0,1),None),('-z',(0,0,-1),None)]
po=np.pad(o,1); P=[];S=[];NN=[];C=[];OK=[];PT=[];AO=[]
for k,(nm,n,v) in enumerate(N):
    sh=po[1+n[0]:po.shape[0]-1+n[0],1+n[1]:po.shape[1]-1+n[1],1+n[2]:po.shape[2]-1+n[2]]
    f=o&~sh; idx=np.argwhere(f); p=O+idx*h+np.array(n)*h/2; pt=V[f]
    a,b=[i for i in range(3) if n[i]==0]; T=np.eye(3)[[a,b]]
    st=np.ones((3,3)); st=np.expand_dims(st,[i for i in range(3) if n[i]!=0][0]); edge=(ni.convolve(f.astype(np.int16),st.astype(np.int16),mode='constant')<9)[f]
    seen=vis[nm][f]&f[f] if v else np.zeros(len(p),bool)
    det=np.zeros(len(p)); 
    if v: r,c=px(v,p); det=D[v][r,c]
    split=(seen&((det>5)|edge))|((~seen)&edge&False)
    q=O+idx*h+np.array(n)*.5*h+np.array(n)*4*0
    ao=occ[tuple((idx+8+np.array(n)*2).T)]
    for sel,off,s in((~split,[(0,0)],h),(split,[(-.25,-.25),(-.25,.25),(.25,-.25),(.25,.25)],h/2)):
        for i,j in off:
            pp=p[sel]+(i*T[0]+j*T[1])*h; P.append(pp);S.append(np.full(len(pp),s));NN.append(np.full(len(pp),k));PT.append(pt[sel]);AO.append(ao[sel])
            if v:
                r,c=px(v,pp); C.append((B if s==h else R)[v][r,c]); OK.append(seen[sel])
            else: C.append(np.zeros((len(pp),3)));OK.append(np.zeros(len(pp),bool))
P,S,NN,C,OK,PT,AO=[np.concatenate(x) for x in(P,S,NN,C,OK,PT,AO)]
C=C.astype(np.float32)
# reject samples that landed on another material (picture views disagree by a few px)
warm=C[:,0]-C[:,2]; L=C.mean(1)
bad=((PT==1)&(warm>25))|((PT==3)&(warm<16)&(L>95))|((PT==2)&(warm<12)&(L>110))|((PT==4)&(warm<50))
bad|=(PT==1)&(warm>25)&(P[:,2]<5.2)
bad|=(PT==1)&(warm>9)&((P[:,1]>-1.2)|(P[:,2]>6.6))
bad|=(PT==1)&(warm>9)&(P[:,2]>6.1)
cav=(PT==1)&(np.abs(P[:,0])<.5)&(P[:,2]>5.46)&(P[:,2]<6.03)&(P[:,1]<-1.4)&(NN<2)
bad&=~cav
OK&=~bad
# fill everything no picture shows from the nearest seen splats of the same material, then shade by facing + crevice
for p in range(1,7):
    m=PT==p; g=m&OK
    if p==5: g=g&(L>60)
    t=cKDTree(P[g]); f=np.where(m&~OK)[0]
    if not len(f): continue
    _,i=t.query(P[f],k=12); cc=C[g][i]; base=np.median(cc,1); z4=(NN[f]==4)|((NN[f]<2)&(P[f,2]>6.6)&(p==1))
    if z4.any() and p in(1,2): _,i=t.query(P[f[z4]],k=160); base[z4]=np.percentile(C[g][i],58,axis=1)
    sh=np.array([.9,.9,.88,.95,1.12,.58])[NN[f]]*np.clip(1.32-1.25*AO[f],.42,1.05); cell=np.floor(P[f]/.2+[.5,0,0]).astype(int); tint=np.random.default_rng(p).random(4096)[(cell@[73,151,283])%4096]*.13+.935
    fr=np.abs(P[f]/.2+[.5,0,0]-cell-.5); fr[np.arange(len(f)),NN[f]//2]=0; line=np.where((fr.max(1)>.36)&(NN[f]==4),.93,1)
    C[f]=base*(sh*tint*line)[:,None]
C=np.clip(C,0,255)
# faces a picture only sees at a glancing part of the head carry its dark edge shading: pull them toward the local tone
X_,Y_=np.abs(P[:,0]),P[:,1]; side=NN<2; graze=(side&((Y_>1.6)|(Y_<-1.5))&(PT==1))|((NN==2)|(NN==3))&(X_>1.55)&(PT==1); mix=np.where(graze,.5,np.where(side&(PT==3),.4,np.where(PT==2,.25,np.where(side&(PT==5)&(Y_<-1.2),.85,0.))))
for p in(1,2,3,5):
    f=np.where((PT==p)&(mix>0))[0]; m=np.where((PT==p)&OK)[0]; t=cKDTree(P[m]); _,i=t.query(P[f],k=100); C[f]+=mix[f,None]*(np.percentile(C[m][i],55,axis=1)-C[f])
Nv=np.array([n for _,n,_ in N],float)[NN]
# ---- cheek plates: smooth oriented splats on the helmet's curved wall, with a raised rim
a_,yf,yb,n_=1.85,-2.16,2.26,2.55; yc=(yf+yb)/2; bb=(yb-yf)/2; s=.03
yy=np.linspace(-1.75,.1,4000); xx=a_*(1-(np.abs(yy-yc)/bb)**n_)**(1/n_); L_=np.concatenate([[0],np.cumsum(np.hypot(np.diff(yy),np.diff(xx)))])
tt=np.arange(s/2,L_[-1],s); ty=np.interp(tt,L_,yy); tx=np.interp(tt,L_,xx); tz=np.arange(3.57+s/2,5.6,s)
gx=(tx/a_)**(n_-1)/a_; gy=np.sign(ty-yc)*(np.abs(ty-yc)/bb)**(n_-1)/bb; g=np.hypot(gx,gy); gx/=g; gy/=g
def cells(m,z): fy=np.clip(((ty-d['ys'][0])/h+.5).astype(int),0,len(d['ys'])-1); return m[np.ix_(fy,np.clip(((z-d['zs'][0])/h+.5).astype(int),0,len(d['zs'])-1))]
tz=np.arange(3.57+s/2,6.05,s); po_=cells(d['poly'],tz)&(tz<5.6)[None]; co=ni.binary_erosion(np.pad(po_,1),iterations=5)[1:-1,1:-1]
off=np.where(po_,np.where(co,0.,.06),-9.); bars=(ty[:,None]>-.27)&(tz[None]>4.5)&po_; off[bars]=np.maximum(off[bars],.06); off[(ty[:,None]>-.08)&bars]=.1
go=cells(d['gog'],tz)&~po_; off[go]=.03; po_=po_|go
Q=[];M=[];W=[]
def add(i,k,o,nrm,kind): Q.append(np.c_[tx[i]+gx[i]*o,ty[i]+gy[i]*o,tz[k]]);M.append(nrm);W.append(np.full(len(i),kind))
i,k=np.where(po_); add(i,k,off[i,k],np.c_[gx[i],gy[i],0*gx[i]],0)
pad=np.pad(off,1,constant_values=-9.)
for di,dk in((1,0),(-1,0),(0,1),(0,-1)):
    nb=pad[1+di:pad.shape[0]-1+di,1+dk:pad.shape[1]-1+dk]; e=po_&(nb<off-.01); i,k=np.where(e); lo=np.where(nb[i,k]<-1,-.14,nb[i,k]); hi_=off[i,k]
    nrm=np.c_[-gy[i]*di,gx[i]*di,np.full(len(i),float(dk))]; mv=np.c_[-gy[i]*di*s/2,gx[i]*di*s/2,np.full(len(i),dk*s/2)]
    for q in range(9):
        o_=hi_-s/2-q*s; u=o_>lo-s/2
        if u.any(): add(i[u],k[u],o_[u],nrm[u],1); Q[-1]+=mv[u]
Q,M,W=[np.concatenate(z) for z in(Q,M,W)]
cs=[]
r,c=px('side',Q); cS=B['side'][r,c]; wS=cS[:,0]-cS[:,2]
face=W==0; gd=face&(wS<10); t=cKDTree(Q[gd]); base=np.median(cS[gd][t.query(Q,k=14)[1]],1)
dark=face&(cS.mean(1)<70); cQ=np.where(gd[:,None],cS,base); up=M[:,2]; fr=-M[:,1]
cQ=np.where((~face)[:,None],base*(1+.18*np.clip(up,0,1)-.45*np.clip(-up,0,1)-.05*(np.abs(up)<.5))[:,None],cQ)
for sg in(1,-1):
    F=np.array([sg,1,1]); P=np.r_[P,Q*F];S=np.r_[S,np.full(len(Q),s)];Nv=np.r_[Nv,M*F];C=np.r_[C,cQ];OK=np.r_[OK,gd];PT=np.r_[PT,np.full(len(Q),7)]
C=np.clip(C,0,255)
print('splats',len(P),'seen',OK.mean())
np.savez('tmp/sp.npz',P=P,S=S,N=Nv,C=C,OK=OK,PT=PT,FZ=np.r_[graze|bad,np.zeros(2*len(Q),bool)])
import export; export.write(P,S,Nv,C)
