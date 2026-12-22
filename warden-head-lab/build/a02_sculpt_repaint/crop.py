import cv2,sys,numpy as np
S='/tmp/claude-0/s/076148211845/scratchpad/'; 
r=[]
for v in sys.argv[2:]:
    a=cv2.imread('shots/'+v+'.png')
    if v in('front','side','back'):
        k=cv2.resize(cv2.imread(S+f'kit/{v}_rgba.png',-1),(1100,1100),interpolation=cv2.INTER_AREA); m=k[...,3:]>127; r.append(np.where(m,k[...,:3],(219,211,201)).astype(np.uint8)[:,180:920])
    r.append(a[:,180:920])
cv2.imwrite(sys.argv[1],np.hstack(r))
