import numpy as np, cv2
K='/tmp/claude-0/s/076148211845/scratchpad/kit/'
parts={}   # name -> dict(cls, boxes=[(x0,x1,y0,y1,z0,z1,op)], warp)
def P(n,cls,**k): parts.setdefault(n,dict(cls=cls,boxes=[],**k)); return n
def B(n,x0,x1,y0,y1,z0,z1,op=1):
    if x1>x0 and y1>y0 and z1>z0: parts[n]['boxes'].append((x0,x1,y0,y1,z0,z1,op))
def M(n,x0,x1,y0,y1,z0,z1,op=1):
    B(n,x0,x1,y0,y1,z0,z1,op); B(n,-x1,-x0,y0,y1,z0,z1,op)
def LR(n,cls,**k): P(n+'_L',cls,**k); P(n+'_R',cls,**k)
def S(n,x0,x1,y0,y1,z0,z1,op=1):
    B(n+'_L',x0,x1,y0,y1,z0,z1,op); B(n+'_R',-x1,-x0,y0,y1,z0,z1,op)
def inside(x,y,a,bf,bb,p): b=bf if y<0 else bb; return (abs(x)/a)**p+(abs(y)/b)**p<1
def raster(n,xe,ye,z0,z1,a,bf,bb,p=2.3,hole=None,cond=None):
    for i in range(len(xe)-1):
        xm=xe[i]*.5+xe[i+1]*.5
        run=None
        for j in range(len(ye)-1):
            ym=(ye[j]+ye[j+1])/2
            ok=inside(xm,ym,a,bf,bb,p) and not(hole and inside(xm,ym,*hole,p)) and (cond is None or cond(xm,ym))
            if ok and run is None: run=ye[j]
            if (not ok) and run is not None: M(n,xe[i],xe[i+1],run,ye[j],z0,z1); run=None
        if run is not None: M(n,xe[i],xe[i+1],run,ye[-1],z0,z1)
XE=[0,.3,.64,1.0,1.18,1.35,1.52,1.67,1.8,1.92,2.02]
YE=[-2.42,-2.16,-2.0,-1.86,-1.72,-1.55,-1.37,-1.2,-1.0,-.8,-.62,-.45,-.27,-.09,.12,.3,.5,.7,.9,1.08,1.25,1.42,1.6,1.77,1.9,2.02,2.14,2.3,2.42,2.52,2.62]
# ---- dome
P('dome','steel')
for z0,z1,a,bf,bb in [(6.5,7.16,1.76,2.02,2.18),(7.16,7.33,1.62,2.0,2.1),(7.33,7.5,1.6,1.98,2.06),(7.5,7.68,1.56,1.84,1.92),(7.68,7.86,1.44,1.66,1.72),(7.86,8.03,1.26,1.46,1.52),(8.03,8.2,1.04,1.16,1.3),(8.2,8.37,.72,.8,.95)]:
    raster('dome',XE,YE,z0,z1,a,bf,bb,2.35)
# ---- ridge + nose guard (sheared forward toward the tip)
def slant(v):
    v=v.copy(); v[:,1]=np.where((v[:,2]<7.07)&(v[:,1]<-2.1),v[:,1]-(7.07-v[:,2])*.123,v[:,1]); return v
P('ridge_noseguard','steel',warp=slant,knots={2:[7.07]})
R='ridge_noseguard'
for z0,z1,yf,yb in [(8.36,8.57,-.77,.85),(8.19,8.36,-1.17,1.38),(8.01,8.19,-1.5,1.56),(7.84,8.01,-1.75,1.77),(7.5,7.84,-1.96,1.97),(7.07,7.5,-2.15,2.16),(6.0,7.07,-2.2,2.28)]: B(R,-.3,.29,yf,yb,z0,z1)
B(R,-.3,.29,-2.2,-1.98,4.88,6.0); B(R,-.11,.11,-2.2,-2.02,4.69,4.88)
P('back_strap','steel'); B('back_strap',-.29,.29,1.9,2.27,4.88,6.0); B('back_strap',-.48,.48,1.9,2.4,4.7,4.88)
# ---- brow band
P('brow_band','steel')
def stair(n,z0,z1,cols):
    x=0
    for x1,yf,yb in cols: M(n,x,x1,yf,yb,z0,z1); x=x1
