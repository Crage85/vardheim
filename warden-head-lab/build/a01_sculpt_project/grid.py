import cv2,numpy as np,sys
K='../../kit/'
# grid overlay crops: python grid.py view u0 u1 z0 z1 out
def crop(v,u0,u1,z0,z1,out,src=None,step=.5,W=1400):
    a=cv2.imread(src or K+f'{v}_rgba.png',-1); 
    if a.shape[2]==4: a=np.where(a[...,3:]>0,a[...,:3],90).astype(np.uint8)
    i0,i1=int((u0+5.5)*200),int((u1+5.5)*200); j0,j1=int(2200-(z1+.5)*200),int(2200-(z0+.5)*200)
    c=a[max(j0,0):j1,i0:i1]; s=W/max(c.shape[:2]); c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    for u in np.arange(np.ceil(u0/step)*step,u1,step):
        x=int((u-u0)*200*s); cv2.line(c,(x,0),(x,c.shape[0]),(255,0,255),1); cv2.putText(c,f'{u:g}',(x+2,12),0,.45,(0,0,255),1)
    for z in np.arange(np.ceil(z0/step)*step,z1,step):
        y=int((z1-z)*200*s); cv2.line(c,(0,y),(c.shape[1],y),(255,0,255),1); cv2.putText(c,f'{z:g}',(2,y-2),0,.45,(0,0,255),1)
    cv2.imwrite(out,c)
if __name__=='__main__':
    v=sys.argv[1]; crop(v,*map(float,sys.argv[2:6]),sys.argv[6])
