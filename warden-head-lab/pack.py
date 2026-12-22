# The hosted page only serves common web types, so binary models travel as base64 inside JSON.
import base64,json,glob,os
for f in glob.glob('page/heads/*/model.glb')+glob.glob('page/heads/*/splats.bin'):
    json.dump({"b64":base64.b64encode(open(f,'rb').read()).decode()},open(os.path.splitext(f)[0]+'.json','w')); os.remove(f)
