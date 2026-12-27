"""Fits the game's own humanoid moves (moves/game_humanoid.json, recorded from the game) to a character's joints.
Joints the game knows are driven by the recording. Optional ones (pad, skirt, foot, beard, cape1-4, shield) follow by the rules below, when they exist."""
import json,numpy as np
from pathlib import Path
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as Q
from vox import J,grids
T=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)     # sculpt axes -> model axes (x left, y up, z forward)
GAME=['hips','torso','head','armL','foreL','armR','foreR','thighL','shinL','thighR','shinR']; CAPE=['cape','cape1','cape2','cape3','cape4']
parent=lambda b:'torso' if b=='weapon' else J[b][0]
def order():
    done=[]
    def go(b):
        if b in done: return
        p=parent(b)
        if p: go(p)
        done.append(b)
    for b in J: go(b)
    return done
def offsets():
    """where each joint sits on its parent when every joint is unturned (limbs straight down)"""
    return {b:T@(J[J[b][0]][2].T@(t-J[J[b][0]][1])) if p else T@t for b,(p,t,R) in J.items()}
def picture():
    """the pose of the reference picture, as a one-frame clip"""
    rot,pos={},{}
    for b,(_,t,R) in J.items():
        p=parent(b); Rp,tp=(J[p][2],J[p][1]) if p else (np.eye(3),np.zeros(3)); rot[b]=[Q.from_matrix(T@Rp.T@R@T.T).as_quat().tolist()]; pos[b]=[(T@Rp.T@(t-tp)).tolist()]
    return dict(fps=1,loop=False,n=1,body=[[[0,0,0]],[[0,0,0,1]],[[1,1,1]]],pos=pos,rot=rot)
def hulls(skip=('weapon',)):
    H={}
    for g in grids.values():
        if g.bone in skip or not g.m.any(): continue
        i=np.argwhere(g.m>0); c=np.concatenate([i+np.array([a,b,d]) for a in(0,1) for b in(0,1) for d in(0,1)]); H.setdefault(g.bone,[]).append((g.lo+c*g.c)@T.T)
    return {b:(lambda P:P[ConvexHull(P).vertices])(np.concatenate(v)) for b,v in H.items()}
def lag(a,k,loop):
    out=np.array(a,float); y=out[0]*1.
    for _ in range(3 if loop else 1):
        for i in range(len(a)): y=y+(a[i]-y)/k; out[i]=y
    return out