stair('brow_band',6.02,6.6,[(.5,-2.0,2.2),(1.05,-2.16,2.2),(1.28,-1.92,2.2),(1.47,-1.72,2.04),(1.65,-1.35,1.86),(1.79,-.95,1.66),(1.91,-.45,1.2)])
M('brow_band',.28,.49,-2.14,-1.9,5.84,6.45); M('brow_band',.28,.5,-2.27,-1.9,6.25,6.43)
M('brow_band',.28,.48,2.2,2.31,6.22,6.42)
# ---- horn sockets
LR('horn_socket','steel')
for z0,z1,yf,yb,x1 in [(6.95,7.35,-.65,1.05,1.95),(6.77,7.5,-.48,.88,1.94),(6.6,7.56,-.36,.76,1.91),(6.42,6.62,-.1,.5,1.97)]: S('horn_socket',1.3,x1,yf,yb,z0,z1)
# ---- helmet side walls (columns following the outline), neck guard with flare
ytab=[-1.75,-1.6,-1.42,-1.2,-1.0,-.78,-.55,-.3,-.1,.12,.5]; xtab=[1.27,1.33,1.42,1.52,1.6,1.68,1.75,1.81,1.85,1.87,1.88]
X=lambda y:float(np.interp(y,ytab,xtab))
P('neck_guard','steel')
def zb(y): 
    for yy,z in[(.3,5.24),(.5,5.24),(.7,4.72),(.9,4.72),(1.3,4.72)]:
        if y<yy: return z
    return 4.72
A=1.9
XB=[0,.3,1.0,1.18,1.35,1.52,1.67,1.78,1.87]
for i in range(YE.index(.12),len(YE)-1):
    c=lambda x,y,i=i:YE[i]<y<YE[i+1]
    raster('neck_guard',XB,YE,zb((YE[i]+YE[i+1])/2),6.05,A,2.2,2.2,2.6,hole=(1.68,2.0,1.99),cond=c)
XF=XB[:-1]+[1.84,1.92]
for z0,z1,a,b,ys in [(4.7,4.88,1.9,2.3,.7),(4.5,4.7,1.91,2.4,.9),(4.32,4.5,1.95,2.5,.9),(4.13,4.32,1.97,2.6,1.3)]:
    raster('neck_guard',XF,sorted(set(YE+[1.3])),z0,z1,a,b,b,2.7,hole=(1.68,2.0,1.99),cond=lambda x,y,ys=ys:y>ys)
for y0,y1,z0,z1,x1 in [(.12,.5,5.24,5.43,1.9),(.5,.7,4.7,5.24,1.92),(.7,.9,4.5,4.7,2.0),(.9,1.3,4.32,4.5,1.96),(1.3,1.72,4.13,4.32,1.95)]: M('neck_guard',1.62,x1,y0,y1,z0,z1)
M('neck_guard',1.6,1.86,.12,.3,5.43,6.05)
# side plates + cheek plates
LR('side_plate','steel')
def wall(n,y0,y1,z0,z1,off=0,th=.22): S(n,X((y0+y1)/2)+off-th,X((y0+y1)/2)+off,y0,y1,z0,z1)
for y0,y1,z in [(-1.33,-1.17,5.43),(-1.17,-1.0,5.43),(-1.0,-.84,5.6),(-.84,-.67,5.6),(-.67,-.47,5.43),(-.47,-.27,5.6)]: wall('side_plate',y0,y1,z,6.05,.03)
def curve(s):
    def f(v):
        v=v.copy(); v[:,0]=v[:,0]+s*np.interp(v[:,1],ytab,xtab); return v
    return f
