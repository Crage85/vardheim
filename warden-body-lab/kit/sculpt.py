from vox import *; from rig import *
AB=np.abs
# =============================================================== TORSO (origin: waist, z=17)
g=G('torso','torso',(-5.6,5.6),(-4.2,4.2),(-.4,9.6)); x,y,z=g.x,g.y,g.z; ax=AB(x)
a=I(z,[0,2,4,6,7.5,8.8],[2.9,2.85,3.15,3.3,3.0,1.6]); bf=I(z,[0,1.5,3,4.2,5.5,7,8.8],[2.6,2.55,2.75,3.0,2.8,2.2,1.4]); bb=I(z,[0,3,5,7,8.8],[1.8,1.85,2.0,1.9,1.5])
s=sec(x,y,a,bf,bb,2.6); fr=y<0
g.put((s<0)&(z<9.0),'mail'); g.put((sec(x,y+.3,1.5,1.5)<0)&(z>8),'cloth')
low=3.2-.2*ax; top=np.where(ax<1.9,5.4+.55*(ax/1.7)**2,8.2); chest=fr&(z>low)&(z<top); bulge=.2+.25*np.clip(1-((z-4.6)/1.7)**2,0,1)*(ax>.25)
g.put((s<bulge)&chest,'steel'); g.put((s<bulge+.2)&fr&(z>low)&(z<low+.28),'trim'); g.put((s<bulge+.1)&fr&(ax<1.9)&(z>top-.3)&(z<top),'trim')
g.put((s<.25)&fr&(z>1.35+.12*ax)&(z<=low)&(ax<2.35),'steel_d'); mid=2.25+.1*ax
g.put((s<.4)&fr&(z>mid)&(z<mid+.22)&(ax<2.3),'trim'); g.put((s<.4)&fr&(z>1.3+.12*ax)&(z<1.55+.12*ax)&(ax<2.35),'trim')
g.put((s<.25)&~fr&(z>2.0+.15*(3-ax))&(z<8),'steel'); g.put((s<.42)&~fr&(z>2.0+.15*(3-ax))&(z<2.3+.15*(3-ax)),'trim')
for k in(1,-1): g.put((s<.4)&fr&(AB(x-k*(1.95+.06*(z-6)))<.24)&(z>6.4)&(z<8.9),'trim')     # collar strips
def strap(p,q,w,off,mat,cond,t=1):
    d=np.array([q[0]-p[0],q[1]-p[1]],float); L=np.hypot(*d); d/=L; u=(x-p[0])*d[0]+(z-p[1])*d[1]; v=-(x-p[0])*d[1]+(z-p[1])*d[0]; k=(s<off)&(AB(v)<w)&(u>0)&(u<L)&cond; g.put(k,mat,t*np.where(AB(v)>w-.2,.8,1.06)); return u,v
strap((1.75,6.0),(-.25,4.1),.36,.62,'leather',fr); strap((-1.95,5.7),(2.9,1.35),.4,.72,'leather',fr); strap((.3,3.4),(3.1,.9),.36,.5,'leather',~fr)
u,v=strap((-1.95,5.7),(2.9,1.35),.0,.0,'leather',fr)
bk=(AB(u-1.55)<.68)&(AB(v)<.72); g.put(bk&~((AB(u-1.55)<.4)&(AB(v)<.44))&(s<.95)&(s>.3)&fr,'trim'); g.put((AB(u-1.55)<.12)&(AB(v)<.5)&(s<1.0)&(s>.5)&fr,'trim'); g.put((AB(u-2.55)<.2)&(AB(v)<.52)&(s<.95)&(s>.3)&fr,'gold')
for k in(1,-1):   # clasps
    dx,dz=AB(x-k*2.35),AB(z-6.0); o=(dx<.85)&(dz<.85)&(dx+dz<1.32); y0=y+.62*(ax-2.0); g.put(o&(y0>-2.95)&(y<-1.4),'steel'); rim=o&~((dx<.58)&(dz<.58)&(dx+dz<.95)); g.put(rim&(y0>-3.15)&(y<-1.4),'trim'); g.put(((dx<.2)&(dz<.5)|(dz<.2)&(dx<.5))&(y0>-3.15)&(y<-1.4),'trim',1.1); g.put((dx<.2)&(dz<.2)&(y0>-3.35)&(y<-1.4),'trim',1.15)
