"""Step 3: render with the real three.js splat renderer, push the colour error back into the splats that made it, repeat."""
import numpy as np,cv2,subprocess,sys,export
K='../../kit/'; d=dict(np.load('tmp/sp.npz')); P,S,N,C,PT=d['P'],d['S'],d['N'],d['C'].astype(np.float32),d['PT']; C0=C.copy()
V={'front':(P[:,0],-P[:,1],-N[:,1]),'side':(P[:,1],P[:,0],N[:,0]),'back':(-P[:,0],P[:,1],N[:,1])}; info={}
for v,(u,dep,f) in V.items():
    i=np.clip(((u+5.5)*100).astype(int),0,1099);j=np.clip((1100-(P[:,2]+.5)*100).astype(int),0,1099); z=np.full((1100,1100),-9.,np.float32); np.maximum.at(z,(j,i),dep.astype(np.float32)); z=cv2.dilate(z,np.ones((5,5)))
    info[v]=(j,i,(dep>z[j,i]-.04)&(f>.25)&((f>.9)|(PT==7)),np.clip(f,0,1)**2)
cav=(PT==1)&(np.abs(P[:,0])<.5)&(P[:,2]>5.46)&(P[:,2]<6.03)&(P[:,1]<-1.4)&(np.abs(N[:,0])>.5)
ref={v:cv2.resize(cv2.imread(K+f'{v}_color.png'),(1100,1100),interpolation=cv2.INTER_AREA).astype(np.float32)[...,::-1] for v in V}
# only correct where the original sample was trusted, and never drift far
for it in range(int(sys.argv[1])):
    subprocess.run(['node','../../kit/shoot.cjs','.'],check=True,stdout=subprocess.DEVNULL); num=np.zeros_like(C);den=np.zeros(len(C)); er=[]
    for v,(j,i,m,w) in info.items():
        o=cv2.imread(f'shots/{v}.png').astype(np.float32)[...,::-1]; e=ref[v]-o; er.append(np.abs(e[j[m],i[m]]).mean()); e=cv2.GaussianBlur(e,(0,0),.7); x=e[j,i]
        rw=ref[v][j,i]; rw=rw[:,0]-rw[:,2]; m=m&(np.abs(x).max(1)<70)&~d['FZ']&~((PT==5)&(np.abs(N[:,0])>.5))&~((PT==1)&(rw>16)&~cav)&~((PT==7)&((v!='side')|(rw>10))); num[m]+=x[m]*w[m,None]; den[m]+=w[m]
    g=den>0; C[g]+=.8*num[g]/den[g,None]; C=np.clip(np.clip(C,C0-48,C0+48),0,255); export.write(P,S,N,C); print(it,'mean error f/s/b',np.round(er,2),flush=True)
