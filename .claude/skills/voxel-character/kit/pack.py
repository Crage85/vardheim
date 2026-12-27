"""python pack.py <character folder>
Builds the near and far versions, shrinks them, checks them, and fills the folder the game session takes from:
<name>.glb, <name>_far.glb, <name>_farther.glb   small files. The game's loader must have the meshopt decoder switched on
plain/                       the same three without that compression, for a loader that has no decoder
view.html                    double-click to look at the character
preview.png, facts.json, HANDOFF.md"""
import sys,json,base64,subprocess,argparse,numpy as np,cv2
from pathlib import Path
a=argparse.ArgumentParser(); a.add_argument('folder'); a.add_argument('--texture',type=int,default=0,help='longest side of the paint picture. Left out, the largest that fits the memory limit'); a=a.parse_args(); KIT=Path(__file__).parent; F=Path(a.folder); W=F/'work'
for ex in([],['--far','2'],['--far','4']):
    if subprocess.run([sys.executable,str(KIT/'build.py'),str(F),*ex]).returncode: sys.exit(1)
import vox,glb,look; ch=vox.load(F); N=ch.NAME; plain=F/'plain'; plain.mkdir(exist_ok=True)
def shrink(src,dst,side):
    """smaller WebP pictures, and drop the picture-pose clip the game has no use for"""
    js,bn=glb.read(src); use={im['bufferView']:im for im in js['images']}; img={}
    for i,im in use.items():
        v=js['bufferViews'][i]; p=cv2.imdecode(np.frombuffer(bn,np.uint8,v['byteLength'],v['byteOffset']),cv2.IMREAD_COLOR); k=min(1,side/max(p.shape[:2])); p=cv2.resize(p,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k<1 else p; img[i]=cv2.imencode('.webp',p,[cv2.IMWRITE_WEBP_QUALITY,88])[1].tobytes(); im['mimeType']='image/webp'
    drop=set(); keep=[]
    for an in js.get('animations',[]):
        if an['name']=='picture_pose': drop|={js['accessors'][s[k]]['bufferView'] for s in an['samplers'] for k in('input','output')}
        else: keep.append(an)
    js['animations']=keep
    if not keep: js.pop('animations')
    out=bytearray()
    for i,v in enumerate(js['bufferViews']):
        d=img.get(i) or bn[v.get('byteOffset',0):v.get('byteOffset',0)+(4 if i in drop else v['byteLength'])]; out.extend(b'\0'*(-len(out)%4)); v['byteOffset']=len(out); v['byteLength']=len(d); out.extend(d)
    for t in js['textures']: t['extensions']={'EXT_texture_webp':{'source':t.pop('source')}}
    for k in('extensionsUsed','extensionsRequired'): js[k]=sorted(set(js.get(k,[]))|{'EXT_texture_webp'})
    if drop:   # the dropped clip's numbers are unreferenced now; point them at nothing
        for x in js['accessors']:
            if x['bufferView'] in drop: x['count']=1; x.update(type='SCALAR',componentType=5126); x.pop('min',None); x.pop('max',None); x.pop('normalized',None)
    import struct; js['buffers']=[dict(byteLength=len(out))]; t=json.dumps(js,separators=(',',':')).encode(); t+=b' '*(-len(t)%4); out.extend(b'\0'*(-len(out)%4)); Path(dst).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(t)+len(out))+struct.pack('<I4s',len(t),b'JSON')+t+struct.pack('<I4s',len(out),b'BIN\0')+bytes(out))
def tool(*c):
    r=subprocess.run(['node',str(KIT/'node_modules'/'@gltf-transform'/'cli'/'bin'/'cli.js'),*map(str,c)],capture_output=True,text=True,encoding='utf8',errors='replace')
    if r.returncode: sys.exit('gltf-transform failed:\n'+(r.stderr or r.stdout)[-800:])
if not a.texture:
    js,bn=glb.read(W/'model.glb'); vw=[js['bufferViews'][i['bufferView']] for i in js['images']]; sz=[cv2.imdecode(np.frombuffer(bn,np.uint8,v['byteLength'],v['byteOffset']),cv2.IMREAD_COLOR).shape[:2] for v in vw]; want=32 if getattr(ch,'BUDGET',65000)>45000 else 24
    a.texture=next((s for s in(2048,1792,1536,1280,1024) if sum(h*w*min(1,s/max(h,w))**2*16/3 for h,w in sz)/1e6<=want),1024); print('Paint picture:',a.texture,'pixels on its longest side')