P('cheek_plate_L','steel',warp=curve(1),knots={1:ytab}); P('cheek_plate_R','steel',warp=curve(-1),knots={1:ytab})
low=lambda y: 3.57 if y<-1.1 else 3.76 if y<-.78 else 3.94 if y<-.55 else 4.12 if y<-.3 else 4.31
top=lambda y: 4.86 if y<-1.42 else 5.04 if y<-1.2 else 5.24 if y<-1.0 else 5.42 if y<-.67 else 5.6 if y<-.47 else 6.02
ye=[-1.75,-1.6,-1.42,-1.2,-1.1,-1.0,-.78,-.67,-.55,-.47,-.3,-.09,.12]
def C(y0,y1,z0,z1,o,th): S('cheek_plate',o-th,o,y0,y1,z0,z1)
for a,b in zip(ye,ye[1:]):
    m=(a+b)/2; C(a,b,low(m) if m<-.09 else 4.5,top(m) if m<-.09 else 6.02,-.06,.15)
C(-1.77,-1.58,3.57,4.86,.0,.21); C(-1.6,-1.42,4.68,4.86,.04,.24)
for y0,y1,z0,z1 in [(-1.42,-1.2,4.86,5.04),(-1.2,-1.0,5.04,5.24),(-1.0,-.67,5.24,5.42),(-1.1,-.78,3.76,3.94),(-.78,-.55,3.94,4.12),(-.55,-.3,4.12,4.31),(-.3,-.09,4.31,4.5),(-.28,-.09,4.5,5.1),(-.09,.1,4.5,5.6),(-1.6,-1.1,3.57,3.76)]: C(y0,y1,z0,z1,.05,.24)
# ---- spectacle guard
P('eye_guard','steel')
for x0,x1,yf in[(.25,.62,-2.2),(.62,1.05,-2.08),(1.05,1.22,-1.92)]: M('eye_guard',x0,x1,yf,yf+.26,5.06,5.46)
M('eye_guard',1.08,1.27,-1.78,-1.5,5.25,5.63); M('eye_guard',1.27,1.43,-1.62,-1.3,5.25,5.63); M('eye_guard',1.28,1.47,-1.5,-1.3,5.6,5.8)
# ---- studs
P('studs','gold')
def stud(x,y,d=.045,z=6.33,h=.095):
    M('studs',x-.19,x+d,y-.095,y+.095,z-h,z+h)
B('studs',-.11,.1,-2.36,-2.2,6.24,6.43); B('studs',-.11,.1,-2.28,-2.15,6.83,7.03); B('studs',-.11,.11,2.2,2.34,6.22,6.42)
M('studs',1.09,1.27,-1.965,-1.76,6.24,6.43); M('studs',1.07,1.25,2.05,2.25,6.22,6.42)
from_band=[(-1.25,None),(-.68,None),(.2,None),(.98,None),(1.6,None)]
def band_x(y):
    m=0
    for b in parts['brow_band']['boxes']:
        if b[2]-1e-6<=y<=b[3]+1e-6 and b[4]<6.3<b[5]: m=max(m,b[1])
    return m
for y,_ in from_band: stud(band_x(y),y)
# ---- face
P('face','skin')
M('face',0,.97,-1.68,-1.2,4.9,6.05); M('face',0,1.3,-1.3,0,4.9,6.05); M('face',0,1.05,-1.84,-1.0,3.9,5.12)
M('face',0,.41,-2.2,-1.7,4.83,5.05); M('face',.41,1.0,-1.9,-1.7,4.6,5.05); M('face',0,.6,-1.94,-1.7,3.95,4.36)
M('face',0,1.42,-1.0,1.0,3.93,6.05); M('face',1.3,1.58,.0,1.0,3.93,6.0); M('face',0,.24,-2.18,-1.6,4.95,6.0); M('face',0,.5,-2.02,-1.7,4.6,4.86); M('face',0,1.18,-1.76,-1.0,3.9,5.1)
LR('eye','glow'); S('eye',.5,1.0,-1.8,-1.52,5.63,5.85)
# ---- moustache
P('moustache','hair')
B('moustache',-.2,.2,-2.1,-1.75,4.4,4.7); M('moustache',.2,.4,-2.15,-1.75,4.4,4.76); M('moustache',.4,.6,-2.13,-1.75,4.3,4.76)
M('moustache',.6,.79,-2.06,-1.7,3.95,4.62); M('moustache',.79,.97,-1.97,-1.6,3.57,4.45); M('moustache',.79,.97,-1.9,-1.6,3.4,3.57)
# ---- hair relief from picture brightness
def lum(v,sgn=1):
    a=cv2.cvtColor(cv2.imread(K+f'{v}_color.png'),cv2.COLOR_BGR2LAB)[...,0].astype(np.float32)
    lo=cv2.GaussianBlur(a,(0,0),70); return a-lo
