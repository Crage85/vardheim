"""Grounded moves, built from the feet up: feet lock to the floor, the hips carry the weight over them, the legs are solved to fit,
and the chest, arms, cape, skirt and beard react. -> out/anims_new.json (same layout as anims.json, plus v = floor speed)"""
import json,io,contextlib,numpy as np
from scipy.spatial.transform import Rotation as Q
from scipy.interpolate import PchipInterpolator,CubicSpline
with contextlib.redirect_stdout(io.StringIO()): from anim import OFF,HULL,HOLD
FPS=60; SOLE,HEEL,TOE=1.4,-1.4,3.4; L1,L2=5.3,6.2; A1,A2=4.7,5.7; GRAV=167.; REST=9.8/GRAV
def pivot(G,piv,pit,yaw):
    """ankle position and foot turn when the foot rolls over the ground point G"""
    piv=np.asarray(piv,float); q=eul(yaw,pit,0.); return G-q.apply(np.stack(np.broadcast_arrays(0.,-SOLE,piv),-1)),q
sm=lambda x:(lambda u:u*u*(3-2*u))(np.clip(x,0,1)); un=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def eul(y,x,z): return Q.from_euler('YXZ',np.stack(np.broadcast_arrays(y,x,z),-1).astype(float),degrees=True)   # yaw (+ = right side forward), pitch (+ = forward), roll (+ = left side up)
def keys(t,ks,smooth=False):
    T=[k[0] for k in ks]; V=np.array([np.atleast_1d(k[1]) for k in ks],float); return (CubicSpline(T,V,bc_type='clamped') if smooth else PchipInterpolator(T,V))(np.clip(t,T[0],T[-1]))
def qkeys(t,ks):
    q=[k[1].as_quat() for k in ks]
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0: q[i]=-q[i]
    return Q.from_quat(un(keys(t,[(k[0],v) for k,v in zip(ks,q)])))
def spring(x,f,z=1.,loop=False,x0=None):
    """follow x like a weight on a spring: f in Hz, z<1 overshoots"""
    x=np.asarray(x,float); w=2*np.pi*f; dt=1/FPS/6; y=(x[0] if x0 is None else np.asarray(x0,float))*1.; v=y*0; out=np.empty_like(x); n=len(x)
    for r in range(5 if loop else 1):
        for i in range(n):
            a=x[i-1] if (i or loop) else x[0]
            for k in range(6): tg=a+(x[i]-a)*(k+1)/6; v=v+(w*w*(tg-y)-2*z*w*v)*dt; y=y+v*dt
            out[i]=y
    return out
def frame(yax,xax):
    Y=un(yax); X=un(xax-(xax*Y).sum(-1,keepdims=True)*Y); return Q.from_matrix(np.stack([X,Y,np.cross(X,Y)],-1))
def ik(root,goal,pole,l1,l2,leg):
    d=goal-root; D=np.linalg.norm(d,axis=-1,keepdims=True); short=np.maximum(0,D-(l1+l2)*.9995); D2=np.clip(D,abs(l1-l2)+.05,(l1+l2)*.9995); u=d/D; p=un(pole-(pole*u).sum(-1,keepdims=True)*u)
    c=(l1*l1+D2*D2-l2*l2)/(2*l1*D2); s=np.sqrt(1-np.clip(c,-1,1)**2); a=u*c+p*s; mid=root+a*l1; b=un(root+u*D2-mid); X=np.cross(p,u) if leg else np.cross(u,p); return frame(-a,X),frame(-b,X),mid,short[:,0]
