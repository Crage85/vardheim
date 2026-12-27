"""python build.py <character folder> [--draft] [--far N]
Sculpt + paint + joints + moves -> <folder>/work/model.glb (one mesh that bends at the joints, metres, feet on y=0, facing +z).
--draft  quarter-detail paint, for checking shapes quickly      --far 2 or 4  bigger blocks -> work/model_far2.glb, for distant copies"""
import sys,time,argparse,numpy as np,cv2
from pathlib import Path
from scipy.spatial.transform import Rotation as Q
a=argparse.ArgumentParser(); a.add_argument('folder'); a.add_argument('--draft',action='store_true'); a.add_argument('--far',type=int,default=0); a=a.parse_args(); t0=time.time()
import vox,paint,moves,glb; from vox import J,grids; ch=vox.load(a.folder); U=ch.METRES; T=moves.T; PP=2 if a.draft else 6; PAD=1; out=Path(a.folder)/'work'; out.mkdir(exist_ok=True)
if a.far: vox.coarse(a.far)
SEP=getattr(ch,'SEPARATE',{}); order=moves.order(); ji={b:i+1 for i,b in enumerate(order)}; clips=moves.humanoid(getattr(ch,'GRIP',None)) if getattr(ch,'MOVES','humanoid')=='humanoid' else {}
if hasattr(ch,'clips'): clips.update(ch.clips())
# ---------------------------------------------------------------- paint every piece and pack the rectangles into one picture
QS=[];tiles=[]
for n,g in grids.items():
    lo,fs=paint.surface(g,PP,getattr(ch,'decal',None))
    for ax,sg,cells,qi,q,col,gl,nx in fs: tiles.append((len(QS),cells,qi,q,ax,col,gl,nx)); QS+=[(n,ax,sg,lo,g.c)+tuple(x) for x in q]
if not QS: sys.exit('Nothing was sculpted: every piece is empty.')
R4=np.array([q[5:] for q in QS]); wh=np.c_[(R4[:,2]-R4[:,1])*PP+2*PAD,(R4[:,4]-R4[:,3])*PP+2*PAD]; area=(wh[:,0]*wh[:,1]).sum(); W=next(w for w in(256,512,1024,2048,4096) if area*1.12<=w*w*1.5 or w==4096); pos=np.zeros((len(QS),2),int); x=y=rh=0
for i in np.lexsort((-wh[:,0],-wh[:,1])):
    w,h=wh[i]
    if x+w>W: x=0; y+=rh; rh=0
    pos[i]=(x,y); x+=w; rh=max(rh,h)
H=int(np.ceil((y+rh)/64)*64); A=np.zeros((H,W,3),np.uint8); GL=np.zeros((H,W),np.uint8); NM=np.zeros((H,W,2),np.float32)
if H>8192: print('WARNING: paint picture is',W,'x',H,'. Many graphics cards stop at 8192. Use bigger blocks.')
for base,cells,qi,q,ax,col,gl,nx in tiles:
    o1,o2=paint.OTH[ax]; X=pos[base+qi,0]+PAD+(cells[:,o1]-q[qi,1])*PP; Y=pos[base+qi,1]+PAD+(cells[:,o2]-q[qi,3])*PP; r=np.arange(PP); xx=(X[:,None,None]+r[None,:,None]).repeat(PP,2); yy=(Y[:,None,None]+r[None,None,:]).repeat(PP,1); A[yy,xx]=col; GL[yy,xx]=gl; NM[yy,xx]=nx
for (x,y),(w,h) in zip(pos,wh):   # copy each rectangle's border outward so neighbours never bleed
    for t in(A,GL,NM): t[y,x:x+w]=t[y+1,x:x+w]; t[y+h-1,x:x+w]=t[y+h-2,x:x+w]; t[y:y+h,x]=t[y:y+h,x+1]; t[y:y+h,x+w-1]=t[y:y+h,x+w-2]
