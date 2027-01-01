# puts the results into data/, small enough for Git
import numpy as np,cv2,pickle,shapely,time; from common import *
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data',''); t=time.time(); a=np.load(S+'alb06.npy',mmap_mode='r'); m=.6
def cut(x0,y0,x1,y1): return np.asarray(a[int(round((3500-y1)/m)):int(round((3500-y0)/m)),int(round((x0+3500)/m)):int(round((x1+3500)/m))])[...,::-1]
J=[cv2.IMWRITE_JPEG_QUALITY,84,cv2.IMWRITE_JPEG_OPTIMIZE,1]
cv2.imwrite(O+'ground_strip.jpg',cut(4300,-6600,7700,800),J); cv2.imwrite(O+'ground_sahara.jpg',cut(-900,-1400,4300,800),J)
w=cv2.resize(np.asarray(a),(10583,8750),interpolation=cv2.INTER_AREA)[...,::-1]; cv2.imwrite(O+'ground_wide.jpg',w,J); print('photo',time.time()-t,flush=True)
G=np.load(S+'ground2.npy'); G5=cv2.resize(cv2.GaussianBlur(G,(0,0),1.5),(2540,2100),interpolation=cv2.INTER_AREA); d=np.load(S+'mtn.npz'); z=cv2.resize(d['z'],(1800,1620),interpolation=cv2.INTER_AREA); c=d['c'].copy(); k=c.max(-1)<6; k=cv2.dilate(k.astype('u1'),np.ones((9,9),'u1'))>0; c[k]=np.median(c[~k][::97],0); cv2.imwrite(O+'land.jpg',cv2.resize(c,(3000,2700),interpolation=cv2.INTER_AREA),J)
np.savez_compressed(O+'land.npz',g=np.round(G5*50).astype('i2'),m=np.round((z-BASE)*8).astype('i2'),box=np.array([-3500,-7000,9200,3500,5.]),mbox=np.array([-54000,-30000,36000,70000.]))
P=[]; 
for k,f in enumerate(('strip','sahara','far')): q=pickle.load(open(S+f+'_poly.pkl','rb')); [x.update(src=k) for x in (q['P'] if k<2 else q)]; P+=q['P'] if k<2 else q
sg=np.concatenate([np.array(pickle.load(open(S+f+'_poly.pkl','rb'))['signs']).reshape(-1,5) for f in('strip','sahara')])
B=pickle.load(open(S+'bld.pkl','rb')); cl=B['class']; R=[r for q in P for r in q['R']]; ro=np.r_[0,np.cumsum([len(r) for r in R])]; Zs=[(i,q) for i,q in enumerate(P) if q['kind']]
com=np.array([str(cl[q['bid']]) in('apartments','residential','house','detached') if q['bid']>=0 else False for q in P])
np.savez_compressed(O+'blocks.npz',v=np.round(np.concatenate(R)*20).astype('i4'),ro=ro.astype('i4'),pr=np.r_[0,np.cumsum([len(q['R']) for q in P])].astype('i4'),t=np.concatenate([q['T'] for q in P]).astype('u2' if max(q['T'].max() for q in P)<65535 else 'u4'),to=np.r_[0,np.cumsum([len(q['T']) for q in P])].astype('i4'),h=np.array([q['h'] for q in P],'f4'),base=np.array([q['base'] for q in P],'f4'),g=np.array([q['g'] for q in P],'f4'),bid=np.array([q['bid'] for q in P],'i4'),src=np.array([q['src'] for q in P],'u1'),kind=np.array([q['kind'] for q in P],'u1'),home=com,
 zi=np.array([i for i,_ in Zs],'i4'),zo=np.array([q['o'] for _,q in Zs],'f4'),zs=np.array([q['Z'].shape for _,q in Zs],'i4'),z=np.round(np.concatenate([q['Z'].ravel() for _,q in Zs])*20).astype('i2'),signs=sg.astype('f4'))
h=np.load(S+'houses.npy'); i=np.clip(((h[:,0]+3500)/2).astype(int),0,6349); far=(h[:,0]<-3490)|(h[:,0]>9190)|(h[:,1]>3490)|(h[:,1]<-6990); h[far,2]=np.nan
np.savez_compressed(O+'houses.npz',h=h[:,:8].astype('f4'),id=h[:,8].astype('i4')); np.savez_compressed(O+'trees.npz',t=np.load(S+'trees.npy').astype('f4')); q=np.load(S+'roads_out.npz'); np.savez_compressed(O+'roads.npz',**{k:q[k] for k in q.files})
W=pickle.load(open(S+'water.pkl','rb')); print(len(P),'blocks',len(sg),'signs',time.time()-t)
