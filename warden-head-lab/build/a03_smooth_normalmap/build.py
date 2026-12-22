"""build.py : geometry -> UV -> bake picture-derived colour/normal/ORM/emissive -> model.glb"""
import os,sys; os.environ.setdefault('OMP_NUM_THREADS','2')
import bpy,numpy as np,cv2,time; from scipy import ndimage as ni; from scipy.spatial import cKDTree
D=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,D); K=D+'../../kit/'
import geom; cv2.setNumThreads(2); t0=time.time(); import json; G=json.load(open(D+'gains.json')) if os.path.exists(D+'gains.json') else {}; T=int(os.environ.get('TEX',3072))
MATS=['steel','horn','hair','gold','skin','glow']
def raster(P2,H,W,depth=None):
    """returns tri idx + bary; depth -> z-buffer (smaller wins)"""
    I=np.full((H,W),-1,np.int32); B=np.zeros((H,W,3),np.float32); Z=np.full((H,W),1e9,np.float32)
    for t,p in enumerate(P2):
        x0,y0=np.floor(p.min(0)).astype(int); x1,y1=np.ceil(p.max(0)).astype(int); x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,W-1),min(y1,H-1)
        if x1<x0 or y1<y0: continue
        a,b,c=p; d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d)<1e-9: continue
        X=np.arange(x0,x1+1)+.5; Y=(np.arange(y0,y1+1)+.5)[:,None]
        u=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/d; v=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/d; w=1-u-v
        k=(u>=-1e-4)&(v>=-1e-4)&(w>=-1e-4)
        s=(slice(y0,y1+1),slice(x0,x1+1))
        if depth is not None: z=u*depth[t,0]+v*depth[t,1]+w*depth[t,2]; k&=z<Z[s]; Z[s][k]=z[k]
        I[s][k]=t; B[s][k]=np.stack([u,v,w],-1)[k]
    return I,B,Z
def cull():
    """delete triangles never seen from a ring of directions"""
    c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); c=c.reshape(-1,3); t=np.array([p.vertices[:] for p in me.polygons]); seen=np.zeros(len(t),bool); tt=c[t]
    for el in(-35,0,35,75):
        for az in(range(0,360,45) if el<75 else(0,)):
            A,L=np.radians(az+el*.6),np.radians(el); fw=-np.array([np.sin(A)*np.cos(L),-np.cos(A)*np.cos(L),np.sin(L)]); r_=np.array([np.cos(A),np.sin(A),0]); up=np.cross(r_,fw)
            q=tt-[0,0,5]; I_,_,_=raster(np.stack([(q@r_+5.8)*60,(5.8-q@up)*60],-1),696,696,q@fw); seen[np.unique(I_[I_>=0])]=1
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.faces[i] for i in np.where(~seen)[0]],context='FACES'); bm.to_mesh(me); bm.free(); print('kept',seen.sum(),'of',len(seen),'t%.0f'%(time.time()-t0))
parts=geom.build(); V=[];F=[];pm=[]
for n,m,v,f in parts:
    o=len(V); V+=v.tolist(); F+=[tuple(i+o for i in q) for q in f]; pm+=[MATS.index(m)]*len(f)
