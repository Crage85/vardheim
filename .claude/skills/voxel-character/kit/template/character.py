"""Example Raider: a small complete humanoid. Replace every number with ones measured from your own pictures.
Units are free. METRES turns them into the game's size. x = the character's LEFT, y = BACK, z = UP."""
from vox import *
NAME='example_raider'; TITLE='Example Raider'
METRES=.0588            # one unit in the game. finished height in metres = height in units * METRES
BUDGET=45000            # most triangles allowed up close: 65000 for the player or a boss, 45000 for an enemy that comes in groups
# VIEWS: for each view (front, side, back): (file in ref/, pixel x of the body's middle, pixel y of the ground, pixels per unit)
# VIEWS=dict(front=('sheet.png',332,1247,32),side=('sheet.png',1400,1252,32),back=('sheet.png',1861,1243,32)); FACES='left'
# HERO='hero.png'       # optional beauty picture shown next to the comparison
TALL=29                 # height of the picture frame in units: a little more than the character
SEPARATE=dict(weapon=['weapon'])    # joints whose pieces become their own mesh, so the game can hide or swap them
material('hide',(104,122,82),'skin')        # name, colour 0..255, kind: metal mail fur leather cloth wood crystal skin plain
# =============================================================== JOINTS where they are in the picture
UPPER,THIGH,SHIN=4.6,5.6,6.4                # upper arm, thigh, knee to ankle
joint('hips',None,(0,0,14)); joint('torso','hips',(0,0,15)); joint('head','torso',(0,-.2,23))
for s,k in(('R',-1),('L',1)):
    joint('arm'+s,'torso',(k*3.6,0,21.2),rot('y',-k*14)); joint('fore'+s,'arm'+s,below('arm'+s,UPPER),rot('y',-k*8)@rot('x',-15))
    joint('thigh'+s,'hips',(k*1.9,0,13.4),rot('y',-k*6)); joint('shin'+s,'thigh'+s,below('thigh'+s,THIGH)); joint('foot'+s,'shin'+s,below('shin'+s,SHIN),rot('z',k*12))
for n in'FB': joint('skirt'+n,'hips',(0,0,14))
joint('weapon','foreR',below('foreR',5.4),J['foreR'][2]@rot('x',95))     # the weapon grows along its own +z
# =============================================================== PIECES. Each hangs on one joint, measured from that joint
g=G('torso','torso',(-4.4,4.4),(-3,3),(-.6,8.2)); x,y,z=g.x,g.y,g.z
a=I(z,[0,3,6,7.6],[2.3,2.8,3.2,1.6]); s=sec(x,y,a,I(z,[0,4,8],[1.8,2.3,1.3]),1.7)      # outline: half width, half depth front, back
g.put((s<0)&(z<8),'hide',.94+.12*g.noise(2,2,2)); g.put((s<.3)&(z>1.2)&(z<5.6)&(AB(x)<2.9),'leather'); g.put((s<.45)&(AB(x*.8+z-3.6)<.36),'belt')
g.fur(sec(x,y,3.7,2.5,2.5)+.4*AB(z-6.6),'fur',.5,3)
g=G('hips','hips',(-3.4,3.4),(-2.8,2.8),(-1.6,1.4)); s=sec(g.x,g.y,2.5,1.9,1.8); g.put((s<0),'cloth'); g.put((s<.35)&(AB(g.z-.6)<.45),'belt'); g.put((s<.6)&(g.y<0)&(AB(g.x)<.5)&(AB(g.z-.6)<.5),'iron')
for n,k in(('F',-1),('B',1)):
    g=G('skirt'+n,'skirt'+n,(-2.4,2.4),(-3,3),(-4.4,.4),3); s=sec(g.x,g.y,2.75-.05*g.z,2.1-.05*g.z); g.put((s<.4)&(s>0)&(k*g.y>.9)&(g.z>-3.8-.7*g.noise(2,99,99)),'tunic')
g=G('head','head',(-2,2),(-2.4,2),(-.6,4.2)); x,y,z=g.x,g.y,g.z; ax=AB(x)
g.put(ball(x,y,z-1.9,1.55,1.65,2.0,3)<1,'hide'); g.put((ax<.3)&(y<-1.3)&(y>-2.2)&(z>1.2)&(z<2.2),'hide',1.1); g.put((AB(ax-.65)<.24)&(AB(z-2.3)<.15)&(y<-1.35)&(y>-1.75),'eye'); g.put((ax<1.2)&(AB(z-2.75)<.2)&(y<-1.2)&(y>-1.9),'hide',.75)
g.put((ball(x,y,z-1.9,1.8,1.9,2.25,3)<1)&(z>2.95),'iron'); g.put((ball(x,y,z-1.9,1.95,2.05,2.4,3)<1)&(AB(z-3.05)<.2),'trim')
g=G('armR','armR',(-1.6,1.6),(-1.6,1.6),(-5,1.4)); s=sec(g.x,g.y,1.12,1.12); g.put((s<0)&(g.z<.9),'hide'); g.put((ball(g.x,g.y,g.z,1.5,1.5,1.35)<1)&(g.z>-.6),'leather')
g=G('foreR','foreR',(-1.6,1.6),(-1.6,1.6),(-6.4,.8)); s=sec(g.x,g.y,.95,.95); g.put((s<0)&(g.z>-4.6),'hide'); g.put((s<.25)&(g.z>-4.2)&(g.z<-1.2),'leather'); g.put((s<.4)&((AB(g.z+1.5)<.2)|(AB(g.z+3.9)<.2)),'belt'); g.put((sec(g.x,g.y,.85,1.05,p=3)<0)&(g.z<-4.5)&(g.z>-6.2),'hide',.9)
g=G('thighR','thighR',(-1.8,1.8),(-1.8,1.8),(-6,1.2)); g.put(sec(g.x,g.y,1.35-.03*AB(g.z),1.4)<0,'cloth')
g=G('shinR','shinR',(-1.8,1.8),(-1.8,1.8),(-6.6,1)); s=sec(g.x,g.y,1.1,1.15); g.put((s<0),'cloth'); g.put((s<.3)&(g.z<-2.2),'boot'); g.fur(s+.35*AB(g.z+2.2),'fur',.5,2)
g=G('footR','footR',(-1.6,1.6),(-3.2,1.8),(-1.8,.8)); g.put((sec(g.x,g.y,1.25,2.8,1.4,2.8)<0)&(g.z<I(g.y,[-2.8,-1,.2],[-.7,.1,.6]))&(g.z>-1.6),'boot'); g.put((sec(g.x,g.y,1.4,3,1.5,2.8)<0)&(g.z<-1.35)&(g.z>-1.65),'leather',.7)
for p in('arm','fore','thigh','shin','foot'): mirror(p+'R',p+'L',p+'L')
g=G('axe','weapon',(-.6,.6),(-3,1.2),(-2.4,8)); g.bar((0,0,-2.2),(0,0,7.4),.3,'wood'); g.put((AB(g.x)<.2)&(g.y<0)&(g.y>-2.6)&(AB(g.z-6)<.7+.38*AB(g.y)),'steel'); g.put((AB(g.x)<.2)&(g.y<=-2.2)&(g.y>-2.7)&(AB(g.z-6)<1.7),'trim')