# ---------------------------------------------------------------- joints. Unturned pose: limbs straight down, every joint unrotated
OFF=moves.offsets(); wpar=moves.parent; OFF2=dict(OFF)
if 'weapon' in J: OFF2['weapon']=OFF['armR']+OFF['foreR']+OFF['weapon'] if J['weapon'][0]=='foreR' else OFF['weapon']
bind={}
for b in order: p=wpar(b); bind[b]=(bind[p] if p else 0)+OFF2[b]
G=glb.Out(); js=G.js; rest=clips.get('idle') or moves.picture(); f=lambda v:[round(float(q),6) for q in v]
js['nodes']=[dict(name=ch.NAME,children=[1]),dict(name='body',translation=f(np.array(rest['body'][0][0])*U),rotation=f(rest['body'][1][0]),scale=f(rest['body'][2][0]),children=[])]
for b in order: js['nodes'].append(dict(name=b,translation=f(np.array(rest['pos'][b][0] if b in rest['pos'] else OFF2[b])*U),rotation=f(rest['rot'][b][0]) if b in rest['rot'] else [0,0,0,1])); js['nodes'][ji[wpar(b)]+1 if wpar(b) else 1].setdefault('children',[]).append(len(js['nodes'])-1)
ibm=np.tile(np.eye(4),(len(order)+1,1,1))
for b in order: ibm[ji[b],3,:3]=-bind[b]*U      # stored column by column
js['skins']=[dict(joints=list(range(1,len(order)+2)),skeleton=1,inverseBindMatrices=G.acc_(ibm.reshape(-1,16),5126,'MAT4'))]
part=lambda bone:next((k for k,v in SEP.items() if bone in v),'body'); geo={}   # (part, material) -> lists
def addgeo(key,v,n,u,j,idx): e=geo.setdefault(key,[[],[],[],[],[],0]); [e[i].append(z) for i,z in enumerate((v,n,u,j))]; e[4].append(idx+e[5]); e[5]+=len(v)
sw=lambda v:np.stack([v[...,0],v[...,2],-v[...,1]],-1)
for n in grids:
    ids=[i for i,q in enumerate(QS) if q[0]==n]
    if not ids: continue
    V=np.zeros((len(ids),4,3)); UV=np.zeros((len(ids),4,2)); N=np.zeros((len(ids),4,3)); b=grids[n].bone
    for k,i in enumerate(ids):
        _,ax,sg,lo,c,pl,a0,a1,b0,b1=QS[i]; o1,o2=paint.OTH[ax]; px,py=pos[i]; aa=np.array([a0,a1,a1,a0]); bb=np.array([b0,b0,b1,b1]); v=np.zeros((4,3)); v[:,ax]=lo[ax]+pl*c; v[:,o1]=lo[o1]+aa*c; v[:,o2]=lo[o2]+bb*c; uv=np.c_[(px+PAD+(aa-a0)*PP)/W,(py+PAD+(bb-b0)*PP)/H]
        if (ax==0 and sg<0) or (ax==1 and sg>0) or (ax==2 and sg<0): v=v[::-1]; uv=uv[::-1]
        V[k]=v; UV[k]=uv; N[k,:,ax]=sg
    addgeo((part(b),0),(sw(V).reshape(-1,3)+bind[b])*U,sw(N).reshape(-1,3),UV.reshape(-1,2),np.full(len(ids)*4,ji[b]),(np.arange(len(ids))[:,None]*4+np.array([[0,1,2,0,2,3]])).ravel())
