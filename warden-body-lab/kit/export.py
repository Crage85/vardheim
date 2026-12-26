"""python export.py A [outdir]: out/A.npz + textures -> <outdir>/A.glb, one mesh per piece hung on named joints (standing as on the sheet)"""
import sys,json,struct,cv2,numpy as np
from rig import J
from vox import C
def quat(R):
    w=np.sqrt(max(0,1+R[0,0]+R[1,1]+R[2,2]))/2; x=np.copysign(np.sqrt(max(0,1+R[0,0]-R[1,1]-R[2,2]))/2,R[2,1]-R[1,2]); y=np.copysign(np.sqrt(max(0,1-R[0,0]+R[1,1]-R[2,2]))/2,R[0,2]-R[2,0]); z=np.copysign(np.sqrt(max(0,1-R[0,0]-R[1,1]+R[2,2]))/2,R[1,0]-R[0,1]); return [float(v) for v in(x,y,z,w)]
T=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)   # sheet axes -> three.js axes
EMI={'A':.5,'B':.5,'C':.42}; BAS={'A':.68,'B':.68,'C':.74}
def write(m,out,only=None,q=86,emi=None,bas=None,bone_of=None):
    from sculpt import grids
    d=np.load(f'out/{m}.npz'); bufs=[];views=[];acc=[];off=0
    def add(b,target=None):
        nonlocal off
        b+=b'\0'*(-len(b)%4); v=dict(buffer=0,byteOffset=off,byteLength=len(b)); 
        if target: v['target']=target
        views.append(v); bufs.append(b); off+=len(b); return len(views)-1
    def ac(a,ct,ty,norm=False,mm=False,target=34962):
        w=a.astype({5122:np.int16,5120:np.int8,5123:np.uint16,5125:np.uint32}[ct]); r=dict(bufferView=None,componentType=ct,count=len(a),type=ty); 
        if ty!='SCALAR' and w.shape[1]*w.itemsize%4: w=np.c_[w,np.zeros((len(w),(4-w.shape[1]*w.itemsize%4)//w.itemsize),w.dtype)]; r['_s']=w.shape[1]*w.itemsize
        if norm: r['normalized']=True
        if mm: r['min']=a.min(0).tolist(); r['max']=a.max(0).tolist()
        r['bufferView']=add(w.tobytes(),target); s=r.pop('_s',None)
        if s: views[r['bufferView']]['byteStride']=s
        acc.append(r); return len(acc)-1
    nodes=[dict(name='warden',children=[])]; ix={}
    for b,(p,t,R) in J.items():
        Rp,tp=(J[p][2],J[p][1]) if p else (np.eye(3),np.zeros(3)); lr=T@(Rp.T@R)@T.T; lt=T@(Rp.T@(t-tp)); ix[b]=len(nodes); nodes.append(dict(name=b,translation=[round(float(v),5) for v in lt],rotation=quat(lr))); par=ix[p] if p else 0; nodes[par].setdefault('children',[]).append(ix[b])
    meshes=[]
    for n,g in grids.items():
        if only and n not in only: continue
        v,u,nn=d[n+'_v'],d[n+'_u'],d[n+'_n']; k=np.arange(len(v)//4)[:,None]*4; idx=(k+np.array([[0,1,2,0,2,3]])).ravel()
        pr=dict(attributes=dict(POSITION=ac(np.round(v/C).astype(int),5122,'VEC3',mm=True),NORMAL=ac(nn*127,5120,'VEC3',True),TEXCOORD_0=ac(np.round(u*65535),5123,'VEC2',True)),indices=ac(idx,5123 if len(v)<65536 else 5125,'SCALAR',target=34963),material=0)
        meshes.append(dict(name=n,primitives=[pr])); nodes.append(dict(name='mesh_'+n,mesh=len(meshes)-1,scale=[C]*3)); nodes[ix[g.bone]].setdefault('children',[]).append(len(nodes)-1)
    col=cv2.imread(f'out/{m}_color.png').astype(np.float32)*{'A':1.2,'B':1.2,'C':.94}[m]; gl=cv2.imread(f'out/{m}_glow.png',0).astype(np.float32)[...,None]/255; e=EMI[m] if emi is None else emi; em=np.clip(col*(e+gl*(.95-e)),0,255); em=cv2.resize(em,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    col=col*(1-.75*gl); imgs=[];tex=[]
    def im(a,qq): b=cv2.imencode('.jpg',np.clip(a,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,qq])[1].tobytes(); n=len(b); i=add(b); views[i]['byteLength']=n; imgs.append(dict(bufferView=i,mimeType='image/jpeg')); tex.append(dict(source=len(imgs)-1,sampler=0)); return len(tex)-1
    b=BAS[m] if bas is None else bas
    mt=dict(name='paint_'+m,pbrMetallicRoughness=dict(baseColorTexture=dict(index=im(col,q)),baseColorFactor=[b,b,b,1],metallicFactor=0,roughnessFactor=.75),emissiveTexture=dict(index=im(em,82)),emissiveFactor=[1,1,1])
    if m=='C': mt['normalTexture']=dict(index=im(cv2.imread('out/C_normal.png'),88)); mt['pbrMetallicRoughness'].update(metallicFactor=.12,roughnessFactor=.6)
    js=dict(asset=dict(version='2.0',generator='warden body kit'),extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'],scene=0,scenes=[dict(nodes=[0])],nodes=nodes,meshes=meshes,materials=[mt],textures=tex,images=imgs,samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],accessors=acc,bufferViews=views,buffers=[dict(byteLength=off)])
    s=json.dumps(js,separators=(',',':')).encode(); s+=b' '*(-len(s)%4); bb=b''.join(bufs); open(out,'wb').write(b'glTF'+struct.pack('<III',2,28+len(s)+len(bb),len(s))+b'JSON'[:4]+s+struct.pack('<I',len(bb))+b'BIN\0'+bb) if False else open(out,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(s)+len(bb))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(bb),b'BIN\0')+bb)
    print(out,sum(len(d[n+'_v'])//2 for n in grids if not only or n in only),'tris',round((28+len(s)+len(bb))/1e6,2),'MB')
if __name__=='__main__': write(sys.argv[1],f'out/{sys.argv[1]}.glb')
