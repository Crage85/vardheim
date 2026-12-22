"""python kit/compare.py work/<name>  : renders in three.js, writes work/<name>/sheet.png (top row: reference, middle: ours, bottom: free angles) + scores"""
import sys,os,subprocess,json,cv2,numpy as np
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d=os.path.abspath(sys.argv[1])
subprocess.run(['node',R+'/kit/shoot.cjs',d],check=True); S=d+'/shots/'; N=1100; sc={}; top=[];mid=[]
for v in('front','side','back'):
    ref=cv2.resize(cv2.imread(f'{R}/kit/{v}_color.png'),(N,N),interpolation=cv2.INTER_AREA); m=cv2.resize(cv2.imread(f'{R}/kit/{v}_mask.png',0),(N,N))>127
    o=cv2.imread(S+v+'.png'); k=cv2.imread(S+v+'_k.png').astype(int); om=~((abs(k-[255,0,255])).sum(2)<60)
    i=m&om; la=cv2.cvtColor(ref,cv2.COLOR_BGR2LAB).astype(float); lb=cv2.cvtColor(o,cv2.COLOR_BGR2LAB).astype(float); w=np.array([100/255,1,1])
    b=lambda x:cv2.GaussianBlur(x,(0,0),4)
    ga,gb=[cv2.GaussianBlur(np.hypot(cv2.Sobel(x[...,0],6,1,0),cv2.Sobel(x[...,0],6,0,1)),(0,0),3)[i] for x in(la,lb)]
    sc[v]=dict(outline_iou=round(float(i.sum()/(m|om).sum()),4),colour_diff=round(float(np.linalg.norm((b(la)-b(lb))*w,axis=2)[i].mean()),2),detail_corr=round(float(np.corrcoef(ga,gb)[0,1]),3))
    bg=np.array([219,211,201]); rr=np.where(m[...,None],ref,bg).astype(np.uint8); top.append(rr);mid.append(o)
c=lambda a:a[:, 120:-120]
q=[cv2.imread(S+x+'.png') for x in('q1','q2','q3')]
sheet=np.vstack([np.hstack([c(x) for x in r]) for r in(top,mid,q)]); cv2.imwrite(d+'/sheet.png',cv2.resize(sheet,None,fx=.62,fy=.62,interpolation=cv2.INTER_AREA))
json.dump(sc,open(d+'/scores.json','w'),indent=1); print(json.dumps(sc,indent=1))
