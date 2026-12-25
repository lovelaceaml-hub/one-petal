"""Real galaxies cut out of ESO and ESA/Hubble pictures (CC BY 4.0): sky taken away, foreground stars painted over, edges let out softly. data/sprites.f16: n x (512..16 squares) x 3 half float light, brightest part near 1."""
import cv2,numpy as np; from geo import *; from milkyway import light,unstar; from scipy.ndimage import gaussian_filter
# name, centre x y (parts of the long side), half length, half width, turn in degrees (counter clockwise), kind, how strongly stars are cleaned
L=[('heic1112e',163,103,92,34,-50,'M31',1),('eso1424a',163,133,135,82,28,'M33',1),('eso1914a',140,145,130,115,25,'LMC',0),('eso1714a',165,140,115,95,-45,'SMC',0),
 ('eso0825a',156,156,112,108,0,'S',2),('heic0602a',156,126,150,118,0,'S',1),('eso9845d',198,166,118,116,0,'S',1),('potw1035a',209,143,92,92,0,'S',1),('opo0501a',152,87,152,86,-12,'S',1),('eso1038a',163,155,152,96,-70,'S',2),('heic0506a',140,110,140,105,5,'S',1),('eso1037a',160,155,112,90,15,'S',2),('eso0338a',158,157,118,72,28,'S',2),('eso1129a',163,160,155,82,-14,'S',1),('eso1720a',165,153,145,138,0,'S',1),('heic0710a',163,105,148,78,-6,'S',1),('opo9925a',158,132,142,92,-22,'S',1),('potw1535a',155,163,150,102,52,'S',1),('potw1801a',157,85,78,78,0,'S',1),
 ('eso0914a',160,145,150,34,17,'E',2),('eso1025a',152,107,118,24,0,'E',2),('eso0525a',160,155,140,36,45,'E',1),('eso0007a',160,160,155,74,0,'L',2),('opo0328a',158,90,118,52,-5,'L',1),('heic0604a',160,123,142,62,24,'I',1),
 ('eso0643a',165,150,125,110,0,'I',1),('heic0711a',160,82,150,80,0,'I',1),('heic0615a',150,140,142,142,0,'I',1),('heic1107a',175,140,150,140,0,'I',1),('heic0206a',130,120,150,140,-55,'I',1),
 ('eso1221a',165,155,125,118,0,'G',2),('potw1901a',157,158,125,120,0,'G',2),('heic0817a',163,123,96,92,0,'G',2)]
f=open(DATA+'sprites.f16','wb'); meta=[]; S=[]
for n,cx,cy,a,b_,turn,kind,cl_ in L:
    im=cv2.imread(DL+f'gal/{n}.jpg'); k=max(im.shape[:2])/320.
    if cl_: m=unstar(im,40 if cl_==2 else 70,cen=(cx*k,cy*k),scale=max(1,k/12.5),core=a*k*.33/max(1,k/12.5)); im=cv2.inpaint(im,m,5,cv2.INPAINT_TELEA)
    E=light(im); R=a*k*1.08; T=np.float32([[256/R,0,256-cx*k*256/R],[0,256/R,256-cy*k*256/R]]); g=cv2.GaussianBlur(E,(0,0),max(.3,R/256*.45)) if R>256 else E; o=cv2.warpAffine(g,T,(512,512),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    y,x=(np.mgrid[0:512,0:512]+.5-256)/256*1.08; q=np.radians(turn); u=x*np.cos(q)-y*np.sin(q); v=x*np.sin(q)+y*np.cos(q); r=np.sqrt(u**2+(v*a/b_)**2); ring=(r>.95)&(r<1.15); sky=np.percentile(o[ring],45,axis=0); o=np.clip(o-sky*1.02,0,None); w=np.clip((1.04-r)/.42,0,1); o*=(w*w*(3-2*w))[...,None]
    o/=np.percentile(o.mean(-1),99.6); o=np.minimum(o,2.5); al=o.mean(); meta.append((n,kind,float(al))); S.append(o[::3,::3]); p=o
    while p.shape[0]>=16: f.write(p.astype(np.float16).tobytes()); p=.25*(p[::2,::2]+p[1::2,::2]+p[::2,1::2]+p[1::2,1::2])
f.close(); print(meta); nn=len(S); W=9; O=np.zeros(((nn+W-1)//W*171,W*171,3),np.float32)
for i,s in enumerate(S): O[i//W*171:i//W*171+171,i%W*171:i%W*171+171]=s
cv2.imwrite(TMP+'sprites.png',(255*np.clip(1-np.exp(-O[...,::-1]*1.8),0,1)**(1/2.2)).astype(np.uint8))
open(DATA+'sprites.txt','w').write('\n'.join(f'{k} {a:.5f}' for _,k,a in meta))
