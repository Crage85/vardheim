"""Pictures for checking a character. Every command writes one image and prints its path. Open it and really look.
python look.py <folder> compare            reference views on top, the model in the same pose, angle and scale below
python look.py <folder> overlay            the model's outline drawn over the reference views (shape errors show up as gaps)
python look.py <folder> turn               eight angles in the idle pose, plus night light
python look.py <folder> close head 8       four angles around a joint, 8 units across
python look.py <folder> film walk -90      eight moments of a move seen from an angle, with the ground line
options: --far 2  use the distant version     --hide shield,weapon"""
import sys,json,subprocess,tempfile,argparse,numpy as np,cv2
from pathlib import Path
KIT=Path(__file__).parent
def shoot(glb,shots=(),ev=(),plain=False):
    d=Path(tempfile.mkdtemp()); S=[]
    for i,o in enumerate(shots): S.append(dict(o,file=str(d/f'{i}.png')))
    j=d/'j.json'; j.write_text(json.dumps(dict(glb=str(Path(glb).resolve()),plain=plain,eval=list(ev),shots=S))); r=subprocess.run(['node',str(KIT/'shoot.cjs'),str(j)],capture_output=True,text=True,encoding='utf8',errors='replace')
    if r.stderr.strip(): print(r.stderr.strip(),file=sys.stderr)
    if r.returncode: sys.exit('Rendering failed. Run doctor.py to check the setup.')
    a=json.loads(r.stdout.strip().splitlines()[-1]); return [cv2.imread(s['file']) for s in S],a['info'],a['answers']
def label(im,t): cv2.putText(im,t,(8,20),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,0,170),1,cv2.LINE_AA); return im
def ref_crop(ch,v,w,h,tall):
    f,cx,gy,px=ch.VIEWS[v]; a=cv2.imread(str(ch.HERE/'ref'/f)); 
    if a is None: sys.exit(f'Cannot read {ch.HERE/"ref"/f}')
    k=h/(tall*px); M=np.array([[k,0,w/2-cx*k],[0,k,h*.955-gy*k]],np.float32); return cv2.warpAffine(a,M,(w,h),flags=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC,borderValue=(255,255,255))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('folder'); p.add_argument('what',choices=['compare','overlay','turn','close','film']); p.add_argument('args',nargs='*'); p.add_argument('--far',type=int,default=0); p.add_argument('--hide',default=''); a,extra=p.parse_known_args(); a.args+=extra
    import vox; ch=vox.load(a.folder); U=ch.METRES; work=Path(a.folder)/'work'; glb=work/(f'model_far{a.far}.glb' if a.far else 'model.glb'); hide=[h for h in a.hide.split(',') if h]
    if not glb.exists(): sys.exit('Nothing built yet. Run build.py first.')
    AZ=dict(front=0,side=-90 if getattr(ch,'FACES','left')=='right' else 90,back=180); tall=ch.TALL
    if a.what in('compare','overlay'):
        V=list(getattr(ch,'VIEWS',{})); h=920; w=max(560,int(h*getattr(ch,'WIDE',0)/tall))
        if not V: sys.exit('No VIEWS in character.py, so there is nothing to compare with.')
        at=[0,tall*(.955-.5)*U,0]; S=[dict(az=AZ.get(v,0),clip='picture_pose',w=w,h=h,span=tall*U,at=at,hide=hide) for v in V]; free=[dict(az=-35,el=10,persp=1,w=w,h=h,clip='idle',hide=hide)]
        im,_,_=shoot(glb,S+free); R=[ref_crop(ch,v,w,h,tall) for v in V]
        if a.what=='overlay':
            for r,m in zip(R,im): k=(np.abs(m.astype(int)-m[2,2].astype(int)).max(-1)>10).astype(np.uint8); c,_=cv2.findContours(k,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE); cv2.drawContours(r,c,-1,(255,0,255),2)
            o=np.hstack([label(r,'reference '+v+', model outline in pink') for r,v in zip(R,V)])
        else: 
            hero=getattr(ch,'HERO',None); q=np.full((h,w,3),255,np.uint8)
            if hero: b=cv2.imread(str(ch.HERE/'ref'/hero)); k=min(w/b.shape[1],h/b.shape[0]); b=cv2.resize(b,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); q[:b.shape[0],:b.shape[1]]=b
            o=np.vstack([np.hstack([label(r,'reference '+v) for r,v in zip(R,V)]+[q]),np.hstack([label(i,'model, same pose and angle') for i in im[:-1]]+[label(im[-1],'model, standing')])])
    elif a.what=='turn':
        S=[dict(az=z,el=8,persp=1,clip='idle',w=420,h=560,hide=hide) for z in range(0,360,45)]; im,_,_=shoot(glb,S+[dict(az=20,el=5,persp=1,clip='idle',w=840,h=1120,night=1,hide=hide)]); o=np.hstack([np.vstack([np.hstack(im[:4]),np.hstack(im[4:8])]),im[8]])
    elif a.what=='close':
        j=a.args[0]; sp=float(a.args[1]) if len(a.args)>1 else 8; off=[0,0,0]
        if j not in vox.J: sys.exit(f'No joint {j}. Joints: {", ".join(vox.J)}')
        gs=[g for g in vox.grids.values() if g.bone==j and g.m.any()]
        if gs: g=max(gs,key=lambda g:(g.m>0).sum()); c=(g.lo+(np.argwhere(g.m>0)+.5)*g.c); c=(c.min(0)+c.max(0))/2; off=[0,float(c[2])*U,0]
        im,_,_=shoot(glb,[dict(az=z,el=8,joint=j,off=off,span=sp*U,clip='idle',w=620,h=620,hide=hide) for z in(0,40,-60,150)]); o=np.hstack(im)
    else:
        c=a.args[0]; az=float(a.args[1]) if len(a.args)>1 else -90; F=[0,.125,.25,.375,.5,.625,.75,.875] if c in('idle','walk','run') else [0,.1,.2,.3,.45,.6,.8,1]; long=getattr(ch,'LONG',0)>tall; w,h=(640 if c=='death' or c.startswith('attack') or long else 400),440; sp=max(tall*1.25,getattr(ch,'LONG',0)*.8)*U; S=[dict(az=az,clip=c,f=f,w=w,h=h,span=sp,at=[0,sp*.44,tall*.36*U if c=='death' and not long else 0],hide=hide) for f in F]; im,_,_=shoot(glb,S)
        for i,f in zip(im,F): cv2.line(i,(0,int(h*.94)),(w,int(h*.94)),(0,0,220),1); label(i,f'{c} {f}')
        o=np.vstack([np.hstack(im[:4]),np.hstack(im[4:])])
    out=work/('_'.join([a.what,*map(str,a.args)]).replace('-','m')+(f'_far{a.far}' if a.far else '')+'.png'); cv2.imwrite(str(out),o); print(out)