PICTURE=HOLD   # how the shield faces, relative to the chest, in your picture
GR0,GL0=np.array([-2.9,-8.3,3.3]),np.array([.61,-9.6,2.9]); BL0,ED0=np.array([.60,-.58,.55]),np.array([.33,.78,.53])
out={}; report={}
def solve(name,n,loop,hipP,hipR,chestR,headR,footP,footR,gripR,gripL,blade,edge,shieldR,v=0.,kneeOut=.18,poleL=(.55,-.35,-.75),poleR=(-.6,-.35,-.75),bodyfix=False,contact=None,note=None):
    I3=lambda a:np.broadcast_to(np.asarray(a,float),(n,3)).copy(); hipP=I3(hipP); q={}; pos={}
    chP=hipP+hipR.apply(OFF['torso']); q['hips']=hipR; q['torso']=hipR.inv()*chestR; q['head']=chestR.inv()*headR; pos['hips']=hipP; W={'hips':(hipP,hipR),'torso':(chP,chestR),'head':(chP+chestR.apply(OFF['head']),headR)}; short=0
    flex={}
    for s,k in(('L',1),('R',-1)):
        rt=hipP+hipR.apply(OFF['thigh'+s]); fwd=np.cross(footR[s].apply([1,0,0]),[0,1.,0]); pole=un(un(fwd)*.6+hipR.apply([0,0,1])*.4)+hipR.apply([k*kneeOut,0,0]); a,b,kn,sh=ik(rt,footP[s],pole,L1,L2,True); short=max(short,sh.max())
        q['thigh'+s]=hipR.inv()*a; q['shin'+s]=a.inv()*b; q['foot'+s]=b.inv()*footR[s]; W['thigh'+s]=(rt,a); W['shin'+s]=(kn,b); W['foot'+s]=(kn+b.apply(OFF['foot'+s]),footR[s]); d=(hipR.inv()*a).apply([0,-1,0]); flex[s]=(np.arctan2(-d[:,2],-d[:,1]),np.arctan2(d[:,0],-d[:,1]))
        sp=chP+chestR.apply(OFF['arm'+s]); G=sp+chestR.apply(I3(gripL if s=='L' else gripR)); a,b,el,sh=ik(sp,G,chestR.apply(np.asarray(poleL if s=='L' else poleR,float)),A1,A2,False); report.setdefault(name+' arm '+s,round(float(sh.max()),2)); q['arm'+s]=chestR.inv()*a; q['fore'+s]=a.inv()*b; q['pad'+s]=Q.from_rotvec(q['arm'+s].as_rotvec()*.5); W['arm'+s]=(sp,a); W['fore'+s]=(el,b); W['pad'+s]=(sp,chestR*q['pad'+s]); W['grip'+s]=el+b.apply([0,-A2,0])
    wq=chestR*frame(I3(blade),I3(edge)); q['weapon']=chestR.inv()*wq; pos['weapon']=chestR.inv().apply(W['gripR']-chP)
    F,Fr=W['foreL']; sq=chestR*shieldR; q['shield']=Fr.inv()*sq; nl=q['shield'].apply([0,0,1]); hd=np.array([0,-3.9,0]); reach=np.max([nl@(np.array([x,y,z])-hd) for x in(-1.1,1.1) for y in(-6.9,0) for z in(-1.3,1.3)],0)+.6; pos['shield']=hd+nl*np.maximum(2.3,reach)[:,None]; W['shield']=(F+Fr.apply(pos['shield']),sq)
    # ---- cloth: panels follow the thigh in front of them, and swing with their own weight
    acc=np.gradient(np.gradient(hipP,1/FPS,axis=0),1/FPS,axis=0) if not loop else FPS**2*(np.roll(hipP,-1,0)+np.roll(hipP,1,0)-2*hipP); acc=np.clip(acc,-260,260); hp=np.radians(hipR.as_euler('YXZ',True)[:,1]); tl,tr=flex['L'][0],flex['R'][0]
    flat=sm((np.degrees(hp)-40)/40); hang=(-hp-acc[:,2]*.0010+acc[:,1]*.0004)*(1-flat)
    lo=np.minimum(np.minimum(tl,tr)*.86,0); fr=np.minimum(spring(np.minimum(lo,hang*.4),3.2,.45,loop),lo*.93); hi=np.maximum(np.maximum(tl,tr)*.8,0)+.02; bk=np.maximum(spring(np.maximum(hi,hang*.4),3.2,.45,loop),hi*.93)
    rx=lambda a:Q.from_rotvec(np.outer(a,[1,0,0])); rz=lambda a:Q.from_rotvec(np.outer(a,[0,0,1])); fr=fr*(1-flat)+flat*.10; q['skirtF']=rx(fr); q['skirtB']=rx(bk)
    for s,k in(('L',1),('R',-1)): q['skirt'+s]=rx(spring(flex[s][0]*.36,2.6,.5,loop))*rz(k*(.02+np.clip(k*flex[s][1],0,.6)*.8+.08*np.abs(flex[s][0])))
    hpit=np.radians((chestR.inv()*headR).as_euler('YXZ',True)[:,1]); ha=acc[:,2]*.0011; q['beard']=rx(spring(-np.clip(hpit,0,1)*.85+np.clip(-hpit,0,1)*.35-.10-np.clip(ha,-.2,.12),2.6,.4,loop))
    # ---- cape: five hanging strips. Each wants to hang straight down, trails with speed, lags behind the one above, and may not pass through the back or legs
    seg=[3.6,3.6,3.6,3.6,4.2]; an=chP+chestR.apply(OFF['cape']); ce,he=[Q.from_quat(a.as_quat()).as_euler('YXZ',True) if np.abs(np.abs(a.as_euler('YXZ',True)[:,1])-90).min()>.02 else (a*Q.from_euler('x',-.05,degrees=True)).as_euler('YXZ',True) for a in(chestR,hipR)]; yw=np.radians(ce[:,0]); dv=lambda a:(np.roll(a,-1,0)-np.roll(a,1,0))*FPS/2 if loop else np.gradient(a,1/FPS,axis=0); va=spring(dv(an),6,1,loop); fw=np.c_[np.sin(yw),0*yw,np.cos(yw)]; speed=(va*fw).sum(1)+v; p=an.copy(); prev=chestR; par=W['torso']; bones=['cape','cape1','cape2','cape3','cape4']
    legs=[(W['thigh'+s][0],W['shin'+s][0],W['foot'+s][0],W['foot'+s][0]+footR[s].apply([0,-1.2,HEEL])) for s in 'LR']
    boost=[np.full(n,-9.)]*5; raw=[]
    for j,b in enumerate(bones*2):
        if j==5: boost=[np.where(sm((he[:,1]-45)/35)<.5,np.maximum(np.minimum(raw[min(i+1,4)],1.3)*.62,np.minimum(raw[min(i+2,4)],1.3)*.35),-9.) if i<4 else np.full(n,-9.) for i in range(5)]; p=an.copy(); prev=chestR; par=W['torso']
        j%=5
        trail=np.radians(np.clip((.10+.085*j)*speed,-6,26+5*j))-np.clip(va[:,1],-60,12)*.0022*(1+j); lim=np.radians([ce[:,1]+1,ce[:,1]*.7+he[:,1]*.3+1,he[:,1]+7,he[:,1]*.6,he[:,1]*0-20][j]); lie=sm((he[:,1]-45)/35); lim=lim*(1-lie)+lie*np.radians(he[:,1]+[2,0,-5,-17,-22][j]); lim=np.maximum(lim,boost[j])
        for c in legs:   # stay behind whichever leg is at this height
            for a,e in zip(c[:-1],c[1:]):
                th=np.radians(np.zeros(n)); 
                for _ in range(3):
                    y=p[:,1]-seg[j]*np.cos(np.maximum(lim,th)); u=np.clip((y-a[:,1])/np.where(np.abs(e[:,1]-a[:,1])<1e-3,1e-3,e[:,1]-a[:,1]),0,1); hit=(y<np.maximum(a[:,1],e[:,1])+.4)&(y>np.minimum(a[:,1],e[:,1])-.4); m=a+(e-a)*u[:,None]; need=((p-m)*fw).sum(1)+2.7; th=np.where(hit&(he[:,1]<50),np.arcsin(np.clip(need/seg[j],-.95,.95)),-1.)
                lim=np.maximum(lim,th)
        if not loop: pd=np.pad(lim,8,mode='edge'); mx=np.max([pd[i:i+n+8] for i in range(9)],0); lim=np.mean([mx[i:i+n] for i in range(9)],0)   # start moving a moment before the legs touch it
        raw.append(lim); f=3.0-.32*j; want=np.maximum(trail,lim); th=spring(want,f,.62,loop); over=lim-th; th=np.maximum(th,lim-.03); th=(0.25*np.roll(th,1)+.5*th+.25*np.roll(th,-1)) if loop else np.convolve(np.pad(th,1,mode='edge'),[.25,.5,.25],'valid')
        yl=spring(np.unwrap(yw),3.4-.4*j,.6,loop); X=np.c_[np.cos(yl),0*yl,-np.sin(yl)]; 
        if j==0: X=un(chestR.apply([1,0,0])*.7+X*.3)
        B=np.c_[-np.sin(yl),0*yl,-np.cos(yl)]; d=B*np.sin(th)[:,None]+np.array([0,-1.,0])*np.cos(th)[:,None]; r=frame(-d,X); q[b]=prev.inv()*r; W[b]=(par[0]+par[1].apply(OFF[b]),r); par=W[b]; prev=r; p=p+d*seg[j]
    for b in('skirtF','skirtB','skirtL','skirtR'): W[b]=(hipP+hipR.apply(OFF[b]),hipR*q[b])
    # ---- checks against the real surface
    lowest=np.full(n,9.); who=['']*n
    for b,V in HULL.items():
        t,r=W[b] if b in W else (None,None)
        if t is None: continue
        y=np.min([(r.apply(p)+t)[:,1] for p in V],0)
        for i in np.nonzero(y<lowest)[0]: lowest[i]=y[i]; who[i]=b
    blade_low=np.min([(W['gripR']+wq.apply([0,a,0]))[:,1] for a in(-2.6,13.8)],0)-.5; lift=np.zeros(n)
    if bodyfix: lift=np.maximum(0,-lowest); under=[who[i] for i in(int(n*.36),int(n*.6),n-1)]; print(name,'resting on',under,'lift',np.round(lift[[int(n*.36),int(n*.6),-1]],2)); lift=np.maximum(lift,np.convolve(np.pad(lift,3,mode='edge'),np.ones(7)/7,'valid')); lowest=lowest+lift
    i=int(lowest.argmin()); rep=dict(sec=round(n/FPS,2),legs_too_short=round(float(short),2),deepest=(round(float(lowest.min()),2),who[i],round(i/n,2)),highest_low=round(float(lowest.max()),2),hip_updown=round(float(np.ptp(hipP[:,1])),2),hip_side=round(float(np.ptp(hipP[:,0])),2))
    rep['sword_low']=(round(float((blade_low+lift).min()),2),round(int((blade_low+lift).argmin())/n,2))
    if contact is not None:
        slide=[]
        for s in 'LR':
            w,r=W['foot'+s]; on=contact[s]; H=r.apply([0,-SOLE,HEEL])+w; Tt=r.apply([0,-SOLE,TOE])+w; p=np.where((H[:,1]<Tt[:,1])[:,None],H,Tt); same=(H[:,1]<Tt[:,1]); d=(np.roll(p,-1,0)-p)*FPS+[0,0,v]; ok=on&np.roll(on,-1)&(same==np.roll(same,-1)); 
            if not loop: ok[-1]=False
            slide.append(round(float(np.linalg.norm(d[ok][:,[0,2]],axis=1).max()) if ok.any() else 0,2)); 
        rep['foot_slide']=slide; rep['down']=[round(float(contact[s].mean()),2) for s in 'LR']
    report[name]=rep
    R4=lambda a,d=4:np.round(a,d).tolist(); out[name]=dict(fps=FPS,loop=loop,n=n,v=v,body=[R4(np.c_[np.zeros(n),lift,np.zeros(n)]),R4(np.tile([0,0,0,1.],(n,1))),R4(np.ones((n,3)))],pos={k:R4(p,3) for k,p in pos.items()},rot={k:R4(r.as_quat()) for k,r in q.items()})
