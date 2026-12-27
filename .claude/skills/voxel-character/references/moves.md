# Moves

## Human-shaped characters
With the joint names from method.md, `build.py` adds `idle, walk, run, jump, attack, attack2, hit, death`. They were recorded from the game's own code, then fitted: turns are copied, hip height is scaled by leg length, the weapon follows the new hand, optional parts follow by rule, and the feet are put on the floor.

If something looks wrong:
- Weapon floats beside the hand: set `GRIP` to the elbow-to-grip distance.
- Weapon points the wrong way: it must grow along its own +z, with the edge toward -y.
- All recorded moves hold the weapon in the right hand only. A two-handed grip needs moves of its own.
- A long weapon's butt end may cut through the thigh in walk and run. Shorten the part behind the hand.
- In the fall, the kit tips the head back so horns do not prop the body up, and lays a long weapon on the floor. Check it with `film death -90`.
- Very long or short arms, a hunch, or a wide belly: arms may cut into the body. Lean the arms out by giving it moves of its own, or narrow the torso.

To change one recorded move and keep the rest, define `clips()` without setting `MOVES`:

```python
def clips():
    from moves import humanoid; from scipy.spatial.transform import Rotation as Q
    c=humanoid()['idle']                                    # n, fps, loop, body [positions, turns, scales], pos {joint: n rows}, rot {joint: n quaternions x y z w}
    c['rot']['head']=(Q.from_quat(c['rot']['head'])*Q.from_euler('x',12,degrees=True)).as_quat().tolist()     # head held lower
    return dict(idle=c)
```

## Everything else (wolves, spiders, ghosts, trolls on four limbs)
Set `MOVES='own'` and define `clips()` returning named moves. Keep the game's names (`idle, walk, run, attack, hit, death`) so the game session can match them. Only `idle` is required.

```python
MOVES='own'; LONG=34
def clips():
    from moves import make,wave,keys
    import numpy as np
    X=lambda a:np.c_[a,0*a,0*a]                 # degrees about the left-right axis only
    n=30; legs=dict(FL=0,BR=0,FR=.5,BL=.5)      # diagonal pairs trot together
    turn={'leg'+k:X(wave(n,24,p)) for k,p in legs.items()}
    turn|={'low'+k:X(np.maximum(0,wave(n,34,p+.75))) for k,p in legs.items()}
    turn['tail']=X(wave(n,8,k=2,mid=10))
    feet=['low'+k for k in legs]
    return dict(walk=make(n,30,True,turn,stand=feet),
                idle=make(60,30,True,dict(tail=X(wave(60,5)),head=X(wave(60,3,.2))),stand=feet))
```
`make` turns joints away from the picture pose. Its description in `kit/moves.py` gives the directions. `wave` is for loops and always meets its own start. `keys(n,(0,0),(.4,-50),(.55,35),(1,0))` is for one-off moves such as a bite. `stand` names the joints that may touch the floor.

For feet that do not slide, a leg must move backward at a steady speed while it is on the ground, and lift only while it swings forward. Tell the game session the ground speed this gives: distance covered per loop divided by loop time.

## Checking
`look.py <folder> film <move> -90` from the side and `30` from the front. Look for feet through or above the line, joints opening, parts crossing. Then watch it in `view.html` with slow motion.
