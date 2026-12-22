"""measure lit result against the pictures per material, update gains.json"""
import cv2,json,os,numpy as np
D=os.path.dirname(os.path.abspath(__file__))+'/';K=D+'../../kit/'; M=['steel','horn','hair','gold','skin']; g=json.load(open(D+'gains.json')) if os.path.exists(D+'gains.json') else {}
L=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); f=lambda p:cv2.resize(cv2.imread(p),(1100,1100),interpolation=cv2.INTER_AREA)/255.
A={m:[] for m in M};B={m:[] for m in M}
for v in('front','side','back'):
    l=cv2.resize(cv2.imread(K+v+'_labels.png',0),(1100,1100),interpolation=cv2.INTER_NEAREST); r=L(f(K+v+'_color.png')); o=L(f(D+'shots/'+v+'.png')); k=cv2.imread(D+'shots/'+v+'_k.png').astype(int); om=abs(k-[255,0,255]).sum(2)>60
    for i,m in enumerate(M): s=cv2.erode((l==i+1).astype(np.uint8),np.ones((3,3)))*om>0; A[m].append(r[s]);B[m].append(o[s])
for m in M:
    a,b=np.concatenate(A[m]).mean(0),np.concatenate(B[m]).mean(0); q=a/b; g[m]=list(np.clip(np.array(g.get(m,[1,1,1]))*q,.4,3)); print(m,q.round(2),np.round(g[m],2))
json.dump(g,open(D+'gains.json','w'))
