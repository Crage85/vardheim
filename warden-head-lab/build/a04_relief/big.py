import cv2,numpy as np
r=[cv2.imread(f'shots/{n}.png')[60:1060,200:900] for n in('q1','q2','q3','top','low')]
cv2.imwrite('big1.png',np.hstack(r[:3])); cv2.imwrite('big2.png',np.hstack(r[3:]))
