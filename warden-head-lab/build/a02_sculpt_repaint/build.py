import numpy as np,json,struct,io,sys,cv2,torch,itertools,time
torch.set_num_threads(2); from parts import B
R=float(sys.argv[1]) if len(sys.argv)>1 else 60; T=2048; t0=time.time(); rng=np.random.default_rng(3)
# ---- occupancy for culling and AO
g=.04; O=np.array([-3.8,-3.2,-.6]); N=(190,170,270)
occ=np.zeros(N,bool); ctr=[O[a]+(np.arange(N[a])+.5)*g for a in range(3)]
for b in B:
    c=b['c']; lo=c.min((0,1,2)); hi=c.max((0,1,2)); 
    ii=[np.where((ctr[a]>lo[a])&(ctr[a]<hi[a]))[0] for a in range(3)]
    if min(map(len,ii))==0: continue
    P=np.stack(np.meshgrid(*[ctr[a][ii[a]] for a in range(3)],indexing='ij'),-1)
    tx=lambda ax,s,cy,cz:0
    # trilinear shapes here only slant in one axis: test against bilinear bounds
    u=(P-lo)/(hi-lo)
    def bound(ax,s):
        o=[a for a in range(3) if a!=ax]; cc=np.moveaxis(c,ax,0)[s][...,ax]; p,q=u[...,o[0]],u[...,o[1]]
        return cc[0,0]*(1-p)*(1-q)+cc[1,0]*p*(1-q)+cc[0,1]*(1-p)*q+cc[1,1]*p*q
    ok=np.ones(P.shape[:3],bool)
    for ax in range(3): ok&=(P[...,ax]>=bound(ax,0))&(P[...,ax]<=bound(ax,1))
    occ[np.ix_(*ii)]|=ok
def isocc(p):
    i=np.floor((p-O)/g).astype(int); ok=((i>=0)&(i<N)).all(-1); i=np.clip(i,0,np.array(N)-1); return occ[i[...,0],i[...,1],i[...,2]]&ok
# ---- faces
FC=[]; geo=[]
def grid4(q,nu,nv,pad=0):
    s=(np.arange(nu)+.5)/nu; t=(np.arange(nv)+.5)/nv; s,t=np.meshgrid(s,t); s,t=s[...,None],t[...,None]
    return q[0]*(1-s)*(1-t)+q[1]*s*(1-t)+q[2]*s*t+q[3]*(1-s)*t
AX=[(1,2),(2,0),(0,1)]
for bi,b in enumerate(B):
    c=b['c']; bv=b['bev']; pf={}
    un=lambda v:v/max(1e-9,np.linalg.norm(v))
    def fidx(ax,s):
        a1,a2=AX[ax]; idx=[]
        for p,q in((0,0),(1,0),(1,1),(0,1)):
            i=[0,0,0]; i[ax]=s;i[a1]=p;i[a2]=q; idx.append(tuple(i))
        return [idx[1],idx[0],idx[3],idx[2]] if s==0 else idx
    cul={}
    for ax in range(3):
        for s in(0,1):
            Q=np.array([c[i] for i in fidx(ax,s)]); n=un(np.cross(Q[1]-Q[0],Q[3]-Q[0])); m_=Q.mean(0); eu,ev=un(Q[1]-Q[0]),un(Q[3]-Q[0]); I=min(.025,.2*np.linalg.norm(Q[1]-Q[0])),min(.025,.2*np.linalg.norm(Q[3]-Q[0])); Q=np.array([Q[0]+eu*I[0]+ev*I[1],Q[1]-eu*I[0]+ev*I[1],Q[2]-eu*I[0]-ev*I[1],Q[3]+eu*I[0]-ev*I[1]])
            pts=grid4(Q,max(3,int(np.linalg.norm(Q[1]-Q[0])/.04)+1),max(3,int(np.linalg.norm(Q[3]-Q[0])/.04)+1))
            cul[ax,s]=bool((isocc(pts+n*.045)&isocc(pts+n*.02)).all())
    for i in itertools.product((0,1),repeat=3):
        e=[un(c[tuple(1-i[a] if a==k else i[a] for a in range(3))]-c[i]) for k in range(3)]
        for ax in range(3):
            pf[i,ax]=c[i]+sum(bv*e[a] for a in range(3) if a!=ax and not cul[a,i[a]])
    faces={}
    for ax in range(3):
        for s in(0,1):
            if cul[ax,s]: faces[ax,s]=None; continue
            idx=fidx(ax,s); Q=np.array([pf[i,ax] for i in idx]); n=un(np.cross(Q[1]-Q[0],Q[3]-Q[0]))
            w,h=np.linalg.norm(Q[1]-Q[0]),np.linalg.norm(Q[3]-Q[0])
            f=dict(Q=Q,n=n,idx=idx,b=b,w=max(3,int(np.ceil(w*R))),h=max(3,int(np.ceil(h*R)))); faces[ax,s]=f; FC.append(f)
    geo.append((b,pf,faces))
