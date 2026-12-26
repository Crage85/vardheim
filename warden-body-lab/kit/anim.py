"""Game moves (out/moves.json) -> poses for every joint of this body, plus follow-through for cloth, fur, beard, plates and feet. -> out/anims.json"""
import json,numpy as np
from scipy.spatial.transform import Rotation as Q
from rig import J
K=.0588; mv=json.load(open('out/moves.json')); NM=mv['names']; T=np.array([[1,0,0],[0,0,1],[0,-1,0]],float); P0=lambda b:T@J[b][1]
def smoothcirc(a,k,loop):
    """follow with delay k frames"""
    out=np.array(a,float); y=out[0]*1.
    for _ in range(3 if loop else 1):
        for i in range(len(a)): y=y+(a[i]-y)/k; out[i]=y
    return out
rx=lambda a:Q.from_rotvec(np.outer(np.atleast_1d(a),[1,0,0])); rz=lambda a:Q.from_rotvec(np.outer(np.atleast_1d(a),[0,0,1]))
OFF={b:T@(J[p][2].T@(t-J[p][1])) if p else T@t for b,(p,t,R) in J.items()}; OFF['foreL']=OFF['foreR']=np.array([0,-4.7,0]); OFF['shinL']=OFF['shinR']=np.array([0,-5.3,0]); OFF['footL']=OFF['footR']=np.array([0,-6.2,0])
YAW=Q.from_euler('y',90,degrees=True); shield=None; ground=None; out={}
from scipy.spatial import ConvexHull
from sculpt import grids
_d=np.load('out/A.npz'); HULL={}
for _n,_g in grids.items():
    if _n!='sword': HULL.setdefault(_g.bone,[]).append(_d[_n+'_v'])
