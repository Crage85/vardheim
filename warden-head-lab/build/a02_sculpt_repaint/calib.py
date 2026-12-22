import cv2,numpy as np,json
K='/tmp/claude-0/s/076148211845/scratchpad/kit/'; C=json.load(open('colors.json'))
lin=lambda a:np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4); un=lambda x:np.where(x<.0031308,x*12.92,1.055*x**(1/2.4)-.055)
acc={}
for v in('front','side','back'):
    f=cv2.GaussianBlur(cv2.resize(cv2.imread(K+v+'_color.png'),(1100,1100),interpolation=cv2.INTER_AREA),(0,0),3)[...,::-1]/255.; o=cv2.GaussianBlur(cv2.imread(f'shots/{v}.png'),(0,0),3)[...,::-1]/255.
    l=cv2.resize(cv2.imread(K+v+'_labels.png',0),(1100,1100),interpolation=cv2.INTER_NEAREST)
    for i,n in enumerate(['steel','horn','hair','gold','skin'],1):
        m=cv2.erode((l==i).astype(np.uint8),np.ones((3,3)))>0
        if v=='back' and n=='skin' or m.sum()<60: continue
        a,b=lin(f[m]).mean(0),lin(o[m]).mean(0); print(v,n,'ref',(255*un(a)).astype(int),'ours',(255*un(b)).astype(int)); acc.setdefault(n,[]).append(a/b)
for n,r in acc.items(): C[n]=(255*un(np.minimum(1,lin(np.array(C[n])/255)*np.clip(np.mean(r,0),.6,1.6)))).round().tolist()
print(C); json.dump(C,open('colors.json','w'))