# ---- pack
pad=2; order=sorted(range(len(FC)),key=lambda i:-FC[i]['h']); x=y=0; sh=0
for i in order:
    f=FC[i]; W,Hh=f['w']+2*pad,f['h']+2*pad
    if x+W>T: x=0;y+=sh;sh=0
    f['x'],f['y']=x+pad,y+pad; x+=W; sh=max(sh,Hh)
print('boxes',len(B),'faces',len(FC),'atlas rows',y+sh,'of',T,round(time.time()-t0,1),'s'); assert y+sh<=T
# ---- AO at coarse res
G=torch.from_numpy(occ)
nd=56; k=np.arange(nd)+.5; ph=k*2.399963; r=np.sqrt(k/nd); hd=np.stack([r*np.cos(ph),r*np.sin(ph),np.sqrt(1-k/nd)],1)
steps=np.geomspace(.06,2.2,15)
co=[];nn=[]
for f in FC:
    f['aw'],f['ah']=max(2,int(f['w']/4)),max(2,int(f['h']/4)); p=grid4(f['Q'],f['aw'],f['ah']).reshape(-1,3); co.append(p); nn.append(np.repeat(f['n'][None],len(p),0))
P=np.concatenate(co);Nn=np.concatenate(nn); up=np.where(abs(Nn[:,2:])>.9,[[1.,0,0]],[[0,0,1.]]); tu=np.cross(up,Nn); tu/=np.linalg.norm(tu,axis=1,keepdims=True); tv=np.cross(Nn,tu)
Pt,Nt,Ut,Vt=[torch.from_numpy(a).float() for a in(P,Nn,tu,tv)]; vis=torch.zeros(len(P)); sky=torch.zeros(len(P)); Ot=torch.from_numpy(O).float(); Nm=torch.tensor(N)
for d in hd:
    D=Ut*float(d[0])+Vt*float(d[1])+Nt*float(d[2]); tr=torch.ones(len(P))
    for s in steps:
        i=torch.floor((Pt+Nt*.03+D*float(s)-Ot)/g).long(); ok=((i>=0)&(i<Nm)).all(1); i=torch.minimum(i.clamp(min=0),Nm-1)
        hit=G[i[:,0],i[:,1],i[:,2]]&ok; tr=torch.where(hit&(tr==1),torch.full_like(tr,min(.75,float(s)/2.2*.9)),tr)
    vis+=tr; sky+=tr*(.65+.35*D[:,2])
ao=(sky/sum(.65+.35*0 for _ in hd)).clamp(0,1.25).numpy(); print('ao',len(P),round(time.time()-t0,1),'s')
# ---- paint
def h3(i,s):  # hash noise on integer lattice
    n=(i[...,0]*374761393+i[...,1]*668265263+i[...,2]*2147483647%4294967291+s*974711)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
def vn(p,f,s):
    q=p*f; i=np.floor(q).astype(np.int64); t=q-i; t=t*t*(3-2*t); o=0
    for a in itertools.product((0,1),repeat=3): o=o+h3(i+np.array(a),s)*np.prod(np.where(np.array(a)==1,t,1-t),-1)
    return o