rx=lambda a:Q.from_rotvec(np.outer(np.atleast_1d(a),[1,0,0])); rz=lambda a:Q.from_rotvec(np.outer(np.atleast_1d(a),[0,0,1])); YAW=Q.from_euler('y',90,degrees=True)
REC=dict(unit=.0588,hips=16.,armR=np.array([-3.95,6.3,-.1]),foreR=np.array([0,-4.7,0.]),hand=5.95)   # the body the recording was made on
def humanoid(grip=None):
    """returns the 8 game moves as clips, or {} when the character lacks the game's joints"""
    miss=[b for b in GAME if b not in J]
    if miss: print('No game moves: joints missing',miss); return {}
    mv=json.load(open(Path(__file__).parent/'moves'/'game_humanoid.json')); NM=mv['names']; OFF=offsets(); HULL=hulls(); WPN=hulls(()).get('weapon'); leg=OFF['hips'][1]/REC['hips']; hand=grip or (abs(OFF['weapon'][1]) if 'weapon' in J else abs(OFF['foreR'][1])*1.25); kh=hand/REC['hand']; out={}; seat=HOLD=ground=None
    for name in ['idle']+[k for k in mv['clips'] if k!='idle']:
        c=mv['clips'][name]; F=c['frames']; n=len(F); loop=c['loop']; g={b:np.array([f[i] for f in F]) for i,b in enumerate(NM)}; S=np.array([f[-1] for f in F]); q={b:Q.from_quat(g[b][:,3:]) for b in NM}; R={b:q[b] for b in GAME}; pos={'hips':g['hips'][:,:3]/REC['unit']*leg}; pos['hips'][:,2]+=OFF['hips'][2]; ang=lambda b:q[b].as_euler('XYZ')[:,0]
        if 'weapon' in J:   # same hand position on the forearm as in the recording, on this character's arm
            rs=REC['armR']+q['armR'].apply(REC['foreR']); rf=q['armR']*q['foreR']; loc=rf.inv().apply(g['weapon'][:,:3]/REC['unit']-rs)*kh; pos['weapon']=OFF['armR']+q['armR'].apply(OFF['foreR'])+rf.apply(loc); R['weapon']=q['weapon']*YAW
        a,b=ang('thighL'),ang('thighR'); hipx=ang('hips')
        for s,k in(('L',1),('R',-1)):
            if 'pad'+s in J: R['pad'+s]=Q.from_rotvec(R['arm'+s].as_rotvec()*.55)
            if 'foot'+s in J: f=-(ang('thigh'+s)+ang('shin'+s)+hipx); fr=J['foot'+s][2]; R['foot'+s]=rx(np.clip(f*np.clip(1.15-np.abs(f),.25,1),-.6,.6))*Q.from_euler('y',np.arctan2(fr[1,0],fr[0,0]))
            if 'skirt'+s in J: R['skirt'+s]=rx(lag(ang('thigh'+s)*.62,1.6,loop))*rz(k*(.02+.10*np.abs(ang('thigh'+s))))
        if 'skirtF' in J: R['skirtF']=rx(lag(np.minimum(np.minimum(a,b),0)*.86,1.5,loop))
        if 'skirtB' in J: R['skirtB']=rx(lag(np.maximum(np.maximum(a,b),0)*.8+.02,1.5,loop))
        if 'beard' in J: hd=ang('head'); R['beard']=rx(lag(-np.clip(hd,0,1)*.85-np.clip(-hd,0,1)*-.35-.10,2,loop))
        cp=lag(np.clip(ang('cape'),-.1,1.15),2,loop)+np.clip(-ang('torso'),0,.6)*.6; w=[.34,.24,.18,.14,.10]; tt=np.arange(n)/n*2*np.pi if loop else np.arange(n)/30*6; amp=np.clip(cp,0,.6)*.22
        for i,b in enumerate(CAPE):
            if b in J: R[b]=rx(lag(cp,1+i*1.6,loop)*w[i]*1.25+amp*np.sin(tt*(2 if loop and name!='idle' else 1)-i*.95)*(i>0))*rz(-q['torso'].as_euler('XYZ')[:,1]*.12)
        if name=='death':   # face down: the left arm lies out to the side instead of reaching through the floor
            u=np.clip((np.arange(n)/n-.22)/.26,0,1); u=u*u*(3-2*u); mx=lambda A,B:A*Q.from_rotvec((A.inv()*B).as_rotvec()*u[:,None])
            for b,to in(('armL',Q.from_rotvec([0,0,1.25])*Q.from_rotvec([.12,0,0])),('foreL',Q.from_rotvec([0,0,.45])),('padL',Q.from_rotvec([0,0,.7])),('footL',Q.from_rotvec([.6,0,0])),('footR',Q.from_rotvec([.6,0,0]))):
                if b in R: R[b]=mx(R[b],to)
        for b in J:
            if b not in R and b!='shield': p=parent(b); R[b]=Q.from_quat(np.tile(Q.from_matrix(T@(J[p][2].T@J[b][2] if p else J[b][2])@T.T).as_quat(),(n,1)))
        W={}
        def world(b):
            if b not in W:
                p=parent(b); o=pos.get(b,np.tile(OFF[b],(n,1)))
                if p is None: W[b]=(o,R[b])
                else: tp,Rp=world(p); W[b]=(tp+Rp.apply(o),Rp*R[b])
            return W[b]
        if 'shield' in J:   # carried in front of the fist and kept mostly upright, however the arm turns
            hd0=np.array([0,-3.9*kh,0]); tF,rF=world('foreL'); _,rT=world('torso')
            if seat is None: tgt=Q.from_matrix(T@J['shield'][2]@T.T); nrm=tgt.apply([0,0,1]); seat=(rF[0].inv().apply(tF[0]+rF[0].apply(hd0)+nrm*2.3*kh+np.array([.2,.2,0])*kh-tF[0]),rF[0].inv()*tgt); HOLD=rT[0].inv()*(rF[0]*seat[1])
            stiff=rF*seat[1]; d=(stiff.inv()*(rT*HOLD)).as_rotvec(); mag=np.linalg.norm(d,axis=1,keepdims=True); R['shield']=rF.inv()*(stiff*Q.from_rotvec(d*np.clip(.72*np.minimum(1,mag/.35+.3),0,.8)))
            if name=='death': flat=stiff*Q.from_rotvec(d*.72); R['shield']=rF.inv()*(flat*Q.from_rotvec((flat.inv()*rT).as_rotvec()*u[:,None]))
            d0=seat[1].inv().apply(seat[0]-hd0); nl=R['shield'].apply([0,0,1]); tips=np.array([[x,y,z] for x in(-1,1) for y in(-6.7,0) for z in(-1.2,1.2)])*kh; dd=np.tile(d0,(n,1)); dd[:,2]=np.maximum(d0[2],np.max([nl@(t-hd0) for t in tips],0)+.55*kh); pos['shield']=hd0+R['shield'].apply(dd)
        # stand on the ground
        qb=Q.from_quat(g['body'][:,3:]); lows=lambda b,H:np.min([qb.apply(S*(world(b)[1].apply(v)+world(b)[0]))[:,1] for v in H],0); ez=lambda a,b:(lambda e:e*e*(3-2*e))(np.clip((np.arange(n)/n-a)/(b-a),0,1))
        if name=='death' and 'head' in HULL:   # horns or a tall hat must not prop up the fallen body: tip the head back until it clears
            rest0=min(lows(b,HULL[b])[-1] for b in HULL if b!='head'); q0=R['head']
            for deg in range(0,85,5):
                R['head']=q0*Q.from_rotvec(np.outer(ez(.25,.5),[-np.radians(deg),0,0])); W.pop('head',None)
                if lows('head',HULL['head'])[-1]>rest0-.3: break
            W.clear()
        bp=g['body'][:,:3]/REC['unit']*leg; feet=[b for b in('footL','footR','shinL','shinR') if b in HULL]; low=np.full(n,1e9)
        for b in (HULL if name=='death' else feet): tp,Rp=world(b); low=np.minimum(low,np.min([qb.apply(S*(Rp.apply(v)+tp))[:,1] for v in HULL[b]],0))
        if ground is None: ground=low.min()
        bp[:,1]-=ground; y=low+bp[:,1]; lift=np.maximum(0,-y)
        if name=='death': lift=np.where(np.arange(n)/n>.45,-y,lift); lift=np.r_[lift[:1],np.maximum(lift[1:-1],(lift[:-2]+lift[1:-1]+lift[2:])/3),lift[-1:]]
        bp[:,1]+=lift
        if name=='death' and WPN is not None and (lows('weapon',WPN)+bp[:,1]).min()<-.3:   # a long weapon goes through the floor: lay it down beside the body
            X=np.array([0,1.,0]); far=np.array([-.62,0,.78]); flat=Q.from_matrix(np.stack([X,far,np.cross(X,far)],1)); rt=qb*world('torso')[1]; now=rt*R['weapon']; now=now*Q.from_rotvec((now.inv()*flat).as_rotvec()*ez(.2,.42)[:,None]); R['weapon']=rt.inv()*now; W.clear()
            wl=lows('weapon',WPN)+bp[:,1]; up=np.maximum(0,-wl)-np.maximum(0,wl)*ez(.42,.55); pos['weapon']=pos['weapon']+rt.inv().apply(np.c_[0*up,up,0*up])
        out[name]=dict(fps=c['fps'],loop=loop,n=n,body=[bp.tolist(),g['body'][:,3:].tolist(),S.tolist()],pos={k:v.tolist() for k,v in pos.items()},rot={k:v.as_quat().tolist() for k,v in R.items()})
    return out