bpy.ops.wm.read_factory_settings(use_empty=True)
me=bpy.data.meshes.new('head'); me.from_pydata(V,[],F); me.validate(); me.update()
ob=bpy.data.objects.new('head',me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active=ob; ob.select_set(True)
at=me.attributes.new('m','INT','FACE'); at.data.foreach_set('value',pm)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT')
cull()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.mesh.quads_convert_to_tris()
bpy.ops.uv.smart_project(angle_limit=np.radians(60),island_margin=.002,area_weight=0,correct_aspect=True,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth_by_angle(angle=np.radians(38))
for m in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
me=ob.data; me.calc_loop_triangles(); nt=len(me.loop_triangles)
g=lambda c,a,k,d=np.float32:(lambda r:(c.foreach_get(a,r),r.reshape(-1,k) if k>1 else r)[1])(np.empty(len(c)*k,d))
co=g(me.vertices,'co',3); tv=g(me.loop_triangles,'vertices',3,np.int32); tl=g(me.loop_triangles,'loops',3,np.int32); uv=g(me.uv_layers[0].data,'uv',2); cn=g(me.corner_normals,'vector',3)
fm=g(me.attributes['m'].data,'value',1,np.int32); tp=g(me.loop_triangles,'polygon_index',1,np.int32); tm=fm[tp]
print('tris',nt,'t%.0f'%(time.time()-t0))
# atlas
I,B,_=raster(uv[tl]*[1,-1]*T+[0,T],T,T); ok=I>=0; ti=I[ok]; b=B[ok][:,:,None]
pos=(co[tv[ti]]*b).sum(1); nor=(cn[tl[ti]]*b).sum(1); nor/=np.linalg.norm(nor,axis=1)[:,None]+1e-9; mat=tm[ti]; print('atlas fill %.2f'%ok.mean(),'t%.0f'%(time.time()-t0))
# views: name -> (u axis, forward dir toward object)
VW={'front':(np.array([1,0,0]),np.array([0,1,0])),'back':(np.array([-1,0,0]),np.array([0,-1,0])),'left':(np.array([0,1,0]),np.array([-1,0,0])),'right':(np.array([0,1,0]),np.array([1,0,0]))}
R=1100; tri=co[tv]
# target lit albedo per material (sRGB BGR median colour) comes from picture itself
def load(n):
    c=cv2.imread(K+n+'_color.png').astype(np.float32)/255; m=cv2.imread(K+n+'_mask.png',0)>0; l=cv2.imread(K+n+'_labels.png',0)
    lin=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); Y=lin@np.array([.0722,.7152,.2126],np.float32)
    sm=lambda x,s:cv2.GaussianBlur(x,(0,0),s)
    w=m.astype(np.float32)*(l!=6); low=sm(np.log(Y+.01)*w,45)/(sm(w,45)+1e-3)      # large scale shading
    hp=np.log(Y+.01); h=(sm(hp,1.6)-sm(hp,14))                                   # small scale relief
    ao=np.clip((sm(hp,5)-low),-1.2,0)
    return dict(lin=lin,low=low,h=h,ao=ao,m=m,c=c)
print('raster t%.0f'%(time.time()-t0))
pic={n:load(n) for n in('front','side','back')}
print('pics t%.0f'%(time.time()-t0)); nB=9; acc=np.zeros((len(pos),nB),np.float32); W=np.zeros(len(pos),np.float32); W0=np.zeros(len(pos),np.float32)
best=np.zeros(len(pos),np.float32)
for n,(U,Fw) in VW.items():
    p=pic['side' if n in('left','right') else n]
    px=np.stack([(tri@U+5.5)*R/11,(10.5-tri[...,2])*R/11],-1); _,_,Z=raster(px,R,R,tri@Fw)
    x=(pos@U+5.5)*200-.5; y=(10.5-pos[:,2])*200-.5; d=pos@Fw
    cs=np.clip(-(nor@Fw),0,1)
    def S(a):
        o=[];N=30000
        for i in range(0,len(x),N): o.append(cv2.remap(a,x[i:i+N].astype(np.float32)[None],y[i:i+N].astype(np.float32)[None],1,borderMode=cv2.BORDER_REPLICATE)[0])
        return np.concatenate(o)
    zb=[]
    Zb=ni.maximum_filter(np.where(Z>1e8,-9,Z),3).astype(np.float32)
    for i in range(0,len(x),30000): zb.append(cv2.remap(Zb,(x[i:i+30000]*R/2200).astype(np.float32)[None],(y[i:i+30000]*R/2200).astype(np.float32)[None],0)[0])
    vis=d<np.concatenate(zb)+.05
    lin=S(p['lin']); c=S(p['c']); inm=S(p['m'].astype(np.float32))>.5
    warm=(c[:,2]-c[:,0])*255; lum=c.mean(1)*255
    cl=np.ones(len(x),bool)
    cl&=np.where(mat==0,(warm<16)&(lum<225),True); cl&=np.where(mat==1,(warm>4)&(lum>60),True); cl&=np.where(mat==2,(warm>20)&((c[:,2]-c[:,1])*255<48),True)
    cl&=np.where(mat==3,(warm>70)&(lum>95),True); cl&=np.where(mat==4,warm>8,True)
    wt=(cs**7+1e-5*(cs>.12))*vis*cl*inm
    if n=='back': wt*=np.where((mat==2)&(pos[:,2]<3.0),1,1)
    q=np.c_[lin,S(p['low']),S(p['h']),S(p['ao']),c]
    acc+=q*wt[:,None]; W+=wt
good=W>1e-9; acc[good]/=W[good][:,None]; print('covered %.2f'%good.mean(),'t%.0f'%(time.time()-t0))
# fill uncovered texels from the nearest covered one of same material (mirror aware)
rng=np.random.default_rng(1)
for m in range(6):
    a=np.where(good&(mat==m))[0]; q=np.where(~good&(mat==m))[0]
    if len(q)==0: continue
    if len(a)==0: continue
    a=rng.permutation(a)[:40000]; P1=np.vstack([pos[a],pos[a]*[-1,1,1]]); kt=cKDTree(P1); _,j=kt.query(pos[q],k=8,workers=2); acc[q]=acc[a[j%len(a)]].mean(1)
lin,low,h,ao=acc[:,:3],acc[:,3],acc[:,4],acc[:,5]
Y=lin@np.array([.0722,.7152,.2126]); 
print('filled t%.0f'%(time.time()-t0))
# albedo: flatten large-scale shading, keep block-level colour change
DS=float(os.environ.get('DS',.75)); alb=np.empty_like(lin)
GAIN={0:1.0,1:.92,2:1.05,3:1.0,4:1.0,5:1.}
for m in range(6):
    s=mat==m
    if not s.any(): continue
    med=np.median(low[s]); alb[s]=lin[s]*np.exp(DS*np.clip(med-low[s],-1.2,1.2))[:,None]*np.array(G.get(MATS[m],[1,1,1]))
eyez=np.exp(-((abs(pos[:,0])-.75)/.42)**4-((pos[:,2]-5.74)/.3)**4)*(pos[:,1]<-1.2)
em=np.zeros_like(lin); sk=(mat==4); em[sk]=lin[sk]*np.clip(eyez[sk],0,1)[:,None]*.9
gl=mat==5; em[gl]=np.array([.42,.80,1.0]); alb[gl]=.05
IDX=ni.distance_transform_edt(~ok,return_distances=False,return_indices=True)
def img(a,fill=0.):
    o=np.full((T,T)+a.shape[1:],fill,np.float32); o[ok]=a; return o[IDX[0],IDX[1]]
srgb=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-6,1)**(1/2.4)-.055)
A=img(np.clip(alb,0,1)); cv2.imwrite(D+'base.png',(srgb(A)*255).clip(0,255).astype(np.uint8))
E_=img(em); cv2.imwrite(D+'emit.png',cv2.resize((srgb(np.clip(E_,0,1))*255).astype(np.uint8),(T//2,T//2),interpolation=cv2.INTER_AREA))
# normal map from picture height field in atlas space
amp=np.select([mat==0,mat==1,mat==2,mat==4],[.055,.05,.06,.03],.03)*float(os.environ.get('AMP',1))
h=np.sign(h)*np.maximum(abs(h)-np.where(mat==0,.07,.05),0); Hm=img((np.clip(h,-1.,.6)*amp)); tpu=np.sqrt(np.median((lambda e:abs(np.linalg.det(np.stack([e[:,1]-e[:,0],e[:,2]-e[:,0]],1))))(uv[tl]))/np.median(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)))*T; print('texels/unit %.0f'%tpu)
Hm=cv2.GaussianBlur(Hm,(0,0),.8); gx=cv2.Sobel(Hm,5,1,0,scale=1/8)*tpu; gy=cv2.Sobel(Hm,5,0,1,scale=1/8)*tpu
Nn=np.dstack([-gx,gy,np.ones_like(gx)]); Nn/=np.linalg.norm(Nn,axis=2)[...,None]; flat=~ni.binary_erosion(ok,iterations=2); Nn[flat]=(0,0,1)
cv2.imwrite(D+'normal.png',((Nn[...,::-1]*.5+.5)*255).round().astype(np.uint8))
aoI=img(np.exp(.35*ao)); rough=img(np.select([mat==0,mat==1,mat==2,mat==3,mat==4],[.62,.75,.9,.4,.75],.6)-.12*np.clip(h,0,.5)); met=img(np.select([mat==0,mat==3],[.18,.3],0.))
cv2.imwrite(D+'orm.png',cv2.resize((np.dstack([met,rough,aoI]).clip(0,1)*255).astype(np.uint8),(T//2,T//2),interpolation=cv2.INTER_AREA))
# material
mt=bpy.data.materials.new('head'); mt.use_nodes=True; N=mt.node_tree; bs=next(n for n in N.nodes if n.type=='BSDF_PRINCIPLED')
def tex(f,cs):
    i=bpy.data.images.load(D+f); i.colorspace_settings.name=cs; n=N.nodes.new('ShaderNodeTexImage'); n.image=i; return n.outputs[0]
N.links.new(tex('base.png','sRGB'),bs.inputs['Base Color']); N.links.new(tex('emit.png','sRGB'),bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value=1.
sp=N.nodes.new('ShaderNodeSeparateColor'); N.links.new(tex('orm.png','Non-Color'),sp.inputs[0]); N.links.new(sp.outputs[1],bs.inputs['Roughness']); N.links.new(sp.outputs[2],bs.inputs['Metallic'])
nm=N.nodes.new('ShaderNodeNormalMap'); N.links.new(tex('normal.png','Non-Color'),nm.inputs['Color']); N.links.new(nm.outputs[0],bs.inputs['Normal'])
grp=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree'); grp.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat'); gn=N.nodes.new('ShaderNodeGroup'); gn.node_tree=grp; N.links.new(sp.outputs[0],gn.inputs[0])
me.materials.clear(); me.materials.append(mt); me.polygons.foreach_set('material_index',np.zeros(len(me.polygons),np.int32))
bpy.ops.export_scene.gltf(filepath=D+'model.glb',export_image_format='JPEG',export_image_quality=90,export_attributes=False,export_yup=True)
print('done t%.0f'%(time.time()-t0),os.path.getsize(D+'model.glb'))
