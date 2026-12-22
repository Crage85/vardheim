cd /tmp/claude-0/s/076148211845/scratchpad/work/a01_sculpt_project; P=../../v/bin/python
$P build.py 2>&1 | grep -E 'Error|error:|line |quads|ppu|texels|done' | grep -v Deprec; cd ../..; v/bin/python kit/compare.py work/a01_sculpt_project | tr -d '\n '; cd -
$P - <<'X'
import cv2,numpy as np
s=lambda n:cv2.imread(f'shots/{n}.png'); up=lambda a,k:cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)
cv2.imwrite('z1.png',np.hstack([up(s('q1')[150:850,250:800],1.6),up(s('q2')[150:850,280:830],1.6)]))
cv2.imwrite('z2.png',np.hstack([up(s('front')[300:900,340:760],2),up(s('side')[300:900,300:830],2)]))
cv2.imwrite('z3.png',np.hstack([s(n)[60:1040,200:900] for n in('q3','top','low')]))
X