HULL={b:(lambda P:P[ConvexHull(P).vertices])(np.concatenate(v)) for b,v in HULL.items()}
order=['idle']+[k for k in mv['clips'] if k!='idle']
for name in order:
    c=mv['clips'][name]; F=c['frames']; n=len(F); loop=c['loop']; g={b:np.array([f[i] for f in F]) for i,b in enumerate(NM)}; S=np.array([f[-1] for f in F]); q={b:Q.from_quat(g[b][:,3:]) for b in NM}
    R={b:q[b] for b in('hips','torso','head','armL','foreL','armR','foreR','thighL','shinL','thighR','shinR')}; pos={'hips':g['hips'][:,:3]/K,'weapon':g['weapon'][:,:3]/K}
    ang=lambda b:q[b].as_euler('XYZ')[:,0]
    for s,k in(('L',1),('R',-1)):
        R['pad'+s]=Q.from_rotvec(R['arm'+s].as_rotvec()*.55); hipx=ang('hips'); foot=-(ang('thigh'+s)+ang('shin'+s)+hipx); down=np.clip(1.15-np.abs(foot),.25,1) ; R['foot'+s]=rx(np.clip(foot*down,-.6,.6))*Q.from_euler('y',k*13,degrees=True)
        R['skirt'+s]=rx(smoothcirc(ang('thigh'+s)*.62,1.6,loop))*rz(k*(.02+.10*np.abs(ang('thigh'+s))))
    a,b=ang('thighL'),ang('thighR'); R['skirtF']=rx(smoothcirc(np.minimum(np.minimum(a,b),0)*.86,1.5,loop)); R['skirtB']=rx(smoothcirc(np.maximum(np.maximum(a,b),0)*.8+.02,1.5,loop))
    hd=ang('head')+0*ang('torso'); tl=ang('torso'); R['beard']=rx(smoothcirc(-np.clip(hd,0,1)*.85-np.clip(-hd,0,1)*-.35-.10,2,loop))
    cp=ang('cape'); cp=smoothcirc(np.clip(cp,-.1,1.15),2,loop)+np.clip(-tl,0,.6)*.6; w=[.34,.24,.18,.14,.10]; tt=np.arange(n)/n*2*np.pi if loop else np.arange(n)/30*6
    amp=np.clip(cp,0,.6)*.22
    for i in range(5): d=smoothcirc(cp,1+i*1.6,loop); R['cape'+(str(i) if i else '')]=rx(d*w[i]*1.25+amp*np.sin(tt*(2 if loop and name!='idle' else 1)-i*.95)*(i>0))*rz(-q['torso'].as_euler('XYZ')[:,1]*.12)
    if name=='death':   # face down: arm and shield lie out to the side instead of reaching through the floor
        u=np.clip((np.arange(n)/n-.22)/.26,0,1); u=u*u*(3-2*u); mix=lambda A,B:A*Q.from_rotvec((A.inv()*B).as_rotvec()*u[:,None])
        R['armL']=mix(R['armL'],Q.from_rotvec([0,0,1.25])*Q.from_rotvec([.12,0,0])); R['foreL']=mix(R['foreL'],Q.from_rotvec([0,0,.45])); R['padL']=mix(R['padL'],Q.from_rotvec([0,0,.7]))
        for b in('footL','footR'): R[b]=mix(R[b],Q.from_rotvec([.6,0,0]))
    R['weapon']=q['weapon']*YAW
    # world transforms, to seat the shield once and find the ground
    W={}
    def world(b):
        if b in W: return W[b]
        p=J[b][0]; off=pos.get(b,np.tile(OFF[b],(n,1))) if b in OFF else pos[b]
        if b=='weapon': p='torso'
        if p is None: W[b]=(off,R[b]); return W[b]
        tp,Rp=world(p); W[b]=(tp+Rp.apply(off),Rp*R[b]); return W[b]
    if shield is None:
        t,r=world('foreL'); tgt=Q.from_matrix(T@J['shield'][2]@T.T); hand=t[0]+r[0].apply([0,-3.9,0]); nrm=tgt.apply([0,0,1]); want=hand+nrm*2.3+np.array([.2,.2,0]); shield=(r[0].inv().apply(want-t[0]),(r[0].inv()*tgt))
        ground=min((world('foot'+s)[0]+world('foot'+s)[1].apply([0,-1.5,0]))[:,1].min() for s in 'LR'); print('shield seat',shield[0].round(2),'ground',round(ground,2))
    # shield: keep it mostly upright in front of the arm instead of tipping flat when the arm lifts
    tF,rF=world('foreL'); _,rT=world('torso'); stiff=rF*shield[1]; 
    if name=='idle': HOLD=(rT[0].inv()*stiff[0])
    keep=rT*HOLD; dlt=(stiff.inv()*keep).as_rotvec(); mag=np.linalg.norm(dlt,axis=1,keepdims=True); R['shield']=rF.inv()*(stiff*Q.from_rotvec(dlt*np.clip(.72*np.minimum(1,mag/.35+.3),0,.8)))
    if name=='death': flat=stiff*Q.from_rotvec(dlt*.72); R['shield']=rF.inv()*(flat*Q.from_rotvec((flat.inv()*rT).as_rotvec()*u[:,None]))
    low=min((world('foot'+s)[0]+world('foot'+s)[1].apply(v))[:,1].min() for s in 'LR' for v in([0,-1.5,3.2],[0,-1.5,-1.3]))-ground
    # carry the shield in front of the fist, however the arm is turned
    hd0=np.array([0,-3.9,0]); d0=shield[1].inv().apply(shield[0]-hd0); nl=R['shield'].apply([0,0,1]); tips=np.array([[x,y,z] for x in(-1,1) for y in(-6.7,0) for z in(-1.2,1.2)]); reach=np.max([nl@(t-hd0) for t in tips],0)+.55
    dd=np.tile(d0,(n,1)); lim=max(d0[2],float(reach[0])) if name=='idle' else d0[2]; dd[:,2]=np.maximum(d0[2],reach); pos['shield']=hd0+R['shield'].apply(dd)
    bp=g['body'][:,:3]/K; bp[:,1]-=ground
    if name=='death':
        W.pop('shield',None); qb=Q.from_quat(g['body'][:,3:]); low_=np.full(n,1e9); who=np.array(['']*n,dtype=object)
        for b,V in HULL.items():
            tp,Rp=world(b); y=np.min([qb.apply(S*(Rp.apply(v)+tp))[:,1] for v in V],0); k=y<low_; low_[k]=y[k]; who[k]=b
        lift=-(low_+bp[:,1]); lift=np.where(np.arange(n)/n>.45,lift,np.maximum(lift,0)); bp[:,1]+=np.r_[lift[:1],np.maximum(lift[1:-1],(lift[:-2]+lift[1:-1]+lift[2:])/3),lift[-1:]]; print('death: lowest point before',(-lift).round(1)[::9],'after',(low_+bp[:,1]).round(1)[::9],'which',who[::9])
    if name!='death':
        fl=np.min([(world('foot'+s)[0]+world('foot'+s)[1].apply(v))[:,1]*S[:,1] for s in 'LR' for v in([0,-1.5,3.2],[0,-1.5,-1.3])],0)+bp[:,1]*1; bp[:,1]+=np.maximum(0,-fl)
    rec=dict(fps=c['fps'],loop=loop,n=n,body=[np.round(bp,3).tolist(),np.round(g['body'][:,3:],4).tolist(),np.round(S,4).tolist()],pos={k:np.round(v,3).tolist() for k,v in pos.items()},rot={k:np.round((v if v.as_quat().ndim>1 and len(v.as_quat())==n else Q.from_quat(np.tile(v.as_quat(),(n,1)))).as_quat(),4).tolist() for k,v in R.items()}); out[name]=rec; print(name,n,'lowest foot vs ground',round(float(low),2))
off={k:np.round(v,4).tolist() for k,v in OFF.items()}; off['shield']=np.round(shield[0],4).tolist()
json.dump(dict(offsets=off,clips=out),open('out/anims.json','w'),separators=(',',':'))
import os; print(os.path.getsize('out/anims.json')/1e3,'kB')
