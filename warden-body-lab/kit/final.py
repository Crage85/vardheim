"""python final.py : best method per part + finished head + the game's moves -> out/warden_knight.glb (one file, joints named, new grounded moves + the game's moves)"""
import json,struct,sys,cv2,numpy as np
from vox import C
from rig import J
from sculpt import grids
from export import BAS,EMI
from scipy.spatial.transform import Rotation as Q
PICK=dict(shoulders='C'); HEAD='../work/b1_beard/model.glb'; an=json.load(open('out/anims.json')); clips=an['clips']; idle=clips['idle']
if __import__('os').path.exists('out/anims_new.json'): clips={**{'grounded_'+k:v for k,v in json.load(open('out/anims_new.json'))['clips'].items()},**clips}   # new moves first, then the game's own
BEARD=('beard','side_braid','braid_band')
def build(out,pick=PICK,q=86,base='A',head=True,moves=True):
    blob=bytearray();views=[];acc=[]
    def add(b,**k):
        while len(blob)%4: blob.append(0)
        views.append(dict(buffer=0,byteOffset=len(blob),byteLength=len(b),**k)); blob.extend(b); return len(views)-1
    def ac(a,ct,ty,norm=False,mm=False,target=None):
        w=np.asarray(a).astype({5126:np.float32,5122:np.int16,5120:np.int8,5123:np.uint16,5125:np.uint32}[ct]); r=dict(componentType=ct,count=len(w),type=ty); k={}
        if norm: r['normalized']=True
        if mm: r['min']=np.atleast_1d(w.min(0)).tolist(); r['max']=np.atleast_1d(w.max(0)).tolist()
        if ty!='SCALAR' and w.shape[1]*w.itemsize%4: w=np.c_[w,np.zeros((len(w),(4-w.shape[1]*w.itemsize%4)//w.itemsize),w.dtype)]
        if target==34962: k['byteStride']=w.shape[1]*w.itemsize
        if target: k['target']=target
        r['bufferView']=add(w.tobytes(),**k); acc.append(r); return len(acc)-1
    f=lambda v:[round(float(x),5) for x in v]
    par={b:J[b][0] for b in J}; par['weapon']='torso'; par['hips']='body'; nodes=[dict(name='warden',children=[]),dict(name='body',translation=f(idle['body'][0][0]),rotation=f(idle['body'][1][0]),scale=f(idle['body'][2][0]),children=[])]; nodes[0]['children']=[1]; ix={'body':1}
    names=list(J); 
    for b in names: ix[b]=len(nodes); nodes.append(dict(name=b,translation=f(idle['pos'][b][0] if b in idle['pos'] else an['offsets'][b]),rotation=f(idle['rot'][b][0]) if b in idle['rot'] else [0,0,0,1]))
    for b in names: nodes[ix[par[b] or 'body']].setdefault('children',[]).append(ix[b])
    mats=[];tex=[];imgs=[];meshes=[]
    def im(a,qq): i=add(cv2.imencode('.jpg',np.clip(a,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,qq])[1].tobytes()); imgs.append(dict(bufferView=i,mimeType='image/jpeg')); tex.append(dict(source=len(imgs)-1,sampler=0)); return len(tex)-1
    tris=0
    for m in 'ABC':
        R=json.load(open(f'out/{m}_rows.json')); bands=[k for k in R['parts'] if pick.get(k,base)==m]; use=[n for k in bands for n in R['parts'][k]]
        if not use: continue
        d=np.load(f'out/{m}.npz'); col=cv2.imread(f'out/{m}_color.png').astype(np.float32); H,W=col.shape[:2]; rowsel=np.concatenate([np.arange(*R['rows'][k]) for k in bands]); rowsel=np.r_[rowsel,np.full(-len(rowsel)%16,rowsel[-1])]; new=np.full(H+1,-1); new[rowsel]=np.arange(len(rowsel)); sh={}
        for k in bands:
            for n in R['parts'][k]: sh[n]=new[R['rows'][k][0]]-R['rows'][k][0]
        col=col[rowsel]*{'A':1.2,'B':1.2,'C':.94}[m]; gl=cv2.imread(f'out/{m}_glow.png',0)[rowsel].astype(np.float32)[...,None]/255; e=EMI[m]; em=cv2.resize(np.clip(col*(e+gl*(.95-e)),0,255),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
        mt=dict(name='paint_'+m,pbrMetallicRoughness=dict(baseColorTexture=dict(index=im(col*(1-.75*gl),q)),baseColorFactor=[BAS[m]]*3+[1],metallicFactor=0,roughnessFactor=.75),emissiveTexture=dict(index=im(em,82)),emissiveFactor=[1,1,1])
        if m=='C': mt['normalTexture']=dict(index=im(cv2.imread('out/C_normal.png')[rowsel],88)); mt['pbrMetallicRoughness'].update(metallicFactor=.12,roughnessFactor=.6)
        mats.append(mt); print(m,bands,'rows',len(rowsel))
        for n in use:
            v,u,nn=d[n+'_v'],d[n+'_u'].copy(),d[n+'_n']; u[:,1]=(u[:,1]*H+sh[n])/len(rowsel); idx=(np.arange(len(v)//4)[:,None]*4+np.array([[0,1,2,0,2,3]])).ravel(); tris+=len(idx)//3
            meshes.append(dict(name=n,primitives=[dict(attributes=dict(POSITION=ac(np.round(v/C),5122,'VEC3',mm=True,target=34962),NORMAL=ac(nn*127,5120,'VEC3',True,target=34962),TEXCOORD_0=ac(np.round(np.clip(u,0,1)*65535),5123,'VEC2',True,target=34962)),indices=ac(idx,5123 if len(v)<65536 else 5125,'SCALAR',target=34963),material=len(mats)-1)]))
            nodes.append(dict(name='mesh_'+n,mesh=len(meshes)-1,scale=[C]*3)); nodes[ix[grids[n].bone]].setdefault('children',[]).append(len(nodes)-1)
    # head
    h={}
    if head:
        b=open(HEAD,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; h=json.loads(b[20:20+n]); hb=b[28+n:]; oV,oA,oT,oI,oM,oMe,oN,oS=len(views),len(acc),len(tex),len(imgs),len(mats),len(meshes),len(nodes),1
        while len(blob)%4: blob.append(0)
        base=len(blob); blob.extend(hb)
        for v in h['bufferViews']: views.append({**v,'byteOffset':v.get('byteOffset',0)+base})
        for a in h['accessors']: acc.append({**a,'bufferView':a['bufferView']+oV}); 
        for i in h['images']: imgs.append({**i,'bufferView':i['bufferView']+oV})
        for t in h['textures']: tex.append(dict(source=t['source']+oI,sampler=1))
        for m in h['materials']:
            m=json.loads(json.dumps(m)); 
            if m['name']=='painted': m['emissiveFactor']=[.5]*3; m['pbrMetallicRoughness']['baseColorFactor']=[.56]*3+[1]   # same night brightness as the body
        
            for box in(m,m.get('pbrMetallicRoughness',{})):
                for k in box:
                    if k.endswith('Texture'): box[k]['index']+=oT
            mats.append(m)
        for me in h['meshes']:
            for p in me['primitives']: p['attributes']={k:a+oA for k,a in p['attributes'].items()}; p['indices']+=oA; p['material']+=oM
            meshes.append(me)
        WH=np.array([0,21.7-26,.95-.2]); JB=np.array(an['offsets']['beard']); 
        def walk(i,off,bd):
            x=dict(h['nodes'][i]); t=off+np.array(x.get('translation',[0,0,0])); assert 'matrix' not in x and x.get('rotation',[0,0,0,1])==[0,0,0,1],x; bd=bd or any(x.get('name','').startswith(p) for p in BEARD)
            kids=x.pop('children',[])
            if 'mesh' in x: x['mesh']+=oMe; x['translation']=f(t-(JB if bd else 0)); nodes.append(x); nodes[ix['beard' if bd else 'head']].setdefault('children',[]).append(len(nodes)-1)
            assert not kids or x.get('scale',[1,1,1])==[1,1,1]
            for k in kids: walk(k,t,bd)
        for i in h['scenes'][0]['nodes']: walk(i,WH,False)
        tris+=sum(acc[p['indices']]['count']//3 for me in h['meshes'] for p in me['primitives'])
    anims=[]
    for name,c in (clips.items() if moves else ()):
        n=c['n']; loop=c['loop']; w=(lambda a:np.r_[a,a[:1]]) if loop else (lambda a:a); T=ac(np.arange(n+loop)/c['fps'],5126,'SCALAR',mm=True); ch=[];sm=[]
        def track(node,path,a):
            a=np.array(a,float)
            if path=='rotation':
                for i in range(1,len(a)): a[i]*=np.sign(a[i]@a[i-1]) or 1
                aa=w(a); 
                if loop and aa[-1]@aa[-2]<0: aa[-1]*=-1
                A=ac(np.round(aa*32767),5122,'VEC4',True)
            else: A=ac(w(a),5126,'VEC3')
            sm.append(dict(input=T,output=A,interpolation='LINEAR')); ch.append(dict(sampler=len(sm)-1,target=dict(node=ix[node],path=path)))
        for p,a in zip(('translation','rotation','scale'),c['body']): track('body',p,a)
        for k,a in c['rot'].items(): track(k,'rotation',a)
        for k,a in c['pos'].items(): track(k,'translation',a)
        anims.append(dict(name=name,channels=ch,samplers=sm))
    ext=sorted(set(['KHR_mesh_quantization'])|set(h.get('extensionsUsed',[])))
    js=dict(asset=dict(version='2.0',generator='warden body kit'),extensionsUsed=ext,extensionsRequired=sorted({'KHR_mesh_quantization'}|set(h.get('extensionsRequired',[]))),scene=0,scenes=[dict(nodes=[0])],nodes=nodes,**(dict(materials=mats,textures=tex,images=imgs,meshes=meshes) if meshes else {}),samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071),(h.get('samplers') or [dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)])[0]],accessors=acc,bufferViews=views,**(dict(animations=anims) if anims else {}),buffers=[dict(byteLength=0)])
    while len(blob)%4: blob.append(0)
    js['buffers'][0]['byteLength']=len(blob); s=json.dumps(js,separators=(',',':')).encode(); s+=b' '*(-len(s)%4)
    open(out,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(s)+len(blob))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(blob),b'BIN\0')+blob); print(out,tris,'tris',round((28+len(s)+len(blob))/1e6,2),'MB',len(anims),'moves',len(mats),'materials')
if __name__=='__main__': build('out/warden_knight.glb')