px=lambda p,c:(np.floor(p/c)+.5)*c
def s2l(c): c=np.asarray(c)/255.; return np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
C=json.load(open('colors.json')); C={k:np.array(v,float) for k,v in C.items()}
def seg(P2,pts,w,c=.04):
    q=px(P2,c); d=np.full(q.shape[:-1],9.)
    for a,b in zip(pts[:-1],pts[1:]):
        a,b=np.array(a),np.array(b); t=np.clip(((q-a)@(b-a))/((b-a)@(b-a)),0,1); d=np.minimum(d,np.linalg.norm(q-a-t[...,None]*(b-a),axis=-1))
    return d<w
CR=[('f',[(-1.03,7.17),(-.8,7.04),(-.65,6.86)],.03,.75),('f',[(.63,6.86),(.75,7.0),(.99,7.16)],.03,.75),('f',[(.95,7.0),(1.14,6.77)],.015,.4),('f',[(-.7,6.53),(-.62,6.44)],.03,.5),
('b',[(-1.35,5.43),(-.9,5.43)],.03,.75),('b',[(-.9,5.4),(-.62,5.14)],.03,.7),('b',[(.66,5.15),(.96,5.63)],.028,.35),('b',[(.64,6.88),(.92,7.14),(.68,7.55)],.02,.4),
('s',[(-1.85,6.87),(-1.7,7.14)],.025,.7),('s',[(1.8,7.12),(1.92,7.12)],.03,.6),('s',[(.6,5.62),(1.1,5.35)],.05,.12)]
alb=np.zeros((T,T,3),np.float32); mr=np.zeros((T,T,3),np.float32); em=np.zeros((T,T,3),np.float32); mr[...,1]=.7; filled=np.zeros((T,T),bool); k=0
PATCH=[(1,-1,-.1,.1,7.1,7.95,.12),(1,-1,-.1,.1,5.48,5.85,.17),(1,-1,-.1,.1,5.07,5.27,.17),(1,-1,-.5,.1,6.24,6.43,.12),(1,-1,.1,.7,6.24,6.43,.14),(1,-1,-.88,-.5,6.24,6.43,.10),(1,1,-.88,-.5,6.24,6.43,.10),(1,1,.5,.87,6.24,6.43,.12),(1,1,-.1,.08,5.45,5.63,.15),(1,1,-.1,.08,6.75,7.35,.10),(0,0,.5,.87,6.24,6.43,.08),(0,0,-.75,-.4,6.05,6.24,.05)]
for f in FC:
    w,h=f['w'],f['h']; b=f['b']; m=b['mat']; n=f['n']; P=grid4(f['Q'],w,h); na=f['aw']*f['ah']
    a=cv2.resize(ao[k:k+na].reshape(f['ah'],f['aw']).astype(np.float32),(w,h),interpolation=cv2.INTER_LINEAR); k+=na
    base=C[m]; tone=1+b['tone']*(1.3 if m!='gold' else 1)+(0 if b['flat'] else rng.normal(0,.03 if m=='steel' else .045)); v=np.full((h,w),tone); col=np.repeat(base[None,None],h,0).repeat(w,1)
    p5=px(P,.045); p2=px(P,.022)
    fine=vn(P,14,5)-.5; mid=vn(p5,3.2,1); mid2=vn(p5,7.5,2); big=vn(P,1.1,3)
    if m=='steel':
        v*=1+.10*(big-.5)+.07*fine+.05*(vn(p2,30,8)-.5)
        blot=np.clip((mid*.65+mid2*.35-.55)*9,0,1); v*=1-.17*blot                      # dull pixel stains
        pale=np.clip((vn(p5,2.6,11)*.6+vn(p5,8,12)*.4-.58)*9,0,1); v*=1+.13*pale          # bare metal
        col=col*(1+blot[...,None]*np.array([.03,0,-.05]))
        rust=np.clip((vn(p5,4,21)-.68)*6,0,1)*np.clip(1.1-a,0,1); col=col*(1-rust[...,None]*np.array([-.01,.05,.12]))
    elif m=='horn':
        v*=1+.10*(big-.5)+.06*fine+.05*(vn(p2,24,8)-.5); st=np.clip((mid*.6+mid2*.4-.57)*8,0,1); col=col*(1-st[...,None]*np.array([.12,.2,.30]))
        low=np.clip((2.5-abs(P[...,0]))/.6,0,1)*np.clip((8.2-P[...,2])/.5,0,1); col=col*(1-low[...,None]*np.array([.10,.17,.25]))
    elif m=='hair':
        v*=1+.10*(big-.5)+.05*fine+.06*(vn(p2,24,8)-.5); st=np.clip((mid2-.6)*6,0,1); col=col*(1-st[...,None]*np.array([.08,.13,.2]))
        gr=np.arange(h)[:,None]/h if abs(n[2])<.5 else np.full((1,1),.5); 
        z=P[...,2]; v*=1+.10*(np.clip((z-f['Q'][:,2].min())/(np.ptp(f['Q'][:,2])+1e-6),0,1)-.5)*(abs(n[2])<.5)
        warm=vn(P,1.7,31)-.5; col=col*(1+warm[...,None]*np.array([.02,-.05,-.14]))
    elif m=='gold': v*=1+.25*(vn(p5,9,2)-.5)+.12*(vn(p5,3,2)-.5)
    elif m=='skin': col=col*(1+(vn(P,2.5,4)-.5)[...,None]*np.array([.04,.16,.14])); v*=1+.06*fine
    cell=h3(np.floor((P-n*.05+np.array([.095,.04,.03]))/.19).astype(np.int64),77)-.5
    v*=1+cell*{'steel':.03,'horn':.12,'hair':.10,'skin':.08}.get(m,0)
    if m in('steel','hair') and abs(n[2])<.5:      # faces turned away from the round form fall into shade
        rn=np.stack([P[...,0]/1.9,(P[...,1]-.1)/2.3],-1) if P[...,2].mean()>2.5 or m=='steel' else np.stack([(np.abs(P[...,0]))*np.sign(P[...,0])/1.2,(P[...,1]+1.8)/.8],-1)
        rn=rn/(np.linalg.norm(rn,axis=-1,keepdims=True)+1e-6); fr=np.clip(rn@n[:2],0,1); v*=(.80+.22*fr) if m=='steel' else (.86+.16*fr)
    if m=='steel':
        for ax,sg,x0,x1,z0,z1,am in PATCH:
            if (sg and n[ax]*sg<.6) or (not sg and abs(n[0])<.6): continue
            U=P[...,0]*(-1 if sg>0 else 1) if ax==1 else P[...,1]; v=np.where((U>x0)&(U<x1)&(P[...,2]>z0)&(P[...,2]<z1),v*(1-am),v)
    if m in('steel',):
        for vw,pts,wd,am in CR:
            ax=dict(f=1,b=1,s=0)[vw]; sg=dict(f=-1,b=1,s=0)[vw]
            if (sg and n[ax]*sg<.6) or (not sg and abs(n[0])<.6): continue
            q=np.stack([P[...,0]*(-1 if vw=='b' else 1) if ax==1 else P[...,1],P[...,2]],-1); v=np.where(seg(q,pts,wd),v*(1-am),v)
    # edge wear on open (convex) edges, dirt in closed ones
    c=f['Q'].mean(0)
    for e,(i0,i1) in enumerate(((0,1),(1,2),(2,3),(3,0))):
        if b['flat']: break
        mp=(f['Q'][i0]+f['Q'][i1])/2; od=mp-c; od/=np.linalg.norm(od)+1e-9; pr=mp+od*.05
        ts=np.linspace(.1,.9,7)[:,None]; ep=f['Q'][i0]*(1-ts)+f['Q'][i1]*ts+od*.055
        conc=isocc(ep+n*.05).mean(); flush=isocc(ep-n*.05).mean()
        line={0:(slice(0,1),slice(None)),1:(slice(None),slice(w-1,w)),2:(slice(h-1,h),slice(None)),3:(slice(None),slice(0,1))}[e]
        if conc>.5: v[line]*=.86
        elif flush<.6:
            am={'steel':.20,'horn':.07,'hair':.06,'gold':.08}.get(m,.03)*(1.0 if n[2]>-.5 else .4)*(1.25 if od[2]>.5 else 1.0 if abs(od[2])<.5 else .55); v[line]*=1+am
        else: v[line]*=.93
    A1=np.clip(a,0,1.15); occl=.12+.88*A1**1.25 if m!='gold' else .4+.6*A1
    if m in('hair',): occl=.12+.88*A1**1.35
    if m=='hair' and n[1]>.6: occl=np.maximum(occl,.62)
    if n[2]<-.6: occl=occl*.82
    c3=s2l(np.clip(col,0,255))*(np.clip(v,0.05,2)**2.0*occl**1.25)[...,None]
    eg=np.zeros((h,w,3))
    if m=='glow':
        ex=np.abs(P[...,0]); q=np.exp(-(((ex-.74)/.2)**2+((P[...,2]-5.74)/.09)**2)); q=np.maximum(q,.8*(abs(n[0])>.6)); eg=np.stack([np.ones_like(q),.60+.38*q,.09+.55*q],-1); c3=c3*0+.02
    elif P[...,1].max()<-1.3 or m=='socket':
        d=np.sqrt((np.abs(P[...,0])-.74)**2*.55+(P[...,1]+1.85)**2+(P[...,2]-5.74)**2*1.3); inside=(np.abs(P[...,2]-5.74)<.36)&(P[...,1]>-2.15)&(np.abs(P[...,0])<1.35)
        gl=np.exp(-(d/.23)**1.6)*(inside)*(m in('socket','skin','dark')) + .28*np.exp(-(d/.33)**2)*inside*(m=='steel')
        eg=gl[...,None]*np.array([1.,.36,.05])*.75
        if m=='socket': eg=eg+np.array([.045,.016,.005])
    rough={'steel':.52,'horn':.72,'hair':.85,'gold':.38,'skin':.7}.get(m,.9); met={'steel':.25,'gold':.45}.get(m,0)
    X,Y=f['x'],f['y']
    for im,val in((alb,c3),(em,eg)): im[Y-pad:Y+h+pad,X-pad:X+w+pad]=np.pad(val,((pad,pad),(pad,pad),(0,0)),'edge')
    rr=np.clip(rough+(fine*.12)+(.12*(mid-.5)),.2,1); mm=np.stack([np.clip(a,0,1),rr,np.full_like(rr,met)],-1); mr[Y-pad:Y+h+pad,X-pad:X+w+pad]=np.pad(mm,((pad,pad),(pad,pad),(0,0)),'edge')