fb=np.where(fr,6.45+.12*(ax-2),I(ax,[0,1,3,4.2,5],[3.0,3.6,4.5,6.4,7.2])); m=(np.abs(x/4.9)**2.2+np.abs((y-.2)/np.where(y<.2,3.0,3.35))**2.2+np.abs((z-6.0)/3.15)**2.2)**(1/2.2)*3.2-3.2
wall=(np.abs(x/4.7)**2.6+np.abs(y/3.1)**2.6)**(1/2.6)*3-3; m=np.where(z<6,wall,m)
g.fur(m,'fur',.5,4,1,(z>fb-.9*g.strand(9,4))&~(fr&(ax<2.1+.0*z)&(y<-.6))&(m>-1.0)&(sec(x,y+.4,1.75,1.9)>0))
g.fur(sec(x,y,3.1,2.85,2.1,2.6),'fur',.5,2,2,(z>.4)&(z<1.25))
# =============================================================== HIPS (origin z=16)
g=G('hips','hips',(-5,5),(-4.2,3.6),(-4.0,1.7)); x,y,z=g.x,g.y,g.z; ax=AB(x); fr=y<0
s=sec(x,y,2.95,2.6,1.85,2.6); g.put((s<0)&(z>-3.8)&(z<1.6),'cloth'); 
fl=np.where(fr,I(ax,[1.3,1.7,2.4,3.4],[.2,-.4,-1.6,-2.0]),I(ax,[.4,1.0,1.8,2.6,3.6],[-.1,-.7,-1.5,-2.7,-1.8])); fs=s-.3-.16*np.clip(.8-z,0,3)
g.fur(fs,'fur',.5,4,5,(z<.75)&(z>fl-.7*g.strand(9,6))&~(fr&(ax<1.35)))
g.put((s<.42)&(z>.6)&(z<1.55),'belt',np.where((z>1.38)|(z<.76),.85,1.05)); 
t2=.2+.22*x; g.put((s<.62)&fr&(AB(z-t2*.6-.0)<.3)&(ax<2.6),'belt',1.1); g.put((s<.62)&~fr&(AB(z-(.1-.31*x))<.34)&(ax<3.4),'belt',1.1)
g.put((s<.95)&fr&(AB(x+1.0)<.5)&(AB(z-.45)<.42),'belt',1.12)
bx,bz=AB(x-.85),AB(z-1.05); g.put((bx<.62)&(bz<.68)&~((bx<.36)&(bz<.4))&(s<.8)&fr,'steel',.8); g.put((bz<.12)&(bx<.5)&(s<.62)&fr,'steel_d',.9)
for k in(-2.2,2.3): g.put((AB(x-k)<.12)&(bz<.12)&(s<.55)&fr,'gold')
# =============================================================== SKIRT, four hanging panels (origin z=15)
def skirt(n,seed):
    g=G('skirt'+n,'skirt'+n,(-5.4,5.4),(-4.4,3.4),(-5.8,1.0),seed); d=np.clip(1-g.z,0,7); return g,g.x,g.y,g.z,AB(g.x),sec(g.x,g.y,3.05+.2*d,2.55+.1*d,1.9+.04*d,2.8)
