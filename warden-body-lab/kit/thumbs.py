import json,subprocess,cv2
G=dict(chest=(['torso'],[0,20.5,0],11.5,20),waist=(['hips','skirt','scabbard'],[0,12,0],13,20),shoulders=(['armR','padR'],[-4.9,21,0],7.5,-35),hands=(['foreR'],[-6.1,15,0],8.6,-50),legs=(['thighR'],[-2.6,10.6,0],7.5,-25),boots=(['shinR','footR'],[-3,4.2,-.2],10,-25),cape=(['cape'],[0,14.8,0],19,160),shield=(['shield'],[7.15,15.7,2.35],13,50),sword=(['sword'],[-6.1,18,2],20,20))
S=[(p,v) for p in G for v in 'ABC']
json.dump(dict(load=[[v,f'/body/out/{v}.glb',None] for v in 'ABC'],shots=[dict(file=f'dbg/th_{p}{v}.png',id=v,w=420,h=420,az=G[p][3],el=8,span=G[p][2],at=G[p][1],only=G[p][0]) for p,v in S]),open('dbg/jh.json','w')); subprocess.run(['node','shoot.cjs','dbg/jh.json'],check=True)
for p,v in S: cv2.imwrite(f'page/thumbs/{p}-{v}.webp',cv2.resize(cv2.imread(f'dbg/th_{p}{v}.png'),(280,280),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,82])
