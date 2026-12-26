"""Flicker check: python flick.py DIR. Lines up each pair of consecutive frames in DIR block by block and prints what does not match, and the steps in brightness."""
import sys,glob,numpy as np
from PIL import Image
from scipy.ndimage import shift as sh, gaussian_filter as G
fs=sorted(glob.glob(sys.argv[1]+'/*.png')); I=[np.asarray(Image.open(f).convert('L'),float) for f in fs]; H,W=I[0].shape; n=60; R={}
for k in range(len(I)-1):
    for y in range(0,H-n+1,n):
        for x in range(0,W-n+1,n):
            a,b=I[k][y:y+n,x:x+n],I[k+1][y:y+n,x:x+n]; w=np.outer(np.hanning(n),np.hanning(n)); A,B=np.fft.fft2((a-a.mean())*w),np.fft.fft2((b-b.mean())*w); c=np.fft.fftshift(np.fft.ifft2(B*np.conj(A)/(np.abs(A*B)**.6+1e-3)).real); j,i=np.unravel_index(c.argmax(),c.shape)
            if not(1<=j<n-1 and 1<=i<n-1): continue
            q=lambda l,m,r:(l-r)/(2*(l-2*m+r)-1e-9); dy=j-n//2+q(c[j-1,i],c[j,i],c[j+1,i]); dx=i-n//2+q(c[j,i-1],c[j,i],c[j,i+1]); e=(sh(a,(dy,dx),order=1,mode='nearest')-b)[8:-8,8:-8]; R.setdefault((y,x),[]).append((e.std(),a.std(),e.mean()))
o=sorted(((np.mean([r[0] for r in v])/max(np.mean([r[1] for r in v]),4),np.mean([r[0] for r in v]),k) for k,v in R.items()),reverse=True)
print('median residual %.2f levels, 90%% %.2f, worst'%(np.median([q[1] for q in o]),np.percentile([q[1] for q in o],90)),[(round(a,2),round(b,1),k) for a,b,k in o[:8]]); m=[np.mean(i) for i in I]; print('mean brightness step max %.2f'%np.abs(np.diff(m)).max(), 'second difference max %.3f'%np.abs(np.diff(m,2)).max())