LF,LS=lum('front'),lum('side')
def cell(L,u0,u1,z0,z1):
    i0,i1=int((u0+5.5)*200)+4,int((u1+5.5)*200)-4; j0,j1=int(2200-(z1+.5)*200)+4,int(2200-(z0+.5)*200)-4
    return float(np.median(L[j0:j1,i0:i1]))
rel=lambda l:.10 if l<-28 else .05 if l<-10 else 0 if l<8 else -.05
P('beard','hair')
ZE=[1.4,1.58,1.77,1.96,2.15,2.34,2.52,2.7,2.88,3.07,3.25,3.42,3.6,3.77,3.97,4.15]
XC=[-.73,-.55,-.36,-.17,.02,.21,.41,.6,.74]
hw=lambda z:float(np.interp(z,[1.45,1.6,1.8,1.95,2.15,2.32,2.5,2.6,3.45,3.6,3.78,3.98,4.15],[.33,.37,.43,.48,.53,.59,.7,.75,.75,.62,.6,.6,.2]))
ybk=lambda z:-1.76 if z<1.77 else -1.6 if z<2.34 else -1.42
# Woven centre braid, read off the front picture. One digit per block, columns XC left to right, rows top to bottom:
# 4 = proud lock, 3 = lock, 2 = slightly back, 1 = the strand underneath, 0 = open gap in the weave, . = nothing
WEAVE=["...22...","11222211","11222211","11244421","11244421","13122131","13322131","10330311","13013301","13313031","11330311",".1303111","..3313..","..0131..","..0131.."]
LEV={'4':-.06,'3':0.,'2':0.,'1':0.,'0':.09}   # nearly flat: the picture's own shading does the weaving, only the gaps are cut in
FRONT=lambda z:-2.16 if z>3.97 else -2.26 if z>3.77 else -2.34 if z>3.6 else -2.42
for (z1,z0),row in zip(zip(ZE[::-1],ZE[::-1][1:]),WEAVE):
    zm=(z0+z1)/2; w=hw(zm)
    for x0,x1,c in zip(XC,XC[1:],row):
        a,b=max(x0,-w),min(x1,w)
        if b-a<.05: continue
        if c=='.': 
            if zm>3.7: continue
            c='3'
        side=.2 if abs(x0+x1)/2>.6 else (.09 if zm>2.88 else 0) if abs(x0+x1)/2>.44 else 0   # the braid's two flanks step back
        B('beard',a,b,FRONT(zm)+LEV[c]+side,ybk(zm)-(.12 if abs(x0+x1)/2>.6 else 0),z0,z1)
# jaw mass
YJ=[-1.98,-1.86,-1.72,-1.55,-1.35,-1.15,-.98,-.8,-.6,-.42,-.23,-.05,.12,.3]
XJ=[0,.6,.74,.97,1.12,1.28,1.36,1.43,1.52,1.62,1.72]
zbx=lambda x:float(np.interp(x,[.6,.98,1.24,1.32,1.4,1.47,1.57,1.68],[2.55,2.6,2.68,2.86,3.0,3.2,3.35,3.68]))
def zby(y):
    for yy,z in[(-1.15,2.5),(-.98,2.5),(-.8,2.68),(-.6,2.8),(-.42,2.98),(-.23,3.18),(-.05,3.37),(.12,3.56),(.3,3.74)]:
        if y<yy+.001: return z
