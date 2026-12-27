"""Small glTF binary reader/writer."""
import json,struct,numpy as np
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
class Out:
    def __init__(s): s.b=bytearray(); s.views=[]; s.acc=[]; s.js=dict(asset=dict(version='2.0',generator='voxel character kit'),scene=0,scenes=[dict(nodes=[0])],nodes=[],meshes=[],materials=[],textures=[],images=[],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],animations=[],skins=[])
    def view(s,raw,**k):
        while len(s.b)%4: s.b.append(0)
        s.views.append(dict(buffer=0,byteOffset=len(s.b),byteLength=len(raw),**k)); s.b.extend(raw); return len(s.views)-1
    def acc_(s,a,ct,ty,norm=False,mm=False,target=None):
        w=np.ascontiguousarray(np.asarray(a),dtype=CT[ct]); w=w.reshape(len(w),-1); r=dict(componentType=ct,count=len(w),type=ty); k={}
        if norm: r['normalized']=True
        if mm: r['min']=w.min(0).tolist(); r['max']=w.max(0).tolist()
        if target==34962:
            pad=-(w.shape[1]*w.itemsize)%4//w.itemsize
            if pad: w=np.c_[w,np.zeros((len(w),pad),w.dtype)]
            k['byteStride']=w.shape[1]*w.itemsize
        if target: k['target']=target
        r['bufferView']=s.view(w.tobytes(),**k); s.acc.append(r); return len(s.acc)-1
    def image(s,raw,mime): s.js['images'].append(dict(bufferView=s.view(raw),mimeType=mime)); s.js['textures'].append(dict(source=len(s.js['images'])-1,sampler=0)); return len(s.js['textures'])-1
    def save(s,path):
        js={k:v for k,v in s.js.items() if v or k=='scene'}; js.update(accessors=s.acc,bufferViews=s.views)
        while len(s.b)%4: s.b.append(0)
        js['buffers']=[dict(byteLength=len(s.b))]; t=json.dumps(js,separators=(',',':')).encode(); t+=b' '*(-len(t)%4); open(path,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(t)+len(s.b))+struct.pack('<I4s',len(t),b'JSON')+t+struct.pack('<I4s',len(s.b),b'BIN\0')+bytes(s.b)); return 28+len(t)+len(s.b)
def read(path):
    b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; return json.loads(b[20:20+n]),b[28+n:]
def array(js,bn,i):
    a=js['accessors'][i]; v=js['bufferViews'][a['bufferView']]; dt=np.dtype(CT[a['componentType']]); k=NC[a['type']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride') or k*dt.itemsize
    r=np.ndarray((a['count'],k),dt,bn,o,(st,dt.itemsize)).copy()
    return r.astype(np.float32)/np.iinfo(dt).max if a.get('normalized') else r
def meshes(js,bn):
    """every primitive with its node name and world matrix"""
    from scipy.spatial.transform import Rotation as Q
    out=[]
    def go(i,M,names):
        x=js['nodes'][i]; L=np.eye(4)
        if 'matrix' in x: L=np.array(x['matrix'],float).reshape(4,4).T
        else: L[:3,:3]=Q.from_quat(x.get('rotation',[0,0,0,1])).as_matrix()*np.array(x.get('scale',[1,1,1])); L[:3,3]=x.get('translation',[0,0,0])
        W=M@L; nm=names+[x.get('name','')]
        if 'mesh' in x:
            for p in js['meshes'][x['mesh']]['primitives']: out.append((nm,W,p))
        for k in x.get('children',[]): go(k,W,nm)
    for r in js['scenes'][js.get('scene',0)]['nodes']: go(r,np.eye(4),[])
    return out
