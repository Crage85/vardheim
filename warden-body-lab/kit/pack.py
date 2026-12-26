"""out/*.npz -> page/base.json, page/parts/*.json, page/thumbs/*.webp, page/ref/*.webp"""
import base64,json,os,subprocess,cv2,numpy as np
from final import build
P=['chest','shoulders','hands','waist','legs','boots','cape','shield','sword']; os.makedirs('out/parts',exist_ok=True)
b64=lambda a,o:json.dump(dict(b64=base64.b64encode(open(a,'rb').read()).decode()),open(o,'w'))
build('out/base.glb',{},base='none'); b64('out/base.glb','page/base.json')
for p in P:
    for v in 'ABC': o=f'out/parts/{p}-{v}.glb'; build(o,{p:v},base='none',head=False,moves=False); b64(o,f'page/parts/{p}-{v}.json')
build('out/warden_knight.glb')
a=cv2.imread('ref/sheet.jpg'); W=lambda n,i:cv2.imwrite(f'page/ref/{n}.webp',i,[cv2.IMWRITE_WEBP_QUALITY,86])
for n,cx,gy,hw in(('front',332,1247,325),('side',1400,1252,300),('back',1861,1243,320)): W(n,a[max(0,gy-1085):gy+70,max(0,cx-hw):cx+hw])
h=cv2.imread('ref/hero.jpg'); W('hero',cv2.resize(h,(900,1200),interpolation=cv2.INTER_AREA))