P('jaw_beard','hair')
rng=np.random.RandomState(3)
for x0,x1 in zip(XJ,XJ[1:]):
    xm=(x0+x1)/2; yfr=float(np.interp(xm,[.6,.85,1.05,1.2,1.32,1.4,1.48,1.57,1.67],[-1.95,-1.9,-1.74,-1.56,-1.36,-1.16,-.98,-.6,-.4]))
    for y0,y1 in zip(YJ,YJ[1:]):
        ym=(y0+y1)/2
        if ym<yfr: continue
        z=max(zbx(xm) if xm>.6 else 2.5,zby(ym)); z=round(z/.02)*.02
        M('jaw_beard',x0,x1,y0,y1,z,4.45 if ym>-1.55 else 3.98)
# a few long locks hanging over the jaw, as in the front picture
for x0,x1,z0,z1,y in [(.74,.97,2.7,3.42,-1.97),(.97,1.2,2.86,3.6,-1.80)]: M('jaw_beard',x0,x1,y,y+.3,z0,z1)
# ---- lower beard, bands, tips
P('beard_tip','hair')
T='beard_tip'
B(T,-.27,.34,-2.34,-1.8,.8,1.5); B(T,-.33,.42,-2.3,-1.73,.44,.86); B(T,-.15,.24,-2.35,-1.9,.42,1.0); B(T,.04,.23,-2.39,-2.1,.45,.83)
B(T,-.33,.42,-2.2,-1.73,.24,.44); B(T,-.15,.21,-2.31,-1.9,.21,.44); B(T,0,.21,-2.28,-2.08,0,.24); B(T,-.14,.02,-2.24,-2.08,.05,.24)
P('beard_bands','gold'); G='beard_bands'
for z0,z1 in((1.03,1.17),(1.25,1.4)): B(G,-.3,.39,-2.36,-1.74,z0,z1); B(G,-.15,.23,-2.4,-1.74,z0,z1)
B(G,-.27,.35,-2.33,-1.78,1.15,1.28); B(G,-.15,.23,-2.36,-1.78,1.15,1.28)
LR('side_braid','hair'); s='side_braid'
S(s,.88,1.28,-1.5,-1.12,1.5,2.72)
for x0,x1,z0,z1,y in[(1.1,1.29,2.52,2.86,-1.62),(.9,1.09,2.35,2.7,-1.62),(.88,1.08,2.16,2.35,-1.57),(1.08,1.28,2.16,2.34,-1.6),(.95,1.12,1.61,1.82,-1.56),(1.12,1.3,1.42,1.61,-1.55),(.95,1.13,1.4,1.61,-1.58),(1.12,1.33,1.23,1.42,-1.56)]: S(s,x0,x1,y,-1.13,z0,z1)
S(s,.92,1.33,-1.5,-1.12,1.21,1.61); S(s,1.1,1.31,-1.38,-1.16,1.02,1.25); S(s,.9,1.27,-1.36,-1.09,2.16,2.6)
LR('braid_band','gold'); S('braid_band',.86,1.31,-1.57,-1.08,1.8,2.05); S('braid_band',1.0,1.2,-1.61,-1.06,1.8,2.05)
# ---- back hair
P('back_hair','hair')
XH=[0,.18,.37,.56,.74,.92,1.1,1.25,1.42,1.55,1.65,1.73]
YH=[.5,.68,.86,1.05,1.25,1.42,1.6,1.8,1.98,2.08,2.18,2.28]
zhx=lambda x:float(np.interp(x,[1.0,1.33,1.45,1.6,1.7],[2.98,3.02,3.18,3.36,3.68]))
def zhy(y):
    for yy,z in[(.68,4.32),(.86,3.74),(1.05,3.55),(1.25,3.36),(1.6,3.18)]:
        if y<yy: return z
    return 2.98
for x0,x1 in zip(XH,XH[1:]):
    xm=(x0+x1)/2
    for y0,y1 in zip(YH,YH[1:]):
        ym=(y0+y1)/2
        if xm<1.2 and ym<1.25: continue
        if not inside(xm,ym,1.8,2.4,2.36,3.0): continue
        z=round(max(zhx(xm),zhy(ym))/.02)*.02
        M('back_hair',x0,x1,y0,y1,z,4.62 if ym<1.05 else 4.5)
