"""python doctor.py   checks this computer has what the kit needs, then builds and draws the example"""
import sys,subprocess,shutil,tempfile,importlib
from pathlib import Path
K=Path(__file__).parent; bad=0
def say(ok,t,fix=''):
    global bad; bad+=not ok; print(('  ok   ' if ok else ' FIX   ')+t+('' if ok else '  ->  '+fix))
say(sys.version_info>=(3,10),'Python '+sys.version.split()[0],'install Python 3.10 or newer')
for m,p in(('numpy','numpy'),('scipy','scipy'),('cv2','opencv-python-headless')):
    try: v=importlib.import_module(m).__version__; say(True,f'{m} {v}')
    except Exception: say(False,m,f'"{sys.executable}" -m pip install -r "{K/"requirements.txt"}"')
n=shutil.which('node'); v=subprocess.run([n,'-v'],capture_output=True,text=True).stdout.strip() if n else ''; say(bool(n) and int(v[1:].split('.')[0])>=20,'Node '+(v or 'not found'),'install Node 20 or newer from nodejs.org')
say((K/'node_modules'/'three').exists() and (K/'node_modules'/'@gltf-transform'/'cli'/'bin'/'cli.js').exists(),'Node packages',f'run "npm install" in {K}')
if bad: sys.exit(f'\n{bad} thing(s) to fix, then run this again.')
d=Path(tempfile.mkdtemp())/'example'
for c in(['new.py',d],['build.py',d,'--draft'],['look.py',d,'turn']):
    r=subprocess.run([sys.executable,str(K/c[0]),*map(str,c[1:])],capture_output=True,text=True); say(r.returncode==0,' '.join(map(str,[c[0],*c[2:]])),(r.stderr or r.stdout).strip()[-500:])
    if r.returncode: sys.exit('\nNot ready yet.')
print('\nReady. Open this picture and check it shows a green raider from eight sides:\n'+r.stdout.strip())