facts=dict(name=N,title=ch.TITLE,files={})
for src,nm,side in(('model.glb',N,a.texture),('model_far2.glb',N+'_far',a.texture//2),('model_far4.glb',N+'_farther',a.texture//4)):
    t=W/('small_'+nm+'.glb'); shrink(W/src,t,side); tool('prune',t,t,'--keep-leaves','true','--keep-attributes','true'); tool('quantize',t,plain/(nm+'.glb')); tool('meshopt',t,F/(nm+'.glb'),'--level','medium')
from check import check
rows,info=check(F/(N+'.glb'),ch); r2,far=check(F/(N+'_far.glb'),ch); r3,_=check(plain/(N+'.glb'),ch,plain=True); r4,_=check(plain/(N+'_far.glb'),ch,plain=True); r5,farther=check(F/(N+'_farther.glb'),ch); r6,_=check(plain/(N+'_farther.glb'),ch,plain=True); seen={x for x,ok,m in rows if not ok}; rows+=[(t+x,ok,m) for t,r in(('Far version: ',r2),('Farther version: ',r5),('Plain version: ',r3),('Plain far version: ',r4),('Plain farther version: ',r6)) for x,ok,m in r if not ok and x not in seen]
for x,ok,m in rows: print(('  ok   ' if ok else ' CHECK ')+x+': '+m)
for k,p,i in(('near',F/(N+'.glb'),info),('far',F/(N+'_far.glb'),far),('farther',F/(N+'_farther.glb'),farther),('near_plain',plain/(N+'.glb'),info),('far_plain',plain/(N+'_far.glb'),far),('farther_plain',plain/(N+'_farther.glb'),farther)): facts['files'][k]=dict(file=p.relative_to(F).as_posix(),MB=round(p.stat().st_size/1e6,2),triangles=int(i['tris']),draws=i['draws'],texture_memory_MB=round(i['textureMB'],1))
from moves import offsets,parent; O=offsets()
GAME=['hips','torso','head','armL','foreL','armR','foreR','thighL','shinL','thighR','shinR','weapon','cape','cape1','cape2','cape3','cape4']; facts.update(height_m=round(info['height'],3),meshes=info['meshes'],joints_the_game_has=[b for b in vox.J if b in GAME],joints_new_to_the_game=[b for b in vox.J if b not in GAME],joint_parents={b:parent(b) or 'body' for b in vox.J},joint_offsets_m={b:[round(float(x)*ch.METRES,4) for x in O[b]] for b in vox.J},moves={n:round(d,3) for n,d in info['clips']}); (F/'facts.json').write_text(json.dumps(facts,indent=1))
# ---------------------------------------------------------------- viewer and preview
js=subprocess.run(['node','-e',"require('esbuild').build({entryPoints:['viewer/viewer.js'],bundle:true,minify:true,write:false,format:'iife',loader:{'.wasm':'binary'}}).then(r=>process.stdout.write(r.outputFiles[0].text))"],cwd=KIT,capture_output=True)
if js.returncode: sys.exit(js.stderr.decode()[-600:])
b64=lambda p:base64.b64encode(p.read_bytes()).decode(); html=(KIT/'viewer'/'view.html').read_text(encoding='utf8').replace('__TITLE__',ch.TITLE).replace('__MODEL__',json.dumps(dict(height=info['height'],near=b64(F/(N+'.glb')),far=b64(F/(N+'_far.glb')),farther=b64(F/(N+'_farther.glb'))))).replace('__CODE__',js.stdout.decode('utf8').replace('</script','<\\/script')); (F/'view.html').write_text(html,encoding='utf8')
H=info['height']; im,_,_=look.shoot(F/(N+'.glb'),[dict(az=z,el=6,persp=1,clip=c,f=f,w=480,h=640,span=H*1.2,at=[0,H*.5,0]) for z,c,f in((20,'idle',0),(-90,'idle',0),(180,'idle',0),(-60,'walk',.3))]); cv2.imwrite(str(F/'preview.png'),np.hstack(im))
# ---------------------------------------------------------------- hand-off note
notes=F/'source'/'NOTES.md'; f=facts['files']; tb='\n'.join(f"| `{v['file']}` | {v['MB']} MB | {v['triangles']:,} | {v['draws']} | {v['texture_memory_MB']} MB |" for v in f.values())
t=(KIT/'HANDOFF.template.md').read_text(encoding='utf8')
for k,v in dict(TITLE=ch.TITLE,NAME=N,HEIGHT=f"{facts['height_m']:.2f}",TABLE=tb,MESHES=', '.join(f'`{m}`' for m in facts['meshes']),KNOWN=', '.join(f'`{b}`' for b in facts['joints_the_game_has']) or 'none',NEW=', '.join(f'`{b}` (on `{parent(b) or "body"}`)' for b in facts['joints_new_to_the_game']) or 'none',MOVES=', '.join(f'`{n}` {d:.2f} s' for n,d in facts['moves'].items()) or 'none',NOTES=notes.read_text(encoding='utf8').strip() if notes.exists() else 'None.',CHECKS='\n'.join(f"- {'Passed' if ok else '**Needs a look**'}. {x}: {m}" for x,ok,m in rows)).items(): t=t.replace('{{'+k+'}}',v)
(F/'HANDOFF.md').write_text(t,encoding='utf8'); print('Package ready in',F)
