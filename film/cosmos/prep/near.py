"""The two Magellanic Clouds from the wide pictures of the SMASH survey (CTIO/NOIRLab/NSF/AURA/SMASH, CC BY 4.0). data/near.f16: 2 x (1024..16 squares) x 3 half float light"""
import cv2,numpy as np; from geo import *; from scipy.ndimage import gaussian_filter; G=DL+'gal/'
def light(a): a=a[...,::-1].astype(np.float32)/255; a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); return -np.log(1-a*.955)
f=open(DATA+'near.f16','wb'); Q=[]
#  middle (part of width, height), half width in parts of the width, how much of the edge is let out
for n,cx,cy,hw in(('noirlab2030a',.47,.27,.41),('noirlab2030b',.50,.50,.46)):
    im=cv2.imread(G+n+'.jpg'); h,w=im.shape[:2]; k=max(1,int(hw*w*2/2048)); im=cv2.resize(im,(w//k,h//k),interpolation=cv2.INTER_AREA); h,w=im.shape[:2]; L=im.min(-1); med=cv2.medianBlur(L,31).astype(int); star=((L.astype(int)-med)>52).astype(np.uint8); star=cv2.dilate(star,np.ones((5,5),np.uint8)); red=(im[...,2].astype(int)-im[...,1]>38); big=cv2.connectedComponentsWithStats(star); im=cv2.inpaint(im,(star&~red).astype(np.uint8),4,cv2.INPAINT_TELEA)      # stars of our own Galaxy in front, not its nebulae
    E=light(im); R=hw*w; T=np.float32([[512/R,0,512-cx*w*512/R],[0,512/R,512-cy*h*512/R]]); o=cv2.warpAffine(E,T,(1024,1024),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT)
    ok=cv2.warpAffine(np.ones((h,w),np.float32),T,(1024,1024)); ok=np.clip(cv2.distanceTransform((ok>.99).astype(np.uint8),cv2.DIST_L2,5)/210,0,1); ok=ok*ok*(3-2*ok)      # towards the border of the photograph
    lo=np.stack([gaussian_filter(np.minimum(o[...,c],np.percentile(o[...,c],99.5)),20) for c in range(3)],-1); v=ok>.5; sky=np.percentile(lo[v],12,axis=0); o=np.maximum(o-sky*1.05,0); l=np.maximum(lo-sky*1.05,0).mean(-1); s=np.percentile(l,99.5); y,x=(np.mgrid[0:1024,0:1024]+.5-512)/512; r=np.hypot(x,y); w_=l**2/(l**2+(.17*s)**2)*(1-np.clip((r-.72)/.27,0,1)**2)*ok
    for a,b_,q in(((-.66,-.565,.10),(.555,.65,.075),(.64,-.66,.24)) if n.endswith('b') else ()): d=np.hypot(x-a,y-b_)/q; w_=w_*np.clip((d-.6)/.4,0,1)       # two star clusters of our own Galaxy and a corner of dust stand in front
    o=o/s*np.clip(w_,0,1)[...,None]; g=o.mean(-1,keepdims=True); o=g+(o-g)*.8; Q.append(o); p=o
    while p.shape[0]>=16: f.write(p.astype(np.float16).tobytes()); p=.25*(p[::2,::2]+p[1::2,::2]+p[::2,1::2]+p[1::2,1::2])
f.close(); cv2.imwrite(TMP+'near.png',(255*np.clip(1-np.exp(-np.concatenate(Q,1)[...,::-1]*.8),0,1)**(1/2.2)).astype(np.uint8))
