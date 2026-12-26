import json,numpy as np
from scipy.spatial.transform import Rotation as Q
c=json.load(open('out/anims_new.json'))['clips']
for k,v in c.items():
    w=[]
    for b,q in v['rot'].items():
        q=Q.from_quat(q); d=np.degrees((q[:-1].inv()*q[1:]).magnitude()); j=np.abs(np.diff(d)); w.append((round(float(d.max()),1),b,round(int(d.argmax())/v['n'],2),'jump in speed',round(float(j.max()),1)))
        if v['loop']: w.append((round(float(np.degrees((q[-1].inv()*q[0]).magnitude())),1),b+' loop seam'))
    print(k,sorted(w,reverse=True,key=lambda a:a[0])[:4])