# ================================================================ walking and running
def gait(name,T,stride,st,width,yawF,H,bob,sway,roll,twist,lean,lift,strike,push,peak,swing,ahead,arm,bladeK,shieldLean=0):
    n=round(T*FPS); T=n/FPS; ph=np.arange(n)/n; v=stride/T; travel=stride*st
    cy,sy=np.cos(np.radians(yawF)),np.sin(np.radians(yawF)); off=lambda p:(lambda r,v:v+np.sin(r)*SOLE-np.cos(r)*v)(np.radians(p),np.where(p<0,HEEL,TOE))*sy
    def stance(u):
        s=u/st; pit=-strike*(1-sm(s/.16))+push*np.clip((s-.60)/.40,0,1)**1.5; z=ahead+travel*.5-travel*s; r=np.radians(pit); piv=np.where(pit<0,HEEL,TOE); y=np.cos(r)*SOLE+np.sin(r)*piv; dz=piv+np.sin(r)*SOLE*1-np.cos(r)*piv; return z+dz*cy,y,pit   # rolls over heel, flat, then toe
    def foot(u):
        u=np.asarray(u)%1; z,y,p=stance(np.minimum(u,st)); w=np.clip((u-st)/(1-st),0,1); e=1e-4; z0,y0,p0=stance(np.array(st)); a=stance(np.array(st-e)); z1,y1,p1=stance(np.array(0.)); b=stance(np.array(e)); D=1-st; vz0=(z0-a[0])/e*D; vy0=(y0-a[1])/e*D; vz1=(b[0]-z1)/e*D; h=lambda p0,m0,p1,m1:p0*(2*w**3-3*w*w+1)+m0*(w**3-2*w*w+w)+p1*(-2*w**3+3*w*w)+m1*(w**3-w*w)
        zz=h(z0,vz0,z1,vz1*.8); yy=h(y0,min(vy0,14),y1,-3.)+lift*(np.sin(np.pi*w**.8)**2); pp=keys(w,[(0,p0),(.22,peak),(.62,8),(.88,-strike*1.1),(1,p1)])[:,0]; sw=u>st; return np.where(sw,zz,z),np.where(sw,yy,y),np.where(sw,pp,p),~sw
    footP={};footR={};on={}
    for s,k,o in(('R',-1,0),('L',1,.5)): z,y,p,c=foot(ph-o); mid=np.where(c,0,np.sin(np.pi*np.clip((((ph-o)%1)-st)/(1-st),0,1))); footP[s]=np.c_[k*(width-.25*mid+off(p)*np.where(c,1,1-mid)),y,z]; footR[s]=eul(k*yawF,p,0*p); on[s]=c
    c=lambda f,d:np.cos(2*np.pi*f*(ph-d)); hy=H-bob*(c(2,.07 if name=='walk' else .13)+.22*c(4,.05)); hx=-sway*c(1,.29 if name=='walk' else .2); hz=.18*c(2,.42)
    hipR=eul(twist*c(1,.0),lean*.45+1.2*c(2,.10),-roll*c(1,.22)); chestR=eul(-twist*.85*c(1,.05),lean+2.0*c(2,.14),roll*.75*c(1,.27)); headR=eul(-twist*.15*c(1,.1),lean*.35-1.0*c(2,.20),roll*.25*c(1,.3))
    vy=spring(hy,2.6,.45,True)-hy; sR=c(1,.06); g=np.c_[GR0[0]-.35+.2*sR,GR0[1]+.6-.8*vy*0+vy*.9+.35*np.abs(sR),GR0[2]+arm[0]-swing*sR]; gl=np.c_[GL0[0]+arm[2]*0+.3+.2*sR,GL0[1]+1.3+vy*.7,GL0[2]+arm[1]+swing*.45*sR]
    solve(name,n,True,np.c_[hx,hy,hz],hipR,chestR,headR,footP,footR,g,gl,np.array(bladeK)+np.c_[0*ph,.10*sR+.12*vy,0*ph],(.2,.9,.3),PICTURE*eul(0,shieldLean+2*c(2,.2),0),v=v,contact=on)
