"""Joints in sheet units (x char-left, y back, z up from the ground) and the pose the character stands in on the sheet."""
import numpy as np
def rot(ax,d):
    c,s=np.cos(np.radians(d)),np.sin(np.radians(d)); return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])
ARM,FORE,THIGH,SHIN,ANK=4.7,4.6,5.3,7.7,6.2
HEAD=np.array([0,-.95,21.7])     # where the finished head's own origin (beard tip) sits
J={}   # bone -> (parent, world pivot in sheet pose, world rotation in sheet pose)
E=np.eye(3)
def add(n,p,pos,R=E): J[n]=(p,np.array(pos,float),R)
add('hips',None,(0,0,16)); add('torso','hips',(0,0,17)); add('head','torso',(0,-.2,26)); add('beard','head',(0,-1.9,25.6))
for n,x0 in(('F',0),('B',0),('L',0),('R',0)): add('skirt'+n,'hips',(0,0,15))
for s,k in(('R',-1),('L',1)):
    Ra=rot('y',-k*14.5)@rot('x',0); sh=np.array([k*3.95,.1,23.3]); add('arm'+s,'torso',sh,Ra); add('pad'+s,'torso',sh,Ra)
    el=sh+Ra@[0,0,-ARM]; Rf=rot('y',-k*13)@rot('x',16.5*-1); add('fore'+s,'arm'+s,el,Rf)
    hp=np.array([k*2.45,-.1,13]); Rt=rot('y',-k*9)@rot('x',-2); add('thigh'+s,'hips',hp,Rt); kn=hp+Rt@[0,0,-THIGH]
    Rs=rot('y',-k*2.5)@rot('x',2.5); add('shin'+s,'thigh'+s,kn,Rs); add('foot'+s,'shin'+s,kn+Rs@[0,0,-ANK],rot('z',k*13))
for i in range(5): add('cape'+(str(i) if i else ''),'torso' if i==0 else 'cape'+(str(i-1) if i>1 else ''),(0,2.5+.28*i,24-3.6*i))
add('shield','foreL',(7.15,-2.35,15.7),rot('z',50)); add('weapon','foreR',(-6.1,-2.0,13.4),E)
W=lambda bone,p: J[bone][1]+np.asarray(p)@J[bone][2].T