# ---- horns: cells from the front outline, depth from the side outline, rounded cross-section
LR('horn','horn')
mk=cv2.imread(K+'front_mask.png',0)>127; mk=mk&mk[:,::-1] if False else mk
hx=[1.9,2.15,2.35,2.54,2.74,2.93,3.12,3.3]; hz=[6.4,6.61,6.82,7.02,7.2,7.4,7.57,7.75,7.95,8.13,8.33,8.52,8.71,8.88,9.07,9.26,9.44,9.62,9.8,10.0]
occ=np.zeros((len(hx)-1,len(hz)-1),bool)
lab=cv2.imread(K+'front_mask.png',0)
for i in range(len(hx)-1):
    for k in range(len(hz)-1):
        def cov(u0,u1): 
            i0,i1=int((u0+5.5)*200),int((u1+5.5)*200); j0,j1=int(2200-(hz[k+1]+.5)*200),int(2200-(hz[k]+.5)*200); return (lab[j0:j1,i0:i1]>127).mean()
        occ[i,k]=(cov(hx[i],hx[i+1])+cov(-hx[i+1],-hx[i]))/2>.5
occ[0,:]=[6.4<=z<7.4 for z in hz[:-1]]
occ[0,[z>9 and z<9.8 for z in hz[:-1]]]=False
from scipy import ndimage as ni
D=ni.distance_transform_cdt(np.pad(occ,1),'taxicab')[1:-1,1:-1]
sy=lambda z:[(-.27,.67),(-.46,.86),(-.46,.86),(-.27,.67),(-.27,.48),(-.26,.3),(-.27,.1),(-.09,.1)][int(np.searchsorted([6.82,7.2,7.57,8.7,9.05,9.26,9.8],z+1e-6,side='right'))]
print('horn cells');print('\n'.join(''.join('#' if o else '.' for o in occ[:,k]) for k in range(occ.shape[1])[::-1]))
for i in range(occ.shape[0]):
    for k in range(occ.shape[1]):
        if not occ[i,k]: continue
        y0,y1=sy(hz[k]); wd=y1-y0
        if wd>.6:
            t=.19 if D[i,k]<=1 else 0
            if wd>1 and D[i,k]<=1: t=.3
            y0+=t;y1-=t
        x1=hx[i+1] if i else 2.15
        S('horn',hx[i],x1,y0,y1,hz[k],hz[k+1])
S('horn',2.13,2.35,-.27,.1,9.02,9.8); S('horn',2.33,2.53,-.09,.1,9.79,10.0)
# picture lookups per part: geometry z -> picture z
zw={'ridge_noseguard':{'front':([4.7,6.35,7.5,7.84,8.01,8.19,8.36,8.57,9],[4.7,6.34,7.6,7.95,8.11,8.24,8.37,8.58,9])},
 'dome':{'front':([6.5,7.0,7.16,7.33,7.5,7.68,7.86,8.03,8.2,8.37],[6.5,7.05,7.2,7.42,7.6,7.76,7.93,8.09,8.21,8.35]),'back':([6.5,7.16,7.33,7.5,7.68,7.86,8.03,8.2,8.37],[6.5,7.16,7.34,7.51,7.68,7.85,8.02,8.19,8.38])},
}
for q in'LR':
    zw['horn_'+q]={v:([6.4,6.61,6.82,7.02,7.2,7.57,8.33,8.71,9.07,9.26,9.44,9.8,10],[6.57,6.76,6.95,7.13,7.32,7.68,8.41,8.77,9.11,9.3,9.46,9.8,10]) for v in('side','back')}

# solid boxes in real space (used for hiding and shade tests): curved parts are sampled as steps
solids=[]
for n,p in parts.items():
    for b in p['boxes']:
        if n.startswith('cheek'):
            s=1 if n.endswith('L') else -1; m=max(b[2],-1.75)
            for y0,y1 in zip(np.linspace(b[2],b[3],4),np.linspace(b[2],b[3],4)[1:]):
                x=s*X((y0+y1)/2); solids.append((b[0]+x,b[1]+x,y0,y1,b[4],b[5]))
        else: solids.append(b[:6])
