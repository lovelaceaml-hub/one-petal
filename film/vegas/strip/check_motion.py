# finds frames that jump: compares each frame with the middle of its two neighbours, after following the movement.   python check_motion.py FOLDER_OF_PNG   (needs opencv)
import cv2,sys,glob,numpy as np
from concurrent.futures import ProcessPoolExecutor
D=sys.argv[1]; F=sorted(glob.glob(D+'/0*.png')); cv2.setNumThreads(1)
def g(f): return cv2.imread(f)
def job(i):
    a,b,c=map(g,F[i-1:i+2]); G=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in(a,b,c)]; h,w=G[0].shape; Y,X=np.mgrid[:h,:w].astype('f4'); W=[]
    for k,x in((0,a),(2,c)):
        f=cv2.calcOpticalFlowFarneback(G[1],G[k],None,.5,5,21,3,7,1.5,0); W.append(cv2.remap(x,X+f[...,0],Y+f[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype('f4'))
    d=np.abs(cv2.GaussianBlur(b.astype('f4')-(W[0]+W[1])/2,(0,0),6)).max(-1); y,x=np.unravel_index(d.argmax(),d.shape)
    return F[i][-9:-4],float(b.mean()),float(d.mean()),float(d.max()),int(x),int(y)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(job,range(1,len(F)-1)))
    m=np.array([r[2] for r in R]); q=np.array([r[3] for r in R]); print(len(R),'frames, middle of mean',np.median(m).round(3),'middle of largest',np.median(q).round(2))
    for r,z in zip(R,q):
        lo=np.median(q)*2.2
        if z>lo or r[2]>np.median(m)*2: print('LOOK',r)
    print('mean brightness every 10:',[round(r[1],1) for r in R[::10]])
