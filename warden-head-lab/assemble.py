import cv2,os,shutil,numpy as np
S='/tmp/claude-0/s/076148211845/scratchpad/'
for v in('front','side','back'):
    a=cv2.imread(S+f'kit/{v}_color.png'); m=cv2.GaussianBlur(cv2.imread(S+f'kit/{v}_mask.png',0),(0,0),1); im=np.dstack([a,m])[60:2140,350:1850]
    cv2.imwrite(S+f'page/ref/{v}.webp',cv2.resize(im,None,fx=.6,fy=.6,interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,88])
for d in sorted(os.listdir(S+'work')):
    if d[0]!='a': continue
    o=S+'page/heads/'+d[:3]; os.makedirs(o,exist_ok=True); w=S+'work/'+d+'/'
    for f in ['scene.js','splats.bin']+[x for x in os.listdir(w) if x.endswith('.webp') or x.endswith('_d.png')] if os.path.exists(w+'scene.js') else ['model.glb']:
        if os.path.exists(w+f): shutil.copy(w+f,o)
    a=cv2.imread(w+'shots/q1.png'); k=np.abs(a.astype(int)-[219,211,201]).sum(2)<8
    al=(~k*255).astype(np.uint8); cv2.imwrite(o+'/thumb.webp',cv2.resize(np.dstack([a,al])[70:1050,120:1100],(240,240),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,85])
