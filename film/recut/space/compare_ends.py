"""Check the encoded first and closing picture against the original source, on the 10-bit Y plane."""
import numpy as np,subprocess,sys
import cv2
from pathlib import Path
from recut import timing
cv2.setNumThreads(1)
def luma(path,start,n):
    q=['ffmpeg','-nostdin','-v','error','-threads','1','-ss','%.9f'%max(0,(start-.12)/24),'-i',str(path),
       '-frames:v',str(n),'-filter_threads','1','-vf','extractplanes=y','-pix_fmt','gray10le','-f','rawvideo','-']
    p=subprocess.run(q,capture_output=True,check=True)
    return np.frombuffer(p.stdout,'<u2').reshape(n,1080,1920).astype('f')
def check(master,camera,preflight=False):
    a=luma(master,1486,4)
    b=luma(camera,0,3)
    err=np.abs(a[2]-b[0])
    print('1488 to 2016 mean, p99.99 and max error in 10-bit levels',*map(float,[err.mean(),np.percentile(err,99.99),err.max()]),flush=True)
    assert err.mean()<.32
    samples=[]
    for k in (2014,2015):
        p=timing.source(k)-1486
        n=int(p);f=p-n
        samples.append(cv2.addWeighted(a[n],1-f,a[n+1],f,0))
    samples.extend(b)
    for k,x in enumerate(samples):
        if k==0:continue
        diff=np.abs(x-samples[k-1])
        print(k+2014,'mean 10-bit luma step',round(float(diff.mean()),4),'peak',round(float(x.max()),3),flush=True)
    if preflight:return
    old=luma(master,1710,1)[0]
    new=luma(camera,479,1)[0]
    e=np.abs(old-new)
    print('1710 to 2495 mean, p99.99 and max error in 10-bit levels',*map(float,[e.mean(),np.percentile(e,99.99),e.max()]))
    assert e.mean()<.32
if __name__=='__main__':check(sys.argv[1],sys.argv[2],len(sys.argv)>3)
