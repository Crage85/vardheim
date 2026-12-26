"""python film.py set out.png  clip:az:f1,f2,.. ... : film strips on the finished model with the floor line drawn"""
import json,subprocess,cv2,numpy as np,sys
u={'new':'/body/out/anims_new.json','old':'/body/out/anims.json'}[sys.argv[1]]; rows=[]; shots=[]; W,H,SP=330,380,34
for a in sys.argv[3:]:
    c,az,fs=a.split(':'); fs=[float(x) for x in fs.split(',')]; r=[]
    for f in fs: k=len(shots); shots.append(dict(file=f'dbg/q{k}.png',id='F',w=W,h=H,clip=c,f=f,az=float(az),el=1.5,span=SP,at=[0,14.5,0])); r.append((k,f'{c} {f}'))
    rows.append(r)
json.dump(dict(load=[],final='/body/out/warden_knight.glb',swap=u,shots=shots),open('dbg/jq.json','w')); subprocess.run(['node','shoot.cjs','dbg/jq.json'],check=True,stdout=-3)
m=max(map(len,rows)); G=int(H/2+14.5*np.cos(np.radians(1.5))*H/SP); im=[]
for r in rows:
    L=[]
    for k,t in r: i=cv2.imread(f'dbg/q{k}.png'); cv2.line(i,(0,G),(W,G),(0,0,220),1); cv2.putText(i,t,(6,18),0,.5,(0,0,160),1); L.append(i)
    L+=[np.full((H,W,3),255,np.uint8)]*(m-len(L)); im.append(np.hstack(L))
cv2.imwrite(sys.argv[2],np.vstack(im))
