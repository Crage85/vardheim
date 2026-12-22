import cv2,numpy as np,sys
K='/tmp/claude-0/s/076148211845/scratchpad/kit/'
def crop(n,u0,u1,z0,z1,out,s=1.0,step=.5,img=None):
    a=cv2.imread(K+n+'_color.png') if img is None else img
    m=cv2.imread(K+n+'_mask.png',0); a=np.where(m[...,None]>0,a,90).astype(np.uint8)
    i=lambda u:int((u+5.5)*200); j=lambda z:int(2200-(z+.5)*200)
    c=cv2.resize(a[j(z1):j(z0),i(u0):i(u1)],None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    for u in np.arange(np.ceil(u0/step)*step,u1,step):
        x=int((u-u0)*200*s); cv2.line(c,(x,0),(x,c.shape[0]),(0,255,0) if abs(u)>1e-6 else (0,0,255),1); cv2.putText(c,f'{u:g}',(x+2,11),0,.4,(0,255,255),1)
    for z in np.arange(np.ceil(z0/step)*step,z1,step):
        y=int((z1-z)*200*s); cv2.line(c,(0,y),(c.shape[1],y),(0,255,0),1); cv2.putText(c,f'{z:g}',(2,y-2),0,.4,(255,255,0),1)
    cv2.imwrite(out,c)
if __name__=='__main__':
    O='/tmp/claude-0/s/076148211845/scratchpad/work/a04_relief/'
    crop('front',-2.1,2.1,3,8.8,O+'g_f.png',1.1); crop('side',-2.7,2.7,3,8.8,O+'g_s.png',1.1)
    crop('front',-2.1,2.1,0,4.2,O+'g_fb.png',1.1); crop('side',-2.7,2.7,0,4.2,O+'g_sb.png',1.1)
    crop('back',-2.1,2.1,0,8.8,O+'g_b.png',.9)