print('paint',round(time.time()-t0,1),'s')
l2s=lambda x:np.where(x<.0031308,x*12.92,1.055*np.maximum(x,1e-9)**(1/2.4)-.055)
from PIL import Image
def enc(a,q=93):
    s=io.BytesIO(); Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(s,'JPEG',quality=q,subsampling=0); return s.getvalue()
imgs=[enc(l2s(alb),94),enc(mr,85),enc(l2s(em),92)]
# ---- mesh
parts={}
for b,pf,faces in geo:
    M=parts.setdefault(b['part'],[[],[],[]]); V,Nv,U=M
    def tri(ps,uvs,n):
        for p,uv in zip(ps,uvs): V.append(p);Nv.append(n);U.append(uv)
    def uvof(f):
        x,y,w,h=f['x'],f['y'],f['w'],f['h']; e=.5; return dict(zip(f['idx'],[((x+e)/T,(y+e)/T),((x+w-e)/T,(y+e)/T),((x+w-e)/T,(y+h-e)/T),((x+e)/T,(y+h-e)/T)]))
    uvs={k:uvof(f) for k,f in faces.items() if f}
    for k,f in faces.items():
        if f: q=f['Q'];u=[uvs[k][i] for i in f['idx']]; tri([q[0],q[1],q[2],q[0],q[2],q[3]],[u[0],u[1],u[2],u[0],u[2],u[3]],f['n'])
    cen=b['c'].mean((0,1,2))
    for a in range(3):  # edges along axis a, between faces (o0,s0),(o1,s1)
        o=[x for x in range(3) if x!=a]
        for s0 in(0,1):
            for s1 in(0,1):
                fa,fb=(o[0],s0),(o[1],s1)
                if not(uvs.get(fa) and uvs.get(fb)): continue
                i=[0,0,0];i[o[0]]=s0;i[o[1]]=s1; j=list(i); j[a]=1; i,j=tuple(i),tuple(j)
                q=[pf[i,o[0]],pf[j,o[0]],pf[j,o[1]],pf[i,o[1]]]; n=np.cross(q[1]-q[0],q[3]-q[0]); 
                uA=uvs[fa]; uq=[uA[i],uA[j],uA[j],uA[i]]
                if n@(np.mean(q,0)-cen)<0: q=q[::-1];uq=uq[::-1];n=-n
                n=n/(np.linalg.norm(n)+1e-12); tri([q[0],q[1],q[2],q[0],q[2],q[3]],[uq[0],uq[1],uq[2],uq[0],uq[2],uq[3]],n)
    for i in itertools.product((0,1),repeat=3):
        ks=[(ax,i[ax]) for ax in range(3)]
        if not all(uvs.get(k) for k in ks): continue
        q=[pf[i,ax] for ax in range(3)]; n=np.cross(q[1]-q[0],q[2]-q[0]); 
        if n@(b['c'][i]-cen)<0: q=[q[0],q[2],q[1]];n=-n
        u=uvs[ks[0]][i]; tri(q,[u]*3,n/(np.linalg.norm(n)+1e-12))
