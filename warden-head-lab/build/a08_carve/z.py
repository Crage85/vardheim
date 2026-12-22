import cv2,numpy as np,sys
q=[cv2.imread(f'shots/{n}.png')[40:1060,150:900] for n in sys.argv[1:]]; cv2.imwrite('dbg/z.png',np.hstack(q))
