"""python build.py A|B|C  -> out/<m>.npz (geometry + UV per part) + out/<m>_{color,glow,normal}.jpg|png
A = version 1's method (sculpt + picture paint)  B = version 4's (picture raises its own relief)  C = version 2's (sculpt + fresh paint, bevel normals)"""
import sys,cv2,numpy as np,time
from scipy import ndimage as ni
from sculpt import grids,J,C,MATS,M,HEAD,RUNE
from quick import PAL
import mesh; from mesh import OTH
cv2.setNumThreads(2); t0=time.time(); MODE=sys.argv[1]; S=32; PP=6; PAD=1; W=2048
P=np.array([PAL.get(m,(120,120,120)) for m in MATS],np.float32)
sheet=cv2.imread('ref/sheet.jpg')[...,::-1].astype(np.float32); soft=cv2.GaussianBlur(sheet,(0,0),1.6); sharp=np.clip(sheet+.7*(sheet-soft),0,255)
PROJ={'front':lambda p:(332+S*p[...,0],1247-S*p[...,2]),'side':lambda p:(1400+S*p[...,1],1252-S*p[...,2]),'back':lambda p:(1861-S*p[...,0],1243-S*p[...,2])}
DEP={'front':lambda p:p[...,1],'side':lambda p:p[...,0],'back':lambda p:-p[...,1]}; DIR={'front':np.array([0,-1,0]),'side':np.array([-1,0,0]),'back':np.array([0,1,0])}
# things on the sheet that cover him up
block=np.zeros(sheet.shape[:2],np.uint8)
for poly in ([(150,770),(205,745),(290,850),(470,1050),(440,1075),(330,985),(215,900),(165,890)],[(60,735),(110,735),(125,790),(60,775)],[(1980,770),(2010,765),(2060,880),(2010,890),(1980,850)],[(1815,945),(1935,945),(1850,1010),(1800,1010)],[(2030,740),(2110,730),(2110,790),(2050,800)]): cv2.fillPoly(block,[np.array(poly)],255)
cv2.ellipse(block,(515,745),(125,195),0,0,360,255,-1); cv2.ellipse(block,(1650,740),(105,180),0,0,360,255,-1); block=cv2.dilate(block,np.ones((7,7)))>0
bg=(np.abs(sheet-np.array([222,228,232])).max(-1)<26); bg=ni.binary_dilation(ni.binary_opening(bg,iterations=2),iterations=3); FIT={}
# ---------------------------------------------------------------- depth of the whole figure in the sheet pose, per view
def cloud(cape=True):
    pts=[]
    for n,g in grids.items():
        if n in('shield','sword') or (not cape and n.startswith('cape')): continue
        m=g.m>0; k=m&~ni.binary_erosion(m); i=np.argwhere(k); R,t=J[g.bone][2],J[g.bone][1]; pts.append(t+(g.lo+(i+.5)*C)@R.T)
    import trimesh; s=trimesh.load('../work/b1_beard/model.glb',force='scene'); v=trimesh.sample.sample_surface(trimesh.util.concatenate(s.dump()),40000,seed=1)[0]; pts.append(np.c_[v[:,0],-v[:,2],v[:,1]]+HEAD); return np.concatenate(pts)
ZB={}
for v in PROJ:
    cl=cloud(v!='back')
    u,w=PROJ[v](cl); d=DEP[v](cl); z=np.full(sheet.shape[:2],99.,np.float32); np.minimum.at(z,(np.clip(w,0,1448).astype(int),np.clip(u,0,2575).astype(int)),d); ZB[v]=ni.minimum_filter(z,9)