g,x,y,z,ax,s=skirt('F',1); fr=y<-.6
g.put((s<.05)&(s>-.45)&fr&(ax<2.1)&(z>-5.2),'cloth'); g.put((s<.25)&(s>-.3)&fr&(ax>1.45)&(ax<2.1)&(z>-5.0),'tunic'); g.put((s<.42)&(s>-.3)&fr&(ax>1.3)&(ax<1.62)&(z>-5.2)&(z<-1),'tan')
rag=np.where(AB(x-.35)<.22,-2.9,-3.9)-.5*(g.noise(2,99,99,3)-.4)-.35*(ax<1.0); g.put((s<.42)&(s>-.2)&fr&(x>-1.35)&(x<1.6)&(z>rag),'mail')
for xx,zz in((-1.05,-1.75),(.95,-1.15)): g.put((AB(x-xx)<.32)&(s<.75)&(s>.1)&fr&(z>zz),'belt',1.05); g.put((AB(x-xx)<.4)&(s<.85)&(s>.1)&fr&(z>zz-.7)&(z<zz),'gold')
g,x,y,z,ax,s=skirt('B',2); bk=y>.3; bot=-5.3-.35*(ax<1.6)
g.put((s<.1)&(s>-.4)&bk&(ax<3.3)&(z>bot),'tunic'); g.put((s<.28)&(s>-.4)&bk&(ax<3.3)&(z>bot-.15*(g.noise(2,99,99)>.5))&(z<bot+.55),'tan'); w=I(z,[-3.6,-1.2,.4],[2.15,1.9,.9]); g.put((s<.42)&(s>-.2)&bk&(ax<w)&(z>-3.6-.8*(g.noise(2,99,99,5)-.3)),'mail')
def side(n,k,seed):
    g,x,y,z,ax,s=skirt(n,seed); o=k*x>0; c=o&((ax>1.75)|(AB(y)<1.2)); bot=-5.15
    g.put((s<.3)&(s>-.2)&c&(z>bot)&(z<.6),'tunic'); g.put((s<.48)&(s>-.2)&c&(z>bot-.2*(g.noise(2,2,99)>.5))&(z<bot+.55),'tan')
    c2=o&np.where(y<-.3,ax>1.95,ax>2.45)&(y<2.4); ed=np.where(y<-.3,ax<2.25,(ax<2.75)&(y>1))
    for z0,z1,off in((-2.15,-.9,.62),(-3.5,-2.2,.7)):
        q=c2&(z>z0)&(z<z1); g.put(q&(s<off)&(s>0),'steel'); g.put(q&(s<off+.2)&(s>0)&((z<z0+.24)|(z>z1-.2)|ed),'trim')
        for yy in(-2.05,1.1): g.put(q&(AB(y-yy)<.12)&(AB(z-z0-.75)<.12)&(s<off+.2)&(s>0),'trim',1.2)
side('R',-1,3); side('L',1,4)
g=grids['skirtL']; x,y,z=g.x,g.y,g.z   # scabbard rides on the left panel
def bar(g,p,q,r,mat,t=1):
    p,q=np.array(p,float),np.array(q,float); d=q-p; L=np.linalg.norm(d); d/=L; X=np.stack([g.x,g.y,g.z],-1)-p; u=X@d; r2=np.abs(X-u[...,None]*d).max(-1); g.put((u>0)&(u<L)&(r2<r),mat,t)
g=G('scabbard','skirtL',(2.8,8.2),(-1,3.6),(-10.2,1.0)); P,Q=np.array([3.9,1.6,.8]),np.array([6.7,2.4,-9.6]); D=(Q-P)
bar(g,P,P+D*.9,.42,'belt',1.12); bar(g,P+D*.86,Q,.52,'bone'); bar(g,P+D*.0,P+D*.07,.55,'tan'); bar(g,P+D*.36,P+D*.4,.52,'tan'); bar(g,P+D*.16,P+D*.2,.52,'leather')
# =============================================================== RIGHT ARM (outer side = -x), mirrored for the left
g=G('armR','armR',(-2.6,2.2),(-2.4,2.4),(-5.0,1.8)); x,y,z=g.x,g.y,g.z; o=-x
r=sec(x,y,1.3,1.42,p=2.3); g.put((r<0)&(z<.2)&(z>-4.9),'mail'); g.put((np.sqrt((x/1.35)**2+(y/1.5)**2+(z/1.4)**2)<1)&(z>=0),'mail')
g.put((r<.22)&(z<-4.0)&(z>-4.45),'mail'); g.put((r<.2)&(z<-3.35)&(z>-3.8),'leather')
for z0,z1,off in((-2.35,-1.1,.5),(-3.4,-2.3,.38)):
    e=o+.45*AB(y)*0>-.55; fl=.18*np.clip((z1-z)/(z1-z0),0,1); g.put((r<off+fl)&(r>-.1)&e&(z>z0)&(z<z1),'steel'); g.put((r<off+.36)&(r>-.1)&e&(z>z0)&(z<z0+.26),'trim'); g.put((r<off+.26)&(r>0)&(o>-.55)&(o<-.3)&(z>z0)&(z<z1),'trim')
