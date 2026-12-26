"""Fast look at the sculpt next to the sheet: python quick.py out.png [skip,parts]"""
import sys,cv2,numpy as np
from sculpt import grids,J,C,MATS,HEAD
PAL=dict(steel=(118,126,135),trim=(158,162,168),steel_d=(98,107,117),mail=(84,89,96),fur=(112,96,82),fur_l=(142,127,112),leather=(82,60,47),belt=(88,62,48),cloth=(46,43,36),tunic=(84,64,55),tan=(136,115,92),bone=(178,166,142),gold=(226,185,110),rune=(255,225,140),blade=(170,225,245),wood=(128,97,72),blue=(111,160,185),white=(225,225,220),dark=(30,28,26),glove=(62,46,36),boot=(98,70,53),iron=(124,130,136))
P=np.array([PAL.get(m,(255,0,255)) for m in MATS],float); S=32
V={'front':(lambda p:(332+S*p[:,0]-60,1247-S*p[:,2]-210,p[:,1]),(585,1060)),'side':(lambda p:(1400+S*p[:,1]-1180,1252-S*p[:,2]-210,p[:,0]),(410,1060)),'back':(lambda p:(1861-S*p[:,0]-1545,1243-S*p[:,2]-210,-p[:,1]),(585,1060)),
'q':(lambda p:(290+S*(p[:,0]*.77+p[:,1]*.64),1040-S*(p[:,2]*.98+.17*(p[:,1]*.77-p[:,0]*.64)),p[:,1]*.77-p[:,0]*.64-.17*p[:,2]),(585,1060))}
OFF={'front':(60,210),'side':(1180,210),'back':(1545,210)}
def cloud(skip=()):
    out=[]
    for n,g in grids.items():
        if n in skip: continue
        o=np.pad(g.m>0,1); m=g.m>0; R,t=J[g.bone][2],J[g.bone][1]
        for a in range(3):
            for sg in(1,-1):
                k=m&~np.roll(o,-sg,a)[1:-1,1:-1,1:-1]; i=np.argwhere(k); p=g.lo+(i+.5)*C; p[:,a]+=sg*C/2; nr=np.zeros(3); nr[a]=sg; out.append((t+p@R.T,P[g.m[k]]*g.t[k][:,None],np.tile(R@nr,(len(i),1))))
    return [np.concatenate(q) for q in zip(*out)]
def head():
    import trimesh
    s=trimesh.load('../work/b1_beard/model.glb',force='scene'); m=trimesh.util.concatenate([x for x in s.dump()]); p,f=trimesh.sample.sample_surface(m,60000); nr=m.face_normals[f]; q=np.c_[p[:,0],-p[:,2],p[:,1]]+HEAD; return q,np.tile([120.,115,105],(len(q),1)),np.c_[nr[:,0],-nr[:,2],nr[:,1]]
def draw(cl,v):
    f,(w,h)=V[v]; u,vv,d=f(cl[0]); L=np.array({'front':[-.4,-.6,.7],'side':[-.7,-.3,.65],'back':[.4,.6,.7],'q':[-.7,-.3,.65]}[v]); sh=.62+.5*np.clip(cl[2]@(L/np.linalg.norm(L)),0,1); c=np.clip(cl[1]*sh[:,None],0,255); im=np.full((h,w,3),(222,226,229),np.uint8); zb=np.full((h,w),1e9)
    ux,vy=np.round(u).astype(int),np.round(vv).astype(int); H=3
    od=np.argsort(-d); r=np.arange(-H,H+1)
    for a in r:
        for b in r:
            x,y=ux[od]+a,vy[od]+b; k=(x>=0)&(x<w)&(y>=0)&(y<h); x,y,dd,cc=x[k],y[k],d[od][k],c[od][k]
            t=np.full((h,w),1e9); np.minimum.at(t,(y,x),dd); hit=dd<=t[y,x]; better=hit&(dd<zb[y,x]); im[y[better],x[better]]=cc[better]; zb[y[better],x[better]]=dd[better]
    return im
if __name__=='__main__':
    skip=sys.argv[2].split(',') if len(sys.argv)>2 else (); cl=cloud(skip); hd=head(); cl=[np.concatenate(q) for q in zip(cl,hd)]
    a=cv2.imread('ref/sheet.jpg')[...,::-1]; top=[];bot=[]
    for v in('front','side','back'):
        w,h=V[v][1]; x,y=OFF[v]; top.append(a[y:y+h,x:x+w]); bot.append(draw(cl,v))
    top.append(np.full((1060,585,3),255,np.uint8)); bot.append(draw(cl,'q')); im=np.vstack([np.hstack(top),np.hstack(bot)]); cv2.imwrite(sys.argv[1],im[...,::-1])