# ---------------------------------------------------------------- picture lookups
def look(img,u,w):
    sh=u.shape; n=u.size; W2=1024; pad=(-n)%W2; f=lambda a:np.pad((a-.5).astype(np.float32).ravel(),(0,pad)).reshape(-1,W2); c=[cv2.remap(img,f(u)[i:i+8000],f(w)[i:i+8000],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for i in range(0,(n+pad)//W2,8000)]
    c=np.concatenate(c); return c.reshape(-1,*img.shape[2:])[:n].reshape(sh+img.shape[2:])
def big(f,*a,step=30000): return np.concatenate([f(*[x[i:i+step] for x in a]) for i in range(0,len(a[0]),step)])
FAM={'steel':'s','trim':'s','steel_d':'s','mail':'s','iron':'s','fur':'f','fur_l':'f','leather':'l','belt':'l','tunic':'l','tan':'l','glove':'l','boot':'l','cloth':'c','bone':'b','gold':'g','wood':'l'}
def plausible(c,m):
    """does this block's picture colour fit the material the sculpt says it is?"""
    r,g,b=c[...,0],c[...,1],c[...,2]; warm=r-b; L=c.mean(-1); base=P[m].mean(-1); f=np.array([FAM.get(x,'?') for x in MATS])[m]
    tr=np.isin(np.array(MATS)[m],('trim','gold','tan','bone')); ok=(L>base*np.where(tr,.62,.30))&(L<np.minimum(base*1.8,198)); ok&=np.where(f=='s',(warm<16)&(warm>-45),np.where(f=='f',(warm>3)&(warm<60),np.where(f=='l',warm>9,np.where(f=='c',(warm>-6)&(L<95),np.where(f=='b',(warm>8),np.where(f=='g',warm>45,False)))))); return ok
# isolated shield / sword pictures: local coords -> pixel
def shield_px(p): return 2326+p[...,0]*(160/5.6),1023.5-p[...,2]*(166/5.6)
_a,_b=np.array([2240.,628]),np.array([2481.,214]); _d=(_b-_a)/np.linalg.norm(_b-_a); _k=np.linalg.norm(_b-_a)/15.35
def sword_px(p): q=_a+(p[...,2:3]+2.05)*_k*_d+p[...,0:1]*_k*np.array([-_d[1],_d[0]]); return q[...,0],q[...,1]
def emblem(p,q=.1):
    """shield painting traced to blocks: 0 wood 1 blue 2 white 3 gold"""
    pc=p.copy(); pc[...,0]=(np.floor(p[...,0]/q)+.5)*q; pc[...,2]=(np.floor(p[...,2]/q)+.5)*q; u,w=shield_px(pc); c=look(soft,u,w); r,g,b=c[...,0],c[...,1],c[...,2]; L=c.mean(-1)
    e=np.zeros(L.shape,int); e[(b-r>4)&(L>95)]=1; e[(L>172)&(np.abs(r-b)<42)]=2; e[(r-b>62)&(r>172)]=3; return e
def runes(p):
    q=.1; y=(np.floor(p[...,1]/q)+.5)*q; z=(np.floor(p[...,2]/q)+.5)*q; d=np.full(y.shape,9.)
    for a,b in RUNE:
        a,b=np.array(a),np.array(b); e=b-a; t=np.clip(((y-a[0])*e[0]+(z-a[1])*e[1])/(e@e),0,1); d=np.minimum(d,np.hypot(y-a[0]-t*e[0],z-a[1]-t*e[1]))
    return d
# ---------------------------------------------------------------- noise and fresh paint
R1=np.random.RandomState(1).randn(64,64,64).astype(np.float32); R2=ni.gaussian_filter(np.random.RandomState(2).randn(64,64,64),1,mode='wrap').astype(np.float32); R2/=R2.std()
def cellrand(p,s,o=0): i=np.floor(p/s+.013+o).astype(int)%64; return R1[i[...,0],i[...,1],i[...,2]]
def smooth(p,s): return ni.map_coordinates(R2,((p/s)%63).reshape(-1,3).T,order=1).reshape(p.shape[:-1])
def fresh(p,mat,tint,ax,sg,cell):
    """hand-mixed paint, no picture used. p local position per texel."""
    f=np.array(MATS)[mat]; h=(p[...,1] if ax==0 else p[...,0]); v=p[...,2] if ax!=2 else p[...,1]; col=np.broadcast_to((P[mat]*tint[:,None])[:,None,None,:],p.shape).copy(); m=np.ones(p.shape[:-1],np.float32)
    F=lambda *n:np.isin(f,n)
    k=F('steel','steel_d','trim','iron','bone','gold')
    if k.any(): q=p[k]; a=smooth(q,.9); b=smooth(q+9,.35); m[k]=1+.085*a+.05*b+.035*cellrand(q,.2)+.03*cellrand(q,.034)-.16*np.clip(b-1.45,0,1)+.10*np.clip(a*b-1.2,0,1)
    k=F('mail')
    if k.any():
        a=h[k]/.4; b=v[k]/.36; row=np.floor(b); a=a+.5*(row%2); r=np.hypot(a-np.floor(a)-.5,(b-row-.5)*.9); r2=np.hypot(a+.5-np.floor(a+.5)-.5,(b+.5-np.floor(b+.5)-.5)*.9)
        ring=np.clip(1-np.abs(r-.36)/.12,0,1); ring2=np.clip(1-np.abs(r2-.36)/.12,0,1); m[k]=.34+1.15*np.maximum(ring,.62*ring2)*(1+.25*(b-row-.5))+.05*cellrand(p[k],.034)
    k=F('fur','fur_l')
    if k.any(): q=p[k]; m[k]=1+.10*cellrand(q*np.array([1,1,.25]),.034)+.06*smooth(q,.5)+(.10*((q[...,2]/C)%1-.5) if ax!=2 else 0)
    k=F('leather','belt','tunic','glove','boot','tan')
    if k.any(): q=p[k]; m[k]=1+.10*smooth(q,.6)+.06*smooth(q+5,.2)+.05*cellrand(q,.034)+.03*cellrand(q,.2)
    k=F('cloth')
    if k.any(): q=p[k]; m[k]=1+.12*smooth(q,.8)+.06*cellrand(q,.034)
    k=F('wood')
    if k.any():
        q=p[k]; pl=np.floor((q[...,0]+5.8)/1.4); s=q*np.array([1,1,.12]); m[k]=1+.13*np.sin(pl*37.7)+.10*cellrand(s,.05)+.06*smooth(s,.3)
        if ax==1 and sg<0:
            e=emblem(p[k]); cc=col[k]; base=np.array([P[M['wood']],P[M['blue']],P[M['white']],P[M['gold']]])[e]; cc=np.where((e>0)[...,None],base,cc); col[k]=cc; mk=m[k]; mk[e>0]=1+.35*(mk[e>0]-1); m[k]=mk
    k=F('blade')
    if k.any(): q=p[k]; m[k]=1+.07*smooth(q,.8)+.05*cellrand(q,.2); cc=col[k]; w=np.clip(.35+.25*smooth(q+3,1.1)+.5*(np.abs(q[...,0])<.2),0,1)[...,None]; col[k]=cc*(1-w)+np.array([225,250,255])*w
    return col*m[...,None]
# ---------------------------------------------------------------- method B: let the picture push its own relief
def best_view(nw):
    c={v:nw@DIR[v] for v in DIR}; c['side']=abs(nw[0]) ; v=max(c,key=c.get); return (v,c[v])
def lum_hp():
    L=soft.mean(-1); return L-cv2.GaussianBlur(L,(0,0),7)
HP=lum_hp()
def pic_px(g,p,nw,v,flip):
    q=J[g.bone][1]+p@J[g.bone][2].T
    if g.name=='shield': return shield_px(p)
    if g.name=='sword': return sword_px(p)
    if v=='side': q=q*np.array([-1 if q[...,0].mean()>0 else 1,1,1]); u,w=PROJ['side'](q); d=FIT.get((g.name,'side'),(0,0)); return u+d[0],w+d[1]
    u,w=PROJ[v](q*np.array([-1,1,1]) if flip else q); d=FIT.get((g.name,v),(0,0)); return u+d[0],w+d[1]
def relief(g):
    m=g.m>0; f=ni.gaussian_filter(np.pad(m,3).astype(np.float32),1.35)[3:-3,3:-3,3:-3]; thin=g.name.startswith(('skirt','cape','pad','shield','sword','scab')); occ=(f>.5) if not thin else ni.binary_closing(np.pad(m,3))[3:-3,3:-3,3:-3]
    lab=ni.distance_transform_edt(~m,return_distances=False,return_indices=True); mat=g.m[tuple(lab)]; tint=np.ones_like(g.t); out=occ.copy(); pad=np.pad(occ,1); R=J[g.bone][2]
    for ax in(0,1):
        for sg in(1,-1):
            nw=R[:,ax]*sg; v,c=best_view(nw); 
            if c<.6 or (g.name in('shield','sword') and (ax,sg)!=(1,-1)): continue
            k=occ&~np.roll(pad,-sg,ax)[1:-1,1:-1,1:-1]; i=np.argwhere(k); p=g.lo+(i+.5)*C; u,w=pic_px(g,p,nw,v,g.bone.endswith('L') and v=='front'); h=cv2.remap(HP.astype(np.float32),u.astype(np.float32),w.astype(np.float32),cv2.INTER_LINEAR).ravel()
            h=ni.median_filter(h,1); up=i[h>14]; up=up.copy(); up[:,ax]+=sg; ok=(up[:,ax]>=0)&(up[:,ax]<occ.shape[ax]); out[tuple(up[ok].T)]=True; mat[tuple(up[ok].T)]=mat[tuple(i[h>14][ok].T)]
            dn=i[h<-26]; 
            if not thin: out[tuple(dn.T)]=False
    g.m=np.where(out,mat,0).astype(np.uint8); g.t=tint
# ---------------------------------------------------------------- build
names=[n for n in grids]
def register(n):
    """slide the picture a few pixels so its colours land on the matching materials of this piece"""
    g=grids[n]; m=g.m>0; pad=np.pad(m,1); R,t=J[g.bone][2],J[g.bone][1]; best={}
    for ax in(0,1):
        for sg in(1,-1):
            nw=R[:,ax]*sg; v,c=best_view(nw)
            if c<.8 or (v=='side' and n in('torso','hips')) or (v=='back' and n.startswith('cape')): continue
            i=np.argwhere(m&~np.roll(pad,-sg,ax)[1:-1,1:-1,1:-1]); p=g.lo+(i+.5)*C; q=t+p@R.T; flip=n.endswith('L') and v=='front'
            if v=='back' and n.endswith('L'): continue
            u,w=pic_px(g,p,nw,v,flip); qf=q*np.array([-1 if flip else 1,1,1]); d=-np.abs(q[:,0]) if v=='side' else DEP[v](qf); iu,iw=np.clip(u,0,2575).astype(int),np.clip(w,0,1448).astype(int); ok=(d<ZB[v][iw,iu]+.55)&~block[iw,iu]
            if ok.sum()<40: continue
            u,w=u[ok],w[ok]; mat=g.m[tuple(i[ok].T)]; x=P[mat]*g.t[tuple(i[ok].T)][:,None]; x=x/x.mean(); F2=lambda c:np.c_[c.mean(-1)*1.2,(c[:,0]-c[:,2])*2]; X=F2(x); cost={}
            for dx in range(-12,13,2):
                for dy in range(-12,13,2):
                    c=look(soft,u+dx,w+dy); c=np.where(bg[np.clip(w+dy,0,1448).astype(int),np.clip(u+dx,0,2575).astype(int)][:,None],np.array([255,0,255.]),c); c=c/110; cost[dx,dy]=np.minimum(np.abs(F2(c)-X).sum(-1),1.6).mean()*(1+.0012*(dx*dx+dy*dy))
            k=min(cost,key=cost.get); prev=best.get(v)
            if prev is None or ok.sum()>prev[1]: best[v]=(k,ok.sum(),cost[0,0],cost[k])
    for v,b in best.items(): FIT[n,v]=b[0]
    return {v:(b[0],round(b[2],2),round(b[3],2)) for v,b in best.items()}
if MODE!='C':
    for n in names:
        if n in('shield','sword','scabbard') or n.startswith('skirtL'): continue
        if hasattr(grids[n],'mirror'):
            for v in('front','side','back'):
                if (n[:-1]+'R',v) in FIT: a=FIT[n[:-1]+'R',v]; FIT[n,v]=a
            continue
        print(n,register(n))
if MODE=='B':
    for n in names:
        if not hasattr(grids[n],'mirror'): relief(grids[n])
    for n in names:
        g=grids[n]
        if hasattr(g,'mirror'): g.m=grids[g.mirror].m[::-1]; g.t=grids[g.mirror].t[::-1]
QS=[];tiles=[]
stat={}
for n in names:
    g=grids[n]; occ=g.m>0; R,t=J[g.bone][2],J[g.bone][1]
    solid=ni.binary_fill_holes(np.pad(occ,2)); cl3=ni.binary_closing(solid,iterations=1)
    o=np.pad(g.m,2); mm=o.copy(); occ=solid
    if MODE!='B' : occ=solid
    near=ni.distance_transform_edt(o==0,return_distances=False,return_indices=True); mm=o[tuple(near)]; tt=np.pad(g.t,2,mode='edge')[tuple(near)]; lo=g.lo-2*C
    F=mesh.faces(occ); blur=ni.gaussian_filter(occ.astype(np.float32),2.2)*.55+ni.gaussian_filter(occ.astype(np.float32),5)*.45
    acc={}  # method A gain: picture mean vs fresh mean per material
    res=[]
    for ax,sg,cells,qi,Q in F:
        o1,o2=OTH[ax]; s=(np.arange(PP)+.5)/PP; N=len(cells); p=np.broadcast_to((lo+cells*C)[:,None,None,:],(N,PP,PP,3)).copy(); p[...,ax]+=C*(sg>0); p[...,o1]+=C*s[None,:,None]; p[...,o2]+=C*s[None,None,:]
        mat=mm[tuple(cells.T)]; tint=tt[tuple(cells.T)]; col=big(lambda a,b,c: fresh(a,b,c,ax,sg,None),p,mat,tint).astype(np.float32); glow=np.zeros(col.shape[:3],np.float32); nw=R[:,ax]*sg
        # edges: raised rims catch light, inner corners go dark
        E=np.zeros((N,PP,PP),np.float32); nx=np.zeros((N,PP,PP,2),np.float32); up=np.zeros(3,int); up[ax]=sg; oo=np.pad(occ,1); c1=cells+1
        for k,oax in enumerate((o1,o2)):
            for sd in(1,-1):
                d=np.zeros(3,int); d[oax]=sd; conc=oo[tuple((c1+d+up).T)]; conv=~oo[tuple((c1+d).T)]&~conc; dist=(1-s if sd>0 else s)*C; sh=[1,1,1]; sh[k+1]=PP
                w1=np.clip(1-dist/.034,0,1).reshape(sh); w2=np.clip(1-dist/.11,0,1).reshape(sh); E+=conv[:,None,None]*(w1>.0)*.13-conc[:,None,None]*w2*.30; nx[...,k]+=sd*conv[:,None,None]*(w1>0)*.55
        ao=np.clip(1.12-(ni.map_coordinates(blur,((p+0-lo)/C-.5+np.array([sg*.9 if a==ax else 0 for a in range(3)])).reshape(-1,3).T,order=1).reshape(N,PP,PP)-.26)*1.5,.42,1.12)
        # light baked softly from above, stronger for the picture methods since the picture has it too
        facing=1+(.10*sg if ax==2 and sg>0 else -.34 if ax==2 else 0)
        v,c=best_view(nw); al=np.zeros(N,np.float32); pic=None; special=n in('shield','sword')
        if MODE!='C' and (c>.55 if not special else (ax==1 and (sg<0 or n=='sword'))):
            left=n.endswith('L') and n not in('skirtL',); pc=p.mean((1,2)); qw=t+pc@R.T
            for flip in ([False,True] if v!='side' else [False]):
                if special and flip: break
                if left and v=='back' and flip is False: continue
                u,w=pic_px(g,p,nw,v,flip); uu,ww=u.mean((1,2)),w.mean((1,2)); iu,iw=np.clip(uu,0,2575).astype(int),np.clip(ww,0,1448).astype(int)
                cc=look(soft,uu,ww)
                if special: ok=np.ones(N,bool) if n=='sword' else np.hypot(pc[:,0],pc[:,2])<5.62
                else:
                    qf=qw*np.array([-1 if flip else 1,1,1]); d=-np.abs(qf[...,0]) if v=='side' else DEP[v](qf); ok=(d<ZB[v][iw,iu]+.55)&~block[iw,iu]&~bg[iw,iu]
                    if v=='side' and n in('torso','hips') : ok&=(qw[:,1]<-2.0)|(qw[:,2]>24.5)
                    if v=='side' and n.startswith('skirt'): ok&=qw[:,2]<13.8
                    if v=='back' and n.startswith('cape'): ok&=False
                    if v=='back' and n.startswith('skirt') : ok&=(np.abs(qw[:,0])<4.6)
                    ok&=plausible(cc,mat)
                ok&=al==0
                if not ok.any(): continue
                px=look(sharp,u[ok],w[ok])
                fam=np.array([FAM.get(q,'?') for q in MATS])[mat[ok]]
                st=(fam=='s'); LL=px.mean(-1,keepdims=True); neu=LL*(P[mat[ok]]/P[mat[ok]].mean(-1,keepdims=True))[:,None,None,:]; px=np.where(st[:,None,None,None],px*.3+neu*.7,px)   # drop the sword's blue spill
                if MODE=='A' and not special:
                    me=px.mean((1,2),keepdims=True); px=me+(px-me)*.75   # one block, one main colour
                    pl=np.isin(mat[ok],[M['steel'],M['trim'],M['steel_d']]); fr_=col[ok]*(ao[ok]*facing)[...,None]; gg=np.stack([np.clip(px[pl&(mat[ok]==k)].mean()/max(fr_[pl&(mat[ok]==k)].mean(),1),.7,1.4) if (pl&(mat[ok]==k)).any() else 1. for k in range(len(MATS))])[mat[ok]]
                    px=np.where(pl[:,None,None,None],px*.55+fr_*gg[:,None,None,None]*.45,px)
                if pic is None: pic=np.zeros_like(col)
                pic[ok]=px; al[ok]=1
        res.append([ax,sg,cells,qi,Q,p,mat,tint,col,glow,E,nx,ao,facing,al,pic,nw])
        for k in np.unique(mat):
            if pic is not None and ((mat==k)&(al>0)).sum()>12:
                q=(mat==k)&(al>0); a=acc.setdefault(int(k),[np.zeros(3),np.zeros(3),0]); a[0]+=pic[q].mean((1,2)).sum(0); a[1]+=(col[q]*(ao[q]*facing)[...,None]).mean((1,2)).sum(0); a[2]+=q.sum()
    gain={k:np.clip(a[0]/np.maximum(a[1],1),.55,1.6) for k,a in acc.items() if a[2]>30}
    for ax,sg,cells,qi,Q,p,mat,tint,col,glow,E,nx,ao,facing,al,pic,nw in res:
        q=col*(ao*facing)[...,None]*(1+E)[...,None]
        if MODE!='C':
            G=np.ones((len(MATS),3),np.float32)
            for k,a in gain.items(): G[k]=a
            q=q*G[mat][:,None,None,:]; dirl=1+.10*nw[2]-.05*nw[0]-.04*nw[1]; q=q*dirl
            if pic is not None: q=np.where((al>0)[:,None,None,None],pic*(1+E*(.8 if MODE=='A' else .25))[...,None]*(.55+.45*np.clip(ao,0,1))[...,None]**.5,q)
        if n.startswith('fore') and ax==0 and MODE is not None:
            k=np.isin(mat,(M['steel'],))&(np.abs(cells[:,0]*0+p[:,0,0,0])>.9)
            if k.any():
                d=runes(p[k]); on=np.clip((.085-d)/.04,0,1); hal=np.exp(-(d/.2)**2)*.35; q[k]=q[k]*(1-on[...,None])+np.array([255,226,150])*on[...,None]; gl=glow[k]; gl[:]=np.maximum(on,hal*.6); glow[k]=gl
        if n=='sword': k=mat==M['blade']; glow[k]=1; q[k]=np.clip(q[k]*np.array([.62,.90,1.0]),0,245)
        if n=='shield' and MODE=='A' and ax==1 and sg<0: pass
        base=len(QS); QS+= [(n,ax,sg)+tuple(x) for x in Q]; tiles.append((base,cells,qi,Q,ax,np.clip(q,0,255).astype(np.uint8),(glow*255).astype(np.uint8),nx if MODE=='C' else None,lo)); stat.setdefault(n,[0,0]); stat[n][0]+=al.sum(); stat[n][1]+=len(al)
print(MODE,'quads',len(QS),'sec',round(time.time()-t0,1)); print({k:round(float(a/b),2) for k,(a,b) in stat.items()})
# ---------------------------------------------------------------- pack
wh=np.array([((q[5]-q[4])*PP+2*PAD,(q[7]-q[6])*PP+2*PAD) for q in QS]); PARTS=dict(chest=['torso'],waist=['hips','skirtF','skirtB','skirtR','skirtL','scabbard'],shoulders=['armR','padR','armL','padL'],hands=['foreR','foreL'],legs=['thighR','thighL'],boots=['shinR','footR','shinL','footL'],cape=['cape','cape1','cape2','cape3','cape4'],shield=['shield'],sword=['sword'])
PN=list(PARTS); gof={p:i for i,(k,v) in enumerate(PARTS.items()) for p in v}; gi=np.array([gof[q[0]] for q in QS]); od=np.lexsort((-wh[:,0],-wh[:,1],gi)); pos=np.zeros((len(QS),2),int); x=y=rh=0; last=-1; rows={}
for i in od:
    w,h=wh[i]
    if gi[i]!=last:   # every part gets its own band of rows, so a mix can carry just the bands it uses
        y=(y+rh+15)//16*16; x=rh=0
        if last>=0: rows[PN[last]]=(rows[PN[last]],y)
        last=gi[i]; rows[PN[last]]=y
    if x+w>W: x=0;y+=rh;rh=0
    pos[i]=(x,y); x+=w; rh=max(rh,h)
H=int(np.ceil((y+rh)/256)*256); rows[PN[last]]=(rows[PN[last]],(y+rh+15)//16*16); import json; json.dump(dict(rows={k:[int(a),int(b)] for k,(a,b) in rows.items()},parts=PARTS,H=H),open(f'out/{MODE}_rows.json','w')); A=np.zeros((H,W,3),np.uint8); GL=np.zeros((H,W),np.uint8); NM=np.zeros((H,W,2),np.float32); print('atlas',W,H)
for base,cells,qi,Q,ax,q,gl,nx,lo in tiles:
    o1,o2=OTH[ax]; X=pos[base+qi,0]+PAD+(cells[:,o1]-Q[qi,1])*PP; Y=pos[base+qi,1]+PAD+(cells[:,o2]-Q[qi,3])*PP; r=np.arange(PP); xx=(X[:,None,None]+r[None,:,None]).repeat(PP,2); yy=(Y[:,None,None]+r[None,None,:]).repeat(PP,1); A[yy,xx]=q; GL[yy,xx]=gl
    if nx is not None: NM[yy,xx]=nx
for i in range(len(QS)):   # copy the border outward so neighbours never bleed
    x,y=pos[i]; w,h=wh[i]
    for T in(A,GL,NM): T[y,x:x+w]=T[y+1,x:x+w]; T[y+h-1,x:x+w]=T[y+h-2,x:x+w]; T[y:y+h,x]=T[y:y+h,x+1]; T[y:y+h,x+w-1]=T[y:y+h,x+w-2]
cv2.imwrite(f'out/{MODE}_color.png',A[...,::-1]); cv2.imwrite(f'out/{MODE}_glow.png',GL)
if MODE=='C': z=np.sqrt(np.clip(1-(NM**2).sum(-1),.1,1)); cv2.imwrite('out/C_normal.png',np.clip(np.dstack([z,NM[...,1],NM[...,0]])*127.5+127.5,0,255).astype(np.uint8))
# ---------------------------------------------------------------- vertices (three.js axes: x, z, -y), in sheet units, local to the bone
D={}
for n in names:
    ids=[i for i,q in enumerate(QS) if q[0]==n]; V=[];U=[];Nn=[]
    lo=grids[n].lo-2*C
    for i in ids:
        _,ax,sg,pl,a0,a1,b0,b1=QS[i]; o1,o2=OTH[ax]; px,py=pos[i]; v=np.zeros((4,3)); v[:,ax]=lo[ax]+pl*C; aa=np.array([a0,a1,a1,a0]); bb=np.array([b0,b0,b1,b1]); v[:,o1]=lo[o1]+aa*C; v[:,o2]=lo[o2]+bb*C; uv=np.c_[(px+PAD+(aa-a0)*PP)/W,(py+PAD+(bb-b0)*PP)/H]
        if (ax==0 and sg<0) or (ax==1 and sg>0) or (ax==2 and sg<0): v=v[::-1]; uv=uv[::-1]
        nn=np.zeros(3); nn[ax]=sg; V.append(v); U.append(uv); Nn.append(np.tile(nn,(4,1)))
    V,U,Nn=map(np.concatenate,(V,U,Nn)); sw=lambda a:np.c_[a[:,0],a[:,2],-a[:,1]]; D[n+'_v']=sw(V).astype(np.float32); D[n+'_u']=U.astype(np.float32); D[n+'_n']=sw(Nn).astype(np.int8)
np.savez_compressed(f'out/{MODE}.npz',**D); print('done',round(time.time()-t0,1))