gait('walk',1.12,15.6,.62,2.15,9,15.28,.40,.95,3.6,8,5,1.0,17,34,46,1.9,.35,(-.4,.5,0),(-.12,-.30,.95))
gait('run',.63,30.,.35,1.7,5,13.95,.70,.5,3.0,12,19,2.9,10,52,78,3.3,1.0,(-.2,1.2,0),(-.18,.12,.95),-4)
# ================================================================ standing
def idle_at(t,T=5.2):
    w=2*np.pi*t/T; b=np.sin(2*w-.4); sh=np.sin(w); one=np.ones_like(t)
    return dict(hipP=np.c_[-.55+.42*sh,15.42-.09*np.cos(2*w)-.09*sh,-.1+.10*np.cos(w)],hip=(4+1.2*sh,1.5*one,-2.2+1.1*sh),chest=(-3-1.5*np.sin(w-.5),3.0-1.3*b,1.6-1.0*np.sin(w-.4)),head=(4*np.sin(w-.9)-1,2+.9*np.sin(2*w-1.2),.6*sh),gR=np.c_[GR0[0]*one,GR0[1]+.12*b,GR0[2]+.10*sh],gL=np.c_[GL0[0]*one,GL0[1]+.7+.15*np.sin(2*w-.8),GL0[2]+.4*one])
