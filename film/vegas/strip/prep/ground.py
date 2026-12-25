# NAIP as ground colour: daylight shadows lifted, cars taken off roads and lots, leaning towers wiped off
import numpy as np,cv2,time,pickle,shapely,sys,math; from common import *; from sun import shadow; from concurrent.futures import ProcessPoolExecutor
W,H=21166,17500; m=.6
WD=dict(motorway=17,trunk=15,primary=15,secondary=14,tertiary=14,residential=10.5,unclassified=10,service=6.5,living_street=8)
def masks():
    D=pickle.load(open(S+'road.pkl','rb')); g=D['g']; k=shapely.intersects(g,shapely.box(-3500,-7000,9200,3500)); im=np.zeros((H,W),'u1'); lot=np.zeros((H,W),'u1')
    for i in np.nonzero(k)[0]:
        c,s=D['class'][i],D['subclass'][i]
        if c not in WD or D['subtype'][i]!='road': continue
        q=np.round((np.asarray(g[i].coords)-[-3500,3500])*[1/m,-1/m]*8).astype(np.int32)
        if s=='parking_aisle': cv2.polylines(lot,[q],False,1,int(17/m),cv2.LINE_8,3)
        else: cv2.polylines(im,[q],False,1,int(WD[c]/m),cv2.LINE_8,3)
    return im,lot
def tile(a):
    j0,j1,i0,i1=a; o=48; J0,J1,I0,I1=max(j0-o,0),min(j1+o,H),max(i0-o,0),min(i1+o,W); n=np.load(S+'naip06.npy',mmap_mode='r'); x=np.moveaxis(np.asarray(n[:3,J0:J1,I0:I1]),0,-1).copy()
    f=lambda nm: np.asarray(np.load(S+nm,mmap_mode='r')[J0:J1,I0:I1]); sh=f('m_sh.npy').astype('f4')/255; rd=f('m_rd.npy'); lt=f('m_lot.npy'); tw=f('m_tw.npy'); vg=f('m_veg.npy')
    lum=x.max(-1).astype('f4'); k=sh*np.clip((125-lum)/45,0,1); lin=(x.astype('f4')/255)**2.2; lin*=1+k[...,None]*(np.array([2.9,2.6,2.05],'f4')-1); y=(np.clip(lin,0,1)**(1/2.2)*255).astype('u1')
    med=np.dstack([cv2.medianBlur(y[...,c],25) for c in range(3)]); big=np.dstack([cv2.medianBlur(cv2.resize(y[...,c],None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA),21) for c in range(3)]); big=cv2.resize(big,(y.shape[1],y.shape[0]),interpolation=cv2.INTER_LINEAR)
    # a car stands out from the asphalt round it; anything that does not is kept as it is
    r=((rd>0)|(lt>0))&(vg==0); d=np.abs(y.astype('f4')-med).max(-1); w=np.clip((d-14)/14,0,1); w=cv2.dilate(w,np.ones((3,3),'u1')); w=cv2.GaussianBlur(w,(0,0),.8)*cv2.GaussianBlur(r.astype('f4'),(0,0),1.); base=np.where((lt>0)[...,None],np.minimum(med,big),med); y=y*(1-w[...,None])+base*w[...,None]
    w=cv2.GaussianBlur((tw>0).astype('f4'),(0,0),3.)[...,None]; y=y*(1-w)+big*w; return a,np.clip(y,0,255).astype('u1')[j0-J0:j1-J0,i0-I0:i1-I0]
if __name__=='__main__':
    t=time.time(); im,lot=masks(); np.save(S+'m_rd.npy',im); np.save(S+'m_lot.npy',lot); print('roads',time.time()-t,flush=True)
    h=np.nan_to_num(np.load(S+'lid1m_h.npy').astype('f4')); h=cv2.medianBlur(h,3); sh=shadow(h,math.radians(117),math.radians(60),1.,150); up=lambda a,i=cv2.INTER_LINEAR: cv2.resize(a,(W,H),interpolation=i)
    np.save(S+'m_sh.npy',(up(cv2.GaussianBlur(sh.astype('f4'),(3,3),0))*255).astype('u1')); print('shadow',time.time()-t,flush=True)
    q=cv2.resize(h,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA); tw=np.zeros_like(q,'u1')
    for z0,r in ((30,2),(60,4),(100,6)): tw|=((cv2.dilate((q>z0).astype('u1'),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))>0)).astype('u1')
    np.save(S+'m_tw.npy',up(tw,cv2.INTER_NEAREST)); tr=np.load(S+'trees.npy'); vg=np.zeros((10500,12700),'u1')
    for x,y,_,r in tr[:,:4]: cv2.circle(vg,(int((x+3500)),int((3500-y))),int(r+.5),1,-1)
    np.save(S+'m_veg.npy',up(vg,cv2.INTER_NEAREST)); print('masks',time.time()-t,flush=True); del h,sh,vg
    out=np.lib.format.open_memmap(S+'alb06.npy','w+','u1',(H,W,3)); T=[(j,min(j+1750,H),i,min(i+2646,W)) for j in range(0,H,1750) for i in range(0,W,2646)]
    with ProcessPoolExecutor(5) as ex:
        for a,y in ex.map(tile,T): out[a[0]:a[1],a[2]:a[3]]=y
    print('done',time.time()-t); c=lambda x,y,w: np.hstack([out[int((3500-y)/m)-w:int((3500-y)/m)+w,int((x+3500)/m)-w:int((x+3500)/m)+w][...,::-1]]); cv2.imwrite(S+'look_ground_n1.png',np.hstack([cv2.resize(c(5950,-3500,580),(900,900)),cv2.resize(c(2500,-600,400),(900,900))]))
