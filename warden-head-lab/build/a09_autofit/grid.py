import cv2,numpy as np
K='../../kit/'
for v,(u0,u1) in dict(front=(-3.5,3.5),side=(-2.75,2.75)).items():
    a=cv2.imread(K+v+'_rgba.png',-1); m=a[...,3:]>0; a=np.where(m,a[...,:3],70).astype(np.uint8)
    for u in np.arange(-5,5.01,.5):
        i=int((u+5.5)*200); cv2.line(a,(i,0),(i,2199),(0,255,0) if u%1==0 else (0,120,0),1); 
    for z in np.arange(0,10.01,.5):
        j=int(2200-(z+.5)*200); cv2.line(a,(0,j),(2199,j),(0,255,0) if z%1==0 else (0,120,0),1)
    for z in range(0,11):
        cv2.putText(a,str(z),(int((u0+5.5)*200)+4,int(2200-(z+.5)*200)-4),0,1,(0,255,255),2)
    for u in range(-3,4):
        for z in (1.0,5,8.5): cv2.putText(a,str(u),(int((u+5.5)*200)+4,int(2200-(z+.5)*200)+26),0,.8,(255,255,0),2)
    a=a[:,int((u0+5.5)*200):int((u1+5.5)*200)]
    cv2.imwrite(f'grid_{v}_a.png',a[100:1150]); cv2.imwrite(f'grid_{v}_b.png',a[1000:2150])
