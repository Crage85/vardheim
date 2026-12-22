import numpy as np
def write(P,S,N,C,path='splats.bin'):
    q=np.round((P+np.array([4,4,1]))/12*65535).astype(np.uint16) # 12-unit range
    a=np.zeros(len(P),dtype=[('p','<u2',3),('c','u1',3),('m','u1'),('n','u1',2)]); a['p']=q;a['c']=np.round(np.clip(C,0,255));a['m']=np.round(S*2000)
    n=N/np.abs(N).sum(1,keepdims=True); e=n[:,:2].copy(); f=n[:,2]<0; w=(1-np.abs(n[:,1::-1]))*np.where(n[:,:2]>=0,1,-1); e[f]=w[f]; a['n']=np.round((e+1)*127)
    a[np.lexsort((q[:,0]>>9,q[:,1]>>9,q[:,2]>>8))].tofile(path); print('bytes',a.nbytes)
