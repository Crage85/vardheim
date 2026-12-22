import cv2,numpy as np
U='/root/.claude/uploads/eca89ed6-683a-5459-bfd6-a37bd05836c1/'
s=cv2.imread(U+'bb78cc3f-image.jpg'); f=cv2.imread(U+'73bf47df-image.jpg')
W=s.shape[1]//2; H=int(s.shape[0]*.952)
im={'front':f,'side':s[:H,:W],'back':s[:H,W:]}
for n,a in im.items():
    h,w=a.shape[:2]
    lab=cv2.cvtColor(a,cv2.COLOR_BGR2LAB).astype(np.float32)
    # background model: heavy inpaint from borders = per-row mean of left/right margins
    m=int(w*.05); bg=(lab[:,:m].mean(1)+lab[:,-m:].mean(1))/2
    bg=cv2.GaussianBlur(bg[:,None,:],(1,101),0)
    d=np.linalg.norm(lab-bg,axis=2)
    warm=(a[...,2].astype(int)-a[...,0])>14
    g=np.full((h,w),cv2.GC_PR_BGD,np.uint8)
    g[d>22]=cv2.GC_PR_FGD; g[(d>45)|(warm&(d>18))]=cv2.GC_FGD
    g[:, :m//2]=0; g[:,-m//2:]=0
    cv2.grabCut(a,g,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK)
    k=((g==1)|(g==3)).astype(np.uint8)
    nl,l,st,_=cv2.connectedComponentsWithStats(k,connectivity=8)
    big=[i for i in range(1,nl) if st[i,4]>400]; k=np.isin(l,big).astype(np.uint8)
    ys,xs=np.where(k); print(n,a.shape,'bbox x',xs.min(),xs.max(),'y',ys.min(),ys.max(),'comps',[tuple(st[i]) for i in big])
    cv2.imwrite(f'kit/{n}_raw.png',a); cv2.imwrite(f'kit/{n}_mask0.png',k*255)
    v=a.copy(); v[k==0]=(255,0,255); cv2.imwrite(f'kit/{n}_chk.png',cv2.resize(v,None,fx=1000/h,fy=1000/h,interpolation=cv2.INTER_AREA))
c=[cv2.imread(f'kit/{n}_chk.png') for n in im]; cv2.imwrite('kit/chk.png',np.hstack(c))
