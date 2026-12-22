"""Starting shape: rough parametric parts on a 0.05 grid (indices x,y,z). Saves init.npz: lab (0 empty, part ids)."""
import numpy as np,cv2
from scipy import ndimage as ni
H=.05; X0,Y0,Z0=-3.45,-2.65,-.05; NX,NY,NZ=138,106,202
x=X0+(np.arange(NX)+.5)*H; y=Y0+(np.arange(NY)+.5)*H; z=Z0+(np.arange(NZ)+.5)*H
X,Y,Z=np.meshgrid(x,y,z,indexing='ij',sparse=True); AX=abs(X)
K='../../kit/'
def samp(v,u):  # mask sampled on grid -> [u,z]
    m=cv2.imread(K+v+'_mask.png',0).astype(np.float32)/255; m=cv2.blur(m,(10,10))
    i=((u+5.5)*200).astype(int); j=(2200-(z+.5)*200).astype(int); return m[np.clip(j,0,2199)][:,i].T
MF=samp('front',x); MS=samp('side',y); MB=samp('back',-x)
if __name__=='__main__':
    I=lambda zz,*pts:np.interp(zz,[p[0] for p in pts],[p[1] for p in pts])
    def ell(rx,yf,yb,p=2.3,cy=None):
        cy=(yf+yb)/2 if cy is None else cy
        ry=np.where(Y<cy,cy-yf,yb-cy); return (AX/np.maximum(rx,1e-3))**p+(abs(Y-cy)/np.maximum(ry,1e-3))**p<1
    zr=lambda a,b:(Z>=a)&(Z<b)
    def poly(pts): # polygon in the (y,z) plane
        im=np.zeros((NZ,NY),np.uint8); P=np.array([[(a-Y0)/H-.5,(b-Z0)/H-.5] for a,b in pts]); cv2.fillPoly(im,[np.round(P).astype(np.int32)],1); return im.T[None].astype(bool)
    L=np.zeros((NX,NY,NZ),np.uint8); 
    def put(m,k): L[np.broadcast_to(m,L.shape)]=k
    STEEL,HORN,HAIR,GOLD,SKIN,GLOW=1,2,3,4,5,6
    # face / neck core
    put(ell(I(Z,(3.6,1.35),(4.2,1.5),(5,1.6),(6.2,1.6)),I(Z,(3.6,-1.5),(4,-1.85),(5,-1.95),(5.4,-1.85),(6.2,-1.85)),1.7,2.3,0)&zr(3.45,6.3),SKIN)
    put((AX<.36)&(Y>-2.32)&(Y<-1.7)&zr(4.78,5.06),SKIN); put((AX<.28)&(Y>-2.25)&(Y<-1.7)&zr(5,6.2),SKIN)
    # jaw beard (wide, behind the centre beard)
    jb=I(Z,(2.5,-1.1),(2.75,-.8),(3,-.45),(3.3,-.2),(3.6,.1),(4.4,.2))
    put(ell(I(Z,(2.55,1.3),(3,1.45),(3.5,1.65),(4.4,1.78)),I(Z,(2.5,-1.8),(3.5,-2.0),(4.4,-1.9)),1.6,2.4,-.2)&(Y<jb)&zr(2.55,4.5)&~((AX<.55)&zr(3.98,4.4)&(Y<-1.75)),HAIR)
    # centre beard
    put(ell(I(Z,(0,.17),(.24,.2),(.25,.38),(.9,.38),(1,.32),(1.45,.34),(1.6,.42),(2,.52),(2.5,.72),(3,.8),(3.6,.72),(4.1,.4)),
        I(Z,(0,-2.28),(.45,-2.38),(1.5,-2.38),(2,-2.42),(2.6,-2.47),(3,-2.48),(3.5,-2.4),(3.9,-2.22),(4.1,-2.1)),
        I(Z,(0,-2.1),(.24,-2.1),(.25,-1.74),(1.5,-1.76),(2,-1.65),(2.5,-1.5),(4.1,-1.3)),2.8)&zr(0,4.12),HAIR)
    # moustache
    put(ell(1.02,-2.18,-1.2,2.4)&(((AX<.92)&zr(4.4,4.76)&(AX<.6+ (4.76-Z)*1.4))|((AX>.55)&(AX<.95)&zr(3.42,4.45))),HAIR)
    # side braids and gold
    bx=1.09; put((abs(AX-bx)<.2)&(abs(Y+1.33)<.22)&zr(1.18,3.2),HAIR); put((abs(AX-bx-.06)<.11)&(abs(Y+1.28)<.1)&zr(1,1.3),HAIR)
    put((abs(AX-bx)<.235)&(abs(Y+1.34)<.26)&zr(1.8,2.06),GOLD)
    put(ell(.4,-2.42,-1.73,3)&(zr(1.03,1.17)|zr(1.25,1.39)),GOLD); put(ell(.36,-2.38,-1.78,3)&zr(1.15,1.27),GOLD)
    # back hair
    hb=poly([(.5,4.8),(.68,3.75),(.85,3.57),(1.03,3.4),(1.25,3.2),(1.6,3.0),(2.3,3.0),(2.2,3.5),(2.05,4.4),(.5,4.8)])
    put(ell(I(Z,(3,1.45),(3.6,1.62),(4.4,1.76)),-2,I(Z,(3,2.28),(3.6,2.2),(4.2,2.05)),2.5,0)&hb,HAIR)
    # helmet shell below the band
    fl=I(Z,(4.15,.3),(4.5,.22),(4.85,.1),(4.95,0),(6.1,0))
    shell=ell(1.82+fl*.5,-2.2,2.22+fl,2.3,0)&~ell(1.56,-1.95,1.95,2.3,0)
    guard=poly([(.52,6.1),(.52,4.72),(.7,4.72),(.7,4.52),(.9,4.52),(.9,4.33),(1.3,4.33),(1.3,4.15),(2.6,4.15),(2.6,6.1)])
    strap=poly([(-.3,6.1),(-.3,5.1),(-.08,4.5),(.12,4.5),(.12,5.42),(.52,5.42),(.52,6.1)])
    cheek=poly([(-1.75,4.86),(-1.75,3.58),(-1.1,3.58),(-1.1,3.76),(-.8,3.76),(-.8,3.95),(-.55,3.95),(-.55,4.13),(-.3,4.13),(-.3,4.3),(-.08,4.3),(-.08,4.5),(.12,4.5),(.12,5.6),(-.45,5.6),(-.45,5.42),(-.68,5.42),(-.68,5.23),(-1,5.23),(-1,5.05),(-1.22,5.05),(-1.22,4.86)])
    brow=poly([(-1.33,6.1),(-1.33,5.42),(-1,5.42),(-1,5.6),(-.3,5.6),(-.3,6.1)])
    lower=poly([(-2.3,5.45),(-2.3,5.05),(-1.55,5.05),(-1.55,5.25),(-1.35,5.25),(-1.35,5.8),(-1.45,5.8),(-1.45,5.6),(-1.57,5.6),(-1.57,5.45)])
    put(shell&(guard|strap|brow|lower),STEEL)
    put(ell(1.86,-2.2,2.3,2.25,0)&~ell(1.6,-2,2,2.3,0)&cheek,STEEL)
    put((AX>1.6)&(AX<2.0)&(Y>.7)&(Y<.9)&zr(4.5,4.7),STEEL)
    # eyes
    put((abs(AX-.75)<.24)&(abs(Z-5.77)<.12)&(Y>-1.98)&(Y<-1.6),GLOW)
    # band, dome, ridge, nasal
    dome=lambda r,t,a:(((AX/(1.68+r))**2.35+(abs(Y-.07)/(2.12+r))**2.35)**(3.4/2.35)+(np.maximum(Z-6,0)/(t-6))**3.4<1)&(Z>=a)
    put(dome(0,8.36,6.0),STEEL); put(dome(.14,8.57,6.0)&(AX<.28),STEEL)
    put(ell(1.9,-2.18,2.36,2.35,.05)&zr(6.03,6.6),STEEL)
    ny=I(Z,(4.6,-2.5),(4.9,-2.46),(6.3,-2.27),(7.5,-2.1)); put((AX<np.where(Z<4.88,.115,.3))&(Y>=ny)&(Y<ny+.35)&zr(4.68,7.5),STEEL)
    put((AX<.5)&(abs(Z-6.33)<.1)&(abs(Y+2.2)<.09),STEEL)
    put((abs(Y-.05)<.32)&(AX<.5)&zr(6.23,6.43)&(Y<-9),STEEL)
    # horn mounts and horns from the outlines
    put(((abs(Y-.2)/.84)**3+(abs(Z-7.0)/.62)**3<1)&(AX>1.2)&(AX<1.95),STEEL)
    HF=(MF>.5)&(abs(x)[:,None]>1.95)&(z>6.38)[None]; 
    for k in np.where(z>6.38)[0]:
        yy=[(6.4,-.3,.6),(6.7,-.38,.72),(7,-.46,.87),(7.6,-.45,.87),(7.75,-.27,.68),(8.7,-.27,.68),(8.8,-.27,.5),(9.05,-.27,.5),(9.15,-.27,.3),(9.35,-.27,.12),(9.8,-.27,.12),(9.85,-.09,.12),(10,-.09,.12)]
        a=np.interp(z[k],[q[0] for q in yy],[q[1] for q in yy]); b=np.interp(z[k],[q[0] for q in yy],[q[2] for q in yy])
        for s in(-1,1):
            r=np.where(HF[:,k]&(np.sign(x)==s))[0]
            if len(r)<1: continue
            c=x[r].mean(); w=(x[r].max()-x[r].min()+H)/2
            m=(abs(x[r][:,None]-c)/w)**3.2+(abs(y[None]-(a+b)/2)/((b-a)/2))**3.2<1.15; q=L[r,:,k]; q[m]=HORN; L[r,:,k]=q
    # carve by outlines (visual hull)
    hull=(np.maximum(MF,0)>.35)[:,None,:]&(MS>.35)[None]; L[~hull]=0
    print('voxels',(L>0).sum()); np.savez_compressed('init.npz',lab=L)