g=G('padR','padR',(-2.9,2.0),(-2.7,2.7),(-2.6,2.3)); x,y,z=g.x,g.y,g.z+.55; o=-x
e=np.sqrt((x/2.1)**2+(y/2.2)**2+((z)/1.95)**2); zb=-.85+.55*AB(np.sin(y*1.5+.8))*0+.35*(AB(y)-.6)*(AB(y)>.6); k=(o>-1.0)&(z>zb)
g.put((e<1)&(e>.72)&k,'steel',np.where(z>.35,.9+.22*((g.i[1]+g.i[2])%2),1.03)); g.put((e<1.1)&(e>.72)&k&(z<zb+.3),'trim'); g.put((e<1.09)&(e>.8)&k&(o<-.75),'trim')
# =============================================================== RIGHT FOREARM + HAND (origin: elbow)
g=G('foreR','foreR',(-2.4,2.2),(-2.4,2.4),(-7.4,1.0)); x,y,z=g.x,g.y,g.z; o=-x
g.put((sec(x,y,1.15,1.2)<0)&(z<.5)&(z>-4.9),'leather',.85+.25*g.noise(9,9,2)); 
for z0 in(-1.7,-3.1): g.put((sec(x,y,1.15,1.2)<.24)&(z<z0)&(z>z0-.45)&(o<.4),'belt',1.35); g.put((sec(x,y,1.15,1.2)<.42)&(z<z0)&(z>z0-.45)&(AB(x-.0)<.24)&(y<0),'gold')
w=I(z,[-4.4,-.5],[1.2,1.55]); rb=sec(x,y,w-.05,w,p=3.2); top=-.55-.5*np.clip(AB(y)-.5,0,2); pl=(o>.1)&(z>-4.4)&(z<top)
g.put((rb<0)&(rb>-.5)&pl,'steel'); g.put((rb<.2)&(rb>-.4)&(o>.75)&(AB(y)<w*.68)&(z>-4.3)&(z<top-.1),'steel',1.05)
g.put((rb<.38)&(rb>-.4)&(o>.75)&(AB(y)<w*.72)&(AB(y)>w*.72-.24)&(z>-4.3)&(z<top),'trim'); g.put((rb<.34)&(rb>-.5)&(o>.1)&(z>-4.5)&(z<-4.15),'trim'); g.put((rb<.38)&(rb>-.4)&(o>.75)&(z<top)&(z>top-.28),'trim')
g.put((rb<.2)&(rb>-.4)&pl&(o<.34),'trim')
# rune strokes, copied from the profile picture (y across, z down the plate)
RUNE=[((-.05,-1.15),(-.05,-2.2)),((-.6,-1.3),(.45,-2.1)),((.5,-1.25),(-.55,-2.05)),((.62,-1.75),(.25,-1.55)),((-.05,-2.2),(-.45,-2.55)),((-.05,-2.2),(.35,-2.55)),((-.45,-2.55),(-.3,-3.0)),((.35,-2.55),(.25,-3.0)),((-.3,-3.0),(.35,-3.7)),((.25,-3.0),(-.4,-3.7)),((.35,-3.7),(-.1,-4.0)),((-.4,-3.7),(-.1,-4.0))]
g.runes=RUNE
g.fur(sec(x,y,1.45,1.5,p=2.3),'fur_l',.4,3,8,(z<.55)&(z>-.75-.35*g.strand(9,8)))
hand=(AB(y+.05)<1.05)&(o>-.95)&(o<.75)&(z<-4.8)&(z>-7.0); g.put(hand&~((AB(y)>.85)&(z<-6.8))&~((o<-.75)&(z<-6.8)),'glove',np.where((g.i[1]%3==0)&(z<-5.5),.6,1.05)); g.put((AB(y+.9)<.32)&(o<.2)&(o>-1.1)&(z<-5.0)&(z>-6.2),'glove',1.15)
g.put((o>.55)&(o<1.1)&(AB(y)<1.05)&(z<-4.75)&(z>-6.3),'steel',1.05); g.put((o>.55)&(o<1.28)&(AB(y)<1.05)&(((z<-4.75)&(z>-5.0))|((z<-6.05)&(z>-6.3))|(AB(y)>.85))&(z<-4.75)&(z>-6.3),'trim')
# =============================================================== RIGHT LEG
g=G('thighR','thighR',(-2.2,2.2),(-2.4,2.2),(-5.8,1.6)); x,y,z=g.x,g.y,g.z
r=sec(x,y,1.45,1.5,p=2.4)-.18*np.exp(-((z+3.6)/.8)**2); g.put((r<0)&(z<1.4)&(z>-5.6),'cloth',.9+.25*(g.noise(9,9,2)>.5)); g.put((r<.2)&(z<-4.35)&(z>-4.95),'belt',1.05)
g=G('shinR','shinR',(-2.6,2.6),(-2.6,2.4),(-6.6,1.7)); x,y,z=g.x,g.y,g.z; ax=AB(x)
g.put((sec(x,y,1.3,1.35)<0)&(z<.7)&(z>-1.5),'cloth'); g.put((np.sqrt((x/1.3)**2+(y/1.35)**2+(z/1.35)**2)<1),'cloth')
w=I(z,[-6.4,-4.8,-2],[.95,1.05,1.3]); r=sec(x,y,w,w,p=2.6); g.put((r<0)&(z<-.9)&(z>-6.4),'leather',.8+.2*g.noise(2,9,3))
for z0 in(-2.75,-4.45,-5.9): g.put((r<.24)&(z<z0)&(z>z0-.45)&(y>-.3),'belt',1.4)
gr=y<.15; g.put((r<.3)&gr&(z<-1.4)&(z>-6.0),'steel',np.where((g.i[0]//2)%2==0,.88,1.06)); g.put((r<.5)&(ax<.36)&(y<0)&(z<-1.6)&(z>-5.6),'steel',1.15); g.put((r<.45)&gr&(y>-.25)&(z<-2.2)&(z>-5.7),'trim'); g.put((r<.56)&gr&(z<-5.45)&(z>-5.9),'trim')
g.fur(sec(x,y,1.45,1.45,p=2.3),'fur_l',.5,4,9,(z<-.95)&(z>-2.2-.7*g.strand(9,7)))
e=np.sqrt((x/1.4)**2+((y+1.05)/1.15)**2+((z-.05)/1.45)**2); g.put((e<1)&(y<-.6),'steel',1.08); g.put((e<1)&(y<-.6)&(y>-1.25),'steel_d',1.1); g.put((e<.6)&(y<-.6)|((ax<.5)&(AB(z)<.5)&(y>-2.35)&(y<-1)),'trim',.98)
g=G('footR','footR',(-1.6,1.6),(-3.9,1.8),(-1.8,1.4)); x,y,z=g.x,g.y,g.z; ax=AB(x); z=z+1.5   # sole at 0
hgt=I(y,[-3.5,-3.2,-2.7,-2.0,-1.2,-.6,1.4],[.55,.95,1.25,1.5,1.85,2.3,2.5])-.55*(ax/1.25)**2.5*(y<-.8); wd=I(y,[-3.5,-3.2,-2.7,-1.8,-.4,.6,1.35],[.6,.95,1.2,1.25,1.05,.95,.75]); g.put((ax<wd-.12*np.clip(z-hgt+.6,0,1))&(z<hgt)&(z>0)&(y>-3.5)&(y<1.4),'boot',np.where((g.i[1]%3==0)&(y<-1.4),.8,1.04)); g.put((ax<wd+.12)&(z<.25)&(z>0)&(y>-3.5)&(y<1.5),'leather',.6)
g.put((ax<wd+.2)&(z<hgt+.28)&(z>.7)&(y>-1.9)&(y<-.5),'steel',1.1); g.put((ax<wd+.3)&(z<hgt+.4)&(z>.7)&(((y>-1.9)&(y<-1.65))|((y>-.75)&(y<-.5))),'trim'); g.put((ax<.35)&(z<hgt+.45)&(y>-2.2)&(y<-.5)&(z>.8),'trim')
for a in('arm','pad','fore','thigh','shin','foot'): mirror(a+'R',a+'L',a+'L')
grids['foreL'].runes=RUNE
# =============================================================== CAPE (one sheet, cut into five hinged strips)
g0=None
for i in range(5):
    b='cape'+(str(i) if i else ''); g=G(b,b,(-5,5),(-1.2,1.8),(-4.4,.6)); x,y,z=g.x,g.y,g.z; ax=AB(x); zw=z+24-3.6*i; yy=y+2.5+.28*i
    hw=I(zw,[6,14,24],[4.5,4.15,3.5]); yc=I(zw,[5,14,20,24],[4.0,3.55,3.0,2.5])-.09*ax**1.5*.6+.18*np.sin(x*2.1+.6); fold=.12*np.sin(x*4.2)
    wx=np.random.RandomState(5).rand(200)[(np.round((x+5)/C-.5)).astype(int)%200]; end=6.2-1.0*wx+.12*ax
    k=(ax<hw+.25*(g.strand(5,3)-.5))&(zw>end)&(z<.3)&(z>-3.9 if i<4 else True)
    T=np.random.RandomState(11).rand(97,83); O=np.random.RandomState(12).randint(0,9,97); ix=np.round((x+5)/C-.5).astype(int); iz=np.round(zw/C).astype(int); st=T[ix%97,((iz+O[ix%97])//5)%83]
    f=yy-yc-fold; g.put(k&(f>-.25)&(f<.2+.35*st),'fur',.64+.42*st+.1*(g.noise(q=i)-.5)); g.put(k&(f>-.45)&(f<=-.2),'cloth',.8)
# =============================================================== SHIELD (disc faces -y) and SWORD (blade up, origin at the grip)
g=G('shield','shield',(-5.8,5.8),(-1.8,1.2),(-5.8,5.8)); x,y,z=g.x,g.y,g.z; r=np.hypot(x,z); th=np.arctan2(z,x)
g.put((r<5.3)&(AB(y)<.3),'wood'); gap=(np.round((x+5.8)/C-.5).astype(int)%7==0); g.cut((r<4.9)&gap&(y<-.1)); g.cut((r<4.9)&gap&(y>.1))
seg=(np.round(np.degrees(th)/6)%2==0); g.put((r>4.95)&(r<5.6)&(AB(y)<.5),'iron',np.where(seg,1.06,.94)); g.put((r>4.95)&(r<5.6)&(AB(y)<.7)&(AB((np.degrees(th)%45)-22.5)<1.6)&(AB(r-5.25)<.2),'trim')
g.put((r<1.85)&(y>-.5)&(y<.3),'iron',.92); g.put((r<1.85)&(r>1.5)&(AB((np.degrees(th)%45)-22.5)<4.5)&(y>-.7)&(y<0),'trim'); g.put((np.sqrt((r/1.4)**2+((y+.3)/1.25)**2)<1)&(y<0),'iron',1.04)
for zz in(1.3,-1.5): g.put((AB(z-zz)<.3)&(AB(x)<3.2)&(y>.2)&(y<.55),'iron',.8); g.put((AB(z-zz)<.3)&(AB(x)<1.3)&(y>.2)&(y<1.1)&~((AB(x)<.95)&(y<.8)),'iron',.9)
g=G('sword','weapon',(-2.4,2.4),(-1.0,1.0),(-2.8,14)); x,y,z=g.x,g.y,g.z; ax=AB(x)
g.put((np.hypot(x,z+2.05)<.78)&(AB(y)<.5),'bone'); g.put((np.hypot(x,z+2.05)<.45)&(AB(y)<.7),'bone',.8); g.put((ax<.36)&(AB(y)<.36)&(z>-1.5)&(z<1.5),'leather',np.where(g.i[2]%3==0,1.35,1.0)); g.put((ax<.5)&(AB(y)<.45)&(z>1.2)&(z<1.5),'bone')
up=1.7+.16*ax**1.7; g.put((ax<2.05)&(AB(z-up)<.42-.06*ax)&(AB(y)<.45),'bone',1.05); g.put((ax<.55)&(AB(z-1.8)<.62)&(AB(y)<.6),'bone',.9)
hw=I(z,[2,8.2,8.21,12.2,13.4],[.62,.6,.72,.62,.05]); sh=np.where(z>8.2,.1,0); g.put((AB(x-sh)<hw)&(AB(y)<.22)&(z>2.1),'blade'); g.put((AB(x-sh)<.22)&(AB(y)<.32)&(z>2.1)&(z<11.8),'blade',1.08)
g.cut((g.noise(9,9,3,2)>.72)&(z>3)&(z<12.5)&(AB(x-sh)>hw-.2)&(z>2.1))
# rename skirts' ids to bones
if __name__=='__main__':
    for n,g in grids.items(): print(n,g.n,(g.m>0).sum())