FL0,FR0=np.array([3.0,SOLE,1.3]),np.array([-2.9,SOLE,-1.0]); YL0,YR0=22,-28; plant=lambda n:({'L':np.tile(FL0,(n,1)),'R':np.tile(FR0,(n,1))},{'L':eul(np.full(n,YL0),0,0),'R':eul(np.full(n,YR0),0,0)})
n=round(5.2*FPS); t=np.arange(n)/FPS; d=idle_at(t); P,R=plant(n); on={s:np.ones(n,bool) for s in 'LR'}
solve('idle',n,True,d['hipP'],eul(*d['hip']),eul(*d['chest']),eul(*d['head']),P,R,d['gR'],d['gL'],BL0,ED0,PICTURE,contact=on)
i0=idle_at(np.zeros(1)); ihip=i0['hipP'][0]; iH,iC,iD=[tuple(float(x[0]) for x in i0[k]) for k in('hip','chest','head')]; iR,iL=i0['gR'][0],i0['gL'][0]
def ground(a,yaw,piv): y=np.radians(yaw); return np.asarray(a,float)*[1,0,1]+np.array([np.sin(y),0,np.cos(y)])*piv
def step(t,a,b,t0,t1,h,y0,y1,land=-10):
    """one foot leaves the floor at t0 and is planted again by t1 (heel first when land<0); the roll onto the sole takes .07 s more"""
    u=np.clip((t-t0)/(t1-t0),0,1); s=sm(u); pit=keys(u,[(0,0),(.25,20),(.6,4),(1,land)])[:,0]; yaw=y0+(y1-y0)*s; e,qe=pivot(ground(b,y1,HEEL if land<0 else TOE),HEEL if land<0 else TOE,float(land),float(y1)); p=np.outer(1-s,a)+np.outer(s,e); p[:,1]+=h*np.sin(np.pi*u)**1.5+1.2*np.sin(np.radians(np.maximum(pit,0)))*(1-u)*2
    w=sm((t-t1)/.07); p2,_=pivot(ground(b,y1,HEEL if land<0 else TOE),HEEL if land<0 else TOE,land*(1-w),np.full(len(t),float(y1))); p=np.where((t>t1)[:,None],p2,p); pit=np.where(t>t1,land*(1-w),pit); return p,yaw,pit,(u<=0)|(u>=1)
def heel(t,ks,base,yaw,yaw0=None):
    """raise the heel (or the toes, when negative) while the other end stays exactly where it is"""
    pit=keys(t,ks)[:,0]; y=yaw if np.ndim(yaw) else np.full(len(t),float(yaw)); y0=yaw0 if yaw0 is not None else y[0]; up=pit>=0; p=np.where(up[:,None],pivot(ground(base,y0,TOE),TOE,pit,y)[0],pivot(ground(base,y0,HEEL),HEEL,pit,y)[0]); return p,pit
def sword(t,bl,ed):
    """turn the blade smoothly between key poses; its two edges are alike, so use whichever way round needs the least turning"""
    ed=dict(ed); T=[k for k,_ in bl]; et=sorted(ed); E=[np.array([np.interp(k,et,[ed[x][i] for x in et]) for i in range(3)]) for k in T]; F=[frame(np.array([b],float),np.array([e]))[0] for (_,b),e in zip(bl,E)]; flip=Q.from_euler('y',180,degrees=True); best=None
    for m in range(2**(len(T)-2)):
        q=[f*flip if 0<i<len(T)-1 and m>>(i-1)&1 else f for i,f in enumerate(F)]; c=sum((q[i].inv()*q[i+1]).magnitude()**2/(T[i+1]-T[i]) for i in range(len(T)-1))
        if best is None or c<best[0]: best=(c,q)
    q=qkeys(t,list(zip(T,best[1]))); return q.apply([0,1,0]),q.apply([1,0,0])
def shot(name,T,hipP,hip,chest,head,feet,gR,gL,bl,ed,sh=None,**k):
    n=round(T*FPS)+1; t=np.arange(n)/FPS; e=lambda ks:eul(*spring(keys(t,ks),9,.8).T) ; P,Rr,on=feet(t); solve(name,n,False,keys(t,hipP),e(hip),e(chest),e(head),P,Rr,spring(keys(t,gR),11,.8),spring(keys(t,gL),7,.7),*sword(t,bl,ed),PICTURE if sh is None else PICTURE*eul(*keys(t,sh).T),contact=on,**k)
