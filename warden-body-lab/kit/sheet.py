"""python sheet.py ids out.png : compare against the sheet"""
import sys,json,subprocess,cv2,numpy as np
ids=sys.argv[1].split(','); H='/work/b1_beard/model.glb'; ex=json.loads(sys.argv[3]) if len(sys.argv)>3 else {}
V=[dict(az=0),dict(az=90),dict(az=180,hide=['cape']),dict(az=-35,el=10,persp=1),dict(az=145,el=12,persp=1)]
jobs=dict(load=[[i,f'/body/out/{i}.glb',H] for i in ids],shots=[dict(file=f'dbg/s_{i}_{k}.png',id=i,w=560,h=920,**{**v,**ex}) for i in ids for k,v in enumerate(V)]); json.dump(jobs,open('dbg/j.json','w')); subprocess.run(['node','shoot.cjs','dbg/j.json'],check=True)
a=cv2.imread('ref/sheet.jpg'); f=920/33/32; r=[]
for cx,gy in((332,1247),(1400,1252),(1861,1243)):
    x0=int(cx-560/2/f); y0=int(gy-15.8*32-460/f); c=a[y0:y0+int(920/f),x0:x0+int(560/f)]; r.append(cv2.resize(c,(560,920),interpolation=cv2.INTER_CUBIC))
r+=[np.full((920,560,3),255,np.uint8)]*2; rows=[np.hstack(r)]+[np.hstack([cv2.imread(f'dbg/s_{i}_{k}.png') for k in range(5)]) for i in ids]; cv2.imwrite(sys.argv[2],np.vstack(rows))