def make(n,fps,loop,turn={},shift=None,lean=None,stand=(),lift=0):
    """A move of your own, for bodies the recorded moves do not fit. n frames. Returns one clip.
    turn   joint -> n rows of (x, y, z) degrees added to the picture pose. x>0 swings a hanging limb back, raises a tail, tips an upright body forward.
           y>0 turns toward the character's left. z>0 swings a hanging limb toward the character's left.
    shift  n rows of (left, up, forward) for the whole body, in units.  lean: n rows of degrees for the whole body.
    stand  joints that may carry the weight. Each frame the lowest point of these is put on the floor.  lift: extra height, one number or n of them."""
    P=picture(); OFF=offsets(); q={b:Q.from_euler('xyz',np.broadcast_to(np.asarray(turn.get(b,[0,0,0]),float),(n,3)),degrees=True)*Q.from_quat(P['rot'][b][0]) for b in J}; bad=[b for b in turn if b not in J]
    if bad: raise SystemExit(f'No such joints: {bad}')
    B=Q.from_euler('xyz',np.broadcast_to(np.asarray([0,0,0] if lean is None else lean,float),(n,3)),degrees=True); bp=np.array(np.broadcast_to(np.asarray([0,0,0] if shift is None else shift,float),(n,3))); W={}
    def world(b):
        if b not in W:
            p=parent(b); o=np.tile(P['pos'][b][0],(n,1))
            if p is None: W[b]=(o,q[b])
            else: t,R=world(p); W[b]=(t+R.apply(o),R*q[b])
        return W[b]
    if stand:
        H=hulls(()); low=np.full(n,1e9)
        for b in stand:
            if b in H: t,R=world(b); low=np.minimum(low,np.min([B.apply(R.apply(v)+t)[:,1] for v in H[b]],0))
        bp[:,1]=lift-low
    return dict(fps=fps,loop=loop,n=n,body=[bp.tolist(),B.as_quat().tolist(),np.ones((n,3)).tolist()],pos={b:np.tile(P['pos'][b][0],(n,1)).tolist() for b in J if b=='hips' or parent(b) is None},rot={b:v.as_quat().tolist() for b,v in q.items()})
def wave(n,amp,phase=0,k=1,mid=0):
    """n numbers going smoothly round once (k times) and ending where they began; phase 0..1"""
    return mid+amp*np.sin(2*np.pi*(np.arange(n)/n*k+phase))
def keys(n,*pairs):
    """n numbers eased through (time 0..1, value) pairs"""
    from scipy.interpolate import PchipInterpolator
    t,v=zip(*pairs); return PchipInterpolator(t,v)(np.linspace(0,1,n))
