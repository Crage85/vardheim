import cv2,numpy as np,json
K='/tmp/claude-0/s/076148211845/scratchpad/kit/'
for v in('front','side','back'):
    a=cv2.imread(K+v+'_color.png')[...,::-1];l=cv2.imread(K+v+'_labels.png',0)
    for i,n in enumerate(['steel','horn','hair','gold','skin'],1):
        p=a[l==i]; 
        if len(p)>500: print(v,n,[np.percentile(p,q,axis=0).astype(int).tolist() for q in(20,50,80)])
