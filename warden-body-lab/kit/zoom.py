"""python zoom.py ids out region : close-ups"""
import sys,json,subprocess,cv2,numpy as np
ids=sys.argv[1].split(','); H='/work/b1_beard/model.glb'; R={'up':([0,21,0],13),'mid':([0,14.5,0],12),'low':([0,5.5,0],12),'full':([0,15.8,0],33)}[sys.argv[3]]; hide=sys.argv[4].split(',') if len(sys.argv)>4 else []
V=[dict(az=0),dict(az=35,el=8),dict(az=-60,el=8),dict(az=150,el=8)]
json.dump(dict(load=[[i,f'/body/out/{i}.glb',H] for i in ids],shots=[dict(file=f'dbg/z_{i}_{k}.png',id=i,w=620,h=620,at=R[0],span=R[1],hide=hide,**v) for i in ids for k,v in enumerate(V)]),open('dbg/jz.json','w')); subprocess.run(['node','shoot.cjs','dbg/jz.json'],check=True)
cv2.imwrite(sys.argv[2],np.vstack([np.hstack([cv2.imread(f'dbg/z_{i}_{k}.png') for k in range(4)]) for i in ids]))