# ---------------------------------------------------------------- swing 1: step in with the left foot, cut down across the body
def fA(t):
    a,ya,pa,ca=step(t,FL0,np.array([2.9,SOLE,5.2]),.12,.31,1.5,YL0,12,-14); b,yb,pb,cb=step(t,np.array([2.9,SOLE,5.2]),FL0,.78,1.02,1.0,12,YL0); u=t>.6; L=np.where(u[:,None],b,a); yl=np.where(u,yb,ya); pl=np.where(u,pb,pa); y=keys(t,[(0,YR0),(.22,YR0),(.46,-4),(.72,-6),(1.0,YR0),(1.2,YR0)])[:,0]; r,p=heel(t,[(0,0),(.26,0),(.44,30),(.66,24),(.92,0),(1.2,0)],FR0,y,YR0); return {'L':L,'R':r},{'L':eul(yl,pl,0),'R':eul(y,p,0)},{'L':np.where(u,cb,ca),'R':np.ones(len(t),bool)}
shot('attack',1.2,[(0,ihip),(.18,(-1.25,14.55,-1.0)),(.33,(.3,14.35,1.5)),(.44,(.95,13.75,2.6)),(.70,(.85,14.0,2.5)),(1.0,(-.3,14.8,.4)),(1.2,ihip)],
 [(0,iH),(.18,(-20,0,-3)),(.34,(12,4,2)),(.46,(24,7,4)),(.70,(20,6,3)),(1.2,iH)],[(0,iC),(.20,(-46,-7,-5)),(.34,(8,14,3)),(.46,(40,23,7)),(.70,(35,19,6)),(1.2,iC)],[(0,iD),(.20,(-14,-3,0)),(.36,(4,10,0)),(.5,(10,12,1)),(.72,(8,10,0)),(1.2,iD)],
 fA,[(0,iR),(.12,(-3.4,-3.0,.5)),(.22,(-2.6,3.4,-1.6)),(.30,(-1.4,3.2,4.6)),(.37,(1.4,-2.6,8.6)),(.46,(4.2,-7.0,4.9)),(.70,(4.0,-7.2,4.7)),(.95,(-.6,-8.6,3.6)),(1.2,iR)],[(0,iL),(.2,(1.6,-6.6,5.2)),(.42,(3.4,-7.4,1.2)),(.7,(3.0,-7.8,1.6)),(1.2,iL)],
 [(0,BL0),(.12,(.1,.9,.35)),(.22,(-.1,.62,-.78)),(.30,(-.12,.95,.25)),(.37,(.25,.0,.97)),(.46,(.78,-.55,.25)),(.70,(.80,-.52,.25)),(.95,(.55,-.55,.6)),(1.2,BL0)],[(0,ED0),(.22,(.35,.7,.6)),(.37,(.5,-.85,-.1)),(.46,(-.3,-.6,-.7)),(.70,(-.3,-.6,-.7)),(.95,(.2,.8,.4)),(1.2,ED0)],[(0,(0,0,0)),(.4,(14,0,0)),(.7,(12,0,0)),(1.2,(0,0,0))])
# ---------------------------------------------------------------- swing 2: step through with the right foot, backhand
def fB(t):
    q=np.array([-2.7,SOLE,4.7]); a,ya,pa,ca=step(t,FR0,q,.14,.35,1.7,YR0,-10,-14); b,yb,pb,cb=step(t,q,FR0,.82,1.08,1.1,-10,YR0); u=t>.62; l,p=heel(t,[(0,0),(.28,0),(.46,26),(.7,20),(.96,0),(1.25,0)],FL0,YL0); return {'R':np.where(u[:,None],b,a),'L':l},{'R':eul(np.where(u,yb,ya),np.where(u,pb,pa),0),'L':eul(np.full(len(t),YL0),p,0)},{'R':np.where(u,cb,ca),'L':np.ones(len(t),bool)}
shot('attack2',1.25,[(0,ihip),(.20,(1.15,14.45,.2)),(.36,(.1,14.3,1.7)),(.48,(-.75,13.75,2.3)),(.74,(-.7,14.0,2.2)),(1.05,(-.4,14.8,.4)),(1.25,ihip)],
 [(0,iH),(.20,(22,2,3)),(.36,(-6,4,-2)),(.48,(-20,5,-4)),(.74,(-17,5,-3)),(1.25,iH)],[(0,iC),(.21,(42,8,5)),(.36,(-2,13,-2)),(.48,(-40,10,-6)),(.74,(-35,9,-5)),(1.25,iC)],[(0,iD),(.21,(14,4,0)),(.38,(0,8,0)),(.52,(-10,7,-1)),(.76,(-8,6,0)),(1.25,iD)],
 fB,[(0,iR),(.12,(1.6,-6.6,5.6)),(.22,(5.0,-3.2,3.6)),(.31,(3.6,-2.2,7.0)),(.38,(-.6,-2.4,8.8)),(.48,(-5.2,-1.6,5.6)),(.74,(-5.3,-2.4,5.0)),(1.0,(-3.6,-7.6,2.6)),(1.25,iR)],[(0,iL),(.2,(2.0,-7.6,3.0)),(.44,(2.6,-7.6,2.4)),(.74,(2.4,-7.8,2.4)),(1.25,iL)],
 [(0,BL0),(.12,(.8,.1,.6)),(.22,(.70,.42,-.55)),(.31,(.85,.30,.42)),(.38,(.0,.08,1)),(.48,(-.88,.12,.45)),(.74,(-.86,.02,.5)),(1.0,(.1,-.45,.88)),(1.25,BL0)],[(0,ED0),(.22,(.4,.2,.9)),(.38,(-1,.1,0)),(.48,(-.4,.2,-.9)),(.74,(-.4,.2,-.9)),(1.0,(.2,.8,.4)),(1.25,ED0)],[(0,(0,0,0)),(.44,(-12,0,0)),(.74,(-10,0,0)),(1.25,(0,0,0))])
