"""python check.py <file.glb> <character folder> : loads the finished file the way the game would and tests it"""
import sys
from look import shoot
from moves import GAME
LOOPS=('idle','walk','run')
def check(path,ch,plain=False):
    import vox
    if not hasattr(ch,'_own'): ch._own=set(ch.clips()) if hasattr(ch,'clips') else set()
    clips=['idle','walk','run','jump','attack','attack2','hit','death']; _,info,ans=shoot(path,ev=['measure("idle",3)||measure("picture_pose",1)||(b=>[[b.min.y,b.max.y,0,0]])(box())']+[f'measure({c!r},12)' for c in clips]+[f'G_has({c!r})?steps({c!r}):null'.replace('G_has','pose').replace(f'({c!r})?',f'({c!r},0)?') for c in clips],plain=plain); r=[]
    idle=ans[0]; info['height']=max(a[1] for a in idle); U=ch.METRES; add=lambda n,ok,m:r.append((n,bool(ok),m)); mb=path.stat().st_size/1e6 if hasattr(path,'stat') else 0
    add('Size',info['height']>.2,f"{info['height']:.2f} m tall including horns and the like"); low=min(a[0] for a in idle); add('Feet on the ground',abs(low)<.03,f'lowest point standing is {low*100:.1f} cm')
    miss=[j for j in vox.J if j not in info['joints']]; add('Joints',not miss,f"{len(info['joints'])} joints"+(f', missing {miss}' if miss else '')); g=[j for j in GAME if j not in vox.J]; add("The game's joint names",not g,'all present' if not g else f'missing {g}: the game cannot move this one like a human')
    lim=getattr(ch,'BUDGET',65000); add('Detail',info['tris']<=lim,f"{info['tris']:,.0f} triangles (limit {lim:,}), {info['draws']} draw steps"); top=48 if lim>45000 else 25; add('Paint memory',info['textureMB']<=top,f"{info['textureMB']:.0f} MB on the graphics card (limit {top})"); 
    if not plain: add('Download',mb<=4,f'{mb:.1f} MB')
    for c,m,st in zip(clips,ans[1:9],ans[9:]):
        if not m: continue
        d=min(a[0] for a in m); add(f'Move {c}',d>-.05,f'deepest point {d*100:.1f} cm'+(', below the floor' if d<=-.05 else ''))
        if st and st[0][1]>(60 if c in ch._own else 150): add(f'Move {c} is smooth',False,f'{st[0][0]} turns {st[0][1]} degrees in one step at {st[0][2]} s')
    return r,info
if __name__=='__main__':
    import vox; from pathlib import Path
    ch=vox.load(sys.argv[2]); r,_=check(Path(sys.argv[1]),ch,plain='plain' in Path(sys.argv[1]).parts)
    for n,ok,m in r: print(('  ok   ' if ok else ' CHECK ')+n+': '+m)