jpg=lambda a,q:cv2.imencode('.jpg',np.clip(a,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,q])[1].tobytes()
col=A[...,::-1].astype(np.float32)*.94; gl=GL[...,None]/255.; em=cv2.resize(np.clip(col*(.42+gl*.53),0,255),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); z=np.sqrt(np.clip(1-(NM**2).sum(-1),.1,1))
js['materials']=[dict(name='paint',pbrMetallicRoughness=dict(baseColorTexture=dict(index=G.image(jpg(col*(1-.75*gl),88),'image/jpeg')),baseColorFactor=[.74]*3+[1],metallicFactor=.12,roughnessFactor=.6),emissiveTexture=dict(index=G.image(jpg(em,82),'image/jpeg')),emissiveFactor=[1,1,1],normalTexture=dict(index=G.image(jpg(np.dstack([z,NM[...,1],NM[...,0]])*127.5+127.5,88),'image/jpeg')))]
# ---------------------------------------------------------------- finished .glb pieces made elsewhere (the Warden's head)
for ex in getattr(ch,'ADD',[]):
    h,hb=glb.read(ch.HERE/ex['file']); mo=len(js['materials']); to=len(js['textures'])
    io=len(js['images'])
    for im in h.get('images',[]): v=h['bufferViews'][im['bufferView']]; o=v.get('byteOffset',0); js['images'].append(dict(bufferView=G.view(hb[o:o+v['byteLength']]),mimeType=im['mimeType']))
    js['textures']+=[dict(source=t['source']+io,sampler=0) for t in h.get('textures',[])]
    for m in h['materials']:
        for box in(m,m.get('pbrMetallicRoughness',{})):
            for k in box:
                if k.endswith('Texture'): box[k]['index']+=to
        for k,v in ex.get('light',{}).get(m['name'],{}).items(): (m['pbrMetallicRoughness'] if k.startswith('base') else m)[k]=v
        js['materials'].append(m)
    if h.get('extensionsUsed'): js['extensionsUsed']=sorted(set(js.get('extensionsUsed',[]))|set(h['extensionsUsed']))
    for names,M4,p in glb.meshes(h,hb):
        b=next((j for pre,j in ex.get('joints',{}).items() if any(n.startswith(pre) for n in names)),ex['joint']); g_=lambda k:glb.array(h,hb,p['attributes'][k]); v=g_('POSITION')@M4[:3,:3].T+M4[:3,3]+T@np.array(ex['at'],float)-T@J[b][1]; nn=g_('NORMAL')@M4[:3,:3].T; nn/=np.linalg.norm(nn,axis=1,keepdims=True); addgeo((part(b),mo+p['material']),(v+bind[b])*U,nn,g_('TEXCOORD_0')[:,:2],np.full(len(v),ji[b]),glb.array(h,hb,p['indices']).ravel().astype(int))
tris=0
for name in ['body',*SEP]:
    pr=[]
    for (pt,mat),(v,n,u,j,idx,_) in geo.items():
        if pt!=name: continue
        v,n,u,j,idx=map(np.concatenate,(v,n,u,j,idx)); tris+=len(idx)//3; w=np.zeros((len(v),4)); w[:,0]=255; jj=np.zeros((len(v),4)); jj[:,0]=j
        pr.append(dict(attributes=dict(POSITION=G.acc_(v,5126,'VEC3',mm=True,target=34962),NORMAL=G.acc_(np.round(n*127),5120,'VEC3',True,target=34962),TEXCOORD_0=G.acc_(np.round(np.clip(u,0,1)*65535),5123,'VEC2',True,target=34962),JOINTS_0=G.acc_(jj,5121,'VEC4',target=34962),WEIGHTS_0=G.acc_(w,5121,'VEC4',True,target=34962)),indices=G.acc_(idx,5125 if len(v)>65535 else 5123,'SCALAR',target=34963),material=mat))
    if pr: js['meshes'].append(dict(name='mesh_'+name,primitives=pr)); js['nodes'].append(dict(name='mesh_'+name,mesh=len(js['meshes'])-1,skin=0)); js['nodes'][0]['children'].append(len(js['nodes'])-1)
# ---------------------------------------------------------------- moves
def track(an,node,path,a,Tm):
    a=np.array(a,float)
    if path=='rotation':
        for i in range(1,len(a)): a[i]*=np.sign(a[i]@a[i-1]) or 1
        o=G.acc_(np.round(a*32767),5122,'VEC4',True)
    else: o=G.acc_(a,5126,'VEC3')
    an['samplers'].append(dict(input=Tm,output=o,interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers'])-1,target=dict(node=node,path=path)))
for name,c in [('picture_pose',moves.picture()),*clips.items()]:
    lp=c['loop']; w=(lambda a:list(a)+[a[0]]) if lp else list; Tm=G.acc_(np.arange(c['n']+lp)/c['fps'],5126,'SCALAR',mm=True); an=dict(name=name,channels=[],samplers=[])
    for p,v in zip(('translation','rotation','scale'),c['body']): track(an,1,p,np.array(w(v))*(U if p=='translation' else 1),Tm)
    for k,v in c['rot'].items(): track(an,ji[k]+1,'rotation',w(v),Tm)
    for k,v in c['pos'].items(): track(an,ji[k]+1,'translation',np.array(w(v))*U,Tm)
    js['animations'].append(an)
name=f'model_far{a.far}.glb' if a.far else 'model.glb'; size=G.save(out/name); print(f"{out/name}: {tris} triangles, paint {W}x{H}, {size/1e6:.1f} MB, moves: {', '.join(clips) or 'none'}, {time.time()-t0:.0f} s"+(' (draft paint)' if a.draft else ''))