# ---------------------------------------------------------------- taking a hit: knocked onto the back foot, catches himself
def fH(t):
    q=np.array([-3.1,SOLE,-4.4]); a,ya,pa,ca=step(t,FR0,q,.05,.22,.9,YR0,-34,0); b,yb,pb,cb=step(t,q,FR0,.60,.84,.9,-34,YR0); u=t>.4; l,p=heel(t,[(0,0),(.06,0),(.18,-13),(.36,0),(.95,0)],FL0,YL0); return {'R':np.where(u[:,None],b,a),'L':l},{'R':eul(np.where(u,yb,ya),np.where(u,pb,pa),0),'L':eul(np.full(len(t),YL0),p,0)},{'R':np.where(u,cb,ca),'L':np.ones(len(t),bool)}
shot('hit',.95,[(0,ihip),(.10,(-.5,14.6,-1.5)),(.24,(-.9,13.7,-2.5)),(.45,(-.8,14.1,-2.1)),(.95,ihip)],[(0,iH),(.10,(-12,-6,-2)),(.26,(-9,2,-4)),(.95,iH)],[(0,iC),(.08,(-24,-17,-5)),(.26,(-14,9,-3)),(.45,(-9,7,-1)),(.95,iC)],[(0,iD),(.09,(-14,-26,-5)),(.27,(-5,13,0)),(.45,(-3,4,0)),(.95,iD)],
 fH,[(0,iR),(.10,(-4.6,-6.4,3.4)),(.28,(-3.6,-8.0,2.8)),(.95,iR)],[(0,iL),(.10,(2.8,-6.2,4.6)),(.26,(.4,-6.4,5.8)),(.5,(.5,-7.0,5.2)),(.95,iL)],[(0,BL0),(.12,(.2,-.2,.95)),(.95,BL0)],[(0,ED0),(.12,(.2,.9,.2)),(.95,ED0)])
# ---------------------------------------------------------------- jump: load the legs, push off the toes, fly, land and absorb
def jump():
    T0,TA=.40,.56; T=1.62; n=round(T*FPS)+1; t=np.arange(n)/FPS; TL=T0+TA; v0=GRAV*TA/2; H0=15.55
    down=lambda t:CubicSpline([0,.24,T0],[ihip[1],12.5,H0],bc_type=((1,0),(1,v0)))(t); land=CubicSpline([TL,TL+.115,TL+.24,T],[H0,12.35,12.9,ihip[1]],bc_type=((1,-v0),(1,0)))
    fly=(t>T0)&(t<TL); y=np.where(t<=T0,down(t),np.where(fly,H0+v0*(t-T0)-GRAV/2*(t-T0)**2,land(np.maximum(t,TL)))); a=np.clip((t-T0)/TA,0,1); hz=keys(t,[(0,ihip[2]),(.24,-.7),(T0,.5),(TL,.2),(TL+.12,-.5),(T,ihip[2])])[:,0]; hx=keys(t,[(0,ihip[0]),(.24,0),(TL+.2,0),(T,ihip[0])])[:,0]
    P={};R={};on={}
    for s,b,yw,k in(('L',FL0,YL0,1),('R',FR0,YR0,-1)):
        g,p=heel(t,[(0,0),(.27,0),(T0,42),(T0+.01,42),(T,42)],b,yw); pit=np.where(t<=T0,p,keys(a,[(0,42),(.35,36),(.8,14),(1,16)])[:,0]); g2,p2=heel(t,[(0,16),(TL,16),(TL+.055,0),(T,0)],b,yw); air=fly; drop=keys(a,[(0,H0-g[t<=T0][-1,1]),(.45,11.4-(.7 if k>0 else 0)),(1,H0-g2[t>=TL][0,1])])[:,0]; m=sm(a); pa=np.c_[g[:,0]*0+b[0]+(g[t<=T0][-1,0]-b[0])*(1-m)+(g2[t>=TL][0,0]-b[0])*m,y-drop,g[t<=T0][-1,2]*(1-m)+g2[t>=TL][0,2]*m+k*.9*np.sin(np.pi*a)]
        P[s]=np.where((t<=T0)[:,None],g,np.where(air[:,None],pa,g2)); R[s]=eul(np.full(n,yw),np.where(t<TL,pit,p2),0); on[s]=~air
    e=lambda ks:eul(*spring(keys(t,ks),9,.8).T); z=(0,0,0)
    solve('jump',n,False,np.c_[hx,y,hz],e([(0,iH),(.24,(0,14,0)),(T0,(0,3,0)),(.68,(3,7,0)),(TL,(0,4,0)),(TL+.13,(0,14,0)),(T,iH)]),e([(0,iC),(.24,(0,29,0)),(T0,(0,3,0)),(.68,(2,10,0)),(TL,(0,8,0)),(TL+.14,(0,29,0)),(1.3,(-1,9,0)),(T,iC)]),e([(0,iD),(.24,(0,4,0)),(T0,(0,-8,0)),(.7,(0,4,0)),(TL,(0,10,0)),(TL+.15,(0,10,0)),(T,iD)]),P,R,
     spring(keys(t,[(0,iR),(.24,(-3.4,-7.6,-2.2)),(T0,(-3.4,-6.4,4.6)),(.62,(-4.8,-4.6,4.6)),(TL,(-4.8,-5.0,4.4)),(TL+.14,(-3.8,-8.6,3.0)),(T,iR)]),9,.8),spring(keys(t,[(0,iL),(.24,(1.6,-8.6,1.6)),(T0,(1.8,-5.6,5.6)),(.62,(2.6,-5.2,5.4)),(TL,(2.8,-5.0,5.0)),(TL+.14,(1.4,-8.2,4.2)),(T,iL)]),7,.7),*sword(t,[(0,BL0),(.24,(-.2,-.35,.9)),(T0,(-.3,.2,.93)),(.65,(-.45,.45,.77)),(TL,(-.4,.35,.85)),(TL+.16,(-.2,-.1,.97)),(T,BL0)],[(0,ED0),(.24,(.2,.9,.3)),(1.3,(.2,.9,.3)),(T,ED0)]),PICTURE,contact=on)
