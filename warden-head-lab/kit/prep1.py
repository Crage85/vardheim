import cv2,numpy as np
from scipy import ndimage as ni
K='/tmp/claude-0/s/076148211845/scratchpad/kit/'
PX=200; SZ=2200; Z0=-.5; U0=-5.5   # canvas: 11x11 units
# landmark rows as fraction of head height (horn tip=0, beard tip=1): tip,ridge top,brow stud,eye,cheek plate bottom,side braid band,centre band,tip
F=np.array([0,.142,.367,.4257,.643,.8086,.880,1]); 
SB=np.array([0,.154,.389,.4448,.659,.822,.886,1])
cfg={'front':(864,76,2268,F,1.0),'side':(675,79,1363,SB,1.0),'back':(644,80,1363,SB,.965)}
for n,(cx,t,b,L,sx) in cfg.items():
    a=cv2.imread(K+n+'_raw.png'); m=cv2.imread(K+n+'_mask0.png',0)>127
    m=ni.binary_fill_holes(m)
    # bleed colour outward so sampling at edges never picks background
    core=ni.binary_erosion(m,iterations=2 if n=='front' else 1); idx=ni.distance_transform_edt(~core,return_indices=True)[1]
    a=a[idx[0],idx[1]]
    h=b-t; j,i=np.mgrid[0:SZ,0:SZ].astype(np.float32)
    u=U0+(i+.5)/PX; z=Z0+(SZ-j-.5)/PX
    fr=np.interp(1-z/10,F,L); out=(z<0)|(z>10)
    my=(t+fr*h).astype(np.float32); mx=(cx+u/10*h/sx).astype(np.float32)
    r=cv2.remap(a,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    M=cv2.remap(m.astype(np.float32),mx,my,cv2.INTER_LINEAR); M[out]=0; M=((M>.5)*255).astype(np.uint8)
    cv2.imwrite(K+f'{n}_color.png',r); cv2.imwrite(K+f'{n}_mask.png',M)
    cv2.imwrite(K+f'{n}_rgba.png',np.dstack([r,M]))
    # coarse material labels: 0 bg 1 steel 2 horn 3 hair 4 gold 5 skin 6 glow
    q=cv2.bilateralFilter(r,9,40,9); B,G,R=[q[...,c].astype(int) for c in range(3)]; warm=R-B
    l=np.ones((SZ,SZ),np.uint8); l[warm>22]=3; l[(warm>22)&(z>6.25)]=2
    if n!='side': l[(l==2)&(abs(u)<1.95)]=1
    l[(R-G>18)&(G-B<26)&(warm>22)&(z<6)]=5
    l[(R>185)&(warm>85)&(G>120)]=4
    e=(abs(z-5.75)<.42)&(n!='back'); l[e&(R>225)&(G>150)]=6
    l=cv2.medianBlur(l,9); l[M==0]=0; cv2.imwrite(K+f'{n}_labels.png',l)
    pal=np.array([[40,40,40],[180,130,110],[150,210,230],[30,90,140],[0,200,255],[140,140,240],[255,255,255]],np.uint8)
    cv2.imwrite(K+f'_{n}.png',cv2.resize(np.hstack([np.where(M[...,None]>0,r,60),pal[l]]).astype(np.uint8),None,fx=.36,fy=.36,interpolation=cv2.INTER_AREA))
    ys,xs=np.where(M); print(n,'u',U0+xs.min()/PX,U0+xs.max()/PX,'z',Z0+(SZ-ys.max())/PX,Z0+(SZ-ys.min())/PX)
cv2.imwrite(K+'_all.png',np.hstack([cv2.imread(K+f'_{n}.png') for n in cfg]))