binb=b'';views=[];acc=[];meshes=[];nodes=[]
def add(data,tgt=None):
    global binb
    while len(binb)%4: binb+=b'\0'
    v=dict(buffer=0,byteOffset=len(binb),byteLength=len(data)); 
    if tgt: v['target']=tgt
    binb+=data; views.append(v); return len(views)-1
tt=0
for name,(V,Nv,U) in parts.items():
    V=np.array(V,np.float32)[:,[0,2,1]]*[1,1,-1]; Nv=np.array(Nv,np.float32)[:,[0,2,1]]*[1,1,-1]; U=np.array(U,np.float32); al=np.hstack([V,Nv,U]).astype(np.float32); uq,inv=np.unique(al.round(5),axis=0,return_inverse=True); inv=inv.ravel(); tt+=len(inv)//3
    at={}
    for key,arr in(('POSITION',uq[:,:3]),('NORMAL',uq[:,3:6]),('TEXCOORD_0',uq[:,6:])):
        arr=np.ascontiguousarray(arr,np.float32)
        if key=='NORMAL': arr=arr/np.linalg.norm(arr,axis=1,keepdims=True)
        a=dict(bufferView=add(arr.astype(np.float32).tobytes(),34962),componentType=5126,count=len(arr),type='VEC2' if arr.shape[1]==2 else 'VEC3'); 
        if key=='POSITION': a['min']=arr.min(0).tolist();a['max']=arr.max(0).tolist()
        acc.append(a); at[key]=len(acc)-1
    acc.append(dict(bufferView=add(inv.astype(np.uint32).tobytes(),34963),componentType=5125,count=len(inv),type='SCALAR')); meshes.append(dict(name=name,primitives=[dict(attributes=at,indices=len(acc)-1,material=0)])); nodes.append(dict(name=name,mesh=len(meshes)-1))
iv=[add(i) for i in imgs]
while len(binb)%4: binb+=b'\0'
js=dict(asset=dict(version='2.0',generator='a02'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(binb))],images=[dict(bufferView=v,mimeType='image/jpeg') for v in iv],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],textures=[dict(source=i,sampler=0) for i in range(3)],
 materials=[dict(name='warden',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1),metallicFactor=1,roughnessFactor=1),occlusionTexture=dict(index=1,strength=.6),emissiveTexture=dict(index=2),emissiveFactor=[1,1,1])])
j=json.dumps(js).encode(); j+=b' '*(-len(j)%4)
open('model.glb','wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(binb))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(binb),0x004E4942)+binb)
print('tris',tt,'MB',round((28+len(j)+len(binb))/1e6,2),round(time.time()-t0,1),'s')