jump()
# ---------------------------------------------------------------- fall: hit, knees give way, kneel, topple onto the shield
def fall():
    T=2.3; n=round(T*FPS)+1; t=np.arange(n)/FPS; P={};R={}
    for s,b,yw,k in(('L',FL0,YL0,1),('R',FR0,YR0,-1)):
        p=keys(t,[(0,b),(.34,b),(.62,(k*2.7,2.6,-1.7 if k<0 else -.6)),(.78,(k*2.6,3.5,-3.6)),(1.12,(k*2.6,3.5,-3.6)),(1.55,(k*2.9,3.0,-4.6)),(1.75,(k*3.0,1.6,-5.2)),(T,(k*3.0,1.5,-5.2))]); P[s]=p; R[s]=eul(keys(t,[(0,yw),(.4,yw),(.75,yw*.3),(T,yw*.5)])[:,0],keys(t,[(0,0),(.34,0),(.6,40),(.78,72),(1.12,72),(1.32,95),(1.6,136),(T,138)])[:,0],0)
    e=lambda ks,f=8:eul(*spring(keys(t,ks),f,.75).T)
    solve('death',n,False,keys(t,[(0,ihip),(.12,(-.4,14.5,-1.2)),(.34,(-.2,13.9,-.8)),(.60,(0,10.6,-.3)),(.76,(.1,9.0,.0)),(.86,(.1,9.35,.1)),(1.05,(.1,9.15,.5)),(1.30,(.3,8.0,3.6)),(1.52,(.5,4.2,8.0)),(1.62,(.5,4.45,8.4)),(1.8,(.5,4.1,8.5)),(T,(.5,4.1,8.5))]),
     e([(0,iH),(.12,(-10,-6,0)),(.4,(-4,4,-2)),(.78,(0,6,0)),(1.05,(2,12,0)),(1.30,(4,42,2)),(1.54,(6,86,2)),(T,(6,86,2))],10),e([(0,iC),(.10,(-18,-17,-4)),(.4,(-6,12,-3)),(.80,(0,26,0)),(.95,(0,17,0)),(1.08,(3,24,1)),(1.32,(8,60,4)),(1.54,(10,90,3)),(T,(10,90,3))],10),e([(0,iD),(.10,(-10,-26,0)),(.35,(-4,14,0)),(.82,(0,44,0)),(1.05,(4,34,2)),(1.32,(12,58,4)),(1.56,(26,80,6)),(T,(28,82,6))]),P,R,
     spring(keys(t,[(0,iR),(.12,(-4.8,-6.0,3.2)),(.5,(-3.4,-9.0,2.0)),(.85,(-2.6,-9.4,2.4)),(1.1,(-3.4,-8.6,3.6)),(1.5,(-8.2,-2.2,2.4)),(T,(-8.6,-1.8,1.6))]),7,.7),spring(keys(t,[(0,iL),(.12,(2.8,-6.2,4.6)),(.5,(1.2,-9.0,2.6)),(.85,(1.0,-9.2,3.0)),(1.1,(2.6,-7.2,5.0)),(1.45,(7.4,-1.0,2.6)),(T,(7.8,-.6,1.4))]),7,.7),
     *sword(t,[(0,BL0),(.12,(.2,-.2,.95)),(.45,(-.3,.05,.95)),(.62,(-.4,.30,.87)),(.9,(-.45,.36,.82)),(1.1,(-.55,.42,.72)),(1.5,(-.75,.62,.05)),(T,(-.75,.64,.0))],[(0,ED0),(.12,(.2,.9,.2)),(1.1,(.3,.8,.2)),(1.5,(.6,.7,.1)),(T,(.6,.7,.1))]),PICTURE*eul(*keys(t,[(0,(0,0,0)),(1.0,(0,0,0)),(1.45,(-50,0,0)),(T,(-50,0,0))]).T),kneeOut=.25,bodyfix=True)
fall()
if __name__=='__main__':
    for k,v in report.items(): print(k,v)
    json.dump(dict(offsets=json.load(open('out/anims.json'))['offsets'],clips=out),open('out/anims_new.json','w'),separators=(',',':'))
